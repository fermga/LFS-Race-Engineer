"""The server of the observer page: what it gives out, and nothing else.

Every server of these tests listens on 127.0.0.1 and on a port the
system picks: nothing here opens a port to the network.
"""

from __future__ import annotations

import http.client
import json
import re
import shutil
import socket
import subprocess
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
        assert "esc(" in line, line
    for piece in (
        "${esc(label)}",
        '${esc(value || "—")}',
        "${esc(wheel.corner)}",
        "esc(car.name)",
    ):
        assert piece in PAGE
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


def _run_page_script(checks: str) -> None:
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is optional for testing the embedded page")
    script = PAGE.split("<script>", 1)[1].split("start();", 1)[0]
    subprocess.run([node, "-"], input=(script + checks).encode(), timeout=10, check=True)


def test_map_palette_matches_overlay_even_with_flags_pits_and_fastest_lap():
    assert "lg_fastest" not in PAGE and ".dot.fastest" not in PAGE
    assert "lg_blue" not in PAGE and "lg_yellow" not in PAGE
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
const palette = {
  own: "#20e020", ahead: "#e0e020", behind: "#ffa000", ai_ahead: "#20b0f0",
  ai_behind: "#3030f0", lap_ahead: "#ffffc0", lap_behind: "#d06000", unknown: "#f0f0f6"
};
const legend = {dataset:{}};
global.document = {getElementById: () => legend};
drawLegend({session:{mode:"race"},me:{row:3}});
const race = legend.innerHTML;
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
  assert.ok(chips(c).includes("blue") && chips(c).includes("yellow"));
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
"""
    )


def test_map_uses_equal_arrows_and_keeps_the_observed_driver_green_even_with_fastest_lap():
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
    assert.deepEqual(fills, ["#f0f0f6", "#f0f0f6", "#20e020"]);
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
const behind = {label: "Behind · P3", delta: [0.23, 0]};
assert.deepEqual(sectorComparisons(race, me), [ahead, behind]);
assert.deepEqual(sectorComparisons(race, first), [{label: "Behind · P2", delta:[0.2,-0.42]}]);
assert.deepEqual(sectorComparisons(race, third), [{label: "Ahead · P2", delta:[-0.23,0]}]);
const html = sectorTable(race,me);
assert.match(html, /Ahead · P1<\/th><td class="good">−0.200/);
assert.match(html, /Behind · P3<\/th><td class="bad">\+0.230<\/td><td class="">0.000/);
for (const change of [{lap:5},{sectors:null},{sectors:[{ms:31100}]}]) {
  const state = {...race, rows:[first, me, {...third, ...change}]};
  assert.deepEqual(sectorComparisons(state,me),[ahead,{label:behind.label,delta:null}]);
  assert.ok(!sectorTable(state,me).includes("+0.230"));
}
for (const change of [{finished:true},{pit:true},{pos:4}]) {
  const state = {...race, rows:[first, me, {...third, ...change}]};
  assert.deepEqual(sectorComparisons(state,me),[ahead]);
}
const line = {...race,rows:[{...first,lap:7},me,third]};
assert.deepEqual(sectorComparisons(line,me),[{label:ahead.label,delta:null},behind]);
assert.deepEqual(sectorComparisons(race,{...me,pit:true}),[]);
assert.deepEqual(sectorComparisons(race,{...me,finished:true}),[]);
assert.deepEqual(sectorComparisons({...race,live:false},me),[]);
assert.equal(sectorTable({...race,session:{sectors:0}},me),"");
"""
    )


def test_timed_modes_compare_real_reference_laps_without_race_intervals():
    _run_page_script(
        """
const assert = require("node:assert/strict");
T = {me_previous_best:"Previous best", me_best_laps:"Best laps",me_lap_gap:"Gap (s)"};
const first = {pos:1,lap:11,name:"A<1",best_ms:60100,sectors:[{ms:32000},{ms:32000}]};
const driver = {pos:2,lap:4,best_ms:60200,sectors:[{ms:30200},{ms:30000}]};
const third = {pos:3,lap:9,name:"Next",best_ms:60540};
const me = {row:1,previous_best_sectors_ms:[30400,29980],qualifying_ref_sectors_ms:[30000,30100]};
const state = {live:true,session:{mode:"practice",sectors:2},me,rows:[first,driver,third]};
const own = {label:"Previous best",delta:[-0.2,0.02]};
assert.deepEqual(sectorComparisons(state,driver),[own]);
const times = rivalPanel(state,driver,me);
for (const part of ["Best laps","A&lt;1","1:00.100","+0.100","Next","1:00.540","−0.340"]) {
  assert.ok(times.includes(part), part);
}
assert.ok(!times.includes("trend"));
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
json = async path => {
  if (path === "state.json") return {session:{track:name}};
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
json = async path => {
  if (path === "state.json") { states++; return {session:{track:name}}; }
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


def test_the_driver_panel_prioritises_pace_wheels_rivals_and_strategy():
    for key in ("me_performance", "me_tyres", "me_rivals", "me_strategy", "me_gear", "me_speed"):
        assert f'say("{key}")' in PAGE
    assert not re.search(r"me\.(rpm|throttle_pct|brake_pct)", PAGE)
    assert PAGE.count("font-variant-numeric: tabular-nums") >= 6
    _run_page_script(
        """
const assert = require("node:assert/strict");
const panel = {classList: {toggle() {}}};
const document = {getElementById: () => panel, querySelector: () => panel};
T = {lang: "es", me_fuel_margin: "Meta ≈ {margin} v", me_gap_leader: "Al líder {gap}"};
const car = {pos: 2, name: "R<1", lap: 5, gap_s: 2.4, trend_s: -0.5};
const me = {row: 0, speed_kmh: 173.2, gear: "4", delta_ms: -182, pace_3_ms: 71123,
            ahead: car, behind: {...car, pos: 4}, fuel_pct: 12.5, fuel_laps: 5.0,
            fuel_burn_pct_per_lap: 2.5, fuel_margin_laps: -0.2,
            tyres: [{corner: "FL", temp_c: 93, delta_c: -2, lock: 0, spin: null, slide: 2}]};
const state = {live: true, session: {mode: "race"}, rows: [{name:"<Me>", pos: 3}], me};
drawDriver(state);
for (const text of ["&lt;Me&gt;", "R&lt;1", "173 ", ">4</div>", "1:11.123", "−0.182 s",
                    'class="air">93', 'class="down">−2', 'class="zero">0', 'class="missing">—',
                    'class="slide">2', 'class="trend good">−0.5', 'class="trend bad">−0.5',
                    "2,50 %", "Meta ≈ −0,2 v · −0,50 %"]) {
  assert.ok(panel.innerHTML.includes(text), text);
}
assert.ok(!panel.innerHTML.includes("<Me>"));
assert.ok(!strategy(me, false).includes("Meta"));
assert.ok(!strategy({...me, fuel_margin_laps:null}, true).includes("Meta"));
assert.ok(strategy({...me, fuel_burn_pct_per_lap:null}, true).includes("Meta ≈ −0,2 v</div>"));
drawDriver({...state, me:{row:0}});
assert.doesNotMatch(panel.innerHTML, /NaN|undefined|<Me>|Meta|[0-9] %/);
"""
    )
