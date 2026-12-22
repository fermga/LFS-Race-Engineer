"""On-demand explanations of the lap figures in the six analysis views."""

from __future__ import annotations

from collections.abc import Callable

from ..i18n import tr

# The keys are the source titles in question_pages. Translate just the
# requested explanation, after the application has installed its translator.
_HELP: dict[str, Callable[[], str]] = {
    "Lap time": lambda: tr(
        "Studio uses the LFS lap time when valid. Otherwise it measures the lap from the recording."
    ),
    "Top speed": lambda: tr(
        "Highest speed over the ground during the lap. Studio uses the speedometer if ground "
        "speed is unavailable."
    ),
    "At full throttle": lambda: tr("Percentage of lap time with the throttle at 98 % or more."),
    "On the brakes": lambda: tr("Percentage of lap time with the brake pedal pressed beyond 2 %."),
    "At the limit": lambda: tr(
        "Percentage of lap time with at least one tyre at its grip limit (SlipFraction ≥ "
        "0.95). A tyre can reach this point without locking up or losing grip."
    ),
    "Balance in corners": lambda: tr(
        "Median difference in slip angle (front minus rear) from 0.5 g of lateral "
        "acceleration. At +0.5° or more the car understeers, at −0.5° or less it oversteers, "
        "and in between it is neutral."
    ),
    "Locked": lambda: tr(
        "Seconds with at least one wheel turning too slowly for the car’s speed, from 25 km/h. "
        "Even a partial lock-up counts."
    ),
    "Wheelspin": lambda: tr(
        "Seconds with at least one wheel spinning too fast for the car’s speed. If several "
        "wheels spin together, the time counts once."
    ),
    "Sliding": lambda: tr(
        "Seconds with at least one tyre sliding sideways past its grip limit while the car is "
        "travelling at 10.8 km/h or more."
    ),
    "Hottest tyre": lambda: tr(
        "The air temperature inside each tyre is averaged over the last two seconds of the "
        "lap. This shows the hottest tyre and its average."
    ),
    "Front sliding": lambda: tr(
        "Seconds with at least one front tyre sliding sideways past its grip limit. If both "
        "slide together, the time counts once."
    ),
    "Rear sliding": lambda: tr(
        "Seconds with at least one rear tyre sliding sideways past its grip limit. If both "
        "slide together, the time counts once."
    ),
    "Peak lateral": lambda: tr(
        "Lateral acceleration in either direction, in g. The 99th percentile reduces the "
        "effect of isolated spikes."
    ),
    "In corners": lambda: tr(
        "Percentage of lap time with at least 0.5 g of lateral acceleration in either direction."
    ),
    "Peak braking": lambda: tr(
        "Longitudinal deceleration in g. The 99th percentile reduces the effect of isolated spikes."
    ),
    "Brake applications": lambda: tr(
        "Each time the brake pedal goes above 2 %. Braking already in progress at the start of "
        "the lap counts once."
    ),
    "Front locked": lambda: tr(
        "Seconds with at least one front wheel locking up at 25 km/h or more. If both lock "
        "together, the time counts once."
    ),
    "Rear locked": lambda: tr(
        "Seconds with at least one rear wheel locking up at 25 km/h or more. If both lock "
        "together, the time counts once."
    ),
    "Front share of braking": lambda: tr(
        "Median percentage of the total braking force delivered by the front tyres when the "
        "brake pedal is pressed beyond 30 %."
    ),
    "Front travel used": lambda: tr(
        "Suspension travel in mm at the front wheel that moved the most. The lowest and "
        "highest 0.5 % of readings are excluded."
    ),
    "Rear travel used": lambda: tr(
        "Suspension travel in mm at the rear wheel that moved the most. The lowest and highest "
        "0.5 % of readings are excluded."
    ),
    "Roll per g": lambda: tr(
        "Degrees of body roll per g of lateral acceleration. The median uses corners in both "
        "directions from 0.5 g."
    ),
    "Highest revs": lambda: tr(
        "Highest engine speed recorded during the lap, in revolutions per minute."
    ),
    "On neither pedal": lambda: tr(
        "Percentage of lap time when both throttle and brake are at 2 % or less."
    ),
    "Gear changes": lambda: tr(
        "Number of changes from one engaged gear to another. Passing through neutral adds no "
        "extra change."
    ),
    "Fuel used": lambda: tr(
        "Fuel level at the start of the lap minus the level at the end, as a percentage of the "
        "full tank."
    ),
}


def metric_help(title: str) -> str:
    """Return help for an English tile title, or an empty string for other tiles."""
    describe = _HELP.get(title)
    return describe() if describe is not None else ""
