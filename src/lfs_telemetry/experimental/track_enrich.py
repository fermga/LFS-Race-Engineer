"""Spatial join: telemetry CSV ↔ track geometry read straight from a PTH file.

Not part of the application. Studio and the command line take the track
geometry from the tables in ``racing_lines/`` (see
``telemetry.track.loader`` and ``telemetry.derived``); nothing shipped
calls this module. It is kept, with its tests, for work on tracks that
have no table: it needs the ``.pth`` files of an LFS install.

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

>>> from lfs_telemetry.telemetry.track.pth import load_profile
>>> from lfs_telemetry.experimental.track_enrich import enrich_dataframe
>>> profile = load_profile("C:/LFS/data/smx/BL1.pth")
>>> df = enrich_dataframe(df, profile)
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path as _Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

from ..telemetry.track.pin import PinInfo
from ..telemetry.track.pin import load_all as _load_pins
from ..telemetry.track.projection import PathProjection, PathProjector
from ..telemetry.track.pth import (
    DEFAULT_SMX_DIR,
    TrackProfile,
    list_path_files,
    load_profile,
)
from ..telemetry.track.segments import TrackSegment, segment_labels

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
        return cls.from_profile(load_profile(pth_path))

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
            # Cached per file: a detection no longer re-parses every PTH.
            prof = load_profile(pth_file)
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
