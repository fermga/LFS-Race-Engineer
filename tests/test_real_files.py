"""The real files some tests read have one place each (``tests/real_files.py``)."""

from __future__ import annotations

import re
from pathlib import Path

from tests import real_files

_TESTS = Path(__file__).resolve().parent
_ROOT = _TESTS.parent


def test_no_test_names_a_folder_of_one_developers_machine():
    """Three files had the capture of one PC written in them, two with no way to move it."""
    theirs = re.compile(r"lfs-race-engineer[\\/]+captures", re.IGNORECASE)
    named = [
        path.relative_to(_TESTS).as_posix()
        for path in sorted(_TESTS.rglob("*.py"))
        if path != Path(__file__).resolve() and theirs.search(path.read_text(encoding="utf-8"))
    ]

    assert named == []


def test_a_variable_moves_a_real_file_and_without_it_git_ignores_its_place(monkeypatch, tmp_path):
    monkeypatch.setenv("LFS_RE_KNW_DIR", str(tmp_path))
    assert real_files._place("LFS_RE_KNW_DIR", "knw") == tmp_path

    monkeypatch.setenv("LFS_RE_KNW_DIR", "  ")
    assert real_files._place("LFS_RE_KNW_DIR", "knw") == _ROOT / "assets" / "knw"
    monkeypatch.delenv("LFS_RE_KNW_DIR")
    assert real_files._place("LFS_RE_KNW_DIR", "knw") == _ROOT / "assets" / "knw"

    ignored = (_ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "*.raf" in ignored
    for folder in ("capture", "smx", "pth", "knw"):
        assert f"/assets/{folder}/" in ignored


def test_the_track_files_are_not_looked_for_in_the_profile_of_the_tests():
    """That profile is an empty folder: the tests that read them never ran."""
    from lfs_telemetry import lfs_paths

    for place in (real_files.LFS_PTH_DIR, real_files.LFS_KNW_DIR, real_files.SMX_PACK_DIR):
        assert place not in (lfs_paths.smx_dir(), lfs_paths.knw_dir())
        assert lfs_paths.smx_dir().parent not in place.parents
