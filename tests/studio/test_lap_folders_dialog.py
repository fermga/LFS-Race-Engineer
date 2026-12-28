"""Seeing the folders of the workspace, making them and moving laps between them."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import Qt
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QFileDialog, QInputDialog, QMenu, QMessageBox

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.main_window import MainWindow
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets import CapturesDock, captures_dock, lap_folders_dialog
from lfs_telemetry.studio.widgets.lap_folders_dialog import EXAMPLE, LapFoldersDialog, TidyDialog
from lfs_telemetry.studio.workspace_state import WorkspaceState
from lfs_telemetry.telemetry import catalog
from lfs_telemetry.telemetry.csv_meta import format_meta_line
from lfs_telemetry.telemetry.lap_folders import plan_tidy
from tests.lap_builders import drive, flying_lap, write_capture
from tests.studio._workbook_fixtures import dispose

STINT = Path("BL1") / "XFG" / "2026-12-26 10-15-30"


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


def _lap(folder: Path, index: int, *, stamp="20261226-101530", car="XFG", track="BL1") -> Path:
    meta = {"kind": "lap", "car": car, "track": track, "lap_index": index, "complete": True}
    return write_capture(
        folder / f"stint_{stamp}_{car}_{track}_lap{index:02d}.csv",
        drive(start_m=0.0, end_m=20.0),
        meta_line=format_meta_line(meta),
    )


@pytest.fixture
def workspace(tmp_path) -> Path:
    """A stint of three laps where it belongs, and one of an earlier version."""
    root = tmp_path / "laps"
    for index in (1, 2, 3):
        _lap(root / STINT, index)
    for index in (1, 2):
        _lap(root / "stint_20261219-235120", index, stamp="20261219-235120", car="FBM")
    return root


@pytest.fixture
def dock(qapp, workspace):
    widget = CapturesDock(WorkspaceState(workspace), SignalBus())
    yield widget
    widget.shutdown()
    dispose(widget)


@pytest.fixture
def dialog(dock):
    widget = LapFoldersDialog(dock, dock._signals)
    yield widget
    dispose(widget)


def _tree(dialog: LapFoldersDialog) -> dict[str, int]:
    """Every folder on show, from the workspace on, and its number of captures."""
    root = dialog._captures.workspace_root()
    return {
        folder.relative_to(root).as_posix(): int(item.text(1))
        for folder, item in dialog._items.items()
    }


def _choose(dialog: LapFoldersDialog, folder: Path) -> None:
    dialog._tree.setCurrentItem(dialog._items[folder])
    assert dialog.folder() == folder


def _answer(monkeypatch, *names: str | None) -> list[str]:
    """The names the user writes, one per question. ``None`` is Cancel."""
    proposed: list[str] = []
    answers = iter(names)

    def ask(_parent, _title, _label, *, text):
        proposed.append(text)
        name = next(answers)
        return (name or "", name is not None)

    monkeypatch.setattr(QInputDialog, "getText", ask)
    return proposed


# ---------------------------------------------------------------------------
# Seeing the folders
# ---------------------------------------------------------------------------


def test_the_tree_shows_every_folder_and_how_many_captures_it_holds(dialog, workspace):
    assert _tree(dialog) == {
        ".": 5,
        "BL1": 3,
        "BL1/XFG": 3,
        STINT.as_posix(): 3,
        "stint_20261219-235120": 2,
    }
    assert dialog._place.text() == str(workspace) and dialog._place.isReadOnly()
    assert dialog._items[workspace].text(0) == "laps"
    # The circuits and their cars are in sight; the stints are one click away.
    assert dialog._items[workspace / "BL1"].isExpanded()
    assert not dialog._items[workspace / "BL1" / "XFG"].isExpanded()
    assert str(Path("BL1") / "XFG" / "2026-12-26 10-15-30") == EXAMPLE


def test_a_lap_that_ends_appears_without_losing_the_folder_chosen(dialog, dock, workspace):
    _choose(dialog, workspace / "BL1")
    dialog._items[workspace / "BL1" / "XFG"].setExpanded(True)
    dialog._items[workspace].setExpanded(True)
    _lap(workspace / "AS1" / "XRG" / "2026-12-26 11-00-00", 1, stamp="20261226-110000", car="XRG")
    dock.refresh()
    assert _tree(dialog)["AS1/XRG"] == 1 and _tree(dialog)["."] == 6
    assert dialog.folder() == workspace / "BL1"
    assert dialog._items[workspace / "BL1" / "XFG"].isExpanded()


def test_it_opens_on_the_folder_of_the_selected_lap(dock, workspace):
    dock.select_paths([_lap(workspace / STINT, 2)])
    dialog = LapFoldersDialog(dock, dock._signals)
    try:
        assert dialog.folder() == workspace / STINT
        assert dialog._items[workspace / "BL1" / "XFG"].isExpanded(), "in sight"
        assert not dialog._move.isEnabled(), "the lap is there already"
    finally:
        dispose(dialog)


def test_only_what_makes_sense_can_be_pressed(dialog, dock, workspace):
    _choose(dialog, workspace)
    assert not dialog._rename.isEnabled(), "the workspace is not renamed from here"
    assert not dialog._move.isEnabled() and dialog._move.toolTip()
    assert dialog._move.text() == tr("Move the selected laps here")
    empty = workspace / "BL1" / "Wet"
    empty.mkdir()
    dock.refresh()
    _choose(dialog, empty)
    assert dialog._rename.isEnabled()
    assert not dialog._show.isEnabled(), "it has no laps to show"


def test_the_folder_opens_in_the_explorer(dialog, workspace, monkeypatch):
    opened = []
    monkeypatch.setattr(QDesktopServices, "openUrl", lambda url: opened.append(url.toLocalFile()))
    _choose(dialog, workspace / "BL1")
    dialog._open.click()
    assert [Path(name) for name in opened] == [workspace / "BL1"]


# ---------------------------------------------------------------------------
# Making and renaming them
# ---------------------------------------------------------------------------


def test_a_new_folder_goes_inside_the_one_chosen(dialog, workspace, monkeypatch):
    _choose(dialog, workspace / "BL1" / "XFG")
    _answer(monkeypatch, "Wet race")
    dialog._new.click()
    made = workspace / "BL1" / "XFG" / "Wet race"
    assert made.is_dir() and dialog.folder() == made
    assert dialog._items[made.parent].isExpanded(), "the new folder is in sight"


def test_a_name_windows_refuses_is_asked_for_again(dialog, workspace, monkeypatch):
    said = []
    monkeypatch.setattr(QMessageBox, "information", lambda *a: said.append(a[2]))
    _choose(dialog, workspace)
    proposed = _answer(monkeypatch, "wet?", "Wet")
    dialog._new.click()
    assert len(said) == 1 and "?" in said[0]
    assert proposed == ["", "wet?"], "the second question keeps what was written"
    assert (workspace / "Wet").is_dir()

    before = _tree(dialog)
    _answer(monkeypatch, None)
    dialog._new.click()
    assert _tree(dialog) == before


def test_a_folder_that_exists_is_not_made_again(dialog, workspace, monkeypatch):
    _choose(dialog, workspace)
    _answer(monkeypatch, "BL1")
    dialog._new.click()
    assert dialog._said.text() == tr("That name is already taken there.")


def test_a_renamed_folder_keeps_its_laps_selected(dialog, dock, workspace, monkeypatch):
    lap = _lap(workspace / STINT, 2)
    dock.select_paths([lap])
    assert dock.set_reference(lap)
    _choose(dialog, workspace / STINT)
    assert _answer(monkeypatch, "Softs, 20 litres") == []
    dialog._rename.click()

    renamed = workspace / "BL1" / "XFG" / "Softs, 20 litres"
    assert not (workspace / STINT).exists() and dialog.folder() == renamed
    assert dock.selected_paths() == [renamed / lap.name]
    assert dock.reference_for(renamed / lap.name) == renamed / lap.name
    # It is still in the folder of its car on its circuit: nothing to organise there.
    assert not [m for m in plan_tidy(workspace, dock.captures()).moves if m.source == renamed]


def test_a_folder_does_not_take_the_name_of_another(dialog, workspace, monkeypatch):
    _choose(dialog, workspace / "stint_20261219-235120")
    _answer(monkeypatch, "BL1")
    dialog._rename.click()
    assert dialog._said.text() == tr("That name is already taken there.")
    assert len(list((workspace / "stint_20261219-235120").iterdir())) == 2


# ---------------------------------------------------------------------------
# Moving laps
# ---------------------------------------------------------------------------


def test_moved_laps_are_still_the_selected_ones_and_can_go_back(dock, workspace):
    first, second, third = (
        workspace / STINT / p.name for p in sorted((workspace / STINT).iterdir())
    )
    heard: list[list[Path]] = []
    compared: list[list[Path]] = []
    assert dock.set_reference(first)
    dock.select_paths([third, first])
    dock._signals.laps_selected.connect(lambda paths: heard.append(list(paths)))
    dock._signals.laps_compared.connect(lambda paths: compared.append(list(paths)))
    dialog = LapFoldersDialog(dock, dock._signals)
    try:
        best = workspace / "Best laps"
        best.mkdir()
        dock.refresh()
        _choose(dialog, best)
        assert dialog._move.text() == tr("Move the {n} selected laps here").format(n=2)
        dialog._move.click()

        now = [best / third.name, best / first.name]
        assert dock.selected_paths() == now and second.is_file()
        assert not first.exists() and not third.exists()
        assert dock.reference_for(now[0]) == now[1], "the reference moved with its file"
        assert dock._model.is_reference(now[1]), "with its mark in the list"
        assert list(dock._load_references().values()) == [now[1]], "and for the next start"
        # Nobody is asked to load a path that is gone.
        assert heard == [now] and all(path.is_file() for laps in compared for path in laps)
        assert dialog._said.text() == tr("Files moved: {n}.").format(n=2)
        assert _tree(dialog)["Best laps"] == 2

        assert not dialog._undo_button.isHidden()
        dialog._undo_button.click()
        assert dock.selected_paths() == [third, first] and not list(best.iterdir())
        assert dialog._undo_button.isHidden(), "once is enough"
    finally:
        dispose(dialog)


def test_a_lap_with_the_same_name_is_not_replaced(dock, workspace):
    lap = _lap(workspace / STINT, 1)
    other = _lap(workspace / "Best", 1)
    other.write_text(other.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    kept = other.read_bytes()
    dock.refresh()
    dock.select_paths([lap])
    dialog = LapFoldersDialog(dock, dock._signals)
    try:
        _choose(dialog, workspace / "Best")
        dialog._move.click()
        assert lap.is_file() and other.read_bytes() == kept
        why = tr("That name is already taken there.")
        assert tr("Files not moved: {n}. {why}").format(n=1, why=why) in dialog._said.text()
        assert dialog._undo_button.isHidden(), "there is nothing to undo"
        assert dock.selected_paths() == [lap]
    finally:
        dispose(dialog)


def test_a_moved_capture_is_not_read_again(qapp, tmp_path, monkeypatch):
    """What the catalog had to work out of an old file goes with it."""
    old = write_capture(tmp_path / "old_lap01.csv", flying_lap())
    dock = CapturesDock(WorkspaceState(tmp_path), SignalBus())
    try:
        assert dock.wait_until_indexed()
        monkeypatch.setattr(catalog, "_read_scan_columns", lambda _p: pytest.fail("read again"))
        target = tmp_path / "Kept" / old.name
        target.parent.mkdir()
        old.rename(target)
        dock.relocate({old: target})
        assert not dock.is_indexing()
        assert [(c.path, c.pending) for c in dock.captures()] == [(target, False)]
    finally:
        dock.shutdown()
        dispose(dock)


# ---------------------------------------------------------------------------
# Organising earlier captures
# ---------------------------------------------------------------------------


@pytest.fixture
def earlier(workspace) -> Path:
    """Besides the stint of an earlier version, a folder of the user and an empty one."""
    _lap(workspace / "Winter league", 1, stamp="20261217-210000", car="XRT", track="FE1")
    left = workspace / "stint_20261224-094916"
    left.mkdir()
    (left / ".stop").touch()
    (left / "live.json").write_text("{}", encoding="utf-8")
    return workspace


def test_organising_shows_first_what_would_move_and_where(earlier, dock):
    plan = plan_tidy(earlier, dock.captures())
    dialog = TidyDialog(earlier, plan)
    try:
        table = dialog._table
        rows = {
            table.topLevelItem(row).text(0): (
                table.topLevelItem(row).text(1),
                Path(table.topLevelItem(row).text(2)).as_posix(),
                table.topLevelItem(row).checkState(0) == Qt.CheckState.Checked,
            )
            for row in range(table.topLevelItemCount())
        }
        assert rows == {
            "stint_20261219-235120": ("2", "BL1/FBM/2026-12-19 23-51-20", True),
            # A name of the user's own may be there for a reason.
            "Winter league": ("1", "FE1/XRT/2026-12-17 21-00-00", False),
        }
        assert [move.source.name for move in dialog.chosen()] == ["stint_20261219-235120"]
        assert (earlier / "stint_20261219-235120").is_dir(), "looking moves nothing"
    finally:
        dispose(dialog)


@pytest.mark.parametrize("accepted", [True, False])
def test_captures_move_only_when_the_user_accepts(earlier, dock, monkeypatch, accepted):
    dialog = LapFoldersDialog(dock, dock._signals)
    try:
        assert not dialog._tidy.isHidden() and dialog._tidy.isEnabled()
        assert (
            tr("Captures outside the folder of their circuit and car: {n}.").format(n=3)
            in dialog._outside.text()
        )
        before = {path for path in earlier.rglob("*") if path.is_file()}
        monkeypatch.setattr(TidyDialog, "exec", lambda _self: int(accepted))
        dialog._tidy.click()

        if not accepted:
            assert {path for path in earlier.rglob("*") if path.is_file()} == before
            return
        stint = earlier / "BL1" / "FBM" / "2026-12-19 23-51-20"
        assert len(list(stint.iterdir())) == 2
        assert not (earlier / "stint_20261219-235120").exists()
        assert not (earlier / "stint_20261224-094916").exists(), "it held no laps"
        assert (earlier / "Winter league").is_dir()
        dialog._undo_button.click()
        assert len(list((earlier / "stint_20261219-235120").iterdir())) == 2
        assert not stint.parent.exists()
    finally:
        dispose(dialog)


def test_nothing_to_organise_says_nothing(qapp, tmp_path):
    _lap(tmp_path / STINT, 1)
    dock = CapturesDock(WorkspaceState(tmp_path), SignalBus())
    dialog = LapFoldersDialog(dock, dock._signals)
    try:
        assert dialog._tidy.isHidden() and dialog._outside.isHidden()
    finally:
        dispose(dialog)
        dock.shutdown()
        dispose(dock)


def test_organising_waits_until_every_capture_is_read(qapp, tmp_path):
    write_capture(tmp_path / "old_lap01.csv", flying_lap(track="BL1"))
    _lap(tmp_path / "stint_20261219-235120", 1, stamp="20261219-235120")
    dock = CapturesDock(WorkspaceState(tmp_path), SignalBus())
    dialog = LapFoldersDialog(dock, dock._signals)
    try:
        assert dock.is_indexing() and not dialog._tidy.isEnabled()
        assert dock.wait_until_indexed()
        assert dialog._tidy.isEnabled()
        assert "2" in dialog._outside.text(), "the one that was being read counts now"
    finally:
        dispose(dialog)
        dock.shutdown()
        dispose(dock)


# ---------------------------------------------------------------------------
# From the window and from the lap list
# ---------------------------------------------------------------------------


@pytest.fixture
def window(qapp, workspace):
    win = MainWindow(workspace)
    win.show()
    qapp.processEvents()
    yield win
    dispose(win)


def test_the_window_always_says_where_laps_are_saved(window, workspace, tmp_path, monkeypatch):
    button = window._folders_button
    assert button.isVisible() and str(workspace) in button.toolTip()
    assert button.text().startswith(tr("Workspace: {path}").format(path=""))
    window._signals.status_message.emit("something else", 0)
    assert button.isVisible(), "a passing message does not cover it"

    other = tmp_path / "R&D"
    other.mkdir()
    monkeypatch.setattr(QFileDialog, "getExistingDirectory", lambda *_: str(other))
    asked = []

    def look(dialog) -> int:
        asked.append(dialog)
        dialog.change_requested.emit()
        assert dialog._place.text() == str(other), "the open dialog follows the change"
        return 0

    monkeypatch.setattr(lap_folders_dialog.LapFoldersDialog, "exec", look)
    button.click()
    assert len(asked) == 1 and window._workspace.workspace == other
    assert button.text().endswith("R&&D"), "an ampersand is not a shortcut"
    assert str(other) in button.toolTip()


def test_a_folder_can_be_the_only_one_listed(window, workspace, monkeypatch):
    dock = window._captures

    def show_stint(dialog) -> int:
        _choose(dialog, workspace / "BL1" / "XFG")
        dialog._show.click()
        return dialog.result()

    monkeypatch.setattr(lap_folders_dialog.LapFoldersDialog, "exec", show_stint)
    window.menuBar()
    dock.folders_requested.emit()
    assert dock._search.text() == str(Path("BL1") / "XFG")
    assert dock._proxy.rowCount() == 3 and window._lap_drawer.isVisible()
    dock.show_folder(workspace)
    assert dock._search.text() == "" and dock._proxy.rowCount() == 5


def test_the_list_says_the_folder_of_each_capture(dock, workspace, tmp_path):
    model = dock._model
    column = model.columnCount() - 1
    assert model.headerData(column, Qt.Orientation.Horizontal) == tr("Folder")

    def folders() -> set[str]:
        return {model.data(model.index(row, column)) for row in range(model.rowCount())}

    assert folders() == {str(STINT), "stint_20261219-235120"}
    heard = []
    model.dataChanged.connect(lambda first, last, *_: heard.append((first.column(), last.row())))
    dock._workspace.workspace = tmp_path  # the folder above: the same files, further in
    dock.refresh()
    assert folders() == {str("laps" / STINT), str(Path("laps", "stint_20261219-235120"))}
    assert (column, 4) in heard
    dock._workspace.workspace = workspace / STINT
    dock.refresh()
    assert folders() == {""}, "a lap in the workspace itself needs no folder"


def test_the_menu_of_a_lap_takes_to_its_folder(dock, workspace, monkeypatch):
    offered: dict[str, bool] = {}
    pressed = ""

    class Menu(QMenu):
        """The user presses one entry of the menu as soon as it opens."""

        def exec(self, *_args) -> None:
            offered.update({a.text(): a.isEnabled() for a in self.actions() if a.text()})
            for action in self.actions():
                if action.text() == pressed:
                    action.trigger()

    monkeypatch.setattr(captures_dock, "QMenu", Menu)
    opened, wanted = [], []
    monkeypatch.setattr(QDesktopServices, "openUrl", lambda url: opened.append(url.toLocalFile()))
    dock.folders_requested.connect(lambda: wanted.append(1))
    dock.show()
    dock.select_paths([workspace / STINT / p.name for p in (workspace / STINT).iterdir()][:1])
    here = dock._view.visualRect(dock._view.currentIndex()).center()

    pressed = tr("Open its folder")
    dock._on_context_menu(here)
    assert [Path(name) for name in opened] == [workspace / STINT]
    pressed = tr("Move to folder…")
    dock._on_context_menu(here)
    assert wanted == [1]
    pressed = tr("Show only its folder")
    dock._on_context_menu(here)
    assert dock._search.text() == str(STINT) and dock._proxy.rowCount() == 3
    assert all(offered.values())


def test_the_button_of_the_list_opens_the_folders(dock):
    wanted = []
    dock.folders_requested.connect(lambda: wanted.append(1))
    dock._folders.click()
    assert wanted == [1]


def test_laps_moved_out_of_the_folder_on_show_are_still_the_selected_ones(dock, workspace):
    """«Show only its folder» leaves the path of the folder in the filter.

    The laps moved to another folder were then hidden rows, which a
    selection skips: it was dropped whole and the charts were unloaded.
    """
    first, _second, third = (
        workspace / STINT / p.name for p in sorted((workspace / STINT).iterdir())
    )
    dock.show_folder(workspace / STINT)
    dock.select_paths([third, first])
    heard: list[list[Path]] = []
    dock._signals.laps_selected.connect(lambda paths: heard.append(list(paths)))
    dialog = LapFoldersDialog(dock, dock._signals)
    try:
        best = workspace / "Best laps"
        best.mkdir()
        dock.refresh()
        _choose(dialog, best)
        dialog._move.click()

        now = [best / third.name, best / first.name]
        assert dock.selected_paths() == now
        assert heard[-1] == now and [] not in heard
        assert dock._search.text() == dock._model.folder_text(best), "the list shows where they are"
        dialog._undo_button.click()
        assert dock.selected_paths() == [third, first]
    finally:
        dispose(dialog)


def test_a_filter_that_still_shows_the_moved_laps_is_left_as_it_was(dock, workspace):
    first, _second, _third = (
        workspace / STINT / p.name for p in sorted((workspace / STINT).iterdir())
    )
    dock._search.setText("XFG")
    dock.select_paths([first])
    dialog = LapFoldersDialog(dock, dock._signals)
    try:
        best = workspace / "Best laps"
        best.mkdir()
        dock.refresh()
        _choose(dialog, best)
        dialog._move.click()
        assert dock.selected_paths() == [best / first.name]
        assert dock._search.text() == "XFG"
    finally:
        dispose(dialog)
