"""The map of the page on a track without a road of its own: the picture of its environment."""

from tests.test_observer_laps_page import _MAP
from tests.test_observer_map_cache import _CANVAS
from tests.test_observer_server import _run_page_script

# An open configuration as the server describes it: where the picture lies and what
# a map opens on. The canvas of the other tests, without their circuit.
_VENUE = (
    _CANVAS
    + r"""
track = null;
car.pit = false;
const place = {track:"BL1X",venue:"BL",bounds:[0,0,100,100],
  image:{environment:"BL",scale:1,dx_m:50,dy_m:50,flip_y:true}};
const alphas = [];
screen.drawImage = function(image) { this.photos.push(image); alphas.push(this.globalAlpha); };
// The box of the map with its margin of 24: 2.725 pixels a metre fit the venue in.
const fit = 2.725, middle = box.width/2;
"""
)


def test_an_open_configuration_is_drawn_as_its_picture_under_the_cars():
    _run_page_script(
        _VENUE
        + r"""
venue = place;
circuitImage = photo;
drawMap(state);
assert.deepEqual(screen.photos,[photo]);
// The picture is the map: as clear as round a followed car, with no road over it.
assert.deepEqual(alphas,[MAP_STYLE.followPictureOpacity]);
assert.equal(screen.roads,0);
assert.equal(allocations,0);
assert.equal(mapBase,null);
// The map opens on the venue, wherever the cars are in it.
assert.equal(mapHits.marks.length,1);
assert.ok(Math.abs(mapHits.marks[0].x - (middle + (60-50)*fit)) < 1e-9);
assert.ok(Math.abs(mapHits.marks[0].y - (box.height/2 + (50-40)*fit)) < 1e-9);
car.x = 20;
drawMap(state);
assert.equal(screen.photos.length,2);
assert.ok(Math.abs(mapHits.marks[0].x - (middle + (20-50)*fit)) < 1e-9);
// Sector lines belong to a road: none is drawn of a session that says some.
assert.ok(!screen.strokes.includes(MAP_STYLE.split));
// Round a followed car the picture is still there.
followed = {id:driverKey(car)};
drawMap(state);
assert.equal(screen.photos.length,3);
assert.ok(Math.abs(mapHits.marks[0].x - middle) < 1e-9);
"""
    )


def test_a_car_that_leaves_the_venue_stays_on_the_map():
    _run_page_script(
        _VENUE
        + r"""
venue = place;
circuitImage = photo;
car.x = 150;
drawMap(state);
// The view grows to hold it: 150 m across still fit at the same scale.
assert.deepEqual(mapView.bounds,[0,0,150,100]);
assert.ok(Math.abs(mapHits.marks[0].x - (middle + (150-75)*fit)) < 1e-9);
assert.ok(mapHits.marks[0].x < box.width - 24);
// On a circuit a car off the road is not followed like that: only one in the pits is.
venue = null;
track = {bounds:[0,0,100,100],width:10,closed:true,xy:[[20,30],[20,70],[80,70],[80,30]]};
mapView = null;
drawMap(state);
assert.deepEqual(mapView.bounds,[0,0,100,100]);
assert.ok(mapHits.marks[0].x > box.width);
"""
    )


def test_without_its_picture_a_venue_is_the_cars_alone_as_before():
    _run_page_script(
        _VENUE
        + r"""
venue = place;
circuitImage = null;  // the layer is not ticked, or the picture has not come yet
drawMap(state);
assert.deepEqual(screen.photos,[]);
assert.equal(mapHits.marks.length,1);
assert.ok(Math.abs(mapHits.marks[0].x - (middle + (60-50)*fit)) < 1e-9);
// And a track of which nothing is known is still drawn round its cars.
venue = null;
mapView = null;
drawMap(state);
assert.deepEqual(mapView.bounds,[10,-10,110,90]);
assert.deepEqual(screen.photos,[]);
"""
    )


def test_the_layers_of_a_venue_are_its_picture_alone():
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
last = {me:{}};
track = null;
assert.deepEqual(circuitLayers(),{picture:false,edges:false,sectors:false,corners:false,line:null});
venue = {track:"BL1X",venue:"BL",bounds:[0,0,1,1],image:{environment:"BL"}};
assert.deepEqual(circuitLayers(),{picture:true,edges:false,sectors:false,corners:false,line:null});
// A circuit goes before it: the two are never there together, and its layers are its own.
track = {image:{environment:"RO"},corners:[[1,0,0,1,0]],line:[[0,0]]};
assert.deepEqual(circuitLayers(),{picture:true,edges:true,sectors:true,corners:true,line:true});
"""
    )


def test_the_page_takes_a_venue_for_a_track_without_a_road_and_drops_it_with_the_track():
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
const requests = [], draws = [], laps = [];
let pictures = 0;
json = (url, request) => new Promise(resolve => requests.push({url,request,resolve}));
refreshMap = () => draws.push([track?.track ?? null, venue?.track ?? null]);
syncCircuitImage = () => { pictures++; };
lapsMapChanged = reset => laps.push(reset);
currentState = () => ({});
const place = name => ({track:name,venue:name.slice(0,2),bounds:[0,0,100,100],
  image:{environment:name.slice(0,2)}});
(async () => {
  const first = updateTrack("BL1X");
  requests[0].resolve(place("BL1X"));
  await first;
  assert.equal(track,null);
  assert.equal(venue.track,"BL1X");
  assert.deepEqual(draws,[[null,"BL1X"]]);
  // The reset of the track asked once and the venue once more: its picture is fetched.
  assert.equal(pictures,2);
  // The map of the laps starts again too, from the whole of what it shows.
  assert.deepEqual(laps,[true,true]);
  // It is the answer for this track: it is not asked for again.
  await updateTrack("BL1X");
  assert.equal(requests.length,1);
  // The venue of another track is the server that has moved on: asked again in a while.
  const moved = updateTrack("RO1X");
  assert.equal(venue,null);
  requests[1].resolve(place("BL1X"));
  await moved;
  assert.equal(venue,null);
  assert.ok(Number.isFinite(retryTrackAt) && retryTrackAt > 0);
  // Without a picture, without what to open on, or when the server does not call it a
  // venue, there is nothing to draw: as before.
  for (const [name,document] of [["LA1X",{track:"LA1X",venue:"LA",bounds:[0,0,1,1]}],
      ["KY1X",{track:"KY1X",venue:"KY",image:{environment:"KY"}}],["ZZ1X",{}],
      ["AS1X",{track:"AS1X",bounds:[0,0,1,1],image:{environment:"AS"}}]]) {
    const asked = updateTrack(name);
    requests.at(-1).resolve(document);
    await asked;
    assert.equal(venue,null,name);
    assert.equal(track,null,name);
    assert.equal(retryTrackAt,Infinity,name);
  }
  assert.equal(draws.length,1);
  // A circuit with its road takes the place of a venue.
  const open = updateTrack("BL1Y");
  requests.at(-1).resolve(place("BL1Y"));
  await open;
  assert.equal(venue.track,"BL1Y");
  const road = updateTrack("BL1");
  assert.equal(venue,null);
  requests.at(-1).resolve({track:"BL1",xy:[[1,1],[2,2]]});
  await road;
  assert.equal(track.track,"BL1");
  assert.equal(venue,null);
  assert.deepEqual(draws.at(-1),["BL1",null]);
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )


def test_the_laps_of_an_open_configuration_lie_on_the_picture_of_where_it_is_driven():
    _run_page_script(
        _MAP
        + """
track = null;
venue = {track:"SQ1", venue:"SQ", bounds:[-500,-500,500,500],
  image:{environment:"SQ", scale:1, dx_m:50, dy_m:50, flip_y:true}};
const alphas = [];
base.drawImage = function(image) { this.photos.push(image); alphas.push(this.globalAlpha); };
syncCircuitImage = async () => {
  fetched++; circuitImage = mapLayers.picture && (track ?? venue)?.image ? photo : null; lapsMapChanged();
};
(async () => {
  setupLaps();
  await syncLaps(engineer(7));
  paint();
  // The picture lies under the laps, as clear as on the map of the session, with nothing of a road.
  assert.deepEqual(base.photos,[photo]);
  assert.deepEqual(alphas,[MAP_STYLE.followPictureOpacity]);
  assert.equal(base.roads,0);
  assert.ok(!base.strokes.includes(MAP_STYLE.edge) && !base.strokes.includes(MAP_STYLE.sector));
  assert.ok(base.strokes.includes(MAP_STYLE.casing));  // the laps, on their dark rim
  // The map is as large as the lap, which is what is looked at, not as the venue.
  const lap = lapsBounds(lapsShown.lap);
  assert.ok(lap[2]-lap[0] < 120 && Math.abs(lapsView.scale - (300-48)/(lap[2]-lap[0])) < 1e-9);
  // Its layer is offered and the layers of a road are not.
  const disabled = () => ["picture","edges","sectors","line","corners"].map(name => $("laps-layer-"+name).disabled);
  assert.deepEqual(disabled(),[false,true,true,true,false]);
  const drawn = async () => { await null; await null; await null; reset(); alphas.length = 0; paint(); };
  const picture = $("laps-layer-picture");
  picture.checked = false; picture.send("change"); await drawn();
  assert.deepEqual(base.photos,[]);
  picture.checked = true; picture.send("change"); await drawn();
  assert.deepEqual(base.photos,[photo]);
  // The venue of another track is not the place of these laps.
  venue = {...venue, track:"OTHER"};
  lapsMapChanged(); await drawn();
  assert.deepEqual(base.photos,[]);
  assert.deepEqual(disabled(),[true,true,true,true,false]);
  assert.ok(base.strokes.includes(MAP_STYLE.casing));
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )


def test_the_picture_of_a_venue_is_fetched_and_goes_with_it():
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
const row={setAttribute(k,v){this[k]=v;}};
global.document={getElementById:()=>row};
const requested=[];
global.Image=class { async decode(){} };
URL.createObjectURL=()=>"blob:map";
URL.revokeObjectURL=()=>{};
global.fetch=async(path) => {
  assert.equal(path,"circuit.webp");
  const code=(track ?? venue).image.environment;
  requested.push(code);
  return {ok:true,headers:{get:()=>code},blob:()=>({})};
};
async function check(){
  layerMenus.push({prefix:"map",can:()=>({}),changed(){}});
  const sync=setupCircuitImage();
  trackName="BL1X"; track=null; venue={image:{environment:"BL"}};
  await sync();
  assert.ok(circuitImage);
  assert.deepEqual(requested,["BL"]);
  const picture=circuitImage;
  // The circuit beside it is of the same environment: the same picture, not fetched again.
  trackName="BL1"; venue=null; track={image:{environment:"BL"}};
  await sync();
  assert.equal(circuitImage,picture);
  assert.deepEqual(requested,["BL"]);
  // Another venue, another picture; none left behind when there is no venue any more.
  trackName="RO1X"; track=null; venue={image:{environment:"RO"}};
  await sync();
  assert.ok(circuitImage && circuitImage!==picture);
  assert.deepEqual(requested,["BL","RO"]);
  trackName="ZZ1X"; venue=null;
  await sync();
  assert.equal(circuitImage,null);
}
check().catch(error=>{console.error(error);process.exitCode=1;});
"""
    )
