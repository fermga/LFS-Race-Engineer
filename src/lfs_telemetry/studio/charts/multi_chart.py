"""Stacked multi-channel chart with synchronized cursor and x-axis.

A vertical splitter of :class:`pyqtgraph.PlotWidget` rows that share one
x-range. A single crosshair (x line) is drawn on each row; mouse moves on
any row broadcast ``cursor_moved`` so sibling docks (track map,
elevation) can follow.

How it stays fast, and what it guarantees:

* **Full resolution in, pyqtgraph decides what to paint.** Every trace
  gets the lap's complete arrays. Each row asks pyqtgraph to downsample
  automatically with the ``peak`` method (a min/max pair per bucket, so
  spikes survive) and to clip to the visible range. The number of points
  painted therefore follows the width of the plot on screen, not the
  length of the lap, and zooming in always ends at the real samples.
* **Incremental updates.** Rows and trace items are kept and updated in
  place (``setData``); only what changed is created or removed. Toggling
  a channel does not touch the other rows.
* **The zoom belongs to the user.** The chart shows the whole lap until
  the user zooms or pans; from then on the x-range is left alone by
  channel changes and by laps arriving, until :meth:`reset_zoom` (or a
  change of axis kind, since metres and seconds share no range).
* **Nothing is drawn off screen.** State changes on a chart that is not
  visible (another worksheet, another tab) are recorded and applied when
  it is shown.
* X arrays are cached per ``(lap, axis_kind)`` and y arrays per
  ``(lap, column)`` by :class:`LapArrayCache`.

What a row looks like is decided by :mod:`lfs_telemetry.telemetry.display`,
not here and not by the data alone:

* **The unit a driver reads.** Traces are drawn in km/h, degrees, per
  cent, g, kN; the arrays keep the stored unit and :meth:`visible_frame`
  exports that.
* **An axis with a rule.** A pedal is 0 to 100 %, an acceleration is
  centred on zero, a speed starts at zero, and the range comes from the
  bulk of the samples, so one sample of wheelspin does not flatten the
  rest. The y-range does not move when the user zooms in x.
* **One scale for the four wheels.** Channels that share a scale (the
  four wheels of a quantity) get the range of all of them over the loaded
  laps, whichever of them this chart shows: two charts, or two rows, that
  show a front and a rear wheel can be compared at a glance.
* **Flags are strips.** A yes/no channel is drawn as a thin lane, filled
  where it is on, one lane per lap and channel, not as a line that jumps
  between 0 and 1.
* **The legend is outside the data.** A row shared by several channels
  names them, each in its colour, in a line above the plot.

Mouse: wheel zooms x, drag pans x, a double click goes back to the whole
lap. ``x_range_changed`` and ``zoom_reset`` report what the *user* did,
so an owner can keep several charts on the same range without the charts
echoing each other; ``clicked`` lets the owner react to a plain click.
"""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np
import pandas as pd
import pyqtgraph as pg
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QPen, QTransform
from PySide6.QtWidgets import (
    QGraphicsRectItem,
    QGraphicsSimpleTextItem,
    QSizePolicy,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from ...telemetry import LapTelemetry, channel_info
from ...telemetry.comparison import LapComparison
from ...telemetry.display import FLAG, Display, axis_range, display_for
from ...telemetry.sectors import insim_split_distances_m, theoretical_best
from .. import theme
from ..chart_theme import guide_color, style_plot, swatch_html
from ..i18n import channel_label, current_language, tr
from ..theme import trace_color
from ._cursor import CursorLayer
from .lap_arrays import LapArrayCache, lap_y_array
from .lap_legend import lap_display_names
from .names import family_label, wheel_of, wheels_of

# Palette used for channels overlayed in the same row (overlay mode
# only). Distinct from `trace_color`, which encodes lap index.
_OVERLAY_CHANNEL_PALETTE: tuple[str, ...] = (
    "#4ea3ff",
    "#ff6b6b",
    "#ffd166",
    "#06d6a0",
    "#a78bfa",
    "#ff9f43",
    "#48cae4",
    "#ef476f",
)
_LIGHT_CHANNEL_PALETTE = (
    "#095dab",
    "#b82429",
    "#875508",
    "#007555",
    "#663bbc",
    "#ad4909",
    "#00697b",
    "#ae0543",
)

# Keep the sequence used by LapLegend and PNG exports even on single-channel
# rows. Gaps in a comparison trace reveal the reference when both coincide.
_LAP_STYLES: tuple[Qt.PenStyle, ...] = (
    Qt.PenStyle.SolidLine,
    Qt.PenStyle.DashLine,
    Qt.PenStyle.DotLine,
    Qt.PenStyle.DashDotLine,
)

_ROW_MIN_HEIGHT = 110
# A strip of flags: this much for the frame and the x-axis line, plus one
# lane per lap and channel. The line of names above it is extra.
_STRIP_BASE_HEIGHT = 16
_STRIP_LANE_HEIGHT = 14
_LEGEND_LINE_HEIGHT = 22
# Share of a lane a raised flag fills.
_LANE_FILL = 0.78
# Room between the lanes of one channel and those of the next, in lanes.
_LANE_GROUP_GAP = 0.6
# Room left above and below the limits of an axis, as a share of its span:
# a trace that sits on a limit (a pedal at 100 %) is not drawn on the frame.
_Y_PADDING = 0.03
# Room for the tick labels of the y-axis, the same on every row of every
# chart. With equal axes the plot areas line up exactly, so linked rows
# show the same x-range to the sample (pyqtgraph links views by their
# position on screen) and a crosshair is one straight line down the page.
_LEFT_AXIS_WIDTH = 58
_DELTA_KEY = "__delta__"
# Row of an overlaid, normalised chart: every channel, whatever its unit.
_NORMALIZED_GROUP_KEY = "__group__normalized"


def _lap_style(index: int) -> Qt.PenStyle:
    return _LAP_STYLES[index % len(_LAP_STYLES)]


def _cursor_pen() -> QPen:
    return pg.mkPen(guide_color(), width=1.5, style=Qt.PenStyle.DashLine)


def _band_brush() -> QBrush:
    """Shade corners slightly darker on paper, slightly brighter on a dark chart."""
    c = 0 if theme.current_skin().light else 255
    return pg.mkBrush(c, c, c, 14)


class _Row:
    """One PlotWidget + the trace items currently drawn on it.

    In stacked mode a row maps to a single channel. In overlay mode
    a row hosts every channel that shares one unit; the legend lists
    the channels and the y-axis is shared.
    """

    def __init__(self, group_key: str, channels: list[str], units: str, kind: str = "") -> None:
        self.group_key = group_key
        self.channels = list(channels)
        self.units = units
        # ``FLAG`` for a strip of yes/no channels, "" for traces.
        self.kind = kind
        # No context menu: building it is a large part of the cost of a
        # PlotWidget and the chart does not use it.
        self.plot = pg.PlotWidget(enableMenu=False)
        self.plot.setMinimumHeight(_ROW_MIN_HEIGHT)
        self.plot.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.plot.showGrid(x=True, y=True, alpha=0.18)
        self.plot.getAxis("bottom").setStyle(showValues=False)
        self.plot.setMouseEnabled(x=True, y=False)
        self.plot.hideButtons()
        # Traces carry every sample; pyqtgraph thins what it paints to
        # the pixels available and to the visible x-range. These are
        # settings of the plot: it applies them to each curve added.
        plot_item = self.plot.getPlotItem()
        plot_item.setDownsampling(auto=True, mode="peak")
        plot_item.setClipToView(True)
        # The chart sets the x-range itself (see ``_apply_x_range``).
        view = self.plot.getViewBox()
        view.enableAutoRange(axis=view.XAxis, enable=False)
        style_plot(self.plot)
        for ax in ("left", "bottom"):
            axis = self.plot.getAxis(ax)
            # Display rules already scale every channel and label its unit.
            # A second scale could put 600 on a seconds axis for 0.600 s.
            axis.enableAutoSIPrefix(False)
        self.plot.getAxis("left").setWidth(_LEFT_AXIS_WIDTH)
        # Crosshair (one per row; visibility toggled by parent on hover).
        self.cursor = pg.InfiniteLine(
            angle=90,
            movable=False,
            pen=_cursor_pen(),
        )
        self.cursor.setZValue(10)
        self.cursor.hide()
        self.plot.addItem(self.cursor, ignoreBounds=True)
        self.cursor_layer = CursorLayer(self.plot, self.cursor)
        # (lap_idx, column) → PlotDataItem. In stacked mode the column
        # is always the row's single channel.
        self.items: dict[tuple[int, str], pg.PlotDataItem] = {}
        # What each item currently shows, to skip updates that would
        # change nothing: (data signature, style signature).
        self.shown: dict[tuple[int, str], tuple[tuple, tuple]] = {}
        # InSim split markers (one InfiniteLine per split) and what they
        # were built from.
        self.sector_lines: list[pg.InfiniteLine] = []
        self.sector_signature: tuple | None = None
        # The corners of the track, shaded behind the traces (and numbered
        # on the first row), and what they were built from.
        self.band_items: list[QGraphicsRectItem | QGraphicsSimpleTextItem] = []
        self.band_signature: tuple | None = None
        view.sigRangeChanged.connect(self.position_bands)
        view.sigResized.connect(self.position_bands)
        # Delta row only: the zero baseline and the optional
        # theoretical-best overlay.
        self.zero_line: pg.InfiniteLine | None = None
        self.theo_best_item: pg.PlotDataItem | None = None
        # The names written above the plot, each with its colour: empty
        # for a row of one channel, whose name is on the y-axis.
        self.legend: list[tuple[str, str]] = []
        self._legend_ink = theme.current_skin().ink
        # Axis texts as last set, so an unchanged row is not relabelled.
        self.left_label: str | None = None
        self.bottom_label: tuple[bool, str] | None = None
        # The y-range as last set (``None``: fitted by pyqtgraph).
        self.y_range: tuple[float, float] | None = None
        # Height the row asks for; a strip also refuses to grow past it.
        self.min_height: int = _ROW_MIN_HEIGHT

    def view(self) -> pg.ViewBox:
        return self.plot.getViewBox()

    def position_bands(self, *_args) -> None:
        """Stretch the static corner marks to the plot's current y range."""
        if not self.band_items:
            return
        view = self.view()
        visible = view.viewRect()
        sx = visible.width() / max(view.width(), 1.0)
        sy = visible.height() / max(view.height(), 1.0)
        centre = visible.center().x()
        for item in self.band_items:
            if isinstance(item, QGraphicsRectItem):
                rect = item.rect()
                rect.setTop(visible.top())
                rect.setBottom(visible.bottom())
                item.setRect(rect)
            else:
                # Keep text upright and the same size as the view scales.
                # Anchor the label four pixels towards the inside of the plot.
                bounds = item.boundingRect()
                left = 4.0 if item.x() < centre else -bounds.width() - 4.0
                item.setTransform(
                    QTransform.fromScale(sx, -sy).translate(left, -bounds.height() / 2)
                )
                item.setY(visible.top() + visible.height() * 0.94)

    def set_legend(self, entries: list[tuple[str, str]]) -> None:
        """Name ``entries`` (``(name, colour)``) in a line above the plot.

        The line is the title of the plot: it takes its own height and
        never covers a sample. No entries, no line.
        """
        ink = theme.current_skin().ink
        if entries == self.legend and ink == self._legend_ink:
            return
        self.legend = list(entries)
        self._legend_ink = ink
        plot_item = self.plot.getPlotItem()
        if not entries:
            plot_item.setTitle(None)
            return
        text = " &nbsp;&nbsp; ".join(swatch_html(colour, name) for name, colour in entries)
        plot_item.setTitle(text, size="9pt", color=ink, justify="left")

    def legend_names(self) -> list[str]:
        """The names written above the plot, in order."""
        return [name for name, _colour in self.legend]

    def set_height(self, height: int, *, fixed: bool) -> None:
        """Ask for ``height`` pixels; ``fixed`` rows do not grow with the chart."""
        self.min_height = height
        self.plot.setMinimumHeight(height)
        self.plot.setMaximumHeight(height if fixed else 16_777_215)
        policy = QSizePolicy.Policy.Fixed if fixed else QSizePolicy.Policy.Expanding
        self.plot.setSizePolicy(QSizePolicy.Policy.Expanding, policy)

    def add_item(self, key: tuple[int, str], item: pg.PlotDataItem) -> None:
        self.plot.addItem(item)
        self.items[key] = item

    def remove_item(self, key: tuple[int, str]) -> None:
        item = self.items.pop(key, None)
        self.shown.pop(key, None)
        if item is not None:
            self.plot.removeItem(item)

    def dispose(self) -> None:
        """Take the row's widget out of the chart and schedule its deletion."""
        self.plot.setParent(None)
        self.plot.deleteLater()


class MultiChannelChart(QWidget):
    """A vertically-stacked, x-linked, cursor-synced multi-channel chart.

    Public API::

        chart = MultiChannelChart()
        chart.set_axis_kind("distance" | "time")
        chart.set_laps([lap1, lap2])
        chart.set_channels(["speed_ms", "throttle", "brake"])
    """

    # External cursor sync (consumed by the dock owner).
    cursor_moved = Signal(float)
    cursor_left = Signal()
    # The user zoomed or panned: the new x-range. Not emitted for
    # ``set_x_range`` / ``reset_zoom`` or when the data changes.
    x_range_changed = Signal(float, float)
    # The user double-clicked: the chart has gone back to the whole lap.
    zoom_reset = Signal()
    # The user clicked on a row.
    clicked = Signal()

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        analysis: bool = False,
        channel_headings: bool = False,
    ) -> None:
        super().__init__(parent)
        self._analysis = analysis
        self._channel_headings = channel_headings
        self._cache = LapArrayCache()
        self._laps: list[LapTelemetry] = []
        # id(lap) -> a number unique to this stay of the lap in the
        # chart. ``id`` alone can be reused by a later lap object.
        self._lap_serial: dict[int, int] = {}
        self._serial_counter: int = 0
        self._channels: list[str] = []
        self._axis_kind: str = "distance"
        # Overlay mode: group channels with the same units into a single
        # row. Normalize: rescale each trace to its own 0–1 range so
        # channels with very different magnitudes stay comparable.
        self._overlay: bool = False
        self._normalize: bool = False
        self._rows: dict[str, _Row] = {}
        self._row_order: list[str] = []
        # Optional delta-vs-reference row, shown above the channels
        # when there are >=2 laps and the x-axis is distance, unless the
        # owner shows the delta elsewhere (``set_delta_visible``).
        self._delta_row: _Row | None = None
        self._show_delta: bool = True
        # Stretches of the lap shaded on every row: ``(from, to, label)``
        # in metres of lap position (the corners of the track).
        self._bands: list[tuple[float, float, str]] = []
        # "Distance [m]" under the bottom row. A page of several charts
        # says it once, elsewhere, and saves the line on each of them.
        self._show_x_title: bool = True
        # Range of each scale over the loaded laps, by scale key. Worked
        # out when a row first needs it, forgotten when the laps change.
        self._y_ranges: dict[str, tuple[float, float] | None] = {}
        # X-range: the whole data until the user zooms (``_x_auto``),
        # then whatever the user left it at.
        self._x_auto: bool = True
        self._x_range: tuple[float, float] | None = None
        # InSim split distances of the reference lap (distance axis only).
        self._splits: list[float] = []
        # Set by the setters, cleared by ``_refresh``: the plots no
        # longer match the state / the laps or the axis kind changed.
        self._stale: bool = False
        self._stale_laps: bool = False
        # Splitter so the user can drag row heights to taste.
        self._splitter = QSplitter(Qt.Orientation.Vertical, self)
        self._splitter.setChildrenCollapsible(False)
        self._splitter.setHandleWidth(2)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self._splitter)

        # Throttle external cursor broadcasts to the screen refresh rate.
        self._cursor_throttle = QTimer(self)
        self._cursor_throttle.setSingleShot(True)
        self._cursor_throttle.setInterval(16)  # ~60 fps
        self._pending_cursor: float | None = None
        self._cursor_throttle.timeout.connect(self._flush_cursor)
        theme.on_skin_change(self._apply_skin)

    def _apply_skin(self) -> None:
        """Repaint existing traces, including the delta, without recomputing a comparison."""
        for row in self._all_rows():
            style_plot(row.plot)
            row.cursor.setPen(_cursor_pen())
            for line in row.sector_lines:
                line.setPen(pg.mkPen(guide_color(), width=1, style=Qt.PenStyle.DotLine))
            for mark in row.band_items:
                mark.setBrush(
                    _band_brush()
                    if isinstance(mark, QGraphicsRectItem)
                    else pg.mkBrush(theme.current_skin().soft)
                )
        if not self._stale:
            # The existing data signatures skip every setData() call.
            self._update_traces()
        delta = self._delta_row
        if delta is None:
            return
        if delta.zero_line is not None:
            delta.zero_line.setPen(
                pg.mkPen(theme.current_skin().soft, width=1, style=Qt.PenStyle.DotLine)
            )
        if delta.theo_best_item is not None:
            delta.theo_best_item.setPen(self._make_pen(guide_color(), Qt.PenStyle.DashLine, 1.5))
        if not self._stale_laps:
            for (lap_index, _), item in delta.items.items():
                self._style_delta(item, lap_index)
            self._delta_legend(delta)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def set_axis_kind(self, kind: str) -> None:
        if kind not in ("distance", "time"):
            return
        if kind == self._axis_kind:
            return
        self._axis_kind = kind
        # Metres and seconds share no range: start from the whole lap.
        self._x_auto = True
        self._x_range = None
        self._stale_laps = True
        self._request_refresh()

    def set_laps(self, laps: Sequence[LapTelemetry]) -> None:
        new = list(laps)
        if len(new) == len(self._laps) and all(
            a is b for a, b in zip(new, self._laps, strict=True)
        ):
            return  # the same laps: nothing to redraw
        # Drop cache entries for laps we're about to forget.
        kept = {id(lap) for lap in new}
        if not self.isVisible() and self._lap_serial.keys() - kept:
            # A filtered graph or hidden page defers its refresh until it
            # is shown. Its plot items also own arrays and rendered paths.
            for row in self._all_rows():
                for key in list(row.items):
                    row.remove_item(key)
        for lap in self._laps:
            if id(lap) not in kept:
                self._cache.drop_lap(lap)
                self._lap_serial.pop(id(lap), None)
        for lap in new:
            if id(lap) not in self._lap_serial:
                self._serial_counter += 1
                self._lap_serial[id(lap)] = self._serial_counter
        self._laps = new
        self._y_ranges.clear()
        self._stale_laps = True
        self._request_refresh()

    def set_delta_visible(self, visible: bool) -> None:
        """Show or leave out the delta-vs-reference row.

        A page of several charts shows the delta once: its owner turns
        the row off on all of them but one.
        """
        visible = bool(visible)
        if visible == self._show_delta:
            return
        self._show_delta = visible
        self._stale_laps = True  # the row is filled when the laps are
        self._request_refresh()

    def set_x_title_visible(self, visible: bool) -> None:
        """Write (or not) what the x-axis is under the bottom row; the ticks stay."""
        visible = bool(visible)
        if visible == self._show_x_title:
            return
        self._show_x_title = visible
        self._request_refresh()

    def set_bands(self, bands: Sequence[tuple[float, float, str]]) -> None:
        """Shade these stretches of the lap on every row: ``(from_m, to_m, label)``.

        For the corners of the track: a faint band behind the traces from
        where each corner starts to where it ends, with its number at the
        top of the first row. They are positions on the lap, so they are
        drawn by distance only.
        """
        new = [(float(lo), float(hi), str(label)) for lo, hi, label in bands]
        if new == self._bands:
            return
        self._bands = new
        self._request_refresh()

    def bands(self) -> list[tuple[float, float, str]]:
        """The stretches shaded, as given to :meth:`set_bands`."""
        return list(self._bands)

    def split_positions(self) -> list[float]:
        """Where the dotted split lines are drawn (empty by time or without splits)."""
        return list(self._splits)

    def has_strips(self) -> bool:
        """True when a row of this chart is a strip of flags."""
        return any(row.kind == FLAG for row in self._all_rows())

    def has_shared_rows(self) -> bool:
        """True when a row draws several channels (laps then differ by line style)."""
        return any(len(row.channels) > 1 and row.kind != FLAG for row in self._all_rows())

    def has_lap_lines(self) -> bool:
        """Whether the configured channels include traces, even before first paint."""
        return any(display_for(column).kind != FLAG for column in self._channels)

    def has_delta(self) -> bool:
        """True when this chart has a delta to show with its laps and axis."""
        return self._show_delta and len(self._laps) >= 2 and self._axis_kind == "distance"

    def set_channels(self, channels: Sequence[str]) -> None:
        new = list(channels)
        if new == self._channels:
            return
        self._channels = new
        self._request_refresh()

    def set_overlay_mode(self, enabled: bool) -> None:
        """Toggle overlay-by-units mode.

        When enabled, channels with the same physical unit are drawn
        on the same row; lap index is encoded by line style instead of
        colour so the channel palette stays readable.
        """
        enabled = bool(enabled)
        if enabled == self._overlay:
            return
        self._overlay = enabled
        self._request_refresh()

    def set_normalize(self, enabled: bool) -> None:
        """Toggle per-trace 0–1 normalisation.

        Useful when overlaying channels with incompatible scales
        (e.g. throttle % vs vertical load N): in overlay mode the
        normalised channels then share one row, whatever their units.
        """
        enabled = bool(enabled)
        if enabled == self._normalize:
            return
        self._normalize = enabled
        self._request_refresh()

    def set_x_range(self, lo: float, hi: float) -> None:
        """Zoom to ``[lo, hi]`` (axis units), as the user would with the mouse."""
        lo, hi = float(lo), float(hi)
        if not (math.isfinite(lo) and math.isfinite(hi)) or hi <= lo:
            return
        self._x_auto = False
        self._x_range = (lo, hi)
        self._apply_x_range()

    def reset_zoom(self) -> None:
        """Show the whole lap again and follow the data from now on."""
        self._x_auto = True
        self._x_range = None
        self._apply_x_range()

    def x_range(self) -> tuple[float, float] | None:
        """The x-range on screen (axis units), or ``None`` before any plot exists."""
        anchor = self._anchor()
        if anchor is None:
            return self._x_range
        lo, hi = anchor.view().viewRange()[0]
        return float(lo), float(hi)

    def x_is_auto(self) -> bool:
        """True while the chart follows the data (the user has not zoomed)."""
        return self._x_auto

    def set_cursor_x(self, x: float, source: MultiChannelChart | None = None) -> None:
        """Set the crosshair on every row to ``x``. Re-entrancy safe."""
        if source is self:
            return
        for row in self._all_rows():
            row.cursor_layer.activate()
            row.cursor.setPos(x)
            row.cursor.show()

    def hide_cursor(self) -> None:
        for row in self._all_rows():
            row.cursor.hide()
            row.cursor_layer.deactivate()

    def has_visible_samples(self) -> bool:
        """Check the cached arrays for a PNG without building a CSV table."""
        window = None if self._x_auto else self.x_range()
        for row in self._rows.values():
            for index, column in row.items:
                x, y = self._cache.xy(self._laps[index], column, self._axis_kind)
                keep = np.isfinite(y) & np.isfinite(x)
                if window is not None:
                    keep &= (x >= window[0]) & (x <= window[1])
                if keep.any():
                    return True
        return False

    def visible_delta_frame(self) -> pd.DataFrame:
        """Return the original plotted comparisons within the visible distance interval."""
        row = self._delta_row
        if row is None:
            return pd.DataFrame()
        names = lap_display_names(self._laps)
        series = [(names[index], item) for (index, _), item in row.items.items()]
        if row.theo_best_item is not None:
            series.append((tr("theoretical best (best sectors)"), row.theo_best_item))
        window = None if self._x_auto else self.x_range()
        frames = []
        for name, item in series:
            x, y = item.getOriginalDataset()
            if x is None or y is None:
                continue
            keep = np.isfinite(x) & np.isfinite(y)
            if window is not None:
                keep &= (x >= window[0]) & (x <= window[1])
            frames.append(
                pd.DataFrame(
                    {tr("Lap"): name, tr("Distance [m]"): x[keep], tr("Δt vs ref [s]"): y[keep]}
                )
            )
        return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()

    def visible_frame(self) -> pd.DataFrame:
        """The data on screen as a table: one row per sample and lap.

        Columns: ``lap`` (its name), the x-axis (``distance_m`` or
        ``time_s``) and one column per channel of the chart. Only the
        samples inside the visible x-range are included, all of them:
        this is the data, not the thinned set that gets painted, and
        never the 0–1 normalised values. A channel a lap lacks is NaN.
        A chart with no channels or no laps gives an empty table.
        """
        x_name = "distance_m" if self._axis_kind == "distance" else "time_s"
        channels = list(dict.fromkeys(self._channels))
        window = None if self._x_auto else self.x_range()
        frames: list[pd.DataFrame] = []
        names = lap_display_names(self._laps)
        for index, lap in enumerate(self._laps if channels else []):
            x = self._cache.x(lap, self._axis_kind)
            keep = np.ones(x.size, dtype=bool)
            if window is not None:
                keep = (x >= window[0]) & (x <= window[1])
            data: dict[str, object] = {"lap": names[index], x_name: x[keep]}
            for col in channels:
                try:
                    data[col] = self._cache.y(lap, col)[keep]
                except (KeyError, TypeError):
                    data[col] = np.full(int(keep.sum()), np.nan)
            frames.append(pd.DataFrame(data))
        if not frames:
            return pd.DataFrame(columns=["lap", x_name, *channels])
        return pd.concat(frames, ignore_index=True)

    # ------------------------------------------------------------------
    # Refresh pipeline
    # ------------------------------------------------------------------

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._refresh()

    def _request_refresh(self) -> None:
        self._stale = True
        self._refresh()

    def _refresh(self) -> None:
        """Bring the plots in line with the state, if the chart is on screen.

        Every step compares what is there with what is wanted, so running
        the whole sequence after a small change costs a small update.
        """
        if not self._stale or not self.isVisible():
            return
        laps_changed = self._stale_laps
        self._stale = False
        self._stale_laps = False
        self._remember_x_range()
        self._sync_delta_row()
        self._sync_rows()
        self._link_rows()
        self._update_traces()
        if laps_changed:
            self._update_delta_traces()
            self._splits = self._split_distances() if self._axis_kind == "distance" else []
        self._sync_sector_markers()
        self._sync_bands()
        self._apply_x_range()

    def _all_rows(self) -> list[_Row]:
        """Every row in display order (the delta row, if any, first)."""
        rows = [self._rows[key] for key in self._row_order if key in self._rows]
        if self._delta_row is not None:
            rows.insert(0, self._delta_row)
        return rows

    def _anchor(self) -> _Row | None:
        """The row that owns the x-range; the others are linked to it."""
        rows = self._all_rows()
        return rows[0] if rows else None

    # ------------------------------------------------------------------
    # Rows
    # ------------------------------------------------------------------

    def _compute_groups(self) -> list[tuple[str, list[str], str, str]]:
        """Return ``[(group_key, channels, unit shown, kind), ...]`` in display order.

        Stacked mode: one group per channel. Overlay mode: channels that
        can share an axis share a group, ordered by first occurrence:
        the ones with the same scale key (the four wheels of a quantity,
        the forces) and the ones shown with the same unit and the same
        axis rule (throttle and brake; the two accelerations). A slip
        ratio and a pedal are both per cent and do not share a row. With
        normalisation on, every channel that is not a flag shares one
        group whatever its unit, since each trace is then drawn on its
        own 0–1 scale; flags keep their strip.
        """
        channels = list(dict.fromkeys(self._channels))
        if not self._overlay:
            return [
                (col, [col], display_for(col).unit, _row_kind(display_for(col))) for col in channels
            ]
        order: list[str] = []
        grouped: dict[str, list[str]] = {}
        for col in channels:
            display = display_for(col)
            if self._normalize and display.kind != FLAG:
                key = _NORMALIZED_GROUP_KEY
            else:
                key = "__group__" + _axis_key(display)
            if key not in grouped:
                order.append(key)
                grouped[key] = []
            grouped[key].append(col)
        out: list[tuple[str, list[str], str, str]] = []
        for key in order:
            first = display_for(grouped[key][0])
            unit = "" if key == _NORMALIZED_GROUP_KEY else first.unit
            kind = "" if key == _NORMALIZED_GROUP_KEY else _row_kind(first)
            out.append((key, grouped[key], unit, kind))
        return out

    def _row_axis_label(self, row: _Row) -> str:
        if row.kind == FLAG:
            return ""  # the names are above the strip
        normalized = self._normalize
        units = "" if normalized and len(row.channels) > 1 else row.units
        tail = f" [{units}]" if units else ""
        if self._channel_headings:
            # A specialist channel name can be much longer than the row is tall.
            return "0–1" if normalized else units
        if self._analysis and len(row.channels) == 1 and not normalized:
            # The section heading already names the channel. A short label
            # also fits the four smaller plots in a wheel grid.
            wheel = wheel_of(row.channels[0])
            return f"{wheel}{tail}" if wheel else units
        if len(row.channels) == 1:
            name = channel_label(row.channels[0])
        else:
            name = family_label(row.channels)
        if normalized:
            return tr("normalized 0–1") if len(row.channels) > 1 else f"{name} · 0–1"
        if name:
            return f"{name}{tail}"
        return f"[{units}]" if units else tr("(mixed)")

    @staticmethod
    def _normalize_array(y: np.ndarray) -> np.ndarray:
        y = np.asarray(y, dtype=float)
        finite = y[np.isfinite(y)] if y.size else y
        if finite.size == 0:
            return y
        lo = float(finite.min())
        hi = float(finite.max())
        if hi - lo < 1e-12:
            return np.zeros_like(y)
        return (y - lo) / (hi - lo)

    def _new_row(self, key: str, channels: list[str], units: str, kind: str = "") -> _Row:
        row = _Row(key, channels, units, kind)
        self._wire_row(row)
        return row

    def _sync_rows(self) -> None:
        """Add/remove plot rows so they match the channel groups.

        Rows that stay are kept as they are, with their trace items; a
        group that gained or lost a channel keeps its row too.
        """
        groups = self._compute_groups()
        wanted_keys = [g[0] for g in groups]
        # Remove rows no longer needed, and the ones that change kind (a
        # strip and a plot of traces are set up differently).
        kinds = {g[0]: g[3] for g in groups}
        for key in list(self._rows):
            if key not in wanted_keys or self._rows[key].kind != kinds[key]:
                self._rows.pop(key).dispose()
        # The delta row, when there is one, is the first widget.
        offset = 1 if self._delta_row is not None else 0
        for position, (key, channels, units, kind) in enumerate(groups):
            row = self._rows.get(key)
            if row is None:
                row = self._new_row(key, channels, units, kind)
                self._rows[key] = row
                if not self._analysis and not self._channel_headings:
                    row.plot.setToolTip(
                        channel_info(channels[0]).tooltip_html(
                            translate=tr,
                            language=current_language(),
                        )
                    )
                if kind == FLAG:
                    # A lane is on or off: no scale to read.
                    row.plot.getAxis("left").setTicks([[]])
                    row.plot.showGrid(x=True, y=False, alpha=0.18)
            else:
                row.channels = list(channels)
                row.units = units
            left = self._row_axis_label(row)
            if row.left_label != left:
                row.plot.getAxis("left").setLabel(left or None, color=theme.current_skin().ink)
                row.left_label = left
            if self._splitter.indexOf(row.plot) != position + offset:
                self._splitter.insertWidget(position + offset, row.plot)
        self._row_order = wanted_keys
        # Bottom row gets x tick labels; everyone else hides them.
        for i, key in enumerate(self._row_order):
            row = self._rows[key]
            is_bottom = i == len(self._row_order) - 1
            titled = is_bottom and self._show_x_title
            bottom = (is_bottom, self._axis_kind if titled else "")
            if row.bottom_label != bottom:
                axis = row.plot.getAxis("bottom")
                axis.setStyle(showValues=is_bottom)
                if titled:
                    axis.setLabel(_x_axis_label(self._axis_kind), color=theme.current_skin().ink)
                else:
                    axis.showLabel(False)
                row.bottom_label = bottom
        self._update_min_height()

    def _sync_delta_row(self) -> None:
        """Insert/remove the delta-vs-reference row at index 0.

        Shown only when there are >=2 laps and the x-axis is distance.
        """
        want = self.has_delta()
        if want and self._delta_row is None:
            row = self._new_row(_DELTA_KEY, [_DELTA_KEY], "s")
            label = "Δ [s]" if self._analysis else tr("Δt vs ref [s]")
            row.plot.getAxis("left").setLabel(label, color=theme.current_skin().ink)
            # Zero baseline for reference: one line for the row's life.
            row.zero_line = pg.InfiniteLine(
                angle=0,
                pos=0.0,
                movable=False,
                pen=pg.mkPen(theme.current_skin().soft, width=1, style=Qt.PenStyle.DotLine),
            )
            row.plot.addItem(row.zero_line, ignoreBounds=True)
            self._delta_row = row
            self._splitter.insertWidget(0, row.plot)
        elif not want and self._delta_row is not None:
            self._delta_row.dispose()
            self._delta_row = None
        self._update_min_height()

    def _link_rows(self) -> None:
        """Link every row's x-axis to the anchor row's ViewBox."""
        rows = self._all_rows()
        if not rows:
            return
        anchor_view = rows[0].view()
        if anchor_view.linkedView(anchor_view.XAxis) is not None:
            anchor_view.setXLink(None)
        for row in rows[1:]:
            view = row.view()
            if view.linkedView(view.XAxis) is not anchor_view:
                view.setXLink(anchor_view)

    def _update_min_height(self) -> None:
        """Size hint = what the rows ask for + handles, so a wrapping
        QScrollArea can show its vertical bar when channels overflow.
        """
        rows = self._all_rows()
        if not rows:
            self.setMinimumHeight(0)
            return
        handle = self._splitter.handleWidth()
        total = sum(row.min_height for row in rows) + (len(rows) - 1) * handle
        self.setMinimumHeight(total)

    # ------------------------------------------------------------------
    # X-range
    # ------------------------------------------------------------------

    def _data_x_extent(self) -> tuple[float, float] | None:
        """``(min, max)`` of the x arrays of every loaded lap, if any."""
        lo = math.inf
        hi = -math.inf
        for lap in self._laps:
            extent = self._cache.x_extent(lap, self._axis_kind)
            if extent is not None:
                lo = min(lo, extent[0])
                hi = max(hi, extent[1])
        if not (math.isfinite(lo) and math.isfinite(hi)):
            return None
        if hi <= lo:
            hi = lo + 1.0
        return lo, hi

    def _remember_x_range(self) -> None:
        """Note the user's x-range before the rows are rearranged.

        The anchor row may be about to go away (its channel unticked, or
        the delta row appearing above it); the range must survive it.
        """
        if self._x_auto:
            return
        anchor = self._anchor()
        if anchor is not None:
            lo, hi = anchor.view().viewRange()[0]
            self._x_range = (float(lo), float(hi))

    def _apply_x_range(self) -> None:
        """Put the wanted x-range on the anchor row; the links do the rest."""
        anchor = self._anchor()
        if anchor is None:
            return
        wanted = self._data_x_extent() if self._x_auto else self._x_range
        if wanted is None:
            return
        anchor.view().setXRange(wanted[0], wanted[1], padding=0)

    def _on_range_changed_by_user(self, *_args) -> None:
        """The user zoomed or panned a row: the x-range is theirs now."""
        self._x_auto = False
        anchor = self._anchor()
        if anchor is not None:
            lo, hi = anchor.view().viewRange()[0]
            self._x_range = (float(lo), float(hi))
            self.x_range_changed.emit(float(lo), float(hi))

    def _on_scene_clicked(self, event) -> None:
        """A click on a row: double = back to the whole lap."""
        if event.button() != Qt.MouseButton.LeftButton:
            return
        if event.double():
            self.reset_zoom()
            self.zoom_reset.emit()
        else:
            self.clicked.emit()

    # ------------------------------------------------------------------
    # Traces
    # ------------------------------------------------------------------

    def _trace_style(
        self, row: _Row, ch_idx: int, col: str, lap_idx: int
    ) -> tuple[str, Qt.PenStyle, str]:
        """``(colour, line style, name above the plot)`` of one trace."""
        style = _lap_style(lap_idx)
        if len(row.channels) == 1:
            return trace_color(lap_idx), style, channel_label(col)
        wheels = wheels_of(row.channels)
        if wheels is not None:
            # The four wheels of one quantity: each wheel keeps its colour
            # everywhere in Studio and its two letters are name enough.
            return theme.wheel_color(wheels[ch_idx]), style, wheels[ch_idx]
        colors = _LIGHT_CHANNEL_PALETTE if theme.current_skin().light else _OVERLAY_CHANNEL_PALETTE
        color = colors[ch_idx % len(colors)]
        return color, style, channel_label(col)

    def _scale_range(self, row: _Row) -> tuple[float, float] | None:
        """The y-range of ``row`` from the rule of its channels, in the unit shown.

        Channels with a scale key are measured together with every
        channel of that key the laps have, shown here or not: that is
        what puts a front wheel in one chart and a rear wheel in another
        on the same scale.
        """
        display = display_for(row.channels[0])
        key = display.share or "\x00".join(row.channels)
        if key in self._y_ranges:
            return self._y_ranges[key]
        series: list[tuple[str, np.ndarray]] = []
        for lap in self._laps:
            columns: list[str] = list(row.channels)
            if display.share:
                columns = [
                    col
                    for col in lap.enriched.columns
                    if display_for(str(col)).share == display.share
                ]
            for col in columns:
                try:
                    # Measure all four wheels but retain full-resolution
                    # arrays only for the traces this chart actually draws.
                    values = (
                        self._cache.y(lap, col) if col in self._channels else lap_y_array(lap, col)
                    )
                    series.append((col, values))
                except (KeyError, TypeError):
                    continue
        found = axis_range(series)
        self._y_ranges[key] = found
        return found

    def _label_strip(
        self, row: _Row, labels: dict[str, str], colours: dict[str, str], group: float
    ) -> None:
        """Say which lanes of a strip are which channel.

        The wheels of one quantity are named beside their lanes, on the
        y-axis (two letters fit there), and the quantity once above the
        strip. Anything else is named above the strip, in lane order.
        """
        axis = row.plot.getAxis("left")
        family = family_label(row.channels)
        if family:
            centre = (group - _LANE_GROUP_GAP - 1 + _LANE_FILL) / 2.0
            ticks = [
                ((len(row.channels) - 1 - index) * group + centre, labels[col])
                for index, col in enumerate(row.channels)
                if col in labels
            ]
            axis.setTicks([ticks])
            row.set_legend([(family, theme.current_skin().ink)])
            return
        axis.setTicks([[]])
        row.set_legend([(labels[col], colours[col]) for col in row.channels if col in labels])

    def _apply_y_range(self, row: _Row, lanes: float) -> None:
        """Give ``row`` the y-range its kind and its channels call for."""
        wanted: tuple[float, float] | None
        if row.kind == FLAG:
            wanted = (-0.15, lanes - 1 + _LANE_FILL + 0.15)
            padding = 0.0
        elif self._normalize:
            wanted, padding = (-0.02, 1.02), 0.0
        else:
            wanted, padding = self._scale_range(row), _Y_PADDING
        view = row.view()
        if wanted is None:
            # Nothing to go by (a channel no lap has): let the plot fit.
            if row.y_range is not None or not view.autoRangeEnabled()[1]:
                view.enableAutoRange(axis=view.YAxis, enable=True)
            row.y_range = None
            return
        if row.y_range != wanted:
            view.setYRange(wanted[0], wanted[1], padding=padding)
            row.y_range = wanted

    @staticmethod
    def _make_pen(color: str, style: Qt.PenStyle, width: float = 1.0) -> QPen:
        # A one-pixel cosmetic pen keeps Qt's fast path for dense telemetry.
        # Lap patterns, not wider strokes, separate overlapping samples.
        pen = QPen(pg.mkColor(color))
        pen.setWidthF(width)
        pen.setStyle(style)
        pen.setCosmetic(True)
        return pen

    def _update_traces(self) -> None:
        """Make every row show its (lap, channel) traces, reusing items.

        An item is created once and then updated with ``setData``; an
        item whose data and style are already right is not touched.
        """
        kind = self._axis_kind
        for key in self._row_order:
            row = self._rows.get(key)
            if row is None:
                continue
            wanted: list[tuple[int, str]] = []
            is_strip = row.kind == FLAG
            n_laps = max(len(self._laps), 1)
            # A strip stacks the lanes of its first channel on top, one
            # per lap, then a gap, then those of the next channel.
            group = n_laps + _LANE_GROUP_GAP
            lanes = len(row.channels) * group - _LANE_GROUP_GAP
            names: dict[str, str] = {}
            for ch_idx, col in enumerate(row.channels):
                display = display_for(col)
                for lap_idx, lap in enumerate(self._laps):
                    try:
                        xs, ys = self._cache.xy(lap, col, kind)
                    except (KeyError, TypeError):
                        # Column missing on this lap, or not numeric:
                        # no trace, and the other traces still draw.
                        continue
                    if xs.size == 0:
                        continue
                    item_key = (lap_idx, col)
                    wanted.append(item_key)
                    # The first lane is the top one.
                    lane = (len(row.channels) - 1 - ch_idx) * group + (n_laps - 1 - lap_idx)
                    data_sig = (
                        self._lap_serial[id(lap)],
                        kind,
                        self._normalize,
                        lane if is_strip else -1,
                    )
                    style_sig = self._trace_style(row, ch_idx, col, lap_idx)
                    color, style, name = style_sig
                    if is_strip:
                        # In a strip the lane tells laps and channels
                        # apart, the colour the lap; no dashes.
                        style = Qt.PenStyle.SolidLine
                        if len(row.channels) > 1 and n_laps > 1:
                            color = trace_color(lap_idx)
                        style_sig = (color, style, name)
                    names.setdefault(
                        col, color if not (is_strip and n_laps > 1) else theme.current_skin().ink
                    )
                    shown_data, shown_style = row.shown.get(item_key, (None, None))
                    item = row.items.get(item_key)
                    if item is None:
                        # Added empty, so that the plot's downsampling
                        # and clipping are in place before the samples
                        # arrive. The finite check stays at its default:
                        # NaN gaps are data here (a channel that exists
                        # only while braking) and must stay gaps.
                        item = pg.PlotDataItem(
                            pen=self._make_pen(color, style),
                            antialias=True,
                            name=name,
                            dynamicRangeLimit=None,
                        )
                        row.add_item(item_key, item)
                    elif shown_style != style_sig:
                        item.setPen(self._make_pen(color, style))
                        item.opts["name"] = name
                    if shown_style != style_sig and is_strip:
                        fill = pg.mkColor(color)
                        fill.setAlpha(150)
                        item.setFillBrush(pg.mkBrush(fill))
                    if shown_data != data_sig:
                        # Clipping to the view needs ascending x.
                        item.setClipToView(self._cache.x_is_sorted(lap, kind))
                        values = display.shown(ys)
                        if is_strip:
                            item.setFillLevel(float(lane))
                            values = lane + _LANE_FILL * np.clip(values, 0.0, 1.0)
                        elif self._normalize:
                            values = self._normalize_array(values)
                        item.setData(xs, values)
                    row.shown[item_key] = (data_sig, style_sig)
            for item_key in [k for k in row.items if k not in wanted]:
                row.remove_item(item_key)
            # The names of a shared row, and of every strip (it has no
            # y-axis to carry one), go above the plot, in channel order.
            labels = {key[1]: row.shown[key][1][2] for key in wanted}
            if is_strip:
                self._label_strip(row, labels, names, group)
                height = _STRIP_BASE_HEIGHT + _STRIP_LANE_HEIGHT * lanes
                row.set_height(round(height) + _LEGEND_LINE_HEIGHT, fixed=True)
            elif len(row.channels) > 1:
                row.set_legend([(labels[col], names[col]) for col in row.channels if col in labels])
            elif self._channel_headings and len(self._channels) > 1:
                row.set_legend([(channel_label(row.channels[0]), theme.current_skin().ink)])
            else:
                row.set_legend([])
            self._apply_y_range(row, lanes)
        self._update_min_height()

    def _update_delta_traces(self) -> None:
        """Recompute delta-vs-reference traces for every non-ref lap."""
        row = self._delta_row
        if row is None:
            return
        wanted: list[tuple[int, str]] = []
        if len(self._laps) >= 2 and self._axis_kind == "distance":
            ref = self._laps[0]
            for lap_idx, lap in enumerate(self._laps[1:], start=1):
                try:
                    cmp = LapComparison.from_laps(ref, lap)
                    d = cmp.distance_grid_m
                    dt = cmp.delta_time_s
                except Exception:
                    continue
                if d.size < 2 or dt.size != d.size:
                    continue
                item_key = (lap_idx, _DELTA_KEY)
                wanted.append(item_key)
                item = row.items.get(item_key)
                if item is None:
                    item = pg.PlotDataItem(
                        pen=None,
                        antialias=True,
                        name=f"delta_lap{lap_idx}",
                        dynamicRangeLimit=None,
                    )
                    row.add_item(item_key, item)
                self._style_delta(item, lap_idx)
                item.setData(d, dt)
        for item_key in [k for k in row.items if k not in wanted]:
            row.remove_item(item_key)
        if row.theo_best_item is not None:
            row.plot.removeItem(row.theo_best_item)
            row.theo_best_item = None
        self._rebuild_theo_best_trace()
        self._delta_legend(row)

    def _style_delta(self, item: pg.PlotDataItem, lap_index: int) -> None:
        # A single delta can be filled from the baseline. Multiple deltas use
        # the same light strokes and lap patterns as the channels below.
        single = len(self._laps) == 2
        style = Qt.PenStyle.SolidLine if single else _lap_style(lap_index)
        item.setPen(self._make_pen(trace_color(lap_index), style, 1.5 if single else 1.0))
        if self._analysis:
            # Only shade a single comparison; multiple fills hide the other laps.
            fill = pg.mkColor(trace_color(lap_index))
            fill.setAlpha(25)
            item.setFillLevel(0.0 if single else None)
            item.setFillBrush(pg.mkBrush(fill) if single else None)

    def _delta_legend(self, row: _Row) -> None:
        names = lap_display_names(self._laps)
        entries = [(names[index], trace_color(index)) for index, _ in sorted(row.items)]
        if row.theo_best_item is not None:
            entries.append((tr("theoretical best (best sectors)"), guide_color()))
        # A standalone delta strip in Analysis has the lap key just above it.
        row.set_legend([] if self._analysis and row.theo_best_item is None else entries)

    def delta_at(self, lap_index: int, distance_m: float) -> float | None:
        """Read the plotted comparison at a distance, without rebuilding it."""
        if self._delta_row is None or not math.isfinite(distance_m):
            return None
        item = self._delta_row.items.get((lap_index, _DELTA_KEY))
        if item is None:
            return None
        xs, ys = item.xData, item.yData
        if xs is None or ys is None or not len(xs) or not xs[0] <= distance_m <= xs[-1]:
            return None
        value = float(np.interp(distance_m, xs, ys))
        return value if math.isfinite(value) else None

    def _split_distances(self) -> list[float]:
        """Sorted split distances (m) from the reference lap, if any."""
        if not self._laps:
            return []
        try:
            return list(insim_split_distances_m(self._laps[0]))
        except Exception:
            return []

    def _ref_total_distance(self) -> float:
        """Where the reference lap ends on the distance axis (0 if unknown).

        Read from the same x array the traces are drawn with, so the last
        sector of the theoretical-best line ends where the lap does.
        """
        if not self._laps:
            return 0.0
        extent = self._cache.x_extent(self._laps[0], "distance")
        return extent[1] if extent is not None else 0.0

    def _rebuild_theo_best_trace(self) -> None:
        """Stepped trace of theoretical-best cumulative gap vs ref lap.

        The best time of each sector across the loaded laps
        (:func:`telemetry.sectors.theoretical_best`, cut at the splits of
        the reference lap), accumulated against the reference lap's own
        sector times. Drawn as a step curve so a sub-second improvement
        at a single sector is instantly visible.
        """
        row = self._delta_row
        if row is None or len(self._laps) < 2:
            return
        splits = self._split_distances()
        if not splits:
            return
        total_d = self._ref_total_distance()
        if total_d <= splits[-1]:
            return
        # The project's one computation of the theoretical best. The
        # reference lap takes part whatever it is: the line shows what it
        # loses to the best sectors, its own included.
        include = [index == 0 or bool(lap.is_flying) for index, lap in enumerate(self._laps)]
        try:
            best = theoretical_best(self._laps, boundaries_m=splits, include=include)
        except Exception:
            return
        if best is None or best.n_sectors != len(splits) + 1:
            return
        cum_gap = best.gap_to(0)[1:]
        if not np.isfinite(cum_gap).all():
            return  # the reference lap does not cover every sector
        # The gap is known at the end of each sector.
        sector_ends = [*splits, total_d]
        # Build a step curve starting at (0, 0).
        xs = np.concatenate(([0.0], np.asarray(sector_ends, dtype=float)))
        ys = np.concatenate(([0.0], cum_gap))
        pen = self._make_pen(guide_color(), Qt.PenStyle.DashLine, 1.5)
        item = pg.PlotDataItem(
            xs,
            ys,
            pen=pen,
            stepMode="left",
            antialias=True,
            name="theoretical_best",
        )
        item.setZValue(5)
        row.plot.addItem(item)
        # A handful of points: nothing to thin, and a step must not be cut.
        item.setDownsampling(auto=False)
        item.setClipToView(False)
        row.theo_best_item = item

    def _sync_bands(self) -> None:
        """Shade the bands on every row, and name them on the first one."""
        shown = self._bands if self._axis_kind == "distance" else []
        rows = self._all_rows()
        for position, row in enumerate(rows):
            signature = (tuple(shown), position == 0)
            if row.band_signature == signature:
                continue
            for item in row.band_items:
                row.plot.removeItem(item)
            row.band_items = []
            for lo, hi, label in shown:
                # A non-interactive mark needs no handles or per-edge listeners.
                band = QGraphicsRectItem(lo, 0, hi - lo, 1)
                band.setBrush(_band_brush())
                band.setPen(pg.mkPen(None))
                band.setZValue(-10)
                row.plot.addItem(band, ignoreBounds=True)
                row.band_items.append(band)
                if position == 0 and label:
                    # At the top of the first row, in the band it names.
                    text = QGraphicsSimpleTextItem(label)
                    text.setBrush(pg.mkBrush(theme.current_skin().soft))
                    text.setX((lo + hi) / 2.0)
                    text.setZValue(-9)
                    row.plot.addItem(text, ignoreBounds=True)
                    row.band_items.append(text)
            row.band_signature = signature
            row.position_bands()

    def _sync_sector_markers(self) -> None:
        """Show the InSim split markers of the reference lap on every row."""
        signature = (self._axis_kind, tuple(self._splits))
        pen = pg.mkPen(guide_color(), width=1, style=Qt.PenStyle.DotLine)
        for row in self._all_rows():
            if row.sector_signature == signature:
                continue
            for line in row.sector_lines:
                row.plot.removeItem(line)
            row.sector_lines = []
            for d in self._splits:
                line = pg.InfiniteLine(
                    pos=float(d),
                    angle=90,
                    movable=False,
                    pen=pen,
                )
                line.setZValue(2)
                row.plot.addItem(line, ignoreBounds=True)
                row.sector_lines.append(line)
            row.sector_signature = signature

    # ----- Cursor wiring -----------------------------------------------

    def _wire_row(self, row: _Row) -> None:
        plot = row.plot
        scene = plot.scene()

        def on_move(pos):
            vb = plot.getViewBox()
            if not plot.sceneBoundingRect().contains(pos):
                return
            mouse_point = vb.mapSceneToView(pos)
            x = float(mouse_point.x())
            self.set_cursor_x(x)
            self._pending_cursor = x
            if not self._cursor_throttle.isActive():
                self._cursor_throttle.start()

        scene.sigMouseMoved.connect(on_move)
        scene.sigMouseClicked.connect(self._on_scene_clicked)
        # Wheel and drag go to the row under the pointer; whichever row
        # it is, the zoom now belongs to the user.
        row.view().sigRangeChangedManually.connect(self._on_range_changed_by_user)
        # Hide cursor when the pointer leaves *all* rows; per-row leave
        # is too aggressive because moving between rows briefly leaves
        # the scene.
        plot.installEventFilter(self)

    def eventFilter(self, _watched, event):
        if event.type() in (event.Type.Leave,):
            # Use a short timer so a fast hop between rows doesn't blink
            # the cursor off-then-on.
            QTimer.singleShot(80, self, self._maybe_hide_cursor)
        return False

    def _maybe_hide_cursor(self) -> None:
        # If the mouse is no longer inside any row's viewport (the delta
        # row included), hide.
        for row in self._all_rows():
            if row.plot.underMouse():
                return
        self.hide_cursor()
        self.cursor_left.emit()

    def _flush_cursor(self) -> None:
        if self._pending_cursor is None:
            return
        x = self._pending_cursor
        self._pending_cursor = None
        self.cursor_moved.emit(x)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _row_kind(display: Display) -> str:
    """``FLAG`` for a channel drawn as a strip, "" for one drawn as a trace."""
    return FLAG if display.kind == FLAG else ""


def _axis_key(display: Display) -> str:
    """What two channels must have in common to be drawn on one axis."""
    if display.share:
        return f"share:{display.share}"
    return f"{display.kind}|{display.unit}|{display.fixed}|{display.symmetric}|{display.from_zero}"


def _x_axis_label(kind: str) -> str:
    return tr("Distance [m]") if kind == "distance" else tr("Time [s]")


__all__ = ["MultiChannelChart"]
