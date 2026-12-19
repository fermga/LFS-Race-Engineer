"""The telemetry core and the CLI helpers work without PySide6 (MEJ-10)."""

from __future__ import annotations

import subprocess
import sys
import textwrap


def _run_without_pyside(code: str) -> subprocess.CompletedProcess[str]:
    """Run *code* in a fresh interpreter where importing PySide6 fails."""
    blocker = textwrap.dedent(
        """
        import sys
        sys.modules["PySide6"] = None  # any `import PySide6...` raises ImportError
        sys.modules["pyqtgraph"] = None
        """
    )
    return subprocess.run(
        [sys.executable, "-c", blocker + textwrap.dedent(code)],
        capture_output=True,
        text=True,
        timeout=120,
    )


def test_core_modules_import_without_qt():
    proc = _run_without_pyside(
        """
        import lfs_telemetry.lfs_paths, lfs_telemetry.lfs_config, lfs_telemetry.user_dirs
        import lfs_telemetry.telemetry, lfs_telemetry.cli
        import lfs_telemetry.telemetry.observer_feed, lfs_telemetry.app.observer_server
        print("ok")
        """
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == "ok"


def test_saved_lfs_dir_is_simply_unknown_without_qt():
    proc = _run_without_pyside(
        """
        from lfs_telemetry import lfs_paths
        assert lfs_paths.get_lfs_dir() is None
        lfs_paths.autodetect_lfs_dir()  # must not raise
        print("ok")
        """
    )
    assert proc.returncode == 0, proc.stderr


def test_config_helper_patches_cfg_without_qt(tmp_path):
    (tmp_path / "cfg.txt").write_bytes(b"OutSim Mode 0\r\n")
    # The helper refuses to patch while LFS runs; the test must not depend on
    # whether it happens to be running on this machine.
    proc = _run_without_pyside(
        f"""
        from lfs_telemetry import lfs_config
        lfs_config.is_lfs_running = lambda: False
        assert lfs_config.main([r"{tmp_path}"]) == 0
        """
    )
    assert proc.returncode == 0, proc.stderr
    assert b"OutSim Mode 2" in (tmp_path / "cfg.txt").read_bytes()
