"""Sector Analysis tab — per-sector timing across selected laps.

Mirrors :class:`StintTab` wiring: subscribes to ``laps_selected`` on the
shared :class:`SignalBus` and, as each lap finishes loading, recomputes
the sector decomposition via :func:`telemetry.sectors.lap_sectors`.

Sector boundaries source (in order of preference):

1. InSim per-lap geometric splits (``insim_split_distances_m``), when
   more than half of the selected laps have the same number of them; the
   boundaries are the median over those laps.
2. Uniform 3-equal sectors (``n_equal=3``), each lap split into thirds
   of its own length.

The view shows:

* a header line per lap with sector times (best sector in bold) plus
  the theoretical-best sector sum across the selection,
* a grouped bar chart (one bar per sector × lap) with one stable colour
  per sector,
* a thin dashed line per sector marking the best time in that sector
  across the selection.

The laps are listed and numbered as in the Stint tab
(:func:`.stint_tab.stint_order`, :func:`.stint_tab.lap_numbers`), cut at
the same boundaries (:func:`.stint_tab.shared_boundaries`) and ranked by
the same rule (:func:`.stint_tab.sets_best_sectors`: only the sectors of
flying laps compete for the best), so the theoretical best of this tab
is the one of the Stint header. A lap that is not a flying one is shown
with its times and named as such. A lap that does not cover every sector
(a partial lap) is left out and named in the header: its shorter last
sector would otherwise pass for the best one.
"""

from __future__ import annotations

import contextlib
import logging
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import Qt
from PySide6.QtGui import QPen
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from ...telemetry import LapTelemetry
from ...telemetry.sectors import lap_sectors
from ..i18n import tr
from ..models import LapLoader
from ..signals import SignalBus
from ..theme import MUTED_COLOR, PANEL_COLOR, TEXT_COLOR
from ._format import format_finite
from .stint_tab import (
    lap_numbers,
    selection_status_html,
    sets_best_sectors,
    shared_boundaries,
    stint_order,
    with_failures,
)

LOG = logging.getLogger(__name__)

# Stable per-sector colours (cycled if more than 6 sectors).
_SECTOR_COLORS = (
    "#4ea3ff",
    "#ffa040",
    "#7ed957",
    "#ff5d6c",
    "#c58bff",
    "#ffe066",
)
_BEST_COLOR = "#7ed957"
# Sectors used when the laps carry no InSim splits.
_UNIFORM_SECTORS = 3


def _fmt_s(v: float) -> str:
    return format_finite(v, digits=3)


@dataclass(frozen=True)
class SectorTable:
    """Sector times of the laps that cover every sector.

    Attributes
    ----------
    numbers:
        The number each row's lap is shown with (see ``lap_numbers``).
    times:
        Seconds, one row per lap and one column per sector.
    competing:
        One flag per row: whether the sectors of that lap compete for
        the best (see ``sets_best_sectors``).
    best:
        Fastest time of each sector over the rows that compete; NaN when
        none does.
    from_insim:
        True when the boundaries are the InSim splits, False for equal
        sectors.
    skipped:
        Numbers of the selected laps that are not in the table: no
        usable distance or time, or not every sector covered.
    """

    numbers: list[int]
    times: np.ndarray
    competing: list[bool]
    best: np.ndarray
    from_insim: bool
    skipped: list[int]

    @property
    def theoretical_best_s(self) -> float:
        """Sum of the best sectors; NaN while a sector has no best."""
        if not np.isfinite(self.best).all():
            return float("nan")
        return float(self.best.sum())

    @property
    def not_competing(self) -> list[int]:
        """Numbers of the laps in the table whose sectors set no best."""
        return [
            number
            for number, competes in zip(self.numbers, self.competing, strict=True)
            if not competes
        ]


def sector_table(laps: Sequence[LapTelemetry]) -> SectorTable | None:
    """Split ``laps`` (in stint order) into sectors; ``None`` when none can be split."""
    boundaries = shared_boundaries(laps)
    expected = len(boundaries) + 1 if boundaries else _UNIFORM_SECTORS
    rows: list[list[float]] = []
    kept: list[int] = []
    competing: list[bool] = []
    skipped: list[int] = []
    for number, lap in zip(lap_numbers(laps), laps, strict=True):
        try:
            sectors = lap_sectors(lap, boundaries_m=boundaries, n_equal=_UNIFORM_SECTORS)
        except Exception:
            LOG.warning("lap %s could not be split into sectors", number, exc_info=True)
            sectors = []
        if len(sectors) != expected:
            skipped.append(number)
            continue
        rows.append([sector.time_s for sector in sectors])
        kept.append(number)
        competing.append(sets_best_sectors(lap))
    if not rows:
        return None
    times = np.array(rows, dtype=float)
    # Best per sector across the laps that compete; NaN where none has a time.
    pool = times[np.array(competing, dtype=bool)]
    best = np.where(np.isfinite(pool), pool, np.inf).min(axis=0, initial=np.inf)
    best[~np.isfinite(best)] = np.nan
    return SectorTable(
        numbers=kept,
        times=times,
        competing=competing,
        best=best,
        from_insim=bool(boundaries),
        skipped=skipped,
    )


def sectors_summary_html(table: SectorTable) -> str:
    """The header of the tab: totals, then one line per lap."""
    n_laps, n_sectors = table.times.shape
    source = tr("InSim splits") if table.from_insim else tr("uniform ×{n}").format(n=n_sectors)
    theoretical = table.theoretical_best_s
    if np.isfinite(theoretical):
        head = tr(
            "<b>{n}</b> lap(s) · <b>{secs}</b> sectors ({src}) · theoretical best <b>{best} s</b>",
        ).format(n=n_laps, secs=n_sectors, src=source, best=_fmt_s(theoretical))
    else:
        # No flying lap in the table: there is no best to add up.
        head = tr("<b>{n}</b> lap(s) · <b>{secs}</b> sectors ({src})").format(
            n=n_laps, secs=n_sectors, src=source
        )
    lines = [head]
    for number, row, competes in zip(table.numbers, table.times, table.competing, strict=True):
        parts = [f"L{number}"]
        for index, seconds in enumerate(row):
            text = _fmt_s(seconds)
            if competes and np.isfinite(seconds) and np.isclose(seconds, table.best[index]):
                text = f"<b style='color:{_BEST_COLOR}'>{text}</b>"
            parts.append(f"S{index + 1}={text}")
        parts.append(f"Σ={_fmt_s(float(np.nansum(row)))}")
        lines.append("  ·  ".join(parts))
    if table.not_competing:
        lines.append(
            tr("Not counted for the best sectors (not flying laps): {laps}").format(
                laps=", ".join(f"L{number}" for number in table.not_competing)
            )
        )
    if table.skipped:
        lines.append(
            tr("Not shown (no complete set of sector times): {laps}").format(
                laps=", ".join(f"L{number}" for number in table.skipped)
            )
        )
    return "<br/>".join(lines)


def _in_stint_order(laps: Sequence[LapTelemetry]) -> list[LapTelemetry]:
    """``laps`` as the Stint tab lists them; as given if a stint cannot be built."""
    try:
        return stint_order(laps)
    except Exception:
        LOG.warning("the laps could not be put in stint order", exc_info=True)
        return list(laps)


class SectorsTab(QWidget):
    """Per-sector timing table + grouped bar chart for selected laps."""

    def __init__(
        self,
        loader: LapLoader,
        signals: SignalBus,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._loader = loader
        self._signals = signals
        self._requested: list[Path] = []
        self._loaded: dict[Path, LapTelemetry] = {}
        # Selected laps the loader could not read, with its message.
        self._failed: dict[Path, str] = {}

        self._summary = QLabel(tr("No laps selected."), self)
        self._summary.setWordWrap(True)
        self._summary.setStyleSheet(f"color:{MUTED_COLOR}; padding:4px 6px;")
        self._summary.setTextFormat(Qt.TextFormat.RichText)

        self._gfx = pg.GraphicsLayoutWidget(parent=self)
        self._gfx.setBackground(PANEL_COLOR)
        self._gfx.ci.layout.setSpacing(2)
        self._gfx.ci.layout.setContentsMargins(2, 2, 2, 2)

        self._plot: pg.PlotItem = self._gfx.addPlot(row=0, col=0)
        self._plot.setTitle(tr("Sector times"), color=TEXT_COLOR, size="9pt")
        self._plot.showGrid(x=False, y=True, alpha=0.12)
        self._plot.getAxis("left").setLabel("s", color=TEXT_COLOR)
        self._plot.getAxis("bottom").setLabel(tr("Lap #"), color=TEXT_COLOR)
        # Lap positions are not a quantity to rescale ("Lap # (x0.001)").
        self._plot.getAxis("bottom").enableAutoSIPrefix(False)
        self._plot.getAxis("left").setTextPen(TEXT_COLOR)
        self._plot.getAxis("bottom").setTextPen(TEXT_COLOR)
        self._plot.setMinimumHeight(220)

        self._dyn_items: list[pg.GraphicsObject] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(4)
        layout.addWidget(self._summary)
        layout.addWidget(self._gfx, 1)

        signals.laps_selected.connect(self._on_laps_selected)
        loader.lap_loaded.connect(self._on_lap_loaded)
        loader.lap_failed.connect(self._on_lap_failed)

    # ------------------------------------------------------------------
    # Slots
    # ------------------------------------------------------------------

    def _on_laps_selected(self, paths: list[Path]) -> None:
        self._requested = list(paths)
        keep = set(paths)
        self._loaded = {p: lap for p, lap in self._loaded.items() if p in keep}
        # Every lap that is not here is asked for again, failed or not.
        self._failed = {}
        if not paths:
            self._reset()
            return
        for p in paths:
            if p not in self._loaded:
                self._loader.request(p)
        self._refresh()

    def _on_lap_loaded(self, path: Path, lap: LapTelemetry) -> None:
        if path not in self._requested:
            return
        self._failed.pop(path, None)
        self._loaded[path] = lap
        self._refresh()

    def _on_lap_failed(self, path: Path, message: str) -> None:
        if path not in self._requested:
            return
        self._failed[path] = message
        self._refresh()

    # ------------------------------------------------------------------
    # Rendering
    # ------------------------------------------------------------------

    def _clear_plot(self) -> None:
        for it in self._dyn_items:
            with contextlib.suppress(Exception):
                self._plot.removeItem(it)
        self._dyn_items.clear()
        legend = self._plot.legend
        if legend is not None:
            with contextlib.suppress(Exception):
                legend.scene().removeItem(legend)
            self._plot.legend = None
        self._plot.getAxis("bottom").setTicks(None)

    def _reset(self) -> None:
        self._summary.setText(tr("No laps selected."))
        self._clear_plot()

    def _refresh(self) -> None:
        ordered = [self._loaded[p] for p in self._requested if p in self._loaded]
        if not ordered:
            # Nothing of this selection is here yet: the bars of the
            # previous one must not stay under a "Loading" header.
            self._clear_plot()
            self._summary.setText(
                selection_status_html(self._requested, self._loaded, self._failed)
            )
            return
        table = sector_table(_in_stint_order(ordered))
        self._clear_plot()
        if table is None:
            self._summary.setText(
                with_failures(
                    tr("Sectors unavailable (no usable distance/time data)."), self._failed
                )
            )
            return
        self._summary.setText(with_failures(sectors_summary_html(table), self._failed))
        self._draw(table)

    def _draw(self, table: SectorTable) -> None:
        """Grouped bars: each lap is a cluster of one bar per sector."""
        n_laps, n_sectors = table.times.shape
        self._plot.addLegend(offset=(8, 4), labelTextColor=TEXT_COLOR)
        bar_width = 0.8 / n_sectors
        x_lap = np.arange(n_laps, dtype=float)
        for index in range(n_sectors):
            colour = _SECTOR_COLORS[index % len(_SECTOR_COLORS)]
            bars = pg.BarGraphItem(
                x=x_lap + (index - (n_sectors - 1) / 2.0) * bar_width,
                height=table.times[:, index],
                width=bar_width * 0.9,
                brush=pg.mkBrush(colour),
                pen=pg.mkPen(color="#202830", width=1),
            )
            self._plot.addItem(bars)
            self._dyn_items.append(bars)
            # Legend proxy (BarGraphItem isn't picked up automatically).
            sample = pg.PlotDataItem(pen=pg.mkPen(colour, width=6))
            self._plot.legend.addItem(sample, f"S{index + 1}")
            # Best-in-sector dashed reference line.
            best = float(table.best[index])
            if np.isfinite(best):
                pen = QPen(pg.mkColor(colour))
                pen.setStyle(Qt.PenStyle.DashLine)
                pen.setCosmetic(True)
                line = pg.InfiniteLine(pos=best, angle=0, pen=pen, movable=False)
                self._plot.addItem(line)
                self._dyn_items.append(line)

        # Replace the numeric x-axis with the lap labels.
        ticks = [(float(x), f"L{number}") for x, number in zip(x_lap, table.numbers, strict=True)]
        self._plot.getAxis("bottom").setTicks([ticks])
        self._plot.getViewBox().autoRange()


__all__ = ["SectorTable", "SectorsTab", "sector_table", "sectors_summary_html", "shared_boundaries"]
