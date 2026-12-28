"""What is worked out from the table of a track, kept for as long as the table is the same.

The gaps, the maps and the timing lines are drawn many times a second from
things that take from a tenth of a millisecond to a tenth of a second to work
out, and that only depend on the racing table of the track. They used to be
kept by track code until the program closed, so a table that was added or
replaced while it ran never reached them. :func:`per_table` keeps each of them
beside the geometry it was made from and makes it again when that changes.

:func:`~lfs_telemetry.telemetry.track.loader.cached_track_geometry` looks at
the file on every call, which a lap needs: what the lap cache keeps is signed
with the date of the table. A drawing does not, and asks the disk once a second.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from functools import update_wrapper
from typing import TYPE_CHECKING, Generic, ParamSpec, TypeVar

if TYPE_CHECKING:
    from .loader import TrackGeometry

_P = ParamSpec("_P")
_T = TypeVar("_T")

#: Seconds a drawing takes the table of a track for unchanged.
LOOK_AGAIN_S = 1.0

_now = time.monotonic
_looked: dict[str, tuple[float, TrackGeometry | None]] = {}


def _geometry(track: str) -> TrackGeometry | None:
    """The geometry of ``track``, from a look at its file no older than ``LOOK_AGAIN_S``."""
    from . import loader  # it reads tables with pandas, which some callers do without

    now = _now()
    seen = _looked.get(track)
    if seen is None or not 0.0 <= now - seen[0] < LOOK_AGAIN_S:
        seen = _looked[track] = now, loader.cached_track_geometry(track)
    return seen[1]


class PerTable(Generic[_P, _T]):
    """``build(track, ...)``, worked out again only when the table of ``track`` changes."""

    def __init__(self, build: Callable[_P, _T], size: int) -> None:
        self._build = build
        self._size = size
        self._kept: dict[tuple[object, ...], tuple[TrackGeometry | None, _T]] = {}
        update_wrapper(self, build)

    def __call__(self, *args: _P.args, **kwargs: _P.kwargs) -> _T:
        key = (*args, *kwargs.items())
        geometry = _geometry(str(args[0]))
        known = self._kept.get(key)
        if known is None or known[0] is not geometry:
            if known is None and len(self._kept) >= self._size:
                self._kept.clear()
            known = self._kept[key] = geometry, self._build(*args, **kwargs)
        return known[1]

    def cache_clear(self) -> None:
        """Forget everything that was worked out, and when the tables were looked at."""
        self._kept.clear()
        _looked.clear()


def per_table(size: int) -> Callable[[Callable[_P, _T]], PerTable[_P, _T]]:
    """Decorator that keeps up to ``size`` results of a function of a track.

    The code of the track is its first argument, and all of them must be
    hashable. A track without a table keeps its result too, until it has one.
    """

    def keep(build: Callable[_P, _T]) -> PerTable[_P, _T]:
        return PerTable(build, size)

    return keep
