"""``python -m lfs_telemetry.studio`` entry point."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="lfs-telemetry-studio",
        description="Native LFS telemetry analyser (PySide6 + pyqtgraph).",
    )
    parser.add_argument(
        "workspace",
        nargs="?",
        default="captures",
        help=("Workspace folder containing capture .csv files (default: ./captures)."),
    )
    return parser.parse_args(argv)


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
    workspace = Path(args.workspace).expanduser().resolve()

    # Imported lazily so ``--help`` stays snappy and a missing PySide6
    # gives a focused error instead of a dependency tower-of-babel
    # traceback at import time.
    from lfs_telemetry.studio.app import create_app
    from lfs_telemetry.studio.main_window import MainWindow

    app = create_app(sys.argv)
    window = MainWindow(workspace)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
