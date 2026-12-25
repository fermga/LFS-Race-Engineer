"""The application's own data is package data (MEJ-09)."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from lfs_telemetry import app_paths, user_dirs
from lfs_telemetry.telemetry.track import loader, overlay

PACKAGE = Path(app_paths.__file__).resolve().parent


def test_the_data_is_inside_the_package():
    assert app_paths.data_dir() == PACKAGE / "data"
    assert (app_paths.racing_lines_dir() / "BL1_racing.csv").is_file()
    assert (app_paths.racing_lines_dir() / "_manifest.json").is_file()
    assert (app_paths.tracks_dir() / "BL.webp").is_file()
    assert (app_paths.config_dir() / "track_overlays.json").is_file()
    assert (app_paths.config_dir() / "cars.example.json").is_file()


@pytest.mark.parametrize(
    ("language", "expected"),
    [
        ("es", "MANUAL.es.md"),
        ("en", "MANUAL.en.md"),
        ("de", "MANUAL.de.md"),
        ("fr", "MANUAL.fr.md"),
        ("it", "MANUAL.it.md"),
        ("pt", "MANUAL.pt.md"),
        ("ru", "MANUAL.ru.md"),
        ("zh", "MANUAL.zh.md"),
        ("tr", "MANUAL.tr.md"),
        ("xx", "MANUAL.en.md"),
    ],
)
def test_the_manual_is_found_in_the_interface_language(language, expected):
    path = app_paths.manual_doc_path(language, spanish_code="es")
    assert path is not None and path.name == expected and path.is_file()


def test_nothing_depends_on_the_current_directory(tmp_path, monkeypatch):
    """The packaged app used to change directory at start to find its data."""
    monkeypatch.chdir(tmp_path)
    assert loader.find_racing_line_csv("bl1") == app_paths.racing_lines_dir() / "BL1_racing.csv"
    assert overlay.find_overlay_image("bl") == app_paths.tracks_dir() / "BL.webp"
    assert app_paths.manual_doc_path("en", spanish_code="es") is not None


def test_a_file_in_the_users_data_folder_wins_over_the_bundled_one():
    # The test session points the data folder at an empty temporary folder.
    tables = user_dirs.data_dir() / "racing_lines"
    pictures = user_dirs.data_dir() / "tracks"
    tables.mkdir(parents=True)
    pictures.mkdir(parents=True)
    (tables / "BL1_racing.csv").write_text("s_m\n0\n", encoding="utf-8")
    (tables / "ZZ9_racing.csv").write_text("s_m\n0\n", encoding="utf-8")
    (pictures / "BL.png").write_bytes(b"x")

    assert loader.find_racing_line_csv("BL1") == tables / "BL1_racing.csv"
    assert loader.find_racing_line_csv("ZZ9") == tables / "ZZ9_racing.csv"  # a track we do not ship
    assert loader.find_racing_line_csv("AS1") == app_paths.racing_lines_dir() / "AS1_racing.csv"
    assert overlay.find_overlay_image("BL") == pictures / "BL.png"
    assert overlay.find_overlay_image("AS") == app_paths.tracks_dir() / "AS.webp"


def test_the_project_declares_its_data_files_for_the_wheel():
    """Every file under data/ is matched by the package-data patterns."""
    import tomllib

    root = PACKAGE.parents[1]
    config = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
    patterns = config["tool"]["setuptools"]["package-data"]["lfs_telemetry"]
    packaged = {p for pattern in patterns for p in PACKAGE.glob(pattern)}
    shipped = {
        p for p in app_paths.data_dir().rglob("*") if p.is_file() and "__pycache__" not in p.parts
    }
    missing = sorted(p.relative_to(PACKAGE).as_posix() for p in shipped - packaged)
    assert not missing, f"not packaged: {missing}"


@pytest.mark.parametrize("script", ["build.ps1", "test_installer.ps1"])
def test_the_build_and_the_installer_test_look_for_every_typeface(script):
    text = (PACKAGE.parents[1] / "scripts" / script).read_text(encoding="utf-8")
    fonts = [p.name for p in (app_paths.data_dir() / "fonts").iterdir()]
    assert len(fonts) == 4
    for name in fonts:
        assert rf"lfs_telemetry\data\fonts\{name}" in text, name


def test_the_data_is_found_from_a_clean_interpreter_in_another_folder(tmp_path):
    env = dict(os.environ)
    env["PYTHONPATH"] = str(PACKAGE.parent)
    code = (
        "from lfs_telemetry import app_paths;"
        "from lfs_telemetry.telemetry.track import loader;"
        "p = loader.find_racing_line_csv('BL1');"
        "assert p is not None and p.is_file(), p;"
        "assert app_paths.manual_doc_path('es', spanish_code='es').is_file();"
        "print('ok')"
    )
    done = subprocess.run(
        [sys.executable, "-c", code],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert done.returncode == 0 and done.stdout.strip() == "ok", done.stderr[-1500:]
