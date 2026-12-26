"""Exercise the local broadcast player in isolation, without screen access."""

import shutil
import subprocess

import pytest

from lfs_telemetry.app.observer_video import VIDEO_JS


def _check(script: str) -> None:
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is optional for testing the embedded page")
    source = (
        VIDEO_JS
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
let seconds = 1000, attempts = 0;
const flush = () => new Promise(resolve => setImmediate(resolve));
const records = [], sources = [], reports = [], revoked = [];
Object.defineProperty(globalThis,"performance",{value:{now:()=>seconds*1000}});
function video() {
  return {
    currentTime:0, hidden:false, muted:false, paused:true,
    pause() { this.paused = true; },
    play() { this.paused = false; return Promise.resolve(); },
    removeAttribute(key) { delete this[key]; },
    load() { this.currentTime = 0; }
  };
}
function stream(surface) {
  const track = {stopped:false, getSettings() {return {displaySurface:surface};},stop(){this.stopped=true;}};
  return {track, getVideoTracks:()=>[track], getTracks:()=>[track]};
}
const live = video(), delay = video(), picked = stream("window");
const devices = {async getDisplayMedia(opts) {
  attempts++;
  assert.equal(opts.audio,false);
  assert.equal(opts.video.displaySurface,"window");
  assert.equal(opts.monitorTypeSurfaces,"exclude");
  assert.deepEqual([opts.video.width.max,opts.video.height.max,opts.video.frameRate.max],[1920,1080,30]);
  return picked;
}};
Object.defineProperty(globalThis,"navigator",{value:{mediaDevices:devices}});
globalThis.MediaRecorder = class {
  static isTypeSupported(mime) {return mime === "video/webm;codecs=vp8";}
  constructor(input, options) {
    this.input = input;
    this.options = options;
    this.state = "inactive";
    records.push(this);
  }
  start(ms) {this.state = "recording";this.interval = ms;}
  stop() {this.state = "inactive";}
  emit(value) {this.ondataavailable({data:{size:100,arrayBuffer:async()=>value}});}
};
class Buffer {
  constructor() {
    this.start = this.end = 0;
    this.appends = [];
    this.trims = [];
  }
  get buffered() {
    this.rangeReads = (this.rangeReads || 0) + 1;
    return {length:Number(this.end>this.start), start:()=>this.start, end:()=>this.end};
  }
  appendBuffer(value) {
    if (this.updating) throw Error("overlap");
    if (this.quota) {
      this.quota = false;
      throw new DOMException("low memory","QuotaExceededError");
    }
    this.updating = true;
    this.appends.push(value);
  }
  remove(start,end) {
    if (this.updating) throw Error("overlap");
    this.updating = true;
    this.trims.push([start,end]);
    this.start = end;
  }
  finish(end=this.end) {
    this.updating = false;
    this.end = end;
    this.onupdateend?.();
  }
};
globalThis.MediaSource = class {
  static isTypeSupported(mime) {return mime === "video/webm;codecs=vp8";}
  constructor() {this.readyState = "closed";sources.push(this);}
  open() {this.readyState = "open";this.onsourceopen();return this.buffer;}
  addSourceBuffer() {return this.buffer = new Buffer();}
  endOfStream() {this.readyState = "ended";}
};
URL.createObjectURL = source => "blob:test"+sources.indexOf(source);
URL.revokeObjectURL = id => revoked.push(id);
const player = createBroadcastVideo(live,delay,code=>reports.push(code));
const state = () => player.state();
"""


def test_engineer_live_only_capture_is_optional_bounded_and_starts_muted():
    _check(
        r"""
assert.equal(attempts,0);
const audio={label:"Application Audio",readyState:"live",stop(){this.readyState="ended";}};
picked.getAudioTracks=()=>[audio];
picked.getTracks=()=>[picked.track,audio];
devices.getDisplayMedia = async options => {
  const {width,height,frameRate}=options.video;
  assert.deepEqual([width.max,height.max,frameRate.max],[1920,1080,30]);
  assert.equal(options.systemAudio,"exclude");
  return picked;
};
assert.ok(await player.start(true,true,true));
player.setBuffer(true);
assert.ok(state().active && state().muted && state().audio && !state().buffering);
assert.equal(records.length,0);
assert.ok(live.muted && delay.muted && !player.seek(5,false));
player.setMuted(false);
assert.ok(!live.muted && delay.muted);
audio.muted=true;
assert.ok(state().audio && !state().audioInterrupted);
player.stop();
assert.ok(!state().active && picked.track.stopped && live.muted && !live.srcObject);
assert.equal(audio.readyState,"ended");
"""
    )


def test_receiving_a_video_does_not_open_a_picker_or_enable_recording():
    _check(
        r"""
const tracks=[];
picked.getAudioTracks=()=>tracks;
player.receive(picked);
assert.ok(state().active && live.muted && !state().audio);
tracks.push({readyState:"live"});
player.receive(picked);
assert.ok(state().audio && state().muted);
player.setMuted(false);
player.receive(picked);
assert.ok(!live.muted);
player.setBuffer(true);
assert.equal(records.length,0);
assert.equal(attempts,0);
player.stop();
assert.ok(live.muted && !live.srcObject && picked.track.stopped);
"""
    )


def test_received_video_error_releases_the_player_without_affecting_a_later_connection():
    _check(r"""
picked.getAudioTracks=()=>[];
player.receive(picked);
await flush();
const fail=live.onerror;
live.onerror?.();
assert.ok(!state().active && !live.srcObject && picked.track.stopped);
assert.deepEqual(reports,["failed"]);
const replacement=stream("window");
replacement.getAudioTracks=()=>[];
player.receive(replacement);
fail();
assert.ok(state().active && !replacement.track.stopped);
assert.equal(live.srcObject,replacement);
assert.deepEqual(reports,["failed"]);
player.stop();
""")


def test_received_audio_availability_is_independent_of_the_listeners_mute_preference():
    _check(
        r"""
const audio = {readyState:"live",muted:true};
picked.getAudioTracks = () => [audio];
const sound = () => {
  const {audio,audioInterrupted,muted} = state();
  return [audio,audioInterrupted,muted,live.muted];
};
player.receive(picked);
assert.deepEqual(sound(),[false,true,true,true]);
audio.muted = false;
assert.deepEqual(sound(),[true,false,true,true]);
for (const muted of [false,true]) {
  player.setMuted(muted);
  audio.muted = true;
  assert.deepEqual(sound(),[false,true,muted,muted]);
  player.receive(picked);
  audio.muted = false;
  assert.deepEqual(sound(),[true,false,muted,muted]);
  assert.ok(state().active && !live.paused && !reports.length);
}
audio.readyState = "ended";
audio.muted = true;
assert.deepEqual(sound(),[false,false,true,true]);
picked.getAudioTracks = () => [];
player.receive(picked);
assert.deepEqual(sound(),[false,false,true,true]);
player.stop();
assert.deepEqual(sound(),[false,false,true,true]);
"""
    )


def test_broadcast_rejects_non_window_sharing_and_releases_a_late_choice():
    _check(
        r"""
assert.equal(attempts,0);
assert.ok(!state().active && live.hidden && delay.hidden);
for (const surface of ["browser","monitor",undefined]) {
  const candidate = stream(surface);
  devices.getDisplayMedia = async () => candidate;
  assert.equal(await player.start(true),false);
  assert.equal(reports.pop(),"window");
  assert.ok(candidate.track.stopped && live.hidden && delay.hidden && !live.srcObject);
}
devices.getDisplayMedia = async () => { throw new DOMException("cancelled","NotAllowedError"); };
assert.equal(await player.start(true),false);
assert.equal(reports.pop(),"cancelled");
let resolve;
devices.getDisplayMedia = () => new Promise(ok=>resolve=ok);
const wait = player.start(true);
player.stop();
resolve(picked);
assert.equal(await wait,false);
assert.ok(picked.track.stopped && !state().active && !records.length && !reports.length);
delete devices.getDisplayMedia;
assert.equal(await player.start(true),false);
assert.equal(reports.pop(),"unsupported");
"""
    )


def test_local_view_can_restart_recording_without_asking_again_or_reusing_old_chunks():
    _check(
        r"""
assert.equal(await player.start(false),true);
assert.ok(state().active && !state().buffering && !live.hidden && delay.hidden);
assert.ok(live.muted && delay.muted && records.length === 0);
player.setBuffer(true);
const first = records[0], buffer = sources[0].open();
assert.equal(first.input,picked);
assert.equal(first.options.videoBitsPerSecond,6000000);
assert.equal(first.options.videoKeyFrameIntervalDuration,1000);
assert.ok(state().buffering && !player.seek(1,true));
const late = first.ondataavailable;
first.emit(1);
seconds += 10;
player.setBuffer(true);
late({data:{size:10,arrayBuffer:async()=>2}});
await flush();
assert.deepEqual(buffer.appends,[]);
assert.deepEqual(revoked,["blob:test0"]);
assert.equal(first.state,"inactive");
assert.equal(state().clock,0);
assert.equal(attempts,1);
player.setBuffer(false);
assert.deepEqual(revoked,["blob:test0","blob:test1"]);
assert.ok(!state().buffering && state().active && !picked.track.stopped);
player.setBuffer(true);
const inFlight = sources[2].open();
records[2].emit(3);
await flush();
assert.ok(inFlight.updating);
picked.track.onended();
assert.equal(reports.pop(),"ended");
assert.ok(!state().active && live.hidden && delay.hidden && !live.srcObject);
assert.ok(picked.track.stopped && records.every(record=>record.state==="inactive"));
assert.equal(revoked.length,3);
player.stop();
assert.equal(revoked.length,3);
"""
    )


def test_local_history_orders_fragments_prunes_with_keyframe_margin_and_expires_once():
    _check(
        r"""
assert.ok(await player.start(true));
const rec = records[0];
rec.emit(1);
rec.emit(2);
const buffer = sources[0].open();
await flush();
assert.deepEqual(buffer.appends,[1]);
seconds += 6;
buffer.finish(5.8);
await flush();
assert.deepEqual(buffer.appends,[1,2]);
buffer.finish(5.9);
assert.equal(state().position,6);
assert.ok(player.seek(state().clock,true));
const reads = buffer.rangeReads;
const sample = state();
assert.equal(buffer.rangeReads,reads+1);
assert.equal(sample.position,sample.latest);
assert.ok(state().paused && state().delayed && live.hidden && !delay.hidden);
assert.ok(player.seek(2,false));
assert.ok(!delay.paused && !state().paused);
player.goLive();
assert.ok(!state().delayed && delay.paused && !live.hidden);
assert.ok(player.seek(2,true));
seconds += 180;
buffer.finish(185.8);
assert.ok(!state().delayed && state().buffering && !live.hidden && delay.hidden);
assert.deepEqual(reports,["expired"]);
assert.ok(state().latest - state().earliest <= 180);
assert.equal(buffer.trims.length,1);
assert.ok(buffer.trims[0][1] > 0 && buffer.trims[0][1] < state().earliest);
buffer.finish();
buffer.quota = true;
rec.emit(3);
await flush();
assert.equal(buffer.trims.length,2);
buffer.finish();
await flush();
assert.deepEqual(buffer.appends,[1,2,3]);
buffer.finish();
assert.ok(player.seek(101,true));
assert.equal(state().position,101);
assert.deepEqual(reports,["expired"]);
player.stop();
"""
    )


def test_local_history_degrades_to_preview_on_unsupported_codecs_and_errors():
    _check(
        r"""
MediaSource.isTypeSupported = () => false;
assert.ok(await player.start(true));
assert.deepEqual(reports,["unbuffered"]);
assert.ok(state().active && !state().buffering && !player.seek(0,true) && !live.hidden);
MediaSource.isTypeSupported = () => true;
player.setBuffer(true);
const buffer = sources[0].open();
buffer.onerror();
assert.ok(state().active && !state().buffering && !picked.track.stopped);
assert.deepEqual(reports,["unbuffered","unbuffered"]);
player.setBuffer(true);
records.at(-1).ondataavailable({data:{size:10*1024*1024}});
assert.ok(!state().buffering && !live.hidden);
assert.equal(records.at(-1).state,"inactive");
player.setBuffer(true);
sources.at(-1).open().finish(5);
delay.play = () => Promise.reject(new Error("unsupported stream"));
player.seek(2,false);
await flush();
assert.ok(!state().buffering && !state().delayed && !live.hidden);
live.onerror();
assert.equal(reports.at(-1),"failed");
assert.ok(!state().active && picked.track.stopped);
"""
    )


def test_audio_requires_opt_in_and_verified_application_audio_before_preview_or_recording():
    _check(
        r"""
for (const [optIn,label] of [[false,"Application Audio"],[true,"System Audio"],[true,""],
                            [true,"Tab audio"],[true,"Unknown"],[true,null]]) {
  const win = stream("window");
  const sound = {label,readyState:"live",stop(){this.stopped=true}};
  let audio = label === null ? [] : [sound];
  win.getAudioTracks = () => audio;
  win.getTracks = () => [win.track,...audio];
  win.removeTrack = track => {assert.equal(track,sound); audio=[]};
  devices.getDisplayMedia = async opts => {
    assert.equal(opts.systemAudio,"exclude");
    assert.equal(opts.windowAudio,optIn ? "window":"exclude");
    assert.equal(!!opts.audio,optIn);
    return win;
  };
  assert.ok(await player.start(true,optIn));
  assert.ok(!state().audio && live.muted && delay.muted && state().buffering);
  if(label!==null) assert.ok(sound.stopped);
  assert.deepEqual(records.at(-1).input.getTracks(),[win.track]);
  assert.deepEqual(live.srcObject.getTracks(),[win.track]);
  if(optIn) assert.equal(reports.pop(),"silent");
  player.setMuted(false);
  assert.ok(live.muted);
  player.stop();
}
"""
    )


def test_one_app_soundtrack_follows_live_delay_pause_mute_and_capture_end():
    _check(
        r"""
const sound = {label:"Application Audio",readyState:"live",stop(){this.stopped=true}};
let audio = [sound];
picked.getAudioTracks = () => audio;
picked.getTracks = () => [picked.track,...audio];
picked.removeTrack = track => {assert.equal(track,sound);audio=[]};
devices.getDisplayMedia = async opts => {
  assert.ok(opts.audio && !opts.audio.echoCancellation);
  return picked;
};
MediaSource.isTypeSupported = MediaRecorder.isTypeSupported = () => true;
assert.ok(await player.start(true,true));
assert.ok(state().audio && !live.muted && delay.muted);
assert.equal(records[0].options.mimeType,"video/webm;codecs=vp8,opus");
assert.deepEqual(records[0].input.getAudioTracks(),[sound]);
seconds+=30;
sources[0].open().finish(30);
assert.ok(player.seek(8,false) && live.muted && !delay.muted);
assert.ok(player.seek(8,true) && live.muted && delay.muted);
assert.ok(player.seek(8,false) && live.muted && !delay.muted);
player.setMuted(true);
assert.ok(state().muted && live.muted && delay.muted);
player.goLive();
assert.ok(live.muted && delay.muted);
player.setMuted(false);
assert.ok(!live.muted && delay.muted);
assert.ok(player.seek(3,false));
player.goLive();
assert.ok(!live.muted && delay.muted);
sound.onended();
assert.ok(!state().audio && live.muted && delay.muted && state().active);
assert.equal(reports.pop(),"silent");
assert.equal(records.at(-1).options.mimeType,"video/webm;codecs=vp8");
player.stop();
assert.ok(!state().active && state().muted && live.muted && delay.muted);
"""
    )


def test_slow_motion_falls_behind_the_live_picture_in_silence_and_ends_with_it():
    _check(
        r"""
const sound = {label:"Application Audio",readyState:"live",stop(){}};
picked.getAudioTracks = () => [sound];
picked.getTracks = () => [picked.track,sound];
devices.getDisplayMedia = async () => picked;
MediaSource.isTypeSupported = MediaRecorder.isTypeSupported = () => true;
assert.ok(!player.setRate(.5));
assert.ok(await player.start(true,true));
assert.ok(!player.setRate(.5) && !state().delayed && state().rate === 1);  // nothing recorded yet
seconds += 30;
sources[0].open().finish(30);
for (const value of [.3,2,0,-1,NaN,"0.5",true,null]) assert.ok(!player.setRate(value));
assert.ok(player.setRate(1) && !state().delayed && !live.muted);
// It starts from the newest recorded picture. Sound only follows at normal speed.
assert.ok(player.setRate(.5));
assert.deepEqual([state().delayed,state().paused,state().rate],[true,false,.5]);
assert.equal(state().position,state().latest);
assert.ok(delay.playbackRate === .5 && !delay.paused && live.hidden && !delay.hidden);
assert.ok(live.muted && delay.muted && !state().muted);
// Moving along the recording or pausing keeps the chosen speed.
assert.ok(player.seek(10,true) && player.setRate(.25) && delay.paused);
assert.deepEqual([state().position,state().paused,state().rate],[10,true,.25]);
assert.ok(player.seek(12,false) && delay.muted && state().rate === .25);
assert.ok(player.setRate(1) && state().delayed && delay.playbackRate === 1);
assert.ok(!delay.muted && live.muted);
player.setRate(.25);
player.goLive();
assert.deepEqual([state().delayed,state().rate,delay.playbackRate],[false,1,1]);
assert.ok(!live.muted && delay.muted);
// A slow picture that leaves the three recorded minutes returns to live by itself.
player.seek(3,false);
player.setRate(.25);
seconds += 181;
sources[0].buffer.finish(211);
assert.deepEqual([state().delayed,state().rate],[false,1]);
assert.deepEqual(reports,["expired"]);
player.setRate(.5);
player.setBuffer(false);
assert.deepEqual([state().rate,delay.playbackRate],[1,1]);
assert.ok(!player.setRate(.5));
"""
    )
