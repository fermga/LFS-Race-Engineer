"""Open pit paths in the same world coordinates as the circuit."""

from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING

from .map_markers import matches_map_finish

if TYPE_CHECKING:
    from .track.loader import TrackGeometry

PitPath = tuple[tuple[float, float], ...]


@lru_cache(maxsize=4)
def _paths(path: Path) -> dict[str, tuple[int, int, tuple[PitPath, ...]]]:
    try:
        rows = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(rows, dict):
        return {}
    result = {}
    for code, row in rows.items():
        try:
            if type(row["n_nodes"]) is not int or type(row["finish_node"]) is not int:
                continue
            paths = row["paths"]
            if not isinstance(paths, list) or not 1 <= len(paths) <= 2:
                continue
            if any(not isinstance(lane, list) or len(lane) < 2 for lane in paths):
                continue
            if not all(
                isinstance(point, list)
                and len(point) == 2
                and all(type(v) in (float, int) and math.isfinite(v) for v in point)
                for lane in paths
                for point in lane
            ):
                continue
            lanes = tuple(tuple((float(x), float(y)) for x, y in lane) for lane in paths)
            result[code] = (row["n_nodes"], row["finish_node"], lanes)
        except (KeyError, ValueError, TypeError, OverflowError):
            continue
    return result


def map_pit_paths(track: str, geometry: TrackGeometry) -> tuple[PitPath, ...]:
    """Keep both pit paths separate. Their ends are not speed-limit lines."""
    from .track.loader import find_racing_line_csv

    code = track.upper()
    if not code.isascii() or not code.isalnum() or code != geometry.track:
        return ()
    table = find_racing_line_csv(code)
    if not table or geometry.pth_node is None:
        return ()
    entry = _paths(table.with_name("_pit_paths.json")).get(code)
    if (
        not entry
        or geometry.num_nodes != entry[0]
        or not matches_map_finish(code, geometry, entry[1])
    ):
        return ()
    return entry[2]
