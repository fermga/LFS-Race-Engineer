"""How the tyres go lap after lap on the engineer's page: the grip in hand and the air inside.

The pictures of :mod:`..telemetry.tyre_trend`, in the format of the pace: a
dark screen with the lines over the laps and, beside them, what each tyre
reads. The one of the grip is on the overlay too, with the same colours: the
mean of the four is the line to look at and each tyre is behind it. The air
is drawn sector by sector, each tyre in the colour it has in Studio.
"""

from __future__ import annotations

import json

from ..telemetry.constants import WHEEL_DARK_COLORS
from ..telemetry.tyre_trend import MEAN, TREND_COLOURS

#: The air inside the tyres, in the place of the readings that were round them.
TRENDS_PANEL = """
        <div id="engineer-air" class="block">
          <h3><span id="h-air"></span><span id="air-note"></span></h3>
          <div class="screen trend-screen no-trend" id="air-screen"></div>
          <div id="tyre-balance"></div>
        </div>
"""

TRENDS_STYLE = r"""
  /* The screens of the tyres, laid out as that of the pace. */
  #engineer-air { grid-area:air; display:flex; flex-direction:column; gap:5px; }
  #me #h-air { font:inherit; color:inherit; text-transform:inherit; letter-spacing:inherit; }
  .trend-screen.no-trend { grid-template:minmax(0,1fr) auto / minmax(0,1fr) auto; }
  .trend-screen.no-trend .pace-cars { grid-row:1/3; }
  .trend-screen.no-trend .pace-none { grid-area:1/1/3/3; }
  .pace-plot .tyre { stroke-width:1.6; }
  /* A row to a tyre: its name in its colour and what it reads. */
  .trend-tyres li { display:flex; justify-content:space-between; align-items:baseline; gap:9px; }
  .trend-tyres b { display:inline; }
  .trend-tyres .mean b { font-size:1.26em; }
"""

TRENDS_JS = r"""
// The pictures of how the tyres go (telemetry/tyre_trend.py), in the format of the pace.
const TREND = __TREND__;
// A screen: the lines of *view* in *colours*, and what *figure* says of each tyre beside them.
function trendScreen(view,colours,figure) {
  // A line without a colour here is none of the tyres: it is not drawn.
  const tyres = view.tyres.filter(tyre => Object.hasOwn(colours,tyre.wheel));
  if (!tyres.length) return `<p class="pace-none">${esc(say("pace_none"))}</p>`;
  const at = share => (100*share).toFixed(1), spot = ([x,y]) => at(x)+" "+at(y);
  // The round ends make a dot of a line of next to no length.
  const dot = point => "M"+spot(point)+"h.01";
  const path = lines => lines.map(line => line.length > 1 ? "M"+line.map(spot).join("L") : dot(line[0])).join("");
  const mean = tyres.find(tyre => tyre.wheel === TREND.mean);
  return `<div class="pace-plot"><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">`
    + view.marks.map(([y]) => `<path class="second" d="M0 ${at(y)}H100"/>`).join("")
    + tyres.filter(tyre => tyre !== mean).map(tyre =>
      `<path${mean ? ' class="tyre"' : ""} stroke="${colours[tyre.wheel]}" d="${path(tyre.lines)}"/>`).join("")
    // The mean goes over the tyres, with a dot at each lap.
    + (mean ? `<path class="own" stroke="${colours[mean.wheel]}" d="${path(mean.lines)}"/>`
      + `<path class="dots" stroke="${colours[mean.wheel]}" d="${mean.lines.flat().map(dot).join("")}"/>` : "")+"</svg>"
    + view.marks.map(([y,value,far,under]) =>
      `<i class="${far ? "far" : ""}${under ? " under" : ""}" style="top:${at(y)}%">${value}</i>`).join("")
    + `</div><p class="pace-lap">${view.laps.map(([x,text]) => `<i style="left:${at(x)}%">${esc(text)}</i>`).join("")}</p>`
    + `<ol class="pace-cars trend-tyres">${tyres.map(tyre =>
      `<li${tyre === mean ? ' class="mean"' : ""} style="--car:${colours[tyre.wheel]}">${tyre === mean ? "Ø" : esc(tyre.wheel)}`
      + `<b>${esc(figure(tyre))}</b></li>`).join("")}</ol>`;
}
let gripShown = "", gripScreen = null, airShown = "";
function drawTyreTrends(state) {
  const me = state?.me, grip = me?.grip_trend, air = me?.air_trend;
  if (grip) {
    const screen = $("grip-screen"), stamp = JSON.stringify([grip,T.lang]);
    // The panel of the grip is built again for a guest who was made to wait: its screen is another one.
    if (stamp !== gripShown || screen !== gripScreen) {
      gripShown = stamp;
      gripScreen = screen;
      const trend = grip.trend, known = Number.isFinite(trend);
      updateText($("grip-laps"),grip.count ? grip.count+" "+lapUnit(grip.count) : "");
      updateMarkup(screen,`<p class="pace-trend" title="${esc(say("me_change"))}">${esc(say("pace_trend"))}`
        + `<b class="${known ? tone(trend,false) : ""}">`
        + `${known ? esc(say("me_per_lap",{change:percentage(decimal(signed(trend,1,"±")))})) : "—"}</b></p>`
        + trendScreen(grip,TREND.behind,tyre => String(Math.round(tyre.last))));
    }
  }
  if (air) {
    // Beside the lines, the air of now: it moves a degree or two along a lap.
    const now = Object.fromEntries((me.tyres ?? []).map(wheel => [wheel.corner,wheel.temp_c]));
    const stamp = JSON.stringify([air,now,T.lang]);
    if (stamp !== airShown) {
      airShown = stamp;
      updateMarkup($("air-screen"),trendScreen(air,TREND.wheels,tyre => degrees(now[tyre.wheel] ?? tyre.last)));
    }
  }
}
""".replace(
    "__TREND__",
    json.dumps({"mean": MEAN, "behind": TREND_COLOURS, "wheels": WHEEL_DARK_COLORS}),
)
