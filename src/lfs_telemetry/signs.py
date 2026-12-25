"""Shapes that the overlay and the Observer page draw alike, as SVG path data.

There is one definition of each. The page puts the data in its drawings as
it is, and ``studio.widgets.live_modules._symbols`` turns it into Qt paths.
The data has only absolute ``M``, ``L``, ``Q``, ``C`` and ``Z``, so a reader
needs to know no more than that. Lengths are in the units of each drawing,
y grows downwards and angles are degrees clockwise from the right.
"""

from __future__ import annotations

import math
from typing import NamedTuple


def _at(x: float, y: float) -> str:
    return f"{round(x, 3) + 0.0:g} {round(y, 3) + 0.0:g}"  # + 0.0: never "-0"


def _arc(x: float, y: float, rx: float, ry: float, start: float, sweep: float) -> str:
    """An arc of the ellipse around (x, y). The data has to be at its *start*."""
    steps = math.ceil(abs(sweep) / 90.0)
    turn = math.radians(sweep) / steps
    pull = 4.0 / 3.0 * math.tan(turn / 4.0)
    angle = math.radians(start)
    data = ""
    for _ in range(steps):
        cos, sin = math.cos(angle), math.sin(angle)
        angle += turn
        end_cos, end_sin = math.cos(angle), math.sin(angle)
        points = (
            _at(x + rx * (cos - pull * sin), y + ry * (sin + pull * cos)),
            _at(x + rx * (end_cos + pull * end_sin), y + ry * (end_sin - pull * end_cos)),
            _at(x + rx * end_cos, y + ry * end_sin),
        )
        data += "C" + " ".join(points)
    return data


def _box(
    x: float, y: float, width: float, height: float, radius: float = 0.0, *, hole: bool = False
) -> str:
    """A rectangle, with round corners if it has a *radius*. A hole goes the other way round."""
    left, right = x + radius, x + width - radius
    top, bottom = y + radius, y + height - radius
    corners = [(right, top, -90), (right, bottom, 0), (left, bottom, 90), (left, top, 180)]
    turn = 90
    if hole:
        corners = [(cx, cy, start + turn) for cx, cy, start in reversed(corners)]
        turn = -turn
    data = ""
    for cx, cy, start in corners:
        at = math.radians(start)
        data += "L" if data else "M"
        data += _at(cx + radius * math.cos(at), cy + radius * math.sin(at))
        if radius:
            data += _arc(cx, cy, radius, radius, start, turn)
    return data + "Z"


class Sign(NamedTuple):
    """A small drawing that stands for a word."""

    #: What it fills: x, y, width, height.
    box: tuple[float, float, float, float]
    #: Filled. Parts that lie over each other add up, and holes are cut out.
    solid: str = ""
    #: Drawn with a line of round ends, of width *line*.
    lines: str = ""
    line: float = 0.0
    #: What is behind it, in the colour of the background.
    back: str = ""


def _chequered() -> Sign:
    """The flag at the finish: the pole and the light squares, over the cloth."""
    columns, rows, side = 4, 3, 4.2
    squares = "".join(
        _box(2.5 + column * side, 1.4 + row * side, side, side)
        for column in range(columns)
        for row in range(column % 2, rows, 2)
    )
    return Sign(
        (0.0, 0.0, 20.0, 22.0),
        solid=_box(0.6, 0.6, 1.9, 20.8, 0.9) + squares,
        back=_box(2.5, 1.4, columns * side, rows * side),
    )


SIGNS = {
    # A fuel pump with its hose, as on the dashboard of a car.
    "pump": Sign(
        (0.0, 0.0, 20.0, 22.0),
        solid=_box(1.8, 0.8, 11.0, 18.6, 1.7)
        + _box(0.3, 18.6, 14.0, 2.7, 0.6)
        + _box(3.9, 3.0, 6.8, 5.6, 0.5, hole=True),
        lines="M12.6 10.6Q15.2 10.6 15.2 13L15.2 15.6C15.2 18 18.8 18 18.8 15.6L18.8 7L15 2.6",
        line=1.6,
    ),
    "chequered": _chequered(),
    # What a tyre past its limit does: a padlock, a wheel that turns and an
    # arrow to both sides, each around its centre.
    "lock": Sign(
        (-6.55, -7.3, 13.1, 14.6),
        solid=_box(-6.55, -2.25, 13.1, 9.6, 2.55) + _box(-1.05, 0.75, 2.1, 3.6, 1.05, hole=True),
        lines="M-3.5 -1.7" + _arc(0.0, -1.7, 3.5, 4.5, 180, 180),
        line=2.1,
    ),
    "spin": Sign(
        (-7.5, -7.0, 15.0, 14.0),
        lines="M5.002 -1.501" + _arc(-0.6, 0.0, 5.8, 5.8, -15, -290) + "M0.4 -2.5L5.4 -1L6.4 -6",
        line=2.1,
    ),
    "slide": Sign(
        (-9.2, -5.2, 18.4, 10.4),
        lines="M-8 0L8 0M-4 -4L-8 0L-4 4M4 -4L8 0L4 4",
        line=2.1,
    ),
}

# The picture of the grip: a car from above, nose up, and its four tyres.
# Each shape is around its own centre, and the car around that of the picture.
GRIP_PICTURE = (186, 180)
CAR = (62.0, 156.0)
CAR_BODY = (
    "M-31 62.4L-31 -35.1Q-28.52 -78 -17.36 -78L17.36 -78Q28.52 -78 31 -35.1"
    "L31 62.4Q31 78 21.08 78L-21.08 78Q-31 78 -31 62.4Z"
)
CAR_GLASS = "M-23.25 -17.94L-17.67 -42.9L17.67 -42.9L23.25 -17.94Z"
CAR_REAR_GLASS = _box(-19.84, 32.76, 39.68, 14.04, 3.72)

TYRE = (44.0, 72.0)
#: Centre of the rear right tyre. The other three mirror it.
AXLE = (57.0, 44.0)
TYRE_SHAPE = _box(-22.0, -36.0, *TYRE, 11.5)
#: Two grooves along the tyre, and the cuts of its shoulders.
TYRE_GROOVES = "M-7.333 -36L-7.333 36M7.333 -36L7.333 36"
TYRE_CUTS = "".join(
    f"M{side * 22} {y + 3}L{side * 13} {y - 1}" for y in range(-24, 25, 12) for side in (-1, 1)
)

#: Grip in hand of each colour of a tyre, in rounded per cent: from, to.
GRIP_LEVELS = {"good": (31, 100), "near": (16, 30), "past": (1, 15), "far": (0, 0)}
