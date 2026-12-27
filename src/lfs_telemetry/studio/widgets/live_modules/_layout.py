"""Where an overlay module appears the first time it is shown.

A module that has never been on screen has no place of its own yet. The
window system used to choose one, and it chose the same corner for all
of them: fifteen modules ticked for the first time were a pile. Each
module now has a place around the edges of the screen, so that the first
overlay is already usable and leaves the road and the mirror free:

* timing on the left edge: the gaps, with the pace and the trend of the grip
  beside them, above the session window, which grows downwards with the grid;
* the car along the bottom, as on a dashboard: the gear in the middle, with
  the race circle over it, the speed and the revs on its sides and over them
  the two rows of lamps against the best lap, grip and G-meter to the left
  and fuel to the right;
  above, each half dial over its lamps, and outside them the round ones, with
  the theoretical line at one end and the pedals and the wheel at the other;
* the race on the right edge: flags, pit limiter and traffic above the radar.
  The map goes beside this column, or beside the gaps on narrow screens.

The places are worked out from the size of the screen. From 1600 x 900
up no two modules overlap; on a smaller screen they are kept inside it
and some do. The middle of the screen stays clear, but for the top of the
race circle on a screen less than a thousand pixels high, which has no
other place for it. This only applies to a module without a saved place:
one the user has moved is never touched.
"""

from __future__ import annotations

from collections.abc import Sequence

from PySide6.QtCore import QRect

#: Distance kept from the edges of the screen, and between two modules.
MARGIN = 24
GAP = 12

_LEFT, _CENTRE, _RIGHT = 0.0, 0.5, 1.0
_TOP, _BOTTOM = 0.0, 1.0

# The first row of the two side columns: under the texts LFS writes in the
# top corners of its own screen.
_SIDE_TOP = 140
_TRAFFIC_WIDTH = 250
_LIMITER_WIDTH = 240
# The side of the round instruments, how high their row is, over the others,
# and how far from the centre it begins: beside the middle third of a screen
# 1920 px wide.
_ROUND = 196
_DIALS = MARGIN + _ROUND + GAP
_ASIDE = 320

# Reserve the seven traffic rows and the radar even on a short desktop.
# The top three panels move as one, only on their first placement.
_RACE_STACK = ("flags", "pit_limiter", "track_traffic")
_RACE_HEIGHT = 84 + 96 + 180 + 196 + 3 * GAP + MARGIN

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
    "pace": (_LEFT, MARGIN + 2 * (190 + GAP), _TOP, _SIDE_TOP),
    # Beside the pace, with the same laps: over the middle of the screen
    # there is only sky at that height.
    "grip_trend": (_LEFT, MARGIN + 2 * (190 + GAP) + 260 + GAP, _TOP, _SIDE_TOP),
    "session_info": (_LEFT, MARGIN, _TOP, _SIDE_TOP + 84 + GAP),
    # --- the car: bottom, around the centre -----------------------------------
    "gear": (_CENTRE, ("c", 0), _BOTTOM, -MARGIN),
    # Between the two half dials, over the rows of lamps: there is no other
    # place left for a round instrument. On a screen less than a thousand
    # pixels high it reaches some way up into the middle.
    "race_circle": (_CENTRE, ("c", 0), _BOTTOM, -(MARGIN + 2 * 84 + GAP + 1)),
    "speed": (_RIGHT, ("c", -(55 + GAP)), _BOTTOM, -MARGIN),
    "rpm": (_LEFT, ("c", 55 + GAP), _BOTTOM, -MARGIN),
    "delta": (_RIGHT, ("c", -(55 + GAP)), _BOTTOM, -(MARGIN + 84 + GAP)),
    "speed_delta": (_LEFT, ("c", 55 + GAP), _BOTTOM, -(MARGIN + 84 + GAP)),
    "delta_dial": (_CENTRE, ("c", -(55 + GAP + 130)), _BOTTOM, -(MARGIN + 180 + GAP)),
    "speed_delta_dial": (_CENTRE, ("c", 55 + GAP + 130), _BOTTOM, -(MARGIN + 180 + GAP)),
    "gmeter": (_RIGHT, ("c", -(55 + GAP + 260 + GAP)), _BOTTOM, -MARGIN),
    "grip": (_RIGHT, ("c", -(55 + GAP + 260 + GAP + _ROUND + GAP)), _BOTTOM, -MARGIN),
    "fuel_laps": (_LEFT, ("c", 55 + GAP + 260 + GAP), _BOTTOM, -MARGIN),
    "fuel_pct": (_LEFT, ("c", 55 + GAP + 260 + GAP), _BOTTOM, -(MARGIN + 84 + GAP)),
    "speed_dial": (_RIGHT, ("c", -_ASIDE), _BOTTOM, -_DIALS),
    "rpm_dial": (_LEFT, ("c", _ASIDE), _BOTTOM, -_DIALS),
    "theoretical_line": (_RIGHT, ("c", -(_ASIDE + _ROUND + GAP)), _BOTTOM, -_DIALS),
    "controls": (_LEFT, ("c", _ASIDE + _ROUND + GAP), _BOTTOM, -_DIALS),
    # --- the race: right edge -------------------------------------------------
    "flags": (_RIGHT, -MARGIN, _TOP, _SIDE_TOP),
    "pit_limiter": (_RIGHT, -MARGIN, _TOP, _SIDE_TOP + 84 + GAP),
    "track_traffic": (_RIGHT, -MARGIN, _TOP, _SIDE_TOP + 84 + 96 + 2 * GAP),
    "track_map": (_RIGHT, -(MARGIN + _TRAFFIC_WIDTH + GAP), _TOP, _SIDE_TOP),
    "radar": (_RIGHT, -MARGIN, _BOTTOM, -MARGIN),
}

# Below 1600 px, a map beside traffic would intrude into the driver's
# central third. Stack the two gaps beside it above the classification, and
# the pace beside them at the very top. The dials close ranks and sit lower,
# with the G-meter out from under them. The pedals change sides and the line
# goes up beside the lamp of the pit limiter.
_NARROW_SLOTS: dict[str, tuple[float, _Coordinate, float, _Coordinate]] = {
    "track_map": (_LEFT, MARGIN, _TOP, MARGIN),
    "gap_ahead": (_LEFT, MARGIN + 244 + GAP, _TOP, MARGIN),
    "gap_behind": (_LEFT, MARGIN + 244 + GAP, _TOP, MARGIN + 84 + GAP),
    "pace": (_LEFT, MARGIN + 244 + GAP + 190 + GAP, _TOP, MARGIN),
    "session_info": (_LEFT, MARGIN, _TOP, MARGIN + 228 + GAP),
    "theoretical_line": (_RIGHT, -(MARGIN + _LIMITER_WIDTH + GAP), _TOP, MARGIN),
    "delta_dial": (_RIGHT, ("c", -GAP / 2), _BOTTOM, -(MARGIN + 180 + GAP)),
    "speed_delta_dial": (_LEFT, ("c", GAP / 2), _BOTTOM, -(MARGIN + 180 + GAP)),
    "speed_dial": (_RIGHT, ("c", -267), _BOTTOM, -(MARGIN + 180 + GAP)),
    "rpm_dial": (_LEFT, ("c", 267), _BOTTOM, -(MARGIN + 180 + GAP)),
    "controls": (_RIGHT, ("c", -(267 + _ROUND + GAP)), _BOTTOM, -_DIALS),
    "gmeter": (_LEFT, MARGIN, _BOTTOM, -MARGIN),
    "grip": (_RIGHT, ("c", -(55 + GAP + 260 + GAP)), _BOTTOM, -MARGIN),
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
    if screen.width() < 1600:
        slot = _NARROW_SLOTS.get(module_id, slot)
    if slot is None:
        x, y = float(screen.left() + MARGIN), float(screen.top() + MARGIN)
    else:
        anchor_x, pos_x, anchor_y, pos_y = slot
        x = _resolve(pos_x, screen.left(), screen.width()) - anchor_x * width
        y = _resolve(pos_y, screen.top(), screen.height()) - anchor_y * height
        if module_id in _RACE_STACK:
            top = max(MARGIN, min(_SIDE_TOP, screen.height() - _RACE_HEIGHT))
            y -= _SIDE_TOP - top
    x = max(screen.left(), min(x, screen.left() + screen.width() - width))
    y = max(screen.top(), min(y, screen.top() + screen.height() - height))
    return QRect(round(x), round(y), width, height)


def clear_map_slot(
    screen: QRect, initial: QRect, minimum_width: int, occupied: Sequence[QRect]
) -> QRect:
    """Keep the first map clear of restored layers, especially pre-map gap panels."""
    if not any(initial.intersects(other) for other in occupied):
        return initial
    # Try the opposite side. On small screens leave the central third clear
    # and reserve the right column for flags, traffic and the pit limiter.
    if initial.center().x() < screen.center().x():
        third = screen.width() // 3
        room = third - MARGIN - _TRAFFIC_WIDTH - GAP
        width = min(initial.width(), max(minimum_width, room))
        height = round(initial.height() * width / initial.width())
        left = screen.right() + 1 - third
        alternative = QRect(left, screen.top() + _SIDE_TOP, width, height)
    else:
        alternative = QRect(initial)
        alternative.moveTo(screen.left() + MARGIN, screen.top() + MARGIN)
    if screen.contains(alternative) and not any(alternative.intersects(r) for r in occupied):
        return alternative
    return initial


__all__ = ["GAP", "MARGIN", "clear_map_slot", "first_geometry"]
