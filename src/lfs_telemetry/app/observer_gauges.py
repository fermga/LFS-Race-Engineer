"""The dials with a needle on the engineer's page, as the overlay draws them in the car.

Speed and revs have a round one, and the two differences against the best lap
half a dial each. Their measures and their scales come from
:mod:`lfs_telemetry.signs`, which the overlay uses too. The driver sets where
the scales end, so they arrive with the readings.
"""

from __future__ import annotations

import json
from typing import Any

from .. import signs
from ..appearance import RACE_CLOCK, RACE_DISPLAY

_ROUND = ("speed", "revs")
_HALF = ("delta-time", "delta-speed")


def dash_config(
    delta_ms: float = signs.DELTA_SCALE_MS,
    rev_limit_rpm: float = signs.REV_LIMIT_RPM,
    pit_limit_kmh: float = signs.PIT_LIMIT_KMH,
    speed_kmh: float = signs.SPEED_SCALE_KMH,
) -> dict[str, Any]:
    """The limits and scales the driver set in the overlay, for the page."""
    return {
        "pit_limit_kmh": pit_limit_kmh,
        "scales": {
            "speed": signs.speed_scale(speed_kmh),
            "revs": signs.rev_scale(rev_limit_rpm),
            "delta-time": signs.difference_scale(delta_ms / 1000.0, less_is_better=True),
            "delta-speed": signs.difference_scale(
                signs.SPEED_DELTA_SCALE_KMH, less_is_better=False
            ),
        },
    }


def _outline(reach: float) -> str:
    """The face, *reach* from the centre: half a circle on a low foot."""
    foot, corner = reach - 98 + signs.GAUGE.half_foot, 7
    return (
        f"M{-reach} 0A{reach} {reach} 0 0 1 {reach} 0V{foot - corner}Q{reach} {foot} "
        f"{reach - corner} {foot}H{corner - reach}Q{-reach} {foot} {-reach} {foot - corner}Z"
    )


def gauge(key: str, *, legend: str = "", unit: str = "") -> str:
    """The parts of a dial that never change. The page writes the scale and the reading."""
    half, spec = key in _HALF, signs.GAUGE
    high = 98 + spec.half_foot if half else 196
    face, ring = (
        f'<path class="{name}" d="{_outline(reach)}"/>'
        if half
        else f'<circle class="{name}" r="{reach}"/>'
        for name, reach in (("face", 97.5), ("ring", 96))
    )
    start = -spec.half_needle_from if half else 0
    needle = f"M-2.8 {start:g}L-1 {-spec.tip:g}L1 {-spec.tip:g}L2.8 {start:g}Z"
    # What a figure is made of has its place, so that no digit moves another.
    figure = f'<text class="figure" id="figure-{key}" y="{10.94 if half else 78.33}"></text>'
    if unit:
        figure += f'<text class="unit" x="{_UNIT_AT[key]}" y="10.94">{unit}</text>'
    if legend:
        figure += f'<text class="legend" y="-23.57">{legend}</text>'
    hub = "" if half else f'<circle class="hub" r="{spec.hub:g}" fill="url(#hub-{key})"/>'
    name = "" if half else f'<title id="name-{key}"></title>'
    return f"""
          <svg class="gauge{" half" if half else ""}" id="gauge-{key}" viewBox="-98 -98 196 {high:g}"
               role="img" aria-labelledby="name-{key} figure-{key}">{name}
            <linearGradient id="metal-{key}" gradientUnits="userSpaceOnUse" x1="-18" y1="-54" x2="18" y2="54">
              <stop stop-color="#d6dae2"/><stop offset=".5" stop-color="#686a6e"/><stop offset="1" stop-color="#2d2d2f"/>
            </linearGradient>
            <radialGradient id="hub-{key}" gradientUnits="userSpaceOnUse" cx="0" cy="0" r="9" fx="-2" fy="-4">
              <stop stop-color="#8f9197"/><stop offset="1" stop-color="#414244"/>
            </radialGradient>
            {face}<g stroke="url(#metal-{key})">{ring}</g>
            <g id="scale-{key}"></g>{figure}
            <path class="needle" id="needle-{key}" d="{needle}"/>
            <g id="numbers-{key}"></g>{hub}
          </svg>"""


# Where the figure of a difference ends and its unit starts: both are centred
# together, with room for the widest figure.
_FIGURE_TO = {"delta-time": 15.2, "delta-speed": 1.9}
_UNIT_AT = {key: round(edge + 2.6, 1) for key, edge in _FIGURE_TO.items()}

GAUGE_STYLE = """
  /* Dark on every skin, with the letters of the overlay. */
  .gauge { display:block; width:100%; height:auto; stroke:none; font:600 14.67px/1 "__RACE__",var(--figures);
    font-variant-numeric:tabular-nums; text-anchor:middle; }
  .gauge :is(.face) { fill:#0f0f12; }
  .gauge .ring { fill:none; stroke-width:3; }
  .gauge text { fill:#f0f0f6; }
  .gauge :is(.legend,.unit) { fill:#aaacb8; font-size:12.67px; }
  .gauge .unit { text-anchor:start; }
  .gauge .figure { font:700 26.67px/1 "__CLOCK__",var(--clock-font); text-anchor:end; }
  .gauge.half .figure { font:700 22.67px/1 "__RACE__",var(--figures); }
  .gauge .zone { fill:none; stroke-width:4; }
  .gauge .tick { stroke:#aaacb8; stroke-width:1.4; stroke-linecap:butt; }
  .gauge .tick.major { stroke:#f0f0f6; stroke-width:2.4; }
  .gauge :is(.zone,.tick).good { stroke:#78e68c; }
  .gauge :is(.zone,.tick).caution { stroke:#ffdc3c; }
  .gauge :is(.zone,.tick).bad { stroke:#ff5050; }
  .gauge[data-tone=good] .figure { fill:#78e68c; }
  .gauge[data-tone=caution] .figure { fill:#ffdc3c; }
  .gauge[data-tone=bad] .figure { fill:#ff5050; }
  .gauge .needle { fill:#ec343e; stroke:#121216; stroke-width:1; }
  .gauge .hub { stroke:#121216; stroke-width:1.2; }
  /* Without a reading there is no needle: on the zero it would be one. */
  .gauge[data-tone=none] :is(.needle,.unit) { display:none; }
  .gauge[data-tone=none] .figure { fill:#80828e; text-anchor:middle; }
""".replace("__RACE__", RACE_DISPLAY).replace("__CLOCK__", RACE_CLOCK)

GAUGE_JS = r"""
// The dials with a needle, with the measures of the overlay. The scales come with
// the readings, because the driver sets them, and are drawn again when they change.
const GAUGE = __GAUGE__, gauges = {};
function onGauge(turn,reach) {
  const at = turn*Math.PI/180;
  return [reach*Math.sin(at),-reach*Math.cos(at)].map(v => Number(v.toFixed(2)));
}
function gaugeTurn(key,value) {
  const [low,high] = gauges[key].scale;
  return (Math.max(0,Math.min(1,(value-low)/(high-low)))-.5)*GAUGE.sweep[key];
}
function drawScale(key,scale) {
  const stamp = JSON.stringify(scale);
  if (gauges[key]?.stamp === stamp) return;
  const [low,high,step,parts,zones] = scale, half = key in GAUGE.figure_to;
  // Digits stay where they are when the figure gets one more.
  const digits = key === "revs" ? high < 10 ? 4 : 5 : 3;
  gauges[key] = {stamp,scale,edge:GAUGE.figure_to[key] ?? digits*GAUGE.clock_digit/2};
  const spot = (value,reach) => onGauge(gaugeTurn(key,value),reach).join(" ");
  let marks = zones.map(([from,to,tone]) => `<path class="zone ${tone}" d="M${spot(from,GAUGE.zone)}`
    + `A${GAUGE.zone} ${GAUGE.zone} 0 0 1 ${spot(to,GAUGE.zone)}"/>`).join(""), numbers = "";
  for (let n=0; n <= Math.floor((high-low)/step*parts+1e-6); n++) {
    const value = low+n*step/parts, major = n%parts === 0;
    // From the start of a coloured stretch on, the marks have its colour.
    const tone = half ? "" : zones.reduce((seen,[from,,name]) => value >= from ? " "+name : seen,"");
    marks += `<path class="tick${major ? " major" : ""}${tone}" d="M${spot(value,GAUGE.tick_out)}`
      + `L${spot(value,major ? GAUGE.tick_in : GAUGE.half_tick_in)}"/>`;
    if (!major) continue;
    // The same air between mark and number all round, however wide the number is.
    const text = String(Number(Math.abs(value).toFixed(3))), size = GAUGE.number_px[key] ?? GAUGE.number_px.rest;
    const wide = [...text].reduce((sum,c) => sum+(c === "." ? .21 : .53),0), turn = gaugeTurn(key,value);
    const [aside,up] = onGauge(turn,1).map(Math.abs);
    const [x,y] = onGauge(turn,GAUGE.numbers_out-size*(aside*wide+up*.7)/2);
    numbers += `<text x="${x}" y="${Number((y+.35*size).toFixed(2))}"`
      + (size === GAUGE.number_px.rest ? "" : ` font-size="${size}"`) + `>${decimal(text)}</text>`;
  }
  updateMarkup($("scale-"+key),marks);
  updateMarkup($("numbers-"+key),numbers);
  delete $("gauge-"+key).dataset.tone;
}
// The figure that is read, in its *tone*. Without one there is a dash and no needle.
function drawFigure(key,text,tone = "") {
  const dial = $("gauge-"+key), figure = $("figure-"+key), look = text == null ? "none" : tone;
  updateText(figure,text ?? "—");
  if (dial.dataset.tone === look) return;
  dial.dataset.tone = look;
  figure.setAttribute("x",text == null ? 0 : gauges[key].edge);
}
// A tenth of a degree is an eighth of a pixel at the tip of the largest dial.
const turnNeedle = (key,value) =>
  transformed($("needle-"+key),"rotate("+gaugeTurn(key,value).toFixed(1)+"deg)");
""".replace(
    "__GAUGE__",
    json.dumps(
        {
            "sweep": dict.fromkeys(_ROUND, signs.GAUGE.sweep)
            | dict.fromkeys(_HALF, signs.GAUGE.half_sweep),
            "zone": signs.GAUGE.zone,
            "tick_out": signs.GAUGE.tick_out,
            "tick_in": signs.GAUGE.tick_in,
            "half_tick_in": signs.GAUGE.half_tick_in,
            "numbers_out": signs.GAUGE.numbers_out,
            "number_px": {"revs": 18.67, "rest": 14.67},
            "clock_digit": 17.33,
            "figure_to": _FIGURE_TO,
        }
    ),
)
