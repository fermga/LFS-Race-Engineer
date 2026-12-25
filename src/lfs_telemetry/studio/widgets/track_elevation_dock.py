"""Track-elevation dock: side view of the track, height against lap position.

This dock is the side-on counterpart of :class:`TrackMapDock`. Where the
top-down view answers "where on the layout am I?", the elevation view
answers "how high am I and what does the terrain around me look like?".

What is drawn
-------------
* **One profile of the track**: its height against **lap position**, the
  track ruler, 0 at the finish line (see
  :mod:`lfs_telemetry.telemetry.lap_position`), as a line with a soft
  fill under it. It is the path of the track (the bundled racing-line
  table, made from the PTH file of LFS) when the track is known, else the
  height the first selected lap drove at. The selected laps are not
  drawn one by one: every lap of a track climbs the same hills, and three
  lines that coincide to the centimetre say nothing. The profile covers
  the stretch of lap position the laps cover, so a lap that starts on the
  grid begins left of zero.
* The y axis is in metres, on the range
  :mod:`lfs_telemetry.telemetry.display` gives the height of a track.
* The marks of the charts and of the map: the finish line and the sector
  lines as vertical lines, and the numbers of the corners
  (:mod:`lfs_telemetry.telemetry.corners`) along the top edge, outside the
  data, so that the profile can be read against the map.
* For the track of the first selected lap, things that belong to the
  track and not to any lap, laid out along the track's own path:

  - orange triangles where the sight line along the path is shorter than
    :data:`BLIND_CREST_SIGHT_M` (a blind crest). The lap is a loop, so the
    look-ahead of the last stations continues past the finish line;
  - with an SMX mesh of the environment: a grey band, the lowest and
    highest terrain within 25 m of the path; a strip coloured by the
    commonest surface (asphalt, kerb, run-off, grass); and the banking of
    the road on the right-hand axis, which is only there while there is
    banking to read on it.

  A legend above the plot, outside the data, names each of them while it
  is drawn.

SMX meshes
----------
SMX files are a separate download for programmers. The dock uses meshes
the user has placed in the smx subfolder of the application's data folder.
The line under the plot reports missing or unreadable files.

What is recomputed when
-----------------------
What belongs to the track is computed once per track and mesh file, on a
worker thread when a mesh has to be read (a quarter of a second for
Blackwood, over a second for Westhill), and kept; the parsed mesh is kept
per file, so the configurations of one environment share it. Every item
of the plot is created once and then updated: the profile and the track
items change with the track or with the stretch of lap position the laps
cover, the marks with the track or the laps, and moving the cursor moves
one dot. :attr:`TrackElevationDock.stats` counts the rebuilds.

Signals consumed:

* ``laps_selected``  → redraw for the new laps.
* ``cursor_moved``   → move the cursor dot to where the first selected
  lap was at that cursor value: a lap position or a time, depending on
  the x-axis kind the signal bus holds. The plot itself always runs
  along lap position: it is a side view of the track.
* ``cursor_left``    → hide the cursor dot.
* ``x_axis_changed`` → the unit of the cursor changed; the dot is hidden
  until the next cursor value arrives in it.
"""

from __future__ import annotations

import html
import logging
import threading
from collections import Counter, OrderedDict
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from ...lfs_paths import smx_dir
from ...telemetry import LapTelemetry
from ...telemetry.corners import corners_of
from ...telemetry.display import axis_range, display_for
from ...telemetry.sectors import insim_split_distances_m, shared_split_distances_m
from ...telemetry.track import geom3d
from ...telemetry.track.loader import cached_track_geometry
from ...telemetry.track.overlay import track_to_environment
from ...telemetry.track.smx import ENVIRONMENT_NAMES, SmxMesh, find_smx_for_track, parse_smx
from ...telemetry.track_map import LapTrace, lap_trace
from .. import theme
from ..chart_theme import guide_color, style_axis, style_plot
from ..i18n import channel_label, tr
from ..models import LapLoader
from ..signals import SignalBus
from ..theme import (
    BANKING_COLOR,
    BLIND_CREST_COLOR,
    CURSOR_COLOR,
    ELEVATION_TERRAIN_COLOR,
    MAP_FINISH_COLOR,
    MAP_SECTOR_COLOR,
)
from ._background import BackgroundJobs
from ._plot_items import CursorDot, round_length

_LOG = logging.getLogger(__name__)

#: The channel whose unit and axis rule the height of the profile takes.
_HEIGHT_COLUMN = "track_z_m"
#: Share of the height range kept free under the lowest ground for the
#: surface strip, and above the highest for the names of the lines.
_STRIP_SHARE = 0.04
_HEADROOM_SHARE = 0.10
#: Two lap positions closer than this are the same place.
_SAME_PLACE_M = 1.0
#: The terrain band in the legend: its grey, without the transparency.
_TERRAIN_GLYPH_COLOR = "#8c8c8c"

# RGBA palette for the surface-class strip drawn under the elevation
# traces. Order matches :data:`geom3d.SURFACE_CLASSES`. ``other`` is
# rendered fully transparent so non-track stations leave the strip blank.
_SURFACE_RGBA: tuple[tuple[int, int, int, int], ...] = (
    (70, 70, 70, 220),  # asphalt — dark grey
    (210, 70, 70, 220),  # kerb    — red
    (210, 175, 110, 220),  # runoff  — sand
    (80, 145, 80, 220),  # grass   — green
    (0, 0, 0, 0),  # other   — transparent
)

#: A station whose sight line along the path is shorter than this is marked.
BLIND_CREST_SIGHT_M = 60.0


# ---------------------------------------------------------------------------
# Where the meshes are
# ---------------------------------------------------------------------------


def smx_search_dirs() -> list[Path]:
    """The application's folder for optional track meshes."""
    return [smx_dir()]


@dataclass(frozen=True, slots=True)
class MeshLookup:
    """Result of looking for the mesh of a track."""

    path: Path | None  # the mesh, when there is one
    searched: tuple[Path, ...]  # the folders that were looked into


def find_mesh_for_track(track: str) -> MeshLookup:
    """Look for the SMX mesh of ``track`` in every folder of :func:`smx_search_dirs`."""
    searched = tuple(smx_search_dirs())
    for folder in searched:
        found = find_smx_for_track(track, folder)
        if found is not None:
            return MeshLookup(found, searched)
    return MeshLookup(None, searched)


# ---------------------------------------------------------------------------
# What belongs to the track
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class TrackSideView:
    """Everything the dock draws that depends on the track, not on a lap.

    The stations are the nodes of the track's path; ``s_m`` is their
    distance from the finish line, which is the lap position the laps are
    drawn against.
    """

    track: str
    s_m: np.ndarray
    z_m: np.ndarray  # height of the path at each station
    visibility_m: np.ndarray  # sight line along the path from each station
    closed: bool
    lap_length_m: float
    terrain: geom3d.TerrainProfile | None = None
    mesh_path: Path | None = None
    mesh_error: str | None = None  # why a mesh that exists could not be used
    searched: tuple[Path, ...] = ()

    def stations_over(self, lo: float, hi: float, *, margin_m: float = 30.0) -> np.ndarray:
        """Rows of the stations that fall in ``[lo, hi]`` of lap position, with their x.

        Returns an ``(M, 2)`` array of ``(x, row)``. On a closed track the
        stations repeat every lap length, so a lap that starts before the
        finish line, or runs past the next crossing, has the track under
        all of it (at most one extra lap on either side).
        """
        s = self.s_m
        if s.size == 0:
            return np.empty((0, 2))
        rows = np.arange(s.size, dtype=float)
        if not (self.closed and self.lap_length_m > 0.0):
            keep = (s >= lo - margin_m) & (s <= hi + margin_m)
            return np.column_stack((s[keep], rows[keep]))
        length = self.lap_length_m
        k_lo = max(int(np.ceil((lo - margin_m - float(s[-1])) / length)), -1)
        k_hi = min(int(np.floor((hi + margin_m - float(s[0])) / length)), 1)
        parts = []
        for k in range(k_lo, k_hi + 1):
            x = s + k * length
            keep = (x >= lo - margin_m) & (x <= hi + margin_m)
            parts.append(np.column_stack((x[keep], rows[keep])))
        return np.vstack(parts) if parts else np.empty((0, 2))


def _same(a: tuple, b: tuple) -> bool:
    """Do two tuples hold the very same objects?"""
    return len(a) == len(b) and all(x is y for x, y in zip(a, b, strict=True))


def _file_stamp(path: Path | None) -> tuple[int, int] | None:
    """Date and size of ``path``: changes when the file does. ``None`` if absent."""
    if path is None:
        return None
    try:
        st = path.stat()
    except OSError:
        return None
    return st.st_mtime_ns, st.st_size


@dataclass(frozen=True)
class PreparedMesh:
    """A mesh ready for sampling: parsed, classified, its road triangles indexed."""

    path: Path
    mesh: SmxMesh
    classes: np.ndarray
    road: geom3d.RoadSurface


# The last mesh read. One file serves every configuration of an environment
# (BL1, BL2, BL1R ...), and a mesh is tens of megabytes: keep one, not one
# per track. Read from the worker thread, hence the lock.
_mesh_lock = threading.Lock()
_last_mesh: tuple[tuple, PreparedMesh] | None = None
#: How many times a mesh file was parsed (tests).
mesh_reads = 0


def load_mesh(path: Path) -> PreparedMesh:
    """The mesh in ``path``, read once while the file does not change.

    May raise ``OSError`` / ``ValueError`` (a missing or malformed file).
    """
    global _last_mesh, mesh_reads
    key = (path, _file_stamp(path))
    with _mesh_lock:
        if _last_mesh is not None and _last_mesh[0] == key:
            return _last_mesh[1]
        mesh = parse_smx(path)
        classes = geom3d.classify_surface(mesh)
        prepared = PreparedMesh(path, mesh, classes, geom3d.RoadSurface(mesh, classes))
        _last_mesh = (key, prepared)
        mesh_reads += 1
        return prepared


def forget_meshes() -> None:
    """Drop the mesh kept in memory."""
    global _last_mesh
    with _mesh_lock:
        _last_mesh = None


def build_track_side_view(track: str, lookup: MeshLookup | None = None) -> TrackSideView | None:
    """Compute the :class:`TrackSideView` of ``track``.

    Returns ``None`` when the application has no geometry for the track
    (no bundled racing-line table). Without a mesh, or with one that
    cannot be read, the view has no terrain and says why. No Qt in here:
    it runs on a worker thread when there is a mesh to read.
    """
    geometry = cached_track_geometry(track)
    if geometry is None or geometry.num_nodes < 2:
        return None
    if lookup is None:
        lookup = find_mesh_for_track(track)
    visibility = geom3d.apex_visibility_distance(
        geometry.s_m,
        geometry.z_m,
        closed=geometry.closed,
        lap_length_m=geometry.lap_length_m,
    )
    terrain: geom3d.TerrainProfile | None = None
    mesh_error: str | None = None
    if lookup.path is not None:
        try:
            prepared = load_mesh(lookup.path)
            terrain = geom3d.terrain_profile(
                np.column_stack((geometry.xy, geometry.z_m)),
                geometry.s_m,
                prepared.mesh,
                prepared.classes,
                road=prepared.road,
            )
        except (OSError, ValueError) as exc:
            _LOG.warning("SMX mesh %s not used for %s: %s", lookup.path, track, exc)
            mesh_error = str(exc) or type(exc).__name__
    return TrackSideView(
        track=track,
        s_m=geometry.s_m,
        z_m=geometry.z_m,
        visibility_m=visibility,
        closed=geometry.closed,
        lap_length_m=float(geometry.lap_length_m),
        terrain=terrain,
        mesh_path=lookup.path,
        mesh_error=mesh_error,
        searched=lookup.searched,
    )


def surface_strip_rgba(surface: np.ndarray) -> np.ndarray:
    """One row of RGBA pixels, one per station class: shape ``(1, N, 4)``.

    Row-major, as :class:`pyqtgraph.ImageItem` must be told: the N
    stations run along the image's width (the distance axis).
    """
    n = int(surface.shape[0])
    rgba = np.zeros((1, n, 4), dtype=np.uint8)
    for index, colour in enumerate(_SURFACE_RGBA):
        rgba[0, surface == index, :] = colour
    return rgba


class TrackElevationDock(QWidget):
    """Side view of the track: lap position on X, height (m) on Y."""

    #: Track views kept (a few arrays of one value per station each).
    SIDE_VIEW_CACHE_SIZE = 16

    def __init__(
        self,
        loader: LapLoader,
        signals: SignalBus,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._loader = loader
        self._signals = signals
        # How often each part of the plot was rebuilt (see the module docstring).
        self.stats: Counter[str] = Counter()
        self._jobs = BackgroundJobs(self)

        # Per-lap state keyed by capture path.
        self._selection_order: list[Path] = []
        self._loaded: dict[Path, LapTelemetry] = {}
        self._traces: dict[Path, LapTrace] = {}
        # The first selected lap that has a place on the lap ruler: the
        # cursor follows it, and its track is the one drawn.
        self._anchor_path: Path | None = None
        # Laps that were loaded but cannot be read, with the reason.
        self._problems: dict[Path, str] = {}
        # Lap position covered by the selected laps.
        self._lap_range: tuple[float, float] | None = None

        # What belongs to the track of the anchor lap. Computed once per
        # track and mesh file, then kept: it does not depend on the laps.
        self._side_view: TrackSideView | None = None
        self._side_views: OrderedDict[tuple, TrackSideView | None] = OrderedDict()
        self._wanted_view: tuple | None = None
        self._reading_terrain: str | None = None  # track being computed
        self._drawn_track_items: tuple | None = None
        self._fitted_for: object = None
        # The profile on screen, for the cursor: positions and heights.
        self._profile_x = np.empty(0)
        self._profile_z = np.empty(0)
        self._drawn_profile: tuple | None = None
        self._drawn_marks: tuple[tuple, tuple[float, float] | None] | None = None
        self._mark_names: list[str] = []
        self._fitted_range: tuple[float, float, float, float] | None = None
        self._strip_span: tuple[float, float] | None = None
        # The view follows what is drawn until the user zooms or pans.
        self._user_zoomed = False

        self._plot = pg.PlotWidget(self)
        self._plot.setMenuEnabled(False)
        self._plot.hideButtons()
        self._plot.showGrid(x=False, y=True, alpha=0.12)
        height = display_for(_HEIGHT_COLUMN)
        self._plot.getAxis("left").setLabel(f"{channel_label(_HEIGHT_COLUMN)} [{height.unit}]")
        self._plot.getAxis("bottom").setLabel(tr("lap position [m]"))
        # The numbers of the corners run along the top edge, outside the
        # data: the profile is read against the map with them.
        self._corner_axis = self._plot.getAxis("top")
        self._corner_axis.setStyle(tickLength=4, showValues=True)
        numbers = QFont()
        numbers.setPixelSize(12)
        numbers.setBold(True)
        self._corner_axis.setTickFont(numbers)
        self._corner_ticks: list[tuple[float, str]] = []
        self._plot.hideAxis("top")

        # Secondary right axis for banking (degrees), with its own
        # ViewBox X-linked to the main plot. It exists on screen only
        # while there is banking to read on it.
        self._banking_vb = pg.ViewBox()
        self._banking_vb.setMouseEnabled(x=False, y=False)
        self._plot.scene().addItem(self._banking_vb)
        self._banking_axis = pg.AxisItem("right")
        self._banking_axis.setLabel(tr("banking [deg]"))
        self._plot.plotItem.layout.addItem(self._banking_axis, 2, 3)
        self._banking_axis.linkToView(self._banking_vb)
        self._banking_axis.hide()
        self._banking_vb.setXLink(self._plot.plotItem.vb)
        self._plot.plotItem.vb.sigResized.connect(self._sync_banking_vb)
        self._sync_banking_vb()

        # The profile of the track: a line with a soft fill under it.
        self._profile = pg.PlotCurveItem(antialias=True)
        self._profile.setZValue(5)
        self._profile.hide()
        self._plot.addItem(self._profile, ignoreBounds=True)

        # The track items, created once. The terrain band is two curves
        # and the fill between them (FillBetweenItem needs identical X).
        terrain_pen = pg.mkPen(QColor(150, 150, 150, 160), width=1.0, style=Qt.PenStyle.DotLine)
        self._env_lo = pg.PlotDataItem(pen=terrain_pen, connect="finite")
        self._env_hi = pg.PlotDataItem(pen=terrain_pen, connect="finite")
        self._band_fill = pg.FillBetweenItem(
            self._env_lo, self._env_hi, brush=pg.mkBrush(ELEVATION_TERRAIN_COLOR)
        )
        self._band_fill.setZValue(-10)
        self._strip = pg.ImageItem(axisOrder="row-major")
        self._strip.setZValue(-5)
        self._crest_marks = pg.ScatterPlotItem(
            size=8,
            symbol="t",
            brush=pg.mkBrush(BLIND_CREST_COLOR),
            pen=pg.mkPen("#202830", width=0.8),
        )
        self._crest_marks.setZValue(15)
        for item in (self._env_lo, self._env_hi, self._band_fill, self._strip, self._crest_marks):
            item.hide()
            self._plot.addItem(item, ignoreBounds=True)
        self._banking_curve = pg.PlotDataItem(
            antialias=True,
            connect="finite",
            name="banking_deg",
        )
        self._banking_zero = pg.InfiniteLine(pos=0.0, angle=0)
        for item in (self._banking_curve, self._banking_zero):
            item.hide()
            self._banking_vb.addItem(item)

        # The finish line and the sector lines, as on the charts; a pool.
        self._mark_lines: list[pg.InfiniteLine] = []

        # Cursor dot: moved, never rebuilt, and no part of the view's range.
        self._dot = CursorDot(CURSOR_COLOR)
        self._plot.getViewBox().addItem(self._dot, ignoreBounds=True)

        # What the marks of the plot are, on its edge and outside the data.
        self._legend = QLabel(self)
        self._legend.setTextFormat(Qt.TextFormat.RichText)
        self._legend.setWordWrap(True)
        theme.set_style(self._legend, "color: @ink; font-size: 11px;")
        self._legend.hide()
        self._legend_plain = ""

        # What the user can do something about, in words.
        self._status = QLabel(self)
        self._status.setWordWrap(True)
        self._status.setTextFormat(Qt.TextFormat.PlainText)
        theme.set_style(self._status, "color: @soft; font-size: 11px;")
        self._status.hide()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.addWidget(self._legend)
        layout.addWidget(self._plot, 1)
        layout.addWidget(self._status)

        view_box = self._plot.getViewBox()
        view_box.sigRangeChangedManually.connect(self._on_zoomed_by_user)
        self._plot.scene().sigMouseClicked.connect(self._on_plot_clicked)

        signals.laps_selected.connect(self._on_laps_selected)
        signals.cursor_moved.connect(self._on_cursor_moved)
        signals.cursor_left.connect(self._on_cursor_left)
        signals.x_axis_changed.connect(self._on_axis_changed)
        loader.lap_loaded.connect(self._on_lap_loaded)
        loader.lap_failed.connect(self._on_lap_failed)
        self._apply_skin()
        theme.on_skin_change(self._apply_skin)

    def _apply_skin(self) -> None:
        """Style the profile without moving the view or changing the surface strip."""
        style_plot(self._plot)
        style_axis(self._corner_axis)
        style_axis(self._banking_axis)
        skin = theme.current_skin()
        fill = QColor(skin.ink)
        fill.setAlpha(34)
        self._profile.setPen(pg.mkPen(skin.ink, width=1.8))
        self._profile.setBrush(pg.mkBrush(fill))
        banking = QColor(skin.blue if skin.light else BANKING_COLOR)
        self._banking_curve.setPen(pg.mkPen(banking, width=1.4))
        banking.setAlpha(60)
        self._banking_zero.setPen(pg.mkPen(banking, style=Qt.PenStyle.DashLine))
        pen = self._dot.pen()
        pen.setColor(QColor(guide_color()))
        self._dot.setPen(pen)
        self._dot.setBrush(pg.mkBrush(guide_color()))
        for line, name in zip(self._mark_lines, self._mark_names, strict=False):
            self._style_mark(line, name)
        self._update_legend()

    @staticmethod
    def _style_mark(line: pg.InfiniteLine, name: str) -> None:
        skin = theme.current_skin()
        finish = not name.startswith("S")
        color = MAP_FINISH_COLOR if finish else MAP_SECTOR_COLOR
        if skin.light:
            color = skin.ink if finish else skin.soft
        line.setPen(
            pg.mkPen(color, width=1, style=Qt.PenStyle.DashLine if finish else Qt.PenStyle.DotLine)
        )
        line.label.setColor(skin.ink)

    # ------------------------------------------------------------------
    # Slots
    # ------------------------------------------------------------------

    def _on_lap_loaded(self, path: Path, lap: LapTelemetry) -> None:
        path = Path(path)
        if path not in self._selection_order:
            return
        # The same lap delivered again (every tab asks for it) is not new.
        known = self._loaded.get(path) is lap and (path in self._traces or path in self._problems)
        if not known:
            self._loaded[path] = lap
            self._problems.pop(path, None)
            try:
                self._traces[path] = lap_trace(lap)
            except Exception as exc:
                # Whatever is wrong with this file, the other laps are still read.
                _LOG.exception("elevation: %s cannot be drawn", path.name)
                self._traces.pop(path, None)
                self._problems[path] = str(exc) or type(exc).__name__
        self._refresh()

    def _on_lap_failed(self, path: Path, _message: str) -> None:
        if path not in self._selection_order:
            return
        self._loaded.pop(path, None)
        self._traces.pop(path, None)
        self._problems.pop(path, None)
        self._refresh()

    def _on_laps_selected(self, paths: list[Path]) -> None:
        self._selection_order = [Path(p) for p in paths]
        wanted = set(self._selection_order)
        for store in (self._loaded, self._traces, self._problems):
            for p in [p for p in store if p not in wanted]:
                store.pop(p, None)
        self._refresh(loading=True)

    @property
    def _axis_kind(self) -> str:
        """The x-axis kind in force: the signal bus holds it, not this dock."""
        return self._signals.x_axis_kind()

    def _on_cursor_moved(self, x: float) -> None:
        trace = self._traces.get(self._anchor_path) if self._anchor_path is not None else None
        if trace is None or self._profile_x.size < 2:
            self._dot.hide()
            return
        # ``x`` is a lap position or a time: the bus says which. Either
        # way the dot goes where the car was on the lap at that moment,
        # on the profile that is drawn.
        position = trace.position_at_time(trace.time_at(self._axis_kind, float(x)))
        inside = self._profile_x[0] <= position <= self._profile_x[-1]
        if not (np.isfinite(position) and inside):
            self._dot.hide()
            return
        self._dot.move_to(position, float(np.interp(position, self._profile_x, self._profile_z)))

    def _on_cursor_left(self) -> None:
        self._dot.hide()

    def _on_axis_changed(self, _kind: str) -> None:
        # The last cursor value was in the other unit.
        self._dot.hide()

    def _on_zoomed_by_user(self, *_args) -> None:
        self._user_zoomed = True
        # Zoomed in, the marks of the height axis follow the zoom.
        self._plot.getAxis("left").setTickSpacing()

    def _on_plot_clicked(self, event) -> None:
        """A double click shows the whole profile again."""
        if event.double() and self._profile_x.size:
            event.accept()
            self._user_zoomed = False
            self._fit_view(force=True)

    # ------------------------------------------------------------------
    # Drawing
    # ------------------------------------------------------------------

    def shutdown(self) -> None:
        """Stop the background work, for good.

        The main window calls this when it closes: a dock inside it never
        gets a close event of its own. A mesh being read is waited for
        briefly and its result dropped. Safe to call more than once.
        """
        self._reading_terrain = None
        self._jobs.shutdown()

    def closeEvent(self, event) -> None:
        # Only reached when the dock is a window of its own (tests).
        self.shutdown()
        super().closeEvent(event)

    def wait_until_idle(self, timeout_ms: int = 30_000) -> bool:
        """Block until the terrain being read, if any, is on the plot.

        For tests and benchmarks; the application never waits.
        """
        return self._jobs.wait(timeout_ms)

    def _refresh(self, *, loading: bool = False) -> None:
        """Bring the plot in line with the selection, changing only what differs."""
        self._sync_laps()
        if loading and self._selection_order and not self._loaded:
            # A new selection whose laps are still being loaded: what the
            # plot shows of the track stays until the first of them arrives
            # (it is most often a lap of the same track).
            return
        self._sync_side_view()
        self._redraw()

    def _redraw(self) -> None:
        """Draw the profile and what goes with it for the laps and the track at hand."""
        self._sync_profile()
        self._sync_track_items()
        self._sync_marks()
        self._update_legend()
        self._update_status()
        self._fit_view()

    def _sync_laps(self) -> None:
        """Find the lap the cursor follows and the stretch of lap position the laps cover."""
        self._anchor_path = None
        lo = np.inf
        hi = -np.inf
        for path in self._selection_order:
            trace = self._traces.get(path)
            bounds = trace.position_range if trace is not None and trace.has_position else None
            if bounds is None:
                continue
            lo = min(lo, bounds[0])
            hi = max(hi, bounds[1])
            if self._anchor_path is None:
                self._anchor_path = path
        self._lap_range = (lo, hi) if self._anchor_path is not None else None
        if self._anchor_path is None:
            self._dot.hide()

    def _profile_of_a_lap(self) -> tuple[LapTrace | None, np.ndarray, np.ndarray]:
        """The height the first lap that has one drove at, against its lap position."""
        for path in self._selection_order:
            trace = self._traces.get(path)
            if trace is not None and trace.has_position and trace.has_z:
                position, z = trace.profile()
                if position.size >= 2:
                    return trace, position, z
        return None, np.empty(0), np.empty(0)

    def _sync_profile(self) -> None:
        """One profile: that of the track when it is known, else that of the first lap.

        The laps are not drawn one by one: every lap of a track climbs
        the same hills, and their lines lay on top of each other to the
        centimetre.
        """
        view = self._side_view
        source: object = None
        x = z = np.empty(0)
        if view is not None and self._lap_range is not None:
            placed = view.stations_over(*self._lap_range)
            if placed.shape[0] >= 2:
                source = view
                x, z = placed[:, 0], view.z_m[placed[:, 1].astype(np.intp)]
        if source is None:
            source, x, z = self._profile_of_a_lap()
        key = (source, self._lap_range if source is view else None)
        before = self._drawn_profile
        if before is not None and before[0] is key[0] and before[1] == key[1]:
            return
        self._drawn_profile = key
        self._profile_x, self._profile_z = x, z
        if source is None:
            self._profile.hide()
            self._dot.hide()
            return
        self.stats["profile"] += 1
        self._profile.setData(x, z)
        self._profile.show()

    def _fit_view(self, *, force: bool = False) -> None:
        """Show the whole profile, on the range the height of a track is read on.

        The view follows what is drawn until the user zooms or pans; another
        track is another plot and is fitted again.
        """
        if self._profile_x.size < 2:
            return
        track = self._track_of(self._anchor_path) if self._anchor_path else None
        subject: str | Path | None = track or self._anchor_path
        if subject != self._fitted_for:
            self._fitted_for = subject
            self._user_zoomed = False
            force = True
        if self._user_zoomed:
            return
        series = [(_HEIGHT_COLUMN, self._profile_z)]
        if self._band_fill.isVisible():
            series += [(_HEIGHT_COLUMN, self._env_lo.yData), (_HEIGHT_COLUMN, self._env_hi.yData)]
        limits = axis_range(series)
        if limits is None:
            return
        low, high = limits
        span = high - low
        if self._strip.isVisible():
            low -= _STRIP_SHARE * span  # the surface strip lies under the lowest ground
        if self._mark_names:
            high += _HEADROOM_SHARE * span  # the names of the lines stand above the profile
        x0, x1 = float(self._profile_x[0]), float(self._profile_x[-1])
        edge = 0.01 * (x1 - x0)
        wanted = (x0 - edge, x1 + edge, low, high)
        if not force and wanted == self._fitted_range:
            return
        self._fitted_range = wanted
        # A few round heights, each with its line: not a line every half metre.
        step = round_length((high - low) / 4.0)
        if step > 0.0:
            self._plot.getAxis("left").setTickSpacing(major=step, minor=step)
        self._profile.setFillLevel(low)
        self._place_surface_strip_at(low, span)
        view_box = self._plot.getViewBox()
        view_box.setRange(xRange=wanted[:2], yRange=wanted[2:], padding=0.0)
        self.stats["view_fits"] += 1

    def _track_of(self, path: Path | None) -> str | None:
        lap = self._loaded.get(path) if path is not None else None
        summary = getattr(lap, "summary", None) or {}
        track = str(summary.get("track") or "").strip().upper()
        return track or None

    # ------------------------------------------------------------------
    # What belongs to the track
    # ------------------------------------------------------------------

    def _sync_side_view(self) -> None:
        """Make :attr:`_side_view` the view of the anchor lap's track.

        Looked up by track, mesh file and its date, so a new mesh is picked
        up the next time the selection changes. A view that needs a mesh read is
        computed on the worker thread and drawn when it arrives.
        """
        track = self._track_of(self._anchor_path)
        self._reading_terrain = None
        if not track:
            self._wanted_view = None
            self._side_view = None
            return
        lookup = find_mesh_for_track(track)
        key = (track, lookup.path, _file_stamp(lookup.path), lookup.searched)
        self._wanted_view = key
        if key in self._side_views:
            self._side_views.move_to_end(key)
            self._side_view = self._side_views[key]
            return
        if lookup.path is None:
            # Nothing to read: the sight lines take a millisecond.
            self._store_side_view(key, build_track_side_view(track, lookup))
            self._side_view = self._side_views[key]
            return
        self._side_view = None
        if self._jobs.closed:
            return  # the window is closing: nothing is read any more
        self._reading_terrain = track
        self.stats["terrain_jobs"] += self._jobs.submit(
            key,
            lambda: build_track_side_view(track, lookup),
            lambda view, error: self._on_side_view_ready(key, view, error),
        )

    def _store_side_view(self, key: tuple, view: TrackSideView | None) -> None:
        self._side_views[key] = view
        self._side_views.move_to_end(key)
        self.stats["side_views"] += 1
        while len(self._side_views) > self.SIDE_VIEW_CACHE_SIZE:
            self._side_views.popitem(last=False)

    def _on_side_view_ready(
        self, key: tuple, view: TrackSideView | None, error: BaseException | None
    ) -> None:
        if error is not None:
            _LOG.error("elevation: the terrain of %s could not be computed: %s", key[0], error)
            view = None
        self._store_side_view(key, view)
        if key == self._wanted_view:
            self._reading_terrain = None
            self._side_view = view
            self._redraw()

    def _sync_track_items(self) -> None:
        """Lay the track items around the profile; nothing to do while nothing changed."""
        view = self._side_view
        before = self._drawn_track_items
        if before is not None and before[0] is view and before[1] == self._lap_range:
            return
        self._drawn_track_items = (view, self._lap_range)
        self._lay_out_track_items(view)

    def _lay_out_track_items(self, view: TrackSideView | None) -> None:
        """Place the crest markers, the terrain band, the surface strip and the banking."""
        if view is None or self._lap_range is None:
            self._hide_track_items()
            return
        placed = view.stations_over(*self._lap_range)
        if placed.shape[0] < 2:
            self._hide_track_items()
            return
        x = placed[:, 0]
        rows = placed[:, 1].astype(np.intp)
        self.stats["track_items"] += 1
        self._place_blind_crests(view, x, rows)

        terrain = view.terrain
        if terrain is None or not terrain.has_terrain:
            self._hide_terrain_items()
            return
        z_lo = terrain.z_lo_m[rows]
        z_hi = terrain.z_hi_m[rows]
        self._env_lo.setData(x, z_lo)
        self._env_hi.setData(x, z_hi)
        for item in (self._env_lo, self._env_hi, self._band_fill):
            item.show()
        self._load_surface_strip(x, z_lo, z_hi, terrain.surface[rows])

        # Banking trace on the secondary right axis (degrees).
        banking_deg = np.rad2deg(terrain.banking_rad[rows])
        finite = banking_deg[np.isfinite(banking_deg)]
        if finite.size:
            self._banking_curve.setData(x, banking_deg)
            self._banking_curve.show()
            self._banking_zero.show()
            self._banking_axis.show()
            bmax = max(float(np.abs(finite).max()), 2.0)
            self._banking_vb.setYRange(-bmax * 1.2, bmax * 1.2, padding=0)
        else:
            self._hide_banking()

    def _place_blind_crests(self, view: TrackSideView, x: np.ndarray, rows: np.ndarray) -> None:
        """Orange triangles on the profile where the road hides what comes next."""
        sight = view.visibility_m[rows]
        blind = (sight < BLIND_CREST_SIGHT_M) & (sight > 0.0)
        if not blind.any():
            self._crest_marks.hide()
            return
        self._crest_marks.setData(x=x[blind], y=view.z_m[rows][blind])
        self._crest_marks.show()

    def _load_surface_strip(
        self,
        x: np.ndarray,
        z_lo: np.ndarray,
        z_hi: np.ndarray,
        surface: np.ndarray,
    ) -> None:
        """Paint the thin strip of the commonest surface; :meth:`_fit_view` places it."""
        finite = np.isfinite(z_lo) & np.isfinite(z_hi)
        x0 = float(x[0])
        x1 = float(x[-1])
        if not finite.any() or x1 <= x0:
            self._strip.hide()
            return
        # The stations are not evenly spaced and an image's pixels are:
        # give every pixel the class of the station nearest to it.
        n_px = int(np.clip(round((x1 - x0) / 2.0), 2, 4000))
        centres = x0 + (np.arange(n_px) + 0.5) * (x1 - x0) / n_px
        after = np.clip(np.searchsorted(x, centres), 1, x.size - 1)
        nearest = np.where(centres - x[after - 1] <= x[after] - centres, after - 1, after)
        self._strip.setImage(surface_strip_rgba(surface[nearest]), autoLevels=False)
        self._strip_span = (x0, x1)
        # Until the view is fitted: under the band, where it used to be.
        z_min = float(z_lo[finite].min())
        z_range = max(float(z_hi[finite].max()) - z_min, 1.0)
        self._strip.setRect(QRectF(x0, z_min - 0.10 * z_range, x1 - x0, 0.06 * z_range))
        self._strip.show()

    def _place_surface_strip_at(self, low: float, span: float) -> None:
        """Lay the surface strip along the bottom edge of the range of the plot."""
        if not self._strip.isVisible() or self._strip_span is None:
            return
        x0, x1 = self._strip_span
        height = 0.6 * _STRIP_SHARE * span
        self._strip.setRect(QRectF(x0, low + 0.2 * _STRIP_SHARE * span, x1 - x0, height))

    def _hide_banking(self) -> None:
        for item in (self._banking_curve, self._banking_zero, self._banking_axis):
            item.hide()

    def _hide_terrain_items(self) -> None:
        for item in (self._env_lo, self._env_hi, self._band_fill, self._strip):
            item.hide()
        self._hide_banking()

    def _hide_track_items(self) -> None:
        self._hide_terrain_items()
        self._crest_marks.hide()

    # The items as "what is on the plot": ``None`` when not shown.

    @property
    def _profile_item(self) -> pg.PlotCurveItem | None:
        return self._profile if self._profile.isVisible() else None

    @property
    def _envelope_item(self) -> pg.FillBetweenItem | None:
        return self._band_fill if self._band_fill.isVisible() else None

    @property
    def _strip_item(self) -> pg.ImageItem | None:
        return self._strip if self._strip.isVisible() else None

    @property
    def _banking_item(self) -> pg.PlotDataItem | None:
        return self._banking_curve if self._banking_curve.isVisible() else None

    @property
    def _blind_apex_item(self) -> pg.ScatterPlotItem | None:
        return self._crest_marks if self._crest_marks.isVisible() else None

    def _sync_banking_vb(self) -> None:
        """Keep the banking ViewBox aligned with the main plot."""
        vb = self._plot.plotItem.vb
        self._banking_vb.setGeometry(vb.sceneBoundingRect())
        self._banking_vb.linkedViewChanged(
            vb,
            self._banking_vb.XAxis,
        )

    # ------------------------------------------------------------------
    # Marks: corner numbers along the top, finish line and sector lines
    # ------------------------------------------------------------------

    def corner_ticks(self) -> list[tuple[float, str]]:
        """The corner numbers along the top edge: ``(lap position, number)``."""
        return list(self._corner_ticks)

    def mark_lines(self) -> list[tuple[float, str]]:
        """The vertical lines of the plot: ``(lap position, name)``, finish and sectors."""
        return [
            (float(line.value()), name)
            for line, name in zip(self._mark_lines, self._mark_names, strict=False)
        ]

    def _repeats(self, position_m: float, length: float | None) -> list[float]:
        """Where a point of the track falls within the stretch the laps cover.

        Once per lap on a circuit: a file that begins before the finish
        line, or runs past the next crossing, shows it twice.
        """
        if self._lap_range is None:
            return []
        lo, hi = self._lap_range
        candidates = [position_m + turn * length for turn in (-1, 0, 1)] if length else [position_m]
        return [p for p in candidates if lo - _SAME_PLACE_M <= p <= hi + _SAME_PLACE_M]

    def _sync_marks(self) -> None:
        """Number the corners along the top edge and draw the finish and sector lines."""
        lap = self._loaded.get(self._anchor_path) if self._anchor_path is not None else None
        drawn = self._profile_x.size >= 2
        laps = tuple(self._loaded[p] for p in self._selection_order if p in self._loaded)
        about = (lap if drawn else None, *laps)
        before = self._drawn_marks
        if before is not None and _same(before[0], about) and before[1] == self._lap_range:
            return
        self._drawn_marks = (about, self._lap_range)
        self.stats["marks"] += 1
        ticks: list[tuple[float, str]] = []
        lines: list[tuple[float, str]] = []
        if lap is not None and drawn:
            length = lap.axis.track_length_m
            try:
                corners = corners_of(lap)
                splits = shared_split_distances_m(list(laps)) or insim_split_distances_m(lap)
            except Exception:
                # Whatever is wrong with this lap, the profile is still drawn.
                _LOG.exception("elevation: no marks for %s", self._anchor_path)
                corners, splits = [], []
            for corner in corners:
                ticks += [(at, str(corner.number)) for at in self._repeats(corner.apex_m, length)]
            lines += [(at, tr("Finish")) for at in self._repeats(0.0, length)]
            for number, split in enumerate(splits, start=1):
                lines += [(at, f"S{number}") for at in self._repeats(split, length)]
        self._corner_ticks = sorted(ticks)
        if ticks:
            self._corner_axis.setTicks([self._corner_ticks])
            self._plot.showAxis("top")
        else:
            self._plot.hideAxis("top")
        lines.sort()
        self._mark_names = [name for _at, name in lines]
        for slot, (at, name) in enumerate(lines):
            while len(self._mark_lines) <= slot:
                # The name stands beside its line near the top, on the side
                # that has room: a line at the right edge is named on its left.
                line = pg.InfiniteLine(
                    angle=90,
                    movable=False,
                    label="",
                    labelOpts={"position": 0.95},
                )
                line.setZValue(2)
                self._plot.addItem(line, ignoreBounds=True)
                self._mark_lines.append(line)
                self.stats["items_created"] += 1
            line = self._mark_lines[slot]
            self._style_mark(line, name)
            # Shown first: a label that is not on screen does not take a new text.
            line.show()
            line.setValue(at)
            line.label.setFormat(name)
        for line in self._mark_lines[len(lines) :]:
            line.hide()

    # ------------------------------------------------------------------
    # Legend (what the marks are) and status line (what the user can do)
    # ------------------------------------------------------------------

    def legend_text(self) -> str:
        """The legend above the plot, as plain text."""
        return self._legend_plain

    def _update_legend(self) -> None:
        """Name what is drawn besides the profile, on the edge of the plot."""
        entries: list[tuple[str, str, str]] = []  # colour, glyph, name
        if self._blind_apex_item is not None:
            entries.append(
                (
                    BLIND_CREST_COLOR,
                    "▼",
                    tr("blind crest (less than {metres} m of road in sight)").format(
                        metres=round(BLIND_CREST_SIGHT_M)
                    ),
                )
            )
        if self._envelope_item is not None:
            entries.append((_TERRAIN_GLYPH_COLOR, "▒", tr("ground within 25 m of the track")))
        if self._strip_item is not None:
            names = (tr("asphalt"), tr("kerb"), tr("run-off"), tr("grass"))
            for rgba, name in zip(_SURFACE_RGBA, names, strict=False):
                entries.append((QColor(*rgba[:3]).name(), "■", name))
        if self._banking_item is not None:
            entries.append(
                (
                    self._banking_curve.opts["pen"].color().name(),
                    "—",
                    tr("banking (right-hand axis)"),
                )
            )
        self._legend_plain = " · ".join(f"{glyph} {name}" for _colour, glyph, name in entries)
        self._legend.setText(
            "  ·  ".join(
                f"<span style='color:{colour}'>{glyph}</span> {html.escape(name)}"
                for colour, glyph, name in entries
            )
        )
        view = self._side_view
        mesh = view.mesh_path.name if view is not None and view.mesh_path is not None else ""
        self._legend.setToolTip(
            tr("Terrain, surface and banking from {file}.").format(file=mesh)
            if self._envelope_item is not None and mesh
            else ""
        )
        self._legend.setVisible(bool(entries))

    def status_text(self) -> str:
        """What the dock asks of the user, or why it draws nothing: the text of the status line."""
        return self._status.text()

    def _update_status(self) -> None:
        text = self._compose_status()
        self._status.setText(text)
        self._status.setVisible(bool(text))

    def _lap_notes(self) -> list[str]:
        """Why each selected lap gives no profile (used when nothing is drawn)."""
        notes: list[str] = []
        for path in self._selection_order:
            if path in self._problems:
                notes.append(
                    tr("{name} cannot be drawn: {error}").format(
                        name=path.name, error=self._problems[path]
                    )
                )
                continue
            trace = self._traces.get(path)
            if trace is None:
                continue
            if not trace.has_position:
                notes.append(
                    tr("{name} has no lap position, so it has no place on this axis.").format(
                        name=path.name
                    )
                )
            elif not trace.has_z:
                notes.append(tr("{name} has no height data.").format(name=path.name))
        return notes

    def _compose_status(self) -> str:
        if not self._selection_order:
            return ""
        if self._profile_x.size < 2:
            return "\n".join(self._lap_notes())
        track = self._track_of(self._anchor_path)
        if track and self._reading_terrain:
            env = track_to_environment(track) or ""
            return tr("Reading the terrain of {name}…").format(
                name=ENVIRONMENT_NAMES.get(env, track)
            )
        view = self._side_view
        return self._terrain_status(view) if view is not None else ""

    @staticmethod
    def _terrain_status(view: TrackSideView) -> str:
        """What keeps the terrain off the plot, when the user can put it right."""
        env = track_to_environment(view.track) or ""
        name = ENVIRONMENT_NAMES.get(env, view.track)
        if view.terrain is not None and view.terrain.has_terrain and view.mesh_path is not None:
            return ""
        if view.mesh_path is not None and view.mesh_error:
            return tr("Terrain off: {file} could not be read ({error}).").format(
                file=view.mesh_path, error=view.mesh_error
            )
        if view.mesh_path is not None:
            return tr("Terrain off: {file} has nothing along {track}.").format(
                file=view.mesh_path.name, track=view.track
            )
        if not view.searched:
            return tr("No mesh folder is available for {name}.").format(name=name)
        return tr(
            "Terrain off: no SMX mesh of {name} in {folder} (a separate download from "
            "lfs.net, see the manual)."
        ).format(name=name, folder=view.searched[0])


__all__ = [
    "BLIND_CREST_SIGHT_M",
    "MeshLookup",
    "PreparedMesh",
    "TrackElevationDock",
    "TrackSideView",
    "build_track_side_view",
    "find_mesh_for_track",
    "forget_meshes",
    "load_mesh",
    "smx_search_dirs",
    "surface_strip_rgba",
]
