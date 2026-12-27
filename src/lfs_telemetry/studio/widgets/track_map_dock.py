"""Track-map dock: the circuit from above, with one lap painted by a datum.

Three laps drawn on a circuit in three colours are one line: at that scale
they differ by a pixel. So the map shows *where on the track* something
happens: one lap is drawn as a wide line painted by the datum chosen in
**Colour by** (the time it gains or loses against the reference lap, its
speed, the pedals, the state of the tyres) and the other selected laps are
thin neutral lines under it. With a single lap and nothing chosen, the
laps are drawn in their own colours, as the charts draw them.

Around the laps it draws what belongs to the track, each a layer of the
**Layers** menu: the aerial picture of the environment, the two edges of
the road (from the track table or a local PTH), the numbers of the corners
(:mod:`lfs_telemetry.telemetry.corners`), the finish line and the sector
lines and the theoretical line derived from the track geometry. A layer that cannot be drawn is greyed in
the menu and its tooltip says why. A scale bar gives the size of what is
on screen; there are no axes.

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

What is redrawn when
--------------------
Every item of the plot is created once and then updated:

* moving the cursor moves one dot (``setPos``): nothing is rebuilt;
* a lap added to or dropped from the selection changes its own polyline;
* the painted line is cut in stretches of two metres and quantised to a
  few dozen colours, one path per colour: it is rebuilt when the painted
  lap, the reference lap or the datum changes, and at no other time;
* the layers of the track are touched only when the track, the car or
  one of their files changes, the picture only when the
  environment or its calibration does; the marks (corner numbers, finish
  line, sectors) when the track or the laps do;
* the view is fitted when the track changes, not at every lap, so a zoom
  survives selecting another lap. A double click fits it again.

The picture of an environment (26 MB once decoded) is decoded on a worker
thread and kept for the last :attr:`TrackMapDock.PICTURE_CACHE_SIZE`
environments. :attr:`TrackMapDock.stats` counts every rebuild, for the
tests and the benchmark.

The wheel and buttons share the same zoom range. Pyqtgraph handles panning.
"""

from __future__ import annotations

import logging
import re
import time
from collections import Counter, OrderedDict
from collections.abc import Callable
from dataclasses import replace
from itertools import pairwise
from pathlib import Path

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import QLineF, QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (
    QAction,
    QColor,
    QIcon,
    QImage,
    QImageReader,
    QPainterPath,
    QPen,
    QPixmap,
    QResizeEvent,
    QStandardItemModel,
    QWheelEvent,
)
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QGraphicsLineItem,
    QGraphicsPathItem,
    QGraphicsRectItem,
    QHBoxLayout,
    QLabel,
    QMenu,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QSlider,
    QStyle,
    QToolButton,
    QVBoxLayout,
    QWidget,
    QWidgetAction,
)

from ...lfs_paths import settings, settings_bool, settings_float, smx_dir
from ...telemetry import LapTelemetry
from ...telemetry.corners import Corner, corners_of
from ...telemetry.map_markers import map_finish_index, map_split_indices
from ...telemetry.map_pits import map_pit_paths
from ...telemetry.map_style import MAP_SECTOR_COLORS, MAP_STYLE
from ...telemetry.sectors import insim_split_distances_m, shared_split_distances_m
from ...telemetry.track.loader import cached_track_geometry, find_racing_line_csv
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
from ...telemetry.track_map import (
    NEEDS_TWO_LAPS,
    NO_POSITION,
    PAINT_DELTA,
    PAINT_KINDS,
    PAINT_LAP,
    PAINT_PEDALS,
    PAINT_SPEED,
    PAINT_TYRES,
    AxisPoint,
    LapTrace,
    LinePaint,
    TrackAxis,
    lap_trace,
    line_paint,
    paint_problem,
)
from .. import theme
from ..charts._cursor import CursorLayer
from ..i18n import tr
from ..models import LapLoader
from ..signals import SignalBus
from ..theme import (
    CURSOR_COLOR,
    MAP_BACKGROUND_COLOR,
    MAP_CASING_COLOR,
    MAP_FINISH_COLOR,
    MAP_GAIN_COLOR,
    MAP_LEVEL_COLOR,
    MAP_LOSS_COLOR,
    MAP_NEUTRAL_LAP_COLOR,
    MAP_PICTURE_OPACITY,
    MAP_REFERENCE_LINE_COLOR,
    MAP_SPEED_COLORS,
    TEXT_COLOR,
    TYRE_BAND_COLORS,
    colour_ramp,
)
from ..theme import map_trace_color as trace_color
from ._background import BackgroundJobs
from ._format import format_lap_time_s
from ._info_button import InfoButton
from ._map_direction import direction_arrow
from ._map_road import with_pit_bounds
from ._plot_items import (
    CursorDot,
    MapLabel,
    MapLegend,
    MapScaleBar,
    TrackOutlineItem,
    TrackPictureItem,
)
from .racing_line_loader import RacingLine, load_theoretical_line

_LOG = logging.getLogger(__name__)

#: Longest step of lap time one tick of the replay may take, in seconds of
#: wall clock. A tick that comes later than this (the window was busy, the
#: laptop slept) does not make the replay jump.
_MAX_TICK_S = 0.25

#: Points of a lap's polyline. A lap has some 10 000 samples; this many
#: draw the same line on any screen and repaint several times faster.
_OUTLINE_POINTS = 1500

#: The layers of the map, in the order of the menu, and whether each is
#: shown until the user says otherwise. The two lines that are not the
#: laps start hidden: at the scale of a circuit they lie on the laps.
LAYER_PICTURE = "picture"
LAYER_EDGES = "edges"
LAYER_CORNERS = "corners"
LAYER_SECTORS = "sectors"
LAYER_REFERENCE = "reference"
_LAYER_DEFAULTS: dict[str, bool] = {
    LAYER_PICTURE: True,
    LAYER_EDGES: True,
    LAYER_CORNERS: True,
    LAYER_SECTORS: True,
    LAYER_REFERENCE: False,
}

_KEY_COLOUR_BY = "track_map/colour_by"
_KEY_OPACITY = "track_map/picture_opacity"
_KEY_LAYER = "track_map/layer_"

#: Colours of the painted line: how many steps a scale is cut in. Odd for
#: the two scales with a middle, so that "neither" has a colour of its own.
_SPEED_LEVELS = 24
_DIVERGING_LEVELS = 21

#: Width on screen of the painted line and of the dark rim under it.
_PAINT_WIDTH = 4.0
_CASING_WIDTH = 6.5

#: Minimum margin as a share of the longer side, before accounting for labels.
_FIT_MARGIN = 0.065
#: One wheel notch or button press. At full zoom even a large track
#: shows a stretch of road rather than a single telemetry sample.
_ZOOM_STEP = 1.25
_MAX_ZOOM = 64.0
#: Half the length of the finish and sector lines where the edges of the
#: road are not known, and how far they reach beyond the edges where they are.
_BAR_HALF_M = 9.0
_BAR_BEYOND_M = 4.0
#: Keep both ends visible around the lap's casing even on long circuits.
_BAR_MIN_PX = 20.0
#: Distance from the corners of the view to what is put in them.
_CORNER_MARGIN_PX = 8.0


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


def _line_pen(
    colour: QColor | str, width: float, style: Qt.PenStyle = Qt.PenStyle.SolidLine
) -> QPen:
    """A pen whose width is in pixels of the screen, whatever the zoom."""
    pen = QPen(pg.mkColor(colour))
    pen.setWidthF(width)
    pen.setStyle(style)
    pen.setCosmetic(True)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    return pen


def _same(a: tuple | None, b: tuple) -> bool:
    """Do two tuples hold the very same objects (the same text, for a name)?

    Laps and traces are compared by identity: comparing two laps by value
    would compare their tables.
    """
    if a is None or len(a) != len(b):
        return False
    return all(x is y or (isinstance(x, str) and x == y) for x, y in zip(a, b, strict=True))


def _number(value: float, *, signed: bool = False) -> str:
    """A number of a legend: ``120``, ``0.25``; with ``signed``, ``+0.25`` and ``−0.25``."""
    if value == 0.0:
        return "0"
    text = f"{value:+g}" if signed else f"{value:g}"
    return text.replace("-", "−")


def _swatch(colour: str) -> QIcon:
    """A small square of ``colour``, to tell a lap by the colour it has on the charts."""
    pixmap = QPixmap(12, 12)
    pixmap.fill(QColor(colour))
    return QIcon(pixmap)


class _MapPlot(pg.PlotWidget):
    """Keep the point under the pointer fixed, including on a touchpad."""

    zoom_requested = Signal(float, QPointF)

    def wheelEvent(self, event: QWheelEvent) -> None:
        delta = event.angleDelta().y() or event.pixelDelta().y()
        if delta:
            scene = self.mapToScene(event.position().toPoint())
            self.zoom_requested.emit(delta / 120.0, self.getViewBox().mapSceneToView(scene))
        event.accept()


class TrackMapDock(QWidget):
    """The track from above: the laps, one of them painted by a datum, and a cursor dot."""

    study_changed = Signal(object)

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

        self._plot = _MapPlot(self)
        self._plot.zoom_requested.connect(self._zoom_map)
        self._plot.setBackground(MAP_BACKGROUND_COLOR)
        self._plot.setMenuEnabled(False)
        self._plot.hideButtons()
        self._plot.setAspectLocked(True)
        # A map has no axes and no grid: the bar in its corner gives the scale.
        for side in ("left", "bottom"):
            self._plot.hideAxis(side)
        self._plot.plotItem.setContentsMargins(0, 0, 0, 0)

        # How often each part of the map was rebuilt (see the module docstring).
        self.stats: Counter[str] = Counter()
        self._jobs = BackgroundJobs(self)
        view_box = self._plot.getViewBox()
        view_box.setMouseMode(pg.ViewBox.PanMode)
        # The view fits one thing, the frame around the track, which has
        # its margin built in; nothing else is part of its range.
        view_box.setDefaultPadding(0.0)
        self._frame = QGraphicsRectItem()
        self._frame.setPen(QPen(Qt.PenStyle.NoPen))
        self._frame.hide()
        view_box.addItem(self._frame)

        # Cursor dot: moved, never rebuilt, and no part of the view's range.
        self._dot = CursorDot(CURSOR_COLOR)
        self._cursor_layer = CursorLayer(self._plot, self._dot)

        # Why each layer cannot be drawn for the laps on the map ("" when
        # it can, or when there is nothing to draw it for): what the menu
        # shows, and where each reason comes from.
        self._layer_problems: dict[str, str] = dict.fromkeys(_LAYER_DEFAULTS, "")
        self._edges_problem: str = ""
        self._corners_problem: str = ""
        self._sectors_problem: str = ""
        self._reference_problem: str = ""
        self._overlay_problem: str = ""
        self._current_track: str | None = None
        store = settings()
        self._layer_on: dict[str, bool] = {
            name: settings_bool(store.value(_KEY_LAYER + name), default)
            for name, default in _LAYER_DEFAULTS.items()
        }

        # Per-lap polylines. The items are kept in a pool and reused;
        # ``_lines`` maps the laps on screen to theirs.
        self._lap_items: list[pg.PlotDataItem] = []
        self._lap_item_content: list[tuple | None] = []
        self._lap_item_style: list[object] = []
        self._lines: dict[Path, pg.PlotDataItem] = {}
        # Laps whose trace could not be built (not retried for the same object).
        self._bad_laps: dict[Path, LapTelemetry] = {}
        # What the view was last fitted to (a track, or a lap without one).
        self._fitted_for: object = None
        # Points of everything drawn as a line, to keep the legend off them.
        self._busy_xy = np.empty((0, 2))

        # The painted lap: a dark rim and one path per colour on top of it.
        saved = store.value(_KEY_COLOUR_BY)
        self._colour_choice: str | None = saved if saved in PAINT_KINDS else None
        self._painted_choice: Path | None = None  # the lap the user picked, if any
        self._mode: str = PAINT_LAP
        self._painted_path: Path | None = None
        self._paint: LinePaint | None = None
        self._paint_key: tuple | None = None
        self._casing = pg.PlotCurveItem(pen=_line_pen(MAP_CASING_COLOR, _CASING_WIDTH))
        self._casing.setZValue(3)
        self._casing.hide()
        self._plot.addItem(self._casing, ignoreBounds=True)
        self._paint_items: list[pg.PlotCurveItem] = []

        # The road itself, from an optional local PTH or the track table.
        self._outline = TrackOutlineItem()
        view_box.addItem(self._outline, ignoreBounds=True)
        self._outline_key: object = None
        self._outline_bounds: QRectF | None = None
        self._outline_xy = np.empty((0, 2))
        self._pit_xy = np.empty((0, 2))
        self._track_axis: TrackAxis | None = None
        self._finish_m: float | None = 0.0
        self._split_marks_m: tuple[float, ...] = ()
        self._lap_axis: tuple[LapTrace, TrackAxis | None] | None = None

        # Corner numbers sit outside the road. Timing lines cross it without labels.
        self._corner_labels: list[MapLabel] = []
        self._mark_bars: list[QGraphicsLineItem] = []
        self._finish_bar: QGraphicsLineItem | None = None
        self._marks_key: tuple | None = None

        # Reference racing line (ideal line from racing_lines/<TRACK>).
        self._rline_curve = pg.PlotDataItem(
            pen=_line_pen(
                MAP_REFERENCE_LINE_COLOR, float(MAP_STYLE["lineWidth"]), Qt.PenStyle.DashLine
            ),
            antialias=True,
            skipFiniteCheck=True,
            name="racing_line",
        )
        self._rline_curve.setOpacity(0.95)
        self._rline_curve.setZValue(5)  # white dashes above any lap colour
        # Parsed tables, by file and date.
        self._rline_cache: dict[tuple, RacingLine | None] = {}
        self._rline_paths: dict[str, Path] = {}
        self._reference_key: object = None
        self._has_reference = False

        self._rline_curve.hide()
        self._plot.addItem(self._rline_curve, ignoreBounds=True)

        # Picture of the environment. It stays out of the view's range: the
        # view fits the track, not the 2.5 km of scenery around it.
        self._picture_item = TrackPictureItem()
        view_box.addItem(self._picture_item, ignoreBounds=True)
        self._overlay_calibrations: dict[str, OverlayCalibration] = load_overlay_calibrations()
        self._pixmaps: OrderedDict[Path, QPixmap] = OrderedDict()
        self._picture_paths: dict[str, Path] = {}
        # Files that could not be decoded, with their stamp: not tried again.
        self._picture_failures: dict[Path, tuple[tuple[int, int], str]] = {}
        self._overlay_opacity: float = max(
            0.0, min(1.0, settings_float(store.value(_KEY_OPACITY), MAP_PICTURE_OPACITY))
        )
        self._current_env: str | None = None

        # The arrow and scale use pixels of the view, independent of the zoom.
        self._direction_outline = QGraphicsPathItem(view_box)
        self._direction_arrow = QGraphicsPathItem(view_box)
        self._direction_outline.setPen(_line_pen(MAP_CASING_COLOR, 4.0))
        self._direction_arrow.setPen(_line_pen(MAP_FINISH_COLOR, 2.0))
        for item in (self._direction_outline, self._direction_arrow):
            item.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
            item.setZValue(90.0)
            item.hide()
        self._scale_bar = MapScaleBar()
        self._scale_bar.setParentItem(view_box)
        self._legend = MapLegend(self)
        view_box.sigRangeChanged.connect(self._place_corner_panels)
        view_box.sigResized.connect(self._on_map_resized)
        self._plot.scene().sigMouseClicked.connect(self._on_map_clicked)

        # ----- Tool row: what paints the line, which lap, which layers -----
        self._colour_combo = QComboBox(self)
        self._colour_combo.setAccessibleName(tr("Colour by"))
        for kind, text in self._paint_names().items():
            self._colour_combo.addItem(text, kind)
        self._colour_combo.setToolTip(
            tr(
                "What the line of the map is painted by. One lap is painted; the other "
                "selected laps are the thin lines under it."
            )
        )
        self._colour_combo.activated.connect(self._on_colour_chosen)
        self._lap_label = QLabel(tr("Recorded lap"), self)
        theme.set_style(self._lap_label, "color: @soft;")
        self._lap_combo = QComboBox(self)
        self._lap_combo.setAccessibleName(self._lap_label.text())
        self._lap_combo.setToolTip(
            tr("The lap that is painted. The other selected laps are the thin lines under it.")
        )
        self._lap_combo.activated.connect(self._on_painted_lap_chosen)
        for combo in (self._colour_combo, self._lap_combo):
            combo.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
            combo.setMinimumWidth(84)
        self._lap_label.hide()
        self._lap_combo.hide()
        self._lap_entries: list[tuple[Path, str, bool]] = []

        # A push button, not a tool button: the window has one named tool
        # button with a menu, the templates of the workbook.
        self._layers_button = QPushButton(tr("Layers"), self)
        self._layers_button.setToolTip(tr("What is drawn on the map besides the laps."))
        layers_menu = QMenu(self._layers_button)
        layers_menu.setToolTipsVisible(True)
        self._layer_actions: dict[str, QAction] = {}
        for name, text in self._layer_names().items():
            action = QAction(text, layers_menu)
            action.setCheckable(True)
            action.setChecked(self._layer_on[name])
            action.toggled.connect(
                lambda checked, layer=name: self._on_layer_toggled(layer, checked)
            )
            layers_menu.addAction(action)
            self._layer_actions[name] = action
        layers_menu.addSeparator()
        self._overlay_slider = QSlider(Qt.Orientation.Horizontal, self)
        self._overlay_slider.setRange(0, 100)
        self._overlay_slider.setValue(round(self._overlay_opacity * 100))
        self._overlay_slider.setFixedWidth(140)
        self._overlay_slider.setToolTip(tr("Opacity of the aerial picture"))
        self._overlay_slider.valueChanged.connect(self._on_overlay_opacity)
        opacity_row = QWidget(layers_menu)
        opacity_layout = QHBoxLayout(opacity_row)
        opacity_layout.setContentsMargins(12, 4, 12, 4)
        opacity_layout.addWidget(QLabel(tr("Opacity"), opacity_row))
        opacity_layout.addWidget(self._overlay_slider)
        opacity_action = QWidgetAction(layers_menu)
        opacity_action.setDefaultWidget(opacity_row)
        layers_menu.addAction(opacity_action)
        self._calibrate_action = QAction(tr("Calibrate map…"), layers_menu)
        self._calibrate_action.setToolTip(
            tr(
                "Nudge / scale the track image so it lines up with the racing"
                " line. Saved per environment under your user profile."
            )
        )
        self._calibrate_action.triggered.connect(self._on_calibrate_overlay)
        layers_menu.addAction(self._calibrate_action)
        self._layers_button.setMenu(layers_menu)

        from ._type import FONT_FAMILY

        def _tb(symbol: QIcon | str, tip: str) -> QToolButton:
            btn = QToolButton(self)
            if isinstance(symbol, QIcon):
                btn.setIcon(symbol)
            else:
                btn.setText(symbol)
            btn.setFixedSize(26, 26)
            theme.set_style(
                btn,
                f"QToolButton {{ padding:0; font:600 11pt '{FONT_FAMILY}'; }}"
                f"QToolButton:disabled {{ color:@soft; }}",
            )
            btn.setToolTip(tip)
            btn.setAccessibleName(tip)
            return btn

        tool_row = self._tool_row = QHBoxLayout()
        tool_row.setContentsMargins(2, 0, 2, 0)
        tool_row.setSpacing(3)
        tool_row.addWidget(self._colour_combo, 1)
        tool_row.addWidget(self._layers_button)
        self._zoom_out_button = _tb("−", tr("Zoom out"))
        self._zoom_in_button = _tb("+", tr("Zoom in"))
        self._zoom_out_button.clicked.connect(lambda: self._zoom_map(-1))
        self._zoom_in_button.clicked.connect(lambda: self._zoom_map(1))
        self._fit_button = QPushButton(tr("Fit"), self)
        self._fit_button.setAccessibleName(tr("Show the entire track"))
        self._fit_button.setToolTip(self._fit_button.accessibleName())
        self._fit_button.clicked.connect(self.fit_track)
        view_box.sigRangeChanged.connect(self._sync_zoom_controls)
        self._zoom_tools = QWidget(self)
        zoom_row = QHBoxLayout(self._zoom_tools)
        zoom_row.setContentsMargins(0, 0, 0, 0)
        zoom_row.setSpacing(3)
        zoom_row.addWidget(self._zoom_out_button)
        zoom_row.addWidget(self._zoom_in_button)
        zoom_row.addWidget(self._fit_button)
        tool_row.addWidget(self._zoom_tools)
        tool_row.addWidget(
            InfoButton(
                tr("Track map"),
                tr(
                    "Solid lines are the selected laps. In lap colours, the highlighted lap sits on top. "
                    "The white dashed line is a geometric estimate for the circuit. It does not account "
                    "for the car or the driver. Time colours show the local change per 100 m. "
                    "Zoom with the wheel or the + and − buttons. Drag to pan. Double-click to fit the track."
                ),
            )
        )
        lap_row = self._lap_row = QHBoxLayout()
        lap_row.setContentsMargins(2, 0, 2, 0)
        lap_row.addWidget(self._lap_label)
        lap_row.addWidget(self._lap_combo, 1)
        self._line_key = QLabel(self)
        self._line_key.setTextFormat(Qt.TextFormat.RichText)
        self._line_key.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._line_key.setStyleSheet(
            f"color: {TEXT_COLOR}; background: {MAP_BACKGROUND_COLOR}; font-weight: 600;"
        )
        self._line_key.setMinimumWidth(1)
        self._line_key.hide()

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

        self._btn_skip_back = _tb(
            QIcon(),
            tr("Back to start (keep paused)"),
        )
        self._btn_slow = _tb(
            "−",
            tr("Slow motion (decrease playback speed)"),
        )
        self._btn_play = _tb(
            QIcon(),
            tr("Play / Pause animation along the lap"),
        )
        self._btn_play.setFixedWidth(34)
        theme.set_style(
            self._btn_play,
            "QToolButton {padding:0;}"
            "QToolButton:enabled {background:@active; border-color:@active;}"
            "QToolButton:enabled:hover {border-color:@ink;}"
            "QToolButton:enabled:pressed {border-color:@accent;}",
        )
        self._btn_stop = _tb(
            QIcon(),
            tr("Stop and hide cursor"),
        )
        self._btn_fast = _tb(
            "+",
            tr("Speed up playback"),
        )
        self._btn_skip_fwd = _tb(
            QIcon(),
            tr("Jump to end of lap"),
        )

        self._apply_transport_skin()
        theme.on_skin_change(self._apply_transport_skin)

        self._speed_label = QLabel("1×", self)
        self._speed_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        theme.set_style(self._speed_label, f"color:@ink; font:600 10pt '{FONT_FAMILY}';")
        self._speed_label.ensurePolished()
        self._speed_label.setMinimumWidth(
            self._speed_label.fontMetrics().horizontalAdvance("0.25×")
        )

        self._loop_check = QCheckBox(tr("Loop"), self)
        self._loop_check.setToolTip(
            tr("Restart from t=0 when the end of the lap is reached."),
        )

        self._scrub_slider = QSlider(Qt.Orientation.Horizontal, self)
        self._scrub_slider.setRange(0, 1000)
        self._scrub_slider.setValue(0)
        theme.set_style(
            self._scrub_slider,
            "QSlider::groove:horizontal { height:4px; background:@line; border-radius:2px; }"
            "QSlider::sub-page:horizontal { background:@accent; border-radius:2px; }"
            "QSlider::handle:horizontal { width:12px; margin:-4px 0; border-radius:6px;"
            " background:@ink; }"
            "QSlider::handle:horizontal:disabled { background:@soft; }",
        )
        self._scrub_slider.setToolTip(
            tr("Scrub through the lap. Drag to seek; the cursor and chart crosshairs follow."),
        )
        self._scrub_slider.setAccessibleName(self._scrub_slider.toolTip())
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

        self._time_label = QLabel("00:00.000", self)
        theme.set_style(self._time_label, "color:@ink; font:600 11pt '@clock';")
        self._duration_label = QLabel("00:00.000", self)
        theme.set_style(self._duration_label, f"color:@soft; font:600 9pt '{FONT_FAMILY}';")
        self._fit_times()
        theme.on_skin_change(self._fit_times)

        self._btn_skip_back.clicked.connect(self._on_skip_back)
        self._btn_slow.clicked.connect(self._on_slower)
        self._btn_play.clicked.connect(self._on_play_pause)
        self._btn_stop.clicked.connect(self._on_stop)
        self._btn_fast.clicked.connect(self._on_faster)
        self._btn_skip_fwd.clicked.connect(self._on_skip_forward)
        self._loop_check.toggled.connect(self._on_loop_toggled)

        replay_row = QHBoxLayout()
        replay_row.setContentsMargins(2, 0, 2, 0)
        replay_row.setSpacing(3)
        for w in (
            self._btn_skip_back,
            self._btn_play,
            self._btn_stop,
            self._btn_skip_fwd,
        ):
            replay_row.addWidget(w)
        replay_row.addStretch(1)
        replay_row.addWidget(self._btn_slow)
        replay_row.addWidget(self._speed_label)
        replay_row.addWidget(self._btn_fast)
        replay_row.addStretch(1)
        replay_row.addWidget(self._loop_check)
        # Give the scrubber room to travel without forcing the Captures
        # dock above the map to occupy half of a laptop screen.
        timeline = QHBoxLayout()
        timeline.setContentsMargins(2, 0, 2, 0)
        timeline.setSpacing(6)
        timeline.addWidget(self._time_label)
        timeline.addWidget(self._scrub_slider, 1)
        timeline.addWidget(self._duration_label)
        # Disabled until at least one lap with a usable time-axis lands.
        self._set_replay_enabled(False)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(3)
        layout.addLayout(tool_row)
        layout.addLayout(lap_row)
        layout.addWidget(self._plot, 1)
        layout.addWidget(self._line_key)
        layout.addWidget(self._legend)
        layout.addLayout(replay_row)
        layout.addLayout(timeline)

        self._sync_colour_controls()
        self._sync_layers()

        # The selection with the reference lap in front (see the bus).
        signals.laps_compared.connect(self._on_laps_selected)
        signals.cursor_moved.connect(self._on_cursor_moved)
        signals.cursor_left.connect(self._on_cursor_left)
        signals.x_axis_changed.connect(self._on_axis_changed)
        loader.lap_loaded.connect(self._on_lap_loaded)
        loader.lap_failed.connect(self._on_lap_failed)

    # ------------------------------------------------------------------
    # Public hooks
    # ------------------------------------------------------------------

    def _fit_times(self) -> None:
        """The thumb must stay under the pointer while the clock changes."""
        for label in (self._time_label, self._duration_label):
            label.ensurePolished()
            metrics = label.fontMetrics()
            widest = max("0123456789", key=lambda digit: metrics.horizontalAdvance(digit))
            label.setMinimumWidth(metrics.horizontalAdvance("00:00.000".replace("0", widest)))

    def _apply_transport_skin(self) -> None:
        """Refresh only the controls. Track graphics keep the original map palette."""
        from PySide6.QtGui import QPainter

        skin = theme.current_skin()

        def replay_icon(symbol: QStyle.StandardPixmap, colour: str = skin.ink) -> QIcon:
            """Keep the native media shapes but give them contrast on the active panel."""
            native = self.style().standardIcon(symbol)
            icon = QIcon()
            for mode, tint in ((QIcon.Mode.Normal, colour), (QIcon.Mode.Disabled, skin.soft)):
                for size in (16, 32):
                    image = native.pixmap(size, size)
                    with QPainter(image) as painter:
                        painter.setCompositionMode(
                            QPainter.CompositionMode.CompositionMode_SourceIn
                        )
                        painter.fillRect(image.rect(), QColor(tint))
                    icon.addPixmap(image, mode)
            return icon

        self._play_icon = replay_icon(QStyle.StandardPixmap.SP_MediaPlay, skin.hit)
        self._pause_icon = replay_icon(QStyle.StandardPixmap.SP_MediaPause, skin.hit)
        self._btn_play.setIcon(
            self._pause_icon if self._playback_timer.isActive() else self._play_icon
        )
        self._btn_skip_back.setIcon(replay_icon(QStyle.StandardPixmap.SP_MediaSkipBackward))
        self._btn_skip_fwd.setIcon(replay_icon(QStyle.StandardPixmap.SP_MediaSkipForward))
        self._btn_stop.setIcon(replay_icon(QStyle.StandardPixmap.SP_MediaStop))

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

    def _on_lap_failed(self, path: Path, _message: str) -> None:
        if path not in self._selection_order:
            return
        self._loaded_laps.pop(path, None)
        self._traces.pop(path, None)
        self._bad_laps.pop(path, None)
        self._stop_playback()
        self._refresh()
        self._refresh_replay_ui()

    def _on_laps_selected(self, paths: list[Path]) -> None:
        # Track lap order so the first selected becomes the anchor.
        self._selection_order = [Path(p) for p in paths]
        wanted = set(self._selection_order)
        # Drop everything kept for laps no longer selected.
        for store in (self._traces, self._loaded_laps, self._bad_laps):
            for p in [p for p in store if p not in wanted]:
                store.pop(p, None)
        if self._painted_choice not in wanted:
            self._painted_choice = None
        # Selection changed → reset playback so the slider/label reflect
        # the new anchor lap and ghosts vanish until the user replays.
        self._stop_playback()
        self._refresh(loading=True)
        self._refresh_replay_ui()

    @property
    def _axis_kind(self) -> str:
        """The x-axis kind in force: the signal bus holds it, not this dock."""
        return self._signals.x_axis_kind()

    def _on_cursor_moved(self, x: float) -> None:
        trace = self._anchor_trace
        if trace is None:
            self._on_cursor_left()
            return
        # ``x`` is a lap position or a time: the bus says which.
        self._place_dot(trace, trace.time_at(self._axis_kind, float(x)))

    def _place_dot(self, trace: LapTrace, time_s: float) -> None:
        """Put the cursor dot where the car was ``time_s`` into the lap."""
        xm, ym = trace.xy_at_time(time_s) if np.isfinite(time_s) else (np.nan, np.nan)
        if not (np.isfinite(xm) and np.isfinite(ym)):
            self._on_cursor_left()
            return
        self._cursor_layer.activate()
        self._dot.move_to(xm, ym)

    def _on_cursor_left(self) -> None:
        self._dot.hide()
        self._cursor_layer.deactivate()

    def _on_axis_changed(self, _kind: str) -> None:
        # The last cursor value was in the other unit. During a replay the
        # dock knows where it is and says it again in the new one.
        self._on_cursor_left()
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

    def _refresh(self, *, loading: bool = False) -> None:
        """Bring the map in line with the selection, changing only what differs."""
        self._sync_lap_lines()
        self._sync_colour_controls()
        self._style_lap_lines()
        self._sync_paint()
        if loading and self._selection_order and not self._loaded_laps:
            # A new selection whose laps are still being loaded: what the
            # map shows of the track stays until the first of them arrives
            # (it is most often a lap of the same track).
            return
        track = self._anchor_track()
        self._current_track = track
        self._sync_outline(track)
        self._sync_reference_line(track)
        self._sync_picture(track)
        self._sync_marks()
        self._sync_layers()
        self._sync_frame()
        self._fit_view_to(track or self._anchor_path)
        # Showing or hiding an item does not tell the view its content
        # changed; this does, and only acts while the user has not zoomed.
        self._plot.getViewBox().updateAutoRange()
        self._place_corner_panels()

    def _lap_item(self, slot: int) -> pg.PlotDataItem:
        """The polyline item number ``slot``, created the first time it is needed."""
        while len(self._lap_items) <= slot:
            item = pg.PlotDataItem(antialias=True, skipFiniteCheck=True)
            item.hide()
            self._plot.addItem(item, ignoreBounds=True)
            self._lap_items.append(item)
            self._lap_item_content.append(None)
            self._lap_item_style.append(None)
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
            self._on_cursor_left()

    def _style_lap_lines(self) -> None:
        """Each lap in its colour, or all of them neutral under the painted one."""
        for slot, content in enumerate(self._lap_item_content):
            if content is None:
                continue
            index = content[1]
            active = self._selection_order[index] == self._painted_path
            contrast = index == 0 or (index == 1 and self._painted_path == self._anchor_path)
            style: object = (index, active, contrast) if self._mode == PAINT_LAP else "neutral"
            if style == self._lap_item_style[slot]:
                continue
            self._lap_item_style[slot] = style
            if self._mode == PAINT_LAP:
                # Even at an overview scale a wider reference leaves an
                # outline when the two laps follow the same path.
                width = 2.4 if active else 4.6 if contrast else 1.7
                pen = _line_pen(trace_color(index), width)
                self._lap_items[slot].setZValue(2 if active else 1 if contrast else 0)
            else:
                pen = _line_pen(MAP_NEUTRAL_LAP_COLOR, 1.0)
                self._lap_items[slot].setZValue(0)
            self._lap_items[slot].setPen(pen)

    def _anchor_track(self) -> str | None:
        if self._anchor_path is None:
            return None
        summary = getattr(self._loaded_laps.get(self._anchor_path), "summary", None) or {}
        return str(summary.get("track") or "").strip().upper() or None

    # ------------------------------------------------------------------
    # The view: fitted to the track, with a scale bar and a legend
    # ------------------------------------------------------------------

    def _sync_frame(self) -> None:
        """Lay the frame the view fits around the road, or around the laps without one."""
        laps = [
            np.column_stack(item.getData())
            for item in self._lines.values()
            if item.getData()[0] is not None
        ]
        drawn = [self._outline_xy, self._pit_xy, *laps] if self._outline.isVisible() else laps
        self._busy_xy = np.vstack(drawn) if drawn else np.empty((0, 2))
        bounds = self._outline_bounds
        if bounds is None and laps:
            points = np.vstack(laps)
            low, high = np.nanmin(points, axis=0), np.nanmax(points, axis=0)
            bounds = QRectF(low[0], low[1], high[0] - low[0], high[1] - low[1])
        if bounds is None:
            self._frame.hide()
            return
        self._road_bounds = bounds
        self._fit_frame()
        self._frame.show()

    def _fit_frame(self) -> None:
        """Leave space in pixels for the labels, which do not shrink with the road."""
        bounds = self._road_bounds
        box = self._plot.getViewBox()
        extent = max(bounds.width(), bounds.height(), 1.0)
        margin = _FIT_MARGIN * extent
        # Convert the desired gutter on each side to metres at the fitted scale.
        # In a very short dock, let labels move sideways instead of shrinking
        # the road to almost nothing.
        if any(label.isVisible() for label in self._corner_labels):
            gutter = 33.0
            scale = max(
                bounds.width() / max(1.0, box.width() - 2 * gutter),
                bounds.height() / max(1.0, box.height() - 2 * gutter),
            )
            margin = max(margin, min(0.20 * extent, gutter * scale))
        framed = bounds.adjusted(-margin, -margin, margin, margin)
        if framed != self._frame.rect():
            self._frame.setRect(framed)
            # Invalidate the cached bounds and respect manual zoom on both
            # pyqtgraph 0.13 and 0.14.
            box.itemBoundsChanged(self._frame)

    def _fit_view_to(self, subject: object) -> None:
        """Fit the view when the map shows another track; leave a zoom alone otherwise.

        An empty map changes nothing: replacing the selection empties it
        for a moment, and the zoom must survive that.
        """
        if not self._lines or subject == self._fitted_for:
            return
        self._fitted_for = subject
        self.fit_track()

    def fit_track(self) -> None:
        # The view then follows the frame until the user zooms or pans.
        self._plot.getViewBox().enableAutoRange()
        self._plot.getViewBox().updateAutoRange()
        self.stats["view_fits"] += 1

    def _zoom_level(self) -> float:
        """Measure against the fitted frame, allowing for the dock's aspect ratio."""
        view = self._plot.getViewBox().viewRect()
        frame = self._frame.rect()
        if view.isEmpty() or frame.isEmpty():
            return 1.0
        return max(frame.width() / view.width(), frame.height() / view.height())

    def _zoom_map(self, steps: float, anchor: QPointF | None = None) -> None:
        """Zoom around the mouse or, for the buttons, the middle of the visible map."""
        if not self._lines:
            return
        box = self._plot.getViewBox()
        level = self._zoom_level()
        target = level * _ZOOM_STEP ** max(-20.0, min(20.0, steps))
        if target <= 1.0 + 1e-6:
            self.fit_track()
            return
        if steps > 0 and level >= _MAX_ZOOM:
            return
        factor = level / min(_MAX_ZOOM, target)
        view = box.viewRect()
        if anchor is None:
            anchor = view.center()
        box.setRange(
            rect=QRectF(
                anchor + (view.topLeft() - anchor) * factor,
                anchor + (view.bottomRight() - anchor) * factor,
            ),
            padding=0,
        )

    def _sync_zoom_controls(self) -> None:
        box = self._plot.getViewBox()
        loaded = bool(self._lines)
        zoomed = loaded and not any(box.autoRangeEnabled())
        self._fit_button.setEnabled(loaded)
        self._zoom_in_button.setEnabled(loaded and self._zoom_level() < _MAX_ZOOM - 1e-6)
        self._zoom_out_button.setEnabled(zoomed)
        if box.mouseEnabled()[0] != zoomed:
            box.setMouseEnabled(x=zoomed, y=zoomed)
            box.setCursor(Qt.CursorShape.OpenHandCursor if zoomed else Qt.CursorShape.ArrowCursor)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._arrange_map_tools()

    def _arrange_map_tools(self) -> None:
        """In a narrow dock share the lap row instead of clipping the colour choice."""
        combo = self._colour_combo
        # The top row's minimum width includes the combo at its minimum, plus
        # the zoom controls only when they are currently on that row.
        tools = self._zoom_tools
        below = self._lap_row.indexOf(tools) >= 0
        row_width = self._tool_row.minimumSize().width() - combo.minimumWidth()
        if below:
            row_width += tools.sizeHint().width() + self._tool_row.spacing()
        required = row_width + combo.fontMetrics().horizontalAdvance(combo.currentText()) + 36
        compact = self.width() - 8 < required
        if compact != below:
            if compact:
                self._lap_row.addWidget(tools, 0, Qt.AlignmentFlag.AlignRight)
            else:
                self._tool_row.insertWidget(2, tools)
        self._lap_label.setVisible(not compact and not self._lap_combo.isHidden())

    def _on_map_clicked(self, event) -> None:
        """A double click fits the track again."""
        if event.double() and self._lines:
            event.accept()
            self.fit_track()

    @staticmethod
    def _map_crossings(area: QRectF, px: np.ndarray, py: np.ndarray) -> int:
        inside = (
            (px >= area.left()) & (px <= area.right()) & (py >= area.top()) & (py <= area.bottom())
        )
        return int(np.count_nonzero(inside))

    def _on_map_resized(self) -> None:
        # Pyqtgraph 0.13 can discard bounds changes during sigRangeChanged.
        # Recompute the pixel gutter after the resize finishes. An explicit
        # zoom or pan must keep its own range.
        if self._frame.isVisible():
            self._fit_frame()
            box = self._plot.getViewBox()
            if any(box.autoRangeEnabled()):
                box.updateAutoRange()
        self._place_corner_panels()

    def _place_corner_panels(self, *_args) -> None:
        """Place track labels and the scale bar clear of one another and of the lines."""
        view_box = self._plot.getViewBox()
        width, height = float(view_box.width()), float(view_box.height())
        (x0, x1), (y0, y1) = view_box.viewRange()
        if width <= 0.0 or height <= 0.0 or not (x1 > x0 and y1 > y0):
            return
        if self._lines:
            self._scale_bar.set_scale((x1 - x0) / width)
        else:
            self._scale_bar.hide()
        # Where the lines are, in pixels of the view (its y axis runs down).
        px = (self._busy_xy[:, 0] - x0) / (x1 - x0) * width
        py = (y1 - self._busy_xy[:, 1]) / (y1 - y0) * height
        timing = self._fit_timing_lines()
        chips = self._place_map_labels(px, py, timing)
        if not self._scale_bar.isVisible():
            return
        size = self._scale_bar.panel_size()
        left = top = _CORNER_MARGIN_PX
        right = width - size.width() - left
        bottom = height - size.height() - top
        if right < left or bottom < top:
            self._scale_bar.hide()
            return
        # Try the corners first, then slide along the edges. On a tight zoom
        # there may be no clear corner, even though a side is free.
        best = None
        cost = len(px) + 1
        for fraction in (0.0, 1.0, 0.5, 0.25, 0.75):
            x = left + fraction * (right - left)
            y = bottom + fraction * (top - bottom)
            candidates = [(x, bottom), (x, top)]
            if 0 < fraction < 1:
                candidates.extend(((left, y), (right, y)))
            for sx, sy in candidates:
                spot = QRectF(sx, sy, size.width(), size.height())
                area = spot.adjusted(-5.0, -5.0, 5.0, 5.0)
                if timing.intersects(area) or any(area.intersects(chip) for chip in chips):
                    continue
                hits = self._map_crossings(area, px, py)
                if hits < cost:
                    best, cost = spot, hits
                if not hits:
                    self._scale_bar.setPos(spot.topLeft())
                    return
        if best is not None:
            self._scale_bar.setPos(best.topLeft())
        else:
            self._scale_bar.hide()

    def _fit_timing_lines(self) -> QPainterPath:
        """Extend short marks on screen only. Keep labels clear of the visible strokes."""
        box = self._plot.getViewBox()
        timing = QPainterPath()
        arrow = QPainterPath()
        for bar in self._mark_bars:
            if not bar.isVisible():
                continue
            line = bar.line()
            pixels = QLineF(box.mapFromView(line.p1()), box.mapFromView(line.p2()))
            if not pixels.length():
                continue
            scale = max(1.0, _BAR_MIN_PX / pixels.length())
            bar.setScale(scale)
            center = pixels.center()
            reach = (pixels.p2() - center) * scale
            timing.moveTo(center - reach)
            timing.lineTo(center + reach)
            if bar is self._finish_bar:
                arrow = direction_arrow(QLineF(center - reach, center + reach), box.rect())
        for item in (self._direction_outline, self._direction_arrow):
            item.setPath(arrow)
            item.setVisible(not arrow.isEmpty())
        timing.addPath(arrow)
        return timing

    def _place_map_labels(
        self, px: np.ndarray, py: np.ndarray, timing: QPainterPath
    ) -> list[QRectF]:
        """Keep chips close to their map anchors and clear of nearby track segments."""
        box = self._plot.getViewBox()
        inside = box.rect().adjusted(3.0, 3.0, -3.0, -3.0)
        occupied: list[QRectF] = []
        for label in self._corner_labels:
            if not label.isVisible():
                continue
            anchor = box.mapFromView(label.pos())
            chip = label.preferred_rect()
            # A user zoom can deliberately leave a corner outside the plot.
            if not box.rect().contains(anchor):
                label.set_chip_rect(chip)
                continue
            normal = QLineF(0, 0, chip.center().x(), chip.center().y())
            reach = normal.length() + 24.0 + max(chip.width(), chip.height())
            nearby = (np.abs(px - anchor.x()) < reach) & (np.abs(py - anchor.y()) < reach)
            dx, dy = px[nearby], py[nearby]
            # Prefer the outside of the bend. If another stretch runs there,
            # look around the apex, never moving the underlying anchor.
            angles = (0, 30, -30, 60, -60, 90, -90, 120, -120, 150, -150, 180)
            offsets = ((extra, angle) for extra in (0, 10, 20) for angle in angles)
            best = chip.translated(anchor)
            cost = float("inf")
            for extra, angle in offsets:
                delta = QLineF.fromPolar(normal.length() + extra, normal.angle() + angle)
                spot = QRectF(chip)
                spot.moveCenter(anchor + delta.p2())
                if not inside.contains(spot):
                    continue
                area = spot.adjusted(-4, -4, 4, 4)
                if timing.intersects(area):
                    continue
                hits = self._map_crossings(area, dx, dy)
                score = hits + (len(dx) + 1) * sum(area.intersects(r) for r in occupied)
                if score < cost:
                    best, cost = spot, score
                if not score:
                    break
            label.set_chip_rect(best.translated(-anchor))
            occupied.append(best)
        return occupied

    # ------------------------------------------------------------------
    # Colour by: which datum paints the line, and which lap is painted
    # ------------------------------------------------------------------

    @staticmethod
    def _paint_names() -> dict[str, str]:
        """The entries of **Colour by**, in order."""
        return {
            PAINT_LAP: tr("Lap"),
            PAINT_DELTA: tr("Time gained / lost"),
            PAINT_SPEED: tr("Speed"),
            PAINT_PEDALS: tr("Throttle / brake"),
            PAINT_TYRES: tr("Tyre state"),
        }

    def _shown_laps(self) -> list[tuple[int, Path, LapTelemetry]]:
        """``(place in the selection, path, lap)`` of the laps on the map."""
        return [
            (index, path, self._loaded_laps[path])
            for index, path in enumerate(self._selection_order)
            if path in self._lines and path in self._loaded_laps
        ]

    def _painted_candidate(self, kind: str) -> Path | None:
        """The lap that would be painted by ``kind``: the user's pick, else the default.

        Default to the first comparison lap in lap and delta views.
        A delta against the reference requires a different lap.
        """
        paths = [path for _index, path, _lap in self._shown_laps()]
        if not paths:
            return None
        pick = self._painted_choice if self._painted_choice in paths else None
        if pick and (kind != PAINT_DELTA or pick != self._anchor_path):
            return pick
        if kind in (PAINT_LAP, PAINT_DELTA) and len(paths) > 1:
            return paths[1]
        return paths[0]

    def _reference_lap(self) -> LapTelemetry | None:
        """The reference lap: the first selected, as everywhere in Studio."""
        return self._loaded_laps.get(self._anchor_path) if self._anchor_path is not None else None

    def _paint_problem(self, kind: str) -> str:
        """Why the map cannot be painted by ``kind`` now ("" when it can)."""
        candidate = self._painted_candidate(kind)
        lap = self._loaded_laps.get(candidate) if candidate is not None else None
        if lap is None:
            return ""
        try:
            return paint_problem(kind, lap, self._reference_lap())
        except Exception:
            _LOG.exception("track map: %s cannot be asked for %s", candidate, kind)
            return NO_POSITION

    def _sync_colour_controls(self) -> None:
        """Bring **Colour by** and **Lap** in line with the laps on the map."""
        shown = self._shown_laps()
        reasons = {
            NEEDS_TWO_LAPS: (
                tr("select two laps"),
                tr(
                    "Select two laps: the first is the reference, and the map shows where "
                    "the other gains or loses time against it."
                ),
            ),
            NO_POSITION: (
                tr("no lap position"),
                tr(
                    "One of the two laps has no lap position: they cannot be compared along the track."
                ),
            ),
        }
        missing = (tr("not in this capture"), tr("This capture does not hold that data."))
        model = self._colour_combo.model()
        problems: dict[str, str] = {}
        for row, (kind, name) in enumerate(self._paint_names().items()):
            problem = self._paint_problem(kind) if shown else ""
            problems[kind] = problem
            short, long = reasons.get(problem, missing) if problem else ("", "")
            text = f"{name} ({short})" if problem else name
            if self._colour_combo.itemText(row) != text:
                self._colour_combo.setItemText(row, text)
            self._colour_combo.setItemData(row, long, Qt.ItemDataRole.ToolTipRole)
            if isinstance(model, QStandardItemModel):
                model.item(row).setEnabled(not problem)
        # What is asked for: the user's choice; until there is one, the
        # laps in their colours for one lap and the time gained for more.
        wanted = self._colour_choice or (PAINT_DELTA if len(shown) > 1 else PAINT_LAP)
        self._mode = wanted if shown and not problems.get(wanted) else PAINT_LAP
        self._painted_path = self._painted_candidate(self._mode) if shown else None
        self._colour_combo.setEnabled(bool(shown))
        self._colour_combo.setCurrentIndex(PAINT_KINDS.index(self._mode))

        choosing = len(shown) > 1
        self._lap_combo.setVisible(choosing)
        self._arrange_map_tools()
        entries = [
            (
                path,
                f"L{_index + 1}  ·  {self._lap_name(path, lap)}",
                # The reference lap cannot be compared with itself.
                not (self._mode == PAINT_DELTA and path == self._anchor_path),
            )
            for _index, path, lap in (shown if choosing else [])
        ]
        if entries != self._lap_entries:
            self._lap_entries = entries
            self._lap_combo.clear()
            lap_model = self._lap_combo.model()
            for row, (path, name, enabled) in enumerate(entries):
                place = self._selection_order.index(path)
                self._lap_combo.addItem(_swatch(trace_color(place)), name, path)
                if not enabled and isinstance(lap_model, QStandardItemModel):
                    lap_model.item(row).setEnabled(False)
                    self._lap_combo.setItemData(
                        row,
                        tr("The reference lap: the others are compared with it."),
                        Qt.ItemDataRole.ToolTipRole,
                    )
        if choosing and self._painted_path is not None:
            self._lap_combo.setCurrentIndex(
                next(
                    (row for row, entry in enumerate(entries) if entry[0] == self._painted_path), 0
                )
            )

    def _lap_name(self, path: Path, lap: LapTelemetry) -> str:
        """A lap in the **Lap** list: its time, and whether it is the reference."""
        lap_time = format_lap_time_s(getattr(lap.facts, "lap_time_s", None))
        if path == self._anchor_path:
            return tr("{lap} (reference)").format(lap=lap_time)
        return lap_time

    def _on_colour_chosen(self, row: int) -> None:
        kind = self._colour_combo.itemData(row)
        if kind not in PAINT_KINDS:
            return
        self._colour_choice = kind
        settings().setValue(_KEY_COLOUR_BY, kind)
        self._repaint()

    def _on_painted_lap_chosen(self, row: int) -> None:
        path = self._lap_combo.itemData(row)
        if isinstance(path, Path):
            self._painted_choice = path
            self._repaint()
            self.study_changed.emit(path)

    def follow_study(self, path: object) -> None:
        """Match explicit lap choices in Analysis without moving the reference."""
        if not isinstance(path, Path) or path not in self._selection_order:
            return
        self._painted_choice = path
        self._repaint()

    def focus_corner(self, start: float, end: float) -> None:
        """Fit the selected lap paths through one corner in world coordinates."""
        points = []
        for trace in self._traces.values():
            distances, xs, ys = trace.path_by_position()
            inside = (distances >= start - 20) & (distances <= end + 20)
            if inside.any():
                points.append(np.column_stack((xs[inside], ys[inside])))
        if not points:
            return
        xy = np.vstack(points)
        x0, y0 = xy.min(axis=0)
        x1, y1 = xy.max(axis=0)
        self._plot.getViewBox().setRange(
            xRange=(x0 - 8, x1 + 8), yRange=(y0 - 8, y1 + 8), padding=0.08
        )

    def _repaint(self) -> None:
        """The datum or the painted lap changed: nothing of the track did."""
        self._sync_colour_controls()
        self._style_lap_lines()
        self._sync_paint()
        self._sync_line_key()
        self._place_corner_panels()

    def _scale_colours(self, kind: str) -> list[QColor]:
        """The colours of the scale of ``kind``, from its low end to its high end."""
        if kind == PAINT_SPEED:
            return colour_ramp(MAP_SPEED_COLORS, _SPEED_LEVELS)
        if kind == PAINT_TYRES:
            return list(TYRE_BAND_COLORS)
        if kind == PAINT_PEDALS:
            # Brake below zero, throttle above.
            stops = (MAP_LOSS_COLOR, MAP_LEVEL_COLOR, MAP_GAIN_COLOR)
        else:
            # Time gained below zero, time lost above.
            stops = (MAP_GAIN_COLOR, MAP_LEVEL_COLOR, MAP_LOSS_COLOR)
        return colour_ramp(stops, _DIVERGING_LEVELS)

    def _paint_item(self, slot: int) -> pg.PlotCurveItem:
        """The path of one colour, created the first time it is needed."""
        while len(self._paint_items) <= slot:
            item = pg.PlotCurveItem(antialias=True)
            item.setZValue(4)
            item.hide()
            self._plot.addItem(item, ignoreBounds=True)
            self._paint_items.append(item)
            self.stats["items_created"] += 1
        return self._paint_items[slot]

    def _sync_paint(self) -> None:
        """Paint the chosen lap by the chosen datum; nothing to do while both are the same."""
        path = self._painted_path if self._mode != PAINT_LAP else None
        lap = self._loaded_laps.get(path) if path is not None else None
        trace = self._traces.get(path) if path is not None else None
        if lap is None or trace is None:
            key: tuple = (PAINT_LAP,)
        else:
            reference = self._reference_lap() if self._mode == PAINT_DELTA else None
            key = (self._mode, trace, reference)
        if _same(self._paint_key, key):
            return
        self._paint_key = key
        paint: LinePaint | None = None
        if lap is not None and trace is not None:
            try:
                paint = line_paint(self._mode, lap, trace, key[2])
            except Exception:
                # Whatever is wrong with this lap, the map is still drawn.
                _LOG.exception("track map: %s cannot be painted by %s", path, self._mode)
        self._paint = paint
        if paint is None:
            self._casing.hide()
            for item in self._paint_items:
                item.hide()
            self._legend.hide()
            return
        self.stats["paint"] += 1
        colours = self._scale_colours(paint.kind)
        rim = paint.painted_path()
        if rim is None:
            self._casing.hide()
        else:
            self._casing.setData(rim[0], rim[1], connect="finite")
            self._casing.show()
        slot = 0
        for level, (x, y) in sorted(paint.paths(len(colours)).items()):
            item = self._paint_item(slot)
            item.setData(x, y, connect="finite", pen=_line_pen(colours[level], _PAINT_WIDTH))
            item.show()
            slot += 1
        for item in self._paint_items[slot:]:
            item.hide()
        self._show_legend(paint, colours)

    def _show_legend(self, paint: LinePaint, colours: list[QColor]) -> None:
        """Say what the colours of the painted line mean."""
        if paint.kind == PAINT_TYRES:
            names = (
                tr("grip in hand"),
                tr("near the limit"),
                tr("past the limit"),
                tr("far past the limit"),
            )
            self._legend.show_swatches(
                tr("Tyres: the worst wheel"), list(zip(colours, names, strict=True))
            )
            return
        title = {
            PAINT_DELTA: tr("Time gained (−) / lost (+)"),
            PAINT_PEDALS: tr("Brake (−) / throttle (+)"),
        }.get(paint.kind, tr("Speed"))
        signed = paint.kind != PAINT_SPEED
        middle = (paint.low + paint.high) / 2.0
        marks = (
            _number(paint.low, signed=signed),
            _number(middle, signed=signed),
            _number(paint.high, signed=signed),
        )
        self._legend.show_scale(f"{title} · {paint.unit}", colours, marks)

    # ------------------------------------------------------------------
    # Layers
    # ------------------------------------------------------------------

    @staticmethod
    def _layer_names() -> dict[str, str]:
        """The entries of the **Layers** menu, in order."""
        return {
            LAYER_PICTURE: tr("Aerial picture"),
            LAYER_EDGES: tr("Track edges"),
            LAYER_CORNERS: tr("Corner numbers"),
            LAYER_SECTORS: tr("Finish line and sectors"),
            LAYER_REFERENCE: tr("Theoretical line"),
        }

    def layer_action(self, name: str) -> QAction:
        """The check box of a layer in the **Layers** menu."""
        return self._layer_actions[name]

    def layer_problem(self, name: str) -> str:
        """Why a layer cannot be drawn for the laps on the map ("" when it can)."""
        return self._layer_problems[name]

    def _on_layer_toggled(self, name: str, checked: bool) -> None:
        self._layer_on[name] = bool(checked)
        settings().setValue(_KEY_LAYER + name, bool(checked))
        if name == LAYER_PICTURE:
            # The picture is decoded when it is first asked for.
            self._sync_picture(self._current_env)
        self._sync_layers()
        self._sync_frame()
        self._place_corner_panels()

    def _sync_line_key(self) -> None:
        """Keep measured paths distinct from the optional circuit estimate."""
        self._sync_zoom_controls()
        guide = self._rline_curve.isVisible()
        parts = []
        if self._mode == PAINT_LAP and len(self._lines) > 1:
            for index, path, _lap in self._shown_laps():
                if len(self._lines) > 4 and path not in (self._anchor_path, self._painted_path):
                    continue
                tag = tr(" (ref)") if path == self._anchor_path else ""
                parts.append(f'<span style="color:{trace_color(index)}">━ L{index + 1}{tag}</span>')
            if len(parts) < len(self._lines):
                parts.append(f"+{len(self._lines) - len(parts)}")
        elif self._lines and (guide or len(self._lines) == 1):
            parts.append("━ " + tr("Recorded lap"))
        if guide:
            parts.append(
                f'<span style="color:{MAP_REFERENCE_LINE_COLOR}">┄┄ {tr("Theoretical line")}</span>'
            )
        self._line_key.setWordWrap(True)
        self._line_key.setText(" &nbsp; ".join(parts))
        self._line_key.setVisible(bool(parts))

    def _sync_layers(self) -> None:
        """Show the layers that are ticked and can be drawn; grey the ones that cannot."""
        problems = {
            LAYER_PICTURE: self._overlay_problem,
            LAYER_EDGES: self._edges_problem,
            LAYER_CORNERS: self._corners_problem,
            LAYER_SECTORS: self._sectors_problem,
            LAYER_REFERENCE: self._reference_problem,
        }
        if self._anchor_path is not None and self._current_track is None:
            # Everything that belongs to a track needs to know which one it is.
            unknown = tr("The capture does not say which track it is.")
            for name in (LAYER_PICTURE, LAYER_EDGES, LAYER_REFERENCE):
                problems[name] = unknown
        self._layer_problems = problems
        on = self._layer_on
        self._outline.setVisible(on[LAYER_EDGES] and self._outline_bounds is not None)
        self._rline_curve.setVisible(on[LAYER_REFERENCE] and self._has_reference)
        self._sync_line_key()
        for label in self._corner_labels:
            label.setVisible(on[LAYER_CORNERS] and bool(label.text))
        for mark in self._mark_bars:
            mark.setVisible(on[LAYER_SECTORS] and bool(mark.data(0)))
        for name, action in self._layer_actions.items():
            action.setEnabled(not problems[name])
            action.setToolTip(problems[name])
        self._overlay_slider.setEnabled(not problems[LAYER_PICTURE])
        self._calibrate_action.setEnabled(not problems[LAYER_PICTURE])

    # ------------------------------------------------------------------
    # The road and the marks beside it
    # ------------------------------------------------------------------

    def _sync_outline(self, track: str | None) -> None:
        """Keep the edges until the track or its optional PTH changes."""
        key: object = None
        if track:
            candidates = self._pth_search_paths(track)
            key = (track, tuple(candidates), _first_existing(candidates))
        if key == self._outline_key:
            return
        self._outline_key = key
        self._outline_bounds = None
        self._outline_xy = np.empty((0, 2))
        self._pit_xy = np.empty((0, 2))
        self._track_axis = None
        self._finish_m = 0.0
        self._split_marks_m = ()
        self._edges_problem = self._load_outline(track) if track else ""

    def _load_outline(self, track: str) -> str:
        """Read the road of ``track``; returns why it cannot be drawn ("" when it is)."""
        from ...telemetry.track.pth import load_profile, load_pth
        from ...telemetry.track.racing_line import compute_edges

        candidates = self._pth_search_paths(track)
        if not candidates:
            return tr("Cannot draw track edges with an invalid track code.")
        found = _first_existing(candidates)
        try:
            if found is not None:
                profile = load_profile(found[0])
                left, right = compute_edges(profile)
                axis = TrackAxis.from_profile(profile)
                finish = profile.finish_index
                pth = load_pth(found[0])
                pit_paths = tuple(
                    tuple((float(x), float(y)) for x, y in pth.pos[group, :2])
                    for group in (pth.pit0_slice, pth.pit1_slice)
                    if group.stop - group.start >= 2
                )
                splits = tuple(int(row) for row in profile.rows_of_nodes(pth.split_nodes))
                end = len(profile.s) if profile.closed else finish
                if end is None or any(a >= b for a, b in pairwise((0, *splits, end))):
                    splits = ()
            else:
                geometry = cached_track_geometry(track)
                if geometry is None or (edges := geometry.drive_edges()) is None:
                    return tr("Track edges not drawn: there is no {file} in {folder}.").format(
                        file=candidates[0].name, folder=candidates[0].parent
                    )
                left, right = edges[:, 0], edges[:, 1]
                axis = TrackAxis.from_geometry(geometry)
                pit_paths = map_pit_paths(track, geometry)
                finish = map_finish_index(track, geometry)
                splits = map_split_indices(track, geometry)
            if left.shape[0] < 2 or not (np.isfinite(left).all() and np.isfinite(right).all()):
                raise ValueError("the file holds no path")
        except (OSError, ValueError, KeyError) as exc:
            _LOG.warning("edges of %s not drawn: %s", track, exc)
            return tr("Track edges not drawn: {error}").format(error=exc)
        self.stats["outline"] += 1
        self._outline.set_edges(
            left, right, closed=axis.lap_length_m is not None, pit_paths=pit_paths
        )
        self._outline_xy = np.vstack((left, right))
        if pit_paths:
            self._pit_xy = np.vstack(pit_paths)
        low, high = self._outline_xy.min(axis=0), self._outline_xy.max(axis=0)
        bounds = QRectF(low[0], low[1], high[0] - low[0], high[1] - low[1])
        self._outline_bounds = with_pit_bounds(bounds, self._outline.pit_lanes.path())
        self._track_axis = axis
        self._finish_m = float(axis.s_m[finish]) if finish is not None else None
        if self._finish_m is not None:
            self._split_marks_m = tuple(float(axis.s_m[i]) for i in splits)
        return ""

    def _mark_axis(self) -> TrackAxis | None:
        """What the marks are placed along: the road, else the line of the first lap."""
        if self._track_axis is not None:
            return self._track_axis
        trace = self._anchor_trace
        if trace is None:
            return None
        if self._lap_axis is None or self._lap_axis[0] is not trace:
            self._lap_axis = (trace, TrackAxis.from_trace(trace))
        return self._lap_axis[1]

    def _sync_marks(self) -> None:
        """Place the corner numbers, the finish line and the sector lines.

        They belong to the track, so they change with it and with the
        laps that say where its sector lines are, and at no other time.
        """
        lap = self._reference_lap()
        axis = self._mark_axis() if lap is not None else None
        laps = tuple(lap for _index, _path, lap in self._shown_laps())
        key = (axis, lap, *laps)
        if _same(self._marks_key, key):
            return
        self._marks_key = key
        self.stats["marks"] += 1
        corners: list[Corner] = []
        splits: list[float] = []
        if lap is not None:
            try:
                corners = corners_of(lap)
                splits = shared_split_distances_m(list(laps)) or insim_split_distances_m(lap)
            except Exception:
                # Whatever is wrong with this lap, the map is still drawn.
                _LOG.exception("track map: no marks for %s", self._anchor_path)
        placed = self._place_corner_numbers(axis, corners)
        marked = self._place_line_marks(axis, splits)
        no_axis = tr("this lap has no lap position to place them with")
        self._corners_problem = self._sectors_problem = ""
        if lap is not None and not placed:
            self._corners_problem = tr("Corner numbers not drawn: {reason}.").format(
                reason=tr("no corner was found on this track") if axis is not None else no_axis
            )
        if lap is not None and not marked:
            self._sectors_problem = tr("Finish line and sectors not drawn: {reason}.").format(
                reason=tr("the laps do not reach the finish line") if axis is not None else no_axis
            )

    def _corner_label(self, slot: int) -> MapLabel:
        while len(self._corner_labels) <= slot:
            label = MapLabel(round_chip=True)
            self._plot.getViewBox().addItem(label, ignoreBounds=True)
            self._corner_labels.append(label)
            self.stats["items_created"] += 1
        return self._corner_labels[slot]

    def _place_corner_numbers(self, axis: TrackAxis | None, corners: list[Corner]) -> int:
        """One number per corner, beside the road on the outside of the bend."""
        slot = 0
        for corner in corners:
            at = axis.at(corner.apex_m) if axis is not None else None
            if at is None:
                continue  # the lap that stands for the road does not reach this corner
            # A left-hand bend has its outside on the right of the car.
            sign, edge = (1.0, at.right_m) if corner.kind == "left" else (-1.0, at.left_m)
            away = (sign * at.right_x, sign * at.right_y)
            label = self._corner_label(slot)
            label.place(str(corner.number), at.x_m + away[0] * edge, at.y_m + away[1] * edge, away)
            slot += 1
        for label in self._corner_labels[slot:]:
            label.place("", 0.0, 0.0, (1.0, 0.0))
            label.hide()
        return slot

    def _place_line_marks(self, axis: TrackAxis | None, splits: list[float]) -> int:
        """Colour the finish and up to three splits in lap order."""
        self._finish_bar = None
        marks = []
        if self._finish_m is not None:
            marks.append((self._finish_m, MAP_FINISH_COLOR, 3.0))
            # Captured splits take precedence. Track defaults only draw lines
            # on this map, never boundaries for lap or sector calculations.
            marks.extend(
                (position, colour, 2.0)
                for position, colour in zip(
                    splits or self._split_marks_m, MAP_SECTOR_COLORS, strict=False
                )
            )
        slot = 0
        for position, colour, width in marks:
            at = axis.at(position) if axis is not None else None
            if at is None:
                continue
            left, right = self._bar_reach(at)
            ends = (
                (at.x_m - at.right_x * left, at.y_m - at.right_y * left),
                (at.x_m + at.right_x * right, at.y_m + at.right_y * right),
            )
            while len(self._mark_bars) <= slot:
                new_bar = QGraphicsLineItem()
                new_bar.setZValue(-0.3)  # under the laps: it shows either side of them
                self._plot.getViewBox().addItem(new_bar, ignoreBounds=True)
                self._mark_bars.append(new_bar)
                self.stats["items_created"] += 1
            bar = self._mark_bars[slot]
            if position == self._finish_m:
                self._finish_bar = bar
            bar.setPen(_line_pen(colour, width))
            bar.setLine(QLineF(ends[0][0], ends[0][1], ends[1][0], ends[1][1]))
            bar.setTransformOriginPoint(bar.line().center())
            bar.setData(0, True)
            slot += 1
        for mark in self._mark_bars[slot:]:
            mark.setData(0, False)
            mark.hide()
        return slot

    @staticmethod
    def _bar_reach(at: AxisPoint) -> tuple[float, float]:
        """How far a line crosses the road to either side of the reference path."""
        if at.left_m > 0.0 or at.right_m > 0.0:
            return at.left_m + _BAR_BEYOND_M, at.right_m + _BAR_BEYOND_M
        return _BAR_HALF_M, _BAR_HALF_M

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
            self._btn_play,
            self._btn_stop,
            self._btn_skip_fwd,
            self._loop_check,
            self._scrub_slider,
        ):
            w.setEnabled(enabled)
        self._set_speed_index(self._playback_speed_idx)

    def _refresh_replay_ui(self) -> None:
        """Sync the transport bar with the current anchor lap."""
        dur = self._anchor_duration_s()
        playable = dur > 0.0
        self._duration_label.setText(self._replay_time(dur))
        self._set_replay_enabled(playable)
        if not playable:
            self._stop_playback()
            return
        # Clamp current playback time into the new lap's range.
        self._playback_t_s = max(0.0, min(self._playback_t_s, dur))
        self._update_time_label()
        self._sync_slider_from_time()

    @staticmethod
    def _replay_time(seconds: float) -> str:
        # Round before splitting so 59.9998 s reads 01:00.000.
        minutes, ms = divmod(round(max(0.0, seconds) * 1000), 60_000)
        return f"{minutes:02d}:{ms // 1000:02d}.{ms % 1000:03d}"

    def _update_time_label(self) -> None:
        self._time_label.setText(self._replay_time(self._playback_t_s))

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
                # Keep the lap colour visible against its own line as well
                # as the track photo. The anchor stays on top of a ghost.
                ghost = CursorDot(trace_color(idx), size_px=12.0, z=19.0)
                ghost.setPen(QPen(MAP_CASING_COLOR, 1.5))
                self._cursor_layer.add(ghost)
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
        self._btn_play.setIcon(self._pause_icon)
        self._btn_play.setToolTip(tr("Pause animation"))
        self._btn_play.setAccessibleName(self._btn_play.toolTip())
        # Push the cursor immediately so the user sees feedback even
        # before the first timer tick fires.
        self._emit_anchor_cursor()
        self._update_ghost_dots()

    def _pause_playback(self) -> None:
        self._playback_timer.stop()
        self._last_tick = None
        self._btn_play.setIcon(self._play_icon)
        self._btn_play.setToolTip(tr("Play animation along the lap"))
        self._btn_play.setAccessibleName(self._btn_play.toolTip())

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
        self._btn_slow.setEnabled(self._btn_play.isEnabled() and idx > 0)
        self._btn_fast.setEnabled(
            self._btn_play.isEnabled() and idx + 1 < len(self._playback_speeds)
        )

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

        Only the geometry of the track is used. Computed once per file.
        """
        csv = self._racing_line_file(track)
        if csv is None:
            return None
        try:
            key = (csv, _file_stamp(csv))
        except OSError:
            return None
        if key not in self._rline_cache:
            rl = load_theoretical_line(csv)
            self._rline_cache[key] = None if rl.is_empty else rl
        return self._rline_cache[key]

    def _sync_reference_line(self, track: str | None) -> None:
        """Load the reference line of ``track``; nothing to do while it is the same."""
        csv = self._racing_line_file(track) if track else None
        key = (track, csv)
        if key == self._reference_key:
            return
        self._reference_key = key
        data = self._load_racing_line(track) if track else None
        self._has_reference = data is not None and not data.is_empty
        self._reference_problem = ""
        if data is None or data.is_empty:
            if track:
                self._reference_problem = tr("Theoretical line unavailable for {track}.").format(
                    track=track
                )
            return
        self.stats["reference_line"] += 1
        points = np.asarray(data.points, dtype=float)
        self._rline_curve.setData(points[:, 0], points[:, 1])

    # ------------------------------------------------------------------
    # ------------------------------------------------------------------

    @staticmethod
    def _pth_search_paths(track: str) -> list[Path]:
        """Only use a path file copied to the app's data folder."""
        if not re.fullmatch(r"[A-Za-z0-9_-]+", track):
            return []
        return [smx_dir() / f"{track}.pth"]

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
        decoded on the worker thread and shown when it arrives. Nothing
        is decoded while the layer is switched off.
        """
        env = track_to_environment(track or "")
        self._current_env = env
        self._overlay_problem = ""
        if not env:
            self._picture_item.hide()
            return
        path = self._picture_path(env)
        if path is None:
            self._picture_item.hide()
            self._overlay_problem = tr("No track image is bundled for environment '{env}'.").format(
                env=env
            )
            return
        failure = self._picture_failures.get(path)
        if failure is not None:
            try:
                if failure[0] == _file_stamp(path):
                    self._overlay_problem = failure[1]
            except OSError:
                pass
        if not self._layer_on[LAYER_PICTURE]:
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
            self._sync_layers()

    def _on_overlay_opacity(self, value: int) -> None:
        self._overlay_opacity = max(0.0, min(1.0, float(value) / 100.0))
        self._picture_item.setOpacity(self._overlay_opacity)
        settings().setValue(_KEY_OPACITY, self._overlay_opacity)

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
        self._sync_layers()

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
        theme.set_style(hint, "color: @soft;")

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
