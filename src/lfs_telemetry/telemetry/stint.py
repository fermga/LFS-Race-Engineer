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
from .lap_averages import clean_lap_numbers, mean_lap_time, stint_lap_numbers
from .observables import CarSpec
from .protocol.packets import DL_ABS, DL_TC, WHEEL_ORDER
from .sectors import TheoreticalBest, theoretical_best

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
        """One row per lap with the metrics needed for stint trends."""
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

        # Fuel: mean per-lap consumption; projected laps remaining at last reading.
        if "fuel_pct_used" in df:
            f = df["fuel_pct_used"].dropna()
            if not f.empty:
                mean_use = float(f.mean())
                out["fuel_pct_per_lap_mean"] = mean_use
                out["fuel_pct_per_lap_stdev"] = float(f.std(ddof=0))
                last_fuel = df["fuel_pct_end"].dropna()
                if not last_fuel.empty and mean_use > 1e-6:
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

    def _theoretical_best(
        self,
        boundaries_m: Sequence[float] | None,
        n_equal: int,
    ) -> TheoreticalBest | None:
        """The stint's laps through :func:`sectors.theoretical_best`."""
        competing = set(self.stint_lap_indices)
        include = [index in competing for index in self._lap_indices]
        return theoretical_best(
            self.laps, boundaries_m=boundaries_m, n_equal=n_equal, include=include
        )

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
        best = self._theoretical_best(boundaries_m, n_equal)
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
        best = self._theoretical_best(boundaries_m, n_equal)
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

    @property
    def _lap_indices(self) -> list[int]:
        """``lap_index`` of every lap, in the order of :attr:`laps`."""
        return list(range(1, len(self.laps) + 1))

    def mark_lap_invalid(self, lap_index: int) -> None:
        """Flag ``lap_index`` (1-based) as invalid for ``clean`` averages."""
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
        """1-based indices of laps flagged as race-start (launch from grid).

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
        pit_in = [
            number
            for number, lap in enumerate(self.laps, start=1)
            if lap.summary.get("pit_in_lap", False)
        ]
        numbers = stint_lap_numbers(len(indices), out_laps=not_flying, pit_in_laps=pit_in)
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
    """Extract one tidy row for ``per_lap``."""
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

    # Fuel: start/end + used. Schema column 'fuel' is a 0..1 fraction.
    if "fuel" in raw and len(raw):
        f0 = float(raw["fuel"].iloc[0])
        f1 = float(raw["fuel"].iloc[-1])
        row["fuel_pct_start"] = f0 * 100.0
        row["fuel_pct_end"] = f1 * 100.0
        row["fuel_pct_used"] = max(0.0, (f0 - f1) * 100.0)

    # Per-wheel tyre work: integrate W → kJ over the lap, each sample
    # weighted by its own time step.
    dt_s = sample_period_s(raw).to_numpy(dtype=float)
    for c in WHEEL_ORDER:
        col = f"tyre_work_w_{c}"
        if col in enr:
            power_w = enr[col].to_numpy(dtype=float)
            row[f"tyre_work_kj_{c}"] = float(np.nansum(power_w * dt_s) / 1000.0)

    # Per-wheel friction-circle utilisation summary.
    for c in WHEEL_ORDER:
        col = f"friction_use_{c}"
        if col in enr:
            arr = enr[col].to_numpy()
            arr = arr[np.isfinite(arr)]
            if arr.size:
                row[f"friction_use_p95_{c}"] = float(np.percentile(arr, 95))
                row[f"friction_use_max_{c}"] = float(arr.max())

    # Per-wheel slip summaries + grip index (0..100, high=better).
    for c in WHEEL_ORDER:
        slip_ratio_col = f"wheel_{c}_slip_ratio"
        slip_frac_col = f"wheel_{c}_slip_fraction"
        tan_slip_col = f"wheel_{c}_tan_slip_angle"
        temp_end = row.get(f"tyre_temp_end_c_{c}")
        fric_p95 = row.get(f"friction_use_p95_{c}")

        slip_ratio_p95 = np.nan
        if slip_ratio_col in raw and len(raw):
            arr = np.abs(pd.to_numeric(raw[slip_ratio_col], errors="coerce"))
            arr = arr.dropna()
            if not arr.empty:
                slip_ratio_p95 = float(np.percentile(arr.to_numpy(), 95))
                row[f"slip_ratio_p95_{c}"] = slip_ratio_p95

        slip_frac_p95 = np.nan
        if slip_frac_col in raw and len(raw):
            arr = np.abs(pd.to_numeric(raw[slip_frac_col], errors="coerce"))
            arr = arr.dropna()
            if not arr.empty:
                slip_frac_p95 = float(np.percentile(arr.to_numpy(), 95))
                row[f"slip_fraction_p95_{c}"] = slip_frac_p95

        tan_slip_p95 = np.nan
        if tan_slip_col in raw and len(raw):
            arr = np.abs(pd.to_numeric(raw[tan_slip_col], errors="coerce"))
            arr = arr.dropna()
            if not arr.empty:
                tan_slip_p95 = float(np.percentile(arr.to_numpy(), 95))
                row[f"tan_slip_p95_{c}"] = tan_slip_p95

        # Grip proxy from multiple tyre stress indicators.
        risk_terms: list[float] = []
        if isinstance(fric_p95, (int, float)) and np.isfinite(fric_p95):
            risk_terms.append(min(1.0, max(0.0, (float(fric_p95) - 0.78) / 0.25)))
        if np.isfinite(slip_ratio_p95):
            risk_terms.append(min(1.0, max(0.0, (float(slip_ratio_p95) - 0.08) / 0.14)))
        if np.isfinite(slip_frac_p95):
            risk_terms.append(min(1.0, max(0.0, (float(slip_frac_p95) - 0.10) / 0.25)))
        if np.isfinite(tan_slip_p95):
            risk_terms.append(min(1.0, max(0.0, (float(tan_slip_p95) - 0.07) / 0.12)))
        if isinstance(temp_end, (int, float)) and np.isfinite(float(temp_end)):
            risk_terms.append(min(1.0, max(0.0, (float(temp_end) - 102.0) / 28.0)))

        if risk_terms:
            # weighted mean (front-load tyre-dynamics terms over temp).
            if len(risk_terms) >= 5:
                w = np.array([0.30, 0.24, 0.20, 0.16, 0.10], dtype=float)
                risk = float(np.average(np.array(risk_terms[:5]), weights=w))
            else:
                risk = float(np.mean(risk_terms))
            row[f"grip_idx_{c}"] = max(0.0, min(100.0, (1.0 - risk) * 100.0))

    # Per-wheel tyre temperature: mean over the lap + end-of-lap value.
    # Source channel is OutSim's per-wheel air temperature (`wheel_{c}_air_temp_c`).
    for c in WHEEL_ORDER:
        col = f"wheel_{c}_air_temp_c"
        if col in raw and len(raw):
            arr = pd.to_numeric(raw[col], errors="coerce").dropna()
            if not arr.empty:
                row[f"tyre_temp_mean_c_{c}"] = float(arr.mean())
                row[f"tyre_temp_max_c_{c}"] = float(arr.max())
                row[f"tyre_temp_end_c_{c}"] = float(arr.iloc[-1])

    # Per-wheel peak vertical load (proxy for kerb hits / chassis stress).
    for c in WHEEL_ORDER:
        col = f"wheel_{c}_vertical_load_n"
        if col in raw and len(raw):
            arr = pd.to_numeric(raw[col], errors="coerce").dropna()
            if not arr.empty:
                row[f"vert_load_max_n_{c}"] = float(arr.max())

    # Brake bias mean across the lap (only braking samples).
    if "brake_bias_front_real" in enr:
        bb = enr["brake_bias_front_real"].dropna()
        if not bb.empty:
            row["brake_bias_front_mean"] = float(bb.mean())

    # Aid usage (TC / ABS) from the dashboard lamps.
    for src, aid, mask in (
        ("dl_tc_active", "tc", DL_TC),
        ("dl_abs_active", "abs", DL_ABS),
    ):
        if src in enr:
            fraction, switched_off = _aid_usage(enr[src], raw, mask)
            row[f"{aid}_active_fraction"] = fraction
            row[f"{aid}_switched_off"] = switched_off

    # Steering-torque (FFB) load. The clip fraction is the share of the
    # lap at or above the reference torque, i.e. ``ffb_load_ratio >= 1``.
    # It only says something when that reference is a fixed torque for
    # the car; a lap normalised by its own peak is above 1.0 for the same
    # sliver of samples whatever the driver did, so it gets NaN.
    if "steer_torque_nm" in raw and len(raw):
        torque = pd.to_numeric(raw["steer_torque_nm"], errors="coerce")
        reference, origin = steer_torque_reference_nm(torque, lap.car)
        row["ffb_reference_nm"] = reference
        finite = torque.abs().dropna()
        if origin == "car" and not finite.empty:
            row["ffb_clip_fraction"] = float((finite >= reference).mean())
        else:
            row["ffb_clip_fraction"] = float("nan")

    # Engine / oil endpoint values (degradation / heat soak indicators).
    if "eng_temp_c" in raw and len(raw):
        row["eng_temp_max_c"] = float(raw["eng_temp_c"].max())
        row["eng_temp_end_c"] = float(raw["eng_temp_c"].iloc[-1])
    if "oil_temp_c" in raw and len(raw):
        row["oil_temp_max_c"] = float(raw["oil_temp_c"].max())
        row["oil_temp_end_c"] = float(raw["oil_temp_c"].iloc[-1])

    return row
