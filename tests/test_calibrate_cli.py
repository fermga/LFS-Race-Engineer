"""``lfs-telemetry calibrate``: what it writes is what the analysis reads (ERR-28)."""

from __future__ import annotations

import json

import pytest

from lfs_telemetry import user_dirs
from lfs_telemetry.cli import calibrate as calibrate_cli
from lfs_telemetry.cli import main
from lfs_telemetry.telemetry.constants import GRAVITY
from lfs_telemetry.telemetry.observables import car_spec_for
from tests.car_data_builders import write_cars_json
from tests.test_car_calibration import _make_rest_sample


class _ParkedCar:
    """Stands in for ``LiveTelemetry``: a car at rest on the track."""

    instances = 0

    def __init__(self, *args, car: str = "FBM", **kwargs) -> None:
        type(self).instances += 1
        self._car = car

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc) -> bool:
        return False

    async def samples(self):
        # Native wheel order RL, RR, FL, FR: 5400 N in all, 2400 N in front.
        for i in range(300):
            yield _make_rest_sample(i * 10, car=self._car, loads_n=(1500.0, 1500.0, 1200.0, 1200.0))


@pytest.fixture
def parked_car(monkeypatch):
    _ParkedCar.instances = 0
    monkeypatch.setattr(calibrate_cli, "LiveTelemetry", _ParkedCar)
    return _ParkedCar


def test_calibrate_writes_the_users_cars_json_and_the_analysis_uses_it(parked_car, capsys):
    stock = car_spec_for("FBM")

    assert main(["calibrate"]) == 0

    path = user_dirs.cars_json_path()
    out = capsys.readouterr().out
    assert f"-> {path}" in out
    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["cars"]["FBM"]["calibration"]["mass_kg"] == pytest.approx(
        5400.0 / GRAVITY, abs=0.01
    )
    spec = car_spec_for("FBM")
    assert spec.mass_kg == pytest.approx(5400.0 / GRAVITY, abs=0.01)
    assert spec.weight_dist_front == pytest.approx(2400.0 / 5400.0, abs=1e-4)
    assert spec.wheelbase_m == stock.wheelbase_m
    assert spec.mu_lat == stock.mu_lat


def test_calibrate_keeps_what_the_user_wrote(parked_car):
    write_cars_json(
        {"_comment": "mine", "cars": {"FBM": {"mu_lat": 1.61}, "XFG": {"mu_lat": 1.02}}}
    )

    assert main(["calibrate"]) == 0

    saved = json.loads(user_dirs.cars_json_path().read_text(encoding="utf-8"))
    assert saved["_comment"] == "mine"
    assert saved["cars"]["XFG"] == {"mu_lat": 1.02}
    assert saved["cars"]["FBM"]["mu_lat"] == 1.61
    assert "calibration" in saved["cars"]["FBM"]
    assert car_spec_for("FBM").mu_lat == 1.61


def test_calibrate_refuses_an_unreadable_file_before_asking_to_park(parked_car, capsys):
    path = user_dirs.cars_json_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    broken = b'{"cars": {"XFG": {"mu_lat": 1.02},}}'
    path.write_bytes(broken)

    assert main(["calibrate"]) == 1

    err = capsys.readouterr().err
    assert str(path) in err
    assert "left exactly as it is" in err
    assert parked_car.instances == 0, "LFS was not even contacted"
    assert path.read_bytes() == broken


def test_calibrate_with_another_store(parked_car, tmp_path):
    store = tmp_path / "team" / "cars.json"

    assert main(["calibrate", "--store", str(store)]) == 0

    assert "FBM" in json.loads(store.read_text(encoding="utf-8"))["cars"]
    assert not user_dirs.cars_json_path().exists()


def test_show_lists_each_value_with_its_source(capsys):
    write_cars_json(
        {
            "cars": {
                "XFG": {
                    "mu_lat": 1.02,
                    "calibration": {
                        "mass_kg": 1031.5,
                        "weight_dist_front": 0.604,
                        "left_fraction": 0.501,
                        "sample_count": 100,
                    },
                },
                "A1B2C3": {"mass_kg": 720.0},
            }
        }
    )

    assert main(["calibrate", "--show"]) == 0

    out = capsys.readouterr().out
    assert str(user_dirs.cars_json_path()) in out
    assert "XFG    mass=1031.5 kg  front= 60.4%  left= 50.1%  (n=100)" in out
    assert "mass_kg = 1031.5  [calibration]" in out
    assert "weight_dist_front = 0.604  [calibration]" in out
    assert "mu_lat = 1.02  [user]" in out
    assert "wheelbase_m = 2.43  [stock]" in out
    assert "A1B2C3 (not calibrated)" in out
    assert "mass_kg = 720.0  [user]" in out
    assert "generic values: wheelbase_m" in out


def test_show_of_an_empty_and_of_an_unreadable_store(capsys):
    assert main(["calibrate", "--show"]) == 0
    assert "store is empty" in capsys.readouterr().out

    path = user_dirs.cars_json_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\xff\xfe\x00\x00")
    assert main(["calibrate", "--show"]) == 1
    assert "not UTF-8" in capsys.readouterr().err
