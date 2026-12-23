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
of each car's last lap, the observed driver (gear, speed, pace, sectors,
tyre events, gaps to rivals and fuel strategy) and the map with
each car's position, heading and pit-lane status. The observed car
stays green throughout the session.

On a wide screen the classification is beside the driver and the map; on
a narrow one (a phone) the three are one column. The sectors are in the
table only where it has the room: those of the observed driver are
always in its panel.
"""

from __future__ import annotations

import json

from ..telemetry.map_markers import MAP_ARROW_HEX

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
    --good: #78e68c; --bad: #ff7878; --yellow: #ffdc3c; --purple: #d3a6ff;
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
  /* A pole and a waving flag distinguish flags from car markers and lap records. */
  .flag, .tag { display: inline-flex; align-items: center; gap: 7px; font-size: 12px;
    padding: 5px 10px; border-radius: 4px; font-weight: 700; letter-spacing: .03em;
    background: #303e4e; overflow-wrap: anywhere; }
  .flag.green { color: var(--good); background: #19382d; }
  .flag.yellow, .tag.yellow { color: var(--bg); background: var(--yellow); }
  .flag.finish, .tag.finish { color: var(--text); background: #303b48; }
  .flag::before, .chip, .tag:is(.blue,.yellow,.finish)::before {
    content: ""; display: inline-block; flex: none; width: 15px; height: 15px; background: currentColor;
    clip-path: polygon(0 0, 40% 0, 75% 13%, 100% 5%, 100% 65%, 75% 73%, 40% 60%, 13% 60%, 13% 100%, 0 100%);
  }
  .flag.finish::before, .chip.finish, .tag.finish::before {
    background: conic-gradient(#101418 25%, #f2f4f6 0 50%, #101418 0 75%, #f2f4f6 0) 0 0 / 6px 6px;
  }
  .chip.yellow { color: var(--yellow); }
  .chip.blue { color: #699dff; }
  .tag.blue { color: white; background: #2755af; }
  #progress { flex: none; height: 3px; background: #2e3c4b; }
  #progress-fill { height: 100%; width: 0; background: var(--accent); transition: width .5s linear; }
  main { flex: 1; min-height: 0; overflow: auto; display: grid; gap: 12px; padding: 12px;
    grid-template-columns: minmax(0, 55fr) minmax(0, 45fr); grid-template-rows: max-content minmax(240px, 1fr); }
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
  td.pb, .v.pb, #me .good { color: var(--good); }
  #me .bad { color: var(--bad); }
  td.pit { color: var(--dim); }
  tr.me td.fastest { color: #e4c6ff; }
  tr.me td.pb { color: #98f3b2; }
  td.sec, th.sec { padding-left: 5px; padding-right: 5px; }
  @media (max-width: 1239px) { .sec { display: none; } }
  @media (max-width: 1339px) { main.s4 .sec { display: none; } }
  @media (min-width: 1240px) {
    main.with-sectors { grid-template-columns: minmax(0, 3fr) minmax(0, 2fr); }
  }
  /* Performance spans the width. The tyre table sits beside both shorter blocks. */
  #me { display: grid; gap: 10px; padding: 10px 12px 12px; container-type: inline-size; }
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
  .tag { padding: 3px 7px; font-size: 11px; }
  .gear, .speed { font: 700 20px/1.1 var(--figures); font-variant-numeric: tabular-nums; text-align: right; }
  .speed small, .speed-delta { font: 600 12px/1.15 var(--font); color: var(--dim); }
  .gear { padding: 6px; min-width: 34px; text-align: center; border-radius: 5px;
    background: #193246; color: var(--me); }
  #me h3 { margin: 0; font: 600 12px/1.4 var(--font); text-transform: uppercase; letter-spacing: .06em;
    color: var(--me); display: flex; gap: 4px; align-items: baseline; justify-content: space-between; }
  #me h3 span { font-size: 12px; letter-spacing: normal; text-transform: none; color: var(--dim); }
  .live-delta strong { font: 700 17px/1 var(--figures); margin-left: 4px; }
  .block { min-width: 0; background: var(--tile); border-radius: 5px; padding: 8px 10px; }
  .details { display: grid; grid-template-columns: 1fr 1.06fr; gap: 8px; }
  .times { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); margin-top: 6px; }
  .fact + .fact { border-left: 1px solid #354354; padding-left: 10px; }
  .fact .v { font: 650 20px/1.2 var(--figures); font-variant-numeric: tabular-nums; white-space: nowrap; }
  .sectors { table-layout: fixed; border-top: 1px solid #354354; margin-top: 6px; }
  .sectors :is(th,td) { position: static; background: none; border: 0; padding: 1px 5px;
    color: var(--dim); font-size: 13px; font-weight: 600; }
  .sectors th:first-child { width: 124px; padding-left: 0; text-align: left; }
  .sectors thead th { padding-top: 4px; }
  .sectors .v { margin-left: 6px; font-size: 15px; color: var(--text); }
  .sectors .v.pb { color: var(--good); }
  .sectors .v.fastest { color: var(--purple); }
  .wheels { grid-row: span 2; }
  .wheels table { height: 100%; font-size: 14px; border-spacing: 1px 0; }
  .wheels :is(th,td) { text-align: center; border: 0; padding: 2px 3px; }
  .wheels th { position: static; background: none; color: #c9d6e5; }
  .wheels th:first-child { text-align: left; padding-left: 0; width: 38%; }
  .wheels :is(th,td):not(:first-child) { width: 15.5%; }
  .wheels tbody tr:nth-child(even) { background: none; }
  .wheels tbody + tbody .k { color: var(--dim); border-top: 1px solid #354354; padding-top: 5px; }
  .wheels td { font-weight: 600; border-radius: 4px; }
  .wheels .air { font: 700 17px var(--figures); }
  .wheels .up { color: #ffba78; } .wheels .down { color: #82d8ff; }
  .wheels .zero, .wheels .missing { color: #91a1b5; font-weight: 400; }
  .wheels .lock { color: #ff63ba; background: #452339; }
  .wheels .spin { color: white; background: #3b4755; }
  .wheels .slide { color: #00edda; background: #143f41; }
  .rival { display: grid; grid-template-columns: 51px minmax(0, 1fr) auto 44px; align-items: baseline;
    gap: 5px; margin-top: 5px; font-size: 13px; white-space: nowrap; }
  .rival b { overflow: hidden; text-overflow: ellipsis; font-weight: 600; }
  .rival span, .fuel span { color: var(--dim); font-size: 12px; }
  .rival strong { text-align: right; font-size: 14px; font-weight: 600; }
  .rival.timed { grid-template-columns: 48px minmax(0, 1fr) auto 50px; }
  .rival.timed strong { font-size: 13px; }
  .fuel { display: flex; justify-content: space-between; gap: 4px; margin-top: 4px; }
  .fuel strong { display: block; font: 650 16px/1.3 var(--figures); font-variant-numeric: tabular-nums; }
  .fuel-margin { font-size: 14px; font-weight: 600; margin-top: 5px; }
  .fuel-margin.low { color: var(--yellow); }
  #driver.offline :is(.fuel-margin, .speed-delta, .comparison, .live-delta, .trend) { visibility: hidden; }
  @container (max-width: 596px) {
    .block { padding: 7px 8px; }
    .fact .v { font-size: 18px; }
    .rival { grid-template-columns: 45px minmax(0, 1fr) auto 37px; gap: 3px; }
    .rival strong, .fuel-margin { font-size: 13px; }
    .fuel strong { font-size: 15px; }
    .wheels :is(th,td) { padding-inline: 1px; }
    .rival.timed { grid-template-columns: 42px minmax(0, 1fr) auto 44px; }
    .rival.timed strong { font-size: 12px; }
    .sectors :is(th,td) { padding-inline: 2px; }
    .sectors th:first-child { width: 110px; }
  }
  @container (min-width: 441px) and (max-width: 500px) {
    .fuel span { font-size: 11px; }
    .fuel strong { font-size: 14px; }
    .rival { grid-template-columns: 41px minmax(0, 1fr) auto 34px; }
    .rival span, .rival b { font-size: 11px; }
    .wheels th, .wheels h3 { font-size: 11px; }
    .wheels .air { font-size: 15px; }
  }
  @container (max-width: 440px) {
    .details { grid-template-columns: minmax(0, 1fr); }
    .me-top { gap: 7px; }
    .me-context { font-size: 12px; }
    .fact + .fact { padding-left: 5px; }
    .fact .v { font-size: clamp(13px, 4.35cqw, 18px); }
    #me .k { font-size: 10px; letter-spacing: .03em; }
    .sectors th:first-child { width: 99px; white-space: normal; }
    .sectors .v { display: block; margin: 0; font-size: 13px; }
    .sectors :is(th,td) { font-size: 12px; }
    .wheels table { height: auto; }
    .rival { grid-template-columns: 50px minmax(0, 1fr) auto 55px; }
    .fuel { justify-content: start; gap: 6%; }
  }
  @container (max-width: 330px) {
    .times { grid-template-columns: 1fr 1fr; row-gap: 6px; }
    .fact:nth-child(odd) { border: 0; padding: 0; }
    .fact .v { font-size: 16px; }
    #me .sectors th:first-child { width: 80px; white-space: normal; }
    .sectors .v, .sectors :is(th,td) { font-size: 11px; }
    #me h3 { flex-wrap: wrap; }
  }
  /* The canvas has an explicit size so that changing its pixel density cannot resize the page. */
  .map-body { display: flex; flex-direction: column; flex: 1; min-height: 0; }
  .circuit { position: relative; flex: 1; min-height: 130px; background-color: #12181e;
    background-image: linear-gradient(#98bdd309 1px, transparent 1px),
                      linear-gradient(90deg, #98bdd309 1px, transparent 1px);
    background-size: 28px 28px; }
  #map canvas { position: absolute; inset: 0; width: 100%; height: 100%; display: block; }
  .legend { display: grid; grid-template-columns: repeat(auto-fit, minmax(116px, 1fr));
    gap: 4px 8px; padding: 8px 12px; font-size: 12px; line-height: 16px;
    color: var(--dim); border-top: 1px solid var(--line); overflow: auto; }
  .legend span { display: flex; align-items: center; gap: 6px; }
  .dot { flex: none; width: 13px; height: 13px; }
  .dot.car { clip-path: polygon(50% 0, 100% 100%, 50% 82%, 0 100%); transform: rotate(30deg); }
  .dot.pit { border-radius: 3px; background: #b6c6d6; color: #101418;
    text-align: center; font: 800 11px/13px var(--font); }
  .dot.pit::before { content: "P"; }
  /* A north-south circuit can use the full height with its key beside it. */
  @container map (min-width: 342px) and (min-height: 275px) {
    .map-body.portrait { flex-direction: row; }
    .map-body.portrait .legend { flex: 0 0 clamp(142px, 36%, 184px); grid-template-columns: 1fr;
      gap: clamp(2px, 3cqh - 6px, 12px); align-content: safe center; padding: 6px 10px;
      border-top: 0; border-left: 1px solid var(--line); }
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
    #me .block { padding-block: 5px; }
    .sectors { margin-top: 4px; }
    .sectors :is(th,td) { padding-block: 0; }
    .sectors thead th { padding-top: 2px; }
    .times, .fuel, .fuel-margin, .rival { margin-top: 2px; }
    th, td { padding-block: 6px; }
  }
  @media (min-width: 761px) and (max-width: 1000px) {
    main { grid-template-columns: 1fr 1fr; grid-template-rows: max-content minmax(260px, 1fr); }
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
    .me-pos { font-size: 31px; }
    .me-name { font-size: 17px; }
    .me-context { font-size: 12px; }
    .legend { padding: 7px 10px; gap: 4px 8px; }
    .hide-narrow { display: none; }
    th, td { padding: 7px 6px; }
    #board .scroll { flex: auto; }
    #waiting { height: 30vh; }
  }
  @media (max-width: 370px) {
    #me .k { font-size: 10px; }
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
const MAP_COLORS = __MAP_ARROW_HEX__;
let T = {}, track = null, trackName = null, last = null, lastSeen = 0, asking = false;
let loadingTrack = false, retryTrackAt = 0;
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
function signed(seconds, digits = 1, zeroSign = "") {
  const shown = Number(seconds).toFixed(digits);
  return (shown > 0 ? "+" : (shown < 0 ? "−" : zeroSign)) + shown.replace("-", "");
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
  // car is slow or stopped where it is a danger, clear otherwise. Blue flags
  // appear in the standings and on the observed driver's panel.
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

function sectorComparisons(state, r) {
  // Always subtract the reference from the observed driver's time. Positive
  // is a loss, whether the other car is ahead or behind in the standings.
  const count = state.session.sectors, rows = [];
  if (!state.live || !count) return rows;
  const add = (label, times) => {
    const ready = r.sectors?.length === count && times?.length === count;
    const delta = ready ? r.sectors.map((sector, i) => (sector.ms - times[i]) / 1000) : null;
    rows.push({label, delta});
  };
  if (state.session.mode === "race") {
    if (!(r.pos > 0) || r.pit || r.finished) return rows;
    for (const offset of [-1, 1]) {
      const pos = r.pos + offset;
      if (pos < 1) continue;
      const other = state.rows.find(car => car.pos === pos);
      if (!other || other.pit || other.finished) continue;
      // Either neighbour can cross the line first. Keep each row in place
      // while waiting for both drivers to complete the same lap.
      const sameLap = r.lap > 1 && other.lap === r.lap;
      const side = offset < 0 ? say("me_ahead") : say("me_behind");
      add(side + " · P" + pos, sameLap ? other.sectors?.map(s => s.ms) : null);
    }
  } else {
    const me = state.me;
    add(say("me_previous_best"), me.previous_best_sectors_ms);
    if (state.session.mode === "qualifying") {
      const target = state.rows[r.pos === 1 ? 1 : 0];
      if (target?.best_ms > 0) add("P" + target.pos + " · " + lapTime(target.best_ms), me.qualifying_ref_sectors_ms);
    }
  }
  return rows;
}

function sectorTable(state, r) {
  const count = state.session.sectors;
  if (!count) return "";
  const headers = Array.from({length: count}, (_, i) => {
    const sector = sectorOf(r, i);
    const time = sector ? (sector.ms / 1000).toFixed(3) : "—";
    return `<th scope="col"><span class="k">${esc(say("h_sector", {n: i + 1}))}</span>`
      + `<span class="v${markClass(sector)}">${esc(time)}</span></th>`;
  }).join("");
  const comparisons = sectorComparisons(state, r).map(({label, delta}) => {
    const cells = Array.from({length: count}, (_, i) => {
      if (!delta) return '<td>—</td>';
      return `<td class="${tone(delta[i], true, 3)}">${esc(signed(delta[i], 3))}</td>`;
    }).join("");
    return `<tr class="comparison"><th scope="row">${esc(label)}</th>${cells}</tr>`;
  }).join("");
  return `<table class="sectors" aria-label="${esc(say("me_sectors"))}"><thead><tr>`
    + `<th scope="col" class="k">${esc(say("me_last_sectors"))}</th>${headers}</tr></thead>`
    + `<tbody>${comparisons}</tbody></table>`;
}

function rivalPanel(state, r, me) {
  if (state.session.mode === "race") {
    return `<div class="rivals block"><h3>${esc(say("me_rivals"))}<span>${esc(say("me_trend"))}</span></h3>`
      + rival("me_ahead", me.ahead, true) + rival("me_behind", me.behind, false) + "</div>";
  }
  // The field is ordered by best lap here. A gap on the road would be misleading.
  const neighbour = (side, car) => {
    const name = car ? esc(car.pos) + " · " + esc(car.name) : "—";
    const diff = car?.best_ms > 0 && r.best_ms > 0 ? (r.best_ms - car.best_ms) / 1000 : null;
    const style = diff == null ? "" : tone(diff, true, 3);
    return `<div class="rival timed"><span>${esc(side)}</span><b>${name}</b>`
      + `<strong>${esc(lapTime(car?.best_ms))}</strong>`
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

function tyreTable(tyres) {
  const row = (label, key) => {
    const cells = tyres.map(wheel => {
      const n = wheel[key];
      if (!Number.isFinite(n)) return '<td class="missing">—</td>';
      const temp = key === "temp_c", trend = key === "delta_c";
      const cls = temp ? "air" : trend ? (n > 0 ? "up" : n < 0 ? "down" : "")
        : n > 0 ? key : "zero";
      return `<td class="${cls}">${esc(trend ? signed(n, 0) : Math.round(n))}</td>`;
    });
    return `<tr><th scope="row">${esc(label)}</th>${cells.join("")}</tr>`;
  };
  return '<div class="wheels block"><table><thead><tr>'
    + `<th scope="col"><h3>${esc(say("me_tyres"))}</h3></th>`
    + tyres.map(wheel => `<th scope="col">${esc(wheel.corner)}</th>`).join("") + "</tr></thead><tbody>"
    + row(say("me_air"), "temp_c") + row(say("me_heat"), "delta_c")
    + `</tbody><tbody><tr><th colspan="5" class="k">${esc(say("me_events"))}</th></tr>`
    + row(say("me_lock"), "lock") + row(say("me_spin"), "spin") + row(say("me_slide"), "slide")
    + "</tbody></table></div>";
}

function rival(key, car, closingIsGood) {
  const change = car ? car.trend_s : null, name = car ? esc(car.pos) + " · " + esc(car.name) : "—";
  const interval = car ? gap(car.gap_s, car.gap_ms, 0) : "";
  const style = change == null ? "" : tone(change, closingIsGood);
  return `<div class="rival"><span>${esc(say(key))}</span><b>${name}</b>`
    + `<strong>${esc(interval ? interval + " s" : "—")}</strong>`
    + `<strong class="trend ${style}">${change == null ? "" : esc(signed(change))}</strong></div>`;
}

function strategy(me, live) {
  const decimal = value => T.lang === "es" ? value.replace(".", ",") : value;
  const percent = (n, digits) => Number.isFinite(n) ? decimal(n.toFixed(digits)) + " %" : "—";
  const burn = me.fuel_burn_pct_per_lap, range = me.fuel_laps, margin = me.fuel_margin_laps;
  const laps = Number.isFinite(range) ? decimal(range.toFixed(1)) + " " + say(range === 1 ? "lap_down" : "laps_down") : "—";
  const metric = (label, value) => `<div><span>${esc(label)}</span><strong>${esc(value)}</strong></div>`;
  let finish = "";
  if (live && Number.isFinite(margin)) {
    const cls = margin < 0 ? "bad" : margin < 0.5 ? "low" : "good";
    const pct = burn > 0 ? " · " + decimal(signed(margin * burn, 2)) + " %" : "";
    finish = `<div class="fuel-margin ${cls}">${esc(fuelNote(margin) + pct)}</div>`;
  }
  return `<div class="strategy block"><h3>${esc(say("me_strategy"))}</h3>`
    + '<div class="fuel">' + metric(say("me_fuel"), percent(me.fuel_pct, 1))
    + metric(say("me_burn"), percent(burn, 2)) + metric(say("me_range"), laps) + "</div>" + finish + "</div>";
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
  const fact = (label, value, cls = "") =>
    `<div class="fact"><div class="k">${esc(label)}</div><div class="v ${cls}">${esc(value || "—")}</div></div>`;
  const delta = me.delta_ms == null ? null : me.delta_ms / 1000;
  const speedChange = me.speed_kmh == null || me.speed_delta_kmh == null ? "" : signed(me.speed_delta_kmh);
  const speedNote = speedChange && say("me_speed_delta",
    {change: T.lang === "es" ? speedChange.replace(".", ",") : speedChange});
  const speed = me.speed_kmh == null ? "—" : Math.round(me.speed_kmh);
  const wheels = tyreTable(me.tyres || []);
  const fuel = strategy(me, state.live);
  $("me").innerHTML =
    `<div class="me-top"><div class="me-pos">${esc(r.pos ?? "—")}${arrow(r)}</div>`
    + `<div class="me-who"><div class="me-name">${esc(r.name)}</div>`
    + (context ? '<div class="me-context">' + context + '</div>' : "")
    + tags.map(([c, key]) => `<span class="tag ${c}">${esc(say(key))}</span>`).join("") + "</div>"
    + `<div class="speed" title="${esc(say("me_speed"))}">${esc(speed)} <small>km/h</small>`
    + (speedNote ? `<div class="speed-delta">${esc(speedNote)}</div>` : "") + "</div>"
    + `<div class="gear" title="${esc(say("me_gear"))}">${esc(me.gear ?? "—")}</div></div>`
    + `<div class="performance block"><h3>${esc(say("me_performance"))}`
    + (delta == null ? "" : `<span class="live-delta">${esc(say("me_delta_sub"))} `
      + `<strong class="${tone(delta, true, 3)}">${esc(signed(delta, 3, "+"))} s</strong></span>`)
    + '</h3><div class="times">' + fact(say("me_delta"), lapClock(me.lap_ms))
    + fact(say("h_last"), lapTime(r.last_ms), lapClass(r))
    + fact(say("me_pace"), lapTime(me.pace_3_ms))
    + fact(say("h_best"), lapTime(r.best_ms), r.fastest ? "fastest" : "") + "</div>"
    + sectorTable(state, r) + "</div>"
    + '<div class="details">' + wheels + rivalPanel(state, r, me) + fuel + "</div>";
}

function drawLegend(state) {
  const legend = $("legend");
  const kind = !state.me ? "field" : state.session.mode === "race" ? "race" : "timed";
  if (legend.dataset.kind === kind) return;
  legend.dataset.kind = kind;
  const entries = kind === "field" ? [] : [["own", "h_me"]];
  if (kind === "race") {
    entries.push(["pit", "h_pit"], ["ahead", "me_ahead"], ["behind", "me_behind"],
      ["ai_ahead", "lg_ai_ahead"], ["ai_behind", "lg_ai_behind"],
      ["lap_ahead", "lg_lap_ahead"], ["lap_behind", "lg_lap_behind"]);
  } else {
    entries.push(["unknown", "lg_other"], ["pit", "h_pit"]);
  }
  legend.innerHTML = entries.map(([role, key]) => {
    const colour = MAP_COLORS[role];
    const icon = colour ? `class="dot car" style="background:${colour}"` : `class="dot ${role}"`;
    return `<span><i ${icon} aria-hidden="true"></i>${esc(say(key))}</span>`;
  }).join("");
}

// InSim gives the direction of the nose, anticlockwise from north.
// Only the car rotates. Its pit marker stays upright.
function drawCar(g, {c, x, y, r}) {
  g.save();
  g.translate(x, y);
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
  g.strokeStyle = "#0b1118"; g.lineWidth = 3; g.stroke();
  g.fillStyle = c.me ? MAP_COLORS.own : MAP_COLORS[c.arrow] ?? MAP_COLORS.unknown;
  g.fill();
  g.restore();
}

// Keep the arrow at the actual car, even when the pit lane and the
// straight are a few pixels apart. Move the labels into free space.
function mapLabels(marks, width, height) {
  if (!marks.some(({c}) => c.pit)) return [];
  const occupied = marks.map(({x, y, r}) => ({x, y, w:r, h:r}));
  const labels = [];
  const w = 9, h = 8;
  for (const {c, x, y, r} of marks) {
    if (!c.pit) continue;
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

function drawMap(state) {
  const cars = state.rows.filter((r) => Number.isFinite(r.x) && Number.isFinite(r.y));
  let b = track && track.bounds;
  $("map-body").classList.toggle("portrait", !!b && b[2] - b[0] < .8 * (b[3] - b[1]));
  const hasMap = !!b || cars.length > 0;
  $("map-empty").hidden = hasMap;
  $("legend").hidden = !hasMap;
  if (hasMap) drawLegend(state);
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
  // The supplied outline covers the main circuit. Keep pit-lane coordinates
  // in view too, without modifying the cached bounds or snapping cars to it.
  for (const c of cars) if (c.pit) {
    b = [Math.min(b[0], c.x), Math.min(b[1], c.y), Math.max(b[2], c.x), Math.max(b[3], c.y)];
  }
  const pad = Math.min(24, box.width / 4, box.height / 4);
  const w = Math.max(b[2] - b[0], 1), h = Math.max(b[3] - b[1], 1);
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
  // Place the observed car and pit badges first, then draw them on top.
  const priority = (c) => c.me ? 2 : c.pit ? 1 : 0;
  const radius = Math.max(6, Math.min(8, Math.max(w, h) * k / 42));
  const marks = cars.map(c => ({c, x: X(c.x), y: Y(c.y), r: radius}))
    .sort((a, d) => priority(d.c) - priority(a.c));
  const labels = mapLabels(marks, box.width, box.height);
  for (const {x, y, label} of labels) {
    // Connect a displaced pit badge to its car in traffic.
    if (Math.hypot(label.x - x, label.y - y) < 21) continue;
    g.beginPath(); g.moveTo(x, y); g.lineTo(label.x, label.y);
    g.lineWidth = 1; g.strokeStyle = "#8596a7"; g.stroke();
  }
  for (const mark of marks.reverse()) drawCar(g, mark);
  for (const label of labels) drawLabel(g, label);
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
async function updateTrack(name) {
  if (name !== trackName) {
    trackName = name;
    track = null;
    retryTrackAt = 0;
  }
  if (!name || track || loadingTrack || Date.now() < retryTrackAt) return;
  loadingTrack = true;
  const outline = await json("track.json").catch(() => null);
  loadingTrack = false;
  if (name !== trackName) return;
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
  drawMap(last);
}
async function tick() {
  if (asking) return;  // the answer to the question before has not come yet
  asking = true;
  try {
    const state = await json("state.json");
    last = state; lastSeen = Date.now();
    // Keep timing, flags and fuel current while a slow track request completes.
    void updateTrack(state.session.track);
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
  window.addEventListener("resize", draw);
  // Four times a second for live speed, position and intervals.
  await tick(); setInterval(tick, 250);
}
start();
</script>
</body>
</html>
""".replace("__MAP_ARROW_HEX__", json.dumps(MAP_ARROW_HEX))
