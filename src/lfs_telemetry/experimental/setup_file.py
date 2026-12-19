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

Not wired into the application yet: it is the first piece of the set-up
advice to come.

This module only reads. :func:`parse_setup` keeps the bytes it was given
(:attr:`CarSetup.raw`), so that whoever writes a changed set-up later can
leave untouched every byte this reader gives no name to.
"""

from __future__ import annotations

import struct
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

_FLAG_ASYMMETRIC = 0x01
_FLAG_TRACTION_CONTROL = 0x02
_FLAG_ABS = 0x04


class SetupError(ValueError):
    """The bytes are not a set-up file this reader understands."""


@dataclass(frozen=True, slots=True)
class AxleSetup:
    """What the garage sets on one axle."""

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


__all__ = [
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
]
