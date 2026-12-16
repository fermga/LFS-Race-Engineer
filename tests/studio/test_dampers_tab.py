"""The Dampers tab draws and prints what the histogram module computes (ERR-27).

The tab used to plot raw sample counts (so a second, longer lap towered
over the first), printed only two of the four quadrant shares, and the
help placed the low/high speed split at 50 mm/s while tab and histogram
use 25.
"""

from __future__ import annotations

import re
import sys

import numpy as np
import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtGui import QColor
from PySide6.QtWidgets import QToolBar

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.theme import WHEEL_COLORS
from lfs_telemetry.studio.widgets import help_dialog
from lfs_telemetry.studio.widgets.dampers_tab import DampersTab, histogram_summary_html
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


def _speeds(seed: int) -> np.ndarray:
    """Damper speeds (m/s): mostly slow, with kerb strikes on both sides."""
    rng = np.random.default_rng(seed)
    return np.concatenate(
        [
            rng.normal(0.006, 0.008, 3000),
            rng.normal(0.070, 0.015, 300),
            rng.normal(-0.055, 0.012, 250),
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


def _shares(text: str) -> list[float]:
    """The numbers printed as ``<b>x</b> %`` in a summary, in order."""
    return [float(value) for value in re.findall(r"<b>(-?[\d.]+)</b> %", text)]


# ---------------------------------------------------------------------------
# One lap
# ---------------------------------------------------------------------------


def test_the_defaults_are_the_ones_of_the_histogram_module(studio):
    tab, _bus, _loader = studio

    assert tab._lo_spin.value() == pytest.approx(DEFAULT_LOW_SPEED_MPS * 1000.0) == 25.0
    assert tab._bin_width_mps == DEFAULT_BIN_WIDTH_MPS == 0.005


def test_the_caption_has_a_line_of_its_own(studio):
    # In the toolbar, a caption naming two capture files did not fit and
    # the toolbar hid it altogether.
    tab, _bus, _loader = studio

    assert not isinstance(tab._caption.parentWidget(), QToolBar)
    assert tab._caption.wordWrap()
    assert tab.layout().indexOf(tab._caption) == 1, "right under the toolbar"


def test_the_bars_are_the_share_of_samples_per_bin(studio, lap_a):
    tab, bus, loader = studio

    deliver_laps(bus, loader, [lap_a])

    for corner in WHEELS:
        core = damper_histogram(lap_a.enriched[f"wheel_{corner}_susp_speed_mps"])
        tile = tab._tiles[corner]
        bars = tile._bars
        assert bars is not None
        # 80 bars of 5 mm/s, rebound on the left and bump on the right.
        np.testing.assert_allclose(bars.opts["x"], core.bins * 1000.0)
        assert len(bars.opts["x"]) == 80
        assert bars.opts["x"][0] == pytest.approx(-197.5) and bars.opts["x"][-1] == 197.5
        np.testing.assert_allclose(bars.opts["height"], core.percent)
        assert float(np.sum(bars.opts["height"])) == pytest.approx(100.0)
        assert bars.opts["width"] == pytest.approx(5.0 * 0.9)
        # The low-speed boundary is drawn where the histogram puts it.
        assert tile._low_left.value() == pytest.approx(-25.0)
        assert tile._low_right.value() == pytest.approx(25.0)
        (x_lo, x_hi), (y_lo, y_hi) = tile._plot.getViewBox().viewRange()
        assert (x_lo, x_hi) == pytest.approx((-200.0, 200.0))
        assert y_lo == pytest.approx(0.0) and y_hi == pytest.approx(core.percent.max() * 1.1)
    assert tab._caption.text() == tr("{name} — low-speed ±{boundary:.0f} mm/s").format(
        name="a.csv", boundary=25.0
    )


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


def test_the_figures_under_a_histogram_are_the_core_numbers(studio, lap_a):
    tab, bus, loader = studio

    deliver_laps(bus, loader, [lap_a])

    for corner in WHEELS:
        core = damper_histogram(lap_a.enriched[f"wheel_{corner}_susp_speed_mps"])
        text = tab._tiles[corner]._summary.text()
        assert text == histogram_summary_html(core)
        rebound = tr(
            "Rebound: avg <b>{avg:.1f}</b> mm/s · low <b>{low:.1f}</b> % · high <b>{high:.1f}</b> %"
        ).format(
            avg=core.rebound_avg_mps * 1000.0,
            low=core.rebound_low_pct,
            high=core.rebound_high_pct,
        )
        bump = tr(
            "Bump: avg <b>{avg:.1f}</b> mm/s · low <b>{low:.1f}</b> % · high <b>{high:.1f}</b> %"
        ).format(
            avg=core.bump_avg_mps * 1000.0,
            low=core.bump_low_pct,
            high=core.bump_high_pct,
        )
        assert rebound in text and bump in text
        assert text.index(rebound) < text.index(bump), "rebound first, as on the chart"
        # The four quadrants printed are the whole histogram.
        shares = _shares(text)
        assert len(shares) == 4
        assert sum(shares) == pytest.approx(100.0, abs=0.2)
        # ... and each one is the sum of the bars of its colour and side.
        bars = tab._tiles[corner]._bars
        x, height = bars.opts["x"], bars.opts["height"]
        assert shares[1] == pytest.approx(height[x < -25.0].sum(), abs=0.05)  # high rebound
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
    assert (
        tr("Standing still: {pct:.1f} % of the samples (not in the histogram)").format(
            pct=core.zero_pct
        )
        in text
    )
    shares = _shares(text)
    assert len(shares) == 4 and sum(shares) == pytest.approx(100.0, abs=0.2)
    # The stop adds no bar: same shape as the lap without it.
    np.testing.assert_allclose(tile._bars.opts["height"], damper_histogram(moving).percent)


def test_a_lap_with_one_zero_sample_has_no_standing_line(studio, lap_a):
    tab, bus, loader = studio

    deliver_laps(bus, loader, [lap_a])

    text = tab._tiles["FL"]._summary.text()
    assert tr("Standing still: {pct:.1f} % of the samples (not in the histogram)")[:8] not in text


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
        _x_range, (_y_lo, y_hi) = tile._plot.getViewBox().viewRange()
        assert y_hi == pytest.approx(float(np.max(bars.opts["height"])) * 1.1)
    core = damper_histogram(lap_a.enriched["wheel_FL_susp_speed_mps"])
    text = tab._tiles["FL"]._summary.text()
    assert text == histogram_summary_html(core, core)
    assert "+0.0 mm/s" in text and "+0.0 %" in text, "identical laps: no difference"
    assert tab._caption.text().endswith(tr("  │  compare B: {name}").format(name="b.csv"))


def test_the_comparison_gives_b_minus_a(studio, lap_a):
    tab, bus, loader = studio
    lap_b = _lap("b.csv", {corner: _speeds(seed) * 1.5 for seed, corner in enumerate(WHEELS, 1)})

    deliver_laps(bus, loader, [lap_a, lap_b])

    a = damper_histogram(lap_a.enriched["wheel_RL_susp_speed_mps"])
    b = damper_histogram(lap_b.enriched["wheel_RL_susp_speed_mps"])
    text = tab._tiles["RL"]._summary.text()
    expected = tr(
        "{side} — A: avg <b>{a_avg:.1f}</b> mm/s, high <b>{a_high:.1f}</b> % "
        "│ B: avg <b>{b_avg:.1f}</b> mm/s, high <b>{b_high:.1f}</b> % "
        "(<i>Δ {d_avg:+.1f} mm/s, {d_high:+.1f} %</i>)"
    ).format(
        side=tr("Bump"),
        a_avg=a.bump_avg_mps * 1000.0,
        a_high=a.bump_high_pct,
        b_avg=b.bump_avg_mps * 1000.0,
        b_high=b.bump_high_pct,
        d_avg=(b.bump_avg_mps - a.bump_avg_mps) * 1000.0,
        d_high=b.bump_high_pct - a.bump_high_pct,
    )
    assert expected in text
    assert b.bump_high_pct > a.bump_high_pct, "the faster dampers spend more time at high speed"


# ---------------------------------------------------------------------------
# The boundary, and laps without data
# ---------------------------------------------------------------------------


def test_changing_the_boundary_moves_lines_shades_and_shares(studio, lap_a):
    tab, bus, loader = studio
    deliver_laps(bus, loader, [lap_a])

    tab._lo_spin.setValue(50.0)

    core = damper_histogram(lap_a.enriched["wheel_FR_susp_speed_mps"], low_speed_mps=0.050)
    tile = tab._tiles["FR"]
    assert tile._low_right.value() == pytest.approx(50.0)
    assert tile._low_left.value() == pytest.approx(-50.0)
    assert tile._summary.text() == histogram_summary_html(core)
    full = QColor(WHEEL_COLORS["FR"]).name()
    colours = [QColor(brush).name() for brush in tile._bars.opts["brushes"]]
    assert [c == full for c in colours] == [bool(abs(x) > 50.0) for x in tile._bars.opts["x"]]
    assert tr("{name} — low-speed ±{boundary:.0f} mm/s").format(name="a.csv", boundary=50.0) == (
        tab._caption.text()
    )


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
        assert tab._tiles[corner]._bars is None, corner
        assert tab._tiles[corner]._low_left is None
        assert tab._tiles[corner]._summary.text() == tr("<i>no data</i>")
    assert tab._caption.text() == tr("{name} — missing damper data for: {wheels}").format(
        name="partial.csv", wheels="FR, RL, RR"
    )


def test_a_new_selection_does_not_keep_the_previous_histograms(studio, lap_a):
    tab, bus, loader = studio
    deliver_laps(bus, loader, [lap_a])

    other = _lap("other.csv", dict.fromkeys(WHEELS, _speeds(9)))
    bus.laps_selected.emit([other.source_path])  # requested, not loaded yet

    assert tab._caption.text() == tr("Loading {name}…").format(name="other.csv")
    assert all(tile._bars is None for tile in tab._tiles.values())

    bus.laps_selected.emit([])
    assert tab._caption.text() == tr("No lap loaded.")


# ---------------------------------------------------------------------------
# The help
# ---------------------------------------------------------------------------


def test_the_help_places_the_split_where_the_tab_does(qapp, monkeypatch):
    dialog = help_dialog.HelpDialog()
    try:
        text = dialog._build_html()
    finally:
        dispose(dialog)
    assert text.count("25 mm/s") == 2, "the group introduction and the Dampers tab entry"
    assert "50 mm/s" not in text

    # It is the constant, not a second copy of its value.
    monkeypatch.setattr(help_dialog, "DEFAULT_LOW_SPEED_MPS", 0.030)
    dialog = help_dialog.HelpDialog()
    try:
        assert dialog._build_html().count("30 mm/s") == 2
    finally:
        dispose(dialog)
