"""Spatial join: telemetry CSV ↔ track geometry from PTH.

Projects every telemetry position onto the path drawn by the (X, Y)
centerline nodes of an LFS track and augments the DataFrame with
track-relative columns, interpolated between the two nodes of the
segment the sample falls on:

    track_node       int    nearest centerline node index (-1 = no position)
    track_s_m        float  arc length along the path (m)
    slope_local      float  local slope (%)
    radius_local     float  local turning radius (m)  (clipped at 1e6)
    curvature_local  float  signed curvature (1/m)    (+ left)
    width_local      float  total drivable width (m)
    drive_left_local  float PTH drive-edge offset, left  (≤ 0, m)
    drive_right_local float PTH drive-edge offset, right (≥ 0, m)
    limit_left_local  float PTH outer-limit offset, left  (≤ 0, m)
    limit_right_local float PTH outer-limit offset, right (≥ 0, m)
    track_offset_m   float  signed distance to the centerline (m),
                            positive to the right of travel

Usage
-----

>>> from lfs_telemetry.telemetry.track.pth import parse_pth, compute_profile
>>> from lfs_telemetry.telemetry.track.enrich import enrich_dataframe
>>> path = parse_pth("C:/LFS/data/smx/BL1.pth")
>>> profile = compute_profile(path)
>>> df = enrich_dataframe(df, profile)
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path as _Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from .pin import PinInfo
from .pin import load_all as _load_pins
from .projection import PathProjection, PathProjector
from .pth import (
    DEFAULT_SMX_DIR,
    TrackProfile,
    compute_profile,
    list_path_files,
    parse_pth,
)

# Map smx_dir -> {env: PinInfo}. Built lazily per directory.
_PIN_CACHE: dict[_Path, dict[str, PinInfo]] = {}


def _pins_for(smx_dir: _Path) -> dict[str, PinInfo]:
    key = _Path(smx_dir).resolve()
    if key not in _PIN_CACHE:
        try:
            _PIN_CACHE[key] = _load_pins(smx_dir)
        except (OSError, ValueError):
            # SMX dir missing or PINs malformed — cache empty result.
            _PIN_CACHE[key] = {}
    return _PIN_CACHE[key]


@dataclass(slots=True)
class TrackIndex:
    """Spatial index over a profile's (X, Y) centerline."""

    profile: TrackProfile
    projector: PathProjector

    @classmethod
    def from_profile(cls, profile: TrackProfile) -> TrackIndex:
        if profile.pos.shape[0] == 0:
            raise ValueError(f"profile {profile.name!r} has no nodes")
        xy = profile.pos[:, :2]
        return cls(profile=profile, projector=PathProjector(xy, closed=profile.closed))

    @classmethod
    def from_pth(cls, pth_path: str | _Path) -> TrackIndex:
        return cls.from_profile(compute_profile(parse_pth(pth_path)))

    @property
    def tree(self) -> cKDTree:
        """KD-tree over the node positions."""
        return self.projector.tree

    def project(self, x: np.ndarray, y: np.ndarray) -> PathProjection:
        """Project each (x, y) point onto the path (see :class:`PathProjector`)."""
        return self.projector.project(x, y)

    def query(self, x: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Return (nearest node index, distance to the centerline) per point.

        The distance is to the path, not to the node. Points with a
        non-finite coordinate get ``-1`` and NaN.
        """
        proj = self.projector.project(x, y)
        return proj.node, proj.distance_m


def enrich_dataframe(df: pd.DataFrame, profile: TrackProfile) -> pd.DataFrame:
    """Return a copy of *df* augmented with track-relative columns.

    Requires ``pos_x`` and ``pos_y`` columns (LFS world frame, metres).
    Each sample is projected onto the path and the per-node values are
    interpolated there; ``track_offset_m`` is signed, positive to the
    right of the direction of travel. Rows without a finite position get
    NaN (``-1`` for ``track_node``).
    """
    if "pos_x" not in df.columns or "pos_y" not in df.columns:
        raise KeyError("dataframe needs 'pos_x' and 'pos_y' columns")
    if profile.pos.shape[0] == 0:
        raise ValueError(f"profile {profile.name!r} has no nodes")

    proj = TrackIndex.from_profile(profile).project(
        df["pos_x"].to_numpy(dtype=float), df["pos_y"].to_numpy(dtype=float)
    )
    ok = proj.valid
    curvature = proj.lerp(profile.curvature_1_per_m)
    abs_k = np.abs(curvature)
    radius = np.where(abs_k > 1e-6, 1.0 / np.maximum(abs_k, 1e-12), 1e6)
    s = proj.along(profile.s, profile.segment_lengths_m)
    if profile.closed and profile.lap_length_m > 0.0:
        s = np.where(s >= profile.lap_length_m, s - profile.lap_length_m, s)

    out = df.copy()
    out["track_node"] = proj.node
    out["track_s_m"] = s
    out["slope_local"] = proj.lerp(profile.slope_pct)
    out["curvature_local"] = curvature
    out["radius_local"] = np.where(ok, radius, np.nan)
    out["width_local"] = proj.lerp(profile.width)
    out["drive_left_local"] = proj.lerp(profile.drive_left_m)
    out["drive_right_local"] = proj.lerp(profile.drive_right_m)
    out["limit_left_local"] = proj.lerp(profile.limit_left_m)
    out["limit_right_local"] = proj.lerp(profile.limit_right_m)
    out["track_offset_m"] = proj.offset_m
    # Optional BVH-derived barriers (populated by
    # ``geom3d.enrich_profile_with_smx``). When present, expose a
    # per-sample margin-to-wall channel so it shows up in ChartsDock
    # alongside the standard track-relative columns.
    if profile.barrier_left_m is not None:
        out["barrier_left_local"] = proj.lerp(profile.barrier_left_m)
    if profile.barrier_right_m is not None:
        out["barrier_right_local"] = proj.lerp(profile.barrier_right_m)
    if profile.barrier_left_m is not None and profile.barrier_right_m is not None:
        out["margin_to_wall_m"] = np.minimum(
            proj.lerp(profile.barrier_left_m), proj.lerp(profile.barrier_right_m)
        )
    if profile.effective_width_m is not None:
        out["effective_width_local"] = proj.lerp(profile.effective_width_m)
    return out


def enrich_csv(
    in_csv: str | _Path, profile: TrackProfile, out_csv: str | _Path | None = None
) -> _Path:
    """Read *in_csv*, enrich with track columns, write to *out_csv* (or
    ``<stem>_enriched.csv`` next to it)."""
    in_p = _Path(in_csv)
    out_p = _Path(out_csv) if out_csv else in_p.with_name(f"{in_p.stem}_enriched{in_p.suffix}")
    df = pd.read_csv(in_p)
    enriched = enrich_dataframe(df, profile)
    enriched.to_csv(out_p, index=False)
    return out_p


# ---------------------------------------------------------------------------
# Segment generation
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class TrackSegment:
    """One physical segment of the track: a straight or a bend.

    ``node_start`` and ``node_end`` are rows of the profile, inclusive. On
    a closed profile one segment may run across the finish line: it then
    has ``node_start > node_end`` (:attr:`wraps`) and covers the rows from
    ``node_start`` to the end of the lap followed by rows 0 to
    ``node_end``. Use :meth:`node_indices` instead of slicing.
    """

    index: int
    kind: str  # "straight" | "left" | "right"
    s_start_m: float  # arc length of the first node (> s_end_m when it wraps)
    s_end_m: float  # arc length of the last node
    length_m: float  # from the first node to the last one, along the track
    node_start: int
    node_end: int  # inclusive
    mean_radius_m: float  # 1 / |mean curvature|, capped at 1e6
    mean_slope_pct: float
    mean_curvature: float
    num_nodes: int

    @property
    def wraps(self) -> bool:
        """True when the segment runs across the finish line of a closed lap."""
        return self.node_start > self.node_end

    def node_indices(self) -> np.ndarray:
        """Rows of the profile in the segment, in driving order."""
        if not self.wraps:
            return np.arange(self.node_start, self.node_end + 1, dtype=np.int64)
        # Rows node_start..N-1 then 0..node_end; N follows from the count.
        n_total = self.node_start + self.num_nodes - self.node_end - 1
        return np.concatenate(
            [
                np.arange(self.node_start, n_total, dtype=np.int64),
                np.arange(0, self.node_end + 1, dtype=np.int64),
            ]
        )

    @property
    def middle_node(self) -> int:
        """Row in the middle of the segment (the apex of a bend)."""
        return int(self.node_indices()[(self.num_nodes - 1) // 2])


def _merge_short_runs(
    runs: list[tuple[str, int, int]],
    run_length: Callable[[int, int], float],
    *,
    cyclic: bool,
    min_length_m: float,
) -> list[tuple[str, int, int]]:
    """Absorb runs shorter than ``min_length_m`` until none is left.

    A run is ``(kind, first_node, node_count)``; consecutive runs are
    neighbours, and so are the last and the first when ``cyclic``. The
    shortest run goes first. Between two neighbours of the same kind it
    joins them into one run; otherwise it is absorbed by the run before it
    (by the run after it at the start of an open path).
    """
    runs = list(runs)
    while len(runs) > 1:
        lengths = [run_length(first, count) for _, first, count in runs]
        i = int(np.argmin(lengths))  # ties: the first one along the lap
        if lengths[i] >= min_length_m:
            break
        m = len(runs)
        prev = (i - 1) % m if (cyclic or i > 0) else None
        nxt = (i + 1) % m if (cyclic or i < m - 1) else None
        count_i = runs[i][2]
        if prev is not None and nxt is not None and prev != nxt and runs[prev][0] == runs[nxt][0]:
            kind, first, count = runs[prev]
            merged = (kind, first, count + count_i + runs[nxt][2])
            drop = {i, nxt}
            runs[prev] = merged
            runs = [r for j, r in enumerate(runs) if j not in drop]
        elif prev is not None:
            kind, first, count = runs[prev]
            runs[prev] = (kind, first, count + count_i)
            del runs[i]
        else:
            assert nxt is not None
            kind, _, count = runs[nxt]
            runs[nxt] = (kind, runs[i][1], count + count_i)
            del runs[i]
    return runs


def segment_track(
    profile: TrackProfile,
    *,
    straight_radius_m: float = 250.0,
    min_segment_m: float = 25.0,
) -> list[TrackSegment]:
    """Split a track profile into physical segments by curvature regime.

    A node is classified as ``straight`` when ``|R| > straight_radius_m``,
    otherwise ``left`` (curvature > 0) or ``right`` (curvature < 0), and
    consecutive nodes of the same kind form a segment. On a closed profile
    the lap is a ring: the nodes either side of the finish line are
    neighbours too, so the start/finish straight is one segment and not
    two halves.

    Segments shorter than ``min_segment_m`` are then absorbed, shortest
    first, until none is left: one lying between two segments of the same
    kind joins them into a single segment, any other goes to the segment
    before it. No two neighbouring segments of the result share a kind.

    Segment 0 is the one containing row 0; the others follow in driving
    order.
    """
    n = int(profile.s.size)
    if n < 2:
        return []
    s = profile.s
    r = profile.radius_m
    k = profile.curvature_1_per_m
    slope = profile.slope_pct
    closed = bool(profile.closed)
    lap = float(profile.lap_length_m)

    kind_per_node = np.where(
        np.abs(r) > straight_radius_m,
        "straight",
        np.where(k > 0, "left", "right"),
    )

    # Runs of equal kind in row order, as (kind, first node, node count).
    change = np.flatnonzero(kind_per_node[1:] != kind_per_node[:-1]) + 1
    firsts = np.concatenate(([0], change))
    counts = np.diff(np.concatenate((firsts, [n])))
    runs = [(str(kind_per_node[f]), int(f), int(c)) for f, c in zip(firsts, counts, strict=True)]
    # On a ring the last run continues into the first one.
    if closed and len(runs) > 1 and runs[0][0] == runs[-1][0]:
        kind, first, count = runs[-1]
        runs = [(kind, first, count + runs[0][2]), *runs[1:-1]]

    def run_length(first: int, count: int) -> float:
        if count >= n:
            return lap
        last = (first + count - 1) % n
        length = float(s[last] - s[first])
        return length + lap if last < first else length

    runs = _merge_short_runs(runs, run_length, cyclic=closed, min_length_m=min_segment_m)

    # Start with the run that contains row 0 (it may begin before the line).
    def holds_row_zero(run: tuple[str, int, int]) -> bool:
        _, first, count = run
        return first == 0 or first + count > n

    lead = next((i for i, run in enumerate(runs) if holds_row_zero(run)), 0)
    runs = runs[lead:] + runs[:lead]

    segments: list[TrackSegment] = []
    for index, (kind, first, count) in enumerate(runs):
        if count >= n:
            first, count = 0, n  # the whole lap is one segment
        rows = (first + np.arange(count)) % n
        last = int(rows[-1])
        mean_k = float(np.mean(k[rows]))
        segments.append(
            TrackSegment(
                index=index,
                kind=kind,
                s_start_m=float(s[first]),
                s_end_m=float(s[last]),
                length_m=run_length(first, count),
                node_start=int(first),
                node_end=last,
                mean_radius_m=float(1.0 / abs(mean_k)) if abs(mean_k) > 1e-6 else 1e6,
                mean_slope_pct=float(np.mean(slope[rows])),
                mean_curvature=mean_k,
                num_nodes=int(count),
            )
        )
    return segments


def segment_labels(segments: list[TrackSegment], n_nodes: int) -> tuple[np.ndarray, np.ndarray]:
    """Per-node ``(segment_id, segment_kind)`` arrays of length ``n_nodes``.

    Nodes outside every segment get ``-1`` and ``""``.
    """
    ids = np.full(n_nodes, -1, dtype=np.int64)
    kinds = np.full(n_nodes, "", dtype=object)
    for seg in segments:
        rows = seg.node_indices()
        rows = rows[rows < n_nodes]
        ids[rows] = seg.index
        kinds[rows] = seg.kind
    return ids, kinds


def assign_segment(df_enriched: pd.DataFrame, segments: list[TrackSegment]) -> pd.DataFrame:
    """Add ``segment_id`` and ``segment_kind`` columns to an enriched DataFrame.

    Assignment is by ``track_node`` index, which is robust regardless of how
    many laps the CSV covers. Rows without a node (``-1``) get ``-1`` / ``""``.
    """
    if "track_node" not in df_enriched.columns:
        raise KeyError("dataframe must be enriched first (missing 'track_node')")
    out = df_enriched.copy()
    if not segments:
        out["segment_id"] = -1
        out["segment_kind"] = ""
        return out

    nodes = df_enriched["track_node"].to_numpy().astype(np.int64)
    n_nodes = max(int(seg.node_indices().max()) for seg in segments) + 1
    seg_id_lut, seg_kind_lut = segment_labels(segments, n_nodes)
    known = (nodes >= 0) & (nodes < n_nodes)
    safe = np.where(known, nodes, 0)
    out["segment_id"] = np.where(known, seg_id_lut[safe], -1)
    out["segment_kind"] = np.where(known, seg_kind_lut[safe], "")
    return out


# ---------------------------------------------------------------------------
# Track auto-detection
# ---------------------------------------------------------------------------


@dataclass(slots=True)
class TrackMatch:
    """Result of an auto-detection lookup against the LFS smx directory."""

    name: str  # short variant name (e.g. "BL1")
    source: str  # "ctx_track" | "bbox" | "centroid"
    score: float  # mean nearest-neighbour distance (m); lower=better
    confidence: str  # "high" | "medium" | "low"
    candidates: list[tuple[str, float]]  # (name, score) sorted by score asc


def _ctx_track_value(df: pd.DataFrame) -> str | None:
    """Return the most common non-empty value of ``ctx_track`` in *df*."""
    if "ctx_track" not in df.columns:
        return None
    vals = df["ctx_track"].dropna()
    vals = vals[vals.astype(str).str.strip() != ""]
    if vals.empty:
        return None
    # Mode (most frequent) — robust if track changes mid-stint.
    return str(vals.mode().iloc[0]).strip().upper()


def _normalize_variant(name: str) -> str:
    """Strip extension and normalise to upper-case stem."""
    p = _Path(name)
    return p.stem.upper()


def detect_track(
    df: pd.DataFrame,
    *,
    smx_dir: _Path | str = DEFAULT_SMX_DIR,
    sample_points: int = 256,
    require_pth: bool = True,
) -> TrackMatch | None:
    """Auto-detect the LFS track variant for an enriched/raw telemetry DataFrame.

    Strategy
    --------
    1. If ``ctx_track`` column has a non-empty value (recorded via InSim
       ``RaceContext``), that wins. We still verify the corresponding
       ``<name>.pth`` exists when ``require_pth`` is True; otherwise we
       fall back to the spatial match.
    2. Spatial match: for every available ``.pth`` in ``smx_dir``, build a
       KDTree over its centerline and compute the mean distance from up
       to ``sample_points`` evenly-spaced (X, Y) telemetry points. Pick
       the variant with the smallest mean distance.

    Returns ``None`` if positions are unusable (all zero / no pos columns).
    """
    smx = _Path(smx_dir)

    # --- Step 1: trust the recorded race context if present ---------------
    ctx_name = _ctx_track_value(df)
    if ctx_name:
        pth_file = smx / f"{ctx_name}.pth"
        if pth_file.exists() or not require_pth:
            return TrackMatch(
                name=ctx_name,
                source="ctx_track",
                score=0.0,
                confidence="high",
                candidates=[(ctx_name, 0.0)],
            )

    # --- Step 2: spatial match against every PTH --------------------------
    if "pos_x" not in df.columns or "pos_y" not in df.columns:
        return None

    xy = df[["pos_x", "pos_y"]].to_numpy(dtype=float)
    # Filter out all-zero / sentinel rows.
    finite = np.isfinite(xy).all(axis=1)
    nonzero = np.abs(xy).sum(axis=1) > 1e-6
    xy = xy[finite & nonzero]
    if len(xy) < 4:
        return None
    if len(xy) > sample_points:
        idx = np.linspace(0, len(xy) - 1, sample_points).astype(int)
        xy = xy[idx]

    if not smx.exists():
        return None

    # PIN bbox prefilter: only test PTHs whose environment bbox plausibly
    # contains the telemetry positions (50 m margin). Falls back to all PTHs
    # if no PIN matches (e.g. test fixtures pointing at a custom dir).
    pins = _pins_for(smx)
    candidate_envs: set[str] | None = None
    if pins:
        x_med = float(np.median(xy[:, 0]))
        y_med = float(np.median(xy[:, 1]))
        candidate_envs = {
            env for env, info in pins.items() if info.contains_xy(x_med, y_med, margin_m=50.0)
        }
        if not candidate_envs:
            candidate_envs = None  # no env matched -> don't filter

    scores: list[tuple[str, float]] = []
    for pth_file in list_path_files(smx):
        if candidate_envs is not None:
            env_prefix = pth_file.stem[:2].upper()
            if env_prefix not in candidate_envs:
                continue
        try:
            prof = compute_profile(parse_pth(pth_file))
        except (OSError, ValueError):
            # Skip unreadable / malformed PTH files.
            continue
        if prof.pos.shape[0] < 2:
            continue
        tree = cKDTree(prof.pos[:, :2])
        dist, _ = tree.query(xy, k=1)
        scores.append((_normalize_variant(pth_file.stem), float(np.mean(dist))))

    if not scores:
        return None

    scores.sort(key=lambda t: t[1])
    best_name, best_score = scores[0]

    # Confidence:
    #   - "high" if absolute fit is excellent (positions land on the path),
    #     even when several variants share the same centerline (e.g. BL1/BL1R).
    #   - "high" when best is well separated from the runner-up.
    #   - "medium" when fit is ok and somewhat separated.
    #   - "low" otherwise.
    runner = scores[1][1] if len(scores) > 1 else best_score * 10
    ratio = runner / max(best_score, 1e-6)
    if best_score < 2.0 or (best_score < 5.0 and ratio > 3.0):
        confidence = "high"
    elif best_score < 25.0 and ratio > 1.5:
        confidence = "medium"
    else:
        confidence = "low"

    return TrackMatch(
        name=best_name,
        source="bbox",
        score=best_score,
        confidence=confidence,
        candidates=scores[:5],
    )
