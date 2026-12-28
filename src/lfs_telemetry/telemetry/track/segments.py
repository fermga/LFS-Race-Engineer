"""Straights and bends: splitting a track profile into segments.

:func:`segment_track` classifies every node of a :class:`TrackProfile` as
straight, left or right from its curvature, merges runs that are too short
to be a segment of their own, and returns the list of
:class:`TrackSegment`. On a closed circuit the lap is treated as a ring:
the start/finish straight is one segment even though the node numbering
starts in the middle of it.

:func:`segment_labels` turns the list back into per-node arrays, which is
what the racing-line tables store (``segment_id``, ``segment_kind``).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from .pth import TrackProfile

__all__ = ["STRAIGHT_RADIUS_M", "TrackSegment", "segment_labels", "segment_track"]

#: A stretch whose radius is above this is straight.
STRAIGHT_RADIUS_M = 250.0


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
    straight_radius_m: float = STRAIGHT_RADIUS_M,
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
