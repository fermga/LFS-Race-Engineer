"""Remote Observer signalling and media. All datagrams stay on loopback."""

import asyncio
import logging
import threading
from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace
from unittest.mock import Mock

import numpy as np
import pytest

from lfs_telemetry.app import observer_native as native
from lfs_telemetry.app import observer_remote_video as remote
from lfs_telemetry.app.observer_signal import _description

_VIEWER = "8.8.8.8"
_HOST = "1.1.1.1"
_LOCAL = "127.0.0.1"
_CANDIDATE = f"a=candidate:51 1 UDP 12345 {_VIEWER} 53000 typ srflx raddr 10.1.2.3 rport 52341"
_OFFER = (
    "v=0\r\no=someone 1 1 IN IP4 192.168.1.20\r\ns=browser.local\r\nt=0 0\r\n"
    "a=group:BUNDLE 0 1\r\na=sendrecv\r\n"
    "m=video 52341 UDP/TLS/RTP/SAVPF 96\r\nc=IN IP4 192.168.1.20\r\n"
    "a=rtcp:52341 IN IP4 192.168.1.20\r\na=mid:0\r\na=recvonly\r\n"
    "a=candidate:1 1 UDP 321 abc.local 52341 typ host generation 0\r\n"
    "a=candidate:2 1 UDP 321 192.168.1.20 52341 typ host\r\n"
    "a=remote-candidates:1 10.1.2.3 52341\r\n"
    f"{_CANDIDATE}\r\na=end-of-candidates\r\n"
    "m=audio 0 UDP/TLS/RTP/SAVPF 109\r\na=bundle-only\r\na=mid:1\r\na=recvonly\r\n"
)
_ANSWER = _OFFER.replace("a=recvonly", "a=sendonly").replace(_VIEWER, _HOST)
_JOIN = {"action": "join", "sdp": _OFFER}


@pytest.fixture
def session(monkeypatch):
    instances = []
    now = Mock(return_value=10.0)

    def sender(*, remote):
        assert remote
        instance = Mock()
        instance.status.return_value = (None, False)
        instances.append(instance)
        return instance

    monkeypatch.setattr(remote, "NativeSender", sender)
    monkeypatch.setattr(remote, "time", SimpleNamespace(monotonic=now))
    return remote.RemoteVideo(audio=True), instances, now


def test_only_verified_udp_endpoint_without_private_addresses_or_extra_adapters(session):
    grant, senders, _ = session
    alternatives = (
        f"a=candidate:1 1 udp 1245 {_VIEWER} 52511 typ host\r\n"
        f"a=candidate:2 1 udp 1245 {_HOST} 52510 typ srflx\r\n"
    )
    status, viewer = grant.exchange(dict(_JOIN, sdp=_OFFER + alternatives), _VIEWER)
    assert status == 200 and set(viewer) == {"token"}
    sender = senders[0]
    offer, address, audio = sender.start.call_args.args
    assert address == _VIEWER and audio
    sender.status.return_value = (_ANSWER + alternatives, False)
    poll = dict(viewer, action="poll")
    status, reply = grant.exchange(poll, _VIEWER)
    assert status == 200
    for sdp, peer in [(offer, _VIEWER), (reply["sdp"], _HOST)]:
        assert sdp.count("a=candidate:") == 1
        assert f"udp 12345 {peer} 53000 typ srflx" in sdp
        for invalid in ("192.168.", ".local", "10.1.", "52341", "5251", "remote-candidates"):
            assert invalid not in sdp
    assert grant.exchange(poll, _VIEWER) == (200, {"sdp": None})
    # LAN has no STUN server and still resolves browser mDNS to its own route.
    lan = _description(_OFFER, "192.168.1.20", offer=True)
    assert "192.168.1.20 52341 typ host" in lan and _VIEWER not in lan


def test_bad_peer_endpoint_or_direction_never_opens_game_capture(session):
    grant, senders, _ = session
    for bad in (
        _LOCAL,
        "0.0.0.0",
        "10.0.0.1",
        "100.64.0.1",
        "169.254.1.1",
        "192.0.2.3",
        "224.1.2.3",
        "255.255.255.255",
        "::1",
        "2606:4700:4700::1111",
        "box.local",
        "",
    ):
        assert grant.exchange(dict(_JOIN, sdp=_OFFER.replace(_VIEWER, bad)), bad)[0] == 403
    for bad in (
        _OFFER.replace(_CANDIDATE, ""),
        _OFFER.replace(_VIEWER, _HOST),
        _OFFER.replace("53000", "53"),
        _OFFER.replace("53000", "65536"),
        _OFFER.replace("12345", "9999999999"),
        _OFFER.replace("srflx", "relay"),
        _OFFER.replace("1 UDP", "1 TCP"),
        _OFFER.replace("1 UDP", "2 UDP"),
        _OFFER.replace("a=recvonly", "a=sendrecv"),
        _OFFER.replace("a=recvonly", "a=sendonly "),
        _OFFER.replace("m=video 52341", "m=video 0"),
        _OFFER + "a=sendrecv:extra\r\n",
        _OFFER + "m=application 9 UDP/DTLS/SCTP webrtc-datachannel\r\n",
        _OFFER + "a=sendonly\r\n",
        _OFFER + "π",
        {},
    ):
        assert grant.exchange(dict(_JOIN, sdp=bad), _VIEWER)[0] == 400
    assert grant.exchange(dict(_JOIN, sdp="a" * 65537), _VIEWER)[0] == 413
    assert grant.exchange(dict(_JOIN, code="123456"), _VIEWER)[0] == 400
    assert grant.exchange({"action": "start"}, _VIEWER)[0] == 400
    assert not senders


def test_one_viewer_heartbeat_route_binding_stop_retry_and_permanent_revocation(session, caplog):
    grant, senders, now = session
    with ThreadPoolExecutor(max_workers=4) as pool:
        replies = list(pool.map(lambda _: grant.exchange(_JOIN, _VIEWER), range(4)))
    assert sorted(status for status, _ in replies) == [200, 409, 409, 409]
    assert len(senders) == 1
    viewer = next(reply for status, reply in replies if status == 200)
    token = viewer["token"]
    poll, stop = dict(viewer, action="poll"), dict(viewer, action="stop")
    assert grant.exchange(dict(viewer, action="answer", sdp=_ANSWER), _VIEWER)[0] == 400
    assert grant.exchange(dict(poll, insets="0,0,0,0"), _VIEWER)[0] == 400
    for cmd in (poll, stop):
        assert grant.exchange(cmd, _HOST)[0] == 403
        assert grant.exchange(dict(cmd, token="wrong"), _VIEWER)[0] == 403
        assert grant.exchange(dict(cmd, token="π"), _VIEWER)[0] == 400
    now.return_value = 19
    assert grant.exchange(poll, _VIEWER) == (200, {"sdp": None})
    senders[0].streaming = True
    assert not grant.streaming
    senders[0].status.return_value = (_ANSWER, False)
    assert grant.exchange(poll, _VIEWER)[1]["sdp"]
    now.return_value = 30
    assert grant.streaming
    grant.expire()
    senders[0].close.assert_not_called()
    now.return_value = 31
    assert not grant.streaming
    grant.expire()
    senders[0].close.assert_called_once()
    assert grant.exchange(poll, _VIEWER)[0] == 403
    next_viewer = grant.exchange(_JOIN, _VIEWER)[1]
    assert next_viewer != viewer and grant.exchange(stop, _VIEWER)[0] == 403
    assert grant.exchange(dict(next_viewer, action="stop"), _VIEWER) == (200, {})
    senders[1].close.assert_called_once()
    assert grant.exchange(_JOIN, _VIEWER)[0] == 200
    grant.close()
    grant.close()
    senders[2].close.assert_called_once()
    assert grant.exchange(_JOIN, _VIEWER)[0] == 403
    assert token not in caplog.text


def test_sender_failure_or_no_public_route_releases_grant(session):
    grant, senders, _ = session
    for reply in ((None, True), (_ANSWER.replace(_HOST, "10.1.1.2"), False), (_OFFER, False)):
        status, viewer = grant.exchange(_JOIN, _VIEWER)
        assert status == 200
        senders[-1].status.return_value = reply
        assert grant.exchange(dict(viewer, action="poll"), _VIEWER)[0] in (403, 409)
        senders[-1].close.assert_called_once()
        assert grant.exchange(dict(viewer, action="poll"), _VIEWER)[0] == 403


def test_a_peer_reflexive_ice_check_cannot_change_the_authenticated_address():
    receive = Mock()
    ice = SimpleNamespace(request_received=receive)
    native._restrict_checks(ice, _VIEWER)
    for addr in [(_HOST, 50000), (_LOCAL, 50000), (_VIEWER, 80)]:
        ice.request_received(None, addr, None)
    receive.assert_not_called()
    ice.request_received(None, (_VIEWER, 51555), None)
    receive.assert_called_once_with(None, (_VIEWER, 51555), None)


async def _loopback_nat(monkeypatch):
    """Two public addresses in SDP, backed exclusively by loopback sockets."""
    from aioice import ice, stun

    addresses = {}
    viewer_thread = threading.get_ident()

    class StunServer(asyncio.DatagramProtocol):
        def connection_made(self, transport):
            self.transport = transport

        def datagram_received(self, packet, addr):
            request = stun.parse_message(packet)
            response = stun.Message(
                stun.Method.BINDING, stun.Class.RESPONSE, request.transaction_id
            )
            response.attributes["XOR-MAPPED-ADDRESS"] = (addresses[addr[1]], addr[1])
            self.transport.sendto(bytes(response), addr)

    transport, _ = await asyncio.get_running_loop().create_datagram_endpoint(
        StunServer, local_addr=(_LOCAL, 0)
    )
    server = transport.get_extra_info("sockname")
    discover = ice.server_reflexive_candidate
    receive = ice.StunProtocol.datagram_received

    async def lookup(protocol, stun_server):
        assert stun_server == ("stun.cloudflare.com", 3478)
        ip, port = protocol.transport.get_extra_info("sockname")
        assert ip == _LOCAL
        addresses[port] = _VIEWER if threading.get_ident() == viewer_thread else _HOST
        return await discover(protocol, server)

    def send(protocol, data, addr):
        assert addr == server or addresses[addr[1]] == addr[0]
        protocol.transport.sendto(bytes(data), (_LOCAL, addr[1]))

    async def send_data(protocol, data, addr):
        send(protocol, data, addr)

    def incoming(protocol, data, addr):
        assert addr[0] == _LOCAL
        if addr != server:
            addr = (addresses[addr[1]], addr[1])
        receive(protocol, data, addr)

    monkeypatch.setattr(ice, "server_reflexive_candidate", lookup)
    monkeypatch.setattr(ice.StunProtocol, "send_stun", send)
    monkeypatch.setattr(ice.StunProtocol, "send_data", send_data)
    monkeypatch.setattr(ice.StunProtocol, "datagram_received", incoming)
    monkeypatch.setattr(native, "_remote_route", lambda peer: _LOCAL)
    return transport


@pytest.mark.parametrize("cancel", [True, False])
async def test_cancel_during_stun_or_missing_public_route_never_captures(monkeypatch, cancel):
    rtc = pytest.importorskip("aiortc")
    from aioice import ice

    lookup_started, cancelled, release = threading.Event(), threading.Event(), threading.Event()

    async def lookup(protocol, stun_server):
        lookup_started.set()
        if cancel:
            try:
                await asyncio.Event().wait()
            except asyncio.CancelledError:
                cancelled.set()
                raise
        await asyncio.to_thread(release.wait, 3)
        raise OSError("no public candidate")

    capture = Mock()
    monkeypatch.setattr(ice, "server_reflexive_candidate", lookup)
    monkeypatch.setattr(native, "_remote_route", lambda peer: _LOCAL)
    monkeypatch.setattr(native, "_window", capture)
    monkeypatch.setattr(ice.StunProtocol, "send_stun", lambda *_: None)
    viewer = rtc.RTCPeerConnection(rtc.RTCConfiguration(iceServers=[]))
    grant = remote.RemoteVideo(audio=False)
    thread = None
    try:
        channel = viewer.addTransceiver("video", direction="recvonly")
        native._bind_route(channel.sender.transport.transport.iceGatherer._connection, _LOCAL)
        await viewer.setLocalDescription(await viewer.createOffer())
        offer = viewer.localDescription.sdp.replace(_LOCAL, _VIEWER)
        assert grant.exchange(dict(_JOIN, sdp=offer), _VIEWER)[0] == 200
        thread = grant._sender._thread
        assert await asyncio.to_thread(lookup_started.wait, 3)
        if cancel:
            grant.close()
            assert await asyncio.to_thread(cancelled.wait, 2)
    finally:
        release.set()
        await viewer.close()
        if thread:
            await asyncio.to_thread(thread.join, 3)
        grant.close()
    assert not thread.is_alive()
    capture.assert_not_called()


@pytest.mark.parametrize(("audio", "devices"), [(False, 1), (True, 1), (True, 2)])
async def test_real_peers_across_simulated_nat_with_mdns_and_only_game_tracks(
    monkeypatch, caplog, audio, devices
):
    rtc = pytest.importorskip("aiortc")
    server = await _loopback_nat(monkeypatch)
    caplog.set_level(logging.DEBUG, logger="aiortc.rtcpeerconnection")
    caplog.set_level(logging.INFO, logger="aioice.ice")
    windows = [Mock(pid=37, fps=30) for _ in range(devices)]
    sounds = [Mock() for _ in range(devices)]
    pixels = np.full((720, 1280, 3), 91, np.uint8)
    pixels.flags.writeable = False
    for window, sound in zip(windows, sounds, strict=True):
        window.read.return_value = pixels
        sound.read.return_value = b"\x00\x08" * (native._SAMPLES * 2)
    open_sound = Mock(side_effect=sounds)
    open_window = Mock(side_effect=windows)
    monkeypatch.setattr(native, "_window", open_window)
    monkeypatch.setattr(native, "_audio", open_sound)
    ready = asyncio.Barrier(devices)
    first_closed = asyncio.Event()
    try:
        async with asyncio.TaskGroup() as group:
            for index in range(devices):
                group.create_task(_watch(rtc, caplog, audio, ready, first_closed, index))
    finally:
        server.close()
    assert open_window.call_count == devices
    assert all(call.kwargs == {"remote": True} for call in open_window.call_args_list)
    assert open_sound.call_count == (devices if audio else 0)
    for call in open_sound.call_args_list:
        assert call.args[0] == 37 and call.args[1].is_set()
    for window, sound in zip(windows, sounds, strict=True):
        window.close.assert_called_once()
        if audio:
            sound.close.assert_called_once()


async def _watch(rtc, caplog, audio, ready, first_closed, index):
    grant = remote.RemoteVideo(audio=audio)
    viewer = rtc.RTCPeerConnection(
        rtc.RTCConfiguration(
            iceServers=[rtc.RTCIceServer(urls=native._STUN)],
            bundlePolicy=rtc.RTCBundlePolicy.MAX_BUNDLE,
        )
    )
    thread = None
    try:
        for kind in ["video", "audio"] if audio else ["video"]:
            channel = viewer.addTransceiver(kind, direction="recvonly")
            native._bind_route(channel.sender.transport.transport.iceGatherer._connection, _LOCAL)
        await viewer.setLocalDescription(await viewer.createOffer())
        offer = viewer.localDescription.sdp.replace(_LOCAL, "browser.local")
        assert "typ srflx" in offer and _VIEWER in offer
        status, viewer_key = grant.exchange(dict(_JOIN, sdp=offer), _VIEWER)
        assert status == 200 and grant._sender is not None
        thread = grant._sender._thread
        async with asyncio.timeout(10):
            while True:
                status, result = grant.exchange(dict(viewer_key, action="poll"), _VIEWER)
                assert status == 200
                if answer := result["sdp"]:
                    break
                await asyncio.sleep(0.02)
            assert _HOST in answer and _LOCAL not in answer and "browser.local" not in answer
            assert "typ host" not in answer and answer.count("typ srflx") == 1
            assert not grant.streaming
            await viewer.setRemoteDescription(rtc.RTCSessionDescription(sdp=answer, type="answer"))
            video, *extra = viewer.getTransceivers()
            image = await video.receiver.track.recv()
            assert grant.streaming
            assert (image.width, image.height) == (1280, 720)
            assert viewer.connectionState == "connected"
            if audio:
                block = await extra[0].receiver.track.recv()
                assert block.sample_rate == native._RATE and block.to_ndarray().any()
            else:
                assert not extra
            # Both streams must actually overlap, even on a single public address.
            await ready.wait()
            if index:
                await first_closed.wait()
                assert await video.receiver.track.recv()
                assert await extra[0].receiver.track.recv()
    finally:
        grant.close()
        await viewer.close()
        if thread:
            await asyncio.to_thread(thread.join, 3)
        if not index:
            first_closed.set()
    assert not thread.is_alive()
    for record in caplog.records:
        if record.thread == thread.ident:
            assert "ice-pwd:" not in record.message and _VIEWER not in record.message
    assert viewer_key["token"] not in caplog.text
