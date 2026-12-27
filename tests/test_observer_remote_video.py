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
# The question itself: the tests of everything else put an answer in its place.
_PORT_CHANGES = native._port_changes


@pytest.fixture(autouse=True)
def no_question_leaves_this_pc(monkeypatch):
    """A real sender asks the STUN server about its router. Here nobody knows."""

    async def unknown(local):
        return None

    monkeypatch.setattr(native, "_port_changes", unknown)


@pytest.fixture
def session(monkeypatch):
    instances = []
    now = Mock(return_value=10.0)

    def sender(*, remote):
        assert remote
        instance = Mock()
        instance.status.return_value = (None, False)
        instance.reason = ""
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


# ---- Why the video of a viewer ended: that viewer is told, once ----


def _failed(grant, senders, why) -> dict:
    """A viewer whose sender has ended by itself for *why*: what it polls with."""
    status, viewer = grant.exchange(_JOIN, _VIEWER)
    assert status == 200
    senders[-1].status.return_value = (None, True)
    senders[-1].reason = why
    return dict(viewer, action="poll")


@pytest.mark.parametrize("why", sorted(native.ENDINGS))
def test_the_viewer_is_told_once_why_its_sender_ended_by_itself(session, why):
    grant, senders, _ = session
    poll = _failed(grant, senders, why)
    assert grant.exchange(poll, _VIEWER) == (409, {"reason": why})
    senders[0].close.assert_called_once()
    assert grant.exchange(poll, _VIEWER) == (403, {})


def test_the_causes_are_the_five_that_the_page_has_a_text_for():
    assert {"route", "window", "path", "nat", "lost"} == native.ENDINGS


@pytest.mark.parametrize("why", ["", "relay", "ROUTE", None, 7, ["nat"], Mock()])
def test_only_a_known_cause_is_told(session, why):
    grant, senders, _ = session
    assert grant.exchange(_failed(grant, senders, why), _VIEWER) == (409, {"reason": ""})


def test_the_cause_is_asked_before_the_sender_is_told_to_stop(session):
    """A sender that is told to stop has no cause any more."""
    grant, senders, _ = session
    poll = _failed(grant, senders, "nat")
    sender = senders[0]
    sender.close.side_effect = lambda: setattr(sender, "reason", "")
    assert grant.exchange(poll, _VIEWER) == (409, {"reason": "nat"})


def test_the_cause_waits_for_its_viewer_when_the_watch_finds_the_end_first(session):
    grant, senders, _ = session
    poll = _failed(grant, senders, "window")
    grant.expire()
    senders[0].close.assert_called_once()
    assert grant.exchange(poll, _HOST) == (403, {}), "another address"
    assert grant.exchange(dict(poll, token="wrong"), _VIEWER) == (403, {})
    assert grant.exchange(dict(poll, action="stop"), _VIEWER) == (403, {}), "a stop asks nothing"
    assert grant.exchange(poll, _VIEWER) == (409, {"reason": "window"})
    assert grant.exchange(poll, _VIEWER) == (403, {})


def test_a_sender_that_ends_between_two_looks_still_says_why(session):
    """The watch looks first and the poll looks again: it may end in between."""
    grant, senders, _ = session
    viewer = grant.exchange(_JOIN, _VIEWER)[1]
    senders[0].reason = "path"
    senders[0].status.side_effect = [(None, False), (None, True)]
    poll = dict(viewer, action="poll")
    assert grant.exchange(poll, _VIEWER) == (409, {"reason": "path"})
    senders[0].close.assert_called_once()
    assert grant.exchange(poll, _VIEWER) == (403, {})


def test_a_viewer_that_went_silent_is_told_nothing(session):
    grant, senders, now = session
    viewer = grant.exchange(_JOIN, _VIEWER)[1]
    senders[0].reason = "path"
    now.return_value = 22.0
    grant.expire()
    senders[0].close.assert_called_once()
    assert grant.exchange(dict(viewer, action="poll"), _VIEWER) == (403, {})


def test_the_next_viewer_does_not_hear_of_the_last_one(session):
    grant, senders, _ = session
    poll = _failed(grant, senders, "path")
    grant.expire()
    again = grant.exchange(_JOIN, _VIEWER)[1]
    assert grant.exchange(poll, _VIEWER) == (403, {})
    assert grant.exchange(dict(again, action="poll"), _VIEWER) == (200, {"sdp": None})
    senders[1].status.return_value = (None, True)
    senders[1].reason = "lost"
    assert grant.exchange(dict(again, action="poll"), _VIEWER) == (409, {"reason": "lost"})


def test_a_browser_without_an_address_to_check_is_told_that_it_is_its_own_side(session):
    grant, senders, _ = session
    for address in ("2606:4700:4700::1111", "10.0.0.1", "100.64.0.1", ""):
        assert grant.exchange(_JOIN, address) == (403, {"reason": "guest"})
    for offer in (_OFFER.replace(_CANDIDATE, ""), _OFFER.replace(_VIEWER, _HOST)):
        assert grant.exchange(dict(_JOIN, sdp=offer), _VIEWER) == (400, {"reason": "guest"})
    assert grant.exchange(dict(_JOIN, sdp="a" * 65537), _VIEWER) == (413, {})
    assert not senders
    grant.close()
    assert grant.exchange(_JOIN, "2606:4700:4700::1111") == (403, {}), "a closed grant says nothing"


def test_an_answer_without_a_public_address_is_the_route_of_the_host(session):
    grant, senders, _ = session
    viewer = grant.exchange(_JOIN, _VIEWER)[1]
    senders[0].status.return_value = (_ANSWER.replace(_HOST, "10.1.1.2"), False)
    poll = dict(viewer, action="poll")
    assert grant.exchange(poll, _VIEWER) == (409, {"reason": "route"})
    senders[0].close.assert_called_once()
    assert grant.exchange(poll, _VIEWER) == (403, {})


# ---- Does the router keep one public port for every destination? ----


async def _stun_servers(answers: list) -> tuple[list, list]:
    """Loopback servers that say where they see who asks: an ``(ip, port)``, the same with a third
    part to send the answer to another question first, ``None`` for silence, ``"late"`` for one that
    only answers the second time, or bytes to answer as they are."""
    stun = pytest.importorskip("aioice.stun")

    transports, asked = [], []

    def server(answer):
        class Server(asyncio.DatagramProtocol):
            def connection_made(self, transport):
                self.transport = transport

            def datagram_received(self, packet, addr):
                request = stun.parse_message(packet)
                assert request.message_method == stun.Method.BINDING
                assert request.message_class == stun.Class.REQUEST and not request.attributes
                asked.append((answer, addr))
                if answer is None or (answer == "late" and asked.count((answer, addr)) < 2):
                    return
                if isinstance(answer, bytes):
                    self.transport.sendto(answer, addr)
                    return
                where = ("203.0.113.7", 40000) if answer == "late" else answer[:2]
                if len(answer) == 3:
                    stray = stun.Message(stun.Method.BINDING, stun.Class.RESPONSE, b"x" * 12)
                    stray.attributes["XOR-MAPPED-ADDRESS"] = ("198.51.100.1", 1234)
                    self.transport.sendto(bytes(stray), addr)
                reply = stun.Message(
                    stun.Method.BINDING, stun.Class.RESPONSE, request.transaction_id
                )
                reply.attributes["XOR-MAPPED-ADDRESS"] = where
                self.transport.sendto(bytes(reply), addr)

        return Server

    for answer in answers:
        transport, _ = await asyncio.get_running_loop().create_datagram_endpoint(
            server(answer), local_addr=(_LOCAL, 0)
        )
        transports.append(transport)
    return transports, asked


async def _asked(monkeypatch, first, second) -> tuple[bool | None, list]:
    transports, asked = await _stun_servers([first, second])
    ports = [transport.get_extra_info("sockname")[1] for transport in transports]
    monkeypatch.setattr(native, "_STUN", f"stun:{_LOCAL}:{ports[0]}")
    monkeypatch.setattr(native, "_STUN_OTHER_PORT", ports[1])
    monkeypatch.setattr(native, "_PORT_PROBE_S", 0.3)
    # An answer that is not for us is passed over: it is no error of the loop.
    loop, errors = asyncio.get_running_loop(), []
    before = loop.get_exception_handler()
    loop.set_exception_handler(lambda _loop, context: errors.append(context))
    try:
        said = await _PORT_CHANGES(_LOCAL)
        await asyncio.sleep(0.05)  # for a question that was not to be asked to arrive
    finally:
        loop.set_exception_handler(before)
        for transport in transports:
            transport.close()
    assert not errors, errors
    return said, asked


@pytest.mark.parametrize(
    ("first", "second", "changes"),
    [
        (("203.0.113.7", 40000), ("203.0.113.7", 40000), False),
        (("203.0.113.7", 40000), ("203.0.113.7", 40001), True),
        (("203.0.113.7", 40000), ("203.0.113.8", 40000), True),
        (("203.0.113.7", 40000), "late", False),
        ("late", ("203.0.113.7", 40001), True),
        (("203.0.113.7", 40000), None, None),
        (None, ("203.0.113.7", 40000), None),
        (None, None, None),
        (("203.0.113.7", 40000), b"not an answer", None),
        (("203.0.113.7", 40000, "after a stray"), ("203.0.113.7", 40000), False),
        (("203.0.113.7", 40000), ("203.0.113.7", 40001, "after a stray"), True),
    ],
)
async def test_one_socket_asks_two_ports_whether_the_router_keeps_its_public_port(
    monkeypatch, first, second, changes
):
    said, asked = await _asked(monkeypatch, first, second)
    assert said is changes
    sources = {addr for _answer, addr in asked}
    assert len(sources) == 1 and next(iter(sources))[0] == _LOCAL, (
        "one socket, on the given address"
    )
    if changes is not None and "late" not in (first, second):
        assert len(asked) == 2, "nobody is asked twice once both have answered"


async def test_an_answer_to_another_question_does_not_count(monkeypatch):
    stun = pytest.importorskip("aioice.stun")

    other = stun.Message(stun.Method.BINDING, stun.Class.RESPONSE, b"x" * 12)
    other.attributes["XOR-MAPPED-ADDRESS"] = ("203.0.113.7", 40001)
    said, _ = await _asked(monkeypatch, ("203.0.113.7", 40000), bytes(other))
    assert said is None


async def test_without_the_name_of_the_server_nothing_is_known(monkeypatch):
    pytest.importorskip("aioice")

    async def nowhere(*_args, **_kwargs):
        raise OSError("no such name")

    monkeypatch.setattr(asyncio.get_running_loop(), "getaddrinfo", nowhere)
    assert await _PORT_CHANGES(_LOCAL) is None


@pytest.mark.parametrize(
    ("done", "said"),
    [
        (True, True),
        (False, False),
        (None, False),
        ("pending", False),
        ("cancelled", False),
        ("error", False),
    ],
)
async def test_only_an_answered_yes_is_a_router_that_changes_its_port(done, said):
    probe = asyncio.get_running_loop().create_future()
    if done == "cancelled":
        probe.cancel()
    elif done == "error":
        probe.set_exception(RuntimeError())
    elif done != "pending":
        probe.set_result(done)
    assert native._said_so(probe) is said
    assert native._said_so(None) is False


# ---- A real sender says why it ended ----


async def _asks(rtc, grant):
    """A real viewer that has asked for the video of *grant*: (the viewer, its poll, the sender)."""
    viewer = rtc.RTCPeerConnection(
        rtc.RTCConfiguration(
            iceServers=[rtc.RTCIceServer(urls=native._STUN)],
            bundlePolicy=rtc.RTCBundlePolicy.MAX_BUNDLE,
        )
    )
    channel = viewer.addTransceiver("video", direction="recvonly")
    native._bind_route(channel.sender.transport.transport.iceGatherer._connection, _LOCAL)
    await viewer.setLocalDescription(await viewer.createOffer())
    offer = viewer.localDescription.sdp.replace(_LOCAL, "browser.local")
    status, key = grant.exchange(dict(_JOIN, sdp=offer), _VIEWER)
    assert status == 200
    return viewer, dict(key, action="poll"), grant._sender


async def _told(grant, poll, sender) -> tuple:
    """What the viewer is told once its sender has ended by itself."""
    await asyncio.to_thread(sender._thread.join, 8)
    assert not sender._thread.is_alive()
    return grant.exchange(poll, _VIEWER)


async def _answer(grant, poll) -> str:
    """The answer of the sender, as soon as it has one."""
    async with asyncio.timeout(10):
        while True:
            status, reply = grant.exchange(poll, _VIEWER)
            assert status == 200
            if reply["sdp"]:
                return reply["sdp"]
            await asyncio.sleep(0.02)


def _router_changes_its_port(monkeypatch) -> None:
    """It is only the cause when the viewer never arrives."""

    async def changes(local):
        return True

    monkeypatch.setattr(native, "_port_changes", changes)


def _game(monkeypatch) -> Mock:
    window = Mock(pid=37, fps=30)
    pixels = np.full((360, 640, 3), 91, np.uint8)
    pixels.flags.writeable = False
    window.read.return_value = pixels
    monkeypatch.setattr(native, "_window", Mock(return_value=window))
    return window


@pytest.mark.parametrize(("port_changes", "why"), [(True, "nat"), (False, "path"), (None, "path")])
async def test_a_viewer_that_never_arrives_is_told_of_the_path_or_of_the_router_of_the_host(
    monkeypatch, caplog, port_changes, why
):
    rtc = pytest.importorskip("aiortc")
    server = await _loopback_nat(monkeypatch)

    async def probe(local):
        assert local == _LOCAL
        return port_changes

    monkeypatch.setattr(native, "_port_changes", probe)
    monkeypatch.setattr(native, "_VIDEO_TIMEOUT_S", 0.4)
    window = _game(monkeypatch)
    grant = remote.RemoteVideo(audio=False)
    caplog.set_level(logging.WARNING, logger=native.__name__)
    viewer, poll, sender = await _asks(rtc, grant)
    try:
        # The viewer never takes the answer: nothing of it reaches the sender.
        await asyncio.to_thread(sender._thread.join, 8)
        assert sender.reason == why
        assert await _told(grant, poll, sender) == (409, {"reason": why})
        assert sender.reason == "", "told, and put away"
    finally:
        grant.close()
        await viewer.close()
        server.close()
    window.close.assert_called_once()
    assert f"Observer Internet video ended ({why})" in caplog.text
    assert _VIEWER not in caplog.text and _HOST not in caplog.text


async def test_a_game_that_cannot_be_captured_is_the_window_of_the_host(monkeypatch, caplog):
    rtc = pytest.importorskip("aiortc")
    server = await _loopback_nat(monkeypatch)
    _router_changes_its_port(monkeypatch)
    monkeypatch.setattr(native, "_window", Mock(side_effect=RuntimeError("Expected one window")))
    grant = remote.RemoteVideo(audio=False)
    caplog.set_level(logging.WARNING, logger=native.__name__)
    viewer, poll, sender = await _asks(rtc, grant)
    try:
        assert await _told(grant, poll, sender) == (409, {"reason": "window"})
    finally:
        grant.close()
        await viewer.close()
        server.close()
    assert "Observer video unavailable (RuntimeError)" in caplog.text
    assert "Observer Internet video ended (window)" in caplog.text


async def test_a_pc_without_a_public_address_is_the_route_of_the_host(monkeypatch, caplog):
    rtc = pytest.importorskip("aiortc")
    from aioice import ice

    server = await _loopback_nat(monkeypatch)
    answer = ice.server_reflexive_candidate
    viewer_thread = threading.get_ident()

    async def lookup(protocol, stun_server):
        if threading.get_ident() != viewer_thread:
            raise OSError("no answer from the server")
        return await answer(protocol, stun_server)

    monkeypatch.setattr(ice, "server_reflexive_candidate", lookup)
    capture = Mock()
    monkeypatch.setattr(native, "_window", capture)
    grant = remote.RemoteVideo(audio=False)
    caplog.set_level(logging.WARNING, logger=native.__name__)
    viewer, poll, sender = await _asks(rtc, grant)
    try:
        assert await _told(grant, poll, sender) == (409, {"reason": "route"})
    finally:
        grant.close()
        await viewer.close()
        server.close()
    capture.assert_not_called()
    assert "Observer Internet video ended (route)" in caplog.text


async def test_a_pc_without_a_way_out_is_the_route_of_the_host(monkeypatch):
    rtc = pytest.importorskip("aiortc")
    server = await _loopback_nat(monkeypatch)
    monkeypatch.setattr(native, "_remote_route", Mock(side_effect=OSError("No outgoing route")))
    grant = remote.RemoteVideo(audio=False)
    viewer, poll, sender = await _asks(rtc, grant)
    try:
        assert await _told(grant, poll, sender) == (409, {"reason": "route"})
    finally:
        grant.close()
        await viewer.close()
        server.close()


async def test_a_viewer_that_was_watching_and_goes_is_a_video_that_was_lost(monkeypatch, caplog):
    rtc = pytest.importorskip("aiortc")
    server = await _loopback_nat(monkeypatch)
    _router_changes_its_port(monkeypatch)
    _game(monkeypatch)
    grant = remote.RemoteVideo(audio=False)
    caplog.set_level(logging.WARNING, logger=native.__name__)
    viewer, poll, sender = await _asks(rtc, grant)
    try:
        answer = await _answer(grant, poll)
        async with asyncio.timeout(10):
            await viewer.setRemoteDescription(rtc.RTCSessionDescription(sdp=answer, type="answer"))
            assert await viewer.getTransceivers()[0].receiver.track.recv()
            assert grant.streaming
        await viewer.close()
        assert await _told(grant, poll, sender) == (409, {"reason": "lost"})
    finally:
        grant.close()
        await viewer.close()
        server.close()
    assert "Observer Internet video ended (lost)" in caplog.text


async def test_a_sender_that_is_told_to_stop_leaves_no_cause_and_no_line(monkeypatch, caplog):
    rtc = pytest.importorskip("aiortc")
    server = await _loopback_nat(monkeypatch)
    monkeypatch.setattr(native, "_VIDEO_TIMEOUT_S", 30.0)
    _game(monkeypatch)
    grant = remote.RemoteVideo(audio=False)
    caplog.set_level(logging.WARNING, logger=native.__name__)
    viewer, poll, sender = await _asks(rtc, grant)
    try:
        assert await _answer(grant, poll)
        assert grant.exchange(dict(poll, action="stop"), _VIEWER) == (200, {})
        await asyncio.to_thread(sender._thread.join, 8)
        assert not sender._thread.is_alive() and sender.reason == ""
        assert grant.exchange(poll, _VIEWER) == (403, {})
    finally:
        grant.close()
        await viewer.close()
        server.close()
    assert "Observer Internet video ended" not in caplog.text
