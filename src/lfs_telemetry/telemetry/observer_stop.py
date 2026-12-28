"""Read-only evidence for the engineer's last completed stop."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from .constants import WHEEL_ORDER_WIRE
from .protocol.packets import PSE_REFUEL, PSE_SETUP, pit_repair_zones

#: The names of the tyres, by the number that LFS gives them.
COMPOUNDS = ("R1", "R2", "R3", "R4", "Road Super", "Road Normal", "Hybrid", "Knobbly")


def completed_stop(raw: object, plid: int) -> dict[str, Any] | None:
    """Whitelist the viewed driver's PSF and any matching PIT work, never a draft."""
    if not isinstance(raw, Mapping) or type(raw.get("plid")) is not int or raw["plid"] != plid:
        return None
    duration = raw.get("stop_time_ms")
    if type(duration) is not int or not 0 < duration <= 0xFFFF_FFFF:
        return None
    report: dict[str, Any] = {"time_ms": duration}
    work, number = raw.get("work"), raw.get("num_stops")
    if type(work) is not int or not 0 <= work <= 0xFFFF_FFFF:
        # A PSF alone confirms elapsed time. It cannot confirm four R1 tyres.
        return report
    if type(number) is int and 0 < number <= 255:
        report["number"] = number
    done = raw.get("laps_done")
    if type(done) is int and 0 <= done <= 65535:
        report["laps_done"] = done
    report["zones"] = list(pit_repair_zones(work))
    report["setup"] = bool(work & PSE_SETUP)
    added = raw.get("fuel_add")
    report["refuel"] = bool(work & PSE_REFUEL) or (type(added) is int and 0 < added <= 100)
    tyres = raw.get("tyres")
    if isinstance(tyres, list) and len(tyres) == 4:
        changes: dict[str, str | None] = {}
        for corner, code in zip(WHEEL_ORDER_WIRE, tyres, strict=True):
            if type(code) is int:
                if code == 255:
                    changes[corner] = None  # Explicitly unchanged. Missing means unknown.
                elif 0 <= code < len(COMPOUNDS):
                    changes[corner] = COMPOUNDS[code]
        if changes:
            report["tyres"] = changes
    return report


@dataclass(slots=True)
class StopReadings:
    """Freeze exit readings once, independent of the current strategy panel."""

    identity: tuple[Any, ...]
    waiting_for_exit: bool
    exit_lap: int | None = None
    range_laps: float | None = None
    margin_laps: float | None = None
    margin_due: float | None = None
    last_lap: int | None = None

    def update(
        self,
        report: dict[str, Any],
        row: dict[str, Any],
        me: dict[str, Any],
        now: float,
        settle_s: float,
    ) -> None:
        # Only a witnessed pit-lane exit can establish the post-stop range.
        # A late connection must not substitute the fuel on board several laps later.
        lap = row["lap"]
        if self.waiting_for_exit and not row["pit"]:
            self.waiting_for_exit = False
            done = report.get("laps_done")
            if done is not None and lap and not done < lap <= done + 2:
                # The first snapshot may be from a later visit to the lane.
                return
            if (value := me["fuel_laps"]) is not None and value >= 0:
                self.range_laps = value
            self.exit_lap = self.last_lap = lap
            self.margin_due = now + settle_s
        if self.margin_due is not None:
            # Refuelling invalidates the previous reference until the next
            # crossing. Allow InSim and the fuel tracker to agree at the line.
            if (
                row["pit"]
                or row["finished"]
                or row["laps_down"]
                or not self.exit_lap
                or not lap
                or not self.exit_lap <= lap <= self.exit_lap + 1
            ):
                self.margin_due = None
            elif lap != self.last_lap:
                self.last_lap = lap
                self.margin_due = now + settle_s
            elif (
                now >= self.margin_due
                and me["fuel_margin_laps"] is not None
                and (not report["refuel"] or lap > report.get("laps_done", self.exit_lap - 1) + 1)
            ):
                self.margin_laps = me["fuel_margin_laps"]
                self.margin_due = None
        if self.range_laps is not None:
            report["fuel_laps"] = self.range_laps
        if self.margin_laps is not None:
            report["margin_laps"] = self.margin_laps
