"""Exercise the browser peer without touching a real capture or network."""

import shutil
import subprocess

import pytest

from lfs_telemetry.app.observer_peer import PEER_JS


def _check(script: str) -> None:
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is optional for testing the embedded page")
    source = (
        PEER_JS
        + _BROWSER
        + "\n(async () => {\n"
        + script
        + "\n})().catch(error => { console.error(error); process.exitCode = 1; });\n"
    )
    subprocess.run(
        [node, "--unhandled-rejections=strict", "-"], input=source.encode(), timeout=8, check=True
    )


_BROWSER = r"""
const assert = require("node:assert/strict");
const flush = () => new Promise(resolve => setImmediate(resolve));
const messages = [], updates = [], connections = [], timers = new Map();
globalThis.setTimeout = (fn,ms) => { timers.set(fn,ms); return fn; };
globalThis.clearTimeout = id => timers.delete(id);
async function advance(ms) {
  for (const [fn,wait] of [...timers]) if (wait<=ms && timers.delete(fn)) fn();
  await flush();
}
let hide, signal = null, reject = false, hold, gathering = false;
globalThis.addEventListener = (name,fn) => { if(name==="pagehide") hide=fn; };
globalThis.removeEventListener = (name,fn) => { if(name==="pagehide" && fn===hide) hide=null; };
globalThis.fetch = async (url,opts) => {
  const cmd = JSON.parse(opts.body);
  messages.push({...cmd,url,opts});
  if (hold) await hold;
  return {ok:!reject, json:async () => {
    if (cmd.action==="start") return {token:"private",code:"000042"};
    if (cmd.action==="join") return {token:"guest"};
    if (cmd.action==="poll") { const sdp=signal; signal=null; return {sdp}; }
    return {};
  }};
};
function track(kind) {
  const t = new EventTarget();
  return Object.assign(t,{kind,readyState:"live",stop(){this.readyState="ended";}});
}
globalThis.MediaStream = class {
  constructor(tracks=[]) {this.tracks=tracks;}
  addTrack(t) {this.tracks.push(t);}
  removeTrack(t) {this.tracks=this.tracks.filter(x=>x!==t);}
  getVideoTracks() {return this.tracks.filter(t=>t.kind==="video");}
  getTracks() {return this.tracks;}
};
globalThis.RTCPeerConnection = class {
  constructor(opts) {
    this.opts=opts;
    this.transceivers=[];
    this.iceGatheringState=gathering?"gathering":"complete";
    connections.push(this);
  }
  addTransceiver(kind,{direction}) {this.transceivers.push({kind,direction});}
  addTrack(track) {
    const sender={track,getParameters(){return {encodings:[{}]}},async setParameters(p){this.params=p}};
    this.transceivers.push({sender});
  }
  getTransceivers(){return this.transceivers;}
  getSenders(){return this.transceivers.map(t=>t.sender);}
  async createOffer(){return {type:"offer",sdp:"my offer"};}
  async createAnswer(){return {type:"answer",sdp:"my answer"};}
  async setLocalDescription(description){this.localDescription=description;}
  async setRemoteDescription(description){this.remote=description;}
  change(state){this.connectionState=state;this.onconnectionstatechange();}
  close(){this.closed=true;}
};
const video=track("video"), sound=track("audio"), input=new MediaStream([video,sound]);
const peer=createBroadcastPeer(()=>updates.push(peer.state()));
const state=()=>peer.state();
"""


def test_host_waits_for_one_viewer_then_sends_a_limited_stream_and_releases_only_the_peer():
    _check(
        r"""
assert.ok(!state().role && !messages.length && !connections.length);
assert.ok(await peer.publish(input));
await flush();
assert.equal(state().code,"000042");
assert.equal(state().role,"host");
assert.ok(!state().stream && !connections.length);
assert.ok(!await peer.join("000042"));
signal="their offer";
await advance(1000);
const [pc]=connections;
assert.deepEqual(pc.opts.iceServers,[]);
assert.deepEqual(pc.remote,{type:"offer",sdp:"their offer"});
assert.deepEqual(pc.getTransceivers().map(x=>x.direction),["sendonly","sendonly"]);
assert.deepEqual(pc.getSenders()[0].params.encodings,[{maxBitrate:6000000,maxFramerate:30}]);
assert.equal(messages.at(-1).sdp,"my answer");
assert.equal(messages.at(-1).token,"private");
assert.ok(!state().code && !state().connected);
pc.change("connected");
assert.ok(state().connected && !state().stream);
hide();
assert.ok(pc.closed && !state().role && !hide && !state().error);
assert.ok(messages.at(-1).opts.keepalive && messages.at(-1).action==="stop");
assert.ok(messages.every(m=>m.url==="/video" && m.opts.mode==="same-origin"));
assert.ok(input.getTracks().every(t=>t.readyState==="live"));
await flush();
assert.equal(timers.size,0);
"""
    )


def test_receiver_requests_no_devices_and_handles_either_track_order_and_revocation():
    _check(
        r"""
for (const audioFirst of [true,false]) {
  reject=false;
  signal="their answer";
  assert.ok(await peer.join("000042"));
  await flush();
  const pc=connections.at(-1);
  assert.deepEqual(pc.transceivers,[{kind:"video",direction:"recvonly"},{kind:"audio",direction:"recvonly"}]);
  assert.deepEqual(pc.remote,{type:"answer",sdp:"their answer"});
  assert.equal(messages.at(-2).code,"000042");
  assert.equal(messages.at(-2).sdp,"my offer");
  assert.equal(messages.at(-1).token,"guest");
  const v=track("video"), a=track("audio");
  pc.ontrack({track:audioFirst?a:v});
  assert.equal(!!state().stream,!audioFirst);
  const count=updates.length;
  pc.ontrack({track:audioFirst?v:a});
  assert.equal(updates.length,count+1);
  pc.change("connected");
  assert.ok(state().connected && state().stream.getTracks().length===2);
  reject=true;
  await advance(3000);
  assert.ok(!state().role && !state().stream && state().error && pc.closed);
  assert.ok(a.readyState==="ended" && v.readyState==="ended");
  assert.equal(timers.size,0);
}
"""
    )


def test_cancel_before_or_after_ice_does_not_restore_stale_requests():
    _check(
        r"""
gathering=true;
const joining=peer.join("000042");
await flush();
assert.ok(!messages.length);
peer.stop();
assert.equal(await joining,false);
assert.ok(!messages.length && !timers.size && connections[0].closed);
let resolve;
hold=new Promise(done=>resolve=done);
const publishing=peer.publish(input);
peer.stop();
hold=null;
resolve();
assert.equal(await publishing,false);
await flush();
assert.deepEqual(messages.map(x=>x.action),["start","stop"]);
assert.equal(messages.at(-1).token,"private");
assert.ok(!state().role && !timers.size);
assert.ok(!await peer.join("12345") && state().error);
assert.equal(messages.length,2);
"""
    )


def test_lost_connection_or_input_releases_the_grant():
    _check(
        r"""
signal="their offer";
assert.ok(await peer.publish(input));
await flush();
const [pc]=connections;
pc.change("failed");
assert.ok(pc.closed && state().error && !state().role);
await flush();
assert.equal(messages.at(-1).action,"stop");
assert.ok(await peer.publish(input));
video.dispatchEvent(new Event("ended"));
assert.ok(!state().role && !state().error);
await flush();
assert.equal(timers.size,0);
assert.equal(messages.at(-1).action,"stop");
"""
    )


_RELOAD = r"""
const storage=new Map();
globalThis.sessionStorage={
  getItem:key=>storage.get(key) ?? null,
  setItem:(key,value)=>storage.set(key,value),
  removeItem:key=>storage.delete(key)
};
let now=10000, navigation="reload", resumable=true, conflicts=0;
Date.now=()=>now;
Object.defineProperty(globalThis,"performance",{value:{
  getEntriesByType:type=>type==="navigation" ? [{type:navigation}] : []
}});
const send=globalThis.fetch;
globalThis.fetch=async (url,opts)=>{
  const response=await send(url,opts), {action}=JSON.parse(opts.body);
  if(action==="join" && resumable && url==="/video")
    return {ok:true,json:async()=>({token:"guest",resumable:true})};
  if(action==="resume"){
    if(conflicts>0){conflicts--;return {ok:false,status:409};}
    return {ok:true,json:async()=>({token:"fresh",resumable:true})};
  }
  return response;
};
const actions=()=>messages.map(m=>m.action);
async function watch(client=peer){
  signal="their answer";
  assert.ok(await client.join("000042"));
  await flush();
  const pc=connections.at(-1);
  pc.ontrack({track:track("video")});
  pc.change("connected");
  assert.ok(client.state().connected && client.state().stream);
  assert.equal(storage.size,0);
  return pc;
}
"""


def test_native_reload_hands_off_once_on_departure_and_retries_a_late_detach_without_code():
    _check(
        _RELOAD
        + r"""
const first=await watch();
const frame=state().stream.getVideoTracks()[0];
hide({persisted:false});
peer.stop(); // The player's second pagehide listener must not revoke the handoff.
await flush();
assert.ok(first.closed && !state().role && frame.readyState==="ended");
assert.deepEqual(actions(),["join","poll","detach"]);
assert.ok(messages.at(-1).opts.keepalive);
assert.deepEqual(JSON.parse(messages.at(-1).opts.body),{action:"detach",token:"guest"});
assert.deepEqual(JSON.parse(storage.get("observer.lan")),{until:now+15000,token:"guest"});
const next=createBroadcastPeer(()=>{});
conflicts=1;
const resumed=next.resume();
assert.equal(storage.size,0);
await flush();
assert.equal(actions().at(-1),"resume");
next.resume();
await advance(199);
assert.equal(messages.length,4);
await advance(200);
assert.deepEqual(actions(),["join","poll","detach","resume","resume","poll"]);
assert.ok(await resumed);
for(const m of messages.filter(m=>m.action==="resume")){
  assert.equal(m.url,"/video");
  assert.deepEqual(JSON.parse(m.opts.body),{action:"resume",token:"guest",sdp:"my offer"});
}
assert.equal(connections.length,2);
assert.equal(messages.at(-1).token,"fresh");
assert.ok(!("token" in next.state()));
connections[1].change("connected");
next.stop();
await flush();
assert.deepEqual(JSON.parse(messages.at(-1).opts.body),{action:"stop",token:"fresh"});
assert.ok(!timers.size && !storage.size && !hide);
"""
    )


def test_only_a_real_reload_can_redeem_an_unexpired_native_handoff():
    _check(
        _RELOAD
        + r"""
for (const [type,age] of [["navigate",0],["back_forward",20],["reload",15000]]) {
  navigation=type;
  await watch();
  hide({persisted:false});
  now+=age;
  const count=connections.length;
  const next=createBroadcastPeer(()=>{});
  next.resume();
  await flush();
  assert.ok(!storage.size && !next.state().role);
  assert.equal(connections.length,count);
  assert.equal(actions().at(-1),"detach");
}
assert.equal(messages.filter(m=>m.action==="resume").length,0);
"""
    )


def test_manual_stop_bfcache_and_browser_published_video_never_leave_a_reload_key():
    _check(
        _RELOAD
        + r"""
await watch();
peer.stop();
await watch();
hide({persisted:true});
assert.ok(await peer.join("000042"));
hide({persisted:false}); // Joined but not connected.
resumable=false;
await watch();
hide({persisted:false});
signal="their offer";
assert.ok(await peer.publish(input));
await flush();
connections.at(-1).change("connected");
hide({persisted:false});
await flush();
assert.equal(storage.size,0);
assert.equal(actions().filter(action=>action==="stop").length,5);
assert.ok(!actions().includes("detach") && !timers.size);
"""
    )


def test_remote_reload_saves_only_watch_intent_and_rejoins_without_a_credential():
    _check(
        _RELOAD
        + r"""
globalThis.LFS_REMOTE={video:true,audio:false};
const guest=createBroadcastPeer(()=>{});
await watch(guest);
hide({persisted:false});
await flush();
assert.deepEqual(actions(),["join","poll","stop"]);
assert.deepEqual([...storage.keys()],["observer.watch"]);
const saved=JSON.parse(storage.get("observer.watch"));
assert.equal(saved.until,now+15000);
assert.ok(!saved.token && !saved.code);
assert.doesNotMatch(JSON.stringify(saved),/guest|000042/);
const next=createBroadcastPeer(()=>{});
assert.ok(await next.resume());
await flush();
assert.equal(storage.size,0);
assert.deepEqual(actions(),["join","poll","stop","join","poll"]);
assert.deepEqual(JSON.parse(messages[3].opts.body),{action:"join",sdp:"my offer"});
assert.equal(messages[3].url,"video");
next.stop();
"""
    )


@pytest.mark.parametrize("remote", [False, True])
def test_reload_cannot_start_a_new_connection_after_ice_outlives_the_handoff(remote):
    _check(
        _RELOAD
        + ("globalThis.LFS_REMOTE={video:true,audio:false};" if remote else "")
        + r"""
const first=createBroadcastPeer(()=>{});
await watch(first);
hide({persisted:false});
await flush();
const before=actions();
now+=14500;
gathering=true;
const next=createBroadcastPeer(()=>{});
const resumed=next.resume();
await flush();
const pc=connections.at(-1);
now+=6000;
pc.iceGatheringState="complete";
pc.onicegatheringstatechange();
assert.equal(await resumed,false);
assert.deepEqual(actions(),before);
assert.ok(pc.closed && !next.state().role && !timers.size && !storage.size);
"""
    )


def test_pending_reload_does_not_replace_an_already_connected_viewer():
    _check(
        _RELOAD
        + r"""
const pc=await watch();
const original=state().stream;
storage.set("observer.lan",JSON.stringify({token:"earlier",until:now+15000}));
await peer.resume();
assert.equal(storage.size,0);
assert.deepEqual(actions(),["join","poll"]);
assert.ok(!pc.closed && state().connected && state().stream===original);
await advance(650);
assert.equal(messages.at(-1).token,"guest");
peer.stop();
"""
    )


def test_last_reload_conflict_cannot_stop_a_viewer_that_has_not_detached():
    _check(
        _RELOAD
        + r"""
await watch();
hide({persisted:false});
await flush();
conflicts=1;
now+=14900;
const next=createBroadcastPeer(()=>{});
assert.equal(await next.resume(),false);
assert.deepEqual(actions(),["join","poll","detach","resume"]);
assert.equal(next.state().joinStatus,409);
assert.ok(!next.state().role && !timers.size && !storage.size);
"""
    )


def test_stop_during_reload_backoff_cannot_restart_a_cancelled_viewer():
    _check(
        _RELOAD
        + r"""
await watch();
hide({persisted:false});
conflicts=1;
const next=createBroadcastPeer(()=>{});
const resumed=next.resume();
await flush();
assert.equal(actions().at(-1),"resume");
next.stop();
await advance(15000);
assert.equal(await resumed,false);
assert.equal(actions().filter(action=>action==="resume").length,1);
assert.deepEqual(JSON.parse(messages.at(-1).opts.body),{action:"stop",token:"guest"});
assert.ok(!next.state().role && !timers.size && !storage.size && connections[1].closed);
"""
    )


def test_rejected_handoff_never_retries_or_rejoins_with_a_stored_code():
    _check(
        _RELOAD
        + r"""
await watch();
hide({persisted:false});
const normal=globalThis.fetch;
globalThis.fetch=async (url,opts)=>{
  const result=await normal(url,opts);
  return JSON.parse(opts.body).action==="resume" ? {ok:false,status:403} : result;
};
const next=createBroadcastPeer(()=>{});
assert.equal(await next.resume(),false);
await advance(15000);
assert.equal(next.state().joinStatus,403);
assert.ok(!next.state().role && !timers.size && !storage.size);
assert.deepEqual(actions(),["join","poll","detach","resume","stop"]);
"""
    )


def test_short_disconnect_and_one_transient_poll_keep_media_but_revocation_is_final():
    _check(
        _RELOAD
        + r"""
const pc=await watch();
const stream=state().stream;
const normal=globalThis.fetch;
const failures=[503,200,403];
globalThis.fetch=async (url,opts)=>{
  const reply=await normal(url,opts);
  if(JSON.parse(opts.body).action!=="poll") return reply;
  const status=failures.shift();
  return status===200 ? reply : {ok:false,status};
};
pc.change("disconnected");
await advance(650);
assert.equal(state().stream,stream);
assert.ok(!pc.closed && !state().error);
pc.change("connected");
await advance(350);
assert.deepEqual(actions(),["join","poll","poll","poll"]);
assert.equal(state().stream,stream);
assert.ok(![...timers.values()].includes(4000));
pc.change("disconnected");
await advance(2500);
assert.ok(pc.closed && state().error && !state().role && !state().stream);
assert.equal(stream.getVideoTracks()[0].readyState,"ended");
await advance(15000);
assert.deepEqual(actions(),["join","poll","poll","poll","poll","stop"]);
assert.ok(!timers.size && !storage.size && !hide);
"""
    )


def test_poll_retry_is_bounded_and_never_repeats_a_single_use_answer():
    _check(
        _RELOAD
        + r"""
const normal=globalThis.fetch;
let fail=false;
globalThis.fetch=async (url,opts)=>{
  const reply=await normal(url,opts);
  if(fail && JSON.parse(opts.body).action==="poll") throw new TypeError("temporary network loss");
  return reply;
};
const pc=await watch();
fail=true;
await advance(650);
assert.ok(!pc.closed);
await advance(350);
assert.ok(!pc.closed);
await advance(700);
assert.ok(pc.closed && !state().role && state().error);
assert.deepEqual(actions(),["join","poll","poll","poll","poll","stop"]);
assert.ok(await peer.join("000042"));
await flush();
assert.ok(connections.at(-1).closed && state().error && !timers.size);
assert.deepEqual(actions().slice(6),["join","poll","stop"]);
"""
    )


def test_slow_reply_and_two_lost_heartbeats_fit_the_original_grant():
    _check(
        _RELOAD
        + r"""
globalThis.LFS_REMOTE={video:true,audio:false};
const guest=createBroadcastPeer(()=>{}), pc=await watch(guest);
const original=guest.state().stream, normal=globalThis.fetch;
let attempts=0, pending=false, acknowledged=0;
globalThis.fetch=async (url,opts)=>{
  const reply=await normal(url,opts);
  if(JSON.parse(opts.body).action!=="poll") return reply;
  assert.ok(!pending);
  attempts++;
  if(attempts===1){ acknowledged=now; now+=3000; return reply; }
  if(attempts<=3){
    pending=true;
    return new Promise((resolve,reject)=>opts.signal.addEventListener("abort",()=>{
      pending=false;
      reject(opts.signal.reason);
    }));
  }
  if(attempts===4){ assert.ok(now-acknowledged<12000); return reply; }
  return {ok:false,status:403};
};
async function step(ms){ now+=ms; await advance(ms); }
await step(650);
await step(0); // The slow reply already used up the normal interval.
assert.equal(attempts,2);
await step(3500);
await step(350);
await step(2500);
await step(700);
assert.equal(attempts,4);
assert.ok(!pending && !pc.closed && guest.state().connected);
assert.equal(guest.state().stream,original);
assert.equal(connections.length,1);
await step(2500);
assert.ok(pc.closed && !guest.state().role && guest.state().error);
assert.equal(actions().at(-1),"stop");
assert.equal(timers.size,0);
"""
    )


def test_suspension_or_explicit_stop_cannot_revive_a_stale_poll():
    _check(
        _RELOAD
        + r"""
const pc=await watch();
now+=12000;
await advance(650);
assert.ok(pc.closed && state().error);
assert.deepEqual(actions(),["join","poll","stop"]);
const fresh=await watch();
const normal=globalThis.fetch;
let aborted=false;
globalThis.fetch=async (url,opts)=>{
  const response=await normal(url,opts);
  if(JSON.parse(opts.body).action!=="poll") return response;
  return new Promise((resolve,reject)=>opts.signal.addEventListener("abort",()=>{
    aborted=true; reject(opts.signal.reason);
  }));
};
await advance(650);
peer.stop();
assert.ok(fresh.closed && aborted && !state().role && !state().stream);
await flush();
assert.equal(timers.size,0);
assert.deepEqual(actions().slice(3),["join","poll","poll","stop"]);
"""
    )


def test_ice_failure_is_not_masked_by_the_last_aggregate_connection_state():
    _check(
        _RELOAD
        + r"""
const pc=await watch();
function ice(value){pc.iceConnectionState=value;pc.oniceconnectionstatechange();}
ice("disconnected");
assert.ok(!pc.closed && [...timers.values()].includes(4000));
pc.change("connected"); // The ICE transport still has no route.
assert.ok([...timers.values()].includes(4000));
ice("completed");
assert.ok(![...timers.values()].includes(4000));
ice("failed");
assert.ok(pc.closed && !state().role && state().error);
await flush();
assert.ok(!timers.size && actions().at(-1)==="stop");
"""
    )
