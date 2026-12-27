"""Exercise the browser's static map layer without connecting to a server."""

from tests.test_observer_server import _run_page_script


def test_switching_tracks_does_not_wait_for_or_reuse_an_old_outline():
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
const requests = [], draws = [];
process.on("beforeExit",() => assert.deepEqual(draws,["BL1"]));
json = (url, request) => new Promise(resolve => requests.push({url,request,resolve}));
refreshMap = () => draws.push(track.track);
currentState = () => ({});
(async () => {
  const first = updateTrack("BL1");
  await updateTrack("BL1");
  assert.equal(requests.length,1);
  const next = updateTrack("SO1");
  assert.equal(requests.length,2);
  assert.ok(requests[0].request.signal.aborted);
  const current = updateTrack("BL1");
  assert.equal(requests.length,3);
  assert.ok(requests[1].request.signal.aborted);
  // A stale empty reply must not disable the new request for the same circuit.
  requests[0].resolve({});
  requests[1].resolve({track:"SO1",xy:[[1,1]]});
  await Promise.all([first,next]);
  assert.equal(retryTrackAt,0);
  assert.deepEqual(draws,[]);
  await updateTrack("BL1");
  assert.equal(requests.length,3);
  requests[2].resolve({track:"BL1",xy:[[2,2]]});
  await current;
  assert.deepEqual(draws,["BL1"]);
  await updateTrack("BL1");
  assert.equal(requests.length,3);
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )


_CANVAS = r"""
const assert = require("node:assert/strict");
global.window = {devicePixelRatio:1.25};
global.Path2D = class { moveTo(){} lineTo(){} closePath(){} };
const box = {width:480.25,height:320.5};
const car = {plid:2,x:60,y:40,heading_rad:0,pit:true};
const state = {session:{mode:"race",split_lines:[[80,70,1,0]]},rows:[car]};
track = {
  bounds:[0,0,100,100],width:10,closed:true,
  xy:[[20,30],[20,70],[80,70],[80,30]],
  edges:[[18,30,30,30],[13,70,21,70],[72,70,85,70],[76,30,86,30]],
  image:{scale:1,dx_m:50,dy_m:50,flip_y:true}
};
const photo = {naturalWidth:200,naturalHeight:100};
function context() {
  return {
    photos:[], copies:[], roads:0, clears:0, strokes:[], texts:[], cars:0,
    setTransform(...args){ this.matrix=args; },
    clearRect(){ this.clears++; },
    save(){}, restore(){}, translate(){}, scale(){}, rotate(){},
    beginPath(){}, closePath(){}, moveTo(){}, lineTo(){}, arc(){},
    fill(path){ if(path) this.roads++; else this.cars++; },
    fillRect(){}, fillText(text){ this.texts.push(text); },
    stroke(){ this.strokes.push(this.strokeStyle); },
    drawImage(image,...args){
      if(image===surface) this.copies.push([this.matrix,args]);
      else this.photos.push(image);
    }
  };
}
const screen = context(), base = context();
const canvas = {getContext:()=>screen,getBoundingClientRect:()=>box};
const surface = {getContext:()=>base};
let allocations = 0;
const element = {dataset:{},classList:{toggle(){}}};
global.document = {
  getElementById:id=>id==="track-map" ? canvas : element,
  createElement(tag){ assert.equal(tag,"canvas"); allocations++; return surface; }
};
"""


def test_fixed_map_reuses_photo_and_tarmac_but_repaints_gates_labels_and_cars():
    _run_page_script(
        _CANVAS
        + r"""
circuitImage = photo;
drawMap(state);
const x = mapHits.marks[0].x;
car.x = 72;
state.session.split_lines = [];
drawMap(state);
assert.ok(mapHits.marks[0].x > x);
assert.equal(allocations,1);
assert.deepEqual([surface.width,surface.height],[600,401]);
assert.deepEqual(base.matrix,[1.25,0,0,1.25,0,0]);
assert.equal(base.roads,1);
assert.deepEqual(base.photos,[photo]);
assert.deepEqual(base.strokes,[MAP_STYLE.edge,MAP_STYLE.background,MAP_STYLE.finish]);
assert.deepEqual(base.texts,[]);
assert.equal(screen.cars,2);
assert.equal(screen.texts.filter(t=>t==="P").length,2);
assert.deepEqual(screen.texts,["P","P"]);
assert.equal(screen.strokes.filter(v=>v===MAP_STYLE.sector).length,1);
assert.equal(screen.strokes.filter(v=>v===MAP_STYLE.finish).length,2);
assert.deepEqual(screen.copies,Array(2).fill([[1,0,0,1,0,0],[0,0]]));
assert.deepEqual(screen.matrix,base.matrix);
"""
    )


def test_the_gates_of_the_sectors_are_drawn_only_while_their_layer_is_ticked():
    _run_page_script(
        _CANVAS
        + r"""
const gates = () => screen.strokes.filter(v => v===MAP_STYLE.sector || v===MAP_STYLE.finish);
drawMap(state);
// The finish line and the line of the one split of this circuit.
assert.deepEqual(gates(),[MAP_STYLE.finish,MAP_STYLE.sector]);
mapLayers.sectors = false;
screen.strokes.length = 0;
drawMap(state);
assert.deepEqual(gates(),[]);
// The cars are drawn all the same.
assert.equal(screen.cars,2);
"""
    )


def test_track_image_pit_extent_and_pixel_geometry_invalidate_one_reusable_canvas():
    _run_page_script(
        _CANVAS
        + r"""
function expectPaints(count) {
  drawMap(state);
  drawMap(state);
  assert.equal(base.roads,count);
  assert.equal(base.clears,count);
  assert.equal(allocations,1);
}
expectPaints(1);
circuitImage = photo;
expectPaints(2);
circuitImage = null;
expectPaints(3);
circuitImage = {...photo};
expectPaints(4);
assert.deepEqual(base.photos,[photo,circuitImage]);
track = {...track};
expectPaints(5);
car.x = -20;
expectPaints(6);
car.pit = false;
expectPaints(7);
box.width += .01; // CSS change without changing the rounded bitmap width
expectPaints(8);
box.height = 400;
expectPaints(9);
window.devicePixelRatio = 2;
expectPaints(10);
assert.deepEqual([surface.width,surface.height],[961,800]);
assert.deepEqual(base.matrix,[2,0,0,2,0,0]);
"""
    )


def test_follow_large_and_unsupported_canvases_draw_directly_and_simple_outlines_cache():
    _run_page_script(
        _CANVAS
        + r"""
circuitImage = photo;
followed = {id:car.plid};
drawMap(state);
car.x += 1;
drawMap(state);
assert.equal(mapHits.marks[0].x,box.width/2);
assert.equal(screen.roads,2);
assert.deepEqual(screen.photos,[photo,photo]);
assert.equal(allocations,0);
followed = null;
box.width = box.height = 2000;
drawMap(state);
assert.equal(allocations,0);
box.width = 480;
box.height = 320;
const create = document.createElement;
delete document.createElement;
drawMap(state);
document.createElement = () => ({getContext:()=>null});
drawMap(state);
assert.equal(screen.roads,5);
assert.equal(screen.copies.length,0);
document.createElement = create;
track = {...track,edges:null};
drawMap(state);
drawMap(state);
assert.equal(allocations,1);
assert.equal(screen.copies.length,2);
assert.deepEqual(base.photos,[]);
assert.deepEqual(base.strokes,[MAP_STYLE.edge,MAP_STYLE.background,MAP_STYLE.tarmac,
  MAP_STYLE.finish,MAP_STYLE.background,MAP_STYLE.finish]);
track = null;
drawMap(state);
assert.equal(screen.copies.length,2);
"""
    )
