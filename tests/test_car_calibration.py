"""Tests for the per-car auto-calibration store (no LFS required)."""

from __future__ import annotations

import json
import logging
import struct
from pathlib import Path

import pytest

from lfs_telemetry import user_dirs
from lfs_telemetry.telemetry.car_calibration import (
    STORE_VERSION,
    CarCalibration,
    CarSpecStore,
    CarStoreUnreadableError,
    RestCalibrator,
    default_store_path,
    read_cars_file,
)
from lfs_telemetry.telemetry.constants import GRAVITY
from lfs_telemetry.telemetry.live import TelemetrySample, _outsim2_to_basic
from lfs_telemetry.telemetry.observables import car_spec_for
from lfs_telemetry.telemetry.protocol.packets import OSO_ALL, OutGaugePacket, OutSimPack2


def _build_outsim2(
    time_ms: int,
    *,
    loads_n: tuple[float, float, float, float],  # native LFS order: RL,RR,FL,FR
    ax: float = 0.0,
    ay: float = 0.0,
    touching: int = 1,
) -> bytes:
    parts: list[bytes] = []
    parts.append(b"LFST")
    parts.append(struct.pack("<i", 1))
    parts.append(struct.pack("<I", time_ms))
    # MAIN: 12 floats + 3 ints. Layout: ang_vel(3), heading,pitch,roll,
    # accel(3), vel(3), pos_xyz_int(3). Index of accel: floats 6,7,8.
    parts.append(
        struct.pack(
            "<12f3i",
            0.0,
            0.0,
            0.0,  # ang_vel
            0.0,
            0.0,
            0.0,  # heading,pitch,roll
            ax,
            ay,
            GRAVITY,  # accel
            0.0,
            0.0,
            0.0,  # velocity
            0,
            0,
            0,
        )
    )
    parts.append(struct.pack("<5f", 0.0, 0.0, 0.0, 0.0, 0.0))  # INPUTS
    parts.append(struct.pack("<4B2f", 0, 0, 0, 0, 800.0, 250.0))  # DRIVE
    parts.append(struct.pack("<2f", 0.0, 0.0))  # DISTANCE
    for load in loads_n:  # WHEELS x4
        parts.append(
            struct.pack(
                "<7f4B2f",
                0.0,
                0.0,
                0.0,
                0.0,
                float(load),
                0.0,
                0.0,
                20,
                0,
                touching,
                0,
                0.0,
                0.0,
            )
        )
    parts.append(struct.pack("<2f", 0.0, 0.0))  # EXTRA_1
    return b"".join(parts)


def _make_rest_sample(
    time_ms: int,
    *,
    car: str = "FBM",
    loads_n: tuple[float, float, float, float] = (1500.0, 1500.0, 1200.0, 1200.0),
    speed_ms: float = 0.0,
    throttle: float = 0.0,
    brake: float = 0.0,
) -> TelemetrySample:
    raw = _build_outsim2(time_ms, loads_n=loads_n)
    pkt2 = OutSimPack2.parse(raw, OSO_ALL)
    basic = _outsim2_to_basic(pkt2)
    assert basic is not None
    og = OutGaugePacket(
        time_ms=time_ms,
        car=car,
        flags=0,
        gear=1,
        player_id=0,
        speed_ms=speed_ms,
        rpm=1500.0,
        turbo_bar=0.0,
        eng_temp_c=80.0,
        fuel=0.5,
        oil_pressure_bar=3.0,
        oil_temp_c=80.0,
        dash_lights=0,
        show_lights=0,
        throttle=throttle,
        brake=brake,
        clutch=1.0,
        display1="",
        display2="",
        packet_id=0,
    )
    return TelemetrySample(
        time_ms=time_ms, outsim=basic, outgauge=og, outsim2=pkt2, race_context=None
    )


def test_calibrator_emits_after_window_at_rest() -> None:
    cal = RestCalibrator(window=100)
    # Native LFS order: RL,RR,FL,FR  →  rear=1500 each, front=1200 each.
    loads = (1500.0, 1500.0, 1200.0, 1200.0)
    result = None
    for i in range(120):
        s = _make_rest_sample(i * 10, loads_n=loads)
        result = cal.feed(s)
        if result is not None:
            break
    assert result is not None
    assert result.car_id == "FBM"
    total = sum(loads)  # 5400 N
    assert result.sum_load_n == pytest.approx(total, rel=1e-6)
    assert result.mass_kg == pytest.approx(total / GRAVITY, rel=1e-6)
    # front fraction = (FL+FR)/total = 2400/5400
    assert result.weight_dist_front == pytest.approx(2400.0 / 5400.0, rel=1e-6)


def test_calibrator_does_not_emit_when_moving() -> None:
    cal = RestCalibrator(window=50)
    for i in range(80):
        s = _make_rest_sample(i * 10, speed_ms=5.0)
        assert cal.feed(s) is None


def test_calibrator_does_not_emit_when_throttled() -> None:
    cal = RestCalibrator(window=50)
    for i in range(80):
        s = _make_rest_sample(i * 10, throttle=0.5)
        assert cal.feed(s) is None


def test_store_roundtrip_persists_calibration(tmp_path: Path) -> None:
    p = tmp_path / "cars.json"
    store = CarSpecStore(p)
    cal = CarCalibration(
        car_id="MOD1",
        mass_kg=720.5,
        weight_dist_front=0.48,
        sample_count=100,
        sum_load_n=720.5 * GRAVITY,
        front_fraction=0.48,
        left_fraction=0.501,
    )
    store.put(cal)
    store.save()
    assert p.exists()

    store2 = CarSpecStore(p)
    got = store2.get("MOD1")
    assert got is not None
    assert got.mass_kg == pytest.approx(720.5)
    assert got.weight_dist_front == pytest.approx(0.48)


def test_spec_for_uses_calibration_over_defaults(tmp_path: Path) -> None:
    p = tmp_path / "cars.json"
    store = CarSpecStore(p)
    cal = CarCalibration(
        car_id="FBM",
        mass_kg=999.0,
        weight_dist_front=0.5,
        sample_count=100,
        sum_load_n=999.0 * GRAVITY,
        front_fraction=0.5,
        left_fraction=0.5,
    )
    store.put(cal)
    spec = store.spec_for("FBM")
    assert spec.mass_kg == pytest.approx(999.0)
    assert spec.weight_dist_front == pytest.approx(0.5)
    # Geometry comes from bundled FBM defaults
    assert spec.wheelbase_m == pytest.approx(2.59)


def test_spec_for_unknown_mod_uses_generic_geometry(tmp_path: Path) -> None:
    p = tmp_path / "cars.json"
    store = CarSpecStore(p)
    cal = CarCalibration(
        car_id="X1ABCD",
        mass_kg=820.0,
        weight_dist_front=0.55,
        sample_count=100,
        sum_load_n=820.0 * GRAVITY,
        front_fraction=0.55,
        left_fraction=0.5,
    )
    store.put(cal)
    spec = store.spec_for("X1ABCD")
    assert spec.mass_kg == pytest.approx(820.0)
    assert spec.weight_dist_front == pytest.approx(0.55)
    # Generic fallback geometry (Formula-class)
    assert spec.driven == "RWD"
    assert spec.wheelbase_m > 0


# ---------------------------------------------------------------------------
# The store is the user's cars.json (ERR-28, ERR-55)
# ---------------------------------------------------------------------------


def _cal(car: str, mass_kg: float = 720.5, front: float = 0.48, **extra) -> CarCalibration:
    return CarCalibration(
        car_id=car,
        mass_kg=mass_kg,
        weight_dist_front=front,
        sample_count=100,
        sum_load_n=mass_kg * GRAVITY,
        front_fraction=front,
        left_fraction=0.501,
        **extra,
    )


def test_the_store_is_cars_json_in_the_user_data_folder(monkeypatch) -> None:
    monkeypatch.setenv("LFS_TELEMETRY_CAR_STORE", "C:/elsewhere/cars.json")  # no longer read
    assert default_store_path() == user_dirs.cars_json_path()
    assert CarSpecStore().path == user_dirs.data_dir() / "cars.json"


def test_saving_a_calibration_touches_nothing_else_in_the_file(tmp_path: Path) -> None:
    """The file is the user's: hand-written values, comments and other cars stay."""
    path = tmp_path / "cars.json"
    written_by_hand = {
        "_comment": "my cars",
        "cars": {
            "xfg": {"mu_lat": 1.02, "_note": "road supers"},
            "FBM": {
                "mass_kg": 548.0,
                "calibration": {"mass_kg": 551.0, "weight_dist_front": 0.45, "sample_count": 100},
            },
            "_LX4": {"mass_kg": 1.0},
        },
        "extra": [1, 2, 3],
    }
    path.write_text(json.dumps(written_by_hand), encoding="utf-8")

    store = CarSpecStore(path)
    store.put(_cal("XFG", mass_kg=1031.5, front=0.604))
    store.save()

    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["version"] == STORE_VERSION
    assert saved["_comment"] == "my cars"
    assert saved["extra"] == [1, 2, 3]
    assert list(saved["cars"]) == ["xfg", "FBM", "_LX4"], "no second XFG entry in another case"
    assert saved["cars"]["FBM"] == written_by_hand["cars"]["FBM"]
    assert saved["cars"]["_LX4"] == {"mass_kg": 1.0}
    xfg = saved["cars"]["xfg"]
    assert xfg["mu_lat"] == 1.02
    assert xfg["_note"] == "road supers"
    assert xfg["calibration"] == {
        "mass_kg": 1031.5,
        "weight_dist_front": 0.604,
        "left_fraction": 0.501,
        "sample_count": 100,
        "sum_load_n": round(1031.5 * GRAVITY, 2),
        "front_fraction": 0.604,
    }
    assert not list(tmp_path.glob("*.tmp"))

    again = CarSpecStore(path)
    assert again.get("xfg").mass_kg == pytest.approx(1031.5)
    assert again.get("FBM").mass_kg == pytest.approx(551.0)
    assert again.user_cars() == {"XFG": {"mu_lat": 1.02}, "FBM": {"mass_kg": 548.0}}
    spec = again.spec_for("XFG")
    assert spec.mass_kg == pytest.approx(1031.5), "measured"
    assert spec.mu_lat == 1.02, "typed by the user"
    assert spec.wheelbase_m == pytest.approx(2.43), "stock"
    assert again.spec_for("FBM").mass_kg == pytest.approx(551.0), "calibration over the typed 548"


def test_what_the_user_changed_while_calibrating_is_kept(tmp_path: Path) -> None:
    path = tmp_path / "cars.json"
    path.write_text(json.dumps({"cars": {"XFG": {"mu_lat": 1.0}}}), encoding="utf-8")
    store = CarSpecStore(path)
    store.load()

    # The user edits the file while the car is being parked.
    path.write_text(
        json.dumps({"cars": {"XFG": {"mu_lat": 1.08}, "LX6": {"mass_kg": 615.0}}}),
        encoding="utf-8",
    )
    store.put(_cal("XFG", mass_kg=1030.0, front=0.6))
    store.save()

    saved = json.loads(path.read_text(encoding="utf-8"))["cars"]
    assert saved["XFG"]["mu_lat"] == 1.08
    assert saved["LX6"] == {"mass_kg": 615.0}
    assert saved["XFG"]["calibration"]["mass_kg"] == 1030.0


@pytest.mark.parametrize(
    "content",
    [
        b'{"version": 2, "cars": {"XFG": {"mu_lat": 1.02},}}',  # a trailing comma
        '{"cars": {"XFG": {"mu_lat": 1.02}}}'.encode("utf-16"),
        b"\x89PNG\r\n\x1a\n\x00\x00",
        b"[]",
        b'{"cars": []}',
    ],
    ids=["bad json", "utf-16", "binary", "a list", "cars is a list"],
)
def test_an_unreadable_file_is_never_overwritten(tmp_path: Path, content: bytes, caplog) -> None:
    """It used to be replaced by a file holding only the car just calibrated."""
    path = tmp_path / "cars.json"
    path.write_bytes(content)

    with caplog.at_level(logging.WARNING):
        store = CarSpecStore(path)
        assert store.error is not None
        assert store.all() == {}
        store.put(_cal("FBM"))
        with pytest.raises(CarStoreUnreadableError) as raised:
            store.save()

    assert path.read_bytes() == content, "the user's file is exactly as it was"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["cars.json"], "nothing written beside it"
    assert raised.value.path == path
    assert "left untouched" in str(raised.value)
    assert str(path) in caplog.text
    # The measurement is not lost: once the file is repaired it can be saved.
    path.write_text("{}", encoding="utf-8")
    store.save()
    assert CarSpecStore(path).get("FBM").mass_kg == pytest.approx(720.5)


def test_a_file_that_became_unreadable_after_loading_is_not_overwritten(tmp_path: Path) -> None:
    path = tmp_path / "cars.json"
    store = CarSpecStore(path)
    store.load()  # no file yet
    path.write_bytes(b"{ not json")

    store.put(_cal("FBM"))
    with pytest.raises(CarStoreUnreadableError):
        store.save()

    assert path.read_bytes() == b"{ not json"


def test_a_store_written_by_0_5_is_read_and_converted_on_save(tmp_path: Path) -> None:
    """``"version": 1``: one flat calibration record per car."""
    path = tmp_path / "cars.json"
    old = {
        "version": 1,
        "cars": {
            "FBM": {
                "car_id": "FBM",
                "mass_kg": 549.87,
                "weight_dist_front": 0.4466,
                "left_fraction": 0.5,
                "sample_count": 100,
                "sum_load_n": 5392.38,
                "front_fraction": 0.4466,
                "mu_lat": 1.52,
            }
        },
    }
    path.write_text(json.dumps(old), encoding="utf-8")

    store = CarSpecStore(path)
    fbm = store.get("FBM")
    assert fbm.mass_kg == pytest.approx(549.87)
    assert fbm.mu_lat == pytest.approx(1.52)
    assert store.user_cars() == {}, "a measured mass is not a hand-written one"
    spec = store.spec_for("FBM")
    assert spec.mass_kg == pytest.approx(549.87)
    assert spec.mu_lat == pytest.approx(1.52)
    assert spec.wheelbase_m == pytest.approx(2.59)

    store.put(_cal("XFG", mass_kg=1030.0, front=0.6))
    store.save()

    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["version"] == STORE_VERSION
    assert saved["cars"]["FBM"] == {
        "calibration": {k: v for k, v in old["cars"]["FBM"].items() if k != "car_id"}
    }
    assert saved["cars"]["XFG"]["calibration"]["mass_kg"] == 1030.0
    assert CarSpecStore(path).get("FBM").mass_kg == pytest.approx(549.87)


def test_a_0_5_store_the_user_went_on_editing_by_hand(tmp_path: Path) -> None:
    """The migrated file is the one the docs tell the user to edit."""
    path = tmp_path / "cars.json"
    record = {
        "car_id": "FBM",
        "mass_kg": 549.87,
        "weight_dist_front": 0.4466,
        "left_fraction": 0.5,
        "sample_count": 100,
        "sum_load_n": 5392.38,
        "front_fraction": 0.4466,
    }
    by_hand = {
        "version": 1,
        "cars": {
            "FBM": {**record, "wheelbase_m": 2.61},  # a value added to the old record
            "XFG": {"mu_lat": 1.02},  # an entry written as the docs say
        },
    }
    path.write_text(json.dumps(by_hand), encoding="utf-8")

    cars = read_cars_file(path)

    assert cars.problems == ()
    assert cars.user == {"FBM": {"wheelbase_m": 2.61}, "XFG": {"mu_lat": 1.02}}
    assert sorted(cars.calibrations) == ["FBM"]
    store = CarSpecStore(path)
    assert store.spec_for("XFG").mu_lat == 1.02
    fbm = store.spec_for("FBM")
    assert (fbm.mass_kg, fbm.wheelbase_m) == pytest.approx((549.87, 2.61))

    store.put(_cal("LX4", mass_kg=585.0, front=0.43))
    store.save()

    saved = json.loads(path.read_text(encoding="utf-8"))["cars"]
    assert saved["XFG"] == {"mu_lat": 1.02}
    assert saved["FBM"] == {
        "wheelbase_m": 2.61,
        "calibration": {k: v for k, v in record.items() if k != "car_id"},
    }
    again = read_cars_file(path)
    assert again.user == cars.user
    assert again.calibrations["FBM"].mass_kg == pytest.approx(549.87)


def test_a_new_rest_measurement_keeps_the_grip_measured_before(tmp_path: Path) -> None:
    path = tmp_path / "cars.json"
    store = CarSpecStore(path)
    store.put(_cal("FBM", mass_kg=548.0, front=0.45, mu_lat=1.55, mu_long=1.3, mu_lat_aero_k=1e-5))
    store.save()

    store = CarSpecStore(path)
    store.put(_cal("FBM", mass_kg=556.0, front=0.44))  # more fuel on board
    store.save()

    fbm = CarSpecStore(path).get("FBM")
    assert fbm.mass_kg == pytest.approx(556.0)
    assert fbm.weight_dist_front == pytest.approx(0.44)
    assert (fbm.mu_lat, fbm.mu_long, fbm.mu_lat_aero_k) == pytest.approx((1.55, 1.3, 1e-5))


def test_a_grip_estimate_alone_does_not_invent_a_mass(tmp_path: Path) -> None:
    store = CarSpecStore(tmp_path / "cars.json")
    grip_only = CarCalibration(
        car_id="FBM",
        mass_kg=0.0,
        weight_dist_front=0.5,
        sample_count=0,
        sum_load_n=0.0,
        front_fraction=0.5,
        left_fraction=0.5,
        mu_lat=1.6,
    )
    store.put(grip_only)

    spec = store.spec_for("FBM")

    assert grip_only.spec_fields() == {"mu_lat": 1.6}
    assert spec.mu_lat == 1.6
    assert spec.mass_kg == car_spec_for("FBM").mass_kg, "the stock mass"
    assert spec.weight_dist_front == pytest.approx(0.447)


def test_a_broken_calibration_block_costs_only_that_block(tmp_path: Path, caplog) -> None:
    path = tmp_path / "cars.json"
    measured = {"weight_dist_front": 0.47, "sample_count": 100}
    path.write_text(
        json.dumps(
            {
                "cars": {
                    "XFG": {"mu_lat": 1.02, "calibration": "yesterday"},
                    "FBM": {"calibration": {"mass_kg": "heavy", "weight_dist_front": 0.45}},
                    "RAC": {"calibration": {"mass_kg": 870.0, "sample_count": 100}},
                    "LX4": {"calibration": {**measured, "mass_kg": 12.0}},
                    "LX6": {"calibration": {**measured, "mass_kg": 612.0}},
                }
            }
        ),
        encoding="utf-8",
    )

    with caplog.at_level(logging.WARNING):
        cars = read_cars_file(path)

    assert cars.error is None
    assert cars.user == {"XFG": {"mu_lat": 1.02}}
    assert sorted(cars.calibrations) == ["LX4", "LX6"]
    assert cars.calibrations["LX4"].spec_fields() == {}, "12 kg is no car: nothing of it is used"
    assert cars.calibrations["LX6"].spec_fields() == {"mass_kg": 612.0, "weight_dist_front": 0.47}
    for car in ("XFG", "FBM", "RAC", "LX4"):
        assert f"'{car}'" in caplog.text
    assert "'LX6'" not in caplog.text


def test_an_entry_that_is_not_an_object_is_not_replaced(tmp_path: Path) -> None:
    path = tmp_path / "cars.json"
    content = json.dumps({"cars": {"FBM": "to do: weigh it", "XFG": {"mu_lat": 1.02}}})
    path.write_text(content, encoding="utf-8")

    store = CarSpecStore(path)
    assert store.error is None, "the rest of the file is usable"
    assert store.spec_for("XFG").mu_lat == 1.02
    store.put(_cal("FBM"))
    with pytest.raises(CarStoreUnreadableError, match="FBM"):
        store.save()
    assert path.read_text(encoding="utf-8") == content

    # Another car can still be saved, and the odd entry survives it.
    other = CarSpecStore(path)
    other.put(_cal("XFG", mass_kg=1030.0, front=0.6))
    other.save()
    saved = json.loads(path.read_text(encoding="utf-8"))["cars"]
    assert saved["FBM"] == "to do: weigh it"
    assert saved["XFG"]["calibration"]["mass_kg"] == 1030.0
