"""Observer updates belong to the visible view, but selections span all views."""

from tests.test_observer_server import _DRIVER_DOM, _run_page_script


def test_hidden_panels_keep_driver_identity_and_defer_the_table_until_it_is_visible():
    _run_page_script(
        _DRIVER_DOM
        + r"""
let small=false, boards=0, cards=0;
const matchMedia=()=>({matches:small});
workspace=$("main");
const rows=[{pos:1,plid:3,name:"Alpha",lap:5}];
const state={live:true,rows,session:{epoch:1,track:"BL1",mode:"race"}};
const empty={...state,rows:[]};
drawTracking=()=>cards++;
drawHighlights=()=>boards++;
chooseSide(state,"A",rows[0]);
inspected=driverRef(state,rows[0]);
revealRow=true;
workspace.dataset.view="driver";
drawBoard(state);
workspace.dataset.view="broadcast";
workspace.classList.toggle("bc-controls",true);
drawBoard(state);
workspace.classList.toggle("bc-controls",false);
workspace.dataset.fullscreen="true";
drawBoard(state);
// The cards are in both: beside the observed car and under the enlarged picture.
assert.deepEqual([boards,cards,slots.A.id,inspected.id,revealRow],[0,2,3,3,true]);
drawBoard({...state,session:{...state.session,epoch:2}});
assert.equal(slots.A,null);
assert.equal(inspected,null);
delete workspace.dataset.fullscreen;
drawBoard(empty);
assert.deepEqual([boards,cards,revealRow],[1,3,false]);
workspace.dataset.view="map";  // the enlarged circuit keeps the standings alone
drawBoard(empty);
assert.deepEqual([boards,cards],[2,3]);
small=true;
drawBoard(empty);
assert.deepEqual([boards,cards],[2,3]);
workspace.dataset.view="driver";
drawBoard(empty);
assert.deepEqual([boards,cards],[2,4]);
workspace.dataset.view="overview";
drawBoard(empty);
assert.deepEqual([boards,cards],[3,5]);
"""
    )


def test_selector_formats_new_options_only_for_roster_and_identity_changes():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const selector=$("map-follow");
let formats=0;
const render=updateMarkup;
updateMarkup=(node,html)=>{if(node===selector) formats++;render(node,html);};
const a={pos:1,plid:7,name:"<Driver>",lap:1}, b={pos:2,plid:3,name:"B",lap:1};
const state={session:{epoch:3,track:"BL1",mode:"race"},rows:[a,b]};
const sync=()=>syncSelector(structuredClone(state),selector,{id:7},"<Nobody>");
sync();
assert.match(selector.innerHTML,/^<option value="">&lt;Nobody&gt;<.*P1 &lt;Driver&gt;/);
a.speed_kmh=120; a.lap++;
sync();
assert.equal(formats,1);
assert.equal(selectedCar(state,selector),a);
assert.equal(selectedCar({...state,rows:[{...a,lap:1}]},selector),null);
a.lap=1;
sync();
assert.equal(selectedCar(state,selector),a);
state.rows.reverse(); a.pos=2; b.pos=1;
sync();
assert.match(selector.innerHTML,/value="3">P1 B.*value="7">P2 &lt;Driver&gt;/);
assert.equal(selectedCar(state,selector),a);
state.session.epoch++;
assert.equal(selectedCar(state,selector),null);
sync();
assert.equal(selectedCar(state,selector),a);
assert.equal(formats,4);
"""
    )


def test_unchanged_timing_does_not_rewrite_header_or_panel_visibility():
    _run_page_script(
        _DRIVER_DOM
        + r"""
workspace=$("main");
workspace.dataset.view="overview";
const matchMedia=()=>({matches:false});
const state={live:true,rows:[],flags:{yellow:[]},session:{track:"BL1",mode:"practice"}};
const watched=["flag","progress","driver","driver-inputs","detail","tracking-hint",
  ...[..."abcd"].map(key=>"card-"+key),"highlights","waiting","total"];
let changes=0;
for(const id of watched) for(const key of ["hidden","disabled"]){
  let value=false;
  Object.defineProperty($(id),key,{get(){return value},set(v){value=v;changes++;}});
}
const paint=()=>{drawHeader(state,false);drawBoard(state);drawDriver(state);};
const counts=()=>[changes,...["track","mode","laps","flag","cars"].map(id=>$(id).writes)];
paint();
const before=counts();
assert.ok(changes>0);
paint();
assert.deepEqual(counts(),before);
state.session.track="SO4";
paint();
assert.equal($("track").textContent,"SO4");
assert.equal(changes,before[0]);
"""
    )
