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
from typing import Any, ClassVar

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry.lfs_paths import settings as app_settings
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets import observer_tab
from lfs_telemetry.studio.widgets._format import format_gear
from lfs_telemetry.studio.widgets.observer_tab import KEY_LAN, KEY_SERVE, ObserverTab, page_strings
from lfs_telemetry.telemetry.observer_feed import observer_state
from tests.studio._live_fixtures import VIEW_PLID, dispose, real_snapshot


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


class _Runner:
    """The part of ``CaptureRunner`` the live reader uses."""

    def __init__(self) -> None:
        self.live_file = ""

    def status(self) -> dict:
        return {"running": bool(self.live_file), "live_file": self.live_file}


@pytest.fixture(autouse=True)
def _own_settings_and_port(monkeypatch):
    for key in (KEY_SERVE, KEY_LAN):
        app_settings().remove(key)
    monkeypatch.setattr(observer_tab, "DEFAULT_PORT", 0)  # any free port, never a fixed one
    yield
    for key in (KEY_SERVE, KEY_LAN):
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


def test_the_page_follows_the_live_snapshot(tab):
    tab._serve.setChecked(True)
    source = tab._source

    assert fetch(tab, "/state.json")["live"] is False
    snap = real_snapshot(track="BL1")
    source.feed(snap)
    state = fetch(tab, "/state.json")
    assert state["live"] is True
    assert state["session"]["track"] == "BL1" and state["session"]["cars"] == 11
    assert [row["name"] for row in state["rows"]][:2] == ["AI 1", "AI 6"]
    me = state["me"]
    assert state["rows"][me["row"]]["name"] == "unnamed"
    # How the observed car is being driven: first gear at 27 km/h,
    # 23.3 s into its lap, 2.7 s slower than its best.
    assert (me["speed_kmh"], me["gear"]) == (27.3, "1")
    assert not me.keys() & {"rpm", "throttle_pct", "brake_pct"}
    assert me["pace_3_ms"] is None
    assert all(wheel["lock"] is None for wheel in me["tyres"])
    assert (me["lap_ms"], me["delta_ms"]) == (23_298, 2749)
    assert me["ahead"]["name"] == "AI 10" and me["ahead"]["trend_s"] is None
    outline = fetch(tab, "/track.json")
    assert outline["track"] == "BL1" and len(outline["xy"]) > 100


def _lap_of_the_observed_car(lap: int, gap_ahead_s: float, ts: float) -> dict:
    """The real snapshot with the observed car on ``lap``, that far behind the car in front."""
    snap = real_snapshot(ts=ts)
    mine = next(row for row in snap["standings"] if row["plid"] == VIEW_PLID)
    mine.update(lap=lap, interval_s=gap_ahead_s)
    return snap


def test_the_page_says_whether_the_car_in_front_comes_closer(tab):
    tab._serve.setChecked(True)
    source = tab._source
    source.feed(_lap_of_the_observed_car(3, 2.04, 100.0))
    source.feed(_lap_of_the_observed_car(4, 2.04, 190.0))  # over the line: the first reading
    assert fetch(tab, "/state.json")["me"]["ahead"]["trend_s"] is None
    source.feed(_lap_of_the_observed_car(5, 1.54, 280.0))  # and a lap later
    ahead = fetch(tab, "/state.json")["me"]["ahead"]
    assert (ahead["name"], ahead["gap_s"], ahead["trend_s"]) == ("AI 10", 1.54, -0.5)
    # Along the lap the gap moves; what it changed over the last lap stays.
    source.feed(_lap_of_the_observed_car(5, 1.1, 300.0))
    assert fetch(tab, "/state.json")["me"]["ahead"]["trend_s"] == -0.5
    source._lose_data()
    assert fetch(tab, "/state.json")["me"]["ahead"]["trend_s"] is None
    source.feed(_lap_of_the_observed_car(6, 1.0, 370.0))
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


def test_when_the_data_stop_the_page_keeps_the_picture_and_says_so(tab):
    tab._serve.setChecked(True)
    source = tab._source
    source.feed(
        real_snapshot(fuel_margin_laps=-0.5, race_laps_total=10, speed_delta_kmh_vs_best=3.1)
    )
    me = fetch(tab, "/state.json")["me"]
    assert me["fuel_margin_laps"] == -0.5 and me["speed_delta_kmh"] == 3.1
    source._lose_data()  # the capture stopped, or the game is paused
    assert source.is_stale and source.snapshot == {}
    state = fetch(tab, "/state.json")
    assert state["live"] is False and len(state["rows"]) == 11
    assert state["me"]["fuel_margin_laps"] is None
    assert state["me"]["speed_delta_kmh"] is None
    source.feed(real_snapshot(ts=428_900.0))
    assert fetch(tab, "/state.json")["live"] is True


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

    def __init__(self) -> None:
        self._port: int | None = None
        self._lan = False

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

    def set_state(self, state: dict) -> None: ...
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
    tab._source.feed(real_snapshot())
    qapp.processEvents()
    qapp.processEvents()
    assert tr("live") in tab._signal.text()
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
    snap = real_snapshot(race_laps_total=20)
    leader, driver = snap["standings"][0], snap["standings"][-1]
    leader.update(lap=4, best_lap_ms=90_000)
    driver.update(gap_to_leader_s=2.1, best_lap_ms=91_000, last_lap_ms=91_650)
    tab._source.feed(snap)
    qapp.processEvents()
    assert tr("Race") in tab._message.text()
    assert leader["name"] in tab._message.text() and "1:30.000" in tab._message.text()
    assert tab._position.note_text() == tr("To leader {gap}").format(gap="+2.1 s")
    assert tab._lap.note_text() == f"{tr('Leader')} · 4/20"
    assert "+0.650" in tab._last.note_text()
    assert "+1.000" in tab._best.note_text()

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
    tab._source.feed({**snap, "session_mode": "qualifying"})
    assert tab._last.note_text() == tr("Personal best")
    assert not tab._position.note_text() and not tab._lap.note_text()
    tab._source.feed({**snap, "insim_connected": False})
    assert tr("Data paused") in tab._signal.text() and not tab._summary.isVisible()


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
