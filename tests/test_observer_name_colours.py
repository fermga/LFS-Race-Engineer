"""LFS colours decorate a driver's name without redefining the driver or the text."""

from tests.test_observer_server import _DRIVER_DOM, _run_page_script


def test_colour_runs_are_fixed_escaped_and_bound_to_the_exact_plain_name():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const row = {name:'A<B>&"C', plid:4, name_runs:[[0,"A"],[8,"<B>"],[4,'&"C']]};
const painted = '<span class="lfs-ink c0">A</span>&lt;B&gt;<span class="lfs-ink c4">&amp;&quot;C</span>';
assert.equal(paintedName(row),painted);
assert.ok(driverHeading(row).includes(painted));
assert.ok(pickDriver(row).includes(painted));
assert.ok(pickDriver(row).includes('title="A&lt;B&gt;&amp;&quot;C"'));
for (let code=0;code<=7;code++) {
  const name = '<img src=x onerror="a()">';
  assert.equal(paintedName({name,name_runs:[[code,name]]}),
    '<span class="lfs-ink c'+code+'">&lt;img src=x onerror=&quot;a()&quot;&gt;</span>');
}
for (const runs of [undefined,{}, [], [[1,"A"]], [[8,row.name]], [[1,row.name,"extra"]],
   [[4,row.name],[5,""]], [null], [[1,null]], [[9,row.name]], [[-1,row.name]], [[true,row.name]],
   [[0.5,row.name]], [["4",row.name]], [['4" onclick="a()',row.name]]]) {
  const bad = {...row,name_runs:runs};
  assert.equal(paintedName(bad),"");
  assert.equal(driverHeading(bad),'<div class="me-name">A&lt;B&gt;&amp;&quot;C</div>');
}
"""
    )


def test_colour_changes_preserve_driver_selection_and_native_option_text():
    _run_page_script(
        _DRIVER_DOM
        + r"""
const a = {name:"R<&>",name_runs:[[1,"R"],[3,"<&>"]],pos:1,plid:4,lap:2};
const b = {name:"B",name_runs:[[6,"B"]],pos:2,plid:7,lap:2};
const state = last = {live:true,session:{track:"BL1",epoch:2,mode:"race"},rows:[a,b]};
const ref = followed = inspected = driverRef(state,a);
chooseSide(state,"A",a); chooseSide(state,"B",b);
assert.ok(logItem({...a,kind:"retired"}).includes(paintedName(a)));
for (const id of ["pair-a","pair-b","pair-c","pair-d","map-follow","camera-driver"]) {
  const select = $(id), caption = select.nextElementSibling = element(Symbol());
  caption.classList.toggle("driver-caption",true);
  syncSelector(state,select,ref,null);
  const before = select.writes;
  assert.equal(select.value,"4");
  assert.match(select.innerHTML,/P1 R&lt;&amp;&gt;/);
  assert.doesNotMatch(select.innerHTML,/lfs-ink/);
  assert.equal(caption.innerHTML,"P1 "+paintedName(a));
  a.name_runs[0][0] = a.name_runs[0][0] === 1 ? 2 : 1;
  syncSelector(state,select,ref,null);
  assert.equal(select.writes,before);
  assert.equal(caption.innerHTML,"P1 "+paintedName(a));
  assert.equal(selectedCar(state,select),a);
  assert.equal(resolveDriver(state),a);
  assert.deepEqual([slots.A.id,slots.B.id,followed.id],[4,7,4]);
  syncSelector(state,select,null,null);
  assert.equal(caption.innerHTML,"");
}
"""
    )


def test_engineer_headings_flags_traffic_and_events_preserve_their_own_unicode_names():
    _run_page_script(
        _DRIVER_DOM
        + r"""
T = {fastest:"Fastest lap {time} · {who}",flag_yellow:"Yellow",flag_green:"Green"};
const own = {name:"T★ | Río™",name_runs:[[1,"T★"],[8," | "],[3,"Río™"]],pos:2,plid:4,lap:2,yellow:true};
const other = {name:"<B>$&",name_runs:[[2,"<B>"],[6,"$&"]],pos:1,plid:7,lap:2,yellow:true};
const state = last = {live:true,session:{track:"BL1",epoch:2,mode:"race"},rows:[other,own],
  me:{row:1,traffic:{ahead:[[0,31]],behind:[],note:""},speed_kmh:100,tyres:[]},
  flags:{yellow:[other.name,own.name]},fastest:{...other,ms:62228}};
drawHeader(state,false);
assert.ok($("fast").innerHTML.includes(paintedName(other)));
assert.ok($("flag").innerHTML.includes(paintedName(other)+", "+paintedName(own)));
assert.doesNotMatch($("flag").innerHTML,/<B>/);
const writes = $("fast").writes;
drawHeader(state,false);
assert.equal($("fast").writes,writes);
workspace = {dataset:{view:"overview"}};
drawDriver(state);
assert.ok($("driver-brief").innerHTML.includes(paintedName(own)));
workspace.dataset.view = "driver";
drawWheels = () => {};
for (const mode of ["race","practice","qualifying"]) {
  state.session.mode = mode;
  drawDriver(state);
  assert.ok($("driver-times").innerHTML.includes(paintedName(own)));
  for (const name of [own,other]) assert.ok($("traffic-rows").innerHTML.includes(paintedName(name)));
}
chooseSide(state,"C",other);
drawDriver(state);
assert.ok($("tracked-c").innerHTML.includes(paintedName(other)));
const old = {...other,kind:"retired",name_runs:[[0,other.name]]};
assert.ok(logItem(old).includes(paintedName(old)));
assert.ok(!logItem(old).includes(paintedName(other)));
assert.doesNotMatch(logItem({...old,name_runs:null}),/lfs-ink|<B>/);
state.flags.yellow = ["<different>"];
drawHeader(state,false);
assert.doesNotMatch($("flag").innerHTML,/lfs-ink|<different>/);
state.flags.yellow = [];
drawHeader(state,false);
assert.equal($("flag").innerHTML,"Green");
"""
    )
