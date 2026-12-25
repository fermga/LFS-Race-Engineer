"""The shift lights of the overlay: a row of fifteen lamps, and two that flash at its end.

Pinned here:

* each lamp comes on at its share of the red line, in the colour of its place;
* the two orange ones flash from where the red of the rev counter starts, lit first;
* at the red line the fifteen turn blue;
* only a window on screen runs a timer, and only while its lamps flash;
* without a reading every lamp is out.
"""

from __future__ import annotations

import sys

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry.studio import theme
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.widgets._format import NO_VALUE
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules import RpmWindow
from tests.studio._live_fixtures import ManualClock, dispose, go_stale, real_snapshot, show

GREEN, RED, BLUE = theme.SHIFT_LIGHTS
FULL = [GREEN] * 5 + [RED] * 5 + [BLUE] * 5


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
def win(source):
    """Red line at 8000 rpm: yellow from 6720 on the rev counter, and red from 7600."""
    window = RpmWindow(source)
    window._clock = ManualClock()
    yield window
    dispose(window)


def _revs(rpm: object) -> dict:
    return real_snapshot(view_rpm=rpm)


def _lamps(window) -> list:
    """The colour each of the seventeen lamps is lit in, ``None`` for a dark one."""
    img = window.render_to_image()
    unit = window.width() / 260
    pitch = (244 - 6 - 5) / 17  # of the strip, without its ends and the gap before the last two
    seen = []
    for n in range(17):
        middle = 11 + pitch * (n + 0.5) + (5 if n >= 15 else 0)
        lens = img.pixelColor(int(middle * unit), int(23.6 * unit))  # under its shine
        lit = [
            colour
            for colour in (*theme.SHIFT_LIGHTS, theme.LAMP_ORANGE)
            if max(abs(a - b) for a, b in zip(lens.getRgb(), colour.getRgb(), strict=True)) < 12
        ]
        assert lit or max(lens.getRgb()[:3]) < 110
        seen.append(lit[0] if lit else None)
    return seen


@pytest.mark.parametrize("scale", [0.6, 1.0, 2.0])
@pytest.mark.parametrize(
    ("rpm", "row", "end"),
    [
        (900, [], False),
        (4799, [], False),
        (4800, [GREEN], False),
        (5759, FULL[:5], False),
        (5760, FULL[:6], False),
        (6719, FULL[:10], False),
        (6720, FULL[:11], False),
        (7599, FULL, False),
        (7600, FULL, True),
        (7999, FULL, True),
        (8000, [BLUE] * 15, True),
        (9100, [BLUE] * 15, True),
    ],
)
def test_the_lamps_light_up_in_the_colour_of_their_place(source, win, scale, rpm, row, end):
    win.resize(round(260 * scale), round(84 * scale))
    source.feed(_revs(rpm))
    last = theme.LAMP_ORANGE if end else None
    assert _lamps(win) == row + [None] * (15 - len(row)) + [last, last]


def test_the_figure_stays_white_whatever_the_lamps_say(source, win):
    """It turned yellow and red with the bar. The colour is in the lamps now."""
    shades = {}
    win._draw_text = lambda _p, _box, _flags, text, _font, colour: shades.update({text: colour})
    for rpm in (900, 5000, 6800, 7700, 8100):
        source.feed(_revs(rpm))
        win.render_to_image()
    unit = shades.pop("rpm")
    assert unit == theme.OVERLAY_CAPTION
    assert shades == dict.fromkeys(("900", "5000", "6800", "7700", "8100"), theme.OVERLAY_TEXT)


def test_the_two_at_the_end_flash_four_times_a_second_and_are_lit_first(source, win):
    source.feed(_revs(7650))
    beat = ""
    for _sixteenth in range(16):
        win.render_to_image()
        text, row, end = win._build_view()
        assert (text, row) == ("7600", 15), "the rest of the picture does not flash"
        beat += "#" if end else "."
        win._clock.now += 1 / 16
    assert beat == "##..##..##..##.."


def test_the_next_gear_is_warned_of_at_once(source, win):
    """The revs may be near the red line for a tenth of a second: no time to wait for a beat."""
    source.feed(_revs(7650))
    assert _lamps(win)[15] == theme.LAMP_ORANGE
    win._clock.now += 0.15
    assert _lamps(win)[15] is None, "the dark half of the beat"
    source.feed(_revs(5300))
    assert win.render_to_image() and win._build_view() == ("5300", 3, False)
    source.feed(_revs(7650))
    assert _lamps(win)[15] == theme.LAMP_ORANGE


def test_only_a_window_on_screen_keeps_the_beat_and_only_while_it_flashes(source, win):
    show(win)
    source.feed(_revs(7500))
    assert not win._beat.isActive()
    source.feed(_revs(7700))
    assert win._beat.isActive()

    drawn = win.content_revision
    win._beat.timeout.emit()
    assert win.content_revision == drawn, "nothing to repaint within one half of the beat"
    win._clock.now += 0.13
    win._beat.timeout.emit()
    assert win.content_revision == drawn + 1
    assert win._shown_state == (False, ("7700", 15, False)), "between two snapshots"

    win.hide()
    assert not win._beat.isActive()
    source.feed(_revs(7700))
    assert not win._beat.isActive(), "a hidden window does not follow the source"
    show(win)
    source.feed(_revs(7700))
    assert win._beat.isActive()
    source.feed(_revs(5300))
    assert not win._beat.isActive()


def test_in_vr_the_lamps_flash_without_a_window_on_the_desktop(source, win):
    source.feed(_revs(7700))
    lit = win.render_to_image()
    win._clock.now += 0.13
    dark = win.render_to_image()
    win._clock.now += 0.13
    assert win.render_to_image() == lit != dark
    assert not win._beat.isActive()


@pytest.mark.parametrize("rpm", [None, float("nan"), float("inf"), True, "?"])
def test_without_a_reading_every_lamp_is_out(source, win, rpm):
    source.feed(_revs(7700))
    assert win.render_to_image() and win._build_view() == ("7700", 15, True)
    source.feed(_revs(rpm))
    assert win.render_to_image() and win._build_view() == (NO_VALUE, 0, False)


def test_the_lamps_go_out_when_the_capture_stops(source, win, clock):
    show(win)
    source.feed(_revs(7700))
    go_stale(source, clock)
    assert win.is_stale and not win._beat.isActive()
    assert win._build_view() == (NO_VALUE, 0, False)


def test_a_new_red_line_moves_the_lamps_and_the_flash(source, win):
    show(win)
    source.feed(_revs(7000))
    assert win._build_view() == ("7000", 12, False)
    win.set_rpm_redline(7300)
    assert win._build_view() == ("7000", 15, True) and win._beat.isActive()
    win.set_rpm_redline(7000)
    assert win._build_view() == ("7000", 16, True)
    win.set_rpm_redline(20_000)
    assert win._build_view() == ("7000", 0, False) and not win._beat.isActive()
