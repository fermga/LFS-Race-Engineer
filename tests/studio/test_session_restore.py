"""Studio comes back as it was left, and its panels can be reached (MEJ-12).

After a restart the same folder, laps and workbook are open; the channel
selection, which lives in the workbook's cards, comes back with it. The
View menu lists every dock and the dock title bars show their buttons.
"""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage
from PySide6.QtWidgets import (
    QAbstractButton,
    QDockWidget,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
)

from lfs_telemetry import lfs_paths, user_dirs
from lfs_telemetry.studio import theme
from lfs_telemetry.studio.__main__ import resolve_workspace
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.main_window import KEY_SELECTED_LAPS, MainWindow
from lfs_telemetry.studio.models import ChannelTreeModel
from lfs_telemetry.studio.widgets.captures_dock import CapturesDock
from tests.studio._tab_fixtures import write_lap_csv
from tests.studio._workbook_fixtures import dispose, forbid_modal_dialogs


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture(autouse=True)
def _no_unanswered_dialogs(monkeypatch):
    """An unexpected modal dialog fails the test instead of hanging the run."""
    opened = forbid_modal_dialogs(monkeypatch)
    yield
    assert opened == []


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    """A folder with three short laps: ``stint_lap01.csv`` to ``stint_lap03.csv``."""
    folder = tmp_path / "captures"
    folder.mkdir()
    for number in (1, 2, 3):
        write_lap_csv(
            folder / f"stint_lap{number:02d}.csv",
            sector_times_s=(2.0, 2.0 + 0.1 * number, 2.0),
            sector_lengths_m=(100.0, 100.0, 100.0),
        )
    return folder


def _laps(folder: Path) -> list[Path]:
    return sorted(folder.glob("stint_lap*.csv"))


def _close(win: MainWindow) -> None:
    """End a session: close the window (which saves its state) and delete it.

    A restored selection starts loading its laps at once. The loader is
    left to finish first: the window is deleted here, which a real
    session never does while one of its worker threads is still running.
    """
    win._loader.shutdown(30_000)
    assert win.close() is True
    dispose(win)


def _restart(folder_hint: str | None = None) -> MainWindow:
    """Start Studio the way ``main`` does: in the folder used last time."""
    last = lfs_paths.settings().value(lfs_paths.KEY_LAST_WORKSPACE, "", type=str)
    folder, _capture = resolve_workspace(folder_hint, str(last) or None)
    return MainWindow(folder)


def _wait_for(qapp, condition, timeout_s: float = 30.0) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        qapp.processEvents()
        if condition():
            return True
        time.sleep(0.01)
    return False


# ---------------------------------------------------------------------------
# Folder, laps, workbook
# ---------------------------------------------------------------------------


def test_a_restart_opens_the_same_folder_laps_and_workbook(qapp, workspace):
    _lap1, lap2, lap3 = _laps(workspace)
    first = MainWindow(workspace)
    assert first._captures.selected_paths() == [], "a first start selects nothing"
    assert first._captures.select_paths([lap2, lap3]) == 2
    combo = first._charts._wb_combo
    # The view selector follows the language of the interface.
    blank = tr("Blank view")
    combo.setCurrentIndex(next(i for i in range(combo.count()) if blank == combo.itemText(i)))
    assert first._charts._workbook.name == blank
    _close(first)

    second = _restart()
    try:
        assert second._workspace.workspace == workspace
        assert second._captures.selected_paths() == [lap2, lap3]
        assert second._charts._workbook.name == blank
        # The laps are not only highlighted: the tabs get them.
        stint = second._center.stint
        assert _wait_for(qapp, lambda: len(stint._loaded) == 2), stint._summary.text()
        laps = stint._tiles.tile("laps")
        assert (laps.value_text(), laps.note_text()) == ("2", "XFG · XX1")
        assert second._charts._legend.lap_names() == [lap2.stem, lap3.stem]
    finally:
        _close(second)


def test_the_worksheet_on_screen_is_restored_too(qapp, workspace):
    first = MainWindow(workspace)
    first._charts._ws_tabs.setCurrentIndex(3)
    title = first._charts._ws_tabs.tabText(3)
    _close(first)

    second = _restart()
    try:
        assert second._charts._ws_tabs.currentIndex() == 3
        assert second._charts._ws_tabs.tabText(3) == title
    finally:
        _close(second)


def _tick(win: MainWindow, column: str) -> None:
    """Tick ``column`` in the channels dock, as a click on its box does."""
    model = win._channels._model
    for group_row in range(model.rowCount()):
        group = model.item(group_row, 0)
        for row in range(group.rowCount()):
            item = group.child(row, 0)
            if item.data(ChannelTreeModel.ColumnRole) == column:
                item.setCheckState(Qt.CheckState.Checked)
                return
    raise KeyError(column)


def test_the_channel_selection_comes_back_with_the_workbook(qapp, workspace, monkeypatch):
    first = MainWindow(workspace)
    card = first._charts._active_card
    before = list(card.component.channels)
    assert first._channels.selection() == before and "speed_ms" not in before
    # A channel can be ticked once a lap that has it is loaded.
    first._captures.select_paths(_laps(workspace)[:1])
    assert _wait_for(qapp, lambda: "speed_ms" in first._channels._model.available_columns())
    _tick(first, "speed_ms")
    assert card.component.channels == [*before, "speed_ms"]
    # The user saves the changed workbook as "My charts" on closing.
    monkeypatch.setattr(
        QMessageBox, "question", staticmethod(lambda *a, **k: QMessageBox.StandardButton.Save)
    )
    monkeypatch.setattr(QInputDialog, "getText", staticmethod(lambda *a, **k: ("My charts", True)))
    _close(first)

    second = _restart()
    try:
        assert second._charts._workbook.name == "My charts"
        assert second._charts._active_card.component.channels == [*before, "speed_ms"]
        assert second._channels.selection() == [*before, "speed_ms"], "the dock shows it again"
        assert second._charts._dirty is False
    finally:
        _close(second)


# ---------------------------------------------------------------------------
# The saved selection against what is on disk now
# ---------------------------------------------------------------------------


def test_a_lap_deleted_since_is_left_out(qapp, workspace):
    lap1, _lap2, lap3 = _laps(workspace)
    first = MainWindow(workspace)
    first._captures.select_paths([lap1, lap3])
    _close(first)
    lap3.unlink()

    second = _restart()
    try:
        assert second._captures.selected_paths() == [lap1]
        assert second._pending_selection == [], "nothing is waited for"
    finally:
        _close(second)


def test_a_selection_of_another_folder_is_not_applied(qapp, workspace, tmp_path):
    first = MainWindow(workspace)
    first._captures.select_paths(_laps(workspace)[:1])
    _close(first)
    other = tmp_path / "other"
    other.mkdir()
    write_lap_csv(other / "stint_lap01.csv", sector_times_s=(2.0, 2.0, 2.0))

    second = _restart(str(other))  # started on another folder, as with an argument
    try:
        assert second._captures.selected_paths() == []
    finally:
        _close(second)


def test_changing_folder_forgets_the_selection(qapp, workspace, tmp_path):
    win = MainWindow(workspace)
    try:
        win._captures.select_paths(_laps(workspace)[:2])
        saved = json.loads(lfs_paths.settings().value(KEY_SELECTED_LAPS, "", type=str))
        assert [Path(name) for name in saved] == _laps(workspace)[:2]

        other = tmp_path / "other"
        other.mkdir()
        win.set_workspace(other)

        assert json.loads(lfs_paths.settings().value(KEY_SELECTED_LAPS, "", type=str)) == []
    finally:
        _close(win)


def test_a_capture_opened_explicitly_wins_over_the_saved_selection(qapp, workspace):
    lap1, lap2, _lap3 = _laps(workspace)
    first = MainWindow(workspace)
    first._captures.select_paths([lap1])
    _close(first)

    second = _restart()
    try:
        assert second.open_capture(lap2) is True  # e.g. a double click on the file
        second._captures.refresh()
        second._signals.captures_refreshed.emit()
        assert second._selected_laps == [lap2]
    finally:
        _close(second)

    third = _restart()
    try:
        assert third._captures.selected_paths() == [lap2]
    finally:
        _close(third)


def test_laps_listed_late_are_selected_when_the_list_arrives(qapp, workspace, monkeypatch):
    lap1, lap2, lap3 = _laps(workspace)
    first = MainWindow(workspace)
    first._captures.select_paths([lap1, lap2])
    _close(first)

    # A captures panel that has no row for these laps yet when the window is
    # built: asked to select them, it finds none. However the panel fills
    # its list, this is all the window sees of it.
    listed: list[Path] = []
    select_listed = CapturesDock.select_paths
    monkeypatch.setattr(
        CapturesDock,
        "select_paths",
        lambda dock, paths: select_listed(dock, [path for path in paths if path in listed]),
    )
    second = MainWindow(workspace)
    try:
        assert second._captures.selected_paths() == []
        assert second._pending_selection == [lap1, lap2]

        listed.extend(_laps(workspace))
        second._captures.refresh()  # the list arrives, and the panel says so

        assert second._captures.selected_paths() == [lap1, lap2]
        assert second._pending_selection == []

        # From here on the selection is the user's: a refresh does not undo it.
        second._captures.select_paths([lap3])
        second._signals.captures_refreshed.emit()
        assert second._captures.selected_paths() == [lap3]
    finally:
        _close(second)


def _legacy_lap(workspace: Path) -> Path:
    """A valid capture without a schema line only appears after indexing."""
    path = workspace / "legacy_lap04.csv"
    text = _laps(workspace)[0].read_text(encoding="utf-8")
    path.write_text(text.split("\n", 1)[1], encoding="utf-8")
    return path


def test_restore_waits_for_unlisted_csv_and_keeps_reference_order(qapp, workspace):
    legacy, other = _legacy_lap(workspace), _laps(workspace)[0]
    saved = [str(legacy), str(other)]
    lfs_paths.settings().setValue(KEY_SELECTED_LAPS, json.dumps(saved))
    win = MainWindow(workspace)
    try:
        assert win._captures.selected_paths() == [other]
        assert win._captures.wait_until_indexed()
        assert win._captures.selected_paths() == [legacy, other]
        assert win._pending_selection == []
    finally:
        _close(win)
    assert json.loads(lfs_paths.settings().value(KEY_SELECTED_LAPS)) == saved


def test_explicit_legacy_csv_opens_on_the_first_scan(qapp, workspace):
    legacy = _legacy_lap(workspace)
    win = MainWindow(workspace)
    try:
        assert win.open_capture(legacy)
        assert win._captures.wait_until_indexed()
        assert win._captures.selected_paths() == [legacy]
        assert win._selected_laps == [legacy]
    finally:
        _close(win)


def test_clearing_during_indexing_beats_a_pending_restore(qapp, workspace):
    legacy, other = _legacy_lap(workspace), _laps(workspace)[0]
    lfs_paths.settings().setValue(KEY_SELECTED_LAPS, json.dumps([str(legacy), str(other)]))
    win = MainWindow(workspace)
    try:
        assert win._captures.selected_paths() == [other]
        win._captures._view.clearSelection()
        assert win._captures.wait_until_indexed()
        assert win._pending_selection == []
        assert win._captures.selected_paths() == []
    finally:
        _close(win)


def test_closing_immediately_after_a_click_saves_the_visible_selection(qapp, workspace):
    win = MainWindow(workspace)
    try:
        assert win._captures.select_paths(_laps(workspace)) == 3
        win._captures._view.clearSelection()
        assert win._captures.selected_paths() == []
    finally:
        _close(win)
    assert json.loads(lfs_paths.settings().value(KEY_SELECTED_LAPS)) == []


def test_switch_to_parent_folder_clears_previous_session_even_if_rows_remain(qapp, workspace):
    win = MainWindow(workspace)
    try:
        assert win._captures.select_paths(_laps(workspace)[:1]) == 1
        win.set_workspace(workspace.parent)
        assert win._captures.selected_paths() == win._selected_laps == []
        assert win._center.lap_set.laps() == []
    finally:
        _close(win)


def test_an_unreadable_saved_selection_is_ignored(qapp, workspace):
    lfs_paths.settings().setValue(KEY_SELECTED_LAPS, "{not json")

    win = MainWindow(workspace)
    try:
        assert win._captures.selected_paths() == []
    finally:
        _close(win)


# ---------------------------------------------------------------------------
# Reaching the panels
# ---------------------------------------------------------------------------


def test_the_view_menu_lists_every_dock(qapp, workspace):
    win = MainWindow(workspace)
    try:
        # Not ``action.menu()``: with PySide6 6.7 the wrapper it returns can
        # outlive the C++ menu it was made for.
        view = next(m for m in win.menuBar().findChildren(QMenu) if m.title() == tr("&View"))
        listed = {action.text(): action for action in view.actions()}
        docks = win.findChildren(QDockWidget)
        assert len(docks) == 5  # the four panels and the capture log
        for dock in docks:
            assert dock.windowTitle() in listed, dock.windowTitle()
        assert "RaceDashboardDock" not in {dock.objectName() for dock in docks}
        # A panel that was closed can be brought back from the menu.
        track_map = listed[tr("Track map")]
        win.show()
        track_map.trigger()
        assert win._track_dock.isHidden()
        track_map.trigger()
        assert not win._track_dock.isHidden()
    finally:
        _close(win)


def test_the_style_sheet_gives_the_dock_buttons_light_icons(qapp):
    sheet = qapp.styleSheet()
    assert "url(none)" not in sheet, "the icons are not blanked out any more"
    for name, rule in (("close", "titlebar-close-icon"), ("float", "titlebar-normal-icon")):
        match = re.search(rf'{rule}: url\("([^"]+)"\);', sheet)
        assert match, f"no {rule} in the style sheet"
        path = Path(match.group(1))
        assert path.name == f"dock-{name}.png" and path.is_file()
        image = QImage(str(path))
        assert not image.isNull() and image.width() == image.height() == 32
        assert image.pixelColor(0, 0).alpha() == 0, "transparent around the glyph"
        strokes = [
            image.pixelColor(x, y)
            for x in range(32)
            for y in range(32)
            if image.pixelColor(x, y).alpha() == 255
        ]
        assert any(colour.lightness() > 180 for colour in strokes), "a light glyph"


def test_the_icons_live_in_the_user_cache_and_are_written_once():
    files = theme.dock_icon_files()

    assert sorted(files) == ["close", "down", "float", "up"]
    for path in files.values():
        assert path.parent == user_dirs.cache_dir() / "theme"
    stamps = {name: path.stat().st_mtime_ns for name, path in files.items()}
    again = theme.dock_icon_files()
    assert again == files
    assert {name: path.stat().st_mtime_ns for name, path in again.items()} == stamps
    # The lap cache does not count them as laps, and clearing it leaves them.
    from lfs_telemetry.telemetry import lap_cache

    assert lap_cache.total_bytes() == 0
    lap_cache.clear()
    assert all(path.is_file() for path in files.values())


def test_without_a_writable_cache_the_style_keeps_its_own_icons(monkeypatch):
    def refuse(*_args, **_kwargs):
        raise PermissionError("read-only profile")

    monkeypatch.setattr(Path, "write_bytes", refuse)

    assert theme.dock_icon_files() == {}
    assert theme.dark_list_arrow() == ""
    sheet = theme.style_sheet()
    assert "titlebar-close-icon" not in sheet and "titlebar-normal-icon" not in sheet
    assert "QDockWidget::title" in sheet, "the rest of the theme is there"


def test_the_buttons_are_painted_light_on_the_dark_title_bar(qapp):
    window = QMainWindow()
    dock = QDockWidget("Captures", window)
    dock.setWidget(QLabel("content"))
    window.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, dock)
    window.setCentralWidget(QLabel("centre"))
    window.resize(600, 200)
    window.show()
    try:
        for _ in range(5):
            qapp.processEvents()
        picture = dock.grab().toImage()
        buttons = [b for b in dock.findChildren(QAbstractButton) if b.isVisible()]
        assert len(buttons) == 2, "float and close"
        for button in buttons:
            area = button.geometry()
            assert area.height() >= 8 and area.width() >= 8, "not squeezed to nothing"
            brightest = max(
                picture.pixelColor(x, y).lightness()
                for x in range(area.left(), area.right() + 1)
                for y in range(area.top(), area.bottom() + 1)
            )
            assert brightest > 150, f"{button.objectName()} cannot be seen"
    finally:
        dispose(window)


# ---------------------------------------------------------------------------
# The channel list goes with the Workbook tab
# ---------------------------------------------------------------------------


def test_the_channel_list_is_on_screen_only_on_the_workbook_tab(qapp, workspace):
    win = MainWindow(workspace)
    try:
        win.show()
        qapp.processEvents()
        tabs, dock = win._center, win._channels_dock
        assert tabs.currentWidget() is not tabs.charts, "a question page comes first"
        assert dock.isHidden(), "nothing on that page picks channels: it gets the width"
        assert not dock.toggleViewAction().isEnabled()

        tabs.setCurrentWidget(tabs.charts)
        qapp.processEvents()
        assert not dock.isHidden() and dock.toggleViewAction().isEnabled()

        tabs.setCurrentWidget(tabs.stint)
        qapp.processEvents()
        assert dock.isHidden()

        # Closed by the user on the Workbook tab, it stays closed there...
        tabs.setCurrentWidget(tabs.charts)
        qapp.processEvents()
        dock.toggleViewAction().trigger()
        qapp.processEvents()
        assert dock.isHidden()
        tabs.setCurrentWidget(tabs.stint)
        tabs.setCurrentWidget(tabs.charts)
        qapp.processEvents()
        assert dock.isHidden(), "the user closed it: coming back does not open it"
    finally:
        _close(win)

    # ...in the next session too, until it is asked for again.
    again = _restart()
    try:
        again.show()
        again._center.setCurrentWidget(again._center.charts)
        qapp.processEvents()
        assert again._channels_dock.isHidden()
        again._channels_dock.toggleViewAction().trigger()
        qapp.processEvents()
        assert not again._channels_dock.isHidden()
        again._action_reset_layout()
        qapp.processEvents()
        assert not again._channels_dock.isHidden(), "the default layout has the list"
    finally:
        _close(again)
