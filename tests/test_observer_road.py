"""Verify the Observer's world-to-screen map without a browser or a running game."""

import json

from lfs_telemetry.app.observer_page import PAGE
from lfs_telemetry.telemetry.map_style import MAP_STYLE
from tests.test_observer_server import _run_page_script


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
assert.equal(strip.road.ops.filter(s=>s[0]=="close").length,1);
assert.deepEqual(strip.road.ops[3],["line",85,40]);
const fills=[], strokes=[], lines=[], labels=[];
const g={save(){},restore(){},translate(...pos){this.pos=pos;},scale(...scale){this.k=scale;},
  fill(path,rule){fills.push([path,rule,this.fillStyle]);},
  stroke(){strokes.push([this.strokeStyle,this.lineWidth]);},beginPath(){},fillRect(){},
  moveTo(x,y){lines.push([x,y]);},lineTo(x,y){lines.at(-1).push(x,y);},
  fillText(label){labels.push(label);}};
const X=x=>50+x*2,Y=y=>200-y*2;
paintRoad(g,profile,X,Y,2);
assert.deepEqual(g.pos,[50,200]); assert.deepEqual(g.k,[2,-2]);
assert.deepEqual(fills,[[profile.road,"evenodd",MAP_STYLE.tarmac]]);
drawSplits(g,[[20,70,1,0]],X,Y,12,{width:250,height:200},profile,2);
assert.deepEqual(strokes,[[MAP_STYLE.edge,.5],[MAP_STYLE.finish,3],[MAP_STYLE.sector,2]]);
assert.deepEqual(lines,[[78,140,118,140],[68,60,100,60]]);
assert.deepEqual(labels,[]);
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
