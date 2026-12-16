"""Track-elevation dock: side view of the lap, height against lap position.

This dock is the side-on counterpart of :class:`TrackMapDock`. Where the
top-down view answers "where on the layout am I?", the elevation view
answers "how high am I and what does the terrain around me look like?".

What is drawn
-------------
* For every selected lap, its height ``pos_z`` against its **lap
  position**: the track ruler, 0 at the finish line (see
  :mod:`lfs_telemetry.telemetry.lap_position`). A lap that starts on the
  grid begins left of zero.
* For the track of the first selected lap, things that belong to the
  track and not to any lap. They are laid out along the track's own path
  (the bundled racing-line table), whose distance from the finish line is
  the same ruler:

  - orange triangles where the sight line along the path is shorter than
    :data:`BLIND_CREST_SIGHT_M` (a blind crest). The lap is a loop, so the
    look-ahead of the last stations continues past the finish line;
  - with an SMX mesh of the environment: a grey band, the lowest and
    highest terrain within 25 m of the path; a strip coloured by the
    commonest surface (asphalt, kerb, run-off, grass); and the banking of
    the road on the right-hand axis.

SMX meshes
----------
LFS does not install the meshes. They are a separate download for
programmers (seven environments, as they were in LFS 0.6H) that the user
unpacks into ``<LFS>/data/smx``. The dock looks there, in the LFS folder
set in the application (else the one found on the machine), and says in
its status line what it found: which mesh it is using, or that there is
none and where it looked.

What is recomputed when
-----------------------
What belongs to the track is computed once per track and mesh file, on a
worker thread when a mesh has to be read (a quarter of a second for
Blackwood, over a second for Westhill), and kept; the parsed mesh is kept
per file, so the configurations of one environment share it. Every item
of the plot is created once and then updated: a lap added to the
selection changes its own curve, the track items change with the track or
with the stretch of lap position the laps cover, and moving the cursor
moves one dot. :attr:`TrackElevationDock.stats` counts the rebuilds.

Signals consumed:

* ``laps_selected``  → rebuild the elevation traces.
* ``cursor_moved``   → move the cursor dot to where the first selected
  lap was at that cursor value: a lap position or a time, depending on
  the x-axis kind the signal bus holds. The plot itself always runs
  along lap position: it is a side view of the track.
* ``cursor_left``    → hide the cursor dot.
* ``x_axis_changed`` → the unit of the cursor changed; the dot is hidden
  until the next cursor value arrives in it.
"""

from __future__ import annotations

import logging
import threading
from collections import Counter, OrderedDict
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pyqtgraph as pg
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPen
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from ...telemetry import LapTelemetry
from ...telemetry.track import geom3d
from ...telemetry.track.loader import cached_track_geometry
from ...telemetry.track.overlay import track_to_environment
from ...telemetry.track.smx import SmxMesh, find_smx_for_track, parse_smx
from ...telemetry.track_map import LapTrace, lap_trace
from ..i18n import tr
from ..models import LapLoader
from ..signals import SignalBus
from ..theme import CURSOR_COLOR, MUTED_COLOR, TEXT_COLOR, trace_color
from ._background import BackgroundJobs
from ._plot_items import CursorDot

_LOG = logging.getLogger(__name__)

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

#: Names of the LFS environments, for messages (track names are not translated).
_ENVIRONMENT_NAMES = {
    "AS": "Aston",
    "AU": "Autocross",
    "BL": "Blackwood",
    "FE": "Fern Bay",
    "KY": "Kyoto Ring",
    "LA": "Layout Square",
    "RO": "Rockingham",
    "SO": "South City",
    "WE": "Westhill",
}


# ---------------------------------------------------------------------------
# Where the meshes are
# ---------------------------------------------------------------------------


def smx_search_dirs() -> list[Path]:
    """Folders that may hold the SMX meshes: ``<LFS>/data/smx``.

    The LFS folder set in the application first, then any install found on
    the machine (registry, usual locations). Empty when there is none.
    """
    from ...lfs_paths import autodetect_candidates

    return [lfs_dir / "data" / "smx" for lfs_dir in autodetect_candidates()]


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
    """Side-elevation view: lap position on X, altitude (m) on Y."""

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
        self._anchor_path: Path | None = None
        # Laps that were loaded but cannot be drawn, with the reason.
        self._problems: dict[Path, str] = {}
        # Lap curves: a pool of items, reused; ``_lines`` maps the laps on
        # screen to theirs.
        self._lap_items: list[pg.PlotDataItem] = []
        self._lap_item_content: list[tuple | None] = []
        self._lines: dict[Path, pg.PlotDataItem] = {}
        # Lap position covered by the laps on screen.
        self._lap_range: tuple[float, float] | None = None

        # What belongs to the track of the anchor lap. Computed once per
        # track and mesh file, then kept: it does not depend on the laps.
        self._side_view: TrackSideView | None = None
        self._side_views: OrderedDict[tuple, TrackSideView | None] = OrderedDict()
        self._wanted_view: tuple | None = None
        self._reading_terrain: str | None = None  # track being computed
        self._drawn_track_items: tuple | None = None
        self._fitted_for: object = None

        self._plot = pg.PlotWidget(self)
        self._plot.setBackground(None)
        self._plot.setMenuEnabled(False)
        self._plot.hideButtons()
        self._plot.showGrid(x=True, y=True, alpha=0.12)
        self._plot.getAxis("left").setLabel(tr("Z [m]"), color=TEXT_COLOR)
        self._plot.getAxis("bottom").setLabel(tr("lap position [m]"), color=TEXT_COLOR)
        for ax in ("left", "bottom"):
            axis = self._plot.getAxis(ax)
            axis.setTextPen(pg.mkPen(MUTED_COLOR))

        # Secondary right axis for banking (degrees), with its own
        # ViewBox X-linked to the main plot.
        self._banking_vb = pg.ViewBox()
        self._banking_vb.setMouseEnabled(x=False, y=False)
        self._plot.scene().addItem(self._banking_vb)
        self._banking_axis = pg.AxisItem("right")
        self._banking_axis.setLabel(tr("banking [deg]"), color=MUTED_COLOR)
        self._banking_axis.setTextPen(pg.mkPen(MUTED_COLOR))
        self._plot.plotItem.layout.addItem(self._banking_axis, 2, 3)
        self._banking_axis.linkToView(self._banking_vb)
        self._banking_vb.setXLink(self._plot.plotItem.vb)
        self._plot.plotItem.vb.sigResized.connect(self._sync_banking_vb)
        self._sync_banking_vb()

        # The track items, created once. The terrain band is two curves
        # and the fill between them (FillBetweenItem needs identical X).
        terrain_pen = pg.mkPen(QColor(150, 150, 150, 160), width=1.0, style=Qt.PenStyle.DotLine)
        self._env_lo = pg.PlotDataItem(pen=terrain_pen, connect="finite")
        self._env_hi = pg.PlotDataItem(pen=terrain_pen, connect="finite")
        self._band_fill = pg.FillBetweenItem(
            self._env_lo, self._env_hi, brush=pg.mkBrush(QColor(140, 140, 140, 60))
        )
        self._band_fill.setZValue(-10)
        self._strip = pg.ImageItem(axisOrder="row-major")
        self._strip.setZValue(-5)
        self._crest_marks = pg.ScatterPlotItem(
            size=7,
            symbol="t",
            brush=pg.mkBrush("#ffa040"),
            pen=pg.mkPen("#202830", width=0.8),
        )
        self._crest_marks.setZValue(15)
        for item in (self._env_lo, self._env_hi, self._band_fill, self._strip, self._crest_marks):
            item.hide()
            self._plot.addItem(item)
        self._banking_curve = pg.PlotDataItem(
            pen=pg.mkPen(QColor(120, 200, 255, 220), width=1.4),
            antialias=True,
            connect="finite",
            name="banking_deg",
        )
        self._banking_zero = pg.InfiniteLine(
            pos=0.0,
            angle=0,
            pen=pg.mkPen(QColor(120, 200, 255, 60), style=Qt.PenStyle.DashLine),
        )
        for item in (self._banking_curve, self._banking_zero):
            item.hide()
            self._banking_vb.addItem(item)

        # Cursor dot: moved, never rebuilt, and no part of the view's range.
        self._dot = CursorDot(CURSOR_COLOR)
        self._plot.getViewBox().addItem(self._dot, ignoreBounds=True)

        # What the dock found for this track, in words.
        self._status = QLabel(self)
        self._status.setWordWrap(True)
        self._status.setTextFormat(Qt.TextFormat.PlainText)
        self._status.setStyleSheet(f"color: {MUTED_COLOR}; font-size: 11px;")
        self._status.hide()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.addWidget(self._plot, 1)
        layout.addWidget(self._status)

        signals.laps_selected.connect(self._on_laps_selected)
        signals.cursor_moved.connect(self._on_cursor_moved)
        signals.cursor_left.connect(self._on_cursor_left)
        signals.x_axis_changed.connect(self._on_axis_changed)
        loader.lap_loaded.connect(self._on_lap_loaded)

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
                # Whatever is wrong with this file, the other laps are still drawn.
                _LOG.exception("elevation: %s cannot be drawn", path.name)
                self._traces.pop(path, None)
                self._problems[path] = str(exc) or type(exc).__name__
        self._refresh()

    def _on_laps_selected(self, paths: list[Path]) -> None:
        self._selection_order = [Path(p) for p in paths]
        wanted = set(self._selection_order)
        for store in (self._loaded, self._traces, self._problems):
            for p in [p for p in store if p not in wanted]:
                store.pop(p, None)
        self._refresh()

    @property
    def _axis_kind(self) -> str:
        """The x-axis kind in force: the signal bus holds it, not this dock."""
        return self._signals.x_axis_kind()

    def _on_cursor_moved(self, x: float) -> None:
        trace = self._traces.get(self._anchor_path) if self._anchor_path is not None else None
        if trace is None:
            self._dot.hide()
            return
        # ``x`` is a lap position or a time: the bus says which. Either
        # way the dot goes where the car was on the lap at that moment.
        t = trace.time_at(self._axis_kind, float(x))
        position = trace.position_at_time(t)
        z = trace.z_at_time(t)
        if not (np.isfinite(position) and np.isfinite(z)):
            self._dot.hide()
            return
        self._dot.move_to(position, z)

    def _on_cursor_left(self) -> None:
        self._dot.hide()

    def _on_axis_changed(self, _kind: str) -> None:
        # The last cursor value was in the other unit.
        self._dot.hide()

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

    def _refresh(self) -> None:
        """Bring the plot in line with the selection, changing only what differs."""
        self._sync_lap_lines()
        if self._selection_order and not any(p in self._loaded for p in self._selection_order):
            # A new selection whose laps are still being loaded: what the
            # plot shows of the track stays until the first of them arrives
            # (it is most often a lap of the same track).
            return
        self._sync_side_view()
        self._sync_track_items()
        self._update_status()
        self._fit_view()

    def _lap_item(self, slot: int) -> pg.PlotDataItem:
        """The curve item number ``slot``, created the first time it is needed."""
        while len(self._lap_items) <= slot:
            item = pg.PlotDataItem(antialias=True, skipFiniteCheck=True)
            item.hide()
            self._plot.addItem(item)
            self._lap_items.append(item)
            self._lap_item_content.append(None)
            self.stats["items_created"] += 1
        return self._lap_items[slot]

    def _sync_lap_lines(self) -> None:
        """One curve per selected lap that has a height profile; the first is the anchor."""
        shown: dict[Path, pg.PlotDataItem] = {}
        self._anchor_path = None
        lo = np.inf
        hi = -np.inf
        slot = 0
        for index, path in enumerate(self._selection_order):
            trace = self._traces.get(path)
            if trace is None:
                continue
            bounds = trace.position_range if trace.has_position and trace.has_z else None
            if bounds is None:
                continue
            item = self._lap_item(slot)
            before = self._lap_item_content[slot]
            if before is None or before[0] is not trace:
                position, z = trace.profile()
                if position.size < 2:
                    continue
                item.setData(position, z)
                self.stats["lap_lines"] += 1
            if before is None or before[1] != index:
                pen = QPen(pg.mkColor(trace_color(index)))
                pen.setWidthF(1.6)
                pen.setCosmetic(True)
                item.setPen(pen)
            self._lap_item_content[slot] = (trace, index)
            item.show()
            shown[path] = item
            lo = min(lo, bounds[0])
            hi = max(hi, bounds[1])
            if self._anchor_path is None:
                self._anchor_path = path
            slot += 1
        for extra in range(slot, len(self._lap_items)):
            if self._lap_item_content[extra] is not None:
                self._lap_items[extra].hide()
                self._lap_items[extra].setData([], [])
                self._lap_item_content[extra] = None
        self._lines = shown
        self._lap_range = (lo, hi) if shown else None
        if self._anchor_path is None:
            self._dot.hide()

    def _fit_view(self) -> None:
        """Fit the view when another track is shown; leave a zoom alone otherwise.

        An empty plot changes nothing: replacing the selection empties it
        for a moment, and the zoom must survive that.
        """
        if not self._lines:
            return
        subject = self._track_of(self._anchor_path) if self._anchor_path else None
        subject = subject or self._anchor_path
        if subject == self._fitted_for:
            return
        self._fitted_for = subject
        # The view then follows its content until the user zooms or pans.
        self._plot.getViewBox().enableAutoRange()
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

        Looked up by track, mesh file and its date, so a mesh unpacked (or
        an LFS folder set) while the application runs is picked up the
        next time the selection changes. A view that needs a mesh read is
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
            self._sync_track_items()
            self._update_status()

    def _sync_track_items(self) -> None:
        """Lay the track items under the laps; nothing to do while nothing changed."""
        view = self._side_view
        anchor = self._traces.get(self._anchor_path) if self._anchor_path is not None else None
        before = self._drawn_track_items
        same_track = before is not None and before[0] is view and before[1] == self._lap_range
        if same_track and before is not None and before[2] is anchor:
            return
        self._drawn_track_items = (view, self._lap_range, anchor)
        self._lay_out_track_items(view, anchor, terrain_too=not same_track)
        # Showing or hiding an item does not tell the view its content
        # changed; this does, and only acts while the user has not zoomed.
        self._plot.getViewBox().updateAutoRange()

    def _lay_out_track_items(
        self, view: TrackSideView | None, anchor: LapTrace | None, *, terrain_too: bool
    ) -> None:
        """Place the crest markers (they ride on the anchor lap) and, with
        ``terrain_too``, the band, the strip and the banking (they do not)."""
        if view is None or self._lap_range is None:
            self._hide_track_items()
            return
        placed = view.stations_over(*self._lap_range)
        if placed.shape[0] < 2:
            self._hide_track_items()
            return
        x = placed[:, 0]
        rows = placed[:, 1].astype(np.intp)
        self._place_blind_crests(view, x, rows, anchor)
        if not terrain_too:
            return
        self.stats["track_items"] += 1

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
        self._place_surface_strip(x, z_lo, z_hi, terrain.surface[rows])

        # Banking trace on the secondary right axis (degrees).
        banking_deg = np.rad2deg(terrain.banking_rad[rows])
        finite = banking_deg[np.isfinite(banking_deg)]
        if finite.size:
            self._banking_curve.setData(x, banking_deg)
            self._banking_curve.show()
            self._banking_zero.show()
            bmax = max(float(np.abs(finite).max()), 2.0)
            self._banking_vb.setYRange(-bmax * 1.2, bmax * 1.2, padding=0)
        else:
            self._banking_curve.hide()
            self._banking_zero.hide()

    def _place_blind_crests(
        self, view: TrackSideView, x: np.ndarray, rows: np.ndarray, anchor: LapTrace | None
    ) -> None:
        """Orange triangles on the anchor lap where the path hides the road ahead."""
        sight = view.visibility_m[rows]
        blind = (sight < BLIND_CREST_SIGHT_M) & (sight > 0.0)
        position, z = anchor.profile() if anchor is not None else (np.empty(0), np.empty(0))
        if not blind.any() or position.size < 2:
            self._crest_marks.hide()
            return
        # The markers ride on the lap's own curve; a station the lap did
        # not reach has no marker.
        on_lap = np.interp(x[blind], position, z, left=np.nan, right=np.nan)
        shown = np.isfinite(on_lap)
        if not shown.any():
            self._crest_marks.hide()
            return
        self._crest_marks.setData(x=x[blind][shown], y=on_lap[shown])
        self._crest_marks.show()

    def _place_surface_strip(
        self,
        x: np.ndarray,
        z_lo: np.ndarray,
        z_hi: np.ndarray,
        surface: np.ndarray,
    ) -> None:
        """Render a thin RGBA strip of the predominant surface class."""
        finite = np.isfinite(z_lo) & np.isfinite(z_hi)
        x0 = float(x[0])
        x1 = float(x[-1])
        if not finite.any() or x1 <= x0:
            self._strip.hide()
            return
        z_min = float(z_lo[finite].min())
        z_max = float(z_hi[finite].max())
        z_range = max(z_max - z_min, 1.0)
        strip_h = 0.06 * z_range
        y0 = z_min - 0.10 * z_range
        # The stations are not evenly spaced and an image's pixels are:
        # give every pixel the class of the station nearest to it.
        n_px = int(np.clip(round((x1 - x0) / 2.0), 2, 4000))
        centres = x0 + (np.arange(n_px) + 0.5) * (x1 - x0) / n_px
        after = np.clip(np.searchsorted(x, centres), 1, x.size - 1)
        nearest = np.where(centres - x[after - 1] <= x[after] - centres, after - 1, after)
        self._strip.setImage(surface_strip_rgba(surface[nearest]), autoLevels=False)
        # ImageItem origin = (0, 0) in image space; map to data coords.
        self._strip.setRect(QRectF(x0, y0, x1 - x0, strip_h))
        self._strip.show()

    def _hide_terrain_items(self) -> None:
        for item in (
            self._env_lo,
            self._env_hi,
            self._band_fill,
            self._strip,
            self._banking_curve,
            self._banking_zero,
        ):
            item.hide()

    def _hide_track_items(self) -> None:
        self._hide_terrain_items()
        self._crest_marks.hide()

    # The items as "what is on the plot": ``None`` when not shown.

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
    # Status line
    # ------------------------------------------------------------------

    def status_text(self) -> str:
        """What the dock is showing, or why it is not: the text of the status line."""
        return self._status.text()

    def _update_status(self) -> None:
        text = self._compose_status()
        self._status.setText(text)
        self._status.setVisible(bool(text))

    def _compose_status(self) -> str:
        if not self._selection_order:
            return ""
        lines: list[str] = []
        for path in self._selection_order:
            if path in self._problems:
                lines.append(
                    tr("{name} cannot be drawn: {error}").format(
                        name=path.name, error=self._problems[path]
                    )
                )
                continue
            trace = self._traces.get(path)
            if trace is not None and path not in self._lines:
                if not trace.has_position:
                    lines.append(
                        tr("{name} has no lap position, so it has no place on this axis.").format(
                            name=path.name
                        )
                    )
                else:
                    lines.append(tr("{name} has no height data.").format(name=path.name))
        if self._anchor_path is None:
            return "\n".join(lines)
        if self._blind_apex_item is not None:
            lines.append(
                tr(
                    "Orange triangles: blind crests (less than {metres} m of road in sight)."
                ).format(metres=round(BLIND_CREST_SIGHT_M))
            )
        track = self._track_of(self._anchor_path)
        view = self._side_view
        if not track:
            lines.append(tr("The capture does not say which track it is: only the laps are drawn."))
        elif self._reading_terrain:
            env = track_to_environment(track) or ""
            lines.append(
                tr("Reading the terrain of {name}…").format(name=_ENVIRONMENT_NAMES.get(env, track))
            )
        elif view is None:
            lines.append(
                tr("No track geometry for {track}: only the laps are drawn.").format(track=track)
            )
        else:
            lines.append(self._terrain_status(view))
        return "\n".join(lines)

    @staticmethod
    def _terrain_status(view: TrackSideView) -> str:
        env = track_to_environment(view.track) or ""
        name = _ENVIRONMENT_NAMES.get(env, view.track)
        if view.terrain is not None and view.terrain.has_terrain and view.mesh_path is not None:
            return tr("Terrain, surface and banking from {file}.").format(file=view.mesh_path.name)
        if view.mesh_path is not None and view.mesh_error:
            return tr("Terrain off: {file} could not be read ({error}).").format(
                file=view.mesh_path, error=view.mesh_error
            )
        if view.mesh_path is not None:
            return tr("Terrain off: {file} has nothing along {track}.").format(
                file=view.mesh_path.name, track=view.track
            )
        if not view.searched:
            return tr(
                "Terrain off: no LFS folder is set (Tools → Configure LFS…), so the "
                "SMX mesh of {name} cannot be looked for."
            ).format(name=name)
        return tr(
            "Terrain off: no SMX mesh of {name} in {folder}. LFS does not install "
            "these files: they are a separate download (lfs.net, Programmer, SMX "
            "meshes) to unpack into that folder."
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
