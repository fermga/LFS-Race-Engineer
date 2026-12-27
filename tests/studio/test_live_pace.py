"""The pace layer: the last whole laps as a line, beside the two cars it races."""

from __future__ import annotations

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from typing import Any

import pytest
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication

from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.theme import (
    MAP_ARROW_COLORS,
    OVERLAY_ABSENT,
    OVERLAY_BAD,
    OVERLAY_GOOD,
    OVERLAY_TEXT,
)
from lfs_telemetry.studio.widgets._format import format_lap_tenths, format_trend
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules._example import ExampleSource
from lfs_telemetry.studio.widgets.live_modules.pace import PaceWindow, build_pace_content
from lfs_telemetry.telemetry.map_markers import map_roles
from lfs_telemetry.telemetry.observer_feed import observer_state

from ._live_fixtures import ManualClock, dispose, go_stale, next_picture, show

_OWN = (62.9, 62.7, 62.8, 62.6, 62.4, 62.5)


@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def _row(place: int, seconds: tuple[float, ...] | None, **changes: Any) -> dict[str, Any]:
    laps = None if seconds is None else [[n, round(1000 * s)] for n, s in enumerate(seconds, 4)]
    return {"plid": 10 + place, "pos": place, "view": False, "name": f"D{place}"} | {
        "recent_laps": laps,
        **changes,
    }


def _snapshot(mode: str = "race", own: tuple[float, ...] = _OWN) -> dict[str, Any]:
    return {
        "ts": 1.0,
        "armed": True,
        "connected": True,
        "session_mode": mode,
        "standings": [
            _row(5, None),
            _row(6, (62.5, 62.4, 62.6, 62.5, 62.4, 62.3), laps_vs_view=0),
            _row(7, own, view=True, laps_vs_view=0),
            _row(8, (63.4, 63.3, 63.1, 62.9, 62.8, 62.6), laps_vs_view=0),
        ],
    }


@pytest.fixture
def layer(qapp, monkeypatch):
    """``layer(size)``: the window, its source and the texts it writes, with their colours."""
    made: list[Any] = []

    def make(size: tuple[int, int] | None = None, opacity: float = 0.85):
        clock = ManualClock()
        source = LiveDataSource(clock=clock)
        win = PaceWindow(source, opacity=opacity)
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


def test_each_car_has_the_colour_it_has_on_the_maps():
    snap = _snapshot()
    content = build_pace_content(snap)
    assert [car.place for car in content.pace.cars] == [6, 7, 8]
    assert content.roles == ("ahead", "own", "behind")
    assert [map_roles(snap)[plid] for plid in (16, 18)] == ["ahead", "behind"]
    # Also in the first places, where the maps give a car another one.
    snap["standings"].pop(0)
    for place, row in enumerate(snap["standings"], 1):
        row["pos"] = place
    content = build_pace_content(snap)
    assert [car.place for car in content.pace.cars] == [1, 2, 3]
    assert content.roles == ("gold", "own", "bronze")


@pytest.mark.parametrize("snap", [{}, {"standings": None}, {"standings": ["?", None]}])
def test_without_standings_there_is_nothing_to_draw(snap):
    content = build_pace_content(snap)
    assert content.pace.cars == () and content.roles == ()


@pytest.mark.parametrize(
    ("ms", "text"),
    [
        (62_449, "1:02.4"),
        (62_450, "1:02.5"),
        (59_949, "0:59.9"),
        (59_950, "1:00.0"),
        (102_804, "1:42.8"),
        (3_599_960, "60:00.0"),
    ],
)
def test_a_lap_is_given_to_the_nearest_tenth(ms, text):
    assert format_lap_tenths(ms) == text


@pytest.mark.parametrize(
    ("trend", "text"), [(0.2, "+0.2"), (-0.1, "\u22120.1"), (0.0, "+0.0"), (None, "\u2014")]
)
def test_the_trend_always_has_a_sign(trend, text):
    assert format_trend(trend) == text


def test_the_times_the_places_and_the_trend_are_written(layer):
    _win, _source, _clock, feed = layer()
    written = feed(_snapshot())
    assert {"1:02.3", "1:02.5", "1:02.6"} <= set(written)
    for place, role in (("P6", "ahead"), ("P7", "own"), ("P8", "behind")):
        assert written[place][0] == MAP_ARROW_COLORS[role]
    assert all(written[time][0] == OVERLAY_TEXT for time in ("1:02.3", "1:02.5", "1:02.6"))
    # Clean laps that go down by a tenth each: faster is good.
    faster = tr("{change}/lap").format(change="\u22120.1 s")
    assert written[tr("Trend")] and written[faster][0] == OVERLAY_GOOD
    # The numbers of the first and of the last lap of the picture.
    assert {"4", "9"} <= set(written)
    slower = tr("{change}/lap").format(change="+0.1 s")
    assert feed(_snapshot(own=tuple(reversed(_OWN))))[slower][0] == OVERLAY_BAD


def test_the_order_is_the_one_in_which_the_lines_end(layer):
    _win, _source, _clock, feed = layer()
    written = feed(_snapshot())
    tops = [written[time][1].top() for time in ("1:02.3", "1:02.5", "1:02.6")]
    assert tops == sorted(tops) and len(set(tops)) == 3


def test_the_place_goes_over_the_time_when_there_is_height_for_it(layer):
    beside = layer()[3](_snapshot())
    assert beside["P7"][1].top() == beside["1:02.5"][1].top()
    over = layer((260, 190))[3](_snapshot())
    assert over["P7"][1].bottom() <= over["1:02.5"][1].top() + 0.5


def test_out_of_a_race_there_is_only_the_observed_car(layer):
    _win, _source, _clock, feed = layer()
    written = feed(_snapshot("practice"))
    assert "1:02.5" in written and not {"P6", "P7", "P8", "1:02.3"} & set(written)


def test_before_the_first_whole_lap_it_says_so_and_without_data_it_does_not(layer, qapp):
    win, source, clock, feed = layer()
    written = feed(_snapshot("practice", own=()))
    assert tr("No whole laps yet") in written
    assert written["\u2014"][0] == OVERLAY_ABSENT
    written.clear()
    go_stale(source, clock)
    next_picture(source, clock)
    qapp.processEvents()
    win.repaint()
    assert tr("No whole laps yet") not in written


def test_the_line_of_a_car_is_drawn_in_its_colour_with_and_without_a_card(layer):
    for opacity in (0.85, 0.0):
        win, _source, _clock, feed = layer(opacity=opacity)
        feed(_snapshot())
        image = win.render_to_image()
        seen = {
            image.pixelColor(x, y).rgb()
            for x in range(image.width())
            for y in range(image.height())
        }
        for role in ("ahead", "own", "behind"):
            assert MAP_ARROW_COLORS[role].rgb() in seen, (opacity, role)


def test_a_new_picture_is_drawn_only_with_a_new_lap(layer):
    win, _source, _clock, feed = layer()
    feed(_snapshot())
    painted = win.paint_count
    for n in range(3):
        moving = _snapshot() | {"ts": 2.0 + n}
        for row in moving["standings"]:
            row.update(x=float(n), y=0.0, node=n, speed_kmh=100.0 + n)
        feed(moving)
    assert win.paint_count == painted
    feed(_snapshot(own=(*_OWN, 62.3)))
    assert win.paint_count == painted + 1


def test_the_engineer_sees_the_very_same_picture():
    """The page draws what comes in its state; the layer what it works out itself."""
    snap = _snapshot() | {"track": None, "cars": []}
    layer_view, page = build_pace_content(snap).pace, observer_state(snap)["me"]["pace"]
    assert page["laps"] == [list(mark) for mark in layer_view.laps]
    assert page["seconds"] == [list(line) for line in layer_view.seconds]
    assert page["best"] == list(layer_view.best) and page["trend_s"] == layer_view.trend_s
    assert [car["lines"] for car in page["cars"]] == [
        [[list(point) for point in line] for line in car.lines] for car in layer_view.cars
    ]


def test_the_example_of_the_settings_shows_a_race(qapp):
    source = ExampleSource("pace")
    win = PaceWindow(source)
    try:
        content = build_pace_content(source.snapshot)
        assert "own" in content.roles and len(set(content.roles)) == 3
        assert content.pace.known == 10 and content.pace.trend_s
    finally:
        dispose(win)
