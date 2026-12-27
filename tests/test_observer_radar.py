"""The cars round the observed one on the Engineer tab: the radar and the list along the track."""

import json
import re

import pytest

from lfs_telemetry.app.observer_page import PAGE
from lfs_telemetry.signs import RADAR_REACH
from lfs_telemetry.telemetry.map_markers import MAP_ARROW_HEX, MAP_PODIUM_HEX, map_roles
from lfs_telemetry.telemetry.observer_feed import observer_state
from tests.test_observer_server import _DRIVER_DOM, _run_page_script


def test_the_rings_have_the_colours_and_the_scale_of_the_overlay():
    pytest.importorskip("PySide6")
    from lfs_telemetry.studio import theme

    colours = [getattr(theme, f"PROXIMITY_{key}").name() for key in ("RED", "YELLOW", "WHITE")]
    _run_page_script(
        'const assert=require("node:assert/strict");'
        f"assert.deepEqual(radarColours,{json.dumps(colours)});"
    )
    assert f"const scale = {RADAR_REACH}/reach" in PAGE


def test_every_arrangement_of_the_panel_has_a_place_for_each_part():
    grids = re.findall(r"#car-details \{[^}]*grid-template-areas:\s*((?:\"[^\"]*\"\s*)+);", PAGE)
    assert len(grids) == 4
    parts = {"driver", "deltas", "times", "inputs", "wheels", "fuel"}
    parts |= {"traffic", "circle", "radar", "line", "pace", "air", "tracked"}
    for areas in grids:
        rows = [row.split() for row in re.findall(r'"([^"]*)"', areas)]
        cells = [(y, x, name) for y, row in enumerate(rows) for x, name in enumerate(row)]
        assert {name for *_, name in cells} == parts
        assert len({len(row) for row in rows}) == 1, areas
        # A browser drops the whole arrangement if one part is not a rectangle.
        for part in {name for *_, name in cells}:
            ys, xs = zip(*((y, x) for y, x, name in cells if name == part), strict=True)
            size = (max(ys) - min(ys) + 1) * (max(xs) - min(xs) + 1)
            assert size == len(ys), (part, areas)


def test_a_long_name_never_covers_the_figures_beside_it():
    rule = re.search(r":is\(([^)]*)\) \.tracked-name \{([^}]*)\}", PAGE)
    assert set(rule[1].split(",")) == {".card-driver", "#traffic-rows", ".race-gaps"}
    for style in ("min-width: 0", "overflow: hidden", "text-overflow: ellipsis"):
        assert style in rule[2]


#: A canvas that says which cars and lamps are painted on the dial, and where.
_DIAL = r"""
const cars = [], lamps = [];
let at = [0,0], turn = 0, frames = 0;
const g = new Proxy({
  clearRect() { frames++; cars.length = lamps.length = 0; },
  save() { at = [0,0]; turn = 0; }, restore() { at = [0,0]; turn = 0; },
  translate(...to) { at = to; }, rotate(angle) { turn = angle; },
  createLinearGradient: () => ({addColorStop() {}}),
},{get:(obj,key) => obj[key] ?? (() => {})});
$("radar-dial").getContext = () => g;
paintCar = (_,radius,colour,{lapped = false} = {}) => cars.push({at,turn,colour,lapped,radius});
lightDialLamp = (_,onRight,colour,...how) => lamps.push([onRight ? "right" : "left",colour,...how]);
workspace = {dataset:{view:"driver"}};
const rows = [{name:"Local",pos:3,plid:3,me:true},{name:"Leader",pos:1,plid:9,arrow:"ahead"},
  {name:"Fourth",pos:4,plid:5,arrow:"behind"},
  {name:"Lapped",pos:12,plid:7,arrow:"lap_behind",laps_down:1}];
// Each car: right, ahead, heading and its row.
const sample = {range_m:10,bands_m:[2,5,12],cars:[[-2,4,30,1],[2,-1,-12,3]],
  lamps:[false,true],ahead:null,behind:[32,2]};
const state = {live:true,session:{track:"SO4",mode:"race"},rows,me:{row:0,radar:sample}};
const colours = () => cars.map(car => car.colour);
"""


def test_the_dial_shows_the_cars_and_the_lamps_of_the_observed_one():
    _run_page_script(
        _DRIVER_DOM
        + _DIAL
        + r"""
T = {lang:"en"};
drawDriver(state);
assert.equal($("radar-range").textContent,"10 m");
// Ahead is up, and a heading to the left turns the car to the left.
const [leader,lapped,own] = cars, scale = __REACH__/sample.range_m;
assert.equal(cars.length,3);
for (const [car,x,y,heading] of [[leader,-2,4,30],[lapped,2,-1,-12]]) {
  assert.ok(Math.hypot(car.at[0]-x*scale,car.at[1]+y*scale) < 1e-9);
  assert.ok(Math.abs(car.turn+heading*Math.PI/180) < 1e-9);
}
assert.deepEqual([own.at,own.turn],[[0,0],0]);
// One arrow for everybody, hollow for who is a lap down.
assert.deepEqual(cars.map(car => [car.radius,car.lapped]),[[CAR.radius,false],[CAR.radius,true],[CAR.radius,false]]);
// The lamp of a side is red, like the ring the car has entered.
assert.deepEqual(lamps,[["right",radarColours[0]]]);
sample.lamps = [true,true];
drawDriver(state);
assert.deepEqual(lamps.map(lamp => lamp[0]),["left","right"]);
sample.lamps = [false,false];
drawDriver(state);
assert.deepEqual(lamps,[]);
// A raced car beyond the glass has its distance on it.
const beyond = side => $("radar-"+side).innerHTML;
assert.equal(beyond("ahead"),"");
assert.equal(beyond("behind"),`<i style="color:${MAP_COLORS.behind}">▼</i> 32 m`);
sample.behind = null;
sample.ahead = [1234,1];
drawDriver(state);
assert.equal(beyond("ahead"),`<i style="color:${MAP_COLORS.gold}">▲</i> 1.2 km`);
assert.equal(beyond("behind"),"");
""".replace("__REACH__", str(RADAR_REACH))
    )


def test_a_car_of_the_dial_has_the_colour_it_has_on_the_map_wherever_it_is():
    _run_page_script(
        _DRIVER_DOM
        + _DIAL
        + r"""
const put = () => { drawRadar(sample,state); return colours(); };
// The podium has its colours, as on the map. Closeness is told by the rings and the lamps.
const map = [rows[1],rows[3],rows[0]].map(row => markColour(markOf(state,row)));
assert.deepEqual(map,[MAP_COLORS.gold,MAP_COLORS.lap_behind,MAP_COLORS.own]);
for (const [x,y] of [[-2,4],[-1,1],[0,9]]) {
  Object.assign(sample.cars[0],{0:x,1:y});
  assert.deepEqual(put(),map);
}
// Whoever is followed in this browser has the colour of the letter, at once.
const before = frames;
slots.B = driverRef(state,rows[1]);
assert.deepEqual([put()[0],frames],[slotColours.B,before+1]);
slots.B = null;
// Without a race there are no places, and a car that is not in the table is one more.
state.session.mode = "practice";
assert.deepEqual(put(),[MAP_COLORS.ahead,MAP_COLORS.lap_behind,MAP_COLORS.own]);
sample.cars[0][3] = null;
assert.equal(put()[0],MAP_COLORS.unknown);
"""
    )


@pytest.mark.parametrize("mode", ["race", "qualifying", "practice"])
def test_every_car_has_the_colour_it_has_on_the_overlay_of_the_driver(mode):
    colours = MAP_ARROW_HEX | MAP_PODIUM_HEX
    standings = [
        {"plid": 20 - pos, "pos": pos, "name": f"P{pos}", "view": pos == 6, "laps_vs_view": laps}
        for pos, laps in enumerate((1, 1, 1, 1, 0, 0, 0, -1), 1)
    ]
    snap = {"session_mode": mode, "standings": standings}
    roles = map_roles(snap)
    state = observer_state(snap)
    expected = [colours[roles[row["plid"]]] for row in state["rows"]]
    assert len(set(expected)) == (len(standings) if mode == "race" else 2)
    _run_page_script(
        _DRIVER_DOM
        + f"const state = {json.dumps(state)};"
        + f"assert.deepEqual(state.rows.map(row => markColour(markOf(state,row))),{json.dumps(expected)});"
    )


def test_the_dial_follows_only_the_observed_car_and_is_not_painted_again_for_nothing():
    _run_page_script(
        _DRIVER_DOM
        + _DIAL
        + r"""
drawDriver(state);
followed = driverRef(state,rows[2]);
drawDriver(JSON.parse(JSON.stringify(state)));
assert.equal(frames,1);
sample.bands_m[0] = 3;
drawDriver(state);
assert.equal(frames,2);
// Without a sample the instrument stays, with nothing on its glass.
for (const missing of [{...state,live:false},{...state,me:null},{...state,me:{row:0}}]) {
  drawDriver(missing);
  assert.deepEqual([cars.length,lamps.length,$("radar-range").textContent],[0,0,""]);
  assert.equal($("radar-behind").innerHTML,"");
  const empty = frames;
  drawDriver(missing);
  assert.equal(frames,empty);
  drawDriver(state);
  assert.equal(cars.length,3);
}
workspace.dataset.view = "overview";
drawDriver(state);
assert.equal(cars.length,0);
"""
    )


def test_the_traffic_block_keeps_the_observed_driver_in_the_middle():
    """The list of the overlay: three places on each side, the nearest next to the driver."""
    markup = PAGE.split("<script>", 1)[0]
    assert markup.count('id="engineer-traffic"') == 1
    assert '<ol id="traffic-rows" aria-labelledby="h-traffic"></ol>' in markup
    _run_page_script(
        _DRIVER_DOM
        + r"""
T = {me_ahead:"Ahead",me_behind:"Behind",traffic_pits:"In the pits",traffic_partial:"Partial"};
const list = $("traffic-rows"), note = $("traffic-note");
const rows = [..."ABCDE"].map((name,i) => ({plid:i+1,pos:i+1,name:name+"<"}));
const traffic = {ahead:[[0,22],[3,140]],behind:[[1,-9]],note:""};
const state = {live:true,session:{mode:"race"},rows,me:{row:2,traffic}};
const read = () => list.innerHTML.split("</li>").slice(0,-1)
  .map(row => row.replace(/<[^>]+>/g," ").replace(/\s+/g," ").trim());
drawTraffic(state);
assert.deepEqual(read(),["","140 m D&lt; P4","22 m A&lt; P1","C&lt; P3","9 m B&lt; P2","",""]);
assert.equal(list.innerHTML.split("</li>").findIndex(row => row.includes('class="own"')),3);
// The hint has the whole name, which may not fit in the row.
assert.deepEqual(Array.from(list.innerHTML.matchAll(/ title="([^"]*)"/g),m => m[1]),
  ["Ahead · D&lt;","Ahead · A&lt;","C&lt;","Behind · B&lt;"]);
assert.equal(note.textContent,"");
const writes = list.writes;
drawTraffic(JSON.parse(JSON.stringify(state)));
assert.equal(list.writes,writes);
// A list that may lack somebody says so in its heading and keeps the rest.
drawTraffic({...state,me:{row:2,traffic:{...traffic,note:"partial"}}});
assert.equal(note.textContent,"Partial");
assert.equal(read().length,7);
// Places only mean something in a race.
drawTraffic({...state,session:{mode:"practice"}});
assert.equal(read()[2],"22 m A&lt;");
// With nobody to show, the reason takes their place and the driver stays.
drawTraffic({...state,me:{row:2,traffic:{ahead:[],behind:[],note:"pits"}}});
assert.deepEqual(read(),["In the pits","C&lt; P3"]);
assert.ok(list.innerHTML.startsWith('<li class="note">'));
assert.equal(note.textContent,"");
// Nothing stays from a signal that is gone, nor from a driver nobody observes any more.
for (const gone of [{...state,live:false},{...state,me:null},undefined]) {
  drawTraffic({...state,me:{row:2,traffic:{...traffic,note:"partial"}}});
  drawTraffic(gone);
  assert.equal(list.innerHTML+note.textContent,"");
}
"""
    )
