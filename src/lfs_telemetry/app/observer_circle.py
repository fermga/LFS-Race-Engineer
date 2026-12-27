"""Every car round the lap, on a circle, on the engineer's page.

It is the picture that :mod:`..telemetry.race_circle` makes for the overlay
too, on the round instrument of the radar and with the arrows of the map. The
finish line is at the top and the cars go round clockwise. It works nothing
out: who knows what a stop costs reads in it among which cars the observed
one would come back out.
"""

from __future__ import annotations

import json

from ..signs import CIRCLE

CIRCLE_PANEL = """
        <div id="engineer-circle" class="block">
          <h3><span id="h-circle"></span></h3>
          <div class="dial-face">
            <canvas id="circle-dial" width="392" height="392" role="img" aria-labelledby="h-circle"></canvas>
            <p id="circle-none"></p>
          </div>
        </div>
"""

CIRCLE_STYLE = r"""
  #engineer-circle { grid-area:circle; display:flex; flex-direction:column; gap:5px; }
  #me #h-circle { font:inherit; color:inherit; text-transform:inherit; letter-spacing:inherit; }
  /* Why there is no circle, in the middle of the glass. */
  .dial-face #circle-none { inset:30% 22%; display:grid; place-items:center; margin:0;
    font:600 max(5.8cqw,10px)/1.2 var(--font); }
"""

CIRCLE_JS = r"""
// The lap as a circle (telemetry/race_circle.py): the line at the top, the cars clockwise.
const CIRCLE = __CIRCLE__;
let previousCircle = "";
function drawCircle(state) {
  const circle = state?.live ? state.me?.circle : null;
  const cars = circle?.cars ?? [];
  // A mark of this browser can change the colour of a car between two pictures.
  const marks = cars.map(([row]) => markOf(state,state.rows[row]));
  // A thousandth of the lap is a third of a pixel of the instrument.
  const stamp = !circle ? "off" : JSON.stringify([circle.note,circle.splits,
    cars.map(([row,share,pit],i) => [Math.round(share*1000),pit,markColour(marks[i]),marks[i].lapped,row === state.me.row])]);
  if (stamp === previousCircle) return;
  const g = $("circle-dial").getContext("2d");
  if (!g) return;
  previousCircle = stamp;
  // Without a signal the instrument is there, with its road and nobody on it.
  dialFace(g);
  g.save();
  for (let i = 0; i < CIRCLE.parts; i++) {
    const major = i % (CIRCLE.parts/4) === 0;
    g.fillStyle = major ? "#aaacb8" : "#686a76";
    g.fillRect(major ? -1 : -.5,-DIAL.glass,major ? 2 : 1,major ? 6 : 3);
    g.rotate(2*Math.PI/CIRCLE.parts);
  }
  g.restore();
  g.beginPath(); g.arc(0,0,CIRCLE.road,0,2*Math.PI);
  g.strokeStyle = "#5d5f69"; g.lineWidth = CIRCLE.road_width; g.stroke();
  // Clockwise from the top.
  const spot = (share,radius) => [radius*Math.sin(2*Math.PI*share),-radius*Math.cos(2*Math.PI*share)];
  const across = (share,more,colour,width) => {
    const half = CIRCLE.road_width/2+2+more;
    g.beginPath(); g.moveTo(...spot(share,CIRCLE.road-half)); g.lineTo(...spot(share,CIRCLE.road+half));
    g.strokeStyle = colour; g.lineWidth = width; g.stroke();
  };
  for (const share of circle?.splits ?? []) across(share,0,"#aaacb8",1.6);
  // The finish line, wider than the road it crosses.
  across(0,2,"#f0f0f6",2.6);
  dialRim(g);
  // The cars in the pits under those on the road, and the observed one over them all.
  const order = cars.map((car,i) => i).sort((a,b) => {
    const rank = i => (cars[i][0] === state.me.row ? 2 : 0)+(cars[i][2] ? 0 : 1);
    return rank(a)-rank(b);
  });
  for (const i of order) {
    const [row,share,pit] = cars[i], own = row === state.me.row;
    g.save();
    g.translate(...spot(share,pit ? CIRCLE.pit : CIRCLE.road));
    // Its nose points the way it goes round.
    g.rotate(2*Math.PI*share+Math.PI/2);
    paintCar(g,own ? CIRCLE.car_own : pit ? CIRCLE.car_pit : CIRCLE.car,markColour(marks[i]),marks[i]);
    g.restore();
  }
  const why = ["no_track","no_position"].includes(circle?.note) ? say("traffic_"+circle.note) : "";
  updateText($("circle-none"),cars.length ? "" : why);
}
""".replace("__CIRCLE__", json.dumps(CIRCLE._asdict()))
