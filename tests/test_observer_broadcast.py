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
assert.equal(gap(0.01,11,0),"+0.011");
assert.equal(gap(1.17,null,0),"+1.2");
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
  // The case of the monitor is drawn around a box of the picture's size.
  assert.deepEqual($("bc-case").style,{width:frame.style.width,height:frame.style.height});
}
""")


def test_every_broadcast_style_frames_the_picture_as_a_monitor():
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
        "calc(-1 * var(--chin)); }"
    ) in style
    # Modern, 1990s and vintage each have a case and something on its lower edge.
    for screen in ("flat", "nineties", "vintage"):
        assert f"[data-screen={screen}] #bc-case::before {{ border-radius:" in style, screen
        assert f"[data-screen={screen}] #bc-case::after {{ left:" in style, screen
    # Nothing is drawn over the picture of the modern monitor.
    assert "[data-screen=flat] #bc-frame::after" not in style
    # LFS draws up to the last pixel of the lower corners: the glass is round at the top only.
    radii = re.findall(r"\[data-screen=\w+\] #bc-frame \{ border-radius:([^;]+);", style)
    assert len(radii) == 2 and all(" 0 0 / " in radius for radius in radii)
    # In full screen the modern monitor is the one on the desk. The period ones stay.
    assert (
        "main[data-fullscreen] #bc-fit[data-screen=flat] { --rim:0px; --chin:0px; inset:0; }"
        in style
    )
    assert "main[data-fullscreen] [data-screen=flat] #bc-case { display:none; }" in style
    assert "main[data-fullscreen] #bc-fit[data-screen=nineties]" not in style
    # The small player keeps a thin case and drops the controls of the period monitors.
    assert "main.bc-mini:not([data-fullscreen]) #bc-fit { --rim:4px; --chin:8px; }" in style
    assert (
        "main.bc-mini:not([data-fullscreen]) :is([data-screen=nineties],[data-screen=vintage]) "
        "#bc-case::after {"
    ) in style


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
             current_sectors:[{ms:20320}],prior_clocks:[{lap:4}],trace:[[4,0,350],[5,1,145]]};
const frame = {live:true,session:{mode:"race",sectors:3,on_air:3},rows:[car]};
history.push(frame,2);
history.push({...frame,rows:[{...car,best_ms:59000,best_lap_sectors_ms:[21000,20000,18000]}]},3);
const past=history.at(2.1), row=past.rows[0];
assert.equal(markClass(row.current_sectors[0],row,0)," bad");
assert.equal(progressClass(past,row),"losing");
assert.equal(progressClass(history.at(3),history.at(3).rows[0]),"gaining");
assert.ok(!("prior_clocks" in row) && car.prior_clocks.length===1 && !("pastCamera" in past));
assert.ok(!("trace" in row) && car.trace.length===2);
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
broadcast.access(null,null);
assert.ok($("bc-play").disabled);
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


def test_spectator_battle_and_timed_pit_alerts_use_the_playhead():
    _run_page_script(r"""
const assert = require("node:assert/strict");
T = {bc_battle:"Fight for P{pos}",log_stop:"stop {number}",
     log_pit:"enters",log_pit_exit:"leaves",log_leader:"leads"};
const rows = [
  {pos:1,plid:1,name:"<Lead>"},
  {pos:2,plid:2,name:"B",int_ms:126,gap_ms:126},
  {pos:3,plid:3,name:"C",int_s:1.55,laps_down:1}
];
const frame = {live:true,session:{mode:"race",clock_ms:60000,replay:true,replay_ms:1010},rows,
  battles:[{front:1,rear:2,gap_ms:126},{front:2,rear:3,gap_ms:1550}]};
assert.match(broadcastBattle(frame,null).html,/&lt;Lead&gt;.*0\.126/);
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
for(const view of ["overview","map","cards"]){
  setView(view);
  assert.ok(classes.has("bc-mini"));
  assert.equal($("bc-event-strap").innerHTML,"");
  assert.equal($("history").parentElement,$("map"));
  assert.equal(broadcast.pick(last),last);
}
assert.equal(fitted,3);
$("bc-enlarge").onclick();
assert.equal(workspace.dataset.view,"broadcast");
assert.equal($("history").parentElement,$("broadcast"));
assert.ok(!classes.has("bc-mini"));
assert.equal(fitted,4);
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
assert.match($("bc-on-air-name").innerHTML,/class="lfs-ink c2">&lt;Driver&gt;/);
assert.equal(broadcast.entries()[0].kind,"fastest");
assert.match($("bc-event-strap").innerHTML,/1:11.220/);
v.delayed=false;
broadcast.refresh();
assert.equal($("bc-on-air-name").innerHTML,"Current");
assert.match($("bc-event-strap").innerHTML,/&lt;Driver&gt;.*1:11.220/);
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
assert.equal($("bc-on-air-name").innerHTML,"Current");
broadcast.access({director:{allowed:true,target:7},rows:last.rows},()=>{});
assert.equal($("camera-kmh").textContent,"142");
last.session.on_air=null;
broadcast.refresh();
assert.equal($("camera-kmh").textContent,"—");
assert.equal($("bc-on-air-name").innerHTML,"");
assert.ok(!$("bc-on-air").hidden); // Reserve the band's space across a camera cut.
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


def test_escape_closes_layers_without_stealing_it_from_the_style_selector():
    _guest(r"""
LFS_REMOTE.engineer=false;
const events={}, layers=$("bc-layers");
let focused=false;
window.addEventListener=(type,handler)=>{events[type]=handler;};
layers.querySelector=selector=>{
  assert.equal(selector,"summary");
  return {setAttribute(){},focus(){focused=true;}};
};
openPage();
await $("bc-start").handlers.click();
connected();
layers.open=true;
events.keydown({key:"Escape",target:{tagName:"SELECT"}});
assert.ok(layers.open && !focused);
events.keydown({key:"Escape",target:{tagName:"INPUT"}});
assert.ok(!layers.open && focused && v.active);
assert.equal(joins,1);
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
  assert.ok($("bc-cam").hidden && $("bc-transport").hidden && $("bc-layers").hidden);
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
let v={active:false,buffering:false,delayed:false}, starts=[], posts=[];
createBroadcastVideo=()=>({state:()=>v,async start(...args){starts.push(args);return v.active=true;},
  stop(){v.active=false},setBuffer(){throw Error("unexpected recorder")}});
last={live:true,me:{row:0},rows:[{name:"Driver",pos:1}],session:{track:"BL1",epoch:2,mode:"race"}};
lastSeen=Date.now();
renderLog=()=>{}; draw=()=>{};
fitBroadcastWindow=()=>()=>{};
$("bc-mini-toggle").checked=$("bc-record-toggle").checked=true;
$("bc-event-toggle").checked=true;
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
assert.ok(!$("bc-event-strap").innerHTML);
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
