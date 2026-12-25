"""Opt-in local telemetry setup. Never launch LFS or put InSim in cfg.txt."""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from dataclasses import dataclass, field
from ipaddress import IPv4Address
from pathlib import Path

from .. import lfs_config, user_dirs
from . import replay_launch


class ConfigError(Exception):
    """Short codes for the UI. Never include a path or any cfg.txt contents."""

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class Preview:
    changes: tuple[str, ...]
    can_undo: bool
    _exe: Path = field(repr=False)
    _ports: tuple[int, int] = field(repr=False)
    _revision: tuple[bytes, bytes, bytes] = field(repr=False)


_Values = dict[str, str | None]
_BOM = b"\xef\xbb\xbf"
_KEY = re.compile(rb"[ \t]*(OutSim|OutGauge)[ \t]+([a-z]+)\b", re.I)
_KEYS = {key.lower(): key for key in lfs_config.REQUIRED_SETTINGS}


def _valid(key: str, value: str) -> bool:
    if key.endswith(" Mode"):
        return value in {"0", "1", "2"}
    if key.endswith(" IP"):
        try:
            IPv4Address(value)
        except ValueError:
            return False
        return True
    if key.endswith(" Opts"):
        return bool(re.fullmatch(r"[a-fA-F0-9]{1,8}", value))
    if key.endswith(" ID"):
        return bool(re.fullmatch(r"-?[0-9]{1,10}", value))
    return bool(re.fullmatch(r"[0-9]{1,5}", value)) and int(value) <= 65535


class _Config:
    """Parse only the eleven owned fields. Never decode or rebuild other lines."""

    def __init__(self, data: bytes):
        self.bom = _BOM if data.startswith(_BOM) else b""
        self.lines = data[len(self.bom) :].splitlines(keepends=True)
        self.values: _Values = {}
        self.positions: dict[str, tuple[int, int]] = {}
        for index, line in enumerate(self.lines):
            match = _KEY.match(line)
            if not match:
                continue
            name = b" ".join(match.groups()).decode("ascii")
            key = _KEYS.get(name.lower())
            if not key:
                continue
            rest = line[match.end() :].rstrip(b"\r\n")
            if not rest.startswith((b" ", b"\t")):
                raise ConfigError("invalid")
            value = rest.strip(b" \t").decode("ascii", "replace")
            if name != key or key in self.values or not _valid(key, value):
                raise ConfigError("invalid")
            self.values[key] = value
            self.positions[key] = index, line.index(value.encode("ascii"), match.end())
        if b"\x00" in data or not self.values:
            raise ConfigError("invalid")

    def rewrite(self, values: _Values) -> bytes:
        lines = self.lines.copy()
        added = []
        end = re.search(rb"\r\n|\r|\n", lines[0])
        newline = end[0] if end else b"\r\n"
        for key, value in values.items():
            previous = self.values.get(key)
            if previous is None:
                if value is not None:
                    added.append(f"{key} {value}".encode("ascii") + newline)
                continue
            index, start = self.positions[key]
            line = lines[index]
            lines[index] = (
                b""
                if value is None
                else line[:start] + value.encode("ascii") + line[start + len(previous) :]
            )
        # Insert before an existing entry, preserving even a missing final newline.
        first = next(iter(self.positions.values()))[0]
        lines[first:first] = added
        return self.bom + b"".join(lines)


def _closed() -> None:
    if replay_launch.has_pending() or replay_launch._running():
        raise ConfigError("busy")


def _paths(exe: Path) -> tuple[Path, Path]:
    replay_launch._validate_exe(exe)
    cfg = exe.with_name("cfg.txt")
    if not replay_launch._regular(exe) or not replay_launch._regular(cfg):
        raise ConfigError("invalid")
    root = user_dirs.data_dir().resolve()
    if root.is_relative_to(exe.parent):
        raise ConfigError("invalid")
    token = hashlib.sha256(os.fsencode(os.path.normcase(exe))).hexdigest()
    backup = root / f"telemetry-{token}.json"
    for path in (backup, backup.with_suffix(".pending")):
        if path.is_symlink() or (path.exists() and not replay_launch._regular(path)):
            raise ConfigError("conflict")
    return cfg, backup


@contextmanager
def _operation() -> Iterator[None]:
    try:
        yield
    except (ValueError, FileNotFoundError):
        raise ConfigError("invalid") from None
    except (OSError, subprocess.SubprocessError):
        raise ConfigError("failed") from None


@contextmanager
def _lock() -> Iterator[None]:
    """Take the same cross-process lock as spectator launch and recovery."""
    path = replay_launch.journal(legacy=True).with_suffix(".lock")
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink() or (path.exists() and not replay_launch._regular(path)):
        raise ConfigError("conflict")
    with path.open("a+b") as lock:
        try:
            if sys.platform == "win32":
                import msvcrt

                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise ConfigError("busy") from None
        yield


def _undo_values(saved: bytes, config: _Config) -> _Values:
    if not saved:
        return {}
    try:
        record = json.loads(saved)
        before, after = record["before"], record["after"]
        if (
            not isinstance(before, dict)
            or not isinstance(after, dict)
            or before.keys() != after.keys()
        ):
            raise ValueError
        for key, value in before.items():
            if key not in lfs_config.REQUIRED_SETTINGS or (
                value is not None and (not isinstance(value, str) or not _valid(key, value))
            ):
                raise ValueError
            if not isinstance(after[key], str) or not _valid(key, after[key]):
                raise ValueError
    except (ValueError, TypeError, KeyError, RecursionError):
        raise ConfigError("conflict") from None
    # A previous interrupted write or a manual change cannot authorize an undo.
    if any(config.values.get(key) != value for key, value in after.items()):
        return {}
    return before


def _read(exe: Path, ports: tuple[int, int]) -> tuple[Preview, _Config, _Values, _Values, bool]:
    cfg, backup = _paths(exe)
    data = cfg.read_bytes()
    config = _Config(data)
    saved = backup.read_bytes() if backup.exists() else b""
    # An interruption between the two replacements leaves either the old
    # configuration (keep the old undo) or the new one (use its pending undo).
    pending = backup.with_suffix(".pending")
    staged = pending.read_bytes() if pending.exists() else b""
    recovered = _undo_values(staged, config)
    undo = recovered or _undo_values(saved, config)
    expected = lfs_config.required_settings(
        {"OutSim Port": str(ports[0]), "OutGauge Port": str(ports[1])}
    )
    changes: _Values = {
        key: value
        for key, value in expected.items()
        if (config.values.get(key) or "").lower() != value
    }
    revision = (
        hashlib.sha256(data).digest(),
        hashlib.sha256(saved).digest(),
        hashlib.sha256(staged).digest(),
    )
    preview = Preview(tuple(changes), bool(undo), exe, ports, revision)
    return preview, config, changes, undo, bool(recovered)


def inspect_config(exe: Path, *, outsim_port: int, outgauge_port: int) -> Preview:
    """Inspect an explicitly chosen installation without storing or changing anything."""
    ports = outsim_port, outgauge_port
    if outsim_port == outgauge_port or not all(type(p) is int and 1 <= p <= 65535 for p in ports):
        raise ConfigError("invalid")
    with _operation():
        _closed()
        return _read(exe, ports)[0]


@contextmanager
def _staged(path: Path, data: bytes) -> Iterator[Path]:
    """Flush in the destination directory before an atomic replacement."""
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
            temp = Path(file.name)
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
        yield temp
    finally:
        if temp is not None:
            temp.unlink(missing_ok=True)


def _write(preview: Preview, *, restore: bool) -> None:
    with _operation():
        cfg, backup = _paths(preview._exe)
        with _lock():
            _closed()
            current, config, changes, undo, recovered = _read(preview._exe, preview._ports)
            if current != preview or (restore and not undo):
                raise ConfigError("conflict")
            if not restore and not changes:
                return
            pending = backup.with_suffix(".pending")
            if recovered:
                pending.replace(backup)
            else:
                pending.unlink(missing_ok=True)
            updated = config.rewrite(undo if restore else changes)
            with _staged(cfg, updated) as staged:
                if not restore:
                    before = {key: config.values.get(key) for key in changes}
                    record = json.dumps({"before": before, "after": changes}).encode("ascii")
                    with _staged(pending, record) as new_backup:
                        new_backup.replace(pending)
                try:
                    _closed()
                    _paths(preview._exe)
                    previous = backup.read_bytes() if backup.exists() else b""
                    if (
                        hashlib.sha256(previous).digest()
                        != preview._revision[2 if recovered else 1]
                        or (not restore and pending.read_bytes() != record)
                        or not replay_launch._regular(staged)
                        or staged.read_bytes() != updated
                        or hashlib.sha256(cfg.read_bytes()).digest() != preview._revision[0]
                    ):
                        raise ConfigError("conflict")
                    staged.replace(cfg)
                except (ConfigError, OSError, ValueError, subprocess.SubprocessError):
                    pending.unlink(missing_ok=True)
                    raise
                # The config is now committed. Even if housekeeping fails,
                # the next inspection resolves the undo by matching values.
                with suppress(OSError):
                    if restore:
                        backup.unlink()
                    else:
                        pending.replace(backup)


def apply_config(preview: Preview) -> None:
    """Apply the exact reviewed changes and retain one installation-specific undo."""
    _write(preview, restore=False)


def undo_config(preview: Preview) -> None:
    """Undo only owned entries still matching the last application."""
    _write(preview, restore=True)
