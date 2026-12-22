"""Car markers shared by the Qt overlay and the Observer's browser map."""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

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
