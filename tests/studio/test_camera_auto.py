"""Drive Auto through complete spectator snapshots, with LFS confirming each cut."""

from unittest.mock import Mock

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry.studio.camera_auto import BATTLE_VIEW_S
from lfs_telemetry.studio.camera_director import CameraDirector
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.telemetry.observer_battles import BattleWatch


class _Session:
    def __init__(self, mode="race", count=4):
        self.feed = Mock()
        self.director = CameraDirector(initial_tv=False)
        self.rows = [
            {
                "plid": n,
                "name": str(n),
                "pos": n,
                "x": n,
                "y": 2,
                "speed_kmh": 155,
                "lap": 4,
                "laps_down": 0,
                "events": {},
                "stops": 0,
            }
            for n in range(1, count + 1)
        ]
        self.session = {"mode": mode, "sectors": 3, "epoch": 1}
        self.state = {"live": True, "session": self.session, "rows": self.rows, "battles": []}
        self.snap = {
            "camera_token": 8,
            "camera_allowed": True,
            "camera_target": count,
            "camera_view": 3,
        }
        self.cuts = []
        self.views = []
        self.home = 3
        self.token = 8
        self.now = 0

    def frame(self, t):
        self.now = t
        self.director.update(self.feed, self.snap, self.state, t)
        self._confirm()

    def start(self):
        self.frame(self.now)
        assert self.director.command(self.feed, {"token": 8, "auto": True}, self.now)
        self._confirm()

    def _confirm(self):
        if self.feed.request_camera.called:
            self.feed.request_camera.assert_called_once()
            token, target, view = self.feed.request_camera.call_args.args
            assert token == self.token
            if target == self.snap["camera_target"]:
                # The same car from another view: a battle seen in turns, or the start of a race.
                assert view in (2, 3, 16, 18, self.home) and view != self.snap["camera_view"]
                self.views.append((self.now, view))
            else:
                # Another car, in the view that was on before any battle.
                assert view in (255, self.home)
                self.cuts.append((self.now, target))
            if view != 255:
                self.snap["camera_view"] = view
            self.snap["camera_target"] = target
            self.feed.request_camera.reset_mock()

    def seconds(self, until):
        for t in range(self.now + 1, until + 1):
            self.frame(t)


def _pair(front, gap):
    return {"front": front, "rear": front + 1, "gap_ms": gap, "gap_s": gap / 1000}


def test_closing_pair_beats_a_steady_pair_without_reordering_the_buttons():
    session = _Session()
    session.session.update(replay=True, replay_ms=12000)
    session.state["battles"] = [_pair(1, 420), _pair(3, 990)]
    for t, gap in enumerate((990, 760, 550, 395)):
        session.state["battles"][1]["gap_ms"] = gap
        session.frame(t)
    session.start()
    assert session.snap["camera_target"] == 4
    assert [s["plid"] for s in session.director.status()["suggestions"]] == [2, 4]
    # The same two gaps after a rewind have no history of anyone catching up.
    session.frame(4)
    session.session["replay_ms"] = 5000
    session.frame(5)
    assert session.director.command(session.feed, {"token": 8, "auto": False}, 5)
    session.start()
    assert session.cuts == [(5, 2)]


def test_group_and_recent_coverage_break_ties_without_rapid_cuts():
    session = _Session(count=6)
    session.state["battles"] = [_pair(1, 500), _pair(4, 500), _pair(5, 500)]
    session.start()
    assert session.cuts == [(0, 5)]
    session.seconds(20)
    assert len(session.cuts) == 1
    session.seconds(31)
    assert len(session.cuts) == 2 and session.cuts[1][1] == 6


def test_actual_separation_breaks_ties_and_rejects_a_spurious_zero_interval():
    session = _Session(count=6)
    session.rows[1]["x"] = 48
    session.rows[3]["x"] = 14
    session.rows[5]["x"] = 9
    session.state["battles"] = [_pair(1, 0), _pair(3, 210), _pair(5, 210)]
    session.start()
    assert session.snap["camera_target"] == 6
    assert len(session.director.status()["suggestions"]) == 3


def test_sustained_attack_can_interrupt_a_routine_battle_but_a_single_spike_cannot():
    session = _Session()
    session.state["battles"] = [_pair(1, 650), _pair(3, 900)]
    session.start()
    session.seconds(6)
    session.state["battles"][1]["gap_ms"] = 0
    session.frame(6.1)
    assert session.cuts == [(0, 2)]
    session.state["battles"][1]["gap_ms"] = 120
    session.frame(7)
    session.frame(7.5)
    assert len(session.cuts) == 2 and session.cuts[-1][1] == 4


def test_a_counterattack_extends_the_exit_but_a_pit_visit_breaks_the_pair():
    session = _Session()
    a, b = session.rows[:2]
    session.state["battles"] = [_pair(1, 200)]
    session.start()
    session.seconds(12)
    a["pos"], b["pos"] = 2, 1
    session.state["battles"] = [_pair(3, 200)]
    session.seconds(15)
    a["pos"], b["pos"] = 1, 2
    session.seconds(19)
    assert session.cuts == [(0, 2)]
    a["pit"] = True
    session.frame(20)
    assert session.cuts[-1] == (20, 4)


def test_after_a_pass_stay_with_the_attacker_even_as_the_ordered_pair_disappears():
    session = _Session()
    front, rear = session.rows[:2]
    rear["int_s"] = 0.4
    watch = BattleWatch()
    for t in range(21):
        if t == 14:
            front["pos"], rear["pos"] = 2, 1
            front["int_s"], rear["int_s"] = 0.3, None
            session.rows[:2] = [rear, front]
        watch.update(session.state, t)
        session.state["battles"] = watch.camera_battles(session.snap["camera_target"])
        session.frame(t)
        if t == 2:
            session.start()
        if t == 18:
            assert session.cuts == [(2, 2)]
    assert session.cuts == [(2, 2), (19, 1)]


def test_strong_impact_can_interrupt_before_the_alert_expires_but_no_repeat():
    session = _Session()
    session.state["battles"] = [_pair(1, 400)]
    session.start()
    session.rows[2]["events"] = {"incident": "object", "impact": "strong"}
    session.seconds(11)
    assert session.cuts == [(0, 2), (2, 3)]
    session.seconds(20)
    assert session.cuts == [(0, 2), (2, 3), (12, 2)]


@pytest.mark.parametrize("grid", [True, False])
def test_only_a_witnessed_grid_start_extends_the_opening_shot(grid):
    session = _Session()
    session.director = CameraDirector(initial_tv=False, initial_auto=True)
    for row in session.rows:
        row.update(lap=1, speed_kmh=0 if grid else 45)
    session.frame(0)
    for row in session.rows:
        row["speed_kmh"] = 50
    session.state["battles"] = [_pair(1, 200)]
    session.seconds(17)
    assert bool(session.cuts) != grid
    session.seconds(19)
    assert session.cuts[-1][1] == 2


def test_finish_duel_stays_on_screen_even_if_a_backmarker_crashes():
    session = _Session()
    session.session["laps_total"] = 4
    session.rows[0]["current_sectors"] = [{"ms": 30100}, {"ms": 29000}]
    session.state["battles"] = [_pair(1, 510), _pair(3, 150)]
    session.start()
    session.seconds(4)
    session.rows[3]["events"] = {"incident": "object", "impact": "strong"}
    session.seconds(7)
    assert session.cuts == [(0, 2)]
    for car in session.rows[:2]:
        car["finished"] = True
    session.state["battles"] = []
    session.seconds(10)
    assert session.cuts[-1][1] == 4


def test_quiet_running_covers_the_field_but_ignores_retired_and_finished_cars():
    session = _Session(count=14)
    session.rows[11]["events"] = {"retired": True}
    session.rows[12]["finished"] = True
    session.start()
    session.seconds(180)
    assert {car for _, car in session.cuts} == {*range(1, 12), 14}
    assert all(t % 9 == 0 for t, _ in session.cuts)


def test_pit_entry_can_fill_a_lull_but_cannot_interrupt_a_battle():
    session = _Session()
    session.start()
    session.rows[2]["pit"] = True
    session.seconds(5)
    assert session.cuts == [(0, 1), (4, 3)]
    session.state["battles"] = [_pair(1, 300)]
    session.seconds(10)
    assert session.cuts[-1] == (10, 2)
    session.rows[3]["pit"] = True
    session.seconds(18)
    assert len(session.cuts) == 3


def _timed(mode):
    session = _Session(mode)
    leader, personal, challenger, pits = session.rows
    leader.update(best_ms=90000, best_lap_sectors_ms=[30000] * 3)
    personal.update(
        best_ms=93000,
        best_lap_sectors_ms=[31000] * 3,
        current_sectors=[{"ms": 30600}, {"ms": 30500}],
    )
    challenger.update(
        best_ms=90200,
        best_lap_sectors_ms=[30000, 30000, 30200],
        current_sectors=[{"ms": 29950}, {"ms": 30000}],
    )
    pits.update(pit=True, current_sectors=[{"ms": 25000}])
    return session


@pytest.mark.parametrize(("mode", "driver"), [("practice", 2), ("qualifying", 3)])
def test_same_splits_different_priorities_and_complete_the_lap(mode, driver):
    session = _timed(mode)
    session.start()
    assert session.cuts == [(0, driver)]
    other = session.rows[2 if driver == 2 else 1]
    other["current_sectors"] = [{"ms": 29100}, {"ms": 28900}]
    session.seconds(18)
    assert session.cuts == [(0, driver)]
    session.rows[driver - 1].update(lap=5, current_sectors=None)
    session.frame(19)
    assert session.cuts[-1] == (19, other["plid"])


def test_last_sector_pole_attempt_can_interrupt_an_early_personal_split():
    session = _timed("qualifying")
    _, personal, challenger, _ = session.rows
    personal["current_sectors"].pop()
    last = challenger.pop("current_sectors")
    session.start()
    assert session.cuts == [(0, 2)]
    challenger["current_sectors"] = last
    session.seconds(4)
    assert session.cuts[-1] == (3, 3)
    challenger["speed_kmh"] = 3
    session.seconds(7)
    assert session.cuts[-1][1] == 2


def test_stay_with_a_final_personal_sector_until_a_pole_challenger_also_reaches_it():
    session = _timed("qualifying")
    challenger = session.rows[2]
    last = challenger["current_sectors"].pop()
    first = challenger.pop("current_sectors")
    session.start()
    challenger["current_sectors"] = first
    session.seconds(13)
    assert session.cuts == [(0, 2)]
    challenger["current_sectors"].append(last)
    session.frame(14)
    assert session.cuts[-1] == (14, 3)


def test_a_stationary_pole_challenger_cannot_keep_the_camera_in_the_last_sector():
    session = _timed("qualifying")
    session.start()
    session.seconds(4)
    session.rows[2]["speed_kmh"] = 0
    session.frame(5)
    assert session.cuts == [(0, 3), (5, 2)]


@pytest.mark.parametrize("mode", ["qualifying", "practice"])
def test_equal_early_improvements_do_not_keep_the_same_driver_forever(mode):
    session = _Session(mode)
    for row in session.rows:
        row.update(best_ms=90000, best_lap_sectors_ms=[30000] * 3, current_sectors=[{"ms": 29800}])
    session.start()
    session.seconds(47)
    assert [target for _, target in session.cuts] == [1, 2, 3, 4]


@pytest.mark.parametrize("mode", ["qualifying", "practice"])
def test_opening_timed_laps_use_progress_without_inventing_a_gain(mode):
    session = _Session(mode)
    session.rows[0]["pit"] = True
    session.rows[1]["current_sectors"] = [{"ms": 31000}]
    session.rows[2]["current_sectors"] = [{"ms": 31500}, {"ms": 32000}]
    session.start()
    assert session.cuts == [(0, 3)]
    assert [s["kind"] for s in session.director.status()["suggestions"]] == ["pit"]


def test_auto_keeps_directing_when_the_car_on_air_goes_to_the_garage():
    session = _Session()
    session.start()
    session.frame(1)
    assert session.cuts == [(0, 1)]
    # IS_PLP takes the car off the track. LFS shows another one by itself.
    del session.rows[0]
    session.snap["camera_target"] = 2
    session.frame(2)
    assert session.director.status()["auto"]
    session.seconds(12)
    assert session.cuts == [(0, 1), (11, 3)] and session.director.status()["auto"]
    # TAB in the game still takes over while the previous car stays on track.
    session.snap["camera_target"] = 4
    session.frame(13)
    assert not session.director.status()["auto"]


def test_auto_picks_a_car_when_lfs_shows_none_after_one_leaves():
    session = _Session()
    session.start()
    session.frame(1)
    del session.rows[0]
    session.snap["camera_target"] = None
    session.frame(2)
    assert session.cuts == [(0, 1)] and session.director.status()["auto"]
    session.seconds(4)
    assert session.cuts == [(0, 1), (3, 2)]
    assert session.director.status()["auto"] and not session.director.status()["pending"]


# ---- Auto says why, and sees a battle from two views ----


def _said(s) -> str:
    return s.director.status()["feedback"]


def test_auto_says_why_it_shows_the_car_on_air_in_the_words_of_its_alert():
    s = _Session()
    s.start()
    s.seconds(1)
    assert s.cuts == [(0, 1)] and _said(s) == f"{tr('Auto')} · {tr('Leader')}"
    s.seconds(9)
    cover = f"{tr('Auto')} · {tr('Covering the field')}"
    assert s.cuts[-1] == (9, 2) and _said(s) == cover, "the cut says why before LFS confirms it"
    s.seconds(10)
    assert _said(s) == cover
    s.state["battles"] = [_pair(2, 400)]
    s.seconds(19)
    battle = tr("Battle for P{pos}").format(pos=2)
    assert s.cuts[-1] == (18, 3) and _said(s) == f"{tr('Auto')} · {battle} · 0.4 s"
    # A car chosen by hand ends Auto, and with it what it says.
    s.snap["camera_target"] = 4
    s.frame(20)
    assert not s.director.status()["auto"] and _said(s) == ""


def test_the_reason_stays_while_the_shot_does_even_when_its_alert_has_gone():
    s = _Session()
    s.rows[2]["events"] = {"incident": "contact", "impact": "strong"}
    s.start()
    s.seconds(1)
    reason = _said(s)
    assert s.cuts == [(0, 3)] and reason == f"{tr('Auto')} · {tr('Cars')} · {tr('Strong')} · P3"
    s.rows[2]["events"] = {}
    s.seconds(8)
    assert s.cuts == [(0, 3)] and _said(s) == reason


def test_a_first_timed_lap_and_a_finish_have_words_of_their_own():
    s = _Session("qualifying")
    s.rows[1]["current_sectors"] = [{"ms": 30_000}]
    s.start()
    s.seconds(1)
    assert s.cuts == [(0, 2)] and _said(s) == f"{tr('Auto')} · {tr('First timed lap')}"
    s = _Session()
    s.session["laps_total"] = 4
    s.rows[0]["current_sectors"] = [{"ms": 30_000}, {"ms": 30_000}]
    s.snap["camera_target"] = 3
    s.start()
    s.seconds(1)
    assert s.cuts == [(0, 1)] and _said(s) == f"{tr('Auto')} · {tr('Finish')}"


@pytest.mark.parametrize(("home", "other"), [(3, 2), (2, 3), (0, 3), (1, 3)])
def test_a_battle_is_seen_in_turns_from_the_view_that_was_on_and_from_another(home, other):
    s = _Session()
    s.snap["camera_view"] = s.home = home
    s.state["battles"] = [_pair(2, 400)]
    s.start()
    assert s.cuts == [(0, 3)]
    s.seconds(23)
    assert s.cuts == [(0, 3)]
    assert s.views == [(6, 18), (12, home), (18, other)]
    # The battle is over while it is seen from the other view: the next car is seen from the first.
    s.state["battles"] = []
    s.seconds(25)
    assert s.cuts[-1][1] != 3 and s.snap["camera_view"] == home
    assert s.views == [(6, 18), (12, home), (18, other)]


def test_another_battle_waits_for_both_views_of_the_one_on_air():
    # Seen in LFS: with several battles the cut came two seconds into the second view.
    s = _Session()
    s.state["battles"] = [_pair(3, 950)]
    s.start()
    s.seconds(2)
    s.state["battles"] = [_pair(1, 300), _pair(3, 950)]
    s.seconds(11)
    assert s.cuts == [] and s.views == [(6, 18)], "a closer battle is waiting"
    s.seconds(12)
    assert s.cuts == [(2 * BATTLE_VIEW_S, 2)] and s.snap["camera_view"] == 3


def test_the_second_view_is_never_a_glimpse_on_the_car_it_stays_with():
    s = _Session()
    s.state["battles"] = [_pair(2, 400)]
    s.start()
    s.seconds(6)
    assert s.cuts == [(0, 3)] and s.views == [(6, 18)]
    # Its battle is over a second later and the shot goes on: the view does not jump back.
    s.state["battles"] = []
    s.seconds(8)
    assert s.cuts == [(0, 3)] and s.views == [(6, 18)]
    # The next car is seen from the view that was on, as ever.
    s.seconds(12)
    assert s.cuts[-1][1] != 3 and s.snap["camera_view"] == 3 and s.views == [(6, 18)]


def test_the_second_view_goes_back_on_the_same_car_once_it_has_had_a_moment():
    s = _Session(count=2)
    s.state["battles"] = [_pair(1, 400)]
    s.start()
    s.seconds(7)
    assert s.cuts == [] and s.views == [(6, 18)]
    # The battle is over and nobody else is worth a cut: back to the first view, after a moment.
    s.state["battles"] = []
    s.rows[0]["pos"], s.rows[1]["pos"] = 2, 1
    s.seconds(9)
    assert s.views == [(6, 18)]
    s.seconds(10)
    assert s.cuts == [] and s.views == [(6, 18), (10, 3)]


def test_only_a_battle_that_goes_on_changes_the_view():
    s = _Session()
    s.start()
    s.seconds(40)
    assert len(s.cuts) > 3 and s.views == [], "a quiet shot keeps the view"
    s = _Session()
    s.state["battles"] = [_pair(2, 400)]
    s.start()
    s.seconds(5)
    s.state["battles"] = [_pair(1, 900)]
    s.seconds(6)
    assert s.cuts == [(0, 3)] and s.views == [], "its battle is over, whatever the others do"


def test_auto_keeps_a_shot_that_follows_the_car_through_every_cut():
    s = _Session(count=6)
    s.snap["camera_view"] = s.home = 16
    s.state["battles"] = [_pair(1, 500), _pair(4, 500)]
    s.start()
    s.seconds(60)
    # Its second view is for the views of LFS: from a shot of ours a battle is seen as it is.
    assert len(s.cuts) > 1 and s.views == [] and s.snap["camera_view"] == 16


def test_auto_leaves_the_view_alone_once_it_is_switched_off():
    s = _Session()
    s.state["battles"] = [_pair(2, 400)]
    s.start()
    s.seconds(7)
    assert s.views == [(6, 18)]
    assert s.director.command(s.feed, {"token": 8, "auto": False}, 7)
    s.seconds(20)
    assert s.views == [(6, 18)] and s.snap["camera_view"] == 18
    # Switched on again from a view of LFS, that view is the one to come back to.
    s.snap["camera_view"] = s.home = 2
    s.frame(20)
    assert s.director.command(s.feed, {"token": 8, "auto": True}, 20)
    s._confirm()
    s.seconds(33)
    assert s.views[-2:] == [(26, 18), (32, 2)]


def test_a_battle_takes_turns_from_low_behind_the_chaser_and_from_its_cockpit():
    s = _Session()
    s.state["battles"] = [_pair(2, 400)]
    s.start()
    s.seconds(47)
    assert s.cuts == [(0, 3)]
    # 18 is the shot of ours that follows the car close to the ground: its rival is ahead in the picture.
    assert s.views == [(6, 18), (12, 3), (18, 2), (24, 3), (30, 18), (36, 3), (42, 2)]


def test_the_start_of_a_race_is_seen_from_ahead_of_the_leader_with_the_field_behind():
    s = _Session()
    s.director = CameraDirector(initial_tv=False, initial_auto=True)
    s.snap["camera_target"] = 1
    for row in s.rows:
        row.update(lap=1, speed_kmh=0)
    s.frame(0)
    assert s.views == [], "on the grid the view is the one that was on"
    for row in s.rows:
        row["speed_kmh"] = 50
    s.seconds(17)
    # 16 is the shot of ours from ahead of the car. It lasts what the opening shot is held for.
    assert s.cuts == [] and s.views == [(1, 16)]
    s.seconds(20)
    assert s.snap["camera_view"] == 3, "the opening is over: back to the view that was on"
    # A start that nobody saw from the grid, or a car that is not the leader, keeps the view.
    late = _Session()
    late.director = CameraDirector(initial_tv=False, initial_auto=True)
    for row in late.rows:
        row.update(lap=1, speed_kmh=0)
    late.frame(0)
    for row in late.rows:
        row["speed_kmh"] = 50
    late.seconds(17)
    assert late.snap["camera_target"] == 4 and late.views == []


def test_a_cut_at_the_start_goes_to_the_other_car_in_the_view_that_was_on():
    s = _Session()
    s.director = CameraDirector(initial_tv=False, initial_auto=True)
    s.snap["camera_target"] = 1
    for row in s.rows:
        row.update(lap=1, speed_kmh=0)
    s.frame(0)
    for row in s.rows:
        row["speed_kmh"] = 50
    s.seconds(5)
    assert s.views == [(1, 16)]
    # A strong impact behind interrupts the opening: that car is not the leader, and is not seen from ahead.
    s.rows[2]["events"] = {"incident": "contact", "impact": "strong"}
    s.seconds(8)
    assert s.cuts[-1][1] == 3 and s.snap["camera_view"] == 3


def test_a_roster_change_during_the_other_view_keeps_the_view_to_go_back_to():
    """A driver who leaves renews the token of the camera, and Auto goes on with the session.

    It forgot the view it had left for the low shot, took that shot for one
    chosen by hand and kept it on every car from then on.
    """
    s = _Session()
    s.state["battles"] = [_pair(2, 400)]
    s.start()
    s.seconds(7)
    assert s.views == [(6, 18)]
    s.snap["camera_token"] = s.token = 9
    s.seconds(8)
    assert s.director.status()["auto"]
    s.state["battles"] = []
    s.seconds(40)
    assert s.snap["camera_view"] == 3


def _lost(session, plid):
    """LFS marks the positions of ``plid`` as late: its row stays, without a place."""
    row = session.rows[plid - 1]
    known = {key: row[key] for key in ("x", "y", "speed_kmh")}
    row.update(x=None, y=None, speed_kmh=None)
    return lambda: row.update(known)


def _frames(session, first, last, step=0.5):
    now = first
    while now <= last:
        session.frame(now)
        now += step


def test_a_moment_of_lag_does_not_start_the_shot_again():
    """Every late position made the shot a new one: a quiet car that lagged was never left."""
    session = _Session()
    session.start()
    session.seconds(6)
    assert session.cuts == [(0, 1)], "the leader, on air for nine seconds"
    back = _lost(session, 1)
    _frames(session, 6.5, 7.5)
    back()
    _frames(session, 8, 8.5)
    assert len(session.cuts) == 1, "one and a half of lag do not end it"
    _frames(session, 9, 10)
    assert [t for t, _ in session.cuts] == [0, 9], "nor make it any longer"


def test_a_car_that_does_not_come_back_is_left_after_two_seconds():
    session = _Session()
    session.start()
    session.seconds(3)
    _lost(session, 1)
    _frames(session, 3.5, 5)
    assert session.cuts == [(0, 1)]
    _frames(session, 5.5, 6)
    assert [t for t, _ in session.cuts] == [0, 5.5]


def test_the_battle_on_air_goes_on_in_the_same_view_when_one_of_its_cars_lags():
    session = _Session()
    session.state["battles"] = [_pair(3, 400)]
    session.start()
    until = int(BATTLE_VIEW_S) + 2
    session.seconds(until)
    view = session.snap["camera_view"]
    said = _said(session)
    assert view != session.home and session.views, "in the second view of the battle"
    assert "P3" in said

    back = _lost(session, 4)
    _frames(session, until + 0.5, until + 1.5)
    assert session.snap["camera_view"] == view and session.cuts == []
    assert _said(session) == said
    assert [s["plid"] for s in session.director.status()["suggestions"]] == [4]
    back()
    _frames(session, until + 2, until + 3)
    assert session.snap["camera_view"] == view and session.cuts == []


def test_the_view_to_go_back_to_is_not_lost_when_a_battle_ends_with_its_car_lagging():
    """The way back was given up without being sent, and the other view became the usual one."""
    session = _Session()
    session.state["battles"] = [_pair(3, 400)]
    session.start()
    until = int(BATTLE_VIEW_S) + 5
    session.seconds(until)
    assert session.snap["camera_view"] != session.home

    session.state["battles"] = []
    back = _lost(session, 4)
    _frames(session, until + 0.5, until + 1.5)
    back()
    _frames(session, until + 2, until + 14)
    assert session.snap["camera_view"] == session.home


def test_a_retired_car_is_not_one_that_lags():
    session = _Session()
    session.start()
    session.seconds(6)
    session.rows[3]["events"] = {"retired": True}
    session.frame(7)
    assert session.director._plan._lost == {}
