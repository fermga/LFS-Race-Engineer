"""Car data and structural observations.

Two things live here. The car's numbers (:class:`CarSpec`, the stock
table and :func:`resolve_car_spec`, which puts together the built-in
table, a ``CAR_info.bin``, the user's ``cars.json`` and a calibration,
field by field) are what the analysis of a lap uses.

The observations (:func:`observe_sample`, :func:`observe_window`) are a
library function for the calibration estimators; Studio does not show
them and the enrichment of a lap does not use them. With the extended
OutSim options LFS sends per-wheel loads, forces and slip, and those are
used as they are. The basic 64-byte OutSim packet has none of them, so
for such samples these two functions reconstruct **structural proxies**
that are consistent with the nodal equation:

* per-corner *vertical load proxy* from the car-frame longitudinal and
  lateral acceleration (:func:`quasi_static_corner_loads_n`: rigid-body
  load transfer with the car's mass distribution);
* per-corner *lateral demand* from yaw-rate and steered axle geometry;
* per-corner *longitudinal demand* from accel/brake plus driven-axle policy;
* a *thermal proxy* that integrates ``demand²·dt`` per corner (since LFS
  does not expose tyre temps in OutSim/OutGauge, this proxy stands in for
  the structural strain accumulated by each corner).

These quantities are intentionally dimensionless or normalized so that the
downstream analysis layers can consume corner observables uniformly.
"""

from __future__ import annotations

import contextlib
import logging
import math
import os
import struct
import threading
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np
import pandas as pd

from .. import user_dirs
from .constants import GRAVITY
from .frames import world_to_car
from .live import TelemetrySample
from .protocol.packets import WHEEL_ORDER, WHEEL_ORDER_CANON

if TYPE_CHECKING:  # pragma: no cover
    from .car_calibration import CarsFile
    from .car_info_bin import CarInfoBin

logger = logging.getLogger(__name__)

# Canonical UI/engineering wheel order (FL, FR, RL, RR). Re-exported from
# ``protocol.packets.WHEEL_ORDER_CANON`` for back-compat with the historical
# ``CORNERS`` name used throughout this module.
CORNERS: tuple[str, ...] = WHEEL_ORDER_CANON


# ---------------------------------------------------------------------------
# Stock cars
# ---------------------------------------------------------------------------

#: Mass of the LFS driver, added to the published mass of each car: 70 kg.
#: Two real files agree with it. The header of an LX4 lap (RAF, "mass: kg
#: including driver") says 583.6 kg for a 499 kg car, and the wheel loads
#: of an XFG capture with half a tank average 1024 kg over a lap for a
#: 942 kg car: the published mass, the driver and 12 to 15 kg of fuel.
DRIVER_MASS_KG: float = 70.0

#: "Total Mass" of each of the 20 LFS cars as published on its official
#: page, https://www.lfs.net/cars/<CODE> (read on 2026-12-16). It is the
#: car alone: no driver and no fuel (see :data:`DRIVER_MASS_KG`).
STOCK_KERB_MASS_KG: dict[str, float] = {
    "UF1": 600.0,
    "XFG": 942.0,
    "XRG": 1150.0,
    "LX4": 499.0,
    "LX6": 539.0,
    "RB4": 1210.0,
    "FXO": 1136.0,
    "XRT": 1223.0,
    "RAC": 800.0,
    "FZ5": 1380.0,
    "UFR": 600.0,
    "XFR": 840.0,
    "FXR": 1100.0,
    "XRR": 1100.0,
    "FZR": 1100.0,
    "MRT": 221.0,
    "FBM": 465.0,
    "FOX": 490.0,
    "FO8": 600.0,
    "BF1": 530.0,
}

# Built-in values of the 20 LFS cars, by car code (the first of the layers
# described in :func:`resolve_car_spec`).
#
# * ``mass_kg`` is not written here: it is the published mass plus the
#   driver, set right below the table from :data:`STOCK_KERB_MASS_KG`. Fuel
#   is not included (half a tank is 10 to 25 kg, 1 to 3 %).
# * ``driven`` is the drivetrain of the official page.
# * ``weight_dist_front`` is an estimate for the car *with its driver*,
#   which is what the load-transfer channels need. The official page gives
#   the distribution of the empty car, and the driver moves it by up to 4
#   points either way (XFG: 56.9 % published, 60.7 % measured on a real
#   capture; LX4: 46.0 % published, 42.7 % measured on a real RAF lap).
# * wheelbase, track widths and ``cg_height_m`` are estimates. A
#   ``CAR_info.bin`` exported by LFS replaces them with the real ones.
#
# mu_lat / mu_long are *peak* tyre coefficients used by the quasi-static
# racing-line model. They are conservative defaults derived from category:
#   - road tyres, no aero  : ~1.00 / 0.95
#   - sport / road super   : ~1.10 / 1.00
#   - GTR (slicks + aero)  : ~1.30 / 1.20
#   - Formula (slicks+wing): ~1.45-1.70 / 1.25-1.45
# Real values vary with setup, fuel and tyre wear.
_CAR_SPECS: dict[str, dict[str, float | str]] = {
    # ---- Road / street ----
    "UF1": {
        "wheelbase_m": 2.13,
        "track_front_m": 1.30,
        "track_rear_m": 1.30,
        "cg_height_m": 0.50,
        "weight_dist_front": 0.62,
        "driven": "FWD",
        "mu_lat": 0.95,
        "mu_long": 0.90,
    },
    "XFG": {
        "wheelbase_m": 2.43,
        "track_front_m": 1.40,
        "track_rear_m": 1.40,
        "cg_height_m": 0.50,
        "weight_dist_front": 0.61,
        "driven": "FWD",
        "mu_lat": 1.00,
        "mu_long": 0.95,
    },
    "XRG": {
        "wheelbase_m": 2.55,
        "track_front_m": 1.42,
        "track_rear_m": 1.42,
        "cg_height_m": 0.50,
        "weight_dist_front": 0.55,
        "driven": "RWD",
        "mu_lat": 1.00,
        "mu_long": 0.95,
    },
    "LX4": {
        "wheelbase_m": 2.30,
        "track_front_m": 1.45,
        "track_rear_m": 1.40,
        "cg_height_m": 0.40,
        "weight_dist_front": 0.46,
        "driven": "RWD",
        "mu_lat": 1.10,
        "mu_long": 1.00,
    },
    "LX6": {
        "wheelbase_m": 2.30,
        "track_front_m": 1.45,
        "track_rear_m": 1.40,
        "cg_height_m": 0.40,
        "weight_dist_front": 0.47,
        "driven": "RWD",
        "mu_lat": 1.15,
        "mu_long": 1.05,
    },
    "RB4": {
        "wheelbase_m": 2.50,
        "track_front_m": 1.46,
        "track_rear_m": 1.46,
        "cg_height_m": 0.50,
        "weight_dist_front": 0.55,
        "driven": "AWD",
        "mu_lat": 1.05,
        "mu_long": 1.00,
    },
    "FXO": {
        "wheelbase_m": 2.55,
        "track_front_m": 1.48,
        "track_rear_m": 1.48,
        "cg_height_m": 0.50,
        "weight_dist_front": 0.60,
        "driven": "FWD",
        "mu_lat": 1.05,
        "mu_long": 1.00,
    },
    "XRT": {
        "wheelbase_m": 2.55,
        "track_front_m": 1.46,
        "track_rear_m": 1.46,
        "cg_height_m": 0.50,
        "weight_dist_front": 0.55,
        "driven": "RWD",
        "mu_lat": 1.05,
        "mu_long": 1.00,
    },
    "RAC": {
        "wheelbase_m": 2.36,
        "track_front_m": 1.45,
        "track_rear_m": 1.42,
        "cg_height_m": 0.42,
        "weight_dist_front": 0.46,
        "driven": "RWD",
        "mu_lat": 1.15,
        "mu_long": 1.05,
    },
    "FZ5": {
        "wheelbase_m": 2.27,
        "track_front_m": 1.50,
        "track_rear_m": 1.55,
        "cg_height_m": 0.45,
        "weight_dist_front": 0.40,
        "driven": "RWD",
        "mu_lat": 1.10,
        "mu_long": 1.00,
    },
    # ---- GTR (slicks + aero) ----
    "UFR": {
        "wheelbase_m": 2.13,
        "track_front_m": 1.40,
        "track_rear_m": 1.40,
        "cg_height_m": 0.40,
        "weight_dist_front": 0.55,
        "driven": "FWD",
        "mu_lat": 1.30,
        "mu_long": 1.20,
    },
    "XFR": {
        "wheelbase_m": 2.43,
        "track_front_m": 1.50,
        "track_rear_m": 1.50,
        "cg_height_m": 0.40,
        "weight_dist_front": 0.58,
        "driven": "FWD",
        "mu_lat": 1.30,
        "mu_long": 1.20,
    },
    "FXR": {
        "wheelbase_m": 2.55,
        "track_front_m": 1.55,
        "track_rear_m": 1.55,
        "cg_height_m": 0.40,
        "weight_dist_front": 0.55,
        "driven": "AWD",
        "mu_lat": 1.35,
        "mu_long": 1.25,
        "mu_lat_aero_k": 5e-5,
    },
    "XRR": {
        "wheelbase_m": 2.55,
        "track_front_m": 1.55,
        "track_rear_m": 1.55,
        "cg_height_m": 0.40,
        "weight_dist_front": 0.50,
        "driven": "RWD",
        "mu_lat": 1.35,
        "mu_long": 1.25,
        "mu_lat_aero_k": 5e-5,
    },
    "FZR": {
        "wheelbase_m": 2.27,
        "track_front_m": 1.55,
        "track_rear_m": 1.60,
        "cg_height_m": 0.40,
        "weight_dist_front": 0.42,
        "driven": "RWD",
        "mu_lat": 1.35,
        "mu_long": 1.25,
        "mu_lat_aero_k": 5e-5,
    },
    # ---- Formula / single-seater ----
    "FBM": {
        "wheelbase_m": 2.59,
        "track_front_m": 1.42,
        "track_rear_m": 1.36,
        "cg_height_m": 0.28,
        "weight_dist_front": 0.447,
        "driven": "RWD",
        "mu_lat": 1.40,
        "mu_long": 1.20,
    },
    "MRT": {
        "wheelbase_m": 1.75,
        "track_front_m": 1.30,
        "track_rear_m": 1.30,
        "cg_height_m": 0.28,
        "weight_dist_front": 0.40,
        "driven": "RWD",
        "mu_lat": 1.20,
        "mu_long": 1.10,
    },
    "FOX": {
        "wheelbase_m": 2.55,
        "track_front_m": 1.50,
        "track_rear_m": 1.40,
        "cg_height_m": 0.30,
        "weight_dist_front": 0.42,
        "driven": "RWD",
        "mu_lat": 1.50,
        "mu_long": 1.30,
        "mu_lat_aero_k": 1e-4,
    },
    "FO8": {
        "wheelbase_m": 2.80,
        "track_front_m": 1.65,
        "track_rear_m": 1.55,
        "cg_height_m": 0.30,
        "weight_dist_front": 0.42,
        "driven": "RWD",
        "mu_lat": 1.60,
        "mu_long": 1.35,
        "mu_lat_aero_k": 1.5e-4,
    },
    "BF1": {
        "wheelbase_m": 3.10,
        "track_front_m": 1.80,
        "track_rear_m": 1.55,
        "cg_height_m": 0.28,
        "weight_dist_front": 0.45,
        "driven": "RWD",
        "mu_lat": 1.70,
        "mu_long": 1.45,
        "mu_lat_aero_k": 2.5e-4,
    },
}
# The one rule for the stock masses: published mass + driver.
for _code, _kerb_kg in STOCK_KERB_MASS_KG.items():
    _CAR_SPECS[_code]["mass_kg"] = _kerb_kg + DRIVER_MASS_KG


@dataclass(slots=True, frozen=True)
class CarSpec:
    """Static car parameters used to map global telemetry to per-corner load.

    The defaults describe a generic single-seater (about a FOX). They are
    what a car nobody knows gets, field by field: see
    :func:`resolve_car_spec` for where the values of a known car come from.
    """

    mass_kg: float = 600.0  # the car with its driver (stock table: published mass + 70 kg)
    wheelbase_m: float = 2.55
    track_front_m: float = 1.50
    track_rear_m: float = 1.40
    cg_height_m: float = 0.30  # above the ground
    weight_dist_front: float = 0.42  # fraction of static load on front axle
    driven: str = "RWD"  # "RWD" | "FWD" | "AWD"
    mu_lat: float = 1.40  # peak lateral tyre coefficient at v=0
    mu_long: float = 1.20  # peak longitudinal tyre coefficient
    # Effective lateral grip grows with downforce: F_aero ∝ v^2 → normalized
    # μ gain ∝ v^2. ``mu_lat_aero_k`` is the slope of μ_lat over v^2 in
    # (m/s)^-2. Zero for road cars without aero. Tuned per-car via
    # :func:`lfs_telemetry.telemetry.calibrate.estimate_mu_lat_curve`.
    mu_lat_aero_k: float = 0.0
    g: float = GRAVITY
    # Reference steering torque in N·m **at the front wheels** (what OutSim
    # ``SteerTorque`` reports), used to normalise ``ffb_load_ratio``: set
    # it to the torque at which your force feedback saturates and time
    # above 1.0 is clipping. ``None`` = normalise each lap by its own
    # peak torque instead (see ``derived.steer_torque_reference_nm``).
    steer_torque_ref_nm: float | None = None

    def mu_lat_at(self, speed_ms: float | np.ndarray) -> float | np.ndarray:
        """Effective lateral grip coefficient at the given speed.

        Linear in v² (downforce model). Capped at ``2 × mu_lat`` so the
        extrapolation doesn't blow up at very high v.
        """
        if self.mu_lat_aero_k == 0.0:
            return self.mu_lat
        v2 = np.asarray(speed_ms, dtype=float) ** 2
        mu = self.mu_lat + self.mu_lat_aero_k * v2
        return np.minimum(mu, 2.0 * self.mu_lat)

    def static_corner_loads_n(self) -> dict[str, float]:
        wf = self.weight_dist_front
        wr = 1.0 - wf
        front = self.mass_kg * self.g * wf / 2.0
        rear = self.mass_kg * self.g * wr / 2.0
        return {"FL": front, "FR": front, "RL": rear, "RR": rear}


# ---------------------------------------------------------------------------
# Where a car's values come from: one resolver, four layers
# ---------------------------------------------------------------------------

LAYER_DEFAULT = "default"
LAYER_STOCK = "stock"
LAYER_CAR_INFO = "car_info"
LAYER_USER = "user"
LAYER_CALIBRATION = "calibration"
#: The layers in the order they are applied: each one replaces, field by
#: field, what the ones before it said.
CAR_DATA_LAYERS: tuple[str, ...] = (LAYER_STOCK, LAYER_CAR_INFO, LAYER_USER, LAYER_CALIBRATION)

_SPEC_FIELDS: tuple[str, ...] = tuple(CarSpec.__dataclass_fields__)

# Accepted range of each numeric field (inclusive). Wide enough for a kart
# and a truck, narrow enough to stop a value in the wrong unit (grams,
# millimetres, percent) or a NaN from reaching the physics.
_FIELD_RANGES: dict[str, tuple[float, float]] = {
    "mass_kg": (50.0, 5000.0),
    "wheelbase_m": (0.3, 6.0),
    "track_front_m": (0.0, 3.5),  # 0 for a single front wheel
    "track_rear_m": (0.0, 3.5),
    "cg_height_m": (0.02, 2.0),
    "weight_dist_front": (0.05, 0.95),
    "mu_lat": (0.1, 5.0),
    "mu_long": (0.1, 5.0),
    "mu_lat_aero_k": (0.0, 0.01),
    "g": (1.0, 30.0),
    "steer_torque_ref_nm": (1.0, 5000.0),
}
_DRIVEN_VALUES = ("RWD", "FWD", "AWD")


def car_key(car: object) -> str:
    """Key under which a car is looked up: its id as text, trimmed, upper case.

    A car id is text even when it looks like a number: mods are known by
    six hexadecimal characters, so ``012345`` and ``12e345`` are valid ids
    and are never turned into 12345 or into infinity. Lookups use the
    whole key: ``BF1ABC`` is not a BF1.
    """
    if car is None:
        return ""
    return str(car).strip().upper()


def validate_spec_fields(
    raw: Mapping[str, object], where: str
) -> tuple[dict[str, float | str], list[str]]:
    """Keep the entries of ``raw`` that are usable :class:`CarSpec` values.

    Returns ``(fields, problems)``: the accepted fields, and one sentence
    for each value that was refused (wrong type, out of range, not
    finite), starting with ``where``. Names that are not fields of
    :class:`CarSpec` are ignored here; a ``null`` means "not given".
    """
    fields: dict[str, float | str] = {}
    problems: list[str] = []
    for name in _SPEC_FIELDS:
        if name not in raw:
            continue
        value = raw[name]
        if value is None:
            continue
        if name == "driven":
            text = value.strip().upper() if isinstance(value, str) else ""
            if text in _DRIVEN_VALUES:
                fields[name] = text
            else:
                problems.append(f"{where}: driven={value!r} is not one of RWD, FWD, AWD")
            continue
        low, high = _FIELD_RANGES[name]
        number = (
            float(value) if isinstance(value, int | float) and not isinstance(value, bool) else None
        )
        if number is None or not math.isfinite(number) or not low <= number <= high:
            problems.append(
                f"{where}: {name}={value!r} is not a number between {low:g} and {high:g}"
            )
            continue
        fields[name] = number
    return fields, problems


@dataclass(frozen=True)
class ResolvedCarSpec:
    """The values in use for a car and the layer each one came from."""

    car: str
    spec: CarSpec
    #: Field name -> one of :data:`CAR_DATA_LAYERS`, or ``"default"`` for a
    #: field no layer knows (the generic value of :class:`CarSpec`).
    sources: dict[str, str]

    @property
    def known(self) -> bool:
        """Whether any layer knows this car at all."""
        return any(source != LAYER_DEFAULT for source in self.sources.values())


def resolve_car_spec(car: object, *, cars: CarsFile | None = None) -> ResolvedCarSpec:
    """Put together the :class:`CarSpec` of ``car`` from every source.

    There is one way a car gets its values. Four layers are applied in
    this order, and each one only replaces the fields it actually has:

    1. ``stock``: the built-in table of the 20 LFS cars
       (:data:`_CAR_SPECS`).
    2. ``car_info``: the ``CAR_info.bin`` LFS exports from its garage,
       found in the LFS folder or in the user data folder
       (:func:`car_info_folders`). Mass, wheelbase, track widths, height
       of the centre of gravity, weight distribution and driven wheels.
    3. ``user``: the entry of the car in the user's ``cars.json``
       (:func:`lfs_telemetry.user_dirs.cars_json_path`), with whatever
       fields the user wrote.
    4. ``calibration``: what ``lfs-telemetry calibrate`` measured on the
       car, stored in the same file.

    So a ``cars.json`` entry with only ``mu_lat`` changes only ``mu_lat``,
    and a calibration (mass, weight distribution) keeps the geometry and
    the grip of the layers below. A field no layer has keeps the generic
    default of :class:`CarSpec` and is reported as ``"default"``.

    The car is matched by its exact id (:func:`car_key`) in every layer.
    Nothing here raises for bad data: an unreadable or wrong value is
    logged and that value, or that layer, is left out.

    ``cars`` replaces the user's ``cars.json`` (a store at another path,
    or one with unsaved calibrations).
    """
    from .car_calibration import read_cars_file  # car_calibration imports this module

    key = car_key(car)
    if cars is None:
        cars = read_cars_file()
    layers: list[tuple[str, Mapping[str, float | str]]] = []
    if key:
        layers.append((LAYER_STOCK, _CAR_SPECS.get(key, {})))
        layers.append((LAYER_CAR_INFO, _car_info_fields(key)))
        layers.append((LAYER_USER, cars.user.get(key, {})))
        calibration = cars.calibrations.get(key)
        layers.append((LAYER_CALIBRATION, calibration.spec_fields() if calibration else {}))
    values: dict[str, float | str] = {}
    sources: dict[str, str] = dict.fromkeys(_SPEC_FIELDS, LAYER_DEFAULT)
    for layer, layer_fields in layers:
        for name, value in layer_fields.items():
            values[name] = value
            sources[name] = layer
    return ResolvedCarSpec(car=key, spec=CarSpec(**values), sources=sources)  # type: ignore[arg-type]


def car_spec_for(car_name: str | None) -> CarSpec:
    """Return the :class:`CarSpec` in use for the given LFS car id.

    Shorthand for ``resolve_car_spec(car_name).spec``: the built-in table,
    then the car's ``CAR_info.bin``, then the user's ``cars.json``, then
    the calibration, field by field. A car nobody knows gets the generic
    defaults of :class:`CarSpec`.
    """
    return resolve_car_spec(car_name).spec


# --- CAR_info.bin: where the exports are looked for ------------------------

# Guards the module-level caches below. Laps are loaded on worker threads
# while the GUI thread may be resolving a car too.
_CACHE_LOCK = threading.RLock()


@dataclass(frozen=True)
class _CarInfoEntry:
    path: Path
    info: CarInfoBin
    fields: dict[str, float | str]


# Identity of the candidate files (path, mtime, size) -> what they hold.
_CAR_INFO_CACHE: tuple[tuple[tuple[str, int, int], ...], dict[str, _CarInfoEntry]] | None = None
# Identity of the settings file -> the LFS folder in use (see _lfs_dir).
_LFS_DIR_CACHE: tuple[tuple[str, int, int], Path | None] | None = None


def _lfs_dir() -> Path | None:
    """The user's LFS folder, or ``None`` when it is not known.

    The folder chosen in the application (Tools > Configure LFS...) when
    there is one, otherwise the install LFS itself registered in Windows
    or one of the usual locations (:func:`lfs_paths.autodetect_lfs_dir`).

    In portable mode (``LFS_RACE_ENGINEER_HOME`` set, which is also how
    the test-suite runs) only the chosen folder counts: nothing outside
    the data folder is probed, so the same data folder gives the same car
    data on every machine.
    """
    global _LFS_DIR_CACHE
    settings_file = user_dirs.settings_path()
    try:
        stat = settings_file.stat()
        ident = (str(settings_file), stat.st_mtime_ns, stat.st_size)
    except OSError:
        ident = (str(settings_file), -1, -1)  # no settings yet: nothing was chosen
    with _CACHE_LOCK:
        if _LFS_DIR_CACHE is not None and _LFS_DIR_CACHE[0] == ident:
            return _LFS_DIR_CACHE[1]
    from .. import lfs_paths  # local: the settings need Qt, the telemetry core does not

    folder: Path | None = None
    with contextlib.suppress(Exception):
        if ident[1] >= 0:
            folder = lfs_paths.get_lfs_dir()
        if folder is None and user_dirs.home_override() is None:
            folder = lfs_paths.autodetect_lfs_dir()
    with _CACHE_LOCK:
        _LFS_DIR_CACHE = (ident, folder)
    return folder


def user_car_info_bin_dir() -> Path:
    """Folder in the user data folder for copies of ``CAR_info.bin`` files.

    For exports that are not in the LFS folder of this machine (LFS runs
    on another computer, a file someone sent). Not created here.
    """
    return user_dirs.data_dir() / "car_info"


def car_info_folders() -> list[Path]:
    """Folders searched for ``CAR_info.bin`` exports, in order of preference.

    The LFS folder first (``data`` and ``data/raf``, where LFS keeps what
    it writes for analysis tools): that is the car as it is set up now.
    Then :func:`user_car_info_bin_dir`. Never the application's own
    install folder or the current directory.
    """
    folders: list[Path] = []
    lfs_dir = _lfs_dir()
    if lfs_dir is not None:
        folders += [lfs_dir / "data", lfs_dir / "data" / "raf"]
    folders.append(user_car_info_bin_dir())
    return folders


def _car_info_key(path: Path, info: CarInfoBin) -> str:
    """Car id a ``CAR_info.bin`` file is about.

    From the file name when it carries one (``XFG_CAR_info.bin``,
    ``XFG_info.bin``), otherwise from the short name stored inside the
    file (a plain ``CAR_info.bin``).
    """
    stem = path.stem.upper()
    name = ""
    for suffix in ("_CAR_INFO", "_INFO"):
        if stem.endswith(suffix):
            name = stem[: -len(suffix)]
            break
    if name in ("", "CAR"):
        name = info.short_name
    return car_key(name)


def _car_info_index() -> dict[str, _CarInfoEntry]:
    """Every readable ``CAR_info.bin`` of :func:`car_info_folders`, by car id.

    Listing three small folders costs well under a millisecond, so it is
    done on every lookup and the files are parsed again only when one of
    them changed: an export made while the application runs is picked up
    by the next lap that is loaded.
    """
    global _CAR_INFO_CACHE
    from .car_info_bin import parse_car_info_bin

    candidates: list[tuple[str, int, int]] = []
    for folder in car_info_folders():
        try:
            with os.scandir(folder) as entries:
                found = sorted(
                    (e for e in entries if e.name.lower().endswith("info.bin") and e.is_file()),
                    key=lambda e: e.name.lower(),
                )
                for entry in found:
                    stat = entry.stat()
                    candidates.append((entry.path, stat.st_mtime_ns, stat.st_size))
        except OSError:
            continue  # the folder is not there
    ident = tuple(candidates)
    with _CACHE_LOCK:
        if _CAR_INFO_CACHE is not None and _CAR_INFO_CACHE[0] == ident:
            return _CAR_INFO_CACHE[1]
    index: dict[str, _CarInfoEntry] = {}
    for file_name, _mtime, _size in candidates:
        path = Path(file_name)
        try:
            info = parse_car_info_bin(path)
        except (OSError, ValueError, struct.error) as exc:
            logger.warning("ignoring %s: not a readable CAR_info.bin (%s)", path, exc)
            continue
        key = _car_info_key(path, info)
        if not key or key in index:
            continue  # an earlier folder already has this car
        raw = info.to_car_spec_kwargs()
        if not info.driver_on_board:
            # CarSpec.mass_kg is the car with its driver; the file says it
            # was exported without one.
            raw["mass_kg"] = float(raw["mass_kg"]) + DRIVER_MASS_KG
        fields, problems = validate_spec_fields(raw, str(path))
        for problem in problems:
            logger.warning("%s; the value is ignored", problem)
        index[key] = _CarInfoEntry(path=path, info=info, fields=fields)
    with _CACHE_LOCK:
        _CAR_INFO_CACHE = (ident, index)
    return index


def _car_info_fields(key: str) -> dict[str, float | str]:
    entry = _car_info_index().get(key)
    return entry.fields if entry is not None else {}


def load_car_info_bin_for(key: str) -> CarInfoBin | None:
    """Return the parsed ``CAR_info.bin`` of the car ``key``, if there is one.

    Looked up by the exact car id in :func:`car_info_folders`.
    """
    entry = _car_info_index().get(car_key(key))
    return entry.info if entry is not None else None


def reload_car_registry() -> None:
    """Forget everything cached about car data files.

    Not needed in normal use: ``cars.json`` and the ``CAR_info.bin`` files
    are read again whenever they change on disk.
    """
    global _CAR_INFO_CACHE, _LFS_DIR_CACHE
    from .car_calibration import forget_cars_files

    with _CACHE_LOCK:
        _CAR_INFO_CACHE = None
        _LFS_DIR_CACHE = None
    forget_cars_files()


def import_car_info_bin(
    source: Path,
    *,
    target_key: str | None = None,
) -> tuple[Path, CarInfoBin]:
    """Validate a ``CAR_info.bin`` and copy it into the user data folder.

    The file is parsed first to make sure it really is a CAR_info.bin
    export; on success it is copied into :func:`user_car_info_bin_dir`
    under the canonical ``<key>_CAR_info.bin`` filename and
    ``(destination_path, parsed)`` is returned.

    Parameters
    ----------
    source:
        Path to the user-chosen ``.bin`` file.
    target_key:
        Optional explicit car short name (e.g. ``"FBM"``). When omitted
        the key is inferred from the source filename if it matches the
        ``<key>_CAR_info.bin`` pattern, otherwise from the parsed
        ``short_name`` field.
    """
    from .car_info_bin import parse_car_info_bin

    src = Path(source)
    if not src.is_file():
        raise FileNotFoundError(f"{src} does not exist")
    info = parse_car_info_bin(src)
    key = car_key(target_key) or _car_info_key(src, info)
    if not key:
        raise ValueError("Could not infer car short name; pass target_key explicitly.")
    dst_dir = user_car_info_bin_dir()
    dst_dir.mkdir(parents=True, exist_ok=True)
    dst = dst_dir / f"{key}_CAR_info.bin"
    # ``shutil.copyfile`` preserves contents without metadata; that's all
    # we need. Use a local import to avoid pulling shutil at module load.
    import shutil

    shutil.copyfile(src, dst)
    return dst, info


def import_car_info_bins_from_lfs(
    lfs_dir: Path,
) -> tuple[list[tuple[str, Path]], list[tuple[Path, str]]]:
    """Copy every ``*_CAR_info.bin`` of an LFS install into the user data folder.

    Only needed to keep copies: the exports of the configured LFS folder
    are read where they are (:func:`car_info_folders`).

    Returns ``(imported, failed)`` where ``imported`` is a list of
    ``(car_key, destination_path)`` for successful copies and
    ``failed`` is a list of ``(source_path, error_message)`` for
    files that could not be parsed or written.
    """
    from ..lfs_config import find_lfs_car_info_bins

    imported: list[tuple[str, Path]] = []
    failed: list[tuple[Path, str]] = []
    for src in find_lfs_car_info_bins(Path(lfs_dir)):
        try:
            dst, _info = import_car_info_bin(src)
        except (OSError, ValueError, struct.error) as exc:
            failed.append((src, f"{type(exc).__name__}: {exc}"))
            continue
        # Recover the canonical key from the destination filename
        # (``<KEY>_CAR_info.bin``).
        key = dst.stem
        if key.upper().endswith("_CAR_INFO"):
            key = key[: -len("_CAR_INFO")]
        imported.append((key.upper(), dst))
    return imported, failed


def quasi_static_corner_loads_n(
    spec: CarSpec, long_accel: float, lat_accel: float
) -> dict[str, float]:
    """Per-wheel vertical loads of a rigid car under steady acceleration.

    ``long_accel`` (m/s², + forwards) and ``lat_accel`` (m/s², + to the
    right) are car-frame accelerations. Starting from the static loads:

    * longitudinal: ``ΔF = m·a_long·h/L`` moves from the front axle to
      the rear axle (it comes back under braking), half on each wheel;
    * lateral: each axle moves its own ``ΔF = m_axle·a_lat·h/track_axle``
      from its right wheel to its left wheel, so a right-hand corner
      (``a_lat`` > 0) loads the left, outside, wheels. The outside wheel
      gains the whole ``ΔF`` and the inside one loses it.

    A wheel cannot pull on the road, so loads stop at zero. A spec
    without a wheelbase or a track gives no transfer on that axis.

    Only used for captures without per-wheel OutSim data; nothing in the
    application calls this path at present.
    """
    static = spec.static_corner_loads_n()
    m, h = spec.mass_kg, spec.cg_height_m
    front_share = spec.weight_dist_front
    d_long = m * long_accel * h / spec.wheelbase_m if spec.wheelbase_m > 0 else 0.0
    d_lat_front = (
        m * front_share * lat_accel * h / spec.track_front_m if spec.track_front_m > 0 else 0.0
    )
    d_lat_rear = (
        m * (1.0 - front_share) * lat_accel * h / spec.track_rear_m
        if spec.track_rear_m > 0
        else 0.0
    )
    return {
        "FL": max(0.0, static["FL"] - d_long / 2.0 + d_lat_front),
        "FR": max(0.0, static["FR"] - d_long / 2.0 - d_lat_front),
        "RL": max(0.0, static["RL"] + d_long / 2.0 + d_lat_rear),
        "RR": max(0.0, static["RR"] + d_long / 2.0 - d_lat_rear),
    }


@dataclass(slots=True)
class StructuralObservation:
    """Per-sample structural state for the car-as-NFR."""

    time_s: float
    speed_ms: float
    yaw_rate: float  # rad/s
    pitch: float  # rad
    roll: float  # rad
    long_accel: float  # m/s² (car frame, +fwd; rotated from world axes)
    lat_accel: float  # m/s² (car frame, +right; rotated from world axes)
    vert_accel: float  # m/s² (world Z, +up; gravity not included)
    throttle: float
    brake: float
    corner_load_n: dict[str, float] = field(default_factory=dict)
    corner_lateral_demand: dict[str, float] = field(default_factory=dict)
    corner_long_demand: dict[str, float] = field(default_factory=dict)


def observe_sample(sample: TelemetrySample, spec: CarSpec) -> StructuralObservation:
    """Project one fused sample into structural observables.

    When ``sample.outsim2.wheels`` is present (extended OutSim with
    OSO_WHEELS), use real per-wheel ``vertical_load_n``, ``slip_ratio`` and
    ``tan_slip_angle`` instead of quasi-static estimates.
    """
    if not sample.is_complete:
        raise ValueError("sample must contain both OutSim and OutGauge data")
    os_pkt = sample.outsim
    og_pkt = sample.outgauge
    if os_pkt is None or og_pkt is None:
        raise ValueError("sample.is_complete returned True but outsim/outgauge are None")

    # OutSim accel is a world-frame vector (X east, Y north, Z up); the
    # heading rotates its horizontal part into the car frame (+forward,
    # +right). See ``frames`` for the conventions.
    world_ax, world_ay, vert_a = os_pkt.accel
    long_arr, lat_arr = world_to_car(world_ax, world_ay, os_pkt.heading)
    long_a = float(long_arr)
    lat_a = float(lat_arr)
    yaw_rate = os_pkt.ang_vel[2]

    real_wheels = sample.outsim2.wheels if sample.outsim2 is not None else None

    if real_wheels is not None and len(real_wheels) == 4:
        # Real per-corner data path. WHEEL_ORDER from LFS is RL, RR, FL, FR;
        # CORNERS uses FL, FR, RL, RR — remap explicitly.
        by_lfs = dict(zip(WHEEL_ORDER, real_wheels, strict=True))
        loads = {c: float(by_lfs[c].vertical_load_n) for c in CORNERS}
        # Lateral demand: load × |tan(slip angle)| (proxy for cornering work).
        lat_demand = {
            c: float(by_lfs[c].vertical_load_n * abs(by_lfs[c].tan_slip_angle)) for c in CORNERS
        }
        # Longitudinal demand: load × |slip ratio| (proxy for tractive work).
        long_demand = {
            c: float(by_lfs[c].vertical_load_n * abs(by_lfs[c].slip_ratio)) for c in CORNERS
        }
    else:
        # Quasi-static fallback (basic OutSim only).
        loads = quasi_static_corner_loads_n(spec, long_a, lat_a)
        a_y_g = lat_a / spec.g
        lat_demand = {c: loads[c] * abs(a_y_g) for c in CORNERS}
        a_x_g = long_a / spec.g
        driven = spec.driven.upper()
        drive_corners = {
            "RWD": ("RL", "RR"),
            "FWD": ("FL", "FR"),
            "AWD": CORNERS,
        }.get(driven, ("RL", "RR"))
        long_demand = {}
        for c in CORNERS:
            if a_x_g >= 0.0:
                long_demand[c] = loads[c] * a_x_g if c in drive_corners else 0.0
            else:
                long_demand[c] = loads[c] * abs(a_x_g)

    return StructuralObservation(
        time_s=sample.time_ms / 1000.0,
        speed_ms=og_pkt.speed_ms,
        yaw_rate=yaw_rate,
        pitch=os_pkt.pitch,
        roll=os_pkt.roll,
        long_accel=long_a,
        lat_accel=lat_a,
        vert_accel=vert_a,
        throttle=og_pkt.throttle,
        brake=og_pkt.brake,
        corner_load_n=loads,
        corner_lateral_demand=lat_demand,
        corner_long_demand=long_demand,
    )


def observe_window(
    samples: Iterable[TelemetrySample],
    spec: CarSpec | None = None,
) -> pd.DataFrame:
    """Vectorize a stream of samples into a tidy DataFrame for analysis."""
    spec = spec or CarSpec()
    rows = []
    for s in samples:
        if not s.is_complete:
            continue
        obs = observe_sample(s, spec)
        row: dict[str, float] = {
            "time_s": obs.time_s,
            "speed_ms": obs.speed_ms,
            "yaw_rate": obs.yaw_rate,
            "pitch": obs.pitch,
            "roll": obs.roll,
            "long_accel": obs.long_accel,
            "lat_accel": obs.lat_accel,
            "vert_accel": obs.vert_accel,
            "throttle": obs.throttle,
            "brake": obs.brake,
        }
        for c in CORNERS:
            row[f"load_{c}"] = obs.corner_load_n[c]
            row[f"lat_dem_{c}"] = obs.corner_lateral_demand[c]
            row[f"long_dem_{c}"] = obs.corner_long_demand[c]
        rows.append(row)
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(rows).sort_values("time_s").reset_index(drop=True)
    return df
