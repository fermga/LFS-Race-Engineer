"""Observer lap summaries from the real capture callbacks, without files or sockets."""

from __future__ import annotations

import io
from dataclasses import replace

import pytest

from lfs_telemetry.capture import CaptureOptions, CaptureSession, StatusReporter
from lfs_telemetry.telemetry.protocol.packets import InSimTakeOverCar
from tests._capture_sim import Drive, is_pit, is_spx, new_context
from tests._fake_insim import is_lap, is_npl, is_sta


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
        assert set(summary) == {"laps", "mean_c"}
        assert summary["laps"] == min(n, 3)
        assert set(summary["mean_c"]) == {"FL", "FR", "RL", "RR"}
    assert one["tyre_laps"]["mean_c"]["FL"] == 63.0
    # One reading of 99 in a lap of 20 samples barely moves its mean.
    assert two["tyre_laps"]["mean_c"]["FL"] == pytest.approx(68.2, abs=0.05)
    assert three["tyre_laps"]["mean_c"]["FL"] == pytest.approx((63 + 73.45 + 78) / 3, abs=0.06)
    # The first lap goes out.
    assert four["tyre_laps"]["mean_c"]["FL"] == pytest.approx((73.45 + 78 + 71) / 3, abs=0.06)
    # Each tyre has its own.
    assert four["tyre_laps"]["mean_c"]["FR"] != four["tyre_laps"]["mean_c"]["FL"]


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
    assert three["tyre_laps"]["laps"] == 1
    assert four["tyre_laps"]["laps"] == 2
    # The mean of the two is half way between the lap before and the one at 66 degrees.
    assert four["tyre_laps"]["mean_c"]["FL"] == pytest.approx(
        (three["tyre_laps"]["mean_c"]["FL"] + 66) / 2, abs=0.06
    )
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
    assert after["tyre_laps"]["laps"] == 1


# ---------------------------------------------------------------------------
# The tyres lap after lap: the grip in hand and the air by sector
# ---------------------------------------------------------------------------


def _numbered_laps(drive, numbers, *, late=2):
    """Drive a lap for each of *numbers*, which LFS counts so, with splits at 350 and 700 m.

    The notice of each lap comes *late* samples after the line, as it can.
    The notice at the line is of the lap that ends there: the lap that begins
    is the next number. Returns where the samples of each lap begin.
    """
    begins = []
    for number in numbers:
        drive.run(100, lap_packet=False)  # over the line
        begins.append(drive.crossings[-1])
        drive.packets(is_lap(drive.plid, ltime=20_000, laps_done=number), after=late)
        drive.run(350, lap_packet=False)
        drive.packets(is_spx(drive.plid, 1, 7_000))
        drive.run(350, lap_packet=False)
        drive.packets(is_spx(drive.plid, 2, 14_000))
        drive.run(200, lap_packet=False)
    return begins


def _end(drive, number):
    """The lap under way ends at the line too, and LFS counts it as *number*."""
    drive.run(100, lap_packet=False)
    drive.packets(is_lap(drive.plid, ltime=20_000, laps_done=number), after=2)
    drive.run(200, lap_packet=False)


def test_the_trend_of_the_tyres_keeps_the_grip_of_each_lap_and_the_air_of_each_sector(tmp_path):
    drive = _drive()
    begins = _numbered_laps(drive, range(4, 9))
    _end(drive, 9)
    # In the lap LFS counts as the seventh the front left has nothing in hand through its
    # second sector, and its air is ten degrees warmer in each sector than in the one before.
    begin = begins[2]
    for i in range(begin, begin + 20):
        sector = min((i - begin) // 7, 2)
        _wheel(
            drive,
            i,
            "FL",
            air_temp_c=60 + 10 * sector,
            slip_fraction_byte=255 if sector == 1 else 51,
        )
    # In the lap LFS counts as the eighth the rear right is in the air for half of the
    # lap, where it has no grip to keep in hand: only the other half counts for it.
    for i in range(begins[3], begins[3] + 10):
        _wheel(drive, i, "RR", touching=0, slip_fraction_byte=255)
    (snap,) = _snapshots(tmp_path, drive, len(drive.samples) - 1)
    laps = snap["tyre_trend"]["laps"]
    # The run to the first crossing is no lap. The others have the numbers of the pace.
    assert [lap["lap"] for lap in laps] == [5, 6, 7, 8, 9]
    assert [number for number, _ms in drive.ctx.recent_laps(drive.plid)] == [5, 6, 7, 8, 9]
    third = laps[2]
    assert set(third) == {"lap", "grip_pct", "sectors_c"}
    # Seven samples of twenty with nothing in hand, and the rest with four fifths.
    assert third["grip_pct"]["FL"] == pytest.approx(13 * 80 / 20, abs=0.05)
    assert [sector["FL"] for sector in third["sectors_c"]] == [60.0, 70.0, 80.0]
    # The other tyres, and the other laps, are as the simulator makes them.
    assert third["grip_pct"]["FR"] == laps[0]["grip_pct"]["FR"]
    assert len(laps[0]["sectors_c"]) == 3 and laps[0]["sectors_c"][0] == laps[0]["sectors_c"][2]
    assert laps[0]["grip_pct"]["FL"] != third["grip_pct"]["FL"]
    assert laps[3]["grip_pct"]["RR"] == laps[0]["grip_pct"]["RR"] > 50.0


@pytest.mark.parametrize("reason", ["stop", "restart", "count", "handover", "driver"])
def test_a_stop_leaves_a_hole_in_the_trend_and_another_run_starts_it_again(tmp_path, reason):
    drive = _drive()
    _numbered_laps(drive, range(4, 8))
    cut = len(drive.samples)
    again = range(1, 5)
    if reason == "stop":
        drive.packets(is_pit(1))
        again = range(8, 12)
    elif reason == "restart":
        drive.restart()
    elif reason == "count":
        # Out of the garage LFS counts the laps of the same driver from nought again.
        drive.do(lambda: drive.ctx.lap_count.update({1: 0}))
    elif reason == "handover":
        # Another driver takes the same car, and its laps go on being counted.
        drive.do(lambda: drive.ctx.update(InSimTakeOverCar(1, 0, 3)))
        again = range(8, 12)
    else:
        # Another car, further on in the race than the one before.
        drive.packets(is_npl(2), is_sta(view_plid=2))
        drive.plid = 2
        again = range(21, 25)
    _numbered_laps(drive, again)
    _end(drive, again[-1] + 1)
    before, soon, after = _snapshots(tmp_path, drive, cut - 1, cut + 12, len(drive.samples) - 1)
    assert [lap["lap"] for lap in before["tyre_trend"]["laps"]] == [5, 6, 7]
    numbers = [lap["lap"] for lap in after["tyre_trend"]["laps"]]
    if reason == "stop":
        # The laps before the stop stay, and the one it was made in is missing.
        assert [lap["lap"] for lap in soon["tyre_trend"]["laps"]] == [5, 6, 7]
        assert numbers[:3] == [5, 6, 7] and numbers[-1] == 12 and 8 not in numbers
    else:
        # Nothing of the run before is kept, from that very moment.
        assert soon["tyre_trend"] is None
        assert numbers and numbers[-1] == again[-1] + 1 and numbers[0] > again[0]
        assert numbers == sorted(numbers) and len(numbers) < 5
