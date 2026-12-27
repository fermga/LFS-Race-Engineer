"""Signed distances between cars on a track, independent of lap or race order.

InSim's raw PTH node identifies the branch of the path. World X/Y in metres
then resolve cars sharing a node. A search over the whole map could jump to
the other side of a hairpin, or to the road underneath a bridge.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

import numpy as np

from .loader import TrackGeometry, cached_track_geometry


def _coordinate(value: object) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int | float | np.integer | np.floating):
        raise ValueError("invalid world coordinate")
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("non-finite world coordinate")
    return number


@dataclass(frozen=True, slots=True)
class _Segment:
    """One centre-line segment in driving order, shared by its two nodes."""

    x: float
    y: float
    dx: float
    dy: float
    length_squared: float  # horizontal, used to project a point
    start_m: float
    length_m: float  # along the track, including any change in elevation


class TrackProximity:
    """Index the two local segments once per track. Each car costs two projections."""

    def __init__(self, geometry: TrackGeometry) -> None:
        self._nodes: dict[int, tuple[float, tuple[_Segment, ...]]] = {}
        self._loop_m = float(geometry.lap_length_m) if geometry.closed else 0.0
        ids = geometry.pth_node
        s = geometry.s_m
        xy = geometry.xy
        n = s.size
        if (
            ids is None
            or n < 2
            or s.shape != (n,)
            or ids.shape != (n,)
            or ids.dtype.kind not in "iu"
            or np.any(ids < 0)
            or np.unique(ids).size != n
            or xy.shape != (n, 2)
            or not np.isfinite(xy).all()
            or not np.isfinite(s).all()
            or s[0] != 0
            or np.any(s[1:] <= s[:-1])
            or (geometry.closed and (not math.isfinite(self._loop_m) or self._loop_m <= s[-1]))
        ):
            return

        # Row zero is the finish, often several hundred nodes from PTH 0.
        # Reversed layouts already have the correct driving order in the file.
        points = xy.tolist()
        distances = s.tolist()
        edges: list[_Segment | None] = [None] * n
        for i in range(n if geometry.closed else n - 1):
            j = (i + 1) % n
            x, y = points[i]
            dx, dy = points[j][0] - x, points[j][1] - y
            squared = dx * dx + dy * dy
            if squared > 0 and math.isfinite(squared):
                length = (distances[j] if j else self._loop_m) - distances[i]
                edges[i] = _Segment(x, y, dx, dy, squared, distances[i], length)
        for i, node in enumerate(ids.tolist()):
            # At the two ends of an open path edges[-1] is deliberately empty.
            adjacent = tuple(edge for edge in (edges[i], edges[i - 1]) if edge is not None)
            if adjacent:
                self._nodes[node] = distances[i], adjacent

    @property
    def lap_m(self) -> float:
        """Length of the lap in metres. Zero for a track that does not close on itself."""
        return self._loop_m

    def position(self, node: object, x: object, y: object) -> float | None:
        """Distance from the line in metres, or None without a valid node.

        A missing coordinate leaves node precision. Malformed coordinates
        are rejected. Only the two segments touching this node can win.
        """
        if isinstance(node, bool) or not isinstance(node, int | np.integer):
            return None
        anchor = self._nodes.get(int(node))
        if anchor is None:
            return None
        try:
            px, py = _coordinate(x), _coordinate(y)
        except (OverflowError, ValueError):
            return None
        if px is None or py is None:
            return anchor[0]

        best_d2 = math.inf
        best = None
        # Test the outgoing segment first, as in PathProjector. It wins
        # exact ties at an inside corner.
        for edge in anchor[1]:
            rx, ry = px - edge.x, py - edge.y
            t = (rx * edge.dx + ry * edge.dy) / edge.length_squared
            t = min(max(t, 0.0), 1.0)
            ex, ey = rx - t * edge.dx, ry - t * edge.dy
            d2 = ex * ex + ey * ey
            if d2 < best_d2:
                best_d2 = d2
                best = edge.start_m + t * edge.length_m
        if best is not None and self._loop_m and best >= self._loop_m:
            return 0.0
        return best

    def offset(self, origin_m: float, other_m: float) -> float:
        """Signed gap in metres, positive ahead. An open path never wraps.

        On a loop take the shortest arc. At exactly half a lap the direct
        difference keeps its sign, so swapping the cars reverses the result.
        """
        gap = other_m - origin_m
        if not math.isfinite(gap):
            return math.nan
        return math.remainder(gap, self._loop_m) if self._loop_m else gap


def cached_proximity(track: str) -> TrackProximity | None:
    """Look up a track code without reading its table for every snapshot."""
    if not isinstance(track, str):
        return None
    code = track.strip().upper()
    return _for_track(code) if code.isascii() and code.isalnum() else None


@lru_cache(maxsize=16)
def _for_track(code: str) -> TrackProximity | None:
    geometry = cached_track_geometry(code)
    if geometry is None:
        return None
    index = TrackProximity(geometry)
    return index if index._nodes else None
