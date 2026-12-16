"""The Sectors tab names the laps and keeps partial laps out (ERR-21).

Every lap used to be labelled "L0", in the header and under the bars: the
tab read a lap number nothing provided.
"""

from __future__ import annotations

import sys

import numpy as np
import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets.sectors_tab import (
    SectorsTab,
    sector_table,
    shared_boundaries,
)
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


def test_every_lap_gets_its_own_label(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps)

    text = tab._summary.text()
    lap_lines = text.split("<br/>")[1:]
    assert [line.split("  ·  ")[0] for line in lap_lines] == ["L1", "L2", "L3"]
    assert "L0" not in text
    assert _tick_labels(tab) == [(0.0, "L1"), (1.0, "L2"), (2.0, "L3")]
    assert tab._plot.getAxis("bottom").autoSIPrefix is False, 'no "Lap # (x0.001)"'


def test_the_header_shows_the_sector_times_and_the_best_of_each(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps)

    header, first, second, third = tab._summary.text().split("<br/>")
    assert header == tr(
        "<b>{n}</b> lap(s) · <b>{secs}</b> sectors ({src}) · theoretical best <b>{best} s</b>",
    ).format(n=3, secs=3, src=tr("InSim splits"), best="58.500")
    best = "<b style='color:#7ed957'>{}</b>"
    assert first.split("  ·  ") == [
        "L1",
        "S1=20.000",
        "S2=20.000",
        "S3=" + best.format("20.000"),
        "Σ=60.000",
    ]
    assert second.split("  ·  ") == [
        "L2",
        "S1=" + best.format("19.000"),
        "S2=21.000",
        "S3=20.500",
        "Σ=60.500",
    ]
    assert third.split("  ·  ")[2] == "S2=" + best.format("19.500")


def test_the_bars_are_the_sector_times(studio, three_laps):
    tab, bus, loader = studio

    deliver_laps(bus, loader, three_laps)

    bars = bars_of(tab._plot)
    assert len(bars) == 3, "one group of bars per sector"
    expected = np.array([[20.0, 20.0, 20.0], [19.0, 21.0, 20.5], [20.0, 19.5, 20.0]])
    for index, item in enumerate(bars):
        np.testing.assert_allclose(item.opts["height"], expected[:, index])
    # The clusters sit on the lap positions the ticks label.
    centres = np.mean([item.opts["x"] for item in bars], axis=0)
    np.testing.assert_allclose(centres, [0.0, 1.0, 2.0])


def test_laps_with_their_own_number_show_it(studio):
    tab, bus, loader = studio
    laps = [analysis_lap("x.csv"), analysis_lap("y.csv", sector_times_s=(19.0, 20.0, 20.0))]
    for lap, number in zip(laps, (3, 7), strict=True):
        lap.summary["lap_index"] = number

    deliver_laps(bus, loader, laps)

    assert [label for _x, label in _tick_labels(tab)] == ["L3", "L7"]
    assert "L3  ·  " in tab._summary.text() and "L7  ·  " in tab._summary.text()


def test_a_partial_lap_is_left_out_and_named(studio, three_laps):
    tab, bus, loader = studio
    # Stopped half-way through the second sector: 500 m in 10 s.
    partial = analysis_lap(
        "partial.csv", sector_times_s=(20.0, 10.0), sector_lengths_m=(1000.0, 500.0)
    )
    laps = [three_laps[0], partial, three_laps[1], three_laps[2]]

    assert shared_boundaries(laps) == pytest.approx([1000.0, 2000.0])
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


def test_without_splits_every_lap_is_cut_in_three(studio):
    tab, bus, loader = studio
    laps = [
        analysis_lap("a.csv", sector_times_s=(20.0, 20.0, 20.0), with_splits=False),
        analysis_lap("b.csv", sector_times_s=(19.0, 21.0, 20.5), with_splits=False),
    ]
    assert shared_boundaries(laps) is None

    deliver_laps(bus, loader, laps)

    header = tab._summary.text().split("<br/>")[0]
    assert tr("uniform ×{n}").format(n=3) in header
    table = sector_table(laps)
    assert table is not None and not table.from_insim
    np.testing.assert_allclose(table.times, [[20.0, 20.0, 20.0], [19.0, 21.0, 20.5]])


def test_laps_without_position_say_so(studio):
    tab, bus, loader = studio
    lap = analysis_lap("nopos.csv", with_position=False)

    deliver_laps(bus, loader, [lap])

    assert tab._summary.text() == tr("Sectors unavailable (no usable distance/time data).")
    assert bars_of(tab._plot) == []


def test_a_new_selection_does_not_keep_the_previous_bars(studio, three_laps):
    tab, bus, loader = studio
    deliver_laps(bus, loader, three_laps)
    assert bars_of(tab._plot)

    bus.laps_selected.emit([analysis_lap("other.csv").source_path])

    assert tab._summary.text() == tr("Loading {n} lap(s)…").format(n=1)
    assert bars_of(tab._plot) == []
    assert _tick_labels(tab) == []

    bus.laps_selected.emit([])
    assert tab._summary.text() == tr("No laps selected.")
