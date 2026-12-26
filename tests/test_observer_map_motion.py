"""Drive the real Observer draw loop with a deterministic display clock."""

from tests.test_observer_server import _run_page_script


def test_sector_gates_are_light_grey_and_unlabelled_in_global_and_close_up_views():
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
const lines=[],colours=[];
const g={save(){}, restore(){}, beginPath(){},
  moveTo(x,y){lines.push([x,y]);}, lineTo(x,y){lines.at(-1).push(x,y);},
  stroke(){colours.push(this.strokeStyle);}};
const gates=[[20,50,1,0],[90,50,0,1],[170,70,1,0]];
const box={width:200,height:100};
drawSplits(g,gates,x=>x,y=>100-y,8,box);
assert.deepEqual(lines,[[8,50,32,50],[90,62,90,38],[158,30,182,30]]);
assert.deepEqual(colours,Array(3).fill("#b6c4d2"));
assert.notEqual(MAP_STYLE.sector,MAP_STYLE.finish);
assert.ok(colours.every(c=>/^#[a-f0-9]{6}$/i.test(c)));
lines.length=0;
drawSplits(g,gates,x=>100+(x-90)*6,y=>50+(50-y)*6,60,box);
assert.deepEqual(lines,[[100,85,100,15]]);
assert.equal(colours.at(-1),colours[1]);
"""
    )


_CLOCK = r"""
const assert = require("node:assert/strict");
let now=0, next=0, callbacks=new Map(), frames=[], updates=[];
const performance={now:()=>now};
function requestAnimationFrame(fn) { callbacks.set(++next, fn); return next; }
function cancelAnimationFrame(id) { callbacks.delete(id); }
function paint(ms) {
  now=ms;
  assert.ok(callbacks.size<=1);
  const pending=[...callbacks.values()]; callbacks.clear();
  for(const fn of pending) fn(ms);
}
drawMap = state => frames.push({at:now,rows:structuredClone(state.rows)});
syncTabs = () => {};
drawHeader = state => updates.push(["flags",state]);
drawBoard = state => updates.push(["timing",state]);
drawDriver = state => updates.push(["driver",state]);
const car = (x, extra={}) => ({plid:3,name:"One",x,y:2,heading_rad:0,lap:2, ...extra});
function feed(ms,rows,extra={}) {
  now=ms;
  last={live:true,session:{track:"BL1",mode:"race"},rows,...extra};
  lastSeen=Date.now(); draw();
}
const shown=()=>frames.at(-1).rows;
"""


def test_only_map_positions_are_smoothed_and_never_extrapolated():
    _run_page_script(
        _CLOCK
        + r"""
feed(0,[car(0,{heading_rad:3.1}),car(20,{plid:4})]);
assert.equal(shown()[0].x,0);
const target=car(10,{heading_rad:-3.1,lap:3,y:6,arrow:"own"});
feed(100,[car(24,{plid:4}),target]);
assert.deepEqual(updates.slice(-3),[["flags",last],["timing",last],["driver",last]]);
paint(200);
assert.equal(shown()[0].x,22);
assert.equal(shown()[1].x,5);
assert.equal(shown()[1].y,4);
assert.equal(shown()[1].arrow,"own");
assert.ok(Math.abs(shown()[1].heading_rad-Math.PI)<1e-8);
assert.equal(last.rows[1].x,10);
assert.equal(updates.length,6);
draw(); // resize must not start a new transition
assert.equal(shown()[1].x,5);
paint(250); paint(300);
assert.deepEqual(shown()[1],target);
assert.equal(callbacks.size,0);
"""
    )


def test_cars_keep_the_pace_of_a_picture_in_slow_motion():
    _run_page_script(
        _CLOCK
        + r"""
let pace=.25;
broadcast={refresh(){},pick:state=>state,delayed:()=>true,pace:()=>pace};
// At a quarter of the speed, one recorded sample lasts four polls.
feed(0,[car(0)]);
feed(400,[car(10)]);
paint(800);
assert.equal(shown()[0].x,5);
feed(800,[car(15)]);
paint(1200);
assert.equal(shown()[0].x,10);
paint(1600);
assert.equal(shown()[0].x,15);
assert.equal(callbacks.size,0);
// The same interval at normal speed is a gap: the new position appears at once.
pace=1;
feed(2000,[car(20)]);
assert.equal(shown()[0].x,20);
assert.equal(callbacks.size,0);
"""
    )


def test_no_motion_through_a_teleport_pit_stop_replacement_or_missing_update():
    _run_page_script(
        _CLOCK
        + r"""
for (const [replacement,change] of [
  [car(400),{}], [car(9,{pit:true}),{}], [car(9,{stops:1}),{}],
  [car(9,{lap:1}),{}], [car(9,{name:"Replacement"}),{}], [car(9,{plid:0}),{}],
  [car(null,{y:null}),{}], [car(9,{heading_rad:null}),{}],
  [car(9),{session:{mode:"race",track:"SO1"}}],
  [car(9),{session:{mode:"practice",track:"BL1"}}], [car(9),{live:false}]
]) {
  feed(now+600,[car(0)]);
  feed(now+100,[replacement],change);
  paint(now+50);
  assert.deepEqual(shown(),[replacement]);
  assert.equal(callbacks.size,0);
}
feed(now+500,[car(0)]);
feed(now+100,[car(8)]);
assert.equal(callbacks.size,1);
feed(now+25,[]); paint(now+100);
assert.deepEqual(shown(),[]);
assert.equal(callbacks.size,0);
feed(now+100,[car(10)]); feed(now+550,[car(17)]);
assert.equal(shown()[0].x,17);
assert.equal(callbacks.size,0);
"""
    )


def test_failed_poll_cancels_the_animation_and_first_good_position_is_immediate():
    _run_page_script(
        _CLOCK
        + r"""
(async () => {
  feed(0,[car(0)]);
  feed(100,[car(10)]);
  paint(200);
  assert.equal(shown()[0].x,5);
  json = async () => { throw Error("offline"); };
  await tick();
  assert.equal(callbacks.size,0);
  assert.equal(currentState().live,false);
  paint(230);
  assert.equal(shown()[0].x,5);
  feed(250,[car(12)]);
  assert.equal(shown()[0].x,12);
  assert.equal(callbacks.size,0);
  feed(300,[car(12)]);
  assert.equal(callbacks.size,0);
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )


def test_hidden_maps_cancel_motion_and_reopen_at_the_current_position():
    _run_page_script(
        _CLOCK
        + r"""
let small=false;
const matchMedia=()=>({matches:small});
workspace={dataset:{view:"overview"}};
feed(0,[car(0)]);
feed(100,[car(8)]);
assert.equal(callbacks.size,1);
small=true;  // One thing at a time: General has no map on a small screen.
draw();
assert.equal(callbacks.size,0);
const previous=frames.length;
feed(150,[car(12)]);
feed(200,[car(16)]);
assert.equal(frames.length,previous);
workspace.dataset.view="map";
draw();
assert.equal(shown()[0].x,16);
feed(300,[car(20)]);
assert.equal(callbacks.size,1);
workspace.dataset.view="broadcast";
workspace.dataset.fullscreen="true";
draw();
assert.equal(callbacks.size,0);
feed(350,[car(22)]);
assert.equal(shown()[0].x,16);
delete workspace.dataset.fullscreen;
draw();
assert.equal(shown()[0].x,22);
"""
    )


def test_map_frame_pacing_is_independent_of_screen_refresh_rate_and_polling():
    _run_page_script(
        _CLOCK
        + r"""
for (const hz of [60,75,90,120,144]) {
  const start=now+1000;
  frames=[]; updates=[];
  feed(start,[car(0)]);
  let count=0;
  for (let i=1;i<=hz*2;i++) {
    const time=start+i*1000/hz;
    while (count<19 && time+.0001 >= start+(count+1)*100) {
      count++; feed(start+count*100,[car(count*5)]);
    }
    paint(time);
  }
  paint(start+2100);
  assert.equal(callbacks.size,0);
  assert.ok(frames.length>=55 && frames.length<=62, [hz,frames.length]);
  assert.equal(updates.length,20*3);
  assert.equal(shown()[0].x,95);
  assert.ok(frames.every((f,i)=>!i || f.rows[0].x>=frames[i-1].rows[0].x));
}
"""
    )


def test_motion_bridges_one_duplicate_and_cuts_on_pause_rewind_and_long_gaps():
    _run_page_script(
        _CLOCK
        + r"""
const snap=(ms,x,replay=ms,paused=false)=>feed(ms,[car(x)],{
  session:{track:"RO1",mode:"race",replay_ms:replay,paused}});
snap(0,0);snap(100,10);
paint(150);assert.equal(shown()[0].x,2.5);
snap(200,10); // An HTTP response repeated the previous MCI positions.
paint(250);assert.equal(shown()[0].x,7.5);
paint(300);assert.equal(shown()[0].x,10);
assert.equal(callbacks.size,0);
snap(400,20);
paint(450);assert.equal(shown()[0].x,12.5);
snap(605,29); // One late update must not teleport the car.
paint(655);assert.ok(shown()[0].x>20 && shown()[0].x<29);
snap(700,30,700,true);assert.equal(shown()[0].x,30);
assert.equal(callbacks.size,0);
snap(800,32);snap(900,36);paint(950);
snap(1000,25,400);assert.equal(shown()[0].x,25);
assert.equal(callbacks.size,0);
snap(1400,31);assert.equal(shown()[0].x,31);
assert.equal(callbacks.size,0);
"""
    )
