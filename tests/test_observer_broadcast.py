"""Local broadcast timing, viewport selection and playback permissions."""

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


def test_broadcast_session_keeps_lap_and_total_in_the_narrow_caption():
    _run_page_script(r"""
const assert = require("node:assert/strict");
T = {lap_of:"Lap {lap} of {total}",mode_qualifying:"Qualifying"};
const s = {track:"<BL1>",mode:"race",laps_total:120,leader_lap:100};
const render=extra=>broadcastSession({session:{...s,...extra},rows:[]},null,175);
assert.match(render({}),/&lt;BL1&gt;.*100\/120/);
assert.match(render({leader_lap:121}),/120\/120/);
assert.match(render({mode:"qualifying"}),/&lt;BL1&gt;.*Qualifying/);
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


def test_name_strip_tracks_the_edge_of_the_video_in_portrait_and_landscape():
    _run_page_script(r"""
const assert = require("node:assert/strict");
const elements={};
global.document={getElementById:id=>elements[id] ||= {id,style:{}}};
const stage=$("bc-fit"), frame=$("bc-frame"), band=$("bc-on-air");
Object.assign($("bc-live"),{hidden:false,videoWidth:1920,videoHeight:1080});
const fit=fitBroadcastWindow(false);
for (const [width,height] of [[400,840],[400,620],[896,390],[1920,1040]]) {
  stage.clientWidth=width;stage.clientHeight=height;
  fit(true,"0,0,0,0",true);
  const w=parseFloat(frame.style.width), h=parseFloat(frame.style.height);
  assert.ok(w<=width+.01 && h<=height+.01 && Math.abs(w/h-16/9)<.001);
  assert.equal(band.style.width,frame.style.width);
  assert.equal(parseFloat(band.style.top),Math.max(0,Math.floor((height-h)/2)));
}
""")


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


def test_rewound_race_keeps_sector_colours_without_caching_comparison_graphs():
    _run_page_script(r"""
const assert = require("node:assert/strict");
const history = timingArchive();
const car = {plid:3,best_ms:60000,best_lap_sectors_ms:[20000,21000,19000],
             current_sectors:[{ms:20320}],prior_clocks:[{lap:4}]};
const frame = {live:true,session:{mode:"race",sectors:3,on_air:3},rows:[car]};
history.push(frame,2);
history.push({...frame,rows:[{...car,best_ms:59000,best_lap_sectors_ms:[21000,20000,18000]}]},3);
const past=history.at(2.1), row=past.rows[0];
assert.equal(markClass(row.current_sectors[0],row,0)," bad");
assert.equal(progressClass(past,row),"losing");
assert.equal(progressClass(history.at(3),history.at(3).rows[0]),"gaining");
assert.ok(!("prior_clocks" in row) && car.prior_clocks.length===1 && !("pastCamera" in past));
""")


def test_only_the_control_link_can_move_an_mpr_and_local_delay_never_sends_a_command():
    _run_page_script(r"""
const assert = require("node:assert/strict");
globalThis.isSecureContext=true;
globalThis.location={hostname:"127.0.0.1"};
const elements = {}, classes = {toggle(){},remove(){}};
function element(id){
  return elements[id] ||= {id, dataset:{},classList:classes,style:{},handlers:{},
    addEventListener(name,fn){this.handlers[name]=fn},setAttribute(){},getAttribute(){},
    append(child){child.parentElement=this},insertBefore(child){this.append(child)}};
}
global.document = {getElementById:element};
global.window = {addEventListener(){}};
workspace=element("workspace"); workspace.dataset.view="broadcast";
let v = {active:false,buffering:false,paused:false,delayed:false,clock:50,position:50,earliest:0,latest:49.9};
const posts=[], seeks=[];
createBroadcastVideo = () => ({state:()=>v,seek:(t,pause)=>seeks.push([t,pause]),goLive:()=>v.delayed=false,
                                stop(){},setBuffer(){}});
last = {session:{replay:true,paused:true,replay_ms:26004,replay_length_ms:90000},rows:[]};
lastSeen = Date.now();
broadcast=setupBroadcast();
broadcast.refresh();
assert.ok($("bc-transport").hidden && $("bc-play").disabled);
const post = (body,current) => {if(current()) posts.push(JSON.parse(body))};
const grant = {replay:{token:732,position_ms:26004,length_ms:90000,paused:true,busy:false}};
broadcast.access(grant,post);
assert.equal($("bc-play").disabled,false);
$("bc-back").onclick();
assert.deepEqual(posts,[{token:732,position_ms:16004,paused:true}]);
assert.deepEqual(seeks,[]);
broadcast.access(null,null);
assert.ok($("bc-play").disabled);
last.live=true; last.session={replay:false,clock_ms:80000,track:"BL1"}; v.buffering=true;
broadcast.sample(last); broadcast.refresh();
$("bc-back").onclick();
assert.deepEqual(seeks,[[39.9,false]]);
assert.equal(posts.length,1);
const cue=broadcast.cue({at_ms:70000,name:"Driver"});
assert.ok(cue.includes('data-time="35.000"'));
assert.equal(broadcast.cue({at_ms:1500,name:"Driver"}),"");
""")


def test_optional_video_graphics_follow_the_playhead_and_escape_driver_names():
    _run_page_script(r"""
const assert = require("node:assert/strict");
T = {log_leader:"leads",pole:"Pole",bc_fastest:"Fastest lap",me_session_best:"Session best"};
const driver = {pos:3,name:"<Driver>",speed_kmh:187.7};
const event = {...driver,at_ms:21000,kind:"leader"};
const frame = {session:{mode:"race",clock_ms:20999}};
assert.equal(broadcastHighlight(frame,[event],true),null);
frame.session.clock_ms=21000;
assert.ok(broadcastHighlight(frame,[event],true).html.includes("leads"));
frame.session.clock_ms=27000;
assert.equal(broadcastHighlight(frame,[event],true),null);
Object.assign(frame.session,{replay:true,mode:"qualifying",replay_ms:21015});
const record={...event,kind:"fastest",value:70000};
for (const [mode,caption] of [["race","Fastest lap"],["qualifying","Pole"],["practice","Session best"]]) {
  frame.session.mode=mode;
  const banner=broadcastHighlight(frame,[event,record],true,true,true);
  assert.equal(banner.kind,"fastest");
  for (const text of [caption,"1:10.000","&lt;Driver&gt;"]) assert.ok(banner.html.includes(text));
  assert.equal(broadcastHighlight(frame,[record],true,true,false),null);
  assert.equal(broadcastHighlight(frame,[{...record,at_ms:15015}],false,false,true),null);
  assert.equal(broadcastHighlight(frame,[{...record,value:0}],false,false,true),null);
  assert.equal(broadcastHighlight(frame,[],false,false,true),null);
}
assert.equal(broadcastHighlight(frame,[{...event,kind:"contact",impact:"light"}],true),null);
assert.equal(broadcastHighlight(frame,[{...event,kind:"contact",impact:"strong"}],true).kind,"incident");
""")


def test_spectator_session_pages_battle_and_timed_pit_events_use_the_playhead():
    _run_page_script(r"""
const assert = require("node:assert/strict");
T = {bc_battle:"Fight for P{pos}",bc_leader:"To leader",h_int:"Interval",h_pit:"Pits",
     log_stop:"stop {number}",log_pit:"enters",log_pit_exit:"leaves",log_leader:"leads",
     lap_down:"lap",event_retired:"Retired"};
const rows = [
  {pos:1,plid:1,name:"<Lead>"},
  {pos:2,plid:2,name:"B",int_ms:126,gap_ms:126},
  {pos:3,plid:3,name:"C",int_s:1.55,laps_down:1},
  {pos:4,plid:4,name:"D",pit:true},
  {pos:5,plid:5,name:"E",events:{retired:true}},
  {pos:6,plid:6,name:"Outside"}
];
const frame = {live:true,session:{mode:"race",clock_ms:60000,replay:true,replay_ms:1010},rows,
  battles:[{front:1,rear:2,gap_ms:126},{front:2,rear:3,gap_ms:1550}]};
const panel=broadcastSession(frame,rows[1],280);
for (const s of ["&lt;Lead&gt;","on-air","0.126","+1L","Pits","Retired","P1–5"]) assert.ok(panel.includes(s),s);
assert.ok(!panel.includes("Outside"));
const tail=broadcastSession({...frame,session:{...frame.session,replay_ms:8010}},null,280);
assert.ok(tail.includes("Outside") && tail.includes(">P6<") && !tail.includes("P6–6"));
assert.ok(broadcastSession(frame,null,720).includes("Outside"));
const timed=broadcastSession({...frame,session:{mode:"qualifying"},rows:[
  {...rows[0],best_ms:60120,fastest:true,progress:"bad"},{...rows[1],best_ms:61000,progress:"pb"}
]},null,360);
assert.ok(timed.includes("fastest losing") && timed.includes("gaining"));
assert.ok(timed.includes("1:00.120") && timed.includes("1:01.000") && !timed.includes('class="bc-lap"'));
assert.ok(broadcastBattle(frame,null).html.includes("Fight for P1"));
assert.ok(broadcastBattle(frame,rows[2]).html.includes("Fight for P2"));
assert.equal(broadcastBattle({...frame,rows:rows.slice(2)},null),null);
const event = {at_ms:1000,kind:"stop",value:2,name:"<Driver>"};
assert.equal(broadcastHighlight(frame,[event],true),null);
assert.ok(broadcastHighlight(frame,[event],false,true).html.includes("stop 2"));
assert.equal(broadcastHighlight(frame,[event,{...event,kind:"leader"}],true,true).kind,"leader");
for (const kind of ["pit","pit_exit"]) {
  assert.equal(broadcastHighlight(frame,[{...event,kind}],false,true).kind,"pit");
}
for (const time of [999,7000]) {
  frame.session.replay_ms = time;
  assert.equal(broadcastHighlight(frame,[event],false,true),null);
}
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
let v = {active:true,buffering:true,paused:true,delayed:true,clock:50,position:10,earliest:0,latest:49.9};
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
$("bc-mini-toggle").checked=true;
$("bc-session-toggle").checked=true;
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
assert.equal($("bc-frame").dataset.look,"modern");
assert.equal($("bc-fit").dataset.screen,"flat");
assert.ok($("bc-monitor-option").hidden && $("bc-tint-option").hidden);
$("bc-style").value="vintage";
$("bc-monitor").checked=$("bc-tint").checked=true;
$("bc-style").onchange();
assert.equal($("bc-fit").dataset.screen,"vintage");
assert.equal($("bc-frame").dataset.tint,"on");
$("bc-tint").checked=false;
$("bc-tint").onchange();
assert.equal($("bc-frame").dataset.tint,"off");
assert.equal($("bc-fit").dataset.screen,"vintage");
$("bc-style").value="nineties";
$("bc-monitor").checked=false;
$("bc-monitor").onchange();
assert.equal($("bc-fit").dataset.screen,"flat");
assert.equal($("bc-frame").dataset.look,"nineties");
assert.equal($("bc-frame").dataset.tint,"off");
fitted=0;
for(const view of ["overview","map","cards","camera"]){
  setView(view);
  assert.ok(classes.has("bc-mini"));
  assert.ok($("bc-session-strap").innerHTML.includes("BL1"));
  assert.equal($("history").parentElement,$("map"));
  assert.equal(broadcast.pick(last),last);
}
assert.equal(fitted,4);
$("bc-enlarge").onclick();
assert.equal(workspace.dataset.view,"broadcast");
assert.equal($("history").parentElement,$("broadcast"));
assert.ok(!classes.has("bc-mini"));
assert.equal(fitted,5);
last.rows=[{pos:1,plid:5,name:"<Driver>",name_runs:[[2,"<Driver>"]],last_ms:71220,fastest:true,best_ms:71220}];
$("bc-on-air-toggle").checked=true;
last.session.on_air=5;
last.fastest={name:"<Driver>",ms:71220};
last.flags={finish:true,yellow:[]};
Object.assign(last.session,{clock_ms:80000,laps_total:6,leader_lap:6,cars:1});
logRevision=last.event_revision=1;
logEntries=[{kind:"fastest",at_ms:80000,value:71220,name:"<Driver>"}];
$("bc-record-toggle").checked=true;
broadcast.sample(last);
last={...last,session:{...last.session,on_air:7},rows:[...last.rows,{pos:2,plid:7,name:"Current"}]};
v.delayed=true;
v.position=v.clock-.3;
broadcast.refresh();
assert.equal($("bc-on-air-name").innerHTML,"");
const empty=broadcast.pick(last);
assert.equal(empty.live,false);
assert.deepEqual(empty.rows,[]);
assert.deepEqual(empty.flags.yellow,[]);
assert.ok(!empty.flags.finish && !empty.fastest && !empty.session.leader_lap && !empty.session.cars);
assert.deepEqual(broadcast.entries(),[]);
assert.equal($("bc-event-strap").innerHTML,"");
assert.equal($("bc-session-strap").innerHTML,"");
v.position=v.clock;
broadcast.refresh();
assert.match($("bc-on-air-name").innerHTML,/class="lfs-ink c2">&lt;Driver&gt;/);
assert.equal(broadcast.entries()[0].kind,"fastest");
assert.match($("bc-event-strap").innerHTML,/1:11.220/);
v.delayed=false;
broadcast.refresh();
assert.equal($("bc-on-air-name").innerHTML,"Current");
assert.ok($("bc-session-strap").innerHTML.includes("&lt;Driver&gt;"));
assert.ok($("bc-session-strap").innerHTML.includes("1:11.220"));
last.rows[1].speed_kmh=141.7;
broadcast.access({director:{allowed:true,target:5},rows:last.rows},()=>{});
$("bc-cam").onclick();
assert.equal($("camera-kmh").textContent,"…");
assert.equal($("bc-on-air-name").innerHTML,"Current");
broadcast.access({director:{allowed:true,target:7},rows:last.rows},()=>{});
assert.equal($("camera-kmh").textContent,"142");
last.session.on_air=null;
broadcast.refresh();
assert.equal($("camera-kmh").textContent,"—");
assert.equal($("bc-on-air-name").innerHTML,"");
assert.ok(!$("bc-session-strap").innerHTML.includes(" on-air"));
broadcast.access(null,null);
assert.equal(broadcast.pedalsKey,undefined);
const fullViewFits=fitted;
$("bc-mini-toggle").checked=false;
setView("overview");
assert.ok(!classes.has("bc-mini") && v.active);
assert.equal(fitted,fullViewFits);
$("bc-mini-toggle").checked=true;
setView("map");
$("bc-stop").onclick();
assert.ok(!classes.has("bc-mini") && !v.active);
assert.equal(made,1);
assert.equal(returned,1);
""")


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
let v={active:false,buffering:false,delayed:false}, starts=[], posts=[];
createBroadcastVideo=()=>({state:()=>v,async start(...args){starts.push(args);return v.active=true;},
  stop(){v.active=false},setBuffer(){throw Error("unexpected recorder")}});
last={live:true,me:{row:0},rows:[{name:"Driver",pos:1}],session:{track:"BL1",epoch:2,mode:"race"}};
lastSeen=Date.now();
renderLog=()=>{}; draw=()=>{};
fitBroadcastWindow=()=>()=>{};
$("bc-mini-toggle").checked=$("bc-record-toggle").checked=true;
$("bc-session-toggle").checked=$("bc-event-toggle").checked=true;
$("bc-style").value="vintage";
$("bc-tint").checked=$("bc-monitor").checked=true;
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
assert.ok($("bc-layers").hidden && $("bc-graphics").hidden && $("bc-mini-option").hidden);
assert.ok($("bc-on-air").hidden && !$("bc-on-air-name").innerHTML);
assert.ok($("bc-enlarge").hidden && !$("bc-fullscreen").hidden);
assert.ok(!$("bc-event-strap").innerHTML && !$("bc-session-strap").innerHTML);
$("bc-style").onchange();
assert.equal($("bc-frame").dataset.look,"modern");
assert.equal($("bc-frame").dataset.tint,"off");
assert.equal($("bc-fit").dataset.screen,"flat");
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
assert.ok($("bc-cam").hidden && $("bc-layers").hidden && $("bc-graphics").hidden);
assert.ok($("view-broadcast").hidden && $("bc-enlarge").hidden && !posts.length);
assert.deepEqual(starts,[[false,false,true],[true,false,false]]);
})().catch(error=>{console.error(error);process.exitCode=1;});
""")
