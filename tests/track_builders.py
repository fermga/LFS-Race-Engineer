"""Byte builders for synthetic LFS track files (PTH, SMX, KNW, PIN).

CI has no LFS install, so the track tests build their own files with these
helpers instead of reading ``C:\\LFS``. The layouts are written here from
the published format texts, independently of the parsers, so a parser bug
cannot hide behind a builder that shares its code:

* PTH: "PTH VERSION 9" (magic ``SRPATH``),
  https://en.lfsmanual.net/wiki/File_Formats
* SMX: ``SMX.txt`` from the official SMX pack ("Simple Mesh Export
  VERSION 0").
* KNW and PIN have no published text; the builders mirror the layouts
  documented in ``track/knw.py`` and ``track/pin.py``.

Besides the builders there are a few shape presets (circle, stadium) that
give closed-form expectations: a counter-clockwise circle of radius ``R``
has curvature ``+1/R`` and a lap length of ``2*pi*R``.
"""

from __future__ import annotations

import math
import struct
from collections.abc import Iterable, Sequence

import numpy as np

FIXED_POINT = 65536  # 1 metre

# --- PTH constants (official text) -----------------------------------------
PATHF_LOOP = 1
PATHF_RECT = 2
PATHF_ROUTE = 4
PATHF_ALLOW_FLIP = 8
PTH_HEADER_BYTES = 56
PTH_NODE_BYTES = 44


# ---------------------------------------------------------------------------
# Shape presets
# ---------------------------------------------------------------------------


def circle_xyz(
    radius: float,
    n: int,
    *,
    ccw: bool = True,
    centre: tuple[float, float] = (0.0, 0.0),
    z: float = 0.0,
    start_angle: float = 0.0,
) -> np.ndarray:
    """``n`` points on a circle, travelled counter-clockwise unless ``ccw=False``.

    Counter-clockwise is a left-hand bend all the way round, so the
    curvature is ``+1/radius``; clockwise gives ``-1/radius``.
    """
    step = 2.0 * math.pi / n
    ang = start_angle + (1.0 if ccw else -1.0) * step * np.arange(n)
    return np.column_stack(
        [centre[0] + radius * np.cos(ang), centre[1] + radius * np.sin(ang), np.full(n, z)]
    )


def straight_xyz(
    start: Sequence[float], end: Sequence[float], n: int, *, endpoint: bool = True
) -> np.ndarray:
    """``n`` evenly spaced points from ``start`` to ``end`` (3-D)."""
    a = np.asarray(start, dtype=float)
    b = np.asarray(end, dtype=float)
    t = np.linspace(0.0, 1.0, n, endpoint=endpoint)[:, None]
    return a + (b - a) * t


def stadium_xyz(straight_m: float, radius_m: float, step_m: float) -> np.ndarray:
    """Closed counter-clockwise "stadium": two straights joined by two hairpins.

    Row 0 is the start of the lower straight (heading +X). The right-hand
    end is a 180-degree left-hand hairpin of radius ``radius_m``, then the
    upper straight (heading -X) and a second hairpin back to row 0. No
    point is repeated, so the last row is one step before row 0.
    """
    n_s = max(2, round(straight_m / step_m))
    n_a = max(4, round(math.pi * radius_m / step_m))
    half = straight_m / 2.0
    xs = -half + straight_m * np.arange(n_s) / n_s
    lower = np.column_stack([xs, np.full(n_s, -radius_m)])
    a1 = -math.pi / 2.0 + math.pi * np.arange(n_a) / n_a
    right = np.column_stack([half + radius_m * np.cos(a1), radius_m * np.sin(a1)])
    upper = np.column_stack([-xs, np.full(n_s, radius_m)])
    a2 = math.pi / 2.0 + math.pi * np.arange(n_a) / n_a
    left = np.column_stack([-half + radius_m * np.cos(a2), radius_m * np.sin(a2)])
    xy = np.vstack([lower, right, upper, left])
    return np.column_stack([xy, np.zeros(xy.shape[0])])


def unit_tangents(xyz: np.ndarray, *, closed: bool) -> np.ndarray:
    """Unit tangent per point by central differences (cyclic when ``closed``)."""
    p = np.asarray(xyz, dtype=float)
    n = p.shape[0]
    t = np.zeros_like(p)
    if n >= 2:
        if closed and n >= 3:
            t = np.roll(p, -1, axis=0) - np.roll(p, 1, axis=0)
        else:
            t[1:-1] = p[2:] - p[:-2]
            t[0] = p[1] - p[0]
            t[-1] = p[-1] - p[-2]
    norm = np.linalg.norm(t, axis=1, keepdims=True)
    norm[norm < 1e-12] = 1.0
    return t / norm


# ---------------------------------------------------------------------------
# PTH
# ---------------------------------------------------------------------------


def _per_node(value: float | Sequence[float] | np.ndarray, n: int) -> np.ndarray:
    arr = np.asarray(value, dtype=float)
    if arr.ndim == 0:
        return np.full(n, float(arr))
    if arr.shape != (n,):
        raise ValueError(f"expected {n} per-node values, got shape {arr.shape}")
    return arr


def _fixed(v: float) -> int:
    return round(float(v) * FIXED_POINT)


def build_pth(
    main_xyz: np.ndarray,
    *,
    pit0_xyz: np.ndarray | None = None,
    pit1_xyz: np.ndarray | None = None,
    loop: bool = True,
    extra_flags: int = 0,
    finish_node: int | None = None,
    split_nodes: Sequence[int] = (),
    direction: np.ndarray | None = None,
    drive_left: float | Sequence[float] | np.ndarray = -5.0,
    drive_right: float | Sequence[float] | np.ndarray = 5.0,
    limit_left: float | Sequence[float] | np.ndarray | None = None,
    limit_right: float | Sequence[float] | np.ndarray | None = None,
    node_flags: int | Sequence[int] | np.ndarray = 0,
    start_pos: Sequence[float] | None = None,
    start_heading: float = 0.0,
    version: int = 0,
    revision: int = 252,
    mini_rev: int = 9,
    counts: tuple[int, int, int] | None = None,
) -> bytes:
    """Pack a "PTH VERSION 9" file.

    Nodes are written in file order: main path, pit path 0, pit path 1.
    Per-node arguments (``drive_left`` ...) take either one value for
    every node or one value per node in that order. ``direction`` defaults
    to unit tangents (cyclic over the main path when ``loop``). ``counts``
    overrides the three header counts to craft inconsistent files.
    """
    groups = [np.asarray(main_xyz, dtype=float).reshape(-1, 3)]
    for extra in (pit0_xyz, pit1_xyz):
        groups.append(
            np.zeros((0, 3)) if extra is None else np.asarray(extra, dtype=float).reshape(-1, 3)
        )
    xyz = np.vstack(groups)
    n = xyz.shape[0]
    if direction is None:
        parts = [unit_tangents(groups[0], closed=loop)]
        parts += [unit_tangents(g, closed=False) for g in groups[1:]]
        direction = np.vstack(parts)
    direction = np.asarray(direction, dtype=float).reshape(n, 3)
    drv_l = _per_node(drive_left, n)
    drv_r = _per_node(drive_right, n)
    lim_l = _per_node(drv_l - 5.0 if limit_left is None else limit_left, n)
    lim_r = _per_node(drv_r + 5.0 if limit_right is None else limit_right, n)
    flags_n = np.asarray(_per_node(node_flags, n), dtype=np.int64)

    header_counts = counts if counts is not None else tuple(g.shape[0] for g in groups)
    splits = [-1, -1, -1, -1]
    if finish_node is not None:
        splits[0] = int(finish_node)
    for i, node in enumerate(split_nodes):
        splits[i + 1] = int(node)
    sx, sy, sz = (0.0, 0.0, 0.0) if start_pos is None else start_pos

    out = bytearray()
    out += b"SRPATH"
    out += bytes([version, revision])
    out += struct.pack("<i", (PATHF_LOOP if loop else 0) | extra_flags)
    out += bytes([mini_rev, 0, 0, 0])
    out += struct.pack("<HHHH", *header_counts, 0)
    out += struct.pack("<4i", *splits)
    out += struct.pack("<3i", _fixed(sx), _fixed(sy), _fixed(sz))
    out += struct.pack("<f", start_heading)
    assert len(out) == PTH_HEADER_BYTES
    for i in range(n):
        out += struct.pack(
            "<B3x3i3f4f",
            int(flags_n[i]) & 0xFF,
            _fixed(xyz[i, 0]),
            _fixed(xyz[i, 1]),
            _fixed(xyz[i, 2]),
            *direction[i],
            lim_l[i],
            lim_r[i],
            drv_l[i],
            drv_r[i],
        )
    assert len(out) == PTH_HEADER_BYTES + n * PTH_NODE_BYTES
    return bytes(out)


# ---------------------------------------------------------------------------
# SMX
# ---------------------------------------------------------------------------


def argb(r: int, g: int, b: int, a: int = 255) -> int:
    """Vertex colour as the 32-bit value ``0xAARRGGBB``.

    Written "lowest byte first" like every SMX ``int``, it is stored as
    the bytes B, G, R, A.
    """
    return (a << 24) | (r << 16) | (g << 8) | b


def build_smx(
    objects: Iterable[tuple[np.ndarray, np.ndarray | Sequence[int], np.ndarray | Sequence]],
    *,
    track: str = "Synthetic",
    ground_rgb: tuple[int, int, int] = (40, 44, 48),
    cp_objects: Sequence[int] | None = (),
    game_version: int = 0,
    game_revision: int = 6,
    smx_version: int = 0,
    dimensions: int = 3,
    resolution: int = 0,
    vertex_colours: int = 1,
) -> bytes:
    """Pack a "Simple Mesh Export VERSION 0" file.

    ``objects`` yields ``(points, colours, triangles)``: ``points`` is
    ``(P, 3)`` in metres, ``colours`` either ``P`` 32-bit values (see
    :func:`argb`) or a ``(P, 4)`` array of the four bytes exactly as they
    should appear on disk, ``triangles`` is ``(T, 3)`` indices local to the
    object. ``cp_objects=None`` leaves the footer out altogether.
    """
    blocks = bytearray()
    n_objects = 0
    for points, colours, triangles in objects:
        pts = np.asarray(points, dtype=float).reshape(-1, 3)
        tris = np.asarray(triangles, dtype=np.int64).reshape(-1, 3)
        col = np.asarray(colours)
        if col.ndim == 1:
            col_bytes = col.astype("<u4").view(np.uint8).reshape(-1, 4)
        else:
            col_bytes = col.astype(np.uint8).reshape(-1, 4)
        if col_bytes.shape[0] != pts.shape[0]:
            raise ValueError("one colour per point is required")
        centre = pts.mean(axis=0) if pts.size else np.zeros(3)
        radius = float(np.linalg.norm(pts - centre, axis=1).max()) if pts.size else 0.0
        blocks += struct.pack(
            "<4i2i",
            _fixed(centre[0]),
            _fixed(centre[1]),
            _fixed(centre[2]),
            _fixed(radius),
            pts.shape[0],
            tris.shape[0],
        )
        for p, c in zip(pts, col_bytes, strict=True):
            blocks += struct.pack("<3i", _fixed(p[0]), _fixed(p[1]), _fixed(p[2]))
            blocks += bytes(int(v) for v in c)
        for a, b, c in tris:
            blocks += struct.pack("<4H", int(a), int(b), int(c), 0)
        n_objects += 1

    out = bytearray()
    out += b"LFSSMX"
    out += bytes([game_version, game_revision, smx_version, dimensions, resolution, vertex_colours])
    out += b"\x00" * 4
    out += track.encode("latin-1")[:32].ljust(32, b"\x00")
    out += bytes(ground_rgb)
    out += b"\x00" * 9
    out += struct.pack("<i", n_objects)
    assert len(out) == 64
    out += blocks
    if cp_objects is not None:
        out += struct.pack("<i", len(cp_objects))
        for idx in cp_objects:
            out += struct.pack("<i", int(idx))
    return bytes(out)


def quad_strip(
    x0: float,
    x1: float,
    half_width: float,
    *,
    y: float = 0.0,
    z: float = 0.0,
) -> tuple[np.ndarray, np.ndarray]:
    """Four corners and two triangles of a flat rectangle along +X."""
    pts = np.array(
        [
            [x0, y - half_width, z],
            [x1, y - half_width, z],
            [x1, y + half_width, z],
            [x0, y + half_width, z],
        ]
    )
    tris = np.array([[0, 1, 2], [0, 2, 3]])
    return pts, tris


# ---------------------------------------------------------------------------
# KNW
# ---------------------------------------------------------------------------

_DEFAULT_KNW_SEGMENTS: tuple[tuple[int, int, int, float, float], ...] = (
    (0xF8, 4, 13, 0.01, -0.4),
    (0x108, 13, 28, -0.02, 0.8),
    (0x208, 28, 4, 0.0, 1.6),  # closes the loop
)


def build_knw(
    *,
    version: int = 0x0700,
    build_stamp: bytes = b"\x01\x02\x03\x04",
    ai_seed: int = 12345,
    lap_factor: float = 0.5,
    sm_a: float = 60.0,
    sm_b: float = 50.0,
    car_constant: float = 42.0,
    pth_nodes: int = 100,
    segments: Sequence[tuple[int, int, int, float, float]] | None = None,
) -> bytes:
    """Pack a ``.knw`` file. ``segments`` items: ``(flags, node_start, node_end, delta, lateral)``."""
    if segments is None:
        segments = _DEFAULT_KNW_SEGMENTS
    packed = (pth_nodes & 0xFFFF) | ((len(segments) & 0xFFFF) << 16)
    out = bytearray()
    out += b"LFSKNW"
    out += struct.pack("<H", version)
    out += build_stamp
    out += struct.pack("<IffffI", ai_seed, lap_factor, sm_a, sm_b, car_constant, packed)
    for flags, n_start, n_end, delta, lat in segments:
        out += struct.pack("<IIIIff", 0, flags, n_start, n_end, delta, lat)
    return bytes(out)


# ---------------------------------------------------------------------------
# PIN
# ---------------------------------------------------------------------------


def build_pin(layout_count: int, xmin: float, xmax: float, ymin: float, ymax: float) -> bytes:
    """Pack a 32-byte ``.pin`` file (layout count + world bounding box)."""
    return (
        b"LFSPIN"
        + b"\x00" * 6
        + struct.pack("<I", layout_count)
        + struct.pack(
            "<4i", _fixed_trunc(xmin), _fixed_trunc(xmax), _fixed_trunc(ymin), _fixed_trunc(ymax)
        )
    )


def _fixed_trunc(v: float) -> int:
    return int(v * FIXED_POINT)
