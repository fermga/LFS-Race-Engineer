"""One layered, per-field resolver for car data (ERR-28, and ERR-55 for ids).

``stock`` table -> ``CAR_info.bin`` of the LFS folder -> the user's
``cars.json`` -> calibration. Every test runs in its own empty user data
folder (``conftest.py``), so no layer is present unless the test adds it.
"""

from __future__ import annotations

import itertools
import json
import logging
import os

import pandas as pd
import pytest

from lfs_telemetry import lfs_paths, user_dirs
from lfs_telemetry.telemetry import LapTelemetry, observables
from lfs_telemetry.telemetry.car_calibration import CarCalibration, CarSpecStore, read_cars_file
from lfs_telemetry.telemetry.constants import GRAVITY
from lfs_telemetry.telemetry.observables import (
    CAR_DATA_LAYERS,
    LAYER_CALIBRATION,
    LAYER_CAR_INFO,
    LAYER_DEFAULT,
    LAYER_STOCK,
    LAYER_USER,
    CarSpec,
    car_info_folders,
    car_key,
    car_spec_for,
    load_car_info_bin_for,
    resolve_car_spec,
    user_car_info_bin_dir,
    validate_spec_fields,
)
from tests.car_data_builders import build_car_info_bin, make_lfs_folder, write_cars_json

# What each optional layer says in the combination tests.
BIN_FIELDS = {
    "mass_kg": 1050.0,
    "wheelbase_m": 2.42,
    "track_front_m": 1.44,
    "track_rear_m": 1.42,
    "cg_height_m": 0.47,
    "weight_dist_front": 0.59,
    "driven": "FWD",
}
USER_FIELDS = {"mass_kg": 1040.0, "mu_lat": 1.02, "cg_height_m": 0.52}
CALIBRATION_FIELDS = {"mass_kg": 1031.5, "weight_dist_front": 0.604}


def _calibration(car: str, mass_kg: float = 1031.5, front: float = 0.604) -> CarCalibration:
    return CarCalibration(
        car_id=car,
        mass_kg=mass_kg,
        weight_dist_front=front,
        sample_count=100,
        sum_load_n=mass_kg * GRAVITY,
        front_fraction=front,
        left_fraction=0.5,
    )


def _install_layers(car: str, layers: tuple[str, ...], tmp_path) -> None:
    if LAYER_CAR_INFO in layers:
        lfs = make_lfs_folder(tmp_path / "LFS")
        (lfs / "data" / f"{car}_CAR_info.bin").write_bytes(build_car_info_bin(short_name=car[:3]))
    entry: dict = {}
    if LAYER_USER in layers:
        entry.update(USER_FIELDS)
    if LAYER_CALIBRATION in layers:
        record = _calibration(car).to_dict()
        record.pop("car_id")
        entry["calibration"] = record
    if entry:
        write_cars_json({"version": 2, "cars": {car: entry}})


_OPTIONAL = (LAYER_CAR_INFO, LAYER_USER, LAYER_CALIBRATION)
_COMBINATIONS = [
    combo for r in range(len(_OPTIONAL) + 1) for combo in itertools.combinations(_OPTIONAL, r)
]


@pytest.mark.parametrize("car", ["XFG", "A1B2C3"], ids=["stock car", "mod"])
@pytest.mark.parametrize("layers", _COMBINATIONS, ids=lambda c: "+".join(c) or "none")
def test_every_combination_of_layers_is_merged_field_by_field(car, layers, tmp_path):
    """Each field comes from the last layer that has it; the rest stay put."""
    _install_layers(car, layers, tmp_path)
    by_layer = {
        LAYER_STOCK: observables._CAR_SPECS.get(car, {}),
        LAYER_CAR_INFO: BIN_FIELDS if LAYER_CAR_INFO in layers else {},
        LAYER_USER: USER_FIELDS if LAYER_USER in layers else {},
        LAYER_CALIBRATION: CALIBRATION_FIELDS if LAYER_CALIBRATION in layers else {},
    }
    defaults = CarSpec()

    resolved = resolve_car_spec(car)

    assert resolved.car == car
    for name in CarSpec.__dataclass_fields__:
        expected_source = LAYER_DEFAULT
        expected = getattr(defaults, name)
        for layer in CAR_DATA_LAYERS:
            if name in by_layer[layer]:
                expected_source, expected = layer, by_layer[layer][name]
        assert resolved.sources[name] == expected_source, name
        got = getattr(resolved.spec, name)
        if isinstance(expected, float):
            assert got == pytest.approx(expected, abs=1e-6), name
        else:
            assert got == expected, name
    assert car_spec_for(car) == resolved.spec
    assert resolved.known == (car == "XFG" or bool(layers))


def test_a_partial_entry_changes_only_what_it_says():
    """``{"mu_lat": 1.05}`` for an XFG used to give it the mass and RWD of a formula car."""
    stock = car_spec_for("XFG")
    write_cars_json({"cars": {"XFG": {"mu_lat": 1.05}}})

    spec = car_spec_for("XFG")

    assert spec.mu_lat == 1.05
    assert spec.mass_kg == stock.mass_kg
    assert spec.wheelbase_m == stock.wheelbase_m
    assert spec.driven == "FWD"
    assert spec.mu_long == stock.mu_long


def test_a_calibration_keeps_the_grip_and_the_aero_of_the_car():
    """A rest calibration used to reset mu to 1.40 / 1.20 and drop the aero term."""
    stock = car_spec_for("BF1")
    store = CarSpecStore()
    store.put(_calibration("BF1", mass_kg=612.0, front=0.455))
    store.save()

    spec = car_spec_for("BF1")

    assert spec.mass_kg == pytest.approx(612.0)
    assert spec.weight_dist_front == pytest.approx(0.455)
    assert spec.mu_lat == stock.mu_lat == 1.70
    assert spec.mu_lat_aero_k == stock.mu_lat_aero_k == 2.5e-4
    assert spec.wheelbase_m == stock.wheelbase_m


def test_a_saved_calibration_changes_the_car_of_a_lap(tmp_path):
    """Acceptance of ERR-28: `calibrate` has an effect on the analysis."""
    csv = tmp_path / "lap.csv"
    pd.DataFrame(
        {
            "time_ms": [0, 10, 20],
            "car": ["XFG"] * 3,
            "speed_ms": [30.0, 30.1, 30.2],
            "heading": [0.0, 0.0, 0.0],
            "accel_x": [0.0, 0.0, 0.0],
            "accel_y": [2.0, 2.0, 2.0],
        }
    ).to_csv(csv, index=False)
    before = LapTelemetry.from_csv(csv)
    transfer_before = before.enriched["transfer_long_n_theoretical"].iloc[0]

    store = CarSpecStore()
    store.put(_calibration("XFG", mass_kg=1033.0, front=0.601))
    store.save()
    after = LapTelemetry.from_csv(csv)

    assert before.car.mass_kg == observables._CAR_SPECS["XFG"]["mass_kg"]
    assert after.car.mass_kg == pytest.approx(1033.0)
    assert after.car.weight_dist_front == pytest.approx(0.601)
    # ... and the derived channels follow, through the lap cache.
    transfer_after = after.enriched["transfer_long_n_theoretical"].iloc[0]
    assert transfer_after == pytest.approx(transfer_before * 1033.0 / before.car.mass_kg)


# ---------------------------------------------------------------------------
# Exact keys, ids as text
# ---------------------------------------------------------------------------


def test_cars_are_matched_by_their_whole_id(tmp_path):
    """A mod whose id starts like a stock car is not that car."""
    lfs = make_lfs_folder(tmp_path / "LFS")
    (lfs / "data" / "BF1_CAR_info.bin").write_bytes(build_car_info_bin(short_name="BF1"))
    write_cars_json({"cars": {"XFG": {"mu_lat": 0.5}}})
    generic = CarSpec()

    assert car_spec_for("BF1").mu_lat == 1.70
    for other in ("BF1ABC", "BF12", "XFGX", "XF", "FZ5ABC"):
        resolved = resolve_car_spec(other)
        assert resolved.spec == generic, other
        assert not resolved.known, other


def test_car_ids_are_case_insensitive_text():
    write_cars_json({"cars": {"xfg": {"mu_lat": 1.11}, " a1b2c3 ": {"mass_kg": 777.0}}})

    assert car_spec_for("XFG").mu_lat == 1.11
    assert car_spec_for("xfg ").mu_lat == 1.11
    assert car_spec_for("A1B2C3").mass_kg == 777.0
    assert car_spec_for("a1b2c3").mass_kg == 777.0


@pytest.mark.parametrize("car", ["012345", "12e345", "0E1234", "000001"])
def test_a_car_id_that_looks_like_a_number_is_still_text(car):
    """ERR-55: mod ids are hex strings; ``012345`` is not 12345, ``12e345`` not infinity."""
    write_cars_json({"cars": {car: {"mass_kg": 812.0}}})
    store = CarSpecStore()
    store.put(_calibration(car, mass_kg=830.0, front=0.48))
    store.save()

    assert car_key(car) == car.upper()
    assert car_spec_for(car).mass_kg == pytest.approx(830.0)
    assert CarSpecStore().get(car).car_id == car.upper()
    saved = json.loads(user_dirs.cars_json_path().read_text(encoding="utf-8"))
    assert list(saved["cars"]) == [car], "the key is kept as written, as a string"
    # The number it looks like is another car, which nobody knows.
    for lookalike in (str(int(car)) if car.isdigit() else "INF", car.lstrip("0") or "0"):
        if lookalike.upper() != car.upper():
            assert not resolve_car_spec(lookalike).known


@pytest.mark.parametrize("car", [None, "", "   ", 12345, float("inf"), float("nan")])
def test_odd_ids_get_the_generic_car_without_raising(car):
    resolved = resolve_car_spec(car)
    assert resolved.spec == CarSpec()
    assert not resolved.known


# ---------------------------------------------------------------------------
# CAR_info.bin: where it is looked for
# ---------------------------------------------------------------------------


def test_in_portable_mode_the_machine_is_not_searched_for_lfs(tmp_path, monkeypatch):
    """With LFS_RACE_ENGINEER_HOME set (as in every test) only a chosen folder counts."""
    elsewhere = tmp_path / "LFS on this machine"
    (elsewhere / "data").mkdir(parents=True)
    (elsewhere / "data" / "XFG_CAR_info.bin").write_bytes(build_car_info_bin())
    asked: list[bool] = []
    monkeypatch.setattr(lfs_paths, "autodetect_lfs_dir", lambda: (asked.append(True), elsewhere)[1])
    observables.reload_car_registry()

    assert car_info_folders() == [user_car_info_bin_dir()]
    assert user_car_info_bin_dir() == user_dirs.data_dir() / "car_info"
    assert resolve_car_spec("XFG").sources["wheelbase_m"] == LAYER_STOCK
    assert asked == []


def test_the_lfs_folder_found_on_the_machine_is_used_when_none_was_chosen(tmp_path, monkeypatch):
    """Outside portable mode: the install LFS registered, or a usual location."""
    found = tmp_path / "LFS"
    (found / "data").mkdir(parents=True)
    (found / "data" / "XFG_CAR_info.bin").write_bytes(build_car_info_bin())
    # Not portable: the data folder is then the (redirected) per-user one.
    monkeypatch.delenv(user_dirs.ENV_HOME)
    monkeypatch.setattr(lfs_paths, "get_lfs_dir", lambda: None)
    monkeypatch.setattr(lfs_paths, "autodetect_lfs_dir", lambda: found)
    observables.reload_car_registry()
    try:
        assert car_info_folders()[:2] == [found / "data", found / "data" / "raf"]
        resolved = resolve_car_spec("XFG")
        assert resolved.sources["wheelbase_m"] == LAYER_CAR_INFO
        assert resolved.spec.mass_kg == pytest.approx(1050.0)
    finally:
        observables.reload_car_registry()


def test_a_chosen_lfs_folder_comes_before_the_one_found_on_the_machine(tmp_path, monkeypatch):
    chosen = make_lfs_folder(tmp_path / "chosen")
    monkeypatch.setattr(lfs_paths, "autodetect_lfs_dir", lambda: tmp_path / "found")

    assert car_info_folders()[:2] == [chosen / "data", chosen / "data" / "raf"]


@pytest.mark.parametrize(
    ("subfolder", "file_name"),
    [
        ("data", "XFG_CAR_info.bin"),
        ("data", "xfg_car_info.BIN"),
        ("data", "XFG_info.bin"),
        ("data", "CAR_info.bin"),  # the car's name is inside the file
        ("data/raf", "XFG_CAR_info.bin"),
    ],
)
def test_car_info_is_found_in_the_lfs_folder(tmp_path, subfolder, file_name):
    lfs = make_lfs_folder(tmp_path / "LFS")
    target = lfs / subfolder
    target.mkdir(parents=True, exist_ok=True)
    (target / file_name).write_bytes(build_car_info_bin(short_name="XFG"))

    assert car_info_folders()[:2] == [lfs / "data", lfs / "data" / "raf"]
    resolved = resolve_car_spec("XFG")

    assert resolved.sources["wheelbase_m"] == LAYER_CAR_INFO
    assert resolved.spec.wheelbase_m == pytest.approx(2.42)
    assert resolved.spec.cg_height_m == pytest.approx(0.47), "above the wheels, not sea level"
    assert resolved.sources["mu_lat"] == LAYER_STOCK, "the file knows nothing about grip"
    assert load_car_info_bin_for("xfg").mass_kg == pytest.approx(1050.0)
    assert load_car_info_bin_for("FBM") is None


def test_a_car_exported_without_its_driver_gets_the_driver_added(tmp_path):
    """The passengers byte says who was on board; CarSpec.mass_kg includes the driver."""
    lfs = make_lfs_folder(tmp_path / "LFS")
    (lfs / "data" / "XFG_CAR_info.bin").write_bytes(build_car_info_bin(mass_kg=959.0, passengers=0))
    (lfs / "data" / "FBM_CAR_info.bin").write_bytes(
        build_car_info_bin(short_name="FBM", mass_kg=551.0, passengers=1)
    )

    assert not load_car_info_bin_for("XFG").driver_on_board
    assert car_spec_for("XFG").mass_kg == pytest.approx(959.0 + observables.DRIVER_MASS_KG)
    assert load_car_info_bin_for("FBM").driver_on_board
    assert car_spec_for("FBM").mass_kg == pytest.approx(551.0)


def test_car_info_copy_in_the_data_folder_is_used_when_lfs_has_none(tmp_path):
    folder = user_car_info_bin_dir()
    folder.mkdir(parents=True)
    (folder / "FBM_CAR_info.bin").write_bytes(build_car_info_bin(short_name="FBM", mass_kg=551.0))

    assert car_spec_for("FBM").mass_kg == pytest.approx(551.0)

    # The export in the LFS folder is the car as it is now: it comes first.
    lfs = make_lfs_folder(tmp_path / "LFS")
    (lfs / "data" / "FBM_CAR_info.bin").write_bytes(
        build_car_info_bin(short_name="FBM", mass_kg=560.0)
    )
    assert car_spec_for("FBM").mass_kg == pytest.approx(560.0)


def test_an_export_made_while_running_is_picked_up(tmp_path):
    lfs = make_lfs_folder(tmp_path / "LFS")
    assert resolve_car_spec("XFG").sources["mass_kg"] == LAYER_STOCK

    target = lfs / "data" / "XFG_CAR_info.bin"
    target.write_bytes(build_car_info_bin(mass_kg=1050.0))
    assert car_spec_for("XFG").mass_kg == pytest.approx(1050.0)

    target.write_bytes(build_car_info_bin(mass_kg=1061.0))
    os.utime(target, ns=(target.stat().st_atime_ns, target.stat().st_mtime_ns + 5_000_000))
    assert car_spec_for("XFG").mass_kg == pytest.approx(1061.0)

    target.unlink()
    assert resolve_car_spec("XFG").sources["mass_kg"] == LAYER_STOCK


def test_a_broken_car_info_is_ignored_and_reported(tmp_path, caplog):
    lfs = make_lfs_folder(tmp_path / "LFS")
    (lfs / "data" / "XFG_CAR_info.bin").write_bytes(b"LFS_CI" + b"\x00" * 50)
    (lfs / "data" / "FBM_CAR_info.bin").write_bytes(build_car_info_bin(version=9))

    with caplog.at_level(logging.WARNING):
        resolved = resolve_car_spec("XFG")

    assert resolved.sources["mass_kg"] == LAYER_STOCK
    assert "XFG_CAR_info.bin" in caplog.text
    assert "FBM_CAR_info.bin" in caplog.text


def test_implausible_values_of_a_car_info_are_left_out(tmp_path, caplog):
    """A zero wheelbase or a 9 m centre of gravity must not reach the physics."""
    lfs = make_lfs_folder(tmp_path / "LFS")
    (lfs / "data" / "XFG_CAR_info.bin").write_bytes(
        build_car_info_bin(wheelbase_m=0.0, cg_local=(0.0, 0.3, 9.0))
    )

    with caplog.at_level(logging.WARNING):
        resolved = resolve_car_spec("XFG")

    assert resolved.sources["wheelbase_m"] == LAYER_STOCK
    assert resolved.sources["cg_height_m"] == LAYER_STOCK
    assert resolved.sources["mass_kg"] == LAYER_CAR_INFO
    assert "wheelbase_m" in caplog.text
    assert "cg_height_m" in caplog.text


def test_files_next_to_the_program_are_not_car_data(tmp_path, monkeypatch):
    """Neither ``config/cars.json`` nor ``assets/source/cars`` of the working
    directory (or of the install folder) are read any more."""
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "cars.json").write_text(
        json.dumps({"cars": {"XFG": {"mass_kg": 4321.0}}}), encoding="utf-8"
    )
    bins = tmp_path / "assets" / "source" / "cars"
    bins.mkdir(parents=True)
    (bins / "XFG_CAR_info.bin").write_bytes(build_car_info_bin(mass_kg=4321.0))
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("LFS_TELEMETRY_CARS_JSON", str(tmp_path / "config" / "cars.json"))
    monkeypatch.setenv("LFS_TELEMETRY_CAR_INFO_DIR", str(bins))
    observables.reload_car_registry()

    resolved = resolve_car_spec("XFG")

    assert resolved.spec.mass_kg != 4321.0
    assert set(resolved.sources.values()) <= {LAYER_STOCK, LAYER_DEFAULT}


# ---------------------------------------------------------------------------
# The user's cars.json
# ---------------------------------------------------------------------------


def test_values_out_of_range_are_refused_one_by_one(caplog):
    write_cars_json(
        {
            "cars": {
                "XFG": {
                    "mass_kg": 1.04,  # tonnes?
                    "wheelbase_m": "2.43",  # a string
                    "driven": "4x4",
                    "weight_dist_front": 61,  # percent
                    "mu_lat": float("nan"),
                    "cg_height_m": True,
                    "mu_long": 0.97,  # fine
                    "color": "red",
                    "_note": "ignored without a word",
                }
            }
        }
    )

    with caplog.at_level(logging.WARNING):
        resolved = resolve_car_spec("XFG")

    stock = observables._CAR_SPECS["XFG"]
    assert resolved.spec.mu_long == 0.97
    assert resolved.sources["mu_long"] == LAYER_USER
    for name in ("mass_kg", "wheelbase_m", "driven", "weight_dist_front", "mu_lat", "cg_height_m"):
        assert resolved.sources[name] == LAYER_STOCK, name
        assert getattr(resolved.spec, name) == stock[name], name
        assert name in caplog.text, name
    assert "color" in caplog.text
    assert "_note" not in caplog.text


def test_problems_are_logged_once_per_version_of_the_file(caplog):
    path = write_cars_json({"cars": {"XFG": {"mass_kg": -5}}})

    with caplog.at_level(logging.WARNING):
        for _ in range(5):
            car_spec_for("XFG")
    assert caplog.text.count("mass_kg") == 1

    caplog.clear()
    write_cars_json({"cars": {"XFG": {"mass_kg": -6, "mu_lat": 1.0}}}, path=path)
    with caplog.at_level(logging.WARNING):
        for _ in range(5):
            car_spec_for("XFG")
    assert caplog.text.count("mass_kg") == 1


def test_validate_spec_fields():
    fields, problems = validate_spec_fields(
        {"mass_kg": 900, "driven": "awd", "g": None, "steer_torque_ref_nm": 0.0, "other": 1}, "here"
    )
    assert fields == {"mass_kg": 900.0, "driven": "AWD"}
    assert len(problems) == 1
    assert problems[0].startswith("here: steer_torque_ref_nm=0.0")


def test_switched_off_entries_and_unknown_cars(caplog):
    write_cars_json(
        {
            "_comment": "anything",
            "cars": {"_XFG": {"mass_kg": 999.0}, "FBM": [1, 2, 3], "LX4": {"mu_lat": 1.2}},
        }
    )

    with caplog.at_level(logging.WARNING):
        assert car_spec_for("XFG").mass_kg == observables._CAR_SPECS["XFG"]["mass_kg"]
        assert car_spec_for("LX4").mu_lat == 1.2
        assert car_spec_for("FBM") == CarSpec(**observables._CAR_SPECS["FBM"])

    assert "'FBM'" in caplog.text and "not an object" in caplog.text


def test_byte_order_mark_is_tolerated():
    """Notepad saves "UTF-8 with BOM"; the entry used to vanish without a word."""
    path = write_cars_json({"cars": {"XFG": {"mu_lat": 1.07}}}, encoding="utf-8-sig")
    assert path.read_bytes().startswith(b"\xef\xbb\xbf")

    assert car_spec_for("XFG").mu_lat == 1.07


@pytest.mark.parametrize(
    "content",
    [
        b'{"cars": {"XFG": {"mu_lat": 1.07}',  # cut short
        '{"cars": {"XFG": {"mu_lat": 1.07}}}'.encode("utf-16"),
        b"\xff\xfe\x00garbage",
        b"[1, 2, 3]",
        b'{"cars": ["XFG"]}',
    ],
    ids=["truncated", "utf-16", "binary", "a list", "cars is a list"],
)
def test_an_unreadable_cars_json_does_not_stop_the_analysis(content, caplog):
    """It used to raise from every lap load (UnicodeDecodeError, AttributeError)."""
    path = user_dirs.cars_json_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)

    with caplog.at_level(logging.WARNING):
        specs = [car_spec_for("XFG") for _ in range(3)]

    assert specs[0] == CarSpec(**observables._CAR_SPECS["XFG"]), "the layers below still apply"
    assert read_cars_file().error is not None
    assert caplog.text.count(str(path)) == 1, "said once, not at every lap"
    assert "left untouched" in caplog.text
    assert path.read_bytes() == content


def test_an_empty_cars_json_is_just_empty():
    path = user_dirs.cars_json_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\n")

    assert read_cars_file().error is None
    assert car_spec_for("XFG") == CarSpec(**observables._CAR_SPECS["XFG"])


def test_car_data_resolves_without_qt(tmp_path):
    """The command line and the telemetry core run without PySide6.

    The saved LFS folder is a Studio setting: without Qt it is simply
    unknown, and the other layers still apply.
    """
    from tests.test_core_without_qt import _run_without_pyside

    write_cars_json({"cars": {"XFG": {"mu_lat": 1.03}}})
    user_dirs.settings_path().write_text("[lfs]\ninstall_dir=C:/LFS\n", encoding="utf-8")

    proc = _run_without_pyside(
        """
        from lfs_telemetry.telemetry.observables import resolve_car_spec
        resolved = resolve_car_spec("XFG")
        print(resolved.spec.mu_lat, resolved.sources["mu_lat"], resolved.sources["mass_kg"])
        """
    )

    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.split() == ["1.03", "user", "stock"]
