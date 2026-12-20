"""The set-up of a car, as LFS saves it from the garage.

LFS sends no set-up over InSim, OutSim or OutGauge. What the garage holds
is in ``data/setups/<CAR>_<name>.set``: 132 bytes that start with
``SRSETT``. The set-ups LFS ships for each car are built into the game
and have no file until the driver saves one under a name.

The layout below is the one of the LFS Manual wiki
(https://en.lfsmanual.net/wiki/File_Formats, section SET; the developers
publish no specification of this file), checked against the set-up LFS
0.8D installs and against 55 set-ups of 27 cars saved by LFS versions
250 to 252 (format versions 2 and 3): every one reads, and springs,
dampers, bars, ride heights, pressures, angles and gear ratios come out
in the ranges the garage allows. Springs and anti-roll bars are stored
in N/m and dampers in N·s/m (the garage shows kN/m and kN·s/m).

Two things the file does not say. How many gears the car has: a car with
five leaves an old value in the sixth, so whoever uses the ratios must
know the car. And which differentials it has: a front-wheel-drive car
still carries numbers for a rear one.

Writing is as careful as the format asks for, since nobody publishes it.
:func:`parse_setup` keeps the bytes it was given (:attr:`CarSetup.raw`);
:func:`with_values` changes the values asked for and leaves every other
byte as it was: brake force and balance, steering lock, wings, final
drive and gear ratios, and what the garage sets on each axle
(:data:`AXLE_SETTINGS`: ride height, spring, dampers, anti-roll bar, toe,
camber, tyre type and pressure, and the differential). The set-up advice proposes
some of them; the test bench sweeps the rest to measure what they do.
:func:`write_setup` never writes over a file that exists. What is
written is a new set-up under a new name, for the driver to pick in the
garage: the one it was made from stays.
"""

from __future__ import annotations

import math
import struct
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

SETUP_SIZE = 132
SETUP_MAGIC = b"SRSETT"
#: Format versions (byte 8) this reader has been checked against or the
#: wiki documents with the same layout.
KNOWN_FORMAT_VERSIONS = (2, 3)

DIFF_TYPES = ("open", "locked", "viscous", "clutch pack")
CENTRE_DIFF_TYPES = ("open", "viscous")
TYRE_BRANDS = ("Cromo Plain", "Cromo", "Torro", "Michelin", "Evostar")
#: Tyre types in the order of the byte: slicks R1 to R4, then road and off-road.
TYRE_TYPES = ("R1", "R2", "R3", "R4", "Road super", "Road normal", "Hybrid", "Knobbly")

#: The camber adjust a set-up file can hold, in degrees (a byte, in tenths).
CAMBER_RANGE_DEG = (-4.5, 4.5)

_FLAG_ASYMMETRIC = 0x01
_FLAG_TRACTION_CONTROL = 0x02
_FLAG_ABS = 0x04


class SetupError(ValueError):
    """The bytes are not a set-up file this reader understands."""


@dataclass(frozen=True, slots=True)
class AxleSetup:
    """What the garage sets on one axle."""

    #: The ride height: the length of the spring with no load on it (LFS Manual),
    #: against a reference of the car. More is a higher car with more travel
    #: before the bump stop; it is under zero in some cars.
    ride_height_m: float
    spring_n_per_m: float
    bump_damping_ns_per_m: float
    rebound_damping_ns_per_m: float
    anti_roll_n_per_m: float
    #: Toe in degrees, positive = toe in.
    toe_deg: float
    #: Front axle only; 0 on the rear one, which has no such setting.
    caster_deg: float
    #: Camber adjustment of the left and right wheel, in degrees.
    camber_left_deg: float
    camber_right_deg: float
    pressure_left_kpa: int
    pressure_right_kpa: int
    tyre_type: str
    #: "open", "locked", "viscous" or "clutch pack".
    diff_type: str
    diff_preload_nm: int
    diff_viscous_torque: int
    diff_power_lock_pct: int
    diff_coast_lock_pct: int


@dataclass(frozen=True, slots=True)
class CarSetup:
    """One set-up file."""

    #: Car code and set-up name, from the file name ("" when unknown).
    car: str
    name: str
    format_version: int
    asymmetric: bool
    abs_on: bool
    traction_control_on: bool
    tyre_brand: str
    brake_strength_nm: float
    #: Share of the braking the front axle is given, in per cent.
    brake_balance_front_pct: int
    handbrake_strength_nm: float
    engine_brake_reduction: int
    front_wing_deg: int
    rear_wing_deg: int
    steering_lock_deg: int
    parallel_steer_pct: int
    final_drive: float
    #: Ratios of gears 1 to 7; ``None`` for a gear the file leaves at zero.
    gear_ratios: tuple[float | None, ...]
    centre_diff_type: str
    centre_diff_viscous_torque: int
    #: Share of the torque sent to the front axle by the centre differential.
    centre_diff_front_pct: int
    traction_control_slip: float
    traction_control_engage_speed: int
    voluntary_mass_kg: int
    voluntary_intake_restriction_pct: int
    passengers: int
    front: AxleSetup
    rear: AxleSetup
    #: The bytes of the file, as read.
    raw: bytes

    def gears(self) -> tuple[float, ...]:
        """The ratios the file holds, first gear first (see the module on stale ones)."""
        return tuple(ratio for ratio in self.gear_ratios if ratio is not None)


def _name(table: tuple[str, ...], index: int) -> str:
    return table[index] if 0 <= index < len(table) else f"#{index}"


def _gear(data: bytes, offset: int) -> float | None:
    """A gear ratio: the 16-bit value 0..65534 stands for 0.5..7.5; 0 is "not set"."""
    word = struct.unpack_from("<H", data, offset)[0]
    return None if word == 0 else 0.5 + word * 7.0 / 65534.0


def _axle(data: bytes, base: int, *, toe: int, caster: bool) -> AxleSetup:
    """The axle block that starts at ``base`` (ride height); ``toe`` is its toe byte.

    Only the front axle has a caster setting: the byte in its place on
    the rear axle is not one (LFS 0.8D leaves 20 there).
    """
    ride, spring, bump, rebound, bar = struct.unpack_from("<5f", data, base)
    left_kpa, right_kpa = struct.unpack_from("<2H", data, toe + 12)
    return AxleSetup(
        ride_height_m=ride,
        spring_n_per_m=spring,
        bump_damping_ns_per_m=bump,
        rebound_damping_ns_per_m=rebound,
        anti_roll_n_per_m=bar,
        toe_deg=(data[toe] - 9) / 10.0,
        caster_deg=data[toe + 1] / 10.0 if caster else 0.0,
        camber_left_deg=(data[toe + 4] - 45) / 10.0,
        camber_right_deg=(data[toe + 5] - 45) / 10.0,
        pressure_left_kpa=left_kpa,
        pressure_right_kpa=right_kpa,
        tyre_type=_name(TYRE_TYPES, data[toe + 2]),
        diff_type=_name(DIFF_TYPES, data[toe + 8]),
        diff_preload_nm=data[toe + 7] * 10,
        diff_viscous_torque=data[toe + 9],
        diff_power_lock_pct=data[toe + 10],
        diff_coast_lock_pct=data[toe + 11],
    )


def parse_setup(data: bytes, *, car: str = "", name: str = "") -> CarSetup:
    """Read the 132 bytes of a ``.set`` file.

    Raises :class:`SetupError` when they are not a set-up file or carry a
    format version this reader has no layout for.
    """
    if len(data) != SETUP_SIZE or data[:6] != SETUP_MAGIC:
        raise SetupError(f"not an LFS set-up file ({len(data)} bytes, starts {data[:6]!r})")
    version = data[8]
    if version not in KNOWN_FORMAT_VERSIONS:
        raise SetupError(f"set-up format version {version} is not one this reader knows")
    flags = data[12]
    gears = tuple(_gear(data, offset) for offset in (36, 38, 40, 42, 44, 46, 32))
    final = _gear(data, 34)
    return CarSetup(
        car=car,
        name=name,
        format_version=version,
        asymmetric=bool(flags & _FLAG_ASYMMETRIC),
        abs_on=bool(flags & _FLAG_ABS),
        traction_control_on=bool(flags & _FLAG_TRACTION_CONTROL),
        tyre_brand=_name(TYRE_BRANDS, data[15]),
        brake_strength_nm=struct.unpack_from("<f", data, 16)[0],
        brake_balance_front_pct=data[26],
        handbrake_strength_nm=struct.unpack_from("<f", data, 72)[0],
        engine_brake_reduction=data[27],
        front_wing_deg=data[21],
        rear_wing_deg=data[20],
        steering_lock_deg=data[24],
        parallel_steer_pct=data[25],
        final_drive=final if final is not None else 0.0,
        gear_ratios=gears,
        centre_diff_type=_name(CENTRE_DIFF_TYPES, data[28]),
        centre_diff_viscous_torque=data[29],
        centre_diff_front_pct=data[31],
        traction_control_slip=data[50] / 10.0,
        traction_control_engage_speed=data[51],
        voluntary_mass_kg=data[22],
        voluntary_intake_restriction_pct=data[23],
        passengers=data[48],
        front=_axle(data, 92, toe=116, caster=True),
        rear=_axle(data, 52, toe=76, caster=False),
        raw=bytes(data),
    )


def setup_file_name(path: str | Path) -> tuple[str, str]:
    """``(car, name)`` of a set-up file called ``<CAR>_<name>.set`` ("" for what is missing)."""
    stem = Path(path).stem
    car, separator, name = stem.partition("_")
    return (car, name) if separator else ("", stem)


def read_setup(path: str | Path) -> CarSetup:
    """Read a ``.set`` file; the car and the name come from the file name."""
    car, name = setup_file_name(path)
    return parse_setup(Path(path).read_bytes(), car=car, name=name)


def _ratio_word(ratio: float) -> int:
    """The 16-bit value of a gear ratio (see :func:`_gear`)."""
    return round((ratio - 0.5) * 65534.0 / 7.0)


def _checked(name: str, value: float, low: float, high: float) -> float:
    number = float(value)
    if not math.isfinite(number) or not low <= number <= high:
        raise ValueError(f"{name} = {value!r} is outside {low:g} to {high:g}")
    return number


#: Where the values :func:`with_values` can change are, and the range each
#: is kept in. The ranges are those of the bytes, wide enough for any car:
#: what a car allows is narrower, and LFS is the one that knows it.
_FRONT_BASE, _FRONT_TOE = 92, 116
#: Where the ratio of each gear is (the seventh is stored before the first).
_GEAR_OFFSETS = {1: 36, 2: 38, 3: 40, 4: 42, 5: 44, 6: 46, 7: 32}
_REAR_BASE, _REAR_TOE = 52, 76
#: The two starts of each axle: its block of floats and its toe byte.
_AXLES = {"front": (_FRONT_BASE, _FRONT_TOE), "rear": (_REAR_BASE, _REAR_TOE)}


@dataclass(frozen=True, slots=True)
class _Kept:
    """How the file keeps one setting of an axle."""

    #: Counted from the block of floats of the axle (``True``) or from its toe byte.
    in_block: bool
    #: One place, or the left and the right wheel.
    offsets: tuple[int, ...]
    #: ``struct`` code: a float, a byte or two bytes.
    code: str
    low: float
    high: float
    #: A byte or a word holds ``value * scale + zero``, rounded.
    scale: float = 1.0
    zero: int = 0


#: What the garage sets on an axle, as :func:`with_values` takes it:
#: ``front_<name>`` and ``rear_<name>``. Camber and pressure are of each
#: wheel: one value for both, or ``(left, right)``. The tyre type is its
#: place in :data:`TYRE_TYPES` (0 for R1... 7 for Knobbly).
AXLE_SETTINGS: dict[str, _Kept] = {
    "tyre_type": _Kept(False, (2,), "B", 0.0, float(len(TYRE_TYPES) - 1)),
    # The length of the spring with no load on it, against a reference of the car: under
    # zero in some cars (an XFG lowered in the garage is saved with -0.081 m).
    "ride_height_m": _Kept(True, (0,), "f", -1.0, 1.0),
    "spring_n_per_m": _Kept(True, (4,), "f", 0.0, 1_000_000.0),
    "bump_damping_ns_per_m": _Kept(True, (8,), "f", 0.0, 100_000.0),
    "rebound_damping_ns_per_m": _Kept(True, (12,), "f", 0.0, 100_000.0),
    "anti_roll_n_per_m": _Kept(True, (16,), "f", 0.0, 1_000_000.0),
    "toe_deg": _Kept(False, (0,), "B", -0.9, 0.9, 10.0, 9),
    "camber_deg": _Kept(False, (4, 5), "B", CAMBER_RANGE_DEG[0], CAMBER_RANGE_DEG[1], 10.0, 45),
    "diff_preload_nm": _Kept(False, (7,), "B", 0.0, 2550.0, 0.1),
    "diff_power_lock_pct": _Kept(False, (10,), "B", 0.0, 100.0),
    "diff_coast_lock_pct": _Kept(False, (11,), "B", 0.0, 100.0),
    "pressure_kpa": _Kept(False, (12, 14), "H", 1.0, 1000.0),
}


def _put_on_axle(data: bytearray, name: str, value: float | tuple[float, ...]) -> None:
    """Write ``front_<setting>`` or ``rear_<setting>`` into ``data``."""
    axle, _, setting = name.partition("_")
    if axle not in _AXLES or setting not in AXLE_SETTINGS:
        raise TypeError(f"with_values() does not know the setting {name!r}")
    kept = AXLE_SETTINGS[setting]
    start = _AXLES[axle][0 if kept.in_block else 1]
    sides = value if isinstance(value, tuple) else (value,) * len(kept.offsets)
    if len(sides) != len(kept.offsets):
        raise ValueError(f"{name} takes {len(kept.offsets)} value(s), not {len(sides)}")
    label = name.replace("_", " ")
    for offset, side in zip(kept.offsets, sides, strict=True):
        number = _checked(label, side, kept.low, kept.high)
        if kept.code == "f":
            struct.pack_into("<f", data, start + offset, number)
        else:
            struct.pack_into(
                "<" + kept.code, data, start + offset, round(number * kept.scale) + kept.zero
            )


def with_values(
    setup: CarSetup,
    *,
    brake_strength_nm: float | None = None,
    brake_balance_front_pct: float | None = None,
    steering_lock_deg: float | None = None,
    front_wing_deg: float | None = None,
    rear_wing_deg: float | None = None,
    final_drive: float | None = None,
    gear_ratios: Mapping[int, float] | None = None,
    **on_an_axle: float | tuple[float, float] | None,
) -> CarSetup:
    """``setup`` with the values given changed, and every other byte as it was.

    ``gear_ratios`` maps a gear (1 for first, up to 7) to its ratio. What
    the garage sets on an axle is given as ``front_<name>`` or
    ``rear_<name>``, with the names of :data:`AXLE_SETTINGS`
    (``front_anti_roll_n_per_m``, ``rear_pressure_kpa``...). A camber is
    the "camber adjust" of the garage, in tenths of a degree; camber and
    pressure take one value for both wheels of the axle, or ``(left,
    right)``. Raises ``ValueError`` for a value the file cannot hold and
    ``TypeError`` for a setting it does not know. Whole-number settings
    (balance, steering lock, wings, differential locking) are rounded.
    """
    data = bytearray(setup.raw)
    if brake_strength_nm is not None:
        strength = _checked("brake strength", brake_strength_nm, 1.0, 100_000.0)
        struct.pack_into("<f", data, 16, strength)
    if brake_balance_front_pct is not None:
        data[26] = round(_checked("brake balance", brake_balance_front_pct, 0.0, 100.0))
    if steering_lock_deg is not None:
        data[24] = round(_checked("steering lock", steering_lock_deg, 1.0, 90.0))
    for wing, where, name in ((front_wing_deg, 21, "front wing"), (rear_wing_deg, 20, "rear wing")):
        if wing is not None:
            data[where] = round(_checked(name, wing, 0.0, 90.0))
    for name, value in on_an_axle.items():
        if value is not None:
            _put_on_axle(data, name, value)
    if final_drive is not None:
        ratio = _checked("final drive", final_drive, 0.5, 7.5)
        struct.pack_into("<H", data, 34, max(1, _ratio_word(ratio)))
    for gear, value in (gear_ratios or {}).items():
        if gear not in _GEAR_OFFSETS:
            raise ValueError(f"there is no gear {gear!r} in a set-up file (1 to 7)")
        ratio = _checked(f"ratio of gear {gear}", value, 0.5, 7.5)
        struct.pack_into("<H", data, _GEAR_OFFSETS[gear], max(1, _ratio_word(ratio)))
    return parse_setup(bytes(data), car=setup.car, name=setup.name)


def write_setup(path: str | Path, setup: CarSetup) -> Path:
    """Write ``setup`` as a new ``.set`` file. Never over one that exists.

    Raises ``FileExistsError`` when ``path`` is taken: a set-up of the
    driver is not something to replace.
    """
    target = Path(path)
    with target.open("xb") as handle:
        handle.write(setup.raw)
    return target


__all__ = [
    "AXLE_SETTINGS",
    "CAMBER_RANGE_DEG",
    "CENTRE_DIFF_TYPES",
    "DIFF_TYPES",
    "KNOWN_FORMAT_VERSIONS",
    "SETUP_MAGIC",
    "SETUP_SIZE",
    "TYRE_BRANDS",
    "TYRE_TYPES",
    "AxleSetup",
    "CarSetup",
    "SetupError",
    "parse_setup",
    "read_setup",
    "setup_file_name",
    "with_values",
    "write_setup",
]
