"""The one rule that cuts a capture into laps (RED-05, ERR-48).

:class:`LapTracker` is fed observations made up here: a car on a 1000 m
track covering 5 m per sample, ten samples per second, so that a lap is
200 samples and 20.000 s.
"""

from __future__ import annotations

import pytest

from lfs_telemetry.telemetry import lap_slicer
from lfs_telemetry.telemetry.lap_slicer import (
    LAP_PACKET_AFTER_MS,
    LAP_PACKET_BEFORE_MS,
    LapObservation,
    LapRecord,
    LapTracker,
    lap_gets_file,
    reslice_csv,
    slice_into_laps,
    track_laps,
)
from tests._capture_sim import Drive, new_context

TRACK_M = 1000.0
STEP_M = 5.0
DT_MS = 100


class Stream:
    """Observations of a car driving round the track, fed to a tracker."""

    def __init__(self, *, start_m: float = 900.0, insim: bool = True, ruler: bool = True) -> None:
        self.tracker = LapTracker()
        self.pos_m = start_m
        self.time_ms = 60_000
        self.session: int | None = 0 if insim else None
        self.plid: int | None = 1 if insim else None
        self.lap_count = 0
        self.last_lap_ms: int | None = None
        self.ruler = ruler
        self.rows = 0
        #: row of the first sample after each finish crossing
        self.crossings: list[int] = []
        self.events: list = []

    def sample(self) -> LapRecord:
        lap = self.tracker.feed(
            LapObservation(
                time_ms=self.time_ms,
                ruler_m=self.pos_m if self.ruler else None,
                session=self.session,
                plid=self.plid,
                lap_count=self.lap_count,
                last_lap_ms=self.last_lap_ms,
            )
        )
        self.events += self.tracker.drain()
        self.rows += 1
        self.time_ms += DT_MS
        return lap

    def run(self, metres: float, *, lap_packet_lag: int | None = None) -> Stream:
        """Drive ``metres``; IS_LAP comes ``lap_packet_lag`` samples after the line."""
        due: int | None = None
        for _ in range(round(metres / STEP_M)):
            if due is not None and self.rows >= due:
                self.lap_packet(20_000)
                due = None
            self.sample()
            self.pos_m += STEP_M
            if self.pos_m >= TRACK_M:
                self.pos_m -= TRACK_M
                self.crossings.append(self.rows)
                if lap_packet_lag is not None:
                    due = self.rows + lap_packet_lag
        if due is not None:
            self.lap_packet(20_000)
        return self

    def lap_packet(self, lap_ms: int) -> Stream:
        """LFS sends the IS_LAP of the viewed car."""
        self.lap_count += 1
        self.last_lap_ms = lap_ms
        return self

    def finish(self) -> list[LapRecord]:
        self.tracker.finish()
        self.events += self.tracker.drain()
        return self.tracker.laps

    def kinds(self, kind: str) -> list:
        return [event for event in self.events if event.kind == kind]


def _shape(laps: list[LapRecord]) -> list[tuple[int, int, int | None, bool]]:
    return [(lap.index, lap.start_row, lap.end_row, lap.complete) for lap in laps]


# ---------------------------------------------------------------------------
# The ruler
# ---------------------------------------------------------------------------


def test_without_insim_the_ruler_alone_cuts_the_laps():
    stream = Stream(insim=False)
    stream.run(100 + 2000 + 300)

    laps = stream.finish()

    assert stream.crossings == [20, 220, 420]
    assert _shape(laps) == [
        (0, 0, 20, False),  # the run to the line
        (1, 20, 220, True),
        (2, 220, 420, True),
        (3, 420, 480, False),  # cut short by the end
    ]
    assert [lap.lap_time_ms for lap in laps] == [None] * 4
    assert all(lap.sealed for lap in laps)
    assert laps[1].duration_s == 20.0
    assert laps[1].ruler_span_m == 995.0


def test_a_lap_without_insim_is_final_as_soon_as_the_line_is_crossed():
    stream = Stream(insim=False)
    stream.run(100)
    assert stream.kinds("sealed") == []

    stream.sample()  # the first sample past the line

    (sealed,) = stream.kinds("sealed")
    assert sealed.lap.index == 0 and sealed.lap.end_row == 20


def test_the_sample_belongs_to_the_lap_that_starts_at_it():
    stream = Stream(insim=False)
    stream.run(95)
    assert stream.sample().index == 0  # 995 m: the last sample before the line
    stream.pos_m = 0.0
    assert stream.sample().index == 1


# ---------------------------------------------------------------------------
# IS_LAP
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("lag", [0, 2, 25])
def test_the_lap_packet_gives_its_time_to_the_crossing_before_it(lag):
    stream = Stream(start_m=0.0)
    stream.run(1000 + 500, lap_packet_lag=lag)

    laps = stream.finish()

    # The lap is cut at the line, wherever the packet was seen.
    assert _shape(laps) == [(0, 0, 200, False), (1, 200, 300, False)]
    assert laps[0].lap_time_ms == 20_000
    (packet,) = stream.kinds("lap_packet")
    assert packet.lap_time_ms == 20_000


@pytest.mark.parametrize(("ruler", "packet_m"), [(True, 90), (True, 110), (False, 100)])
def test_untimed_out_lap_still_marks_the_start_of_the_first_timed_lap(ruler, packet_m):
    stream = Stream(ruler=ruler)
    stream.run(packet_m).lap_packet(3_600_000).run(1100 - packet_m)
    stream.lap_packet(20_000).run(100)
    laps = stream.finish()

    assert stream.tracker.boundaries == 2
    assert _shape(laps) == [(0, 0, 20, False), (1, 20, 220, True), (2, 220, 240, False)]
    assert [event.lap_time_ms for event in stream.kinds("lap_packet")] == [None, 20_000]
    assert [lap.lap_time_ms for lap in laps] == [None, 20_000, None]


def test_reslicing_preserves_raw_out_lap_time_but_omits_it_from_the_lap_record():
    reader = lap_slicer.RowObserver(
        ["time_ms", "ctx_view_plid", "ctx_view_lap_count", "ctx_view_last_lap_ms"]
    )
    tracker = LapTracker()
    tracker.feed(reader.observe(["0", "7", "0", ""]))
    crossing = reader.observe(["62385", "7", "1", "3600000"])
    tracker.feed(crossing)
    assert crossing.last_lap_ms == 3_600_000
    assert tracker.laps[0].sealed and tracker.laps[0].lap_time_ms is None
    assert tracker.laps[1].index == 1


def test_a_lap_waits_for_its_packet_before_it_is_final():
    stream = Stream()
    stream.run(100)
    stream.sample()  # past the line; the IS_LAP has not come yet
    assert [e.lap.index for e in stream.kinds("closed")] == [0]
    assert stream.kinds("sealed") == []

    stream.lap_packet(21_000)
    stream.sample()

    (sealed,) = stream.kinds("sealed")
    assert sealed.lap.index == 0 and sealed.lap_time_ms == 21_000


def test_a_packet_that_comes_before_the_sample_of_its_crossing():
    stream = Stream()
    stream.run(90)  # 990 m
    stream.lap_packet(19_500)
    stream.run(100)

    laps = stream.finish()

    assert _shape(laps)[0] == (0, 0, 20, False)
    assert laps[0].lap_time_ms == 19_500
    assert laps[1].lap_time_ms is None


def test_a_crossing_without_a_packet_is_final_once_the_wait_is_over():
    stream = Stream()
    stream.run(100)  # from the grid: the first crossing completes no lap
    wait = LAP_PACKET_AFTER_MS // DT_MS
    for _ in range(wait + 1):
        stream.sample()
    assert stream.kinds("sealed") == []

    stream.sample()

    (sealed,) = stream.kinds("sealed")
    assert sealed.lap.index == 0 and sealed.lap_time_ms is None


def test_a_race_from_the_grid():
    """LFS sends no IS_LAP at the first crossing; lap 1 ends at the second."""
    stream = Stream(start_m=930.0)
    stream.run(70)
    stream.run(1000)
    stream.lap_packet(27_000)  # counted from the green light
    stream.run(1000, lap_packet_lag=2)
    stream.run(50)

    laps = stream.finish()

    assert _shape(laps) == [
        (0, 0, 14, False),
        (1, 14, 214, True),
        (2, 214, 414, True),
        (3, 414, 424, False),
    ]
    assert [lap.lap_time_ms for lap in laps] == [None, 27_000, 20_000, None]


def test_without_a_ruler_the_packet_cuts_the_lap_where_it_is_seen():
    stream = Stream(ruler=False)
    stream.run(100 + 1000 + 100, lap_packet_lag=3)

    laps = stream.finish()

    assert _shape(laps) == [(0, 0, 23, False), (1, 23, 223, True), (2, 223, 240, False)]
    assert [lap.lap_time_ms for lap in laps] == [20_000, 20_000, None]
    assert [lap.ends for lap in laps] == ["lap_packet", "lap_packet", "end"]


def test_a_packet_with_no_crossing_near_it_ends_the_lap_after_the_wait():
    """A timing line that is not where the ruler wraps."""
    stream = Stream(start_m=0.0)
    stream.run(300)
    stream.lap_packet(33_000)
    stream.run(400)

    laps = stream.finish()

    cut = 60 + LAP_PACKET_BEFORE_MS // DT_MS + 1
    assert _shape(laps) == [(0, 0, cut, False), (1, cut, 140, False)]
    assert laps[0].lap_time_ms == 33_000 and laps[0].ends == "lap_packet"


def test_stopping_between_the_packet_and_its_crossing_keeps_the_time():
    stream = Stream()
    stream.run(1100)
    stream.run(990)
    stream.lap_packet(20_000)
    stream.sample()

    laps = stream.finish()

    assert laps[-1].index == 2 and laps[-1].lap_time_ms == 20_000
    assert laps[-1].ends == "lap_packet" and laps[-1].complete


# ---------------------------------------------------------------------------
# New stints
# ---------------------------------------------------------------------------


def test_a_new_session_ends_the_lap_in_progress_and_the_count_goes_on():
    stream = Stream()
    stream.run(100, lap_packet_lag=None)
    stream.run(1000 + 400, lap_packet_lag=1)
    # /restart: IS_RST, the laps are gone, the car is back on the grid.
    stream.session = 1
    stream.lap_count = 0
    stream.last_lap_ms = None
    stream.pos_m = 950.0
    stream.run(50 + 1000 + 20, lap_packet_lag=1)

    laps = stream.finish()

    assert _shape(laps) == [
        (0, 0, 20, False),
        (1, 20, 220, True),
        (2, 220, 300, False),  # abandoned at the restart
        (3, 300, 310, False),  # from the grid to the line, again
        (4, 310, 510, True),
        (5, 510, 514, False),
    ]
    assert [lap.begins for lap in laps] == [
        "start",
        "finish",
        "finish",
        "new_stint",
        "finish",
        "finish",
    ]
    (stint,) = stream.kinds("new_stint")
    assert (stint.reason, stint.before, stint.after) == ("session", 1, 0)


def test_the_jump_to_the_grid_at_a_restart_is_not_a_crossing():
    stream = Stream(start_m=0.0)
    stream.run(900)
    stream.session = 1
    stream.pos_m = 100.0  # a grid behind the car: the ruler drops 800 m
    stream.run(200)

    laps = stream.finish()

    assert _shape(laps) == [(0, 0, 180, False), (1, 180, 220, False)]
    assert laps[1].begins == "new_stint" and not laps[1].has_gap


def test_a_restart_before_any_lap_is_still_a_new_stint():
    stream = Stream()
    stream.run(50)
    stream.session = 1
    stream.pos_m = 950.0
    stream.run(100)

    laps = stream.finish()

    assert [lap.index for lap in laps] == [0, 1, 2]
    assert [lap.complete for lap in laps] == [False, False, False]


def test_another_viewed_car_is_a_new_stint():
    stream = Stream()
    stream.run(100 + 300, lap_packet_lag=1)
    stream.plid = 7
    stream.lap_count = 12  # the other car's laps are not ours
    stream.pos_m = 400.0
    stream.run(700, lap_packet_lag=1)

    laps = stream.finish()

    assert _shape(laps) == [
        (0, 0, 20, False),
        (1, 20, 80, False),
        (2, 80, 200, False),
        (3, 200, 220, False),
    ]
    (stint,) = stream.kinds("new_stint")
    assert (stint.reason, stint.before, stint.after) == ("view", 1, 7)
    assert len(stream.kinds("lap_packet")) == 2  # the jump from 1 to 12 laps is not one


def test_losing_the_viewed_car_ends_the_lap_and_its_return_does_not():
    stream = Stream()
    stream.run(100 + 300, lap_packet_lag=1)
    stream.plid = None  # IS_PLL: the driver went to the garage
    stream.lap_count = 0
    stream.run(10)
    stream.plid = 3  # back on track with a new PLID
    stream.run(200)

    laps = stream.finish()

    assert [lap.index for lap in laps] == [0, 1, 2]
    assert laps[1].ends == "new_stint" and laps[2].begins == "new_stint"
    assert [e.reason for e in stream.kinds("new_stint")] == ["view"]


def test_the_view_becoming_known_is_not_a_boundary():
    stream = Stream()
    stream.plid = None
    stream.run(30)
    stream.plid = 1
    stream.run(300, lap_packet_lag=1)

    laps = stream.finish()

    assert _shape(laps) == [(0, 0, 20, False), (1, 20, 66, False)]
    assert laps[0].lap_time_ms == 20_000


def test_a_lap_count_that_goes_back_is_a_new_stint():
    stream = Stream()
    stream.run(100 + 1000 + 300, lap_packet_lag=1)
    stream.lap_count = 0
    stream.run(100)

    laps = stream.finish()

    assert [lap.index for lap in laps] == [0, 1, 2, 3]
    (stint,) = stream.kinds("new_stint")
    assert (stint.reason, stint.before, stint.after) == ("lap_count", 2, 0)


# ---------------------------------------------------------------------------
# What makes a lap complete
# ---------------------------------------------------------------------------


def test_a_jump_of_the_ruler_inside_a_lap_makes_it_incomplete():
    """Shift+P halfway round, then out of the pits and over the line."""
    stream = Stream(insim=False)
    stream.run(100 + 400)
    stream.pos_m = 850.0  # the pit box
    stream.run(150 + 1000 + 50)

    laps = stream.finish()

    assert _shape(laps) == [
        (0, 0, 20, False),
        (1, 20, 130, False),
        (2, 130, 330, True),
        (3, 330, 340, False),
    ]
    assert laps[1].has_gap and not laps[2].has_gap


def test_a_teleport_back_past_half_the_track_cuts_but_completes_nothing():
    stream = Stream(insim=False)
    stream.run(100 + 1000 + 800)
    stream.pos_m = 100.0  # a garage early on the lap: the ruler drops 700 m
    stream.run(900 + 100)

    laps = stream.finish()

    assert _shape(laps) == [
        (0, 0, 20, False),
        (1, 20, 220, True),
        (2, 220, 380, False),  # 800 m of it
        (3, 380, 560, False),  # the other 900 m
        (4, 560, 580, False),
    ]


@pytest.mark.parametrize("insim", [False, True])
@pytest.mark.parametrize("box_m", [20.0, 300.0])
def test_a_jump_to_the_garage_is_not_a_crossing_of_the_line(insim, box_m):
    """Shift+P with more than half a lap done, into a box a little after the line.

    The ruler drops as it does at the line. The way out of the box passed for
    a lap that starts at the line and, from a box in the first twentieth of
    the track, for a complete one: it went into the averages and could be the
    reference of the delta.
    """
    stream = Stream(insim=insim)
    stream.run(100 + 1000 + 700)
    stream.time_ms += 6_000  # OutSim says nothing in the garage
    stream.pos_m = box_m
    stream.run(1000 - box_m + 1000 + 50)

    laps = stream.finish()

    assert [lap.complete for lap in laps] == [False, True, False, True, False]
    abandoned, whole = laps[2], laps[3]
    assert abandoned.has_gap and abandoned.rows == 140 + round((1000 - box_m) / STEP_M)
    assert whole.rows == 200
    assert stream.tracker.boundaries == 4


@pytest.mark.parametrize(
    ("hole_ms", "crossed"), [(0, True), (400, True), (900, True), (1500, False)]
)
def test_the_samples_around_a_crossing_are_close_in_time(hole_ms, crossed):
    """In 46 real crossings they are 10 ms apart. Some lost datagrams change nothing."""
    stream = Stream(insim=False, start_m=990.0)
    stream.run(10)
    stream.time_ms += hole_ms
    stream.run(30)

    laps = stream.finish()

    assert len(laps) == (2 if crossed else 1)
    assert laps[0].has_gap is not crossed


def test_small_steps_back_are_neither_crossings_nor_gaps():
    stream = Stream(insim=False, start_m=500.0)
    for delta in (5.0, -30.0, 5.0, -80.0, 90.0):
        stream.sample()
        stream.pos_m += delta
    stream.sample()

    (lap,) = stream.finish()

    assert lap.rows == 6 and not lap.has_gap


def test_which_laps_get_a_file():
    def lap(complete: bool, span_ms: int, rows: int = 10) -> LapRecord:
        return LapRecord(
            index=1,
            start_row=0,
            begins="finish",
            complete=complete,
            rows=rows,
            first_time_ms=0,
            last_time_ms=span_ms,
        )

    assert lap_gets_file(lap(True, 90_000), include_incomplete=False)
    assert not lap_gets_file(lap(False, 90_000), include_incomplete=False)
    assert lap_gets_file(lap(False, 1_000), include_incomplete=True)
    # A few samples past the line when the capture stopped are not a lap file.
    assert not lap_gets_file(lap(False, 900), include_incomplete=True)
    assert not lap_gets_file(lap(True, 90_000, rows=0), include_incomplete=True)


def test_a_stream_that_starts_at_the_line():
    tracker = LapTracker(first_lap_index=3, starts_at_line=True)
    for i in range(250):
        tracker.feed(LapObservation(time_ms=i * 100, ruler_m=(i * 5.0) % 1000.0))
    tracker.finish()

    assert _shape(tracker.laps) == [(3, 0, 200, True), (4, 200, 250, False)]


def test_the_packet_of_the_crossing_a_stream_starts_at_is_not_a_lap():
    """A session file that begins at the line: the IS_LAP of that crossing follows."""
    tracker = LapTracker(first_lap_index=2, starts_at_line=True)
    for i in range(260):
        tracker.feed(
            LapObservation(
                time_ms=i * 100,
                ruler_m=(i * 5.0) % 1000.0,
                session=0,
                plid=1,
                lap_count=1 if i < 2 else (2 if i < 202 else 3),
                last_lap_ms=None if i < 2 else 20_000,
            )
        )
    tracker.finish()

    assert _shape(tracker.laps) == [(2, 0, 200, True), (3, 200, 260, False)]
    assert [lap.lap_time_ms for lap in tracker.laps] == [20_000, None]


def test_an_empty_stream():
    tracker = LapTracker()
    tracker.finish()

    assert tracker.laps == [] and tracker.current is None and tracker.drain() == []


# ---------------------------------------------------------------------------
# Samples
# ---------------------------------------------------------------------------


def test_slicing_samples_gives_the_laps_and_their_official_times():
    drive = Drive(ctx=new_context())
    drive.run(100 + 2000 + 300)
    samples = drive.recorded()

    laps = slice_into_laps(samples)
    with_fragments = slice_into_laps(samples, include_out_lap=True)

    assert [(lap.lap_index, lap.start_idx, lap.end_idx) for lap in laps] == [
        (1, 20, 220),
        (2, 220, 420),
    ]
    assert [lap.lap_ms for lap in laps] == [20_000, 20_000]
    assert laps[0].samples == samples[20:220]
    assert laps[0].duration_s == 20.0 and laps[0].distance_m == 995.0
    assert [(lap.lap_index, lap.complete) for lap in with_fragments] == [
        (0, False),
        (1, True),
        (2, True),
        (3, False),
    ]


def test_the_travelled_distance_is_not_used():
    """LFS leaves ``current_lap_dist_m`` at 0 for the whole first race lap."""
    drive = Drive(ctx=None, travelled_zero=True)
    drive.run(100 + 2000 + 100)

    assert [lap.lap_index for lap in slice_into_laps(drive.recorded())] == [1, 2]


def test_samples_without_the_extended_packet_have_no_ruler():
    drive = Drive(ctx=new_context(), extended=False)
    drive.run(100 + 1000 + 100)

    laps = track_laps(drive.recorded())

    assert [lap.ends for lap in laps] == ["lap_packet", "lap_packet", "end"]
    assert [lap.rows for lap in laps] == [22, 200, 18]


def test_there_is_one_detector_of_finish_crossings():
    assert not hasattr(lap_slicer, "find_line_crossings")
    assert lap_slicer.finish_crossings.__module__ == "lfs_telemetry.telemetry.lap_position"


# ---------------------------------------------------------------------------
# The real capture: a race of the XFG at Blackwood, started from the grid
# ---------------------------------------------------------------------------


def test_the_real_session_is_cut_at_its_three_crossings(tmp_path):
    from tests.synth import real_session_csv

    session = real_session_csv()

    written = reslice_csv(session, out_dir=tmp_path, stem="real", include_out_lap=True)

    assert [(lap.lap_index, lap.start_idx, lap.end_idx, lap.complete) for _, lap, _ in written] == [
        (0, 0, 497, False),  # 68.6 m from the grid to the line
        (1, 497, 11205, True),
        (2, 11205, 21840, True),
        (3, 21840, 24188, False),
    ]
    assert written[1][1].distance_m == pytest.approx(3296.3, abs=0.5)
    assert written[2][1].duration_s == pytest.approx(106.57, abs=0.02)
