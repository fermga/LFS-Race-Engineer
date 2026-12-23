"""Car markers, penalties and timing lines shared by the overlay and the Observer."""

from __future__ import annotations

import math
from collections.abc import Mapping
from functools import lru_cache
from typing import Any, NamedTuple

from .protocol.packets import (
    PENALTY_30,
    PENALTY_45,
    PENALTY_DT,
    PENALTY_DT_VALID,
    PENALTY_SG,
    PENALTY_SG_VALID,
)

# Small-map colours shown in the LFS manual, Options / Interface.
# Neither renderer needs Qt or access to the game to resolve a car's colour.
MAP_ARROW_HEX = {
    "lap_ahead": "#ffffc0",
    "ahead": "#e0e020",
    "ai_ahead": "#20b0f0",
    "own": "#20e020",
    "ai_behind": "#3030f0",
    "behind": "#ffa000",
    "lap_behind": "#d06000",
    "unknown": "#f0f0f6",
}


def penalty_label(code: object) -> str:
    """Return a short label only while LFS reports a known penalty."""
    if type(code) is not int:
        return ""
    if code in (PENALTY_DT, PENALTY_DT_VALID):
        return "DT"
    if code in (PENALTY_SG, PENALTY_SG_VALID):
        return "SG"
    if code == PENALTY_30:
        return "+30 s"
    return "+45 s" if code == PENALTY_45 else ""


class SplitLine(NamedTuple):
    """Centre in LFS metres and a unit vector across the road, facing outwards."""

    x: float
    y: float
    nx: float
    ny: float


def map_splits(track: object, nodes: object) -> tuple[SplitLine, ...]:
    """Resolve the current session's checkpoints, never evenly spaced estimates."""
    if not isinstance(track, str) or not track.isascii() or not track.isalnum():
        return ()
    if not isinstance(nodes, (list, tuple)) or not 1 <= len(nodes) <= 3:
        return ()
    if any(type(n) is not int or not 0 <= n < 65535 for n in nodes):
        return ()
    return _split_lines(track.upper(), tuple(nodes))


@lru_cache(maxsize=32)
def _split_lines(track: str, nodes: tuple[int, ...]) -> tuple[SplitLine, ...]:
    from .track.loader import cached_track_geometry

    geometry = cached_track_geometry(track)
    if not geometry or not geometry.closed or geometry.pth_node is None:
        return ()
    # InSim counts raw nodes. Table rows start at the finish, including on
    # reversed layouts. Resolve before the web outline skips any samples.
    xy = geometry.xy
    centre = (xy.min(axis=0) + xy.max(axis=0)) / 2
    lines = []
    previous = 0
    for node in nodes:
        matches = (geometry.pth_node == node).nonzero()[0]
        if len(matches) != 1 or matches[0] <= previous:
            return ()
        i = previous = int(matches[0])
        dx, dy = xy[(i + 1) % len(xy)] - xy[i - 1]
        length = math.hypot(dx, dy)
        if not length:
            return ()
        nx, ny = -dy / length, dx / length
        x, y = xy[i]
        if (x - centre[0]) * nx + (y - centre[1]) * ny < 0:
            nx, ny = -nx, -ny
        lines.append(SplitLine(float(x), float(y), float(nx), float(ny)))
    return tuple(lines)


def race_position(row: Mapping[str, Any] | None, mode: object) -> int | None:
    """Best-lap rankings in practice and qualifying have no race order."""
    pos = row.get("pos") if row and mode == "race" else None
    return pos if type(pos) is int and pos > 0 else None


def map_arrow(row: Mapping[str, Any], place: int | None, pos: int | None) -> str:
    """Return the colour key relative to the observed driver's race position."""
    if row.get("view"):
        return "own"
    if not place or not pos or place == pos:
        return "unknown"
    # Full laps come from distance around the course, including the finish-line
    # correction. Two close cars can have different lap counters at the line.
    laps = row.get("laps_vs_view")
    if (type(laps) is int or (type(laps) is float and math.isfinite(laps))) and abs(laps) >= 1:
        return "lap_ahead" if laps > 0 else "lap_behind"
    prefix = "ai_" if row.get("is_ai") else ""
    return prefix + ("ahead" if pos < place else "behind")
