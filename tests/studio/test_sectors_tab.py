"""The Sectors tab: tiles, a table of sector times and the time lost per sector.

The tab used to draw the sector times as bars from zero (31 to 43 s tall,
with the tenths that matter out of sight) under a paragraph of numbers.
Now the numbers that answer "how did it go" are tiles, the times are a
table with the difference to the best of each column, and the one chart
draws the time lost, where zero means something.

Also kept from before (ERR-21): every lap is named with its number, and
a partial lap is left out and named.
"""

from __future__ import annotations

import sys

import numpy as np
import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

import pyqtgraph as pg
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtTest import QTest

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.theme import SECTOR_COLORS, trace_color
from lfs_telemetry.studio.widgets import sectors_tab
from lfs_telemetry.studio.widgets._format import EMDASH
from lfs_telemetry.studio.widgets.sectors_tab import (
    SectorsTab,
    sector_table,
    sector_tiles,
    sectors_notes_html,
)
from lfs_telemetry.telemetry.sectors import shared_split_distances_m
from tests.studio._tab_fixtures import analysis_lap, bars_of
from tests.studio._workbook_fixtures import FakeLoader, deliver_laps, dispose


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture
def studio(qapp):
    """A Sectors tab whose laps the test delivers by hand: ``(tab, bus, loader)``."""
    bus = SignalBus()
    loader = FakeLoader()
    tab = SectorsTab(loader, bus)
    yield tab, bus, loader
    dispose(tab)


@pytest.fixture(scope="module")
def three_laps():
    return [
        analysis_lap("a.csv", sector_times_s=(20.0, 20.0, 20.0)),
        analysis_lap("b.csv", sector_times_s=(19.0, 21.0, 20.5)),
        analysis_lap("c.csv", sector_times_s=(20.0, 19.5, 20.0)),
    ]


def _tick_labels(tab: SectorsTab) -> list[tuple[float, str]]:
    """The custom ticks of the x-axis: ``[(position, text), ...]``."""
    levels = tab._plot.getAxis("bottom")._tickLevels
    return [(float(x), text) for x, text in levels[0]] if levels else []


def _names(tab: SectorsTab) -> list[str]:
    """The first cell of every row, top to bottom as the table shows them."""
    return [tab._table.item(row, 0).text() for row in range(tab._table.rowCount())]


def _cell(tab: SectorsTab, row: int, column: int) -> tuple[str, str, str]:
    """``(time, difference, mark)`` of a time cell."""
    item = tab._table.item(row, column)
    return (
        item.data(sectors_tab._ROLE_TIME),
        item.data(sectors_tab._ROLE_DELTA),
        item.data(sectors_tab._ROLE_MARK),
    )


def _tile(tab: SectorsTab, key: str) -> tuple[str, str]:
    tile = tab._tiles.tile(key)
    return tile.value_text(), tile.note_text()


def _headers(tab: SectorsTab) -> list[str]:
    return [
        tab._table.horizontalHeaderItem(column).text() for column in range(tab._table.columnCount())
    ]


# ---------------------------------------------------------------------------
# Tiles
# ---------------------------------------------------------------------------


def test_the_tiles_answer_how_it_went(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps)

    # c.csv: 20.0 + 19.5 + 20.0.
    assert _tile(tab, "best") == ("59.500", "L3")
    # Best sectors 19.0 + 19.5 + 20.0, one second under the best lap.
    assert _tile(tab, "theoretical") == ("58.500", tr("sum of the best sectors"))
    assert _tile(tab, "to_find") == ("1.000 s", tr("best sum − theoretical"))
    # Which lap holds each best sector (a tie goes to the lap driven first).
    assert _tile(tab, "s1") == ("19.000 s", "L2")
    assert _tile(tab, "s2") == ("19.500 s", "L3")
    assert _tile(tab, "s3") == ("20.000 s", "L1")
    assert not any(tab._tiles.tile(f"s{n}").isHidden() for n in (1, 2, 3))


def test_the_sector_tiles_follow_the_number_of_sectors(studio, three_laps):
    tab, bus, loader = studio
    two = (1500.0, 1500.0)
    deliver_laps(bus, loader, three_laps)

    deliver_laps(
        bus,
        loader,
        [
            analysis_lap("x.csv", sector_times_s=(30.0, 30.0), sector_lengths_m=two),
            analysis_lap("y.csv", sector_times_s=(29.0, 32.0), sector_lengths_m=two),
        ],
    )

    assert _tile(tab, "s1") == ("29.000 s", "L2")
    assert _tile(tab, "s2") == ("30.000 s", "L1")
    assert tab._tiles.tile("s3").isHidden(), "the third sector of the previous selection"
    assert _headers(tab) == [tr("Lap"), "S1 (s)", "S2 (s)", tr("Sector sum")]


def test_one_line_of_text_says_where_the_sectors_come_from(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps)

    assert tab._summary.text() == tr("{secs} sectors ({src})").format(
        secs=3, src=tr("InSim splits")
    )
    assert tab._summary.text() == sectors_notes_html(sector_table(three_laps))


# ---------------------------------------------------------------------------
# The table
# ---------------------------------------------------------------------------


def test_every_lap_has_a_row_with_its_number_name_and_colour(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps)

    # Named as the Telemetry tab names laps (the file without its extension).
    assert _names(tab) == ["L1 · a", "L2 · b", "L3 · c", tr("Theoretical best")]
    assert "L0" not in "".join(_names(tab))
    colours = [
        QColor(tab._table.item(row, 0).data(Qt.ItemDataRole.DecorationRole)).name()
        for row in range(3)
    ]
    assert colours == [trace_color(0), trace_color(1), trace_color(2)]
    assert _headers(tab) == [tr("Lap"), "S1 (s)", "S2 (s)", "S3 (s)", tr("Sector sum")]
    assert not tab._table.isHidden()


def test_each_cell_is_the_time_and_the_difference_to_the_best_of_its_column(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps)

    best, worst = sectors_tab._BEST, sectors_tab._WORST
    # L1: 20.0, 20.0, 20.0. Sectors as ss.mmm, the lap as m:ss.mmm.
    assert _cell(tab, 0, 1) == ("20.000", "+1.000", worst)
    assert _cell(tab, 0, 2) == ("20.000", "+0.500", "")
    assert _cell(tab, 0, 3) == ("20.000", "", best)
    assert _cell(tab, 0, 4) == ("1:00.000", "+0.500", "")
    # L2: 19.0, 21.0, 20.5.
    assert _cell(tab, 1, 1) == ("19.000", "", best), "the best has no difference to itself"
    assert _cell(tab, 1, 2) == ("21.000", "+1.500", worst)
    assert _cell(tab, 1, 3) == ("20.500", "+0.500", worst)
    assert _cell(tab, 1, 4) == ("1:00.500", "+1.000", worst)
    # L3: 20.0, 19.5, 20.0. Laps that tie are marked alike.
    assert _cell(tab, 2, 1) == ("20.000", "+1.000", worst)
    assert _cell(tab, 2, 2) == ("19.500", "", best)
    assert _cell(tab, 2, 3) == ("20.000", "", best)
    assert _cell(tab, 2, 4) == ("59.500", "", best)


def test_a_millisecond_is_not_a_tie_even_on_a_long_lap():
    assert sectors_tab._marks(np.array([140.0, 140.001]), [True, True]) == [sectors_tab._BEST, ""]


def test_numeric_columns_share_the_width_and_remain_reachable_on_small_screens(
    studio, three_laps, qapp
):
    tab, bus, loader = studio
    deliver_laps(bus, loader, three_laps)
    tab.resize(1100, 750)
    tab.show()
    qapp.processEvents()
    grid = tab._table
    assert grid.columnWidth(0) < grid.width() / 2
    assert grid.horizontalScrollBar().maximum() == 0
    tab.resize(550, 750)
    qapp.processEvents()
    assert grid.horizontalScrollBarPolicy() == Qt.ScrollBarPolicy.ScrollBarAsNeeded
    assert all(
        grid.columnWidth(k) >= grid.sizeHintForColumn(k) for k in range(1, grid.columnCount())
    )
    assert grid.item(0, 1).data(Qt.ItemDataRole.AccessibleTextRole) == "20.000 +1.000"


def test_the_last_row_is_the_theoretical_best(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps)

    total = sectors_tab._TOTAL
    assert _names(tab)[-1] == tr("Theoretical best")
    assert _cell(tab, 3, 1) == ("19.000", "", total)
    assert _cell(tab, 3, 2) == ("19.500", "", total)
    assert _cell(tab, 3, 3) == ("20.000", "", total)
    # ... and what it is under the best lap.
    assert _cell(tab, 3, 4) == ("58.500", "\u22121.000", total)


def test_a_click_on_a_column_title_sorts_by_it_and_the_theoretical_best_stays_last(
    studio, three_laps
):
    tab, bus, loader = studio
    deliver_laps(bus, loader, three_laps)
    assert tab._table.isSortingEnabled()
    last = tr("Theoretical best")

    tab._table.sortItems(2, Qt.SortOrder.AscendingOrder)  # S2: 20.0, 21.0, 19.5
    assert _names(tab) == ["L3 · c", "L1 · a", "L2 · b", last]

    tab._table.sortItems(2, Qt.SortOrder.DescendingOrder)
    assert _names(tab) == ["L2 · b", "L1 · a", "L3 · c", last]

    tab._table.sortItems(4, Qt.SortOrder.AscendingOrder)  # lap: 60.0, 60.5, 59.5
    assert _names(tab) == ["L3 · c", "L1 · a", "L2 · b", last]

    tab._table.sortItems(0, Qt.SortOrder.DescendingOrder)  # by lap number
    assert _names(tab) == ["L3 · c", "L2 · b", "L1 · a", last]

    # A new selection is listed in the order of the stint again.
    deliver_laps(bus, loader, three_laps[:2])
    assert _names(tab) == ["L1 · a", "L2 · b", last]


def test_largest_sector_loss_tracks_the_lap_when_sorting_and_clicking(studio, three_laps, qapp):
    tab, bus, loader = studio
    deliver_laps(bus, loader, three_laps)
    tab.resize(1100, 750)
    tab.show()
    qapp.processEvents()
    grid = tab._table
    # L2 is 1 s behind the best actual lap but 2 s behind the theoretical lap.
    initial = tab._loss.text()
    assert "L2" in initial and "S2 +1.500 s" in initial and "75 %" in initial
    assert SECTOR_COLORS[1] in initial
    grid.sortItems(2, Qt.SortOrder.AscendingOrder)
    assert grid.currentRow() == 2 and tab._loss.text() == initial

    point = grid.visualItemRect(grid.item(0, 2)).center()
    QTest.mouseClick(grid.viewport(), Qt.MouseButton.LeftButton, pos=point)
    assert "L3" in tab._loss.text() and "S1 +1.000 s" in tab._loss.text()
    assert "100 %" in tab._loss.text()
    assert tab._chart_laps == three_laps
    grid.setCurrentCell(3, 0)
    assert tab._loss.text() == tr("Select a lap in the table.")


def test_late_arrivals_refresh_the_gap_for_the_file_the_user_picked(studio, three_laps):
    tab, bus, loader = studio
    bus.laps_selected.emit([lap.source_path for lap in three_laps])
    for lap in three_laps[::2]:
        loader.lap_loaded.emit(lap.source_path, lap)
    tab._table.setCurrentCell(0, 0)
    assert "S2 +0.500 s" in tab._loss.text()
    loader.lap_loaded.emit(three_laps[1].source_path, three_laps[1])
    assert tab._table.currentRow() == 0
    assert "L1" in tab._loss.text() and "S1 +1.000 s" in tab._loss.text()
    assert "67 %" in tab._loss.text()


def test_a_lap_matching_all_best_sectors_has_no_loss_percentage(studio, three_laps):
    tab, bus, loader = studio
    deliver_laps(bus, loader, [three_laps[0], analysis_lap("d.csv", sector_times_s=(19, 19, 19))])
    assert tr("Matches the best in every sector.") in tab._loss.text()
    assert "%" not in tab._loss.text()


def test_laps_with_their_own_number_show_it(studio):
    tab, bus, loader = studio
    # The number of a lap in its session is the one in its file name.
    laps = [
        analysis_lap("run_lap03.csv"),
        analysis_lap("run_lap07.csv", sector_times_s=(19.0, 20.0, 20.0)),
    ]

    deliver_laps(bus, loader, laps)

    assert [label for _x, label in _tick_labels(tab)] == ["L3", "L7"]
    assert _names(tab)[:2] == ["L3 · run_lap03", "L7 · run_lap07"]
    assert _tile(tab, "best") == ("59.000", "L7")
    assert "L7" in tab._loss.text()


# ---------------------------------------------------------------------------
# The chart: time lost to the best of each sector
# ---------------------------------------------------------------------------


def test_the_bars_are_the_time_lost_to_the_best_sector(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps)

    bars = bars_of(tab._plot)
    assert len(bars) == 3, "one group of bars per sector"
    lost = np.array([[1.0, 0.5, 0.0], [0.0, 1.5, 0.5], [1.0, 0.0, 0.0]])
    for index, item in enumerate(bars):
        np.testing.assert_allclose(item.opts["height"], lost[:, index], atol=1e-9)
        colours = {brush.color().name() for brush in item.opts["brushes"]}
        assert colours == {QColor(SECTOR_COLORS[index]).name()}
    # The clusters sit on the lap positions the ticks label.
    centres = np.mean([item.opts["x"] for item in bars], axis=0)
    np.testing.assert_allclose(centres, [0.0, 1.0, 2.0])
    assert _tick_labels(tab) == [(0.0, "L1"), (1.0, "L2"), (2.0, "L3")]
    assert tab._plot.getAxis("bottom").autoSIPrefix is False, 'no "(x0.001)"'
    assert not tab._chart_box.isHidden()


def test_the_chart_has_one_scale_that_starts_at_zero(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps)

    _x_range, (y_low, y_high) = tab._plot.getViewBox().viewRange()
    assert y_low == pytest.approx(0.0), "zero is the best: the bars start there"
    assert 1.5 < y_high <= 2.0, "fitted to the 1.5 s of the worst sector"
    assert pg.InfiniteLine not in {type(item) for item in tab._plot.items}


def test_small_sector_losses_keep_a_common_zero_and_the_recorded_values(studio):
    tab, bus, loader = studio
    deliver_laps(
        bus,
        loader,
        [
            analysis_lap("a.csv"),
            analysis_lap("b.csv", sector_times_s=(20.01, 20.02, 20.03)),
        ],
    )
    low, high = tab._plot.getViewBox().viewRange()[1]
    assert low == 0 and 0.03 < high <= 0.1
    assert _cell(tab, 1, 2)[1] == "+0.020"
    np.testing.assert_allclose(tab._chart_columns["S2 Δt [s]"], [0, 0.02], atol=1e-6)


def test_the_legend_is_outside_the_plot(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps)

    assert tab._plot.legend is None
    text = tab._legend.text()
    for index in range(3):
        assert f"S{index + 1}" in text and SECTOR_COLORS[index] in text
    assert tr("outline: a lap that does not count for the best") not in text
    assert tab._chart_title.text() == tr("Time lost to the best of each sector ({unit})").format(
        unit="s"
    )


def test_few_bars_have_their_value_written_on_them(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps)

    texts = [item.toPlainText() for item in tab._plot.items if isinstance(item, pg.TextItem)]
    assert len(texts) == 9
    assert texts.count(tr("best")) == 4, "19.0, 19.5 and both 20.0 of the third sector"
    assert {"+1.000", "+0.500", "+1.500"} <= set(texts)

    # Twenty laps would be sixty texts on top of each other: none, the table has them.
    many = [analysis_lap(f"m_lap{n:02d}.csv") for n in range(1, 21)]
    deliver_laps(bus, loader, many)
    assert not [item for item in tab._plot.items if isinstance(item, pg.TextItem)]
    labels = [text for _x, text in _tick_labels(tab)]
    assert labels[0] == "L1" and len(labels) == 20


def test_one_lap_has_a_table_and_no_chart(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps[:1])

    assert _names(tab) == ["L1 · a", tr("Theoretical best")]
    assert _cell(tab, 0, 4) == ("1:00.000", "", sectors_tab._BEST)
    assert _tile(tab, "to_find") == ("0.000 s", tr("best sum − theoretical"))
    # Nothing to compare it with: no axes without bars.
    assert tab._chart_box.isHidden() and bars_of(tab._plot) == []
    assert tr("Select two or more laps to see where each one loses time.") in tab._summary.text()
    assert tr("Two flying laps are needed for comparison.") in tab._loss.text()


# ---------------------------------------------------------------------------
# Partial data
# ---------------------------------------------------------------------------


def test_a_partial_lap_is_left_out_and_named(studio, three_laps):
    tab, bus, loader = studio
    # Stopped half-way through the second sector: 500 m in 10 s. (Named to
    # come second however the stint orders laps that say nothing else.)
    partial = analysis_lap(
        "ab_partial.csv", sector_times_s=(20.0, 10.0), sector_lengths_m=(1000.0, 500.0)
    )
    laps = [three_laps[0], partial, three_laps[1], three_laps[2]]

    assert shared_split_distances_m(laps) == pytest.approx([1000.0, 2000.0])
    deliver_laps(bus, loader, laps)

    table = sector_table(laps)
    assert table is not None
    assert table.numbers == [1, 3, 4] and table.skipped == [2]
    # Its 10 s "second sector" is not the best second sector.
    np.testing.assert_allclose(table.best, [19.0, 19.5, 20.0])
    assert table.theoretical_best_s == pytest.approx(58.5)
    text = tab._summary.text()
    assert tr("Not shown (no complete set of sector times): {laps}").format(laps="L2") in text
    assert [label for _x, label in _tick_labels(tab)] == ["L1", "L3", "L4"]
    assert _names(tab)[:3] == ["L1 · a", "L3 · b", "L4 · c"]
    assert "L3" in tab._loss.text() and "S2 +1.500 s" in tab._loss.text()
    # The colours are still those of the selection: b.csv was selected third.
    assert table.colours == [trace_color(0), trace_color(2), trace_color(3)]


def test_without_splits_every_lap_is_cut_in_three(studio):
    tab, bus, loader = studio
    laps = [
        analysis_lap("a.csv", sector_times_s=(20.0, 20.0, 20.0), with_splits=False),
        analysis_lap("b.csv", sector_times_s=(19.0, 21.0, 20.5), with_splits=False),
    ]
    assert shared_split_distances_m(laps) is None

    deliver_laps(bus, loader, laps)

    assert tab._summary.text() == tr("{secs} sectors ({src})").format(
        secs=3, src=tr("equal distances")
    )
    table = sector_table(laps)
    assert table is not None and not table.from_insim
    np.testing.assert_allclose(table.times, [[20.0, 20.0, 20.0], [19.0, 21.0, 20.5]])
    assert _cell(tab, 1, 1)[0] == "19.000"


def test_laps_without_position_say_so(studio, three_laps):
    tab, bus, loader = studio
    deliver_laps(bus, loader, three_laps)
    lap = analysis_lap("nopos.csv", with_position=False)

    deliver_laps(bus, loader, [lap])

    assert tab._summary.text() == tr("Sectors unavailable (no usable distance/time data).")
    assert bars_of(tab._plot) == []
    # Neither an empty table nor empty axes, and no figure of the laps before.
    assert tab._table.isHidden() and tab._table.rowCount() == 0
    assert tab._chart_box.isHidden()
    assert _tile(tab, "best") == (EMDASH, "") and _tile(tab, "s2") == (EMDASH, "")


def test_a_new_selection_does_not_keep_the_previous_times(studio, three_laps):
    tab, bus, loader = studio
    deliver_laps(bus, loader, three_laps)
    assert bars_of(tab._plot) and tab._table.rowCount() == 4

    bus.laps_selected.emit([analysis_lap("other.csv").source_path])

    assert tab._summary.text() == tr("Loading {n} lap(s)…").format(n=1)
    assert bars_of(tab._plot) == []
    assert _tick_labels(tab) == []
    assert tab._table.rowCount() == 0 and tab._table.isHidden()
    assert tab._loss.isHidden() and tab._loss.text() == ""
    assert all(_tile(tab, key) == (EMDASH, "") for key in ("best", "theoretical", "to_find", "s1"))

    bus.laps_selected.emit([])
    assert tab._summary.text() == tr("No laps selected.")


# ---------------------------------------------------------------------------
# Which laps set the best sectors, and in which order the laps are listed
# ---------------------------------------------------------------------------


def test_a_lap_from_the_grid_sets_no_best_sector(studio, three_laps):
    tab, bus, loader = studio
    # Its second sector is the quickest of all four laps.
    grid = analysis_lap("0_grid.csv", sector_times_s=(25.0, 18.0, 20.25), standing_start=True)
    assert grid.is_race_start and not grid.is_flying
    laps = [grid, *three_laps]

    deliver_laps(bus, loader, laps)

    table = sector_table(laps)
    assert table is not None
    assert table.numbers == [1, 2, 3, 4] and table.competing == [False, True, True, True]
    assert "L3" in tab._loss.text() and "75 %" in tab._loss.text()
    tab._table.setCurrentCell(0, 1)
    assert tr("Not a flying lap. Excluded from the comparison.") in tab._loss.text()
    assert "%" not in tab._loss.text()
    np.testing.assert_allclose(table.best, [19.0, 19.5, 20.0])
    assert _tile(tab, "theoretical")[0] == "58.500"
    assert _tile(tab, "s2") == ("19.500 s", "L4"), "not the 18.0 of the lap from the grid"
    # Shown with its times, dimmed, none of them marked as a best: it can
    # even be under the best of a column.
    off = sectors_tab._OFF
    assert _cell(tab, 0, 1) == ("25.000", "+6.000", off)
    assert _cell(tab, 0, 2) == ("18.000", "\u22121.500", off)
    assert _cell(tab, 0, 4) == ("1:03.250", "+3.750", off)
    assert tab._summary.text().endswith(
        tr("Not counted for the best sectors (not flying laps): {laps}").format(laps="L1")
    )
    # Its bars are drawn, as outlines, and they do not set the scale: the
    # 6 s of its first sector would flatten the tenths of the others.
    first, second, _third = bars_of(tab._plot)
    assert len(first.opts["x"]) == 4
    assert first.opts["height"][0] == pytest.approx(6.0)
    assert second.opts["height"][0] == pytest.approx(-1.5)
    alphas = [brush.color().alpha() for brush in first.opts["brushes"]]
    assert alphas[0] < 80 and alphas[1:] == [255, 255, 255]
    _x_range, (y_low, y_high) = tab._plot.getViewBox().viewRange()
    assert y_low == pytest.approx(0.0) and y_high <= 2.0
    assert tr("outline: a lap that does not count for the best") in tab._legend.text()


def test_without_a_flying_lap_there_is_no_best_to_add_up(studio):
    tab, bus, loader = studio
    grid = analysis_lap("grid.csv", sector_times_s=(25.0, 20.0, 20.0), standing_start=True)

    deliver_laps(bus, loader, [grid])

    assert tr("Not counted for the best sectors (not flying laps): {laps}").format(laps="L1") in (
        tab._summary.text()
    )
    for key in ("best", "theoretical", "to_find", "s1", "s2", "s3"):
        assert _tile(tab, key) == (EMDASH, ""), key
    # Its times are there; there is nothing to give a difference to.
    assert _cell(tab, 0, 1) == ("25.000", "", sectors_tab._OFF)
    assert _cell(tab, 0, 4) == ("1:05.000", "", sectors_tab._OFF)
    assert _cell(tab, 1, 1)[0] == EMDASH and _cell(tab, 1, 4)[:2] == (EMDASH, "")
    assert tab._chart_box.isHidden() and bars_of(tab._plot) == []


def test_a_lap_that_says_it_is_not_a_flying_lap_is_believed(three_laps, monkeypatch):
    # A lap that can tell (a session file, a lap cut short) says so itself.
    quick = three_laps[1]
    monkeypatch.setattr(
        type(quick), "is_flying", property(lambda lap: lap is not quick), raising=False
    )

    table = sector_table(three_laps)

    assert table is not None and table.competing == [True, False, True]
    np.testing.assert_allclose(table.best, [20.0, 19.5, 20.0])  # not its 19.0
    assert table.not_competing == [2]
    assert table.best_rows == [0, 2, 0]
    assert sector_tiles(table)["s1"] == ("20.000 s", "L1")


def test_the_laps_are_listed_in_the_order_of_the_stint(studio, three_laps, monkeypatch):
    tab, bus, loader = studio
    # A stint that puts the laps in another order than the selection.
    monkeypatch.setattr(sectors_tab, "stint_view", lambda laps: (list(reversed(laps)), [1, 2, 3]))

    deliver_laps(bus, loader, three_laps)

    assert _names(tab)[:3] == ["L1 · c", "L2 · b", "L3 · a"]
    assert [_cell(tab, row, 1)[0] for row in range(3)] == ["20.000", "19.000", "20.000"]
    np.testing.assert_allclose(bars_of(tab._plot)[1].opts["height"], [0.0, 1.5, 0.5], atol=1e-9)
    # Each lap keeps the colour of its place in the selection.
    table = sector_table(three_laps)
    assert table is not None
    assert table.colours == [trace_color(2), trace_color(1), trace_color(0)]


def test_laps_that_make_no_stint_are_still_shown(studio, three_laps, monkeypatch):
    tab, bus, loader = studio

    def refuse(_laps):
        raise ValueError("no stint from these laps")

    monkeypatch.setattr(sectors_tab.StintTelemetry, "from_laps", refuse)

    deliver_laps(bus, loader, three_laps)

    assert _names(tab)[:3] == ["L1 · a", "L2 · b", "L3 · c"]
    assert len(bars_of(tab._plot)) == 3
