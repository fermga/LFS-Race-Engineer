"""The layer of how the grip goes: what each tyre kept in hand lap after lap, and their mean."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from typing import Any

import pytest
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication

from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.theme import (
    OVERLAY_ABSENT,
    OVERLAY_BAD,
    OVERLAY_CAPTION,
    OVERLAY_GOOD,
    OVERLAY_TEXT,
)
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules import grip_trend as grip_layer
from lfs_telemetry.studio.widgets.live_modules._example import ExampleSource
from lfs_telemetry.studio.widgets.live_modules.grip_trend import GripTrendWindow
from lfs_telemetry.studio.widgets.live_modules.pace import PaceWindow
from lfs_telemetry.studio.widgets.live_tab import _GROUPS, _MODULES
from lfs_telemetry.telemetry.tyre_trend import MEAN, MEAN_COLOUR, TREND_COLOURS, grip_trend

from ._live_fixtures import ManualClock, dispose, go_stale, next_picture, show

WHEELS = ("FL", "FR", "RL", "RR")
#: What each tyre kept in hand over four laps of a run: less and less.
_GRIP = ((60, 64, 70, 72), (58, 62, 69, 71), (57, 60, 68, 70), (55, 59, 66, 69))


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def _snapshot(grip: tuple[tuple[float, ...], ...] = _GRIP, first: int = 3) -> dict[str, Any]:
    laps = [
        {
            "lap": number,
            "grip_pct": dict(zip(WHEELS, figures, strict=True)),
            "sectors_c": [dict.fromkeys(WHEELS, 50.0 + number)],
        }
        for number, figures in enumerate(grip, first)
    ]
    return {
        "ts": 1.0,
        "armed": True,
        "connected": True,
        "session_mode": "race",
        "standings": [{"plid": 7, "pos": 1, "view": True, "name": "Me"}],
        "tyre_trend": {"laps": laps},
    }


@pytest.fixture
def layer(qapp, monkeypatch):
    """``layer(size)``: the window, its source and the texts it writes, with their colours."""
    made: list[Any] = []

    def make(size: tuple[int, int] | None = None, opacity: float = 0.85):
        clock = ManualClock()
        source = LiveDataSource(clock=clock)
        win = GripTrendWindow(source, opacity=opacity)
        if size:
            win.resize(*size)
        written: dict[str, tuple[QColor, Any]] = {}
        draw = win._draw_text

        def note(p, box, flags, text, font, colour):
            written[text] = (colour, box)
            draw(p, box, flags, text, font, colour)

        monkeypatch.setattr(win, "_draw_text", note)
        made.append(win)
        show(win)
        qapp.processEvents()

        def feed(snap):
            written.clear()
            clock.now += 0.1
            source.feed(snap)
            next_picture(source, clock)
            qapp.processEvents()
            return written

        return win, source, clock, feed

    yield make
    dispose(*made)


def test_the_layer_is_offered_with_the_car_next_to_the_grip_of_now():
    ids = [mid for mid, _label, _factory in _MODULES]
    assert ids.index("grip_trend") == ids.index("grip") + 1
    labels = {mid: label for mid, label, _factory in _MODULES}
    assert labels["grip_trend"] == "Grip trend"
    (group,) = [members for _name, members in _GROUPS if "grip_trend" in members]
    assert "grip" in group and "pace" not in group


def test_it_is_the_picture_of_the_pace_with_the_same_window(qapp):
    source = LiveDataSource(clock=ManualClock())
    grip, pace = GripTrendWindow(source), PaceWindow(source)
    try:
        assert grip.size() == pace.size()
        assert grip.MODULE_ID == "grip_trend"
    finally:
        dispose(grip, pace)


def test_the_trend_the_laps_and_what_each_tyre_kept_are_written(layer):
    _win, _source, _clock, feed = layer()
    written = feed(_snapshot())
    # The mean first, in the colour of its line, and its figure in the ink of the text.
    assert written["Ø"][0] == QColor(MEAN_COLOUR)
    assert written["62"][0] == OVERLAY_TEXT
    for wheel, figure in zip(WHEELS, ("55", "59", "66", "69"), strict=True):
        assert written[wheel][0] == QColor(TREND_COLOURS[wheel])
        assert written[figure][0] == OVERLAY_CAPTION
    tops = [written[name][1].top() for name in ("Ø", *WHEELS)]
    assert tops == sorted(tops) and len(set(tops)) == 5
    # The mean of the four goes down by a point and four tenths a lap: less in hand is the bad way.
    falling = tr("{change}/lap").format(change="\u22121.4 %")
    assert written[tr("Trend")] and written[falling][0] == OVERLAY_BAD
    # The numbers of the first and of the last lap of the picture, and the round figures across it.
    assert {"3", "6"} <= set(written)
    assert written["60"][0] == written["70"][0] == OVERLAY_ABSENT
    rising = tr("{change}/lap").format(change="+1.4 %")
    assert feed(_snapshot(tuple(reversed(_GRIP))))[rising][0] == OVERLAY_GOOD
    # Four laps alike: no trend to colour, written as the pace writes it.
    level = tr("{change}/lap").format(change="+0.0 %")
    assert feed(_snapshot((_GRIP[0],) * 4))[level][0] == OVERLAY_TEXT


def test_three_laps_have_a_picture_and_no_trend_yet(layer):
    _win, _source, _clock, feed = layer()
    written = feed(_snapshot(_GRIP[:3]))
    assert written["\u2014"][0] == OVERLAY_ABSENT
    assert {"Ø", *WHEELS, "3", "5"} <= set(written)
    assert not any("/lap" in text for text in written)


def test_before_the_first_whole_lap_it_says_so_and_without_data_it_does_not(layer, qapp):
    win, source, clock, feed = layer()
    written = feed(_snapshot(()))
    assert tr("No whole laps yet") in written
    assert written["\u2014"][0] == OVERLAY_ABSENT
    assert not {"Ø", *WHEELS} & set(written)
    written.clear()
    go_stale(source, clock)
    next_picture(source, clock)
    qapp.processEvents()
    win.repaint()
    assert tr("No whole laps yet") not in written


def test_the_mean_is_the_line_to_look_at_with_and_without_a_card(layer):
    for opacity in (0.85, 0.0):
        win, _source, _clock, feed = layer(opacity=opacity)
        feed(_snapshot())
        image = win.render_to_image()
        seen: dict[int, int] = {}
        for x in range(image.width()):
            for y in range(image.height()):
                colour = image.pixelColor(x, y).rgb()
                seen[colour] = seen.get(colour, 0) + 1
        mean = seen.get(QColor(MEAN_COLOUR).rgb(), 0)
        tyres = [seen.get(QColor(TREND_COLOURS[wheel]).rgb(), 0) for wheel in WHEELS]
        assert all(tyres), (opacity, tyres)
        # Twice as thick as a tyre, and with a dot at each lap.
        assert mean > 1.5 * max(tyres), (opacity, mean, tyres)


def test_the_mean_is_drawn_over_the_tyres_where_their_lines_cross(layer):
    # The front left falls as the others rise: in the second lap the five lines meet.
    crossing = ((80, 50, 55, 55), (60, 60, 60, 60), (40, 70, 65, 65))
    for opacity in (0.85, 0.0):
        win, _source, _clock, feed = layer(opacity=opacity)
        feed(_snapshot(crossing))
        view = win._build_view()
        (mean,) = view.tyres[0].lines
        assert all(tyre.lines[0][1] == mean[1] for tyre in view.tyres)
        plot = win._plot(win._px(grip_layer._NAME + grip_layer._FIGURE))
        across, down = mean[1]
        image = win.render_to_image()
        ratio = image.width() / win.width()
        at = (
            round((plot.left() + across * plot.width()) * ratio),
            round((plot.top() + down * plot.height()) * ratio),
        )
        assert image.pixelColor(*at).name() == MEAN_COLOUR, opacity


def test_a_new_picture_is_drawn_only_with_a_new_lap(layer):
    win, _source, _clock, feed = layer()
    feed(_snapshot())
    painted = win.paint_count
    for n in range(3):
        moving = _snapshot() | {"ts": 2.0 + n}
        moving["standings"][0].update(x=float(n), y=0.0, node=n, speed_kmh=100.0 + n)
        feed(moving)
    assert win.paint_count == painted
    feed(_snapshot((*_GRIP, (54, 58, 65, 68))))
    assert win.paint_count == painted + 1


def test_the_layer_draws_the_picture_the_engineer_is_sent(layer):
    win, _source, _clock, feed = layer()
    snap = _snapshot()
    feed(snap)
    view = win._build_view()
    assert view == grip_trend(snap)
    assert [tyre.wheel for tyre in view.tyres] == [MEAN, *WHEELS] and view.known == 4


def test_the_example_of_the_settings_shows_a_run_of_ten_laps(qapp):
    source = ExampleSource("grip_trend")
    win = GripTrendWindow(source)
    try:
        view = grip_trend(source.snapshot)
        assert view.known == 10 and [tyre.wheel for tyre in view.tyres] == [MEAN, *WHEELS]
        # Tyres that give less as the run goes on: that is what the layer is for.
        assert view.trend is not None and view.trend < 0.0
        assert win._build_view() == view
    finally:
        dispose(win)
