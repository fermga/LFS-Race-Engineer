"""The page of the observer: one HTML document, served as it is.

Kept as a string in a module, not as a data file, so that it is in every
install and in the Windows build without a packaging rule of its own. It
uses the local Oxanium font served alongside the page. Every text
that comes from the game (the names of the drivers) is escaped before it
is put into the document. It asks the server that sent it for three
things and draws them: ``strings.json`` once, when it opens; ``state.json``
four times a second; ``track.json`` whenever the track is another one. All
its texts come from ``strings.json``, in the language of the application.

What it shows: the flag of the track (clear, yellow, chequered), the
classification with who has just gained or lost a place and the sectors
of each car's last lap, the observed driver (gear, speed, revs and
pedals, the cars in front and behind and whether they come closer, the
lap in progress, the sectors of the last one, the fuel) and the map with
every car on it. A car that is being shown the blue flag, or that a
yellow flag is out for, carries that flag on the map.

On a wide screen the classification is beside the driver and the map; on
a narrow one (a phone) the three are one column. The sectors are in the
table only where it has the room: those of the observed driver are
always in its panel.
"""

from __future__ import annotations

PAGE = r"""<!doctype html>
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
  :root {
    color-scheme: dark;
    --bg: #101418; --panel: #161b21; --tile: #1c232c; --line: #2a3541;
    --text: #e7edf4; --dim: #acb9c9; --me: #82d8ff; --accent: #52baff;
    --good: #78e68c; --bad: #ff7878; --blue: #4078eb; --yellow: #ffdc3c; --purple: #d3a6ff;
    --font: "Segoe UI", system-ui, sans-serif;
    --figures: Oxanium, var(--font);
  }
  * { box-sizing: border-box; }
  [hidden] { display: none !important; }
  html, body { margin: 0; height: 100%; background: var(--bg); color: var(--text); }
  body { display: flex; flex-direction: column; font: 15px/1.35 var(--font);
    font-variant-numeric: tabular-nums; scrollbar-color: #445567 var(--panel); }
  svg { width: 18px; height: 18px; stroke: currentColor; fill: none; stroke-width: 1.8;
    stroke-linejoin: round; stroke-linecap: round; flex-shrink: 0; }
  /* Session information stays in view while the classification scrolls. */
  header { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 22px;
    padding: 11px 18px; background: var(--tile); border-bottom: 1px solid var(--line); }
  .course, .session, .record, .state { display: flex; align-items: center; gap: 10px; min-width: 0; }
  .course::before { content: ""; width: 16px; height: 21px; margin-right: 1px;
    transform: skew(-18deg); background: repeating-linear-gradient(90deg, var(--accent) 0 4px, transparent 4px 6px); }
  .track { font: 700 24px/1.2 var(--figures); overflow-wrap: anywhere; }
  .mode, .state, section h2, #me .k { font-size: 12px; letter-spacing: .06em; text-transform: uppercase;
    color: var(--dim); font-weight: 600; }
  .laps { font-size: 17px; font-weight: 600; font-variant-numeric: tabular-nums; white-space: nowrap; }
  .laps:empty, .record:has(.fast:empty), .session:has(.laps:empty):has(.flag[hidden]) { display: none; }
  .record { color: var(--purple); font-weight: 600; gap: 7px; overflow-wrap: anywhere; }
  .state { margin-left: auto; gap: 7px; }
  .state::before { content: ""; width: 8px; height: 8px; flex: none; border-radius: 50%; background: currentColor; }
  .state.live { color: var(--good); }
  .state.lost { color: var(--bad); }
  /* A pole and a waving flag distinguish flags from position dots and lap records. */
  .flag, .tag { display: inline-flex; align-items: center; gap: 7px; font-size: 12px;
    padding: 5px 10px; border-radius: 4px; font-weight: 700; letter-spacing: .03em;
    background: #303e4e; overflow-wrap: anywhere; }
  .flag.green { color: var(--good); background: #19382d; }
  .flag.yellow, .tag.yellow { color: var(--bg); background: var(--yellow); }
  .flag.finish, .tag.finish { color: var(--text); background: #303b48; }
  .flag::before, .chip, .dot.blue, .dot.yellow, .tag:is(.blue,.yellow,.finish)::before {
    content: ""; display: inline-block; flex: none; width: 15px; height: 15px; background: currentColor;
    clip-path: polygon(0 0, 40% 0, 75% 13%, 100% 5%, 100% 65%, 75% 73%, 40% 60%, 13% 60%, 13% 100%, 0 100%);
  }
  .flag.finish::before, .chip.finish, .tag.finish::before {
    background: conic-gradient(#101418 25%, #f2f4f6 0 50%, #101418 0 75%, #f2f4f6 0) 0 0 / 6px 6px;
  }
  .chip.yellow, .dot.yellow { color: var(--yellow); }
  .chip.blue, .dot.blue { color: #699dff; }
  .tag.blue { color: white; background: #2755af; }
  #progress { flex: none; height: 3px; background: #2e3c4b; }
  #progress-fill { height: 100%; width: 0; background: var(--accent); transition: width .5s linear; }
  main { flex: 1; min-height: 0; overflow: auto; display: grid; gap: 12px; padding: 12px;
    grid-template-columns: minmax(0, 55fr) minmax(0, 45fr); grid-template-rows: auto minmax(240px, 1fr); }
  section { min-width: 0; min-height: 0; overflow: hidden; display: flex; flex-direction: column;
    background: var(--panel); border: 1px solid var(--line); border-radius: 7px; }
  section h2 { display: flex; align-items: center; gap: 9px; flex: none; margin: 0; padding: 9px 14px;
    color: #c9d6e5; background: var(--tile); border-bottom: 1px solid var(--line); }
  section h2 svg { color: var(--me); }
  #board { grid-column: 1; grid-row: 1 / span 2; }
  #driver { grid-column: 2; grid-row: 1; border-color: #35607b; }
  #driver h2 { color: #c6ebff; background: #193246; border-bottom-color: #2c5169; }
  #map { grid-column: 2; grid-row: 2; container: map / size; }
  main.no-driver #map { grid-row: 1 / span 2; }
  /* Timing table. A move, a pit stop or a new flag must not displace the times. */
  #total { margin-left: auto; color: var(--dim); display: inline-flex; gap: 6px; align-items: center;
    font-size: 13px; font-variant-numeric: tabular-nums; }
  #total svg { width: 16px; height: 16px; color: inherit; }
  #board .scroll { overflow: auto; flex: 1; }
  table { width: 100%; border-collapse: separate; border-spacing: 0; font-variant-numeric: tabular-nums;
    font-size: clamp(14px, 1.05vw, 17px); }
  th, td { padding: 8px clamp(4px, .54vw, 11px); text-align: right; white-space: nowrap; }
  th { position: sticky; top: 0; z-index: 1; color: var(--dim); font-size: 12px; font-weight: 600;
    background: #141a21; border-bottom: 1px solid var(--line); }
  td { border-bottom: 1px solid #222b35; }
  tbody tr:nth-child(even) { background: #1a2129; }
  tbody tr:hover { background: #23313e; }
  .pos { position: relative; min-width: 44px; font-weight: 700; text-align: center; }
  .name { text-align: left; width: 99%; min-width: 94px; max-width: 0; font-weight: 600; }
  .identity { display: flex; align-items: center; gap: 5px; }
  .identity span { overflow: hidden; text-overflow: ellipsis; }
  .arrow { font-size: 10px; }
  .pos .arrow { position: absolute; top: 50%; right: 2px; transform: translateY(-50%); }
  .arrow.up { color: var(--good); } .arrow.down { color: var(--bad); }
  tr.me td { background: #183e59; font-weight: 600; color: #f2faff; border-bottom-color: #315774; }
  tr.me td.pos { color: var(--me); box-shadow: inset 4px 0 var(--accent); }
  td.fastest, .v.fastest { color: var(--purple); font-weight: 600; }
  td.pb, .v.pb, .v .good, .fact .sub.good { color: var(--good); }
  .v .bad, .fact .sub.bad { color: var(--bad); }
  td.pit { color: var(--dim); }
  tr.me td.fastest { color: #e4c6ff; }
  tr.me td.pb { color: #98f3b2; }
  td.sec, th.sec { padding-left: 5px; padding-right: 5px; }
  @media (max-width: 1239px) { .sec { display: none; } }
  @media (max-width: 1339px) { main.s4 .sec { display: none; } }
  @media (min-width: 1240px) {
    main.with-sectors { grid-template-columns: minmax(0, 3fr) minmax(0, 2fr); }
  }
  /* The driver's identity, dashboard and timing stay grouped at each width. */
  #me { display: grid; gap: 12px; padding: 12px 14px 14px; container-type: inline-size; }
  #me .k { font-size: 11px; white-space: nowrap; }
  .me-top { display: grid; grid-template-columns: auto minmax(0, 1fr); align-items: center; gap: 10px 12px; }
  .me-pos { font: 700 35px/1 var(--figures); color: var(--me); font-variant-numeric: tabular-nums; }
  .me-pos .arrow { vertical-align: 9px; font-size: 13px; margin-left: 4px; }
  .me-who { min-width: 0; display: flex; flex-wrap: wrap; align-items: center; gap: 4px 6px; }
  .me-name { margin-right: auto; font-size: 19px; font-weight: 600; overflow-wrap: anywhere; }
  .me-context { display: flex; flex-wrap: wrap; gap: 3px 10px; font-weight: 600; font-size: 13px;
    color: var(--dim); font-variant-numeric: tabular-nums; }
  .me-context span { white-space: nowrap; }
  .me-context .reference { color: var(--me); }
  .tag { padding: 3px 7px; font-size: 11px; }
  .dash { grid-column: 1 / -1; display: grid; grid-template-columns: auto auto auto minmax(0, 1fr);
    gap: 16px; align-items: center; padding: 10px 12px; background: var(--tile); border-radius: 5px; }
  .gauge .v { font: 700 26px/1.15 var(--figures); font-variant-numeric: tabular-nums;
    white-space: nowrap; margin-top: 3px; }
  .gauge:first-child .v { color: var(--me); }
  .gauge .n { display: inline-block; }
  .gauge small { margin-left: 4px; font: 500 12px var(--font); color: var(--dim); }
  .pedals { display: grid; align-items: center; gap: 8px; grid-template-columns: auto minmax(35px, 1fr); }
  .bar { height: 8px; border-radius: 2px; background: #3b4755; overflow: hidden; }
  .bar i { display: block; height: 100%; }
  .bar .throttle { background: var(--good); }
  .bar .brake { background: var(--bad); }
  .facts { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 12px 0; }
  .fact { min-width: 0; padding-left: 12px; border-left: 1px solid var(--line); }
  .fact:nth-child(3n+1) { padding-left: 0; border-left: 0; }
  .fact .v { font-size: 19px; font-weight: 600; font-variant-numeric: tabular-nums;
    margin-top: 1px; display: flex; flex-wrap: wrap; align-items: baseline; gap: 0 7px; }
  .fact .v small { font-size: 13px; white-space: nowrap; }
  .fact .sub { font-size: 13px; color: var(--dim); overflow: hidden; text-overflow: ellipsis;
    white-space: nowrap; padding-right: 6px; }
  .fact .fuel-margin { white-space: normal; text-wrap: balance; padding-right: 0; }
  .fact .fuel-margin.low { color: var(--yellow); }
  #driver.offline .fuel-margin { display: none; }
  .sectors { border-top: 1px solid var(--line); padding-top: 10px; }
  .me-sectors { display: flex; flex-wrap: wrap; gap: 4px 12px; margin-top: 4px; }
  .sector { flex: auto; display: inline-flex; align-items: baseline; gap: 6px; white-space: nowrap; }
  .sector .v { font-size: 16px; font-weight: 600; font-variant-numeric: tabular-nums; }
  @container (max-width: 426px) {
    .dash { column-gap: 12px; grid-template-columns: 1fr 1.4fr 1.4fr; }
    .pedals { grid-column: 1 / -1; grid-template-columns: auto 1fr auto 1fr; }
    .fact { padding-left: 7px; }
    .fact .v { font-size: 17px; }
    .fact .sub { font-size: 12px; }
    .me-sectors { gap: 3px 8px; }
    .sector .v { font-size: 15px; }
  }
  /* The canvas has an explicit size so that changing its pixel density cannot resize the page. */
  .map-body { display: flex; flex-direction: column; flex: 1; min-height: 0; }
  .circuit { position: relative; flex: 1; min-height: 130px; background-color: #12181e;
    background-image: linear-gradient(#98bdd309 1px, transparent 1px),
                      linear-gradient(90deg, #98bdd309 1px, transparent 1px);
    background-size: 28px 28px; }
  #map canvas { position: absolute; inset: 0; width: 100%; height: 100%; display: block; }
  .legend { display: flex; flex-wrap: wrap; gap: 4px 14px; padding: 8px 12px; font-size: 12px;
    color: var(--dim); border-top: 1px solid var(--line); }
  .legend span { display: inline-flex; align-items: center; gap: 6px; }
  .dot { width: 11px; height: 11px; border-radius: 50%; }
  .dot:is(.blue,.yellow) { border-radius: 0; }
  .dot.me { background: var(--me); }
  .dot.pit { background: #647284; }
  .dot.fastest { border: 2px solid var(--purple); }
  /* A north-south circuit can use the full height with its key beside it. */
  @container map (min-width: 342px) and (min-height: 275px) {
    .map-body.portrait { flex-direction: row; }
    .map-body.portrait .legend { flex: 0 0 clamp(146px, 42%, 215px); flex-direction: column;
      gap: 12px; flex-wrap: nowrap; justify-content: center; padding: 8px 12px;
      border-top: 0; border-left: 1px solid var(--line); }
    .map-body.portrait .legend span { align-items: flex-start; }
    .map-body.portrait .dot { flex: none; margin-top: 2px; }
  }
  .waiting { display: flex; flex-direction: column; gap: 12px; align-items: center; justify-content: center;
    color: var(--dim); padding: 24px 12px; text-align: center; }
  .waiting svg { width: 34px; height: 34px; stroke-width: 1.35; color: #7993ab; }
  #map-empty { position: absolute; inset: 0; }
  #waiting { height: 100%; min-height: 150px; }
  #board .scroll:has(#waiting:not([hidden])) table { display: none; }
  @media (max-height: 800px) and (min-width: 761px) {
    main { padding: 8px; gap: 8px; }
    #me { gap: 8px; padding: 8px 12px; }
    .me-top, .facts { row-gap: 7px; }
    .dash { padding-block: 7px; }
    .sectors { padding-top: 6px; }
    th, td { padding-block: 6px; }
  }
  @media (min-width: 761px) and (max-width: 1000px) {
    main { grid-template-columns: 1fr 1fr; grid-template-rows: auto minmax(260px, 1fr); }
    #driver { grid-column: 1; grid-row: 1; }
    #map, main.no-driver #map { grid-column: 2; grid-row: 1; }
    main.no-driver #map { grid-column: 1 / -1; height: 35vh; }
    #board { grid-column: 1 / -1; grid-row: 2; }
    .legend { gap: 3px 9px; }
  }
  @media (max-width: 760px) {
    header { gap: 6px 12px; padding: 10px 12px; }
    .course { gap: 8px; }
    .track { font-size: 21px; }
    .state { order: 1; font-size: 11px; }
    .session, .record { width: 100%; }
    .session { order: 2; justify-content: space-between; }
    .record { order: 3; font-size: 13px; }
    .flag { font-size: 11px; padding: 4px 6px; }
    .laps { font-size: 15px; }
    main { display: flex; flex-direction: column; padding: 8px; gap: 8px; }
    section { flex: none; }
    section h2 { padding: 7px 10px; }
    #driver { order: 1; } #map { order: 2; height: clamp(314px, 47vh, 500px); } #board { order: 3; }
    #map:has(.portrait) { height: clamp(310px, 39vh, 460px); }
    #me { padding: 9px 10px; gap: 9px; }
    .me-top, .dash, .facts { row-gap: 9px; }
    .dash { padding: 8px; }
    .me-pos { font-size: 31px; }
    .me-name { font-size: 17px; }
    .me-context { font-size: 12px; }
    .legend { padding: 7px 10px; gap: 4px 10px; }
    .hide-narrow { display: none; }
    th, td { padding: 7px 6px; }
    #board .scroll { flex: auto; }
    #waiting { height: 30vh; }
  }
  @media (max-width: 370px) {
    #me .k { font-size: 10px; }
    .fact .v { font-size: 15px; }
    .fact .sub { font-size: 11px; }
    .gauge .v { font-size: 22px; }
    .pedals { column-gap: 4px; }
    .name { min-width: 78px; }
  }
</style>
</head>
<body>
<header>
  <div class="course"><span class="track" id="track">—</span><span class="mode" id="mode"></span></div>
  <div class="session"><span class="laps" id="laps"></span><span class="flag" id="flag" hidden></span></div>
  <div class="record">
    <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 3H9m3 0v3m6 2 2-2m-8 8 4-4"/><circle cx="12" cy="14" r="8"/></svg>
    <span class="fast" id="fast"></span>
  </div>
  <span class="state" id="state" role="status"></span>
</header>
<div id="progress" hidden><div id="progress-fill"></div></div>
<main class="no-driver">
  <section id="board" aria-labelledby="h-board">
    <h2>
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 20V10h5v10M9 10V4h6v16m0-7h5v7M2 20h20"/></svg>
      <span id="h-board"></span>
      <span id="total" hidden>
        <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="9" cy="8" r="4"/><path d="M2 20v-1a7 6 0 0 1 14 0v1M16 5a4 4 0 0 1 0 7m2 2q4 1 4 6"/></svg>
        <span id="cars"></span>
      </span>
    </h2>
    <div class="scroll"><table aria-labelledby="h-board">
      <thead><tr id="head"></tr></thead><tbody id="rows"></tbody></table>
      <div class="waiting" id="waiting">
        <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 6v6l4 2"/></svg>
        <span id="waiting-text"></span>
      </div>
    </div>
  </section>
  <section id="driver" aria-labelledby="h-me" hidden>
    <h2>
      <svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="2"/><path d="m3 10 7 2 2 9 2-9 7-2"/></svg>
      <span id="h-me"></span>
    </h2>
    <div id="me"></div>
  </section>
  <section id="map" aria-labelledby="h-map">
    <h2>
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 19 2 7l7-3 6 3 6-3 1 13-7 3-6-3-5 2ZM9 4v13m6-10v13"/></svg>
      <span id="h-map"></span>
    </h2>
    <div class="map-body" id="map-body">
      <div class="circuit">
        <canvas id="track-map" aria-labelledby="h-map"></canvas>
        <div class="waiting" id="map-empty">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 0 1 16 0Z"/><circle cx="12" cy="10" r="3"/></svg>
          <span id="map-message"></span>
        </div>
      </div>
      <div class="legend" id="legend" hidden></div>
    </div>
  </section>
</main>
<script>
"use strict";
let T = {}, track = null, trackName = null, last = null, lastSeen = 0, asking = false;
const LOST_MS = 4000;  // this long without an answer, and the page says there is no signal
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
function signed(seconds) {
  // A difference of times with its sign, to the tenth: "+0.3", "−1.2", "0.0".
  const shown = Number(seconds).toFixed(1);
  return (shown > 0 ? "+" : (shown < 0 ? "−" : "")) + shown.replace("-", "");
}
function gap(seconds, ms, lapsDown) {
  if (lapsDown > 0) return "+" + lapsDown + " " + say(lapsDown === 1 ? "lap_down" : "laps_down");
  if (seconds != null) return "+" + Number(seconds).toFixed(1);
  if (ms != null) return "+" + (ms / 1000).toFixed(3);
  return "";
}
// Every piece below is HTML made here; what comes from the game goes through esc().
const arrow = (r) => r.move > 0 ? '<span class="arrow up">▲</span>'
  : (r.move < 0 ? '<span class="arrow down">▼</span>' : "");
const chip = (kind, label) => `<i class="chip ${kind}" role="img" aria-label="${esc(label)}"></i>`;
const chips = (r) => (r.yellow ? chip("yellow", say("me_yellow")) : "")
  + (r.blue ? chip("blue", say("me_blue")) : "") + (r.finished ? chip("finish", say("me_finished")) : "");
// The last lap was the car's best (green), or the best of them all (purple).
const lapClass = (r) => r.last_ms && r.last_ms === r.best_ms ? (r.fastest ? "fastest" : "pb") : "";
// The same for a sector of the last lap, by the mark it comes with (1, 2).
const MARKS = ["", " pb", " fastest"];
const markClass = (sector) => (sector && MARKS[sector.mark]) || "";
const sectorOf = (r, i) => (r.sectors ? r.sectors[i] : null);
const sectorTime = (sector) => lapTime(sector ? sector.ms : null);

function drawBoard(state) {
  const race = state.session.mode === "race", count = state.session.sectors || 0;
  // One column for each sector of the last lap, after it.
  const sectors = Array.from({length: count}, (_, i) => ["sec", "h_sector", 1, i]);
  const cols = race
    ? [["pos", "h_pos"], ["name", "h_driver"], ["lap", "h_lap", 1], ["gap", "h_gap"], ["int", "h_int", 1], ["last", "h_last", 1], ...sectors, ["best", "h_best"], ["pit", "h_pit", 1]]
    : [["pos", "h_pos"], ["name", "h_driver"], ["best", "h_best"], ["gap", "h_diff"], ["last", "h_last", 1], ...sectors, ["lap", "h_lap", 1]];
  // With sectors the table is given more of the width, where the screen has it.
  const main = document.querySelector("main");
  main.classList.toggle("with-sectors", count > 0);
  main.classList.toggle("s4", count > 3);
  $("head").innerHTML = cols.map(([c, key, narrow, i]) =>
    `<th class="${c}${narrow ? " hide-narrow" : ""}">${esc(say(key, {n: i + 1}))}</th>`).join("");
  $("rows").innerHTML = state.rows.map((r) => {
    const cell = {
      pos: esc(r.pos ?? "") + arrow(r), name: esc(r.name), lap: esc(r.lap ?? ""),
      gap: esc(r.pos === 1 ? "" : gap(r.gap_s, r.gap_ms, race ? r.laps_down : 0)),
      int: esc(r.pos === 1 ? "" : gap(r.int_s, r.int_ms, 0)),
      last: esc(lapTime(r.last_ms)), best: esc(lapTime(r.best_ms)),
      pit: esc(r.pit ? say("in_pit") : (r.stops ? r.stops : "")),
    };
    const extra = {best: r.fastest ? " fastest" : "", last: " " + lapClass(r)};
    return `<tr class="${r.me ? "me" : ""}">` + cols.map(([c, _k, narrow, i]) => {
      const sector = c === "sec" ? sectorOf(r, i) : null;
      const mark = c === "sec" ? markClass(sector) : (extra[c] ?? "");
      let shown = c === "sec" ? esc(sectorTime(sector)) : cell[c];
      if (c === "name") shown = '<div class="identity"><span>' + shown + '</span>' + chips(r) + '</div>';
      return `<td class="${c}${mark}${narrow ? " hide-narrow" : ""}">${shown}</td>`;
    }).join("") + "</tr>";
  }).join("");
  $("waiting").hidden = state.rows.length !== 0;
  $("total").hidden = !state.rows.length;
  $("cars").textContent = state.rows.length;
}

function drawHeader(state, lost) {
  const s = state.session, race = s.mode === "race";
  $("track").textContent = s.track || "—";
  $("mode").textContent = say("mode_" + s.mode);
  $("laps").textContent = race && s.laps_total
    ? say("lap_of", {lap: Math.min(s.leader_lap, s.laps_total), total: s.laps_total}) : "";
  $("fast").textContent = state.fastest
    ? say("fastest", {time: lapTime(state.fastest.ms), who: state.fastest.name}) : "";
  const mark = $("state");
  const message = lost ? say("no_signal") : (state.live ? say("live") : say("waiting"));
  if (mark.textContent !== message) mark.textContent = message;
  mark.className = "state" + (lost ? " lost" : (state.live ? " live" : ""));
  // A failed request keeps the last picture but invalidates the fuel projection immediately.
  $("driver").classList.toggle("offline", lost || !state.live);
  // The flag of the track: chequered once the race is won, yellow while a
  // car is slow or stopped where it is a danger, clear otherwise. The blue
  // flag is for one car and is shown on that car.
  const flag = $("flag"), yellow = state.flags.yellow;
  flag.hidden = !state.rows.length;
  if (state.flags.finish) { flag.className = "flag finish"; flag.textContent = say("flag_finish"); }
  else if (yellow.length) {
    flag.className = "flag yellow";
    flag.textContent = say("flag_yellow") + " · " + yellow.slice(0, 3).join(", ") + (yellow.length > 3 ? "…" : "");
  } else { flag.className = "flag green"; flag.textContent = say("flag_green"); }
  // How much of the race is done, by laps.
  const bar = $("progress");
  bar.hidden = !(race && s.laps_total && state.rows.length);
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
  if (r.fastest) return say("me_session_best");
  if (r.gap_ms == null || r.gap_ms < 0) return "";
  return say("me_gap_best", {gap: gap(null, r.gap_ms, 0) + " s"});
}

function fuelNote(margin) {
  // Keep the sign of a very small deficit that would otherwise round to zero.
  const amount = margin !== 0 && Math.abs(margin) < 0.1
    ? (margin < 0 ? "−" : "+") + Math.abs(margin).toFixed(2) : signed(margin);
  return say("me_fuel_margin", {margin: T.lang === "es" ? amount.replace(".", ",") : amount});
}

function drawDriver(state) {
  const me = state.me, r = me ? state.rows[me.row] : null;
  $("driver").hidden = !r;
  document.querySelector("main").classList.toggle("no-driver", !r);
  if (!r) return;
  const tags = [];
  if (r.finished) tags.push(["finish", "me_finished"]);
  if (r.pit) tags.push(["", "me_pit"]);
  if (r.blue) tags.push(["blue", "me_blue"]);
  if (r.yellow) tags.push(["yellow", "me_yellow"]);
  const lap = r.lap > 0 ? say("h_lap") + " " + r.lap : "";
  const reference = driverReference(state, r);
  const context = (lap ? `<span>${esc(lap)}</span>` : "")
    + (reference ? `<span class="reference">${esc(reference)}</span>` : "");
  // A figure with its name over it. Everything it is given is escaped here:
  // the figure, a smaller one after it (more), a line under it (sub) and a
  // second one (note). The classes come from this page, never from the state.
  const fact = (label, value, o = {}) =>
    `<div class="fact"><div class="k">${esc(label)}</div><div class="v ${o.cls ?? ""}">${esc(value || "—")}`
    + (o.more ? `<small class="${o.moreCls ?? ""}">${esc(o.more)}</small>` : "") + "</div>"
    + `<div class="sub">${esc(o.sub ?? "")}</div>`
    + (o.note == null ? "" : `<div class="sub ${o.noteCls ?? ""}">${esc(o.note)}</div>`) + "</div>";
  // Green is good news for the driver and red is bad: a time gained or lost.
  const tone = (seconds, lessIsGood) => {
    const tenths = Math.round(seconds * 10);
    return tenths === 0 ? "" : ((tenths < 0) === lessIsGood ? "good" : "bad");
  };
  // The car in front or behind: the gap, who it is, and what the gap changed
  // over the last lap. A gap that closes is good news in front and bad behind.
  const rival = (key, car, closingIsGood) => {
    const change = car ? car.trend_s : null;
    return fact(say(key), car ? gap(car.gap_s, car.gap_ms, 0) : "", {
      sub: car ? (car.pos ?? "") + " · " + car.name : "",
      note: change == null ? "" : say("me_trend", {change: signed(change)}),
      noteCls: change == null ? "" : tone(change, closingIsGood),
    });
  };
  // How the car is being driven: a figure with its unit, and a pedal as a bar.
  const gauge = (label, value, unit = "", digits = 1) =>
    `<div class="gauge"><div class="k">${esc(label)}</div><div class="v">`
    + `<span class="n" style="min-width: ${digits}ch">${esc(value ?? "—")}</span>`
    + (unit ? `<small>${esc(unit)}</small>` : "") + "</div></div>";
  const whole = (value) => (value == null ? null : Math.round(value));
  const pedal = (label, kind, percent) => {
    const width = Math.max(0, Math.min(100, Math.round(Number(percent) || 0)));
    return `<span class="k">${esc(label)}</span>`
      + `<span class="bar"><i class="${kind}" style="width: ${width}%"></i></span>`;
  };
  const delta = me.delta_ms == null ? null : me.delta_ms / 1000;
  const range = me.fuel_laps == null ? null : Math.floor(me.fuel_laps);
  const margin = state.live && Number.isFinite(me.fuel_margin_laps) ? me.fuel_margin_laps : null;
  const count = state.session.sectors || 0;
  $("me").innerHTML =
    `<div class="me-top"><div class="me-pos">${esc(r.pos ?? "—")}${arrow(r)}</div>`
    + `<div class="me-who"><div class="me-name">${esc(r.name)}</div>`
    + (context ? '<div class="me-context">' + context + '</div>' : "")
    + tags.map(([c, key]) => `<span class="tag ${c}">${esc(say(key))}</span>`).join("") + "</div>"
    + '<div class="dash">' + gauge(say("me_gear"), me.gear)
    + gauge(say("me_speed"), whole(me.speed_kmh), "km/h", 3)
    + gauge(say("me_revs"), whole(me.rpm), "rpm", 5)
    + '<div class="pedals">' + pedal(say("me_throttle"), "throttle", me.throttle_pct)
    + pedal(say("me_brake"), "brake", me.brake_pct) + "</div></div></div>"
    // Where it stands: the cars next to it, and the fuel left.
    + '<div class="facts">' + rival("me_ahead", me.ahead, true) + rival("me_behind", me.behind, false)
    + fact(say("me_fuel"), me.fuel_pct == null ? "" : Math.round(me.fuel_pct) + " %",
        {sub: range == null ? "" : range + " " + say(range === 1 ? "lap_down" : "laps_down"),
         note: margin == null ? null : fuelNote(margin),
         noteCls: "fuel-margin " + (margin < 0 ? "bad" : margin < 0.5 ? "low" : "good")})
    // Its laps: the one in progress and how it compares with the best, the last, the best.
    + fact(say("me_delta"), lapClock(me.lap_ms), delta == null ? {} :
        {more: signed(delta) + " s", moreCls: tone(delta, true), sub: say("me_delta_sub")})
    + fact(say("h_last"), lapTime(r.last_ms), {cls: lapClass(r)})
    + fact(say("h_best"), lapTime(r.best_ms), {cls: r.fastest ? "fastest" : ""}) + "</div>"
    + (!count ? "" : `<div class="sectors"><div class="k">${esc(say("me_sectors"))}</div><div class="me-sectors">`
      + Array.from({length: count}, (_, i) => {
          const sector = sectorOf(r, i);
          return `<span class="sector"><span class="k">${esc(say("h_sector", {n: i + 1}))}</span>`
            + `<span class="v${markClass(sector)}">${esc(sectorTime(sector))}</span></span>`;
        }).join("") + "</div></div>");
}

function pennant(g, x, y, r, side, colour) {
  // A small flag on a pole, at the shoulder of the car's marker.
  const px = x + side * r * 0.55, top = y - r - 13;
  g.beginPath(); g.moveTo(px, y - r * 0.6); g.lineTo(px, top);
  g.strokeStyle = "#e9edf1"; g.lineWidth = 1.5; g.stroke();
  g.beginPath(); g.moveTo(px, top); g.lineTo(px + side * 11, top + 4); g.lineTo(px, top + 8); g.closePath();
  g.fillStyle = colour; g.fill(); g.strokeStyle = "#101418"; g.lineWidth = 1; g.stroke();
}

function drawMap(state) {
  const cars = state.rows.filter((r) => r.x != null && r.y != null);
  let b = track && track.bounds;
  $("map-body").classList.toggle("portrait", !!b && b[2] - b[0] < .8 * (b[3] - b[1]));
  const hasMap = !!b || cars.length > 0;
  $("map-empty").hidden = hasMap;
  $("legend").hidden = !hasMap;
  const canvas = $("track-map"), box = canvas.getBoundingClientRect();
  const ratio = window.devicePixelRatio || 1;
  const width = Math.max(1, Math.round(box.width * ratio)), height = Math.max(1, Math.round(box.height * ratio));
  if (canvas.width !== width) canvas.width = width;
  if (canvas.height !== height) canvas.height = height;
  const g = canvas.getContext("2d");
  g.setTransform(ratio, 0, 0, ratio, 0, 0);
  g.clearRect(0, 0, box.width, box.height);
  if (!b && cars.length) {
    const xs = cars.map((c) => c.x), ys = cars.map((c) => c.y);
    b = [Math.min(...xs) - 50, Math.min(...ys) - 50, Math.max(...xs) + 50, Math.max(...ys) + 50];
  }
  if (!b) return;
  const pad = 28, w = Math.max(b[2] - b[0], 1), h = Math.max(b[3] - b[1], 1);
  const k = Math.min((box.width - 2 * pad) / w, (box.height - 2 * pad) / h);
  const ox = (box.width - w * k) / 2, oy = (box.height - h * k) / 2;
  const X = (x) => ox + (x - b[0]) * k, Y = (y) => oy + (b[3] - y) * k;  // north up
  if (track && track.xy.length > 1) {
    g.lineJoin = "round"; g.lineCap = "round";
    g.beginPath();
    track.xy.forEach(([x, y], i) => (i ? g.lineTo(X(x), Y(y)) : g.moveTo(X(x), Y(y))));
    if (track.closed) g.closePath();
    const road = Math.max(8, track.width * k);
    g.strokeStyle = "#7e91a4"; g.lineWidth = road + 2; g.stroke();
    g.strokeStyle = "#445363"; g.lineWidth = road; g.stroke();
    g.strokeStyle = "#9cabb8"; g.lineWidth = 1; g.setLineDash([4, 6]); g.stroke(); g.setLineDash([]);
    const [fx, fy] = track.xy[0];
    const [nx, ny] = track.xy[1];
    g.save();
    g.translate(X(fx), Y(fy)); g.rotate(Math.atan2(fy - ny, nx - fx));
    const cell = (road + 6) / 4;
    for (let i = 0; i < 4; i++) for (let j = 0; j < 2; j++) {
      g.fillStyle = (i + j) % 2 ? "#e7edf4" : "#101418";
      g.fillRect((j - 1) * cell, (i - 2) * cell, cell, cell);
    }
    g.restore();
  }
  // Where each marker goes. Cars that run together would hide one another:
  // markers that overlap are pushed apart, a little at a time, so that every
  // number can be read and each stays beside its place on the track.
  const marks = cars.map((c) => ({c, x: X(c.x), y: Y(c.y), r: c.me ? 13 : 10}));
  for (let pass = 0; pass < 8; pass++) {
    for (let i = 0; i < marks.length; i++) for (let j = i + 1; j < marks.length; j++) {
      const a = marks[i], d = marks[j];
      let dx = d.x - a.x, dy = d.y - a.y, gap = Math.hypot(dx, dy);
      const least = a.r + d.r + 3;
      if (gap >= least) continue;
      if (gap < 0.01) { dx = 1; dy = 0; gap = 1; }  // one on top of the other
      const push = (least - gap) / 2;
      a.x -= dx / gap * push; a.y -= dy / gap * push;
      d.x += dx / gap * push; d.y += dy / gap * push;
    }
  }
  // From the back of the field to the front; the cars that carry a flag
  // over those, and the observed car over them all.
  const weight = (c) => (c.me ? 4 : 0) + (c.yellow || c.blue ? 2 : 0);
  marks.sort((a, d) => (weight(a.c) - weight(d.c)) || ((d.c.pos || 99) - (a.c.pos || 99))).forEach(({c, x, y, r}) => {
    if (c.yellow) {  // the place of the danger
      g.beginPath(); g.arc(x, y, r + 9, 0, 6.3);
      g.fillStyle = "rgba(255, 220, 60, .28)"; g.fill();
      g.lineWidth = 2; g.strokeStyle = "#ffdc3c"; g.stroke();
    }
    if (c.me) {
      g.beginPath(); g.arc(x, y, r + 4, 0, 6.3);
      g.strokeStyle = "#82d8ff"; g.lineWidth = 2; g.stroke();
    }
    g.beginPath(); g.arc(x, y, r, 0, 6.3);
    g.fillStyle = c.me ? "#82d8ff" : (c.blue ? "#2755af" : (c.pit ? "#536172" : "#e7edf4")); g.fill();
    g.lineWidth = c.fastest || c.blue ? 2.5 : 1.5;
    g.strokeStyle = c.fastest ? "#d3a6ff" : (c.blue ? "#4078eb" : "#101418"); g.stroke();
    g.fillStyle = (c.pit || c.blue) && !c.me ? "#ffffff" : "#101418";
    g.font = "700 " + (c.me ? 14 : 11) + "px Segoe UI, system-ui, sans-serif";
    g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(c.pos ?? "", x, y + 0.5);
    if (c.yellow) pennant(g, x, y, r, 1, "#ffdc3c");
    if (c.blue) pennant(g, x, y, r, c.yellow ? -1 : 1, "#699dff");
  });
}

async function json(path) {
  // An answer that does not come is given up on: the wait would hold the next ones.
  const stop = new AbortController(), timer = setTimeout(() => stop.abort(), LOST_MS);
  try {
    const answer = await fetch(path, {cache: "no-store", signal: stop.signal});
    if (!answer.ok) throw new Error(path);
    return await answer.json();
  } finally { clearTimeout(timer); }
}
async function tick() {
  if (asking) return;  // the answer to the question before has not come yet
  asking = true;
  try {
    const state = await json("state.json");
    last = state; lastSeen = Date.now();
    if (state.session.track !== trackName) {
      trackName = state.session.track;
      try { track = await json("track.json"); } catch (e) { track = null; }
      if (track && !track.xy) track = null;
    }
    draw();
  } catch (e) {
    lastSeen = 0;  // A resize cannot make a lost signal look live again.
    if (last) drawHeader(last, true); else { $("state").textContent = say("no_signal"); $("state").className = "state lost"; }
  } finally { asking = false; }
}
function draw() {
  if (!last) return;
  drawHeader(last, Date.now() - lastSeen > LOST_MS);
  drawBoard(last); drawDriver(last); drawMap(last);
}
async function start() {
  try { T = await json("strings.json"); } catch (e) { T = {}; }
  document.title = say("title");
  document.documentElement.lang = T.lang || "en";
  $("h-board").textContent = say("h_board"); $("h-map").textContent = say("h_map");
  $("h-me").textContent = say("h_me"); $("waiting-text").textContent = say("waiting");
  $("map-message").textContent = say("map_pending");
  $("legend").innerHTML = [["me", "lg_me"], ["blue", "lg_blue"], ["yellow", "lg_yellow"], ["pit", "in_pit"], ["fastest", "lg_fastest"]]
    .map(([c, key]) => `<span><i class="dot ${c}"></i>${esc(say(key))}</span>`).join("");
  window.addEventListener("resize", draw);
  // Four times a second: the speed, the gear and the pedals are seen to move.
  await tick(); setInterval(tick, 250);
}
start();
</script>
</body>
</html>
"""
