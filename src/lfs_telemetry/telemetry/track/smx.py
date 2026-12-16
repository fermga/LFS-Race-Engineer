"""Parser for LFS SMX (Simple Mesh eXport) files.

LFS itself does not ship these files: its ``data/smx`` folder holds only
``.pth`` and ``.pin`` files. The meshes are a separate download for
programmers ("S2 version SMX meshes", ``LFS_SMX_6H.zip`` on
https://www.lfs.net/programmer/lfs_file_formats), last updated for LFS
0.6H: seven environments (no Rockingham, no Layout Square) as they were
between 2005 and 2015. Everything built on a mesh is therefore optional,
and a mesh may be older than the track it is laid over.

The format below follows the ``SMX.txt`` in that archive ("Simple Mesh
Export VERSION 0"):

  X, Y, Z fixed-point: ``1 m == 65536`` (Q16.16, signed int32).
  Vertex colours: "4 bytes - Opacity, R, G, B".

Byte order of the vertex colour
-------------------------------
The colour is the fourth ``int`` of a point block, i.e. one 32-bit value
``0xAARRGGBB`` stored lowest byte first like every other ``int`` of the
format. On disk the four bytes are therefore **B, G, R, A**, not the
A, R, G, B that a left-to-right reading of the note suggests (and that
this parser used until it was noticed that its "blue" was always 255).

This was checked against the seven meshes of ``LFS_SMX_6H.zip``: the
fourth byte is 255 in every one of their 1,739,338 vertices (it is the
opacity), and with the third byte read as red the surroundings come out
in warm tones with red kerbs (strongly "third-byte" vertices outnumber
strongly "first-byte" ones 21,805 to 395); the other way round grass
would be cyan and the kerbs blue. It has not been checked against a mesh
of any later LFS version, because none is published.

:attr:`SmxMesh.colors` holds the colours in the usual **R, G, B, A**
order.

  HEADER  (64 B)
    0   6 B  ASCII  ``LFSSMX``           — magic; reject if mismatch.
    6   1 B  game version                — informational.
    7   1 B  game revision               — informational.
    8   1 B  SMX version (must be 0)     — reject if higher.
    9   1 B  dimensions (must be 3)      — reject if != 3.
    10  1 B  resolution (0 high, 1 low)  — informational.
    11  1 B  vertex colours (must be 1)  — reject if 0.
    12  4 B  reserved (zeros).
    16 32 B  track text label.
    48  1 B  ground colour R.
    49  1 B  ground colour G.
    50  1 B  ground colour B.
    51  9 B  reserved.
    60  4 B  int32 — number of objects (N).

  OBJECT BLOCK header (24 B), repeated N times:
    0   4 B  int32  centre X (Q16.16).
    4   4 B  int32  centre Y.
    8   4 B  int32  centre Z.
    12  4 B  int32  radius (Q16.16).
    16  4 B  int32  num_points (P).
    20  4 B  int32  num_tris   (T).
    .. P × 16 B  point blocks  (X, Y, Z, colour: B, G, R, A on disk).
    .. T ×  8 B  triangle blocks (a, b, c, _pad — uint16 each).

  FOOTER (after every object):
    0   4 B  int32  num_cp_objects (M).
    4   M × 4 B  int32  object indices of checkpoint objects.

The parser itself is stdlib + numpy only (no Qt); the sampling helpers
further down use scipy.

Coordinate convention: world frame matches OutSim (X = east, Y = north,
Z = up), in metres after the Q16.16 divide.
"""

from __future__ import annotations

import struct
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

__all__ = [
    "DEFAULT_SMX_DIR",
    "SmxMesh",
    "SmxObject",
    "cross_section_at",
    "cross_section_of_vertices",
    "elevation_envelope",
    "estimate_height_datum",
    "find_smx_for_track",
    "list_smx_files",
    "parse_smx",
    "vertices_near_stations",
]

SMX_MAGIC = b"LFSSMX"
HEADER_BYTES = 64
OBJECT_HEADER_BYTES = 24
POINT_BYTES = 16
TRI_BYTES = 8
FIXED_POINT_DIVISOR = 65536.0  # Q16.16 — 1 m == 65536

# Numpy dtypes for bulk-decoding point and triangle blocks. Little-endian.
_POINT_DTYPE = np.dtype(
    [
        ("x", "<i4"),
        ("y", "<i4"),
        ("z", "<i4"),
        # One int 0xAARRGGBB, lowest byte first.
        ("b", "u1"),
        ("g", "u1"),
        ("r", "u1"),
        ("a", "u1"),
    ]
)
_TRI_DTYPE = np.dtype(
    [
        ("a", "<u2"),
        ("b", "<u2"),
        ("c", "<u2"),
        ("pad", "<u2"),
    ]
)

# Default SMX directory: where a user would unpack the SMX download, next
# to the PTH files of the LFS install. Tests and dev tools pass an
# explicit ``smx_dir`` when they need to point elsewhere.
DEFAULT_SMX_DIR = Path(r"C:\LFS\data\smx")


@dataclass(slots=True, frozen=True)
class SmxObject:
    """One object block from the SMX file.

    Each object has its own local vertex/triangle pool, but for ease of
    consumption :class:`SmxMesh` concatenates them and remembers each
    object's slice via ``vertex_start / vertex_end / tri_start / tri_end``.
    """

    index: int  # 0-based object index within the file
    centre: np.ndarray  # shape (3,) — x, y, z (m)
    radius_m: float
    vertex_start: int  # first vertex index in SmxMesh.vertices
    vertex_end: int  # exclusive
    tri_start: int  # first triangle index in SmxMesh.triangles
    tri_end: int  # exclusive

    @property
    def num_points(self) -> int:
        return self.vertex_end - self.vertex_start

    @property
    def num_triangles(self) -> int:
        return self.tri_end - self.tri_start


@dataclass(slots=True)
class SmxMesh:
    """Parsed SMX file with global vertex / triangle pools.

    ``vertices`` and ``colors`` are aligned (one row per vertex).
    ``triangles`` indices are global (already offset across objects), so
    the mesh can be rendered as a single draw call.
    """

    name: str  # file stem (e.g. "Blackwood_3DH")
    track_label: str  # the 32-char text from the header
    smx_version: int
    game_version: int
    game_revision: int
    resolution: int  # 0 high, 1 low
    ground_rgb: tuple[int, int, int]
    vertices: np.ndarray  # shape (V, 3)  float64 (m)
    colors: np.ndarray  # shape (V, 4)  uint8 — R, G, B, A
    triangles: np.ndarray  # shape (T, 3)  uint32 — global indices
    objects: list[SmxObject] = field(default_factory=list)
    cp_object_indices: np.ndarray = field(default_factory=lambda: np.empty(0, dtype=np.int64))

    @property
    def num_vertices(self) -> int:
        return int(self.vertices.shape[0])

    @property
    def num_triangles(self) -> int:
        return int(self.triangles.shape[0])

    @property
    def num_objects(self) -> int:
        return len(self.objects)

    def bounds_xyz(self) -> tuple[np.ndarray, np.ndarray]:
        """Return ``(min_xyz, max_xyz)`` over all vertices."""
        if self.vertices.size == 0:
            zeros = np.zeros(3)
            return zeros, zeros
        return self.vertices.min(axis=0), self.vertices.max(axis=0)

    def elevation_range_m(self) -> tuple[float, float]:
        """Min/max Z across all vertices (metres)."""
        lo, hi = self.bounds_xyz()
        return float(lo[2]), float(hi[2])


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------


def parse_smx(path: str | Path) -> SmxMesh:
    """Parse an SMX file from disk."""
    p = Path(path)
    return parse_smx_bytes(p.read_bytes(), name=p.stem)


def parse_smx_bytes(data: bytes, name: str = "") -> SmxMesh:
    if len(data) < HEADER_BYTES:
        raise ValueError(f"SMX too short ({len(data)} B)")
    if data[:6] != SMX_MAGIC:
        raise ValueError(f"SMX bad magic: {data[:6]!r}")

    game_ver = data[6]
    game_rev = data[7]
    smx_ver = data[8]
    if smx_ver != 0:
        raise ValueError(f"SMX version {smx_ver} unsupported (expected 0)")
    dims = data[9]
    if dims != 3:
        raise ValueError(f"SMX dimensions {dims} != 3")
    resolution = data[10]
    vcolours = data[11]
    if vcolours != 1:
        raise ValueError(f"SMX vertex_colours {vcolours} != 1")

    track_label = data[16:48].split(b"\x00", 1)[0].decode("latin-1", errors="replace")
    gr = data[48]
    gg = data[49]
    gb = data[50]
    num_objects = struct.unpack_from("<i", data, 60)[0]
    if num_objects < 0:
        raise ValueError(f"SMX negative num_objects: {num_objects}")

    # Walk objects, accumulating per-object vertex / triangle counts so we
    # can allocate the global pools once and copy block-by-block.
    cursor = HEADER_BYTES
    object_headers: list[tuple[int, int, int, int, int, int]] = []
    for _ in range(num_objects):
        if cursor + OBJECT_HEADER_BYTES > len(data):
            raise ValueError("SMX truncated inside object header")
        cx, cy, cz, rad, np_, nt = struct.unpack_from("<iiiiII", data, cursor)
        object_headers.append((cx, cy, cz, rad, int(np_), int(nt)))
        cursor += OBJECT_HEADER_BYTES + np_ * POINT_BYTES + nt * TRI_BYTES
    if cursor > len(data):
        raise ValueError(f"SMX truncated: would need {cursor} B, have {len(data)}")

    # Total counts.
    total_v = sum(h[4] for h in object_headers)
    total_t = sum(h[5] for h in object_headers)
    vertices = np.empty((total_v, 3), dtype=np.float64)
    colors = np.empty((total_v, 4), dtype=np.uint8)
    triangles = np.empty((total_t, 3), dtype=np.uint32)
    objects: list[SmxObject] = []

    vcur = 0
    tcur = 0
    cursor = HEADER_BYTES
    for i, (cx, cy, cz, rad, np_, nt) in enumerate(object_headers):
        # Skip the object header.
        cursor += OBJECT_HEADER_BYTES

        # --- vertices ---
        if np_:
            pts = np.frombuffer(data, dtype=_POINT_DTYPE, count=np_, offset=cursor)
            vertices[vcur : vcur + np_, 0] = pts["x"] / FIXED_POINT_DIVISOR
            vertices[vcur : vcur + np_, 1] = pts["y"] / FIXED_POINT_DIVISOR
            vertices[vcur : vcur + np_, 2] = pts["z"] / FIXED_POINT_DIVISOR
            colors[vcur : vcur + np_, 0] = pts["r"]
            colors[vcur : vcur + np_, 1] = pts["g"]
            colors[vcur : vcur + np_, 2] = pts["b"]
            colors[vcur : vcur + np_, 3] = pts["a"]
        cursor += np_ * POINT_BYTES

        # --- triangles --- (local 0..np_-1 indices → offset by vcur)
        if nt:
            tris = np.frombuffer(data, dtype=_TRI_DTYPE, count=nt, offset=cursor)
            # Validate before offsetting so callers see clear errors.
            local_max = (
                max(int(tris["a"].max()), int(tris["b"].max()), int(tris["c"].max())) if nt else -1
            )
            if local_max >= np_:
                raise ValueError(
                    f"SMX object {i}: triangle index {local_max} out of range (num_points={np_})"
                )
            triangles[tcur : tcur + nt, 0] = tris["a"].astype(np.uint32) + vcur
            triangles[tcur : tcur + nt, 1] = tris["b"].astype(np.uint32) + vcur
            triangles[tcur : tcur + nt, 2] = tris["c"].astype(np.uint32) + vcur
        cursor += nt * TRI_BYTES

        objects.append(
            SmxObject(
                index=i,
                centre=np.array(
                    [cx / FIXED_POINT_DIVISOR, cy / FIXED_POINT_DIVISOR, cz / FIXED_POINT_DIVISOR],
                    dtype=np.float64,
                ),
                radius_m=float(rad) / FIXED_POINT_DIVISOR,
                vertex_start=vcur,
                vertex_end=vcur + np_,
                tri_start=tcur,
                tri_end=tcur + nt,
            )
        )
        vcur += np_
        tcur += nt

    # --- footer (checkpoint object indices) ---
    cp_indices = np.empty(0, dtype=np.int64)
    if cursor + 4 <= len(data):
        num_cp = struct.unpack_from("<i", data, cursor)[0]
        cursor += 4
        if num_cp < 0 or cursor + num_cp * 4 > len(data):
            # Tolerate a missing / malformed footer: many community-built
            # SMX exporters skip it. The mesh itself is already parsed.
            cp_indices = np.empty(0, dtype=np.int64)
        else:
            cp_indices = np.frombuffer(data, dtype="<i4", count=num_cp, offset=cursor).astype(
                np.int64
            )

    return SmxMesh(
        name=name,
        track_label=track_label,
        smx_version=smx_ver,
        game_version=game_ver,
        game_revision=game_rev,
        resolution=resolution,
        ground_rgb=(int(gr), int(gg), int(gb)),
        vertices=vertices,
        colors=colors,
        triangles=triangles,
        objects=objects,
        cp_object_indices=cp_indices,
    )


# ---------------------------------------------------------------------------
# File-system helpers
# ---------------------------------------------------------------------------


def list_smx_files(smx_dir: str | Path | None = None) -> list[Path]:
    """List ``*.smx`` files in ``smx_dir`` (defaults to ``DEFAULT_SMX_DIR``)."""
    base = Path(smx_dir) if smx_dir else DEFAULT_SMX_DIR
    if not base.exists():
        return []
    return sorted(base.glob("*.smx"))


def find_smx_for_track(
    track: str,
    smx_dir: str | Path | None = None,
) -> Path | None:
    """Locate the SMX whose stem starts with the LFS track id.

    The official SMX filenames are e.g. ``Blackwood_3DH.smx`` — the prefix
    is the full track *name*, not the 3-char id. We match conservatively:

    * exact stem match
    * stem starts with the track id followed by ``_``
    * stem matches the human-readable env table (e.g. ``BL`` → ``Blackwood``).
    """
    base = Path(smx_dir) if smx_dir else DEFAULT_SMX_DIR
    if not base.exists():
        return None
    tid = track.strip().upper()
    candidates = sorted(base.glob("*.smx"))
    # Strict id-based match: filenames produced by ``scripts/track_view`` or
    # custom exporters often follow ``<id>.smx``.
    for p in candidates:
        stem = p.stem.upper()
        if stem == tid or stem.startswith(tid + "_"):
            return p
    # Fall back to the canonical LFS naming (env id → folder prefix).
    env_map = {
        "BL": "Blackwood",
        "SO": "South City",
        "FE": "Fern Bay",
        "AU": "Autocross",
        "KY": "Kyoto Ring",
        "WE": "Westhill",
        "AS": "Aston",
        "RO": "Rockingham",
        "LA": "Layout Square",
    }
    env = env_map.get(tid[:2])
    if env is None:
        return None
    for p in candidates:
        if p.stem.lower().startswith(env.lower()):
            return p
    return None


# ---------------------------------------------------------------------------
# Silhouette / elevation helpers
# ---------------------------------------------------------------------------


def estimate_height_datum(
    mesh: SmxMesh | np.ndarray,
    centreline_xyz: np.ndarray,
    *,
    radius_m: float = 3.0,
) -> float:
    """Median height of the mesh relative to a centreline laid over it (m).

    ``mesh`` is a :class:`SmxMesh` or a bare ``(V, 3)`` vertex array.

    A path, and the position of a car driving it, are not at the height of
    the mesh surface: over the official meshes the PTH line of LFS 0.8
    runs 0.50 m above the road in Blackwood, Kyoto and Westhill and
    2.50 m above it in Aston, Autocross, Fern Bay and South City. This
    returns that offset (negative when the mesh is below the line), from
    the vertices within ``radius_m`` of a centreline point in plan; NaN
    when there are none or the centreline carries no heights.
    """
    verts = mesh if isinstance(mesh, np.ndarray) else mesh.vertices
    pts = np.asarray(centreline_xyz, dtype=float)
    if verts.size == 0 or pts.ndim != 2 or pts.shape[1] < 3 or pts.shape[0] == 0:
        return float("nan")
    usable = np.isfinite(pts).all(axis=1)
    if not usable.any():
        return float("nan")
    pts = pts[usable]
    from scipy.spatial import cKDTree

    dist, idx = cKDTree(pts[:, :2]).query(verts[:, :2], k=1)
    near = dist <= radius_m
    if not near.any():
        return float("nan")
    return float(np.median(verts[near, 2] - pts[idx[near], 2]))


def elevation_envelope(
    mesh: SmxMesh,
    centreline_xy: np.ndarray,
    s: np.ndarray,
    *,
    half_width_m: float = 25.0,
    centreline_z: np.ndarray | None = None,
    z_gate_m: float | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Project SMX vertices onto a centreline and return (z_lo, z_hi) bands.

    Parameters
    ----------
    mesh
        Parsed :class:`SmxMesh`.
    centreline_xy
        Shape ``(N, 2)`` array of centreline XY samples (metres).
    s
        Shape ``(N,)`` cumulative arc-length, aligned with ``centreline_xy``.
    half_width_m
        Vertices farther than this from the centreline (XY distance to
        the nearest node) are discarded — they belong to background
        scenery, not the track corridor.
    centreline_z, z_gate_m
        Optional height gate, off by default. With both given, a vertex
        only counts if its height is within ``z_gate_m`` of the centreline
        height at its station (corrected by :func:`estimate_height_datum`),
        which keeps a bridge over the track, or a road under it, out of
        the band. Stations without a finite ``centreline_z`` are not gated.

    Returns
    -------
    (s_out, z_lo, z_hi)
        Three arrays of shape ``(N,)`` — the input ``s`` plus the
        min / max Z over the vertices binned to each station. Stations
        with no vertex in range are NaN; nothing is carried over from the
        neighbours. ``z_lo`` and ``z_hi`` form a fill band suitable for
        a side-elevation silhouette plot.

    Implementation: a ``scipy.spatial.cKDTree`` over the centreline XY
    gives an O((V + N) log N) lookup.
    """
    if centreline_xy.shape[1] != 2:
        raise ValueError("centreline_xy must be (N, 2)")
    if centreline_xy.shape[0] != s.shape[0]:
        raise ValueError("centreline_xy and s must have the same length")
    n = centreline_xy.shape[0]
    if mesh.vertices.size == 0 or n == 0:
        nan_arr = np.full(n, np.nan)
        return s, nan_arr, nan_arr.copy()

    verts = mesh.vertices
    try:
        from scipy.spatial import cKDTree  # type: ignore

        tree = cKDTree(centreline_xy)
        dist, idx = tree.query(verts[:, :2], k=1)
    except ImportError:  # pragma: no cover
        # Vectorised fallback: O(V × N). Acceptable for N < ~1000.
        d2 = (verts[:, None, 0] - centreline_xy[None, :, 0]) ** 2 + (
            verts[:, None, 1] - centreline_xy[None, :, 1]
        ) ** 2
        idx = d2.argmin(axis=1)
        dist = np.sqrt(d2[np.arange(verts.shape[0]), idx])

    mask = dist <= half_width_m
    if centreline_z is not None and z_gate_m is not None:
        cz = np.asarray(centreline_z, dtype=float)
        if cz.shape[0] != n:
            raise ValueError("centreline_z must have one height per centreline sample")
        datum = estimate_height_datum(mesh, np.column_stack((centreline_xy, cz)))
        if np.isfinite(datum):
            ref = cz[idx] + datum
            # Stations without a height are left ungated rather than emptied.
            mask &= ~np.isfinite(ref) | (np.abs(verts[:, 2] - ref) <= z_gate_m)
    z_lo = np.full(n, np.nan)
    z_hi = np.full(n, np.nan)
    if not mask.any():
        return s, z_lo, z_hi
    bin_idx = idx[mask].astype(np.int64)
    z_vals = verts[mask, 2]
    # Use +inf / -inf as reduction sentinels so np.minimum.at / maximum.at
    # work correctly (np.minimum propagates NaN, which would corrupt the
    # accumulator). Translate untouched bins back to NaN at the end.
    lo_acc = np.full(n, np.inf)
    hi_acc = np.full(n, -np.inf)
    np.minimum.at(lo_acc, bin_idx, z_vals)
    np.maximum.at(hi_acc, bin_idx, z_vals)
    touched = np.isfinite(lo_acc)
    z_lo[touched] = lo_acc[touched]
    z_hi[touched] = hi_acc[touched]
    # No gap interpolation here — callers can use pandas if they want a
    # solid band: ``pd.Series(z_lo).interpolate().to_numpy()``.
    return s, z_lo, z_hi


def cross_section_at(
    mesh: SmxMesh,
    centre_xy: np.ndarray,
    tangent_xy: np.ndarray,
    *,
    half_width_m: float = 15.0,
    slice_thickness_m: float = 2.0,
    z_window: tuple[float, float] | None = None,
) -> np.ndarray:
    """Return the SMX cross-section at a given station as ``(t, z)`` pairs.

    A slab of thickness ``slice_thickness_m`` perpendicular to ``tangent_xy``
    is intersected with the mesh; vertices inside the slab and within
    ``half_width_m`` laterally are returned, sorted by lateral offset ``t``
    (positive = LFS-right). This is the building block for banking analysis.

    ``z_window=(z_lo, z_hi)`` additionally keeps only the vertices whose
    height is in that range, to leave out another level of road (a bridge
    over the track, a road under it).
    """
    return cross_section_of_vertices(
        mesh.vertices,
        centre_xy,
        tangent_xy,
        half_width_m=half_width_m,
        slice_thickness_m=slice_thickness_m,
        z_window=z_window,
    )


def cross_section_of_vertices(
    vertices: np.ndarray,
    centre_xy: np.ndarray,
    tangent_xy: np.ndarray,
    *,
    half_width_m: float = 15.0,
    slice_thickness_m: float = 2.0,
    z_window: tuple[float, float] | None = None,
) -> np.ndarray:
    """:func:`cross_section_at` for a bare ``(V, 3)`` vertex array.

    Callers that slice many stations pass only the vertices near each one
    (see :func:`vertices_near_stations`) instead of the whole mesh.
    """
    if vertices.size == 0:
        return np.empty((0, 2))
    tx, ty = float(tangent_xy[0]), float(tangent_xy[1])
    norm = (tx * tx + ty * ty) ** 0.5
    if norm < 1e-9:
        return np.empty((0, 2))
    tx /= norm
    ty /= norm
    # Right-hand normal in the XY plane (rotate tangent -90°).
    nx, ny = ty, -tx
    dx = vertices[:, 0] - float(centre_xy[0])
    dy = vertices[:, 1] - float(centre_xy[1])
    s_along = dx * tx + dy * ty
    t_perp = dx * nx + dy * ny
    mask = (np.abs(s_along) <= 0.5 * slice_thickness_m) & (np.abs(t_perp) <= half_width_m)
    if z_window is not None:
        z = vertices[:, 2]
        mask &= (z >= z_window[0]) & (z <= z_window[1])
    if not mask.any():
        return np.empty((0, 2))
    out = np.column_stack((t_perp[mask], vertices[mask, 2]))
    order = np.argsort(out[:, 0])
    return out[order]


def vertices_near_stations(
    vertices: np.ndarray,
    centres_xy: np.ndarray,
    *,
    half_width_m: float,
    slice_thickness_m: float,
) -> list[np.ndarray]:
    """Indices of the vertices that can fall in the slab of each station.

    One KD-tree over the vertices replaces a scan of the whole mesh per
    station. The radius covers the slab ``half_width_m`` wide and
    ``slice_thickness_m`` thick whatever its orientation, and the indices
    come back in ascending order, so slicing ``vertices[idx]`` gives
    exactly the points, in the order, that slicing the whole array would.
    """
    from scipy.spatial import cKDTree

    centres = np.asarray(centres_xy, dtype=float).reshape(-1, 2)
    out: list[np.ndarray] = [np.empty(0, dtype=np.int64) for _ in range(centres.shape[0])]
    usable = np.flatnonzero(np.isfinite(centres).all(axis=1))  # the tree rejects NaN
    if vertices.shape[0] == 0 or usable.size == 0:
        return out
    radius = float(np.hypot(half_width_m, 0.5 * slice_thickness_m)) * (1.0 + 1e-9) + 1e-9
    tree = cKDTree(vertices[:, :2])
    hits = tree.query_ball_point(centres[usable], radius, return_sorted=True)
    for i, h in zip(usable, hits, strict=True):
        out[int(i)] = np.asarray(h, dtype=np.int64)
    return out


def iter_smx_directory(
    smx_dir: str | Path | None = None,
) -> Iterable[tuple[Path, SmxMesh]]:
    """Yield ``(path, mesh)`` for every parseable SMX in ``smx_dir``."""
    for p in list_smx_files(smx_dir):
        try:
            yield p, parse_smx(p)
        except (OSError, ValueError):
            continue
