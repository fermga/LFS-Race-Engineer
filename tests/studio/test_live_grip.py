"""The picture of the grip layer: four tyres that empty as they let go.

What each tyre does comes from real rows and is pinned in
``test_live_values``. Pinned here is what the driver sees:

* a tyre is full up to its level and has the colour of that level;
* empty, off the ground and past the limit are three different pictures;
* a tyre past its limit lights up whole, with a part for each sign, at
  every size of the window, and the other three do not change;
* a sign stays long enough to look at it;
* the key of the Overlay tab is drawn with the same tyres.
"""

from __future__ import annotations

import itertools
import sys

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import QRect, QRectF
from PySide6.QtGui import QColor, QFontMetricsF, QImage
from PySide6.QtWidgets import QLabel

from lfs_telemetry.capture.live_feed import PUBLISH_INTERVAL_S
from lfs_telemetry.languages import AVAILABLE_LANGS
from lfs_telemetry.studio import i18n, theme
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.widgets import _overlay_preview
from lfs_telemetry.studio.widgets import live_modules as lm
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules import tyre_risk
from tests.studio._live_fixtures import TYRE_ROWS, dispose, real_snapshot, show

CORNERS = ("FL", "FR", "RL", "RR")
LEVEL_COLOURS = (theme.OVERLAY_GOOD, theme.OVERLAY_CAUTION, theme.OVERLAY_PAST, theme.OVERLAY_BAD)


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture()
def source(qapp):
    return LiveDataSource()


@pytest.fixture()
def layer(source):
    win = show(lm.TyreRiskWindow(source))
    yield win
    dispose(win)


def _rolling(corner: str, reserve_pct: float) -> dict:
    slip = 1.0 - reserve_pct / 100.0
    return dict(TYRE_ROWS["coasting"], corner=corner, slip_frac=slip, slip_frac_peak=slip)


def _doing(corner: str, *events: str) -> dict:
    row = dict(TYRE_ROWS["at_the_limit"], corner=corner, slip_excess=2.0)
    return dict(row, **dict.fromkeys(events, True))


def _picture(win, source, *rows: dict) -> QImage:
    """What is on screen when these rows are the first ones to arrive."""
    source.feed(real_snapshot(tyres=[]))
    source.feed(real_snapshot(tyres=list(rows), view_speed_kmh=111.0))
    image = QImage(win.width(), win.height(), QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(0)
    win.render(image)
    return image


def _quarter(image: QImage, corner: str) -> QImage:
    row, column = divmod(CORNERS.index(corner), 2)
    width, height = image.width() // 2, image.height() // 2
    return image.copy(column * width, row * height, width, height)


def _where(image: QImage, colour: QColor) -> list[tuple[int, int]]:
    """The pixels of exactly *colour*."""
    wanted = colour.rgb()
    return [
        (x, y)
        for y in range(image.height())
        for x in range(image.width())
        if image.pixel(x, y) == wanted
    ]


def _main_colour(label: QLabel, colours: list[QColor]) -> QColor:
    """The one of *colours* that most pixels of the picture are nearest to."""
    image = label.pixmap().toImage()  # Qt shrinks it to the screen: the edges are blends
    votes = dict.fromkeys(range(len(colours)), 0)
    for y in range(image.height()):
        for x in range(image.width()):
            own = image.pixelColor(x, y)
            if own.alpha() < 250:
                continue
            apart = [
                abs(own.red() - c.red()) + abs(own.green() - c.green()) + abs(own.blue() - c.blue())
                for c in colours
            ]
            if min(apart) < 60:
                votes[apart.index(min(apart))] += 1
    return colours[max(votes, key=votes.__getitem__)]


def _bounds(pixels: list[tuple[int, int]]) -> QRect:
    xs, ys = [x for x, _ in pixels], [y for _, y in pixels]
    return QRect(min(xs), min(ys), max(xs) - min(xs) + 1, max(ys) - min(ys) + 1)


def test_a_tyre_is_full_up_to_its_level_in_the_colour_of_that_level(layer, source):
    layer.resize(layer.width() * 3, layer.height() * 3)
    levels = {"FL": 80, "FR": 25, "RL": 10, "RR": 50}
    image = _picture(layer, source, *(_rolling(c, pct) for c, pct in levels.items()))
    for corner, pct in levels.items():
        quarter = _quarter(image, corner)
        own = tyre_risk._BAND_COLORS[tyre_risk._reserve_band(pct)]
        tyre = _bounds(_where(quarter, own))  # its outline goes all round
        middle = tyre.center().x()
        column = [
            quarter.pixel(middle, y) == own.rgb()
            for y in range(tyre.top() + 8, tyre.bottom() - 8)  # inside the outline
        ]
        first = column.index(True)
        assert all(column[first:]), f"{corner}: full from the level down"
        assert 100 * (1 - (first + 8) / tyre.height()) == pytest.approx(pct, abs=1.5), corner
        for other in LEVEL_COLOURS:
            assert other == own or not _where(quarter, other), corner


def test_empty_and_no_reading_are_not_the_same_picture(layer, source):
    layer.resize(layer.width() * 2, layer.height() * 2)
    image = _picture(layer, source, _rolling("FL", 0), _rolling("RL", 0), _rolling("RR", 60))
    empty, absent = _quarter(image, "FL"), _quarter(image, "FR")
    red, grey = _where(empty, theme.OVERLAY_BAD), _where(absent, theme.OVERLAY_ABSENT)
    for quarter, outline in ((empty, _bounds(red)), (absent, _bounds(grey))):
        assert outline.height() > 1.5 * outline.width(), "a whole tyre"
        # Nothing in it but rubber: a dark red filling is what a lock-up looks like.
        between_grooves = outline.center().x(), outline.top() + outline.height() // 3 + 4
        assert quarter.pixelColor(*between_grooves) == theme.OVERLAY_INSET
    assert len(red) > 1.4 * len(grey), "a tyre with no grip left stands out"
    assert not any(_where(absent, colour) for colour in LEVEL_COLOURS)


@pytest.mark.parametrize("scale", [0.6, 1.0, 2.0])
@pytest.mark.parametrize("sign", tyre_risk.LIGHTS)
def test_a_tyre_past_its_limit_lights_up_whole(layer, source, sign, scale):
    layer.resize(round(layer.width() * scale), round(layer.height() * scale))
    others = ("FL", "FR", "RR")
    calm = _picture(layer, source, *(_rolling(c, 60) for c in CORNERS))
    lit = _picture(layer, source, *(_rolling(c, 60) for c in others), _doing("RL", sign))
    for corner in others:
        tyre = _bounds(_where(_quarter(calm, corner), theme.OVERLAY_GOOD))
        assert _quarter(lit, corner).copy(tyre) == _quarter(calm, corner).copy(tyre), corner
    tyre = _bounds(_where(_quarter(calm, "RL"), theme.OVERLAY_GOOD))
    quarter = _quarter(lit, "RL")
    colours = dict(zip(tyre_risk.LIGHTS, tyre_risk.LIGHT_COLORS, strict=True))
    own = _where(quarter, colours.pop(sign))
    assert not any(_where(quarter, other) for other in colours.values())
    # The plate is the tyre itself, and the sign is not a detail in it.
    plate = _bounds(own)
    assert plate.width() > 0.8 * tyre.width() and plate.height() > 0.85 * tyre.height()
    ink = [
        (x, y)
        for x, y in _where(quarter, theme.OVERLAY_INK)
        if plate.adjusted(3, 3, -3, -3).contains(x, y)
    ]
    assert _bounds(ink).width() > 0.55 * tyre.width()
    # Exact pixels: on the smallest window a good part of them are blends.
    assert len(own) > 0.4 * tyre.width() * tyre.height()


def test_the_signs_of_a_tyre_share_it_from_top_to_bottom(layer, source):
    layer.resize(layer.width() * 2, layer.height() * 2)
    image = _picture(
        layer,
        source,
        _doing("FL", "lock", "slide"),
        _doing("FR", "spin", "slide"),
        _doing("RL", "lock", "spin", "slide"),
        _rolling("RR", 60),
    )
    seen = {
        corner: [_where(_quarter(image, corner), colour) for colour in tyre_risk.LIGHT_COLORS]
        for corner in CORNERS
    }
    for corner, expected in (("FL", (0, 2)), ("FR", (1, 2)), ("RL", (0, 1, 2)), ("RR", ())):
        assert tuple(n for n, pixels in enumerate(seen[corner]) if pixels) == expected, corner
        parts = [_bounds(seen[corner][n]) for n in expected]
        for upper, lower in itertools.pairwise(parts):
            assert upper.bottom() < lower.top(), corner
            assert upper.height() == pytest.approx(lower.height(), abs=6), corner


def test_a_lit_tyre_keeps_the_colour_of_its_level_round_it(layer, source):
    image = _picture(layer, source, *(_doing(c, "lock") for c in CORNERS))
    assert all(_where(_quarter(image, c), theme.OVERLAY_BAD) for c in CORNERS)


def test_a_sign_stays_for_the_time_it_takes_to_look_at_it():
    """Half of the lock-ups measured last under 90 ms."""
    seconds = tyre_risk.LIGHT_HOLD_TICKS * PUBLISH_INTERVAL_S
    assert seconds == pytest.approx(0.5)


def test_nothing_is_written_over_the_tyres(layer, source, monkeypatch):
    written = []
    monkeypatch.setattr(layer, "_draw_text", lambda *a: written.append(a[3]))
    _picture(layer, source, *(_doing(c, "slide") for c in CORNERS[:3]))
    assert written == []


@pytest.mark.parametrize("language", AVAILABLE_LANGS)
def test_the_note_without_wheel_data_fits_the_layer(layer, source, monkeypatch, language):
    monkeypatch.setattr(tyre_risk, "tr", lambda text: i18n.tr(text, language=language))
    written = []
    monkeypatch.setattr(layer, "_draw_text", lambda *a: written.append(a[1:5]))
    _picture(layer, source)
    (room, flags, note, font) = written[-1]
    assert note == i18n.tr("no wheel telemetry", language=language)
    needed = QFontMetricsF(font).boundingRect(room, flags, note)
    assert QRectF(layer.rect()).contains(needed), needed


def test_a_window_with_the_old_shape_keeps_the_tyres_beside_the_car(layer, source):
    """It was 280 pixels wide, and that size is saved on the computers that have it."""

    def painted() -> QRect:
        image = _picture(layer, source, *(_rolling(c, 60) for c in CORNERS))
        return _bounds(_where(image, theme.OVERLAY_GOOD))

    before = painted()
    layer.resize(280, 180)
    after = painted()
    assert after.size() == before.size()
    assert after.center().x() == pytest.approx(140, abs=1)


def test_the_key_of_the_tab_shows_the_same_tyres(qapp):
    key = _overlay_preview.grip_legend()
    labels = key.findChildren(QLabel)
    pictures = [label for label in labels if not label.pixmap().isNull()]
    texts = [label.text() for label in labels if label.pixmap().isNull()]
    scale = tyre_risk.grip_scale()
    assert [text for text, _, _ in scale[:4]] == ["31–100 %", "16–30 %", "1–15 %", "0 %"]
    for text, pct, colour in scale:
        assert tyre_risk._BAND_COLORS[tyre_risk._reserve_band(pct)] == colour, text
    assert texts == [
        *(text for text, _, _ in scale[:4]),
        *(i18n.tr(name) for name in ("Lock-up", "Wheelspin", "Lateral slide")),
        i18n.tr("Unloaded tyre or no reading"),
    ]
    # Each picture, by its colour: four levels, three signs and the grey one.
    expected = [*LEVEL_COLOURS, *tyre_risk.LIGHT_COLORS, theme.OVERLAY_ABSENT]
    assert [_main_colour(picture, expected) for picture in pictures] == expected
    # A level is named for those who do not see its colour.
    assert [label.toolTip() for label in labels if label.text().endswith(" %")] == [
        i18n.tr(name) for name in ("Green", "Yellow", "Orange", "Red")
    ]
