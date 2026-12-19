"""What to call a set of channels on screen.

A chart of the four wheels of one quantity does not need the quantity
written four times: the axis says "Slip ratio [%]" and the legend "FL FR
RL RR". These helpers work that out from the column names, so that every
panel names channels the same way and none shows a raw column id.
"""

from __future__ import annotations

import re
from collections.abc import Sequence

from ...telemetry.display import display_for, family_of
from ..i18n import channel_label, tr

_WHEEL_TOKEN = re.compile(r"(?<![A-Za-z])(FL|FR|RL|RR)(?![A-Za-z])")


def wheel_of(column: str) -> str | None:
    """The wheel a column belongs to (``"FL"``…), or ``None``."""
    found = _WHEEL_TOKEN.search(column)
    return found.group(1) if found is not None else None


def wheels_of(channels: Sequence[str]) -> list[str] | None:
    """The wheel of each channel when they are one quantity on different wheels.

    ``None`` for anything else: a single channel, channels of several
    quantities, or the same wheel twice.
    """
    if len(channels) < 2 or len({family_of(col) for col in channels}) != 1:
        return None
    wheels = [wheel_of(col) for col in channels]
    if any(wheel is None for wheel in wheels) or len(set(wheels)) != len(wheels):
        return None
    return [wheel for wheel in wheels if wheel is not None]


def family_label(channels: Sequence[str]) -> str:
    """The name the channels share: their label without the wheel ("" if none)."""
    if wheels_of(channels) is None:
        return ""
    label = _WHEEL_TOKEN.sub("", channel_label(channels[0]))
    return " ".join(label.split()).strip(" ·-–(),")


def short_label(column: str, channels: Sequence[str]) -> str:
    """Name of ``column`` among ``channels``: its wheel when that says it all."""
    wheels = wheels_of(channels)
    wheel = wheel_of(column)
    if wheels is not None and wheel is not None:
        return wheel
    return channel_label(column)


def shown_unit(channels: Sequence[str]) -> str:
    """The unit the channels are shown in when they share one ("" otherwise)."""
    units = {display_for(col).unit for col in channels}
    return units.pop() if len(units) == 1 else ""


def channels_summary(channels: Sequence[str], limit: int = 3) -> str:
    """One line that says what a panel shows, for its header."""
    if not channels:
        return tr("(no channels)")
    wheels = wheels_of(channels)
    if wheels is not None:
        return f"{family_label(channels)} · {' '.join(wheels)}"
    labels = [channel_label(col) for col in channels]
    if len(labels) <= limit:
        return ", ".join(labels)
    return tr("{first} (+{rest} more)").format(
        first=", ".join(labels[:limit]),
        rest=len(labels) - limit,
    )


__all__ = [
    "channels_summary",
    "family_label",
    "short_label",
    "shown_unit",
    "wheel_of",
    "wheels_of",
]
