"""Exercise the optional sender with in-memory sources, never a real game."""

import asyncio
import logging
import sys
import threading
from fractions import Fraction
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

from lfs_telemetry.app import observer_native as native
from lfs_telemetry.app.observer_signal import _description

_LOCAL = "127.0.0.1"


def test_audio_fills_underruns_and_discards_old_samples_on_overrun():
    unit = native._PACKET
    pending = bytearray()
    assert native._pcm(pending, b"x" * 4) == b"x" * 4 + bytes(unit - 4)
    one, two = b"A" * unit, b"B" * unit
    assert native._pcm(pending, one + two[:12]) == one
    assert native._pcm(pending, two[12:]) == two
    assert native._pcm(pending, bytes(unit * 9) + one + two) == one
    assert native._pcm(pending, b"") == two
    assert native._pcm(pending, b"") == bytes(unit)


@pytest.mark.parametrize("pause", [0.24, 0.247, 0.38])
async def test_audio_tracks_wall_time_after_a_pause_without_a_stale_packet_or_burst(
    monkeypatch, pause
):
    pytest.importorskip("aiortc")
    now = 100.0

    async def sleep(seconds):
        nonlocal now
        now += seconds

    loop = SimpleNamespace(time=lambda: now)
    monkeypatch.setattr(
        native, "asyncio", SimpleNamespace(get_running_loop=lambda: loop, sleep=sleep)
    )
    a, b, c, d, e = (bytes([i]) * native._PACKET for i in range(1, 6))
    source = SimpleNamespace(read=Mock(side_effect=[a + b, c + d, e]))
    sound = native._audio_track(source)
    try:
        # Negotiation and the first read have separate clocks.
        now += 1.5
        start = now
        first = await sound.recv()
        now += pause
        resumed = await sound.recv()
        following = await sound.recv()
        assert [bytes(f.planes[0]) for f in (first, resumed, following)] == [a, d, e]
        assert first.pts == 0
        assert resumed.pts == round(pause / 0.02) * native._SAMPLES
        assert following.pts == resumed.pts + native._SAMPLES
        assert now - start == pytest.approx(following.pts / native._RATE)
        assert now - start - pause >= 0.01
    finally:
        sound.stop()


async def test_candidate_gathering_only_uses_the_receiving_interface():
    async def gather(component, addresses):
        return component, addresses

    one = SimpleNamespace(get_component_candidates=gather)
    two = SimpleNamespace(get_component_candidates=gather)
    native._bind_route(one, _LOCAL)
    assert await one.get_component_candidates(1, ["192.0.2.1", "::1"]) == (1, [_LOCAL])
    assert two.get_component_candidates is gather


def test_lazy_setup_close_and_retry_require_new_grant(monkeypatch):
    sender = native.NativeSender()
    assert sender.status() == (None, False)
    started = threading.Event()

    async def send(sdp, local, audio):
        started.set()
        await asyncio.to_thread(sender._stop.wait, 2)

    monkeypatch.setattr(sender, "_send", send)
    sender.start("offer", _LOCAL, False)
    assert started.wait(2)
    sender.close()
    sender.close()
    sender._thread.join(2)
    assert not sender._thread.is_alive() and sender.status() == (None, False)
    with pytest.raises(RuntimeError):
        sender.start("offer", _LOCAL, False)


def test_missing_libraries_fail_on_the_worker_without_logging_session_details(monkeypatch, caplog):
    sender = native.NativeSender()

    async def send(sdp, local, audio):
        raise ImportError("private offer")

    monkeypatch.setattr(sender, "_send", send)
    sender.start("private offer", _LOCAL, True)
    sender._thread.join(2)
    assert not sender._thread.is_alive()
    assert sender.status() == (None, True)
    assert "private offer" not in caplog.text


def test_repeated_revoke_interrupts_negotiation_but_never_transport_cleanup(monkeypatch):
    negotiating = threading.Event()
    closing = threading.Event()
    release = threading.Event()
    closed = threading.Event()

    class Peer:
        async def setRemoteDescription(self, description):
            negotiating.set()
            await asyncio.Event().wait()

        async def close(self):
            closing.set()
            await asyncio.to_thread(release.wait, 2)
            closed.set()

    rtc = SimpleNamespace(
        RTCConfiguration=dict, RTCSessionDescription=dict, RTCPeerConnection=lambda _: Peer()
    )
    monkeypatch.setitem(sys.modules, "aiortc", rtc)
    sender = native.NativeSender()
    sender.start("offer", _LOCAL, False)
    try:
        assert negotiating.wait(2)
        sender.close()
        sender.close()
        assert closing.wait(2)
        assert sender.status() == (None, False)
        sender.close()
    finally:
        release.set()
        sender._thread.join(3)
    assert closed.is_set() and not sender._thread.is_alive()


@pytest.mark.parametrize("outcome", ["recovery", "timeout", "closed", "failed", "ended", "revoked"])
async def test_only_a_transient_disconnect_gets_one_four_second_grace_period(monkeypatch, outcome):
    emitter = pytest.importorskip("pyee").EventEmitter
    clock = SimpleNamespace(time=lambda: 10.0, call_later=Mock())
    monkeypatch.setattr(
        native,
        "asyncio",
        SimpleNamespace(
            get_running_loop=lambda: clock, Event=asyncio.Event, wait_for=asyncio.wait_for
        ),
    )
    peer, video = emitter(), emitter()
    peer.connectionState = "connected"
    video.readyState = "live"
    video.last_frame = clock.time()
    connected = threading.Event()
    watch = asyncio.create_task(native._watch_video(peer, video, connected))
    await asyncio.sleep(0)
    assert connected.is_set()
    peer.connectionState = "disconnected"
    peer.emit("connectionstatechange")
    assert not connected.is_set()
    peer.emit("connectionstatechange")
    clock.call_later.assert_called_once()
    delay, expire = clock.call_later.call_args.args
    assert delay == 4.0
    timer = clock.call_later.return_value
    timer.cancel.assert_not_called()
    if outcome == "recovery":
        peer.connectionState = "connected"
        peer.emit("connectionstatechange")
        assert connected.is_set()
        timer.cancel.assert_called_once()
        await asyncio.sleep(0)
        assert not watch.done()
        video.emit("ended")
    elif outcome == "timeout":
        expire()
    elif outcome == "revoked":
        sender = native.NativeSender()
        sender._task = watch
        sender.close()
    elif outcome == "ended":
        video.emit("ended")
        video.remove_all_listeners()  # MediaStreamTrack.stop() also detaches handlers.
    else:
        peer.connectionState = outcome
        peer.emit("connectionstatechange")
    if outcome == "revoked":
        with pytest.raises(asyncio.CancelledError):
            await asyncio.wait_for(watch, 1)
    else:
        await asyncio.wait_for(watch, 1)
    timer.cancel.assert_called_once()
    assert not peer.listeners("connectionstatechange")
    assert not video.listeners("ended")
    assert not connected.is_set()


@pytest.mark.parametrize("fps", [15, 30, None])
async def test_sender_keeps_the_capture_rate_and_uses_elapsed_video_timestamps(monkeypatch, fps):
    pytest.importorskip("aiortc")
    now = 0.0

    async def sleep(seconds):
        nonlocal now
        now += seconds

    loop = SimpleNamespace(time=lambda: now)
    monkeypatch.setattr(
        native, "asyncio", SimpleNamespace(get_running_loop=lambda: loop, sleep=sleep)
    )
    pixels = np.zeros((90, 160, 3), dtype=np.uint8)
    source = SimpleNamespace(read=lambda: pixels)
    track = native._video_track(source, fps) if fps else native._video_track(source)
    fps = fps or 30
    try:
        timestamps = [(await track.recv()).pts for _ in range(fps + 1)]
        assert timestamps == list(range(0, 90001, 90000 // fps))
    finally:
        track.stop()


async def test_two_viewers_share_only_the_pixels_and_adapt_separately(monkeypatch):
    pytest.importorskip("aiortc")
    from aiortc.codecs import base

    pixels = np.full((1620, 1920), 128, np.uint8)
    pixels.flags.writeable = False
    source = SimpleNamespace(read=lambda: pixels, pixel_format="yuv420p")
    first, second = native._video_track(source), native._video_track(source)
    try:
        image, other = await asyncio.gather(first.recv(), second.recv())
        assert image.planes[0].buffer_ptr == other.planes[0].buffer_ptr == pixels.ctypes.data
        image.pts, other.pts = 9000, 18000
        assert image.pts != other.pts
        now = 0.0
        monkeypatch.setattr(native, "time", SimpleNamespace(monotonic=lambda: now))
        one, two = native._Vp8(), native._Vp8()

        def encode(encoder, frame, bitrate, keyframe=False):
            config = getattr(base, "EncoderConfig", None)
            settings = None
            if config:
                settings = config(max_payload_size=1110, target_bitrate=bitrate)
            else:
                encoder.target_bitrate = bitrate
            frame.pts += 3000
            pieces, pts = encoder.encode(frame, config=settings, force_keyframe=keyframe)
            assert pieces and pts == frame.pts
            if config:
                assert max(map(len, pieces)) <= 1110
            return encoder._codec.height, encoder._codec.bit_rate

        assert encode(one, image, 2_000_000) == (1080, 2_000_000)
        now = 2.1
        assert encode(one, image, 2_000_000) == (720, 2_000_000)
        assert encode(two, other, 15_000_000, True) == (1080, 6_000_000)
        now = 2.2
        assert encode(one, image, 4_000_000) == (720, 2_000_000)
        now = 3.3
        assert encode(one, image, 4_000_000) == (720, 4_000_000)
        now = 7.3
        assert encode(one, image, 4_000_000) == (1080, 4_000_000)
        assert np.all(pixels == 128) and not pixels.flags.writeable
    finally:
        first.stop()
        second.stop()


@pytest.mark.parametrize(
    ("params", "profile"),
    [
        ("max-fs=8160;max-fr=60", (1080, 30)),
        ("max-fs=3600;max-fr=24", (720, 24)),
        ("max-fs=240;max-fr=15", (180, 15)),
        ("max-fs=239", None),
        ("max-fr=0", None),
    ],
)
def test_vp8_respects_viewer_limits_before_installing_the_encoder(params, profile):
    pytest.importorskip("aiortc")
    sender = SimpleNamespace(_RTCRtpSender__encoder=None)
    codec = SimpleNamespace(mimeType="video/VP8", payloadType=97)
    channel = SimpleNamespace(sender=sender, _codecs=[codec])
    offer = (
        f"v=0\r\nm=video 9 UDP/TLS/RTP/SAVPF 97\r\na=rtpmap:97 VP8/90000\r\na=fmtp:97 {params}\r\n"
    )
    if profile is not None:
        assert native._profile(channel, offer, 30) == profile
        assert isinstance(sender._RTCRtpSender__encoder, native._Vp8)
    else:
        with pytest.raises(ValueError, match="Unsupported VP8"):
            native._profile(channel, offer, 30)
        assert sender._RTCRtpSender__encoder is None


def test_vp8_rate_control_ignores_short_dips_and_stays_local_to_one_viewer():
    pytest.importorskip("aiortc")
    encoder = native._Vp8()
    assert encoder._limit(1_500_000, 0) == 1080
    assert encoder._limit(3_000_000, 1) == 1080
    assert encoder._limit(1_500_000, 2) == 1080
    assert encoder._limit(1_500_000, 4) == 720
    assert encoder._limit(3_000_000, 10) == 720
    assert native._Vp8()._limit(4_000_000, 10) == 1080


def test_vp8_single_stall_keeps_full_resolution_and_sustained_load_reduces_it(monkeypatch):
    pytest.importorskip("aiortc")
    from aiortc.codecs import base
    from av import VideoFrame

    encoder = native._Vp8()
    now = 0.0
    config = getattr(base, "EncoderConfig", None)
    settings = config(max_payload_size=1110, target_bitrate=6_000_000) if config else None
    encoder.target_bitrate = 6_000_000
    pixels = np.full((1620, 1856), 128, np.uint8)
    image = VideoFrame.from_numpy_buffer(pixels, format="yuv420p")
    image.time_base = Fraction(1, 90000)
    clock = Mock()
    monkeypatch.setattr(native, "time", SimpleNamespace(monotonic=clock))

    def encode(cost):
        nonlocal now
        clock.side_effect = (now, now + cost)
        image.pts = round(now * 90000)
        chunks, _ = encoder.encode(image, config=settings)
        assert chunks
        now += max(1 / 30, cost)
        return encoder._codec.height

    for _ in range(60):
        assert encode(0.015) == 1080
    assert encode(0.450) == 1080
    for _ in range(29):
        assert encode(0.015) == 1080
    for _ in range(30):
        assert encode(0.045) == 1080
    assert encode(0.008) == 720


@pytest.mark.parametrize("interrupt", ["bandwidth", "small_source", "pause", "load"])
def test_vp8_recovers_only_after_stable_spare_capacity_and_cannot_oscillate(monkeypatch, interrupt):
    pytest.importorskip("aiortc")
    now = 0.0
    monkeypatch.setattr(native, "time", SimpleNamespace(monotonic=lambda: now))
    encoder = native._Vp8()
    other = native._Vp8()

    def measure(count, cost, *, bitrate=6_000_000, large=True):
        nonlocal now
        for _ in range(count):
            start = now
            now += cost
            encoder._record_cost(start, bitrate, large)
            now = max(now, start + 1 / 30)
        return encoder._limit(6_000_000, now)

    assert measure(30, 0.045) == 720
    assert other._limit(6_000_000, now) == 1080
    assert measure(570, 0.008) == 720
    if interrupt == "bandwidth":
        assert measure(1, 0.008, bitrate=3_000_000) == 720
    elif interrupt == "small_source":
        assert measure(1, 0.008, large=False) == 720
    elif interrupt == "pause":
        now += 5.0
    else:
        assert measure(30, 0.020) == 720
    assert measure(599, 0.008) == 720
    assert measure(1, 0.008) == 1080
    assert measure(30, 0.045) == 720
    # A machine which is always fast at 720p but slow at 1080p must
    # not keep switching or starting new encoders.
    assert measure(1800, 0.008) == 720


def test_vp8_cpu_budget_respects_a_lower_negotiated_rate(monkeypatch):
    pytest.importorskip("aiortc")
    now = 0.0
    monkeypatch.setattr(native, "time", SimpleNamespace(monotonic=lambda: now))
    encoder = native._Vp8(fps=15)
    for i in range(90):
        start = i / 15
        now = start + 0.045
        encoder._record_cost(start, 6_000_000, True)
    assert encoder._limit(6_000_000, now) == 1080


def test_vp8_reuses_context_through_upward_spikes_but_reduces_bitrate_immediately(monkeypatch):
    pytest.importorskip("aiortc")
    from aiortc.codecs import base
    from av import VideoFrame

    encoder = native._Vp8()
    now = 0.0
    monkeypatch.setattr(native, "time", SimpleNamespace(monotonic=lambda: now))
    image = VideoFrame.from_ndarray(np.zeros((120, 160), np.uint8), format="yuv420p")
    image.time_base = Fraction(1, 90000)

    def encode(at, rate):
        nonlocal now
        now = at
        image.pts = round(at * 90000)
        config = getattr(base, "EncoderConfig", None)
        settings = None
        if config:
            settings = config(max_payload_size=1110, target_bitrate=rate)
        else:
            encoder.target_bitrate = rate
        chunks, _ = encoder.encode(image, config=settings)
        assert chunks
        return encoder._codec

    first = encode(0, 4_000_000)
    for i in range(1, 16):
        assert encode(i / 5, 6_000_000 if i % 2 else 4_000_000) is first
    assert encode(3.99, 6_000_000) is first
    raised = encode(4, 6_000_000)
    assert raised is not first and raised.bit_rate == 6_000_000
    lowered = encode(4.04, 3_000_000)
    assert lowered is not raised and lowered.bit_rate == 3_000_000


@pytest.mark.parametrize(
    "mode",
    [
        "included",
        "off",
        "unavailable",
        "audio_lost",
        "window_closed",
        "frozen",
        "vp8",
        "h264",
        "limited",
    ],
)
async def test_real_peer_only_sends_game_tracks_and_releases_sources(monkeypatch, mode):
    rtc = pytest.importorskip("aiortc")
    calls = []
    lost = threading.Event()
    audio_closed = threading.Event()
    has_sound = mode not in ("off", "unavailable")
    planar = mode in ("vp8", "h264", "limited")
    if planar:
        cv = pytest.importorskip("cv2")
        bgra = np.full((1080, 1920, 4), [26, 196, 74, 255], np.uint8)
        i420 = cv.cvtColor(bgra, cv.COLOR_BGRA2YUV_I420)
        i420.flags.writeable = False

    class Source:
        pid = 123
        fps = 30
        pixel_format = "yuv420p" if planar else "bgr24"

        def __init__(self, kind):
            self.kind = kind
            calls.append(("open", kind, threading.get_ident()))

        def read(self):
            if lost.is_set():
                if self.kind == "video" and mode == "frozen":
                    return None
                if (self.kind == "video" and mode == "window_closed") or (
                    self.kind == "audio" and mode == "audio_lost"
                ):
                    calls.append(("lost", self.kind, threading.get_ident()))
                    raise OSError("the source closed")
            if self.kind == "audio":
                return b"\x00\x08" * (native._SAMPLES * 2)
            if planar:
                return i420
            # Mark pictures captured after the audio resource was released.
            level = 190 if audio_closed.is_set() else 91
            pixels = np.full((720, 1280, 3), level, np.uint8)
            pixels.flags.writeable = False
            return pixels

        def close(self):
            calls.append(("close", self.kind, threading.get_ident()))
            if self.kind == "audio":
                audio_closed.set()

    def sound(pid, stop):
        assert pid == Source.pid
        assert stop is sender._stop
        if mode == "unavailable":
            raise OSError("no process loopback")
        return Source("audio")

    def open_window(*, remote):
        assert not remote
        return Source("video")

    monkeypatch.setattr(native, "_window", open_window)
    monkeypatch.setattr(native, "_audio", sound)
    sender = native.NativeSender()
    viewer = rtc.RTCPeerConnection(rtc.RTCConfiguration(iceServers=[]))
    try:
        for kind in ("video", "audio"):
            channel = viewer.addTransceiver(kind, direction="recvonly")
            if kind == "video" and planar:
                # Offer H.264 first. Prefer VP8 where the viewer also supports it.
                codecs = channel.sender.getCapabilities("video").codecs
                if mode == "h264":
                    codecs = [c for c in codecs if c.mimeType == "video/H264"]
                channel.setCodecPreferences(sorted(codecs, key=lambda c: c.mimeType == "video/VP8"))
            native._bind_route(channel.sender.transport.transport.iceGatherer._connection, _LOCAL)
        await viewer.setLocalDescription(await viewer.createOffer())
        offer = _description(viewer.localDescription.sdp, _LOCAL, offer=True)
        assert offer
        if mode == "limited":
            line = next(s for s in offer.splitlines() if s.endswith(" VP8/90000"))
            payload = line.split(":")[1].split()[0]
            offer = offer.replace(line, f"{line}\r\na=fmtp:{payload} max-fs=3600;max-fr=24")
        sender.start(offer, _LOCAL, mode != "off")
        async with asyncio.timeout(10):
            while True:
                answer, failed = sender.status()
                assert not failed
                if answer:
                    break
                await asyncio.sleep(0.02)
            assert all(
                line.split()[4] == _LOCAL and line.split()[7] == "host"
                for line in answer.splitlines()
                if line.startswith("a=candidate:")
            )
            answer = _description(answer, _LOCAL, offer=False)
            assert answer
            assert not sender.streaming
            await viewer.setRemoteDescription(rtc.RTCSessionDescription(sdp=answer, type="answer"))
            video, sound_channel = viewer.getTransceivers()
            image = await video.receiver.track.recv()
            assert sender.streaming
            assert (image.width, image.height) == ((1920, 1080) if mode == "vp8" else (1280, 720))
            if planar:
                sample = image.to_ndarray(format="bgr24")[100, 100]
                assert np.allclose(sample, [26, 196, 74], atol=5)
            if has_sound:
                block = await sound_channel.receiver.track.recv()
                assert block.sample_rate == native._RATE
                assert block.to_ndarray().any()
            else:
                assert sound_channel.currentDirection == "inactive"
            if mode == "frozen":
                monkeypatch.setattr(native, "_VIDEO_TIMEOUT_S", 0.3)
            lost.set()
            if mode in ("window_closed", "frozen"):
                await asyncio.to_thread(sender._thread.join, 3)
                assert sender.status() == (None, True)
                assert not sender.streaming
            if mode == "audio_lost":
                # The receiver can have several decoded frames queued before
                # the sender even attempts its next audio read.
                assert await asyncio.to_thread(audio_closed.wait, 2)
                assert [(action, kind) for action, kind, _ in calls if action != "open"] == [
                    ("lost", "audio"),
                    ("close", "audio"),
                ]
                fresh = 0
                while fresh < 3:
                    picture = await video.receiver.track.recv()
                    if picture.to_ndarray(format="bgr24")[100, 100, 0] > 145:
                        fresh += 1
                assert sender.streaming and not sender.status()[1]
    finally:
        sender.close()
        await viewer.close()
        await asyncio.to_thread(sender._thread.join, 3)
    assert not sender._thread.is_alive()
    assert not sender.streaming
    assert len({tid for _, _, tid in calls}) == 1
    assert calls[0][2] != threading.get_ident()
    expected = ["video", "audio"] if has_sound else ["video"]
    assert [kind for action, kind, _ in calls if action == "open"] == expected
    assert [kind for action, kind, _ in calls if action == "close"] == expected[::-1]


# ---- Why the video ended: the viewer never arrived, it went, or the picture stopped ----


async def _watched(monkeypatch, steps: list[str]) -> str:
    """What the watch says after *steps*: a state of the peer, ``no picture`` in time, a
    ``track put away`` by the sender whose viewer closed, or a ``capture ends``."""
    emitter = pytest.importorskip("pyee").EventEmitter
    monkeypatch.setattr(native, "_VIDEO_TIMEOUT_S", 0.25)
    monkeypatch.setattr(native, "_DISCONNECT_GRACE_S", 0.05)
    loop = asyncio.get_running_loop()
    peer, video = emitter(), emitter()
    peer.connectionState = "new"
    video.readyState = "live"
    video.last_frame = loop.time()
    connected = threading.Event()
    watch = asyncio.ensure_future(native._watch_video(peer, video, connected))
    await asyncio.sleep(0)
    for step in steps:
        if step == "no picture":
            break
        if step in ("track put away", "capture ends"):
            video.no_source = step == "capture ends"
            video.readyState = "ended"
            video.emit("ended")
        elif step == "wait":
            video.last_frame = loop.time()
            await asyncio.sleep(0.12)  # longer than the grace of a disconnect
            video.last_frame = loop.time()
        else:
            peer.connectionState = step
            peer.emit("connectionstatechange")
        await asyncio.sleep(0)
    reason = await asyncio.wait_for(watch, 2)
    assert not connected.is_set()
    return reason


@pytest.mark.parametrize(
    ("steps", "reason"),
    [
        (["connecting", "failed"], "path"),
        (["connecting", "closed"], "path"),
        (["connecting", "no picture"], "path"),
        (["no picture"], "path"),
        (["connecting", "disconnected", "wait"], "path"),
        (["connecting", "track put away"], "path"),
        (["connecting", "capture ends"], "window"),
        (["connected", "failed"], "lost"),
        (["connected", "closed"], "lost"),
        (["connected", "disconnected", "wait"], "lost"),
        (["connecting", "connected", "disconnected", "connected", "failed"], "lost"),
        (["connected", "no picture"], "window"),
        (["connected", "capture ends"], "window"),
        (["connected", "track put away"], "lost"),
        (["connected", "connecting", "no picture"], "lost"),
        (["connected", "disconnected", "connected", "wait", "no picture"], "window"),
    ],
)
async def test_the_watch_says_why_the_video_ended(monkeypatch, steps, reason):
    assert await _watched(monkeypatch, steps) == reason
    assert reason in native.ENDINGS


def test_a_sender_has_no_cause_until_it_ends_by_itself():
    sender = native.NativeSender(remote=True)
    sender._why = "route"
    assert sender.reason == "", "it has not ended"
    sender._result = (None, True)
    assert sender.reason == "route"
    sender.close()
    assert sender.reason == "", "one that is told to stop has no cause"


async def test_a_capture_that_ends_marks_its_track_and_a_healthy_one_does_not():
    pytest.importorskip("aiortc")
    from aiortc.mediastreams import MediaStreamError

    pixels = np.zeros((4, 4, 3), np.uint8)
    source = Mock()
    source.read.return_value = pixels
    track = native._video_track(source, 30)
    assert await track.recv() and track.no_source is False and track.readyState == "live"
    source.read.side_effect = RuntimeError("Live for Speed window changed")
    with pytest.raises(MediaStreamError):
        await track.recv()
    assert track.no_source is True and track.readyState == "ended"


def test_a_sender_of_the_local_network_writes_no_line_about_the_internet(monkeypatch, caplog):
    pytest.importorskip("aiortc")
    monkeypatch.setattr(native, "_window", Mock(side_effect=RuntimeError("no game")))
    caplog.set_level(logging.WARNING, logger=native.__name__)
    sender = native.NativeSender()
    sender._run("not a description", "192.168.1.20", False)
    assert sender.status() == (None, True) and sender.reason == "window"
    assert "Observer video unavailable (RuntimeError)" in caplog.text
    assert "Internet" not in caplog.text
