"""The engineer's dial renders the overlay model. It never follows a map selection."""

from __future__ import annotations

import json

from ..telemetry.radar import CAR_LENGTH_M, CAR_RADIUS_M, CAR_WIDTH_M

RADAR_PANEL = r"""
        <div id="engineer-radar" class="block" hidden>
          <h3><span id="h-radar"></span><span id="radar-range"></span></h3>
          <canvas id="radar-dial" width="440" height="420" role="img"
                  aria-labelledby="h-radar radar-range"></canvas>
        </div>
"""

RADAR_STYLE = r"""
  #engineer-radar { display:flex; flex-direction:column; gap:3px; }
  #me #h-radar { color:inherit; text-transform:inherit; letter-spacing:inherit; }
  #me #radar-range { font:650 14px var(--figures); color:var(--me); }
  #radar-dial { display:block; margin:auto; width:min(100%,224px); height:auto; }
  #car-details.radar-on { grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);
    grid-template-areas:"wheels radar" "inputs fuel" "rivals rivals"; }
  .radar-on #wheels { grid-area:wheels; }
  .radar-on #engineer-radar { grid-area:radar; }
  .radar-on #driver-inputs { grid-area:inputs; }
  .radar-on .strategy { grid-area:fuel; }
  .radar-on .rivals { grid-area:rivals; }
  main[data-view=driver] .radar-on .wheel-plan { min-height:162px; }
  @container (min-width: 654px) {
    #car-details.radar-on { grid-template-columns:minmax(0,1.1fr) minmax(182px,0.87fr) minmax(0,1.1fr);
      grid-template-areas:"wheels radar inputs" "wheels radar fuel" "rivals rivals rivals"; }
    .radar-on .rivals { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:0 20px; }
    .radar-on .rivals h3 { grid-column:1/-1; }
  }
  @container (min-width: 654px) and (max-width: 770px) {
    main[data-view=driver] .radar-on .block, .radar-on #driver-inputs { padding:9px; }
    .radar-on #driver-inputs { gap:6px 9px; }
    .radar-on .control-level { font-size:11px; }
    .radar-on .control-level b { font-size:13px; }
    .radar-on #input-steer { gap:0 6px; }
    .radar-on #steer-wheel { width:32px; }
    .radar-on .fuel strong { font-size:14px; }
  }
  @container (max-width: 555px) {
    #car-details.radar-on { grid-template-columns:minmax(0,1fr) minmax(0,1.15fr);
      grid-template-areas:"inputs radar" "wheels wheels" "fuel fuel" "rivals rivals"; }
    .radar-on #driver-inputs { grid-template-columns:minmax(0,1fr); gap:5px; }
    .radar-on .control-level { gap:3px; }
    .radar-on #steer-wheel { width:32px; }
    main[data-view=driver] #engineer-radar { padding:8px; }
  }
  @container (max-width: 265px) {
    #car-details.radar-on { grid-template-columns:minmax(0,1fr);
      grid-template-areas:"radar" "inputs" "wheels" "fuel" "rivals"; }
  }
"""

RADAR_JS = r"""
// The dial uses the same 220 px reference frame as the desktop overlay.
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
    g.font='650 13px Oxanium, "Segoe UI", sans-serif';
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
""".replace("__RADAR_CAR_SIZE__", json.dumps([CAR_WIDTH_M, CAR_LENGTH_M, CAR_RADIUS_M]))
