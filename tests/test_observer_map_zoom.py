"""Drive Observer's canvas gestures with real map projection and simulated input."""

from tests.test_observer_map_cache import _CANVAS
from tests.test_observer_selection import _MAP_INPUT
from tests.test_observer_server import _run_page_script

_ZOOM = (
    _MAP_INPUT
    + r"""
const scheduled = [];
let time = 1000;
function requestAnimationFrame(fn) { scheduled.push(fn); return scheduled.length; }
function paint(wait=40) {
  assert.equal(scheduled.length,1);
  scheduled.shift()(time+=wait);
}
setupMapZoom();
refreshMap(last);
const plus = $("map-zoom-in"), minus = $("map-zoom-out"), reset = $("map-zoom-reset");
const close = (x,y) => assert.ok(Math.abs(x-y)<1e-7,x+" vs "+y);
const atCar = id => at(...xy(id));
"""
)


def test_zoom_buttons_keep_the_driver_centred_and_share_the_beat_of_the_page():
    _run_page_script(
        _ZOOM
        + r"""
assert.ok(minus.disabled && reset.disabled && !plus.disabled);
assert.equal(plus["aria-label"],"map_zoom_in");
assert.equal(minus.title,"map_zoom_out");
assert.equal(reset.title,"map_zoom_reset");
selectTarget(3);
const centre = xy(3), size = marks.get(3).r;
const distance = () => xy(8)[0] - xy(3)[0];
const spacing = distance();
assert.ok(!minus.disabled && reset.disabled);
plus.click(); plus.click();
assert.equal(distance(),spacing);
paint();
assert.equal(scheduled.length,0);
const closer = distance();
plus.click();
paint(8);  // Too early for the next picture on a fast screen.
assert.equal(distance(),closer);
paint(8);
assert.equal(scheduled.length,0);
assert.ok(distance()>closer);
assert.deepEqual(xy(3),centre);
assert.equal(marks.get(3).r,size);
assert.ok(distance()>spacing && !reset.disabled);
activate(atCar(8));
assert.equal(inspected.id,8);
assert.equal(followed.id,3);
reset.click(); paint();
assert.equal(distance(),spacing);
minus.click(); paint();
assert.ok(distance()<spacing);
assert.deepEqual(xy(3),centre);
assert.equal(followed.id,3);
selectTarget(null);
assert.ok(minus.disabled && reset.disabled);
assert.deepEqual(xy(3),[84,124]);
assert.equal(inspected.id,8);
"""
    )


def test_wheel_and_drag_use_css_pixels_without_selecting_or_changing_the_camera():
    _run_page_script(
        _ZOOM
        + r"""
a.y = 70;
drawMap(last);
const [x,y] = xy(3);
let stopped = 0;
const wheel = {...at(x,y),deltaY:-120,preventDefault(){stopped++;}};
handlers.wheel({...wheel,ctrlKey:true});
assert.equal(stopped,0);
handlers.wheel(wheel);
handlers.wheel(wheel);
paint();
assert.equal(stopped,2);
close(xy(3)[0],x);
close(xy(3)[1],y);
assert.ok(xy(8)[0]-x>6);
const pressedAt = atCar(3);
handlers.pointerdown(pressedAt);
handlers.pointermove(at(x+25,y-14));
assert.equal(canvas.style.cursor,"grabbing");
handlers.pointerup();
handlers.click(pressedAt);  // A drag is not a click, even if it ends near its start.
paint();
assert.equal(inspected,null);
assert.equal(followed,null);
close(xy(3)[0],x+25);
close(xy(3)[1],y-14);
activate(atCar(3));
assert.equal(inspected.id,3);
reset.click(); paint();
assert.deepEqual(xy(3),[x,y]);
"""
    )


def test_two_finger_pinch_also_pans_and_leaves_one_finger_for_page_scrolling():
    _run_page_script(
        _ZOOM
        + r"""
const [x,y] = xy(3);
let prevented = 0;
function touch(...coordinates) {
  const touches = coordinates.map(([x,y])=>at(x,y,"touch"));
  return {touches,targetTouches:touches,cancelable:true,preventDefault(){prevented++;}};
}
handlers.touchstart(touch([x,y]));
handlers.touchmove(touch([x,y-50]));
handlers.touchend();
assert.equal(prevented,0);
assert.equal(scheduled.length,0);
handlers.pointerdown(at(x,y,"touch"));
handlers.touchstart(touch([x-30,y],[x+30,y]));
handlers.touchmove(touch([x-42,y+8],[x+78,y+8]));
handlers.touchend();
handlers.click(at(x,y,"touch"));
paint();
assert.equal(prevented,1);
assert.equal(inspected,null);
close(xy(3)[0],x+18);
close(xy(3)[1],y+8);
close(xy(8)[0]-xy(3)[0],12);
assert.equal(marks.has(9),false);  // Offscreen markers must not claim touches or labels.
"""
    )


def test_only_a_double_click_on_empty_track_restores_the_follow_framing():
    _run_page_script(
        _ZOOM
        + r"""
selectTarget(3);
const original = xy(8);
plus.click(); paint();
const enlarged = xy(8);
const empty = at(55,40);
activate({...atCar(8),detail:1});
assert.equal(inspected.id,8);
activate({...atCar(8),detail:2});  // Two clicks on a car: the second one lets go.
assert.equal(inspected,null);
assert.deepEqual(xy(8),enlarged);
activate({...atCar(8),detail:1});
activate({...empty,detail:2});
assert.equal(scheduled.length,0);
activate({...empty,detail:1});
activate({...empty,detail:2});
paint();
assert.deepEqual(xy(8),original);
assert.equal(followed.id,3);
assert.equal(inspected.id,8);
"""
    )


def test_zoom_survives_hidden_canvas_and_resets_on_new_session():
    _run_page_script(
        _ZOOM
        + r"""
plus.click(); paint();
const point = xy(9);
assert.notDeepEqual(point,[324,124]);
box.width=0;
refreshMap(last);
assert.equal(mapHits,null);
box.width=448;
refreshMap(last);
assert.deepEqual(xy(9),point);
drawMap({...last,rows:[...last.rows,{...far,x:230,pit:true,plid:4}]});
assert.deepEqual(xy(9),point);  // Pit traffic cannot move a manual close-up.
drawMap({...last,session:{...session,epoch:2}});
assert.ok(minus.disabled && reset.disabled);
assert.deepEqual(xy(9),[324,124]);
resetTrack();
assert.ok(plus.disabled);
"""
    )


def test_panning_or_zooming_rebuilds_only_the_existing_cached_track_bitmap():
    _run_page_script(
        _CANVAS
        + r"""
const requestAnimationFrame = () => 1;
last = state;
lastSeen = Date.now();
box.left = box.top = 0;
circuitImage = photo;
drawMap(state);
const old = mapHits.marks[0];
changeMapView(2);
drawMap(state);
assert.equal(base.roads,2);
const zoomed = mapHits.marks[0];
assert.equal(zoomed.r,old.r);
assert.ok(zoomed.x > old.x);
changeMapView(1,{clientX:42,clientY:20},{clientX:30,clientY:20});
drawMap(state);
assert.equal(mapHits.marks[0].x,zoomed.x+12);
assert.equal(base.roads,3);
assert.equal(allocations,1);
assert.deepEqual(base.photos,[photo,photo,photo]);
// Each gesture waits for the next beat instead of drawing by itself.
assert.equal(screen.texts.filter(t=>t==="P").length,3);
assert.equal(screen.strokes.filter(v=>v===MAP_STYLE.sector).length,3);
"""
    )
