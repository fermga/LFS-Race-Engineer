"""Where an overlay module appears the first time it is shown.

A module that has never been on screen has no place of its own yet. The
window system used to choose one, and it chose the same corner for all
of them: fifteen modules ticked for the first time were a pile. Each
module now has a place around the edges of the screen, so that the first
overlay is already usable and leaves the road and the mirror free:

* timing on the left edge: the two gaps side by side, the session window
  under them (it grows downwards with the grid);
* the car along the bottom: speed, gear and revs in the middle with the
  two delta bars above them, grip and G-meter to their left, fuel to
  their right;
* the race on the right edge: flags and pit limiter at the top, the
  radar in the bottom corner.

The places are worked out from the size of the screen. From 1600 x 900
up no two modules overlap; on a smaller screen they are kept inside it
and some do. This only applies to a module without a saved place: one
the user has moved is never touched.
"""

from __future__ import annotations

from PySide6.QtCore import QRect

#: Distance kept from the edges of the screen, and between two modules.
MARGIN = 24
GAP = 12

_LEFT, _CENTRE, _RIGHT = 0.0, 0.5, 1.0
_TOP, _BOTTOM = 0.0, 1.0

# The first row of the two side columns: under the texts LFS writes in the
# top corners of its own screen.
_SIDE_TOP = 140

# module id -> (anchor x, x of that anchor, anchor y, y of that anchor).
#
# The anchor is the point of the module that is placed: its left edge,
# centre or right edge (0, 0.5, 1) and its top or bottom edge (0, 1). The
# position is a distance from the left or top edge of the screen when it
# is positive, from the right or bottom edge when it is negative, and from
# the centre of the screen for a ``("c", offset)`` pair.
_Coordinate = float | tuple[str, float]
_SLOTS: dict[str, tuple[float, _Coordinate, float, _Coordinate]] = {
    # --- timing: left edge ---------------------------------------------------
    "gap_ahead": (_LEFT, MARGIN, _TOP, _SIDE_TOP),
    "gap_behind": (_LEFT, MARGIN + 190 + GAP, _TOP, _SIDE_TOP),
    "session_info": (_LEFT, MARGIN, _TOP, _SIDE_TOP + 84 + GAP),
    # --- the car: bottom, around the centre -----------------------------------
    "gear": (_CENTRE, ("c", 0), _BOTTOM, -MARGIN),
    "speed": (_RIGHT, ("c", -(55 + GAP)), _BOTTOM, -MARGIN),
    "rpm": (_LEFT, ("c", 55 + GAP), _BOTTOM, -MARGIN),
    "delta": (_CENTRE, ("c", 0), _BOTTOM, -(MARGIN + 130 + GAP)),
    "speed_delta": (_CENTRE, ("c", 0), _BOTTOM, -(MARGIN + 130 + GAP + 84 + GAP)),
    "gmeter": (_RIGHT, ("c", -(55 + GAP + 170 + GAP)), _BOTTOM, -MARGIN),
    "grip": (_RIGHT, ("c", -(55 + GAP + 170 + GAP + 180 + GAP)), _BOTTOM, -MARGIN),
    "fuel_laps": (_LEFT, ("c", 55 + GAP + 260 + GAP), _BOTTOM, -MARGIN),
    "fuel_pct": (_LEFT, ("c", 55 + GAP + 260 + GAP), _BOTTOM, -(MARGIN + 84 + GAP)),
    # --- the race: right edge -------------------------------------------------
    "flags": (_RIGHT, -MARGIN, _TOP, _SIDE_TOP),
    "pit_limiter": (_RIGHT, -MARGIN, _TOP, _SIDE_TOP + 84 + GAP),
    "track_traffic": (_RIGHT, -MARGIN, _TOP, _SIDE_TOP + 84 + 96 + 2 * GAP),
    "radar": (_RIGHT, -MARGIN, _BOTTOM, -MARGIN),
}


def _resolve(position: _Coordinate, start: int, length: int) -> float:
    if isinstance(position, tuple):
        return start + length / 2.0 + position[1]
    if position < 0:
        return start + length + position
    return start + position


def first_geometry(module_id: str, size: tuple[int, int], screen: QRect) -> QRect:
    """Place of module *module_id*, of *size*, on a *screen* it has never been on.

    Always inside the screen. A module this table does not know goes to
    the top-left corner, as the window system would put it.
    """
    width, height = size
    slot = _SLOTS.get(module_id)
    if slot is None:
        x, y = float(screen.left() + MARGIN), float(screen.top() + MARGIN)
    else:
        anchor_x, pos_x, anchor_y, pos_y = slot
        x = _resolve(pos_x, screen.left(), screen.width()) - anchor_x * width
        y = _resolve(pos_y, screen.top(), screen.height()) - anchor_y * height
    x = max(screen.left(), min(x, screen.left() + screen.width() - width))
    y = max(screen.top(), min(y, screen.top() + screen.height() - height))
    return QRect(round(x), round(y), width, height)


__all__ = ["GAP", "MARGIN", "first_geometry"]
