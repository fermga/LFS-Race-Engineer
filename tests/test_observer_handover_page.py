"""Observer handover notices and permission changes in the embedded page."""

from tests.test_observer_server import _DRIVER_DOM, _WHEEL_CLOCK, _run_page_script


def test_handover_details_stay_in_actions_only():
    _run_page_script(
        _DRIVER_DOM
        + r"""
T = {handover:"Cambio de piloto",h_lap:"Vuelta"};
const change = {count:2,previous:'<A>"',previous_runs:[[4,'<A>"']],lap:7};
const driver = {plid:1,entry_id:111,pos:1,lap:12,name:"A&B",name_runs:[[2,"A&B"]],handover:change};
const other = {plid:2,entry_id:222,pos:2,lap:12,name:"B"};
const state = {live:true,session:{track:"BL1",epoch:2,mode:"race"},rows:[driver,other]};
const names = /c4">&lt;A&gt;&quot;<\/span><\/b> → <b><span class="lfs-ink c2">A&amp;B/;
for (const side of "ABCD") {
  chooseSide(state,side,driver);
  chooseSide(state,side==="A" ? "D" : "A",other);
  drawTracking(state);
  const card = ["name","status","speed","body"].map(kind=>cardNode(kind,side).innerHTML).join("");
  assert.match(card,/c2">A&amp;B/);
  assert.doesNotMatch(card,/Cambio|handover|&lt;A&gt;|<A>|undefined|NaN/);
  for (const letter of "ABCD") chooseSide(state,letter,null);
}
assert.equal(standingsSignals(state,driver),"");
const event = {kind:"handover",plid:driver.plid,name:driver.name,name_runs:driver.name_runs,...change};
broadcast = {cue:e=>e===event ? "CUE" : ""};
assert.match(logItem(event),/Vuelta 7.*Cambio de piloto.*CUE/);
assert.match(logItem(event),names);
assert.doesNotMatch(logItem({...event,previous:"Other"}),/c4"|&lt;A/);
assert.match(logItem({...event,previous:null,lap:null}),/<small>—<\/small>.*<b>—<\/b> → /);
assert.doesNotMatch(logItem({...event,previous:null,lap:null}),/null|undefined|Vuelta/);
"""
    )


def test_cards_follow_the_incoming_drivers_but_an_open_list_rejects_a_stale_choice_with_the_same_name():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const sides = Array.from("ABCD");
const rows = sides.map((side,i)=>({
  plid:i+1,entry_id:50+i,name:"Team "+side,pos:i+1,lap:4,last_ms:70000+i*100
}));
const state = {live:true,session:{track:"BL1",epoch:2,mode:"race"},rows};
sides.forEach((side,i)=>chooseSide(state,side,rows[i]));
const open = $("map-follow");
const choose = id => {open.value = String(id);return selectedCar(state,open);};
const show = () => {resolveDriver(state);drawTracking(state);syncSelector(state,open,null,"");};
show();
assert.equal(choose(3),rows[2]);
const CSS = {supports:()=>true};
document.activeElement = open;
open.matches = () => true;
assert.match($("body-c").innerHTML,/1:10.200/);
state.rows = rows.map((row,i)=>i<2 ? row : {
  ...row,name:i===2 ? row.name : "Incoming",last_ms:69500-i*100,
  handover:{count:1,previous:row.name,lap:4}
});
show();
assert.equal(choose(3),null);
assert.match($("body-c").innerHTML,/1:09.300/);
assert.match($("body-d").innerHTML,/1:09.200/);
assert.match($("name-c").innerHTML,/Team C/);
assert.match($("name-d").innerHTML,/Incoming/);
assert.doesNotMatch($("body-c").innerHTML+$("body-d").innerHTML,/Team C|Team D|handover-line/);
document.activeElement = null;
show();
assert.equal(choose(3),state.rows[2]);
assert.equal(choose(4),state.rows[3]);
state.rows[3] = {...state.rows[3],entry_id:91,lap:4};
show();
assert.equal(slots.D,null);
assert.ok($("card-d").hidden);
assert.equal($("body-d").innerHTML,"");
assert.match($("body-c").innerHTML,/1:09.300/);
"""
    )


def test_sector_lights_and_grip_ignore_renames_and_reset_for_same_name_handover():
    _run_page_script(
        _DRIVER_DOM
        + _WHEEL_CLOCK
        + r"""
const level = () => $("level-FL").style.transform;
driver.entry_id = 8192;
state.session.sectors = 2;
fl.grip_pct = 80;
drawTyres();
const frame = row => ({...state,rows:[{...row}]});
last = frame(driver);
lastSeen = now;
advance(100);
driver.name = "Renamed";
driver.lap++;
fl.grip_pct = 20;
drawTyres();
assert.equal(level(),"scaleY(0.5)");  // the same tyre, which follows its grip in two readings
updateSectorLights(state,now);
assert.ok(driver.finishUntil > now);
for (const change of [{handover:{count:1}}, {entry_id:8193,handover:null}]) {
  last = frame(driver);
  lastSeen = now;
  advance(100);
  Object.assign(driver,change);
  driver.lap++;
  fl.grip_pct = 100-fl.grip_pct;
  drawTyres();
  updateSectorLights(state,now);
  assert.equal(level(),`scaleY(${fl.grip_pct/100})`);
  assert.equal(driver.finishUntil,undefined);
}
"""
    )


def test_public_timing_during_a_handover_does_not_replace_the_page_with_a_waiting_screen():
    _run_page_script(
        _DRIVER_DOM
        + r"""
globalThis.LFS_REMOTE = {engineer:true};
T = {driver_away:"Relevo · Tiempos públicos",live:"Directo",no_signal:"Sin señal"};
const incoming = {live:true,session:{mode:"race",driver_away:true,waiting_driver:true},
  rows:[{plid:1,entry_id:10,name:"Driver",lap:8}],flags:{yellow:[]},me:null};
let paused = [], shown = [];
directorPanel = () => ({show(state){ shown.push(state); }});
pauseRemote = waiting => paused.push(waiting);
json = async () => incoming;
drawBoard = refreshMap = updateTrack = () => {};
workspace = element("main");
workspace.dataset.view = "driver";
$("view-car").dataset.view = "driver";
$("views").querySelectorAll = () => [$("view-car")];
$("detail").append = () => {};
(async () => {
  await tick();
  assert.equal(last,incoming);
  assert.deepEqual(paused,[]);
  assert.deepEqual(shown,[""]);  // An engineer has no camera controls.
  assert.equal(workspace.dataset.view,"overview");
  assert.equal($("state").textContent,"Relevo · Tiempos públicos");
  assert.ok($("view-car").hidden && $("driver").hidden);
  drawHeader(incoming,true);
  assert.equal($("state").textContent,"Sin señal");
  drawHeader({...incoming,session:{mode:"race"}},false);
  assert.equal($("state").textContent,"Directo");
  await tick();
  incoming.session.driver_away = false;
  await tick();
  assert.deepEqual(paused,[true]);
})().catch(error=>{console.error(error);process.exitCode=1;});
"""
    )


def test_public_timing_never_grants_camera_access_to_a_lan_or_remote_engineer():
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
const flush = () => new Promise(resolve=>setImmediate(resolve));
let send, disabled = 0, requests = [], shown = [], finishPoll, now = 10000;
Date.now = () => now;
directorPanel = () => ({show(state){ shown.push(state); },welcome(){}});
cameraControls = action => {
  send = action;
  return {render(){},disable(){ disabled++; }};
};
globalThis.fetch = async (path,options) => {
  requests.push(options.method);
  if (requests.length === 2) await new Promise(resolve=>{finishPoll = resolve;});
  return {status:200,ok:true,json:async()=>({director:{token:4},rows:[]})};
};
(async () => {
  for (const remote of [false,true]) {
    globalThis.LFS_REMOTE = remote ? {engineer:false} : null;
    remoteCameraGrant = remote;
    lfsCamera = null;
    const sync = cameraAccess(remote ? undefined : "x".repeat(36));
    requests = [];
    shown = [];
    lastSeen = Date.now();
    last = {live:true,me:null,session:{}};
    sync(last);
    await flush();
    assert.deepEqual(requests,["GET"]);
    now += 400;
    sync(last);
    const queued = send('{"token":4,"plid":1,"view":2}',()=>true);
    last.session.driver_away = true;
    finishPoll();
    await queued;
    assert.deepEqual(requests,["GET","GET"]);
    disabled = 0;
    sync(last);
    assert.ok(disabled > 0);
    last.session.driver_away = false;
    await send('{"token":4,"plid":1,"view":2}',()=>true);
    assert.deepEqual(requests,["GET","GET"]);
    // The seat costs the permission, also after leaving it.
    sync(last);
    assert.deepEqual(shown,["open","open","","locked"]);
  }
})().catch(error=>{console.error(error);process.exitCode=1;});
"""
    )


def test_every_picture_of_the_timing_teaches_the_map_where_the_cars_drive():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const incoming = {live:true,session:{mode:"race",track:"LA1",epoch:3},
  rows:[{plid:1,entry_id:10,name:"Driver",lap:8,x:10,y:10}],flags:{yellow:[]},me:null};
json = async () => incoming;
drawBoard = refreshMap = updateTrack = () => {};
global.Path2D = class { moveTo(){} lineTo(){} };
workspace = element("main");
$("views").querySelectorAll = () => [];
$("detail").append = () => {};
(async () => {
  roadless = true;
  await tick();
  assert.deepEqual([driven.track,driven.epoch,driven.count],["LA1",3,0]);
  incoming.rows[0].x = 14;
  await tick();
  assert.equal(driven.count,1);
})().catch(error=>{console.error(error);process.exitCode=1;});
"""
    )
