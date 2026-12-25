"""The cars around the observed one: the dial of the radar and the list along the track.

Both draw the models of the overlay. Neither follows a map selection.
"""

from __future__ import annotations

import json

from ..telemetry.radar import CAR_LENGTH_M, CAR_RADIUS_M, CAR_WIDTH_M
from ..telemetry.track_traffic import PER_SIDE

RADAR_PANEL = r"""
        <div id="engineer-radar" class="block" hidden>
          <h3><span id="h-radar"></span><span id="radar-range"></span></h3>
          <canvas id="radar-dial" width="440" height="420" role="img"
                  aria-labelledby="h-radar radar-range"></canvas>
        </div>
        <div id="engineer-traffic" class="block">
          <h3><span id="h-traffic"></span><span id="traffic-note"></span></h3>
          <ol id="traffic-rows" aria-labelledby="h-traffic"></ol>
        </div>
"""

RADAR_STYLE = r"""
  #engineer-radar { grid-area:radar; display:flex; flex-direction:column; gap:5px; }
  #me :is(#h-radar,#h-traffic) { font:inherit; color:inherit; text-transform:inherit; letter-spacing:inherit; }
  #me #radar-range { font:650 14px/1.1 var(--figures); color:var(--text); white-space:nowrap; }
  /* The white gap labels and side warnings extend beyond the circular dial. */
  #radar-dial { display:block; margin:auto; width:min(100%,250px); height:auto;
    background:#0b1119; border-radius:4px; }
  /* The observed car keeps the middle row, with the nearest of each side next to it. */
  #engineer-traffic { grid-area:traffic; }
  #traffic-rows { display:grid; grid-template-rows:repeat(__TRAFFIC_ROWS__,minmax(21px,1fr));
    height:calc(100% - 23px); max-height:252px; margin:6px 0 0; padding:0; list-style:none;
    font:600 14px/1.3 var(--font); }
  #traffic-rows li { display:grid; align-items:baseline; align-content:center; padding:0 7px;
    column-gap:4px; border-radius:4px;
    grid-template-columns:2.7em 1em minmax(0,1fr) auto; white-space:nowrap; }
  #traffic-rows b { font:650 1.05em/1.2 var(--figures); font-variant-numeric:tabular-nums; text-align:right; }
  #traffic-rows small { font-size:.8em; color:var(--dim); }
  #traffic-rows .place { font:600 .95em/1.2 var(--figures); color:var(--dim); }
  #traffic-rows .own { grid-row:__TRAFFIC_OWN__; color:var(--me); box-shadow:inset 3px 0 var(--me);
    background:color-mix(in srgb,var(--me) 16%,transparent); }
  #traffic-rows .own .place { color:inherit; }
  #traffic-rows .note { grid-row:1/__TRAFFIC_OWN__; grid-template-columns:1fr; white-space:normal;
    text-align:center; color:var(--dim); font-size:13px; }
  #car-details.radar-on { grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);
    grid-template-areas:"driver driver" "wheels radar" "traffic inputs" "traffic fuel" "times times"
      "tracked tracked"; }
  @container (min-width: 660px) {
    #car-details.radar-on { grid-template-columns:minmax(0,1.07fr) minmax(0,.9fr) minmax(0,1.14fr);
      grid-template-areas:"driver driver driver" "wheels radar inputs" "wheels radar fuel"
        "traffic times times" "tracked tracked tracked"; }
  }
  @container (min-width: 900px) {
    #car-details.radar-on {
      grid-template-columns:minmax(0,1.03fr) minmax(0,.86fr) minmax(0,1.18fr) minmax(0,1.03fr);
      grid-template-areas:"driver driver driver driver" "wheels radar inputs traffic"
        "wheels radar fuel traffic" "times times times times" "tracked tracked tracked tracked"; }
    .radar-on .control-level { font-size:clamp(11px,1.22cqw,14px); }
    .radar-on .control-level b { font-size:clamp(14px,1.6cqw,18px); }
    .radar-on #steer-wheel { width:clamp(48px,5.8cqw,68px); }
  }
  @container (min-width: 660px) and (max-width: 770px) {
    .radar-on .control-level { font-size:11px; }
    .radar-on .control-level b { font-size:13px; }
  }
  @container (max-width: 499px) {
    #car-details.radar-on { grid-template-columns:minmax(0,1fr) minmax(0,1.12fr);
      grid-template-areas:"driver driver" "inputs radar" "wheels wheels" "traffic traffic"
        "fuel fuel" "times times" "tracked tracked"; }
    /* Beside the dial there is room for the pedals and, below them, the wheel.
       Their order and colours say which is which. The names stay for a reader. */
    .radar-on #driver-inputs { grid-template:auto 1fr auto / 1fr 0 1fr 0 1fr; }
    .radar-on .control-level span { position:absolute; width:1px; height:1px;
      overflow:hidden; clip-path:inset(50%); }
    .radar-on #input-steer { grid-area:3/1/4/-1; grid-template:auto / auto auto;
      justify-content:center; align-items:center; gap:9px; }
    .radar-on #steer-wheel { grid-area:1/1; width:42px; }
  }
  @container (max-width: 265px) {
    #car-details.radar-on { grid-template-columns:minmax(0,1fr);
      grid-template-areas:"driver" "inputs" "radar" "wheels" "traffic" "fuel" "times" "tracked"; }
  }
""".replace("__TRAFFIC_ROWS__", str(2 * PER_SIDE + 1)).replace("__TRAFFIC_OWN__", str(PER_SIDE + 1))

RADAR_JS = r"""
// The dial uses the 220 px reference frame and the letters of the desktop overlay.
// Right-positive x, forward-positive y and counterclockwise headings.
const radarCarSize = __RADAR_CAR_SIZE__;
const radarColours = ["#ff5050","#ffdc3c","#e6e6e6","#8c8c8c"];
let previousRadar = "";
function drawRadar(sample) {
  const available = !!sample && sample.range_m > 0;
  if (!available && !previousRadar) return;
  const stamp = available ? JSON.stringify(sample) : "";
  if (stamp === previousRadar) return;
  const panel = $("engineer-radar"), canvas = $("radar-dial");
  if (!available) {
    updateHidden(panel,true);
    $("car-details").classList.toggle("radar-on",false);
    previousRadar = "";
    return;
  }
  const g = canvas.getContext("2d");
  if (!g) return;
  const {range_m:reach,bands_m:bands,cars,sides} = sample;
  const [carWidth,carLength,carRadius] = radarCarSize;
  const scale = Math.min(88/(reach+carRadius),80.5/reach);
  const width = Math.max(6,carWidth*scale), length = Math.max(13,carLength*scale);
  const ink = "#121216", paper = "#f0f0f6";
  const proximity = d => radarColours[d<=bands[0] ? 0 : d<=bands[1] ? 1 : d<=bands[2] ? 2 : 3];
  g.setTransform(2,0,0,2,220,210);
  g.clearRect(-110,-105,220,210);
  function circle(r,colour) {
    g.beginPath(); g.arc(0,0,r,0,2*Math.PI);
    g.strokeStyle=colour; g.stroke();
  }
  g.lineWidth=1;
  circle(90,"#686a76");
  g.fillStyle="#10171e"; g.fill();
  g.setLineDash([4,4]);
  g.beginPath(); g.moveTo(-90,0); g.lineTo(90,0); g.moveTo(0,-90); g.lineTo(0,90);
  g.strokeStyle="rgba(255,255,255,.19)"; g.stroke();
  g.setLineDash([]);
  for (let i=2;i>=0;i--) {
    if (bands[i]<=reach && bands[i]*scale>1) circle(bands[i]*scale,radarColours[i]+"5c");
  }
  g.save();
  for (let i=0;i<12;i++) {
    g.fillStyle=i%3 ? "#686a76" : "#aaacb8";
    g.fillRect(i%3 ? -.5 : -1,-90,i%3 ? 1 : 2,i%3 ? 3 : 6);
    g.rotate(Math.PI/6);
  }
  g.restore();
  function car(x,y,angle,fill,outline,own) {
    const w=width/2, h=length/2;
    g.save(); g.translate(x*scale,-y*scale); g.rotate(-angle*Math.PI/180);
    g.beginPath(); g.moveTo(-w,h*.8); g.lineTo(-w,-h*.45);
    g.quadraticCurveTo(-w*.92,-h,-w*.56,-h); g.lineTo(w*.56,-h);
    g.quadraticCurveTo(w*.92,-h,w,-h*.45); g.lineTo(w,h*.8);
    g.quadraticCurveTo(w,h,w*.68,h); g.lineTo(-w*.68,h);
    g.quadraticCurveTo(-w,h,-w,h*.8); g.closePath();
    if (outline) { g.strokeStyle=paper; g.lineWidth=3.2; g.stroke(); }
    g.fillStyle=fill; g.fill(); g.strokeStyle=ink; g.lineWidth=1.2; g.stroke();
    g.fillStyle=ink; g.beginPath();
    if (own) {
      g.moveTo(0,-h*.65); g.lineTo(w*.73,h*.18); g.lineTo(0,-h*.05); g.lineTo(-w*.73,h*.18);
    } else {
      g.moveTo(-w*.75,-h*.23); g.lineTo(-w*.57,-h*.55); g.lineTo(w*.57,-h*.55); g.lineTo(w*.75,-h*.23);
    }
    g.fill(); g.fillRect(-w*.64,h*.42,width*.64,length*.09);
    g.restore();
  }
  for (const [x,y,d,outline,h] of cars) car(x,y,h,proximity(d),outline,false);
  car(0,0,0,"#82d8ff",false,true);
  const bar=Math.max(90*.58,length*1.35), travel=90-bar/2;
  for (const [i,[level,y]] of sides.entries()) {
    if (!level) continue;
    const x=i ? 99.5 : -99.5, centre=-Math.max(-travel,Math.min(travel,y*scale));
    g.strokeStyle=level===2 ? radarColours[0] : radarColours[1];
    g.lineWidth=10; g.lineCap="round";
    g.beginPath(); g.moveTo(x,centre-bar/2+5);
    if (level===1) { g.lineTo(x,centre-9); g.moveTo(x,centre+9); }
    g.lineTo(x,centre+bar/2-5); g.stroke();
  }
  g.lineCap="butt";
  for (const [gap,sign] of [[sample.ahead_m,-1],[sample.behind_m,1]]) {
    if (!(gap>0)) continue;
    const label=gap>=999.5 ? decimal((gap/1000).toFixed(1))+" km" : gap+" m";
    g.font='bold 13px "Race Engineer Display", Oxanium, "Segoe UI", sans-serif';
    g.textAlign="right"; g.textBaseline="middle";
    const x=99-Math.min(51,g.measureText(label).width), y=sign*96;
    g.fillStyle=paper; g.fillText(label,108,y,51);
    g.fillStyle=proximity(gap); g.beginPath();
    g.moveTo(x,y+sign*4.5); g.lineTo(x-4,y-sign*2.7); g.lineTo(x+4,y-sign*2.7); g.fill();
  }
  updateText($("radar-range"),Math.round(reach)+" m");
  updateHidden(panel,false);
  $("car-details").classList.toggle("radar-on",true);
  previousRadar=stamp;
}

const TRAFFIC_SIDE = __PER_SIDE__;
function trafficRow(state, [index,metres] = [], side = "") {
  const car = state.rows[index];
  if (!car) return '<li aria-hidden="true"></li>';
  const distance = side ? `<b>${Math.abs(metres)}</b><small>m</small>` : "<b></b><small></small>";
  const place = state.session.mode === "race" && car.pos ? "P"+car.pos : "";
  return `<li${side ? ` title="${esc(say(side))}"` : ' class="own"'}>${distance}`
    + `<span class="tracked-name">${paintedName(car) || esc(car.name)}</span>`
    + `<span class="place">${esc(place)}</span></li>`;
}
// Metres are live: without a signal the list is empty, like the dial.
function drawTraffic(state) {
  const traffic = state?.live && state.me?.traffic;
  if (!traffic) {
    updateText($("traffic-note"),"");
    updateMarkup($("traffic-rows"),"");
    return;
  }
  const {ahead,behind,note} = traffic, cars = ahead.length+behind.length;
  const text = note ? say("traffic_"+note) : "", own = trafficRow(state,[state.me.row]);
  const side = (near,key) => Array.from({length:TRAFFIC_SIDE},(_,i) => trafficRow(state,near[i],key));
  updateText($("traffic-note"),cars ? text : "");
  updateMarkup($("traffic-rows"),cars
    ? side(ahead,"me_ahead").reverse().join("")+own+side(behind,"me_behind").join("")
    : `<li class="note">${esc(text)}</li>`+own);
}
""".replace("__RADAR_CAR_SIZE__", json.dumps([CAR_WIDTH_M, CAR_LENGTH_M, CAR_RADIUS_M])).replace(
    "__PER_SIDE__", str(PER_SIDE)
)
