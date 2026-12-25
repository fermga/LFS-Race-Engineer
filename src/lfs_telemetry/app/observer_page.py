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
tyre events, gaps to rivals and fuel strategy) and the map with
each car's position, heading and pit-lane status. The observed car
stays green throughout the session.

Overview combines the standings, the circuit and compact driver readings.
Driver tracking shows up to four public cards. Map expands the circuit and session
log. Engineer needs local driver telemetry. Compact screens show one
view at a time and keep the same driver choices.
"""

from __future__ import annotations

import base64
import json

from ..app_paths import data_dir
from ..appearance import SKINS
from ..telemetry.map_markers import MAP_ARROW_HEX, MAP_PODIUM_HEX
from ..telemetry.map_style import MAP_STYLE
from .observer_appearance import CUSTOM_COLOURS, CUSTOM_PROPERTIES, OBSERVER_STYLE
from .observer_broadcast import BROADCAST_JS, BROADCAST_LAUNCHER, BROADCAST_PANEL, BROADCAST_STYLE
from .observer_highlights import HIGHLIGHT_SCRIPT, HIGHLIGHT_STYLE, PAIR_COLOURS
from .observer_peer import PEER_JS
from .observer_pits import PITS_JS, PITS_PANEL, PITS_STYLE
from .observer_radar import RADAR_JS, RADAR_PANEL, RADAR_STYLE
from .observer_video import VIDEO_JS


def _click_sample() -> str:
    """Keep local and remote controls self-contained, including the optional sound."""
    try:
        sample = (data_dir() / "branding" / "click.wav").read_bytes()
    except OSError:
        return ""
    return base64.b64encode(sample).decode("ascii")


def _per_slot(template: str) -> str:
    """Generate the picker, card and context menu from a single set of driver slots."""
    return "\n".join(template.format(side=side, key=side.lower()) for side in PAIR_COLOURS)


_CHOICES = _per_slot(
    """        <div class="choice side-{key}">
          <button type="button" id="activate-{key}" aria-pressed="false" disabled>{side}</button>
          <span class="driver-select"><select id="pair-{key}" aria-controls="card-{key}"></select><span class="driver-caption" aria-hidden="true"></span></span>
        </div>"""
)
_CARDS = _per_slot(
    """        <article class="side-{key}" id="card-{key}" aria-labelledby="pair-{key}" hidden>
          <div class="card-top">
            <b class="card-side">{side}</b>
            <span class="tracked-name" id="name-{key}"></span>
            <span id="status-{key}"></span>
            <span class="detail-live" id="speed-{key}"></span>
            <button type="button" id="obs-{key}" aria-pressed="false" hidden>Δ Obs</button>
          </div>
          <div id="brief-{key}" class="brief"></div>
          <div id="body-{key}" class="card-data"></div>
          <div id="trace-{key}" class="trace"></div>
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
  /* Stable navigation above the timing strip. Sector or flag updates never move the tabs. */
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
  #observer-screen, #observer-clicks { cursor: pointer; width: var(--control); height: var(--control);
    display: grid; place-items: center; color: var(--text); background: transparent;
    border-radius: 7px; border: 1px solid var(--outline); }
  :is(#observer-screen,#observer-clicks):is(:hover,[aria-pressed=true]) {
    color: var(--accent); border-color: var(--accent); background: var(--active); }
  #observer-clicks[aria-pressed=false] .waves, #observer-clicks[aria-pressed=true] .muted { display:none; }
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
  /* A pole and a waving flag distinguish flags from car markers and lap records. */
  .flag { display: inline-flex; align-items: center; gap: 7px; font-size: 12px;
    padding: 5px 10px; border-radius: 4px; font-weight: 700; letter-spacing: .03em;
    background: var(--raised); overflow-wrap: anywhere; }
  .flag.green { color: var(--good); background: #19382d; }
  .flag.yellow { color: var(--bg); background: var(--yellow); }
  .flag.yellow { flex-wrap: wrap; row-gap: 3px; }
  .flag.yellow .flag-label { white-space: nowrap; }
  .flag.yellow .yellow-drivers { flex: 1 1 8em; }
  @media (min-width: 1001px) {
    .session:has(.flag.yellow) { flex-shrink: 1; max-width: 54%; }
  }
  .flag.finish { color: var(--text); background: #303b48; }
  .flag::before {
    content: ""; display: inline-block; flex: none; width: 15px; height: 15px; background: currentColor;
    clip-path: polygon(0 0, 40% 0, 75% 13%, 100% 5%, 100% 65%, 75% 73%, 40% 60%, 13% 60%, 13% 100%, 0 100%);
  }
  .flag.finish::before {
    background: conic-gradient(#101418 25%, #f2f4f6 0 50%, #101418 0 75%, #f2f4f6 0) 0 0 / 6px 6px;
  }
  #progress { flex: none; height: 3px; background: var(--line); }
  #progress-fill { height: 100%; width: 0; background: var(--accent); transition: width .5s linear; }
  @media (prefers-reduced-motion: reduce) { #progress-fill { transition: none; } }
  /* Overview keeps the standings and circuit still when a card is selected.
     Focused views reuse these elements, including the native select controls. */
  main { flex: 1; min-height: 0; overflow: auto; display: grid;
    --gap: clamp(10px,1vw,18px); gap: var(--gap); padding: var(--gap);
    grid-template-columns: minmax(0,55fr) minmax(0,45fr);
    grid-template-rows: minmax(0,1fr) auto; }
  section, #detail { min-width: 0; min-height: 0; overflow: hidden; display: flex; flex-direction: column;
    background: var(--panel); border: 1px solid var(--line); border-radius: var(--radius); }
  section h2 { display: flex; align-items: center; gap: 9px; flex: none; margin: 0; padding: 12px var(--pad);
    color: var(--text); background: var(--tile); border-bottom: 1px solid var(--line); }
  section h2 svg { color: var(--me); }
  #timing { display: contents; }
  #board { container: board / inline-size; grid-area: 1 / 1; }
  #map { grid-area: 1 / 2; container: map / size; }
  #detail { grid-area: 2 / 1; container: board / inline-size; padding: 12px; }
  #driver { grid-area: 2 / 2; }
  /* LFS camera controls float over the page in use, opened from the header.
     The Monitor docks the same panel. The map keeps its own target. */
  main:not([data-director]) #camera-panel { display: none; }
  #camera-panel { align-self: start; max-height: 100%;
    container: camera / inline-size; overflow-y: auto; }
  main[data-director]:not([data-view=broadcast],[data-fullscreen]) #camera-panel:not([hidden]) {
    display: block; position: fixed; z-index: 11; right: 14px; top: 112px;
    width: min(430px,calc(100vw - 28px)); max-height: calc(100dvh - 126px);
    box-shadow: 0 12px 36px #000c; }
  main[data-director]:not([data-view=broadcast],[data-fullscreen]) #camera-panel h2 {
    cursor: grab; touch-action: none; user-select: none; }
  /* On a phone it is a sheet along the lower edge, wherever it was left. */
  @media (max-width: 700px) {
    main[data-director]:not([data-view=broadcast],[data-fullscreen]) #camera-panel:not([hidden]) {
      left: 0 !important; right: 0 !important; top: auto !important; bottom: 0;
      width: auto; max-height: 64dvh; border-radius: 14px 14px 0 0; }
  }
  #view-lfs { color: var(--me); }
  #view-lfs[aria-pressed=true] { border-color: var(--accent); background: var(--active); color: var(--accent); }
  /* The Monitor has its own button for the same panel. */
  body:has(main[data-view=broadcast]) #view-lfs { display: none; }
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
    gap: 5px; margin-block: 7px 12px; }
  #camera-panel #camera-views button { padding-inline: 7px; font-size: 13px; }
  #camera-hud { display: grid; align-items: center; gap: 4px; margin-bottom: 10px;
    grid-template-columns: max-content repeat(4,minmax(0,1fr)); }
  #camera-hud-title { color: var(--dim); font-size: 12px; font-weight: 600; }
  #camera-panel #camera-hud button { padding-inline: 3px; font-size: 13px; }
  @container camera (width < 365px) {
    #camera-hud { grid-template-columns: repeat(4,minmax(0,1fr)); }
    #camera-hud-title { grid-column: 1 / -1; }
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
  main.no-driver #map { grid-row: 1 / -1; }
  main[data-view=overview] #board:has(+ #detail[hidden]) { grid-row: 1 / -1; }
  main:not([data-view=overview]) { grid-template-rows: minmax(0,1fr); }
  main:is([data-view=cards],[data-view=map]) { grid-template-columns: clamp(305px,26vw,465px) minmax(0,1fr); }
  main:not([data-view=overview]) #map { grid-row: 1; }
  main:is([data-view=map],[data-view=cards]) #driver,
  main:is([data-view=map],[data-view=driver]) #detail,
  main[data-view=cards] #map, main[data-view=driver] #board { display: none; }
  main[data-view=cards] #detail { grid-area: 1 / 2; overflow-y: auto; }
  main[data-view=driver] { grid-template-columns: minmax(0,54fr) minmax(0,46fr); }
  main[data-view=driver] #driver { grid-area: 1 / 1; overflow-y: auto; }
  main[data-view=driver] #driver-brief, main[data-view=driver] #open-driver,
  main[data-view=overview] #me { display: none; }
  #driver-brief { padding: 10px var(--pad); container-type: inline-size; }
  #driver-brief .me-pos { font-size: 26px; }
  #driver-brief .me-name { font-size: 16px; }
  #driver-brief .speed { font-size: 18px; }
  #driver-brief .me-who { gap: 3px 8px; }
  #driver-brief .me-context { gap: 4px 7px; color: var(--text); align-items: center; }
  #driver-brief .me-context svg { width: 15px; height: 15px; color: var(--dim); }
  @container (max-width: 425px) {
    #driver-brief .me-top { grid-template-columns: auto minmax(0,1fr) auto; gap: 5px 9px; }
    #driver-brief .me-pos { grid-row: span 2; }
    #driver-brief .me-who { grid-column: 2/-1; }
    #driver-brief .speed { text-align: left; }
    #driver-brief .me-context { grid-column: 3; justify-self: end; }
  }
  @container (max-width: 297px) {
    #driver-brief .me-top { column-gap: 6px; }
    #driver-brief .me-pos { font-size: 22px; }
    #driver-brief .me-context svg { display: none; }
  }
  .open-panel { display: inline-flex; gap: 5px; align-items: center; margin-left: auto;
    border: 1px solid var(--outline); background: var(--active); color: var(--accent); padding: 4px 8px;
    font: 600 13px var(--font); cursor: pointer; border-radius: 5px; }
  .open-panel::after { content: ""; height: 6px; width: 6px; margin-right: 2px;
    border: solid currentColor; border-width: 1px 1px 0 0; transform: rotate(45deg); }
  .open-panel:hover, .open-panel:focus-visible { background: var(--raised); border-color: var(--me); }
  #open-driver, #open-next-stop { margin-block: -6px; }
  main:not([data-view=driver]) #open-next-stop { display: none; }
  #open-next-stop { min-height: 32px; border-color: #40799a; background: var(--active); }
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
    main:is([data-view=map],[data-view=cards]) #board .scroll .best { display: table-cell; }
    main:is([data-view=map],[data-view=cards]) #board:has(.int) .scroll .best { display: none; }
    main[data-view=map] #history { min-height: min(25cqh,230px); }
    main[data-view=map] #session-log { max-height: min(25cqh - 30px,200px); }
  }
  /* Keep the timing columns steady when a position or a penalty changes. */
  #total { margin-left: auto; color: var(--dim); display: inline-flex; gap: 6px; align-items: center;
    font-size: 13px; font-variant-numeric: tabular-nums; }
  #total svg { width: 16px; height: 16px; color: inherit; }
  #timing-columns, #map-photo { display: grid; place-items: center; cursor: pointer;
    flex: none; width: var(--control); height: var(--control); margin-block: -6px;
    padding: 3px; border: 1px solid var(--outline); border-radius: 7px;
    background: var(--panel); color: var(--dim); }
  #timing-columns svg, #map-photo svg { color: inherit; }
  #timing-columns:hover, #map-photo:hover { border-color: var(--accent); color: var(--accent); }
  #timing-columns[aria-pressed=true], #map-photo[aria-pressed=true] {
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
  @media (hover: hover) {
    #rows tr[data-driver]:hover .identity > span:first-child { text-decoration: underline; text-underline-offset: 3px; }
  }
  button.identity { border: 0; background: none; color: inherit; font: inherit;
    cursor: pointer; width: 100%; padding: 0; text-align: left; }
  button.identity:focus-visible { outline: 2px solid transparent; }
  #rows .identity:focus-visible > span:first-child {
    text-decoration: underline 2px; text-underline-offset: 3px; }
  .detail-head { display: grid; gap: 8px; align-items: center; flex: none;
    grid-template-columns: repeat(4,minmax(0,1fr)) auto; }
  .map-action { flex: none; display: inline-flex; gap: 6px; align-items: center; margin-left: auto;
    padding: 0 9px; min-height: 28px; border: 1px solid var(--outline); border-radius: 5px;
    background: var(--active); color: var(--accent); font: 600 13px var(--font); cursor: pointer; }
  h2 .map-action { margin-block: -5px; }
  .map-action:hover:enabled { border-color: var(--me); }
  .map-action:focus-visible { outline: 2px solid var(--text); outline-offset: 1px; }
  .map-action:disabled { opacity: .55; cursor: default; }
  .detail-meta { display: flex; flex-wrap: wrap; align-items: center; gap: 3px 12px;
    color: var(--dim); font-size: 13px; overflow-wrap: anywhere; margin: 3px 0 7px; }
  #detail .times { margin: 0; }
  #detail .k { color: var(--dim); font-size: 11px; text-transform: uppercase; }
  #detail .fact .v { font-size: 17px; }
  #detail .good { color: var(--good); }
  #detail .bad { color: var(--bad); }
  @container board (max-width: 535px) {
    #detail .times { grid-template-columns: 1fr 1fr; gap: 5px 0; }
    #detail .fact:nth-child(odd) { border: 0; padding: 0; }
    #detail .sectors th:first-child { width: 64px; white-space: normal; overflow-wrap: anywhere; }
    #detail .sectors .v { display: block; margin: 0; font-size: clamp(12px,4cqw,13px); }
    #detail .sectors :is(th,td) { padding-inline: 1px; font-size: 11px; }
  }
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
  .timing-place.fastest, .rival.timed .fastest { color: var(--purple); }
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
  /* The diagram stays mounted when the timing or strategy markup changes. Keep
     live controls together, followed by timing and the optional stop details. */
  #me { padding: var(--pad); container-type: inline-size; }
  #car-details { display: grid; gap: clamp(8px,1.3cqw,14px);
    grid-template-columns: repeat(2,minmax(0,1fr));
    grid-template-areas: "driver driver" "wheels inputs" "wheels fuel"; }
  #driver-times, #driver-extras { display: contents; }
  #driver-times .me-top { grid-area: driver; padding: 1px 3px 4px; }
  #wheels { grid-area: wheels; }
  #me .strategy { grid-area: fuel; container-type: inline-size; }
  #me .rivals { grid-column: 1/-1; }
  #me .performance { grid-column: 1/-1; order: 1; }
  #me :is(.block,#driver-inputs) { min-width: 0; background: var(--tile);
    padding: clamp(8px,1.35cqw,15px); border-radius: calc(var(--radius) - 3px); }
  #driver-inputs { grid-area: inputs; display:grid; align-items:center;
    grid-template-columns:repeat(2,minmax(0,1fr)); gap:8px clamp(8px,1.65cqw,18px); }
  #driver-inputs h3 { grid-column:1/-1; }
  .control-level { display:grid; grid-template-columns:1fr auto; align-items:baseline;
    gap:4px; font:600 clamp(12px,1.6cqw,14px)/1.2 var(--font); color:var(--dim); }
  .control-level b { font:650 clamp(14px,1.95cqw,18px)/1.2 var(--figures); color:var(--text); white-space:nowrap;
    font-variant-numeric:tabular-nums; }
  .control-level i { grid-column:1/-1; height:7px; border-radius:4px;
    overflow:hidden; background:#41556b; }
  .control-level em { display:block; height:100%; transform-origin:left; background:var(--meter); }
  #input-throttle { --meter:var(--good); }
  #input-brake { --meter:var(--bad); }
  #input-clutch { --meter:var(--purple); }
  #input-steer { grid-template-columns:auto minmax(0,1fr); gap:1px 9px; align-items:center; }
  #input-steer span { align-self:end; }
  #val-steer { align-self:start; }
  #steer-wheel { grid-row:1/3; width:clamp(34px,5cqw,49px); height:auto;
    color:var(--me); transform-origin:center; }
  @media (prefers-reduced-motion:no-preference) {
    #input-steer:not(.missing) #steer-wheel { transition:transform 90ms linear; }
  }
  #input-steer.missing #steer-wheel { opacity:.32; color:var(--dim); }
  .control-level.missing i { opacity:.38; }
  @container (min-width: 660px) {
    #me .rivals { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:0 12px; }
    #me .rivals h3 { grid-column:1/-1; }
    #me .rival + .rival { border-left:1px solid var(--line); padding-left:12px; }
  }
  @container (max-width: 499px) {
    #car-details { grid-template-columns:minmax(0,1fr);
      grid-template-areas:"driver" "inputs" "wheels" "fuel"; }
    #driver-inputs { gap:8px 14px; }
    #driver-times .me-top { padding: 1px 0; }
    .me-top .me-pos { font-size: 24px; }
    .me-top .me-name { font-size: 16px; }
    .me-top .gear { min-width: 32px; padding: 6px; }
    .speed-delta { font-size: 11px; }
  }
  @container (max-width: 325px) {
    #driver-times .me-top { grid-template-columns:auto minmax(0,1fr) auto; gap:5px 8px; }
    #driver-times .me-who { grid-column:2/-1; }
    #driver-times .speed { grid-column:1/3; display:flex; align-items:baseline; gap:6px; }
  }
  #me .k { font-size: 11px; white-space: nowrap; }
  .me-top { display: grid; grid-template-columns: auto minmax(0, 1fr) auto auto; align-items: center; gap: 10px; }
  .me-pos { font: 700 33px/1 var(--figures); color: var(--me); font-variant-numeric: tabular-nums; }
  .me-pos .arrow { vertical-align: 9px; font-size: 13px; margin-left: 4px; }
  .me-who { min-width: 0; display: flex; flex-wrap: wrap; align-items: center; gap: 3px 10px; }
  .me-name { margin-right: auto; font-size: 18px; font-weight: 600; overflow-wrap: anywhere; }
  .me-context { display: flex; flex-wrap: wrap; gap: 3px 10px; font-weight: 600; font-size: 13px;
    color: var(--dim); font-variant-numeric: tabular-nums; }
  .me-context span { white-space: nowrap; }
  .me-context .reference { color: var(--me); }
  .gear, .speed { font: 700 clamp(20px,3cqw,28px)/1.1 var(--figures); font-variant-numeric: tabular-nums; text-align: right; }
  .speed small, .speed-delta { font: 600 12px/1.15 var(--font); color: var(--dim); }
  .gear { padding: 8px; min-width: 40px; text-align: center; border-radius: 7px;
    background: var(--active); color: var(--me); }
  #me h3 { margin: 0; font: 650 clamp(12px,1.36cqw,14px)/1.35 var(--font);
    text-transform: uppercase; letter-spacing: .055em; color: var(--me);
    display: flex; flex-wrap: wrap; gap: 3px 6px; align-items: baseline; justify-content: space-between; }
  #me h3 span { font-size: 12px; letter-spacing: normal; text-transform: none; color: var(--dim); }
  .live-delta strong { font: 700 17px/1 var(--figures); margin-left: 4px; }
  .block { min-width: 0; background: var(--tile); border-radius: 5px; padding: 8px 10px; }
  .times { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); margin-top: 6px; }
  .fact + .fact { border-left: 1px solid var(--rule); padding-left: 10px; }
  .fact .v { font: 650 20px/1.2 var(--clock-font); font-variant-numeric: tabular-nums; white-space: nowrap; }
  .sectors { table-layout: fixed; border-top: 1px solid var(--rule); margin-top: 6px; }
  .sectors :is(th,td) { position: static; background: none; border: 0; padding: 1px 5px;
    color: var(--dim); font-size: 13px; font-weight: 600; }
  .sectors th:first-child { width: 124px; padding-left: 0; text-align: left; }
  .sectors thead th { padding-top: 4px; }
  .sectors :is(td,.v) { font-family: var(--figures); }
  .sectors .v { margin-left: 6px; font-size: 15px; font-weight: 700; color: var(--text); }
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
  .wheels { container: wheels / inline-size;
    display: flex; flex-direction: column; gap: 8px; }
  .wheel-plan { flex: 1; display: grid; align-items: stretch; gap: 7px 5px;
    grid-template-columns: minmax(0, 1fr) clamp(40px, 22cqw, 90px) minmax(0, 1fr);
    grid-template-rows: 1fr 1fr; }
  .wheel-plan svg.chassis { grid-area: 1 / 2 / 3 / 3; width: 100%; height: 100%;
    align-self: center; max-height: 235px; fill: none; stroke: none; }
  #dash-warnings { grid-area: 1 / 2 / 3 / 3; z-index: 1; display: grid;
    align-self: center; justify-items: center; gap: 2px; }
  .dash-lamp { display: grid; place-items: center; width: clamp(23px, 11cqw, 29px);
    height: 22px; background: #382917; color: #ffc062; border: 1px solid #aa7339;
    border-radius: 5px; box-shadow: 0 0 0 1px #121a22; }
  .dash-lamp svg { width: 100%; height: 18px; stroke-width: 2; }
  .dash-lamp:is(.engine_severe,.oil_warn,.battery) {
    background: #431e27; color: #ff9292; border-color: #b35460; }
  .dash-lamp.engine_severe { background: #b7283a; color: #fff; border-color: #ff9292; }
  .corner { padding: clamp(5px,2.1cqw,9px); border-radius: 7px; background: var(--panel);
    display: grid; align-content: space-evenly; gap: 4px; }
  .wheel-readings { display: grid; grid-template-columns: auto auto; align-items: baseline;
    justify-content: space-between; row-gap: 2px;
    color: var(--dim); font: 600 clamp(12px,4.7cqw,15px)/1.2 var(--figures); }
  .wheel-id { font: 650 12px var(--font); color: var(--dim); }
  .temperature { grid-area: 2 / 1 / auto / -1; white-space: nowrap; justify-self: center; }
  .air { font: 700 clamp(19px,8cqw,27px)/1.1 var(--figures); color: var(--text);
    white-space: nowrap; letter-spacing: -.03em; }
  /* Reserve the same narrow slot even when empty. No animation or tile recolouring. */
  .thermal { display: inline-block; width: 10px; margin-right: -10px; text-align: center;
    font: 600 13px/1 var(--font); vertical-align: 2px; }
  .wheels .up { color: #e8ad77; }
  .wheels .down { color: #8ebfe3; }
  .wheel-lights { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: clamp(2px, 1.3cqw, 5px); }
  .event { height: clamp(16px, 7.5cqw, 22px); border-radius: 4px;
    background: var(--bg); color: #8497ac; }
  .event svg { display: block; width: 100%; height: 100%; stroke-width: 2; }
  .event.active { color: #121216; }
  .event.lock.active { background: #9c0a22; }
  .event.spin.active { background: #ffffff; }
  .event.slide.active { background: #33bbfd; }
  #driver.offline #driver-brief { visibility: hidden; }
  #driver.offline .wheel-plan { opacity: .6; }
  @container wheels (max-width: 264px) {
    .corner { padding: 5px 4px; }
    .wheel-plan { column-gap: 3px; grid-template-columns: minmax(0, 1fr) 21cqw minmax(0, 1fr); }
    .thermal { width: 9px; margin-right: -9px; font-size: 12px; vertical-align: 1px; }
  }
  @container wheels (max-width: 210px) {
    .wheel-id, .wheel-readings { font-size: 11px; }
    .air { font-size: 18px; }
    .corner { padding-inline: 2px; }
    .wheel-plan { column-gap: 2px; grid-template-columns: minmax(0, 1fr) 18cqw minmax(0, 1fr); }
    .thermal { width: 8px; margin-right: -8px; }
  }
  .rival { display: grid; grid-template-columns: 51px minmax(0, 1fr) auto 44px; align-items: baseline;
    gap: 5px; margin-top: 5px; font-size: 13px; white-space: nowrap; }
  .rival b { overflow: hidden; text-overflow: ellipsis; font-weight: 600; }
  .rival > span, .fuel span { color: var(--dim); font-size: 12px; }
  .rival strong { text-align: right; font: 650 14px/1.3 var(--figures); }
  .rival.timed { grid-template-columns: 48px minmax(0, 1fr) auto 50px; }
  .rival.timed strong { font-size: 13px; }
  .fuel { display: flex; justify-content: space-between; gap: 4px; margin-top: 4px; }
  .fuel strong { display: block; font: 650 16px/1.3 var(--figures); font-variant-numeric: tabular-nums; }
  .fuel-margin { font-size: 14px; font-weight: 600; margin-top: 5px; }
  .fuel-margin.low { color: var(--yellow); }
  #me .strategy .fuel { display:grid; grid-template-columns:auto auto auto; align-items:end;
    gap:4px 8px; justify-content:space-between; margin-top:7px; }
  #me .strategy .fuel strong { white-space:nowrap; }
  #me .strategy .fuel-margin { margin-top:7px; }
  @container (max-width: 290px) {
    #me .strategy .fuel { grid-template-columns:minmax(0,1fr); gap:2px; }
    #me .strategy .fuel > div { display:flex; flex-wrap:wrap; align-items:baseline;
      gap:0 6px; justify-content:space-between; }
    #me .strategy .fuel span { font-size:12px; }
    #me .strategy .fuel strong { font-size:14px; }
    #me .strategy .fuel-margin { font-size:13px; }
  }
  .offline :is(.penalty,.notice), #board.offline .arrow,
  #driver.offline :is(.arrow, .speed, .gear, .fuel-margin, .comparison, .live-delta, .trend),
  #detail.offline :is(.detail-live, .detail-meta, .comparison) { visibility: hidden; }
  @container (max-width: 596px) {
    .block { padding: 7px 8px; }
    .fact .v { font-size: 18px; }
    .rival { grid-template-columns: 45px minmax(0, 1fr) auto 37px; gap: 3px; }
    .rival strong, .fuel-margin { font-size: 13px; }
    .fuel strong { font-size: 15px; }
    .rival.timed { grid-template-columns: 42px minmax(0, 1fr) auto 44px; }
    .rival.timed strong { font-size: 12px; }
    .sectors :is(th,td) { padding-inline: 2px; }
    .sectors th:first-child { width: 110px; }
  }
  @container (min-width: 520px) {
    #me .sectors td { font-size: 15px; }
  }
  @container (min-width: 830px) {
    #me .rival { font-size: 15px; }
    #me .rival strong, #me .sectors .v { font-size: 16px; }
    #me .rival > span, #me .sectors th, #me .rivals h3 span { font-size: 13px; }
    #me .fact .v { font-size: 23px; }
    #me .rival { padding-block: 4px; }
  }
  @container (max-width: 440px) {
    .me-top { gap: 7px; }
    .me-context { font-size: 12px; }
    .fact + .fact { padding-left: 5px; }
    .fact .v { font-size: clamp(13px, 4.35cqw, 18px); }
    #me .k { font-size: 10px; letter-spacing: .03em; }
    .sectors th:first-child { width: 99px; white-space: normal; }
    .sectors .v { display: block; margin: 0; font-size: 13px; }
    .sectors :is(th,td) { font-size: 12px; }
    .rival { grid-template-columns: 50px minmax(0, 1fr) auto 55px; }
    .fuel { justify-content: start; gap: 6%; }
  }
  @container (max-width: 330px) {
    .times { grid-template-columns: 1fr 1fr; row-gap: 6px; }
    .fact:nth-child(odd) { border: 0; padding: 0; }
    .fact .v { font-size: 16px; }
    #me .sectors th:first-child { width: 72px; white-space: normal; }
    #me .sectors td { padding-inline: 1px; }
    .sectors .v, .sectors :is(th,td) { font-size: 11px; }
  }
  /* The canvas has an explicit size so that changing its pixel density cannot resize the page. */
  .map-body { display: flex; flex-direction: column; flex: 1; min-height: 0; }
  #map h2 { container: map-tools / inline-size; }
  .map-zoom { display:flex; gap:3px; margin-left:auto; }
  .map-zoom .map-action { justify-content:center; width:var(--control); height:var(--control);
    padding:0; margin: -2px 0; font-size:20px; touch-action:manipulation; }
  .map-zoom svg { color:inherit; }
  #map-photo { margin-block: -2px; margin-left: 0; }
  #map-photo[aria-busy=true] { opacity:.65; cursor:progress; }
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
    #map #full-map { width:var(--control); height:var(--control); overflow:hidden; padding:0;
      font-size:0; justify-content:center; margin-block:-2px; gap:0; }
    #full-map::before { content:"↩︎"; font-size:20px; }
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
    .record { order: 3; }
    #views { order: 4; flex: 1 0 100%; min-height: 40px; border-top: 1px solid var(--line); }
    #views button { flex: 1; padding-inline: 3px; }
    .flag { font-size: 11px; padding: 4px 6px; }
    .laps { font-size: 15px; }
    main { --gap: 8px; display: flex; flex-direction: column; }
    #camera-panel { width: 100%; }
    #camera-panel button, #camera-driver { min-height: 42px; }
    #board { min-height: 215px; flex: 1; }
    #driver, #detail { flex: none; }
    #detail { padding: 9px; }
    #map { flex: 1; min-height: 340px; }
    main:not([data-view=map]) #map, main:not([data-view=overview]) #board { display:none; }
    main[data-view=cards] #detail, main[data-view=driver] #driver { flex: 1; }
    main[data-view=overview] #driver h2 { padding-block: 9px; }
    #driver-brief { padding: 8px 10px; }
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
    .session { flex-wrap: wrap; row-gap: 3px; }
    .flag.yellow { flex: 1 1 145px; }
    .flag.yellow .yellow-drivers { flex-basis: 100%; }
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
    #camera-hud { margin-bottom: 5px; }
    .camera-jumps, #camera-status { margin-top: 5px; }
    #camera-status { padding-top: 4px; }
    .camera-body { padding: 6px; }
  }
  @media (min-width: 520px) and (max-width: 1000px) and (max-height: 480px) {
    .session:has(.flag.yellow) { flex: 1 1 0; gap: 6px; min-width: min-content; }
    .flag.yellow { row-gap: 2px; }
    .flag.yellow .yellow-drivers { flex: 1 1 100%; }
    header:has(.flag.yellow) .record { flex-basis: 100%; }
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
      #camera-views, #camera-hud { grid-column: 1; grid-template-columns: repeat(2,minmax(0,1fr));
        align-content: start; margin: 0; }
      #camera-hud-title { grid-column: 1 / -1; }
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
__RADAR_STYLE__
__PITS_STYLE__
__HIGHLIGHT_STYLE__
  /* The font shorthand resets numeric variants. Anchor the decimal points
     even in skins whose default digits have different widths. */
  #rows td:not(.name), .laps, .pick-data b, .pick-top small,
  #detail :is(.matchup td,.sectors td,.sectors .v,.own-best b,.trace .edge,.detail-live b),
  main[data-view=overview] #detail :is(.detail-live b,.brief .v),
  #me :is(.live-delta strong,.rival strong,.sectors .v,.sectors td,.speed-delta) {
    font-variant-numeric: tabular-nums lining-nums; font-kerning: none;
  }
  /* Use weight as well as contrast for older splits. Preserve the mark
     colour so gains and losses stay readable on both surfaces. */
  #rows td.sec.previous-sector, .matchup tbody tr td.previous-sector,
  #me .sectors td.previous-sector, .sectors .v.previous-sector {
    font-weight: 500;
  }
  /* Keep longer translated headings within their timing columns. */
  .matchup thead th { white-space: normal; vertical-align: bottom; text-wrap: balance; }
  @container board (width < 300px) {
    #cards-title { font-size: 16px; }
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
  .rival b, #fast, .yellow-drivers, .trace > span:first-child {
    font-family: "Segoe UI", "Segoe UI Symbol", system-ui, "Noto Sans Symbols 2", sans-serif;
    font-variant-emoji: text; }
  .identity > span:first-child, .pick button { white-space: pre; }
  .yellow-drivers { border-radius: 3px; padding: 1px 5px; background: var(--tile);
    color: var(--text); overflow-wrap: anywhere; min-width: 0; }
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
    #camera-panel .driver-caption, main[data-view=cards] .driver-caption { font-size: 14px; }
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
  @media (max-width:480px) {
    #remote-leave { width:var(--control); justify-content:center; }
    #remote-label { position:absolute; width:1px; height:1px; overflow:hidden; clip-path:inset(50%); }
  }
  /* The selected tab and the live player survive a new grid or a timing outage. */
  main.remote-hold { display:flex; flex-direction:column; }
  main.remote-hold > :not(#remote-wait,#broadcast), main.remote-hold #history,
  main.remote-hold #bc-graphics { display:none !important; }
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
  <nav id="views" aria-label="Observer">
    <button type="button" data-view="overview" aria-pressed="true">
      <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M12 4v16m0-8h9"/></svg>
      <span id="overview-text"></span>
    </button>
    <button type="button" data-view="cards" aria-pressed="false">
      <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 12h18M12 4v16"/></svg>
      <span id="view-cards"></span>
    </button>
    <button type="button" data-view="map" aria-pressed="false">
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m3 6 6-3 6 3 6-3v15l-6 3-6-3-6 3zm6-3v15m6-12v15"/></svg>
      <span id="view-map"></span>
    </button>
    <button type="button" data-view="driver" aria-pressed="false" id="view-car" disabled>
      <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="2"/><path d="m3 10 7 2 2 9 2-9 7-2"/></svg>
      <span id="view-driver"></span>
    </button>
  </nav>
  <span class="state" id="state" role="status"></span>
__BROADCAST_LAUNCHER__
  <button type="button" aria-pressed="false" aria-controls="camera-panel" id="view-lfs" hidden disabled>
    <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="5" width="13" height="14" rx="2"/><path d="M15 10l7-4v12l-7-4z"/></svg>
    <span id="camera-tab"></span>
  </button>
  <button type="button" id="remote-leave" hidden>
    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M10 4H4v16h6M9 12h12m-5-5 5 5-5 5"/></svg>
    <span id="remote-label"></span>
  </button>
  <span id="remote-error" role="alert" hidden></span>
  <button type="button" id="observer-clicks" aria-pressed="false" hidden>
    <svg viewBox="0 0 24 24" aria-hidden="true">
      <path d="M3 4l5 16 3-6 6-3zM11 14l6 6"/>
      <path class="waves" d="M13 6a5 5 0 0 1 5 5M13 2a9 9 0 0 1 9 9"/>
      <path class="muted" d="M16 3l5 5m0-5-5 5"/>
    </svg>
  </button>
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
<main class="no-driver" data-view="overview">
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
      <div id="card-heading">
        <h2 id="cards-title"></h2><span id="cards-tip"></span>
        <button type="button" id="cards-compact" aria-controls="detail-body" aria-pressed="false" hidden>
          <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="3" y="3" width="18" height="18" rx="3"/><path d="M3 12h18M12 3v18"/></svg>
          <span id="cards-compact-label"></span>
        </button>
      </div>
      <div class="tracking-grid">
        <div class="detail-head" id="slot-selectors">
__SLOT_CHOICES__
        </div>
        <div id="cards-intro" class="waiting" hidden></div>
        <div id="detail-body">
__SLOT_CARDS__
        </div>
      </div>
    </aside>
  </div>
  <section id="driver" aria-labelledby="h-me" hidden>
    <h2>
      <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="2"/><path d="m3 10 7 2 2 9 2-9 7-2"/></svg>
      <span id="h-me"></span>
      <button id="open-driver" type="button" class="open-panel"></button>
      <button id="open-next-stop" type="button" class="open-panel" aria-controls="engineer-pits" hidden>
        <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3v18m0-16c5-6 10 5 15-1v10c-5 5-10-6-15 0"/></svg>
        <span id="open-next-stop-label"></span>
      </button>
    </h2>
    <div id="driver-brief"></div>
    <div id="me">
      <div id="car-details">
        <div id="driver-times"></div>
        <div id="wheels" class="wheels block"></div>
__RADAR_PANEL__
        <div id="driver-inputs" hidden>
          <h3 id="h-inputs"></h3>
          <div class="control-level" id="input-throttle"><span id="label-throttle"></span><b id="val-throttle"></b><i><em id="bar-throttle"></em></i></div>
          <div class="control-level" id="input-brake"><span id="label-brake"></span><b id="val-brake"></b><i><em id="bar-brake"></em></i></div>
          <div class="control-level" id="input-clutch"><span id="label-clutch"></span><b id="val-clutch"></b><i><em id="bar-clutch"></em></i></div>
          <div class="control-level" id="input-steer">
            <svg id="steer-wheel" viewBox="0 0 56 56" aria-hidden="true">
              <circle cx="28" cy="28" r="23" fill="#10171e" stroke="#adbfcd" stroke-width="5"/>
              <path fill="#94abbc" d="M5 23 23 24Q28 22 33 24L51 23V29L36 33 31 50H25L20 33 5 29Z"/>
              <path fill="none" stroke="#40576c" stroke-width="7" stroke-linecap="round"
                d="M7.3 18A23 23 0 0 0 7.3 38M48.7 18A23 23 0 0 1 48.7 38"/>
              <circle cx="28" cy="29" r="7" fill="#24394d" stroke="#d4e5ef" stroke-width="1.5"/>
              <circle cx="28" cy="29" r="2" fill="currentColor"/>
              <path fill="currentColor" d="M24 2H32L31 11 28 15 25 11Z"/>
            </svg>
            <span id="label-steer"></span><b id="val-steer"></b>
          </div>
        </div>
        <div id="driver-extras"></div>
__PITS_PANEL__
      </div>
    </div>
  </section>
__BROADCAST_PANEL__
  <section id="camera-panel" aria-labelledby="camera-title" hidden>
    <h2>
      <svg viewBox="0 0 24 24" aria-hidden="true"><rect x="2" y="5" width="13" height="14" rx="2"/><path d="M15 10l7-4v12l-7-4z"/></svg>
      <span id="camera-title"></span><button type="button" id="camera-auto" aria-pressed="false" disabled></button></h2>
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
      <button type="button" class="map-action" id="map-photo" aria-controls="track-map"
        aria-pressed="false" hidden>
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
          <rect x="2" y="4" width="20" height="16" rx="3"/><circle cx="8" cy="9" r="2"/>
          <path d="m3 17 4-3 3 2 6-6 6 6"/>
        </svg>
      </button>
      <label class="follow-choice">
        <span id="follow-label"></span>
        <span class="driver-select"><select id="map-follow" aria-controls="track-map" disabled></select><span class="driver-caption" aria-hidden="true"></span></span>
      </label>
      <button id="full-map" type="button" class="map-action" aria-controls="map" hidden></button>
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
</div>
<script>
"use strict";
// The comparison colours are local to Observer. Only spectators see podium colours.
const slotColours = __PAIR_COLOURS__;
const comparisonSides = Object.keys(slotColours);
const MAP_COLORS = {...__MAP_ARROW_HEX__, ...slotColours, ...__MAP_PODIUM_HEX__};
const MAP_STYLE = __MAP_STYLE__;
const PODIUM = [null,"gold","silver","bronze"];
let T = {}, track = null, trackName = null, last = null, lastSeen = 0, asking = false;
let loadingTrack = null, retryTrackAt = 0;
const LOST_MS = 4000;  // this long without an answer, and the page says there is no signal
const POLL_MS = 100;
const MAP_FRAME_MS = 1000 / 30;
const MAP_BLEND_MS = 2 * POLL_MS;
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
  if (lapsDown > 0) return "+" + lapsDown + " " + lapUnit(lapsDown);
  if (Number.isFinite(ms)) return "+" + (ms / 1000).toFixed(3);
  if (Number.isFinite(seconds)) return "+" + seconds.toFixed(1);
  return "";
}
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

// Share the same active warnings across the timing boards and full driver cards.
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
const sectorTime = (sector) => lapTime(sector ? sector.ms : null);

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
  if (driverMenu.side === side && driverMenu.camera === camera) return;
  Object.assign(driverMenu,{side,camera});
  for (const key of comparisonSides) {
    const label = cardNode("menu",key);
    label.parentElement.disabled = !!side && side !== key;
    label.textContent = side === key ? say("clear_side",{side:key}) : say("mark_side",{side:key});
  }
  $("menu-camera").parentElement.disabled = !camera;
  $("menu-camera").textContent = camera === "full" ? say("map_full") : say("map_follow");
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
  if (action === "camera") {
    if (!followable(state,car)) return;
    replaySelection?.picks.delete("followed");
    followed = followed?.id === driverKey(car) ? null : driverRef(state,car);
    refreshMap(state);
  } else {
    chooseSide(state,action,sideOf(driverKey(car)) === action ? null : car);
    draw();
    revealTracked(action);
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
  $("board-hint").textContent = say("driver_hint");
  setupMapSelection($("track-map"));
  $("rows").addEventListener("click", event => {
    const row = event.target.closest("tr[data-driver]");
    if (row && last) inspectDriver(Number(row.dataset.driver));
  });
  $("rows").addEventListener("contextmenu", event => {
    const row = event.target.closest("tr[data-driver]");
    if (!row || !last) return;
    const state = currentState();
    const car = state.rows.find(r => driverKey(r) === Number(row.dataset.driver));
    if (car) openDriverMenu(event,driverRef(state,car),row.querySelector("button.identity"));
  });
  const menu = $("driver-menu");
  $("menu-icon").innerHTML = NOTICE_ICONS["map-focus"];
  menu.addEventListener("click", event => {
    const button = event.target.closest("button:enabled");
    if (button) applyDriverAction(button.dataset.action);
  });
  const layers = $("bc-layers");
  const dismissOutside = e => {
    if (driverMenu && !menu.contains(e.target)) closeDriverMenu();
    if (layers.open && !layers.contains(e.target)) layers.open = false;
  };
  document.addEventListener("pointerdown",dismissOutside);
  document.addEventListener("focusin",dismissOutside);
  window.addEventListener("blur",() => closeDriverMenu());
  window.addEventListener("resize",() => closeDriverMenu());
  document.addEventListener("keydown", event => {
    if (event.key !== "Escape" || event.target?.tagName === "SELECT") return;
    if (layers.open) {
      layers.open = false;
      $("bc-layer-label").focus();
      return;
    }
    if (driverMenu) return closeDriverMenu(true);
    if (!inspected) return;
    const button = $("rows").querySelector("tr.selected button");
    inspectDriver(null);
    button?.focus();
  });
}

__RADAR_JS__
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

function comparisonSectors(state, r, base = state.me ? state.rows[state.me.row] : null) {
  const count = state.session.sectors;
  const eligible = car => car && car.pos && !car.pit && !car.events?.retired && !car.finished;
  if (!state.live || !count || base === r || !eligible(base) || !eligible(r)) return null;
  // Match each pair independently. When only one driver has crossed, the
  // last shared split may be on the previous lap for either or both cars.
  const pairs = Array.from({length:count}, (_, i) => {
    for (const current of [true,false]) {
      const value = current ? r.current_sectors?.[i] : r.sectors?.length === count ? r.sectors[i] : null;
      if (!(value?.ms > 0)) continue;
      const ref = matchedSector(state,r,base,i,current);
      if (ref?.ms > 0) return {ref,value,delta:(value.ms-ref.ms)/1000};
    }
    return null;
  });
  return pairs.some(Boolean) ? pairs : null;
}

function driverDetails(state, r, side = null, refs = [], compact = false) {
  const race = state.session.mode === "race";
  const lap = r.lap > 0 ? lapLabel(r.lap) : "";
  const lead = driverReference(state, r);
  if (compact) {
    const facts = [lap,lead].filter(Boolean).map(s => "<span>"+esc(s)+"</span>").join("");
    return '<div class="detail-meta">' + facts + standingsSignals(state,r) + "</div>"
      + comparedReadings(state,side,r,[]);
  }
  const timed = state.live && !r.finished && !r.pit ? r.current_sectors?.length : 0;
  let delta = r.last_ms > 0 && r.best_ms > 0 ? (r.last_ms - r.best_ms) / 1000 : null;
  if (timed) {
    delta = r.best_lap_sectors_ms ? r.current_sectors.reduce(
      (ms, s, i) => ms + s.ms - r.best_lap_sectors_ms[i], 0) / 1000 : null;
  }
  const label = timed ? say("driver_split_delta", {n:timed}) : say("driver_delta");
  const items = [lap,lead,
    race && r.grid_pos > 0 && r.pos > 0 ? gridLabel(r) : ""];
  if (race && state.live && !r.finished && !r.pit && !r.events?.retired && r.pos > 0) {
    for (const offset of [-1, 1]) {
      const other = state.rows.find(row => row.pos === r.pos + offset);
      if (!other || other.pit || other.finished || other.events?.retired) continue;
      const trailing = offset < 0 ? r : other;
      const interval = gap(trailing.int_s, trailing.int_ms, 0);
      if (interval) items.push((offset < 0 ? say("me_ahead") : say("me_behind"))
          + " · P" + other.pos + " " + interval.slice(1) + " s");
    }
  }
  if (r.stops != null) items.push(say("driver_stops") + " " + r.stops);
  const meta = '<div class="detail-meta">' + items.filter(Boolean).map(s => `<span>${esc(s)}</span>`).join("")
    + "</div>";
  if (refs.length) {
    const best = delta == null ? "" : `<span>${esc(label)} <b class="${tone(delta,true,3)}">${signed(delta,3)} s</b></span>`;
    return meta + comparedReadings(state,side,r,refs) + (best ? `<div class="own-best">${best}</div>` : "");
  }
  return meta + '<div class="times">' + timingFact(say("h_last"), lapTime(r.last_ms), lapClass(r))
    + timingFact(say("me_pace"), lapTime(r.pace_3_ms))
    + timingFact(say("h_best"), lapTime(r.best_ms), bestClass(r))
    + timingFact(label, delta == null ? "" : signed(delta, 3) + " s",
        delta != null ? tone(delta, true, 3) : "") + "</div>"
    + sectorTable(state, r, []);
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
  if (view === "driver" || workspace?.dataset.fullscreen) return;
  if (view === "broadcast" && workspace.classList.contains("bc-controls")) return;
  if (!workspace || view === "overview" || view === "cards") syncComparison(state, picked);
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
    const cell = {
      pos: timingPlace(state,r) + arrow(r) + (race ? gridDelta(r) : ""),
      name: esc(r.name), lap: esc(r.lap ?? ""),
      gap: esc(r.pos === 1 ? "" : gap(r.gap_s, r.gap_ms, race ? r.laps_down : 0)),
      int: esc(r.pos === 1 ? "" : gap(r.int_s, r.int_ms, 0)),
      last: esc(lapTime(r.last_ms)), best: esc(lapTime(r.best_ms)),
      pit: esc(r.stops || ""),
    };
    const extra = {best:bestClass(r), last:lapClass(r), gap:gapClass(state,r,true), int:gapClass(state,r,false)};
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
      const sector = c === "sec" ? sectorOf(r, i) : null;
      const mark = c === "sec" ? markClass(sector,r,i) + sectorAge(r, i) : (extra[c] ? " " + extra[c] : "");
      const cls = c + mark + (narrow ? " hide-narrow" : "");
      if (td.className !== cls) td.className = cls;
      let shown = c === "sec" ? esc(sectorTime(sector)) : cell[c];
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
  if (offline) { resetWheels(); drawInputs(); drawRadar(); }
  // The flag of the track: chequered once the race is won, yellow while a
  // car is slow or stopped where it is a danger, clear otherwise.
  const flag = $("flag"), yellow = state.flags.yellow;
  updateHidden(flag,offline || !state.rows.length);
  const flagClass = state.flags.finish ? "flag finish" : yellow.length ? "flag yellow" : "flag green";
  if (flag.className !== flagClass) flag.className = flagClass;
  if (state.flags.finish) updateMarkup(flag,esc(say("flag_finish")));
  else if (yellow.length) {
    const drivers = state.rows.filter(row => row.yellow);
    const names = yellow.slice(0, 3).map((text,index) => {
      const driver = drivers[index];
      return driver?.name === text ? paintedName(driver) || esc(text) : esc(text);
    });
    updateMarkup(flag,'<span class="flag-label">' + esc(say("flag_yellow")) + '</span> <span class="yellow-drivers">'
      + names.join(", ") + (yellow.length > 3 ? "…" : "") + "</span>");
  } else updateMarkup(flag,esc(say("flag_green")));
  // How much of the race is done, by laps.
  const bar = $("progress");
  updateHidden(bar,!(race && s.laps_total && state.rows.length));
  const done = state.flags.finish ? 1 : Math.max(0, Math.min(1, (s.leader_lap - 1) / (s.laps_total || 1)));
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
  return say("me_gap_best", {gap: gap(null, r.gap_ms, 0) + " s"});
}

function fuelNote(margin) {
  // Keep the sign of a very small deficit that would otherwise round to zero.
  const amount = margin !== 0 && Math.abs(margin) < 0.1
    ? (margin < 0 ? "−" : "+") + Math.abs(margin).toFixed(2) : signed(margin);
  return say("me_fuel_margin", {margin: decimal(amount)});
}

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
    const sector = sectorOf(r, i);
    const time = sector ? (sector.ms / 1000).toFixed(3) : "—";
    return `<th scope="col"><span class="k">${esc(say("h_sector", {n: i + 1}))}</span>`
      + `<span class="v${markClass(sector,r,i)}${sectorAge(r, i)}">${esc(time)}</span></th>`;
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

function rivalPanel(state, r, me) {
  if (state.session.mode === "race") {
    return `<div class="rivals block"><h3>${esc(say("me_rivals"))}<span>${esc(say("me_trend"))}</span></h3>`
      + rival("me_ahead", me.ahead, true) + rival("me_behind", me.behind, false) + "</div>";
  }
  // The field is ordered by best lap here. A gap on the road would be misleading.
  const neighbour = (side, car) => {
    const name = car ? esc(car.pos) + " · " + (paintedName(car) || esc(car.name)) : "—";
    const diff = car?.best_ms > 0 && r.best_ms > 0 ? (r.best_ms - car.best_ms) / 1000 : null;
    const style = diff == null ? "" : tone(diff, true, 3);
    return `<div class="rival timed"><span>${esc(side)}</span><b>${name}</b>`
      + `<strong${bestClass(car) ? ' class="fastest"' : ""}>${esc(lapTime(car?.best_ms))}</strong>`
      + `<strong class="${style}">${diff == null ? "—" : esc(signed(diff, 3))}</strong></div>`;
  };
  return `<div class="rivals block"><h3>${esc(say("me_best_laps"))}<span>${esc(say("me_lap_gap"))}</span></h3>`
    + neighbour(say("me_ahead"), state.rows[me.row - 1])
    + neighbour(say("me_behind"), state.rows[me.row + 1]) + "</div>";
}

// Only times and gaps use green and red. A warmer tyre is not necessarily better.
function tone(value, lessIsGood, digits = 1) {
  const shown = Number(value.toFixed(digits));
  return shown === 0 ? "" : ((shown < 0) === lessIsGood ? "good" : "bad");
}

// The diagram is fixed. Keep the four readouts and the three lamps per corner
// across frames so a change of speed or position never rebuilds the chassis.
const WHEEL_CORNERS = "FL FR RL RR".split(" ");
// The same shapes as the signs of the grip layer (tyre_risk.py).
const TYRE_ICONS = {
  lock: '<path d="M3.5 -2A3.5 4.5 0 0 0 -3.5 -2M0 1.5V3"/>'
    + '<rect x="-5.5" y="-1.5" width="11" height="7.5" rx="1.5"/>',
  spin: '<path d="M5.6 -1.5A5.8 5.8 0 1 0 3.33 4.75M1 -2.5L6 -1 7 -6"/>',
  slide: '<path d="M-8 0H8M-4 -4L-8 0 -4 4M4 -4L8 0 4 4"/>'
};
const TYRE_EVENTS = Object.keys(TYRE_ICONS);
const THERMAL_MS = 2000;
let wheelViews = null, tyreOwner = null;

function chassis() {
  const axle = y => `<g transform="translate(0 ${y})" stroke="#86a4b9" stroke-width="1.7">
    <path d="M12 0H68M12 -3 32 -9 14 6 32 13M68 -3 48 -9 66 6 48 13"/>
    <path stroke="#b2c7d7" stroke-width="3" d="M10 0H28M52 0H70"/>
    <rect x="34" y="-4" width="12" height="8" rx="2" fill="#54768e"/>
    ${[2,64].map(x => `<g transform="translate(${x} 0)">
      <rect y="-16" rx="4" width="14" height="32" fill="#0b1219" stroke="#afc7d6"/>
      <path stroke="#4e677a" d="M4 -13V13M10 -13V13"/></g>`).join("")}</g>`;
  return `<svg aria-hidden="true" class="chassis" viewBox="0 0 80 150">
    <path fill="#94d6f7" d="M40 1 32 10 40 7 48 10Z"/>
    <g fill="#203545" stroke="#7191a9" stroke-width="1.6" stroke-linejoin="round">
      <path d="M31 24 40 18 49 24 55 60 55 96 49 123 31 123 25 96 25 60Z"/>
      <path d="M31 24 49 24 49 38 31 38Z M30 110 50 110 50 124 30 124Z" fill="#435e74"/>
      <path d="M31 37 25 59 25 96 31 110 49 110 55 96 55 59 49 37Z" fill="#162632"/>
      <path d="M31 37 49 53M49 37 31 53M31 94 49 110M49 94 31 110" fill="none" stroke="#54718a"/>
    </g>
    ${axle(31)}${axle(117)}
    <rect x="36" y="42" width="8" height="63" rx="3" fill="#334d60"/>
    <path fill="#3c596c" stroke="#7e9cad" stroke-width="1.7" d="M30 59H50V92H30Z M35 67H45M35 74H45M35 81H45"/>
  </svg>`;
}

const ENGINE_ICON = '<path d="M1 7V15M1 11H4M4 5H8L10 3H16L18 6H20V9L23 7V17L20 15V18H9L6 15H4Z"/>';
const WARNING_ICONS = {
  engine: ENGINE_ICON,
  engine_severe: ENGINE_ICON + '<path d="M13 7V11M13 14v.2" stroke-width="2.6"/>',
  oil_warn: '<path d="M2 5 7 8H12L20 5 14 15H6L2 10ZM9 8V4M6 4H12"/>'
    + '<path d="M21 11Q16 18 21 18Q26 18 21 11" fill="currentColor" stroke="none"/>',
  battery: '<path d="M2 5H22V17H2ZM6 3H9M15 3H18M5 11H9M15 11H19M17 9V13"/>',
  fuel_warn: '<path d="M3 18H15M5 18V2H13V18M5 9H13M13 11H16V15Q16 18 20 16V7L17 4M18 5V9H20"/>'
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
  const labels = {lock: say("me_lock"), spin: say("me_spin"), slide: say("me_slide")};
  const cell = corner => `<div class="corner" role="group" aria-label="${corner}">
    <div class="wheel-readings"><span class="wheel-id">${corner}</span>
      <span class="temperature" title="${esc(say("me_air"))}"><b class="air" id="air-${corner}">—</b><span
        class="thermal" id="thermal-${corner}"></span></span>
      <span id="heat-${corner}" title="${esc(say("me_heat"))}">—</span>
    </div>
    <div class="wheel-lights">${TYRE_EVENTS.map(kind =>
      `<span id="${kind}-${corner}" class="event ${kind}" role="img"
        title="${esc(labels[kind])}" aria-label="${esc(labels[kind])}" aria-hidden="true">
        <svg aria-hidden="true" viewBox="-12 -9 24 18">${TYRE_ICONS[kind]}</svg></span>`
    ).join("")}</div></div>`;
  $("wheels").innerHTML =
    `<h3>${esc(say("me_car"))} <span>${esc(say("me_tyre_units"))}</span></h3>`
    + `<div class="wheel-plan">${chassis()}<div id="dash-warnings" aria-live="polite"></div>`
    + WHEEL_CORNERS.map(cell).join("") + "</div>";
  return WHEEL_CORNERS.map(corner => ({
    corner, air: $("air-" + corner), arrow: $("thermal-" + corner), delta: $("heat-" + corner),
    lamps: TYRE_EVENTS.map(kind => ({kind, node: $(kind + "-" + corner), lit: false})),
    timer: null, reading: null, atLine: null
  }));
}

function clearArrow(view) {
  if (view.timer !== null) {
    clearTimeout(view.timer);
    view.timer = null;
    view.arrow.textContent = "";
  }
}

function updateLamps(view, active) {
  for (const lamp of view.lamps) {
    const lit = !!active && active.includes(lamp.kind);
    if (lamp.lit !== lit) {
      lamp.lit = lit;
      lamp.node.classList.toggle("active", lit);
      lamp.node.setAttribute("aria-hidden", String(!lit));
    }
  }
}

function resetWheels() {
  tyreOwner = null;
  drawWarnings(null);
  if (!wheelViews) return;
  for (const view of wheelViews) {
    clearArrow(view);
    updateLamps(view, null);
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
    updateLamps(view, state.live && Array.isArray(wheel?.active) ? wheel.active : null);
  }
}


function rival(key, car, closingIsGood) {
  const change = car ? car.trend_s : null;
  const name = car ? esc(car.pos) + " · " + (paintedName(car) || esc(car.name)) : "—";
  const interval = car ? gap(car.gap_s, car.gap_ms, 0) : "";
  const style = change == null ? "" : tone(change, closingIsGood);
  return `<div class="rival"><span>${esc(say(key))}</span><b>${name}</b>`
    + `<strong>${esc(interval ? interval + " s" : "—")}</strong>`
    + `<strong class="trend ${style}">${change == null ? "" : esc(signed(change))}</strong></div>`;
}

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
function fuelFinish(margin, burn) {
  if (!Number.isFinite(margin)) return "";
  const cls = margin < 0 ? "bad" : margin < 0.5 ? "low" : "good";
  const pct = burn > 0 ? " · " + percentage(decimal(signed(margin * burn, 2))) : "";
  return `<div class="fuel-margin ${cls}">${esc(fuelNote(margin) + pct)}</div>`;
}
function strategy(me, live) {
  const burn = me.fuel_burn_pct_per_lap, range = me.fuel_laps, margin = me.fuel_margin_laps;
  return `<div class="strategy block"><h3>${esc(say("me_strategy"))}</h3>`
    + '<div class="fuel">' + fuelMetric(say("me_fuel"), percent(me.fuel_pct, 1))
    + fuelMetric(say("me_burn"), percent(burn, 2)) + fuelMetric(say("me_range"), fuelLaps(range))
    + "</div>" + (live ? fuelFinish(margin, burn) : "") + "</div>";
}

function level(id, text, amount) {
  const value = $("val-"+id);
  if (value.textContent === text) return;
  value.textContent = text;
  $("input-"+id).classList.toggle("missing",text === "—");
  $("bar-"+id).style.transform = "scaleX("+amount+")";
}
function pedal(id, pct) {
  const n = Number.isFinite(pct) && pct >= 0 && pct <= 100 ? Math.round(pct) : null;
  level(id,n == null ? "—" : percentage(String(n), ""),(n ?? 0)/100);
}
// OutSim reports the road-wheel demand, positive left. CSS rotates clockwise.
// Use the measured angle directly without guessing a steering ratio.
function drawInputs(me = {}) {
  pedal("throttle",me.throttle_pct);
  pedal("brake",me.brake_pct);
  pedal("clutch",me.clutch_pct);
  const valid = Number.isFinite(me.steer_deg);
  const deg = valid ? Math.round(me.steer_deg*10)/10 : 0;
  const label = decimal(Math.abs(deg).toFixed(1))+"°";
  const text = !valid ? "—" : deg > 0 ? "← "+label : deg < 0 ? label+" →" : label;
  if ($("val-steer").textContent === text) return;
  $("val-steer").textContent = text;
  $("input-steer").classList.toggle("missing",!valid);
  $("steer-wheel").style.transform = "rotate("+(-deg)+"deg)";
}

function drawDriver(state) {
  const me = state.me, r = me ? state.rows[me.row] : null;
  drawRadar(r && state.live && workspace?.dataset.view === "driver" ? me.radar : null);
  updateHidden($("driver"),!r);
  updateHidden($("view-car"),!r);
  updateDisabled($("view-car"),!r);
  document.querySelector("main").classList.toggle("no-driver", !r);
  if (!r) {
    updateHidden($("driver-inputs"),true);
    drawInputs();
    updateMarkup($("driver-brief"), "");
    updateMarkup($("driver-times"), "");
    updateMarkup($("driver-extras"), "");
    resetWheels();
    return;
  }
  const speed = me.speed_kmh == null ? "—" : Math.round(me.speed_kmh);
  if (workspace?.dataset.view === "overview") {
    const brief = `<div class="me-top"><div class="me-pos">P${esc(r.pos ?? "—")}</div>`
      + '<div class="me-who">' + driverHeading(r)
      + penaltyBadge(r) + "</div>"
      + `<div class="speed">${esc(speed)} <small>km/h</small></div>`
      + `<div class="me-context" title="${esc(say("me_fuel"))}">`
      + '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M3 21h12m-10 0V5q0-2 2-2h5q2 0 2 2v16M5 10h9m0 3h2q2 0 2 2v2a1.5 1.5 0 0 0 3 0V8l-4-4m2 2v3h2"/></svg>'
      + `<span>${esc(say("me_fuel"))} ${esc(percent(me.fuel_pct,1))}</span></div></div>`;
    updateMarkup($("driver-brief"),brief);
    return;
  }
  if (workspace && workspace.dataset.view !== "driver") return;
  updateHidden($("driver-inputs"),false);
  drawInputs(state.live ? me : undefined);
  const lap = r.lap > 0 ? lapLabel(r.lap) : "";
  const reference = driverReference(state, r);
  const context = (lap ? `<span>${esc(lap)}</span>` : "")
    + (reference ? `<span class="reference">${esc(reference)}</span>` : "");
  const delta = me.delta_ms == null ? null : me.delta_ms / 1000;
  const line = me.timing_sector == null ? "" : (me.timing_sector ? say("h_sector", {n:me.timing_sector}) : say("finish"));
  const atLine = line ? " · " + esc(line) : "";
  const speedChange = me.speed_kmh == null || me.speed_delta_kmh == null ? "" : signed(me.speed_delta_kmh);
  const speedNote = speedChange && say("me_speed_delta",
    {change: decimal(speedChange)});
  drawWheels(state, me, r);
  const fuel = strategy(me, state.live);
  const readout = `<div class="speed" title="${esc(say("me_speed"))}">${esc(speed)} <small>km/h</small>`
      + (speedNote ? `<div class="speed-delta">${esc(speedNote)}${atLine}</div>` : "") + "</div>";
  const title =
    `<div class="me-top"><div class="me-pos">P${esc(r.pos ?? "—")}${arrow(r)}</div>`
    + '<div class="me-who">' + driverHeading(r)
    + standingsSignals(state,r)
    + (context ? '<div class="me-context">' + context + '</div>' : "") + "</div>"
    + readout + `<div class="gear" title="${esc(say("me_gear"))}">${esc(me.gear ?? "—")}</div></div>`;
  updateMarkup($("driver-times"), title
    + `<div class="performance block"><h3>${esc(say("me_performance"))}`
    + (delta == null ? "" : `<span class="live-delta">${esc(say("me_delta_sub"))}${atLine} `
      + `<strong class="${tone(delta, true, 3)}">${esc(signed(delta, 3, "+"))} s</strong></span>`)
    + '</h3><div class="times">' + timingFact(say("me_delta"), lapClock(me.lap_ms))
    + timingFact(say("h_last"), lapTime(r.last_ms), lapClass(r))
    + timingFact(say("me_pace"), lapTime(me.pace_3_ms))
    + timingFact(say("h_best"), lapTime(r.best_ms), bestClass(r)) + "</div>"
    + sectorTable(state, r) + "</div>");
  const receipt = state.live ? lastStop(me.last_stop) : "";
  updateMarkup($("driver-extras"), fuel + receipt + rivalPanel(state, r, me));
}

function drawLegend(state) {
  const legend = $("legend");
  const race = state.session.mode === "race";
  const own = state.me && state.rows?.[state.me.row]?.plid;
  const pair = comparisonSides.filter(side => slots[side] && slots[side].id !== own).join("");
  const kind = (state.me ? "driver" : "field") + (race ? "-race" : "-timed") + pair;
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
  if (!Number.isInteger(c.pos) || c.pos < 1 || c.pos > 3) return 0;
  // A race podium shows on every map, also on the driver's own car.
  if (state.session.mode === "race") return c.pos;
  // Outside a race the order is a ranking of best laps, for spectators only.
  return !state.me && c.best_ms > 0 ? c.pos : 0;
}

// InSim gives the direction of the nose, anticlockwise from north.
// Only the car rotates. Its pit marker stays upright.
function drawCar(g, {c, x, y, r, selected, side, podium, lapped}) {
  g.save();
  g.translate(x, y);
  if (selected) {
    g.beginPath();
    g.arc(0, 0, r + 3.5, 0, 2 * Math.PI);
    g.strokeStyle = "#0b1118"; g.lineWidth = 4; g.stroke();
    g.strokeStyle = "#fff"; g.lineWidth = 2; g.stroke();
  }
  g.lineJoin = "round";
  g.beginPath();
  if (Number.isFinite(c.heading_rad)) {
    g.rotate(-c.heading_rad);
    g.moveTo(0, -r);
    g.lineTo(.72 * r, .8 * r);
    g.lineTo(0, .48 * r);
    g.lineTo(-.72 * r, .8 * r);
    g.closePath();
  } else {
    // Older snapshots and delayed cars have no reliable heading.
    g.rect(-4, -4, 8, 8);
  }
  const role = side || (podium ? PODIUM[podium] : c.me ? "own" : c.arrow);
  const colour = MAP_COLORS[role] ?? MAP_COLORS.unknown;
  g.strokeStyle = "#0b1118"; g.lineWidth = lapped ? 4 : 3; g.stroke();
  // Keep the arrow colour on the rim, with a dark centre even in traffic.
  g.fillStyle = lapped ? "#0b1118" : colour;
  g.fill();
  if (lapped) {
    g.strokeStyle = colour; g.lineWidth = 1.7; g.stroke();
  }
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
let mapView = null, mapZoomButtons = null, mapViewPending = false;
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

function changeMapView(factor, point, from = point) {
  const v = mapView;
  if (!v || !Number.isFinite(factor)) return;
  if (!factor) {
    v.zoom = 1;
    v.x = v.y = 0;
  } else {
    const zoom = Math.max(v.min,Math.min(v.max,v.zoom * factor));
    if (point) {
      // The old world point under the cursor (or pinch midpoint) must
      // project to the new cursor position, including consecutive gestures
      // that arrive before the next animation frame.
      const box = $("track-map").getBoundingClientRect();
      const mx = box.left + box.width/2, my = box.top + box.height/2;
      v.x += ((from.clientX-mx)/v.zoom - (point.clientX-mx)/zoom)/v.scale;
      v.y -= ((from.clientY-my)/v.zoom - (point.clientY-my)/zoom)/v.scale;
    }
    v.zoom = zoom;
  }
  // Share the animation clock with interpolated positions. An idle map
  // needs just one frame, even when a trackpad emits dozens of events.
  if (!mapSample) drawMap(currentState());
  else {
    mapViewPending = true;
    if (mapFrame === null) mapFrame = requestAnimationFrame(animateMap);
  }
}

function updateMapCursor(canvas, box) {
  const cursor = mapView?.dragging ? "grabbing" : mapHover && mapCarAt(mapHover, box) ? "pointer" :
    mapView && (mapView.target || mapView.zoom > 1) ? "grab" : "";
  if (canvas.style.cursor !== cursor) canvas.style.cursor = cursor;
}

function setupMapSelection(canvas) {
  let press = null, drag = null, pinch = null, blankClick = false;
  function endDrag() {
    if (drag?.view.dragging) {
      drag.view.dragging = false;
      updateMapCursor(canvas,canvas.getBoundingClientRect());
    }
    drag = null;
  }
  canvas.addEventListener("wheel", e => {
    if (!mapView || !e.deltaY || e.ctrlKey || e.metaKey) return;
    e.preventDefault();
    const pixels = e.deltaY * (e.deltaMode === 1 ? 16 : e.deltaMode === 2 ? 300 : 1);
    changeMapView(Math.exp(-Math.max(-300,Math.min(300,pixels)) / 300),e);
  },{passive:false});
  const fingers = ([a,b]) => ({
    clientX:(a.clientX+b.clientX)/2,clientY:(a.clientY+b.clientY)/2,
    distance:Math.hypot(a.clientX-b.clientX,a.clientY-b.clientY)
  });
  canvas.addEventListener("touchstart", e => {
    pinch = null;
    if (e.touches.length < 2) return;
    press = null;
    if (mapView && e.targetTouches.length === 2 && !(globalThis.visualViewport?.scale > 1))
      pinch = fingers(e.targetTouches);
  },{passive:true});
  canvas.addEventListener("touchmove", e => {
    if (!pinch || e.targetTouches.length !== 2) return;
    if (e.cancelable) e.preventDefault();
    const next = fingers(e.targetTouches);
    if (pinch.distance && next.distance) changeMapView(next.distance/pinch.distance,next,pinch);
    pinch = next;
  },{passive:false});
  for (const type of ["touchend","touchcancel"])
    canvas.addEventListener(type, () => { pinch = null; },{passive:true});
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
  canvas.addEventListener("contextmenu", e => {
    const target = press;
    press = null;
    if (target?.ref && Math.hypot(e.clientX - target.x, e.clientY - target.y) <= 10)
      openDriverMenu(e,target.ref,canvas);
  });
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
    if (car && hasPosition(car)) inspectDriver(target.ref.id);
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
  $("full-map").textContent = say("map_full");
  $("full-map").title = say("map_full");
  $("full-map").addEventListener("click", () => {
    replaySelection?.picks.delete("followed");
    followed = null;
    refreshMap(currentState());
  });
}

function syncFollow(state) {
  if (!mapSelect) return;
  if (!followable(state, matchDriverRef(state, followed))) followed = null;
  if (!mapHidden()) {
    const available = state.rows.filter(r => followable(state,r));
    syncSelector(state,mapSelect,followed,null,say("map_full"),available);
    updateDisabled(mapSelect,!available.length);
    updateHidden($("full-map"),!followed);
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

// Only the map runs between snapshots. Its temporary rows must never
// change the timing data, the inspected driver or the next real sample.
let mapSample = null, mapFrame = null, nextMapAt = 0;

function mapTransition(previous, state, duration = POLL_MS, pending = null) {
  if (!previous || previous.session.track !== state.session.track ||
      previous.session.epoch !== state.session.epoch ||
      previous.session.mode !== state.session.mode ||
      state.session.paused || previous.session.paused ||
      (Number.isFinite(state.session.replay_ms) && Number.isFinite(previous.session.replay_ms)
       && state.session.replay_ms < previous.session.replay_ms)) return null;
  const known = new Map(previous.rows.map(r => [driverKey(r), r]));
  const targets = new Map(pending?.moves.map(m => [driverKey(m.car),m]));
  const moves = [];
  const rows = state.rows.map(r => {
    const id = driverKey(r), p = id && known.get(id);
    // A garage jump, replacement car or lost position is a cut.
    // Even at 360 km/h, one normal update covers only ten metres.
    const entry = entryKey(r);
    if (!p || entry !== entryKey(p) || (!entry && esc(p.name) !== esc(r.name))
        || p.pit !== r.pit || p.stops !== r.stops || r.lap < p.lap ||
        ![p.x,p.y,p.heading_rad,r.x,r.y,r.heading_rad].every(Number.isFinite)) return r;
    const dx = r.x - p.x, dy = r.y - p.y, turn = r.heading_rad - p.heading_rad;
    const prior = targets.get(id), from = prior?.target || p;
    if ((!dx && !dy && !turn) || Math.hypot(r.x-from.x,r.y-from.y) > 30) return r;
    // Let a repeated position finish the existing motion on schedule.
    // Never extend a stopped car's movement by another polling interval.
    const repeated = prior && from.x===r.x && from.y===r.y && from.heading_rad===r.heading_rad;
    const span = repeated ? prior.remaining : duration;
    if (!(span > 0)) return r;
    const car = {...r};
    moves.push({car, p, dx, dy, angle:Math.atan2(Math.sin(turn), Math.cos(turn)),
      target:r,span,remaining:span});
    return car;
  });
  return moves.length ? {view:{...state,rows}, moves} : null;
}

function mapAt(now) {
  const {state, time, motion} = mapSample;
  if (!motion) return state;
  const elapsed = Math.max(0,now - time);
  let running = false;
  for (const move of motion.moves) {
    const {car, p, dx, dy, angle, span} = move;
    move.remaining = Math.max(0,span-elapsed);
    if (!move.remaining) {
      Object.assign(car,move.target);
      continue;
    }
    running = true;
    const phase = elapsed/span;
    car.x = p.x + phase * dx;
    car.y = p.y + phase * dy;
    car.heading_rad = p.heading_rad + phase * angle;
  }
  if (running) return motion.view;
  mapSample.motion = null;
  return state;
}

function stopMapMotion() {
  if (mapFrame !== null) cancelAnimationFrame(mapFrame);
  mapFrame = mapSample = null;
  mapViewPending = false;
}

function animateMap(now) {
  mapFrame = null;
  // Carry fractional frame time across display refreshes. Skip missed
  // frames instead of trying to catch up when a tab becomes visible.
  if (now + 0.5 >= nextMapAt) {
    drawMap(mapAt(now));
    if (now - nextMapAt >= MAP_FRAME_MS) nextMapAt = now;
    nextMapAt += MAP_FRAME_MS;
  }
  if (mapSample.motion || mapViewPending) mapFrame = requestAnimationFrame(animateMap);
}

function refreshMap(state) {
  syncFollow(state);
  if (mapHidden()) { stopMapMotion(); return; }
  const now = performance.now();
  if (mapSample?.state === state) {
    drawMap(mapAt(now));  // selection, resize or arriving track outline
    return;
  }
  // Bridge one late or duplicated snapshot, using only confirmed positions.
  // Longer gaps start from the new reading, as do jumps and session changes.
  const previous = state.live && mapSample && now - mapSample.time < 3 * POLL_MS
    ? mapAt(now) : null;
  const motion = mapTransition(previous, state, MAP_BLEND_MS, mapSample?.motion);
  if (!motion) {
    stopMapMotion();
    drawMap(state);
    nextMapAt = now + MAP_FRAME_MS;
  } else if (mapFrame === null) {
    mapFrame = requestAnimationFrame(animateMap);
  }
  if (state.live) mapSample = {state, time:now, motion};
}

// Keep one decoded Studio picture, reusing it for other layouts in this
// environment. A late response must never repaint a revoked session.
let circuitImage = null, syncCircuitImage = null;
function setupCircuitImage() {
  const button = $("map-photo");
  button.title = say("map_photo");
  button.setAttribute("aria-label",button.title);
  let enabled = true, pending = null, loaded = null, retry = false;
  async function sync(redraw=false) {
    pending?.abort();
    pending = null;
    retry = false;
    circuitImage = null;
    const meta = track?.image;
    button.hidden = !meta;
    button.setAttribute("aria-pressed",String(enabled && !!meta));
    button.setAttribute("aria-busy","false");
    button.title = enabled ? say("map_photo_hide") : say("map_photo");
    if (!trackName || (meta && meta.environment !== loaded?.environment)) loaded = null;
    if (!meta) return;
    if (enabled && !loaded) {
      const request = pending = new AbortController();
      const timer = setTimeout(()=>request.abort(),15000);
      button.setAttribute("aria-busy","true");
      try {
        const reply = await fetch("circuit.webp",{cache:"no-store",mode:"same-origin",
          credentials:"same-origin",redirect:"error",signal:request.signal});
        if (globalThis.LFS_REMOTE && reply.status === 403) endRemote();
        if (!reply.ok || reply.headers.get("X-LFS-Environment") !== meta.environment)
          throw Error("Circuit image unavailable");
        const image = new Image(), url = URL.createObjectURL(await reply.blob());
        try { image.src = url; await image.decode(); }
        finally { URL.revokeObjectURL(url); }
        if (request !== pending || track?.image !== meta || remoteEnded) return;
        loaded = {environment:meta.environment,image};
        redraw = true;
      } catch {
        if (request !== pending || remoteEnded) return;
        retry = true;
        button.setAttribute("aria-pressed","false");
        button.title = say("map_photo_retry");
      } finally {
        clearTimeout(timer);
        if (request === pending) { pending = null; button.setAttribute("aria-busy","false"); }
      }
    }
    circuitImage = enabled && loaded ? loaded.image : null;
    if (redraw && last && !remoteEnded) refreshMap(currentState());
  }
  button.onclick = () => { enabled = retry || !enabled; void sync(true); };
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
  const profile = {road,sections,start,pits};
  roadProfiles.set(outline,profile);
  return profile;
}

function paintRoad(g,profile,X,Y,k) {
  g.save();
  g.translate(X(0),Y(0));
  g.scale(k,-k);
  if (profile.pits) {
    g.strokeStyle = MAP_STYLE.pitLane;
    g.lineWidth = MAP_STYLE.pitWidth;
    g.stroke(profile.pits);
    g.strokeStyle = MAP_STYLE.pitGuide;
    g.lineWidth = 2/k;
    g.stroke(profile.pits);
  }
  g.fillStyle = MAP_STYLE.tarmac;
  // Match the native maps. At a bridge the two road strips overlap.
  g.fill(profile.road,"nonzero");
  g.strokeStyle = MAP_STYLE.edge;
  g.lineWidth = 1/k;
  g.stroke(profile.road);
  g.restore();
}

function paintMapBase(g,profile,X,Y,k,box,closeUp=false) {
  g.lineJoin = "round"; g.lineCap = "round";
  if (profile) {
    paintCircuitImage(g,track,X,Y,k,box,closeUp);
    paintRoad(g,profile,X,Y,k);
    if (profile.start) {
      const {mx,my,nx,ny,width} = profile.start;
      return drawDirection(g,X(mx),Y(my),nx,ny,gateReach(width,k,track.width*k),box);
    }
    return;
  }
  const road = Math.max(8, track.width * k);
  g.beginPath();
  track.xy.forEach(([x, y], i) => (i ? g.lineTo(X(x), Y(y)) : g.moveTo(X(x), Y(y))));
  if (track.closed) g.closePath();
  g.strokeStyle = MAP_STYLE.edge; g.lineWidth = road + 2; g.stroke();
  g.strokeStyle = MAP_STYLE.background; g.lineWidth = road; g.stroke();
  g.strokeStyle = MAP_STYLE.tarmac; g.stroke();
  const finish = track.closed ? 0 : track.finish_index;
  if (!Number.isInteger(finish) || !track.xy[finish]) return;
  const [fx,fy] = track.xy[finish];
  const [tx,ty] = track.xy[finish+1] ?? [2*fx-track.xy[finish-1][0],2*fy-track.xy[finish-1][1]];
  const angle = Math.atan2(ty-fy,tx-fx);
  const reach = gateReach(0,k,road);
  const dx = Math.sin(angle)*reach, dy = Math.cos(angle)*reach;
  g.beginPath(); g.moveTo(X(fx)-dx,Y(fy)-dy); g.lineTo(X(fx)+dx,Y(fy)+dy);
  g.strokeStyle = MAP_STYLE.finish; g.lineWidth = 3; g.stroke();
  return drawDirection(g,X(fx),Y(fy),Math.sin(angle),-Math.cos(angle),reach,box);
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
  mapBase = {surface,track,direction,image:circuitImage,ratio,w:box.width,h:box.height,k,cx,cy};
  return surface;
}

function drawMap(state) {
  mapViewPending = false;
  const cars = state.rows.filter(hasPosition);
  const centre = followed && cars.find(c => driverKey(c) === followed.id);
  let b = track && track.bounds;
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
    for (const c of cars) if (c.pit) {
      b = [Math.min(b[0], c.x), Math.min(b[1], c.y), Math.max(b[2], c.x), Math.max(b[3], c.y)];
    }
    v.bounds = b;
  }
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
  syncMapZoom();
  const cx = (centre ? centre.x : (b[0]+b[2])/2) + v.x;
  const cy = (centre ? centre.y : (b[1]+b[3])/2) + v.y;
  const X = x => box.width / 2 + (x - cx) * k, Y = y => box.height / 2 + (cy - y) * k;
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
  }
  // Match by driver ID even between samples, when the map draws temporary rows.
  const priority = ({c, selected, side, podium}) => c === centre ? 8 : selected ? 7 :
    c.me ? 6 : side ? 5 : podium ? 5 - podium : c.pit ? 1 : 0;
  const radius = Math.max(6, Math.min(8, Math.max(w, h) * fit / 42));
  // Use the standings' distance to the leader, independent of the map camera.
  const race = state.session.mode === "race";
  const marks = cars.map(c => ({c, x:X(c.x), y:Y(c.y), r:radius,
    side:c.me ? null : sideOf(driverKey(c)),
    lapped:race && c.pos !== 1 && c.laps_down >= 1,
    podium:podiumPlace(state,c), selected:driverKey(c) === inspected?.id}))
    .filter(({x,y}) => (!centre && v.zoom === 1) || (x >= 0 && x <= box.width && y >= 0 && y <= box.height))
    .sort((a, d) => priority(d) - priority(a));
  const labels = mapLabels(marks, box.width, box.height, direction);
  if (profile || (track && state.session.split_lines?.length)) {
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
  mapHits = {marks, session:state.session, width:box.width, height:box.height};
  if (mapHover) updateMapCursor(canvas, box);
}

// Remove a local operator link before issuing requests. Internet invitations
// rely solely on Studio's approval of this browser, never a URL credential.
function operatorKey(prefix) {
  const here = globalThis.location;
  if (!here?.hash?.startsWith(prefix)) return null;
  const secret = here.hash.slice(prefix.length);
  try { history.replaceState(null, "", here.href.split("#")[0]); }
  catch { return null; }
  return !globalThis.LFS_REMOTE && /^https?:$/.test(here.protocol)
    && /^[A-Za-z0-9_-]{32,}$/.test(secret) ? secret : null;
}
let pitGrant = "";
const pitTimingAccess = (() => {
  const secret = operatorKey("#pits=");
  return (path,request)=>{
    if (!secret || globalThis.LFS_REMOTE || path !== "state.json") return false;
    request.headers = {Authorization:"Bearer "+secret};
    return true;
  };
})();
function disablePits() {
  pitGrant = "";
  syncPits(null);
}
let remoteCameraGrant = false;
function cameraAccess() {
  const remote = globalThis.LFS_REMOTE;
  if (remote && remote.engineer !== false) return null;
  let secret = null, controller = null, enabled = !remote, generation = 0;
  if (!remote) {
    secret = operatorKey("#camera=");
    if (!secret) return null;
  }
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
      if ([401,403,404].includes(response.status)) { revoke(); return null; }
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
    controls?.close();
  }
  function suspend() {
    // Keep the permission, but invalidate any click queued behind a poll
    // that no longer confirms the camera or the replay timeline.
    generation++;
    controller?.abort();
    controls?.disable();
    broadcast?.access(null,null);
  }
  let controls = null, nextPoll = 0, changedUntil = 0, posting = false, reading = null;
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
            || ![0,1,2,3,255].includes(cut.view)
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
      controls ??= cameraControls(send);
      controls.render(data, Date.now() < changedUntil);
      broadcast?.access(data,send);
    } catch { if (ticket === generation) suspend(); }
    finally { reading = null; }
  }
  return function syncCamera(state) {
    if (state?.me || state?.session?.driver_away || state?.session?.waiting_driver) return revoke();
    if (remote) {
      if (!remoteCameraGrant || !state) return revoke();
      enabled = true;
    } else if (!secret) return;
    if (!state) return suspend();
    if (reading || posting || Date.now() < nextPoll) return;
    nextPoll = Date.now()+300;
    reading = readCamera();
  };
}
const syncCamera = cameraAccess();

function cameraControls(send) {
  const tab = $("view-lfs"), panel = $("camera-panel"), select = $("camera-driver");
  const auto = $("camera-auto"), status = $("camera-status");
  const jumps = [
    {button:$("camera-leader"), label:say("me_leader"), field:"leader"},
    {button:$("camera-ahead"), label:say("cam_ahead"), field:"ahead", arrow:"↑"},
    {button:$("camera-behind"), label:say("cam_behind"), field:"behind", arrow:"↓"}
  ];
  const actions = new WeakMap();
  let roster = null, held = null;
  $("camera-tab").textContent = $("camera-title").textContent = say("cam_title");
  $("camera-hint").textContent = say("cam_hint");
  auto.hidden = !!globalThis.LFS_REMOTE;
  auto.textContent = say("cam_auto");
  select.setAttribute("aria-label", say("cam_driver"));
  const views = [
    [2,say("cam_tv")], [3,say("cam_cockpit")], [0,say("cam_chase")], [1,say("cam_aerial")]
  ].map(([view,label]) => {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = label;
    $("camera-views").appendChild(button);
    return {view,button};
  });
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
  // The floating panel moves by its heading and comes back where it was left.
  let grip = null;
  function place(x, y) {
    const style = panel.style;
    style.left = Math.max(0,Math.min(innerWidth - (panel.offsetWidth || 0),x)) + "px";
    style.top = Math.max(0,Math.min(innerHeight - 48,y)) + "px";
    style.right = "auto";
  }
  function float(open) {
    if (!workspace) return;
    if (open) {
      workspace.dataset.director = "open";
      let spot = null;
      try { spot = JSON.parse(localStorage.getItem("observer-director")); } catch { /* private mode */ }
      if (Array.isArray(spot) && spot.every(Number.isFinite)) place(...spot);
    } else delete workspace.dataset.director;
    pressed(tab,!!open);
  }
  tab.onclick = () => float(!workspace?.dataset.director);
  // Standings and Auto can change between pressing a control and releasing it.
  function remember(e) {
    const button = e.target.closest("button");
    held = {button,body:actions.get(button)};
    if (button || !workspace?.dataset.director || !e.target.closest("h2")) return;
    const box = panel.getBoundingClientRect();
    grip = {id:e.pointerId,x:e.clientX - box.left,y:e.clientY - box.top};
    panel.setPointerCapture?.(e.pointerId);
  }
  panel.addEventListener("pointerdown",remember);
  panel.addEventListener("pointermove",e => {
    if (grip?.id === e.pointerId) place(e.clientX - grip.x,e.clientY - grip.y);
  });
  panel.addEventListener("pointerup",e => {
    if (grip?.id !== e.pointerId) return;
    grip = null;
    const spot = [parseFloat(panel.style.left),parseFloat(panel.style.top)];
    try { localStorage.setItem("observer-director",JSON.stringify(spot)); } catch { /* private mode */ }
  });
  panel.addEventListener("pointercancel",() => { held = grip = null; });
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
  select.addEventListener("change", () => {
    if (!roster || select.disabled) return;
    const chosen = selectedCar(roster,select);
    if (!chosen) return;
    const token = roster.session.epoch, plid = chosen.plid, ref = driverRef(roster,chosen);
    void send(JSON.stringify({token,plid,view:255}),
      () => !!roster && !select.disabled && !!matchDriverRef(roster,ref,true));
  });
  function disable() {
    roster = held = null;
    select.disabled = true;
    for (const button of panel.querySelectorAll("button")) bind(button,null);
    syncHud(null);
    renderAlerts([],null,null);
    $("camera-kmh").textContent = "—";
    status.textContent = say("cam_unavailable");
  }
  function close() {
    disable();
    tab.hidden = tab.disabled = panel.hidden = true;
    float(false);
  }
  function render({director:d,rows}, changed) {
    tab.hidden = tab.disabled = panel.hidden = false;
    const token = d.token, active = d.allowed && Number.isInteger(token);
    const target = rows.find(row => row.plid === d.target);
    roster = {session:{epoch:token}, rows};
    syncSelector(roster,select,target && {id:d.target},null,say("cam_driver"));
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
    for (const {button,view} of views) {
      bind(button, active && target && {token,plid:d.target,view});
      pressed(button, d.view === view);
    }
    const items = active && Array.isArray(d.suggestions) ? d.suggestions : [];
    renderAlerts(items,token,target);
    const feedback = typeof d.feedback === "string" ? d.feedback.trim() : "";
    let message = feedback;
    if (active && changed) message = say("cam_changed");
    else if (!message && !active) message = last?.session?.paused ? say("paused") : say("cam_unavailable");
    else if (!message && !items.length) message = say("cam_empty");
    if (status.textContent !== message) status.textContent = message;
  }
  return {render,disable,close};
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
  stopMapMotion();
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
  drawRadar();
  $("wheels").innerHTML = "";
  drawInputs();
  for (const id of ["driver-brief","driver-times","driver-extras","fast","session-log"])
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
  stopMapMotion();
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
  track = mapBase = mapHits = mapHover = mapView = null;
  syncMapZoom();
  retryTrackAt = 0;
  void syncCircuitImage?.();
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
  if (!outline || (outline.xy && outline.track !== name)) {
    retryTrackAt = Date.now() + 1000;
    return;
  }
  if (!outline.xy) {
    retryTrackAt = Infinity;  // A successful empty response means no bundled layout.
    return;
  }
  track = outline;
  void syncCircuitImage?.();
  refreshMap(currentState());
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
  if (key === shownAppearance) return;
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
    broadcast?.sample(state);
    syncCamera?.(state);
    syncPits(state);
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
    stopMapMotion();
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
  drawHeader(state, lost);
  if (workspace?.dataset.view === "driver" && !(state.me && state.rows[state.me.row])) {
    workspace.dataset.view = "overview";
    for (const tab of $("views").querySelectorAll("button"))
      pressed(tab,tab.dataset.view === "overview");
  }
  drawBoard(state); drawDriver(state); refreshMap(state);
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
// Local feedback only. Decode once on a user gesture and play directly to
// this browser's speakers, independently of the broadcast media tracks.
function setupButtonClicks() {
  const Context = window.AudioContext || window.webkitAudioContext;
  const toggle = $("observer-clicks"), sample = "__CLICK_SAMPLE__";
  if (!Context || !sample || !toggle) return;
  const key = "lfs-re.observer.clicks";
  let enabled = false, audio, clip, sequence = 0;
  try { enabled = localStorage.getItem(key) === "1"; } catch {}
  toggle.title = say("observer_clicks");
  toggle.setAttribute("aria-label", toggle.title);
  pressed(toggle,enabled);
  toggle.hidden = false;
  // Capture before the action can disable or remove its own button. A
  // single trusted click covers mouse, touch and keyboard activation.
  document.addEventListener("click", async event => {
    if (!event.isTrusted || event.button !== 0) return;
    const button = event.target.closest?.("button:enabled");
    if (!button || button.getAttribute("aria-disabled") === "true") return;
    const request = ++sequence;
    if (button === toggle) {
      enabled = !enabled;
      pressed(toggle,enabled);
      try { localStorage.setItem(key, enabled ? "1" : "0"); } catch {}
      if (!enabled && audio) {
        const previous = audio;
        audio = null;
        try { await previous.close(); } catch {}
        return;
      }
    }
    if (!enabled) return;
    try {
      audio ??= new Context();
      clip ??= audio.decodeAudioData(Uint8Array.from(atob(sample), c => c.charCodeAt(0)).buffer);
      const [buffer] = await Promise.all([clip, audio.state === "running" || audio.resume()]);
      if (request !== sequence || audio.state !== "running") return;
      const source = audio.createBufferSource();
      source.buffer = buffer;
      source.connect(audio.destination);
      source.start(0);
    } catch { /* A blocked sound must never block the control. */ }
  }, true);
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
  $("h-radar").textContent = say("me_radar");
  $("label-throttle").textContent = say("me_throttle");
  $("label-brake").textContent = say("me_brake");
  $("label-clutch").textContent = say("me_clutch");
  $("label-steer").textContent = say("me_steer");
  $("input-steer").title = say("me_steer_hint");
  $("map-message").textContent = say("map_pending");
  setupInspection();
  setupFollow();
  setupMapZoom();
  syncCircuitImage = setupCircuitImage();
  setupHighlights();
  setupWorkspace();
  setupRemoteLeave();
  setupButtonClicks();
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
    .replace("__SLOT_CHOICES__", _CHOICES)
    .replace("__CLICK_SAMPLE__", _click_sample())
    .replace("__SLOT_CARDS__", _CARDS)
    .replace("__SLOT_ACTIONS__", _ACTIONS)
    .replace("__MAP_STYLE__", json.dumps(MAP_STYLE))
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
    .replace("__RADAR_STYLE__", RADAR_STYLE)
    .replace("__RADAR_PANEL__", RADAR_PANEL)
    .replace("__RADAR_JS__", RADAR_JS)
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
