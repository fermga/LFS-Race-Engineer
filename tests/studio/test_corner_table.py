"""The lap corner by corner (``widgets.corner_table``)."""

from __future__ import annotations

import sys

import numpy as np
import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from lfs_telemetry.studio import theme
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.theme import MAP_GAIN_COLOR, MAP_LOSS_COLOR
from lfs_telemetry.studio.widgets import corner_table as table_mod
from lfs_telemetry.studio.widgets._format import EMDASH
from lfs_telemetry.studio.widgets.corner_table import CornerTable
from lfs_telemetry.telemetry.corners import Corner
from tests.studio._workbook_fixtures import dispose, make_lap

CORNERS = [
    Corner(1, "right", 400.0, 450.0, 500.0, 30.0),
    Corner(2, "left", 1600.0, 1650.0, 1700.0, 60.0),
]
DELTA = 8  # the column of the time lost or gained


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture
def table(qapp, monkeypatch):
    monkeypatch.setattr(table_mod, "corners_of", lambda _lap: list(CORNERS))
    table = CornerTable()
    table.resize(1000, 300)
    table.show()
    yield table
    dispose(table)


def _lap(name: str, *, slow_ms: float):
    """3000 m in 600 samples: steady at 50 m/s, down to ``slow_ms`` through the first corner."""
    position = np.linspace(0.0, 3000.0, 600)
    speed = np.full(600, 50.0)
    speed[(position >= 400.0) & (position <= 500.0)] = slow_ms
    step = np.diff(position) / ((speed[1:] + speed[:-1]) / 2.0)
    clock_ms = np.concatenate(([0.0], np.cumsum(step))) * 1000.0
    lap = make_lap(name, columns=[], extra={"speed_ms": speed})
    lap.raw["time_ms"] = clock_ms
    lap._enriched_cache["time_ms"] = clock_ms
    return lap


def test_a_row_per_corner_then_the_straights_and_the_lap(table):
    lap = _lap("mine.csv", slow_ms=20.0)

    table.set_laps(lap, None)

    assert [table.cell_text(row, 0) for row in range(table.rowCount())] == [
        "1  ↱",
        "2  ↰",
        tr("Straights"),
        tr("Lap"),
    ]
    assert table.cell_text(0, 2) == "72", "the lowest speed of the corner, km/h"
    assert table.cell_text(1, 2) == "180", "a corner taken flat"
    assert table.cell_text(0, 4) == EMDASH, "no brake channel: no braking point invented"
    # Without a reference lap there is nothing to lose time to.
    assert {table.cell_text(row, DELTA) for row in range(4)} == {EMDASH}
    # The times of the rows add up to the lap.
    times = [float(table.cell_text(row, 7)) for row in range(4)]
    assert times[0] + times[1] + times[2] == pytest.approx(times[3], abs=0.02)
    assert table.item(3, 0).font().bold() and not table.item(2, 0).font().bold()


def test_gain_and_loss_bars_share_a_zero_and_clear_without_a_reference(table, qapp):
    slow = _lap("slow.csv", slow_ms=10.0)
    fast = _lap("fast.csv", slow_ms=20.0)
    table.resize(1400, 300)

    def bar_pixels(row, colour):
        qapp.processEvents()
        # Wider translated headers can place the last column off screen.
        item = table.item(row, DELTA)
        table.scrollToItem(item)
        cell = table.visualItemRect(item)
        assert table.viewport().rect().contains(cell)
        image = table.viewport().grab(cell).toImage()
        # Sample the track at half height, clear of the right-aligned digits.
        return [
            x
            for x in range(image.width() * 2 // 3)
            if image.pixelColor(x, image.height() // 2).name() == colour
        ]

    table.set_laps(slow, fast)
    loss = bar_pixels(0, MAP_LOSS_COLOR)
    assert loss
    assert not bar_pixels(table.rowCount() - 1, MAP_LOSS_COLOR)
    table.set_laps(fast, slow)
    gain = bar_pixels(0, MAP_GAIN_COLOR)
    assert gain and max(gain) < min(loss)
    table.set_laps(fast, None)
    assert not bar_pixels(0, MAP_GAIN_COLOR)


def test_timing_colours_follow_the_skin_without_reloading_or_losing_focus(table, monkeypatch):
    a = _lap("a.csv", slow_ms=10.0)
    b = _lap("b.csv", slow_ms=20.0)
    for lap, other, tone in ((a, b, "bad"), (b, a, "good")):
        table.set_laps(lap, other)
        table.setCurrentCell(0, DELTA)
        signed = table.cell_text(0, DELTA)
        for skin in theme.SKINS.values():
            monkeypatch.setattr(theme, "_current", skin)
            table._apply_skin()
            assert table.item(0, DELTA).foreground().color().name() == getattr(skin, tone)
            assert table.item(1, DELTA).foreground().color().name() == skin.ink
            assert table.currentRow() == 0 and table.cell_text(0, DELTA) == signed


def test_pedal_distances_use_one_apex_and_compare_along_the_track(qapp):
    distance = CornerTable._distance
    earlier = tr("{n} m earlier")
    later = tr("{n} m later")
    assert distance(354, 370, 500, before=True) == f"146 ({earlier.format(n=16)})"
    assert distance(370, 354, 500, before=True) == f"130 ({later.format(n=16)})"
    assert distance(589, 570, 500, before=False) == f"89 ({later.format(n=19)})"
    assert distance(470, 510, 500, before=False) == f"-30 ({earlier.format(n=40)})"
    assert distance(470, 470.3, 500, before=False) == f"-30 ({tr('same metre')})"
    assert distance(555, None, 500, before=False) == "55"
    assert distance(370, float("nan"), 500, before=True) == "130"
    assert distance(None, 370, 500, before=True) == EMDASH


def test_braking_and_exit_compare_the_same_corner_of_the_two_laps(table):
    lap, reference = _lap("mine.csv", slow_ms=20), _lap("ref.csv", slow_ms=20)
    for data, brake_at, throttle_at in ((lap, 60, 106), (reference, 64, 102)):
        data._enriched_cache["brake"] = (np.arange(600) == brake_at).astype(float)
        data._enriched_cache["throttle"] = (np.arange(600) >= throttle_at).astype(float)
    table.set_laps(lap, reference)
    assert tr("{n} m earlier").format(n=20) in table.cell_text(0, 4)
    assert tr("{n} m later").format(n=20) in table.cell_text(0, 5)
    assert table.cell_text(1, 4) == EMDASH
    table.set_laps(lap, None)
    assert "(" not in table.cell_text(0, 4) + table.cell_text(0, 5)


def test_against_a_reference_every_figure_says_its_difference_and_the_time_it_cost(table):
    reference, lap = _lap("ref.csv", slow_ms=20.0), _lap("mine.csv", slow_ms=10.0)

    table.set_laps(lap, reference)

    assert table.cell_text(0, 2) == "36 (−36)", "half the speed of the reference in corner 1"
    assert table.cell_text(1, 2) == "180 (±0)"
    lost = table.cell_text(0, DELTA)
    assert lost.startswith("+") and float(lost) > 1.0, "the time is in corner 1"
    assert table.item(0, DELTA).foreground().color().name() == theme.current_skin().bad
    assert table.cell_text(1, DELTA) == "±0.00", "none in corner 2"
    # The column adds up to the difference between the two laps.
    parts = [
        float(table.cell_text(row, DELTA).replace("−", "-").replace("±", "")) for row in range(3)
    ]
    total = float(table.cell_text(3, DELTA).replace("−", "-"))
    assert sum(parts) == pytest.approx(total, abs=0.02)

    # The other way round the corner gives time: green, with a real minus.
    table.set_laps(reference, lap)
    assert table.cell_text(0, DELTA).startswith("−")
    assert table.item(0, DELTA).foreground().color().name() == theme.current_skin().good


def test_a_click_on_a_corner_says_which_and_the_table_is_as_tall_as_its_rows(table, monkeypatch):
    table.set_laps(_lap("mine.csv", slow_ms=20.0), None)
    chosen: list[tuple[float, float, float]] = []
    table.corner_chosen.connect(lambda start, apex, end: chosen.append((start, apex, end)))

    table.cellClicked.emit(1, 3)
    table.cellClicked.emit(2, 0)  # the straights: not a corner

    assert chosen == [(1600.0, 1650.0, 1700.0)]
    rows = sum(table.rowHeight(row) for row in range(table.rowCount()))
    assert table.height() >= table.horizontalHeader().height() + rows, "the page scrolls, not it"

    # A track without corners, or no lap: an empty table, not an error.
    monkeypatch.setattr(table_mod, "corners_of", lambda _lap: [])
    table.set_laps(_lap("mine.csv", slow_ms=20.0), None)
    assert table.rowCount() == 0 and table.corners() == []
    table.set_laps(None, None)
    assert table.rowCount() == 0


def test_simultaneous_slides_keep_each_axle_and_fit_after_resizing(table, qapp):
    lap, reference = _lap("mine.csv", slow_ms=11), _lap("ref.csv", slow_ms=12)
    for index, data in enumerate((lap._enriched_cache, reference._enriched_cache)):
        data["brake"] = (np.arange(600) == 60 + index).astype(float)
        data["throttle"] = (np.arange(600) > 104 + index).astype(float)
    lap._enriched_cache["wheel_FL_sliding"] = 1.0
    lap._enriched_cache["wheel_RL_sliding"] = 1.0
    table.resize(1660, 300)
    table.set_laps(lap, reference)
    qapp.processEvents()
    front = tr("front slide {seconds}").format(seconds="8.8")
    rear = tr("rear slide {seconds}").format(seconds="8.8")
    assert table.cell_text(0, 6) == f"{front} · {rear}"
    assert table.cell_text(0, 7) == "8.81"

    for width in (900, 640, 1660, 640):
        table.resize(width, table.height())
        qapp.processEvents()
        assert table.verticalScrollBar().maximum() == 0
        if width == 640:
            assert table.horizontalScrollBar().isVisible()
        for column in range(table.columnCount()):
            assert table.columnWidth(column) >= table.horizontalHeader().sectionSizeHint(column)
            assert table.columnWidth(column) >= table.sizeHintForColumn(column)
            item = table.item(table.rowCount() - 1, column)
            table.scrollToItem(item)
            assert table.viewport().rect().contains(table.visualItemRect(item))


@pytest.mark.parametrize("key", [Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space])
def test_keyboard_activates_only_corner_rows(table, key):
    table.set_laps(_lap("mine.csv", slow_ms=20), None)
    chosen = []
    table.corner_chosen.connect(lambda *points: chosen.append(points))
    for row in (1, 2, 3):
        table.setCurrentCell(row, 4)
        QTest.keyClick(table, key)
    assert chosen == [(1600.0, 1650.0, 1700.0)]


def test_a_time_a_hair_under_a_whole_minute_is_not_written_with_sixty_seconds():
    """A sum of sector times is not a whole number of milliseconds: 119.9996 s read 1:60.000."""
    from lfs_telemetry.studio.widgets._format import format_lap_time_s

    assert format_lap_time_s(119.9996) == "2:00.000"
    assert format_lap_time_s(59.9996) == "1:00.000"
    assert format_lap_time_s(83.4567) == "1:23.457"
    assert format_lap_time_s(42.5) == "42.500"
    assert format_lap_time_s(None) == EMDASH and format_lap_time_s(float("nan")) == EMDASH
