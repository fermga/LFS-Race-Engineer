"""The captures dock and its table model (OPT-10, ERR-24, ERR-54)."""

from __future__ import annotations

import sys
import threading
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import Qt

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.models import CapturesTableModel
from lfs_telemetry.studio.models.captures_model import kind_text
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets import CapturesDock
from lfs_telemetry.studio.workspace_state import WorkspaceState
from lfs_telemetry.telemetry import catalog
from lfs_telemetry.telemetry.catalog import CaptureInfo
from lfs_telemetry.telemetry.csv_meta import format_meta_line
from tests.lap_builders import LENGTH, drive, flying_lap, write_capture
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
