"""Browser behaviour for Observer highlights, comparisons and inline history."""

import json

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


def test_estimated_battle_and_measured_progress_are_distinct():
    _run_page_script(
        _DRIVER_DOM
        + r"""
T = {grid:"Grid P{pos}",h_lap:"Lap",finish:"Finish",h_sector:"S{n}",trace:"Gap to P{pos}"};
const a = {pos:4,plid:4,name:"A"}, b = {pos:5,plid:5,name:"B",grid_pos:7,int_s:0.69,
  trace:[[3,0,623],[4,1,571]]};
const state = {live:true,session:{mode:"race"},rows:[a,b],
               battles:[{front:4,rear:5,gap_ms:690,change_ms:-52}]};
const {fronts, intervals} = battleRows(state);
assert.deepEqual([...fronts],[4]);
assert.deepEqual([...intervals.keys()],[5]);
assert.match(intervals.get(5),/>≈ 0.69<span class="battle-change good">Δ −0.052/);
assert.match(intervals.get(5),/P4 A .* P5 B/);
assert.match(intervalTrace(state,b),/Gap to P4.*0.623 s.*polyline.*0.571 s.*Lap 4 · S1.*−0.052 s/);
assert.doesNotMatch(intervalTrace(state,b),/0.690/);
assert.equal(intervalTrace(state,{...b,trace:[[4,1,571]]}),"");
assert.equal(intervalTrace({...state,live:false},b),"");
assert.equal(intervalTrace(state,{...b,pit:true}),"");
assert.match(gridDelta(b),/up.*Grid P7.*\+2/);
assert.match(gridDelta({...b,pos:9}),/down.*−2/);
assert.equal(gridDelta(a),"");
assert.equal(gridDelta({...b,pos:7}),"");
"""
    )


def test_standings_connect_trains_and_separate_battles_without_replacing_name_buttons():
    # A highlighted interval must inherit the official trend colour from its cell.
    assert ".int:not(.good,.bad) .battle-interval" in PAGE
    _run_page_script(
        _DRIVER_DOM
        + r"""
syncComparison = () => {};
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
const members = kind => body.children.filter(tr=>tr.classList.contains(kind)).map(t=>t.dataset.driver);
assert.deepEqual(members("battle-front"),[1,2,4]);
assert.deepEqual(members("battle-rear"),[2,3,5]);
const cell = (i,cls) => boardCars.get(i).cells.find(td=>td.className===cls);
assert.match(cell(2,"int").innerHTML,/&lt;1&gt;.*&lt;2&gt;/);
assert.match(cell(3,"int").innerHTML,/>\+0.400<span class="battle-change bad">Δ \+0.012/);
assert.doesNotMatch(cell(5,"int").innerHTML,/battle-change|undefined|NaN/);
assert.doesNotMatch(cell(4,"int").innerHTML,/battle-/);
const button = cell(2,"name").firstElementChild;
assert.equal(button.type,"button");
assert.equal(button.getAttribute("aria-controls"),"track-map");
assert.equal(button.getAttribute("aria-pressed"),"false");
rows[1].int_change_ms = -18;
rows[2].int_change_ms = 12;
drawBoard(state);
assert.match(cell(2,"int good").innerHTML,/battle-interval.*>\+0.400<span class="battle-change good"/s);
assert.match(cell(3,"int bad").innerHTML,/battle-interval.*>\+0.400<span class="battle-change bad"/s);
assert.match(cell(5,"int").innerHTML,/battle-interval/);
drawBoard({...state,live:false});
assert.deepEqual(members("battle-front"),[]);
assert.deepEqual(members("battle-rear"),[]);
assert.equal(cell(2,"name").firstElementChild,button);
assert.equal(cell(2,"int").innerHTML,"+0.400");
assert.equal(battleRows({...state,session:{mode:"qualifying"}}).intervals.size,0);
assert.equal(battleRows({...state,rows:[rows[0],rows[2]]}).intervals.size,0);
"""
    )


def test_card_positions_show_records_and_current_progress_without_rebuilding_the_picker():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const a = {plid:1,pos:1,name:"<A>",best_ms:60100,fastest:true,progress:"bad"};
const b = {plid:2,pos:2,name:"B",name_runs:[[2,"B"]],best_ms:60300,progress:"pb"};
const state = {live:true,session:{mode:"qualifying",sectors:2},rows:[a,b]};
for (const id of ["pair-a","pair-b","map-follow","camera-driver"]) {
  const select = $(id);
  select.id = id;
  select.nextElementSibling = element(Symbol());
  select.nextElementSibling.classList.toggle("driver-caption",true);
}
const caption = id => $(id).nextElementSibling.innerHTML;
chooseSide(state,"A",a); chooseSide(state,"B",b);
workspace = {dataset:{view:"overview"}};
const render = () => syncComparison(state,resolveDriver(state));
render();
assert.match(caption("pair-a"),/timing-place fastest losing.*>P1<\/span> &lt;A&gt;/);
assert.match(caption("pair-b"),/timing-place gaining.*>P2<\/span> <span class="lfs-ink c2">B/);
assert.doesNotMatch($("pair-a").innerHTML,/timing-place/);
const writes = $("pair-a").writes;
workspace.dataset.view = "cards";
a.progress = "pb"; b.progress = "";
render();
assert.match(caption("pair-a"),/timing-place fastest gaining/);
assert.equal(caption("pair-b"),"P2 "+paintedName(b));
assert.equal($("pair-a").writes,writes);
for (const id of ["map-follow","camera-driver"]) {
  syncSelector(state,$(id),slots.A,null);
  assert.doesNotMatch(caption(id),/timing-place/);
}
state.live = false;
render();
assert.match(caption("pair-a"),/timing-place fastest"/);
assert.doesNotMatch(caption("pair-a"),/gaining|losing/);
chooseSide(state,"A",null);
render();
assert.equal(caption("pair-a"),"");
"""
    )


def test_comparison_cards_keep_the_same_lap_and_sector_colours_on_both_sides():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const a = {plid:1,pos:1,lap:4,best_ms:60000,last_ms:61000,fastest:true,
  best_lap_sectors_ms:[19000,21000,20000],current_sectors:[{ms:18900},{ms:21300}]};
const b = {plid:2,pos:2,lap:4,best_ms:61000,last_ms:61000,
  best_lap_sectors_ms:[19000,21000,21000],current_sectors:[{ms:18700,mark:2},{ms:21400}]};
const state = {live:true,session:{mode:"race",sectors:3},rows:[a,b]};
for (const side of ["A","B"]) {
  const other = opposite(side);
  const record = comparedReadings(state,side,a,[{key:other,car:b}]);
  const personal = comparedReadings(state,other,b,[{key:side,car:a}]);
  assert.match(record,/<td class="bad">1:01.000.*<td class="fastest">1:00.000/);
  assert.match(record,/<td class=" pb">18.900.*<td class=" bad">21.300/);
  assert.match(personal,/<td class="pb">1:01.000/);
  assert.match(personal,/<td class=" fastest">18.700.*<td class=" bad">21.400/);
  assert.match(record,/class="bad">\+0.200.*class="good">−0.100/);
  assert.match(personal,/class="good">−0.200.*class="bad">\+0.100/);
}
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
const car = (id, ms) => ({plid:id,pos:id,name:"<"+id+">",lap:3,last_ms:ms,
  checkpoint:[3,2,ms+140000],current_sectors:[{ms:ms/2}]});
const a=car(1,71000), b=car(2,70500), c=car(3,70750);
const state={live:true,session:{mode:"race",track:"BL1",epoch:7,sectors:2},rows:[a,b,c],me:{row:0}};
const camera=followed=driverRef(state,a);
chooseSide(state,"A",b);
chooseSide(state,"B",c);
assert.equal(resolveDriver(state),null);
inspected=driverRef(state,c);
assert.equal(resolveDriver(state),c);
assert.equal(followed,camera);
assert.deepEqual(comparisonSectors(state,b,c).map(p=>p?.delta??null),[-0.125,null]);
assert.match(commonPoint(state,b,c),/−0.250 s/);
const past={...b,checkpoint:[3,1,160571]};
const further={...a,prior_clocks:[[3,1,160000]]};
assert.match(commonPoint(state,past,further),/\+0.571 s/);
assert.match(commonPoint(state,further,past),/−0.571 s/);
assert.equal(commonPoint(state,past,c),"");
assert.equal(commonPoint({...state,live:false},past,further),"");
assert.equal(commonPoint(state,{...past,pit:true},further),"");
assert.equal(commonPoint(state,b,{...c,checkpoint:[3,1,160000]}),"");
assert.equal(commonPoint({...state,session:{mode:"qualifying"}},b,c),"");
assert.equal(resolveDriver({...state,rows:[c,b,a],me:{row:2}}),c);
assert.equal(slots.B.id,3);
assert.equal(followed,camera);
for (const rows of [[a,b],[a,b,{...c,name:"New driver"}],[a,b,{...c,lap:1}]]) {
  chooseSide(state,"B",c);
  inspected=driverRef(state,c);
  assert.equal(resolveDriver({...state,rows}),null);
  assert.equal(slots.A.id,2);
  assert.equal(slots.B,null);
  assert.equal(versusObserved.B,true);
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


def test_driver_cards_show_opposite_differences_and_independent_local_references():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const car = (id,name,ms,speed) => ({
  plid:id,pos:id,name,speed_kmh:speed,lap:4,last_ms:ms,best_ms:ms-250,pace_3_ms:ms+140,
  current_sectors:[{ms:ms-37000}],sectors:[{ms:ms-32000},{ms:32000}],events:{}
});
const own=car(1,"A<1",71000,192), a=car(2,"B>2",70850,198), b=car(3,"C",71200,199);
const me={row:0, speed_kmh:192, gear:"5", speed_delta_kmh:-2,lap_ms:39280,delta_ms:16,
          fuel_pct:14,tyres:[{corner:"FL",temp_c:97,delta_c:1,active:["spin"]}]};
const state={live:true,session:{track:"BL1",epoch:2,mode:"race",sectors:2},rows:[own,a,b],me};
const show = () => {syncComparison(state,resolveDriver(state));drawDriver(state);};
for (const mode of ["race","practice","qualifying"]) {
  state.session.mode=mode;
  followed=driverRef(state,own);
  chooseSide(state,"A",a);
  chooseSide(state,"B",b);
  inspected=driverRef(state,own);
  show();
  assert.ok($("cards-intro").hidden);
  assert.match($("body-a").innerHTML,/Δ B.*−0.350.*Δ Obs.*−0.150/);
  assert.match($("body-b").innerHTML,/Δ A.*\+0.350.*Δ Obs.*\+0.200/);
  assert.match($("speed-a").innerHTML,/198.*Δ B.*−1.*Δ Obs.*\+6/);
  assert.match($("speed-b").innerHTML,/199.*Δ A.*\+1.*Δ Obs.*\+7/);
  assert.match($("pair-a").innerHTML,/B&gt;2/);
  assert.match($("pair-b").innerHTML,/A&lt;1/);
  assert.match($("pair-a").innerHTML,/value="3" disabled/);
  assert.match($("pair-b").innerHTML,/value="2" disabled/);
  assert.match(comparisonBadge(2),/>A<\/span>/);
  assert.match(comparisonBadge(3),/>B<\/span>/);
  assert.equal(comparisonBadge(1),"");
  assert.equal($("air-FL").textContent,"97°");
  assert.match($("driver-times").innerHTML,/A&lt;1.*192.*1:11.000/);
  assert.match($("driver-extras").innerHTML,/14[.,]0 %/);
  versusObserved.A=false;
  show();
  assert.doesNotMatch($("body-a").innerHTML,/Δ Obs/);
  assert.match($("body-b").innerHTML,/Δ Obs/);
  versusObserved.B=false;
  show();
  assert.doesNotMatch($("body-b").innerHTML,/Δ Obs/);
  assert.match($("body-b").innerHTML,/Δ A/);
  assert.equal(followed.id,1);
  assert.equal(inspected.id,1);
  chooseSide(state,"A",b);
  assert.equal(slots.A.id,2); // cannot compare the same driver twice
  chooseSide(state,"B",own);
  show();
  assert.ok($("obs-a").hidden && $("obs-b").hidden);
  assert.doesNotMatch($("body-b").innerHTML,/Δ Obs/);
  for (const side of "AB") chooseSide(state,side,null);
}
"""
    )


def test_public_mode_uses_the_same_space_for_one_card_and_two():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const a={plid:3,pos:1,lap:4,name:"First",speed_kmh:213};
const b={plid:2,pos:2,lap:2,name:"Second",speed_kmh:220};
const c={plid:1,pos:3,lap:3,name:"Third",speed_kmh:211};
for (const mode of ["race","qualifying","practice"]) {
  const state={live:true,session:{track:"BL1",epoch:7,mode},rows:[a,b,c],me:null};
  const show = () => {syncComparison(state,resolveDriver(state));drawDriver(state);};
  chooseSide(state,"B",a);
  show();
  assert.ok($("card-a").hidden && !$("card-b").hidden);
  assert.match($("body-b").innerHTML,/class="times"/);
  assert.doesNotMatch($("body-b").innerHTML,/matchup|Δ A|Δ Obs/);
  chooseSide(state,"A",b);
  show();
  assert.ok(!$("card-a").hidden && !$("card-b").hidden);
  assert.equal($("driver").hidden,true);
  assert.ok($("obs-a").hidden && $("obs-b").hidden && $("view-car").hidden);
  assert.match($("speed-a").innerHTML,/220.*Δ B.*\+7/);
  assert.match($("speed-b").innerHTML,/213.*Δ A.*−7/);
  chooseSide(state,"A",c);
  show();
  assert.match($("speed-b").innerHTML,/213.*Δ A.*\+2/);
  assert.equal($("driver-extras").innerHTML,"");
  chooseSide(state,"B",null);
  show();
  assert.equal($("body-b").innerHTML,"");
  assert.match($("body-a").innerHTML,/class="times"/);
  assert.doesNotMatch($("body-a").innerHTML,/matchup/);
  chooseSide(state,"A",null);
}
"""
    )


def test_comparison_handles_asynchronous_finish_and_incomplete_timing():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const s=ms=>({ms});
const own={plid:1,pos:1,lap:7,current_sectors:[s(13000)],sectors:[s(16000),s(18000)]};
const other={plid:2,pos:2,lap:6,current_sectors:[s(16120)],sectors:[s(15750),s(17800)]};
const state={live:true,session:{mode:"race",sectors:2},rows:[own,other],me:{row:0}};
const html=comparedReadings(state,"A",own,[{key:"B",car:other}]);
const reverse=comparedReadings(state,"B",other,[{key:"A",car:own}]);
assert.match(html,/13.000.*16.000 − 16.120 s.*previous-sector.*−0.120/);
assert.match(reverse,/16.120 − 16.000 s.*previous-sector.*\+0.120/);
assert.doesNotMatch(html+reverse,/3.120|undefined|NaN/);
for (const change of [{pit:true},{finished:true},{lap:4},{events:{retired:true}}]) {
  const changed = {...other,...change};
  const panel=comparedReadings(state,"A",own,[{key:"B",car:changed}]);
  assert.doesNotMatch(panel,/−0.120/);
  assert.doesNotMatch(comparedReadings(state,"B",changed,[{key:"A",car:own}]),/\+0.120/);
}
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
const matchMedia = () => ({matches:false});
workspace = {dataset:{view:"overview"}};
const tabs=["overview","map","cards","driver"].map(view=>{
  const node=element(view+"-tab"); node.dataset={view}; return node;
});
$("views").querySelectorAll=()=>tabs;
const cars=[1,2,3,4].map(plid=>({plid,pos:plid,name:"Driver "+plid,speed_kmh:170+plid}));
last={live:true,session:{track:"BL1",epoch:3,mode:"race"},rows:cars,me:{row:3,fuel_pct:44}};
lastSeen=Date.now();
chooseSide(last,"A",cars[0]);
chooseSide(last,"B",cars[1]);
inspected=driverRef(last,cars[3]);
followed=driverRef(last,cars[2]);
drawBoard = state => syncComparison(state,resolveDriver(state));
drawHeader = refreshMap = ()=>{};
draw();
assert.match($("driver-brief").innerHTML,/Driver 4.*44/);
assert.equal($("driver-times").innerHTML,"");
setView("cards");
assert.ok(mapHidden());
assert.match($("body-a").innerHTML,/Δ B.*Δ Obs/);
setView("map");
assert.ok(!mapHidden());
setView("driver");
assert.ok(!mapHidden()); // desktop engineer panel shares the page with the map
assert.match($("driver-times").innerHTML,/Driver 4/);
last.me=null;
draw();
assert.equal(workspace.dataset.view,"overview");
assert.equal(tabs[0].getAttribute("aria-pressed"),"true");
assert.ok($("view-car").hidden && $("driver").hidden);
assert.equal($("driver-brief").innerHTML+$("driver-times").innerHTML,"");
setView("cards");
assert.doesNotMatch($("body-a").innerHTML,/Δ Obs/);
assert.deepEqual([slots.A.id,slots.B.id,inspected.id,followed.id],[1,2,4,3]);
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
workspace={dataset:{view:"cards"}};
const matchMedia = () => ({matches:false});
let count=0;
last={event_revision:3};
json=async path=>{
  count++; assert.equal(path,"events.json");
  return {revision:3,events:[{lap:4,name:"<R>",kind:"penalty",value:"<DT>"}]};
};
(async()=>{
  await syncLog(3);assert.equal(count,0);
  workspace.dataset.view="overview";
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
