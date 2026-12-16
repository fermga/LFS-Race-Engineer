"""Reader for LFS Replay Analyser Files (RAF, version 2).

A RAF is what LFS writes from "Output lap data" while a replay plays: the
telemetry of **one lap** of one car. LFS opens the file when the car
crosses the finish line and closes it when it crosses it again one lap
later (``README.txt`` of LFS, "Replay Analyser File"), so the first data
block is the start of the lap, the last one its end, and the header
carries that lap's split and lap times. The format is specified at
https://www.lfs.net/programmer/raf ; the parts read here are quoted next
to the code that reads them.

This module turns a RAF into the table the rest of the project works
with (the CSV schema of :mod:`lfs_telemetry.telemetry.replay`), following
the same conventions as a native OutSim capture so that one analysis code
serves both:

==================  ==========================================================
position, heading   as stored: map X / Y / altitude, heading anticlockwise
                    from +Y (``atan2(-FX, FY)``, the official formula)
``pitch`` / ``roll`` OutSim senses: nose up / right side down are positive
``accel_*``         **world** axes, gravity removed. The RAF stores the G
                    forces felt along the car's own right / forward / up
                    axes (1 g upwards at rest); they are turned with the
                    car's orientation vectors and the weight is taken out
``vel_*``           world axes, from the change of position between blocks
``ang_vel_*``       world axes, from the change of the orientation vectors
wheels              named after where each wheel sits on the car (static
                    wheel positions of the header) and written to the
                    ``wheel_RL`` / ``RR`` / ``FL`` / ``FR`` columns
``slip_fraction``   0 to 1, as in the native CSV (the byte divided by 255)
``ctx_track``       the track code (``BL1``), not its long name
``time_ms``         from the measured time between blocks, see
                    :func:`read_raf`
==================  ==========================================================

What a RAF does not contain is left empty rather than invented: fuel,
temperatures, dashboard lights, steering torque, and per wheel the slip
ratio, the slip angle and the "touching" flag. ``speed_ms`` holds the
RAF speed, which is the speed of the car over the ground (a native
capture has the speedometer there).

Sampling
--------
LFS 0.8 writes a block per physics step: 1000 per second, 88,000 for a
lap of Blackwood. A native capture has 100 samples per second, and that
is what :func:`import_raf` writes by default: every tenth block, as it
is (the same instants OutSim would have sent; nothing is averaged).
``sample_rate_hz=None`` keeps every block.

Everything is decoded with numpy straight from the file's bytes
(:func:`read_raf`), so reading a lap takes milliseconds; almost all the
time of an import goes into writing the CSV, which is done in slices so
that :func:`import_raf` can report progress and be cancelled from
another thread.
"""

from __future__ import annotations

import contextlib
import logging
import os
import struct
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .constants import GRAVITY
from .csv_meta import KIND_IMPORT, format_meta_line
from .lap_position import lap_axis
from .protocol.packets import WHEEL_ORDER
from .session_naming import safe_token

logger = logging.getLogger(__name__)

_MAGIC = b"LFSRAF"
_RAF_VERSION = 2
#: Size of the version 2 header. ``header size`` in the file may be larger.
_HEADER_SIZE = 1024
#: Bytes of a data block before the dynamic wheel info starts.
_BLOCK_FIXED_SIZE = 64
#: Bytes of a dynamic wheel block that are read (the last two are zero).
_WHEEL_BLOCK_USED = 30
_STATIC_WHEEL_OFFSET = 512
_STATIC_WHEEL_SIZE = 128
_MAX_WHEELS = 4

#: 1 m = 65536 in the position integers.
_POSITION_SCALE = 65536.0
#: The orientation vectors are shorts, 32767 = 1.
_VECTOR_SCALE = 32767.0
#: The G bytes are G * 20.
_G_SCALE = 20.0

#: Time steps LFS has used between blocks: 1 ms since 0.8 (one block per
#: physics step), 10 ms before, 100 ms for hot-lap validity files.
_KNOWN_INTERVALS_MS = (1.0, 10.0, 100.0)
#: Interval the format documents as normal, used when nothing can be measured.
_DEFAULT_INTERVAL_MS = 10.0

#: Rates (velocity, angular velocity) are differences between the blocks
#: this far before and after a sample: far enough apart for the quantised
#: positions (1/65536 m) and orientation vectors (1/32767) to give a quiet
#: rate, close enough to follow anything a car does.
_RATE_HALF_WINDOW_MS = 5.0

#: Samples per second of an imported lap unless asked otherwise: the rate
#: of a native OutSim capture.
DEFAULT_SAMPLE_RATE_HZ = 100.0

#: Rows written between two progress reports / cancellation checks.
_WRITE_CHUNK_ROWS = 2000

#: Decimals kept for the columns computed here (the others are the file's
#: own float32 values, written with their shortest exact representation).
#: Each is well below what the source resolves: positions are stored in
#: 1/65536 m, orientation in 1/32767, G forces in steps of 0.05 g.
_DECIMALS = {
    "pos": 6,
    "vel": 4,
    "accel": 4,
    "ang_vel": 5,
    "angle": 6,
    "rpm": 2,
    "slip_fraction": 6,
}

#: A plausible sum of the four vertical loads, as a fraction of the weight.
_LOAD_SUM_RANGE = (0.6, 1.6)

LAYOUT_OUTSIM = "x_y_load"
LAYOUT_PRINTED = "load_x_y"


@dataclass(slots=True, frozen=True)
class RafStaticWheel:
    """One entry of the header's STATIC WHEEL INFO."""

    x_m: float  # relative to the car's reference point, + = right
    y_m: float  # + = forward
    z_m: float  # + = up
    radius_m: float  # unloaded
    width_m: float
    max_deflect_m: float  # suspension travel
    tyre_type: int  # 0-3 race R1-R4, 4 road super, 5 road normal, 6 hybrid, 7 knobbly
    spring_n_per_m: float
    damping_bump_ns_per_m: float
    damping_rebound_ns_per_m: float
    max_brake_torque_nm: float


@dataclass(slots=True, frozen=True)
class RafHeader:
    """The header block of a RAF file."""

    raf_version: int
    update_interval_ms: int
    header_size: int
    block_size: int
    wheel_block_size: int
    wheel_block_offset: int
    num_blocks: int
    short_track_name: str
    track_ruler_length_m: float
    player: str
    car: str
    track: str
    config: str
    weather: str
    lfs_version: str
    player_flags: int
    num_wheels: int
    hlvc_legal: int
    num_splits: int
    splits_ms: tuple[int, int, int, int]
    mass_kg: float
    sprung_mass_kg: float
    rear_antiroll_n_per_m: float
    front_antiroll_n_per_m: float
    final_drive: float
    num_gears: int
    gear_ratios: tuple[float, ...]
    static_wheels: tuple[RafStaticWheel, ...] = ()

    @property
    def lap_time_ms(self) -> int | None:
        """Lap time of the lap in the file, or ``None`` if the header has none.

        The header counts the lap time among its splits ("number of
        splits: including lap time"), so it is the last one that is set.
        """
        if 1 <= self.num_splits <= len(self.splits_ms):
            value = self.splits_ms[self.num_splits - 1]
            if value > 0:
                return int(value)
        return None


def _cstr(buf: bytes) -> str:
    end = buf.find(b"\x00")
    if end >= 0:
        buf = buf[:end]
    return buf.decode("latin-1").strip()


def parse_raf_header(buf: bytes) -> RafHeader:
    """Parse and validate the header at the start of ``buf``.

    Raises ``ValueError`` when the bytes are not a RAF this reader can
    decode: wrong magic, a newer format version, or sizes and offsets that
    do not fit each other. Nothing else is raised for a malformed header.
    """
    if len(buf) < _HEADER_SIZE:
        raise ValueError(
            f"RAF header truncated: got {len(buf)} bytes, need at least {_HEADER_SIZE}",
        )
    if buf[:6] != _MAGIC:
        raise ValueError("not a RAF file (missing LFSRAF magic)")

    # HEADER BLOCK : 1024 bytes (A)                    https://www.lfs.net/programmer/raf
    #
    # num   unit    offset  description
    # 6     char    0       LFSRAF              : do not read file if no match
    # 1     byte    6       game version        : ignore
    # 1     byte    7       game revision       : ignore
    # 1     byte    8       RAF version (2)     : do not read if increased
    # 1     byte    9       update interval     : ms (normally 10 / hlvc 100)
    # 2     byte    10      0                   :
    # 1     word    12      header size         : data blocks start    (A)
    # 1     word    14      block size          : size of a data block (B)
    # 1     word    16      wheel block size    : inside data block    (C)
    # 1     word    18      wheel block offset  : within data block    (D)
    # 1     int     20      number of blocks    : total number of data blocks
    # 4     char    24      short track name    : e.g. BL2R
    # 1     float   28      track ruler length  : total index distance
    # 32    char    32      player              : text
    # 32    char    64      car                 : text
    # 32    char    96      track               : text
    # 16    char    128     config              : text
    # 16    char    144     weather             : text
    # 8     char    160     LFS version         : text
    # 1     byte    168     player flags        : driver aids etc (see NOTES)
    # 1     byte    169     number of wheels    : usually 4
    # 1     byte    170     HLVC legal          : 0=UNKNOWN 1=LEGAL 2=ILLEGAL
    # 1     byte    171     number of splits    : including lap time
    # 1     int     172     split 1             : ms
    # 1     int     176     split 2             : ms
    # 1     int     180     split 3             : ms
    # 1     int     184     split 4             : ms
    # 1     float   188     mass                : kg including driver
    # 1     float   192     sprung mass         : kg including driver
    # 1     float   196     R antiroll          : N/m
    # 1     float   200     F antiroll          : N/m
    # 1     float   204     final drive         : final drive ratio
    # 1     byte    208     number of gears     : forward gears
    # 3     byte    209     0                   :
    # 7     float   212     gear ratios         : forward gear ratios
    # 272   byte    240     0                   :
    # 4     wheel   512     STATIC WHEEL INFO   : (see below)
    raf_version = buf[8]
    if raf_version > _RAF_VERSION:
        raise ValueError(
            f"unsupported RAF version {raf_version} (this reader handles v{_RAF_VERSION})",
        )
    update_interval_ms = buf[9]
    header_size, block_size, wheel_block_size, wheel_block_offset = struct.unpack_from(
        "<4H", buf, 12
    )
    num_blocks = struct.unpack_from("<i", buf, 20)[0]
    num_wheels = buf[169]

    # "The above numbers may be increased with no change to the RAF
    # version" (NOTE 1): they may grow, never shrink below what version 2
    # defines, and the wheel blocks must fit inside a data block.
    if header_size < _HEADER_SIZE:
        raise ValueError(
            f"RAF header size {header_size} is smaller than the {_HEADER_SIZE} bytes "
            "of a version 2 header; file is malformed",
        )
    if num_wheels > _MAX_WHEELS:
        raise ValueError(f"RAF with {num_wheels} wheels is not supported (at most {_MAX_WHEELS})")
    if wheel_block_offset < _BLOCK_FIXED_SIZE:
        raise ValueError(
            f"RAF wheel block offset {wheel_block_offset} overlaps the fixed part of a "
            f"data block ({_BLOCK_FIXED_SIZE} bytes); file is malformed",
        )
    if num_wheels and wheel_block_size < _WHEEL_BLOCK_USED:
        raise ValueError(
            f"RAF wheel block size {wheel_block_size} is smaller than the "
            f"{_WHEEL_BLOCK_USED} bytes of a dynamic wheel block; file is malformed",
        )
    if block_size < wheel_block_offset + num_wheels * wheel_block_size:
        raise ValueError(
            f"RAF block_size {block_size} cannot hold {num_wheels} wheel blocks of "
            f"{wheel_block_size} bytes at offset {wheel_block_offset}; "
            "file is malformed or truncated",
        )

    num_splits = buf[171]
    splits = struct.unpack_from("<4i", buf, 172)
    mass_kg, sprung_mass_kg, r_antiroll, f_antiroll, final_drive = struct.unpack_from(
        "<5f", buf, 188
    )
    num_gears = buf[208]
    gear_ratios = struct.unpack_from("<7f", buf, 212)

    # STATIC WHEEL INFO : size 128 bytes per wheel
    #
    # 1     float   0       X                   : relative to reference point
    # 1     float   4       Y                   : relative to reference point
    # 1     float   8       Z                   : relative to reference point
    # 1     float   12      radius              : unloaded
    # 1     float   16      width               : at widest point
    # 1     float   20      maximum deflect     : suspension travel
    # 4     byte    24      0                   :
    # 1     byte    28      0                   :
    # 1     byte    29      tyre type           : (see NOTES)
    # 2     byte    30      0                   :
    # 1     float   32      spring constant     : N/m
    # 1     float   36      damping (C)         : Ns/m
    # 1     float   40      damping (R)         : Ns/m
    # 1     float   44      max brake torque    : Nm
    # 80    byte    48      0                   :
    static_wheels = []
    for i in range(num_wheels):
        off = _STATIC_WHEEL_OFFSET + i * _STATIC_WHEEL_SIZE
        x, y, z, radius, width, max_deflect = struct.unpack_from("<6f", buf, off)
        spring, damp_bump, damp_rebound, brake = struct.unpack_from("<4f", buf, off + 32)
        static_wheels.append(
            RafStaticWheel(
                x_m=x,
                y_m=y,
                z_m=z,
                radius_m=radius,
                width_m=width,
                max_deflect_m=max_deflect,
                tyre_type=buf[off + 29],
                spring_n_per_m=spring,
                damping_bump_ns_per_m=damp_bump,
                damping_rebound_ns_per_m=damp_rebound,
                max_brake_torque_nm=brake,
            )
        )

    return RafHeader(
        raf_version=raf_version,
        update_interval_ms=update_interval_ms,
        header_size=header_size,
        block_size=block_size,
        wheel_block_size=wheel_block_size,
        wheel_block_offset=wheel_block_offset,
        num_blocks=num_blocks,
        short_track_name=_cstr(buf[24:28]),
        track_ruler_length_m=float(struct.unpack_from("<f", buf, 28)[0]),
        player=_cstr(buf[32:64]),
        car=_cstr(buf[64:96]),
        track=_cstr(buf[96:128]),
        config=_cstr(buf[128:144]),
        weather=_cstr(buf[144:160]),
        lfs_version=_cstr(buf[160:168]),
        player_flags=buf[168],
        num_wheels=num_wheels,
        hlvc_legal=buf[170],
        num_splits=num_splits,
        splits_ms=(int(splits[0]), int(splits[1]), int(splits[2]), int(splits[3])),
        mass_kg=float(mass_kg),
        sprung_mass_kg=float(sprung_mass_kg),
        rear_antiroll_n_per_m=float(r_antiroll),
        front_antiroll_n_per_m=float(f_antiroll),
        final_drive=float(final_drive),
        num_gears=int(num_gears),
        gear_ratios=tuple(float(x) for x in gear_ratios[:num_gears]),
        static_wheels=tuple(static_wheels),
    )


# ---------------------------------------------------------------------------
# Data blocks
# ---------------------------------------------------------------------------


def _wheel_dtype(header: RafHeader, layout: str) -> np.dtype:
    """Structured type of one dynamic wheel block.

    The official page lists the block like this::

        DYNAMIC WHEEL INFO : size 32 bytes (C) per wheel

        1     float   0       suspension deflect  : compression from unloaded
        1     float   4       steer               : including Ackermann and toe
        1     float   12      X force             : force right
        1     float   16      Y force             : force forward
        1     float   8       vertical load       : perpendicular to surface
        1     float   20      angular velocity    : radians/s
        1     float   24      lean rel. to road   : radians a-c viewed from rear
        1     byte    28      air temperature     : degrees C
        1     byte    29      slip fraction       : (0 to 255 - see below)
        1     byte    30      0                   :
        1     byte    31      0                   :

    The rows are in the order of the fields of ``struct OutSimWheel``
    (``OutSimPack.txt``: SuspDeflect, Steer, XForce, YForce, VerticalLoad,
    AngVel, LeanRelToRoad, AirTemp, SlipFraction), but the offsets printed
    for the three forces (12, 16, 8) are not in that order. Files written
    by LFS 0.8 follow the **row order**: X force at +8, Y force at +12 and
    the vertical load at +16. Measured on a real lap (LX4, 583.6 kg with
    driver, LFS 0.8C8): the four floats at +16 add up to 5711 N on average
    (the weight is 5723 N) and never go far below zero, the ones at +8
    follow the lateral G and the ones at +12 the forward G; read with the
    printed offsets the "vertical load" is negative half of the time.

    ``layout`` selects that layout (:data:`LAYOUT_OUTSIM`) or the offsets
    exactly as printed (:data:`LAYOUT_PRINTED`); :func:`read_raf` checks
    the loads against the car's weight to tell which one a file uses.
    """
    force_offsets = (
        {"x_force": 8, "y_force": 12, "vertical_load": 16}
        if layout == LAYOUT_OUTSIM
        else {"vertical_load": 8, "x_force": 12, "y_force": 16}
    )
    fields: dict[str, tuple[str, int]] = {
        "susp_deflect": ("<f4", 0),
        "steer": ("<f4", 4),
        **{name: ("<f4", off) for name, off in force_offsets.items()},
        "ang_vel": ("<f4", 20),
        "lean": ("<f4", 24),
        "air_temp": ("u1", 28),
        "slip_fraction": ("u1", 29),
    }
    names = sorted(fields, key=lambda name: fields[name][1])
    return np.dtype(
        {
            "names": names,
            "formats": [fields[n][0] for n in names],
            "offsets": [fields[n][1] for n in names],
            "itemsize": header.wheel_block_size,
        }
    )


def _block_dtype(header: RafHeader, layout: str) -> np.dtype:
    """Structured type of one data block, built from the header's sizes.

    ::

        DATA BLOCKS : 192 bytes (B) every 100th of a second

        1     float   0       throttle            : 0 to 1
        1     float   4       brake               : 0 to 1
        1     float   8       input steer         : radians
        1     float   12      clutch              : 0 to 1
        1     float   16      handbrake           : 0 to 1
        1     byte    20      gear                : 0=R, 1=N, 2=first gear
        1     char    21      lateral G * 20      : -120 to 120 = -6 to 6 G
        1     char    22      forward G * 20      : -120 to 120 = -6 to 6 G
        1     char    23      upwards G * 20      : -120 to 120 = -6 to 6 G
        1     float   24      speed               : m/s
        1     float   28      car distance        : m - travelled by car
        1     int     32      position X          : map X    (1m = 65536)
        1     int     36      position Y          : map Y    (1m = 65536)
        1     int     40      position Z          : altitude (1m = 65536)
        1     float   44      engine speed        : radians/s
        1     float   48      index distance      : m - track ruler measurement
        1     short   52      RX                  : x of right-vector
        1     short   54      RY                  : y of right-vector
        1     short   56      RZ                  : z of right-vector
        1     short   58      FX                  : x of forward-vector
        1     short   60      FY                  : y of forward-vector
        1     short   62      FZ                  : z of forward-vector
        4     wheel   64 (D)  DYNAMIC WHEEL INFO  : (see below)

    Axes: X right, Y forward, Z up. The block size (B), the wheel block
    size (C) and its offset (D) come from the header because they "may
    be increased with no change to the RAF version".
    """
    names = [
        "throttle",
        "brake",
        "input_steer",
        "clutch",
        "handbrake",
        "gear",
        "g",  # lateral, forward, upwards
        "speed",
        "car_distance",
        "pos",
        "engine_speed",
        "index_distance",
        "right",
        "forward",
    ]
    formats: list[Any] = [
        "<f4",
        "<f4",
        "<f4",
        "<f4",
        "<f4",
        "u1",
        ("i1", (3,)),
        "<f4",
        "<f4",
        ("<i4", (3,)),
        "<f4",
        "<f4",
        ("<i2", (3,)),
        ("<i2", (3,)),
    ]
    offsets = [0, 4, 8, 12, 16, 20, 21, 24, 28, 32, 44, 48, 52, 58]
    if header.num_wheels:
        names.append("wheels")
        formats.append((_wheel_dtype(header, layout), (header.num_wheels,)))
        offsets.append(header.wheel_block_offset)
    return np.dtype(
        {"names": names, "formats": formats, "offsets": offsets, "itemsize": header.block_size}
    )


def _kinematic_interval_ms(blocks: np.ndarray) -> float | None:
    """Time between two blocks, measured from how far the car moves.

    A block gives the speed and the position; the distance between two
    consecutive positions divided by the speed is the time that separates
    them. The median over the moving samples is insensitive to the few
    odd ones. Returns ``None`` when the car hardly moves in the file.
    """
    if blocks.size < 3:
        return None
    speed = blocks["speed"].astype(np.float64)
    mean_speed = 0.5 * (speed[1:] + speed[:-1])
    step_m = np.linalg.norm(np.diff(blocks["pos"].astype(np.float64), axis=0), axis=1)
    step_m /= _POSITION_SCALE
    usable = np.isfinite(mean_speed) & (mean_speed > 1.0) & (step_m > 0.0)
    if int(usable.sum()) < 5:
        # No usable positions: fall back to the travelled distance.
        step_m = np.diff(blocks["car_distance"].astype(np.float64))
        usable = np.isfinite(mean_speed) & (mean_speed > 1.0) & (step_m > 0.0)
        if int(usable.sum()) < 5:
            return None
    return float(np.median(step_m[usable] / mean_speed[usable]) * 1000.0)


def _block_interval_ms(header: RafHeader, blocks: np.ndarray) -> tuple[float, str]:
    """Return ``(milliseconds between blocks, how it was found)``.

    The header has an "update interval" byte ("ms (normally 10 / hlvc
    100)"), but it cannot be trusted on its own: LFS 0.8 writes one block
    per physics step, 1 ms apart, and still says 10. So the step is
    measured from the data (:func:`_kinematic_interval_ms`) and then
    matched with what the header offers, in this order:

    ``"header"``
        the update interval, when the measurement agrees with it;
    ``"lap_time"``
        the header's lap time divided by the number of blocks, when the
        measurement agrees with that (the file holds exactly one lap, so
        the times then add up to the official lap time);
    ``"kinematics"``
        the measurement itself, rounded to a step LFS is known to use
        when it is close to one (a file that stops before the lap ends);
    ``"default"``
        nothing could be measured and the header says nothing: 10 ms.
    """
    n = int(blocks.size)
    header_ms = float(header.update_interval_ms)
    lap_ms = header.lap_time_ms
    per_block = lap_ms / n if lap_ms and n else None
    measured = _kinematic_interval_ms(blocks)

    def agrees(candidate: float | None) -> bool:
        return (
            candidate is not None
            and measured is not None
            and candidate > 0
            and abs(candidate - measured) <= 0.05 * measured
        )

    if agrees(header_ms):
        return header_ms, "header"
    if per_block is not None and agrees(per_block):
        nearest = float(round(per_block))
        if nearest > 0 and abs(per_block - nearest) <= 0.005 * per_block:
            per_block = nearest
        return per_block, "lap_time"
    if measured is not None:
        for known in _KNOWN_INTERVALS_MS:
            if abs(measured - known) <= 0.1 * known:
                return known, "kinematics"
        return measured, "kinematics"
    if header_ms > 0:
        return header_ms, "header"
    if per_block:
        return per_block, "lap_time"
    return _DEFAULT_INTERVAL_MS, "default"


def _load_sum_ratio(blocks: np.ndarray, header: RafHeader) -> float | None:
    """Median sum of the wheels' vertical loads as a fraction of the weight."""
    if "wheels" not in (blocks.dtype.names or ()) or blocks.size == 0 or not header.mass_kg > 0:
        return None
    total = blocks["wheels"]["vertical_load"].astype(np.float64).sum(axis=1)
    return float(np.median(total)) / (header.mass_kg * GRAVITY)


def _plausible(ratio: float | None) -> bool:
    return ratio is not None and _LOAD_SUM_RANGE[0] <= ratio <= _LOAD_SUM_RANGE[1]


def _wheel_slots(header: RafHeader) -> dict[str, int] | None:
    """Map ``RL`` / ``RR`` / ``FL`` / ``FR`` to the file's wheel index.

    The format does not say in which order the wheels are stored (LFS 0.8
    writes front left, front right, rear left, rear right; ``CAR_info.bin``
    uses rear first). The header does say where each wheel is: X and Y of
    the static wheel info, relative to the car's reference point, X to
    the right and Y forwards. The two wheels furthest forward are the
    front axle, and on each axle the one further to the left is the left
    wheel. Returns ``None`` when that cannot be told (not four wheels, or
    positions missing), in which case no wheel channel is imported: a
    wheel under the wrong name is worse than no wheel.
    """
    wheels = header.static_wheels
    if len(wheels) != _MAX_WHEELS:
        return None
    by_y = sorted(range(_MAX_WHEELS), key=lambda i: wheels[i].y_m)
    rear, front = by_y[:2], by_y[2:]
    axle_gap = min(wheels[i].y_m for i in front) - max(wheels[i].y_m for i in rear)
    rear.sort(key=lambda i: wheels[i].x_m)
    front.sort(key=lambda i: wheels[i].x_m)
    widths = (
        wheels[rear[1]].x_m - wheels[rear[0]].x_m,
        wheels[front[1]].x_m - wheels[front[0]].x_m,
    )
    finite = all(np.isfinite([w.x_m, w.y_m]).all() for w in wheels)
    if not finite or not axle_gap > 0.1 or not min(widths) > 0.1:
        return None
    return {"RL": rear[0], "RR": rear[1], "FL": front[0], "FR": front[1]}


@dataclass(frozen=True)
class RafData:
    """A decoded RAF: the header and one record per data block.

    ``blocks`` is a structured array laid out exactly as the file (it is
    a view on the file's bytes, nothing is copied): fields ``throttle``,
    ``brake``, ``input_steer``, ``clutch``, ``handbrake``, ``gear``, ``g``
    (lateral, forward, upwards, in units of 1/20 g), ``speed``,
    ``car_distance``, ``pos``, ``engine_speed``, ``index_distance``,
    ``right``, ``forward`` and ``wheels`` (one record per wheel, in file
    order). :func:`raf_table` converts it to the project's table.
    """

    header: RafHeader
    blocks: np.ndarray
    #: Milliseconds between two consecutive blocks (see ``time_base``).
    block_interval_ms: float
    #: How the interval was found: ``header``, ``lap_time``, ``kinematics``
    #: or ``default``.
    time_base: str
    #: Project wheel name -> index in ``blocks["wheels"]``; ``None`` when
    #: the wheels cannot be told apart.
    wheel_slots: dict[str, int] | None
    #: Order of the three force fields inside a wheel block.
    wheel_layout: str
    #: What a reader should know about this file (also logged).
    warnings: tuple[str, ...] = ()

    @property
    def num_blocks(self) -> int:
        return int(self.blocks.size)

    @property
    def duration_ms(self) -> float:
        """Time covered by the blocks (each one stands for one interval)."""
        return self.num_blocks * self.block_interval_ms

    @property
    def lap_time_ms(self) -> int | None:
        return self.header.lap_time_ms

    @property
    def covered_m(self) -> float:
        """Distance covered along the track ruler from the first block to the last."""
        if self.num_blocks < 2:
            return 0.0
        ruler = self.header.track_ruler_length_m
        axis = lap_axis(self.blocks["index_distance"], track_length_m=ruler if ruler > 0 else None)
        finite = axis.position_m[np.isfinite(axis.position_m)]
        if finite.size < 2:
            return 0.0
        return float(finite[-1] - finite[0])

    @property
    def complete(self) -> bool:
        """Whether the file holds the whole lap, finish line to finish line.

        The file starts on the finish line by construction. It ends on it
        when the blocks add up to the lap time of the header; a header
        without a lap time is judged by the ruler instead.
        """
        lap = self.lap_time_ms
        if lap is not None:
            return abs(self.duration_ms - lap) <= 1.5 * self.block_interval_ms + 5.0
        ruler = self.header.track_ruler_length_m
        return ruler > 0 and self.covered_m >= 0.995 * ruler


def read_raf(path: str | Path) -> RafData:
    """Read the RAF at ``path``.

    Raises ``ValueError`` for a file that is not a readable RAF (see
    :func:`parse_raf_header`) and ``OSError`` when it cannot be opened. A
    file shorter than its header announces is read as far as it goes.

    Two things the header does not settle are decided from the data, and
    said in :attr:`RafData.warnings` when they are unusual:

    * the time between blocks (:func:`_block_interval_ms`);
    * which of the two possible orders the force fields of a wheel block
      have (:func:`_wheel_dtype`): the one whose vertical loads add up to
      about the weight of the car.
    """
    data = Path(path).read_bytes()
    header = parse_raf_header(data)
    available = max(0, (len(data) - header.header_size) // header.block_size)
    count = min(header.num_blocks, available) if header.num_blocks > 0 else available
    warnings: list[str] = []
    if 0 < header.num_blocks != count:
        warnings.append(
            f"the header announces {header.num_blocks} data blocks but the file "
            f"holds {count}: it was cut short"
        )

    def view(layout: str) -> np.ndarray:
        return np.frombuffer(
            data, dtype=_block_dtype(header, layout), count=count, offset=header.header_size
        )

    layout = LAYOUT_OUTSIM
    blocks = view(layout)
    ratio = _load_sum_ratio(blocks, header)
    if ratio is not None and not _plausible(ratio):
        printed = view(LAYOUT_PRINTED)
        printed_ratio = _load_sum_ratio(printed, header)
        if _plausible(printed_ratio):
            layout, blocks = LAYOUT_PRINTED, printed
            warnings.append(
                "the wheel forces are stored in the order printed in the format "
                "description (vertical load first), not the one LFS 0.8 writes"
            )
        else:
            warnings.append(
                f"the vertical wheel loads add up to {ratio:.2f} times the weight "
                "of the car: the wheel forces of this file may be unreliable"
            )

    interval_ms, time_base = _block_interval_ms(header, blocks)
    header_ms = float(header.update_interval_ms)
    if time_base != "header" and header_ms > 0 and abs(header_ms - interval_ms) > 0.05 * header_ms:
        # Normal for LFS 0.8 (1 ms blocks, header says 10): worth a line in
        # the log, not a warning to the user.
        logger.info(
            "RAF %s: blocks are %.4g ms apart (from %s); the header says %d ms",
            path,
            interval_ms,
            time_base,
            header.update_interval_ms,
        )
    if time_base == "default":
        warnings.append(
            "the time between samples could not be measured; "
            f"{_DEFAULT_INTERVAL_MS:.0f} ms is assumed"
        )

    slots = _wheel_slots(header)
    if slots is None and header.num_wheels == _MAX_WHEELS:
        warnings.append(
            "the header does not say where each wheel is; the wheel channels are not imported"
        )
    elif slots is None and header.num_wheels:
        warnings.append(
            f"the vehicle has {header.num_wheels} wheels, not four; "
            "the wheel channels are not imported"
        )
    elif slots is not None and count:
        steer = blocks["wheels"]["steer"].astype(np.float64).std(axis=0)
        front = max(steer[slots["FL"]], steer[slots["FR"]])
        rear = max(steer[slots["RL"]], steer[slots["RR"]])
        if rear > front and rear > 1e-4:
            warnings.append("the rear wheels steer more than the front ones in this file")

    for message in warnings:
        logger.warning("RAF %s: %s", path, message)
    return RafData(
        header=header,
        blocks=blocks,
        block_interval_ms=interval_ms,
        time_base=time_base,
        wheel_slots=slots,
        wheel_layout=layout,
        warnings=tuple(warnings),
    )


# ---------------------------------------------------------------------------
# Conversion to the project's table
# ---------------------------------------------------------------------------


def _unit(vectors: np.ndarray) -> np.ndarray:
    """Normalise rows of ``vectors`` (they are quantised to 1/32767)."""
    norm = np.linalg.norm(vectors, axis=1, keepdims=True)
    return np.divide(vectors, norm, out=np.zeros_like(vectors), where=norm > 0)


def _frames(blocks: np.ndarray, index: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Right, forward and up unit vectors of the car (world axes) at ``index``."""
    right = _unit(blocks["right"][index].astype(np.float64) / _VECTOR_SCALE)
    forward = _unit(blocks["forward"][index].astype(np.float64) / _VECTOR_SCALE)
    up = _unit(np.cross(right, forward))
    return right, forward, up


def sample_step(raf: RafData, sample_rate_hz: float | None) -> int:
    """Blocks per output sample for the wanted ``sample_rate_hz``.

    ``None`` (or zero) keeps every block. A file slower than the wanted
    rate is never interpolated: the step is then 1.
    """
    if not sample_rate_hz or sample_rate_hz <= 0:
        return 1
    return max(1, round(1000.0 / float(sample_rate_hz) / raf.block_interval_ms))


def raf_table(raf: RafData, *, step: int = 1) -> pd.DataFrame:
    """Return the blocks of ``raf`` as a table in the project's CSV schema.

    One row per data block, or one every ``step`` blocks (see
    :func:`sample_step`), with the columns and order of
    :data:`lfs_telemetry.telemetry.replay.SCHEMA_COLUMNS`; see the module
    docstring for the conventions. Channels a RAF does not have are NaN.
    Only the rows asked for are computed.
    """
    from .replay import SCHEMA_COLUMNS  # local: replay imports the capture stack

    header = raf.header
    blocks = raf.blocks
    n = raf.num_blocks
    index = np.arange(0, n, max(int(step), 1))
    rows = int(index.size)
    dt_s = raf.block_interval_ms / 1000.0

    # Rates are central differences over about 10 ms around each block.
    reach = max(1, round(_RATE_HALF_WINDOW_MS / raf.block_interval_ms))
    before = np.clip(index - reach, 0, max(n - 1, 0))
    after = np.clip(index + reach, 0, max(n - 1, 0))
    span_s = ((after - before) * dt_s).astype(np.float64)
    span_s[span_s <= 0] = np.nan

    cols: dict[str, Any] = {}
    cols["time_ms"] = np.rint(index * raf.block_interval_ms).astype(np.int64)

    # --- Position and velocity (world axes) --------------------------------
    def position(at: np.ndarray) -> np.ndarray:
        return blocks["pos"][at].astype(np.float64) / _POSITION_SCALE

    pos = position(index)
    velocity = (position(after) - position(before)) / span_s[:, None]
    for axis, name in enumerate("xyz"):
        cols[f"pos_{name}"] = pos[:, axis].round(_DECIMALS["pos"])
        cols[f"vel_{name}"] = velocity[:, axis].round(_DECIMALS["vel"])

    # --- Orientation ---------------------------------------------------------
    # "To work out heading from the forward-vector":
    #     float heading = atan2(-b, e);   // heading (anti-clockwise from above)
    # with b = FX / 32767, e = FY / 32767: the OutSim heading. With the
    # OutSim rotation order (heading about Z, pitch about X, roll about Y)
    # the forward vector is (-sin h cos p, cos h cos p, sin p) and the
    # right vector has z = -cos p sin r, hence pitch (+ nose up) and roll
    # (+ right side down) below. Checked on a real OutSim capture: the
    # angular velocity rebuilt from these angles matches ``AngVel``.
    right, forward, up = _frames(blocks, index)
    angle = _DECIMALS["angle"]
    cols["heading"] = np.arctan2(-forward[:, 0], forward[:, 1]).round(angle)
    cols["pitch"] = np.arcsin(np.clip(forward[:, 2], -1.0, 1.0)).round(angle)
    cols["roll"] = np.arctan2(-right[:, 2], up[:, 2]).round(angle)

    # Angular velocity of a rigid frame: w = (R x R' + F x F' + U x U') / 2,
    # a world-frame vector like OutSim's AngVel.
    r0, f0, u0 = _frames(blocks, before)
    r1, f1, u1 = _frames(blocks, after)
    omega = (
        0.5
        * (np.cross(right, r1 - r0) + np.cross(forward, f1 - f0) + np.cross(up, u1 - u0))
        / span_s[:, None]
    )
    for axis, name in enumerate("xyz"):
        cols[f"ang_vel_{name}"] = omega[:, axis].round(_DECIMALS["ang_vel"])

    # --- Acceleration (world axes, gravity removed) --------------------------
    # The three G bytes are what an accelerometer fixed to the car reads
    # along its right, forward and up axes: at rest "upwards G" is +1, and
    # on a slope the forward one shows the slope. OutSim's Accel is the
    # change of velocity in world axes, with no gravity in it. So the
    # vector is rebuilt in world axes with the car's own unit vectors and
    # the reaction to the weight (1 g upwards) is taken out. On a level
    # road this is ``frames.car_to_world(forward, lateral, heading)``.
    g_force = blocks["g"][index].astype(np.float64) * (GRAVITY / _G_SCALE)
    accel = g_force[:, 0:1] * right + g_force[:, 1:2] * forward + g_force[:, 2:3] * up
    accel[:, 2] -= GRAVITY
    for axis, name in enumerate("xyz"):
        cols[f"accel_{name}"] = accel[:, axis].round(_DECIMALS["accel"])

    # --- Driver, engine, distances -------------------------------------------
    cols["car"] = np.full(rows, header.car, dtype=object)
    cols["gear"] = blocks["gear"][index]  # 0 = R, 1 = N, 2 = first: as OutGauge
    cols["speed_ms"] = blocks["speed"][index]
    engine_speed = blocks["engine_speed"][index]
    cols["rpm"] = (engine_speed.astype(np.float64) * (60.0 / (2.0 * np.pi))).round(_DECIMALS["rpm"])
    cols["engine_ang_vel_rads"] = engine_speed
    for raf_name, ours in (("throttle", "throttle"), ("brake", "brake"), ("clutch", "clutch")):
        cols[ours] = blocks[raf_name][index]
        cols[f"input_{ours}"] = cols[ours]
    cols["input_steer"] = blocks["input_steer"][index]
    cols["input_handbrake"] = blocks["handbrake"][index]
    # "car distance: m - travelled by car" is CurrentLapDist of OutSim: it
    # starts at the finish line, like the file. "index distance" is the
    # position on the track ruler, IndexedDistance.
    distance = blocks["car_distance"]
    cols["current_lap_dist_m"] = distance[index] - (distance[0] if n else 0.0)
    cols["indexed_distance_m"] = blocks["index_distance"][index]

    # --- Wheels ---------------------------------------------------------------
    if raf.wheel_slots is not None:
        wheels = blocks["wheels"]
        for corner in WHEEL_ORDER:
            w = wheels[index, raf.wheel_slots[corner]]
            prefix = f"wheel_{corner}_"
            cols[prefix + "susp_deflect_m"] = w["susp_deflect"]
            cols[prefix + "steer_rad"] = w["steer"]
            cols[prefix + "x_force_n"] = w["x_force"]  # force right (car axes)
            cols[prefix + "y_force_n"] = w["y_force"]  # force forward
            cols[prefix + "vertical_load_n"] = w["vertical_load"]
            cols[prefix + "ang_vel_rads"] = w["ang_vel"]
            cols[prefix + "lean_rel_road_rad"] = w["lean"]
            cols[prefix + "air_temp_c"] = w["air_temp"]
            # 0 to 254 = slip rising to the one of greatest force, 255 =
            # beyond it; the native CSV stores the byte divided by 255.
            cols[prefix + "slip_fraction"] = (w["slip_fraction"].astype(np.float64) / 255.0).round(
                _DECIMALS["slip_fraction"]
            )

    # --- Context ----------------------------------------------------------------
    cols["ctx_track"] = np.full(rows, header.short_track_name or header.track, dtype=object)
    cols["ctx_view_car"] = np.full(rows, header.car, dtype=object)
    cols["ctx_lfs_version"] = np.full(rows, header.lfs_version, dtype=object)

    table = pd.DataFrame({name: np.asarray(values) for name, values in cols.items()})
    return table.reindex(columns=SCHEMA_COLUMNS)


def parse_raf(path: str | Path) -> tuple[RafHeader, pd.DataFrame]:
    """Read a RAF file and return ``(header, table)``.

    ``table`` has one row per data block in the project's CSV schema; it
    is :func:`raf_table` of :func:`read_raf`.
    """
    raf = read_raf(path)
    return raf.header, raf_table(raf)


def split_into_laps(header: RafHeader, table: pd.DataFrame) -> list[pd.DataFrame]:
    """Return the laps in ``table``: the one lap a RAF holds.

    LFS opens the file when the car crosses the finish line and closes it
    when it crosses it again, so there is nothing to cut. Earlier versions
    cut the table where the track ruler wraps, which is not the finish
    line (Blackwood's ruler starts 7 m before it) and dropped the last
    metres of every lap.
    """
    return [table] if len(table) else []


# ---------------------------------------------------------------------------
# Import: RAF -> lap CSV
# ---------------------------------------------------------------------------

#: ``progress(fraction, stage)``: ``fraction`` goes from 0 to 1 and never
#: back; ``stage`` is one of :data:`STAGE_READ`, :data:`STAGE_CONVERT`,
#: :data:`STAGE_WRITE`, :data:`STAGE_DONE`.
ProgressCallback = Callable[[float, str], None]
#: Returns true when the import must stop.
CancelCheck = Callable[[], bool]

STAGE_READ = "read"
STAGE_CONVERT = "convert"
STAGE_WRITE = "write"
STAGE_DONE = "done"

#: Share of the progress bar given to reading and converting; writing the
#: CSV takes the rest (it is where the time goes).
_PROGRESS_READ = 0.05
_PROGRESS_CONVERT = 0.15


class RafImportCancelled(Exception):
    """:func:`import_raf` was stopped by its ``cancelled`` callback.

    Nothing is left behind: the lap is written to a temporary file that
    only takes its final name when it is complete.
    """


@dataclass(frozen=True)
class RafImportResult:
    """What :func:`import_raf` did."""

    header: RafHeader
    #: The lap CSV written; empty when the file holds no lap worth writing.
    paths: tuple[Path, ...]
    #: Why nothing was written (``None`` when a file was written).
    skipped: str | None
    #: Rows of the CSV.
    samples: int
    #: Milliseconds between two rows of the CSV.
    sample_interval_ms: float
    #: Data blocks in the RAF and the milliseconds between them.
    source_blocks: int
    block_interval_ms: float
    #: Lap time of the header, when the file holds that whole lap.
    lap_time_ms: int | None
    complete: bool
    warnings: tuple[str, ...]


def default_output_dir(raf_path: str | Path) -> Path:
    """Folder an import writes to unless told otherwise: next to the RAF."""
    raf_path = Path(raf_path)
    return raf_path.parent / f"{raf_path.stem}_raf_laps"


def _lap_file_name(header: RafHeader) -> str:
    track = safe_token(header.short_track_name or header.track or "TRACK", extra_allowed="-_.")
    car = safe_token(header.car or "CAR", extra_allowed="-_.")
    player = safe_token(header.player or "RAF", extra_allowed="-_.")
    return f"raf_{player}_{track}_{car}_lap01.csv"


def _write_lap_csv(
    path: Path,
    table: pd.DataFrame,
    meta: dict[str, Any],
    report: Callable[[float], None],
    check_cancelled: Callable[[], None],
) -> None:
    """Write ``table`` to ``path`` in slices, atomically.

    The rows go to ``<path>.part`` and the file takes its name only when
    all of them are there, so a cancelled or failed import leaves nothing
    that looks like a lap.
    """
    from .replay import SCHEMA_HEADER  # local: replay imports the capture stack

    part = path.with_name(path.name + ".part")
    total = len(table)
    try:
        with part.open("w", newline="", encoding="utf-8") as fp:
            fp.write(SCHEMA_HEADER + "\n")
            fp.write(format_meta_line(meta) + "\n")
            for start in range(0, max(total, 1), _WRITE_CHUNK_ROWS):
                check_cancelled()
                chunk = table.iloc[start : start + _WRITE_CHUNK_ROWS]
                chunk.to_csv(fp, index=False, header=start == 0, lineterminator="\n")
                report(min(start + _WRITE_CHUNK_ROWS, total) / max(total, 1))
        check_cancelled()
        os.replace(part, path)
    except BaseException:
        with contextlib.suppress(OSError):
            part.unlink()
        raise


def import_raf(
    raf_path: str | Path,
    out_dir: str | Path | None = None,
    *,
    sample_rate_hz: float | None = DEFAULT_SAMPLE_RATE_HZ,
    skip_incomplete: bool = True,
    min_samples: int = 100,
    min_lap_distance_frac: float = 0.8,
    progress: ProgressCallback | None = None,
    cancelled: CancelCheck | None = None,
) -> RafImportResult:
    """Convert the RAF at ``raf_path`` into a lap CSV of the project.

    The CSV has the schema of
    :func:`lfs_telemetry.telemetry.replay.write_csv_replay` and a ``# meta``
    line (``kind`` = ``import``, ``source`` = ``raf``, ``samples``, ``car``,
    ``track``, ``lap_index``, ``duration_s``, ``complete`` and, for a
    complete lap, the ``lap_time_ms`` of the header), so
    :meth:`LapTelemetry.from_csv` and the capture catalog treat it like
    any lap. A RAF holds one lap, hence one file:
    ``raf_<player>_<track>_<car>_lap01.csv``.

    The function is safe to run in a worker thread: it touches nothing
    but its arguments, calls ``progress(fraction, stage)`` as it advances
    and stops with :class:`RafImportCancelled` soon after ``cancelled()``
    returns true, leaving no file behind.

    Parameters
    ----------
    raf_path:
        Source ``.raf`` file.
    out_dir:
        Destination folder, created if missing. Defaults to
        :func:`default_output_dir`.
    sample_rate_hz:
        Samples per second of the CSV: 100 by default, the rate of a
        native capture. ``None`` keeps every block of the file (1000 per
        second with LFS 0.8, a CSV ten times larger). See
        :func:`sample_step`.
    skip_incomplete:
        Write nothing for a file that stops well before the end of the
        lap (LFS was closed, or the file was cut): one that covers less
        than ``min_lap_distance_frac`` of the track ruler. ``False``
        writes whatever the file holds.
    min_samples:
        Write nothing when the CSV would have fewer rows than this.
    min_lap_distance_frac:
        See ``skip_incomplete``. Between this fraction and the whole lap
        the file is written and marked ``complete: false``.

    Raises ``ValueError`` for a file that is not a readable RAF and
    ``OSError`` when a file cannot be read or written.
    """
    raf_path = Path(raf_path)
    out_dir = default_output_dir(raf_path) if out_dir is None else Path(out_dir)
    done = 0.0

    def report(fraction: float, stage: str) -> None:
        nonlocal done
        done = max(done, min(float(fraction), 1.0))
        if progress is not None:
            progress(done, stage)

    def check_cancelled() -> None:
        if cancelled is not None and cancelled():
            raise RafImportCancelled(str(raf_path))

    report(0.0, STAGE_READ)
    check_cancelled()
    raf = read_raf(raf_path)
    header = raf.header
    step = sample_step(raf, sample_rate_hz)
    samples = len(range(0, raf.num_blocks, step))
    complete = raf.complete

    def result(paths: tuple[Path, ...], skipped: str | None) -> RafImportResult:
        return RafImportResult(
            header=header,
            paths=paths,
            skipped=skipped,
            samples=samples if paths else 0,
            sample_interval_ms=step * raf.block_interval_ms,
            source_blocks=raf.num_blocks,
            block_interval_ms=raf.block_interval_ms,
            lap_time_ms=raf.lap_time_ms if complete else None,
            complete=complete,
            warnings=raf.warnings,
        )

    if samples < max(int(min_samples), 1):
        report(1.0, STAGE_DONE)
        return result((), f"only {samples} samples")
    ruler = header.track_ruler_length_m
    if skip_incomplete and ruler > 0:
        needed = ruler * max(0.0, min(float(min_lap_distance_frac), 1.0))
        covered = raf.covered_m
        if covered < needed:
            report(1.0, STAGE_DONE)
            return result((), f"the file covers {covered:.0f} m of a {ruler:.0f} m lap")

    report(_PROGRESS_READ, STAGE_CONVERT)
    check_cancelled()
    table = raf_table(raf, step=step)
    meta = {
        "kind": KIND_IMPORT,
        "source": "raf",
        "samples": samples,
        "car": header.car or None,
        "track": (header.short_track_name or header.track) or None,
        "lap_index": 1,
        "lap_time_ms": raf.lap_time_ms if complete else None,
        "complete": complete,
        "duration_s": round(raf.duration_ms / 1000.0, 3),
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    csv_path = out_dir / _lap_file_name(header)
    written = _PROGRESS_READ + _PROGRESS_CONVERT
    report(written, STAGE_WRITE)
    _write_lap_csv(
        csv_path,
        table,
        meta,
        lambda fraction: report(written + (1.0 - written) * fraction, STAGE_WRITE),
        check_cancelled,
    )
    report(1.0, STAGE_DONE)
    return result((csv_path,), None)


def raf_to_lap_csvs(
    raf_path: str | Path,
    out_dir: str | Path | None = None,
    *,
    skip_outlap: bool = True,
    min_samples_per_lap: int = 100,
    min_lap_distance_frac: float = 0.8,
    sample_rate_hz: float | None = DEFAULT_SAMPLE_RATE_HZ,
) -> list[Path]:
    """Convert ``raf_path`` into a lap CSV and return the paths written.

    :func:`import_raf` under its earlier name and argument names
    (``skip_outlap`` is ``skip_incomplete``, ``min_samples_per_lap`` is
    ``min_samples``), for callers that only want the files. The list has
    one path, or none when the file holds no lap worth writing.
    """
    result = import_raf(
        raf_path,
        out_dir,
        sample_rate_hz=sample_rate_hz,
        skip_incomplete=skip_outlap,
        min_samples=min_samples_per_lap,
        min_lap_distance_frac=min_lap_distance_frac,
    )
    return list(result.paths)


__all__ = [
    "DEFAULT_SAMPLE_RATE_HZ",
    "LAYOUT_OUTSIM",
    "LAYOUT_PRINTED",
    "STAGE_CONVERT",
    "STAGE_DONE",
    "STAGE_READ",
    "STAGE_WRITE",
    "CancelCheck",
    "ProgressCallback",
    "RafData",
    "RafHeader",
    "RafImportCancelled",
    "RafImportResult",
    "RafStaticWheel",
    "default_output_dir",
    "import_raf",
    "parse_raf",
    "parse_raf_header",
    "raf_table",
    "raf_to_lap_csvs",
    "read_raf",
    "sample_step",
    "split_into_laps",
]
