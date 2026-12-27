"""The instrument that the radar and the theoretical line share on the engineer's page.

It is the round one of the overlay, with the measures of :mod:`lfs_telemetry.signs`:
a glass in a metal ring, with a lamp on each side of it.
"""

from __future__ import annotations

import json

from ..signs import (
    DIAL_GLASS,
    DIAL_LAMPS,
    SIDE_LAMP,
    SIDE_LAMP_DEG,
    SIDE_LAMP_EDGE,
    SIDE_LAMP_GLOW,
    SIDE_LAMP_HALO,
)

DIAL_STYLE = r"""
  /* Dark on every skin, and so are its letters light. */
  .dial-face { position:relative; container-type:inline-size; margin:auto;
    width:min(100%,clamp(132px,min(18.4cqw,1.11*var(--dial-room,100vh)),205px)); }
  .dial-face canvas { display:block; width:100%; height:auto; }
  .dial-face :is(b,small,p) { position:absolute; text-align:center; color:#aaacb8; }
  .dial-face :is(b,small) { left:0; right:0; font-variant-numeric:tabular-nums; }
  .dial-face small { font:650 max(6.4cqw,10px)/1 var(--figures); }
"""

DIAL_JS = r"""
// A round instrument in a canvas of 392 pixels a side, with the measures of the overlay.
const DIAL = __DIAL__;
function dialGlass(g,foot = DIAL.glass) {
  const cut = Math.asin(foot/DIAL.glass);
  g.beginPath(); g.arc(0,0,DIAL.glass,Math.PI-cut,2*Math.PI+cut); g.closePath();
}
// One of the two lamps, or a part of it round its middle.
function dialLamp(g,onRight,colour,width,share = 1) {
  const middle = onRight ? 0 : Math.PI, reach = share*DIAL.lamp_deg*Math.PI/180;
  g.beginPath(); g.arc(0,0,DIAL.lamps,middle-reach,middle+reach);
  g.strokeStyle = colour; g.lineWidth = width; g.lineCap = "round"; g.stroke(); g.lineCap = "butt";
}
function lightDialLamp(g,onRight,colour,share = 1,strength = 1) {
  g.globalAlpha = strength*DIAL.lamp_glow;
  dialLamp(g,onRight,colour,DIAL.lamp_halo,share);
  g.globalAlpha = strength;
  dialLamp(g,onRight,colour,DIAL.lamp,share);
  g.globalAlpha = 1;
}
// The face in its metal ring, the ground of the glass and the lamps, off.
function dialFace(g,foot) {
  g.setTransform(2,0,0,2,196,196);
  g.clearRect(-98,-98,196,196);
  g.beginPath(); g.arc(0,0,97.5,0,2*Math.PI);
  g.fillStyle = "#0f0f12"; g.fill();
  const ring = g.createLinearGradient(-18,-54,18,54);
  ["#d6dae2","#686a6e","#2d2d2f"].forEach((colour,i) => ring.addColorStop(i/2,colour));
  g.beginPath(); g.arc(0,0,96,0,2*Math.PI);
  g.strokeStyle = ring; g.lineWidth = 3; g.stroke();
  dialGlass(g,foot); g.fillStyle = "#1a1b20"; g.fill();
  for (const onRight of [false,true]) {
    dialLamp(g,onRight,"#121216",DIAL.lamp_edge);
    dialLamp(g,onRight,"#2e2f38",DIAL.lamp);
  }
}
function dialRim(g,foot) {
  dialGlass(g,foot);
  g.strokeStyle = "#121216"; g.lineWidth = 2.2; g.stroke();
  g.strokeStyle = "rgba(255,255,255,.19)"; g.lineWidth = .8; g.stroke();
}
""".replace(
    "__DIAL__",
    json.dumps(
        {
            "glass": DIAL_GLASS,
            "lamps": DIAL_LAMPS,
            "lamp": SIDE_LAMP,
            "lamp_deg": SIDE_LAMP_DEG,
            "lamp_edge": SIDE_LAMP_EDGE,
            "lamp_halo": SIDE_LAMP_HALO,
            "lamp_glow": SIDE_LAMP_GLOW,
        }
    ),
)
