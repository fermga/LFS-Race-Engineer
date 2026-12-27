"""The shift lights of the overlay: a row of fifteen lamps, and two that flash at its end.

Pinned here:

* each lamp comes on at its share of the rev limit, in the colour of its place;
* the two orange ones flash from where the red of the rev counter starts, lit first;
* at the limit the fifteen turn blue;
* on screen they follow the revs that are told between two snapshots;
* only a window on screen asks for pictures, and only while there are revs;
* without a reading every lamp is out;
* the limit is set by hand, and the row says when it is too high for the car: LFS lit
  its own shift lamp and not one of the row was lit.
"""

from __future__ import annotations

import sys

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry.studio import theme
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.widgets._format import NO_VALUE
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules import RpmWindow, inputs
from lfs_telemetry.telemetry.car_alerts import shift_lamp_on
from tests.studio._live_fixtures import (
    ManualClock,
    dispose,
    go_stale,
    next_picture,
    real_snapshot,
    show,
)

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
    """Limit at 8000 rpm: yellow from 6720 on the rev counter, and red from 7600."""
    window = RpmWindow(source)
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


def test_the_two_at_the_end_flash_four_times_a_second_and_are_lit_first(source, clock, win):
    source.feed(_revs(7650))
    beat = ""
    for _sixteenth in range(16):
        win.render_to_image()
        text, row, end, _too_high = win._build_view()
        assert (text, row) == ("7600", 15), "the rest of the picture does not flash"
        beat += "#" if end else "."
        clock.now += 1 / 16
    assert beat == "##..##..##..##.."


def test_the_next_gear_is_warned_of_at_once(source, clock, win):
    """The revs may be near the limit for a tenth of a second: no time to wait for a beat."""
    source.feed(_revs(7650))
    assert _lamps(win)[15] == theme.LAMP_ORANGE
    clock.now += 0.15
    assert _lamps(win)[15] is None, "the dark half of the beat"
    source.feed(_revs(5300))
    assert win.render_to_image() and win._build_view() == ("5300", 3, False, False)
    source.feed(_revs(7650))
    assert _lamps(win)[15] == theme.LAMP_ORANGE


def test_between_two_snapshots_they_flash_and_follow_the_revs(source, clock, win):
    show(win)
    source.feed(_revs(7700))
    drawn = win.content_revision
    next_picture(source, clock)
    assert win.content_revision == drawn, "nothing to repaint within one half of the beat"
    next_picture(source, clock, 0.12)
    assert win.content_revision == drawn + 1
    assert win._shown_state == (False, ("7700", 15, False, False))
    # LFS tells the revs a hundred times a second. The figure waits: nobody
    # can read one that changes so often.
    for rpm, lit in ((6000, 7), (6600, 10), (8100, 16)):
        source._car = {"view_rpm": rpm}
        next_picture(source, clock)
        assert win._shown_state[1][:2] == ("7700", lit)


def test_only_a_window_on_screen_asks_for_pictures_and_only_with_revs(source, win):
    source.feed(_revs(7700))
    assert not source._beat.is_running, "a hidden window does not follow the source"
    show(win)
    source.feed(_revs(7700))
    assert source._beat.is_running
    win.hide()
    assert not source._beat.is_running
    show(win)
    source.feed(_revs(900))
    assert source._beat.is_running
    source.feed(_revs(None))
    assert not source._beat.is_running


def test_in_vr_the_lamps_flash_without_a_window_on_the_desktop(source, clock, win):
    source.feed(_revs(7700))
    lit = win.render_to_image()
    clock.now += 0.13
    dark = win.render_to_image()
    clock.now += 0.13
    assert win.render_to_image() == lit != dark
    assert not source._beat.is_running


@pytest.mark.parametrize("rpm", [None, float("nan"), float("inf"), True, "?"])
def test_without_a_reading_every_lamp_is_out(source, win, rpm):
    source.feed(_revs(7700))
    assert win.render_to_image() and win._build_view() == ("7700", 15, True, False)
    source.feed(_revs(rpm))
    assert win.render_to_image() and win._build_view() == (NO_VALUE, 0, False, False)


def test_the_lamps_go_out_when_the_capture_stops(source, win, clock):
    show(win)
    source.feed(_revs(7700))
    go_stale(source, clock)
    assert win.is_stale and not source._beat.is_running
    assert win._build_view() == (NO_VALUE, 0, False, False)


def test_a_new_red_line_moves_the_lamps_and_the_flash(source, win):
    show(win)
    source.feed(_revs(7000))
    assert win._build_view() == ("7000", 12, False, False)
    win.set_rev_limit(7300)
    assert win._build_view() == ("7000", 15, True, False)
    win.set_rev_limit(7000)
    assert win._build_view() == ("7000", 16, True, False)
    win.set_rev_limit(20_000)
    assert win._build_view() == ("7000", 0, False, False)


# ---- The limit is set by hand: the row says when it is too high for the car ----


def _notice() -> str:
    """What the row says, in the language of the moment."""
    return tr("Lower the rev limit in Studio")


@pytest.fixture()
def on_screen(win):
    """A hidden window does not take the snapshots."""
    show(win)


def _driven(rpm: object, lamp: object, car: object = "FBM", **changes) -> dict:
    """The driver's own car, with the lights LFS has on its dashboard: 1 is the shift lamp."""
    told = {
        "view_rpm": rpm,
        "view_show_lights": int(lamp) if isinstance(lamp, bool) else lamp,
        "view_local_driver": True,
        "view_car_id": car,
    }
    return real_snapshot(**told | changes)


def _painted(window, monkeypatch) -> tuple[list, dict]:
    """(the lamps of the row that was painted, every text with its colour)."""
    rows, texts = [], {}
    row = inputs.paint_row
    monkeypatch.setattr(
        inputs,
        "paint_row",
        lambda p, strip, unit, lamps: rows.append(lamps) or row(p, strip, unit, lamps),
    )
    window._draw_text = lambda _p, _box, _flags, text, _font, colour: texts.update({text: colour})
    assert window.render_to_image()
    assert len(rows) == 1
    return rows[0], texts


@pytest.mark.parametrize(
    ("bits", "lit"),
    [(1, True), (9, True), (0xFFFF_FFFF, True), (0, False), (8, False), (0xFFFF_FFFE, False)],
)
def test_the_shift_lamp_of_lfs_is_the_first_bit_of_its_lights(bits, lit):
    assert shift_lamp_on(bits) is lit


@pytest.mark.parametrize("bits", [None, True, False, -1, 2**32, 1.0, "1"])
def test_what_is_not_the_lights_of_lfs_says_nothing_of_its_shift_lamp(bits):
    assert shift_lamp_on(bits) is None


@pytest.mark.usefixtures("on_screen")
def test_the_row_says_that_the_limit_is_too_high_when_lfs_lights_its_lamp_and_all_is_dark(
    source, win, monkeypatch
):
    """Fifteen thousand two hundred for a car that changes up at nine thousand one hundred."""
    win.set_rev_limit(15_200)
    source.feed(_driven(9100, lamp=True))
    assert win._build_view() == ("9100", 0, False, True)
    lamps, texts = _painted(win, monkeypatch)
    assert lamps == [], "the notice is where the lamps would be"
    assert texts == {
        _notice(): theme.OVERLAY_CAUTION,
        "9100": theme.OVERLAY_TEXT,
        "rpm": theme.OVERLAY_CAPTION,
    }


@pytest.mark.usefixtures("on_screen")
@pytest.mark.parametrize(
    ("rpm", "limit", "lit"), [(9100, 15_000, 1), (9000, 15_000, 1), (9100, 9500, 15)]
)
def test_with_one_lamp_lit_the_limit_is_not_too_high(source, win, monkeypatch, rpm, limit, lit):
    """Sixty per cent of the limit is the first lamp: with it lit, the row is not dark."""
    win.set_rev_limit(limit)
    source.feed(_driven(rpm, lamp=True))
    assert win._build_view()[1:] == (lit, lit == 15, False)
    lamps, texts = _painted(win, monkeypatch)
    assert len(lamps) == 17 and _notice() not in texts


@pytest.mark.usefixtures("on_screen")
def test_the_notice_stays_through_the_next_gear_until_the_limit_is_changed(source, win):
    win.set_rev_limit(16_000)
    source.feed(_driven(7200, lamp=False))
    assert win._build_view() == ("7200", 0, False, False), "nothing was seen yet"
    source.feed(_driven(9100, lamp=True))
    source.feed(_driven(7200, lamp=False))
    assert win._build_view() == ("7200", 0, False, True)
    win.set_rev_limit(9500)
    assert win._build_view() == ("7200", 7, False, False)
    source.feed(_driven(9100, lamp=True))
    assert win._build_view() == ("9100", 15, True, False)
    win.set_rev_limit(16_000)
    assert win._build_view() == ("9100", 0, False, True), "and it is seen again with the limit back"


@pytest.mark.usefixtures("on_screen")
def test_a_lamp_that_does_light_is_shown_instead_of_the_notice(source, win, monkeypatch):
    """Past the revs of the change, a limit that is too high may still light a lamp."""
    win.set_rev_limit(16_000)
    source.feed(_driven(9100, lamp=True))
    source.feed(_driven(9700, lamp=True))
    assert win._build_view() == ("9700", 1, False, True)
    lamps, texts = _painted(win, monkeypatch)
    assert [light for _x, _colour, light in lamps] == [1.0] + [0.0] * 16
    assert _notice() not in texts


@pytest.mark.usefixtures("on_screen")
def test_the_revs_told_since_the_snapshot_do_not_make_the_limit_too_high(source, clock, win):
    """The lamp of LFS is as old as the snapshot. The revs told since are those of the next gear."""
    win.set_rev_limit(9500)
    source.feed(_driven(9100, lamp=True))
    source._car = {"view_rpm": 5000}
    next_picture(source, clock)
    assert win._shown_state[1] == ("9100", 0, False, False)


@pytest.mark.usefixtures("on_screen")
@pytest.mark.parametrize("lights", [0, 8, None, True, -1, 2**32, "1"])
def test_without_the_shift_lamp_of_lfs_nothing_is_said(source, win, lights):
    win.set_rev_limit(16_000)
    source.feed(_driven(9100, lamp=False, view_show_lights=lights))
    assert win._build_view() == ("9100", 0, False, False)


@pytest.mark.usefixtures("on_screen")
@pytest.mark.parametrize("rpm", [None, float("nan"), float("inf"), True, "9100"])
def test_the_lamp_of_lfs_without_its_revs_says_nothing(source, win, rpm):
    win.set_rev_limit(16_000)
    source.feed(_driven(rpm, lamp=True))
    assert win._build_view() == (NO_VALUE, 0, False, False)


@pytest.mark.usefixtures("on_screen")
def test_the_notice_is_for_the_car_that_the_driver_has(source, win):
    win.set_rev_limit(16_000)
    source.feed(_driven(9100, lamp=True, view_local_driver=False))
    assert win._build_view()[3] is False, "the car of somebody else"
    source.feed(_driven(9100, lamp=True, car=None))
    assert win._build_view()[3] is False, "a car that is not known"
    source.feed(_driven(9100, lamp=True, car="FBM"))
    assert win._build_view()[3] is True
    source.feed(_driven(6000, lamp=False, car="XFG"))
    assert win._build_view()[3] is False, "another car has not been seen at its change"
    source.feed(_driven(6000, lamp=False, car="FBM", view_local_driver=False))
    assert win._build_view()[3] is False, "nor is the same one in other hands"
    source.feed(_driven(6000, lamp=False, car="FBM"))
    assert win._build_view()[3] is True


@pytest.mark.usefixtures("on_screen")
def test_the_notice_goes_with_the_capture_and_comes_back_with_it(source, win, clock):
    win.set_rev_limit(16_000)
    source.feed(_driven(9100, lamp=True))
    go_stale(source, clock)
    assert win._build_view() == (NO_VALUE, 0, False, False)
    source.feed(_driven(4000, lamp=False))
    assert win._build_view() == ("4000", 0, False, True)
