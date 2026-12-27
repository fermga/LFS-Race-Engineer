"""The driver's instruments on the engineer's page, as the overlay shows them in the car.

They are the gaps to the cars in front and behind, the two differences against
the best lap, the speed, the gear, the revs, the pedals, the steering wheel and
the lamp of the pit limiter. The shapes and the limits come from
:mod:`lfs_telemetry.signs`, which the overlay uses too, so that both people
read the same instrument. The dials are those of :mod:`.observer_gauges`.
"""

from __future__ import annotations

import json

from .. import signs
from ..appearance import RACE_DISPLAY
from .observer_gauges import dash_config, gauge


def _pedal(name: str) -> str:
    """A pedal with its reading above and its name below."""
    half, high = {"clutch": 15.5, "brake": 17.5, "throttle": 14.0}[name], signs.PEDAL_HEIGHT
    shape = signs.PEDALS[name]
    return f"""
          <div class="control-level" id="input-{name}"><b id="val-{name}"></b>
            <svg class="pedal" viewBox="{-half} {-high / 2 - 1.5} {2 * half} {high + 3}" aria-hidden="true">
              <clipPath id="pedal-{name}"><path d="{shape}"/></clipPath>
              <path class="pedal-rubber" d="{shape}"/>
              <g clip-path="url(#pedal-{name})"><rect class="pedal-level" id="bar-{name}"
                x="{-half}" y="{-high / 2}" width="{2 * half}" height="{high}"/></g>
              <path class="pedal-grooves" d="{signs.PEDAL_GROOVES[name]}"/>
              <path class="pedal-edge" d="{shape}"/>
            </svg>
            <span id="label-{name}"></span></div>"""


def _delta(key: str, unit: str) -> str:
    return f"""
          <div class="block"><h3 id="name-{key}"></h3>{gauge(key, unit=unit)}</div>"""


COCKPIT_DELTAS = f"""
        <div id="driver-deltas">{_delta("delta-time", "s")}{_delta("delta-speed", "km/h")}
        </div>
"""

_WHEEL = signs.WHEEL_RADIUS + 0.8
COCKPIT_CONTROLS = f"""
        <div id="driver-inputs" hidden>
          <h3 id="h-inputs"></h3>{gauge("speed", legend="km/h")}
          <div id="controls">
          <b id="gear"></b>
          <div class="control-level" id="input-steer"><b id="val-steer"></b>
            <svg id="steer-wheel" viewBox="{-_WHEEL} {-_WHEEL} {2 * _WHEEL} {2 * _WHEEL}" aria-hidden="true">
              <path class="wheel-spokes" d="{signs.WHEEL_SPOKES}"/>
              <path class="wheel-rim" d="{signs.WHEEL_RIM}"/>
              <path class="wheel-grips" d="{signs.WHEEL_GRIPS}"/>
              <path class="wheel-mark" d="{signs.WHEEL_MARK}"/>
              <circle class="wheel-rim" r="{signs.WHEEL_HUB}"/>
            </svg>
            <span id="label-steer"></span></div>{"".join(map(_pedal, signs.PEDALS))}
          </div>{gauge("revs", legend="×1000")}
        </div>
"""

COCKPIT_STYLE = r"""
  /* The cars on both sides in the race, beside the place of the observed one. */
  .race-gaps { display:grid; grid-template-columns:repeat(5,auto); align-items:baseline; gap:1px 6px;
    margin:0 4px 0 6px; padding:0; list-style:none; white-space:nowrap; font:600 14px/1.3 var(--font); }
  .race-gaps li { display:contents; }
  .race-gaps .side { grid-column:1; color:var(--dim); font-size:10px; }
  .race-gaps .place { font:650 14px/1.2 var(--figures); color:var(--dim); }
  .race-gaps .tracked-name { max-width:8.5em; }
  .race-gaps b { font:700 17px/1.15 var(--clock-font); font-variant-numeric:tabular-nums;
    min-width:3.1em; text-align:right; }
  .race-gaps small { font:600 12px/1 var(--font); color:var(--dim); }
  .race-gaps .trend { font:600 12.5px/1.2 var(--figures); min-width:3.2em; text-align:right; }
  .race-gaps .trend:not(.good,.bad) { color:var(--dim); }
  .race-gaps .alone { grid-column:2/-1; color:var(--dim); }
  @container (max-width: 759px) {
    .race-gaps { grid-template-columns:repeat(4,auto); }
    .race-gaps .tracked-name { display:none; }
  }

  /* Against the best lap: upright is the same, and green is a gain. */
  #driver-deltas { grid-area:deltas; display:grid; gap:inherit; grid-template-columns:repeat(2,minmax(0,1fr)); }
  #driver-deltas .block { display:grid; gap:4px; align-content:space-between; justify-items:center; }
  #driver-deltas h3 { justify-self:stretch; }
  /* A low window makes them smaller, down to the least size of the dials beside them. */
  #driver-deltas .gauge { max-width:clamp(118px,1.45*var(--dial-room,100vh),205px); }

  /* The dashboard of a car: the speedometer, the gear and the rev counter. Between them are
     the wheel and, under it, the pedals as in LFS: clutch, brake and throttle. */
  #driver-inputs { --dial:clamp(118px,min(16.6cqw,var(--dial-room,100vh)),176px);
    --pedal:clamp(36px,min(5.5cqw,var(--dial-room,100vh)/3),62px);
    grid-area:inputs; display:grid; gap:4px 8px; align-items:center; align-content:space-between;
    grid-template:auto auto / var(--dial) minmax(0,1fr) var(--dial); }
  #driver-inputs h3 { grid-column:1/-1; }
  #controls { align-self:stretch; display:grid; grid-template-columns:repeat(6,minmax(0,1fr)); gap:2px 0;
    align-content:space-evenly; justify-items:center; }
  #controls > * { grid-column:span 2; }
  #controls > :is(#gear,#input-steer) { grid-column:span 3; }
  /* In the letters and the colours of the overlay, and dark on every skin like the dials. */
  #gear { box-sizing:border-box; align-self:center; width:calc(var(--pedal)*1.12); padding:.09em 0 .11em;
    border:1px solid #38393c; border-radius:9px; background:#0f0f12; color:#f0f0f6; text-align:center;
    font:700 calc(var(--pedal)*1.12)/1 "__RACE__",var(--figures); }
  #gear[data-gear=N] { color:#82d8ff; }
  #gear[data-gear=R] { color:#ffdc3c; }
  #gear[data-gear="—"] { color:#80828e; }
  @container (max-width: 659px) {
    #driver-inputs { --dial:min(26cqw,176px); --pedal:56px; }
    #controls > :is(*,#gear,#input-steer) { grid-column:auto; }
    #controls { grid-template-columns:repeat(5,auto); justify-content:space-around; align-items:center; }
  }
  @container (max-width: 499px) {
    #driver-inputs { grid-template:auto auto auto / 1fr 1fr; gap:7px; }
    #controls { grid-area:3/1/4/3; }
  }
  @container (max-width: 265px) {
    #driver-inputs { --pedal:40px; }
  }
  /* Their shape, colour and order say which is which, as on the overlay. The names are for a reader. */
  .control-level { display:grid; grid-template-rows:auto 1fr; justify-items:center; align-items:center; gap:2px; }
  .control-level span { position:absolute; width:1px; height:1px; overflow:hidden; clip-path:inset(50%); }
  /* A figure with one digit more must not push the pedals beside it. */
  .control-level b { font:650 clamp(13px,1.6cqw,17px)/1.15 var(--figures); color:var(--text); white-space:nowrap;
    font-variant-numeric:tabular-nums; min-width:2.7em; text-align:center; }
  #input-clutch { --level:#6f8dff; }
  #input-brake { --level:#ff4a4f; }
  #input-throttle { --level:#3fd873; }
  .pedal { width:auto; height:var(--pedal); stroke:none; }
  .pedal-rubber { fill:#2e2f38; }
  .pedal-level { fill:var(--level); transform-origin:0 27px; }
  .pedal-grooves { stroke:#121216; stroke-opacity:.8; stroke-width:2.4; }
  .pedal-edge { stroke:var(--level); stroke-width:2; }
  #steer-wheel { width:calc(var(--pedal)*1.06); height:auto; stroke-width:1.4; }
  .wheel-spokes { fill:#686a76; stroke:#121216; stroke-width:1; }
  .wheel-rim { fill:#2e2f38; stroke:#aaacb8; }
  .wheel-grips { fill:#1c1d23; stroke:#aaacb8; }
  .wheel-mark { fill:#ffdc3c; stroke:#121216; stroke-width:.8; }
  /* The arrow stands beside the angle, which stays where it is. */
  #input-steer b { position:relative; min-width:4.4em; }
  #input-steer b::before, #input-steer b::after { position:absolute; }
  #input-steer b[data-side=left]::before { content:"←"; left:0; }
  #input-steer b[data-side=right]::after { content:"→"; right:0; }
  .control-level.missing svg { opacity:.38; }
""".replace("__RACE__", RACE_DISPLAY)

COCKPIT_JS = r"""
// The instruments of the driver's overlay, with its limits and scales.
const COCKPIT = __COCKPIT__;
const dash = me => me?.dash ?? COCKPIT.dash;
const stillPage = () => !!globalThis.matchMedia?.("(prefers-reduced-motion:reduce)").matches;

// Lamps that flash share one beat. The panel keeps it because the markup with
// the lamps is rebuilt many times a second, and an animation would start again.
const flashing = new Set();
let beat = null;
function flash(lamp, on) {
  flashing[on ? "add" : "delete"](lamp);
  const wanted = flashing.size > 0 && !stillPage();
  if (wanted === (beat !== null)) return;
  clearInterval(beat);
  beat = wanted ? setInterval(() => $("driver").classList.toggle("unlit"), COCKPIT.flash_ms) : null;
  if (!wanted) $("driver").classList.toggle("unlit",false);
}

// How the gap changes over a lap: closer is a gain on the car ahead and a loss on the one behind.
function gapRow(side, rival, first) {
  const ahead = side === "ahead", {gap_s, gap_ms, trend_s} = rival ?? {};
  const mark = `<li><span class="side" title="${esc(say("me_"+side))}">${ahead ? "▲" : "▼"}</span>`;
  if (!rival) return mark+`<span class="alone">${esc(ahead && first ? say("me_leader") : "—")}</span></li>`;
  const seconds = Number.isFinite(gap_s) ? gap_s : Number.isFinite(gap_ms) ? gap_ms/1000 : null;
  const trend = seconds != null && Number.isFinite(trend_s);
  return mark+`<span class="place">P${esc(rival.pos ?? "—")}</span>`
    + `<span class="tracked-name">${paintedName(rival) || esc(rival.name)}</span>`
    + `<b>${seconds == null ? "—" : seconds.toFixed(1)+"<small> s</small>"}</b>`
    + `<span class="trend ${trend ? tone(trend_s,ahead) : ""}" title="${esc(say("me_change"))}">`
    + (trend ? esc(say("me_per_lap",{change:signed(trend_s,1,"±")})) : "")+"</span></li>";
}
function raceGaps(state) {
  if (!state.live || state.session.mode !== "race") return "";
  const {ahead,behind,row} = state.me;
  return `<ul class="race-gaps" aria-label="${esc(say("me_gaps"))}">`
    + gapRow("ahead",ahead,state.rows[row].pos === 1)+gapRow("behind",behind)+"</ul>";
}

// Lit while the limiter is on. It flashes while the car is too fast for the pit lane.
function limiterLamp(state) {
  const me = state.me, limit = dash(me).pit_limit_kmh, on = !!state.live && me.limiter === true;
  const fast = on && me.speed_kmh > limit+COCKPIT.tolerance;
  flash("limiter",fast);
  return pilotLamp("limiter"+(fast ? " flash" : ""),on,
    say("me_limiter")+" · "+decimal(String(limit))+" km/h");
}

// What the needles point at, in the unit of their scales.
const NEEDLES = {
  speed:me => me.speed_kmh, revs:me => me.rpm/1000,
  "delta-time":me => me.delta_ms/1000, "delta-speed":me => me.speed_delta_kmh
};
function drawNeedles(me) {
  const {scales} = dash(me);
  for (const [key,scale] of Object.entries(scales)) drawScale(key,scale);
  const read = (value,text) => Number.isFinite(value) ? text(value) : null;
  drawFigure("speed",read(me.speed_kmh,v => String(Math.round(v))));
  drawFigure("revs",read(me.rpm,v => String(100*Math.round(v/100))),
    scales.revs[4].reduce((seen,[from,,tone]) => me.rpm/1000 >= from ? tone : seen,""));
  // The needle follows the reading as it is, and the figure says what can be read at a glance.
  const time = me.delta_ms == null ? null : me.delta_s ?? me.delta_ms/1000;
  for (const [key,value,digits,lessIsGood] of [["delta-time",time,1,true],["delta-speed",me.speed_delta_kmh,0,false]])
    drawFigure(key,read(value,v => signed(v,digits,"+")),read(value,v => tone(v,lessIsGood,digits)) ?? "");
}

const PEDALS = ["throttle","brake","clutch"];
const pressedBy = pct => Number.isFinite(pct) && pct >= 0 && pct <= 100;
function controlReading(id, text) {
  updateText($("val-"+id),text ?? "—");
  $("input-"+id).classList.toggle("missing",text == null);
}
// OutSim reports the angle of the front wheels, positive left. The figure is that angle.
function drawInputs(me) {
  const gear = me.gear ?? "—", digit = $("gear");
  if (digit.textContent !== gear) digit.textContent = digit.dataset.gear = gear;
  for (const id of PEDALS) {
    const pct = me[id+"_pct"];
    controlReading(id,pressedBy(pct) ? percentage(String(Math.round(pct)),"") : null);
  }
  const known = Number.isFinite(me.steer_deg), deg = known ? Math.round(me.steer_deg*10)/10 : 0;
  const side = deg > 0 ? "left" : deg < 0 ? "right" : "", figure = $("val-steer");
  controlReading("steer",known ? decimal(Math.abs(deg).toFixed(1))+"°" : null);
  if (figure.dataset.side !== side) figure.dataset.side = side;
}
// The needles, the levels of the pedals and the wheel, on the beat of the page. CSS
// rotates clockwise. The wheel turns further than its figure, so that a correction can
// be seen. Without a reading the pedals are up and the wheel is straight.
function moveDash(me) {
  for (const [key,value] of Object.entries(NEEDLES)) {
    const reading = value(me);
    if (Number.isFinite(reading)) turnNeedle(key,reading);
  }
  for (const id of PEDALS) {
    const pct = me[id+"_pct"];
    transformed($("bar-"+id),"scaleY("+(pressedBy(pct) ? pct/100 : 0).toFixed(3)+")");
  }
  const deg = COCKPIT.gain*(Number.isFinite(me.steer_deg) ? me.steer_deg : 0);
  const turn = Math.max(-COCKPIT.reach,Math.min(COCKPIT.reach,deg));
  transformed($("steer-wheel"),"rotate("+(-turn).toFixed(1)+"deg)");
}

// Nothing live may stay on the instruments without a signal. Their scales do.
function drawDash(me, live) {
  const shown = live && me ? me : {dash:me?.dash};
  drawNeedles(shown);
  drawInputs(shown);
}
function restCockpit(state) {
  drawDash(state.me,false);
  flash("limiter",false);
}
""".replace(
    "__COCKPIT__",
    json.dumps(
        {
            "dash": dash_config(),
            "tolerance": signs.PIT_SPEED_TOLERANCE_KMH,
            "flash_ms": round(1000 * signs.FLASH_S),
            "gain": signs.STEER_GAIN,
            "reach": signs.STEER_REACH,
        }
    ),
)
