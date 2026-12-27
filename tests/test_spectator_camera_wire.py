"""Exercise spectator controls against the same fake TCP server as capture."""

import asyncio
import struct
import time
from unittest.mock import Mock

import pytest

from lfs_telemetry.studio.observer_spectator import SpectatorFeed
from lfs_telemetry.telemetry.protocol.insim import InSimClient
from lfs_telemetry.telemetry.protocol.packets import (
    ISS_DIALOG,
    ISS_FRONT_END,
    ISS_GAME,
    ISS_MULTI,
    ISS_PAUSED,
    ISS_REPLAY,
    ISS_SHIFTU,
    ISS_VIEW_OVERRIDE,
    InSimNewConnection,
    InSimPlayerTelepit,
    InSimTakeOverCar,
    build_scc_packet,
)
from tests._fake_insim import FakeInSim, is_mci, is_npl, is_pll, is_rst, is_sta, until
from tests._wire import ISP, TINY


def _state(target=3, view=2, *, flags=ISS_GAME, count=2, req=0, track=b"BL1", speed=1.0):
    packet = bytearray(
        is_sta(
            view_plid=target,
            in_game_cam=view,
            flags=flags,
            req_i=req,
            track=track,
            replay_speed=speed,
        )
    )
    packet[12] = count
    return bytes(packet)


def _remote(plid, *, ucid=None):
    return is_npl(plid, req_i=1, ucid=ucid or plid, ptype=4, num_p=2)


@pytest.mark.parametrize("view", [0, 1, 2, 3, 255])
def test_scc_wire_format(view):
    assert build_scc_packet(7, view) == bytes([2, ISP["ISP_SCC"], 0, 0, 7, view, 0, 0])


@pytest.mark.parametrize(
    ("plid", "view"),
    [(0, 1), (255, 0), (-1, 2), (3, 4), (3, 5), (3, 256), (False, 1), (3, True), (3.0, 1)],
)
def test_scc_rejects_unknown_views_and_missing_targets(plid, view):
    with pytest.raises(ValueError):
        build_scc_packet(plid, view)


async def test_mid_race_spectator_uses_one_connection_and_waits_for_real_camera_confirmation():
    async with FakeInSim(
        on_tiny={
            TINY["TINY_SST"]: lambda _: [_state()],
            TINY["TINY_NPL"]: lambda _: [
                _remote(3),
                is_npl(7, req_i=1, ptype=2, num_p=2),
                is_mci(3, 7),
            ],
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

            await until(lambda: seen(camera_allowed=True, camera_target=3, camera_view=2))
            token = frame["camera_token"]
            assert 0 < token < 2**53
            assert not feed.request_camera(token, 99)
            assert not feed.request_camera(token, 7, 4)
            assert not feed.request_camera(token, 7, 5)
            assert not feed.request_camera(token - 1, 7)
            assert feed.request_camera(token, 7, 3)

            def camera_packets():
                return [p for p in conn.received if p[1] == ISP["ISP_SCC"]]

            await until(camera_packets)
            assert seen(camera_target=3)
            await conn.send(_state(7, 3), is_mci(7, 3))
            await until(lambda: seen(camera_target=7, camera_view=3, camera_token=token))
            await conn.send(is_npl(3, ptype=0, ucid=3, num_p=2), _state(7, 3))
            await until(lambda: seen(camera_allowed=False))
            assert not feed.request_camera(token, 7)
            assert camera_packets() == [build_scc_packet(7, 3)]
            assert len(lfs.connections) == 1
        finally:
            feed.stop()


def _client(peer="127.0.0.1"):
    client = InSimClient()
    client.context.connected = True
    client._writer = Mock(spec=asyncio.StreamWriter)
    client._writer.get_extra_info.return_value = (peer, 29999)
    client._writer.is_closing.return_value = False
    for packet in (_state(), _remote(3), is_npl(7, ptype=2, num_p=2), is_mci(3, 7)):
        client._dispatch(packet)
    return client


def _rip(ms=70_010, req=1, *, paused=True, name=b"race", error=0):
    return struct.pack(
        "<8BII64s", 20, ISP["ISP_RIP"], req, error, 1, int(paused), 0, 0, ms, 3_092_521, name
    )


def _paused_replay():
    client = _client()
    client._dispatch(_state(flags=ISS_GAME | ISS_PAUSED))
    client.poll_spectator(time.monotonic())
    client._dispatch(_rip())
    return client


def _sent(client):
    return [call.args[0] for call in client._writer.write.call_args_list]


def _frame(feed, client):
    feed._publish(client, {})
    return feed.take()


def _controls(client):
    feed = SpectatorFeed("127.0.0.1", 29999)
    frame = _frame(feed, client)
    return feed, frame["camera_replay"]["token"]


def _playback_commands(client):
    return [p for p in _sent(client) if p[1] == ISP["ISP_RIP"]]


def _verify(client, *, paused=True, ms=70_010, rip_first=False):
    req = _sent(client)[-1][2]
    assert [packet[2:] for packet in _sent(client)[-2:]] == [
        bytes([req, TINY["TINY_SST"]]),
        bytes([req, TINY["TINY_RIP"]]),
    ]
    assert req > 4
    pair = [
        _state(flags=ISS_GAME | (ISS_PAUSED if paused else 0), req=req),
        _rip(ms=ms, paused=paused, req=req),
    ]
    sent = _sent(client)
    client._dispatch(pair[int(rip_first)])
    assert _sent(client) == sent
    client._dispatch(pair[int(not rip_first)])


@pytest.mark.parametrize(
    ("ms", "paused"), [(0, True), (61_200, False), (170_010, True), (3_092_521, False)]
)
def test_replay_seek_preserves_token_but_rebuilds_grid_and_timing_on_final_reply(ms, paused):
    client, feed = _paused_replay(), SpectatorFeed("127.0.0.1", 29999)
    ctx = client.context
    generation = ctx.session_generation
    ctx.last_lap_ms[3] = 68_000
    frame = _frame(feed, client)
    assert not frame["camera_allowed"]
    token = frame["camera_replay"]["token"]
    assert frame["camera_replay"] == {
        "token": token,
        "position_ms": 70_010,
        "length_ms": 3_092_521,
        "paused": True,
        "busy": False,
        "speed": 1.0,
    }
    assert frame["spectator_replay_ms"] == 70_010
    assert frame["spectator_replay_length_ms"] == 3_092_521
    feed._publish(client, {})  # A pre-click frame awaits delivery.
    assert feed.request_replay(token, ms, paused)
    assert feed.take() is None
    assert not feed.request_replay(token, 0, False)
    pending = _frame(feed, client)
    assert pending["spectator_seeking"]
    assert pending["camera_replay"]["busy"] and pending["skin_token"] is None
    assert not client.request_replay_skins(frame["skin_token"])
    assert not feed.request_replay(token, 0, False)
    probe = _sent(client)[-1][2]
    _verify(client, rip_first=paused)
    (command,) = _playback_commands(client)
    req = command[2]
    assert req != probe
    assert command == struct.pack(
        "<8BII64s", 20, ISP["ISP_RIP"], req, 0, 1, int(paused), 0, 0, ms, 0, b""
    )
    client._dispatch(_rip(ms, req=probe, paused=paused))
    assert _frame(feed, client)["camera_replay"]["busy"]
    assert ctx.last_lap_ms and client.replay_ms == 70_010
    client._dispatch(_rip(ms, req=req, paused=paused))
    assert ctx.session_generation == generation + 1 and not ctx.last_lap_ms
    assert not ctx.players and not ctx.last_mci and client.replay_ms == ms
    assert _sent(client)[-1][3] == TINY["TINY_MCI"]
    recovered = _frame(feed, client)
    assert recovered["camera_replay"] is None and not recovered["spectator_seeking"]
    assert recovered["spectator_confirmed_seek_ms"] == ms
    for packet in (
        _state(flags=ISS_GAME | (ISS_PAUSED if paused else 0)),
        _remote(3),
        _remote(7),
        is_mci(3, 7),
    ):
        client._dispatch(packet)
    confirmed = _frame(feed, client)["camera_replay"]
    assert confirmed["token"] == token and confirmed["position_ms"] == ms
    assert confirmed["paused"] == paused and not confirmed["busy"]


def test_play_pause_uses_confirmed_current_position_and_keeps_lap_timing():
    client = _paused_replay()
    feed, token = _controls(client)
    client.context.last_lap_ms[3] = 60_000
    for paused, actual in ((False, 70_010), (True, 70_350)):
        assert feed.request_replay(token, None, paused)
        pending = _frame(feed, client)
        assert pending["camera_replay"]["busy"] and not pending["spectator_seeking"]
        _verify(client, ms=actual, paused=not paused)
        command = _playback_commands(client)[-1]
        assert struct.unpack_from("<I", command, 8)[0] == actual
        assert command[5] == int(paused) and not any(command[12:])
        client._dispatch(_state(flags=ISS_GAME | (ISS_PAUSED if paused else 0)))
        client._dispatch(_rip(actual, req=command[2], paused=paused, error=1))
        current = _frame(feed, client)["camera_replay"]
        assert current["token"] == token and current["paused"] == paused
        assert not current["busy"] and current["position_ms"] == actual
        assert client.context.last_lap_ms == {3: 60_000}


def _rt(speed):
    return struct.pack("<4B64s", 17, ISP["ISP_MST"], 0, 0, b"/rt " + speed)


_ASK_STATE = bytes([1, ISP["ISP_TINY"], 1, TINY["TINY_SST"]])


def test_slow_motion_sends_one_fixed_command_and_shows_what_lfs_reports():
    client = _paused_replay()
    client._dispatch(_state())
    client._dispatch(_rip(paused=False))
    feed, token = _controls(client)
    client._writer.write.reset_mock()
    for speed, text in ((0.5, b"0.5"), (0.25, b"0.25"), (1.0, b"1")):
        assert feed.request_speed(token, speed)
        before = _frame(feed, client)["camera_replay"]["speed"]
        assert before != speed  # LFS has not answered yet
        assert _sent(client) == [_rt(text), _ASK_STATE]
        client._writer.write.reset_mock()
        client._dispatch(_state(speed=speed))
        current = _frame(feed, client)
        assert current["camera_replay"]["speed"] == speed
        assert current["camera_replay"]["token"] == token
        assert not current["camera_replay"]["busy"] and not current["spectator_seeking"]
        assert _sent(client) == []
    # F2 and F3 in the game show up as well.
    client._dispatch(_state(speed=2.0))
    assert _frame(feed, client)["camera_replay"]["speed"] == 2.0


def test_slow_motion_rejects_other_speeds_replays_and_moments():
    client = _paused_replay()
    feed, token = _controls(client)
    client._writer.write.reset_mock()
    for bad in ((token, 0.3), (token, 0), (token, 2), (token + 1, 0.5), (0, 0.5)):
        assert not feed.request_speed(*bad)
        assert not client.set_replay_speed(*bad)
    feed._camera_at -= 1
    assert not feed.request_speed(token, 0.5)  # the page shows an old frame
    _frame(feed, client)
    # Neither before nor after a search that is still under way.
    assert feed.request_replay(token, 20_000, True)
    assert not feed.request_speed(token, 0.5)
    assert _frame(feed, client)["camera_replay"]["busy"]
    assert not feed.request_speed(token, 0.5)
    assert not client.set_replay_speed(token, 0.5)
    assert not [p for p in _sent(client) if p[1] == ISP["ISP_MST"]]
    feed.stop()
    assert not feed.request_speed(token, 0.5)


@pytest.mark.parametrize(
    "change",
    [
        _state(flags=ISS_GAME | ISS_MULTI),
        _state(flags=ISS_GAME | ISS_REPLAY),
        _state(flags=ISS_FRONT_END),
        is_npl(3, ptype=0),
        _rip(name=b"other"),
        _rip(error=4, name=b""),
    ],
)
def test_slow_motion_never_reaches_another_session(change):
    client = _paused_replay()
    feed, token = _controls(client)
    assert feed.request_speed(token, 0.5)
    client._dispatch(change)
    client._writer.write.reset_mock()
    _frame(feed, client)
    assert not [p for p in _sent(client) if p[1] == ISP["ISP_MST"]]


def test_a_state_from_before_the_command_is_asked_for_once_more(monkeypatch):
    client = _paused_replay()
    feed, token = _controls(client)
    assert feed.request_speed(token, 0.5)
    _frame(feed, client)
    client._dispatch(_state(flags=ISS_GAME | ISS_PAUSED, req=1))  # still the old speed
    client._writer.write.reset_mock()
    client.poll_spectator(time.monotonic() + 5)
    assert _ASK_STATE in _sent(client)
    client._dispatch(_state(flags=ISS_GAME | ISS_PAUSED, req=1, speed=0.5))
    client.context._state_at += 1
    client._writer.write.reset_mock()
    client.poll_spectator(time.monotonic() + 10)
    assert _sent(client) and _ASK_STATE not in _sent(client)


@pytest.mark.parametrize("answered", [True, False])
def test_losing_the_permission_ends_the_slow_motion_started_here(answered):
    client = _paused_replay()
    feed, token = _controls(client)
    feed.release_speed()
    client._writer.write.reset_mock()
    _frame(feed, client)
    assert _sent(client) == []  # it was never slow
    assert feed.request_speed(token, 0.25)
    _frame(feed, client)
    if answered:
        client._dispatch(_state(flags=ISS_GAME | ISS_PAUSED, speed=0.25))
    client._writer.write.reset_mock()
    feed.release_speed()
    _frame(feed, client)
    assert _sent(client) == [_rt(b"1"), _ASK_STATE]
    feed.release_speed()
    _frame(feed, client)
    assert len(_sent(client)) == 2  # only once
    # A request still in the queue goes no further than the permission.
    assert feed.request_speed(token, 0.5)
    feed.release_speed()
    _frame(feed, client)
    assert len(_sent(client)) == 2


def test_a_speed_chosen_in_the_game_afterwards_is_left_alone():
    client = _paused_replay()
    feed, token = _controls(client)
    assert feed.request_speed(token, 0.5)
    _frame(feed, client)
    client._dispatch(_state(flags=ISS_GAME | ISS_PAUSED, speed=2.0))
    client.context._state_at += 1
    client._writer.write.reset_mock()
    client.release_replay_speed()
    assert _sent(client) == []


async def test_closing_the_observer_leaves_the_replay_at_normal_speed():
    def commands(conn):
        return [p for p in conn.received if p[1] == ISP["ISP_MST"]]

    def state(req):
        # LFS goes on reporting the speed that it was last given.
        slow = commands(lfs.connections[0])[-1:] == [_rt(b"0.5")]
        return [_state(req=req, speed=0.5 if slow else 1.0)]

    async with FakeInSim(
        on_tiny={
            TINY["TINY_SST"]: state,
            TINY["TINY_NPL"]: lambda _: [_remote(3), _remote(7), is_mci(3, 7)],
            TINY["TINY_RIP"]: lambda req: [_rip(req=req, paused=False), is_mci(3, 7)],
        }
    ) as lfs:
        feed = SpectatorFeed("127.0.0.1", lfs.port)
        feed.start()
        try:
            conn = await lfs.connection(0)
            frame = {}

            def ready():
                frame.update(feed.take() or {})
                replay = frame.get("camera_replay")
                return bool(replay) and feed.request_speed(replay["token"], 0.5)

            def asked():
                return sum(
                    p[1] == ISP["ISP_TINY"] and p[3] == TINY["TINY_SST"] for p in conn.received
                )

            await until(ready)
            await until(lambda: commands(conn) == [_rt(b"0.5")])
            # Stay in slow motion until LFS has said so again: what it says along
            # with the command can still be of the frame before, and a speed that
            # LFS reports later is taken for one chosen in the game.
            before = asked()
            await until(lambda: asked() > before)
            for _ in range(2):
                await until(lambda: feed.take() is not None)
        finally:
            feed.stop()
        await until(conn.closed.is_set)
        assert commands(conn) == [_rt(b"0.5"), _rt(b"1")]


@pytest.mark.parametrize("cancel", ["cancel_replay", "cancel_camera", "stop"])
@pytest.mark.parametrize("verifying", [True, False])
def test_playback_cancel_works_before_and_during_verification(cancel, verifying):
    client = _paused_replay()
    feed, token = _controls(client)
    assert feed.request_replay(token, 10_000, True)
    if verifying:
        _frame(feed, client)
    getattr(feed, cancel)()
    if verifying:
        _verify(client)
    assert not _frame(feed, client)["spectator_seeking"]
    assert not _playback_commands(client)


def test_replay_controls_validate_the_displayed_command_connection_and_clock():
    client = _paused_replay()
    feed, token = _controls(client)
    for bad in (
        (token, True, True),
        (token, 1.0, False),
        (token, -1, True),
        (token, 3_092_522, False),
        (token, None, 1),
        (True, 30, True),
        (token + 1, 30, True),
    ):
        assert not feed.request_replay(*bad)
    feed._camera_at -= 1
    assert not feed.request_replay(token, 0, True)
    assert _frame(feed, client)["camera_replay"]
    assert feed.request_replay(token, 0, True)
    feed._camera_at -= 1
    before = _sent(client)
    _frame(feed, client)
    assert _sent(client) == before
    client._replay_at -= 4
    assert _frame(feed, client)["camera_replay"] is None
    assert _frame(feed, _paused_replay())["camera_replay"]["token"] != token
    assert not feed.request_replay(token, 0, True)
    client.context.mark_disconnected()
    frame = _frame(feed, client)
    assert frame["camera_replay"] is None and "spectator_replay_ms" not in frame


@pytest.mark.parametrize(
    "change",
    [
        _state(0, flags=ISS_GAME | ISS_PAUSED),
        _state(7, flags=ISS_GAME | ISS_PAUSED),
        _state(flags=ISS_GAME | ISS_PAUSED | ISS_MULTI),
        _state(flags=ISS_GAME | ISS_PAUSED | ISS_REPLAY),
        _state(flags=ISS_GAME | ISS_PAUSED | ISS_DIALOG),
        _state(flags=ISS_GAME | ISS_PAUSED | ISS_SHIFTU),
        is_npl(3, ptype=0),
        is_pll(3),
        is_rst(),
        _rip(name=b"other"),
        _rip(error=4, name=b""),
    ],
)
def test_pending_replay_order_rechecks_local_ownership_target_and_mpr(change):
    client = _paused_replay()
    feed, token = _controls(client)
    assert feed.request_replay(token, None, False)
    client._dispatch(change)
    before = _sent(client)
    _frame(feed, client)
    assert _sent(client) == before


def test_nonlocal_mpr_still_has_public_position_but_no_controls():
    client = _client("192.0.2.1")
    client.poll_spectator(time.monotonic())
    client._dispatch(_rip(paused=False))
    feed = SpectatorFeed("192.0.2.1", 29999)
    frame = _frame(feed, client)
    assert frame["camera_replay"] is None and frame["spectator_replay_ms"] == 70_010
    assert not feed.request_replay(1, None, True)


@pytest.mark.parametrize(
    "failure", ["different_mpr", "changed_clock", "timeout", "new_driver", "mode_change"]
)
def test_playback_rejects_changes_during_verification(failure):
    client = _paused_replay()
    feed, token = _controls(client)
    assert feed.request_replay(token, 90_000, False)
    _frame(feed, client)
    req = _sent(client)[-1][2]
    if failure == "mode_change":
        client._dispatch(_state(flags=ISS_GAME | ISS_PAUSED | ISS_MULTI))
    client._dispatch(_state(flags=ISS_GAME | ISS_PAUSED, req=req))
    if failure == "timeout":
        client._playback.started_at -= 1
    if failure == "new_driver":
        client._dispatch(is_npl(3, ptype=0))
    name = b"other" if failure == "different_mpr" else b"race"
    position = 50 if failure == "changed_clock" else 70_010
    client._dispatch(_rip(position, req=req, name=name))
    assert not _playback_commands(client)


@pytest.mark.parametrize("failure", ["error", "timeout", "changed", "still_paused"])
def test_playback_failure_requires_new_metadata_and_never_retries(failure):
    client = _paused_replay()
    feed, token = _controls(client)
    assert feed.request_replay(token, 90_000, False)
    _frame(feed, client)
    _verify(client)
    req = _playback_commands(client)[-1][2]
    if failure == "timeout":
        client.poll_spectator(time.monotonic() + 100)
    else:
        client._dispatch(
            _rip(
                90_000,
                req=req,
                name=b"other" if failure == "changed" else b"race",
                paused=failure == "still_paused",
                error=10 if failure == "error" else 0,
            )
        )
    client._dispatch(_rip(90_000, req=req, paused=False))  # late reply
    failed = _frame(feed, client)
    assert failed["camera_replay"] is None and not failed["spectator_seeking"]
    assert "spectator_confirmed_seek_ms" not in failed
    assert "spectator_replay_ms" not in failed and client.replay_ms is None
    client.poll_spectator(time.monotonic())
    assert _sent(client)[-1][3] == TINY["TINY_RIP"]
    for packet in (
        _state(flags=ISS_GAME | ISS_PAUSED),
        _remote(3),
        _remote(7),
        is_mci(3, 7),
        _rip(ms=72_000),
    ):
        client._dispatch(packet)
    recovered = _frame(feed, client)["camera_replay"]
    assert recovered["token"] == token and recovered["position_ms"] == 72_000
    assert not recovered["busy"] and feed.request_replay(token, 73_000, True)
    assert _frame(feed, client)["spectator_seeking"]
    client._dispatch(_rip(90_000, req=req, paused=False))
    assert client.replay_ms == 72_000
    assert len(_playback_commands(client)) == 1


def test_paused_replay_refreshes_positions_and_rewind_forgets_future_laps():
    client = _paused_replay()
    assert [packet[3] for packet in _sent(client)] == [TINY["TINY_RIP"], TINY["TINY_MCI"]]
    ctx = client.context
    generation = ctx.session_generation
    ctx.last_lap_ms[3] = 68_000
    client._dispatch(_rip(75_000))
    assert ctx.last_lap_ms == {3: 68_000}
    client._dispatch(_rip(500))
    assert client.replay_ms == 500 and not ctx.last_lap_ms
    assert ctx.connected and ctx.session_generation == generation + 1
    assert _sent(client)[-1][3] == TINY["TINY_MCI"]


@pytest.mark.parametrize("rip_first", [False, True])
def test_skin_confirmation_rechecks_the_mpr_and_waits_for_the_menu_before_one_reload(rip_first):
    client = _paused_replay()
    token, status = client.skin_controls(time.monotonic())
    assert token and not status
    assert not client.request_replay_skins(token - 1)
    assert client.request_replay_skins(token)
    assert [p[2:] for p in _sent(client)[-2:]] == [
        bytes([3, TINY["TINY_SST"]]),
        bytes([3, TINY["TINY_RIP"]]),
    ]
    assert not client.request_replay_skins(token)
    pair = [_state(flags=ISS_GAME | ISS_PAUSED, req=3), _rip(req=3)]
    client._dispatch(pair[int(rip_first)])
    assert all(len(p) == 4 for p in _sent(client))
    client._dispatch(pair[int(not rip_first)])
    assert _sent(client)[-1] == struct.pack("<BBBB64s", 17, ISP["ISP_MST"], 0, 0, b"/entry")
    client._dispatch(_state(flags=ISS_FRONT_END, count=0))
    client.poll_spectator(time.monotonic() + 0.4)
    assert [p[2:] for p in _sent(client)[-2:]] == [
        bytes([4, TINY["TINY_SST"]]),
        bytes([4, TINY["TINY_RIP"]]),
    ]
    pair = [_state(flags=ISS_FRONT_END, count=0, req=4), _rip(0, req=4, error=4, name=b"")]
    client._dispatch(pair[int(rip_first)])
    assert all(len(p) != 80 for p in _sent(client))
    client._dispatch(pair[int(not rip_first)])
    reload_packet = struct.pack(
        "<8BII64s", 20, ISP["ISP_RIP"], 2, 0, 1, 1, 2, 0, 70_010, 0, b"race"
    )
    assert _sent(client)[-1] == reload_packet
    client._dispatch(_state(flags=ISS_GAME | ISS_PAUSED))
    client._dispatch(_rip(req=2))
    client.poll_spectator(time.monotonic() + 1)
    current, status = client.skin_controls(time.monotonic())
    assert current and status == "accepted"
    assert not client.request_replay_skins(current)
    assert _sent(client).count(reload_packet) == 1


@pytest.mark.parametrize(
    "change",
    [
        _state(flags=ISS_GAME | ISS_MULTI | ISS_PAUSED),
        _state(flags=ISS_GAME),
        is_rst(),
        _rip(ms=71_000),
        _rip(name=b"another"),
        _rip(paused=False),
    ],
)
def test_skin_confirmation_cannot_leave_a_changed_session(change):
    client = _paused_replay()
    token, _ = client.skin_controls(time.monotonic())
    assert client.request_replay_skins(token)
    client._dispatch(_state(flags=ISS_GAME | ISS_PAUSED, req=3))
    client._dispatch(change)
    client._dispatch(_rip(req=3))
    assert not client.request_replay_skins(token)
    assert all(len(p) == 4 for p in _sent(client))


@pytest.mark.parametrize("phase", [3, 4])
def test_skin_verification_requires_a_fresh_matching_state_for_each_phase(phase):
    client = _paused_replay()
    token, _ = client.skin_controls(time.monotonic())
    paused = ISS_GAME | ISS_PAUSED
    client._dispatch(_state(flags=paused, req=3))  # unsolicited before this request
    assert client.request_replay_skins(token)
    if phase == 4:
        client._dispatch(_state(flags=paused, req=3))
        client._dispatch(_rip(req=3))
        client._dispatch(_state(flags=ISS_FRONT_END, count=0, req=4))  # before the menu query
        client.poll_spectator(time.monotonic() + 0.4)
    assert _sent(client)[-1][2:] == bytes([phase, TINY["TINY_RIP"]])
    sent = _sent(client)
    flags = paused if phase == 3 else ISS_FRONT_END
    for wrong in (0, 1, 7 - phase):
        client._dispatch(_state(flags=flags, req=wrong))
    client._dispatch(_rip(req=3) if phase == 3 else _rip(0, req=4, error=4, name=b""))
    assert _sent(client) == sent
    client._skin_sent_at -= 4
    client._dispatch(_state(flags=flags, req=phase))
    assert _sent(client) == sent


@pytest.mark.parametrize("rst_first", [False, True])
def test_direct_spectator_waits_for_new_cars_and_owners_when_the_track_changes(rst_first):
    client = _client()
    client.poll_spectator(time.monotonic())
    ctx = client.context
    generation = ctx.session_generation
    ctx.last_lap_ms[3] = 68_000
    before = client.spectator_camera()
    assert before.choices == {3, 7}
    if rst_first:
        client._dispatch(is_rst(track=b"SO4"))
    client._dispatch(_state(track=b"SO4"))
    assert ctx.track == "SO4" and ctx.session_generation == generation + 1
    assert not ctx.players and not ctx.last_mci and not ctx.last_lap_ms
    assert not client.spectator_camera().choices
    assert not client.set_spectator_camera(before, 7, 3)
    assert _sent(client)[-1][3] == TINY["TINY_MCI"]
    sent = _sent(client)
    client._dispatch(is_rst(track=b"BL1", req_i=1))  # reply for the previous track
    client._dispatch(_state(track=b"SO4"))
    assert _sent(client) == sent and ctx.track == "SO4"
    client._dispatch(is_mci(3, 7))
    client._dispatch(_remote(3))
    assert not client.spectator_camera().choices
    client._dispatch(is_npl(7, ucid=7, ptype=0, num_p=2))
    assert not client.spectator_camera().choices  # A local human now owns that PLID.
    client._dispatch(_remote(7))
    current = client.spectator_camera()
    assert current.choices == {3, 7} and current.token != before.token
    assert not client.set_spectator_camera(before, 7, 3)


def test_normal_capture_never_sends_extra_spectator_queries_on_a_track_change():
    client = _client()
    client._dispatch(_state(track=b"SO4"))
    assert client.context.track == "SO4"
    client._writer.write.assert_not_called()


def test_only_loopback_peers_with_known_owners_can_change_the_camera():
    assert not _client("192.0.2.1").spectator_camera().choices
    client = _client("::1")
    assert client.spectator_camera().choices == {3, 7}
    client._dispatch(is_mci(3, 7, 9))  # A new car has no owner information yet.
    assert not client.spectator_camera().choices
    client._dispatch(is_pll(9))
    client._dispatch(_state(count=3))
    assert not client.spectator_camera().choices
    client._dispatch(_state())
    client.context.update(InSimTakeOverCar(3, 3, 4))
    assert not client.spectator_camera().choices
    client._dispatch(_remote(3, ucid=4))
    assert client.spectator_camera().choices == {3, 7}
    client.context.update(InSimNewConnection(4, "", "Local", 0, 2, 0))
    assert not client.spectator_camera().choices


@pytest.mark.parametrize(
    "flag", [ISS_DIALOG, ISS_FRONT_END, ISS_PAUSED, ISS_REPLAY, ISS_SHIFTU, ISS_VIEW_OVERRIDE]
)
def test_camera_commands_require_a_live_standard_view(flag):
    client = _client()
    client._dispatch(_state(flags=ISS_GAME | flag))
    status = client.spectator_camera()
    assert not status.choices
    if flag == ISS_SHIFTU:
        assert status.target is None and status.view is None


def test_camera_uses_is_sta_not_the_last_or_inferred_car():
    client = _client()
    client._dispatch(_state(0))
    assert client.context.view_player_id == 3
    assert client.spectator_camera().target is None
    client._dispatch(_state(3))
    assert client.spectator_camera().target == 3
    client.context.update(InSimPlayerTelepit(3))
    assert client.spectator_camera().target is None
    assert client.spectator_camera().choices == {7}
    client.context._state_at -= 30
    assert not client.spectator_camera().choices


def test_pending_command_is_cancelled_by_driver_swaps_manual_changes_and_lost_context():
    for packets in [
        [_state(7)],
        [_state(view=4)],
        [is_rst(), _state(), is_mci(3, 7)],
        [is_pll(7), _remote(7), is_mci(3, 7)],
        [is_npl(3, ptype=0), _remote(3)],
    ]:
        client = _client()
        before = client.spectator_camera()
        for packet in packets:
            client._dispatch(packet)
        assert not client.set_spectator_camera(before, 7, 3)
        client._writer.write.assert_not_called()
    client.context.mark_disconnected()
    assert not client.spectator_camera().choices
    assert client.spectator_camera().target is None


def test_latest_request_only_cancel_and_expiry():
    client = _client()
    feed = SpectatorFeed("127.0.0.1", 29999)
    feed._publish(client, {})
    token = feed.take()["camera_token"]
    assert feed.request_camera(token, 3)
    feed.cancel_camera()
    feed._publish(client, {})
    assert feed.request_camera(token, 7)
    feed._camera_at -= 1
    feed._publish(client, {})
    client._writer.write.assert_not_called()
    assert feed.request_camera(token, 3)
    assert feed.request_camera(token, 7)
    client._dispatch(_remote(3))  # periodic player refresh
    feed._publish(client, {})
    feed._publish(client, {})
    client._writer.write.assert_called_once_with(build_scc_packet(7))
    client._dispatch(_state(7))
    feed._publish(client, {})
    assert not feed.request_camera(token, 3)
    assert feed.take()["camera_target"] == 7
    assert feed.request_camera(token, 3)
    feed.stop()
    assert not feed.request_camera(token, 3)
