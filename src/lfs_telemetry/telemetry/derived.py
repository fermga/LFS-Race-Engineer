"""Physics-derived columns on top of a captured telemetry DataFrame.

This module turns the raw schema written by :mod:`lfs_telemetry.telemetry.replay`
into a richer DataFrame with derived signals useful for driver coaching:

* yaw rate vs theoretical (under/oversteer index),
* sideslip angle (β),
* longitudinal & lateral load transfer (real vs theoretical),
* friction-circle utilization per wheel,
* combined tyre work (energy proxy) per wheel,
* steering-torque (FFB) load as a ratio to a reference torque,
* the dash lights that are lit (OutGauge ``ShowLights``) decoded into
  boolean columns (TC and ABS lamps, pit limiter, shift light, oil and
  battery warnings, ...),
* control smoothness metrics (steer reversal rate, throttle/brake rate),
* per-axle real brake bias.

All inputs are read from the canonical CSV schema (see
``lfs_telemetry.telemetry.replay.SCHEMA_COLUMNS``); columns missing in older captures
are silently skipped, and so are columns that are there but empty. The
function always returns a *new* DataFrame.

Frames
------

OutSim reports acceleration and velocity in **world** axes (``accel_x``,
``accel_y``, ``vel_x``, ``vel_y``: X east, Y north). The enrichment first
rotates them by the heading into the car frame (see
:mod:`lfs_telemetry.telemetry.frames`) and every physical formula below
uses those channels:

* ``accel_long_mps2`` / ``vel_long_mps`` — positive forwards,
* ``accel_lat_mps2`` / ``vel_lat_mps`` — positive to the car's right.

Speeds
------

``speed_ms`` is the OutGauge **speedometer**: LFS derives it from wheel
rotation, so it collapses when the wheels lock and overshoots when they
spin. ``ground_speed_ms`` is the magnitude of the OutSim velocity vector,
i.e. how fast the car really moves. Every formula that means "how fast
the car travels" (neutral-steer yaw rate, tyre slip power, brake power,
the aero grip term, the coasting flag) uses the ground speed; only where
a capture has no OutSim velocity do they fall back to the speedometer.

Usage::

    from lfs_telemetry.telemetry import read_csv_dataframe, car_spec_for
    from lfs_telemetry.telemetry.derived import enrich_dataframe

    df = read_csv_dataframe("stint_lap01.csv")
    df_rich = enrich_dataframe(df, car_spec_for("FOX"))
"""

from __future__ import annotations

import re
import warnings

import numpy as np
import pandas as pd
from pandas.errors import PerformanceWarning

from .constants import GRAVITY as GRAVITY_MS2  # re-export for back-compat
from .frames import car_to_tyre, world_to_car
from .observables import CarSpec, car_spec_for
from .protocol.packets import (
    DL_ABS,
    DL_BATTERY,
    DL_FULLBEAM,
    DL_HANDBRAKE,
    DL_OILWARN,
    DL_PITSPEED,
    DL_SHIFT,
    DL_SIGNAL_L,
    DL_SIGNAL_R,
    DL_TC,
    WHEEL_ORDER,
)
from .replay import TEXT_FIELDS
from .track.loader import cached_track_geometry
from .tyre_state import MIN_LOAD_N, classify

# Name of this module as a pattern for ``warnings.filterwarnings``.
_THIS_MODULE = re.escape(__name__)

# Percentile of |steering torque| that stands for "full load" when the car
# has no reference torque of its own. High enough to sit at the top of the
# lap's working range, low enough to ignore single-sample kerb spikes.
FFB_REFERENCE_PERCENTILE: float = 99.5

# friction_use_<c> is undefined while a wheel carries less than this share
# of its static load (and never below :data:`.tyre_state.MIN_LOAD_N`): the
# ratio force/load explodes as the load goes to zero.
FRICTION_MIN_LOAD_FRACTION: float = 0.10

# understeer_index compares the yaw rate with the one the steering asks
# for; with almost no speed or almost no steering there is nothing to
# compare, and the ratio is left undefined.
UNDERSTEER_MIN_SPEED_MS: float = 5.0
UNDERSTEER_MIN_STEER_RAD: float = 0.02
# Below this yaw rate (rad/s) the car is "not turning": the index is then
# measured along the steered direction instead of along sign(yaw).
_UNDERSTEER_MIN_YAW_RADS: float = 0.02

# Smallest swing that counts as a reversal (see ``reversal_events``): half
# a degree at the road wheels, 2 % of the throttle pedal travel.
STEER_REVERSAL_GAP_RAD: float = float(np.radians(0.5))
THROTTLE_REVERSAL_GAP: float = 0.02

# Roll / pitch gradients: samples below the first threshold (m/s²) define
# the attitude at rest, samples above the second get a gradient.
_QUASI_STATIC_ACCEL_MS2: float = 1.0
_MIN_QUASI_STATIC_SAMPLES: int = 20
_GRADIENT_MIN_ACCEL_MS2: float = 2.0

# Below this horizontal speed (m/s) the direction of the velocity vector is
# not meaningful, so the sideslip angle is left undefined.
SIDESLIP_MIN_SPEED_MS: float = 2.0

_DASH_LIGHT_COLS: tuple[tuple[int, str], ...] = (
    (DL_SHIFT, "dl_shift_light"),
    (DL_HANDBRAKE, "dl_handbrake"),
    (DL_PITSPEED, "dl_pit_limiter"),
    (DL_TC, "dl_tc_active"),
    (DL_OILWARN, "dl_oil_warn"),
    (DL_BATTERY, "dl_battery_warn"),
    (DL_ABS, "dl_abs_active"),
    (DL_FULLBEAM, "dl_fullbeam"),
    (DL_SIGNAL_L, "dl_signal_l"),
    (DL_SIGNAL_R, "dl_signal_r"),
)


def enrich_dataframe(
    df: pd.DataFrame,
    spec: CarSpec | None = None,
    *,
    smoothness_window_s: float = 1.0,
    ffb_max_torque_nm: float | None = None,
) -> pd.DataFrame:
    """Return ``df`` with all derived columns appended.

    Parameters
    ----------
    df:
        Telemetry DataFrame in the canonical schema.
    spec:
        Car spec; if ``None`` it is resolved from the ``car`` column.
    smoothness_window_s:
        Rolling window for steering reversal / input rate metrics.
    ffb_max_torque_nm:
        Reference torque (N·m at the front wheels) for ``ffb_load_ratio``.
        Leave it as ``None`` to use the car's ``steer_torque_ref_nm`` or,
        failing that, this frame's own peak torque; see
        :func:`steer_torque_reference_nm`.

    A table without rows comes back as it is: there is nothing to derive
    from. Cells of numeric columns that are not numbers (see
    :func:`coerce_numeric_columns`) are treated as missing samples.

    A column without a single value counts as a column the table does not
    have: the channels derived from it are left out of the result instead
    of being computed from nothing. That is the case of every per-wheel,
    input and distance column of a capture made with LFS's basic 64-byte
    OutSim packet.
    """
    if not len(df):
        return df.copy()
    df = coerce_numeric_columns(df)
    # A column without a single value is a channel the capture does not
    # have (LFS's basic OutSim packet carries no wheel data, no inputs and
    # no lap distance; the columns are written empty). Nothing is derived
    # from it: the channels that need it are absent from the result, not
    # filled with zeros. The empty columns themselves stay where they were.
    empty = [column for column in df.columns if not df[column].notna().any()]
    # Shallow copy: we only ADD columns below, never mutate existing ones,
    # so we don't need a full deep copy of the raw blocks.
    out = df.drop(columns=empty) if empty else df.copy(deep=False)
    if spec is None:
        car = _first_str(df, "car") or ""
        spec = car_spec_for(car)

    # The helpers below append ~80 derived columns one at a time. Pandas
    # emits ``PerformanceWarning: DataFrame is highly fragmented`` for
    # each insertion past its block-manager threshold; the result is
    # defragmented with a single copy at the end, which is the remediation
    # pandas itself recommends.
    _silence_fragmentation_warning()
    _add_ground_speed(out)
    _add_car_frame(out)
    _add_sideslip(out)
    _add_chassis_dynamics(out, spec)
    _add_load_transfer(out, spec)
    _add_tyre_forces(out)
    _add_friction_circle(out, spec)
    _add_tyre_work(out)
    _add_brake_bias(out)
    _add_damper_velocities(out)
    _add_dash_lights(out)
    _add_ffb(out, spec, ffb_max_torque_nm)
    _add_smoothness(out, smoothness_window_s)
    _add_gear_lfs(out)
    _add_combined_channels(out, spec, smoothness_window_s)
    _add_track_geometry(out)
    if empty:
        derived = [column for column in out.columns if column not in df.columns]
        return pd.concat([df, out[derived]], axis=1)
    return out.copy()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _silence_fragmentation_warning() -> None:
    """Tell pandas not to warn about the column-by-column inserts of this module.

    The filter is registered for this module only and left in place. It is
    not a ``warnings.catch_warnings()`` block around the enrichment: that
    context manager saves and restores the process-wide filter list, which
    is not safe when two laps are enriched at once on worker threads (one
    thread restores the list while the other still relies on it).
    Registering the same filter again is a no-op.
    """
    warnings.filterwarnings("ignore", category=PerformanceWarning, module=_THIS_MODULE)


#: Columns that hold text, in a capture file and in the enriched table.
#: Every other column is a number.
TEXT_COLUMNS: frozenset[str] = frozenset({*TEXT_FIELDS, "gear_label", "segment_kind"})


def coerce_numeric_columns(df: pd.DataFrame) -> pd.DataFrame:
    """``df`` with every numeric column really numeric.

    A capture that was killed while it was being written ends in half a
    row (``-`` or ``1e`` where a number was on its way), and two captures
    glued together repeat the header in the middle. pandas then reads the
    whole column as text and the first sum on it fails. Here such cells
    become NaN, i.e. missing samples. The known text columns
    (:data:`TEXT_COLUMNS`) are left alone, and so is a column in which
    nothing is a number (text we do not know about).

    Returns ``df`` itself when there is nothing to fix, a shallow copy
    with the repaired columns otherwise.
    """
    suspects = [
        column
        for column in df.columns
        if column not in TEXT_COLUMNS
        and not pd.api.types.is_numeric_dtype(df[column])
        and not pd.api.types.is_bool_dtype(df[column])
    ]
    out = df
    for column in suspects:
        numbers = pd.to_numeric(df[column], errors="coerce")
        if numbers.notna().any() or not df[column].notna().any():
            if out is df:
                out = df.copy(deep=False)
            out[column] = numbers
    return out


def _first_str(df: pd.DataFrame, col: str) -> str | None:
    if col not in df.columns or df.empty:
        return None
    s = df[col].dropna()
    if s.empty:
        return None
    return str(s.iloc[0])


def _has(df: pd.DataFrame, *cols: str) -> bool:
    return all(c in df.columns for c in cols)


def _safe_div(num: pd.Series, den: pd.Series) -> pd.Series:
    out = num / den.where(den.abs() > 1e-9, np.nan)
    return out.replace([np.inf, -np.inf], np.nan)


#: Sample period assumed when a table says nothing about time (LFS sends
#: OutSim at 100 Hz at most).
DEFAULT_SAMPLE_PERIOD_S: float = 0.01


#: A step this many times the typical one, or longer, is a hole in the
#: recording and not a slow sample.
HOLE_STEPS: float = 10.0


def sample_period_s(df: pd.DataFrame, *, cap_holes: bool = False) -> pd.Series:
    """Time step of every sample, in seconds: the project's one estimator.

    ``time_ms[i] - time_ms[i - 1]`` for each row. A row that has no usable
    step of its own (the first one, a repeated or missing time stamp)
    gets the typical step of the table, the median of the usable ones, so
    the result is always positive and can be divided by or summed.
    Derivatives (damper and steering speeds) and per-lap integrals (tyre
    work) both use it.

    ``cap_holes`` is for adding up how long something lasted: a hole in
    the recording (:data:`HOLE_STEPS`) then counts as one typical step,
    since nobody knows what the car did in it.
    """
    if "time_ms" not in df.columns:
        return pd.Series(np.full(len(df), DEFAULT_SAMPLE_PERIOD_S), index=df.index)
    stamps = pd.to_numeric(df["time_ms"], errors="coerce")
    dt = stamps.diff() / 1000.0
    usable = dt[dt > 0]
    typical = float(usable.median()) if not usable.empty else DEFAULT_SAMPLE_PERIOD_S
    kept = dt > 0
    if cap_holes:
        kept &= dt < HOLE_STEPS * typical
    return dt.where(kept, typical)


def _rate(values: pd.Series, dt: pd.Series) -> pd.Series:
    """Time derivative of a channel, sample to sample.

    The first sample has no predecessor and gets 0. Where the channel has
    no value, at that sample or at the one before, the rate is unknown:
    NaN. (Filling those with 0 would report "not moving" for data that is
    simply not there.)
    """
    signal = pd.to_numeric(values, errors="coerce").astype(float)
    step = signal.diff()
    if len(step) and pd.notna(signal.iloc[0]):
        step.iloc[0] = 0.0
    return step / dt


def _num(df: pd.DataFrame, col: str) -> np.ndarray:
    """Column as a float array (non-numeric cells become NaN)."""
    return pd.to_numeric(df[col], errors="coerce").to_numpy(dtype=float)


# ---------------------------------------------------------------------------
# Car frame: world-frame OutSim vectors rotated by the heading
# ---------------------------------------------------------------------------


def _add_car_frame(df: pd.DataFrame) -> None:
    """Add the car-frame acceleration, velocity and rotation-rate channels.

    OutSim ``Accel`` and ``Vel`` are world-frame vectors, so ``accel_x``
    is *not* the longitudinal acceleration: it is the component along the
    map's X axis. Rotating by the heading gives

    * ``accel_long_mps2`` / ``vel_long_mps`` — along the nose (+ forwards),
    * ``accel_lat_mps2`` / ``vel_lat_mps`` — across the car (+ to the right).

    ``AngVel`` is a world-frame vector too (on a real lap ``ang_vel_x``
    has a correlation of 0.15 with the pitch rate, the rotated component
    0.9995). Its components along the nose and across the car are

    * ``roll_rate_rads`` — about the car's longitudinal axis (+ = right
      side going down, the sense in which ``roll`` grows),
    * ``pitch_rate_rads`` — about its lateral axis (+ = nose going up,
      the sense in which ``pitch`` grows).

    The vertical component, ``ang_vel_z``, is the yaw rate as it is.

    Rows without a heading come out as NaN; without a ``heading`` column
    nothing is added and the channels that depend on these are skipped.
    """
    if "heading" not in df.columns:
        return
    heading = _num(df, "heading")
    if _has(df, "accel_x", "accel_y"):
        a_long, a_lat = world_to_car(_num(df, "accel_x"), _num(df, "accel_y"), heading)
        df["accel_long_mps2"] = a_long
        df["accel_lat_mps2"] = a_lat
    if _has(df, "vel_x", "vel_y"):
        v_long, v_lat = world_to_car(_num(df, "vel_x"), _num(df, "vel_y"), heading)
        df["vel_long_mps"] = v_long
        df["vel_lat_mps"] = v_lat
    if _has(df, "ang_vel_x", "ang_vel_y"):
        roll_rate, pitch_rate = world_to_car(_num(df, "ang_vel_x"), _num(df, "ang_vel_y"), heading)
        df["roll_rate_rads"] = roll_rate
        df["pitch_rate_rads"] = pitch_rate


def _add_ground_speed(df: pd.DataFrame) -> None:
    """Add ``ground_speed_ms``: the magnitude of the OutSim velocity vector.

    This is the speed of the car over the ground (the vertical component
    is included, so it is the speed along the road on a gradient). It
    needs no heading. ``speed_ms`` stays what LFS shows on the
    speedometer, which follows the wheels rather than the car.
    """
    speed = ground_speed_ms(df)
    if speed is not None:
        df["ground_speed_ms"] = speed


def ground_speed_ms(df: pd.DataFrame) -> np.ndarray | None:
    """Speed of the car over the ground, from the OutSim velocity vector.

    One value per row (NaN where the velocity is missing); ``None`` when
    the table has no OutSim velocity at all. This is the definition of the
    ``ground_speed_ms`` channel, usable on a raw table as well.
    """
    if not _has(df, "vel_x", "vel_y"):
        return None
    squared = _num(df, "vel_x") ** 2 + _num(df, "vel_y") ** 2
    if "vel_z" in df.columns:
        vz = _num(df, "vel_z")
        squared = squared + np.where(np.isfinite(vz), vz, 0.0) ** 2
    return np.sqrt(squared)


def _physical_speed(df: pd.DataFrame) -> pd.Series | None:
    """Speed to use where a formula means "how fast the car travels".

    ``ground_speed_ms`` wherever OutSim provided a velocity; the
    speedometer (``speed_ms``) only fills the rows, or the captures, that
    have none. ``None`` when the frame has neither.
    """
    ground = df["ground_speed_ms"].astype(float) if "ground_speed_ms" in df.columns else None
    speedo = (
        pd.to_numeric(df["speed_ms"], errors="coerce").astype(float)
        if "speed_ms" in df.columns
        else None
    )
    if ground is None:
        return speedo
    if speedo is None:
        return ground
    return ground.where(ground.notna(), speedo)


# ---------------------------------------------------------------------------
# Chassis dynamics: yaw, beta, oversteer/understeer index
# ---------------------------------------------------------------------------


def _add_chassis_dynamics(df: pd.DataFrame, spec: CarSpec) -> None:
    speed = _physical_speed(df)
    if speed is None or "ang_vel_z" not in df.columns:
        return
    yaw = df["ang_vel_z"]
    df["yaw_rate_rads"] = yaw

    # Theoretical neutral-steer yaw rate from steered angle and wheelbase.
    if _has(df, "input_steer") and spec.wheelbase_m > 0:
        # input_steer is the steer angle of the road wheels (rad, + left).
        # A car without understeer or oversteer yaws at ω_th = v·tan(δ)/L.
        delta = _num(df, "input_steer")
        yaw_th = speed.to_numpy(dtype=float) * np.tan(delta) / spec.wheelbase_m
        df["yaw_rate_theoretical_rads"] = yaw_th
        df["understeer_index"] = understeer_index(
            _num(df, "ang_vel_z"), yaw_th, speed.to_numpy(dtype=float), delta
        )


def understeer_index(
    yaw_rate: np.ndarray,
    yaw_rate_neutral: np.ndarray,
    speed_ms: np.ndarray,
    steer_rad: np.ndarray,
) -> np.ndarray:
    """Share of the neutral-steer yaw rate that the car does not deliver.

    ::

        index = d · (yaw_neutral − yaw) / |yaw_neutral|

    where ``yaw_neutral = v·tan(steer)/wheelbase`` and ``d`` is ``+1`` or
    ``−1``, the direction the car is actually turning (the sign of the
    measured yaw rate; the steered direction while the car is barely
    rotating). Measuring along the real turn direction makes the index
    the same for a manoeuvre and its mirror image:

    * ``0``            neutral: the car yaws exactly as the steering asks;
    * ``0 … +1``       understeer (``+1`` = not rotating at all);
    * ``< 0``          oversteer: it yaws more than the steering asks;
    * ``< −1``         it yaws *against* the steering (opposite lock).

    The ratio is undefined where there is nothing to compare with, so it
    is NaN below :data:`UNDERSTEER_MIN_SPEED_MS` and with less steering
    than :data:`UNDERSTEER_MIN_STEER_RAD`.
    """
    yaw = np.asarray(yaw_rate, dtype=float)
    neutral = np.asarray(yaw_rate_neutral, dtype=float)
    speed = np.asarray(speed_ms, dtype=float)
    steer = np.asarray(steer_rad, dtype=float)
    turning = np.abs(yaw) >= _UNDERSTEER_MIN_YAW_RADS
    direction = np.where(turning, np.sign(yaw), np.sign(neutral))
    valid = (
        (speed >= UNDERSTEER_MIN_SPEED_MS)
        & (np.abs(steer) >= UNDERSTEER_MIN_STEER_RAD)
        & (np.abs(neutral) > 0)
        & np.isfinite(yaw)
    )
    index = np.full(yaw.shape, np.nan)
    np.divide(direction * (neutral - yaw), np.abs(neutral), out=index, where=valid)
    return index


def _add_sideslip(df: pd.DataFrame) -> None:
    """Add the body sideslip angle ``beta_rad`` / ``beta_deg``.

    β is the angle between where the car points and where it is going:
    ``atan2(vel_lat, vel_long)`` with the car-frame velocity. With the
    lateral axis positive to the right, **β is positive when the car
    travels towards its right**, i.e. the nose points to the left of the
    direction of travel (the attitude of a car rotating into a left-hand
    corner), and negative in the mirrored case. A few degrees are normal
    at the limit; a spin sweeps through ±180°.

    The angle of a vector that is almost zero is noise, so samples slower
    than :data:`SIDESLIP_MIN_SPEED_MS` are NaN.
    """
    if not _has(df, "vel_long_mps", "vel_lat_mps"):
        return
    v_long = df["vel_long_mps"].to_numpy(dtype=float)
    v_lat = df["vel_lat_mps"].to_numpy(dtype=float)
    beta = np.arctan2(v_lat, v_long)
    moving = np.hypot(v_long, v_lat) >= SIDESLIP_MIN_SPEED_MS
    beta = np.where(moving, beta, np.nan)
    df["beta_rad"] = beta
    df["beta_deg"] = np.degrees(beta)


# ---------------------------------------------------------------------------
# Load transfer: real vs theoretical
# ---------------------------------------------------------------------------


def _add_load_transfer(df: pd.DataFrame, spec: CarSpec) -> None:
    """Add the load-transfer channels, measured and rigid-body estimate.

    Both members of each pair are the same quantity with the same sign,
    so they can be drawn on one axis:

    ``transfer_long_n_*``
        Load moved from the front axle to the rear axle, in newtons:
        positive under acceleration, negative under braking.
        *theoretical* = ``m·a_long·h/L``; *real* = ``weight_dist_front ·
        total − front``, i.e. how far the front axle is from its static
        share of the load the four wheels carry right now.

    ``transfer_lat_n_*``
        Load moved from the right wheels to the left wheels: positive in
        a right-hand corner (``a_lat`` > 0), negative in a left-hander.
        *theoretical* = ``m·a_lat·h/track`` (average track); *real* =
        ``(left − right) / 2``.

    The real channels still carry what the rigid-body formula leaves out
    (aero balance, banking, kerbs, a static left/right offset); that
    difference is what the overlay is for.
    """
    L = spec.wheelbase_m
    h = spec.cg_height_m
    m = spec.mass_kg
    track_avg = 0.5 * (spec.track_front_m + spec.track_rear_m)
    # The rigid-body estimates need the acceleration along and across the
    # car, not along the world axes OutSim reports.
    if _has(df, "accel_long_mps2", "accel_lat_mps2"):
        if L > 0:
            df["transfer_long_n_theoretical"] = m * df["accel_long_mps2"] * h / L
        if track_avg > 0:
            df["transfer_lat_n_theoretical"] = m * df["accel_lat_mps2"] * h / track_avg

    cols = [f"wheel_{c}_vertical_load_n" for c in WHEEL_ORDER]
    if not _has(df, *cols):
        return
    fl = df["wheel_FL_vertical_load_n"]
    fr = df["wheel_FR_vertical_load_n"]
    rl = df["wheel_RL_vertical_load_n"]
    rr = df["wheel_RR_vertical_load_n"]
    front = fl + fr
    rear = rl + rr
    total = front + rear
    df["load_total_n"] = total
    df["load_front_frac"] = _safe_div(front, total)
    df["load_left_frac"] = _safe_div(fl + rl, total)
    df["load_diag_fl_rr_frac"] = _safe_div(fl + rr, total)
    df["transfer_long_n_real"] = spec.weight_dist_front * total - front
    df["transfer_lat_n_real"] = 0.5 * ((fl + rl) - (fr + rr))


# ---------------------------------------------------------------------------
# Tyre-frame forces
# ---------------------------------------------------------------------------


def _add_tyre_forces(df: pd.DataFrame) -> None:
    """Add each wheel's force along and across the tyre.

    OutSim gives ``XForce`` / ``YForce`` per wheel in **car** axes (right
    / forward). On a steered wheel those are not the tyre's lateral and
    longitudinal forces: at 15° of steer a quarter of the cornering force
    shows up in Y and looks like braking. Rotating by the wheel's own
    steer angle gives

    * ``wheel_<c>_tyre_long_force_n`` — along the rolling direction
      (+ = driving, − = braking),
    * ``wheel_<c>_tyre_lat_force_n`` — across the tyre (+ = to its right),

    which is what brake bias, brake power, friction use and tyre work
    are computed from. A wheel without a ``steer_rad`` column is taken as
    not steered.
    """
    for c in WHEEL_ORDER:
        x_col = f"wheel_{c}_x_force_n"
        y_col = f"wheel_{c}_y_force_n"
        if not _has(df, x_col, y_col):
            continue
        steer_col = f"wheel_{c}_steer_rad"
        steer = _num(df, steer_col) if steer_col in df.columns else 0.0
        f_long, f_lat = car_to_tyre(_num(df, x_col), _num(df, y_col), steer)
        df[f"wheel_{c}_tyre_long_force_n"] = f_long
        df[f"wheel_{c}_tyre_lat_force_n"] = f_lat


# ---------------------------------------------------------------------------
# Friction circle utilization
# ---------------------------------------------------------------------------


def _add_friction_circle(df: pd.DataFrame, spec: CarSpec) -> None:
    """Add ``friction_use_<c>``: the share of a tyre's friction ellipse in use.

    For each wheel::

        friction_use = sqrt( (F_long / (mu_long · Fz))² + (F_lat / (mu_lat · Fz))² )

    * ``F_long`` / ``F_lat`` are the forces along and across the tyre
      (``wheel_<c>_tyre_long_force_n`` / ``..._tyre_lat_force_n``).
    * ``Fz`` is the wheel's measured vertical load. It already contains
      the load transfer and the aerodynamic downforce.
    * ``mu_long`` / ``mu_lat`` are the car's *tyre* coefficients
      (``CarSpec.mu_long`` / ``mu_lat``), constants. The speed-dependent
      ``CarSpec.mu_lat_at`` is not used here: it is a whole-car model that
      expresses downforce as extra grip per unit of weight, and applying
      it to a load that already includes the downforce would count the
      aero twice (a BF1 tyre at its limit at 80 m/s would read 0.5).

    1.0 means the tyre is on the ellipse the car spec describes; values
    above 1 mean it delivered more than the spec's coefficients (they are
    conservative defaults) or that the load changed faster than the force.

    The ratio is meaningless for a wheel that carries almost nothing, so
    it is NaN while the wheel is off the ground or its load is below
    :data:`FRICTION_MIN_LOAD_FRACTION` of that wheel's static load.
    """
    static_loads = spec.static_corner_loads_n()
    mu_long = spec.mu_long
    mu_lat = spec.mu_lat
    if not (mu_long > 0 and mu_lat > 0):
        return
    for c in WHEEL_ORDER:
        fz_col = f"wheel_{c}_vertical_load_n"
        f_long_col = f"wheel_{c}_tyre_long_force_n"
        f_lat_col = f"wheel_{c}_tyre_lat_force_n"
        if not _has(df, fz_col, f_long_col, f_lat_col):
            continue
        fz = df[fz_col].astype(float)
        min_load = max(FRICTION_MIN_LOAD_FRACTION * static_loads[c], MIN_LOAD_N)
        loaded = fz >= min_load
        touching_col = f"wheel_{c}_touching"
        if touching_col in df.columns:
            touching = pd.to_numeric(df[touching_col], errors="coerce")
            loaded &= ~(touching == 0)
        fz_safe = fz.where(loaded, np.nan)
        long_share = df[f_long_col].astype(float) / (mu_long * fz_safe)
        lat_share = df[f_lat_col].astype(float) / (mu_lat * fz_safe)
        df[f"friction_use_{c}"] = np.sqrt(long_share**2 + lat_share**2)


# ---------------------------------------------------------------------------
# Tyre work / energy proxy per wheel (W → integrated J via dt elsewhere)
# ---------------------------------------------------------------------------


def _add_tyre_work(df: pd.DataFrame) -> None:
    v = _physical_speed(df)
    if v is None:
        return
    for c in WHEEL_ORDER:
        sa_col = f"wheel_{c}_tan_slip_angle"
        sr_col = f"wheel_{c}_slip_ratio"
        f_long_col = f"wheel_{c}_tyre_long_force_n"
        f_lat_col = f"wheel_{c}_tyre_lat_force_n"
        if not _has(df, sa_col, sr_col, f_long_col, f_lat_col):
            continue
        # Slip velocities (approx): v_slip_lat ≈ v · tan(slip_angle);
        # v_slip_long ≈ v · slip_ratio (in driven/braked wheel approximation).
        v_slip_lat = v * df[sa_col]
        v_slip_long = v * df[sr_col]
        # Power dissipated [W]: |F · v_slip|.
        df[f"tyre_work_w_{c}"] = (
            df[f_lat_col].abs() * v_slip_lat.abs() + df[f_long_col].abs() * v_slip_long.abs()
        )


# ---------------------------------------------------------------------------
# Real brake bias
# ---------------------------------------------------------------------------


def _add_brake_bias(df: pd.DataFrame) -> None:
    # Braking force = the tyres' own longitudinal force. On a steered wheel
    # the car-frame Y force also contains F_lat·sin(steer), which is
    # cornering, not braking.
    cols = [f"wheel_{c}_tyre_long_force_n" for c in WHEEL_ORDER]
    if not _has(df, *cols, "brake"):
        return
    front_brake = -(df["wheel_FL_tyre_long_force_n"] + df["wheel_FR_tyre_long_force_n"])
    rear_brake = -(df["wheel_RL_tyre_long_force_n"] + df["wheel_RR_tyre_long_force_n"])
    total = (front_brake + rear_brake).where(df["brake"] > 0.05, np.nan)
    df["brake_bias_front_real"] = _safe_div(front_brake, total)


# ---------------------------------------------------------------------------
# Damper (suspension) velocities
# ---------------------------------------------------------------------------


def _add_damper_velocities(df: pd.DataFrame) -> None:
    """Add ``wheel_<c>_susp_speed_mps`` per wheel.

    Computed as the time derivative of ``susp_deflect_m`` with a sign
    convention matching race-engineer practice:

    * positive  → bump (compression, deflection increasing)
    * negative  → rebound (extension, deflection decreasing)

    The first sample is set to 0 m/s (no previous frame); a sample
    whose deflection, or the one before it, is missing has no speed
    (NaN, not zero). Sample-to-sample noise is left untouched here;
    downstream histograms can bin it as-is, exactly like MoTeC's
    damper-velocity histogram.
    """
    dt = sample_period_s(df)
    for c in WHEEL_ORDER:
        col = f"wheel_{c}_susp_deflect_m"
        if col not in df.columns:
            continue
        df[f"wheel_{c}_susp_speed_mps"] = _rate(df[col], dt)


# ---------------------------------------------------------------------------
# Dash light decode
# ---------------------------------------------------------------------------


def _add_dash_lights(df: pd.DataFrame) -> None:
    """Decode the dashboard lamps that are lit into the ``dl_*`` booleans.

    OutGauge sends two bit masks with the same ``DL_x`` layout:
    ``DashLights`` lists the lamps this car's dashboard *has*, and
    ``ShowLights`` the ones that are *on* right now. Only the second one
    says anything about the lap, so that is the one decoded here (the
    first is constant for a car).

    Two of the lamps do not mean what their column name suggests: LFS
    lights the TC and ABS lamps while the aid intervenes **and** keeps
    them lit when the aid is switched off ("TC active or switched off").

    Captures without ``show_lights`` values get no ``dl_*`` columns.
    """
    if "show_lights" not in df.columns:
        return
    lit = pd.to_numeric(df["show_lights"], errors="coerce")
    if lit.isna().all():
        return
    bits = lit.fillna(0).astype("int64")
    for mask, name in _DASH_LIGHT_COLS:
        df[name] = (bits & mask).astype(bool)


# ---------------------------------------------------------------------------
# Force-feedback load
# ---------------------------------------------------------------------------


def steer_torque_reference_nm(
    torque_nm: pd.Series | np.ndarray,
    spec: CarSpec | None = None,
    override_nm: float | None = None,
) -> tuple[float, str]:
    """Reference torque that ``ffb_load_ratio`` divides by, and its origin.

    OutSim ``SteerTorque`` is the torque on the **front wheels** about
    their steering axes. LFS scales it into force feedback, but it is not
    the torque at the steering column: a road car reaches 100-300 N·m.
    No fixed number fits every car, so the reference is, in this order:

    1. ``override_nm`` when given (origin ``"argument"``);
    2. the car's ``steer_torque_ref_nm`` (origin ``"car"``);
    3. the :data:`FFB_REFERENCE_PERCENTILE` percentile of ``|torque|``
       over the samples passed in, normally one lap (origin ``"lap"``).

    With a reference of the first two kinds a ratio of 1.0 is a fixed
    physical torque and laps can be compared; with the third 1.0 only
    means "about the highest torque of this lap". Returns ``(nan,
    "none")`` when there is no usable torque.
    """
    if override_nm is not None and np.isfinite(override_nm) and override_nm > 0:
        return float(override_nm), "argument"
    car_ref = spec.steer_torque_ref_nm if spec is not None else None
    if car_ref is not None and np.isfinite(car_ref) and car_ref > 0:
        return float(car_ref), "car"
    magnitude = np.abs(pd.to_numeric(pd.Series(torque_nm), errors="coerce").to_numpy(dtype=float))
    magnitude = magnitude[np.isfinite(magnitude)]
    if magnitude.size:
        lap_ref = float(np.percentile(magnitude, FFB_REFERENCE_PERCENTILE))
        if lap_ref > 0:
            return lap_ref, "lap"
    return float("nan"), "none"


def _add_ffb(df: pd.DataFrame, spec: CarSpec, override_nm: float | None) -> None:
    """Add ``ffb_load_ratio`` = ``|steer_torque_nm|`` / reference torque.

    A plain ratio, not a percentage and not clipped: it stays between 0
    and about 1, with kerb strikes and impacts reaching above 1. See
    :func:`steer_torque_reference_nm` for what 1.0 stands for.
    """
    if "steer_torque_nm" not in df.columns:
        return
    torque = pd.to_numeric(df["steer_torque_nm"], errors="coerce")
    reference, _origin = steer_torque_reference_nm(torque, spec, override_nm)
    df["ffb_load_ratio"] = torque.abs() / reference


# ---------------------------------------------------------------------------
# Control smoothness
# ---------------------------------------------------------------------------


def reversal_events(signal: np.ndarray | pd.Series, gap: float) -> np.ndarray:
    """Mark the samples at which ``signal`` reverses direction.

    A reversal is a turning point after which the signal moves back by at
    least ``gap`` (and had moved at least ``gap`` towards it): the usual
    gap-based definition of steering reversals. Wiggles smaller than
    ``gap`` are ignored, a signal that keeps going the same way (however
    many times it pauses) has none, and a sine wave of amplitude above
    ``gap / 2`` has two per period. The event is placed on the turning
    point itself. NaN samples are skipped.

    Returns a boolean array of the same length as ``signal``.
    """
    values = np.asarray(signal, dtype=float)
    events = np.zeros(values.shape, dtype=bool)
    finite_idx = np.flatnonzero(np.isfinite(values))
    if finite_idx.size < 3 or not gap > 0:
        return events
    x = values[finite_idx]
    # Keep only the turning points (plus both ends): between two of them
    # the signal is monotonic, so nothing else can start or end a swing.
    steps = np.diff(x)
    moving = np.flatnonzero(steps != 0)
    if moving.size == 0:
        return events
    direction = np.sign(steps[moving])
    turns = moving[1:][direction[1:] != direction[:-1]]
    knots = np.concatenate(([0], turns, [x.size - 1]))

    state = 0  # 0 = no swing of `gap` seen yet, +1 = rising, -1 = falling
    low = high = extreme = float(x[0])
    low_at = high_at = extreme_at = 0
    for k in knots[1:]:
        v = float(x[k])
        if state == 0:
            if v > high:
                high, high_at = v, int(k)
            if v < low:
                low, low_at = v, int(k)
            if high - low >= gap:
                state = 1 if high_at > low_at else -1
                extreme, extreme_at = (high, high_at) if state == 1 else (low, low_at)
        elif state == 1:
            if v >= extreme:
                extreme, extreme_at = v, int(k)
            elif extreme - v >= gap:
                events[finite_idx[extreme_at]] = True
                state, extreme, extreme_at = -1, v, int(k)
        else:
            if v <= extreme:
                extreme, extreme_at = v, int(k)
            elif v - extreme >= gap:
                events[finite_idx[extreme_at]] = True
                state, extreme, extreme_at = 1, v, int(k)
    return events


def _reversal_rate_hz(df: pd.DataFrame, col: str, gap: float, window_s: float) -> pd.Series:
    """Reversals of ``df[col]`` per second over the trailing ``window_s``."""
    signal = _num(df, col)
    events = pd.Series(reversal_events(signal, gap).astype(float), index=df.index)
    dt = sample_period_s(df).to_numpy(dtype=float)
    step = float(np.median(dt)) if dt.size else DEFAULT_SAMPLE_PERIOD_S
    win = max(round(window_s / max(step, 1e-3)), 1)
    rate = events.rolling(win, min_periods=1).sum() / window_s
    return rate.where(np.isfinite(signal))


def _add_smoothness(df: pd.DataFrame, window_s: float) -> None:
    dt = sample_period_s(df)
    if "input_steer" in df.columns:
        df["steer_rate_rads"] = _rate(df["input_steer"], dt)
        df["steer_reversal_rate_hz"] = _reversal_rate_hz(
            df, "input_steer", STEER_REVERSAL_GAP_RAD, window_s
        )
    for col in ("throttle", "brake"):
        if col in df.columns:
            df[f"{col}_rate_per_s"] = _rate(df[col], dt)
    # trail braking: throttle and brake both > 0.05 at the same time.
    if _has(df, "throttle", "brake"):
        df["overlap_brake_throttle"] = (df["throttle"] > 0.05) & (df["brake"] > 0.05)


# ---------------------------------------------------------------------------
# Canonical LFS gear
# ---------------------------------------------------------------------------


def _add_gear_lfs(df: pd.DataFrame) -> None:
    """Translate raw OutGauge gear byte to canonical LFS numbering.

    OutGauge: 0 = Reverse, 1 = Neutral, 2 = 1st, 3 = 2nd, ...
    Canonical (LFS dashboard): -1 = R, 0 = N, 1 = 1st, 2 = 2nd, ...
    """
    if "gear" not in df.columns:
        return
    raw = pd.to_numeric(df["gear"], errors="coerce")
    df["gear_lfs"] = (raw - 1).astype("Int64")
    # Vectorized label: avoids the per-row Python lambda that was the
    # single hottest line in enrich_dataframe on long stints.
    raw_arr = raw.to_numpy(dtype=float)
    out = np.empty(raw_arr.shape, dtype=object)
    nan_mask = np.isnan(raw_arr)
    out[nan_mask] = ""
    valid = ~nan_mask
    iv = raw_arr[valid].astype(int)
    labels = np.where(
        iv == 0,
        "R",
        np.where(iv == 1, "N", (iv - 1).astype(str)),
    )
    out[valid] = labels
    df["gear_label"] = pd.array(out, dtype="string")


# ---------------------------------------------------------------------------
# Combined / synergy channels — leverage multiple raw inputs to expose
# information useful for both drivers and engineers that is not directly
# in any single LFS packet.
# ---------------------------------------------------------------------------


def _add_combined_channels(
    df: pd.DataFrame,
    spec: CarSpec,
    smoothness_window_s: float,
) -> None:
    """Derive measures from several channels when their inputs are present.

    * ``g_total_g`` is the magnitude of horizontal acceleration in g,
      ``hypot(accel_x, accel_y) / g``. Rotating the horizontal axes
      preserves the magnitude, so the heading is unnecessary. The value
      alone cannot tell how close the tyres are to their grip limit.
    * ``susp_compression_front_avg_m`` and ``susp_compression_rear_avg_m``
      average the two suspension deflections on each axle. Their difference
      ``rake_compression_m`` is front minus rear, in metres. The suspension
      geometry and static offsets matter when interpreting this as pitch.
    * ``slip_angle_balance_rad`` subtracts the rear axle's mean absolute
      slip-angle tangent from the front axle's. A positive result indicates
      more front slip. The difference approximates an angle in radians
      only at small slip angles. Compare it with the yaw-rate-based
      ``understeer_index``.
    * ``wheel_<c>_lockup``, ``wheel_<c>_wheelspin``, ``wheel_<c>_sliding``
      — booleans: the tyre is past its limit, and which way. Locked: the
      wheel turns slower than the road. Spinning: a driven wheel turns
      faster. Sliding: it moves sideways. The definition is the one of the
      overlay's grip panel (:mod:`lfs_telemetry.telemetry.tyre_state`):
      the whole contact patch slides (LFS's slip fraction) and the slip is
      half as much again as the slip of the tyre's peak.
    * ``brake_power_w`` estimates ``max(0, −ΣF_long) × speed`` above 5 %
      brake input and is zero otherwise. The net tyre force does not
      isolate the energy dissipated at the discs or measure pad wear.
    * ``throttle_reversal_rate_hz`` — the counterpart of
      ``steer_reversal_rate_hz`` for the throttle pedal, counted with the
      same :func:`reversal_events` definition: pedal-tap detector.
    * ``coasting`` — ``throttle < 0.05 ∧ brake < 0.05 ∧ ground speed > 3 m/s``.
      This uses separate thresholds from the lap summary’s pedal-time metric.
    * ``trail_brake_intensity`` — ``brake · |input_steer|``. A nonzero
      value indicates braking and steering overlap, even outside corner entry.
    * ``chassis_roll_per_lat_g_rad_per_g`` — roll gradient: how far the
      body rolls on its suspension per g of lateral acceleration (NaN at
      low lat. g). Direct probe for ARB / spring choice.
    * ``chassis_pitch_per_long_g_rad_per_g`` — pitch gradient: brake dive
      / power squat per g of longitudinal acceleration (NaN at low
      long. g).

    The last two use the roll and pitch of the body **relative to the
    road**, from the four suspension deflections; see
    :func:`_add_chassis_gradients`.
    """
    g = spec.g

    # --- g_total: friction-circle magnitude --------------------------
    if _has(df, "accel_x", "accel_y"):
        ax = df["accel_x"].astype(float)
        ay = df["accel_y"].astype(float)
        df["g_total_g"] = np.hypot(ax, ay) / g

    # --- Axle-level susp. compression & rake -------------------------
    susp_cols = [f"wheel_{c}_susp_deflect_m" for c in WHEEL_ORDER]
    if _has(df, *susp_cols):
        fl = df["wheel_FL_susp_deflect_m"].astype(float)
        fr = df["wheel_FR_susp_deflect_m"].astype(float)
        rl = df["wheel_RL_susp_deflect_m"].astype(float)
        rr = df["wheel_RR_susp_deflect_m"].astype(float)
        front_avg = 0.5 * (fl + fr)
        rear_avg = 0.5 * (rl + rr)
        df["susp_compression_front_avg_m"] = front_avg
        df["susp_compression_rear_avg_m"] = rear_avg
        # Positive ``rake_compression_m`` ⇒ front compresses more than
        # rear ⇒ nose-down attitude (typical under braking / aero load).
        df["rake_compression_m"] = front_avg - rear_avg

    # --- Kinematic slip-angle balance --------------------------------
    sa_cols = [f"wheel_{c}_tan_slip_angle" for c in WHEEL_ORDER]
    if _has(df, *sa_cols):
        af = 0.5 * (df["wheel_FL_tan_slip_angle"].abs() + df["wheel_FR_tan_slip_angle"].abs())
        ar = 0.5 * (df["wheel_RL_tan_slip_angle"].abs() + df["wheel_RR_tan_slip_angle"].abs())
        # tan(α) ≈ α for the small angles typical here, so reusing the
        # tan column as a near-angle is acceptable for a balance metric.
        df["slip_angle_balance_rad"] = af - ar

    # --- Per-wheel tyre state: locked, spinning, sliding sideways -----
    ground_speed = _physical_speed(df)
    if ground_speed is not None:
        for c in WHEEL_ORDER:
            wheel = [
                f"wheel_{c}_{name}"
                for name in (
                    "slip_fraction",
                    "slip_ratio",
                    "tan_slip_angle",
                    "vertical_load_n",
                    "touching",
                )
            ]
            if not _has(df, *wheel):
                continue
            fraction, ratio, tan_slip, load = (df[col].astype(float) for col in wheel[:4])
            # A wheel whose "touching" is not known counts as in the air.
            touching = df[wheel[4]].fillna(0).astype(bool)
            lock, spin, slide = classify(fraction, ratio, tan_slip, load, touching, ground_speed)
            df[f"wheel_{c}_lockup"] = lock
            df[f"wheel_{c}_wheelspin"] = spin
            df[f"wheel_{c}_sliding"] = slide

    # --- Brake power dissipation -------------------------------------
    long_cols = [f"wheel_{c}_tyre_long_force_n" for c in WHEEL_ORDER]
    speed = _physical_speed(df)
    if speed is not None and _has(df, *long_cols, "brake"):
        # Only a net force opposing forward motion contributes to the estimate.
        f_total_long = (
            df["wheel_FL_tyre_long_force_n"]
            + df["wheel_FR_tyre_long_force_n"]
            + df["wheel_RL_tyre_long_force_n"]
            + df["wheel_RR_tyre_long_force_n"]
        ).astype(float)
        braking_mask = df["brake"].astype(float) > 0.05
        power = (-f_total_long).clip(lower=0.0) * speed
        df["brake_power_w"] = power.where(braking_mask, 0.0)

    # --- Throttle smoothness (same reversal definition as the steering) ---
    if "throttle" in df.columns:
        df["throttle_reversal_rate_hz"] = _reversal_rate_hz(
            df, "throttle", THROTTLE_REVERSAL_GAP, smoothness_window_s
        )

    # --- Coasting flag (mid-corner technique) ------------------------
    if speed is not None and _has(df, "throttle", "brake"):
        df["coasting"] = (
            (df["throttle"].astype(float) < 0.05)
            & (df["brake"].astype(float) < 0.05)
            & (speed > 3.0)
        ).astype(bool)

    # --- Trail-brake intensity ---------------------------------------
    if _has(df, "brake", "input_steer"):
        df["trail_brake_intensity"] = df["brake"].astype(float) * df["input_steer"].abs().astype(
            float
        )

    # --- Roll / pitch gradients ----------------------------------------
    _add_chassis_gradients(df, spec)


def _rest_attitude(angle: np.ndarray, accel: np.ndarray) -> float:
    """Attitude the car has when it is not being accelerated on that axis.

    The median over the samples with less than ~0.1 g; zero (the
    unloaded-suspension attitude) when the frame has too few of them.
    """
    quiet = np.isfinite(angle) & (np.abs(accel) < _QUASI_STATIC_ACCEL_MS2)
    if int(quiet.sum()) >= _MIN_QUASI_STATIC_SAMPLES:
        return float(np.median(angle[quiet]))
    return 0.0


def _add_chassis_gradients(df: pd.DataFrame, spec: CarSpec) -> None:
    """Add the roll and pitch gradients (rad per g) from the suspension.

    OutSim ``roll`` and ``pitch`` are absolute attitudes: they contain
    the banking and the gradient of the road, which on a hilly track are
    as large as the body movement itself, so they cannot be divided by an
    acceleration. The body's attitude *relative to the road* comes from
    the suspension deflections instead (same signs as OutSim: roll + =
    right side down, pitch + = nose up)::

        roll  = ((FR − FL)/track_front + (RR − RL)/track_rear) / 2
        pitch = (rear_mean − front_mean) / wheelbase

    Each is taken relative to its value at rest (see
    :func:`_rest_attitude`), because springs are already compressed, and
    not equally, with the car standing still. The gradients are then

    * ``chassis_roll_per_lat_g_rad_per_g`` = ``−Δroll / (a_lat/g)``:
      positive when the body rolls away from the corner, in left- and
      right-handers alike;
    * ``chassis_pitch_per_long_g_rad_per_g`` = ``Δpitch / (a_long/g)``:
      positive when it dives under braking and squats under power.

    Below ~0.2 g on the axis the ratio is noise over nearly zero: NaN.
    """
    susp_cols = [f"wheel_{c}_susp_deflect_m" for c in WHEEL_ORDER]
    if not _has(df, *susp_cols):
        return
    g = spec.g
    fl = _num(df, "wheel_FL_susp_deflect_m")
    fr = _num(df, "wheel_FR_susp_deflect_m")
    rl = _num(df, "wheel_RL_susp_deflect_m")
    rr = _num(df, "wheel_RR_susp_deflect_m")
    if "accel_lat_mps2" in df.columns and spec.track_front_m > 0 and spec.track_rear_m > 0:
        a_lat = df["accel_lat_mps2"].to_numpy(dtype=float)
        roll = 0.5 * ((fr - fl) / spec.track_front_m + (rr - rl) / spec.track_rear_m)
        roll = roll - _rest_attitude(roll, a_lat)
        loaded = np.abs(a_lat) > _GRADIENT_MIN_ACCEL_MS2
        gradient = np.full(roll.shape, np.nan)
        np.divide(-roll, a_lat / g, out=gradient, where=loaded)
        df["chassis_roll_per_lat_g_rad_per_g"] = gradient
    if "accel_long_mps2" in df.columns and spec.wheelbase_m > 0:
        a_long = df["accel_long_mps2"].to_numpy(dtype=float)
        pitch = (0.5 * (rl + rr) - 0.5 * (fl + fr)) / spec.wheelbase_m
        pitch = pitch - _rest_attitude(pitch, a_long)
        loaded = np.abs(a_long) > _GRADIENT_MIN_ACCEL_MS2
        gradient = np.full(pitch.shape, np.nan)
        np.divide(pitch, a_long / g, out=gradient, where=loaded)
        df["chassis_pitch_per_long_g_rad_per_g"] = gradient


# ---------------------------------------------------------------------------
# Track geometry: slope correction, yaw misalignment, segment columns
# ---------------------------------------------------------------------------


def track_code(df: pd.DataFrame) -> str | None:
    """The track of a table: the most common non-empty value of ``ctx_track``."""
    if "ctx_track" not in df.columns or df.empty:
        return None
    s = df["ctx_track"].dropna().astype(str).str.strip()
    s = s[s != ""]
    if s.empty:
        return None
    return s.mode().iloc[0].upper()


def _wrap_to_pi(a: np.ndarray) -> np.ndarray:
    """Wrap angles in radians to (-π, π]."""
    return (a + np.pi) % (2.0 * np.pi) - np.pi


def _add_track_geometry(df: pd.DataFrame) -> None:
    """Append track-geometry columns when a racing-line CSV is available.

    For every (``pos_x``, ``pos_y``) sample we project to the nearest
    centerline node of ``racing_lines/<TRACK>_racing.csv`` and add:

    * ``track_node``, ``track_s_m``, ``track_z_m``,
      ``track_heading_rad``, ``track_curvature_1_per_m``,
      ``track_radius_m``, ``track_slope_pct``, ``track_width_m``,
      ``segment_id``, ``segment_kind``, ``track_offset_m``;

    * ``accel_x_road_mps2`` — car-frame longitudinal acceleration with
      the road-grade gravity component removed:
      ``accel_long_mps2 + g · sin(arctan(slope_pct/100))``. Positive ⇒
      engine, negative ⇒ braking, regardless of road grade (the ``x`` in
      the name is historical: it is the longitudinal axis, not world X);

    * ``velocity_heading_rad`` and ``yaw_misalign_rad`` — angular delta
      between the car's velocity vector and the centerline tangent; a
      proxy for trajectory slip when no IMU slip-angle channel exists.

    Silently no-ops when ``ctx_track`` is missing/empty, or when no
    racing_lines CSV exists for the detected track.
    """
    if not _has(df, "pos_x", "pos_y"):
        return
    track = track_code(df)
    if not track:
        return
    geom = cached_track_geometry(track)
    if geom is None:
        return
    pos = df[["pos_x", "pos_y"]].to_numpy(dtype=float)
    finite = np.isfinite(pos).all(axis=1)
    nonzero = np.abs(pos).sum(axis=1) > 1e-6
    if not (finite & nonzero).any():
        return  # no usable positions

    cols = geom.lookup(pos[:, 0], pos[:, 1])
    for name, arr in cols.items():
        # Mark unusable rows (sentinel positions) with NaN / "" / -1 so
        # downstream consumers don't draw bogus values for grid placeholders.
        if name == "segment_id":
            arr = arr.astype(np.int64).copy()
            arr[~(finite & nonzero)] = -1
        elif name == "segment_kind":
            arr = arr.astype(object).copy()
            arr[~(finite & nonzero)] = ""
        else:
            arr = arr.astype(float).copy()
            arr[~(finite & nonzero)] = np.nan
        df[name] = arr

    # Slope-corrected longitudinal acceleration (car frame, see _add_car_frame).
    if "accel_long_mps2" in df.columns:
        slope_rad = np.arctan(df["track_slope_pct"].astype(float) / 100.0)
        df["accel_x_road_mps2"] = df["accel_long_mps2"].astype(float) + GRAVITY_MS2 * np.sin(
            slope_rad
        )

    # Trajectory yaw misalignment.
    if _has(df, "vel_x", "vel_y"):
        vx = df["vel_x"].astype(float)
        vy = df["vel_y"].astype(float)
        speed = np.hypot(vx, vy)
        vh = np.arctan2(vy, vx)
        # Define heading only when actually moving (>1 m/s), else NaN.
        vh = np.where(speed > 1.0, vh, np.nan)
        df["velocity_heading_rad"] = vh
        head = df["track_heading_rad"].astype(float).to_numpy()
        delta = _wrap_to_pi(vh - head)
        df["yaw_misalign_rad"] = delta


__all__ = [
    "DEFAULT_SAMPLE_PERIOD_S",
    "TEXT_COLUMNS",
    "coerce_numeric_columns",
    "enrich_dataframe",
    "ground_speed_ms",
    "reversal_events",
    "sample_period_s",
    "steer_torque_reference_nm",
    "understeer_index",
]
