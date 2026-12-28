"""Test the local spectator overlay and its independence from browser viewers."""

import http.client
import json
from unittest.mock import Mock

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry.studio import camera_director
from lfs_telemetry.studio.camera_director import CameraDirector
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.telemetry.protocol.packets import ISS_GAME, ISS_PAUSED, build_scc_packet
from tests._fake_insim import FakeInSim, is_mci, is_npl, is_pll, is_plp, is_sta, until
from tests._wire import ISP
from tests.studio import test_observer_tab as observer_fixtures
from tests.studio._workbook_fixtures import dispose
from tests.test_observer_camera_access import _request

_own_settings_and_port = observer_fixtures._own_settings_and_port
qapp = observer_fixtures.qapp
tab = observer_fixtures.tab


def _frame():
    return {
        "live": True,
        "session": {"mode": "race"},
        "rows": [
            {"plid": p, "name": str(p), "pos": p, "x": p, "y": 1.0, "events": {}}
            for p in (1, 2, 3, 4)
        ],
        "battles": [{"front": 2, "rear": 3, "gap_ms": 420, "gap_s": 0.4}],
    }


def _camera():
    return {"camera_token": 23, "camera_allowed": True, "camera_target": 4, "camera_view": 2}


def test_native_panels_leave_auto_and_the_camera_alone():
    d, feed, snap, state = (
        CameraDirector(initial_tv=False, initial_auto=True),
        Mock(),
        _camera(),
        _frame(),
    )
    feed.request_hud.return_value = True
    d.update(feed, snap, state, 0)
    assert d.status()["auto"] and not d.status()["hud"]
    cmd = {"token": 23, "hud": "damage"}
    assert not d.command(feed, {**cmd, "token": 22}, 0.1)
    assert not d.command(feed, {**cmd, "hud": "F11"}, 0.1)
    assert not d.command(feed, {**cmd, "auto": False}, 0.1)
    assert d.command(feed, cmd, 0.1)
    feed.request_hud.assert_called_once_with(23, "damage")
    assert d.status()["auto"] and not d.status()["hud"]
    d.update(feed, {**snap, "camera_hud": "damage"}, state, 0.2)
    assert d.status()["hud"] == "damage"
    assert not d.command(feed, cmd, 2.0)
    feed.request_camera.assert_not_called()
    d.stop(feed)
    assert not d.status()["hud"]


def test_only_current_suggestions_can_move_the_camera():
    d, feed, snap, state = CameraDirector(), Mock(), _camera(), _frame()
    d.update(feed, snap, state, 0)
    (alert,) = d.status()["suggestions"]
    assert alert["plid"] == 3 and "P2" in alert["label"]
    assert alert["label"].endswith(" · 0.4 s")
    cmd = {"token": 23, "plid": 3, "view": 255, "suggestion": alert["id"]}
    state["battles"][0].update(gap_ms=310, gap_s=0.3)
    d.update(feed, snap, state, 0.1)
    assert d.status()["suggestions"][0]["id"] == alert["id"]
    assert d.status()["suggestions"][0]["label"].endswith(" · 0.3 s")
    assert not d.command(feed, {**cmd, "plid": 2}, 0.1)
    assert not d.command(feed, {**cmd, "token": 22}, 0.1)
    state["battles"] = []
    d.update(feed, snap, state, 0.2)
    assert not d.status()["suggestions"]
    assert not d.command(feed, cmd, 0.2)
    d.update(feed, snap, _frame(), 0.3)
    assert not d.command(feed, cmd, 0.3)
    feed.request_camera.assert_not_called()
    assert d.command(feed, {**cmd, "suggestion": d.status()["suggestions"][0]["id"]}, 0.31)
    feed.request_camera.assert_called_once_with(23, 3, 255)


def test_pit_and_incident_alerts_end_and_rearm_without_repeats():
    d, feed, snap, state = CameraDirector(), Mock(), _camera(), _frame()
    state["battles"] = []
    state["rows"][0]["pit"] = True
    state["rows"][1]["events"] = {"incident": "wall"}
    state["rows"][2]["events"] = {"incident": "contact", "impact": "light"}
    state["rows"][3]["events"] = {"off_path": True}
    d.update(feed, snap, state, 0)
    assert [r["plid"] for r in d.status()["suggestions"]] == [1, 2, 3, 4]
    assert all("manual" not in item for item in d.status()["suggestions"])
    state["rows"][3]["events"] = {}
    for t in range(1, 5):
        d.update(feed, snap, state, t)
        assert len(d.status()["suggestions"]) == (3 if t < 3 else 2)
    d.update(feed, snap, state, 5)
    assert len(d.status()["suggestions"]) == 1
    d.update(feed, snap, state, 6)
    assert d.status()["suggestions"] == []
    state["rows"][0]["pit"] = False
    d.update(feed, snap, state, 6.1)
    state["rows"][0]["pit"] = True
    d.update(feed, snap, state, 6.2)
    assert len(d.status()["suggestions"]) == 1
    feed.request_camera.assert_not_called()


def test_timed_laps_use_accumulated_sectors_of_real_bests_and_prioritise_pole():
    d, feed, snap, state = CameraDirector(), Mock(), _camera(), _frame()
    state.update(session={"mode": "practice", "sectors": 3}, battles=[])
    leader, personal, pole, invalid = state["rows"]
    leader.update(best_ms=90000, best_lap_sectors_ms=[30000] * 3)
    personal.update(best_ms=93000, best_lap_sectors_ms=[31000] * 3, current_sectors=[{"ms": 30500}])
    pole.update(current_sectors=[{"ms": 30100}, {"ms": 29500}])
    invalid.update(
        best_ms=90001, best_lap_sectors_ms=[30000] * 3, current_sectors=[{"ms": 25000}], pit=True
    )
    d.update(feed, snap, state, 0)
    option, pit = d.status()["suggestions"]
    assert pit["kind"] == "pit" and pit["plid"] == 4
    assert (
        option["kind"] == "improving" and option["plid"] == 2 and "\u22120.500 s" in option["label"]
    )
    state["session"]["mode"] = "qualifying"
    d.update(feed, snap, state, 0.1)
    personal_pick, pole_pick, pit_pick = d.status()["suggestions"]
    assert pit_pick == pit
    assert (
        pole_pick["kind"] == "pole"
        and "\u22120.400 s" in pole_pick["label"]
        and personal_pick["plid"] == 2
    )
    assert "auto_pick" not in d.status()
    assert d.command(feed, {"token": 23, "auto": True}, 0.1)
    feed.request_camera.assert_called_once_with(23, 3, 255)
    personal["current_sectors"].append({"ms": 32000})
    pole["current_sectors"] = []
    d.update(feed, snap, state, 0.2)
    assert d.status()["suggestions"] == [pit]


def test_each_incident_names_the_source_and_only_light_contact_is_manual():
    d, feed, snap, state = CameraDirector(), Mock(), _camera(), _frame()
    state["battles"] = []
    for r, kind, level in zip(
        state["rows"],
        ["wall", "contact", "object", "contact"],
        [None, "strong", "medium", "light"],
        strict=True,
    ):
        r["events"] = {"incident": kind, "impact": level}
    d.update(feed, snap, state, 0)
    items = d.status()["suggestions"]
    assert len({i["label"].split(" · P")[0] for i in items}) == 4
    for row in state["rows"][:3]:
        row["events"] = {}
    snap["camera_target"] = 1
    d.update(feed, snap, state, 0.1)
    assert d.command(feed, {"token": 23, "auto": True}, 0.1)
    feed.request_camera.assert_not_called()
    assert [i["plid"] for i in d.status()["suggestions"]] == [4]


def test_positions_order_all_buttons_but_do_not_override_auto_priority():
    d, feed, snap, state = CameraDirector(), Mock(), _camera(), _frame()
    state["rows"] = [
        dict(state["rows"][0], plid=k, pos=k, name=str(k), events={}) for k in range(1, 10)
    ]
    state["battles"] = [
        {"front": k - 1, "rear": k, "gap_ms": k * 100, "gap_s": k / 10} for k in range(9, 1, -1)
    ]
    state["rows"][6]["events"] = {"incident": "object", "impact": "strong"}
    d.update(feed, snap, state, 0)
    alerts = d.status()["suggestions"]
    assert [s["pos"] for s in alerts] == [2, 3, 4, 5, 6, 7, 7, 8, 9]
    assert d.command(feed, {"token": 23, "auto": True}, 0)
    feed.request_camera.assert_called_with(23, 7, 255)
    state["rows"][6]["events"] = {}
    state["rows"][2]["pos"], state["rows"][5]["pos"] = 6, 3
    d.update(feed, {**snap, "camera_target": 7}, state, 0.2)
    assert [s["plid"] for s in d.status()["suggestions"]] == [2, 6, 4, 5, 3, 7, 8, 9]


def test_auto_holds_the_shot_and_yields_to_manual_camera_changes():
    d, feed, snap, state = CameraDirector(), Mock(), _camera(), _frame()
    d.update(feed, snap, state, 0)
    assert d.command(feed, {"token": 23, "auto": True}, 0)
    feed.request_camera.assert_called_once_with(23, 3, 255)
    assert d.status()["pending"] == 3 and d.status()["target"] == 4
    snap["camera_target"] = 3
    state["battles"] = []
    for t in range(1, 9):
        d.update(feed, snap, state, t)
        assert d.status()["auto"] and not d.status()["pending"]
    feed.request_camera.assert_called_once()
    d.update(feed, snap, state, 9)
    feed.request_camera.assert_called_with(23, 1, 255)
    snap["camera_target"] = 1
    d.update(feed, snap, state, 9.1)
    snap["camera_view"] = 3
    d.update(feed, snap, state, 9.2)
    assert not d.status()["auto"]
    d.update(feed, snap, state, 10)
    assert d.command(feed, {"token": 23, "auto": True}, 10)
    assert d.status()["auto"]
    assert d.command(feed, {"token": 23, "view": 0, "plid": 1}, 10.1)
    assert not d.status()["auto"]
    feed.request_camera.assert_called_with(23, 1, 0)


def test_shortcuts_use_classification_skip_unavailable_cars_and_do_not_wrap():
    d, feed, snap, state = CameraDirector(), Mock(), _camera(), _frame()
    state["rows"].reverse()
    state["rows"][1]["x"] = None
    d.update(feed, snap, state, 0)
    assert d.status()["ahead"] == 2 and d.status()["behind"] is None
    snap["camera_target"] = 2
    d.update(feed, snap, state, 0.1)
    assert d.status()["ahead"] == 1 and d.status()["behind"] == 4
    state["rows"][1].update(x=42, pos=1)
    d.update(feed, snap, state, 0.2)
    assert d.status()["leader"] is None and d.status()["ahead"] is None
    assert d.command(feed, {"token": 23, "plid": 4, "view": 255}, 0.3)
    assert d.status()["ahead"] is d.status()["behind"] is None
    assert "P4" in d.status()["feedback"]
    d.update(feed, snap, state, 1)
    d.update(feed, snap, state, 2)
    assert d.status()["feedback"] and not d.status()["pending"]
    for t in (3, 4, 5):
        d.update(feed, snap, state, t)
    assert not d.status()["feedback"]


def test_auto_says_why_without_a_rank_and_repeated_activation_cannot_bypass_the_hold():
    d, feed, snap, state = CameraDirector(), Mock(), _camera(), _frame()
    for row, impact in zip(state["rows"], ("medium", "strong", "light"), strict=False):
        row["events"] = {"incident": "contact", "impact": impact}
    d.update(feed, snap, state, 0)
    auto = {"token": 23, "auto": True}
    assert d.command(feed, auto, 0)
    feed.request_camera.assert_called_once_with(23, 2, 255)
    snap["camera_target"] = 2
    d.update(feed, snap, state, 0.1)
    why = f"{tr('Auto')} · {tr('Cars')} · {tr('Strong')} · P2"
    assert "auto_pick" not in d.status() and d.status()["feedback"] == why
    state["rows"][1]["events"] = {}
    d.update(feed, snap, state, 0.2)
    assert d.command(feed, auto, 0.2) and d.status()["feedback"] == why
    assert feed.request_camera.call_count == 1


@pytest.mark.parametrize("initial", [0, 1, 2, 3, 4])
def test_default_tv_keeps_the_driver_and_never_resets_a_later_manual_choice(initial):
    d, feed, snap, state = CameraDirector(), Mock(), _camera(), _frame()
    snap["camera_view"] = initial
    d.update(feed, {**snap, "camera_allowed": False}, state, 0)
    feed.request_camera.assert_not_called()
    d.update(feed, snap, state, 0.1)
    assert d.status()["view"] == initial
    if initial == 2:
        feed.request_camera.assert_not_called()
    else:
        feed.request_camera.assert_called_once_with(23, 4, 2)
        assert d.status()["pending"] == 4
    snap["camera_view"] = 2
    d.update(feed, snap, state, 0.2)
    assert d.status()["pending"] is None
    feed.reset_mock()
    snap["camera_view"] = 3
    d.update(feed, snap, state, 0.3)
    d.update(feed, {**snap, "camera_token": 24}, state, 0.4)
    d.update(feed, {**snap, "camera_allowed": False}, state, 0.5)
    d.update(feed, snap, state, 0.6)
    assert d.status()["view"] == 3
    assert not d.command(feed, {"token": 23, "plid": 4, "view": 4}, 0.7)
    assert not d.command(feed, {"token": 23, "plid": 4, "view": 20}, 0.7)
    assert not d.command(feed, {"token": 23, "plid": 4, "adjust": "left"}, 0.7)
    feed.request_camera.assert_not_called()
    # A shot that follows the car is asked for like a view of LFS.
    assert d.command(feed, {"token": 23, "plid": 4, "view": 17}, 0.7)
    feed.request_camera.assert_called_once_with(23, 4, 17)
    d.update(feed, {**snap, "camera_view": 17}, state, 0.75)
    assert d.status()["view"] == 17 and d.status()["pending"] is None
    feed.reset_mock()
    assert d.command(feed, {"token": 23, "plid": 2, "view": 255}, 0.8)
    feed.request_camera.assert_called_once_with(23, 2, 255)


def test_opening_without_a_target_waits_for_a_driver_instead_of_switching_to_the_leader():
    d, feed, snap, state = CameraDirector(), Mock(), _camera(), _frame()
    snap.update(camera_target=None, camera_view=3)
    d.update(feed, snap, state, 0)
    feed.request_camera.assert_not_called()
    assert d.command(feed, {"token": 23, "plid": 3, "view": 255}, 0.1)
    feed.request_camera.assert_called_once_with(23, 3, 2)


def test_default_auto_holds_the_opening_shot_then_directs_until_manual_override():
    d, feed, snap, state = CameraDirector(initial_auto=True), Mock(), _camera(), _frame()
    d.update(feed, {**snap, "camera_target": None}, state, 0)
    feed.request_camera.assert_not_called()
    for tick in range(1, 10):
        d.update(feed, snap, state, tick)
        assert d.status()["auto"]
        feed.request_camera.assert_not_called()
    d.update(feed, snap, state, 10)
    feed.request_camera.assert_called_once_with(23, 3, 255)
    d.update(feed, {**snap, "camera_target": 3}, state, 10.1)
    assert d.status()["auto"]
    d.update(feed, snap, state, 10.2)  # A manual switch in LFS also takes priority.
    assert not d.status()["auto"]
    for tick in range(11, 23):
        d.update(feed, snap, state, tick)
    assert feed.request_camera.call_count == 1


def test_stale_camera_never_restarts_or_retargets_a_new_owner():
    d, feed, snap, state = CameraDirector(), Mock(), _camera(), _frame()
    d.update(feed, snap, state, 0)
    assert d.command(feed, {"token": 23, "auto": True}, 0)
    d.update(feed, snap, state, 1)
    d.update(feed, snap, state, 1.6)
    assert not d.status()["auto"]
    feed.cancel_camera.assert_called_once()
    assert not d.command(feed, {"token": 23, "auto": True}, 4)
    d.update(feed, {**snap, "camera_token": 24}, state, 4)
    assert not d.command(feed, {"token": 23, "auto": True}, 4)
    assert not d.status()["auto"]
    d.update(feed, {**snap, "camera_allowed": False}, state, 5)
    assert not d.status()["allowed"] and not d.status()["suggestions"]
    feed.request_camera.assert_called_once()


def test_auto_survives_a_roster_change_and_a_restart_but_not_a_pause_or_another_track():
    d, feed, snap, state = CameraDirector(initial_tv=False), Mock(), _camera(), _frame()
    state["battles"] = []
    snap["camera_target"] = 1
    d.update(feed, snap, state, 0)
    assert d.command(feed, {"token": 23, "auto": True}, 0)
    # A driver joining, leaving or returning from the garage renews the token.
    snap["camera_token"] = 24
    d.update(feed, snap, state, 0.1)
    assert d.status()["auto"] and d.status()["token"] == 24
    for tick in range(1, 11):
        d.update(feed, snap, state, tick)
    feed.request_camera.assert_called_once_with(24, 2, 255)
    snap["camera_target"] = 2
    d.update(feed, snap, state, 10.1)
    assert d.status()["auto"] and not d.status()["pending"]
    # Pausing hides the cars and still ends Auto.
    d.update(feed, {**snap, "camera_allowed": False, "spectator_paused": True}, state, 10.2)
    d.update(feed, {**snap, "camera_token": 25}, state, 10.3)
    assert not d.status()["auto"]
    assert d.command(feed, {"token": 25, "auto": True}, 10.3)
    # The race is started again: another session of the same track, and Auto goes on with it.
    state["session"]["epoch"] = 2
    d.update(feed, {**snap, "camera_token": 26}, state, 10.4)
    assert d.status()["auto"] and d.status()["token"] == 26
    # Another track is another event.
    state["session"].update(track="AS1", epoch=3)
    d.update(feed, {**snap, "camera_token": 27}, state, 10.5)
    assert not d.status()["auto"]


def test_auto_goes_on_with_a_race_that_is_started_again():
    """Seen in LFS: a restart is another session, with no car on camera for 0.8 s in between."""
    d, feed, snap, state = CameraDirector(initial_tv=False), Mock(), _camera(), _frame()
    state["battles"] = []
    state["session"].update(track="BL1", epoch=1, replay=False)
    snap["camera_target"] = 1
    d.update(feed, snap, state, 0)
    assert d.command(feed, {"token": 23, "auto": True}, 0)
    gap = {**snap, "camera_allowed": False}
    d.update(feed, {**gap, "camera_token": 24}, state, 1.0)
    assert not d.status()["allowed"] and not d.status()["auto"]
    state["session"]["epoch"] = 2
    d.update(feed, {**snap, "camera_token": 25}, state, 1.8)
    assert d.status()["auto"] and d.status()["token"] == 25
    # Back from the setup screen much later, it is another race: whoever comes back decides.
    d.update(feed, {**gap, "camera_token": 26}, state, 2.0)
    state["session"]["epoch"] = 3
    d.update(feed, {**snap, "camera_token": 27}, state, 5.5)
    assert not d.status()["auto"]
    # A pause in between ends it, as it does within a session.
    assert d.command(feed, {"token": 27, "auto": True}, 5.5)
    d.update(feed, {**gap, "camera_token": 28, "spectator_paused": True}, state, 5.6)
    state["session"]["epoch"] = 4
    d.update(feed, {**snap, "camera_token": 29}, state, 5.9)
    assert not d.status()["auto"]
    # And a replay is not the race it shows, nor the other way round.
    assert d.command(feed, {"token": 29, "auto": True}, 5.9)
    state["session"].update(epoch=5, replay=True)
    d.update(feed, {**snap, "camera_token": 30}, state, 6.0)
    assert not d.status()["auto"]
    feed.request_camera.assert_not_called()


def test_auto_bridges_the_gap_between_the_two_packets_of_a_roster_change():
    d, feed, snap, state = CameraDirector(initial_tv=False), Mock(), _camera(), _frame()
    state["battles"] = []
    snap["camera_target"] = 1
    d.update(feed, snap, state, 0)
    assert d.command(feed, {"token": 23, "auto": True}, 0)
    # IS_PLL and the IS_STA with the new player count arrive some 15 ms apart.
    # A snapshot taken in between has no cars to offer.
    gap = {**snap, "camera_allowed": False}
    d.update(feed, {**gap, "camera_token": 24}, state, 0.1)
    assert not d.status()["allowed"] and not d.status()["auto"]
    d.interrupt(feed, gap, 0.2)
    d.update(feed, {**snap, "camera_token": 25}, state, 0.3)
    assert d.status()["auto"] and d.status()["token"] == 25
    # Losing control for longer is not a roster change.
    d.update(feed, {**gap, "camera_token": 26}, state, 0.4)
    d.update(feed, {**snap, "camera_token": 27}, state, 1.0)
    assert not d.status()["auto"]
    assert d.command(feed, {"token": 27, "auto": True}, 1.0)
    d.update(feed, {**gap, "camera_token": 28, "spectator_paused": True}, state, 1.1)
    d.update(feed, {**snap, "camera_token": 29}, state, 1.2)
    assert not d.status()["auto"]
    feed.request_camera.assert_not_called()


@pytest.mark.parametrize("leaver", [3, 4])
def test_auto_continues_when_a_car_leaves_during_one_of_its_cuts(leaver):
    """Either the requested car or the one on camera goes to the garage."""
    d, feed, snap, state = CameraDirector(initial_tv=False), Mock(), _camera(), _frame()
    d.update(feed, snap, state, 0)
    assert d.command(feed, {"token": 23, "auto": True}, 0)
    feed.request_camera.assert_called_once_with(23, 3, 255)
    state["rows"] = [row for row in state["rows"] if row["plid"] != leaver]
    if leaver == 4:
        snap["camera_target"] = 1  # LFS shows another car by itself.
    d.update(feed, snap, state, 0.1)
    assert d.status()["auto"] and d.status()["pending"] is None
    feed.cancel_camera.assert_called_once()
    feed.request_camera.assert_called_once()


async def test_auto_stays_on_while_the_car_on_air_visits_the_garage(tab, qapp):
    def frame(target):
        data = bytearray(is_sta(view_plid=target, in_game_cam=2, flags=ISS_GAME))
        data[12] = 3
        return bytes(data)

    async with FakeInSim() as lfs:
        tab.set_insim_target("127.0.0.1", lfs.port)
        tab.set_camera_overlay(True)
        conn = await lfs.connection(0)
        await until(lambda: conn.isi is not None)
        await conn.send(
            frame(3),
            *(is_npl(plid, ptype=4, ucid=plid, num_p=3) for plid in (3, 5, 7)),
            is_mci(3, 5, 7),
        )

        def status():
            qapp.processEvents()
            return tab._camera.status()

        await until(lambda: status()["auto"] and status()["target"] == 3)
        # IS_PLP: the car on camera goes to the garage. LFS shows the next one.
        await conn.send(is_plp(3), frame(5), is_mci(5, 7))
        await until(lambda: status()["target"] == 5)
        assert status()["auto"]
        token = status()["token"]
        # Its spontaneous IS_NPL on leaving the garage renews the roster.
        await conn.send(is_npl(3, ptype=4, ucid=3, num_p=3), is_mci(5, 7, 3))
        await until(lambda: status()["token"] != token)
        assert status()["auto"] and status()["target"] == 5
        tab.set_camera_overlay(False)


@pytest.mark.parametrize("floating", [True, False])
async def test_auto_stays_on_when_another_driver_leaves_the_race(tab, qapp, monkeypatch, floating):
    """LFS reports the smaller grid in a second packet. No car is offered in between."""
    monkeypatch.setattr(camera_director, "_GAP_S", 30.0)  # a slow machine is not the subject

    def frame(players):
        data = bytearray(is_sta(view_plid=3, in_game_cam=2, flags=ISS_GAME))
        data[12] = players
        return bytes(data)

    async with FakeInSim() as lfs:
        tab.set_insim_target("127.0.0.1", lfs.port)
        if floating:
            tab.set_camera_overlay(True)
        else:
            tab._serve.click()
        conn = await lfs.connection(0)
        await until(lambda: conn.isi is not None)
        await conn.send(
            frame(3),
            *(is_npl(plid, ptype=4, ucid=plid, num_p=3) for plid in (3, 5, 7)),
            is_mci(3, 5, 7),
        )

        def status():
            qapp.processEvents()
            return tab._camera.status()

        await until(lambda: status()["allowed"] and status()["target"] == 3)
        if not floating:
            tab._host_camera._auto.click()
        await until(lambda: status()["auto"])
        await conn.send(is_pll(7), is_mci(3, 5))
        await until(lambda: not status()["allowed"])
        await conn.send(frame(2), is_mci(3, 5))
        await until(lambda: status()["allowed"])
        assert status()["auto"]
        if floating:
            tab.set_camera_overlay(False)
        else:
            tab._serve.click()


def test_studio_overlay_checkbox_and_panel_close_are_independent_of_serving(
    qapp, tmp_path, monkeypatch
):
    from lfs_telemetry.studio.main_window import MainWindow

    monkeypatch.setattr(observer_fixtures.observer_tab, "SpectatorFeed", Mock())
    captures = tmp_path / "captures"
    captures.mkdir()
    window = MainWindow(captures)
    try:
        tabs = window._center
        checkbox = tabs.live.spectator_camera
        observer = tabs.observer
        assert not checkbox.isChecked()
        checkbox.click()
        assert observer._panel.isVisible() and not observer.is_serving()
        observer._panel.close()
        assert not checkbox.isChecked() and observer._panel is None
        observer._serve.click()
        assert observer.is_serving() and not checkbox.isChecked()
        checkbox.click()
        checkbox.click()
        assert observer._panel is None and observer.is_serving()
    finally:
        dispose(window)


async def test_only_opening_camera_controls_requests_tv_once_for_the_existing_driver(tab, qapp):
    async with FakeInSim() as lfs:
        tab.set_insim_target("127.0.0.1", lfs.port)
        tab._serve.click()
        conn = await lfs.connection(0)
        await until(lambda: conn.isi is not None)

        def frame(view):
            packet = bytearray(is_sta(view_plid=7, in_game_cam=view, flags=ISS_GAME))
            packet[12] = 2
            return bytes(packet)

        await conn.send(
            frame(3),
            is_npl(3, ptype=4, ucid=3, num_p=2),
            is_npl(7, ptype=4, ucid=7, num_p=2),
            is_mci(3, 7),
        )

        def cuts():
            qapp.processEvents()
            return [p for p in conn.received if p[1] == ISP["ISP_SCC"]]

        def has_timing():
            qapp.processEvents()
            return tab._last_state and len(tab._last_state["rows"]) == 2

        await until(has_timing)
        assert not cuts()
        tab.set_camera_overlay(True)
        await until(cuts)
        assert cuts() == [build_scc_packet(7, 2)]
        assert not tab._panel._views[2].isChecked()
        await conn.send(frame(2), is_mci(3, 7))
        await until(lambda: cuts() and tab._panel._views[2].isChecked())
        assert cuts() == [build_scc_packet(7, 2)]
        tab.set_camera_overlay(False)
        tab._serve.click()


async def test_overlay_without_browser_and_alongside_read_only_timing(tab, qapp):
    def frame(target, view, flags=ISS_GAME):
        data = bytearray(is_sta(view_plid=target, in_game_cam=view, flags=flags))
        data[12] = 2
        return bytes(data)

    async with FakeInSim() as lfs:
        tab.set_insim_target("127.0.0.1", lfs.port)
        tab.set_camera_overlay(True)
        assert not tab.is_serving() and tab._panel.isVisible()
        feed = tab._direct
        conn = await lfs.connection(0)
        await until(lambda: conn.isi is not None)
        await conn.send(
            frame(7, 2),
            is_npl(3, ptype=4, ucid=3, num_p=2),
            is_npl(7, ptype=4, ucid=7, num_p=2),
            is_mci(3, 7),
        )

        def ready(target, view):
            qapp.processEvents()
            state = tab._camera.status()
            return state["allowed"] and state["target"] == target and state["view"] == view

        def cuts():
            qapp.processEvents()
            return [p for p in conn.received if p[1] == ISP["ISP_SCC"]]

        await until(lambda: ready(7, 2))
        tab._panel._leader.click()
        await until(cuts)
        assert cuts() == [build_scc_packet(3, 255)]
        await conn.send(frame(3, 2), is_mci(3, 7))
        await until(lambda: ready(3, 2))
        tab._serve.click()
        assert tab._direct is feed
        await until(lambda: ready(3, 2) and tab._last_state)

        def browser_view():
            state = observer_fixtures.fetch(tab, "/state.json")
            assert state["me"] is None and not any(row["me"] for row in state["rows"])
            assert "director" not in state and "camera_target" not in state
            return state["session"]["epoch"]

        epoch = browser_view()
        http_conn = http.client.HTTPConnection("127.0.0.1", tab._server.port(), timeout=3)
        try:
            http_conn.request("POST", "/camera", body=b"{}")
            assert http_conn.getresponse().status == 501
        finally:
            http_conn.close()
        assert len(cuts()) == 1
        tab._panel._views[3].click()
        await until(lambda: len(cuts()) == 2)
        assert cuts()[-1] == build_scc_packet(3, 3)
        await conn.send(frame(3, 3), is_mci(3, 7))
        await until(lambda: ready(3, 3))
        assert tab._panel._views[3].isChecked()
        await conn.send(frame(7, 3), is_mci(3, 7))
        await until(lambda: ready(7, 3))
        assert browser_view() == epoch and len(cuts()) == 2
        await conn.send(frame(7, 3, ISS_GAME | ISS_PAUSED))
        await until(lambda: not ready(7, 3) and not tab._panel._driver.isEnabled())
        tab._panel._leader.click()
        await conn.send(frame(7, 3), is_mci(3, 7))
        await until(lambda: ready(7, 3))
        assert browser_view() == epoch and len(cuts()) == 2
        # A regular viewer cannot use an operator's temporary permission.
        assert not tab._control.isChecked() and not tab._control_url()
        tab._control.click()
        assert tab._control_url().startswith(tab.addresses()[0] + "#camera=")
        key = tab._control_key

        def granted():
            qapp.processEvents()
            return json.loads(_request(tab._server, key)[1])["director"].get("token")

        await until(granted)
        remote = {"token": granted(), "auto": True}
        assert _request(tab._server, command=remote)[0] == 403
        assert _request(tab._server, key, remote)[0] == 200
        await until(lambda: len(cuts()) == 3)
        assert cuts()[-1] == build_scc_packet(3, 255)
        await conn.send(frame(3, 3), is_mci(3, 7))
        await until(lambda: ready(3, 3))
        assert tab._camera.status()["auto"]
        tab._control.click()
        assert not tab._control_url() and not tab._camera.status()["auto"]
        assert _request(tab._server, key)[0] == 403
        assert browser_view() == epoch and len(cuts()) == 3
        tab._serve.click()
        assert not tab.is_serving() and tab._direct is feed and tab._panel.isVisible()
        tab._panel.close()
        assert tab._direct is None and not tab._poll.isActive()


def test_the_cameras_beside_the_track_are_told_of_and_changed_without_touching_auto_or_the_car():
    d, feed, snap, state = (
        CameraDirector(initial_tv=False, initial_auto=True),
        Mock(),
        _camera(),
        _frame(),
    )
    feed.request_track_cameras.return_value = True
    d.update(feed, snap, state, 0)
    assert d.status()["track_cameras"] == [0, 0]
    feed.reset_mock()
    # A track that the program has no road of has no cameras to stand at.
    assert not d.command(feed, {"token": 23, "plid": 4, "view": 19}, 0.1)
    feed.request_camera.assert_not_called()
    assert d.status()["auto"]
    beside = {"track": "BL1", "working": 11, "off": [640]}
    d.update(feed, {**snap, "camera_beside": beside}, state, 0.2)
    assert d.status()["track_cameras"] == [11, 1]
    cmd = {"token": 23, "track_cameras": "off"}
    assert not d.command(feed, {**cmd, "token": 22}, 0.3)
    assert not d.command(feed, {**cmd, "track_cameras": "gone"}, 0.3)
    assert not d.command(feed, {**cmd, "plid": 4}, 0.3)
    feed.request_track_cameras.assert_not_called()
    assert d.command(feed, cmd, 0.3)
    feed.request_track_cameras.assert_called_once_with(23, "off")
    assert d.command(feed, {**cmd, "track_cameras": "all"}, 0.3)
    feed.request_track_cameras.assert_called_with(23, "all")
    assert d.status()["auto"], "a camera done without is not a choice of car or view"
    feed.request_track_cameras.return_value = False
    assert not d.command(feed, cmd, 0.3)
    # With cameras the view is asked for like any other, and chosen by hand it ends Auto.
    feed.reset_mock()
    assert d.command(feed, {"token": 23, "plid": 4, "view": 19}, 0.4)
    feed.request_camera.assert_called_once_with(23, 4, 19)
    assert not d.status()["auto"]
    d.stop(feed)
    assert d.status()["track_cameras"] == [0, 0]
