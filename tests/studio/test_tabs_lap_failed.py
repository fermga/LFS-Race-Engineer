"""A lap that cannot be loaded ends the "Loading..." state of every tab (ERR-55).

Only the Telemetry tab listened to the loader's ``lap_failed``. The Stint,
Sectors and Dampers tabs kept saying "Loading" for a lap that was never
going to arrive.
"""

from __future__ import annotations

import html
import sys
import time
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

import pyqtgraph as pg

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.models import LapLoader
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets.dampers_tab import DampersTab
from lfs_telemetry.studio.widgets.sectors_tab import SectorsTab
from lfs_telemetry.studio.widgets.stint_tab import StintTab, failed_laps_html
from lfs_telemetry.studio.widgets.track_elevation_dock import TrackElevationDock
from lfs_telemetry.studio.widgets.track_map_dock import TrackMapDock
from lfs_telemetry.studio.workspace_state import WorkspaceState
from lfs_telemetry.telemetry.car_calibration import CarSpec
from lfs_telemetry.telemetry.lap import LapTelemetry
from tests.lap_builders import schema_frame, write_capture
from tests.studio._tab_fixtures import analysis_lap
from tests.studio._workbook_fixtures import FakeLoader, dispose

A = Path("a.csv")
B = Path("b.csv")


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture
def tabs(qapp):
    """The three tabs on one bus and one loader: ``(stint, sectors, dampers, bus, loader)``."""
    bus = SignalBus()
    loader = FakeLoader()
    stint = StintTab(loader, bus)
    sectors = SectorsTab(loader, bus)
    dampers = DampersTab(loader, bus)
    yield stint, sectors, dampers, bus, loader
    for tab in (stint, sectors, dampers):
        dispose(tab)


@pytest.fixture(scope="module")
def good_lap():
    return analysis_lap("good.csv")


def _loading(n: int) -> str:
    return tr("Loading {n} lap(s)…").format(n=n)


def _failed(name: str, error: str) -> str:
    """The failure line as the rich-text headers show it."""
    return html.escape(tr("Failed to load {name}: {error}").format(name=name, error=error))


def _says_loading(text: str) -> bool:
    return tr("Loading {n} lap(s)…").split("{")[0] in text


def _lap_time_points(stint: StintTab) -> int:
    """How many laps the lap-time chart of the Stint tab draws."""
    return sum(
        len(item.getData()[0])
        for item in stint._p_times.items
        if isinstance(item, pg.ScatterPlotItem)
    )


# ---------------------------------------------------------------------------
# Stint and Sectors: a header for the whole selection
# ---------------------------------------------------------------------------


def test_every_lap_failing_leaves_the_loading_state(tabs):
    stint, sectors, _dampers, bus, loader = tabs
    bus.laps_selected.emit([A, B])
    for tab in (stint, sectors):
        assert tab._summary.text() == _loading(2)

    loader.lap_failed.emit(A, "cannot convert float NaN to integer")

    first = _failed("a.csv", "cannot convert float NaN to integer")
    for tab in (stint, sectors):
        assert tab._summary.text() == f"{_loading(1)}<br/>{first}", "one lap is still coming"

    loader.lap_failed.emit(B, "'x' must be finite")

    second = _failed("b.csv", "'x' must be finite")
    for tab in (stint, sectors):
        text = tab._summary.text()
        assert text == f"{first}<br/>{second}"
        assert not _says_loading(text), "nothing is coming any more"


def test_the_laps_that_arrived_are_shown_with_the_failure_under_them(tabs, good_lap):
    stint, sectors, _dampers, bus, loader = tabs
    broken = Path("broken <1>.csv")
    bus.laps_selected.emit([good_lap.source_path, broken])

    loader.lap_loaded.emit(good_lap.source_path, good_lap)
    loader.lap_failed.emit(broken, "no data & no header")

    line = _failed("broken <1>.csv", "no data & no header")
    assert "&lt;1&gt;" in line and "&amp;" in line, "names and messages are escaped"
    # The Stint tab has no note of its own for one flying lap: the failure
    # is the whole line. The Sectors tab says where its sectors come from first.
    assert stint._summary.text() == line and not stint._summary.isHidden()
    assert sectors._summary.text().endswith("<br/>" + line)
    assert sectors._summary.text().startswith(
        tr("{secs} sectors ({src})").format(secs=3, src=tr("InSim splits"))
    )
    assert stint._tiles.tile("laps").value_text() == "1"
    assert stint._tiles.tile("laps").note_text() == "XFG · XX1"
    assert sectors._table.item(0, 0).text() == "L1 · good"
    assert _lap_time_points(stint) == 1 and sectors._table.rowCount() == 2


def test_a_failure_of_a_lap_that_is_not_selected_is_ignored(tabs):
    stint, sectors, dampers, bus, loader = tabs
    bus.laps_selected.emit([A])

    loader.lap_failed.emit(Path("elsewhere.csv"), "boom")

    for tab in (stint, sectors):
        assert tab._summary.text() == _loading(1)
    assert dampers._caption.text() == tr("Loading {name}…").format(name="a.csv")


def test_selecting_again_asks_for_the_failed_lap_again(tabs, good_lap):
    stint, sectors, dampers, bus, loader = tabs
    path = good_lap.source_path
    bus.laps_selected.emit([path])
    loader.lap_failed.emit(path, "the file was still being written")
    asked = loader.requested.count(path)
    assert asked == 3, "each tab asked once"

    bus.laps_selected.emit([path])

    assert loader.requested.count(path) == 2 * asked
    for tab in (stint, sectors):
        assert tab._summary.text() == _loading(1), "the old failure is forgotten"
    assert dampers._caption.text() == tr("Loading {name}…").format(name=path.name)

    loader.lap_loaded.emit(path, good_lap)

    for tab in (stint, sectors):
        assert tr("Failed to load {name}: {error}").split("{")[0] not in tab._summary.text()
    assert _lap_time_points(stint) == 1


def test_a_lap_that_arrives_after_all_clears_its_failure(tabs, good_lap):
    stint, _sectors, dampers, bus, loader = tabs
    path = good_lap.source_path
    bus.laps_selected.emit([path])
    loader.lap_failed.emit(path, "first attempt")

    loader.lap_loaded.emit(path, good_lap)  # another widget's request got through

    assert stint._failed == {} and dampers._failed == {}
    assert tr("Failed to load {name}: {error}").split("{")[0] not in stint._summary.text()


def test_failed_reread_removes_the_previous_map_profile_and_dampers(qapp, tmp_path):
    loader, bus = LapLoader(WorkspaceState(tmp_path)), SignalBus()
    stint = StintTab(loader, bus)
    track, elevation = TrackMapDock(loader, bus), TrackElevationDock(loader, bus)
    dampers = DampersTab(loader, bus)
    path = write_capture(tmp_path / "lap.csv", schema_frame(n=325))
    try:
        bus.laps_selected.emit([path])
        assert loader.wait_idle()
        assert path in track._lines and elevation._profile_x.size
        assert path in dampers._loaded
        path.write_bytes(b"")
        bus.captures_refreshed.emit()
        assert loader.wait_idle()
        assert not track._lines and track._anchor_trace is None
        assert not track._btn_play.isEnabled()
        assert not elevation._profile_x.size and not elevation._traces
        assert not dampers._loaded and not dampers._export_laps()
        assert path in dampers._failed

        write_capture(path, schema_frame(n=147))
        bus.captures_refreshed.emit()
        assert loader.wait_idle()
        for loaded in (track._loaded_laps, elevation._loaded, dampers._loaded):
            assert len(loaded[path].raw) == 147
        assert path in track._lines and elevation._profile_x.size
    finally:
        loader.shutdown()
        for tab in (stint, track, elevation, dampers):
            dispose(tab)


def test_many_failures_do_not_flood_the_header():
    failed = {Path(f"lap{i:02d}.csv"): "unreadable" for i in range(8)}

    text = failed_laps_html(failed)

    lines = text.split("<br/>")
    assert len(lines) == 4
    assert lines[:3] == [_failed(f"lap{i:02d}.csv", "unreadable") for i in range(3)]
    assert lines[3] == tr("… and {n} more lap(s) that could not be loaded.").format(n=5)
    assert failed_laps_html({}) == ""


# ---------------------------------------------------------------------------
# Dampers: lap A, and optionally lap B
# ---------------------------------------------------------------------------


def test_dampers_says_why_lap_a_is_not_shown(tabs, good_lap):
    _stint, _sectors, dampers, bus, loader = tabs
    bus.laps_selected.emit([good_lap.source_path])
    loader.lap_loaded.emit(good_lap.source_path, good_lap)
    assert dampers._tiles["FL"]._bars is not None

    bus.laps_selected.emit([A])
    assert dampers._caption.text() == tr("Loading {name}…").format(name="a.csv")

    loader.lap_failed.emit(A, "'x' must be finite")

    assert dampers._caption.text() == tr("Failed to load {name}: {error}").format(
        name="a.csv", error="'x' must be finite"
    )
    assert all(tile._bars is None for tile in dampers._tiles.values())
    assert dampers._tiles["FL"]._summary.text() == tr("<i>no data</i>")


def test_dampers_keeps_lap_a_when_lap_b_fails(tabs, good_lap):
    _stint, _sectors, dampers, bus, loader = tabs
    bus.laps_selected.emit([good_lap.source_path, B])
    loader.lap_loaded.emit(good_lap.source_path, good_lap)

    loader.lap_failed.emit(B, "truncated file")

    assert dampers._tiles["FL"]._bars is not None
    assert dampers._tiles["FL"]._compare_curve is None
    # Lap A keeps its place in the legend; the line of the messages says what became of B.
    assert "A: good" in dampers._legend.text() and "B:" not in dampers._legend.text()
    assert dampers._caption.text() == tr("B could not be loaded: {name} ({error})").format(
        name="b.csv", error="truncated file"
    )
    assert not dampers._caption.isHidden()


def test_dampers_only_follows_the_two_laps_it_draws(tabs, good_lap):
    _stint, _sectors, dampers, bus, loader = tabs
    third = Path("c.csv")
    bus.laps_selected.emit([good_lap.source_path, B, third])
    assert loader.requested.count(third) == 2, "only Stint and Sectors ask for a third lap"
    loader.lap_loaded.emit(good_lap.source_path, good_lap)

    loader.lap_failed.emit(third, "boom")

    assert "c.csv" not in dampers._caption.text()


class _LapThatCannotBeEnriched(LapTelemetry):
    """What a capture with a broken row looks like until the loader checks it."""

    @property
    def enriched(self):
        raise ValueError("'x' must be finite")


def test_a_lap_whose_derived_channels_fail_is_reported_not_left_loading(tabs):
    stint, _sectors, dampers, bus, loader = tabs
    lap = _LapThatCannotBeEnriched(
        raw=analysis_lap("ok.csv").raw, car=CarSpec(), source_path=Path("bad_row.csv")
    )
    bus.laps_selected.emit([lap.source_path])

    loader.lap_loaded.emit(lap.source_path, lap)

    assert dampers._caption.text() == tr("Failed to load {name}: {error}").format(
        name="bad_row.csv", error="'x' must be finite"
    )
    assert stint._summary.text() == html.escape(
        tr("Stint build failed: {error}").format(error="'x' must be finite")
    )


# ---------------------------------------------------------------------------
# With the real loader
# ---------------------------------------------------------------------------


def test_the_real_loader_reaches_every_tab(qapp, tmp_path):
    """The loader's own signal, emitted from its worker thread, is what the tabs get."""
    bus = SignalBus()
    loader = LapLoader(WorkspaceState(tmp_path), max_workers=1)
    stint = StintTab(loader, bus)
    sectors = SectorsTab(loader, bus)
    dampers = DampersTab(loader, bus)
    missing = tmp_path / "gone_lap01.csv"  # deleted between the scan and the click
    try:
        bus.laps_selected.emit([missing])
        assert stint._summary.text() == _loading(1)

        deadline = time.monotonic() + 20.0
        while time.monotonic() < deadline and not (
            stint._failed and sectors._failed and dampers._failed
        ):
            qapp.processEvents()
            time.sleep(0.01)

        for tab in (stint, sectors):
            text = tab._summary.text()
            assert not _says_loading(text)
            assert html.escape("gone_lap01.csv") in text
            assert text == failed_laps_html({missing: tab._failed[missing]})
        assert dampers._caption.text() == tr("Failed to load {name}: {error}").format(
            name="gone_lap01.csv", error=dampers._failed[missing]
        )
    finally:
        loader.shutdown()
        for tab in (stint, sectors, dampers):
            dispose(tab)
