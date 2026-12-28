"""One opt-in player follows the spectator or engineer across views."""

from html.parser import HTMLParser

from lfs_telemetry.app.observer_broadcast import BROADCAST_PANEL
from lfs_telemetry.app.observer_page import PAGE
from tests.test_observer_remote_page import _guest
from tests.test_observer_server import _run_page_script


def test_broadcast_is_not_a_navigation_tab_and_there_is_one_live_player():
    nav = PAGE.split('<nav id="views"', 1)[1].split("</nav>", 1)[0]
    assert 'id="view-broadcast"' not in nav and 'data-view="broadcast"' not in nav
    assert PAGE.count('id="view-broadcast"') == PAGE.count('id="bc-live"') == 1


class _Outline(HTMLParser):
    """What is directly inside each element of the player, by id, and the words in it."""

    def __init__(self, markup):
        super().__init__()
        self.inside, self.words, self._open = {}, {}, [""]
        self.feed(markup)

    def handle_starttag(self, tag, attrs):
        name = dict(attrs).get("id") or tag
        self.inside.setdefault(self._open[-1], []).append(name)
        if tag != "input":  # it has no end tag
            self._open.append(name)

    def handle_startendtag(self, tag, attrs):
        """The strokes of a drawing hold nothing."""

    def handle_endtag(self, tag):
        self._open.pop()

    def handle_data(self, data):
        if data.strip():
            self.words.setdefault(self._open[-1], []).append(data.strip())


def test_nothing_is_drawn_over_the_picture_of_lfs_until_captions_are_asked_for():
    """Standings, events, camera and pedals have places of their own around the video."""
    player = _Outline(BROADCAST_PANEL)
    # The invitation to start is the only neighbour of the picture, and it goes with the video.
    assert player.inside["bc-stage"] == ["bc-fit", "bc-intro"]
    assert player.inside["bc-fit"] == ["bc-case", "bc-frame"]
    # Over the picture there is one thing, the captions of a broadcast: hidden as the
    # page is served, until their button is pressed, and never in the way of a click.
    assert player.inside["bc-frame"] == ["bc-live", "bc-delay", "bc-captions"]
    assert player.inside["bc-captions"] == ["bc-ranks", "bc-third", "bc-duel"]
    assert '<div id="bc-captions" aria-hidden="true" hidden>' in BROADCAST_PANEL
    assert "#bc-captions { position:absolute; inset:0; pointer-events:none;" in PAGE
    assert "let captionsOn = false," in PAGE
    for place in (
        "bc-stage",
        "bc-fit",
        "bc-case",
        "bc-frame",
        "bc-live",
        "bc-delay",
        "bc-captions",
    ):
        assert place not in player.words
    assert not {"bc-case", "bc-live", "bc-delay"} & player.inside.keys()
    for old in ("layers", "graphics", "on-air", "event", "record", "battle", "pits", "session"):
        assert f"bc-{old}" not in PAGE
    for old in ("pedals", "driver", "tower", "fastest", "fixed-label"):
        assert f'id="bc-{old}' not in PAGE
    assert PAGE.count('id="bc-board"') == 1
    assert "X-LFS-Pedals" not in PAGE
    for control in ("throttle", "brake", "clutch"):
        assert PAGE.count(f'id="input-{control}"') == 1


def test_standings_swipes_do_not_trigger_page_refresh_or_disable_pinch_zoom():
    css = PAGE.split("<style>", 1)[1].split("</style>", 1)[0]
    root = css.split("html, body {", 1)[1].split("}", 1)[0]
    standings = css.split("#board .scroll {", 1)[1].split("}", 1)[0]
    assert "overscroll-behavior-y: none" in root
    assert "overscroll-behavior-y: contain" in standings and "overflow: auto" in standings
    assert "user-scalable=no" not in PAGE and "touch-action: none" not in standings
    assert "touch-action: pan-x pinch-zoom" in css
    _run_page_script(r"""
const assert = require("node:assert/strict");
const handlers={}, options={};
const table={nodeType:1,scrollHeight:400,clientHeight:100,offset:0,
  get scrollTop(){return this.offset;},
  set scrollTop(y){this.offset=Math.min(300,Math.max(0,y));}};
const other={nodeType:1,scrollHeight:500,clientHeight:100,scrollTop:0};
const root={scrollTop:0,toggleAttribute(name,flag){this.guard=flag;}};
globalThis.getComputedStyle=node=>({overflowY:"auto",overscrollBehaviorY:node===table?"contain":"auto"});
globalThis.visualViewport={scale:1,addEventListener(name,fn){this[name]=fn;}};
globalThis.matchMedia=()=>({matches:true});
globalThis.window={addEventListener(name,fn){this[name]=fn;}};
globalThis.document={
  documentElement:root,
  addEventListener(name,fn,opts){handlers[name]=fn;options[name]=opts;}
};
setupTouchScroll();
assert.ok(root.guard && root.scrollTop>0);
root.scrollTop=0;window.scroll();
assert.ok(root.scrollTop>0);
assert.equal(options.touchmove.passive,false);
function touch(type,y,x=50,target=table,count=1){
  let blocked=false;
  handlers[type]({timeStamp:100,touches:Array(count).fill({clientY:y,clientX:x}),
    target,cancelable:true,preventDefault(){blocked=true;},composedPath:()=>[target]});
  return blocked;
}
assert.ok(!touch("touchstart",50)); // A tap still selects the driver.
assert.ok(touch("touchmove",100)); // At the top, consume the downward drag.
assert.equal(table.scrollTop,0);
assert.ok(touch("touchmove",20));
assert.equal(table.scrollTop,80);
assert.ok(touch("touchmove",190)); // Crossing the boundary in the same gesture.
assert.equal(table.scrollTop,0);
handlers.touchcancel();
touch("touchstart",100);
assert.ok(!touch("touchmove",101,10));
touch("touchstart",100,50,table,2);
assert.ok(!touch("touchmove",75,50,table,2));
touch("touchstart",50,50,other);
assert.ok(touch("touchmove",100,50,other));
other.scrollTop=20;
assert.ok(touch("touchmove",125,50,other));
assert.equal(other.scrollTop,0);
assert.ok(touch("touchmove",30,50,other));
assert.equal(other.scrollTop,95);
const header={nodeType:1,scrollHeight:80,clientHeight:80};
touch("touchstart",50,50,header);
assert.ok(touch("touchmove",125,50,header));
visualViewport.scale=2;visualViewport.resize();
assert.ok(!root.guard);
touch("touchstart",50);
assert.ok(!touch("touchmove",125));
visualViewport.scale=1;visualViewport.resize();
assert.ok(root.guard);
""")


def test_remote_quality_reports_actual_dimensions_and_displayed_frames_after_warmup():
    _run_page_script(r"""
const assert = require("node:assert/strict");
globalThis.document = {hidden:false};
let total = 100, dropped = 8, reads = 0;
const player = {videoWidth:1920,videoHeight:1080,srcObject:{},
  getVideoPlaybackQuality:()=>{reads++;return {totalVideoFrames:total,droppedVideoFrames:dropped}}};
const label = {hidden:true};
const measure = receivedQuality(player,label);
measure(true,100);
assert.equal(label.textContent,"1920×1080");
assert.equal(label.hidden,false);
measure(true,500);
assert.equal(reads,1);
total+=60;dropped+=4;
measure(true,2100);
assert.equal(label.textContent,"1920×1080 · 28 FPS");
player.videoWidth=960;player.videoHeight=540;
measure(true,2200);
assert.equal(label.textContent,"960×540");
measure(false,2300);
assert.ok(label.hidden);
delete player.getVideoPlaybackQuality;
measure(true,5000);
measure(true,7100);
assert.equal(label.textContent,"960×540");
document.hidden=true;
measure(true,7200);
assert.ok(label.hidden);
""")


def test_spectator_can_start_on_general_and_expand_without_joining_twice():
    _guest(r"""
LFS_REMOTE.engineer=false;
globalThis.matchMedia=()=>({matches:false});
workspace.dataset.view="overview";
openPage();
assert.ok(classes.has("bc-ready") && !mapHidden());
assert.ok($("view-broadcast").hidden && !$("bc-enlarge").hidden);
assert.equal($("bc-summary").textContent,"bc_remote_intro");
assert.ok(!$("bc-start").hidden && $("bc-join").hidden);
assert.equal(joins,0);
await $("bc-start").handlers.click();
assert.ok($("bc-start").disabled && !$("bc-stop").hidden);
assert.equal($("bc-note").textContent,"bc_connecting");
connected();
assert.ok(v.active && classes.has("bc-mini") && !classes.has("bc-ready") && !mapHidden());
assert.ok($("bc-intro").hidden);
// The camera is no page of its own: with the grant, the Monitor offers its controls
// from whichever timing page it was enlarged.
for(const [view,granted] of [["overview",false],["map",false],["overview",true]]){
  if (granted) {
    remoteCameraGrant=true;
    $("view-lfs").hidden=false;
    broadcast.access({director:{token:5,allowed:true}},()=>assert.fail("Unexpected camera request"));
  }
  setView(view);
  assert.equal($("bc-mode").textContent,"replay");
  assert.equal($("bc-enlarge-label").textContent,"bc_enlarge");
  $("bc-enlarge").onclick();
  assert.equal(workspace.dataset.view,"broadcast");
  assert.equal($("bc-mode").textContent,"replay");
  assert.equal($("bc-enlarge-label").textContent,"bc_collapse");
  assert.ok(!$("bc-enlarge").hidden);
  assert.equal($("bc-cam").hidden,!granted);
  assert.ok($("bc-transport").hidden);
  assert.ok(!classes.has("bc-mini") && !classes.has("bc-ready") && v.active);
  $("bc-enlarge").onclick();
  assert.equal(workspace.dataset.view,view);
  assert.ok(classes.has("bc-mini") && !classes.has("bc-controls") && v.active);
  assert.equal(joins,1);
}
// Camera controls floating over the page stay on show when the picture grows, in place of
// the standings. The button of the standings brings those back, and the page keeps its panel.
workspace.dataset.director="open";
$("bc-enlarge").onclick();
assert.ok(workspace.dataset.view === "broadcast" && classes.has("bc-controls"));
$("bc-board").onclick();
assert.ok(!classes.has("bc-controls") && workspace.dataset.director === "open");
$("bc-enlarge").onclick();
assert.ok(workspace.dataset.view === "overview" && !classes.has("bc-controls"));
delete workspace.dataset.director;
// If the camera grant is withdrawn in the Monitor, its button goes and the page returns as before.
$("bc-enlarge").onclick();
remoteCameraGrant=false;
$("view-lfs").hidden=true;
broadcast.access(null,null);
assert.ok($("bc-cam").hidden);
$("bc-enlarge").onclick();
assert.equal(workspace.dataset.view,"overview");
last.session.replay=false;
broadcast.refresh();
assert.equal($("bc-mode").textContent,"bc_live");
assert.equal($("history").parentElement,$("map"));
assert.ok(classes.has("bc-mini") && !mapHidden() && !$("bc-stop").hidden);
assert.equal(joins,1);
$("bc-stop").onclick();
assert.ok(!v.active && classes.has("bc-ready") && !$("bc-start").disabled);
assert.equal(joins,1);
""")


def test_general_shows_connection_errors_without_hiding_timing():
    _guest(r"""
LFS_REMOTE.engineer=false;
workspace.dataset.view="overview";
openPage();
let attempts=0;
for(const view of ["overview","map"]){
  setView(view);
  assert.ok($("view-broadcast").hidden && classes.has("bc-ready") && classes.has("bc-mini"));
  assert.ok(!$("bc-start").hidden && !$("bc-intro").hidden);
  assert.equal(joins,attempts);
  await $("bc-start").handlers.click();
  assert.equal(joins,++attempts);
  viewer={error:true,joinStatus:403}; notifications();
  assert.equal($("bc-note").textContent,"bc_remote_error");
  assert.ok(classes.has("bc-ready") && !$("bc-start").disabled && last.live);
}
""")


def test_the_header_offers_the_monitor_only_where_general_cannot_hold_the_picture():
    _guest(r"""
LFS_REMOTE.engineer=false;
workspace.dataset.view="overview";
openPage();
assert.ok($("view-broadcast").hidden && classes.has("bc-ready"));
// Without WebRTC there is nothing to start in General, but the Monitor says why.
delete globalThis.RTCPeerConnection;
openPage();
assert.ok(!$("view-broadcast").hidden && !classes.has("bc-ready") && !classes.has("bc-mini"));
$("view-broadcast").onclick();
assert.equal(workspace.dataset.view,"broadcast");
assert.ok($("view-broadcast").hidden);
assert.equal($("bc-summary").textContent,"bc_remote_unsupported");
$("bc-enlarge").onclick();
assert.equal(workspace.dataset.view,"overview");
assert.ok(!$("view-broadcast").hidden);
assert.equal(joins,0);
""")


def test_engineer_views_reuse_the_same_clean_driver_feed_without_camera_commands():
    _guest(r"""
workspace.dataset.view="overview";
last.me={row:0,throttle_pct:70,brake_pct:13,clutch_pct:0};
last.rows=[{plid:3,name:"Driver"},{plid:8,name:"Rival"}];
let players=0, received=0;
const create=createBroadcastVideo;
createBroadcastVideo=(...args)=>{
  players++;
  const player=create(...args), receive=player.receive;
  player.receive=(...streams)=>{received++;receive(...streams);};
  return player;
};
openPage();
assert.ok(classes.has("bc-ready") && classes.has("bc-mini"));
assert.equal($("bc-mode").textContent,"bc_driver_view");
assert.equal(joins,0);
await $("bc-start").handlers.click(); connected();
for(const view of ["driver","map","overview"]) {
  setView(view);
  broadcast.access({director:{target:8,allowed:true}},()=>assert.fail("Unexpected camera request"));
  assert.equal(workspace.dataset.view,view);
  assert.ok(classes.has("bc-mini") && !classes.has("bc-ready"));
  assert.ok($("view-broadcast").hidden && !$("broadcast").hidden && $("bc-intro").hidden);
  assert.ok($("bc-enlarge").hidden && !$("bc-fullscreen").hidden);
  assert.ok(v.active);
  assert.ok($("bc-cam").hidden && $("bc-transport").hidden && !classes.has("bc-controls"));
  assert.equal($("bc-mode").textContent,"bc_driver_view");
  assert.equal($("bc-label").textContent,"bc_driver_view");
  drawInputs(last.me);
  assert.equal($("val-throttle").textContent,"70%");
  assert.equal($("val-brake").textContent,"13%");
  assert.equal($("val-clutch").textContent,"0%");
}
assert.deepEqual([players,joins,received],[1,1,1]);
last={live:false,session:{waiting_driver:true},rows:[]};
broadcast.sample(last);broadcast.refresh();
assert.ok(v.active && classes.has("bc-mini"));
assert.deepEqual([players,joins,received],[1,1,1]);
""")


def test_engineer_can_opt_in_from_each_view():
    _guest(r"""
workspace.dataset.view="map";
last.me={row:0}; last.rows=[{plid:3,name:"Driver"}];
openPage();
let attempts=0;
for (const view of ["map","overview","driver"]) {
  setView(view);
  assert.ok(classes.has("bc-ready") && classes.has("bc-mini"));
  assert.ok($("view-broadcast").hidden && $("bc-enlarge").hidden);
  assert.ok(!$("bc-start").hidden && !$("bc-start").disabled && !$("bc-intro").hidden);
  assert.ok($("bc-fullscreen").hidden && !v.active);
  assert.equal(joins,attempts);
  await $("bc-start").handlers.click();
  assert.equal(joins,++attempts);
  assert.ok($("bc-start").disabled);
  connected();
  assert.ok(v.active && !$("bc-stop").hidden && !classes.has("bc-ready"));
  $("bc-stop").onclick();
  assert.ok(!v.active && classes.has("bc-ready") && !$("bc-start").disabled);
  assert.equal(workspace.dataset.view,view);
}
""")


def test_local_engineer_can_start_in_driver_tab_without_buffering():
    _guest(r"""
delete globalThis.LFS_REMOTE;
workspace.dataset.view="driver";
Object.defineProperty(globalThis,"navigator",{value:{mediaDevices:{getDisplayMedia(){}}}});
fitBroadcastWindow=()=>()=>{};
json=async path=>({lan:false});
const starts=[];
createBroadcastVideo=()=>({state:()=>v,async start(...args){starts.push(args);return v.active=true;}});
last.me={row:0}; last.session.replay=false;
$("bc-audio").checked=false;
openPage();
await Promise.resolve();
assert.ok(classes.has("bc-ready"));
assert.ok($("view-broadcast").hidden);
assert.equal($("bc-summary").textContent,"bc_driver_intro");
assert.deepEqual(starts,[]);
await $("bc-start").handlers.click();
assert.deepEqual(starts,[[false,false,true]]);
workspace.dataset.view="overview";
broadcast.viewChanged();
assert.ok(v.active);
assert.equal($("bc-mode").textContent,"bc_driver_view");
assert.equal(starts.length,1);
""")


def test_lan_engineer_can_authorize_the_same_feed_from_general_and_the_map():
    _guest(r"""
delete globalThis.LFS_REMOTE;
globalThis.isSecureContext=false;
last.me={row:0}; last.rows=[{plid:3,name:"Driver"}];
workspace.dataset.view="overview";
createBroadcastPeer=notify=>{
  notifications=notify;
  return {state:()=>viewer,join(code){assert.equal(code,"012345");joins++;}};
};
openPage();
for(const view of ["overview","map"]) {
  setView(view);
  assert.ok(classes.has("bc-ready") && classes.has("bc-mini"));
  assert.ok(!$("bc-join").hidden && $("bc-start").hidden && $("view-broadcast").hidden);
  assert.equal(joins,0);
}
$("bc-code").value="012345";
$("bc-join").onsubmit({preventDefault(){}});
assert.equal($("bc-code").value,"");
connected();
setView("driver");
assert.ok(v.active && classes.has("bc-mini"));
assert.equal(joins,1);
""")


def test_general_keeps_the_lan_code_and_never_opens_a_local_capture_for_a_viewer():
    _guest(r"""
delete globalThis.LFS_REMOTE;
globalThis.isSecureContext=false;
workspace.dataset.view="overview";
createBroadcastPeer=()=>({state:()=>({}),join:code=>{assert.equal(code,"012345");joins++;}});
openPage();
assert.ok(classes.has("bc-ready") && !$("bc-join").hidden && $("bc-start").hidden);
assert.equal($("bc-summary").textContent,"bc_join_hint");
assert.equal(joins,0);
$("bc-code").value="012345";
$("bc-join").onsubmit({preventDefault(){}});
assert.equal(joins,1);
assert.equal($("bc-code").value,"");
""")


def test_general_local_window_selection_still_requires_a_click_and_honours_audio():
    _guest(r"""
delete globalThis.LFS_REMOTE;
workspace.dataset.view="overview";
Object.defineProperty(globalThis,"navigator",{value:{mediaDevices:{getDisplayMedia(){}}}});
fitBroadcastWindow=()=>()=>{};
json=async path=>{assert.equal(path,"video.json");return {lan:false};};
const starts=[];
createBroadcastVideo=()=>({state:()=>v,async start(...args){starts.push(args);return v.active=true;}});
last.session.replay=false;
openPage();
await Promise.resolve();
assert.ok(classes.has("bc-ready") && !$("bc-start").hidden && $("bc-join").hidden);
assert.deepEqual(starts,[]);
$("bc-audio").checked=true;
await $("bc-start").handlers.click();
assert.deepEqual(starts,[[true,true,false]]);
assert.ok(classes.has("bc-mini") && !classes.has("bc-ready") && v.active);
""")
