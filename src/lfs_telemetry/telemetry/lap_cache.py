"""On-disk cache of enriched lap telemetry.

Opening a lap means parsing its CSV (about 50 ms) and computing the
derived channels (about 55 ms). Both are pure functions of the CSV bytes,
the car parameters, the track geometry and the code that derives the
channels, so the enriched frame is memoised on disk. A warm hit unpickles
in about 10 ms.

What is stored and when it is valid
-----------------------------------
* One ``.pkl`` per capture, named after the capture's path, mtime and
  size: editing or replacing the CSV makes a new entry.
* Only the *enriched* frame is stored. Enrichment only adds columns, so
  the raw frame is recovered as ``enriched[raw_columns]`` (this halves the
  file compared with storing both).
* Each entry carries a *signature* of everything else the derived channels
  depend on (see :func:`enrichment_signature`): car parameters, the
  racing-line geometry file of the track and the version of the code.
  A calibration, a regenerated racing line or an application upgrade
  changes the signature and the entry is recomputed instead of serving
  stale channels.

Size
----
The cache is bounded: after each save the least recently used entries are
deleted until the folder is back under :func:`max_bytes` (512 MB by
default, ``LFS_RACE_ENGINEER_CACHE_MB`` to change it). It lives in
``cache/`` inside the user data folder
(:func:`lfs_telemetry.user_dirs.cache_dir`) and is disposable: deleting
it only costs the next load of each lap.

Pickle is used without compression on purpose: on a 14k-row enriched frame
plain pickle writes in about 16 ms and reads in about 10 ms, gzip-1 takes
350 ms and 50 ms. The files are only ever read back by this application
from the user's own profile.
"""

from __future__ import annotations

import contextlib
import hashlib
import logging
import math
import os
import pickle
import threading
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .. import user_dirs

logger = logging.getLogger(__name__)

# Bumped when the on-disk payload layout changes. The value is part of
# the name of each entry, so entries of another layout are never opened:
# they stay until the size limit prunes them as the oldest. Those before 5
# may hold the id of a car as a number.
_CACHE_FORMAT_VERSION = 5

_CACHE_SUFFIX = ".pkl"
_DEFAULT_MAX_MB = 512
_ENV_MAX_MB = "LFS_RACE_ENGINEER_CACHE_MB"
# After a prune the folder is left this far below the limit, so a burst of
# loads does not prune on every save.
_PRUNE_TARGET = 0.8

# The modules the derived channels come from: ``derived.py``, what it
# imports from this package and what the geometry of the track is read with.
_ENRICHMENT_MODULES = (
    "derived.py",
    "observables.py",
    "frames.py",
    "channels.py",
    "constants.py",
    "tyre_state.py",
    "replay.py",
    "protocol/packets.py",
    "track/loader.py",
    "track/projection.py",
)

# Single shared lock so concurrent writers can't race on the same key.
# Reads are fine without locking (atomic file replace on write).
_write_lock = threading.Lock()


def cache_dir() -> Path:
    """Return the user-scoped cache directory, creating it if needed."""
    return user_dirs.cache_dir()


@dataclass(frozen=True)
class CacheKey:
    """Stable key derived from the source CSV's identity on disk."""

    path: Path
    mtime_ns: int
    size: int

    @classmethod
    def for_path(cls, path: str | Path) -> CacheKey | None:
        p = Path(path)
        try:
            st = p.stat()
        except OSError:
            return None
        return cls(path=p.resolve(), mtime_ns=st.st_mtime_ns, size=st.st_size)

    def filename(self) -> str:
        # Hash the absolute path so different captures with the same
        # basename do not collide; mtime+size make the key change
        # whenever the source bytes change.
        h = hashlib.sha1(
            f"{self.path}|{self.mtime_ns}|{self.size}|v{_CACHE_FORMAT_VERSION}".encode()
        ).hexdigest()[:16]
        stem = self.path.stem[:32].replace(" ", "_")
        return f"{stem}__{h}{_CACHE_SUFFIX}"


@dataclass(frozen=True)
class CacheEntry:
    """A cache hit: the enriched frame and what it was computed from."""

    enriched: pd.DataFrame
    raw_columns: tuple[str, ...]
    signature: str

    def raw(self) -> pd.DataFrame:
        """The raw frame, recovered from the enriched one."""
        return self.enriched.loc[:, list(self.raw_columns)]


def max_bytes() -> int:
    """Size limit of the cache folder in bytes."""
    raw = os.environ.get(_ENV_MAX_MB, "").strip()
    try:
        megabytes = float(raw) if raw else float(_DEFAULT_MAX_MB)
    except ValueError:
        megabytes = float(_DEFAULT_MAX_MB)
    if not math.isfinite(megabytes):
        # ``inf`` and ``nan`` are numbers to float() and no size: turning
        # them into bytes raised, and a lap could not be opened.
        megabytes = float(_DEFAULT_MAX_MB)
    return int(max(megabytes, 0.0) * 1024 * 1024)


def _code_token() -> str:
    """Identify the code that computes the derived channels.

    A packaged build is identified by its version and commit. In a source
    checkout the version does not change between edits, so the modules
    that define the derived channels are identified by mtime and size.
    """
    from .. import __version__
    from ..build_info import get_build_info

    info = get_build_info()
    if info.commit:
        return f"{info.version}+{info.commit}"
    parts = [__version__]
    here = Path(__file__).resolve().parent
    for rel in _ENRICHMENT_MODULES:
        try:
            st = (here / rel).stat()
        except OSError:
            continue
        parts.append(f"{rel}:{st.st_mtime_ns}:{st.st_size}")
    return "|".join(parts)


def enrichment_signature(spec: object, track: str | None) -> str:
    """Digest of everything, besides the CSV, that the enriched frame depends on.

    *spec* is the car's ``CarSpec`` (any dataclass); *track* the LFS track
    code of the lap, used to find its racing-line geometry file.
    """
    import dataclasses

    from .track.loader import find_racing_line_csv

    if dataclasses.is_dataclass(spec) and not isinstance(spec, type):
        car_part = repr(sorted(dataclasses.asdict(spec).items()))
    else:
        car_part = repr(spec)
    geometry_part = "no-geometry"
    if track:
        csv = find_racing_line_csv(track)
        if csv is not None:
            try:
                st = Path(csv).stat()
                geometry_part = f"{Path(csv).name}:{st.st_mtime_ns}:{st.st_size}"
            except OSError:
                geometry_part = "no-geometry"
    blob = "\n".join((_code_token(), car_part, geometry_part))
    return hashlib.sha1(blob.encode("utf-8", "replace")).hexdigest()


def load(path: str | Path | CacheKey) -> CacheEntry | None:
    """Return the cached entry for *path*, or ``None`` on a miss or error.

    The caller must compare :attr:`CacheEntry.signature` with the current
    :func:`enrichment_signature` before trusting ``enriched``; the raw
    frame is valid either way.
    """
    key = path if isinstance(path, CacheKey) else CacheKey.for_path(path)
    if key is None:
        return None
    target = cache_dir() / key.filename()
    if not target.is_file():
        return None
    try:
        with open(target, "rb") as fp:
            payload = pickle.load(fp)
    except Exception:
        # Unreadable entry: truncated file, or a pickle written by another
        # pandas/numpy version (those fail with AttributeError, ImportError,
        # TypeError... not only UnpicklingError). The cache is disposable,
        # so any failure is a miss: drop the file and let the caller
        # rebuild it from the CSV.
        logger.info("dropping unreadable lap cache entry %s", target.name)
        with contextlib.suppress(OSError):
            target.unlink()
        return None
    if not isinstance(payload, dict) or payload.get("format") != _CACHE_FORMAT_VERSION:
        return None
    enriched = payload.get("enriched")
    raw_columns = payload.get("raw_columns")
    signature = payload.get("signature")
    if (
        not isinstance(enriched, pd.DataFrame)
        or not isinstance(raw_columns, (list, tuple))
        or not isinstance(signature, str)
        or not set(raw_columns) <= set(enriched.columns)
    ):
        return None
    # Mark the entry as recently used for the size-based eviction.
    with contextlib.suppress(OSError):
        os.utime(target)
    return CacheEntry(enriched=enriched, raw_columns=tuple(raw_columns), signature=signature)


def save(
    path: str | Path | CacheKey,
    raw: pd.DataFrame,
    enriched: pd.DataFrame,
    signature: str = "",
) -> None:
    """Persist the enriched frame of *path*. Best-effort; errors are swallowed.

    *raw* only contributes its column names (enrichment never changes the
    raw columns, it adds to them). A lazy caller passes the key from
    before the read so an older frame cannot be saved as a newer file.
    """
    key = CacheKey.for_path(path.path if isinstance(path, CacheKey) else path)
    if key is None or (isinstance(path, CacheKey) and key != path):
        return
    raw_columns = [c for c in raw.columns if c in enriched.columns]
    if len(raw_columns) != len(raw.columns):
        # The enriched frame is not a superset of the raw one: recovering
        # raw from it would lose columns, so do not cache.
        return
    target = cache_dir() / key.filename()
    tmp = target.with_suffix(target.suffix + ".tmp")
    payload = {
        "format": _CACHE_FORMAT_VERSION,
        "enriched": enriched,
        "raw_columns": raw_columns,
        "signature": signature,
    }
    try:
        with _write_lock:
            with open(tmp, "wb") as fp:
                pickle.dump(payload, fp, protocol=pickle.HIGHEST_PROTOCOL)
            os.replace(tmp, target)
            _prune_locked()
    except OSError:
        # Disk full / permission denied → silently skip caching.
        with contextlib.suppress(OSError):
            tmp.unlink()


def _entries() -> list[tuple[float, int, Path]]:
    """``(last used, size, path)`` of every entry in the cache folder."""
    out: list[tuple[float, int, Path]] = []
    for child in cache_dir().iterdir():
        if child.suffix not in (_CACHE_SUFFIX, ".tmp"):
            continue
        try:
            st = child.stat()
        except OSError:
            continue
        out.append((st.st_mtime, st.st_size, child))
    return out


def total_bytes() -> int:
    """Current size of the cache folder."""
    return sum(size for _, size, _ in _entries())


def _prune_locked(limit: int | None = None) -> int:
    limit = max_bytes() if limit is None else limit
    entries = _entries()
    total = sum(size for _, size, _ in entries)
    if total <= limit:
        return 0
    target = int(limit * _PRUNE_TARGET)
    removed = 0
    for _used, size, path in sorted(entries, key=lambda e: e[0]):  # oldest first
        if total <= target:
            break
        try:
            path.unlink()
        except OSError:
            continue
        total -= size
        removed += 1
    if removed:
        logger.info("lap cache: removed %d least recently used entries", removed)
    return removed


def clear() -> int:
    """Delete every cached entry. Returns the count removed."""
    n = 0
    with _write_lock:
        for _used, _size, child in _entries():
            try:
                child.unlink()
                n += 1
            except OSError:
                pass
    return n


__all__ = [
    "CacheEntry",
    "CacheKey",
    "cache_dir",
    "clear",
    "enrichment_signature",
    "load",
    "max_bytes",
    "save",
    "total_bytes",
]
