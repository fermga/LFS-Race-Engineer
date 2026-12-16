"""Builders for car-data test files: ``CAR_info.bin`` and ``cars.json``.

``CAR_info.bin`` is written here from the published layout
(https://www.lfs.net/programmer/carinfo), independently of the parser.
"""

from __future__ import annotations

import json
import struct
from pathlib import Path
from typing import Any

from lfs_telemetry import lfs_paths, user_dirs

CAR_INFO_SIZE = 384 + 4 * 128

# Drive byte of the file: 1 = rwd, 2 = fwd, 3 = all.
DRIVE_BYTES = {"RWD": 1, "FWD": 2, "AWD": 3}


def build_car_info_bin(
    *,
    short_name: str = "XFG",
    version: int = 1,
    passengers: int = 1,
    mass_kg: float = 1050.0,
    wheelbase_m: float = 2.42,
    weight_dist: float = 0.59,
    drive: int = 2,
    fuel_l: float = 45.0,
    cg_local: tuple[float, float, float] = (0.0, 0.3078, 0.32),
    cg_world: tuple[float, float, float] = (-41.5, 310.25, 7.76),
    contact_z: float = -0.15,
    front_y: float = 1.30,
    rear_y: float = -1.12,
    track_front_m: float = 1.44,
    track_rear_m: float = 1.42,
    forward_gears: int = 5,
) -> bytes:
    """A ``CAR_info.bin`` with the fields the application reads.

    With the defaults the centre of gravity is 0.47 m above the contact
    patches (0.32 above the reference point, which is 0.15 above the
    ground) and 0.59 of the wheelbase ahead of the rear axle, on a car
    exported at an altitude of 7.76 m.
    """
    buf = bytearray(CAR_INFO_SIZE)
    buf[0:6] = b"LFS_CI"
    buf[7] = version
    name = short_name.encode("latin-1")[:3]
    buf[8 : 8 + len(name)] = name
    buf[12] = passengers
    # 16: body matrix, 9 floats (identity: car aligned with the world).
    struct.pack_into("<9f", buf, 16, 1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0)
    # 52: reference point, 64: centre of gravity, both in WORLD coordinates.
    struct.pack_into(
        "<3i", buf, 52, *(round((w - c) * 65536) for w, c in zip(cg_world, cg_local, strict=True))
    )
    struct.pack_into("<3i", buf, 64, *(round(v * 65536) for v in cg_world))
    # 76: centre of gravity relative to the reference point, LOCAL coordinates.
    struct.pack_into("<3f", buf, 76, *cg_local)
    struct.pack_into("<3f", buf, 88, 0.0, -0.9, 0.25)  # fuel tank, local
    struct.pack_into("<4f", buf, 256, 150.0, 4500.0, 86.0, 7000.0)  # torque, rpm, kW, rpm
    struct.pack_into("<4f", buf, 272, fuel_l, mass_kg, wheelbase_m, weight_dist)
    buf[288] = forward_gears
    buf[289] = drive
    struct.pack_into("<2f", buf, 292, 0.0, 0.93)  # torque split, efficiency
    struct.pack_into("<8f", buf, 304, 3.3, 3.2, 2.0, 1.4, 1.1, 0.9, 0.0, 0.0)
    struct.pack_into("<f", buf, 336, 4.1)  # final drive
    struct.pack_into("<3f", buf, 352, 0.5, 1100.0, 0.72)  # parallel steer, brakes
    # 384: wheels, 128 bytes each: rear then front, left then right.
    corners = (
        (-track_rear_m / 2, rear_y),
        (track_rear_m / 2, rear_y),
        (-track_front_m / 2, front_y),
        (track_front_m / 2, front_y),
    )
    for slot, (x, y) in enumerate(corners):
        off = 384 + slot * 128
        buf[off] = 5  # tyre type
        struct.pack_into("<3f", buf, off + 4, 190.0, 25.0, 0.0)  # pressure, air temp, toe
        struct.pack_into("<4f", buf, off + 16, x, y, contact_z, 18.0)  # contact patch, unsprung
        struct.pack_into("<4f", buf, off + 32, 0.195, 0.6, 0.19, 0.16)
        struct.pack_into("<4f", buf, off + 48, 40000.0, 3000.0, 4000.0, 15000.0)
        struct.pack_into("<4f", buf, off + 64, -0.01, 0.15, 0.06, 0.02)
        struct.pack_into("<4f", buf, off + 80, 1.1, 0.05, 0.12, 0.0)
        struct.pack_into("<4f", buf, off + 96, 180000.0, 0.012, 0.0, 0.0)
    return bytes(buf)


def make_lfs_folder(root: Path) -> Path:
    """Create a folder that passes for an LFS install and make it the configured one."""
    root.mkdir(parents=True, exist_ok=True)
    (root / "cfg.txt").write_text("OutSim Mode 0\n", encoding="utf-8")
    (root / "data").mkdir(exist_ok=True)
    lfs_paths.set_lfs_dir(root)
    return root


def write_cars_json(document: Any, *, path: Path | None = None, encoding: str = "utf-8") -> Path:
    """Write ``document`` as the user's ``cars.json`` (or at ``path``)."""
    path = user_dirs.cars_json_path() if path is None else path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(document, indent=2), encoding=encoding)
    return path
