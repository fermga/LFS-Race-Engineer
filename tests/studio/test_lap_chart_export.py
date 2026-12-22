"""One export per chart in Stint and Sectors, in the order and units plotted."""

from __future__ import annotations

import sys
from copy import copy
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QToolButton

from lfs_telemetry.studio import export
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets import _chart_export
from lfs_telemetry.studio.widgets.sectors_tab import SectorsTab
from lfs_telemetry.studio.widgets.stint_tab import StintTab
from tests.studio._tab_fixtures import WHEELS, analysis_lap, bars_of, lines_of
from tests.studio._workbook_fixtures import FakeLoader, deliver_laps, dispose, forbid_modal_dialogs


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture(scope="module")
def laps():
    return [
        analysis_lap("a.csv", sector_times_s=(25.0, 18.0, 20.25), standing_start=True),
        analysis_lap("b.csv", sector_times_s=(19.0, 21.0, 20.5), fuel_start=0.475),
        analysis_lap("c.csv", sector_times_s=(20.0, 19.5, 20.0), fuel_start=0.45),
    ]


@pytest.fixture
def tabs(qapp, tmp_path, monkeypatch):
    dialogs = forbid_modal_dialogs(monkeypatch)
    monkeypatch.setattr(
        _chart_export,
        "destination",
        lambda _graph, _title, ext: tmp_path / f"plot.{ext.lower()}",
    )
    bus, loader = SignalBus(), FakeLoader()
    stint, sectors = StintTab(loader, bus), SectorsTab(loader, bus)
    for tab in (stint, sectors):
        tab.resize(800, 700)
        tab.show()
    yield stint, sectors, bus, loader
    dispose(stint)
    dispose(sectors)
    assert not dialogs


def _button(chart, extension):
    (button,) = [b for b in chart.findChildren(QToolButton) if b.text() == extension]
    assert button.isVisible() and button.isEnabled()
    return button


def _csv(chart, tmp_path):
    path = tmp_path / "plot.csv"
    path.unlink(missing_ok=True)
    _button(chart, "CSV").click()
    assert tr("reference lap") not in path.read_text(encoding="utf-8")
    return pd.read_csv(path, comment="#")


def test_stint_exports_the_original_times_and_fuel_percentages(tabs, laps, tmp_path):
    stint, _, bus, loader = tabs
    stop = analysis_lap("d.csv", pit_stop=True)
    deliver_laps(bus, loader, [*laps, stop])

    times = _csv(stint._c_times, tmp_path)
    assert times[tr("Lap")].tolist() == [1, 2, 3, 4]
    assert times[f"{tr('Lap time')} [s]"].tolist() == [63.25, 60.5, 59.5, 60.0]
    assert times[tr("Included in averages")].tolist() == [False, True, True, False]
    assert times[tr("PIT")].tolist() == [False, False, False, True]
    for chart, title, values in (
        (stint._c_fuel, tr("Fuel left at the end of the lap"), [47.5, 45.0, 42.5]),
        (stint._c_fuel_used, tr("Fuel used per lap"), [2.5, 2.5, 2.5]),
    ):
        table = _csv(chart, tmp_path)
        np.testing.assert_allclose(table[f"{title} [%]"][:3], values)


def test_wheel_csv_uses_each_plotted_line_in_display_units(tabs, laps, tmp_path):
    stint, _, bus, loader = tabs
    deliver_laps(bus, loader, laps)
    for chart, unit in zip(stint._per_wheel_charts(), ("°C", "kN", "", "%", "mm/s"), strict=True):
        table = _csv(chart, tmp_path)
        assert table.shape == (3, 5)
        for corner in WHEELS:
            label = f"{chart.title} {corner}" + (f" [{unit}]" if unit else "")
            x, y = lines_of(chart.plot)[corner]
            np.testing.assert_allclose(table[tr("Lap")], x)
            np.testing.assert_allclose(table[label], y)


def test_sector_csv_follows_the_bars_after_table_sort_and_skips_partial_laps(tabs, laps, tmp_path):
    _, sectors, bus, loader = tabs
    partial = analysis_lap(
        "ab_partial.csv", sector_times_s=(20.0, 10.0), sector_lengths_m=(1000.0, 500.0)
    )
    deliver_laps(bus, loader, [laps[0], partial, *laps[1:]])
    sectors._table.sortItems(1, Qt.SortOrder.AscendingOrder)
    table = _csv(sectors._chart_box, tmp_path)

    assert "ab_partial" not in (tmp_path / "plot.csv").read_text(encoding="utf-8")
    assert table[tr("Lap")].tolist() == [1, 3, 4]
    assert table[tr("Counts for the best sectors")].tolist() == [False, True, True]
    for index, bar in enumerate(bars_of(sectors._plot), start=1):
        np.testing.assert_allclose(table[f"S{index} Δt [s]"], bar.opts["height"])
    assert table["S2 Δt [s]"][0] == pytest.approx(-1.5)


def test_new_selection_during_save_keeps_the_original_stint(tabs, laps, tmp_path, monkeypatch):
    stint, _, bus, loader = tabs
    deliver_laps(bus, loader, laps)

    def choose(_graph, _title, _extension):
        bus.laps_selected.emit([laps[0].source_path])
        return tmp_path / "plot.csv"

    monkeypatch.setattr(_chart_export, "destination", choose)
    table = _csv(stint._c_tyre, tmp_path)
    assert table[tr("Lap")].tolist() == [1, 2, 3]
    assert stint._c_tyre.export_table()[tr("Lap")].tolist() == [1]


def test_long_session_keeps_every_row_and_compact_png_legends(
    tabs, laps, tmp_path, qapp, monkeypatch
):
    stint, sectors, bus, loader = tabs
    session = {}
    for number in range(1, 46):
        lap = copy(laps[1 + number % 2])
        lap.source_path = Path(f"lap{number:02d}.csv")
        session[lap.source_path] = lap
    bus.laps_selected.emit(list(session))
    for path in reversed(list(session)[1:]):
        loader.lap_loaded.emit(path, session[path])
    assert stint._c_damper.export_table().empty
    assert not sectors._chart_columns
    first = next(iter(session))
    loader.lap_loaded.emit(first, session[first])
    qapp.processEvents()

    parts = []
    compose = export.compose_image

    def snapshot(title, lines, laps, pictures):
        parts.append([part.pixmap.size() for part in pictures])
        return compose(title, lines, laps, pictures)

    monkeypatch.setattr(export, "compose_image", snapshot)
    for chart, plot, legend in (
        (sectors._chart_box, sectors._plot_widget, sectors._legend),
        (stint._c_damper, stint._c_damper._view, stint._wheel_legend),
    ):
        table = _csv(chart, tmp_path)
        assert table[tr("Lap")].tolist() == list(range(1, 46))
        _button(chart, "PNG").click()
        image = QImage(str(tmp_path / "plot.png"))
        assert not image.isNull()
        assert parts[-1] == [legend.grab().size(), plot.grab().size()]
        assert "lap45" not in image.text("Description")

    bus.laps_selected.emit([])
    assert stint._c_damper.export_table().empty
    assert sectors._chart_box.isHidden() and not sectors._chart_columns
