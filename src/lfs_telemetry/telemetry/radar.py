"""360-degree proximity radar shared by the overlay and the engineer's view."""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from typing import Any, NamedTuple

#: The body of a car, metres. LFS cars are 3.1 to 4.7 m long and 1.5 to 2.0 m
#: wide, and InSim does not say which car is how big.
CAR_LENGTH_M = 4.2
CAR_WIDTH_M = 1.8

#: Sideways from our centre, a car closer than this is in our line, ahead or
#: behind, and not on one side.
IN_LINE_M = 1.0

#: The dial closes in on the nearest car: its range is the one of the
#: settings, a half of it or a third of it, never under :data:`MIN_RANGE_M`.
#: It closes in when the nearest car fits well inside the tighter dial and
#: opens again when that car is about to leave it, so that it does not
#: flip between two ranges with a car at the edge.
ZOOM_FACTORS = (1.0, 0.5, 1.0 / 3.0)
MIN_RANGE_M = 8.0
ZOOM_IN_AT = 0.80
ZOOM_OUT_AT = 0.95

# x m, y m, heading against ours in degrees (+ to the left), its tag
RadarCar = tuple[float, float, float, Any]
# m along the track to a raced car beyond the dial, its tag
RimGap = tuple[float, Any]
# cars on the dial, the raced ones ahead and behind when beyond it, lamps lit (left, right)
RadarView = tuple[tuple[RadarCar, ...], RimGap | None, RimGap | None, tuple[bool, bool]]


class _Car(NamedTuple):
    """A car of the last snapshot in our frame, and how each figure changes in a second."""

    x: float
    y: float
    heading: float
    vx: float
    vy: float
    turn: float
    plid: Any
    tag: Any


def _finite(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return number if math.isfinite(number) else None


def _cars(raw: Any, tags: Mapping[Any, Any]) -> Iterable[_Car]:
    for car in raw if isinstance(raw, list) else ():
        if not isinstance(car, Mapping) or car.get("view"):
            continue
        x, y, distance = (_finite(car.get(key)) for key in ("x", "y", "d"))
        if x is None or y is None or distance is None or distance <= 0:
            continue
        heading, vx, vy, turn = (_finite(car.get(key)) or 0.0 for key in ("h", "vx", "vy", "w"))
        plid = car.get("plid")
        yield _Car(x, y, heading, vx, vy, turn, plid, tags.get(plid))


def body_distance_m(x: float, y: float, heading_deg: float) -> float:
    """From our centre to the closest point of a car whose centre is at (*x*, *y*).

    The rings of the dial are around our centre too, so a car touches one of
    them on the screen when this is the radius of the ring.
    """
    turn = math.radians(heading_deg)
    along = abs(y * math.cos(turn) - x * math.sin(turn)) - CAR_LENGTH_M / 2
    across = abs(x * math.cos(turn) + y * math.sin(turn)) - CAR_WIDTH_M / 2
    return math.hypot(max(0.0, along), max(0.0, across))


def _rim(value: Any, tag: Any) -> RimGap | None:
    gap = _finite(value)
    return (float(round(gap)), tag) if gap is not None and gap > 0 else None


def quantize_view(view: RadarView, step_m: float) -> RadarView:
    """Round the places of the cars once the zoom, the rim and the lamps are settled."""
    step = _finite(step_m)
    if step is None or step <= 0:
        return view

    def pixel(metres: float) -> float:
        cells = metres / step
        snapped = round(cells) * step if math.isfinite(cells) else metres
        return round(snapped, 3) if math.isfinite(snapped) else metres

    cars, ahead, behind, lamps = view
    placed = tuple((pixel(x), pixel(y), heading, tag) for x, y, heading, tag in cars)
    return placed, ahead, behind, lamps


class RadarModel:
    """The cars around one observed driver, and the zoom of the dial that shows them."""

    def __init__(self) -> None:
        self._scale_m = 30.0
        self._zoom = 0
        self._cars: tuple[_Car, ...] = ()
        # The raced cars, ahead and behind: which they are and how far.
        self._raced: tuple[tuple[Any, RimGap | None], ...] = ()

    @property
    def moving(self) -> bool:
        """Does any car change its place around ours?"""
        return any(car.vx or car.vy or car.turn for car in self._cars)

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

    def read(self, snap: Mapping[str, Any], tags: Mapping[Any, Any] | None = None) -> None:
        """Take the cars of a new snapshot.

        *tags* gives, by player ID, what each view needs to colour a car as on
        its map.
        """
        traffic = snap.get("traffic")
        if not isinstance(traffic, Mapping):
            traffic = {}
        tags = tags or {}
        self._cars = tuple(_cars(snap.get("cars"), tags))
        self._raced = tuple(
            (plid, _rim(traffic.get(f"{side}_gap_m"), tags.get(plid)))
            for side in ("ahead", "behind")
            for plid in (traffic.get(f"{side}_plid"),)
        )

    def view(
        self, scale_m: float = 30.0, red_m: float = 2.0, *, after_s: float = 0.0
    ) -> tuple[float, RadarView]:
        """Range and cars in our frame, *after_s* seconds past the snapshot.

        A car inside *red_m* lights the lamp of its side. One in our line, ahead
        or behind, lights both.
        """
        placed: list[tuple[float, Any, RadarCar]] = []
        nearest = math.inf
        left = right = False
        for x, y, heading, vx, vy, turn, plid, tag in self._cars:
            x, y, heading = x + vx * after_s, y + vy * after_s, heading + turn * after_s
            distance = math.hypot(x, y)
            nearest = min(nearest, distance)
            # A steady heading should not force a repaint for every packet.
            heading = float(round(heading)) if math.isfinite(heading) else 0.0
            # The red ring can be wider than the dial while this is close to a car.
            if min(distance, body_distance_m(x, y, heading)) <= red_m:
                left |= x < IN_LINE_M
                right |= x > -IN_LINE_M
            placed.append((distance, plid, (x, y, heading, tag)))
        reach = self._auto_range(nearest, scale_m)
        seen = [(plid, car) for distance, plid, car in placed if distance <= reach]
        on_dial = {plid for plid, _car in seen if plid is not None}
        ahead, behind = (gap if plid not in on_dial else None for plid, gap in self._raced)
        return reach, (tuple(car for _plid, car in seen), ahead, behind, (left, right))
