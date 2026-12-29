"""Studio tells the user's assistant what is open, and opens what it is asked to."""

from __future__ import annotations

import shutil
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import QCoreApplication
from PySide6.QtWidgets import QMenu

from lfs_telemetry.app import assistant_link as link
from lfs_telemetry.app.assistant_apps import ConnectError
from lfs_telemetry.app.assistant_protocol import ToolError
from lfs_telemetry.app.capture_runner import CaptureRunner
from lfs_telemetry.lfs_paths import settings
from lfs_telemetry.studio import assistant
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.main_window import MainWindow
from lfs_telemetry.studio.widgets import assistant_bubble
from lfs_telemetry.studio.widgets.live_data_source import shared_live_source
from tests._assistant import allow, ask, rows
from tests.studio._live_fixtures import real_snapshot
from tests.studio._workbook_fixtures import dispose

pytestmark = pytest.mark.usefixtures("no_unanswered_dialogs")

SAMPLES = Path(__file__).resolve().parents[2] / "assets"
LAP1, LAP2, LAP3 = (f"synthetic_BL1_FBM_lap{number:02d}" for number in (1, 2, 3))


class OnThisPC:
    """An assistant that keeps its settings here, and not in the profile of anybody."""

    left = "reopen"

    def __init__(self, name: str) -> None:
        self.name, self.entry, self.trouble = name, "", None

    def installed(self) -> bool:
        return True

    def state(self) -> str:
        return self.entry

    def connect(self) -> None:
        if self.trouble is not None:
            raise self.trouble
        self.entry = "here"

    def disconnect(self) -> None:
        if self.trouble is not None:
            raise self.trouble
        self.entry = ""

    def address(self, question: str) -> str:
        return f"{self.name.lower()}://new?q={question}"


@pytest.fixture
def there(monkeypatch) -> dict[str, OnThisPC]:
    found = {"claude": OnThisPC("Claude"), "chatgpt": OnThisPC("ChatGPT")}
    monkeypatch.setattr(assistant, "ASSISTANTS", found)
    monkeypatch.setattr(assistant_bubble, "ASSISTANTS", found)
    monkeypatch.setattr(assistant, "survey", lambda: {key: a.state() for key, a in found.items()})
    monkeypatch.setattr(assistant, "_LOOK_MS", 20)
    return found


@pytest.fixture
def workspace(tmp_path) -> Path:
    folder = tmp_path / "Laps" / "BL1" / "FBM" / "2026-05-01 10-00-00"
    folder.mkdir(parents=True)
    for name in (LAP1, LAP2):
        shutil.copy2(SAMPLES / f"{name}.csv", folder)
    return tmp_path / "Laps"


@pytest.fixture
def window(qapp, there, workspace):
    window = MainWindow(workspace)
    window.show()
    assert window._captures.wait_until_indexed()
    yield window
    dispose(window)


@pytest.fixture
def connected(window):
    """Studio with one of the assistants connected."""
    window._assistant.start()
    window._assistant.connect_to("claude")
    pump(lambda: _said().get("allowed"), "leave to read")
    return window


def pump(condition: Callable[[], object], what: str = "it", timeout_s: float = 10.0) -> None:
    """Let Studio go on until something happens."""
    deadline = time.monotonic() + timeout_s
    while not condition():
        assert time.monotonic() < deadline, f"timed out waiting for {what}"
        QCoreApplication.processEvents()
        time.sleep(0.005)


def go_on(looks: int = 5) -> None:
    """Let Studio look at things a few times."""
    until = time.monotonic() + looks * 0.03
    pump(lambda: time.monotonic() > until)


def asked(name: str, **arguments) -> dict:
    """What the server answers from outside, while Studio goes on."""
    with ThreadPoolExecutor(1) as outside:
        answer = outside.submit(ask, name, **arguments)
        pump(answer.done, name)
        return answer.result()


def _said() -> dict:
    return link.read(link.STATE)


def _open(window, *names: str) -> None:
    paths = {capture.path.stem: capture.path for capture in window._captures.captures()}
    assert window._captures.select_paths([paths[name] for name in names]) == len(names)
    laps = window._center.lap_set
    pump(lambda: len(laps.laps()) == len(names), "the laps")


def _told(**expected) -> Callable[[], bool]:
    return lambda: expected.items() <= (_said().get("studio") or {}).items()


# ----- Who may read ---------------------------------------------------


def test_without_an_assistant_nothing_is_written(window):
    window._assistant.start()
    go_on()
    # Only the place where one that comes by itself can leave a note.
    assert not window._assistant.allowed and list(link.folder().iterdir()) == []


def test_connecting_one_lets_it_read_from_then_on(window, there, workspace):
    bridge = window._assistant
    heard = []
    bridge.changed.connect(lambda: heard.append((bridge.chosen, bridge.working)))
    bridge.start()
    bridge.connect_to("claude")
    assert bridge.working == "claude" and not bridge.allowed
    pump(lambda: bridge.allowed)
    assert there["claude"].entry == "here" and there["chatgpt"].entry == ""
    assert bridge.found == {"claude": "here", "chatgpt": ""}
    assert heard[0] == ("", "claude") and heard[-1] == ("claude", "")
    pump(lambda: _said().get("allowed"))
    assert _said()["workspace"] == str(workspace)
    assert asked("list_laps")["found"] == 2


def test_the_next_studio_goes_on_with_the_same_assistant(connected, workspace):
    assert connected.close()
    again = MainWindow(workspace)
    try:
        assert again._assistant.allowed and again._assistant.chosen == "claude"
    finally:
        dispose(again)


def test_one_that_cannot_be_connected_may_not_read(window, there):
    bridge, heard = window._assistant, []
    bridge.failed.connect(lambda *what: heard.append(what))
    bridge.start()
    there["chatgpt"].trouble = ConnectError("settings", "config.toml: line 3")
    bridge.connect_to("chatgpt")
    pump(lambda: heard)
    assert heard == [("chatgpt", "settings", "config.toml: line 3")]
    assert not bridge.allowed and bridge.working == "" and not _said().get("allowed")


def test_one_connected_by_hand_may_read(window):
    window._assistant.start()
    window._assistant.connected_by_hand()
    assert window._assistant.allowed and window._assistant.chosen == assistant.BY_HAND
    pump(lambda: _said().get("allowed"))
    assert asked("list_laps")["found"] == 2


def _comes(client: str, ago_s: float = 0.0) -> None:
    """An assistant that Studio did not connect wants to read."""
    link.write(link.ASKS, {"client": client, "version": "1", "met": time.time() - ago_s})


def test_one_that_comes_by_itself_reads_once_it_is_let_in(window, there, workspace):
    bridge = window._assistant
    bridge.start()
    _comes("claude-code", ago_s=13 * 3600)
    bridge.look_who_asks()
    # Until that look is over, another one would only wait for what it had already read.
    pump(lambda: not bridge._turns.pending, "the look")
    assert bridge.asking == "", "it was another day"
    _comes("Claude")
    bridge.look_who_asks()
    pump(lambda: bridge.asking)
    assert bridge.asking == "Claude" and not bridge.allowed
    with pytest.raises(ToolError, match="has not let"):
        asked("list_laps")
    bridge.let_in()
    assert (bridge.chosen, bridge.asking, bridge.seen["client"]) == ("claude", "", "Claude")
    pump(lambda: _said().get("allowed"))
    assert asked("list_laps")["found"] == 2
    pump(lambda: not (link.folder() / link.ASKS).exists())
    # Its settings say nothing of the program, and nothing is missing in them.
    bridge.look_for_assistants()
    pump(lambda: bridge.found)
    assert there["claude"].entry == "" and not bridge.lost
    assert window.close()
    again = MainWindow(workspace)
    try:
        assert again._assistant.chosen == "claude" and not again._assistant.lost
    finally:
        dispose(again)


def test_one_that_is_turned_away_waits_to_be_asked_something(window):
    bridge = window._assistant
    bridge.start()
    _comes("Some other assistant")
    bridge.look_who_asks()
    pump(lambda: bridge.asking)
    assert bridge.asking == "Some other assistant"
    bridge.turn_away()
    assert bridge.asking == "" and not bridge.allowed
    pump(lambda: _said() == {"allowed": False})
    pump(lambda: not (link.folder() / link.ASKS).exists())
    _comes("Some other assistant")
    bridge.look_who_asks()
    pump(lambda: bridge.asking)
    bridge.let_in()
    assert bridge.chosen == assistant.BY_HAND


def test_a_connection_taken_out_of_its_settings_is_noticed(connected, there):
    assert not connected._assistant.lost
    there["claude"].entry = "other"
    connected._assistant.look_for_assistants()
    pump(lambda: connected._assistant.lost)


def test_disconnecting_takes_leave_away_and_everything_written_down(connected, there):
    there["chatgpt"].entry = "other"  # an older copy of the program put it there
    for name in (link.SEEN, link.ASKS, link.NOW, link.BOOK):
        link.write(name, {"names": ["of other players"]})
    connected._assistant.disconnect_all()
    assert not connected._assistant.allowed and connected._assistant.chosen == ""
    pump(lambda: not connected._assistant.working)
    pump(lambda: [file.name for file in link.folder().iterdir()] == [link.STATE])
    assert _said() == {"allowed": False}
    assert there["claude"].entry == there["chatgpt"].entry == ""
    go_on()
    assert _said() == {"allowed": False}
    with pytest.raises(ToolError, match="no longer does"):
        asked("list_laps")


def test_one_that_cannot_be_disconnected_does_not_keep_the_others(connected, there):
    bridge, heard = connected._assistant, []
    bridge.failed.connect(lambda *what: heard.append(what))
    there["claude"].trouble = ConnectError("write", "it is read only")
    there["chatgpt"].entry = "here"
    bridge.disconnect_all()
    pump(lambda: heard)
    assert heard == [("claude", "write", "it is read only")]
    assert there["chatgpt"].entry == ""
    assert not bridge.allowed
    pump(lambda: _said() == {"allowed": False}, what="the door to be closed")


def test_connecting_again_opens_the_door_at_once(connected):
    connected._assistant.disconnect_all()
    connected._assistant.connect_to("chatgpt")
    pump(lambda: connected._assistant.chosen == "chatgpt")
    pump(lambda: _said().get("allowed"), timeout_s=link.HEARTBEAT_S / 2)


def test_closing_studio_right_after_disconnecting_does_not_leave_the_door_open(connected):
    connected._assistant._turns.submit("busy", lambda: time.sleep(0.2), lambda *_: None)
    connected._assistant.disconnect_all()
    assert connected.close()
    assert _said() == {"allowed": False}


def test_settings_that_were_lost_close_the_door(window, workspace):
    allow(workspace)
    link.write(link.NOW, {"cars": {}})
    window._assistant.start()
    pump(lambda: _said() == {"allowed": False})
    pump(lambda: not (link.folder() / link.NOW).exists())


def test_who_asked_last_is_known(connected):
    assert connected._assistant.seen == {}
    link.write(link.SEEN, {"client": "claude-ai", "met": 1.0})
    pump(lambda: connected._assistant.seen)
    link.write(link.SEEN, {"client": "claude-ai", "met": 1.0, "tool": "lap_report", "at": 2.0})
    pump(lambda: connected._assistant.seen.get("tool") == "lap_report")


def test_from_the_button_in_the_corner_to_the_first_question(window, monkeypatch):
    opened = []
    links = SimpleNamespace(openUrl=lambda url: opened.append(url.toString()) or True)
    monkeypatch.setattr(assistant_bubble, "QDesktopServices", links)
    bridge, engineer = window._assistant, window._engineer
    bridge.start()
    engineer.bubble.click()
    pump(lambda: bridge.found)
    _row, button = engineer.card._rows["claude"]
    button.click()
    pump(lambda: engineer.card._text.isVisible())
    assert bridge.chosen == "claude"
    engineer.card._text.setText("why?")
    engineer.card._ask.click()
    assert opened == ["claude://new?q=why?"]
    link.write(link.SEEN, {"client": "claude-ai", "met": 1.0})
    pump(lambda: not engineer.card._step.isVisible())


def test_the_engineer_is_in_the_menus(window):
    for name, action in (("&Help", "ask_action"), ("&View", "show_action")):
        entry = getattr(window._engineer, action)
        (menu,) = (each for each in entry.associatedObjects() if isinstance(each, QMenu))
        assert menu.title() == tr(name)


# ----- What is open ---------------------------------------------------


def test_what_is_open_is_told(connected):
    _open(connected, LAP1, LAP2)
    pump(_told(page="summary"))
    pump(lambda: asked("studio_context")["laps_open"] == [LAP1, LAP2])
    context = asked("studio_context")
    assert context["studio_open"] and context["page"] == "summary"
    assert context["lap_on_screen"] == LAP2 and context["reference"] == LAP1
    assert context["corner"] is None and context["recording"] is False

    page = connected._center.pages["tyres"]
    connected._center.setCurrentWidget(page)
    page._on_study_chosen(0)
    assert page.open_corner(2)
    pump(_told(page="tyres", corner=2, cursor_m=page._corners[1].apex_m))
    context = asked("studio_context")
    assert context["lap_on_screen"] == LAP1 and context["corner"] == 2
    assert context["pointed_at_m"] == pytest.approx(page._corners[1].apex_m, abs=0.1)

    connected._center.setCurrentWidget(connected._center.stint)
    pump(_told(page="stint", corner=None))


def test_the_card_knows_the_lap_and_the_corner_that_are_on_screen(connected):
    bridge = connected._assistant
    assert bridge.on_screen() == (None, None) and not bridge.recording
    _open(connected, LAP1, LAP2)
    lap, corner = bridge.on_screen()
    assert (lap.path.stem, lap.car, lap.track, corner) == (LAP2, "FBM", "BL1", None)
    assert connected._center.currentWidget().open_corner(2)
    assert bridge.on_screen() == (lap, 2)
    connected._center.setCurrentWidget(connected._center.stint)
    assert bridge.on_screen() == (lap, None)


def test_the_place_pointed_at_counts_when_the_pointer_stops(connected, monkeypatch):
    _open(connected, LAP1)
    written = []
    write = link.write
    monkeypatch.setattr(link, "write", lambda *what: written.append(what) or write(*what))
    for metres in range(100, 130):
        connected._signals.cursor_moved.emit(float(metres))
        connected._assistant._look()
        assert connected._assistant._pointed is None, "it is still moving"
    pump(_told(cursor_m=129.0))
    moving = [what for what in written if what[1].get("studio", {}).get("cursor_m") != 129.0]
    assert len(moving) <= 1, "one file for each step of the pointer"
    connected._signals.set_x_axis_kind("time")
    connected._signals.cursor_moved.emit(12.5)
    pump(_told(cursor_m=None))


def test_other_laps_forget_the_place_pointed_at(connected):
    _open(connected, LAP1)
    connected._signals.cursor_moved.emit(500.0)
    pump(_told(cursor_m=500.0))
    _open(connected, LAP2)
    pump(_told(cursor_m=None))


def test_a_studio_that_is_open_says_so_every_few_seconds(connected, monkeypatch):
    monkeypatch.setattr(link, "HEARTBEAT_S", 0.1)
    before = _said()["studio"]["at"]
    pump(lambda: _said()["studio"]["at"] >= before + 0.2)


def test_with_studio_closed_the_laps_can_still_be_read(connected):
    _open(connected, LAP1)
    assert connected.close()
    context = ask("studio_context")
    assert context["studio_open"] is False and context["laps_in_workspace"] == 2
    assert ask("lap_report", lap=LAP1)["lap"] == LAP1


# ----- What it is asked to open ---------------------------------------


def test_laps_a_page_and_a_corner_are_opened_together(connected):
    said = asked("show_in_studio", laps=[LAP2, LAP1], page="brakes", corner=3)["studio"]
    assert said == f"laps open: {LAP2}.csv, {LAP1}.csv; page: brakes; corner 3"
    page = connected._center.currentWidget()
    assert page is connected._center.pages["brakes"] and page.corner_number() == 3
    assert [path.stem for path in connected._center.lap_set.paths] == [LAP2, LAP1]
    assert asked("studio_context")["corner"] == 3, "the next question already knows"


def test_what_is_open_is_told_before_the_answer(connected, monkeypatch):
    """The assistant can ask again as soon as it has the answer."""
    known, write = [], link.write

    def watched(name: str, what: dict) -> object:
        if name == link.SHOWN:
            known.append((_said()["studio"]["page"], _said()["studio"]["corner"]))
        return write(name, what)

    monkeypatch.setattr(link, "write", watched)
    asked("show_in_studio", laps=[LAP1], page="brakes", corner=3)
    assert known == [("brakes", 3)]


def test_a_corner_alone_goes_to_a_page_that_has_them(connected):
    _open(connected, LAP1)
    connected._center.setCurrentWidget(connected._center.observer)
    connected._signals.set_x_axis_kind("time")  # where a corner has no place
    assert asked("show_in_studio", corner=2)["studio"] == "page: summary; corner 2"
    assert connected._center.pages["summary"].corner_number() == 2
    said = asked("show_in_studio", corner=99)["studio"]
    assert said == "page: summary; corner 99 is not in the lap that is open"
    said = asked("show_in_studio", page="stint", corner=2)["studio"]
    assert said == "page: stint; corner 2 cannot be shown on that page"


def test_a_lap_just_recorded_is_found_behind_the_filter(connected, workspace):
    folder = next(workspace.rglob("*.csv")).parent
    connected._captures._search.setText("lap01")
    shutil.copy2(SAMPLES / f"{LAP2}.csv", folder / f"{LAP3}.csv")
    assert asked("show_in_studio", laps=[LAP3])["studio"] == f"laps open: {LAP3}.csv"
    assert [path.stem for path in connected._captures.selected_paths()] == [LAP3]


def test_a_lap_that_is_gone_leaves_what_was_open(connected, workspace):
    _open(connected, LAP1)
    gone = workspace / "gone.csv"
    said = {}

    def show() -> None:
        said["text"] = link.ask_to_show({"laps": [str(gone)], "page": None, "corner": None})

    with ThreadPoolExecutor(1) as outside:
        pump(outside.submit(show).done)
    assert said["text"] == "laps open: none; not in its list: gone.csv"
    assert [path.stem for path in connected._captures.selected_paths()] == [LAP1]


def test_laps_that_take_too_long_do_not_leave_it_without_an_answer(connected, monkeypatch):
    monkeypatch.setattr(assistant, "_LOADING_S", 0.1)
    monkeypatch.setattr(connected._loader, "request", lambda _path: None)
    said = asked("show_in_studio", laps=[LAP1], corner=2)["studio"]
    assert said.endswith("corner 2 is not in the lap that is open")


def test_what_was_asked_while_studio_was_closed_is_not_opened(window, workspace):
    settings().setValue("assistant/allowed", True)
    window._assistant._allowed = True
    link.write(link.SHOW, {"id": "old", "page": "tyres"})
    window._assistant.start()
    pump(lambda: not (link.folder() / link.SHOW).exists())
    go_on()
    assert window._center.page_name() == "summary"


def test_the_assistant_is_told_that_the_window_is_minimized(connected):
    connected.showMinimized()
    assert asked("show_in_studio", page="tyres")["studio"] == (
        "page: tyres; its window is minimized"
    )


# ----- The session of LFS -----------------------------------------------


def test_the_session_is_written_down_while_a_capture_runs(connected, monkeypatch):
    running = [True]
    monkeypatch.setattr(CaptureRunner, "running", property(lambda _runner: running[0]))
    source = shared_live_source(connected._capture.runner)
    bridge = connected._assistant
    pump(lambda: bridge._book is not None)
    assert source.has_viewers
    source.feed(real_snapshot(insim_connected=True, ts=1.0))
    pump(lambda: (link.folder() / link.NOW).exists())
    pump(_told(recording=True))
    table = rows(asked("live_session")["standings"])
    assert len(table) == 11
    assert asked("studio_context")["live_data"] is True

    running[0] = False
    pump(lambda: bridge._book is None)
    assert not source.has_viewers
    assert (link.folder() / link.NOW).exists(), "it can be gone over afterwards"


def test_the_window_starts_it_and_finishes_the_book_when_it_closes(window, monkeypatch):
    monkeypatch.setattr(window._lfs_link, "start", lambda: None)
    monkeypatch.setattr(CaptureRunner, "running", property(lambda _runner: True))
    monkeypatch.setattr(CaptureRunner, "stop", lambda _runner: "")
    window._assistant.connect_to("claude")
    pump(lambda: window._assistant.allowed)
    go_on()
    assert not (link.folder() / link.STATE).exists(), "no window is on screen yet"
    window.start_lfs_link()
    pump(lambda: window._assistant._book is not None)
    source = shared_live_source(window._capture.runner)
    source.feed(real_snapshot(insim_connected=True, ts=1.0))
    assert window.close()
    assert link.read(link.NOW)["picture"]["rows"]
    assert "studio" not in _said() and _said()["allowed"] is True
