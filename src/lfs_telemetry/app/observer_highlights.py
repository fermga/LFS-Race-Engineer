"""Session highlights, timing comparisons and event history for the Observer page.

Inline assets ship with the application and require no additional web dependencies.
"""

# Cards, standings badges and the spectator canvas share one palette.
PAIR_COLOURS = {"A": "#6de0ef", "B": "#d3baff"}
_PAIR_STYLE = "".join(
    f"  .side-{side.lower()} {{ --pair-color: {colour}; }}\n"
    for side, colour in PAIR_COLOURS.items()
)

HIGHLIGHT_STYLE = (
    _PAIR_STYLE
    + r"""
  #history { flex: none; border-top: 1px solid var(--line); }
  .history-head { display: flex; padding: 8px 13px; align-items: center; justify-content: space-between;
    background: var(--tile); font-size: 12px; color: var(--dim); }
  #log-label { color: var(--me); margin: 0; font: 600 12px var(--font); text-transform: uppercase;
    letter-spacing: .06em; }
  .history-head label { cursor: pointer; display: inline-flex; gap: 6px; align-items: center; }
  #log-key { margin: 0; accent-color: var(--me); }
  #session-log { margin: 0; max-height: clamp(54px,19cqh,188px); overflow: auto; overscroll-behavior: contain;
    padding: 0 12px; list-style: none; font-size: 13px; }
  #session-log li { display: grid; align-items: baseline; gap: 8px; padding: 5px 0;
    grid-template-columns: auto minmax(0,1fr); overflow-wrap: anywhere; }
  @container map (height < 405px) {
    .history-head { padding-block: 4px; }
    #session-log { font-size: 12px; max-height: 54px; }
  }
  #session-log li + li { border-top: 1px solid #323e4c; }
  #session-log li:only-child:has(>span:only-child) { display: block; color: var(--dim); }
  #session-log small { font-size: 12px; color: var(--dim); }
  #session-log b { font-weight: 600; }
  #session-log strong { font-weight: 400; color: #c4d2e0; }
  #session-log .leader { color: var(--me); }
  #session-log .repair { color: #c09aff; }
  #session-log .caution { color: var(--yellow); }
  #session-log .fastest { color: var(--purple); }
  #session-log .incident { color: #ff9aaf; }
  #session-log .sanction { color: #ffcb94; }
  #session-log .done { color: var(--good); }
  #highlights { flex: none; border-bottom: 1px solid var(--line); background: #141a21; }
  #highlight-title { cursor: pointer; color: var(--me); font-size: 12px; font-weight: 600;
    padding: 5px 12px; letter-spacing: .04em; text-transform: uppercase; }
  #picks { display: grid; grid-template-columns: repeat(auto-fit, minmax(0, 1fr)); gap: 6px;
    padding: 0 9px 7px; }
  .pick { min-width: 0; background: var(--tile); border-left: 2px solid #528db1;
    border-radius: 3px; padding: 4px 8px; font-size: 13px; }
  .pick-top, .pick-data { display: flex; align-items: baseline; min-width: 0; gap: 5px; }
  .pick-top small { color: var(--me); font: 650 14px var(--figures); }
  .pick button { min-width: 0; text-align: left; background: none; border: 0; padding: 0;
    font: 600 13px/1.5 var(--font); color: var(--text); white-space: nowrap;
    overflow: hidden; text-overflow: ellipsis; cursor: pointer; }
  .pick button:hover, .pick button:focus-visible { text-decoration: underline; }
  .pick-top span, .pick-data { color: var(--dim); }
  .pick-data { gap: 8px; white-space: nowrap; font-size: 12px; justify-content: space-between; }
  .pick-data b { color: var(--text); font: 650 15px var(--figures); }
  .pick-data .good { color: var(--good); }
  .pick-data .bad { color: var(--bad); }
  .pick-data .fastest { color: var(--purple); }
  .grid-delta { position: absolute; top: 50%; right: 12px; transform: translateY(-50%);
    font: 600 12px var(--figures); }
  .grid-delta.up { color: var(--good); }
  .grid-delta.down { color: var(--bad); }
  .has-grid .pos { min-width: 64px; padding-left: 10px; padding-right: 35px; }
  .side-obs { --pair-color: var(--good); }
  .notice.compare { color: var(--pair-color); background: #202b39; border-color: currentColor;
    justify-content: center; min-width: 18px; font: 700 12px var(--figures); }
  .choice, .follow-choice { display: flex; flex: 1; align-items: center; min-width: 0; gap: 5px; }
  .follow-choice { margin-left: auto; flex: 0 1 300px; margin-block: -5px; }
  #follow-label { text-transform: none; letter-spacing: normal; color: var(--dim); }
  #full-map { margin-left: 0; }
  .choice select, .follow-choice select { flex: 1; width: 0; min-width: 0; color: var(--text);
    background: #121b25; border: 1px solid #43566c; border-radius: 5px; cursor: pointer;
    font: 600 13px var(--font); padding: 3px 4px; min-height: 28px; text-overflow: ellipsis; }
  select:is(:hover,:focus-visible) { border-color: var(--pair-color,var(--me)); }
  .choice:has([aria-pressed=true]) select { border-color: var(--pair-color); }
  .choice button, .card-top button {
    background: #16212b; font: 700 13px var(--figures); color: var(--pair-color);
    border: 1px solid #495869; border-radius: 5px; cursor: pointer; min-width: 28px; height: 28px; }
  .choice button[aria-pressed=true] { background: var(--pair-color); color: #141a21; }
  .choice button:hover:enabled, .card-top button:hover { border-color: var(--pair-color); }
  .choice button:disabled { opacity: .7; cursor: default; }
  #detail-body { display: grid; grid-auto-columns: minmax(0,1fr); grid-auto-flow: column; gap: 14px; }
  #detail article { min-width: 0; margin-top: 8px; border-top: 2px solid var(--pair-color);
    padding-top: 6px; container: card / inline-size; }
  .card-top, .detail-live { display: flex; flex-wrap: wrap; align-items: center; gap: 4px 10px; }
  .card-side { color: var(--pair-color); font: 700 15px var(--figures); }
  .card-top span:empty { display: none; }
  .card-top button { margin-left: auto; height: 24px; font: 600 12px var(--font); color: var(--dim); }
  .card-top button[aria-pressed=true] { border-color: #498158; color: var(--good); background: #19332c; }
  .detail-live b { font: 700 18px var(--figures); }
  .detail-live small { font: 600 12px var(--font); }
  .detail-live b small, .crossing, .own-best { color: var(--dim); }
  .crossing, .own-best { display: flex; flex-wrap: wrap; justify-content: space-between;
    font-size: 12px; margin-top: 4px; gap: 2px 6px; }
  .own-best b { color: var(--text); }
  .readings { display: grid; gap: 5px; grid-template-columns: repeat(auto-fit,minmax(min(100%,290px),1fr)); }
  .matchup { table-layout: fixed; font-size: clamp(13px,4cqw,16px); border-top: 1px solid #354354; }
  .matchup :is(th,td) { position: static; background: none; border: 0; padding: 1px 3px; }
  .matchup thead th { color: var(--dim); font-size: 11px; padding-top: 4px; font-weight: 500; text-transform: uppercase; }
  .matchup th:first-child { width: 48px; text-align: left; padding-left: 0; }
  .matchup tbody th, .card-top small span, .comparison span, .crossing span span {
    color: var(--pair-color); font-size: 12px; font-weight: 600; }
  .matchup td { font: 650 1em var(--figures); }
  .matchup .comparison { font-size: .92em; color: var(--dim); }
  .trace:not(:empty) { display: flex; gap: 2px 8px; align-items: center;
    border-top: 1px solid var(--line); margin-top: 5px; padding-top: 4px; flex-wrap: wrap;
    font-size: 12px; color: var(--dim); }
  .trace svg { height: 29px; width: clamp(78px,27%,150px); color: var(--me); }
  .trace polyline { stroke-width: 1.8; }
  .trace circle { fill: currentColor; stroke: var(--panel); stroke-width: 1; }
  .trace .edge { font: 600 13px var(--figures); color: var(--text); }
  .trace .end { margin-left: auto; }
  .offline :is(#highlights,.trace,.crossing) { display:none; }
  @container card (width < 400px) {
    .detail-meta { gap: 2px 8px; font-size: 12px; }
    .trace { justify-content: space-between; }
    .trace > :first-child { width: 100%; }
    .trace .end { display: none; }
  }
  @container card (width < 315px) {
    .card-top, .detail-live { gap: 4px; }
    .matchup :is(th,td) { padding-inline: 1px; }
    .matchup thead th { font-size: 10px; }
    .matchup th:first-child { width: 38px; }
    .matchup .comparison th span { font-size: 11px; }
    .detail-live small, .detail-live small span { font-size: 11px; }
    .detail-live b { font-size: 16px; }
  }
  @container map (width < 428px) {
    #map h2 { gap: 5px; padding-inline: 8px; }
    #h-map { display:none; }
    .follow-choice { flex: 1; }
    #full-map { font-size: 11px; padding-inline: 4px; }
  }
  @container board (width < 490px) {
    #detail-body { grid-auto-flow: row; }
    .detail-head { gap: 4px; }
    .choice { gap: 2px; }
    .choice select { font-size: 12px; padding-inline: 0; }
  }
  @media (pointer:coarse) {
    .choice select, .choice button, .follow-choice select { min-height: 34px; }
  }
  /* In Overview only show the readings a viewer can scan between corners. */
  #card-heading, #cards-intro, .brief { display: none; }
  main[data-view=overview] #detail :is(.trace,.card-data,.card-top button) { display: none; }
  main[data-view=overview] #detail article { display: flex; align-items: center;
    justify-content: space-between; gap: 5px 12px; flex-wrap: wrap; }
  main[data-view=overview] .brief { display: flex; gap: 14px; align-items: center; }
  main[data-view=overview] .brief .v { font-size: 15px; }
  main[data-view=overview] .brief .fact { padding: 0; border: 0; }
  main[data-view=overview] .card-top { column-gap: 6px; }
  @container card (width < 312px) {
    main[data-view=overview] .brief .fact:last-child { display: none; }
  }
  @container card (width < 195px) {
    main[data-view=overview] .brief { display: none; }
  }
  @container board (width < 490px) {
    main[data-view=overview] #detail-body { grid-auto-flow: column; }
    #open-cards { font-size: 11px; padding: 6px; }
  }
  /* Driver comparisons live here, with identical row heights for A and B. */
  main[data-view=cards] #detail { background: #111820; padding: clamp(12px,1.35vw,22px); }
  main[data-view=cards] #open-cards { display:none; }
  main[data-view=cards] #card-heading { display: flex; align-items: baseline; gap: 14px; margin-bottom: 16px; }
  #cards-title { margin: 0; font: 700 22px var(--figures); }
  #cards-tip { color: var(--dim); font-size: 13px; }
  main[data-view=cards] #cards-intro { display: flex; flex: 1; }
  main[data-view=cards] .detail-head { gap: 14px; }
  main[data-view=cards] .choice select { min-height: 38px; font-size: 15px; padding-inline: 8px; }
  main[data-view=cards] .choice button { min-width: 34px; height: 38px; }
  main[data-view=cards] #detail-body { margin-top: 16px; }
  main[data-view=cards] #detail article { margin: 0; padding: clamp(12px,1.25vw,22px);
    background: var(--panel); border-radius: 6px 6px 10px 10px; }
  main[data-view=cards] .card-top { padding-bottom: 12px; }
  main[data-view=cards] .detail-meta { min-height: 46px; align-content: start; line-height: 1.6;
    margin: 0 0 13px; font-size: 14px; }
  main[data-view=cards] .detail-live b { font-size: 25px; }
  main[data-view=cards] .card-side { font-size: 20px; }
  main[data-view=cards] .card-top button { min-height: 30px; padding-inline: 9px; }
  main[data-view=cards] .readings { gap: 12px; grid-template-columns: minmax(0,1fr); }
  main[data-view=cards] .matchup { font-size: clamp(15px,4cqw,20px); }
  main[data-view=cards] .matchup :is(td,th) { padding-block: clamp(3px,.7vh,8px); }
  main[data-view=cards] .matchup thead th { letter-spacing: .04em; font-size: 12px; }
  main[data-view=cards] .matchup .comparison { font-size: .85em; }
  main[data-view=cards] .crossing, main[data-view=cards] .own-best { font-size: 13px; margin-top: 10px; }
  main[data-view=cards] .trace:not(:empty) { margin-top: 15px; padding-top: 12px; gap: 6px 10px; }
  main[data-view=cards] .trace > :first-child { color: var(--dim); width: 100%; }
  main[data-view=cards] .trace svg { flex: 1; height: clamp(42px,6.5vh,80px); }
  main[data-view=cards] .trace .end { width: 100%; display: block; text-align: right; }
  main[data-view=cards] .trace .edge { font-size: 16px; }
  main[data-view=cards] #detail .fact .v { font-size: clamp(17px,3cqw,24px); }
  main[data-view=cards] .sectors { margin-top: 20px; }
  main[data-view=cards] .sectors th { padding-block: 12px; }
  @container board (width < 625px) {
    main[data-view=cards] #detail-body { grid-auto-flow: row; }
    main[data-view=cards] .detail-head { gap: 5px; }
    main[data-view=cards] .choice button { min-width: 25px; padding: 2px; }
    main[data-view=cards] .choice select { font-size: 13px; padding-inline: 2px; }
  }
  @media (min-width: 1001px) and (max-height: 800px) {
    main[data-view=cards] #card-heading { margin-bottom: 10px; }
    main[data-view=cards] #detail-body { margin-top: 10px; }
    main[data-view=cards] .card-top { padding-bottom: 6px; }
    main[data-view=cards] .matchup :is(td,th) { padding-block: 4px; }
    main[data-view=cards] .detail-meta { margin-bottom: 7px; }
    main[data-view=cards] .trace:not(:empty) { padding-top: 8px; margin-top: 10px; }
  }
  @media (max-width: 1000px) {
    main[data-view=cards] #card-heading { display:none; }
    main[data-view=cards] .detail-head { position: sticky; top: -12px; background: #111820;
      z-index: 1; padding-block: 8px; }
    main[data-view=cards] #detail-body { margin-top: 6px; }
    main[data-view=cards] .matchup :is(td,th) { padding-block: 3px; }
    main[data-view=cards] .detail-meta { font-size: 13px; margin-bottom: 8px; }
  }
  @container card (width < 360px) {
    main[data-view=cards] .matchup { font-size: 14px; }
    main[data-view=cards] .detail-live b { font-size: 18px; }
    main[data-view=cards] .card-top { gap: 4px; }
    main[data-view=cards] .card-top button { padding-inline: 4px; }
  }
  #board .scroll { min-height: 100px; }
  @container board (max-width: 485px) {
    #board-hint { display: none; }
  }
  @container board (max-width: 600px) {
    #picks { grid-template-columns: 1fr; gap: 3px; }
    .pick { display: flex; justify-content: space-between; align-items: baseline; gap: 5px; }
    .pick-data { gap: 5px; flex: none; }
  }
  @container board (max-width: 390px) {
    .pick { padding-inline: 5px; }
    .pick-data, .pick-data b { font-size: 11px; }
  }
"""
)

HIGHLIGHT_SCRIPT = r"""
function gridLabel(r) {
  return say("grid", {pos:r.grid_pos}) + (r.grid_pos === r.pos ? "" : " · Δ " + signed(r.grid_pos - r.pos, 0));
}
function gridDelta(r) {
  if (!(r.grid_pos > 0 && r.pos > 0) || r.grid_pos === r.pos) return "";
  const places = r.grid_pos - r.pos;
  const label = esc(gridLabel(r));
  return `<span class="grid-delta ${places > 0 ? "up" : "down"}" title="${label}"`
    + ` aria-label="${label}">${signed(places, 0)}</span>`;
}

// A green sector in isolation does not mean the driver is up on a lap.
// Compare the timed prefix to the same part of one actual, complete lap.
function splitGain(r, baseline, count) {
  const ref = baseline?.best_lap_sectors_ms, current = r.current_sectors;
  if (!current?.length || current.length >= count || ref?.length !== count ||
      ref.some(ms => !(ms > 0)) || ref.reduce((a,b) => a+b, 0) !== baseline.best_ms ||
      current.some(s => !(s?.ms > 0))) return null;
  return current.reduce((sum, s, i) => sum + s.ms - ref[i], 0);
}

function improvingLaps(state) {
  const {mode, sectors} = state.session;
  if (!state.live || !sectors || (mode !== "practice" && mode !== "qualifying")) return [];
  const leader = mode === "qualifying" ? state.rows.find(row => row.pos === 1) : null;
  const picks = [];
  for (const r of state.rows) {
    if (!driverKey(r) || !r.current_sectors?.length || r.pit || r.finished ||
        r.events?.retired || r.events?.off_path) continue;
    const pb = splitGain(r, r, sectors), pole = splitGain(r, leader, sectors);
    if (pb < 0 || pole < 0) picks.push({r, pb, pole, n:r.current_sectors.length});
  }
  picks.sort((a,b) => Number(b.pole < 0) - Number(a.pole < 0)
    || b.n - a.n || (a.pole < 0 ? a.pole - b.pole : a.pb - b.pb) || a.r.pos - b.r.pos);
  return picks.slice(0, 3);
}

function pickDriver(r) {
  const name = esc(r.name);
  return `<button type="button" data-driver="${driverKey(r)}" aria-controls="rows track-map" title="${name}">${paintedName(r) || name}</button>`;
}

// Only report a battle while the two drivers still occupy adjacent places.
function* battlePairs(state) {
  if (!state.live || state.session.mode !== "race") return;
  for (const b of state.battles || []) {
    const index = state.rows.findIndex(row => driverKey(row) === b.rear);
    const front = state.rows[index - 1], rear = state.rows[index];
    if (!front || !b.front || !b.rear || driverKey(front) !== b.front ||
        !(front.pos > 0) || rear.pos !== front.pos + 1 || !Number.isFinite(b.gap_ms)) continue;
    const gap = rear.int_s == null ? "+" + (b.gap_ms / 1000).toFixed(3) : "≈ " + (b.gap_ms / 1000).toFixed(2);
    yield {front,rear,gap,change:b.change_ms};
  }
}

// A train's middle driver can be both the follower of one car and the
// front of the next pair. Keep the two roles independent of pick order.
function battleRows(state) {
  const fronts = new Set(), intervals = new Map();
  for (const {front,rear,gap,change} of battlePairs(state)) {
    fronts.add(driverKey(front));
    const pair = say("battles") + " · P" + front.pos + " " + front.name + " / P" + rear.pos + " " + rear.name;
    const label = pair + " · " + gap + " s" + (Number.isFinite(change) ? " · Δ " + signed(change / 1000, 3) + " s" : "");
    const delta = Number.isFinite(change)
      ? `<span class="battle-change ${tone(change, true, 0)}">Δ ${signed(change / 1000, 3)}</span>` : "";
    intervals.set(driverKey(rear), `<span class="battle-interval" role="group" aria-label="${esc(label)}"`
      + ` title="${esc(pair + "\n" + say("battle_info"))}">${gap}${delta}</span>`);
  }
  return {fronts, intervals};
}

function timedPicks(state) {
  return improvingLaps(state).map(({r,pole,pb,n}) => {
    const title = `<small>P${esc(r.pos)}</small>` + pickDriver(r);
    const split = esc(say("h_sector", {n}));
    const target = pole < 0 ? say("vs_pole") : say("vs_best");
    const delta = signed((pole < 0 ? pole : pb) / 1000, 3);
    const metrics = `<span>${split} · ${esc(target)}</span>`
      + `<b class="${pole < 0 ? "fastest" : "good"}">${delta} s</b>`;
    return {title, metrics};
  });
}

// Only practice and qualifying need a separate strip for improving laps.
function drawHighlights(state) {
  const picks = timedPicks(state);
  updateHidden($("highlights"),!picks.length);
  if (!picks.length) return;
  const label = $("highlight-title"), group = $("picks");
  const heading = say("improving");
  if (label.textContent !== heading) {
    label.textContent = heading;
    label.title = say("split_info");
  }
  if (!$("highlights").open) return;
  if (group.children.length !== picks.length)
    group.innerHTML = '<div class="pick"><div class="pick-top"></div><div class="pick-data"></div></div>'.repeat(picks.length);
  picks.forEach((p, i) => {
    updateMarkup(group.children[i].firstElementChild, p.title);
    updateMarkup(group.children[i].lastElementChild, p.metrics);
  });
}

function timingPoint([lap, sector]) {
  const line = sector ? say("h_sector", {n:sector}) : say("finish");
  return say("h_lap") + " " + lap + " · " + line;
}

function intervalTrace(state, r) {
  const data = r.trace;
  if (!state.live || state.session.mode !== "race" || r.pit || r.finished ||
      !(r.pos > 1) || !(data?.length >= 2)) return "";
  const values = data.map(p => p[2]);
  const low = Math.min(...values), high = Math.max(...values);
  // A few milliseconds of jitter must not fill the entire chart.
  const scale = 23 / Math.max(100, high - low);
  const points = data.map((p,i) => [5 + i * 140 / (data.length - 1), 17 - (p[2] - (high+low)/2)*scale]);
  const reading = p => (p[2]/1000).toFixed(3) + " s";
  const captions = data.map(p => timingPoint(p) + " · " + reading(p));
  const circles = points.map(([x,y],i) =>
    `<circle cx="${x}" cy="${y}" r="3"><title>${esc(captions[i])}</title></circle>`).join("");
  const change = (values.at(-1) - values.at(-2)) / 1000;
  const ahead = state.rows.find(row => row.pos === r.pos-1);
  const label = esc(say("trace", {pos:r.pos-1}))
    + (ahead?.name ? " · " + (paintedName(ahead) || esc(ahead.name)) : "");
  return `<span>${label}</span><span class="edge" title="${esc(captions[0])}">${reading(data[0])}</span>`
    + `<svg viewBox="0 0 150 34" role="img" aria-label="${esc(captions.join(", "))}">`
    + `<polyline points="${points.join(" ")}"/>${circles}</svg>`
    + `<span class="edge" title="${esc(captions.at(-1))}">${reading(data.at(-1))}</span>`
    + `<span class="end" title="${esc(say("battle_info"))}">${esc(timingPoint(data.at(-1)))} · `
    + `<b class="${tone(change,true,3)}">Δ ${signed(change,3)} s</b></span>`;
}

// A and B are independent of the white halo, map camera and local telemetry.
const slots = {A:null, B:null}, versusObserved = {A:true, B:true};
const sideClass = side => "side-" + side.toLowerCase();
const opposite = side => side === "A" ? "B" : "A";
const sideOf = id => id && slots.A?.id === id ? "A" : id && slots.B?.id === id ? "B" : null;
const cardNode = (kind,side) => $(kind + "-" + side.toLowerCase());

function chooseSide(state, side, car) {
  if (side !== "A" && side !== "B") return;
  const other = slots[opposite(side)];
  if (car && (!driverKey(car) || driverKey(car) === other?.id)) return;
  if (!car || slots[side]?.id !== driverKey(car)) versusObserved[side] = true;
  slots[side] = car ? driverRef(state,car) : null;
}

function comparisonBadge(id) {
  const side = sideOf(id);
  if (!side) return "";
  return `<span class="notice compare ${sideClass(side)}" title="${esc(say("h_driver"))} ${side}">${side}</span>`;
}

function references(state, side, car, other) {
  const obs = state.me && state.rows[state.me.row];
  const canCompare = !!(obs && obs !== car && obs !== other);
  const refs = [];
  if (other) refs.push({key:opposite(side),car:other});
  if (canCompare && versusObserved[side]) refs.push({key:"Obs",car:obs});
  return {refs,canCompare};
}

function comparedTime(ms, reference) {
  if (!(ms > 0 && reference > 0)) return "<td>—</td>";
  const dt = (ms - reference) / 1000;
  return `<td class="${tone(dt,true,3)}">${signed(dt,3)}</td>`;
}

function deltaLabel(side,key) {
  return `<span class="${sideClass(key)}" title="${side} − ${key}">Δ ${key}</span>`;
}

function comparedReadings(state,side,car,refs) {
  const fields = ["last_ms","pace_3_ms","best_ms"];
  const headings = [say("h_last"),say("me_pace"),say("h_best")];
  const row = (key,cells) => key === side
    ? `<tr><th scope="row" class="${sideClass(side)}">${side}</th>${cells}</tr>`
    : `<tr class="comparison"><th scope="row">${deltaLabel(side,key)}</th>${cells}</tr>`;
  const table = (title,labels,body) =>
    `<table class="matchup" aria-label="${esc(title)}"><thead><tr><th></th>`
      + labels.map(h => `<th scope="col">${esc(h)}</th>`).join("") + "</tr></thead><tbody>"
      + body + "</tbody></table>";
  const marks = {last_ms:lapClass(car), best_ms:bestClass(car)};
  const timing = table(say("head_to_head"),headings,
    row(side,fields.map(f => `<td${marks[f] ? ' class="'+marks[f]+'"' : ""}>${esc(lapTime(car[f]) || "—")}</td>`).join(""))
    + refs.map(ref => row(ref.key,fields.map(f => comparedTime(car[f],ref.car[f])).join(""))).join(""));
  const cols = Array.from({length:state.session.sectors || 0}, (_,i) => i);
  let splits = "";
  if (cols.length) {
    // Keep the latest split visible. Each delta uses a shared lap and
    // sector, which may be older than the reading in the first row.
    const own = cols.map(i => {
      const s = sectorOf(car,i);
      return `<td class="${markClass(s,car,i)}${sectorAge(car,i)}">${s ? (s.ms/1000).toFixed(3) : "—"}</td>`;
    }).join("");
    const differences = refs.map(ref => {
      const parts = comparisonSectors(state,car,ref.car);
      return row(ref.key,cols.map(i => {
        if (!parts?.[i]) return "<td>—</td>";
        const {value,ref:base,delta} = parts[i];
        const older = value !== sectorOf(car,i) || base !== sectorOf(ref.car,i);
        const dim = older ? " previous-sector" : sectorAge(car,i) || sectorAge(ref.car,i);
        const text = (value.ms/1000).toFixed(3) + " − " + (base.ms/1000).toFixed(3) + " s";
        return `<td title="${text}" class="${tone(delta,true,3)}${dim}">${signed(delta,3)}</td>`;
      }).join(""));
    }).join("");
    splits = table(say("me_sectors"),cols.map(i=>say("h_sector",{n:i+1})),row(side,own)+differences);
  }
  const points = refs.map(ref => {
    const point = commonPoint(state,car,ref.car,refs.length > 1);
    return point ? `<span>${deltaLabel(side,ref.key)} ${esc(point)}</span>` : "";
  }).join("");
  return `<div class="readings">${timing}${splits}</div>`
    + (points ? `<div class="crossing">${points}</div>` : "");
}

function drawSpeed(state, side, car, refs) {
  const kmh = r => state.live && Number.isFinite(r.speed_kmh) && r.speed_kmh >= 0 ? Math.round(r.speed_kmh) : null;
  const speed = kmh(car);
  const changes = refs.map(ref => {
    const other = kmh(ref.car);
    const diff = speed != null && other != null ? signed(speed-other,0) : "—";
    return `<small>${deltaLabel(side,ref.key)} ${diff}</small>`;
  }).join("");
  updateMarkup(cardNode("speed",side),`<b>${speed ?? "—"} <small>km/h</small></b>`+changes);
}

function commonPoint(state, r, other, compact = false) {
  const eligible = car => car.checkpoint && !car.pit && !car.events?.retired && !car.events?.off_path;
  if (!state.live || state.session.mode !== "race" || !eligible(r) || !eligible(other)) return "";
  const clocks = c => [c.checkpoint,...(c.prior_clocks || []).slice().reverse()];
  const refs = clocks(other);
  for (const point of clocks(r)) {
    const match = refs.find(p => p[0] === point[0] && p[1] === point[1]);
    if (match) {
      const mark = compact
        ? (T.lang === "es" ? "V" : "L") + point[0] + " " + (point[1] ? "S" + point[1] : say("finish"))
        : say("common_point", {point:timingPoint(point)});
      return mark + " · " + signed((point[2]-match[2])/1000,3) + " s";
    }
  }
  return "";
}

let workspace = null;
const compactScreen = () => matchMedia("(max-width: 1000px)").matches;
function mapHidden() {
  return workspace && (workspace.dataset.fullscreen === "true" || workspace.dataset.view === "cards" ||
    (compactScreen() && !["map","broadcast"].includes(workspace.dataset.view)));
}
function setView(view) {
  if (!workspace) return;
  workspace.dataset.view = view;
  broadcast?.viewChanged();
  for (const button of $("views").querySelectorAll("button"))
    button.setAttribute("aria-pressed", String(button.dataset.view === view));
  workspace.scrollTop = 0;
  if (view === "cards") $("detail").scrollTop = 0;
  if (last) draw();
}
// Preserve native controls and keyboard focus while speeds and times change.
// Keep the original driver identities while a menu is open.
const selectorRefs = new WeakMap();
const colourOptions = !!globalThis.CSS?.supports?.("appearance: base-select")
  && CSS.supports("selector(::picker(select))") && CSS.supports("selector(select:open)");
function syncSelector(state, select, current, other, empty = "—", cars = state.rows) {
  const value = current ? String(current.id) : "";
  if ((colourOptions || document.activeElement === select) && selectorRefs.has(select)
      && (!CSS.supports("selector(select:open)") || select.matches(":open"))) return;
  const rows = cars.filter(driverKey);
  // A timing tick replaces every row, but rarely changes the selector.
  // Compare just the displayed fields before formatting every coloured name.
  const {epoch,track,mode} = state.session;
  const key = JSON.stringify([epoch,track,mode,empty,other?.id,
    rows.map(({plid,pos,name,name_runs}) => colourOptions ? [plid,pos,name,name_runs] : [plid,pos,name])]);
  const saved = selectorRefs.get(select);
  if (saved?.key !== key
      || rows.some(r => r.lap != null && r.lap < saved.refs.get(driverKey(r))?.lap)) {
    const options = `<option value="">${esc(empty)}</option>` + rows.map(r => {
      const id = driverKey(r), pos = r.pos ? "P" + esc(r.pos) + " " : "";
      const name = (colourOptions && paintedName(r)) || esc(r.name);
      const text = colourOptions ? "<span>" + pos + name + "</span>" : pos + name;
      return `<option value="${id}"${id === other?.id ? " disabled" : ""}>${text}</option>`;
    }).join("");
    updateMarkup(select,options);
    const refs = new Map(rows.map(r => [driverKey(r),driverRef(state,r)]));
    selectorRefs.set(select,{key,refs});
  }
  else for (const r of rows) {
    if (r.lap != null) saved.refs.get(driverKey(r)).lap = r.lap;
  }
  if (select.value !== value) select.value = value;
  const caption = select.nextElementSibling;
  if (caption?.classList.contains("driver-caption")) {
    const driver = current && rows.find(row => driverKey(row) === current.id);
    // Keep timing marks outside the native picker and off the two camera selectors.
    const card = select.id === "pair-a" || select.id === "pair-b";
    const name = paintedName(driver) || (card && driver ? esc(driver.name) : "");
    const place = driver?.pos ? (card ? timingPlace(state,driver,true) : "P" + esc(driver.pos)) : "";
    updateMarkup(caption, name && ((place ? place + " " : "") + name));
  }
}
function selectedCar(state,select) {
  const ref = selectorRefs.get(select)?.refs.get(Number(select.value));
  return matchDriverRef(state,ref);
}
function pressed(button,on) {
  if (button.getAttribute("aria-pressed") !== String(on)) button.setAttribute("aria-pressed",String(on));
}
function syncComparison(state, picked) {
  const cars = {A:matchDriverRef(state,slots.A), B:matchDriverRef(state,slots.B)};
  const active = sideOf(picked && driverKey(picked));
  const view = workspace?.dataset.view;
  updateHidden($("detail"),!state.rows.length && view !== "cards");
  updateHidden($("cards-intro"),!!(cars.A || cars.B));
  const intro = state.rows.length ? say("card_tip") : say("waiting");
  updateText($("cards-intro"),intro);
  const detailed = !workspace || view === "cards";
  for (const side of "AB") {
    const car = cars[side], other = opposite(side);
    const select = cardNode("pair",side);
    syncSelector(state,select,slots[side],slots[other],say("h_driver") + " " + side);
    updateDisabled(select,!state.live);
    const target = cardNode("activate",side);
    updateDisabled(target,!car);
    pressed(target,active === side);
    updateHidden(cardNode("card",side),!car);
    const toggle = cardNode("obs",side);
    if (!car) {
      updateHidden(toggle,true);
      for (const id of ["body","speed","trace","status","brief"]) updateMarkup(cardNode(id,side),"");
      continue;
    }
    const {refs,canCompare} = references(state,side,car,cars[other]);
    updateHidden(toggle,!canCompare);
    pressed(toggle,versusObserved[side]);
    drawSpeed(state,side,car,detailed ? refs : []);
    updateMarkup(cardNode("status",side),penaltyBadge(car));
    if (!detailed) {
      const summary = timingFact(say("h_last"), lapTime(car.last_ms), lapClass(car))
        + timingFact(say("me_pace"), lapTime(car.pace_3_ms));
      updateMarkup(cardNode("brief",side),summary);
      continue;
    }
    updateMarkup(cardNode("body",side),driverDetails(state,car,side,refs));
    updateMarkup(cardNode("trace",side),intervalTrace(state,car));
  }
}
function setupWorkspace() {
  workspace = document.querySelector("main");
  $("brand-label").textContent = say("observer");
  $("views").setAttribute("aria-label",say("observer"));
  $("view-map").textContent = say("map_view");
  $("overview-text").textContent = say("overview");
  $("view-cards").textContent = $("cards-title").textContent = $("open-cards").textContent = say("cards");
  $("cards-tip").textContent = say("card_help");
  $("view-driver").textContent = $("open-driver").textContent = say("engineer");
  for (const side of "AB") {
    const select = cardNode("pair",side), target = cardNode("activate",side);
    const toggle = cardNode("obs",side);
    const label = say("h_driver") + " " + side;
    select.setAttribute("aria-label",label);
    for (const [button,title] of [[target,say("activate_card",{side})],
                                 [toggle,say("compare_obs",{side})]]) {
      button.title = title;
      button.setAttribute("aria-label",title);
    }
    cardNode("speed",side).title = say("me_speed");
    select.addEventListener("change", () => {
      if (!last) return;
      const state = currentState(), car = selectedCar(state,select);
      if (state.live && (!select.value || car)) chooseSide(state,side,car);
      draw();
    });
    target.addEventListener("click", () => {
      if (slots[side]) inspectDriver(slots[side].id);
    });
    toggle.addEventListener("click", () => {
      versusObserved[side] = !versusObserved[side];
      draw();
    });
  }
  $("open-cards").addEventListener("click", () => setView("cards"));
  $("open-driver").addEventListener("click", () => setView("driver"));
  $("views").addEventListener("click", e => {
    const button = e.target.closest("button[data-view]");
    if (button && !button.disabled) setView(button.dataset.view);
  });
}

function logItem(entry) {
  const time = lapTime(entry.value);
  const penalty = entry.value;
  let text, style = "";
  switch (entry.kind) {
    case "fastest":
      style = "fastest";
      text = last?.session?.mode === "qualifying" ? say("log_pole",{time})
        : last?.session?.mode === "practice" ? say("log_practice",{time}) : say("log_fastest",{time});
      break;
    case "best": text = say("log_best",{time}); style = "done"; break;
    case "lap": text = say("log_lap",{time}); break;
    case "split":
      text = say("log_split",{sector:entry.sector,time:(entry.value / 1000).toFixed(3)});
      break;
    case "leader": text = say("log_leader"); style = "leader"; break;
    case "pit": text = say("log_pit"); break;
    case "pit_exit": text = say("log_pit_exit"); break;
    case "stop": text = say("log_stop",{number:entry.value}); break;
    case "penalty": text = say("log_penalty",{penalty}); style = "sanction"; break;
    case "penalty_clear": text = say("log_penalty_clear",{penalty}); break;
    case "repairing": text = say("log_repairing"); style = "repair"; break;
    case "repaired": text = say("log_repaired"); style = "done"; break;
    case "retired": text = say("log_retired"); style = "incident"; break;
    case "off_path": text = say("log_off_path"); style = "sanction"; break;
    case "blue": text = say("log_blue"); style = "leader"; break;
    case "blue_clear": text = say("log_blue_clear"); break;
    case "yellow": text = say("log_yellow"); style = "caution"; break;
    case "yellow_clear": text = say("log_yellow_clear"); break;
    case "finish":
      text = entry.value > 0 ? say("log_finish_pos",{pos:entry.value}) : say("log_finish");
      style = "done"; break;
    case "wall": text = say("log_wall"); style = "incident"; break;
    case "object":
    case "contact":
      text = entry.kind === "contact" ? say("log_contact") : say("log_object");
      if (entry.impact) text += " · " + say("impact_" + entry.impact);
      if (Number.isFinite(entry.closing_kmh)) {
        const speed = entry.closing_kmh.toFixed(1);
        text += " · " + say("log_closing",{speed:T.lang === "es" ? speed.replace(".",",") : speed});
      }
      style = entry.impact === "light" ? "" : "incident";
      break;
    default: return "";
  }
  if (entry.zones?.length) text += " · " + entry.zones.map(z=>say("zone_"+z)).join(", ");
  const lap = entry.lap > 0 ? say("h_lap") + " " + entry.lap : "—";
  return `<li><small>${esc(lap)}</small><span><b>${paintedName(entry) || esc(entry.name)}</b> `
    + `<strong class="${style}">${esc(text)}</strong></span>${broadcast?.cue(entry) || ""}</li>`;
}

// Do not transfer a growing event list ten times a second. A slow or
// failed log request is independent of the timing and map polls.
let logRevision = null, loadingLog = null, logRetry = 0, logSession = null;
let logEntries = [];
function resetLog() {
  loadingLog?.abort();
  loadingLog = logRevision = logSession = null;
  logRetry = 0;
  logEntries = [];
}
function renderLog() {
  const keyOnly = $("log-key").checked;
  const pictures = broadcast?.entries() ?? logEntries;
  const entries = keyOnly ? pictures.filter(e=>e.kind !== "lap" && e.kind !== "split") : pictures;
  const empty = keyOnly && pictures.length ? say("log_no_key") : say("log_empty");
  updateMarkup($("session-log"),entries.map(logItem).join("") || `<li><span>${esc(empty)}</span></li>`);
}
async function syncLog(revision) {
  const log = $("session-log");
  // A new timeline must not display the previous race's events while
  // waiting for its own list, even when both races use the same circuit.
  const s = last?.session, old = logSession;
  if (s && old && (s.epoch !== old.epoch || s.track !== old.track || s.mode !== old.mode
      || !!s.replay !== !!old.replay || (s.replay && Number.isFinite(s.replay_ms)
      && Number.isFinite(old.replay_ms) && s.replay_ms < old.replay_ms))) {
    resetLog();
    renderLog();
  }
  logSession = s;
  if (loadingLog || logRevision === revision || Date.now() < logRetry) return;
  if (mapHidden() && !broadcast?.needsLog?.()) return;
  const empty = label => `<li><span>${esc(label)}</span></li>`;
  if (!revision) {
    logEntries = [];
    renderLog();
    logRevision = revision;
    return;
  }
  const request = loadingLog = new AbortController();
  try {
    const result = await json("events.json",request);
    if (request !== loadingLog) return;
    broadcast?.attachLog?.(result.revision,result.events);
    if (result.revision !== last?.event_revision) return;
    logEntries = result.events;
    logRevision = result.revision;
    renderLog();
  } catch {
    if (request !== loadingLog) return;
    logEntries = [];
    updateMarkup(log, empty(say("log_failed")));
    logRevision = null;
    logRetry = Date.now() + 2000;
  } finally { if (request === loadingLog) loadingLog = null; }
}

function setupHighlights() {
  $("log-label").textContent = say("log");
  $("log-key-label").textContent = say("log_key");
  $("log-key").addEventListener("change", () => {
    renderLog();
    $("session-log").scrollTop = 0;
  });
  $("picks").addEventListener("click", e => {
    const button = e.target.closest("button[data-driver]");
    if (last && button) inspectDriver(Number(button.dataset.driver));
  });
}
"""
