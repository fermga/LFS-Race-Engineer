"""Project points onto a path instead of snapping them to its nodes.

The nodes of an LFS path are 3 to 18 m apart. Taking the values of the
nearest node therefore gives a staircase along the lap and a "distance to
the track" that is really the distance to a node: half a node spacing off
for a car that is exactly on the line. :class:`PathProjector` finds the
nearest point on the two path segments next to the nearest node and
returns where it is (segment and position along it) and how far to the
side the point is.

Lateral offsets are positive to the **right** of the direction of travel,
the convention of the PTH limits.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(slots=True)
class PathProjection:
    """Where a batch of points falls on a path (see :class:`PathProjector`).

    Points that could not be projected (non-finite coordinates) have
    ``node == -1`` and NaN in the float arrays.
    """

    node: np.ndarray  # (M,) int64 — nearest node
    seg_start: np.ndarray  # (M,) int64 — node at the start of the segment hit
    seg_end: np.ndarray  # (M,) int64 — node at its end (the first node on the closing segment)
    t: np.ndarray  # (M,) position along the segment, 0 at seg_start, 1 at seg_end
    offset_m: np.ndarray  # (M,) signed lateral distance to the segment's line, + = right
    distance_m: np.ndarray  # (M,) distance to the nearest point of the path, >= 0

    @property
    def valid(self) -> np.ndarray:
        """Mask of the points that were projected."""
        return self.node >= 0

    def _ends(self) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        ok = self.valid
        a = np.where(ok, self.seg_start, 0)
        b = np.where(ok, self.seg_end, 0)
        t = np.where(ok, self.t, np.nan)
        return a, b, t

    def lerp(self, values: np.ndarray) -> np.ndarray:
        """Per-node ``values`` interpolated linearly at each point."""
        v = np.asarray(values, dtype=float)
        a, b, t = self._ends()
        return v[a] + t * (v[b] - v[a])

    def lerp_angle(self, angles_rad: np.ndarray) -> np.ndarray:
        """Per-node angles interpolated the short way round, in (-pi, pi]."""
        ang = np.asarray(angles_rad, dtype=float)
        a, b, t = self._ends()
        step = (ang[b] - ang[a] + np.pi) % (2.0 * np.pi) - np.pi
        out = ang[a] + t * step
        return np.pi - (np.pi - out) % (2.0 * np.pi)

    def along(self, s: np.ndarray, segment_lengths_m: np.ndarray) -> np.ndarray:
        """Distance along the path: ``s`` of the segment start plus the part done.

        ``segment_lengths_m[i]`` is the length of the segment leaving node
        ``i`` (the closing segment for the last node of a loop), so the
        result runs up to the lap length on the closing segment instead of
        jumping back to ``s[0]``.
        """
        a, _, t = self._ends()
        return np.asarray(s, dtype=float)[a] + t * np.asarray(segment_lengths_m, dtype=float)[a]


class PathProjector:
    """Nearest point on a polyline for many points at once.

    ``xy`` are the path nodes in driving order. With ``closed`` the last
    node is joined to the first one (a lap); otherwise the path ends at
    its last node and points beyond either end are measured against the
    first or last segment.
    """

    __slots__ = ("_seg_after", "_seg_before", "_seg_len", "_seg_vec", "closed", "n", "tree", "xy")

    def __init__(self, xy: np.ndarray, *, closed: bool = False) -> None:
        pts = np.asarray(xy, dtype=float)
        if pts.ndim != 2 or pts.shape[1] != 2 or pts.shape[0] < 1:
            raise ValueError("a path needs an (N, 2) array of at least one node")
        if not np.isfinite(pts).all():
            raise ValueError("path nodes must be finite")
        self.xy = pts
        self.n = int(pts.shape[0])
        self.closed = bool(closed) and self.n >= 3
        # Imported here, not at module level: scipy.spatial takes a third of
        # a second to import, and Studio only needs it once a lap on a track
        # with geometry is opened.
        from scipy.spatial import cKDTree

        self.tree = cKDTree(pts)
        # Segment i runs from node i to node i + 1; the last one closes a loop.
        self._seg_vec = np.roll(pts, -1, axis=0) - pts
        self._seg_len = np.linalg.norm(self._seg_vec, axis=1)
        usable = self._seg_len > 1e-9  # repeated nodes make no segment
        if not self.closed:
            usable[-1] = False
        # For every node, the first usable segment starting at or after it
        # and the last one ending at or before it (-1 = none): the two
        # candidates a point near that node is measured against.
        idx = np.flatnonzero(usable)
        nodes = np.arange(self.n)
        self._seg_after = np.full(self.n, -1, dtype=np.int64)
        self._seg_before = np.full(self.n, -1, dtype=np.int64)
        if idx.size:
            nxt = np.searchsorted(idx, nodes, side="left")
            prv = nxt - 1
            if self.closed:
                self._seg_after = idx[nxt % idx.size]
                self._seg_before = idx[prv % idx.size]
            else:
                self._seg_after = np.where(nxt < idx.size, idx[np.minimum(nxt, idx.size - 1)], -1)
                self._seg_before = np.where(prv >= 0, idx[np.maximum(prv, 0)], -1)

    def project(self, x: np.ndarray, y: np.ndarray) -> PathProjection:
        """Project the points ``(x[i], y[i])``; non-finite ones are skipped."""
        px = np.asarray(x, dtype=float).reshape(-1)
        py = np.asarray(y, dtype=float).reshape(-1)
        if px.shape != py.shape:
            raise ValueError("x and y must have the same length")
        m = px.size
        node = np.full(m, -1, dtype=np.int64)
        seg_start = np.full(m, -1, dtype=np.int64)
        seg_end = np.full(m, -1, dtype=np.int64)
        t_out = np.full(m, np.nan)
        offset = np.full(m, np.nan)
        distance = np.full(m, np.nan)
        ok = np.isfinite(px) & np.isfinite(py)
        if ok.any():
            p = np.column_stack([px[ok], py[ok]])
            # The KD-tree refuses non-finite input, hence the mask above.
            d_node, nearest = self.tree.query(p, k=1)
            nearest = nearest.astype(np.int64)
            best_d2 = np.full(p.shape[0], np.inf)
            best_seg = nearest.copy()
            best_t = np.zeros(p.shape[0])
            # Without a usable segment the point is measured to the node itself.
            best_off = np.asarray(d_node, dtype=float).copy()
            # The segment leaving the nearest node, then the one arriving at it.
            for candidate in (self._seg_after[nearest], self._seg_before[nearest]):
                usable = candidate >= 0
                cand = np.where(usable, candidate, 0)
                rel = p - self.xy[cand]
                vec = self._seg_vec[cand]
                length = np.where(usable, self._seg_len[cand], 1.0)
                t = np.clip((rel * vec).sum(axis=1) / (length * length), 0.0, 1.0)
                gap = rel - vec * t[:, None]
                d2 = (gap * gap).sum(axis=1)
                better = usable & (d2 < best_d2)
                best_d2 = np.where(better, d2, best_d2)
                best_seg = np.where(better, cand, best_seg)
                best_t = np.where(better, t, best_t)
                # z-component of vec x rel is positive on the left; flip it.
                right = (vec[:, 1] * rel[:, 0] - vec[:, 0] * rel[:, 1]) / length
                best_off = np.where(better, right, best_off)
            found = np.isfinite(best_d2)
            node[ok] = nearest
            seg_start[ok] = best_seg
            seg_end[ok] = np.where(found, (best_seg + 1) % self.n, best_seg)
            t_out[ok] = best_t
            offset[ok] = best_off
            distance[ok] = np.where(found, np.sqrt(np.where(found, best_d2, 0.0)), d_node)
        return PathProjection(
            node=node,
            seg_start=seg_start,
            seg_end=seg_end,
            t=t_out,
            offset_m=offset,
            distance_m=distance,
        )
