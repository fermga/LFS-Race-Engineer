"""The lap corner by corner (``widgets.corner_table``)."""

from __future__ import annotations

import sys

import numpy as np
import pytest

pytest.importorskip("PySide6")

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.theme import KPI_LEVEL_COLORS
from lfs_telemetry.studio.widgets import corner_table as table_mod
from lfs_telemetry.studio.widgets._format import EMDASH
from lfs_telemetry.studio.widgets.corner_table import CornerTable
from lfs_telemetry.telemetry.corners import Corner
from tests.studio._workbook_fixtures import dispose, make_lap

CORNERS = [
    Corner(1, "right", 400.0, 450.0, 500.0, 30.0),
    Corner(2, "left", 1600.0, 1650.0, 1700.0, 60.0),
]
DELTA = 8  # the column of the time lost or gained


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture
def table(qapp, monkeypatch):
    monkeypatch.setattr(table_mod, "corners_of", lambda _lap: list(CORNERS))
    table = CornerTable()
    table.resize(1000, 300)
    table.show()
    yield table
    dispose(table)


def _lap(name: str, *, slow_ms: float):
    """3000 m in 600 samples: steady at 50 m/s, down to ``slow_ms`` through the first corner."""
    position = np.linspace(0.0, 3000.0, 600)
    speed = np.full(600, 50.0)
    speed[(position >= 400.0) & (position <= 500.0)] = slow_ms
    step = np.diff(position) / ((speed[1:] + speed[:-1]) / 2.0)
    clock_ms = np.concatenate(([0.0], np.cumsum(step))) * 1000.0
    lap = make_lap(name, columns=[], extra={"speed_ms": speed})
    lap.raw["time_ms"] = clock_ms
    lap._enriched_cache["time_ms"] = clock_ms
    return lap


def test_a_row_per_corner_then_the_straights_and_the_lap(table):
    lap = _lap("mine.csv", slow_ms=20.0)

    table.set_laps(lap, None)

    assert [table.cell_text(row, 0) for row in range(table.rowCount())] == [
        "1  ↱",
        "2  ↰",
        tr("Straights"),
        tr("Lap"),
    ]
    assert table.cell_text(0, 2) == "72", "the lowest speed of the corner, km/h"
    assert table.cell_text(1, 2) == "180", "a corner taken flat"
    assert table.cell_text(0, 4) == EMDASH, "no brake channel: no braking point invented"
    # Without a reference lap there is nothing to lose time to.
    assert {table.cell_text(row, DELTA) for row in range(4)} == {EMDASH}
    # The times of the rows add up to the lap.
    times = [float(table.cell_text(row, 7)) for row in range(4)]
    assert times[0] + times[1] + times[2] == pytest.approx(times[3], abs=0.02)
    assert table.item(3, 0).font().bold() and not table.item(2, 0).font().bold()


def test_against_a_reference_every_figure_says_its_difference_and_the_time_it_cost(table):
    reference, lap = _lap("ref.csv", slow_ms=20.0), _lap("mine.csv", slow_ms=10.0)

    table.set_laps(lap, reference)

    assert table.cell_text(0, 2) == "36 (−36)", "half the speed of the reference in corner 1"
    assert table.cell_text(1, 2) == "180 (±0)"
    lost = table.cell_text(0, DELTA)
    assert lost.startswith("+") and float(lost) > 1.0, "the time is in corner 1"
    assert table.item(0, DELTA).foreground().color().name() == KPI_LEVEL_COLORS["bad"]
    assert table.cell_text(1, DELTA) == "±0.00", "none in corner 2"
    # The column adds up to the difference between the two laps.
    parts = [
        float(table.cell_text(row, DELTA).replace("−", "-").replace("±", "")) for row in range(3)
    ]
    total = float(table.cell_text(3, DELTA).replace("−", "-"))
    assert sum(parts) == pytest.approx(total, abs=0.02)

    # The other way round the corner gives time: green, with a real minus.
    table.set_laps(reference, lap)
    assert table.cell_text(0, DELTA).startswith("−")
    assert table.item(0, DELTA).foreground().color().name() == KPI_LEVEL_COLORS["good"]


def test_a_click_on_a_corner_says_which_and_the_table_is_as_tall_as_its_rows(table, monkeypatch):
    table.set_laps(_lap("mine.csv", slow_ms=20.0), None)
    chosen: list[tuple[float, float, float]] = []
    table.corner_chosen.connect(lambda start, apex, end: chosen.append((start, apex, end)))

    table.cellClicked.emit(1, 3)
    table.cellClicked.emit(2, 0)  # the straights: not a corner

    assert chosen == [(1600.0, 1650.0, 1700.0)]
    rows = sum(table.rowHeight(row) for row in range(table.rowCount()))
    assert table.height() >= table.horizontalHeader().height() + rows, "the page scrolls, not it"

    # A track without corners, or no lap: an empty table, not an error.
    monkeypatch.setattr(table_mod, "corners_of", lambda _lap: [])
    table.set_laps(_lap("mine.csv", slow_ms=20.0), None)
    assert table.rowCount() == 0 and table.corners() == []
    table.set_laps(None, None)
    assert table.rowCount() == 0
