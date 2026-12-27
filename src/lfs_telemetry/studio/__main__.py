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
    * a file argument (double-click on an associated ``.csv``) is selected.
      The workspace stays the one used last time if the file is in it, else
      it is the one the file's folders say (:func:`.lap_folders.workspace_of`);
    * with no argument: the workspace used last time if it still exists,
      else a ``captures`` folder left by an older version next to the
      program (so existing recordings stay visible), else
      ``Documents\\LFS Race Engineer``.
    """
    from lfs_telemetry import user_dirs
    from lfs_telemetry.telemetry.lap_folders import workspace_of

    last = Path(last_used) if last_used else None
    if arg:
        path = Path(arg).expanduser().resolve()
        if path.is_file():
            if last is not None and last.resolve() in path.parents:
                return last.resolve(), path
            return workspace_of(path), path
        return path, None
    if last is not None and last.is_dir():
        return last, None
    for legacy in _legacy_default_workspaces():
        if legacy.is_dir() and any(legacy.rglob("*.csv")):
            return legacy, None
    return user_dirs.default_captures_dir(), None


def _installer_workspace() -> str | None:
    """The folder for laps chosen in the installer, the first time Studio starts after it.

    The installer writes it down (``SaveLapsFolder`` in
    ``installer/lfs-race-engineer.iss``) and it is read once: from then on
    the folder is the one in the settings, as if it had been opened in Studio.
    """
    from lfs_telemetry import lfs_paths, user_dirs

    note = user_dirs.data_dir() / INSTALLER_NOTE
    try:
        chosen = note.read_text(encoding="utf-8-sig").strip()
        note.unlink()
    except (OSError, UnicodeDecodeError):
        return None
    if chosen:
        lfs_paths.settings().setValue(lfs_paths.KEY_LAST_WORKSPACE, chosen)
    return chosen or None


def _startup_workspace(arg: str | None, last_used: str | None) -> tuple[Path, Path | None] | None:
    """Offer a different folder if the original one cannot be created or opened."""
    import os

    from PySide6.QtWidgets import QFileDialog, QMessageBox

    from lfs_telemetry.studio.i18n import tr

    while True:
        workspace = None
        try:
            workspace, capture_file = resolve_workspace(arg, last_used)
            workspace.mkdir(parents=True, exist_ok=True)
            # A directory can exist without allowing listings. Check that we
            # can browse it without writing probe files into users' recordings.
            with os.scandir(workspace) as entries:
                next(entries, None)
            return workspace, capture_file
        except (OSError, RuntimeError, ValueError) as exc:
            logging.getLogger("lfs_telemetry.studio").exception("Cannot open capture folder")
            path = workspace or getattr(exc, "filename", None) or arg or last_used or ""
            answer = QMessageBox.warning(
                None,
                tr("Capture folder unavailable"),
                tr(
                    "Could not open the capture folder.\n{path}\n{error}\n\n"
                    "Choose another folder to continue or cancel to close LFS Race Engineer."
                ).format(path=path, error=getattr(exc, "strerror", None) or str(exc)),
                QMessageBox.StandardButton.Ok | QMessageBox.StandardButton.Cancel,
            )
            if answer != QMessageBox.StandardButton.Ok:
                return None
            arg = QFileDialog.getExistingDirectory(None, tr("Choose workspace folder"))
            if not arg:
                return None


#: The file, in the user data folder, where the installer leaves the folder
#: chosen for laps. Keep the name identical in ``installer/lfs-race-engineer.iss``.
INSTALLER_NOTE = "workspace.txt"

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
    previous_home = os.environ.get("LFS_RACE_ENGINEER_HOME")
    previous_platform = os.environ.get("QT_QPA_PLATFORM")
    temporary = tempfile.TemporaryDirectory(prefix="lfs-re-selftest-", ignore_cleanup_errors=True)
    try:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        # Never touch the real profile: the self-test is not a user session.
        scratch = Path(temporary.name)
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
        report["languages"] = _check_languages()
        workspace = scratch / "captures"
        workspace.mkdir(parents=True)
        window = MainWindow(workspace)
        try:
            window.show()
            app.processEvents()
            report["window_title"] = window.windowTitle()
            tabs = window._center
            report["tabs"] = [tabs.tabText(i) for i in range(tabs.count())]
            report["connection"] = _check_manual_connection(app, window)
            if sys.platform == "win32" and report["frozen"]:
                if not tabs.observer._game_video:
                    raise RuntimeError("The packaged Observer has no game video controls")
                report["observer_media"] = _check_observer_media()
        finally:
            _close_self_test_window(app, window)
        report["layout_upgrade"] = _check_layout_upgrade(app, workspace)

        racing = find_racing_line_csv("BL1")
        image = find_overlay_image("BL")
        report["racing_line_found"] = racing is not None
        report["track_image_found"] = image is not None
        if racing is None:
            raise RuntimeError("bundled racing_lines/BL1_racing.csv not found")
        if image is None:
            raise RuntimeError("bundled track image for BL not found")

        # Exercise the libraries, not only their import: a module that is
        # loaded lazily and missing from the bundle fails here, in the
        # build, instead of in a user's session.
        report["checks"] = _functional_checks(app, scratch)
        report["ok"] = True
        code = 0
    except Exception:  # the report must always be written
        report["error"] = traceback.format_exc()
    finally:
        for key, previous in (
            ("LFS_RACE_ENGINEER_HOME", previous_home),
            ("QT_QPA_PLATFORM", previous_platform),
        ):
            if previous is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = previous
        temporary.cleanup()
    text = json.dumps(report, indent=2)
    if report_path is not None:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(text, encoding="utf-8")
    else:
        print(text)
    return code


def _check_languages() -> list[str]:
    """Load each bundled language without modifying the current interface or profile."""
    from lfs_telemetry.app_paths import manual_doc_path
    from lfs_telemetry.languages import AVAILABLE_LANGS, LANG_ENGLISH
    from lfs_telemetry.studio.i18n import _load_qt_translator, catalogue
    from lfs_telemetry.telemetry.channel_interpretations import channel_catalogue

    for code in AVAILABLE_LANGS:
        manual = manual_doc_path(code)
        if not manual or manual.name != f"MANUAL.{code}.md" or not manual.stat().st_size:
            raise RuntimeError(f"Missing bundled manual for {code}")
        if code == LANG_ENGLISH:
            continue
        if not catalogue(code) or not channel_catalogue(code):
            raise RuntimeError(f"Missing interface or channel catalogue for {code}")
        if getattr(sys, "frozen", False) and _load_qt_translator(code) is None:
            raise RuntimeError(f"Missing Qt translations for {code}")
    return list(AVAILABLE_LANGS)


def _check_observer_media() -> dict[str, bool]:
    """Exercise the shipped codecs without opening LFS, a device or a network socket."""
    import time
    from fractions import Fraction

    import av
    import cv2
    import numpy as np
    import pylibsrtp
    import windows_capture
    from aiortc.codecs import base
    from aiortc.codecs.opus import OpusEncoder
    from aiortc.codecs.vpx import vp8_depayload

    from lfs_telemetry.app.observer_native import _Vp8
    from lfs_telemetry.app.observer_native_window import GameWindow

    if not callable(windows_capture.WindowsCapture) or not callable(pylibsrtp.Policy):
        raise RuntimeError("Observer capture or SRTP is unavailable")
    # Older aiortc builds use their own defaults instead of an EncoderConfig.
    config = getattr(base, "EncoderConfig", None)
    options = {"config": config(max_payload_size=1200)} if config else {}
    pixels = np.zeros((1080, 1920, 4), dtype=np.uint8)
    pixels[:, 960:, 1] = 192
    planar = np.asarray(cv2.cvtColor(pixels, cv2.COLOR_BGRA2YUV_I420), dtype=np.uint8)
    planar.flags.writeable = False
    video = _Vp8()
    decoder = av.CodecContext.create("vp8", "r")
    for index, size in enumerate(((1920, 1080), (1280, 720))):
        if index:
            # Simulate sustained receiver feedback without sleeping or
            # changing the clock used by other parts of Studio.
            video.target_bitrate = 1_500_000
            video._limit(video.target_bitrate, time.monotonic() - 3)
        frame = av.VideoFrame.from_numpy_buffer(planar, format=GameWindow.pixel_format)
        frame.pts = index * 3000
        frame.time_base = Fraction(1, 90000)
        payloads, timestamp = video.encode(frame, **options)
        if not payloads or timestamp != frame.pts:
            raise RuntimeError("Observer could not encode a timed VP8 frame")
        packet = av.Packet(b"".join(vp8_depayload(payload) for payload in payloads))
        frames = decoder.decode(packet)
        if len(frames) != 1 or (frames[0].width, frames[0].height) != size:
            raise RuntimeError(f"Observer VP8 output must be {size[0]}x{size[1]}")

    encoder = OpusEncoder()
    # Allow for encoder lookahead with up to three 20 ms frames.
    for index in range(3):
        audio = av.AudioFrame(format="s16", layout="stereo", samples=960)
        audio.planes[0].update(bytes(audio.planes[0].buffer_size))
        audio.sample_rate = 48000
        audio.time_base = Fraction(1, audio.sample_rate)
        audio.pts = index * audio.samples
        if encoder.encode(audio, **options)[0]:
            return {"vp8": True, "opus": True}
    raise RuntimeError("Observer could not encode Opus audio")


def _close_self_test_window(app, window) -> None:
    """Release the window and its plots without running the Qt event loop."""
    from PySide6.QtCore import QCoreApplication, QEvent

    if not window.close():
        raise RuntimeError("The self-test window refused to close")
    # close() hides the window. Without app.exec(), processEvents() alone
    # leaves its ViewBoxes alive until pyqtgraph shuts down.
    window.deleteLater()
    QCoreApplication.sendPostedEvents(window, QEvent.Type.DeferredDelete)
    app.processEvents()


def _check_layout_upgrade(app, workspace: Path) -> bool:
    """Exercise the old nested docks and the following restart in the packaged Qt."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QDockWidget, QMainWindow

    from lfs_telemetry import lfs_paths
    from lfs_telemetry.studio.main_window import MainWindow

    old = QMainWindow()
    area = Qt.DockWidgetArea

    def dock(name: str, position: Qt.DockWidgetArea) -> QDockWidget:
        item = QDockWidget(old)
        item.setObjectName(name)
        old.addDockWidget(position, item)
        return item

    captures = dock("CapturesDock", area.LeftDockWidgetArea)
    dock("ChannelsDock", area.RightDockWidgetArea).hide()
    track = dock("TrackMapDock", area.LeftDockWidgetArea)
    old.splitDockWidget(captures, track, Qt.Orientation.Vertical)
    old.tabifyDockWidget(track, dock("TrackElevationDock", area.LeftDockWidgetArea))
    dock("CaptureLogDock", area.BottomDockWidgetArea).show()
    old.show()
    app.processEvents()
    settings = lfs_paths.settings()
    settings.setValue("layoutVersion", 6)
    settings.setValue("windowState", old.saveState())
    settings.setValue("geometry", old.saveGeometry())
    settings.sync()
    old.close()

    for step in ("upgrade", "restart"):
        window = MainWindow(workspace)
        try:
            window.show()
            app.processEvents()
            if (
                window.dockWidgetArea(window._track_dock) != area.RightDockWidgetArea
                or window._elev_dock not in window.tabifiedDockWidgets(window._track_dock)
                or not window._log_dock.isVisible()
            ):
                raise RuntimeError(f"Incorrect dock layout after {step}")
        finally:
            _close_self_test_window(app, window)
        version = settings.value("layoutVersion", 0, int)
        if not isinstance(version, int) or version <= 6:
            raise RuntimeError(f"Window state was not saved after {step}")
    return True


def _check_manual_connection(app, window) -> bool:
    """Open the menu dialog twice, including clipboard checks on the virtual display."""
    from PySide6.QtCore import QCoreApplication, QEvent, QTimer
    from PySide6.QtWidgets import QLabel, QPlainTextEdit, QPushButton

    from lfs_telemetry.lfs_config import manual_instructions
    from lfs_telemetry.studio.widgets.lfs_config_dialog import LfsConfigDialog

    for _ in range(2):
        checks: list[bool] = []

        def check_dialog(checks: list[bool] = checks) -> None:
            dialog = app.activeModalWidget()
            if dialog is None:
                return
            try:
                if not isinstance(dialog, LfsConfigDialog):
                    return
                block = dialog.findChild(QPlainTextEdit, "cfgSnippet")
                command = dialog.findChild(QLabel, "insimCommand")
                if block is None or command is None:
                    return
                checks.append(block.isReadOnly() and block.toPlainText() == manual_instructions())
                checks.append(command.text() == "/insim 29999")
                if app.platformName() == "offscreen":
                    for button, expected in (
                        ("copyCfg", block.toPlainText()),
                        ("copyInSim", command.text()),
                    ):
                        copy_button = dialog.findChild(QPushButton, button)
                        if copy_button is None:
                            return
                        copy_button.click()
                        checks.append(app.clipboard().text() == expected)
            finally:
                dialog.close()

        QTimer.singleShot(0, check_dialog)
        window._action_configure_lfs()
        QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        if len(checks) != (4 if app.platformName() == "offscreen" else 2) or not all(checks):
            raise RuntimeError("The connection dialog did not show the expected ports")
    return True


def _functional_checks(app, scratch: Path) -> dict[str, object]:
    """Run the numeric and drawing paths a real session uses."""
    import numpy as np
    import pandas as pd
    import pyqtgraph as pg
    from PySide6.QtGui import QImage

    from lfs_telemetry.telemetry.lap import LapTelemetry
    from lfs_telemetry.telemetry.replay import SCHEMA_HEADER
    from lfs_telemetry.telemetry.track.loader import cached_track_geometry
    from lfs_telemetry.telemetry.track.overlay import find_overlay_image

    out: dict[str, object] = {}

    # scipy (spatial index) on the bundled track data.
    geometry = cached_track_geometry("BL1")
    if geometry is None:
        raise RuntimeError("could not load the BL1 track geometry")
    found = geometry.lookup(geometry.xy[:5, 0], geometry.xy[:5, 1])
    if not np.all(np.isfinite(np.asarray(found["track_s_m"], dtype=float))):
        raise RuntimeError("track lookup returned non-finite distances")
    out["track_nodes"] = int(geometry.num_nodes)

    # scipy (banded solver) behind the theoretical line of the maps.
    line = geometry.theoretical_line()
    if line is None or not np.all(np.isfinite(line)):
        raise RuntimeError("could not work out the theoretical line of BL1")
    out["theoretical_line_points"] = len(line)

    # pandas CSV round trip + the derived channels.
    n = 200
    t = np.arange(n) * 10
    frame = pd.DataFrame(
        {
            "time_ms": t,
            "car": "XFG",
            "ctx_track": "BL1",
            "speed_ms": 30.0 + np.sin(t / 300.0),
            "heading": 0.3,
            "pos_x": geometry.xy[:n, 0] if geometry.num_nodes >= n else 0.0,
            "pos_y": geometry.xy[:n, 1] if geometry.num_nodes >= n else 0.0,
            "accel_x": 1.0,
            "accel_y": -6.0,
            "accel_z": 0.0,
        }
    )
    csv = scratch / "selftest_lap.csv"
    with csv.open("w", encoding="utf-8", newline="") as fp:
        fp.write(SCHEMA_HEADER + "\n")
        frame.to_csv(fp, index=False)
    lap = LapTelemetry.from_csv(csv)
    enriched = lap.enriched
    if len(enriched) != n or len(enriched.columns) <= len(frame.columns):
        raise RuntimeError("enrichment produced no derived channels")
    out["derived_columns"] = len(enriched.columns) - len(frame.columns)

    # pyqtgraph: draw a chart off-screen and make sure something was painted.
    plot = pg.PlotWidget()
    plot.resize(400, 240)
    plot.plot(t.astype(float), enriched["speed_ms"].to_numpy(dtype=float), pen="y")
    plot.show()
    app.processEvents()
    image = plot.grab().toImage()
    plot.close()
    if image.isNull() or image.width() < 100:
        raise RuntimeError("the chart could not be rendered")
    out["chart_px"] = [image.width(), image.height()]

    # The image plugin of the bundled track maps.
    path = find_overlay_image("BL")
    track_image = QImage(str(path))
    if track_image.isNull():
        raise RuntimeError(f"Qt could not decode the track image {path}")
    out["track_image_px"] = [track_image.width(), track_image.height()]
    return out


def _ensure_output_streams() -> None:
    """Qt libraries can write diagnostics even in a windowed process."""
    import os

    for name in ("stdout", "stderr"):
        if getattr(sys, name) is None:
            # Like the normal console streams, this stays open for the process lifetime.
            stream = open(os.devnull, "w", encoding="utf-8")  # noqa: SIM115
            setattr(sys, name, stream)
            if getattr(sys, f"__{name}__") is None:
                setattr(sys, f"__{name}__", stream)


def main(argv: Sequence[str] | None = None) -> int:
    raw = list(sys.argv[1:] if argv is None else argv)
    if raw and raw[0] == "--engineer-tunnel":
        from lfs_telemetry.app.observer_tunnel import main as tunnel_main

        _hold_app_mutex()
        return tunnel_main(raw[1:])

    _ensure_output_streams()
    if raw and raw[0] == "--replay-launch":
        from lfs_telemetry.app.replay_launch import main as launch

        _hold_app_mutex()
        return launch(raw[1:])

    if raw and raw[0] == "--open-crew-chief":
        from lfs_telemetry.app.crew_chief import main as open_crew_chief

        _hold_app_mutex()
        return open_crew_chief(raw[1:])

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

    # Imported lazily so ``--help`` stays snappy and a missing PySide6
    # gives a focused error instead of a dependency tower-of-babel
    # traceback at import time.
    from lfs_telemetry.studio.app import create_app

    _hold_app_mutex()
    app = create_app(sys.argv)
    install_qt_message_handler()
    last_used = lfs_paths.settings().value(lfs_paths.KEY_LAST_WORKSPACE, "", type=str)
    selected = _startup_workspace(args.path or _installer_workspace(), str(last_used) or None)
    if selected is None:
        return 1
    workspace, capture_file = selected
    log.info("workspace: %s (log file: %s)", workspace, log_path)
    from lfs_telemetry.studio import startup_sound
    from lfs_telemetry.studio.main_window import MainWindow

    window = MainWindow(workspace)
    window.show()
    # Only here: a window built by a test or by the self-test never looks
    # for LFS (see ``MainWindow.start_lfs_link``).
    window.start_lfs_link()
    if capture_file is not None:
        window.open_capture(capture_file)
    startup_sound.play()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
