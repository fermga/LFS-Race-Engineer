"""Parser for LFS PTH (path) files: ``<LFS>/data/smx/*.pth``.

Layout, from the official "PTH VERSION 9" text
(https://en.lfsmanual.net/wiki/File_Formats), checked against the 96
files of an LFS 0.8 install: all of them are version 0, revision 252,
mini-revision 9, and ``main + pit0 + pit1`` equals the number of nodes
in the file in every one.

HEADER (56 bytes, little-endian)::

     0  char[6]   ``SRPATH``
     6  byte      version        0   ("do not read file if > 0")
     7  byte      revision       252 ("do not read file if > 252")
     8  int       flags          PATHF_LOOP 1, PATHF_RECT 2,
                                 PATHF_ROUTE 4, PATHF_ALLOW_FLIP 8
    12  byte      mini-revision  9
    13  byte[3]   zero
    16  word      number of nodes on the main path
    18  word      number of nodes on pit path 0
    20  word      number of nodes on pit path 1
    22  word      zero
    24  int[4]    "approximate nodes near splits" 0..3 (-1 = none);
                  split 0 is the finish line (IS_RST ``Finish``)
    40  int[3]    start position X, Y, Z (fixed point)
    52  float     start heading (radians)

NODE (44 bytes), in three consecutive groups: main, pit 0, pit 1::

     0  byte      node flags     NF_LEFT 1, NF_RIGHT 2, NF_HIGH 4,
                                 NF_WALLED 8
     1  byte[3]   zero
     4  int[3]    centre X, Y, Z (fixed point, 1 m = 65536)
    16  float[3]  direction X, Y, Z (unit vector)
    28  float     limit left     outer limit (<= 0)
    32  float     limit right    outer limit (>= 0)
    36  float     drive left     road limit  (<= 0)
    40  float     drive right    road limit  (>= 0)

"A node is represented by a line perpendicular to its direction"; the
four limits are signed distances along that line, **positive to the
right** of the direction of travel. That is the LFS convention and the
one every lateral offset in this package uses. A real lap falls inside
``[drive_left, drive_right]`` with that reading and not with its mirror.

Things the text does not say, observed in the real files:

* PTH node 0 is generally *not* on the finish line (BL1: node 364 of
  402), so :func:`compute_profile` rotates closed paths to start there.
* The pit paths are separate node groups after the main path. Only the
  header counts tell them apart: in six reversed layouts the first pit
  node is less than 50 m from the last main node.
* The node flag byte also carries bits above ``NF_WALLED`` (values such
  as 0xF8); it is exposed as read.
* PTH does not encode banking: the limits are horizontal distances and
  the edge height is implicitly the centre height.

LFS coordinate system (matches OutSim pos_x/pos_y/pos_z):
X = east (m), Y = north (m), Z = up (m).
"""

from __future__ import annotations

import logging
import math
import os
import struct
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path as _Path

import numpy as np

_LOG = logging.getLogger(__name__)

PTH_MAGIC = b"SRPATH"
HEADER_BYTES = 56
NODE_BYTES = 44
FIXED_POINT_DIVISOR = 65536.0  # Q16.16

# Highest file version / revision this parser was written against.
PTH_VERSION = 0
PTH_REVISION = 252

# Byte offsets inside the 56-byte header.
FLAGS_OFFSET = 8
MINI_REV_OFFSET = 12
NODE_COUNTS_OFFSET = 16
FINISH_LINE_OFFSET = 24
SPLIT_OFFSETS = (28, 32, 36)
START_POS_OFFSET = 40
START_HEADING_OFFSET = 52

# Bits of the header ``flags`` field.
PATHF_LOOP = 1
PATHF_RECT = 2
PATHF_ROUTE = 4
PATHF_ALLOW_FLIP = 8

# Bits of the per-node flag byte.
NF_LEFT = 1
NF_RIGHT = 2
NF_HIGH = 4
NF_WALLED = 8


@dataclass(slots=True, frozen=True)
class PthNode:
    """One node of a path: a line across the track."""

    flags: int  # node flag byte (NF_*)
    pos: np.ndarray  # shape (3,) — x, y, z (m)
    direction: np.ndarray  # shape (3,) unit tangent
    limit_left: float  # outer track limit, left side (≤ 0)
    limit_right: float  # outer track limit, right side (≥ 0)
    drive_left: float  # drivable road edge, left side (≤ 0)
    drive_right: float  # drivable road edge, right side (≥ 0)

    @property
    def width(self) -> float:
        """Total drivable width = ``drive_right - drive_left`` (metres)."""
        return float(self.drive_right - self.drive_left)


# One 44-byte node, read in a single ``np.frombuffer`` call.
_NODE_DTYPE = np.dtype(
    [
        ("flags", "u1"),
        ("pad", "u1", (3,)),
        ("pos", "<i4", (3,)),
        ("direction", "<f4", (3,)),
        ("limit_left", "<f4"),
        ("limit_right", "<f4"),
        ("drive_left", "<f4"),
        ("drive_right", "<f4"),
    ]
)
assert _NODE_DTYPE.itemsize == NODE_BYTES


def _frozen(arr: np.ndarray) -> np.ndarray:
    """Mark ``arr`` read-only: parsed paths are cached and shared."""
    arr.setflags(write=False)
    return arr


@dataclass(slots=True)
class PthPath:
    """Parsed PTH file.

    The arrays hold every node in file order: the main path first, then
    pit path 0, then pit path 1. Use :attr:`main_slice` /
    :attr:`pit0_slice` / :attr:`pit1_slice` to take one group;
    :func:`compute_profile` works on the main path only. The arrays are
    read-only (a parsed path may be shared through :func:`load_pth`).
    """

    name: str
    version: int  # header byte 6
    revision: int  # header byte 7
    mini_rev: int  # header byte 12
    flags: int  # PATHF_* bits
    raw_header: bytes
    pos: np.ndarray  # (N, 3) node centres, metres
    direction: np.ndarray  # (N, 3) unit tangents
    limit_left: np.ndarray  # (N,) outer track limit, left (≤ 0)
    limit_right: np.ndarray  # (N,) outer track limit, right (≥ 0)
    drive_left: np.ndarray  # (N,) drivable road edge, left (≤ 0)
    drive_right: np.ndarray  # (N,) drivable road edge, right (≥ 0)
    node_flags: np.ndarray  # (N,) uint8, NF_* bits
    num_main_nodes: int
    num_pit0_nodes: int = 0
    num_pit1_nodes: int = 0
    # Node of the main path nearest the start/finish line ("split 0"),
    # ``None`` when the path has none (autocross areas, car parks). It is
    # the value InSim reports as IS_RST ``Finish``.
    finish_line_node: int | None = None
    # Nodes nearest the intermediate split lines (absent ones dropped).
    split_nodes: tuple[int, ...] = ()
    start_pos: tuple[float, float, float] = (0.0, 0.0, 0.0)  # metres
    start_heading_rad: float = 0.0
    _nodes: list[PthNode] | None = field(default=None, repr=False, compare=False)

    @property
    def nodes(self) -> list[PthNode]:
        """The nodes as objects, built on first use (the arrays are the data)."""
        if self._nodes is None:
            self._nodes = [
                PthNode(
                    flags=int(self.node_flags[i]),
                    pos=self.pos[i],
                    direction=self.direction[i],
                    limit_left=float(self.limit_left[i]),
                    limit_right=float(self.limit_right[i]),
                    drive_left=float(self.drive_left[i]),
                    drive_right=float(self.drive_right[i]),
                )
                for i in range(self.num_nodes)
            ]
        return self._nodes

    @property
    def width(self) -> np.ndarray:
        """Total drivable width per node (metres)."""
        return self.drive_right - self.drive_left

    @property
    def num_nodes(self) -> int:
        """Every node in the file: main path plus both pit paths."""
        return int(self.pos.shape[0])

    @property
    def is_loop(self) -> bool:
        """``PATHF_LOOP``: the last main node connects back to the first."""
        return bool(self.flags & PATHF_LOOP)

    @property
    def main_slice(self) -> slice:
        return slice(0, self.num_main_nodes)

    @property
    def pit0_slice(self) -> slice:
        return slice(self.num_main_nodes, self.num_main_nodes + self.num_pit0_nodes)

    @property
    def pit1_slice(self) -> slice:
        start = self.num_main_nodes + self.num_pit0_nodes
        return slice(start, start + self.num_pit1_nodes)


def parse_pth(path: str | _Path) -> PthPath:
    """Parse a PTH file from disk (always reads it; see :func:`load_pth`)."""
    p = _Path(path)
    data = p.read_bytes()
    return parse_pth_bytes(data, name=p.stem)


def parse_pth_bytes(data: bytes, name: str = "") -> PthPath:
    """Parse the bytes of a PTH file.

    Raises :class:`ValueError` when the file is not an ``SRPATH`` file,
    when its body is not a whole number of nodes, when the header counts
    do not add up to that number (a truncated file, or a layout this
    parser does not know) or when a node holds a non-finite direction or
    limit. A version or revision newer than the one this parser was
    written against is read anyway, with a warning in the log.
    """
    if len(data) < HEADER_BYTES:
        raise ValueError(f"PTH too short ({len(data)} bytes)")
    if data[:6] != PTH_MAGIC:
        raise ValueError(f"PTH bad magic: {data[:6]!r}")
    version = data[6]
    revision = data[7]
    if version > PTH_VERSION or revision > PTH_REVISION:
        _LOG.warning(
            "PTH %s has version %d revision %d, newer than the %d/%d this parser "
            "was written for; reading it anyway",
            name or "<bytes>",
            version,
            revision,
            PTH_VERSION,
            PTH_REVISION,
        )
    flags = struct.unpack_from("<i", data, FLAGS_OFFSET)[0]
    mini_rev = data[MINI_REV_OFFSET]
    n_main, n_pit0, n_pit1 = struct.unpack_from("<HHH", data, NODE_COUNTS_OFFSET)

    body_bytes = len(data) - HEADER_BYTES
    if body_bytes % NODE_BYTES != 0:
        raise ValueError(f"PTH body {body_bytes} bytes is not a multiple of {NODE_BYTES}")
    n_nodes = body_bytes // NODE_BYTES
    if n_main + n_pit0 + n_pit1 != n_nodes:
        raise ValueError(
            f"PTH header counts (main {n_main} + pit {n_pit0} + pit {n_pit1}) do not add up "
            f"to the {n_nodes} nodes in the file: truncated, or not a version-9 path"
        )

    # The split nodes index the main path; anything else means "none".
    finish_raw = struct.unpack_from("<i", data, FINISH_LINE_OFFSET)[0]
    finish_line_node: int | None = int(finish_raw) if 0 <= finish_raw < n_main else None
    split_nodes: tuple[int, ...] = tuple(
        int(v)
        for v in (struct.unpack_from("<i", data, off)[0] for off in SPLIT_OFFSETS)
        if 0 <= v < n_main
    )
    sx, sy, sz = struct.unpack_from("<3i", data, START_POS_OFFSET)
    start_heading = struct.unpack_from("<f", data, START_HEADING_OFFSET)[0]

    # Every node in one structured read instead of three unpacks per node.
    rec = np.frombuffer(data, dtype=_NODE_DTYPE, count=n_nodes, offset=HEADER_BYTES)
    direction = rec["direction"].astype(np.float64)
    limits = [
        rec[k].astype(np.float64)
        for k in ("limit_left", "limit_right", "drive_left", "drive_right")
    ]
    finite = np.isfinite(direction).all(axis=1)
    for arr in limits:
        finite &= np.isfinite(arr)
    if not finite.all():
        bad = int(np.flatnonzero(~finite)[0])
        raise ValueError(f"PTH node {bad} has a non-finite direction or limit")
    return PthPath(
        name=name,
        version=version,
        revision=revision,
        mini_rev=mini_rev,
        flags=int(flags),
        raw_header=data[:HEADER_BYTES],
        pos=_frozen(rec["pos"].astype(np.float64) / FIXED_POINT_DIVISOR),
        direction=_frozen(direction),
        limit_left=_frozen(limits[0]),
        limit_right=_frozen(limits[1]),
        drive_left=_frozen(limits[2]),
        drive_right=_frozen(limits[3]),
        node_flags=_frozen(rec["flags"].copy()),
        num_main_nodes=int(n_main),
        num_pit0_nodes=int(n_pit0),
        num_pit1_nodes=int(n_pit1),
        finish_line_node=finish_line_node,
        split_nodes=split_nodes,
        start_pos=(sx / FIXED_POINT_DIVISOR, sy / FIXED_POINT_DIVISOR, sz / FIXED_POINT_DIVISOR),
        start_heading_rad=float(start_heading),
    )


# ----------------------------------------------------------------------------
# Derived geometric profile
# ----------------------------------------------------------------------------


def _no_nodes() -> np.ndarray:
    return np.empty(0, dtype=np.int64)


@dataclass(slots=True)
class TrackProfile:
    """Per-node geometry of the main path of a :class:`PthPath`.

    Row ``i`` of every array describes one node. On a closed path
    (:attr:`closed`) row 0 is the finish-line node and the rows run once
    round the lap, so the last row is one node *before* the finish line;
    :attr:`node_index` gives the raw PTH node id of each row, which is
    what InSim ``Node`` and the ``.knw`` files count in.
    """

    name: str
    s: np.ndarray  # arc length from row 0 to each row (m)
    pos: np.ndarray  # (N, 3)
    direction: np.ndarray  # (N, 3) unit tangent
    slope_pct: np.ndarray  # 100 * rise / horizontal run (positive = uphill)
    curvature_1_per_m: np.ndarray  # signed; positive = left turn
    radius_m: np.ndarray  # 1/|curvature|; clipped at 1e6 in straights
    heading_rad: np.ndarray  # atan2(dir_y, dir_x) in radians
    drive_left_m: np.ndarray  # drive edge, left  (≤ 0; offsets are + to the right)
    drive_right_m: np.ndarray  # drive edge, right (≥ 0)
    limit_left_m: np.ndarray  # outer limit, left
    limit_right_m: np.ndarray  # outer limit, right
    # ``PATHF_LOOP``: the last row connects back to row 0.
    closed: bool = False
    # Length of one lap: ``s[-1]`` plus, on a closed path, the closing
    # segment from the last row back to row 0. Filled in from ``s`` when
    # not given.
    lap_length_m: float = float("nan")
    # Raw PTH id of the finish-line node (``None`` = the path has none).
    finish_node: int | None = None
    # Raw PTH node id of every row; ``0..N-1`` when not given.
    node_index: np.ndarray = field(default_factory=_no_nodes)
    # Optional enrichments populated from a parsed SMX mesh
    # (see ``lfs_telemetry.telemetry.track.geom3d.enrich_profile_with_smx``).
    banking_rad: np.ndarray | None = None  # (N,) signed transverse slope
    surface_fractions: np.ndarray | None = None  # (N, 5) per class
    surface_classes: tuple[str, ...] | None = None  # names of the cols
    apex_visibility_m: np.ndarray | None = None  # (N,) line-of-sight
    # 3D bounding / wall enrichments (BVH-style scan of the SMX mesh).
    # Distance from the centreline to the first non-drivable surface
    # (grass / runoff / other) on each side, in metres. ``effective_width_m``
    # = barrier_left_m + barrier_right_m. ``los_apex_m`` is the
    # line-of-sight distance to the next apex (mirrors ``apex_visibility_m``
    # but updated when wall-aware logic is in place).
    barrier_left_m: np.ndarray | None = None  # (N,) positive
    barrier_right_m: np.ndarray | None = None  # (N,) positive
    effective_width_m: np.ndarray | None = None  # (N,) positive
    los_apex_m: np.ndarray | None = None  # (N,) positive

    def __post_init__(self) -> None:
        n = int(np.asarray(self.s).size)
        if np.asarray(self.node_index).size != n:
            self.node_index = np.arange(n, dtype=np.int64)
        if not math.isfinite(self.lap_length_m):
            self.lap_length_m = float(self.s[-1]) if n else 0.0

    @property
    def width(self) -> np.ndarray:
        """Total drivable width per node = ``drive_right - drive_left``."""
        return self.drive_right_m - self.drive_left_m

    @property
    def total_length_m(self) -> float:
        """Length of the lap (closed path) or of the path (open path).

        Same value as :attr:`lap_length_m`; kept under its old name.
        """
        return float(self.lap_length_m)

    @property
    def segment_lengths_m(self) -> np.ndarray:
        """Arc length from each row to the next one, shape ``(N,)``.

        The last entry is the closing segment back to row 0 on a closed
        path and 0 on an open one.
        """
        if self.s.size == 0:
            return np.empty(0)
        closing = max(float(self.lap_length_m) - float(self.s[-1]), 0.0)
        return np.append(np.diff(self.s), closing)

    @property
    def finish_index(self) -> int | None:
        """Row holding the finish-line node (0 on a closed path), or ``None``."""
        if self.finish_node is None:
            return None
        rows = np.flatnonzero(self.node_index == self.finish_node)
        return int(rows[0]) if rows.size else None

    def rows_of_nodes(self, nodes: Sequence[int] | np.ndarray) -> np.ndarray:
        """Rows of the profile holding the given raw PTH node ids.

        Raises :class:`ValueError` for an id that is not on the main path.
        """
        ids: np.ndarray = np.asarray(nodes, dtype=np.int64).reshape(-1)
        n = int(self.node_index.size)
        if ids.size == 0:
            return np.empty(0, dtype=np.int64)
        if n == 0:
            raise ValueError(f"profile {self.name!r} has no nodes")
        lut = np.full(int(np.max(self.node_index)) + 1, -1, dtype=np.int64)
        lut[self.node_index] = np.arange(n, dtype=np.int64)
        lo, hi = int(np.min(ids)), int(np.max(ids))
        if lo < 0 or hi >= lut.size:
            raise ValueError(
                f"node id out of range for profile {self.name!r} "
                f"(ids {lo}..{hi}, path has {n} main nodes)"
            )
        rows = lut[ids]
        if (rows < 0).any():
            raise ValueError(f"node id not on the main path of profile {self.name!r}")
        return rows

    @property
    def total_climb_m(self) -> float:
        if self.pos.shape[0] < 2:
            return 0.0
        z = self.pos[:, 2]
        dz = np.diff(z)
        if self.closed:
            dz = np.append(dz, z[0] - z[-1])
        return float(np.sum(np.clip(dz, 0.0, None)))

    @property
    def elevation_range_m(self) -> tuple[float, float]:
        if self.pos.size == 0:
            return (0.0, 0.0)
        return (float(self.pos[:, 2].min()), float(self.pos[:, 2].max()))


def _empty_profile(name: str) -> TrackProfile:
    return TrackProfile(
        name=name,
        s=np.empty(0),
        pos=np.empty((0, 3)),
        direction=np.empty((0, 3)),
        slope_pct=np.empty(0),
        curvature_1_per_m=np.empty(0),
        radius_m=np.empty(0),
        heading_rad=np.empty(0),
        drive_left_m=np.empty(0),
        drive_right_m=np.empty(0),
        limit_left_m=np.empty(0),
        limit_right_m=np.empty(0),
    )


def _cumulative(seg: np.ndarray) -> np.ndarray:
    return np.concatenate(([0.0], np.cumsum(seg)))


def _path_gradient(
    y: np.ndarray,
    x: np.ndarray,
    *,
    closing_dx: float | None = None,
    closing_dy: float = 0.0,
) -> np.ndarray:
    """``dy/dx`` along the path by second-order differences.

    With ``closing_dx`` the path is a loop: the node after the last one is
    the first one again, ``closing_dx`` further along and ``closing_dy``
    higher than the last, so the two ends get the same central difference
    as every other node instead of a one-sided one.
    """
    if closing_dx is None:
        return np.gradient(y, x)
    y_ext = np.concatenate(([y[0] - closing_dy], y, [y[-1] + closing_dy]))
    x_ext = np.concatenate(([x[0] - closing_dx], x, [x[-1] + closing_dx]))
    return np.gradient(y_ext, x_ext)[1:-1]


def compute_profile(path: PthPath) -> TrackProfile:
    """Derive arc length, slope, curvature and heading of the main path.

    Only the main-path nodes are used (the header says how many there
    are); the pit paths never enter the profile.

    On a closed path (``PATHF_LOOP``) the rows are rotated so that row 0
    is the finish-line node: ``s = 0`` then means "at the line", and the
    slope and curvature of the first and last rows are differenced across
    the join like any other node. :attr:`TrackProfile.node_index` keeps
    the raw node id of every row. An open path is left in file order.
    """
    if not isinstance(path, PthPath):
        raise TypeError(
            "compute_profile() takes a parsed PthPath; call parse_pth(file) first "
            f"(got {type(path).__name__})"
        )
    n = path.num_main_nodes
    if n < 2:
        return _empty_profile(path.name)

    main = path.main_slice
    pos = path.pos[main]
    dirs = path.direction[main]
    drv_l = path.drive_left[main]
    drv_r = path.drive_right[main]
    lim_l = path.limit_left[main]
    lim_r = path.limit_right[main]
    node_index = np.arange(n, dtype=np.int64)

    closed = path.is_loop and n >= 3
    finish = path.finish_line_node
    if closed and finish:
        # PTH node 0 is generally not on the start/finish line (BL1: the
        # line is at node 364 of 402), so start the lap there.
        pos = np.roll(pos, -finish, axis=0)
        dirs = np.roll(dirs, -finish, axis=0)
        drv_l = np.roll(drv_l, -finish)
        drv_r = np.roll(drv_r, -finish)
        lim_l = np.roll(lim_l, -finish)
        lim_r = np.roll(lim_r, -finish)
        node_index = np.roll(node_index, -finish)

    # Arc length (3-D) and horizontal run, with the closing segment of a loop.
    deltas = np.diff(pos, axis=0)
    closing_delta = pos[0] - pos[-1]
    s = _cumulative(np.linalg.norm(deltas, axis=1))
    closing = float(np.linalg.norm(closing_delta)) if closed else 0.0
    lap_length = float(s[-1] + closing)

    # Guard the differences against repeated nodes (zero-length segments).
    tiny = 1e-3
    s_safe = _cumulative(np.maximum(np.linalg.norm(deltas, axis=1), tiny))
    run_safe = _cumulative(np.maximum(np.linalg.norm(deltas[:, :2], axis=1), tiny))
    closing_s = max(closing, tiny) if closed else None
    closing_run = max(float(np.linalg.norm(closing_delta[:2])), tiny) if closed else None

    z = pos[:, 2]
    slope_pct = 100.0 * _path_gradient(
        z, run_safe, closing_dx=closing_run, closing_dy=float(z[0] - z[-1])
    )

    heading = np.arctan2(dirs[:, 1], dirs[:, 0])
    h_unw = np.unwrap(heading)
    # Heading change over the closing segment, by the short way round.
    closing_turn = float((heading[0] - heading[-1] + np.pi) % (2.0 * np.pi) - np.pi)
    curvature = _path_gradient(h_unw, s_safe, closing_dx=closing_s, closing_dy=closing_turn)
    abs_k = np.abs(curvature)
    radius = np.where(abs_k > 1e-6, 1.0 / np.maximum(abs_k, 1e-12), 1e6)

    return TrackProfile(
        name=path.name,
        s=s,
        pos=pos,
        direction=dirs,
        slope_pct=slope_pct,
        curvature_1_per_m=curvature,
        radius_m=radius,
        heading_rad=heading,
        drive_left_m=drv_l,
        drive_right_m=drv_r,
        limit_left_m=lim_l,
        limit_right_m=lim_r,
        closed=closed,
        lap_length_m=lap_length,
        finish_node=finish,
        node_index=node_index,
    )


# ----------------------------------------------------------------------------
# Cached loading
# ----------------------------------------------------------------------------

# Parsed paths and their profiles, per file. The stamp (mtime, size) makes
# an entry stale as soon as the file changes. At most one entry per PTH
# file of the install (about a hundred small ones).
_PATH_CACHE: dict[str, tuple[tuple[int, int], PthPath]] = {}
_PROFILE_CACHE: dict[str, tuple[tuple[int, int], TrackProfile]] = {}


def _cache_key(path: str | _Path) -> tuple[str, tuple[int, int]]:
    """Normalised file name and its (mtime, size) stamp; raises if missing."""
    key = os.path.normcase(os.path.abspath(path))
    st = os.stat(key)
    return key, (st.st_mtime_ns, st.st_size)


def load_pth(path: str | _Path) -> PthPath:
    """Parse a PTH file, reusing the result while the file is unchanged.

    The returned object is shared between callers; its arrays are
    read-only. Raises like :func:`parse_pth` (failures are not cached).
    """
    key, stamp = _cache_key(path)
    hit = _PATH_CACHE.get(key)
    if hit is not None and hit[0] == stamp:
        return hit[1]
    parsed = parse_pth(path)
    _PATH_CACHE[key] = (stamp, parsed)
    return parsed


def load_profile(path: str | _Path) -> TrackProfile:
    """:func:`compute_profile` of a PTH file, cached like :func:`load_pth`.

    The profile is shared between callers and its arrays are read-only;
    derive a new one with :func:`dataclasses.replace` instead of writing
    into it.
    """
    key, stamp = _cache_key(path)
    hit = _PROFILE_CACHE.get(key)
    if hit is not None and hit[0] == stamp:
        return hit[1]
    profile = compute_profile(load_pth(path))
    for name in (
        "s",
        "pos",
        "direction",
        "slope_pct",
        "curvature_1_per_m",
        "radius_m",
        "heading_rad",
        "drive_left_m",
        "drive_right_m",
        "limit_left_m",
        "limit_right_m",
        "node_index",
    ):
        arr = getattr(profile, name)
        if arr.flags.writeable:
            arr.setflags(write=False)
    _PROFILE_CACHE[key] = (stamp, profile)
    return profile


def clear_cache() -> None:
    """Forget every cached path and profile."""
    _PATH_CACHE.clear()
    _PROFILE_CACHE.clear()


# ----------------------------------------------------------------------------
# Discovery helpers
# ----------------------------------------------------------------------------

DEFAULT_SMX_DIR = _Path(r"C:\LFS\data\smx")


def list_path_files(smx_dir: _Path | str = DEFAULT_SMX_DIR) -> list[_Path]:
    """Return all *.pth files in the LFS smx directory, sorted."""
    return sorted(_Path(smx_dir).glob("*.pth"))


def load_all(smx_dir: _Path | str = DEFAULT_SMX_DIR) -> dict[str, PthPath]:
    """Load every PTH and return {variant_name: PthPath}."""
    out: dict[str, PthPath] = {}
    for f in list_path_files(smx_dir):
        try:
            out[f.stem] = parse_pth(f)
        except Exception as exc:
            out[f.stem] = exc  # type: ignore[assignment]
    return out


def summary_table(paths: Iterable[PthPath]) -> list[dict]:
    """Build a summary row per path."""
    rows = []
    for p in paths:
        prof = compute_profile(p)
        zmin, zmax = prof.elevation_range_m
        rows.append(
            {
                "variant": p.name,
                "nodes": p.num_nodes,
                "length_m": prof.total_length_m,
                "elev_min_m": zmin,
                "elev_max_m": zmax,
                "elev_delta_m": zmax - zmin,
                "total_climb_m": prof.total_climb_m,
                "min_radius_m": (float(np.min(prof.radius_m)) if prof.radius_m.size else 0.0),
                "max_slope_pct": (
                    float(np.max(np.abs(prof.slope_pct))) if prof.slope_pct.size else 0.0
                ),
                "mean_width": (float(np.mean(prof.width)) if prof.width.size else 0.0),
            }
        )
    return rows
