"""Discovery and isolation of CAR_info.bin files in the application profile."""

from __future__ import annotations

import pytest

from lfs_telemetry import user_dirs
from lfs_telemetry.telemetry import observables
from tests.car_data_builders import build_car_info_bin, write_profile_bin


@pytest.mark.parametrize("portable", [True, False], ids=["portable", "per-user"])
def test_profile_is_the_only_search_location(tmp_path, monkeypatch, portable):
    if not portable:
        monkeypatch.delenv(user_dirs.ENV_HOME)
        monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
        monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
        monkeypatch.setenv("HOME", str(tmp_path))

    folder = observables.user_car_info_bin_dir()
    assert folder == user_dirs.data_dir() / "car_info"
    assert observables.car_info_folders() == [folder]
    assert observables.load_car_info_bin_for("XFG") is None
    assert not folder.exists(), "A lookup must not create the profile's export directory"

    write_profile_bin("XFG_CAR_info.bin", build_car_info_bin())
    assert observables.resolve_car_spec("XFG").sources["mass_kg"] == observables.LAYER_CAR_INFO


def test_only_matching_files_in_the_profile_folder_are_used():
    write_profile_bin("FBM_CAR_info.bin", build_car_info_bin(short_name="FBM", mass_kg=551.0))
    write_profile_bin("xrg_car_info.BIN", build_car_info_bin(short_name="XRG", mass_kg=1171.0))
    write_profile_bin("XFG_CAR_info.bin.bak", build_car_info_bin(short_name="XFG"))
    write_profile_bin("archive/FZ5_CAR_info.bin", build_car_info_bin(short_name="FZ5"))
    folder = observables.user_car_info_bin_dir()
    (folder / "FXO_CAR_info.bin").mkdir()
    (folder.parent / "LX4_CAR_info.bin").write_bytes(build_car_info_bin(short_name="LX4"))

    assert observables.load_car_info_bin_for("FBM").mass_kg == pytest.approx(551.0)
    assert observables.load_car_info_bin_for("XRG").mass_kg == pytest.approx(1171.0)
    for car in ("XFG", "FZ5", "FXO", "LX4"):
        assert observables.load_car_info_bin_for(car) is None


def test_a_broken_export_does_not_hide_other_cars_or_change_the_files(caplog):
    valid = build_car_info_bin(short_name="XRG")
    good = write_profile_bin("XRG_CAR_info.bin", valid)
    bad = write_profile_bin("FBM_CAR_info.bin", b"invalid")

    assert observables.load_car_info_bin_for("FBM") is None
    assert observables.load_car_info_bin_for("XRG").short_name == "XRG"
    assert bad.name in caplog.text
    assert bad.read_bytes() == b"invalid"
    assert good.read_bytes() == valid


def test_cached_exports_follow_the_active_profile(tmp_path, monkeypatch):
    write_profile_bin("FBM_CAR_info.bin", build_car_info_bin(short_name="FBM", mass_kg=551.0))
    assert observables.car_spec_for("FBM").mass_kg == pytest.approx(551.0)

    with monkeypatch.context() as profile:
        profile.setenv(user_dirs.ENV_HOME, str(tmp_path / "second-profile"))
        assert observables.load_car_info_bin_for("FBM") is None
        write_profile_bin("FBM_CAR_info.bin", build_car_info_bin(short_name="FBM", mass_kg=560.0))
        assert observables.car_spec_for("FBM").mass_kg == pytest.approx(560.0)

    assert observables.car_spec_for("FBM").mass_kg == pytest.approx(551.0)
