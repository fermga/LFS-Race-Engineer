"""The page of the observer: one HTML document, served as it is.

Kept as a string in a module, not as a data file, so that it is in every
install and in the Windows build without a packaging rule of its own. It
loads nothing from outside: no fonts, no scripts, no pictures. Every text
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
  :root {
    --bg: #101418; --panel: #161b21; --line: #262d36; --text: #d8dde3; --dim: #9aa4b0;
    --me: #ff9f43; --good: #3fbf5a; --bad: #e0433a; --blue: #4ea3ff; --purple: #c58bff;
    --yellow: #ffd60a;
  }
  * { box-sizing: border-box; }
  [hidden] { display: none !important; }
  html, body { margin: 0; height: 100%; background: var(--bg); color: var(--text);
    font: 15px/1.35 "Segoe UI", system-ui, -apple-system, Roboto, sans-serif; }
  body { display: flex; flex-direction: column; }
  header { display: flex; flex-wrap: wrap; align-items: center; gap: 6px 18px;
    padding: 9px 14px; background: var(--panel); }
  header .track { font-size: 20px; font-weight: 700; }
  header .mode { text-transform: uppercase; letter-spacing: .06em; color: var(--dim); font-weight: 600; }
  header .laps { font-size: 18px; font-weight: 600; font-variant-numeric: tabular-nums; }
  header .fast { color: var(--purple); }
  header .state { margin-left: auto; color: var(--dim); }
  header .state.live::before { content: "●"; color: var(--good); margin-right: 6px; }
  header .state.lost { color: var(--bad); }
  /* The flag of the track. */
  .flag { display: inline-flex; align-items: center; gap: 8px; padding: 3px 12px 3px 4px;
    border-radius: 4px; font-weight: 700; letter-spacing: .04em; border: 1px solid var(--line); }
  .flag::before { content: ""; width: 26px; height: 18px; border-radius: 2px; background: var(--good); }
  .flag.green { color: var(--dim); }
  .flag.yellow { background: var(--yellow); color: #101418; border-color: var(--yellow);
    animation: wave 1s steps(2, jump-none) infinite; }
  .flag.yellow::before { background: #101418; }
  .flag.finish::before, .chip.finish { background: #f2f4f6
    conic-gradient(#101418 25%, #f2f4f6 0 50%, #101418 0 75%, #f2f4f6 0) 0 0 / 9px 9px; }
  @keyframes wave { from { opacity: 1; } to { opacity: .55; } }
  #progress { height: 3px; background: var(--line); }
  #progress-fill { height: 100%; width: 0; background: var(--me); transition: width .5s linear; }
  main { flex: 1; min-height: 0; display: grid; gap: 10px; padding: 10px;
    grid-template-columns: minmax(300px, 5fr) minmax(260px, 4fr); grid-template-rows: auto 1fr; }
  section { background: var(--panel); border: 1px solid var(--line); border-radius: 6px;
    min-height: 0; overflow: hidden; display: flex; flex-direction: column; }
  section h2 { margin: 0; padding: 7px 12px; font-size: 12px; letter-spacing: .08em;
    text-transform: uppercase; color: var(--dim); border-bottom: 1px solid var(--line); }
  #board { grid-column: 1; grid-row: 1 / span 2; }
  #driver { grid-column: 2; grid-row: 1; }
  #map { grid-column: 2; grid-row: 2; min-height: 200px; }
  main.no-driver #map { grid-row: 1 / span 2; }
  #board .scroll { overflow: auto; }
  table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
  th, td { padding: 6px 8px; text-align: right; white-space: nowrap; }
  th { position: sticky; top: 0; background: var(--panel); color: var(--dim); font-weight: 600;
    font-size: 12px; border-bottom: 1px solid var(--line); }
  td.name, th.name { text-align: left; width: 99%; overflow: hidden; text-overflow: ellipsis; max-width: 0; }
  td.pos { font-weight: 700; }
  tr.me td { background: rgba(255, 159, 67, .14); font-weight: 600; }
  tr.me td.pos { color: var(--me); }
  td.fastest, .v.fastest { color: var(--purple); font-weight: 600; }
  td.pb, .v.pb, .v .good, .fact .sub.good { color: var(--good); }
  .v .bad, .fact .sub.bad { color: var(--bad); }
  /* The sectors of the last lap: in the table only where it has the room. */
  td.sec, th.sec { padding-left: 6px; padding-right: 6px; }
  @media (max-width: 1239px) { .sec { display: none; } }
  @media (max-width: 1339px) { main.s4 .sec { display: none; } }
  @media (min-width: 1240px) {
    main.with-sectors { grid-template-columns: minmax(300px, 3fr) minmax(260px, 2fr); }
  }
  td.pit { color: var(--dim); }
  tbody tr + tr td { border-top: 1px solid rgba(255, 255, 255, .04); }
  .arrow { font-size: 10px; margin-left: 4px; vertical-align: 1px; }
  .arrow.up { color: var(--good); } .arrow.down { color: var(--bad); }
  .chip { display: inline-block; width: 13px; height: 10px; border-radius: 2px; margin-left: 7px; }
  .chip.blue, .dot.blue, .tag.blue { background: var(--blue); }
  .chip.yellow, .dot.yellow, .tag.yellow { background: var(--yellow); }
  /* The observed driver: who and where, how the car is being driven, the
     cars next to it and the fuel, the laps, the sectors of the last one. */
  #me { flex: 1 1 auto; min-height: 0; overflow-y: auto; display: flex; flex-direction: column;
    gap: 10px; padding: 10px 14px; }
  #me .k { font-size: 11px; letter-spacing: .05em; text-transform: uppercase; color: var(--dim);
    white-space: nowrap; }
  .me-top { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 16px; }
  .me-pos { font-size: 44px; font-weight: 700; line-height: 1;
    color: var(--me); font-variant-numeric: tabular-nums; }
  .me-pos .arrow { font-size: 16px; vertical-align: 14px; }
  .me-who { flex: 4 1 140px; min-width: 0; }
  .me-name { font-size: 18px; font-weight: 600; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .tag { display: inline-block; margin: 3px 6px 0 0; padding: 0 7px; border-radius: 3px;
    font-size: 11px; font-weight: 700; letter-spacing: .05em; color: #101418; background: var(--dim); }
  /* Beside the name where there is room, under it where there is not. */
  .dash { flex: 1 1 440px; min-width: 0; display: flex; flex-wrap: wrap; align-items: center;
    gap: 6px 18px; }
  .gauge { flex: none; }
  .gauge .v { font-size: 24px; font-weight: 700; line-height: 1.15; white-space: nowrap;
    font-variant-numeric: tabular-nums; }
  .gauge .n { display: inline-block; text-align: right; }
  .gauge small { margin-left: 4px; font-size: 12px; font-weight: 400; color: var(--dim); }
  .pedals { flex: 1 1 150px; min-width: 0; display: grid; align-items: center; gap: 7px 8px;
    grid-template-columns: auto minmax(40px, 1fr); }
  .bar { height: 8px; border-radius: 4px; background: var(--line); overflow: hidden; }
  .bar i { display: block; height: 100%; border-radius: 4px; }
  .bar .throttle { background: var(--good); } .bar .brake { background: var(--bad); }
  .facts { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px 16px; }
  .fact { min-width: 0; }
  .fact .v { font-size: 18px; font-weight: 600; font-variant-numeric: tabular-nums; white-space: nowrap;
    overflow: hidden; text-overflow: ellipsis; }
  .fact .v small { margin-left: 7px; font-size: 13px; }
  .fact .sub { font-size: 12px; color: var(--dim); min-height: 16px;
    overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
  .me-sectors { display: flex; flex-wrap: wrap; gap: 2px 18px; }
  .sector { display: inline-flex; align-items: baseline; gap: 6px; white-space: nowrap; }
  .sector .v { font-size: 16px; font-weight: 600; font-variant-numeric: tabular-nums; }
  @media (min-width: 761px) and (max-width: 900px) {
    /* Two columns, the one of the driver at its narrowest. */
    .facts { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  }
  /* The map. */
  #map canvas { flex: 1; width: 100%; min-height: 0; display: block; }
  .legend { display: flex; flex-wrap: wrap; gap: 3px 16px; padding: 6px 12px; font-size: 12px;
    color: var(--dim); border-top: 1px solid var(--line); }
  .dot { display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 6px;
    background: var(--text); }
  .dot.me { background: var(--me); } .dot.pit { background: #5b6470; }
  .dot.fastest { background: none; border: 2px solid var(--purple); }
  .waiting { color: var(--dim); padding: 14px 12px; }
  @media (max-width: 760px) {
    /* One column that scrolls: the driver, the map, then the whole table. */
    main { display: flex; flex-direction: column; overflow-y: auto; }
    section { flex: none; overflow: visible; }
    #driver { order: 1; } #map { order: 2; height: 46vh; } #board { order: 3; }
    #me { flex: none; overflow: visible; } .facts { gap: 8px 12px; }
    #board .scroll { overflow: visible; }
    #map canvas { flex: 1; }
    .hide-narrow { display: none; }
    th, td { padding: 6px 6px; }
    header .state { margin-left: 0; }
  }
</style>
</head>
<body>
<header>
  <span class="track" id="track">—</span>
  <span class="mode" id="mode"></span>
  <span class="laps" id="laps"></span>
  <span class="flag" id="flag" hidden></span>
  <span class="fast" id="fast"></span>
  <span class="state" id="state"></span>
</header>
<div id="progress" hidden><div id="progress-fill"></div></div>
<main class="no-driver">
  <section id="board"><h2 id="h-board"></h2><div class="scroll"><table>
    <thead><tr id="head"></tr></thead><tbody id="rows"></tbody></table>
    <div class="waiting" id="waiting"></div></div></section>
  <section id="driver" hidden><h2 id="h-me"></h2><div id="me"></div></section>
  <section id="map"><h2 id="h-map"></h2><canvas id="track-map"></canvas>
    <div class="legend" id="legend"></div></section>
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
const chips = (r) => (r.yellow ? '<i class="chip yellow"></i>' : "")
  + (r.blue ? '<i class="chip blue"></i>' : "") + (r.finished ? '<i class="chip finish"></i>' : "");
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
      pos: esc(r.pos ?? "") + arrow(r), name: esc(r.name) + chips(r), lap: esc(r.lap ?? ""),
      gap: esc(r.pos === 1 ? "" : gap(r.gap_s, r.gap_ms, race ? r.laps_down : 0)),
      int: esc(r.pos === 1 ? "" : gap(r.int_s, r.int_ms, 0)),
      last: esc(lapTime(r.last_ms)), best: esc(lapTime(r.best_ms)),
      pit: esc(r.pit ? say("in_pit") : (r.stops ? r.stops : "")),
    };
    const extra = {best: r.fastest ? " fastest" : "", last: " " + lapClass(r)};
    return `<tr class="${r.me ? "me" : ""}">` + cols.map(([c, _k, narrow, i]) => {
      const sector = c === "sec" ? sectorOf(r, i) : null;
      const mark = c === "sec" ? markClass(sector) : (extra[c] ?? "");
      const shown = c === "sec" ? esc(sectorTime(sector)) : cell[c];
      return `<td class="${c}${mark}${narrow ? " hide-narrow" : ""}">${shown}</td>`;
    }).join("") + "</tr>";
  }).join("");
  $("waiting").textContent = state.rows.length ? "" : say("waiting");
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
  mark.textContent = lost ? say("no_signal") : (state.live ? say("live") : say("waiting"));
  mark.className = "state" + (lost ? " lost" : (state.live ? " live" : ""));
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

function drawDriver(state) {
  const me = state.me, r = me ? state.rows[me.row] : null;
  $("driver").hidden = !r;
  document.querySelector("main").classList.toggle("no-driver", !r);
  if (!r) return;
  const tags = [];
  if (r.finished) tags.push(["", "me_finished"]);
  if (r.pit) tags.push(["", "me_pit"]);
  if (r.blue) tags.push(["blue", "me_blue"]);
  if (r.yellow) tags.push(["yellow", "me_yellow"]);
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
  const count = state.session.sectors || 0;
  $("me").innerHTML =
    `<div class="me-top"><div class="me-pos">${esc(r.pos ?? "—")}${arrow(r)}</div>`
    + `<div class="me-who"><div class="me-name">${esc(r.name)}</div>`
    + tags.map(([c, key]) => `<span class="tag ${c}">${esc(say(key))}</span>`).join("") + "</div>"
    + '<div class="dash">' + gauge(say("me_gear"), me.gear)
    + gauge(say("me_speed"), whole(me.speed_kmh), "km/h", 3)
    + gauge(say("me_revs"), whole(me.rpm), "rpm", 5)
    + '<div class="pedals">' + pedal(say("me_throttle"), "throttle", me.throttle_pct)
    + pedal(say("me_brake"), "brake", me.brake_pct) + "</div></div></div>"
    // Where it stands: the cars next to it, and the fuel left.
    + '<div class="facts">' + rival("me_ahead", me.ahead, true) + rival("me_behind", me.behind, false)
    + fact(say("me_fuel"), me.fuel_pct == null ? "" : Math.round(me.fuel_pct) + " %",
        {sub: me.fuel_laps == null ? "" : Math.floor(me.fuel_laps) + " " + say("laps_down")})
    // Its laps: the one in progress and how it compares with the best, the last, the best.
    + fact(say("me_delta"), lapClock(me.lap_ms), delta == null ? {} :
        {more: signed(delta) + " s", moreCls: tone(delta, true), sub: say("me_delta_sub")})
    + fact(say("h_last"), lapTime(r.last_ms), {cls: lapClass(r)})
    + fact(say("h_best"), lapTime(r.best_ms), {cls: r.fastest ? "fastest" : ""}) + "</div>"
    + (!count ? "" : `<div><div class="k">${esc(say("me_sectors"))}</div><div class="me-sectors">`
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
  const canvas = $("track-map"), box = canvas.getBoundingClientRect();
  const ratio = window.devicePixelRatio || 1;
  canvas.width = Math.max(1, Math.round(box.width * ratio));
  canvas.height = Math.max(1, Math.round(box.height * ratio));
  const g = canvas.getContext("2d");
  g.setTransform(ratio, 0, 0, ratio, 0, 0);
  g.clearRect(0, 0, box.width, box.height);
  const cars = state.rows.filter((r) => r.x != null && r.y != null);
  let b = track && track.bounds;
  if (!b && cars.length) {
    const xs = cars.map((c) => c.x), ys = cars.map((c) => c.y);
    b = [Math.min(...xs) - 50, Math.min(...ys) - 50, Math.max(...xs) + 50, Math.max(...ys) + 50];
  }
  if (!b) return;
  const pad = 26, w = Math.max(b[2] - b[0], 1), h = Math.max(b[3] - b[1], 1);
  const k = Math.min((box.width - 2 * pad) / w, (box.height - 2 * pad) / h);
  const ox = (box.width - w * k) / 2, oy = (box.height - h * k) / 2;
  const X = (x) => ox + (x - b[0]) * k, Y = (y) => oy + (b[3] - y) * k;  // north up
  if (track && track.xy.length > 1) {
    g.lineJoin = "round"; g.lineCap = "round";
    g.beginPath();
    track.xy.forEach(([x, y], i) => (i ? g.lineTo(X(x), Y(y)) : g.moveTo(X(x), Y(y))));
    if (track.closed) g.closePath();
    g.strokeStyle = "#39424e"; g.lineWidth = Math.max(7, track.width * k); g.stroke();
    g.strokeStyle = "#1b2129"; g.lineWidth = 1; g.stroke();
    const [fx, fy] = track.xy[0];
    g.fillStyle = "#ffffff"; g.beginPath(); g.arc(X(fx), Y(fy), 3.5, 0, 6.3); g.fill();
  }
  // Where each marker goes. Cars that run together would hide one another:
  // markers that overlap are pushed apart, a little at a time, so that every
  // number can be read and each stays beside its place on the track.
  const marks = cars.map((c) => ({c, x: X(c.x), y: Y(c.y), r: c.me ? 10 : 8}));
  for (let pass = 0; pass < 8; pass++) {
    for (let i = 0; i < marks.length; i++) for (let j = i + 1; j < marks.length; j++) {
      const a = marks[i], d = marks[j];
      let dx = d.x - a.x, dy = d.y - a.y, gap = Math.hypot(dx, dy);
      const least = a.r + d.r + 1;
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
      g.fillStyle = "rgba(255, 214, 10, .28)"; g.fill();
      g.lineWidth = 2; g.strokeStyle = "#ffd60a"; g.stroke();
    }
    g.beginPath(); g.arc(x, y, r, 0, 6.3);
    g.fillStyle = c.me ? "#ff9f43" : (c.blue ? "#4ea3ff" : (c.pit ? "#5b6470" : "#d8dde3")); g.fill();
    g.lineWidth = c.fastest || (c.me && c.blue) ? 3 : 1.5;
    g.strokeStyle = c.me && c.blue ? "#4ea3ff" : (c.fastest ? "#c58bff" : "#101418"); g.stroke();
    g.fillStyle = c.pit && !c.me && !c.blue ? "#e9edf1" : "#101418";
    g.font = "700 " + (c.me ? 11 : 10) + "px Segoe UI, sans-serif";
    g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(c.pos ?? "", x, y + 0.5);
    if (c.yellow) pennant(g, x, y, r, 1, "#ffd60a");
    if (c.blue) pennant(g, x, y, r, c.yellow ? -1 : 1, "#4ea3ff");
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
  $("h-me").textContent = say("h_me"); $("waiting").textContent = say("waiting");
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
