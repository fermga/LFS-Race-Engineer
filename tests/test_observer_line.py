"""The dial of the theoretical line on the Engineer tab: its figures, its lamp and its movement.

That road, line, sectors, finish and pits are drawn where the overlay does is in
``tests/studio/test_theoretical_line.py``.
"""

from __future__ import annotations

import json
import math

import pytest

from lfs_telemetry import signs
from lfs_telemetry.telemetry.map_markers import map_splits
from lfs_telemetry.telemetry.observer_feed import track_outline
from lfs_telemetry.telemetry.track.loader import cached_theoretical_line
from tests.test_observer_server import _DRIVER_DOM, _run_page_script

#: A canvas that says what is painted: the car, the lamp and the ground under them.
_DIAL = r"""
const cars = [], lamps = [], fills = [];
let frames = 0;
const g = new Proxy({
  clearRect() { frames++; cars.length = lamps.length = fills.length = 0; },
  fill() { fills.push(this.fillStyle); }, createLinearGradient: () => ({addColorStop() {}}),
},{get:(obj,key) => obj[key] ?? (() => {})});
$("line-dial").getContext = () => g;
paintCar = (_,radius,colour) => cars.push([radius,colour]);
lightDialLamp = (_,onRight,colour,share,strength) =>
  lamps.push([onRight ? "right" : "left",colour,share,strength]);
let now = 1000, waiting = null;
const performance = {now:() => now};
const requestAnimationFrame = fn => { waiting = fn; return 1; };
const cancelAnimationFrame = () => { waiting = null; };
const play = ms => { now += ms; const fn = waiting; waiting = null; fn?.(now); };
T = {lang:"en",line_none:"No line",line_no_place:"No place"};
workspace = {dataset:{view:"driver"}};
const text = id => $("line-"+id).textContent;
"""


@pytest.fixture(scope="module")
def road() -> str:
    """The outline of Blackwood and three cars on its back straight: on the line and beside it."""
    here, there = cached_theoretical_line("BL1")[[40, 41]]
    ahead_x, ahead_y = (there - here) / math.dist(here, there)
    cars = {
        name: {
            "x": round(here[0] + ahead_y * right_m, 2),
            "y": round(here[1] - ahead_x * right_m, 2),
            "heading_rad": round(math.atan2(-ahead_x, ahead_y), 4),
        }
        for name, right_m in {"onLine": 0.0, "right": 1.5, "left": -4.9}.items()
    }
    return (
        f"const outline = {json.dumps(track_outline('BL1', line=True))},"
        f" cars_at = {json.dumps(cars)};"
        """
const rows = [{name:"Other",pos:1,plid:9},{name:"Local",pos:2,plid:3,me:true,...cars_at.onLine}];
const state = {live:true,session:{track:"BL1",mode:"race"},rows,
  me:{row:1,line:{lap:61,last:58},radar:{range_m:30,bands_m:[2,5,12],cars:[],lamps:[false,false]}}};
const put = place => { Object.assign(rows[1],cars_at[place]); drawLineDial(state); };
"""
    )


def test_the_figures_the_lamp_and_the_car_are_those_of_the_overlay(road):
    _run_page_script(
        _DRIVER_DOM
        + _DIAL
        + road
        + r"""
track = outline;
put("onLine");
assert.deepEqual([text("lap"),text("last"),text("note")],["61%","58%",""]);
// The figure has the colour of the line while it is under the car.
assert.equal($("line-lap").className,"known under");
assert.deepEqual(lamps,[]);
assert.ok(fills.includes("#5d5f69") && fills.includes(LINE.colour));
assert.deepEqual(cars,[[CAR.radius,MAP_COLORS.own]]);  // the same arrow as everywhere
// 1.5 m to its right the line is on the left of the car, and out by 0.6 m.
put("right");
assert.equal($("line-lap").className,"known");
let [[side,tint,share,strength]] = lamps;
assert.deepEqual([side,tint,strength],["left",LINE.colour,1]);
assert.ok(Math.abs(share-(.3+.6/4)) < .01);
// Far on the other side the whole lamp is lit.
put("left");
assert.deepEqual([lamps[0][0],lamps[0][2]],["right",1]);
// In the pit lane it is not a mistake.
rows[1].pit = true;
put("left");
assert.deepEqual(lamps,[]);
rows[1].pit = false;
"""
        + f"assert.equal(LINE.lit_m,{signs.ROAD_DIAL.lit_m});"
    )


def test_what_is_missing_is_said_on_the_glass_and_nothing_is_made_up(road):
    _run_page_script(
        _DRIVER_DOM
        + _DIAL
        + road
        + r"""
// The outline is still on its way: nothing is said yet.
track = null;
put("onLine");
assert.deepEqual([text("lap"),text("last"),text("note"),cars.length],["","","",0]);
// An open area has no line, and neither has a road without edges.
for (const without of [{...outline,line:undefined},{...outline,edges:undefined},{...outline,closed:false}]) {
  track = without;
  put("onLine");
  assert.deepEqual([text("lap"),text("note"),cars.length],["","No line",0]);
}
track = outline;
for (const lost of [{x:null},{heading_rad:null}]) {
  Object.assign(rows[1],cars_at.onLine,lost);
  drawLineDial(state);
  assert.deepEqual([text("lap"),text("last"),text("note")],["","","No place"]);
}
// The first metres of a lap, and a driver whose last lap was not seen.
state.me.line = {lap:null,last:null};
put("onLine");
assert.deepEqual([text("lap"),text("last"),$("line-lap").className],["—","",""]);
delete state.me.line;
put("onLine");
assert.equal(text("lap"),"—");
state.me.line = {lap:0,last:0};
put("onLine");
assert.deepEqual([text("lap"),text("last")],["0%","0%"]);
// Turkish writes the sign before the figure.
T.lang = "tr";
put("onLine");
assert.equal(text("lap"),"%0");
"""
    )


def test_the_finish_the_sectors_and_the_pits_are_painted_when_they_are_in_sight(road):
    """The car does not go into nothing when it enters the pits."""
    outline = track_outline("BL1", line=True)
    splits = [[round(s.x, 2), round(s.y, 2), 1, 0] for s in map_splits("BL1", [94, 254])]
    _run_page_script(
        _DRIVER_DOM
        + _DIAL
        + road
        + f"const splits = {json.dumps(splits)}, lane = {json.dumps(outline['pit_paths'][0])};"
        + r"""
track = outline;
// A car at a point of a path, looking along it.
const along = (path,n) => {
  const [[x,y],[ax,ay]] = [path[n],path[n+1]];
  Object.assign(rows[1],{x,y,heading_rad:Math.atan2(x-ax,ay-y)});
  drawLineDial(state);
  return colour => fills.filter(fill => fill === colour).length;
};
const pit = "#42444d", ink = "#121216";
let painted = along(outline.xy,200);
assert.deepEqual([LINE.sector_colour,LINE.finish_colour,pit].map(painted),[0,0,0]);
const plain = painted(ink);
// Just before the finish: white, with its dark squares.
painted = along(outline.xy,outline.xy.length-4);
assert.deepEqual([painted(LINE.finish_colour),painted(ink)-plain],[1,LINE.squares]);
// A sector is painted from the moment the page knows where it ends.
const [x,y] = splits[0], before = outline.xy.findIndex(point => point[0] === x && point[1] === y)-3;
assert.equal(along(outline.xy,before)(LINE.sector_colour),0);
state.session.split_lines = splits;
assert.equal(along(outline.xy,before)(LINE.sector_colour),1);
// In the pits there is ground under the car, and no lamp tells it off.
rows[1].pit = true;
painted = along(lane,lane.length >> 1);
assert.ok(painted(pit) > 0 && !lamps.length && cars.length);
"""
    )


def test_it_moves_with_the_observed_car_and_never_goes(road):
    _run_page_script(
        _DRIVER_DOM
        + _DIAL
        + road
        + r"""
track = outline;
mapHidden = () => true;
const poll = next => { takeReading(next); drawDriver(next); syncBeat(); };
poll(state);
assert.deepEqual([frames,waiting],[1,null]);  // a car that stands needs one picture
// The next place is confirmed: the road goes there in steps, and stops.
const moved = {...rows[1],x:rows[1].x+3,y:rows[1].y+2};
now += 100;
poll({...state,rows:[rows[0],moved]});
assert.ok(waiting);
for (let i=0; i<40 && waiting; i++) play(1000/60);
assert.ok(!waiting && frames > 6 && frames < 10,String(frames));
// Without a signal, or without a driver, the instrument stays with nothing on its glass.
for (const gone of [{...state,live:false},{...state,me:null}]) {
  drawDriver(state);
  assert.equal(cars.length,1);
  drawDriver(gone);
  assert.deepEqual([cars.length,fills.includes(LINE.colour),text("lap"),text("note")],[0,false,"",""]);
  const empty = frames;
  drawDriver(gone);
  assert.equal(frames,empty);
}
"""
    )
