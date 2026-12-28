"""Car markers, penalties and timing lines shared by the overlay and the Observer."""

from __future__ import annotations

import json
import math
from collections.abc import Mapping
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING, Any, NamedTuple

if TYPE_CHECKING:
    from .track.loader import TrackGeometry

from .protocol.packets import (
    PENALTY_30,
    PENALTY_45,
    PENALTY_DT,
    PENALTY_DT_VALID,
    PENALTY_SG,
    PENALTY_SG_VALID,
)
from .track.table_cache import per_table

# Position and lap colours are shared by all drivers. The Observer applies
# tracking colours separately, without changing the underlying race order.
# Green means ahead and red behind. A pale tone is a full lap away.
# tools/palettes/map_arrows.json keeps the ranges these tones were tuned in:
# no two colours of a map, a podium colour included, read alike.
MAP_ARROW_HEX = {
    "lap_ahead": "#fdfd58",
    "ahead": "#179356",
    "own": "#3ee15c",
    "behind": "#fc3c53",
    "lap_behind": "#ff99a1",
    "unknown": "#f0f0f6",
}

# The first three places. In a race they replace the colours above on every map,
# except on the observed car, which stays green.
MAP_PODIUM_HEX = {"gold": "#fab701", "silver": "#9397a1", "bronze": "#ab7507"}
_PODIUM = dict(zip((1, 2, 3), MAP_PODIUM_HEX, strict=True))


def map_podium(pos: int | None) -> str | None:
    """Return the colour key of a podium place of the race, or None off the podium.

    *pos* comes from :func:`race_position`, so best-lap rankings never count.
    For the other cars only: the observed one keeps its own colour.
    """
    return _PODIUM.get(pos) if pos else None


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


@lru_cache(maxsize=4)
def _timing_catalogue(path: Path) -> dict[str, Any]:
    """Read the optional metadata beside the racing table, never from the game."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    tracks = data.get("tracks") if isinstance(data, dict) else None
    return tracks if isinstance(tracks, dict) else {}


def _map_layout(track: str, geometry: TrackGeometry) -> dict[str, Any]:
    from .track.loader import find_racing_line_csv

    if not track.isascii() or not track.isalnum() or geometry.track != track.upper():
        return {}
    path = find_racing_line_csv(track)
    if not path or geometry.pth_node is None:
        return {}
    entry = _timing_catalogue(path.with_name("_manifest.json")).get(track.upper())
    if not isinstance(entry, dict) or entry.get("status") != "ok":
        return {}
    if type(entry.get("n_nodes")) is not int or entry["n_nodes"] != geometry.num_nodes:
        return {}
    if entry.get("closed") is not geometry.closed or type(entry.get("finish_node")) is not int:
        return {}
    return entry


def matches_map_finish(track: str, geometry: TrackGeometry, node: int) -> bool:
    """Match extra map data to the table, including open paths without timing."""
    if geometry.pth_node is None:
        return False
    if geometry.closed:
        return int(geometry.pth_node[0]) == node
    # Open paths start at raw node zero, not at the finish. Require the
    # catalogue to confirm their finish, including an explicit -1 for none.
    if node != _map_layout(track, geometry).get("finish_node"):
        return False
    return node == -1 or (0 <= node < geometry.num_nodes and int(geometry.pth_node[node]) == node)


def map_finish_index(track: str, geometry: TrackGeometry) -> int | None:
    """Closed tables start at the finish. Open paths may have no finish at all."""
    if geometry.closed:
        return 0
    finish = _map_layout(track, geometry).get("finish_node")
    if type(finish) is not int or finish < 0 or geometry.pth_node is None:
        return None
    rows = (geometry.pth_node == finish).nonzero()[0]
    return int(rows[0]) if len(rows) == 1 else None


def map_split_indices(track: str, geometry: TrackGeometry) -> tuple[int, ...]:
    """Default map marks for offline analysis, independent of lap timing calculations."""
    entry = _map_layout(track, geometry)
    nodes = entry.get("split_nodes")
    if not isinstance(nodes, list) or not 1 <= len(nodes) <= 3:
        return ()
    finish = map_finish_index(track, geometry)
    if (
        finish is None
        or geometry.pth_node is None
        or entry.get("finish_node") != geometry.pth_node[finish]
    ):
        return ()
    return _ordered_indices(geometry, nodes, finish)


def _ordered_indices(
    geometry: TrackGeometry, nodes: list[int] | tuple[int, ...], finish: int
) -> tuple[int, ...]:
    if geometry.pth_node is None:
        return ()
    previous = 0
    indices = []
    for node in nodes:
        if type(node) is not int or not 0 <= node < 65535:
            return ()
        matches = (geometry.pth_node == node).nonzero()[0]
        if len(matches) != 1 or matches[0] <= previous:
            return ()
        previous = int(matches[0])
        if not geometry.closed and previous >= finish:
            return ()
        indices.append(previous)
    return tuple(indices)


def map_split_rows(track: object, nodes: object) -> tuple[int, ...]:
    """The rows of the racing table where the checkpoints of the session are."""
    if not isinstance(track, str) or not track.isascii() or not track.isalnum():
        return ()
    if not isinstance(nodes, (list, tuple)) or not 1 <= len(nodes) <= 3:
        return ()
    if any(type(n) is not int or not 0 <= n < 65535 for n in nodes):
        return ()
    return _split_rows(track.upper(), tuple(nodes))


def map_splits(track: object, nodes: object) -> tuple[SplitLine, ...]:
    """Resolve the current session's checkpoints, never evenly spaced estimates."""
    rows = map_split_rows(track, nodes)
    return _split_lines(track.upper(), rows) if rows and isinstance(track, str) else ()


@per_table(32)
def _split_rows(track: str, nodes: tuple[int, ...]) -> tuple[int, ...]:
    from .track.loader import cached_track_geometry

    # InSim counts raw nodes. Table rows start at the finish, including on
    # reversed layouts.
    geometry = cached_track_geometry(track)
    finish = map_finish_index(track, geometry) if geometry else None
    return () if geometry is None or finish is None else _ordered_indices(geometry, nodes, finish)


@per_table(32)
def _split_lines(track: str, rows: tuple[int, ...]) -> tuple[SplitLine, ...]:
    from .track.loader import cached_track_geometry

    geometry = cached_track_geometry(track)
    if not geometry:
        return ()
    # Resolve before the web outline skips any samples.
    xy = geometry.xy
    centre = (xy.min(axis=0) + xy.max(axis=0)) / 2
    lines = []
    for i in rows:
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
    return "ahead" if pos < place else "behind"


def map_role(row: Mapping[str, Any], place: int | None, pos: int | None) -> str:
    """Return the colour key of a car on the maps of the overlay.

    The podium of a race keeps its colours whatever the gap.
    """
    arrow = map_arrow(row, place, pos)
    return arrow if arrow == "own" else map_podium(pos) or arrow


def map_roles(snap: Mapping[str, Any]) -> dict[int, str]:
    """The colour key of every car in the standings, by player ID."""
    standings = snap.get("standings")
    rows = standings if isinstance(standings, list) else []
    rows = [row for row in rows if isinstance(row, Mapping)]
    mode = snap.get("session_mode")
    place = race_position(next((row for row in rows if row.get("view")), None), mode)
    return {
        row["plid"]: map_role(row, place, race_position(row, mode))
        for row in rows
        if type(row.get("plid")) is int
    }
