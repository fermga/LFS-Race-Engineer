"""Use the same player, driver privacy and camera permission in full screen."""

from tests.test_observer_remote_page import _guest

_SCREEN = r"""
const events={}, button=$("bc-fullscreen");
window.addEventListener=(type,listener)=>{events[type]=listener;};
button.focus=()=>{};
let exits=0;
document.exitFullscreen=async()=>{exits++;document.fullscreenElement=null;};
async function watch(){
  openPage();
  assert.ok(button.hidden);
  await $("bc-start").handlers.click();
  connected();
  assert.ok(!button.hidden);
}
"""


def test_spectator_fullscreen_keeps_the_hud_and_drops_only_the_revoked_camera_controls():
    _guest(
        _SCREEN
        + r"""
LFS_REMOTE.engineer=false;
last.rows=[{plid:7,name:"On air"}];
last.session.on_air=7;
workspace.requestFullscreen=async()=>{document.fullscreenElement=workspace;};
await watch();
let idle;
globalThis.setTimeout=fn=>{idle=fn;return 1;};
globalThis.clearTimeout=()=>{idle=null;};
button.onclick();
assert.equal(document.fullscreenElement,workspace);
assert.ok(workspace.dataset.fullscreen && mapHidden());
assert.equal(button.title,"bc_exit_fullscreen");
assert.ok(!$("bc-graphics").hidden && !$("bc-on-air").hidden);
assert.equal($("bc-on-air-name").innerHTML,"On air");
assert.ok($("bc-cam").hidden);
idle();
assert.ok(classes.has("bc-idle"));
$("broadcast").handlers.pointerdown();
assert.ok(!classes.has("bc-idle"));
remoteCameraGrant=true;
const grant={director:{allowed:true,token:5},rows:[]};
broadcast.access(grant,()=>assert.fail("Changing layout cannot send a camera cut"));
assert.ok(!$("bc-cam").hidden && !classes.has("bc-controls"));
$("bc-cam").onclick();
assert.ok(classes.has("bc-controls") && !idle);
remoteCameraGrant=false;
broadcast.access(null,null);
assert.ok($("bc-cam").hidden && !classes.has("bc-controls"));
assert.equal($("bc-on-air-name").innerHTML,"On air");
assert.ok(workspace.dataset.fullscreen && v.active);
document.fullscreenElement=null;
events.fullscreenchange();
assert.ok(!workspace.dataset.fullscreen && v.active);
assert.equal(button.title,"bc_fullscreen");
assert.equal(exits,0);
$("bc-stage").handlers.dblclick();
endRemote();
assert.equal(exits,1);
assert.ok(!workspace.dataset.fullscreen && !v.active && notice);
assert.equal(joins,1);
"""
    )


def test_engineer_viewport_fallback_preserves_sound_and_never_enables_spectator_layers():
    _guest(
        _SCREEN
        + r"""
workspace.dataset.view="overview";
last.me={row:0}; last.rows=[{plid:3,name:"Driver"}];
await watch();
for(const view of ["overview","map","cards","driver"]){
  setView(view);
  workspace.requestFullscreen=view==="map" ? async()=>{throw Error("Fullscreen denied");} : undefined;
  assert.ok(!button.hidden && $("bc-enlarge").hidden && $("view-broadcast").hidden);
  button.onclick();
  await Promise.resolve();
  assert.ok(workspace.dataset.fullscreen && mapHidden());
  assert.equal(workspace.dataset.view,view);
  assert.ok($("bc-graphics").hidden && $("bc-cam").hidden && $("bc-layers").hidden);
  const muted=v.muted;
  $("bc-sound").onclick();
  assert.equal(v.muted,!muted);
  events.keydown({key:"Escape",stopPropagation(){}});
  assert.ok(!workspace.dataset.fullscreen && v.active);
  assert.ok(classes.has("bc-mini") && !button.hidden);
  assert.equal(workspace.dataset.view,view);
}
assert.equal(exits,0);
assert.equal(joins,1);
"""
    )


def test_a_late_browser_grant_cannot_reopen_a_stopped_stream():
    _guest(
        _SCREEN
        + r"""
await watch();
let allow;
workspace.requestFullscreen=()=>new Promise(resolve=>{
  allow=()=>{document.fullscreenElement=workspace;resolve();};
});
button.onclick();
$("bc-stop").onclick();
allow();
await Promise.resolve();
assert.ok(!document.fullscreenElement && !workspace.dataset.fullscreen);
assert.ok(!v.active && button.hidden);
assert.equal(exits,1);
"""
    )
