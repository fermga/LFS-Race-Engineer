"""Geometric racing-line and friction-limited target-speed estimation.

Honest scope
------------
The PTH centerline is the LFS *AI driving line*, not an optimised racing
line. From the per-node geometry (position, tangent, width, radius) we can
derive two physically meaningful quantities:

1. **Target speed v(s)** — a friction-only *upper bound* on the speed at
   every node: the cornering limit::

        v_max(s) = sqrt(mu_lat · g · |R(s)|)

   lowered by a backward sweep that limits braking to ``mu_long · g`` and
   a forward sweep that limits acceleration to the same figure. The
   lateral and longitudinal limits are applied independently (this is not
   a friction circle), and there is no engine power, drag, slope or
   banking in it; see :func:`compute_target_speed`.

2. **Heuristic geometric racing line** — for each turn segment (left or
   right, classified by :func:`lfs_telemetry.telemetry.track.enrich.segment_track`) the
   line goes from the *outside* edge of the drivable corridor at entry to
   the *inside* edge at the apex and back to the outside at exit. Long
   straights are anchored on the middle of the corridor. The resulting
   offset profile is then smoothed with a Gaussian filter so the line
   stays continuous.

This is **not** a minimum-curvature optimal trajectory — that would
require a constrained QP over the lateral offsets. It is a sensible
visual reference and a starting point for the velocity profile.

Sign convention
---------------
Every lateral offset here is measured from the PTH line along the node's
cross-section and is **positive to the right** of the direction of
travel, like the PTH limits themselves (``drive_left_m <= 0``,
``drive_right_m >= 0``). The PTH line is the AI's nominal line, not the
middle of the road: limits such as ``-2.1 / +14.1`` are normal, so
anything "centred" has to be centred on the corridor, never on the line.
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


def _unit_right_normals_xy(profile: TrackProfile) -> np.ndarray:
    """Per-node unit normal in the XY plane, pointing **right** of travel.

    LFS uses a right-handed frame (X east, Y north, Z up). Rotating the XY
    tangent (dx, dy) by -90° gives (dy, -dx), the right-hand normal.
    """
    tan = profile.direction[:, :2].astype(float)
    norm = np.linalg.norm(tan, axis=1, keepdims=True)
    norm = np.where(norm < 1e-9, 1.0, norm)
    tan = tan / norm
    return np.column_stack([tan[:, 1], -tan[:, 0]])


def offsets_to_xy(profile: TrackProfile, offset_m: np.ndarray | float) -> np.ndarray:
    """World ``(x, y)`` of the points ``offset_m`` to the right of each node."""
    off = np.broadcast_to(np.asarray(offset_m, dtype=float), (profile.pos.shape[0],))
    return profile.pos[:, :2] + _unit_right_normals_xy(profile) * off[:, None]


def compute_edges(profile: TrackProfile) -> tuple[np.ndarray, np.ndarray]:
    """Return ``(left_edge, right_edge)`` arrays of shape ``(N, 2)``.

    Each edge is the PTH line shifted along the node's cross-section by
    its drive limit: ``drive_left_m`` (negative) puts the left edge on the
    left of the direction of travel and ``drive_right_m`` (positive) the
    right edge on the right. Their separation is ``profile.width``.
    """
    return offsets_to_xy(profile, profile.drive_left_m), offsets_to_xy(
        profile, profile.drive_right_m
    )


def corridor_bounds(
    profile: TrackProfile, edge_margin_m: float = 0.0
) -> tuple[np.ndarray, np.ndarray]:
    """Lateral range ``(lo, hi)`` a line may use at every node.

    ``lo = drive_left + margin`` and ``hi = drive_right - margin``, per
    side. Where the corridor is narrower than two margins both collapse
    onto its middle.
    """
    lo = profile.drive_left_m + edge_margin_m
    hi = profile.drive_right_m - edge_margin_m
    mid = 0.5 * (profile.drive_left_m + profile.drive_right_m)
    pinched = lo > hi
    return np.where(pinched, mid, lo), np.where(pinched, mid, hi)


# ---------------------------------------------------------------------------
# Friction-limited target speed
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
    """Friction-limited target speed (m/s) at every node: an upper bound.

    Three limits, the lowest of which applies at each node:
      * cornering: ``sqrt(mu_lat(v) · g · |R|)``, capped at ``v_cap_ms``;
      * braking: a backward sweep, so that the speed can be shed at
        ``mu_long · g`` before the next slower node;
      * traction: a forward sweep, so that the speed can be gained at
        ``mu_long · g`` from the previous slower node.

    On a closed profile both sweeps run round the lap, over the closing
    segment like over any other, so the speed is consistent across the
    finish line: the last node brakes for whatever follows row 0. On an
    open profile they stop at the two ends.

    What the model is not. The lateral and longitudinal limits are
    independent — it is not a friction circle, full braking is allowed at
    the cornering limit — and it knows nothing about engine power, drag,
    slope or banking. It therefore reaches ``v_cap_ms`` on most straights
    and overestimates every car there; read it as "the tyres would allow
    this much", and use it to compare places on a track, not as a lap-time
    prediction.

    With ``mu_lat_aero_k > 0`` the lateral grip grows with speed,
    ``mu_lat(v) = mu_lat + k · v²`` (downforce). The cornering limit then
    has the closed form ``v² = mu_lat · g · R / (1 − k · g · R)``; where the
    denominator is not positive, grip grows faster than the demand and the
    corner is limited by ``v_cap_ms`` only.
    """
    n = int(profile.s.size)
    if n < 2:
        return np.zeros(n)
    radius = np.abs(profile.radius_m).astype(float)

    # Cornering limit. With aero: v² = (μ0 + k·v²)·g·R  →  v² = μ0·g·R / (1 − k·g·R).
    if mu_lat_aero_k > 0.0:
        denom = 1.0 - mu_lat_aero_k * g * radius
        v_corner = np.where(
            denom > 1e-6,
            np.sqrt(np.maximum(mu_lat * g * radius / np.maximum(denom, 1e-6), 0.0)),
            v_cap_ms,
        )
    else:
        v_corner = np.sqrt(mu_lat * g * radius)
    v = np.minimum(v_corner, v_cap_ms)

    # ds[i] = distance from node i to the next one; the last entry is the
    # closing segment of a loop (0 on an open path, where it is not used).
    ds = profile.segment_lengths_m
    two_a = 2.0 * mu_long * g

    if profile.closed:
        # The slowest node is never lowered by either sweep, so starting
        # from it one trip round the lap settles every other node.
        start = int(np.argmin(v))
        for step in range(1, n):  # braking: walk backwards from it
            i = (start - step) % n
            nxt = (i + 1) % n
            v[i] = min(v[i], float(np.sqrt(v[nxt] ** 2 + two_a * ds[i])))
        for step in range(1, n):  # traction: walk forwards from it
            i = (start + step) % n
            prev = (i - 1) % n
            v[i] = min(v[i], float(np.sqrt(v[prev] ** 2 + two_a * ds[prev])))
    else:
        for i in range(n - 2, -1, -1):  # braking
            v[i] = min(v[i], float(np.sqrt(v[i + 1] ** 2 + two_a * ds[i])))
        for i in range(1, n):  # traction
            v[i] = min(v[i], float(np.sqrt(v[i - 1] ** 2 + two_a * ds[i - 1])))
    return v


# ---------------------------------------------------------------------------
# Heuristic geometric racing line
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class RacingLine:
    """Per-node racing-line offset and absolute (X, Y) coordinates."""

    profile: TrackProfile
    offset_m: np.ndarray  # (N,) lateral offset from the PTH line; + right, - left
    line_xy: np.ndarray  # (N, 2)


def _interpolate_targets(
    profile: TrackProfile, target: np.ndarray, smooth_nodes: float
) -> np.ndarray:
    """Fill the NaN gaps of ``target`` along the path and smooth the result.

    The interpolation and the filter wrap round the lap on a closed path
    and stop at the ends of an open one (the first and last pins are held).
    """
    s = profile.s.astype(float)
    pinned = ~np.isnan(target)
    if not pinned.any():
        return np.zeros(s.size)
    if profile.closed:
        offsets = np.interp(s, s[pinned], target[pinned], period=float(profile.lap_length_m))
    else:
        offsets = np.interp(s, s[pinned], target[pinned])
    # Smooth to remove kinks (units = nodes, not metres).
    if smooth_nodes > 0:
        offsets = gaussian_filter1d(
            offsets, sigma=float(smooth_nodes), mode="wrap" if profile.closed else "nearest"
        )
    return offsets


def compute_geometric_line(
    profile: TrackProfile,
    segments: list[TrackSegment],
    *,
    edge_margin_m: float = 0.4,
    smooth_nodes: float = 6.0,
) -> RacingLine:
    """Build a smoothed outside-apex-outside line through the segments.

    The line is laid out inside the drivable corridor
    ``[drive_left + margin, drive_right - margin]`` (see
    :func:`corridor_bounds`), not symmetrically around the PTH line:

      * "left" turn  (curvature > 0) → the inside is the **left** limit of
        the corridor and the outside the **right** one. The line is pinned
        on the outside at the first node, on the inside at the middle node
        and on the outside again at the last node.
      * "right" turn (curvature < 0) → mirrored.
      * "straight" of five nodes or more → pinned on the middle of the
        corridor at its middle node.

    The pins are joined linearly over arc length — round the lap on a
    closed path — smoothed with a Gaussian filter of ``smooth_nodes`` nodes
    and clipped to the corridor again, so the line never leaves it.
    Offsets are positive to the right.
    """
    n = profile.s.size
    if not segments or n == 0:
        line_xy = profile.pos[:, :2].copy()
        return RacingLine(profile=profile, offset_m=np.zeros(n), line_xy=line_xy)

    lo, hi = corridor_bounds(profile, edge_margin_m)
    middle = 0.5 * (profile.drive_left_m + profile.drive_right_m)
    target_offset = np.full(n, np.nan)

    # Pin offsets at segment start/middle/end for turn segments. A segment
    # may run across the finish line, so take its ends and middle from the
    # segment, not from index arithmetic.
    for seg in segments:
        if seg.kind == "straight":
            continue
        i0, mid, i1 = seg.node_start, seg.middle_node, seg.node_end
        inside, outside = (lo, hi) if seg.kind == "left" else (hi, lo)
        target_offset[i0] = outside[i0]
        target_offset[mid] = inside[mid]
        target_offset[i1] = outside[i1]

    # Anchor long straights on the middle of the road so the line does not
    # run from one corner's exit straight to the next one's entry.
    for seg in segments:
        if seg.kind != "straight" or seg.num_nodes < 5:
            continue
        mid = seg.middle_node
        if np.isnan(target_offset[mid]):
            target_offset[mid] = middle[mid]

    offsets = _interpolate_targets(profile, target_offset, smooth_nodes)
    # The pins are inside the corridor, but smoothing and interpolation
    # across a narrowing can push the line out again.
    offsets = np.clip(offsets, lo, hi)
    return RacingLine(profile=profile, offset_m=offsets, line_xy=offsets_to_xy(profile, offsets))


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
    kinks at the targets, and clipped per side to the drivable corridor
    ``[drive_left + edge_margin_m, drive_right − edge_margin_m]``
    (``edge_margin_m=None`` skips the clip).

    Raises :class:`ValueError` when the ``.knw`` was not made for this
    path: its node count differs from the main-path node count, or a
    segment names a node that does not exist.

    The returned ``offset_m`` is positive to the right, like the file.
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
        offsets = np.interp(s, anchor_s, anchor_o, period=float(profile.lap_length_m))
    else:
        # Open path: hold the first / last target beyond the ends.
        offsets = np.interp(s, anchor_s, anchor_o)

    if smooth_nodes > 0:
        offsets = gaussian_filter1d(
            offsets,
            sigma=float(smooth_nodes),
            mode="wrap" if profile.closed else "nearest",
        )

    if edge_margin_m is not None:
        offsets = np.clip(offsets, *corridor_bounds(profile, edge_margin_m))

    return RacingLine(profile=profile, offset_m=offsets, line_xy=offsets_to_xy(profile, offsets))
