"""Verify the Observer's world-to-screen map without a browser or a running game."""

import json

from lfs_telemetry.app.observer_page import PAGE
from lfs_telemetry.telemetry.map_style import MAP_RGBA, MAP_STYLE
from tests.test_observer_server import _run_page_script


def test_pit_surface_blends_with_the_road_but_the_guide_stays_legible():
    def paint(name, background):
        *rgb, alpha = MAP_RGBA[name]
        assert max(rgb) - min(rgb) <= 12  # Neutral greys, not a coloured route.
        return [
            base + (top - base) * alpha / 255 for top, base in zip(rgb, background, strict=True)
        ]

    def luminance(rgb):
        channels = [v / 255 for v in rgb]
        r, g, b = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in channels]
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    background = bytes.fromhex(str(MAP_STYLE["background"])[1:])
    road = paint("tarmac", background)
    lane = paint("pitLane", background)
    guide = paint("pitGuide", lane)
    assert max(abs(p - r) for p, r in zip(lane, road, strict=True)) <= 10
    assert (luminance(guide) + 0.05) / (luminance(lane) + 0.05) >= 3


def test_studio_style_and_full_width_gates_use_the_edges_not_the_reference_path():
    assert json.dumps(MAP_STYLE) in PAGE
    assert f"background-color: {MAP_STYLE['background']}" in PAGE
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
const outline = {bounds:[0,0,100,100],closed:true,xy:[[20,30],[20,70],[80,40]],
  edges:[[18,30,30,30],[13,70,21,70],[72,40,85,40]]};
assert.equal(roadProfile(outline),null);
global.Path2D = class {
  constructor(){ this.ops=[]; }
  moveTo(x,y){ this.ops.push(["move",x,y]); }
  lineTo(x,y){ this.ops.push(["line",x,y]); }
  closePath(){ this.ops.push(["close"]); }
};
assert.equal(roadProfile({...outline,edges:[]}),null);
const profile=roadProfile(outline);
assert.equal(roadProfile(outline),profile);
assert.deepEqual(profile.road.ops,[
  ["move",18,30],["line",13,70],["line",72,40],["close"],
  ["move",85,40],["line",21,70],["line",30,30],["close"]]);
const strip=roadProfile({...outline,closed:false});
const pit=roadProfile({...outline,pit_paths:[[[1,2],[3,4]],[[6,7],[8,9]]]});
assert.deepEqual(pit.pits.ops,[["move",1,2],["line",3,4],["move",6,7],["line",8,9]]);
assert.equal(profile.pits,null);
assert.equal(strip.road.ops.filter(s=>s[0]=="close").length,1);
assert.deepEqual(strip.road.ops[3],["line",85,40]);
assert.equal(strip.start,undefined);
const sprint=roadProfile({...outline,closed:false,finish_index:1});
assert.equal(sprint.start,sprint.sections.get("20/70"));
const fills=[], strokes=[], lines=[], labels=[];
const g={save(){},restore(){},translate(...pos){this.pos=pos;},scale(...scale){this.k=scale;},
  fill(path,rule){fills.push([path,rule,this.fillStyle]);},
  stroke(){strokes.push([this.strokeStyle,this.lineWidth]);},beginPath(){},fillRect(){},
  moveTo(x,y){lines.push([x,y]);},lineTo(x,y){lines.at(-1).push(x,y);},
  fillText(label){labels.push(label);}};
const X=x=>50+x*2,Y=y=>200-y*2;
paintRoad(g,profile,X,Y,2);
assert.deepEqual(g.pos,[50,200]); assert.deepEqual(g.k,[2,-2]);
assert.deepEqual(fills,[[profile.road,"nonzero",MAP_STYLE.tarmac]]);
drawSplits(g,[[20,70,1,0]],X,Y,12,{width:250,height:200},profile,2);
assert.deepEqual(strokes,[[MAP_STYLE.edge,.5],[MAP_STYLE.finish,3],[MAP_STYLE.sector,2]]);
assert.deepEqual(lines,[[78,140,118,140],[68,60,100,60]]);
assert.deepEqual(labels,[]);
strokes.length=0;
paintRoad(g,pit,X,Y,2);
assert.deepEqual(strokes,[[MAP_STYLE.pitLane,MAP_STYLE.pitWidth],[MAP_STYLE.pitGuide,1],[MAP_STYLE.edge,.5]]);
lines.length=0;
drawSplits(g,[[20,70,1,0]],x=>x,y=>y,8,{width:250,height:200},profile,.1);
assert.deepEqual(lines,[[11,30,37,30],[4,70,30,70]]);
"""
    )


def test_finish_arrow_reverses_with_the_track_and_reserves_space_for_pit_badges():
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
const lines=[], box={width:200,height:200};
const g={beginPath(){lines.length=0;},stroke(){},moveTo(x,y){lines.push([x,y]);},
  lineTo(x,y){lines.at(-1).push(x,y);}};
for(const nx of [1,-1]) {
  const area=drawDirection(g,140,100,nx,0,13,box);
  assert.equal(area.x,162);
  const [x0,y0,x1,y1]=lines[0];
  assert.equal(x0,x1);
  assert.equal(y1-y0,-18*nx);
  const mark={x:180,y:100,r:8,c:{pit:true,heading_rad:0}};
  const [tag]=mapLabels([mark],200,200,area);
  assert.ok(Math.abs(tag.label.x-area.x)>=area.w+9 || Math.abs(tag.label.y-area.y)>=area.h+8);
}
assert.ok(drawDirection(g,190,100,1,0,13,box).x<190);
assert.equal(drawDirection(g,100,100,1,0,300,box),undefined);
"""
    )


def test_studio_image_uses_calibration_and_crops_to_view_in_either_orientation():
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
const image={scale:0.5,dx_m:5,dy_m:-10,flip_y:true};
const box={width:70,height:40}, X=x=>40+2*x,Y=y=>10-2*y;
const g={save(){},restore(){},translate(...t){this.t=t;},scale(...s){this.s=s;},
  drawImage(img,...rect){assert.equal(img,circuitImage);this.rect=rect;}};
assert.equal(paintCircuitImage(g,{image},X,Y,2,box),false);
circuitImage={naturalWidth:200,naturalHeight:100};
assert.ok(paintCircuitImage(g,{image},X,Y,2,box));
assert.deepEqual(g.t,[0,0]);
assert.deepEqual(g.rect,[50,20,70,40,0,0,70,40]);
assert.equal(g.globalAlpha,MAP_STYLE.pictureOpacity);
assert.ok(paintCircuitImage(g,{image},X,Y,2,box,true));
assert.equal(g.globalAlpha,MAP_STYLE.followPictureOpacity);
assert.ok(g.globalAlpha>MAP_STYLE.pictureOpacity);
image.flip_y=false;
assert.ok(paintCircuitImage(g,{image},X,Y,2,box));
assert.deepEqual(g.t,[0,40]); assert.deepEqual(g.s,[1,-1]);
assert.deepEqual(g.rect,[50,40,70,40,0,0,70,40]);
image.dx_m=1000;
assert.equal(paintCircuitImage(g,{image},X,Y,2,box),false);
"""
    )


def test_picture_download_is_reused_and_cannot_reappear_after_a_track_change():
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
const button={setAttribute(k,v){this[k]=v;}};
global.document={getElementById:()=>button};
let requested=[],released=0,resolve,hold=false;
global.Image=class { async decode(){} };
URL.createObjectURL=()=>"blob:map";
URL.revokeObjectURL=()=>released++;
global.fetch=async(path,{signal})=>{
  assert.equal(path,"circuit.webp");
  requested.push(signal);
  const code=track.image.environment;
  if(hold) await new Promise(r=>resolve=r);
  return {ok:code!=="SO",headers:{get:()=>code},blob:()=>({})};
};
async function check(){
  const sync=setupCircuitImage();
  await sync(); assert.ok(button.hidden); assert.equal(requested.length,0);
  trackName="BL1"; track={image:{environment:"BL"}};
  await sync(); assert.ok(circuitImage); assert.equal(released,1);
  const original=circuitImage;
  button.onclick(); assert.equal(circuitImage,null);
  button.onclick(); assert.equal(circuitImage,original);
  trackName="BL2R"; track=null; await sync(); assert.equal(circuitImage,null);
  track={image:{environment:"BL"}}; await sync();
  assert.equal(circuitImage,original); assert.equal(requested.length,1);
  hold=true; trackName="RO1"; track={image:{environment:"RO"}};
  const loading=sync(); assert.equal(button["aria-busy"],"true");
  trackName="LA1"; track={}; await sync();
  assert.ok(requested.at(-1).aborted && button.hidden);
  resolve(); await loading; assert.equal(circuitImage,null);
  hold=false; trackName="SO2"; track={image:{environment:"SO"}};
  await sync(); assert.equal(button.title,"map_photo_retry");
  trackName="AS1"; track={image:{environment:"AS"}};
  await sync(); assert.ok(circuitImage && circuitImage!==original);
  assert.equal(button["aria-pressed"],"true");
  trackName=track=null; await sync(); assert.equal(circuitImage,null);
}
check().catch(error=>{console.error(error);process.exitCode=1;});
"""
    )


def test_the_theoretical_line_is_dashed_over_the_road_and_only_when_chosen():
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
global.Path2D = class {
  constructor(){ this.ops=[]; }
  moveTo(x,y){ this.ops.push(["move",x,y]); }
  lineTo(x,y){ this.ops.push(["line",x,y]); }
  closePath(){ this.ops.push(["close"]); }
};
const outline={closed:true,xy:[[20,30],[20,70],[80,40]],edges:[[18,30,30,30],[13,70,21,70],[72,40,85,40]]};
assert.equal(roadProfile(outline).line,null);
const profile=roadProfile({...outline,line:[[24,30],[17,70],[78,40],[24,30]]});
assert.deepEqual(profile.line.ops,[["move",24,30],["line",17,70],["line",78,40],["line",24,30]]);
const strokes=[];
const g={save(){},restore(){},translate(){},scale(){},fill(){},setLineDash(d){this.dash=d;},
  stroke(path){strokes.push([path,this.strokeStyle,this.lineWidth,this.dash]);}};
paintRoad(g,profile,x=>x,y=>y,2);
assert.deepEqual(strokes.map(s=>s[0]),[profile.road]);
mapLine=true;
paintRoad(g,profile,x=>x,y=>y,2);
// The last thing on the road, as wide on the screen at any zoom.
const width=MAP_STYLE.lineWidth/2;
assert.deepEqual(strokes.at(-1),[profile.line,MAP_STYLE.line,width,[4*width,2*width]]);
paintRoad(g,roadProfile({...outline}),x=>x,y=>y,2);
assert.equal(strokes.length,4);
"""
    )


def test_the_engineer_turns_the_theoretical_line_on_and_the_browser_remembers_it():
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
const button={setAttribute(k,v){this[k]=v;}}, legend={dataset:{}}, saved={};
global.document={getElementById:id=>({"map-line":button,legend})[id]};
global.localStorage={getItem:k=>saved[k]??null,setItem(k,v){saved[k]=v;}};
const engineer={me:{row:0},rows:[{plid:1}],session:{mode:"race"},live:true};
const spectator={...engineer,me:null};
let drawn=0;
refreshMap=state=>{ syncMapLine(state); drawLegend(state); ++drawn; };
currentState=()=>last;
last=engineer;

syncMapLine=setupMapLine();
assert.deepEqual([button.title,button["aria-label"]],["map_line_hint","map_line"]);
refreshMap(engineer);
assert.ok(button.hidden && !mapLine);              // No outline yet.
track={line:[[0,0],[1,1]]};
refreshMap(spectator);
assert.ok(button.hidden && !mapLine);              // It is for the engineer.
refreshMap(engineer);
assert.ok(!button.hidden && !mapLine);             // Off until asked for.
assert.equal(button["aria-pressed"],"false");
assert.doesNotMatch(legend.innerHTML,/map_line/);
drawn=0; button.onclick();
assert.ok(mapLine && drawn===1);
assert.equal(button["aria-pressed"],"true");
assert.match(legend.innerHTML,/class="dot line"[^>]*><\/i>map_line/);
refreshMap(spectator); assert.ok(!mapLine && button.hidden);
track={}; refreshMap(engineer); assert.ok(!mapLine && button.hidden);  // An open area.

// Another visit of the same browser.
track={line:[[0,0],[1,1]]};
syncMapLine=setupMapLine(); refreshMap(engineer); assert.ok(mapLine);
button.onclick(); assert.ok(!mapLine);
syncMapLine=setupMapLine(); refreshMap(engineer); assert.ok(!mapLine);

// A private window may refuse to remember. The switch works all the same.
global.localStorage={getItem(){throw Error("denied");},setItem(){throw Error("denied");}};
syncMapLine=setupMapLine(); refreshMap(engineer); assert.ok(!mapLine);
button.onclick(); assert.ok(mapLine);
"""
    )


def test_the_cached_map_is_drawn_again_when_the_line_comes_or_goes():
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
let painted=0;
paintMapBase=()=>{ ++painted; };
const g={setTransform(){},clearRect(){}};
global.document={createElement:()=>({getContext:()=>g})};
track={};
const canvas={width:400,height:300}, box={width:400,height:300};
const base=()=>fixedMapBase(canvas,null,null,null,1,box,1,0,0);
const surface=base(); assert.equal(painted,1);
assert.equal(base(),surface); assert.equal(painted,1);
mapLine=true; assert.equal(base(),surface); assert.equal(painted,2);
base(); assert.equal(painted,2);
mapLine=false; base(); assert.equal(painted,3);
"""
    )
