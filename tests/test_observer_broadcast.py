"""Local broadcast timing, viewport selection and playback permissions."""

import re

import pytest

from lfs_telemetry.telemetry.observer_events import EventWatch
from tests.test_observer_events import _car, _state
from tests.test_observer_remote_page import _guest
from tests.test_observer_server import _run_page_script


@pytest.mark.parametrize(("replay", "expected"), [(False, 250000), (True, 41251)])
def test_events_follow_the_correct_clock_and_keep_their_timestamp(replay, expected):
    watch = EventWatch()
    watch.update(_state(_car()), 0)
    state = _state(_car(in_pit=True))
    state["session"].update(clock_ms=250000, replay=replay, replay_ms=41251)
    entries = watch.update(state, 0.1)
    assert entries[0]["at_ms"] == expected
    state["session"].update(clock_ms=250100, replay_ms=41351)
    assert watch.update(state, 0.2) is entries
    assert entries[0]["at_ms"] == expected


def test_standings_share_only_active_penalties_and_retirements_in_all_sessions():
    _run_page_script(r"""
const assert = require("node:assert/strict");
T = {lang:"en",penalty_dt:"Drive-through",event_retired:"Retired"};
for (const mode of ["race","practice","qualifying"]) {
  const car = {pos:1,plid:1,name:"One",penalty:"DT",yellow:true,
    events:{incident:"contact",impact:"strong",closing_kmh:21.6}};
  const state = {live:true,session:{mode},rows:[car],me:{row:0,warnings:["engine"]}};
  const panel = () => standingsSignals(state,car);
  assert.match(panel(),/penalty.*Drive-through.*DT/);
  assert.doesNotMatch(panel(),/Engine|notice|chip|Yellow flag|burst/);
  Object.assign(car,{penalty:"",yellow:false,pit:true,events:{repair:"repairing"}});
  assert.equal(panel(),"");
  Object.assign(car,{pit:false,blue:true,events:{repair:"repaired",zones:["fl"]}});
  assert.equal(panel(),"");
  car.events={retired:true};
  assert.match(panel(),/notice retired/);
  car.penalty="+30 s";
  assert.match(panel(),/penalty.*\+30 s.*notice retired/);
  state.live=false;
  assert.equal(panel(),"");
}
assert.equal(gap(1.17,null,0),"+1.2");
assert.equal(gap(0,60,0),"+0.0");
assert.equal(gap(null,1249,0),"+1.2");
assert.equal(gap(3,null,2),"+2 laps_down");
assert.equal(gap(null,null,0),"");
assert.equal(bestGap(11),"+0.011");
assert.equal(bestGap(null),"");
""")


def test_window_insets_follow_video_resolution_without_cropping_an_already_clean_source():
    _run_page_script(r"""
const assert = require("node:assert/strict");
const frames = [
  {width:1604,height:950,left:2,top:48,right:2,bottom:2},
  {width:1624,height:960,left:12,top:48,right:12,bottom:12},
  {width:1600,height:900,left:0,top:0,right:0,bottom:0}
];
assert.deepEqual(gameViewport(802,475,frames),{x:1,y:24,width:800,height:450});
assert.deepEqual(gameViewport(812,480,frames),{x:6,y:24,width:800,height:450});
assert.deepEqual(gameViewport(1280,720,frames),{x:0,y:0,width:1280,height:720});
for (const options of [frames,[],null,[{...frames[0],left:-1}],[{...frames[0],top:2000}]])
  assert.deepEqual(gameViewport(960,720,options),{x:0,y:0,width:960,height:720});
assert.deepEqual(gameViewport(1280,720,[{width:1920,height:1080,left:0,top:42,right:0,bottom:0}]),
  {x:0,y:28,width:1280,height:692});
assert.deepEqual(sharedViewport(800,500,"100,400,100,20"),{x:8,y:20,width:784,height:479});
for (const invalid of ["0,1,-1,0","243,1,1","4000,0,0,0",undefined])
  assert.deepEqual(sharedViewport(800,500,invalid),{x:0,y:0,width:800,height:500});
""")


def test_the_monitor_holds_the_whole_picture_in_portrait_and_landscape():
    _run_page_script(r"""
const assert = require("node:assert/strict");
const elements={};
global.document={getElementById:id=>elements[id] ||= {id,style:{}}};
const stage=$("bc-fit"), frame=$("bc-frame");
Object.assign($("bc-live"),{hidden:false,videoWidth:1920,videoHeight:1080});
const fit=fitBroadcastWindow(false);
for (const [width,height] of [[400,840],[400,620],[896,390],[1920,1040]]) {
  stage.clientWidth=width;stage.clientHeight=height;
  fit(true,"0,0,0,0",true);
  const w=parseFloat(frame.style.width), h=parseFloat(frame.style.height);
  assert.ok(w<=width+.01 && h<=height+.01 && Math.abs(w/h-16/9)<.001);
  // The case of the monitor is drawn around a box of the picture's size.
  assert.deepEqual($("bc-case").style,{width:frame.style.width,height:frame.style.height});
}
""")


def test_every_picture_sits_in_the_frame_of_a_monitor():
    from lfs_telemetry.app.observer_broadcast import BROADCAST_PANEL
    from lfs_telemetry.app.observer_broadcast import BROADCAST_STYLE as style

    # The case is an element of its own: under the picture, with it or not at all.
    assert BROADCAST_PANEL.count('<div id="bc-case" aria-hidden="true"></div>') == 1
    assert BROADCAST_PANEL.index('id="bc-case"') < BROADCAST_PANEL.index('id="bc-frame"')
    assert "#bc-case:has(+ #bc-frame[hidden]) { display:none; }" in style
    assert "#bc-frame, #bc-case { position:absolute; inset:0; margin:auto; }" in style
    # It takes its room outside the picture, more of it along the lower edge.
    assert "#bc-fit { --rim:7px; --chin:14px;" in style
    assert "inset:calc(var(--rim) + 3px) calc(var(--rim) + 3px) calc(var(--chin) + 6px); }" in style
    assert (
        "#bc-case::before { inset:calc(-1 * var(--rim)) calc(-1 * var(--rim)) "
        "calc(-1 * var(--chin));"
    ) in style
    assert "#bc-case::after { left:50%; bottom:calc(-.5 * var(--chin) - 2px);" in style
    # LFS draws up to the last pixel: nothing covers the picture nor cuts its
    # corners, and the video keeps its own colours.
    assert "#bc-frame::" not in style
    for rule in re.findall(r"#bc-frame(?: video)? \{[^}]*\}", style):
        assert "radius" not in rule and "filter" not in rule, rule
    # The small player keeps a thin case. In full screen the monitor is the one on the desk.
    assert "main.bc-mini:not([data-fullscreen]) #bc-fit { --rim:4px; --chin:8px; }" in style
    assert "main[data-fullscreen] #bc-fit { --rim:0px; --chin:0px; inset:0; }" in style
    assert "main[data-fullscreen] #bc-case { display:none; }" in style


def test_history_uses_the_previous_frame_and_forgets_stale_samples_and_old_sessions():
    _run_page_script(r"""
const assert = require("node:assert/strict");
const history = timingArchive();
history.push({session:{mode:"race"},rows:[{plid:1,x:12}]},.3);
assert.equal(history.at(0),null);
assert.equal(history.at(.299),null);
assert.equal(history.at(.3).rows[0].x,12);
history.clear();
for(let i=0;i<2000;i++){
  logEntries = [{at_ms:i*100}];
  history.push({session:{mode:"race"},rows:[{plid:1,x:i}],event_revision:i},i/10);
}
assert.equal(history.at(0),null);
assert.equal(history.at(111.15).rows[0].x,1111);
assert.equal(history.at(111.15).pastLog[0].at_ms,111100);
assert.equal(history.at(201),null);
history.push({rows:[]},0);
assert.equal(history.at(111),null);
assert.deepEqual(history.at(0).rows,[]);
history.clear();
assert.equal(history.at(0),null);
""")


def test_rewound_race_keeps_the_sector_colours_of_its_own_moment():
    _run_page_script(r"""
const assert = require("node:assert/strict");
const history = timingArchive();
const car = {plid:3,best_ms:60000,best_lap_sectors_ms:[20000,21000,19000],
             current_sectors:[{ms:20320}]};
const frame = {live:true,session:{mode:"race",sectors:3,on_air:3},rows:[car]};
history.push(frame,2);
history.push({...frame,rows:[{...car,best_ms:59000,best_lap_sectors_ms:[21000,20000,18000]}]},3);
const past=history.at(2.1), row=past.rows[0];
assert.equal(markClass(row.current_sectors[0],row,0)," bad");
assert.equal(progressClass(past,row),"losing");
assert.equal(progressClass(history.at(3),history.at(3).rows[0]),"gaining");
assert.ok(row===car && !("pastCamera" in past));
""")


def test_only_the_control_link_can_move_an_mpr_and_local_delay_never_sends_a_command():
    _run_page_script(r"""
const assert = require("node:assert/strict");
globalThis.isSecureContext=true;
globalThis.location={hostname:"127.0.0.1"};
const elements = {}, classes = {toggle(){},remove(){}};
function element(id){
  return elements[id] ||= {id, dataset:{},classList:classes,style:{},handlers:{},
    addEventListener(name,fn){this.handlers[name]=fn},setAttribute(){},getAttribute(){},querySelector(){},
    append(child){child.parentElement=this},insertBefore(child){this.append(child)}};
}
global.document = {getElementById:element};
global.window = {addEventListener(){}};
workspace=element("workspace"); workspace.dataset.view="broadcast";
let v = {active:false,buffering:false,paused:false,delayed:false,rate:1,clock:50,position:50,earliest:0,latest:49.9};
const posts=[], seeks=[];
const rates=[];
createBroadcastVideo = () => ({state:()=>v,seek:(t,pause)=>seeks.push([t,pause]),goLive:()=>v.delayed=false,
                                setRate(rate){rates.push(rate);v.rate=rate;v.delayed=true;},
                                stop(){},setBuffer(){}});
last = {session:{replay:true,paused:true,replay_ms:26004,replay_length_ms:90000},rows:[]};
lastSeen = Date.now();
broadcast=setupBroadcast();
broadcast.refresh();
assert.ok($("bc-transport").hidden && $("bc-play").disabled);
// On the PC with LFS, Monitor says how to get the controls that are missing.
assert.equal($("bc-note").textContent,"cam_locked_here");
const post = (body,current) => {if(current()) posts.push(JSON.parse(body))};
const grant = {replay:{token:732,position_ms:26004,length_ms:90000,paused:true,busy:false}};
broadcast.access(grant,post);
assert.equal($("bc-play").disabled,false);
assert.equal($("bc-note").textContent,"");
// The same transport follows the authorised operator between differently sized panels:
// the floating camera panel over a timing page, and the Monitor.
const transport=$("bc-transport");
for (const [view,floating] of [["overview",true],["map",true],["broadcast",true],["broadcast",false]]) {
  workspace.dataset.view=view;
  if (floating) workspace.dataset.director="open"; else delete workspace.dataset.director;
  broadcast.refresh();
  const mount=floating && view!=="broadcast" ? "camera-panel" : "broadcast";
  assert.equal(transport.parentElement,$(mount),view);
  assert.equal(transport.hidden,false);
}
// With the panel closed, a timing page has no transport on show.
workspace.dataset.view="overview";
broadcast.refresh();
assert.equal(transport.parentElement,$("broadcast"));
workspace.dataset.view="broadcast";
broadcast.refresh();
$("bc-back").onclick();
assert.deepEqual(posts,[{token:732,position_ms:16004,paused:true}]);
assert.deepEqual(seeks,[]);
global.performance={now:()=>1e8};
const action=broadcast.cue({at_ms:11500,plid:7,name:"Driver"});
assert.ok(action.includes('data-event-ms="11500"') && action.includes('data-event-plid="7"'));
const click=dataset=>$("history").handlers.click({target:{closest:()=>({dataset})}});
click({eventMs:"11500",eventPlid:"7"});
assert.deepEqual(posts.pop(),{token:732,event_ms:11500,event_plid:7});
// Slow motion asks LFS and shows the speed that LFS reports, not the one requested.
const slow=$("bc-rate");
let moment=1e9;
performance.now=()=>moment;
for (const [reported,shown,next] of [[1,"1×",.5],[.5,"½×",.25],[.25,"¼×",1],[2,"2×",.5],
                                     [.06,"0.06×",1],[null,"1×",.5],[undefined,"1×",.5]]) {
  moment+=600;
  grant.replay.speed=reported;
  broadcast.access(grant,post);
  assert.equal(slow.textContent,shown);
  assert.equal(slow.title,"bc_slow · "+shown);
  assert.equal(slow.disabled,false);
  slow.onclick();
  assert.deepEqual(posts.pop(),{token:732,speed:next});
  assert.equal(slow.textContent,shown);
  assert.equal(slow.disabled,true);  // until LFS has had time to answer
}
moment+=600;
grant.replay.busy=true;
broadcast.refresh();
slow.onclick();
assert.ok(slow.disabled && posts.length===1 && !rates.length);
grant.replay.busy=false;
broadcast.access(null,null);
assert.ok($("bc-play").disabled && slow.disabled);
last.live=true; last.session={replay:false,clock_ms:80000,track:"BL1"}; v.buffering=true;
broadcast.sample(last); broadcast.refresh();
$("bc-back").onclick();
assert.deepEqual(seeks,[[39.9,false]]);
assert.equal(posts.length,1);
const cue=broadcast.cue({at_ms:70000,name:"Driver",plid:7});
assert.ok(cue.includes('data-time="35.000"'));
assert.ok(!cue.includes("data-event-plid"));
click({time:"35.000"});
assert.deepEqual(seeks.at(-1),[35,false]);
assert.equal(posts.length,1);
// During a live session the recording of this browser slows down, and nothing else.
assert.equal(broadcast.pace(),1);
for (const [shown,next] of [["1×",.5],["½×",.25],["¼×",1]]) {
  assert.equal(slow.textContent,shown);
  slow.onclick();
  assert.equal(rates.at(-1),next);
  assert.equal(broadcast.pace(),next);
}
assert.equal(posts.length,1);
assert.equal(broadcast.cue({at_ms:1500,name:"Driver"}),"");
""")


def test_compact_views_keep_the_same_stream_and_return_to_live_without_moving_lfs():
    _run_page_script(r"""
const assert = require("node:assert/strict");
globalThis.isSecureContext=true;
globalThis.location={hostname:"127.0.0.1"};
const elements = {}, classes = new Set();
function element(id){
  return elements[id] ||= {id, dataset:{},style:{}, classList:{
    toggle(name,on){if(on) classes.add(name); else classes.delete(name)},
    remove(name){classes.delete(name)}},
    addEventListener(){},setAttribute(){},getAttribute(){},focus(){},
    append(child){child.parentElement=this},insertBefore(child){this.append(child)}};
}
global.document = {getElementById:element};
global.window = {addEventListener(){}};
workspace=element("workspace"); workspace.dataset.view="broadcast";
let v = {active:true,buffering:true,paused:true,delayed:true,rate:1,clock:50,position:10,earliest:0,latest:49.9};
let made=0, returned=0;
createBroadcastVideo = () => {
  made++;
  return {state:()=>v,goLive(){returned++; v.delayed=false},stop(){v.active=false}};
};
last = {live:true,session:{track:"BL1",mode:"race"},rows:[]}; lastSeen=Date.now();
renderLog=()=>{}; draw=()=>{};
setView=view=>{workspace.dataset.view=view; broadcast.viewChanged()};
let fitted=0;
fitBroadcastWindow=()=>active=>{if(active) fitted++};
broadcast=setupBroadcast();
Object.assign(v,{audio:false,audioInterrupted:true,muted:false});
broadcast.refresh();
assert.equal($("bc-sound-label").textContent,"bc_audio_interrupted");
assert.equal($("bc-sound").title,"bc_audio_retry");
assert.ok($("bc-sound").disabled);
Object.assign(v,{audio:true,audioInterrupted:false});
broadcast.refresh();
assert.equal($("bc-sound-label").textContent,"bc_audible");
assert.equal($("bc-sound").disabled,false);
Object.assign(v,{audio:false,muted:true});
broadcast.refresh();
assert.equal($("bc-sound-label").textContent,"bc_no_audio");
fitted=0;
for(const view of ["overview","map"]){
  setView(view);
  assert.ok(classes.has("bc-mini"));
  assert.equal($("history").parentElement,$("map"));
  assert.equal(broadcast.pick(last),last);
}
assert.equal(fitted,2);
$("bc-enlarge").onclick();
assert.equal(workspace.dataset.view,"broadcast");
assert.equal($("history").parentElement,$("broadcast"));
assert.ok(!classes.has("bc-mini"));
assert.equal(fitted,3);
last.rows=[{pos:1,plid:5,name:"<Driver>",name_runs:[[2,"<Driver>"]],last_ms:71220,fastest:true,best_ms:71220}];
last.session.on_air=5;
last.fastest={name:"<Driver>",ms:71220};
last.flags={finish:true,yellow:[]};
Object.assign(last.session,{clock_ms:80000,laps_total:6,leader_lap:6,cars:1});
logRevision=last.event_revision=1;
logEntries=[{kind:"fastest",at_ms:80000,value:71220,name:"<Driver>"}];
broadcast.sample(last);
last={...last,session:{...last.session,on_air:7},rows:[...last.rows,{pos:2,plid:7,name:"Current"}]};
v.delayed=true;
v.position=v.clock-.3;
broadcast.refresh();
const empty=broadcast.pick(last);
assert.equal(empty.live,false);
assert.deepEqual(empty.rows,[]);
assert.deepEqual(empty.flags.yellow,[]);
assert.ok(!empty.flags.finish && !empty.fastest && !empty.session.leader_lap && !empty.session.cars);
assert.deepEqual(broadcast.entries(),[]);
// Scrubbing before the first timing sample hides the standings. It does not
// mean the selected entry has left the server.
chooseSide(last,"D",last.rows[0]);
inspected=driverRef(last,last.rows[0]);
assert.equal(resolveDriver(empty),null);
v.position=v.clock;
broadcast.refresh();
const recorded=broadcast.pick(last);
assert.equal(resolveDriver(recorded),recorded.rows[0]);
assert.equal(matchDriverRef(recorded,slots.D),recorded.rows[0]);
assert.equal(resolveDriver({...recorded,rows:[]}),null);
assert.equal(slots.D,null);
assert.equal(broadcast.entries()[0].kind,"fastest");
v.delayed=false;
broadcast.refresh();
last.rows[1].speed_kmh=141.7;
broadcast.access({director:{allowed:true,target:5},rows:last.rows},()=>{});
const revealed=[];
window.matchMedia=()=>({matches:true});
for(const id of ["camera-panel","board"]) $(id).scrollIntoView=options=>revealed.push([id,options.block]);
$("bc-cam").onclick();
broadcast.refresh();
$("bc-board").onclick();
assert.deepEqual(revealed,[["camera-panel","nearest"],["board","nearest"]]);
window.matchMedia=()=>({matches:false});
$("bc-cam").onclick();
assert.equal(revealed.length,2);
assert.equal($("camera-kmh").textContent,"…");
broadcast.access({director:{allowed:true,target:7},rows:last.rows},()=>{});
assert.equal($("camera-kmh").textContent,"142");
last.session.on_air=null;
broadcast.refresh();
assert.equal($("camera-kmh").textContent,"—");
broadcast.access(null,null);
assert.equal(broadcast.pedalsKey,undefined);
setView("map");
assert.ok(classes.has("bc-mini") && v.active);
$("bc-stop").onclick();
assert.ok(!classes.has("bc-mini") && !v.active);
assert.equal(made,1);
assert.equal(returned,1);
""")


def test_compact_lan_help_works_from_keyboard_and_never_joins_a_viewer():
    _guest(r"""
delete globalThis.LFS_REMOTE;
globalThis.isSecureContext=false;
workspace.dataset.view="overview";
const help=$("bc-help"), attributes={};
help.setAttribute=(key,value)=>attributes[key]=value;
help.getAttribute=key=>attributes[key];
openPage();
assert.ok(classes.has("bc-ready") && !help.hidden && !$("bc-join").hidden);
assert.equal($("bc-code").placeholder,"bc_code");
assert.equal($("bc-code").title,"bc_code");
assert.equal(help.title,"bc_help");
assert.equal($("bc-summary").textContent,"bc_join_hint");
assert.equal($("bc-code-help").textContent,"bc_code_help");
assert.equal(attributes["aria-expanded"],"false");
help.onclick();
assert.equal(attributes["aria-expanded"],"true");
setView("map");
assert.equal(attributes["aria-expanded"],"true");
help.handlers.keydown({key:"Escape"});
assert.equal(attributes["aria-expanded"],"false");
help.onclick();help.onclick();
assert.equal(attributes["aria-expanded"],"false");
assert.equal(joins,0);
""")


def test_remote_video_keeps_the_privacy_notice_outside_optional_lan_help():
    _guest(r"""
openPage();
assert.ok($("bc-help").hidden && $("bc-join").hidden);
assert.equal($("bc-summary").textContent,"bc_remote_intro");
assert.equal(joins,0);
""")


@pytest.mark.parametrize("prop", ["fullscreenElement", "webkitFullscreenElement"])
def test_player_leaves_full_document_fullscreen_intact_on_exit_stop_or_escape(prop):
    _guest(
        f"const prop={prop!r};"
        + r"""
const events={},root=document.documentElement={};
window.addEventListener=(type,handler)=>{events[type]=handler;};
let requests=0,exits=0;
document[prop]=root;
document.exitFullscreen=document.webkitExitFullscreen=()=>{exits++;};
workspace.requestFullscreen=()=>{requests++;};
last.me={row:0};
openPage();
await $("bc-start").handlers.click();
connected();
const button=$("bc-fullscreen");
for (const exit of ["button","Escape","stop"]) {
  button.onclick();
  events.fullscreenchange();events.webkitfullscreenchange();
  assert.ok(workspace.dataset.fullscreen);
  if(exit==="button")button.onclick();
  if(exit==="Escape")events.keydown({key:"Escape",stopPropagation(){}});
  if(exit==="stop")$("bc-stop").onclick();
  assert.ok(!workspace.dataset.fullscreen);
  assert.equal(document[prop],root);
  assert.equal(v.active,exit!=="stop");
}
assert.equal(joins,1);
assert.equal(requests,0);
assert.equal(exits,0);
"""
    )


_HANDOVER = r"""
const driving = {...last,me:{row:0},session:{...last.session,replay:false}};
const away = {...driving,me:null,session:{...driving.session,driver_away:true}};
const waiting = {live:false,me:null,session:{waiting_driver:true},rows:[]};
function sample(frame) {
  last=frame;
  broadcast.sample(frame);
  broadcast.refresh();
}
function suspended() {
  assert.ok($("broadcast").hidden && $("view-broadcast").hidden);
  assert.ok($("bc-start").hidden && $("bc-join").hidden && $("bc-share").hidden);
  assert.ok($("bc-stop").hidden && $("bc-sound").hidden && $("bc-fullscreen").hidden);
  assert.ok($("bc-cam").hidden && $("bc-transport").hidden);
  assert.ok(!classes.has("bc-mini") && !classes.has("bc-controls") && !classes.has("bc-ready"));
  assert.ok(!workspace.dataset.fullscreen && !v.active && !viewer.role);
}
"""


@pytest.mark.parametrize("peer_ended_first", [False, True])
def test_handover_rejoins_remote_video_only_once_when_the_driver_returns(peer_ended_first):
    _guest(
        _HANDOVER
        + f"const endedFirst = {str(peer_ended_first).lower()};"
        + r"""
last=driving;
let stops=0, clears=0;
const makePlayer=createBroadcastVideo;
createBroadcastVideo=()=>{
  const player=makePlayer();
  return {...player,stop(){stops++;v.muted=true;player.stop();}};
};
timingArchive=()=>({clear(){clears++;}});
openPage();
await $("bc-start").handlers.click();
connected();
$("bc-sound").onclick();
$("bc-fullscreen").onclick();
assert.ok(!v.muted && workspace.dataset.fullscreen);
if (endedFirst) { viewer={error:true,joinStatus:409};notifications(); }
const before=clears;
sample(away);
suspended();
assert.ok(v.muted && stops>=1 && clears===before+1);
const stopped=stops;
for(const frame of [away,waiting,{...driving,live:false},{...driving,me:null}]) {
  sample(frame);
  setView("map");
  await $("bc-start").handlers.click();
  suspended();
  assert.equal(joins,1);
  assert.equal(stops,stopped);
}
sample(driving);
sample(driving);
assert.equal(joins,2);
assert.ok(viewer.role && !v.active && !$("broadcast").hidden);
connected();
assert.ok(v.active && v.muted && classes.has("bc-mini") && $("bc-cam").hidden);
assert.equal(workspace.dataset.view,"map");
sample(driving);
assert.equal(joins,2);
"""
    )


def test_no_automatic_remote_join_after_a_manual_stop_or_an_unrelated_disconnect():
    _guest(
        _HANDOVER
        + r"""
let now=100;
Object.defineProperty(globalThis,"performance",{value:{now:()=>now}});
last=driving;
openPage();
sample(away);
sample(driving);
assert.equal(joins,0);
for(const action of ["before","during","disconnected"]){
  await $("bc-start").handlers.click();
  connected();
  const count=joins;
  if(action==="before") $("bc-stop").onclick();
  if(action==="disconnected") {viewer={error:true};notifications();now+=LOST_MS+1;}
  sample(away);
  suspended();
  if(action==="during") broadcast.stop();
  sample(driving);
  assert.ok(!viewer.role && !v.active && classes.has("bc-ready"));
  assert.equal(joins,count);
}
"""
    )


@pytest.mark.parametrize("mode", ["lan", "remote", "stopped"])
def test_reload_during_handover_never_opens_video_over_public_timing(mode):
    _guest(
        _HANDOVER
        + f"const mode = {mode!r};"
        + r"""
if (mode==="lan") {
  delete globalThis.LFS_REMOTE;
  globalThis.isSecureContext=false;
}
let resumes=0;
const makePeer=createBroadcastPeer;
createBroadcastPeer=notify=>({...makePeer(notify),resume(){resumes++;}});
last=away;
openPage();
suspended();
if (mode==="stopped") broadcast.stop();
sample(waiting);
sample(away);
suspended();
assert.equal(resumes,0);
sample(driving);
sample(driving);
assert.equal(resumes,mode==="remote" ? 1 : 0);
assert.equal(joins,0);
"""
    )


def test_the_code_given_by_studio_connects_the_video_once_as_the_page_opens():
    _guest(
        r"""
delete globalThis.LFS_REMOTE;
fitBroadcastWindow = () => () => {};
const codes = [];
let resumes = 0;
const makePeer = createBroadcastPeer;
createBroadcastPeer = notify => ({...makePeer(notify),resume(){ resumes++; },join(code){
  codes.push(code); viewer = {role:"viewer"}; notify();
}});
const racing = {...last,rows:[{plid:7,name:"Driver"}]};
// It waits for the first frame of a session.
last = {...racing,live:false};
handover.video = "012345";
openPage();
assert.deepEqual([codes,resumes],[[],0]);
broadcast.sample(racing);
assert.deepEqual([codes,resumes],[["012345"],0]);
assert.equal(handover.video,"");
viewer = {};
broadcast.sample(racing);
broadcast.sample(racing);
assert.deepEqual([codes,resumes],[["012345"],0]);
// Without a code, the page goes back to the video that this browser had.
openPage();
broadcast.sample(racing);
assert.deepEqual([codes,resumes],[["012345"],1]);
"""
    )


def test_the_code_of_studio_is_dropped_by_a_browser_that_cannot_receive_video():
    _guest(
        r"""
delete globalThis.LFS_REMOTE;
delete globalThis.RTCPeerConnection;
fitBroadcastWindow = () => () => {};
createBroadcastPeer = () => ({state:()=>viewer,join:()=>assert.fail("No WebRTC here"),stop(){}});
handover.video = "012345";
last.rows = [{plid:7,name:"Driver"}];
openPage();
assert.equal(handover.video,"");
"""
    )


def test_lan_handover_drops_player_and_stale_controls_and_requires_a_new_join():
    _guest(
        _HANDOVER
        + r"""
delete globalThis.LFS_REMOTE;
globalThis.isSecureContext=false;
const makePeer=createBroadcastPeer;
createBroadcastPeer=notify=>({...makePeer(notify),join(code){
  assert.equal(code,"012345");joins++;connected();
}});
last=driving;
openPage();
function joinLan(){
  $("bc-code").value="012345";
  $("bc-join").onsubmit({preventDefault(){}});
}
joinLan();
assert.ok(v.active);
$("bc-audio").checked=true;
$("bc-code").value="654321";
sample(away);
assert.ok(!$("bc-audio").checked && !$("bc-code").value);
broadcast.access({director:{allowed:true}},()=>{throw Error("stale command");});
$("bc-cam").onclick();
$("view-broadcast").onclick();
joinLan();
suspended();
sample(driving);
assert.ok(!v.active && !viewer.role && !$("bc-join").hidden);
assert.equal(joins,1);
joinLan();
assert.equal(joins,2);
assert.ok(v.active && $("bc-cam").hidden);
"""
    )


_LOCAL_PLAYER = r"""
delete globalThis.LFS_REMOTE;
delete globalThis.RTCPeerConnection;
Object.defineProperty(globalThis,"navigator",{value:{mediaDevices:{getDisplayMedia(){}}}});
fitBroadcastWindow=()=>()=>{};
let report;
const buffers=[];
createBroadcastVideo=(live,delay,post)=>{
  report=post;
  return {state:()=>v,async start(buffer){v.active=true; v.buffering=buffer; return true;},
    stop(){v.active=false;},setBuffer(enabled){v.buffering=enabled; v.delayed=false; buffers.push(enabled);}};
};
last.session.replay=false;
openPage();
await $("bc-start").handlers.click();
"""


def test_browser_stopping_window_share_leaves_fullscreen_without_another_timing_packet():
    _guest(
        _LOCAL_PLAYER
        + r"""
$("bc-fullscreen").onclick();
assert.ok(workspace.dataset.fullscreen && v.active);
v.active=v.buffering=false;
report("ended");
assert.ok(!workspace.dataset.fullscreen);
assert.ok($("bc-fullscreen").hidden && $("bc-stop").hidden && !$("bc-intro").hidden);
assert.equal($("bc-note").textContent,"bc_ended");
"""
    )


def test_entering_an_mpr_without_a_grid_immediately_discards_delayed_live_video():
    _guest(
        _LOCAL_PLAYER
        + r"""
assert.ok(v.buffering);
v.delayed=true;
last={...last, live:false, session:{track:"BL1",epoch:3,mode:"race",replay:true}};
broadcast.sample(last);
assert.ok(!v.buffering && !v.delayed && v.active);
last.live=true;
broadcast.sample(last);
assert.deepEqual(buffers,[false]);
last.session.replay=false;
last.session.epoch++;
broadcast.sample(last);
assert.deepEqual(buffers,[false,true]);
assert.ok(v.buffering && v.active);
"""
    )


def test_driver_view_stays_live_and_releases_capture_when_switching_roles():
    _run_page_script(r"""
(async () => {
const assert = require("node:assert/strict");
globalThis.isSecureContext=true;
globalThis.location={hostname:"127.0.0.1"};
const elements={}, classes=new Set();
function el(id){
  return elements[id] ||= {id, dataset:{},style:{},handlers:{}, classList:{
    toggle(name,on){if(on) classes.add(name);else classes.delete(name)},
    remove(name){classes.delete(name)}},
    addEventListener(name,fn){this.handlers[name]=fn},setAttribute(){},getAttribute(){},focus(){},
    append(child){child.parentElement=this},insertBefore(child){this.append(child)}};
}
global.document={getElementById:el};
global.window={addEventListener(){}};
Object.defineProperty(globalThis,"navigator",{value:{mediaDevices:{getDisplayMedia(){}}}});
workspace=el("workspace"); workspace.dataset.view="broadcast";
$("views").querySelectorAll=()=>[];
let v={active:false,buffering:false,delayed:false,rate:1}, starts=[], posts=[];
createBroadcastVideo=()=>({state:()=>v,async start(...args){starts.push(args);return v.active=true;},
  stop(){v.active=false},setBuffer(){throw Error("unexpected recorder")}});
last={live:true,me:{row:0},rows:[{name:"Driver",pos:1}],session:{track:"BL1",epoch:2,mode:"race"}};
lastSeen=Date.now();
renderLog=()=>{}; draw=()=>{};
fitBroadcastWindow=()=>()=>{};
$("bc-audio").checked=false;
broadcast=setupBroadcast();
broadcast.sample(last);broadcast.refresh();
assert.equal(starts.length,0);
assert.equal(workspace.dataset.view,"driver");
assert.ok($("view-broadcast").hidden && !$("bc-start").hidden);
assert.ok(classes.has("bc-mini") && classes.has("bc-ready"));
await $("bc-start").handlers.click();
assert.deepEqual(starts,[[false,false,true]]);
broadcast.access({director:{target:1}},msg=>posts.push(msg));
assert.ok($("bc-transport").hidden && $("bc-cam").hidden);
assert.ok($("bc-enlarge").hidden && !$("bc-fullscreen").hidden);
// The engineer's video is the driver's own: no captions are offered over it.
assert.ok(v.active && $("bc-captions-toggle").hidden && $("bc-captions").hidden);
assert.ok($("bc-caption-menu").hidden, "nor the menu of what it would not show");
last.session.epoch++;
broadcast.sample(last);
workspace.dataset.view="driver";broadcast.viewChanged();
assert.ok(v.active && classes.has("bc-mini"));
last.me=null;
broadcast.sample(last);broadcast.refresh();
assert.ok(!v.active && $("bc-stop").hidden && !posts.length);
assert.ok($("view-broadcast").hidden && $("bc-fullscreen").hidden);
setView("overview");
assert.ok(classes.has("bc-ready") && !$("bc-enlarge").hidden);
// The reverse transition must also close an expanded spectator panel,
// release its stream and discard previously authorized camera controls.
$("bc-enlarge").onclick();
await $("bc-start").handlers.click();
broadcast.access({director:{target:1,allowed:true}},msg=>posts.push(msg));
$("bc-cam").onclick();
assert.ok(v.active && classes.has("bc-controls") && !$("bc-cam").hidden);
last.me={row:0};
broadcast.sample(last);broadcast.refresh();
assert.equal(workspace.dataset.view,"driver");
assert.ok(!v.active && !$("bc-start").hidden && !classes.has("bc-controls"));
assert.ok($("bc-cam").hidden);
assert.ok($("view-broadcast").hidden && $("bc-enlarge").hidden && !posts.length);
assert.deepEqual(starts,[[false,false,true],[true,false,false]]);
})().catch(error=>{console.error(error);process.exitCode=1;});
""")


_CAPTION_FRAME = r"""
const assert = require("node:assert/strict");
const car = (pos, plid, more = {}) => ({pos, plid, name:"D" + plid, best_ms:90000 + plid, gap_ms:pos * 1000,
  int_ms:2000, laps_down:0, pit:false, finished:false, ...more});
const frame = (rows, session = {}) => ({live:true, rows,
  session:{mode:"race", track:"BL1", laps_total:8, leader_lap:5, on_air:null, ...session}});
"""


def test_captions_say_nothing_without_timing_and_no_driver_without_a_car_on_camera():
    _run_page_script(
        _CAPTION_FRAME
        + r"""
assert.equal(broadcastCaptions(null), null);
assert.equal(broadcastCaptions({...frame([car(1,7)]), live:false}), null);
assert.equal(broadcastCaptions({...frame([car(1,7)]), missingTiming:true}), null);
assert.equal(broadcastCaptions(frame([])), null);
assert.equal(broadcastCaptions(frame([car(null,7), car(0,8)])), null);
const quiet = broadcastCaptions(frame([car(2,8), car(1,7)]));
assert.equal(quiet.third, null);
assert.equal(quiet.duel, null);
assert.deepEqual(quiet.tower.map(line => line.on), [false,false]);
// A car that LFS shows and the standings do not have is nobody to name.
assert.equal(broadcastCaptions(frame([car(1,7)], {on_air:99})).third, null);
"""
    )


def test_the_tower_is_the_standings_of_that_moment_with_the_gaps_of_a_race_or_the_best_laps():
    _run_page_script(
        _CAPTION_FRAME
        + r"""
const race = broadcastCaptions(frame([car(2,8,{gap_ms:1830}), car(1,7), car(3,9,{laps_down:1}),
  car(4,10,{laps_down:2}), car(5,11,{gap_ms:null})], {on_air:9}));
assert.deepEqual(race.tower.map(line => [line.pos,line.name,line.gap,line.on]), [
  [1,"D7","me_leader",false], [2,"D8","+1.8",false], [3,"D9","+1 lap_down",true],
  [4,"D10","+2 laps_down",false], [5,"D11","—",false]]);
assert.equal(race.track, "BL1");
assert.equal(race.lap, "lap_of");
// Out of a race there are no gaps: each car has its best lap, and the session its name.
const practice = broadcastCaptions(frame([car(1,7), car(2,8,{best_ms:null})], {mode:"qualifying"}));
assert.deepEqual(practice.tower.map(line => line.gap), ["1:30.007","—"]);
assert.equal(practice.lap, "mode_qualifying");
assert.equal(practice.duel, null);
"""
    )


def test_the_tower_keeps_ten_lines_and_the_car_on_camera_between_its_neighbours():
    _run_page_script(
        _CAPTION_FRAME
        + r"""
const grid = Array.from({length:20}, (_, i) => car(i + 1, 100 + i));
const places = on_air => broadcastCaptions(frame(grid, {on_air})).tower.map(line => line.pos);
const breaks = on_air => broadcastCaptions(frame(grid, {on_air})).tower.findIndex(line => line.gap_before);
assert.deepEqual(places(null), [1,2,3,4,5,6,7,8,9,10]);
assert.deepEqual(places(103), [1,2,3,4,5,6,7,8,9,10]);
assert.equal(breaks(103), -1);
// Fifteenth: the first seven, a break, and fourteenth to sixteenth.
assert.deepEqual(places(114), [1,2,3,4,5,6,7,14,15,16]);
assert.equal(breaks(114), 7);
// Last: its two neighbours ahead. Eleventh: no break, the lines run on.
assert.deepEqual(places(119), [1,2,3,4,5,6,7,18,19,20]);
assert.deepEqual(places(110), [1,2,3,4,5,6,7,10,11,12]);
assert.equal(breaks(110), 7);
assert.deepEqual(places(108), [1,2,3,4,5,6,7,8,9,10]);
assert.equal(breaks(108), -1);
"""
    )


def test_the_driver_on_camera_has_its_best_lap_and_the_battle_it_is_in():
    _run_page_script(
        _CAPTION_FRAME
        + r"""
// Two texts with their blanks, to see which place and which lap they speak of.
T.bc_battle = "battle {pos}";
T.lap_of = "lap {lap}/{total}";
const rows = more => [car(1,7), car(2,8,{int_ms:2600}), car(3,9,{int_ms:300, ...more}), car(4,10,{int_ms:700})];
let c = broadcastCaptions(frame(rows(), {on_air:9}));
assert.deepEqual(c.third, {pos:3, name:"D9", note:"laps_best 1:30.009"});
// It chases the car ahead: that is the battle, for the place of the car ahead.
assert.deepEqual(c.duel, {why:"battle 2", gap:"0.3", front:{pos:2,name:"D8"}, rear:{pos:3,name:"D9"}});
// Nobody close ahead: the car that chases it, for the place of the car on camera.
c = broadcastCaptions(frame(rows({int_ms:1000}), {on_air:9}));
assert.deepEqual(c.duel, {why:"battle 3", gap:"0.7", front:{pos:3,name:"D9"}, rear:{pos:4,name:"D10"}});
// The lap of the leader out of those of the race, and never past the last one.
assert.equal(c.lap, "lap 5/8");
assert.equal(broadcastCaptions(frame(rows(), {leader_lap:9})).lap, "lap 8/8");
// The leader has nobody ahead, and a car without a lap has no best lap to show.
c = broadcastCaptions(frame(rows(), {on_air:7}));
assert.equal(c.duel, null);
assert.equal(broadcastCaptions(frame([car(1,7,{best_ms:0})], {on_air:7})).third.note, "");
// No battle with a car in the pits, one that has finished, one a lap down, or out of a race.
for (const more of [{pit:true}, {finished:true}, {laps_down:1}, {int_ms:null}, {int_ms:-1}]) {
  const alone = broadcastCaptions(frame([car(1,7), car(2,8,{int_ms:2600}), car(3,9,{int_ms:300, ...more})], {on_air:9}));
  assert.equal(alone.duel, null, JSON.stringify(more));
}
assert.equal(broadcastCaptions(frame(rows(), {on_air:9, mode:"practice"})).duel, null);
"""
    )


def test_captions_are_off_until_asked_for_and_are_drawn_from_the_timing_of_the_picture():
    _guest(
        _LOCAL_PLAYER
        + r"""
const box = $("bc-captions"), button = $("bc-captions-toggle"), rows = $("bc-ranks-rows");
const row = (pos, plid, name, int_ms) => ({pos, plid, name, best_ms:91000, gap_ms:pos*1000, int_ms, laps_down:0});
$("bc-frame").clientWidth = 1600;
last = {...last, rows:[row(1,7,"Ada",null), row(2,8,"<b>Bo</b>",400)],
  session:{...last.session, on_air:8, laps_total:8, leader_lap:3}};
broadcast.refresh();
assert.equal(button.textContent, "bc_captions");
assert.ok(!button.hidden, "offered with the picture");
assert.ok(box.hidden, "and off: the picture of LFS as it is");
button.onclick();
assert.ok(!box.hidden);
assert.equal(box.style.fontSize, "16.00px");
// A name of the game is never read as HTML.
assert.ok(rows.innerHTML.includes("&lt;b&gt;Bo&lt;/b&gt;") && !rows.innerHTML.includes("<b>Bo"));
assert.ok(rows.innerHTML.includes('class="bc-row on"'));
assert.equal($("bc-third-name").textContent, "<b>Bo</b>");
assert.equal($("bc-third-pos").textContent, "2");
assert.ok(!$("bc-third").hidden && !$("bc-third-tag").hidden && !$("bc-duel").hidden);
assert.equal($("bc-third-gap").textContent, "0.4 s");
assert.ok($("bc-duel").innerHTML.includes("&lt;b&gt;Bo") && $("bc-duel").innerHTML.includes("Ada"));
// The battle is over: its two captions go, the driver stays.
last = {...last, rows:[row(1,7,"Ada",null), row(2,8,"Bo",3000)]};
broadcast.refresh();
assert.ok(!$("bc-third").hidden && $("bc-third-tag").hidden && $("bc-duel").hidden);
// Half the width has its share of it. A picture too small to read has none.
$("bc-frame").clientWidth = 800;
broadcast.refresh();
assert.equal(box.style.fontSize, "8.00px");
$("bc-frame").clientWidth = 400;
broadcast.refresh();
assert.ok(box.hidden && !button.hidden);
$("bc-frame").clientWidth = 1600;
// Without the timing of that moment, as in a recording that has not got there, nothing is said.
last = {...last, live:false};
broadcast.refresh();
assert.ok(box.hidden);
last = {...last, live:true};
broadcast.refresh();
assert.ok(!box.hidden);
button.onclick();
assert.ok(box.hidden, "off again");
"""
    )


def test_each_caption_can_be_done_without_and_the_driver_on_camera_keeps_its_battle():
    _run_page_script(
        _CAPTION_FRAME
        + r"""
const all = {ranks:true, third:true, duel:true}, none = {ranks:false, third:false, duel:false};
const said = broadcastCaptions(frame([car(1,7), car(2,8,{int_ms:400})], {on_air:8}));
assert.ok(said.tower.length === 2 && said.third && said.duel);
assert.equal(chosenCaptions(null,all), null, "nothing to say, nothing to choose from");
assert.deepEqual(chosenCaptions(said,all), {track:"BL1", lap:said.lap, tower:said.tower,
  third:{...said.third, battle:{why:said.duel.why, gap:"0.4"}}, duel:said.duel});
assert.deepEqual(chosenCaptions(said,none), {track:"BL1", lap:said.lap, tower:null, third:null, duel:null});
assert.deepEqual(chosenCaptions(said,{...none, ranks:true}),
  {track:"BL1", lap:said.lap, tower:said.tower, third:null, duel:null});
// Alone, the driver on camera still says the battle it is in.
assert.deepEqual(chosenCaptions(said,{...none, third:true}), {track:"BL1", lap:said.lap, tower:null,
  third:{...said.third, battle:{why:said.duel.why, gap:"0.4"}}, duel:null});
assert.deepEqual(chosenCaptions(said,{...none, duel:true}),
  {track:"BL1", lap:said.lap, tower:null, third:null, duel:said.duel});
// Chosen or not, there is no driver without a car on camera, and no battle without one.
const alone = broadcastCaptions(frame([car(1,7), car(2,8)], {on_air:8}));
assert.equal(chosenCaptions(alone,all).third.battle, null);
assert.equal(chosenCaptions(alone,all).duel, null);
const nobody = broadcastCaptions(frame([car(1,7), car(2,8)]));
assert.equal(chosenCaptions(nobody,all).third, null);
"""
    )


def test_the_menu_beside_the_button_chooses_the_captions_and_the_browser_keeps_the_choice():
    _guest(
        r"""
const stored = {"observer-caption-layers":JSON.stringify({ranks:true, third:false, duel:0})};
globalThis.localStorage = {getItem:key => stored[key] ?? null, setItem:(key,value) => { stored[key] = String(value); }};
const heard = [];
window.addEventListener = (name,fn) => { if (name === "pointerdown") heard.push(fn); };
"""
        + _LOCAL_PLAYER
        + r"""
const box = $("bc-captions"), button = $("bc-captions-toggle"), menu = $("bc-caption-menu");
const layer = name => $("bc-caption-" + name);
const tick = (name, on) => { layer(name).checked = on; layer(name).onchange(); };
const shown = () => ["bc-ranks","bc-third","bc-duel"].map(id => !$(id).hidden);
const row = (pos, plid, name, int_ms) => ({pos, plid, name, best_ms:91000, gap_ms:pos*1000, int_ms, laps_down:0});
$("bc-frame").clientWidth = 1600;
last = {...last, rows:[row(1,7,"Ada",null), row(2,8,"Bo",400)],
  session:{...last.session, on_air:8, laps_total:8, leader_lap:3}};
broadcast.refresh();
assert.ok(!menu.hidden && !button.hidden, "offered with the button");
assert.equal($("bc-caption-menu-button").title, "bc_caption_menu");
assert.deepEqual(["ranks","third","duel"].map(name => $("bc-caption-" + name + "-text").textContent),
  ["bc_caption_ranks","bc_caption_third","bc_caption_duel"]);
// What this browser kept, and all of what it kept nothing sensible of.
assert.deepEqual(["ranks","third","duel"].map(name => layer(name).checked), [true,false,true]);
// Ticking changes nothing on the picture while the button is off.
tick("third", true);
assert.ok(box.hidden);
assert.deepEqual(JSON.parse(stored["observer-caption-layers"]), {ranks:true, third:true, duel:true});
button.onclick();
assert.ok(!box.hidden);
assert.deepEqual(shown(), [true,true,true]);
tick("duel", false);
assert.deepEqual(shown(), [true,true,false]);
assert.ok(!$("bc-third-tag").hidden, "the driver on camera keeps its battle");
assert.equal($("bc-third-gap").textContent, "0.4 s");
tick("ranks", false);
assert.deepEqual(shown(), [false,true,false]);
tick("third", false);
assert.deepEqual(shown(), [false,false,false]);
assert.deepEqual(JSON.parse(stored["observer-caption-layers"]), {ranks:false, third:false, duel:false});
tick("duel", true);
tick("ranks", true);
assert.deepEqual(shown(), [true,false,true]);
assert.ok($("bc-ranks-rows").innerHTML.includes("Ada"));
// The button still shows and hides whatever is chosen.
button.onclick();
assert.ok(box.hidden && !menu.hidden);
// Escape and a click anywhere else close the menu. One inside it does not.
menu.open = true;
menu.onkeydown({key:"a"});
assert.ok(menu.open);
menu.onkeydown({key:"Escape"});
assert.ok(!menu.open);
menu.onkeydown({key:"Escape"});
assert.ok(!menu.open);
menu.contains = target => target === "a box of the menu";
assert.equal(heard.length, 1);
menu.open = true;
heard[0]({target:"a box of the menu"});
assert.ok(menu.open);
heard[0]({target:"the picture"});
assert.ok(!menu.open);
heard[0]({target:"the picture"});
assert.ok(!menu.open);
// Without a picture there is nothing to put captions on, and no menu of them.
$("bc-stop").onclick();
assert.ok(menu.hidden && button.hidden);
"""
    )
