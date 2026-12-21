"""The XY scatter panel behind ``xy`` workbook components (ERR-51)."""

from __future__ import annotations

import math
import sys

import numpy as np
import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.charts import XYScatterPanel
from lfs_telemetry.studio.charts.xy_panel import MAX_POINTS_PER_LAP
from tests.studio._workbook_fixtures import (
    dispose,
    make_lap,
)


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture
def panel(qapp):
    panel = XYScatterPanel()
    yield panel
    dispose(panel)


def test_one_cloud_per_lap(panel):
    laps = [make_lap("a.csv", columns=["accel_x", "accel_y"]), make_lap("b.csv", seed=1)]

    panel.set_channels(["accel_y", "accel_x"])
    panel.set_laps(laps)

    assert panel.point_counts() == [600, 600]
    frames = panel.lap_frames()
    assert [lap for lap, _frame in frames] == laps
    # X first: the frame keeps the order of the component's channels.
    assert list(frames[0][1].columns) == ["accel_y", "accel_x"]


def test_long_laps_are_thinned_on_screen_only(panel):
    n = 2 * MAX_POINTS_PER_LAP + 500
    lap = make_lap(n=n, columns=["accel_x", "accel_y"])

    panel.set_channels(["accel_y", "accel_x"])
    panel.set_laps([lap])

    step = math.ceil(n / MAX_POINTS_PER_LAP)
    assert panel.point_counts() == [math.ceil(n / step)]
    assert panel.point_counts()[0] <= MAX_POINTS_PER_LAP
    assert len(panel.lap_frames()[0][1]) == n, "the data itself stays complete"


def test_samples_that_are_not_finite_are_left_out(panel):
    y = np.linspace(-1.0, 1.0, 600)
    y[100:200] = np.nan
    lap = make_lap(columns=["accel_x"], extra={"gappy": y})

    panel.set_channels(["accel_x", "gappy"])
    panel.set_laps([lap])

    assert panel.point_counts() == [500]


def test_a_lap_without_the_channels_or_with_text_draws_nothing(panel):
    has_both = make_lap("a.csv", columns=["accel_x", "accel_y"])
    lacks_one = make_lap("b.csv", columns=["accel_x"])
    text = make_lap("c.csv", columns=["accel_x"], extra={"accel_y": "n/a"})

    panel.set_channels(["accel_y", "accel_x"])
    panel.set_laps([has_both, lacks_one, text])

    assert panel.point_counts() == [600]
    assert [lap for lap, _frame in panel.lap_frames()] == [has_both]


def test_fewer_than_two_channels_is_an_empty_plot(panel):
    panel.set_laps([make_lap(columns=["accel_x", "accel_y"])])

    panel.set_channels(["accel_x"])

    assert panel.point_counts() == []
    assert panel.lap_frames() == []


def test_a_g_g_diagram_is_in_g_on_one_scale_with_reference_circles(panel):
    t = np.linspace(0.0, 2.0 * np.pi, 600)
    lap = make_lap(
        columns=[],
        extra={
            "accel_lat_mps2": 9.80665 * 1.2 * np.cos(t),
            "accel_long_mps2": 9.80665 * 0.8 * np.sin(t),
        },
    )
    panel.resize(900, 400)
    panel.show()

    panel.set_channels(["accel_lat_mps2", "accel_long_mps2"])
    panel.set_laps([lap])

    x, y = panel._items[0].getData()
    assert np.abs(x).max() == pytest.approx(1.2, rel=1e-3), "g, not m/s²"
    assert np.abs(y).max() == pytest.approx(0.8, rel=1e-3)
    assert panel._plot.getAxis("bottom").labelText.endswith("[g]")
    # 0.5 g, 1 g and 1.5 g to read the cloud against.
    assert panel.ring_radii() == pytest.approx([0.5, 1.0, 1.5])
    # One unit is the same length both ways, in a plot that is not a
    # wide strip of empty margin.
    assert panel._plot.getViewBox().state["aspectLocked"]
    assert panel._plot.width() <= 400 * 1.35 + 1
    # The table of the export keeps the stored unit.
    assert panel.frame()["accel_lat_mps2"].abs().max() == pytest.approx(9.80665 * 1.2, rel=1e-3)


def test_channels_of_different_units_get_no_circles_and_the_whole_width(panel):
    lap = make_lap(columns=["speed_ms", "throttle"])
    panel.resize(900, 400)
    panel.show()

    panel.set_channels(["speed_ms", "throttle"])
    panel.set_laps([lap])

    assert panel.ring_radii() == []
    assert not panel._plot.getViewBox().state["aspectLocked"]
    assert panel._plot.maximumWidth() > 900
