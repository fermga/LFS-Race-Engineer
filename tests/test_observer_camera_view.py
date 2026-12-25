"""Exercise the optional camera view without connecting to a browser or LFS."""

import re

from tests.test_observer_server import _DRIVER_DOM, _run_page_script


def test_camera_access_uses_only_the_fragment_and_serialises_requests_until_revoked():
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
let now = 10000, calls = [], closed = 0, send, changed, reply;
Date.now = () => now;
last = {session:{}, me:null};
lastSeen = now;
const page = "http://localhost:8765/", key = "aB_4-".repeat(8);
const link = hash => {
  global.location = {hash,href:page+hash,protocol:"http:"};
  global.history = {replaceState(state,title,url) {
    assert.equal(url,page);
    location.hash = "";
  }};
  return cameraAccess();
};
cameraControls = action => {
  send = action;
  return {render(data,warn) { changed = warn; }, close() { closed++; }};
};
global.fetch = (path,options) => new Promise(resolve => {
  assert.equal(options.headers.Authorization,"Bearer "+key);
  assert.equal(options.redirect,"error");
  assert.equal(options.mode,"same-origin");
  assert.equal(options.cache,"no-store");
  assert.equal(options.credentials,"omit");
  assert.equal(options.referrerPolicy,"same-origin");
  calls.push([path,options]);
  reply = status => resolve({status,ok:status===200,json:async()=>({director:{},rows:[]})});
});
const flush = () => new Promise(resolve => setImmediate(resolve));
(async () => {
  assert.equal(link(""),null);
  assert.equal(link("#camera=short"),null);
  assert.equal(link("#camera="+key+"/"),null);
  const engineer = link("#camera="+key);
  engineer({me:{row:0}});
  engineer(last);
  assert.equal(calls.length,0);
  const sync = link("#camera="+key);
  assert.equal(location.hash,"");
  sync(last); sync(last);
  now += 400;
  sync(last);
  assert.equal(calls.length,1);
  assert.equal(calls[0][0],"/camera.json");
  reply(200); await flush();
  sync(last);
  assert.equal(calls.length,2);
  void send('{"auto":true,"token":1}',()=>true);
  assert.equal(calls.length,2);
  reply(200); await flush();
  assert.equal(calls.length,3);
  const [path,opts] = calls[2];
  assert.equal(path,"/camera");
  assert.equal(opts.method,"POST");
  assert.equal(opts.headers["Content-Type"],"application/json");
  assert.deepEqual(JSON.parse(opts.body),{auto:true,token:1});
  reply(409); await flush();
  sync(last); reply(200); await flush();
  assert.equal(changed,true);
  now += 400;
  sync(last); reply(403); await flush();
  assert.equal(closed,1);
  now += 400;
  sync(last); await send("{}",()=>true);
  assert.equal(calls.length,5);
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )


def test_camera_disarms_a_pending_choice_on_empty_reply_and_recovers_without_a_new_grant():
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
let now=1000, rendered=0, disabled=0, sends=0, finish, act, operator;
Date.now=()=>now;
last={live:true,session:{epoch:1},me:null};
lastSeen=now;
global.location={hash:"#camera="+"x".repeat(36),href:"http://localhost/",protocol:"http:"};
global.history={replaceState(){}};
const sync=cameraAccess(), flush=()=>new Promise(resolve=>setImmediate(resolve));
cameraControls=send=>{
  act=send;
  return {render(){rendered++},disable(){disabled++},close(){assert.fail("grant revoked")}};
};
broadcast={access(data){operator=data},delayed:()=>false};
const valid={director:{allowed:true,token:5},rows:[]};
global.fetch=async(path,opts)=>{
  if(opts.method==="POST"){sends++;return {ok:true,json:async()=>({ok:true})}}
  return new Promise(resolve=>{finish=data=>resolve({ok:true,json:async()=>data})});
};
(async()=>{
  sync(last);finish(valid);await flush();
  assert.equal(rendered,1);
  now+=400;sync(last);
  const pending=act('{"token":5,"auto":true}',()=>true);
  finish({});await pending;
  assert.equal(disabled,1);
  assert.equal(operator,null);
  assert.equal(sends,0);
  now+=400;sync(last);finish(valid);await flush();
  assert.equal(rendered,2);
  await act('{"token":5,"auto":true}',()=>true);
  assert.equal(sends,1);
})().catch(error=>{console.error(error);process.exitCode=1});
"""
    )


_CAMERA_DOM = (
    _DRIVER_DOM
    + r"""
let serial = 0;
const listeners = {};
document.createElement = () => {
  const key = ++serial, node = element(key);
  node.dataset = {};
  node.querySelector = selector => element(key+selector);
  return node;
};
for (const id of ["camera-alerts","camera-views","camera-hud"]) {
  const node = $(id);
  node.children = [];
  node.appendChild = child => node.children.push(child);
  node.insertBefore = (child,before) => {
    child.remove?.();
    const index = before ? node.children.indexOf(before) : node.children.length;
    node.children.splice(index,0,child);
    child.remove = () => node.children.splice(node.children.indexOf(child),1);
  };
}
for (const id of ["camera-panel","camera-driver"]) {
  $(id).addEventListener = (name,listener) => {listeners[name] = listener};
}
const target = button => ({target:{closest:()=>button},detail:1});
function click(button) {
  listeners.pointerdown(target(button));
  listeners.click(target(button));
}
const commands = [], guards = [];
const controls = cameraControls((body,canSend) => {
  commands.push(JSON.parse(body));
  guards.push(canSend);
});
"""
)


def test_camera_panel_floats_over_the_page_in_use_and_has_no_tab_of_its_own():
    from lfs_telemetry.app.observer_page import PAGE

    # The header has a button for the panel, next to the Monitor's. The tab bar has none.
    tabs = PAGE.split('<nav id="views"', 1)[1].split("</nav>", 1)[0]
    assert 'data-view="camera"' not in PAGE and "view-lfs" not in tabs
    assert re.findall(r'data-view="(\w+)"', tabs) == ["overview", "cards", "map", "driver"]
    header = PAGE.split("</nav>", 1)[1].split('id="remote-leave"', 1)[0]
    assert header.index('id="view-broadcast"') < header.index('id="view-lfs"')
    assert 'aria-controls="camera-panel" id="view-lfs" hidden disabled>' in header
    # Closed by default. Open, it floats over any timing page. The Monitor docks it instead.
    assert "main:not([data-director]) #camera-panel { display: none; }" in PAGE
    floating = "main[data-director]:not([data-view=broadcast],[data-fullscreen]) #camera-panel"
    assert floating + ":not([hidden]) {\n    display: block; position: fixed;" in PAGE
    assert "body:has(main[data-view=broadcast]) #view-lfs { display: none; }" in PAGE
    # On a phone it is a sheet along the lower edge.
    sheet = PAGE.split("@media (max-width: 700px) {\n    " + floating, 1)[1].split("}", 1)[0]
    assert "bottom: 0;" in sheet and "top: auto !important;" in sheet
    assert "data-view=camera" not in PAGE

    _run_page_script(
        _CAMERA_DOM
        + r"""
const stored = {};
global.localStorage = {getItem:key=>stored[key] ?? null, setItem:(key,value)=>{stored[key]=value;}};
global.innerWidth = 1280; global.innerHeight = 800;
workspace = $("main");
const tab = $("view-lfs"), panel = $("camera-panel");
Object.assign(panel,{offsetWidth:400,getBoundingClientRect:()=>({left:250,top:150}),
  setPointerCapture(){},querySelectorAll:()=>[]});
const director = {allowed:true,token:7,leader:1,target:1,view:2,suggestions:[]};
const rows = [{plid:1,name:"A"},{plid:2,name:"B"}];
controls.render({director,rows},false);
assert.ok(!tab.hidden && !panel.hidden && !("director" in workspace.dataset));

// The button opens the panel over the page in use and closes it again.
workspace.dataset.view = "map";
tab.onclick();
assert.equal(workspace.dataset.director,"open");
assert.equal(workspace.dataset.view,"map");
assert.equal(tab.getAttribute("aria-pressed"),"true");
assert.equal(panel.style.left,undefined);
tab.onclick();
assert.ok(!("director" in workspace.dataset));
assert.equal(tab.getAttribute("aria-pressed"),"false");

// It moves by its heading, never by a control, and stays inside the window.
tab.onclick();
const press = (heading,control) => ({pointerId:4,clientX:300,clientY:200,
  target:{closest:selector => selector === "button" ? control : selector === "h2" ? heading : null}});
listeners.pointerdown(press(null,null));
listeners.pointermove({pointerId:4,clientX:500,clientY:400});
assert.equal(panel.style.left,undefined);
listeners.pointerdown(press({},{}));
listeners.pointermove({pointerId:4,clientX:500,clientY:400});
assert.equal(panel.style.left,undefined);
listeners.pointerdown(press({},null));
listeners.pointermove({pointerId:9,clientX:900,clientY:700});
assert.equal(panel.style.left,undefined);
listeners.pointermove({pointerId:4,clientX:500,clientY:400});
assert.deepEqual([panel.style.left,panel.style.top,panel.style.right],["450px","350px","auto"]);
listeners.pointermove({pointerId:4,clientX:5000,clientY:5000});
assert.deepEqual([panel.style.left,panel.style.top],["880px","752px"]);
listeners.pointermove({pointerId:4,clientX:0,clientY:0});
assert.deepEqual([panel.style.left,panel.style.top],["0px","0px"]);
listeners.pointermove({pointerId:4,clientX:640,clientY:260});
listeners.pointerup({pointerId:4});
assert.deepEqual(JSON.parse(stored["observer-director"]),[590,210]);
listeners.pointermove({pointerId:4,clientX:100,clientY:100});
assert.equal(panel.style.left,"590px");

// Without the permission the button and the panel go, and with them the open state.
controls.close();
assert.ok(tab.hidden && tab.disabled && panel.hidden && !("director" in workspace.dataset));
assert.equal(tab.getAttribute("aria-pressed"),"false");
// Back again, it opens where it was left.
panel.style.left = panel.style.top = "";
controls.render({director,rows},false);
tab.onclick();
assert.deepEqual([panel.style.left,panel.style.top],["590px","210px"]);
// A place that cannot be read is ignored.
stored["observer-director"] = "[1,null]";
panel.style.left = "";
tab.onclick(); tab.onclick();
assert.equal(panel.style.left,"");
"""
    )


def test_camera_selector_never_redirects_a_pending_choice_to_the_next_driver():
    _run_page_script(
        _CAMERA_DOM
        + r"""
const director = {allowed:true,token:7,leader:1,target:1,view:2,suggestions:[]};
const a={plid:1,name:"A",entry_id:41}, b={plid:2,name:"B",entry_id:42};
const select=$("camera-driver"), CSS={supports:()=>true};
const refresh = driver => controls.render({director,rows:[a,driver]},false);
refresh(b);
select.value="2";
listeners.change();
assert.equal(guards.length,1);
assert.ok(guards[0]());
// A GET can finish after the click but before sending the command.
document.activeElement=select;
select.matches=()=>true;
const next={...b,name:"C",handover:{previous:"B",count:1,lap:4}};
refresh(next);
assert.ok(!guards[0]());
listeners.change();
assert.equal(commands.length,1);
document.activeElement=null;
refresh(next);
select.value="2";
listeners.change();
assert.equal(commands.length,2);
assert.ok(guards[1]());
refresh({...next,entry_id:59});
assert.ok(!guards[1]());
select.value="2";
listeners.change();
assert.equal(commands.length,3);
assert.ok(guards[2]());
// A relief driver can use the same displayed name.
const same={...next,entry_id:59,handover:{count:2,previous:next.name,lap:5}};
document.activeElement=select;
refresh(same);
assert.ok(!guards[2]());
select.value="2";
listeners.change();
assert.equal(commands.length,3);
document.activeElement=null;
refresh(same);
select.value="2";
listeners.change();
assert.equal(commands.length,4);
assert.ok(guards[3]());
"""
    )


def test_camera_view_preserves_browser_choices_and_rejects_replaced_alerts():
    _run_page_script(
        _CAMERA_DOM
        + r"""
const rows = [{plid:1,name:"A",speed_kmh:99.6},{plid:2,name:"<B>"}];
const suggestions = ["incident","battle","track","improving","pole","pit","battle","track"].map((kind,id) =>
  ({kind,id,plid:2,name:"<B>",name_runs:[[1,"<"],[2,"B>"]],label:"<alert>",detail:"<impact>"}));
const director = {allowed:true,token:7,leader:2,target:1,view:2,suggestions,auto:false,auto_pick:6};
slots.A = {id:5}; slots.B = {id:6}; followed = {id:7};
controls.render({director,rows},false);
assert.equal($("view-lfs").hidden,false);
assert.equal($("camera-driver").value,"1");
assert.ok($("camera-driver").innerHTML.includes("&lt;B&gt;"));
const lines = $("camera-alerts").children;
assert.deepEqual(lines.map(line=>line.dataset.kind),suggestions.map(item=>item.kind));
assert.equal(lines[0].querySelector("span").innerHTML,paintedName(suggestions[0]));
assert.doesNotMatch(lines[0].querySelector("span").innerHTML,/<B>/);
assert.ok(lines[0].querySelector("button").getAttribute("aria-label").includes("<B>"));
const priorities = () => lines.filter(line=>line.querySelector("strong").innerHTML.includes("auto-pick"));
assert.deepEqual(priorities(),[]);
const detail = lines[0].querySelector("strong").innerHTML;
assert.ok(detail.includes("&lt;alert&gt;") && detail.includes("&lt;impact&gt;"));
click($("camera-auto"));
click($("camera-leader"));
click($("camera-views").children[1]);
const watch = lines[6].querySelector("button");
click(watch);
suggestions.reverse();
director.auto_pick = null;
controls.render({director,rows},false);
assert.equal(lines[1].querySelector("button"),watch);
assert.deepEqual(priorities(),[]);
assert.deepEqual(lines.map(line=>line.dataset.kind),suggestions.map(item=>item.kind));
$("camera-driver").value = "2";
listeners.change();
listeners.pointerdown(target(watch));
suggestions[1].id = 99;
controls.render({director,rows},false);
listeners.click(target(watch));
assert.deepEqual(commands,[
  {token:7,auto:true},{token:7,plid:2,view:255},{token:7,plid:1,view:3},
  {token:7,plid:2,view:255,suggestion:6},{token:7,plid:2,view:255}
]);
assert.deepEqual([slots.A.id,slots.B.id,followed.id],[5,6,7]);
director.allowed = false;
controls.render({director,rows},false);
assert.equal(lines.length,0);
assert.ok($("camera-driver").disabled);
"""
    )


def test_camera_jumps_follow_eligible_standings_and_reject_changes_during_press():
    _run_page_script(
        _CAMERA_DOM
        + r"""
const rows = [{pos:1,plid:20,name:"A"}, {pos:3,plid:7,name:"<B>★"}, {pos:4,plid:8,name:"C"},
  {pos:6,plid:10,name:"D"}, {pos:7,plid:9,name:"E"}];
const suggestions = [rows[1],rows[2],rows[3]].map((row,id)=>({...row,id,kind:"battle",label:"Fight"}));
const director = {allowed:true,token:34,leader:20,ahead:7,target:8,behind:10,view:3,auto:true,
  suggestions,auto_pick:0,feedback:"  <Wait for Auto>  "};
const render = (changed=false) => controls.render({director,rows},changed);
const ahead = $("camera-ahead"), behind = $("camera-behind"), status = $("camera-status");
render();
assert.equal(ahead.textContent,"↑ P3");
assert.equal(behind.textContent,"↓ P6");
assert.ok(ahead.title.includes("P3 · <B>★"));
assert.equal(ahead.getAttribute("aria-label"),ahead.title);
assert.equal(status.textContent,"<Wait for Auto>");
assert.equal(status.innerHTML,"");
const tags = () => $("camera-alerts").children.map(line => line.querySelector("strong").innerHTML);
assert.ok(tags().every(s=>!s.includes("auto-pick")));
assert.deepEqual(tags().map(s=>s.includes("on-air")),[false,true,false]);
click(ahead);
click(behind);
assert.ok(guards.every(canSend => canSend()));
listeners.pointerdown(target(behind));
director.behind = 9;
render();
assert.equal(behind.textContent,"↓ P7");
assert.ok(!guards[1]());
listeners.click(target(behind));
listeners.keydown({...target(ahead),key:" "});
director.ahead = 20;
render(true);
assert.equal(status.textContent,"cam_changed");
listeners.click({...target(ahead),detail:0});
assert.ok(!guards[0]());
listeners.pointerdown(target(ahead));
listeners.pointercancel();
listeners.click(target(ahead));
assert.equal(commands.length,2);
listeners.keydown({...target(ahead),key:"Enter"});
listeners.click({...target(ahead),detail:0});
assert.deepEqual(commands,[{token:34,plid:7,view:255},{token:34,plid:10,view:255},{token:34,plid:20,view:255}]);
Object.assign(director,{target:20,ahead:null,behind:7,feedback:""});
render();
assert.ok(ahead.disabled && !behind.disabled);
assert.equal(ahead.textContent,"↑ —");
assert.equal(ahead.title,"cam_ahead");
Object.assign(director,{target:9,ahead:10,behind:null});
render();
assert.ok(!ahead.disabled && behind.disabled);
Object.assign(director,{allowed:false,feedback:"Unavailable"});
render();
assert.ok(ahead.disabled && behind.disabled);
assert.equal(status.textContent,"Unavailable");
"""
    )


def test_camera_hud_uses_confirmed_mode_and_cancels_stale_clicks_in_full_screen():
    _run_page_script(
        'T={cam_hud:"Panel LFS",cam_hud_tyres:"Gomas (F9)",cam_hud_damage:"Averías (F10)",'
        'cam_hud_cycle:"Alternar",cam_hud_off:"Apagar"};\n'
        + _CAMERA_DOM
        + r"""
workspace = {dataset:{view:"broadcast",fullscreen:""}};
const director = {allowed:true,token:71,target:null,hud:""};
const render = () => controls.render({director,rows:[]},false);
const row = $("camera-hud"), buttons = row.children;
const selected = () => buttons.findIndex(button=>button.getAttribute("aria-pressed") === "true");
render();
assert.equal(row.hidden,false);
assert.equal($("camera-hud-title").textContent,"Panel LFS");
assert.deepEqual(buttons.map(b=>b.textContent),["Gomas","Averías","Alternar","Apagar"]);
assert.equal(buttons[0].getAttribute("aria-label"),"Gomas (F9)");
assert.equal(selected(),-1);
assert.ok(buttons.every(b=>b.disabled));
click(buttons[0]);
assert.deepEqual(commands,[]);
director.target = 3;
render();
for (const [index,hud] of ["tyres","damage","cycle","off"].entries()) {
  click(buttons[index]);
  assert.deepEqual(commands.pop(),{token:71,hud});
  assert.equal(selected(),index-1);
  director.hud = hud;
  render();
  assert.equal(selected(),index);
}
listeners.pointerdown(target(buttons[0]));
director.token = 72;
render();
listeners.click(target(buttons[0]));
assert.equal(guards.at(-1)(),false);
director.allowed = false;
render();
assert.ok(row.hidden && buttons.every(b=>b.disabled));
assert.equal(selected(),-1);
click(buttons[0]);
assert.deepEqual(commands,[]);
director.allowed = true;
render();
$("camera-panel").querySelectorAll = () => buttons;
controls.disable();
assert.ok(row.hidden && buttons.every(b=>b.disabled));
"""
    )


def test_camera_offers_four_lfs_views_and_highlights_only_the_confirmed_view():
    _run_page_script(
        _CAMERA_DOM
        + r"""
const rows = [{pos:1,plid:3,name:"Pilot"}];
const director = {allowed:true,token:71,target:3,view:null};
const render = () => controls.render({director,rows},false);
const views = $("camera-views").children;
const selected = () => views.findIndex(button=>button.getAttribute("aria-pressed") === "true");
render();
assert.deepEqual(views.map(button=>button.textContent),["cam_tv","cam_cockpit","cam_chase","cam_aerial"]);
assert.equal(selected(),-1);
for (const [index,view] of [2,3,0,1].entries()) {
  click(views[index]);
  assert.deepEqual(commands.pop(),{token:71,plid:3,view});
  assert.equal(selected(),index-1);
  director.view = view;
  render();
  assert.equal(selected(),index);
}
director.target = null;
render();
assert.ok(views.every(button=>button.disabled));
"""
    )
