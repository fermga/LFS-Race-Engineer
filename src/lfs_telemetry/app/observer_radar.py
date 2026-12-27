"""The cars around the observed one: the dial of the radar and the list along the track.

Both draw what the overlay does, with the arrows of the map. Neither follows a map
selection.
"""

from __future__ import annotations

from ..signs import RADAR_REACH
from ..telemetry.track_traffic import PER_SIDE

RADAR_PANEL = """
        <div id="engineer-traffic" class="block">
          <h3><span id="h-traffic"></span><span id="traffic-note"></span></h3>
          <ol id="traffic-rows" aria-labelledby="h-traffic"></ol>
        </div>
        <div id="engineer-radar" class="block">
          <h3><span id="h-radar"></span><span id="radar-range"></span></h3>
          <div class="dial-face">
            <canvas id="radar-dial" width="392" height="392" role="img"
                    aria-labelledby="h-radar radar-range"></canvas>
            <small id="radar-ahead"></small><small id="radar-behind"></small>
          </div>
        </div>
"""

RADAR_STYLE = r"""
  #engineer-radar { grid-area:radar; display:flex; flex-direction:column; gap:5px; }
  #me :is(#h-radar,#h-traffic) { font:inherit; color:inherit; text-transform:inherit; letter-spacing:inherit; }
  #me #radar-range { font:650 14px/1.1 var(--figures); color:var(--text); white-space:nowrap; }
  /* A raced car beyond the glass: how far it is, between the ends of the lamps. */
  .dial-face :is(#radar-ahead,#radar-behind) { color:#f0f0f6; }
  #radar-ahead { top:3.8%; }
  #radar-behind { bottom:2.3%; }
  .dial-face i { font-style:normal; }
  /* The observed car keeps the middle row, with the nearest of each side next to it, on a
     stretch of road between their distances and their names. */
  #engineer-traffic { grid-area:traffic; }
  #traffic-rows { --road:26px; --metres:2.35em; position:relative; display:grid;
    grid-template-rows:repeat(__TRAFFIC_ROWS__,minmax(19px,1fr));
    height:calc(100% - 23px); max-height:252px; margin:6px 0 0; padding:0; list-style:none;
    font:600 14px/1.3 var(--font); }
  #traffic-rows:not(:empty)::before { content:""; position:absolute; inset:-3px auto;
    left:calc(var(--metres) + 1.2em); width:var(--road); box-sizing:border-box;
    border:solid #bfc3ca; border-width:0 1.6px; background:#5d5f69;
    mask-image:linear-gradient(transparent,#000 12%,#000 88%,transparent); }
  #traffic-rows li { position:relative; display:grid; align-items:baseline; align-content:center;
    grid-template-columns:var(--metres) 1.2em var(--road) minmax(0,1fr) auto; white-space:nowrap; }
  #traffic-rows small { padding-left:3px; }
  #traffic-rows .tracked-name { padding:0 3px 0 7px; }
  .road-car { place-self:center; width:20px; height:20px; paint-order:stroke;
    fill:currentColor; stroke:#0b1118; stroke-width:.36; stroke-linejoin:round; }
  .road-car.lapped { paint-order:fill; fill:#0b1118; stroke:currentColor; stroke-width:.22; }
  #traffic-rows b { font:650 1.05em/1.2 var(--figures); font-variant-numeric:tabular-nums; text-align:right; }
  #traffic-rows small { font-size:.8em; color:var(--dim); }
  #traffic-rows .place { font:600 .95em/1.2 var(--figures); color:var(--dim); }
  #traffic-rows .own { grid-row:__TRAFFIC_OWN__; color:var(--me); }
  #traffic-rows .own .place { color:inherit; }
  #traffic-rows .note { grid-row:1/__TRAFFIC_OWN__; grid-template-columns:1fr; white-space:normal;
    padding-left:calc(var(--metres) + 1.2em + var(--road) + 7px); color:var(--dim); }
""".replace("__TRAFFIC_ROWS__", str(2 * PER_SIDE + 1)).replace("__TRAFFIC_OWN__", str(PER_SIDE + 1))

RADAR_JS = r"""
// Right-positive x, forward-positive y and counterclockwise headings.
const radarColours = ["#ff5050","#ffdc3c","#e6e6e6"];
let previousRadar = "";
function drawRadar(sample,state) {
  const available = !!sample && sample.range_m > 0;
  // A mark of this browser can change the colour of a car between two samples.
  const marks = available ? [...sample.cars.map(car => car[3]),sample.ahead?.[1],sample.behind?.[1]]
    .map(row => markOf(state,state.rows[row])) : [];
  const stamp = available ? JSON.stringify([sample,marks.map(mark => [markColour(mark),mark.lapped])]) : "off";
  if (stamp === previousRadar) return;
  const g = $("radar-dial").getContext("2d");
  if (!g) return;
  previousRadar = stamp;
  // Without a signal the instrument is there, with nothing on its glass.
  const {range_m:reach,bands_m:bands,cars,lamps} = available ? sample : {bands_m:[],cars:[],lamps:[]};
  const scale = __RADAR_REACH__/reach, edge = DIAL.glass;
  dialFace(g);
  function circle(r,colour) {
    g.beginPath(); g.arc(0,0,r,0,2*Math.PI);
    g.strokeStyle=colour; g.stroke();
  }
  g.lineWidth=1;
  circle(edge,"#686a76");
  g.setLineDash([4,4]);
  g.beginPath(); g.moveTo(-edge,0); g.lineTo(edge,0); g.moveTo(0,-edge); g.lineTo(0,edge);
  g.strokeStyle="rgba(255,255,255,.19)"; g.stroke();
  g.setLineDash([]);
  for (let i=2;i>=0;i--) {
    if (bands[i]<=reach && bands[i]*scale>1) circle(bands[i]*scale,radarColours[i]+"5c");
  }
  g.save();
  for (let i=0;i<12;i++) {
    g.fillStyle=i%3 ? "#686a76" : "#aaacb8";
    g.fillRect(i%3 ? -.5 : -1,-edge,i%3 ? 1 : 2,i%3 ? 3 : 6);
    g.rotate(Math.PI/6);
  }
  g.restore();
  dialRim(g);
  for (const [i,[x,y,h]] of cars.entries()) {
    g.save(); g.translate(x*scale,-y*scale); g.rotate(-h*Math.PI/180);
    paintCar(g,CAR.radius,markColour(marks[i]),marks[i]);
    g.restore();
  }
  if (available) paintCar(g,CAR.radius,MAP_COLORS.own);
  // Lit while a car is inside the red ring on that side.
  for (const [i,lit] of lamps.entries()) if (lit) lightDialLamp(g,i === 1,radarColours[0]);
  for (const [side,mark,tip] of [["ahead",marks.at(-2),"▲"],["behind",marks.at(-1),"▼"]]) {
    const gap = sample?.[side]?.[0];
    const far = gap>=999.5 ? decimal((gap/1000).toFixed(1))+" km" : gap+" m";
    updateMarkup($("radar-"+side),gap>0
      ? `<i style="color:${markColour(mark)}">${tip}</i> ${esc(far)}` : "");
  }
  updateText($("radar-range"),available ? Math.round(reach)+" m" : "");
}

const TRAFFIC_SIDE = __PER_SIDE__;
function trafficRow(state, [index,metres] = [], side = "") {
  const car = state.rows[index];
  if (!car) return '<li aria-hidden="true"></li>';
  const distance = side ? `<b>${Math.abs(metres)}</b><small>m</small>` : "<b></b><small></small>";
  const place = state.session.mode === "race" && car.pos ? "P"+car.pos : "";
  const mark = markOf(state,car);
  const drawing = `<svg class="road-car${mark.lapped ? " lapped" : ""}" aria-hidden="true"`
    + ` viewBox="-1.2 -1.3 2.4 2.4" style="color:${markColour(mark)}"><path d="${CAR.path}"/></svg>`;
  // The name may be cut short: the hint has all of it.
  return `<li title="${esc((side ? say(side)+" · " : "")+car.name)}"${side ? "" : ' class="own"'}>${distance}${drawing}`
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
"""
RADAR_JS = RADAR_JS.replace("__RADAR_REACH__", str(RADAR_REACH)).replace(
    "__PER_SIDE__", str(PER_SIDE)
)
