"""The layer with the pedals and the steering wheel.

What it shows comes from OutGauge and OutSim, and only for the car the capture
follows: without a reading a pedal is dashes and not a pedal nobody presses.
"""

from __future__ import annotations

import sys

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtGui import QColor, QImage

from lfs_telemetry import signs
from lfs_telemetry.studio import theme
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.widgets import _format as fmt
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules import ControlsWindow
from lfs_telemetry.studio.widgets.live_modules._glide import MOST_S
from lfs_telemetry.studio.widgets.live_modules.controls import _PEDAL_X, _WHEEL_X
from tests.studio._live_fixtures import (
    ManualClock,
    dispose,
    next_picture,
    real_snapshot,
    show,
)

SCALE = 4


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture()
def win(qapp):
    window = show(ControlsWindow(LiveDataSource(clock=ManualClock())))
    window.set_locked(True)
    yield window
    dispose(window)


def _feed(win, throttle=0.0, brake=0.0, clutch=0.0, steer=0.0):
    win._source.feed(
        real_snapshot(
            view_throttle=throttle, view_brake=brake, view_clutch=clutch, view_steer_deg=steer
        )
    )
    return win._build_view()


def _wait(win, seconds: float = MOST_S) -> None:
    """Let what moves go on for as long: by default, to its reading."""
    next_picture(win._source, win._source._clock, seconds)


def _picture(win) -> QImage:
    _wait(win)
    width, height = win._default_size
    win.resize(width * SCALE, height * SCALE)
    image = QImage(win.width(), win.height(), QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(0)
    win.render(image)
    return image


def _near(colour: QColor, other: QColor, within: int = 3) -> bool:
    return all(
        abs(a - b) <= within for a, b in zip(colour.getRgb()[:3], other.getRgb()[:3], strict=True)
    )


def test_what_it_reads(win):
    view = _feed(win, throttle=0.354, brake=0.82, steer=6.44)
    assert view[:3] == (("0", "82", "35"), "6.4", 1)
    # The drawing is of the reading, and not of the rounded figure.
    assert view[3] == pytest.approx((0.0, 0.82, 0.354), abs=0.005)
    assert view[4] == pytest.approx(6.44, abs=0.15)
    view = _feed(win, clutch=1.0, steer=-21.0)
    assert view[:3] == (("100", "0", "0"), "21.0", -1)
    assert view[3] == (1.0, 0.0, 0.0) and view[4] == pytest.approx(-21.0, abs=0.15)
    # An angle that reads as straight has no arrow, and never a "-0.0".
    assert _feed(win, steer=-0.04)[1:3] == ("0.0", 0)
    # The order of the pedals in the car.
    assert list(signs.PEDALS) == list(_PEDAL_X) == ["clutch", "brake", "throttle"]
    assert sorted(_PEDAL_X.values()) == list(_PEDAL_X.values())


@pytest.mark.parametrize("bad", [None, float("nan"), -0.01, 1.01, "x"])
def test_an_absent_or_impossible_pedal_is_not_a_released_one(win, bad):
    pedals, *_, levels, _turned = _feed(win, throttle=bad, brake=0.0)
    assert (pedals, levels) == (("0", "0", fmt.NO_VALUE), (0.0, 0.0, 0.0))
    assert fmt.format_pedal(bad) == fmt.NO_VALUE


@pytest.mark.parametrize("bad", [None, float("inf"), 181.0, -181.0])
def test_without_an_angle_the_wheel_says_nothing(win, bad):
    assert _feed(win, steer=bad)[1:] == (fmt.NO_VALUE, 0, (0.0, 0.0, 0.0), 0.0)


def test_each_pedal_fills_from_the_bottom_in_its_colour(win):
    _feed(win, clutch=0.3, brake=0.7, throttle=0.5)
    picture = _picture(win)
    k = 0.94 * SCALE
    for name, level in (("clutch", 0.3), ("brake", 0.7), ("throttle", 0.5)):

        def at(share: float, name=name) -> QColor:
            """The rubber at a *share* of its height, clear of the grooves and the outline."""
            y = 49.5 * SCALE + (0.5 - share) * signs.PEDAL_HEIGHT * k
            return picture.pixelColor(round(_PEDAL_X[name] * SCALE), round(y))

        assert _near(at(level - 0.05), theme.PEDAL_COLORS[name]), name
        assert _near(at(level + 0.05), theme.OVERLAY_INSET), name


def _mark(picture: QImage) -> tuple[float, float]:
    """The middle of the yellow mark, from the hub of the wheel."""
    left, right = round((_WHEEL_X - 30) * SCALE), round((_WHEEL_X + 30) * SCALE)
    spots = [
        (x, y)
        for x in range(left, right, 2)
        for y in range(round(20 * SCALE), round(80 * SCALE), 2)
        if _near(picture.pixelColor(x, y), theme.WHEEL_MARK_COLOR)
    ]
    assert spots
    return (
        sum(x for x, _ in spots) / len(spots) - _WHEEL_X * SCALE,
        sum(y for _, y in spots) / len(spots) - 49.5 * SCALE,
    )


def test_the_wheel_turns_to_the_side_the_car_does(win):
    _feed(win, steer=0.0)
    x, y = _mark(_picture(win))
    assert abs(x) < SCALE and y < -20 * SCALE
    _feed(win, steer=10.0)  # LFS: positive to the left
    x, y = _mark(_picture(win))
    assert x < -10 * SCALE and y < 0
    _feed(win, steer=-10.0)
    x, y = _mark(_picture(win))
    assert x > 10 * SCALE and y < 0


def test_the_drawn_wheel_never_passes_half_a_turn():
    assert signs.wheel_turn(0.0) == 0.0
    assert signs.wheel_turn(6.4) == pytest.approx(25.6)
    assert signs.wheel_turn(-6.4) == pytest.approx(-25.6)
    # On full lock it still says to which side.
    assert 90 < signs.wheel_turn(60.0) == -signs.wheel_turn(-60.0) < 180


def test_pedals_and_wheel_glide_to_each_reading_and_the_figures_do_not_wait(win):
    _feed(win, throttle=0.0, steer=0.0)
    _feed(win, throttle=1.0, steer=-10.0)
    seen = [win._shown_state[1]]
    for _ in range(4):
        _wait(win, MOST_S / 4)
        seen.append(win._shown_state[1])
    assert {view[:3] for view in seen} == {(("0", "0", "100"), "10.0", -1)}
    assert [view[3][2] for view in seen] == pytest.approx([0.0, 0.25, 0.5, 0.75, 1.0], abs=0.01)
    assert [view[4] for view in seen] == pytest.approx([0.0, -2.5, -5.0, -7.5, -10.0], abs=0.15)


def test_a_change_too_small_to_read_repaints_nothing(win):
    _feed(win, throttle=0.500, steer=2.01)
    revision = win.content_revision
    _feed(win, throttle=0.502, steer=2.04)
    assert win.content_revision == revision
    _feed(win, throttle=0.51, steer=2.04)
    assert win.content_revision == revision + 1
