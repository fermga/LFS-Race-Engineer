"""Run the remote guest page with a simulated browser and no network."""

from lfs_telemetry.app.observer_broadcast import BROADCAST_PANEL
from tests.test_observer_camera_view import _CAMERA_DOM
from tests.test_observer_peer import _check
from tests.test_observer_server import _run_page_script


def test_remote_viewer_sends_one_complete_receive_only_offer_and_releases_the_token():
    _check(r"""
globalThis.LFS_REMOTE = {video:true,audio:false,engineer:true};
const guest = createBroadcastPeer(()=>{});
assert.equal(await guest.publish(input),false);
assert.equal(connections.length,0);
gathering = true;
const joined = guest.join();
await flush();
const [pc] = connections;
assert.equal(pc.opts.bundlePolicy,"max-bundle");
assert.deepEqual(pc.opts.iceServers,[{urls:"stun:stun.cloudflare.com:3478"}]);
assert.deepEqual(pc.transceivers,[{kind:"video",direction:"recvonly"}]);
assert.equal(messages.length,0);
pc.localDescription.sdp = [
  "v=0","o=- 10 2 IN IP4 192.168.3.8","s=-","t=0 0","m=video 54545 UDP/TLS/RTP/SAVPF 96",
  "c=IN IP4 192.168.3.8","a=recvonly","a=rtcp:54545 IN IP4 192.168.3.8",
  "a=candidate:1 1 UDP 4321 192.168.3.8 54545 typ host",
  "a=candidate:2 1 UDP 4321 x.local 54545 typ host",
  "a=candidate:3 1 udp 1234 203.0.113.8 6555 typ srflx raddr 192.168.3.8 rport 54545",
  "a=end-of-candidates",""].join("\r\n");
pc.iceGatheringState = "complete";
pc.onicegatheringstatechange();
assert.ok(await joined);
await flush();
const offer = JSON.parse(messages[0].opts.body);
assert.deepEqual(Object.keys(offer).sort(),["action","sdp"]);
assert.ok(offer.sdp.includes("203.0.113.8 6555 typ srflx raddr 0.0.0.0 rport 0"));
assert.doesNotMatch(offer.sdp,/192\.168|54545|\.local/);
const picture = track("video"), unwanted = track("audio");
pc.ontrack({track:picture}); pc.ontrack({track:unwanted});
assert.equal(unwanted.readyState,"ended");
assert.equal(guest.state().stream,null);
pc.change("connected");
assert.equal(guest.state().stream.getVideoTracks()[0],picture);
guest.stop();
assert.equal(picture.readyState,"ended");
assert.deepEqual(messages.map(x=>x.action),["join","poll","stop"]);
for(const message of messages) {
  assert.equal(message.url,"video");
  assert.equal(message.opts.credentials,"same-origin");
  assert.equal(message.opts.mode,"same-origin");
  assert.equal(message.opts.referrerPolicy,"origin");
  assert.equal(message.opts.redirect,"error");
  if (message.action !== "join") assert.equal(message.token,"guest");
}
""")


def test_audio_is_opt_in_and_the_remote_peer_can_retry_after_gathering_failure():
    _check(r"""
globalThis.LFS_REMOTE = {video:false,audio:false};
assert.equal(await createBroadcastPeer(()=>{}).join(),false);
globalThis.LFS_REMOTE = {video:true,audio:true};
const guest = createBroadcastPeer(()=>{});
gathering = true;
const pending = guest.join();
await flush();
assert.deepEqual(connections[0].transceivers.map(x=>x.kind),["video","audio"]);
await advance(10000);
assert.ok(guest.state().role);
await advance(12000);
assert.equal(await pending,false);
assert.ok(guest.state().error && connections[0].closed);
assert.equal(messages.length,0);
gathering = false;
assert.ok(await guest.join());
connections[1].change("failed");
assert.ok(guest.state().error && !guest.state().role);
assert.equal(messages.at(-1).action,"stop");
""")


_PAGE = r"""
(async () => {
const assert = require("node:assert/strict");
globalThis.LFS_REMOTE = {video:true,audio:true,engineer:true};
globalThis.isSecureContext = true;
globalThis.location = {hostname:"localhost",hash:"#camera="+"c".repeat(36),protocol:"https:"};
let operatorCalls = 0;
globalThis.history = {replaceState(){ operatorCalls++; }};
globalThis.fetch = () => { throw Error("Unexpected network request"); };
const elements = {}, classes = new Set();
function node(id) {
  return elements[id] ||= {id, dataset:{},style:{},handlers:{}, classList:{
    toggle(name,on){if(on) classes.add(name);else classes.delete(name)},
    remove(name){classes.delete(name)}},
    addEventListener(name,fn){this.handlers[name]=fn},setAttribute(){},getAttribute(){},focus(){},
    getContext(){return null},
    append(child){child.parentElement=this},insertBefore(child){this.append(child)}};
}
let notice = null;
global.document = {getElementById:node,createElement:node,body:{replaceChildren(p){notice=p}}};
global.window = {addEventListener(){}};
globalThis.RTCPeerConnection = class {};
workspace = node("workspace"); workspace.dataset.view="broadcast";
$("views").querySelectorAll=()=>[];
const v = {active:false,audio:true,muted:true,buffering:false,delayed:false,rate:1};
let notifications, viewer = {}, joins = 0;
createBroadcastVideo = () => ({state:()=>v,receive(){v.active=true;},stop(){v.active=false;},
  setMuted(on){v.muted=on;}});
createBroadcastPeer = notify => {
  notifications = notify;
  return {state:()=>viewer,
    join(...args){assert.equal(args.length,0);joins++;viewer={role:"viewer"};notify();},
    stop(){if(viewer.role){viewer={};notify();}}};
};
fitBroadcastWindow = local => {assert.equal(local,false); return ()=>{};};
draw = renderLog = ()=>{};
let desk = [];
directorPanel = () => ({show(state){ if (state !== desk.at(-1)) desk.push(state); },
  welcome(){ assert.fail("Nothing opens by itself for a guest"); }});
last = {live:true,rows:[],flags:{yellow:[]},session:{track:"BL1",epoch:2,mode:"race",replay:true}};
lastSeen = Date.now();
T.bc_remote_ended = "Ended";
assert.equal(cameraAccess("c".repeat(36)),null);
assert.equal(operatorCalls,0);
setupFollow();
assert.equal($("follow-label").textContent,"map_follow");
function openPage(){
  broadcast=setupBroadcast();
  broadcast.sample(last);broadcast.refresh();
}
function connected(){
  viewer = {role:"viewer",stream:{},connected:true}; notifications();
}
"""


def _guest(script: str) -> None:
    _run_page_script(
        _PAGE + script + "\n})().catch(err=>{console.error(err);process.exitCode=1;});"
    )


def test_timing_without_video_and_browsers_without_webrtc_do_not_offer_local_capture():
    _guest(r"""
LFS_REMOTE.video = false;
assert.equal(setupBroadcast(),null);
assert.ok($("view-broadcast").hidden && $("broadcast").hidden);
LFS_REMOTE.video = true;
delete globalThis.RTCPeerConnection;
openPage();
assert.equal($("bc-summary").textContent,"bc_remote_unsupported");
assert.ok($("bc-start").hidden && $("bc-join").hidden && $("bc-audio-option").hidden);
assert.equal(joins,0);
""")


def test_remote_engineer_always_has_a_clean_view_even_while_waiting_for_driver_data():
    _guest(r"""
last={live:false,session:{waiting_driver:true},rows:[]};
openPage();
// A stale spectator tab must not strand an engineer without a driver yet.
assert.equal(workspace.dataset.view,"overview");
assert.ok($("view-broadcast").hidden && !$("broadcast").hidden);
assert.ok(classes.has("bc-ready") && classes.has("bc-mini"));
assert.equal(joins,0);
assert.equal($("bc-summary").textContent,"bc_remote_intro");
assert.equal($("bc-start").textContent,"bc_remote_watch");
assert.ok(!$("bc-start").hidden && $("bc-join").hidden && $("bc-code-help").hidden);
$("bc-code").value="123456"; $("bc-join").onsubmit({preventDefault(){}});
assert.equal(joins,0);
await $("bc-start").handlers.click();
assert.ok($("bc-start").disabled && !$("bc-stop").hidden);
viewer = {error:true,joinStatus:403}; notifications();
assert.equal($("bc-note").textContent,"bc_remote_error");
assert.ok(!remoteEnded && !$("bc-start").disabled && last.session.waiting_driver);
await $("bc-start").handlers.click(); connected();
assert.equal(joins,2);
assert.ok($("bc-share").hidden && $("bc-cam").hidden && $("bc-transport").hidden);
assert.ok(v.active && v.muted && !$("bc-sound").hidden);
$("bc-sound").onclick(); assert.ok(!v.muted);
workspace.dataset.view="map";broadcast.viewChanged();
assert.ok(classes.has("bc-mini"));
$("bc-stop").onclick();
assert.ok(!v.active && classes.has("bc-mini") && classes.has("bc-ready"));
assert.ok(!$("bc-start").hidden && !$("bc-start").disabled && $("bc-stop").hidden);
assert.equal(workspace.dataset.view,"map");
""")


def test_spectator_standings_are_outside_the_video():
    assert 'id="bc-session-' not in BROADCAST_PANEL
    assert 'id="bc-board"' in BROADCAST_PANEL


def test_guest_spectator_needs_no_camera_grant_or_video_token_for_timing():
    _guest(r"""
LFS_REMOTE.engineer=false;
openPage();
await $("bc-start").handlers.click(); connected();
broadcast.access({director:{target:1}},()=>assert.fail("Unexpected camera request"));
assert.ok($("bc-cam").hidden && $("bc-transport").hidden && !remoteCameraGrant);
let calls = 0;
globalThis.fetch = async (url,opts)=>{
  assert.equal(url,"state.json");
  assert.equal(opts.credentials,"same-origin");
  assert.equal(opts.mode,"same-origin");
  assert.equal(opts.redirect,"error");
  calls++;
  assert.equal(opts.headers?.["X-LFS-Pedals"],undefined);
  assert.equal(opts.headers?.Authorization,undefined);
  assert.equal(opts.body,undefined);
  return {ok:true,json:async()=>last};
};
await json("state.json");
broadcast.refresh();
await json("state.json");
assert.equal(calls,2);
assert.ok(v.active && joins===1 && !remoteCameraGrant);
""")


def test_camera_grant_comes_from_the_timing_header_and_never_promotes_an_engineer():
    _guest(r"""
let now=5000, granted=true, denied=false, sends, renders=0, mounts=0;
const requests=[];
const flush=()=>new Promise(resolve=>setImmediate(resolve));
Date.now=()=>now;
globalThis.fetch=async (path,options)=>{
  if(path==="state.json") return {
    ok:true,headers:{get:key=>granted && key==="X-LFS-Camera" ? "1" : null},
    json:async()=>last
  };
  requests.push({path,options});
  if(denied) return {status:403,ok:false};
  return {status:200,ok:true,json:async()=>({ok:true,director:{allowed:true,token:9},rows:[],
    replay:{token:4,position_ms:20,length_ms:3000}})};
};
cameraControls=send=>{
  mounts++;sends=send;
  return {render(){renders++},disable(){}};
};
await json("state.json");
assert.equal(remoteCameraGrant,false);
assert.equal(cameraAccess(),null);
LFS_REMOTE.engineer=false;
const sync=cameraAccess("c".repeat(36));
openPage();
const sample=async()=>{
  now+=400;lastSeen=now;
  sync(await json("state.json"));
  await flush();
};
granted=false;
await sample();
assert.equal(requests.length,0);
assert.equal(operatorCalls,0); // A fragment cannot enable the guest's camera.
assert.deepEqual(desk,["locked"]);
granted=true;
await sample();
assert.equal(renders,1);
assert.equal(desk.at(-1),"open");
assert.ok(!$("bc-cam").hidden && $("bc-transport").hidden && remoteCameraGrant);
for(const bad of [{token:9,auto:true},{token:9,hud:"tyres"},{token:9,plid:4,view:3,hud:"off"},
  {token:9,plid:4,view:3,paused:true},
  {token:9,plid:4,view:4},{token:9,plid:4,view:255,skins:true},{token:4,position_ms:200}]){
  await sends(JSON.stringify(bad),()=>true);
}
assert.equal(requests.length,1);
const command={token:9,plid:4,view:255,suggestion:8};
await sends(JSON.stringify(command),()=>true);
assert.deepEqual(requests.map(r=>r.path),["camera.json","camera"]);
for(const {path,options} of requests){
  assert.equal(options.credentials,"same-origin");
  assert.equal(options.referrerPolicy,"origin");
  assert.equal(options.redirect,"error");
  assert.equal(options.mode,"same-origin");
  assert.equal(options.headers.Authorization,undefined);
  if(path==="camera"){
    assert.equal(options.method,"POST");
    assert.equal(options.headers["Content-Type"],"application/json");
    assert.deepEqual(JSON.parse(options.body),command);
  }else assert.equal(options.method,"GET");
}
granted=false;
await sample();
assert.equal(desk.at(-1),"locked");
assert.ok($("bc-cam").hidden && !remoteCameraGrant && !remoteEnded);
await sends(JSON.stringify(command),()=>true);
assert.equal(requests.length,2);
granted=true;
await sample();
assert.equal(mounts,1);
assert.equal(renders,2);
denied=true;
await sends(JSON.stringify(command),()=>true);
assert.ok(!remoteEnded && last.live && $("bc-cam").hidden && !remoteCameraGrant);
denied=false;
await sample();
denied=true;
await sample();
sync(last);
assert.deepEqual(desk,["locked","open","locked","open","locked"]);
assert.ok(!remoteEnded && last.live && $("bc-cam").hidden);
""")


def test_revoking_during_camera_poll_prevents_late_render_and_queued_cut_after_regrant():
    _guest(r"""
LFS_REMOTE.engineer=false;
const sync=cameraAccess(), flush=()=>new Promise(resolve=>setImmediate(resolve));
const picture={ok:true,status:200,json:async()=>({director:{token:2},rows:[]})};
let now=10000, send, pending, renders=0, requests=0, aborted=false;
Date.now=()=>now; lastSeen=now;
cameraControls=post=>{send=post;return {render(){renders++},disable(){}}};
globalThis.fetch=async(path,options)=>{
  if(++requests===1) return picture;
  options.signal.addEventListener("abort",()=>{aborted=true});
  return new Promise(resolve=>pending=resolve);
};
remoteCameraGrant=true;
sync(last);await flush();
now+=400;
sync(last);
const queued=send(JSON.stringify({token:2,plid:1,view:3}),()=>true);
remoteCameraGrant=false;sync(last);
remoteCameraGrant=true;sync(last);
pending(picture);await queued;await flush();
assert.ok(aborted && !remoteEnded);
assert.equal(renders,1);
assert.equal(requests,2);
""")


def test_remote_spectator_can_watch_an_alert_or_change_views_but_never_select_auto_or_hud():
    _run_page_script(
        "globalThis.LFS_REMOTE={engineer:false};\n"
        + _CAMERA_DOM
        + r"""
const rows=[{plid:1,name:"TV"},{plid:2,name:"Driver"}];
const director={allowed:true,token:7,leader:2,target:1,view:2,auto:true,
  suggestions:[{id:4,plid:2,name:"Driver",kind:"battle",label:"Fight"}]};
controls.render({director,rows},false);
assert.ok($("camera-auto").hidden && $("camera-auto").disabled);
assert.ok($("camera-hud").hidden && !$("camera-hud").children.length);
click($("camera-auto"));
click($("camera-leader"));
click($("camera-views").children[1]);
click($("camera-alerts").children[0].querySelector("button"));
assert.deepEqual(commands,[{token:7,plid:2,view:255},{token:7,plid:1,view:3},
  {token:7,plid:2,view:255,suggestion:4}]);
"""
    )


def test_a_revoked_timing_session_discards_the_driver_picture_and_stops_the_video():
    _guest(r"""
openPage();
await $("bc-start").handlers.click(); connected();
assert.ok(v.active);
let calls=0;
globalThis.fetch = async ()=>{calls++;return {ok:false,status:403};};
await tick(); await tick();
assert.equal(calls,1);
assert.ok(!last && !v.active && !broadcast && !viewer.role);
assert.equal(notice.textContent,"Ended");
""")


def test_missing_timing_alone_cannot_end_a_connected_viewer():
    _guest(r"""
last.me={row:0,fuel_pct:51};
last.rows=[{plid:7,name:"Driver"}];
openPage();
await $("bc-start").handlers.click();connected();
let expired;
globalThis.setTimeout=(fn,ms)=>{assert.equal(ms,LOST_MS); expired=fn; return 1;};
broadcast.lost();
expired?.();
assert.ok(v.active && viewer.connected);
assert.equal(joins,1);
broadcast.stop();
assert.ok(!v.active && !viewer.role);
""")


def test_temporary_timing_outage_clears_the_picture_and_resumes_without_a_new_invitation():
    _guest(r"""
let now=5000, calls=0;
Date.now=()=>now;
last.me={row:0,fuel_pct:51};
last.rows=[{plid:7,name:"Driver"}];
openPage();
await $("bc-start").handlers.click();connected();
updateMarkup($("driver-extras"),"Fuel 51%");
globalThis.fetch=async()=>{
  calls++;
  if(calls===1) throw Error("offline");
  if(calls===2) return {status:530,ok:false};
  return {status:200,ok:true,json:async()=>({session:{},flags:{yellow:[]},live:true,
    rows:[{plid:7,name:"Driver"}],me:{row:0,fuel_pct:23}})};
};
await tick();
assert.ok(classes.has("remote-hold") && !last.me && !last.rows.length);
assert.equal($("driver-extras").innerHTML,"");
assert.equal($("remote-wait").textContent,"remote_retry");
await tick();
assert.equal(calls,1);
now+=16000;
await tick();
assert.ok(!remoteEnded && !notice && v.active);
now+=1100;
await tick();
assert.equal(last.me.fuel_pct,23);
assert.ok(!classes.has("remote-hold") && $("remote-wait").hidden);
assert.equal(joins,1);
""")


def test_remote_pause_and_disconnect_discard_pending_maps_even_on_the_same_track():
    _guest(r"""
const requests = [];
globalThis.fetch = (url,{signal}) => new Promise(resolve => requests.push({url,signal,resolve}));
const original = updateTrack("BL1");
pauseRemote(true);
assert.ok(requests[0].signal.aborted);
assert.equal(trackName,null);
resumeRemote();
const resumed = updateTrack("BL1");
assert.equal(requests.length,2);
requests[0].resolve({ok:true,json:async()=>({})});
await original;
assert.equal(retryTrackAt,0);
assert.ok(!requests[1].signal.aborted);
endRemote();
assert.ok(requests[1].signal.aborted);
requests[1].resolve({ok:true,json:async()=>({track:"BL1",xy:[[1,1]]})});
await resumed;
assert.equal(track,null);
assert.equal(trackName,null);
assert.equal(retryTrackAt,0);
""")


def test_grid_wait_keeps_the_engineer_tab_and_stream_without_the_previous_telemetry():
    _guest(r"""
last.me={row:0,fuel_pct:33};
last.rows=[{plid:1,name:"Driver"}];
openPage();
await $("bc-start").handlers.click(); connected();
workspace.dataset.view="driver";
broadcast.viewChanged();
updateMarkup($("driver-times"),"Previous lap");
drawInputs({throttle_pct:99,brake_pct:0,clutch_pct:35,steer_deg:7});
logEntries=[{name:"Driver",kind:"fastest"}];
let next={session:{waiting_driver:true}};
globalThis.fetch=async path=>{
  assert.equal(path,"state.json");
  return {status:200,ok:true,json:async()=>next};
};
await tick(); await tick();
assert.equal(workspace.dataset.view,"driver");
assert.equal($("remote-wait").textContent,"remote_waiting");
assert.ok(!last.me && !logEntries.length && !last.rows.length);
assert.equal($("driver-times").innerHTML,"");
assert.equal($("val-throttle").textContent,"—");
assert.ok(v.active && classes.has("bc-mini") && classes.has("remote-hold"));
assert.equal($("bc-label").textContent,"bc_driver_view");
assert.ok($("bc-cam").hidden);
next={session:{},live:true,flags:{yellow:[]},rows:[{plid:5}],me:{row:0}};
await tick();
assert.ok(last.live && v.active && !$("state").hidden);
assert.ok(!classes.has("remote-hold") && $("remote-wait").hidden);
assert.equal(workspace.dataset.view,"driver");
assert.equal(joins,1);
""")


def test_player_does_not_stop_the_viewer_before_its_own_pagehide_handoff():
    _guest(r"""
let hide;
window.addEventListener=(name,fn)=>{if(name==="pagehide") hide=fn};
openPage();
connected();
assert.ok(v.active);
// Window may run the player's listener before the peer's listener.
hide({persisted:false});
assert.ok(v.active && viewer.connected);
viewer = {};
notifications();
assert.ok(!v.active);
""")


def test_only_confirmed_disconnect_revokes_access_and_a_failed_post_can_be_retried():
    _guest(r"""
const requests=[];
let hide;
window.addEventListener=(name,fn)=>{if(name==="pagehide") hide=fn};
globalThis.fetch=async (path,opts)=>{
  requests.push({path,opts});
  return {status:requests.length===1 ? 502 : 200};
};
let confirmed=false;
globalThis.confirm=message=>{assert.equal(message,"remote_leave_confirm");return confirmed;};
setupRemoteLeave();
openPage();
const leave=$("remote-leave");
assert.ok(!leave.hidden);
hide();
await leave.handlers.click();
assert.equal(requests.length,0);
confirmed=true;
await leave.handlers.click();
assert.ok(!remoteEnded && !leave.disabled && !$("remote-error").hidden);
assert.equal($("remote-error").textContent,"remote_leave_failed");
await Promise.all([leave.handlers.click(),leave.handlers.click()]);
assert.equal(requests.length,2);
for(const {path,opts} of requests){
  assert.equal(path,"leave");
  assert.equal(opts.method,"POST");
  assert.equal(opts.credentials,"same-origin");
  assert.equal(opts.mode,"same-origin");
  assert.equal(opts.referrerPolicy,"origin");
  assert.equal(opts.redirect,"error");
  assert.deepEqual(opts.headers,{"Content-Type":"application/json"});
  assert.deepEqual(JSON.parse(opts.body),{action:"leave"});
}
assert.ok(remoteEnded && !last && !broadcast);
assert.equal(notice.textContent,"remote_left");
""")


def test_spectator_without_video_can_leave_an_already_revoked_session():
    _guest(r"""
LFS_REMOTE.engineer=LFS_REMOTE.video=false;
globalThis.fetch=async()=>({status:403});
globalThis.confirm=()=>true;
setupRemoteLeave();
assert.equal(setupBroadcast(),null);
await $("remote-leave").handlers.click();
assert.ok(remoteEnded && !last && !broadcast);
assert.equal(notice.textContent,"remote_left");
""")


def test_a_guest_only_fetches_the_event_log_while_it_is_on_show():
    _guest(r"""
LFS_REMOTE.engineer=false;
globalThis.matchMedia=()=>({matches:true});
openPage();
await $("bc-start").handlers.click(); connected();
workspace.dataset.view="overview";
broadcast.viewChanged();
assert.ok(mapHidden() && classes.has("bc-mini"));
let calls = 0;
json = async path=>{
  assert.equal(path,"events.json");
  calls++;
  return {revision:last.event_revision,events:[{at_ms:2100,kind:"pit",name:"Box"}]};
};
last.event_revision = 1;
await syncLog(1);
assert.equal(calls,0);  // Nothing over the picture needs the list.
workspace.dataset.view="map";
broadcast.viewChanged();
assert.ok(!mapHidden());
await syncLog(1); await syncLog(1);
assert.equal(calls,1);
assert.equal(logEntries[0].name,"Box");
""")


def test_local_recorder_matches_late_history_by_revision_even_outside_the_video_tab():
    _guest(r"""
delete globalThis.LFS_REMOTE;
globalThis.isSecureContext=false;
globalThis.matchMedia=()=>({matches:true});
workspace.dataset.view="overview";
v.active=v.buffering=true;
v.clock=1;
last.session.replay=false;
logRevision=1;
logEntries=[{name:"Previous"}];
last.event_revision=2;
openPage();
assert.ok(mapHidden());
let finish;
json=async()=>new Promise(resolve=>{finish=resolve;});
const first=syncLog(2);
v.clock=2;
last.event_revision=3;
broadcast.sample(last);
finish({revision:2,events:[{name:"Early"}]});
await first;
assert.equal(logRevision,1); // The earlier log belongs only to the recording.
workspace.dataset.view="broadcast";
v.delayed=true;
v.position=1;
assert.deepEqual(broadcast.entries(),[{name:"Early"}]);
v.position=2;
assert.deepEqual(broadcast.entries(),[]);
json=async()=>({revision:3,events:[{name:"Later"}]});
await syncLog(3);
assert.deepEqual(broadcast.entries(),[{name:"Later"}]);
v.position=1;
assert.deepEqual(broadcast.entries(),[{name:"Early"}]);
last.session.epoch++;
v.clock=3;
broadcast.sample(last);
assert.deepEqual(broadcast.entries(),[]);
""")


def test_the_viewer_learns_why_the_video_failed_and_forgets_it_with_the_next_attempt():
    _check(r"""
globalThis.LFS_REMOTE = {video:true,audio:false,engineer:true};
const plain = globalThis.fetch;
let refusal = null;
globalThis.fetch = async (url,opts) => {
  const cmd = JSON.parse(opts.body);
  if (!refusal || cmd.action !== refusal[0]) return plain(url,opts);
  messages.push({...cmd,url,opts});
  return {ok:false,status:refusal[1],json:async () => {
    if (refusal[2] === undefined) throw new SyntaxError("no body");
    return refusal[2];
  }};
};
const guest = createBroadcastPeer(()=>{});
const said = () => [guest.state().error,guest.state().reason];
assert.deepEqual(said(),[false,""]);

// The host refuses the offer, and says that it is this side.
refusal = ["join",400,{reason:"guest"}];
assert.equal(await guest.join(),false);
assert.deepEqual([...said(),guest.state().joinStatus],[true,"guest",400]);
// A refusal without a word, or with something that is not one.
for (const body of [undefined,null,{},{reason:7},{reason:null},{reason:["nat"]}]) {
  refusal = ["join",403,body];
  assert.equal(await guest.join(),false);
  assert.deepEqual([...said(),guest.state().joinStatus],[true,"",403]);
}
// The host gives up before the viewer arrives, and says why.
refusal = ["poll",409,{reason:"nat"}];
assert.ok(await guest.join());
await flush();
assert.deepEqual(said(),[true,"nat"]);
assert.ok(connections.at(-1).closed);
// The next attempt forgets it.
refusal = null;
assert.ok(await guest.join());
assert.deepEqual(said(),[false,""]);
// The two networks never meet.
connections.at(-1).change("failed");
assert.deepEqual(said(),[true,"path"]);
// Nor does a stop leave a cause behind.
guest.stop();
assert.deepEqual(said(),[false,""]);

// The picture was playing, and the connection goes.
assert.ok(await guest.join());
let pc = connections.at(-1);
pc.change("connected"); pc.change("failed");
assert.deepEqual(said(),[true,"lost"]);
// It was playing, and four seconds without it are enough.
assert.ok(await guest.join());
pc = connections.at(-1);
pc.change("connected"); pc.change("disconnected");
await advance(4000);
assert.deepEqual(said(),[true,"lost"]);
// It was playing, and the host ends it without a word.
assert.ok(await guest.join());
await flush();
pc = connections.at(-1);
pc.change("connected");
refusal = ["poll",403,{}];
await advance(2500);
assert.deepEqual(said(),[true,"lost"]);
// The host says why it ended what was playing.
refusal = null;
assert.ok(await guest.join());
await flush();
pc = connections.at(-1);
pc.change("connected");
refusal = ["poll",409,{reason:"window"}];
await advance(2500);
assert.deepEqual(said(),[true,"window"]);

// It never played, and the host ends it without a word: nothing is known.
refusal = null;
assert.ok(await guest.join());
await flush();
refusal = ["poll",403,{}];
await advance(650);
assert.deepEqual(said(),[true,""]);
// Thirty seconds without the host's verdict: the two networks did not meet.
refusal = null;
assert.ok(await guest.join());
await flush();
await advance(30000);
assert.deepEqual(said(),[true,"path"]);
// A browser that cannot find its own public address in twelve seconds has none to give.
gathering = true;
const pending = guest.join();
await flush();
assert.deepEqual(said(),[false,""]);
await advance(12000);
assert.equal(await pending,false);
assert.deepEqual(said(),[true,"guest"]);
""")


def test_the_note_names_the_side_that_the_video_failed_on():
    _guest(r"""
openPage();
await $("bc-start").handlers.click();
for (const [reason,text] of [["guest","bc_remote_guest"],["route","bc_remote_host_route"],
    ["window","bc_remote_host_window"],["nat","bc_remote_host_nat"],["lost","bc_remote_lost"],
    ["path","bc_remote_error"],["","bc_remote_error"],[undefined,"bc_remote_error"],
    ["relay","bc_remote_error"],["toString","bc_remote_error"],["__proto__","bc_remote_error"]]) {
  viewer = {error:true,reason}; notifications();
  assert.equal($("bc-note").textContent,text,String(reason));
  assert.ok(!remoteEnded && !$("bc-start").disabled, "timing goes on, and so can another attempt");
}
""")
