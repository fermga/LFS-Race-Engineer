"""Browser behaviour for Observer highlights, marked drivers, views and inline history."""

import json
import re

import pytest

from lfs_telemetry.app.observer_page import PAGE
from tests.test_observer_server import _DRIVER_DOM, _run_page_script


def test_improving_laps_use_the_timed_prefix_of_a_single_reference_lap():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const s = ms => ({ms,mark:2});
const a = {plid:1,name:"R",pos:1,best_ms:60000,best_lap_sectors_ms:[19000,21000,20000]};
const b = {plid:2,name:"<B>",pos:2,best_ms:61000,best_lap_sectors_ms:[20000,21000,20000],
           current_sectors:[s(20700),s(20600)]};
const state = {live:true,session:{mode:"practice",sectors:3},rows:[a,b]};
assert.deepEqual(improvingLaps(state),[]);  // S2 alone is faster, the lap isn't.
b.current_sectors = [s(19500),s(20900)];
assert.equal(improvingLaps(state)[0].pb,-600);
assert.equal(improvingLaps(state)[0].pole,null);
assert.match(timedPicks(state)[0].metrics,/vs_best.*−0.600 s/);
state.session.mode="qualifying";
assert.equal(improvingLaps(state)[0].pole,400);
b.current_sectors = [s(18800),s(20900)];
assert.equal(improvingLaps(state)[0].pole,-300);
assert.match(timedPicks(state)[0].metrics,/vs_pole.*fastest.*−0.300 s/);
assert.match(timedPicks(state)[0].title,/&lt;B&gt;/);
b.best_lap_sectors_ms = null;
assert.equal(improvingLaps(state)[0].pb,null);
a.best_ms -= 1;
assert.deepEqual(improvingLaps(state),[]); // Old splits don't match the new pole.
a.best_ms += 1;
for (const change of [{pit:true},{finished:true},{events:{retired:true}},{events:{off_path:true}},
                      {current_sectors:[s(10000),null]},{current_sectors:[]},{plid:null}]) {
  assert.deepEqual(improvingLaps({...state,rows:[a,{...b,...change}]}),[]);
}
state.rows = [a,...[2,3,4,5].map(i=>({...b,pos:i,plid:i,current_sectors:[s(19000-100*i)]}))];
assert.deepEqual(improvingLaps(state).map(p=>p.r.plid),[5,4,3]);
assert.deepEqual(improvingLaps({...state,live:false}),[]);
"""
    )


def test_estimated_and_measured_battles_are_distinct():
    _run_page_script(
        _DRIVER_DOM
        + r"""
T = {grid:"Grid P{pos}"};
const a = {pos:4,plid:4,name:"A"}, b = {pos:5,plid:5,name:"B",grid_pos:7,int_s:0.69};
const state = {live:true,session:{mode:"race"},rows:[a,b],
               battles:[{front:4,rear:5,gap_ms:690,change_ms:-52}]};
assert.deepEqual([...battlePairs(state)],[{front:a,rear:b,gap:"≈ 0.69"}]);
const timed = {...b,int_s:null};
assert.deepEqual([...battlePairs({...state,rows:[a,timed]})],[{front:a,rear:timed,gap:"+0.690"}]);
assert.match(gridDelta(b),/up.*Grid P7.*\+2/);
assert.match(gridDelta({...b,pos:9}),/down.*−2/);
assert.equal(gridDelta(a),"");
assert.equal(gridDelta({...b,pos:7}),"");
"""
    )


def test_standings_keep_only_penalties_and_retirements_without_replacing_name_buttons():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const body = $("rows");
body.children = [];
body.insertBefore = tr => body.children.push(tr);
document.createElement = () => {
  const el = element(Symbol());
  el.dataset = {};
  el.replaceChildren = () => { el.cells = []; };
  el.insertCell = () => {
    const td = element(Symbol());
    td.append = child => { td.firstElementChild = child; };
    el.cells.push(td);
    return td;
  };
  el.replaceChildren();
  return el;
};
const rows = [1,2,3,4,5].map(i=>({plid:i,pos:i,name:"<"+i+">",int_ms:400}));
const battles = [
  {front:2,rear:3,gap_ms:400,change_ms:12},
  {front:4,rear:5,gap_ms:400,change_ms:null},
  {front:1,rear:2,gap_ms:400,change_ms:-18}
];
const state = {live:true,session:{mode:"race"},rows,battles};
drawBoard(state);
assert.ok($("highlights").hidden);
const cell = (i,cls) => boardCars.get(i).cells.find(td=>td.className===cls);
for (const id of [2,3,4,5]) assert.equal(cell(id,"int").innerHTML,"+0.400");
const button = cell(2,"name").firstElementChild;
assert.equal(button.type,"button");
assert.equal(button.getAttribute("aria-controls"),"track-map");
assert.equal(button.getAttribute("aria-pressed"),"false");
assert.match(button.innerHTML,/&lt;2&gt;/);
Object.assign(rows[1],{handover:{count:2,previous:"<Old>",lap:7},int_change_ms:-18,
  penalty:"SG",blue:true,pit:true,stops:2,events:{repair:"repairing",incident:"wall"}});
rows[2].int_change_ms = 12;
rows[3].events = {retired:true};
drawBoard(state);
assert.match(button.innerHTML,/class="penalty".*>SG</);
assert.doesNotMatch(button.innerHTML,/chip|pit-signal|notice|handover-badge/);
assert.match(cell(4,"name").firstElementChild.innerHTML,/notice retired/);
assert.equal(cell(2,"pit hide-narrow").innerHTML,"2");
assert.equal(cell(2,"int").innerHTML,"+0.400");
assert.equal(cell(3,"int bad").innerHTML,"+0.400");
rows[1].penalty="";
drawBoard(state);
assert.doesNotMatch(button.innerHTML,/row-signals/);
drawBoard({...state,live:false});
assert.doesNotMatch(cell(4,"name").firstElementChild.innerHTML,/notice retired/);
assert.equal(cell(2,"name").firstElementChild,button);
assert.equal(cell(2,"int").innerHTML,"+0.400");
assert.equal([...battlePairs({...state,session:{mode:"qualifying"}})].length,0);
assert.equal([...battlePairs({...state,rows:[rows[0],rows[2]]})].length,0);
"""
    )


def test_card_positions_show_records_and_current_progress():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const a = {plid:1,pos:1,name:"<A>",best_ms:60100,fastest:true,progress:"bad"};
const b = {plid:2,pos:2,name:"B",name_runs:[[2,"B"]],best_ms:60300,progress:"pb"};
const c = {plid:3,pos:3,name:"<C>",best_ms:60500,progress:"pb"};
const d = {plid:4,pos:4,name:"D",name_runs:[[6,"D"]],best_ms:61100,progress:"bad"};
const state = {live:true,session:{mode:"qualifying",sectors:2},rows:[a,b,c,d]};
[a,b,c,d].forEach((car,i) => chooseSide(state,comparisonSides[i],car));
const name = side => { drawTracking(state); return cardNode("name",side).innerHTML; };
assert.match(name("A"),/timing-place fastest losing.*>P1<\/span> &lt;A&gt;/);
assert.match(name("B"),/timing-place gaining.*>P2<\/span> <span class="lfs-ink c2">B/);
assert.match(name("C"),/timing-place gaining.*>P3<\/span> &lt;C&gt;/);
assert.match(name("D"),/timing-place losing.*>P4<\/span> <span class="lfs-ink c6">D/);
a.progress = "pb"; b.progress = "";
assert.match(name("A"),/timing-place fastest gaining/);
assert.equal(name("B"),"P2 "+paintedName(b));
// The two lists of drivers name the place alone.
for (const id of ["map-follow","camera-driver"]) {
  const caption = $(id).nextElementSibling = element(Symbol());
  caption.classList.toggle("driver-caption",true);
  syncSelector(state,$(id),slots.B,"None");
  assert.equal(caption.innerHTML,"P2 " + paintedName(b));
  assert.match($(id).innerHTML,/<option value="">None<.*<option value="1">P1 &lt;A&gt;</);
}
state.live = false;
assert.match(name("A"),/timing-place fastest"/);
assert.doesNotMatch(name("A"),/gaining|losing/);
chooseSide(state,"A",null);
assert.equal(name("A"),"");
"""
    )


_FACTS = r"""
T = {h_lap:"Lap",h_gap:"Gap",h_diff:"Diff",h_int:"Interval",h_last:"Last",h_best:"Best",
  h_sector:"S{n}",me_pace:"Average"};
const facts = side => Array.from(cardNode("body",side).innerHTML.matchAll(
  /<div class="k">([^<]*)<\/div><div class="v ([^"]*)">([^<]*)<\/div>/g), m => [m[1],m[3],m[2]]);
const groups = side => cardNode("body",side).innerHTML.split('<div class="card-group">').slice(1)
  .map(group => (group.match(/class="fact"/g) || []).length);
"""


def test_cards_repeat_the_readings_and_the_marks_of_the_standings():
    _run_page_script(
        _DRIVER_DOM
        + _FACTS
        + r"""
const body = $("rows");
body.children = [];
body.insertBefore = tr => body.children.push(tr);
document.createElement = () => {
  const node = element(Symbol());
  node.cells = [];
  node.replaceChildren = () => { node.cells = []; };
  node.insertCell = () => {
    const td = element(Symbol());
    td.append = child => { td.firstElementChild = child; };
    node.cells.push(td);
    return td;
  };
  return node;
};
const s = (ms,mark=0) => ({ms,mark});
const rows = [
  {gap_ms:null,int_ms:null,last_ms:98000,best_ms:98000,fastest:true,sectors:[s(31000,2),s(36000,1),s(31000)],
    current_sectors:[s(31400),s(35900,2)]},
  {gap_ms:1250,int_ms:1250,gap_change_ms:-40,int_change_ms:-40,last_ms:99100,best_ms:98400,
    sectors:[s(31200),s(36500),s(31400)],current_sectors:[s(31100,1)]},
  {gap_s:2.31,int_s:1.06,int_change_ms:85,last_ms:98700,best_ms:98700,sectors:[s(31300),s(36100),s(31300)]},
  {gap_ms:91000,int_ms:90100,laps_down:1,last_ms:162345,best_ms:101000,sectors:[s(62345),s(68000),s(32000)],
    finishUntil:5},
  {last_ms:null,best_ms:null},
].map((row,i) => ({plid:i+1,pos:i+1,name:"Driver "+(i+1),lap:i === 3 ? 6 : 7,pace_3_ms:99000+i,...row}));
const state = {live:true,session:{track:"BL1",mode:"race",sectors:3},rows};
// The standings name the class of the column first, and hide some on narrow screens.
const reading = td => [td.innerHTML || "—",td.className.split(" ").slice(1).filter(c => c !== "hide-narrow").join(" ")];
function check(cars) {
  cars.forEach((n,i) => chooseSide(state,comparisonSides[i],rows[n]));
  drawBoard(state);
  cars.forEach((n,i) => {
    const cells = boardCars.get(rows[n].plid).cells, card = facts(comparisonSides[i]);
    const column = (name,k = 0) => reading(cells.filter(td => td.className.split(" ")[0] === name)[k]);
    const shown = label => card.find(fact => fact[0] === label)?.slice(1);
    const race = state.session.mode === "race";
    assert.deepEqual(shown("Lap") ?? column("lap"),column("lap"));
    assert.deepEqual(shown(race ? "Gap" : "Diff"),column("gap"));
    if (race) assert.deepEqual(shown("Interval"),column("int"));
    assert.deepEqual(shown("Last"),column("last"));
    assert.deepEqual(shown("Best"),column("best"));
    for (const k of [0,1,2]) assert.deepEqual(shown("S"+(k+1)),column("sec",k));
    assert.deepEqual(shown("Average"),[lapTime(rows[n].pace_3_ms),""]);
    assert.deepEqual(groups(comparisonSides[i]),[3,3,3]);
  });
  for (const side of comparisonSides) chooseSide(state,side,null);
}
check([0,1,2,3]);
check([4,3,1,0]);
chooseSide(state,"B",rows[1]);
drawTracking(state);
assert.deepEqual(facts("B"),[["Lap","7",""],["Gap","+1.250","good"],["Interval","+1.250","good"],
  ["Last","1:39.100","bad"],["Average","1:39.001",""],["Best","1:38.400",""],
  ["S1","31.100","pb"],["S2","36.500","previous-sector"],["S3","31.400","previous-sector"]]);
chooseSide(state,"B",null);
for (const mode of ["qualifying","practice"]) {
  state.session.mode = mode;
  check([0,1,2,3]);
}
"""
    )


def test_a_timed_session_shows_the_attempt_in_progress_instead_of_the_interval():
    _run_page_script(
        _DRIVER_DOM
        + _FACTS
        + r"""
const s = ms => ({ms});
const car = {plid:3,pos:2,name:"A",lap:4,best_ms:60000,best_lap_sectors_ms:[20000,21000,19000],
  sectors:[s(20100),s(21100),s(19100)]};
const state = {live:true,session:{track:"BL1",mode:"qualifying",sectors:3},rows:[car]};
const attempt = () => {
  chooseSide(state,"C",car);
  drawTracking(state);
  return facts("C")[2];
};
assert.deepEqual(attempt(),["Δ","—",""]);
car.current_sectors = [s(19900)];
assert.deepEqual(attempt(),["Δ S1","−0.100","good"]);
car.current_sectors.push(s(21350));
assert.deepEqual(attempt(),["Δ S2","+0.250","bad"]);
car.current_sectors[1] = s(21100);
assert.deepEqual(attempt(),["Δ S2","0.000",""]);
car.best_lap_sectors_ms = null;  // Nothing to compare with: no figure rather than a wrong one.
assert.deepEqual(attempt(),["Δ S2","—",""]);
state.session.mode = "race";
assert.equal(attempt()[0],"Interval");
// A layout without splits has nothing below the lap times.
state.session.sectors = 0;
assert.equal(attempt()[0],"Interval");
assert.deepEqual(groups("C"),[3,3]);
"""
    )


def test_engineer_drops_retired_neighbours_without_substituting_a_different_place():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const rows = [1,2,3,4,5].map(pos => ({
  pos, lap:4, sectors:[{ms:36000 + pos*200},{ms:32000 + pos*450}]
}));
const state = {live:true,session:{mode:"race",sectors:2},rows};
const mine = rows[2];
const deltas = () => sectorComparisons(state,mine).map(r=>r.delta);
assert.deepEqual(deltas(),[[.2,.45],[-.2,-.45]]);
rows[1].events = {retired:true};
assert.deepEqual(deltas(),[[-.2,-.45]]);
rows[3].events = {retired:true};
assert.deepEqual(deltas(),[]);
rows[1].events = rows[3].events = {};
mine.events = {retired:true};
assert.deepEqual(deltas(),[]);
"""
    )


def test_cards_survive_reordering_and_drop_only_the_replaced_driver():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const car = id => ({plid:id,pos:id,name:"<"+id+">",lap:3});
const a=car(1), b=car(2), c=car(3);
const state={live:true,session:{mode:"race",track:"BL1",epoch:7,sectors:2},rows:[a,b,c],me:{row:0}};
const camera=followed=driverRef(state,a);
chooseSide(state,"A",b);
chooseSide(state,"B",c);
assert.equal(resolveDriver(state),null);
inspected=driverRef(state,c);
assert.equal(resolveDriver(state),c);
assert.equal(followed,camera);
assert.equal(resolveDriver({...state,rows:[c,b,a],me:{row:2}}),c);
assert.equal(slots.B.id,3);
assert.equal(followed,camera);
for (const rows of [[a,b],[a,b,{...c,name:"New driver"}],[a,b,{...c,lap:1}]]) {
  chooseSide(state,"B",c);
  inspected=driverRef(state,c);
  assert.equal(resolveDriver({...state,rows}),null);
  assert.equal(slots.A.id,2);
  assert.equal(slots.B,null);
}
chooseSide(state,"B",c);
const restarted={...state,session:{...state.session,epoch:8}};
assert.equal(resolveDriver(restarted),null);
assert.equal(slots.A,null);
assert.equal(slots.B,null);
assert.equal(matchDriverRef(restarted,camera),null);
assert.equal(mapTransition(state,restarted),null);
"""
    )


def test_marking_drivers_leaves_the_observed_driver_and_the_map_alone():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const car = (id,name,speed) => ({plid:id,pos:id,name,speed_kmh:speed,lap:4,last_ms:71000,
  current_sectors:[{ms:34000}],sectors:[{ms:39000},{ms:32000}],events:{}});
const own=car(1,"A<1",192), a=car(2,"B>2",198), b=car(3,"C",199);
const me={row:0, speed_kmh:192, gear:"5", speed_delta_kmh:-2,lap_ms:39280,delta_ms:16,
          fuel_pct:14,tyres:[{corner:"FL",temp_c:97,delta_c:1,active:["spin"]}]};
const state={live:true,session:{track:"BL1",epoch:2,mode:"race",sectors:2},rows:[own,a,b],me};
workspace = {dataset:{view:"driver"}};
const show = () => {drawTracking(state);drawDriver(state);};
for (const mode of ["race","practice","qualifying"]) {
  state.session.mode=mode;
  followed=inspected=driverRef(state,own);
  chooseSide(state,"A",a);
  chooseSide(state,"B",b);
  show();
  assert.match($("speed-a").innerHTML,/^198 /);
  assert.match($("speed-b").innerHTML,/^199 /);
  assert.match($("name-a").innerHTML,/B&gt;2/);
  assert.match(comparisonBadge(2),/>A<\/span>/);
  assert.match(comparisonBadge(3),/>B<\/span>/);
  assert.equal(comparisonBadge(1),"");
  assert.equal($("air-FL").textContent,"97°");
  assert.match($("driver-times").innerHTML,/A&lt;1.*192.*1:11.000/);
  assert.match($("driver-extras").innerHTML,/14[.,]0 %/);
  assert.equal(followed.id,1);
  assert.equal(inspected.id,1);
  assert.deepEqual(["a","b"].map(k => $("driver-"+k).getAttribute("aria-pressed")),["false","false"]);
  chooseSide(state,"A",b);
  assert.equal(slots.A.id,2); // nobody takes two letters
  chooseSide(state,"B",own);
  show();
  assert.match($("name-b").innerHTML,/A&lt;1/);
  assert.equal($("driver-b").getAttribute("aria-pressed"),"true"); // the located driver
  for (const side of "ABCD") chooseSide(state,side,null);
}
"""
    )


def test_tracking_controls_address_one_card_each_in_the_rendered_page():
    markup = PAGE.split("<script>", 1)[0]
    for side in "abcd":
        for control in ("card", "driver", "name", "status", "speed", "body", "menu"):
            assert markup.count(f'id="{control}-{side}"') == 1
        assert f'id="card-{side}" data-side="{side.upper()}" hidden>' in markup
        assert markup.count(f'data-action="{side.upper()}"') == 1
    # One set of cards, marked in the standings or on the map: no lists, no second layout.
    assert markup.count('id="tracked-cards"') == 1
    assert markup.count('class="driver-select"') == 2  # whom the map and the LFS camera follow


def test_a_card_answers_like_the_row_of_its_driver():
    """Right button or a held finger: the menu. A click only locates the driver."""
    _run_page_script(
        _DRIVER_DOM
        + r"""
document.getElementById = id => {
  const node = element(id);
  node.addEventListener = (name,listener) => {
    const before = node[name];
    node[name] = event => { before?.(event); return listener(event); };
  };
  node.append = child => { child.parentElement = node; };
  return node;
};
let small = false;
const matchMedia = () => ({matches:small});
$("views").querySelectorAll = () => [];
setupWorkspace();
const rows = [1,2,3].map(n => ({plid:n,pos:n,name:"Driver "+n,lap:2}));
last = {live:true,session:{track:"BL1",epoch:2,mode:"race"},rows,me:null};
lastSeen = Date.now();
drawBoard = resolveDriver;
refreshMap = () => {};
chooseSide(last,"B",rows[1]);
const menus = [];
openDriverMenu = (event,ref,origin) => menus.push([ref.id,origin === $("driver-b")]);
const cards = $("tracked-cards");
// Anywhere on the card, or in the gap between two cards.
const over = side => ({pointerType:"mouse",isPrimary:true,clientX:5,clientY:5,
  target:{closest:selector => selector === "article" && side ? {dataset:{side}} : null}});
cards.contextmenu(over("B"));
assert.deepEqual(menus,[[2,true]]);
for (const side of ["A",null]) {  // nobody has this letter
  cards.contextmenu(over(side));
  cards.click(over(side));
}
assert.deepEqual([menus.length,inspected],[1,null]);
cards.click(over("B"));
assert.equal(inspected.id,2);
cards.click(over("B"));
assert.deepEqual([inspected,slots.B.id],[null,2]);
"""
    )


def test_a_held_finger_opens_the_menu_that_the_right_button_opens():
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
let timers = [];
const setTimeout = (fn,ms) => { timers.push({fn,ms}); return timers.at(-1); };
const clearTimeout = timer => { timers = timers.filter(other => other !== timer); };
const handlers = {}, opened = [];
const node = {addEventListener(name,fn) {
  const before = handlers[name];
  handlers[name] = event => { before?.(event); fn(event); };
}};
onHold(node,event => { event.preventDefault(); opened.push([event.clientX,event.target]); });
const at = (x,y,extra={}) => ({pointerType:"touch",isPrimary:true,clientX:x,clientY:y,target:"row",...extra});
let prevented = 0;
const lift = () => handlers.touchend({cancelable:true,preventDefault(){prevented++;}});
const hold = () => { for (const {fn} of timers.splice(0)) fn(); };
handlers.pointerdown(at(40,50));
assert.deepEqual(timers.map(timer => timer.ms),[HOLD_MS]);
assert.ok(HOLD_MS >= 400 && HOLD_MS <= 700);
handlers.pointermove(at(44,55));  // a finger never stays quite still
hold();
assert.deepEqual(opened,[[40,"row"]]);
lift();  // lifting it does not press what is under it
assert.equal(prevented,1);
for (const cancel of [() => handlers.pointermove(at(40,64)),() => handlers.pointerup(at(40,50)),
    () => handlers.pointercancel(at(40,50)),() => handlers.contextmenu(at(40,50))]) {
  handlers.pointerdown(at(40,50));
  cancel();
  assert.equal(timers.length,0);
  lift();
}
handlers.pointerdown(at(40,50));
handlers.pointerdown(at(90,50,{isPrimary:false}));  // a second finger zooms
assert.equal(timers.length,0);
handlers.pointerdown(at(40,50,{pointerType:"mouse"}));
assert.equal(timers.length,0);
lift();
assert.deepEqual([opened.length,prevented],[1,1]);
"""
    )
    setup = PAGE[PAGE.index("function setupInspection()") : PAGE.index("function timingFact(")]
    assert 'rows.addEventListener("contextmenu",options);\n  onHold(rows,options);' in setup
    assert 'canvas.addEventListener("contextmenu",options);\n  onHold(canvas,options);' in PAGE
    # Holding must not select the text under the finger or offer to copy it.
    coarse = PAGE.split("@media (pointer: coarse) {\n    #rows tr[data-driver]", 1)[1].split(
        "}", 1
    )[0]
    assert "#tracked-cards article, #track-map" in coarse and "user-select: none" in coarse


def test_the_hint_names_the_gesture_that_the_device_has():
    _run_page_script(
        _DRIVER_DOM
        + r"""
let touch = false;
const window = {addEventListener(){}};
globalThis.matchMedia = query => ({matches:touch && query === "(pointer: coarse)"});
document.addEventListener = () => {};
for (const id of ["rows","driver-menu"]) $(id).addEventListener = () => {};
setupMapSelection = onHold = () => {};
for (const [coarse,hint] of [[false,"driver_hint"],[true,"driver_hint_touch"]]) {
  touch = coarse;
  setupInspection();
  assert.equal($("board-hint").textContent,hint);
}
"""
    )


def test_each_driver_has_one_letter_and_each_letter_is_released_alone():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const state={live:true,session:{mode:"race"},rows:[1,2,3,4,5].map(plid=>({
  plid,pos:plid,name:"Shared",entry_id:plid+100,lap:3
}))};
const shown = () => {
  drawTracking(state);
  assert.equal($("detail").hidden,!slots.A && !slots.B && !slots.C && !slots.D);
  return [comparisonSides.filter(side => !cardNode("card",side).hidden).join(""),
    $("tracked-cards").dataset.count,$("tracking-hint").hidden];
};
$("detail").hidden = true;
assert.deepEqual(shown(),["","0",false]);
comparisonSides.forEach((side,i)=>chooseSide(state,side,state.rows[i]));
assert.deepEqual(shown(),["ABCD","4",true]);
for (const [index,side] of comparisonSides.entries()) {
  for (const id of [1,2,3,4].filter(id=>id!==index+1)) {
    chooseSide(state,side,state.rows[id-1]);
    assert.equal(slots[side].id,index+1);
  }
}
chooseSide(state,"C",null);
assert.deepEqual(shown(),["ABD","3",true]);
assert.equal($("name-c").innerHTML+$("speed-c").innerHTML+$("body-c").innerHTML,"");
chooseSide(state,"D",state.rows[2]);
assert.deepEqual(shown(),["ABD","3",true]);
assert.equal(slots.D.id,3);
for (const side of "AB") chooseSide(state,side,null);
assert.deepEqual(shown(),["D","1",true]);
chooseSide(state,"D",null);
assert.deepEqual(shown(),["","0",false]);
"""
    )


@pytest.mark.parametrize("language", ["en", "es"])
def test_public_log_uses_one_localised_line_per_event_and_the_session_vocabulary(
    language, monkeypatch
):
    pytest.importorskip("PySide6")
    from lfs_telemetry.studio.i18n import _ES
    from lfs_telemetry.studio.widgets import observer_tab

    monkeypatch.setattr(observer_tab, "tr", lambda text: _ES[text] if language == "es" else text)
    labels = observer_tab.page_strings()
    labels["lang"] = language
    _run_page_script(
        _DRIVER_DOM
        + "T = "
        + json.dumps(labels)
        + r""";
const kinds = "fastest best lap split leader pit pit_exit stop penalty penalty_clear repairing repaired retired off_path contact object wall blue blue_clear yellow yellow_clear finish".split(" ");
for (const mode of ["race","practice","qualifying"]) {
  last = {session:{mode}};
  const line = (kind,extra={})=>logItem({name:"<Car>",kind,lap:4,value:71321,...extra});
  for (const kind of kinds) {
    const text = line(kind,{sector:2});
    assert.match(text,/^<li>.*&lt;Car&gt;.*<\/li>$/);
    assert.doesNotMatch(text,/undefined|NaN|log_|<Car>|\{\w+\}/);
  }
  const sessionBest = line("fastest");
  assert.match(sessionBest,/1:11.321/);
  assert.equal(sessionBest.includes("pole"),mode==="qualifying");
  assert.equal(/practice|práctica/.test(sessionBest),mode==="practice");
  assert.match(line("split",{sector:2,value:26781}),/S2.*26.781 s/);
  assert.match(line("penalty",{value:"<DT>"}),/&lt;DT&gt;/);
  assert.match(line("contact",{impact:"medium",closing_kmh:9.6}),/9[.,]6 km\/h/);
  assert.doesNotMatch(line("wall"),/km\/h/);
  assert.match(line("repaired",{zones:["fl"]}),/front left|delantera izquierda/);
  assert.doesNotMatch(line("finish",{value:null}),/P\d/);
  assert.equal(line("unreported"),"");
}
"""
    )


def test_log_highlights_filter_keeps_records_and_alerts_without_fetching_again():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const log = $("session-log");
logEntries = ["lap","split","fastest","best","penalty","pit"].map(kind=>({kind,name:kind}));
renderLog();
assert.equal(log.innerHTML.match(/<li>/g).length,6);
$("log-key").checked = true;
renderLog();
assert.equal(log.innerHTML.match(/<li>/g).length,4);
assert.match(log.innerHTML,/fastest.*best.*penalty.*pit/);
assert.doesNotMatch(log.innerHTML,/log_lap|log_split/);
$("log-key").checked = false;
renderLog();
assert.equal(log.innerHTML.match(/<li>/g).length,6);
"""
    )


def test_views_keep_public_choices_and_return_to_overview_when_engineer_is_unavailable():
    _run_page_script(
        _DRIVER_DOM
        + r"""
document.getElementById = id => {
  const node = element(id);
  node.addEventListener = (name,listener) => {
    const before = node[name];
    node[name] = event => { before?.(event); return listener(event); };
  };
  node.append = child => { child.parentElement = node; };
  return node;
};
const matchMedia = () => ({matches:false});
const tabs=["overview","map","driver"].map(view=>{
  const node=element(view+"-tab"); node.dataset={view}; return node;
});
$("views").querySelectorAll=()=>tabs;
document.querySelector = () => $("main");
setupWorkspace();
const cars=[1,2,3,4].map(plid=>({plid,pos:plid,name:"Driver "+plid,speed_kmh:170+plid}));
last={live:true,session:{track:"BL1",epoch:3,mode:"race"},rows:cars,me:{row:3,fuel_pct:44,tyres:[]}};
lastSeen=Date.now();
chooseSide(last,"A",cars[0]);
chooseSide(last,"B",cars[1]);
inspected=driverRef(last,cars[3]);
followed=driverRef(last,cars[2]);
drawBoard = state => {resolveDriver(state);drawTracking(state);};
drawHeader = refreshMap = drawWheels = ()=>{};
const cards = $("tracked-cards");
draw();
assert.equal(cards.parentElement,$("detail"));
assert.equal($("driver-times").innerHTML,"");  // General has nothing of the observed car alone
setView("driver");
assert.ok(!mapHidden()); // the engineer's page has the map beside the car
assert.match($("driver-times").innerHTML,/Driver 4/);
// The engineer reads the very same cards beside the observed car.
assert.equal(cards.parentElement,$("engineer-tracking"));
assert.match($("name-a").innerHTML,/P1.*Driver 1/);
Object.assign(cars[3],{penalty:"DT",yellow:true,events:{retired:true,incident:"wall"}});
draw();
assert.match($("driver-times").innerHTML,/class="penalty".*>DT</);
last.me=null;
draw();
assert.equal(workspace.dataset.view,"overview");
assert.equal(tabs[0].getAttribute("aria-pressed"),"true");
assert.ok(tabs[2].hidden && $("driver").hidden);
assert.equal($("driver-times").innerHTML,"");
assert.equal(cards.parentElement,$("detail"));
assert.match($("name-a").innerHTML,/P1.*Driver 1/);
for (const view of ["broadcast","map","overview"]) {
  setView(view);
  assert.ok(!mapHidden());
  assert.equal(cards.parentElement,$("detail"));
}
assert.deepEqual([slots.A.id,slots.B.id,inspected.id,followed.id],[1,2,4,3]);
"""
    )


def test_general_is_one_page_for_everybody_and_only_the_engineer_has_another():
    """A small screen shows one thing at a time, so there the map has a tab as well."""
    _run_page_script(
        _DRIVER_DOM
        + r"""
let small = false;
const matchMedia = query => { assert.equal(query,"(max-width: 1000px)"); return {matches:small}; };
const tabs=["overview","map","driver"].map(view=>{
  const node=element(view+"-tab"); node.dataset={view}; return node;
});
$("views").querySelectorAll=()=>tabs;
const offered = observed => {
  syncTabs(observed);
  const shown = tabs.filter(tab => !tab.hidden).map(tab => tab.dataset.view);
  assert.equal($("views").hidden,shown.length < 2);  // a single tab leads nowhere
  return shown;
};
assert.deepEqual(offered(false),["overview"]);
assert.deepEqual(offered(true),["overview","driver"]);
small = true;
assert.deepEqual(offered(false),["overview","map"]);
assert.deepEqual(offered(true),["overview","map","driver"]);
"""
    )
    # Nothing in the style tells the two roles apart in General.
    style = PAGE.split("<style>", 1)[1].split("</style>", 1)[0]
    rules = re.findall(r"([^{}]+)\{", re.sub(r"/\*.*?\*/", "", style, flags=re.DOTALL))
    engineer = [rule for rule in rules if "bc-engineer" in rule and "data-view=overview" in rule]
    assert engineer == []
    assert "#views [data-view" not in style


def test_the_enlarged_circuit_goes_back_to_the_view_it_was_opened_from():
    _run_page_script(
        _DRIVER_DOM
        + r"""
document.getElementById = id => {
  const node = element(id);
  node.addEventListener = (name,listener) => {
    const before = node[name];
    node[name] = event => { before?.(event); return listener(event); };
  };
  node.append = child => { child.parentElement = node; };
  return node;
};
const matchMedia = () => ({matches:false});
$("views").querySelectorAll = () => [];
document.querySelector = () => $("main");
T = {bc_enlarge:"Enlarge",bc_collapse:"Back"};
setupWorkspace();
const button = $("map-expand"), label = $("map-expand-label");
const state = () => [workspace.dataset.view,label.textContent,button.getAttribute("aria-expanded")];
assert.deepEqual(state(),["overview","Enlarge","false"]);
for (const view of ["driver","overview"]) {
  setView(view);
  button.click();
  assert.deepEqual(state(),["map","Back","true"]);
  setView("map");  // already there: it does not forget where it came from
  button.click();
  assert.deepEqual(state(),[view,"Enlarge","false"]);
}
"""
    )
    large = "main[data-view=map] #detail, main[data-view=driver] #timing,"
    assert large in PAGE  # the enlarged circuit has the standings beside it, not the cards
    # A small screen has a tab for the map: there the button would do the same.
    small = PAGE.split("@media (max-width: 1000px) {", 1)[1]
    assert "#map-expand { display: none; }" in small


def test_cards_only_write_what_changes_and_clear_with_the_signal_or_the_driver():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const rows = [1,2,3,4].map(n=>({plid:n,pos:n,name:"Driver <"+n,lap:2,speed_kmh:200+n,
  last_ms:70000+n,pace_3_ms:71000+n,best_ms:69000+n,gap_s:n/10,
  current_sectors:[{ms:36000+n}],sectors:[{ms:38000+n},{ms:32000+n}]}));
const state = {live:true,session:{track:"BL1",epoch:2,mode:"race",sectors:2},rows,me:null};
rows[1].penalty = "DT";
chooseSide(state,"B",rows[1]);
chooseSide(state,"D",rows[3]);
drawTracking(state);
assert.match($("name-b").innerHTML,/P2.*Driver &lt;2/);
assert.match($("status-b").innerHTML,/DT/);
assert.equal($("speed-b").innerHTML,"202 <small>km/h</small>");
assert.match($("body-b").innerHTML,/1:10\.002.*1:11\.002.*1:09\.002.*36\.002.*32\.002/);
const parts = ["name","status","speed","body"];
const writes = () => parts.map(part => $(part+"-b").writes);
const before = writes();
drawTracking(state);
assert.deepEqual(writes(),before);
rows[1].speed_kmh = 190;
drawTracking(state);
assert.deepEqual(writes(),before.map((n,i) => parts[i] === "speed" ? n+1 : n));
// The last times stay without a signal, the live speed does not.
drawTracking({...state,live:false});
assert.equal($("speed-d").innerHTML,"— <small>km/h</small>");
assert.match($("body-d").innerHTML,/1:10\.004/);
assert.equal($("status-b").innerHTML,"");
// Whoever takes over a player number does not take over its card.
const reused = {...state,rows:rows.map(r=>r.plid === 2 ? {...r,name:"New"} : r)};
resolveDriver(reused);
drawTracking(reused);
assert.equal($("tracked-cards").dataset.count,"1");
assert.deepEqual([$("card-b").hidden,$("card-d").hidden],[true,false]);
assert.deepEqual(parts.map(part => $(part+"-b").innerHTML),["","","",""]);
"""
    )


def test_actions_clear_immediately_on_rewind_or_session_change_even_during_a_slow_poll():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const log=$("session-log");
workspace={dataset:{view:"overview"}};
const matchMedia = () => ({matches:false});
const stateAt = (epoch,ms,revision) => ({session:{track:"SO4",mode:"race",epoch,
  replay:true,replay_ms:ms},event_revision:revision});
const result = (revision,name) => ({revision,events:[{name,kind:"lap",value:70000,lap:2}]});
(async()=>{
  last=stateAt(1,90500,1);
  json=async()=>result(1,"Later");
  await syncLog(1);
  assert.match(log.innerHTML,/Later/);
  last=stateAt(1,91000,2);
  let release;
  json=()=>new Promise(resolve=>{release=resolve});
  const slow=syncLog(2);
  last=stateAt(1,80000,3);
  json=async()=>result(3,"Earlier");
  const rewind=syncLog(3);
  assert.doesNotMatch(log.innerHTML,/Later/);
  await rewind;
  assert.match(log.innerHTML,/Earlier/);
  release(result(2,"Outdated"));
  await slow;
  assert.match(log.innerHTML,/Earlier/);
  assert.doesNotMatch(log.innerHTML,/Outdated/);
  last=stateAt(2,95000,4);
  json=async()=>result(4,"NewRace");
  const restart=syncLog(4);
  assert.doesNotMatch(log.innerHTML,/Earlier/);
  await restart;
  assert.match(log.innerHTML,/NewRace/);
})().catch(error=>{console.error(error);process.exitCode=1});
"""
    )


def test_history_only_fetches_a_changed_visible_log_and_rejects_late_answers():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const log=$("session-log");
T={log_penalty:"receives a penalty ({penalty})",log_fastest:"fastest {time}"};
workspace={dataset:{view:"driver"}};
let small = true;
const matchMedia = () => ({matches:small});
let count=0;
last={event_revision:3};
json=async path=>{
  count++; assert.equal(path,"events.json");
  return {revision:3,events:[{lap:4,name:"<R>",kind:"penalty",value:"<DT>"}]};
};
(async()=>{
  await syncLog(3);assert.equal(count,0);  // a small screen shows the map in its own tab
  small=false;workspace.dataset.view="overview";
  await Promise.all([syncLog(3),syncLog(3)]);
  await syncLog(3);
  assert.equal(count,1);
  assert.match(log.innerHTML,/&lt;R&gt;.*&lt;DT&gt;/);
  assert.doesNotMatch(log.innerHTML,/<R>|<DT>/);
  last.event_revision=4;
  await syncLog(4);
  assert.equal(logRevision,3);
  json=async()=>({revision:4,events:[{name:"A",kind:"fastest",value:71501,lap:3}]});
  await syncLog(4);
  assert.match(log.innerHTML,/1:11.501/);
  assert.doesNotMatch(log.innerHTML,/DT/);
  assert.equal(logRevision,4);
  await syncLog(0);
  assert.match(log.innerHTML,/log_empty/);
})().catch(error=>{console.error(error);process.exitCode=1;});
"""
    )
