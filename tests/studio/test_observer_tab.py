"""The Observer tab: whether the page is served, and where.

The tab is built over a real server, on 127.0.0.1 and on a port the
system picks (the port of the application is swapped for 0). Nothing
here listens to the network: where a test ticks "other devices" the
server is a stand-in that only notes how it was asked to start.
"""

from __future__ import annotations

import http.client
import json
import sys
from copy import deepcopy
from typing import Any, ClassVar
from unittest.mock import Mock

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry.app.observer_pit_access import PitAccess
from lfs_telemetry.appearance import custom_skin, custom_values
from lfs_telemetry.lfs_paths import settings as app_settings
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets import observer_tab
from lfs_telemetry.studio.widgets._format import format_gear
from lfs_telemetry.studio.widgets.observer_tab import (
    KEY_LAN,
    KEY_SERVE,
    ObserverTab,
    page_strings,
)
from lfs_telemetry.telemetry.observer_feed import observer_state
from lfs_telemetry.telemetry.protocol.packets import DL_ENGINE, VIEW_CAM
from tests._fake_insim import FakeInSim, is_lap, is_mci, is_npl, is_rst, is_sta, until
from tests._wire import TINY, read_cstruct
from tests.studio._live_fixtures import VIEW_PLID, dispose, real_snapshot
from tests.test_insim_client import IS_ISI
from tests.test_observer_camera_access import _request
from tests.test_observer_camera_view import _CAMERA_DOM
from tests.test_observer_server import _run_page_script


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


class _Runner:
    """The part of ``CaptureRunner`` the live reader uses."""

    def __init__(self) -> None:
        self.live_file = ""
        self.running = False
        self.last_lap_file: str | None = None

    def status(self) -> dict:
        return {"running": bool(self.live_file), "live_file": self.live_file}


@pytest.fixture(autouse=True)
def _own_settings_and_port(monkeypatch):
    from lfs_telemetry.studio.widgets import personalization

    # The image of the menu bar is the one of the window that is open: none here.
    personalization._share_image(None)
    keys = (KEY_SERVE, KEY_LAN)
    for key in keys:
        app_settings().remove(key)
    monkeypatch.setattr(observer_tab, "DEFAULT_PORT", 0)  # any free port, never a fixed one
    yield
    for key in keys:
        app_settings().remove(key)


@pytest.fixture
def tab(qapp):
    made = ObserverTab(_Runner(), SignalBus())
    try:
        yield made
    finally:
        made.shutdown()
        dispose(made)


def fetch(tab: ObserverTab, path: str) -> Any:
    port = tab._server.port()
    assert port is not None
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        connection.request("GET", path)
        answer = connection.getresponse()
        assert answer.status == 200
        return json.loads(answer.read())
    finally:
        connection.close()


def test_studio_video_is_opt_in_and_stopping_it_keeps_timing_active(tab, monkeypatch):
    monkeypatch.setattr(tab, "_game_video", True)
    monkeypatch.setattr("lfs_telemetry.app.observer_server.lan_addresses", list)
    tab._serve.setChecked(True)
    assert tab._server.game_video_status() == (False, "")
    assert not tab._video_audio.isChecked()
    tab._video_audio.setChecked(True)
    tab._video.click()
    active, code = tab._server.game_video_status()
    assert active and len(code) == 6 and code in tab._video_code.text()
    assert not tab._video_code.isHidden() and tr("Monitor") in tab._video_hint.text()
    # Without the network, the page that Studio opens connects its video alone.
    assert tr("Open in browser") in tab._video_hint.text()
    with monkeypatch.context() as lan:
        lan.setattr(tab._server, "on_lan", lambda: True)
        tab._refresh_video()
        assert tr("Open in browser") not in tab._video_hint.text()
        assert tr("Monitor") in tab._video_hint.text()
    assert fetch(tab, "/strings.json")["bc_tab"] == tr("Monitor")
    assert not tab._video_audio.isEnabled()
    assert tab._video.text() == tr("Stop video")
    assert fetch(tab, "/video.json") == {"lan": False, "game": True}
    tab._video.click()
    assert tab._server.game_video_status() == (False, "")
    assert tab._video_code.isHidden() and not tab._video_code.text()
    assert not tab._video_audio.isChecked() and tab._video_audio.isEnabled()
    assert tab.is_serving() and "session" in fetch(tab, "/state.json")


def test_lfs_audio_names_the_background_sound_option_only_while_ticked(tab, monkeypatch):
    monkeypatch.setattr(tab, "_game_video", True)
    tab._remote_active(False)
    hint = tab._audio_hint
    assert hint.isHidden() and "Sound when window is inactive" in hint.text()
    assert tab._video_audio.accessibleDescription() == hint.text()
    tab._video_audio.setChecked(True)
    assert not hint.isHidden()
    tab._remote_active(True)  # Internet sharing replaces the local video controls.
    assert tab._video_audio.isHidden() and hint.isHidden()
    tab._remote_active(False)
    assert not hint.isHidden()
    tab._video_audio.setChecked(False)
    assert hint.isHidden()
    assert page_strings()["bc_audio_background"] == hint.text()


def test_changing_studio_skin_updates_the_open_observer_without_restarting(tab):
    from lfs_telemetry.studio import theme

    original = theme.current_skin()
    tab._serve.setChecked(True)
    port = tab._server.port()
    try:
        for key, light in (("cesav", True), ("aurora", False)):
            theme._apply_skin(theme.SKINS[key, light])
            assert tab._server.port() == port
            assert fetch(tab, "/state.json")["appearance"] == {"skin": key, "light": light}
        # A skin of the user's own reaches the page too, live while it is edited.
        colours, _ = custom_values(theme.SKINS["aurora", False])
        own = custom_skin(
            "aurora", {**colours, "accent": "#ff8800"}, ("Arial", "Verdana", "Consolas")
        )
        theme.preview_skin(own)
        shared = fetch(tab, "/state.json")["appearance"]
        assert (shared["skin"], shared["light"], shared["radius"]) == ("custom", False, own.radius)
        assert shared["colours"]["--accent"] == "#ff8800" and shared["colours"]["--bg"] == own.bg
        assert shared["fonts"] == {"title": "Arial", "text": "Verdana", "figures": "Consolas"}
        assert tab._server.port() == port
    finally:
        theme._apply_skin(original)


def test_the_image_of_the_menu_bar_goes_to_the_pages_and_follows_its_changes(tab):
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QImage

    from lfs_telemetry.studio.widgets import personalization

    try:
        personalization._share_image(None)
        assert tab._server.header_image() is None
        picture = QImage(40, 20, QImage.Format.Format_ARGB32)
        picture.fill(Qt.GlobalColor.green)
        personalization._share_image(picture)
        png = personalization.header_image_png()
        assert png and tab._server.header_image() == png
        tab._serve.click()
        tab._server.set_appearance("engineer", False)
        assert fetch(tab, "/state.json")["appearance"]["image"]
        # A tab made while there is an image shares it from the start.
        other = ObserverTab(_Runner(), SignalBus())
        try:
            assert other._server.header_image() == png
        finally:
            other.shutdown()
            dispose(other)
        personalization._share_image(None)
        assert tab._server.header_image() is None
        assert "image" not in fetch(tab, "/state.json")["appearance"]
    finally:
        personalization._share_image(None)


def test_nothing_is_served_until_asked(tab):
    assert not tab.is_serving()
    assert tab.addresses() == []
    assert tr("Not served") in tab.status_text()
    assert not tab._open.isEnabled()
    assert not tab._lan.isEnabled()  # nothing to open to the network yet
    assert tab._address.text() == "" and tab._note.text() == ""


def test_ticking_the_box_serves_the_page_on_this_computer(tab):
    tab._serve.setChecked(True)
    assert tab.is_serving()
    (address,) = tab.addresses()
    assert address == f"http://127.0.0.1:{tab._server.port()}/"
    assert tr("Available") in tab.status_text()
    assert address in tab._address.text()
    assert tab._open.isEnabled() and tab._lan.isEnabled()
    assert tab._note.text() == tr("It opens on this computer only.")
    assert not tab._server.on_lan()
    assert fetch(tab, "/strings.json") == page_strings()
    assert page_strings()["log"] == tr("Actions")

    tab._serve.setChecked(False)
    assert not tab.is_serving() and tab.addresses() == []
    assert tr("Not served") in tab.status_text()


def test_the_choices_are_remembered(qapp, tab):
    tab._serve.setChecked(True)
    assert app_settings().value(KEY_SERVE) in (True, "true")
    again = ObserverTab(_Runner(), SignalBus())
    try:
        assert again._serve.isChecked() and again.is_serving()
        assert not again._lan.isChecked()
    finally:
        again.shutdown()
        dispose(again)


def _driver(**changes):
    """The recorded snapshot with a verified local human at the controls."""
    return real_snapshot(view_local_driver=True, insim_connected=True, **changes)


def _engineer(tab, snap):
    tab._source.feed(snap)
    assert tab._engineer.isEnabled()
    tab._engineer.click()
    assert tab._engineer.isChecked()


def test_pit_link_and_tank_confirmation_belong_to_one_verified_session(tab, monkeypatch):
    tab._runner.running = True
    tab.set_insim_target("127.0.0.1", 29999)
    tab._serve.click()
    monkeypatch.setattr(observer_tab, "exported_fuel", lambda snap: ("XFG", 45.0))
    snap = _driver(session_generation=1, session_mode="race", track="SO4", view_car_id="XFG")
    _engineer(tab, snap)
    assert not tab._pit_control.isHidden() and not tab._pit_control.isChecked()
    assert not tab._pit_url() and not tab._tank_confirm.isHidden()
    assert "fuel_capacity_l" not in fetch(tab, "/state.json")["me"]
    tab._tank_confirm.click()
    tab._pit_control.click()
    url = tab._pit_url()
    assert "#pits=" in url and not tab._pit_copy.isHidden()
    tab._source.feed(deepcopy(snap))
    assert fetch(tab, "/state.json")["me"]["fuel_capacity_l"] == 45.0
    assert tab._pit_url() == url
    tab._source.feed({**snap, "session_generation": 2})
    assert not tab._pit_url() and not tab._tank_confirm.isChecked()
    assert not tab._pit_control.isChecked()
    assert fetch(tab, "/state.json")["me"] is None


class _NotedFeed:
    """Stands in for the reader of the laps: notes what the tab hands it."""

    def __init__(self) -> None:
        self.offered: list[str] = []
        self.watched: list[dict] = []
        self.resets = 0
        self.closed = 0
        self.revision = 0

    def offer(self, path: str) -> None:
        self.offered.append(path)
        self.revision = 40 + len(self.offered)

    def watch(self, snapshot: dict) -> None:
        self.watched.append(snapshot)

    def reset(self) -> None:
        self.resets += 1
        self.revision = 0

    def close(self) -> None:
        self.closed += 1


def test_the_laps_of_the_capture_go_to_the_page_of_the_verified_driver_alone(tab):
    feed = tab._laps = _NotedFeed()
    tab._runner.running = True
    tab._runner.last_lap_file = "stint/a_lap01.csv"
    tab.set_insim_target("127.0.0.1", 29999)
    tab._serve.click()
    snap = _driver(session_generation=1, session_mode="race", track="SO4", view_car_id="XFG")
    # A spectator's page gets nothing of them.
    tab._source.feed(deepcopy(snap))
    assert fetch(tab, "/state.json")["me"] is None
    assert feed.offered == [] and feed.watched == [] and feed.resets > 0
    # The engineer's page is told which list of laps there is, and the reader the newest file.
    _engineer(tab, snap)
    assert feed.offered and set(feed.offered) == {"stint/a_lap01.csv"}
    assert fetch(tab, "/state.json")["me"]["laps"] == feed.revision > 40
    tab._runner.last_lap_file = "stint/a_lap02.csv"
    tab._source.feed(deepcopy(snap))
    assert feed.offered[-1] == "stint/a_lap02.csv"
    # The reader is handed every snapshot as well, whole: where the other cars are in it is
    # what their laps are made of.
    newest = deepcopy(snap)
    tab._source.feed(newest)
    assert len(feed.watched) == len(feed.offered) and feed.watched[-1] is newest
    # With the capture stopped nothing new is read, and what was read is still offered.
    tab._runner.running = False
    seen, revision = len(feed.offered), feed.revision
    tab._source.feed(deepcopy(snap))
    assert len(feed.offered) == seen == len(feed.watched)
    assert fetch(tab, "/state.json")["me"]["laps"] == revision
    # Another session, or a driver who is no longer the one verified: the laps are forgotten.
    resets = feed.resets
    tab._source.feed({**snap, "session_generation": 2})
    assert fetch(tab, "/state.json")["me"] is None
    assert feed.resets > resets and feed.revision == 0
    # The reader takes nothing in without a verified driver, whoever calls it.
    tab._owner = None
    told: dict = {"me": {"row": 0}}
    resets = feed.resets
    seen = len(feed.watched)
    tab._runner.running = True
    tab._feed_laps(snap, told)
    assert feed.resets == resets + 1 and "laps" not in told["me"]
    assert len(feed.watched) == seen
    # Closing the tab stops the reader.
    assert feed.closed == 0
    tab.shutdown()
    assert feed.closed == 1


def test_the_newest_lap_file_is_the_one_the_capture_last_said():
    from lfs_telemetry.app.capture_runner import CaptureProgress, CaptureRunner

    runner = CaptureRunner()
    assert runner.last_lap_file == ""
    progress = CaptureProgress()
    for path in ("laps/a_lap01.csv", "laps/a_lap02.csv"):
        progress.apply({"event": "lap_written", "data": {"path": path, "complete": True}})
        assert progress.last_lap_file == path
    runner._progress = progress
    assert runner.last_lap_file == "laps/a_lap02.csv"


@pytest.mark.parametrize("reason", ["duplicate", "ai", "retired", "replay"])
def test_inconsistent_driver_snapshot_drops_private_telemetry_and_pit_grant(tab, reason):
    tab._runner.running = True
    tab.set_insim_target("127.0.0.1", 29999)
    tab._serve.click()
    snap = _driver(session_generation=1, session_mode="race", track="SO4", view_car_id="XFG")
    _engineer(tab, snap)
    tab._pit_control.click()
    assert tab._pit_url()
    changed = deepcopy(snap)
    row = next(r for r in changed["standings"] if r.get("view"))
    if reason == "duplicate":
        changed["standings"].append(dict(row, view=False))
    elif reason == "replay":
        changed["spectator_replay"] = True
    else:
        row["is_ai" if reason == "ai" else "retired"] = True
    tab._source.feed(changed)
    assert fetch(tab, "/state.json")["me"] is None
    assert not tab._pit_url() and not tab._engineer.isEnabled()


def test_completed_stop_is_private_and_does_not_need_pit_control(tab):
    tab._runner.running = True
    tab._serve.click()
    snap = _driver(session_generation=1, session_mode="race", track="SO4")
    row = next(r for r in snap["standings"] if r.get("view"))
    row.update(in_pit=True, pit_stops=1, lap=4, is_ai=False, retired=False)
    snap["view_last_stop"] = {
        "plid": row["plid"],
        "num_stops": 1,
        "laps_done": 3,
        "stop_time_ms": 8420,
        "work": 2,
        "fuel_add": None,
        "tyres": [255, 255, 1, 1],
    }
    _engineer(tab, snap)
    assert not tab._pit_url()
    receipt = fetch(tab, "/state.json")["me"]["last_stop"]
    assert receipt["time_ms"] == 8420
    assert receipt["tyres"]["FL"] == "R2" and receipt["tyres"]["RR"] is None
    assert "fuel_laps" not in receipt
    out = deepcopy(snap)
    next(r for r in out["standings"] if r.get("view"))["in_pit"] = False
    out["fuel_laps_remaining"] = 12.4
    tab._source.feed(out)
    assert fetch(tab, "/state.json")["me"]["last_stop"]["fuel_laps"] == 12.4
    tab._spectator.click()
    assert fetch(tab, "/state.json")["me"] is None
    assert "last_stop" not in str(fetch(tab, "/state.json"))


def test_spectator_enables_the_page_but_private_access_is_not_restored(tab):
    assert tab._spectator.isEnabled() and tab._spectator.isChecked()
    assert not tab._engineer.isEnabled()
    tab._spectator.click()
    assert tab.is_serving() and tab._serve.isChecked()
    assert not tab._lan.isChecked()
    _engineer(tab, _driver())
    assert fetch(tab, "/state.json")["me"]
    again = ObserverTab(_Runner(), SignalBus())
    try:
        assert again._spectator.isChecked() and again.is_serving()
        again._source.feed(_driver())
        state = fetch(again, "/state.json")
        assert state["live"] and state["me"] is None
        assert len(state["rows"]) == 11
        again._engineer.click()
        assert fetch(again, "/state.json")["me"] is not None
    finally:
        again.shutdown()
        dispose(again)


def test_spectator_switch_keeps_the_public_field_and_shared_capture_intact(tab):
    tab._serve.click()
    port = tab._server.port()
    source = tab._source
    snap = _driver(num_sectors=3, view_show_lights=DL_ENGINE, pace_3_ms=105_500)
    first, camera = snap["standings"][0], snap["standings"][-1]
    first.update(pace_3_ms=101_250, penalty=1, checkpoint=[3, 1, 237_100])
    camera.update(pace_3_ms=106_300, checkpoint=[3, 1, 245_460])
    original = deepcopy(snap)
    _engineer(tab, snap)
    before = fetch(tab, "/state.json")
    assert before["me"]["warnings"] == ["engine"]
    assert before["rows"][-1]["pace_3_ms"] == 105_500
    assert before["rows"][-1]["arrow"] == "own"

    tab._spectator.click()  # Republish immediately, without a new camera packet.
    field = fetch(tab, "/state.json")
    assert field["live"] and field["me"] is None
    assert type(field["session"].pop("clock_ms")) is int
    assert field["session"] == before["session"] and field["fastest"] == before["fastest"]
    assert all(not row["me"] and row["arrow"] == "unknown" for row in field["rows"])
    assert field["rows"][-1]["pace_3_ms"] == 106_300  # public InSim pace of the former subject
    assert field["rows"][0]["pace_3_ms"] == 101_250 and field["rows"][0]["penalty"]
    for public, driver in zip(field["rows"], before["rows"], strict=True):
        for key in ("plid", "name", "pos", "lap", "speed_kmh", "x", "y", "checkpoint", "penalty"):
            assert public[key] == driver[key]
    assert source.snapshot is snap and snap == original
    assert tab._server.port() == port and source.has_viewers

    # A new LFS camera subject must not select a driver on the spectator page.
    switched = deepcopy(original)
    switched["standings"][0]["view"] = True
    switched["standings"][-1]["view"] = False
    switched["view_local_driver"] = False
    source.feed(switched)
    field = fetch(tab, "/state.json")
    assert field["me"] is None and field["rows"][0]["pace_3_ms"] == 101_250
    assert all(not row["me"] and row["arrow"] == "unknown" for row in field["rows"])
    assert not tab._engineer.isEnabled()
    tab._engineer.click()
    assert fetch(tab, "/state.json")["me"] is None
    assert tab._server.port() == port and source.snapshot is switched
    _engineer(tab, original)
    assert fetch(tab, "/state.json")["me"]["row"] == 10


def test_spectator_switch_when_stale_never_restores_a_live_camera(tab):
    tab._serve.click()
    port = tab._server.port()
    _engineer(tab, _driver(view_show_lights=DL_ENGINE))
    tab._source._lose_data()
    paused = fetch(tab, "/state.json")
    assert not paused["live"] and paused["me"] is None
    assert all(not row["me"] and row["arrow"] == "unknown" for row in paused["rows"])
    assert not tab._engineer.isEnabled() and tab._spectator.isChecked()
    tab._source.feed(_driver())
    fresh = fetch(tab, "/state.json")
    assert fresh["live"] and fresh["me"] is None
    tab._engineer.click()
    assert fetch(tab, "/state.json")["me"]["warnings"] == []
    assert tab._server.port() == port


@pytest.mark.parametrize(
    "change", [{"view_local_driver": False}, {"session_generation": 8}, {"insim_connected": False}]
)
def test_engineer_requires_a_fresh_local_identity_and_explicit_choice(tab, change):
    tab._serve.click()
    tab._source.feed(real_snapshot())
    assert not tab._engineer.isEnabled()
    _engineer(tab, _driver(session_generation=7))
    tab._source.feed({**_driver(session_generation=7), **change})
    assert tab._spectator.isChecked() and fetch(tab, "/state.json")["me"] is None
    tab._source.feed(_driver(session_generation=7))
    assert fetch(tab, "/state.json")["me"] is None


async def test_spectator_receives_a_remote_race_without_capture_or_camera_ownership(tab, qapp):
    """Only the fake InSim TCP endpoint exists. No OutSim, OutGauge or CSV."""
    async with FakeInSim() as lfs:
        tab.set_insim_target("127.0.0.1", lfs.port)
        assert tab._direct is None
        tab._spectator.click()
        conn = await lfs.connection(0)
        await until(lambda: conn.isi is not None)
        isi = read_cstruct(conn.isi, *IS_ISI)
        assert isi["Flags"] & 32 and isi["Interval"] == 100
        assert isi["UDPPort"] == 0 and isi["Admin"] == bytes(16)
        await conn.send(
            is_rst(),
            is_sta(view_plid=2),
            is_npl(2, ptype=4, pname=b"First"),
            is_npl(7, ptype=4, pname=b"Second"),
            is_mci(2, 7),
        )

        def received(lap_ms=None):
            qapp.processEvents()
            state = tab._last_state
            return bool(
                state
                and state["live"]
                and len(state["rows"]) == 2
                and state["rows"][0]["last_ms"] == lap_ms
            )

        await until(received)
        first = fetch(tab, "/state.json")
        assert first["me"] is None and not tab._engineer.isEnabled()
        assert first["session"]["track"] == "BL1"
        assert [r["name"] for r in first["rows"]] == ["First", "Second"]
        await conn.send(is_sta(view_plid=7), is_lap(2, ltime=72345), is_mci(2, 7, lap=2))
        await until(lambda: received(72345))
        field = fetch(tab, "/state.json")
        assert field["me"] is None
        assert all(not row["me"] and row["arrow"] == "unknown" for row in field["rows"])
        assert field["session"]["epoch"] == first["session"]["epoch"]
        assert tab._source.snapshot == {}
        assert not tab._server.on_lan()
        tab._source.feed(_driver())
        await until(conn.closed.is_set)
        assert tab._direct is None and tab._engineer.isEnabled()
        assert fetch(tab, "/state.json")["me"] is None
        assert any(subtype == TINY["TINY_CLOSE"] for subtype, _ in conn.tiny_requests())
        tab._engineer.click()
        assert fetch(tab, "/state.json")["me"] is not None
        tab._source._lose_data()
        assert tab._spectator.isChecked() and not tab._engineer.isEnabled()
        assert fetch(tab, "/state.json")["me"] is None
        second = await lfs.connection(1)
        tab._serve.click()
        await until(second.closed.is_set)
        assert tab._direct is None and not tab._poll.isActive()


@pytest.fixture
def replay_tab(tab, monkeypatch):
    feed = Mock(target=("127.0.0.1", 29999))
    feed.take.return_value = None
    feed.request_replay.return_value = True
    monkeypatch.setattr(observer_tab, "SpectatorFeed", lambda *_: feed)
    tab.set_insim_target(*feed.target)
    tab._serve.click()
    tab.set_camera_overlay(True)
    tab._poll.stop()
    replay = {
        "token": 88,
        "length_ms": 180_000,
        "position_ms": 64_500,
        "paused": True,
        "busy": False,
        "speed": 1.0,
    }
    snap = real_snapshot(
        track="BL1",
        session_generation=5,
        insim_connected=True,
        spectator_replay=True,
        spectator_replay_ms=64_500,
        spectator_replay_length_ms=180_000,
        spectator_paused=True,
        camera_allowed=False,
        camera_replay=replay,
    )
    tab._publish(snap)
    return tab, feed, snap


def test_camera_grant_requires_a_deliberate_choice_and_survives_layout_changes(replay_tab, qapp):
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest

    tab, _, _ = replay_tab
    tab.resize(1000, 750)
    tab.show()
    qapp.processEvents()
    box = tab._control
    assert box.isVisible() and box.isEnabled() and not box.isChecked()
    assert not tab._control_url() and not tab._control_copy.isVisible()
    # The entire labelled row is a target, including the space after the text.
    QTest.mouseClick(
        box, Qt.MouseButton.LeftButton, pos=QPoint(box.width() - 12, box.height() // 2)
    )
    link = tab._control_url()
    assert link and box.isChecked() and tab._control_copy.isVisible()
    assert not tab._lan.isChecked()
    tab.resize(450, 730)
    qapp.processEvents()
    QTest.mouseClick(tab._spectator_card, Qt.MouseButton.LeftButton)
    assert tab._control_url() == link and box.isChecked()
    QTest.keyClick(box, Qt.Key.Key_Space)
    assert not box.isChecked() and not tab._control_url()
    assert tab._control_copy.isHidden()


def test_changing_insim_target_clears_the_old_live_session_before_a_new_frame(
    replay_tab, monkeypatch
):
    tab, feed, snap = replay_tab
    tab._control.click()
    snap.update(
        spectator_replay=False,
        spectator_paused=False,
        camera_allowed=True,
        camera_token=12,
        camera_target=2,
        camera_view=VIEW_CAM,
    )
    tab._publish(snap)
    snap["standings"][0]["penalty"] = 1
    tab._publish(snap)
    assert fetch(tab, "/state.json")["session"]["on_air"] == 2
    assert fetch(tab, "/track.json") and fetch(tab, "/events.json")["events"]
    tab.set_insim_target(*feed.target)
    assert tab._control_key and fetch(tab, "/state.json")["live"]
    other = Mock(target=("127.0.0.1", 30000))
    other.take.return_value = None
    monkeypatch.setattr(observer_tab, "SpectatorFeed", lambda *_: other)
    tab.set_insim_target(*other.target)
    tab._read_spectator()
    feed.stop.assert_called_once()
    other.start.assert_called_once()
    assert not tab._control_key and not tab._camera.status()["allowed"]
    assert tab._host_camera.isHidden() and not tab._panel._driver.isEnabled()
    state = fetch(tab, "/state.json")
    assert not state["live"] and not state["rows"] and "on_air" not in state["session"]
    assert not fetch(tab, "/track.json") and not fetch(tab, "/events.json")["events"]
    assert tab._last_state is None


def test_shutdown_releases_timers_and_clears_the_one_use_video_code(tab, monkeypatch):
    monkeypatch.setattr(tab, "_game_video", True)
    monkeypatch.setattr("lfs_telemetry.app.observer_server.lan_addresses", list)
    tab._serve.click()
    tab._video.click()
    tab._copy_timer.start(1800)
    assert tab._video_timer.isActive() and tab._video_code.text()
    tab.shutdown()
    assert not tab._copy_timer.isActive() and not tab._video_timer.isActive()
    assert not tab._video_code.text() and not tab._video.property("active")


def test_native_panels_start_only_with_a_spectator_receiver(replay_tab, monkeypatch):
    tab, feed, snap = replay_tab
    tab._publish(snap)
    feed.set_broadcast.assert_called_with(False, controls=True)
    monkeypatch.setattr(tab._server, "spectator_video_active", lambda: True)
    tab._publish(snap)
    feed.set_broadcast.assert_called_with(True, controls=True)
    monkeypatch.setattr(tab._server, "spectator_video_active", lambda: False)
    monkeypatch.setattr(type(tab._remote), "spectator_streaming", property(lambda _: True))
    tab._publish(snap)
    feed.set_broadcast.assert_called_with(True, controls=True)
    tab._publish({"insim_connected": False})
    feed.set_broadcast.assert_called_with(False, controls=False)
    tab._runner.running = True
    tab._publish(snap)
    feed.set_broadcast.assert_called_with(False, controls=False)


@pytest.mark.parametrize("replay", [False, True], ids=["live", "mpr"])
def test_spectator_timing_stays_public_across_camera_changes(replay_tab, replay):
    tab, _, snap = replay_tab
    snap.update(
        spectator_replay=replay,
        spectator_paused=False,
        camera_allowed=True,
        camera_token=12,
        camera_view=VIEW_CAM,
    )
    snap["camera_replay"] = dict(snap["camera_replay"], paused=False) if replay else None
    for car in snap["standings"]:
        snap["camera_target"] = car["plid"]
        tab._publish(snap)
        state = fetch(tab, "/state.json")
        assert state["session"]["replay"] is replay
        assert state["session"]["on_air"] == car["plid"]
        assert state["me"] is None
        assert state["rows"] and all(not row["me"] for row in state["rows"])
        assert "director" not in state
    for target, view in [(None, VIEW_CAM), (2, None), (254, VIEW_CAM)]:
        tab._publish({**snap, "camera_target": target, "camera_view": view})
        assert "on_air" not in fetch(tab, "/state.json")["session"]


def test_revoking_the_camera_link_drops_only_browser_panel_choices(replay_tab):
    tab, feed, snap = replay_tab
    snap.update(
        spectator_paused=False,
        camera_allowed=True,
        camera_token=12,
        camera_target=2,
        camera_view=VIEW_CAM,
    )
    snap["camera_replay"]["paused"] = False
    tab._publish(snap)
    tab._control.click()
    tab._publish(snap)
    assert _request(tab._server, tab._control_key, {"token": 12, "hud": "damage"})[0] == 200
    tab._publish(snap)
    feed.request_hud.assert_called_once_with(12, "damage")
    assert not tab._operator_cut
    tab._control.click()
    feed.clear_hud_choice.assert_called_once()
    tab._control.click()
    tab._panel_command({"token": 12, "hud": "tyres"})
    feed.request_hud.assert_called_with(12, "tyres")
    tab._control.click()
    feed.clear_hud_choice.assert_called_once()


def test_the_menu_of_each_driver_finds_them_among_the_cars_of_the_camera(replay_tab):
    """The page gets the timing and the camera controls apart, and matches both."""
    tab, _feed, snap = replay_tab
    snap.update(
        spectator_paused=False,
        camera_allowed=True,
        camera_token=12,
        camera_target=VIEW_PLID,
        camera_view=VIEW_CAM,
    )
    snap["camera_replay"]["paused"] = False
    for number, row in enumerate(snap["standings"]):
        row["entry_id"] = 900 + number  # as in any session of LFS
    snap["standings"][1]["handover"] = {"count": 1, "previous": "Somebody", "lap": 1}
    tab._publish(snap)
    tab._control.click()
    tab._publish(snap)
    timing = fetch(tab, "/state.json")
    camera = json.loads(_request(tab._server, tab._control_key)[1])
    _run_page_script(
        _CAMERA_DOM
        + f"const timing = {json.dumps(timing)}, camera = {json.dumps(camera)};"
        + r"""
controls.render(camera,false);
assert.ok(timing.rows.length > 3 && timing.rows.every(row => row.entry_id));
assert.deepEqual(timing.rows.map(controls.shot),
  timing.rows.map(row => row.plid === camera.director.target ? "on" : "cut"));
// Whoever drove that car before, or has its number later, is not that driver.
const relay = timing.rows.find(row => row.handover);
assert.equal(controls.shot({...relay,handover:undefined}),"");
assert.equal(controls.shot({...timing.rows[0],entry_id:950}),"");
"""
    )


def test_requested_camera_cut_waits_for_insim_confirmation(replay_tab):
    tab, feed, snap = replay_tab
    snap.update(
        spectator_paused=False,
        camera_allowed=True,
        camera_token=12,
        camera_target=2,
        camera_view=VIEW_CAM,
    )
    snap["camera_replay"]["paused"] = False
    tab._publish(snap)
    tab._panel_command({"token": 12, "plid": 7, "view": VIEW_CAM})
    feed.request_camera.assert_called_once_with(12, 7, VIEW_CAM)
    tab._publish(snap)
    assert tab._camera.status()["pending"] == 7
    assert tab._camera.status()["target"] == 2
    assert "on_air" not in fetch(tab, "/state.json")["session"]
    snap["camera_target"] = 7
    tab._publish(snap)
    assert tab._camera.status()["pending"] is None
    assert tab._camera.status()["target"] == 7
    assert fetch(tab, "/state.json")["session"]["on_air"] == 7


def test_spectator_shares_replay_time_but_only_the_private_link_controls_it(replay_tab):
    tab, feed, snap = replay_tab
    state = fetch(tab, "/state.json")
    session = state["session"]
    assert session["replay"] and session["paused"]
    assert session["replay_ms"] == 64_500 and session["replay_length_ms"] == 180_000
    assert type(session["clock_ms"]) is int
    assert "camera_replay" not in state and "token" not in session and "director" not in state
    play = {"token": 88, "position_ms": None, "paused": False}
    assert _request(tab._server, command=play)[0] == 501
    tab._control.click()
    tab._publish(snap)
    secret = tab._control_key
    private = json.loads(_request(tab._server, secret)[1])
    assert private["replay"] == snap["camera_replay"] and not private["director"]["allowed"]
    assert _request(tab._server, command=play)[0] == 403
    assert _request(tab._server, secret, play)[0] == 200
    tab._publish(snap)
    feed.request_replay.assert_called_once_with(88, None, False)
    assert fetch(tab, "/state.json")["rows"] == state["rows"]
    assert _request(tab._server, secret, play)[0] == 409
    tab._control.click()
    feed.cancel_replay.assert_called_once()
    assert _request(tab._server, secret, play)[0] == 403
    tab._control.click()
    tab._publish(snap)
    assert _request(tab._server, tab._control_key, play)[0] == 200
    tab._publish(dict(snap, camera_replay=None))
    feed.request_replay.assert_called_once()


def test_slow_motion_needs_the_private_link_and_ends_with_the_permission(replay_tab):
    tab, feed, snap = replay_tab
    slow = {"token": 88, "speed": 0.5}
    assert _request(tab._server, command=slow)[0] == 501
    tab._control.click()
    tab._publish(snap)
    secret = tab._control_key
    assert json.loads(_request(tab._server, secret)[1])["replay"]["speed"] == 1.0
    assert _request(tab._server, command=slow)[0] == 403
    assert _request(tab._server, secret, slow)[0] == 200
    tab._publish(snap)
    feed.request_speed.assert_called_once_with(88, 0.5)
    feed.request_replay.assert_not_called()
    snap["camera_replay"]["speed"] = 0.5
    tab._publish(snap)
    assert json.loads(_request(tab._server, secret)[1])["replay"]["speed"] == 0.5
    assert "camera_replay" not in fetch(tab, "/state.json")
    feed.release_speed.assert_not_called()
    tab._control.click()
    feed.release_speed.assert_called_once_with()
    assert _request(tab._server, secret, slow)[0] == 403


def test_seeking_drops_old_positions_history_and_pending_controls_until_the_new_epoch(replay_tab):
    tab, feed, snap = replay_tab
    tab._control.click()
    snap["standings"][0]["penalty"] = 1
    tab._publish(snap)
    assert fetch(tab, "/events.json")["events"]
    before = tab._timing
    command = {"token": 88, "position_ms": 21_000, "paused": True}
    assert _request(tab._server, tab._control_key, command)[0] == 200
    tab._publish(snap)
    feed.request_replay.assert_called_once_with(88, 21_000, True)
    assert tab._timing is not before and not tab._camera.status()["auto"]
    assert not fetch(tab, "/events.json")["events"]
    assert not fetch(tab, "/state.json")["rows"] and not fetch(tab, "/track.json")
    pending = json.loads(_request(tab._server, tab._control_key)[1])
    assert not pending["rows"] and not pending["director"]["allowed"] and pending["replay"]["busy"]
    tab._publish(dict(snap, spectator_seeking=True, camera_replay=None))
    assert not fetch(tab, "/state.json")["rows"]
    assert _request(tab._server, tab._control_key, command)[0] == 409
    snap.update(session_generation=6, spectator_replay_ms=21_000)
    snap["camera_replay"]["position_ms"] = 21_000
    tab._publish(snap)
    after = fetch(tab, "/state.json")
    assert after["rows"] and after["session"]["replay_ms"] == 21_000
    assert after["session"]["epoch"] == 6 and not fetch(tab, "/events.json")["events"]
    assert fetch(tab, "/track.json")
    # A rewind in the game also starts a fresh timing history.
    before = tab._timing
    assert _request(tab._server, tab._control_key, command)[0] == 200
    tab._publish(dict(snap, session_generation=7, spectator_replay_ms=5000))
    assert tab._timing is not before
    feed.request_replay.assert_called_once()


def _play_action(replay_tab):
    tab, feed, snap = replay_tab
    tab._control.click()
    snap["standings"][0]["penalty"] = 1
    tab._publish(snap)
    event = fetch(tab, "/events.json")["events"][0]
    assert event["plid"] == 2 and event["at_ms"] == 64_500
    command = {"token": 88, "event_ms": 64_500, "event_plid": 2}
    assert _request(tab._server, tab._control_key, command)[0] == 200
    tab._publish(snap)
    feed.request_replay.assert_called_once_with(88, 59_500, False)
    tab._publish(dict(snap, spectator_seeking=True, camera_replay=None))
    feed.request_camera.assert_not_called()
    snap.update(
        session_generation=6,
        spectator_replay_ms=59_500,
        spectator_confirmed_seek_ms=59_500,
        spectator_paused=False,
        camera_allowed=True,
        camera_token=90,
        camera_target=7,
        camera_view=VIEW_CAM,
    )
    snap["camera_replay"].update(position_ms=59_500, paused=False)
    return tab, feed, snap


def test_replay_action_waits_for_confirmed_seek_and_fresh_camera(replay_tab):
    tab, feed, snap = _play_action(replay_tab)
    tab._publish(dict(snap, camera_allowed=False, camera_replay=None, standings=[]))
    # LFS sometimes sends positions before IS_STA and the new IS_NPL roster.
    anonymous = [dict(row, name="PLID 2") for row in snap["standings"]]
    for track in (None, snap["track"]):
        tab._publish(dict(snap, track=track, camera_allowed=False, standings=anonymous))
        assert not fetch(tab, "/state.json")["rows"]
    feed.request_camera.assert_not_called()
    # Slow motion asked for before that car is back does not cancel the cut to it.
    others = [row for row in snap["standings"] if row["plid"] != 2]
    tab._publish(dict(snap, standings=others))
    slow = {"token": 88, "speed": 0.25}
    assert _request(tab._server, tab._control_key, slow)[0] == 200
    feed.request_camera.assert_not_called()
    snap["standings"].reverse()  # PLID, not row or position, identifies the car.
    tab._publish(snap)
    feed.request_speed.assert_called_once_with(88, 0.25)
    feed.request_camera.assert_called_once_with(90, 2, 255)
    assert "on_air" not in fetch(tab, "/state.json")["session"]
    tab._publish(dict(snap, camera_target=2))
    session = fetch(tab, "/state.json")["session"]
    assert session["on_air"] == 2 and session["replay_from_epoch"] == 5
    assert "spectator_confirmed_seek_ms" not in session
    assert not tab._camera.status()["auto"]
    feed.request_camera.assert_called_once()


@pytest.mark.parametrize("reason", ["failed", "different", "reused", "revoked", "late", "already"])
def test_replay_action_never_cuts_on_stale_or_ambiguous_evidence(replay_tab, reason):
    tab, feed, snap = _play_action(replay_tab)
    if reason == "failed":
        del snap["spectator_confirmed_seek_ms"]
    elif reason == "different":
        snap["camera_replay"]["token"] += 1
    elif reason == "reused":
        snap["standings"][0]["name"] = "New owner"
    elif reason == "late":
        snap["camera_replay"]["position_ms"] = 75_000
    elif reason == "already":
        snap["camera_target"] = 2
    else:
        tab._control.click()
        tab._control.click()
    tab._publish(snap)
    assert tab._replay_focus is None
    feed.request_camera.assert_not_called()


def test_cancelled_seek_restores_timing_without_waiting_for_a_selectable_camera(replay_tab):
    tab, feed, snap = replay_tab
    tab._control.click()
    tab._publish(snap)
    command = {"token": 88, "position_ms": 0, "paused": False}
    assert _request(tab._server, tab._control_key, command)[0] == 200
    tab._publish(snap)
    assert tab._seeking
    tab._control.click()
    feed.cancel_replay.assert_called_once()
    tab._publish(dict(snap, spectator_seeking=False, camera_replay=None))
    state = fetch(tab, "/state.json")
    assert not tab._seeking and state["rows"] and state["session"]["epoch"] == 5


def test_opening_the_page_here_lets_this_pc_direct_with_the_key_of_the_lan_link(
    replay_tab, monkeypatch
):
    tab, _, snap = replay_tab
    opened = []
    monkeypatch.setattr(observer_tab, "QDesktopServices", Mock(openUrl=opened.append))
    # Advertise a fixture LAN address while keeping the real test socket on loopback.
    monkeypatch.setattr(tab._server, "on_lan", lambda: True)
    monkeypatch.setattr(observer_tab, "lan_addresses", lambda: ["192.0.2.7"])
    tab._show_status()
    assert not tab._control_key and tab._control_copy.isHidden()
    tab._open.click()
    key = tab._control_key
    assert key and tab._control.isChecked() and not tab._control_copy.isHidden()
    assert _request(tab._server, key)[0] == 200
    local, lan = tab.addresses()
    assert local.startswith("http://127.0.0.1:")
    assert tab._control_url() == f"{lan}#camera={key}"
    # Opening it once more keeps the permission that another browser may be using.
    tab._publish(snap)
    tab._open.click()
    assert tab._control_key == key
    assert [url.toString() for url in opened] == [f"{local}#camera={key}"] * 2
    # Capture takes the camera away, even between two frames. The page still opens.
    tab._runner.running = True
    tab._open.click()
    assert opened[-1].toString() == local
    assert not tab._control_key and not tab._control.isChecked()
    assert _request(tab._server, key)[0] == 403


def test_opening_the_page_here_brings_the_pit_key_and_the_one_use_video_code(tab, monkeypatch):
    opened = []
    monkeypatch.setattr(observer_tab, "QDesktopServices", Mock(openUrl=opened.append))
    monkeypatch.setattr(tab, "_game_video", True)
    monkeypatch.setattr("lfs_telemetry.app.observer_server.lan_addresses", list)

    def handed():
        tab._open.click()
        address, _, keys = opened[-1].toString().partition("#")
        assert address == tab.addresses()[0]
        return dict(part.split("=") for part in keys.split("&")) if keys else {}

    tab._open_page()
    assert not opened  # Nothing is served yet.
    tab._runner.running = True
    tab.set_insim_target("127.0.0.1", 29999)
    tab._serve.click()
    assert handed() == {}
    _engineer(tab, _driver(session_generation=1, session_mode="race", track="SO4"))
    # The pits need their own tick: opening the page is no order to LFS.
    assert handed() == {} and not tab._pit_control.isChecked()
    tab._pit_control.click()
    pits = tab._pit_url().partition("#pits=")[2]
    assert pits and handed() == {"pits": pits}
    tab._video.click()
    code = tab._server.game_video_status()[1]
    assert code and handed() == {"pits": pits, "video": code}
    # On the network, the code may be meant for another device.
    with monkeypatch.context() as lan:
        lan.setattr(tab._server, "on_lan", lambda: True)
        assert handed() == {"pits": pits}
    tab._pit_control.click()
    tab._video.click()
    assert handed() == {}


def test_hiding_floating_controls_keeps_the_same_browser_grant_and_feed(replay_tab):
    tab, feed, snap = replay_tab
    panel, option = tab._panel, tab._hide_floating
    assert option.isHidden() and not option.isEnabled() and panel.isVisible()
    tab._control.click()
    key = tab._control_key
    assert key and not option.isHidden() and option.isEnabled() and not option.isChecked()
    option.click()
    tab._publish(snap)
    assert panel.isHidden() and tab._panel is panel and tab._direct is feed
    assert tab._control_key == key and tab._control.isChecked()
    resume = {"token": 88, "position_ms": None, "paused": False}
    assert _request(tab._server, key, resume)[0] == 200
    tab._publish(snap)
    feed.request_replay.assert_called_once_with(88, None, False)
    option.click()
    assert panel.isVisible() and tab._control_key == key
    feed.cancel_replay.assert_not_called()
    feed.stop.assert_not_called()


@pytest.mark.parametrize("reason", ["revoke", "page", "disconnect"])
def test_ending_browser_access_restores_the_hidden_floating_controls(replay_tab, reason):
    tab, _, _ = replay_tab
    panel, option = tab._panel, tab._hide_floating
    tab._control.click()
    option.click()
    if reason == "page":
        tab._serve.click()
    elif reason == "disconnect":
        tab._publish({"insim_connected": False})
    else:
        tab._control.click()
    assert not tab._control_key and not option.isChecked()
    assert not option.isEnabled() and option.isHidden()
    assert tab._panel is panel and panel.isVisible()


@pytest.mark.parametrize("close", [True, False])
def test_closing_or_disabling_a_hidden_camera_never_reopens_it(replay_tab, close):
    tab, _, _ = replay_tab
    tab._control.click()
    tab._hide_floating.click()
    panel = tab._panel
    if close:
        panel.close()
    else:
        tab.set_camera_overlay(False)
    assert tab._panel is None and panel.isHidden() and not tab._control_key
    assert tab._hide_floating.isHidden() and not tab._hide_floating.isChecked()
    tab.set_camera_overlay(True)
    tab._control.click()
    assert tab._panel is not panel and tab._panel.isVisible() and not tab._hide_floating.isChecked()


def test_browser_grant_does_not_restore_a_panel_hidden_for_another_reason(replay_tab):
    tab, _, _ = replay_tab
    tab._panel.hide()
    tab._control.click()
    tab._hide_floating.click()
    tab._control.click()
    assert tab._panel.isHidden()


def test_log_survives_browser_refresh_but_resets_with_the_session_like_the_battles(
    tab, monkeypatch
):
    from types import SimpleNamespace

    now = 5.0
    monkeypatch.setattr(observer_tab, "time", SimpleNamespace(monotonic=lambda: now))
    tab._serve.setChecked(True)
    snap = real_snapshot(track="BL1", session_generation=7, num_sectors=3)
    a, b = snap["standings"][:2]
    snap["standings"] = [a, b]
    a.update(grid_pos=2, checkpoint=[3, 1, 200_000])
    b.update(grid_pos=1, checkpoint=[3, 1, 200_810])
    tab._on_snapshot(snap)
    now += 2.1
    a.update(checkpoint=[3, 2, 231_000])
    b.update(checkpoint=[3, 2, 231_710], penalty=1)
    tab._on_snapshot(snap)
    state = fetch(tab, "/state.json")
    assert tab._battles.camera_battles(None)[0]["change_ms"] == -100
    assert "battles" not in state  # they are for the camera, no page shows them
    log = fetch(tab, "/events.json")
    assert log["events"][0]["kind"] == "penalty"
    assert len(log["events"]) == 1
    assert log["revision"] == state["event_revision"]
    assert "events" not in state
    tab._on_snapshot(snap)
    assert fetch(tab, "/events.json") == log
    tab._on_stale(True)
    assert not fetch(tab, "/state.json")["live"]
    assert fetch(tab, "/events.json") == log
    snap["session_generation"] += 1
    tab._on_snapshot(snap)
    assert fetch(tab, "/events.json")["events"] == []
    assert tab._battles.camera_battles(None) == []


def test_the_page_follows_the_live_snapshot(tab):
    tab._serve.setChecked(True)

    assert fetch(tab, "/state.json")["live"] is False
    snap = _driver(track="BL1", view_brake=0.6, view_clutch=0.4, view_steer_deg=-3.1)
    _engineer(tab, snap)
    state = fetch(tab, "/state.json")
    assert state["live"] is True
    assert state["session"]["track"] == "BL1" and state["session"]["cars"] == 11
    assert [row["name"] for row in state["rows"]][:2] == ["AI 1", "AI 6"]
    me = state["me"]
    assert state["rows"][me["row"]]["name"] == "unnamed"
    assert state["rows"][me["row"]]["plid"] == 1
    assert state["rows"][me["row"]]["speed_kmh"] == 27.4
    assert state["rows"][0]["speed_kmh"] == 155.2
    # How the observed car is being driven: first gear at 27 km/h,
    # 23.3 s into its lap, 2.7 s slower than its best.
    assert (me["speed_kmh"], me["gear"]) == (27.3, "1")
    assert me["rpm"] == snap["view_rpm"] > 0
    assert (me["throttle_pct"], me["brake_pct"], me["clutch_pct"]) == (0, 60, 40)
    assert me["steer_deg"] == -3.1
    assert me["pace_3_ms"] is None
    assert all(wheel["active"] == [] for wheel in me["tyres"])
    assert (me["lap_ms"], me["delta_ms"]) == (23_298, 2749)
    assert me["ahead"]["name"] == "AI 10" and me["ahead"]["trend_s"] is None
    outline = fetch(tab, "/track.json")
    assert len(outline["line"]) > 300
    texts = fetch(tab, "/strings.json")
    assert texts["map_line"] == tr("Theoretical line") and texts["map_line_hint"]
    assert outline["track"] == "BL1" and len(outline["xy"]) > 100


def _lap_of_the_observed_car(lap: int, gap_ahead_s: float, ts: float) -> dict:
    """The real snapshot with the observed car on ``lap``, that far behind the car in front."""
    snap = _driver(ts=ts)
    mine = next(row for row in snap["standings"] if row["plid"] == VIEW_PLID)
    mine.update(lap=lap, interval_s=gap_ahead_s)
    return snap


def test_the_page_says_whether_the_car_in_front_comes_closer(tab):
    tab._serve.setChecked(True)
    source = tab._source
    _engineer(tab, _lap_of_the_observed_car(3, 2.04, 100.0))
    source.feed(_lap_of_the_observed_car(4, 2.04, 190.0))  # over the line: the first reading
    assert fetch(tab, "/state.json")["me"]["ahead"]["trend_s"] is None
    source.feed(_lap_of_the_observed_car(5, 1.54, 280.0))  # and a lap later
    ahead = fetch(tab, "/state.json")["me"]["ahead"]
    assert (ahead["name"], ahead["gap_s"], ahead["trend_s"]) == ("AI 10", 1.5, -0.5)
    # Between timing lines the interval is live and the trend stays put.
    source.feed(_lap_of_the_observed_car(5, 1.1, 300.0))
    held = fetch(tab, "/state.json")
    assert held["me"]["ahead"] == {**ahead, "gap_s": 1.1}
    assert held["rows"][held["me"]["row"]]["int_s"] == 1.1
    source._lose_data()
    assert fetch(tab, "/state.json")["me"] is None
    _engineer(tab, _lap_of_the_observed_car(6, 1.0, 370.0))
    assert fetch(tab, "/state.json")["me"]["ahead"]["trend_s"] is None


def test_the_sectors_of_each_car_reach_the_page(tab):
    tab._serve.setChecked(True)
    snap = real_snapshot(num_sectors=3)
    for row in snap["standings"]:
        row.update(sectors_ms=[33_100, 34_050, 34_109], sector_marks=[0, 1, 2])
    tab._source.feed(snap)
    state = fetch(tab, "/state.json")
    assert state["session"]["sectors"] == 3
    assert all(
        row["sectors"]
        == [{"ms": 33_100, "mark": 0}, {"ms": 34_050, "mark": 1}, {"ms": 34_109, "mark": 2}]
        for row in state["rows"]
    )
    # The capture this snapshot comes from kept no split times: no sectors to show.
    tab._source.feed(real_snapshot(ts=428_900.0))
    state = fetch(tab, "/state.json")
    assert state["session"]["sectors"] == 0
    assert all(row["sectors"] is None for row in state["rows"])


@pytest.mark.parametrize("raw", [None, -1, 0, 1, 2, 3, 4, 5, 6, 7, 8])
def test_the_page_says_the_gear_as_the_rest_of_the_application_does(raw):
    said = observer_state(real_snapshot(view_gear=raw))["me"]["gear"]
    assert (said or "?") == format_gear(raw, "?")


def test_a_place_gained_is_marked_on_the_page(tab):
    tab._serve.setChecked(True)
    source = tab._source
    source.feed(real_snapshot(ts=100.0))
    swapped = real_snapshot(ts=101.0)
    first, second = swapped["standings"][0], swapped["standings"][1]
    first["pos"], second["pos"] = 2, 1
    swapped["standings"][:2] = [second, first]
    source.feed(swapped)
    rows = fetch(tab, "/state.json")["rows"]
    assert [(row["name"], row["move"]) for row in rows[:3]] == [
        ("AI 6", 1),
        ("AI 1", -1),
        ("AI 3", 0),
    ]
    source._lose_data()
    paused = fetch(tab, "/state.json")["rows"]
    assert [row["name"] for row in paused] == [row["name"] for row in rows]
    assert not any(row["move"] for row in paused)
    # There is no timing for the gap, so the first grid is a fresh baseline.
    source.feed(real_snapshot(ts=200.0))
    assert not any(row["move"] for row in fetch(tab, "/state.json")["rows"])


def test_restart_without_a_signal_does_not_serve_the_old_track(tab):
    tab._serve.setChecked(True)
    tab._source.feed(real_snapshot(track="BL1"))
    assert fetch(tab, "/track.json")["track"] == "BL1"
    tab._serve.setChecked(False)
    tab._source._lose_data()
    tab._serve.setChecked(True)
    assert fetch(tab, "/track.json") == {}
    tab._source.feed(real_snapshot(track="BL1"))
    assert fetch(tab, "/track.json")["track"] == "BL1"


def test_an_open_configuration_is_served_as_the_picture_of_its_environment(tab):
    """It has no road to draw: the page gets where its picture lies and what to open on."""
    tab._serve.setChecked(True)
    tab._source.feed(real_snapshot(track="BL1X"))
    venue = fetch(tab, "/track.json")
    assert venue["track"] == "BL1X" and venue["venue"] == "BL" and "xy" not in venue
    assert venue["image"]["environment"] == "BL" and len(venue["bounds"]) == 4
    # Back on a circuit with a table, its road; in a place without a picture, nothing.
    tab._source.feed(real_snapshot(track="BL1"))
    assert "xy" in fetch(tab, "/track.json") and "venue" not in fetch(tab, "/track.json")
    tab._source.feed(real_snapshot(track="ZZ1X"))
    assert fetch(tab, "/track.json") == {}


def test_when_the_data_stop_the_page_keeps_the_picture_and_says_so(tab):
    tab._serve.setChecked(True)
    source = tab._source
    _engineer(tab, _driver(fuel_margin_laps=-0.5, race_laps_total=10, speed_delta_kmh_vs_best=3.1))
    me = fetch(tab, "/state.json")["me"]
    assert me["fuel_margin_laps"] == -0.5 and me["speed_delta_kmh"] == 3.1
    source._lose_data()  # the capture stopped, or the game is paused
    assert source.is_stale and source.snapshot == {}
    state = fetch(tab, "/state.json")
    assert state["live"] is False and len(state["rows"]) == 11
    assert all(row["speed_kmh"] is None for row in state["rows"])
    assert state["me"] is None
    source.feed(real_snapshot(ts=428_900.0))
    assert fetch(tab, "/state.json")["live"] is True


def test_stale_feed_removes_all_dashboard_lamps_and_public_notices(tab):
    tab._serve.setChecked(True)
    snap = _driver(ts=10, view_show_lights=DL_ENGINE)
    snap["standings"][0].update(events={"incident": "contact"}, penalty=1)
    _engineer(tab, snap)
    active = fetch(tab, "/state.json")
    assert active["me"]["warnings"] == ["engine"]
    assert active["rows"][0]["events"] == {"incident": "contact"}
    tab._source._lose_data()
    paused = fetch(tab, "/state.json")
    assert paused["me"] is None
    assert not any(r["events"] or r["penalty"] for r in paused["rows"])


def test_wheel_events_reach_the_next_page_poll_and_clear_on_signal_loss(tab):
    tab._serve.setChecked(True)
    source = tab._source
    snap = _driver(ts=10, tyres=[{"corner": "FL", "temp_c": 75, "lock": True}])
    _engineer(tab, snap)
    # The next browser poll misses the original snapshot, but the normal
    # state endpoint still carries the event alongside the current reading.
    quiet = _driver(ts=10.25, tyres=[{"corner": "FL", "temp_c": 76}])
    source.feed(quiet)
    wheel = fetch(tab, "/state.json")["me"]["tyres"][0]
    assert wheel == {
        "corner": "FL",
        "temp_c": 76,
        "grip_pct": None,
        "mean_c": None,
        "active": ["lock"],
    }
    source._lose_data()
    assert fetch(tab, "/state.json")["me"] is None
    _engineer(tab, {**quiet, "ts": 10.5})
    assert fetch(tab, "/state.json")["me"]["tyres"][0]["active"] == []


def test_snapshots_are_ignored_while_nothing_is_served(tab):
    tab._on_snapshot(real_snapshot())
    assert tab._last_state is None
    tab._on_stale(True)  # nothing to say, nothing breaks


def test_shutdown_stops_the_server(qapp):
    made = ObserverTab(_Runner(), SignalBus())
    made._serve.setChecked(True)
    assert made.is_serving()
    made.shutdown()
    assert not made.is_serving()
    dispose(made)


class _NotedServer:
    """Stands in for the server: notes how it is started, listens to nothing."""

    started: ClassVar[list[tuple[int, bool]]] = []
    fail_on: ClassVar[set[int]] = set()

    def game_video_status(self) -> tuple[bool, str]:
        return False, ""

    def __init__(self) -> None:
        self.pits = PitAccess()
        self._port: int | None = None
        self._lan = False

    def set_header_image(self, png: bytes | None) -> None:
        self.header = png

    def start(self, port: int = 0, *, lan: bool = False) -> int:
        type(self).started.append((port, lan))
        if port in type(self).fail_on:
            self._port = None
            raise OSError("the port is taken")
        self._port, self._lan = port or 49_500, lan
        return self._port

    def stop(self) -> None:
        self._port = None

    def is_running(self) -> bool:
        return self._port is not None

    def port(self) -> int | None:
        return self._port

    def on_lan(self) -> bool:
        return self.is_running() and self._lan

    def set_appearance(self, key: str, light: bool) -> None: ...
    def set_custom_appearance(self, skin: object) -> None: ...
    def set_state(self, state: dict) -> None: ...

    def set_events(self, events: list[dict]) -> int:
        return 0

    def set_track(self, outline: dict | None) -> None: ...
    def set_strings(self, strings: dict) -> None: ...


@pytest.fixture
def noted(monkeypatch):
    _NotedServer.started = []
    _NotedServer.fail_on = set()
    monkeypatch.setattr(observer_tab, "ObserverServer", _NotedServer)
    monkeypatch.setattr(observer_tab, "DEFAULT_PORT", 8765)
    monkeypatch.setattr(observer_tab, "lan_addresses", lambda: ["192.168.1.20", "10.0.0.7"])
    return _NotedServer


def _radar_snapshot(distance=2.5):
    return _driver(
        cars=[
            {"plid": VIEW_PLID, "view": True, "x": 0.0, "y": 0.0, "d": 0.0},
            {
                "plid": 11,
                "view": False,
                "x": -distance,
                "y": 0.0,
                "d": distance,
                "h": 10,
                "extra": "private",
            },
        ],
        traffic={"ahead_plid": 11, "ahead_gap_m": distance, "behind_plid": 2, "behind_gap_m": 43.1},
    )


def test_engineer_radar_uses_the_overlay_settings_even_with_the_window_closed(qapp, noted):
    from lfs_telemetry.studio.widgets.center_tabs import CenterTabs
    from lfs_telemetry.telemetry.radar import RadarModel
    from tests.studio._workbook_fixtures import FakeLoader

    settings = app_settings()
    settings.setValue("overlay/radar/scale_m", 45.0)
    settings.setValue("overlay/radar/yellow_m", 7.5)
    runner = _Runner()
    tabs = CenterTabs(FakeLoader(), SignalBus(), runner)
    tab = tabs.observer
    try:
        runner.running = True
        tab._serve.setChecked(True)
        snap = _radar_snapshot()
        original = deepcopy(snap)
        _engineer(tab, snap)
        assert tabs.live._widgets["radar"] is None
        expected = RadarModel()

        def verify(scale, bands):
            rows = {row["plid"]: i for i, row in enumerate(tab._last_state["rows"])}
            expected.read(snap, rows)
            reach, (cars, ahead, behind, lamps) = expected.view(scale, bands[0])
            actual = tab._last_state["me"]["radar"]
            assert actual == {
                "range_m": reach,
                "bands_m": bands,
                "cars": [list(car) for car in cars],
                "lamps": list(lamps),
                "ahead": ahead and list(ahead),
                "behind": behind and list(behind),
            }
            assert "private" not in json.dumps(actual, allow_nan=False)
            # The car beside is inside the red ring. The raced one behind is far away.
            assert actual["lamps"] == [True, False] and actual["behind"] == [43, rows[2]]
            assert snap == original

        verify(45.0, [2.0, 7.5, 12.0])
        tabs.live._radar_scale.setValue(60)
        tabs.live._red_m.setValue(3.0)
        tabs.live._yellow_m.setValue(6.5)
        tabs.live._white_m.setValue(14.5)
        tab._source.feed(snap)
        verify(60.0, [3.0, 6.5, 14.5])
        tabs.live._checkboxes["radar"].setChecked(True)
        overlay = tabs.live._widgets["radar"]
        tab._source.feed(snap)
        radar = tab._last_state["me"]["radar"]
        cars, ahead, behind, lamps = overlay._build_view()
        assert radar["range_m"] == overlay.range_m()
        assert radar["bands_m"] == [overlay._red_m, overlay._yellow_m, overlay._white_m]
        # The same picture. Only the names of the colours are of each one.
        pixel = overlay._pixel_step(overlay.range_m())
        for told, painted in zip(radar["cars"], cars, strict=True):
            assert told[:2] == pytest.approx(painted[:2], abs=pixel)
            assert told[2] == pytest.approx(painted[2], abs=1.0)
        assert radar["lamps"] == list(lamps)
        assert (radar["ahead"], radar["behind"][0]) == (ahead, behind[0])
        tab._spectator.click()
        assert tab._last_state["me"] is None
        assert '"radar"' not in json.dumps(tab._last_state)
    finally:
        tabs.live.shutdown()
        tab.shutdown()
        dispose(tabs)


def test_the_engineer_reads_the_instruments_on_the_scales_of_the_overlay(qapp, noted):
    from lfs_telemetry.app.observer_gauges import dash_config
    from lfs_telemetry.app.observer_page import PAGE
    from lfs_telemetry.studio.widgets.center_tabs import CenterTabs
    from tests.studio._workbook_fixtures import FakeLoader

    # What the page has until Studio tells it more is what an untouched overlay has.
    alone = ObserverTab(_Runner(), SignalBus())
    assert f'"dash": {json.dumps(alone._dash)}' in PAGE
    alone.shutdown()
    dispose(alone)

    app_settings().setValue("overlay/delta/full_scale_ms", 3000)
    runner = _Runner()
    tabs = CenterTabs(FakeLoader(), SignalBus(), runner)
    tab = tabs.observer
    try:
        runner.running = True
        tab._serve.setChecked(True)
        snap = _radar_snapshot()
        _engineer(tab, snap)
        assert tab._last_state["me"]["dash"] == dash_config(3000, 8000, 80.0, 300)
        # Each control reaches the page, also with its layer closed.
        tabs.live._delta_scale.setValue(1500)
        tabs.live._rev_limit.setValue(9500)
        tabs.live._pit_limit_kmh.setValue(60.5)
        tabs.live._speed_scale.setValue(350)
        tab._source.feed(snap)
        dash = tab._last_state["me"]["dash"]
        assert dash == dash_config(1500, 9500, 60.5, 350)
        assert dash["pit_limit_kmh"] == 60.5
        # And they are the scales of the dials of the overlay themselves.
        dials = ("speed_dial", "rpm_dial", "delta_dial", "speed_delta_dial")
        for scale, dial in zip(dash["scales"].values(), dials, strict=True):
            tabs.live._checkboxes[dial].setChecked(True)
            assert tabs.live._widgets[dial]._scale() == scale, dial
    finally:
        tabs.live.shutdown()
        tab.shutdown()
        dispose(tabs)


def test_engineer_radar_requires_fresh_matching_local_views_and_active_capture(qapp, noted):
    tab = ObserverTab(_Runner(), SignalBus())
    try:
        tab._serve.setChecked(True)
        snap = _radar_snapshot()
        _engineer(tab, snap)
        assert "radar" not in tab._last_state["me"]
        tab._runner.running = True
        tab._source.feed(snap)
        assert "radar" in tab._last_state["me"]
        cars = snap["cars"]
        for invalid in [
            None,
            [],
            cars[1:],
            [dict(cars[0], plid=12)],
            [dict(cars[0], d=2)],
            [dict(cars[0], x=False)],
            [*cars, dict(cars[1], view=True)],
            [*cars, dict(cars[0], view=False)],
        ]:
            tab._source.feed({**snap, "cars": invalid})
            assert "radar" not in tab._last_state["me"]
        standings = snap["standings"]
        driver = next(row for row in standings if row.get("view"))
        for invalid_rows in (
            [dict(driver, is_ai=True)],
            [dict(driver, retired=True)],
            [*standings, dict(driver, view=False)],
        ):
            tab._source.feed({**snap, "standings": invalid_rows})
            assert tab._last_state["me"] is None
            _engineer(tab, snap)
        tab._source.feed(snap)
        assert "radar" in tab._last_state["me"]
        tab._source._lose_data()
        assert tab._last_state["me"] is None
    finally:
        tab.shutdown()
        dispose(tab)


def test_engineer_radar_zoom_restarts_on_handover_or_missing_reference(qapp, noted):
    tab = ObserverTab(_Runner(), SignalBus())
    try:
        tab._runner.running = True
        tab._serve.setChecked(True)
        _engineer(tab, _radar_snapshot())
        # A car at 9 m can remain in the 10 m range but cannot trigger it.
        middle = _radar_snapshot(9)
        tab._source.feed(middle)
        assert tab._last_state["me"]["radar"]["range_m"] == 10
        tab._source.feed({**middle, "cars": []})
        tab._source.feed(middle)
        assert tab._last_state["me"]["radar"]["range_m"] == 15
        tab._source.feed(_radar_snapshot())
        next(row for row in middle["standings"] if row["view"])["name"] = "Second driver"
        tab._source.feed(middle)
        assert tab._last_state["me"]["radar"]["range_m"] == 15
        tab._source.feed({**middle, "session_generation": 22})
        assert tab._last_state["me"] is None
    finally:
        tab.shutdown()
        dispose(tab)


def test_other_devices_are_let_in_only_when_the_second_box_is_ticked(qapp, noted):
    tab = ObserverTab(_Runner(), SignalBus())
    try:
        tab._serve.setChecked(True)
        assert noted.started == [(8765, False)]
        assert tab.addresses() == ["http://127.0.0.1:8765/"]

        tab._lan.setChecked(True)
        assert noted.started[-1] == (8765, True)
        assert tab.addresses() == [
            "http://127.0.0.1:8765/",
            "http://192.168.1.20:8765/",
            "http://10.0.0.7:8765/",
        ]
        # The address shown is the one somebody else types; this computer's is in the note.
        shown = tab._address.text()
        assert "192.168.1.20:8765" in shown and "127.0.0.1" not in shown
        assert "http://127.0.0.1:8765/" in tab._note.text()

        tab._lan.setChecked(False)
        assert noted.started[-1] == (8765, False)
        assert tab.addresses() == ["http://127.0.0.1:8765/"]
    finally:
        tab.shutdown()
        dispose(tab)


def test_a_taken_port_falls_back_to_any_free_one(qapp, noted):
    noted.fail_on = {8765}
    tab = ObserverTab(_Runner(), SignalBus())
    try:
        tab._serve.setChecked(True)
        assert noted.started == [(8765, False), (0, False)]
        assert tab.is_serving() and tab.addresses() == ["http://127.0.0.1:49500/"]
        assert tr("Available") in tab.status_text()
    finally:
        tab.shutdown()
        dispose(tab)


def test_observer_opens_locally_but_copies_only_the_displayed_links(noted, tab, monkeypatch):
    from types import SimpleNamespace

    opened, copied = [], []
    clipboard = SimpleNamespace(setText=copied.append)
    monkeypatch.setattr(
        observer_tab, "QGuiApplication", SimpleNamespace(clipboard=lambda: clipboard)
    )
    monkeypatch.setattr(observer_tab, "QDesktopServices", SimpleNamespace(openUrl=opened.append))
    tab.show()
    assert not tab._destination.isVisible()
    tab._serve.click()
    assert tab._destination.isVisible()
    assert tab._scope.text() == tr("Page address")
    tab._copy.click()
    assert copied == ["http://127.0.0.1:8765/"]
    assert tab._copy.text() == tr("Copied") and tab._copy_timer.isActive()
    tab._lan.click()
    assert not tab._copy_timer.isActive()
    assert tab._scope.text() == tr("Local network")
    assert tab._copy.text() == tr("Copy addresses")
    tab._open.click()
    assert [url.toString() for url in opened] == copied
    tab._copy.click()
    assert copied[-1].splitlines() == tab.addresses()[1:]
    tab._serve.click()
    assert not tab._destination.isVisible()
    assert not tab._copy_timer.isActive()


def test_address_panel_stacks_under_access_controls_in_a_narrow_tab(noted, tab, qapp):
    from PySide6.QtWidgets import QScrollArea

    tab.show()
    tab._spectator.click()
    tab._lan.click()
    scroll = tab.findChild(QScrollArea)
    for width in (960, 520, 480, 450, 960):
        tab.resize(width, 630)
        qapp.processEvents()
        qapp.processEvents()
        assert scroll.horizontalScrollBar().maximum() == 0
        for box in (tab._serve, tab._spectator, tab._engineer, tab._lan):
            assert box.isVisible() and box.width() >= box.sizeHint().width()
        links = tab._destination.mapTo(tab, tab._destination.rect().topLeft())
        toggle = tab._lan.mapTo(tab, tab._lan.rect().bottomRight())
        if width <= 520:
            assert links.y() > toggle.y()
        else:
            assert links.x() > toggle.x()


def test_disabled_permissions_explain_the_next_step_and_cards_accept_clicks(noted, tab, qapp):
    from PySide6.QtCore import Qt
    from PySide6.QtTest import QTest

    tab.resize(960, 680)
    tab.show()
    qapp.processEvents()
    assert tab._control.isVisible() and not tab._control.isEnabled()
    assert tab._control_hint.isVisible() and tab._control_hint.text()
    assert tab._control.accessibleDescription() == tab._control_hint.text()
    assert tab._engineer_card.requirement.isVisible()
    QTest.mouseClick(tab._engineer_card, Qt.MouseButton.LeftButton)
    QTest.mouseClick(tab._control, Qt.MouseButton.LeftButton)
    assert not tab.is_serving() and not tab._control.isChecked()
    assert not tab._session_card.isVisible()
    QTest.keyClick(tab._serve, Qt.Key.Key_Space)
    assert tab.is_serving() and tab._session_card.isVisible()
    tab._source.feed(_driver())
    assert tab._engineer.isEnabled() and tab._engineer_card.requirement.isHidden()
    QTest.mouseClick(tab._engineer_card, Qt.MouseButton.LeftButton)
    assert tab._engineer.isChecked() and not tab._control.isVisible()
    assert not tab._lan.isChecked() and not tab._pit_control.isChecked()
    QTest.mouseClick(tab._spectator_card, Qt.MouseButton.LeftButton)
    assert tab._spectator.isChecked() and tab._control.isVisible()
    assert not tab._control.isEnabled() and not tab._control.isChecked()


def test_mode_cards_keep_their_descriptions_and_reflow_without_changing_access(noted, tab, qapp):
    from PySide6.QtWidgets import QScrollArea

    tab.resize(1000, 670)
    tab.show()
    tab._serve.click()
    assert tab._control.isVisible()
    assert tab._control.accessibleDescription() == tab._control_hint.text()
    assert tab._lan.accessibleDescription()
    _engineer(tab, _driver())
    assert not tab._control.isVisible() and not tab._control_hint.isVisible()
    assert not tab._launcher.isVisible()
    assert tab._spectator.group() is tab._engineer.group()
    assert tab._spectator.accessibleDescription() and tab._engineer.accessibleDescription()
    first, second = tab._spectator.parentWidget(), tab._engineer.parentWidget()
    scroll = tab.findChild(QScrollArea)
    for width in (1000, 450, 1000):
        tab.resize(width, 670)
        qapp.processEvents()
        qapp.processEvents()
        assert not scroll.horizontalScrollBar().maximum()
        assert first.isVisible() and second.isVisible()
        if width == 450:
            assert second.y() > first.geometry().bottom()
        else:
            assert second.x() > first.geometry().right()
        assert tab._signal.width() >= tab._signal.sizeHint().width()
        assert tab._status.width() >= tab._status.sizeHint().width()
        assert tab._engineer.isChecked() and not tab._spectator.isChecked()
        assert not tab._lan.isChecked() and not tab._pit_control.isChecked()
    tab._spectator.click()
    assert tab._control.isVisible() and not tab._control.isChecked()
    assert not tab._engineer.isChecked()


def test_observer_distinguishes_access_live_and_paused_data(noted, tab, qapp):
    tab.resize(520, 450)
    tab.show()
    qapp.processEvents()
    assert not tab._copy.isEnabled()
    assert not tab._summary.isVisible()
    assert not tab._source.has_viewers
    tab._serve.click()
    assert tr("Available") in tab.status_text()
    assert tr("Waiting for the session…") in tab._signal.text()
    assert tab._shown_addresses == tab.addresses()
    tab._lan.click()
    assert tab._shown_addresses == tab.addresses()[1:]
    _engineer(tab, _driver())
    qapp.processEvents()
    qapp.processEvents()
    assert tr("Race engineer") in tab._signal.text()
    assert tab._summary.isVisible() and tab._summary.height() > 0
    assert tab._position.value_text() == "P11/11"
    assert tab._lap.value_text() == "3"
    assert tab._last.value_text() == "1:46.582"
    tab._source._lose_data()
    assert tr("Data paused") in tab._signal.text()
    assert tr("Available") in tab.status_text()
    assert not tab._summary.isVisible()
    tab._serve.click()
    assert not tab._shown_addresses
    assert not tab._source.has_viewers
    assert not tab._copy.isEnabled()


def test_observer_compares_the_driver_with_the_leader_and_each_lap_with_its_reference(
    noted, tab, qapp
):
    tab.resize(520, 600)
    tab.show()
    tab._serve.click()
    snap = _driver(race_laps_total=20)
    leader, driver = snap["standings"][0], snap["standings"][-1]
    leader.update(lap=4, best_lap_ms=90_000)
    driver.update(gap_to_leader_s=2.1, best_lap_ms=91_000, last_lap_ms=91_650)
    _engineer(tab, snap)
    qapp.processEvents()
    assert tr("Race") in tab._message.text()
    assert leader["name"] in tab._message.text() and "1:30.000" in tab._message.text()
    assert tab._position.note_text() == tr("To leader {gap}").format(gap="+2.1 s")
    assert tab._lap.note_text() == f"{tr('Leader')} · 4/20"
    assert "+0.650" in tab._last.note_text()
    assert "+1.000" in tab._best.note_text()

    driver.update(gap_to_leader_s=None, gap_to_leader_ms=2249)  # a track without a path
    tab._source.feed(snap)
    assert tab._position.note_text() == tr("To leader {gap}").format(gap="+2.2 s")
    driver.update(laps_down=1)
    tab._source.feed(snap)
    assert f"+1 {tr('lap')}" in tab._position.note_text()
    leader.update(best_lap_ms=89_500)
    tab._source.feed(snap)
    assert "+1.500" in tab._best.note_text()
    driver.update(in_pit=True)
    tab._source.feed(snap)
    assert tab._lap.note_text() == tr("IN THE PITS")
    driver.update(in_pit=False, last_lap_ms=91_000)
    _engineer(tab, {**snap, "session_mode": "qualifying"})
    assert tab._last.note_text() == tr("Personal best")
    assert not tab._position.note_text() and not tab._lap.note_text()
    tab._source.feed({**snap, "insim_connected": False})
    assert tr("Data paused") in tab._signal.text() and not tab._summary.isVisible()


def test_observer_caption_colours_names_safely_and_tracks_colour_only_changes(noted, tab, qapp):
    tab.resize(800, 600)
    tab.show()
    tab._serve.click()
    snap = _driver()
    leader, driver = snap["standings"][0], snap["standings"][-1]
    leader.update(name="R™", name_runs=[[3, "R™"]], best_lap_ms=90_000)
    driver.update(name="<i>│J", name_runs=[[2, "<i>"], [1, "│J"]], best_lap_ms=91_000)
    _engineer(tab, snap)
    qapp.processEvents()
    message = tab._message.text()
    assert "&lt;i&gt;" in message and "<i>" not in message and "│J" in message
    assert "R™" in message and "#ffe357" in message and "#53e884" in message
    driver["name_runs"] = [[6, "<i>"], [1, "│J"]]
    tab._source.feed(snap)
    message = tab._message.text()
    assert "#56e4ff" in message and "#53e884" not in message
    tab._spectator.click()
    assert "│J" not in tab._message.text() and "#ffe357" in tab._message.text()


def test_no_local_address_is_advertised_as_a_network_address(monkeypatch, noted, tab):
    monkeypatch.setattr(observer_tab, "lan_addresses", list)
    tab._serve.click()
    tab._lan.click()
    assert "127.0.0.1" in tab._address.text()
    assert tab._note.text() == tr(
        "No local network address found. The address above works on this computer."
    )


def test_no_port_at_all_is_said_and_nothing_is_offered(qapp, noted):
    noted.fail_on = {8765, 0}
    tab = ObserverTab(_Runner(), SignalBus())
    try:
        tab._serve.setChecked(True)
        assert not tab.is_serving() and tab.addresses() == []
        assert tab.status_text().endswith(
            tr("Not available: {error}").format(error="the port is taken")
        )
        assert not tab._open.isEnabled()
    finally:
        tab.shutdown()
        dispose(tab)


def test_the_window_has_the_tab_and_stops_it_on_closing(qapp, tmp_path):
    from lfs_telemetry.studio.main_window import MainWindow

    captures = tmp_path / "captures"
    captures.mkdir()
    window = MainWindow(captures)
    try:
        tabs = window._center
        names = [tabs.tabText(i) for i in range(tabs.count())]
        assert names.index(tr("Observer")) == names.index(tr("Overlay")) + 1
        observer = tabs.observer
        observer._serve.setChecked(True)
        assert observer.is_serving()
    finally:
        window.close()
    assert not observer.is_serving()
    dispose(window)


def test_cameras_done_without_are_kept_for_each_track_and_handed_to_the_next_feed(tab, monkeypatch):
    key = observer_tab.KEY_CAMERAS_OFF
    assert observer_tab.stored_cameras_off() == {} and tab._cameras_off == {}
    feed = Mock()
    tab._direct = feed
    feed.take.return_value = {
        "insim_connected": True,
        "camera_beside": {"track": "BL1", "working": 11, "off": [640]},
    }
    tab._read_spectator()
    assert observer_tab.stored_cameras_off() == {"BL1": [640]}
    tab._keep_cameras_off({"track": "SO1", "working": 5, "off": [120, 900]})
    assert json.loads(app_settings().value(key)) == {"BL1": [640], "SO1": [120, 900]}
    # Nothing is written while nothing changes.
    app_settings().setValue(key, "untouched")
    tab._keep_cameras_off({"track": "SO1", "working": 5, "off": [120, 900]})
    tab._keep_cameras_off({"track": "", "working": 0, "off": []})
    tab._keep_cameras_off({"track": "AU1", "working": 0, "off": []})
    tab._keep_cameras_off(None)
    assert app_settings().value(key) == "untouched"
    # All of them back: the track is no longer in the list.
    tab._keep_cameras_off({"track": "BL1", "working": 12, "off": []})
    assert observer_tab.stored_cameras_off() == {"SO1": [120, 900]}
    made, other = [], Mock(target=("127.0.0.1", 29999))
    other.take.return_value = None
    monkeypatch.setattr(observer_tab, "SpectatorFeed", lambda *args: made.append(args) or other)
    tab._direct = None
    tab.set_insim_target(*other.target)
    tab._serve.click()
    tab.set_camera_overlay(True)
    tab._poll.stop()
    assert made[-1] == ("127.0.0.1", 29999, {"SO1": [120, 900]})
    # What is not a list of cameras is not read.
    for junk, read in (
        ("not json", {}),
        ("[640]", {}),
        (
            '{"BL1": [1, "x"], "SO1": [], "FE1": "5", "KY1": [7], "WE1": [true], "AS1": 5}',
            {"KY1": [7]},
        ),
        ("", {}),
    ):
        app_settings().setValue(key, junk)
        assert observer_tab.stored_cameras_off() == read


def test_a_request_about_the_cameras_beside_the_track_is_not_a_cut_of_the_operator(replay_tab):
    tab, feed, snap = replay_tab
    snap.update(
        spectator_paused=False,
        camera_allowed=True,
        camera_token=12,
        camera_target=2,
        camera_view=19,
        camera_beside={"track": "BL1", "working": 12, "off": []},
    )
    snap["camera_replay"]["paused"] = False
    tab._publish(snap)
    tab._control.click()
    tab._publish(snap)
    request = {"token": 12, "track_cameras": "off"}
    assert _request(tab._server, tab._control_key, request)[0] == 200
    tab._publish(snap)
    feed.request_track_cameras.assert_called_once_with(12, "off")
    assert not tab._operator_cut and not tab._operator_hud
    # Nor does it take a cut of the operator for one of the host.
    tab._operator_cut = True
    tab._panel_command({"token": 12, "track_cameras": "all"})
    feed.request_track_cameras.assert_called_with(12, "all")
    assert tab._operator_cut


@pytest.mark.parametrize("host", ["Localhost", " localhost ", "::1"])
def test_pit_control_is_offered_for_this_pc_however_its_name_is_written(tab, monkeypatch, host):
    """The launcher and the link take these for this PC, and the pit box did not."""
    tab._runner.running = True
    tab.set_insim_target(host, 29999)
    tab._serve.click()
    monkeypatch.setattr(observer_tab, "exported_fuel", lambda snap: ("XFG", 45.0))
    snap = _driver(session_generation=1, session_mode="race", track="SO4", view_car_id="XFG")
    _engineer(tab, snap)
    assert not tab._pit_control.isHidden()
