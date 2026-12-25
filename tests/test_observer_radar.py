"""Verify the Engineer tab uses the overlay's dial without following other views."""

import json

import pytest

from lfs_telemetry.app.observer_page import PAGE
from tests.test_observer_server import _DRIVER_DOM, _run_page_script


def test_dial_shares_the_overlay_colour_ramp_and_car_dimensions():
    pytest.importorskip("PySide6")
    from lfs_telemetry.studio import theme
    from lfs_telemetry.telemetry.radar import CAR_LENGTH_M, CAR_RADIUS_M, CAR_WIDTH_M

    colours = [
        getattr(theme, f"PROXIMITY_{key}").name() for key in ("RED", "YELLOW", "WHITE", "FAR")
    ]
    size = [CAR_WIDTH_M, CAR_LENGTH_M, CAR_RADIUS_M]
    _run_page_script(
        'const assert=require("node:assert/strict");'
        f"assert.deepEqual(radarColours,{json.dumps(colours)});"
        f"assert.deepEqual(radarCarSize,{json.dumps(size)});"
    )


def test_dial_tracks_only_the_observed_car_and_suppresses_redundant_paints():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const offsets=[],paints=[],angles=[],lamps=[],labels=[],letters=new Set();
let frames=0;
const g=new Proxy({
  clearRect(){ frames++; }, translate(x,y){offsets.push([x,y])},
  rotate(a){ angles.push(a) }, fill(){paints.push(this.fillStyle)},
  stroke(){ if(this.lineWidth===10) lamps.push(this.strokeStyle) },
  measureText(){return {width:25}}, fillText(t){labels.push(t); letters.add(this.font)}
},{get:(obj,key)=>obj[key]??(()=>{})});
$("radar-dial").getContext=()=>g;
workspace={dataset:{view:"driver"}};
const sample={range_m:10,bands_m:[2,5,12],cars:[[-2,4,4.5,1,30],[2,-1,2.2,0,-12]],
  sides:[[1,4],[2,-1]],ahead_m:null,behind_m:32};
const rows=[{name:"Local",pos:1,plid:3},{name:"Other",pos:2,plid:9}];
const state={live:true,session:{track:"SO4",mode:"race"},rows,me:{row:0,radar:sample}};
drawDriver(state);
assert.equal($("radar-range").textContent,"10 m");
assert.equal($("engineer-radar").hidden,false);
assert.ok(offsets[0][0]<0 && offsets[0][1]<0 && offsets[1][0]>0 && offsets[1][1]>0);
assert.ok(Math.abs(angles.at(-3)+Math.PI/6)<1e-8);
assert.deepEqual(lamps,["#ffdc3c","#ff5050"]);
assert.ok(paints.includes("#82d8ff") && paints.includes("#ffdc3c"));
assert.deepEqual(labels,["32 m"]);
assert.ok([...letters].every(font => font.includes('"Race Engineer Display"')));
followed=slots.A=driverRef(state,rows[1]);
drawDriver(JSON.parse(JSON.stringify(state)));
assert.equal(frames,1);
sample.bands_m[0]=3;
drawDriver(state);
assert.equal(frames,2);
assert.ok(paints.includes("#ff5050"));
for (const missing of [{...state,live:false},{...state,me:null},{...state,me:{row:0}}]){
  drawDriver(missing);
  assert.ok($("engineer-radar").hidden);
  drawDriver(state);
  assert.equal($("engineer-radar").hidden,false);
}
workspace.dataset.view="overview";
drawDriver(state);
assert.ok($("engineer-radar").hidden);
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
assert.equal((list.innerHTML.match(/title="Ahead"/g)||[]).length,2);
assert.equal((list.innerHTML.match(/title="Behind"/g)||[]).length,1);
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
