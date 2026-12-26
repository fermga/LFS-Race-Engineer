"""Verify that the spectator interface, not the video sender, owns LFS panels."""

import time
from unittest.mock import Mock

from lfs_telemetry.studio import observer_spectator
from lfs_telemetry.studio.observer_spectator import SpectatorFeed
from lfs_telemetry.telemetry.live_gaps import PassageBook
from lfs_telemetry.telemetry.protocol.insim import RaceContext, SpectatorCamera


def _client():
    client = Mock(spectator_hud_status="")
    client.replay_controls.return_value = None
    client.skin_controls.return_value = (None, "")
    client.spectator_camera.return_value = SpectatorCamera(12, 4, 2, frozenset({4}))
    client.context.connected = False
    return client


def test_spectator_controls_alone_do_not_start_the_cycle():
    client, feed = _client(), SpectatorFeed("127.0.0.1", 29999)
    feed.set_broadcast(False, controls=True)
    feed._publish(client, {})
    assert not feed.request_hud(12, "tyres")
    assert feed.take()["camera_hud"] == ""
    now = time.monotonic()
    feed._update_hud(client, now)
    client.update_spectator_hud.assert_called_with(False, now, "cycle")
    assert not feed.request_hud(12, "invalid")
    assert not feed.request_hud(13, "damage")
    assert feed.request_hud(12, "damage")
    feed._update_hud(client, now)
    client.update_spectator_hud.assert_called_with(True, now, "damage")
    client.spectator_hud_status = "damage"
    feed._publish(client, {})
    assert feed.take()["camera_hud"] == "damage"
    feed._update_hud(client, now + 2)
    client.update_spectator_hud.assert_called_with(False, now + 2, "cycle")


def test_fresh_worker_frame_does_not_authorise_commands_from_stale_controls():
    client, feed = _client(), SpectatorFeed("127.0.0.1", 29999)
    feed.set_broadcast(False, controls=True)
    feed._publish(client, {})
    feed.take()
    feed._displayed_at -= 1
    feed._publish(client, {})
    assert not feed.request_hud(12, "tyres")
    assert not feed.request_camera(12, 4)
    feed.take()
    assert feed.request_camera(12, 4)
    assert feed.request_hud(12, "damage")
    # If the worker stalls after the click, neither control should be sent.
    feed._camera_at -= 1
    now = time.monotonic()
    feed._update_hud(client, now)
    feed._publish(client, {})
    client.update_spectator_hud.assert_called_once_with(False, now, "cycle")
    client.set_spectator_camera.assert_not_called()


def test_a_car_leaving_before_dispatch_does_not_apply_its_pending_panel_to_the_next_car():
    client, feed = _client(), SpectatorFeed("127.0.0.1", 29999)
    client.spectator_camera.return_value = SpectatorCamera(12, 4, 2, frozenset({4, 7}))
    feed.set_broadcast(False, controls=True)
    feed._publish(client, {})
    feed.take()
    assert feed.request_hud(12, "tyres")
    now = time.monotonic()
    client.spectator_camera.return_value = SpectatorCamera(12, None, 2, frozenset({4, 7}))
    feed._update_hud(client, now)
    client.update_spectator_hud.assert_called_once_with(False, now, "cycle")
    client.spectator_camera.return_value = SpectatorCamera(12, 7, 2, frozenset({4, 7}))
    feed._update_hud(client, now + 0.1)
    client.update_spectator_hud.assert_called_with(False, now + 0.1, "cycle")


def test_stopping_the_feed_suppresses_a_pending_hud_change():
    client, feed = _client(), SpectatorFeed("127.0.0.1", 29999)
    feed.set_broadcast(True, controls=True)
    feed._publish(client, {})
    feed.take()
    assert feed.request_hud(12, "damage")
    feed.stop()
    now = time.monotonic()
    feed._update_hud(client, now)
    client.update_spectator_hud.assert_called_once_with(False, now, "cycle")


def test_manual_off_overrides_the_receiver_until_the_video_stops():
    client, feed = _client(), SpectatorFeed("127.0.0.1", 29999)
    feed.set_broadcast(True, controls=True)
    now = time.monotonic()
    feed._update_hud(client, now)
    client.update_spectator_hud.assert_called_with(True, now, "cycle")
    feed._publish(client, {})
    feed.take()
    assert feed.request_hud(12, "off")
    feed._update_hud(client, now)
    feed.set_broadcast(True, controls=True)
    feed._update_hud(client, now)
    client.update_spectator_hud.assert_called_with(True, now, "off")
    feed.set_broadcast(False, controls=True)
    feed._update_hud(client, now)
    client.update_spectator_hud.assert_called_with(False, now, "cycle")
    feed.set_broadcast(True, controls=True)
    feed._update_hud(client, now)
    client.update_spectator_hud.assert_called_with(True, now, "cycle")
    assert feed.request_hud(12, "tyres")
    client.spectator_camera.return_value = SpectatorCamera(13, 4, 2, frozenset({4}))
    feed._update_hud(client, now)
    client.update_spectator_hud.assert_called_with(True, now, "cycle")


async def test_the_feed_keeps_when_each_car_passed_from_one_picture_to_the_next(monkeypatch):
    """A gap in seconds needs where the cars were some seconds before."""
    client, feed = _client(), SpectatorFeed("127.0.0.1", 29999)
    client.context, client.failure = RaceContext(), None
    kept = []

    def picture(ctx, **values):
        kept.append(values["passages"])
        return {}

    def publish(_client, _snap):
        if len(kept) == 3:
            feed._cancelled.set()

    monkeypatch.setattr(observer_spectator, "build_snapshot", picture)
    monkeypatch.setattr(feed, "_publish", publish)
    await feed._receive(client)

    assert isinstance(kept[0], PassageBook)
    assert kept[1] is kept[0] and kept[2] is kept[0]
