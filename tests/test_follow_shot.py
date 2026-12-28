"""Shots that follow a car: the free view of LFS placed again with every report of the car."""

import asyncio
import dataclasses
import math
import struct
import time
from unittest.mock import Mock

import pytest

from lfs_telemetry.studio import observer_spectator
from lfs_telemetry.studio.observer_spectator import SpectatorFeed
from lfs_telemetry.telemetry.protocol import insim as insim_module
from lfs_telemetry.telemetry.protocol.follow_shot import (
    SHOT_LEAD_S,
    SHOT_TIME_MS,
    SHOTS,
    place,
    shot_packet,
)
from lfs_telemetry.telemetry.protocol.insim import InSimClient
from lfs_telemetry.telemetry.protocol.packets import (
    FOLLOW_SHOTS,
    ISS_GAME,
    ISS_PAUSED,
    ISS_SHIFTU,
    ISS_SHIFTU_NO_OPT,
    SHOT_FRONT,
    SHOT_LOW,
    SHOT_SIDE,
    CompCar,
    build_cpp_packet,
    build_scc_packet,
)
from tests._fake_insim import FakeInSim, is_mci, is_npl, is_sta, until
from tests._wire import ISP, TINY

_CPP = struct.Struct("<4B3i3H2BfHH")
_HIDE = struct.pack("<4BHBB", 2, ISP["ISP_SFP"], 0, 0, ISS_SHIFTU_NO_OPT, 1, 0)
_SHOW = struct.pack("<4BHBB", 2, ISP["ISP_SFP"], 0, 0, ISS_SHIFTU_NO_OPT, 0, 0)
_FREE = ISS_GAME | ISS_SHIFTU


def _read(packet):
    """An IS_CPP as metres, degrees and its last four fields."""
    size, kind, req, zero, x, y, z, h, p, r, plid, cam, fov, ms, flags = _CPP.unpack(packet)
    assert (size, kind, req, zero, r) == (8, ISP["ISP_CPP"], 0, 0, 0)
    return {
        "eye": (x / 65536, y / 65536, z / 65536),
        "heading": h * 360 / 65536,
        "pitch": ((p * 360 / 65536) + 180) % 360 - 180,
        "plid": plid,
        "cam": cam,
        "fov": fov,
        "ms": ms,
        "flags": flags,
    }


def _car(x=0.0, y=0.0, z=0.0, *, heading=0.0, speed=0.0, turning=0.0, direction=None):
    return CompCar(
        node=0,
        lap=1,
        player_id=7,
        position=1,
        info=0,
        x_m=x,
        y_m=y,
        z_m=z,
        speed_ms=speed,
        direction_rad=math.radians(heading if direction is None else direction),
        heading_rad=math.radians(heading),
        ang_vel_rads=turning,
    )


def test_cpp_wire_format():
    there = build_cpp_packet(1.5, -2.25, 0.5, 90, -10, 70, 150, free=True)
    assert _CPP.unpack(there) == (
        8, ISP["ISP_CPP"], 0, 0, 98304, -147456, 32768, 16384, 63716, 0, 255, 255, 70.0, 150, 8,
    )  # fmt: skip
    back = build_cpp_packet(0, 0, 0, 0, 0, 0, 0, free=False, plid=7, view=3)
    assert _CPP.unpack(back) == (8, ISP["ISP_CPP"], 0, 0, 0, 0, 0, 0, 0, 0, 7, 3, 0.0, 0, 0)


@pytest.mark.parametrize(
    "wrong", [{"plid": 0}, {"plid": 256}, {"view": 4}, {"view": SHOT_FRONT}, {"time_ms": 70_000}]
)
def test_cpp_rejects_what_lfs_would_not_understand(wrong):
    values = {"time_ms": 0, "plid": 255, "view": 255} | wrong
    with pytest.raises(ValueError):
        build_cpp_packet(0, 0, 0, 0, 0, 60, values.pop("time_ms"), free=True, **values)


@pytest.mark.parametrize("view", FOLLOW_SHOTS)
@pytest.mark.parametrize("heading", [0.0, 90.0, 200.0, -45.0])
def test_the_eye_sits_where_the_shot_says_in_the_frame_of_the_car_and_looks_at_it(view, heading):
    shot, car = SHOTS[view], _car(120.0, -40.0, 3.0, heading=heading)
    x, y, z, look, pitch = place(car, shot, 0.0)
    # "H: heading - 0 points along Y axis", anticlockwise: a car heading h goes along (-sin h, cos h).
    ahead = -math.sin(car.heading_rad), math.cos(car.heading_rad)
    left = -ahead[1], ahead[0]
    off = x - car.x_m, y - car.y_m
    assert off[0] * ahead[0] + off[1] * ahead[1] == pytest.approx(-shot.back_m)
    assert off[0] * left[0] + off[1] * left[1] == pytest.approx(shot.left_m)
    assert z - car.z_m == pytest.approx(shot.up_m)
    # Read in LFS: the camera looks the opposite way to its heading, and a positive pitch looks down.
    flat = math.hypot(*off)
    sight = math.sin(math.radians(look)), -math.cos(math.radians(look))
    assert sight == pytest.approx((-off[0] / flat, -off[1] / flat))
    assert math.tan(math.radians(pitch)) == pytest.approx((shot.up_m - 0.6) / flat)


def test_the_three_shots_see_the_car_from_ahead_from_its_side_and_from_low_behind():
    front, side, low = (SHOTS[view] for view in (SHOT_FRONT, SHOT_SIDE, SHOT_LOW))
    assert front.back_m < -5 and abs(front.left_m) < -front.back_m, (
        "ahead: who follows is in the picture"
    )
    assert abs(side.back_m) < 1 < 4 < side.left_m < 7, "close: further away it is behind a wall"
    assert low.back_m > 4 and low.up_m < 0.6, "under the height the eye looks at: it looks up"


def test_the_eye_is_placed_for_the_car_as_it_will_be_when_lfs_gets_there():
    shot = SHOTS[SHOT_SIDE]
    still = place(_car(heading=0.0), shot, SHOT_LEAD_S)
    fast = place(_car(heading=0.0, speed=50.0), shot)
    # 50 m/s along +Y for the time that the eye trails its target by.
    assert (fast[0] - still[0], fast[1] - still[1]) == pytest.approx((0.0, 50.0 * SHOT_LEAD_S))
    assert fast[2:] == pytest.approx(still[2:])
    # The way it goes, not the way it points: a car that slides is still where it moves to.
    slide = place(_car(heading=0.0, direction=90.0, speed=50.0), shot)
    assert (slide[0] - still[0], slide[1] - still[1]) == pytest.approx((-50.0 * SHOT_LEAD_S, 0.0))
    # And it turns with the car: a quarter of a turn a second, for that time.
    turned = place(_car(heading=0.0, turning=math.pi / 2), shot)
    assert turned[3] - still[3] == pytest.approx(90.0 * SHOT_LEAD_S)
    # Seen in LFS: with 150 ms the car shook ten times a second in the picture.
    assert SHOT_TIME_MS >= 600, "several times the gap between two reports: a short time is jerky"
    assert 0.35 * SHOT_TIME_MS < SHOT_LEAD_S * 1000 < SHOT_TIME_MS, (
        "the eye trails a share of that time"
    )


def _state(target=3, view=2, *, flags=ISS_GAME):
    packet = bytearray(is_sta(view_plid=target, in_game_cam=view, flags=flags, track=b"BL1"))
    packet[12] = 2
    return bytes(packet)


def _client():
    client = InSimClient()
    client.context.connected = True
    client._writer = Mock(spec=asyncio.StreamWriter)
    client._writer.get_extra_info.return_value = ("127.0.0.1", 29999)
    client._writer.is_closing.return_value = False
    for packet in (
        _state(),
        is_npl(3, req_i=1, ucid=3, ptype=4, num_p=2),
        is_npl(7, ptype=2, num_p=2),
        is_mci(3, 7),
    ):
        client._dispatch(packet)
    return client


def _sent(client):
    sent = [call.args[0] for call in client._writer.write.call_args_list]
    client._writer.write.reset_mock()
    return sent


def _seen(client):
    camera = client.spectator_camera()
    return camera.target, camera.view


def _on_air(view=SHOT_FRONT, plid=7):
    client = _client()
    assert client.set_spectator_camera(client.spectator_camera(), plid, view)
    client._dispatch(_state(plid, 2, flags=_FREE))
    assert _seen(client) == (plid, view)
    _sent(client)
    return client


def test_a_shot_chooses_the_car_hides_the_buttons_of_the_free_view_and_goes_there_at_once():
    client = _client()
    assert _seen(client) == (3, 2)
    assert client.set_spectator_camera(client.spectator_camera(), 7, SHOT_FRONT)
    car, hide, first = _sent(client)
    assert car == build_scc_packet(7), "the car of LFS too: its name and what IS_STA says"
    assert hide == _HIDE
    there = _read(first)
    # The fake car 7 is at (7, 0, 0) and heads along +Y at 10 m/s: that much further when LFS gets there.
    on = 10 * SHOT_LEAD_S
    assert there["eye"] == pytest.approx((7 - 2.5, on + 8, 1.3), abs=3e-3)
    assert there["heading"] == pytest.approx(math.degrees(math.atan2(2.5, 8)), abs=0.01)
    assert there["pitch"] == pytest.approx(
        math.degrees(math.atan2(0.7, math.hypot(2.5, 8))), abs=0.01
    )
    assert (there["plid"], there["cam"], there["fov"], there["flags"]) == (
        255,
        255,
        60.0,
        ISS_SHIFTU,
    )
    assert there["ms"] == 0, "a cut does not fly there"


def test_the_camera_is_the_one_it_was_until_lfs_says_it_is_in_the_shot():
    client = _client()
    assert client.set_spectator_camera(client.spectator_camera(), 7, SHOT_SIDE)
    # LFS may tell of the car first and of the free view after: nobody chose what is in between.
    client._dispatch(_state(7, 2))
    assert _seen(client) == (3, 2)
    client._dispatch(_state(7, 2, flags=_FREE))
    assert _seen(client) == (7, SHOT_SIDE)
    assert client.spectator_camera().choices == {3, 7}, "a shot of ours is still a camera to direct"


def test_every_report_of_its_car_moves_the_eye_smoothly():
    client = _on_air(SHOT_LOW)
    client._dispatch(is_mci(3, 7))
    (held,) = _sent(client)
    there = _read(held)
    assert there["ms"] == SHOT_TIME_MS and there["flags"] == ISS_SHIFTU and there["fov"] == 70.0
    assert there["eye"] == pytest.approx((7 + 1.8, 10 * SHOT_LEAD_S - 6, 0.45), abs=3e-3)
    # A report without its car moves nothing.
    client._dispatch(is_mci(3))
    assert _sent(client) == []


def test_another_car_keeps_the_shot_and_is_a_cut():
    client = _on_air(SHOT_FRONT)
    assert client.set_spectator_camera(client.spectator_camera(), 3, 255)
    car, first = _sent(client)
    assert car == build_scc_packet(3)
    assert _read(first)["ms"] == 0 and _read(first)["eye"][0] == pytest.approx(3 - 2.5, abs=1e-4)
    client._dispatch(_state(3, 2, flags=_FREE))
    assert _seen(client) == (3, SHOT_FRONT)
    client._dispatch(is_mci(3, 7))
    (held,) = _sent(client)
    assert _read(held)["ms"] == SHOT_TIME_MS and _read(held)["eye"][0] == pytest.approx(
        3 - 2.5, abs=1e-4
    )


def test_another_shot_on_the_same_car_stays_in_the_free_view():
    client = _on_air(SHOT_FRONT)
    assert client.set_spectator_camera(client.spectator_camera(), 7, SHOT_LOW)
    (first,) = _sent(client)
    assert _read(first)["fov"] == 70.0 and _read(first)["ms"] == 0
    assert _seen(client) == (7, SHOT_LOW)


def test_a_view_of_lfs_ends_the_shot_and_gives_the_buttons_back():
    client = _on_air(SHOT_FRONT)
    assert client.set_spectator_camera(client.spectator_camera(), 3, 3)
    (leave,) = _sent(client)
    assert leave[:8] == _SHOW
    back = _read(leave[8:])
    assert (back["plid"], back["cam"], back["flags"], back["ms"]) == (3, 3, 0, 0)
    # Half way out it is still the shot it was; then the view of LFS, and no more places.
    assert _seen(client) == (7, SHOT_FRONT)
    client._dispatch(_state(3, 3))
    assert _seen(client) == (3, 3)
    client._dispatch(is_mci(3, 7))
    assert _sent(client) == []


def test_leaving_the_free_view_inside_lfs_gives_it_back_for_good():
    client = _on_air(SHOT_SIDE)
    # ESC in the game: LFS is in a car view again. The first second is that of the way in.
    client._dispatch(_state(7, 2))
    client.poll_spectator(time.monotonic())
    client._dispatch(is_mci(3, 7))
    assert [p[1] for p in _sent(client)].count(ISP["ISP_CPP"]) == 1
    client.poll_spectator(time.monotonic() + 1.5)
    assert _SHOW in _sent(client)
    assert _seen(client) == (7, 2)
    client._dispatch(is_mci(3, 7))
    assert _sent(client) == [], "the next place would bring the free view back against the user"


def test_a_free_view_that_is_not_a_shot_of_ours_is_still_nobody_s_camera():
    client = _client()
    client._dispatch(_state(3, 2, flags=_FREE))
    camera = client.spectator_camera()
    assert (camera.target, camera.view, camera.choices) == (None, None, frozenset())
    client._dispatch(is_mci(3, 7))
    assert _sent(client) == []


def test_the_shot_is_let_go_when_the_connection_ends_and_never_held_on_another():
    client = _on_air(SHOT_LOW)
    client.release_shot()
    (leave,) = _sent(client)
    assert leave[:8] == _SHOW and _read(leave[8:])["flags"] == 0
    assert (_read(leave[8:])["plid"], _read(leave[8:])["cam"]) == (255, 255)
    client.release_shot()
    assert _sent(client) == []
    held = _on_air(SHOT_LOW)
    held._connected(Mock(), held._writer)
    _sent(held)
    held._dispatch(is_mci(3, 7))
    assert [p for p in _sent(held) if p[1] == ISP["ISP_CPP"]] == []


def test_the_eye_is_put_at_the_height_the_car_will_have():
    shot = SHOTS[SHOT_FRONT]
    level = place(_car(z=3.0), shot)
    rising = place(_car(z=3.0), shot, climb_ms=2.5)
    assert level[2] == pytest.approx(3.0 + shot.up_m)
    assert rising[2] - level[2] == pytest.approx(2.5 * SHOT_LEAD_S)
    assert rising[:2] == level[:2] and rising[3:] == level[3:], "only its height"
    assert place(_car(z=3.0), shot, climb_ms=-2.5)[2] < level[2]
    # Seen in LFS at the start of a race on Blackwood: up a slope of four in a hundred at
    # 200 km/h, the eye of the front shot was under the road. This is how much lower it
    # stayed than the car, and how much higher the road is where it stands.
    slope, speed = 0.04, 200 / 3.6
    assert slope * speed * SHOT_LEAD_S + slope * -shot.back_m > shot.up_m


def test_a_shot_follows_the_climb_of_its_car_from_one_report_to_the_next(monkeypatch):
    clock = [100.0]
    monkeypatch.setattr(insim_module.time, "monotonic", lambda: clock[0])
    client = _on_air(SHOT_FRONT)
    up = SHOTS[SHOT_FRONT].up_m

    def eye_after(seconds, z, plid=7):
        clock[0] += seconds
        car = _car(float(plid), 0.0, z, speed=10.0)
        client._hold_shot(car if plid == 7 else dataclasses.replace(car, player_id=plid))
        (packet,) = _sent(client)
        return _read(packet)["eye"][2]

    assert eye_after(0.1, 5.0) == pytest.approx(5.0 + up + 25.0 * SHOT_LEAD_S, abs=1e-3), (
        "from the report it was cut with: half of fifty metres a second"
    )
    # Two metres a second from here on: half of what it was and half of what the last two say.
    assert eye_after(0.1, 5.2) == pytest.approx(5.2 + up + 13.5 * SHOT_LEAD_S, abs=1e-3)
    assert eye_after(0.1, 5.4) == pytest.approx(5.4 + up + 7.75 * SHOT_LEAD_S, abs=1e-3)
    # One report in two pieces, or one that was missed, says nothing of the climb.
    assert eye_after(0.01, 5.5) == pytest.approx(5.5 + up, abs=1e-3)
    assert eye_after(0.1, 5.7) == pytest.approx(5.7 + up + 1.0 * SHOT_LEAD_S, abs=1e-3)
    assert eye_after(2.0, 9.0) == pytest.approx(9.0 + up, abs=1e-3)
    # Nor does the height of the car that was on camera before a cut.
    clock[0] += 0.1
    client._dispatch(_state(7, 2, flags=_FREE))
    client._dispatch(is_mci(3, 7))
    _sent(client)
    assert client.set_spectator_camera(client.spectator_camera(), 3, 255)
    _car_of_lfs, cut = _sent(client)
    assert _read(cut)["eye"][2] == pytest.approx(up, abs=1e-3) and _read(cut)["ms"] == 0
    assert eye_after(0.1, 0.3, plid=3) == pytest.approx(0.3 + up + 1.5 * SHOT_LEAD_S, abs=1e-3)


def test_the_feed_takes_a_shot_as_one_more_view_and_nothing_else():
    feed, client = SpectatorFeed("127.0.0.1", 29999), _client()
    feed._publish(client, {})
    token = feed.take()["camera_token"]
    assert not feed.request_camera(token, 7, 20)
    assert not feed.request_camera(token, 7, 4)
    assert not feed.request_camera(token, 0, SHOT_FRONT)
    assert feed.request_camera(token, 7, SHOT_FRONT)
    _sent(client)
    feed._publish(client, {})
    assert [p[1] for p in _sent(client)] == [ISP["ISP_SCC"], ISP["ISP_SFP"], ISP["ISP_CPP"]]
    client._dispatch(_state(7, 2, flags=_FREE))
    feed._publish(client, {})
    frame = feed.take()
    assert (frame["camera_target"], frame["camera_view"], frame["camera_allowed"]) == (
        7,
        SHOT_FRONT,
        True,
    )


async def test_stopping_the_feed_takes_lfs_out_of_the_free_view(monkeypatch):
    monkeypatch.setattr(observer_spectator, "_LAST_WORDS_S", 0.6)

    def state(target=3, flags=ISS_GAME):
        return _state(target, 2, flags=flags)

    players = [is_npl(3, req_i=1, ucid=3, ptype=4, num_p=2), is_npl(7, req_i=1, ptype=2, num_p=2)]
    async with FakeInSim(
        on_tiny={
            TINY["TINY_SST"]: lambda _: [state()],
            TINY["TINY_NPL"]: lambda _: [*players, is_mci(3, 7)],
        }
    ) as lfs:
        feed = SpectatorFeed("127.0.0.1", lfs.port)
        feed.start()
        try:
            conn = await lfs.connection(0)
            frame = {}

            def seen(**wanted):
                frame.update(feed.take() or {})
                return all(frame.get(k) == v for k, v in wanted.items())

            def places():
                return [_read(p) for p in conn.received if p[1] == ISP["ISP_CPP"]]

            await until(lambda: seen(camera_allowed=True, camera_target=3, camera_view=2))
            assert feed.request_camera(frame["camera_token"], 7, SHOT_SIDE)
            await until(places)
            assert places()[0]["flags"] == ISS_SHIFTU
            await conn.send(state(7, _FREE), is_mci(3, 7))
            await until(lambda: seen(camera_target=7, camera_view=SHOT_SIDE))
        finally:
            feed.stop()
        # Nobody would move that camera again: LFS goes back to the view of the car it had.
        await until(lambda: places()[-1]["flags"] == 0)
        assert (places()[-1]["plid"], places()[-1]["cam"]) == (255, 255)
        assert _SHOW in conn.received
        # Seen in LFS: it ignores what a connection sends in its last moment, and the
        # game stayed in the free view. The connection outlives its last words.
        await asyncio.sleep(0.15)
        assert not conn.closed.is_set()
        await asyncio.wait_for(conn.closed.wait(), 5.0)


def test_a_report_of_the_car_does_not_bring_back_the_free_view_that_esc_left():
    """LFS says it has left the free view, and the car reports before its state is looked at again.

    The place sent for that report would put the free view back. Seen in LFS:
    it ignores ESC while a shot keeps its camera moving, and obeys it between
    two moves, as in a pause.
    """
    client = _on_air(SHOT_SIDE)
    view, plid, since = client._shot
    client._shot = view, plid, since - 1.5
    client._dispatch(_state(7, 2))
    client._dispatch(is_mci(3, 7))
    sent = _sent(client)
    assert ISP["ISP_CPP"] not in [packet[1] for packet in sent]
    assert _SHOW in sent
    assert _seen(client) == (7, 2)
    client._dispatch(is_mci(3, 7))
    assert _sent(client) == []


def test_a_game_that_stands_still_holds_the_eye_where_the_car_is():
    """A replay in pause still reports its cars, with the speed they had: nothing moves, nothing leads."""
    client = _on_air(SHOT_LOW)
    client._dispatch(_state(7, 2, flags=_FREE | ISS_PAUSED))
    client._dispatch(is_mci(3, 7))
    (held,) = _sent(client)
    assert _read(held)["eye"] == pytest.approx((7 + 1.8, -6, 0.45), abs=3e-3)
    # A slow replay is not a pause. Measured in LFS: it slows the move of its camera with the
    # game, and with a shorter lead the eye fell ten and sixteen metres behind the car.
    slow = bytearray(
        is_sta(view_plid=7, in_game_cam=2, flags=_FREE, track=b"BL1", replay_speed=0.25)
    )
    slow[12] = 2
    client._dispatch(bytes(slow))
    client._dispatch(is_mci(3, 7))
    (held,) = _sent(client)
    assert _read(held)["eye"] == pytest.approx((7 + 1.8, 10 * SHOT_LEAD_S - 6, 0.45), abs=3e-3)


def test_the_eye_does_not_lead_a_car_of_a_game_that_stands_still():
    led = place(_car(speed=40.0), SHOTS[SHOT_SIDE])
    here = place(_car(speed=40.0), SHOTS[SHOT_SIDE], 0.0)
    assert led[1] - here[1] == pytest.approx(40.0 * SHOT_LEAD_S)
    still = _read(shot_packet(_car(speed=40.0), SHOT_SIDE, cut=True, still=True))
    assert still["eye"][1] == pytest.approx(here[1], abs=3e-3)
    moving = _read(shot_packet(_car(speed=40.0), SHOT_SIDE, cut=True))
    assert moving["eye"][1] == pytest.approx(led[1], abs=3e-3)


class _Leaving:
    """A client of LFS as the feed uses it when it ends, with a shot on air or without one."""

    def __init__(self, shot: bool, answers_after: int | None) -> None:
        self.shot, self.answers_after, self.asked, self.calls = shot, answers_after, 0, []

    def release_replay_speed(self) -> None:
        self.calls.append("speed")

    def release_shot(self) -> bool:
        self.calls.append("shot")
        return self.shot

    def back_in_a_car_view(self) -> bool:
        self.asked += 1
        return self.answers_after is not None and self.asked >= self.answers_after

    def update_spectator_hud(self, active: bool, _now: float) -> None:
        self.calls.append(("panels", active, self.asked))


async def test_the_panels_are_given_back_once_lfs_has_left_the_free_view_of_a_shot(monkeypatch):
    """Seen in LFS: stopped with a shot on air, the game kept the tyres panel that Studio had put up.

    From inside the free view the panels are left alone, and they were given
    back first and the shot let go after: nobody asked again.
    """
    monkeypatch.setattr(observer_spectator, "_SHOT_EXIT_S", 5.0)
    feed = SpectatorFeed("127.0.0.1", 29999)
    client = _Leaving(shot=True, answers_after=3)
    await feed._give_back(client)
    assert client.calls == ["speed", "shot", ("panels", False, 3)], "after LFS said so, not before"
    # Without a shot there is nothing to wait for.
    client = _Leaving(shot=False, answers_after=None)
    await feed._give_back(client)
    assert client.calls == ["speed", "shot", ("panels", False, 0)]


async def test_a_game_that_does_not_answer_does_not_keep_the_feed_from_ending(monkeypatch):
    monkeypatch.setattr(observer_spectator, "_SHOT_EXIT_S", 0.05)
    feed = SpectatorFeed("127.0.0.1", 29999)
    client = _Leaving(shot=True, answers_after=None)
    await feed._give_back(client)
    assert client.calls[:2] == ["speed", "shot"] and client.calls[2][:2] == ("panels", False)
    assert client.asked > 1


def test_lfs_is_back_in_a_car_view_when_it_says_so_and_a_shot_let_go_is_told_of():
    client = _on_air(SHOT_LOW)
    assert not client.back_in_a_car_view()
    assert client.release_shot() is True
    assert not client.back_in_a_car_view(), "told to leave, and still to say that it has"
    client._dispatch(_state(7, 2))
    assert client.back_in_a_car_view()
    assert client.release_shot() is False, "no shot to let go"
