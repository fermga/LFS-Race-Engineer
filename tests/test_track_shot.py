"""Cameras beside the track: where they stand, which one shows the car and how they are done without."""

import dataclasses
import itertools
import math
from types import SimpleNamespace

import numpy as np
import pytest

from lfs_telemetry.studio import observer_spectator
from lfs_telemetry.studio.observer_spectator import SpectatorFeed
from lfs_telemetry.telemetry.protocol.packets import (
    CCI_OOB,
    ISS_GAME,
    ISS_SHIFTU,
    SHOT_FRONT,
    SHOT_TRACK,
)
from lfs_telemetry.telemetry.protocol.track_shot import (
    CAMERA_EVERY_M,
    CAMERA_LEAD_S,
    CAMERA_TIME_MS,
    TrackCamera,
    TrackCameras,
    aim,
    place_cameras,
    track_cameras,
)
from lfs_telemetry.telemetry.track import loader
from lfs_telemetry.telemetry.track.loader import load_track_geometry
from tests._fake_insim import FakeInSim, is_mci, is_npl, is_sta, until
from tests._wire import ISP, TINY
from tests.test_follow_shot import _FREE, _SHOW, _car, _client, _on_air, _read, _seen, _sent, _state

_HALF_ROAD = 5.0


def _road(xy, *, closed=True, edges=True):
    """A road ten metres wide along ``xy``, as much of a TrackGeometry as the cameras read."""
    xy = np.asarray(xy, dtype=float)
    steps = np.roll(xy, -1, axis=0) - xy
    lengths = np.hypot(*steps.T)
    heading = np.arctan2(steps[:, 1], steps[:, 0])
    right = np.column_stack((np.sin(heading), -np.cos(heading)))
    sides = np.stack((xy - right * _HALF_ROAD, xy + right * _HALF_ROAD), axis=1)
    return SimpleNamespace(
        xy=xy,
        s_m=np.concatenate(([0.0], np.cumsum(lengths[:-1]))),
        z_m=np.full(len(xy), 2.0),
        heading_rad=heading,
        num_nodes=len(xy),
        lap_length_m=float(lengths.sum()),
        closed=closed,
        drive_edges=lambda: sides if edges else None,
    )


def _circle(radius, *, clockwise=False, step_m=5.0):
    angles = np.arange(0.0, math.tau, step_m / radius)
    return _road(
        np.column_stack(
            (radius * np.cos(angles), radius * np.sin(angles) * (-1 if clockwise else 1))
        )
    )


def _oval(straight_m, radius, step_m=5.0):
    """Two straights along X joined by two half circles, driven anticlockwise."""
    along = np.arange(0.0, straight_m, step_m)
    turn = np.arange(0.0, math.pi, step_m / radius)
    return _road(
        np.vstack(
            (
                np.column_stack((along, np.full(along.size, -radius))),
                np.column_stack((straight_m + radius * np.sin(turn), -radius * np.cos(turn))),
                np.column_stack((straight_m - along, np.full(along.size, radius))),
                np.column_stack((-radius * np.sin(turn), radius * np.cos(turn))),
            )
        )
    )


def _from_road(road, camera):
    """How far a camera is from the middle of the road, in m."""
    return float(np.min(np.hypot(road.xy[:, 0] - camera.x_m, road.xy[:, 1] - camera.y_m)))


@pytest.mark.parametrize("clockwise", [False, True])
def test_a_camera_stands_on_the_outside_of_its_bend_above_the_road(clockwise):
    road = _circle(200.0, clockwise=clockwise)
    cameras = place_cameras(road)
    assert len(cameras) == round(road.lap_length_m / CAMERA_EVERY_M) == 5
    for camera in cameras:
        # Twelve metres beyond the edge of a road ten metres wide: further from the middle of the circle.
        assert math.hypot(camera.x_m, camera.y_m) == pytest.approx(200 + _HALF_ROAD + 12, abs=0.2)
        assert camera.z_m == pytest.approx(2.0 + 6.0), "above fences and banks"
    # One for every stretch of the lap, each known by its metres of lap.
    gaps = np.diff([c.s_m for c in cameras])
    assert gaps.min() > CAMERA_EVERY_M / 3 and gaps.max() < CAMERA_EVERY_M * 5 / 3
    assert [c.key for c in cameras] == [round(c.s_m) for c in cameras]
    assert len({c.key for c in cameras}) == 5


def test_a_camera_on_a_straight_is_nearer_and_they_take_sides_in_turns():
    road = _oval(1100.0, 150.0)
    cameras = place_cameras(road)
    on_straight = [c for c in cameras if 150 < c.x_m < 950]
    in_bend = [c for c in cameras if not 0 < c.x_m < 1100]
    assert len(on_straight) >= 4 and len(in_bend) >= 2
    for camera in on_straight:
        assert _from_road(road, camera) == pytest.approx(_HALF_ROAD + 8, abs=0.3)
    for camera in in_bend:
        assert _from_road(road, camera) == pytest.approx(_HALF_ROAD + 12, abs=0.3)
        centre = 1100.0 if camera.x_m > 550 else 0.0
        assert math.hypot(camera.x_m - centre, camera.y_m) > 150, "the outside of the bend"
    # Inside the oval and outside it, in turns along each straight.
    inside = [abs(c.y_m) < 150 for c in sorted(on_straight, key=lambda c: c.s_m)]
    assert True in inside and False in inside
    lower = [abs(c.y_m) < 150 for c in on_straight if c.y_m < 0]
    assert all(a != b for a, b in itertools.pairwise(lower))


def test_a_camera_that_would_stand_on_another_stretch_goes_to_the_other_side_or_nowhere():
    # The two straights are eleven metres apart, edge to edge: a camera eight
    # metres inside one of them would be three from the other.
    narrow = _oval(1100.0, 10.5)
    cameras = [c for c in place_cameras(narrow) if 150 < c.x_m < 950]
    assert len(cameras) >= 4
    for camera in cameras:
        assert abs(camera.y_m) == pytest.approx(10.5 + _HALF_ROAD + 8, abs=0.3), "outside"
    # Fern Bay Black comes back beside itself: one of its thirteen has no side to stand on.
    road = load_track_geometry("FE3")
    assert len(place_cameras(road)) == round(road.lap_length_m / CAMERA_EVERY_M) - 1 == 12


def test_no_cameras_without_a_lap_to_place_them_along():
    assert place_cameras(_circle(200.0)) != ()
    assert place_cameras(_road(_circle(200.0).xy, closed=False)) == (), "an open area"
    assert place_cameras(_road(_circle(200.0).xy, edges=False)) == (), "a road without edges"
    assert place_cameras(_circle(80.0)) == (), "a lap too short for two"
    assert len(place_cameras(_circle(2 * CAMERA_EVERY_M / math.tau + 1))) == 2


def test_every_circuit_of_blackwood_gets_its_cameras_clear_of_the_road():
    road = load_track_geometry("BL1")
    cameras = place_cameras(road)
    assert len(cameras) == 12
    edges = road.drive_edges()
    for camera in cameras:
        to_edge = np.min(np.hypot(edges[..., 0] - camera.x_m, edges[..., 1] - camera.y_m))
        assert 7.0 < to_edge < 13.0


def test_the_lens_turns_to_where_the_car_will_be_and_closes_with_the_distance():
    camera = TrackCamera(20.0, 40 * CAMERA_LEAD_S, 3.5, 0.0)
    # Heading along +Y at 40 m/s: when LFS gets there the car is right beside the camera.
    heading, pitch, fov = aim(camera, _car(speed=40.0))
    assert heading == pytest.approx(270.0), (
        "it looks along its heading plus half a turn: towards -X"
    )
    assert pitch == pytest.approx(math.degrees(math.atan2(3.5 - 0.6, 20.0))), "down, at the car"
    assert fov == pytest.approx(math.degrees(2 * math.atan2(9.0, 20.0))), "nine metres each side"
    still = aim(camera, _car(speed=0.0))
    assert still[0] == pytest.approx(180 + math.degrees(math.atan2(20.0, -40 * CAMERA_LEAD_S)))
    # The way it goes, not the way it points.
    assert aim(camera, _car(speed=40.0, heading=90.0, direction=0.0))[0] == pytest.approx(270.0)
    assert aim(camera, _car(z=10.0))[1] < 0 < aim(camera, _car(z=-10.0))[1]
    assert aim(TrackCamera(2.0, 0.0, 3.5, 0.0), _car())[2] == 75.0
    assert aim(TrackCamera(900.0, 0.0, 3.5, 0.0), _car())[2] == 10.0
    # Measured in LFS: with 800 ms a car that passes close leaves the middle of the picture, and
    # the lens trails a share of the time it is given.
    assert 300 <= CAMERA_TIME_MS <= 500, "several reports long, and no longer"
    assert 0.5 * CAMERA_TIME_MS < CAMERA_LEAD_S * 1000 < CAMERA_TIME_MS


_A, _B, _C = (
    TrackCamera(x, 50.0, 3.5, s) for x, s in ((100.0, 100.0), (400.0, 400.0), (700.0, 700.0))
)


def _three(off=()):
    """Three cameras along a lap of 900 m. LFS reports a car at node n when it is at 10 n metres of lap."""
    return TrackCameras(
        "X", (_A, _B, _C), off, lap_m=900.0, node_s_m={n: 10.0 * n for n in range(90)}
    )


def _at(s_m, *, speed=0.0, node=None):
    car = _car(s_m, 0.0, speed=speed, heading=-90.0)  # along +X, as the lap goes
    return SimpleNamespace(
        **{k: getattr(car, k) for k in car.__slots__ if k != "node"},
        node=round(s_m / 10) if node is None else node,
    )


def _eye(packet):
    return _read(packet)["eye"][0]


def test_the_camera_of_the_stretch_shows_the_car_and_a_new_camera_is_a_cut():
    cameras = _three()
    first = _read(cameras.packet(_at(120), 0.0, cut=False))
    assert first["eye"] == pytest.approx((100.0, 50.0, 3.5)) and first["ms"] == 0
    assert first["flags"] == ISS_SHIFTU and (first["plid"], first["cam"]) == (255, 255)
    held = _read(cameras.packet(_at(130), 0.1, cut=False))
    assert held["eye"] == first["eye"] and held["ms"] == CAMERA_TIME_MS, "it turns, smoothly"
    assert held["heading"] != first["heading"]
    # B is a hundred metres away and A two hundred: B takes over, once A has had its time.
    assert _eye(cameras.packet(_at(300), 3.9, cut=False)) == pytest.approx(100.0)
    taken = _read(cameras.packet(_at(300), 4.0, cut=False))
    assert taken["eye"][0] == pytest.approx(400.0) and taken["ms"] == 0
    assert _read(cameras.packet(_at(300), 4.1, cut=False))["ms"] == CAMERA_TIME_MS
    # And B has its own time from then on.
    assert _eye(cameras.packet(_at(650), 7.9, cut=False)) == pytest.approx(400.0)
    assert _eye(cameras.packet(_at(650), 8.0, cut=False)) == pytest.approx(700.0)


def test_the_next_camera_must_be_clearly_nearer_and_is_chosen_for_where_the_car_goes():
    cameras = _three()
    cameras.packet(_at(120), 0.0, cut=False)
    # 160 m from A and 140 from B: not a fifth nearer.
    assert _eye(cameras.packet(_at(260), 10.0, cut=False)) == pytest.approx(100.0)
    assert _eye(cameras.packet(_at(270), 10.0, cut=False)) == pytest.approx(400.0)
    # At 40 m/s the car is chosen for as if it were 40 m further on.
    cameras = _three()
    cameras.packet(_at(120), 0.0, cut=False)
    assert _eye(cameras.packet(_at(230), 10.0, cut=False)) == pytest.approx(100.0)
    assert _eye(cameras.packet(_at(230, speed=40.0), 10.0, cut=False)) == pytest.approx(400.0)
    # The lap closes: 880 m is 120 before A and 180 after C.
    assert _eye(_three().packet(_at(880), 0.0, cut=False)) == pytest.approx(100.0)
    assert _eye(_three().packet(_at(790), 0.0, cut=False)) == pytest.approx(700.0)


def test_a_cut_to_another_car_takes_its_camera_at_once():
    cameras = _three()
    cameras.packet(_at(120), 0.0, cut=False)
    cut = _read(cameras.packet(_at(690), 0.5, cut=True))
    assert cut["eye"][0] == pytest.approx(700.0) and cut["ms"] == 0
    again = _read(cameras.packet(_at(690), 0.6, cut=True))
    assert again["eye"][0] == pytest.approx(700.0) and again["ms"] == 0, (
        "the same camera, and a cut"
    )


def test_a_car_at_a_node_without_metres_gets_the_camera_nearest_in_a_straight_line():
    cameras = _three()
    assert _eye(cameras.packet(_at(690, node=500), 0.0, cut=False)) == pytest.approx(700.0)
    cameras = TrackCameras("X", (_A, _B, _C))
    assert _eye(cameras.packet(_at(120), 0.0, cut=False)) == pytest.approx(100.0)
    # A second further on at 40 m/s, here too.
    assert _eye(cameras.packet(_at(230, speed=40.0), 10.0, cut=False)) == pytest.approx(400.0)


def test_the_camera_on_air_can_be_done_without_and_all_of_them_used_again():
    cameras = _three()
    assert cameras and cameras.counts == (3, 0) and cameras.off == ()
    assert not cameras.switch_off(), "none is on air yet"
    cameras.packet(_at(120), 0.0, cut=False)
    assert cameras.switch_off() and cameras.counts == (2, 1) and cameras.off == (100,)
    assert not cameras.switch_off(), "it is off already"
    # Its neighbours cover its stretch, the nearest at once and with a cut.
    moved = _read(cameras.packet(_at(130), 0.1, cut=False))
    assert moved["eye"][0] == pytest.approx(400.0) and moved["ms"] == 0
    assert _eye(cameras.packet(_at(100), 20.0, cut=False)) == pytest.approx(400.0)
    assert cameras.switch_off() and cameras.off == (100, 400)
    cameras.packet(_at(130), 20.1, cut=False)
    assert not cameras.switch_off() and cameras.counts == (1, 2), "the last one stays"
    assert cameras.bring_back() and cameras.counts == (3, 0) and cameras.off == ()
    assert not cameras.bring_back()
    assert _eye(cameras.packet(_at(130), 30.0, cut=False)) == pytest.approx(100.0)


def test_what_was_switched_off_before_stays_off_unless_it_leaves_the_track_dark():
    cameras = _three(off=[400, 12345])
    assert cameras.off == (400,) and cameras.counts == (2, 1), "only cameras that are there"
    assert _eye(cameras.packet(_at(400), 0.0, cut=False)) != pytest.approx(400.0)
    assert _three(off=[100, 400, 700]).counts == (3, 0), (
        "places from another version of the program"
    )


def test_a_track_has_cameras_when_the_program_has_its_road():
    blackwood = track_cameras("BL1", [1, 2, 3])
    assert blackwood and blackwood.track == "BL1" and blackwood.counts == (12, 0)
    road = load_track_geometry("BL1")
    car = _at(0.0, node=int(road.pth_node[40]))
    car.x_m, car.y_m, car.z_m = float(road.xy[40, 0]), float(road.xy[40, 1]), float(road.z_m[40])
    eye = _read(blackwood.packet(car, 0.0, cut=False))["eye"]
    nearest = min(place_cameras(road), key=lambda c: abs(c.s_m - road.s_m[40]))
    assert eye == pytest.approx((nearest.x_m, nearest.y_m, nearest.z_m), abs=1e-3), (
        "by metres of lap"
    )
    for name in ("BL1X", "AU1", "", "NOWHERE"):
        none = track_cameras(name)
        assert not none and none.counts == (0, 0) and none.track == name


def test_a_road_with_few_nodes_still_gets_its_cameras():
    # A node every 300 m: no stretch has one near its middle to look for a bend at.
    sparse = _circle(200.0, step_m=300.0)
    assert sparse.num_nodes == 5
    cameras = place_cameras(sparse)
    assert 1 <= len(cameras) <= 5
    for camera in cameras:
        assert math.hypot(camera.x_m, camera.y_m) > 200 - _HALF_ROAD - 13


def test_a_road_table_without_the_nodes_of_lfs_chooses_by_straight_distance(monkeypatch):
    road = dataclasses.replace(load_track_geometry("BL1"), pth_node=None)
    monkeypatch.setattr(loader, "cached_track_geometry", lambda track: road)
    cameras = track_cameras("BL1")
    assert cameras.counts == (12, 0)
    placed = place_cameras(road)
    car = _at(0.0, node=40)
    car.x_m, car.y_m, car.z_m = placed[5].x_m + 3.0, placed[5].y_m, placed[5].z_m
    eye = _read(cameras.packet(car, 0.0, cut=False))["eye"]
    assert eye == pytest.approx((placed[5].x_m, placed[5].y_m, placed[5].z_m), abs=1e-3)


# ---------------------------------------------------------------------------
# The client: the view named Track
# ---------------------------------------------------------------------------


def _places(packets):
    return [_read(p) for p in packets if p[1] == ISP["ISP_CPP"]]


def _blackwood():
    return [(c.x_m, c.y_m, c.z_m) for c in place_cameras(load_track_geometry("BL1"))]


def _is_camera(eye):
    return any(eye == pytest.approx(camera, abs=1e-3) for camera in _blackwood())


def test_the_track_view_stands_at_a_camera_of_the_track_and_turns_it_with_every_report():
    client = _client()
    assert client.track_cameras() == ("BL1", 12, ())
    assert client.set_spectator_camera(client.spectator_camera(), 7, SHOT_TRACK)
    (first,) = _places(_sent(client))
    assert _is_camera(first["eye"]) and first["ms"] == 0 and first["flags"] == ISS_SHIFTU
    client._dispatch(_state(7, 2, flags=_FREE))
    assert _seen(client) == (7, SHOT_TRACK)
    client._dispatch(is_mci(3, 7))
    (held,) = _places(_sent(client))
    assert held["eye"] == first["eye"] and held["ms"] == CAMERA_TIME_MS
    # Another car keeps the view: its camera, and a cut.
    assert client.set_spectator_camera(client.spectator_camera(), 3, 255)
    (cut,) = _places(_sent(client))
    assert _is_camera(cut["eye"]) and cut["ms"] == 0


def test_a_track_without_cameras_does_not_take_the_view():
    client = _client()
    elsewhere = bytearray(is_sta(view_plid=3, in_game_cam=2, flags=ISS_GAME, track=b"AU1"))
    elsewhere[12] = 2
    for packet in (
        bytes(elsewhere),
        is_npl(3, req_i=1, ucid=3, ptype=4, num_p=2),
        is_npl(7, ptype=2, num_p=2),
        is_mci(3, 7),
    ):
        client._dispatch(packet)
    assert client.track_cameras() == ("AU1", 0, ())
    _sent(client)
    camera = client.spectator_camera()
    assert camera.choices, "there is a camera to direct"
    assert not client.set_spectator_camera(camera, 7, SHOT_TRACK)
    assert _sent(client) == [] and client._shot is None
    assert client.set_spectator_camera(camera, 7, SHOT_FRONT), "the shots do not need a road"


def test_the_camera_on_air_is_done_without_on_that_track_and_kept_for_whoever_asks():
    client = _on_air(SHOT_TRACK)
    client._dispatch(is_mci(3, 7))
    (held,) = _places(_sent(client))
    assert client.change_track_cameras("off")
    track, working, off = client.track_cameras()
    assert (track, working, len(off)) == ("BL1", 11, 1)
    assert client.track_cameras_off == {"BL1": off}
    client._dispatch(is_mci(3, 7))
    (moved,) = _places(_sent(client))
    assert moved["eye"] != held["eye"] and _is_camera(moved["eye"]) and moved["ms"] == 0
    assert not client.change_track_cameras("gone") and client.track_cameras()[1] == 11
    assert client.change_track_cameras("all")
    assert client.track_cameras() == ("BL1", 12, ()) and client.track_cameras_off == {"BL1": ()}
    assert not client.change_track_cameras("all")


def test_only_a_camera_beside_the_track_that_is_on_air_can_be_done_without():
    assert not _client().change_track_cameras("off")
    follows = _on_air(SHOT_FRONT)
    assert not follows.change_track_cameras("off")
    # It was on air a moment ago: the view is another now.
    beside = _on_air(SHOT_TRACK)
    assert beside.set_spectator_camera(beside.spectator_camera(), 7, SHOT_FRONT)
    assert not beside.change_track_cameras("off")
    assert beside.track_cameras_off == {}


def test_the_cameras_done_without_before_are_not_used_on_their_track():
    keys = [c.key for c in place_cameras(load_track_geometry("BL1"))]
    client = _client()
    client.track_cameras_off = {"BL1": tuple(keys[:11]), "SO1": (5,)}
    assert client.track_cameras() == ("BL1", 1, tuple(sorted(keys[:11])))
    assert client.set_spectator_camera(client.spectator_camera(), 7, SHOT_TRACK)
    (only,) = _places(_sent(client))
    assert only["eye"] == pytest.approx(_blackwood()[11], abs=1e-3)


def test_the_view_ends_when_lfs_loads_a_track_without_cameras():
    client = _on_air(SHOT_TRACK)
    client._dispatch(bytes(is_sta(view_plid=7, in_game_cam=2, flags=_FREE, track=b"AU1")))
    _sent(client)
    client._dispatch(is_mci(3, 7))
    (leave,) = _sent(client)
    assert leave[:8] == _SHOW and _read(leave[8:])["flags"] == 0
    client._dispatch(is_mci(3, 7))
    assert _sent(client) == []


# ---------------------------------------------------------------------------
# The feed
# ---------------------------------------------------------------------------


def test_the_feed_tells_of_the_cameras_of_the_track_and_passes_on_what_is_asked_of_them():
    feed, client = SpectatorFeed("127.0.0.1", 29999), _client()
    feed._publish(client, {})
    frame = feed.take()
    token = frame["camera_token"]
    assert frame["camera_beside"] == {"track": "BL1", "working": 12, "off": []}
    assert feed.request_camera(token, 7, SHOT_TRACK)
    feed._publish(client, {})
    client._dispatch(_state(7, 2, flags=_FREE))
    feed._publish(client, {})
    frame = feed.take()
    assert frame["camera_view"] == SHOT_TRACK
    token = frame["camera_token"]
    assert not feed.request_track_cameras(token + 1, "off")
    assert not feed.request_track_cameras(str(token), "off")
    assert not feed.request_track_cameras(token, "gone")
    assert feed.request_track_cameras(token, "off")
    feed._publish(client, {})
    beside = feed.take()["camera_beside"]
    assert (beside["track"], beside["working"], len(beside["off"])) == ("BL1", 11, 1)
    assert type(beside["off"]) is list and type(beside["off"][0]) is int
    # Asked for once, done once.
    feed._publish(client, {})
    assert feed.take()["camera_beside"] == beside
    feed._publish(None, {})
    assert "camera_beside" not in feed.take()


def test_a_request_about_the_cameras_needs_the_camera_that_is_on_screen():
    feed, client = SpectatorFeed("127.0.0.1", 29999), _client()
    feed._publish(client, {})
    token = client.spectator_camera().token
    assert not feed.request_track_cameras(token, "all"), "nobody has seen that camera yet"
    feed.take()
    assert feed.request_track_cameras(token, "all")
    feed.stop()
    assert not feed.request_track_cameras(token, "all")


def test_a_request_that_waits_when_the_feed_stops_is_not_passed_on():
    feed, client = SpectatorFeed("127.0.0.1", 29999), _on_air(SHOT_TRACK)
    feed._publish(client, {})
    token = feed.take()["camera_token"]
    assert feed.request_track_cameras(token, "off")
    feed._cancelled.set()
    feed._publish(client, {})
    assert client.track_cameras()[1] == 12


async def test_the_feed_hands_its_client_the_cameras_done_without_before(monkeypatch):
    monkeypatch.setattr(observer_spectator, "_LAST_WORDS_S", 0.0)
    keys = [c.key for c in place_cameras(load_track_geometry("BL1"))]
    players = [is_npl(3, req_i=1, ucid=3, ptype=4, num_p=2), is_npl(7, req_i=1, ptype=2, num_p=2)]
    async with FakeInSim(
        on_tiny={
            TINY["TINY_SST"]: lambda _: [_state()],
            TINY["TINY_NPL"]: lambda _: [*players, is_mci(3, 7)],
        }
    ) as lfs:
        feed = SpectatorFeed("127.0.0.1", lfs.port, {"BL1": keys[:2], "SO1": [9]})
        feed.start()
        try:
            await lfs.connection(0)
            frame = {}

            def seen():
                frame.update(feed.take() or {})
                return frame.get("camera_beside", {}).get("track") == "BL1"

            await until(seen)
            assert frame["camera_beside"] == {
                "track": "BL1",
                "working": 10,
                "off": sorted(keys[:2]),
            }
        finally:
            feed.stop()


def test_a_car_off_the_road_is_looked_for_in_a_straight_line_whatever_its_node_says():
    """LFS flags a car that is outside the path, and its node is then not to be trusted."""
    lost = _at(690, node=12)
    assert _eye(_three().packet(lost, 0.0, cut=False)) == pytest.approx(100.0), "its node: 120 m"
    lost.info = CCI_OOB
    assert _eye(_three().packet(lost, 0.0, cut=False)) == pytest.approx(700.0), "where it is"


def test_a_game_that_stands_still_is_looked_at_where_the_car_is():
    """A replay in pause reports the speed the car had, and the car goes nowhere."""
    camera = TrackCamera(20.0, 0.0, 3.5, 0.0)
    cameras = TrackCameras("X", (camera,), lap_m=900.0, node_s_m={0: 0.0})
    paused = _read(cameras.packet(_car(speed=40.0), 0.0, cut=True, still=True))
    assert paused["heading"] == pytest.approx(270.0, abs=0.01), "towards -X, at the car"
    moving = _read(cameras.packet(_car(speed=40.0), 0.0, cut=True))
    assert moving["heading"] == pytest.approx(aim(camera, _car(speed=40.0))[0], abs=0.01)
    assert moving["heading"] != pytest.approx(paused["heading"], abs=0.5)
    # Nor is the camera chosen for where a car that stands still would be.
    cameras = _three()
    cameras.packet(_at(120), 0.0, cut=False)
    assert _eye(cameras.packet(_at(230, speed=40.0), 10.0, cut=False, still=True)) == pytest.approx(
        100.0
    )


def test_the_cameras_of_a_track_are_worked_out_off_the_lock_that_the_window_waits_for():
    """Their places come from the road of the track, which is read from disk the first time."""
    feed, client = SpectatorFeed("127.0.0.1", 29999), _client()
    worked_out, held = client.track_cameras, []

    def watched():
        held.append(feed._camera_lock.locked())
        return worked_out()

    client.track_cameras = watched
    feed._publish(client, {})
    assert held[0] is False
    assert feed.take()["camera_beside"] == {"track": "BL1", "working": 12, "off": []}
