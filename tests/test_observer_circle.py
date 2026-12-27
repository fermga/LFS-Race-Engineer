"""Every car round the lap on the engineer's page: the race circle."""

from __future__ import annotations

import json
import re

from lfs_telemetry.app.observer_page import PAGE
from lfs_telemetry.signs import CIRCLE
from tests.test_observer_server import _DRIVER_DOM, _run_page_script

#: A canvas that says which cars and lines are painted on the instrument, and where.
_DIAL = r"""
const cars = [], strokes = [];
let at = [0,0], turn = 0, frames = 0, path = [];
const g = new Proxy({
  clearRect() { frames++; cars.length = strokes.length = 0; },
  save() { at = [0,0]; turn = 0; }, restore() { at = [0,0]; turn = 0; },
  translate(...to) { at = to; }, rotate(angle) { turn += angle; },
  beginPath() { path = []; }, moveTo(...to) { path.push(to); }, lineTo(...to) { path.push(to); },
  arc(x,y,radius) { path.push(["arc",radius]); },
  stroke() { strokes.push({path:[...path],colour:this.strokeStyle,width:this.lineWidth}); },
  createLinearGradient: () => ({addColorStop() {}}),
},{get:(obj,key) => obj[key] ?? (() => {})});
$("circle-dial").getContext = () => g;
paintCar = (_,radius,colour,{lapped = false} = {}) => cars.push({at,turn,colour,lapped,radius});
workspace = {dataset:{view:"driver"}};
T = {lang:"en",traffic_no_track:"No track table",traffic_no_position:"No position"};
const rows = [{name:"Local",pos:3,plid:3,me:true},{name:"Leader",pos:1,plid:9,arrow:"ahead"},
  {name:"Fourth",pos:4,plid:5,arrow:"behind"},
  {name:"Lapped",pos:12,plid:7,arrow:"lap_behind",laps_down:1}];
// Each car: its row, the share of the lap it has done and whether it is in the pits.
const circle = {cars:[[0,.5,false],[1,.25,false],[2,.75,true],[3,0,false]],splits:[.3,.7],note:""};
const state = {live:true,session:{track:"BL1",mode:"race"},rows,me:{row:0,circle}};
const near = (a,b) => Math.hypot(a[0]-b[0],a[1]-b[1]) < 1e-9;
const lines = colour => strokes.filter(stroke => stroke.colour === colour && stroke.path.length === 2);
"""


def _script(checks: str) -> None:
    _run_page_script(
        _DRIVER_DOM + _DIAL + checks.replace("__CIRCLE__", json.dumps(CIRCLE._asdict()))
    )


def test_the_circle_is_an_instrument_of_the_driver_view_with_a_name():
    panel = re.search(r'<div id="engineer-circle" class="block">.*?</div>\s*</div>', PAGE, re.S)
    assert panel is not None
    assert '<canvas id="circle-dial" width="392" height="392" role="img"' in panel[0]
    assert 'aria-labelledby="h-circle"' in panel[0] and '<span id="h-circle"></span>' in panel[0]
    assert "#engineer-circle { grid-area:circle;" in PAGE
    # It stands beside the list of the cars along the track.
    wide = re.search(r'"traffic circle circle radar line"', PAGE)
    assert wide is not None
    assert '$("h-circle").textContent = say("circle");' in PAGE


def test_the_finish_line_is_at_the_top_and_the_cars_go_round_clockwise():
    _script(
        r"""
const SIZES = __CIRCLE__;
assert.deepEqual(CIRCLE,SIZES);
drawCircle(state);
assert.equal(frames,1);
// The road is a ring, and the finish line crosses it at the top, wider than the marks of the sectors.
const road = strokes.find(stroke => stroke.path.length === 1 && stroke.path[0][1] === SIZES.road);
assert.equal(road.width,SIZES.road_width);
const half = SIZES.road_width/2+2;
const [finish] = lines("#f0f0f6");
assert.ok(near(finish.path[0],[0,-(SIZES.road-half-2)]) && near(finish.path[1],[0,-(SIZES.road+half+2)]));
// A sector that ends at three tenths of the lap is past the right of the circle, on the way down.
const marks = lines("#aaacb8");
assert.equal(marks.length,2);
for (const [mark,share] of [[marks[0],.3],[marks[1],.7]]) {
  const way = [Math.sin(2*Math.PI*share),-Math.cos(2*Math.PI*share)];
  assert.ok(near(mark.path[0],way.map(v => v*(SIZES.road-half))),String(share));
  assert.ok(near(mark.path[1],way.map(v => v*(SIZES.road+half))),String(share));
  assert.ok(mark.width < finish.width);
}
assert.ok(marks[0].path[0][0] > 0 && marks[0].path[0][1] > 0 && marks[1].path[0][0] < 0);
// The cars: a quarter of the lap is at the right, half of it at the foot.
const by = Object.fromEntries(cars.map(car => [car.colour,car]));
const leader = by[MAP_COLORS.gold], own = by[MAP_COLORS.own], lapped = by[MAP_COLORS.lap_behind];
assert.ok(near(leader.at,[SIZES.road,0]) && near(own.at,[0,SIZES.road]) && near(lapped.at,[0,-SIZES.road]));
// Each points the way it goes round: to the right at the top, down at the right.
assert.ok(Math.abs(lapped.turn-Math.PI/2) < 1e-9 && Math.abs(leader.turn-Math.PI) < 1e-9);
assert.ok(Math.abs(own.turn-3*Math.PI/2) < 1e-9);
// Who is in the pits is inside the road, smaller, where it would come back out.
const pits = by[MAP_COLORS.behind];
assert.ok(near(pits.at,[-SIZES.pit,0]));
assert.deepEqual([pits.radius,leader.radius,own.radius],[SIZES.car_pit,SIZES.car,SIZES.car_own]);
assert.ok(SIZES.pit < SIZES.road-SIZES.road_width/2 && SIZES.car_pit < SIZES.car && SIZES.car < SIZES.car_own);
// The pits are painted first and the observed car last, over them all. A lap down is hollow.
assert.deepEqual(cars.map(car => car.colour),[MAP_COLORS.behind,MAP_COLORS.gold,MAP_COLORS.lap_behind,MAP_COLORS.own]);
assert.deepEqual(cars.map(car => car.lapped),[false,false,true,false]);
assert.equal($("circle-none").textContent,"");
"""
    )


def test_a_car_of_the_circle_has_the_colour_it_has_on_the_map():
    _script(
        r"""
const place = ([row,share,pit]) => {
  const radius = pit ? CIRCLE.pit : CIRCLE.road;
  return [radius*Math.sin(2*Math.PI*share),-radius*Math.cos(2*Math.PI*share)];
};
// The colour of each car of the circle, in the order of the rows.
const colours = () => {
  drawCircle(state);
  return circle.cars.map(car => cars.find(painted => near(painted.at,place(car))).colour);
};
const map = rows.map(row => markColour(markOf(state,row)));
assert.deepEqual(map,[MAP_COLORS.own,MAP_COLORS.gold,MAP_COLORS.behind,MAP_COLORS.lap_behind]);
assert.deepEqual(colours(),map);
// Whoever is followed in this browser has the colour of the letter, at once.
const before = frames;
slots.B = driverRef(state,rows[1]);
assert.deepEqual([colours()[1],frames],[slotColours.B,before+1]);
slots.B = null;
// Without a race there are no places.
state.session.mode = "practice";
assert.deepEqual(colours(),[MAP_COLORS.own,MAP_COLORS.ahead,MAP_COLORS.behind,MAP_COLORS.lap_behind]);
"""
    )


def test_the_circle_is_painted_again_only_when_a_car_has_moved_in_it():
    _script(
        r"""
drawDriver(state);
assert.deepEqual([frames,cars.length],[1,4]);
drawDriver(JSON.parse(JSON.stringify(state)));
assert.equal(frames,1);
// Less than a thousandth of the lap is less than a pixel.
circle.cars[1][1] += .0002;
drawCircle(state);
assert.equal(frames,1);
circle.cars[1][1] += .002;
drawCircle(state);
assert.equal(frames,2);
// A car that goes into the pits changes its place in the picture.
circle.cars[1][2] = true;
drawCircle(state);
assert.equal(frames,3);
circle.splits.push(.9);
drawCircle(state);
assert.equal(frames,4);
"""
    )


def test_without_the_cars_the_instrument_stays_and_says_why():
    _script(
        r"""
drawCircle(state);
assert.equal(cars.length,4);
// Without a signal, or without the observed driver: the road and nobody on it.
for (const missing of [{...state,live:false},{...state,me:null},{...state,me:{row:0}},undefined]) {
  drawCircle(missing);
  assert.equal(cars.length,0);
  assert.equal(lines("#f0f0f6").length,1);
  assert.equal($("circle-none").textContent,"");
  const empty = frames;
  drawCircle(missing);
  assert.equal(frames,empty);
  drawCircle(state);
  assert.equal(cars.length,4);
}
// A track the application has no table of, or cars it has no place of: the glass says so.
for (const [note,text] of [["no_track","No track table"],["no_position","No position"]]) {
  drawCircle({...state,me:{row:0,circle:{cars:[],splits:[],note}}});
  assert.deepEqual([cars.length,$("circle-none").textContent],[0,text]);
}
// Some cars without a place leave the others where they are, and no text over them.
drawCircle({...state,me:{row:0,circle:{...circle,cars:circle.cars.slice(0,2),note:"partial"}}});
assert.deepEqual([cars.length,$("circle-none").textContent],[2,""]);
"""
    )
