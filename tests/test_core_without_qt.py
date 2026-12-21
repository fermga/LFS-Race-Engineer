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


def test_profile_paths_work_without_qt():
    proc = _run_without_pyside(
        """
        from lfs_telemetry import lfs_paths, user_dirs
        assert lfs_paths.smx_dir() == user_dirs.data_dir() / "smx"
        assert lfs_paths.knw_dir() == user_dirs.data_dir() / "knw"
        """
    )
    assert proc.returncode == 0, proc.stderr


def test_manual_instructions_work_without_qt(tmp_path):
    cfg = tmp_path / "cfg.txt"
    original = b"OutSim Mode 0\r\n"
    cfg.write_bytes(original)
    proc = _run_without_pyside(
        f"""
        import os
        from lfs_telemetry import lfs_config
        os.chdir(r"{tmp_path}")
        print(lfs_config.manual_instructions())
        """
    )
    assert proc.returncode == 0, proc.stderr
    assert "OutSim Mode 2" in proc.stdout
    assert cfg.read_bytes() == original
    assert list(tmp_path.iterdir()) == [cfg]
