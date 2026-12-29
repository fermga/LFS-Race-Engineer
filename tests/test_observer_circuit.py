"""Circuit background and calibration over loopback, with a simulated guest link."""

import json
from pathlib import Path

from lfs_telemetry import user_dirs
from lfs_telemetry.app import observer_server
from lfs_telemetry.app_paths import tracks_dir
from lfs_telemetry.telemetry.observer_feed import track_outline, venue_outline
from lfs_telemetry.telemetry.track.overlay import OverlayCalibration, save_user_overlay_calibration
from tests import test_observer_remote as remote
from tests import test_observer_server as local

server = local.server
invite = remote.invite


def _assert_image(response, environment):
    status, headers, body = response
    assert status == 200 and headers["content-type"] == "image/webp"
    assert headers["x-lfs-environment"] == environment
    assert headers["x-content-type-options"] == "nosniff"
    assert "no-store" in headers["cache-control"]
    if "content-security-policy" in headers:
        # The guest checks the environment before decoding the response blob.
        assert "img-src 'self' data: blob:" in headers["content-security-policy"]
    assert body == (tracks_dir() / f"{environment}.webp").read_bytes()
    assert len(body) == int(headers["content-length"])


def test_official_background_is_loaded_only_on_request_and_uses_studio_calibration(
    server, monkeypatch
):
    outline = track_outline("RO1")
    assert outline and "edges" in outline
    private = user_dirs.data_dir() / "tracks" / "RO.webp"
    private.parent.mkdir(parents=True, exist_ok=True)
    private.write_bytes(b"personal picture")
    save_user_overlay_calibration("RO", OverlayCalibration(0.7, 45.0, -34.5, False))
    reads = []
    read = Path.read_bytes

    def observe(path):
        if path.suffix == ".webp":
            reads.append(path)
        return read(path)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "read_bytes", observe)
        server.set_track(outline)
        received = json.loads(local.ask(server, "/track.json")[2])
        assert received.pop("image") == {
            "environment": "RO",
            "scale": 0.7,
            "dx_m": 45.0,
            "dy_m": -34.5,
            "flip_y": False,
        }
        assert "image" not in outline and received == outline
        assert not reads
        response = local.ask(server, "/circuit.webp")
        assert reads == [tracks_dir().resolve() / "RO.webp"]
    _assert_image(response, "RO")
    status, headers, body = local.ask(server, "/circuit.webp", "HEAD")
    assert status == 200 and not body
    assert headers["x-lfs-environment"] == "RO"
    assert int(headers["content-length"]) == len(response[2])


def test_only_the_current_mapped_environment_can_be_requested(server, monkeypatch, tmp_path):
    assert local.ask(server, "/circuit.webp")[0] == 404
    server.set_track(track_outline("BL1"))
    _assert_image(local.ask(server, "/circuit.webp"), "BL")
    for path in ("/RO.webp", "/tracks/BL.webp", "/circuit.webp?track=RO", "/circuit.webp/BL"):
        assert local.ask(server, path)[0] == 404
    server.set_track(track_outline("RO1"))
    _assert_image(local.ask(server, "/circuit.webp"), "RO")
    for outline in (
        None,
        {"track": "RO1"},
        {"track": "RO1", "edges": []},
        {"track": "RO/../BL", "edges": [[1, 2, 3, 4]]},
        {"track": "ZZ1", "edges": [[1, 2, 3, 4]], "image": {"path": "hidden"}},
    ):
        server.set_track(outline)
        assert "image" not in json.loads(local.ask(server, "/track.json")[2])
        assert local.ask(server, "/circuit.webp")[0] == 404
    monkeypatch.setattr(observer_server, "data_dir", lambda: tmp_path)
    server.set_track(track_outline("RO1"))
    assert "image" not in json.loads(local.ask(server, "/track.json")[2])
    assert local.ask(server, "/circuit.webp")[0] == 404


def test_an_open_configuration_gets_the_picture_of_its_environment_and_no_road(server):
    venue = venue_outline("BL1X")
    server.set_track(venue)
    received = json.loads(local.ask(server, "/track.json")[2])
    assert received.pop("image") == {
        "environment": "BL",
        "scale": 1.0,
        "dx_m": 0.0,
        "dy_m": 0.0,
        "flip_y": True,
    }
    assert "image" not in venue and received == venue and "xy" not in received
    _assert_image(local.ask(server, "/circuit.webp"), "BL")
    # Layout Square is open ground, with nothing to say of where the map opens.
    server.set_track(venue_outline("LA1X"))
    received = json.loads(local.ask(server, "/track.json")[2])
    assert received["image"]["environment"] == "LA" and "bounds" not in received
    _assert_image(local.ask(server, "/circuit.webp"), "LA")
    # The picture is the one of the track, whatever the document calls its venue,
    # and there is none of a place without one or with a name that is no track.
    server.set_track({"track": "RO1X", "venue": "BL", "bounds": [0, 0, 1, 1]})
    assert json.loads(local.ask(server, "/track.json")[2])["image"]["environment"] == "RO"
    _assert_image(local.ask(server, "/circuit.webp"), "RO")
    for outline in (
        {"track": "ZZ1X", "venue": "ZZ", "bounds": [0, 0, 1, 1]},
        {"track": "BL/../RO", "venue": "BL", "bounds": [0, 0, 1, 1]},
        {"track": "BL1X", "venue": "", "bounds": [0, 0, 1, 1]},
        {"track": "BL1X", "bounds": [0, 0, 1, 1]},
    ):
        server.set_track(outline)
        assert "image" not in json.loads(local.ask(server, "/track.json")[2])
        assert local.ask(server, "/circuit.webp")[0] == 404


def test_circuit_changed_or_cleared_during_read_never_serves_the_old_background(
    server, monkeypatch
):
    server.set_track(track_outline("RO1"))
    read = Path.read_bytes

    def switch(path):
        data = read(path)
        if path.name == "RO.webp":
            server.set_track(track_outline("BL1"))
        return data

    monkeypatch.setattr(Path, "read_bytes", switch)
    status, headers, body = local.ask(server, "/circuit.webp")
    assert status == 404 and "x-lfs-environment" not in headers and body == b"{}"
    _assert_image(local.ask(server, "/circuit.webp"), "BL")


def test_remote_picture_requires_current_device_and_never_uses_a_client_path(invite, monkeypatch):
    room = invite()
    room.source.set_track(track_outline("RO1"))
    assert room.call("circuit.webp")[0] == 403
    first = room.approve()
    assert room.share.add_device()
    second = room.approve()
    _assert_image(room.call("circuit.webp", cookie=first), "RO")
    assert room.call("circuit.webp?track=BL", cookie=first)[0] == 403
    assert room.call("/circuit.webp", cookie=first)[0] == 403
    read = Path.read_bytes

    def revoke(path):
        data = read(path)
        if path.name == "RO.webp":
            assert room.share.disconnect(1)
        return data

    with monkeypatch.context() as patch:
        patch.setattr(Path, "read_bytes", revoke)
        status, headers, body = room.call("circuit.webp", cookie=first)
        assert status == 403 and "x-lfs-environment" not in headers and body == b"{}"
    assert room.call("circuit.webp", cookie=first)[0] == 403
    _assert_image(room.call("circuit.webp", cookie=second), "RO")
    room.source.set_track(None)
    assert room.call("circuit.webp", cookie=second)[0] == 404
    assert room.call("state.json", cookie=second)[0] == 200


def test_a_guest_over_the_internet_gets_the_picture_of_an_open_configuration_too(invite):
    room = invite()
    room.source.set_track(venue_outline("BL1X"))
    assert room.call("circuit.webp")[0] == 403
    cookie = room.approve()
    served = json.loads(room.call("track.json", cookie=cookie)[2])
    assert served["venue"] == "BL" and served["image"]["environment"] == "BL" and "xy" not in served
    _assert_image(room.call("circuit.webp", cookie=cookie), "BL")
    room.source.set_track(None)
    assert room.call("circuit.webp", cookie=cookie)[0] == 404


def test_waiting_engineer_loses_both_metadata_and_background_until_the_driver_returns(invite):
    room = invite(engineer=True)
    cookie = room.approve()
    room.source.set_track(track_outline("RO1"))
    _assert_image(room.call("circuit.webp", cookie=cookie), "RO")
    for state in ({**remote._DRIVER, "live": False}, remote._STATE):
        room.source.set_state(state)
        assert json.loads(room.call("track.json", cookie=cookie)[2]) == {}
        assert room.call("circuit.webp", cookie=cookie)[0] == 404
    room.source.set_track(track_outline("BL1"))
    room.source.set_state(remote._DRIVER)
    assert json.loads(room.call("track.json", cookie=cookie)[2])["image"]["environment"] == "BL"
    _assert_image(room.call("circuit.webp", cookie=cookie), "BL")


def test_driver_lost_while_reading_the_image_keeps_the_engineer_in_the_waiting_room(
    invite, monkeypatch
):
    room = invite(engineer=True)
    cookie = room.approve()
    room.source.set_track(track_outline("BL1"))
    read = Path.read_bytes

    def wait_for_driver(path):
        body = read(path)
        if path.name == "BL.webp":
            room.source.set_state(remote._STATE)
        return body

    monkeypatch.setattr(Path, "read_bytes", wait_for_driver)
    status, headers, body = room.call("circuit.webp", cookie=cookie)
    assert status == 404 and "x-lfs-environment" not in headers and body == b"{}"
    assert json.loads(room.call("state.json", cookie=cookie)[2])["session"]["waiting_driver"]
