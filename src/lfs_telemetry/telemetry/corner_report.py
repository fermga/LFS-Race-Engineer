"""What a lap did in each corner, and where the time went.

A lap time is one number; the answer to "where do I lose it" is a table:
for every corner, the speed the car arrived with, the lowest it fell to
and the speed it left with, where the brake went on and where the
throttle was floored again, how long a wheel was locked, spinning or
sliding, and the time from the start of the corner to its end. Laid side
by side for two laps, the last column says in which corner the time is.

The corners come from :mod:`.corners` (any object with ``number``,
``start_m``, ``apex_m`` and ``end_m`` will do). :func:`zones` cuts the
whole lap into those corners and the stretches between them, so that the
times of the zones add up to the lap and no metre is left out.

Positions are lap positions (metres from the finish line); times are on
the lap clock. Everything is read off the lap as recorded: nothing is
smoothed or fitted.
"""

from __future__ import annotations

import itertools
import math
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Protocol

import numpy as np

from .constants import GRAVITY, SPEED_MS_TO_KMH, WHEEL_ORDER_CANON
from .derived import sample_period_s
from .lap import LapTelemetry
from .lap_kpis import FRONT, PEDAL_FULL, PEDAL_ON, REAR, Kpi

#: How far before a corner the search for its braking point starts, and
#: how far after it the search for full throttle goes on, in metres.
APPROACH_M = 250.0
EXIT_M = 250.0
#: Read off the speed alone, a car slows down for a corner when it loses at
#: least this much (km/h) from the fastest of the way in to the slowest of
#: the corner; and a speed this near (km/h) to that fastest is still it.
SLOWS_KMH = 5.0
HOLDS_KMH = 0.5


class CornerLike(Protocol):
    """What this module needs of a corner (see :class:`.corners.Corner`)."""

    @property
    def number(self) -> int: ...
    @property
    def start_m(self) -> float: ...
    @property
    def apex_m(self) -> float: ...
    @property
    def end_m(self) -> float: ...


@dataclass(frozen=True, slots=True)
class CornerFigures:
    """One lap in one corner. Speeds in km/h, positions in metres, times in seconds."""

    entry_kmh: float
    min_kmh: float
    exit_kmh: float
    #: Where the lowest speed was reached.
    min_speed_at_m: float
    #: From the start of the corner to its end.
    time_s: float
    peak_lateral_g: float
    #: Where the brake pedal went on for this corner (``None``: it was not braked for).
    brake_from_m: float | None
    #: Where the throttle was floored again after the lowest speed (``None``: not before
    #: the search gives up, :data:`EXIT_M` after the corner).
    full_throttle_from_m: float | None
    locked_s: float
    spinning_s: float
    sliding_front_s: float
    sliding_rear_s: float
    #: Median front-minus-rear slip angle in the corner, degrees (+ understeer).
    balance_deg: float | None


@dataclass(frozen=True, slots=True)
class Zone:
    """A stretch of the lap: a corner, or what lies between two of them."""

    start_m: float
    end_m: float
    #: Number of the corner, or ``None`` for a stretch between corners.
    corner: int | None
    #: Number of the corner before a stretch and of the one after it (0: the finish line).
    after: int = 0
    before: int = 0


def _values(lap: LapTelemetry, column: str) -> np.ndarray | None:
    frame = lap.enriched
    if column not in frame.columns:
        return None
    try:
        return frame[column].to_numpy(dtype=float, na_value=np.nan)
    except (TypeError, ValueError):
        return None


def _speed(lap: LapTelemetry) -> np.ndarray | None:
    ground = _values(lap, "ground_speed_ms")
    if ground is not None and np.isfinite(ground).any():
        return ground
    return _values(lap, "speed_ms")


def _flag_seconds(
    lap: LapTelemetry, pattern: str, wheels: Sequence[str], rows: np.ndarray, seconds: np.ndarray
) -> float:
    on = np.zeros(rows.shape, dtype=bool)
    for wheel in wheels:
        flag = _values(lap, pattern.replace("*", wheel))
        if flag is not None:
            on |= np.nan_to_num(flag) > 0.5
    return float(seconds[rows & on].sum())


def corner_figures(
    lap: LapTelemetry, corner: CornerLike, *, not_before_m: float | None = None
) -> CornerFigures | None:
    """What ``lap`` did in ``corner``; ``None`` when the lap does not cover it.

    The braking point is looked for from :data:`APPROACH_M` before the
    corner, and no earlier than ``not_before_m`` (the end of the corner
    before it): the braking for the previous corner is not this one's.
    """
    speed = _speed(lap)
    progress = lap.progress
    if speed is None or not progress.available:
        return None
    position = np.asarray(lap.axis.position_m, dtype=float)
    body = np.zeros(position.shape, dtype=bool)
    body[lap.axis.body] = True
    rows = body & (position >= corner.start_m) & (position <= corner.end_m)
    inside = rows & np.isfinite(speed)
    if not inside.any():
        return None
    times = progress.time_at(np.array([corner.start_m, corner.end_m]), reach_m=0.0)
    if not np.isfinite(times).all():
        return None
    entry, leaving = progress.sample(speed, np.array([corner.start_m, corner.end_m]))
    slowest = int(np.flatnonzero(inside)[np.argmin(speed[inside])])
    slowest_m = float(position[slowest])
    seconds = sample_period_s(lap.enriched, cap_holes=True).to_numpy(dtype=float)

    brake = _values(lap, "brake")
    brake_from: float | None = None
    if brake is not None:
        # The first time the pedal is on between the approach and the
        # lowest speed: a driver who releases and presses again on the
        # way in started to brake at the first press.
        earliest = corner.start_m - APPROACH_M
        if not_before_m is not None:
            earliest = max(earliest, not_before_m)
        approach = body & (position >= earliest) & (position <= slowest_m)
        pressed = approach & (np.nan_to_num(brake) > PEDAL_ON)
        if pressed.any():
            brake_from = float(position[np.flatnonzero(pressed)[0]])

    throttle = _values(lap, "throttle")
    floored_from: float | None = None
    if throttle is not None:
        after = body & (position >= slowest_m) & (position <= corner.end_m + EXIT_M)
        floored = after & (np.nan_to_num(throttle) >= PEDAL_FULL)
        if floored.any():
            floored_from = float(position[np.flatnonzero(floored)[0]])

    lateral = _values(lap, "accel_lat_mps2")
    peak_lateral = math.nan
    if lateral is not None and np.isfinite(lateral[rows]).any():
        peak_lateral = float(np.nanmax(np.abs(lateral[rows]))) / GRAVITY

    balance = _values(lap, "slip_angle_balance_rad")
    balance_deg: float | None = None
    if balance is not None and np.isfinite(balance[rows]).any():
        balance_deg = math.degrees(float(np.nanmedian(balance[rows])))

    return CornerFigures(
        entry_kmh=float(entry) * SPEED_MS_TO_KMH,
        min_kmh=float(speed[slowest]) * SPEED_MS_TO_KMH,
        exit_kmh=float(leaving) * SPEED_MS_TO_KMH,
        min_speed_at_m=slowest_m,
        time_s=float(times[1] - times[0]),
        peak_lateral_g=peak_lateral,
        brake_from_m=brake_from,
        full_throttle_from_m=floored_from,
        locked_s=_flag_seconds(lap, "wheel_*_lockup", WHEEL_ORDER_CANON, rows, seconds),
        spinning_s=_flag_seconds(lap, "wheel_*_wheelspin", WHEEL_ORDER_CANON, rows, seconds),
        sliding_front_s=_flag_seconds(lap, "wheel_*_sliding", FRONT, rows, seconds),
        sliding_rear_s=_flag_seconds(lap, "wheel_*_sliding", REAR, rows, seconds),
        balance_deg=balance_deg,
    )


def corner_table(
    laps: Sequence[LapTelemetry], corners: Sequence[CornerLike]
) -> list[list[CornerFigures | None]]:
    """``table[corner][lap]``: every lap in every corner, in the order given."""
    ordered = sorted(corners, key=lambda c: c.start_m)
    # Where the corner before each one ends: its braking is not the next one's.
    previous_end: dict[int, float | None] = {id(corner): None for corner in ordered}
    for before, corner in itertools.pairwise(ordered):
        previous_end[id(corner)] = float(before.end_m)
    return [
        [corner_figures(lap, corner, not_before_m=previous_end[id(corner)]) for lap in laps]
        for corner in corners
    ]


def corner_values(
    topic: str, lap: LapTelemetry, corners: Sequence[CornerLike], index: int
) -> dict[str, Kpi]:
    """What the page *topic* of Studio says of a lap in ``corners[index]``.

    The corners are those of the reference: both laps are read with the same
    edges, the same apex and the same search for the braking point.
    """
    corner = corners[index]
    previous = corners[index - 1].end_m if index else None
    data = corner_figures(lap, corner, not_before_m=previous)
    if data is None:
        return {}
    position = lap.axis.position_m
    inside = (position >= corner.start_m) & (position <= corner.end_m)
    body = np.zeros(len(inside), dtype=bool)
    body[lap.axis.body] = True
    frame = lap.enriched.iloc[inside & body]

    def samples(channel: str) -> np.ndarray:
        if channel not in frame:
            return np.array([], dtype=float)
        values = frame[channel].to_numpy(dtype=float, na_value=np.nan)
        return values[np.isfinite(values)]

    def event(seconds: float, flag: str, wheels: tuple[str, ...] = FRONT + REAR) -> Kpi:
        # The report counts active samples. Missing wheel data cannot certify zero.
        if not len(frame) or any(
            len(samples(f"wheel_{wheel}_{flag}")) != len(frame) for wheel in wheels
        ):
            return Kpi(None)
        return Kpi(seconds, "s", 2)

    def travel(wheels: tuple[str, ...]) -> Kpi:
        spans = []
        for wheel in wheels:
            values = samples(f"wheel_{wheel}_susp_deflect_m")
            if len(values) < 2:
                return Kpi(None)
            low, high = np.percentile(values, (0.5, 99.5))
            spans.append(float(high - low) * 1000)
        return Kpi(max(spans), "mm", 1)

    def angle(channel: str) -> Kpi:
        values = samples(channel)
        return Kpi(math.degrees(float(np.max(np.abs(values)))) if len(values) else None, "°", 1)

    result = {"time": Kpi(data.time_s, "s", 3)}
    if topic in ("engine", "brakes"):
        result["minimum"] = Kpi(data.min_kmh, "km/h", 1)
    if topic in ("engine", "tyres"):
        result["spin"] = event(data.spinning_s, "wheelspin")
    if topic in ("brakes", "tyres"):
        result["lock"] = event(data.locked_s, "lockup")
    if topic in ("balance", "tyres"):
        result["front"] = event(data.sliding_front_s, "sliding", FRONT)
        result["rear"] = event(data.sliding_rear_s, "sliding", REAR)
    if topic == "engine":
        point = data.full_throttle_from_m
        result["throttle"] = Kpi(None if point is None else point - corner.apex_m, "m")
        result["exit"] = Kpi(data.exit_kmh, "km/h", 1)
    elif topic == "brakes":
        point = data.brake_from_m
        result["brake"] = Kpi(None if point is None else corner.apex_m - point, "m")
        result["entry"] = Kpi(data.entry_kmh, "km/h", 1)
    elif topic == "suspension":
        result.update(
            front=travel(FRONT), rear=travel(REAR), roll=angle("roll"), pitch=angle("pitch")
        )
    elif topic == "balance":
        result.update(
            balance=Kpi(data.balance_deg, "°", 1), lateral=Kpi(data.peak_lateral_g, "g", 2)
        )
    return result


def slowing_points(
    position_m: np.ndarray, kmh: np.ndarray, corners: Sequence[CornerLike]
) -> list[float | None]:
    """Where a lap began to slow down for each corner, read off its speed alone.

    ``kmh`` is the speed of the lap at the places ``position_m`` (metres
    from the line, growing); ``corners`` in the order driven. For each one,
    the last place where the car still went as fast as it got on the way
    in: from :data:`APPROACH_M` before the corner, and no earlier than the
    end of the corner before it, to the slowest point of the corner.
    ``None`` for a corner it did not slow down for (:data:`SLOWS_KMH`) and
    for one the lap has no speed in.

    It is what :attr:`CornerFigures.brake_from_m` says of a lap with its
    pedals, for a car of which only the speed is known: a driver who lifts
    before he brakes began to slow down where he lifted. Set a figure of
    this beside another of this, not beside one read off the pedal.
    """
    position = np.asarray(position_m, dtype=float)
    speed = np.asarray(kmh, dtype=float)
    known = np.isfinite(position) & np.isfinite(speed)
    out: list[float | None] = []
    not_before = -math.inf
    for corner in corners:
        inside = np.flatnonzero(known & (position >= corner.start_m) & (position <= corner.end_m))
        earliest = max(corner.start_m - APPROACH_M, not_before)
        not_before = float(corner.end_m)
        if not inside.size:
            out.append(None)
            continue
        low = int(inside[np.argmin(speed[inside])])
        approach = np.flatnonzero(known & (position >= earliest) & (position <= position[low]))
        top = float(np.max(speed[approach]))
        # A car that holds its top speed for a while slows down from the end of that.
        high = int(approach[np.flatnonzero(speed[approach] >= top - HOLDS_KMH)[-1]])
        fell = speed[high] - speed[low] >= SLOWS_KMH
        out.append(float(position[high]) if fell else None)
    return out


def zones(corners: Sequence[CornerLike], lap_length_m: float) -> list[Zone]:
    """The lap from the finish line to the finish line, cut at the corners.

    Every corner is a zone; so is every stretch between two corners, from
    the line to the first corner and from the last corner to the line.
    The zones follow each other without a gap, so their times add up to
    the lap time. A corner that reaches past the line is cut there.
    """
    out: list[Zone] = []
    at = 0.0
    previous = 0
    for corner in sorted(corners, key=lambda c: c.start_m):
        start = min(max(float(corner.start_m), at), lap_length_m)
        end = min(max(float(corner.end_m), start), lap_length_m)
        if start > at:
            out.append(Zone(at, start, None, after=previous, before=corner.number))
        if end > start:
            out.append(Zone(start, end, corner.number))
            previous = corner.number
        at = max(at, end)
    if lap_length_m > at:
        out.append(Zone(at, lap_length_m, None, after=previous, before=0))
    return out


def zone_times(lap: LapTelemetry, cut: Sequence[Zone]) -> np.ndarray:
    """Seconds ``lap`` took over each zone (NaN for one it does not cover)."""
    progress = lap.progress
    if not cut or not progress.available:
        return np.full(len(cut), np.nan)
    edges = np.array([cut[0].start_m, *[zone.end_m for zone in cut]], dtype=float)
    return np.diff(progress.time_at(edges))


__all__ = [
    "APPROACH_M",
    "EXIT_M",
    "CornerFigures",
    "CornerLike",
    "Zone",
    "corner_figures",
    "corner_table",
    "corner_values",
    "slowing_points",
    "zone_times",
    "zones",
]
