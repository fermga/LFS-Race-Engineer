"""The grip on the engineer's page: the four tyres of the overlay, beside how they go.

The page draws the shapes of :mod:`lfs_telemetry.signs`, which the driver's
overlay draws too, so that both people talk about the same signs. Beside the
tyres is the picture of their grip lap after lap (:mod:`.observer_trends`).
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
  #wheels { container: wheels / inline-size;
    display: flex; flex-direction: column; gap: 5px; }
  /* The four tyres, and beside them how their grip goes lap after lap. */
  .grip-panel { flex: 1; display: grid; gap: 8px; align-items: stretch;
    grid-template-columns: clamp(92px, 27cqw, 128px) minmax(0, 1fr); }
  .wheel-plan { display: grid; min-height: clamp(108px, min(31cqw, var(--dial-room, 100vh)), 150px); }
  .wheel-plan svg.grip { grid-area: 1 / 1; width: 100%; height: 0; min-height: 100%;
    align-self: center; stroke: none; }
  @container wheels (max-width: 280px) {
    .grip-panel { grid-template-columns: minmax(0, 1fr); }
    .wheel-plan { justify-self: center; width: 128px; }
  }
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
  #dash-warnings { grid-area: 1 / 1; z-index: 1; display: grid;
    align-self: center; justify-self: center; justify-items: center; gap: 2px; }
  .dash-lamp { display: grid; place-items: center; width: clamp(23px, 11cqw, 29px);
    height: 22px; background: #382917; color: #ffc062; border: 1px solid #aa7339;
    border-radius: 5px; box-shadow: 0 0 0 1px #121a22; }
  .dash-lamp svg { width: 100%; height: 18px; stroke-width: 2; }
  .dash-lamp:is(.engine_severe,.oil_warn,.battery) {
    background: #431e27; color: #ff9292; border-color: #b35460; }
  .dash-lamp.engine_severe { background: #b7283a; color: #fff; border-color: #ff9292; }
  /* Which end and which side run warmer, under the picture of the air. */
  #tyre-balance { min-height: 1.3em; text-align: center; color: var(--dim);
    font: 600 13px/1.3 var(--font); }
  #driver.offline .wheel-plan { opacity: .6; }
  /* The pilot lamps of the overlay: the two flags and the pit limiter beside the observed
     car, the yellow flag in the header for everybody. Dark, the lens keeps a trace of its colour. */
  .flag-lamps { display: flex; gap: 6px; }
  .flag-lamp { flex: none; box-sizing: border-box; width: 24px; height: 24px; border-radius: 50%;
    border: 3px solid transparent; box-shadow: 0 0 0 1px #121216;
    background: var(--lens) padding-box,
      linear-gradient(140deg, #d6dae2, #686a6e 50%, #2d2d2f) border-box; }
  .flag-lamp.blue { --lens: radial-gradient(circle at 50% 38%, #192e5a, #0b152a 72%); }
  .flag-lamp.yellow { --lens: radial-gradient(circle at 50% 38%, #625517, #2e270b 72%); }
  .flag-lamp.limiter { --lens: radial-gradient(circle at 50% 38%, #623700, #2e1a00 72%); }
  #driver:not(.offline) .flag-lamp.blue.on { box-shadow: 0 0 0 1px #121216, 0 0 9px 3px #4078ebaa;
    --lens: radial-gradient(circle at 50% 38%, #a7c4ff, #4078eb 42%, #4078eb 58%, #315cb5 75%); }
  :is(.flag,#driver:not(.offline)) .flag-lamp.yellow.on { box-shadow: 0 0 0 1px #121216, 0 0 9px 3px #ffdc3caa;
    --lens: radial-gradient(circle at 50% 38%, #fff3bb, #ffdc3c 42%, #ffdc3c 58%, #c4a92e 75%); }
  #driver:not(.offline) .flag-lamp.limiter.on:not(.flash), #driver:not(.offline,.unlit) .flag-lamp.limiter.on {
    box-shadow: 0 0 0 1px #121216, 0 0 9px 3px #ff9000aa;
    --lens: radial-gradient(circle at 50% 38%, #ffd08a, #ff9000 42%, #ff9000 58%, #c46f00 75%); }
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
function pilotLamp(kind, lit, text) {
  const label = esc(text);
  return `<span class="flag-lamp ${kind}${lit ? " on" : ""}" role="img" title="${label}"`
    + ` aria-label="${label}" aria-hidden="${!lit}"></span>`;
}
const flagLamp = (kind, lit) => pilotLamp(kind, lit, say("me_" + kind));
// The flags LFS shows this driver, and the pit limiter.
function pilotLamps(state, r) {
  return '<div class="flag-lamps">' + flagLamp("blue", !!r.blue)
    + flagLamp("yellow", state.flags?.yellow?.length > 0) + limiterLamp(state) + "</div>";
}

// The picture is fixed. Keep its tyres across frames so a change of speed
// or position never rebuilds them.
const WHEEL_CORNERS = "FL FR RL RR".split(" ");
const TYRE_EVENTS = "lock spin slide".split(" ");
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
  $("wheels").innerHTML =
    `<h3>${esc(say("me_grip"))} <span id="grip-laps"></span></h3>`
    + `<div class="grip-panel"><div class="wheel-plan">${carPicture()}`
    + '<div id="dash-warnings" aria-live="polite"></div></div>'
    + '<div class="screen trend-screen" id="grip-screen"></div></div>';
  return WHEEL_CORNERS.map(corner => ({
    corner, tyre: $("tyre-" + corner), level: $("level-" + corner), lights: $("lights-" + corner),
    name: $("grip-" + corner), grip: null, shown: "", lit: ""
  }));
}

// How warm the tyres run is drawn sector by sector (observer_trends.py). Under that
// picture, which end and which side run warmer: by the means of the last whole laps
// once there are any, which stay still along the lap, and by the air of now until then.
const degrees = value => Number.isFinite(value) ? Math.round(value) + "°" : "—";
function drawTyreBalance(me) {
  const laps = me.tyre_laps > 0 ? me.tyre_laps : 0, warm = {};
  for (const corner of WHEEL_CORNERS) {
    const {temp_c, mean_c} = me.tyres?.find(w => w.corner === corner) ?? {};
    warm[corner] = laps ? mean_c : temp_c;
  }
  const {FL, FR, RL, RR} = warm;
  const warmer = (difference, more, less) => {
    const gap = Math.round(Math.abs(difference) / 2);
    return gap ? [say("me_" + (difference > 0 ? more : less), {change: "+" + gap + "°"})] : [];
  };
  const uneven = [FL, FR, RL, RR].every(Number.isFinite)
    ? [...warmer(FL + FR - RL - RR, "front", "rear"), ...warmer(FL + RL - FR - RR, "left", "right")] : [];
  updateText($("tyre-balance"), uneven.length ? (laps ? "Ø " : "") + uneven.join(" · ") : "");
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
  drawTyreBalance(me);
  for (const view of wheelViews) {
    const wheel = me.tyres?.find(w => w.corner === view.corner);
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
            # The screen beside them names each tyre, so there is no car between
            # them and they are closer than on the overlay.
            "picture": (156, 180),
            "tyre": signs.TYRE,
            "axle": (42, signs.AXLE[1]),
            "shape": signs.TYRE_SHAPE,
            "tread": signs.TYRE_GROOVES + signs.TYRE_CUTS,
            "levels": signs.GRIP_LEVELS,
        }
    ),
)
