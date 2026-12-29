"""The answers to what an assistant asks (:mod:`.assistant_tools`).

An assistant reads what the pages of Studio and Observer show, worked out by
the same functions, of any lap that was ever recorded and of all of them
together. An answer has the unit in the name of each figure, ``None`` where
there is no value, and its tables as ``columns`` and ``rows``. It says what the
figures are, and never what to do with them.

The laps are here, and the sessions of LFS in :mod:`.assistant_race`.

A lap is called by the name of its file. No answer holds a folder of the
computer. The names that other players typed are only ever values.

Everything it needs is imported here, at the top: this module is loaded by
one thread, with the first question.
"""

from __future__ import annotations

import re
import threading
import time
from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from statistics import fmean, pstdev
from typing import Any

import numpy as np

from ..app_paths import manual_doc_path
from ..telemetry import lap_kpis as k
from ..telemetry.catalog import CaptureInfo, discover_captures, sort_captures
from ..telemetry.channels import ChannelInfo, channel_info, channels_by_group
from ..telemetry.constants import WHEEL_ORDER_CANON, WHEEL_ORDER_WIRE
from ..telemetry.corner_report import (
    CornerFigures,
    Zone,
    corner_table,
    corner_values,
    zone_times,
    zones,
)
from ..telemetry.corners import corners_of
from ..telemetry.damper_histogram import DEFAULT_LOW_SPEED_MPS, damper_histogram
from ..telemetry.display import display_for
from ..telemetry.lap import LapTelemetry
from ..telemetry.lap_averages import clean_lap_numbers
from ..telemetry.observables import resolve_car_spec
from ..telemetry.observer_stop import COMPOUNDS
from ..telemetry.sectors import sector_times_s
from ..telemetry.session_laps import SessionLaps, official_sectors_ms
from ..telemetry.stint import grip_index
from . import assistant_link as link
from .assistant_protocol import ToolError
from .assistant_race import RaceDesk
from .assistant_values import kpi, less, moment, rounded, seconds, table
from .state import WorkspaceState

#: Files looked at again after this long (s): a lap recorded meanwhile is found.
_LISTING_S = 2.0
#: Laps of a stint that are read in one answer, the newest ones.
_MOST_OF_A_STINT = 60
#: Cars and tracks, and stints of one of them, that go in an answer.
_MOST_DRIVEN = 80
#: Laps that are set side by side when nobody says how many.
_LAPS_BESIDE = 10
#: What a page of the manual may take, in characters.
_PAGE = 9000
#: Channels that are explained in a list. A longer one only names them.
_EXPLAINED = 10
_OTHER_WHEELS = re.compile(r"_(FR|RL|RR)(_|$)")
_NOT_SENT = "LFS does not send it: the recording has a zero in its place."
#: Channels whose figure is not what its name says.
_LEFT_OUT = {
    "gear": "It counts from reverse. gear_lfs is the gear: -1 reverse, 0 neutral, 1 first.",
    "eng_temp_c": _NOT_SENT,
    "oil_temp_c": _NOT_SENT,
    "oil_pressure_bar": _NOT_SENT,
}
#: Figures that a table of values may have. Thousands of them would not be read.
_MOST_CELLS = 2400


class Desk:
    """Answers the questions of one conversation.

    *now* is the wall clock, which the files that Studio writes are stamped with.
    """

    def __init__(self, *, now: Callable[[], float] = time.time) -> None:
        self._now = now
        self._workspace: WorkspaceState | None = None
        self._listed: tuple[float, Path, dict[str, CaptureInfo]] | None = None
        self._lock = threading.Lock()
        self.race = RaceDesk(now)

    # ----- What there is --------------------------------------------

    def laps(self, state: Mapping[str, Any]) -> dict[str, CaptureInfo]:
        """The recordings of the workspace by name, in the order they were driven."""
        root = Path(str(state.get("workspace") or ""))
        if not state.get("workspace") or not root.is_dir():
            raise ToolError("The folder of the laps is not there. Studio says which one is open.")
        with self._lock:
            kept = self._listed
            if kept is not None and kept[1] == root and time.monotonic() - kept[0] < _LISTING_S:
                return kept[2]
            found = sort_captures(discover_captures(root, recursive=True))
            stems = Counter(info.path.stem for info in found)
            named = {
                info.path.stem
                if stems[info.path.stem] == 1
                else info.path.relative_to(root).with_suffix("").as_posix(): info
                for info in found
            }
            self._listed = (time.monotonic(), root, named)
            return named

    def load(self, state: Mapping[str, Any], info: CaptureInfo) -> LapTelemetry:
        root = Path(str(state["workspace"]))
        with self._lock:
            if self._workspace is None or self._workspace.workspace != root:
                self._workspace = WorkspaceState(root, max_cached_laps=4)
            workspace = self._workspace
        try:
            return workspace.load_lap(info.path)
        except (OSError, ValueError) as error:
            raise ToolError("That recording could not be read.") from error

    def _open(self, state: Mapping[str, Any]) -> dict[str, Any]:
        return link.studio(state, self._now()) or {}

    @staticmethod
    def _name_of(path: Any, laps: Mapping[str, CaptureInfo]) -> str | None:
        if not path:
            return None
        wanted = Path(str(path))
        return next((name for name, info in laps.items() if info.path == wanted), None)

    def _pick(self, state: Mapping[str, Any], given: Any) -> str:
        """The lap meant by *given*, or by nothing: the one on screen, else the newest."""
        laps = self.laps(state)
        if given:
            wanted = str(given).strip().replace("\\", "/").removesuffix(".csv")
            if wanted in laps:
                return wanted
            raise ToolError(f"There is no lap called {wanted!r}. list_laps gives their names.")
        shown = self._name_of(self._open(state).get("lap"), laps)
        if shown:
            return shown
        whole = [name for name, info in laps.items() if info.counts_as_lap]
        if not whole:
            raise ToolError("There is no whole lap in the workspace yet.")
        return whole[-1]

    def _reference(self, state: Mapping[str, Any], name: str, given: Any) -> tuple[str, str]:
        """What to compare a lap with, and why that one."""
        laps = self.laps(state)
        if given:
            return self._pick(state, given), "the one asked for"
        lap = laps[name]

        def same(info: CaptureInfo) -> bool:
            return info.path != lap.path and (info.track, info.car) == (lap.track, lap.car)

        fixed = self._name_of(self._open(state).get("reference"), laps)
        if fixed and same(laps[fixed]):
            return fixed, "the reference lap of Studio"
        timed = {
            other: info
            for other, info in laps.items()
            if same(info)
            and info.counts_as_lap
            and not info.race_start
            and info.lap_time_s is not None
        }
        of_stint = {o: i for o, i in timed.items() if i.path.parent == lap.path.parent}
        for group, why in (
            (of_stint, "the fastest other lap of its stint"),
            (timed, "the fastest other lap with this car on this track"),
        ):
            if group:
                return min(group, key=lambda o: group[o].lap_time_s or 0.0), why
        raise ToolError(f"There is no other lap of {lap.car} at {lap.track} to compare it with.")

    # ----- Studio ---------------------------------------------------

    def studio_context(self, state: Mapping[str, Any], _args: Mapping[str, Any]) -> dict[str, Any]:
        laps = self.laps(state)
        studio = link.studio(state, self._now())
        answer: dict[str, Any] = {
            "studio_open": studio is not None,
            "language": state.get("language"),
            "laps_in_workspace": len(laps),
            "newest_lap": next(reversed(laps), None),
            "live_data": self.race.live(),
        }
        if studio is not None:
            open_laps = [self._name_of(path, laps) for path in studio.get("laps") or ()]
            answer |= {
                "page": studio.get("page"),
                "laps_open": [name for name in open_laps if name],
                "lap_on_screen": self._name_of(studio.get("lap"), laps),
                "reference": self._name_of(studio.get("reference"), laps),
                "corner": studio.get("corner"),
                "pointed_at_m": rounded(studio.get("cursor_m"), 1),
                "recording": bool(studio.get("recording")),
            }
        return answer

    def _chosen(
        self, state: Mapping[str, Any], args: Mapping[str, Any]
    ) -> list[tuple[str, CaptureInfo]]:
        """The recordings of a track, a car or a stint, or all of them. The newest first."""
        track, car = str(args.get("track") or "").upper(), str(args.get("car") or "").upper()
        stint = str(args.get("stint") or "")
        return [
            (name, info)
            for name, info in reversed(self.laps(state).items())
            if (not track or (info.track or "").upper() == track)
            and (not car or (info.car or "").upper() == car)
            and (not stint or info.path.parent.name == stint)
            and (args.get("all_files") or info.counts_as_lap)
        ]

    def list_laps(self, state: Mapping[str, Any], args: Mapping[str, Any]) -> dict[str, Any]:
        chosen = self._chosen(state, args)
        shown = chosen[: int(args.get("limit") or 30)]
        return {
            "order": "newest first",
            "found": len(chosen),
            "laps": table(
                ("lap", "track", "car", "stint", "number", "time_s", "from_the_grid", "kind"),
                [
                    (
                        name,
                        info.track,
                        info.car,
                        info.path.parent.name,
                        info.lap_index,
                        rounded(info.lap_time_s, 3),
                        info.race_start,
                        info.kind if info.complete else "cut short",
                    )
                    for name, info in shown
                ],
            ),
        }

    def driving_history(self, state: Mapping[str, Any], args: Mapping[str, Any]) -> dict[str, Any]:
        driven: dict[tuple[str | None, str | None], dict[str, list[tuple[str, CaptureInfo]]]] = {}
        for name, info in self._chosen(state, args):
            stints = driven.setdefault((info.track, info.car), {})
            stints.setdefault(info.path.parent.name, []).append((name, info))
        if not driven:
            raise ToolError("No whole lap was recorded with that. list_laps says what there is.")
        rows = []
        for (track, car), stints in driven.items():
            laps = [lap for stint in stints.values() for lap in stint]
            metres = sum(info.distance_m or 0.0 for _name, info in laps)
            rows.append(
                (
                    track,
                    car,
                    len(stints),
                    rounded(metres / 1000.0, 0),
                    _day(laps[-1][1]),
                    _day(laps[0][1]),
                    *_added_up(laps),
                )
            )
        heads = (
            "laps",
            "best_s",
            "best_lap",
            "clean_laps",
            "mean_of_clean_s",
            "standard_deviation_s",
        )
        answer: dict[str, Any] = {
            "order": "newest first",
            "a_clean_lap": "within 3 per cent of the best one, and not from the grid",
            "driven": table(
                ("track", "car", "stints", "km", "first_day", "last_day", *heads),
                rows[:_MOST_DRIVEN],
            ),
            "left_out": max(0, len(rows) - _MOST_DRIVEN),
        }
        if len(driven) == 1:
            # One car on one track: how it has gone from one stint to the next.
            (stints,) = driven.values()
            answer["stints"] = table(
                ("stint", *heads),
                [(name, *_added_up(laps)) for name, laps in list(stints.items())[:_MOST_DRIVEN]],
            )
            answer["stints_left_out"] = max(0, len(stints) - _MOST_DRIVEN)
        return answer

    # ----- Laps -----------------------------------------------------

    def _whole(self, state: Mapping[str, Any], name: str) -> LapTelemetry:
        lap = self.load(state, self.laps(state)[name])
        if lap.facts.is_session or not lap.progress.available:
            raise ToolError(f"{name} is not a lap with a position on the track.")
        return lap

    def lap_report(self, state: Mapping[str, Any], args: Mapping[str, Any]) -> dict[str, Any]:
        name = self._pick(state, args.get("lap"))
        lap = self._whole(state, name)
        facts = lap.facts
        official = official_sectors_ms(lap)
        corners = corners_of(lap)
        figures = corner_table([lap], corners)
        return {
            "lap": name,
            "track": lap.track,
            "car": facts.car,
            "time_s": rounded(facts.lap_time_s, 3),
            "whole_lap": facts.complete,
            "from_the_grid": facts.is_race_start,
            "driven_with": _driven_with(lap),
            "length_m": rounded(lap.track_length_m, 0),
            "figures": {
                "top_speed_kmh": rounded(k.top_speed(lap).value, 1),
                "full_throttle_pct_of_time": rounded(k.full_throttle_share(lap).value, 1),
                "braking_pct_of_time": rounded(k.braking_share(lap).value, 1),
                "no_pedal_pct_of_time": rounded(k.coasting_share(lap).value, 1),
                "a_tyre_at_its_limit_pct_of_time": rounded(k.at_the_limit_share(lap).value, 1),
                "peak_lateral_g": rounded(k.peak_lateral_g(lap).value),
                "peak_braking_g": rounded(k.peak_braking_g(lap).value),
                "peak_traction_g": rounded(k.peak_traction_g(lap).value),
                "max_rpm": rounded(k.max_rpm(lap).value, 0),
                "gear_changes": rounded(k.gear_changes(lap).value, 0),
                "times_braked": rounded(k.brake_applications(lap).value, 0),
                "brake_force_on_the_front_pct": rounded(k.brake_bias_front(lap).value, 1),
                "in_corners_pct_of_time": rounded(k.cornering_share(lap).value, 1),
                "balance_deg_in_corners": rounded(k.cornering_balance(lap).value),
                "fuel_used_pct": rounded(k.fuel_used(lap).value),
            },
            "sectors_s": [round(ms / 1000.0, 3) for ms in official]
            if official
            else [rounded(seconds, 3) for seconds in sector_times_s(lap)],
            "sectors_are": "those of LFS" if official else "thirds of the lap",
            "corners": table(
                ("corner", "turns", "apex_m", "radius_m", *_CORNER),
                [
                    (
                        corner.number,
                        corner.kind,
                        rounded(corner.apex_m, 0),
                        rounded(corner.radius_m, 0),
                        *_corner_row(row[0], corner.apex_m),
                    )
                    for corner, row in zip(corners, figures, strict=True)
                ],
            ),
            "tyre_air_c_at_the_end": {
                wheel: rounded(k.tyre_temperature_end(lap, wheel).value, 0)
                for wheel in WHEEL_ORDER_CANON
            },
        }

    def chassis_report(self, state: Mapping[str, Any], args: Mapping[str, Any]) -> dict[str, Any]:
        name = self._pick(state, args.get("lap"))
        lap = self._whole(state, name)
        body = lap.enriched.iloc[lap.axis.body]
        wheels, dampers = [], []
        for wheel in WHEEL_ORDER_CANON:
            one = (wheel,)
            wheels.append(
                (
                    wheel,
                    rounded(k.tyre_temperature_end(lap, wheel).value, 0),
                    rounded(k.at_the_limit_share(lap, one).value, 1),
                    rounded(k.flag_seconds(lap, "wheel_*_lockup", one).value),
                    rounded(k.flag_seconds(lap, "wheel_*_wheelspin", one).value),
                    rounded(k.flag_seconds(lap, "wheel_*_sliding", one).value),
                    rounded(k.suspension_travel(lap, one).value, 1),
                )
            )
            column = f"wheel_{wheel}_susp_speed_mps"
            if column in body.columns and (work := damper_histogram(body[column])).samples:
                dampers.append(
                    (
                        wheel,
                        rounded(work.bump_low_pct, 1),
                        rounded(work.bump_high_pct, 1),
                        rounded(work.rebound_low_pct, 1),
                        rounded(work.rebound_high_pct, 1),
                        rounded(1000 * work.bump_avg_mps, 1),
                        rounded(1000 * work.rebound_avg_mps, 1),
                    )
                )
        corners = corners_of(lap)
        turns = []
        for index, corner in enumerate(corners):
            moves = corner_values("suspension", lap, corners, index)
            slides = corner_values("balance", lap, corners, index)
            turns.append(
                (
                    corner.number,
                    corner.kind,
                    *(kpi(slides, key) for key in ("lateral", "balance", "front", "rear")),
                    *(kpi(moves, key) for key in ("front", "rear", "roll", "pitch")),
                )
            )
        return {
            "lap": name,
            "track": lap.track,
            "car": lap.facts.car,
            "wheels": table(
                (
                    "wheel",
                    "tyre_air_c_at_the_end",
                    "at_its_limit_pct_of_time",
                    "locked_s",
                    "wheelspin_s",
                    "sliding_s",
                    "suspension_travel_used_mm",
                ),
                wheels,
            ),
            "dampers_low_speed_is_below_mm_s": rounded(1000 * DEFAULT_LOW_SPEED_MPS, 0),
            "dampers": table(
                (
                    "wheel",
                    "slow_bump_pct",
                    "fast_bump_pct",
                    "slow_rebound_pct",
                    "fast_rebound_pct",
                    "mean_bump_mm_s",
                    "mean_rebound_mm_s",
                ),
                dampers,
            ),
            "roll_deg_per_g": rounded(k.roll_per_g(lap).value),
            "balance_deg_in_corners": rounded(k.cornering_balance(lap).value),
            "brake_force_on_the_front_pct": rounded(k.brake_bias_front(lap).value, 1),
            "corners": table(
                (
                    "corner",
                    "turns",
                    "peak_lateral_g",
                    "balance_deg",
                    "front_slides_s",
                    "rear_slides_s",
                    "front_travel_mm",
                    "rear_travel_mm",
                    "peak_roll_deg",
                    "peak_pitch_deg",
                ),
                turns,
            ),
        }

    def compare_laps(self, state: Mapping[str, Any], args: Mapping[str, Any]) -> dict[str, Any]:
        name = self._pick(state, args.get("lap"))
        against, why = self._reference(state, name, args.get("reference"))
        if against == name:
            raise ToolError("That is the same lap. Ask with another reference.")
        lap, ref = self._whole(state, name), self._whole(state, against)
        if lap.track != ref.track:
            raise ToolError(f"They are not laps of one track: {lap.track} and {ref.track}.")
        corners = corners_of(ref)
        cut = zones(corners, float(ref.track_length_m or 0.0))
        own, their = zone_times(lap, cut), zone_times(ref, cut)
        where = [
            (
                _stretch(zone),
                rounded(zone.start_m, 0),
                rounded(zone.end_m, 0),
                rounded(their[i], 3),
                less(own[i], their[i], 3),
            )
            for i, zone in enumerate(cut)
        ]
        told = sorted((row for row in where if row[4] is not None), key=lambda row: -(row[4] or 0))
        by_corner = corner_table([lap, ref], corners)
        return {
            "lap": name,
            "reference": against,
            "reference_is": why,
            "track": lap.track,
            "cars": [lap.facts.car, ref.facts.car],
            "driven_with": [_driven_with(lap), _driven_with(ref)],
            "times_s": [rounded(lap.facts.lap_time_s, 3), rounded(ref.facts.lap_time_s, 3)],
            "difference_s": less(lap.facts.lap_time_s, ref.facts.lap_time_s, 3),
            "loses_most": [[row[0], row[4]] for row in told[:3] if (row[4] or 0) > 0],
            "gains_most": [[row[0], row[4]] for row in told[::-1][:3] if (row[4] or 0) < 0],
            "where": table(("stretch", "from_m", "to_m", "reference_s", "difference_s"), where),
            "corners": table(
                ("corner", "turns", "of", *_CORNER),
                [
                    (corner.number, corner.kind, whose, *_corner_row(figures, corner.apex_m))
                    for corner, row in zip(corners, by_corner, strict=True)
                    for whose, figures in zip(("lap", "reference"), row, strict=True)
                ],
            ),
        }

    def corners_over_laps(
        self, state: Mapping[str, Any], args: Mapping[str, Any]
    ) -> dict[str, Any]:
        laps = self.laps(state)
        name = self._pick(state, args.get("lap"))
        one = laps[name]
        alike = [
            (other, info.lap_time_s)
            for other, info in reversed(laps.items())
            if info.counts_as_lap
            and not info.race_start
            and (info.track, info.car) == (one.track, one.car)
            and (args.get("every_stint") or info.path.parent == one.path.parent)
        ]
        clean = [alike[n - 1] for n in clean_lap_numbers([time_s for _name, time_s in alike])]
        most = int(args.get("laps") or _LAPS_BESIDE)
        if len(clean) < 2:
            raise ToolError(
                "It takes two clean laps, and that stint has not got them. With every_stint, those "
                f"of any stint with {one.car} at {one.track} are read."
            )
        first = self._whole(state, clean[0][0])
        corners = corners_of(first)
        cut = zones(corners, float(first.track_length_m or 0.0))
        # One lap after another: twenty of them whole do not have to be in memory.
        times, driven = [], []
        for other, _time_s in clean[:most]:
            lap = self._whole(state, other)
            times.append(zone_times(lap, cut))
            driven.append([row[0] for row in corner_table([lap], corners)])
        stretches = []
        for i, zone in enumerate(cut):
            values = [float(row[i]) for row in times if np.isfinite(row[i])]
            best, mean = min(values, default=None), fmean(values) if values else None
            stretches.append(
                (
                    _stretch(zone),
                    rounded(zone.start_m, 0),
                    rounded(zone.end_m, 0),
                    rounded(best, 3),
                    rounded(mean, 3),
                    _spread(values, 3),
                    less(mean, best, 3),
                )
            )
        lost = sorted((row for row in stretches if row[6]), key=lambda row: -(row[6] or 0.0))
        return {
            "track": one.track,
            "car": one.car,
            "laps": table(("lap", "time_s"), [(o, rounded(t, 3)) for o, t in clean[:most]]),
            "older_laps_left_out": max(0, len(clean) - most),
            "mean_lap_s": rounded(fmean(t for _o, t in clean[:most] if t), 3),
            "best_stretches_added_up_s": rounded(sum(row[3] or 0.0 for row in stretches), 3),
            "loses_most_on_average": [[row[0], row[6]] for row in lost[:5]],
            "sd": "standard deviation over these laps",
            "stretches": table(
                ("stretch", "from_m", "to_m", "best_s", "mean_s", "sd_s", "mean_minus_best_s"),
                stretches,
            ),
            "corners": table(
                ("corner", "turns", "apex_m", *_OVER_LAPS),
                [
                    (
                        corner.number,
                        corner.kind,
                        rounded(corner.apex_m, 0),
                        *_over_laps([row[i] for row in driven], corner.apex_m),
                    )
                    for i, corner in enumerate(corners)
                ],
            ),
        }

    def stint_report(self, state: Mapping[str, Any], args: Mapping[str, Any]) -> dict[str, Any]:
        laps = self.laps(state)
        name = self._pick(state, args.get("lap"))
        folder = laps[name].path.parent
        files = [
            (other, info)
            for other, info in laps.items()
            if info.path.parent == folder and info.counts_as_lap
        ]
        session = SessionLaps()
        named: dict[int, str] = {}
        tyres = []
        for other, info in files[-_MOST_OF_A_STINT:]:
            lap = self.load(state, info)
            added = session.add(lap)
            if added is not None:
                named[added[0]] = other
                tyres.append(
                    (
                        other,
                        *(
                            rounded(k.tyre_temperature_end(lap, wheel).value, 0)
                            for wheel in WHEEL_ORDER_CANON
                        ),
                        *(rounded(grip_index(lap.raw, wheel), 1) for wheel in WHEEL_ORDER_CANON),
                    )
                )
        listing = session.listing()
        if not listing["laps"]:
            raise ToolError("That stint has no whole, timed lap.")
        figures = listing["stint"]
        rows = listing["laps"]
        sectors = max((len(row["sectors_ms"] or ()) for row in rows), default=0)
        return {
            "stint": folder.name,
            "track": listing["track"],
            "car": listing["car"],
            "laps_left_out": max(0, len(files) - _MOST_OF_A_STINT),
            "laps": table(
                (
                    "lap",
                    "number",
                    "time_s",
                    *(f"sector_{n + 1}_s" for n in range(sectors)),
                    "counts_in_the_means",
                    "stopped_in_the_pits",
                    "fuel_used_pct",
                    "fuel_left_pct",
                    "top_speed_kmh",
                ),
                [
                    (
                        named.get(row["id"]),
                        row["lap"],
                        round(row["time_ms"] / 1000.0, 3),
                        *(
                            round(ms / 1000.0, 3)
                            for ms in (row["sectors_ms"] or [])
                            if len(row["sectors_ms"]) == sectors
                        ),
                        *([None] * sectors if len(row["sectors_ms"] or ()) != sectors else ()),
                        place in figures["counted"],
                        row["pit_in"],
                        row["fuel_used_pct"],
                        row["fuel_end_pct"],
                        row["top_kmh"],
                    )
                    for place, row in enumerate(rows)
                ],
            ),
            "tyres": table(
                (
                    "lap",
                    *(f"{wheel}_air_c_at_the_end" for wheel in WHEEL_ORDER_CANON),
                    *(f"{wheel}_grip_in_hand_pct" for wheel in WHEEL_ORDER_CANON),
                ),
                tyres,
            ),
            "mean_s": seconds(figures["mean_ms"]),
            "best_s": seconds(figures["best_ms"]),
            "standard_deviation_s": seconds(figures["spread_ms"]),
            "trend_s_per_lap": seconds(figures["trend_ms_per_lap"]),
            "best_sectors_added_up_s": seconds(figures["theoretical_ms"]),
            "fuel_pct_per_lap": figures["fuel_pct_per_lap"],
            "laps_of_fuel_left": figures["fuel_laps"],
        }

    # ----- Channels -------------------------------------------------

    def list_channels(self, state: Mapping[str, Any], args: Mapping[str, Any]) -> dict[str, Any]:
        columns = None
        if args.get("lap"):
            columns = list(self._whole(state, self._pick(state, args["lap"])).enriched.columns)
        words, group = str(args.get("search") or "").casefold().split(), args.get("group")

        def fits(info: ChannelInfo) -> bool:
            told = (info.column, info.label, info.group, info.description, info.interpretation)
            text = " ".join(told).casefold()
            if not info.plottable or info.column in _LEFT_OUT:
                return False
            return all(word in text for word in words)

        found = [
            info
            for name, infos in channels_by_group(columns).items()
            if not group or name == group
            for info in infos
            # The other three wheels have the same channels.
            if not _OTHER_WHEELS.search(info.column) and fits(info)
        ]
        # A few are explained; a long list only names them.
        explained = len(found) <= _EXPLAINED
        rows = []
        for info in found:
            unit = display_for(info.column, info.units).unit or info.units
            row = [info.column, info.label, unit, info.group]
            rows.append([*row, info.description, info.interpretation] if explained else row)
        head = ("channel", "label", "unit", "group")
        return {
            "found": len(found),
            "wheels": "A channel with FL in its name exists also with FR, RL and RR.",
            "channels": table((*head, "what_it_is", "how_to_read_it") if explained else head, rows),
        }

    def read_channels(self, state: Mapping[str, Any], args: Mapping[str, Any]) -> dict[str, Any]:
        name = self._pick(state, args.get("lap"))
        lap = self._whole(state, name)
        read = {"": lap}
        answer: dict[str, Any] = {"lap": name, "track": lap.track}
        if args.get("reference"):
            against = answer["reference"] = self._pick(state, args["reference"])
            read[" of the reference"] = self._whole(state, against)
            if read[" of the reference"].track != lap.track:
                raise ToolError("They are not laps of one track.")
        columns = list(dict.fromkeys(args["channels"]))
        for column in columns:
            if column in _LEFT_OUT:
                raise ToolError(_LEFT_OUT[column])
            if any(column not in one.enriched.columns for one in read.values()):
                raise ToolError(f"{name} has no channel {column!r}. list_channels finds them.")
            if not channel_info(column).plottable:
                raise ToolError(f"{column} is a text, not a figure that changes along the lap.")
        spans = [one.lap_span for one in read.values()]
        if None in spans:
            raise ToolError(f"{name} has no position on the track.")
        first = max(span[0] for span in spans if span)
        last = min(span[1] for span in spans if span)
        if args.get("corner") is not None:
            corner = next((c for c in corners_of(lap) if c.number == int(args["corner"])), None)
            if corner is None:
                raise ToolError(f"{lap.track} has {len(corners_of(lap))} corners.")
            first, last = max(first, corner.start_m - 150.0), min(last, corner.end_m + 100.0)
        if args.get("from_m") is not None:
            first = max(first, float(args["from_m"]))
        if args.get("to_m") is not None:
            last = min(last, float(args["to_m"]))
        if not last > first:
            raise ToolError("Nothing lies between from_m and to_m.")
        most = _MOST_CELLS // (1 + len(read) * (1 + len(columns)))
        grid = np.linspace(first, last, min(int(args.get("points") or 60), most))
        heads, values = ["position_m"], [grid]
        for whose, one in read.items():
            heads.append(f"time_s{whose}")
            values.append(one.progress.time_at(grid))
        extremes = []
        for column in columns:
            shown = display_for(column, channel_info(column).units)
            unit = shown.unit or channel_info(column).units
            for whose, one in read.items():
                heads.append(f"{column}{whose} ({unit})" if unit else f"{column}{whose}")
                values.append(shown.shown(one.resample(column, grid)))
                position = one.axis.position_m[one.axis.body]
                samples = shown.shown(
                    one.enriched[column].to_numpy(dtype=float, na_value=np.nan)[one.axis.body]
                )
                inside = (position >= first) & (position <= last) & np.isfinite(samples)
                if inside.any():
                    position, samples = position[inside], samples[inside]
                    low, high = int(np.argmin(samples)), int(np.argmax(samples))
                    extremes.append(
                        (
                            heads[-1],
                            rounded(samples[low], 3),
                            rounded(position[low], 0),
                            rounded(samples[high], 3),
                            rounded(position[high], 0),
                        )
                    )
        return answer | {
            "samples": table(
                heads,
                [
                    [rounded(cell, 1 if n == 0 else 3) for n, cell in enumerate(row)]
                    for row in zip(*values, strict=True)
                ],
            ),
            # Between two rows of the table there may be a peak that it does not show.
            "lowest_and_highest_in_between": table(
                ("channel", "lowest", "lowest_at_m", "highest", "highest_at_m"), extremes
            ),
        }

    # ----- Reference ------------------------------------------------

    def car_data(self, state: Mapping[str, Any], args: Mapping[str, Any]) -> dict[str, Any]:
        car = args.get("car") or self.laps(state)[self._pick(state, None)].car
        found = resolve_car_spec(car)
        if not found.known:
            raise ToolError(f"LFS Race Engineer has no figures for the car {car}.")
        spec = found.spec
        fields = {
            "mass_kg": ("mass_with_driver_kg", 0),
            "wheelbase_m": ("wheelbase_m", 3),
            "track_front_m": ("front_track_m", 3),
            "track_rear_m": ("rear_track_m", 3),
            "cg_height_m": ("centre_of_gravity_height_m", 3),
            "weight_dist_front": ("share_of_weight_on_the_front", 3),
        }
        return {
            "car": found.car,
            "driven_wheels": spec.driven,
            **{told: rounded(getattr(spec, name), n) for name, (told, n) in fields.items()},
            "where_from": {told: found.sources[name] for name, (told, _n) in fields.items()},
        }

    def read_manual(self, state: Mapping[str, Any], args: Mapping[str, Any]) -> dict[str, Any]:
        path = manual_doc_path(str(args.get("language") or state.get("language") or "en"))
        if path is None:
            raise ToolError("The manual is not installed.")
        sections = _sections(path.read_text(encoding="utf-8"))
        asked = str(args.get("section") or "").strip().casefold()
        if asked:
            for title, text in sections:
                if title.casefold() == asked or title.split(" ")[0].rstrip(".") == asked:
                    cut = text if len(text) <= _PAGE else text[:_PAGE] + "\n[...]"
                    return {"section": title, "text": cut}
            raise ToolError("There is no such section. Ask without one for the list of them.")
        wanted = str(args.get("search") or "").casefold()
        titles = [title for title, text in sections if wanted in title.casefold() + text.casefold()]
        return {"language": path.stem.removeprefix("MANUAL."), "sections": titles}

    # ----- On the screen of the user --------------------------------

    def show_in_studio(self, state: Mapping[str, Any], args: Mapping[str, Any]) -> dict[str, Any]:
        if link.studio(state, self._now()) is None:
            raise ToolError("Studio is not open.")
        laps = self.laps(state)
        names = [self._pick(state, name) for name in args.get("laps") or ()]
        request: dict[str, Any] = {
            "laps": [str(laps[name].path) for name in names],
            "page": args.get("page"),
            "corner": args.get("corner"),
        }
        if not names and request["page"] is None and request["corner"] is None:
            raise ToolError("Say what to show: laps, a page or a corner.")
        answer = link.ask_to_show(request)
        if not answer:
            raise ToolError("Studio did not answer. It may be busy, or have a window open.")
        return {"studio": answer}


# ---- How each thing is said ----

#: The figures of a corner, as ``_corner_row`` gives them.
_CORNER = (
    "time_s",
    "speed_in_kmh",
    "lowest_kmh",
    "speed_out_kmh",
    "brakes_m_before_apex",
    "full_throttle_m_after_apex",
    "locked_s",
    "wheelspin_s",
    "front_slides_s",
    "rear_slides_s",
    "balance_deg",
    "peak_lateral_g",
)


def _corner_row(figures: CornerFigures | None, apex_m: float) -> tuple[Any, ...]:
    if figures is None:
        return (None,) * len(_CORNER)
    return (
        rounded(figures.time_s, 3),
        rounded(figures.entry_kmh, 1),
        rounded(figures.min_kmh, 1),
        rounded(figures.exit_kmh, 1),
        less(apex_m, figures.brake_from_m, 0),
        less(figures.full_throttle_from_m, apex_m, 0),
        rounded(figures.locked_s),
        rounded(figures.spinning_s),
        rounded(figures.sliding_front_s),
        rounded(figures.sliding_rear_s),
        rounded(figures.balance_deg),
        rounded(figures.peak_lateral_g),
    )


#: What some laps did in a corner, as ``_over_laps`` gives it.
_OVER_LAPS = (
    "lowest_kmh",
    "lowest_sd",
    "speed_out_kmh",
    "speed_out_sd",
    "brakes_m_before_apex",
    "brakes_sd",
    "full_throttle_m_after_apex",
    "full_throttle_sd",
    "balance_deg",
    "laps_with_locked_wheels",
    "laps_with_wheelspin",
    "laps_with_front_slides",
    "laps_with_rear_slides",
)


def _over_laps(driven: Sequence[CornerFigures | None], apex_m: float) -> tuple[Any, ...]:
    known = [figures for figures in driven if figures is not None]

    def typical(values: Sequence[float | None], digits: int) -> tuple[Any, Any]:
        found = [value for value in values if value is not None]
        return rounded(fmean(found), digits) if found else None, _spread(found, 1)

    return (
        *typical([one.min_kmh for one in known], 1),
        *typical([one.exit_kmh for one in known], 1),
        *typical([less(apex_m, one.brake_from_m, 3) for one in known], 0),
        *typical([less(one.full_throttle_from_m, apex_m, 3) for one in known], 0),
        typical([one.balance_deg for one in known], 2)[0],
        *(
            sum(seconds_of > 0.0 for seconds_of in column)
            for column in (
                [one.locked_s for one in known],
                [one.spinning_s for one in known],
                [one.sliding_front_s for one in known],
                [one.sliding_rear_s for one in known],
            )
        ),
    )


def _spread(values: Sequence[float], digits: int) -> float | int | None:
    return rounded(pstdev(values), digits) if len(values) > 1 else None


def _day(info: CaptureInfo) -> str | None:
    return moment(info.created or info.mtime, "%Y-%m-%d")


def _added_up(laps: Sequence[tuple[str, CaptureInfo]]) -> tuple[Any, ...]:
    """How many laps, the best one, and the mean and spread of the clean ones."""
    times = [info.lap_time_s for _name, info in laps]
    grid = [n for n, (_name, info) in enumerate(laps, 1) if info.race_start]
    clean = [times[n - 1] or 0.0 for n in clean_lap_numbers(times, excluded=grid)]
    best, name = min(
        ((info.lap_time_s, name) for name, info in laps if info.lap_time_s), default=(None, None)
    )
    return (
        len(laps),
        rounded(best, 3),
        name,
        len(clean),
        rounded(fmean(clean), 3) if clean else None,
        _spread(clean, 3),
    )


def _driven_with(lap: LapTelemetry) -> dict[str, Any]:
    """What a lap was driven with, as LFS told it."""

    def told(column: str) -> Any:
        values = lap.raw[column].dropna() if column in lap.raw.columns else None
        return values.iloc[-1] if values is not None and len(values) else None

    codes = str(told("ctx_view_tyre_compounds") or "").split("|")
    tyres = {
        wheel: COMPOUNDS[int(code)]
        for wheel, code in zip(WHEEL_ORDER_WIRE, codes, strict=False)
        if code.isdigit() and int(code) < len(COMPOUNDS)
    }
    under_way = told("ctx_race_in_progress")
    race = under_way == 1 and told("ctx_race_laps") != 0
    fuel = lap.summary.get("fuel_start_frac")
    return {
        "session": None
        if under_way is None
        else "race"
        if race
        else "qualifying"
        if under_way == 2
        else "practice",
        "tyres": {wheel: tyres.get(wheel) for wheel in WHEEL_ORDER_CANON},
        "fuel_at_the_start_pct": None if fuel is None else rounded(100.0 * fuel, 1),
        "wind": {0: "none", 1: "weak", 2: "strong"}.get(told("ctx_wind")),
        "ballast_kg": rounded(told("ctx_view_handicap_mass_kg"), 0),
        "intake_restriction_pct": rounded(told("ctx_view_handicap_t_res"), 0),
    }


def _stretch(zone: Zone) -> str:
    if zone.corner is not None:
        return f"corner {zone.corner}"
    return f"after corner {zone.after}" if zone.after else "from the line to corner 1"


_HEADING = re.compile(r"^(#{2,3}) +(.+?) *$", re.MULTILINE)


def _sections(manual: str) -> list[tuple[str, str]]:
    """The chapters and sections of the manual: title, and text up to the next one."""
    marks = list(_HEADING.finditer(manual))
    ends = [mark.start() for mark in marks[1:]] + [len(manual)]
    return [
        (mark.group(2), manual[mark.end() : end].strip())
        for mark, end in zip(marks, ends, strict=True)
    ]


__all__ = ["Desk"]
