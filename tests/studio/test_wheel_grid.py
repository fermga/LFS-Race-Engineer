"""The four wheels of a quantity laid out like the car (``charts.wheel_grid``)."""

from __future__ import annotations

import sys

import numpy as np
import pytest

pytest.importorskip("PySide6")

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.charts.wheel_grid import WheelGridChart
from tests.studio._workbook_fixtures import dispose, make_lap

WHEELS = ("FL", "FR", "RL", "RR")


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


def _lap(name: str = "a.csv", seed: int = 0):
    loads = {
        "wheel_FL_vertical_load_n": np.linspace(2000.0, 6000.0, 600),
        "wheel_FR_vertical_load_n": np.linspace(2500.0, 5500.0, 600),
        "wheel_RL_vertical_load_n": np.linspace(1000.0, 2000.0, 600),
        "wheel_RR_vertical_load_n": np.linspace(1000.0, 9000.0, 600),
    }
    return make_lap(name, columns=[], extra=loads, seed=seed)


@pytest.fixture
def grid(qapp):
    grid = WheelGridChart("wheel_*_vertical_load_n")
    grid.resize(900, 500)
    grid.show()
    grid.set_laps([_lap()])
    for _ in range(3):
        qapp.processEvents()
    yield grid
    dispose(grid)


def test_each_wheel_has_its_plot_where_the_wheel_is_on_the_car(grid):
    assert grid.columns() == [f"wheel_{wheel}_vertical_load_n" for wheel in WHEELS]
    place = {wheel: grid.chart(wheel).geometry().center() for wheel in WHEELS}
    assert place["FL"].x() < place["FR"].x() and place["RL"].x() < place["RR"].x()
    assert place["FL"].y() < place["RL"].y() and place["FR"].y() < place["RR"].y()
    assert place["FL"].y() == place["FR"].y() and place["FL"].x() == place["RL"].x()
    for wheel in WHEELS:
        chart = grid.chart(wheel)
        assert list(chart._rows) == [f"wheel_{wheel}_vertical_load_n"]
        assert chart._delta_row is None, "the page shows the delta once"


def test_the_four_plots_are_on_one_scale(grid):
    ranges = {
        wheel: tuple(grid.chart(wheel)._all_rows()[0].view().viewRange()[1]) for wheel in WHEELS
    }
    assert len(set(ranges.values())) == 1, "a front and a rear wheel are compared by eye"
    low, high = next(iter(ranges.values()))
    assert low <= 0.0 and high >= 9.0, "kN, from zero, with room for the heaviest wheel"
    for wheel in WHEELS:
        cached = [column for _, column in grid.chart(wheel)._cache._y]
        assert cached == [f"wheel_{wheel}_vertical_load_n"]


def test_zooming_one_wheel_zooms_the_four_and_tells_the_owner_once(grid):
    heard: list[tuple[float, float]] = []
    grid.x_range_changed.connect(lambda lo, hi: heard.append((lo, hi)))
    view = grid.chart("RL")._all_rows()[0].view()

    view.setXRange(500.0, 900.0, padding=0)
    view.sigRangeChangedManually.emit([True, False])

    for wheel in WHEELS:
        assert grid.chart(wheel).x_range() == pytest.approx((500.0, 900.0))
    assert heard == [pytest.approx((500.0, 900.0))]
    assert grid.x_range() == pytest.approx((500.0, 900.0)) and not grid.x_is_auto()

    resets: list[int] = []
    grid.zoom_reset.connect(lambda: resets.append(1))
    grid.chart("FR").reset_zoom()
    grid.chart("FR").zoom_reset.emit()
    assert all(grid.chart(wheel).x_is_auto() for wheel in WHEELS) and resets == [1]


def test_the_grid_takes_a_range_and_a_cursor_as_one_chart(grid):
    grid.set_x_range(100.0, 300.0)
    assert all(grid.chart(wheel).x_range() == pytest.approx((100.0, 300.0)) for wheel in WHEELS)
    grid.reset_zoom()
    assert grid.x_is_auto()

    grid.set_cursor_x(1234.0)
    for wheel in WHEELS:
        cursor = grid.chart(wheel)._all_rows()[0].cursor
        assert cursor.isVisible() and cursor.value() == pytest.approx(1234.0)
    grid.hide_cursor()
    assert not any(grid.chart(wheel)._all_rows()[0].cursor.isVisible() for wheel in WHEELS)


def test_a_family_needs_its_wheel_marked():
    with pytest.raises(ValueError):
        WheelGridChart("throttle")
