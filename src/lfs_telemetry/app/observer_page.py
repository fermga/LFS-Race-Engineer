"""The page of the observer: one HTML document, served as it is.

Kept as a string in a module, not as a data file, so that it is in every
install and in the Windows build without a packaging rule of its own. It
uses the local typefaces served alongside the page. Every text
that comes from the game (the names of the drivers) is escaped before it
is put into the document. It asks the server that sent it for four
timing documents. It reads ``strings.json`` when it opens, ``state.json``
ten times a second, ``track.json`` on a track change and ``events.json``
when the history changes. Studio can share just the game window with a
paired viewer. The optional browser picker runs on loopback only. All
its texts come from ``strings.json``, in the language of the application.

What it shows: the flag of the track (clear, yellow, chequered), the
classification with who has just gained or lost a place, active penalties
and live sector times, the observed driver (gear, speed, pace, sectors,
tyre grip, pedals, the cars around on the track and fuel strategy) and the
map with each car's position, heading and pit-lane status. The observed car
stays green throughout the session.

Overview is one page for spectators and engineers alike: the standings, up to
four marked drivers with a card each, the LFS picture and the circuit. The picture
and the circuit can be enlarged and brought back. Engineer needs local driver
telemetry and is the only other tab. It keeps the marked drivers beside the
observed car. Compact screens show one thing at a time, so there the circuit has
a tab of its own.
"""

from __future__ import annotations

import json

from ..appearance import SKINS
from ..signs import CAR_ARROW, CAR_POINTS, CAR_RADIUS
from ..telemetry.map_markers import MAP_ARROW_HEX, MAP_PODIUM_HEX
from ..telemetry.map_style import MAP_STYLE
from .observer_appearance import CUSTOM_COLOURS, CUSTOM_PROPERTIES, OBSERVER_STYLE
from .observer_broadcast import BROADCAST_JS, BROADCAST_LAUNCHER, BROADCAST_PANEL, BROADCAST_STYLE
from .observer_circle import CIRCLE_JS, CIRCLE_PANEL, CIRCLE_STYLE
from .observer_cockpit import COCKPIT_CONTROLS, COCKPIT_DELTAS, COCKPIT_JS, COCKPIT_STYLE
from .observer_dial import DIAL_JS, DIAL_STYLE
from .observer_gauges import GAUGE_JS, GAUGE_STYLE
from .observer_highlights import HIGHLIGHT_SCRIPT, HIGHLIGHT_STYLE, PAIR_COLOURS
from .observer_laps import LAPS_JS, LAPS_PANEL, LAPS_STYLE, LAPS_TAB
from .observer_layers import LAYERS_JS, LAYERS_STYLE, layers_menu
from .observer_line import LINE_JS, LINE_PANEL, LINE_STYLE
from .observer_motion import MOTION_JS
from .observer_peer import PEER_JS
from .observer_pits import PITS_JS, PITS_PANEL, PITS_STYLE
from .observer_radar import RADAR_JS, RADAR_PANEL, RADAR_STYLE
from .observer_screens import SCREENS_JS, SCREENS_PANEL, SCREENS_STYLE
from .observer_trends import TRENDS_JS, TRENDS_PANEL, TRENDS_STYLE
from .observer_video import VIDEO_JS
from .observer_wheels import WHEELS_JS, WHEELS_STYLE

#: The road that a map learns of a track LFS gives none of, from where the cars drive.
#: One stretch for each square of the ground of ``cell_m`` that a car comes into first,
#: drawn ``width_m`` wide: about the room cars take from one lap to the next. A car that
#: is more than ``apart_m`` from where it was a moment ago did not drive there. And
#: ``most`` stretches are enough for any track: after that it learns no more.
DRIVEN_ROAD = {"cell_m": 4.0, "width_m": 8.0, "apart_m": 40.0, "most": 20000}


def _per_slot(template: str) -> str:
    """Generate the card and the menu entry of every driver slot."""
    return "\n".join(template.format(side=side, key=side.lower()) for side in PAIR_COLOURS)


_CARDS = _per_slot(
    """        <article class="side-{key}" id="card-{key}" data-side="{side}" hidden>
          <div class="card-top">
            <button type="button" class="card-driver" id="driver-{key}" aria-controls="rows track-map">
              <b class="card-side" aria-hidden="true">{side}</b><span class="tracked-name" id="name-{key}"></span>
            </button>
            <span id="status-{key}"></span>
            <span class="card-speed" id="speed-{key}"></span>
          </div>
          <div class="card-data" id="body-{key}"></div>
        </article>"""
)
_ACTIONS = _per_slot(
    """  <button type="button" data-action="{side}" class="side-{key}"><b aria-hidden="true">{side}</b><span id="menu-{key}"></span></button>"""
)

PAGE = (
    r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>LFS Race Engineer</title>
<style>
  @font-face {
    font-family: Oxanium; src: url('/Oxanium.ttf') format('truetype');
    font-weight: 200 800; font-display: swap;
  }
  @font-face {
    font-family: "Race Engineer Display"; font-weight: 400 800; font-display: swap;
    src: url('/RaceEngineerDisplay.ttf') format('truetype');
  }
  @font-face {
    font-family: "Race Engineer Clock"; font-weight: 400 800; font-display: swap;
    src: url('/RaceEngineerClock.ttf') format('truetype');
  }
  :root {
    color-scheme: dark;
    --bg: #0b1119; --panel: #121c28; --tile: #1b2939; --line: #2b3c50;
    --text: #f0f5fb; --dim: #acc0d4; --accent: #6dceff; --me: var(--accent);
    --raised: #203348; --active: #183c55; --field: #0f1823; --outline: #415870;
    --pad: clamp(12px,1vw,18px); --radius: 12px; --control: 34px;
    --type: clamp(14px, .3vw + 10px, 16px);
    --good: #78e68c; --bad: #ff7878; --yellow: #ffdc3c; --purple: #d3a6ff;
    --blue-flag:#699dff; --penalty:#ffcb94; --off-course:#44e0de; --retired:#aaacb8;
    --impact:#ff77d5; --wall:#ff9aaf; --object:#ffc9ee; --repair:#c09aff;
    --font: "Segoe UI", system-ui, sans-serif;
    --title-font:var(--font); --figure-font:Oxanium,var(--font); --figures:var(--figure-font);
    --clock-font:var(--figure-font);
    --rule:#243346; --ink-on-accent:#101418; --warn:#ffdc3c;
  }
  * { box-sizing: border-box; }
  [hidden] { display: none !important; }
  html, body { margin: 0; height: 100%; background: var(--bg); color: var(--text);
    overflow: hidden; overscroll-behavior-y: none; }
  main { overscroll-behavior-y: none; }
  /* Some phone browsers test the root scroll offset before dispatching
     touch events. Keep the viewport off that edge while panels scroll. */
  html[data-touch-scroll] { overflow-y: auto; scrollbar-width: none; }
  html[data-touch-scroll]::-webkit-scrollbar { display: none; }
  html[data-touch-scroll]::after { content: ""; display: block; height: calc(100% + 8px);
    pointer-events: none; }
  html[data-touch-scroll] body { position: fixed; inset: 0; width: 100%; }
  html[data-touch-scroll], html[data-touch-scroll] body, html[data-touch-scroll] body * {
    touch-action: pan-x pinch-zoom; }
  body { display: flex; flex-direction: column; font: var(--type)/1.4 var(--font);
    font-variant-numeric: tabular-nums; scrollbar-color: var(--outline) var(--panel); }
  :where(button, select, input, summary, [tabindex]):focus-visible {
    outline: 2px solid var(--accent); outline-offset: -2px; }
  :where(button, select, input, summary) { accent-color: var(--accent); }
  #remote-ended { max-width: 42ch; margin: auto; padding: 28px; text-align: center;
    background: var(--panel); border: 1px solid var(--line); border-radius: 12px; }
  svg { width: 18px; height: 18px; stroke: currentColor; fill: none; stroke-width: 1.8;
    stroke-linejoin: round; stroke-linecap: round; flex-shrink: 0; }
  /* The session sits beside the tabs where both fit, and below them elsewhere.
     Sector or flag updates never move the tabs or the page. */
  header { flex: none; position: relative; z-index: 4; display: flex; align-items: center;
    flex-wrap: wrap; gap: 0 10px; padding: 0 var(--pad); background: var(--panel); }
  .brand { display: grid; grid-template-columns: auto auto; column-gap: 10px; align-items: center;
    font: 750 16px/1.1 var(--figures); padding-right: var(--pad); border-right: 1px solid var(--line); }
  .brand small { font: 650 10px var(--font); text-transform: uppercase; letter-spacing: .16em;
    color: var(--accent); }
  .brand i { font-style: normal; font-weight: 550; color: var(--text); }
  .brand::before { content: ""; grid-row: span 2; width: 19px; height: 29px; margin-inline: 5px;
    transform: skew(-18deg); background: linear-gradient(90deg, #51b8ff 0 25%, transparent 25% 38%,
    #84d9ff 38% 63%, transparent 63% 76%, #dcf4ff 76% 100%); }
  #views { display: flex; align-self: stretch; min-height: clamp(48px,6.2vh,62px); gap: 2px; }
  #views button { display: flex; align-items: center; justify-content: center; gap: 8px;
    font: 600 var(--type) var(--font); color: var(--dim); border: 0; background: none;
    cursor: pointer; padding: 6px clamp(8px,1vw,20px); }
  #views button:disabled { opacity: .5; cursor: default; }
  #views button:enabled:hover { background: var(--tile); color: var(--text); }
  #views button[aria-pressed=true] { color: var(--accent); background: #6dceff0d;
    box-shadow: inset 0 -3px var(--accent); }
  #views svg { width: 19px; height: 19px; }
  #observer-screen { cursor: pointer; width: var(--control); height: var(--control);
    display: grid; place-items: center; color: var(--text); background: transparent;
    border-radius: 7px; border: 1px solid var(--outline); }
  #observer-screen:is(:hover,[aria-pressed=true]) {
    color: var(--accent); border-color: var(--accent); background: var(--active); }
  #observer-screen[aria-pressed=true] .expand, #observer-screen[aria-pressed=false] .shrink { display:none; }
  #screen-error { position: absolute; top: 100%; right: 8px; max-width: calc(100% - 16px);
    padding: 10px 14px; color: var(--text); background: var(--raised); border-radius: 7px;
    box-shadow: 0 6px 18px #0008; }
  .session-strip { display: flex; flex: 1 0 calc(100% + 2 * var(--pad)); align-items: center;
    gap: clamp(12px,1.4vw,25px); margin-inline: calc(-1 * var(--pad)); padding: 7px var(--pad);
    border-top: 1px solid var(--line); background: var(--field); }
  .session-strip:has(#track:empty):has(#mode:empty):has(.laps:empty):has(.fast:empty):has(.flag[hidden]) {
    display:none; }
  .course, .session, .record, .state { display: flex; align-items: center; gap: 10px; min-width: 0; }
  .course, .session { flex-shrink: 0; }
  .track { font: 750 22px/1 var(--figures); overflow-wrap: anywhere; }
  .mode, .state, section h2, #me .k { font-size: 12px; letter-spacing: .055em; text-transform: uppercase;
    color: var(--dim); font-weight: 650; }
  .laps { font: 600 16px/1.3 var(--figures); white-space: nowrap; }
  .laps:empty, .record:has(.fast:empty), .session:has(.laps:empty):has(.flag[hidden]) { display: none; }
  .record { color: var(--purple); font-weight: 600; gap: 8px; overflow-wrap: anywhere; margin-left: auto; }
  .state { margin-left: auto; gap: 8px; padding: 4px; }
  .state::before { content: ""; width: 8px; height: 8px; flex: none; border-radius: 50%;
    background: currentColor; box-shadow: 0 0 0 4px color-mix(in srgb,currentColor 10%,transparent); }
  .state.live { color: var(--good); }
  .state.replay { color: var(--me); }
  .state.paused { color: var(--yellow); }
  .state.lost { color: var(--bad); }
  .state.away { color: #b5cbff; letter-spacing: .025em; }
  /* The image of the menu bar of Studio, at the size it has there. */
  #header-image { flex: none; height: 32px; max-width: 136px; object-fit: contain; }
  /* The yellow lamp of the overlay, with its text beside it. A long list of
     drivers is cut short: it must not push the page down. */
  .flag { display: inline-flex; align-items: center; gap: 8px; min-width: 0; font-size: 12px;
    font-weight: 700; letter-spacing: .03em; white-space: nowrap; }
  .flag.green { color: var(--good); }
  .flag.yellow { color: var(--yellow); }
  .flag .flag-lamp { width: 20px; height: 20px; margin-inline: 3px; }
  .flag .sign { width: 17px; height: 17px; }
  .session:has(.flag.yellow) { flex-shrink: 1; }
  .yellow-drivers { min-width: 0; overflow: hidden; color: var(--text); letter-spacing: normal;
    text-overflow: ellipsis; }
  @media (min-width: 1280px) {
    header { min-height: clamp(48px,6.2vh,62px); }
    .brand { order: -3; }
    #views { order: -2; }
    .session-strip { order: -1; flex: 1 1 0; min-width: 0; margin: 0; padding: 0 4px;
      border: 0; background: none; }
    /* The names of a yellow flag matter more than the record: it gives way first. */
    .record { flex-shrink: 999; }
    .record .fast { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  }
  #progress { flex: none; height: 3px; background: var(--line); }
  #progress-fill { height: 100%; width: 0; background: var(--accent); transition: width .5s linear; }
  @media (prefers-reduced-motion: reduce) { #progress-fill { transition: none; } }
  /* Overview holds everything: the standings over the drivers marked in them,
     beside the picture and the circuit. The other views enlarge one of its
     pieces, or add the observed car, with these same elements. */
  main { flex: 1; min-height: 0; overflow: auto; display: grid;
    --gap: clamp(10px,1vw,18px); gap: var(--gap); padding: var(--gap);
    grid-template-columns: minmax(0,55fr) minmax(0,45fr);
    grid-template-rows: minmax(0,1fr); }
  section, #detail { min-width: 0; min-height: 0; overflow: hidden; display: flex; flex-direction: column;
    background: var(--panel); border: 1px solid var(--line); border-radius: var(--radius); }
  section h2 { display: flex; align-items: center; gap: 9px; flex: none; margin: 0; padding: 12px var(--pad);
    color: var(--text); background: var(--tile); border-bottom: 1px solid var(--line); }
  section h2 svg { color: var(--me); }
  #timing { grid-area: 1 / 1; display: flex; flex-direction: column; gap: var(--gap);
    min-width: 0; min-height: 0; }
  #board { container: board / inline-size; flex: 1; }
  #detail { flex: none; }
  #map { grid-area: 1 / 2; container: map / size; }
  /* LFS camera controls float over the page in use, opened from the header.
     The Monitor docks the same panel. The map keeps its own target.
     Without permission it only explains how to get it, in the Monitor too. */
  main:not([data-director]) #camera-panel { display: none; }
  main[data-director=locked] :is(.camera-body,#camera-auto),
  main:not([data-director=locked]) #camera-locked { display: none; }
  #camera-locked { margin: 0; padding: var(--pad); line-height: 1.5; }
  #camera-panel { align-self: start; max-height: 100%;
    container: camera / inline-size; overflow-y: auto; }
  main[data-director]:not([data-view=broadcast][data-director=open],[data-fullscreen]) #camera-panel:not([hidden]) {
    display: block; position: fixed; z-index: 11; top: var(--director-y,112px);
    left: var(--director-x,auto); right: var(--director-right,14px);
    width: min(430px,calc(100vw - 28px));
    max-height: calc(100dvh - var(--director-y,112px) - 14px);
    box-shadow: 0 12px 36px #000c; }
  main[data-director]:not([data-view=broadcast][data-director=open],[data-fullscreen]) #camera-panel h2 {
    cursor: grab; touch-action: none; user-select: none; }
  /* On a phone it is a sheet along the lower edge, wherever it was left. */
  @media (max-width: 700px) {
    main[data-director]:not([data-view=broadcast][data-director=open],[data-fullscreen]) #camera-panel:not([hidden]) {
      left: 0; right: 0; top: auto; bottom: 0;
      width: auto; max-height: 64dvh; border-radius: 14px 14px 0 0; }
  }
  #view-lfs { color: var(--me); }
  #view-lfs[data-state=locked] { color: var(--dim); }
  #view-lfs:not([data-state=locked]) .lock { display: none; }
  #view-lfs[aria-pressed=true] { border-color: var(--accent); background: var(--active); color: var(--accent); }
  /* The Monitor has its own button for the same controls. */
  body:has(main[data-view=broadcast]) #view-lfs:not([data-state=locked]) { display: none; }
  #camera-panel h2 { padding-block: 9px; }
  #camera-panel button, #camera-driver { border: 1px solid var(--outline); border-radius: 6px;
    background: var(--tile); color: var(--text); font: 600 14px var(--font); padding: 6px 9px;
    cursor: pointer; min-width: 0; min-height: 38px; }
  #camera-driver { background: var(--field); width: 100%; text-overflow: ellipsis; }
  #camera-panel button:enabled:is(:hover,:focus-visible) { border-color: var(--me); }
  #camera-panel button[aria-pressed=true] { border-color: var(--accent); background: var(--active); color: var(--accent); }
  #camera-panel #camera-auto[aria-pressed=true] { color: #89ecb2; background: #16352c; border-color: #58c793; }
  #camera-panel :disabled { opacity: .55; cursor: default; }
  #camera-panel #camera-auto { margin-left: auto; min-width: 68px; min-height: 34px; }
  .camera-body { display: flex; flex-direction: column; min-height: 0; padding: clamp(10px,1vw,16px); }
  .camera-body > :not(#camera-alerts) { flex-shrink: 0; }
  .camera-pick, .camera-alert { display: grid; align-items: center; gap: 10px;
    grid-template-columns: minmax(0,1fr) auto; }
  #camera-speed { font: 700 20px var(--figures); white-space: nowrap; }
  #camera-speed small { font-size: 13px; color: var(--dim); }
  .camera-jumps { display: grid; gap: 5px; grid-template-columns: repeat(3,minmax(0,1fr));
    margin-top: 7px; font-variant-numeric: tabular-nums; }
  #camera-views { display: grid; grid-template-columns: repeat(4,minmax(max-content,1fr));
    gap: 5px; margin-block: 7px 5px; }
  #camera-panel #camera-views button { padding-inline: 7px; font-size: 13px; }
  /* The shots that follow the car: views of ours, beside those of LFS. */
  #camera-shots { display: grid; align-items: center; gap: 4px; margin-bottom: 12px;
    grid-template-columns: max-content repeat(4,minmax(0,1fr)); }
  /* What can be done with the camera beside the track that is on air. */
  #camera-beside { grid-column: 1 / -1; display: grid; gap: 4px;
    grid-template-columns: repeat(2,minmax(0,1fr)); }
  #camera-beside[hidden] { display: none; }
  #camera-hud { display: grid; align-items: center; gap: 4px; margin-bottom: 10px;
    grid-template-columns: max-content repeat(4,minmax(0,1fr)); }
  :is(#camera-hud-title,#camera-shots-title) { color: var(--dim); font-size: 12px; font-weight: 600; }
  #camera-panel :is(#camera-hud,#camera-shots) button { padding-inline: 3px; font-size: 13px; }
  @container camera (width < 365px) {
    #camera-hud, #camera-shots { grid-template-columns: repeat(4,minmax(0,1fr)); }
    :is(#camera-hud-title,#camera-shots-title) { grid-column: 1 / -1; }
  }
  @container camera (width < 302px) {
    #camera-hud, #camera-views { grid-template-columns: repeat(2,minmax(0,1fr)); }
  }
  #camera-alerts { display: grid; grid-auto-rows: max-content; gap: 7px; min-height: 62px;
    overflow-y: auto; overscroll-behavior: contain; scroll-padding-block: 4px; }
  #camera-alerts:empty { display: none; }
  .camera-alert { --tone: var(--me); padding: 8px 9px; border-left: 3px solid var(--tone);
    border-radius: 4px; background: var(--tile); grid-template-columns: minmax(0,1fr) 68px; }
  .camera-alert[data-kind=incident] { --tone: #ff9aaf; }
  .camera-alert[data-kind=track] { --tone: var(--yellow); }
  .camera-alert[data-kind=pit] { --tone: #ffad66; }
  .camera-alert[data-kind=improving] { --tone: #77e6aa; }
  .camera-alert[data-kind=pole] { --tone: #d7a3ff; }
  .camera-alert strong, .camera-alert > div > span { display: block; overflow-wrap: anywhere; }
  .camera-alert strong { font-size: 13px; color: var(--tone); }
  .camera-alert small { display: inline-block; max-width: calc(100% - 6px); color: var(--dim);
    margin-left: 6px; font-weight: 400; }
  .camera-alert .on-air { font-size: 11px; font-weight: 600; background: var(--active); color: var(--accent);
    padding: 1px 5px; border-radius: 4px; white-space: nowrap; }
  #camera-panel .camera-alert button { color: var(--me); border-color: #40799a; }
  #camera-panel :is(button,select,#camera-alerts):focus-visible {
    outline: 2px solid var(--text); outline-offset: -3px; }
  #camera-status, #camera-hint { color: var(--dim); font-size: 13px; overflow-wrap: anywhere;
    border-top: 1px solid var(--line); margin: 10px 0 0; padding-top: 9px; }
  #camera-status { color: var(--text); }
  #camera-status:empty, #camera-status:not(:empty) + #camera-hint { display: none; }
  main[data-view=map] { grid-template-columns: clamp(305px,26vw,465px) minmax(0,1fr); }
  main[data-view=driver] { grid-template-columns: minmax(0,54fr) minmax(0,46fr); }
  main[data-view=driver] #driver { grid-area: 1 / 1; overflow-y: auto; }
  main[data-view=map] #detail, main[data-view=driver] #timing,
  main:not([data-view=driver]) #driver { display: none; }
__LAYERS_STYLE__
__LAPS_STYLE__
  .open-panel { display: inline-flex; gap: 5px; align-items: center; margin-left: auto;
    border: 1px solid var(--outline); background: var(--active); color: var(--accent); padding: 4px 8px;
    font: 600 13px var(--font); cursor: pointer; border-radius: 5px; }
  .open-panel::after { content: ""; height: 6px; width: 6px; margin-right: 2px;
    border: solid currentColor; border-width: 1px 1px 0 0; transform: rotate(45deg); }
  .open-panel:hover, .open-panel:focus-visible { background: var(--raised); border-color: var(--me); }
  #open-next-stop { margin-block: -6px; min-height: 32px; border-color: #40799a; background: var(--active); }
  #open-next-stop:is(:hover,:focus-visible) { border-color: var(--accent); }
  #open-next-stop::after { transform: translateY(-2px) rotate(135deg); margin-left: 2px; }
  #open-next-stop svg { width: 15px; height: 15px; }
  @media (max-width: 430px) {
    #driver h2 { gap: 5px; letter-spacing: .02em; }
    #open-next-stop { padding-inline: 5px; }
    #open-next-stop svg { display: none; }
  }
  @container board (width < 490px) {
    #board .scroll :is(.hide-narrow,.sec) { display:none; }
    #board .scroll :is(th,td):not(.pos) { padding-inline: 5px; }
  }
  @container board (width < 440px) {
    #board:has(.int) .best { display: none; }
    #board .scroll .pos { padding-left: 4px; min-width: 34px; }
    #board.has-grid .scroll .pos { min-width: 55px; padding-right: 28px; }
    #board.has-grid .grid-delta { right: 6px; }
    #board .scroll .name { min-width: 72px; }
    #board .scroll th { font-size: 10px; }
  }
  @media (min-width: 1001px) {
    @container board (width < 355px) {
      main:not([data-view=overview]) #board .scroll .gap { display: none; }
    }
    main[data-view=map] #board .scroll .best { display: table-cell; }
    main[data-view=map] #board:has(.int) .scroll .best { display: none; }
    main[data-view=map] #history { min-height: min(25cqh,230px); }
    main[data-view=map] #session-log { max-height: min(25cqh - 30px,200px); }
  }
  /* Keep the timing columns steady when a position or a penalty changes. */
  #total { margin-left: auto; color: var(--dim); display: inline-flex; gap: 6px; align-items: center;
    font-size: 13px; font-variant-numeric: tabular-nums; }
  #total svg { width: 16px; height: 16px; color: inherit; }
  #timing-columns { display: grid; place-items: center; cursor: pointer;
    flex: none; width: var(--control); height: var(--control); margin-block: -6px;
    padding: 3px; border: 1px solid var(--outline); border-radius: 7px;
    background: var(--panel); color: var(--dim); }
  #timing-columns svg { color: inherit; }
  #timing-columns:hover { border-color: var(--accent); color: var(--accent); }
  #timing-columns[aria-pressed=true] {
    color: var(--accent); background: var(--active); border-color: var(--accent); }
  @media (min-width: 1240px) {
    main:not(.s4)[data-view=overview] #board:not(.all-times) #timing-columns { display: none; }
  }
  @media (min-width: 1340px) {
    main[data-view=overview] #board:not(.all-times) #timing-columns { display: none; }
  }
  /* A narrow timing panel can still expose all columns without hiding the other panels.
     Freeze the name while scrolling sideways, even on a phone. */
  #board.all-times #timing-table :is(th,td) { display: table-cell; }
  #board.all-times #timing-table .name { min-width: clamp(110px,40cqw,208px);
    position: sticky; left: 0; background-color: var(--tile); box-shadow: 1px 0 var(--line); }
  #board.all-times #head th { z-index: 2; }
  #board.all-times #head .name { z-index: 3; }
  #board.all-times #rows .name { z-index: 1; }
  #board.all-times #rows tr.selected .name { background-color: var(--raised); }
  #board .scroll { overflow: auto; flex: 1; scroll-padding-top: 36px;
    overscroll-behavior-y: contain; }
  #board-hint { color: var(--dim); text-transform: none; font-size: 12px;
    font-weight: 400; letter-spacing: normal; margin-left: 6px; }
  #rows tr[data-driver] { cursor: pointer; -webkit-tap-highlight-color: transparent; }
  /* A finger held on a driver opens its options, never the ones for a text. */
  @media (pointer: coarse) {
    #rows tr[data-driver], #tracked-cards article, #track-map {
      -webkit-touch-callout: none; -webkit-user-select: none; user-select: none; }
  }
  @media (hover: hover) {
    #rows tr[data-driver]:hover .identity > span:first-child { text-decoration: underline; text-underline-offset: 3px; }
  }
  button.identity { border: 0; background: none; color: inherit; font: inherit;
    cursor: pointer; width: 100%; padding: 0; text-align: left; }
  button.identity:focus-visible { outline: 2px solid transparent; }
  #rows .identity:focus-visible > span:first-child {
    text-decoration: underline 2px; text-underline-offset: 3px; }
  .map-action { flex: none; display: inline-flex; gap: 6px; align-items: center; margin-left: auto;
    padding: 0 9px; min-height: 28px; border: 1px solid var(--outline); border-radius: 5px;
    background: var(--active); color: var(--accent); font: 600 13px var(--font); cursor: pointer; }
  h2 .map-action { margin-block: -5px; }
  .map-action:hover:enabled { border-color: var(--me); }
  .map-action:focus-visible { outline: 2px solid var(--text); outline-offset: 1px; }
  .map-action:disabled { opacity: .55; cursor: default; }
  table { width: 100%; border-collapse: separate; border-spacing: 0; font-variant-numeric: tabular-nums;
    font-size: var(--type); }
  th, td { padding: 8px clamp(4px, .54vw, 11px); text-align: right; white-space: nowrap; }
  th { position: sticky; top: 0; z-index: 1; color: var(--dim); font-size: 12px; font-weight: 600;
    background: var(--field); border-bottom: 1px solid var(--line); }
  td { border-bottom: 1px solid var(--rule); }
  tbody tr:nth-child(even) { background: #b7d6ff07; }
  #rows tr.selected { background: var(--raised); color: var(--text); }
  #rows tr.me:not(.selected) { background: #78e68c08; }
  #board .scroll table { font-size: clamp(14px,1.67cqw,16px); }
  #rows :where(.gap,.int,.best,.last,.pit,.lap,.sec) {
    font: 650 clamp(13px,1.65cqw,16px)/1.4 var(--figures); }
  #rows .gap { color: var(--text); }
  #rows tr.selected td.pos { box-shadow: inset 3px 0 var(--text); }
  #driver-menu { position: fixed; z-index: 10; width: min(226px,100vw - 16px);
    max-height: calc(100vh - 16px); overflow: auto; padding: 5px;
    background: var(--tile); border: 1px solid var(--outline); border-radius: 9px;
    box-shadow: 0 8px 26px #0009; }
  #menu-driver { display: block; padding: 6px 9px 9px; margin-bottom: 4px;
    color: var(--text); font: 650 14px var(--figures); overflow-wrap: anywhere;
    border-bottom: 1px solid var(--rule); }
  #driver-menu button { display: flex; width: 100%; gap: 10px; align-items: center;
    background: none; color: var(--text); border: 0; border-radius: 5px;
    cursor: pointer; font: 600 14px var(--font); padding: 8px; }
  #driver-menu button:hover:enabled, #driver-menu button:focus-visible { background: var(--raised); }
  #driver-menu button:focus-visible { outline: 1px solid var(--me); }
  #driver-menu button:disabled { opacity: .48; cursor: default; }
  #driver-menu b, #driver-menu svg { width: 21px; height: 21px;
    color: var(--pair-color,var(--me)); font: 700 16px/21px var(--figures); fill: currentColor; }
  #rows .pos { font: 700 16px var(--figures); }
  #rows .sec { color: var(--dim); font-weight: 700; }
  #rows .sec:not(.previous-sector) { color: var(--text); }
  #rows .sec.pb { color: var(--good); }
  #rows .sec.fastest { color: var(--purple); }
  #rows .sec.bad, #rows .last.bad, .v.bad, .sectors .v.bad { color: var(--bad); }
  #rows :is(.gap,.int).good { color: var(--good); }
  #rows :is(.gap,.int).bad { color: var(--bad); }
  /* The place is present even when narrow layouts hide every lap time.
     Its underline belongs to this attempt, independent of the record. */
  .timing-place { position: relative; display: inline-block; min-width: 1.15em; }
  .timing-place.fastest { color: var(--purple); }
  .timing-place.gaining { box-shadow: inset 0 -2px var(--good); }
  .timing-place.losing { box-shadow: inset 0 -2px var(--bad); }
  .offline .timing-place { box-shadow: none; }
  .offline #rows :is(.gap,.int) { color: var(--dim); }
  #rows tr[data-driver]:hover:not(.selected) { background: var(--tile); }
  #rows .int { background: #89caf408; }
  #rows .last + .sec, #head .last + .sec { border-left: 1px solid var(--line); }
  .scroll thead th { text-transform: uppercase; font-size: 11px; letter-spacing: .03em; }
  @media (min-width: 761px) and (max-width: 1000px) { #rows .sec, #head .sec { display: table-cell; } }
  #rows tr.selected .identity { font-weight: 700; }
  .pos { min-width: 44px; font-weight: 700; text-align: center; }
  td.pos { position: relative; }
  .name { text-align: left; width: 99%; min-width: 94px; max-width: 0; font-weight: 600; }
  .identity { display: flex; align-items: center; flex-wrap: wrap; gap: 2px 4px; }
  .identity > span:first-child { flex: 1 1 6em; max-width: max-content; min-width: 0;
    overflow: hidden; text-overflow: ellipsis; }
  .identity:has(.compare) > span:first-child { flex-basis: min(6em, 100% - 24px); }
  .identity:has(.map-focus) > span:first-child { flex-basis: min(6em, 100% - 30px); }
  .identity:has(.row-signals) > span:first-child { flex-basis: min(4em, 100% - 30px); }
  .identity:has(.compare):has(.map-focus) > span:first-child { flex-basis: min(6em, 100% - 54px); }
  /* Let the signals wrap together before they squeeze out the driver's name.
     Comparison and map markers always stay beside the name. */
  .row-signals { display:inline-flex; gap:3px; align-items:center; min-width:0; }
  .identity .row-signals { order:1; flex-wrap:wrap; max-width:100%; }
  .row-signals .notice, .row-signals .penalty { box-sizing:border-box; height:19px; }
  .row-signals .notice { padding:0 2px; }
  .row-signals .penalty { display:inline-flex; align-items:center; padding:0 4px; }
  .notice { display: inline-flex; flex: none; align-items: center; gap: 4px;
    border: 1px solid; background: #171d24;
    padding: 1px 3px; border-radius: 4px; font: 600 12px/1.3 var(--font); }
  .notice svg { width: 15px; height: 15px; flex: none; stroke-width: 2; }
  .notice.map-focus { color: var(--me); border-color: #40799a; background: #193246; }
  .notice.warning { color: var(--yellow); border-color: #8b7531; }
  .notice.retired { color: var(--retired); border-color: #666a72; background: #272a32; }
  .notice.repairing { color: var(--repair); border-color: #7763a6; background: #302748; }
  .notice.repaired { color: var(--good); border-color: #3e7758; background: #19382d; }
  .penalty { display: inline-block; flex: none; white-space: nowrap; padding: 1px 5px;
    color: var(--penalty); background: #482c19; border: 1px solid #995727; border-radius: 4px;
    font: 700 12px/1.2 var(--font); font-variant-numeric: tabular-nums; }
  .arrow { font-size: 10px; }
  .pos .arrow { position: absolute; top: 50%; right: 2px; transform: translateY(-50%); }
  .arrow.up { color: var(--good); } .arrow.down { color: var(--bad); }
  tr.me .identity > span:first-child, tr.me .pos { color: var(--good); }
  tr.me .pos::before { content: ""; position: absolute; left: 3px; top: 50%; transform: translateY(-50%);
    width: 6px; height: 6px; border-radius: 50%; background: currentColor; }
  #rows td.fastest, td.fastest, .v.fastest { color: var(--purple); font-weight: 750; }
  td.pb, .v.pb, #me .good { color: var(--good); }
  #me .bad { color: var(--bad); }
  td.pit { color: var(--dim); }
  td.sec, th.sec { padding-left: 5px; padding-right: 5px; }
  @media (max-width: 1239px) { .sec { display: none; } }
  @media (max-width: 1339px) { main.s4 .sec { display: none; } }
  @media (min-width: 1240px) {
    main.with-sectors[data-view=overview] { grid-template-columns: minmax(0, 3fr) minmax(0, 2fr); }
  }
  /* The dashboard. How the lap goes against the best one is on the left, beside the car and
     what its driver does with it, and below them is what they have around. Every instrument
     keeps its place without a signal. */
  #me { padding: var(--pad); container-type: inline-size; }
  #car-details { display: grid; gap: clamp(7px,1.05cqw,13px);
    grid-template-columns: repeat(2, minmax(0, 1fr));
    grid-template-areas: "driver driver" "deltas deltas" "times times" "inputs inputs"
      "wheels wheels" "air fuel" "traffic circle" "radar line" "pace pace" "tracked tracked"; }
  #driver-times, #driver-extras { display: contents; }
  #driver-times .me-top { grid-area: driver; padding: 0 3px 2px; }
  #driver-times .me-top:has(.race-gaps) { grid-template-columns: auto minmax(0, 1fr) auto auto; }
  #wheels { grid-area: wheels; }
  /* What they have to say is spread over the height that the others give them. */
  #me :is(.strategy,.performance) { container-type: inline-size; display: flex; flex-direction: column; }
  #me .strategy { grid-area: fuel; }
  #me .performance { grid-area: times; }
  #me .performance::after { content: ""; }
  #me .performance { justify-content: space-between; }
  #me :is(.block,#driver-inputs) { min-width: 0; background: var(--tile);
    padding: clamp(8px,1.35cqw,15px); border-radius: calc(var(--radius) - 3px); }
__COCKPIT_STYLE__
  @container (min-width: 660px) {
    #car-details {
      grid-template-columns:minmax(0,206fr) minmax(0,94fr) minmax(0,66fr) minmax(0,160fr) minmax(0,170fr);
      grid-template-areas:"driver driver driver driver driver" "deltas deltas inputs inputs inputs"
        "times times inputs inputs inputs" "times times wheels wheels wheels"
        "traffic circle circle radar line" "pace pace air air fuel"
        "tracked tracked tracked tracked tracked"; }
  }
  /* Without room in the line, both gaps take the next one. */
  @container (max-width: 659px) {
    #driver-times .me-top:has(.race-gaps) { grid-template-columns: auto minmax(0, 1fr) auto; }
    .race-gaps { grid-area:2/1/3/-1; grid-template-columns:repeat(2,minmax(0,1fr)); gap:inherit; margin:0; }
    .race-gaps li { display:flex; align-items:baseline; gap:6px; padding:5px 9px; border-radius:7px;
      background:var(--tile); }
    .race-gaps b { min-width:0; margin-left:auto; }
  }
  @container (max-width: 499px) {
    #car-details {
      grid-template-areas:"driver driver" "deltas deltas" "times times" "wheels wheels" "air air"
        "inputs inputs" "fuel fuel" "traffic traffic" "radar line" "circle pace" "tracked tracked"; }
    #driver-times .me-top { padding: 1px 0; }
    .me-top .me-pos { font-size: 24px; }
    .me-top .me-name { font-size: 16px; }
    .me-top .flag-lamp { width: 20px; height: 20px; }
  }
  @container (max-width: 265px) {
    #car-details { grid-template-columns:minmax(0,1fr);
      grid-template-areas:"driver" "deltas" "times" "wheels" "air" "inputs" "fuel" "traffic" "circle"
        "radar" "line" "pace" "tracked"; }
  }
  #me .k { font-size: 11px; white-space: nowrap; }
  .me-top { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; gap: 10px; }
  .me-pos { font: 700 33px/1 var(--figures); color: var(--me); font-variant-numeric: tabular-nums; }
  .me-pos .arrow { vertical-align: 9px; font-size: 13px; margin-left: 4px; }
  .me-who { min-width: 0; display: flex; flex-wrap: wrap; align-items: center; gap: 3px 10px; }
  .me-name { margin-right: auto; font-size: 18px; font-weight: 600; overflow-wrap: anywhere; }
  .me-context { display: flex; flex-wrap: wrap; gap: 3px 10px; font-weight: 600; font-size: 13px;
    color: var(--dim); font-variant-numeric: tabular-nums; }
  .me-context span { white-space: nowrap; }
  .me-context .reference { color: var(--me); }
  #me h3 { margin: 0; font: 650 clamp(12px,1.36cqw,14px)/1.35 var(--font);
    text-transform: uppercase; letter-spacing: .055em; color: var(--me);
    display: flex; flex-wrap: wrap; gap: 3px 6px; align-items: baseline; justify-content: space-between; }
  #me h3 span { font-size: 12px; letter-spacing: normal; text-transform: none; color: var(--dim); }
  .live-delta strong { font: 700 17px/1 var(--figures); margin-left: 4px; }
  .block { min-width: 0; background: var(--tile); border-radius: 5px; padding: 8px 10px; }
  .times { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); margin-top: 6px; }
  .fact + .fact { border-left: 1px solid var(--rule); padding-left: clamp(5px,2.2cqw,10px); }
  .fact .v { font: 650 clamp(13px,4.8cqw,23px)/1.2 var(--clock-font); font-variant-numeric: tabular-nums;
    white-space: nowrap; }
  .sectors { table-layout: fixed; border-top: 1px solid var(--rule); margin-top: 6px; }
  .sectors :is(th,td) { position: static; background: none; border: 0; padding: 1px 5px;
    color: var(--dim); font-size: 13px; font-weight: 600; }
  .sectors th:first-child { width: 124px; padding-left: 0; text-align: left; }
  .sectors thead th { padding-top: 4px; }
  .sectors td { font-size: 15px; }
  .sectors :is(td,.v) { font-family: var(--figures); }
  .sectors .v { margin-left: 6px; font-size: 16px; font-weight: 700; color: var(--text); }
  .sectors .v.pb { color: var(--good); }
  .sectors .v.fastest { color: var(--purple); }
  #me .times { margin-top: 9px; }
  #me .sectors { border-color: var(--line); margin-top: 9px; }
  #me .sectors :is(td,th) { padding-block: clamp(3px,.5cqw,6px); }
  #me .sectors td { font-weight: 650; }
  #me .sectors th:first-child { white-space: normal; }
  #me .fact + .fact { border-color: var(--line); }
  .previous-sector { opacity: .92; }
  .offline :is(.sec, .sectors .v) { opacity: .63; }
__WHEELS_STYLE__
  .fuel span { color: var(--dim); font-size: 12px; }
  .fuel { display: flex; justify-content: space-between; gap: 4px; margin-top: 4px; }
  .fuel strong { display: block; font: 650 16px/1.3 var(--figures); font-variant-numeric: tabular-nums; }
  .fuel-margin { font-size: 14px; font-weight: 600; margin-top: 5px; }
  .fuel-margin.low { color: var(--yellow); }
  .offline :is(.penalty,.notice), #board.offline .arrow,
  #driver.offline :is(.arrow, .race-gaps, .fuel-margin, .at-finish, .comparison, .live-delta) {
    visibility: hidden; }
  @container (max-width: 596px) {
    .block { padding: 7px 8px; }
    .fuel-margin { font-size: 13px; }
    .fuel strong { font-size: 15px; }
  }
  /* A low window takes from the margins what the followed drivers need, and a wide
     one does not make the instruments higher than it has room for. */
  @media (min-width: 1001px) and (max-height: 1120px) {
    #driver h2 { padding-block: 8px; }
    #me { padding-block: 9px; --dial-room: calc(32vh - 173px); }
    #car-details { row-gap: 7px; }
    #me :is(.block,#driver-inputs) { padding-block: 7px; }
    #me :is(.times,.sectors,#tracked-cards) { margin-top: 5px; }
    #me .sectors :is(td,th) { padding-block: 1px; }
    #me #tracked-cards .v { line-height: 1.15; }
  }
  @media (min-width: 1001px) and (max-width: 1700px) and (max-height: 1120px) {
    #me { --dial-room: calc(32vh - 162px); }
  }
  /* A browser with its bars on a screen of 1080 lines. */
  @media (min-width: 1701px) and (max-height: 930px) {
    #car-details { row-gap: 6px; }
    #me :is(.block,#driver-inputs) { padding-block: 5px; }
  }
  @container (max-width: 440px) {
    .me-top { gap: 7px; }
    .me-context { font-size: 12px; }
    .fuel { justify-content: start; gap: 6%; }
  }
  /* These two measure the block of the times, not the whole card. */
  @container (max-width: 420px) {
    #me .performance .k { font-size: 10px; letter-spacing: .03em; }
    .sectors :is(th,td) { padding-inline: 2px; font-size: 13px; }
    .sectors th:first-child { width: 28cqw; }
    .sectors .v { margin-left: 4px; font-size: 14px; }
    .sectors:has(th:nth-child(5)) .v { display: block; margin: 0; }
  }
  @container (max-width: 312px) {
    .times { grid-template-columns: 1fr 1fr; row-gap: 6px; }
    .fact:nth-child(odd) { border: 0; padding: 0; }
    .fact .v { font-size: 16px; }
    .sectors td { padding-inline: 1px; }
    .sectors .v, .sectors :is(th,td) { font-size: 11px; }
  }
  /* The canvas has an explicit size so that changing its pixel density cannot resize the page. */
  .map-body { display: flex; flex-direction: column; flex: 1; min-height: 0; }
  #map h2 { container: map-tools / inline-size; }
  .map-zoom { display:flex; gap:3px; margin-left:auto; }
  .map-zoom .map-action { justify-content:center; width:var(--control); height:var(--control);
    padding:0; margin: -2px 0; font-size:20px; touch-action:manipulation; }
  .map-zoom svg { color:inherit; }
  #map-layers summary { margin-block: -2px; }
  #map .follow-choice { margin-left:0; }
  @container map (width < 630px) {
    #map h2 { gap:5px; padding-inline:8px; }
  }
  @container map-tools (width < 560px) {
    #follow-label { display:none; }
  }
  @container map-tools (width < 500px) {
    #h-map { display:none; }
    #map .follow-choice { flex:1; }
  }
  @container map-tools (width < 450px) {
    #map h2 > svg { display:none; }
    #map-follow { text-overflow:ellipsis; }
  }
  .circuit { position: relative; flex: 1; min-height: 130px; background-color: __MAP_BG__; }
  #map canvas { position: absolute; inset: 0; width: 100%; height: 100%; display: block;
    touch-action: manipulation; }
  /* The dashboard already scrolls single-finger drags. Reserve two fingers
     over the canvas for the circuit, leaving browser zoom elsewhere. */
  html[data-touch-scroll] #track-map { touch-action:none; }
  .legend { display: flex; flex-wrap: wrap; align-content: start; justify-content: center;
    gap: 6px 16px; padding: 10px var(--pad); font-size: 12px; line-height: 16px;
    color: var(--dim); border-top: 1px solid var(--line); overflow: auto; }
  /* Let long labels wrap in a side column so the arrows stay visible. */
  .legend span { display: flex; align-items: center; gap: 6px; }
  .dot { flex: none; width: 13px; height: 13px; }
  .dot.car, .dot.lapped { clip-path: polygon(50% 0, 100% 100%, 50% 82%, 0 100%); transform: rotate(30deg); }
  .dot.lapped { background: #f0f0f6; position: relative; }
  .dot.lapped::after { content: ""; position: absolute; inset: 4px 3px 3px;
    background: #0b1118; clip-path: inherit; }
  .dot.pit { border-radius: 3px; background: #b6c6d6; color: #101418;
    text-align: center; font: 800 11px/13px var(--font); }
  .dot.pit::before { content: "P"; }
  .dot.line { width: 20px; height: 2px;
    background: repeating-linear-gradient(90deg, #fff 0 5px, transparent 5px 7.5px); }
  /* A north-south circuit can use the full height with its key beside it. */
  @container map (min-width: 342px) and (min-height: 211px) {
    .map-body.portrait { flex-direction: row; }
    .map-body.portrait .legend { display: grid; flex: 0 0 clamp(142px, 36%, 184px); grid-template-columns: 1fr;
      gap: clamp(1px, 3cqh - 6px, 12px); align-content: safe center; padding: 5px 10px;
      border-top: 0; border-left: 1px solid var(--line); }
  }
  @container map (min-width: 468px) and (aspect-ratio > 1.6) {
    .map-body { flex-direction: row; }
    .map-body .legend { display: grid; flex: 0 0 138px; align-content: safe center; gap: 6px;
      padding: 8px 9px; border-top: 0; border-left: 1px solid var(--line); }
  }
  @container map (height < 400px) {
    #map .legend { gap: 4px 10px; padding: 6px 8px; font-size: 11px; }
  }
  .waiting { display: flex; flex-direction: column; gap: 12px; align-items: center; justify-content: center;
    color: var(--dim); padding: 24px 12px; text-align: center; }
  .waiting svg { width: 34px; height: 34px; stroke-width: 1.35; color: #7993ab; }
  #map-empty { position: absolute; inset: 0; }
  #waiting { height: 100%; min-height: 150px; }
  #board .scroll:has(#waiting:not([hidden])) table { display: none; }
  @media (max-width: 1180px) {
    .brand i { display: none; }
    .brand { column-gap: 6px; padding-right: 10px; }
    #views button { gap: 5px; padding-inline: 9px; }
    .record { font-size: 13px; }
  }
  @media (min-width: 1001px) and (max-height: 800px) {
    main { --gap: 9px; }
    .session-strip { padding-block: 4px; }
    section h2 { padding-block: 9px; }
    th, td { padding-block: 6px; }
  }
  @media (max-width: 1000px) {
    :root { --pad: 10px; }
    .brand { display: none; }
    header { gap: 5px 8px; padding-top: 6px; }
    .session-strip { display: contents; }
    .course { order: -1; gap: 7px; }
    .track { font-size: 21px; }
    .session { order: 2; }
    .state { font-size: 11px; }
    #header-image { height: 24px; max-width: 102px; }
    .record { order: 3; }
    #views { order: 4; flex: 1 0 100%; min-height: 40px; border-top: 1px solid var(--line); }
    #views button { flex: 1; padding-inline: 3px; }
    .flag { font-size: 11px; }
    .laps { font-size: 15px; }
    main { --gap: 8px; display: flex; flex-direction: column; }
    #camera-panel { width: 100%; }
    #camera-panel button, #camera-driver { min-height: 42px; }
    main:not([data-view=driver]) #timing { display: contents; }
    #board { min-height: 215px; }
    #driver { flex: none; }
    #map { flex: 1; min-height: 340px; }
    main:not([data-view=map]) #map, main:not([data-view=overview]) #board { display:none; }
    main[data-view=driver] #driver { flex: 1; }
    #map-expand { display: none; }
    section h2 { padding: 10px; }
    .legend { padding: 7px 10px; gap: 4px 8px; }
    #waiting { height: 30vh; }
    th, td { padding: 7px 6px; }
  }
  @media (max-width: 760px) {
    .session { flex: 1 0 100%; justify-content: space-between; }
    .record { margin-left: 0; flex-basis: 100%; }
    .hide-narrow { display: none; }
    .me-pos { font-size: 30px; }
    .me-name { font-size: 17px; }
    .me-context { font-size: 12px; }
    #me { padding: 8px; }
  }
  @media (max-width: 540px) {
    .flag.yellow .flag-label { display: none; }
  }
  /* On landscape phones keep the map, key and event list in view together. */
  @media (min-width:600px) and (max-width:1000px) and (max-height:480px) {
    main[data-view=map] #map { display:grid; min-height:180px;
      grid-template-columns:minmax(0,1fr) clamp(212px,32vw,290px); grid-template-rows:auto minmax(0,1fr); }
    main[data-view=map] #map h2 { gap:5px; padding:8px; }
    main[data-view=map] #h-map { display:none; }
    main[data-view=map] .follow-choice { flex:1; }
    main[data-view=map] .map-body { flex-direction:row; }
    main[data-view=map] #legend { display:grid; flex:0 0 124px; grid-template-columns:1fr; align-content:safe center;
      padding:5px 7px; border-top:0; border-left:1px solid var(--line); font-size:11px; }
    main[data-view=map] #history { grid-area:1 / 2 / -1; display:flex; flex-direction:column;
      min-height:0; border-top:0; border-left:1px solid var(--line); }
    main[data-view=map] .history-head { gap:5px; padding-inline:8px; flex-wrap:wrap; }
    main[data-view=map] #session-log { flex:1; max-height:none; padding-inline:8px; }
  }
  @media (max-width: 580px) {
    #views svg { display: none; }
    #views button { font-size: 12px; min-height: 38px; }
    header { gap: 4px 6px; }
    .state { letter-spacing: .01em; }
    .record { font-size: 12px; gap: 5px; }
    .camera-alert { padding-block: 6px; }
    #camera-panel #camera-views button { padding-inline: 2px; }
    .camera-pick { gap: 6px; }
    #camera-speed { font-size: 17px; }
    #camera-driver { font-size: 16px; padding-inline: 4px; }
  }
  @media (max-width: 380px) {
    #views button { font-size: 12px; }
    #views svg { display: none; }
    .name { min-width: 78px; }
    #board .scroll :is(th,td):not(.pos) { padding-inline: 3px; }
    #board .scroll th { font-size: 10px; }
    #rows :is(.gap,.int,.best) { font-size: 12px; }
    .state { letter-spacing: normal; }
    .flag { font-size: 10px; }
  }
  @media (max-height: 590px) {
    header { padding-top: 2px; gap: 2px 6px; }
    #views { min-height: 34px; }
    .session-strip { padding-block: 3px; }
    .session { order: -1; flex: 0 1 auto; }
    .record { flex-basis: auto; margin-left: auto; }
    #views button { min-height: 34px; padding-block: 4px; }
    .track { font-size: 19px; }
    .mode, .state { font-size: 10px; }
    .record { font-size: 12px; }
    #camera-hint { display: none; }
    #camera-panel h2 { padding-block: 4px; }
    #camera-panel button, #camera-driver { min-height: 34px; }
    #camera-views { margin-block: 5px; }
    :is(#camera-hud,#camera-shots) { margin-bottom: 5px; }
    .camera-jumps, #camera-status { margin-top: 5px; }
    #camera-status { padding-top: 4px; }
    .camera-body { padding: 6px; }
  }
  @media (min-width: 520px) and (max-width: 1000px) and (max-height: 480px) {
    .flag.yellow .flag-label { display: none; }
  }
  @media (max-width: 519px) and (max-height: 510px) {
    #camera-panel { overflow-y: auto; }
    .camera-body { min-height: 225px; }
  }
  /* In landscape, keep the full alert list reachable beside the controls. */
  @media (min-width: 520px) and (max-width: 1000px) and (max-height: 480px) {
    #camera-panel { flex: 1; overflow-y: auto; }
    @container camera (width >= 480px) {
      .camera-body { display: grid; flex: 1; min-height: min-content; gap: 4px 8px;
        grid-template-columns: minmax(0,1fr) minmax(0,1.08fr); grid-template-rows: auto auto auto 1fr; }
      .camera-pick, .camera-jumps { grid-column: 1; margin: 0; }
      #camera-views, #camera-hud, #camera-shots { grid-column: 1;
        grid-template-columns: repeat(2,minmax(0,1fr)); align-content: start; margin: 0; }
      :is(#camera-hud-title,#camera-shots-title) { grid-column: 1 / -1; }
      #camera-alerts { grid-area: 1 / 2 / 4; contain: size; }
      .camera-body:has(#camera-status:empty) #camera-alerts { grid-row-end: 5; }
      #camera-status { grid-area: 4 / 2; margin: 0; }
      .camera-alert { grid-template-columns: minmax(0,1fr) 56px; padding: 5px; gap: 5px; }
    }
    @container camera (width >= 560px) {
      #camera-views { grid-template-columns: repeat(4,minmax(max-content,1fr)); }
      #camera-hud { grid-template-columns: repeat(4,minmax(0,1fr)); }
    }
  }
__DIAL_STYLE__
__GAUGE_STYLE__
__RADAR_STYLE__
__CIRCLE_STYLE__
__LINE_STYLE__
__SCREENS_STYLE__
__TRENDS_STYLE__
__PITS_STYLE__
__HIGHLIGHT_STYLE__
  /* The font shorthand resets numeric variants. Anchor the decimal points
     even in skins whose default digits have different widths. */
  #rows td:not(.name), .laps, .pick-data b, .pick-top small, #tracked-cards :is(.v,.card-speed),
  #me :is(.live-delta strong,.sectors .v,.sectors td) {
    font-variant-numeric: tabular-nums lining-nums; font-kerning: none;
  }
  /* Use weight as well as contrast for older splits. Preserve the mark
     colour so gains and losses stay readable on both surfaces. */
  #rows td.sec.previous-sector, #tracked-cards .v.previous-sector,
  #me .sectors td.previous-sector, .sectors .v.previous-sector {
    font-weight: 500;
  }
  /* LFS driver colours. Keep a light edge on dark glyphs against the timing board. */
  .lfs-ink.c0 { color: #101318; }
  .lfs-ink.c1 { color: #ff666e; }
  .lfs-ink.c2 { color: #53e884; }
  .lfs-ink.c3 { color: #ffe357; }
  .lfs-ink.c4 { color: #5793ff; }
  .lfs-ink.c5 { color: #ef83ff; }
  .lfs-ink.c6 { color: #56e4ff; }
  .lfs-ink.c7 { color: #ffffff; }
  .lfs-ink.c0, .lfs-ink.c4 { --edge: #cbd7e6;
    text-shadow: -1px 0 var(--edge), 1px 0 var(--edge), 0 -1px var(--edge), 0 1px var(--edge); }
  .lfs-ink.c4 { --edge: #d3e2ff80; }
  .lfs-ink, .identity > span:first-child, .me-name, #menu-driver, .driver-caption,
  .driver-select option, .camera-alert > div > span, #session-log b, .pick button,
  :is(.race-gaps,#traffic-rows,.card-driver) .tracked-name, #fast, .yellow-drivers {
    font-family: "Segoe UI", "Segoe UI Symbol", system-ui, "Noto Sans Symbols 2", sans-serif;
    font-variant-emoji: text; }
  .identity > span:first-child, .pick button { white-space: pre; }
  /* The select stays native for keyboard, touch and assistive technology.
     Customisable pickers render the same validated colours in the open list. */
  .driver-select { min-width: 0; flex: 1; position: relative; display: flex; }
  .driver-caption { display: none; }
  @media (forced-colors: none) {
    .driver-select:has(.driver-caption:not(:empty)) :is(select,#camera-driver) {
      appearance: var(--driver-picker,none); color: transparent; }
    .driver-select option { color: var(--text); background: var(--field); }
    .driver-select:has(select) .driver-caption:not(:empty) { display: block; pointer-events: none; position: absolute;
      left: 7px; right: 24px; top: 50%; transform: translateY(-50%); overflow: hidden;
      white-space: nowrap; text-overflow: ellipsis; font: 600 13px/1.5 var(--font);
      color: var(--text); text-transform: none; letter-spacing: normal; }
    .driver-select:has(.driver-caption:not(:empty))::after { content: ""; pointer-events: none;
      position: absolute; right: 9px; top: 50%; width: 5px; height: 5px;
      transform: translateY(-75%) rotate(45deg); border: solid var(--dim); border-width: 0 2px 2px 0; }
    #camera-panel .driver-caption { font-size: 14px; }
    @supports (appearance: base-select) and selector(::picker(select)) {
      .driver-select { --driver-picker: base-select; }
      .driver-select select, .driver-select select::picker(select) { appearance: base-select; }
      .driver-select select { align-items: center; white-space: nowrap; overflow: hidden; }
      .driver-select select::picker-icon { color: var(--dim); }
      .driver-select:has(.driver-caption:not(:empty)) select::picker-icon { display: none; }
      .driver-select select::picker(select) { background: var(--tile); color: var(--text);
        border: 1px solid var(--outline); border-radius: 7px; padding: 4px; max-height: min(52dvh,430px);
        max-width: calc(100vw - 24px); width: max-content; min-width: anchor-size(width);
        box-shadow: 0 8px 26px #0007; overscroll-behavior: contain; }
      .driver-select option { border-radius: 4px; padding: 7px 10px; min-height: 36px;
        background: none; white-space: pre-wrap; overflow-wrap: anywhere; cursor: pointer;
        font-weight: 600; font-size: 14px; text-transform: none; letter-spacing: normal; }
      .driver-select option:checked { background: var(--active); }
      .driver-select option:enabled:is(:hover,:focus-visible) { background: var(--raised); }
      .driver-select option:disabled { cursor: default; opacity: .48; }
      @media (pointer:coarse) { .driver-select option { min-height: 44px; } }
    }
  }
__BROADCAST_STYLE__
  #remote-leave { display:flex; align-items:center; gap:5px; background:transparent;
    color:var(--dim); border:1px solid var(--outline); border-radius:6px; cursor:pointer;
    padding:6px 9px; font:600 13px var(--font); min-height:34px; }
  #remote-leave svg { width:16px; height:16px; }
  #remote-leave:enabled:hover { color:#ffc7c8; border-color:#8c4c58; }
  #remote-leave:disabled { opacity:.6; cursor:wait; }
  #remote-error { font-size:13px; color:#ffc7c8; }
  @media (max-width:580px) { #remote-leave { font-size:12px; padding-inline:6px; } }
  /* The icon alone where the header is short of room for the fastest lap. */
  @media (max-width:480px), (min-width:1280px) and (max-width:1439px) {
    #remote-leave { width:var(--control); justify-content:center; }
    #remote-label { position:absolute; width:1px; height:1px; overflow:hidden; clip-path:inset(50%); }
  }
  @media (max-width:480px) {
    #camera-tab { position:absolute; width:1px; height:1px; overflow:hidden; clip-path:inset(50%); }
  }
  /* The selected tab and the live player survive a new grid or a timing outage. */
  main.remote-hold { display:flex; flex-direction:column; }
  main.remote-hold > :not(#remote-wait,#broadcast), main.remote-hold #history { display:none !important; }
  main.remote-hold #broadcast { order:1; min-height:220px; }
  main.remote-hold[data-view=broadcast] #broadcast { flex:1; }
  #remote-wait { margin:auto; padding:24px; font-size:16px; text-align:center; color:var(--me); }
  header:has(#state[hidden]) #remote-leave { margin-left:auto; }
__OBSERVER_STYLE__
</style>
</head>
<body>
<header>
  <div class="brand"><b>LFS <i>Race Engineer</i></b><small id="brand-label"></small></div>
  <nav id="views" aria-label="Observer" hidden>
    <button type="button" data-view="overview" aria-pressed="true">
      <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M12 4v16m0-8h9"/></svg>
      <span id="overview-text"></span>
    </button>
    <button type="button" data-view="map" aria-pressed="false">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m3 6 6-3 6 3 6-3v15l-6 3-6-3-6 3zm6-3v15m6-12v15"/></svg>
      <span id="view-map"></span>
    </button>
    <button type="button" data-view="driver" aria-pressed="false" id="view-car" hidden>
      <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="2"/><path d="m3 10 7 2 2 9 2-9 7-2"/></svg>
      <span id="view-driver"></span>
    </button>
__LAPS_TAB__
  </nav>
  <span class="state" id="state" role="status"></span>
  <img id="header-image" alt="" hidden>
__BROADCAST_LAUNCHER__
  <button type="button" aria-pressed="false" aria-controls="camera-panel" id="view-lfs" hidden disabled>
    <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="5" width="13" height="14" rx="2"/><path d="M15 10l7-4v12l-7-4z"/></svg>
    <span id="camera-tab"></span>
    <svg class="lock" viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="10" width="14" height="10" rx="2"/><path d="M8 10V7a4 4 0 0 1 8 0v3"/></svg>
  </button>
  <button type="button" id="remote-leave" hidden>
    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10 4H4v16h6M9 12h12m-5-5 5 5-5 5"/></svg>
    <span id="remote-label"></span>
  </button>
  <span id="remote-error" role="alert" hidden></span>
  <button type="button" id="observer-screen" aria-pressed="false" hidden>
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path class="expand" d="M3 9V4h6m6 0h6v5m0 6v5h-6m-6 0H3v-5"/>
      <path class="shrink" d="M9 4v5H3m18 0h-6V4M3 15h6v5m6 0v-5h6"/>
    </svg>
  </button>
  <span id="screen-error" role="status" hidden></span>
  <div class="session-strip">
    <div class="course"><span class="track" id="track">—</span><span class="mode" id="mode"></span></div>
    <div class="session"><span class="laps" id="laps"></span><span class="flag" id="flag" hidden></span></div>
    <div class="record">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 3H9m3 0v3m6 2 2-2m-8 8 4-4"/><circle cx="12" cy="14" r="8"/></svg>
      <span class="fast" id="fast"></span>
    </div>
  </div>
</header>
<div id="progress" hidden><div id="progress-fill"></div></div>
<main data-view="overview">
  <div id="remote-wait" role="status" hidden></div>
  <div id="timing">
  <section id="board" aria-labelledby="h-board">
    <h2>
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 20V10h5v10M9 10V4h6v16m0-7h5v7M2 20h20"/></svg>
      <span id="h-board"></span>
      <span id="board-hint"></span>
      <span id="total" hidden>
        <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="9" cy="8" r="4"/><path d="M2 20v-1a7 6 0 0 1 14 0v1M16 5a4 4 0 0 1 0 7m2 2q4 1 4 6"/></svg>
        <span id="cars"></span>
      </span>
      <button id="timing-columns" type="button" aria-controls="timing-table" aria-pressed="false">
        <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 9h18M10 9v11m5-11v11"/></svg>
      </button>
    </h2>
    <details id="highlights" open hidden>
      <summary id="highlight-title"></summary>
      <div id="picks"></div>
    </details>
    <div class="scroll"><table id="timing-table" aria-labelledby="h-board">
      <thead><tr id="head"></tr></thead><tbody id="rows"></tbody></table>
      <div class="waiting" id="waiting">
        <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/></svg>
        <span id="waiting-text"></span>
      </div>
    </div>
  </section>
    <aside id="detail" hidden>
      <div id="tracked-cards">
__SLOT_CARDS__
      </div>
    </aside>
  </div>
  <section id="driver" aria-labelledby="h-me" hidden>
    <h2>
      <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="2"/><path d="m3 10 7 2 2 9 2-9 7-2"/></svg>
      <span id="h-me"></span>
      <button id="open-next-stop" type="button" class="open-panel" aria-controls="engineer-pits" hidden>
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3v18m0-16c5-6 10 5 15-1v10c-5 5-10-6-15 0"/></svg>
        <span id="open-next-stop-label"></span>
      </button>
    </h2>
    <div id="me">
      <div id="car-details">
        <div id="driver-times"></div>
__COCKPIT_DELTAS__
        <div id="wheels" class="wheels block"></div>
__COCKPIT_CONTROLS__
        <div id="driver-extras"></div>
__RADAR_PANEL__
__CIRCLE_PANEL__
__LINE_PANEL__
__SCREENS_PANEL__
__TRENDS_PANEL__
        <div id="engineer-tracking" class="tracking block">
          <h3 id="h-tracking"></h3>
          <p id="tracking-hint"></p>
        </div>
__PITS_PANEL__
      </div>
    </div>
  </section>
__LAPS_PANEL__
__BROADCAST_PANEL__
  <section id="camera-panel" aria-labelledby="camera-title" hidden>
    <h2>
      <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="5" width="13" height="14" rx="2"/><path d="M15 10l7-4v12l-7-4z"/></svg>
      <span id="camera-title"></span><button type="button" id="camera-auto" aria-pressed="false" disabled></button></h2>
    <p id="camera-locked"></p>
    <div class="camera-body">
      <div class="camera-pick">
        <span class="driver-select"><select id="camera-driver" disabled></select><span class="driver-caption" aria-hidden="true"></span></span>
        <span id="camera-speed"><b id="camera-kmh">—</b> <small>km/h</small></span>
      </div>
      <div class="camera-jumps">
        <button type="button" id="camera-leader" disabled></button>
        <button type="button" id="camera-ahead" disabled></button>
        <button type="button" id="camera-behind" disabled></button>
      </div>
      <div id="camera-views"></div>
      <div id="camera-shots" role="group" aria-labelledby="camera-shots-title">
        <span id="camera-shots-title"></span>
      </div>
      <div id="camera-hud" role="group" aria-labelledby="camera-hud-title" hidden>
        <span id="camera-hud-title"></span>
      </div>
      <div id="camera-alerts" role="region" tabindex="0" aria-labelledby="camera-title"></div>
      <div id="camera-status" role="status"></div>
      <p id="camera-hint"></p>
    </div>
  </section>
  <section id="map" aria-labelledby="h-map">
    <h2>
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m3 6 6-3 6 3 6-3v15l-6 3-6-3-6 3zm6-3v15m6-12v15"/></svg>
      <span id="h-map"></span>
      <span class="map-zoom">
        <button type="button" class="map-action" id="map-zoom-out" aria-controls="track-map" disabled>−</button>
        <button type="button" class="map-action" id="map-zoom-reset" aria-controls="track-map" disabled>
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9V4h5m6 0h5v5m0 6v5h-5m-6 0H4v-5"/>
            <circle cx="12" cy="12" r="3"/></svg>
        </button>
        <button type="button" class="map-action" id="map-zoom-in" aria-controls="track-map" disabled>+</button>
      </span>
      __MAP_LAYERS__
      <label class="follow-choice">
        <span id="follow-label"></span>
        <span class="driver-select"><select id="map-follow" aria-controls="track-map" disabled></select><span class="driver-caption" aria-hidden="true"></span></span>
      </label>
      <button type="button" id="map-expand" aria-controls="map" aria-expanded="false">
        <svg viewBox="0 0 16 16" aria-hidden="true"><path class="bc-expand" d="M2 6V2h4m4 0h4v4m0 4v4h-4m-4 0H2v-4"/><path class="bc-shrink" d="M7 3 2 8l5 5M2 8h12"/></svg>
        <span id="map-expand-label"></span>
      </button>
    </h2>
    <div class="map-body" id="map-body">
      <div class="circuit">
        <canvas id="track-map" tabindex="-1" aria-labelledby="h-map" aria-describedby="board-hint"></canvas>
        <div class="waiting" id="map-empty">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/></svg>
          <span id="map-message"></span>
        </div>
      </div>
      <div class="legend" id="legend" hidden></div>
    </div>
    <div id="history">
      <div class="history-head">
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 12h4l3-8 4 16 3-8h4"/></svg>
        <h3 id="log-label"></h3>
        <label><input id="log-key" type="checkbox" aria-controls="session-log"><span id="log-key-label"></span></label>
      </div>
      <ol id="session-log" aria-labelledby="log-label" tabindex="0"></ol>
    </div>
  </section>
</main>
<div id="driver-menu" role="group" aria-labelledby="menu-driver" hidden>
  <strong id="menu-driver"></strong>
__SLOT_ACTIONS__
  <button type="button" data-action="camera"><svg id="menu-icon" aria-hidden="true" viewBox="0 0 24 24"></svg><span id="menu-camera"></span></button>
  <button type="button" data-action="lfs" hidden><svg aria-hidden="true" viewBox="0 0 24 24"><rect x="2" y="5" width="13" height="14" rx="2"/><path d="M15 10l7-4v12l-7-4z"/></svg><span id="menu-lfs"></span></button>
</div>
<script>
"use strict";
// The comparison colours are local to Observer.
const slotColours = __PAIR_COLOURS__;
const comparisonSides = Object.keys(slotColours);
const MAP_COLORS = {...__MAP_ARROW_HEX__, ...slotColours, ...__MAP_PODIUM_HEX__};
const MAP_STYLE = __MAP_STYLE__;
const LEARNT = __LEARNT__;
const PODIUM = [null,"gold","silver","bronze"];
const CAR = __CAR__;
let T = {}, track = null, trackName = null, last = null, lastSeen = 0, asking = false;
// A track without a road of its own, such as an open configuration: where the picture of
// its environment lies and what a map opens on. Never together with ``track``.
let venue = null;
let loadingTrack = null, retryTrackAt = 0;
const LOST_MS = 4000;  // this long without an answer, and the page says there is no signal
const POLL_MS = 100;
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
const say = (key, facts = {}) => String(T[key] ?? key).replace(/\{(\w+)\}/g, (_, k) => facts[k] ?? "");

function lapTime(ms) {
  if (ms == null || ms <= 0) return "—";
  const m = Math.floor(ms / 60000), s = (ms % 60000) / 1000;
  return (m ? m + ":" + s.toFixed(3).padStart(6, "0") : s.toFixed(3));
}
function lapClock(ms) {
  // The lap in progress, to the tenth of a second: all the eye can follow.
  if (ms == null || ms < 0) return "";
  const tenths = Math.floor(ms / 100);
  return Math.floor(tenths / 600) + ":" + ((tenths % 600) / 10).toFixed(1).padStart(4, "0");
}
function signed(seconds, digits = 1, zeroSign = "") {
  const shown = Number(seconds).toFixed(digits);
  return (shown > 0 ? "+" : (shown < 0 ? "−" : zeroSign)) + shown.replace("-", "");
}
function gap(seconds, ms, lapsDown) {
  // The gap on the road in a race, to the tenth of a second: it is live.
  if (lapsDown > 0) return "+" + lapsDown + " " + lapUnit(lapsDown);
  const live = Number.isFinite(seconds) ? seconds : Number.isFinite(ms) ? ms / 1000 : null;
  return live == null ? "" : "+" + live.toFixed(1);
}
// Between two best laps nothing moves, so it is told to the millisecond.
const bestGap = ms => Number.isFinite(ms) ? "+" + (ms / 1000).toFixed(3) : "";
// Every piece below is HTML made here; what comes from the game goes through esc().
const arrow = (r) => r.move > 0 ? '<span class="arrow up">▲</span>'
  : (r.move < 0 ? '<span class="arrow down">▼</span>' : "");
// Keep the completed record separate from the next attempt. Older timing
// pictures may have only the raw times, without Studio's display marks.
function lapClass(r) {
  if (["fastest","pb","bad"].includes(r.last_mark)) return r.last_mark;
  if (!(r.last_ms > 0 && r.best_ms > 0)) return "";
  if (r.last_ms === r.best_ms) return r.fastest ? "fastest" : "pb";
  return r.last_ms > r.best_ms ? "bad" : "";
}
const bestClass = r => r?.fastest && r.best_ms > 0 ? "fastest" : "";
const recordLabel = mode => mode === "qualifying" ? say("pole")
  : mode === "practice" ? say("me_session_best") : say("bc_fastest");
function progressClass(state,r) {
  if (!state.live || r.pit || r.finished || r.events?.off_path || r.events?.retired) return "";
  if (r.progress) return r.progress === "pb" ? "gaining" : r.progress === "bad" ? "losing" : "";
  const delta = splitGain(r,r,state.session.sectors);
  return delta < 0 ? "gaining" : delta > 0 ? "losing" : "";
}
function timingPlace(state,r,withPrefix = false) {
  const record = bestClass(r), progress = progressClass(state,r);
  const place = esc(r.pos ?? "");
  const text = withPrefix ? "P" + place : place;
  if (!record && !progress) return text;
  const notes = [];
  if (record) notes.push(recordLabel(state.session.mode) + " " + lapTime(r.best_ms));
  if (progress) {
    const change = splitGain(r,r,state.session.sectors);
    const label = progress === "gaining" ? say("lap_gaining") : say("lap_losing");
    notes.push(label + (change == null ? "" : " " + signed(change/1000,3) + " s"));
  }
  const title = esc(notes.join(" · "));
  return '<span class="timing-place ' + (record+" "+progress).trim() + '" title="' + title
    + '" aria-label="P' + place + ' · ' + title + '">' + text + '</span>';
}
function gapClass(state,r,leader) {
  if (!state.live || state.session.mode !== "race" || r.pos === 1 || r.pit ||
      r.finished || (leader && r.laps_down > 0)) return "";
  const change = leader ? r.gap_change_ms : r.int_change_ms;
  return Number.isFinite(change) && change !== 0 ? tone(change,true,0) : "";
}
// Keep reported penalties separate from the position, flags and timing.
function penaltyBadge(r) {
  if (!r.penalty) return "";
  const label = r.penalty === "DT" ? say("penalty_dt") : r.penalty === "SG" ? say("penalty_sg")
    : say("penalty_time", {time:r.penalty});
  return `<span role="img" class="penalty" aria-label="${esc(label)}" title="${esc(label)}">${esc(r.penalty)}</span>`;
}

const NOTICE_ICONS = {
  "map-focus":'<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="8"/><path d="M12 1v4m0 14v4M1 12h4m14 0h4"/></g><circle cx="12" cy="12" r="3" fill="currentColor" stroke="none"/>',
  warning:'<path d="M12 2 23 21H1ZM12 9V14M12 17v.2"/>',
  retired:'<rect x="4" y="4" width="16" height="16" rx="2"/><path d="M8 8 16 16M8 16 16 8"/>',
  repairing:'<path d="M21 6 16 10 13 7 17 2A7 7 0 0 0 9 11L2 18 6 22 13 15A7 7 0 0 0 21 6Z"/>',
};
NOTICE_ICONS.repaired = NOTICE_ICONS.repairing;
function notice(kind, label) {
  const text = esc(label);
  return `<span class="notice ${kind}" role="img" aria-label="${text}" title="${text}">`
    + `<svg aria-hidden="true" viewBox="0 0 24 24">${NOTICE_ICONS[kind]}</svg></span>`;
}

// Share the same active warnings across the standings and the driver cards.
function standingsSignals(state, r) {
  if (state.live === false) return "";
  const signals = penaltyBadge(r) + (r.events?.retired ? notice("retired",say("event_retired")) : "");
  return signals ? '<span class="row-signals">' + signals + '</span>' : "";
}

// Each split replaces just one cell. The finish is also the start of
// the next lap, so give the newly timed final sector a few seconds in full.
// Store the light on the sample before it enters the video archive. Replaying
// it must never consult the live car's most recent crossing.
const FINISH_HOLD_MS = 4000;
function updateSectorLights(state, now) {
  const s = state.session, old = last?.session;
  const replay = !!s.replay && Number.isFinite(s.replay_ms);
  const clock = replay ? s.replay_ms : now;
  const continuous = state.live && last?.live && now - lastSeen <= LOST_MS &&
    s.epoch === old.epoch && s.track === old.track && s.mode === old.mode &&
    s.sectors && s.sectors === old.sectors && !!s.replay === !!old.replay &&
    (!s.replay || (replay && Number.isFinite(old.replay_ms) && clock >= old.replay_ms));
  const known = continuous ? new Map(last.rows.map(r => [driverKey(r), r])) : null;
  for (const r of state.rows) {
    const id = driverKey(r), before = id && known?.get(id);
    let until = 0;
    if (before && stintKey(before) === stintKey(r) && !(r.lap < before.lap)) {
      const crossed = r.lap === before.lap + 1 || (r.last_ms > 0 && r.last_ms !== before.last_ms);
      until = crossed ? clock + FINISH_HOLD_MS : before.finishUntil;
    }
    if (until > clock) r.finishUntil = until;
    else if (r.finishUntil) delete r.finishUntil;
  }
}
const MARKS = ["", " pb", " fastest"];
function markClass(sector,r,i) {
  if (!sector) return "";
  if (sector.mark === 2 || sector.mark === 1) return MARKS[sector.mark];
  const ref = r?.best_lap_sectors_ms;
  if (!(sector.ms > 0 && ref?.[i] > 0 && r.best_ms > 0) ||
      ref.reduce((a,b)=>a+b,0) !== r.best_ms) return "";
  return sector.ms < ref[i] ? " pb" : sector.ms > ref[i] ? " bad" : "";
}
const sectorOf = (r, i) => r.current_sectors?.[i] ?? r.sectors?.[i] ?? null;
function sectorAge(r, i) {
  if (r.current_sectors?.[i] || !r.sectors?.[i] || r.finished) return "";
  if (i === r.sectors.length - 1 && r.finishUntil) return "";
  return " previous-sector";
}
// The same reading in the standings, on the cards and in the engineer's table.
function sectorReading(r, i) {
  const sector = sectorOf(r,i);
  return [lapTime(sector?.ms), (markClass(sector,r,i) + sectorAge(r,i)).trim()];
}

// Each browser chooses independently. Neither the LFS camera nor the car
// that supplies the detailed telemetry changes when a row is inspected.
let inspected = null, followed = null, revealRow = false;
const previousMarkup = new WeakMap();
function updateMarkup(node, html) {
  if (previousMarkup.get(node) === html) return;
  node.innerHTML = html;
  previousMarkup.set(node, html);
}
function updateText(node, text) {
  if (node.textContent !== text) node.textContent = text;
}
// The browser rewrites a transform in its own words, so that reading it back does not
// say whether it is the same.
const transforms = new WeakMap();
function transformed(node, transform) {
  if (transforms.get(node) === transform) return;
  node.style.transform = transform;
  transforms.set(node, transform);
}
// Even repeating hidden=true or disabled=true can invalidate browser styles.
function updateHidden(node, hidden) {
  if (node.hidden !== hidden) node.hidden = hidden;
}
function updateDisabled(node, disabled) {
  if (node.disabled !== disabled) node.disabled = disabled;
}

// Decoration is never part of a driver's identity, menu value or accessible name.
function paintedName(row) {
  const runs = row?.name_runs;
  if (!Array.isArray(runs) || !runs.length || runs.length > 24 || typeof row.name !== "string") return "";
  let joined = "", html = "";
  for (const run of runs) {
    if (!Array.isArray(run) || run.length !== 2) return "";
    const [code,text] = run;
    if (!Number.isInteger(code) || code < 0 || code > 8 || typeof text !== "string" || !text) return "";
    joined += text;
    html += code === 8 ? esc(text) : `<span class="lfs-ink c${code}">${esc(text)}</span>`;
  }
  return joined === row.name && runs.some(([code]) => code !== 8) ? html : "";
}

function driverHeading(r) {
  const name = paintedName(r);
  return name ? `<div class="me-name">${name}</div>` : `<div class="me-name">${esc(r.name)}</div>`;
}

function driverKey(r) {
  return Number.isInteger(r.plid) && r.plid > 0 ? r.plid : null;
}

// A PLID is an address. The session entry survives a driver handover and
// changes when that address is reassigned, even if the new driver has the same name.
function entryKey(row) {
  return Number.isSafeInteger(row.entry_id) && row.entry_id > 0 ? row.entry_id : null;
}

function handoverNumber(row) {
  const count = row.handover?.count;
  return Number.isSafeInteger(count) && count > 0 ? count : 0;
}

// Unlike the car selectors, transient lights belong to a single driver.
function stintKey(row) {
  const entry = entryKey(row);
  return entry == null ? "name:" + esc(row.name) : entry + ":" + handoverNumber(row);
}

function handoverNames(change, current) {
  const previous = {name:change.previous, name_runs:change.previous_runs};
  const before = previous.name ? paintedName(previous) || esc(previous.name) : "—";
  return "<b>" + before + "</b> → <b>" + (paintedName(current) || esc(current.name)) + "</b>";
}

function driverRef(state, r) {
  return {id:driverKey(r), entry:entryKey(r), handover:handoverNumber(r), name:esc(r.name),
    lap:r.lap, track:state.session.track, mode:state.session.mode, epoch:state.session.epoch};
}

function matchDriverRef(state, ref, exactDriver = false) {
  if (!ref) return null;
  const r = state.rows.find(row => driverKey(row) === ref.id);
  if (!r || entryKey(r) !== ref.entry || state.session.track !== ref.track || state.session.epoch !== ref.epoch
      || state.session.mode !== ref.mode ||
      (r.lap != null && r.lap < ref.lap && !broadcast?.delayed())) return null;
  const name = esc(r.name), handover = handoverNumber(r);
  // Pending choices target one driver, even when both use the same name.
  if ((name !== ref.name && (exactDriver || !ref.entry))
      || (exactDriver && handover !== ref.handover)) return null;
  ref.name = name;
  ref.handover = handover;
  if (r.lap != null && !broadcast?.delayed()) ref.lap = r.lap;
  return r;
}

// A history jump rebuilds the MPR roster. Only the browser that requested
// it can carry display choices across the confirmed change of epoch.
let replaySelection = null;
const displaySelections = () => ({...slots,followed,inspected});
function rememberReplaySelection(state) {
  replaySelection = null;
  const s = state?.session;
  if (!state?.live || !s?.replay || !s.track || !s.mode || !Number.isSafeInteger(s.epoch)) return;
  const picks = new Map();
  for (const [key,ref] of Object.entries(displaySelections())) {
    if (!ref?.name?.trim() || !matchDriverRef(state,{...ref},true) ||
        state.rows.filter(row => driverKey(row) === ref.id).length !== 1) continue;
    picks.set(key,{ref,name:ref.name,handover:ref.handover});
  }
  if (!picks.size) return;
  // InSim can take up to 90 seconds to seek in a long replay.
  const saved = {track:s.track,mode:s.mode,from:s.epoch,picks,until:Date.now()+95000};
  replaySelection = saved;
  return () => { if (replaySelection === saved) replaySelection = null; };
}

function restoreReplaySelection(state) {
  const saved = replaySelection, s = state.session;
  const changed = s.epoch !== saved.from, now = Date.now();
  const confirmed = Number.isSafeInteger(s.epoch) && s.replay_from_epoch === saved.from;
  const sameReplay = state.live && s.replay && s.track === saved.track && s.mode === saved.mode;
  if (now > saved.until || (s.track && s.track !== saved.track) ||
      (saved.to != null && s.epoch !== saved.to) ||
      (state.rows.length && !sameReplay) ||
      (changed && !confirmed && (state.rows.length || s.epoch != null))) {
    replaySelection = null;
    return;
  }
  if (changed && confirmed && saved.to == null) {
    saved.to = s.epoch;
    // Positions can arrive after the grid. Do not wait for a later join.
    saved.until = Math.min(saved.until,now+3000);
  }
  const current = displaySelections();
  for (const [key,pick] of saved.picks) {
    const ref = pick.ref;
    if (current[key] !== ref && (current[key] || !pick.cleared)) {
      saved.picks.delete(key);  // A newer choice in this browser wins.
      continue;
    }
    if (!state.rows.length) { pick.cleared = true; continue; }
    const rows = state.rows.filter(row => driverKey(row) === ref.id);
    if (!changed) {
      if (rows.length !== 1 || entryKey(rows[0]) !== ref.entry ||
          handoverNumber(rows[0]) !== pick.handover || esc(rows[0].name) !== pick.name)
        saved.picks.delete(key);
      continue;
    }
    pick.cleared = true;
    if (!rows.length) continue;
    const row = rows[0];
    if (rows.length !== 1 || esc(row.name) !== pick.name ||
        (pick.waiting && !matchDriverRef(state,pick.waiting,true))) {
      saved.picks.delete(key);
      continue;
    }
    if (key === "followed" && !hasPosition(row)) {
      pick.waiting = driverRef(state,row);
      continue;
    }
    if (key === "followed") followed = driverRef(state,row);
    else if (key === "inspected") inspected = driverRef(state,row);
    else chooseSide(state,key,row);
    saved.picks.delete(key);
  }
  if (!saved.picks.size) replaySelection = null;
}

function resolveDriver(state) {
  // An empty frame between recorded samples has no roster to validate.
  // Show no selection until a real frame can confirm the same entries.
  if (state.missingTiming) return null;
  if (replaySelection) restoreReplaySelection(state);
  // A reused player ID must never inherit a card or a highlight.
  for (const side of comparisonSides) {
    if (slots[side] && !matchDriverRef(state,slots[side])) chooseSide(state,side,null);
  }
  const picked = matchDriverRef(state,inspected);
  if (!picked) inspected = null;
  return picked;
}

// Locating a driver never fills a card or redirects the map camera.
function inspectDriver(id) {
  replaySelection?.picks.delete("inspected");
  const state = currentState();
  const car = id == null ? null : state.rows.find(row => driverKey(row) === id);
  inspected = car ? driverRef(state,car) : null;
  revealRow = !!inspected;
  drawBoard(state);
  refreshMap(state);
}
// Another click on the located driver lets go.
const toggleDriver = id => inspectDriver(inspected?.id === id ? null : id);

// The menu stays with the same driver through overtakes and map movement.
let driverMenu = null;
function closeDriverMenu(restore = false) {
  if (!driverMenu) return;
  const {origin} = driverMenu;
  driverMenu = null;
  $("driver-menu").hidden = true;
  if (restore) origin.focus({preventScroll:true});
}
function syncDriverMenu(state) {
  if (!driverMenu) return;
  const driver = matchDriverRef(state,driverMenu.ref);
  if (!state.live || !driver) return closeDriverMenu();
  const name = paintedName(driver);
  if (name !== driverMenu.painted || driver.name !== driverMenu.name) {
    driverMenu.painted = name;
    driverMenu.name = driver.name;
    if (name) $("menu-driver").innerHTML = name;
    else $("menu-driver").textContent = driver.name;
  }
  const side = sideOf(driverKey(driver));
  const camera = followable(state,driver) && (followed?.id === driverKey(driver) ? "full" : "zoom");
  // LFS shows the live session. An earlier moment cannot choose its shot.
  const shot = broadcast?.delayed() ? "" : lfsCamera?.shot(driver) || "";
  if (driverMenu.side === side && driverMenu.camera === camera && driverMenu.shot === shot) return;
  Object.assign(driverMenu,{side,camera,shot});
  for (const key of comparisonSides) {
    const label = cardNode("menu",key);
    label.parentElement.disabled = !!side && side !== key;
    label.textContent = side === key ? say("clear_side",{side:key}) : say("mark_side",{side:key});
  }
  $("menu-camera").parentElement.disabled = !camera;
  $("menu-camera").textContent = camera === "full" ? say("map_full") : say("map_follow");
  const focus = $("menu-lfs");
  focus.parentElement.hidden = !shot;
  focus.parentElement.disabled = shot !== "cut";
  focus.textContent = shot === "on" ? say("cam_on_air") : say("cam_focus");
}
function openDriverMenu(event,ref,origin) {
  if (!last || !ref) return;
  const state = currentState(), driver = matchDriverRef(state,ref);
  if (!state.live || !driver) return;
  event.preventDefault();
  driverMenu = {ref,origin};
  const menu = $("driver-menu");
  syncDriverMenu(state);
  menu.hidden = false;
  const fit = (point,size,limit) => Math.max(8,Math.min(point,limit - size - 8));
  menu.style.left = fit(event.clientX + 8,menu.offsetWidth,window.innerWidth) + "px";
  menu.style.top = fit(event.clientY + 6,menu.offsetHeight,window.innerHeight) + "px";
  menu.querySelector("button:enabled").focus({preventScroll:true});
}
function applyDriverAction(action) {
  if (!driverMenu || !last) return;
  const state = currentState(), car = matchDriverRef(state,driverMenu.ref,true);
  closeDriverMenu(true);
  if (!state.live || !car) return;
  if (action === "lfs") lfsCamera?.cut(car);
  else if (action === "camera") {
    if (!followable(state,car)) return;
    replaySelection?.picks.delete("followed");
    followed = followed?.id === driverKey(car) ? null : driverRef(state,car);
    refreshMap(state);
  } else {
    chooseSide(state,action,sideOf(driverKey(car)) === action ? null : car);
    draw();
  }
}

// Guard the entire dashboard, including drags starting on a header, a
// video or an already scrolled panel. Keep taps, sideways pans and zoom.
function setupTouchScroll() {
  const root = document.documentElement, viewport = globalThis.visualViewport;
  let drag = null, frame = 0, enabled = false;
  const stop = () => {
    if (frame) cancelAnimationFrame(frame);
    frame = 0;
    drag = null;
  };
  function keepOffset() {
    if (enabled && root.scrollTop < 8) root.scrollTop = 8;
  }
  function syncViewport() {
    const normal = !(viewport?.scale > 1);
    if (enabled !== normal) {
      stop();
      enabled = normal;
      root.toggleAttribute("data-touch-scroll",enabled);
    }
    keepOffset();
  }
  if (!(globalThis.navigator?.maxTouchPoints > 0 || globalThis.matchMedia?.("(any-pointer: coarse)").matches)) return;
  syncViewport();
  window.addEventListener("scroll",keepOffset,{passive:true});
  window.addEventListener("pageshow",syncViewport);
  window.addEventListener("resize",syncViewport);
  viewport?.addEventListener("resize",syncViewport);
  function scroll(nodes, delta) {
    let moved = false;
    for (const node of nodes) {
      const before = node.scrollTop;
      node.scrollTop = Math.max(0,Math.min(node.scrollHeight-node.clientHeight,before+delta));
      const step = node.scrollTop-before;
      moved ||= !!step;
      delta -= step;
      if (Math.abs(delta)<1 || getComputedStyle(node).overscrollBehaviorY !== "auto") break;
    }
    return moved;
  }
  document.addEventListener("touchstart", e => {
    stop();
    if (!enabled || e.touches.length !== 1) return;
    const point = e.touches[0];
    const nodes = e.composedPath().filter(node =>
      node.nodeType === 1 && node !== root && node !== document.body && node.scrollHeight > node.clientHeight &&
      /^(auto|scroll)$/.test(getComputedStyle(node).overflowY));
    drag = {nodes,x:point.clientX,y:point.clientY,time:e.timeStamp,speed:0,vertical:false};
  },{passive:true,capture:true});
  document.addEventListener("touchmove", e => {
    if (!drag || e.touches.length !== 1 || !e.cancelable) return;
    const p = e.touches[0], dy = p.clientY - drag.y;
    if (!drag.vertical && Math.abs(dy) <= Math.abs(p.clientX - drag.x)) return;
    drag.vertical = true;
    e.preventDefault();
    scroll(drag.nodes,-dy);
    drag.speed = Math.max(-2.5,Math.min(2.5,-dy/Math.max(8,e.timeStamp-drag.time)));
    drag.time = e.timeStamp;
    drag.y = p.clientY;
  },{passive:false,capture:true});
  document.addEventListener("touchcancel",stop,{passive:true,capture:true});
  document.addEventListener("touchend", e => {
    const gesture = drag;
    stop();
    if (!gesture?.vertical || !gesture.nodes.length || e.timeStamp-gesture.time > 80) return;
    let speed = gesture.speed, lastTime = performance.now();
    function coast(now) {
      frame = 0;
      const step = Math.min(32,Math.max(1,now-lastTime));
      lastTime = now;
      const moved = scroll(gesture.nodes,speed*step);
      speed *= Math.exp(-step/160);
      if (moved && Math.abs(speed)>.05) frame = requestAnimationFrame(coast);
    }
    frame = requestAnimationFrame(coast);
  },{passive:true,capture:true});
}

function setupInspection() {
  const rows = $("rows"), touch = !!globalThis.matchMedia?.("(pointer: coarse)").matches;
  $("board-hint").textContent = touch ? say("driver_hint_touch") : say("driver_hint");
  setupMapSelection($("track-map"));
  rows.addEventListener("click", event => {
    const row = event.target.closest("tr[data-driver]");
    if (row && last) toggleDriver(Number(row.dataset.driver));
  });
  const options = event => {
    const row = event.target.closest("tr[data-driver]");
    if (!row || !last) return;
    const state = currentState();
    const car = state.rows.find(r => driverKey(r) === Number(row.dataset.driver));
    if (car) openDriverMenu(event,driverRef(state,car),row.querySelector("button.identity"));
  };
  rows.addEventListener("contextmenu",options);
  onHold(rows,options);
  const menu = $("driver-menu");
  $("menu-icon").innerHTML = NOTICE_ICONS["map-focus"];
  menu.addEventListener("click", event => {
    const button = event.target.closest("button:enabled");
    if (button) applyDriverAction(button.dataset.action);
  });
  const dismissOutside = e => {
    if (driverMenu && !menu.contains(e.target)) closeDriverMenu();
  };
  document.addEventListener("pointerdown",dismissOutside);
  document.addEventListener("focusin",dismissOutside);
  window.addEventListener("blur",() => closeDriverMenu());
  window.addEventListener("resize",() => closeDriverMenu());
  document.addEventListener("keydown", event => {
    if (event.key !== "Escape" || event.target?.tagName === "SELECT") return;
    if (driverMenu) return closeDriverMenu(true);
    if (!inspected) return;
    const button = $("rows").querySelector("tr.selected button");
    inspectDriver(null);
    button?.focus();
  });
}

__DIAL_JS__
__RADAR_JS__
__CIRCLE_JS__
__LINE_JS__
__PITS_JS__
__HIGHLIGHT_SCRIPT__
__VIDEO_JS__
__PEER_JS__
__BROADCAST_JS__

function timingFact(label, value, cls = "") {
  return `<div class="fact"><div class="k">${esc(label)}</div><div class="v ${cls}">${esc(value || "—")}</div></div>`;
}

function sectorDeltas(r, count, reference) {
  const delta = Array.from({length:count}, (_, i) => {
    const current = !!r.current_sectors?.[i];
    const value = current ? r.current_sectors[i] : r.sectors?.length === count ? r.sectors[i] : null;
    const ms = reference(i, current);
    return value && ms > 0 ? (value.ms - ms) / 1000 : null;
  });
  return delta.some(Number.isFinite) ? delta : null;
}

function matchedSector(state, r, other, i, current) {
  // At the line one car can already be on the next lap. Match by
  // actual lap number, never by the two latest cells on screen.
  const race = state.session.mode === "race", lap = r.lap - (current ? 0 : 1);
  if (race && (!(lap > 0) || !(other.lap > 0))) return null;
  if (race ? lap === other.lap : current) return other.current_sectors?.[i];
  if (race && lap !== other.lap - 1) return null;
  return other.sectors?.length === state.session.sectors ? other.sectors[i] : null;
}

function driverDeltas(state, r, other) {
  return sectorDeltas(r, state.session.sectors, (i, current) =>
    matchedSector(state,r,other,i,current)?.ms);
}

// One reading of a driver for the standings and for the cards: the text, still
// to be escaped, and its mark.
function timingReadings(state, r) {
  const race = state.session.mode === "race", first = r.pos === 1;
  const behind = race ? gap(r.gap_s, r.gap_ms, r.laps_down) : bestGap(r.gap_ms);
  return {
    lap: [r.lap ?? "", ""],
    gap: [first ? "" : behind, gapClass(state,r,true)],
    int: [first ? "" : gap(r.int_s, r.int_ms, 0), gapClass(state,r,false)],
    last: [lapTime(r.last_ms), lapClass(r)],
    best: [lapTime(r.best_ms), bestClass(r)],
  };
}

const boardCars = new Map();
const boardEntries = new WeakMap();

function drawBoard(state) {
  void syncLog(last?.event_revision ?? state.event_revision);
  const picked = resolveDriver(state);
  if (driverMenu) syncDriverMenu(state);
  // Resolve identities above even while hidden. Repaint only the panels
  // visible in this layout, keeping a pending map selection for the table.
  const view = workspace?.dataset.view;
  if (workspace?.dataset.fullscreen) return;
  if (view !== "map") drawTracking(state);
  if (view === "driver" || (view === "broadcast" && workspace.classList.contains("bc-controls"))) return;
  if (workspace && compactScreen() && view !== "overview" && view !== "broadcast") return;
  drawHighlights(state);
  const race = state.session.mode === "race", count = state.session.sectors || 0;
  // One column per timing sector, after the last lap.
  const sectors = Array.from({length: count}, (_, i) => ["sec", "h_sector", 1, i]);
  const cols = race
    ? [["pos", "h_pos"], ["name", "h_driver"], ["lap", "h_lap", 1], ["gap", "h_gap"], ["int", "h_int"], ["last", "h_last", 1], ...sectors, ["best", "h_best"], ["pit", "h_pit", 1]]
    : [["pos", "h_pos"], ["name", "h_driver"], ["best", "h_best"], ["gap", "h_diff"], ["last", "h_last", 1], ...sectors, ["lap", "h_lap", 1]];
  // With sectors the table is given more of the width, where the screen has it.
  const main = document.querySelector("main");
  main.classList.toggle("with-sectors", count > 0);
  main.classList.toggle("s4", count > 3);
  updateMarkup($("head"), cols.map(([c, key, narrow, i]) =>
    `<th class="${c}${narrow ? " hide-narrow" : ""}">${esc(say(key, {n: i + 1}))}</th>`).join(""));
  const body = $("rows"), kept = new Set();
  $("board").classList.toggle("has-grid", race && state.rows.some(r => r.grid_pos > 0));
  // Keep the same button through polling and position changes. A redraw
  // between pointer-down and pointer-up must not select a different car.
  state.rows.forEach((r, index) => {
    const id = driverKey(r), key = id ?? ("missing-" + index);
    kept.add(key);
    let tr = boardCars.get(key);
    const entry = entryKey(r);
    if (tr && boardEntries.get(tr) !== entry) {
      // Drop the former button, including any pending click or keyboard focus.
      tr.remove();
      tr = null;
    }
    if (!tr) {
      tr = document.createElement("tr");
      if (id != null) tr.dataset.driver = id;
      boardEntries.set(tr,entry);
      boardCars.set(key, tr);
    }
    if (body.children[index] !== tr) body.insertBefore(tr, body.children[index] || null);
    tr.classList.toggle("me", !!r.me);
    tr.classList.toggle("selected", r === picked);
    const read = timingReadings(state,r);
    const cell = {
      pos: timingPlace(state,r) + arrow(r) + (race ? gridDelta(r) : ""),
      name: esc(r.name), pit: esc(r.stops || ""),
    };
    if (tr.cells.length !== cols.length) {
      tr.replaceChildren();
      for (const [c, _k, narrow] of cols) {
        const td = tr.insertCell();
        td.className = c + (narrow ? " hide-narrow" : "");
        if (c === "name" && id != null) {
          const button = document.createElement("button");
          button.type = "button";
          button.className = "identity";
          button.setAttribute("aria-controls", "track-map");
          td.append(button);
        }
      }
    }
    cols.forEach(([c, _k, narrow, i], column) => {
      const td = tr.cells[column];
      const [text,tag] = c === "sec" ? sectorReading(r,i) : read[c] ?? ["",""];
      const cls = [c,tag,narrow ? "hide-narrow" : ""].filter(Boolean).join(" ");
      if (td.className !== cls) td.className = cls;
      let shown = cell[c] ?? esc(text);
      if (c === "name") {
        shown = '<span title="' + esc(r.name) + '">' + (paintedName(r) || shown) + "</span>"
          + comparisonBadge(id) + standingsSignals(state,r);
        if (id != null) {
          const button = td.firstElementChild;
          pressed(button,r === picked);
          updateMarkup(button, shown);
          return;
        }
      }
      updateMarkup(td, shown);
    });
  });
  for (const [key, tr] of boardCars) {
    if (!kept.has(key)) { tr.remove(); boardCars.delete(key); }
  }
  updateHidden($("waiting"),state.rows.length !== 0);
  updateHidden($("total"),!state.rows.length);
  updateText($("cars"),String(state.rows.length));
  // On a compact screen the table may only become visible on the next tab change.
  if (revealRow) {
    revealRow = false;
    if (picked) boardCars.get(driverKey(picked))?.scrollIntoView({block:"nearest"});
  }
}

function drawHeader(state, lost) {
  const s = state.session, race = s.mode === "race";
  updateText($("track"),s.track || "—");
  updateText($("mode"),say("mode_" + s.mode));
  updateText($("laps"),race && s.laps_total
    ? say("lap_of", {lap: Math.min(s.leader_lap, s.laps_total), total: s.laps_total}) : "");
  const best = state.fastest;
  const facts = best && {time:lapTime(best.ms),who:"{who}"};
  const fast = best ? esc(s.mode === "qualifying" ? say("pole_time",facts)
    : s.mode === "practice" ? say("practice_best",facts) : say("fastest",facts))
    .replace("{who}", () => paintedName(best) || esc(best.name)) : "";
  updateMarkup($("fast"), fast);
  const mark = $("state");
  const [message, status] = lost ? [say("no_signal"), "state lost"]
    : s.driver_away === true ? [say("driver_away"), "state away"]
    : broadcast?.delayed() ? [say("bc_delay"), "state paused"]
    : s.paused === true ? [say("paused"), "state paused"]
    : s.replay === true ? [say("replay"), "state replay"]
    : state.live ? [say("live"), "state live"] : [say("waiting"), "state"];
  updateText(mark,message);
  if (mark.className !== status) mark.className = status;
  // Keep the last classification, but retire live alerts even on a failed
  // request, when the board and driver panels are not redrawn.
  const offline = lost || !state.live;
  $("board").classList.toggle("offline", offline);
  $("driver").classList.toggle("offline", offline);
  $("detail").classList.toggle("offline", offline);
  if (offline) {
    resetWheels(); restInstruments(state); drawTraffic(); drawCircle();
  }
  // The lamp is lit while a car is slow or stopped where it is a danger. The
  // text names it, unless the race has been won: then the chequered flag is out.
  const flag = $("flag"), yellow = state.flags.yellow, finish = !!state.flags.finish;
  updateHidden(flag,offline || !state.rows.length);
  const flagClass = "flag " + (finish ? "finish" : yellow.length ? "yellow" : "green");
  if (flag.className !== flagClass) flag.className = flagClass;
  let shown = esc(say("flag_green"));
  if (finish) shown = signIcon("chequered") + esc(say("flag_finish"));
  else if (yellow.length) {
    const drivers = state.rows.filter(row => row.yellow);
    const names = yellow.slice(0, 3).map((text,index) => {
      const driver = drivers[index];
      return driver?.name === text ? paintedName(driver) || esc(text) : esc(text);
    });
    shown = '<span class="flag-label">' + esc(say("flag_yellow")) + '</span><span class="yellow-drivers"'
      + ' title="' + esc(yellow.join(", ")) + '">' + names.join(", ") + (yellow.length > 3 ? "…" : "") + "</span>";
  }
  updateMarkup(flag,flagLamp("yellow",yellow.length > 0) + shown);
  // How much of the race is done, by laps.
  const bar = $("progress");
  updateHidden(bar,!(race && s.laps_total && state.rows.length));
  const done = finish ? 1 : Math.max(0, Math.min(1, (s.leader_lap - 1) / (s.laps_total || 1)));
  $("progress-fill").style.width = (100 * done).toFixed(1) + "%";
}

function driverReference(state, r) {
  // In a race the leader can be whole laps ahead. In timed sessions it is
  // the difference between best laps, never the gap on the road.
  if (state.session.mode === "race") {
    if (r.pos === 1) return say("me_leader");
    const behind = gap(r.gap_s, r.gap_ms, r.laps_down);
    return behind ? say("me_gap_leader", {gap: r.laps_down > 0 ? behind : behind + " s"}) : "";
  }
  if (r.fastest) return recordLabel(state.session.mode);
  if (r.gap_ms == null || r.gap_ms < 0) return "";
  return say("me_gap_best", {gap: bestGap(r.gap_ms) + " s"});
}

// Keep the sign of a very small deficit that would otherwise round to zero.
const marginFigure = margin => margin !== 0 && Math.abs(margin) < 0.1
  ? (margin < 0 ? "−" : "+") + Math.abs(margin).toFixed(2) : signed(margin);
const fuelNote = margin => say("me_fuel_margin", {margin: decimal(marginFigure(margin))});

function sectorComparisons(state, r) {
  // Always subtract the reference from the observed driver's time. Positive
  // is a loss, whether the other car is ahead or behind in the standings.
  const count = state.session.sectors, rows = [];
  if (!state.live || !count) return rows;
  if (state.session.mode === "race") {
    if (!(r.pos > 0) || r.pit || r.finished || r.events?.retired) return rows;
    for (const offset of [-1, 1]) {
      const pos = r.pos + offset;
      if (pos < 1) continue;
      const other = state.rows.find(car => car.pos === pos);
      if (!other || other.pit || other.finished || other.events?.retired) continue;
      const side = offset < 0 ? say("me_ahead") : say("me_behind");
      rows.push({label:side + " · P" + pos, delta:driverDeltas(state, r, other)});
    }
  } else {
    const me = state.me;
    // A personal best set at the last finish is now the reference for
    // new splits. Older cells still use the benchmark they were set against.
    rows.push({label:say("me_previous_best"), delta:sectorDeltas(r, count, (i, current) =>
      (current ? r.best_lap_sectors_ms : me.previous_best_sectors_ms)?.[i])});
    if (state.session.mode === "qualifying") {
      const target = state.rows[r.pos === 1 ? 1 : 0];
      if (target?.best_ms > 0) rows.push({label:"P" + target.pos + " · " + lapTime(target.best_ms),
        delta:sectorDeltas(r, count, i => me.qualifying_ref_sectors_ms?.[i])});
    }
  }
  return rows;
}

function sectorTable(state, r, rows = sectorComparisons(state, r)) {
  const count = state.session.sectors;
  if (!count) return "";
  const headers = Array.from({length: count}, (_, i) => {
    const [time, tag] = sectorReading(r, i);
    return `<th scope="col"><span class="k">${esc(say("h_sector", {n: i + 1}))}</span>`
      + `<span class="${("v " + tag).trim()}">${esc(time)}</span></th>`;
  }).join("");
  const comparisons = rows.map(({label, delta}) => {
    const cells = Array.from({length: count}, (_, i) => {
      if (delta?.[i] == null) return '<td>—</td>';
      return `<td class="${(tone(delta[i], true, 3) + sectorAge(r, i)).trim()}">${esc(signed(delta[i], 3))}</td>`;
    }).join("");
    return `<tr class="comparison"><th scope="row">${esc(label)}</th>${cells}</tr>`;
  }).join("");
  return `<table class="sectors" aria-label="${esc(say("me_sectors"))}"><thead><tr>`
    + `<th scope="col" class="k">${esc(say("me_sector_times"))}</th>${headers}</tr></thead>`
    + `<tbody>${comparisons}</tbody></table>`;
}

// Only times and gaps use green and red. A warmer tyre is not necessarily better.
function tone(value, lessIsGood, digits = 1) {
  const shown = Number(value.toFixed(digits));
  return shown === 0 ? "" : ((shown < 0) === lessIsGood ? "good" : "bad");
}

__WHEELS_JS__

const decimal = value => ["es","fr","de","it","pt","ru","tr"].includes(T.lang) ? value.replace(".", ",") : value;
// Turkish writes the percent mark before the figure and after its sign: −%0,50.
const percentage = (text, gap = " ") => T.lang === "tr" ? text.replace(/^[+−]?/, "$&%") : text + gap + "%";
const percent = (n, digits) => Number.isFinite(n) ? percentage(decimal(n.toFixed(digits))) : "—";
function lapLabel(n, compact = false) {
  if (T.lang === "zh") return "第" + n + "圈";
  if (compact) return ({es:"V", fr:"T", de:"R", it:"G", pt:"V", ru:"К", tr:"T"}[T.lang] || "L") + n;
  return say("h_lap") + " " + n;
}
function lapUnit(value) {
  const n = Math.abs(value);
  if (T.lang === "ru") {
    if (!Number.isInteger(n)) return "круга";
    if (n % 100 >= 11 && n % 100 <= 14) return say("laps_down");
    if (n % 10 >= 2 && n % 10 <= 4) return "круга";
    return say(n % 10 === 1 ? "lap_down" : "laps_down");
  }
  return say((T.lang === "fr" ? n < 2 : n === 1) ? "lap_down" : "laps_down");
}
function fuelLaps(n, digits = 1) {
  if (!Number.isFinite(n)) return "—";
  const shown = n.toFixed(digits);
  return decimal(shown) + " " + lapUnit(Number(shown));
}
function fuelMetric(label, value) {
  return `<div><span>${esc(label)}</span><strong>${esc(value)}</strong></div>`;
}
function fuelFinish(margin) {
  if (!Number.isFinite(margin)) return "";
  const cls = margin < 0 ? "bad" : margin < 0.5 ? "low" : "good";
  return `<div class="fuel-margin ${cls}">${signIcon("chequered")}${esc(fuelNote(margin))}</div>`;
}

__SCREENS_JS__
__TRENDS_JS__
__LAYERS_JS__
__LAPS_JS__
__GAUGE_JS__
__COCKPIT_JS__
// What moves on the engineer's page, at the moment of *picture*. With reduced motion
// the needles and the levels go from reading to reading, and the cars still drive.
function moveInstruments(picture, state = picture) {
  const me = picture.live && picture.me;
  drawRadar(me?.radar,picture);
  drawLineDial(me ? picture : null);
  moveDash((stillPage() ? state.live && state.me : me) || {});
}
function restInstruments(state) {
  restCockpit(state);
  moveInstruments({live:false});
}
function drawDriver(state) {
  const me = state.me, r = me ? state.rows[me.row] : null;
  updateHidden($("driver"),!r);
  if (!r) {
    updateHidden($("driver-inputs"),true);
    restInstruments(state);
    updateMarkup($("driver-times"), "");
    updateMarkup($("driver-extras"), "");
    resetWheels();
    return;
  }
  if (workspace && workspace.dataset.view !== "driver") {
    restInstruments(state);
    return;
  }
  updateHidden($("driver-inputs"),false);
  drawDash(me,state.live);
  moveInstruments(seen(state),state);
  const lap = r.lap > 0 ? lapLabel(r.lap) : "";
  const reference = driverReference(state, r);
  const context = (lap ? `<span>${esc(lap)}</span>` : "")
    + (reference ? `<span class="reference">${esc(reference)}</span>` : "");
  // The dial above is live. This is the official difference at the last timing line.
  const delta = me.split_delta_ms == null ? null : me.split_delta_ms / 1000;
  const line = me.timing_sector ? say("h_sector", {n:me.timing_sector}) : say("finish");
  drawWheels(state, me, r);
  const fuel = strategy(me, state.live);
  const title =
    `<div class="me-top"><div class="me-pos">P${esc(r.pos ?? "—")}${arrow(r)}</div>`
    + '<div class="me-who">' + driverHeading(r)
    + standingsSignals(state,r)
    + (context ? '<div class="me-context">' + context + '</div>' : "") + "</div>" + raceGaps(state)
    + pilotLamps(state, r) + "</div>";
  updateMarkup($("driver-times"), title
    + `<div class="performance block"><h3>${esc(say("me_performance"))}`
    + (delta == null ? "" : `<span class="live-delta">${esc(say("me_delta_sub") + " · " + line)} `
      + `<strong class="${tone(delta, true, 3)}">${esc(signed(delta, 3, "+"))} s</strong></span>`)
    + '</h3><div class="times">' + timingFact(say("me_delta"), lapClock(me.lap_ms))
    + timingFact(say("h_last"), lapTime(r.last_ms), lapClass(r))
    + timingFact(say("me_pace"), lapTime(me.pace_3_ms))
    + timingFact(say("h_best"), lapTime(r.best_ms), bestClass(r)) + "</div>"
    + sectorTable(state, r) + "</div>");
  const receipt = state.live ? lastStop(me.last_stop) : "";
  updateMarkup($("driver-extras"), fuel + receipt);
  drawTraffic(state);
  drawCircle(state);
  drawPace(state);
  drawTyreTrends(state);
}

function drawLegend(state) {
  const legend = $("legend");
  const race = state.session.mode === "race";
  const own = state.me && state.rows?.[state.me.row]?.plid;
  const pair = comparisonSides.filter(side => slots[side] && slots[side].id !== own).join("");
  const kind = (state.me ? "driver" : "field") + (race ? "-race" : "-timed") + pair
    + (mapLine ? "-line" : "");
  if (legend.dataset.kind === kind) return;
  legend.dataset.kind = kind;
  const podium = [["gold", "lg_first"], ["silver", "lg_second"], ["bronze", "lg_third"]];
  const entries = state.me ? [["own", "h_me"]] : podium;
  const relative = state.me && race;
  if (relative) entries.push(...podium, ["pit", "h_pit"]);
  else entries.push(["unknown", "lg_other"]);
  for (const side of pair) entries.push([side, "h_driver"]);
  if (relative) {
    entries.push(["ahead", "me_ahead"], ["behind", "me_behind"],
      ["lap_ahead", "lg_lap_ahead"], ["lap_behind", "lg_lap_behind"]);
  } else {
    entries.push(["pit", "h_pit"]);
  }
  if (race) entries.push(["lapped", "lg_lapped"]);
  if (mapLine) entries.push(["line", "map_line"]);
  legend.innerHTML = entries.map(([role, key]) => {
    const colour = MAP_COLORS[role];
    const icon = colour ? `class="dot car" style="background:${colour}"` : `class="dot ${role}"`;
    const label = key === "h_driver" ? say(key) + " " + role : say(key);
    return `<span><i ${icon} aria-hidden="true"></i>${esc(label)}</span>`;
  }).join("");
}

// Reserve the outer edge of the selection halo when placing pit badges.
function markerExtent({r, selected}) {
  return selected ? r + 6 : r;
}

function podiumPlace(state,c) {
  // Use the full classification even if a car is off the map or outside the zoom.
  // The driver's own car stays green on the podium.
  if (c.me || !Number.isInteger(c.pos) || c.pos < 1 || c.pos > 3) return 0;
  // A race podium shows on every map.
  if (state.session.mode === "race") return c.pos;
  // Outside a race the order is a ranking of best laps, for spectators only.
  return !state.me && c.best_ms > 0 ? c.pos : 0;
}

function markColour({c, side, podium}) {
  const role = side || (podium ? PODIUM[podium] : c.me ? "own" : c.arrow);
  return MAP_COLORS[role] ?? MAP_COLORS.unknown;
}
// How a car looks on every map and instrument: the same arrow, whose colour says
// its place in the race and where it is against the observed driver.
function markOf(state,c = {}) {
  return {c, side:c.me ? null : sideOf(driverKey(c)), podium:podiumPlace(state,c),
    // By the standings' distance to the leader.
    lapped:state.session.mode === "race" && c.pos !== 1 && c.laps_down >= 1};
}
// It points up, round the point where the painter is.
function paintCar(g, r, colour, {lapped = false, turned = true} = {}) {
  g.lineJoin = "round";
  g.beginPath();
  if (turned) {
    CAR.points.forEach(([x,y],i) => i ? g.lineTo(x*r,y*r) : g.moveTo(x*r,y*r));
    g.closePath();
  } else {
    // Older snapshots and delayed cars have no reliable heading.
    g.rect(-.58*r, -.58*r, 1.16*r, 1.16*r);
  }
  g.strokeStyle = "#0b1118"; g.lineWidth = lapped ? 4 : 3; g.stroke();
  // Keep the arrow colour on the rim, with a dark centre even in traffic.
  g.fillStyle = lapped ? "#0b1118" : colour;
  g.fill();
  if (lapped) {
    g.strokeStyle = colour; g.lineWidth = 1.7; g.stroke();
  }
}

// InSim gives the direction of the nose, anticlockwise from north.
// Only the car rotates. Its pit marker stays upright.
function drawCar(g, mark) {
  const {c, x, y, r, selected} = mark;
  g.save();
  g.translate(x, y);
  if (selected) {
    g.beginPath();
    g.arc(0, 0, r + 3.5, 0, 2 * Math.PI);
    g.strokeStyle = "#0b1118"; g.lineWidth = 4; g.stroke();
    g.strokeStyle = "#fff"; g.lineWidth = 2; g.stroke();
  }
  const turned = Number.isFinite(c.heading_rad);
  if (turned) g.rotate(-c.heading_rad);
  paintCar(g, r, markColour(mark), {...mark,turned});
  g.restore();
}

// A close-up can leave the located driver out of the picture. The ring then waits
// at the edge, on the line from the centre to the car, with a tip towards it.
function drawAway(g, mark, box) {
  const w = box.width/2, h = box.height/2, inset = 18, r = 9;
  const dx = mark.x - w, dy = mark.y - h;
  const reach = Math.min((w-inset)/Math.abs(dx),(h-inset)/Math.abs(dy));
  g.save();
  g.translate(w + dx*reach,h + dy*reach);
  g.rotate(Math.atan2(dx,-dy));
  g.lineJoin = "round";
  g.beginPath();
  g.arc(0,0,r,-Math.PI/4,5*Math.PI/4);
  g.lineTo(0,-r*Math.SQRT2);
  g.closePath();
  g.strokeStyle = "#0b1118"; g.lineWidth = 5; g.stroke();
  g.fillStyle = "#0b1118"; g.fill();
  g.strokeStyle = "#fff"; g.lineWidth = 2; g.stroke();
  g.beginPath();
  g.arc(0,0,4.5,0,2*Math.PI);
  g.fillStyle = markColour(mark); g.fill();
  g.restore();
}

// Keep the arrow at the actual car, even when the pit lane and the
// straight are a few pixels apart. Move the labels into free space.
function mapLabels(marks, width, height, direction) {
  if (!marks.some(({c}) => c.pit)) return [];
  const occupied = marks.map(mark => {
    const size = markerExtent(mark);
    return {x:mark.x, y:mark.y, w:size, h:size};
  });
  if (direction) occupied.push(direction);
  const labels = [];
  const w = 9, h = 8;
  for (const mark of marks) {
    const {c, x, y} = mark;
    if (!c.pit) continue;
    const r = markerExtent(mark);
    const outside = x < width / 2 ? -1 : 1;
    const vertical = Math.abs(Math.cos(c.heading_rad ?? 0)) > .65;
    const sides = [[outside, 0], [-outside, 0]], ends = [[0, -1], [0, 1]];
    const choices = vertical ? [...sides, ...ends] : [...ends, ...sides];
    choices.push([outside, -1], [outside, 1], [-outside, -1], [-outside, 1]);
    let label;
    // On the grid, several cars may share a pixel. Search nearby rows
    // on either side before using a more distant label.
    for (let ring = 0; ring <= 4 && !label; ring++) {
      for (const [dx, dy] of choices) {
        const lx = Math.round(x + dx * (r + w + 1 + ring * 18));
        if (lx < w || lx + w > width) continue;
        const offsets = dx && !dy && ring ? [0, -1, 1, -2, 2, -3, 3] : [0];
        for (const offset of offsets) {
          const ly = Math.round(y + dy * (r + h + 1 + ring * 16) + offset * 16);
          if (ly < h || ly + h > height) continue;
          if (occupied.some(a => Math.abs(lx - a.x) < w + a.w && Math.abs(ly - a.y) < h + a.h)) continue;
          label = {x: lx, y: ly, w, h};
          break;
        }
        if (label) break;
      }
    }
    if (!label) continue;
    occupied.push(label);
    labels.push({x, y, label});
  }
  return labels;
}

function drawLabel(g, {label: {x, y}}) {
  g.textAlign = "center"; g.textBaseline = "middle";
  g.fillStyle = "#b6c6d6"; g.fillRect(x - 6, y - 6, 12, 12);
  g.font = "800 10px Segoe UI, system-ui, sans-serif";
  g.fillStyle = "#101418"; g.fillText("P", x, y);
}

// World-space gate lengths and colours match Studio. The lines stay
// behind all the arrows and pit markers, also when the map follows a car.
function gateReach(width,scale,road) {
  // Keep the ends visible past the sides of a car at circuit scale.
  return width ? Math.max(13,(width/2 + 4)*scale) : Math.max(12,road/2 + 5);
}

// The finish normal points from the driver's left edge to the right edge.
// Y is inverted on screen. Only the side of the stripe, never the driving
// direction, can change if there is not enough margin for the arrow.
function drawDirection(g,x,y,nx,ny,reach,box) {
  const acrossX = nx, acrossY = -ny, fx = acrossY, fy = -acrossX;
  const outside = (x-box.width/2)*acrossX + (y-box.height/2)*acrossY >= 0 ? 1 : -1;
  const size = 9;
  for (const sign of [outside,-outside]) {
    const cx = x + sign*(reach+size)*acrossX, cy = y + sign*(reach+size)*acrossY;
    const tipX = cx + size*fx, tipY = cy + size*fy;
    const a = cx - size*fx, b = cy - size*fy;
    const hx = cx + size*.4*fx, hy = cy + size*.4*fy;
    const wx = size*.5*acrossX, wy = size*.5*acrossY;
    if (Math.min(a,tipX,hx-Math.abs(wx)) < 2 || Math.max(a,tipX,hx+Math.abs(wx)) > box.width-2 ||
        Math.min(b,tipY,hy-Math.abs(wy)) < 2 || Math.max(b,tipY,hy+Math.abs(wy)) > box.height-2) continue;
    g.beginPath();
    g.moveTo(a,b); g.lineTo(tipX,tipY);
    g.moveTo(hx-wx,hy-wy); g.lineTo(tipX,tipY); g.lineTo(hx+wx,hy+wy);
    g.strokeStyle = MAP_STYLE.background; g.lineWidth = 4; g.stroke();
    g.strokeStyle = MAP_STYLE.finish; g.lineWidth = 2; g.stroke();
    return {x:cx,y:cy,w:size+2,h:size+2};
  }
}

function drawSplits(g, lines, X, Y, road, box, profile, scale) {
  g.save();
  g.lineCap = "round";
  function gate({mx,my,nx,ny,width}, colour, strokeWidth) {
    const reach = gateReach(width,scale,road);
    const x = X(mx), y = Y(my);
    if (x < -reach || x > box.width + reach || y < -reach || y > box.height + reach) return;
    g.beginPath();
    g.moveTo(x - nx * reach, y + ny * reach);
    g.lineTo(x + nx * reach, y - ny * reach);
    g.strokeStyle = colour;
    g.lineWidth = strokeWidth;
    g.stroke();
  }
  if (profile?.start) gate(profile.start,MAP_STYLE.finish,3);
  lines.forEach(([mx,my,nx,ny]) => {
    const section = profile?.sections.get(mx + "/" + my);
    gate(section ?? {mx,my,nx,ny},MAP_STYLE.sector,2);
  });
  g.restore();
}

// Use the last painted frame, including interpolation and the follow camera.
// Both the pointer and the arrow centres are in CSS pixels, even on HiDPI.
let mapHits = null, mapHover = null;
function mapCarAt(point, box) {
  if (!mapHits || !box.width || !box.height) return null;
  const x = (point.clientX - box.left) * mapHits.width / box.width;
  const y = (point.clientY - box.top) * mapHits.height / box.height;
  let best = point.pointerType === "touch" ? 21 ** 2 : 12 ** 2, car = null;
  // Nearest centre wins. For coincident cars prefer the one drawn on top.
  for (const mark of mapHits.marks) {
    const d = (x - mark.x) ** 2 + (y - mark.y) ** 2;
    if (d < best && driverKey(mark.c)) { best = d; car = mark.c; }
  }
  return car;
}

// Keep the manual offset in metres, relative to the circuit or the moving
// follow target. This changes neither the chosen driver nor the LFS camera.
let mapView = null, mapZoomButtons = null;
function setupMapZoom() {
  const button = (name, factor, label) => {
    const node = $("map-zoom-" + name);
    node.title = label;
    node.setAttribute("aria-label",label);
    node.addEventListener("click", () => changeMapView(factor));
    return node;
  };
  mapZoomButtons = {
    plus:button("in",1.5,say("map_zoom_in")),
    minus:button("out",1/1.5,say("map_zoom_out")),
    reset:button("reset",0,say("map_zoom_reset"))
  };
}

function syncMapZoom() {
  if (!mapZoomButtons) return;
  const view = mapView;
  updateDisabled(mapZoomButtons.plus,!view || view.zoom >= view.max);
  updateDisabled(mapZoomButtons.minus,!view || view.zoom <= view.min);
  updateDisabled(mapZoomButtons.reset,!view || (view.zoom === 1 && !view.x && !view.y));
}

// Zoom the view of a map about a point of its canvas. A factor of 0 goes back
// to the whole picture.
function zoomView(v, factor, canvas, point, from = point) {
  if (!factor) {
    v.zoom = 1;
    v.x = v.y = 0;
    return;
  }
  const zoom = Math.max(v.min,Math.min(v.max,v.zoom * factor));
  if (point) {
    // The old world point under the cursor (or pinch midpoint) must
    // project to the new cursor position, including consecutive gestures
    // that arrive before the next animation frame.
    const box = canvas.getBoundingClientRect();
    const mx = box.left + box.width/2, my = box.top + box.height/2;
    v.x += ((from.clientX-mx)/v.zoom - (point.clientX-mx)/zoom)/v.scale;
    v.y -= ((from.clientY-my)/v.zoom - (point.clientY-my)/zoom)/v.scale;
  }
  v.zoom = zoom;
}

function changeMapView(factor, point, from = point) {
  const v = mapView;
  if (!v || !Number.isFinite(factor)) return;
  zoomView(v,factor,$("track-map"),point,from);
  // An idle map needs just one frame, even when a trackpad emits dozens of events.
  mapViewPending = true;
  syncBeat();
}

// The wheel and two fingers zoom a map about the place they point at. One
// finger is left to the page, to scroll it; "second" hears of the second one.
function zoomGestures(canvas, view, change, second = () => {}) {
  canvas.addEventListener("wheel", e => {
    if (!view() || !e.deltaY || e.ctrlKey || e.metaKey) return;
    e.preventDefault();
    const pixels = e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? 300 : 1);
    change(Math.exp(-Math.max(-300,Math.min(300,pixels)) / 300),e);
  },{passive:false});
  const fingers = ([a,b]) => ({
    clientX:(a.clientX+b.clientX)/2,clientY:(a.clientY+b.clientY)/2,
    distance:Math.hypot(a.clientX-b.clientX,a.clientY-b.clientY)
  });
  let pinch = null;
  canvas.addEventListener("touchstart", e => {
    pinch = null;
    if (e.touches.length < 2) return;
    second();
    if (view() && e.targetTouches.length === 2 && !(globalThis.visualViewport?.scale > 1))
      pinch = fingers(e.targetTouches);
  },{passive:true});
  canvas.addEventListener("touchmove", e => {
    if (!pinch || e.targetTouches.length !== 2) return;
    if (e.cancelable) e.preventDefault();
    const next = fingers(e.targetTouches);
    if (pinch.distance && next.distance) change(next.distance/pinch.distance,next,pinch);
    pinch = next;
  },{passive:false});
  for (const type of ["touchend","touchcancel"])
    canvas.addEventListener(type, () => { pinch = null; },{passive:true});
}

function updateMapCursor(canvas, box) {
  const cursor = mapView?.dragging ? "grabbing" : mapHover && mapCarAt(mapHover, box) ? "pointer" :
    mapView && (mapView.target || mapView.zoom > 1) ? "grab" : "";
  if (canvas.style.cursor !== cursor) canvas.style.cursor = cursor;
}

function setupMapSelection(canvas) {
  let press = null, drag = null, blankClick = false;
  function endDrag() {
    if (drag?.view.dragging) {
      drag.view.dragging = false;
      updateMapCursor(canvas,canvas.getBoundingClientRect());
    }
    drag = null;
  }
  // A second finger makes a pinch of what began as a press on a car.
  zoomGestures(canvas,() => mapView,changeMapView,() => { press = null; });
  canvas.addEventListener("pointermove", e => {
    if (e.pointerType === "touch") return;
    mapHover = {clientX:e.clientX, clientY:e.clientY};
    if (drag && drag.id === e.pointerId && drag.view === mapView &&
        (mapView.dragging || Math.hypot(e.clientX-drag.clientX,e.clientY-drag.clientY) > 5)) {
      press = null;
      mapView.dragging = true;
      changeMapView(1,e,drag);
      Object.assign(drag,mapHover);
    }
    updateMapCursor(canvas, canvas.getBoundingClientRect());
  });
  canvas.addEventListener("pointerleave", () => {
    mapHover = null;
    canvas.style.cursor = "";
  });
  // Capture identity on press, then wait for a click so scrolling never
  // selects a car and an overtake during the gesture can't swap the target.
  canvas.addEventListener("pointerdown", e => {
    press = null;
    endDrag();
    if (!e.isPrimary || (e.button !== 0 && e.button !== 2)) return;
    if (e.pointerType !== "touch" && e.button === 0 && mapView && (mapView.target || mapView.zoom > 1)) {
      drag = {id:e.pointerId,view:mapView,clientX:e.clientX,clientY:e.clientY};
      canvas.setPointerCapture?.(e.pointerId);
    }
    const car = mapCarAt(e, canvas.getBoundingClientRect());
    press = {ref:car && driverRef(mapHits, car),x:e.clientX,y:e.clientY,button:e.button};
  });
  canvas.addEventListener("pointerup",endDrag);
  canvas.addEventListener("lostpointercapture",endDrag);
  canvas.addEventListener("pointercancel", () => { press = null; endDrag(); });
  const options = e => {
    const target = press;
    press = null;
    if (target?.ref && Math.hypot(e.clientX - target.x, e.clientY - target.y) <= 10)
      openDriverMenu(e,target.ref,canvas);
  };
  canvas.addEventListener("contextmenu",options);
  onHold(canvas,options);
  canvas.addEventListener("click", e => {
    const target = press, previousBlank = blankClick;
    blankClick = false;
    press = null;
    if (!target || target.button !== 0 || !last || Math.hypot(e.clientX - target.x, e.clientY - target.y) > 10) return;
    // Both halves of a double-click must miss the arrows, even in motion.
    if (!target.ref) {
      if (mapCarAt(e,canvas.getBoundingClientRect())) return;
      if (e.detail === 2 && previousBlank) changeMapView(0);
      blankClick = e.detail === 1;
      return;
    }
    const car = matchDriverRef(currentState(), target.ref);
    if (car && hasPosition(car)) toggleDriver(target.ref.id);
  });
}

// A close-up belongs to this browser and stays on the chosen car even
// when the standings card is closed or used to check somebody else's pace.
const hasPosition = r => Number.isFinite(r.x) && Number.isFinite(r.y);
const followable = (state, r) => !!(state.live && r && driverKey(r) && hasPosition(r));
let mapSelect = null, followBadge = null;
function setupFollow() {
  mapSelect = $("map-follow");
  $("follow-label").textContent = say("map_follow");
  mapSelect.setAttribute("aria-label",say("map_follow"));
  mapSelect.addEventListener("change", () => {
    if (!last) return;
    const state = currentState(), car = selectedCar(state,mapSelect);
    replaySelection?.picks.delete("followed");
    if (!mapSelect.value) followed = null;
    else if (followable(state,car)) followed = driverRef(state,car);
    refreshMap(state);
  });
}

function syncFollow(state) {
  if (!mapSelect) return;
  if (!followable(state, matchDriverRef(state, followed))) followed = null;
  if (!mapHidden()) {
    const available = state.rows.filter(r => followable(state,r));
    syncSelector(state,mapSelect,followed,say("map_full"),available);
    updateDisabled(mapSelect,!available.length);
  }
  // Only one map target per browser. Move its badge immediately, including
  // when another driver's details are open or the table was reordered.
  const button = followed && boardCars.get(followed.id)?.querySelector("button.identity");
  if (!button) {
    followBadge?.remove();
  } else if (followBadge?.parentNode !== button) {
    if (!followBadge) {
      const holder = document.createElement("template");
      holder.innerHTML = notice("map-focus", say("map_following"));
      followBadge = holder.content.firstElementChild;
    }
    button.append(followBadge);
  }
}

__MOTION_JS__
function refreshMap(state) {
  syncFollow(state);
  syncMapLine(state);
  syncLayers();
  if (!mapHidden()) drawMap(seen(state));
}

// What this browser remembers of the page. Nothing, in a private window.
const recall = name => {
  try { return JSON.parse(localStorage.getItem(name)); } catch { return null; }
};
function remember(name, value) {
  try { localStorage.setItem(name,JSON.stringify(value)); } catch { /* private window */ }
}

// The theoretical line of the circuit is for the engineer, who ticks its layer.
let mapLine = false;
function syncMapLine(state) {
  mapLine = !!(state.me && track?.line) && mapLayers.line;
}
// What the map of the session can draw of this circuit. A spectator is not offered the line.
const circuitLayers = () => ({picture:!!(track ?? venue)?.image, edges:!!track || !!driven?.path, sectors:!!track,
  corners:!!track?.corners?.length, line:last?.me && track?.line ? true : null});

// Keep one decoded Studio picture, reusing it for other layouts in this
// environment. A late response must never repaint a revoked session.
// Every map paints it while the layer of the picture is ticked.
let circuitImage = null, syncCircuitImage = null;
function setupCircuitImage() {
  let pending = null, loaded = null;
  async function sync(redraw=false) {
    pending?.abort();
    pending = null;
    circuitImage = null;
    layersPicture(false);
    const meta = (track ?? venue)?.image;
    if (!trackName || (meta && meta.environment !== loaded?.environment)) loaded = null;
    if (!meta) return;
    if (mapLayers.picture && !loaded) {
      const request = pending = new AbortController();
      const timer = setTimeout(()=>request.abort(),15000);
      layersPicture(true);
      try {
        const reply = await fetch("circuit.webp",{cache:"no-store",mode:"same-origin",
          credentials:"same-origin",redirect:"error",signal:request.signal});
        if (globalThis.LFS_REMOTE && reply.status === 403) endRemote();
        if (!reply.ok || reply.headers.get("X-LFS-Environment") !== meta.environment)
          throw Error("Circuit image unavailable");
        const image = new Image(), url = URL.createObjectURL(await reply.blob());
        try { image.src = url; await image.decode(); }
        finally { URL.revokeObjectURL(url); }
        if (request !== pending || (track ?? venue)?.image !== meta || remoteEnded) return;
        loaded = {environment:meta.environment,image};
        layersPicture(true,false);
        redraw = true;
      } catch {
        if (request !== pending || remoteEnded) return;
        // Ticking the layer again asks for the picture once more.
        layersPicture(true,true);
      } finally {
        clearTimeout(timer);
        if (request === pending) { pending = null; layersPicture(false); }
      }
    }
    circuitImage = mapLayers.picture && loaded ? loaded.image : null;
    if (redraw && last && !remoteEnded) refreshMap(currentState());
    if (redraw) lapsMapChanged();
  }
  return sync;
}

function paintCircuitImage(g,outline,X,Y,k,box,closeUp=false) {
  const image = circuitImage, meta = outline.image;
  if (!image || !meta) return false;
  const scale = k * meta.scale, w = image.naturalWidth, h = image.naturalHeight;
  const x = X(meta.dx_m) - w*scale/2, y = Y(meta.dy_m) - h*scale/2;
  const left = Math.max(0,x), right = Math.min(box.width,x+w*scale);
  const top = Math.max(0,y), bottom = Math.min(box.height,y+h*scale);
  if (!(left < right && top < bottom)) return false;
  const width = right-left, height = bottom-top;
  g.save();
  // Make adjacent pavement legible when following a car through a junction.
  g.globalAlpha = closeUp ? MAP_STYLE.followPictureOpacity : MAP_STYLE.pictureOpacity;
  g.translate(left,meta.flip_y ? top : bottom);
  if (!meta.flip_y) g.scale(1,-1);
  g.drawImage(image,(left-x)/scale,meta.flip_y ? (top-y)/scale : h-(bottom-y)/scale,
    width/scale,height/scale,0,0,width,height);
  g.restore();
  return true;
}

// Build in world coordinates once per circuit, not once per animation frame.
const roadProfiles = new WeakMap();
function roadProfile(outline) {
  if (!outline?.edges || typeof Path2D === "undefined") return null;
  if (roadProfiles.has(outline)) return roadProfiles.get(outline);
  const {edges,xy,closed} = outline;
  if (edges.length !== xy.length || edges.length < 2) return null;
  const road = new Path2D(), sections = new Map();
  const finish = outline.finish_index === undefined && closed ? 0 : outline.finish_index;
  let start;
  for (let i=0; i<edges.length; ++i) {
    const [lx,ly,rx,ry] = edges[i];
    const width = Math.hypot(rx-lx,ry-ly);
    if (!(width > 0)) return null;
    const mx = (lx+rx)/2, my = (ly+ry)/2;
    const section = {mx,my,nx:(rx-lx)/width,ny:(ry-ly)/width,width};
    sections.set(xy[i].join("/"),section);
    if (i === finish) start = section;
    if (!i) road.moveTo(lx,ly);
    else road.lineTo(lx,ly);
  }
  // Opposite winding leaves the infield clear without a seam across the finish.
  if (closed) road.closePath();
  for (let i=edges.length-1; i>=0; --i) {
    const [,,rx,ry] = edges[i];
    if (closed && i === edges.length-1) road.moveTo(rx,ry);
    else road.lineTo(rx,ry);
  }
  road.closePath();
  // Each pit route is an open line. Never join the two ends or the
  // separate pit lanes present at some circuits.
  let pits = null;
  for (const lane of outline.pit_paths ?? []) {
    if (lane.length < 2) continue;
    pits ??= new Path2D();
    pits.moveTo(...lane[0]);
    for (let i=1; i<lane.length; ++i) pits.lineTo(...lane[i]);
  }
  let line = null;
  if (outline.line) {
    line = new Path2D();
    outline.line.forEach(([x,y],i) => i ? line.lineTo(x,y) : line.moveTo(x,y));
  }
  const profile = {road,sections,start,pits,line};
  roadProfiles.set(outline,profile);
  return profile;
}

function paintRoad(g,profile,X,Y,k,{edges = true, line = mapLine} = {}) {
  g.save();
  g.translate(X(0),Y(0));
  g.scale(k,-k);
  if (edges && profile.pits) {
    g.strokeStyle = MAP_STYLE.pitLane;
    g.lineWidth = MAP_STYLE.pitWidth;
    g.stroke(profile.pits);
    g.strokeStyle = MAP_STYLE.pitGuide;
    g.lineWidth = 2/k;
    g.stroke(profile.pits);
  }
  if (edges) {
    g.fillStyle = MAP_STYLE.tarmac;
    // Match the native maps. At a bridge the two road strips overlap.
    g.fill(profile.road,"nonzero");
    g.strokeStyle = MAP_STYLE.edge;
    g.lineWidth = 1/k;
    g.stroke(profile.road);
  }
  if (line && profile.line) {
    // White dashes, as on the Analysis map. Nothing else here is dashed.
    g.strokeStyle = MAP_STYLE.line;
    g.lineWidth = MAP_STYLE.lineWidth/k;
    g.setLineDash([4*g.lineWidth,2*g.lineWidth]);
    g.lineCap = "butt";
    g.stroke(profile.line);
  }
  g.restore();
}

// The number of each corner on a round dark chip beside the road, on the outside of the
// bend: where the map of Analysis writes it, and of one size whatever the zoom. Each is
// [number, x, y, east, north]: a point of the world and the way that leaves the road there.
function paintCornerNumbers(g, numbers, X, Y, box) {
  g.save();
  g.font = "700 11px Segoe UI, system-ui, sans-serif";
  g.textAlign = "center"; g.textBaseline = "middle";
  for (const [number,east,north,awayEast,awayNorth] of numbers) {
    const text = String(number), size = Math.max(g.measureText(text).width+8,17);
    const reach = 8+(Math.abs(awayEast)+Math.abs(awayNorth))*size/2;
    const x = X(east)+awayEast*reach, y = Y(north)-awayNorth*reach;
    if (x < -size || x > box.width+size || y < -size || y > box.height+size) continue;
    g.beginPath(); g.arc(x,y,size/2,0,2*Math.PI);
    g.fillStyle = MAP_STYLE.labelBackground; g.fill();
    g.strokeStyle = MAP_STYLE.labelBorder; g.lineWidth = 1; g.stroke();
    g.fillStyle = MAP_STYLE.labelText; g.fillText(text,x,y+.5);
  }
  g.restore();
}

// The circuit under everything else on a map, with the layers that are ticked: the
// picture, the road with its edges, the theoretical line, the way round at the finish
// and the numbers of the corners. The sector lines are drawn over it, by drawSplits.
function paintMapBase(g,profile,X,Y,k,box,closeUp=false,{line = mapLine} = {}) {
  g.lineJoin = "round"; g.lineCap = "round";
  const {edges, sectors} = mapLayers, numbers = mapLayers.corners && track.corners;
  let direction;
  if (profile) {
    paintCircuitImage(g,track,X,Y,k,box,closeUp);
    paintRoad(g,profile,X,Y,k,{edges,line});
    if (sectors && profile.start) {
      const {mx,my,nx,ny,width} = profile.start;
      direction = drawDirection(g,X(mx),Y(my),nx,ny,gateReach(width,k,track.width*k),box);
    }
  } else {
    const road = Math.max(8, track.width * k);
    if (edges) {
      g.beginPath();
      track.xy.forEach(([x, y], i) => (i ? g.lineTo(X(x), Y(y)) : g.moveTo(X(x), Y(y))));
      if (track.closed) g.closePath();
      g.strokeStyle = MAP_STYLE.edge; g.lineWidth = road + 2; g.stroke();
      g.strokeStyle = MAP_STYLE.background; g.lineWidth = road; g.stroke();
      g.strokeStyle = MAP_STYLE.tarmac; g.stroke();
    }
    const finish = track.closed ? 0 : track.finish_index;
    if (sectors && Number.isInteger(finish) && track.xy[finish]) {
      const [fx,fy] = track.xy[finish];
      const [tx,ty] = track.xy[finish+1] ?? [2*fx-track.xy[finish-1][0],2*fy-track.xy[finish-1][1]];
      const angle = Math.atan2(ty-fy,tx-fx);
      const reach = gateReach(0,k,road);
      const dx = Math.sin(angle)*reach, dy = Math.cos(angle)*reach;
      g.beginPath(); g.moveTo(X(fx)-dx,Y(fy)-dy); g.lineTo(X(fx)+dx,Y(fy)+dy);
      g.strokeStyle = MAP_STYLE.finish; g.lineWidth = 3; g.stroke();
      direction = drawDirection(g,X(fx),Y(fy),Math.sin(angle),-Math.cos(angle),reach,box);
    }
  }
  if (numbers) paintCornerNumbers(g,numbers,X,Y,box);
  return direction;
}

// Keep one transparent bitmap at device resolution, at most 16 MiB of RGBA.
// The photo may arrive after the outline. A pit-lane car can change the fit.
let mapBase = null;
function fixedMapBase(canvas,profile,X,Y,k,box,ratio,cx,cy) {
  const {width,height} = canvas;
  if (width * height > 4 * 1024 * 1024 || Math.max(width,height) > 4096) {
    mapBase = null;
    return null;
  }
  if (mapBase && mapBase.track === track && mapBase.image === circuitImage &&
      mapBase.line === mapLine && mapBase.layers === layersKey() &&
      mapBase.ratio === ratio && mapBase.w === box.width && mapBase.h === box.height &&
      k === mapBase.k && cx === mapBase.cx && cy === mapBase.cy) return mapBase.surface;

  const surface = mapBase?.surface ?? document.createElement?.("canvas");
  if (!surface || surface === canvas) return null;
  const g = surface.getContext?.("2d");
  if (!g) return null;
  if (surface.width !== width || surface.height !== height) {
    // Avoid allocating an intermediate wide × tall bitmap on rotation.
    surface.width = 0;
    surface.height = height;
    surface.width = width;
  }
  g.setTransform(ratio,0,0,ratio,0,0);
  g.clearRect(0,0,width/ratio,height/ratio);
  const direction = paintMapBase(g,profile,X,Y,k,box);
  mapBase = {surface,track,direction,image:circuitImage,line:mapLine,layers:layersKey(),ratio,
    w:box.width,h:box.height,k,cx,cy};
  return surface;
}

// ---- A track without a road of its own: where the cars have driven ----------------------
// LFS gives no road of an open configuration or of a layout of cones, so the map learns
// it as it is driven: a band where the cars have been, which goes with the layer of the
// edges. This page alone keeps it, for the track and the session on screen.
let roadless = false;  // Studio has said that this track has no road
let driven = null;     // {track, epoch, cells, path, last, count, bounds}
function learnRoad(state) {
  const session = state.session;
  if (!roadless || track || typeof Path2D === "undefined") { driven = null; return; }
  if (!driven || driven.track !== session.track || driven.epoch !== session.epoch)
    driven = {track:session.track, epoch:session.epoch, cells:new Set(), path:null, last:new Map(), count:0};
  const here = new Map();
  for (const car of state.rows) {
    const key = driverKey(car);
    if (key == null || !hasPosition(car)) continue;
    const before = driven.last.get(key);
    here.set(key,[car.x,car.y]);
    if (!before || driven.count >= LEARNT.most) continue;
    // A car that is suddenly somewhere else did not drive there.
    if (Math.hypot(car.x-before[0],car.y-before[1]) > LEARNT.apart_m) continue;
    // One stretch for each square of the ground that a car comes into first.
    const cell = Math.floor(car.x/LEARNT.cell_m)+":"+Math.floor(car.y/LEARNT.cell_m);
    if (driven.cells.has(cell)) continue;
    driven.cells.add(cell);
    driven.path ??= new Path2D();
    driven.path.moveTo(before[0],before[1]);
    driven.path.lineTo(car.x,car.y);
    driven.count++;
    const [x0,y0,x1,y1] = driven.bounds ?? [...before,...before];
    driven.bounds = [Math.min(x0,before[0],car.x),Math.min(y0,before[1],car.y),
      Math.max(x1,before[0],car.x),Math.max(y1,before[1],car.y)];
  }
  // A car that is gone and comes back did not drive from where it was last seen.
  driven.last = here;
}
function paintDriven(g,X,Y,k) {
  if (!driven?.path || !mapLayers.edges) return;
  g.save();
  g.translate(X(0),Y(0));
  g.scale(k,-k);
  g.lineJoin = "round"; g.lineCap = "round";
  g.strokeStyle = MAP_STYLE.driven;
  g.lineWidth = LEARNT.width_m;
  g.stroke(driven.path);
  g.restore();
}

// The rectangle b of the world in the box of a map, north up, zoomed and moved
// as its view says, or round a followed car.
function projectMap(v, b, box, centre = null) {
  const pad = Math.min(24, box.width / 4, box.height / 4);
  const w = Math.max(b[2] - b[0], 1), h = Math.max(b[3] - b[1], 1);
  const fit = Math.min((box.width - 2 * pad) / w, (box.height - 2 * pad) / h);
  // Use the interpolated position for both the camera and its arrow. Keep
  // north up and enough pixels per metre to separate cars running side by side.
  v.scale = centre ? Math.max(fit, 6, Math.min(box.width, box.height) / 50) : fit;
  v.min = centre ? Math.max(fit/v.scale,1/8) : 1;
  v.max = centre ? 4 : 64;
  v.zoom = Math.max(v.min,v.zoom);
  const k = v.scale*v.zoom;
  // Never pan past the full circuit, or lose a followed driver off screen.
  const limit = (size,span) => centre ? .4*size/k : Math.min(span/2,size*(v.zoom-1)/(2*k));
  const horizontal = limit(box.width,w), vertical = limit(box.height,h);
  v.x = Math.max(-horizontal,Math.min(horizontal,v.x));
  v.y = Math.max(-vertical,Math.min(vertical,v.y));
  const cx = (centre ? centre.x : (b[0]+b[2])/2) + v.x;
  const cy = (centre ? centre.y : (b[1]+b[3])/2) + v.y;
  return {k, cx, cy, w, h, fit,
    X:x => box.width / 2 + (x - cx) * k, Y:y => box.height / 2 + (cy - y) * k};
}

function drawMap(state) {
  mapViewPending = false;
  const cars = state.rows.filter(hasPosition);
  const centre = followed && cars.find(c => driverKey(c) === followed.id);
  const place = track ?? venue;
  let b = place && place.bounds;
  $("map-body").classList.toggle("portrait", !!b && b[2] - b[0] < .8 * (b[3] - b[1]));
  const hasMap = !!b || cars.length > 0;
  updateHidden($("map-empty"),hasMap);
  updateHidden($("legend"),!hasMap);
  if (hasMap) drawLegend(state);
  const canvas = $("track-map"), box = canvas.getBoundingClientRect();
  // A tab switch can briefly hide the canvas. Keep its projection until
  // the new layout is measurable, without offering stale hit targets.
  if (!box.width || !box.height) {
    mapHits = null;
    return;
  }
  const ratio = window.devicePixelRatio || 1;
  const width = Math.max(1, Math.round(box.width * ratio)), height = Math.max(1, Math.round(box.height * ratio));
  if (canvas.width !== width) canvas.width = width;
  if (canvas.height !== height) canvas.height = height;
  const g = canvas.getContext("2d");
  g.setTransform(ratio, 0, 0, ratio, 0, 0);
  g.clearRect(0, 0, width/ratio, height/ratio);
  if (!track) mapBase = null;
  if (!b && cars.length) {
    const xs = cars.map((c) => c.x), ys = cars.map((c) => c.y);
    // With where they have driven, the map keeps still once they have been round.
    const been = driven?.bounds;
    if (been) { xs.push(been[0],been[2]); ys.push(been[1],been[3]); }
    b = [Math.min(...xs) - 50, Math.min(...ys) - 50, Math.max(...xs) + 50, Math.max(...ys) + 50];
  }
  if (!b) {
    mapHits = mapView = null;
    syncMapZoom();
    if (mapHover) updateMapCursor(canvas, box);
    return;
  }
  const target = centre ? followed.id : null, session = state.session;
  if (!mapView || mapView.target !== target || mapView.track !== session.track ||
      mapView.mode !== session.mode || mapView.epoch !== session.epoch) {
    mapView = {target,track:session.track,mode:session.mode,epoch:session.epoch,zoom:1,x:0,y:0};
  }
  const v = mapView;
  // Fit pit-lane traffic on the full map, but do not move a manual close-up
  // when somebody else enters the pits or drives out of the picture.
  if (!centre && v.zoom > 1) b = v.bounds;
  else {
    // A venue has no road to keep to: wherever a car goes is on the map.
    for (const c of cars) if (c.pit || !track) {
      b = [Math.min(b[0], c.x), Math.min(b[1], c.y), Math.max(b[2], c.x), Math.max(b[3], c.y)];
    }
    v.bounds = b;
  }
  const {k,cx,cy,w,h,fit,X,Y} = projectMap(v,b,box,centre);
  syncMapZoom();
  const profile = roadProfile(track);
  let direction;
  if (track && track.xy.length > 1 && k > 0) {
    const surface = !centre && g.drawImage && fixedMapBase(canvas,profile,X,Y,k,box,ratio,cx,cy);
    if (surface) {
      // Copy one-to-one even for fractional CSS dimensions and zoom levels.
      g.setTransform(1,0,0,1,0,0);
      g.drawImage(surface,0,0);
      g.setTransform(ratio,0,0,ratio,0,0);
      g.lineJoin = "round"; g.lineCap = "round";
      direction = mapBase.direction;
    } else direction = paintMapBase(g,profile,X,Y,k,box,!!centre);
  // Without a road drawn over it the picture is the map: as clear as round a followed car.
  } else if (venue && k > 0) paintCircuitImage(g,venue,X,Y,k,box,true);
  if (!track && k > 0) paintDriven(g,X,Y,k);
  // Match by driver ID even between samples, when the map draws temporary rows.
  const priority = ({c, selected, side, podium}) => c === centre ? 8 : selected ? 7 :
    c.me ? 6 : side ? 5 : podium ? 5 - podium : c.pit ? 1 : 0;
  const radius = Math.max(6, Math.min(8, Math.max(w, h) * fit / 42));
  const all = cars.map(c => ({...markOf(state,c), x:X(c.x), y:Y(c.y), r:radius,
    selected:driverKey(c) === inspected?.id}));
  const shown = ({x,y}) => (!centre && v.zoom === 1) || (x >= 0 && x <= box.width && y >= 0 && y <= box.height);
  const marks = all.filter(shown).sort((a, d) => priority(d) - priority(a));
  const away = all.find(mark => mark.selected && !shown(mark));
  const labels = mapLabels(marks, box.width, box.height, direction);
  if (mapLayers.sectors && (profile || (track && state.session.split_lines?.length))) {
    drawSplits(g, state.session.split_lines ?? [], X, Y, Math.max(8, track.width * k), box, profile, k);
  }
  for (const {x, y, label} of labels) {
    // Connect a displaced pit badge to its car in traffic.
    if (Math.hypot(label.x - x, label.y - y) < 21) continue;
    g.beginPath(); g.moveTo(x, y); g.lineTo(label.x, label.y);
    g.lineWidth = 1; g.strokeStyle = "#8596a7"; g.stroke();
  }
  for (let i = marks.length - 1; i >= 0; i--) drawCar(g, marks[i]);
  for (const label of labels) drawLabel(g, label);
  if (away) drawAway(g,away,box);
  mapHits = {marks, session:state.session, width:box.width, height:box.height};
  if (mapHover) updateMapCursor(canvas, box);
}

// Studio can open this page with the key of the camera or of the pits and with
// a code for its video. Take them out of the address before issuing requests.
// Internet invitations rely solely on Studio's approval of this browser, never
// a URL credential.
function readHandover() {
  const here = globalThis.location, given = new URLSearchParams(here?.hash?.slice(1) || "");
  if (!["camera","pits","video"].some(name => given.has(name))) return {};
  try { history.replaceState(null, "", here.href.split("#")[0]); }
  catch { return {}; }
  if (globalThis.LFS_REMOTE || !/^https?:$/.test(here.protocol)) return {};
  const valid = (name,shape) => shape.test(given.get(name) || "") ? given.get(name) : "";
  const key = /^[A-Za-z0-9_-]{32,}$/;
  return {camera:valid("camera",key), pits:valid("pits",key), video:valid("video",/^[0-9]{6}$/)};
}
const handover = readHandover();
const onThisPC = () => ["127.0.0.1","localhost","[::1]"].includes(globalThis.location?.hostname);
let pitGrant = "";
function pitTimingAccess(path, request) {
  if (!handover.pits || globalThis.LFS_REMOTE || path !== "state.json") return false;
  request.headers = {Authorization:"Bearer " + handover.pits};
  return true;
}
function disablePits() {
  pitGrant = "";
  syncPits(null);
}
let remoteCameraGrant = false;
let lfsCamera = null;  // The controls, once this browser has been allowed to use them.
function cameraAccess(secret) {
  const remote = globalThis.LFS_REMOTE;
  if (remote && remote.engineer !== false) return null;
  let controller = null, enabled = !remote && !!secret, generation = 0;
  let desk = null, arriving = enabled;
  async function request(body) {
    const stop = controller = new AbortController(), ticket = generation;
    const timer = setTimeout(() => stop.abort(),remote ? 4000 : 1800);
    try {
      const headers = remote ? {} : {Authorization:"Bearer " + secret};
      if (body) headers["Content-Type"] = "application/json";
      const path = remote ? (body ? "camera" : "camera.json") : (body ? "/camera" : "/camera.json");
      const response = await fetch(path, {
        method:body ? "POST" : "GET", headers, body, signal:stop.signal,
        mode:"same-origin", redirect:"error", credentials:remote ? "same-origin" : "omit", cache:"no-store",
        referrerPolicy:remote ? "origin" : "same-origin"
      });
      if (ticket !== generation) return null;
      if (response.status === 403) { revoke(); return null; }
      if (response.status === 409) { changedUntil = Date.now()+2500; return null; }
      if (!response.ok) throw Error("camera");
      const data = await response.json();
      return ticket === generation ? data : null;
    } finally { clearTimeout(timer); controller = null; }
  }
  function revoke() {
    if (!enabled) return;
    enabled = false; generation++;
    changedUntil = 0;
    if (remote) remoteCameraGrant = false;
    secret = null;
    broadcast?.access(null,null);
    controller?.abort();
    // Keep one set of listeners when Studio re-enables camera access.
    lfsCamera?.disable();
  }
  function suspend() {
    // Keep the permission, but invalidate any click queued behind a poll
    // that no longer confirms the camera or the replay timeline.
    generation++;
    controller?.abort();
    lfsCamera?.disable();
    broadcast?.access(null,null);
  }
  let nextPoll = 0, changedUntil = 0, posting = false, reading = null;
  function available() {
    return enabled && last && !last.me && !last.session?.driver_away && !last.session?.waiting_driver
      && (!remote || remoteCameraGrant) && Date.now()-lastSeen < LOST_MS;
  }
  async function send(body, stillCurrent) {
    if (posting || !available() || broadcast?.delayed()) return;
    const ticket = generation;
    posting = true;
    try {
      if (remote) {
        const cut = JSON.parse(body);
        if (!Number.isInteger(cut.token) || !Number.isInteger(cut.plid) || cut.plid < 1 || cut.plid > 254
            || !(cut.view === 255 || lfsCamera?.views.includes(cut.view))
            || ("suggestion" in cut && !Number.isInteger(cut.suggestion))
            || Object.keys(cut).some(k => !["token","plid","view","suggestion"].includes(k))) return;
      }
      // An in-flight poll may invalidate a target. Never replay a failed cut.
      if (reading) await reading;
      if (ticket !== generation || !available() || broadcast?.delayed() || !stillCurrent()) return;
      const result = await request(body);
      if (result?.ok) changedUntil = 0;
      return result?.ok === true;
    } catch { if (ticket === generation) suspend(); }
    finally { posting = false; nextPoll = 0; }
  }
  async function readCamera() {
    const ticket = generation;
    try {
      const data = await request();
      if (ticket !== generation) return;
      if (!available() || !data?.director || !Array.isArray(data.rows)) return suspend();
      lfsCamera.render(data, Date.now() < changedUntil);
      broadcast?.access(data,send);
    } catch { if (ticket === generation) suspend(); }
    finally { reading = null; }
  }
  return function syncCamera(state) {
    // An engineer never directs. A grant from before taking that seat ends here.
    const engineer = !!(state?.me || state?.session?.driver_away || state?.session?.waiting_driver);
    if (engineer || (remote && (!remoteCameraGrant || !state))) revoke();
    else if (remote) enabled = true;
    if (!state) return enabled ? suspend() : undefined;
    desk ??= directorPanel();
    if (!enabled) return desk.show(engineer ? "" : "locked");
    lfsCamera ??= cameraControls(send);
    desk.show("open");
    if (arriving) desk.welcome();
    arriving = false;
    if (reading || posting || Date.now() < nextPoll) return;
    nextPoll = Date.now()+300;
    reading = readCamera();
  };
}
const syncCamera = cameraAccess(handover.camera);

// The button of the header and the panel it floats over the page in use. A
// browser without permission gets the same button, which says how to get it.
function directorPanel() {
  const tab = $("view-lfs"), panel = $("camera-panel"), shut = "observer-director-shut";
  let state = "", grip = null;
  $("camera-tab").textContent = $("camera-title").textContent = say("cam_title");
  $("camera-locked").textContent = globalThis.LFS_REMOTE ? say("cam_locked_guest")
    : onThisPC() ? say("cam_locked_here") : say("cam_locked_lan");
  // It moves by its heading and comes back where it was left. Only the
  // floating panel reads this place, never the one docked in the Monitor.
  let place = null;
  function move(x, y) {
    place = [Math.max(0,Math.min(innerWidth - (panel.offsetWidth || 0),x)),
      Math.max(0,Math.min(innerHeight - 48,y))];
    panel.style.setProperty("--director-x",place[0] + "px");
    panel.style.setProperty("--director-y",place[1] + "px");
    panel.style.setProperty("--director-right","auto");
  }
  // Until somebody moves it, it opens below the picture, which shows every cut.
  // On a low screen the alerts scroll before the panel covers that picture.
  function settle() {
    if (place || !workspace?.dataset.director) return;
    const top = tab.getBoundingClientRect().bottom + 8, picture = $("broadcast").getBoundingClientRect();
    const low = innerHeight - Math.min(panel.scrollHeight,330) - 16;
    const free = state === "open" ? Math.min(picture.bottom + 8,low) : 0;
    panel.style.setProperty("--director-y",Math.round(Math.max(top,free)) + "px");
  }
  if (globalThis.ResizeObserver) new ResizeObserver(settle).observe($("broadcast"));
  function float(open) {
    if (!workspace) return;
    if (open) {
      workspace.dataset.director = state;
      const spot = recall("observer-director") ?? place;
      if (Array.isArray(spot) && spot.length === 2 && spot.every(Number.isFinite)) move(...spot);
      settle();
    } else delete workspace.dataset.director;
    pressed(tab,!!open);
  }
  // A window made smaller would leave it outside. A larger one gives it back its place.
  globalThis.addEventListener?.("resize",() => { if (workspace?.dataset.director) float(true); });
  tab.onclick = () => {
    const open = !workspace?.dataset.director;
    float(open);
    if (state === "open") remember(shut,!open);
  };
  panel.addEventListener("pointerdown",e => {
    if (!workspace?.dataset.director || e.target.closest("button") || !e.target.closest("h2")) return;
    const box = panel.getBoundingClientRect();
    grip = {id:e.pointerId,x:e.clientX - box.left,y:e.clientY - box.top};
    panel.setPointerCapture?.(e.pointerId);
  });
  panel.addEventListener("pointermove",e => {
    if (grip?.id === e.pointerId) move(e.clientX - grip.x,e.clientY - grip.y);
  });
  panel.addEventListener("pointerup",e => {
    if (grip?.id !== e.pointerId) return;
    grip = null;
    if (place) remember("observer-director",place);
  });
  panel.addEventListener("pointercancel",() => { grip = null; });
  // The states are "" for an engineer, who never directs, "locked" and "open".
  function show(next) {
    if (state === next) return;
    state = next;
    tab.hidden = tab.disabled = panel.hidden = !next;
    tab.dataset.state = next;
    tab.title = say("cam_title") + (next === "locked" ? " · " + say("cam_locked") : "");
    tab.setAttribute("aria-label",tab.title);
    if (!next) float(false);
    else if (workspace?.dataset.director) float(true);
  }
  // Studio opened this page to direct. Respect a panel that was left closed.
  function welcome() {
    if (recall(shut) !== true) float(true);
  }
  return {show,welcome};
}

function cameraControls(send) {
  const panel = $("camera-panel"), select = $("camera-driver");
  const auto = $("camera-auto"), status = $("camera-status");
  const jumps = [
    {button:$("camera-leader"), label:say("me_leader"), field:"leader"},
    {button:$("camera-ahead"), label:say("cam_ahead"), field:"ahead", arrow:"↑"},
    {button:$("camera-behind"), label:say("cam_behind"), field:"behind", arrow:"↓"}
  ];
  const actions = new WeakMap();
  let roster = null, held = null;
  $("camera-hint").textContent = say("cam_hint");
  auto.hidden = !!globalThis.LFS_REMOTE;
  auto.textContent = say("cam_auto");
  select.setAttribute("aria-label", say("cam_driver"));
  // 0 to 3 are the views of LFS. 16 to 18 are shots of ours that follow the car
  // with the free view of the game, and 19 the cameras of ours beside the track:
  // for the page, four more views.
  $("camera-shots-title").textContent = say("cam_shots");
  const views = [
    [2,say("cam_tv")], [3,say("cam_cockpit")], [0,say("cam_chase")], [1,say("cam_aerial")],
    [16,say("cam_front")], [17,say("cam_side")], [18,say("cam_low")], [19,say("cam_track")]
  ].map(([view,label]) => {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = label;
    $(view < 16 ? "camera-views" : "camera-shots").appendChild(button);
    return {view,button};
  });
  // A camera beside the track may have a wall or a tree in front of it: the one
  // on air can be done without on this track, and all of them used again.
  const beside = document.createElement("div");
  const besideOff = document.createElement("button"), besideAll = document.createElement("button");
  beside.id = "camera-beside";
  beside.hidden = true;
  besideOff.type = besideAll.type = "button";
  besideOff.textContent = say("cam_beside_off");
  besideOff.title = say("cam_beside_off_hint");
  besideAll.title = say("cam_beside_all_hint");
  beside.appendChild(besideOff);
  beside.appendChild(besideAll);
  $("camera-shots").appendChild(beside);
  const hudRow = $("camera-hud");
  $("camera-hud-title").textContent = say("cam_hud");
  const modes = globalThis.LFS_REMOTE ? [] : [
    ["tyres",say("cam_hud_tyres")], ["damage",say("cam_hud_damage")],
    ["cycle",say("cam_hud_cycle")], ["off",say("cam_hud_off")]
  ].map(([hud,label]) => {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = label.split(" (")[0];
    button.title = label;
    button.setAttribute("aria-label",label);
    hudRow.appendChild(button);
    return {hud,button};
  });
  function syncHud(d) {
    const visible = !globalThis.LFS_REMOTE && d?.allowed === true && Number.isInteger(d.token);
    const active = visible && Number.isInteger(d.target) && d.target > 0;
    updateHidden(hudRow,!visible);
    for (const {hud,button} of modes) {
      bind(button,active && {token:d.token,hud});
      pressed(button,active && d.hud === hud);
    }
  }
  const alerts = new Map(), list = $("camera-alerts");
  function makeAlert() {
    const line = document.createElement("div");
    line.className = "camera-alert";
    line.innerHTML = "<div><strong></strong><span></span></div><button type=\"button\"></button>";
    const button = line.querySelector("button");
    button.textContent = say("cam_watch");
    return {line, button, label:line.querySelector("strong"), name:line.querySelector("span")};
  }
  function renderAlerts(items, token, target) {
    // Keep each button attached to its event through changes of position.
    // A driver can be involved in more than one active event.
    const active = new Set(items.map(item => item.id));
    for (const [id, alert] of alerts) {
      if (active.has(id)) continue;
      const focused = document.activeElement === alert.button;
      bind(alert.button,null);
      alert.line.remove();
      alerts.delete(id);
      if (focused && !select.disabled) (items.length ? list : select).focus({preventScroll:true});
    }
    items.forEach((item, index) => {
      if (!alerts.has(item.id)) alerts.set(item.id,makeAlert());
      const {line,button,label,name} = alerts.get(item.id);
      if (list.children[index] !== line) {
        const before = list.children[index] || null;
        if (list.moveBefore && line.parentNode === list) list.moveBefore(line,before);
        else {
          const focused = document.activeElement === button;
          list.insertBefore(line,before);
          if (focused) button.focus({preventScroll:true});
        }
      }
      line.dataset.kind = item.kind;
      const detail = item.detail;
      const onAir = target && item.plid === target.plid
        ? '<small class="on-air">' + esc(say("cam_on_air")) + "</small>" : "";
      updateMarkup(label,esc(item.label) + onAir + (detail ? "<small>" + esc(detail) + "</small>" : ""));
      updateMarkup(name, paintedName(item) || esc(item.name));
      button.setAttribute("aria-label",say("cam_watch") + " · " + item.name + " · " + item.label);
      bind(button,{token,plid:item.plid,view:255,suggestion:item.id});
    });
  }
  function bind(button, action) {
    updateDisabled(button,!action);
    actions.set(button, action ? JSON.stringify(action) : null);
  }
  // Standings and Auto can change between pressing a control and releasing it.
  function remember(e) {
    const button = e.target.closest("button");
    held = {button,body:actions.get(button)};
  }
  panel.addEventListener("pointerdown",remember);
  panel.addEventListener("pointercancel",() => { held = null; });
  panel.addEventListener("keydown",e => {
    if ((e.key !== " " && e.key !== "Enter") || !e.target.closest("button")) return;
    if (e.repeat) e.preventDefault();
    else remember(e);
  });
  panel.addEventListener("click", e => {
    const button = e.target.closest("button"), body = actions.get(button);
    const start = held;
    held = null;
    if (!body || (e.detail && !start) || (start && (start.button !== button || start.body !== body))) return;
    void send(body, () => actions.get(button) === body);
  });
  // The menu of a driver in the standings, a card or the map cuts to that
  // driver just like the selector. Its row comes from another request.
  const seat = car => roster && !select.disabled ? roster.rows.find(row =>
    driverKey(row) === driverKey(car) && stintKey(row) === stintKey(car)) : undefined;
  function cut(car) {
    const chosen = seat(car);
    if (!chosen) return;
    const token = roster.session.epoch, plid = chosen.plid, ref = driverRef(roster,chosen);
    void send(JSON.stringify({token,plid,view:255}),
      () => !!roster && !select.disabled && !!matchDriverRef(roster,ref,true));
  }
  function shot(car) {
    const row = seat(car);
    return !row ? "" : row.plid === roster.target ? "on" : "cut";
  }
  select.addEventListener("change", () => {
    const chosen = roster && selectedCar(roster,select);
    if (chosen) cut(chosen);
  });
  function disable() {
    roster = held = null;
    select.disabled = true;
    for (const button of panel.querySelectorAll("button")) bind(button,null);
    updateHidden(beside,true);
    syncHud(null);
    renderAlerts([],null,null);
    $("camera-kmh").textContent = "—";
    status.textContent = say("cam_unavailable");
  }
  function render({director:d,rows}, changed) {
    const token = d.token, active = d.allowed && Number.isInteger(token);
    const target = rows.find(row => row.plid === d.target);
    roster = {session:{epoch:token}, rows, target:d.target};
    syncSelector(roster,select,target && {id:d.target},say("cam_driver"));
    select.disabled = !active;
    $("camera-kmh").textContent = d.pending ? "…" :
      Number.isFinite(target?.speed_kmh) ? Math.round(target.speed_kmh) : "—";
    bind(auto, !auto.hidden && active && {token,auto:!d.auto});
    pressed(auto, !auto.hidden && !!d.auto);
    syncHud(d);
    for (const {button,label,field,arrow} of jumps) {
      // The director skips unavailable cars. Do not wrap at either end of the grid.
      const plid = d[field];
      const driver = plid && rows.find(row => row.plid === plid);
      const pos = driver && Number.isInteger(driver.pos) && driver.pos > 0 ? "P" + driver.pos : "";
      const text = arrow ? arrow + " " + (pos || "—") : label;
      const title = driver ? [label,pos,driver.name].filter(Boolean).join(" · ") : label;
      if (button.textContent !== text) button.textContent = text;
      if (button.title !== title) {
        button.title = title;
        button.setAttribute("aria-label",title);
      }
      bind(button, active && driver && (!arrow || (target && pos && plid !== d.target))
        && {token,plid,view:255});
    }
    const [working,off] = Array.isArray(d.track_cameras) ? d.track_cameras : [0,0];
    for (const {button,view} of views) {
      // Only a circuit that the program has the road of has cameras beside it.
      bind(button, active && target && (view !== 19 || working > 0) && {token,plid:d.target,view});
      pressed(button, d.view === view);
    }
    // A guest over the Internet chooses the view and leaves the cameras of the host as they are.
    const onTrack = active && d.view === 19 && !globalThis.LFS_REMOTE;
    updateHidden(beside,!onTrack);
    bind(besideOff, onTrack && working > 1 && {token,track_cameras:"off"});
    bind(besideAll, onTrack && off > 0 && {token,track_cameras:"all"});
    updateText(besideAll,say("cam_beside_all") + " (" + off + ")");
    const items = active && Array.isArray(d.suggestions) ? d.suggestions : [];
    renderAlerts(items,token,target);
    const feedback = typeof d.feedback === "string" ? d.feedback.trim() : "";
    let message = feedback;
    if (active && changed) message = say("cam_changed");
    else if (!message && !active) message = last?.session?.paused ? say("paused") : say("cam_unavailable");
    else if (!message && !items.length) message = say("cam_empty");
    if (status.textContent !== message) status.textContent = message;
  }
  disable();  // Until LFS confirms what can be changed.
  // What a guest over the Internet may ask for is what these buttons offer.
  return {render,disable,shot,cut,views:views.map(({view}) => view)};
}

let remoteEnded = false, leaving = false, remoteHold = "", retryTimingAt = 0, pollTimer = 0;
function setupRemoteLeave() {
  if (!globalThis.LFS_REMOTE) return;
  const button = $("remote-leave"), error = $("remote-error");
  button.title = $("remote-label").textContent = say("remote_leave");
  button.hidden = false;
  // Closing a tab only stops its player. Revoking the grant needs an explicit choice.
  button.addEventListener("click", async () => {
    if (leaving || remoteEnded || !globalThis.confirm(say("remote_leave_confirm"))) return;
    leaving = button.disabled = true;
    disablePits();
    error.hidden = true;
    const stop = new AbortController(), timer = setTimeout(() => stop.abort(),8000);
    try {
      const response = await fetch("leave",{
        method:"POST", mode:"same-origin", credentials:"same-origin", redirect:"error",
        referrerPolicy:"origin", signal:stop.signal, headers:{"Content-Type":"application/json"},
        body:JSON.stringify({action:"leave"})
      });
      if (response.status === 200 || response.status === 403) return endRemote();
    } catch { /* Keep the button available when a request failed to reach Studio. */ }
    finally { clearTimeout(timer); }
    leaving = button.disabled = false;
    error.textContent = say("remote_leave_failed");
    error.hidden = false;
  });
}
function pauseRemote(waiting) {
  replaySelection = null;
  remoteCameraGrant = false;
  syncCamera?.(null);
  disablePits();
  const message = waiting ? say("remote_waiting") : say("remote_retry");
  if (remoteHold === message) return;
  remoteHold = message;
  stopMotion();
  closeDriverMenu();
  resetTrack();
  if (waiting) {
    inspected = followed = null;
    for (const side of comparisonSides) chooseSide(null,side,null);
  }
  resetLog();
  lastSeen = 0;
  last = {live:false,me:null,rows:[],flags:{yellow:[]},session:{waiting_driver:waiting}};
  workspace.classList.toggle("remote-hold",true);
  $("remote-wait").textContent = message;
  $("remote-wait").hidden = false;
  $("state").hidden = $("flag").hidden = $("progress").hidden = true;
  $("track").textContent = $("mode").textContent = $("laps").textContent = "";
  resetWheels(); wheelViews = null;
  $("wheels").innerHTML = "";
  restInstruments(last);
  for (const id of ["driver-times","driver-extras","fast","session-log"])
    updateMarkup($(id),"");
  broadcast?.sample(last);
  broadcast?.refresh();
}
function resumeRemote() {
  if (!remoteHold) return;
  remoteHold = "";
  workspace.classList.toggle("remote-hold",false);
  $("remote-wait").hidden = true;
  $("state").hidden = false;
}
function endRemote() {
  if (remoteEnded) return;
  replaySelection = null;
  remoteEnded = true;
  remoteCameraGrant = false;
  syncCamera?.(null);
  disablePits();
  clearTimeout(pollTimer);
  stopMotion();
  closeDriverMenu();
  broadcast?.stop();
  broadcast = last = inspected = followed = null;
  resetTrack();
  resetLog();
  lastSeen = 0;
  const notice = document.createElement("p");
  notice.id = "remote-ended";
  notice.setAttribute("role","alert");
  notice.textContent = leaving ? say("remote_left")
    : T.bc_remote_ended ? say("bc_remote_ended") : "Sharing ended. Ask for a new link.";
  document.body.replaceChildren(notice);
}
async function json(path, stop = new AbortController()) {
  if (remoteEnded) throw Error(path);
  // An answer that does not come is given up on: the wait would hold the next ones.
  const timer = setTimeout(() => stop.abort(), LOST_MS);
  try {
    const request = {cache: "no-store", signal: stop.signal};
    const pitOperator = pitTimingAccess(path,request);
    if (globalThis.LFS_REMOTE || pitOperator)
      Object.assign(request,{mode:"same-origin",credentials:"same-origin",redirect:"error"});
    const answer = await fetch(path,request);
    if (globalThis.LFS_REMOTE && answer.status === 403) endRemote();
    if (remoteEnded || !answer.ok) throw new Error(path);
    const data = await answer.json();
    if (remoteEnded) throw Error(path);
    if (path === "state.json") {
      const engineer = pitOperator || globalThis.LFS_REMOTE?.engineer === true;
      pitGrant = engineer && !leaving && pitDriver(data) ? answer.headers?.get?.("X-LFS-Pits") || "" : "";
    }
    // The laps are the engineer's on this network. Over the Internet, Studio lets each guest.
    if (path === "state.json")
      lapsGrant = !globalThis.LFS_REMOTE || answer.headers?.get?.("X-LFS-Laps") === "1";
    if (globalThis.LFS_REMOTE && path === "state.json")
      remoteCameraGrant = globalThis.LFS_REMOTE.engineer === false && !data?.me
        && !data?.session?.driver_away && !data?.session?.waiting_driver
        && answer.headers?.get?.("X-LFS-Camera") === "1";
    return data;
  } finally { clearTimeout(timer); }
}
function resetTrack(name=null) {
  loadingTrack?.abort();
  loadingTrack = null;
  trackName = name;
  track = venue = mapBase = mapHits = mapHover = mapView = driven = null;
  roadless = false;
  syncMapZoom();
  retryTrackAt = 0;
  void syncCircuitImage?.();
  lapsMapChanged(true);
}
async function updateTrack(name) {
  if (name !== trackName) resetTrack(name);
  if (!name || track || loadingTrack || Date.now() < retryTrackAt) return;
  const request = loadingTrack = new AbortController();
  const outline = await json("track.json",request).catch(() => null);
  // After reconnecting even the same track name can belong to a newer session.
  if (loadingTrack !== request || remoteEnded) return;
  loadingTrack = null;
  // The server can switch tracks between the state and outline requests.
  if (!outline || ((outline.xy || outline.venue) && outline.track !== name)) {
    retryTrackAt = Date.now() + 1000;
    return;
  }
  if (!outline.xy) {
    retryTrackAt = Infinity;  // A successful empty response means no bundled layout.
    roadless = true;
    // One without bounds is open ground: its map opens on the cars.
    if (outline.venue && outline.image && (!outline.bounds || outline.bounds.length === 4)) {
      venue = outline;
      void syncCircuitImage?.();
      refreshMap(currentState());
      lapsMapChanged(true);
    }
    return;
  }
  track = outline;
  void syncCircuitImage?.();
  refreshMap(currentState());
  lapsMapChanged(true);
}
// Never overlap timing requests. A reply taking 105 ms can be followed
// immediately instead of waiting until the 200 ms interval boundary.
async function pollTiming() {
  const due = performance.now() + POLL_MS;
  try { await tick(); }
  finally {
    if (!remoteEnded)
      pollTimer = setTimeout(pollTiming,Math.max(0,Math.ceil(due-performance.now())));
  }
}
// Timing also carries the public appearance settings. Read the newest ones
// even while looking back at a recording, without resetting any viewer controls.
const studioSkins = new Set(__OBSERVER_SKINS__);
const [customColours, customProperties] = __OBSERVER_CUSTOM__;
let shownAppearance = "";
// A skin of the user's own arrives as plain colours, a radius and typeface
// names. Anything else leaves the page exactly as it is.
function customStyle(value) {
  const colours = value.colours, fonts = value.fonts, style = {};
  const face = name => typeof name === "string"
    && /^[^\u0000-\u001f\u007f"'\\;{}<>&]{0,64}$/.test(name);
  if (!colours || !fonts || !Number.isInteger(value.radius) || value.radius < 0
      || value.radius > 24 || ![fonts.title,fonts.text,fonts.figures].every(face)
      || !fonts.title || !fonts.figures) return null;
  for (const name of customColours) {
    if (typeof colours[name] !== "string" || !/^#[0-9a-f]{6}$/.test(colours[name])) return null;
    style[name] = colours[name];
  }
  style["--radius"] = value.radius + "px";
  style["--title-font"] = "'" + fonts.title + "',var(--font)";
  style["--figure-font"] = "'" + fonts.figures + "',Oxanium,var(--font)";
  if (fonts.figures === "Race Engineer Display")
    style["--clock-font"] = "'Race Engineer Clock',var(--figure-font)";
  if (fonts.text) style["--font"] = "'" + fonts.text + "','Segoe UI',system-ui,sans-serif";
  return style;
}
function syncAppearance(value) {
  if (!value || typeof value.light !== "boolean") return;
  const custom = value.skin === "custom" ? customStyle(value) : null;
  if (!custom && !studioSkins.has(value.skin)) return;
  const key = JSON.stringify(value);
  if (key === shownAppearance) {
    // The image has a guard of its own: one that did not come is asked for again.
    void syncHeaderImage(value.image);
    return;
  }
  shownAppearance = key;
  const html = document.documentElement, root = html.dataset;
  const mode = value.light ? "light" : "dark";
  if (root.skin !== value.skin) root.skin = value.skin;
  if (root.mode !== mode) root.mode = mode;
  for (const name of customProperties) {
    if (custom?.[name]) html.style.setProperty(name,custom[name]);
    else html.style.removeProperty(name);
  }
  html.style.setProperty("color-scheme",custom ? mode : "");
  void syncHeaderImage(value.image);
}
// The image of the menu bar of Studio: the logo of Live for Speed, or one of the user's
// own. The appearance carries a mark of it and nothing else: the picture is fetched apart
// when the mark changes, and a page that cannot have it is shown without it.
let headerMark = "", headerUrl = "", headerAsked = null;
async function syncHeaderImage(mark) {
  const wanted = typeof mark === "string" && /^[0-9a-f]{12}$/.test(mark) ? mark : "";
  if (wanted === headerMark) return;
  headerMark = wanted;
  headerAsked?.abort();
  const request = headerAsked = wanted ? new AbortController() : null;
  let url = "";
  if (request) {
    try {
      const reply = await fetch("header.png",{cache:"no-store",mode:"same-origin",
        credentials:"same-origin",redirect:"error",signal:request.signal});
      if (reply.ok && reply.headers.get("Content-Type") === "image/png") url = URL.createObjectURL(await reply.blob());
    } catch { /* without its image */ }
    if (request !== headerAsked) {
      if (url) URL.revokeObjectURL(url);
      return;
    }
    headerAsked = null;
    // It did not come: asked for again in a while, with a picture of the timing.
    if (!url) setTimeout(() => { if (headerMark === wanted && !headerUrl) headerMark = ""; },5000);
  }
  const image = $("header-image");
  if (headerUrl) URL.revokeObjectURL(headerUrl);
  headerUrl = url;
  if (url) image.src = url;
  else image.removeAttribute("src");
  updateHidden(image,!url);
}
async function tick() {
  if (remoteEnded || leaving || (retryTimingAt && Date.now() < retryTimingAt)) return;
  if (asking) return;  // the previous timing request is still in flight
  asking = true;
  try {
    const state = await json("state.json");
    syncAppearance(state?.appearance);
    if (globalThis.LFS_REMOTE && state?.session?.waiting_driver === true && !state.session.driver_away) {
      retryTimingAt = 0;
      pauseRemote(true);
      return;
    }
    // Both the error path and resize handler need a usable last picture.
    if (!state?.session || !Array.isArray(state.rows) || !Array.isArray(state.flags?.yellow))
      throw Error("Incomplete timing data");
    retryTimingAt = 0;
    resumeRemote();
    const now = Date.now();
    updateSectorLights(state, now);
    last = state; lastSeen = now;
    learnRoad(state);
    broadcast?.sample(state);
    syncCamera?.(state);
    syncPits(state);
    void syncLaps(state);
    // Keep timing, flags and fuel current while a slow track request completes.
    void updateTrack(state.session.track);
    draw();
  } catch (e) {
    if (remoteEnded) return;
    if (globalThis.LFS_REMOTE) {
      retryTimingAt = Date.now()+1000;
      pauseRemote(false);
      return;
    }
    lastSeen = 0;  // A resize cannot make a lost signal look live again.
    broadcast?.lost?.();
    syncCamera?.(null);
    disablePits();
    stopMotion();
    if (last) {
      closeDriverMenu();
      const picture = currentState(true);
      drawHeader(picture, true);
      if (followed) refreshMap(picture);
      else syncFollow(picture);
    } else { $("state").textContent = say("no_signal"); $("state").className = "state lost"; }
  } finally { asking = false; }
}
function currentState(lost = Date.now() - lastSeen > LOST_MS) {
  const picture = broadcast?.pick(last) ?? last;
  return lost && picture.live ? {...picture, live:false} : picture;
}
function draw() {
  if (!last) return;
  broadcast?.refresh();
  if (remoteHold) return;
  const lost = Date.now() - lastSeen > LOST_MS;
  const state = currentState(lost);
  takeReading(state);
  drawHeader(state, lost);
  const observed = !!(state.me && state.rows[state.me.row]);
  syncTabs(observed);
  if (!observed && workspace?.dataset.view === "driver") showView("overview");
  if (!lapsOffered(observed) && workspace?.dataset.view === "laps") showView("overview");
  drawBoard(state); drawDriver(state); refreshMap(state);
  syncBeat();
}
// Keep the same rows, selection and scroll position when revealing hidden sectors.
function setupTimingColumns() {
  const button = $("timing-columns"), board = $("board");
  let all = false;
  function sync() {
    const title = all ? say("timing_auto") : say("timing_all");
    button.title = title;
    button.setAttribute("aria-label", title);
    pressed(button,all);
    board.classList.toggle("all-times",all);
  }
  button.addEventListener("click", () => { all = !all; sync(); });
  sync();
}
// Full screen for the entire timing workspace is independent of the video player.
// Keep a single document and live connection across tab changes and browser Esc.
function setupObserverScreen() {
  const root = document.documentElement, button = $("observer-screen"), error = $("screen-error");
  const enter = root.requestFullscreen || root.webkitRequestFullscreen;
  const exit = document.exitFullscreen || document.webkitExitFullscreen;
  if (!enter || !exit || (document.fullscreenEnabled ?? document.webkitFullscreenEnabled) === false) return;
  const active = () => (document.fullscreenElement || document.webkitFullscreenElement) === root;
  let timer;
  function sync() {
    const on = active(), title = on ? say("bc_exit_fullscreen") : say("observer_fullscreen");
    pressed(button,on);
    button.title = title;
    button.setAttribute("aria-label", title);
    error.hidden = true;
  }
  function failed() {
    error.textContent = say("observer_fullscreen_error");
    error.hidden = false;
    clearTimeout(timer);
    timer = setTimeout(() => { error.hidden = true; }, 4500);
  }
  button.addEventListener("click", async () => {
    try {
      if (active()) await exit.call(document);
      else await enter.call(root);
      sync();
    } catch { failed(); }
  });
  for (const prefix of ["","webkit"]) {
    document.addEventListener(prefix + "fullscreenchange", sync);
    document.addEventListener(prefix + "fullscreenerror", event => {
      if (event.target === root) failed();
    });
  }
  sync();
  button.hidden = false;
}
async function start() {
  setupTouchScroll();
  // The server can already be listening while Studio prepares its labels.
  // Retry only that request, before binding controls or starting the clock.
  for (;;) {
    try {
      const labels = await json("strings.json");
      if (labels?.lang && labels.h_board) { T = labels; break; }
    } catch (e) { /* A temporary loss of connectivity can also affect the first request. */ }
    if (remoteEnded) return;
    $("state").className = "state lost";
    $("state").textContent = "…";
    await new Promise(resolve => setTimeout(resolve, 1000));
  }
  document.title = say("title");
  document.documentElement.lang = T.lang || "en";
  $("h-board").textContent = say("h_board"); $("h-map").textContent = say("h_map");
  $("h-me").textContent = say("h_me"); $("waiting-text").textContent = say("waiting");
  $("open-next-stop-label").textContent = say("f12_title");
  $("h-inputs").textContent = say("me_inputs");
  $("name-delta-time").textContent = say("me_delta_time");
  $("name-delta-speed").textContent = say("me_delta_speed");
  $("driver-deltas").title = say("me_best_hint");
  $("name-speed").textContent = say("me_speed");
  $("name-revs").textContent = say("me_revs");
  $("gear").title = say("me_gear");
  $("h-radar").textContent = say("me_radar");
  $("h-line").textContent = say("map_line");
  $("h-traffic").textContent = say("traffic");
  $("h-circle").textContent = say("circle");
  $("h-pace").textContent = say("pace");
  $("h-air").textContent = say("me_tyres");
  $("air-note").textContent = say("me_air_sectors");
  for (const name of ["clutch","brake","throttle","steer"]) {
    $("label-" + name).textContent = $("input-" + name).title = say("me_" + name);
  }
  $("input-steer").title = say("me_steer_hint");
  $("map-message").textContent = say("map_pending");
  setupInspection();
  setupFollow();
  setupMapZoom();
  recallLayers();
  // A layer that is ticked draws the maps again; the picture is fetched when it is first wanted.
  setupLayers("map",circuitLayers,name => {
    if (name === "picture") void syncCircuitImage(true);
    else if (last && !remoteEnded) refreshMap(currentState());
  });
  syncCircuitImage = setupCircuitImage();
  setupHighlights();
  setupWorkspace();
  setupLaps();
  setupRemoteLeave();
  setupObserverScreen();
  setupTimingColumns();
  broadcast = setupBroadcast();
  window.addEventListener("resize", draw);
  await pollTiming();
}
start();
</script>
</body>
</html>
""".replace("__MAP_ARROW_HEX__", json.dumps(MAP_ARROW_HEX))
    .replace("__MAP_PODIUM_HEX__", json.dumps(MAP_PODIUM_HEX))
    .replace("__CAR__", json.dumps({"points": CAR_POINTS, "path": CAR_ARROW, "radius": CAR_RADIUS}))
    .replace("__SLOT_CARDS__", _CARDS)
    .replace("__SLOT_ACTIONS__", _ACTIONS)
    .replace("__MAP_STYLE__", json.dumps(MAP_STYLE))
    .replace("__LEARNT__", json.dumps(DRIVEN_ROAD, separators=(",", ":")))
    .replace("__OBSERVER_STYLE__", OBSERVER_STYLE)
    .replace(
        "__OBSERVER_SKINS__",
        json.dumps(sorted({key for key, light in SKINS}), separators=(",", ":")),
    )
    .replace(
        "__OBSERVER_CUSTOM__",
        json.dumps([list(CUSTOM_COLOURS), list(CUSTOM_PROPERTIES)], separators=(",", ":")),
    )
    .replace("__MAP_BG__", str(MAP_STYLE["background"]))
    .replace("__PAIR_COLOURS__", json.dumps(PAIR_COLOURS))
    .replace("__COCKPIT_STYLE__", COCKPIT_STYLE)
    .replace("__COCKPIT_DELTAS__", COCKPIT_DELTAS)
    .replace("__COCKPIT_CONTROLS__", COCKPIT_CONTROLS)
    .replace("__COCKPIT_JS__", COCKPIT_JS)
    .replace("__WHEELS_STYLE__", WHEELS_STYLE)
    .replace("__WHEELS_JS__", WHEELS_JS)
    .replace("__DIAL_STYLE__", DIAL_STYLE)
    .replace("__DIAL_JS__", DIAL_JS)
    .replace("__GAUGE_STYLE__", GAUGE_STYLE)
    .replace("__GAUGE_JS__", GAUGE_JS)
    .replace("__RADAR_STYLE__", RADAR_STYLE)
    .replace("__RADAR_PANEL__", RADAR_PANEL)
    .replace("__RADAR_JS__", RADAR_JS)
    .replace("__CIRCLE_STYLE__", CIRCLE_STYLE)
    .replace("__CIRCLE_PANEL__", CIRCLE_PANEL)
    .replace("__CIRCLE_JS__", CIRCLE_JS)
    .replace("__LINE_STYLE__", LINE_STYLE)
    .replace("__LINE_PANEL__", LINE_PANEL)
    .replace("__LINE_JS__", LINE_JS)
    .replace("__SCREENS_STYLE__", SCREENS_STYLE)
    .replace("__SCREENS_PANEL__", SCREENS_PANEL)
    .replace("__SCREENS_JS__", SCREENS_JS)
    .replace("__TRENDS_STYLE__", TRENDS_STYLE)
    .replace("__TRENDS_PANEL__", TRENDS_PANEL)
    .replace("__TRENDS_JS__", TRENDS_JS)
    .replace("__LAYERS_STYLE__", LAYERS_STYLE)
    .replace("__LAYERS_JS__", LAYERS_JS)
    .replace("__MAP_LAYERS__", layers_menu("map", "track-map"))
    .replace("__LAPS_STYLE__", LAPS_STYLE)
    .replace("__LAPS_TAB__", LAPS_TAB)
    .replace("__LAPS_PANEL__", LAPS_PANEL)
    .replace("__LAPS_JS__", LAPS_JS)
    .replace("__MOTION_JS__", MOTION_JS)
    .replace("__PITS_STYLE__", PITS_STYLE)
    .replace("__PITS_PANEL__", PITS_PANEL)
    .replace("__PITS_JS__", PITS_JS)
    .replace("__HIGHLIGHT_STYLE__", HIGHLIGHT_STYLE)
    .replace("__HIGHLIGHT_SCRIPT__", HIGHLIGHT_SCRIPT)
    .replace("__BROADCAST_STYLE__", BROADCAST_STYLE)
    .replace("__BROADCAST_LAUNCHER__", BROADCAST_LAUNCHER)
    .replace("__BROADCAST_PANEL__", BROADCAST_PANEL)
    .replace("__VIDEO_JS__", VIDEO_JS)
    .replace("__PEER_JS__", PEER_JS)
    .replace("__BROADCAST_JS__", BROADCAST_JS)
)
