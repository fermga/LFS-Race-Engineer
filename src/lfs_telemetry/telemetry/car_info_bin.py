"""Parser for the LFS ``CAR_info.bin`` export.

Pressing **O** in the LFS garage writes a small binary file that describes
the car as it stands there: mass, geometry, drivetrain, engine and the
four wheels with the current setup. It is the best source for the numbers
telemetry cannot give (wheelbase, track widths, height of the centre of
gravity), and it also exists for cars that are not in the built-in table.

The layout is published at https://www.lfs.net/programmer/carinfo ("File
format for CAR_info.bin files (LFS 0.5U15)") and quoted next to the code
that reads it.

This module is read-only and stdlib-only: it does not depend on any other
telemetry module, so it can be used from a script or a test on its own.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar

from .constants import FIXED_POINT_SCALE, WHEEL_ORDER_WIRE

__all__ = [
    "DRIVE_NAMES",
    "FILE_VERSION",
    "PASSENGER_DRIVER",
    "CarInfoBin",
    "CarInfoWheel",
    "parse_car_info_bin",
]

#: "version : currently 1 - do not read file if increased"
FILE_VERSION = 1

#: Bit of the ``passengers`` byte that says the driver is in the car.
PASSENGER_DRIVER = 1

DRIVE_NAMES: dict[int, str] = {
    0: "Unknown",
    1: "RWD",
    2: "FWD",
    3: "AWD",
}

# World positions are integers. The page says "65535=ONE"; every other LFS
# format (and these files) use FIXED_POINT_SCALE per metre. Nothing computed
# from the file depends on it: the world position is where the car stood.

# // offset 384 - wheels : rear then front
#                          left then right
#                          128 bytes each
#
# 0       tyre type byte
#         0 byte
#         0 byte
#         0 byte
# 4       pressure
#         air temperature
#         toe in
#
# 16      centre of contact patch (local coords x, y, x)
#         unsprung mass
#
# 32      width of tyre
#         sidewall height proportion of width
#         rim radius
#         rim width
#
# 48      spring constant (vertical, at wheel)
#         damping - compression
#         damping - rebound
#         anti roll
#
# 64      camber
#         inclination
#         caster
#         scrub radius
#
# 80      moment of inertia
#         current suspension deflection (vertical, at wheel)
#         maximum suspension deflection
#         0
#
# 96      tyre spring constant at current deflection / temperature
#         current vertical tyre deflection
#         0
#         0
_WHEELS_OFFSET = 384
_WHEEL_BLOCK_SIZE = 128
_FILE_SIZE = _WHEELS_OFFSET + 4 * _WHEEL_BLOCK_SIZE


@dataclass(slots=True, frozen=True)
class CarInfoWheel:
    """One wheel block from CAR_info.bin (subset)."""

    name: str  # "RL" / "RR" / "FL" / "FR"
    tyre_type: int  # byte, LFS-internal tyre compound id
    # Centre of the contact patch, metres, in the car's local axes (X
    # right, Y forward, Z up) relative to its reference point.
    contact_x_m: float
    contact_y_m: float
    contact_z_m: float
    unsprung_mass_kg: float
    tyre_width_m: float
    sidewall_height_prop: float
    rim_radius_m: float
    rim_width_m: float
    spring_const: float  # N/m
    damping_comp: float  # N·s/m
    damping_rebound: float
    anti_roll: float  # N/m (per official RAF spec)
    camber_rad: float
    inclination_rad: float
    caster_rad: float
    scrub_radius_m: float
    moment_inertia: float
    susp_deflection_m: float
    max_susp_deflection_m: float
    tyre_vert_spring: float
    tyre_vert_deflection: float
    # Setup-screen fields (officially documented at offset 4 of each wheel
    # block in CAR_info.bin; LFS in-game garage exposes them as kPa / °C /
    # toe-in degrees).
    tyre_pressure_kpa: float
    air_temp_c: float
    toe_in_rad: float


@dataclass(slots=True)
class CarInfoBin:
    """Parsed view over a CAR_info.bin file (subset surfaced for telemetry).

    The fields we expose are precisely those that ``CarSpec`` consumes plus a
    few extras (gears, brake balance) that are useful for diagnostics.
    """

    file_version: int
    short_name: str  # LFS short name ("XFG", "FBM", ...): 3 chars in the file
    #: Who is in the car, as bit flags: 1 driver, 2 front passenger, 4 rear
    #: left, 8 rear middle, 16 rear right. Not a count.
    passengers: int
    # Position of the centre of gravity in WORLD coordinates, metres: where
    # on the map (and at which altitude) the car stood when the file was
    # written. It says nothing about the car; see ``cg_height_m``.
    cg_x_m: float
    cg_y_m: float
    cg_z_m: float
    # Centre of gravity relative to the car's reference point, in the car's
    # LOCAL axes (X right, Y forward, Z up), metres. The name ``rel`` is
    # historical: these are metres, not fractions.
    cg_x_rel: float
    cg_y_rel: float
    cg_z_rel: float
    # Fuel tank position, local axes, metres from the reference point.
    fuel_tank_x_m: float
    fuel_tank_y_m: float
    fuel_tank_z_m: float
    # Engine.
    max_torque_nm: float
    max_torque_rpm: float
    max_power_kw: float
    max_power_rpm: float
    # Chassis bulk numbers (the spec calls these "approx" because LFS
    # actually derives them from per-wheel geometry; they are still the
    # authoritative figures for setup / strategy code).
    fuel_capacity_l: float
    mass_kg: float
    wheelbase_m: float
    #: "approx weight distribution (at zero suspension compress)", as
    #: stored. The format does not say of which axle: use
    #: :attr:`front_weight_fraction`.
    weight_dist_front: float
    # Drivetrain.
    forward_gears: int
    drive: str  # one of DRIVE_NAMES values
    torque_split: float  # AWD only (fraction to front, 0..1)
    drivetrain_efficiency: float
    gear_ratios: tuple[float, ...]  # [reverse, 1st, 2nd, ...]
    final_drive: float
    # Steering / brakes.
    parallel_steer: float
    brake_strength_nm: float
    brake_balance_front: float
    # Wheels (always 4, in RL, RR, FL, FR order per spec).
    wheels: tuple[CarInfoWheel, CarInfoWheel, CarInfoWheel, CarInfoWheel]

    # Derived helpers ------------------------------------------------------
    _MAGIC: ClassVar[bytes] = b"LFS_CI"

    @property
    def driver_on_board(self) -> bool:
        """Whether the file describes the car with its driver in it.

        The ``passengers`` byte says who was in the car when it was
        exported, so it says whether "mass total" includes the driver.
        """
        return bool(self.passengers & PASSENGER_DRIVER)

    @property
    def track_front_m(self) -> float:
        """Front track width from wheel contact patches."""
        return abs(self.wheels[2].contact_x_m - self.wheels[3].contact_x_m)

    @property
    def track_rear_m(self) -> float:
        return abs(self.wheels[0].contact_x_m - self.wheels[1].contact_x_m)

    @property
    def cg_height_m(self) -> float:
        """Height of the centre of gravity above the ground.

        The file gives the centre of gravity and the contact patch of each
        wheel in the same local axes, relative to the car's reference
        point, so the height above the road is the difference of their Z:
        the centre of gravity minus the mean of the four contact patches.
        (The other position in the file, at offset 64, is in world
        coordinates: its Z is the altitude of the place where the car was
        exported, 7.8 m on the start line of Blackwood.)
        """
        ground_z = sum(w.contact_z_m for w in self.wheels) / len(self.wheels)
        return self.cg_z_rel - ground_z

    def _geometric_front_fraction(self) -> float | None:
        """Front axle's share of the weight from where the mass sits."""
        rear_y = 0.5 * (self.wheels[0].contact_y_m + self.wheels[1].contact_y_m)
        front_y = 0.5 * (self.wheels[2].contact_y_m + self.wheels[3].contact_y_m)
        span = front_y - rear_y
        if not span > 0.1:
            return None
        return (self.cg_y_rel - rear_y) / span

    @property
    def front_weight_fraction(self) -> float:
        """Share of the car's weight carried by the front axle (0..1).

        The file stores one "approx weight distribution" and the format
        does not say whether it is the front or the rear share. The centre
        of gravity and the wheels settle it: the front axle carries
        ``(y_cg - y_rear) / (y_front - y_rear)`` of the weight. The stored
        number is returned as it is when it agrees with that, and its
        complement when the complement does.
        """
        stored = self.weight_dist_front
        geometric = self._geometric_front_fraction()
        if geometric is None:
            return stored
        if not 0.0 < stored < 1.0:
            return geometric
        if abs(stored - geometric) <= abs((1.0 - stored) - geometric):
            return stored
        return 1.0 - stored

    def to_car_spec_kwargs(self) -> dict[str, float | str]:
        """Return the :class:`CarSpec` fields this file knows.

        ``mass_kg`` is the file's "mass total", with whoever was on board
        (see :attr:`driver_on_board`). ``driven`` is left out when the
        file does not say (drive byte outside 1-3), so that it does not
        replace a value known elsewhere.
        """
        fields: dict[str, float | str] = {
            "mass_kg": self.mass_kg,
            "wheelbase_m": self.wheelbase_m,
            "track_front_m": self.track_front_m,
            "track_rear_m": self.track_rear_m,
            "cg_height_m": self.cg_height_m,
            "weight_dist_front": self.front_weight_fraction,
        }
        if self.drive in ("RWD", "FWD", "AWD"):
            fields["driven"] = self.drive
        return fields


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _parse_wheel(buf: bytes, off: int, name: str) -> CarInfoWheel:
    tyre_type = buf[off]
    (pressure, air_temp, toe_in) = struct.unpack_from("<fff", buf, off + 4)
    (cx, cy, cz, unsprung) = struct.unpack_from("<ffff", buf, off + 16)
    (tw, sw_h, rim_r, rim_w) = struct.unpack_from("<ffff", buf, off + 32)
    (spring, damp_c, damp_r, anti_roll) = struct.unpack_from("<ffff", buf, off + 48)
    (camber, incl, caster, scrub) = struct.unpack_from("<ffff", buf, off + 64)
    (moi, susp_def, max_susp_def, _) = struct.unpack_from("<ffff", buf, off + 80)
    (tyre_vert_spr, tyre_vert_def, _, _) = struct.unpack_from("<ffff", buf, off + 96)
    return CarInfoWheel(
        name=name,
        tyre_type=tyre_type,
        contact_x_m=cx,
        contact_y_m=cy,
        contact_z_m=cz,
        unsprung_mass_kg=unsprung,
        tyre_width_m=tw,
        sidewall_height_prop=sw_h,
        rim_radius_m=rim_r,
        rim_width_m=rim_w,
        spring_const=spring,
        damping_comp=damp_c,
        damping_rebound=damp_r,
        anti_roll=anti_roll,
        camber_rad=camber,
        inclination_rad=incl,
        caster_rad=caster,
        scrub_radius_m=scrub,
        moment_inertia=moi,
        susp_deflection_m=susp_def,
        max_susp_deflection_m=max_susp_def,
        tyre_vert_spring=tyre_vert_spr,
        tyre_vert_deflection=tyre_vert_def,
        tyre_pressure_kpa=pressure,
        air_temp_c=air_temp,
        toe_in_rad=toe_in,
    )


def parse_car_info_bin(path: str | Path) -> CarInfoBin:
    """Parse one CAR_info.bin file.

    Raises ``ValueError`` if the file is not a CAR_info.bin this reader
    understands: missing magic, too short, or a newer format version.
    """
    buf = Path(path).read_bytes()
    if len(buf) < _FILE_SIZE:
        raise ValueError(f"{path}: file too small ({len(buf)} bytes) for CAR_info.bin")
    if not buf.startswith(CarInfoBin._MAGIC):
        raise ValueError(f"{path}: missing 'LFS_CI' magic header")

    # offset  description
    #
    # 0       identifier : LFS_CI
    # 6       0 byte
    # 7       version : currently 1 - do not read file if increased
    # 8       short car name (3 chars + zero)
    # 12      byte : passengers - bit 0:driver, 1:front, 2:r_left,
    #                                 3:r_midde, 4:r_right
    # 13      0 byte
    # 14      0 byte
    # 15      0 byte
    file_version = buf[7]
    if file_version > FILE_VERSION:
        raise ValueError(
            f"{path}: CAR_info.bin version {file_version} is newer than the "
            f"version {FILE_VERSION} this reader understands"
        )
    short_name = buf[8:12].split(b"\x00", 1)[0].decode("latin-1", "replace")
    passengers = buf[12]

    # // Body matrix - 9 floats - in LFS, X right, Y forward, Z up
    #
    # 16      Body matrix : (a, d, g) is right vector,
    #                       (b, e, h) forward,
    #                       (c, f, i) up
    #
    # // From this point, most values are 4 byte floating point or
    #    4 byte integer values
    #
    # 52      Reference point position in WORLD coordinates
    #                         x, y, z (integer : 65535=ONE)
    # 64      CoG             position in WORLD coordinates
    #                         x, y, z (integer : 65535=ONE)
    # 76      CoG relative to reference point, in LOCAL coordinates
    #                         x, y, z (float)
    # 88      Fuel Tank Pos  rel to ref point, in LOCAL coordinates
    #                         x, y, z (float)
    (cg_x_fx, cg_y_fx, cg_z_fx) = struct.unpack_from("<iii", buf, 64)
    cg_x_m = cg_x_fx / FIXED_POINT_SCALE
    cg_y_m = cg_y_fx / FIXED_POINT_SCALE
    cg_z_m = cg_z_fx / FIXED_POINT_SCALE
    (cg_x_rel, cg_y_rel, cg_z_rel) = struct.unpack_from("<fff", buf, 76)
    (ft_x, ft_y, ft_z) = struct.unpack_from("<fff", buf, 88)

    # 256     max torque (Nm)
    #         @rpm
    #         max power (kW)
    #         @rpm
    (max_torque, t_rpm, max_power, p_rpm) = struct.unpack_from("<ffff", buf, 256)

    # 272     fuel litres
    #         mass total
    #         approx wheelbase in metres (at zero suspension compress)
    #         approx weight distribution (at zero suspension compress)
    (fuel_cap, mass, wb, wdf) = struct.unpack_from("<ffff", buf, 272)

    # 288     byte : number of forward gears
    #         byte : Drive - 1=rwd, 2=fwd, 3=all
    #         0 byte
    #         0 byte
    # 292     torque split
    #         drivetrain efficiency
    #         0
    forward_gears = buf[288]
    drive_byte = buf[289]
    drive = DRIVE_NAMES.get(drive_byte, "Unknown")
    (torque_split, drive_eff, _) = struct.unpack_from("<fff", buf, 292)

    # 304     reverse gear
    #         1st gear
    #         ...
    #         7th gear
    #
    # 336     final drive ratio
    gear_floats = struct.unpack_from("<8f", buf, 304)
    final_drive = struct.unpack_from("<f", buf, 336)[0]

    # 352     parallel steer (1 = parallel)
    #         brake strength
    #         brake balance
    (parallel_steer, brake_str, brake_bal) = struct.unpack_from("<fff", buf, 352)

    wheels = tuple(
        _parse_wheel(buf, _WHEELS_OFFSET + i * _WHEEL_BLOCK_SIZE, WHEEL_ORDER_WIRE[i])
        for i in range(4)
    )

    return CarInfoBin(
        file_version=file_version,
        short_name=short_name,
        passengers=passengers,
        cg_x_m=cg_x_m,
        cg_y_m=cg_y_m,
        cg_z_m=cg_z_m,
        cg_x_rel=cg_x_rel,
        cg_y_rel=cg_y_rel,
        cg_z_rel=cg_z_rel,
        fuel_tank_x_m=ft_x,
        fuel_tank_y_m=ft_y,
        fuel_tank_z_m=ft_z,
        max_torque_nm=max_torque,
        max_torque_rpm=t_rpm,
        max_power_kw=max_power,
        max_power_rpm=p_rpm,
        fuel_capacity_l=fuel_cap,
        mass_kg=mass,
        wheelbase_m=wb,
        weight_dist_front=wdf,
        forward_gears=forward_gears,
        drive=drive,
        torque_split=torque_split,
        drivetrain_efficiency=drive_eff,
        gear_ratios=tuple(gear_floats[: 1 + max(forward_gears, 0)]),
        final_drive=final_drive,
        parallel_steer=parallel_steer,
        brake_strength_nm=brake_str,
        brake_balance_front=brake_bal,
        wheels=wheels,  # type: ignore[arg-type]
    )
