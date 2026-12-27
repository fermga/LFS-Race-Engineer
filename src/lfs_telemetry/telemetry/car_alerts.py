"""Dashboard warnings and pit repairs for Observer's driver panels."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .protocol.packets import (
    DL_BATTERY,
    DL_ENGINE,
    DL_FUELWARN,
    DL_OILWARN,
    DL_PITSPEED,
    DL_SHIFT,
    DLF_ENGINE_SEVERE,
)

_REPAIR_ZONES = ("front", "rear", "fl", "fr", "rl", "rr", "body_minor", "body_major")
# Display bands for relative speed, not LFS damage thresholds.
_LIGHT_BELOW_KMH = 5.0
_STRONG_FROM_KMH = 20.0


def _is_show_lights(bits: Any) -> bool:
    """OutGauge's ShowLights is an unsigned 32-bit field."""
    return isinstance(bits, int) and not isinstance(bits, bool) and 0 <= bits <= 0xFFFF_FFFF


def pit_limiter_on(bits: Any) -> bool | None:
    """Whether ShowLights has the pit limiter lamp on; ``None`` without a reading."""
    return bool(bits & DL_PITSPEED) if _is_show_lights(bits) else None


def shift_lamp_on(bits: Any) -> bool | None:
    """Whether ShowLights has the shift lamp of the car on; ``None`` without a reading."""
    return bool(bits & DL_SHIFT) if _is_show_lights(bits) else None


def dashboard_warnings(bits: Any) -> list[str]:
    """Active warning lamps in OutGauge's ShowLights field."""
    if not _is_show_lights(bits):
        return []
    warnings = []
    if bits & DL_ENGINE:
        warnings.append("engine_severe" if bits & DLF_ENGINE_SEVERE else "engine")
    if bits & DL_OILWARN:
        warnings.append("oil_warn")
    if bits & DL_BATTERY:
        warnings.append("battery")
    if bits & DL_FUELWARN:
        warnings.append("fuel_warn")
    return warnings


def driver_repairs(row: Mapping[str, Any]) -> dict[str, Any]:
    """Only explicit damage repair work qualifies, including bodywork."""
    events = row.get("events")
    if isinstance(events, Mapping) and events.get("repair") in ("repairing", "repaired"):
        zones = events.get("zones")
        if isinstance(zones, list):
            known = [zone for zone in _REPAIR_ZONES if zone in zones]
            if known:
                return {"repair": events["repair"], "zones": known}
    return {}


def driver_events(row: Mapping[str, Any]) -> dict[str, Any]:
    """Public InSim facts for one car. An impact is not a damage reading."""
    result = driver_repairs(row)
    if row.get("retired") is True:
        result["retired"] = True
    elif row.get("off_path") is True and not row.get("in_pit"):
        result["off_path"] = True
    events = row.get("events")
    if not isinstance(events, Mapping):
        return result
    if events.get("incident") in ("contact", "object", "wall"):
        result["incident"] = events["incident"]
        closing = events.get("closing_kmh")
        # SpClose has 12 bits in tenths of a metre per second. A wall
        # validity report only carries road speed, which is not comparable.
        if (
            events["incident"] != "wall"
            and isinstance(closing, (float, int))
            and not isinstance(closing, bool)
            and 0 <= closing <= round(0xFFF * 0.36, 1)
        ):
            result["closing_kmh"] = closing
            if closing < _LIGHT_BELOW_KMH:
                result["impact"] = "light"
            elif closing >= _STRONG_FROM_KMH:
                result["impact"] = "strong"
            else:
                result["impact"] = "medium"
    return result
