"""The server of the observer page: what it gives out, and nothing else.

Every server of these tests listens on 127.0.0.1 and on a port the
system picks: nothing here opens a port to the network.
"""

from __future__ import annotations

import http.client
import json
import re
import socket
from collections.abc import Iterator

import pytest

from lfs_telemetry.app import observer_server
from lfs_telemetry.app.observer_page import PAGE
from lfs_telemetry.app.observer_server import ObserverServer, lan_addresses
from lfs_telemetry.app_paths import data_dir
from lfs_telemetry.telemetry.observer_feed import observer_state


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


def test_only_the_bundled_display_font_is_available(server):
    status, headers, body = ask(server, "/Oxanium.ttf")
    assert status == 200 and headers["content-type"] == "font/ttf"
    assert body == (data_dir() / "fonts" / "Oxanium.ttf").read_bytes()
    assert ask(server, "/fonts/Oxanium.ttf")[0] == 404


def test_before_the_first_snapshot_it_serves_an_empty_track(server):
    status, headers, body = ask(server, "/state.json")
    assert status == 200 and headers["content-type"] == "application/json; charset=utf-8"
    assert json.loads(body) == observer_state({})
    assert json.loads(ask(server, "/track.json")[2]) == {}
    assert json.loads(ask(server, "/strings.json")[2]) == {}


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
    assert re.findall(r"""url\(\s*['"]?([^'")\s]+)""", PAGE, re.IGNORECASE) == ["/Oxanium.ttf"]
    assert "<link" not in PAGE.lower() and "<iframe" not in PAGE.lower()
    # It asks its own server only, by relative paths.
    assert set(re.findall(r'json\("([^"]+)"\)', PAGE)) == {
        "state.json",
        "track.json",
        "strings.json",
    }
    assert "eval(" not in PAGE and "document.write" not in PAGE


def test_every_text_from_the_game_is_escaped_before_it_becomes_html():
    # The names of the drivers are the only text of the game on the page.
    # Wherever one is put into HTML it goes through esc(); elsewhere it is
    # set as text (textContent), which the browser never reads as HTML.
    uses = re.findall(r"[^\n]*\b(?:r|car|c)\.name\b[^\n]*", PAGE)
    assert uses, "the page shows the names"
    for line in uses:
        # The car next to the driver is handed to fact(), which escapes all it is given.
        assert "esc(" in line or ("car.name" in line and "fact(" in PAGE), line
    for piece in (
        "${esc(label)}",
        '${esc(value || "—")}',
        "${esc(o.more)}",
        '${esc(o.sub ?? "")}',
        "${esc(o.note)}",
    ):
        assert piece in PAGE  # fact()
    assert "name: esc(r.name)" in PAGE  # the cell of the board
    assert '<div class="me-name">${esc(r.name)}</div>' in PAGE  # the driver card
    # The names of a yellow flag and of the fastest lap are set as text.
    for element in ("flag", "fast"):
        assert f"{element}.innerHTML" not in PAGE and f'$("{element}").innerHTML' not in PAGE
    # No template writes a value of the state straight into the document.
    for template in re.findall(r"\$\{([^{}]*)\}", PAGE):
        if re.search(r"\b(state|r|c|car|me)\.", template) and "esc(" not in template:
            assert re.fullmatch(r"\s*r\.me \? \"me\" : \"\"\s*", template), template


def test_the_page_has_a_text_for_everything_it_says():
    pytest.importorskip("PySide6")
    from lfs_telemetry.studio.widgets.observer_tab import page_strings

    strings = set(page_strings())
    said = set(re.findall(r'(?:say|rival)\("(\w+)"', PAGE))
    said |= set(re.findall(r'\["\w*", "(\w+)"', PAGE))  # columns, tags and legend
    said |= {"mode_race", "mode_qualifying", "mode_practice", "lang"}  # say("mode_" + ...)
    said |= {"lap_down", "laps_down"}  # one of the two, by the number
    said.discard("mode_")
    assert said - strings == set(), "the page says a text nobody gives it"
    assert strings - said == set(), "a text is given that the page never says"


def test_the_page_asks_for_the_picture_four_times_a_second():
    assert "setInterval(tick, 250)" in PAGE
    assert len(re.findall(r"setInterval\(", PAGE)) == 1
    # One question at a time, and an answer that does not come is given up
    # on: after that long the page says there is no signal.
    assert "if (asking) return;" in PAGE and "finally { asking = false; }" in PAGE
    assert "setTimeout(() => stop.abort(), LOST_MS)" in PAGE and "signal: stop.signal" in PAGE
    assert "const LOST_MS = 4000;" in PAGE
    assert "drawHeader(last, Date.now() - lastSeen > LOST_MS)" in PAGE
    assert (
        'if (last) drawHeader(last, true); else { $("state").textContent = say("no_signal")' in PAGE
    )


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


def test_the_page_draws_every_figure_of_the_picture():
    """What the picture carries for a car, a sector or the driver is read by the page."""
    state = _picture()
    me = state["me"]
    assert me["ahead"] is not None and me["behind"] is not None
    for key in me:
        assert re.search(rf"\bme\.{key}\b", PAGE), f"me.{key}"
    for key in me["ahead"]:
        assert re.search(rf"\bcar\.{key}\b", PAGE), f"the car next to the driver: {key}"
    for key in state["rows"][0]:
        assert re.search(rf"\b[rc]\.{key}\b", PAGE), f"a row: {key}"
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


def test_the_driver_panel_shows_how_the_car_is_driven_and_where_it_stands():
    for said in (
        'gauge(say("me_gear"), me.gear)',
        'gauge(say("me_speed"), whole(me.speed_kmh), "km/h", 3)',
        'gauge(say("me_revs"), whole(me.rpm), "rpm", 5)',
        'pedal(say("me_throttle"), "throttle", me.throttle_pct)',
        'pedal(say("me_brake"), "brake", me.brake_pct)',
        'rival("me_ahead", me.ahead, true)',  # a gap that closes in front: good news
        'rival("me_behind", me.behind, false)',  # behind: bad news
        'say("me_trend", {change: signed(change)})',
        'fact(say("me_delta"), lapClock(me.lap_ms)',
        'signed(delta, 3, "+") + " s", moreCls: tone(delta, true, 3)',
        'esc(say("me_sectors"))',
    ):
        assert said in PAGE, said
    # A pedal is a bar whose width is a number made here, between 0 and 100.
    assert "Math.max(0, Math.min(100, Math.round(Number(percent) || 0)))" in PAGE
    assert ".bar .throttle { background: var(--good); }" in PAGE
    assert ".bar .brake { background: var(--bad); }" in PAGE
    # Numbers keep their width as they change.
    assert PAGE.count("font-variant-numeric: tabular-nums") >= 6
