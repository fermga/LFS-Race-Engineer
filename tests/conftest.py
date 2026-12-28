"""Shared pytest setup: no test may touch the real user profile.

The redirection below runs at import time, before any project module is
imported, because several modules resolve their folders from the
environment. Each test then gets its own empty ``LFS_RACE_ENGINEER_HOME``
(settings, lap cache, workbooks, calibration), so state never leaks from
one test to the next either.

A session-end guard compares the real Windows registry key and the real
lap-cache folder with their state before the run and fails the session if
anything changed.
"""

from __future__ import annotations

import atexit
import os
import shutil
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

import pytest

# --- 1. Remember the real locations, then redirect everything ---------------

_REAL_LOCALAPPDATA = os.environ.get("LOCALAPPDATA")
_REAL_HOME = Path.home()

_SESSION_ROOT = Path(tempfile.mkdtemp(prefix="lfs-re-tests-"))
# Every run left this folder behind. It goes when the interpreter does, after
# everything that may still write to it; what is still open is left.
atexit.register(shutil.rmtree, _SESSION_ROOT, ignore_errors=True)
for _var, _sub in (
    ("LOCALAPPDATA", "localappdata"),
    ("APPDATA", "appdata"),
    ("USERPROFILE", "profile"),
    ("HOME", "profile"),
    ("XDG_CACHE_HOME", "xdg-cache"),
    ("XDG_CONFIG_HOME", "xdg-config"),
):
    _dir = _SESSION_ROOT / _sub
    _dir.mkdir(parents=True, exist_ok=True)
    os.environ[_var] = str(_dir)
os.environ["LFS_RACE_ENGINEER_HOME"] = str(_SESSION_ROOT / "home")
# Never open real windows, whatever the caller's environment says.
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:  # Qt standard paths resolve through the OS, not the environment.
    from PySide6.QtCore import QStandardPaths

    QStandardPaths.setTestModeEnabled(True)
except Exception:  # pragma: no cover - core-only install without Qt
    pass


_REGISTRY_KEYS = (
    r"Software\LFS Race Engineer",
    r"Software\LFS-Race-Engineer",
    r"Software\TNFR-LFS",
)


def _registry_snapshot() -> dict[str, object] | None:
    """Every value under the application's registry keys (Windows only)."""
    if not sys.platform.startswith("win"):
        return None
    import winreg

    out: dict[str, object] = {}

    def walk(path: str) -> None:
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, path)
        except OSError:
            return
        with key:
            n_sub, n_val, _ = winreg.QueryInfoKey(key)
            for i in range(n_val):
                name, data, kind = winreg.EnumValue(key, i)
                out[f"{path}\\{name}"] = (kind, data)
            for sub in [winreg.EnumKey(key, i) for i in range(n_sub)]:
                walk(f"{path}\\{sub}")

    for root in _REGISTRY_KEYS:
        walk(root)
    return out


def _real_user_files() -> set[str]:
    """Files in the real per-user folders the application writes to."""
    roots = [_REAL_HOME / ".lfs-telemetry"]
    if _REAL_LOCALAPPDATA:
        base = Path(_REAL_LOCALAPPDATA)
        roots += [
            base / "LFS Race Engineer",  # current data folder
            base / "lfs-telemetry-viewer",  # legacy cache + overlay calibration
            base / "LFS-Race-Engineer",  # legacy workbooks
        ]
    found: set[str] = set()
    for root in roots:
        if root.is_dir():
            found.update(f"{p}|{p.stat().st_mtime_ns}" for p in root.rglob("*") if p.is_file())
    return found


_BEFORE_REGISTRY = _registry_snapshot()
_BEFORE_FILES = _real_user_files()


def _quiet_pyqtgraph_exit() -> None:
    """Keep pyqtgraph from writing one line per plot when the run ends.

    Studio turns on pyqtgraph's ``crashWarning`` option, and with it
    pyqtgraph writes "ViewBox should be closed before application exit" at
    interpreter exit for every plot still alive: hundreds of lines after a
    test run, where the process is about to go away anyway. (Destroying
    the leftover windows here instead was tried and crashes Qt.) The
    option stays on for the whole run and is only switched off for the
    exit.
    """
    pyqtgraph = sys.modules.get("pyqtgraph")
    if pyqtgraph is not None:
        pyqtgraph.setConfigOption("crashWarning", False)


def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    """Fail the run if any test wrote to the real registry or user folders."""
    _quiet_pyqtgraph_exit()
    problems: list[str] = []
    after_registry = _registry_snapshot()
    if after_registry != _BEFORE_REGISTRY:
        before = _BEFORE_REGISTRY or {}
        after = after_registry or {}
        changed = sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k))
        problems.append("registry values changed: " + ", ".join(changed[:10]))
    new_files = sorted(_real_user_files() - _BEFORE_FILES)
    if new_files:
        problems.append("user files written: " + ", ".join(f.split("|")[0] for f in new_files[:10]))
    if problems:
        reporter = session.config.pluginmanager.get_plugin("terminalreporter")
        for line in problems:
            msg = f"HERMETICITY FAILURE: the test run touched the real user profile ({line})"
            if reporter is not None:
                reporter.write_line(msg, red=True)
            else:  # pragma: no cover
                print(msg, file=sys.stderr)
        session.exitstatus = pytest.ExitCode.TESTS_FAILED


# --- 2. Per-test isolation --------------------------------------------------


@pytest.fixture(autouse=True)
def _isolated_user_state(tmp_path_factory: pytest.TempPathFactory, monkeypatch: pytest.MonkeyPatch):
    """Give every test an empty settings/cache/workbooks/calibration home."""
    monkeypatch.setenv("LFS_RACE_ENGINEER_HOME", str(tmp_path_factory.mktemp("lfs-home")))
    yield


@pytest.fixture(autouse=True)
def _no_crew_chief_here(monkeypatch: pytest.MonkeyPatch):
    """Whoever runs the tests may have Crew Chief installed. None of them opens it
    or looks at its settings.

    It counts as not installed, and a capture that asks for it gets a helper
    that never ends. A test of the real functions imports them by name.
    """
    from lfs_telemetry.app import crew_chief, crew_chief_profile

    def refuse(exe: Path) -> None:
        raise AssertionError(f"a test tried to open {exe}")

    monkeypatch.setattr(crew_chief, "find", lambda _preferred="": None)
    monkeypatch.setattr(crew_chief, "_start", refuse)
    monkeypatch.setattr(crew_chief, "launch", lambda *_a, **_k: SimpleNamespace(poll=lambda: None))
    monkeypatch.setattr(crew_chief, "look", lambda: (False, 0))
    monkeypatch.setattr(crew_chief, "show", refuse)
    nowhere = Path(os.environ["LFS_RACE_ENGINEER_HOME"]) / "no Crew Chief"
    monkeypatch.setattr(crew_chief_profile, "folder", lambda: nowhere)
    monkeypatch.setattr(crew_chief_profile, "_chosen", lambda: "")


@pytest.fixture(autouse=True)
def _work_of_the_event_loop():
    """Do after each test what Studio leaves for its event loop, which a test
    run does not have.

    A widget that is deleted "later" would stay until the process ends, and a
    change of skin restyles every widget there is: many minutes in a complete
    run. Garbage is collected here too because, once Studio's application
    exists, the automatic collector is off and Studio collects from a timer of
    the GUI thread (``studio.app.GuiThreadCollector``, which says why).
    """
    yield
    studio_app = sys.modules.get("lfs_telemetry.studio.app")
    if studio_app is not None:
        from PySide6.QtCore import QCoreApplication, QEvent

        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
        studio_app.collect_due_garbage()
