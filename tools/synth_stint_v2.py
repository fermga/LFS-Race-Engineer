"""Synthetic lap generator in LFS conventions (physics-lite).

Drives a car round the reference line of ``racing_lines/<TRACK>_racing.csv``
and writes every lap as a capture file in the current CSV schema. The
files follow what LFS sends, so code that reads them is exercised the way
a real capture exercises it:

* ``heading`` is anticlockwise seen from above and zero when the nose
  points along world +Y: forward = (-sin h, cos h), right = (cos h, sin h).
* ``pos_*``, ``vel_*`` and ``accel_*`` are **world** vectors (X east,
  Y north, Z up) that agree with each other: the velocity is the time
  derivative of the position and the acceleration that of the velocity
  (gravity is not part of it).
* ``ang_vel_z`` is the heading rate; ``ang_vel_x`` / ``ang_vel_y`` are the
  world components of the roll and pitch rates.
* Wheels come in the order RL, RR, FL, FR. ``x_force_n`` points to the
  car's right and ``y_force_n`` forwards, both in **car** axes; the tyres
  themselves push along and across their own (steered) direction. The
  outside wheels carry the load in a corner.
* ``indexed_distance_m`` is the position on the track ruler: the car is
  projected onto the centre line of the track table, which reproduces the
  ``IndexedDistance`` of a real BL1 lap to about 0.2 m. A line given
  without a track table gets a plain ruler, the distance along the line.
  ``current_lap_dist_m`` is the distance travelled since the timing line.
* A file runs from the first sample after the timing line to the first
  sample after the next crossing, like a lap cut from a capture, and
  starts with the schema line and a ``# meta`` line.

Usage::

    python tools/synth_stint_v2.py BL1 FBM --laps 2 --out assets

That command wrote the two laps bundled with the repository,
``assets/synthetic_BL1_FBM_lap01.csv`` and ``..._lap02.csv`` (seed 42,
20 Hz); the same arguments give the same files again.

This is a *physics-lite* model, not a vehicle simulation: the speed round
the lap comes from a grip, power and braking limit, the wheel loads from
rigid-body load transfer, the tyre slip is linear in the force, the
suspension is a spring with filtered road noise and the driver never
makes a mistake. What it does guarantee is that the channels agree with
each other in the frames and signs listed above.
"""

from __future__ import annotations

import argparse
import math
import sys
from dataclasses import dataclass, field, fields
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d
from scipy.signal import lfilter

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from lfs_telemetry.telemetry.csv_meta import KIND_LAP, format_meta_line  # noqa: E402
from lfs_telemetry.telemetry.derived import enrich_dataframe  # noqa: E402
from lfs_telemetry.telemetry.frames import car_to_world, world_to_car  # noqa: E402
from lfs_telemetry.telemetry.observables import CarSpec, car_spec_for  # noqa: E402
from lfs_telemetry.telemetry.protocol.packets import (  # noqa: E402
    DL_BATTERY,
    DL_ENGINE,
    DL_FUELWARN,
    DL_NEUTRAL,
    DL_OILWARN,
    DL_PITSPEED,
    DL_SHIFT,
    WHEEL_ORDER,
)

# The column list and the schema line of a capture file. ``replay`` has no
# public name for them yet; they are what its writer puts in a file.
from lfs_telemetry.telemetry.replay import (  # noqa: E402
    SCHEMA_COLUMNS as SCHEMA_COLUMNS,
)
from lfs_telemetry.telemetry.replay import (  # noqa: E402
    SCHEMA_HEADER,
    read_csv_dataframe,
)
from lfs_telemetry.telemetry.track.loader import (  # noqa: E402
    TrackGeometry,
    find_racing_line_csv,
    load_track_geometry,
    read_racing_table,
)

# --- Output -----------------------------------------------------------------

#: Sample rates a file can have. OutSim sends every "OutSim Delay"
#: hundredths of a second, so these are delays of 10, 5, 4, 2 and 1.
RATES_HZ = (10, 20, 25, 50, 100)
DEFAULT_RATE_HZ = 20
DEFAULT_SEED = 42
#: LFS clock (ms) of the first sample of the first lap.
FIRST_SAMPLE_MS = 60_000

# --- Track ------------------------------------------------------------------

#: Position on the track ruler of the timing line, where ``CurrentLapDist``
#: restarts. LFS puts it a few metres after the node at which the ruler
#: restarts: on a real lap of BL1 ``IndexedDistance`` reads 7.29 m when
#: ``CurrentLapDist`` reads 0.18 m. Tracks that are not listed use 0.
TIMING_LINE_M = {"BL1": 7.2}

#: The line is smoothed over the distance covered in this time at the
#: table's target speed: the path nodes have kinks (BL1 has one of 1.2
#: degrees on the main straight) that no car follows at 200 km/h.
LINE_SMOOTH_S = 0.2
HEIGHT_SMOOTH_S = 0.4  # the same for the height of the line (node heights are coarse)
PACE_WITHOUT_TABLE_MS = 30.0  # speed assumed for that when the line has no target speed
LINE_WANDER_M = 0.25  # largest side-to-side difference between two laps

# --- Car (a light single-seater on slicks; scaled by the mass of the spec) ---

AIR_DENSITY = 1.2  # kg/m³
POWER_W_PER_KG = 190.0  # engine power per kg of car
DRAG_AREA_M2 = 0.75  # Cd·A
DOWNFORCE_AREA_M2 = 1.10  # Cl·A
AERO_BALANCE_FRONT = 0.42  # share of the downforce on the front axle
ROLL_STIFFNESS_FRONT = 0.55  # share of the lateral load transfer taken by the front
BRAKE_BIAS_FRONT = 0.60
ROLLING_RESISTANCE = 0.012  # of the wheel load
ENGINE_BRAKING_G = 0.06  # deceleration with the throttle closed, in g
TYRE_RADIUS_FRONT_M = 0.275
TYRE_RADIUS_REAR_M = 0.285
RIDE_FREQUENCY_FRONT_HZ = 2.8  # sets the spring rate at the wheel
RIDE_FREQUENCY_REAR_HZ = 3.1
STATIC_CAMBER_FRONT_RAD = 0.035  # top of the wheel leaning towards the car
STATIC_CAMBER_REAR_RAD = 0.017
CAMBER_GAIN = 0.4  # share of the body roll the wheels do not follow
TOE_IN_RAD = 0.00175
STEER_TRAIL_M = 0.03  # steering torque per newton of front lateral force

# Tyres: slip is linear in the share of the grip in use, up to these peaks.
PEAK_SLIP_RATIO = 0.07
PEAK_SLIP_ANGLE_FRONT_RAD = 0.100
PEAK_SLIP_ANGLE_REAR_RAD = 0.085

# Engine and gearbox: flat torque up to the knee, constant power above it.
SHIFT_UP_RPM = 8800.0
SHIFT_LIGHT_RPM = 8500.0
DOWNSHIFT_BELOW_RPM = 8000.0  # change down once the lower gear stays below this
IDLE_RPM = 1500.0
TORQUE_KNEE_RPM = 7000.0
#: Speed (m/s) at SHIFT_UP_RPM in each gear, first to sixth.
GEAR_TOP_SPEED_MS = (21.0, 30.0, 38.5, 46.5, 54.0, 63.0)
#: Lamps the dashboard has (OutGauge ``DashLights``).
DASH_LIGHTS = (
    DL_SHIFT | DL_PITSPEED | DL_OILWARN | DL_BATTERY | DL_ENGINE | DL_FUELWARN | DL_NEUTRAL
)
OG_FLAGS = 0xC000  # OG_BAR | OG_KM, as LFS sends with metric units
FUEL_PER_KWH = 0.0045  # tank fraction burnt per kWh at the wheels
FUEL_IDLE_PER_S = 0.00002

# --- Driver -----------------------------------------------------------------

GRIP_USE_RANGE = (0.90, 0.95)  # share of the grip limit used, drawn per lap
PEDAL_TIME_S = 0.15  # the speed trace is smoothed over this time
STEER_NOISE_RAD = 0.0015

# --- Road and suspension noise ------------------------------------------------

NOISE_RATE_HZ = 200
SUSPENSION_DAMPING = 0.35
ROAD_NOISE_MPS2 = 1.2  # RMS of the road input at NOISE_RATE_HZ
KERB_RATE_HZ = 0.5  # kerb strikes per second and wheel
KERB_KICK_MPS = 0.08  # speed a kerb strike gives the suspension

# --- Tyre temperature ----------------------------------------------------------

AMBIENT_C = 22.0
TYRE_START_C = 45.0
TYRE_SURFACE_TAU_S = 25.0
TYRE_AIR_TAU_S = 180.0
TYRE_C_PER_KW = 12.0

_FINE_DT = 0.001  # s: the motion is computed on this grid, then sampled
_PACE_DT = 0.02  # s: spacing of the points the line is smoothed on
_PATH_STEP_M = 0.5  # spacing of the grid the speed round the lap is solved on
_MIN_GRIP_G = 0.3  # floor of the vertical load used for grip, in g (crests)
_LEAD_M = 150.0  # the motion is computed from this far before the timing line


# ---------------------------------------------------------------------------
# The line to drive
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class TrackLine:
    """A closed line to drive and what is known about the track around it."""

    track: str
    #: (N, 3) points of the line in driving order; the last joins the first.
    xyz: np.ndarray
    #: Centre line of the track with its ruler; ``None`` when the line does
    #: not come from a track table (the ruler is then the line itself).
    geometry: TrackGeometry | None = None
    #: Position on the ruler of the timing line.
    timing_line_m: float = 0.0
    #: (N,) rough speed at each point (m/s), used only to decide over what
    #: distance the line is smoothed; ``None`` = the same everywhere.
    pace_ms: np.ndarray | None = None

    @property
    def ruler_length_m(self) -> float | None:
        """Length of one lap on the track ruler (``lap_length_m`` of the table)."""
        return self.geometry.lap_length_m if self.geometry is not None else None


def load_track_line(
    track: str, *, racing_lines_dir: Path | None = None, timing_line_m: float | None = None
) -> TrackLine:
    """The reference line of ``track`` from its racing-line table."""
    code = track.upper()
    path = (
        Path(racing_lines_dir) / f"{code}_racing.csv"
        if racing_lines_dir is not None
        else find_racing_line_csv(code)
    )
    if path is None or not path.exists():
        raise FileNotFoundError(f"no racing-line table for {code} (racing_lines/{code}_racing.csv)")
    table = read_racing_table(path)
    if table is None:
        raise ValueError(f"{path.name} cannot be read")
    missing = [c for c in ("x_line_m", "y_line_m") if c not in table.columns]
    if missing:
        raise ValueError(f"{path.name} has no reference line (columns {missing})")
    z = table["z_center_m"] if "z_center_m" in table.columns else pd.Series(0.0, index=table.index)
    xyz = np.column_stack(
        [table["x_line_m"].to_numpy(float), table["y_line_m"].to_numpy(float), z.to_numpy(float)]
    )
    geometry = load_track_geometry(code, path=path)
    if geometry is not None and not geometry.closed:
        raise ValueError(f"{code} is an open path: a lap needs a closed circuit")
    if timing_line_m is None:
        timing_line_m = TIMING_LINE_M.get(code, 0.0)
    pace = table["v_target_ms"].to_numpy(float) if "v_target_ms" in table.columns else None
    return TrackLine(
        track=code,
        xyz=xyz,
        geometry=geometry,
        timing_line_m=float(timing_line_m),
        pace_ms=pace,
    )


def _periodic_spline(points: np.ndarray) -> tuple[CubicSpline, float]:
    """Closed cubic spline through ``points`` against horizontal chord length."""
    closed = np.vstack([points, points[:1]])
    chord = np.hypot(np.diff(closed[:, 0]), np.diff(closed[:, 1]))
    if np.any(chord <= 0.0):
        raise ValueError("the line has repeated points")
    u = np.concatenate(([0.0], np.cumsum(chord)))
    return CubicSpline(u, closed, bc_type="periodic"), float(u[-1])


def _points_every(points: np.ndarray, spacing_m: float) -> np.ndarray:
    """Points ``spacing_m`` apart (horizontal arc length) along the closed curve."""
    spline, length = _periodic_spline(points)
    dense = spline(np.linspace(0.0, length, math.ceil(length / 0.1) + 1))
    arc = np.concatenate(([0.0], np.cumsum(np.hypot(np.diff(dense[:, 0]), np.diff(dense[:, 1])))))
    count = max(round(arc[-1] / spacing_m), 8)
    targets = np.arange(count) * arc[-1] / count
    return np.column_stack([np.interp(targets, arc, dense[:, k]) for k in range(points.shape[1])])


class DrivenPath:
    """The line of one lap as a closed C2 curve, by horizontal arc length."""

    def __init__(
        self,
        xyz: np.ndarray,
        *,
        pace_ms: np.ndarray | None = None,
        wander: np.ndarray | None = None,
    ) -> None:
        xyz = np.asarray(xyz, dtype=float)
        pace = (
            np.full(len(xyz), PACE_WITHOUT_TABLE_MS)
            if pace_ms is None
            else np.maximum(np.asarray(pace_ms, dtype=float), 5.0)
        )
        # Points a fixed *time* apart at that pace, so that one filter width
        # smooths a few metres in a hairpin and a dozen on a fast straight.
        metre = _points_every(np.column_stack([xyz, pace]), 1.0)
        clock = np.concatenate(([0.0], np.cumsum(1.0 / np.maximum(metre[:, 3], 5.0))))
        closed = np.vstack([metre[:, :3], metre[:1, :3]])
        ticks = np.arange(round(clock[-1] / _PACE_DT)) * _PACE_DT
        pts = np.column_stack([np.interp(ticks, clock, closed[:, k]) for k in range(3)])
        pts[:, :2] = gaussian_filter1d(pts[:, :2], LINE_SMOOTH_S / _PACE_DT, axis=0, mode="wrap")
        pts[:, 2] = gaussian_filter1d(pts[:, 2], HEIGHT_SMOOTH_S / _PACE_DT, mode="wrap")
        if wander is not None:
            # A slow side-to-side offset, so that two laps are not the same line.
            step = np.roll(pts[:, :2], -1, axis=0) - np.roll(pts[:, :2], 1, axis=0)
            left = np.column_stack([-step[:, 1], step[:, 0]])
            left /= np.linalg.norm(left, axis=1, keepdims=True)
            turn = 2.0 * np.pi * np.arange(len(pts)) / len(pts)
            offset = np.zeros(len(pts))
            for k, (amplitude, phase) in enumerate(wander):
                offset += amplitude * np.sin((k + 1) * turn + phase)
            pts[:, :2] += left * offset[:, None]
        self._spline, self.length = _periodic_spline(_points_every(pts, 1.0))

    def at(self, s: np.ndarray, derivative: int = 0) -> np.ndarray:
        """Position (or its 1st/2nd derivative by arc length) at ``s``, shape (n, 3)."""
        return self._spline(np.mod(s, self.length), derivative)

    def grid(self) -> tuple[np.ndarray, float]:
        """Distances along the lap about ``_PATH_STEP_M`` apart, and their exact spacing."""
        count = round(self.length / _PATH_STEP_M)
        step = self.length / count
        return np.arange(count) * step, step


# ---------------------------------------------------------------------------
# The car
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class _Car:
    """The numbers the model needs, derived from a :class:`CarSpec`."""

    spec: CarSpec
    mass: float
    power_w: float
    drag_k: float  # drag force per (m/s)²
    downforce_k: float  # downforce per (m/s)²
    spring_n_per_m: dict[str, float]
    tyre_radius_m: dict[str, float]
    drive_front: float  # share of the drive (and engine braking) on the front axle
    engine_braking_n: float

    @classmethod
    def from_spec(cls, spec: CarSpec) -> _Car:
        static = spec.static_corner_loads_n()
        springs = {}
        for wheel, load in static.items():
            ride_hz = RIDE_FREQUENCY_FRONT_HZ if wheel[0] == "F" else RIDE_FREQUENCY_REAR_HZ
            springs[wheel] = load / spec.g * (2.0 * np.pi * ride_hz) ** 2
        radius = {
            w: TYRE_RADIUS_FRONT_M if w[0] == "F" else TYRE_RADIUS_REAR_M for w in WHEEL_ORDER
        }
        return cls(
            spec=spec,
            mass=spec.mass_kg,
            power_w=POWER_W_PER_KG * spec.mass_kg,
            drag_k=0.5 * AIR_DENSITY * DRAG_AREA_M2,
            downforce_k=0.5 * AIR_DENSITY * DOWNFORCE_AREA_M2,
            spring_n_per_m=springs,
            tyre_radius_m=radius,
            drive_front={"FWD": 1.0, "AWD": 0.5}.get(spec.driven, 0.0),
            engine_braking_n=ENGINE_BRAKING_G * spec.mass_kg * spec.g,
        )

    def traction_share(self, mu_long: float) -> float:
        """Share of the car's grip the driven wheels can turn into drive."""
        lever = mu_long * self.spec.cg_height_m / self.spec.wheelbase_m
        front = self.spec.weight_dist_front
        if self.spec.driven == "FWD":
            return front / (1.0 + lever)
        if self.spec.driven == "AWD":
            return 1.0
        return (1.0 - front) / (1.0 - lever)

    def top_speed(self) -> float:
        """Speed at which the engine power equals the drag (m/s)."""
        return float((self.power_w / self.drag_k) ** (1.0 / 3.0))

    def grip_g(self, v: np.ndarray, vertical_curvature: np.ndarray) -> np.ndarray:
        """Vertical load per kg the tyres can use (m/s²): weight, downforce, crests."""
        load = self.spec.g + (self.downforce_k / self.mass + vertical_curvature) * v**2
        return np.maximum(load, _MIN_GRIP_G * self.spec.g)

    def wheel_loads(
        self, a_long: np.ndarray, a_lat: np.ndarray, a_z: np.ndarray, v: np.ndarray
    ) -> dict[str, np.ndarray]:
        """Load on each wheel (N) from weight, downforce and load transfer.

        ``a_long`` is positive forwards and ``a_lat`` positive to the
        right: accelerating moves load to the rear axle, a right-hand
        corner moves it to the left wheels.
        """
        spec = self.spec
        weight = self.mass * (spec.g + a_z)
        downforce = self.downforce_k * v**2
        to_rear = self.mass * a_long * spec.cg_height_m / spec.wheelbase_m
        front = spec.weight_dist_front * weight + AERO_BALANCE_FRONT * downforce - to_rear
        rear = (1.0 - spec.weight_dist_front) * weight + (1.0 - AERO_BALANCE_FRONT) * downforce
        rear = rear + to_rear
        track = 0.5 * (spec.track_front_m + spec.track_rear_m)
        to_left = self.mass * a_lat * spec.cg_height_m / track
        loads = {
            "FL": 0.5 * front + ROLL_STIFFNESS_FRONT * to_left,
            "FR": 0.5 * front - ROLL_STIFFNESS_FRONT * to_left,
            "RL": 0.5 * rear + (1.0 - ROLL_STIFFNESS_FRONT) * to_left,
            "RR": 0.5 * rear - (1.0 - ROLL_STIFFNESS_FRONT) * to_left,
        }
        return {wheel: np.maximum(load, 0.0) for wheel, load in loads.items()}


def _lap_speed(
    car: _Car,
    grip_use: float,
    curvature: np.ndarray,
    vertical_curvature: np.ndarray,
    slope: np.ndarray,
    step_m: float,
) -> np.ndarray:
    """Speed at every point of a closed line (m/s), for a flying lap.

    The car corners at ``grip_use`` of its lateral grip, accelerates with
    what the engine and the driven wheels give and brakes on all four
    wheels, sharing the grip between the two on a friction ellipse.
    """
    g = car.spec.g
    mu_lat = grip_use * car.spec.mu_lat
    mu_long = grip_use * car.spec.mu_long
    extra_g = car.downforce_k / car.mass + vertical_curvature  # per (m/s)²
    v_top = 0.985 * car.top_speed()
    spare = np.abs(curvature) - mu_lat * extra_g
    v = np.where(spare > 1e-9, np.sqrt(mu_lat * g / np.maximum(spare, 1e-9)), v_top)
    v = np.minimum(v, v_top)
    traction = car.traction_share(mu_long)
    n = v.size

    def ellipse_left(i: int, speed: float) -> tuple[float, float]:
        load = max(g + extra_g[i] * speed * speed, _MIN_GRIP_G * g)
        used = min(speed * speed * abs(curvature[i]) / (mu_lat * load), 1.0)
        return load, math.sqrt(1.0 - used * used)

    for _ in range(2):  # twice round: the lap then starts at its flying speed
        for i in range(n):
            j = (i + 1) % n
            load, left = ellipse_left(i, v[i])
            drive = min(mu_long * load * traction * left, car.power_w / (car.mass * v[i]))
            accel = drive - car.drag_k * v[i] ** 2 / car.mass - g * slope[i]
            v[j] = min(v[j], math.sqrt(max(v[i] ** 2 + 2.0 * accel * step_m, 1.0)))
    for _ in range(2):
        for j in range(n - 1, -1, -1):
            i = (j + 1) % n
            load, left = ellipse_left(i, v[i])
            decel = mu_long * load * left + car.drag_k * v[i] ** 2 / car.mass + g * slope[j]
            v[j] = min(v[j], math.sqrt(v[i] ** 2 + 2.0 * max(decel, 0.0) * step_m))
    return v


# ---------------------------------------------------------------------------
# One lap
# ---------------------------------------------------------------------------


@dataclass
class StintState:
    """What carries over from one lap to the next."""

    next_sample_ms: int = FIRST_SAMPLE_MS
    laps_done: int = 0
    last_lap_ms: int | None = None
    fuel: float = 0.50
    tyre_surface_c: dict[str, float] = field(
        default_factory=lambda: dict.fromkeys(WHEEL_ORDER, TYRE_START_C)
    )
    tyre_air_c: dict[str, float] = field(
        default_factory=lambda: dict.fromkeys(WHEEL_ORDER, TYRE_START_C)
    )


@dataclass(frozen=True)
class SyntheticLap:
    """One generated lap: the table and what the ``# meta`` line says about it."""

    frame: pd.DataFrame
    meta: dict[str, object]
    lap_time_ms: int


@dataclass(frozen=True)
class _Motion:
    """What the car does at each instant of ``time``; everything here is smooth."""

    time: np.ndarray  # s
    line_m: np.ndarray  # distance along the line
    travelled_m: np.ndarray  # distance covered over the ground
    speed: np.ndarray  # along the line, horizontal (m/s)
    slope: np.ndarray  # rise per metre along the line
    pos: np.ndarray  # (n, 3) world position
    vel: np.ndarray  # (n, 3) world velocity
    acc: np.ndarray  # (n, 3) world acceleration
    heading: np.ndarray  # not wrapped
    yaw_rate: np.ndarray
    a_long: np.ndarray  # car-frame acceleration, + forwards
    a_lat: np.ndarray  # car-frame acceleration, + to the right
    roll: np.ndarray
    pitch: np.ndarray
    ang_vel_x: np.ndarray  # world components of the roll and pitch rates
    ang_vel_y: np.ndarray
    loads: dict[str, np.ndarray]  # wheel loads (N) on a smooth road

    def at(self, t: np.ndarray) -> _Motion:
        """The same motion at the instants ``t``."""

        def pick(values: np.ndarray) -> np.ndarray:
            if values.ndim == 1:
                return np.interp(t, self.time, values)
            return np.column_stack([np.interp(t, self.time, column) for column in values.T])

        picked = {}
        for item in fields(self):
            value = getattr(self, item.name)
            if isinstance(value, dict):
                picked[item.name] = {wheel: pick(load) for wheel, load in value.items()}
            else:
                picked[item.name] = pick(value)
        return _Motion(**picked)


def _timing_line_on(path: DrivenPath, line: TrackLine) -> float:
    """Distance along ``path`` at which it crosses the timing line of the track."""
    grid, step = path.grid()
    if line.geometry is not None:
        ruler = line.geometry.lookup(*path.at(grid)[:, :2].T)["track_s_m"]
        ruler_length = line.geometry.lap_length_m
    else:
        ruler, ruler_length = grid, path.length
    # Metres past the timing line, wrapped to plus or minus half a lap.
    past = (ruler - line.timing_line_m + 0.5 * ruler_length) % ruler_length - 0.5 * ruler_length
    before = int(np.flatnonzero((past <= 0.0) & (np.roll(past, -1) > 0.0))[0])
    gain = past[(before + 1) % grid.size] - past[before]
    return float(grid[before] - step * past[before] / gain)


def _drive(path: DrivenPath, car: _Car, grip_use: float, start_m: float) -> _Motion:
    """Drive one flying lap of ``path`` and a little more at both ends.

    The motion starts ``_LEAD_M`` before ``start_m`` (the timing line) and
    ends as far after the car is back there, every ``_FINE_DT`` seconds.
    """
    spec = car.spec
    grid, step = path.grid()
    d1, d2 = path.at(grid, 1), path.at(grid, 2)
    lap_speed = _lap_speed(
        car, grip_use, d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0], d2[:, 2], d1[:, 2], step
    )

    # Speed against time. Smoothing it over PEDAL_TIME_S is the driver
    # moving the pedals: without it the acceleration would jump.
    along = start_m - _LEAD_M + np.arange(int((path.length + 2.0 * _LEAD_M) / step) + 1) * step
    speed_along = np.interp(np.mod(along, path.length), grid, lap_speed, period=path.length)
    clock = np.concatenate(([0.0], np.cumsum(2.0 * step / (speed_along[:-1] + speed_along[1:]))))
    time = np.arange(0.0, clock[-1], _FINE_DT)
    v = gaussian_filter1d(
        np.interp(time, clock, speed_along), PEDAL_TIME_S / _FINE_DT, mode="nearest"
    )
    covered = np.concatenate(([0.0], np.cumsum(0.5 * (v[:-1] + v[1:]) * _FINE_DT)))
    s = along[0] + covered
    a = np.gradient(v, _FINE_DT)

    # The line gives the position; its derivatives give velocity and
    # acceleration, so the three agree by construction.
    p0, p1, p2 = path.at(s), path.at(s, 1), path.at(s, 2)
    vel = p1 * v[:, None]
    acc = p2 * (v * v)[:, None] + p1 * a[:, None]
    ground = np.hypot(1.0, p1[:, 2])  # metres of road per metre of map
    travelled = np.concatenate(
        ([0.0], np.cumsum(0.5 * (v[:-1] * ground[:-1] + v[1:] * ground[1:]) * _FINE_DT))
    )

    # Heading: the direction of travel (anticlockwise from +Y) plus the
    # attitude angle. The nose points outside the turn at low speed and
    # inside it once the rear tyres work at a slip angle.
    course = np.unwrap(np.arctan2(-p1[:, 0], p1[:, 1]))
    curvature = p1[:, 0] * p2[:, 1] - p1[:, 1] * p2[:, 0]  # + = turning left
    rear_arm = spec.weight_dist_front * spec.wheelbase_m  # centre of gravity to rear axle
    rear_slip = PEAK_SLIP_ANGLE_REAR_RAD * v * v / (spec.mu_lat * car.grip_g(v, p2[:, 2]))
    # (smoothed a little: the curvature of a cubic spline has a corner at every knot)
    attitude = gaussian_filter1d(curvature * (rear_slip - rear_arm), 0.05 / _FINE_DT)
    heading = course + attitude
    a_long, a_lat = world_to_car(acc[:, 0], acc[:, 1], heading)

    # Body attitude: the road gradient plus what the springs give under load.
    loads = car.wheel_loads(a_long, a_lat, acc[:, 2], v)
    sink = {wheel: loads[wheel] / car.spring_n_per_m[wheel] for wheel in WHEEL_ORDER}
    at_rest = {w: load / car.spring_n_per_m[w] for w, load in spec.static_corner_loads_n().items()}
    roll = 0.5 * (
        (sink["FR"] - sink["FL"]) / spec.track_front_m
        + (sink["RR"] - sink["RL"]) / spec.track_rear_m
    )
    nose_up = 0.5 * (sink["RL"] + sink["RR"]) - 0.5 * (sink["FL"] + sink["FR"])
    nose_up -= at_rest["RL"] - at_rest["FL"]
    pitch = np.arctan(p1[:, 2]) + nose_up / spec.wheelbase_m
    ang_vel_x, ang_vel_y = car_to_world(
        np.gradient(roll, _FINE_DT), np.gradient(pitch, _FINE_DT), heading
    )
    return _Motion(
        time=time,
        line_m=s,
        travelled_m=travelled,
        speed=v,
        slope=p1[:, 2],
        pos=p0,
        vel=vel,
        acc=acc,
        heading=heading,
        yaw_rate=np.gradient(heading, _FINE_DT),
        a_long=a_long,
        a_lat=a_lat,
        roll=roll,
        pitch=pitch,
        ang_vel_x=ang_vel_x,
        ang_vel_y=ang_vel_y,
        loads=loads,
    )


@dataclass(frozen=True)
class _TyreForces:
    """Forces of the two axles along and across their tyres, and what makes them."""

    steer: np.ndarray  # road-wheel angle, + = left
    engine: np.ndarray  # drive force at the wheels (negative: engine braking)
    brakes: np.ndarray  # brake force of the four wheels (<= 0)
    long_front: np.ndarray
    long_rear: np.ndarray
    lat_front: np.ndarray  # + = to the right
    lat_rear: np.ndarray


def _tyre_forces(car: _Car, m: _Motion) -> _TyreForces:
    """Tyre forces that give the car the acceleration it has.

    The side force is shared between the axles by the weight they carry.
    The front tyres push across their own steered direction, so part of
    their cornering force points backwards and the engine has to make up
    for it; the steer angle in turn depends on the slip angles the forces
    need. A few rounds settle the two.
    """
    spec = car.spec
    front_load = m.loads["FL"] + m.loads["FR"]
    rear_load = m.loads["RL"] + m.loads["RR"]
    # What the four tyres must deliver, in car axes.
    forward = car.mass * (m.a_long + spec.g * m.slope) + car.drag_k * m.speed**2
    side_front = car.mass * m.a_lat * spec.weight_dist_front
    side_rear = car.mass * m.a_lat - side_front
    rolling_front = ROLLING_RESISTANCE * front_load
    rolling_rear = ROLLING_RESISTANCE * rear_load
    front_grip = spec.mu_lat * np.maximum(front_load, 1.0)
    slip_rear = PEAK_SLIP_ANGLE_REAR_RAD * side_rear / (spec.mu_lat * np.maximum(rear_load, 1.0))
    lat_front = side_front
    for _ in range(4):
        slip_front = PEAK_SLIP_ANGLE_FRONT_RAD * lat_front / front_grip
        steer = np.arctan(spec.wheelbase_m * m.yaw_rate / m.speed) - slip_front + slip_rear
        cos_steer = np.cos(steer)
        wanted = forward - side_front * np.tan(steer) + rolling_front / cos_steer + rolling_rear
        drive_gain = car.drive_front / cos_steer + (1.0 - car.drive_front)
        brake_gain = BRAKE_BIAS_FRONT / cos_steer + (1.0 - BRAKE_BIAS_FRONT)
        engine = np.maximum(wanted / drive_gain, -car.engine_braking_n)
        brakes = np.minimum((wanted - engine * drive_gain) / brake_gain, 0.0)
        long_front = car.drive_front * engine + BRAKE_BIAS_FRONT * brakes - rolling_front
        lat_front = (side_front + long_front * np.sin(steer)) / cos_steer
    long_rear = (1.0 - car.drive_front) * engine + (1.0 - BRAKE_BIAS_FRONT) * brakes - rolling_rear
    return _TyreForces(steer, engine, brakes, long_front, long_rear, lat_front, side_rear)


def _noise(rng: np.random.Generator, count: int) -> np.ndarray:
    """``count`` roughly normal numbers with zero mean and unit variance.

    Sums of four uniform draws instead of ``standard_normal``: the stream
    of ``Generator.random`` is the same in every NumPy version, so a seed
    gives the same lap everywhere.
    """
    return (rng.random((count, 4)).sum(axis=1) - 2.0) * math.sqrt(3.0)


def _lag(target: np.ndarray, start: float, tau_s: float, dt: float) -> np.ndarray:
    """First-order lag of ``target`` with time constant ``tau_s``, from ``start``."""
    alpha = 1.0 - math.exp(-dt / tau_s)
    out, _ = lfilter([alpha], [1.0, alpha - 1.0], target, zi=[(1.0 - alpha) * start])
    return out


def _road_noise(rng: np.random.Generator, samples: int, ride_hz: float) -> np.ndarray:
    """Suspension movement (m) caused by the road, at NOISE_RATE_HZ.

    White road input plus the odd kerb strike, through a damped spring
    at the ride frequency of the axle.
    """
    dt = 1.0 / NOISE_RATE_HZ
    push = _noise(rng, samples) * ROAD_NOISE_MPS2
    kerb = rng.random(samples) < KERB_RATE_HZ * dt
    side = np.where(rng.random(samples) < 0.5, -1.0, 1.0)
    push = push + kerb * side * KERB_KICK_MPS / dt
    omega = 2.0 * np.pi * ride_hz
    damp = 2.0 * SUSPENSION_DAMPING * omega * dt
    return lfilter([0.0, dt * dt], [1.0, -(2.0 - damp - (omega * dt) ** 2), 1.0 - damp], push)


def _wheel_columns(
    car: _Car,
    m: _Motion,
    forces: _TyreForces,
    steer_input: np.ndarray,
    rng: np.random.Generator,
    state: StintState,
) -> dict[str, np.ndarray]:
    """The twelve OutSim channels of each wheel, in the order RL, RR, FL, FR.

    Leaves the tyre temperatures the lap ends with in ``state``.
    """
    spec = car.spec
    dt = float(m.time[1] - m.time[0])
    noise_time = m.time[0] + np.arange(int((m.time[-1] - m.time[0]) * NOISE_RATE_HZ) + 2) / (
        NOISE_RATE_HZ
    )
    columns: dict[str, np.ndarray] = {}
    for wheel in WHEEL_ORDER:
        is_front, is_left = wheel[0] == "F", wheel[1] == "L"
        axle = ("FL", "FR") if is_front else ("RL", "RR")
        share = m.loads[wheel] / np.maximum(m.loads[axle[0]] + m.loads[axle[1]], 1.0)
        tyre_long = share * (forces.long_front if is_front else forces.long_rear)
        tyre_lat = share * (forces.lat_front if is_front else forces.lat_rear)
        # OutSim reports the force in car axes (X right, Y forward).
        angle = forces.steer if is_front else np.zeros(m.time.size)
        force_x = -tyre_long * np.sin(angle) + tyre_lat * np.cos(angle)
        force_y = tyre_long * np.cos(angle) + tyre_lat * np.sin(angle)
        # Slip grows with the share of the grip in use; a force to the
        # right comes with a positive slip angle, a driving one with a
        # positive slip ratio.
        grip_load = np.maximum(m.loads[wheel], 1.0)
        long_use = tyre_long / (spec.mu_long * grip_load)
        lat_use = tyre_lat / (spec.mu_lat * grip_load)
        slip_ratio = PEAK_SLIP_RATIO * long_use
        peak_angle = PEAK_SLIP_ANGLE_FRONT_RAD if is_front else PEAK_SLIP_ANGLE_REAR_RAD
        tan_slip = np.tan(peak_angle * lat_use)
        # Road noise moves the spring and, through spring and damper, the load.
        ride_hz = RIDE_FREQUENCY_FRONT_HZ if is_front else RIDE_FREQUENCY_REAR_HZ
        spring = car.spring_n_per_m[wheel]
        damper = 2.0 * SUSPENSION_DAMPING * spring / (2.0 * np.pi * ride_hz)
        bump = _road_noise(rng, noise_time.size, ride_hz)
        bump_now = np.interp(m.time, noise_time, bump)
        bump_speed = np.interp(m.time, noise_time, np.gradient(bump, 1.0 / NOISE_RATE_HZ))
        load = np.maximum(m.loads[wheel] + spring * bump_now + damper * bump_speed, 0.0)
        # The inside wheel of a turn covers less ground than the outside one.
        half_track = 0.5 * (spec.track_front_m if is_front else spec.track_rear_m)
        hub_speed = m.speed + (-1.0 if is_left else 1.0) * m.yaw_rate * half_track
        wheel_steer = np.full(m.time.size, TOE_IN_RAD * (-1.0 if is_left else 1.0))
        if is_front:
            # Ackermann: the inside wheel turns more than the outside one.
            tan_steer = np.tan(steer_input)
            offset = -half_track if is_left else half_track
            wheel_steer += np.arctan(
                spec.wheelbase_m * tan_steer / (spec.wheelbase_m + offset * tan_steer)
            )
        # Tyre temperature: the surface follows the power the tyre turns
        # into heat, the air inside follows the surface slowly.
        heat_kw = (np.abs(tyre_long * slip_ratio) + np.abs(tyre_lat * tan_slip)) * m.speed / 1e3
        surface = _lag(
            AMBIENT_C + TYRE_C_PER_KW * heat_kw,
            state.tyre_surface_c[wheel],
            TYRE_SURFACE_TAU_S,
            dt,
        )
        air = _lag(surface, state.tyre_air_c[wheel], TYRE_AIR_TAU_S, dt)
        state.tyre_surface_c[wheel] = float(surface[-1])
        state.tyre_air_c[wheel] = float(air[-1])
        # Lean is anticlockwise seen from behind: static camber leans the
        # top of a left wheel to the right (negative), and the wheels
        # follow part of the body roll.
        camber = STATIC_CAMBER_FRONT_RAD if is_front else STATIC_CAMBER_REAR_RAD
        lean = (-camber if is_left else camber) - (1.0 - CAMBER_GAIN) * m.roll
        prefix = f"wheel_{wheel}_"
        columns[prefix + "susp_deflect_m"] = m.loads[wheel] / spring + bump_now
        columns[prefix + "vertical_load_n"] = load
        columns[prefix + "slip_ratio"] = slip_ratio
        columns[prefix + "tan_slip_angle"] = tan_slip
        columns[prefix + "x_force_n"] = force_x
        columns[prefix + "y_force_n"] = force_y
        columns[prefix + "ang_vel_rads"] = hub_speed * (1.0 + slip_ratio) / car.tyre_radius_m[wheel]
        columns[prefix + "lean_rel_road_rad"] = lean
        columns[prefix + "air_temp_c"] = np.rint(air).astype(np.int64)
        # LFS sends the sliding share of the contact patch as a byte.
        columns[prefix + "slip_fraction"] = (
            np.rint(np.clip(np.hypot(long_use, lat_use), 0.0, 1.0) * 255.0) / 255.0
        )
        columns[prefix + "touching"] = (load > 0.0).astype(np.int64)
        columns[prefix + "steer_rad"] = wheel_steer
    return columns


def _gears(speed: np.ndarray) -> np.ndarray:
    """Gear (1 = first) at every sample: change up at the limit, down with margin."""
    tops = GEAR_TOP_SPEED_MS
    gear = next((g for g, top in enumerate(tops) if speed[0] <= top), len(tops) - 1)
    out = np.empty(speed.size, dtype=np.int64)
    for i, v in enumerate(speed):
        if v > tops[gear] and gear < len(tops) - 1:
            gear += 1
        elif gear > 0 and v * SHIFT_UP_RPM / tops[gear - 1] < DOWNSHIFT_BELOW_RPM:
            gear -= 1
        out[i] = gear + 1
    return out


def _powertrain_columns(
    car: _Car, m: _Motion, forces: _TyreForces, speedometer: np.ndarray, state: StintState
) -> dict[str, np.ndarray]:
    """Gear, revs, pedals and fuel (OutGauge, and the OutSim inputs).

    Leaves the fuel the lap ends with in ``state``.
    """
    dt = float(m.time[1] - m.time[0])
    gear = _gears(speedometer)
    top_in_gear = np.asarray(GEAR_TOP_SPEED_MS)[gear - 1]
    rpm = np.maximum(speedometer / top_in_gear * SHIFT_UP_RPM, IDLE_RPM)
    per_rpm = 2.0 * np.pi / 60.0
    # Flat torque up to the knee, constant power above it.
    max_torque = car.power_w / (np.maximum(rpm, TORQUE_KNEE_RPM) * per_rpm)
    full_drive = max_torque * SHIFT_UP_RPM * per_rpm / top_in_gear  # at the wheels, this gear
    closed = car.engine_braking_n
    throttle = np.clip((forces.engine + closed) / (full_drive + closed), 0.0, 1.0)
    # Full pedal is a little more than the tyres can take at top speed.
    grip_at_top = float(car.grip_g(np.asarray(car.top_speed()), np.asarray(0.0)))
    brake = np.clip(-forces.brakes / (1.05 * car.spec.mu_long * car.mass * grip_at_top), 0.0, 1.0)
    burn = FUEL_IDLE_PER_S + FUEL_PER_KWH * np.maximum(forces.engine, 0.0) * m.speed / 3.6e6
    fuel = np.maximum(state.fuel - np.cumsum(burn) * dt, 0.0)
    state.fuel = float(fuel[-1])
    return {
        "gear": gear + 1,  # OutGauge: 0 = reverse, 1 = neutral, 2 = first
        "speed_ms": speedometer,
        "rpm": rpm,
        "throttle": throttle,
        "brake": brake,
        "fuel": fuel,
        "show_lights": np.where(rpm >= SHIFT_LIGHT_RPM, DL_SHIFT, 0),
        "engine_ang_vel_rads": rpm * per_rpm,
        "max_torque_at_vel_nm": max_torque,
        "input_throttle": throttle,
        "input_brake": brake,
    }


def generate_lap(
    line: TrackLine,
    spec: CarSpec,
    *,
    car: str,
    lap_index: int = 1,
    seed: int = DEFAULT_SEED,
    rate_hz: int = DEFAULT_RATE_HZ,
    state: StintState | None = None,
) -> SyntheticLap:
    """Generate lap ``lap_index`` of a stint; ``state`` is updated for the next one.

    The same ``seed`` and ``lap_index`` always give the same lap, whatever
    was generated before it; only the clock, the fuel and the tyre
    temperatures it starts with come from ``state``.
    """
    if rate_hz not in RATES_HZ:
        raise ValueError(f"rate_hz must be one of {RATES_HZ}")
    state = state if state is not None else StintState()
    model = _Car.from_spec(spec)
    rng = np.random.default_rng([seed, lap_index])
    # What differs from lap to lap: how hard the car is driven, the line
    # (a slow side-to-side offset) and where the samples fall.
    low, high = GRIP_USE_RANGE
    grip_use = low + (high - low) * float(rng.random())
    wander = np.column_stack([rng.random(3) * LINE_WANDER_M / 3.0, rng.random(3) * 2.0 * np.pi])
    sample_phase = 0.05 + 0.9 * float(rng.random())
    path = DrivenPath(line.xyz, pace_ms=line.pace_ms, wander=wander)
    line_at = _timing_line_on(path, line)
    motion = _drive(path, model, grip_use, line_at)

    # The file starts with the first sample after the timing line and ends
    # with the first one after the next crossing, as a capture cuts a lap.
    crossed = float(np.interp(line_at, motion.line_m, motion.time))
    crossed_again = float(np.interp(line_at + path.length, motion.line_m, motion.time))
    lap_time_s = crossed_again - crossed
    dt = 1.0 / rate_hz
    in_lap = math.ceil(lap_time_s / dt - sample_phase)
    t = crossed + (sample_phase + np.arange(in_lap + 1)) * dt
    next_lap = t > crossed_again
    m = motion.at(t)

    if line.geometry is not None:
        ruler = line.geometry.lookup(m.pos[:, 0], m.pos[:, 1])["track_s_m"]
    else:
        ruler = np.mod(m.line_m, path.length)
    since_line = m.travelled_m - np.interp(
        np.where(next_lap, crossed_again, crossed), motion.time, motion.travelled_m
    )

    forces = _tyre_forces(model, m)
    # A driver does not hold the wheel perfectly still.
    tremor = gaussian_filter1d(_noise(rng, t.size), 0.1 * rate_hz, mode="nearest")
    steer_input = forces.steer + STEER_NOISE_RAD * tremor * math.sqrt(0.2 * rate_hz * np.pi**0.5)
    wheels = _wheel_columns(model, m, forces, steer_input, rng, state)
    # The speedometer follows the driven wheels, not the car.
    driven = {"FWD": ("FL", "FR"), "AWD": WHEEL_ORDER}.get(spec.driven, ("RL", "RR"))
    speedometer = np.mean(
        [wheels[f"wheel_{w}_ang_vel_rads"] * model.tyre_radius_m[w] for w in driven], axis=0
    )

    lap_time_ms = round(lap_time_s * 1000.0)
    step_ms = round(1000 / rate_hz)
    data: dict[str, object] = {
        "time_ms": state.next_sample_ms + np.arange(t.size) * step_ms,
        "ang_vel_x": m.ang_vel_x,
        "ang_vel_y": m.ang_vel_y,
        "ang_vel_z": m.yaw_rate,
        "heading": np.pi - np.mod(np.pi - m.heading, 2.0 * np.pi),  # wrapped to (-pi, pi]
        "pitch": m.pitch,
        "roll": m.roll,
        **{f"accel_{axis}": m.acc[:, k] for k, axis in enumerate("xyz")},
        **{f"vel_{axis}": m.vel[:, k] for k, axis in enumerate("xyz")},
        **{f"pos_{axis}": m.pos[:, k] for k, axis in enumerate("xyz")},
        "car": car,
        "clutch": 0.0,
        # LFS does not simulate the next three and sends zero.
        "eng_temp_c": 0.0,
        "oil_temp_c": 0.0,
        "oil_pressure_bar": 0.0,
        "turbo_bar": 0.0,
        "og_flags": OG_FLAGS,
        "dash_lights": DASH_LIGHTS,
        "og_player_id": 1,
        "current_lap_dist_m": since_line,
        "indexed_distance_m": ruler,
        "steer_torque_nm": STEER_TRAIL_M * forces.lat_front,
        "input_steer": steer_input,
        "input_clutch": 0.0,
        "input_handbrake": 0.0,
        **_powertrain_columns(model, m, forces, speedometer, state),
        **wheels,
        # InSim, as it stands at each sample.
        "ctx_track": line.track,
        "ctx_weather": 0,
        "ctx_wind": 0,
        "ctx_view_plid": 1,
        "ctx_view_car": car,
        "ctx_race_in_progress": 0,  # practice: no race, no race distance
        "ctx_race_laps": 0,
        "ctx_qual_minutes": 0,
        "ctx_lfs_version": "",
        "ctx_view_lap_count": state.laps_done + next_lap.astype(np.int64),
        "ctx_view_last_lap_ms": pd.array(
            [lap_time_ms if done else state.last_lap_ms for done in next_lap], dtype="Int64"
        ),
        **dict.fromkeys(
            (
                "ctx_view_last_split1_ms",
                "ctx_view_last_split2_ms",
                "ctx_view_last_split3_ms",
                "ctx_view_last_hlv_code",
                "ctx_view_last_hlv_name",
                "ctx_view_last_hlv_speed_ms",
            ),
            "",
        ),
        "ctx_view_handicap_mass_kg": 0,
        "ctx_view_handicap_t_res": 0,
        "ctx_view_tyre_compounds": "2|2|2|2",  # InSim compound 2 = R3 slick, per wheel
        "ctx_session_generation": 0,  # one session, never restarted
        "ctx_obh_count": 0,
        "ctx_pit_stop_count": 0,
    }
    frame = _rounded(pd.DataFrame(data)[list(SCHEMA_COLUMNS)])

    time_ms = frame["time_ms"].to_numpy()
    state.next_sample_ms = int(time_ms[-1]) + step_ms
    state.laps_done += 1
    state.last_lap_ms = lap_time_ms
    meta = {
        "kind": KIND_LAP,
        "samples": len(frame),
        "car": car,
        "track": line.track,
        "lap_index": lap_index,
        "lap_time_ms": lap_time_ms,
        "complete": True,
        "duration_s": round(float(time_ms[-1] - time_ms[0]) / 1000.0, 3),
        "source": "synthetic",
    }
    return SyntheticLap(frame=frame, meta=meta, lap_time_ms=lap_time_ms)


#: Decimals each channel is written with: enough for the physics, no more
#: (the files are kept in the repository).
_DECIMALS_BY_SUFFIX = {
    "susp_deflect_m": 5,
    "vertical_load_n": 1,
    "slip_ratio": 5,
    "tan_slip_angle": 5,
    "x_force_n": 1,
    "y_force_n": 1,
    "ang_vel_rads": 2,
    "lean_rel_road_rad": 4,
    "slip_fraction": 4,
    "steer_rad": 5,
}
_DECIMALS = {
    "ang_vel_x": 4,
    "ang_vel_y": 4,
    "ang_vel_z": 4,
    "heading": 5,
    "pitch": 4,
    "roll": 4,
    **dict.fromkeys(("accel_x", "accel_y", "accel_z"), 3),
    # Four decimals keep the velocity equal to the change of position per
    # sample (and the acceleration to that of the velocity) at 100 Hz too.
    **dict.fromkeys(("vel_x", "vel_y", "vel_z"), 4),
    **dict.fromkeys(("pos_x", "pos_y", "pos_z"), 4),
    "speed_ms": 3,
    "rpm": 1,
    "throttle": 3,
    "brake": 3,
    "fuel": 5,
    "current_lap_dist_m": 2,
    "indexed_distance_m": 2,
    "steer_torque_nm": 2,
    "engine_ang_vel_rads": 2,
    "max_torque_at_vel_nm": 1,
    "input_throttle": 3,
    "input_brake": 3,
    "input_steer": 5,
}


def decimals_of(column: str) -> int | None:
    """Decimals ``column`` is written with; ``None`` for integers and text."""
    if column.startswith("wheel_"):
        return _DECIMALS_BY_SUFFIX.get(column.split("_", 2)[2])
    return _DECIMALS.get(column)


def _rounded(frame: pd.DataFrame) -> pd.DataFrame:
    """Round every float channel to the decimals it is written with."""
    out = frame.copy()
    for column in out.columns:
        decimals = decimals_of(column)
        if decimals is not None:
            # "+ 0.0" turns the -0.0 that rounding leaves into 0.0.
            out[column] = np.round(out[column].to_numpy(dtype=float), decimals) + 0.0
    return out


def write_lap_csv(lap: SyntheticLap, path: Path) -> None:
    """Write ``lap`` as a capture file: schema line, ``# meta`` line, table."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        fh.write(SCHEMA_HEADER + "\n")
        fh.write(format_meta_line(lap.meta) + "\n")
        lap.frame.to_csv(fh, index=False, lineterminator="\n")


# ---------------------------------------------------------------------------
# Self-check
# ---------------------------------------------------------------------------

#: Largest disagreement a generated lap may show (see :func:`check_lap`).
CHECK_LIMITS = {
    "velocity_vs_position_mps": 0.05,
    "acceleration_vs_velocity_mps2": 0.25,
    "yaw_rate_vs_heading_rads": 0.02,
    "sideslip_deg": 6.0,
    "side_force_vs_mass_n": 5.0,
    "ruler_vs_projection_m": 0.05,
}


def check_lap(frame: pd.DataFrame, spec: CarSpec, line: TrackLine | None = None) -> dict:
    """How well the channels of a lap agree with each other.

    Returns the largest disagreement of each kind (the keys of
    :data:`CHECK_LIMITS`, in the unit of the channel), the share of the
    rigid-body load transfer the wheel loads show (1.0 = all of it, with
    the right sign) and ``ok``: whether everything is within the limits.
    """
    t = frame["time_ms"].to_numpy(dtype=float) / 1000.0

    def gap(values: np.ndarray, rate: np.ndarray) -> float:
        """Largest difference between ``rate`` and the centred difference of ``values``."""
        slope = (values[2:] - values[:-2]) / (t[2:] - t[:-2])
        return float(np.abs(slope - rate[1:-1]).max())

    def column(name: str) -> np.ndarray:
        return frame[name].to_numpy(dtype=float)

    rich = enrich_dataframe(frame, spec)
    report: dict[str, float | bool] = {
        "velocity_vs_position_mps": max(
            gap(column(f"pos_{axis}"), column(f"vel_{axis}")) for axis in "xyz"
        ),
        "acceleration_vs_velocity_mps2": max(
            gap(column(f"vel_{axis}"), column(f"accel_{axis}")) for axis in "xyz"
        ),
        "yaw_rate_vs_heading_rads": gap(np.unwrap(column("heading")), column("ang_vel_z")),
        "sideslip_deg": float(rich["beta_deg"].abs().max()),
        "side_force_vs_mass_n": float(
            (
                sum(frame[f"wheel_{w}_x_force_n"] for w in WHEEL_ORDER)
                - spec.mass_kg * rich["accel_lat_mps2"]
            )
            .abs()
            .max()
        ),
    }
    for axis in ("lat", "long"):
        real = rich[f"transfer_{axis}_n_real"].to_numpy(dtype=float)
        rigid = rich[f"transfer_{axis}_n_theoretical"].to_numpy(dtype=float)
        if axis == "long":  # the measured one also holds the downforce balance
            real = real - np.polyval(np.polyfit(column("speed_ms") ** 2, real - rigid, 1), 0.0)
        report[f"load_transfer_{axis}_share"] = float(np.dot(real, rigid) / np.dot(rigid, rigid))
    if line is not None and line.geometry is not None and "track_s_m" in rich.columns:
        length = line.geometry.lap_length_m
        off = (rich["track_s_m"] - frame["indexed_distance_m"] + 0.5 * length) % length
        report["ruler_vs_projection_m"] = float((off - 0.5 * length).abs().max())
    report["ok"] = bool(
        all(report.get(key, 0.0) <= limit for key, limit in CHECK_LIMITS.items())
        and 0.8 < report["load_transfer_lat_share"] < 1.2
    )
    return report


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def lap_file_name(track: str, car: str, lap_index: int) -> str:
    return f"synthetic_{track.upper()}_{car.upper()}_lap{lap_index:02d}.csv"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    parser.add_argument("track", help="track code with a racing-line table (e.g. BL1)")
    parser.add_argument("car", help="car short name (e.g. FBM)")
    parser.add_argument("--laps", type=int, default=2, help="laps to generate (default 2)")
    parser.add_argument("--out", type=Path, default=Path("assets"), help="output folder")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED, help="random seed (default 42)")
    parser.add_argument(
        "--rate-hz",
        type=int,
        choices=RATES_HZ,
        default=DEFAULT_RATE_HZ,
        help=f"samples per second (default {DEFAULT_RATE_HZ})",
    )
    parser.add_argument(
        "--racing-lines",
        type=Path,
        default=None,
        help="folder with <TRACK>_racing.csv (default: the racing_lines folder of the project)",
    )
    parser.add_argument(
        "--timing-line-m",
        type=float,
        default=None,
        help="ruler position of the timing line (default: known tracks, else 0)",
    )
    parser.add_argument("--no-validate", action="store_true", help="skip the self-check")
    args = parser.parse_args(argv)

    try:
        line = load_track_line(
            args.track, racing_lines_dir=args.racing_lines, timing_line_m=args.timing_line_m
        )
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    car = args.car.upper()
    spec = car_spec_for(car)
    ruler = line.ruler_length_m
    print(
        f"{line.track}: "
        + (f"ruler {ruler:.1f} m" if ruler is not None else "no track ruler")
        + f", timing line at {line.timing_line_m:.1f} m; "
        f"{car}: {spec.mass_kg:.0f} kg, {spec.driven}, mu {spec.mu_lat}/{spec.mu_long}"
    )

    state = StintState()
    all_ok = True
    for lap_index in range(1, args.laps + 1):
        lap = generate_lap(
            line,
            spec,
            car=car,
            lap_index=lap_index,
            seed=args.seed,
            rate_hz=args.rate_hz,
            state=state,
        )
        path = args.out / lap_file_name(line.track, car, lap_index)
        write_lap_csv(lap, path)
        print(
            f"  lap {lap_index}: {lap.lap_time_ms / 1000.0:.3f} s, {len(lap.frame)} samples, "
            f"{path.stat().st_size / 1e6:.2f} MB -> {path}"
        )
        if not args.no_validate:
            report = check_lap(read_csv_dataframe(path), spec, line)
            all_ok = all_ok and bool(report["ok"])
            for key, value in report.items():
                shown = f"{value:.4f}" if isinstance(value, float) else str(value)
                print(f"      {key}: {shown}")
    if not all_ok:
        print("SELF-CHECK FAILED", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
