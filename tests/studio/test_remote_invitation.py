"""Exercise the Observer invitation in Qt using only loopback and a fake tunnel."""

from __future__ import annotations

import json
import secrets
import sys
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLineEdit

from lfs_telemetry.app import observer_pit_access, observer_remote
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import AVAILABLE_LANGS, tr
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets import observer_tab, remote_invitation
from lfs_telemetry.telemetry.live_publisher import build_snapshot
from lfs_telemetry.telemetry.protocol.packets import (
    ISS_GAME,
    ISS_MULTI,
    PITLANE_ENTER,
    PITLANE_EXIT,
    PTYPE_REMOTE,
    InSimPit,
    InSimPitLane,
    InSimPitStopFinish,
    InSimTakeOverCar,
)
from tests._capture_sim import feed, new_context
from tests._fake_insim import is_mci, is_npl, is_sta
from tests.studio._live_fixtures import dispose, real_snapshot
from tests.studio.test_observer_tab import _driver, _engineer, _Runner
from tests.test_observer_camera_access import _request

_ORIGIN = "https://fake-observer.trycloudflare.com"


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture
def rig(qapp, tmp_path, monkeypatch):
    # Keep the real mode transitions, approval checks and session revocation.
    # No Windows capture, clipboard, browser, real executable or external port.
    windows = SimpleNamespace(platform="win32")
    monkeypatch.setattr(observer_tab, "sys", windows)
    monkeypatch.setattr(remote_invitation, "sys", windows)
    monkeypatch.setattr(observer_tab, "DEFAULT_PORT", 0)
    monkeypatch.setattr(observer_tab, "find_spec", lambda _: object())
    exe = tmp_path / "cloudflared-windows-amd64.exe"
    monkeypatch.setattr(remote_invitation, "find_cloudflared", Mock(return_value=exe))
    clipboard = Mock()
    monkeypatch.setattr(
        remote_invitation, "QGuiApplication", SimpleNamespace(clipboard=lambda: clipboard)
    )
    tunnel = Mock()
    tunnel.return_value.status.return_value = (_ORIGIN, "")
    monkeypatch.setattr(observer_remote, "EngineerTunnel", tunnel)
    clock = Mock(return_value=1000.0)
    monkeypatch.setattr(observer_remote, "time", SimpleNamespace(monotonic=clock))
    codes = Mock(wraps=secrets)
    codes.randbelow.side_effect = [12345, 654321]
    monkeypatch.setattr(observer_remote, "secrets", codes)
    tab = observer_tab.ObserverTab(_Runner(), SignalBus())
    try:
        yield SimpleNamespace(
            tab=tab,
            invitation=tab._remote,
            tunnel=tunnel,
            clipboard=clipboard,
            clock=clock,
            exe=exe,
        )
    finally:
        tab.shutdown()
        dispose(tab)


def _start(rig):
    panel = rig.invitation
    if not panel._toggle.isChecked():
        panel._toggle.click()
    panel._create.click()
    assert panel.active and panel._timer.isActive()
    assert panel._copy.isHidden() and panel._pairing.isHidden()
    panel._check()
    assert not panel._copy.isHidden() and not panel._pairing.isHidden()
    share = panel._share
    rig.tunnel.assert_called_once_with(rig.exe, share._server.server_port)
    rig.tunnel.return_value.start.assert_called_once_with()
    assert share._server.server_address[0] == "127.0.0.1"
    return share


def test_only_the_chosen_paired_engineer_can_set_the_next_stop(rig):
    tab, ui = rig.tab, rig.invitation
    tab._runner.running = True
    tab.set_insim_target("127.0.0.1", 29999)
    tab._serve.click()
    snap = _driver(session_generation=1, session_mode="race", track="SO4", view_car_id="XFG")
    _engineer(tab, snap)
    tab._pit_control.click()
    assert tab._pit_url()
    share = _start(rig)
    assert not tab._pit_url()
    for number in (1, 2):
        if number == 2:
            ui._add.click()
        _, data, ticket = share._pair("request", "")
        ui._code.setText(data["code"])
        ui._approve.click()
        assert share._pair("check", ticket)[0] == 200
        ui._check()
        assert share.pit_operator() == number - 1
        assert not ui._pit_boxes[number].isHidden()
        assert not ui._pit_boxes[number].isEnabled()
        share._devices[number].last_request = rig.clock()
        ui._check()
        assert ui._pit_boxes[number].isEnabled()
        ui._pit_boxes[number].click()
        assert share.pit_operator() == number
        assert not ui._pit_boxes[3 - number].isChecked()
        assert not share.camera_allowed
    rig.clock.return_value += 6
    ui._check()
    assert ui._pit_boxes[2].isEnabled()  # The host can always revoke a silent guest.
    tab._source.feed({**snap, "session_generation": 2})
    assert share.pit_operator() == 0
    assert ui.active and not ui._pit_boxes[2].isChecked()


def test_each_paired_engineer_sees_the_laps_only_if_the_driver_ticks_it(rig):
    tab, ui = rig.tab, rig.invitation
    tab._runner.running = True
    tab.set_insim_target("127.0.0.1", 29999)
    tab._serve.click()
    snap = _driver(session_generation=1, session_mode="race", track="SO4", view_car_id="XFG")
    _engineer(tab, snap)
    share = _start(rig)
    assert all(box.isHidden() for box in ui._lap_boxes.values())
    for number in (1, 2):
        if number == 2:
            ui._add.click()
        _, data, ticket = share._pair("request", "")
        ui._code.setText(data["code"])
        ui._approve.click()
        assert share._pair("check", ticket)[0] == 200
        ui._check()
        box = ui._lap_boxes[number]
        # Offered as soon as the device is paired, and off until the driver says so.
        assert not box.isHidden() and box.isEnabled() and not box.isChecked()
        assert not share.laps_allowed(number)
        said = tr(
            "The laps of this session as you drive them, to compare two of them. "
            "The page cannot save them."
        )
        assert box.toolTip() == box.accessibleDescription() == said
    # A permission to read, for each engineer by itself: both may have it, unlike the pits.
    ui._lap_boxes[2].click()
    assert share.laps_allowed(2) and not share.laps_allowed(1)
    assert ui._lap_boxes[2].isChecked() and not ui._lap_boxes[1].isChecked()
    ui._lap_boxes[1].click()
    assert share.laps_allowed(1) and share.laps_allowed(2)
    ui._lap_boxes[2].click()
    assert share.laps_allowed(1) and not share.laps_allowed(2)
    assert ui._lap_boxes[1].isChecked() and not ui._lap_boxes[2].isChecked()
    # It gives nothing else: neither the pits nor the camera.
    assert share.pit_operator() == 0 and not share.camera_allowed
    # A device that is taken out loses it, and the one that takes its place starts without it.
    assert share.disconnect(1)
    ui._check()
    assert not share.laps_allowed(1) and not ui._lap_boxes[1].isChecked()


def _authorize_engineer(rig, snap):
    tab, ui = rig.tab, rig.invitation
    tab._runner.running = True
    tab.set_insim_target("127.0.0.1", 29999)
    tab._serve.click()
    _engineer(tab, deepcopy(snap))
    share = _start(rig)
    _, data, ticket = share._pair("request", "")
    ui._code.setText(data["code"])
    ui._approve.click()
    assert share._pair("check", ticket)[0] == 200
    share._devices[1].last_request = rig.clock()
    ui._check()
    ui._pit_boxes[1].click()
    assert share.pit_operator() == 1
    return share


def _relay(rig):
    snap = _driver(session_generation=1, session_mode="race", track="SO4", view_car_id="XFG")
    row = next(r for r in snap["standings"] if r.get("view"))
    row.update(entry_id=12, in_pit=False, is_ai=False, retired=False, finished=False, pit_stops=0)
    return _authorize_engineer(rig, snap), snap, row


def test_insim_handover_waits_for_local_roster_and_lane_exit_before_rearming(rig):
    ctx = new_context()
    feed(ctx, is_sta(view_plid=1, flags=ISS_GAME | ISS_MULTI), is_mci(1, lap=3))

    def snapshot():
        return build_snapshot(ctx, armed=True, samples_count=1)

    share = _authorize_engineer(rig, snapshot())
    tab = rig.tab

    def publish(*packets):
        for packet in packets:
            ctx.update(packet)
        feed(ctx, is_mci(1, lap=3))
        tab._source.feed(snapshot())
        return json.loads(tab._server.remote_document(share._session, "/state.json"))

    enter = InSimPitLane(1, PITLANE_ENTER)
    leave = InSimPitLane(1, PITLANE_EXIT)
    start = InSimPit(1, 2, 0, 27, 0, 1, (255, 0, 2, 1), 0)
    assert publish(enter, start)["me"] and not share.pit_operator()
    stop = publish(InSimPitStopFinish(1, 10_400))["me"]["last_stop"]
    assert stop["time_ms"] == 10_400 and stop["number"] == 1
    assert publish(leave)["me"] and share.pit_operator() == 1
    assert publish(enter, InSimTakeOverCar(1, 0, 7))["session"]["driver_away"]
    feed(ctx, is_npl(1, req_i=1, ucid=7, ptype=PTYPE_REMOTE))
    other = publish(leave)
    assert other["rows"][0]["handover"]["count"] == 1 and not other["me"]
    assert not share.pit_operator()
    returning = publish(enter, InSimTakeOverCar(1, 7, 0))
    assert not returning["me"] and not share.pit_operator()
    feed(ctx, is_npl(1, req_i=1))
    mine = publish()
    assert mine["me"] and "last_stop" not in mine["me"]
    assert not share.pit_operator()
    assert publish(leave)["me"] and share.pit_operator() == 1


def test_pit_access_follows_multiple_stops_and_local_stints_only(rig, monkeypatch):
    tab, ui = rig.tab, rig.invitation
    monkeypatch.setattr(observer_pit_access, "time", SimpleNamespace(monotonic=rig.clock))
    send = Mock(return_value=True)
    monkeypatch.setattr(observer_pit_access, "send_plan", send)
    share, snap, row = _relay(rig)
    device = share._devices[1]
    original = row["name"]
    grants = {tab._server.pits.grant(device)}

    def update():
        tab._source.feed(deepcopy(snap))
        ui._check()
        assert ui.active and ui._pit_boxes[1].isChecked()
        assert share._devices[1] is device
        state = json.loads(tab._server.remote_document(share._session, "/state.json"))
        assert not state["session"].get("waiting_driver")
        return state

    for stop in range(1, 5):
        auth = "Bearer " + tab._server.pits.grant(device)
        fuel = str(10 + stop)
        assert send.call_count == stop - 1
        assert tab._server.pits.submit(device, auth, {"fuel": fuel}, share._active)[0] == 200
        assert send.call_args.args[0] == (f"/pitins fuel {fuel}",)
        rig.clock.return_value += 1.5
        row.update(in_pit=True, pit_stops=stop)
        assert update()["me"] and not share.pit_operator()
        assert tab._server.pits.submit(device, auth, {"fuel": fuel}, share._active)[0] == 403
        if stop == 2:
            snap["view_local_driver"] = False
            row.update(name="Co-driver", handover={"count": 1, "previous": original, "lap": 10})
            for pit in (True, False, True):
                row["in_pit"] = pit
                public = update()
                assert public["session"]["driver_away"] and not public["me"]
                assert public["rows"] and not any(r["me"] for r in public["rows"])
                assert share._driver_away and not share.pit_operator()
                assert not share.set_pits(1, True)
                assert not share.camera_allowed
            row.update(name=original, handover={"count": 2, "previous": "Co-driver", "lap": 30})
            snap["view_local_driver"] = True
            assert update()["me"] and not share.pit_operator()
            assert not share._driver_away
        row["in_pit"] = False
        assert update()["me"] and share.pit_operator() == 1
        current = tab._server.pits.grant(device)
        assert current and current not in grants
        for old in grants:
            assert not tab._server.pits.matches(device, "Bearer " + old)
        grants.add(current)
    assert send.call_count == 4


def test_a_missed_pit_lane_frame_still_expires_the_pre_stop_order(rig):
    share, snap, row = _relay(rig)
    device = share._devices[1]
    pits = rig.tab._server.pits
    key = pits.grant(device)
    row["pit_stops"] += 1
    rig.tab._source.feed(deepcopy(snap))
    assert pits.grant(device) and not pits.matches(device, "Bearer " + key)


def test_local_relay_keeps_timing_but_requires_a_new_operator_link(rig):
    tab = rig.tab
    tab._runner.running = True
    tab.set_insim_target("127.0.0.1", 29999)
    tab._serve.click()
    snap = _driver(session_generation=1, session_mode="race", track="SO4", view_car_id="XFG")
    row = next(r for r in snap["standings"] if r.get("view"))
    row.update(entry_id=12, in_pit=False, is_ai=False, retired=False, finished=False)
    _engineer(tab, deepcopy(snap))
    tab._pit_control.click()
    assert tab._pit_url()
    snap["view_local_driver"] = False
    row["handover"] = {"count": 1}
    tab._source.feed(deepcopy(snap))
    assert not tab._pit_url() and not tab._video.isEnabled()
    assert not tab._server.start_game_video()
    assert not tab._last_state["me"] and tab._last_state["session"]["driver_away"]
    snap["view_local_driver"] = True
    row["handover"] = {"count": 2}
    tab._source.feed(deepcopy(snap))
    assert tab._last_state["me"] and tab._video.isEnabled()
    assert not tab._pit_url()


@pytest.mark.parametrize(
    "reason", ["revoke", "new_race", "new_entry", "finish", "retire", "disconnect"]
)
def test_suspended_grant_never_escapes_its_pairing_or_race(rig, reason):
    tab, ui = rig.tab, rig.invitation
    share, snap, row = _relay(rig)
    snap["view_local_driver"] = False
    row.update(handover={"count": 1, "previous": row["name"], "lap": 10})
    tab._source.feed(deepcopy(snap))
    assert ui._pit_boxes[1].isChecked() and ui._pit_boxes[1].isEnabled()
    assert not share.pit_operator()
    if reason == "revoke":
        ui._pit_boxes[1].click()
    elif reason == "new_race":
        snap["session_generation"] += 1
    elif reason == "new_entry":
        row["entry_id"] += 1
    elif reason == "disconnect":
        ui._disconnects[1].click()
    else:
        row["finished" if reason == "finish" else "retired"] = True
    tab._source.feed(deepcopy(snap))
    snap["view_local_driver"] = True
    row.update(
        handover={"count": 2, "previous": row["name"], "lap": 15}, finished=False, retired=False
    )
    tab._source.feed(deepcopy(snap))
    assert not share.pit_operator()
    assert not ui._pit_boxes[1].isChecked()


def test_two_swaps_between_frames_rotate_the_grant_even_with_identical_names(rig):
    tab = rig.tab
    share, snap, row = _relay(rig)
    device = share._devices[1]
    old = tab._server.pits.grant(device)
    row.update(handover={"count": 2, "previous": row["name"], "lap": 22})
    tab._source.feed(deepcopy(snap))
    assert share.pit_operator() == 1 and not share._driver_away
    assert not tab._server.pits.matches(device, "Bearer " + old)


def test_off_until_requested_and_local_sharing_cannot_overlap(rig, monkeypatch):
    tab, panel = rig.tab, rig.invitation
    assert not tab.is_serving() and panel.isHidden()
    assert not panel._toggle.isChecked() and not panel.active
    tab._serve.click()
    assert not panel.isHidden() and not tab._lan.isChecked()
    assert panel._form.isHidden() and not panel._timer.isActive()
    assert set(panel.findChildren(QLineEdit)) == {panel._code, panel._address}
    assert panel._address.isReadOnly()
    with monkeypatch.context() as local:
        local.setattr(tab._server, "on_lan", lambda: True)
        panel.sync(False)
        assert not panel._toggle.isEnabled()
        panel._toggle.click()
        assert not panel._toggle.isChecked()
    panel.sync(False)
    panel._toggle.click()
    assert not panel._form.isHidden() and not panel._video.isChecked()
    assert not panel._audio.isChecked() and not panel._audio.isEnabled()
    monkeypatch.setattr(tab._server, "game_video_status", lambda: (True, ""))
    panel._create.click()
    assert not panel.active and panel._status.text() == tr("Stop local video sharing first.")
    rig.tunnel.assert_not_called()
    rig.clipboard.setText.assert_not_called()


def test_missing_saved_connector_falls_back_to_detection_or_download(rig):
    panel = rig.invitation
    rig.tab._serve.click()
    previous = str(rig.exe.with_name("cloudflared.exe"))
    remote_invitation.settings().setValue(remote_invitation._TOOL_KEY, previous)
    detect = remote_invitation.find_cloudflared
    detect.return_value = None
    panel._toggle.click()
    detect.assert_called_once_with(previous)
    assert not panel._download.isHidden() and not panel._pick.toolTip()
    panel._toggle.click()
    detect.return_value = rig.exe
    _start(rig)
    assert panel._download.isHidden() and panel._pick.toolTip() == str(rig.exe)
    assert remote_invitation.settings().value(remote_invitation._TOOL_KEY) == str(rig.exe)


@pytest.mark.parametrize("cancel", ["collapse", "page", "mode"])
def test_cancel_before_creating_a_link_clears_the_media_choice(rig, cancel):
    tab, panel = rig.tab, rig.invitation
    tab._serve.click()
    panel._toggle.click()
    panel._video.click()
    panel._audio.click()
    panel._permit.click()
    assert panel._video.isChecked() and panel._audio.isChecked() and panel._permit.isChecked()
    if cancel == "collapse":
        panel._toggle.click()
    elif cancel == "page":
        tab._serve.click()
        tab._serve.click()
    else:
        _engineer(tab, _driver())
    rig.tunnel.assert_not_called()
    share = _start(rig)
    assert not share._video_enabled and not share._audio_enabled
    assert not panel._video.isChecked() and not panel._audio.isChecked()
    assert not panel._permit.isChecked() and panel._promise is None
    assert not panel._audio.isEnabled()


@pytest.mark.parametrize(("video", "audio"), [(False, False), (True, False), (True, True)])
def test_invitation_shares_only_the_selected_stream_and_resets_on_stop(rig, video, audio):
    tab, panel = rig.tab, rig.invitation
    tab._serve.click()
    panel._toggle.click()
    panel._video.click()
    assert panel._audio.isEnabled()
    panel._audio.click()
    panel._video.click()
    assert not panel._audio.isChecked() and not panel._audio.isEnabled()
    panel._video.setChecked(video)
    panel._audio.setChecked(audio)
    share = _start(rig)
    assert not tab._lan.isEnabled() and tab._video.isHidden() and tab._video_audio.isHidden()
    assert not panel._toggle.isEnabled() and panel._form.isHidden()
    assert not share._engineer
    assert share._video_enabled == video and share._audio_enabled == audio
    assert not share.devices
    assert panel.spectator_video is video
    assert not panel.spectator_streaming
    rig.clipboard.setText.assert_not_called()
    panel._copy.click()
    rig.clipboard.setText.assert_called_once_with(_ORIGIN + share._prefix)
    assert "#camera=" not in panel._url
    assert panel._copy.text() == tr("Copied")
    panel._stop.click()
    assert not panel.active and not panel._timer.isActive() and not panel._url
    assert not panel.spectator_streaming
    assert panel._pairing.isHidden() and panel._copy.isHidden()
    assert not panel._video.isChecked() and not panel._audio.isChecked()
    assert tab._lan.isEnabled() and not tab._video.isHidden()
    assert tab.is_serving() and not share._thread.is_alive()
    rig.tunnel.return_value.close.assert_called_once_with()


def test_spectator_streaming_tracks_the_granted_viewer_without_camera_permissions(rig):
    tab, panel = rig.tab, rig.invitation
    tab._serve.click()
    panel._toggle.click()
    panel._video.setChecked(True)
    share = _start(rig)
    _, data, ticket = share._pair("request", "")
    assert share.approve(data["code"])
    assert share._pair("check", ticket)[0] == 200
    assert not share.camera_allowed and not panel.spectator_streaming
    share._devices[1].video = Mock(streaming=True)
    assert panel.spectator_streaming
    share.disconnect(1)
    assert not panel.spectator_streaming


def test_guest_reads_the_code_and_studio_accepts_a_leading_zero_only_after_six_digits(rig):
    panel = rig.invitation
    rig.tab._serve.click()
    share = _start(rig)
    status, data, ticket = share._pair("request", "")
    assert status == 200 and data == {"code": "012345", "expires": 120}
    assert not share.approved and not panel._approve.isEnabled()
    panel._code.setText("999999")
    panel._approve.click()
    assert not share.approved and not panel._approve.isEnabled()
    assert not panel._code.text().strip()
    assert panel._instructions.text() == tr("Invalid or expired code. Check with your guest.")
    QTest.keyClicks(panel._code, "01234")
    assert not panel._approve.isEnabled()
    QTest.keyClicks(panel._code, "5")
    assert panel._code.text() == "012 345" and panel._approve.isEnabled()
    QTest.keyClick(panel._code, Qt.Key.Key_Return)
    assert share.approved and panel._copy.isHidden() and panel._pairing.isHidden()
    assert not panel._code.text().strip() and not panel._approve.isEnabled()
    assert share._pair("check", ticket)[:2] == (200, {"approved": True})
    assert share._pair("request", "")[0] == 403
    assert panel._status.text() == tr("Waiting for the authorized browser…")
    assert "012345" not in panel._url


def test_expired_code_and_unpaired_link_never_authorize_a_browser(rig):
    rig.tab._serve.click()
    panel = rig.invitation
    share = _start(rig)
    _, data, _ = share._pair("request", "")
    rig.clock.return_value += 120
    panel._code.setText(data["code"])
    panel._approve.click()
    assert not share.approved and not panel._approve.isEnabled()
    assert not panel._pairing.isHidden()
    rig.clock.return_value += 480
    panel._check()
    assert not panel.active and not panel._url and panel._copy.isHidden()
    assert panel._status.text() == tr("This invitation expired. Create a new link.")
    rig.tunnel.return_value.close.assert_called_once_with()


def test_expiring_a_request_clears_its_digits_before_the_next_guest(rig):
    panel = rig.invitation
    rig.tab._serve.click()
    share = _start(rig)
    _, data, ticket = share._pair("request", "")
    panel._check()
    panel._code.setText(data["code"])
    assert panel._approve.isEnabled()
    rig.clock.return_value += 120
    panel._check()
    assert not panel._code.text().strip() and not panel._approve.isEnabled()
    assert share._pair("check", ticket)[0] == 410
    _, fresh, new_ticket = share._pair("request", "")
    panel._check()
    QTest.keyClicks(panel._code, fresh["code"])
    panel._approve.click()
    assert share._pair("check", new_ticket)[0] == 200


def test_internet_spectator_revokes_existing_local_camera_control_and_never_grants_it_back(
    rig, monkeypatch
):
    tab = rig.tab
    feed = Mock(target=("127.0.0.1", 29999))
    feed.take.return_value = None
    monkeypatch.setattr(observer_tab, "SpectatorFeed", lambda *_: feed)
    tab.set_insim_target(*feed.target)
    tab._serve.click()
    tab.set_camera_overlay(True)
    tab._poll.stop()
    tab._control.click()
    assert tab._control_key and tab._control_url()
    share = _start(rig)
    assert not tab._control_key and not tab._control_url()
    assert not tab._control.isChecked() and not tab._control.isEnabled()
    assert not tab._control.isHidden() and not tab._control_hint.isHidden()
    assert tab._control_copy.isHidden()
    assert tab._server.remote_document(share._session, "/camera.json") is None
    tab._sync_permission()
    tab._control.click()
    assert not tab._control_key and not tab._control_url()
    assert not tab._control.isHidden() and not tab._control.isEnabled()
    assert not tab._control.isChecked() and tab._control_copy.isHidden()
    rig.invitation._stop.click()
    assert tab._control.isEnabled() and not tab._control.isChecked() and not tab._control_key


def test_progress_address_and_code_request_are_distinct_steps(rig):
    tab, panel = rig.tab, rig.invitation
    tab._serve.click()
    panel._toggle.click()
    connector = rig.tunnel.return_value
    connector.status.return_value = ("", "")
    connector.waiting_dns = False
    panel._create.click()
    panel._check()
    assert panel._step.text().startswith("1") and not panel._progress.isHidden()
    assert panel._toggle.isHidden() and panel._address.isHidden()
    connecting = panel._status.text()
    connector.waiting_dns = True
    panel._check()
    assert panel._status.text() != connecting
    connector.status.return_value = (_ORIGIN, "")
    panel._check()
    assert panel._step.text().startswith("2") and panel._progress.isHidden()
    assert panel._address.text() == panel._url and not panel._address.isHidden()
    title = panel._code_title.text()
    assert title.startswith("3")
    _, data, _ = panel._share._pair("request", "")
    panel._check()
    assert panel._code_title.text() != title and data["code"] not in panel._code_title.text()
    panel._code.setText(data["code"])
    panel._approve.click()
    assert panel._address.isHidden() and not panel._address.text()
    assert panel._code_title.isHidden() and not panel._stop.isHidden()


@pytest.mark.parametrize("reason", ["untick", "capture", "permission", "stop"])
def test_remote_manual_camera_requires_explicit_consent_even_without_overlay(
    rig, monkeypatch, reason
):
    tab, panel = rig.tab, rig.invitation
    feed = Mock(target=("127.0.0.1", 29999))
    feed.take.return_value = None
    monkeypatch.setattr(observer_tab, "SpectatorFeed", lambda *_: feed)
    tab.set_insim_target(*feed.target)
    tab._serve.click()
    tab._poll.stop()
    share = _start(rig)
    snap = real_snapshot(
        insim_connected=True,
        camera_allowed=True,
        camera_token=12,
        camera_target=2,
        camera_view=3,
        spectator_replay=True,
    )
    tab._publish(snap)
    assert panel._camera.isHidden() and not share.camera_allowed
    _, data, ticket = share._pair("request", "")
    panel._code.setText(data["code"])
    panel._approve.click()
    assert not panel._camera.isEnabled()
    assert share._pair("check", ticket)[0] == 200
    panel._check()
    assert not panel._camera.isHidden() and not panel._camera.isChecked()
    assert tab._panel is None
    panel._camera.click()
    assert share.camera_allowed and not tab._control_key
    tab._publish(snap)
    feed.request_camera.assert_not_called()
    monkeypatch.setattr(
        share, "take_camera_command", Mock(return_value={"token": 12, "plid": 7, "view": 2})
    )
    tab._publish(snap)
    feed.request_camera.assert_called_once_with(12, 7, 2)
    if reason == "untick":
        panel._camera.click()
    elif reason == "capture":
        tab._runner.running = True
        tab._publish(snap)
    elif reason == "permission":
        tab._publish({**snap, "camera_allowed": False})
    else:
        panel._stop.click()
    assert not share.camera_allowed and not panel._camera.isChecked()
    if reason in ("capture", "permission"):
        assert not panel._camera.isEnabled() and not panel._camera_note.isHidden()
        assert panel._camera_note.text() == tr(
            "Available when LFS allows spectator cameras and capture is off."
        )
        assert panel._camera.accessibleDescription() == panel._camera_note.text()
    feed.cancel_camera.assert_called()
    feed.request_replay.assert_not_called()
    assert panel.active == (reason != "stop")


def test_spectator_link_can_never_be_promoted_to_private_driver_telemetry(rig):
    tab = rig.tab
    tab._serve.click()
    tab._source.feed(_driver())
    assert tab._engineer.isEnabled() and tab._spectator.isChecked()
    share = _start(rig)
    state = tab._server.remote_document(share._session, "/state.json")
    assert json.loads(state)["me"] is None
    tab._engineer.click()
    assert tab._engineer.isChecked() and rig.invitation._engineer
    assert not rig.invitation.active and not share._thread.is_alive()
    assert tab._server.remote_document(share._session, "/state.json") is None
    assert tab._server.remote_session(True) is not None
    rig.tunnel.return_value.close.assert_called_once_with()


@pytest.mark.parametrize("reason", ["mode", "page", "shutdown"])
def test_engineer_requires_verified_local_data_and_cannot_reuse_a_revoked_invitation(rig, reason):
    tab, panel = rig.tab, rig.invitation
    tab._serve.click()
    tab._source.feed(real_snapshot())
    tab._engineer.click()
    assert not tab._engineer.isEnabled() and not panel._engineer
    assert tab._server.remote_session(True) is None
    _engineer(tab, _driver(session_generation=1))
    assert panel._engineer and tab._server.remote_session(True) is not None
    share = _start(rig)
    assert share._engineer
    state = tab._server.remote_document(share._session, "/state.json")
    assert json.loads(state)["me"] is not None
    _, data, ticket = share._pair("request", "")
    panel._code.setText(data["code"])
    panel._approve.click()
    assert share._pair("check", ticket)[0] == 200
    if reason == "mode":
        tab._spectator.click()
    elif reason == "page":
        tab._serve.click()
    else:
        tab.shutdown()
    assert not panel.active and not panel._timer.isActive()
    assert not share._thread.is_alive() and not panel._url
    assert tab._server.remote_document(share._session, "/state.json") is None
    assert share.status()[0] == ""
    rig.tunnel.return_value.close.assert_called_once_with()


@pytest.mark.parametrize("interruption", ["driver", "stale", "session", "grid"])
def test_engineer_waits_across_restarts_without_promoting_a_spectator(rig, interruption):
    tab, panel = rig.tab, rig.invitation
    tab._serve.click()
    if interruption == "grid":
        tab._runner.running = True
        tab._source.feed(real_snapshot(insim_connected=True, standings=[]))
        panel._toggle.click()
        assert not panel._before_start.isHidden() and not panel._before_start.isChecked()
        panel._before_start.click()
    else:
        _engineer(tab, _driver(session_generation=1))
    share = _start(rig)
    _, data, ticket = share._pair("request", "")
    panel._code.setText(data["code"])
    panel._approve.click()
    assert share._pair("check", ticket)[0] == 200
    assert tab._engineer.isChecked() and panel.keeps_engineer
    if interruption == "driver":
        tab._source.feed(dict(_driver(session_generation=1), view_local_driver=False))
    elif interruption == "stale":
        tab._source._lose_data()
    if interruption != "session":
        waiting = json.loads(tab._server.remote_document(share._session, "/state.json"))
        assert waiting["session"]["waiting_driver"] and waiting["me"] is None
        assert not waiting["rows"] and not tab._engineer.isEnabled()
    tab._source.feed(_driver(session_generation=2))
    state = json.loads(tab._server.remote_document(share._session, "/state.json"))
    assert state["me"] and state["live"] and not state["session"].get("waiting_driver")
    assert panel._share is share and panel.active and share.approved
    rig.tunnel.return_value.close.assert_not_called()
    tab._source._lose_data()
    panel._stop.click()
    assert not panel.active and tab._spectator.isChecked()
    tab._source.feed(_driver(session_generation=3))
    assert not tab._engineer.isChecked()
    assert tab._server.remote_document(share._session, "/state.json") is None


def test_engineer_can_pair_before_joining_a_populated_grid_and_leave_while_waiting(rig):
    tab, panel = rig.tab, rig.invitation
    tab._serve.click()
    tab._runner.running = True
    tab._source.feed(real_snapshot(insim_connected=True, view_local_driver=False))
    panel._toggle.click()
    assert not panel._before_start.isHidden() and not panel._before_start.isChecked()
    panel._before_start.click()
    share = _start(rig)
    state = json.loads(tab._server.remote_document(share._session, "/state.json"))
    assert not state["rows"] and state["session"]["waiting_driver"]
    share._left.set()
    panel._check()
    assert not panel.active and tab._spectator.isChecked()
    tab._source.feed(_driver(session_generation=1))
    assert tab._server.remote_session(True) is None
    assert tab._server.remote_document(share._session, "/state.json") is None


@pytest.fixture
def host_camera(rig, monkeypatch):
    tab = rig.tab
    feed = Mock(target=("127.0.0.1", 29999))
    feed.take.return_value = None
    monkeypatch.setattr(observer_tab, "SpectatorFeed", lambda *_: feed)
    tab.set_insim_target(*feed.target)
    tab._serve.click()
    tab._poll.stop()
    assert tab._host_camera.isHidden() and tab._panel is None
    snap = real_snapshot(
        insim_connected=True,
        camera_allowed=True,
        camera_token=12,
        camera_target=2,
        camera_view=0,
    )
    tab._publish(snap)
    assert not tab._host_camera.isHidden()
    feed.request_camera.assert_not_called()
    return feed, snap


def _pair_spectator(rig):
    share = _start(rig)
    _, data, ticket = share._pair("request", "")
    rig.invitation._code.setText(data["code"])
    rig.invitation._approve.click()
    assert share._pair("check", ticket)[0] == 200
    rig.invitation._check()
    assert not share.camera_allowed
    return share


@pytest.mark.parametrize("ended_by", ["host", "guest"])
def test_reopening_an_invitation_starts_without_previous_permissions(rig, host_camera, ended_by):
    panel = rig.invitation
    panel._toggle.click()
    panel._video.click()
    panel._audio.click()
    first = _pair_spectator(rig)
    panel._camera.click()
    assert first.camera_allowed and first._audio_enabled
    video = first._devices[1].video = Mock(streaming=True)
    assert panel.spectator_streaming
    if ended_by == "host":
        panel._stop.click()
    else:
        assert first.disconnect(1, expected=first._devices[1])
        panel._check()
    video.close.assert_called_once_with()
    rig.tunnel.return_value.close.assert_called_once_with()
    assert not first._thread.is_alive() and first._server.fileno() == -1
    assert not first.camera_allowed and not panel._timer.isActive()
    rig.tunnel.reset_mock()
    second = _pair_spectator(rig)
    assert second._prefix != first._prefix and not second._video_enabled
    assert not panel._camera.isChecked() and not panel.spectator_streaming


@pytest.mark.parametrize("sharing", [False, True])
def test_host_changes_driver_and_view_without_overlay_or_guest_permission(
    rig, host_camera, sharing
):
    tab, host = rig.tab, rig.tab._host_camera
    feed, snap = host_camera
    share = _pair_spectator(rig) if sharing else None
    tab._publish(snap)
    assert not host.isHidden() and host._driver.isEnabled() and host._views[0].isChecked()
    assert tab._panel is None and not tab._control_key
    feed.request_camera.assert_not_called()
    host._driver.activated.emit(1)  # Second in the recorded standings, PLID 7.
    feed.request_camera.assert_called_once_with(12, 7, 255)
    tab._publish(dict(snap, camera_target=7))
    assert host._driver.currentIndex() == 1
    feed.request_camera.reset_mock()
    host._views[3].click()
    feed.request_camera.assert_called_once_with(12, 7, 3)
    tab._publish(dict(snap, camera_target=7, camera_view=3))
    assert host._views[3].isChecked()
    feed.request_replay.assert_not_called()
    if share:
        assert share.approved and not share.camera_allowed


@pytest.mark.parametrize("sharing", [False, True])
def test_host_browser_can_direct_without_overlay_and_loses_access_on_handover(
    rig, host_camera, sharing, monkeypatch
):
    tab = rig.tab
    opened = []
    monkeypatch.setattr(observer_tab, "QDesktopServices", Mock(openUrl=opened.append))
    feed, snap = host_camera
    share = _pair_spectator(rig) if sharing else None
    tab._publish(snap)
    assert tab._panel is None and tab._control.isEnabled() and not tab._control_key
    tab._open.click()
    key, page = tab._control_key, tab.addresses()[0]
    assert key and page.startswith("http://127.0.0.1:")
    assert opened[-1].toString() == f"{page}#camera={key}"
    assert tab._hide_floating.isHidden()
    tab._publish(snap)
    request = {"token": 12, "plid": 7, "view": 2}
    assert _request(tab._server, command=request)[0] == 403
    assert _request(tab._server, key, request)[0] == 200
    tab._publish(snap)
    feed.request_camera.assert_called_once_with(12, 7, 2)
    if share:
        assert not tab._control_url() and tab._control_copy.isHidden()
        assert not share.camera_allowed
        rig.invitation._camera.click()
        assert share.camera_allowed and not tab._control.isEnabled()
        # The guest directs now. This PC only watches until they give it back.
        tab._open.click()
        assert opened[-1].toString() == page
    else:
        _engineer(tab, _driver())
        assert tab._engineer.isChecked() and tab._direct is None
    assert not tab._control_key
    assert _request(tab._server, key, request)[0] == 403
    feed.request_camera.assert_called_once()


def test_capture_start_discards_a_pending_local_browser_cut_with_overlay(rig, host_camera):
    tab = rig.tab
    feed, snap = host_camera
    tab.set_camera_overlay(True)
    tab._control.click()
    tab._publish(snap)
    feed.request_camera.reset_mock()
    key = tab._control_key
    request = {"token": 12, "plid": 7, "view": 2}
    assert _request(tab._server, key, request)[0] == 200
    tab._runner.running = True
    tab._panel_command(request)
    tab._publish(snap)
    feed.request_camera.assert_not_called()
    assert not tab._control_key and not tab._control.isEnabled()
    assert _request(tab._server, key, request)[0] == 403


@pytest.mark.parametrize("loss", ["permission", "token", "capture", "engineer", "page"])
def test_host_selector_rejects_stale_clicks_when_unavailable(rig, host_camera, loss):
    tab, host = rig.tab, rig.tab._host_camera
    feed, snap = host_camera
    if loss == "permission":
        tab._publish(dict(snap, camera_allowed=False))
    elif loss == "token":
        tab._publish(dict(snap, camera_token=None))
    elif loss == "capture":
        tab._runner.running = True
        host._views[3].click()  # Capture started between two spectator frames.
        tab._publish(snap)
    elif loss == "engineer":
        _engineer(tab, _driver())
    else:
        tab._serve.click()
    assert host.isHidden()
    host._driver.activated.emit(1)
    host._views[3].click()
    feed.request_camera.assert_not_called()


def test_host_cut_discards_a_queued_guest_cut_without_revoking_permission(rig, host_camera):
    tab, host = rig.tab, rig.tab._host_camera
    feed, snap = host_camera
    share = _pair_spectator(rig)
    rig.invitation._camera.click()
    tab._publish(snap)
    assert share.camera_allowed and not host.isHidden()
    feed.request_camera.assert_not_called()
    with share._lock:
        camera = share._guest_camera
        guest = {"token": 12, "plid": 7, "view": 2}
        assert camera.queue(guest, camera.revision, camera.expires)
    host._views[3].click()
    assert camera.pending is None
    tab._publish(snap)  # The host cut has not yet been confirmed by LFS.
    feed.request_camera.assert_called_once_with(12, 2, 3)
    assert share.camera_allowed and rig.invitation.active


@pytest.mark.parametrize("engineer", [False, True])
def test_pairing_and_device_permissions_fit_narrow_and_wide_panels(qapp, rig, engineer):
    from PySide6.QtWidgets import QScrollArea

    tab, ui = rig.tab, rig.invitation
    tab.resize(450, 640)
    tab.show()
    if engineer:
        share, _, _ = _relay(rig)
    else:
        tab._serve.click()
        share = _pair_spectator(rig)
    ui._add.click()
    _, data, ticket = share._pair("request", "")
    ui._check()
    qapp.processEvents()
    qapp.processEvents()
    scroll = tab.findChild(QScrollArea)
    assert not scroll.horizontalScrollBar().maximum()
    assert ui._code_title.buddy() is ui._code
    assert ui._instructions.y() > ui._code.geometry().bottom()
    assert ui._instructions.height() >= ui._instructions.heightForWidth(ui._instructions.width())
    assert ui._approve.width() >= ui._approve.sizeHint().width()
    assert ui._pairing.rect().contains(ui._instructions.geometry())
    ui._code.setText(data["code"])
    ui._approve.click()
    assert share._pair("check", ticket)[0] == 200
    ui._check()
    first, second = ui._device_rows.values()
    for width in (1000, 450, 1000):
        tab.resize(width, 640)
        qapp.processEvents()
        qapp.processEvents()
        assert not scroll.horizontalScrollBar().maximum()
        if width == 450:
            assert second.y() > first.geometry().bottom()
        else:
            assert second.x() > first.geometry().right()
        for number in (1, 2):
            permission = (ui._pit_boxes if engineer else ui._cameras)[number]
            # Long permissions may wrap. The full label and check mark must
            # fit inside the card at either width, including after a resize.
            assert permission.isVisible()
            assert permission.width() >= permission.minimumSizeHint().width()
            assert permission.height() >= permission.heightForWidth(permission.width())
            assert ui._device_rows[number].rect().contains(permission.geometry())
            assert permission.isChecked() == (engineer and number == 1)
            assert permission.text() in permission.accessibleName()
            note = ui._pits_note if engineer else ui._camera_note
            assert note.isVisible() and note.text()
            assert permission.accessibleDescription() == note.text()
            assert ui._disconnects[number].isVisible()


def test_the_permission_ticked_before_inviting_fits_narrow_and_wide_panels(qapp, rig):
    from PySide6.QtWidgets import QScrollArea

    tab, ui = rig.tab, rig.invitation
    tab.show()
    tab._serve.click()
    ui._toggle.click()
    scroll, box = tab.findChild(QScrollArea), ui._permit
    # One box for both roles, with the permission of the guest that is invited.
    for before, permission in (
        (False, "Let my guest choose the LFS driver and camera"),
        (True, "Let this engineer manage my pit stops (F12)"),
    ):
        ui._before_start.setChecked(before)
        assert box.text() == tr(permission)
        for language in AVAILABLE_LANGS:
            box.setText(tr(permission, language=language))
            for width in (1000, 450, 1000):
                tab.resize(width, 640)
                qapp.processEvents()
                qapp.processEvents()
                assert box.isVisible() and not scroll.horizontalScrollBar().maximum()
                assert box.width() >= box.minimumSizeHint().width()
                assert box.height() >= box.heightForWidth(box.width())
                assert box.parentWidget().rect().contains(box.geometry())
        assert box.accessibleDescription() == box.toolTip()


def test_add_device_uses_same_link_but_separate_approval_and_camera(rig, host_camera):
    tab, ui = rig.tab, rig.invitation
    _, snap = host_camera
    share = _pair_spectator(rig)
    ui._check()
    link = ui._url
    assert ui._address.isHidden() and not ui._add.isHidden()
    ui._camera.click()
    assert share.operator == 1
    assert tr("Device 1") in ui._scope.text() and tr("Director") in ui._scope.text()
    assert ui._scope.text() != tab._control_hint.text()
    ui._add.click()
    assert ui._address.text() == link and not ui._pairing.isHidden()
    assert not ui._device_rows[1].isHidden() and ui._device_rows[2].isHidden()
    _, data, ticket = share._pair("request", "")
    assert data["code"] == "654321" and not share.devices.get(2)
    ui._code.setText(data["code"])
    ui._approve.click()
    assert share._pair("check", ticket)[0] == 200
    ui._check()
    assert not ui._device_rows[2].isHidden() and ui._add.isHidden()
    assert not ui._cameras[2].isChecked() and share.operator == 1
    ui._cameras[2].click()
    assert share.operator == 2 and not ui._camera.isChecked()
    assert tr("Device 2") in ui._scope.text() and tr("Device 1") not in ui._scope.text()
    ui._disconnects[1].click()
    assert ui.active and share.operator == 2 and not ui._add.isHidden()
    assert ui._device_rows[1].isHidden() and not ui._device_rows[2].isHidden()
    tab._publish(snap)
    assert not tab._host_camera.isHidden()
    ui._disconnects[2].click()
    assert not ui.active and not share.camera_allowed and not ui._cameras[2].isChecked()


def test_cancelling_a_second_device_keeps_the_first_grant(rig, host_camera):
    ui = rig.invitation
    share = _pair_spectator(rig)
    ui._check()
    ui._add.click()
    _, data, ticket = share._pair("request", "")
    ui._add.click()
    assert not share.approve(data["code"]) and share._pair("check", ticket)[0] == 403
    assert list(share.devices) == [1] and ui.active and ui._address.isHidden()


def test_cancel_after_expiry_does_not_reopen_the_link(rig, host_camera):
    ui = rig.invitation
    share = _pair_spectator(rig)
    ui._add.click()
    assert ui._add.text() == tr("Cancel")
    rig.clock.return_value += 600  # Expired just before the next refresh.
    ui._add.click()
    assert not share.inviting and ui._add.text() == tr("Add device")
    assert share._pair("request", "")[0] == 403


def test_revoke_a_second_approval_before_its_browser_returns(rig, host_camera):
    ui = rig.invitation
    share = _pair_spectator(rig)
    ui._camera.click()
    ui._add.click()
    _, data, ticket = share._pair("request", "")
    ui._code.setText(data["code"])
    ui._approve.click()
    assert share.joining == 2 and not ui._cameras[2].isEnabled()
    assert ui._disconnects[2].text() == tr("Cancel")
    ui._disconnects[2].click()
    assert share._pair("check", ticket)[0] == 403
    assert not share.joining and not share.inviting and share.operator == 1
    assert ui._device_rows[2].isHidden() and not ui._add.isHidden() and ui.active


def _arrive(rig, share, number=1):
    """Approve the code of a guest and let its browser return."""
    ui = rig.invitation
    if number == 2:
        ui._add.click()
    _, data, ticket = share._pair("request", "")
    ui._code.setText(data["code"])
    ui._approve.click()
    assert share._pair("check", ticket)[0] == 200
    share._devices[number].last_request = rig.clock()
    ui._check()


def test_camera_promised_in_the_invitation_reaches_the_first_guest_once(rig, host_camera):
    tab, ui = rig.tab, rig.invitation
    _, snap = host_camera
    alone = tr("Only you direct the camera until you allow it.")
    ui._toggle.click()
    assert not ui._permit.isHidden() and not ui._permit.isChecked() and alone in ui._scope.text()
    assert ui._permit.text() == ui._camera.text()
    assert ui._permit.accessibleDescription() == ui._permit.toolTip() != ""
    ui._permit.click()
    assert alone not in ui._scope.text()
    tab._publish(dict(snap, camera_allowed=False))
    share = _start(rig)
    assert ui._form.isHidden() and alone not in ui._scope.text()
    _arrive(rig, share)
    # LFS offers no camera yet. The tick is already there and can be taken back.
    assert ui._camera.isChecked() and ui._camera.isEnabled() and not share.camera_allowed
    assert not tab._remote.camera_operator
    rig.clock.return_value += 6
    ui._check()
    tab._publish(snap)
    assert ui._camera.isChecked() and not share.camera_allowed  # Their browser is not here.
    tab._publish(dict(snap, camera_allowed=False))
    tab._publish(snap)
    share._devices[1].last_request = rig.clock()
    ui._check()
    assert share.operator == 1 and ui._camera.isChecked()
    assert tr("Device 1") in ui._scope.text() and not tab._control.isEnabled()
    # From here it is a permission like any other. It never comes back alone.
    ui._camera.click()
    assert not share.camera_allowed and not ui._camera.isChecked()
    tab._publish(snap)
    ui._check()
    assert not share.camera_allowed and not ui._camera.isChecked() and alone in ui._scope.text()


def test_closing_a_link_that_nobody_used_forgets_the_promised_camera(rig, host_camera):
    ui = rig.invitation
    alone = tr("Only you direct the camera until you allow it.")
    ui._toggle.click()
    ui._permit.click()
    _start(rig)
    assert alone not in ui._scope.text()
    ui._stop.click()
    assert not ui._permit.isHidden() and not ui._permit.isChecked()
    assert alone in ui._scope.text()


@pytest.mark.parametrize("change", ["untick", "leave", "other", "stop"])
def test_promised_camera_never_passes_to_somebody_else(rig, host_camera, change):
    tab, ui = rig.tab, rig.invitation
    _, snap = host_camera
    ui._toggle.click()
    ui._permit.click()
    share = _start(rig)
    tab._publish(dict(snap, camera_allowed=False))
    _arrive(rig, share)
    assert ui._camera.isChecked() and not share.camera_allowed
    if change == "untick":
        ui._camera.click()
        expected = 0
    elif change == "leave":
        _arrive(rig, share, 2)
        assert ui._camera.isChecked() and not ui._cameras[2].isChecked()
        ui._disconnects[1].click()
        expected = 0
    elif change == "other":
        _arrive(rig, share, 2)
        rig.clock.return_value += 6
        share._devices[2].last_request = rig.clock()
        tab._publish(snap)
        ui._check()
        ui._cameras[2].click()  # The first guest is away and the host chooses the second.
        assert not ui._camera.isChecked()
        share._devices[1].last_request = rig.clock()
        expected = 2
    else:
        ui._stop.click()
        rig.tunnel.reset_mock()
        rig.tunnel.return_value.status.return_value = (_ORIGIN, "")
        share = _start(rig)
        _arrive(rig, share)
        expected = 0
    tab._publish(snap)
    ui._check()
    assert share.operator == expected
    assert [n for n, box in ui._cameras.items() if box.isChecked()] == [expected] * bool(expected)


def test_an_engineer_invited_before_driving_gets_the_promised_pits_as_the_race_starts(rig):
    tab, ui = rig.tab, rig.invitation
    tab._runner.running = True
    tab.set_insim_target("127.0.0.1", 29999)
    tab._serve.click()
    tab._source.feed(real_snapshot(insim_connected=True, standings=[]))
    ui._toggle.click()
    ui._permit.click()
    camera = ui._permit.text()
    ui._before_start.click()
    # Allowing the camera says nothing about the pits.
    assert not ui._permit.isChecked() and ui._permit.text() == ui._pit_boxes[1].text() != camera
    ui._permit.click()
    share = _start(rig)
    _arrive(rig, share)
    box = ui._pit_boxes[1]
    assert box.isChecked() and box.isEnabled() and not share.pit_operator()
    snap = _driver(session_generation=1, session_mode="race", track="SO4", view_car_id="XFG")
    tab._source.feed(snap)
    assert share.pit_operator() == 1 and box.isChecked() and not share.camera_allowed
    # Another race needs another tick, also after a promise.
    tab._source.feed({**snap, "session_generation": 2})
    ui._check()
    assert not share.pit_operator() and not box.isChecked()


def test_an_engineer_loses_the_promised_pits_when_the_driver_takes_them_back(rig):
    tab, ui = rig.tab, rig.invitation
    tab._runner.running = True
    tab.set_insim_target("127.0.0.1", 29999)
    tab._serve.click()
    tab._source.feed(real_snapshot(insim_connected=True, standings=[]))
    ui._toggle.click()
    ui._before_start.click()
    ui._permit.click()
    share = _start(rig)
    _arrive(rig, share)
    ui._pit_boxes[1].click()
    assert not ui._pit_boxes[1].isChecked()
    tab._source.feed(
        _driver(session_generation=1, session_mode="race", track="SO4", view_car_id="XFG")
    )
    ui._check()
    assert not share.pit_operator() and not ui._pit_boxes[1].isChecked()


def test_spectator_video_starts_in_auto_once_and_keeps_a_manual_selection(rig, host_camera):
    tab, ui = rig.tab, rig.invitation
    feed, snap = host_camera
    assert not tab._host_camera._auto.isChecked()
    ui._toggle.click()
    ui._video.setChecked(True)
    share = _pair_spectator(rig)
    tab._publish(snap)
    assert tab._host_camera._auto.isChecked() and not share.camera_allowed
    feed.request_camera.assert_not_called()
    tab._host_camera._driver.activated.emit(1)
    feed.request_camera.assert_called_once_with(12, 7, 255)
    tab._publish(dict(snap, camera_target=7))
    assert not tab._host_camera._auto.isChecked()
    ui._check()
    ui._camera.click()
    ui._add.click()
    tab._publish(dict(snap, camera_target=7))
    assert not tab._camera.status()["auto"] and feed.request_camera.call_count == 1
    ui._stop.click()
    tab._publish(snap)
    assert not tab._camera.status()["auto"]


def test_floating_camera_defaults_to_auto_and_host_can_turn_it_off(rig, host_camera):
    tab = rig.tab
    feed, snap = host_camera
    tab.set_camera_overlay(True)
    snap["camera_view"] = 2
    tab._publish(snap)
    assert tab._host_camera._auto.isChecked() and tab._panel._auto.isChecked()
    tab._host_camera._auto.click()
    tab._publish(snap)
    assert not tab._host_camera._auto.isChecked() and not tab._panel._auto.isChecked()
    feed.request_camera.assert_not_called()
