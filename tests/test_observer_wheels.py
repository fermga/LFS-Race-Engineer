"""Observer lap summaries from the real capture callbacks, without files or sockets."""

from __future__ import annotations

import io
from dataclasses import replace

import pytest

from lfs_telemetry.capture import CaptureOptions, CaptureSession, StatusReporter
from lfs_telemetry.telemetry.protocol.packets import InSimTakeOverCar
from tests._capture_sim import Drive, is_pit, new_context
from tests._fake_insim import is_npl, is_sta


def _drive():
    # 20 samples per lap, with the first two samples before the line.
    return Drive(ctx=new_context(), step_m=50, dt_ms=1000)


def _snapshots(tmp_path, drive, *rows):
    session = CaptureSession(
        CaptureOptions(output=tmp_path / "unused.csv", no_csv=True, wait_on_track=True),
        status=StatusReporter(io.StringIO()),
    )
    snapshots = []
    for i, sample in enumerate(drive.arrivals()):
        now = sample.time_ms / 1000
        session.handle_sample(sample, now=now)
        if i in rows:
            snapshots.append(
                session.live_feed.snapshot(
                    sample, drive.ctx, armed=True, samples_count=i + 1, now=now
                )
            )
    return snapshots


def _wheel(drive, i, corner, **values):
    wheels = drive.samples[i].outsim2.wheels
    j = ("RL", "RR", "FL", "FR").index(corner)
    wheels[j] = replace(wheels[j], **values)


def test_full_rate_event_starts_and_temperatures_at_the_crossing(tmp_path):
    drive = _drive().run(2200)
    start, first, second = drive.crossings
    for i in [0, 4, 5, 6, 9]:
        _wheel(drive, i, "FL", slip_fraction_byte=255, slip_ratio=-0.9)
    for i in [first - 1, first, first + 1]:
        _wheel(drive, i, "RR", slip_fraction_byte=255, slip_ratio=0.8, tan_slip_angle=0.9)
    _wheel(drive, first, "FR", slip_fraction_byte=255, slip_ratio=-0.9)
    _wheel(drive, first, "FL", air_temp_c=81)
    _wheel(drive, second, "FL", air_temp_c=79)
    _wheel(drive, second, "RL", air_temp_c=65)

    partial, mid, one, two = _snapshots(tmp_path, drive, start, 5, first, second)
    assert partial["last_lap_tyres"] is mid["last_lap_tyres"] is None
    a, b = one["last_lap_tyres"], two["last_lap_tyres"]
    assert a["FL"] == {"lock": 2, "spin": 0, "slide": 0, "temp_c": 81, "delta_c": None}
    assert a["FR"]["lock"] == 0 and b["FR"]["lock"] == 1
    assert a["RR"]["spin"] == a["RR"]["slide"] == 1
    assert b["RR"]["spin"] == b["RR"]["slide"] == 0
    assert b["FL"]["temp_c"] == 79 and b["FL"]["delta_c"] == -2
    assert b["RL"]["delta_c"] == 4 and b["FR"]["delta_c"] == 0


def test_missing_wheel_data_never_implies_a_clean_lap_or_a_zero_temperature(tmp_path):
    drive = _drive().run(3200)
    _, first, second, third = drive.crossings
    drive.samples[first].outsim2.wheels = None
    one, two, three = _snapshots(tmp_path, drive, first, second, third)
    assert one["last_lap_tyres"]["FL"]["temp_c"] is None
    assert one["last_lap_tyres"]["FL"]["lock"] == 0
    row = two["last_lap_tyres"]["FL"]
    assert row["lock"] is row["spin"] is row["slide"] is row["delta_c"] is None
    assert row["temp_c"] == 63
    assert three["last_lap_tyres"]["FL"]["delta_c"] == 0


def test_pace_waits_for_official_times_and_fuel_uses_the_existing_tracker(tmp_path):
    drive = _drive().run(1100).wait(1).run(1000).wait(2).run(1000).wait(3).run(1200)
    _, first, second, third, fourth = drive.crossings
    for i, sample in enumerate(drive.samples):
        sample.outgauge.fuel = 0.6 - i * 0.001
    one, two, pending, three, four = _snapshots(
        tmp_path, drive, first + 2, second + 2, third, third + 2, fourth + 2
    )
    assert one["pace_3_ms"] is two["pace_3_ms"] is pending["pace_3_ms"] is None
    assert three["pace_3_ms"] == 21_000
    assert four["pace_3_ms"] == 22_000
    assert three["fuel_burn_pct_per_lap"] == pytest.approx(2.1, abs=1e-3)


def test_missing_lap_time_breaks_only_the_pace_series(tmp_path):
    drive = _drive().run(3400).run(1000, lap_packet=False).run(3200)
    _, _, _, third, fourth, _, sixth, seventh = drive.crossings
    before, missing, recovering, ready = _snapshots(
        tmp_path, drive, third + 2, fourth + 15, sixth + 2, seventh + 2
    )
    assert before["pace_3_ms"] == ready["pace_3_ms"] == 20_000
    assert missing["pace_3_ms"] is recovering["pace_3_ms"] is None
    assert missing["last_lap_tyres"]["FL"]["delta_c"] == 0


def test_without_wheels_or_dashboard_only_the_available_signals_are_published(tmp_path):
    drive = _drive().run(3400)
    for i, sample in enumerate(drive.samples):
        sample.outgauge.fuel = 0.6 - i * 0.001
        sample.outsim2.wheels = None
    drive.samples[-1].outgauge = None
    with_fuel, without = _snapshots(tmp_path, drive, len(drive.samples) - 2, len(drive.samples) - 1)
    assert with_fuel["fuel_burn_pct_per_lap"] == 2.0
    assert without["fuel_burn_pct_per_lap"] is without["last_lap_tyres"] is None
    assert without["pace_3_ms"] == 20_000


@pytest.mark.parametrize("reason", ["driver", "handover", "restart", "gap", "lane", "stop"])
def test_discontinuities_break_the_pace_and_temperature_series(tmp_path, reason):
    drive = _drive().run(3400)
    cut = len(drive.samples)
    if reason == "driver":
        drive.packets(is_npl(2), is_sta(view_plid=2))
        drive.plid = 2
    elif reason == "handover":
        drive.do(lambda: drive.ctx.update(InSimTakeOverCar(1, 0, 3)))
    elif reason == "restart":
        drive.restart()
    elif reason == "gap":
        drive.teleport(600)
    elif reason == "lane":
        drive.do(lambda: drive.ctx.pit_lane.update({1: 1})).run(100)
        drive.do(lambda: drive.ctx.pit_lane.update({1: 0}))
    else:
        drive.packets(is_pit(1))
    drive.run(2200)
    before, during, after = _snapshots(tmp_path, drive, cut - 1, cut, drive.crossings[5])
    assert before["pace_3_ms"] == 20_000
    assert before["last_lap_tyres"]["FL"]["delta_c"] == 0
    assert during["pace_3_ms"] is during["last_lap_tyres"] is None
    assert after["pace_3_ms"] is None
    assert after["last_lap_tyres"]["FL"]["delta_c"] is None
