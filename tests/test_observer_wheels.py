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


def test_short_wheel_events_survive_until_the_next_snapshot_even_across_the_line(tmp_path):
    drive = Drive(ctx=new_context(), step_m=0.5, dt_ms=10, start_m=997.5).run(15)
    (line,) = drive.crossings
    # These 10 ms events have already ended when the snapshot is published.
    for i in (line - 1, line + 1):
        _wheel(drive, i, "FL", slip_fraction_byte=255, slip_ratio=-0.9)
    _wheel(drive, line, "RR", slip_fraction_byte=255, slip_ratio=0.8, tan_slip_angle=0.9)
    _wheel(drive, line + 3, "RL", slip_fraction_byte=255, slip_ratio=0.0, tan_slip_angle=0.9)
    _wheel(drive, line + 7, "FR", slip_fraction_byte=255, slip_ratio=-0.9)
    first, second, quiet = _snapshots(tmp_path, drive, 9, 19, 29)

    def active(snapshot):
        return {
            (row["corner"], event)
            for row in snapshot["tyres"]
            for event in ("lock", "spin", "slide")
            if row[event] is True
        }

    assert active(first) == {("FL", "lock"), ("RR", "spin"), ("RR", "slide"), ("RL", "slide")}
    assert all(row["slip_frac"] < 0.2 for row in first["tyres"])
    assert active(second) == {("FR", "lock")}
    assert not active(quiet)
    assert first["tyre_laps"] is None


def _warm(drive, start, end, temps, corner="FL"):
    """The air of a tyre from one crossing to the next, in as many equal parts as *temps*."""
    for i in range(start, end):
        _wheel(drive, i, corner, air_temp_c=temps[(i - start) * len(temps) // (end - start)])


def test_the_tyres_are_summed_up_over_the_last_three_whole_laps(tmp_path):
    drive = _drive().run(5400)
    start, *ends = drive.crossings
    # The run to the first crossing is no lap, whatever its tyres say.
    _warm(drive, 0, start, [200])
    # Up and down along each lap: the reading at the line says neither.
    laps = [[60, 66], [70, 74], [76, 80], [70, 72], [70, 71]]
    for begin, end, temps in zip(drive.crossings, ends, laps, strict=False):
        _warm(drive, begin, end, temps)
    _wheel(drive, ends[0], "FL", air_temp_c=99)

    before, one, two, three, four = _snapshots(
        tmp_path, drive, ends[0] - 1, *(end + 1 for end in ends[:4])
    )
    assert before["tyre_laps"] is None
    for n, shown in enumerate((one, two, three, four), 1):
        summary = shown["tyre_laps"]
        assert set(summary) == {"laps", "mean_c", "change_c"}
        assert summary["laps"] == min(n, 3)
        assert set(summary["mean_c"]) == {"FL", "FR", "RL", "RR"}
    assert one["tyre_laps"]["mean_c"]["FL"] == 63.0 and one["tyre_laps"]["change_c"] is None
    # One reading of 99 in a lap of 20 samples barely moves its mean.
    assert two["tyre_laps"]["mean_c"]["FL"] == pytest.approx(68.2, abs=0.05)
    assert two["tyre_laps"]["change_c"]["FL"] == pytest.approx(10.4, abs=0.1)
    assert three["tyre_laps"]["mean_c"]["FL"] == pytest.approx((63 + 73.45 + 78) / 3, abs=0.06)
    # The first lap goes out, and the change is that of the newest one.
    assert four["tyre_laps"]["mean_c"]["FL"] == pytest.approx((73.45 + 78 + 71) / 3, abs=0.06)
    assert four["tyre_laps"]["change_c"]["FL"] == -7.0
    # Each tyre has its own.
    assert four["tyre_laps"]["mean_c"]["FR"] != four["tyre_laps"]["mean_c"]["FL"]
    assert four["tyre_laps"]["change_c"]["FR"] == 0.0


def test_a_lap_without_wheels_breaks_only_the_temperatures(tmp_path):
    drive = _drive().run(5400)
    first, second, third, fourth = drive.crossings[1:5]
    # A few samples without wheels leave a mean of the rest of the lap.
    for i in (first - 3, first - 2):
        drive.samples[i].outsim2.wheels = None
    for i in range(first, second):
        drive.samples[i].outsim2.wheels = None
    _warm(drive, third, fourth, [66])
    one, during, two, three, four = _snapshots(
        tmp_path, drive, first + 1, second - 1, second + 1, third + 2, fourth + 2
    )
    assert one["tyre_laps"]["laps"] == 1
    # The last laps stand until the one without wheels ends.
    assert not during["tyres"] and during["tyre_laps"] == one["tyre_laps"]
    assert two["tyres"] and two["tyre_laps"] is None
    assert three["tyre_laps"]["laps"] == 1 and three["tyre_laps"]["change_c"] is None
    assert four["tyre_laps"]["laps"] == 2
    assert four["tyre_laps"]["change_c"]["FL"] == 66 - three["tyre_laps"]["mean_c"]["FL"]
    assert three["pace_3_ms"] == four["pace_3_ms"] == 20_000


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
    assert missing["tyre_laps"]["laps"] == 3


def test_without_wheels_or_dashboard_only_the_available_signals_are_published(tmp_path):
    drive = _drive().run(3400)
    for i, sample in enumerate(drive.samples):
        sample.outgauge.fuel = 0.6 - i * 0.001
        sample.outsim2.wheels = None
    drive.samples[-1].outgauge = None
    with_fuel, without = _snapshots(tmp_path, drive, len(drive.samples) - 2, len(drive.samples) - 1)
    assert with_fuel["fuel_burn_pct_per_lap"] == 2.0
    assert without["fuel_burn_pct_per_lap"] is without["tyre_laps"] is None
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
    assert before["tyre_laps"]["laps"] == 3
    assert during["pace_3_ms"] is during["tyre_laps"] is None
    assert after["pace_3_ms"] is None
    # New tyres, another driver or a jump: nothing of before is averaged in.
    assert after["tyre_laps"]["laps"] == 1 and after["tyre_laps"]["change_c"] is None
