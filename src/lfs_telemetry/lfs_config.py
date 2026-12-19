"""Helpers to read and patch the LFS ``cfg.txt`` with the OutSim and
OutGauge settings the capture needs. (InSim has no cfg.txt key: it is
opened at runtime with ``/insim <port>``, which LFS's start-up script,
``data/script/autoexec.lfs``, can do at every start: see
:func:`enable_insim_autostart`.)

This module is GUI-independent so it can be used both from the Studio
"Configure LFS…" dialog and from the standalone ``scripts/patch_lfs_cfg.py``
helper.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

# Required LFS cfg.txt key/value pairs (LFS keys are case-sensitive,
# space-separated). Values are the strings as they must appear on disk.
#
# NOTE: InSim has no cfg.txt key in LFS — it is started at runtime
# with ``/insim <port>`` in the LFS console or by launching with
# ``LFS.exe /insim=29999``. Writing an ``InSim Port`` entry makes LFS
# show a red "unknown setting" warning at the top of the screen.
REQUIRED_SETTINGS: dict[str, str] = {
    "OutSim Mode": "2",  # 0=off 1=driving 2=driving+replay
    "OutSim Opts": "1ff",  # OutSimPack2 extended payload (all blocks)
    "OutSim Delay": "1",  # ~10 ms (LFS ticks at 100 Hz)
    "OutSim IP": "127.0.0.1",
    "OutSim Port": "30000",
    "OutSim ID": "0",
    "OutGauge Mode": "1",
    "OutGauge Delay": "1",
    "OutGauge IP": "127.0.0.1",
    "OutGauge Port": "30001",
    "OutGauge ID": "0",
}

# Candidate install folders are owned by :mod:`lfs_paths`
# (``lfs_paths._STATIC_CANDIDATES``). This module keeps only the
# cfg.txt patching logic and a couple of GUI-independent path
# helpers — it deliberately does not duplicate discovery logic.


@dataclass(slots=True)
class PatchResult:
    """Outcome of :func:`patch_cfg`."""

    cfg_path: Path
    backup_path: Path | None
    updated: list[str] = field(default_factory=list)
    added: list[str] = field(default_factory=list)
    final_values: dict[str, str] = field(default_factory=dict)

    def summary_text(self) -> str:
        lines = [f"Patched {self.cfg_path}"]
        if self.backup_path is not None:
            lines.append(f"Backup: {self.backup_path}")
        lines.append("")
        for key, value in self.final_values.items():
            tag = (
                "UPDATED" if key in self.updated else "ADDED  " if key in self.added else "OK     "
            )
            lines.append(f"  [{tag}] {key:18s} {value}")
        return "\n".join(lines)


def is_valid_lfs_dir(path: Path) -> bool:
    """True if *path* looks like an LFS install (has LFS.exe or cfg.txt).

    GUI-independent primitive. Application code should call
    :func:`lfs_telemetry.lfs_paths.is_valid_lfs_dir` instead — it
    accepts ``None`` and is the public entry point.
    """
    return _looks_like_lfs_dir(path)


def cfg_path_for(lfs_dir: Path) -> Path:
    """Return the cfg.txt path inside *lfs_dir*."""
    return Path(lfs_dir) / "cfg.txt"


def lfs_data_dir(lfs_dir: Path) -> Path:
    """Return the ``<lfs_dir>/data`` folder where LFS writes exports."""
    return Path(lfs_dir) / "data"


def find_lfs_car_info_bins(lfs_dir: Path) -> list[Path]:
    """Return every ``*_CAR_info.bin`` file found under ``<lfs_dir>/data``.

    LFS Programmer Mode writes these exports there. Returns an empty
    list if the data folder does not exist or contains no exports.
    """
    data = lfs_data_dir(lfs_dir)
    if not data.is_dir():
        return []
    # Be permissive about case (LFS uses ``FBM_CAR_info.bin``, mods may
    # use any case). Sort for deterministic output.
    found: list[Path] = []
    seen: set[str] = set()
    for p in data.iterdir():
        if not p.is_file():
            continue
        if p.name.lower().endswith("_car_info.bin"):
            key = p.name.lower()
            if key in seen:
                continue
            seen.add(key)
            found.append(p)
    found.sort(key=lambda q: q.name.lower())
    return found


class LfsRunningError(RuntimeError):
    """Raised when cfg.txt would be patched while LFS is running.

    LFS keeps its settings in memory and rewrites ``cfg.txt`` when it
    exits, so a patch applied while it runs is silently lost.
    """


def is_lfs_running() -> bool:
    """True if an ``LFS.exe`` process is running (Windows only)."""
    if not sys.platform.startswith("win"):
        return False
    try:
        # Bytes, not text: tasklist answers in the console code page, and its
        # localised "no tasks" message does not decode in the ANSI one.
        out = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq LFS.exe", "/NH", "/FO", "CSV"],
            capture_output=True,
            timeout=5,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            check=False,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return False
    return b"lfs.exe" in (out or b"").lower()


def _split_cfg_lines(data: bytes) -> tuple[list[bytes], bytes, bool]:
    """Split cfg.txt into lines on ``\\r\\n`` / ``\\n`` only.

    Returns ``(lines, eol, ends_with_eol)``. ``str.splitlines`` must not
    be used here: it also breaks on bytes such as 0x85 (NEL in latin-1),
    0x0b, 0x0c and 0x1c-0x1e, which are legal inside an LFS value (a
    player name, for instance) and would cut that line in two.
    """
    eol = b"\r\n" if b"\r\n" in data else b"\n"
    ends_with_eol = data.endswith(b"\n")
    raw = data.split(b"\n")
    if ends_with_eol:
        raw.pop()
    lines = [ln[:-1] if ln.endswith(b"\r") else ln for ln in raw]
    return lines, eol, ends_with_eol


def _current_values(lines: list[bytes], keys: Mapping[str, str]) -> dict[str, tuple[int, str]]:
    """Map each required key present in *lines* to ``(line index, value)``."""
    found: dict[str, tuple[int, str]] = {}
    for i, line in enumerate(lines):
        for key in keys:
            if key in found:
                continue
            kb = key.encode("latin-1")
            if line == kb:
                found[key] = (i, "")
                break
            if line.startswith(kb + b" "):
                found[key] = (i, line[len(kb) + 1 :].decode("latin-1"))
                break
    return found


def required_settings(overrides: Mapping[str, str] | None = None) -> dict[str, str]:
    """:data:`REQUIRED_SETTINGS` with caller overrides (ports, address)."""
    merged = dict(REQUIRED_SETTINGS)
    for key, value in (overrides or {}).items():
        if key not in REQUIRED_SETTINGS:
            raise KeyError(f"not a setting this module manages: {key!r}")
        merged[key] = str(value)
    return merged


def manual_instructions() -> str:
    """Return the copy/paste-ready snippet shown to users."""
    blocks: list[str] = []
    last_prefix: str | None = None
    for key, value in REQUIRED_SETTINGS.items():
        prefix = key.split(" ", 1)[0]
        if last_prefix is not None and prefix != last_prefix:
            blocks.append("")
        blocks.append(f"{key} {value}")
        last_prefix = prefix
    return "\n".join(blocks)


def preview_cfg_patch(
    lfs_dir: Path, overrides: Mapping[str, str] | None = None
) -> dict[str, tuple[str | None, str]]:
    """Return a dry-run preview of what :func:`patch_cfg` would change.

    The mapping is keyed by setting name and the value is
    ``(current_value, target_value)``:

    * ``current_value is None`` \u2192 key is missing and would be **added**
    * ``current_value == target_value`` \u2192 key is **already correct**
    * otherwise the key would be **updated** in place

    Raises :class:`FileNotFoundError` if cfg.txt does not exist.
    """
    cfg = cfg_path_for(lfs_dir)
    if not cfg.exists():
        raise FileNotFoundError(
            f"{cfg} does not exist. Launch LFS once to generate cfg.txt, then quit and try again.",
        )
    wanted = required_settings(overrides)
    lines, _eol, _ends = _split_cfg_lines(cfg.read_bytes())
    current = _current_values(lines, wanted)
    return {
        key: (current[key][1] if key in current else None, target) for key, target in wanted.items()
    }


def patch_cfg(
    lfs_dir: Path,
    overrides: Mapping[str, str] | None = None,
    *,
    allow_running: bool = False,
) -> PatchResult:
    """Patch ``<lfs_dir>/cfg.txt`` with :data:`REQUIRED_SETTINGS`.

    * Existing keys are updated in place; missing keys are appended at
      the end under a marker comment. Every other byte of the file is
      preserved, including its line-ending style.
    * *overrides* replaces individual values, e.g. the ports chosen in
      the capture settings: ``{"OutSim Port": "30010"}``.
    * The file is only rewritten when something changes. Before that,
      the current file is copied to ``cfg.txt.bak`` (the state before our
      last modification), and the new content is written to a temporary
      file and moved into place, so a crash cannot leave half a file.

    Raises :class:`FileNotFoundError` if the cfg file does not exist
    (LFS must be launched once to generate it) and
    :class:`LfsRunningError` if LFS is running, unless *allow_running*:
    LFS rewrites cfg.txt on exit and would discard the patch.
    """
    cfg = cfg_path_for(lfs_dir)
    if not cfg.exists():
        raise FileNotFoundError(
            f"{cfg} does not exist. Launch LFS once to generate cfg.txt, then quit and try again.",
        )
    if not allow_running and is_lfs_running():
        raise LfsRunningError(
            "LFS is running. It rewrites cfg.txt when it exits, which would undo the "
            "patch: close LFS and try again."
        )

    wanted = required_settings(overrides)
    original = cfg.read_bytes()
    lines, eol, ends_with_eol = _split_cfg_lines(original)
    current = _current_values(lines, wanted)

    updated: list[str] = []
    for key, value in wanted.items():
        if key in current and current[key][1] != value:
            lines[current[key][0]] = f"{key} {value}".encode("latin-1")
            updated.append(key)

    added = [key for key in wanted if key not in current]
    if added:
        if lines and lines[-1].strip():
            lines.append(b"")
        lines.append(b"// Added by LFS Race Engineer (lfs_config.patch_cfg)")
        lines.extend(f"{key} {wanted[key]}".encode("latin-1") for key in added)

    backup = cfg.with_suffix(".txt.bak")
    backup_made: Path | None = None
    if updated or added:
        new_bytes = eol.join(lines) + (eol if ends_with_eol or added else b"")
        shutil.copy2(cfg, backup)
        backup_made = backup
        tmp = cfg.with_suffix(".txt.tmp")
        try:
            tmp.write_bytes(new_bytes)
            os.replace(tmp, cfg)
        finally:
            if tmp.exists():
                tmp.unlink()

    return PatchResult(
        cfg_path=cfg,
        backup_path=backup_made
        if backup_made is not None
        else (backup if backup.exists() else None),
        updated=updated,
        added=added,
        final_values=dict(wanted),
    )


# ---------------------------------------------------------------------------
# InSim at every start: LFS's start-up script
# ---------------------------------------------------------------------------

#: The script LFS runs when it reaches the entry screen. Its own first line
#: says so: "This script is run when LFS reaches the main entry screen".
_AUTOEXEC = Path("data") / "script" / "autoexec.lfs"
#: A line that opens InSim: ``/insim 29999`` (``/insim=29999`` is taken too).
_INSIM_LINE = re.compile(rb"^[ \t]*/insim[ \t=]+(\d+)[ \t]*$", re.IGNORECASE)
_AUTOEXEC_MARKER = b"// Added by LFS Race Engineer: open InSim at every start"


def autoexec_path_for(lfs_dir: Path) -> Path:
    """LFS's start-up script inside *lfs_dir*."""
    return lfs_dir / _AUTOEXEC


def insim_autostart_port(lfs_dir: Path) -> int | None:
    """The port LFS's start-up script opens InSim on, or ``None`` if it does not."""
    try:
        data = autoexec_path_for(lfs_dir).read_bytes()
    except OSError:
        return None
    port = None
    for line in _split_cfg_lines(data)[0]:
        match = _INSIM_LINE.match(line)
        if match:
            port = int(match.group(1))  # LFS runs them in order: the last one stands
    return port


@dataclass(slots=True)
class AutoexecResult:
    """Outcome of :func:`enable_insim_autostart` / :func:`disable_insim_autostart`."""

    path: Path
    #: The script as it was before this change; ``None`` if nothing changed
    #: or there was no script.
    backup_path: Path | None
    changed: bool
    #: The port the script opens InSim on now; ``None`` if it does not.
    port: int | None


def _write_autoexec(path: Path, original: bytes | None, new_bytes: bytes) -> Path | None:
    backup: Path | None = None
    if original is not None:
        backup = path.with_suffix(".lfs.bak")
        shutil.copy2(path, backup)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".lfs.tmp")
    try:
        tmp.write_bytes(new_bytes)
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink()
    return backup


def enable_insim_autostart(lfs_dir: Path, port: int = 29999) -> AutoexecResult:
    """Make LFS open InSim by itself: ``/insim <port>`` in its start-up script.

    * A line that opens InSim already (on any port) is set to *port* in
      place; otherwise the line is added at the end, under a comment that
      says who put it there. Every other byte of the script is kept,
      with its line endings.
    * The script is only rewritten when something changes. Before that it
      is copied to ``autoexec.lfs.bak``, and the new content is written to
      a temporary file and moved into place.
    * LFS reads the script when it starts and never writes it, so this can
      be done with LFS running: it takes effect the next time LFS starts.
    """
    if not 1 <= int(port) <= 65535:
        raise ValueError(f"not a TCP port: {port}")
    path = autoexec_path_for(lfs_dir)
    original = path.read_bytes() if path.exists() else None
    lines, eol, ends_with_eol = _split_cfg_lines(original or b"")
    if not (original or b"").strip():
        lines, eol = [], b"\r\n"  # no script yet, or an empty one: LFS writes CRLF
    wanted = f"/insim {int(port)}".encode("ascii")

    found = [i for i, line in enumerate(lines) if _INSIM_LINE.match(line)]
    if found:
        if all(lines[i].strip() == wanted for i in found):
            return AutoexecResult(path, None, False, int(port))
        for i in found:
            lines[i] = wanted
    else:
        if lines and lines[-1].strip():
            lines.append(b"")
        lines += [_AUTOEXEC_MARKER, wanted]
    new_bytes = eol.join(lines) + (eol if ends_with_eol or not found else b"")
    backup = _write_autoexec(path, original, new_bytes)
    return AutoexecResult(path, backup, True, int(port))


def disable_insim_autostart(lfs_dir: Path) -> AutoexecResult:
    """Take the lines that open InSim out of LFS's start-up script again."""
    path = autoexec_path_for(lfs_dir)
    if not path.exists():
        return AutoexecResult(path, None, False, None)
    original = path.read_bytes()
    lines, eol, ends_with_eol = _split_cfg_lines(original)
    kept: list[bytes] = []
    for line in lines:
        if line.strip() == _AUTOEXEC_MARKER:
            if kept and not kept[-1].strip():
                kept.pop()  # the blank line put before the comment
        elif not _INSIM_LINE.match(line):
            kept.append(line)
    if len(kept) == len(lines):
        return AutoexecResult(path, None, False, None)
    new_bytes = eol.join(kept) + (eol if ends_with_eol and kept else b"")
    backup = _write_autoexec(path, original, new_bytes)
    return AutoexecResult(path, backup, True, None)


def _looks_like_lfs_dir(path: Path) -> bool:
    try:
        if not path.is_dir():
            return False
    except OSError:
        return False
    return any((path / marker).exists() for marker in ("LFS.exe", "cfg.txt"))


def read_lfs_vr_mode(lfs_dir: Path) -> tuple[str, int] | None:
    """Detect whether LFS is set to render to a VR headset in ``cfg.txt``.

    Returns ``(backend, vr_system)`` where ``backend`` is ``"OpenVR"``
    or ``"Oculus"`` and ``vr_system`` is LFS's raw VR-system index, or
    ``None`` when LFS targets a flat monitor / 3D-display device (no
    headset), when ``cfg.txt`` is missing, or when the setting cannot
    be parsed.

    Modern LFS (0.6+) stores the display device on a single
    ``G3D_OPTIONS`` line::

        G3D_OPTIONS <a> <b> <c> <d> <device> <vr_system> <fmt>

    where ``device`` is ``0`` = TV / monitor / projector, ``1`` = 3D
    display device and ``2`` = VR headset, and ``vr_system`` is ``0`` =
    Oculus Rift, ``1`` = OpenVR (SteamVR). The field positions are
    confirmed against LFS's own language strings (``3h_g3ddev*`` for
    the device selector, ``3h_hsriftvr``/``3h_hsopenvr`` for the VR
    system). When present, this line is authoritative.

    Legacy builds used discrete ``OpenVR Mode N`` / ``Oculus Mode N``
    lines; those remain recognised for backward compatibility.
    """
    cfg = cfg_path_for(lfs_dir)
    if not cfg.exists():
        return None
    try:
        text = cfg.read_text(encoding="latin-1")
    except OSError:
        return None

    legacy: tuple[str, int] | None = None
    for line in text.splitlines():
        parts = line.split()
        if not parts:
            continue

        # Modern single-line form. When present it decides the answer:
        # a non-headset device means VR is off, regardless of any other
        # (stale) line still sitting in the file. ``parts[0]`` is the
        # ``G3D_OPTIONS`` key itself, so the 5th value (device) is at
        # index 5 and the 6th (vr_system) at index 6.
        if parts[0] == "G3D_OPTIONS" and len(parts) >= 7:
            try:
                device = int(parts[5])
                vr_system = int(parts[6])
            except ValueError:
                continue
            if device != 2:  # 0 = monitor, 1 = 3D display — not a headset
                return None
            backend = "OpenVR" if vr_system == 1 else "Oculus"
            return backend, vr_system

        # Legacy discrete form: "OpenVR Mode 1" / "Oculus Mode 0".
        if len(parts) >= 3 and parts[0] in {"OpenVR", "Oculus", "VR"} and parts[1] == "Mode":
            try:
                value = int(parts[2])
            except ValueError:
                continue
            if value > 0:
                legacy = (parts[0], value)

    return legacy


__all__ = [
    "REQUIRED_SETTINGS",
    "PatchResult",
    "cfg_path_for",
    "find_lfs_car_info_bins",
    "is_valid_lfs_dir",
    "lfs_data_dir",
    "manual_instructions",
    "patch_cfg",
    "preview_cfg_patch",
    "read_lfs_vr_mode",
]


def main(argv: list[str] | None = None) -> int:
    """``python -m lfs_telemetry.lfs_config [--insim-autostart[=PORT]] [<LFS folder>]``.

    With ``--insim-autostart`` LFS's start-up script is also made to open
    InSim at every start (port 29999 unless another is given).
    """
    from .lfs_paths import autodetect_lfs_dir

    args = list(sys.argv[1:] if argv is None else argv)
    insim_port: int | None = None
    for arg in [a for a in args if a.startswith("--insim-autostart")]:
        args.remove(arg)
        _, _, value = arg.partition("=")
        try:
            insim_port = int(value) if value else 29999
        except ValueError:
            print(f"ERROR: not a port: {value}")
            return 1
    target: Path
    if args:
        target = Path(args[0])
    else:
        guess = autodetect_lfs_dir()
        if guess is None:
            print("Usage: python -m lfs_telemetry.lfs_config <LFS install folder>")
            return 1
        target = guess

    try:
        result = patch_cfg(target)
    except (FileNotFoundError, LfsRunningError) as exc:
        print(f"ERROR: {exc}")
        return 1
    print(result.summary_text())
    if insim_port is not None:
        try:
            script = enable_insim_autostart(target, insim_port)
        except (OSError, ValueError) as exc:
            print(f"ERROR: {exc}")
            return 1
        state = "now opens" if script.changed else "already opens"
        print(f"{script.path} {state} InSim on port {script.port} when LFS starts.")
    print()
    print("Done. Now launch LFS and enter a session.")
    return 0


if __name__ == "__main__":  # pragma: no cover - entry point
    sys.exit(main())
