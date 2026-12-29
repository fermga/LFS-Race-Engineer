"""The small dark screens of the engineer's page: the fuel and the pace.

The fuel is that of the overlay, with its signs, its letters and its levels, so
that both people read the same instrument. Beside it the engineer has what a lap
takes and, as LFS asks for it at a stop, what is left over at the finish in per
cent of the tank. The pace is the picture that :mod:`..telemetry.lap_pace` makes
for the overlay too.
"""

from __future__ import annotations

import json

from .. import signs
from ..appearance import RACE_CLOCK, RACE_DISPLAY

SCREENS_PANEL = """
        <div id="engineer-pace" class="block">
          <h3><span id="h-pace"></span><span id="pace-laps"></span></h3>
          <div class="screen" id="pace-screen"></div>
        </div>
"""

SCREENS_STYLE = """
  /* The cards of the overlay, dark on every skin, with its letters. */
  .screen { --sign-back:#121216; box-sizing:border-box; border:1px solid #38393c; border-radius:9px;
    background:#0f0f12; color:#f0f0f6; font-variant-numeric:tabular-nums; }
  .screen :is(p,ol) { margin:0; padding:0; list-style:none; }
  .screen [data-level=low], .screen[data-level=low] { color:#ffdc3c; }
  .screen [data-level=critical], .screen[data-level=critical] { color:#ff5050; }
  .screen [data-level=none], .screen[data-level=none] { color:#80828e; }

  /* The tank in per cent, and the laps in it with those over at the finish. */
  #me .strategy { gap:6px; }
  .fuel-screens { flex:1; display:grid; gap:6px; grid-auto-rows:1fr; }
  .fuel-screens .screen { padding:5px 8px; white-space:nowrap; }
  .fuel-screens small { color:#aaacb8; }
  .fuel-screens .sign { width:.78em; height:.84em; }
  .tank { display:flex; flex-wrap:wrap; justify-content:center; align-items:baseline; align-content:space-evenly;
    column-gap:.16em; font:700 clamp(25px,17cqw,36px)/1 "__RACE__",var(--figures); }
  .tank .sign { align-self:center; margin-right:.14em; }
  .tank small { font-size:.46em; }
  .tank .level { flex:0 0 100%; position:relative; height:5px; background:#2e2f38; }
  .tank .level i { display:block; height:100%; background:currentColor; }
  .tank:not([data-level]) .level i { background:#82d8ff; }
  /* Each quarter of it. */
  .tank .level::after { content:""; position:absolute; inset:0;
    background:linear-gradient(90deg,#0f0f12 2px,transparent 0) -1px 0/25% 100%; }
  .range { display:grid; grid-template-columns:auto auto minmax(0,1fr); align-items:center; align-content:space-evenly;
    gap:0 .34em; font:700 clamp(19px,13.4cqw,29px)/1.05 "__CLOCK__","__RACE__",var(--figures); }
  .range p { display:contents; }
  .range b { text-align:right; font:inherit; }
  .range small { justify-self:end; font:600 clamp(11px,7.4cqw,15px)/1.1 var(--figures); }
  /* With one row, what a lap takes goes under it. */
  .range.alone { grid-template-columns:auto auto; justify-content:center; font-size:clamp(23px,16cqw,32px); }
  .range.alone small { grid-column:1/-1; justify-self:center; }
  @container (min-width: 300px) {
    .fuel-screens { grid-template-columns:repeat(2,minmax(0,1fr)); }
    .fuel-screens .screen { padding:9px clamp(8px,2.6cqw,13px); min-height:74px; }
    .tank { font-size:34px; }
    .range { font-size:clamp(18px,6.2cqw,26px); }
    .range small { font-size:clamp(11px,3.4cqw,14px); }
    .range.alone { font-size:32px; }
  }

  /* A lap is higher the faster it was, and each car has its colour on the map. */
  #engineer-pace { grid-area:pace; display:flex; flex-direction:column; gap:5px; }
  #me #h-pace { font:inherit; color:inherit; text-transform:inherit; letter-spacing:inherit; }
  #pace-screen, .trend-screen { flex:1; min-height:118px; padding:6px 9px 4px; display:grid; gap:4px 8px;
    grid-template:auto minmax(0,1fr) auto / minmax(0,1fr) auto; font:600 12.5px/1.15 "__RACE__",var(--figures); }
  .pace-trend { grid-column:1/-1; display:flex; justify-content:space-between; align-items:baseline; color:#aaacb8; }
  .pace-trend b { font-size:1.16em; color:#f0f0f6; }
  #me .pace-trend .good { color:#78e68c; }
  #me .pace-trend .bad { color:#ff5050; }
  .pace-plot { position:relative; margin:5px 4px 3px; }
  .pace-plot svg { position:absolute; inset:0; width:100%; height:100%; overflow:visible; fill:none;
    stroke-linecap:round; stroke-linejoin:round; }
  .pace-plot path { stroke-width:2; vector-effect:non-scaling-stroke; }
  .pace-plot .second { stroke:#38393c; stroke-width:1; }
  .pace-plot .own { stroke-width:3; }
  .pace-plot .dots { stroke-width:6.4; }
  .pace-plot .best { stroke:#fff; stroke-width:8.4; }
  .pace-plot i { position:absolute; left:-4px; transform:translateY(-105%); color:#80828e;
    font-style:normal; font-size:.84em; }
  .pace-plot .far { left:auto; right:-4px; }
  .pace-plot .under { transform:translateY(5%); }
  .pace-lap { grid-column:1; position:relative; height:1.1em; margin:0 4px; color:#80828e; font-size:.86em; }
  .pace-lap i { position:absolute; font-style:normal; transform:translateX(-50%); white-space:nowrap; }
  .pace-cars { grid-row:2/4; grid-column:2; display:flex; flex-direction:column; justify-content:space-evenly;
    text-align:right; }
  /* Over the numbers of the laps, where there is room for it. */
  .pace-cars::after { content:""; flex:0 1 1em; }
  .pace-cars li { flex:none; color:var(--car); }
  .pace-cars b { display:block; font-weight:600; font-size:1.1em; color:#f0f0f6; }
  @container (max-width: 659px) {
    #pace-screen, .trend-screen { min-height:150px; }
  }
  .pace-none { grid-area:2/1/4/3; place-self:center; color:#80828e; text-align:center; }
""".replace("__RACE__", RACE_DISPLAY).replace("__CLOCK__", RACE_CLOCK)

SCREENS_JS = r"""
// The fuel as on the overlay, with its levels.
const FUEL = __FUEL__;
const fuelLevel = (value,low,critical) =>
  !Number.isFinite(value) ? "none" : value < critical ? "critical" : value < low ? "low" : "";
const withLevel = level => level ? ` data-level="${level}"` : "";
function tankScreen(pct) {
  const level = fuelLevel(pct,FUEL.pct_low,FUEL.pct_critical), known = level !== "none";
  // Below ten per cent, each tenth is a good part of a lap.
  const text = !known ? "—" : pct >= 9.95 ? String(Math.round(pct)) : decimal(pct.toFixed(1));
  const full = known ? Math.max(0,Math.min(100,pct)).toFixed(1) : 0;
  return `<div class="screen tank" title="${esc(say("me_fuel"))}"${withLevel(level)}>${signIcon("pump")}`
    + `<b>${esc(text)}</b><small>${known ? "%" : ""}</small><span class="level"><i style="width:${full}%"></i></span></div>`;
}
// A sign, its figure and what the engineer is told beside it.
const rangeRow = (sign,hint,figure,level,detail = "",kind = "") =>
  `<p${kind ? ` class="${kind}"` : ""} title="${esc(hint)}"${withLevel(level)}>`
  + `${signIcon(sign)}<b>${esc(figure)}</b><small>${esc(detail)}</small></p>`;
function rangeScreen(laps,margin,burn) {
  const known = Number.isFinite(laps), text = known ? laps.toFixed(1) : "—";
  const spent = burn > 0 ? say("me_per_lap",{change:percent(burn,2)}) : "";
  const hint = say("me_range")+(spent ? " · "+say("me_burn") : "");
  if (!known || !Number.isFinite(margin))
    return `<div class="screen range alone">${rangeRow("pump",hint,text,fuelLevel(laps,FUEL.laps_low,FUEL.laps_critical),spent)}</div>`;
  // The amount in the tank is a fact: the colour goes to what is left at the finish.
  // That one is an estimate of the moment, and goes with the signal (.at-finish).
  const over = burn > 0 ? percentage(decimal(signed(margin*burn,2)),"\u00a0") : "";
  return `<div class="screen range">${rangeRow("pump",hint,text,"",spent)}`
    + rangeRow("chequered",fuelNote(margin),marginFigure(margin),fuelLevel(margin,FUEL.margin_low,0),over,"at-finish")
    + "</div>";
}
function strategy(me,live) {
  return `<div class="strategy block"><h3>${esc(say("me_strategy"))}</h3><div class="fuel-screens">`
    + tankScreen(me.fuel_pct)+rangeScreen(me.fuel_laps,live ? me.fuel_margin_laps : null,me.fuel_burn_pct_per_lap)
    + "</div></div>";
}

// The pace, in the same picture as on the overlay (telemetry/lap_pace.py). It is drawn
// again when a lap is over, or a car changes its place or its colour.
let paceShown = "";
const tenths = ms => lapClock(Math.round(ms/100)*100);
function paceScreen(pace,colours,names) {
  if (!pace.cars.length) return `<p class="pace-none">${esc(say("pace_none"))}</p>`;
  const at = share => (100*share).toFixed(1), spot = ([x,y]) => at(x)+" "+at(y);
  // The round ends make a dot of a line of next to no length.
  const dot = point => "M"+spot(point)+"h.01";
  const path = lines => lines.map(line => line.length > 1 ? "M"+line.map(spot).join("L") : dot(line[0])).join("");
  const cars = pace.cars.map((car,i) => ({...car,colour:colours[i],name:names[i]}));
  const own = cars.find(car => car.own);
  return `<div class="pace-plot"><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">`
    + pace.seconds.map(([y]) => `<path class="second" d="M0 ${at(y)}H100"/>`).join("")
    // The observed car goes over the others, with a dot at each of its laps.
    + cars.filter(car => !car.own).map(({colour,lines}) => `<path stroke="${colour}" d="${path(lines)}"/>`).join("")
    + (own ? `<path class="own" stroke="${own.colour}" d="${path(own.lines)}"/>`
      + `<path class="dots" stroke="${own.colour}" d="${own.lines.flat().map(dot).join("")}"/>`
      + `<path class="best" d="${dot(pace.best)}"/>` : "")+"</svg>"
    + pace.seconds.map(([y,s,far,under]) => `<i class="${far ? "far" : ""}${under ? " under" : ""}" style="top:${at(y)}%">${s < 60 ? s : Math.floor(s/60)+":"+String(s%60).padStart(2,"0")}</i>`).join("")
    + `</div><p class="pace-lap">${pace.laps.map(([x,text]) => `<i style="left:${at(x)}%">${text}</i>`).join("")}</p>`
    + `<ol class="pace-cars">${cars.map(car => `<li style="--car:${esc(car.colour)}" title="${esc(car.name+" · "+lapTime(car.last_ms))}">`
      + `${car.place ? "P"+esc(car.place) : ""}<b>${esc(tenths(car.last_ms))}</b></li>`).join("")}</ol>`;
}
function drawPace(state) {
  const pace = state?.me?.pace;
  if (!pace) return;
  const rows = pace.cars.map(car => state.rows[car.row]);
  const colours = rows.map(row => markColour(markOf(state,row))), names = rows.map(row => row.name);
  const stamp = JSON.stringify([pace,colours,names,T.lang]);
  if (stamp === paceShown) return;
  paceShown = stamp;
  const trend = pace.trend_s, known = Number.isFinite(trend);
  updateText($("pace-laps"),pace.count ? pace.count+" "+lapUnit(pace.count) : "");
  updateMarkup($("pace-screen"),`<p class="pace-trend" title="${esc(say("me_change"))}">${esc(say("pace_trend"))}`
    + `<b class="${known ? tone(trend,true) : ""}">${known ? esc(say("me_per_lap",{change:signed(trend,1,"±")+" s"})) : "—"}</b></p>`
    + paceScreen(pace,colours,names));
}
""".replace(
    "__FUEL__",
    json.dumps(
        {
            "pct_low": signs.FUEL_PCT_LOW,
            "pct_critical": signs.FUEL_PCT_CRITICAL,
            "laps_low": signs.FUEL_LAPS_LOW,
            "laps_critical": signs.FUEL_LAPS_CRITICAL,
            "margin_low": signs.FUEL_MARGIN_LOW,
        }
    ),
)
