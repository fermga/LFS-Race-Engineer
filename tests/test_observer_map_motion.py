"""Drive the beat that map and instruments share, with a deterministic display clock."""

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
let now=0, next=0, callbacks=new Map(), frames=[], updates=[], dials=[];
const performance={now:()=>now};
function requestAnimationFrame(fn) { callbacks.set(++next, fn); return next; }
function cancelAnimationFrame(id) { callbacks.delete(id); }
function paint(ms) {
  now=ms;
  assert.ok(callbacks.size<=1);
  const pending=[...callbacks.values()]; callbacks.clear();
  for(const fn of pending) fn(ms);
}
drawMap = state => { mapViewPending=false; frames.push({at:now,rows:structuredClone(state.rows)}); };
moveInstruments = state => dials.push(structuredClone(state.me));
syncTabs = () => {};
drawHeader = state => updates.push(["flags",state]);
drawBoard = state => updates.push(["timing",state]);
drawDriver = state => updates.push(["driver",state]);
const car = (x, extra={}) => ({plid:3,name:"One",x,y:2,heading_rad:0,lap:2, ...extra});
function feed(ms,rows,{session,...extra}={}) {
  now=ms;
  last={live:true,session:{track:"BL1",mode:"race",...session},rows,...extra};
  lastSeen=Date.now(); draw();
}
const shown=()=>frames.at(-1).rows;
const close=(a,b,gap=1e-6)=>assert.ok(Math.abs(a-b)<=gap,a+" vs "+b);
"""


def test_only_positions_are_smoothed_and_never_beyond_a_reading():
    _run_page_script(
        _CLOCK
        + r"""
feed(0,[car(0,{heading_rad:3.1}),car(20,{plid:4})]);
assert.equal(shown()[0].x,0);
assert.equal(callbacks.size,0);
const target=car(10,{heading_rad:-3.1,lap:3,y:6,arrow:"own"});
feed(100,[car(24,{plid:4}),target]);
assert.deepEqual(updates.slice(-3),[["flags",last],["timing",last],["driver",last]]);
// The picture waits for the reading, so there is always a next one to go to.
assert.equal(shown()[1].x,0);
paint(150);
assert.equal(shown()[0].x,22);
assert.equal(shown()[1].x,5);
assert.equal(shown()[1].y,4);
assert.equal(shown()[1].arrow,"own");
close(Math.abs(shown()[1].heading_rad),Math.PI);  // the short way round
assert.equal(last.rows[1].x,10);
assert.equal(updates.length,6);
draw(); // a resize must not start again
assert.equal(shown()[1].x,5);
paint(200);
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
// At a quarter of the speed, one recorded sample lasts four polls, by its own clock too.
for (const told of [() => ({}),ms => ({at_ms:5000+ms*pace})]) {
  const start=now+3000, take=(ms,x)=>feed(start+ms,[car(x)],{session:told(ms)});
  pace=.25;
  take(0,0); take(400,10);
  paint(start+600);
  close(shown()[0].x,5);
  take(800,15);
  paint(start+1000);
  close(shown()[0].x,12.5);
  paint(start+1200);
  assert.equal(shown()[0].x,15);
  assert.equal(callbacks.size,0);
  // The same interval at normal speed is a gap: the new position appears at once.
  pace=1;
  take(2000,20);
  assert.equal(shown()[0].x,20);
  assert.equal(callbacks.size,0);
}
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
  [car(9),{session:{track:"SO1"}}], [car(9),{session:{epoch:2}}],
  [car(9),{session:{mode:"practice"}}], [car(9),{live:false}]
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
  paint(150);
  assert.equal(shown()[0].x,5);
  json = async () => { throw Error("offline"); };
  await tick();
  assert.equal(callbacks.size,0);
  assert.equal(currentState().live,false);
  paint(180);
  assert.equal(shown()[0].x,5);
  feed(250,[car(12)]);
  assert.equal(shown()[0].x,12);
  assert.equal(callbacks.size,0);
  feed(300,[car(12)]);
  assert.equal(callbacks.size,0);
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )


def test_hidden_maps_cancel_motion_and_reopen_at_the_moment_that_is_seen():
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
for (let ms=200; ms<=5000; ms+=100) feed(ms,[car(8+ms/100)]);
assert.equal(frames.length,previous);
assert.ok(readings.length<4,"readings nobody sees pile up: "+readings.length);
workspace.dataset.view="map";
draw();
assert.equal(shown()[0].x,8+49);
assert.equal(callbacks.size,1);
paint(5100);
assert.equal(shown()[0].x,8+50);
feed(5150,[car(60)]);
workspace.dataset.view="broadcast";
workspace.dataset.fullscreen="true";
draw();
assert.equal(callbacks.size,0);
feed(5200,[car(62)]);
const kept=frames.length;
paint(5300);
assert.equal(frames.length,kept);
delete workspace.dataset.fullscreen;
draw();
assert.equal(shown()[0].x,60);
paint(5400);
assert.equal(shown()[0].x,62);
"""
    )


def test_the_pace_of_the_pictures_does_not_depend_on_the_screen_nor_on_the_polls():
    """Every refresh up to 95 a second, and every other one of faster screens."""
    _run_page_script(
        _CLOCK
        + r"""
for (const [hz,shownHz] of [[60,60],[75,75],[90,90],[120,60],[144,72]]) {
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
  const beats=frames.length-20;  // a reading draws its picture too
  assert.ok(Math.abs(beats-1.9*shownHz)<=4,[hz,beats].join(" "));
  assert.equal(updates.length,20*3);
  assert.equal(shown()[0].x,95);
  // Always where the car was a tenth of a second ago.
  for (const {at,rows} of frames) close(rows[0].x,Math.max(0,Math.min(95,(at-start-100)/20)));
}
"""
    )


def test_a_steady_car_moves_evenly_although_its_readings_arrive_unevenly():
    """The stamp of the capture says when each place was, whatever the network does."""
    _run_page_script(
        _CLOCK
        + r"""
const delays=[0,55,10,70,3,40,68,22,0,61,35,15], per=.05;  // 50 m/s
let sent=0, worst=0;
for (let ms=0; ms<9000; ms+=1000/60) {
  while (sent*100+20+delays[sent%delays.length] <= ms) {
    const at=sent*100;
    feed(at+20+delays[sent%delays.length],[car(at*per)],{session:{at_ms:700000+at}});
    sent++;
  }
  frames=[];
  paint(ms);
  // Once the page knows how late a reading can be, the car is always equally far behind.
  if (ms>2000) {
    const late=ms-shown()[0].x/per;
    if (ms<2020) worst=late;
    assert.ok(Math.abs(late-worst)<4,[ms,late,worst].join(" "));
  }
}
assert.ok(worst>=190 && worst<=200,String(worst));  // 100 between readings, 90 on the way
"""
    )


def test_a_reading_told_twice_is_one_and_pause_rewind_and_long_gaps_are_cuts():
    _run_page_script(
        _CLOCK
        + r"""
const snap=(ms,x,more={})=>feed(ms,[car(x)],{session:{track:"RO1",replay_ms:ms,at_ms:ms,...more}});
snap(0,0); snap(100,10);
paint(150); close(shown()[0].x,5);
snap(160,10,{at_ms:100});  // the same moment again, with newer times and flags
assert.equal(readings.length,2);
assert.equal(readings.at(-1).state,last);
paint(180); close(shown()[0].x,8);
snap(200,20);
paint(250); close(shown()[0].x,15);
snap(405,40.5);  // one late update must not teleport the car
paint(455); assert.ok(shown()[0].x>20 && shown()[0].x<40.5);
// It stops where the game was paused, and goes on from there.
snap(500,50,{paused:true}); paint(705);
assert.equal(shown()[0].x,50);
assert.equal(callbacks.size,0);
snap(800,52); assert.equal(shown()[0].x,52);
snap(900,56); paint(950);
snap(1000,25,{replay_ms:400}); assert.equal(shown()[0].x,25);
assert.equal(callbacks.size,0);
snap(1501,31); assert.equal(shown()[0].x,31);
assert.equal(callbacks.size,0);
"""
    )


def test_the_instruments_go_with_the_map_on_the_same_beat():
    _run_page_script(
        _CLOCK
        + r"""
const matchMedia=()=>({matches:true});  // no map beside them on a phone
workspace={dataset:{view:"driver"}};
const other=(x,extra={})=>car(x,{plid:4,name:"Two",...extra});
const drive=(ms,own,near,rows=[car(0),other(9)])=>feed(ms,rows,{me:{row:0,gear:"3",...own,
  radar:{range_m:30,cars:near}}});
drive(0,{speed_kmh:100,rpm:3000,steer_deg:-20,delta_ms:null},[[2,6,350,1]]);
drive(100,{speed_kmh:110,rpm:3600,steer_deg:20,delta_ms:80,gear:"4"},[[4,2,10,1]]);
paint(150);
const me=dials.at(-1);
assert.deepEqual([me.speed_kmh,me.rpm,me.steer_deg,me.gear],[105,3300,0,"4"]);
assert.equal(me.delta_ms,80);  // there was nothing to come from
assert.deepEqual(me.radar.cars,[[3,4,360,1]]);
assert.equal(last.me.speed_kmh,110);
paint(200);
assert.deepEqual(dials.at(-1),last.me);
assert.equal(callbacks.size,0);
assert.equal(frames.length,0);
// Of another observed car, or of a car that has just come near, there is no way to show.
drive(200,{speed_kmh:200},[[4,2,10,1]]);
drive(300,{speed_kmh:220},[[4,2,10,1],[0,9,0,0]]);
paint(350);
assert.equal(dials.at(-1).speed_kmh,210);
assert.deepEqual(dials.at(-1).radar.cars,[[4,2,10,1],[0,9,0,0]]);
feed(400,[car(0),other(9)],{me:{row:1,speed_kmh:90,radar:{range_m:30,cars:[[-4,-2,0,0]]}}});
assert.equal(seen(last,450),last);
assert.equal(callbacks.size,0);
// Nobody sees them on another tab.
drive(500,{speed_kmh:90},[]); drive(600,{speed_kmh:100},[]);
assert.equal(callbacks.size,1);
workspace.dataset.view="overview";
draw();
assert.equal(callbacks.size,0);
"""
    )
