"""Multi-lap stint aggregation for session-level analysis.

Where :class:`lfs_telemetry.telemetry.lap.LapTelemetry` looks at *one* lap,
:class:`StintTelemetry` looks at *N* laps from the same session and
exposes the trends a race engineer cares about:

* lap-time progression (pace, drop-off slope),
* fuel use per lap (mean, stddev, projected laps remaining),
* per-wheel tyre work accumulation (proxy for thermal / wear load),
* per-wheel friction-circle usage trend (saturation drift = grip loss),
* peak G evolution,
* aid usage per lap (share of the lap the TC / ABS lamp flashed, and
  whether the aid was switched off).

Inputs
------

A stint can be built from any of:

* a list of :class:`LapTelemetry`,
* a list of CSV file paths (each one a per-lap CSV),
* a directory + glob (e.g. ``StintTelemetry.from_dir("captures",
  "stint_bl1_fbm_lap*.csv")``).

The laps are put in the order they were driven, whatever the order of the
inputs. One row per lap is kept in :attr:`per_lap` (a
:class:`pandas.DataFrame`); :attr:`trends` exposes scalar fits
(slopes, means).

This module imports only :mod:`pandas` + :mod:`numpy` on top of the
existing telemetry layer — pure pandas/numpy — so it is safe
to ship inside the future standalone visualization app.
"""

from __future__ import annotations

import itertools
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .catalog import chronological
from .derived import sample_period_s, steer_torque_reference_nm
from .lap import LapTelemetry
from .lap_averages import (
    clean_lap_numbers,
    mean_lap_time,
    pit_lap_numbers,
    stint_lap_numbers,
)
from .observables import CarSpec
from .protocol.packets import DL_ABS, DL_TC, WHEEL_ORDER
from .sectors import TheoreticalBest, theoretical_best
from .tyre_state import MIN_LOAD_N

# A lap of unknown track length that covers less than this share of the
# longest lap of its stint is a lap cut short.
_WHOLE_LAP_FRACTION = 0.97

# A TC/ABS lamp lit for at least this share of a lap is read as "aid
# switched off" (LFS keeps the lamp on then) rather than "intervening".
_AID_LAMP_ALWAYS_ON = 0.99


@dataclass
class StintTelemetry:
    """The laps of a stint, in the order they were driven.

    Whatever order the laps are given in (the Studio hands over the
    table selection, which follows the sort of the table), they are put
    in chronological order here: laps of one session by the session
    clock, sessions by the time they were recorded
    (:func:`lfs_telemetry.telemetry.catalog.chronological`). Trends such
    as the pace drop-off only mean something in that order.

    Session files and laps that are not whole can be part of the list
    (they are shown) but never enter averages, trends or the theoretical
    best: see :attr:`stint_lap_indices`.
    """

    laps: list[LapTelemetry]
    invalid_lap_indices: set[int] = field(default_factory=set)

    def __post_init__(self) -> None:
        self.laps = chronological(
            list(self.laps),
            lambda lap: (
                lap.source_path,
                lap.written_at,
                lap.facts.start_time_ms,
                lap.facts.lap_index,
            ),
        )

    # ------------------------------------------------------------------
    # Constructors
    # ------------------------------------------------------------------

    @classmethod
    def from_csvs(
        cls,
        paths: Iterable[str | Path],
        *,
        car: CarSpec | str | None = None,
    ) -> StintTelemetry:
        """Load a stint from a list of per-lap CSVs."""
        laps = [LapTelemetry.from_csv(p, car=car) for p in paths]
        return cls(laps=laps)

    @classmethod
    def from_dir(
        cls,
        directory: str | Path,
        pattern: str = "*lap*.csv",
        *,
        car: CarSpec | str | None = None,
    ) -> StintTelemetry:
        """Load all CSVs in ``directory`` matching ``pattern``."""
        directory = Path(directory)
        paths = sorted(directory.glob(pattern))
        if not paths:
            raise FileNotFoundError(f"no CSVs matching {pattern!r} in {directory}")
        return cls.from_csvs(paths, car=car)

    @classmethod
    def from_laps(cls, laps: Sequence[LapTelemetry]) -> StintTelemetry:
        """Wrap an existing list of LapTelemetry (no I/O)."""
        return cls(laps=list(laps))

    # ------------------------------------------------------------------
    # Aggregated views
    # ------------------------------------------------------------------

    def __len__(self) -> int:
        return len(self.laps)

    @cached_property
    def per_lap(self) -> pd.DataFrame:
        """One row per lap with the metrics needed for stint trends.

        ``lap_index`` identifies the lap (see :attr:`lap_indices`); rows
        are in the order of :attr:`laps`. Fuel comes as a fraction of the
        tank (``fuel_start_frac``, ``fuel_end_frac``, ``fuel_used_frac``:
        0..1) and, for the same numbers, in percent (``fuel_pct_*``).
        """
        if not self.laps:
            return pd.DataFrame()
        rows = [
            _lap_metrics(index, lap)
            for index, lap in zip(self._lap_indices, self.laps, strict=True)
        ]
        return pd.DataFrame(rows)

    @cached_property
    def trends(self) -> dict[str, Any]:
        """Scalar trend summary for the whole stint.

        Only the laps of the stint proper (:attr:`stint_lap_indices`)
        enter the aggregates (means, slopes, projections): a launch from
        the grid, a lap into the pits or the lap out of them is not
        comparable to a flying lap. They are still kept in
        :attr:`per_lap` so the UI can show them. ``num_laps`` reports the
        count used for trends; the raw slice count is exposed as
        ``num_laps_total`` and the excluded indices as
        ``excluded_lap_indices``.
        """
        full = self.per_lap
        if full.empty:
            return {}
        mask = full["lap_index"].isin(self.stint_lap_indices)
        df = full.loc[mask].reset_index(drop=True)
        excluded = full.loc[~mask, "lap_index"].astype(int).tolist()

        out: dict[str, Any] = {
            "num_laps_total": len(full),
            "num_laps": len(df),
            "excluded_lap_indices": excluded,
            "car": str(full["car"].iloc[0]) if "car" in full else None,
            "track": str(full["track"].iloc[0])
            if "track" in full and full["track"].notna().any()
            else None,
        }
        if df.empty:
            return out

        # Pace: mean / best / drop-off slope (s per lap).
        if "lap_time_s" in df:
            t = df["lap_time_s"].dropna()
            if not t.empty:
                out["lap_time_mean_s"] = float(t.mean())
                out["lap_time_best_s"] = float(t.min())
                out["lap_time_stdev_s"] = float(t.std(ddof=0))
                out["pace_dropoff_s_per_lap"] = _slope(df["lap_index"], df["lap_time_s"])

        # Fuel: mean per-lap consumption; projected laps remaining at last
        # reading. A lap with a refuel has no consumption (NaN) and is not
        # averaged. The same figures as a fraction of the tank (0..1, the
        # unit of the ``fuel`` channel) and in percent.
        if "fuel_used_frac" in df:
            f = df["fuel_used_frac"].dropna()
            if not f.empty:
                mean_use = float(f.mean())
                out["fuel_used_frac_mean"] = mean_use
                out["fuel_used_frac_stdev"] = float(f.std(ddof=0))
                out["fuel_pct_per_lap_mean"] = mean_use * 100.0
                out["fuel_pct_per_lap_stdev"] = out["fuel_used_frac_stdev"] * 100.0
                last_fuel = df["fuel_end_frac"].dropna()
                if not last_fuel.empty and mean_use > 1e-8:
                    out["fuel_laps_remaining"] = float(last_fuel.iloc[-1] / mean_use)

        # Tyre work integral progression — slope per wheel (W·s gained per lap).
        for c in WHEEL_ORDER:
            col = f"tyre_work_kj_{c}"
            if col in df:
                out[f"tyre_work_slope_kj_per_lap_{c}"] = _slope(df["lap_index"], df[col])

        # Friction-use saturation trend — slope per wheel.
        for c in WHEEL_ORDER:
            col = f"friction_use_p95_{c}"
            if col in df:
                out[f"friction_use_slope_per_lap_{c}"] = _slope(df["lap_index"], df[col])

        # Per-wheel grip index trend (100 = high grip headroom,
        # 0 = low grip headroom / saturated tyre behavior).
        for c in WHEEL_ORDER:
            col = f"grip_idx_{c}"
            if col in df:
                out[f"grip_idx_mean_{c}"] = float(df[col].mean())
                out[f"grip_idx_slope_per_lap_{c}"] = _slope(df["lap_index"], df[col])

        # Aid usage trend (TC/ABS intervention fraction per lap; NaN on
        # cars without the lamp, 0 on laps driven with the aid off).
        for col in ("tc_active_fraction", "abs_active_fraction"):
            if col in df:
                out[f"{col}_mean"] = float(df[col].mean())
                out[f"{col}_slope_per_lap"] = _slope(df["lap_index"], df[col])

        # Peak G evolution.
        for col in ("peak_long_g", "peak_lat_g"):
            if col in df:
                out[f"{col}_mean"] = float(df[col].mean())
                out[f"{col}_slope_per_lap"] = _slope(df["lap_index"], df[col])

        return out

    def to_csv(self, path: str | Path) -> Path:
        """Persist ``per_lap`` to a CSV (one row per lap)."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.per_lap.to_csv(path, index=False)
        return path

    # ------------------------------------------------------------------
    # MoTeC-style helpers: theoretical best lap + track map
    # ------------------------------------------------------------------

    def theoretical_best(
        self,
        *,
        boundaries_m: Sequence[float] | None = None,
        n_equal: int = 3,
    ) -> TheoreticalBest | None:
        """Best sectors of the stint, as a :class:`~.sectors.TheoreticalBest`.

        The stint's laps through
        :func:`lfs_telemetry.telemetry.sectors.theoretical_best`, with only
        the laps of the stint proper competing. Row ``i`` of the result is
        ``laps[i]`` (lap ``lap_indices[i]``). ``None`` when no lap has
        position data.
        """
        competing = set(self.stint_lap_indices)
        include = [index in competing for index in self._lap_indices]
        return theoretical_best(
            self.laps, boundaries_m=boundaries_m, n_equal=n_equal, include=include
        )

    def theoretical_best_trace(
        self,
        *,
        boundaries_m: Sequence[float] | None = None,
        n_equal: int = 3,
    ) -> tuple[np.ndarray, np.ndarray]:
        """The theoretical best lap as ``(position_m, time_s)`` arrays.

        Positions are the sector edges on the lap axis (metres from the
        finish line, the x of every chart by distance) and times the lap
        clock of a lap made of the best sectors: ``[0, s1, s1 + s2, ...]``.
        Both are empty when the stint has no theoretical best (no flying
        lap, or a sector that none of them holds).
        """
        best = self.theoretical_best(boundaries_m=boundaries_m, n_equal=n_equal)
        if best is None or not np.isfinite(best.theoretical_best_s):
            return np.zeros(0), np.zeros(0)
        return best.position_m, best.time_s

    def sector_times_per_lap(
        self,
        *,
        boundaries_m: Sequence[float] | None = None,
        n_equal: int = 3,
    ) -> pd.DataFrame:
        """Per-lap sector times.

        Returns a DataFrame indexed by ``lap_index`` with one column
        per sector (``sector_1_s``, ``sector_2_s``, …) plus
        ``is_race_start``. The sectors are cut at the same positions of
        the track for every lap; a lap whose file does not hold a sector
        completely has NaN there. Race-start laps are kept; downstream
        consumers (e.g. :meth:`theoretical_best_lap`) skip them.
        """
        indices = self._lap_indices
        frame = pd.DataFrame(
            {"is_race_start": [bool(lap.is_race_start) for lap in self.laps]},
            index=pd.Index(indices, name="lap_index"),
        )
        best = self.theoretical_best(boundaries_m=boundaries_m, n_equal=n_equal)
        if best is not None:
            for k in range(best.n_sectors):
                frame[f"sector_{k + 1}_s"] = best.sector_times_s[:, k]
        return frame

    def theoretical_best_lap(
        self,
        *,
        boundaries_m: Sequence[float] | None = None,
        n_equal: int = 3,
    ) -> dict[str, Any]:
        """Sum of best sector times across the stint.

        Only the laps of the stint proper compete
        (:attr:`stint_lap_indices`): the sectors of a launch from the
        grid or of a lap through the pits are not comparable to those of
        a flying lap. The computation itself is
        :func:`lfs_telemetry.telemetry.sectors.theoretical_best`.

        Returns a dict with::

            {
              "theoretical_best_s": float,
              "actual_best_s": float,
              "gap_s": float,                 # actual - theoretical
              "best_sector_s": [s1, s2, ...], # the chosen min per sector
              "best_sector_lap": [lap_idx, lap_idx, ...],
              "n_sectors": int,
              "n_laps_used": int,
              "excluded_lap_indices": list[int],
            }

        Empty dict if no usable laps.
        """
        if not self.laps:
            return {}
        indices = self._lap_indices
        best = self.theoretical_best(boundaries_m=boundaries_m, n_equal=n_equal)
        if best is None:
            return {}
        excluded = [index for index, used in zip(indices, best.took_part, strict=True) if not used]
        if best.n_laps_used == 0:
            return {
                "theoretical_best_s": float("nan"),
                "actual_best_s": float("nan"),
                "gap_s": float("nan"),
                "best_sector_s": [],
                "best_sector_lap": [],
                "n_sectors": 0,
                "n_laps_used": 0,
                "excluded_lap_indices": excluded,
            }
        return {
            "theoretical_best_s": best.theoretical_best_s,
            "actual_best_s": best.actual_best_s,
            "gap_s": best.gap_s,
            "best_sector_s": [float(t) for t in best.best_sector_s],
            "best_sector_lap": [indices[row] if row >= 0 else -1 for row in best.best_sector_lap],
            "n_sectors": best.n_sectors,
            "n_laps_used": best.n_laps_used,
            "excluded_lap_indices": excluded,
        }

    def track_map(self, *, n_points: int = 1000):
        """Build an averaged :class:`TrackMap` across the laps of the stint proper.

        Launches from the grid and laps through the pits are left out so
        they do not skew the averaged racing line. Falls back to all
        laps if there is no other.
        """
        from .track_map import TrackMap  # local import avoids cycle

        wanted = set(self.stint_lap_indices)
        flying = [
            lap for index, lap in zip(self._lap_indices, self.laps, strict=True) if index in wanted
        ]
        source = flying or self.laps
        return TrackMap.from_laps(source, n_points=n_points)

    # ------------------------------------------------------------------
    # Validity / averages (Detect&Monitor-style)
    # ------------------------------------------------------------------

    @cached_property
    def lap_indices(self) -> list[int]:
        """``lap_index`` of every lap, in the order of :attr:`laps`.

        The laps' own numbers (``lap.summary["lap_index"]``: the one in
        the file name or in its preamble) when every lap has one and they
        grow along the stint, so that lap 7 of the session is lap 7 in
        every table and chart. Otherwise (laps built in memory, laps of
        several sessions) the place of each lap in the stint, from 1.
        Every index used by this class (:attr:`per_lap`, the invalid and
        excluded laps, the best-sector laps) is one of these.
        """
        own = [lap.facts.lap_index for lap in self.laps]
        numbered = [index for index in own if index is not None]
        if len(numbered) == len(own) and all(b > a for a, b in itertools.pairwise(numbered)):
            return numbered
        return list(range(1, len(self.laps) + 1))

    @property
    def _lap_indices(self) -> list[int]:
        return self.lap_indices

    def mark_lap_invalid(self, lap_index: int) -> None:
        """Flag the lap ``lap_index`` (see :attr:`lap_indices`) as invalid for ``clean`` averages."""
        self.invalid_lap_indices.add(int(lap_index))

    def mark_invalid_from_records(self, records) -> None:
        """Apply ``valid``/``obh_count`` from a list of LapRecord.

        Lap indices are aligned positionally with ``self.laps``: record[i]
        flags ``self.laps[i]``. Laps with ``valid is False`` or any
        object hit (OBH) are marked invalid.
        """
        for index, rec in zip(self._lap_indices, records, strict=False):
            if not getattr(rec, "valid", True) or getattr(rec, "obh_count", 0) > 0:
                self.invalid_lap_indices.add(index)

    @cached_property
    def race_start_lap_indices(self) -> frozenset[int]:
        """Indices (see :attr:`lap_indices`) of the laps that are a launch from the grid.

        Cached because lap membership is fixed for a given
        :class:`StintTelemetry` instance.
        """
        return frozenset(
            index
            for index, lap in zip(self._lap_indices, self.laps, strict=True)
            if lap.is_race_start
        )

    @cached_property
    def stint_lap_indices(self) -> list[int]:
        """Indices of the laps of the stint proper.

        Every lap except the ones that are not flying laps
        (:attr:`LapTelemetry.is_flying`: session files, laps that are not
        whole, launches from the grid), the laps into the pits and the
        lap after each of those; the definition is the one of
        :mod:`lfs_telemetry.telemetry.lap_averages`. These are the laps
        that enter the trends, the fuel average and the theoretical best.

        A file that says nothing about its track (no track code, no
        crossing of the line) cannot know that it is short. Next to the
        other laps it shows: one that covers less than 97 % of the
        longest lap of the stint is left out as well.
        """
        indices = self._lap_indices
        not_flying = {number for number, lap in enumerate(self.laps, start=1) if not lap.is_flying}
        lengths = {
            number: lap.facts.distance_m
            for number, lap in enumerate(self.laps, start=1)
            if number not in not_flying and lap.facts.distance_m is not None
        }
        if lengths:
            shortest_whole = _WHOLE_LAP_FRACTION * max(lengths.values())
            not_flying |= {
                number
                for number, length in lengths.items()
                if length < shortest_whole and self.laps[number - 1].axis.track_length_m is None
            }
        stops = {
            number: lap.summary.get("pit_stop_at")
            for number, lap in enumerate(self.laps, start=1)
            if lap.summary.get("pit_in_lap", False)
        }
        pit_laps = pit_lap_numbers(stops, [lap.facts.lap_index for lap in self.laps])
        numbers = stint_lap_numbers(len(indices), out_laps=not_flying, pit_laps=pit_laps)
        return [indices[number - 1] for number in numbers]

    @property
    def clean_lap_indices(self) -> list[int]:
        """Indices of the clean laps of the stint.

        The laps of the stint proper that were not marked invalid (via
        :meth:`mark_lap_invalid` or :meth:`mark_invalid_from_records`)
        and are within 103 % of the best of them; the definition is the
        one of :mod:`lfs_telemetry.telemetry.lap_averages`. Recomputed on
        every call, so it reflects changes to :attr:`invalid_lap_indices`.
        """
        indices = self._lap_indices
        kept = set(self.stint_lap_indices) - self.invalid_lap_indices
        excluded = [number for number, index in enumerate(indices, start=1) if index not in kept]
        return [indices[n - 1] for n in clean_lap_numbers(self._lap_times_s, excluded=excluded)]

    @property
    def _lap_times_s(self) -> list[float | None]:
        """Lap time of every lap, in the order of :attr:`laps`."""
        full = self.per_lap
        if full.empty or "lap_time_s" not in full.columns:
            return [None] * len(self.laps)
        return [None if pd.isna(t) else float(t) for t in full["lap_time_s"]]

    def average_lap_time(
        self,
        mode: str = "stint",
        *,
        rolling: int | None = None,
    ) -> float | None:
        """Mean lap time in seconds for the requested mode.

        Modes (matches Detect&Monitor's four buttons):

        * ``"stint"`` — the laps of the stint proper
          (:attr:`stint_lap_indices`). Default.
        * ``"clean"`` — the clean laps (:attr:`clean_lap_indices`).
        * ``"total"`` — every lap including the race-start launch.
        * ``"rolling"`` — last ``rolling`` *clean* laps. Requires the
          ``rolling`` argument; falls back to all clean laps if smaller.

        Returns ``None`` if the selected slice is empty.
        """
        indices = self._lap_indices
        if mode == "total":
            chosen = list(indices)
        elif mode == "stint":
            chosen = self.stint_lap_indices
        elif mode == "clean":
            chosen = self.clean_lap_indices
        elif mode == "rolling":
            if rolling is None or rolling <= 0:
                raise ValueError("rolling mode requires rolling > 0")
            chosen = self.clean_lap_indices[-rolling:]
        else:
            raise ValueError(f"unknown mode {mode!r} (expected stint/clean/total/rolling)")
        number_of = {index: number for number, index in enumerate(indices, start=1)}
        return mean_lap_time(self._lap_times_s, [number_of[index] for index in chosen])

    @cached_property
    def fuel_usage(self) -> dict[str, Any]:
        """Fuel-consumption summary across the stint.

        Mirrors what an in-cockpit overlay needs:

        * ``per_lap_pct`` — list of per-lap fuel deltas (%); race-start
          and warmup laps included in the list but flagged via index.
        * ``mean_pct`` / ``stdev_pct`` — across the laps of the stint
          proper only (:attr:`stint_lap_indices`).
        * ``last_fuel_pct`` — fuel level at the end of the last lap.
        * ``laps_remaining`` — last_fuel_pct / mean_pct (None if no
          consumption observed yet).
        * ``per_lap_frac`` / ``mean_frac`` — the same per-lap figures and
          their mean as fractions of the tank (0..1).

        A lap with a refuel has no consumption: NaN in the lists, and
        left out of the mean.
        """
        full = self.per_lap
        if full.empty or "fuel_pct_used" not in full.columns:
            return {}
        per_lap = full["fuel_pct_used"].tolist()
        flying_mask = full["lap_index"].isin(self.stint_lap_indices)
        flying_use = full.loc[flying_mask, "fuel_pct_used"].dropna()
        out: dict[str, Any] = {
            "per_lap_pct": per_lap,
            "mean_pct": (float(flying_use.mean()) if not flying_use.empty else None),
            "stdev_pct": (float(flying_use.std(ddof=0)) if len(flying_use) > 1 else None),
            "per_lap_frac": full["fuel_used_frac"].tolist(),
            "mean_frac": (float(flying_use.mean()) / 100.0 if not flying_use.empty else None),
        }
        if "fuel_pct_end" in full.columns:
            last = full["fuel_pct_end"].dropna()
            out["last_fuel_pct"] = float(last.iloc[-1]) if not last.empty else None
        else:
            out["last_fuel_pct"] = None
        mean_use = out["mean_pct"]
        last_fuel = out["last_fuel_pct"]
        if mean_use and mean_use > 1e-6 and last_fuel is not None:
            out["laps_remaining"] = float(last_fuel / mean_use)
        else:
            out["laps_remaining"] = None
        return out


# ---------------------------------------------------------------------------
# Internals
# ---------------------------------------------------------------------------


def _slope(x: pd.Series, y: pd.Series) -> float:
    """Linear regression slope; NaN on insufficient / degenerate data."""
    xv = pd.to_numeric(x, errors="coerce")
    yv = pd.to_numeric(y, errors="coerce")
    mask = xv.notna() & yv.notna()
    if mask.sum() < 2:
        return float("nan")
    xa = xv[mask].to_numpy()
    ya = yv[mask].to_numpy()
    if np.ptp(xa) == 0:
        return float("nan")
    return float(np.polyfit(xa, ya, 1)[0])


def _aid_usage(lamp: pd.Series, raw: pd.DataFrame, mask: int) -> tuple[float, bool]:
    """Share of the lap an aid intervened, from its dashboard lamp.

    ``lamp`` is the decoded ``ShowLights`` bit (``dl_tc_active`` /
    ``dl_abs_active``). LFS lights that lamp while the aid intervenes and
    keeps it lit when the aid is switched off, so:

    * a lamp lit for (practically) the whole lap means the aid was
      **off**: returns ``(0.0, True)``;
    * a car whose dashboard has no such lamp (``DashLights`` bit clear)
      cannot report the aid at all: returns ``(nan, False)``;
    * otherwise returns the fraction of samples with the lamp lit.
    """
    if not len(lamp):
        return float("nan"), False
    if "dash_lights" in raw.columns:
        available = pd.to_numeric(raw["dash_lights"], errors="coerce").dropna()
        if not available.empty and not (available.astype("int64") & mask).any():
            return float("nan"), False
    lit_fraction = float(lamp.astype(float).mean())
    if lit_fraction >= _AID_LAMP_ALWAYS_ON:
        return 0.0, True
    return lit_fraction, False


def _lap_metrics(idx: int, lap: LapTelemetry) -> dict[str, Any]:
    """Extract one tidy row for ``per_lap``.

    Each group of columns has its own small function below; the order
    matters only where one group reads another (the grip index needs the
    friction and temperature columns of its wheel).
    """
    raw = lap.raw
    enr = lap.enriched
    s = lap.summary
    row: dict[str, Any] = {
        "lap_index": idx,
        "car": s.get("car"),
        "track": s.get("track"),
        "lap_time_s": s.get("lap_time_s"),
        "distance_m": s.get("distance_m"),
        "top_speed_kmh": s.get("top_speed_kmh"),
        "peak_long_g": s.get("peak_long_g"),
        "peak_lat_g": s.get("peak_lat_g"),
        "is_race_start": bool(s.get("is_race_start", False)),
        "kind": s.get("kind"),
        "complete": bool(s.get("complete", True)),
        "is_flying": bool(lap.is_flying),
        "lap_time_source": s.get("lap_time_source"),
        "pit_in_lap": bool(s.get("pit_in_lap", False)),
        "pit_count_end": s.get("pit_count_end"),
    }
    row.update(_fuel_metrics(s))
    row.update(_tyre_work_metrics(raw, enr))
    for wheel in WHEEL_ORDER:
        row.update(_friction_metrics(enr, wheel))
        row.update(_tyre_temperature_metrics(raw, wheel))
        row.update(_slip_metrics(raw, wheel))
        grip = _grip_index(raw, wheel)
        if grip is not None:
            row[f"grip_idx_{wheel}"] = grip
        peak_load = _finite(raw, f"wheel_{wheel}_vertical_load_n")
        if peak_load.size:
            # Proxy for kerb hits / chassis stress.
            row[f"vert_load_max_n_{wheel}"] = float(peak_load.max())
    row.update(_aid_metrics(raw, enr))
    row.update(_ffb_metrics(raw, lap.car))
    row.update(_engine_metrics(raw))
    # Brake bias mean across the lap (only braking samples).
    if "brake_bias_front_real" in enr:
        bias = enr["brake_bias_front_real"].dropna()
        if not bias.empty:
            row["brake_bias_front_mean"] = float(bias.mean())
    return row


def _finite(df: pd.DataFrame, column: str) -> np.ndarray:
    """Finite values of a numeric column; empty when the table lacks it."""
    if column not in df.columns or not len(df):
        return np.zeros(0)
    values = pd.to_numeric(df[column], errors="coerce").to_numpy(dtype=float)
    return values[np.isfinite(values)]


def _fuel_metrics(summary: dict[str, Any]) -> dict[str, Any]:
    """Fuel at both ends of the lap and what it used.

    As fractions of the tank (``*_frac``, 0..1, the unit of the ``fuel``
    channel) and, for the same numbers, in percent (``fuel_pct_*``). A lap
    during which the car was refuelled has no consumption (NaN), not zero.
    """
    start = summary.get("fuel_start_frac")
    end = summary.get("fuel_end_frac")
    if start is None or end is None:
        return {}
    used = summary.get("fuel_used_frac")
    used = float("nan") if used is None else float(used)
    return {
        "fuel_start_frac": float(start),
        "fuel_end_frac": float(end),
        "fuel_used_frac": used,
        "refuel": bool(summary.get("refuel", False)),
        "fuel_pct_start": float(start) * 100.0,
        "fuel_pct_end": float(end) * 100.0,
        "fuel_pct_used": used * 100.0,
    }


def _tyre_work_metrics(raw: pd.DataFrame, enr: pd.DataFrame) -> dict[str, Any]:
    """Per-wheel tyre work: W integrated to kJ, each sample by its own time step."""
    out: dict[str, Any] = {}
    dt_s = sample_period_s(raw).to_numpy(dtype=float)
    for wheel in WHEEL_ORDER:
        col = f"tyre_work_w_{wheel}"
        if col in enr:
            power_w = enr[col].to_numpy(dtype=float)
            out[f"tyre_work_kj_{wheel}"] = float(np.nansum(power_w * dt_s) / 1000.0)
    return out


def _friction_metrics(enr: pd.DataFrame, wheel: str) -> dict[str, Any]:
    """Friction-circle utilisation of one wheel: 95th percentile and maximum."""
    use = _finite(enr, f"friction_use_{wheel}")
    if not use.size:
        return {}
    return {
        f"friction_use_p95_{wheel}": float(np.percentile(use, 95)),
        f"friction_use_max_{wheel}": float(use.max()),
    }


def _tyre_temperature_metrics(raw: pd.DataFrame, wheel: str) -> dict[str, Any]:
    """Tyre temperature of one wheel: mean, maximum and value at the end of the lap.

    Source channel is OutSim's per-wheel air temperature
    (``wheel_<c>_air_temp_c``).
    """
    temperature = _finite(raw, f"wheel_{wheel}_air_temp_c")
    if not temperature.size:
        return {}
    return {
        f"tyre_temp_mean_c_{wheel}": float(temperature.mean()),
        f"tyre_temp_max_c_{wheel}": float(temperature.max()),
        f"tyre_temp_end_c_{wheel}": float(temperature[-1]),
    }


def _slip_metrics(raw: pd.DataFrame, wheel: str) -> dict[str, Any]:
    """95th percentile of the magnitude of each slip channel of one wheel."""
    out: dict[str, Any] = {}
    for channel, key in (
        ("slip_ratio", "slip_ratio_p95"),
        ("slip_fraction", "slip_fraction_p95"),
        ("tan_slip_angle", "tan_slip_p95"),
    ):
        magnitude = np.abs(_finite(raw, f"wheel_{wheel}_{channel}"))
        if magnitude.size:
            out[f"{key}_{wheel}"] = float(np.percentile(magnitude, 95))
    return out


def _grip_index(raw: pd.DataFrame, wheel: str) -> float | None:
    """Grip the tyre of ``wheel`` had in hand over the lap, 0..100.

    LFS reports the share of the contact patch of each tyre that slides
    (``SlipFraction``). What is left is the grip in hand, the figure the
    overlay shows live (:func:`.tyre_state.grip_in_hand`), and this is its
    mean over the time the wheel is on the ground and carries load: 100 for
    a tyre that was never asked for grip, 0 for one that slid all the way.
    ``None`` without a reading.

    It used to be a weighted sum of 95th percentiles between fixed bounds.
    On real laps of four cars (XFG, UF1, FZR and FBM) those of the slip
    fraction and of the friction use were past their bounds on every wheel
    of every lap, and that of the slip ratio short of them on most: the
    front tyres of an XFG driven by the AI read 34.0 lap after lap.
    """
    name = f"wheel_{wheel}_slip_fraction"
    if name not in raw.columns or not len(raw):
        return None
    fraction = pd.to_numeric(raw[name], errors="coerce").to_numpy(dtype=float)
    with np.errstate(invalid="ignore"):
        counted = (fraction >= 0.0) & (fraction <= 1.0)
        touching = f"wheel_{wheel}_touching"
        if touching in raw.columns:
            counted &= pd.to_numeric(raw[touching], errors="coerce").to_numpy(dtype=float) > 0.0
        load = f"wheel_{wheel}_vertical_load_n"
        if load in raw.columns:
            counted &= pd.to_numeric(raw[load], errors="coerce").to_numpy(dtype=float) >= MIN_LOAD_N
    if not counted.any():
        return None
    in_hand = 1.0 - fraction[counted]
    time_s = np.nan_to_num(sample_period_s(raw).to_numpy(dtype=float)[counted])
    whole = float(time_s.sum())
    mean = float((in_hand * time_s).sum() / whole) if whole > 0.0 else float(in_hand.mean())
    return 100.0 * mean


def _aid_metrics(raw: pd.DataFrame, enr: pd.DataFrame) -> dict[str, Any]:
    """Aid usage (TC / ABS) from the dashboard lamps."""
    out: dict[str, Any] = {}
    for src, aid, mask in (
        ("dl_tc_active", "tc", DL_TC),
        ("dl_abs_active", "abs", DL_ABS),
    ):
        if src in enr:
            fraction, switched_off = _aid_usage(enr[src], raw, mask)
            out[f"{aid}_active_fraction"] = fraction
            out[f"{aid}_switched_off"] = switched_off
    return out


def _ffb_metrics(raw: pd.DataFrame, car: CarSpec) -> dict[str, Any]:
    """Steering-torque (FFB) load.

    The clip fraction is the share of the lap at or above the reference
    torque, i.e. ``ffb_load_ratio >= 1``. It only says something when that
    reference is a fixed torque for the car; a lap normalised by its own
    peak is above 1.0 for the same sliver of samples whatever the driver
    did, so it gets NaN.
    """
    if "steer_torque_nm" not in raw or not len(raw):
        return {}
    torque = pd.to_numeric(raw["steer_torque_nm"], errors="coerce")
    reference, origin = steer_torque_reference_nm(torque, car)
    finite = torque.abs().dropna()
    clip = float("nan")
    if origin == "car" and not finite.empty:
        clip = float((finite >= reference).mean())
    return {"ffb_reference_nm": reference, "ffb_clip_fraction": clip}


def _engine_metrics(raw: pd.DataFrame) -> dict[str, Any]:
    """Engine / oil temperatures: maximum and value at the end of the lap."""
    out: dict[str, Any] = {}
    for column, key in (("eng_temp_c", "eng_temp"), ("oil_temp_c", "oil_temp")):
        values = _finite(raw, column)
        if values.size:
            out[f"{key}_max_c"] = float(values.max())
            out[f"{key}_end_c"] = float(values[-1])
    return out
