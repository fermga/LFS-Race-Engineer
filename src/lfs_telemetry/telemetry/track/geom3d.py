"""What the ground does along a track: the terrain of a mesh and the sight lines.

The table of a track gives its path. A parsed SMX mesh adds the ground
around it, and :func:`terrain_profile` reads three things off both, station
by station: the lowest and highest ground near the road, the commonest
surface (:func:`classify_surface` tells them by the colour of the vertices)
and the banking (positive = the road rises to the right).
:func:`apex_visibility_distance` says how far the driver sees over the
crests, round the lap on a closed path. It needs no mesh.

The road of the official meshes is made of large triangles with vertices only
at their corners, so what lies under a point is asked of the triangles
(:class:`RoadSurface`). Anything measured on the vertices alone was wrong: a
line fitted to the grey ones across the road takes walls for asphalt (up to
85 degrees of banking), and a search for the first one off the road finds a
width of 1.0 to 2.5 m on tracks 12 to 21 m wide.

numpy and scipy. No Qt, no pandas.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .smx import SmxMesh

__all__ = [
    "SURFACE_CLASSES",
    "SURFACE_INDEX",
    "RoadSurface",
    "TerrainProfile",
    "apex_visibility_distance",
    "classify_surface",
    "terrain_profile",
]

# ---------------------------------------------------------------------------
# Surface classification
# ---------------------------------------------------------------------------

SURFACE_CLASSES: tuple[str, ...] = (
    "asphalt",
    "kerb",
    "runoff",
    "grass",
    "other",
)
SURFACE_INDEX: dict[str, int] = {name: i for i, name in enumerate(SURFACE_CLASSES)}


def classify_surface(mesh: SmxMesh) -> np.ndarray:
    """Classify every SMX vertex by surface type from its RGB colour.

    Returns ``np.ndarray`` of shape ``(V,)`` and dtype ``uint8`` with
    indices into :data:`SURFACE_CLASSES`.

    One palette, on the real red / green / blue channels
    (:attr:`SmxMesh.colors` is R, G, B, A). The vertex colours of the
    official meshes are muted, lit textures, not flat paint, so the rules
    work on *differences* between channels:

    * ``asphalt`` — grey: the three channels within 20 of each other, and
      not bright enough to be paint. Vertices inside the drivable corridor
      of the PTH have a median spread of 1 to 9 on the seven official
      meshes.
    * ``kerb`` — clearly red (red at least 40 above green and blue), or
      near-white (every channel at 200 or more: painted kerbs and lines).
    * ``grass`` — green dominant, or "olive": blue at least 15 below both
      red and green with green not below red. That is what the verges of
      the official meshes look like (around ``(112, 121, 96)``); a pure
      "green above red" test misses them.
    * ``runoff`` — sand and gravel: blue at least 15 below red and green,
      red above green, and light.
    * ``other`` — everything else (blue-ish, dark mixed colours ...).

    Before the byte order of the colours was fixed (see
    :mod:`~lfs_telemetry.telemetry.track.smx`) this function had a second
    rule set for "real" meshes, keyed on the opacity byte it took for
    blue; with red and green swapped it called green vertices kerb and
    red ones grass, and it never looked at the real blue channel.
    """
    if mesh.colors.size == 0:
        return np.empty(0, dtype=np.uint8)
    rgb = mesh.colors[:, :3].astype(np.int16)  # drop alpha
    r = rgb[:, 0]
    g = rgb[:, 1]
    b = rgb[:, 2]
    out = np.full(rgb.shape[0], SURFACE_INDEX["other"], dtype=np.uint8)

    cmax = np.maximum(np.maximum(r, g), b)
    cmin = np.minimum(np.minimum(r, g), b)
    warm = np.minimum(r, g) - b  # how far blue sits below red and green

    white = cmin >= 200
    red_kerb = ((r - np.maximum(g, b)) >= 40) & (r >= 120)
    green = ((g - np.maximum(r, b)) >= 15) & (g >= 80)
    olive = (warm >= 15) & (g >= r)
    sandy = (warm >= 15) & (r > g) & (cmax >= 140)
    grey = ((cmax - cmin) <= 20) & ~white

    out[grey] = SURFACE_INDEX["asphalt"]
    out[sandy & ~grey] = SURFACE_INDEX["runoff"]
    out[(green | olive) & ~grey] = SURFACE_INDEX["grass"]
    out[red_kerb | white] = SURFACE_INDEX["kerb"]
    return out


# ---------------------------------------------------------------------------
# The stations of a path
# ---------------------------------------------------------------------------


def _centreline_tangents(centreline_xy: np.ndarray) -> np.ndarray:
    """Return unit tangents per centreline node by central difference."""
    n = centreline_xy.shape[0]
    if n < 2:
        return np.zeros((n, 2))
    t = np.empty_like(centreline_xy)
    t[1:-1] = centreline_xy[2:] - centreline_xy[:-2]
    t[0] = centreline_xy[1] - centreline_xy[0]
    t[-1] = centreline_xy[-1] - centreline_xy[-2]
    norm = np.linalg.norm(t, axis=1, keepdims=True)
    norm[norm < 1e-9] = 1.0
    return t / norm


def _nearest_station_index(
    centreline_xy: np.ndarray,
    points_xy: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    """Return ``(idx, dist)`` of the nearest centreline node per point."""
    from scipy.spatial import cKDTree

    tree = cKDTree(centreline_xy)
    dist, idx = tree.query(points_xy, k=1)
    return idx.astype(np.int64), dist


# ---------------------------------------------------------------------------
# Apex visibility distance (1D, centreline-only)
# ---------------------------------------------------------------------------


def apex_visibility_distance(
    s: np.ndarray,
    z: np.ndarray,
    *,
    eye_height_m: float = 1.0,
    look_height_m: float = 0.5,
    max_lookahead_m: float = 800.0,
    closed: bool = False,
    lap_length_m: float | None = None,
) -> np.ndarray:
    """Return the line-of-sight distance from each station to the next crest.

    Models the driver's eye at ``z[i] + eye_height_m`` looking at a
    target at ``z[j] + look_height_m``. The straight line between them
    must clear every intermediate Z by ``>= 0`` (i.e. no point pokes
    above the chord). The visibility distance is the distance to the last
    station seen before the first one that is hidden, capped at
    ``max_lookahead_m``. ``s`` must be increasing.

    The end of the data is not a crest:

    * with ``closed`` (and ``lap_length_m``, the length of the lap with
      its closing segment) the look-ahead continues round the lap;
    * on an open path, a station that sees every station up to the last
      one gets ``max_lookahead_m``: nothing hides the rest of the known
      road. (It used to get the shrinking distance to the last station,
      which flagged the last metres of every lap as a blind crest.)

    The slope from the eye to each station ahead is compared with the
    steepest slope met so far, which is O(N·k) for ``k`` stations within
    the look-ahead and vectorised over the stations.
    """
    s = np.asarray(s, dtype=float)
    z = np.asarray(z, dtype=float)
    n = s.shape[0]
    out = np.zeros(n)
    if n < 2 or z.shape[0] != n:
        return out
    wrap = (
        bool(closed) and lap_length_m is not None and n >= 3 and lap_length_m > float(s[-1] - s[0])
    )
    if wrap:
        assert lap_length_m is not None
        s_ext = np.concatenate([s, s + float(lap_length_m)])
        z_ext = np.concatenate([z, z])
        last_allowed = np.arange(n) + (n - 1)  # never look a whole lap ahead
    else:
        s_ext, z_ext = s, z
        last_allowed = np.full(n, n - 1)
    # Last station within the look-ahead of each station.
    in_reach = np.searchsorted(s_ext, s + max_lookahead_m, side="right") - 1
    ahead = np.minimum(in_reach, last_allowed) - np.arange(n)
    k_max = int(ahead.max())
    if k_max <= 0:
        return out
    offsets = np.arange(1, k_max + 1)
    eye = z + eye_height_m
    # Keep the (stations x look-ahead) work arrays to a few MB.
    rows_per_block = max(1, 2_000_000 // k_max)
    for i0 in range(0, n, rows_per_block):
        i1 = min(i0 + rows_per_block, n)
        rows = np.arange(i0, i1)
        valid = offsets[None, :] <= ahead[rows, None]
        j = np.minimum(rows[:, None] + offsets[None, :], s_ext.shape[0] - 1)
        ds = np.maximum(s_ext[j] - s[rows, None], 1e-9)
        rise = z_ext[j] - eye[rows, None]
        with np.errstate(invalid="ignore"):
            surface = rise / ds  # slope from the eye to the road at each station ahead
            target = (rise + look_height_m) / ds  # ... and to the target above it
            # A station without a height hides nothing.
            surface = np.where(valid & np.isfinite(surface), surface, -np.inf)
            steepest = np.maximum.accumulate(surface, axis=1)
            # Only the stations strictly between the eye and the target can hide it.
            between = np.concatenate([np.full((i1 - i0, 1), -np.inf), steepest[:, :-1]], axis=1)
            seen = valid & ~(between > target)
        all_seen = seen.all(axis=1)
        n_seen = np.where(all_seen, k_max, np.argmin(seen, axis=1))
        dist = np.where(n_seen > 0, ds[np.arange(i1 - i0), np.maximum(n_seen - 1, 0)], 0.0)
        if not wrap:
            # Saw everything up to the last station, with look-ahead to spare.
            to_end = (n - 1) - rows
            open_end = (
                (n_seen >= to_end) & (to_end == ahead[rows]) & (s[-1] - s[rows] < max_lookahead_m)
            )
            dist = np.where(open_end, max_lookahead_m, dist)
        out[i0:i1] = dist
    return out


# ---------------------------------------------------------------------------
# The road surface as triangles
# ---------------------------------------------------------------------------

#: A triangle is taken for the road under a point when its height there is
#: within ``allowance + cross_slope * |lateral offset|`` of the road height
#: expected from the path. 0.45 is a 24 degree bank; the steepest one in
#: the official meshes, the Kyoto oval, is 17 degrees.
_ROAD_HEIGHT_ALLOWANCE_M = 1.5
_ROAD_MAX_CROSS_SLOPE = 0.45


class RoadSurface:
    """The road triangles of a mesh, indexed to answer "what is under this point?".

    Only the triangles whose three vertices are of the ``surfaces``
    classes are kept. Unlike the vertex cloud, a triangle says what the
    surface does between its corners, which matters on the official
    meshes: their road is made of triangles many metres across.

    Build it once per mesh; :meth:`plane_under` can then be asked for any
    number of points.
    """

    def __init__(
        self,
        mesh: SmxMesh,
        classes: np.ndarray | None = None,
        *,
        surfaces: tuple[str, ...] = ("asphalt",),
    ) -> None:
        from scipy.spatial import cKDTree

        if classes is None:
            classes = classify_surface(mesh)
        wanted = np.isin(classes, [SURFACE_INDEX[name] for name in surfaces])
        tri = mesh.triangles
        if tri.size and wanted.size:
            tri = tri[wanted[tri].all(axis=1)]
        else:
            tri = np.empty((0, 3), dtype=np.int64)
        corners = mesh.vertices[tri] if tri.size else np.empty((0, 3, 3))
        # A triangle seen edge-on from above (a wall) covers no ground.
        edge1 = corners[:, 1] - corners[:, 0]
        edge2 = corners[:, 2] - corners[:, 0]
        normal = np.cross(edge1, edge2)
        flat = np.abs(normal[:, 2]) > 1e-9
        self._corners = corners[flat]
        self._normal = normal[flat]
        xy = self._corners[:, :, :2]
        centroid = xy.mean(axis=1) if xy.size else np.empty((0, 2))
        radius = (
            np.linalg.norm(xy - centroid[:, None, :], axis=2).max(axis=1)
            if xy.size
            else np.empty(0)
        )
        # The tree finds a triangle by its centroid, so the search radius
        # must cover the largest triangle; a handful of huge ones would
        # make every search slow, so those are checked for every point.
        self._reach = float(np.percentile(radius, 99.0)) if radius.size else 0.0
        self._huge = np.flatnonzero(radius > self._reach)
        self._tree = cKDTree(centroid) if centroid.shape[0] else None

    @property
    def num_triangles(self) -> int:
        return int(self._corners.shape[0])

    def plane_under(
        self,
        xy: np.ndarray,
        z_ref: np.ndarray,
        z_tolerance_m: np.ndarray | float,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Height and normal of the road triangle under each point.

        ``xy`` is ``(M, 2)``. Where several triangles lie over one another
        (a bridge, an underpass) the one whose height at the point is
        nearest to ``z_ref`` is taken, and none at all when that is further
        than ``z_tolerance_m``. Returns ``(z, normal)`` of shapes ``(M,)``
        and ``(M, 3)``, NaN where no road triangle is under the point.
        """
        points = np.asarray(xy, dtype=float).reshape(-1, 2)
        m = points.shape[0]
        z_out = np.full(m, np.nan)
        n_out = np.full((m, 3), np.nan)
        ref = np.broadcast_to(np.asarray(z_ref, dtype=float), (m,))
        tol = np.broadcast_to(np.asarray(z_tolerance_m, dtype=float), (m,))
        usable = np.flatnonzero(np.isfinite(points).all(axis=1) & np.isfinite(ref))
        if self._tree is None or usable.size == 0:
            return z_out, n_out
        # A few hundred points at a time keeps the work arrays small.
        for start in range(0, usable.size, 256):
            rows = usable[start : start + 256]
            hits = self._tree.query_ball_point(points[rows], self._reach)
            counts = np.fromiter((len(h) for h in hits), dtype=np.int64, count=rows.size)
            near = np.fromiter(
                (t for h in hits for t in h), dtype=np.int64, count=int(counts.sum())
            )
            owner = np.repeat(np.arange(rows.size), counts)
            if self._huge.size:
                near = np.concatenate((near, np.tile(self._huge, rows.size)))
                owner = np.concatenate((owner, np.repeat(np.arange(rows.size), self._huge.size)))
            if near.size == 0:
                continue
            a = self._corners[near, 0]
            v0 = self._corners[near, 1] - a
            v1 = self._corners[near, 2] - a
            v2 = points[rows][owner] - a[:, :2]
            d00 = v0[:, 0] * v0[:, 0] + v0[:, 1] * v0[:, 1]
            d01 = v0[:, 0] * v1[:, 0] + v0[:, 1] * v1[:, 1]
            d11 = v1[:, 0] * v1[:, 0] + v1[:, 1] * v1[:, 1]
            d20 = v2[:, 0] * v0[:, 0] + v2[:, 1] * v0[:, 1]
            d21 = v2[:, 0] * v1[:, 0] + v2[:, 1] * v1[:, 1]
            det = d00 * d11 - d01 * d01
            det = np.where(np.abs(det) > 1e-12, det, np.nan)
            u = (d11 * d20 - d01 * d21) / det
            w = (d00 * d21 - d01 * d20) / det
            with np.errstate(invalid="ignore"):
                inside = (u >= -1e-9) & (w >= -1e-9) & (u + w <= 1.0 + 1e-9)
            if not inside.any():
                continue
            near, owner, u, w = near[inside], owner[inside], u[inside], w[inside]
            height = a[inside, 2] + u * v0[inside, 2] + w * v1[inside, 2]
            off = np.abs(height - ref[rows][owner])
            # Per point: the triangle nearest in height to the reference.
            order = np.lexsort((off, owner))
            first = np.concatenate(([True], owner[order][1:] != owner[order][:-1]))
            best = order[first]
            ok = off[best] <= tol[rows][owner[best]]
            target = rows[owner[best][ok]]
            z_out[target] = height[best][ok]
            n_out[target] = self._normal[near[best][ok]]
        return z_out, n_out


# ---------------------------------------------------------------------------
# Terrain along a path (what the Studio elevation dock draws)
# ---------------------------------------------------------------------------


def _road_banking(
    centre: np.ndarray,
    road: RoadSurface,
    road_datum_m: float,
    probe_offsets_m: tuple[float, ...] = (-3.0, 0.0, 3.0),
) -> np.ndarray:
    """Banking angle (rad) per station, from the road triangles under the path.

    At each station the road surface is probed at ``probe_offsets_m``
    across the track (metres, positive to the right). The triangle under
    each probe gives the slope of the road in the cross direction there;
    the banking of the station is the median of the probes that found
    road. Positive = the surface rises toward the right.

    ``road_datum_m`` is the height of the asphalt relative to the path. The
    heights of the path say which level is the road where a bridge or an
    underpass puts two over one another. Stations with no road triangle
    under any probe, or without a height, are NaN.

    Measured on the seven official meshes: a value at 97 to 100 % of the
    stations, never more than 6.3 degrees on the six road circuits tried,
    and 17.3 degrees at most on the Kyoto oval, which is banked.
    """
    out = np.full(centre.shape[0], np.nan)
    if road.num_triangles == 0 or not np.isfinite(road_datum_m):
        return out
    tangents = _centreline_tangents(centre[:, :2])
    right = np.column_stack((tangents[:, 1], -tangents[:, 0]))
    slopes = np.full((centre.shape[0], len(probe_offsets_m)), np.nan)
    for k, offset in enumerate(probe_offsets_m):
        tolerance = _ROAD_HEIGHT_ALLOWANCE_M + _ROAD_MAX_CROSS_SLOPE * abs(offset)
        _z, normal = road.plane_under(
            centre[:, :2] + right * offset, centre[:, 2] + road_datum_m, tolerance
        )
        # Slope of the plane along the cross direction: -(n . right) / n_z.
        with np.errstate(invalid="ignore", divide="ignore"):
            slopes[:, k] = -(normal[:, 0] * right[:, 0] + normal[:, 1] * right[:, 1]) / normal[:, 2]
    found = np.isfinite(slopes).any(axis=1)
    out[found] = np.arctan(np.nanmedian(slopes[found], axis=1))
    return out


@dataclass(slots=True, frozen=True)
class TerrainProfile:
    """What a mesh shows around a path, station by station.

    Built by :func:`terrain_profile`. Every array has one value per
    station of the path it was computed for; it depends on the path and
    the mesh only, never on a lap.
    """

    s_m: np.ndarray  # (N,) position of each station along the path
    z_lo_m: np.ndarray  # (N,) lowest mesh vertex near the station; NaN = none
    z_hi_m: np.ndarray  # (N,) highest
    surface: np.ndarray  # (N,) int16 index into SURFACE_CLASSES; -1 = no vertex near
    banking_rad: np.ndarray  # (N,) cross slope of the road, + = rising to the right
    #: Median height of the mesh relative to the path; NaN when unknown. The
    #: path of LFS 0.8 runs 0.5 m above the official meshes of Blackwood,
    #: Kyoto and Westhill and 2.5 m above those of the other four.
    height_datum_m: float = float("nan")

    @property
    def has_terrain(self) -> bool:
        """The mesh has something near at least one station."""
        return bool(np.isfinite(self.z_lo_m).any())


def terrain_profile(
    centreline_xyz: np.ndarray,
    s: np.ndarray,
    mesh: SmxMesh,
    classes: np.ndarray | None = None,
    *,
    road: RoadSurface | None = None,
    band_half_width_m: float = 25.0,
    surface_half_width_m: float = 15.0,
) -> TerrainProfile:
    """Terrain band, commonest surface and banking along a path.

    ``centreline_xyz`` are the ``(N, 3)`` stations of the path (the nodes
    of a track) and ``s`` their positions along it.

    * the **band** is the lowest and highest mesh vertex among those
      nearest to each station, within ``band_half_width_m``: the
      silhouette of whatever is around the road there;
    * the **surface** is the commonest surface class within
      ``surface_half_width_m``;
    * the **banking** is the cross slope of the road triangles under the
      path.

    ``classes`` and ``road`` are the :func:`classify_surface` result and
    the :class:`RoadSurface` of the mesh, when the caller keeps them.

    No height is left out of the band. It is meant to show everything
    around the road, banks and bridges included, and on the official meshes
    no window keeps the banks while leaving out the other levels: the terrain within 25 m rises up to 13 m above and drops 10 m
    below the path at Fern Bay, more than the 5.5 m and 8.6 m at which
    roads pass under the track at Westhill and Kyoto. The banking takes the
    triangle nearest in height to the path.
    """
    centre = np.asarray(centreline_xyz, dtype=float)
    stations = np.asarray(s, dtype=float)
    if centre.ndim != 2 or centre.shape[1] < 3 or centre.shape[0] != stations.shape[0]:
        raise ValueError("centreline_xyz must be (N, 3) with one position s per station")
    n = stations.shape[0]
    if classes is None:
        classes = classify_surface(mesh)
    empty = TerrainProfile(
        s_m=stations,
        z_lo_m=np.full(n, np.nan),
        z_hi_m=np.full(n, np.nan),
        surface=np.full(n, -1, dtype=np.int16),
        banking_rad=np.full(n, np.nan),
    )
    vertices = mesh.vertices
    if n == 0 or vertices.shape[0] == 0 or not np.isfinite(centre[:, :2]).all():
        return empty

    # One search gives the station nearest to every vertex; the band, the
    # surface and the height datum are all read off it.
    station, distance = _nearest_station_index(centre[:, :2], vertices[:, :2])
    vertex_z = vertices[:, 2]

    in_band = distance <= band_half_width_m
    lowest = np.full(n, np.inf)
    highest = np.full(n, -np.inf)
    np.minimum.at(lowest, station[in_band], vertex_z[in_band])
    np.maximum.at(highest, station[in_band], vertex_z[in_band])
    touched = np.isfinite(lowest)
    z_lo = np.where(touched, lowest, np.nan)
    z_hi = np.where(touched, highest, np.nan)

    near = distance <= surface_half_width_m
    counts = np.zeros((n, len(SURFACE_CLASSES)), dtype=np.int64)
    np.add.at(counts, (station[near], classes[near].astype(np.int64)), 1)
    surface = np.full(n, -1, dtype=np.int16)
    seen = counts.sum(axis=1) > 0
    surface[seen] = counts[seen].argmax(axis=1).astype(np.int16)

    # Height of the mesh, and of its asphalt, relative to the path: from
    # the vertices within 3 m of it in plan.
    above_path = vertex_z - centre[station, 2]
    beside = (distance <= 3.0) & np.isfinite(above_path)
    datum = float(np.median(above_path[beside])) if beside.any() else float("nan")
    on_road = beside & (classes == SURFACE_INDEX["asphalt"])
    road_datum = float(np.median(above_path[on_road])) if on_road.any() else float("nan")

    return TerrainProfile(
        s_m=stations,
        z_lo_m=z_lo,
        z_hi_m=z_hi,
        surface=surface,
        banking_rad=_road_banking(centre, road or RoadSurface(mesh, classes), road_datum),
        height_datum_m=datum,
    )
