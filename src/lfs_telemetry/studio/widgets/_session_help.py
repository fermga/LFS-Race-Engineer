"""On-demand explanations of session figures and plots."""

from __future__ import annotations

from ...telemetry.display import display_for
from ..i18n import tr


def session_help(title: str) -> str:
    """Explain a translated tile or plot title in the current language."""
    if title == tr("Laps"):
        return tr("Counts all loaded laps, including those left out of the averages.")
    if title == tr("Best lap"):
        return tr("Your fastest valid lap. The number after L identifies the lap.")
    if title == tr("Best sector sum"):
        return tr(
            "The smallest sum of sectors from a single flying lap. Sector times use "
            "interpolated crossings, so the sum can differ from the recorded lap time."
        )
    if title == tr("Sector times"):
        return tr(
            "Each difference is in seconds against the best in its column. Select a heading to "
            "sort. The last column adds the sectors of that lap, while the last row combines "
            "the fastest sectors across laps."
        )
    if title == tr("Read lap"):
        return tr(
            "Choose a lap to see its values beside each chart title. The vertical line marks "
            "the same lap on all charts."
        )
    if title == tr("Mean lap"):
        return tr(
            "Average time of your valid flying laps. It excludes standing starts, incomplete laps "
            "and laps into and out of the pits."
        )
    if title == tr("Consistency"):
        return tr(
            "The standard deviation measures how much your lap times vary around the average. A "
            "smaller value means a steadier pace."
        )
    if title == tr("Theoretical best"):
        return tr("Adds up your fastest valid sectors, even if you set them on different laps.")
    if title == tr("Pace trend"):
        return tr(
            "Estimates how your lap time changes each lap. Positive values mean you are getting "
            "slower and negative values mean you are getting faster."
        )
    if title == tr("Fuel per lap"):
        return tr(
            "Average percentage of a full tank used per valid lap. Laps with a refuelling stop "
            "are excluded."
        )
    if title == tr("Fuel left"):
        return tr(
            "Estimates how many more laps you could drive at your average consumption, using the "
            "last fuel reading from a valid lap."
        )
    if title == tr("Top speed"):
        return tr(
            "Highest speed recorded across all displayed laps. The number after L identifies the "
            "lap."
        )
    if title == tr("Peak lateral g"):
        return tr(
            "Lateral acceleration in either direction, in g. The 99th percentile reduces the "
            "effect of isolated spikes."
        )
    if title == tr("Peak longitudinal g"):
        return tr(
            "Acceleration or braking, whichever is stronger, in g. The 99th percentile reduces "
            "the effect of isolated spikes."
        )
    if title == tr("Time to find"):
        return tr(
            "The difference between your best sector sum on one lap and the combination of the "
            "fastest sectors across laps. Zero means no time separates them at this precision."
        )
    prefix = tr("Best S{n}").format(n="")
    if title.startswith(prefix) and title[len(prefix) :].isdecimal():
        return tr(
            "Fastest valid time in sector {n}. The number after L identifies the lap."
        ).format(n=title[len(prefix) :])
    if title == tr("Lap times"):
        return tr(
            "The dashed line is the best recorded lap. Hollow points are excluded from the "
            "average. Sector totals use interpolated crossing times and may differ slightly."
        )
    if title == tr("Fuel left at the end of the lap"):
        return tr(
            "Each point shows the percentage of fuel left in the tank at the end of that lap."
        )
    if title == tr("Fuel used per lap"):
        return tr(
            "Each bar shows the percentage of a full tank used on that lap. Laps with a "
            "refuelling stop have no bar."
        )
    if title == tr("Tyre temp end-of-lap"):
        return tr("Each line shows the last recorded air temperature inside one tyre on each lap.")
    if title == tr("Peak vertical load (suspension)"):
        return tr(
            "Highest vertical force on each wheel per lap. A peak can coincide with a bump or a "
            "kerb strike."
        )
    if title == tr("Friction use p95 (circle saturation)"):
        return tr(
            "About 5% of each wheel’s readings exceed this level of grip use on a lap. The line "
            "at 1.0 marks the estimated limit."
        )
    if title == tr("Grip index (per wheel)"):
        return tr(
            "The grip each tyre kept in hand on average over the lap: the share of its contact "
            "patch that did not slide, as LFS reports it. A tyre that was worked harder reads lower."
        )
    if title == tr("Damper work — RMS shaft speed"):
        return tr(
            "Shows how fast each damper moves during a lap. The root mean square (RMS) gives more "
            "weight to fast movements."
        )
    if title == tr("Time lost to the best of each sector ({unit})").format(
        unit=display_for("sector_time_lost_s").unit
    ):
        return tr(
            "Each bar compares a sector time with the fastest valid time for that sector. "
            "Outlines mark laps that cannot set a best time."
        )
    if title == tr("Dampers"):
        return tr(
            "Bars show the share of moving samples in rebound (left) and compression (right) at "
            "each damper speed. Low speeds fall between the dashed lines and high speeds outside "
            "them."
        )
    return ""
