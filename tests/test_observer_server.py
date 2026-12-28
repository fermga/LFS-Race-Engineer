"""The server of the observer page: what it gives out, and nothing else.

Every server of these tests listens on 127.0.0.1 and on a port the
system picks: nothing here opens a port to the network.
"""

from __future__ import annotations

import gzip
import http.client
import json
import re
import select
import shutil
import socket
import subprocess
import sys
import time
from collections.abc import Iterator
from contextlib import closing

import pytest

from lfs_telemetry.app import observer_server
from lfs_telemetry.app.observer_highlights import PAIR_COLOURS
from lfs_telemetry.app.observer_page import PAGE
from lfs_telemetry.app.observer_server import ObserverServer, lan_addresses
from lfs_telemetry.app_paths import data_dir
from lfs_telemetry.telemetry.map_markers import MAP_ARROW_HEX
from lfs_telemetry.telemetry.observer_feed import observer_state

_TYPEFACES = ("Oxanium.ttf", "RaceEngineerDisplay.ttf", "RaceEngineerClock.ttf")


@pytest.fixture
def server() -> Iterator[ObserverServer]:
    served = ObserverServer()
    served.start(0)
    try:
        yield served
    finally:
        served.stop()


def ask(
    server: ObserverServer, path: str, method: str = "GET"
) -> tuple[int, dict[str, str], bytes]:
    port = server.port()
    assert port is not None
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        connection.request(method, path)
        answer = connection.getresponse()
        headers = {name.lower(): value for name, value in answer.getheaders()}
        return answer.status, headers, answer.read()
    finally:
        connection.close()


# ---------------------------------------------------------------------------
# What it serves
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("path", ["/", "/index.html", "/?from=phone"])
def test_the_page(server, path):
    status, headers, body = ask(server, path)
    assert status == 200
    assert headers["content-type"] == "text/html; charset=utf-8"
    assert headers["cache-control"] == "no-store"
    assert headers["x-content-type-options"] == "nosniff"
    assert int(headers["content-length"]) == len(body)
    assert body.decode("utf-8") == PAGE


def test_only_the_bundled_typefaces_are_available(server):
    served = [f"/{name}" for name in _TYPEFACES]
    assert sorted(served) == sorted(f"/{p.name}" for p in (data_dir() / "fonts").glob("*.ttf"))
    for path in served:
        status, headers, body = ask(server, path)
        assert status == 200 and headers["content-type"] == "font/ttf"
        assert body == (data_dir() / "fonts" / path[1:]).read_bytes()
        assert ask(server, f"/fonts{path}")[0] == 404
    for path in ("/OFL.txt", "/RaceEngineer.ttf", "/raceengineerclock.ttf", "/..%2fOxanium.ttf"):
        assert ask(server, path)[0] == 404


@pytest.mark.parametrize("path", ["/OFL.txt", "/../docs/MANUAL.en.md", "/", ""])
def test_no_other_file_is_read_as_a_typeface(path):
    """The remote server passes on whatever path it is asked for."""
    assert observer_server.typeface(path) is None


def test_a_path_that_is_not_a_typeface_is_not_kept_in_memory():
    """A guest of the Internet page may ask for any path, as long and as often as it likes."""
    asked = "/" + "z" * 60_000 + str(time.monotonic_ns())
    held = sys.getrefcount(asked)
    assert observer_server.typeface(asked) is None
    assert sys.getrefcount(asked) == held
    # The typefaces themselves are still read once.
    assert observer_server.typeface("/Oxanium.ttf") is observer_server.typeface("/Oxanium.ttf")


def test_before_the_first_snapshot_it_serves_an_empty_track(server):
    status, headers, body = ask(server, "/state.json")
    assert status == 200 and headers["content-type"] == "application/json; charset=utf-8"
    assert json.loads(body) == observer_state({})
    assert json.loads(ask(server, "/track.json")[2]) == {}
    assert json.loads(ask(server, "/strings.json")[2]) == {}


def test_timing_reuses_one_connection_and_negotiates_compression_per_request(server):
    with closing(http.client.HTTPConnection("127.0.0.1", server.port(), timeout=3)) as client:
        client.connect()
        connection = client.sock
        for lap, encoding in enumerate(("gzip, deflate", "gzip;q=0", "identity", "GZip"), 1):
            state = {"lap": lap, "rows": [{"name": "Race Driver"}] * 100}
            server.set_state(state)
            client.request("GET", "/state.json", headers={"Accept-Encoding": encoding})
            reply = client.getresponse()
            body = reply.read()
            assert reply.status == 200 and not reply.will_close
            assert int(reply.getheader("Content-Length")) == len(body)
            assert reply.getheader("Vary") == "Accept-Encoding"
            if lap in (1, 4):
                assert reply.getheader("Content-Encoding") == "gzip"
                assert len(body) < 1024
                body = gzip.decompress(body)
            else:
                assert not reply.getheader("Content-Encoding")
            assert json.loads(body) == state
            assert client.sock is connection
        server.stop()
        assert connection.recv(1) == b""


@pytest.mark.parametrize("headers", [{"Connection": "close"}, {"Content-Length": "0"}])
def test_one_shot_reads_do_not_leave_an_idle_connection(server, headers):
    with closing(http.client.HTTPConnection("127.0.0.1", server.port(), timeout=3)) as client:
        client.request("GET", "/state.json", headers=headers)
        reply = client.getresponse()
        assert reply.status == 200 and reply.will_close
        assert json.loads(reply.read()) == observer_state({})


def test_it_serves_what_it_is_handed(server):
    state = observer_state({"standings": [{"pos": 1, "name": "Ñandú <b>", "view": True}]})
    server.set_state(state)
    server.set_track({"track": "BL1", "xy": [[0.0, 1.5]], "bounds": [0, 0, 1, 1]})
    server.set_strings({"live": "en directo"})
    assert json.loads(ask(server, "/state.json")[2]) == state
    assert json.loads(ask(server, "/track.json")[2])["xy"] == [[0.0, 1.5]]
    assert json.loads(ask(server, "/strings.json")[2]) == {"live": "en directo"}
    server.set_track(None)
    assert json.loads(ask(server, "/track.json")[2]) == {}


def test_only_the_built_in_appearance_reaches_live_and_waiting_viewers(server):
    from lfs_telemetry.appearance import SKINS

    state = observer_state({})
    server.set_state(state)
    spectator = server.remote_session(False)
    waiting = server.invite_engineer(before_start=True)
    assert spectator is not None and waiting is not None
    for key, light in SKINS:
        server.set_appearance(key, light)
        expected = {"skin": key, "light": light}
        assert server.remote_session(False) is spectator
        assert server.remote_session(True) is waiting
        assert json.loads(server.remote_document(spectator, "/state.json")) == {
            **state,
            "appearance": expected,
        }
        pending = json.loads(server.remote_document(waiting, "/state.json"))
        assert pending["session"]["waiting_driver"] and pending["appearance"] == expected
        assert f'data-skin="{key}"][data-mode="{"light" if light else "dark"}"]' in PAGE

    server.set_appearance("cesav", True)
    expected = {"skin": "cesav", "light": True}
    assert b'<html data-skin="cesav" data-mode="light" ' in ask(server, "/")[2]
    with pytest.raises(ValueError):
        server.set_appearance("C:/private/image.png", True)
    server.set_state(state)
    assert json.loads(ask(server, "/state.json")[2]) == {**state, "appearance": expected}
    assert "appearance" not in state


def test_a_custom_skin_reaches_viewers_as_plain_colours_and_typeface_names(server):
    from dataclasses import replace

    from lfs_telemetry.app.observer_appearance import CUSTOM_COLOURS
    from lfs_telemetry.appearance import SKINS, custom_skin, custom_values

    state = observer_state({})
    server.set_state(state)
    guest = server.remote_session(False)
    colours, _ = custom_values(SKINS["rally", True])
    skin = custom_skin("rally", {**colours, "accent": "#aa3300"}, ("Bahnschrift", "", "Consolas"))
    server.set_custom_appearance(skin)
    shared = json.loads(server.remote_document(guest, "/state.json"))["appearance"]
    assert shared == json.loads(ask(server, "/state.json")[2])["appearance"]
    assert set(shared) == {"skin", "light", "colours", "radius", "fonts"}
    assert (shared["skin"], shared["light"], shared["radius"]) == ("custom", True, skin.radius)
    assert list(shared["colours"]) == list(CUSTOM_COLOURS)
    assert all(re.fullmatch(r"#[0-9a-f]{6}", value) for value in shared["colours"].values())
    assert shared["colours"]["--accent"] == "#aa3300" and shared["colours"]["--text"] == skin.ink
    assert shared["fonts"] == {"title": "Bahnschrift", "text": "", "figures": "Consolas"}
    page = ask(server, "/")[2].decode("utf-8")
    opening = page[page.index("<html ") : page.index(">", page.index("<html "))]
    assert opening.startswith('<html data-skin="custom" data-mode="light" style="--bg:')
    assert "--title-font:'Bahnschrift',var(--font);" in opening and "--font:" not in opening
    assert opening.count('"') == 8 and "<" not in opening[1:]
    assert "--clock-font" not in opening
    # Nothing but a colour or a typeface name can leave Studio this way.
    for damaged in (
        replace(skin, bg="#fff"),
        replace(skin, accent="red; background:url(//x)"),
        replace(skin, fonts=('Arial"><script>', "", "Consolas")),
        replace(skin, fonts=("Arial", "x';}*{color:red", "Consolas")),
        replace(skin, fonts=("", "", "Consolas")),
        replace(skin, radius=400),
        replace(skin, key="rally"),
    ):
        with pytest.raises(ValueError):
            server.set_custom_appearance(damaged)
    assert json.loads(ask(server, "/state.json")[2])["appearance"] == shared
    server.set_appearance("rally", False)
    assert json.loads(ask(server, "/state.json")[2])["appearance"] == {
        "skin": "rally",
        "light": False,
    }
    assert b'<html data-skin="rally" data-mode="dark" lang' in ask(server, "/")[2]


def test_the_page_applies_a_custom_skin_and_clears_it_for_a_built_in_one():
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
const set = {}, calls = [];
global.document = {documentElement:{dataset:{}, style:{
  setProperty(name,value) { calls.push(name); if (value) set[name] = value; else delete set[name]; },
  removeProperty(name) { calls.push(name); delete set[name]; }
}}};
const root = document.documentElement.dataset;
const colours = Object.fromEntries(customColours.map((name,i) => [name,"#0000" + (16+i).toString(16)]));
const own = {skin:"custom", light:true, radius:9, colours,
  fonts:{title:"Georgia", text:"Verdana", figures:"Consolas"}};
syncAppearance(own);
assert.deepEqual([root.skin,root.mode],["custom","light"]);
assert.equal(set["--bg"],colours["--bg"]);
assert.equal(set["--radius"],"9px");
assert.equal(set["--title-font"],"'Georgia',var(--font)");
assert.equal(set["--figure-font"],"'Consolas',Oxanium,var(--font)");
assert.equal(set["--font"],"'Verdana','Segoe UI',system-ui,sans-serif");
assert.equal(set["color-scheme"],"light");
const plain = customProperties.filter(name => name !== "--clock-font");
assert.deepEqual(Object.keys(set).sort(),[...plain,"color-scheme"].sort());
const applied = calls.length;
syncAppearance(JSON.parse(JSON.stringify(own)));
assert.equal(calls.length,applied);  // unchanged: no restyling on every poll
// Studio's own typeface for text leaves the page's.
syncAppearance({...own, fonts:{...own.fonts, text:""}});
assert.ok(!("--font" in set));
// The race letters bring their stopwatch along for lap times.
syncAppearance({...own, fonts:{...own.fonts, figures:"Race Engineer Display"}});
assert.equal(set["--clock-font"],"'Race Engineer Clock',var(--figure-font)");
syncAppearance(own);
assert.ok(!("--clock-font" in set));
const before = JSON.stringify([set,root.skin,root.mode]);
for (const bad of [
  {...own, colours:{...colours, "--bg":"red"}},
  {...own, colours:{...colours, "--accent":"#fff;background:url(x)"}},
  {...own, colours:{...colours, "--text":undefined}},
  {...own, radius:"9px"}, {...own, radius:99},
  {...own, fonts:{...own.fonts, title:"a';}*{color:red"}},
  {...own, fonts:{...own.fonts, figures:"<b>"}},
  {...own, fonts:{...own.fonts, title:""}},
  {...own, fonts:null}, {...own, colours:null}, {...own, light:"yes"},
  {skin:"missing", light:true},
]) syncAppearance(bad);
assert.equal(JSON.stringify([set,root.skin,root.mode]),before);
syncAppearance({skin:"cesav", light:false});
assert.deepEqual([root.skin,root.mode],["cesav","dark"]);
assert.deepEqual(set,{});
"""
    )


def test_finite_timing_encodes_once_without_copying_driver_trees(server, monkeypatch):
    def unexpected_clean(_):
        pytest.fail("A valid timing frame should not need recursive sanitising")

    monkeypatch.setattr(observer_server, "_clean", unexpected_clean)
    row = {"name": "Piloto Ñ", "x": 1.5, "sectors": [12456, None]}
    state = {"rows": [row], "camera_pedals": {"brake": 10}}
    server.set_state(state)
    row["name"] = "Updated after publication"
    assert state["camera_pedals"] == {"brake": 10}
    published = {"rows": [{**row, "name": "Piloto Ñ"}]}
    assert json.loads(ask(server, "/state.json")[2]) == published
    session = server.remote_session(False)
    assert json.loads(server.remote_document(session, "/state.json")) == published


def test_numbers_json_cannot_carry_are_sent_as_null(server):
    server.set_state(
        {"gap": float("nan"), "rows": [{"x": float("inf"), "y": (1.0, -float("inf"))}]}
    )
    assert json.loads(ask(server, "/state.json")[2]) == {
        "gap": None,
        "rows": [{"x": None, "y": [1.0, None]}],
    }


def test_head_sends_the_headers_alone(server):
    status, headers, body = ask(server, "/state.json", "HEAD")
    assert status == 200 and body == b""
    assert int(headers["content-length"]) > 0


def test_it_counts_what_it_served(server):
    before = server.requests_served()
    ask(server, "/")
    ask(server, "/state.json")
    ask(server, "/nothing")
    assert server.requests_served() == before + 2


# ---------------------------------------------------------------------------
# What it does not
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "path",
    [
        "/nothing",
        "/state.json/",
        "/../pyproject.toml",
        "/..%2f..%2fpyproject.toml",
        "/C:/Windows/win.ini",
        "/observer_page.py",
    ],
)
def test_nothing_else_is_there(server, path):
    assert ask(server, path)[0] == 404


@pytest.mark.parametrize("method", ["POST", "PUT", "DELETE", "PATCH", "OPTIONS"])
def test_it_only_answers_reads(server, method):
    assert ask(server, "/state.json", method)[0] == 501


def status_for_host(server: ObserverServer, path: str, host: str | None, method: str) -> int:
    """The status of a read that names ``host`` (``None``: no ``Host`` header at all)."""
    port = server.port()
    assert port is not None
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        connection.putrequest(method, path, skip_host=True)
        if host is not None:
            connection.putheader("Host", host)
        connection.endheaders()
        answer = connection.getresponse()
        answer.read()
        return answer.status
    finally:
        connection.close()


@pytest.mark.parametrize("path", ["/", "/state.json", "/track.json", "/Oxanium.ttf", "/nothing"])
@pytest.mark.parametrize("method", ["GET", "HEAD"])
def test_a_read_that_arrives_on_this_computer_must_name_it(server, path, method):
    """A page of another site whose name resolves to 127.0.0.1 read it all through the browser."""
    port = server.port()
    found = 404 if path == "/nothing" else 200

    for host in (f"127.0.0.1:{port}", f"localhost:{port}", f"LocalHost:{port}"):
        assert status_for_host(server, path, host, method) == found
    for host in (f"other.invalid:{port}", f"192.0.2.3:{port}", "127.0.0.1:1", "localhost", None):
        assert status_for_host(server, path, host, method) == 403


def test_a_read_from_the_local_network_is_answered_by_whatever_name_it_used():
    """A phone may have reached this PC by its name, or through a forwarded port."""
    named = observer_server._names_this_computer

    assert named("192.168.1.20", 8765, "192.168.1.20:8765")
    assert named("192.168.1.20", 8765, "race-pc:8765")
    assert named("192.168.1.20", 8765, "203.0.113.7:9000")
    assert named("192.168.1.20", 8765, "")
    assert named("127.0.0.1", 80, "localhost") and named("127.0.0.1", 80, "127.0.0.1")
    assert not named("127.0.0.1", 8765, "race-pc:8765")
    assert not named("127.0.0.1", 8765, "127.0.0.1.other.invalid:8765")


def answer_to_a_late_body(port: int, head: str, body: bytes) -> bytes:
    """All a client reads when its body arrives after the server has answered the head.

    A slow network does that. Reading to the end also sees a connection that was reset.
    """
    with socket.create_connection(("127.0.0.1", port), timeout=5) as client:
        client.sendall(head.encode("ascii"))
        assert select.select([client], [], [], 5)[0], "no answer to the head"
        time.sleep(0.05)  # enough for a server that does not wait to be gone
        client.sendall(body)
        time.sleep(0.05)
        answer = b""
        while chunk := client.recv(65536):
            answer += chunk
    return answer


@pytest.mark.parametrize("size", [20, 4_000, 60_000])
def test_a_refusal_reaches_a_client_whose_body_arrives_late(server, size):
    """Closing on an unread body reset the connection, and Windows then drops the answer."""
    head = (
        "POST /camera HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Type: application/json\r\n"
        f"Content-Length: {size}\r\n\r\n"
    )
    answer = answer_to_a_late_body(server.port(), head, b"x" * size)
    assert answer.startswith(b"HTTP/1.1 501 ")


def test_a_client_that_never_sends_its_body_is_not_waited_for_long(server, monkeypatch):
    monkeypatch.setattr(observer_server, "_LINGER_S", 0.2)
    head = "POST /camera HTTP/1.1\r\nHost: 127.0.0.1\r\nContent-Length: 9\r\n\r\n"
    with socket.create_connection(("127.0.0.1", server.port()), timeout=5) as client:
        client.sendall(head.encode("ascii"))
        assert client.recv(65536).startswith(b"HTTP/1.1 501 ")
        deadline = time.monotonic() + 3
        while server._server._clients and time.monotonic() < deadline:
            time.sleep(0.02)
        assert not server._server._clients  # released with the client still there
    assert ask(server, "/")[0] == 200


def test_a_browser_that_says_nothing_is_dropped(monkeypatch):
    monkeypatch.setattr(observer_server, "REQUEST_TIMEOUT_S", 0.2)
    served = ObserverServer()
    port = served.start(0)
    try:
        silent = socket.create_connection(("127.0.0.1", port), timeout=5)
        try:
            assert silent.recv(1) == b""  # the server closed it
        finally:
            silent.close()
        assert ask(served, "/")[0] == 200  # and goes on serving
    finally:
        served.stop()


# ---------------------------------------------------------------------------
# Starting and stopping
# ---------------------------------------------------------------------------


def test_it_listens_on_this_computer_alone_unless_asked():
    served = ObserverServer()
    assert not served.is_running() and served.port() is None and not served.on_lan()
    port = served.start(0)
    try:
        assert served.is_running() and served.port() == port and port > 0
        assert not served.on_lan()
        assert served._server is not None
        assert served._server.server_address[0] == "127.0.0.1"
    finally:
        served.stop()
    assert not served.is_running() and served.port() is None
    served.stop()  # twice is fine


def test_stopped_means_nobody_answers():
    served = ObserverServer()
    port = served.start(0)
    served.stop()
    with pytest.raises(OSError):
        socket.create_connection(("127.0.0.1", port), timeout=1).close()


def test_starting_again_moves_to_the_new_port():
    served = ObserverServer()
    first = served.start(0)
    try:
        served.set_strings({"live": "live"})
        second = served.start(0)
        assert served.port() == second
        # What it was handed is still there.
        assert json.loads(ask(served, "/strings.json")[2]) == {"live": "live"}
        if second != first:
            with pytest.raises(OSError):
                socket.create_connection(("127.0.0.1", first), timeout=1).close()
    finally:
        served.stop()


def test_failed_server_thread_start_releases_the_port_and_allows_a_retry(monkeypatch):
    served = ObserverServer()
    port = None

    def fail(_thread):
        nonlocal port
        port = served.port()
        raise RuntimeError("can't start new thread")

    try:
        with monkeypatch.context() as patch:
            patch.setattr(observer_server.threading.Thread, "start", fail)
            with pytest.raises(OSError):
                served.start(0)
        assert port and not served.is_running() and served.port() is None
        assert served.remote_session(False) is None and served._thread is None
    finally:
        # shutdown() cannot run if serve_forever never started.
        if served._server is not None:
            served._server.server_close()
    try:
        assert served.start(port) == port
        assert ask(served, "/state.json")[0] == 200
    finally:
        served.stop()


def test_a_port_that_is_taken_is_an_error():
    taken = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    taken.bind(("127.0.0.1", 0))
    taken.listen(1)
    served = ObserverServer()
    try:
        with pytest.raises(OSError):
            served.start(taken.getsockname()[1])
        assert not served.is_running()
    finally:
        served.stop()
        taken.close()


def test_addresses_of_the_network_are_not_the_loopback():
    for address in lan_addresses():
        assert re.fullmatch(r"\d{1,3}(\.\d{1,3}){3}", address)
        assert not address.startswith("127.")


# ---------------------------------------------------------------------------
# The page itself
# ---------------------------------------------------------------------------


def test_the_page_loads_nothing_from_outside():
    assert not re.search(r"""(?:src|href)\s*=\s*["']?\s*(?:https?:)?//""", PAGE, re.IGNORECASE)
    assert "@import" not in PAGE.lower()
    # Match CSS url(), not JavaScript's local createObjectURL / revokeObjectURL.
    linked = re.findall(r"""\burl\(\s*['"]?([^'")\s]+)""", PAGE, re.IGNORECASE)
    # A drawing names its own clips and gradients with url(#id).
    linked = [target for target in linked if not target.startswith("#")]
    assert linked == [f"/{name}" for name in _TYPEFACES]
    assert "<link" not in PAGE.lower() and "<iframe" not in PAGE.lower()
    # It asks its own server only, by relative paths.
    # Include cancellable requests which pass an AbortController after the path.
    assert set(re.findall(r"""\bjson\(\s*["']([^"']+)["']\s*[,)]""", PAGE)) == {
        "video.json",
        "window.json",
        "state.json",
        "events.json",
        "track.json",
        "strings.json",
    }
    assert "eval(" not in PAGE and "document.write" not in PAGE


def test_every_text_from_the_game_is_escaped_before_it_becomes_html():
    # The names of the drivers are the only text of the game on the page.
    # Wherever one is put into HTML it goes through esc(); elsewhere it is
    # set as text (textContent), which the browser never reads as HTML.
    uses = re.findall(r"[^\n]*\b(?:r|car|c|rival)\.name\b[^\n]*", PAGE)
    assert uses, "the page shows the names"
    for line in uses:
        assert "esc(" in line, line
    for piece in (
        "${esc(label)}",
        '${esc(value || "—")}',
        "paintedName(car) || esc(car.name)",
        "paintedName(rival) || esc(rival.name)",
        "const label = esc(text);",
        # The captions over the picture of the Monitor: the tower and the two cars of a battle.
        '<span dir="auto">${esc(line.name)}</span><em>${esc(line.gap)}</em>',
        '<span dir="auto">${esc(duel.front.name)}</span>',
        '<span dir="auto">${esc(duel.rear.name)}</span>',
    ):
        assert piece in PAGE
    # The driver on camera is set as text.
    assert 'updateText($("bc-third-name"),third.name);' in PAGE
    assert "name: esc(r.name)" in PAGE  # the cell of the board
    assert '<div class="me-name">${esc(r.name)}</div>' in PAGE  # the driver card
    # Wheel IDs and labels use a fixed list. Packet text cannot add another tyre,
    # nor a line to the pictures of how the tyres go.
    assert 'const WHEEL_CORNERS = "FL FR RL RR".split(" ");' in PAGE
    assert '${WHEEL_CORNERS.map(tyre).join("")}</svg>' in PAGE
    assert "view.tyres.filter(tyre => Object.hasOwn(colours,tyre.wheel))" in PAGE
    # The names of a yellow flag and of the fastest lap are set as text.
    for element in ("flag", "fast"):
        assert f"{element}.innerHTML" not in PAGE and f'$("{element}").innerHTML' not in PAGE
    # No template writes a value of the state straight into the document.
    for template in re.findall(r"\$\{([^{}]*)\}", PAGE):
        if re.search(r"\b(state|r|c|car|rival|me|wheel)\.", template) and "esc(" not in template:
            assert re.fullmatch(r"\s*r\.me \? \"me\" : \"\"\s*", template), template


def test_the_page_has_a_text_for_everything_it_says():
    pytest.importorskip("PySide6")
    from lfs_telemetry.studio.widgets.observer_tab import page_strings

    strings = set(page_strings())
    said = set(re.findall(r'say\("(\w+)"', PAGE))
    said |= set(re.findall(r'\["\w*", "(\w+)"', PAGE))  # columns, tags and legend
    said |= {"mode_race", "mode_qualifying", "mode_practice", "lang"}  # say("mode_" + ...)
    said |= {"lap_down", "laps_down"}  # one of the two, by the number
    for prefix, kinds in {
        "impact_": "light medium strong",
        "zone_": "front rear fl fr rl rr body_minor body_major",
        "warn_": "engine engine_severe oil_warn battery fuel_warn",
        "me_": "lock spin slide blue yellow ahead behind front rear left right "
        "clutch brake throttle steer",
        "traffic_": "pits no_track no_position alone partial",
        "map_layer_": "picture edges corners sectors line",
        "bc_caption_": "ranks third duel",
        "laps_paint_": "lap delta speed pedals tyres",
        "laps_legend_": "delta speed pedals",
        "laps_band_": "1 2 3 4",
        "laps_past_": "lock spin front rear",
    }.items():
        assert prefix in said
        said.remove(prefix)
        said.update(prefix + kind for kind in kinds.split())
    said.discard("mode_")
    assert said - strings == set(), "the page says a text nobody gives it"
    assert strings - said == set(), "a text is given that the page never says"


#: What is seen a share of the way from one reading to the next one, 100 ms later.
_BETWEEN = r"""
function between(before,after,share=.5) {
  const step = stepBetween({at:0,state:before},{at:100,state:after});
  for (const [on,key,start,way] of step?.moves ?? []) on[key] = start+share*way;
  return step?.view ?? after;
}
"""


def _run_page_script(checks: str, setup: str = "") -> None:
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is optional for testing the embedded page")
    script = PAGE.split("<script>", 1)[1].split("start();", 1)[0]
    source = (setup + script + _BETWEEN + checks).encode()
    # A minute, not ten seconds: the page is some seven thousand lines, and a busy
    # Windows runner of GitHub once took longer than that to get through them.
    subprocess.run([node, "-"], input=source, timeout=60, check=True)


def test_map_palette_matches_overlay_even_with_flags_pits_and_fastest_lap():
    assert "lg_fastest" not in PAGE and ".dot.fastest" not in PAGE
    assert "lg_blue" not in PAGE and "lg_yellow" not in PAGE
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
const palette = __MAP_ARROW_HEX__;
const legend = {dataset:{}};
global.document = {getElementById: () => legend};
drawLegend({session:{mode:"race"},me:{row:3}});
const race = legend.innerHTML;
assert.ok(!race.includes("lg_ai_"));
assert.ok(!race.includes("lg_rival"));
assert.ok(!race.includes("#d3a6ff"));
assert.deepEqual(mapLabels([{c:{pos:1, fastest:true}, x:100,y:100,r:8}],220,220), []);
const lines = [], text = [], fills = [];
const g = {
  save(){}, restore(){}, translate(){}, beginPath(){}, closePath(){}, arc(){},
  rotate(){}, moveTo(){}, lineTo(){}, fill(){fills.push(this.fillStyle);}, fillRect(){},
  stroke(){lines.push(this.strokeStyle);}, fillText(s){text.push(s);}
};
for (const [arrow, color] of Object.entries(palette)) {
  const c = {arrow, pos:2, heading_rad:1, me:arrow === "own", blue:true, yellow:true,
    pit:true, fastest:false};
  lines.length = fills.length = 0;
  drawCar(g,{c, x:100,y:100,r:8});
  assert.equal(g.fillStyle,color);
  assert.deepEqual(lines, ["#0b1118"]);
  assert.deepEqual(fills, [color]);
  assert.equal(race.includes(color),arrow !== "unknown");
  c.fastest = true;
  drawCar(g,{c, x:100,y:100,r:8});
  assert.equal(g.fillStyle,color);
  assert.equal(c.arrow,arrow);
  const mark = {c,x:100,y:100,r:8};
  const [label] = mapLabels([mark],220,220);
  assert.deepEqual(mapLabels([{...mark,c:{...c,blue:false,yellow:false}}],220,220), [label]);
  assert.deepEqual(mapLabels([{...mark,c:{...c,pit:false}}],220,220), []);
  assert.equal(standingsSignals({live:true},c),"");
  text.length = 0;
  fills.length = 0;
  drawLabel(g,label);
  assert.deepEqual(text, ["P"]);
  assert.deepEqual(fills, []);
}
for (const mode of ["qualifying","practice"]) {
  drawLegend({session:{mode},me:{row:2}});
  assert.ok(!legend.innerHTML.includes("#d3a6ff"));
  assert.ok(legend.innerHTML.includes(palette.own) && legend.innerHTML.includes(palette.unknown));
  assert.ok(!legend.innerHTML.includes(palette.behind));
}
drawLegend({session:{mode:"race"},me:null});
assert.ok(!legend.innerHTML.includes("#d3a6ff"));
assert.ok(!legend.innerHTML.includes(palette.own) && legend.innerHTML.includes(palette.unknown));
""".replace("__MAP_ARROW_HEX__", json.dumps(MAP_ARROW_HEX))
    )


def test_spectator_map_tracks_overall_places_through_overtakes_zoom_and_session_changes():
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
const legend = {dataset:{}}, element = {classList:{toggle(){}}};
const fills = new Map(), arrows = [], text = [];
const g = {
  setTransform(){}, clearRect(){ fills.clear(); }, save(){}, restore(){}, translate(){},
  beginPath(){}, closePath(){}, arc(){}, rotate(id){this.id=-id;}, lineTo(){}, stroke(){},
  moveTo(x,y){arrows.push(-y);}, fill(){fills.set(this.id,this.fillStyle);}, fillText(s){text.push(s);}
};
const canvas={getContext:()=>g,getBoundingClientRect:()=>({width:640,height:480})};
global.window = {devicePixelRatio:1};
global.document = {getElementById:id=>id==="track-map" ? canvas : id==="legend" ? legend : element};
const row = pos => ({pos,plid:pos,heading_rad:pos,x:pos*60,y:30,arrow:"unknown"});
const [a,b,c,d]=[1,2,3,4].map(row);
const race={session:{mode:"race"},rows:[d,b,a,c],me:null};
const {gold,silver,bronze,unknown}=MAP_COLORS;
assert.equal(new Set([gold,silver,bronze,unknown]).size,4);
const colours=()=>[1,2,3,4].map(id=>fills.get(id));
drawMap(race);
assert.deepEqual(colours(),[gold,silver,bronze,unknown]);
assert.equal(new Set(arrows).size,1);
for (const color of colours()) assert.ok(legend.innerHTML.includes(color));
assert.match(legend.innerHTML,/lg_first.*lg_second.*lg_third.*lg_other.*h_pit/);
inspected=driverRef(race,b);
const next={...race,rows:[{...a,pos:2,x:62},{...b,pos:1,x:122},c,d]};
const seenBetween=()=>between(race,next);
drawMap(seenBetween());
assert.deepEqual(colours(),[silver,gold,bronze,unknown]);
assert.ok(mapHits.marks.find(m=>m.c.plid===2).selected);
// The pair follows the two drivers through overtakes and interpolated frames.
chooseSide(race,"A",a);
chooseSide(race,"B",d);
drawMap(seenBetween());
assert.deepEqual(slotColours,__PAIR_COLOURS__);
assert.deepEqual(colours(),[slotColours.A,gold,bronze,slotColours.B]);
assert.match(legend.innerHTML,new RegExp(slotColours.A+".*h_driver A.*"+slotColours.B+".*h_driver B"));
chooseSide(race,"C",b);
chooseSide(race,"D",c);
drawMap(seenBetween());
assert.deepEqual(colours(),[slotColours.A,slotColours.C,slotColours.D,slotColours.B]);
assert.match(legend.innerHTML,new RegExp(slotColours.C+".*h_driver C.*"+slotColours.D+".*h_driver D"));
chooseSide(race,"C",null);
chooseSide(race,"D",null);
assert.ok(mapHits.marks.find(m=>m.c.plid===2).selected);
// A race podium is drawn for the engineer as well, but the driver's own car stays green.
// A card still wins for the others, and never colours the driver's car.
drawMap({...race,me:{row:2},rows:[d,b,{...a,me:true},c]});
assert.deepEqual(colours(),[MAP_COLORS.own,silver,bronze,MAP_COLORS.B]);
assert.ok(!legend.innerHTML.includes("h_driver A") && legend.innerHTML.includes("h_driver B"));
assert.match(legend.innerHTML,/h_me.*lg_first.*lg_second.*lg_third.*h_pit/);
const engineer = {...race,me:{row:1},
    rows:[{...d,arrow:"behind"},{...b,me:true},{...a,arrow:"ahead"},{...c,arrow:"lap_ahead"}]};
drawMap(engineer);
assert.deepEqual(colours(),[MAP_COLORS.A,MAP_COLORS.own,bronze,MAP_COLORS.B]);
assert.match(legend.innerHTML,/h_driver A.*h_driver B/);
assert.ok(mapHits.marks.find(m=>m.c.plid===2).selected);
for (const color of [MAP_COLORS.own,gold,silver,bronze]) assert.ok(legend.innerHTML.includes(color));
followed=driverRef(race,d);
drawMap(next);
assert.deepEqual(colours(),[undefined,undefined,undefined,MAP_COLORS.B]);
chooseSide(next,"B",null);
drawMap(next);
assert.deepEqual(colours(),[undefined,undefined,undefined,unknown]);
assert.ok(legend.innerHTML.includes("h_driver A") && !legend.innerHTML.includes("h_driver B"));
followed=inspected=null;
chooseSide(next,"A",c);
drawMap(next);
assert.deepEqual(colours(),[silver,gold,MAP_COLORS.A,unknown]);
chooseSide(next,"A",null);
drawMap(engineer);
assert.deepEqual(colours(),[gold,MAP_COLORS.own,bronze,MAP_COLORS.behind]);
assert.ok(!legend.innerHTML.includes("h_driver"));
// Behind the podium the driver stays green and the others keep their relative colours.
const chase = (pos,id,more) => ({...row(pos),heading_rad:id,...more});
drawMap({...race,me:{row:1},rows:[chase(4,1,{arrow:"ahead"}),chase(5,2,{me:true}),
    chase(6,3,{arrow:"behind"}),chase(7,4,{arrow:"lap_behind"})]});
assert.deepEqual(colours(),
    [MAP_COLORS.ahead,MAP_COLORS.own,MAP_COLORS.behind,MAP_COLORS.lap_behind]);
drawMap({...race,rows:[{...a,x:null},b,c,d]});
assert.deepEqual(colours(),[undefined,silver,bronze,unknown]);
assert.ok(!legend.innerHTML.includes("h_driver"));
for (const mode of ["practice","qualifying"]) {
  const timed={me:null,session:{mode},rows:[{...a,best_ms:60000},{...b,best_ms:62000},c,d]};
  drawMap(timed);
  assert.deepEqual(colours(),[gold,silver,unknown,unknown]);
  drawMap({...timed,rows:[a,b,c,{...d,pos:0}]});
  assert.deepEqual(colours(),[unknown,unknown,unknown,unknown]);
  chooseSide(timed,"B",b);
  drawMap(timed);
  assert.deepEqual(colours(),[gold,MAP_COLORS.B,unknown,unknown]);
  drawMap({...timed,me:{row:0},rows:[{...a,me:true},b,c,d]});
  assert.deepEqual(colours(),[MAP_COLORS.own,MAP_COLORS.B,unknown,unknown]);
  chooseSide(timed,"B",null);
}
drawMap({...race,me:{row:0},rows:[{...a,me:true},b,c,d]});
assert.deepEqual(colours(),[MAP_COLORS.own,silver,bronze,unknown]);
assert.ok(legend.innerHTML.includes(gold));
assert.deepEqual(text,[]);
""".replace("__PAIR_COLOURS__", json.dumps(PAIR_COLOURS))
    )


def test_hollow_markers_use_full_laps_to_the_leader_and_keep_podium_and_driver_colours():
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
const legend = {dataset:{}}, element = {classList:{toggle(){}}};
const strokes = [], fills = [], labels = [];
const g = {
  setTransform(){}, clearRect(){strokes.length=fills.length=labels.length=0;},
  save(){}, restore(){}, translate(){}, beginPath(){}, closePath(){}, arc(){},
  rotate(){}, moveTo(){}, lineTo(){}, rect(){}, fillRect(){},
  fill(){fills.push(this.fillStyle);}, stroke(){strokes.push(this.strokeStyle);},
  fillText(label){labels.push(label);}
};
const canvas={getContext:()=>g,getBoundingClientRect:()=>({width:640,height:480})};
global.window = {devicePixelRatio:1};
global.document = {getElementById:id=>id==="track-map" ? canvas : id==="legend" ? legend : element};
const car={plid:4,x:15,y:60,heading_rad:0,pos:2,pit:true,lap:2,laps_down:1};
const race={session:{mode:"race"},me:null,rows:[car]};
inspected=followed=driverRef(race,car);
drawMap(race);
assert.match(legend.innerHTML,/dot lapped.*lg_lapped/);
assert.ok(strokes.includes("#fff") && strokes.includes(MAP_COLORS.silver));
assert.ok(!fills.includes(MAP_COLORS.silver));
assert.deepEqual(labels,["P"]);
assert.ok(mapHits.marks[0].lapped && mapHits.marks[0].selected);
chooseSide(race,"A",car);
drawMap(race);
assert.ok(strokes.includes("#fff") && strokes.includes(MAP_COLORS.A));
assert.ok(!fills.includes(MAP_COLORS.A) && !strokes.includes(MAP_COLORS.silver));
assert.deepEqual(labels,["P"]);
drawMap({...race,me:{row:1},rows:[{...car,arrow:"behind"},{plid:5,me:true,x:null,y:null}]});
assert.ok(strokes.includes("#fff") && strokes.includes(MAP_COLORS.A));
assert.ok(!fills.includes(MAP_COLORS.A) && !strokes.includes(MAP_COLORS.behind));
assert.deepEqual(labels,["P"]);
chooseSide(race,"A",null);
for (const mode of ["practice","qualifying"]) {
  drawMap({...race,session:{mode}});
  assert.ok(!legend.innerHTML.includes("lg_lapped") && !mapHits.marks[0].lapped);
}
for (const laps_down of [null,undefined,0]) {
  drawMap({...race,rows:[{...car,laps_down}]});
  assert.ok(legend.innerHTML.includes("lg_lapped") && !mapHits.marks[0].lapped);
  assert.ok(fills.includes(MAP_COLORS.silver));
}
drawMap({...race,me:{row:0},rows:[{...car,pos:5,heading_rad:null,me:true,laps_down:2}]});
assert.ok(strokes.includes(MAP_COLORS.own) && !fills.includes(MAP_COLORS.own));
assert.ok(legend.innerHTML.includes("lg_lapped"));
drawMap({...race,me:{row:0},rows:[{...car,pos:5,me:true,laps_down:0}]});
assert.ok(fills.includes(MAP_COLORS.own) && !mapHits.marks[0].lapped);
// Second in the race, the driver's own car is still green, hollow or not.
drawMap({...race,me:{row:0},rows:[{...car,me:true,laps_down:0}]});
assert.ok(fills.includes(MAP_COLORS.own) && !fills.includes(MAP_COLORS.silver));
drawMap({...race,me:{row:0},rows:[{...car,me:true,laps_down:2}]});
assert.ok(strokes.includes(MAP_COLORS.own) && !strokes.includes(MAP_COLORS.silver));
"""
    )


def test_map_uses_equal_arrows_and_ignores_fastest_lap_and_flags_for_colour():
    _run_page_script(
        """
const assert = require("node:assert/strict");
const text = [], tips = [], fills = [];
const g = {
  setTransform(){}, clearRect(){}, save(){}, restore(){}, translate(){}, beginPath(){},
  closePath(){}, arc(){}, rotate(){}, lineTo(){}, stroke(){},
  moveTo(x, y){tips.push(-y);}, fill(){fills.push(this.fillStyle);}, fillText(s){text.push(s);}
};
const canvas = {getContext: () => g, getBoundingClientRect: () => ({width:640, height:480})};
const element = {dataset:{}, classList:{toggle(){}}};
global.window = {devicePixelRatio:1};
global.document = {getElementById: id => id === "track-map" ? canvas : element};
for (const mode of ["race", "practice", "qualifying"]) {
  for (const first of [true, false]) {
    const rows = [
      {x:0, y:0, pos:1, me:first, fastest:true, best_ms:60500, heading_rad:0},
      {x:1, y:1, pos:2, me:!first, best_ms:62200, heading_rad:1, yellow:true},
      {x:200, y:100, pos:3, best_ms:65000, heading_rad:2, blue:true}
    ];
    tips.length = fills.length = 0;
    drawMap({session:{mode}, rows, me:{row:first ? 0 : 1}});
    assert.deepEqual(text, []);
    assert.equal(tips.length, 3);
    assert.ok(tips.every(r => r === tips[0])); // A close pair and an isolated car have the same size.
    // Fastest lap and flags change no colour. The observed driver is drawn last, on top.
    const {gold, silver, bronze, own, unknown} = MAP_COLORS;
    const others = mode !== "race" ? [unknown, unknown] : [bronze, first ? silver : gold];
    assert.deepEqual(fills, [...others, own]);
  }
}
"""
    )


def test_map_arrows_pit_badges_and_crowded_grids():
    """Run the map's own drawing functions against a recording canvas."""
    _run_page_script(
        """
const assert = require("node:assert/strict");
const rotations = [], text = [], tips = [], squares = [];
const g = {
  save() {}, restore() {}, translate() {}, beginPath() {}, closePath() {},
  stroke() {}, fill() {}, lineTo() {}, fillRect() {},
  rotate(rad) { rotations.push(rad); }, moveTo(x, y) { tips.push([x, y]); },
  rect(...p) { squares.push(p); }, fillText(s) { text.push(s); }
};
const quarter = Math.PI / 2;
for (const heading_rad of [0, quarter, 2 * quarter, 3 * quarter, null, undefined]) {
  drawCar(g, {c: {heading_rad}, x: 10, y: 20, r: 8});
}
assert.deepEqual(rotations, [-0, -quarter, -2 * quarter, -3 * quarter]);
assert.ok(tips.length === 4 && tips.every(([x, y]) => x === 0 && y < 0));
assert.equal(squares.length, 2);

const grid = Array.from({length: 20}, (_, i) => ({
  c: {pos: i + 1, heading_rad: 0, me: i === 13, pit: i === 1 || i === 2, blue: i === 0},
  x: 125 + i % 2, y: 100 + i, r: 6
}));
const labels = mapLabels(grid, 250, 220);
assert.equal(labels.length, 2);
for (const item of labels) {
  drawLabel(g, item);
  const {x, y, w, h} = item.label;
  assert.ok(x >= w && x + w <= 250 && y >= h && y + h <= 220);
  for (const {label: b} of labels) if (b !== item.label) {
    assert.ok(Math.abs(x - b.x) >= w + b.w || Math.abs(y - b.y) >= h + b.h);
  }
}
assert.deepEqual(text, ["P", "P"]);
assert.equal(rotations.length, 4);
"""
    )


def test_sector_comparisons_keep_ahead_and_behind_independent_on_the_same_race_lap():
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
T = {me_ahead: "Ahead", me_behind: "Behind", h_sector:"S{n}"};
const first = {pos: 1, lap: 6, sectors: [{ms: 32300}, {ms: 27000}]};
const me = {pos: 2, lap: 6, sectors: [{ms: 32100}, {ms: 27420}]};
const third = {pos: 3, lap: 6, sectors: [{ms: 31870}, {ms: 27420}]};
const race = {live: true, session: {mode: "race", sectors:2}, rows: [first, me, third]};
const ahead = {label: "Ahead · P1", delta: [-0.2, 0.42]};
const chaser = {label: "Behind · P3", delta: [0.23, 0]};
assert.deepEqual(sectorComparisons(race, me), [ahead, chaser]);
assert.deepEqual(sectorComparisons(race, first), [{label: "Behind · P2", delta:[0.2,-0.42]}]);
assert.deepEqual(sectorComparisons(race, third), [{label: "Ahead · P2", delta:[-0.23,0]}]);
const html = sectorTable(race,me);
assert.match(html, /Ahead · P1<\/th><td class="good previous-sector">−0.200/);
assert.match(html, /Behind · P3<\/th><td class="bad previous-sector">\+0.230<\/td><td class="previous-sector">0.000/);
for (const change of [{lap:5},{sectors:null},{sectors:[{ms:31100}]}]) {
  const state = {...race, rows:[first, me, {...third, ...change}]};
  assert.deepEqual(sectorComparisons(state,me),[ahead,{label:chaser.label,delta:null}]);
  assert.ok(!sectorTable(state,me).includes("+0.230"));
}
for (const change of [{finished:true},{pit:true},{pos:4}]) {
  const state = {...race, rows:[first, me, {...third, ...change}]};
  assert.deepEqual(sectorComparisons(state,me),[ahead]);
}
const line = {...race,rows:[{...first,lap:7},me,third]};
assert.deepEqual(sectorComparisons(line,me),[{label:ahead.label,delta:null},chaser]);
assert.deepEqual(sectorComparisons(race,{...me,pit:true}),[]);
assert.deepEqual(sectorComparisons(race,{...me,finished:true}),[]);
assert.deepEqual(sectorComparisons({...race,live:false},me),[]);
assert.equal(sectorTable({...race,session:{sectors:0}},me),"");
"""
    )


def test_live_sectors_replace_old_cells_and_compare_only_matching_splits():
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
T = {h_sector:"S{n}",me_sector_times:"Sectors (s)"};
const s = ms => ({ms,mark:0});
const a = {plid:1,pos:1,lap:4,sectors:[s(21000),s(32000),s(17000)],current_sectors:[s(20500)]};
const b = {plid:2,pos:2,lap:4,sectors:[s(21200),s(31500),s(17400)],
  current_sectors:[s(20400),s(30900)],best_lap_sectors_ms:[20700,31000,17000]};
const state = {live:true,session:{mode:"race",sectors:3,track:"BL1"},rows:[a,b],me:{row:1}};
assert.deepEqual(sectorComparisons(state,b)[0].delta,[-0.1,null,0.4]);
assert.deepEqual(driverDeltas(state,a,b),[0.1,0.5,-0.4]);
const html=sectorTable(state,b);
assert.match(html,/class="v">20.400/);
assert.match(html,/class="v">30.900/);
assert.match(html,/class="v previous-sector">17.400/);
assert.match(html,/class="good">−0.100<\/td><td>—<\/td><td class="bad previous-sector">\+0.400/);
assert.doesNotMatch(html,/21.200|31.500|NaN|undefined/);
const first={...b,lap:1,sectors:null,current_sectors:[s(19900)]};
assert.deepEqual(driverDeltas(state,first,{...a,lap:1,sectors:null}),[-0.6,null,null]);
assert.deepEqual(driverDeltas(state,b,{...a,lap:5}),[-0.6,-1.1,null]);
assert.equal(driverDeltas(state,b,{...a,lap:6}),null);
state.session.mode="qualifying";
state.me.previous_best_sectors_ms=[21100,31900,17300];
state.me.qualifying_ref_sectors_ms=[20000,30000,17000];
a.best_ms=67000;
assert.deepEqual(sectorComparisons(state,b).map(row=>row.delta),[[-0.3,-0.1,0.1],[0.4,0.9,0.4]]);
assert.deepEqual(driverDeltas(state,b,{...a,lap:9}),[-0.1,null,0.4]);
"""
    )


def test_final_sector_gets_a_short_highlight_on_crossing_for_that_driver_only():
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
const a={plid:1,lap:2,name:"A",last_ms:60000,sectors:[{ms:29000},{ms:31000}]};
const b={...a,plid:2,name:"B"};
last={live:true,rows:[a,b],session:{mode:"race",track:"BL1",sectors:2}};
lastSeen=1000;
const next={...a,lap:3};
const state={...last,rows:[b,next]};
updateSectorLights(state,1100);
assert.ok(sectorAge(next,0) && !sectorAge(next,1) && sectorAge(b,1));
last=state;
lastSeen=1100+FINISH_HOLD_MS;
updateSectorLights(state,lastSeen);
assert.ok(sectorAge(next,1));
updateSectorLights({...state,rows:[{...next,lap:4,name:"C"}]},lastSeen+100);
assert.ok(sectorAge(next,1));
"""
    )


def test_archived_crossings_follow_the_selected_picture_even_when_the_same_driver_crosses_live():
    _run_page_script(r"""
const assert = require("node:assert/strict");
const archive = timingArchive();
const sample = (ms, lap) => {
  const state = {live:true,session:{track:"BL1",mode:"race",sectors:2},
    rows:[{plid:1,name:"A",lap,last_ms:60000,sectors:[{ms:29000},{ms:31000}]}]};
  updateSectorLights(state,ms);
  last = state; lastSeen = ms;
  archive.push(state,ms/1000);
};
const bright = t => !sectorAge(archive.at(t).rows[0],1);
sample(1000,2);
sample(1100,3);
assert.equal(bright(1),false);
assert.equal(bright(1.1),true);
sample(3000,3);
sample(5200,3);
assert.equal(bright(5.2),false);
assert.equal(bright(3),true);
assert.equal(bright(1.1),true);
assert.equal(bright(1),false);
""")


def test_mpr_final_sector_hold_follows_paused_game_time_and_resets_on_rewind():
    _run_page_script(r"""
const assert = require("node:assert/strict");
const sample = (now,ms,lap) => {
  const session = {mode:"race",track:"BL1",sectors:2,replay:true,replay_ms:ms};
  const row = {plid:1,name:"A",lap,last_ms:60000,sectors:[{ms:29000},{ms:31000}]};
  const state = {live:true,session,rows:[row]};
  updateSectorLights(state,now);
  last = state; lastSeen = now;
  return !sectorAge(row,1);
};
assert.equal(sample(1000,119900,2),false);
assert.equal(sample(1100,120000,3),true);
assert.equal(sample(4000,120000,3),true);
assert.equal(sample(6800,120000,3),true);
assert.equal(sample(6900,120500,3),true);
assert.equal(sample(7000,120100,3),false);
""")


def test_timed_modes_compare_real_reference_laps_without_race_intervals():
    _run_page_script(
        """
const assert = require("node:assert/strict");
T = {me_previous_best:"Previous best"};
const first = {pos:1,lap:11,name:"A<1",best_ms:60100,sectors:[{ms:32000},{ms:32000}]};
const driver = {pos:2,lap:4,best_ms:60200,sectors:[{ms:30200},{ms:30000}]};
const third = {pos:3,lap:9,name:"Next",best_ms:60540};
const me = {row:1,previous_best_sectors_ms:[30400,29980],qualifying_ref_sectors_ms:[30000,30100]};
const state = {live:true,session:{mode:"practice",sectors:2},me,rows:[first,driver,third]};
const own = {label:"Previous best",delta:[-0.2,0.02]};
assert.deepEqual(sectorComparisons(state,driver),[own]);
state.session.mode="qualifying";
assert.deepEqual(sectorComparisons(state,driver),[own,{label:"P1 · 1:00.100",delta:[0.2,-0.1]}]);
state.me={row:0,previous_best_sectors_ms:null,qualifying_ref_sectors_ms:[30200,30000]};
assert.deepEqual(sectorComparisons(state,first),[
  {label:"Previous best",delta:null},{label:"P2 · 1:00.200",delta:[1.8,2]}]);
state.rows = [first];
assert.deepEqual(sectorComparisons(state,first),[{label:"Previous best",delta:null}]);
assert.ok(!sectorTable(state,first).includes("NaN"));
"""
    )


def test_map_recovers_from_a_missing_or_mismatched_response_without_reloading():
    _run_page_script(
        """
const assert = require("node:assert/strict");
let now = 10000, name = "BL1", attempts = 0;
Date.now = () => now;
draw = drawMap = () => {};
directorPanel = () => ({show(){}});
json = async path => {
  if (path === "state.json") return {session:{track:name},rows:[],flags:{yellow:[]}};
  attempts++;
  if (attempts === 1) throw Error("offline");
  if (attempts === 2) return {track:"SO4",xy:[[1,2]]};
  if (name === "unknown") return {};
  return {track:name,xy:[[0,1]]};
};
async function poll() {
  await tick();
  await new Promise(resolve => setImmediate(resolve));
}
(async () => {
  await poll();
  assert.equal(track, null);
  await poll();
  assert.equal(attempts, 1);
  now += 5000;
  await poll();
  assert.equal(attempts, 2);
  assert.equal(track, null);
  now += 5000;
  await poll();
  assert.equal(track.track, "BL1");
  await poll();
  assert.equal(attempts, 3);
  name = "unknown";
  await poll();
  assert.equal(track, null);
  now += 5000;
  await poll();
  assert.equal(attempts, 4); // no repeated requests for unsupported layouts
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )


def test_a_slow_map_does_not_block_timing_or_replace_the_next_track():
    _run_page_script(
        """
const assert = require("node:assert/strict");
let name = "BL1", finish, states = 0, requests = 0;
draw = drawMap = () => {};
directorPanel = () => ({show(){}});
json = async path => {
  if (path === "state.json") { states++; return {session:{track:name},rows:[],flags:{yellow:[]}}; }
  requests++;
  if (name === "BL1") return new Promise(resolve => {finish = resolve;});
  return {track:name,xy:[[0,1]]};
};
(async () => {
  tick();
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(asking, false);
  await tick();
  assert.equal(requests, 1);
  name = "SO4";
  await tick();
  assert.equal(states, 3);
  finish({track:"BL1",xy:[[0,1]]});
  await new Promise(resolve => setImmediate(resolve));
  assert.notEqual(track?.track, "BL1");
  await tick();
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(track.track, "SO4");
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )


def test_the_page_asks_for_the_picture_ten_times_a_second():
    assert "const POLL_MS = 100;" in PAGE
    _run_page_script(r"""
const assert = require("node:assert/strict");
let now=0,timer=null,finish;
const performance={now:()=>now};
function setTimeout(fn,ms){assert.equal(timer,null);timer={fn,ms};}
tick=()=>new Promise(resolve=>{finish=resolve;});
(async()=>{
  for (const [elapsed,delay] of [[15,85],[105,0],[205,0],[25,75],[100,0]]) {
    const pending=pollTiming();
    assert.equal(timer,null);
    now+=elapsed;
    finish();await pending;
    assert.equal(timer.fn,pollTiming);
    assert.equal(timer.ms,delay);
    now+=timer.ms;timer=null;
  }
  const pending=pollTiming();
  remoteEnded=true;
  finish();await pending;
  assert.equal(timer,null);
})().catch(error=>{console.error(error);process.exitCode=1;});
""")
    # One question at a time, and an answer that does not come is given up
    # on: after that long the page says there is no signal.
    assert "if (asking) return;" in PAGE and "finally { asking = false; }" in PAGE
    assert "setTimeout(() => stop.abort(), LOST_MS)" in PAGE and "signal: stop.signal" in PAGE
    assert "const LOST_MS = 4000;" in PAGE
    assert "const lost = Date.now() - lastSeen > LOST_MS" in PAGE
    assert "drawHeader(state, lost)" in PAGE
    assert '$("state").textContent = say("no_signal")' in PAGE


def _picture() -> dict:
    """A picture with an observed car between two others, on a track with three sectors."""
    row = {"lap": 3, "sectors_ms": [30_000, 31_000, 29_000], "sector_marks": [2, 1, 0]}
    return observer_state(
        {
            "session_mode": "race",
            "num_sectors": 3,
            "standings": [
                {"pos": 1, "plid": 1, "name": "A", **row},
                {"pos": 2, "plid": 2, "name": "Me", "view": True, "interval_s": 1.5, **row},
                {"pos": 3, "plid": 3, "name": "C", "interval_s": 0.7, **row},
            ],
        }
    )


def test_the_page_covers_timing_fields_and_reports_blue_flags_in_actions():
    """Blue flag changes arrive through the action log, away from driver cards."""
    state = _picture()
    me = state["me"]
    assert "const {ahead,behind,row} = state.me;" in PAGE
    pedals = {f"{pedal}_pct" for pedal in ("throttle", "brake", "clutch")}
    assert 'const PEDALS = ["throttle","brake","clutch"];' in PAGE and 'me[id+"_pct"]' in PAGE
    for key in me.keys() - {"ahead", "behind"} - pedals:
        assert re.search(rf"\bme\??\.{key}\b", PAGE), f"me.{key}"
    assert f"const {{{','.join(me['traffic'])}}} = traffic" in PAGE
    assert "blue" in state["rows"][0]
    for kind in ("blue", "blue_clear"):
        assert f'case "{kind}": text = say("log_{kind}")' in PAGE
    # The server itself reads the race clock to work out gaps, battles and laps.
    for key in state["rows"][0].keys() - {"blue", "checkpoint"}:
        assert re.search(rf"\b(?:r|c|car|row)\.{key}\b", PAGE), f"a row: {key}"
    for key in state["rows"][0]["sectors"][0]:
        assert re.search(rf"\bsector\.{key}\b", PAGE), f"a sector: {key}"
    assert "state.session.sectors" in PAGE


def test_the_sectors_are_columns_after_the_last_lap_hidden_where_there_is_no_room():
    # A column for each sector, made from the number the picture gives.
    assert 'Array.from({length: count}, (_, i) => ["sec", "h_sector", 1, i])' in PAGE
    # In a race and outside one they come right after the last lap.
    assert len(re.findall(r'\["last", "h_last", 1\], \.\.\.sectors, ', PAGE)) == 2
    # The third item of a column hides it on a narrow screen: a phone has
    # no room for them, and the driver's own are in its panel.
    assert '${narrow ? " hide-narrow" : ""}' in PAGE
    narrow = PAGE[PAGE.index("@media (max-width: 760px)") :]
    assert ".hide-narrow { display: none; }" in narrow[: narrow.index("</style>")]
    # Between a phone and a wide screen the table has no room for them either.
    assert "@media (max-width: 1239px) { .sec { display: none; } }" in PAGE
    assert "@media (max-width: 1339px) { main.s4 .sec { display: none; } }" in PAGE
    # The marks: green for the car's best, purple for the best of them all.
    assert 'const MARKS = ["", " pb", " fastest"];' in PAGE
    assert "td.fastest, .v.fastest { color: var(--purple);" in PAGE
    assert "td.pb, .v.pb," in PAGE


_DRIVER_DOM = """
const assert = require("node:assert/strict");
const nodes = new Map();
function element(id) {
  if (!nodes.has(id)) {
    const classes = new Set(), attrs = new Map();
    const node = {
      writes:0, style:{}, dataset:{},
      classList:{
        toggle(name, on = !classes.has(name)) {
          node.writes++; if (on) classes.add(name); else classes.delete(name);
        },
        contains(name) { return classes.has(name); },
      },
      setAttribute(k,v) { node.writes++; attrs.set(k,v); },
      getAttribute(k) { return attrs.get(k); },
      getContext() { return null; },  // the tests of a dial bring their canvas
    };
    for (const key of ["innerHTML", "textContent", "className"]) {
      let value = "";
      Object.defineProperty(node, key, {
        get() { return value; }, set(s) { node.writes++; value = s; }
      });
    }
    nodes.set(id, node);
  }
  return nodes.get(id);
}
const document = {getElementById:element, querySelector:element};
const lit = id => {
  const [kind,corner] = id.split("-");
  return $("lights-"+corner).innerHTML.includes(`<stop class="${kind}"`);
};
"""


def test_observer_full_screen_keeps_the_workspace_and_respects_browser_exit():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const events = {}, screen = $("observer-screen");
screen.hidden = true;
document.documentElement = {};
setupObserverScreen();
assert.equal(screen.hidden,true);
document.documentElement.requestFullscreen = function() { document.fullscreenElement=this; };
document.exitFullscreen = () => { document.fullscreenElement=null; };
document.addEventListener = (name,fn) => {events[name]=fn;};
screen.addEventListener = (name,fn) => {events[name]=fn;};
workspace = {dataset:{view:"map"}};
setupObserverScreen();
(async () => {
  assert.equal(screen.hidden,false);
  await events.click();
  assert.equal(document.fullscreenElement,document.documentElement);
  assert.equal(screen.getAttribute("aria-pressed"),"true");
  assert.deepEqual(workspace.dataset,{view:"map"});
  document.exitFullscreen();
  events.fullscreenchange();
  assert.equal(screen.getAttribute("aria-pressed"),"false");
  await events.click();
  await events.click();
  assert.equal(document.fullscreenElement,null);
  assert.equal(screen.getAttribute("aria-pressed"),"false");
})();
"""
    )


def test_expand_timing_only_changes_the_layout_of_the_existing_board():
    assert 'id="open-cards"' not in PAGE
    _run_page_script(
        _DRIVER_DOM
        + r"""
let toggle;
const button=$("timing-columns"), board=$("board");
button.addEventListener = (event,fn) => { if (event === "click") toggle=fn; };
setupTimingColumns();
for (const on of [true,false,true]) {
  toggle();
  assert.equal(board.classList.contains("all-times"),on);
  assert.equal(button.getAttribute("aria-pressed"),String(on));
}
assert.equal($("rows").writes,0);
"""
    )


def test_live_card_speed_changes_without_refreshing_the_name_or_the_times():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const car = {plid:7,name:"A",speed_kmh:162.8,pos:1};
const other = {plid:8,name:"A",speed_kmh:245.2,pos:2};
const speed = $("speed-a"), name = $("name-a"), body = $("body-a");
for (const mode of ["practice","qualifying","race"]) {
  const state = {live:true,session:{mode},rows:[car,other],me:{row:1,speed_kmh:253}};
  followed = driverRef(state,other);
  chooseSide(state,"A",car);
  drawTracking(state);
  assert.equal(speed.innerHTML,"163 <small>km/h</small>");
  const previous = [name.writes,speed.writes,body.writes];
  car.speed_kmh=163.1;
  drawTracking(state);
  assert.deepEqual([name.writes,speed.writes,body.writes],previous);
  car.speed_kmh=0;
  drawTracking(state);
  assert.equal(speed.innerHTML,"0 <small>km/h</small>");
  assert.deepEqual([name.writes,body.writes],[previous[0],previous[2]]);
  assert.match(speedReading({...state,me:null},other),/^245 /);
  assert.match(speedReading({...state,live:false},other),/^— /);
  for (const speed_kmh of [null,undefined,NaN,-1])
    assert.match(speedReading(state,{...car,speed_kmh}),/^— /);
  car.speed_kmh=162.8;
}
"""
    )


def test_penalty_labels_follow_each_driver_and_clear_without_changing_selection():
    _run_page_script(
        _DRIVER_DOM
        + """
T = {penalty_dt:"Drive-through", penalty_sg:"Stop-go", penalty_time:"Time penalty {time}"};
const own = {name:"A", pos:1, penalty:"DT"};
const penalised = {plid:5, name:"B", pos:2, penalty:"+45 s"};
const state = {live:true, session:{mode:"race"}, rows:[own, penalised], me:{row:0}};
chooseSide(state,"B",penalised);
const badge=()=>{drawTracking(state);return $("status-b").innerHTML;};
drawDriver(state);
assert.match($("driver-times").innerHTML, /aria-label="Drive-through"[^>]*>DT</);
assert.match(badge(), /aria-label="Time penalty [+]45 s"[^>]*>[+]45 s</);
own.penalty = "";
penalised.penalty = "SG";
drawDriver(state);
assert.doesNotMatch($("driver-times").innerHTML, /class="penalty"/);
assert.match(badge(), /aria-label="Stop-go"[^>]*>SG</);
penalised.penalty = "";
assert.doesNotMatch(badge(), /class="penalty"/);
"""
    )


def test_driver_inputs_distinguish_zero_missing_and_opposite_steering():
    assert 'id="steer-wheel"' in PAGE and 'id="bar-steer"' not in PAGE
    _run_page_script(
        _DRIVER_DOM
        + """
T = {lang:"es"};
const me = {row:0,throttle_pct:83.5,brake_pct:0,clutch_pct:null,steer_deg:12.4};
const state = {live:true,session:{mode:"race"},rows:[{name:"Local",pos:1}],me};
drawDriver(state);
assert.equal($("driver-inputs").hidden,false);
assert.equal($("val-throttle").textContent,"84%");
assert.equal($("val-brake").textContent,"0%");
assert.equal($("val-clutch").textContent,"—");
assert.equal($("val-steer").textContent,"12,4°");
assert.equal($("val-steer").dataset.side,"left");
assert.equal($("steer-wheel").style.transform,"rotate(-49.6deg)");
const writes = $("val-throttle").writes;
drawDriver({...state,me:{...me,steer_deg:-7.1}});
assert.equal($("val-throttle").writes,writes);
assert.equal($("val-steer").textContent,"7,1°");
assert.equal($("val-steer").dataset.side,"right");
assert.equal($("steer-wheel").style.transform,"rotate(28.4deg)");
const drive = next => { drawInputs(next); moveDash(next); };
drive({...me,steer_deg:7.1});  // The same figure, to the other side.
assert.equal($("val-steer").dataset.side,"left");
assert.equal($("steer-wheel").style.transform,"rotate(-28.4deg)");
drive({...me,steer_deg:0});
assert.equal($("val-steer").textContent,"0,0°");
assert.equal($("val-steer").dataset.side,"");
assert.equal($("steer-wheel").style.transform,"rotate(0.0deg)");
assert.ok(!$("input-steer").classList.contains("missing"));
drawDriver({...state,live:false});
assert.ok($("input-steer").classList.contains("missing"));
assert.equal($("val-steer").textContent,"—");
assert.equal($("steer-wheel").style.transform,"rotate(0.0deg)");
for (const id of ["brake","throttle","clutch"]) {
  assert.equal($("val-"+id).textContent,"—");
  assert.equal($("bar-"+id).style.transform,"scaleY(0.000)");
}
drawDriver({...state,me:null});
assert.equal($("driver-inputs").hidden,true);
"""
    )


def test_turkish_writes_the_percent_mark_before_the_figure():
    """%2,50 and −%0,50, where the other languages write 2,50 % and −0,50 %."""
    _run_page_script(
        _DRIVER_DOM
        + """
T = {lang: "tr", me_fuel_margin: "Bitiş ≈ {margin} tur", me_per_lap: "{change}/tur"};
const me = {row: 0, fuel_pct: 12.5, fuel_laps: 5.0, fuel_burn_pct_per_lap: 2.5,
            fuel_margin_laps: -0.2};
const shown = strategy(me, true);
for (const text of [">%2,50/tur<", 'title="Bitiş ≈ −0,2 tur"', "−%0,50<"]) {
  assert.ok(shown.includes(text), text);
}
assert.doesNotMatch(shown.replace(/<[^>]*>/g,"|"), /[0-9][ \u00a0]?%/);
// In the tank the unit is a sign of the instrument, as on the overlay.
assert.ok(shown.includes("<b>13</b><small>%</small>"));
drawInputs({brake_pct:55});
assert.equal($("val-brake").textContent, "%55");
T.lang = "es";
drawInputs({brake_pct:56});
assert.equal($("val-brake").textContent, "56%");
assert.ok(strategy(me, true).includes(">2,50 %/tur<"));
"""
    )


def test_the_driver_panel_prioritises_pace_wheels_traffic_and_strategy():
    for key in (
        "me_performance",
        "me_grip",
        "traffic",
        "circle",
        "me_tyres",
        "me_strategy",
        "me_gear",
        "me_speed",
    ):
        assert f'say("{key}")' in PAGE
    assert PAGE.count("font-variant-numeric: tabular-nums") >= 6
    _run_page_script(
        _DRIVER_DOM
        + """
const panel = () => ["driver-times","driver-extras","traffic-rows"].map(id => $(id).innerHTML).join("");
T = {lang: "es", me_fuel_margin: "Meta ≈ {margin} v", me_gap_leader: "Al líder {gap}",
     me_delta_sub: "frente a la mejor", h_sector: "S{n}", finish: "Meta", me_per_lap: "{change}/v"};
const me = {row: 0, speed_kmh: 173.2, gear: "4", split_delta_ms: -182, timing_sector: 2, pace_3_ms: 71123,
            ahead: {pos: 2, name: "R<1", gap_s: 2.04, trend_s: -0.3}, behind: {pos: 4, name: "R<2", gap_s: 0.51},
            traffic: {ahead: [[1, 22]], behind: [], note: ""}, fuel_pct: 12.5, fuel_laps: 5.0,
            fuel_burn_pct_per_lap: 2.5, fuel_margin_laps: -0.2, tyre_laps: 2,
            tyres: [{corner: "FL", temp_c: 93, mean_c: 90.4, active: ["slide"]},
                    {corner: "<fake>", temp_c: 100, active: ["<fake>"]}]};
const state = {live: true, session: {mode: "race"},
               rows: [{name:"<Me>", pos: 3}, {name: "R<1", pos: 2, lap: 5}], me};
drawDriver(state);
assert.deepEqual(["figure-speed","gear"].map(id => $(id).textContent),["173","4"]);
for (const text of ["&lt;Me&gt;", "R&lt;1", "1:11.123",
                    'frente a la mejor · S2 <strong class="good">−0.182 s<',
                    "<b>22</b><small>m</small>", ">P2</span>",
                    "R&lt;2", "<b>2.0<small> s</small></b>", "<b>0.5<small> s</small></b>",
                    "2,50 %/v", 'title="Meta ≈ −0,2 v"', "−0,50\u00a0%"]) {
  assert.ok(panel().includes(text), text);
}
assert.doesNotMatch(panel() + $("wheels").innerHTML, /<Me>|R<[12]|<fake>/);
// The panel of the grip: the four tyres and, beside them, the screen of how they go.
assert.ok($("wheels").innerHTML.startsWith('<h3>me_grip <span id="grip-laps"></span></h3><div class="grip-panel">'));
assert.ok(lit("slide-FL") && !lit("spin-FL") && !lit("lock-FL"));
assert.ok(!strategy(me, false).includes("Meta"));
assert.ok(!strategy({...me, fuel_margin_laps:null}, true).includes("Meta"));
assert.ok(strategy({...me, fuel_burn_pct_per_lap:null}, true).includes('title="Meta ≈ −0,2 v"'));
drawDriver({...state, me:{row:0}});
assert.doesNotMatch(panel(), /NaN|undefined|<Me>|Meta|[0-9] %/);
assert.equal($("tyre-balance").textContent, "");
assert.ok(!lit("slide-FL"));
"""
    )


_WHEEL_CLOCK = """
let now = 0, serial = 0;
const performance = {now: () => now}, timers = new Map();
function setTimeout(fn, delay) {
  timers.set(++serial, {due:now + delay, fn});
  return serial;
}
function clearTimeout(id) { timers.delete(id); }
function advance(ms) {
  now += ms;
  for (const [id, timer] of timers) {
    if (timer.due <= now) { timers.delete(id); timer.fn(); }
  }
}
const fl = {corner:"FL", temp_c:86, active:[]};
const rr = {corner:"RR", temp_c:81, active:[]};
const driver = {plid:7, name:"Alex", lap:4, stops:0, pit:false};
const state = {live:true, session:{mode:"race", track:"BL1"}, rows:[driver],
               me:{row:0, tyres:[rr, fl]}, flags:{yellow:[]}};
const drawTyres = () => drawWheels(state, state.me, driver);
const reading = id => $(id).textContent;
"""


def test_texts_recover_before_setting_up_listeners_and_polling_once():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const events = [], delays = [];
document.documentElement = {};
document.addEventListener = name => events.push(name);
$("board").querySelector = selector => {
  assert.equal(selector,".scroll");
  return $("rows").parentElement;
};
const window = {addEventListener:name => events.push(name)};
const matchMedia = () => ({matches:false});
for (const id of ["rows","map-follow","picks","log-key","driver-menu","views","timing-columns","tracked-cards",
                  "map-zoom-in","map-zoom-out","map-zoom-reset","map-expand","history","bc-start","bc-help","bc-range","bc-stage","broadcast",
                  "map-layers",...LAYERS.names.map(name => "map-layer-"+name)])
  $(id).addEventListener = name => events.push(name);
const canvasEvents = [];
$("track-map").addEventListener = name => canvasEvents.push(name);
// The laps of the engineer: their lists, their charts and their map.
const lapsEvents = [], lapsMapEvents = [];
for (const id of ["laps-reference","laps-compared","laps-follow","laps-list","laps-charts","laps-paint","laps-corners",
                  "laps-layers","laps-zoom-in","laps-zoom-out","laps-zoom-reset",
                  "laps-span-in","laps-span-out","laps-span-all",
                  ...LAYERS.names.map(name => "laps-layer-"+name)])
  $(id).addEventListener = name => lapsEvents.push(name);
$("laps-map").addEventListener = name => lapsMapEvents.push(name);
$("detail").append = () => {};
$("views").querySelectorAll = () => [];
let requests = 0, polls = 0, intervals = 0;
const labels = {lang:"es",title:"Tiempos",h_board:"Posiciones",driver_hint:"Elige un piloto"};
json = async path => {
  assert.equal(path,"strings.json");
  if (++requests === 1) throw Error("offline");
  return requests === 2 ? {} : labels;
};
function setTimeout(fn,ms) {
  if (fn===pollTiming) { assert.ok(ms>=0 && ms<=100); intervals++; return; }
  delays.push(ms); setImmediate(fn);
}
tick = async () => { polls++; };
(async () => {
  await start();
  assert.equal(requests,3);
  assert.equal(delays.length,2);
  assert.ok(delays.every(ms=>ms>=500));
  assert.equal(document.documentElement.lang,"es");
  assert.equal($("h-board").textContent,labels.h_board);
  assert.equal($("board-hint").textContent,labels.driver_hint);
  const count = names => Object.fromEntries([...new Set(names)].sort()
    .map(name => [name,names.filter(other => other === name).length]));
  assert.deepEqual(count(events),{blur:1,change:8,click:13,contextmenu:4,dblclick:1,focusin:1,
    fullscreenchange:1,input:1,keydown:4,pagehide:1,pointercancel:3,pointerdown:7,pointermove:3,
    pointerup:2,resize:2,touchend:2,webkitfullscreenchange:1});
  assert.deepEqual(count(lapsEvents),{change:9,click:8,dblclick:1,keydown:2,pointercancel:1,pointerdown:1,
    pointerleave:1,pointermove:1,pointerup:1,touchcancel:1,touchend:1,touchmove:1,touchstart:1,wheel:1});
  assert.deepEqual(count(lapsMapEvents),{dblclick:1,lostpointercapture:1,pointercancel:1,pointerdown:1,
    pointermove:1,pointerup:1,touchcancel:1,touchend:1,touchmove:1,touchstart:1,wheel:1});
  assert.deepEqual(count(canvasEvents),{click:1,contextmenu:2,lostpointercapture:1,pointercancel:2,
    pointerdown:2,pointerleave:1,pointermove:2,pointerup:2,touchcancel:1,touchend:2,touchmove:1,
    touchstart:1,wheel:1});
  assert.equal(polls,1);
  assert.equal(intervals,1);
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )


def test_header_distinguishes_replay_and_pause_from_live_timing_and_signal_loss():
    _run_page_script(
        _DRIVER_DOM
        + _WHEEL_CLOCK
        + r"""
T = {live:"Live", paused:"Paused", replay:"Replay", no_signal:"No signal", waiting:"Waiting"};
function checkStatus(text, className, lost = false) {
  drawHeader(state, lost);
  assert.equal(reading("state"), text);
  assert.equal($("state").className, className);
}
checkStatus("Live", "state live");
state.session.replay = true;
checkStatus("Replay", "state replay");
state.session.paused = true;
checkStatus("Paused", "state paused");
checkStatus("No signal", "state lost", true);
state.session.paused = false;
checkStatus("Replay", "state replay");
state.session.replay = false;
state.live = false;
checkStatus("Waiting", "state");
"""
    )


def test_lost_timing_keeps_the_delayed_lap_record_and_progress_in_the_header():
    _run_page_script(
        _DRIVER_DOM
        + r"""
T = {lap_of:"{lap}/{total}", fastest:"{who} {time}", no_signal:"Offline"};
const frame = (lap,name) => ({live:true,rows:[{plid:1,name}],fastest:{ms:60000,name},
  session:{mode:"race",track:"BL1",leader_lap:lap,laps_total:10},
  flags:{yellow:[],finish:lap===10}});
last = frame(10,"Future");
const past = frame(4,"Earlier");
broadcast = {pick:()=>past,delayed:()=>true,lost(){}};
json = async () => { throw Error("offline"); };
(async () => {
  await tick();
  assert.equal($("state").textContent,"Offline");
  assert.equal($("laps").textContent,"4/10");
  assert.match($("fast").innerHTML,/Earlier/);
  assert.equal($("progress-fill").style.width,"30.0%");
  assert.equal($("flag").hidden,true);
  assert.equal(last.session.leader_lap,10);
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )


def test_empty_first_poll_and_lost_connection_cannot_leave_live_alerts():
    _run_page_script(
        _DRIVER_DOM
        + _WHEEL_CLOCK
        + r"""
drawBoard = drawMap = syncTabs = () => {};
directorPanel = () => ({show(){}});
state.session.track = null;
state.flags.yellow = ["Alex"];
driver.blue = true;
fl.active = ["lock"];
let answer = {};
json = async () => {
  if (answer === "offline") throw Error("lost");
  return answer;
};
function checkOffline() {
  assert.equal($("flag").hidden,true);
  for (const id of ["driver","detail","board"]) assert.ok($(id).classList.contains("offline"),id);
  assert.ok(!lit("lock-FL"));
  for (const id of ["val-brake","val-steer","gear","figure-revs","figure-speed","figure-delta-time",
      "figure-delta-speed"]) assert.equal(reading(id),"—",id);
  assert.equal(timers.size,0);
}
(async () => {
  await tick();
  assert.equal(last,null);
  assert.equal($("state").className,"state lost");
  draw();
  Object.assign(state.me,{brake_pct:40,steer_deg:3,rpm:4000,delta_ms:120,speed_delta_kmh:-3,gear:"2"});
  answer = state;
  await tick();
  assert.ok(lit("lock-FL") && !$("flag").hidden);
  assert.deepEqual(["val-brake","val-steer","gear","figure-revs"].map(reading),["40%","3.0°","2","4000"]);
  assert.deepEqual(["figure-delta-time","figure-delta-speed"].map(reading),["+0.1","−3"]);
  for (answer of ["offline",{},null,{session:{},rows:[]}]) {
    await tick();
    assert.equal(last,state);
    checkOffline();
    draw();
    checkOffline();
  }
  answer = {...state,live:false};
  await tick();
  checkOffline();
  answer = state;
  await tick();
  assert.ok(lit("lock-FL") && !$("flag").hidden);
  assert.ok(!$("board").classList.contains("offline"));
  assert.equal(reading("val-brake"),"40%");
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )


def test_observer_uses_the_grip_overlays_event_order_and_colours():
    pytest.importorskip("PySide6")
    pytest.importorskip("pyqtgraph")
    from lfs_telemetry.studio.widgets.live_modules.tyre_risk import LIGHT_COLORS, LIGHTS

    lights = re.findall(r"\.lamp \.(\w+)\s*\{\s*stop-color:\s*(#[\da-f]+)", PAGE)
    assert lights == [
        (kind, colour.name()) for kind, colour in zip(LIGHTS, LIGHT_COLORS, strict=True)
    ]
    _run_page_script(f'require("node:assert/strict").deepEqual(TYRE_EVENTS, {json.dumps(LIGHTS)});')


def test_dashboard_lamps_change_in_pits_and_disappear_on_signal_loss():
    _run_page_script(
        _DRIVER_DOM
        + _WHEEL_CLOCK
        + r"""
T = {warn_engine:"Engine", warn_engine_severe:"Severe", warn_oil_warn:"Oil pressure"};
const lights = $("dash-warnings");
state.me.warnings = ["engine_severe","oil_warn","battery","fuel_warn"];
drawTyres();
assert.equal((lights.innerHTML.match(/class="dash-lamp /g)||[]).length,4);
assert.match(lights.innerHTML, /engine_severe" role="img" title="Severe"/);
assert.match(lights.innerHTML,/oil_warn" role="img" title="Oil pressure"/);
assert.equal(standingsSignals(state,driver),"");
const before = lights.writes;
advance(1000);
drawTyres();
assert.equal(lights.writes,before);
driver.pit = true;
driver.stops++;
drawTyres();
assert.match(lights.innerHTML,/engine_severe/);
state.me.warnings = ["engine"];
drawTyres();
assert.match(lights.innerHTML,/engine" role="img" title="Engine"/);
assert.doesNotMatch(lights.innerHTML,/severe|oil_warn|battery|fuel_warn/);
state.me.warnings = [];
drawTyres();
assert.equal(lights.innerHTML,"");
state.me.warnings = ["battery"];
drawTyres();
assert.match(lights.innerHTML,/battery/);
drawHeader(state,true);
assert.equal(lights.innerHTML,"");
drawTyres();
drawDriver({...state,me:null});
assert.equal(lights.innerHTML,"");
"""
    )


def test_impacts_and_repairs_remain_in_actions_with_speed_and_repair_zones():
    _run_page_script(
        _DRIVER_DOM
        + r"""
T = {lang:"es", log_contact:"Contacto", log_object:"Objeto", log_wall:"Muro",
     log_closing:"Acercamiento {speed} km/h", impact_strong:"Fuerte", impact_light:"Leve",
     log_repairing:"Reparando",zone_fl:"delantera izquierda",zone_body_minor:"carrocería"};
const action = (kind,extra={}) => logItem({kind,name:"Driver",lap:4,...extra});
assert.match(action("contact",{impact:"light",closing_kmh:3.6}),/Driver.*Contacto.*Leve.*3,6 km\/h/);
assert.match(action("object",{impact:"strong",closing_kmh:25.2}),/Objeto.*Fuerte.*25,2 km\/h/);
assert.match(action("wall"),/Muro/);
assert.doesNotMatch(action("wall"),/km\/h|Fuerte|undefined/);
assert.match(action("repairing",{zones:["fl","body_minor"]}),/Reparando · delantera izquierda, carrocería/);
assert.equal(action("<fake>"),"");
"""
    )


def test_driver_cards_match_standings_alerts_and_clear_with_the_session():
    _run_page_script(
        _DRIVER_DOM
        + r"""
T = {event_retired:"Retired",penalty_sg:"Stop-go"};
for (const mode of ["race","practice","qualifying"]) {
  const car = {plid:3,name:"Alice",pos:1,lap:2,stops:1,penalty:"SG",blue:true,yellow:true,pit:true,
    events:{incident:"contact",off_path:true,repair:"repairing",zones:["fl"]}};
  const state = {live:true,session:{mode},rows:[car],me:{row:0,warnings:["engine_severe"]}};
  chooseSide(state,"D",car);
  const check = () => {
    workspace={dataset:{view:"overview"}};
    drawTracking(state);
    const signals = standingsSignals(state,car);
    assert.equal($("status-d").innerHTML,signals);
    assert.doesNotMatch($("body-d").innerHTML,/row-signals|chip|notice|handover-line|pit-signal|signal-text/);
    workspace.dataset.view="driver";
    drawDriver(state);
    const title = $("driver-times").innerHTML;
    assert.doesNotMatch(title,/class="tag |notice (?!retired)|engine_severe|repairing|off_path|contact/);
    assert.equal((title.match(/class="row-signals"/g)||[]).length,signals ? 1 : 0);
    if (signals) assert.ok(title.includes(signals));
    return signals;
  };
  assert.match(check(),/Stop-go.*SG/);
  car.events.retired=true;
  car.finished=true;
  assert.match(check(),/Stop-go.*SG.*notice retired/);
  car.penalty="";
  assert.match(check(),/notice retired/);
  state.live=false;
  assert.equal(check(),"");
  state.live=true;
  car.events.retired=false;
  assert.equal(check(),"");
  chooseSide(state,"D",null);
}
"""
    )


def test_wheel_diagram_updates_only_what_changes():
    _run_page_script(
        _DRIVER_DOM
        + _WHEEL_CLOCK
        + r"""
drawTyres();
const html = $("wheels").innerHTML;
assert.equal((html.match(/<g class="tyre" id="tyre-[FR][LR]" role="img"/g) || []).length, 4);
// Beside the tyres is the screen of their grip, and no reading is round them any more.
assert.equal((html.match(/<div class="screen trend-screen" id="grip-screen">/g) || []).length, 1);
assert.doesNotMatch(html, /class="corner"|id="(air|mean|heat)-/);
assert.deepEqual(TYRE_EVENTS, ["lock", "spin", "slide"]);
assert.doesNotMatch(html, /<stop|sign-/);  // nothing is lit yet

fl.active = ["lock"]; rr.active = ["spin", "slide"];
drawTyres();
for (const corner of ["FL","FR","RL","RR"]) {
  for (const kind of ["lock","spin","slide"]) {
    const id = kind + "-" + corner;
    assert.equal(lit(id), ["lock-FL","spin-RR","slide-RR"].includes(id));
  }
}
assert.equal(reading("grip-FL"), "FL · me_lock");
assert.equal(reading("grip-RR"), "RR · me_spin · me_slide");
const writes = () => Array.from(nodes, ([id, node]) => [id, node.writes]);
const steady = writes();
advance(250);
drawTyres();
assert.deepEqual(writes(), steady);
// The air of now moves all the time, and nothing of the tyres is written again for it.
fl.temp_c++; rr.temp_c--;
drawTyres();
assert.deepEqual(writes(), steady);

fl.active = []; rr.active = ["spin"];
drawTyres();
assert.ok(!lit("lock-FL") && lit("spin-RR") && !lit("slide-RR"));
assert.equal($("lights-FL").innerHTML, "");
assert.equal($("wheels").writes, 1);
"""
    )


def test_under_the_air_of_the_tyres_is_which_end_and_which_side_run_warmer():
    _run_page_script(
        _DRIVER_DOM
        + _WHEEL_CLOCK
        + r"""
T = {lang:"es",me_front:"Delante {change}",me_rear:"Detrás {change}",me_left:"Izquierda {change}",
     me_right:"Derecha {change}"};
const show = (laps, ...tyres) => {
  state.me.tyre_laps = laps;
  state.me.tyres = tyres.map(([temp_c,mean_c],i) => ({corner:WHEEL_CORNERS[i],temp_c,mean_c,active:[]}));
  drawTyres();
};
// Before a whole lap the balance is that of the readings of now.
show(null,[66],[64],[61],[60]);
assert.equal(reading("tyre-balance"),"Delante +5° · Izquierda +2°");
// With whole laps it is that of their means, which stay still along the lap, and the sign says so.
show(1,[70,68.4],[70,68.4],[60,58.4],[60,58.4]);
assert.equal(reading("tyre-balance"),"Ø Delante +10°");  // both sides alike
show(3,[80,78.4],[75,79.1],[84,83.5],[85,86.6]);
assert.equal(reading("tyre-balance"),"Ø Detrás +6° · Derecha +2°");
// Without one of them there is no balance, and no figure is made up.
show(3,[80,78.4],[75,79.1],[84,83.5]);
assert.equal(reading("tyre-balance"),"");
// Less than half a degree is no difference to tell.
show(3,[80,70.4],[80,70],[80,70],[80,70]);
assert.equal(reading("tyre-balance"),"");
"""
    )


def test_a_tyre_starts_again_with_another_car_or_session_and_after_a_lost_signal():
    _run_page_script(
        _DRIVER_DOM
        + _WHEEL_CLOCK
        + """
const level = () => $("level-FL").style.transform;
const show = grip => { fl.grip_pct = grip; drawTyres(); };
show(80);
show(20);
assert.equal(level(), "scaleY(0.5)");  // Along a stint it follows the grip in two readings.
for (const change of [
  () => driver.plid++, () => driver.name = "Sam", () => driver.lap--,
  () => driver.pit = true, () => driver.pit = false, () => driver.stops++,
  () => state.session.track = "SO4", () => state.session.mode = "practice",
  () => state.session.epoch = 12, () => state.session.epoch++,
  () => advance(LOST_MS),
]) {
  show(80);
  change();
  show(20);
  assert.equal(level(), "scaleY(0.2)", String(change));
}
fl.active = ["lock"]; rr.active = ["spin"];
drawTyres();
state.me.tyres = [rr];
drawTyres();
assert.equal(reading("grip-FL"), "FL · me_no_grip");
assert.ok(!lit("lock-FL") && lit("spin-RR"));
state.me.tyres.push(fl);
drawTyres();
assert.ok(lit("lock-FL"));
drawHeader(state, true);
assert.ok(!lit("lock-FL") && !lit("spin-RR"));
show(80);
assert.equal(level(), "scaleY(0.8)");
assert.ok(lit("lock-FL"));
drawDriver({...state, me:null});
assert.ok(!lit("lock-FL") && !lit("spin-RR"));
"""
    )
