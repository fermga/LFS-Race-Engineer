"""The user's ``cars.json``: hand-written car values and measured calibrations.

One file in the user data folder
(:func:`lfs_telemetry.user_dirs.cars_json_path`) holds everything the user
has to say about cars. It is the third and fourth layer of
:func:`lfs_telemetry.telemetry.observables.resolve_car_spec`::

    {
      "version": 2,
      "cars": {
        "XFG": {
          "mu_lat": 1.02,                  <- typed by the user: any CarSpec field
          "calibration": {                 <- written by `lfs-telemetry calibrate`
            "mass_kg": 1029.4,
            "weight_dist_front": 0.604,
            "left_fraction": 0.501,
            "sample_count": 100,
            "sum_load_n": 10095.0,
            "front_fraction": 0.604
          }
        }
      }
    }

Keys under ``cars`` are car ids as LFS reports them (``XFG``, or the six
characters of a mod), compared as text and without regard to case. A key
that starts with ``_`` is ignored, which is how an example entry is kept
switched off.

Calibration
-----------
When the car is at rest on a flat surface, the four vertical wheel loads
sum to ``mass·g`` and the front/rear ratio yields ``weight_dist_front``
directly. This works for *any* car including mods, because OutSim with
the wheel option sends the per-wheel vertical load regardless of the car
model. :class:`RestCalibrator` detects the rest window and
:class:`CarSpecStore` writes the result into the car's ``calibration``
block, leaving everything else in the file as it was.

The file is the user's
----------------------
It is read tolerantly (UTF-8 with or without a byte-order mark; a wrong
value costs that value, not the file) and never raises into the analysis.
A file that cannot be read at all is reported, left exactly as it is and
**never overwritten**: :meth:`CarSpecStore.save` refuses with
:class:`CarStoreUnreadableError` until the user has repaired or moved it.

Up to 0.5.x the tool kept one flat calibration record per car where the
car's entry now is. Such records are recognised entry by entry (they
carry ``sample_count`` and the like), read as that car's calibration, and
rewritten in the layout above the next time a calibration is saved.
"""

from __future__ import annotations

import copy
import json
import logging
import math
import os
import threading
from collections import deque
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from .. import user_dirs
from .constants import GRAVITY
from .live import TelemetrySample
from .observables import CarSpec, car_key, resolve_car_spec, validate_spec_fields

_LOG = logging.getLogger(__name__)

#: Layout written by this version (see the module docstring).
STORE_VERSION = 2
_CALIBRATION_KEY = "calibration"
#: Keys of a calibration record (:meth:`CarCalibration.to_dict`).
_RECORD_KEYS = frozenset(
    {
        "car_id",
        "mass_kg",
        "weight_dist_front",
        "left_fraction",
        "sample_count",
        "sum_load_n",
        "front_fraction",
        "mu_lat",
        "mu_long",
        "mu_lat_aero_k",
        "mu_sample_count",
    }
)
#: The ones a user would not write by hand: an entry that has any of them
#: at its top level is a record in the flat layout of 0.5.x.
_RECORD_ONLY_KEYS = frozenset(
    {"car_id", "left_fraction", "sample_count", "sum_load_n", "front_fraction", "mu_sample_count"}
)

# Window of samples used to detect "at rest". 1 s @ 100 Hz.
_REST_WINDOW = 100
# Thresholds: speed and acceleration both close to zero, throttle/brake idle.
# NOTE: real LFS rest telemetry shows ~0.06 throttle floor and ~0.3 m/s² accel
# noise from engine vibration even when fully stopped — keep generous margins.
_REST_SPEED_MS = 1.0
_REST_ACCEL_MS2 = 1.0
_REST_INPUT = 0.15


def default_store_path() -> Path:
    """Return the location of the user's ``cars.json``: the user data folder."""
    return user_dirs.cars_json_path()


@dataclass(slots=True)
class CarCalibration:
    """A measured calibration for one car id.

    ``car_id`` is the raw OutGauge car field (uppercased, stripped). For stock
    cars this is the 3-letter short name (e.g. ``FBM``); for mods it's the
    LFS mod id (six hexadecimal characters), always kept as text.
    """

    car_id: str
    mass_kg: float
    weight_dist_front: float
    sample_count: int
    sum_load_n: float  # mean total static load observed (≈ mass·g)
    front_fraction: float  # mean (FL+FR) / total
    left_fraction: float  # mean (FL+RL) / total — for asymmetry detection
    mu_lat: float | None = None  # measured peak lateral grip (a_y/g)
    mu_long: float | None = None  # measured peak longitudinal grip
    mu_lat_aero_k: float | None = None  # μ_lat slope vs v², (m/s)^-2
    mu_sample_count: int = 0

    def to_dict(self) -> dict:
        d = {
            "car_id": self.car_id,
            "mass_kg": round(self.mass_kg, 2),
            "weight_dist_front": round(self.weight_dist_front, 4),
            "left_fraction": round(self.left_fraction, 4),
            "sample_count": self.sample_count,
            "sum_load_n": round(self.sum_load_n, 2),
            "front_fraction": round(self.front_fraction, 4),
        }
        if self.mu_lat is not None:
            d["mu_lat"] = round(self.mu_lat, 4)
        if self.mu_long is not None:
            d["mu_long"] = round(self.mu_long, 4)
        if self.mu_lat_aero_k is not None:
            d["mu_lat_aero_k"] = round(self.mu_lat_aero_k, 8)
        if self.mu_sample_count:
            d["mu_sample_count"] = self.mu_sample_count
        return d

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> CarCalibration:
        return cls(
            car_id=car_key(data["car_id"]),
            mass_kg=float(data["mass_kg"]),
            weight_dist_front=float(data["weight_dist_front"]),
            sample_count=int(data.get("sample_count", 0)),
            sum_load_n=float(data.get("sum_load_n", 0.0)),
            front_fraction=float(data.get("front_fraction", 0.5)),
            left_fraction=float(data.get("left_fraction", 0.5)),
            mu_lat=(float(data["mu_lat"]) if data.get("mu_lat") is not None else None),
            mu_long=(float(data["mu_long"]) if data.get("mu_long") is not None else None),
            mu_lat_aero_k=(
                float(data["mu_lat_aero_k"]) if data.get("mu_lat_aero_k") is not None else None
            ),
            mu_sample_count=int(data.get("mu_sample_count", 0)),
        )

    @property
    def has_rest_measurement(self) -> bool:
        """Whether mass and weight distribution were measured (car at rest)."""
        return self.sample_count > 0 and self.mass_kg > 0

    def _measured(self) -> dict[str, object]:
        raw: dict[str, object] = {}
        if self.has_rest_measurement:
            raw["mass_kg"] = self.mass_kg
            raw["weight_dist_front"] = self.weight_dist_front
        for name in ("mu_lat", "mu_long", "mu_lat_aero_k"):
            value = getattr(self, name)
            if value is not None:
                raw[name] = value
        return raw

    def spec_fields(self) -> dict[str, float | str]:
        """The :class:`CarSpec` fields this calibration measured, and only those.

        Mass and weight distribution when the car was measured at rest;
        the grip coefficients when they were estimated. Geometry is never
        part of a calibration: it keeps coming from the layers below. A
        value outside the accepted range (see
        :func:`~lfs_telemetry.telemetry.observables.validate_spec_fields`)
        is left out.
        """
        fields, _problems = validate_spec_fields(self._measured(), self.car_id)
        if self.has_rest_measurement and not {"mass_kg", "weight_dist_front"} <= fields.keys():
            # One measurement: an impossible mass discredits the split too.
            fields.pop("mass_kg", None)
            fields.pop("weight_dist_front", None)
        return fields

    def merged_over(self, older: CarCalibration | None) -> CarCalibration:
        """This calibration, keeping from ``older`` what this one did not measure.

        A new rest measurement must not wipe the grip estimated earlier,
        and a grip estimate must not wipe the measured mass.
        """
        if older is None:
            return self
        merged = replace(self)
        if not self.has_rest_measurement and older.has_rest_measurement:
            merged.mass_kg = older.mass_kg
            merged.weight_dist_front = older.weight_dist_front
            merged.sample_count = older.sample_count
            merged.sum_load_n = older.sum_load_n
            merged.front_fraction = older.front_fraction
            merged.left_fraction = older.left_fraction
        if self.mu_lat is None and older.mu_lat is not None:
            merged.mu_lat = older.mu_lat
            merged.mu_lat_aero_k = older.mu_lat_aero_k
        if self.mu_long is None and older.mu_long is not None:
            merged.mu_long = older.mu_long
        if not self.mu_sample_count:
            merged.mu_sample_count = older.mu_sample_count
        return merged

    def to_spec(self) -> CarSpec:
        """The :class:`CarSpec` of this car with this calibration applied.

        The calibration is one layer of
        :func:`~lfs_telemetry.telemetry.observables.resolve_car_spec`:
        everything it did not measure comes from the layers below (the
        stock table, a ``CAR_info.bin``, the user's ``cars.json``).
        """
        cars = read_cars_file()
        calibrations = {**cars.calibrations, car_key(self.car_id): self}
        return resolve_car_spec(self.car_id, cars=replace(cars, calibrations=calibrations)).spec


# ---------------------------------------------------------------------------
# Reading cars.json
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class CarsFile:
    """What a ``cars.json`` says, after validation. Never the raw text."""

    path: Path
    #: Whether the file is there at all.
    exists: bool = False
    #: Why the file could not be used (``None``: it is fine, or absent).
    #: A file with an error is never written to.
    error: str | None = None
    #: Car id -> the :class:`CarSpec` fields the user wrote for it.
    user: dict[str, dict[str, float | str]] = field(default_factory=dict)
    #: Car id -> what ``calibrate`` measured.
    calibrations: dict[str, CarCalibration] = field(default_factory=dict)
    #: Values and entries that were left out, one sentence each.
    problems: tuple[str, ...] = ()
    #: The JSON document as read, to write it back without losing anything.
    document: dict[str, Any] | None = None


def _split_entry(entry: dict[str, Any]) -> tuple[dict[str, Any], Any]:
    """Split a car's entry into ``(what the user wrote, calibration record)``.

    In the current layout the record is the ``calibration`` block. An
    entry written by 0.5.x *is* the record; whatever else a user added to
    it since (a wheelbase, say) is theirs.
    """
    if _CALIBRATION_KEY not in entry and not _RECORD_ONLY_KEYS.isdisjoint(entry):
        record = {k: v for k, v in entry.items() if k in _RECORD_KEYS}
        return {k: v for k, v in entry.items() if k not in _RECORD_KEYS}, record
    own = {k: v for k, v in entry.items() if k != _CALIBRATION_KEY}
    return own, entry.get(_CALIBRATION_KEY)


def _parse_cars_document(path: Path, document: dict[str, Any]) -> CarsFile:
    cars = document.get("cars", {})
    if cars is None:
        cars = {}
    if not isinstance(cars, dict):
        return CarsFile(path, exists=True, error='has a "cars" value that is not an object')
    known = set(CarSpec.__dataclass_fields__)
    user: dict[str, dict[str, float | str]] = {}
    calibrations: dict[str, CarCalibration] = {}
    problems: list[str] = []
    for raw_key, entry in cars.items():
        if raw_key.startswith("_"):
            continue  # switched off (the example entry, comments)
        key = car_key(raw_key)
        where = f"{path}: car {raw_key!r}"
        if not key:
            continue
        if not isinstance(entry, dict):
            problems.append(f"{where}: the entry is not an object and is ignored")
            continue
        own, record = _split_entry(entry)
        if record is not None:
            try:
                if not isinstance(record, dict):
                    raise TypeError("not an object")
                calibration = CarCalibration.from_dict({**record, "car_id": key})
            except KeyError as exc:
                problems.append(f"{where}: the calibration has no {exc.args[0]} and is ignored")
            except (TypeError, ValueError) as exc:
                problems.append(f"{where}: the calibration is not usable and is ignored ({exc})")
            else:
                calibrations[key] = calibration
                _fields, issues = validate_spec_fields(
                    calibration._measured(), f"{where}: calibration"
                )
                problems.extend(f"{issue}; the value is ignored" for issue in issues)
        fields, issues = validate_spec_fields(own, where)
        problems.extend(f"{issue}; the value is ignored" for issue in issues)
        unknown = sorted(k for k in own if k not in known and not k.startswith("_"))
        if unknown:
            problems.append(f"{where}: unknown field(s) {', '.join(unknown)} ignored")
        if fields:
            user[key] = fields
    return CarsFile(
        path,
        exists=True,
        user=user,
        calibrations=calibrations,
        problems=tuple(problems),
        document=document,
    )


def _load_cars_file(path: Path) -> CarsFile:
    """Read and validate ``path``. Never raises."""
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return CarsFile(path)
    except OSError as exc:
        return CarsFile(path, exists=True, error=f"cannot be opened ({exc})")
    try:
        # ``utf-8-sig``: Notepad puts a byte-order mark in front.
        text = raw.decode("utf-8-sig")
        # An empty file says nothing and has nothing to lose.
        document = json.loads(text) if text.strip() else {}
    except UnicodeDecodeError:
        return CarsFile(path, exists=True, error="is not UTF-8 text")
    except ValueError as exc:
        return CarsFile(path, exists=True, error=f"is not valid JSON ({exc})")
    if not isinstance(document, dict):
        return CarsFile(path, exists=True, error="does not hold a JSON object")
    return _parse_cars_document(path, document)


_FILES_LOCK = threading.Lock()
# path -> ((mtime_ns, size) or None when absent, parsed file)
_FILES_CACHE: dict[str, tuple[tuple[int, int] | None, CarsFile]] = {}


def read_cars_file(path: Path | None = None) -> CarsFile:
    """Return what the ``cars.json`` at ``path`` says (default: the user's).

    Never raises: a file that is missing gives an empty result, and one
    that cannot be read gives an empty result with ``error`` set. The
    file is parsed again only when it changed on disk, and what is wrong
    with it is logged once each time it changes.
    """
    path = default_store_path() if path is None else Path(path)
    try:
        stat = path.stat()
        ident: tuple[int, int] | None = (stat.st_mtime_ns, stat.st_size)
    except OSError:
        ident = None
    key = str(path)
    with _FILES_LOCK:
        cached = _FILES_CACHE.get(key)
    if cached is not None and cached[0] == ident:
        return cached[1]
    loaded = _load_cars_file(path)
    if loaded.error is not None:
        _LOG.warning(
            "%s %s. It is ignored and left untouched: fix it or move it away.", path, loaded.error
        )
    for problem in loaded.problems:
        _LOG.warning("%s", problem)
    with _FILES_LOCK:
        _FILES_CACHE[key] = (ident, loaded)
    return loaded


def forget_cars_files() -> None:
    """Drop the parsed copies kept by :func:`read_cars_file`."""
    with _FILES_LOCK:
        _FILES_CACHE.clear()


class CarStoreUnreadableError(Exception):
    """``cars.json`` exists but cannot be read, so nothing was written to it.

    Saving would replace whatever the user has in that file with the one
    car just calibrated. The file is left as it is; the user must repair
    it (or move it away) and save again.
    """

    def __init__(self, path: Path, reason: str) -> None:
        super().__init__(f"{path} {reason}; it was left untouched and nothing was saved")
        self.path = path
        self.reason = reason


class CarSpecStore:
    """The calibrations kept in a ``cars.json`` (by default the user's).

    ``put`` records a calibration in memory and ``save`` writes it into
    the ``calibration`` block of its car, touching nothing else in the
    file. ``spec_for`` resolves a car with this store's content,
    including calibrations that have not been saved yet.
    """

    def __init__(self, path: Path | None = None) -> None:
        self.path = Path(path) if path is not None else default_store_path()
        self._file: CarsFile | None = None
        self._pending: dict[str, CarCalibration] = {}

    def load(self) -> None:
        if self._file is None:
            self._file = read_cars_file(self.path)

    @property
    def error(self) -> str | None:
        """Why the file cannot be used, or ``None`` (see :class:`CarsFile`)."""
        self.load()
        assert self._file is not None
        return self._file.error

    def _calibrations(self) -> dict[str, CarCalibration]:
        self.load()
        assert self._file is not None
        return {**self._file.calibrations, **self._pending}

    def get(self, car_id: str | None) -> CarCalibration | None:
        if not car_id:
            return None
        return self._calibrations().get(car_key(car_id))

    def put(self, calibration: CarCalibration) -> None:
        """Record ``calibration``, keeping what an earlier one measured and this one did not."""
        key = car_key(calibration.car_id)
        self._pending[key] = replace(calibration, car_id=key).merged_over(self.get(key))

    def all(self) -> dict[str, CarCalibration]:
        return self._calibrations()

    def user_cars(self) -> dict[str, dict[str, float | str]]:
        """Car id -> the values the user wrote by hand for that car."""
        return dict(self.view().user)

    def view(self) -> CarsFile:
        """The file's content plus the calibrations not saved yet."""
        self.load()
        assert self._file is not None
        return replace(self._file, calibrations=self._calibrations())

    def save(self) -> None:
        """Write the calibrations recorded with :meth:`put` into the file.

        The file is read again first, so whatever the user changed in it
        meanwhile is kept: only the ``calibration`` block of the cars
        calibrated here is replaced. Raises
        :class:`CarStoreUnreadableError`, and writes nothing, if the file
        exists but cannot be read (or the entry of a car to save is not
        an object).
        """
        current = _load_cars_file(self.path)
        if current.error is not None:
            raise CarStoreUnreadableError(self.path, current.error)
        document: dict[str, Any] = copy.deepcopy(current.document) if current.document else {}
        cars = document.get("cars")
        if not isinstance(cars, dict):
            cars = {}
        # Records in the flat layout of 0.5.x move into their car's block.
        for name, entry in list(cars.items()):
            if not isinstance(entry, dict) or _CALIBRATION_KEY in entry:
                continue
            own, record = _split_entry(entry)
            if record is not None:
                record.pop("car_id", None)
                cars[name] = {**own, _CALIBRATION_KEY: record}
        by_key = {car_key(name): name for name in cars if not name.startswith("_")}
        for key, calibration in self._pending.items():
            name = by_key.get(key, key)
            entry = cars.get(name, {})
            if not isinstance(entry, dict):
                # Whatever the user put there, it is not ours to replace.
                raise CarStoreUnreadableError(
                    self.path, f"has an entry for {name!r} that is not an object"
                )
            record = calibration.to_dict()
            record.pop("car_id", None)  # the key of the entry is the id
            entry[_CALIBRATION_KEY] = record
            cars[name] = entry
        ordered: dict[str, Any] = {
            k: v for k, v in document.items() if k not in ("version", "cars")
        }
        ordered["version"] = STORE_VERSION
        ordered["cars"] = cars

        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(self.path.suffix + ".tmp")
        tmp.write_text(json.dumps(ordered, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(tmp, self.path)
        self._file = _load_cars_file(self.path)
        self._pending.clear()

    def spec_for(self, car_id: str | None) -> CarSpec:
        """The :class:`CarSpec` of ``car_id`` with this store's content.

        Same layers as everywhere else
        (:func:`~lfs_telemetry.telemetry.observables.resolve_car_spec`),
        with this store, including calibrations not saved yet, standing
        in for the user's ``cars.json``.
        """
        return resolve_car_spec(car_id, cars=self.view()).spec

    def update_mu_from_df(self, car_id: str, df) -> CarCalibration | None:
        """Estimate μ_lat/μ_long from an observed-telemetry DataFrame and
        merge them into the saved (or default) calibration for ``car_id``.

        Returns the updated :class:`CarCalibration` (also persisted in
        memory; call :meth:`save` to write to disk) or ``None`` if there
        was insufficient data to estimate either coefficient.

        The DataFrame must contain at least ``lat_accel`` and
        ``long_accel`` columns (the output of :func:`observe_window`).
        Mass and weight distribution are taken from any prior rest
        calibration; without one only the grip is stored.
        """
        from .calibrate import estimate_mu_lat, estimate_mu_lat_curve, estimate_mu_long

        mu0, k_aero, _n_bins = estimate_mu_lat_curve(df)
        mu_lat = mu0 if math.isfinite(mu0) else estimate_mu_lat(df)
        mu_long = estimate_mu_long(df)
        if not (math.isfinite(mu_lat) or math.isfinite(mu_long)):
            return None
        key = car_key(car_id)
        existing = self.get(key)
        if existing is None:
            existing = CarCalibration(
                car_id=key,
                mass_kg=0.0,
                weight_dist_front=0.5,
                sample_count=0,
                sum_load_n=0.0,
                front_fraction=0.5,
                left_fraction=0.5,
            )
        else:
            existing = replace(existing)
        if math.isfinite(mu_lat):
            existing.mu_lat = mu_lat * 0.95
            existing.mu_lat_aero_k = k_aero * 0.95 if math.isfinite(k_aero) else 0.0
        if math.isfinite(mu_long):
            existing.mu_long = mu_long * 0.95
        existing.mu_sample_count = len(df)
        self._pending[key] = existing
        return existing


def _is_at_rest(samples: Iterable[TelemetrySample]) -> bool:
    """Return True if the entire window looks like a stationary, on-track car."""
    return _rest_failure(samples) is None


def _rest_failure(samples: Iterable[TelemetrySample]) -> str | None:
    """Return None if the window looks at rest, else a human-readable reason."""
    for s in samples:
        if not s.is_complete:
            return "incomplete sample"
        og = s.outgauge
        os_pkt = s.outsim
        if og is None or os_pkt is None:
            return "missing outsim/outgauge"
        if abs(og.speed_ms) > _REST_SPEED_MS:
            return f"moving (speed={og.speed_ms:.2f} m/s > {_REST_SPEED_MS})"
        if og.throttle > _REST_INPUT:
            return f"throttle={og.throttle:.2f} > {_REST_INPUT}"
        if og.brake > _REST_INPUT:
            return f"brake={og.brake:.2f} > {_REST_INPUT}"
        ax, ay, _ = os_pkt.accel
        mag = (ax * ax + ay * ay) ** 0.5
        if mag > _REST_ACCEL_MS2:
            return f"accel={mag:.2f} m/s² > {_REST_ACCEL_MS2}"
        ext = s.outsim2
        if ext is None or not ext.wheels or len(ext.wheels) != 4:
            return "no extended wheel data"
        for w in ext.wheels:
            if not w.touching:
                return "wheel airborne"
    return None


def _measure(samples: list[TelemetrySample], car_id: str) -> CarCalibration:
    """Average the four wheel loads across the window into a calibration."""
    from ..telemetry.observables import CORNERS
    from ..telemetry.protocol.packets import WHEEL_ORDER

    # Map LFS native order (RL,RR,FL,FR) into FL/FR/RL/RR.
    idx = {name: WHEEL_ORDER.index(name) for name in CORNERS}
    totals = dict.fromkeys(CORNERS, 0.0)
    n = 0
    for s in samples:
        ext = s.outsim2
        if ext is None or not ext.wheels:
            continue
        for name, i in idx.items():
            totals[name] += ext.wheels[i].vertical_load_n
        n += 1
    if n == 0:
        raise ValueError("no usable wheel samples")
    means = {k: v / n for k, v in totals.items()}
    total = sum(means.values())
    front = means["FL"] + means["FR"]
    left = means["FL"] + means["RL"]
    return CarCalibration(
        car_id=car_key(car_id),
        mass_kg=total / GRAVITY,
        weight_dist_front=front / total if total > 0 else 0.5,
        sample_count=n,
        sum_load_n=total,
        front_fraction=front / total if total > 0 else 0.5,
        left_fraction=left / total if total > 0 else 0.5,
    )


class RestCalibrator:
    """Streaming detector that emits a calibration when the car is at rest.

    Usage::

        cal = RestCalibrator()
        for sample in stream:
            new = cal.feed(sample)
            if new is not None:
                store.put(new); store.save()
    """

    def __init__(self, window: int = _REST_WINDOW) -> None:
        self.window = window
        self._buffer: deque[TelemetrySample] = deque(maxlen=window)

    def feed(self, sample: TelemetrySample) -> CarCalibration | None:
        self._buffer.append(sample)
        if len(self._buffer) < self.window:
            return None
        og = sample.outgauge
        if og is None:
            return None
        car_id = (og.car or "").strip()
        if not car_id:
            return None
        if not _is_at_rest(self._buffer):
            return None
        cal = _measure(list(self._buffer), car_id)
        # consume the window so we don't re-emit on every tick
        self._buffer.clear()
        return cal

    def diagnose(self) -> str | None:
        """Return why the current buffer is *not* at rest, or None if it is.

        Useful for live UIs / CLIs that want to tell the user why the
        calibration hasn't fired yet.
        """
        if len(self._buffer) < self.window:
            return f"buffering ({len(self._buffer)}/{self.window})"
        return _rest_failure(self._buffer)


__all__ = [
    "STORE_VERSION",
    "CarCalibration",
    "CarSpecStore",
    "CarStoreUnreadableError",
    "CarsFile",
    "RestCalibrator",
    "default_store_path",
    "forget_cars_files",
    "read_cars_file",
]
