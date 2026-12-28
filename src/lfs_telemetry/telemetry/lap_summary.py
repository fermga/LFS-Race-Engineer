"""Per-lap consolidated summaries from InSim event streams.

Builds :class:`LapRecord` rows from the events collected in a
:class:`lfs_telemetry.telemetry.protocol.insim.RaceContext`. One record per
completed lap of the *view* player (or any specified PLID), with:

* lap number, lap time, splits S1/S2/S3,
* fuel% at lap end (from IS_LAP fuel200/FUEL_SCALE),
* validity (clean / invalid + reason from latest IS_HLV in the lap),
* count of object hits (IS_OBH) inside the lap window,
* tyre compound choice and handicap (mass / intake restriction).

A lap is built from the ordered IS_LAP packets; splits are the dict
buffered by :class:`RaceContext` between consecutive IS_LAP events.

Example::

    from lfs_telemetry.telemetry.lap_summary import build_lap_records, dump_lap_records
    laps = build_lap_records(client.context)
    dump_lap_records(laps, "session_BL1.laps.json")
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from .protocol.insim import RaceContext
from .protocol.packets import (
    PENALTY_NONE,
    InSimHotLapValid,
    InSimObjectHit,
    hlvc_name,
    penalty_name,
)


@dataclass(slots=True)
class LapRecord:
    """One completed lap (of a single PLID) with all derived metadata."""

    player_id: int
    lap_index: int  # 1-based completion order
    lap_time_ms: int
    elapsed_time_ms: int | None = None
    split1_ms: int | None = None
    split2_ms: int | None = None
    split3_ms: int | None = None
    fuel_pct_end: float | None = None
    fuel_pct_used: float | None = None  # vs previous lap (None for lap 1)
    valid: bool = True
    invalid_reason: str | None = None  # ground / wall / speeding / out_of_bounds
    invalid_speed_ms: float | None = None
    obh_count: int = 0  # object hits inside the lap window
    tyre_compounds: tuple[int, int, int, int] | None = None  # RL,RR,FL,FR
    handicap_mass_kg: int | None = None
    handicap_t_res: int | None = None
    car_name: str | None = None
    pit_stop_in_lap: bool = False  # the last lap completed before a stop (IS_PIT LapsDone)
    pit_work: tuple[str, ...] | None = None  # decoded PSE_* labels
    pit_fuel_add: int | None = None  # IS_PIT raw fuel_add field
    penalty_name: str | None = None  # active penalty after this lap

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def build_lap_records(
    ctx: RaceContext,
    *,
    player_id: int | None = None,
    obh_events: list[InSimObjectHit] | None = None,
    hlv_events: list[InSimHotLapValid] | None = None,
) -> list[LapRecord]:
    """Build one :class:`LapRecord` per completed lap.

    ``player_id`` defaults to the view player. The OBH/HLV streams are taken
    from ``ctx`` unless override lists are supplied (useful for tests).
    """
    plid = player_id if player_id is not None else ctx.view_player_id
    if plid is None:
        return []
    lap_times = ctx.lap_times_ms.get(plid, [])
    if not lap_times:
        return []
    obh_all = obh_events if obh_events is not None else ctx.obh_events
    hlv_all = hlv_events if hlv_events is not None else ctx.hlv_events

    records = _records_from_lap_times(ctx, plid, lap_times)
    # The object-hit, validity and penalty events the context keeps carry no
    # lap of their own, so they are attributed to the last lap. Pit stops
    # say after how many laps they happened and go to that lap.
    last = records[-1]
    _attribute_incidents(last, plid, hlv_all, obh_all)
    _attribute_pit_stops(records, plid, ctx.pit_stops)
    _attribute_penalty(last, plid, ctx.penalty_events)
    return records


def _records_from_lap_times(ctx: RaceContext, plid: int, lap_times: list[int]) -> list[LapRecord]:
    """One record per lap time, with its splits, fuel and the car's data."""
    splits_per_lap = ctx.split_times_ms.get(plid, [])
    fuel_per_lap = ctx.lap_fuel_pct.get(plid, [])
    player = ctx.players.get(plid)
    records: list[LapRecord] = []
    prev_fuel: float | None = None
    for i, lap_ms in enumerate(lap_times):
        splits = splits_per_lap[i] if i < len(splits_per_lap) else {}
        fuel_end = fuel_per_lap[i] if i < len(fuel_per_lap) else None
        used = None
        if prev_fuel is not None and fuel_end is not None:
            used = max(0.0, prev_fuel - fuel_end)
        records.append(
            LapRecord(
                player_id=plid,
                lap_index=i + 1,
                lap_time_ms=lap_ms,
                split1_ms=splits.get(1),
                split2_ms=splits.get(2),
                split3_ms=splits.get(3),
                fuel_pct_end=fuel_end,
                fuel_pct_used=used,
                tyre_compounds=player.tyres if player else None,
                handicap_mass_kg=player.handicap_mass_kg if player else None,
                handicap_t_res=player.handicap_t_res if player else None,
                car_name=player.car_name if player else None,
            )
        )
        prev_fuel = fuel_end
    return records


def _attribute_incidents(
    last: LapRecord,
    plid: int,
    hlv_all: Iterable[InSimHotLapValid],
    obh_all: Iterable[InSimObjectHit],
) -> None:
    """Object hits and the latest validity event of the car, on ``last``."""
    last.obh_count = sum(1 for hit in obh_all if hit.player_id == plid)
    own = [event for event in hlv_all if event.player_id == plid]
    if own:
        event = own[-1]
        last.valid = False
        last.invalid_reason = hlvc_name(event.hlvc)
        last.invalid_speed_ms = event.car_speed_ms


def _attribute_pit_stops(records: list[LapRecord], plid: int, pit_stops: Iterable[Any]) -> None:
    """Each pit stop of the car on the lap it says, else on the last one."""
    for stop in pit_stops:
        if stop.player_id != plid:
            continue
        target = records[-1]
        if stop.laps_done:
            target = next((r for r in records if r.lap_index == stop.laps_done), target)
        target.pit_stop_in_lap = True
        if stop.work_labels:
            target.pit_work = tuple(stop.work_labels)
        target.pit_fuel_add = stop.fuel_add


def _attribute_penalty(last: LapRecord, plid: int, penalty_events: Iterable[Any]) -> None:
    """The car's latest penalty, when it is one, on ``last`` (which it invalidates)."""
    own = [event for event in penalty_events if event.player_id == plid]
    if not own or own[-1].new_penalty == PENALTY_NONE:
        return
    last.penalty_name = penalty_name(own[-1].new_penalty)
    last.valid = False
    if not last.invalid_reason:
        last.invalid_reason = f"penalty_{last.penalty_name}"


def dump_lap_records(records: list[LapRecord], path: str | Path) -> int:
    """Write ``records`` to ``path`` as JSON. Returns row count."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = [r.to_dict() for r in records]
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return len(records)


def load_lap_records(path: str | Path) -> list[LapRecord]:
    """Read lap records previously written by :func:`dump_lap_records`."""
    path = Path(path)
    raw = json.loads(path.read_text(encoding="utf-8"))
    out: list[LapRecord] = []
    for entry in raw:
        tyres = entry.get("tyre_compounds")
        if isinstance(tyres, list):
            entry["tyre_compounds"] = tuple(tyres)
        work = entry.get("pit_work")
        if isinstance(work, list):
            entry["pit_work"] = tuple(work)
        out.append(LapRecord(**entry))
    return out


__all__ = [
    "LapRecord",
    "build_lap_records",
    "dump_lap_records",
    "load_lap_records",
]
