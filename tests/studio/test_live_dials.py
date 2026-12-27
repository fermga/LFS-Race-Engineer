"""The round dials of the overlay, and the signs of the fuel layers.

A dial is the bar or the figure of another layer in the shape of the
instruments of the cars. Pinned here:

* the needle turns clockwise, waits at the end of the scale and is not
  drawn without a reading (on the zero it would be one);
* yellow and red start where the blue and the orange shift lights come on;
* the needle glides between two readings, however far apart they are, and comes to rest;
* what does not move is drawn once, and again when it has changed;
* the fuel layers say what they are with a sign, and no words.
"""

from __future__ import annotations

import sys

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import QFontMetricsF, QImage

from lfs_telemetry.appearance import RACE_CLOCK
from lfs_telemetry.signs import GaugeScale
from lfs_telemetry.studio import theme
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.widgets._format import NO_VALUE
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules import (
    FuelLapsRemainingWindow,
    FuelPctWindow,
    RpmDialWindow,
    RpmWindow,
    SpeedDialWindow,
)
from lfs_telemetry.studio.widgets.live_modules._glide import MOST_S
from lfs_telemetry.studio.widgets.live_modules._symbols import sign_back, sign_path
from tests.studio._live_fixtures import (
    ManualClock,
    dispose,
    go_stale,
    next_picture,
    real_snapshot,
    show,
)

#: Pixels under the needle, fifty from the hub, when it points to the start of
#: the scale, to its middle and to its end.
LOWER_LEFT, TOP, LOWER_RIGHT = (62, 133), (98, 48), (133, 133)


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

    def build(cls, **options):
        made.append(cls(source, **options))
        return made[-1]

    yield build
    dispose(*made)


def _on_screen(win) -> QImage:
    img = QImage(win.width(), win.height(), QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(0)
    win.render(img)
    return img


def _speed(kmh: float) -> dict:
    return real_snapshot(view_speed_kmh=kmh)


def _is_needle(img: QImage, at: tuple[int, int]) -> bool:
    return img.pixelColor(*at) == theme.OVERLAY_NEEDLE


def _count(img: QImage, box: QRectF, colour) -> int:
    """Pixels of exactly *colour* in *box*."""
    area = box.toAlignedRect()
    return sum(
        img.pixelColor(x, y) == colour
        for x in range(area.left(), area.right() + 1)
        for y in range(area.top(), area.bottom() + 1)
    )


# ---------------------------------------------------------------------------
# The needle and the scale
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("kmh", "figure", "tip"),
    [
        (0.0, "0", LOWER_LEFT),
        (150.0, "150", TOP),
        (300.0, "300", LOWER_RIGHT),
        (341.0, "341", LOWER_RIGHT),  # past the end only the figure goes on
    ],
)
def test_the_needle_turns_clockwise_and_waits_at_the_end(source, make, kmh, figure, tip):
    win = make(SpeedDialWindow)
    source.feed(_speed(kmh))
    img = win.render_to_image()
    assert win._build_view()[0] == figure
    needle = [at for at in (LOWER_LEFT, TOP, LOWER_RIGHT) if _is_needle(img, at)]
    assert needle == [tip]


@pytest.mark.parametrize("cls", [RpmDialWindow, SpeedDialWindow])
def test_without_a_reading_there_is_no_needle(source, make, cls):
    win = make(cls)
    source.feed(real_snapshot(view_rpm=None, view_speed_kmh=None))
    img = win.render_to_image()
    assert win._build_view() == (NO_VALUE, None, 0)
    assert not any(_is_needle(img, (x, y)) for x in range(img.width()) for y in range(img.height()))
    source.feed(real_snapshot(view_rpm=0.0, view_speed_kmh=0.0))
    assert _is_needle(win.render_to_image(), LOWER_LEFT)
    assert win._build_view() == ("0", 0.0, 0)


def test_no_reading_hides_a_number(source, make):
    win = make(SpeedDialWindow)
    number = QRectF(80, 25, 36, 14)  # "150", where the needle passes at 150 km/h
    ink = []
    for kmh in (0.0, 150.0):
        source.feed(_speed(kmh))
        ink.append(_count(win.render_to_image(), number, theme.OVERLAY_TEXT))
    assert ink[0] > 20 and ink[1] == ink[0]


@pytest.mark.parametrize("rev_limit", [2000, 8000, 8500, 10_600, 20_000])
def test_yellow_and_red_start_where_the_blue_and_orange_lamps_come_on(source, make, rev_limit):
    dial, lights = make(RpmDialWindow), make(RpmWindow)
    dial.set_rev_limit(rev_limit)
    lights.set_rev_limit(rev_limit)
    for share, stage in ((0.5, 0), (0.839, 0), (0.841, 1), (0.949, 1), (0.951, 2), (1.1, 2)):
        source.feed(real_snapshot(view_rpm=rev_limit * share))
        for win in (dial, lights):
            win.render_to_image()
        _text, _place, warning = dial._build_view()
        figure, lit, end, _too_high = lights._build_view()
        assert (warning, figure) == (stage, dial._build_view()[0])
        assert (lit > 10, end) == (stage >= 1, stage == 2)
    scale = dial._scale()
    caution, red = scale.zones
    assert caution[:2] == pytest.approx((rev_limit * 0.84 / 1000, rev_limit * 0.95 / 1000))
    assert red[:2] == pytest.approx((rev_limit * 0.95 / 1000, scale.high))
    img = dial.render_to_image()
    for low, high, colour in (
        (*caution[:2], theme.OVERLAY_CAUTION),
        (*red[:2], theme.OVERLAY_BAD),
    ):
        spot = dial._point(dial._share_of((low + high) / 2), 90.5)
        assert img.pixelColor(int(spot.x()), int(spot.y())) == colour


@pytest.mark.parametrize(
    ("rev_limit", "end", "step"),
    [
        (2000, 3, 1),
        (7500, 8, 1),
        (7600, 9, 1),
        (8000, 9, 1),
        (10_500, 11, 1),
        (10_600, 12, 2),
        (18_600, 20, 2),
        (20_000, 22, 2),
    ],
)
def test_the_rev_counter_goes_past_the_limit(make, rev_limit, end, step):
    win = make(RpmDialWindow)
    win.set_rev_limit(rev_limit)
    scale = win._scale()
    assert (scale.low, scale.high, scale.step) == (0, end, step)
    assert end % step == 0, "the last number is at the end of the scale"
    assert end >= rev_limit / 1000 + 0.5, "with room for the needle past the limit"


@pytest.mark.parametrize(
    ("full_scale", "step"), [(100, 20), (150, 50), (200, 20), (300, 50), (500, 50)]
)
def test_the_speedometer_has_a_tick_every_ten(make, full_scale, step):
    win = make(SpeedDialWindow, full_scale_kmh=full_scale)
    assert win._scale() == GaugeScale(0, full_scale, step, step // 10)
    assert full_scale % step == 0


# ---------------------------------------------------------------------------
# The needle between two readings
# ---------------------------------------------------------------------------


@pytest.fixture()
def gliding(source, clock, make):
    """A speedometer on screen at 60 km/h, and the pictures that move its needle."""
    win = make(SpeedDialWindow)
    show(win)
    source.feed(_speed(60.0))

    def wait(seconds: float) -> float:
        next_picture(source, clock, seconds)
        return _place(win)

    return win, wait


def _place(win) -> float:
    """Where on its scale the needle is, in the picture on screen."""
    return win._shown_state[1][1]


def test_the_needle_glides_to_each_reading(source, gliding):
    win, wait = gliding
    assert _place(win) == pytest.approx(0.2, abs=0.005), "the first reading is not travelled to"

    source.feed(_speed(120.0))
    assert _place(win) == pytest.approx(0.2, abs=0.005)
    assert win._build_view()[0] == "120", "the figure does not wait for it"
    revision = win.content_revision
    assert wait(MOST_S / 2) == pytest.approx(0.3, abs=0.005)
    assert win.content_revision > revision, "the copy in VR follows it"

    # Another reading on the way, half as long after: it turns from where it
    # is, and takes a little more than the readings are apart.
    source.feed(_speed(180.0))
    assert _place(win) == pytest.approx(0.3, abs=0.005)
    assert wait(0.6 * MOST_S / 2) == pytest.approx(0.45, abs=0.005)
    source.feed(_speed(180.0))  # the same reading does not start it again
    assert wait(0.6 * MOST_S / 2) == pytest.approx(0.6, abs=0.005)
    revision = win.content_revision
    assert wait(MOST_S) == pytest.approx(0.6, abs=0.005)
    assert win.content_revision == revision, "at rest there is no new picture"


def test_at_rest_a_dial_is_not_painted_again(qapp, source, gliding):
    win, wait = gliding
    source.feed(_speed(120.15))
    for _ in range(2):
        wait(MOST_S)
    qapp.processEvents()
    paints, revision = win.paint_count, win.content_revision
    for _ in range(5):
        source.feed(_speed(120.25))  # written the same, and nearer than half a pixel
        qapp.processEvents()
    assert (win.paint_count, win.content_revision) == (paints, revision)


@pytest.mark.parametrize("leave", ["hide", "no data"])
def test_the_needle_stops_when_nobody_can_follow_it(source, clock, gliding, leave):
    win, _wait = gliding
    source.feed(_speed(120.0))
    assert source._beat.is_running
    if leave == "hide":
        win.hide()
        clock.now += 2.0
    else:
        go_stale(source, clock)
    assert not source._beat.is_running
    win.show()
    source.feed(_speed(240.0))
    assert _place(win) == pytest.approx(0.8, abs=0.005), "nobody saw it leave the last one"


def test_a_new_scale_takes_the_needle_straight_to_its_place(source, gliding):
    win, _wait = gliding
    source.feed(_speed(90.0))
    win.set_full_scale_kmh(180)
    assert _is_needle(_on_screen(win), TOP)


def test_a_picture_of_a_hidden_dial_shows_its_reading(source, make):
    win = make(SpeedDialWindow)
    for kmh, tip in ((0.0, LOWER_LEFT), (150.0, TOP)):
        source.feed(_speed(kmh))
        assert _is_needle(win.render_to_image(), tip)
        assert not source._beat.is_running


# ---------------------------------------------------------------------------
# The parts that do not move
# ---------------------------------------------------------------------------


def test_the_face_is_drawn_once_for_the_screen_and_once_for_vr(source, make, monkeypatch):
    win = make(SpeedDialWindow)
    drawn = []
    draw = SpeedDialWindow._paint_scale

    def observe(self, p):
        drawn.append("vr" if self._exporting else "screen")
        draw(self, p)

    monkeypatch.setattr(SpeedDialWindow, "_paint_scale", observe)
    for kmh in (0.0, 90.0, 180.0):
        source.feed(_speed(kmh))
        win.render_to_image()
        _on_screen(win)
    assert drawn == ["vr", "screen"]
    for change in (
        lambda: win.set_full_scale_kmh(200),
        lambda: win.set_opacity_pct(20),
        lambda: win.resize(300, 300),
    ):
        drawn.clear()
        change()
        _on_screen(win)
        _on_screen(win)
        assert drawn == ["screen"]


def test_moving_the_red_line_moves_the_arcs(source, make):
    win = make(RpmDialWindow)
    source.feed(real_snapshot(view_rpm=3000.0))
    before, numbers = win.render_to_image(), win._scale()[:4]
    win.set_rev_limit(8400)
    assert win._scale()[:4] == numbers, "the numbers stay: only the arcs tell the two apart"
    assert win.render_to_image() != before


# ---------------------------------------------------------------------------
# Fuel: signs in the place of words
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("pct", "words", "colour"),
    [
        (47.3, {"47", "%"}, theme.OVERLAY_TEXT),
        (14.0, {"14", "%"}, theme.OVERLAY_CAUTION),
        (3.6, {"3.6", "%"}, theme.OVERLAY_BAD),
        (None, {NO_VALUE}, theme.OVERLAY_ABSENT),
    ],
)
def test_a_pump_in_the_colour_of_the_warning_replaces_the_caption(
    source, make, monkeypatch, pct, words, colour
):
    win = make(FuelPctWindow)
    written = set()
    draw = win._draw_text

    def observe(p, box, flags, text, font, tone):
        written.add(text)
        draw(p, box, flags, text, font, tone)

    monkeypatch.setattr(win, "_draw_text", observe)
    source.feed(real_snapshot(view_fuel_pct=pct))
    img = win.render_to_image()
    assert written == words
    assert _count(img, QRectF(16, 19, 28, 34), colour) > 200


@pytest.mark.parametrize(("laps", "margin"), [(312.5, None), (312.5, 104.2), (4.6, -10.4)])
@pytest.mark.parametrize("scale", [0.6, 1.0, 2.0])
def test_long_laps_of_fuel_fit_beside_their_sign(source, make, monkeypatch, laps, margin, scale):
    win = make(FuelLapsRemainingWindow)
    win.resize(round(170 * scale), round(84 * scale))
    boxes = {}
    monkeypatch.setattr(
        win,
        "_draw_text",
        lambda _p, box, _flags, text, font, _tone: boxes.update({text: (box, font)}),
    )
    source.feed(real_snapshot(fuel_laps_remaining=laps, fuel_margin_laps=margin))
    win.render_to_image()
    assert len(boxes) == (1 if margin is None else 2)
    for text, (box, font) in boxes.items():
        assert font.family() == RACE_CLOCK
        assert QFontMetricsF(font).horizontalAdvance(text) <= box.width() + 0.5, text
        assert box.left() >= 50 * scale and box.right() <= win.width()


def test_the_signs_fill_the_box_they_are_given():
    box = QRectF(30.0, 12.0, 40.0, 60.0)  # taller than they are: centred in it
    light, cloth = sign_path("chequered", box), sign_back("chequered", box)
    for sign in (sign_path("pump", box), light.united(cloth)):
        ink = sign.boundingRect()
        assert box.contains(ink)
        assert ink.width() > 0.9 * box.width() or ink.height() > 0.9 * box.height()
    # The squares of the flag take turns, from the corner by the pole.
    corner, side = cloth.boundingRect().topLeft(), cloth.boundingRect().width() / 4
    chequers = [
        [
            light.contains(corner + QPointF((column + 0.5) * side, (row + 0.5) * side))
            for column in range(4)
        ]
        for row in range(3)
    ]
    assert chequers == [[(row + column) % 2 == 0 for column in range(4)] for row in range(3)]
