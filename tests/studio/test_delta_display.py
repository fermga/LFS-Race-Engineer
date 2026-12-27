"""This lap against the best one, in time and in speed: lamps, and dials with a needle.

Pinned here:

* less is on the left and more on the right, and the colour says which is the gain;
* nothing is lit, and the needle is upright, while there is no difference;
* the smallest difference that is written shows, and one past the scale stays at its end;
* the time is the one of the session panel, and only the speed is smoothed.
"""

from __future__ import annotations

import sys

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import QRectF

from lfs_telemetry.signs import DELTA_LAMP_LEAST, DELTA_LAMPS
from lfs_telemetry.studio import theme
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.widgets._format import MINUS, NO_VALUE
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules import (
    DeltaDialWindow,
    DeltaLightsWindow,
    SpeedDeltaDialWindow,
    SpeedDeltaLightsWindow,
)
from lfs_telemetry.studio.widgets.live_modules._glide import MOST_S
from lfs_telemetry.studio.widgets.live_modules.session import build_session_view
from tests.studio._live_fixtures import ManualClock, dispose, next_picture, show

GREEN, RED = theme.SHIFT_LIGHTS[:2]
TIME = (DeltaLightsWindow, DeltaDialWindow)
SPEED = (SpeedDeltaLightsWindow, SpeedDeltaDialWindow)


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture()
def clock():
    return ManualClock()


@pytest.fixture()
def source(qapp, clock):
    return LiveDataSource(clock=clock)


@pytest.fixture()
def make(source):
    made = []

    def build(cls):
        made.append(cls(source))
        return made[-1]

    yield build
    dispose(*made)


def _time(ms: object) -> dict:
    return {"delta_vs_best_ms": ms}


def _speed(kmh: object) -> dict:
    return {"speed_delta_kmh_vs_best": kmh}


def _read(win, snap: dict) -> tuple:
    """What a hidden layer says of a new snapshot: it takes it for its picture."""
    win._source.feed(snap)
    win.render_to_image()
    return win._build_view()


def _rgb(colour) -> tuple[int, int, int]:
    return colour.getRgb()[:3]


def _lamps(win) -> list:
    """The colour of each lamp, from left to right: ``None`` for a dark one."""
    img = win.render_to_image()
    strip = win._strip()
    seen = []
    for side, places in ((-1, reversed(range(DELTA_LAMPS))), (1, range(DELTA_LAMPS))):
        for n in places:
            at = (win._lamp_x(strip, side, n), strip.center().y() + win._px(2.6))
            lens = _rgb(img.pixelColor(int(at[0]), int(at[1])))
            lit = [
                colour
                for colour in (GREEN, RED)
                if max(abs(a - b) for a, b in zip(lens, _rgb(colour), strict=True)) < 12
            ]
            seen.append(lit[0] if lit else None)
    return seen


# ---------------------------------------------------------------------------
# The reading
# ---------------------------------------------------------------------------


def test_close_laps_show_even_one_millisecond_and_reverse_without_lag(source, make):
    lights, dial = (make(cls) for cls in TIME)
    for win in (lights, dial):
        win.set_full_scale_ms(10_000)
    for ms, text, gain in (
        (24, "+0.024", False),
        (-1, MINUS + "0.001", True),
        (1, "+0.001", False),
        (0, "+0.000", None),
        (None, NO_VALUE, None),
    ):
        session = build_session_view(_time(ms))
        assert (session.delta, session.delta_gain) == (text, gain)
        lit = 0.0 if gain is None else DELTA_LAMP_LEAST * (-1 if gain else 1)
        assert _read(lights, _time(ms)) == (text, gain, lit)
        figure, place, stage = _read(dial, _time(ms))
        assert (figure, stage) == (text, {None: 0, True: 1, False: 2}[gain])
        # A thousandth is less than half a pixel of the needle, but it is written.
        assert place == (None if ms is None else 0.5)


@pytest.mark.parametrize("cls", SPEED)
def test_the_speed_follows_the_trend_and_starts_at_the_first_reading(source, make, cls):
    win = make(cls)
    # Out of the lap there is none, and the next one does not start from the last.
    readings = (8, -8, -8, None, -8)
    figures = [_read(win, _speed(kmh))[0] for kmh in readings]
    assert figures == ["+8", "+4", "+1", NO_VALUE, MINUS + "8"]


@pytest.mark.parametrize("cls", [*TIME, *SPEED])
def test_a_difference_that_reads_as_zero_is_none_at_all(make, cls):
    view = _read(make(cls), _time(-0.3) | _speed(0.4))
    text = "+0.000" if cls in TIME else "+0"
    assert view == ((text, None, 0.0) if cls in (TIME[0], SPEED[0]) else (text, 0.5, 0))


# ---------------------------------------------------------------------------
# The lamps
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("scale", [0.6, 1.0, 2.0])
@pytest.mark.parametrize("sign", [-1, 1])
@pytest.mark.parametrize(
    ("share", "lit"), [(0.0, 0), (0.125, 1), (0.5, 4), (0.875, 7), (1.0, 8), (3.7, 8)]
)
def test_the_lamps_light_from_the_middle_to_the_side_of_the_sign(
    source, make, scale, sign, share, lit
):
    source.feed(_time(sign * share * 1500) | _speed(sign * share * 20))
    for cls, less, more in ((DeltaLightsWindow, GREEN, RED), (SpeedDeltaLightsWindow, RED, GREEN)):
        win = make(cls)
        if cls is DeltaLightsWindow:
            win.set_full_scale_ms(1500)
        win.resize(round(win.width() * scale), round(win.height() * scale))
        dark, row = [None] * (DELTA_LAMPS - lit), [less if sign < 0 else more] * lit
        off = [None] * DELTA_LAMPS
        assert _lamps(win) == (dark + row + off if sign < 0 else off + row + dark)
        # The number goes on where the lamps end.
        assert win._build_view()[0].lstrip("+" + MINUS) == (
            f"{share * 1.5:.3f}" if cls is DeltaLightsWindow else f"{share * 20:.0f}"
        )


def test_the_last_lamp_shines_in_part_so_that_the_row_does_not_jump(make):
    win = make(DeltaLightsWindow)
    win.set_full_scale_ms(800)  # 100 ms for each lamp
    shine = []
    for ms in (200, 210, 230, 250, 280, 300):
        assert _read(win, _time(ms))[2] == pytest.approx(ms / 100)
        img, strip = win.render_to_image(), win._strip()
        x, y = win._lamp_x(strip, 1, 2), strip.center().y() + win._px(2.6)
        shine.append(img.pixelColor(int(x), int(y)).red())
    assert shine == sorted(shine) and len(set(shine)) == len(shine)
    assert shine[0] < 80 and shine[-1] > 240


def test_the_row_fills_up_between_two_readings(source, clock, make):
    win = make(DeltaLightsWindow)  # 250 ms for each lamp
    show(win)
    source.feed(_time(-500))
    source.feed(_time(500))
    rows = [win._shown_state[1]]
    for _ in range(4):
        next_picture(source, clock, MOST_S / 4)
        rows.append(win._shown_state[1])
    assert [lit for _text, _gain, lit in rows] == pytest.approx([-2, -1, 0, 1, 2], abs=0.051)
    assert {row[:2] for row in rows} == {("+0.500", False)}, "the figure does not wait for them"


@pytest.mark.parametrize("cls", [DeltaLightsWindow, SpeedDeltaLightsWindow])
def test_the_figure_has_the_colour_of_the_lamps(make, cls):
    win, shades = make(cls), {}
    win._draw_text = lambda _p, _box, _flags, text, _font, colour: shades.update({text: colour})
    for value in (-6, None, 0, None, 6):
        _read(win, _time(value and value * 100) | _speed(value))
    less, zero, more = (
        (MINUS + "0.600", "+0.000", "+0.600")
        if cls is DeltaLightsWindow
        else (MINUS + "6", "+0", "+6")
    )
    gain, loss = (less, more) if cls is DeltaLightsWindow else (more, less)
    assert (shades[gain], shades[loss]) == (theme.OVERLAY_GOOD, theme.OVERLAY_BAD)
    assert shades[zero] == theme.OVERLAY_TEXT


# ---------------------------------------------------------------------------
# The dials
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("sign", [-1, 1])
def test_the_needle_leans_to_the_side_of_the_sign_and_waits_at_the_end(source, make, sign):
    end = 0.5 + sign / 2
    for cls, full, figure in ((DeltaDialWindow, 2000, "5.200"), (SpeedDeltaDialWindow, 20, "52")):
        for share, place in ((0.0, 0.5), (0.5, 0.5 + sign / 4), (1.0, end), (2.6, end)):
            source.feed(_time(sign * share * full) | _speed(sign * share * full))
            win = make(cls)
            img = win.render_to_image()
            text, needle, _stage = win._build_view()
            assert needle == pytest.approx(place, abs=0.003)
            spot = win._point(needle, 45.0)
            assert img.pixelColor(int(spot.x()), int(spot.y())) == theme.OVERLAY_NEEDLE
        assert text.lstrip("+" + MINUS) == figure


def test_the_scale_is_level_and_its_arcs_have_the_colour_of_a_gain_and_of_a_loss(make):
    good, bad = theme.OVERLAY_GOOD, theme.OVERLAY_BAD
    for cls, end, less, more in (
        (DeltaDialWindow, 1.5, good, bad),
        (SpeedDeltaDialWindow, 20.0, bad, good),
    ):
        win = make(cls)
        if cls is DeltaDialWindow:
            win.set_full_scale_ms(1500)
        drawn = []
        draw = win._draw_text

        def observe(p, box, flags, text, font, colour, *, original=draw, seen=drawn):
            seen.append((text, box.center()))
            original(p, box, flags, text, font, colour)

        win._draw_text = observe
        _read(win, _time(0) | _speed(0))
        img = win.render_to_image()
        numbers = [text for text, _ in drawn if not text.startswith("+") and text != win.UNIT]
        assert numbers == [f"{end * n / 2:g}" for n in (2, 1, 0, 1, 2)]
        spots = [spot for text, spot in drawn if text in numbers]
        middle = win._middle().x()
        for left, right in zip(spots[:2], reversed(spots[3:]), strict=True):
            assert middle - left.x() == pytest.approx(right.x() - middle)
            assert left.y() == pytest.approx(right.y()) and left.x() < middle
        assert spots[2].x() == pytest.approx(middle)
        for share, colour in ((0.2, less), (0.4, less), (0.6, more), (0.8, more)):
            arc = win._point(share, 90.5)
            assert img.pixelColor(int(arc.x()), int(arc.y())) == colour


@pytest.mark.parametrize("cls", [DeltaDialWindow, SpeedDeltaDialWindow])
def test_without_a_reading_the_needle_is_not_drawn(make, cls):
    """Upright it would say that the two laps are level."""
    win = make(cls)
    counts = []
    for value in (None, 0):
        _read(win, _time(value) | _speed(value))
        img = win.render_to_image()
        needle = win._point(0.5, 45.0).toPoint()
        counts.append(img.pixelColor(needle) == theme.OVERLAY_NEEDLE)
    assert counts == [False, True]


@pytest.mark.parametrize("cls", [DeltaDialWindow, SpeedDeltaDialWindow])
def test_the_needle_hides_no_number_and_stays_clear_of_the_figure(make, cls):
    win = make(cls)
    zero = win._point(0.5, 66.0)
    number = QRectF(zero.x() - 8, zero.y() - 8, 16, 16).toAlignedRect()

    def ink(value: float) -> int:
        _read(win, {})
        _read(win, _time(value * 100) | _speed(value))
        img = win.render_to_image()
        return sum(
            img.pixelColor(x, y) == theme.OVERLAY_TEXT
            for x in range(number.left(), number.right() + 1)
            for y in range(number.top(), number.bottom() + 1)
        )

    assert ink(0) == ink(-15) > 8
    # It starts away from the middle, where the figure is.
    middle = win._middle()
    assert win._point(0.5, win.NEEDLE_FROM).y() < middle.y() - win._px(12.0)


def test_the_needle_of_a_difference_glides_and_a_new_scale_moves_it_at_once(source, clock, make):
    win = make(DeltaDialWindow)
    show(win)
    source.feed(_time(0))
    source.feed(_time(1000))
    assert win._shown_state[1][:2] == ("+1.000", 0.5)
    next_picture(source, clock, MOST_S / 2)
    assert win._shown_state[1][1] == pytest.approx(0.625, abs=0.003)
    win.set_full_scale_ms(1000)
    spot = win._point(1.0, 45.0)
    assert win.grab().toImage().pixelColor(int(spot.x()), int(spot.y())) == theme.OVERLAY_NEEDLE


@pytest.mark.parametrize("cls", TIME)
def test_a_new_scale_redraws_the_reading_that_is_shown(make, cls):
    win = make(cls)
    _read(win, _time(500))
    before = win.render_to_image()
    win.set_full_scale_ms(500)
    assert win.render_to_image() != before
    lit_or_place = win._build_view()[-1 if cls is DeltaLightsWindow else 1]
    full = DELTA_LAMPS if cls is DeltaLightsWindow else 1.0
    assert lit_or_place == pytest.approx(full, abs=0.003)
    win.set_full_scale_ms(1)  # never so small that a thousandth fills it
    assert win._full_scale == 100
