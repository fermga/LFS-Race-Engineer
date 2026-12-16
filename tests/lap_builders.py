"""Synthetic laps on a track ruler, as an LFS capture would contain them.

A car is driven along a ruler of a given length with a speed that depends
on where it is, and sampled at a fixed rate. The table has the columns
the lap analysis reads:

* ``time_ms``: the session clock,
* ``indexed_distance_m``: the track ruler, wrapping to 0 at the finish
  line (what LFS calls ``IndexedDistance``),
* ``current_lap_dist_m``: distance travelled in the lap, which grows a
  little faster than the ruler (the car does not follow the centre line)
  and which LFS leaves at 0 during the first lap of a race,
* ``speed_ms`` and the OutSim velocity (``vel_x`` / ``vel_y``).

Nothing here needs a capture file or an LFS install.

At the end, two helpers for tests of code that computes on worker threads
(:class:`GarbageWitness`, :func:`automatic_collector`, :func:`eager_collector`,
:func:`settle_worker_gc`).
"""

from __future__ import annotations

import contextlib
import gc
import math
import threading
import time
from collections.abc import Callable
from pathlib import Path

import numpy as np
import pandas as pd

from lfs_telemetry.telemetry.car_calibration import CarSpec
from lfs_telemetry.telemetry.lap import LapTelemetry
from lfs_telemetry.telemetry.lap_position import lap_axis_from_frame
from lfs_telemetry.telemetry.replay import SCHEMA_HEADER

#: Ruler length of the made-up track the builders use by default.
LENGTH = 1000.0


def wavy_speed(position_m: float, *, length_m: float = LENGTH, scale: float = 1.0) -> float:
    """A lap with three slow and three fast places, the same every lap."""
    return scale * (30.0 + 14.0 * math.sin(6.0 * math.pi * position_m / length_m))


def drive(
    *,
    start_m: float,
    end_m: float,
    length_m: float = LENGTH,
    speed: Callable[[float], float] | None = None,
    dt_s: float = 0.01,
    t0_ms: int = 5_000,
    travelled: str | None = "reset",
    line_factor: float = 1.01,
    track: str | None = None,
    car: str = "XFG",
    extra: dict[str, object] | None = None,
) -> pd.DataFrame:
    """Samples of a car driven from ``start_m`` to ``end_m`` of the lap axis.

    Positions are those of the continuous lap axis: 0 is a crossing of the
    finish line, negative is before it, ``length_m`` is the next crossing.
    ``speed`` gives the speed at a position (m/s); by default
    :func:`wavy_speed`. ``travelled`` chooses the ``current_lap_dist_m``
    column: ``"reset"`` (restarts at each crossing, ``line_factor`` times
    the ruler distance), ``"zero"`` (all zeros, the first lap of a race)
    or ``None`` (no such column).
    """
    if speed is None:

        def speed(position_m: float) -> float:
            return wavy_speed(position_m, length_m=length_m)

    positions = [float(start_m)]
    speeds = [float(speed(start_m))]
    while positions[-1] < end_m:
        positions.append(positions[-1] + speeds[-1] * dt_s)
        speeds.append(float(speed(positions[-1])))
    pos = np.array(positions)
    vel = np.array(speeds)
    n = pos.size
    data: dict[str, object] = {
        "time_ms": t0_ms + np.round(np.arange(n) * dt_s * 1000.0).astype(np.int64),
        "indexed_distance_m": np.mod(pos, length_m),
        "speed_ms": vel,
        # Driving north: the OutSim velocity is a world-frame vector.
        "vel_x": np.zeros(n),
        "vel_y": vel,
        "vel_z": np.zeros(n),
        "car": np.array([car] * n, dtype=object),
    }
    if travelled == "reset":
        data["current_lap_dist_m"] = np.mod(pos, length_m) * line_factor
    elif travelled == "zero":
        data["current_lap_dist_m"] = np.zeros(n)
    if track is not None:
        data["ctx_track"] = np.array([track] * n, dtype=object)
    data.update(extra or {})
    return pd.DataFrame(data)


def as_lap(frame: pd.DataFrame, *, name: str | None = None) -> LapTelemetry:
    """Wrap a table as a lap (generic car, nothing enriched)."""
    return LapTelemetry(
        raw=frame.reset_index(drop=True),
        car=CarSpec(),
        source_path=Path(name) if name else None,
    )


def row_at(frame: pd.DataFrame, position_m: float) -> int:
    """First row of ``frame`` at or beyond ``position_m``.

    Positions are counted as in :func:`drive`: 0 is the first crossing of
    the finish line in ``frame`` (in a file of several laps the lap axis
    may take a later lap as its origin).
    """
    axis = lap_axis_from_frame(frame)
    position = axis.position_m
    if axis.crossings.size and axis.track_length_m:
        first = int(axis.crossings[0])
        position = position - round(position[first] / axis.track_length_m) * axis.track_length_m
    return int(np.flatnonzero(position >= position_m)[0])


def flying_lap(*, margin_m: float = 30.0, **kwargs) -> pd.DataFrame:
    """One lap with ``margin_m`` of track before the line and after the next."""
    length = float(kwargs.get("length_m", LENGTH))
    return drive(start_m=-margin_m, end_m=length + margin_m, **kwargs)


def write_capture(path: Path, frame: pd.DataFrame, *, meta_line: str | None = None) -> Path:
    """Write ``frame`` as a capture file: schema line, optional meta line, table."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as fp:
        fp.write(SCHEMA_HEADER + "\n")
        if meta_line:
            fp.write(meta_line + "\n")
        frame.to_csv(fp, index=False, lineterminator="\n")
    return path


def schema_frame(n: int = 400, *, outsim2: bool = True, speed_ms: float = 30.0) -> pd.DataFrame:
    """A table with every column of the capture schema, as a capture writes it.

    The car drives north at ``speed_ms`` in a gentle weave. With
    ``outsim2=False`` the table is what LFS's basic 64-byte OutSim packet
    gives: the per-wheel columns, the OutSim inputs, the steering torque
    and the lap distances are there (the schema always writes them) but
    empty.
    """
    from lfs_telemetry.telemetry.protocol.packets import WHEEL_ORDER
    from lfs_telemetry.telemetry.replay import SCHEMA_COLUMNS

    t = np.arange(n) * 0.01
    weave = 0.05 * np.sin(2.0 * np.pi * t / 4.0)
    data: dict[str, object] = dict.fromkeys(SCHEMA_COLUMNS, np.nan)
    data.update(
        {
            "time_ms": (t * 1000.0).round().astype(np.int64),
            "ang_vel_x": 0.0,
            "ang_vel_y": 0.0,
            "ang_vel_z": np.gradient(weave, t),
            "heading": weave,
            "pitch": 0.0,
            "roll": 0.0,
            "accel_x": 0.3 * np.cos(2.0 * np.pi * t / 4.0),
            "accel_y": 0.2,
            "accel_z": 0.0,
            "vel_x": -speed_ms * np.sin(weave),
            "vel_y": speed_ms * np.cos(weave),
            "vel_z": 0.0,
            "pos_x": np.cumsum(-speed_ms * np.sin(weave)) * 0.01,
            "pos_y": np.cumsum(speed_ms * np.cos(weave)) * 0.01,
            "pos_z": 0.0,
            "car": "XFG",
            "gear": 4,
            "speed_ms": speed_ms,
            "rpm": 5000.0,
            "throttle": 0.5 + 0.4 * np.sin(2.0 * np.pi * t / 3.0),
            "brake": 0.0,
            "clutch": 0.0,
            "fuel": np.linspace(0.5, 0.49, n),
            "eng_temp_c": 85.0,
            "oil_temp_c": 90.0,
            "oil_pressure_bar": 4.0,
            "turbo_bar": 0.0,
            "og_flags": 0,
            "dash_lights": 0,
            "show_lights": 0,
            "og_player_id": 1,
        }
    )
    if outsim2:
        data.update(
            {
                "current_lap_dist_m": speed_ms * t * 1.01,
                "indexed_distance_m": speed_ms * t,
                "steer_torque_nm": 20.0 * np.sin(2.0 * np.pi * t / 4.0),
                "engine_ang_vel_rads": 520.0,
                "max_torque_at_vel_nm": 150.0,
                "input_throttle": 0.5 + 0.4 * np.sin(2.0 * np.pi * t / 3.0),
                "input_brake": 0.0,
                "input_steer": 0.03 * np.sin(2.0 * np.pi * t / 4.0),
                "input_clutch": 0.0,
                "input_handbrake": 0.0,
            }
        )
        for wheel in WHEEL_ORDER:
            data.update(
                {
                    f"wheel_{wheel}_susp_deflect_m": 0.02 + 0.004 * np.sin(2.0 * np.pi * t / 0.5),
                    f"wheel_{wheel}_vertical_load_n": 2500.0,
                    f"wheel_{wheel}_slip_ratio": 0.01,
                    f"wheel_{wheel}_tan_slip_angle": 0.02,
                    f"wheel_{wheel}_x_force_n": 100.0,
                    f"wheel_{wheel}_y_force_n": 300.0,
                    f"wheel_{wheel}_ang_vel_rads": 100.0,
                    f"wheel_{wheel}_lean_rel_road_rad": 0.0,
                    f"wheel_{wheel}_air_temp_c": 60.0,
                    f"wheel_{wheel}_slip_fraction": 0.1,
                    f"wheel_{wheel}_touching": 1,
                    f"wheel_{wheel}_steer_rad": 0.0,
                }
            )
    return pd.DataFrame(data, index=range(n))[list(SCHEMA_COLUMNS)]


class GarbageWitness:
    """Cyclic garbage that says on which thread the collector freed it.

    ``GarbageWitness.scatter()`` leaves a handful of unreachable cycles
    behind, as closed windows and dialogs do; only the cyclic collector
    can free them, and each one records the thread that did in
    ``freed_on``. Use it with :func:`eager_collector`: a collection that
    starts on a worker thread shows up as a worker in that list.
    """

    def __init__(self, freed_on: list[threading.Thread]) -> None:
        self._freed_on = freed_on
        self._me = self  # the cycle

    def __del__(self) -> None:
        self._freed_on.append(threading.current_thread())

    @classmethod
    def scatter(cls, count: int = 20) -> list[threading.Thread]:
        freed_on: list[threading.Thread] = []
        for _ in range(count):
            cls(freed_on)
        return freed_on


def settle_worker_gc(timeout_s: float = 10.0) -> None:
    """Wait until no worker of an earlier test keeps the collector paused.

    A window that a test built and did not close may still have laps or
    captures on their way; their results are delivered here. Fails if the
    pause does not end, because nothing can then be said about it.
    """
    from PySide6.QtCore import QCoreApplication

    from lfs_telemetry.studio import worker_gc

    deadline = time.monotonic() + timeout_s
    while worker_gc.paused() and time.monotonic() < deadline:
        QCoreApplication.processEvents()
        time.sleep(0.005)
    assert not worker_gc.paused(), "an earlier test left workers running"


@contextlib.contextmanager
def automatic_collector():
    """Python's automatic garbage collector switched on, and put back as it was.

    It may be off when a test starts: an application can keep it off for
    good and collect by other means. A test of what switches it off and
    on needs it on.
    """
    was_enabled = gc.isenabled()
    gc.enable()
    try:
        yield
    finally:
        if not was_enabled:
            gc.disable()


@contextlib.contextmanager
def eager_collector():
    """A garbage collector that runs after very few allocations, on whoever makes them.

    Starts from a clean slate (nothing is due) and puts everything back at
    the end. With it, a thread that allocates a few dozen objects is sure
    to trigger a collection, which is what a test needs to tell on which
    thread collections happen. Only for tests whose threads are all their
    own: any other thread that computes would trigger collections too.
    """
    thresholds = gc.get_threshold()
    gc.collect()
    gc.set_threshold(50, 2, 2)
    try:
        with automatic_collector():
            yield
    finally:
        gc.set_threshold(*thresholds)
