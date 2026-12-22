"""Per-corner readouts for the topic pages, using the same geometry as Summary."""

from __future__ import annotations

import math
from collections.abc import Sequence

import numpy as np

from ...telemetry import LapTelemetry
from ...telemetry.corner_report import corner_figures
from ...telemetry.corners import Corner
from ...telemetry.lap_kpis import FRONT, REAR, Kpi
from ..i18n import tr
from ._analysis_values import comparison


def corner_labels(topic: str) -> dict[str, tuple[str, str]]:
    """Each title and its on-demand explanation, in display order."""
    labels = {
        "time": (
            tr("Corner time"),
            tr(
                "Time between the two edges of the numbered band. The time difference graph above the plots accumulates from the start of the lap."
            ),
        ),
    }
    if topic == "engine":
        labels.update(
            minimum=(tr("Minimum speed"), tr("Lowest recorded speed inside this corner.")),
            throttle=(
                tr("Full throttle after apex"),
                tr(
                    "Full throttle measures metres after the apex when the throttle reaches 98 % from minimum speed onwards. A negative value means before the apex."
                ),
            ),
            spin=(tr("Wheelspin"), tr("Time with at least one wheel spinning inside this corner.")),
            exit=(
                tr("Exit speed"),
                tr("Speed at the end of the numbered band, at the same distance on both laps."),
            ),
        )
    elif topic == "brakes":
        labels.update(
            brake=(
                tr("Braking before apex"),
                tr("Brakes measures metres before the apex at the first brake input above 2 %."),
            ),
            entry=(
                tr("Entry speed"),
                tr("Speed at the start of the numbered band, at the same distance on both laps."),
            ),
            minimum=(tr("Minimum speed"), tr("Lowest recorded speed inside this corner.")),
            lock=(tr("Locked"), tr("Time with at least one wheel locked inside this corner.")),
        )
    elif topic == "suspension":
        travel = tr(
            "Largest suspension travel of either wheel on this axle in the corner, from the 0.5th to the 99.5th percentile. This does not measure ground clearance."
        )
        angle = tr("Largest absolute body angle inside the corner, regardless of direction.")
        labels.update(
            front=(tr("Front travel used"), travel),
            rear=(tr("Rear travel used"), travel),
            roll=(tr("Peak roll"), angle),
            pitch=(tr("Peak pitch"), angle),
        )
    elif topic in ("balance", "tyres"):
        if topic == "balance":
            labels.update(
                balance=(
                    tr("Slip balance"),
                    tr(
                        "Median front minus rear slip angle within this band. Positive means more front slip, negative means more rear slip."
                    ),
                ),
                lateral=(
                    tr("Peak lateral"),
                    tr("Largest absolute lateral acceleration recorded in the corner."),
                ),
            )
        else:
            labels.update(
                lock=(tr("Locked"), tr("Time with at least one wheel locked inside this corner.")),
                spin=(
                    tr("Wheelspin"),
                    tr("Time with at least one wheel spinning inside this corner."),
                ),
            )
        sliding = tr(
            "Time with either wheel of this axle sliding sideways in this corner. Overlap counts once."
        )
        labels.update(
            front=(tr("Front sliding"), sliding),
            rear=(tr("Rear sliding"), sliding),
        )
    else:
        return {}
    return labels


def corner_values(
    topic: str, lap: LapTelemetry, corners: Sequence[Corner], index: int
) -> dict[str, Kpi]:
    """Use the same reference corner, apex and braking search window on both laps."""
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


def corner_change(key: str, value: Kpi, other: Kpi) -> str:
    """Earlier has opposite signs on the two sides of the apex."""
    if key not in ("brake", "throttle"):
        return comparison(value, other)
    if value.value is None or other.value is None:
        return ""
    shift = round((value.value - other.value) * (-1 if key == "brake" else 1))
    if shift < 0:
        return tr("{n} m earlier").format(n=-shift)
    if shift > 0:
        return tr("{n} m later").format(n=shift)
    return ""
