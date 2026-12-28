"""The capture session and its parts, fed by hand: no sockets, no event loop."""

from __future__ import annotations

import dataclasses
import io
import json
import math
from types import SimpleNamespace

import pytest

from lfs_telemetry.capture import CaptureOptions, CaptureSession, LiveFeed, StatusReporter, Verdict
from lfs_telemetry.telemetry.car_now import CarNow
from lfs_telemetry.telemetry.lap_slicer import FINISH, LapRecord
from lfs_telemetry.telemetry.observer_feed import observer_state
from lfs_telemetry.telemetry.protocol import insim
from lfs_telemetry.telemetry.protocol.packets import (
    DL_ENGINE,
    DL_FUELWARN,
    DL_OILWARN,
    DL_PITSPEED,
    DLF_ENGINE_SEVERE,
    PITLANE_ENTER,
    PITLANE_EXIT,
    PTYPE_AI,
    PTYPE_REMOTE,
    InSimLap,
    InSimPitLane,
    InSimPitStopFinish,
    InSimPlayerLeaves,
    InSimPlayerTelepit,
    InSimTakeOverCar,
)
from tests._capture_sim import Drive, arrive, feed, is_pit, is_spx, make_sample, new_context
from tests._fake_insim import is_lap, is_mci, is_npl, is_rst, is_sta


class Clock:
    """A clock the test moves."""

    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


def _session(tmp_path, **options) -> tuple[CaptureSession, io.StringIO, Clock]:
    out = io.StringIO()
    clock = Clock()
    session = CaptureSession(
        CaptureOptions(output=tmp_path / "stint.csv", **options),
        status=StatusReporter(out),
        clock=clock,
    )
    return session, out, clock


def _play(session: CaptureSession, drive: Drive, clock: Clock) -> list[Verdict]:
    verdicts = []
    for sample in drive.arrivals():
        clock.now += drive.dt_ms / 1000.0
        verdicts.append(session.handle_sample(sample))
    return verdicts


# ---------------------------------------------------------------------------
# Status reporting
# ---------------------------------------------------------------------------


def test_the_reporter_prints_the_line_and_tells_its_listeners():
    out = io.StringIO()
    status = StatusReporter(out)
    seen = []
    status.subscribe(lambda event, data: seen.append((event, data)))

    status.say("armed: car moving", "armed", speed_ms=12.5)
    status.debug("hb")

    assert out.getvalue() == "[capture] armed: car moving\n[debug] hb\n"
    assert seen == [("armed", {"speed_ms": 12.5})]


def test_the_session_reports_its_events_by_name(tmp_path):
    session, _out, clock = _session(tmp_path, wait_on_track=True)
    events = []
    session.status.subscribe(lambda event, data: events.append(event))
    drive = Drive(ctx=new_context())
    drive.wait(3)
    drive.run(200)

    verdicts = _play(session, drive, clock)

    assert verdicts[:3] == [Verdict.WAITING] * 3
    assert set(verdicts[3:]) == {Verdict.RECORDED}
    assert events[:2] == ["armed", "tracking"]
    assert session.armed


def test_the_options_of_include_out_lap(tmp_path):
    import argparse

    args = argparse.Namespace(
        output=tmp_path / "s.csv",
        laps=0,
        per_lap=True,
        seconds=0.0,
        include_out_lap=True,
        warmup_laps=2,
        trim_out_lap=True,
    )

    options = CaptureOptions.from_args(args)

    assert options.wait_on_track and not options.trim_out_lap
    assert options.warmup_laps == 0
    assert options.follows_laps and not options.use_laps


# ---------------------------------------------------------------------------
# The followed car
# ---------------------------------------------------------------------------


def test_the_capture_follows_the_viewed_car_when_the_view_changes(tmp_path):
    session, out, clock = _session(tmp_path)
    ctx = new_context(plid=1)
    drive = Drive(ctx=ctx)
    drive.run(50)
    drive.packets(is_npl(2), is_sta(view_plid=2))
    drive.run(50)

    _play(session, drive, clock)

    assert session.view_plid == 2
    assert "view_plid changed 1 -> 2 (lap_count=0); resyncing" in out.getvalue()


def test_the_time_limit_and_progress_need_no_loop(tmp_path):
    session, out, clock = _session(tmp_path)
    drive = Drive(ctx=None)
    drive.run(2000, lap_packet=False)

    _play(session, drive, clock)
    session.finish()

    assert "[capture] 400 samples\n" in out.getvalue()
    assert (tmp_path / "stint.csv").exists()


# ---------------------------------------------------------------------------
# The live feed
# ---------------------------------------------------------------------------


def _read(path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def test_a_snapshot_is_published_whether_or_not_samples_arrive(tmp_path, monkeypatch):
    """ERR-53: the file used to be written from the sample loop, once armed.

    Nothing was published while the capture waited for the car to move,
    in the garage or on pause, although InSim kept reporting the race.
    """
    live_file = tmp_path / "live.json"
    session, _out, clock = _session(tmp_path, live_file=live_file, wait_on_track=True)
    # RaceContext timestamps MCI arrivals. Their age must use the same
    # clock as the snapshot, independently of the test runner's uptime.
    monkeypatch.setattr(insim, "time", SimpleNamespace(monotonic=clock))
    ctx = new_context()
    feed(ctx, is_mci(1, 2))

    assert session.publish(ctx)  # no sample has ever arrived

    snap = _read(live_file)
    assert snap["armed"] is False and snap["samples"] == 0
    assert snap["insim_connected"] is True and snap["capture_ended"] is False
    assert snap["track"] == "BL1"
    assert len(snap["standings"]) == 2 and snap["traffic"]["num_cars"] == 2
    assert snap["view_rpm"] is None and snap["current_lap_ms"] is None
    assert snap["view_show_lights"] is None


def test_the_car_on_the_grid_shows_in_the_snapshot_before_the_capture_is_armed(tmp_path):
    live_file = tmp_path / "live.json"
    session, _out, clock = _session(tmp_path, live_file=live_file, wait_on_track=True)
    drive = Drive(ctx=new_context())
    drive.wait(5)

    assert set(_play(session, drive, clock)) == {Verdict.WAITING}
    session.publish(drive.ctx)

    snap = _read(live_file)
    assert snap["armed"] is False and snap["samples"] == 0
    assert snap["view_rpm"] == 5000.0 and snap["view_gear"] == 3
    assert snap["view_fuel_pct"] == 50.0 and snap["view_speed_kmh"] == 0.0


def test_the_values_of_the_car_are_dropped_when_samples_stop(tmp_path):
    """The garage, a pause: the last revs and speed are not the state of the car."""
    live_file = tmp_path / "live.json"
    session, _out, clock = _session(tmp_path, live_file=live_file)
    ctx = new_context()
    feed(ctx, is_mci(1, 2))
    drive = Drive(ctx=ctx)
    drive.run(50)
    _play(session, drive, clock)

    clock.now += 0.5
    session.publish(ctx)
    assert _read(live_file)["view_rpm"] == 5000.0

    clock.now += 1.0  # LFS has sent nothing for a second and a half
    session.publish(ctx)
    snap = _read(live_file)
    assert snap["view_rpm"] is None and snap["view_speed_kmh"] is None
    assert snap["view_show_lights"] is None
    assert snap["current_lap_ms"] is None and snap["tyres"] == []
    assert snap["armed"] is True and snap["samples"] == 10
    assert len(snap["standings"]) == 2, "what InSim reports is still published"


def test_only_own_limiter_transitions_request_an_early_frame(tmp_path):
    live = LiveFeed(tmp_path / "live.json", StatusReporter(io.StringIO()))
    ctx = new_context()
    for t, (plid, mask, changed) in enumerate(
        [(2, DL_PITSPEED, False), (1, DL_PITSPEED, True), (1, DL_PITSPEED, False), (1, 0, True)]
    ):
        ctx.alert_changed.clear()
        sample = arrive(make_sample(1000 + t * 10, ctx=ctx))
        sample.outgauge.player_id = plid
        sample.outgauge.show_lights = mask
        live.take(sample, now=1 + t / 100)
        assert ctx.alert_changed.is_set() is changed


def test_show_lights_follow_outgauge_through_a_pit_stop(tmp_path):
    live_file = tmp_path / "live.json"
    live = LiveFeed(live_file, StatusReporter(io.StringIO()))
    ctx = new_context()

    def lights(t, mask):
        sample = arrive(make_sample(t, ctx=ctx, speed_ms=0))
        sample.outgauge.dash_lights = DL_FUELWARN
        sample.outgauge.show_lights = mask
        live.take(sample, now=t / 1000)
        assert live.publish(ctx, armed=True, samples_count=1, now=t / 1000)
        shown = _read(live_file)["view_show_lights"]
        assert type(shown) is int and shown == mask

    severe = DL_ENGINE | DLF_ENGINE_SEVERE
    lights(1000, severe)
    ctx.update(InSimPitLane(1, PITLANE_ENTER))
    lights(2000, severe)
    feed(ctx, is_pit(1))
    lights(3000, severe)
    lights(4000, 0)
    ctx.update(InSimPitStopFinish(1, 4300))
    lights(8000, DL_OILWARN)
    ctx.update(InSimPitLane(1, PITLANE_EXIT))
    lights(9000, DL_OILWARN)
    lights(10000, 0)


def test_show_lights_require_a_fresh_packet_for_the_current_driver(tmp_path):
    live_file = tmp_path / "live.json"
    live = LiveFeed(live_file, StatusReporter(io.StringIO()))
    ctx = new_context()

    def take(t, plid):
        sample = arrive(make_sample(round(t * 1000), ctx=ctx))
        if plid is None:
            sample.outgauge = None
        else:
            sample.outgauge.player_id = plid
            sample.outgauge.show_lights = DL_ENGINE
        live.take(sample, now=t)

    def read(t):
        assert live.publish(ctx, armed=True, samples_count=1, now=t)
        return _read(live_file)["view_show_lights"]

    take(1, 1)
    assert read(1) == DL_ENGINE
    feed(ctx, is_npl(2), is_sta(view_plid=2))
    assert read(1.1) is None
    take(1.2, 1)  # UDP from the old car can arrive after the InSim camera switch.
    assert read(1.2) is None
    take(1.3, 2)
    assert read(1.3) == DL_ENGINE
    ctx.update(InSimTakeOverCar(2, ctx.players[2].connection_id, 42))
    assert read(1.4) is None
    take(1.5, 2)
    assert read(1.5) == DL_ENGINE
    take(1.6, None)
    assert read(1.6) is None
    take(2, 2)
    assert read(3.1) is None
    take(4, 2)
    ctx.update(InSimPlayerTelepit(2))
    assert read(4.1) is None
    # A delayed roster reply for the outgoing owner does not end the garage visit.
    feed(ctx, is_npl(2, req_i=1))
    take(4.5, 2)
    assert read(4.5) is None
    # The car now belongs to the connection identified by IS_TOC above.
    feed(ctx, is_npl(2, ucid=42, ptype=PTYPE_REMOTE))
    take(5, 2)
    assert read(5) == DL_ENGINE
    assert live.publish(None, armed=True, samples_count=1, now=5.1)
    assert _read(live_file)["view_show_lights"] is None
    ctx.mark_disconnected()
    assert read(5.2) is None


def test_engineer_controls_match_the_car_and_expire_with_the_sample(tmp_path, monkeypatch):
    path = tmp_path / "live.json"
    live = LiveFeed(path, StatusReporter(io.StringIO()))
    clock = Clock()
    clock.now = 1.0
    monkeypatch.setattr(insim, "time", SimpleNamespace(monotonic=clock))
    ctx = new_context()
    feed(ctx, is_mci(1, 2))

    def controls(now):
        assert live.publish(ctx, armed=True, samples_count=1, now=now)
        snap = _read(path)
        assert snap["view_local_driver"]  # Test the sample independently of position expiry.
        me = observer_state(snap)["me"]
        return me["throttle_pct"], me["brake_pct"], me["clutch_pct"], me["steer_deg"]

    sample = arrive(make_sample(1000, ctx=ctx))
    sample.outgauge.clutch = 0.345
    sample.outsim2.input_steer = math.radians(-18.5)
    live.take(sample, now=1)
    assert controls(1) == (75, 0, 34.5, -18.5)
    assert controls(2.1) == (None,) * 4
    clock.now = 3.0
    feed(ctx, is_mci(1, 2))
    # Basic OutSim has no road-wheel angle. The pedals still come from OutGauge.
    live.take(arrive(make_sample(3000, ctx=ctx, extended=False)), now=3)
    assert controls(3) == (75, 0, 0, None)
    sample = arrive(make_sample(4000, ctx=ctx))
    sample.outgauge.player_id = 2
    live.take(sample, now=4)
    assert controls(4) == (None,) * 4


@pytest.mark.parametrize("kind", [PTYPE_AI, PTYPE_REMOTE])
def test_engineer_never_inherits_a_queued_packet_when_a_player_id_is_reused(kind):
    live = LiveFeed(None, StatusReporter(io.StringIO()))
    ctx = new_context()
    feed(ctx, is_npl(1, ptype=kind), is_mci(1))
    old = arrive(make_sample(1000, ctx=ctx))
    old.outgauge.throttle = 0.9
    ctx.update(InSimPlayerLeaves(1))
    feed(ctx, is_npl(1), is_sta(view_plid=1), is_mci(1))

    def controls(sample):
        snap = live.snapshot(sample, ctx, armed=True, samples_count=1, now=1.1)
        assert snap["view_local_driver"]
        me = observer_state(snap)["me"]
        return me["throttle_pct"], me["brake_pct"], me["clutch_pct"], me["steer_deg"]

    assert controls(old) == (None,) * 4
    assert controls(arrive(make_sample(1100, ctx=ctx))) == (75, 0, 0, 7.2)


def test_engineer_controls_wait_for_the_local_car_after_a_camera_switch_or_handover(tmp_path):
    path = tmp_path / "live.json"
    live = LiveFeed(path, StatusReporter(io.StringIO()))
    ctx = new_context()
    feed(ctx, is_npl(2, ucid=9, ptype=PTYPE_REMOTE), is_mci(1, 2))

    def take(t, plid):
        sample = arrive(make_sample(t, ctx=ctx))
        sample.outgauge.player_id = plid
        sample.outgauge.throttle = 0.8 if plid == 1 else 0.1
        live.take(sample, now=t / 1000)

    def controls(t):
        assert live.publish(ctx, armed=True, samples_count=1, now=t / 1000)
        state = observer_state(_read(path))
        me = state["me"]
        return me["throttle_pct"], me["brake_pct"], me["clutch_pct"], me["steer_deg"]

    take(1000, 1)
    assert controls(1000) == (80, 0, 0, 7.2)
    feed(ctx, is_sta(view_plid=2))
    assert controls(1010) == (None,) * 4
    take(1020, 2)
    assert controls(1020) == (None,) * 4
    feed(ctx, is_sta(view_plid=1))
    take(1030, 2)  # Delayed OutGauge packet from the other car.
    assert controls(1030) == (None,) * 4
    take(1040, 1)
    assert controls(1040) == (80, 0, 0, 7.2)
    ctx.update(InSimTakeOverCar(1, 0, 9))
    assert controls(1050) == (None,) * 4
    take(1060, 1)
    assert controls(1060) == (None,) * 4
    ctx.update(InSimTakeOverCar(1, 9, 0))
    feed(ctx, is_npl(1, req_i=1))
    assert controls(1070) == (None,) * 4
    take(1080, 1)
    assert controls(1080) == (80, 0, 0, 7.2)


def test_every_snapshot_differs_from_the_one_before(tmp_path):
    """The heartbeat: an idle capture still rewrites a file that has changed."""
    live_file = tmp_path / "live.json"
    session, _out, clock = _session(tmp_path, live_file=live_file)
    ctx = new_context()

    texts = []
    for _ in range(3):
        clock.now += 0.1
        session.publish(ctx)
        texts.append(live_file.read_text(encoding="utf-8"))

    assert len(set(texts)) == 3
    assert [json.loads(text)["ts"] for text in texts] == pytest.approx([1000.1, 1000.2, 1000.3])


def test_the_snapshot_says_when_insim_is_not_connected(tmp_path):
    live_file = tmp_path / "live.json"
    session, _out, _clock = _session(tmp_path, live_file=live_file)
    ctx = new_context()

    ctx.mark_disconnected()
    session.publish(ctx)
    assert _read(live_file)["insim_connected"] is False

    session.publish(None)  # a capture without InSim
    assert _read(live_file)["insim_connected"] is None


def test_the_last_snapshot_says_that_the_capture_ended(tmp_path):
    """ERR-53: the last moment of the session used to stay in the file for ever."""
    live_file = tmp_path / "live.json"
    session, _out, clock = _session(tmp_path, live_file=live_file)
    ctx = new_context()
    feed(ctx, is_mci(1, 2))
    drive = Drive(ctx=ctx)
    drive.run(200)
    _play(session, drive, clock)
    session.publish(ctx)
    assert _read(live_file)["view_rpm"] == 5000.0

    session.finish()

    snap = _read(live_file)
    assert snap["capture_ended"] is True
    assert snap["armed"] is False and snap["samples"] == 40
    assert snap["view_rpm"] is None and snap["track"] is None
    assert snap["view_show_lights"] is None
    assert snap["standings"] == [] and snap["cars"] == [] and snap["traffic"] is None


@pytest.fixture
def lap_of_100_nodes(monkeypatch):
    """A lap of 1000 m with a path node every 10 m."""
    from lfs_telemetry.capture import live_feed
    from lfs_telemetry.telemetry.track.loader import NodeDistanceTable

    table = NodeDistanceTable(
        track="BL1", s_m=tuple(10.0 * node for node in range(100)), lap_length_m=1000.0, closed=True
    )
    monkeypatch.setattr(live_feed, "load_node_distances", lambda track: table)


def _cars_at(ctx, *rows, speed_ms=50.0):
    """The cars of ``ctx``, given as ``(plid, position, node, lap)``."""
    from lfs_telemetry.telemetry.protocol.packets import CompCar, InSimMCI

    ctx.last_mci = InSimMCI(
        cars=[
            CompCar(node, lap, plid, position, 0, 0.0, 10.0 * node, 0.0, speed_ms, 0.0, 0.0, 0.0)
            for plid, position, node, lap in rows
        ]
    )


def _drive_a_node_at_a_time(live, live_file, ctx, start, steps, lap_of):
    """Take ``(plid, position, node)`` on at 50 m/s; gives the last row of the own car."""
    for step in range(steps):
        cars = [(plid, pos, (node + step) % 100, lap_of(node + step)) for plid, pos, node in start]
        _cars_at(ctx, *cars)
        assert live.publish(ctx, armed=False, samples_count=0, now=100.0 + 0.2 * step)
    return next(row for row in _read(live_file)["standings"] if row["view"])


def test_every_sample_of_the_car_is_told_and_not_one_in_ten(tmp_path):
    """The layers draw the car between two snapshots with the newest sample."""
    live_file = tmp_path / "live.json"
    live, ctx = LiveFeed(live_file, StatusReporter(io.StringIO())), new_context()
    reader = CarNow(live_file)
    try:
        assert reader.read() is None
        for t in range(1000, 1050, 10):
            sample = arrive(make_sample(t, ctx=ctx))
            sample.outgauge.rpm = t * 4
            sample.outsim.pos, sample.outsim.vel = (t / 100, 5.0, 0.0), (30.0, 0.0, 0.0)
            live.take(sample, now=t / 1000)
            time_ms, car = reader.read()
            assert (time_ms, car["view_rpm"]) == (t, t * 4)
            assert (car["view_pose"]["x"], car["view_pose"]["vx_ms"]) == (t / 100, 30.0)
        assert not live_file.exists()  # no snapshot was written for it

        # Another car: what was told is of the one before.
        feed(ctx, is_npl(2, ptype=PTYPE_REMOTE), is_sta(view_plid=2))
        live.take(arrive(make_sample(1060, ctx=ctx)), now=1.06)  # a late packet of the first car
        _at, car = reader.read()
        assert car["view_pose"] is None and car["view_throttle"] is None

        live.close(samples_count=5, now=1.1)
        assert reader.read() == (0, {})  # nothing is known of any car
    finally:
        reader.close()


def test_a_feed_without_shared_memory_still_writes_its_snapshots(tmp_path, monkeypatch):
    from lfs_telemetry.capture import live_feed

    def refused(live_file):
        raise OSError("no room")

    monkeypatch.setattr(live_feed, "CarNow", refused)
    out, live_file = io.StringIO(), tmp_path / "live.json"
    live, ctx = LiveFeed(live_file, StatusReporter(out)), new_context()
    live.take(arrive(make_sample(1000, ctx=ctx)), now=1.0)
    assert live.publish(ctx, armed=True, samples_count=1, now=1.0)
    assert _read(live_file)["view_rpm"] is not None
    assert "no room" in out.getvalue()


@pytest.mark.usefixtures("lap_of_100_nodes")
def test_the_feed_remembers_the_cars_from_one_snapshot_to_the_next(tmp_path):
    """The standings at the finish line need where each car was a moment ago."""
    live_file = tmp_path / "live.json"
    live, ctx = LiveFeed(live_file, StatusReporter(io.StringIO())), new_context()
    ctx.race_in_progress = 1

    # LFS counts the lap a node after the finish, where the own car is now.
    own = _drive_a_node_at_a_time(
        live, live_file, ctx, ((2, 1, 80), (1, 2, 50)), 51, lambda node: 3 if node <= 100 else 4
    )
    assert own["laps_down"] == 0 and own["gap_to_leader_s"] == pytest.approx(6.0, abs=0.05)


@pytest.mark.usefixtures("lap_of_100_nodes")
def test_the_feed_forgets_the_race_before_when_another_one_starts(tmp_path):
    """The cars have yet to get to the line, however far they had raced."""
    live_file = tmp_path / "live.json"
    live, ctx = LiveFeed(live_file, StatusReporter(io.StringIO())), new_context()
    ctx.race_in_progress = 1
    _cars_at(ctx, (2, 1, 30, 4), (1, 2, 10, 4))
    live.publish(ctx, armed=False, samples_count=0, now=99.0)

    feed(ctx, is_rst(), is_sta(view_plid=1), is_npl(1), is_npl(2, ptype=PTYPE_REMOTE))
    ctx.grid_positions = {2: 1, 1: 2}
    # The leader is well past the line, and the own car has yet to get to it.
    own = _drive_a_node_at_a_time(
        live, live_file, ctx, ((2, 1, 90), (1, 2, 76)), 23, lambda node: 1
    )
    assert own["node"] == 98
    assert own["laps_down"] == 0 and own["gap_to_leader_s"] == pytest.approx(2.8, abs=0.05)


@pytest.mark.usefixtures("lap_of_100_nodes")
@pytest.mark.parametrize("driving", [True, False])
def test_the_feed_times_the_gaps_from_one_snapshot_to_the_next(tmp_path, driving):
    """The car in front was here six seconds ago, whatever the speed says now.

    Also without a sample of the own car, as for a spectator.
    """
    live_file = tmp_path / "live.json"
    live = LiveFeed(live_file, StatusReporter(io.StringIO()))
    ctx = new_context()
    feed(ctx, is_npl(2, ptype=PTYPE_REMOTE))
    ctx.race_in_progress = 1

    gaps = []
    for step in range(40):  # 50 m/s, 300 m apart, and a speed of 25 m/s
        now = 100.0 + 0.2 * step
        _cars_at(ctx, (2, 1, 30 + step, 1), (1, 2, step, 1), speed_ms=25.0)
        if driving:
            live.take(make_sample(1000 + 200 * step, ctx=ctx), now=now)
        assert live.publish(ctx, armed=True, samples_count=step, now=now)
        snap = _read(live_file)
        assert (snap["view_rpm"] is not None) == driving
        own = next(row for row in snap["standings"] if row["view"])
        gaps.append((own["interval_s"], snap["traffic"]["ahead_gap_s"]))

    assert gaps[0] == (None, None)
    assert gaps[-1] == (pytest.approx(6.0, abs=0.05), pytest.approx(6.0, abs=0.05))


def test_the_file_of_an_earlier_capture_is_removed(tmp_path):
    live_file = tmp_path / "live.json"
    live_file.write_text('{"view_rpm": 7000}', encoding="utf-8")
    killed = tmp_path / "live.json.abc123.tmp"  # a capture killed while writing
    killed.write_text("{", encoding="utf-8")
    other = tmp_path / "stint.csv"
    other.write_text("kept", encoding="utf-8")
    feed_ = LiveFeed(live_file, StatusReporter(io.StringIO()))

    feed_.remove_stale_files()

    assert not live_file.exists() and not killed.exists()
    assert other.exists()


def test_a_failing_write_is_reported_once(tmp_path, monkeypatch):
    from lfs_telemetry.telemetry import live_publisher

    out = io.StringIO()
    feed_ = LiveFeed(tmp_path / "live.json", StatusReporter(out))
    working = live_publisher.write_snapshot_atomic

    def full_disk(path, snap):
        raise OSError("disk full")

    monkeypatch.setattr(live_publisher, "write_snapshot_atomic", full_disk)
    assert not feed_.publish(None, armed=True, samples_count=0, now=1.0)
    assert not feed_.publish(None, armed=True, samples_count=0, now=1.1)
    monkeypatch.setattr(live_publisher, "write_snapshot_atomic", working)
    assert feed_.publish(None, armed=True, samples_count=0, now=1.2)
    monkeypatch.setattr(live_publisher, "write_snapshot_atomic", full_disk)
    assert not feed_.publish(None, armed=True, samples_count=0, now=1.3)

    assert out.getvalue().count("live snapshot write failed: OSError: disk full") == 2


def test_without_a_live_file_nothing_is_published(tmp_path):
    feed_ = LiveFeed(None, StatusReporter(io.StringIO()))
    feed_.take(make_sample(0), 9.0)

    assert feed_.publish(None, armed=True, samples_count=1, now=9.0) is False
    assert feed_.close(samples_count=1, now=9.0) is False
    feed_.remove_stale_files()


def test_the_live_file_follows_the_lap_in_progress(tmp_path, monkeypatch):
    live_file = tmp_path / "live.json"
    session, _out, clock = _session(tmp_path, live_file=live_file)
    monkeypatch.setattr(insim, "time", SimpleNamespace(monotonic=clock))
    ctx = new_context()
    drive = Drive(ctx=ctx, start_m=0.0)
    drive.packets(is_mci(1, 2))
    drive.run(1000, lap_packet_lag=0)  # a whole lap: 20.000 s, IS_LAP on the line
    drive.packets(is_spx(1, 1, 7000))
    drive.run(500)
    # The grid positions are 30 seconds old. Send a current MCI for lap two.
    drive.packets(is_mci(1, 2, lap=2))
    drive.sample()

    _play(session, drive, clock)
    session.publish(ctx)

    snap = _read(live_file)
    assert snap["armed"] is True
    assert snap["track"] == "BL1"
    assert snap["last_lap_ms"] == snap["best_lap_ms"] == 20_000
    # 100 samples after the line of the lap in progress: 10.0 s on LFS's clock.
    assert snap["current_lap_ms"] == 10_000
    assert snap["view_speed_kmh"] == 180.0
    assert snap["view_gear"] == 3
    assert snap["view_fuel_pct"] == 50.0
    assert [tyre["corner"] for tyre in snap["tyres"]] == ["RL", "RR", "FL", "FR"]
    assert len(snap["standings"]) == 2
    assert snap["traffic"]["num_cars"] == 2
    assert {car["plid"] for car in snap["cars"]} == {1, 2}


def _with_wheel(sample, corner_index: int, **changes):
    """``sample`` with one wheel changed (0 to 3: RL, RR, FL, FR)."""
    wheels = list(sample.outsim2.wheels)
    wheels[corner_index] = dataclasses.replace(wheels[corner_index], **changes)
    sample.outsim2 = dataclasses.replace(sample.outsim2, wheels=wheels)
    return sample


def test_a_lock_up_between_two_snapshots_is_in_the_next_one(tmp_path):
    """The snapshot shows one sample in ten: 30 ms of locked wheel fell between two.

    Seen with a real lap: 24 of 94 wheelspins and 2 of 17 lock-ups were
    shorter than the tenth of a second between two snapshots.
    """
    feed_ = LiveFeed(tmp_path / "live.json", StatusReporter(io.StringIO()))
    ctx = new_context()

    def drive(first_ms: int, locked_ms: tuple[int, ...] = ()) -> dict:
        sample = None
        for time_ms in range(first_ms, first_ms + 100, 10):
            sample = make_sample(time_ms, ctx=ctx)
            if time_ms in locked_ms:
                # Front left: the whole patch slides, the wheel almost stopped.
                _with_wheel(sample, 2, slip_fraction_byte=255, slip_ratio=-0.9)
            feed_.take(sample, now=time_ms / 1000.0)
        return feed_.snapshot(sample, ctx, armed=True, samples_count=10, now=first_ms / 1000.0)

    snap = drive(1_000, locked_ms=(1_020, 1_030, 1_040))

    tyres = {tyre["corner"]: tyre for tyre in snap["tyres"]}
    assert tyres["FL"]["lock"] is True
    assert tyres["FL"]["slip_frac_peak"] == 1.0
    # How far past its limit: 90 % of slip is 12.9 times the slip of the peak.
    assert tyres["FL"]["slip_excess"] == pytest.approx(0.9 / 0.07, abs=0.05)
    assert tyres["FR"]["slip_excess"] == 0.0
    assert tyres["FL"]["slip_frac"] == pytest.approx(30 / 255, abs=1e-3), "rolling again by now"
    assert (tyres["FL"]["spin"], tyres["FL"]["slide"]) == (False, False)
    for corner in ("RL", "RR", "FR"):
        assert not any(tyres[corner][event] for event in ("lock", "spin", "slide")), corner

    # The next tenth of a second starts from nothing.
    after = {tyre["corner"]: tyre for tyre in drive(1_100)["tyres"]}
    assert after["FL"]["lock"] is False
    assert after["FL"]["slip_excess"] == 0.0
    assert after["FL"]["slip_frac_peak"] == after["FL"]["slip_frac"]


def test_the_window_of_the_tyres_is_dropped_when_the_samples_stop(tmp_path):
    """Back from the garage: the lock-up of before the pause is not shown as new."""
    feed_ = LiveFeed(tmp_path / "live.json", StatusReporter(io.StringIO()))
    ctx = new_context()
    locked = _with_wheel(make_sample(1_000, ctx=ctx), 2, slip_fraction_byte=255, slip_ratio=-0.9)
    feed_.take(locked, now=1.0)

    feed_.snapshot(None, ctx, armed=True, samples_count=1, now=5.0)  # no fresh sample
    rolling = make_sample(60_000, ctx=ctx)
    feed_.take(rolling, now=60.0)
    snap = feed_.snapshot(rolling, ctx, armed=True, samples_count=2, now=60.0)

    assert not any(tyre["lock"] for tyre in snap["tyres"])


def _lap_ended_at_the_line(index: int = 1) -> LapRecord:
    return LapRecord(
        index=index, start_row=0, begins=FINISH, end_row=100, ends=FINISH, complete=True
    )


def test_the_fuel_margin_of_a_race_and_its_moment_of_doubt_at_the_line(tmp_path):
    """The lap is cut by the track ruler a moment before InSim counts it.

    In between there is one lap too many to go: without care the margin
    showed one lap less, in red, at every finish crossing.
    """
    feed_ = LiveFeed(tmp_path / "live.json", StatusReporter(io.StringIO()))
    ctx = new_context()  # a race of 5 laps
    feed_.on_lap_closed(_lap_ended_at_the_line(0), make_sample(10_000, ctx=ctx, fuel=0.20))
    ctx.lap_count[1] = 1
    feed_.on_lap_closed(_lap_ended_at_the_line(1), make_sample(100_000, ctx=ctx, fuel=0.18))
    ctx.lap_count[1] = 2  # 2 % a lap, 18 % on board, three laps to go: six laps over

    def margin(time_ms: int, fuel: float) -> float | None:
        sample = make_sample(time_ms, ctx=ctx, fuel=fuel)
        return feed_.snapshot(sample, ctx, armed=True, samples_count=1, now=time_ms / 1000.0)[
            "fuel_margin_laps"
        ]

    assert margin(150_000, 0.17) == pytest.approx(6.0)

    # The next crossing: the ruler cuts the lap, InSim has not counted it yet.
    feed_.on_lap_closed(_lap_ended_at_the_line(2), make_sample(190_000, ctx=ctx, fuel=0.16))
    assert margin(190_050, 0.16) == pytest.approx(6.0), "the margin of before the line is kept"
    ctx.lap_count[1] = 3  # the IS_LAP arrives
    assert margin(190_200, 0.16) == pytest.approx(6.0)
    assert margin(191_100, 0.16) == pytest.approx(6.0), "16 % on board, two laps to go"

    # Fewer laps than the tank holds: no warning in the snapshot's margin.
    ctx.race_laps = 20
    assert margin(192_000, 0.16) == pytest.approx(8.0 - 17.0)
    # Not a race over a number of laps: no margin at all.
    ctx.race_in_progress = 2
    assert margin(193_000, 0.16) is None


def test_the_lap_clock_starts_when_the_car_is_armed(tmp_path):
    feed_ = LiveFeed(tmp_path / "live.json", StatusReporter(io.StringIO()))
    ctx = new_context()

    feed_.on_armed(make_sample(5_000, ctx=ctx), now=1.0)
    snap = feed_.snapshot(make_sample(7_500, ctx=ctx), ctx, armed=True, samples_count=1, now=3.5)

    assert snap["current_lap_ms"] == 2_500


def test_fuel_margin_after_joining_a_race_in_progress(tmp_path):
    """IS_LAP counts the whole race, even when the capture missed ten laps."""
    ctx = new_context()
    ctx.race_laps = 20
    feed_ = _lap_feed(tmp_path, ctx)
    for i, fuel in enumerate((0.20, 0.18)):
        sample = make_sample(10_000 + i * 90_000, ctx=ctx, fuel=fuel)
        feed_.on_lap_closed(_lap_ended_at_the_line(i), sample)
        packet = InSimLap.parse(is_lap(1))
        ctx.update(dataclasses.replace(packet, laps_done=11 + i))

    assert ctx.lap_count[1] == 2  # the counter used by the lap slicer is unchanged
    # Before the next MCI, the lap packet alone already gives the distance left.
    latest = make_sample(102_000, ctx=ctx, fuel=0.18)
    snap = feed_.snapshot(latest, ctx, armed=True, samples_count=1, now=102.0)
    assert snap["fuel_margin_laps"] == 1.0
    feed(ctx, is_mci(1))
    ctx.last_mci.cars[0].lap = 13
    snap = feed_.snapshot(latest, ctx, armed=True, samples_count=1, now=102.1)
    # Nine laps of fuel at the line, eight still to drive.
    assert snap["fuel_laps_remaining"] == 9.0
    assert snap["fuel_margin_laps"] == 1.0
    assert observer_state(snap)["me"]["fuel_margin_laps"] == 1.0


def test_the_lap_clock_falls_back_to_the_wall_clock_without_outgauge(tmp_path):
    feed_ = LiveFeed(tmp_path / "live.json", StatusReporter(io.StringIO()))
    ctx = new_context()
    no_gauge = make_sample(9_000, ctx=ctx)
    no_gauge.outgauge = None

    feed_.on_lap_completed(no_gauge, 60_000, now=10.0)
    snap = feed_.snapshot(no_gauge, ctx, armed=True, samples_count=1, now=12.25)

    assert snap["current_lap_ms"] == 2_250
    assert snap["view_rpm"] is None and snap["view_fuel_pct"] is None


def test_without_the_ruler_the_delta_comes_from_the_node_table(tmp_path):
    """Basic OutSim has no position on the ruler: IS_MCI's node is all there is."""
    feed_ = LiveFeed(tmp_path / "live.json", StatusReporter(io.StringIO()))
    ctx = new_context()  # a path of 402 nodes whose finish line is node 364
    assert (ctx.num_nodes, ctx.finish_node) == (402, 364)

    def at(node: int, time_ms: int) -> int | None:
        """The delta with the car ``node`` nodes after the line."""
        feed(ctx, is_mci(1))
        ctx.last_mci.cars[0].node = (364 + node) % 402
        one = make_sample(time_ms, ctx=ctx, extended=False)
        snap = feed_.snapshot(one, ctx, armed=True, samples_count=1, now=time_ms / 1000)
        return snap["delta_vs_best_ms"]

    def line(time_ms: int, lap_ms: int) -> None:
        feed(ctx, is_lap(1, ltime=lap_ms))
        one = make_sample(time_ms, ctx=ctx, extended=False)
        feed_.on_lap_completed(one, lap_ms, now=time_ms / 1000)

    # The capture begins in the middle of a lap: the time LFS gives it is of
    # the whole of it, and what was seen is not.
    feed_.on_armed(make_sample(0, ctx=ctx, extended=False), now=0.0)
    for node in range(200, 402):
        assert at(node, (node - 200) * 150) is None
    line(30_300, 60_300)
    # A whole one, 150 ms a node: over raw node 0, which is nowhere special.
    for node in range(402):
        assert at(node, 30_300 + node * 150) is None
    line(90_600, 60_300)

    assert at(26, 90_600 + 26 * 150 + 500) == 500
    assert at(200, 90_600 + 200 * 150 - 300) == -300
    ctx.finish_node = None  # with no line there is no telling where a lap begins
    assert at(300, 90_600 + 300 * 150) is None


def _deltas(session: CaptureSession, drive: Drive, clock: Clock) -> list[tuple[int, int | None]]:
    """Play ``drive``; return ``(lap number, delta in the snapshot)`` of each sample."""
    seen = []
    for sample in drive.arrivals():
        clock.now += drive.dt_ms / 1000.0
        session.handle_sample(sample)
        lap = session.tracker.current
        snap = session.live_feed.snapshot(
            sample, sample.race_context, armed=True, samples_count=1, now=clock.now
        )
        seen.append((lap.index if lap is not None else -1, snap["delta_vs_best_ms"]))
    return seen


def test_a_lap_driven_like_the_best_one_has_no_delta_anywhere(tmp_path):
    """ERR-15: the delta used to grow by 100 ms per snapshot inside each path node.

    The car covers 5 m between two samples and IS_MCI reports the same
    node all along: with one time per node the delta climbed for the whole
    lap. By the ruler it is 0 at every sample.
    """
    session, _out, clock = _session(tmp_path)
    ctx = new_context()
    feed(ctx, is_mci(1))
    drive = Drive(ctx=ctx)
    drive.run(100 + 3 * 1000 + 500)  # the run to the line, three laps and a half

    seen = _deltas(session, drive, clock)

    # No reference until the first whole lap is final (its IS_LAP has come).
    assert {delta for lap, delta in seen if lap <= 1} == {None}
    lap2 = [delta for lap, delta in seen if lap == 2]
    assert lap2[:2] == [None, None] and set(lap2[2:]) == {0}
    assert {delta for lap, delta in seen if lap in (3, 4)} == {0}
    assert session.live_feed.lap_delta.best_lap_ms == 20_000


def test_the_delta_grows_through_a_slower_lap_and_starts_again_at_the_line(tmp_path):
    session, _out, clock = _session(tmp_path)
    drive = Drive(ctx=new_context())
    drive.run(100 + 1000)  # lap 1 at 50 m/s: 20.0 s
    drive.step_m = 4.0  # lap 2 at 40 m/s: 25.0 s
    drive.run(1000)
    drive.step_m = 5.0
    drive.run(300)

    seen = _deltas(session, drive, clock)

    lap2 = [delta for lap, delta in seen if lap == 2 and delta is not None]
    assert lap2 == sorted(lap2), "the time lost only grows"
    assert lap2[len(lap2) // 2] == pytest.approx(2_500, abs=30)
    assert lap2[-1] == pytest.approx(5_000, abs=30)
    # Lap 3 is at the pace of the best lap again: nothing lost in it.
    assert {delta for lap, delta in seen if lap == 3} == {0}


def test_the_run_from_the_grid_has_no_delta_and_is_no_reference(tmp_path):
    """Its clock does not start at the line, and it does not cover the track."""
    session, _out, clock = _session(tmp_path)
    drive = Drive(ctx=new_context(), start_m=100.0)
    drive.run(900 + 300)

    seen = _deltas(session, drive, clock)

    assert {delta for _lap, delta in seen} == {None}
    assert not session.live_feed.lap_delta.has_reference


def test_a_lap_with_a_jump_in_it_has_no_delta_from_there_on(tmp_path):
    """A teleport to the pits: the time to "get there" says nothing about the pace."""
    session, _out, clock = _session(tmp_path)
    drive = Drive(ctx=new_context())
    drive.run(100 + 1000 + 300)
    drive.teleport(700.0)
    drive.run(200)

    seen = _deltas(session, drive, clock)

    lap2 = [delta for lap, delta in seen if lap == 2]
    assert set(lap2[2:60]) == {0}
    assert set(lap2[60:]) == {None}


def test_a_capture_without_insim_still_has_a_delta(tmp_path):
    """The laps are cut by the ruler, and so is the reference."""
    session, _out, clock = _session(tmp_path)
    drive = Drive(ctx=None)
    drive.run(100 + 2 * 1000 + 200, lap_packet=False)

    seen = _deltas(session, drive, clock)

    assert {delta for lap, delta in seen if lap == 2} == {0}


def test_a_restart_voids_the_lap_in_progress(tmp_path):
    feed_ = LiveFeed(tmp_path / "live.json", StatusReporter(io.StringIO()))
    ctx = new_context()
    feed_.on_armed(make_sample(0, ctx=ctx), now=0.0)
    feed(ctx, is_spx(1, 1, 20_000))
    feed_.snapshot(make_sample(21_000, ctx=ctx), ctx, armed=True, samples_count=1, now=21.0)

    feed_.on_counter_reset()
    snap = feed_.snapshot(make_sample(22_000, ctx=ctx), ctx, armed=True, samples_count=2, now=22.0)

    assert snap["current_lap_ms"] is None
    assert snap["predicted_lap_ms"] is None


def _lap_feed(tmp_path, ctx):
    """A feed whose lap clock started at LFS time 0."""
    feed_ = LiveFeed(tmp_path / "live.json", StatusReporter(io.StringIO()))
    feed_.on_armed(make_sample(0, ctx=ctx), now=0.0)
    return feed_


def _snap_at(feed_, ctx, time_ms):
    sample = make_sample(time_ms, ctx=ctx)
    return feed_.snapshot(sample, ctx, armed=True, samples_count=1, now=time_ms / 1000.0)


def _complete_lap(feed_, ctx, time_ms, lap_ms):
    feed(ctx, is_lap(1, ltime=lap_ms, laps_done=ctx.race_laps_done.get(1, 0) + 1))
    feed_.on_lap_completed(make_sample(time_ms, ctx=ctx), lap_ms, now=time_ms / 1000.0)


def test_two_laps_of_a_track_with_two_splits_give_the_sum_of_bests_and_a_prediction(tmp_path):
    """The number of splits is the track's, and each lap is fed its own splits."""
    ctx = new_context()  # IS_RST: Blackwood, two splits
    assert ctx.num_splits == 2
    feed_ = _lap_feed(tmp_path, ctx)

    # Lap 1: splits at 20.0 and 45.0 s, the lap in 70.0 s.
    assert _snap_at(feed_, ctx, 10_000)["spb_ms"] is None
    feed(ctx, is_spx(1, 1, 20_000))
    _snap_at(feed_, ctx, 21_000)
    feed(ctx, is_spx(1, 2, 45_000))
    _snap_at(feed_, ctx, 46_000)
    _complete_lap(feed_, ctx, 70_000, 70_000)

    # Lap 2 begins. Nothing of lap 1 is taken for a split of this lap: the
    # prediction is the time so far plus the best of what is left to drive,
    # which at the line is every segment.
    snap = _snap_at(feed_, ctx, 70_000)
    assert snap["spb_ms"] == 70_000
    assert snap["predicted_lap_ms"] == 0 + 20_000 + 25_000 + 25_000
    assert feed_.split_predictor.last_split_idx == 0

    # Split 1 a second up: 19.0 s, plus the bests of segments 2 and 3.
    feed(ctx, is_spx(1, 1, 19_000))
    assert _snap_at(feed_, ctx, 70_000 + 19_500)["predicted_lap_ms"] == 19_000 + 25_000 + 25_000
    # Segment 2 turns out slow: 50 s into the lap and split 2 not reached
    # yet. Time so far plus the best of the segment still to come.
    assert _snap_at(feed_, ctx, 70_000 + 50_000)["predicted_lap_ms"] == 50_000 + 25_000

    feed(ctx, is_spx(1, 2, 52_000))
    _complete_lap(feed_, ctx, 70_000 + 76_000, 76_000)
    # Best segments: 19.0 (lap 2), 25.0 (lap 1), 24.0 (lap 2).
    assert _snap_at(feed_, ctx, 70_000 + 76_000)["spb_ms"] == 68_000


def test_the_last_segment_is_timed_even_if_no_snapshot_saw_the_last_split(tmp_path):
    ctx = new_context()
    feed_ = _lap_feed(tmp_path, ctx)

    feed(ctx, is_spx(1, 1, 20_000), is_spx(1, 2, 45_000))  # no snapshot in between
    _complete_lap(feed_, ctx, 70_000, 70_000)

    assert feed_.split_predictor.best_segments_ms == {1: 20_000, 2: 25_000, 3: 25_000}


def test_the_snapshot_carries_the_pedals_and_the_sectors_of_each_last_lap(tmp_path):
    ctx = new_context()  # IS_RST: Blackwood, two splits, so three sectors
    feed(ctx, is_mci(1, 2))
    feed_ = _lap_feed(tmp_path, ctx)

    snap = _snap_at(feed_, ctx, 10_000)
    assert (snap["view_throttle"], snap["view_brake"]) == (0.75, 0.0)  # OutGauge's pedals
    assert snap["num_sectors"] == 3
    assert [row["sectors_ms"] for row in snap["standings"]] == [None, None]  # no lap yet

    feed(ctx, is_spx(1, 1, 20_000), is_spx(1, 2, 45_000))
    _complete_lap(feed_, ctx, 70_000, 70_000)
    # The lap packet is in but the positions still refer to the first lap.
    assert _snap_at(feed_, ctx, 70_050)["standings"][0]["sectors_ms"] is None
    feed(ctx, is_mci(1, 2, lap=2))
    rows = {row["plid"]: row for row in _snap_at(feed_, ctx, 71_000)["standings"]}
    assert rows[1]["sectors_ms"] == [20_000, 25_000, 25_000]
    assert rows[1]["sector_marks"] == [2, 2, 2]  # the first lap of the session: all bests
    assert rows[2]["sectors_ms"] is None and rows[2]["sector_marks"] is None

    # The lap after: a better first sector, a slower second, the third the same.
    feed(ctx, is_spx(1, 1, 19_000), is_spx(1, 2, 46_000))
    _complete_lap(feed_, ctx, 141_000, 71_000)
    feed(ctx, is_mci(1, 2, lap=3))
    rows = {row["plid"]: row for row in _snap_at(feed_, ctx, 142_000)["standings"]}
    assert rows[1]["sectors_ms"] == [19_000, 27_000, 25_000]
    assert rows[1]["sector_marks"] == [2, 0, 2]

    # Samples stop (the garage, a pause): no pedals, and the sectors are still there.
    idle = feed_.snapshot(None, ctx, armed=True, samples_count=1, now=200.0)
    assert idle["view_throttle"] is None and idle["view_brake"] is None
    assert idle["standings"][0]["sectors_ms"] == [19_000, 27_000, 25_000]


def test_the_snapshot_says_exactly_where_the_driven_car_is_and_how_it_moves(tmp_path):
    ctx = new_context()
    feed(ctx, is_mci(1, 2))
    feed_ = _lap_feed(tmp_path, ctx)
    # From OutSim, finer than the places InSim gives of every car.
    assert _snap_at(feed_, ctx, 10_000)["view_pose"] == {
        "x": 100.0,
        "y": 0.19,
        "heading_rad": 0.25,
        "vx_ms": 0.0,
        "vy_ms": 50.0,
        "yaw_rate": 0.125,
    }
    # Without samples there is none, nor of our car while the camera is on another.
    assert feed_.snapshot(None, ctx, armed=True, samples_count=1, now=20.0)["view_pose"] is None
    feed(ctx, is_npl(2), is_sta(view_plid=2))
    assert _snap_at(feed_, ctx, 21_000)["view_pose"] is None


def test_without_the_number_of_splits_there_is_no_prediction(tmp_path):
    ctx = new_context()
    ctx.timing = None  # IS_RST not seen yet
    feed_ = _lap_feed(tmp_path, ctx)

    feed(ctx, is_spx(1, 1, 20_000))
    snap = _snap_at(feed_, ctx, 21_000)

    assert snap["predicted_lap_ms"] is None and snap["spb_ms"] is None
    assert feed_.split_predictor is None


def test_the_bests_are_forgotten_when_the_viewed_car_changes(tmp_path):
    ctx = new_context()
    feed_ = _lap_feed(tmp_path, ctx)
    feed(ctx, is_spx(1, 1, 20_000), is_spx(1, 2, 45_000))
    _complete_lap(feed_, ctx, 70_000, 70_000)
    assert _snap_at(feed_, ctx, 71_000)["spb_ms"] == 70_000

    feed(ctx, is_npl(2), is_sta(view_plid=2))

    assert _snap_at(feed_, ctx, 72_000)["spb_ms"] is None


@pytest.mark.parametrize("change", ["driver", "restart", "reconnect"])
def test_a_recent_sample_is_not_of_the_new_driver_or_the_new_race(tmp_path, change):
    ctx = new_context()
    feed_ = _lap_feed(tmp_path, ctx)
    feed(ctx, is_spx(1, 1, 20_000), is_spx(1, 2, 45_000))
    _complete_lap(feed_, ctx, 70_000, 70_000)
    sample = arrive(make_sample(75_000, ctx=ctx, fuel=0.24))
    feed_.take(sample, now=75.0)
    assert _snap_at(feed_, ctx, 75_000)["spb_ms"] == 70_000
    if change == "restart":
        feed(ctx, is_rst(req_i=0))
    elif change == "reconnect":
        ctx.reset_session()
        ctx.connected = True
        feed(ctx, is_sta(view_plid=1), is_rst(req_i=1), is_npl(1))
    else:
        feed(ctx, is_npl(2), is_sta(view_plid=2))
    feed(ctx, is_mci(1, 2))
    assert feed_.publish(ctx, armed=True, samples_count=1, now=75.1)
    snap = _read(tmp_path / "live.json")
    assert snap["spb_ms"] is None
    assert snap["tyres"] == []
    assert snap["view_show_lights"] is None
    me = observer_state(snap)["me"]
    assert me["row"] == (1 if change == "driver" else 0)
    assert me["fuel_pct"] is me["speed_kmh"] is me["fuel_burn_pct_per_lap"] is None
    assert all(wheel["temp_c"] is None for wheel in me["tyres"])
    # Even explicitly passing the old, frozen sample must leave the new view empty.
    stale = feed_.snapshot(sample, ctx, armed=True, samples_count=1, now=75.15)
    assert stale["view_fuel_pct"] is None
    assert _snap_at(feed_, ctx, 75_200)["current_lap_ms"] is None


def test_a_change_of_driver_between_snapshots_drops_only_the_old_tyre_events(tmp_path):
    ctx = new_context()
    feed_ = _lap_feed(tmp_path, ctx)
    first = _with_wheel(make_sample(100, ctx=ctx), 2, slip_fraction_byte=255, slip_ratio=-0.9)
    feed_.take(arrive(first), now=0.1)
    feed(ctx, is_npl(2), is_sta(view_plid=2))
    second = _with_wheel(make_sample(110, ctx=ctx), 3, slip_fraction_byte=255, slip_ratio=-0.9)
    feed_.take(arrive(second), now=0.11)
    snap = _snap_at(feed_, ctx, 120)
    assert [tyre["corner"] for tyre in snap["tyres"] if tyre["lock"]] == ["FR"]


def test_a_new_race_needs_its_own_reference_lap(tmp_path):
    session, _out, clock = _session(tmp_path, no_csv=True, wait_on_track=True)
    drive = Drive(ctx=new_context())
    drive.run(2400)
    restart = len(drive.samples)
    drive.restart().run(1300)
    deltas = [delta for _, delta in _deltas(session, drive, clock)]
    assert deltas[restart - 1] == 0
    # The grid is 50 m before the line. A complete lap takes another 200 samples.
    assert set(deltas[restart : restart + 210]) == {None}
    assert deltas[-1] == 0


def _burn(drive: Drive, *, start: float, per_sample: float) -> None:
    """Give the samples of ``drive`` a fuel level that falls evenly."""
    for i, sample in enumerate(drive.samples):
        sample.outgauge.fuel = start - per_sample * i


def _fuel_laps(session: CaptureSession, drive: Drive, clock: Clock) -> list[float | None]:
    """Play ``drive``; return ``fuel_laps_remaining`` of the snapshot at each sample."""
    seen = []
    for sample in drive.arrivals():
        clock.now += drive.dt_ms / 1000.0
        session.handle_sample(sample)
        snap = session.live_feed.snapshot(
            sample, sample.race_context, armed=True, samples_count=1, now=clock.now
        )
        seen.append(snap["fuel_laps_remaining"])
    return seen


def test_the_fuel_range_waits_for_a_whole_lap(tmp_path):
    """ERR-23: the 100 m from the start of the capture to the line are not a lap."""
    session, _out, clock = _session(tmp_path)
    drive = Drive(ctx=new_context())
    drive.run(100 + 2 * 1000 + 50)
    _burn(drive, start=0.5, per_sample=0.0001)  # 200 samples a lap: 2 % per lap

    seen = _fuel_laps(session, drive, clock)

    # Sample 20 is the first crossing (the reference), sample 220 the second.
    assert set(seen[:220]) == {None}
    assert seen[220] == pytest.approx(47.8 / 2.0, abs=0.01)
    assert session.live_feed.fuel.avg_burn_pct_per_lap == pytest.approx(2.0, abs=1e-3)


def test_a_new_session_starts_the_fuel_estimate_again(tmp_path):
    session, _out, clock = _session(tmp_path)
    drive = Drive(ctx=new_context())
    drive.run(100 + 2 * 1000 + 300)
    restarted_at = len(drive.samples)
    drive.restart()
    drive.run(50 + 1000 + 100)
    _burn(drive, start=0.5, per_sample=0.0001)
    for sample in drive.samples[restarted_at:]:
        sample.outgauge.fuel += 0.4  # the new race starts with a full tank

    seen = _fuel_laps(session, drive, clock)

    assert seen[restarted_at - 1] is not None
    # After the restart: no range until a whole lap of the new session.
    first_lap_done = restarted_at + 10 + 200
    assert set(seen[restarted_at:first_lap_done]) == {None}
    assert seen[first_lap_done] is not None
    assert session.live_feed.fuel.avg_burn_pct_per_lap == pytest.approx(2.0, abs=1e-3)


def test_a_lap_with_a_pit_stop_does_not_enter_the_fuel_mean(tmp_path):
    session, _out, clock = _session(tmp_path)
    drive = Drive(ctx=new_context())
    drive.run(100 + 3 * 1000 + 50)
    _burn(drive, start=0.5, per_sample=0.0001)
    for sample in drive.samples[20 + 200 + 80 :]:
        sample.outgauge.fuel += 0.01  # 1 % goes in during the second whole lap

    _fuel_laps(session, drive, clock)

    assert list(session.live_feed.fuel._per_lap_burn_pct) == pytest.approx([2.0, 2.0], abs=1e-3)


def test_a_track_without_a_node_table_still_gives_a_snapshot(tmp_path, monkeypatch):
    from lfs_telemetry.capture import live_feed

    def broken(track):
        raise OSError("no such file")

    monkeypatch.setattr(live_feed, "load_node_distances", broken)
    out = io.StringIO()
    feed_ = LiveFeed(tmp_path / "live.json", StatusReporter(out))
    ctx = new_context()

    feed_.take(make_sample(0, ctx=ctx), 5.0)
    assert feed_.publish(ctx, armed=True, samples_count=1, now=5.0)
    assert "racing-line load failed for BL1: OSError: no such file" in out.getvalue()


# ---------------------------------------------------------------------------
# The values of the sample
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("heading_deg", "longitudinal", "lateral"),
    [(0.0, 5.0, 0.0), (90.0, 0.0, 5.0), (180.0, -5.0, 0.0), (-90.0, 0.0, -5.0)],
)
def test_the_g_meter_gets_the_acceleration_in_the_axes_of_the_car(
    tmp_path, heading_deg, longitudinal, lateral
):
    """OutSim sends world axes: 5 m/s2 along world +Y is not always "forwards"."""
    feed_ = LiveFeed(tmp_path / "live.json", StatusReporter(io.StringIO()))
    sample = make_sample(1000)
    sample.outsim.accel = (0.0, 5.0, 9.81)
    sample.outsim.heading = math.radians(heading_deg)

    snap = feed_.snapshot(sample, None, armed=True, samples_count=1, now=1.0)

    assert snap["view_accel_lon_ms2"] == pytest.approx(longitudinal, abs=1e-3)
    assert snap["view_accel_lat_ms2"] == pytest.approx(lateral, abs=1e-3)
