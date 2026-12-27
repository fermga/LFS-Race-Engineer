"""Independent overlay modules driven by :class:`LiveDataSource`.

Every datum the live snapshot carries is exposed as its own toggleable,
draggable, **resizable** frameless window. This package re-exports every
public window class so legacy imports ``from
lfs_telemetry.studio.widgets.live_modules import XxxWindow`` keep
working after the MH1 split.
"""

from __future__ import annotations

from ._base import (
    MIN_H,
    MIN_W,
    RESIZE_GRIP_PX,
    _LabeledValueWindow,
    _LiveModuleWindow,
)
from .controls import ControlsWindow
from .deltas import (
    DeltaDialWindow,
    DeltaLightsWindow,
    SpeedDeltaDialWindow,
    SpeedDeltaLightsWindow,
)
from .diagnostics import (
    FlagsWindow,
    GMeterWindow,
    PitLimiterWindow,
)
from .dials import RpmDialWindow, SpeedDialWindow
from .gaps import GapAheadWindow, GapBehindWindow, _GapWindow
from .grip_trend import GripTrendWindow
from .inputs import (
    GearWindow,
    RpmWindow,
)
from .pace import PaceWindow
from .race_circle import RaceCircleWindow
from .radar import RadarWindow
from .session import SessionInfoWindow
from .simple import (
    FuelLapsRemainingWindow,
    FuelPctWindow,
    SpeedWindow,
)
from .theoretical_line import TheoreticalLineWindow
from .track_map import TrackMapWindow
from .track_traffic import TrackTrafficWindow
from .tyre_risk import TyreRiskWindow

__all__ = [
    "MIN_H",
    "MIN_W",
    "RESIZE_GRIP_PX",
    "ControlsWindow",
    "DeltaDialWindow",
    "DeltaLightsWindow",
    "FlagsWindow",
    "FuelLapsRemainingWindow",
    "FuelPctWindow",
    "GMeterWindow",
    "GapAheadWindow",
    "GapBehindWindow",
    "GearWindow",
    "GripTrendWindow",
    "PaceWindow",
    "PitLimiterWindow",
    "RaceCircleWindow",
    "RadarWindow",
    "RpmDialWindow",
    "RpmWindow",
    "SessionInfoWindow",
    "SpeedDeltaDialWindow",
    "SpeedDeltaLightsWindow",
    "SpeedDialWindow",
    "SpeedWindow",
    "TheoreticalLineWindow",
    "TrackMapWindow",
    "TrackTrafficWindow",
    "TyreRiskWindow",
    "_GapWindow",
    "_LabeledValueWindow",
    "_LiveModuleWindow",
]
