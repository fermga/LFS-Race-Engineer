"""Shapes that the overlay and the Observer page draw alike, as SVG path data.

There is one definition of each. The page puts the data in its drawings as
it is, and ``studio.widgets.live_modules._symbols`` turns it into Qt paths.
The data has only absolute ``M``, ``L``, ``Q``, ``C`` and ``Z``, so a reader
needs to know no more than that. Lengths are in the units of each drawing,
y grows downwards and angles are degrees clockwise from the right.

At the end are the figures both need to light their lamps at the same moment
and to read a bar or a dial alike.
"""

from __future__ import annotations

import math
from itertools import pairwise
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


def _around(radius: float, angle: float) -> tuple[float, float]:
    at = math.radians(angle)
    return radius * math.cos(at), radius * math.sin(at)


def _ring(outer: float, inner: float) -> str:
    """A ring around the origin. Its hole goes the other way round."""
    return (
        f"M{_at(outer, 0)}{_arc(0, 0, outer, outer, 0, 360)}Z"
        f"M{_at(inner, 0)}{_arc(0, 0, inner, inner, 0, -360)}Z"
    )


def _sector(outer: float, inner: float, start: float, sweep: float) -> str:
    """The part of a ring between two angles."""
    end = start + sweep
    return (
        f"M{_at(*_around(outer, start))}{_arc(0, 0, outer, outer, start, sweep)}"
        f"L{_at(*_around(inner, end))}{_arc(0, 0, inner, inner, end, -sweep)}Z"
    )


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
    # What is compared with the best lap: the time and the speed.
    "stopwatch": Sign(
        (-8.7, -12.0, 17.4, 20.7),
        solid=_box(-3.4, -12.0, 6.8, 2.2, 1.0) + _box(-1.0, -10.6, 2.0, 3.0),
        lines="M7.6 0" + _arc(0.0, 0.0, 7.6, 7.6, 0, 360) + "M0 0.4L0 -3.9M5.7 -6.9L6.9 -8.1",
        line=2.2,
    ),
    "speedometer": Sign(
        (-9.1, -9.1, 18.2, 14.8),
        solid=_box(-1.9, -1.9, 3.8, 3.8, 1.9),
        lines=f"M{_at(*_around(8.0, 150.0))}{_arc(0.0, 0.0, 8.0, 8.0, 150, 240)}M0 0L3.9 -3.9",
        line=2.2,
    ),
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

# A car, on every map and instrument: an arrow that points where its nose does,
# around the middle of the car and with a radius of one. From one car to
# another only the colour changes, which is that of ``telemetry.map_markers``.
CAR_POINTS = ((0.0, -1.0), (0.72, 0.8), (0.0, 0.48), (-0.72, 0.8))
CAR_ARROW = "M" + "L".join(_at(*point) for point in CAR_POINTS) + "Z"
#: And without a heading.
CAR_SQUARE = _box(-0.58, -0.58, 1.16, 1.16, 0.15)
#: Its radius on the instruments, whatever their zoom.
CAR_RADIUS = 9.0

# The picture of the grip: a car and its four tyres, from above. Each shape is
# around its own centre, and the car around that of the picture.
GRIP_PICTURE = (186, 180)
#: Radius of the car in the middle of it, which is alone there.
GRIP_CAR = 3.0 * CAR_RADIUS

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

# The pedals from the front, in the order they have in the car: a wide brake
# and a long, slanted throttle, so that each is known by its shape too. Each
# one is around its own centre and fills from the bottom.
PEDAL_HEIGHT = 54.0
PEDALS = {
    "clutch": _box(-14.0, -27.0, 28.0, PEDAL_HEIGHT, 7.0),
    "brake": _box(-16.0, -27.0, 32.0, PEDAL_HEIGHT, 7.0),
    "throttle": "M-8 -27L10 -27Q13 -27 12.6 -23L9 23Q8.6 27 5 27L-8 27"
    "Q-12 27 -11.7 23L-11 -23Q-10.8 -27 -8 -27Z",
}
#: The grooves of the rubber, drawn over the level.
PEDAL_GROOVES = {
    name: "".join(f"M{-half} {y}L{half} {y}" for y in (-16, -5.333, 5.333, 16))
    for name, half in (("clutch", 9), ("brake", 9), ("throttle", 6))
}

# The steering wheel, straight ahead and around its hub: the spokes, the rim
# over them, the two grips, and at the top the mark that tells how it is turned.
WHEEL_RADIUS = 31.2
WHEEL_SPOKES = (
    "M-23.2 -3.2L-8 -6.5Q0 -9 8 -6.5L23.2 -3.2L22.4 5.2L9 5.6Q5.6 9 4.6 13"
    "L4.2 23L-4.2 23L-4.6 13Q-5.6 9 -9 5.6L-22.4 5.2Z"
)
WHEEL_RIM = _ring(30.0, 23.0)
WHEEL_GRIPS = _sector(WHEEL_RADIUS, 21.6, 148.0, 52.0) + _sector(WHEEL_RADIUS, 21.6, -20.0, 52.0)
WHEEL_MARK = _sector(WHEEL_RADIUS, 21.8, -98.0, 16.0)
WHEEL_HUB = 7.0
#: LFS gives the angle of the front wheels, a few degrees in most corners. The
#: drawn wheel turns this many times as far, and never past the second figure:
#: near half a turn it would no longer say to which side.
STEER_GAIN = 4.0
STEER_REACH = 170.0


def wheel_turn(steer_deg: float) -> float:
    """How far the drawn wheel turns for an angle of the front wheels, in degrees."""
    return max(-STEER_REACH, min(STEER_REACH, STEER_GAIN * steer_deg))


# The instrument the radar and the theoretical line share, from its centre: the
# edge of its glass and the lamps on both sides of it.
DIAL_GLASS = 80.0
DIAL_LAMPS = 88.0
#: Where the radar has a car as far away as its range, which fits in the glass.
RADAR_REACH = DIAL_GLASS - CAR_RADIUS - 3.5
# How far each lamp goes up and down from the middle of its side, in degrees,
# and how wide its light, its dark edge and its halo are.
SIDE_LAMP_DEG = 44.0
SIDE_LAMP, SIDE_LAMP_EDGE, SIDE_LAMP_HALO = 7.0, 9.4, 13.0
#: How solid the halo is.
SIDE_LAMP_GLOW = 0.24


class _RoadDial(NamedTuple):
    """The road ahead on the dial of the theoretical line, from its centre.

    The ground leans back. A point *q* up it, at the scale of the pivot, is
    drawn ``lean * q / z`` above the pivot and ``z = 1 + depth * q`` times
    smaller.
    """

    #: The glass is cut straight at its foot, over the figures.
    foot: float = 50.0
    #: The car, below the centre.
    car_y: float = 30.0
    lean: float = 0.74
    depth: float = 0.00568
    #: Half the width of the line and of its dark edge. Far away they grow.
    line: float = 1.67
    line_edge: float = 2.74
    line_far: float = 277.5
    #: Half the depth of the paint across the road where a sector ends, and at
    #: the finish, which is chequered with this many squares from edge to edge.
    sector: float = 2.0
    finish: float = 3.4
    squares: int = 10
    #: The way through the pits begins and ends inside the road, and is as wide
    #: as on the maps from this many metres on.
    lane_opens_m: float = 30.0
    #: Metres between the car and the top of the glass, until the driver zooms.
    ahead_m: float = 85.0
    #: The lamp is lit in full once the line is this far out from under the car,
    #: and its light grows for four metres more.
    lit_m: float = 0.3

    @property
    def pivot(self) -> float:
        """Where the centre of the dial is, measured from the car up the ground."""
        return -self.car_y / (self.lean + self.depth * self.car_y)

    @property
    def top(self) -> float:
        """And where the top of the glass is."""
        return DIAL_GLASS / (self.lean - self.depth * DIAL_GLASS)

    @property
    def nearest(self) -> float:
        """Behind the eye there is nothing to draw: points are kept in front of it."""
        return -0.86 / self.depth


ROAD_DIAL = _RoadDial()


class _Circle(NamedTuple):
    """The lap as a circle on the same dial, from its centre (see ``telemetry.race_circle``)."""

    #: The radius of the road, and how wide it is drawn.
    road: float = 61.0
    road_width: float = 11.0
    #: The cars in the pit lane are inside it, at this radius.
    pit: float = 40.0
    #: How large the arrow of a car is: on the road, the observed one, and in the pits.
    car: float = 8.0
    car_own: float = 10.5
    car_pit: float = 6.0
    #: The lap is split in this many parts round the edge of the glass, as a clock.
    parts: int = 12


CIRCLE = _Circle()


class _Gauge(NamedTuple):
    """The parts of a dial with a needle, from its centre."""

    #: The coloured stretches along the edge and the marks of the scale: from
    #: *tick_out*, those with a number to *tick_in* and the others not as far.
    zone: float = 90.5
    tick_out: float = 87.0
    tick_in: float = 76.0
    half_tick_in: float = 81.0
    #: How near the edge the numbers come.
    numbers_out: float = 72.0
    tip: float = 79.0
    hub: float = 9.0
    #: The needle turns clockwise, as far to one side of the top as to the
    #: other. The figure is in the gap it never crosses.
    sweep: float = 270.0
    #: Half a dial, for a difference: there is nothing under it but the figure,
    #: *foot* below the centre, and the needle leaves it clear.
    half_sweep: float = 150.0
    half_foot: float = 20.0
    half_needle_from: float = 32.0


GAUGE = _Gauge()


class GaugeScale(NamedTuple):
    """What a dial with a needle says, in the unit of its numbers."""

    low: float
    high: float
    #: From one number to the next, and the marks there are for each.
    step: float
    parts: int
    #: Coloured stretches: from, to, and what the needle means there.
    zones: tuple[tuple[float, float, str], ...] = ()


def rev_scale(limit_rpm: float) -> GaugeScale:
    """The rev counter, in thousands, up to a whole number past the limit.

    So the needle has somewhere to go when the engine is taken over it.
    """
    limit = limit_rpm / 1000.0
    high = math.ceil(limit + 0.5)
    step = 1 if high <= 11 else 2
    high += high % step
    red = limit * RPM_RED_FROM
    zones = ((limit * RPM_CAUTION_FROM, red, "caution"), (red, float(high), "bad"))
    return GaugeScale(0.0, float(high), float(step), 2, zones)


def speed_scale(full_kmh: float) -> GaugeScale:
    """The speedometer: a mark every 10 km/h, and never more numbers than can be read."""
    if full_kmh <= 200.0 and full_kmh % 20.0 == 0.0:
        return GaugeScale(0.0, full_kmh, 20.0, 2)
    return GaugeScale(0.0, full_kmh, 50.0, 5)


def difference_scale(end: float, *, less_is_better: bool) -> GaugeScale:
    """A difference, with nothing in the middle and *end* at both sides."""
    clear = 0.02 * end  # of the mark in the middle
    less, more = ("good", "bad") if less_is_better else ("bad", "good")
    return GaugeScale(-end, end, end / 2.0, 4, ((-end, -clear, less), (clear, end, more)))


#: Share of the rev limit at which the yellow of the rev counter starts and
#: the blue shift lights come on, and at which its red does and the two lamps
#: at the end flash: with a limit of 8000 rpm, 6700 and 7600.
RPM_CAUTION_FROM = 0.84
RPM_RED_FROM = 0.95
#: Where each colour of the shift lights starts, and where the row is full.
#: After a change of gear the revs seldom fall below the first.
_COLOURS_FROM = (0.60, 0.72, RPM_CAUTION_FROM, RPM_RED_FROM)
LAMPS_PER_COLOUR = 5
#: Where each lamp of the row comes on, and the limit itself.
SHIFT_LIGHT_STEPS = (
    *(
        start + (end - start) * n / LAMPS_PER_COLOUR
        for start, end in pairwise(_COLOURS_FROM)
        for n in range(LAMPS_PER_COLOUR)
    ),
    1.0,
)
END_LAMPS = 2
#: Lamps on each side of the middle in the rows against the best lap: all of
#: one side are lit at the end of the scale. The last one lit shines in part,
#: and the smallest difference that is written lights the first one this much.
DELTA_LAMPS = 8
DELTA_LAMP_LEAST = 0.3
#: How long a lamp that flashes stays lit, and then dark: four times a second.
FLASH_S = 0.125
#: Band around the pit lane limit that counts as "on the limit", km/h. LFS
#: penalises speeding there, so above it the lamp of the limiter flashes.
PIT_SPEED_TOLERANCE_KMH = 1.0

#: The levels of the fuel. "Low" is the last lap on which a stop can still be
#: planned, and "critical" means that the tank does not reach the end of the lap.
FUEL_LAPS_LOW = 2.0
FUEL_LAPS_CRITICAL = 1.0
#: In a race over a number of laps they go by the laps of fuel left over at
#: the flag: "low" below this margin, "critical" below none.
FUEL_MARGIN_LOW = 0.5
#: And while no consumption is known, by the per cent of the tank.
FUEL_PCT_LOW = 15.0
FUEL_PCT_CRITICAL = 5.0

# The scales until the user sets them. Only that of the speed against the best
# lap is fixed.
DELTA_SCALE_MS = 2000
SPEED_DELTA_SCALE_KMH = 20.0
REV_LIMIT_RPM = 8000
SPEED_SCALE_KMH = 300
G_SCALE = 2.0
PIT_LIMIT_KMH = 80.0
PIT_LIMIT_RANGE_KMH = 20.0, 200.0
#: The radar, in metres: how far its edge is and where its three rings are.
RADAR_SCALE_M = 30.0
RADAR_RED_M = 2.0
RADAR_YELLOW_M = 5.0
RADAR_WHITE_M = 12.0
