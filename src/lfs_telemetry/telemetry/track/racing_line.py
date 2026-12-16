"""Geometric racing-line and quasi-static target-speed estimation.

Honest scope
------------
The PTH centerline is the LFS *AI driving line*, not an optimised racing
line. From the per-node geometry (position, tangent, width, radius) we can
derive two physically meaningful quantities:

1. **Target speed v(s)** — the maximum speed a vehicle can carry at every
   node assuming a quasi-static friction circle::

        v_max(s) = sqrt(mu_lat · g · |R(s)|)

   followed by a backward pass to limit braking deceleration to
   ``mu_long · g`` and a forward pass to limit traction acceleration to the
   same bound (standard QSS lap-time approximation).

2. **Heuristic geometric racing line** — for each turn segment (left or
   right, classified by :func:`lfs_telemetry.telemetry.track.enrich.segment_track`) we set a
   lateral offset relative to the centerline that goes from the *outside*
   edge at entry, hits the *inside* edge at the apex, and returns to the
   outside at exit. Straight segments interpolate linearly between
   neighbouring turn offsets. The resulting offset profile is then
   smoothed with a Gaussian filter so the line stays continuous.

This is **not** a minimum-curvature optimal trajectory — that would
require a constrained QP over the lateral offsets. It is a sensible
visual reference and a starting point for the velocity profile.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.ndimage import gaussian_filter1d

from ..constants import GRAVITY
from .enrich import TrackSegment
from .knw import KnwInfo
from .pth import TrackProfile

# ---------------------------------------------------------------------------
# Track edges
# ---------------------------------------------------------------------------


def _unit_normals_xy(profile: TrackProfile) -> np.ndarray:
    """Per-node unit normal in the XY plane, pointing **left** of travel.

    LFS uses a right-handed frame (X east, Y north, Z up). Rotating the XY
    tangent (dx, dy) by +90° gives (-dy, dx), the left-hand normal.
    """
    tan = profile.direction[:, :2].astype(float)
    norm = np.linalg.norm(tan, axis=1, keepdims=True)
    norm = np.where(norm < 1e-9, 1.0, norm)
    tan = tan / norm
    left = np.column_stack([-tan[:, 1], tan[:, 0]])
    return left


def compute_edges(profile: TrackProfile) -> tuple[np.ndarray, np.ndarray]:
    """Return ``(left_edge, right_edge)`` arrays of shape ``(N, 2)``.

    Each edge is the centerline shifted along the lateral normal using the
    per-side asymmetric drive limits stored in the PTH:
    ``left_edge = center + drive_right_m * n``  (LFS-right side, n points left
    in our convention so we use ``drive_right_m`` which is positive),
    ``right_edge = center + drive_left_m * n`` (``drive_left_m`` is negative).
    Separation equals ``drive_right_m - drive_left_m`` = ``profile.width``.
    """
    n = _unit_normals_xy(profile)
    center_xy = profile.pos[:, :2]
    left = center_xy + n * profile.drive_right_m[:, None]
    right = center_xy + n * profile.drive_left_m[:, None]
    return left, right


# ---------------------------------------------------------------------------
# Quasi-static target speed
# ---------------------------------------------------------------------------


def compute_target_speed(
    profile: TrackProfile,
    *,
    mu_lat: float = 1.4,
    mu_long: float = 1.2,
    v_cap_ms: float = 80.0,
    g: float = GRAVITY,
    mu_lat_aero_k: float = 0.0,
) -> np.ndarray:
    """Quasi-static target speed (m/s) at every centerline node.

    The result is the elementwise minimum of:
      * cornering limit ``sqrt(mu_lat(v) · g · |R|)`` (capped at ``v_cap_ms``);
      * a backward sweep limiting braking by ``mu_long·g``;
      * a forward sweep limiting traction by ``mu_long·g``.

    When ``mu_lat_aero_k > 0``, μ_lat grows linearly with v² (downforce
    model). The cornering limit is then resolved by fixed-point iteration
    so the speed used to compute the effective μ matches the speed it
    yields.
    """
    s = profile.s.astype(float)
    radius = np.abs(profile.radius_m).astype(float)
    n = len(s)
    if n < 2:
        return np.zeros(n)

    # Cornering limit. With aero, solve v² = μ(v)·g·R = (μ0 + k·v²)·g·R
    #  → v² (1 - k·g·R) = μ0·g·R  → v² = μ0·g·R / (1 - k·g·R)
    # Fall back to constant-μ formula when k=0 or denominator non-positive.
    if mu_lat_aero_k > 0.0:
        denom = 1.0 - mu_lat_aero_k * g * radius
        v_corner = np.where(
            denom > 1e-6,
            np.sqrt(np.maximum(mu_lat * g * radius / np.maximum(denom, 1e-6), 0.0)),
            v_cap_ms,
        )
    else:
        v_corner = np.sqrt(mu_lat * g * radius)
    v_corner = np.minimum(v_corner, v_cap_ms)

    # Treat as cyclic if the path closes back on itself (start ≈ end).
    closed = bool(np.linalg.norm(profile.pos[0, :2] - profile.pos[-1, :2]) < 5.0)

    ds = np.diff(s)
    ds = np.append(ds, ds[-1])  # length n
    a_long = mu_long * g

    # --- Backward pass (braking): walk the path in reverse so v[i] does
    #     not exceed what we can decelerate to from v[i+1].
    v_brake = v_corner.copy()
    iters = 2 if closed else 1
    for _ in range(iters):
        for i in range(n - 2, -1, -1):
            v_brake[i] = min(v_brake[i], np.sqrt(v_brake[i + 1] ** 2 + 2 * a_long * ds[i]))

    # --- Forward pass (traction).
    v_acc = v_brake.copy()
    for _ in range(iters):
        for i in range(1, n):
            v_acc[i] = min(v_acc[i], np.sqrt(v_acc[i - 1] ** 2 + 2 * a_long * ds[i - 1]))

    return v_acc


# ---------------------------------------------------------------------------
# Heuristic geometric racing line
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class RacingLine:
    """Per-node racing-line offset and absolute (X, Y) coordinates."""

    profile: TrackProfile
    offset_m: np.ndarray  # (N,) lateral offset; +left, -right
    line_xy: np.ndarray  # (N, 2)


def compute_geometric_line(
    profile: TrackProfile,
    segments: list[TrackSegment],
    *,
    edge_margin_m: float = 0.4,
    smooth_nodes: float = 6.0,
) -> RacingLine:
    """Build a smoothed outside-apex-outside line through the segments.

    For each turn segment:
      * "left" turn  (curvature > 0) → outside is the **right** edge,
        inside is the **left** edge. Offset goes ``-half_w → +half_w → -half_w``.
      * "right" turn (curvature < 0) → mirrored.
      * "straight" → offset is linearly interpolated between the surrounding
        turn-exit and turn-entry offsets.

    Offsets are clipped to ``±(half_width − edge_margin_m)`` and the final
    profile is smoothed with a Gaussian filter of width ``smooth_nodes``.
    """
    n = profile.s.size
    half_w = profile.width / 2.0
    max_offset = np.maximum(half_w - edge_margin_m, 0.0)

    target_offset = np.full(n, np.nan)

    if not segments:
        line_xy = profile.pos[:, :2].copy()
        return RacingLine(profile=profile, offset_m=np.zeros(n), line_xy=line_xy)

    # Pin offsets at segment start/middle/end for turn segments.
    for seg in segments:
        i0, i1 = seg.node_start, seg.node_end
        if seg.kind == "straight":
            continue
        # Inside is +1 for left turn, -1 for right turn.
        inside_sign = +1.0 if seg.kind == "left" else -1.0
        outside_sign = -inside_sign
        mid = (i0 + i1) // 2
        target_offset[i0] = outside_sign * max_offset[i0]
        target_offset[mid] = inside_sign * max_offset[mid]
        target_offset[i1] = outside_sign * max_offset[i1]

    # Anchor straights with 0 offset midpoint to avoid flat-line drift.
    for seg in segments:
        if seg.kind != "straight":
            continue
        i0, i1 = seg.node_start, seg.node_end
        if i1 - i0 < 4:
            continue
        mid = (i0 + i1) // 2
        if np.isnan(target_offset[mid]):
            target_offset[mid] = 0.0

    # Linear interpolation across NaN gaps over the s axis.
    s = profile.s
    finite = ~np.isnan(target_offset)
    offsets = np.zeros(n) if finite.sum() < 2 else np.interp(s, s[finite], target_offset[finite])

    # Smooth to remove kinks (units = nodes, not metres).
    if smooth_nodes > 0:
        offsets = gaussian_filter1d(offsets, sigma=float(smooth_nodes), mode="nearest")

    # Re-clip after smoothing.
    offsets = np.clip(offsets, -max_offset, max_offset)

    # Place along left-hand normal (positive = left).
    left_n = _unit_normals_xy(profile)
    line_xy = profile.pos[:, :2] + left_n * offsets[:, None]

    return RacingLine(profile=profile, offset_m=offsets, line_xy=line_xy)


# ---------------------------------------------------------------------------
# Canonical .knw-derived racing line (per car, from LFS AI knowledge data)
# ---------------------------------------------------------------------------


def compute_knw_line(
    profile: TrackProfile,
    knw: KnwInfo,
    *,
    smooth_nodes: float = 1.0,
    edge_margin_m: float | None = 0.2,
) -> RacingLine:
    """Build a per-node racing line from a parsed ``.knw`` AI knowledge file.

    The ``.knw`` chain describes the line the LFS AI drives with one car
    as records ``(node_start, node_end, lateral_offset_m)``. The format is
    not published; this reading was chosen by asking, over the 1718 files
    of an LFS 0.8 install, which one keeps the line inside the drivable
    corridor ``[drive_left, drive_right]`` of the PTH:

    * The node ids are **raw PTH node ids** (the header node count equals
      the PTH main-path count in every file), not rows of the profile,
      which starts at the finish line. They are mapped through
      :meth:`TrackProfile.rows_of_nodes`.
    * The lateral offset is **positive to the right** of the PTH line,
      like the PTH limits.
    * It is the target at the segment's **end node**, reached linearly
      from the previous target. The segment boundaries are the turn-in,
      apex and exit nodes; read this way, the FBM line at every apex of
      BL1 is 1.9 to 3 m inside the inner drive limit.

    Share of nodes inside the corridor on the 87 closed layouts (879,638
    node checks): 99.95 % with this reading, against 99.2 % with the
    offset placed at the segment midpoint, 95.8 % at its start node and
    90.3 % with the sign flipped. Holding the offset constant over each
    segment gives 96.8 % with raw ids and positive-right, and 92.7 % with
    profile rows and positive-left, which is what this function assumed
    before.

    The targets are interpolated over arc length (periodically on a closed
    path only), lightly smoothed over ``smooth_nodes`` nodes to round the
    kinks at the targets, and clipped to ``±(half_width − edge_margin_m)``
    (``edge_margin_m=None`` skips the clip).

    Raises :class:`ValueError` when the ``.knw`` was not made for this
    path: its node count differs from the main-path node count, or a
    segment names a node that does not exist.

    The returned ``offset_m`` follows :class:`RacingLine`: positive =
    **left** of travel, i.e. the opposite sign of the file.
    """
    n = int(profile.s.size)
    if n < 2 or not knw.segments:
        line_xy = profile.pos[:, :2].copy()
        return RacingLine(profile=profile, offset_m=np.zeros(n), line_xy=line_xy)

    if knw.pth_node_count != n:
        raise ValueError(
            f"KNW {knw.layout or '?'}_{knw.car or '?'} was made for a path of "
            f"{knw.pth_node_count} nodes, but {profile.name or 'this path'} has {n} "
            "main nodes: the two files do not belong together"
        )

    s = profile.s.astype(float)
    # One target per segment, at its end node (raw id -> profile row).
    rows = profile.rows_of_nodes([seg.node_end for seg in knw.segments])
    targets_right = np.asarray([seg.lateral_offset_m for seg in knw.segments], dtype=float)
    # Later records win if two segments end on the same node.
    _, last = np.unique(rows[::-1], return_index=True)
    keep = np.sort(rows.size - 1 - last)
    anchor_s = s[rows[keep]]
    anchor_o = targets_right[keep]
    order = np.argsort(anchor_s)
    anchor_s, anchor_o = anchor_s[order], anchor_o[order]

    if profile.closed:
        offsets_right = np.interp(s, anchor_s, anchor_o, period=float(profile.lap_length_m))
    else:
        # Open path: hold the first / last target beyond the ends.
        offsets_right = np.interp(s, anchor_s, anchor_o)

    if smooth_nodes > 0:
        offsets_right = gaussian_filter1d(
            offsets_right,
            sigma=float(smooth_nodes),
            mode="wrap" if profile.closed else "nearest",
        )

    if edge_margin_m is not None:
        max_offset = np.maximum(profile.width / 2.0 - edge_margin_m, 0.0)
        offsets_right = np.clip(offsets_right, -max_offset, max_offset)

    offsets = -offsets_right  # RacingLine offsets are positive to the left
    left_n = _unit_normals_xy(profile)
    line_xy = profile.pos[:, :2] + left_n * offsets[:, None]
    return RacingLine(profile=profile, offset_m=offsets, line_xy=line_xy)
