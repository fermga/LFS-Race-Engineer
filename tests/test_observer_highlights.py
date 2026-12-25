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
assert.deepEqual([...battlePairs(state)],[{front:a,rear:b,gap:"≈ 0.69",change:-52}]);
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


def test_standings_keep_only_penalties_and_retirements_without_replacing_name_buttons():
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


def test_card_positions_show_records_and_current_progress_without_rebuilding_the_picker():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const a = {plid:1,pos:1,name:"<A>",best_ms:60100,fastest:true,progress:"bad"};
const b = {plid:2,pos:2,name:"B",name_runs:[[2,"B"]],best_ms:60300,progress:"pb"};
const c = {plid:3,pos:3,name:"<C>",best_ms:60500,progress:"pb"};
const d = {plid:4,pos:4,name:"D",name_runs:[[6,"D"]],best_ms:61100,progress:"bad"};
const state = {live:true,session:{mode:"qualifying",sectors:2},rows:[a,b,c,d]};
for (const id of ["pair-a","pair-b","pair-c","pair-d","map-follow","camera-driver"]) {
  const select = $(id);
  select.id = id;
  select.nextElementSibling = element(Symbol());
  select.nextElementSibling.classList.toggle("driver-caption",true);
}
const caption = id => $(id).nextElementSibling.innerHTML;
chooseSide(state,"A",a); chooseSide(state,"B",b);
chooseSide(state,"C",c); chooseSide(state,"D",d);
workspace = {dataset:{view:"overview"}};
const render = () => syncComparison(state,resolveDriver(state));
render();
assert.match(caption("pair-a"),/timing-place fastest losing.*>P1<\/span> &lt;A&gt;/);
assert.match(caption("pair-b"),/timing-place gaining.*>P2<\/span> <span class="lfs-ink c2">B/);
assert.match(caption("pair-c"),/timing-place gaining.*>P3<\/span> &lt;C&gt;/);
assert.match(caption("pair-d"),/timing-place losing.*>P4<\/span> <span class="lfs-ink c6">D/);
assert.doesNotMatch($("pair-a").innerHTML,/timing-place/);
const writes = $("pair-a").writes;
workspace.dataset.view = "cards";
a.progress = "pb"; b.progress = "";
render();
assert.match(caption("pair-a"),/timing-place fastest gaining/);
assert.equal(caption("pair-b"),"P2 "+paintedName(b));
assert.equal($("pair-a").writes,writes);
for (const id of ["map-follow","camera-driver"]) {
  syncSelector(state,$(id),slots.A,[]);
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


def test_comparison_cards_keep_the_same_lap_and_sector_colours_in_all_four_slots():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const a = {plid:1,pos:1,lap:4,best_ms:60000,last_ms:61000,fastest:true,
  best_lap_sectors_ms:[19000,21000,20000],current_sectors:[{ms:18900},{ms:21300}]};
const b = {plid:2,pos:2,lap:4,best_ms:61000,last_ms:61000,
  best_lap_sectors_ms:[19000,21000,21000],current_sectors:[{ms:18700,mark:2},{ms:21400}]};
const state = {live:true,session:{mode:"race",sectors:3},rows:[a,b]};
for (const [side,other] of [["A","B"],["B","A"],["C","D"],["D","C"]]) {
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


def test_driver_cards_show_opposite_differences_and_leave_the_observed_driver_alone():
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
  assert.match($("body-a").innerHTML,/Δ B.*−0.350/);
  assert.match($("body-b").innerHTML,/Δ A.*\+0.350/);
  assert.match($("speed-a").innerHTML,/198.*Δ B.*−1/);
  assert.match($("speed-b").innerHTML,/199.*Δ A.*\+1/);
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
  assert.equal(followed.id,1);
  assert.equal(inspected.id,1);
  chooseSide(state,"A",b);
  assert.equal(slots.A.id,2); // cannot compare the same driver twice
  chooseSide(state,"B",own);
  show();
  assert.match($("body-b").innerHTML,/Δ A.*\+0.150/);
  for (const side of "ABCD") chooseSide(state,side,null);
}
"""
    )


def test_tracking_controls_address_one_card_each_in_the_rendered_page():
    markup = PAGE.split("<script>", 1)[0]
    for side in "abcd":
        for control in ("activate", "pair", "card", "name", "speed", "body", "menu", "tracked"):
            assert markup.count(f'id="{control}-{side}"') == 1
        assert f'aria-controls="card-{side}"' in markup
        assert f'aria-labelledby="pair-{side}"' in markup
        assert markup.count(f'data-action="{side.upper()}"') == 1


def test_a_single_tracked_car_has_no_comparison_whichever_letter_it_takes():
    _run_page_script(
        _DRIVER_DOM
        + r"""
document.getElementById = id => {
  const node = element(id);
  node.addEventListener = (name,listener) => node[name] = listener;
  return node;
};
T = {cards:"Seguimiento"};
setupWorkspace();
workspace.dataset.view = "cards";
const own = {plid:1,pos:1,lap:2,name:"Local",speed_kmh:200,last_ms:71000};
const tracked = {plid:2,pos:2,lap:2,name:"Other",speed_kmh:205,last_ms:70800};
const next = {plid:3,pos:3,lap:2,name:"Next",speed_kmh:204,last_ms:71300};
last={live:true,session:{track:"BL1",epoch:2,mode:"race"},rows:[own,tracked,next],me:null};
lastSeen=Date.now();
draw = () => syncComparison(last,resolveDriver(last));
assert.equal($("view-cards").textContent,"Seguimiento");
for (const side of "ABCD") {
  const body=cardNode("body",side), speed=cardNode("speed",side), pair=cardNode("pair",side);
  draw();
  for (const [id,kmh] of [["2","205"],["3","204"]]) {
    pair.value=id; pair.change();
    assert.equal(slots[side].id,Number(id));
    assert.match(body.innerHTML,/class="times"/);
    assert.ok(speed.innerHTML.includes(kmh));
    assert.doesNotMatch(body.innerHTML+speed.innerHTML,/matchup|Δ/);
  }
  pair.value=""; pair.change();
  assert.equal(slots[side],null);
}
"""
    )


def test_compact_tracking_keeps_live_readings_and_restores_the_same_comparisons():
    _run_page_script(
        _DRIVER_DOM
        + r"""
document.getElementById = id => {
  const node = element(id);
  node.addEventListener = (name,listener) => node[name] = listener;
  return node;
};
T = {cards_compact:"Compact view"};
setupWorkspace();
workspace.dataset.view = "cards";
const rows = [1,2,3,4,5].map(n=>({plid:n,pos:n,name:"Driver "+n,lap:2,
  speed_kmh:200+n,last_ms:70000+n,pace_3_ms:71000+n,best_ms:69000+n,
  current_sectors:[{ms:36000+n}],sectors:[{ms:38000+n},{ms:32000+n}]}));
last = {live:true,session:{track:"BL1",epoch:2,mode:"race",sectors:2},rows,me:null};
lastSeen = Date.now();
draw = () => syncComparison(last,resolveDriver(last));
draw();
const compact = $("cards-compact");
assert.ok(compact.hidden);
for (const [i,side] of comparisonSides.entries()) chooseSide(last,side,rows[i]);
rows[3].penalty="DT";
draw();
assert.ok(!compact.hidden);
assert.match($("body-d").innerHTML,/Δ A.*Δ B.*Δ C/);
compact.click();
assert.equal(compact.getAttribute("aria-pressed"),"true");
assert.ok($("detail-body").classList.contains("compact"));
assert.match($("body-d").innerHTML,/DT.*1:10\.004.*1:11\.004.*1:09\.004.*36\.004.*32\.004/);
assert.doesNotMatch($("body-d").innerHTML,/comparison|Δ/);
assert.doesNotMatch($("speed-d").innerHTML,/Δ/);
rows[3].last_ms=68999;
draw();
assert.match($("body-d").innerHTML,/1:08\.999/);
workspace.dataset.view="overview";
draw();
assert.ok(!$("detail-body").classList.contains("compact"));
assert.match($("brief-d").innerHTML,/1:08\.999/);
workspace.dataset.view="cards";
draw();
compact.click();
assert.match($("body-d").innerHTML,/Δ A.*Δ B.*Δ C/);
assert.equal(slots.D.id,4);
"""
    )


def test_only_explicit_card_navigation_scrolls_the_tracking_pane_past_the_sticky_pickers():
    _run_page_script(
        _DRIVER_DOM
        + r"""
workspace = {dataset:{view:"cards"},scrollTop:35};
const pane = $("detail"), head = $("slot-selectors"), card = $("card-d");
Object.assign(pane,{scrollTop:0,scrollHeight:1700,clientHeight:600,
  getBoundingClientRect:()=>({top:100,bottom:700})});
head.offsetHeight=90;
const getComputedStyle = node => ({position:node===head ? "sticky" : "static"});
card.getBoundingClientRect=()=>({top:930-pane.scrollTop,bottom:1310-pane.scrollTop});
revealTracked("D");
assert.equal(pane.scrollTop,0);
slots.D={id:4};
revealTracked("D");
assert.equal(pane.scrollTop,734);
assert.equal(workspace.scrollTop,35);
pane.scrollTop=650;
revealTracked("D");
assert.equal(pane.scrollTop,650);
workspace.dataset.view="overview";
pane.scrollTop=0;
revealTracked("D");
assert.equal(pane.scrollTop,0);
"""
    )


def test_four_distinct_cards_compare_all_times_sectors_and_speeds():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const sides = Array.from("ABCD");
const car = n => ({
  plid:n,entry_id:100+n,pos:n,name:"Driver "+n,lap:7,speed_kmh:190+n*3,
  last_ms:70000+n*125,pace_3_ms:70000+n*250,best_ms:69000+n*75,
  current_sectors:[{ms:36000+n*10}],sectors:[{ms:38000+n*120},{ms:32000+n*5}]
});
const cars = {A:car(2),B:car(4),C:car(1),D:car(3)};
const state = {live:true,session:{mode:"race",sectors:2},rows:[cars.C,cars.A,cars.D,cars.B,car(5)]};
const show = () => syncComparison(state,resolveDriver(state));
const ms = n => (n>0 ? "+" : "−") + (Math.abs(n)/1000).toFixed(3);
const comparisonRows = html => Array.from(
  html.matchAll(/<tr class="comparison">([\s\S]*?)<\/tr>/g), m=>m[1].replace(/<[^>]+>/g," ")
);
for (const mode of ["race","practice","qualifying"]) {
  state.session.mode=mode;
  for (const side of sides) chooseSide(state,side,cars[side]);
  show();
  for (const side of sides) {
    const current=cars[side], others=sides.filter(k=>k!==side);
    assert.deepEqual(references(side,cars).map(ref=>ref.key),others);
    const rows=comparisonRows(cardNode("body",side).innerHTML);
    assert.equal(rows.length,2*others.length);
    const speed=cardNode("speed",side).innerHTML.replace(/<[^>]+>/g,"");
    for (const key of others) {
      const diff=current.plid-cars[key].plid;
      const matches=rows.filter(row=>row.includes("Δ "+key));
      assert.equal(matches.length,2);
      const values = row => row.match(/[+−]\d+\.\d{3}/g);
      assert.deepEqual(values(matches[0]),[125,250,75].map(scale=>ms(diff*scale)));
      assert.deepEqual(values(matches[1]),[10,5].map(scale=>ms(diff*scale)));
      assert.ok(speed.includes("Δ "+key+" "+(diff>0?"+":"−")+Math.abs(diff*3)));
    }
    assert.ok(!speed.includes("Δ "+side));
  }
  for (const side of sides) chooseSide(state,side,null);
}
"""
    )


def test_comparison_excludes_all_other_assignments_and_releases_only_the_cleared_one():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const sides=Array.from("ABCD");
const state={live:true,session:{mode:"race"},rows:[1,2,3,4,5].map(plid=>({
  plid,pos:plid,name:"Shared",entry_id:plid+100,lap:3
}))};
const show=()=>syncComparison(state,resolveDriver(state));
sides.forEach((side,i)=>chooseSide(state,side,state.rows[i]));
show();
assert.equal($("detail-body").dataset.count,"4");
const disabled = side => Array.from(
  cardNode("pair",side).innerHTML.matchAll(/value="(\d+)" disabled/g), match=>Number(match[1])
);
for (const [index,side] of sides.entries()) {
  const taken = [1,2,3,4].filter(id=>id!==index+1);
  assert.deepEqual(disabled(side),taken);
  for (const id of taken) {
    chooseSide(state,side,state.rows[id-1]);
    assert.equal(slots[side].id,index+1);
  }
}
chooseSide(state,"C",null);
show();
assert.equal($("detail-body").dataset.count,"3");
assert.ok($("card-c").hidden && $("cards-intro").hidden);
assert.deepEqual(disabled("D"),[1,2]);
assert.deepEqual(disabled("C"),[1,2,4]);
chooseSide(state,"D",state.rows[2]);
show();
assert.deepEqual(disabled("B"),[1,3]);
assert.deepEqual(disabled("C"),[1,2,3]);
for (const side of "AB") chooseSide(state,side,null);
show();
assert.equal($("cards-intro").hidden,true);
assert.equal($("card-d").hidden,false);
assert.equal($("detail-body").dataset.count,"1");
assert.match($("body-d").innerHTML,/class="times"/);
assert.doesNotMatch($("body-d").innerHTML,/matchup|Δ/);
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
  assert.doesNotMatch($("body-b").innerHTML,/matchup|Δ/);
  chooseSide(state,"A",b);
  show();
  assert.ok(!$("card-a").hidden && !$("card-b").hidden);
  assert.equal($("driver").hidden,true);
  assert.ok($("view-car").hidden);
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
Object.assign(cars[3],{penalty:"DT",yellow:true,events:{retired:true,incident:"wall"}});
draw();
assert.match($("driver-brief").innerHTML,/class="penalty".*>DT</);
assert.doesNotMatch($("driver-brief").innerHTML,/notice|chip|row-signals/);
Object.assign(cars[3],{penalty:"",yellow:false,events:{}});
draw();
assert.doesNotMatch($("driver-brief").innerHTML,/penalty/);
assert.equal($("driver-times").innerHTML,"");
setView("driver");
assert.ok(!mapHidden()); // desktop engineer panel shares the page with the map
assert.match($("driver-times").innerHTML,/Driver 4/);
assert.match($("tracked-a").innerHTML,/P1.*Driver 1/);
last.me=null;
draw();
assert.equal(workspace.dataset.view,"overview");
assert.equal(tabs[0].getAttribute("aria-pressed"),"true");
assert.ok($("view-car").hidden && $("driver").hidden);
assert.equal($("driver-brief").innerHTML+$("driver-times").innerHTML,"");
setView("cards");
assert.ok(mapHidden());
assert.match($("body-a").innerHTML,/Δ B/);
setView("map");
assert.ok(!mapHidden());
assert.deepEqual([slots.A.id,slots.B.id,inspected.id,followed.id],[1,2,4,3]);
"""
    )


def test_the_engineer_has_no_tab_for_what_is_beside_the_observed_driver():
    """The tracked drivers and the map are on the engineer's own pages."""
    hidden = "body:has(main.bc-engineer) #views [data-view={}] {{ display: none; }}"
    assert hidden.format("cards") in PAGE
    wide = PAGE[PAGE.index("@media (min-width: 1001px) {\n    body:has(main.bc-engineer)") :]
    assert wide.index(hidden.format("map")) < wide.index("}\n  }")
    assert PAGE.count(hidden.format("map")) == 1
    _run_page_script(
        _DRIVER_DOM
        + r"""
let compact = false;
const matchMedia = query => { assert.equal(query,"(max-width: 1000px)"); return {matches:compact}; };
workspace = $("main");
workspace.dataset.view = "overview";
const tabs=["overview","map","cards","driver"].map(view=>{
  const node=element(view+"-tab"); node.dataset={view}; return node;
});
$("views").querySelectorAll=()=>tabs;
drawBoard = drawHeader = refreshMap = drawDriver = ()=>{};
const open = view => { setView(view); return workspace.dataset.view; };
const current = () => tabs.filter(tab => tab.getAttribute("aria-pressed") === "true").map(tab => tab.dataset.view);
last={live:true,session:{track:"BL1",epoch:3,mode:"race"},rows:[{plid:1,pos:1,name:"A"}],me:null};
lastSeen=Date.now();
// A spectator reads the longer cards and the large map in tabs of their own.
for (const small of [false,true]) {
  compact = small;
  assert.deepEqual(["overview","cards","map"].map(open),["overview","cards","map"]);
  assert.equal(open("driver"),"overview");
}
workspace.classList.toggle("bc-engineer",true);
last.me={row:0};
compact = false;
for (const view of ["cards","map"]) {
  assert.equal(open(view),"driver");
  assert.deepEqual(current(),["driver"]);
}
assert.equal(open("overview"),"overview");
// One thing at a time fits a phone. Turned or widened, the page has the map again.
compact = true;
assert.equal(open("cards"),"driver");
assert.equal(open("map"),"map");
compact = false;
draw();
assert.equal(workspace.dataset.view,"driver");
// During a driver change nobody is observed, but the page is still the engineer's.
last.me=null;
draw();
assert.deepEqual([workspace.dataset.view,...current()],["overview","overview"]);
assert.equal(open("cards"),"overview");
"""
    )


def test_the_engineer_follows_the_marked_drivers_in_the_same_compact_cards():
    _run_page_script(
        _DRIVER_DOM
        + r"""
document.getElementById = id => {
  const node = element(id);
  node.addEventListener = (name,listener) => node[name] = listener;
  return node;
};
T = {cards:"Tracking",overview:"General",tracking_hint:"Choose in {view}"};
setupWorkspace();
assert.equal($("h-tracking").textContent,"Tracking");
assert.equal($("tracking-hint").textContent,"Choose in General");
const rows = [1,2,3,4,5].map(n=>({plid:n,pos:n,name:"Driver <"+n,lap:2,speed_kmh:200+n,
  last_ms:70000+n,pace_3_ms:71000+n,best_ms:69000+n,gap_s:n/10,
  current_sectors:[{ms:36000+n}],sectors:[{ms:38000+n},{ms:32000+n}]}));
const state = last = {live:true,session:{track:"BL1",epoch:2,mode:"race",sectors:2},rows,me:{row:4,tyres:[]}};
lastSeen = Date.now();
workspace.dataset.view = "driver";
drawWheels = () => {};
drawDriver(state);
const shown = () => comparisonSides.filter(side => !cardNode("tracked",side).hidden).join("");
const count = () => $("tracked-cards").dataset.count;
assert.deepEqual([shown(),count(),!!$("tracking-hint").hidden],["","0",false]);
rows[1].penalty = "DT";
chooseSide(state,"B",rows[1]);
chooseSide(state,"D",rows[3]);
drawDriver(state);
assert.deepEqual([shown(),count(),$("tracking-hint").hidden],["BD","2",true]);
const card = $("tracked-b").innerHTML;
assert.match(card,/class="card-side">B<.*P2.*Driver &lt;2.*202 <small>km\/h.*DT.*1:10\.002.*1:11\.002.*1:09\.002/s);
assert.doesNotMatch(card,/Δ|comparison|crossing|<2</);
// Exactly the compact card a spectator reads.
workspace.dataset.view = "cards";
compactCards = true;
syncComparison(state,null);
assert.ok($("body-b").innerHTML && card.endsWith($("body-b").innerHTML));
assert.ok(card.includes($("name-b").innerHTML) && card.includes($("speed-b").innerHTML));
workspace.dataset.view = "driver";
const writes = $("tracked-b").writes;
drawDriver(state);
assert.equal($("tracked-b").writes,writes);
// The last times stay without a signal, the live speed does not.
drawDriver({...state,live:false});
assert.match($("tracked-d").innerHTML,/<b>— <small>km\/h.*1:10\.004/s);
// Whoever takes over a player number does not take over its card.
const reused = {...state,rows:rows.map(r=>r.plid === 2 ? {...r,name:"New"} : r)};
resolveDriver(reused);
drawDriver(reused);
assert.deepEqual([shown(),count(),$("tracked-b").innerHTML],["D","1",""]);
chooseSide(state,"D",null);
drawDriver(state);
assert.deepEqual([shown(),count(),$("tracking-hint").hidden],["","0",false]);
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
