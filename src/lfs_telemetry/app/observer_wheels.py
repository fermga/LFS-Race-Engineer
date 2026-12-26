"""The car on the engineer's page: the grip picture of the overlay, with its readings.

The page draws the shapes of :mod:`lfs_telemetry.signs`, which the driver's
overlay draws too, so that both people talk about the same signs.
"""

from __future__ import annotations

import json

from .. import signs

WHEELS_STYLE = r"""
  /* The signs of the overlay, in the colour of the text around them. */
  :root { --sign-back:#121216; }
  :root[data-mode="light"] { --sign-back:#fff; }
  svg.sign { stroke:none; }
  .sign-back { fill:var(--sign-back); stroke:none; }
  .sign-solid { fill:currentColor; stroke:none; }
  .sign-line { fill:none; stroke:currentColor; }
  .wheels { container: wheels / inline-size;
    display: flex; flex-direction: column; gap: 8px; }
  /* Over and under the car, the readings leave it the whole width. */
  .wheel-plan { flex: 1; display: grid; align-items: stretch; gap: 7px 5px;
    grid-template: auto 1fr auto / 1fr 1fr; }
  .wheel-plan svg.grip { grid-area: 2 / 1 / 3 / 3; width: 100%; height: 100%;
    align-self: center; max-height: clamp(165px, 58cqw, 215px); stroke: none; }
  .car-body { fill: var(--dim); fill-opacity: .16; stroke: var(--dim); stroke-width: 1.4; }
  .car-glass { fill: #121216; fill-opacity: .67; }
  /* A tyre is dark rubber on every skin, and its colours are those of the overlay. */
  .tyre { --level: #80828e; color: #121216; }
  .tyre[data-level=good] { --level: #78e68c; }
  .tyre[data-level=near] { --level: #ffdc3c; }
  .tyre[data-level=past] { --level: #ff9632; }
  .tyre[data-level=far] { --level: #ff5050; }
  .tyre-rubber { fill: #2e2f38; stroke: #121216; stroke-width: 6; paint-order: stroke; }
  .tyre-level { fill: var(--level); transform-origin: 0 36px; }
  .tyre-tread { stroke: #121216; stroke-width: 1.8; stroke-opacity: .8; stroke-linecap: butt; }
  .tyre-rim { stroke: var(--level); stroke-width: 2.2; }
  /* Empty, a tyre has nothing but its outline to say so. */
  .tyre[data-level=far] .tyre-rim { stroke-width: 3.6; }
  .tyre-edge { stroke: #121216; stroke-width: 5; }
  .tyre-seam { stroke: #121216; stroke-width: 2.8; stroke-linecap: butt; }
  .lamp .lock { stop-color: #9c0a22; }
  .lamp .spin { stop-color: #ffffff; }
  .lamp .slide { stop-color: #33bbfd; }
  /* Dark red gives little light of its own: it takes the red of an empty tyre. */
  .glow .lock { stop-color: #ff5050; }
  .glow .spin { stop-color: #ffffff; }
  .glow .slide { stop-color: #33bbfd; }
  @media (prefers-reduced-motion:no-preference) {
    .tyre-level { transition: transform 90ms linear; }
  }
  #dash-warnings { grid-area: 2 / 1 / 3 / 3; z-index: 1; display: grid;
    align-self: center; justify-self: center; justify-items: center; gap: 2px; }
  .dash-lamp { display: grid; place-items: center; width: clamp(23px, 11cqw, 29px);
    height: 22px; background: #382917; color: #ffc062; border: 1px solid #aa7339;
    border-radius: 5px; box-shadow: 0 0 0 1px #121a22; }
  .dash-lamp svg { width: 100%; height: 18px; stroke-width: 2; }
  .dash-lamp:is(.engine_severe,.oil_warn,.battery) {
    background: #431e27; color: #ff9292; border-color: #b35460; }
  .dash-lamp.engine_severe { background: #b7283a; color: #fff; border-color: #ff9292; }
  .corner { padding: 4px 6px; border-radius: 7px; background: var(--panel);
    display: grid; align-content: center; }
  .corner:nth-of-type(n+4) { grid-row: 3; }
  .wheel-readings { display: grid; grid-template-columns: auto 1fr auto; align-items: baseline;
    column-gap: 3px; color: var(--dim); font: 600 clamp(12px,4.4cqw,15px)/1.2 var(--figures); }
  .wheel-id { font: 650 12px var(--font); color: var(--dim); }
  .temperature { white-space: nowrap; justify-self: center; }
  .air { font: 700 clamp(18px,7.2cqw,24px)/1.1 var(--figures); color: var(--text);
    white-space: nowrap; letter-spacing: -.03em; }
  /* Reserve the same narrow slot even when empty. No animation or tile recolouring. */
  .thermal { display: inline-block; width: 8px; margin-right: -8px; text-align: center;
    font: 600 12px/1 var(--font); vertical-align: 1px; }
  .wheels .up { color: #e8ad77; }
  .wheels .down { color: #8ebfe3; }
  #driver.offline .wheel-plan { opacity: .6; }
  @container wheels (max-width: 210px) {
    .corner { padding-inline: 4px; }
    .wheel-id, .wheel-readings { font-size: 11px; }
  }
  /* The pilot lamps of the overlay: both beside the observed car, the yellow one
     in the header for everybody. Dark, the lens keeps a trace of its colour. */
  .flag-lamps { display: flex; gap: 6px; }
  .flag-lamp { flex: none; box-sizing: border-box; width: 24px; height: 24px; border-radius: 50%;
    border: 3px solid transparent; box-shadow: 0 0 0 1px #121216;
    background: var(--lens) padding-box,
      linear-gradient(140deg, #d6dae2, #686a6e 50%, #2d2d2f) border-box; }
  .flag-lamp.blue { --lens: radial-gradient(circle at 50% 38%, #192e5a, #0b152a 72%); }
  .flag-lamp.yellow { --lens: radial-gradient(circle at 50% 38%, #625517, #2e270b 72%); }
  #driver:not(.offline) .flag-lamp.blue.on { box-shadow: 0 0 0 1px #121216, 0 0 9px 3px #4078ebaa;
    --lens: radial-gradient(circle at 50% 38%, #a7c4ff, #4078eb 42%, #4078eb 58%, #315cb5 75%); }
  :is(.flag,#driver:not(.offline)) .flag-lamp.yellow.on { box-shadow: 0 0 0 1px #121216, 0 0 9px 3px #ffdc3caa;
    --lens: radial-gradient(circle at 50% 38%, #fff3bb, #ffdc3c 42%, #ffdc3c 58%, #c4a92e 75%); }
"""

WHEELS_JS = r"""
const SIGNS = __SIGNS__, GRIP = __GRIP__;
function signArt(name) {
  const {solid, lines, line, back} = SIGNS[name];
  return (back ? `<path class="sign-back" d="${back}"/>` : "")
    + (solid ? `<path class="sign-solid" d="${solid}"/>` : "")
    + (lines ? `<path class="sign-line" stroke-width="${line}" d="${lines}"/>` : "");
}
// The text beside a sign already says what it stands for.
const signIcon = name =>
  `<svg class="sign" aria-hidden="true" viewBox="${SIGNS[name].box.join(" ")}">${signArt(name)}</svg>`;

// Always in the same place, and dark when there is no flag.
function flagLamp(kind, lit) {
  const label = esc(say("me_" + kind));
  return `<span class="flag-lamp ${kind}${lit ? " on" : ""}" role="img" title="${label}"`
    + ` aria-label="${label}" aria-hidden="${!lit}"></span>`;
}
// The flags LFS shows this driver.
function flagLamps(state, r) {
  return '<div class="flag-lamps">' + flagLamp("blue", !!r.blue)
    + flagLamp("yellow", state.flags?.yellow?.length > 0) + "</div>";
}

// The picture is fixed. Keep its tyres and the four readouts across frames
// so a change of speed or position never rebuilds the car.
const WHEEL_CORNERS = "FL FR RL RR".split(" ");
const TYRE_EVENTS = "lock spin slide".split(" ");
const THERMAL_MS = 2000;
let wheelViews = null, tyreOwner = null;

function carPicture() {
  const [wide, high] = GRIP.picture, [width, length] = GRIP.tyre;
  const tyre = (corner, i) => {
    const x = GRIP.axle[0] * (i % 2 ? 1 : -1), y = GRIP.axle[1] * (i < 2 ? -1 : 1);
    return `<g class="tyre" id="tyre-${corner}" role="img" transform="translate(${x} ${y})">
      <title id="grip-${corner}"></title>
      <path class="tyre-rubber" d="${GRIP.shape}"/>
      <g clip-path="url(#tyre-shape)"><rect class="tyre-level" id="level-${corner}"
        x="${-width / 2}" y="${-length / 2}" width="${width}" height="${length}"/></g>
      <path class="tyre-tread" d="${GRIP.tread}"/>
      <g id="lights-${corner}"></g>
      <path class="tyre-rim" d="${GRIP.shape}"/></g>`;
  };
  return `<svg class="grip" viewBox="${-wide / 2} ${-high / 2} ${wide} ${high}">
    <clipPath id="tyre-shape"><path d="${GRIP.shape}"/></clipPath>
    <path class="car-body" d="${GRIP.body}"/><path class="car-glass" d="${GRIP.glass}"/>
    ${WHEEL_CORNERS.map(tyre).join("")}</svg>`;
}

// A tyre that locks, spins or slides lights up whole. Two of them at once
// share it, one under the other.
function tyreLights(corner, events) {
  const [width, length] = GRIP.tyre, part = length / events.length;
  const bands = id => `<linearGradient class="${id}" id="${id}-${corner}"
    gradientUnits="userSpaceOnUse" x1="0" x2="0" y1="${-length / 2}" y2="${length / 2}">`
    + events.map((kind, i) => [i, i + 1].map(edge =>
      `<stop class="${kind}" offset="${edge / events.length}"/>`).join("")).join("") + "</linearGradient>";
  const glow = [[17, .10], [12, .16], [8, .26]].map(([line, alpha]) =>
    `<path stroke="url(#glow-${corner})" stroke-width="${line}" stroke-opacity="${alpha}" d="${GRIP.shape}"/>`);
  const signs = events.map((kind, i) => {
    const [x, y, w, h] = SIGNS[kind].box, top = i * part - length / 2;
    const margin = 0.22 * Math.min(width, part);
    const scale = Math.min((width - margin) / w, (part - margin) / h);
    const left = -(x + w / 2) * scale, down = top + part / 2 - (y + h / 2) * scale;
    return (i ? `<path class="tyre-seam" d="M${-width / 2} ${top}L${width / 2} ${top}"/>` : "")
      + `<g transform="translate(${left} ${down}) scale(${scale})">${signArt(kind)}</g>`;
  });
  return bands("glow") + bands("lamp") + glow.join("") + `<path class="tyre-edge" d="${GRIP.shape}"/>`
    + `<path fill="url(#lamp-${corner})" d="${GRIP.shape}"/>` + signs.join("");
}

const ENGINE_ICON = '<path d="M1 7V15M1 11H4M4 5H8L10 3H16L18 6H20V9L23 7V17L20 15V18H9L6 15H4Z"/>';
const WARNING_ICONS = {
  engine: ENGINE_ICON,
  engine_severe: ENGINE_ICON + '<path d="M13 7V11M13 14v.2" stroke-width="2.6"/>',
  oil_warn: '<path d="M2 5 7 8H12L20 5 14 15H6L2 10ZM9 8V4M6 4H12"/>'
    + '<path d="M21 11Q16 18 21 18Q26 18 21 11" fill="currentColor" stroke="none"/>',
  battery: '<path d="M2 5H22V17H2ZM6 3H9M15 3H18M5 11H9M15 11H19M17 9V13"/>',
  fuel_warn: '<g transform="translate(3 .1) scale(.9)">' + signArt("pump") + "</g>"
};
let warningKey = "";
function drawWarnings(warnings) {
  // These are current dashboard lights, including during a stop. Never
  // time them out or latch them like the short-lived tyre events.
  const key = Array.isArray(warnings) ? warnings.join(" ") : "";
  if (key === warningKey) return;
  warningKey = key;
  $("dash-warnings").innerHTML = !key ? "" : warnings.map(kind => {
    if (!Object.hasOwn(WARNING_ICONS, kind)) return "";
    const label = esc(say("warn_" + kind));
    return `<span class="dash-lamp ${kind}" role="img" title="${label}" aria-label="${label}">`
      + `<svg aria-hidden="true" viewBox="0 0 24 20">${WARNING_ICONS[kind]}</svg></span>`;
  }).join("");
}

function mountWheels() {
  const cell = corner => `<div class="corner" role="group" aria-label="${corner}">
    <div class="wheel-readings"><span class="wheel-id">${corner}</span>
      <span class="temperature" title="${esc(say("me_air"))}"><b class="air" id="air-${corner}">—</b><span
        class="thermal" id="thermal-${corner}"></span></span>
      <span id="heat-${corner}" title="${esc(say("me_heat"))}">—</span>
    </div></div>`;
  $("wheels").innerHTML =
    `<h3>${esc(say("me_car"))} <span>${esc(say("me_tyre_units"))}</span></h3>`
    + `<div class="wheel-plan">${carPicture()}<div id="dash-warnings" aria-live="polite"></div>`
    + WHEEL_CORNERS.map(cell).join("") + "</div>";
  return WHEEL_CORNERS.map(corner => ({
    corner, air: $("air-" + corner), arrow: $("thermal-" + corner), delta: $("heat-" + corner),
    tyre: $("tyre-" + corner), level: $("level-" + corner), lights: $("lights-" + corner),
    name: $("grip-" + corner), timer: null, reading: null, atLine: null, grip: null, shown: "", lit: ""
  }));
}

function clearArrow(view) {
  if (view.timer !== null) {
    clearTimeout(view.timer);
    view.timer = null;
    view.arrow.textContent = "";
  }
}

// A tyre is as full as the share of its contact patch that still grips.
function updateTyre(view, grip, active) {
  const pct = grip == null ? null : Math.round(grip);
  const events = TYRE_EVENTS.filter(kind => active?.includes(kind)), lit = events.join(" ");
  if (view.lit !== lit) {
    view.lit = lit;
    view.lights.innerHTML = lit && tyreLights(view.corner, events);
  }
  const shown = pct + " " + lit;
  if (view.shown === shown) return;
  view.shown = shown;
  const colour = Object.keys(GRIP.levels).find(name =>
    pct != null && GRIP.levels[name][0] <= pct && pct <= GRIP.levels[name][1]);
  view.tyre.setAttribute("data-level", colour ?? "none");
  view.level.style.transform = `scaleY(${(pct ?? 0) / 100})`;
  view.name.textContent = view.corner + " · " + (events.map(kind => say("me_" + kind)).join(" · ")
    || (pct == null ? say("me_no_grip") : say("me_grip") + " " + percent(pct, 0)));
}

function resetWheels() {
  tyreOwner = null;
  drawWarnings(null);
  if (!wheelViews) return;
  for (const view of wheelViews) {
    clearArrow(view);
    view.grip = null;
    updateTyre(view, null, null);
  }
}

function drawWheels(state, me, r) {
  if (!wheelViews) wheelViews = mountWheels();
  const now = performance.now();
  const owner = {id:r.plid, stint:stintKey(r), track:state.session.track, mode:state.session.mode,
                 epoch:state.session.epoch, lap:r.lap, stops:r.stops, pit:r.pit, seen:now};
  const old = tyreOwner;
  const continuous = state.live && old && old.id === owner.id && old.stint === owner.stint
    && old.track === owner.track && old.mode === owner.mode && old.epoch === owner.epoch
    && old.stops === owner.stops && old.pit === owner.pit && !(owner.lap < old.lap)
    && now - old.seen < LOST_MS;
  if (!continuous) resetWheels();
  tyreOwner = state.live ? owner : null;
  drawWarnings(state.live ? me.warnings : null);
  for (const view of wheelViews) {
    const wheel = me.tyres?.find(w => w.corner === view.corner);
    const value = Number.isFinite(wheel?.temp_c) ? Math.round(wheel.temp_c) : null;
    if (value !== view.reading) {
      clearArrow(view);
      // The number updates immediately. Only the small arrow times out.
      view.air.textContent = value == null ? "—" : value + "°";
      if (continuous && value != null && view.reading != null) {
        const rise = value > view.reading;
        view.arrow.className = "thermal " + (rise ? "up" : "down");
        view.arrow.textContent = rise ? "↑" : "↓";
        view.timer = setTimeout(() => clearArrow(view), THERMAL_MS);
      }
      view.reading = value;
    }
    const change = Number.isFinite(wheel?.delta_c) ? wheel.delta_c : null;
    if (change !== view.atLine) {
      view.delta.className = change > 0 ? "up" : change < 0 ? "down" : "";
      view.delta.textContent = change == null ? "—" : signed(change, 0) + "°";
      view.atLine = change;
    }
    // The level follows the tyre within two readings, as on the overlay.
    const grip = state.live && Number.isFinite(wheel?.grip_pct) ? wheel.grip_pct : null;
    view.grip = grip == null || view.grip == null ? grip : (view.grip + grip) / 2;
    updateTyre(view, view.grip, state.live && Array.isArray(wheel?.active) ? wheel.active : null);
  }
}
""".replace(
    "__SIGNS__", json.dumps({name: sign._asdict() for name, sign in signs.SIGNS.items()})
).replace(
    "__GRIP__",
    json.dumps(
        {
            "picture": signs.GRIP_PICTURE,
            "body": signs.CAR_BODY,
            "glass": signs.CAR_GLASS + signs.CAR_REAR_GLASS,
            "tyre": signs.TYRE,
            "axle": signs.AXLE,
            "shape": signs.TYRE_SHAPE,
            "tread": signs.TYRE_GROOVES + signs.TYRE_CUTS,
            "levels": signs.GRIP_LEVELS,
        }
    ),
)
