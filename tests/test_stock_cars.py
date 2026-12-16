"""The built-in car table and the files shipped about car data (CON-09)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from lfs_telemetry.telemetry import observables
from lfs_telemetry.telemetry.car_calibration import read_cars_file
from lfs_telemetry.telemetry.observables import (
    DRIVER_MASS_KG,
    LAYER_STOCK,
    STOCK_KERB_MASS_KG,
    CarSpec,
    car_spec_for,
    resolve_car_spec,
    validate_spec_fields,
)

REPO_ROOT = Path(__file__).resolve().parents[1]

# "Total Mass" (kg) and "Drivetrain" of each LFS car as published on its
# official page, https://www.lfs.net/cars/<CODE>, read on 2026-12-16. Kept
# here on purpose, apart from the table under test.
PUBLISHED = {
    "UF1": (600, "FWD"),
    "XFG": (942, "FWD"),
    "XRG": (1150, "RWD"),
    "LX4": (499, "RWD"),
    "LX6": (539, "RWD"),
    "RB4": (1210, "AWD"),
    "FXO": (1136, "FWD"),
    "XRT": (1223, "RWD"),
    "RAC": (800, "RWD"),
    "FZ5": (1380, "RWD"),
    "UFR": (600, "FWD"),
    "XFR": (840, "FWD"),
    "FXR": (1100, "AWD"),
    "XRR": (1100, "RWD"),
    "FZR": (1100, "RWD"),
    "MRT": (221, "RWD"),
    "FBM": (465, "RWD"),
    "FOX": (490, "RWD"),
    "FO8": (600, "RWD"),
    "BF1": (530, "RWD"),
}


def test_the_table_has_the_20_cars_of_lfs_and_nothing_else():
    assert sorted(observables._CAR_SPECS) == sorted(PUBLISHED)
    assert sorted(STOCK_KERB_MASS_KG) == sorted(PUBLISHED)
    assert not resolve_car_spec("FZ50").known, "FZ5 is the code; FZ50 is the name on the boot lid"


@pytest.mark.parametrize("car", sorted(PUBLISHED))
def test_stock_mass_is_the_published_mass_plus_the_driver(car):
    """XRG was 1100 kg in the table and weighs 1150 kg empty; RB4 1180 vs 1210."""
    published_kg, _drive = PUBLISHED[car]
    resolved = resolve_car_spec(car)

    assert resolved.sources["mass_kg"] == LAYER_STOCK
    assert resolved.spec.mass_kg >= published_kg, "a car with a driver is not lighter than empty"
    assert resolved.spec.mass_kg == pytest.approx(published_kg + DRIVER_MASS_KG)
    assert DRIVER_MASS_KG == 70.0


@pytest.mark.parametrize("car", sorted(PUBLISHED))
def test_stock_values_are_usable_and_the_drivetrain_is_the_published_one(car):
    _mass, drive = PUBLISHED[car]
    raw = observables._CAR_SPECS[car]

    fields, problems = validate_spec_fields(raw, car)

    assert problems == []
    assert fields == raw, "nothing in the table is out of the accepted ranges"
    assert car_spec_for(car).driven == drive
    assert set(raw) <= set(CarSpec.__dataclass_fields__)


def test_real_measurements_agree_with_the_rule():
    """The two real cars we have numbers for (see DRIVER_MASS_KG).

    LX4: the header of a real RAF lap says 583.62 kg "including driver".
    XFG: the wheel loads of a real capture with half a tank average
    1024.3 kg over a lap. Published mass + 70 kg + fuel in both cases, so
    the stock value is below the running mass by the fuel on board (12 to
    15 kg here) and no more.
    """
    for car, running_kg in (("LX4", 583.62), ("XFG", 1024.3)):
        fuel_kg = running_kg - car_spec_for(car).mass_kg
        assert 5.0 < fuel_kg < 25.0, car


# ---------------------------------------------------------------------------
# What ships next to the program
# ---------------------------------------------------------------------------


def test_no_car_data_file_is_shipped_as_if_it_were_read():
    """``config/cars.json`` looked user-editable but lived in the install folder."""
    assert not (REPO_ROOT / "src" / "lfs_telemetry" / "data" / "config" / "cars.json").exists()
    assert not (REPO_ROOT / "assets" / "source" / "cars").exists()


def test_the_shipped_example_is_a_valid_cars_json_with_everything_switched_off(tmp_path):
    example = REPO_ROOT / "src" / "lfs_telemetry" / "data" / "config" / "cars.example.json"
    document = json.loads(example.read_text(encoding="utf-8"))

    as_shipped = read_cars_file(example)
    assert as_shipped.error is None
    assert as_shipped.user == {} and as_shipped.calibrations == {}
    assert as_shipped.problems == ()
    assert set(document["_fields"]) <= set(CarSpec.__dataclass_fields__)

    # Switched on (the leading underscore removed) every entry is accepted whole.
    enabled = dict(document)
    enabled["cars"] = {name.lstrip("_"): entry for name, entry in document["cars"].items()}
    copy = tmp_path / "cars.json"
    copy.write_text(json.dumps(enabled), encoding="utf-8")
    switched_on = read_cars_file(copy)
    assert switched_on.problems == ()
    assert sorted(switched_on.user) == ["A1B2C3", "XFG"]
    assert switched_on.user["XFG"] == {"mu_lat": 1.02, "steer_torque_ref_nm": 160.0}
    assert switched_on.user["A1B2C3"] == {
        k: v for k, v in document["cars"]["_A1B2C3"].items() if not k.startswith("_")
    }
