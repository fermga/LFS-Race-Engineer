"""The captures dock and its table model (OPT-10, ERR-24, ERR-54)."""

from __future__ import annotations

import gc
import sys
import threading
import time
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import QItemSelectionModel, QPoint, Qt
from PySide6.QtTest import QTest

from lfs_telemetry.studio import worker_gc
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.models import CapturesTableModel
from lfs_telemetry.studio.models.captures_model import kind_text
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets import CapturesDock
from lfs_telemetry.studio.widgets.captures_dock import SELECTION_SETTLE_MS
from lfs_telemetry.studio.workspace_state import WorkspaceState
from lfs_telemetry.telemetry import catalog
from lfs_telemetry.telemetry.catalog import CaptureInfo
from lfs_telemetry.telemetry.csv_meta import format_meta_line
from tests.lap_builders import (
    LENGTH,
    GarbageWitness,
    automatic_collector,
    drive,
    eager_collector,
    flying_lap,
    settle_worker_gc,
    write_capture,
)
from tests.studio._workbook_fixtures import dispose


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture
def reader_threads(monkeypatch) -> list[threading.Thread]:
    """Which thread read the samples of each capture the catalog had to read."""
    threads: list[threading.Thread] = []
    real = catalog._read_scan_columns

    def spy(path: Path):
        threads.append(threading.current_thread())
        return real(path)

    monkeypatch.setattr(catalog, "_read_scan_columns", spy)
    return threads


def _info(name: str, **kwargs) -> CaptureInfo:
    values = {
        "path": Path("ws") / name,
        "schema_version": "1.1",
        "car": "XFG",
        "track": "BL1",
        "samples": 1000,
        "lap_time_s": 100.0,
        "distance_m": 3296.5,
        "file_size_bytes": 2048,
        "mtime": 1.0,
    }
    values.update(kwargs)
    return CaptureInfo(**values)


def _column(model: CapturesTableModel, key: str) -> int:
    titles = [model.headerData(c, Qt.Orientation.Horizontal) for c in range(model.columnCount())]
    return titles.index(tr(key))


def _cell(model: CapturesTableModel, row: int, key: str) -> str:
    return model.data(model.index(row, _column(model, key)))


# ---------------------------------------------------------------------------
# The model
# ---------------------------------------------------------------------------


def test_the_table_says_what_each_file_is(qapp):
    model = CapturesTableModel()
    model.set_captures(
        [
            _info("s.csv", kind="session", lap_time_s=None, distance_m=7281.6, laps=2),
            _info("s_lap00.csv", lap_index=0, race_start=True, lap_time_s=114.95),
            _info("s_lap01.csv", lap_index=1, lap_time_s=106.582, lap_time_official=True),
            _info("s_lap02.csv", lap_index=2, complete=False, lap_time_s=None, distance_m=300.0),
            _info("raf_lap01.csv", kind="import", lap_index=1),
            _info("old_lap07.csv", lap_index=7, pending=True, samples=0, lap_time_s=None),
        ]
    )
    kinds = [_cell(model, row, "Type") for row in range(model.rowCount())]
    assert kinds == [
        tr("Session"),
        tr("{lap} (start)").format(lap=f"{tr('Lap')} 0"),
        f"{tr('Lap')} 1",
        tr("{lap} (partial)").format(lap=f"{tr('Lap')} 2"),
        f"{tr('Import')} 1",
        "…",
    ]
    assert kinds[0] == kind_text(model.capture_at(0))
    # A session has no lap time; a lap shows the official one and its true length.
    assert _cell(model, 0, "Lap (s)") == "" and _cell(model, 0, "Dist (m)") == "7281.6"
    assert _cell(model, 2, "Lap (s)") == "106.582" and _cell(model, 2, "Dist (m)") == "3296.5"
    assert _cell(model, 3, "Lap (s)") == ""
    assert _cell(model, 5, "Samples") == ""
    tips = [model.data(model.index(r, 0), Qt.ItemDataRole.ToolTipRole) for r in range(6)]
    assert tr("Session file: everything recorded in one run, not a lap.") in tips[0]
    assert tr("Lap time reported by LFS.") in tips[2]
    assert tr("Not a whole lap: left out of averages and trends.") in tips[3]
    assert tr("Reading this capture…") in tips[5]


def test_catalog_paths_are_current_when_row_signals_arrive(qapp):
    model = CapturesTableModel()
    rows = []

    def remember(*_):
        rows.append([model.row_of(cap.path) for cap in model.captures()])

    model.rowsInserted.connect(remember)
    model.rowsRemoved.connect(remember)
    a, b, c, d = (_info(f"{name}.csv") for name in "abcd")
    model.sync([a, b])
    model.upsert(c)
    model.sync([a, c, d])
    model.remove(a.path)

    assert rows == [[0, 1], [0, 1, 2], [0, 1], [0, 1, 2], [0, 1]]
    assert model.row_of(a.path) == model.row_of(b.path) == -1


def test_sync_changes_the_rows_in_place_without_resetting_the_model(qapp):
    model = CapturesTableModel()
    events: list[str] = []
    model.modelReset.connect(lambda: events.append("reset"))
    model.rowsInserted.connect(lambda _p, first, last: events.append(f"insert {first}-{last}"))
    model.rowsRemoved.connect(lambda _p, first, last: events.append(f"remove {first}-{last}"))
    model.dataChanged.connect(lambda top, _b, *_: events.append(f"change {top.row()}"))

    a, b, c, d = (_info(f"{name}.csv") for name in "abcd")
    model.sync([a, b, c, d])
    assert events == ["insert 0-3"]

    events.clear()
    b_read = _info("b.csv", lap_time_s=99.0)
    e = _info("e.csv")
    model.sync([a, b_read, d, e])  # c is gone, b changed, e is new, a and d are as they were
    assert events == ["remove 2-2", "change 1", "insert 3-3"]
    assert [cap.path.name for cap in model.captures()] == ["a.csv", "b.csv", "d.csv", "e.csv"]
    assert model.capture_at(1) is b_read
    assert model.row_of(Path("ws") / "d.csv") == 2 and model.row_of("ws/c.csv") == -1

    events.clear()
    model.sync([a, b_read, d, e])
    assert events == [], "an unchanged listing touches nothing"

    model.upsert(_info("d.csv", samples=5))
    model.upsert(_info("f.csv"))
    model.remove(Path("ws") / "a.csv")
    model.remove("ws/not_listed.csv")
    assert events == ["change 2", "insert 4-4", "remove 0-0"]
    assert [cap.path.name for cap in model.captures()] == ["b.csv", "d.csv", "e.csv", "f.csv"]
    assert "reset" not in events

    model.sync([])
    assert model.rowCount() == 0 and events[-1] == "remove 0-3"


# ---------------------------------------------------------------------------
# The dock
# ---------------------------------------------------------------------------


def test_old_captures_are_listed_at_once_and_read_in_the_background(
    qapp, tmp_path: Path, reader_threads
):
    for i in range(3):
        write_capture(tmp_path / f"stint_XFG_lap{i:02d}.csv", flying_lap())
    (tmp_path / "notes.csv").write_text("lap,note\n1,a\n", encoding="utf-8")

    dock = CapturesDock(WorkspaceState(tmp_path), SignalBus())
    try:
        model = dock._model
        # The three captures are there before anything was read.
        assert model.rowCount() == 3
        assert dock.select_paths([tmp_path / "stint_XFG_lap01.csv"]) == 1
        assert threading.main_thread() not in reader_threads

        assert dock.wait_until_indexed()
        rows = [model.capture_at(r) for r in range(model.rowCount())]
        assert len(rows) == 3 and not any(cap.pending for cap in rows)
        assert all(cap.distance_m == pytest.approx(LENGTH, abs=0.05) for cap in rows)
        assert sorted(cap.lap_index for cap in rows) == [0, 1, 2]
        # Read by the worker (notes.csv too), never by the GUI thread; the
        # selection made on a placeholder row is still there.
        assert len(reader_threads) == 4
        assert threading.main_thread() not in reader_threads
        assert dock.selected_paths() == [tmp_path / "stint_XFG_lap01.csv"]
        assert dock._summary_button.text() == tr("{n} captures").format(n=3)
    finally:
        dock.shutdown()
        dispose(dock)

    # Next time the index has them: nothing to read, nothing pending.
    reader_threads.clear()
    again = CapturesDock(WorkspaceState(tmp_path), SignalBus())
    try:
        assert not again.is_indexing()
        assert again._model.rowCount() == 3
        assert not any(cap.pending for cap in again._model.captures())
        assert reader_threads == []
    finally:
        again.shutdown()
        dispose(again)


def test_captures_with_a_meta_line_need_no_reading_at_all(qapp, tmp_path: Path, reader_threads):
    write_capture(
        tmp_path / "s.csv",
        drive(start_m=0.0, end_m=30.0),
        meta_line=format_meta_line({"kind": "session", "car": "XFG", "track": "BL1"}),
    )
    write_capture(
        tmp_path / "s_lap01.csv",
        drive(start_m=0.0, end_m=30.0),
        meta_line=format_meta_line(
            {"kind": "lap", "lap_index": 1, "lap_time_ms": 106_582, "track": "BL1", "car": "XFG"}
        ),
    )
    dock = CapturesDock(WorkspaceState(tmp_path), SignalBus())
    try:
        assert not dock.is_indexing()
        by_name = {cap.path.name: cap for cap in dock._model.captures()}
        assert by_name["s.csv"].is_session
        assert by_name["s_lap01.csv"].lap_time_s == pytest.approx(106.582)
        assert by_name["s_lap01.csv"].distance_m == pytest.approx(3296.53, abs=0.05)
        assert reader_threads == []
    finally:
        dock.shutdown()
        dispose(dock)


def test_a_file_that_turns_out_not_to_be_a_capture_loses_its_row(qapp, tmp_path: Path):
    # It carries our schema line, so it is listed at once, but it has no
    # ``time_ms`` column: reading it shows it is not a capture.
    (tmp_path / "broken.csv").write_text(
        "# lfs-telemetry telemetry schema=1.1\nfoo,bar\n1,2\n", encoding="utf-8"
    )
    write_capture(tmp_path / "ok_lap01.csv", drive(start_m=0.0, end_m=30.0))
    dock = CapturesDock(WorkspaceState(tmp_path), SignalBus())
    try:
        assert dock._model.rowCount() == 2
        assert dock.wait_until_indexed()
        assert [cap.path.name for cap in dock._model.captures()] == ["ok_lap01.csv"]
    finally:
        dock.shutdown()
        dispose(dock)


def test_reading_captures_never_collects_garbage_on_the_worker(qapp, tmp_path: Path):
    # See tests/studio/test_worker_gc.py: a collection that starts on a
    # worker thread destroys Qt objects there, which freezes the application.
    for i in range(6):
        write_capture(tmp_path / f"old_lap{i:02d}.csv", flying_lap())
    settle_worker_gc()
    with eager_collector():
        dock = CapturesDock(WorkspaceState(tmp_path), SignalBus())
        try:
            assert dock.is_indexing() and not gc.isenabled()
            freed_on = GarbageWitness.scatter()
            # A second listing while the first is being read: the worker of
            # the first is replaced, and still counted until it has stopped.
            dock.refresh()
            assert dock.wait_until_indexed()
            deadline = time.monotonic() + 10.0
            while worker_gc.paused() and time.monotonic() < deadline:
                QTest.qWait(5)
            assert gc.isenabled(), "the collector is back when no worker is left"
            assert not any(cap.pending for cap in dock._model.captures())
            assert freed_on and set(freed_on) == {threading.main_thread()}
        finally:
            dock.shutdown()
            dispose(dock)
        assert gc.isenabled()


def test_closing_the_dock_while_it_reads_ends_the_pause(qapp, tmp_path: Path):
    for i in range(12):
        write_capture(tmp_path / f"old_lap{i:02d}.csv", flying_lap())
    settle_worker_gc()
    with automatic_collector():
        dock = CapturesDock(WorkspaceState(tmp_path), SignalBus())
        assert dock.is_indexing() and not gc.isenabled()
        dock.shutdown()
        assert gc.isenabled()
        dispose(dock)

        # Deleted without shutdown(), as a window closed by a test is.
        catalog.clear_index()
        other = CapturesDock(WorkspaceState(tmp_path), SignalBus())
        assert other.is_indexing() and not gc.isenabled()
        dispose(other)
        assert gc.isenabled()


def test_closing_the_window_stops_the_background_reading(qapp, tmp_path: Path):
    from lfs_telemetry.studio.main_window import MainWindow

    for i in range(12):
        write_capture(tmp_path / f"old_lap{i:02d}.csv", flying_lap())
    settle_worker_gc()
    collector_was_on = gc.isenabled()
    win = MainWindow(tmp_path)
    try:
        dock = win._captures
        assert dock.is_indexing() and dock._gc_pause.held and not gc.isenabled()
        # Closed, not deleted, and with no event loop to deliver what the
        # worker still had to say: the window itself must stop the dock.
        assert win.close() is True
        assert not dock.is_indexing() and dock._index_pool.activeThreadCount() == 0
        assert not dock._gc_pause.held and not worker_gc.paused()
        assert gc.isenabled() == collector_was_on
    finally:
        dispose(win)


# ---------------------------------------------------------------------------
# Sorting, selection, F5 and the workspace (ERR-54), settled selection (OPT-11)
# ---------------------------------------------------------------------------


def _meta_capture(folder: Path, name: str, **meta) -> Path:
    """A capture that needs no background reading: its preamble says it all."""
    values = {"kind": "lap", "car": "XFG", "track": "BL1", "complete": True}
    values.update(meta)
    return write_capture(
        folder / name, drive(start_m=0.0, end_m=20.0), meta_line=format_meta_line(values)
    )


def _user_adds(dock: CapturesDock, path: Path) -> None:
    """Add the row of ``path`` to the selection, as a click or a drag over it does."""
    index = dock._proxy.mapFromSource(dock._model.index(dock._model.row_of(path), 0))
    assert index.isValid()
    dock._view.selectionModel().select(
        index, QItemSelectionModel.SelectionFlag.Select | QItemSelectionModel.SelectionFlag.Rows
    )


def _settle(dock: CapturesDock) -> None:
    """Let a change of selection settle (and be announced, if it is to be)."""
    assert dock._selection_timer.interval() == SELECTION_SETTLE_MS == 100
    deadline = time.monotonic() + 3.0
    while True:
        QTest.qWait(10)  # at least once: whatever is queued gets its turn
        if not dock._selection_timer.isActive() or time.monotonic() > deadline:
            break
    assert not dock._selection_timer.isActive()


def test_numeric_columns_sort_as_numbers(qapp, tmp_path: Path):
    for name, lap_ms, samples in (
        ("a_lap01.csv", 10_200, 12_345),
        ("b_lap02.csv", 9_800, 9_876),
        ("c_lap03.csv", 100_250, 100),
    ):
        _meta_capture(tmp_path, name, lap_time_ms=lap_ms, samples=samples)
    _meta_capture(tmp_path, "session.csv", kind="session", samples=50_000)
    dock = CapturesDock(WorkspaceState(tmp_path), SignalBus())
    try:
        model, proxy = dock._model, dock._proxy

        def column_after_sorting_by(key: str, show: str, order=Qt.SortOrder.AscendingOrder):
            proxy.sort(_column(model, key), order)
            shown = _column(model, show)
            return [proxy.data(proxy.index(row, shown)) for row in range(proxy.rowCount())]

        # 9.8 s before 10.2 s before 100.25 s (as text "10.200" < "100.250" < "9.800");
        # the session, which has no lap time, goes last.
        assert column_after_sorting_by("Lap (s)", "Lap (s)") == ["9.800", "10.200", "100.250", ""]
        assert column_after_sorting_by("Samples", "Samples") == [
            "100",
            "9,876",
            "12,345",
            "50,000",
        ]
        assert column_after_sorting_by("File", "File", Qt.SortOrder.DescendingOrder)[0] == (
            "session.csv"
        )
        # By type: the session first, then the laps by number.
        assert column_after_sorting_by("Type", "File") == [
            "session.csv",
            "a_lap01.csv",
            "b_lap02.csv",
            "c_lap03.csv",
        ]
        assert model.data(model.index(0, _column(model, "Lap (s)")), model.SortRole) == 10.2
    finally:
        dock.shutdown()
        dispose(dock)


def test_the_selection_survives_a_refresh_that_brings_a_new_lap(qapp, tmp_path: Path):
    first = _meta_capture(tmp_path, "s_lap01.csv", lap_time_ms=61_000)
    second = _meta_capture(tmp_path, "s_lap02.csv", lap_time_ms=60_000)
    bus = SignalBus()
    announced: list[list[Path]] = []
    bus.laps_selected.connect(lambda paths: announced.append(list(paths)))
    dock = CapturesDock(WorkspaceState(tmp_path), bus)
    try:
        resets: list[int] = []
        dock._model.modelReset.connect(lambda: resets.append(1))
        dock._proxy.sort(_column(dock._model, "Lap (s)"))
        assert dock.select_paths([second]) == 1
        dock.flush_selection()
        assert announced == [[second]]

        # A lap is written while a capture runs, and then the user presses F5.
        third = _meta_capture(tmp_path, "s_lap03.csv", lap_time_ms=59_000)
        dock.refresh()
        dock.refresh_action.trigger()
        _settle(dock)

        assert dock._model.rowCount() == 3 and dock._model.row_of(third) >= 0
        assert dock.selected_paths() == [second], "the selection is by file, not by row"
        assert resets == [], "the model is updated in place"
        assert announced == [[second]], "nothing to announce: the selection did not change"

        # The selected file is deleted: its row goes, and that is announced.
        second.unlink()
        dock.refresh()
        _settle(dock)
        assert dock.selected_paths() == [] and announced == [[second], []]
        assert first.exists() and dock._model.rowCount() == 2
    finally:
        dock.shutdown()
        dispose(dock)


def test_a_selection_is_announced_once_it_settles(qapp, tmp_path: Path):
    paths = [_meta_capture(tmp_path, f"s_lap{i:02d}.csv", lap_index=i) for i in range(4)]
    bus = SignalBus()
    announced: list[list[Path]] = []
    bus.laps_selected.connect(lambda found: announced.append(list(found)))
    dock = CapturesDock(WorkspaceState(tmp_path), bus)
    try:
        # The user drags over the rows: four changes of selection in a row.
        for path in paths:
            _user_adds(dock, path)
        assert announced == [], "not while the selection is still changing"
        _settle(dock)
        assert len(announced) == 1 and sorted(announced[0]) == paths

        # A selection made by code is one change: it is announced at once
        # (opening a capture, restoring the laps of the last session).
        assert dock.select_paths(paths[:1]) == 1
        assert announced[-1] == paths[:1] and len(announced) == 2
        # Announcing again what was announced adds nothing.
        dock.flush_selection()
        dock.select_paths(paths[:1])
        _settle(dock)
        assert len(announced) == 2

        # The wait of a change the user made can be cut short (the window
        # is closing, say), and what was announced then is not repeated.
        _user_adds(dock, paths[2])
        assert len(announced) == 2
        dock.flush_selection()
        assert len(announced) == 3 and sorted(announced[-1]) == [paths[0], paths[2]]
        _settle(dock)
        assert len(announced) == 3
    finally:
        dock.shutdown()
        dispose(dock)


@pytest.fixture
def capture_picker(qapp, tmp_path):
    paths = [_meta_capture(tmp_path, f"s_lap{i:02d}.csv", lap_index=i) for i in range(6)]
    bus = SignalBus()
    dock = CapturesDock(WorkspaceState(tmp_path), bus)
    dock.resize(330, 420)
    dock.show()
    dock._view.sortByColumn(0, Qt.SortOrder.AscendingOrder)
    qapp.processEvents()
    yield dock, paths
    dock.shutdown()
    dispose(dock)


def _box(dock, row):
    header = dock._view.verticalHeader()
    return QPoint(
        header.width() // 2, header.sectionViewportPosition(row) + header.sectionSize(row) // 2
    )


@pytest.mark.parametrize(
    "replacement", [{"track": "AS1"}, {"car": "XRT"}, {"complete": False}, {"kind": "session"}]
)
def test_refresh_rechecks_the_pinned_file_even_when_it_is_not_selected(capture_picker, replacement):
    dock, (fixed, selected, *_) = capture_picker
    heard = []
    dock._signals.laps_compared.connect(heard.append)
    assert dock.set_reference(fixed)
    dock.select_paths([selected])
    assert heard == [[fixed, selected]]

    _meta_capture(fixed.parent, fixed.name, **replacement)
    dock.refresh_action.trigger()
    assert dock.selected_paths() == [selected]
    assert heard == [[fixed, selected], [selected]]
    assert dock._signals.reference_lap() is None
    assert not dock._model.is_reference(fixed)
    again = CapturesDock(WorkspaceState(fixed.parent), SignalBus())
    try:
        assert again.reference_for(selected) is None
    finally:
        again.shutdown()
        dispose(again)


@pytest.mark.parametrize("car", ["XFG", "XRT", None])
def test_reference_waits_for_the_indexer_to_identify_a_replacement(capture_picker, car):
    dock, (fixed, selected, *_) = capture_picker
    assert dock.set_reference(fixed)
    dock.select_paths([selected])
    if car is None:
        fixed.write_text("unrelated,data\n1,2\n", encoding="utf-8")
    else:
        write_capture(fixed, flying_lap(track="BL1", car=car, length_m=3296.5))
    dock.refresh()
    assert dock.is_pending(fixed) and dock._model.is_reference(fixed)
    assert dock._signals.reference_lap() is None
    assert dock.wait_until_indexed()
    assert dock._signals.reference_lap() == (fixed if car == "XFG" else None)
    assert dock._model.is_reference(fixed) == (car == "XFG")


def test_a_reference_outside_the_current_folder_is_preserved(capture_picker, tmp_path):
    dock, (fixed, *_) = capture_picker
    assert dock.set_reference(fixed)
    selected = _meta_capture(tmp_path / "another", "lap01.csv")
    dock._workspace.workspace = selected.parent
    dock.refresh()
    assert dock._model.row_of(fixed) == -1
    dock.select_paths([selected])
    assert dock._signals.reference_lap() == fixed


def test_pending_reference_can_be_cleared_even_without_car_and_track(capture_picker):
    dock, (fixed, *_) = capture_picker
    assert dock.set_reference(fixed)
    write_capture(fixed, flying_lap(track="BL1", length_m=3296.5))
    dock.refresh()
    assert dock.is_pending(fixed)
    dock.clear_reference(fixed)
    assert not dock._model.is_reference(fixed)
    assert dock.wait_until_indexed()
    assert not dock._model.is_reference(fixed)


def test_boxes_toggle_laps_while_row_clicks_and_modifiers_keep_their_meaning(capture_picker):
    dock, paths = capture_picker
    view = dock._view
    header = view.verticalHeader()
    assert dock.width() == 330 and header.isVisible()
    for widget in (dock._select_visible, dock._clear_selection, dock._selection_count):
        assert widget.width() >= widget.sizeHint().width()

    def row_click(row, modifiers=Qt.KeyboardModifier.NoModifier):
        point = view.visualRect(dock._proxy.index(row, 0)).center()
        QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, modifiers, point)

    row_click(4)
    for row in (1, 3, 1):
        QTest.mouseClick(header.viewport(), Qt.MouseButton.LeftButton, pos=_box(dock, row))
    assert dock.selected_paths() == [paths[4], paths[3]]
    QTest.keyClick(view, Qt.Key.Key_Space)
    assert dock.selected_paths() == [paths[4], paths[3], paths[1]]
    row_click(2)
    assert dock.selected_paths() == [paths[2]]
    row_click(4, Qt.KeyboardModifier.ShiftModifier)
    assert set(dock.selected_paths()) == set(paths[2:5])
    row_click(0, Qt.KeyboardModifier.ControlModifier)
    assert set(dock.selected_paths()) == {paths[0], *paths[2:5]}


def test_releasing_over_another_checkbox_does_not_select_a_range(capture_picker):
    dock, paths = capture_picker
    dock.select_paths([paths[5]])
    checks = dock._view.verticalHeader().viewport()
    QTest.mousePress(checks, Qt.MouseButton.LeftButton, pos=_box(dock, 1))
    QTest.mouseMove(checks, _box(dock, 4))
    QTest.mouseRelease(checks, Qt.MouseButton.LeftButton, pos=_box(dock, 4))
    assert dock.selected_paths() == [paths[5]]
    for row in (1, 4):
        QTest.mouseClick(checks, Qt.MouseButton.LeftButton, pos=_box(dock, row))
    _settle(dock)
    assert dock.selected_paths() == [paths[5], paths[1], paths[4]]


def test_select_visible_uses_the_filter_and_keeps_pick_order_across_sort_and_refresh(
    capture_picker, tmp_path
):
    dock, paths = capture_picker
    _meta_capture(tmp_path, "other_lap01.csv", track="AS1")
    dock.refresh()
    dock._search.setText("s_lap")
    dock.select_paths([paths[4], paths[1]])
    dock._select_visible.click()
    expected = [paths[4], paths[1], paths[0], paths[2], paths[3], paths[5]]
    assert dock.selected_paths() == expected
    assert not dock._select_visible.isEnabled()
    dock._view.sortByColumn(0, Qt.SortOrder.DescendingOrder)
    _meta_capture(tmp_path, "s_lap09.csv")
    dock.refresh()
    assert dock.selected_paths() == expected and dock._select_visible.isEnabled()
    dock._clear_selection.click()
    assert dock.selected_paths() == [] and not dock._clear_selection.isEnabled()
    dock.select_paths(expected)
    assert dock.selected_paths() == expected
    dock._search.setText("s_lap01")
    assert dock.selected_paths() == [paths[1]]
    dock._search.clear()
    assert dock.selected_paths() == [paths[1]]


def test_boxes_stay_available_after_scrolling_to_later_laps_and_timing_columns(capture_picker):
    dock, paths = capture_picker
    dock.resize(330, 240)
    view = dock._view
    checks = view.verticalHeader().viewport()
    view.horizontalScrollBar().setValue(2)
    left = view.horizontalScrollBar().value()
    assert left > 0 and view.verticalScrollBar().maximum() > 0
    QTest.mouseClick(checks, Qt.MouseButton.LeftButton, pos=_box(dock, 0))
    view.verticalScrollBar().setValue(view.verticalScrollBar().maximum())
    QTest.mouseClick(checks, Qt.MouseButton.LeftButton, pos=_box(dock, len(paths) - 1))
    assert dock.selected_paths() == [paths[0], paths[-1]]
    assert view.horizontalScrollBar().value() == left


def test_opening_another_workspace_drops_the_laps_of_the_previous_one(qapp, tmp_path: Path):
    old = tmp_path / "old"
    new = tmp_path / "new"
    selected = _meta_capture(old, "a_lap01.csv")
    _meta_capture(new, "b_lap01.csv")
    _meta_capture(new, "b_lap02.csv")
    workspace = WorkspaceState(old)
    bus = SignalBus()
    announced: list[list[Path]] = []
    bus.laps_selected.connect(lambda found: announced.append(list(found)))
    dock = CapturesDock(workspace, bus)
    try:
        dock.select_paths([selected])
        dock.flush_selection()
        assert announced == [[selected]]

        workspace.workspace = new
        workspace.clear_cache()
        dock.refresh()

        # At once, not after the settle time: the charts must not keep
        # showing laps of a folder that is no longer open.
        assert announced == [[selected], []]
        assert sorted(cap.path.name for cap in dock._model.captures()) == [
            "b_lap01.csv",
            "b_lap02.csv",
        ]
    finally:
        dock.shutdown()
        dispose(dock)


def test_main_window_has_one_refresh_action_and_clears_laps_on_a_new_workspace(
    qapp, tmp_path: Path
):
    from PySide6.QtGui import QAction, QKeySequence

    from lfs_telemetry.studio.main_window import MainWindow

    old = tmp_path / "old"
    new = tmp_path / "new"
    lap = _meta_capture(old, "a_lap01.csv")
    _meta_capture(new, "b_lap01.csv")
    win = MainWindow(old)
    try:
        # One action owns F5 (two would make the shortcut ambiguous, and Qt
        # then triggers neither): the dock's, which the File menu reuses.
        with_f5 = [
            action
            for action in win.findChildren(QAction)
            if action.shortcut() == QKeySequence("F5")
        ]
        assert with_f5 == [win._captures.refresh_action]
        file_menu = win.menuBar().actions()[0].menu()
        assert win._captures.refresh_action in file_menu.actions()
        assert win._captures.refresh_action.text() == tr("Refresh Captures")
        scans: list[int] = []
        real_scan = win._workspace.scan
        win._workspace.scan = lambda: (scans.append(1), real_scan())[1]
        win._captures.refresh_action.trigger()
        assert scans == [1]

        announced: list[list[Path]] = []
        win._signals.laps_selected.connect(lambda found: announced.append(list(found)))
        assert win.open_capture(lap)
        assert announced == [[lap]], "a capture opened by code is announced at once"
        win.set_workspace(new)
        assert announced == [[lap], []]
        assert [cap.path.name for cap in win._captures._model.captures()] == ["b_lap01.csv"]
    finally:
        win.close()
        dispose(win)
