"""``python -m lfs_telemetry.studio`` entry point."""

from __future__ import annotations

import argparse
import logging
import sys
from collections.abc import Sequence
from pathlib import Path


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="lfs-race-engineer",
        description="LFS Race Engineer: capture and analyse Live for Speed telemetry.",
    )
    parser.add_argument(
        "path",
        nargs="?",
        default=None,
        help=(
            "Workspace folder with capture .csv files, or one capture .csv to open. "
            "Default: the folder used last time, else Documents\\LFS Race Engineer."
        ),
    )
    return parser.parse_args(argv)


def _legacy_default_workspaces() -> list[Path]:
    """Folders that versions up to 0.5.x used as the default workspace."""
    out = [Path.cwd() / "captures"]
    if getattr(sys, "frozen", False):
        out.insert(0, Path(sys.executable).resolve().parent / "captures")
    return out


def resolve_workspace(arg: str | None, last_used: str | None = None) -> tuple[Path, Path | None]:
    """Decide which folder to open, and which capture file to select in it.

    * a folder argument is the workspace;
    * a file argument (double-click on an associated ``.csv``) opens its
      folder and selects the file;
    * with no argument: the workspace used last time if it still exists,
      else a ``captures`` folder left by an older version next to the
      program (so existing recordings stay visible), else
      ``Documents\\LFS Race Engineer``.
    """
    from lfs_telemetry import user_dirs

    if arg:
        path = Path(arg).expanduser().resolve()
        if path.is_file():
            return path.parent, path
        return path, None
    if last_used:
        last = Path(last_used)
        if last.is_dir():
            return last, None
    for legacy in _legacy_default_workspaces():
        if legacy.is_dir() and any(legacy.rglob("*.csv")):
            return legacy, None
    return user_dirs.default_captures_dir(), None


#: Named mutex held while Studio runs. The installer (``AppMutex`` in
#: ``installer/lfs-race-engineer.iss``) checks it so it never replaces
#: files of a running application. Keep the two names identical.
APP_MUTEX_NAME = "LFSRaceEngineer_Running"
_app_mutex_handle = None


def _hold_app_mutex() -> None:
    """Create the named mutex on Windows and keep it for the process lifetime."""
    global _app_mutex_handle
    if not sys.platform.startswith("win") or _app_mutex_handle is not None:
        return
    try:
        import ctypes

        _app_mutex_handle = ctypes.windll.kernel32.CreateMutexW(None, False, APP_MUTEX_NAME)
    except Exception:  # never block start-up for this
        _app_mutex_handle = None


def _show_error_dialog(exc_type: type[BaseException], exc: BaseException, log_path: Path) -> None:
    """Tell the user something went wrong and where the details are."""
    from PySide6.QtWidgets import QApplication, QMessageBox

    if QApplication.instance() is None:
        return
    from lfs_telemetry.studio.i18n import tr

    QMessageBox.critical(
        None,
        tr("Unexpected error"),
        tr(
            "Something went wrong: {error}\n\n"
            "The application will keep running. Details were written to:\n{path}"
        ).format(error=f"{exc_type.__name__}: {exc}", path=log_path),
    )


def _self_test(report_path: Path | None) -> int:
    """Build the main window off-screen and report what is running.

    The packaged ``.exe`` has no console, so the result goes to a JSON
    file. Exit code 0 means every module imported, the window could be
    constructed and the bundled data was found; anything else is 1 with
    the traceback in the report.
    """
    import json
    import os
    import tempfile
    import traceback

    report: dict[str, object] = {"ok": False}
    code = 1
    try:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        # Never touch the real profile: the self-test is not a user session.
        scratch = Path(tempfile.mkdtemp(prefix="lfs-re-selftest-"))
        os.environ["LFS_RACE_ENGINEER_HOME"] = str(scratch / "home")

        import numpy
        import pandas
        import pyqtgraph
        import scipy
        from PySide6 import __version__ as pyside_version
        from PySide6.QtCore import qVersion

        from lfs_telemetry.build_info import get_build_info
        from lfs_telemetry.studio.app import create_app
        from lfs_telemetry.studio.main_window import MainWindow
        from lfs_telemetry.telemetry.track.loader import find_racing_line_csv
        from lfs_telemetry.telemetry.track.overlay import find_overlay_image

        info = get_build_info()
        report.update(
            version=info.version,
            commit=info.commit,
            built_utc=info.built_utc,
            dirty=info.dirty,
            frozen=bool(getattr(sys, "frozen", False)),
            python=sys.version.split()[0],
            numpy=numpy.__version__,
            pandas=pandas.__version__,
            scipy=scipy.__version__,
            pyside6=pyside_version,
            qt=qVersion(),
            pyqtgraph=pyqtgraph.__version__,
        )

        app = create_app(sys.argv[:1])
        workspace = scratch / "captures"
        workspace.mkdir(parents=True)
        window = MainWindow(workspace)
        window.show()
        app.processEvents()
        report["window_title"] = window.windowTitle()
        window.close()
        app.processEvents()

        racing = find_racing_line_csv("BL1")
        image = find_overlay_image("BL")
        report["racing_line_found"] = racing is not None
        report["track_image_found"] = image is not None
        if racing is None:
            raise RuntimeError("bundled racing_lines/BL1_racing.csv not found")
        if image is None:
            raise RuntimeError("bundled track image for BL not found")
        report["ok"] = True
        code = 0
    except Exception:  # the report must always be written
        report["error"] = traceback.format_exc()
    text = json.dumps(report, indent=2)
    if report_path is not None:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(text, encoding="utf-8")
    else:
        print(text)
    return code


def main(argv: Sequence[str] | None = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    # Hidden switch used by the in-app capture runner: when running as a
    # PyInstaller-frozen launcher there is no ``python -m lfs_telemetry``
    # available, so the launcher re-exec's itself with ``--cli <subcmd>
    # ...`` and we delegate straight to the regular CLI dispatcher.
    if raw and raw[0] == "--cli":
        from lfs_telemetry.cli import main as cli_main

        return cli_main(raw[1:])

    # Hidden switch used by the build pipeline: construct the whole UI
    # off-screen, write a JSON report and exit. See ``_self_test``.
    if raw and raw[0] == "--self-test":
        return _self_test(Path(raw[1]) if len(raw) > 1 else None)

    args = _parse_args(raw)

    from lfs_telemetry import lfs_paths, user_dirs
    from lfs_telemetry.build_info import get_build_info
    from lfs_telemetry.logging_setup import configure_logging, install_qt_message_handler

    log_path = configure_logging("studio", on_uncaught=_show_error_dialog)
    log = logging.getLogger("lfs_telemetry.studio")
    log.info("starting LFS Race Engineer %s", get_build_info().describe())

    # One-time move of the state that versions up to 0.5.x kept in the
    # registry and in several folders.
    user_dirs.migrate_legacy_files()
    copied = lfs_paths.migrate_legacy_settings()
    if copied:
        log.info("migrated %d settings from the registry", len(copied))

    last_used = lfs_paths.settings().value(lfs_paths.KEY_LAST_WORKSPACE, "", type=str)
    workspace, capture_file = resolve_workspace(args.path, str(last_used) or None)
    workspace.mkdir(parents=True, exist_ok=True)
    log.info("workspace: %s (log file: %s)", workspace, log_path)

    # Imported lazily so ``--help`` stays snappy and a missing PySide6
    # gives a focused error instead of a dependency tower-of-babel
    # traceback at import time.
    from lfs_telemetry.studio.app import create_app
    from lfs_telemetry.studio.main_window import MainWindow

    _hold_app_mutex()
    app = create_app(sys.argv)
    install_qt_message_handler()
    window = MainWindow(workspace)
    window.show()
    if capture_file is not None:
        window.open_capture(capture_file)
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
