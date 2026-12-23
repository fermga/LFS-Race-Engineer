"""Behaviour of the 360-degree radar at different overlay sizes."""

from __future__ import annotations

import math
import sys

import numpy as np
import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtGui import QImage

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.theme import OVERLAY_BAD, PROXIMITY_RED, PROXIMITY_YELLOW
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules.radar import RadarWindow
from lfs_telemetry.telemetry.radar import RadarModel
from tests.studio._live_fixtures import dispose, real_snapshot, show


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture()
def radar(qapp):
    source = LiveDataSource()
    win = show(RadarWindow(source))
    try:
        yield win, source
    finally:
        dispose(win)


def _car(x: float, y: float, heading: float = 0.0) -> dict:
    return {"x": x, "y": y, "d": math.hypot(x, y), "h": heading, "view": False}


def _pixels(win: RadarWindow, scale: float) -> np.ndarray:
    win.resize(*(round(n * scale) for n in win._default_size))
    image = win.render_to_image().convertToFormat(QImage.Format.Format_ARGB32)
    return (
        np.frombuffer(image.constBits(), dtype=np.uint32)
        .reshape(image.height(), image.width())
        .copy()
    )


@pytest.mark.parametrize("scale", [0.6, 1.0, 2.0])
def test_cars_at_the_rim_fit_in_all_four_directions_and_turn_with_heading(radar, scale):
    win, source = radar
    win.set_radar_scale(5)
    # Give all four bodies one colour, with no rings or lamps of that colour.
    win.set_thresholds(red_m=6, yellow_m=7, white_m=8)
    cars = [_car(0, 5), _car(0, -5, 180), _car(-5, 0, 45), _car(5, 0, -45)]
    source.feed(real_snapshot(cars=cars, traffic={}))
    pixels = _pixels(win, scale)
    size = pixels.shape[0]
    rows, cols = np.nonzero(pixels == PROXIMITY_RED.rgba())
    x, y = cols + 0.5 - size / 2, rows + 0.5 - size / 2
    front, back = -y > abs(x), y > abs(x)
    left, right = -x > abs(y), x > abs(y)
    # Each car retains its body area, clear of the outer strip for the lamps.
    areas = [mask.sum() for mask in (front, back, left, right)]
    assert min(areas) > 0.75 * max(areas)
    assert np.hypot(x, y).max() < 0.42 * size
    for mask in (front, back):
        assert np.ptp(y[mask]) > 1.5 * np.ptp(x[mask])
    # Positive headings turn left. In screen coordinates the nose then
    # points up and left, giving the painted body a positive slope.
    assert np.corrcoef(x[left], y[left])[0, 1] > 0.4
    assert np.corrcoef(x[right], y[right])[0, 1] < -0.4


@pytest.mark.parametrize("scale", [0.6, 1.0, 2.0])
def test_split_closing_lamp_and_solid_overlap_lamp_follow_the_cars(radar, scale):
    win, source = radar
    source.feed(real_snapshot(cars=[_car(-2, -7), _car(2, 1)], traffic={}))
    pixels = _pixels(win, scale)
    strip = round(pixels.shape[1] * 0.08)
    closing = (pixels[:, :strip] == PROXIMITY_YELLOW.rgba()).any(axis=1)
    alongside = (pixels[:, -strip:] == OVERLAY_BAD.rgba()).any(axis=1)
    # The number of lit segments distinguishes the warnings even without colour.
    assert np.count_nonzero(closing[1:] & ~closing[:-1]) == 2
    assert np.count_nonzero(alongside[1:] & ~alongside[:-1]) == 1
    assert np.flatnonzero(alongside).mean() < pixels.shape[0] / 2 < np.flatnonzero(closing).mean()


def test_changing_range_recomputes_zoom_from_the_current_snapshot(radar):
    win, source = radar
    source.feed(real_snapshot(cars=[_car(0, 9)], traffic={}))
    assert win.range_m() == 15
    win.set_radar_scale(60)
    assert win.range_m() == 20
    # At 9 m an inherited zoom would stay at 10 m until the car moved.
    win.set_radar_scale(30)
    assert win.range_m() == 15


def test_shared_radar_matches_the_overlay_across_zoom_resize_and_signal_loss(radar):
    win, source = radar
    model = RadarModel()
    for scale, distance in ((30, 7), (30, 9), (60, 9), (30, 9), (5, 2)):
        win.set_radar_scale(scale)
        snap = real_snapshot(
            cars=[dict(_car(-2.26, distance, 32), plid=5), _car(0, -21)],
            traffic={"ahead_plid": 5, "ahead_gap_m": 46.5, "behind_gap_m": 51.8},
        )
        source.feed(snap)
        for size in (220, 132, 440):
            win.resize(size, size)
            assert (win.range_m(), win._build_view()) == model.update(snap, scale, dial_px=size)
    source._lose_data()
    assert win.is_stale and (win.range_m(), win._build_view()) == model.update({}, 5)


def test_bad_car_fields_do_not_hide_a_valid_rival_or_leave_a_stale_side_warning(radar):
    win, source = radar
    source.feed(real_snapshot(cars=[_car(2, 1)]))
    assert win._build_view()[2]
    source.feed(real_snapshot(cars=[dict(_car(2, 1), y=math.nan), _car(-2, 2, math.inf)]))
    assert not win.is_stale and win._build_view()[1:3] == (True, False)
    assert not win.render_to_image().isNull()
