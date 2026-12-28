"""One opt-in, send-only WebRTC connection for Studio's live game window.

The HTTP server supplies a validated, receive-only offer. LAN pairing uses
the local socket interface. The opt-in Internet sender uses the route to
one verified public IPv4 peer. Only the worker touches capture objects,
media libraries or network transports.
"""

from __future__ import annotations

import asyncio
import logging
import os
import socket
import threading
import time
from contextlib import ExitStack, closing, suppress
from fractions import Fraction
from ipaddress import IPv4Address
from typing import Any

from .observer_signal import DISCONNECT_GRACE_S, STUN_SERVER

_LOG = logging.getLogger(__name__)
_VIDEO_TIMEOUT_S = 10.0
_BITRATE_RISE_S = 1.0
_HD_RECOVERY_BPS = 3_500_000
_COST_WINDOW = 30  # One second at full rate.
_RECOVERY_WINDOWS = 20
_RATE = 48000
_SAMPLES = _RATE // 50  # One 20 ms packet.
_PACKET = _SAMPLES * 4  # Signed 16-bit stereo.
#: The STUN server answers at this port too. Asked from one socket, the two answers
#: say whether the router keeps one public port for every destination.
_STUN_OTHER_PORT = 53
_PORT_PROBE_S = 2.0
#: Why the video of a viewer ended, when it did so by itself. The viewer is told.
#: ``route``: this PC found no public address. ``window``: no picture of the game.
#: ``path``: the two networks never met. ``nat``: the same, and the router of this
#: PC gives another public port for each destination. ``lost``: it was playing.
ENDINGS = frozenset({"route", "window", "path", "nat", "lost"})


def _window(*, remote: bool) -> Any:
    from .observer_native_window import GameWindow

    return GameWindow(remote=remote)


def _audio(pid: int, stop: threading.Event) -> Any:
    from .observer_native_audio import GameAudio

    return GameAudio(pid, stop)


def _pcm(pending: bytearray, incoming: bytes) -> bytes:
    """Bound latency if the encoder stalls. Never replay an earlier sample."""
    if not pending and len(incoming) == _PACKET:
        return incoming
    pending.extend(incoming)
    if len(pending) > 3 * _PACKET:
        del pending[: -2 * _PACKET]
    packet = bytes(pending[:_PACKET])
    del pending[:_PACKET]
    return packet.ljust(_PACKET, b"\0")


def _bind_route(ice: Any, local: str) -> None:
    # aiortc has no public interface selector. Restrict only this peer's
    # aioice connection before gathering. Never patch global enumeration
    # or open sockets on other adapters. Include loopback for local viewing.
    original = ice.get_component_candidates

    def gather(component: int, addresses: list[str]) -> Any:
        return original(component=component, addresses=[local])

    ice.get_component_candidates = gather


async def _port_changes(local: str) -> bool | None:
    """Whether the router gives this PC another public port for another destination.

    A viewer is told the port that the STUN server sees. One socket asks that
    server at two of its ports: with the same answer from both, what the viewer
    is told is where it reaches this PC. ``None`` when an answer is missing.
    Only a transaction number travels in each question.
    """
    from aioice import stun

    host, _, port = STUN_SERVER.removeprefix("stun:").rpartition(":")
    asked: dict[bytes, int] = {}
    seen: dict[int, tuple[str, int]] = {}
    both = asyncio.Event()

    class Ask(asyncio.DatagramProtocol):
        def datagram_received(self, data: bytes, addr: Any) -> None:
            try:
                answer = stun.parse_message(data)
            except ValueError:
                return
            where = answer.attributes.get("XOR-MAPPED-ADDRESS")
            if answer.transaction_id in asked and where:
                seen[asked[answer.transaction_id]] = (where[0], where[1])
                if len(seen) == len(asked):
                    both.set()

    loop = asyncio.get_running_loop()
    transport = None
    try:
        found = await loop.getaddrinfo(host, None, family=socket.AF_INET, type=socket.SOCK_DGRAM)
        server = found[0][4][0]
        transport, _ = await loop.create_datagram_endpoint(Ask, local_addr=(local, 0))
        questions = {
            to: stun.Message(stun.Method.BINDING, stun.Class.REQUEST, os.urandom(12))
            for to in (int(port), _STUN_OTHER_PORT)
        }
        asked.update({question.transaction_id: to for to, question in questions.items()})
        for _again in range(2):  # a datagram may be lost
            for to, question in questions.items():
                if to not in seen:
                    transport.sendto(bytes(question), (server, to))
            with suppress(TimeoutError):
                await asyncio.wait_for(both.wait(), _PORT_PROBE_S / 2.0)
    except (OSError, ValueError):
        return None
    finally:
        if transport is not None:
            transport.close()
    if len(seen) < len(questions):
        return None
    return len(set(seen.values())) > 1


def _said_so(probe: asyncio.Future[bool | None] | None) -> bool:
    """A question that was answered, and with a yes. Anything else is not known."""
    return (
        probe is not None
        and probe.done()
        and not probe.cancelled()
        and probe.exception() is None
        and probe.result() is True
    )


def _remote_route(address: str) -> str:
    """Ask the OS for one source interface. No datagram is sent here."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as route:
        route.connect((address, 3478))
        local = IPv4Address(route.getsockname()[0])
    if local.is_loopback or local.is_unspecified or local.is_link_local:
        raise OSError("No outgoing route")
    return str(local)


def _restrict_checks(ice: Any, address: str) -> None:
    # ICE can learn a peer-reflexive candidate even after the initial SDP.
    # NAT can change the port, but never let a check add a different host.
    receive = ice.request_received

    def checked(message: Any, addr: tuple[str, int], protocol: Any) -> None:
        if addr[0] == address and 1024 <= addr[1] <= 65535:
            receive(message, addr, protocol)

    ice.request_received = checked


def _fit(frame: Any, limit: int) -> Any:
    if frame.width <= limit * 16 // 9 and frame.height <= limit:
        return frame
    from .observer_native_window import _size

    width, height = _size(frame.width, frame.height, limit=limit)
    return frame.reformat(width=width, height=height, format="yuv420p")


class _Vp8:
    """Per-viewer libvpx rate control. Leave aiortc's packetizer and RTP feedback intact."""

    def __init__(self, fps: int = 30) -> None:
        from aiortc.codecs.vpx import Vp8Encoder

        self._wire = Vp8Encoder()
        self.target_bitrate = 4_000_000  # aiortc versions before EncoderConfig.
        self._codec: Any = None
        self._limited = False
        self._since: float | None = None
        self._rise_since: float | None = None
        self._fps = fps
        self._costs: list[float] = []
        self._last_sample = 0.0
        self._healthy_windows = 0
        self._retried = False
        self._slow = False

    def reset(self) -> None:
        self._codec = None
        self._rise_since = None
        self._costs.clear()
        self._healthy_windows = 0

    def _rate_changed(self, current: int, target: int, now: float) -> bool:
        # A rebuilt libvpx context starts with a large keyframe. Respond to
        # congestion immediately but wait out short upward feedback swings.
        if target - current > current * 0.2:
            if self._rise_since is None:
                self._rise_since = now
            return now - self._rise_since >= _BITRATE_RISE_S
        self._rise_since = None
        return current - target > current * 0.2

    def _limit(self, bitrate: int, now: float) -> int:
        # A sustained shortfall matters, not an isolated feedback packet.
        switch = bitrate >= _HD_RECOVERY_BPS if self._limited else bitrate < 2_500_000
        if not switch:
            self._since = None
        elif self._since is None:
            self._since = now
        elif now - self._since >= (5 if self._limited else 2):
            self._limited = not self._limited
            self._since = None
        return 720 if self._limited or self._slow else 1080

    def _record_cost(self, start: float, bitrate: int, large_source: bool) -> None:
        # A small source or a bandwidth cap says nothing about the cost of
        # full resolution. Probe at most once per connection, on real frames.
        eligible = (
            large_source
            and not self._limited
            and (not self._slow or (not self._retried and bitrate >= _HD_RECOVERY_BPS))
        )
        if not eligible or start - self._last_sample > 1.0:
            self._costs.clear()
            self._healthy_windows = 0
        if not eligible:
            return
        self._last_sample = time.monotonic()
        # Measure in frame periods at the negotiated rate. One keyframe or
        # scheduler stall cannot represent more than two periods of work.
        self._costs.append(min(2.0, (self._last_sample - start) * self._fps))
        if len(self._costs) < _COST_WINDOW:
            return
        mean = sum(self._costs) / _COST_WINDOW
        if self._slow:
            # 1080p has 2.25 times as many pixels as 720p. Require spare
            # capacity for that step across consecutive windows before trying.
            self._healthy_windows = self._healthy_windows + 1 if mean < 0.4 else 0
            if self._healthy_windows >= _RECOVERY_WINDOWS:
                self._slow = False
                self._retried = True
        elif mean > 1.0 and sum(cost > 1.0 for cost in self._costs) >= _COST_WINDOW // 5:
            self._slow = True
            self._healthy_windows = 0
        self._costs.clear()

    def encode(self, frame: Any, force_keyframe: bool = False, *, config: Any = None) -> Any:
        import av

        start = time.monotonic()
        target = getattr(config, "target_bitrate", None)
        bitrate = max(250_000, min(6_000_000, self.target_bitrate if target is None else target))
        limit = self._limit(bitrate, start)
        large_source = frame.width > 1280 or frame.height > 720
        frame = _fit(frame, limit)
        codec = self._codec
        if (
            codec is None
            or codec.width != frame.width
            or codec.height != frame.height
            or self._rate_changed(codec.bit_rate, bitrate, start)
        ):
            codec = av.CodecContext.create("libvpx", "w")
            codec.width, codec.height = frame.width, frame.height
            codec.pix_fmt = "yuv420p"
            codec.bit_rate = bitrate
            codec.time_base = frame.time_base
            codec.framerate = Fraction(30)
            codec.thread_count = 4 if frame.width * frame.height > 1280 * 720 else 2
            codec.options = {
                "deadline": "realtime",
                "cpu-used": "8",
                "lag-in-frames": "0",
                "bufsize": str(bitrate),
                "minrate": str(bitrate),
                "maxrate": str(bitrate),
            }
            self._codec = codec
            self._rise_since = None
        if force_keyframe:
            frame.pict_type = av.video.frame.PictureType.I
        packets = codec.encode(frame)
        if not packets:
            return [], frame.pts
        self._record_cost(start, bitrate, large_source)
        return self._wire.pack(packets[0], **({"config": config} if config else {}))


def _profile(channel: Any, sdp: str, fps: int) -> tuple[int, int]:
    """Use 1080p only for negotiated VP8. aiortc offers H.264 at level 3.1."""
    from aiortc.sdp import SessionDescription

    sender = channel.sender
    codec = next(
        (c for c in getattr(channel, "_codecs", ()) if c.mimeType.lower() != "video/rtx"), None
    )
    if not codec or codec.mimeType.lower() != "video/vp8":
        return 720, fps
    # aiortc has no public per-sender encoder factory. Never raise its
    # process-wide 1.5 Mbps ceiling or modify any other connection.
    if getattr(sender, "_RTCRtpSender__encoder", False) is not None:
        return 720, fps
    media = next(m for m in SessionDescription.parse(sdp).media if m.kind == "video")
    params = next(c.parameters for c in media.rtp.codecs if c.payloadType == codec.payloadType)
    blocks = int(params.get("max-fs", 8160) or 0)
    rate = min(fps, int(params.get("max-fr", fps) or 0))
    # Count 16x16 macroblocks in the widest supported image for each height.
    for height in (1080, 720, 540, 360, 180):
        if rate > 0 and ((height + 8) // 9) * ((height + 15) // 16) <= blocks:
            sender._RTCRtpSender__encoder = _Vp8(fps=rate)
            return height, rate
    raise ValueError("Unsupported VP8 frame size or frame rate")


def _video_track(
    source: Any, fps: int = 30, *, limit: int = 1080, first_frame: threading.Event | None = None
) -> Any:
    from aiortc import VideoStreamTrack
    from aiortc.mediastreams import MediaStreamError
    from av import VideoFrame

    loop = asyncio.get_running_loop()
    start = loop.time()
    interval = 1 / fps

    class Picture(VideoStreamTrack):
        due = start
        last_frame = start
        #: The capture ended. A track also ends when its viewer goes.
        no_source = False

        async def recv(self) -> VideoFrame:
            await asyncio.sleep(max(0, self.due - loop.time()))
            while True:
                try:
                    pixels = source.read()
                except Exception:
                    self.no_source = True
                    self.stop()
                    raise MediaStreamError from None
                if pixels is not None:
                    break
                # The game's capture callback and this sender have separate
                # clocks. Just missing a frame must not cost a full interval.
                await asyncio.sleep(interval / 4)
            now = loop.time()
            self.due = max(self.due, now - 0.01) + interval
            if getattr(source, "pixel_format", None) == "yuv420p":
                # Each peer owns its timestamps and picture type, and holds
                # an independent reference to the same immutable pixels.
                frame = VideoFrame.from_numpy_buffer(pixels, format="yuv420p")
            else:
                frame = VideoFrame.from_ndarray(pixels, format="bgr24")
            frame = _fit(frame, limit)
            # Use elapsed time, so dropped game frames do not slow the clock.
            frame.pts = round((now - start) * 90000)
            frame.time_base = Fraction(1, 90000)
            self.last_frame = now
            if first_frame is not None and not first_frame.is_set():
                first_frame.set()
            return frame

    return Picture()


def _audio_track(source: Any) -> Any:
    from aiortc import AudioStreamTrack
    from aiortc.mediastreams import MediaStreamError
    from av import AudioFrame

    pending = bytearray()
    loop = asyncio.get_running_loop()

    class Sound(AudioStreamTrack):
        pts = 0
        start: float | None = None

        async def recv(self) -> AudioFrame:
            if self.start is None:
                self.start = loop.time()
            else:
                await asyncio.sleep(max(0, self.start + self.pts / _RATE - loop.time()))
            # Keep the 20 ms clock anchored at the first read. When a whole
            # packet is missed, skip to the nearest live block instead of
            # sending a burst with timestamps that now lag behind the video.
            elapsed = round((loop.time() - self.start) * _RATE)
            skipped = elapsed >= self.pts + _SAMPLES
            if skipped:
                self.pts = (elapsed + _SAMPLES // 2) // _SAMPLES * _SAMPLES
                pending.clear()
            frame = AudioFrame(format="s16", layout="stereo", samples=_SAMPLES)
            try:
                data = source.read()
            except Exception:
                self.stop()
                raise MediaStreamError from None
            frame.planes[0].update(_pcm(pending, data[-_PACKET:] if skipped else data))
            frame.sample_rate = _RATE
            frame.pts = self.pts
            frame.time_base = Fraction(1, _RATE)
            self.pts += _SAMPLES
            return frame

    return Sound()


async def _watch_video(peer: Any, video: Any, connected: threading.Event) -> str:
    """Keep a brief transport interruption separate from losing the source.

    Returns why it ended, one of :data:`ENDINGS`: the viewer never arrived
    (``path``), it was there and went (``lost``), or it was there and the
    picture of the game stopped (``window``).
    """
    loop = asyncio.get_running_loop()
    ended = asyncio.Event()
    disconnect: asyncio.TimerHandle | None = None
    arrived = False

    def check_peer() -> None:
        nonlocal disconnect, arrived
        if peer.connectionState == "connected":
            connected.set()
            arrived = True
        else:
            connected.clear()
        if peer.connectionState == "disconnected":
            # Match the browser's grace period without extending it on
            # repeated notifications. Some aiortc versions skip this state.
            if disconnect is None:
                disconnect = loop.call_later(DISCONNECT_GRACE_S, ended.set)
            return
        if disconnect is not None:
            disconnect.cancel()
            disconnect = None
        if peer.connectionState in ("closed", "failed"):
            ended.set()

    peer.on("connectionstatechange", check_peer)
    video.on("ended", ended.set)
    try:
        check_peer()
        # Audio can still flow while a minimised window has stopped producing
        # pictures. A disconnect must never extend the capture timeout.
        while not ended.is_set() and video.readyState == "live":
            remaining = _VIDEO_TIMEOUT_S - (loop.time() - video.last_frame)
            if remaining <= 0:
                break
            with suppress(TimeoutError):
                await asyncio.wait_for(ended.wait(), min(remaining, 1.0))
    finally:
        connected.clear()
        if disconnect is not None:
            disconnect.cancel()
        peer.remove_listener("connectionstatechange", check_peer)
        video.remove_listener("ended", ended.set)
    if getattr(video, "no_source", False):
        return "window"  # the capture ended
    if not arrived:
        # No picture is asked for before the viewer arrives: the wait for the
        # first one was the wait for the viewer.
        return "path"
    # A sender whose viewer closes puts the track away, and may do so before the
    # peer says that it is no longer connected.
    waiting = peer.connectionState == "connected" and video.readyState == "live"
    return "window" if waiting else "lost"


class NativeSender:
    """A single-use sender. Starting and revoking a grant never wait for I/O."""

    def __init__(self, *, remote: bool = False) -> None:
        self._remote = remote
        self._stop = threading.Event()
        self._connected = threading.Event()
        self._first_frame = threading.Event()
        self._result: tuple[str | None, bool] = (None, False)
        # Why it would end if it ended now, and in the end why it did.
        self._why = ""
        self._thread: threading.Thread | None = None
        self._task: asyncio.Task[None] | None = None

    def start(self, sdp: str, address: str, audio: bool) -> None:
        if self._thread is not None or self._stop.is_set():
            raise RuntimeError("The live video grant has already been used")
        self._thread = threading.Thread(
            target=self._run, args=(sdp, address, audio), daemon=True, name="observer-video"
        )
        self._thread.start()

    def status(self) -> tuple[str | None, bool]:
        return (None, False) if self._stop.is_set() else self._result

    @property
    def reason(self) -> str:
        """One of :data:`ENDINGS` once it has ended by itself, when the cause is known."""
        return self._why if self._result[1] and not self._stop.is_set() else ""

    @property
    def streaming(self) -> bool:
        """A connected receiver has started consuming the game video track.

        A short pause keeps the existing video timeout, without a second
        per-frame deadline that could flicker while LFS is paused.
        """
        return self._connected.is_set() and self._first_frame.is_set() and not self._stop.is_set()

    def close(self) -> None:
        self._stop.set()
        task = self._task
        if task is not None:
            # A stop can arrive during ICE gathering, before any track exists.
            # Keep cancellation on the peer's loop and out of its cleanup.
            with suppress(RuntimeError):  # The worker may already have exited.
                task.get_loop().call_soon_threadsafe(self._cancel, task)

    def _cancel(self, task: asyncio.Task[None]) -> None:
        if self._task is task and not task.cancelling():
            task.cancel()

    def _run(self, sdp: str, address: str, audio: bool) -> None:
        try:
            with ExitStack() as stack:
                if self._remote:
                    # Third-party ICE info logs contain candidate pairs and
                    # peer debug logs include entire SDP credentials. Silence
                    # only this worker while leaving LAN diagnostics intact.
                    worker = threading.get_ident()

                    def other_thread(record: logging.LogRecord) -> bool:
                        return record.thread != worker

                    for name in ("aioice.ice", "aiortc.rtcpeerconnection"):
                        logger = logging.getLogger(name)
                        logger.addFilter(other_thread)
                        stack.callback(logger.removeFilter, other_thread)
                with suppress(asyncio.CancelledError):
                    asyncio.run(self._send(sdp, address, audio))
        except Exception as exc:
            # Browser offers and failures may contain private addresses.
            _LOG.warning("Observer video unavailable (%s)", type(exc).__name__)
        finally:
            self._result = (None, True)
            if self._remote and not self._stop.is_set():
                # The cause alone: no address, name or description of either side.
                _LOG.warning("Observer Internet video ended (%s)", self._why or "unknown")

    async def _send(self, sdp: str, address: str, audio: bool) -> None:
        from aiortc import RTCConfiguration, RTCPeerConnection, RTCSessionDescription

        if self._stop.is_set():
            return
        if self._remote:
            from aiortc import RTCIceServer

            from .observer_signal import public_ipv4

            if not public_ipv4(address):
                return
            self._why = "route"
            local = _remote_route(address)
            self._why = ""
            servers = [RTCIceServer(urls=STUN_SERVER)]
        else:
            if not IPv4Address(address).is_private:
                return
            local, servers = address, []
        peer = RTCPeerConnection(RTCConfiguration(iceServers=servers))
        # Asked beside the rest, and only read if the viewer never arrives.
        probe = asyncio.ensure_future(_port_changes(local)) if self._remote else None
        if probe is not None:
            # Nobody may come to ask: what it ends with is taken here.
            probe.add_done_callback(lambda task: task.cancelled() or task.exception())
        with ExitStack() as stack:
            try:
                self._task = asyncio.current_task()
                if self._stop.is_set():
                    return
                if "m=video " in sdp:
                    picture = peer.addTransceiver("video", direction="sendonly")
                    codecs = picture.sender.getCapabilities("video").codecs
                    picture.setCodecPreferences(
                        sorted(codecs, key=lambda c: c.mimeType.lower() != "video/vp8")
                    )
                await peer.setRemoteDescription(RTCSessionDescription(sdp=sdp, type="offer"))
                channels = peer.getTransceivers()
                transports = {channel.sender.transport.transport for channel in channels}
                if self._remote and len(transports) != 1:
                    return  # The remote viewer must bundle audio and video.
                for ice in transports:
                    _bind_route(ice.iceGatherer._connection, local)
                    if self._remote:
                        _restrict_checks(ice.iceGatherer._connection, address)
                        # STUN can time out. Do not start capture during the
                        # wait, after revocation, or without a usable route.
                        self._why = "route"
                        await ice.iceGatherer.gather()
                        if not any(
                            public_ipv4(candidate.ip)
                            and candidate.type in {"host", "srflx"}
                            and candidate.protocol.lower() == "udp"
                            and 1024 <= candidate.port <= 65535
                            for candidate in ice.iceGatherer.getLocalCandidates()
                        ):
                            return
                        self._why = ""

                if self._stop.is_set():
                    return
                self._why = "window"
                window = stack.enter_context(closing(_window(remote=self._remote)))
                self._why = ""
                if self._stop.is_set():
                    return
                picture = next(c for c in channels if c.kind == "video")
                limit, fps = _profile(picture, sdp, window.fps)
                video = _video_track(window, fps, limit=limit, first_frame=self._first_frame)
                for channel in channels:
                    if channel.kind == "video":
                        channel.sender.replaceTrack(video)
                    elif channel.kind == "audio" and audio:
                        sound = stack.enter_context(ExitStack())
                        try:
                            source = sound.enter_context(closing(_audio(window.pid, self._stop)))
                            track = _audio_track(source)
                            track.on("ended", sound.close)
                            channel.sender.replaceTrack(track)
                        except Exception:
                            sound.close()
                            if self._stop.is_set():
                                return
                            _LOG.info("LFS application audio unavailable")
                    channel.direction = "sendonly" if channel.sender.track else "inactive"
                if self._stop.is_set():
                    return
                await peer.setLocalDescription(await peer.createAnswer())
                if self._stop.is_set() or "a=candidate:" not in peer.localDescription.sdp:
                    return
                self._result = (peer.localDescription.sdp, False)
                why = await _watch_video(peer, video, self._connected)
                if why == "path" and _said_so(probe):
                    why = "nat"
                self._why = why
            finally:
                if probe is not None:
                    probe.cancel()
                self._task = None
                # Do not keep a grant busy, or hand out its previous answer,
                # while the old transports and capture resources drain.
                self._result = (None, True)
                await peer.close()
