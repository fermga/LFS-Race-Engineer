"""Behaviour of the 360-degree radar at different overlay sizes."""

from __future__ import annotations

import math
import sys

import numpy as np
import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtGui import QColor, QImage

from lfs_telemetry.signs import CAR_RADIUS, DIAL_GLASS, DIAL_LAMPS, RADAR_REACH
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.theme import (
    MAP_ARROW_COLORS,
    PROXIMITY_RED,
    PROXIMITY_WHITE,
    PROXIMITY_YELLOW,
)
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules.radar import RadarWindow
from lfs_telemetry.telemetry.map_markers import MAP_ARROW_HEX, MAP_PODIUM_HEX, map_roles
from lfs_telemetry.telemetry.radar import RadarModel, quantize_view
from tests.studio._live_fixtures import (
    ManualClock,
    dispose,
    next_picture,
    real_snapshot,
    show,
)


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture()
def radar(qapp):
    source = LiveDataSource(clock=ManualClock())
    win = show(RadarWindow(source))
    try:
        yield win, source
    finally:
        dispose(win)


def _car(x: float, y: float, heading: float = 0.0, plid: int | None = None, **more) -> dict:
    d = math.hypot(x, y)
    return {"x": x, "y": y, "d": d, "h": heading, "view": False, "plid": plid} | more


def _pixels(win: RadarWindow, scale: float = 1.0) -> np.ndarray:
    win.resize(*(round(n * scale) for n in win._default_size))
    image = win.render_to_image().convertToFormat(QImage.Format.Format_ARGB32)
    return (
        np.frombuffer(image.constBits(), dtype=np.uint32)
        .reshape(image.height(), image.width())
        .copy()
    )


def _painted(pixels: np.ndarray, colour: QColor) -> int:
    return np.count_nonzero(pixels == colour.rgba())


@pytest.mark.parametrize("scale", [0.6, 1.0, 2.0])
def test_cars_at_the_rim_fit_in_all_four_directions_and_turn_with_heading(radar, scale):
    win, source = radar
    win.set_radar_scale(5)
    win.set_thresholds(red_m=0.5, yellow_m=6, white_m=8)
    cars = [_car(0, 5), _car(0, -5, 180), _car(-5, 0, 45), _car(5, 0, -45)]
    source.feed(real_snapshot(cars=cars, traffic={}))
    pixels = _pixels(win, scale)
    size = pixels.shape[0]
    rows, cols = np.nonzero(pixels == MAP_ARROW_COLORS["unknown"].rgba())
    x, y = cols + 0.5 - size / 2, rows + 0.5 - size / 2
    front, back = -y > abs(x), y > abs(x)
    left, right = -x > abs(y), x > abs(y)
    # Each car is whole, inside the glass.
    areas = [mask.sum() for mask in (front, back, left, right)]
    assert min(areas) > 0.75 * max(areas)
    assert np.hypot(x, y).max() < DIAL_GLASS / win._default_size[0] * size

    # Each one points where it is told to, and positive headings turn left: its
    # nose is there, and at the other end there is a notch.
    px = size / win._default_size[0]
    for car in cars:
        across, down = (RADAR_REACH * metres / 5 for metres in (car["x"], -car["y"]))
        heading = math.radians(car["h"])
        nose, notch = (
            pixels[
                int(size / 2 + px * (down - way * CAR_RADIUS * math.cos(heading))),
                int(size / 2 + px * (across - way * CAR_RADIUS * math.sin(heading))),
            ]
            & 0xFF
            for way in (0.5, -0.7)
        )
        assert nose > 2 * notch, car


@pytest.mark.parametrize("scale", [0.6, 1.0, 2.0])
@pytest.mark.parametrize("opacity_pct", [0, 85])
@pytest.mark.parametrize(
    ("cars", "lit"),
    [
        ([_car(-6, -7)], (False, False)),  # inside the yellow ring only
        ([_car(2.5, 1)], (False, True)),
        ([_car(-2.5, -1)], (True, False)),
        ([_car(-2.5, -1), _car(2.6, 2)], (True, True)),
        ([_car(0.3, 3.9)], (True, True)),
    ],
)
def test_the_lamp_beside_the_glass_is_lit_for_the_cars_of_its_side(
    radar, cars, lit, scale, opacity_pct
):
    win, source = radar
    win.set_opacity_pct(opacity_pct)
    source.feed(real_snapshot(cars=cars, traffic={}))
    pixels = _pixels(win, scale)
    middle = pixels.shape[0] // 2
    aside = round(DIAL_LAMPS / win._default_size[0] * pixels.shape[0])
    found = tuple(pixels[middle, middle + side * aside] == PROXIMITY_RED.rgba() for side in (-1, 1))
    assert found == lit
    # One steady colour, with nothing beside a car that is only close.
    glass = round(DIAL_GLASS / win._default_size[0] * pixels.shape[0])
    for strip in (pixels[:, : middle - glass], pixels[:, middle + glass + 1 :]):
        assert not _painted(strip, PROXIMITY_YELLOW)


def test_a_car_keeps_its_colour_of_the_map_however_near_it_is(radar):
    win, source = radar
    win.set_thresholds(red_m=2, yellow_m=5, white_m=12)
    snap = real_snapshot()
    # The observed car, the last row, is sixth in the race.
    for row, pos in zip(snap["standings"], (1, 2, 3, 4, 5, 7, 8, 9, 10, 11, 6), strict=True):
        row.update(pos=pos, laps_vs_view={4: 1, 11: -1}.get(pos, 0))
    roles = map_roles(snap)
    assert set(roles.values()) == {*MAP_ARROW_HEX, *MAP_PODIUM_HEX} - {"unknown"}
    for row in snap["standings"]:
        plid = row["plid"]
        if plid == snap["view_plid"]:
            continue
        own_colour = MAP_ARROW_COLORS[roles[plid]]
        # 7.1, 4 and 1.9 m from our centre to its body: beyond the rings, and in each of them.
        for x in (-8.0, -4.9, -2.8):
            source.feed(dict(snap, cars=[_car(x, 0, plid=plid)], traffic={}))
            glass = _pixels(win)[40:156, 40:156]
            assert _painted(glass, own_colour) > 40, (roles[plid], x)
            assert not _painted(glass, PROXIMITY_YELLOW) and not _painted(glass, PROXIMITY_RED)
            assert _painted(glass, MAP_ARROW_COLORS["own"]) > 40, "our car is green, as there"


def test_outside_a_race_nobody_is_ahead_and_the_cars_have_the_neutral_colour(radar):
    win, source = radar
    snap = real_snapshot(cars=[_car(-8, 0, plid=2)], traffic={}, session_mode="practice")
    source.feed(snap)
    pixels = _pixels(win)
    assert _painted(pixels, MAP_ARROW_COLORS["unknown"]) > 40
    assert not _painted(pixels, MAP_ARROW_COLORS["gold"])


def test_the_rings_are_guides_and_paint_no_car(radar):
    win, source = radar
    source.feed(real_snapshot(cars=[_car(-8, 0, plid=2)], traffic={}))
    seen = []
    for yellow_m, white_m in ((5, 6), (5, 12), (9, 12)):
        win.set_thresholds(red_m=2, yellow_m=yellow_m, white_m=white_m)
        glass = _pixels(win)[60:136, 40:90]
        assert not _painted(glass, PROXIMITY_WHITE) and not _painted(glass, PROXIMITY_YELLOW)
        seen.append(_painted(glass, MAP_ARROW_COLORS["gold"]))
    assert seen[0] > 40 and len(set(seen)) == 1


def test_changing_range_recomputes_zoom_from_the_current_snapshot(radar):
    win, source = radar
    source.feed(real_snapshot(cars=[_car(0, 9)], traffic={}))
    seen = []
    # At 9 m an inherited zoom would stay at 10 m until the car moved.
    for scale_m in (30, 60, 30):
        win.set_radar_scale(scale_m)
        win.render_to_image()
        seen.append(win.range_m())
    assert seen == [15, 20, 15]


def test_changing_the_red_ring_lights_the_lamps_without_a_new_snapshot(radar):
    win, source = radar
    source.feed(real_snapshot(cars=[_car(4, 0)], traffic={}))
    seen = []
    for red in (2.0, 3.5, 2.0):
        win.set_thresholds(red_m=red, yellow_m=5, white_m=12)
        seen.append(win._build_view()[-1])
    assert seen == [(False, False), (False, True), (False, False)]


def test_shared_radar_matches_the_overlay_across_zoom_resize_and_signal_loss(radar):
    win, source = radar
    model = RadarModel()
    win.set_thresholds(red_m=3, yellow_m=5, white_m=12)
    for scale, distance in ((30, 7), (30, 9), (60, 9), (30, 9), (5, 2)):
        win.set_radar_scale(scale)
        snap = real_snapshot(
            cars=[_car(-2.26, distance, 32, plid=5), _car(0, -21)],
            traffic={"ahead_plid": 5, "ahead_gap_m": 46.5, "behind_gap_m": 51.8},
        )
        source.feed(snap)
        for size in (196, 118, 392):
            win.resize(size, size)
            model.read(snap, map_roles(snap))
            reach, view = model.view(scale, 3)
            assert win._build_view() == quantize_view(view, reach / size)
            assert win.range_m() == reach
    source._lose_data()
    model.read({})
    assert win.is_stale and (win._build_view(), win.range_m()) == model.view(5)[::-1]


def test_between_two_snapshots_the_cars_go_on_and_light_the_lamp(radar):
    win, source = radar
    clock = source._clock
    # From half a length behind, 6 m/s faster than us. InSim's places are already old.
    coming = _car(-2.6, -6.0, plid=2, vx=0.0, vy=6.0, w=0.0)
    source.feed(real_snapshot(cars=[coming], traffic={}, cars_age_s=0.05))
    seen = []
    for _picture in range(9):
        seen.append(win._shown_state[1])
        next_picture(source, clock, 0.025)
    ahead = [cars[0][1] for cars, *_rest in seen]
    assert ahead == pytest.approx([-5.7 + 0.15 * n for n in range(9)], abs=0.03)
    # When its nose gets to the red ring: it is even with us at 2.1 m behind.
    assert [lamps for *_rest, lamps in seen] == [
        (-6.0 + 0.3 + 0.15 * n > -3.2, False) for n in range(9)
    ]


def test_with_every_car_where_it_was_the_radar_is_not_painted_again(radar):
    win, source = radar
    source.feed(real_snapshot(cars=[_car(-2.6, -6.0, vx=0.0, vy=0.0, w=0.0)], traffic={}))
    assert not source._beat.is_running
    source.feed(real_snapshot(cars=[_car(-2.6, -6.0, vx=0.0, vy=0.4, w=0.0)], traffic={}))
    assert source._beat.is_running
    revision = win.content_revision
    for _picture in range(4):  # 2.7 cm in all: under half a pixel of the dial
        next_picture(source, source._clock)
    assert win.content_revision <= revision + 1


def test_bad_car_fields_do_not_hide_a_valid_rival_or_leave_a_stale_lamp(radar):
    win, source = radar
    source.feed(real_snapshot(cars=[_car(2, 1)]))
    assert win._build_view()[-1] == (False, True)
    source.feed(real_snapshot(cars=[dict(_car(2, 1), y=math.nan), _car(-2, 2, math.inf)]))
    assert not win.is_stale and win._build_view()[-1] == (True, False)
    assert not win.render_to_image().isNull()
