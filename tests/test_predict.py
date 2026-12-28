"""Tests for SplitPredictor (live SPB / predicted lap)."""

from __future__ import annotations

from lfs_telemetry.telemetry.predict import SplitPredictor


def _feed_lap(p: SplitPredictor, splits_ms: list[int], lap_ms: int) -> None:
    for i, cum in enumerate(splits_ms, start=1):
        p.observe_split(i, cum)
    p.observe_lap(lap_ms)


def test_first_lap_populates_all_segments():
    p = SplitPredictor(n_splits=2)
    _feed_lap(p, [28_500, 58_200], 86_500)
    assert p.best_lap_ms == 86_500
    # segments: 28.5, 29.7, 28.3
    assert p.best_segments_ms == {1: 28_500, 2: 29_700, 3: 28_300}
    assert p.spb_ms() == 86_500


def test_spb_strictly_le_actual_best():
    p = SplitPredictor(n_splits=2)
    _feed_lap(p, [28_500, 58_200], 86_500)  # lap 1
    _feed_lap(p, [28_300, 58_500], 87_100)  # lap 2: better S1, worse S2/S3
    # SPB = best S1 (28.3) + best S2 (29.7) + best S3 (28.3) = 86.3
    assert p.spb_ms() == 86_300
    assert p.spb_ms() <= p.best_lap_ms


def test_the_prediction_holds_still_between_two_splits():
    """It is the time at the last split plus the bests to come, not the clock plus them."""
    p = SplitPredictor(n_splits=2)
    _feed_lap(p, [28_500, 58_200], 86_500)
    # The second lap: split 1 in 28.0 s, half a second up on the best.
    p.observe_split(1, 28_000)

    # 28.0 + best segment 2 (29.7) + best segment 3 (28.3), whenever it is asked.
    assert p.predicted_lap_ms(elapsed_ms=28_000) == 86_000
    assert p.predicted_lap_ms(elapsed_ms=35_000) == 86_000
    assert p.predicted_lap_ms(elapsed_ms=57_000, last_split_idx=1) == 86_000


def test_the_prediction_follows_the_clock_once_a_segment_is_slower_than_its_best():
    p = SplitPredictor(n_splits=2)
    _feed_lap(p, [28_500, 58_200], 86_500)
    p.observe_split(1, 28_000)

    # 60 s into the lap and still in segment 2 (its best would have ended at
    # 57.7 s): the time so far plus the best of the segment still to come.
    assert p.predicted_lap_ms(elapsed_ms=60_000) == 60_000 + 28_300


def test_at_the_start_of_a_lap_the_prediction_is_the_sum_of_the_best_segments():
    p = SplitPredictor(n_splits=2)
    _feed_lap(p, [28_500, 58_200], 86_500)
    _feed_lap(p, [28_300, 58_500], 87_100)

    assert p.predicted_lap_ms(elapsed_ms=0) == p.spb_ms() == 86_300
    assert p.predicted_lap_ms(elapsed_ms=10_000) == 86_300


def test_predicted_falls_back_to_best_lap_when_segments_missing():
    p = SplitPredictor(n_splits=2, best_lap_ms=86_500)
    # No segments observed → the best lap, until the clock passes it.
    assert p.predicted_lap_ms(elapsed_ms=10_000) == 86_500
    assert p.predicted_lap_ms(elapsed_ms=90_000) == 90_000


def test_no_prediction_without_any_lap():
    assert SplitPredictor(n_splits=2).predicted_lap_ms(elapsed_ms=10_000) is None


def test_out_lap_sentinels_cannot_set_a_split_or_lap_record():
    p = SplitPredictor(n_splits=2)
    p.observe_split(1, 3_600_000)
    p.observe_split(2, 3_600_000)
    assert p.last_split_idx == 0
    p.observe_lap(3_600_000)
    assert p.best_lap_ms is None
    assert p.best_segments_ms == {}
    assert p.predicted_lap_ms(elapsed_ms=10_000) is None

    _feed_lap(p, [28_500, 58_200], 86_500)
    assert p.best_lap_ms == p.spb_ms() == 86_500


def test_an_untimed_crossing_drops_the_last_split_before_the_next_lap():
    p = SplitPredictor(n_splits=1)
    p.observe_split(1, 28_500)
    p.observe_lap(3_600_000)
    assert p.last_split_idx == 0
    p.observe_lap(86_500)
    assert p.best_lap_ms == 86_500
    assert p.best_segments_ms == {1: 28_500}
    assert p.spb_ms() is None


def test_a_track_without_splits_has_one_segment():
    p = SplitPredictor(n_splits=0)
    p.observe_lap(61_000)
    p.observe_lap(60_000)

    assert p.spb_ms() == 60_000
    assert p.predicted_lap_ms(elapsed_ms=5_000) == 60_000
    assert p.predicted_lap_ms(elapsed_ms=3_600_000) == 3_600_000


def test_a_lap_joined_half_way_gives_no_segment_it_did_not_time():
    """Split 2 without split 1 is a time since the start of the lap, not a segment."""
    p = SplitPredictor(n_splits=2)
    p.observe_split(2, 58_200)
    p.observe_lap(86_500)

    assert p.best_segments_ms == {3: 28_300}
    assert p.spb_ms() is None


def test_the_last_segment_needs_the_last_split_of_the_same_lap():
    p = SplitPredictor(n_splits=2)
    p.observe_split(1, 28_500)  # split 2 was missed
    p.observe_lap(86_500)

    assert p.best_segments_ms == {1: 28_500}


def test_feeding_a_split_twice_changes_nothing():
    p = SplitPredictor(n_splits=2)
    p.observe_split(1, 28_500)
    p.observe_split(1, 28_500)
    p.observe_split(2, 58_200)
    p.observe_split(1, 28_500)

    assert p.best_segments_ms == {1: 28_500, 2: 29_700}
    assert p.last_split_idx == 2


def test_observe_split_ignores_out_of_range():
    p = SplitPredictor(n_splits=2)
    p.observe_split(0, 10_000)  # invalid
    p.observe_split(3, 80_000)  # invalid (only 2 splits)
    p.observe_split(-1, 1_000)  # invalid
    p.observe_lap(-5)  # invalid
    assert p.best_segments_ms == {}
    assert p.best_lap_ms is None


def test_delta_to_best_after_split():
    p = SplitPredictor(n_splits=2)
    _feed_lap(p, [28_500, 58_200], 86_500)
    # Current lap S1 a bit slower than PB
    p.observe_split(1, 28_900)
    delta = p.delta_to_best_ms(elapsed_ms=29_000, last_split_idx=1)
    # actual cum at S1 = 28_900, best cum at S1 = 28_500 → +400
    assert delta == 400


def test_roundtrip_persistence():
    p = SplitPredictor(n_splits=3)
    _feed_lap(p, [20_000, 40_000, 60_000], 80_000)
    blob = p.to_dict()
    q = SplitPredictor.from_dict(blob)
    assert q.n_splits == 3
    assert q.best_lap_ms == 80_000
    assert q.best_segments_ms == p.best_segments_ms
    assert q.spb_ms() == 80_000


def test_reset_lap_drops_transient_only():
    p = SplitPredictor(n_splits=2)
    _feed_lap(p, [28_500, 58_200], 86_500)
    p.observe_split(1, 50_000)  # absurdly slow
    p.reset_lap()  # restart sim
    # Best segments must NOT include the absurd 50s (already worse than PB).
    assert p.best_segments_ms[1] == 28_500
    # Transient buffer cleared:
    assert p._current_splits_ms == {}


def test_the_example_of_the_module_says_what_the_code_does():
    """It promised 86 500 at 30 s, when the clock had already passed the best first segment."""
    import re

    from lfs_telemetry.telemetry import predict

    example = (predict.__doc__ or "").split("Example::")[1]
    scope: dict[str, object] = {"SplitPredictor": SplitPredictor}
    checked = 0
    for line in filter(None, (line.strip() for line in example.splitlines())):
        code, _, comment = line.partition("#")
        result = re.match(r"\s*→ ([\d_]+)", comment)
        if result is None:
            exec(code, scope)
        else:
            assert eval(code, scope) == int(result.group(1)), line
            checked += 1
    assert checked == 2
