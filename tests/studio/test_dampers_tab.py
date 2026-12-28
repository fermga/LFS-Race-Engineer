"""The Dampers tab draws and prints what the histogram module computes.

Four histograms that are read against each other: one scale for the
four, the samples beyond the range in a bar of their own instead of a
false peak at ±200 mm/s, the regions named, a table of figures under
each plot and a legend that says which lap is which.

Kept from before (ERR-27): the bars are shares of the samples, not raw
counts (so a second, longer lap does not tower over the first), the four
quadrant shares are all given, and the help places the low/high speed
split where the tab does.
"""

from __future__ import annotations

import re
import sys
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage, QTextDocumentFragment
from PySide6.QtWidgets import QScrollArea, QToolBar, QToolButton

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.theme import (
    COMPARE_OUTLINE_COLOR,
    MUTED_COLOR,
    WHEEL_COLORS,
    current_skin,
)
from lfs_telemetry.studio.widgets import _chart_export, help_dialog
from lfs_telemetry.studio.widgets.dampers_tab import (
    DampersTab,
    histogram_table_html,
    own_percent,
    shared_share_range,
)
from lfs_telemetry.telemetry.damper_histogram import (
    DEFAULT_BIN_WIDTH_MPS,
    DEFAULT_LOW_SPEED_MPS,
    damper_histogram,
)
from tests.studio._workbook_fixtures import FakeLoader, deliver_laps, dispose, make_lap

WHEELS = ("FL", "FR", "RL", "RR")


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture
def studio(qapp):
    """A Dampers tab whose laps the test delivers by hand: ``(tab, bus, loader)``."""
    bus = SignalBus()
    loader = FakeLoader()
    tab = DampersTab(loader, bus)
    yield tab, bus, loader
    dispose(tab)


def _speeds(seed: int, kerbs: int = 0) -> np.ndarray:
    """Damper speeds (m/s): mostly slow, with kerb strikes on both sides.

    ``kerbs`` adds that many samples beyond the range of the histogram
    (+350 mm/s), as a lap over the kerbs has.
    """
    rng = np.random.default_rng(seed)
    return np.concatenate(
        [
            rng.normal(0.006, 0.008, 3000),
            rng.normal(0.070, 0.015, 300),
            rng.normal(-0.055, 0.012, 250),
            np.full(kerbs, 0.350),
        ]
    )


def _lap(name: str, speeds: dict[str, np.ndarray]):
    """A lap whose damper-speed channels are exactly ``speeds``."""
    n = len(next(iter(speeds.values())))
    extra = {f"wheel_{corner}_susp_speed_mps": values for corner, values in speeds.items()}
    return make_lap(name, n=n, columns=[], extra=extra)


@pytest.fixture(scope="module")
def lap_a():
    return _lap("a.csv", {corner: _speeds(seed) for seed, corner in enumerate(WHEELS, start=1)})


def _core(lap, corner: str, **options):
    return damper_histogram(lap.enriched[f"wheel_{corner}_susp_speed_mps"], **options)


def _cells(text: str) -> list[str]:
    """The cells of the table under a histogram, row by row."""
    return re.findall(r"<td[^>]*>([^<]*)</td>", text)


def _comparison(tab: DampersTab) -> str:
    return " ".join(QTextDocumentFragment.fromHtml(tab._comparison.text()).toPlainText().split())


def _beyond_texts(tile) -> list[str]:
    """What is written on the bars of the samples beyond the range: rebound, bump."""
    return [label.toPlainText() for label in tile._beyond_labels]


def _region_names(tile) -> list[tuple[float, str]]:
    """The names over the plot and the speed each is centred on."""
    levels = tile._plot.getAxis("top")._tickLevels or [[]]
    return [(float(x), str(text)) for x, text in levels[0]]


def _y_range(tile) -> tuple[float, float]:
    low, high = tile._plot.getViewBox().viewRange()[1]
    return float(low), float(high)


# ---------------------------------------------------------------------------
# One lap
# ---------------------------------------------------------------------------


def test_the_defaults_are_the_ones_of_the_histogram_module(studio):
    tab, _bus, _loader = studio

    assert tab._lo_spin.value() == pytest.approx(DEFAULT_LOW_SPEED_MPS * 1000.0) == 25.0
    assert tab._lo_spin.suffix() == " mm/s"
    assert tab._bin_width_mps == DEFAULT_BIN_WIDTH_MPS == 0.005


def test_the_legend_and_the_messages_have_lines_of_their_own(studio):
    # In the toolbar, a text naming two capture files did not fit and the
    # toolbar hid it altogether.
    tab, _bus, _loader = studio

    for label in (tab._legend, tab._caption):
        assert not isinstance(label.parentWidget(), QToolBar)
        assert label.wordWrap()
    assert tab.layout().indexOf(tab._legend) == 1, "right under the toolbar"
    assert tab.layout().indexOf(tab._caption) == 2
    assert tab._caption.text() == tr("No lap loaded.") and tab._legend.isHidden()


def test_the_bars_are_the_share_of_samples_per_bin(studio, lap_a):
    tab, bus, loader = studio

    deliver_laps(bus, loader, [lap_a])

    for corner in WHEELS:
        core = _core(lap_a, corner)
        tile = tab._tiles[corner]
        bars = tile._bars
        assert bars is not None
        # 80 bars of 5 mm/s, rebound on the left and bump on the right.
        np.testing.assert_allclose(bars.opts["x"], core.bins * 1000.0)
        assert len(bars.opts["x"]) == 80
        assert bars.opts["x"][0] == pytest.approx(-197.5) and bars.opts["x"][-1] == 197.5
        np.testing.assert_allclose(bars.opts["height"], own_percent(core))
        assert bars.opts["width"] == pytest.approx(5.0 * 0.9)
        # With what is beyond the range, the bars are every sample.
        beyond = core.beyond_rebound_pct + core.beyond_bump_pct
        assert float(np.sum(bars.opts["height"])) + beyond == pytest.approx(100.0)
        # The low-speed boundary is drawn where the histogram puts it.
        assert tile._low_left.value() == pytest.approx(-25.0)
        assert tile._low_right.value() == pytest.approx(25.0)
    assert tab._caption.isHidden(), "nothing is missing: no message"
    assert "A: a" in tab._legend.text() and not tab._legend.isHidden()
    assert "B:" not in tab._legend.text()


def test_the_four_histograms_share_one_scale(studio, lap_a):
    tab, bus, loader = studio
    # The rear right moves half as much: its histogram is twice as tall
    # around zero. On a scale of its own it looked like the others.
    speeds = {corner: _speeds(seed) for seed, corner in enumerate(WHEELS, start=1)}
    speeds["RR"] = speeds["RR"] * 0.5
    lap = _lap("stiff_rear.csv", speeds)

    deliver_laps(bus, loader, [lap])

    cores = [_core(lap, corner) for corner in WHEELS]
    tops = [float(own_percent(core).max()) for core in cores]
    assert max(tops) == tops[3] > 1.5 * tops[0]
    wanted = shared_share_range(cores)
    y_ranges = {_y_range(tab._tiles[corner]) for corner in WHEELS}
    x_ranges = {
        tuple(round(v, 6) for v in tab._tiles[corner]._plot.getViewBox().viewRange()[0])
        for corner in WHEELS
    }
    assert y_ranges == {wanted}, "one y scale: the highest bar of the four, rounded up"
    assert wanted[0] == 0.0 and wanted[1] >= max(tops) and wanted[1] == round(wanted[1])
    assert len(x_ranges) == 1, "and one x range"
    (x_low, x_high) = next(iter(x_ranges))
    assert x_low == -x_high and x_high > 200.0


def test_what_is_beyond_the_range_has_a_bar_of_its_own(studio):
    tab, bus, loader = studio
    # A lap over the kerbs: a third as many samples again beyond +200 mm/s.
    lap = _lap(
        "kerbs.csv", {corner: _speeds(seed, kerbs=1200) for seed, corner in enumerate(WHEELS)}
    )

    deliver_laps(bus, loader, [lap])

    for corner in WHEELS:
        core = _core(lap, corner)
        tile = tab._tiles[corner]
        assert core.beyond_bump_pct > 20.0, "precondition"
        # The last bin of the histogram holds them all...
        assert core.percent[-1] > 20.0
        # ... the last bar drawn only its own 5 mm/s: no false peak at +200.
        assert tile._bars.opts["height"][-1] < 1.0
        # They are drawn apart: after a gap, hatched, with their share written on them.
        beyond = tile._beyond
        np.testing.assert_allclose(beyond.opts["x"], [-215.0, 215.0])
        np.testing.assert_allclose(
            beyond.opts["height"], [core.beyond_rebound_pct, core.beyond_bump_pct]
        )
        gap = (215.0 - beyond.opts["width"] / 2.0) - 200.0
        assert gap >= 5.0 and beyond.opts["width"] <= 15.0
        assert beyond.opts["brush"].style() == Qt.BrushStyle.BDiagPattern
        assert _beyond_texts(tile) == [
            f"{core.beyond_rebound_pct:.1f} %",
            f"{core.beyond_bump_pct:.1f} %",
        ]
        # ... and they do not set the scale: one kerb strike does not
        # flatten the distribution.
        _low, high = _y_range(tile)
        assert high < 20.0 and high >= float(own_percent(core).max())
        ticks = tile._plot.getAxis("bottom")._tickLevels[0]
        assert ticks[0] == (-215.0, "<−200") and ticks[-1] == (215.0, ">200")
        assert [value for value, _text in ticks[1:-1]] == [-150, -100, -50, 0, 50, 100, 150]


def test_overflow_labels_fit_beside_the_bars_in_a_shallow_plot(studio, qapp):
    tab, bus, loader = studio
    tab.resize(810, 570)
    tab.show()
    a = _lap("a.csv", dict.fromkeys(WHEELS, _speeds(2, 450)))
    b = _lap("b.csv", dict.fromkeys(WHEELS, -_speeds(3, 1400)))
    deliver_laps(bus, loader, [a, b])
    qapp.processEvents()
    tile = tab._tiles["FL"]
    bounds = tile._plot.getViewBox().sceneBoundingRect().adjusted(-1, -1, 1, 1)
    for label in tile._beyond_labels:
        assert bounds.contains(label.sceneBoundingRect())
        assert abs(label.pos().x()) < abs(tile._beyond.opts["x"][0])


def test_the_regions_are_named_over_each_plot(studio, lap_a):
    tab, bus, loader = studio

    deliver_laps(bus, loader, [lap_a])

    for corner in WHEELS:
        assert _region_names(tab._tiles[corner]) == [
            (-112.5, tr("high rebound")),
            (0.0, tr("low")),
            (112.5, tr("high bump")),
        ]

    # They follow the boundary: the high-speed regions start further out.
    tab._lo_spin.setValue(50.0)
    assert [x for x, _name in _region_names(tab._tiles["FL"])] == [-125.0, 0.0, 125.0]


def test_the_axis_titles_can_be_read(studio, lap_a):
    tab, bus, loader = studio

    deliver_laps(bus, loader, [lap_a])

    plot = tab._tiles["FL"]._plot
    left, bottom = plot.getAxis("left"), plot.getAxis("bottom")
    assert left.labelText == tr("% of samples")
    assert bottom.labelText == tr("damper speed ({unit})").format(unit="mm/s")
    for axis in (left, bottom):
        # In the colour of the text, not in the muted grey they were lost in.
        assert axis.labelStyle["color"] == current_skin().ink != MUTED_COLOR
        assert axis.labelStyle["font-size"] == "9pt"
        assert axis.autoSIPrefix is False


def test_low_and_high_speed_bars_have_two_shades(studio, lap_a):
    tab, bus, loader = studio

    deliver_laps(bus, loader, [lap_a])

    tile = tab._tiles["FL"]
    full = QColor(WHEEL_COLORS["FL"]).name()
    light = QColor(WHEEL_COLORS["FL"]).lighter(140).name()
    colours = [QColor(brush).name() for brush in tile._bars.opts["brushes"]]
    centres = tile._bars.opts["x"]
    assert {c for c, x in zip(colours, centres, strict=True) if abs(x) > 25.0} == {full}
    assert {c for c, x in zip(colours, centres, strict=True) if abs(x) < 25.0} == {light}
    assert not np.isclose(np.abs(centres), 25.0).any(), "no bar sits on the boundary"


def test_the_table_under_a_histogram_holds_the_core_numbers(studio, lap_a):
    tab, bus, loader = studio

    deliver_laps(bus, loader, [lap_a])

    for corner in WHEELS:
        core = _core(lap_a, corner)
        text = tab._tiles[corner]._summary.text()
        assert text == histogram_table_html(core)
        assert text.startswith("<table"), "a table, not sentences"
        # Rows: rebound, then bump (as on the chart, left to right).
        # Columns: mean speed, low-speed share, high-speed share.
        assert _cells(text) == [
            "",
            tr("Rebound"),
            f"{core.rebound_avg_mps * 1000.0:.1f}",
            f"{core.rebound_low_pct:.1f}",
            f"{core.rebound_high_pct:.1f}",
            tr("Bump"),
            f"{core.bump_avg_mps * 1000.0:.1f}",
            f"{core.bump_low_pct:.1f}",
            f"{core.bump_high_pct:.1f}",
        ]
        headers = re.findall(r"<th[^>]*>([^<]*)</th>", text)
        assert headers == [
            tr("Mean ({unit})").format(unit="mm/s"),
            tr("Low speed") + " (%)",
            tr("High speed") + " (%)",
        ]
        assert text.count("<td align='center'") == 6, "each value aligned with its header"
        assert "<i>" not in text and "<b>" not in text, "one font, the one of the rest"
        # The four quadrants printed are the whole histogram.
        shares = [float(_cells(text)[index]) for index in (3, 4, 7, 8)]
        assert sum(shares) == pytest.approx(100.0, abs=0.2)
        # ... and each one is the sum of the bars of its colour and side.
        bars = tab._tiles[corner]._bars
        x, height = bars.opts["x"], bars.opts["height"]
        assert shares[0] == pytest.approx(height[(x < 0.0) & (x > -25.0)].sum(), abs=0.05)
        assert shares[2] == pytest.approx(height[(x > 0.0) & (x < 25.0)].sum(), abs=0.05)


def test_standing_samples_are_reported_apart(studio, lap_a):
    tab, bus, loader = studio
    moving = lap_a.enriched["wheel_FL_susp_speed_mps"].to_numpy()
    with_stop = np.concatenate([moving, np.zeros(1500)])  # a pit stop
    lap = _lap("stop.csv", dict.fromkeys(WHEELS, with_stop))

    deliver_laps(bus, loader, [lap])

    tile = tab._tiles["FL"]
    core = damper_histogram(with_stop)
    assert core.zero_samples == 1500
    text = tile._summary.text()
    assert tr("Excluded at 0 mm/s") in text and f"A {core.zero_pct:.1f} %" in text
    assert "B " not in text
    # The stop adds no bar: same shape as the lap without it.
    np.testing.assert_allclose(tile._bars.opts["height"], own_percent(damper_histogram(moving)))

    # A stop in B alone must still be identified and attributed to the right lap.
    deliver_laps(bus, loader, [lap_a, lap])
    assert f"A 0.0 % · B {core.zero_pct:.1f} %" in tile._summary.text()


def test_a_lap_with_one_zero_sample_has_no_standing_line(studio, lap_a):
    tab, bus, loader = studio

    deliver_laps(bus, loader, [lap_a])

    text = tab._tiles["FL"]._summary.text()
    assert tr("Excluded at 0 mm/s") not in text
    assert text.endswith("</table>")


# ---------------------------------------------------------------------------
# Two laps
# ---------------------------------------------------------------------------


def test_two_laps_of_different_length_are_compared_as_shares(studio, lap_a):
    tab, bus, loader = studio
    # Lap B is lap A driven three times over: the same distribution.
    triple = {
        corner: np.tile(lap_a.enriched[f"wheel_{corner}_susp_speed_mps"].to_numpy(), 3)
        for corner in WHEELS
    }
    lap_b = _lap("b.csv", triple)

    deliver_laps(bus, loader, [lap_a, lap_b])

    for corner in WHEELS:
        tile = tab._tiles[corner]
        bars, outline = tile._bars, tile._compare_curve
        assert outline is not None
        edges, steps = outline.getOriginalDataset()
        # The outline follows the bars exactly: equal shares, not 3x the counts.
        np.testing.assert_allclose(steps[:-1], bars.opts["height"])
        np.testing.assert_allclose(edges[:-1], bars.opts["x"] - 2.5, atol=1e-9)
        assert edges[-1] == pytest.approx(200.0)
        # What is beyond the range has its outline too, on the bars of lap A.
        np.testing.assert_allclose(tile._compare_beyond.opts["height"], tile._beyond.opts["height"])
        np.testing.assert_allclose(tile._compare_beyond.opts["x"], tile._beyond.opts["x"])
    core = _core(lap_a, "FL")
    text = tab._tiles["FL"]._summary.text()
    assert text == histogram_table_html(core, core)
    assert _cells(text).count("+0.0") == 4, "identical laps: no difference"
    assert tr("No difference at this precision") in _comparison(tab)
    assert all(wheel not in _comparison(tab) for wheel in WHEELS)


def test_a_difference_in_the_table_has_a_real_minus_and_no_negative_zero(lap_a):
    one = _core(lap_a, "FL")
    other = replace(
        one,
        rebound_avg_mps=one.rebound_avg_mps - 0.005,
        rebound_high_pct=one.rebound_high_pct + 2.0,
        bump_avg_mps=one.bump_avg_mps - 0.00002,  # 0.02 mm/s: nothing in the table
        bump_high_pct=one.bump_high_pct - 0.02,
    )
    cells = _cells(histogram_table_html(one, other))
    assert [cell for cell in cells if cell.startswith(("+", "-", "\u2212"))] == [
        "\u22125.0",
        "+2.0",
        "+0.0",
        "+0.0",
    ]


def test_the_legend_says_which_lap_is_filled_and_which_is_the_outline(studio, lap_a):
    tab, bus, loader = studio
    lap_b = _lap("b_lap02.csv", {corner: _speeds(seed) for seed, corner in enumerate(WHEELS, 5)})

    deliver_laps(bus, loader, [lap_a, lap_b])

    text = tab._legend.text()
    # By the names the Telemetry tab gives the laps.
    assert f"{tr('Bars')} A: a" in text and f"{tr('Outline')} B: b_lap02" in text
    assert f"A: a{tr(' (baseline)')}" in text
    assert f"B: b_lap02{tr(' (compared)')}" in text
    assert text.index("A: a") < text.index("B: b_lap02")
    assert COMPARE_OUTLINE_COLOR in text, "the colour of the outline"
    assert (
        tab._tiles["FL"]._compare_curve.opts["pen"].color().name()
        == QColor(COMPARE_OUTLINE_COLOR).name()
    )
    assert _beyond_texts(tab._tiles["FL"])[0].startswith("A ")
    assert "\nB " in _beyond_texts(tab._tiles["FL"])[0]
    assert tab._caption.isHidden()


def test_the_comparison_gives_a_b_and_b_minus_a(studio, lap_a):
    tab, bus, loader = studio
    lap_b = _lap("b.csv", {corner: _speeds(seed) * 1.5 for seed, corner in enumerate(WHEELS, 1)})

    deliver_laps(bus, loader, [lap_a, lap_b])

    a = _core(lap_a, "RL")
    b = _core(lap_b, "RL")
    text = tab._tiles["RL"]._summary.text()
    assert text == histogram_table_html(a, b)
    a_bump, b_bump = a.bump_avg_mps * 1000.0, b.bump_avg_mps * 1000.0
    # Mean speed of A, of B and B − A; then the high-speed share likewise.
    assert _cells(text)[-7:] == [
        tr("Bump"),
        f"{a_bump:.1f}",
        f"{b_bump:.1f}",
        f"{b_bump - a_bump:+.1f}",
        f"{a.bump_high_pct:.1f}",
        f"{b.bump_high_pct:.1f}",
        f"{b.bump_high_pct - a.bump_high_pct:+.1f}",
    ]
    headers = re.findall(r"<th[^>]*>([^<]*)</th>", text)
    assert headers == [
        tr("Mean ({unit})").format(unit="mm/s"),
        tr("High speed") + " (%)",
        *("A", "B", "B − A", "A", "B", f"B − A ({tr('pp')})"),
    ]
    assert b.bump_high_pct > a.bump_high_pct, "the faster dampers spend more time at high speed"
    # The scale is that of the taller of the two laps.
    tops = [float(own_percent(_core(lap, c)).max()) for lap in (lap_a, lap_b) for c in WHEELS]
    assert _y_range(tab._tiles["RL"])[1] >= max(tops)


def test_largest_high_speed_share_change_tracks_boundary_and_selection(studio):
    tab, bus, loader = studio
    low = np.array([0.010, -0.010, 0.010, 0.010])
    a = _lap("a.csv", {**dict.fromkeys(WHEELS, low), "RR": np.array([0.04, 0.04, 0.01, 0.01])})
    b = _lap("b.csv", {**dict.fromkeys(WHEELS, low), "FL": np.array([-0.08, 0.01, 0.01, 0.01])})

    deliver_laps(bus, loader, [a, b])
    assert not tab._comparison.isHidden()
    text = _comparison(tab)
    assert tr("Largest high-speed share difference") in text and "B − A" in text
    assert f"RR {tr('Bump')} −50.0 {tr('pp')}" in text and "FL" not in text
    assert WHEEL_COLORS["RR"] in tab._comparison.text()

    tab._lo_spin.setValue(50)
    assert f"FL {tr('Rebound')} +25.0 {tr('pp')}" in _comparison(tab)
    assert "RR" not in _comparison(tab)
    bus.laps_selected.emit([b.source_path, a.source_path])
    assert f"FL {tr('Rebound')} −25.0 {tr('pp')}" in _comparison(tab)

    bus.laps_selected.emit([a.source_path])
    assert tab._comparison.isHidden() and not tab._comparison.text()
    deliver_laps(bus, loader, [a, b])
    bus.laps_selected.emit([])
    assert tab._comparison.isHidden() and not tab._comparison.text()


def test_high_speed_summary_keeps_tied_wheels_and_signed_sides(studio):
    tab, bus, loader = studio
    high = np.array([0.040, 0.040, 0.010, 0.010])
    low = np.full(4, 0.010)
    a = _lap("a.csv", {"FL": low, "FR": low, "RL": -high, "RR": low})
    b = _lap("b.csv", {"FL": high, "FR": high, "RL": low, "RR": low})
    deliver_laps(bus, loader, [a, b])
    text = _comparison(tab)
    assert f"■ FL ■ FR {tr('Bump')} +50.0 {tr('pp')}" in text
    assert f"■ RL {tr('Rebound')} −50.0 {tr('pp')}" in text
    assert "RR" not in text


def test_high_speed_comparison_never_treats_an_absent_wheel_as_zero(studio):
    tab, bus, loader = studio
    a = _lap("a.csv", {"FL": np.full(4, 0.05), "RR": np.full(4, 0.01)})
    b = _lap("b.csv", {"FL": np.zeros(4), "RR": np.array([0.05, 0.01, 0.01, 0.01])})
    deliver_laps(bus, loader, [a, b])
    assert f"RR {tr('Bump')} +25.0 {tr('pp')}" in _comparison(tab)
    assert "FL" not in _comparison(tab)
    assert (
        tr("{name} — missing damper data for: {wheels}").format(name="b.csv", wheels="FL, FR, RL")
        in tab._caption.text()
    )

    other = _lap("other.csv", {"FR": np.full(4, 0.05)})
    bus.laps_selected.emit([a.source_path, other.source_path])
    assert tab._comparison.isHidden() and not tab._comparison.text()
    loader.lap_loaded.emit(other.source_path, other)
    assert _comparison(tab) == tr("No wheel has data in both laps")


# ---------------------------------------------------------------------------
# The boundary, and laps without data
# ---------------------------------------------------------------------------


def test_extra_laps_explained_and_wheels_readable_with_both_docks(studio, lap_a, qapp):
    tab, bus, loader = studio
    tab.resize(895, 588)  # 1280 × 720 with the capture dock
    tab.show()
    b = _lap("b.csv", dict.fromkeys(WHEELS, _speeds(2)))
    c = _lap("c.csv", dict.fromkeys(WHEELS, _speeds(3)))
    deliver_laps(bus, loader, [lap_a, b, c])
    qapp.processEvents()
    assert tab._caption.text() == tr("Showing the first two selected laps")
    assert tab._export_laps() == [lap_a, b]
    for corner, name in zip(
        WHEELS, ("Front left", "Front right", "Rear left", "Rear right"), strict=True
    ):
        tile = tab._tiles[corner]
        assert corner in tile._heading.text() and tr(name) in tile._heading.text()
        assert tile._heading.width() >= tile._heading.sizeHint().width()
        assert tile._summary.height() >= tile._summary.heightForWidth(tile._summary.width())

    scroll = tab.findChild(QScrollArea)
    for width, stacked in ((895, False), (574, True), (895, False)):
        tab.resize(width, 588)
        qapp.processEvents()
        assert scroll.verticalScrollBar().isVisible() == stacked
        assert not scroll.horizontalScrollBar().isVisible()
        assert (tab._tiles["FL"].x() == tab._tiles["FR"].x()) == stacked
        assert tab._tiles["RL"].y() > tab._tiles["FL"].y()
        assert tab._tiles["RR"]._plot.getViewBox().height() >= 45


def test_changing_the_boundary_moves_lines_shades_and_shares(studio, lap_a):
    tab, bus, loader = studio
    deliver_laps(bus, loader, [lap_a])

    tab._lo_spin.setValue(50.0)

    core = _core(lap_a, "FR", low_speed_mps=0.050)
    tile = tab._tiles["FR"]
    assert tile._low_right.value() == pytest.approx(50.0)
    assert tile._low_left.value() == pytest.approx(-50.0)
    assert tile._summary.text() == histogram_table_html(core)
    full = QColor(WHEEL_COLORS["FR"]).name()
    colours = [QColor(brush).name() for brush in tile._bars.opts["brushes"]]
    assert [c == full for c in colours] == [bool(abs(x) > 50.0) for x in tile._bars.opts["x"]]


def test_a_wheel_without_data_says_so_and_drops_the_previous_bars(studio, lap_a):
    tab, bus, loader = studio
    deliver_laps(bus, loader, [lap_a])
    assert tab._tiles["RR"]._bars is not None

    speeds = _speeds(7)
    partial = _lap(
        "partial.csv",
        {
            "FL": speeds,
            "FR": np.zeros(speeds.size),  # a damper that never moved
            "RL": np.full(speeds.size, np.nan),  # an empty column
            # no RR column at all
        },
    )
    deliver_laps(bus, loader, [partial])

    assert tab._tiles["FL"]._bars is not None
    for corner in ("FR", "RL", "RR"):
        tile = tab._tiles[corner]
        assert tile._bars is None and tile._beyond is None, corner
        assert tile._low_left is None
        assert _beyond_texts(tile) == [] and _region_names(tile) == []
        assert tile._summary.text() == tr("<i>no data</i>")
    assert tab._caption.text() == tr("{name} — missing damper data for: {wheels}").format(
        name="partial.csv", wheels="FR, RL, RR"
    )
    assert not tab._caption.isHidden()
    # The scale is that of the one wheel there is.
    core = damper_histogram(speeds)
    assert _y_range(tab._tiles["FL"]) == shared_share_range([core])


def test_a_new_selection_does_not_keep_the_previous_histograms(studio, lap_a):
    tab, bus, loader = studio
    deliver_laps(bus, loader, [lap_a])

    other = _lap("other.csv", dict.fromkeys(WHEELS, _speeds(9)))
    bus.laps_selected.emit([other.source_path])  # requested, not loaded yet

    assert tab._caption.text() == tr("Loading {name}…").format(name="other.csv")
    assert not tab._caption.isHidden() and tab._legend.isHidden()
    assert all(tile._bars is None for tile in tab._tiles.values())

    bus.laps_selected.emit([])
    assert tab._caption.text() == tr("No lap loaded.")


# ---------------------------------------------------------------------------
# Exports
# ---------------------------------------------------------------------------


def test_export_four_wheels_as_drawn_with_both_laps(studio, qapp, tmp_path, monkeypatch):
    tab, bus, loader = studio
    tab.resize(574, 850)
    tab.show()
    lap_a = _lap("base.csv", {wheel: _speeds(i, 70) for i, wheel in enumerate(WHEELS)})
    lap_b = _lap("other.csv", {wheel: -_speeds(i, 48) for i, wheel in enumerate(WHEELS)})
    deliver_laps(bus, loader, [lap_a, lap_b])
    tab._lo_spin.setValue(50)
    qapp.processEvents()

    def destination(graph, title, extension):
        assert title == tr("Damper velocity (4 wheels)")
        assert all(graph.isAncestorOf(tile) for tile in tab._tiles.values())
        assert not graph.findChildren(QToolButton)
        return tmp_path / f"histograms.{extension.lower()}"

    def reject_recomputation(*_args):
        pytest.fail("Export must use the series already displayed")

    monkeypatch.setattr(_chart_export, "destination", destination)
    monkeypatch.setattr(tab, "_histogram", reject_recomputation)
    buttons = {button.text(): button for button in tab.findChildren(QToolButton)}
    for extension in ("PNG", "CSV"):
        assert buttons[extension].isVisible()
        buttons[extension].click()

    image = QImage(str(tmp_path / "histograms.png"))
    grid = tab._tiles["FL"].parentWidget()
    assert not image.isNull()
    assert image.height() >= grid.height() + tab._legend.height()
    path = tmp_path / "histograms.csv"
    notes = path.read_text(encoding="utf-8")
    assert "base" in notes and "other" in notes
    frame = pd.read_csv(path, comment="#")
    assert frame.shape == (82, 10)
    assert "mm/s" in frame.columns[0] and "mm/s" in frame.columns[1]
    assert frame.iloc[0, 0] == "<−200" and frame.iloc[-1, 0] == ">200"
    assert (frame.iloc[:, 1] == 50).all()
    for corner, tile in tab._tiles.items():
        np.testing.assert_allclose(frame.iloc[1:-1, 0].astype(float), tile._bars.opts["x"])
        for letter in ("A", "B"):
            column = frame[f"{letter} · {corner} · {tr('% of samples')}"]
            beyond = tile._beyond if letter == "A" else tile._compare_beyond
            bars = (
                tile._bars.opts["height"]
                if letter == "A"
                else tile._compare_curve.getOriginalDataset()[1][:-1]
            )
            np.testing.assert_allclose(column.iloc[1:-1], bars, atol=1e-12)
            np.testing.assert_allclose(column.iloc[[0, -1]], beyond.opts["height"])
            assert column.sum() == pytest.approx(100)


def test_export_excludes_missing_wheels_and_stale_laps(studio, lap_a):
    tab, bus, loader = studio
    assert tab._export_table().empty
    partial = _lap("partial.csv", {"FL": _speeds(10)})
    deliver_laps(bus, loader, [partial, lap_a])
    assert list(tab._export_table().columns[2:]) == [
        f"A · FL · {tr('% of samples')}",
        f"B · FL · {tr('% of samples')}",
    ]
    bus.laps_selected.emit([partial.source_path])
    assert tab._export_table().shape == (82, 3)
    assert tab._export_laps() == [partial]
    bus.laps_selected.emit([lap_a.source_path, partial.source_path])
    assert tab._export_table().empty and tab._export_laps() == []


# ---------------------------------------------------------------------------
# The help
# ---------------------------------------------------------------------------


def test_the_help_places_the_split_where_the_tab_does(qapp, monkeypatch):
    dialog = help_dialog.HelpDialog()
    try:
        text = dialog._build_html()
    finally:
        dispose(dialog)
    assert text.count("25 mm/s") == 1, "in the entry about the Dampers tab"
    assert "50 mm/s" not in text

    # It is the constant, not a second copy of its value.
    monkeypatch.setattr(help_dialog, "DEFAULT_LOW_SPEED_MPS", 0.030)
    dialog = help_dialog.HelpDialog()
    try:
        assert dialog._build_html().count("30 mm/s") == 1
    finally:
        dispose(dialog)
