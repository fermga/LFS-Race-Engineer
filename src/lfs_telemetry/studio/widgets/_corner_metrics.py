"""The words of the per-corner readouts of the topic pages.

The figures are those of :func:`~lfs_telemetry.telemetry.corner_report.corner_values`.
"""

from __future__ import annotations

from ...telemetry.lap_kpis import Kpi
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
