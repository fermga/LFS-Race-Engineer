"""Observer fuel confirmation uses only the local driver's current car export."""

from __future__ import annotations

import json
import math

import pytest

from lfs_telemetry.app.observer_car import exported_fuel
from lfs_telemetry.telemetry import observables
from lfs_telemetry.telemetry.live_publisher import build_snapshot
from lfs_telemetry.telemetry.observer_feed import observer_state
from lfs_telemetry.telemetry.protocol import insim
from lfs_telemetry.telemetry.protocol.packets import ISS_GAME, ISS_REPLAY, PTYPE_AI, PTYPE_REMOTE
from tests._capture_sim import feed, new_context
from tests._fake_insim import is_mci, is_npl, is_sta
from tests.car_data_builders import build_car_info_bin, write_profile_bin


def _snapshot(car=b"XFG"):
    ctx = new_context(car=car)
    feed(ctx, is_mci(1))
    return build_snapshot(ctx, armed=True, samples_count=1)


def test_car_id_follows_live_local_ownership_and_never_uses_driver_names():
    ctx = new_context(car=b"XFG")
    feed(ctx, is_npl(2, cname=b"FBM", ptype=PTYPE_REMOTE), is_mci(1, 2))
    write_profile_bin("CAR_info.bin", build_car_info_bin(fuel_l=43.25))
    write_profile_bin("FBM_info.bin", build_car_info_bin(short_name="FBM", fuel_l=30))

    def check(car, litres=None, **options):
        snap = build_snapshot(ctx, armed=True, samples_count=1, **options)
        assert snap["view_car_id"] == car
        assert exported_fuel(snap) == (None if litres is None else (car, litres))

    check("XFG", 43.25)
    check(None, monotonic_ts=insim.time.monotonic() + 30.0)
    check(None, ended=True)
    feed(ctx, is_sta(view_plid=2))
    check(None)
    feed(ctx, is_npl(2, cname=b"FBM", ptype=PTYPE_AI))
    check(None)
    feed(ctx, is_sta(view_plid=1, flags=ISS_GAME | ISS_REPLAY))
    check(None)
    feed(ctx, is_sta(view_plid=1), is_npl(1, cname=b"", pname=b"FBM"))
    check(None)
    feed(ctx, is_npl(1, cname=b"FBM"))
    check("FBM", 30.0)
    ctx.mark_disconnected()
    check(None)


def test_car_id_and_unconfirmed_litres_stay_out_of_both_web_feeds():
    snap = _snapshot(b"\xfe\xf1\x56")
    write_profile_bin("56F1FE_info.bin", build_car_info_bin(short_name="MOD", fuel_l=54.5))
    assert exported_fuel(snap) == ("56f1fe", 54.5)
    for public in (True, False):
        state = observer_state(snap, public_only=public)
        assert (state["me"] is None) is public
        data = json.dumps(state)
        assert "56f1fe" not in data and "view_car_id" not in data
        assert "fuel_capacity_l" not in data


@pytest.mark.parametrize("mod", ["012345", "12e345", "bf1abc", "56f1fe"])
def test_mod_requires_full_hex_id_and_refreshes_when_export_changes(mod):
    packed = bytes.fromhex(mod)[::-1]
    snap = _snapshot(packed)
    assert snap["view_car_id"] == mod
    write_profile_bin("BF1_info.bin", build_car_info_bin(short_name="BF1"))
    write_profile_bin("CAR_info.bin", build_car_info_bin(short_name="MOD"))
    assert exported_fuel(snap) is None

    data = build_car_info_bin(short_name=packed.decode("latin-1"), fuel_l=54.5)
    path = write_profile_bin(f"{mod.upper()}_CAR_info.bin", data)
    assert exported_fuel(snap) == (mod, 54.5)
    assert exported_fuel(_snapshot(b"\x01\x02\x03")) is None
    path.write_bytes(b"truncated")
    assert exported_fuel(snap) is None
    path.write_bytes(build_car_info_bin(short_name="MOD", fuel_l=28))
    assert exported_fuel(snap) == (mod, 28.0)
    path.unlink()
    assert exported_fuel(snap) is None


@pytest.mark.parametrize("litres", [0.0, -30.0, math.nan, math.inf, -math.inf])
def test_invalid_fuel_values_are_unavailable(litres):
    write_profile_bin("XFG_info.bin", build_car_info_bin(fuel_l=litres))
    assert exported_fuel(_snapshot()) is None


@pytest.mark.parametrize(
    ("wire", "short"),
    [(b"XFG", "FBM"), (b"\xfe\xf1\x56", "XFG"), (b"\xfe\xf1\x56", "\xfe\xf1\x57")],
)
def test_rejects_a_filename_conflicting_with_the_car_in_the_export(wire, short):
    snap = _snapshot(wire)
    write_profile_bin(f"{snap['view_car_id']}_info.bin", build_car_info_bin(short_name=short))
    assert exported_fuel(snap) is None


def test_no_profile_lookup_for_missing_or_ambiguous_live_identity(monkeypatch):
    def unexpected(key):
        pytest.fail(f"unexpected profile lookup for {key!r}")

    monkeypatch.setattr(observables, "load_car_info_bin_for", unexpected)
    snap = _snapshot()
    row = snap["standings"][0]
    for fields in (
        {"view_local_driver": False},
        {"view_local_driver": 1},
        {"insim_connected": False},
        {"capture_ended": True},
        {"spectator_replay": True},
        {"standings": []},
        {"standings": [row, dict(row, plid=2)]},
        {"standings": [row, dict(row, view=False)]},
        {"standings": [dict(row, is_ai=True)]},
        {"standings": [dict(row, retired=True)]},
        {"standings": [dict(row, plid=True)]},
    ):
        assert exported_fuel(snap | fields) is None
    for invalid in (None, 123456, "XFG2", "000000", "CAR", "XFG/..", " 012345 ", "αβγ"):
        assert exported_fuel(dict(snap, view_car_id=invalid)) is None
    del snap["view_car_id"]
    assert exported_fuel(snap) is None
