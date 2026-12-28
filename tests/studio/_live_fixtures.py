"""Realistic live snapshots for the overlay and race-dashboard tests.

:func:`real_snapshot` is a snapshot published by a real capture (XFG at
Blackwood GP, third lap of an eleven-car race, the observed car last and
coasting at 27 km/h). The values are those of the ``live.json`` that the
capture left behind; only the layout is compacted. The modules used to be
tested with invented keys (``speed_kmh``, ``gear``...) that the producer
never publishes, so every one of them was exercised on its "no data"
path only.

:data:`TYRE_ROWS` are tyre rows of the same capture in typical driving
states, in the shape of the snapshot's ``tyres`` entries.
"""

from __future__ import annotations

import copy
import json
from typing import Any

from tests.real_files import REAL_CAPTURE_DIR

#: The ``live.json`` of the capture the fixtures come from. The capture is not
#: part of the repository: tests that read it must skip when it is absent.
REAL_SNAPSHOT_PATH = REAL_CAPTURE_DIR / "live.json"

# pos, plid, name, lap, last ms, best ms, km/h, gap to leader m, s, interval m, s
_STANDINGS = (
    (1, 2, "AI 1", 3, 101259, 101259, 155.2, None, None, None, None),
    (2, 7, "AI 6", 3, 101235, 101235, 151.7, 30.8, 0.71, 30.8, 0.71),
    (3, 4, "AI 3", 3, 101314, 101314, 149.2, 52.9, 1.23, 22.1, 0.52),
    (4, 3, "AI 2", 3, 101393, 101393, 146.3, 73.7, 1.71, 20.8, 0.5),
    (5, 10, "AI 9", 3, 101624, 101624, 142.8, 99.0, 2.3, 25.3, 0.62),
    (6, 9, "AI 8", 3, 101840, 101840, 139.6, 123.4, 2.86, 24.4, 0.62),
    (7, 6, "AI 5", 3, 101796, 101796, 135.7, 142.6, 3.31, 19.2, 0.5),
    (8, 8, "AI 7", 3, 101788, 101788, 132.1, 162.7, 3.77, 20.1, 0.53),
    (9, 5, "AI 4", 3, 101234, 101234, 127.5, 194.2, 4.5, 31.4, 0.86),
    (10, 11, "AI 10", 3, 105476, 105476, 87.1, 311.2, 7.22, 117.0, 3.31),
    (11, 1, "unnamed", 3, 106582, 106582, 27.4, 360.4, 8.36, 49.2, 2.04),
)

# plid, x right m, y forward m, distance m, relative speed m/s, path node
_CARS = (
    (2, 17.6, 512.49, 512.79, 35.49, 105),
    (4, 15.9, 440.86, 441.15, 33.83, 98),
    (7, 16.7, 473.91, 474.21, 34.52, 101),
    (3, 15.04, 405.04, 405.31, 33.02, 95),
    (10, 14.03, 364.94, 365.21, 32.03, 91),
    (6, 12.19, 299.81, 300.06, 30.07, 84),
    (9, 13.15, 332.47, 332.73, 31.15, 87),
    (8, 11.3, 272.7, 272.93, 29.07, 81),
    (5, 9.93, 232.91, 233.12, 27.79, 76),
    (11, 40.58, 46.18, 61.47, 16.57, 51),
    (1, 0.0, 0.0, 0.0, 0.0, 42),
)

# plid, world x m, world y m, position, path node
_CARS_WORLD = (
    (2, 257.23, 24.49, 1, 105),
    (4, 239.06, 93.79, 3, 98),
    (7, 247.43, 61.81, 2, 101),
    (3, 229.99, 128.46, 4, 95),
    (10, 219.87, 167.27, 5, 91),
    (6, 203.62, 230.37, 7, 84),
    (9, 211.73, 198.71, 6, 87),
    (8, 196.98, 256.67, 8, 81),
    (5, 187.3, 295.29, 9, 76),
    (11, 106.22, 466.26, 10, 51),
    (1, 132.45, 521.86, 11, 42),
)

# corner, air temp C, slip fraction, slip ratio, load N, tan slip, fx N, fy N
_TYRES = (
    ("RL", 36.0, 0.008, -0.0, 1793.8, -0.0009, 27.0, -93.4),
    ("RR", 35.0, 0.027, -0.0, 2001.1, -0.0053, -94.4, -83.4),
    ("FL", 58.0, 0.098, -0.012, 3399.9, -0.0009, 35.8, -401.3),
    ("FR", 57.0, 0.098, -0.012, 3100.7, -0.0054, -139.5, -387.8),
)

#: The observed car in the real snapshot.
VIEW_PLID = 1


def tyre_row(
    corner: str,
    temp_c: float,
    slip_frac: float,
    slip_ratio: float,
    load_n: float,
    tan_slip: float,
    fx_n: float,
    fy_n: float,
    touching: bool = True,
) -> dict[str, Any]:
    """One entry of the snapshot's ``tyres`` list."""
    return {
        "corner": corner,
        "temp_c": temp_c,
        "slip_frac": slip_frac,
        "slip_ratio": slip_ratio,
        "load_n": load_n,
        "tan_slip": tan_slip,
        "fx_n": fx_n,
        "fy_n": fy_n,
        "touching": touching,
        # What the capture adds for the time since the snapshot before: here
        # nothing happened in it but what this instant shows.
        "slip_frac_peak": slip_frac,
        "lock": False,
        "spin": False,
        "slide": False,
    }


_WORLD_XY = {plid: (x, y) for plid, x, y, _pos, _node in _CARS_WORLD}

_REAL: dict[str, Any] = {
    "ts": 428818.854,
    "armed": True,
    "samples": 24186,
    "view_plid": VIEW_PLID,
    "view_position": 11,
    "view_lap": 2,
    "view_speed_ms": 7.587,
    "view_speed_kmh": 27.3,
    "view_rpm": 4129.0,
    "view_gear": 2,
    "view_fuel_pct": 47.29,
    "view_throttle": 0.0,
    "view_brake": 0.0,
    "view_clutch": 0.0,
    "view_handbrake": 0.0,
    "view_accel_lat_ms2": -0.196,
    "view_accel_lon_ms2": 0.799,
    "view_max_slip": 0.098,
    "view_max_slip_ratio": 0.012,
    "tyres": [tyre_row(*t) for t in _TYRES],
    "view_x_m": 132.45,
    "view_y_m": 521.86,
    "view_heading_rad": 3.4217,
    "view_node": 42,
    "current_lap_ms": 23298,
    "last_lap_ms": 106582,
    "best_lap_ms": 106582,
    "delta_vs_best_ms": 2749,
    "predicted_lap_ms": 55164,
    "spb_ms": None,
    "fuel_laps_remaining": 38.3,
    "fuel_margin_laps": None,
    "fuel_burn_pct_per_lap": 1.235,
    "ghost_node": 53,
    "view_pit_limiter": False,
    "speed_delta_kmh_vs_best": -61.7,
    "lap_averages_ms": {"stint": 106582, "clean": 106582, "total": 110766},
    "track": "BL1",
    "weather": 0,
    "race_in_progress": 1,
    "session_mode": "race",
    # Published since that capture. How many laps that race was over is not
    # in what it left behind, and neither are the split times of its laps.
    "race_laps_total": None,
    "num_sectors": None,
    "traffic": {
        "ahead_plid": 11,
        "ahead_pos": 10,
        "ahead_gap_m": 49.236076889443666,
        "ahead_gap_s": 6.45863798043751,
        "behind_plid": None,
        "behind_pos": None,
        "behind_gap_m": None,
        "behind_gap_s": None,
        "blue_flag": False,
        "yellow_flag": False,
        "num_cars": 11,
    },
    "standings": [
        {
            "pos": pos,
            "plid": plid,
            "name": name,
            "lap": lap,
            "last_lap_ms": last_ms,
            "best_lap_ms": best_ms,
            "speed_kmh": kmh,
            "rank_mode": "race",
            "view": plid == VIEW_PLID,
            "gap_to_leader_m": gap_m,
            "gap_to_leader_s": gap_s,
            "gap_to_leader_ms": None,
            "interval_m": int_m,
            "interval_s": int_s,
            "interval_ms": None,
            "laps_down": 0,
            "in_pit": False,
            "pit_stops": 0,
            # Published since that capture: where the car is (the capture had
            # it in ``cars_world``), the flags it is shown, whether it has
            # finished and the sectors of its last lap. Nobody had a flag out
            # and nobody had finished; the split times were not kept.
            "x": round(_WORLD_XY[plid][0], 1),
            "y": round(_WORLD_XY[plid][1], 1),
            "blue_flag": False,
            "yellow_flag": False,
            "finished": False,
            "sectors_ms": None,
            "sector_marks": None,
        }
        for pos, plid, name, lap, last_ms, best_ms, kmh, gap_m, gap_s, int_m, int_s in _STANDINGS
    ],
    "cars": [
        {
            "plid": plid,
            "x": x,
            "y": y,
            "d": d,
            "h": 0.0,
            "rel_v": rel_v,
            "view": plid == VIEW_PLID,
            "node": node,
            "lap": 3,
        }
        for plid, x, y, d, rel_v, node in _CARS
    ],
    "cars_world": [
        {
            "plid": plid,
            "x": x,
            "y": y,
            "pos": pos,
            "node": node,
            "lap": 3,
            "view": plid == VIEW_PLID,
        }
        for plid, x, y, pos, node in _CARS_WORLD
    ],
}


class SpyDict(dict):
    """A snapshot (or one of its nested dicts) that notes every key read.

    Paths are written ``key``, ``traffic.key`` and ``standings[].key``.
    The views receive the snapshot by reference, so wrapping it shows
    which of its keys a view really uses.
    """

    def __init__(self, data: dict[str, Any], log: set[str], prefix: str = "") -> None:
        super().__init__(data)
        self._log = log
        self._prefix = prefix

    def _seen(self, key: str, value: Any) -> Any:
        path = f"{self._prefix}{key}"
        self._log.add(path)
        if isinstance(value, dict):
            return SpyDict(value, self._log, f"{path}.")
        if isinstance(value, list):
            return SpyList(value, self._log, f"{path}[].")
        return value

    def get(self, key: str, default: Any = None) -> Any:  # type: ignore[override]
        if dict.__contains__(self, key):
            return self._seen(key, dict.__getitem__(self, key))
        self._log.add(f"{self._prefix}{key}")
        return default

    def __getitem__(self, key: str) -> Any:
        return self._seen(key, dict.__getitem__(self, key))


class SpyList(list):
    """A list of the snapshot whose dict items are :class:`SpyDict`."""

    def __init__(self, data: list[Any], log: set[str], prefix: str) -> None:
        super().__init__(data)
        self._log = log
        self._prefix = prefix

    def _item(self, value: Any) -> Any:
        return SpyDict(value, self._log, self._prefix) if isinstance(value, dict) else value

    def __iter__(self):
        for value in list.__iter__(self):
            yield self._item(value)

    def __getitem__(self, index):  # type: ignore[override]
        value = list.__getitem__(self, index)
        if isinstance(index, slice):
            return SpyList(value, self._log, self._prefix)
        return self._item(value)


def key_paths(snap: dict[str, Any], prefix: str = "") -> set[str]:
    """Every key of *snap*, nested ones as ``a.b`` and ``a[].b``."""
    paths: set[str] = set()
    for key, value in snap.items():
        paths.add(f"{prefix}{key}")
        if isinstance(value, dict):
            paths |= key_paths(value, f"{prefix}{key}.")
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, dict):
                    paths |= key_paths(item, f"{prefix}{key}[].")
    return paths


class ManualClock:
    """A monotonic clock that only moves when the test says so."""

    def __init__(self, now: float = 500.0) -> None:
        self.now = now

    def __call__(self) -> float:
        return self.now


def go_stale(source: Any, clock: ManualClock) -> None:
    """Let the stale timeout of *source* (built on *clock*) run out.

    What happens when the capture stops or the game is paused: no new
    snapshot arrives, and the next look at the clock drops the data.
    """
    clock.now += 2.0
    source._tick()


def next_picture(source: Any, clock: ManualClock, seconds: float = 1.0 / 60.0) -> None:
    """Let *source* ask who moves for a picture, *seconds* after the last one.

    Off screen there is no refresh to follow, and its timer goes by *clock*.
    """
    clock.now += seconds
    source._beat._on_timer()


def show(widget: Any) -> Any:
    """Put *widget* on (off-screen) screen and return it.

    The views only follow the live source while they are shown: a
    hidden module or dashboard ignores the snapshots.
    """
    widget.show()
    return widget


def on_screen(window: Any) -> Any:
    """The window as it is painted on the screen."""
    from PySide6.QtGui import QImage

    img = QImage(window.width(), window.height(), QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(0)
    window.render(img)
    return img


def dispose(*widgets: Any) -> None:
    """Close and delete widgets created by a test."""
    for widget in widgets:
        widget.close()
        widget.deleteLater()


def real_snapshot(**changes: Any) -> dict[str, Any]:
    """A fresh copy of the real snapshot, with top-level *changes* applied."""
    snap = copy.deepcopy(_REAL)
    snap.update(changes)
    return snap


def real_snapshot_from_disk() -> dict[str, Any] | None:
    """The ``live.json`` of the real capture, or ``None`` where it is absent."""
    try:
        return json.loads(REAL_SNAPSHOT_PATH.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


#: Tyre rows of the real lap (XFG, front-wheel drive, road tyres), one per
#: driving state. Speeds and pedals of the sample are in the comments.
TYRE_ROWS: dict[str, dict[str, Any]] = {
    # 126 km/h, full throttle, straight: a driven front wheel.
    "straight": tyre_row("FL", 30.0, 0.196, 0.0147, 2922.6, 0.0015, 128.9, 938.0),
    # 129 km/h, no pedals, straight.
    "coasting": tyre_row("FL", 41.0, 0.020, -0.0002, 2883.0, 0.0005, 91.6, -24.3),
    # 139 km/h, brake 0.99, the wheel still turning (8 m/s2).
    "threshold_braking": tyre_row("FL", 31.0, 0.741, -0.0583, 3281.4, 0.0000, 77.9, -3211.4),
    # 111 km/h, brake 1.00, front wheel locked.
    "locked": tyre_row("FL", 51.0, 1.000, -0.9637, 7796.1, 0.0253, 295.8, -5618.0),
    # 82 km/h, full throttle in a corner, front washing out (10.8 m/s2 lateral).
    "understeer": tyre_row("FL", 42.0, 1.000, 0.1125, 5676.2, 0.6384, 5751.4, -1688.9),
    # 11 km/h, full throttle off the grid, driven wheel spinning.
    "wheelspin": tyre_row("FR", 30.0, 1.000, 5.7106, 2426.1, -0.0054, -5.4, 2531.7),
    # 75 km/h, corner exit on the power: at the peak, not past it.
    "at_the_limit": tyre_row("FL", 33.0, 1.000, 0.0725, 3440.3, 0.1002, 2679.6, 2746.7),
    # Same sample, the loaded rear wheel: working, far from the limit.
    "rear_cornering": tyre_row("RL", 31.0, 0.404, 0.0086, 2149.4, 0.0609, 1494.5, 214.1),
    # 111 km/h under braking: the inside rear wheel off the ground.
    "airborne": tyre_row("RL", 35.0, 0.000, 0.0000, -29.1, 0.0000, -0.0, 0.0, touching=False),
}
