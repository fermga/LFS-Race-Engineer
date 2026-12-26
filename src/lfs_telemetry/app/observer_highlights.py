"""Session highlights, marked drivers, views and event history for the Observer page.

Inline assets ship with the application and require no additional web dependencies.
"""

# Cards, standings badges and the spectator canvas share one palette.
PAIR_COLOURS = {"A": "#4d95ff", "B": "#fc47d9", "C": "#28defe", "D": "#c89cff"}
_PAIR_STYLE = "".join(
    f"  .side-{side.lower()} {{ --pair-color: {colour}; }}\n"
    for side, colour in PAIR_COLOURS.items()
)

HIGHLIGHT_STYLE = (
    _PAIR_STYLE
    + r"""
  #history { flex: none; border-top: 1px solid var(--line); }
  .history-head { display: flex; padding: 8px var(--pad); align-items: center; gap: 8px;
    background: var(--tile); font-size: 12px; color: var(--dim); }
  .history-head svg { color: var(--accent); }
  #log-label { color: var(--text); margin: 0; font: 650 12px var(--title-font); text-transform: uppercase;
    letter-spacing: .06em; }
  .history-head label { margin-left: auto; cursor: pointer; display: inline-flex; gap: 6px; align-items: center; }
  #log-key { margin: 0; accent-color: var(--me); }
  #session-log { margin: 0; max-height: clamp(54px,19cqh,188px); overflow: auto; overscroll-behavior: contain;
    padding: 0 12px; list-style: none; font-size: 13px; }
  #session-log li { display: grid; align-items: baseline; gap: 8px; padding: 5px 0;
    grid-template-columns: auto minmax(0,1fr); overflow-wrap: anywhere; }
  @container map (height < 405px) {
    .history-head { padding-block: 4px; }
    #session-log { font-size: 12px; max-height: 54px; }
  }
  #session-log li + li { border-top: 1px solid var(--line); }
  #session-log li:only-child:has(>span:only-child) { display: block; color: var(--dim); }
  #session-log small { display: inline-block; font: 600 12px/1.45 var(--font); color: var(--dim);
    white-space: nowrap; padding: 1px 5px; background: var(--tile); border-radius: 4px; }
  #session-log b { font-weight: 600; }
  #session-log strong { font-weight: 400; color: var(--text); }
  #session-log .leader { color: var(--me); }
  #session-log .handover { color: var(--accent); font-weight: 600; }
  #session-log .repair { color: var(--repair); }
  #session-log .caution { color: var(--yellow); }
  #session-log .fastest { color: var(--purple); }
  #session-log .incident { color: var(--impact); }
  #session-log .object { color: var(--object); }
  #session-log .wall { color: var(--wall); }
  #session-log .off-course { color: var(--off-course); }
  #session-log .retired { color: var(--retired); }
  #session-log .blue { color: var(--blue-flag); }
  #session-log .sanction { color: var(--penalty); }
  #session-log .done { color: var(--good); }
  #highlights { flex: none; border-bottom: 1px solid var(--line); background: var(--panel); }
  #highlight-title { cursor: pointer; color: var(--me); font-size: 12px; font-weight: 600;
    padding: 5px 12px; letter-spacing: .04em; text-transform: uppercase; }
  #picks { display: grid; grid-template-columns: repeat(auto-fit, minmax(0, 1fr)); gap: 6px;
    padding: 0 9px 7px; }
  .pick { min-width: 0; background: var(--tile); border-left: 2px solid var(--accent);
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
  /* The four fixed map colours need a dark backdrop or dark lettering in either mode. */
  :root { --pair-ink: #0b1119; }
  .notice.compare { color: var(--pair-color); background: var(--pair-ink); border-color: currentColor;
    justify-content: center; min-width: 18px; font: 700 12px var(--figures); }
  .follow-choice { display: flex; flex: 0 1 300px; align-items: center; min-width: 0; gap: 5px;
    margin-left: auto; margin-block: -5px; }
  #follow-label { text-transform: none; letter-spacing: normal; color: var(--dim); }
  .follow-choice select { flex: 1; width: 0; min-width: 0; color: var(--text);
    background: var(--field); border: 1px solid var(--outline); border-radius: 5px; cursor: pointer;
    font: 600 13px var(--font); padding: 3px 4px; min-height: 28px; text-overflow: ellipsis; }
  select:is(:hover,:focus-visible) { border-color: var(--me); }
  @container map (width < 428px) {
    #map h2 { gap: 5px; padding-inline: 8px; }
    #h-map { display:none; }
    .follow-choice { flex: 1; }
  }
  @media (pointer:coarse) {
    .follow-choice select { min-height: 34px; }
  }
  /* The drivers marked A to D, on one set of cards: under the standings, below
     the enlarged picture and beside the car that the engineer observes. Every
     reading of the standings sits below its name, in groups of three. */
  #detail, .tracking { container: tracking / inline-size; }
  #detail { padding: 8px; }
  .tracking { grid-area: tracked; }
  .tracking #tracked-cards { margin-top: 8px; }
  #tracking-hint { margin: 7px 0 0; color: var(--dim); font-size: 13px; }
  #tracked-cards { display: grid; gap: 8px; }
  #tracked-cards article { min-width: 0; container: card / inline-size; padding: 4px 7px 6px;
    background: var(--tile); border-top: 2px solid var(--pair-color); border-radius: 6px;
    cursor: pointer; -webkit-tap-highlight-color: transparent; }
  .tracking #tracked-cards article { background: var(--panel); }
  .card-top { display: flex; align-items: center; gap: 6px; }
  .card-top > span:empty { display: none; }
  .card-driver { display: flex; flex: 1; align-items: center; gap: 6px; min-width: 0; min-height: 28px;
    padding: 0; border: 0; background: none; color: inherit; text-align: left; cursor: inherit;
    font: 650 clamp(14px,6.8cqw,16px)/1.3 var(--font); }
  .card-side { display: grid; flex: none; place-items: center; width: 20px; height: 20px; border-radius: 5px;
    background: var(--pair-color); color: var(--pair-ink); font: 700 14px/1 var(--figures); }
  .card-driver .tracked-name { min-width: 0; overflow: hidden; white-space: nowrap; text-overflow: ellipsis; }
  @media (hover: hover) {
    #tracked-cards article:hover .tracked-name { text-decoration: underline; text-underline-offset: 3px; }
  }
  .card-speed { flex: none; font: 700 clamp(15px,8cqw,18px)/1.2 var(--figures); white-space: nowrap; }
  .card-speed small { font: 600 11px var(--font); color: var(--dim); }
  .card-data { display: grid; gap: 4px 18px; }
  .card-group { display: grid; grid-auto-flow: column; grid-auto-columns: minmax(0,1fr); gap: 4px; }
  #tracked-cards .fact { min-width: 0; padding: 0; border: 0; }
  #tracked-cards .k { overflow: hidden; color: var(--dim); font: 600 10px/1.35 var(--font);
    letter-spacing: 0; text-overflow: ellipsis; text-transform: uppercase; white-space: nowrap; }
  #tracked-cards .v { font: 650 clamp(12px,7.4cqw,16px)/1.25 var(--figures); }
  #tracked-cards .previous-sector:not(.pb,.fastest,.bad) { color: var(--dim); }
  #tracked-cards .good { color: var(--good); }
  #tracked-cards .bad { color: var(--bad); }
  .offline .card-speed { visibility: hidden; }
  .offline #highlights { display:none; }
  @container card (width < 196px) {
    .card-group { column-gap: 3px; }
    #tracked-cards .k { font-size: 10.5px; text-transform: none; }
  }
  @container tracking (width < 360px) {
    #tracked-cards article { padding-inline: 5px; }
  }
  @container card (width >= 560px) {
    .card-data { grid-auto-flow: column; grid-auto-columns: minmax(0,1fr); }
  }
  @container tracking (width >= 320px) {
    #tracked-cards:not([data-count="1"]) { grid-template-columns: repeat(2,minmax(0,1fr)); }
  }
  @container tracking (width >= 515px) {
    #tracked-cards[data-count="3"] { grid-template-columns: repeat(3,minmax(0,1fr)); }
  }
  @container tracking (width >= 690px) {
    #tracked-cards[data-count="4"] { grid-template-columns: repeat(4,minmax(0,1fr)); }
  }
  #board .scroll { min-height: 100px; }
  /* A narrow board has no room for the hint beside its title. In Overview it
     takes a line of its own until somebody is marked. */
  @container board (max-width: 485px) {
    #board-hint { display: none; }
    main[data-view=overview] #board:has(+ #detail[hidden]) h2 { flex-wrap: wrap; row-gap: 3px; }
    main[data-view=overview] #board:has(+ #detail[hidden]) #board-hint {
      display: block; order: 1; flex: 1 0 100%; margin: 0; }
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
    yield {front,rear,gap};
  }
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

// Tracked entries are independent of the white halo, map camera and local telemetry.
const slots = Object.fromEntries(comparisonSides.map(key => [key,null]));
const sideClass = side => "side-" + side.toLowerCase();
const sideOf = id => (id && comparisonSides.find(side => slots[side]?.id === id)) || null;
const cardNode = (kind,side) => $(kind + "-" + side.toLowerCase());

function chooseSide(state, side, car) {
  if (!comparisonSides.includes(side)) return;
  const id = car && driverKey(car), previous = sideOf(id);
  if (car && (!id || (previous && previous !== side))) return;
  slots[side] = car ? driverRef(state,car) : null;
}

function comparisonBadge(id) {
  const side = sideOf(id);
  if (!side) return "";
  return `<span class="notice compare ${sideClass(side)}" title="${esc(say("h_driver"))} ${side}">${side}</span>`;
}

function speedReading(state, car) {
  const known = state.live && Number.isFinite(car.speed_kmh) && car.speed_kmh >= 0;
  return `${esc(known ? Math.round(car.speed_kmh) : "—")} <small>km/h</small>`;
}
const trackedName = (state, car) =>
  (car.pos ? timingPlace(state,car,true) + " " : "") + (paintedName(car) || esc(car.name));

// Three groups of three: where the driver is, the pace and the sectors. A timed
// session has no interval on the road, so there the attempt in progress takes
// its place, against the driver's own best lap.
function cardReadings(state, r) {
  const read = timingReadings(state,r), count = state.session.sectors || 0;
  const race = state.session.mode === "race";
  const group = facts => '<div class="card-group">' + facts.join("") + "</div>";
  const fact = (label,[value,mark]) => timingFact(say(label),value,mark);
  const split = r.current_sectors?.length || 0, gain = split ? splitGain(r,r,count) : null;
  const attempt = timingFact("Δ" + (split ? " " + say("h_sector",{n:split}) : ""),
    gain == null ? "" : signed(gain/1000,3), gain == null ? "" : tone(gain,true,0));
  const place = [fact("h_lap",read.lap), fact(race ? "h_gap" : "h_diff",read.gap),
    race ? fact("h_int",read.int) : attempt];
  const pace = [fact("h_last",read.last), timingFact(say("me_pace"),lapTime(r.pace_3_ms)),
    fact("h_best",read.best)];
  const sectors = Array.from({length:count}, (_,i) =>
    timingFact(say("h_sector",{n:i+1}),...sectorReading(r,i)));
  return group(place) + group(pace) + (count ? group(sectors) : "");
}

// Replace the readings alone. A button that a redraw took away between the
// press and the release would lose the click.
function drawTracking(state) {
  let count = 0;
  for (const side of comparisonSides) {
    const car = matchDriverRef(state,slots[side]);
    updateHidden(cardNode("card",side),!car);
    updateMarkup(cardNode("name",side),car ? trackedName(state,car) : "");
    updateMarkup(cardNode("status",side),car ? standingsSignals(state,car) : "");
    updateMarkup(cardNode("speed",side),car ? speedReading(state,car) : "");
    updateMarkup(cardNode("body",side),car ? cardReadings(state,car) : "");
    pressed(cardNode("driver",side),!!car && slots[side].id === inspected?.id);
    if (car) count++;
  }
  const cards = $("tracked-cards");
  if (cards.dataset.count !== String(count)) cards.dataset.count = String(count);
  updateHidden($("detail"),!count);
  updateHidden($("tracking-hint"),count > 0);
}

let workspace = null;
const compactScreen = () => matchMedia("(max-width: 1000px)").matches;
function mapHidden() {
  return workspace && (workspace.dataset.fullscreen === "true" ||
    (compactScreen() && !["map","broadcast"].includes(workspace.dataset.view)));
}
// Overview is the same page for everybody: the standings, the marked drivers,
// the picture and the circuit. The engineer adds the observed car. One thing at
// a time fits a small screen, and only there does the map need a tab.
const tabOffered = (view, observed) => view === "driver" ? observed : view !== "map" || compactScreen();
function syncTabs(observed) {
  let offered = 0;
  for (const tab of $("views").querySelectorAll("button")) {
    const shown = tabOffered(tab.dataset.view,observed);
    updateHidden(tab,!shown);
    if (shown) offered++;
  }
  updateHidden($("views"),offered < 2);
}
// The large map goes back to the view that it was opened from.
let mapReturn = "overview";
function showView(view) {
  const previous = workspace.dataset.view, large = view === "map";
  if (large && previous !== view) mapReturn = previous;
  workspace.dataset.view = view;
  const home = view === "driver" ? $("engineer-tracking") : $("detail"), cards = $("tracked-cards");
  if (cards.parentElement !== home) home.append(cards);
  for (const button of $("views").querySelectorAll("button"))
    pressed(button,button.dataset.view === view);
  $("map-expand").setAttribute("aria-expanded",String(large));
  updateText($("map-expand-label"),large ? say("bc_collapse") : say("bc_enlarge"));
}
function setView(view) {
  if (!workspace) return;
  showView(view);
  broadcast?.viewChanged();
  workspace.scrollTop = 0;
  if (last) draw();
}
// Preserve native controls and keyboard focus while speeds and times change.
// Keep the original driver identities while a menu is open.
const selectorRefs = new WeakMap();
const colourOptions = !!globalThis.CSS?.supports?.("appearance: base-select")
  && CSS.supports("selector(::picker(select))") && CSS.supports("selector(select:open)");
function syncSelector(state, select, current, empty, cars = state.rows) {
  const value = current ? String(current.id) : "";
  if ((colourOptions || document.activeElement === select) && selectorRefs.has(select)
      && (!CSS.supports("selector(select:open)") || select.matches(":open"))) return;
  const rows = cars.filter(driverKey);
  // A timing tick replaces every row, but rarely changes the selector.
  // Refresh driver references on a handover even if the labels stay identical.
  const {epoch,track,mode} = state.session;
  const key = JSON.stringify([epoch,track,mode,empty,
    rows.map(({plid,entry_id,handover,pos,name,name_runs}) =>
      [plid,entry_id,handover?.count,pos,name,colourOptions ? name_runs : null])]);
  const saved = selectorRefs.get(select);
  if (saved?.key !== key
      || rows.some(r => r.lap != null && r.lap < saved.refs.get(driverKey(r))?.lap)) {
    const options = `<option value="">${esc(empty)}</option>` + rows.map(r => {
      const id = driverKey(r), pos = r.pos ? "P" + esc(r.pos) + " " : "";
      const name = (colourOptions && paintedName(r)) || esc(r.name);
      const text = colourOptions ? "<span>" + pos + name + "</span>" : pos + name;
      return `<option value="${id}">${text}</option>`;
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
    const name = paintedName(driver), place = driver?.pos ? "P" + esc(driver.pos) : "";
    updateMarkup(caption, name && ((place ? place + " " : "") + name));
  }
}
function selectedCar(state,select) {
  const ref = selectorRefs.get(select)?.refs.get(Number(select.value));
  // Never apply a choice made in an open native menu to a different driver.
  return matchDriverRef(state,ref,true);
}
function pressed(button,on) {
  if (button.getAttribute("aria-pressed") !== String(on)) button.setAttribute("aria-pressed",String(on));
}
// A finger has no right button. Android sends its own request for a menu, but
// iOS sends none: holding a driver opens the same options on both.
const HOLD_MS = 500;
function onHold(node, open) {
  let hold = null, opened = false;
  const cancel = () => { clearTimeout(hold?.timer); hold = null; };
  node.addEventListener("pointerdown", e => {
    cancel();
    opened = false;
    if (e.pointerType !== "touch" || !e.isPrimary) return;
    const {clientX,clientY,target} = e;
    hold = {clientX,clientY,timer:setTimeout(() => {
      hold = null;
      opened = true;
      open({clientX,clientY,target,preventDefault() {}});
    },HOLD_MS)};
  });
  node.addEventListener("pointermove", e => {
    if (hold && Math.hypot(e.clientX-hold.clientX,e.clientY-hold.clientY) > 10) cancel();
  });
  for (const type of ["pointerup","pointercancel","contextmenu"]) node.addEventListener(type,cancel);
  // Lifting the finger must not also press what is under it.
  node.addEventListener("touchend", e => {
    if (opened && e.cancelable) e.preventDefault();
    opened = false;
  },{passive:false});
}
function setupWorkspace() {
  workspace = document.querySelector("main");
  $("brand-label").textContent = say("observer");
  $("views").setAttribute("aria-label",say("observer"));
  $("view-map").textContent = say("map_view");
  $("overview-text").textContent = say("overview");
  $("view-driver").textContent = say("engineer");
  $("h-tracking").textContent = say("cards");
  $("detail").setAttribute("aria-label",say("cards"));
  $("tracking-hint").textContent = say("tracking_hint",{view:say("overview")});
  for (const side of comparisonSides) {
    cardNode("card",side).setAttribute("aria-label",say("h_driver") + " " + side);
    cardNode("speed",side).title = say("me_speed");
  }
  // A card answers like the row of its driver in the standings, anywhere on it.
  const cards = $("tracked-cards"), sideAt = e => e.target.closest("article")?.dataset.side;
  const options = e => {
    const side = sideAt(e);
    if (slots[side]) openDriverMenu(e,slots[side],cardNode("driver",side));
  };
  cards.addEventListener("click", e => {
    const ref = slots[sideAt(e)];
    if (ref) toggleDriver(ref.id);
  });
  cards.addEventListener("contextmenu",options);
  onHold(cards,options);
  $("map-expand").addEventListener("click", () =>
    setView(workspace.dataset.view === "map" ? mapReturn : "map"));
  $("views").addEventListener("click", e => {
    const button = e.target.closest("button[data-view]");
    if (button) setView(button.dataset.view);
  });
  showView("overview");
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
    case "handover": text = say("handover"); style = "handover"; break;
    case "pit": text = say("log_pit"); break;
    case "pit_exit": text = say("log_pit_exit"); break;
    case "stop": text = say("log_stop",{number:entry.value}); break;
    case "penalty": text = say("log_penalty",{penalty}); style = "sanction"; break;
    case "penalty_clear": text = say("log_penalty_clear",{penalty}); break;
    case "repairing": text = say("log_repairing"); style = "repair"; break;
    case "repaired": text = say("log_repaired"); style = "done"; break;
    case "retired": text = say("log_retired"); style = "retired"; break;
    case "off_path": text = say("log_off_path"); style = "off-course"; break;
    case "blue": text = say("log_blue"); style = "blue"; break;
    case "blue_clear": text = say("log_blue_clear"); break;
    case "yellow": text = say("log_yellow"); style = "caution"; break;
    case "yellow_clear": text = say("log_yellow_clear"); break;
    case "finish":
      text = entry.value > 0 ? say("log_finish_pos",{pos:entry.value}) : say("log_finish");
      style = "done"; break;
    case "wall": text = say("log_wall"); style = "wall"; break;
    case "object":
    case "contact":
      text = entry.kind === "contact" ? say("log_contact") : say("log_object");
      if (entry.impact) text += " · " + say("impact_" + entry.impact);
      if (Number.isFinite(entry.closing_kmh)) {
        const speed = entry.closing_kmh.toFixed(1);
        text += " · " + say("log_closing",{speed:decimal(speed)});
      }
      style = entry.kind === "object" && entry.impact !== "strong" ? "object" : "incident";
      break;
    default: return "";
  }
  if (entry.zones?.length) text += " · " + entry.zones.map(z=>say("zone_"+z)).join(", ");
  const lap = entry.lap > 0 ? lapLabel(entry.lap) : "—";
  const action = `<strong class="${style}">${esc(text)}</strong>`;
  const line = entry.kind === "handover"
    ? action + " · " + handoverNames(entry,entry)
    : `<b>${paintedName(entry) || esc(entry.name)}</b> ` + action;
  return `<li><small>${esc(lap)}</small><span>${line}</span>${broadcast?.cue(entry) || ""}</li>`;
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
    if (last && button) toggleDriver(Number(button.dataset.driver));
  });
}
"""
