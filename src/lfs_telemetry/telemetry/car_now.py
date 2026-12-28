"""The observed car right now, from the capture to the layers that move with it.

The live snapshot says everything ten times a second. That is enough for a
figure, but a needle or a road drawn from it moves in steps. LFS reports the
car a hundred times a second, and the newest report is also left in a few
bytes of memory that the capture and the program that shows it share.

Neither of them waits for the other. A record read while it was being written
does not match its checksum, and counts as no record.

The two programs have clocks of their own, and so has LFS: see :mod:`.clocks`.
"""

from __future__ import annotations

import hashlib
import math
import mmap
import os
import struct
import sys
import zlib
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .file_identity import file_key

#: What the record holds, under the names of the snapshot, besides LFS's clock.
_VALUES = (
    "view_speed_kmh",
    "view_rpm",
    "view_gear",
    "view_throttle",
    "view_brake",
    "view_clutch",
    "view_steer_deg",
    "view_accel_lat_ms2",
    "view_accel_lon_ms2",
)
_POSE = ("x", "y", "heading_rad", "vx_ms", "vy_ms", "yaw_rate")
# Is there a car, LFS's clock and the numbers. One that is not known is a NaN.
_RECORD = struct.Struct(f"<?I{len(_VALUES) + len(_POSE)}d")
_SUM = struct.Struct("<I")
_SIZE = _SUM.size + _RECORD.size


def _shared_memory(live_file: Path) -> mmap.mmap:
    """The same bytes for all who ask for the same *live_file*, whoever is first."""
    if sys.platform == "win32":
        # It has a name and no file: nothing is left behind, however a program ends.
        where = file_key(live_file).encode("utf-8")
        name = f"LFSRaceEngineer-{hashlib.sha256(where).hexdigest()[:32]}"
        return mmap.mmap(-1, _SIZE, tagname=name)
    live_file.parent.mkdir(parents=True, exist_ok=True)
    beside = os.open(live_file.with_name(f"{live_file.name}.car"), os.O_RDWR | os.O_CREAT, 0o600)
    try:
        os.ftruncate(beside, _SIZE)  # what it already holds stays
        return mmap.mmap(beside, _SIZE)
    finally:
        os.close(beside)


class CarNow:
    """The record that goes with one live file. The capture writes it, a view reads it."""

    def __init__(self, live_file: Path) -> None:
        """Raises ``OSError`` or ``ValueError`` where there is no memory to share."""
        self._memory = _shared_memory(live_file)
        # Whatever is there now may be from a capture that ended long ago.
        self._seen = self._memory[:_SIZE]

    def write(self, time_ms: int, values: Mapping[str, Any]) -> None:
        """Leave *values*, those of a snapshot, as they were at *time_ms* of LFS's clock."""
        pose = values.get("view_pose") or {}
        numbers = [values.get(key) for key in _VALUES] + [pose.get(key) for key in _POSE]
        self._put(True, time_ms, [math.nan if n is None else n for n in numbers])

    def clear(self) -> None:
        """There is no car to speak of, or it is another one from now on."""
        self._put(False, 0, [math.nan] * (len(_VALUES) + len(_POSE)))

    def _put(self, known: bool, time_ms: int, numbers: list[float]) -> None:
        record = _RECORD.pack(known, time_ms & 0xFFFFFFFF, *numbers)
        self._memory[:_SIZE] = _SUM.pack(zlib.crc32(record)) + record

    def read(self) -> tuple[int, dict[str, Any]] | None:
        """``(LFS's clock in ms, values)`` when there is a new record, or ``None``.

        Without a car the values are empty.
        """
        data = self._memory[:_SIZE]
        if data == self._seen:
            return None
        record = data[_SUM.size :]
        if zlib.crc32(record) != _SUM.unpack_from(data)[0]:
            return None  # caught in the middle: the next look finds it whole
        self._seen = data
        known, time_ms, *numbers = _RECORD.unpack(record)
        if not known:
            return time_ms, {}
        read = [None if math.isnan(n) else n for n in numbers]
        values: dict[str, Any] = dict(zip(_VALUES, read[: len(_VALUES)], strict=True))
        if values["view_gear"] is not None:
            values["view_gear"] = int(values["view_gear"])
        pose = dict(zip(_POSE, read[len(_VALUES) :], strict=True))
        values["view_pose"] = None if None in pose.values() else pose
        return time_ms, values

    def close(self) -> None:
        self._memory.close()


__all__ = ["CarNow"]
