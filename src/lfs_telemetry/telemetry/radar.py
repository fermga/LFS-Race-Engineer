"""360-degree proximity radar shared by the overlay and the engineer's view."""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from typing import Any

#: A car as drawn on the radar, metres: the observed one in the middle and
#: every other one where it is. LFS cars are 3.1 to 4.7 m long and 1.5 to
#: 2.0 m wide, and InSim does not say which car is how big.
CAR_LENGTH_M = 4.2
CAR_WIDTH_M = 1.8
CAR_RADIUS_M = math.hypot(CAR_LENGTH_M, CAR_WIDTH_M) / 2

# ---------------------------------------------------------------------------
# Side warning geometry (physical values, independent of the colour rings)
# ---------------------------------------------------------------------------
#
# The snapshot gives every other car as the offset of its centre from the
# centre of the observed car, in the observed car's frame (x to the right,
# y forward, metres). LFS cars are 3.1 to 4.7 m long and 1.5 to 2.0 m wide.

#: Two cars overlap nose to tail while their centres are closer than about
#: one car length along the track: only then is there a car *alongside*.
ALONGSIDE_LONG_M = 4.5
#: Sideways, a car alongside sits between half a car width (closer than
#: that it is the car in front or behind, in the same line) and one lane
#: away (beyond that there is room for another car between the two).
ALONGSIDE_LAT_MIN_M = 1.0
ALONGSIDE_LAT_MAX_M = 4.5
#: A car in that lane that is not alongside yet, but within two lengths
#: nose to tail: it is about to be.
CLOSING_LONG_M = 9.0

#: The dial closes in on the nearest car: its range is the one of the
#: settings, a half of it or a third of it, never under :data:`MIN_RANGE_M`.
#: It closes in when the nearest car fits well inside the tighter dial and
#: opens again when that car is about to leave it, so that it does not
#: flip between two ranges with a car at the edge.
ZOOM_FACTORS = (1.0, 0.5, 1.0 / 3.0)
MIN_RANGE_M = 8.0
ZOOM_IN_AT = 0.80
ZOOM_OUT_AT = 0.95

#: What there is on one side of the car.
SIDE_CLEAR = 0
SIDE_CLOSING = 1
SIDE_ALONGSIDE = 2


# Outline of a car: the one just ahead / just behind in the classification,
# the two the driver is racing. Both get the same white outline (where the
# car is says which is which); the other cars have a dark one.
OUTLINE_NONE = 0
OUTLINE_AHEAD = 1
OUTLINE_BEHIND = 2

# x m, y m, distance m, outline, heading against ours in degrees (+ to the left)
RadarCar = tuple[float, float, float, int, float]
_Side = tuple[int, float]
RadarView = tuple[tuple[RadarCar, ...], bool, bool, float | None, float | None, tuple[_Side, _Side]]


def _finite(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def _positions(
    cars: Iterable[Mapping[str, Any]],
) -> Iterable[tuple[Mapping[str, Any], float, float]]:
    for car in cars:
        if not isinstance(car, Mapping) or car.get("view"):
            continue
        x, y = _finite(car.get("x")), _finite(car.get("y"))
        if x is not None and y is not None:
            yield car, x, y


def side_warnings(cars: Iterable[Mapping[str, Any]]) -> tuple[bool, bool]:
    """``(left, right)``: is there a car alongside on that side?

    Depends only on where the cars are, never on the colour thresholds
    the user picks for the rings.
    """
    left, right = side_states(cars)
    return (left[0] == SIDE_ALONGSIDE, right[0] == SIDE_ALONGSIDE)


def side_states(
    cars: Iterable[Mapping[str, Any]],
) -> tuple[tuple[int, float], tuple[int, float]]:
    """``(left, right)``, each ``(what is there, how far ahead of our centre)``.

    ``SIDE_ALONGSIDE`` for a car overlapping ours on that side (what
    :func:`side_warnings` reports), ``SIDE_CLOSING`` for one in that lane
    within :data:`CLOSING_LONG_M` that does not overlap yet, else
    ``SIDE_CLEAR``. The distance is that of the car that decides (the
    nearest one alongside, else the nearest one closing): metres along
    our car, positive ahead of our centre.
    """
    return _side_states((x, y) for _, x, y in _positions(cars))


def _side_states(positions: Iterable[tuple[float, float]]) -> tuple[_Side, _Side]:
    found = {-1: (SIDE_CLEAR, 0.0), 1: (SIDE_CLEAR, 0.0)}
    for x, y in positions:
        if not ALONGSIDE_LAT_MIN_M <= abs(x) <= ALONGSIDE_LAT_MAX_M or abs(y) > CLOSING_LONG_M:
            continue
        level = SIDE_ALONGSIDE if abs(y) <= ALONGSIDE_LONG_M else SIDE_CLOSING
        side = -1 if x < 0 else 1
        best_level, best_y = found[side]
        if level > best_level or (level == best_level and abs(y) < abs(best_y)):
            found[side] = (level, y)
    return (found[-1], found[1])


def _rim_distance(value: Any) -> float | None:
    gap = _finite(value)
    return float(round(gap)) if gap is not None and gap > 0 else None


def quantize_view(view: RadarView, step_m: float) -> RadarView:
    """Round display positions after resolving zoom, overlaps and rim membership."""
    step = _finite(step_m)
    if step is None or step <= 0:
        return view

    def pixel(metres: float) -> float:
        cells = metres / step
        snapped = round(cells) * step if math.isfinite(cells) else metres
        return round(snapped, 3) if math.isfinite(snapped) else metres

    cars, left, right, ahead, behind, (ls, rs) = view
    return (
        tuple((pixel(x), pixel(y), pixel(d), outline, h) for x, y, d, outline, h in cars),
        left,
        right,
        ahead,
        behind,
        ((ls[0], pixel(ls[1])), (rs[0], pixel(rs[1]))),
    )


class RadarModel:
    """Retain only zoom hysteresis for one observed driver, never a snapshot."""

    def __init__(self) -> None:
        self._scale_m = 30.0
        self._zoom = 0

    def _range_at(self, zoom: int) -> float:
        widest = self._scale_m
        return max(min(MIN_RANGE_M, widest), widest * ZOOM_FACTORS[zoom])

    def _auto_range(self, nearest: float, scale_m: float) -> float:
        scale = _finite(scale_m)
        widest = max(5.0, scale) if scale is not None else 30.0
        if widest != self._scale_m:
            self._scale_m = widest
            self._zoom = 0
        zoom = self._zoom
        last = len(ZOOM_FACTORS) - 1
        while zoom < last and nearest <= ZOOM_IN_AT * self._range_at(zoom + 1):
            zoom += 1
        while zoom > 0 and nearest > ZOOM_OUT_AT * self._range_at(zoom):
            zoom -= 1
        self._zoom = zoom
        return self._range_at(zoom)

    def update(
        self,
        snap: Mapping[str, Any],
        scale_m: float = 30.0,
        *,
        step_m: float = 0.0,
        dial_px: float = 0.0,
    ) -> tuple[float, RadarView]:
        """Return range and anonymous display data in the observed car's frame.

        Pass a dial size to match the overlay's half-pixel rounding at the new
        zoom. An explicit positive step takes precedence. With neither, retain
        the original coordinates and distances for a resizable display.
        """
        raw = snap.get("cars")
        traffic = snap.get("traffic")
        if not isinstance(traffic, Mapping):
            traffic = {}
        ahead, behind = traffic.get("ahead_plid"), traffic.get("behind_plid")
        cars: list[RadarCar] = []
        nearest = math.inf
        for car, x, y in _positions(raw if isinstance(raw, list) else ()):
            distance = _finite(car.get("d"))
            if distance is None or distance <= 0:
                continue
            nearest = min(nearest, distance)
            plid = car.get("plid")
            outline = OUTLINE_NONE
            if plid is not None and plid == ahead:
                outline = OUTLINE_AHEAD
            elif plid is not None and plid == behind:
                outline = OUTLINE_BEHIND
            # A steady heading should not force a repaint for every packet.
            heading = round((_finite(car.get("h")) or 0.0) / 3.0) * 3.0
            cars.append((x, y, distance, outline, heading if math.isfinite(heading) else 0.0))

        reach = self._auto_range(nearest, scale_m)
        visible = tuple(car for car in cars if car[2] <= reach)
        outlines = {car[3] for car in visible}
        # Side indications cover a lane even when the dial has a shorter range.
        left, right = _side_states((car[0], car[1]) for car in cars)
        view: RadarView = (
            visible,
            left[0] == SIDE_ALONGSIDE,
            right[0] == SIDE_ALONGSIDE,
            None if OUTLINE_AHEAD in outlines else _rim_distance(traffic.get("ahead_gap_m")),
            None if OUTLINE_BEHIND in outlines else _rim_distance(traffic.get("behind_gap_m")),
            (left, right),
        )
        step = _finite(step_m) or 0.0
        pixels = _finite(dial_px) or 0.0
        if step <= 0 and pixels > 0:
            step = reach / max(1.0, pixels)
        return reach, quantize_view(view, step)
