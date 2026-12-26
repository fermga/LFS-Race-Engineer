"""Selecting a classification row or map arrow is local to the page, independent of LFS."""

import json

from lfs_telemetry.telemetry.observer_feed import observer_state
from tests.test_observer_server import _DRIVER_DOM, _run_page_script


def test_inspection_tracks_a_car_across_overtakes_and_clears_on_departure():
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
const a = {plid:9, pos:1, name:"AI", lap:8};
const b = {plid:5, pos:2, name:"AI", lap:8};
const session = {track:"BL1", mode:"race", sectors:2};
last = {session, live:true, rows:[a,b], me:{row:0}};
lastSeen = Date.now();
const camera = last.me;
let displayed;
drawBoard = state => { displayed = resolveDriver(state); };
const redraws = [];
refreshMap = state => { redraws.push(inspected?.id); };
assert.equal(driverKey({}), null);
assert.equal(driverKey({plid:0}), null);
inspectDriver(5);
assert.equal(revealRow,true);
assert.equal(displayed,b);
assert.equal(slots.A,null);
assert.equal(slots.B,null);
assert.equal(last.me,camera);
assert.equal(last.me.row,0);
const overtaking = {...b,pos:1,lap:9};
const after = {...last,rows:[overtaking,{...a,pos:2}],me:{row:1}};
assert.equal(resolveDriver(after),overtaking);
assert.equal(resolveDriver({...after,rows:[a]}),null);
assert.equal(resolveDriver(after),null);
for (const other of [
  {...last,session:{...session,mode:'qualifying'}},
  {...last,session:{...session,track:'WE1'}},
  {...last,session:{...session,epoch:2}},
  {...last,rows:[a,{...b,lap:1}]},
  {...last,rows:[a,{...b,name:"Replacement"}]},
  {...last,rows:[a,{...b,plid:23}]},
]) {
  inspectDriver(5);
  assert.equal(displayed,b);
  assert.equal(resolveDriver(other),null);
  assert.equal(resolveDriver(last),null);
}
inspectDriver(5); inspectDriver(5);
assert.equal(displayed,b);
assert.equal(slots.B,null);
inspectDriver(null);
assert.equal(displayed,null);
assert.equal(revealRow,false);
inspectDriver(9);
assert.equal(revealRow,true);
inspectDriver(null);
assert.equal(displayed,null);
assert.deepEqual(redraws.slice(-5),[5,5,undefined,9,undefined]);
"""
    )


def test_map_halo_follows_the_selected_car_between_samples_and_clears_with_the_row():
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
const halos = [], cars = [], badges = [];
let centre, tip, circle;
const g = {
  setTransform(){}, clearRect(){halos.length = cars.length = badges.length = 0;},
  save(){}, restore(){}, translate(x,y){centre = [x,y];}, rotate(){},
  beginPath(){circle = null;}, closePath(){}, lineTo(){}, moveTo(x,y){tip = -y;},
  arc(x,y,r){assert.deepEqual([x,y],[0,0]); circle = r;},
  stroke(){if (circle && this.strokeStyle === "#fff") halos.push([...centre,circle]);},
  fill(){cars.push([...centre,tip,this.fillStyle]);},
  fillRect(){}, fillText(text,x,y){badges.push([text,x,y]);}
};
const canvas = {getContext:()=>g, getBoundingClientRect:()=>({width:448,height:248})};
const element = {value:"", disabled:false, dataset:{}, classList:{toggle(){}}, querySelector(){return null;}};
global.window = {devicePixelRatio:1};
global.document = {getElementById:id => id === "track-map" ? canvas : element};
const matchMedia = () => ({matches:false});
drawBoard = resolveDriver;
track = {bounds:[0,0,200,100], xy:[]};
const a = {plid:3, name:"AI", pos:4, x:30, y:50, heading_rad:0, me:true};
const b = {...a, plid:8, pos:5, x:80, me:false, arrow:"behind"};
last = {session:{track:"BL1",mode:"race"}, live:true, rows:[a,b], me:{row:0}};
lastSeen = Date.now();
const performance = {now:() => 1000};
inspectDriver(8);
assert.equal(halos.length,1);
const radius = halos[0][2], size = cars[0][2];
assert.ok(radius > size);
assert.deepEqual(halos,[[184,124,radius]]);
assert.deepEqual(cars.at(-1),[184,124,size,MAP_COLORS.behind]);
const next = {...last,me:{row:1},rows:[{...b,pos:4,x:90,arrow:"ahead"},{...a,pos:5}]};
mapSample = {state:next, time:0, motion:mapTransition(last,next)};
drawBoard(next);
drawMap(mapAt(POLL_MS / 2));
assert.deepEqual(halos,[[194,124,radius]]);
assert.deepEqual(cars.at(-1),[194,124,size,MAP_COLORS.ahead]);
drawMap({...next,rows:[{...b,x:null},a]});
assert.deepEqual(halos,[]);
drawMap({...next,rows:[{...b,pit:true},a]});
assert.deepEqual(halos,[[184,124,radius]]);
assert.equal(badges.length,1);
const [[label,x,y]] = badges;
assert.equal(label,"P");
assert.ok(Math.max(Math.abs(x-184),Math.abs(y-124)) > radius+7);
inspectDriver(3);
assert.deepEqual(halos,[[84,124,radius]]);
assert.deepEqual(cars.at(-1),[84,124,size,MAP_COLORS.own]);
inspectDriver(3);
assert.deepEqual(halos,[[84,124,radius]]);
inspectDriver(null);
assert.deepEqual(halos,[]);
"""
    )


_FOLLOW = r"""
const assert = require("node:assert/strict");
const nodes = new Map(), marks = new Map();
const g = {setTransform(){}, clearRect(){marks.clear(); pointed = null;}};
const canvas = {getContext:()=>g, getBoundingClientRect:()=>({width:448,height:248})};
let pointed = null;
const document = {getElementById(id) {
  if (id === "track-map") return canvas;
  if (!nodes.has(id)) nodes.set(id, {
    id, value:"", innerHTML:"", hidden:true, disabled:true, dataset:{},
    classList:{toggle(){}}, querySelector(){return null;},
    getAttribute(key){return this[key];}, setAttribute(key,value){this[key]=value;},
    addEventListener(key,fn){this[key]=fn;}, scrollIntoView(){}
  });
  return nodes.get(id);
}};
const matchMedia = () => ({matches:false}), window = {devicePixelRatio:1};
const performance = {now:() => 1000};
const a = {plid:3, name:"Own", lap:8, x:30, y:50, heading_rad:0, me:true};
const b = {...a, plid:8, name:"R<&>", x:33, me:false, arrow:"behind"};
const far = {...b, plid:9, x:150};
const session = {track:"BL1",mode:"race"};
const initial = {session, live:true, rows:[a,b,far], me:{row:0}};
last = initial;
lastSeen = Date.now();
track = {bounds:[0,0,200,100], xy:[]};
drawBoard = resolveDriver;
drawCar = (g,mark) => marks.set(mark.c.plid,mark);
drawAway = (g,mark) => { pointed = mark.c.plid; };
setupFollow();
refreshMap(last);
const cameraSelect = $("map-follow");
function selectTarget(id) {
  cameraSelect.value = id === null ? "" : String(id);
  cameraSelect.change({target:cameraSelect});
}
const xy = id => [marks.get(id).x,marks.get(id).y];
"""


_MPR = (
    _FOLLOW
    + r"""
let now = 1000;
Date.now = () => now;
const source = {...session,replay:true,epoch:40};
const destination = {...source,epoch:41,replay_from_epoch:40};
const grid = [a,b,{...far,name:"Other"},{...far,plid:11,name:"Fourth"}]
  .map(row => ({...row,entry_id:100+row.plid,me:false}));
const rebuilt = grid.map(row => ({...row,lap:2,entry_id:200+row.plid}));
function show(session,rows) {
  last = {session,rows,live:!!rows.length,me:null};
  lastSeen = now;
  resolveDriver(last);
  refreshMap(last);
}
function selectAll() {
  show(source,grid);
  comparisonSides.forEach((side,i)=>chooseSide(last,side,grid[i]));
  inspectDriver(9);
  selectTarget(8);
}
function empty() { show({track:null,epoch:null,mode:"practice"},[]); }
const choices = () => [...comparisonSides.map(side=>slots[side]),followed,inspected]
  .map(ref=>ref?.id ?? null);
const expected = [3,8,9,11,8,9], none = expected.map(()=>null);
selectAll();
"""
)


def test_mpr_history_jump_recovers_display_choices_after_rebuilt_grid_without_reusing_refs():
    _run_page_script(
        _MPR
        + r"""
const old = slots.A;
rememberReplaySelection(last);
empty();
assert.deepEqual(choices(),none);
now += 89000;  // A long MPR seek can take up to 90 seconds.
show(destination,[rebuilt[2],rebuilt[0],{...rebuilt[1],x:null}]);
assert.deepEqual(choices(),[3,8,9,null,null,9]);
show(destination,[...rebuilt].reverse());
assert.deepEqual(choices(),expected);
assert.equal(cameraSelect.value,"8");
assert.equal(matchDriverRef(last,old,true),null);
assert.equal(slots.A.entry,203);
assert.equal(slots.B.lap,2);
assert.equal(followed.epoch,41);
assert.equal(inspected.name,"Other");
assert.deepEqual(xy(8),[224,124]);
assert.equal(resolveDriver(last),rebuilt[2]);
assert.equal(replaySelection,null);
// The new references must still reject entry reuse and never restore twice.
show(destination,rebuilt.map(row=>({...row,entry_id:row.entry_id+1})));
show(destination,rebuilt);
assert.deepEqual(choices(),none);
"""
    )


def test_mpr_selection_carryover_is_local_one_shot_and_requires_confirmed_same_session():
    _run_page_script(
        _MPR
        + r"""
show(destination,rebuilt); // A second browser did not press the history action.
assert.deepEqual(choices(),none);
for (const change of [{replay:false},{replay_from_epoch:39},{replay_from_epoch:null},
                      {mode:"practice"},{track:"BL2"}]) {
  selectAll();
  rememberReplaySelection(last);
  show({...destination,...change},rebuilt);
  show(destination,rebuilt);
  assert.deepEqual(choices(),none);
}
selectAll();
const cancel = rememberReplaySelection(last);
cancel();
show(destination,rebuilt);
assert.deepEqual(choices(),none);
selectAll();
rememberReplaySelection(last);
now += 95001;
show(destination,rebuilt);
assert.deepEqual(choices(),none);
selectAll();
const cancelOlder = rememberReplaySelection(last);
rememberReplaySelection(last);
cancelOlder();
show(destination,rebuilt);
assert.deepEqual(choices(),expected);
"""
    )


def test_mpr_reidentification_rejects_replacements_ambiguous_ids_and_late_coordinates():
    _run_page_script(
        _MPR
        + r"""
rememberReplaySelection(last);
show(source,[{...grid[0],entry_id:777},...grid.slice(1)]);
empty();
show(destination,[rebuilt[0],{...rebuilt[1],x:null},
                  {...rebuilt[2],name:"Another driver"},rebuilt[3],rebuilt[3]]);
assert.deepEqual(choices(),[null,8,null,null,null,null]);
show(destination,rebuilt.map(row=>row.plid===8 ? {...row,entry_id:900} : row));
assert.deepEqual(choices(),none);
selectAll();
rememberReplaySelection(last);
show(destination,[rebuilt[0]]);
now += 3001;
show(destination,rebuilt);
assert.deepEqual(choices(),[3,null,null,null,null,null]);
selectAll();
rememberReplaySelection(last);
show(destination,[rebuilt[0]]);
show({...destination,epoch:42},rebuilt);
assert.deepEqual(choices(),none);
"""
    )


def test_new_choices_while_the_mpr_grid_is_incomplete_have_priority():
    _run_page_script(
        _MPR
        + r"""
rememberReplaySelection(last);
empty();
const extra = {...rebuilt[0],plid:15,entry_id:215,name:"Extra"};
show(destination,[extra]);
chooseSide(last,"B",extra);
inspectDriver(15);
selectTarget(15);
show(destination,[...rebuilt,extra]);
assert.deepEqual(choices(),[3,15,9,11,15,15]);
assert.equal(replaySelection,null);
"""
    )


_MAP_INPUT = (
    _FOLLOW
    + r"""
const box = {left:237.5,top:98,width:448,height:248};
const listeners = {}, handlers = {};
canvas.getBoundingClientRect = () => box;
canvas.addEventListener = (name, fn) => {
  (listeners[name] ??= []).push(fn);
  handlers[name] = event => { for (const listener of listeners[name]) listener(event); };
};
canvas.style = {};
window.devicePixelRatio = 2;
setupMapSelection(canvas);
const at = (x,y,pointerType="mouse") => ({
  clientX:box.left+x,clientY:box.top+y,pointerType,isPrimary:true,button:0
});
function activate(point) {
  for (const name of ["pointerdown","pointerup","click"]) handlers[name](point);
}
refreshMap(last);
"""
)


def test_arrow_selection_uses_displayed_centres_and_does_not_change_the_follow_camera():
    _run_page_script(
        _MAP_INPUT
        + r"""
assert.equal(canvas.width,896);
// Both arrows are in range. The closer one wins even if drawn underneath.
handlers.pointermove(at(89,124));
assert.equal(canvas.style.cursor,"pointer");
activate(at(89,124));
assert.equal(inspected.id,8);
assert.ok(marks.get(8).selected && !cameraSelect.disabled);
assert.equal(slots.A,null);
activate(at(89,124));  // Another click on the same car lets go.
assert.equal(inspected,null);
assert.ok(!marks.get(8).selected);
activate(at(89,124));
assert.equal(inspected.id,8);
assert.equal(slots.B,null);
handlers.pointerleave();
assert.equal(canvas.style.cursor,"");
activate(at(34,54));
assert.equal(inspected.id,8);
selectTarget(3);
assert.equal(followed.id,3);
assert.ok(!marks.has(9));
activate(at(...xy(3)));
assert.equal(inspected.id,3);
assert.deepEqual(slots,{A:null,B:null,C:null,D:null});
const [x,y] = xy(8);
activate(at(x,y+17));
assert.equal(inspected.id,3);
activate(at(x,y+17,"touch"));
assert.equal(inspected.id,8);
assert.deepEqual(slots,{A:null,B:null,C:null,D:null});
assert.ok(marks.get(8).selected && !marks.get(3).selected);
assert.equal(followed.id,3);
assert.equal(last.me.row,0);
selectTarget(null);
drawMap({...initial,rows:[a,{...b,x:a.x}]});
activate(at(...xy(3)));
assert.equal(inspected,null); // the selected car is painted on top
"""
    )


def test_map_press_latches_the_interpolated_car_across_motion_but_rejects_reused_ids_and_drags():
    _run_page_script(
        _MAP_INPUT
        + r"""
const next = {...initial,rows:[{...b,x:59},a,far],me:{row:1}};
mapSample = {state:next,time:950,motion:mapTransition(last,next)};
last = next;
drawMap(mapAt(1000));
const point = at(...xy(8));
assert.equal(point.clientX,box.left+116);
handlers.pointerdown(point);
drawMap(mapAt(1050));
assert.equal(xy(8)[0],142);
handlers.click(point);
assert.equal(inspected.id,8);
assert.equal(last.me.row,1);
const other = at(...xy(3),"touch");
handlers.pointerdown(other);
handlers.pointercancel();
handlers.click(other);
handlers.pointerdown(other);
handlers.click({...other,clientX:other.clientX+24});
assert.equal(inspected.id,8);
for (const change of [{name:"Replacement"},{lap:1},{x:null}]) {
  handlers.pointerdown(other);
  last = {...next,rows:[next.rows[0],{...a,...change},far]};
  handlers.click(other);
  assert.equal(inspected.id,8);
}
last = next;
track = null;
drawMap({...last,rows:[]});
activate(other);
assert.equal(inspected.id,8);
"""
    )


def test_locating_drivers_never_changes_the_cards_or_map_camera():
    _run_page_script(
        _FOLLOW
        + r"""
selectTarget(9);  // Any mappable driver, even with no cards open.
function checkCards(first,second,active) {
  assert.deepEqual([slots.A?.id ?? null,slots.B?.id ?? null,inspected?.id ?? null],
    [first,second,active]);
  assert.equal(followed.id,9);
  assert.equal(cameraSelect.value,"9");
  assert.deepEqual(xy(9),[224,124]);
  assert.equal(last.me.row,0);
}
checkCards(null,null,null);
inspectDriver(3);
checkCards(null,null,3);
chooseSide(last,"A",a);
inspectDriver(8);
checkCards(3,null,8);
chooseSide(last,"B",b);
for (const id of [3,8,9,3,null]) {
  inspectDriver(id);
  checkCards(3,8,id);
}
inspectDriver(9);
chooseSide(last,"A",null);
checkCards(null,8,9);
inspectDriver(3);
checkCards(null,8,3);
resolveDriver({...last,rows:[a,far]});
checkCards(null,null,3);
selectTarget(null);
assert.equal(followed,null);
assert.deepEqual(xy(9),[324,124]);
"""
    )


def test_every_click_on_the_located_driver_only_takes_away_the_ring():
    """Whoever is marked A to D stays marked, in the standings, on the map and in the cards."""
    _run_page_script(
        _MAP_INPUT
        + r"""
document.addEventListener = window.addEventListener = () => {};
for (const name in listeners) delete listeners[name];  // The page sets the map up only once.
$("views").querySelectorAll = () => [];
for (const id of ["tracked-cards","detail","engineer-tracking"]) $(id).append = () => {};
$("tracked-cards").parentElement = $("detail");
document.querySelector = () => $("main");
workspace = null;
setupInspection();
setupWorkspace();
setupHighlights();
const on = (attribute,value) => ({target:{closest:() => ({dataset:{[attribute]:value}})}});
const ways = {
  row:() => $("rows").click(on("driver","8")),
  improving:() => $("picks").click(on("driver","8")),
  card:() => $("tracked-cards").click(on("side","B")),
  arrow:() => activate(at(...xy(8))),
};
chooseSide(last,"A",a); chooseSide(last,"B",b); chooseSide(last,"C",far);
const marked = () => comparisonSides.map(side => slots[side]?.id ?? null);
for (const [name,click] of Object.entries(ways)) for (const [other,again] of Object.entries(ways)) {
  click();
  assert.equal(inspected?.id,8,name);
  assert.ok(marks.get(8).selected);
  again();
  assert.equal(inspected,null,name+" then "+other);
  assert.ok(!marks.get(8).selected);
  assert.deepEqual(marked(),[3,8,9,null]);
  assert.equal(followed,null);
}
// A click on another driver moves the ring.
ways.row();
$("rows").click(on("driver","9"));
assert.equal(inspected.id,9);
assert.deepEqual([marks.get(8).selected,marks.get(9).selected],[false,true]);
$("rows").click({target:{closest:() => null}});
assert.equal(inspected.id,9);
// A letter that nobody holds, or the space around the cards, changes nothing.
$("tracked-cards").click(on("side","D"));
$("tracked-cards").click({target:{closest:() => null}});
assert.equal(inspected.id,9);
assert.deepEqual(marked(),[3,8,9,null]);
"""
    )


def test_a_located_driver_outside_a_close_up_is_pointed_at_from_the_edge():
    _run_page_script(
        _FOLLOW
        + r"""
inspectDriver(9);
assert.ok(marks.get(9).selected && pointed === null);
selectTarget(3);  // The close-up of another car leaves this one out of the picture.
assert.ok(!marks.has(9) && pointed === 9);
inspectDriver(8);
assert.ok(marks.get(8).selected && pointed === null);
inspectDriver(9);
assert.equal(pointed,9);
inspectDriver(null);
assert.equal(pointed,null);
inspectDriver(9);
selectTarget(null);
assert.ok(marks.get(9).selected && pointed === null);
last = {...initial,rows:[a,b,{...far,x:null}]};
selectTarget(3);
assert.equal(pointed,null);  // Nobody knows where the car is.
"""
    )
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
const box = {width:400,height:200};
let centre, angle, fills, lines;
const g = {save(){}, restore(){}, beginPath(){}, closePath(){}, arc(){}, lineTo(){},
  translate(x,y){centre = [x,y].map(Math.round);}, rotate(a){angle = Math.round(a*180/Math.PI);},
  fill(){fills.push(this.fillStyle);}, stroke(){lines.push(this.strokeStyle);}};
function point(x,y,extra={}) {
  fills = []; lines = [];
  drawAway(g,{c:{arrow:"behind"},x,y,...extra},box);
  return [centre,angle];
}
// On the line from the centre to the car, complete inside the map and with the tip towards the car.
assert.deepEqual(point(200,-900),[[200,18],0]);
assert.deepEqual(point(200,1100),[[200,182],180]);
assert.deepEqual(point(900,100),[[382,100],90]);
assert.deepEqual(point(-500,100),[[18,100],-90]);
assert.deepEqual(point(600,300),[[364,182],117]);
assert.deepEqual([lines,fills],[["#0b1118","#fff"],["#0b1118",MAP_COLORS.behind]]);
for (const [extra,role] of [[{side:"C"},"C"],[{podium:1},PODIUM[1]],[{c:{me:true}},"own"]]) {
  point(900,100,extra);
  assert.equal(fills[1],MAP_COLORS[role]);
}
"""
    )


def test_context_menu_keeps_the_pressed_driver_through_overtakes_and_targets_one_control():
    _run_page_script(
        _MAP_INPUT
        + r"""
const menu = $("driver-menu");
const requestAnimationFrame = () => 1, cancelAnimationFrame = () => {};
Object.assign(window,{innerWidth:800,innerHeight:500});
Object.assign(menu,{style:{},offsetWidth:220,offsetHeight:160,querySelector:()=>({focus(){}})});
for (const id of ["menu-a","menu-b","menu-c","menu-d","menu-camera","menu-lfs"]) $(id).parentElement = {};
let restored=0;
canvas.focus = () => restored++;
draw = () => {resolveDriver(last);refreshMap(last);};
inspectDriver(3);
selectTarget(3);
let opened=0;
const point = {...at(...xy(8)),button:2,preventDefault:()=>opened++};
handlers.pointerdown(point);
last = {...initial,rows:[{...b,x:43,pos:1},{...a,x:b.x,pos:2},far],me:{row:1}};
drawMap(last);
handlers.contextmenu(point);
assert.equal(opened,1);
assert.equal($("menu-driver").textContent,"R<&>");
assert.equal(driverMenu.ref.id,8);
assert.deepEqual([slots.A,slots.B,followed.id,inspected.id],[null,null,3,3]);
applyDriverAction("B");
assert.ok(menu.hidden && !driverMenu && restored===1);
assert.deepEqual([slots.A,slots.B.id,followed.id,inspected.id],[null,8,3,3]);
const open = car => openDriverMenu({...point,clientX:799,clientY:499},driverRef(last,car),canvas);
open(b);
assert.equal(menu.style.left,"572px");
assert.equal(menu.style.top,"332px");
assert.ok($("menu-a").parentElement.disabled);
assert.equal($("menu-b").textContent,"clear_side");
applyDriverAction("camera");
assert.equal(followed.id,8);
open(b);
assert.equal($("menu-camera").textContent,"map_full");
applyDriverAction("B");
assert.deepEqual([slots.A,slots.B,followed.id,inspected.id],[null,null,8,3]);
open(far);
applyDriverAction("A");
open(b);
applyDriverAction("camera");
assert.deepEqual([slots.A.id,slots.B,followed,inspected.id,last.me.row],[9,null,null,3,1]);
"""
    )


def test_context_menu_assigns_and_clears_four_distinct_cars_without_retargeting_the_map():
    _run_page_script(
        _FOLLOW
        + r"""
Object.assign($("driver-menu"),{style:{},querySelector:()=>({focus(){}})});
for (const id of ["menu-a","menu-b","menu-c","menu-d","menu-camera","menu-lfs"]) $(id).parentElement = {};
const requestAnimationFrame = () => 1, cancelAnimationFrame = () => {};
const cars = [b,far,{...b,plid:10,name:"Third",x:39},{...b,plid:11,name:"Fourth",x:43}];
last = {...initial,rows:[a,...cars]};
draw = () => {resolveDriver(last);refreshMap(last);};
draw();
selectTarget(3);
inspectDriver(8);
const open = car => openDriverMenu({preventDefault(){}},driverRef(last,car),{focus(){}});
const ids = () => Array.from("ABCD",key=>slots[key]?.id ?? null);
for (const [i,side] of Array.from("ABCD").entries()) {
  open(cars[i]);
  assert.ok(!cardNode("menu",side).parentElement.disabled);
  applyDriverAction(side);
  open(cars[i]);
  for (const key of "ABCD") {
    const item = cardNode("menu",key);
    assert.equal(item.parentElement.disabled,key!==side);
    assert.equal(item.textContent,key===side ? "clear_side" : "mark_side");
  }
  closeDriverMenu();
}
assert.deepEqual(ids(),[8,9,10,11]);
assert.deepEqual([followed.id,inspected.id,last.me.row],[3,8,0]);
assert.deepEqual(xy(3),[224,124]);
for (const [id,side] of [[8,"A"],[10,"C"],[11,"D"]]) {
  assert.equal(marks.get(id).side,side);
  assert.match(comparisonBadge(id),new RegExp(">"+side+"</span>"));
}
selectTarget(null);
for (const [i,side] of Array.from("ABCD").entries()) {
  assert.equal(marks.get(cars[i].plid).side,side);
  assert.ok($("legend").innerHTML.includes(MAP_COLORS[side]));
}
assert.equal(new Set(Array.from("ABCD",side=>MAP_COLORS[side])).size,4);
inspectDriver(11);
open(cars[2]); applyDriverAction("camera");
assert.deepEqual([followed.id,inspected.id],[10,11]);
open(cars[2]); applyDriverAction("C");
assert.deepEqual(ids(),[8,9,null,11]);
assert.deepEqual([followed.id,inspected.id],[10,11]);
assert.ok(!marks.get(10).side && marks.get(11).selected);
open(cars[3]); applyDriverAction("D");
assert.deepEqual(ids(),[8,9,null,null]);
assert.deepEqual([followed.id,inspected.id],[10,11]);
"""
    )


def test_context_menu_rejects_stale_entries_and_disables_camera_without_a_position():
    _run_page_script(
        _FOLLOW
        + r"""
const menu = $("driver-menu");
Object.assign(menu,{style:{},querySelector:()=>({focus(){}})});
for (const id of ["menu-a","menu-b","menu-c","menu-d","menu-camera","menu-lfs"]) $(id).parentElement = {};
const open = () => openDriverMenu({preventDefault(){}},driverRef(initial,b),{focus(){}});
for (const change of [
  {session:{...session,epoch:1}}, {rows:[a,far]}, {rows:[a,{...b,name:"Replacement"},far]},
  {rows:[a,{...b,lap:2},far]}, {live:false}
]) {
  last=initial;
  open();
  assert.ok(driverMenu);
  last={...initial,...change};
  applyDriverAction("A");
  assert.ok(menu.hidden && !driverMenu && !slots.A);
  last=initial;
  open();
  syncDriverMenu({...initial,...change});
  assert.ok(menu.hidden && !driverMenu);
}
// One name for the whole team hides a handover, but not from the menu: the
// choice was for the driver who has just left the car.
last=initial;
open();
last={...initial,rows:[a,{...b,handover:{count:1,previous:b.name,lap:b.lap}},far]};
applyDriverAction("A");
assert.ok(menu.hidden && !driverMenu && !slots.A);
last=initial;
open();
last={...initial,rows:[a,{...b,x:null},far]};
syncDriverMenu(last);
assert.ok($("menu-camera").parentElement.disabled && !$("menu-a").parentElement.disabled);
applyDriverAction("camera");
assert.equal(followed,null);
"""
    )


def test_context_menu_puts_a_driver_on_camera_only_when_this_browser_directs():
    _run_page_script(
        _FOLLOW
        + r"""
const menu = $("driver-menu");
Object.assign(menu,{style:{},querySelector:()=>({focus(){}})});
for (const id of ["menu-a","menu-b","menu-c","menu-d","menu-camera","menu-lfs"]) $(id).parentElement = {};
draw = () => assert.fail("A cut changes nothing on the page");
const item = $("menu-lfs").parentElement, cuts = [];
const open = () => openDriverMenu({preventDefault(){}},driverRef(last,b),{focus(){}});
let shot = "cut", delayed = false;
// Without permission there is no such entry, not even greyed out.
open();
assert.ok(driverMenu && item.hidden && item.disabled);
applyDriverAction("lfs");
broadcast = {delayed:()=>delayed,pick:state=>state};
lfsCamera = {shot(car){ assert.equal(car.plid,8); return shot; },cut(car){ cuts.push(car.plid); }};
open();
assert.ok(!item.hidden && !item.disabled);
assert.equal($("menu-lfs").textContent,"cam_focus");
applyDriverAction("lfs");
assert.deepEqual(cuts,[8]);
assert.ok(menu.hidden && !driverMenu);
assert.deepEqual([followed,inspected,slots.A,slots.B],[null,null,null,null]);
// The open menu keeps up with the camera: on air, it says so instead.
open();
shot = "on";
syncDriverMenu(last);
assert.ok(!item.hidden && item.disabled);
assert.equal($("menu-lfs").textContent,"cam_on_air");
shot = "";
syncDriverMenu(last);
assert.ok(item.hidden);
shot = "cut";
syncDriverMenu(last);
assert.ok(!item.hidden && !item.disabled);
// LFS shows the present. Nobody can be put on camera from an earlier moment.
delayed = true;
syncDriverMenu(last);
assert.ok(item.hidden && item.disabled);
assert.ok(!$("menu-a").parentElement.disabled);
"""
    )


def test_map_selector_rejects_recycled_driver_ids_and_lost_positions_while_open():
    _run_page_script(
        _FOLLOW
        + r"""
const CSS = {supports:() => true};
cameraSelect.matches = selector => selector === ":open";
inspectDriver(3);
for (const change of [
  {rows:[a,{...b,name:"Replacement"},far]}, {rows:[a,{...b,lap:2},far]},
  {rows:[a,{...b,x:null},far]}, {rows:[a,far]}, {live:false},
  {session:{...session,epoch:1}}
]) {
  last = initial;
  syncFollow(last);
  assert.ok(cameraSelect.innerHTML.includes('value="8"'));
  document.activeElement = cameraSelect;
  last = {...initial,...change};  // The pending choice still names the previous driver.
  syncFollow(last);
  document.activeElement = null;
  selectTarget(8);
  assert.equal(followed,null);
  assert.equal(inspected.id,3);
}
last = {...initial,rows:[far,b,a],me:{row:2}};
syncFollow(last);
selectTarget(8);
assert.equal(followed.id,8);
assert.equal(inspected.id,3);
"""
    )


def test_camera_badge_stays_with_followed_car_when_other_details_open_or_close():
    _run_page_script(
        _FOLLOW
        + r"""
let additions=0;
const icon = {parentNode:null,remove(){this.parentNode=null;}};
document.createElement = () => ({content:{firstElementChild:icon},
  set innerHTML(value){assert.match(value,/notice map-focus.*map_following/);assert.match(value,/<circle/);}});
for(const id of [3,8]) {
  const identity = {id,append(node){additions++; node.parentNode=this;}};
  boardCars.set(id,{querySelector(){return identity;}});
}
selectTarget(3);
assert.equal(icon.parentNode.id,3);
inspectDriver(8);
inspectDriver(null);
assert.equal(icon.parentNode.id,3);
assert.equal(additions,1);
inspectDriver(8);
selectTarget(8);
assert.equal(icon.parentNode.id,8);
icon.remove(); // the name cell was updated after a penalty change
syncFollow(last);
assert.equal(icon.parentNode.id,8);
selectTarget(null);
assert.equal(icon.parentNode,null);
assert.equal(inspected.id,8);
selectTarget(3);
syncFollow({...last,live:false});
assert.equal(icon.parentNode,null);
assert.ok(cameraSelect.disabled);
"""
    )


def test_map_follow_and_inspection_are_independent_even_during_an_overtake():
    _run_page_script(
        _FOLLOW
        + r"""
assert.deepEqual(xy(3),[84,124]);
const radius = marks.get(3).r;
assert.ok(!cameraSelect.disabled);
assert.equal(cameraSelect.value,"");
for (const id of [3,8,9]) assert.ok(cameraSelect.innerHTML.includes('value="'+id+'"'));
assert.ok(cameraSelect.innerHTML.includes("R&lt;&amp;&gt;"));
assert.ok(!cameraSelect.innerHTML.includes("R<&>"));
selectTarget(3);
inspectDriver(8);
assert.equal(followed.id,3);
assert.equal(inspected.id,8);
assert.equal(cameraSelect.value,"3");
assert.deepEqual(xy(3),[224,124]);
assert.equal(marks.get(3).r,radius);
assert.ok(marks.get(8).selected && xy(8)[0] > 224 + 2 * radius);
assert.ok(!marks.has(9));
inspectDriver(null);
assert.equal(followed.id,3);
assert.ok(!marks.get(8).selected);
inspectDriver(8);
selectTarget(8);
assert.equal(cameraSelect.value,"8");
assert.deepEqual(xy(8),[224,124]);
assert.equal(last.me.row,0);
const next = {...initial,rows:[{...b,x:37,y:54}, {...a,x:32},far],me:{row:1}};
mapSample = {state:next, time:0, motion:mapTransition(last,next)};
syncFollow(next);
drawMap(mapAt(POLL_MS / 2));
assert.deepEqual(xy(8),[224,124]);
assert.ok(xy(3)[0]<224 && xy(3)[1]>124);
assert.equal(next.rows[0].x,37);
last = next;
selectTarget(null);
assert.equal(inspected.id,8);
assert.equal(followed,null);
assert.equal(cameraSelect.value,"");
assert.ok(marks.get(8).selected && marks.has(9));
assert.deepEqual(xy(8),[98,116]);
"""
    )


def test_follow_ends_on_lost_position_or_identity_and_does_not_transfer_to_a_replacement():
    _run_page_script(
        _FOLLOW
        + r"""
for (const change of [
  {session:{...session,mode:"qualifying"}}, {session:{...session,track:"WE1"}},
  {live:false}, {rows:[b]}, {rows:[{...a,name:"New"}]}, {rows:[{...a,lap:1}]},
  {rows:[{...a,x:null}]}, {rows:[{...a,y:NaN}]}, {rows:[{...a,plid:0}]}
]) {
  selectTarget(3);
  assert.equal(followed.id,3);
  syncFollow({...initial,...change});
  assert.ok(!cameraSelect.value);
  refreshMap(last);
  assert.equal(followed,null);
  assert.deepEqual(xy(3),[84,124]);
}
last = {...initial, me:null};
inspectDriver(8);
assert.ok(!cameraSelect.disabled);
selectTarget(8);
assert.deepEqual(xy(8),[224,124]);
last = {...last,rows:[a,{...b,x:null}]};
refreshMap(last);
assert.ok(!cameraSelect.disabled);
assert.ok(!cameraSelect.innerHTML.includes('value="8"'));
assert.equal(inspected.id,8);
last = {...last,rows:[{...a,y:NaN},{...b,x:null}]};
syncFollow(last);
assert.ok(cameraSelect.disabled);
"""
    )


def test_handover_keeps_four_entries_and_map_focus_but_reuse_clears_only_the_replaced_entry():
    _run_page_script(
        _FOLLOW
        + r"""
const requestAnimationFrame = () => 1, cancelAnimationFrame = () => {};
cameraSelect.nextElementSibling = {classList:{contains:()=>true}};
const before = {...b,entry_id:42,name:"Original"};
const other = {...far,entry_id:43,name:"Team"};
const third = {...b,plid:10,entry_id:44,name:"Shared",x:38};
const fourth = {...b,plid:11,entry_id:45,name:"Fourth",x:43};
last = {...initial,rows:[a,before,other,third,fourth]};
refreshMap(last);
chooseSide(last,"A",before);
chooseSide(last,"B",other);
chooseSide(last,"C",third);
chooseSide(last,"D",fourth);
selectTarget(8);
inspectDriver(8);
assert.equal(driverKey(before),8);
assert.equal(marks.get(8).side,"A");
const next = {...before, name:"N<&>",name_runs:[[2,"N"],[3,"<&>"]],x:36,
  handover:{previous:"Original",count:1,lap:8}};
const nextB = {...other, name:"Second",handover:{previous:"Team",count:1,lap:8}};
const nextC = {...third,handover:{previous:"Shared",count:1,lap:8}};
const nextD = {...fourth,name:"Incoming",handover:{previous:"Fourth",count:2,lap:8}};
const exchanged = {...last,rows:[a,nextD,nextB,nextC,next]};
const motion = mapTransition(last,exchanged);
assert.equal(motion.moves[0].car.name,next.name);
last = exchanged;
assert.equal(resolveDriver(last),next);
drawTracking(last);
syncFollow(last);
drawMap(last);
assert.equal(cameraSelect.value,"8");
assert.ok(cameraSelect.nextElementSibling.innerHTML.includes(paintedName(next)));
assert.ok($("name-a").innerHTML.includes(paintedName(next)));
assert.deepEqual([slots.C.id,slots.C.name,slots.C.handover],[10,"Shared",1]);
assert.deepEqual([slots.D.id,slots.D.name,slots.D.handover],[11,"Incoming",2]);
assert.deepEqual([inspected.name,followed.name,slots.A.name,slots.B.name],
  ["N&lt;&amp;&gt;","N&lt;&amp;&gt;","N&lt;&amp;&gt;","Second"]);
assert.deepEqual(xy(8),[224,124]);
assert.ok(marks.get(8).selected && marks.get(8).side==="A");
// Even the same plain name, lap number and PLID cannot bind a new entry.
const reused = {...next,entry_id:91,x:38};
last = {...last,rows:[a,nextB,reused,nextC,nextD]};
assert.equal(mapTransition(exchanged,last),null);
assert.equal(resolveDriver(last),null);
syncFollow(last);
drawMap(last);
assert.equal(followed,null);
assert.equal(slots.A,null);
assert.equal(slots.B.id,9);
assert.deepEqual([slots.C.id,slots.D.id],[10,11]);
assert.ok(!marks.get(8).selected && !marks.get(8).side);
assert.equal(cameraSelect.value,"");
assert.equal(last.me,initial.me);
"""
    )


def test_reuse_with_the_same_name_invalidates_an_open_menu_and_a_pending_map_press():
    _run_page_script(
        _MAP_INPUT
        + r"""
const menu = $("driver-menu");
Object.assign(menu,{style:{},querySelector:()=>({focus(){}})});
for (const id of ["menu-a","menu-b","menu-c","menu-d","menu-camera","menu-lfs"]) $(id).parentElement = {};
const current = {...b,entry_id:51};
last = {...initial,rows:[a,current,far]};
drawMap(last);
openDriverMenu({preventDefault(){}},driverRef(last,current),{focus(){}});
assert.ok(driverMenu);
const point=at(...xy(8));
handlers.pointerdown(point);
last = {...initial,rows:[a,{...current,entry_id:52},far]};
syncDriverMenu(last);
assert.ok(!driverMenu && menu.hidden);
handlers.click(point);
assert.equal(inspected,null);
assert.equal(slots.A,null);
"""
    )


def test_standings_focus_and_open_menu_follow_the_entry_but_not_its_replacement():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const body = $("rows"), menu = $("driver-menu");
body.children = [];
body.insertBefore = tr => body.children.push(tr);
const window = {innerWidth:1000,innerHeight:500};
Object.assign(menu,{querySelector:()=>({focus(){}})});
for (const id of ["menu-a","menu-b","menu-c","menu-d","menu-camera","menu-lfs"]) $(id).parentElement = {};
document.createElement = () => {
  const node = element(Symbol());
  node.cells = [];
  node.replaceChildren = () => node.cells = [];
  node.remove = () => body.children.splice(body.children.indexOf(node),1);
  node.insertCell = () => {
    const td = element(Symbol());
    td.append = child => td.firstElementChild = child;
    node.cells.push(td);
    return td;
  };
  return node;
};
const driver={plid:1,entry_id:50,name:"First",pos:1,lap:2};
last={live:true,session:{track:"BL1",epoch:2,mode:"race"},rows:[driver]};
lastSeen=Date.now();
inspected=driverRef(last,driver);
drawBoard(last);
const getButton = () => boardCars.get(1).cells.find(td=>td.className==="name").firstElementChild;
const button = getButton();
openDriverMenu({preventDefault(){}},driverRef(last,driver),button);
assert.equal($("menu-driver").textContent,"First");
const next={...driver,name:"Second",handover:{previous:"First",count:1,lap:2}};
last={...last,rows:[next]};
drawBoard(last);
assert.equal(getButton(),button);
assert.equal(button.getAttribute("aria-pressed"),"true");
assert.equal($("menu-driver").textContent,"Second");
const third={...next,name:"<Third>",name_runs:[[1,"<Third>"]],
  handover:{previous:"Second",count:2,lap:2}};
last={...last,rows:[third]};
drawBoard(last);
assert.ok(getButton()===button && button.innerHTML.includes(paintedName(third)));
assert.equal($("menu-driver").innerHTML,paintedName(third));
last={...last,rows:[{...third,entry_id:51}]};
drawBoard(last);
assert.ok(!driverMenu && menu.hidden);
assert.notEqual(getButton(),button);
assert.equal(getButton().getAttribute("aria-pressed"),"false");
assert.equal(body.children.length,1);
"""
    )


def test_the_engineer_compares_only_sectors_of_the_same_lap():
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
const own = {plid:1,name:"Local",lap:6,pos:1,sectors:[{ms:31100},{ms:32000}]};
const other = {plid:2,name:"Other",lap:6,pos:2,sectors:[{ms:31000},{ms:32150}]};
const state = {session:{mode:"race",track:"BL1",sectors:2},rows:[own,other],live:true,me:{row:0}};
const deltas = (change={}) => driverDeltas(state,own,{...other,...change});
assert.deepEqual(deltas(),[0.1,-0.15]);
for (const change of [{lap:5},{sectors:null},{sectors:[{ms:30000}]}]) assert.equal(deltas(change),null);
// The car behind has not crossed yet: it is timed against the lap the other has just completed.
const s = ms => ({ms});
const ahead = {lap:7,current_sectors:[s(13000)],sectors:[s(16000),s(18000)]};
const behind = {lap:6,current_sectors:[s(16120)],sectors:[s(15750),s(17800)]};
assert.deepEqual(driverDeltas(state,behind,ahead),[0.12,null]);
assert.equal(driverDeltas(state,ahead,behind),null);
const practice = {...state,session:{mode:"practice",sectors:2}};
assert.deepEqual(driverDeltas(practice,own,{...other,lap:3}),[0.1,-0.15]);
"""
    )


def test_a_finished_car_is_not_compared_on_the_lap_it_only_seems_to_share():
    state = observer_state(
        {
            "session_mode": "race",
            "race_laps_total": 20,
            "num_sectors": 2,
            "standings": [
                {"pos": 1, "lap": 21, "finished": True, "sectors_ms": [30000, 31000]},
                {"pos": 2, "lap": 20, "view": True, "sectors_ms": [30300, 30800]},
            ],
        }
    )
    assert [row["lap"] for row in state["rows"]] == [20, 20]
    _run_page_script(
        "const state = "
        + json.dumps(state)
        + ";\n"
        + r"""
const assert = require("node:assert/strict");
const [winner, chaser] = state.rows;
assert.deepEqual(sectorComparisons(state,winner),[]);
assert.deepEqual(sectorComparisons(state,chaser),[]);
"""
    )


def test_redraw_after_signal_loss_cannot_relight_wheel_lamps_or_live_speed():
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
last = {live:true};
lastSeen = 100;
syncTabs = () => {};
let events = [];
drawHeader = (state,lost) => events.push(lost);
drawBoard = drawDriver = drawMap = state => events.push(state.live);
syncFollow = () => {};
Date.now = () => lastSeen + LOST_MS + 1;
draw();
assert.deepEqual(events,[true,false,false,false]);
assert.equal(currentState().live,false);
assert.equal(last.live,true);
events = [];
Date.now = () => lastSeen + 1;
draw();
assert.deepEqual(events,[false,true,true,true]);
"""
    )
