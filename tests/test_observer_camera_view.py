"""Exercise the optional camera view without connecting to a browser or LFS."""

import re

from tests.test_observer_server import _DRIVER_DOM, _run_page_script


def test_the_page_takes_the_keys_of_studio_out_of_its_address():
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
const page = "http://localhost:8765/", key = "aB_4-".repeat(8), other = "z".repeat(43);
let replaced;
function read(hash, protocol = "http:") {
  replaced = [];
  global.location = {hash,href:page+hash,protocol};
  global.history = {replaceState(state,title,url) { replaced.push(url); location.hash = ""; }};
  return readHandover();
}
// Any other anchor is not Studio's and stays where it is.
for (const hash of [undefined,"","#","#map","#cameras="+key]) {
  assert.deepEqual(read(hash),{});
  assert.deepEqual(replaced,[]);
}
assert.deepEqual(read("#pits="+key+"&camera="+other+"&video=012345"),
  {camera:other,pits:key,video:"012345"});
assert.deepEqual(replaced,[page]);
assert.equal(location.hash,"");
assert.deepEqual(read("#camera="+key),{camera:key,pits:"",video:""});
// Whatever Studio could not have written goes too, but opens nothing.
for (const hash of ["#camera=short","#camera="+key+"/","#pits=%3Cb%3E"+key,"#video=12345",
    "#video=1234567","#video=12a456","#camera"]) {
  assert.deepEqual(read(hash),{camera:"",pits:"",video:""},hash);
  assert.deepEqual(replaced,[page]);
}
// A saved page and an Internet guest never act on a key in their address.
const all = "#camera="+key+"&pits="+key+"&video=012345";
assert.deepEqual(read(all,"file:"),{});
globalThis.LFS_REMOTE = {engineer:false};
assert.deepEqual(read(all),{});
assert.deepEqual(replaced,[page]);
delete globalThis.LFS_REMOTE;
// Nor does a browser that cannot hide it from whoever looks at the screen.
read(all);
location.hash = all;
history.replaceState = () => { throw Error("blocked"); };
assert.deepEqual(readHandover(),{});
"""
    )


def test_camera_access_serialises_its_requests_until_studio_revokes_the_key():
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
let now = 10000, calls = [], disabled = 0, send, changed, reply, shown = [], arrivals = 0;
Date.now = () => now;
last = {session:{}, me:null};
lastSeen = now;
const key = "aB_4-".repeat(8);
directorPanel = () => ({
  show(state) { if (state !== shown.at(-1)) shown.push(state); }, welcome() { arrivals++; }
});
cameraControls = action => {
  send = action;
  return {render(data,warn) { changed = warn; }, disable() { disabled++; }};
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
  // Without a key the panel stays locked and nothing is ever requested.
  const visitor = cameraAccess("");
  visitor(last); visitor(null); visitor(last);
  assert.deepEqual(shown.splice(0),["locked"]);
  // Whoever takes the engineer's seat loses the key for good.
  const engineer = cameraAccess(key);
  engineer({me:{row:0}});
  assert.deepEqual(shown.splice(0),[""]);
  engineer(last);
  assert.deepEqual(shown.splice(0),["locked"]);
  assert.equal(calls.length+arrivals,0);
  const sync = cameraAccess(key);
  sync(last); sync(last);
  assert.deepEqual(shown,["open"]);
  assert.equal(arrivals,1);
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
  assert.equal(disabled,1);
  now += 400;
  sync(last); await send("{}",()=>true);
  assert.equal(calls.length,5);
  assert.deepEqual(shown,["open","locked"]);
  assert.equal(arrivals,1);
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
directorPanel=()=>({show:state=>assert.equal(state,"open"),welcome(){}});
const sync=cameraAccess("x".repeat(36)), flush=()=>new Promise(resolve=>setImmediate(resolve));
cameraControls=send=>{
  act=send;
  return {render(){rendered++},disable(){disabled++}};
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
  node.children = [];
  node.appendChild = child => node.children.push(child);
  return node;
};
for (const id of ["camera-alerts","camera-views","camera-shots","camera-hud"]) {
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
  $(id).addEventListener = (name,listener) => {
    const before = listeners[name];
    listeners[name] = event => { before?.(event); listener(event); };
  };
}
$("camera-panel").querySelectorAll = () => [];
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


_DIRECTOR_DOM = (
    _CAMERA_DOM
    + r"""
const stored = {}, placed = {}, picture = {bottom:420};
global.localStorage = {getItem:key=>stored[key] ?? null, setItem:(key,value)=>{stored[key]=value;}};
global.innerWidth = 1280; global.innerHeight = 900;
const tab = $("view-lfs"), panel = $("camera-panel");
Object.assign(panel,{offsetWidth:400,scrollHeight:620,setPointerCapture(){},
  getBoundingClientRect:()=>({left:250,top:150})});
panel.style.setProperty = (name,value) => { placed[name] = value; };
tab.getBoundingClientRect = () => ({bottom:96});
$("broadcast").getBoundingClientRect = () => picture;
workspace = $("main");
workspace.dataset.view = "map";
const opened = () => workspace.dataset.director;
"""
)


def test_director_panel_floats_over_the_page_in_use_and_has_no_tab_of_its_own():
    from lfs_telemetry.app.observer_page import PAGE

    # The header has a button for the panel, next to the Monitor's. The tab bar has none.
    tabs = PAGE.split('<nav id="views"', 1)[1].split("</nav>", 1)[0]
    assert 'data-view="camera"' not in PAGE and "view-lfs" not in tabs
    assert re.findall(r'data-view="(\w+)"', tabs) == ["overview", "map", "driver", "laps"]
    header = PAGE.split("</nav>", 1)[1].split('id="remote-leave"', 1)[0]
    assert header.index('id="view-broadcast"') < header.index('id="view-lfs"')
    assert 'aria-controls="camera-panel" id="view-lfs" hidden disabled>' in header
    # Closed by default. Open, it floats over any timing page. The Monitor docks it instead.
    assert "main:not([data-director]) #camera-panel { display: none; }" in PAGE
    floating = (
        "main[data-director]:not([data-view=broadcast][data-director=open],[data-fullscreen])"
        " #camera-panel"
    )
    assert floating + ":not([hidden]) {\n    display: block; position: fixed;" in PAGE
    # Docked, it is never on show together with the standings that it replaces.
    assert (
        "main:is([data-view=broadcast][data-director=open],[data-fullscreen]):not(.bc-controls)"
        " #camera-panel {\n    display:none; }" in PAGE
    )
    assert "main[data-view=broadcast].bc-controls #board { display:none; }" in PAGE
    # On a phone it is a sheet along the lower edge.
    sheet = PAGE.split("@media (max-width: 700px) {\n    " + floating, 1)[1].split("}", 1)[0]
    assert "bottom: 0;" in sheet and "top: auto;" in sheet and "!important" not in sheet
    assert "data-view=camera" not in PAGE

    _run_page_script(
        _DIRECTOR_DOM
        + r"""
const desk = directorPanel();
desk.show("open");
assert.ok(!tab.hidden && !tab.disabled && !panel.hidden && !opened());
assert.equal(tab.title,"cam_title");
assert.equal(tab.getAttribute("aria-label"),"cam_title");

// The button opens the panel over the page in use and closes it again.
tab.onclick();
assert.equal(opened(),"open");
assert.equal(workspace.dataset.view,"map");
assert.equal(tab.getAttribute("aria-pressed"),"true");
tab.onclick();
assert.equal(opened(),undefined);
assert.equal(tab.getAttribute("aria-pressed"),"false");

// It moves by its heading, never by a control, and stays inside the window.
tab.onclick();
const untouched = {...placed};
assert.deepEqual(Object.keys(untouched),["--director-y"]);
const press = (heading,control) => ({pointerId:4,clientX:300,clientY:200,
  target:{closest:selector => selector === "button" ? control : selector === "h2" ? heading : null}});
listeners.pointerdown(press(null,null));
listeners.pointermove({pointerId:4,clientX:500,clientY:400});
listeners.pointerdown(press({},{}));
listeners.pointermove({pointerId:4,clientX:500,clientY:400});
listeners.pointerdown(press({},null));
listeners.pointermove({pointerId:9,clientX:900,clientY:700});
assert.deepEqual(placed,untouched);
const spot = () => ["x","y","right"].map(name=>placed["--director-"+name]);
listeners.pointermove({pointerId:4,clientX:500,clientY:400});
assert.deepEqual(spot(),["450px","350px","auto"]);
listeners.pointermove({pointerId:4,clientX:5000,clientY:5000});
assert.deepEqual(spot(),["880px","852px","auto"]);
listeners.pointermove({pointerId:4,clientX:0,clientY:0});
assert.deepEqual(spot(),["0px","0px","auto"]);
listeners.pointermove({pointerId:4,clientX:640,clientY:260});
listeners.pointerup({pointerId:4});
assert.deepEqual(JSON.parse(stored["observer-director"]),[590,210]);
listeners.pointermove({pointerId:4,clientX:100,clientY:100});
assert.deepEqual(spot(),["590px","210px","auto"]);
// The Monitor docks this same panel, so nothing is written on its own style.
assert.deepEqual(Object.keys(panel.style),["setProperty"]);

// An engineer has neither the button nor the panel.
desk.show("");
assert.ok(tab.hidden && tab.disabled && panel.hidden && !opened());
assert.equal(tab.getAttribute("aria-pressed"),"false");
// Another page opens it where it was left. A place that cannot be read is ignored.
function reopen() {
  for (const name in placed) delete placed[name];
  delete workspace.dataset.director;
  directorPanel().show("open");
  tab.onclick();
}
reopen();
assert.deepEqual(spot(),["590px","210px","auto"]);
for (const lost of ["[1,null]","[1]","{}","nonsense"]) {
  stored["observer-director"] = lost;
  reopen();
  assert.deepEqual(placed,untouched,lost);
}
"""
    )


def test_director_panel_opens_below_the_picture_until_somebody_moves_it():
    _run_page_script(
        _DIRECTOR_DOM
        + r"""
let resized;
globalThis.ResizeObserver = class {
  constructor(notify) { resized = notify; }
  observe(node) { assert.equal(node,$("broadcast")); }
};
const desk = directorPanel(), top = () => placed["--director-y"];
desk.show("open");
resized();  // Closed, it needs no place.
assert.deepEqual(placed,{});
tab.onclick();
assert.equal(top(),"428px");
picture.bottom = 500.6;
resized();
assert.equal(top(),"509px");
// On a low screen 330 px stay in sight. The alerts scroll inside them.
picture.bottom = 800;
resized();
assert.equal(top(),"554px");
panel.scrollHeight = 200;
resized();
assert.equal(top(),"684px");
// It never covers its own button.
panel.scrollHeight = 620;
innerHeight = 400;
resized();
assert.equal(top(),"104px");
innerHeight = 900;
picture.bottom = 420;
// The notice of a locked panel is short and answers its button from right below.
desk.show("locked");
assert.equal(opened(),"locked");
assert.equal(top(),"104px");
desk.show("open");
assert.equal(top(),"428px");
listeners.pointerdown({pointerId:1,clientX:260,clientY:160,target:{closest:s=>s === "h2" ? {} : null}});
listeners.pointermove({pointerId:1,clientX:460,clientY:360});
resized();
assert.equal(top(),"350px");
"""
    )


def test_a_moved_director_panel_stays_inside_a_smaller_window():
    _run_page_script(
        _DIRECTOR_DOM
        + r"""
const notices = {};
globalThis.addEventListener = (name,listener) => { notices[name] = listener; };
const desk = directorPanel(), spot = () => ["x","y"].map(name=>placed["--director-"+name]);
function resize(width) {
  innerWidth = width;
  notices.resize();
  return spot();
}
desk.show("open");
assert.deepEqual(resize(1280),[undefined,undefined]);
assert.ok(!opened());
tab.onclick();
listeners.pointerdown({pointerId:4,clientX:300,clientY:200,target:{closest:s=>s === "h2" ? {} : null}});
listeners.pointermove({pointerId:4,clientX:5000,clientY:300});
listeners.pointerup({pointerId:4});
assert.deepEqual(spot(),["880px","250px"]);
assert.deepEqual(resize(900),["500px","250px"]);
// A larger window gives it back the place where it was left.
assert.deepEqual(resize(1280),["880px","250px"]);
assert.equal(opened(),"open");
// A browser that keeps nothing also holds it inside.
global.localStorage = null;
assert.deepEqual(resize(700),["300px","250px"]);
"""
    )


def test_locked_director_panel_says_who_can_unlock_it_from_each_place():
    from lfs_telemetry.app.observer_page import PAGE

    # Locked, it shows only the notice, also over the Monitor, where nothing can be docked.
    assert (
        "main[data-director=locked] :is(.camera-body,#camera-auto),\n"
        "  main:not([data-director=locked]) #camera-locked { display: none; }" in PAGE
    )
    assert "#view-lfs:not([data-state=locked]) .lock { display: none; }" in PAGE
    assert (
        "body:has(main[data-view=broadcast]) #view-lfs:not([data-state=locked]) { display: none; }"
        in PAGE
    )
    _run_page_script(
        _DIRECTOR_DOM
        + r"""
globalThis.fetch = () => assert.fail("A locked panel asks for nothing");
const visit = {live:true,me:null,session:{},rows:[]};
for (const [hostname,remote,notice] of [
  ["localhost",null,"cam_locked_here"], ["127.0.0.1",null,"cam_locked_here"],
  ["[::1]",null,"cam_locked_here"], ["192.0.2.7",null,"cam_locked_lan"],
  ["guest.example",{engineer:false},"cam_locked_guest"]
]) {
  globalThis.location = {hostname};
  globalThis.LFS_REMOTE = remote;
  const sync = cameraAccess("");
  sync(visit);
  assert.equal($("camera-locked").textContent,notice);
  assert.equal(tab.dataset.state,"locked");
  assert.equal(tab.title,"cam_title · cam_locked");
  assert.equal(tab.getAttribute("aria-label"),tab.title);
  assert.ok(!tab.hidden && !tab.disabled && !panel.hidden && !opened());
  tab.onclick();
  assert.equal(opened(),"locked");
  // Closing this notice does not decide how the panel opens another day.
  tab.onclick();
  assert.deepEqual([opened(),stored],[undefined,{}]);
  // An engineer never directs. Without private data they are a visitor again.
  for (const seat of [{me:{row:0}},{session:{driver_away:true}},{session:{waiting_driver:true}}]) {
    tab.onclick();
    sync({...visit,...seat});
    assert.ok(tab.hidden && tab.disabled && panel.hidden && !opened());
    sync(visit);
    assert.ok(!tab.hidden && !opened());
  }
}
"""
    )


def test_director_panel_greets_who_comes_from_studio_and_remembers_when_it_was_closed():
    _run_page_script(
        _DIRECTOR_DOM
        + r"""
cameraControls = () => ({render(){},disable(){}});
globalThis.fetch = () => new Promise(()=>{});
const visit = last = {live:true,me:null,session:{},rows:[]};
function arrive(secret = "x".repeat(36)) {
  delete workspace.dataset.director;
  const sync = cameraAccess(secret);
  sync(visit);
  return sync;
}
let sync = arrive();
assert.equal(opened(),"open");
tab.onclick();
sync(visit);
assert.equal(opened(),undefined);
arrive();
assert.equal(opened(),undefined);
tab.onclick();
assert.equal(opened(),"open");
arrive();
assert.equal(opened(),"open");
// Nothing can be remembered in a private window. It opens and closes all the same.
global.localStorage = {getItem(){throw Error("private")},setItem(){throw Error("private")}};
sync = arrive();
assert.equal(opened(),"open");
tab.onclick();
sync(visit);
assert.equal(opened(),undefined);
// A guest who receives the permission while watching finds the button unlocked,
// and nothing covers the page. Read with the notice open, it becomes the panel.
globalThis.LFS_REMOTE = {engineer:false};
sync = arrive("");
assert.equal(tab.dataset.state,"locked");
remoteCameraGrant = true;
sync(visit);
assert.equal(tab.dataset.state,"open");
assert.equal(tab.title,"cam_title");
assert.equal(opened(),undefined);
remoteCameraGrant = false;
sync(visit);
tab.onclick();
assert.equal(opened(),"locked");
remoteCameraGrant = true;
sync(visit);
assert.equal(opened(),"open");
remoteCameraGrant = false;
sync(visit);
assert.equal(opened(),"locked");
"""
    )


def test_a_page_opened_by_studio_directs_with_the_key_in_its_address():
    _run_page_script(
        _DIRECTOR_DOM
        + r"""
assert.equal(location.hash,"");
const requests = [];
globalThis.fetch = async (path,options) => {
  requests.push([path,options.headers.Authorization]);
  return {status:200,ok:true,json:async()=>({director:{allowed:true,token:5,target:1},rows:[{plid:1,name:"A"}]})};
};
last = {live:true,me:null,session:{},rows:[]};
lastSeen = Date.now();
(async () => {
  assert.equal(lfsCamera,null);
  syncCamera(last);
  await new Promise(resolve=>setImmediate(resolve));
  assert.deepEqual(requests,[["/camera.json","Bearer "+"k".repeat(43)]]);
  assert.equal(opened(),"open");
  assert.equal(lfsCamera.shot({plid:1,name:"A"}),"on");
})().catch(error=>{console.error(error);process.exitCode=1;});
""",
        setup=r"""
globalThis.location = {hash:"#camera="+"k".repeat(43),href:"http://localhost/",protocol:"http:",hostname:"localhost"};
globalThis.history = {replaceState(){ location.hash = ""; }};
""",
    )


def test_a_driver_of_the_timing_page_can_be_put_on_camera_like_in_the_selector():
    _run_page_script(
        _CAMERA_DOM
        + r"""
const rows = [{plid:1,name:"A",entry_id:41},{plid:2,name:"B",entry_id:42}];
const director = {allowed:true,token:7,leader:1,target:1,view:2,suggestions:[]};
const render = cars => controls.render({director,rows:cars || rows},false);
const shots = () => rows.map(row => controls.shot({...row,lap:9}));
assert.deepEqual(shots(),["",""]);  // LFS has not confirmed anything yet.
render();
assert.deepEqual(shots(),["on","cut"]);
const chosen = {...rows[1],lap:9};
controls.cut(chosen);
assert.deepEqual(commands,[{token:7,plid:2,view:255}]);
assert.ok(guards[0]());
// Never another driver: not a car that has gone, a number that LFS gave to
// somebody else, nor the relief who has just taken the wheel.
for (const other of [{plid:3,name:"C",entry_id:43},{...chosen,entry_id:50},{...chosen,handover:{count:1}}]) {
  assert.equal(controls.shot(other),"");
  controls.cut(other);
}
assert.equal(commands.length,1);
render([rows[0],{...rows[1],name:"C",handover:{count:1,previous:"B",lap:4}}]);
assert.ok(!guards[0]());
render();
assert.ok(guards[0]());
director.allowed = false;
render();
assert.ok(!guards[0]());
assert.deepEqual(shots(),["",""]);
director.allowed = true;
render();
controls.disable();
assert.deepEqual(shots(),["",""]);
controls.cut(chosen);
assert.equal(commands.length,1);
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
const ahead = $("camera-ahead"), after = $("camera-behind"), status = $("camera-status");
render();
assert.equal(ahead.textContent,"↑ P3");
assert.equal(after.textContent,"↓ P6");
assert.ok(ahead.title.includes("P3 · <B>★"));
assert.equal(ahead.getAttribute("aria-label"),ahead.title);
assert.equal(status.textContent,"<Wait for Auto>");
assert.equal(status.innerHTML,"");
const tags = () => $("camera-alerts").children.map(line => line.querySelector("strong").innerHTML);
assert.ok(tags().every(s=>!s.includes("auto-pick")));
assert.deepEqual(tags().map(s=>s.includes("on-air")),[false,true,false]);
click(ahead);
click(after);
assert.ok(guards.every(canSend => canSend()));
listeners.pointerdown(target(after));
director.behind = 9;
render();
assert.equal(after.textContent,"↓ P7");
assert.ok(!guards[1]());
listeners.click(target(after));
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
assert.ok(ahead.disabled && !after.disabled);
assert.equal(ahead.textContent,"↑ —");
assert.equal(ahead.title,"cam_ahead");
Object.assign(director,{target:9,ahead:10,behind:null});
render();
assert.ok(!ahead.disabled && after.disabled);
Object.assign(director,{allowed:false,feedback:"Unavailable"});
render();
assert.ok(ahead.disabled && after.disabled);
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


def test_camera_offers_its_own_shots_in_a_row_of_their_own():
    _run_page_script(
        _CAMERA_DOM
        + r"""
const rows = [{pos:1,plid:3,name:"Pilot"}];
const director = {allowed:true,token:71,target:3,view:2};
const render = () => controls.render({director,rows},false);
const views = $("camera-views").children, shots = $("camera-shots").children.slice(0,4);
const on = list => list.map(button=>button.getAttribute("aria-pressed") === "true");
render();
assert.equal($("camera-shots-title").textContent,"cam_shots");
assert.deepEqual(shots.map(button=>button.textContent),
  ["cam_front","cam_side","cam_low","cam_track"]);
assert.deepEqual(on(views),[true,false,false,false]);
assert.deepEqual(on(shots),[false,false,false,false]);
// The three that follow the car need no road. The cameras beside the track do.
assert.deepEqual(shots.map(button=>!!button.disabled),[false,false,false,true]);
for (const [index,view] of [16,17,18].entries()) {
  click(shots[index]);
  assert.deepEqual(commands.pop(),{token:71,plid:3,view});
  // Only what LFS confirms is lit: the view that was on until then.
  assert.equal(on(shots)[index],false);
  director.view = view;
  render();
  assert.deepEqual(on(shots),[0,1,2,3].map(n=>n === index));
  assert.deepEqual(on(views),[false,false,false,false]);
}
director.target = null;
render();
assert.ok(shots.every(button=>button.disabled));
"""
    )


def test_camera_offers_the_cameras_beside_the_track_and_to_do_without_the_one_on_air():
    _run_page_script(
        _CAMERA_DOM
        + r"""
const rows = [{pos:1,plid:3,name:"Pilot"}];
const director = {allowed:true,token:71,target:3,view:2};
const render = () => controls.render({director,rows},false);
const row = $("camera-shots").children, beside = row[4];
const [skip,all] = beside.children;
assert.equal(row.length,5);
assert.equal(beside.id,"camera-beside");
render();
assert.ok(row[3].disabled && beside.hidden, "a track without a road has no cameras");
director.track_cameras = [12,0];
render();
assert.ok(!row[3].disabled && beside.hidden, "only while one of them is on air");
click(row[3]);
assert.deepEqual(commands.pop(),{token:71,plid:3,view:19});
director.view = 19;
render();
assert.equal(row[3].getAttribute("aria-pressed"),"true");
assert.ok(!beside.hidden && !skip.disabled && all.disabled);
assert.equal(skip.textContent,"cam_beside_off");
assert.equal(skip.title,"cam_beside_off_hint");
assert.equal(all.title,"cam_beside_all_hint");
click(skip);
assert.deepEqual(commands.pop(),{token:71,track_cameras:"off"});
click(all);
assert.equal(commands.length,0,"nothing to bring back");
director.track_cameras = [11,1];
render();
assert.ok(!skip.disabled && !all.disabled);
assert.equal(all.textContent,"cam_beside_all (1)");
click(all);
assert.deepEqual(commands.pop(),{token:71,track_cameras:"all"});
// The last camera stays.
director.track_cameras = [1,11];
render();
assert.ok(skip.disabled && !all.disabled);
click(skip);
assert.equal(commands.length,0);
// Another view, or a camera that is nobody's to direct, and the two are gone.
director.view = 16;
render();
assert.ok(beside.hidden && skip.disabled && all.disabled);
director.view = 19;
render();
assert.ok(!beside.hidden);
director.allowed = false;
render();
assert.ok(beside.hidden && skip.disabled && all.disabled);
director.allowed = true;
render();
controls.disable();
assert.ok(beside.hidden);
// A guest over the Internet has the view, and not the two buttons: the cameras are the host's.
globalThis.LFS_REMOTE = {video:true};
director.track_cameras = [11,1];
render();
assert.ok(!row[3].disabled && beside.hidden && skip.disabled && all.disabled);
click(row[3]);
assert.deepEqual(commands.pop(),{token:71,plid:3,view:19});
delete globalThis.LFS_REMOTE;
render();
assert.ok(!beside.hidden && !skip.disabled && !all.disabled);
"""
    )


def test_a_guest_over_the_internet_can_send_every_view_that_the_panel_offers():
    """The page checks a cut of a guest before it sends it, and knew only the views of LFS.

    The four shots were buttons that did nothing: the server would have taken them.
    """
    _run_page_script(
        _DIRECTOR_DOM
        + r"""
const requests = [];
const camera = {director:{allowed:true,token:5,leader:1,target:1,view:2,suggestions:[],track_cameras:[11,1]},
  rows:[{plid:1,name:"A",entry_id:41}]};
globalThis.fetch = async (path,options) => {
  requests.push([path,options.method,options.body ? JSON.parse(options.body) : null]);
  return {status:200,ok:true,json:async()=>(options.body ? {ok:true} : camera)};
};
globalThis.LFS_REMOTE = {engineer:false};
remoteCameraGrant = true;
last = {live:true,me:null,session:{},rows:[]};
lastSeen = Date.now();
const turn = () => new Promise(resolve=>setImmediate(resolve));
(async () => {
  const sync = cameraAccess("");
  sync(last);
  await turn();
  assert.deepEqual(requests.splice(0),[["camera.json","GET",null]]);
  // The buttons of the guest's own panel, after those of the panel of the harness.
  // Each panel leaves four views, four shots and the row of the cameras beside the track.
  const own = [...$("camera-views").children.slice(4),...$("camera-shots").children.slice(5,9)];
  assert.equal(own.length,8);
  const sent = [];
  for (const button of own.slice(1)) {
    click(button);
    await turn(); await turn();
    sent.push(...requests.splice(0).filter(([path]) => path === "camera").map(([,,body]) => body.view));
    sync(last);
    await turn();
    requests.splice(0);
  }
  assert.deepEqual(sent,[3,0,1,16,17,18,19]);
})().catch(error=>{console.error(error);process.exitCode=1;});
""",
    )
