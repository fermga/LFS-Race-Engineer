"""Track-map dock: top-down XY view with a synchronized cursor dot.

Subscribes to:

* ``laps_selected``  → draws the path of every selected lap.
* ``cursor_moved``   → moves the cursor dot to where the first selected
  lap was at that cursor value: a lap position or a time, depending on
  the x-axis kind the signal bus holds (see
  :class:`lfs_telemetry.telemetry.track_map.LapTrace`).
* ``cursor_left``    → hides the cursor dot.
* ``x_axis_changed`` → the unit of the cursor changed; the dot is hidden
  until the next cursor value arrives in it.

The transport bar replays the first selected lap in real time (or slower,
or faster) by sending cursor values on the bus, in whichever kind is in
force, so the charts and the elevation dock follow. The other selected
laps run alongside as ghost dots, started from the same place on the lap.

Under the laps it draws what belongs to the track: the picture of the
environment, the reference line of the bundled racing-line table and,
when the LFS folder is known, the line the LFS AI drives with the car of
the lap (``data/knw/<TRACK>_<CAR>.knw``). The legend names what is drawn
and says why a layer is missing.

What is redrawn when
--------------------
Every item of the plot is created once and then updated:

* moving the cursor moves one dot (``setPos``): nothing is rebuilt;
* a lap added to or dropped from the selection changes its own polyline;
* the layers of the track are touched only when the track, the car, the
  LFS folder or one of their files changes, the picture only when the
  environment or its calibration does;
* the view is fitted when the track changes, not at every lap, so a zoom
  survives selecting another lap.

The picture of an environment (26 MB once decoded) is decoded on a worker
thread and kept for the last :attr:`TrackMapDock.PICTURE_CACHE_SIZE`
environments. :attr:`TrackMapDock.stats` counts every rebuild, for the
tests and the benchmark.

Renders with ``pyqtgraph`` so panning/zoom comes for free.
"""

from __future__ import annotations

import logging
import time
from collections import Counter, OrderedDict
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QImage, QImageReader, QPen, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSlider,
    QStyle,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ...telemetry import LapTelemetry
from ...telemetry.track.loader import find_racing_line_csv
from ...telemetry.track.overlay import (
    DEFAULT_CALIBRATION,
    OverlayCalibration,
    OverlayExtent,
    compute_overlay_extent_for_image,
    find_overlay_image,
    load_bundled_calibrations,
    load_overlay_calibrations,
    save_user_overlay_calibration,
    track_to_environment,
)
from ...telemetry.track_map import LapTrace, lap_trace
from ..i18n import tr
from ..models import LapLoader
from ..signals import SignalBus
from ..theme import CURSOR_COLOR, MUTED_COLOR, TEXT_COLOR, trace_color
from ._background import BackgroundJobs
from ._plot_items import CursorDot, TrackPictureItem
from .racing_line_loader import RacingLine, load_racing_line

_LOG = logging.getLogger(__name__)

#: Colours of the layers that belong to the track (also used by the legend).
_IDEAL_LINE_COLOR = "#ffffff"
_KNW_LINE_COLOR = "#ffd166"
_APEX_COLOR = "#ff5d6c"


#: Longest step of lap time one tick of the replay may take, in seconds of
#: wall clock. A tick that comes later than this (the window was busy, the
#: laptop slept) does not make the replay jump.
_MAX_TICK_S = 0.25

#: Points of a lap's polyline. A lap has some 10 000 samples; this many
#: draw the same line on any screen and repaint several times faster.
_OUTLINE_POINTS = 1500


def _file_stamp(path: Path) -> tuple[int, int]:
    """Date and size of ``path``: changes when the file does (raises if absent)."""
    st = path.stat()
    return st.st_mtime_ns, st.st_size


def _first_existing(candidates: list[Path]) -> tuple[Path, tuple[int, int]] | None:
    """The first of ``candidates`` that exists, with its stamp."""
    for candidate in candidates:
        try:
            return candidate, _file_stamp(candidate)
        except OSError:
            continue
    return None


def _decode_picture(path: Path) -> QImage:
    """Decode a picture file. Runs on a worker thread: no widgets, no pixmaps."""
    reader = QImageReader(str(path))
    image = reader.read()
    if image.isNull():
        raise ValueError(reader.errorString() or "not a picture Qt can read")
    return image


def _dashed_pen(colour: str, width: float, style: Qt.PenStyle) -> QPen:
    pen = QPen(pg.mkColor(colour))
    pen.setWidthF(width)
    pen.setStyle(style)
    pen.setCosmetic(True)
    return pen


class TrackMapDock(QWidget):
    """Top-down racing-line view with a moving cursor dot."""

    #: Decoded pictures kept: the environment on screen and the one before.
    PICTURE_CACHE_SIZE = 2

    def __init__(
        self,
        loader: LapLoader,
        signals: SignalBus,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._loader = loader
        self._signals = signals
        self._selection_order: list[Path] = []
        self._traces: dict[Path, LapTrace] = {}
        self._loaded_laps: dict[Path, LapTelemetry] = {}
        self._anchor_trace: LapTrace | None = None  # for cursor dot

        self._plot = pg.PlotWidget(self)
        self._plot.setBackground(None)  # inherit dark theme
        self._plot.setMenuEnabled(False)
        self._plot.hideButtons()
        self._plot.setAspectLocked(True)
        self._plot.showGrid(x=True, y=True, alpha=0.12)
        self._plot.getAxis("left").setLabel("Y [m]", color=TEXT_COLOR)
        self._plot.getAxis("bottom").setLabel("X [m]", color=TEXT_COLOR)
        for ax in ("left", "bottom"):
            axis = self._plot.getAxis(ax)
            axis.setTextPen(pg.mkPen(MUTED_COLOR))

        # How often each part of the map was rebuilt (see the module docstring).
        self.stats: Counter[str] = Counter()
        self._jobs = BackgroundJobs(self)
        view_box = self._plot.getViewBox()

        # Cursor dot: moved, never rebuilt, and no part of the view's range.
        self._dot = CursorDot(CURSOR_COLOR)
        view_box.addItem(self._dot, ignoreBounds=True)

        self._legend = QLabel(self)
        self._legend.setTextFormat(Qt.TextFormat.RichText)
        self._legend.setWordWrap(True)
        self._legend.setStyleSheet(
            "QLabel {"
            " background-color: rgba(15, 15, 18, 185);"
            " border: 1px solid rgba(120,120,130,150);"
            " border-radius: 6px;"
            " color: #cfd6dc;"
            " padding: 5px 7px;"
            " font-size: 11px;"
            "}"
        )
        # Why the AI line of the current track and car is not drawn ("" when
        # it is, or when there is nothing to draw it for).
        self._knw_problem: str = ""
        # Why the picture of the current environment is not shown ("" when
        # it is, or when there is none to show).
        self._overlay_problem: str = ""
        self._legend_plain: str = ""

        # Per-lap polylines. The items are kept in a pool and reused;
        # ``_lines`` maps the laps on screen to theirs.
        self._lap_items: list[pg.PlotDataItem] = []
        self._lap_item_content: list[tuple | None] = []
        self._lines: dict[Path, pg.PlotDataItem] = {}
        # Laps whose trace could not be built (not retried for the same object).
        self._bad_laps: dict[Path, LapTelemetry] = {}
        # What the view was last fitted to (a track, or a lap without one).
        self._fitted_for: object = None

        # Reference racing line (ideal line from racing_lines/<TRACK>).
        self._rline_curve = pg.PlotDataItem(
            pen=_dashed_pen(_IDEAL_LINE_COLOR, 1.0, Qt.PenStyle.DashLine),
            antialias=True,
            skipFiniteCheck=True,
            name="racing_line",
        )
        self._rline_curve.setOpacity(0.55)
        self._rline_curve.setZValue(-1)  # under the lap traces
        self._apex_scatter = pg.ScatterPlotItem(
            size=6,
            brush=pg.mkBrush(_APEX_COLOR),
            pen=pg.mkPen("#202830", width=0.8),
        )
        self._apex_scatter.setZValue(-1)
        self._apex_scatter.setOpacity(0.7)
        # Parsed tables, by file and date.
        self._rline_cache: dict[tuple, RacingLine | None] = {}
        self._rline_paths: dict[str, Path] = {}
        self._reference_key: object = None

        # Per-car KNW AI line overlay. The cache is keyed by the two files
        # and their dates: nothing is remembered about files that are not
        # there, so an LFS folder set later is found.
        self._knw_curve = pg.PlotDataItem(
            pen=_dashed_pen(_KNW_LINE_COLOR, 1.2, Qt.PenStyle.DotLine),
            antialias=True,
            skipFiniteCheck=True,
            name="knw",
        )
        self._knw_curve.setOpacity(0.85)
        self._knw_curve.setZValue(-0.5)  # just above the reference line
        self._knw_cache: dict[tuple, np.ndarray] = {}
        self._ai_key: object = None
        self._current_car: str | None = None
        for layer in (self._rline_curve, self._apex_scatter, self._knw_curve):
            layer.hide()
            self._plot.addItem(layer)

        # Picture of the environment. It stays out of the view's range: the
        # view fits the laps, not the 2.5 km of scenery around them.
        self._picture_item = TrackPictureItem()
        view_box.addItem(self._picture_item, ignoreBounds=True)
        self._overlay_calibrations: dict[str, OverlayCalibration] = load_overlay_calibrations()
        self._pixmaps: OrderedDict[Path, QPixmap] = OrderedDict()
        self._picture_paths: dict[str, Path] = {}
        # Files that could not be decoded, with their stamp: not tried again.
        self._picture_failures: dict[Path, tuple[tuple[int, int], str]] = {}
        self._overlay_visible: bool = True
        self._overlay_opacity: float = 0.35
        self._current_env: str | None = None

        # UI controls for the overlay (opacity slider + show toggle).
        self._overlay_check = QCheckBox(tr("Track image"), self)
        self._overlay_check.setChecked(self._overlay_visible)
        self._overlay_check.toggled.connect(self._on_overlay_toggled)
        self._overlay_slider = QSlider(Qt.Orientation.Horizontal, self)
        self._overlay_slider.setRange(0, 100)
        self._overlay_slider.setValue(int(self._overlay_opacity * 100))
        self._overlay_slider.setFixedWidth(140)
        self._overlay_slider.setToolTip(tr("Track image opacity"))
        self._overlay_slider.valueChanged.connect(self._on_overlay_opacity)
        overlay_label = QLabel(tr("Opacity"), self)
        overlay_label.setStyleSheet(f"color: {MUTED_COLOR};")
        self._overlay_calib_btn = QPushButton(tr("Calibrate map…"), self)
        self._overlay_calib_btn.setToolTip(
            tr(
                "Nudge / scale the track image so it lines up with the racing"
                " line. Saved per environment under your user profile."
            )
        )
        self._overlay_calib_btn.clicked.connect(self._on_calibrate_overlay)
        controls_row = QHBoxLayout()
        controls_row.setContentsMargins(2, 0, 2, 0)
        controls_row.addWidget(self._overlay_check)
        controls_row.addStretch(1)
        controls_row.addWidget(self._overlay_calib_btn)
        controls_row.addWidget(overlay_label)
        controls_row.addWidget(self._overlay_slider)

        # ----- Replay transport bar -----------------------------------
        # Animate the cursor along the anchor lap (and ghost dots along
        # every other selected lap) at variable speed. Drives the same
        # ``cursor_moved`` signal used by the chart crosshairs, so every
        # dock follows in lockstep — no extra wiring needed.
        self._playback_speeds: tuple[float, ...] = (
            0.25,
            0.5,
            1.0,
            2.0,
            4.0,
            8.0,
        )
        self._playback_speed_idx: int = 2  # 1.0×
        self._playback_t_s: float = 0.0
        self._playback_loop: bool = False
        self._shut_down = False
        # Wall clock of the replay (a test puts its own in) and its last tick.
        self._clock: Callable[[], float] = time.perf_counter
        self._last_tick: float | None = None
        # How far ahead of the anchor lap's clock each ghost lap's is, so
        # that all of them are at the same lap position at the same moment.
        self._ghost_lead_s: dict[Path, float] = {}
        self._anchor_path: Path | None = None
        # Ghost dots for non-anchor selected laps, keyed by capture path.
        self._ghost_dots: dict[Path, CursorDot] = {}

        self._playback_timer = QTimer(self)
        self._playback_timer.setInterval(33)  # ~30 Hz
        self._playback_timer.timeout.connect(self._on_playback_tick)

        style = self.style()

        def _tb(icon_enum, tip: str) -> QToolButton:
            btn = QToolButton(self)
            btn.setIcon(style.standardIcon(icon_enum))
            btn.setToolTip(tip)
            btn.setAutoRaise(True)
            return btn

        self._btn_skip_back = _tb(
            QStyle.StandardPixmap.SP_MediaSkipBackward,
            tr("Back to start (keep paused)"),
        )
        self._btn_slow = _tb(
            QStyle.StandardPixmap.SP_MediaSeekBackward,
            tr("Slow motion (decrease playback speed)"),
        )
        self._btn_play = _tb(
            QStyle.StandardPixmap.SP_MediaPlay,
            tr("Play / Pause animation along the lap"),
        )
        self._btn_stop = _tb(
            QStyle.StandardPixmap.SP_MediaStop,
            tr("Stop and hide cursor"),
        )
        self._btn_fast = _tb(
            QStyle.StandardPixmap.SP_MediaSeekForward,
            tr("Speed up playback"),
        )
        self._btn_skip_fwd = _tb(
            QStyle.StandardPixmap.SP_MediaSkipForward,
            tr("Jump to end of lap"),
        )

        self._speed_label = QLabel("1.0×", self)
        self._speed_label.setMinimumWidth(38)
        self._speed_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._speed_label.setStyleSheet(f"color: {TEXT_COLOR};")

        self._loop_check = QCheckBox(tr("Loop"), self)
        self._loop_check.setToolTip(
            tr("Restart from t=0 when the end of the lap is reached."),
        )

        self._scrub_slider = QSlider(Qt.Orientation.Horizontal, self)
        self._scrub_slider.setRange(0, 1000)
        self._scrub_slider.setValue(0)
        self._scrub_slider.setToolTip(
            tr("Scrub through the lap. Drag to seek; the cursor and chart crosshairs follow."),
        )
        # While the user drags, suspend autoplay so the slider position
        # isn't fought by the timer.
        self._scrub_slider.sliderPressed.connect(
            self._on_scrub_pressed,
        )
        self._scrub_slider.sliderReleased.connect(
            self._on_scrub_released,
        )
        self._scrub_slider.valueChanged.connect(self._on_scrub_changed)
        self._scrub_was_playing: bool = False

        self._time_label = QLabel("00:00.000 / 00:00.000", self)
        self._time_label.setStyleSheet(f"color: {MUTED_COLOR};")
        self._time_label.setMinimumWidth(135)
        self._time_label.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
        )

        self._btn_skip_back.clicked.connect(self._on_skip_back)
        self._btn_slow.clicked.connect(self._on_slower)
        self._btn_play.clicked.connect(self._on_play_pause)
        self._btn_stop.clicked.connect(self._on_stop)
        self._btn_fast.clicked.connect(self._on_faster)
        self._btn_skip_fwd.clicked.connect(self._on_skip_forward)
        self._loop_check.toggled.connect(self._on_loop_toggled)

        replay_row = QHBoxLayout()
        replay_row.setContentsMargins(2, 0, 2, 0)
        for w in (
            self._btn_skip_back,
            self._btn_slow,
            self._btn_play,
            self._btn_stop,
            self._btn_fast,
            self._btn_skip_fwd,
        ):
            replay_row.addWidget(w)
        replay_row.addWidget(self._speed_label)
        replay_row.addSpacing(8)
        replay_row.addWidget(self._loop_check)
        replay_row.addWidget(self._scrub_slider, 1)
        replay_row.addWidget(self._time_label)
        # Disabled until at least one lap with a usable time-axis lands.
        self._set_replay_enabled(False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.addWidget(self._plot)
        layout.addLayout(controls_row)
        layout.addLayout(replay_row)
        layout.addWidget(self._legend)

        self._update_legend()

        signals.laps_selected.connect(self._on_laps_selected)
        signals.cursor_moved.connect(self._on_cursor_moved)
        signals.cursor_left.connect(self._on_cursor_left)
        signals.x_axis_changed.connect(self._on_axis_changed)
        loader.lap_loaded.connect(self._on_lap_loaded)

    # ------------------------------------------------------------------
    # Public hooks
    # ------------------------------------------------------------------

    def _on_lap_loaded(self, path: Path, lap: LapTelemetry) -> None:
        path = Path(path)
        if path not in self._selection_order:
            return
        # The same lap delivered again (every tab asks for it) is not new.
        known = self._loaded_laps.get(path) is lap
        if not (known and (path in self._traces or self._bad_laps.get(path) is lap)):
            self._loaded_laps[path] = lap
            self._bad_laps.pop(path, None)
            try:
                self._traces[path] = lap_trace(lap)
            except Exception:
                # Whatever is wrong with this file, the other laps are still drawn.
                _LOG.exception("track map: %s cannot be drawn", path.name)
                self._traces.pop(path, None)
                self._bad_laps[path] = lap
        self._refresh()
        self._refresh_replay_ui()

    # ------------------------------------------------------------------
    # Slots
    # ------------------------------------------------------------------

    def _on_laps_selected(self, paths: list[Path]) -> None:
        # Track lap order so the first selected becomes the anchor.
        self._selection_order = [Path(p) for p in paths]
        wanted = set(self._selection_order)
        # Drop everything kept for laps no longer selected.
        for store in (self._traces, self._loaded_laps, self._bad_laps):
            for p in [p for p in store if p not in wanted]:
                store.pop(p, None)
        # Selection changed → reset playback so the slider/label reflect
        # the new anchor lap and ghosts vanish until the user replays.
        self._stop_playback()
        self._refresh()
        self._refresh_replay_ui()

    @property
    def _axis_kind(self) -> str:
        """The x-axis kind in force: the signal bus holds it, not this dock."""
        return self._signals.x_axis_kind()

    def _on_cursor_moved(self, x: float) -> None:
        trace = self._anchor_trace
        if trace is None:
            self._dot.hide()
            return
        # ``x`` is a lap position or a time: the bus says which.
        self._place_dot(trace, trace.time_at(self._axis_kind, float(x)))

    def _place_dot(self, trace: LapTrace, time_s: float) -> None:
        """Put the cursor dot where the car was ``time_s`` into the lap."""
        xm, ym = trace.xy_at_time(time_s) if np.isfinite(time_s) else (np.nan, np.nan)
        if not (np.isfinite(xm) and np.isfinite(ym)):
            self._dot.hide()
            return
        self._dot.move_to(xm, ym)

    def _on_cursor_left(self) -> None:
        self._dot.hide()

    def _on_axis_changed(self, _kind: str) -> None:
        # The last cursor value was in the other unit. During a replay the
        # dock knows where it is and says it again in the new one.
        self._dot.hide()
        if self._is_playing():
            self._emit_anchor_cursor()

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def wait_until_idle(self, timeout_ms: int = 30_000) -> bool:
        """Block until the picture being decoded, if any, is on the map.

        For tests and benchmarks; the application never waits.
        """
        return self._jobs.wait(timeout_ms)

    def _refresh(self) -> None:
        """Bring the map in line with the selection, changing only what differs."""
        self._sync_lap_lines()
        if self._selection_order and not any(p in self._loaded_laps for p in self._selection_order):
            # A new selection whose laps are still being loaded: what the
            # map shows of the track stays until the first of them arrives
            # (it is most often a lap of the same track).
            return
        track, car = self._anchor_track_and_car()
        self._sync_reference_line(track)
        self._sync_ai_line(track, car)
        self._sync_picture(track)
        self._update_legend()
        self._fit_view_to(track or self._anchor_path)
        # Showing or hiding an item does not tell the view its content
        # changed; this does, and only acts while the user has not zoomed.
        self._plot.getViewBox().updateAutoRange()

    def _lap_item(self, slot: int) -> pg.PlotDataItem:
        """The polyline item number ``slot``, created the first time it is needed."""
        while len(self._lap_items) <= slot:
            item = pg.PlotDataItem(antialias=True, skipFiniteCheck=True)
            item.hide()
            self._plot.addItem(item)
            self._lap_items.append(item)
            self._lap_item_content.append(None)
            self.stats["items_created"] += 1
        return self._lap_items[slot]

    def _sync_lap_lines(self) -> None:
        """One polyline per selected lap that has a path; the first is the anchor."""
        shown: dict[Path, pg.PlotDataItem] = {}
        self._anchor_trace = None
        self._anchor_path = None
        slot = 0
        for index, path in enumerate(self._selection_order):
            trace = self._traces.get(path)
            if trace is None or not trace.has_xy:
                continue
            item = self._lap_item(slot)
            before = self._lap_item_content[slot]
            if before is None or before[0] is not trace:
                x, y = trace.outline(_OUTLINE_POINTS)
                item.setData(x, y)
                self.stats["lap_lines"] += 1
            if before is None or before[1] != index:
                pen = QPen(pg.mkColor(trace_color(index)))
                pen.setWidthF(1.4)
                pen.setCosmetic(True)
                item.setPen(pen)
            self._lap_item_content[slot] = (trace, index)
            item.show()
            shown[path] = item
            if self._anchor_trace is None:
                self._anchor_trace = trace
                self._anchor_path = path
            slot += 1
        for extra in range(slot, len(self._lap_items)):
            if self._lap_item_content[extra] is not None:
                self._lap_items[extra].hide()
                self._lap_items[extra].setData([], [])
                self._lap_item_content[extra] = None
        self._lines = shown
        if self._anchor_trace is None:
            self._dot.hide()

    def _anchor_track_and_car(self) -> tuple[str | None, str | None]:
        """Track and car of the anchor lap, upper case; ``None`` when unknown."""
        if self._anchor_path is None:
            return None, None
        summary = getattr(self._loaded_laps.get(self._anchor_path), "summary", None) or {}
        track = str(summary.get("track") or "").strip().upper() or None
        car = str(summary.get("car") or "").strip().upper() or None
        return track, car

    def _fit_view_to(self, subject: object) -> None:
        """Fit the view when the map shows another track; leave a zoom alone otherwise.

        An empty map changes nothing: replacing the selection empties it
        for a moment, and the zoom must survive that.
        """
        if not self._lines or subject == self._fitted_for:
            return
        self._fitted_for = subject
        # The view then follows its content until the user zooms or pans.
        self._plot.getViewBox().enableAutoRange()
        self.stats["view_fits"] += 1

    # ------------------------------------------------------------------
    # Replay transport (play / pause / stop / scrub / ghosts)
    # ------------------------------------------------------------------

    def _anchor_duration_s(self) -> float:
        """Lap duration of the anchor lap, or 0 if not playable."""
        trace = self._traces.get(self._anchor_path) if self._anchor_path is not None else None
        if trace is None or not trace.has_xy:
            return 0.0
        return trace.duration_s

    def _set_replay_enabled(self, enabled: bool) -> None:
        for w in (
            self._btn_skip_back,
            self._btn_slow,
            self._btn_play,
            self._btn_stop,
            self._btn_fast,
            self._btn_skip_fwd,
            self._loop_check,
            self._scrub_slider,
        ):
            w.setEnabled(enabled)

    def _refresh_replay_ui(self) -> None:
        """Sync the transport bar with the current anchor lap."""
        dur = self._anchor_duration_s()
        playable = dur > 0.0
        self._set_replay_enabled(playable)
        if not playable:
            self._stop_playback()
            self._time_label.setText("00:00.000 / 00:00.000")
            self._scrub_slider.blockSignals(True)
            self._scrub_slider.setValue(0)
            self._scrub_slider.blockSignals(False)
            return
        # Clamp current playback time into the new lap's range.
        self._playback_t_s = max(0.0, min(self._playback_t_s, dur))
        self._update_time_label()
        self._sync_slider_from_time()

    def _update_time_label(self) -> None:
        dur = self._anchor_duration_s()

        def fmt(t: float) -> str:
            t = max(0.0, t)
            m = int(t // 60)
            s = t - 60 * m
            return f"{m:02d}:{s:06.3f}"

        self._time_label.setText(f"{fmt(self._playback_t_s)} / {fmt(dur)}")

    def _sync_slider_from_time(self) -> None:
        dur = self._anchor_duration_s()
        if dur <= 0:
            val = 0
        else:
            frac = max(0.0, min(1.0, self._playback_t_s / dur))
            val = round(frac * self._scrub_slider.maximum())
        self._scrub_slider.blockSignals(True)
        self._scrub_slider.setValue(val)
        self._scrub_slider.blockSignals(False)

    def _emit_anchor_cursor(self) -> None:
        """Send the replay position on the bus, in the x-axis kind in force.

        ``_playback_t_s`` is seconds into the anchor lap. On the time axis
        that is the cursor value itself; on the distance axis it is the
        continuous lap position the car had then. Every chart and dock,
        this one included, follows the same ``cursor_moved``.
        """
        trace = self._traces.get(self._anchor_path) if self._anchor_path is not None else None
        if trace is None:
            return
        value = trace.value_at(self._axis_kind, self._playback_t_s)
        if np.isfinite(value):
            self._signals.cursor_moved.emit(float(value))
        else:
            # A lap without lap position on the distance axis: nobody else
            # can follow it, but the map knows where the car was.
            self._place_dot(trace, self._playback_t_s)

    def _sync_ghost_clocks(self) -> None:
        """Start every lap of the replay from the same place on the lap.

        The files of two laps are cut at different places (one from the
        grid, the next a few metres after the line), so "the same time
        since the first sample" puts them apart before they move. The
        laps are lined up at the first lap position all of them have; a
        lap without position, or sharing none, runs from its own start.
        """
        self._ghost_lead_s = {}
        anchor = self._traces.get(self._anchor_path) if self._anchor_path is not None else None
        if anchor is None:
            return
        others = {
            p: t for p in self._selection_order if (t := self._traces.get(p)) and t is not anchor
        }
        ranges = [t.position_range for t in (anchor, *others.values())]
        if any(r is None for r in ranges):
            return
        meet_at = max(r[0] for r in ranges if r is not None)
        if any(r is not None and r[1] < meet_at for r in ranges):
            return
        anchor_time = anchor.time_at_position(meet_at)
        for path, trace in others.items():
            self._ghost_lead_s[path] = trace.time_at_position(meet_at) - anchor_time

    def _update_ghost_dots(self) -> None:
        """Place a ghost dot on each non-anchor selected lap.

        Each lap is sampled on its own clock, lined up with the anchor's
        by :meth:`_sync_ghost_clocks`, so the dots race along the track
        like a MoTeC overlay replay.
        """
        order = self._selection_order
        if not order or self._anchor_path is None:
            self._hide_ghost_dots()
            return

        for idx, path in enumerate(order):
            if path == self._anchor_path:
                continue
            trace = self._traces.get(path)
            if trace is None or not trace.has_xy or trace.duration_s <= 0.0:
                self._drop_ghost(path)
                continue
            own_time = self._playback_t_s + self._ghost_lead_s.get(path, 0.0)
            xm, ym = trace.xy_at_time(min(max(own_time, 0.0), trace.duration_s))
            ghost = self._ghost_dots.get(path)
            if ghost is None:
                # Just below the anchor cursor.
                ghost = CursorDot(trace_color(idx), size_px=9.0, z=19.0)
                self._plot.getViewBox().addItem(ghost, ignoreBounds=True)
                self._ghost_dots[path] = ghost
                self.stats["items_created"] += 1
            ghost.move_to(xm, ym)

        # Drop ghosts for laps no longer selected.
        keep = set(order)
        for p in [p for p in self._ghost_dots if p not in keep or p == self._anchor_path]:
            self._drop_ghost(p)

    def _drop_ghost(self, path: Path) -> None:
        ghost = self._ghost_dots.pop(path, None)
        if ghost is not None:
            self._plot.getViewBox().removeItem(ghost)

    def _hide_ghost_dots(self) -> None:
        for p in list(self._ghost_dots):
            self._drop_ghost(p)

    def _start_playback(self) -> None:
        if self._shut_down or self._anchor_duration_s() <= 0:
            return
        self._sync_ghost_clocks()
        self._last_tick = self._clock()
        self._playback_timer.start()
        self._btn_play.setIcon(
            self.style().standardIcon(QStyle.StandardPixmap.SP_MediaPause),
        )
        self._btn_play.setToolTip(tr("Pause animation"))
        # Push the cursor immediately so the user sees feedback even
        # before the first timer tick fires.
        self._emit_anchor_cursor()
        self._update_ghost_dots()

    def _pause_playback(self) -> None:
        self._playback_timer.stop()
        self._last_tick = None
        self._btn_play.setIcon(
            self.style().standardIcon(QStyle.StandardPixmap.SP_MediaPlay),
        )
        self._btn_play.setToolTip(tr("Play animation along the lap"))

    def _stop_playback(self) -> None:
        self._pause_playback()
        self._playback_t_s = 0.0
        self._update_time_label()
        self._sync_slider_from_time()
        self._hide_ghost_dots()
        self._signals.cursor_left.emit()

    def shutdown(self) -> None:
        """Stop the replay timer and the background work, for good.

        The main window calls this when it closes: a dock inside it never
        gets a close event of its own, so nothing else would stop the
        ~30 Hz timer or wait for a picture still being decoded. Safe to
        call more than once; afterwards the dock starts no replay and
        no background job.
        """
        self._shut_down = True
        self._pause_playback()
        self._hide_ghost_dots()
        self._jobs.shutdown()

    def closeEvent(self, event) -> None:
        # Only reached when the dock is a window of its own (tests).
        self.shutdown()
        super().closeEvent(event)

    def _is_playing(self) -> bool:
        return self._playback_timer.isActive()

    def _on_play_pause(self) -> None:
        if self._is_playing():
            self._pause_playback()
        else:
            # If we're at (or beyond) the end, rewind so Play does the
            # natural thing instead of refusing to start.
            if self._playback_t_s >= self._anchor_duration_s() - 1e-3:
                self._playback_t_s = 0.0
                self._update_time_label()
                self._sync_slider_from_time()
            self._start_playback()

    def _on_stop(self) -> None:
        self._stop_playback()

    def _on_skip_back(self) -> None:
        # Skip-back parks at t=0 paused, like a video player rewind.
        self._pause_playback()
        self._sync_ghost_clocks()
        self._playback_t_s = 0.0
        self._update_time_label()
        self._sync_slider_from_time()
        self._emit_anchor_cursor()
        self._update_ghost_dots()

    def _on_skip_forward(self) -> None:
        dur = self._anchor_duration_s()
        if dur <= 0:
            return
        self._pause_playback()
        self._sync_ghost_clocks()
        self._playback_t_s = dur
        self._update_time_label()
        self._sync_slider_from_time()
        self._emit_anchor_cursor()
        self._update_ghost_dots()

    def _set_speed_index(self, idx: int) -> None:
        idx = max(0, min(len(self._playback_speeds) - 1, idx))
        self._playback_speed_idx = idx
        self._speed_label.setText(f"{self._playback_speeds[idx]:g}×")

    def _on_slower(self) -> None:
        self._set_speed_index(self._playback_speed_idx - 1)

    def _on_faster(self) -> None:
        self._set_speed_index(self._playback_speed_idx + 1)

    def _on_loop_toggled(self, checked: bool) -> None:
        self._playback_loop = bool(checked)

    def _on_scrub_pressed(self) -> None:
        self._scrub_was_playing = self._is_playing()
        if self._scrub_was_playing:
            self._pause_playback()

    def _on_scrub_released(self) -> None:
        if self._scrub_was_playing:
            self._start_playback()
        self._scrub_was_playing = False

    def _on_scrub_changed(self, value: int) -> None:
        dur = self._anchor_duration_s()
        if dur <= 0:
            return
        frac = float(value) / float(self._scrub_slider.maximum() or 1)
        self._playback_t_s = max(0.0, min(dur, frac * dur))
        self._sync_ghost_clocks()
        self._update_time_label()
        self._emit_anchor_cursor()
        self._update_ghost_dots()

    def _on_playback_tick(self) -> None:
        dur = self._anchor_duration_s()
        if dur <= 0:
            self._stop_playback()
            return
        # Advance by the time that really went by since the last tick,
        # not by the timer's nominal interval: ticks come late whenever
        # the window is busy, and the replay would run slow.
        now = self._clock()
        elapsed = now - self._last_tick if self._last_tick is not None else 0.0
        self._last_tick = now
        speed = self._playback_speeds[self._playback_speed_idx]
        self._playback_t_s += min(max(elapsed, 0.0), _MAX_TICK_S) * speed
        if self._playback_t_s >= dur:
            if self._playback_loop:
                # Wrap modulo lap duration so high speeds don't skip a
                # whole lap when the overshoot exceeds dt × 1.
                self._playback_t_s = self._playback_t_s % dur
            else:
                self._playback_t_s = dur
                self._emit_anchor_cursor()
                self._update_ghost_dots()
                self._update_time_label()
                self._sync_slider_from_time()
                self._pause_playback()
                return
        self._emit_anchor_cursor()
        self._update_ghost_dots()
        self._update_time_label()
        self._sync_slider_from_time()

    # ------------------------------------------------------------------
    # Racing line overlay
    # ------------------------------------------------------------------

    @property
    def _rline_item(self) -> pg.PlotDataItem | None:
        """The reference line when it is on the map, else ``None``."""
        return self._rline_curve if self._rline_curve.isVisible() else None

    @property
    def _apex_item(self) -> pg.ScatterPlotItem | None:
        """The slow-point markers when they are on the map, else ``None``."""
        return self._apex_scatter if self._apex_scatter.isVisible() else None

    def _racing_line_file(self, track: str) -> Path | None:
        """The bundled table of ``track`` (the folder search is done once per track)."""
        path = self._rline_paths.get(track)
        if path is None or not path.exists():
            path = find_racing_line_csv(track)
            if path is None:
                self._rline_paths.pop(track, None)
                return None
            self._rline_paths[track] = path
        return path

    def _load_racing_line(self, track: str) -> RacingLine | None:
        """Return the reference :class:`RacingLine` for ``track`` or None.

        Reuses :func:`racing_line_loader.load_racing_line`, requesting
        the driven line (``x_line_m`` / ``y_line_m``) plus the target
        speed (``v_target_kmh``) used to pick apex markers. Parsed once
        per file.
        """
        csv = self._racing_line_file(track)
        if csv is None:
            return None
        try:
            key = (csv, _file_stamp(csv))
        except OSError:
            return None
        if key not in self._rline_cache:
            rl = load_racing_line(
                csv,
                x_col="x_line_m",
                y_col="y_line_m",
                value_col="v_target_kmh",
            )
            self._rline_cache[key] = None if rl.is_empty else rl
        return self._rline_cache[key]

    def _sync_reference_line(self, track: str | None) -> None:
        """Show the reference line of ``track``; nothing to do while it is the same."""
        csv = self._racing_line_file(track) if track else None
        key = (track, csv)
        if key == self._reference_key:
            return
        self._reference_key = key
        self._render_racing_line(track)

    def _render_racing_line(self, track: str | None) -> None:
        data = self._load_racing_line(track) if track else None
        if data is None or data.is_empty:
            self._rline_curve.hide()
            self._apex_scatter.hide()
            return
        self.stats["reference_line"] += 1
        pts = np.asarray(data.points, dtype=float)
        x_line = pts[:, 0]
        y_line = pts[:, 1]
        v_target = (
            np.asarray(data.values, dtype=float) if data.values else np.full(x_line.shape, np.nan)
        )
        self._rline_curve.setData(x_line, y_line)
        self._rline_curve.show()
        # Apex markers = slowest decile of the target-speed signal.
        v_clean = v_target[np.isfinite(v_target)]
        mask = np.zeros(x_line.shape, dtype=bool)
        if v_clean.size >= 10:
            mask = np.isfinite(v_target) & (v_target <= float(np.percentile(v_clean, 10.0)))
        if mask.any():
            self._apex_scatter.setData(x=x_line[mask], y=y_line[mask])
            self._apex_scatter.show()
        else:
            self._apex_scatter.hide()

    # ------------------------------------------------------------------
    # Per-car KNW AI line overlay
    # ------------------------------------------------------------------

    @staticmethod
    def _lfs_dirs() -> list[Path]:
        """The LFS folder set in the application, then any install found on
        the machine. Empty when there is none."""
        from ...lfs_paths import autodetect_candidates

        return autodetect_candidates()

    @staticmethod
    def _pth_search_paths(track: str) -> list[Path]:
        """Where the path file of ``track`` may be."""
        from ...lfs_paths import smx_dir

        return [smx_dir(d) / f"{track}.pth" for d in TrackMapDock._lfs_dirs()]

    @staticmethod
    def _knw_search_paths(track: str, car: str) -> list[Path]:
        """Where the AI knowledge file of ``car`` on ``track`` may be."""
        from ...lfs_paths import knw_dir

        return [knw_dir(d) / f"{track}_{car}.knw" for d in TrackMapDock._lfs_dirs()]

    def _load_knw_line(
        self,
        track: str,
        car: str,
    ) -> np.ndarray | None:
        """Return shape (N, 2) x/y of the KNW AI line, or None.

        When the line cannot be drawn, :attr:`_knw_problem` says why, in
        words for the user; the log has the detail.
        """
        from ...telemetry.track.knw import parse_knw
        from ...telemetry.track.pth import load_profile
        from ...telemetry.track.racing_line import compute_knw_line

        key = (track.upper(), car.upper())
        self._knw_problem = ""
        pth_candidates = self._pth_search_paths(key[0])
        knw_candidates = self._knw_search_paths(*key)
        if not pth_candidates or not knw_candidates:
            self._knw_problem = tr(
                "AI line not drawn: no LFS folder is set (Tools → Configure LFS…)."
            )
            return None
        for candidates in (pth_candidates, knw_candidates):
            if not any(p.exists() for p in candidates):
                self._knw_problem = tr("AI line not drawn: there is no {file} in {folder}.").format(
                    file=candidates[0].name, folder=candidates[0].parent
                )
                return None
        pth_path = next(p for p in pth_candidates if p.exists())
        knw_path = next(p for p in knw_candidates if p.exists())
        try:
            cache_key = (pth_path, _file_stamp(pth_path), knw_path, _file_stamp(knw_path))
            cached = self._knw_cache.get(cache_key)
            if cached is not None:
                return cached
            # Parsed once per file: every car of a track shares the profile.
            profile = load_profile(pth_path)
            knw = parse_knw(knw_path)
            line = compute_knw_line(profile, knw)
            xy = np.asarray(line.line_xy, dtype=float)
        except (OSError, ValueError, KeyError) as exc:
            # File vanished, malformed KNW/PTH binary, or the two files do
            # not belong together.
            _LOG.warning("KNW line of %s for %s not drawn: %s", key[1], key[0], exc)
            self._knw_problem = tr("AI line not drawn: {error}").format(error=exc)
            return None
        if xy.ndim != 2 or xy.shape[0] < 2:
            _LOG.warning("KNW line of %s for %s not drawn: no points", key[1], key[0])
            self._knw_problem = tr("AI line not drawn: {error}").format(
                error=tr("the files hold no path")
            )
            return None
        self._knw_cache[cache_key] = xy
        return xy

    @property
    def _knw_item(self) -> pg.PlotDataItem | None:
        """The AI line when it is on the map, else ``None``."""
        return self._knw_curve if self._knw_curve.isVisible() else None

    def _sync_ai_line(self, track: str | None, car: str | None) -> None:
        """Show the AI line of ``car`` on ``track``.

        Nothing is read again while the track, the car, the folders
        searched and the two files (by date and size) are the same.
        """
        key: object = None
        if track and car:
            pth = self._pth_search_paths(track)
            knw = self._knw_search_paths(track, car)
            key = (track, car, tuple(pth), tuple(knw), _first_existing(pth), _first_existing(knw))
        if key == self._ai_key:
            return
        self._ai_key = key
        self._render_knw_line(track, car)

    def _render_knw_line(
        self,
        track: str | None,
        car: str | None,
    ) -> None:
        self._current_car = car
        self._knw_problem = ""
        xy = self._load_knw_line(track, car) if track and car else None
        if xy is None:
            self._knw_curve.hide()
            return
        self.stats["ai_line"] += 1
        self._knw_curve.setData(xy[:, 0], xy[:, 1])
        self._knw_curve.show()

    # ------------------------------------------------------------------
    # Legend
    # ------------------------------------------------------------------

    def legend_text(self) -> str:
        """The legend as plain text: what is drawn and what is missing."""
        return self._legend_plain

    def _update_legend(self) -> None:
        """Name the layers that are drawn; say why one that should be is not."""

        def swatch(colour: str, glyph: str, label: str) -> tuple[str, str]:
            return (
                f"<span style='color:{colour}'>{glyph}</span> {label}",
                f"{glyph} {label}",
            )

        parts = [swatch(CURSOR_COLOR, "●", tr("cursor"))]
        if self._lines:
            parts.append(("", tr("laps in the colours of the selection")))
        if self._rline_item is not None:
            parts.append(swatch(_IDEAL_LINE_COLOR, "╌╌", tr("reference line")))
        if self._apex_item is not None:
            parts.append(swatch(_APEX_COLOR, "●", tr("slowest tenth of the reference line")))
        if self._knw_item is not None:
            parts.append(
                swatch(
                    _KNW_LINE_COLOR,
                    "···",
                    tr("AI line of {car}").format(car=self._current_car or ""),
                )
            )
        html = " · ".join(h or t for h, t in parts)
        plain = " · ".join(t for _h, t in parts)
        for problem in (self._knw_problem, self._overlay_problem):
            if problem:
                html += f"<br><span style='color:{MUTED_COLOR}'>{problem}</span>"
                plain += "\n" + problem
        self._legend_plain = plain
        self._legend.setText(f"<b>{tr('Legend')}</b> · {html}")

    # ------------------------------------------------------------------
    # Per-environment top-down image overlay (image of the LFS map view)
    # ------------------------------------------------------------------

    @property
    def _overlay_item(self) -> TrackPictureItem | None:
        """The picture when it is on the map, else ``None``."""
        return self._picture_item if self._picture_item.isVisible() else None

    def picture_cache_bytes(self) -> int:
        """Memory held by the decoded pictures (4 bytes per pixel)."""
        return sum(4 * pm.width() * pm.height() for pm in self._pixmaps.values())

    def _picture_path(self, env: str) -> Path | None:
        """The picture file of ``env`` (the folder search is done once per environment)."""
        path = self._picture_paths.get(env)
        if path is None or not path.exists():
            path = find_overlay_image(env)
            if path is None:
                self._picture_paths.pop(env, None)
                return None
            self._picture_paths[env] = path
        return path

    def _calibration_for(self, env: str) -> OverlayCalibration:
        return self._overlay_calibrations.get(env, DEFAULT_CALIBRATION)

    def _overlay_extent_for(self, env: str, pixmap: QPixmap) -> OverlayExtent:
        """World rectangle of the picture of ``env`` (see ``telemetry.track.overlay``)."""
        return compute_overlay_extent_for_image(
            (pixmap.width(), pixmap.height()), self._calibration_for(env)
        )

    def _sync_picture(self, track: str | None) -> None:
        """Show the picture of the environment of ``track``.

        A picture already decoded is only placed; one that is not is
        decoded on the worker thread and shown when it arrives.
        """
        env = track_to_environment(track or "")
        self._current_env = env
        self._overlay_problem = ""
        if not env or not self._overlay_visible:
            self._picture_item.hide()
            return
        path = self._picture_path(env)
        if path is None:
            self._picture_item.hide()
            return
        pixmap = self._pixmaps.get(path)
        if pixmap is None:
            self._picture_item.hide()
            self._request_picture(path)
            return
        self._pixmaps.move_to_end(path)
        if self._picture_item.pixmap().cacheKey() != pixmap.cacheKey():
            self.stats["picture"] += 1
        self._picture_item.show_picture(pixmap, self._overlay_extent_for(env, pixmap))
        self._picture_item.setOpacity(self._overlay_opacity)

    def _request_picture(self, path: Path) -> None:
        """Have ``path`` decoded off the GUI thread, unless it already failed."""
        try:
            stamp = _file_stamp(path)
        except OSError:
            return
        failure = self._picture_failures.get(path)
        if failure is not None and failure[0] == stamp:
            self._overlay_problem = failure[1]
            return
        if self._jobs.is_running(path):
            return
        self.stats["picture_decodes"] += self._jobs.submit(
            path,
            lambda: _decode_picture(path),
            lambda image, error: self._on_picture_decoded(path, stamp, image, error),
        )

    def _on_picture_decoded(
        self, path: Path, stamp: tuple[int, int], image: QImage | None, error: BaseException | None
    ) -> None:
        if error is not None or image is None:
            _LOG.warning("track picture %s could not be decoded: %s", path, error)
            message = tr("Track picture not shown: {file} could not be read.").format(file=path)
            self._picture_failures[path] = (stamp, message)
        else:
            self._pixmaps[path] = QPixmap.fromImage(image)
            self._pixmaps.move_to_end(path)
            while len(self._pixmaps) > self.PICTURE_CACHE_SIZE:
                self._pixmaps.popitem(last=False)
        # Still the picture the map is waiting for?
        if self._current_env and self._picture_paths.get(self._current_env) == path:
            self._sync_picture(self._current_env)
            self._update_legend()

    def _on_overlay_toggled(self, checked: bool) -> None:
        self._overlay_visible = bool(checked)
        self._sync_picture(self._current_env)
        self._update_legend()

    def _on_overlay_opacity(self, value: int) -> None:
        self._overlay_opacity = max(0.0, min(1.0, float(value) / 100.0))
        self._picture_item.setOpacity(self._overlay_opacity)

    # ------------------------------------------------------------------
    # Interactive overlay calibration
    # ------------------------------------------------------------------

    def _apply_calibration_preview(
        self,
        env: str,
        cal: OverlayCalibration,
    ) -> None:
        """Swap in *cal* for *env* and move the picture: nothing is decoded or copied."""
        self._overlay_calibrations[env] = cal
        self._sync_picture(self._current_env)
        self._update_legend()

    def _on_calibrate_overlay(self) -> None:
        env = self._current_env
        if not env:
            QMessageBox.information(
                self,
                tr("Calibrate map"),
                tr(
                    "Load a lap first so the map dock knows which environment"
                    " (BL, AS, KY, …) you want to calibrate."
                ),
            )
            return
        if self._picture_path(env) is None:
            QMessageBox.information(
                self,
                tr("Calibrate map"),
                tr("No track image is bundled for environment '{env}'.").format(env=env),
            )
            return
        original = self._calibration_for(env)

        dlg = QDialog(self)
        dlg.setWindowTitle(tr("Calibrate map · {env}").format(env=env))
        form = QFormLayout()

        def _spin(
            value: float,
            lo: float,
            hi: float,
            step: float,
            decimals: int,
        ) -> QDoubleSpinBox:
            sp = QDoubleSpinBox(dlg)
            sp.setRange(lo, hi)
            sp.setDecimals(decimals)
            sp.setSingleStep(step)
            sp.setValue(value)
            return sp

        dx_spin = _spin(original.dx_m, -5000.0, 5000.0, 1.0, 2)
        dy_spin = _spin(original.dy_m, -5000.0, 5000.0, 1.0, 2)
        scale_spin = _spin(original.scale, 0.5, 2.0, 0.001, 4)
        flip_chk = QCheckBox(tr("Flip image vertically"), dlg)
        flip_chk.setChecked(bool(original.flip_y))

        form.addRow(tr("dx (m, +east)"), dx_spin)
        form.addRow(tr("dy (m, +north)"), dy_spin)
        form.addRow(tr("scale ×"), scale_spin)
        form.addRow("", flip_chk)

        hint = QLabel(
            tr(
                "Track images are auto-aligned at 1 m/px centred on the"
                " world origin. These spinners apply optional residual"
                " nudges if a particular environment looks off. Save"
                " writes them to your user profile."
            ),
            dlg,
        )
        hint.setWordWrap(True)
        hint.setStyleSheet(f"color: {MUTED_COLOR};")

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
            | QDialogButtonBox.StandardButton.Reset,
            parent=dlg,
        )

        layout = QVBoxLayout(dlg)
        layout.addLayout(form)
        layout.addWidget(hint)
        layout.addWidget(buttons)

        def _current_cal() -> OverlayCalibration:
            return replace(
                original,
                dx_m=float(dx_spin.value()),
                dy_m=float(dy_spin.value()),
                scale=float(scale_spin.value()),
                flip_y=bool(flip_chk.isChecked()),
            )

        def _on_change(_=None) -> None:
            self._apply_calibration_preview(env, _current_cal())

        for sp in (dx_spin, dy_spin, scale_spin):
            sp.valueChanged.connect(_on_change)
        flip_chk.toggled.connect(_on_change)

        def _on_reset() -> None:
            # Back to the placement that ships with the application.
            bundled = load_bundled_calibrations().get(env, DEFAULT_CALIBRATION)
            dx_spin.setValue(bundled.dx_m)
            dy_spin.setValue(bundled.dy_m)
            scale_spin.setValue(bundled.scale)
            flip_chk.setChecked(bundled.flip_y)

        reset_btn = buttons.button(QDialogButtonBox.StandardButton.Reset)
        if reset_btn is not None:
            reset_btn.clicked.connect(_on_reset)
        buttons.accepted.connect(dlg.accept)
        buttons.rejected.connect(dlg.reject)

        result = dlg.exec()
        if result == QDialog.DialogCode.Accepted:
            cal = _current_cal()
            self._apply_calibration_preview(env, cal)
            try:
                path = save_user_overlay_calibration(env, cal)
            except OSError as exc:
                QMessageBox.warning(
                    self,
                    tr("Calibrate map"),
                    tr("Could not save calibration: {error}").format(error=exc),
                )
                return
            QMessageBox.information(
                self,
                tr("Calibrate map"),
                tr("Saved calibration for {env} to:\n{path}").format(env=env, path=path),
            )
        else:
            # Roll back the live preview.
            self._apply_calibration_preview(env, original)


__all__ = ["TrackMapDock"]
