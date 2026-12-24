"""The engineer's optional pit instructions. LFS retains the final say on each setting."""

from __future__ import annotations

# These labels belong to the browser. The commands themselves are language-independent.
_LABELS = {
    "title": ("Next stop", "Próxima parada"),
    "last": ("Last stop", "Última parada"),
    "stopped": ("Stationary", "Detenido"),
    "completed_laps": ("Laps completed", "Vueltas completadas"),
    "exit_range": ("Pit exit range", "Autonomía al salir"),
    "kept": ("Kept", "Conservada"),
    "refuelled": ("Refuelled", "Repostaje"),
    "setup": ("Setup adjusted", "Reglaje ajustado"),
    "repairs": ("Repairs", "Reparaciones"),
    "partial": ("Service details unavailable", "Sin detalle de los trabajos"),
    "hint": (
        "Leave fields blank to keep the driver’s settings. LFS applies the car’s limits.",
        "Los campos vacíos conservan los ajustes del piloto. LFS aplica los límites del coche.",
    ),
    "keep": ("Keep", "Sin cambios"),
    "fuel": ("Target range (laps)", "Autonomía al salir (vueltas)"),
    "fuel_hint": (
        "Enter the total laps you want after the stop. Use 0 for no refuelling.",
        "Indica las vueltas totales que quieres al salir. Usa 0 para no repostar.",
    ),
    "add": ("Fuel to add", "Repostaje"),
    "none": ("No refuelling", "Sin repostaje"),
    "update": (
        "The required fuel has changed. Review the new estimate.",
        "Ha cambiado el combustible necesario. Revisa la nueva previsión.",
    ),
    "full": (
        "The target exceeds the range of a full tank.",
        "La autonomía solicitada supera la de un depósito lleno.",
    ),
    "now": ("If stopping now", "Si paras ahora"),
    "range": ("After refuelling", "Tras repostar"),
    "distance": ("To the flag", "Hasta meta"),
    "laps_left": ("Laps left incl. this lap", "Quedan, incluida la actual"),
    "waiting": ("Waiting for fuel use data", "Esperando datos de consumo"),
    "tyres": ("When to change tyres", "Cuándo cambiar gomas"),
    "always": ("Always", "Siempre"),
    "never": ("Never", "Nunca"),
    "wear": ("By wear", "Por desgaste"),
    "threshold": ("Wear above (%)", "Desgaste superior al (%)"),
    "repair": ("Repair damage", "Reparar daños"),
    "yes": ("Yes", "Sí"),
    "no": ("No", "No"),
    "symmetric": ("Pressure and camber", "Presión y caída"),
    "linked": ("By axle", "Por eje"),
    "separate": ("By wheel", "Por rueda"),
    "split_hint": (
        "By axle can copy left settings to the right.",
        "Por eje puede copiar los ajustes de la izquierda a la derecha.",
    ),
    "front": ("Front", "Delante"),
    "rear": ("Rear", "Detrás"),
    "left": ("Left", "Izquierda"),
    "right": ("Right", "Derecha"),
    "front_compound": ("Front compound", "Compuesto delantero"),
    "rear_compound": ("Rear compound", "Compuesto trasero"),
    "pressure": ("Pressure (bar)", "Presión (bar)"),
    "camber": ("Camber (°)", "Caída (°)"),
    "front_wing": ("Front wing (°)", "Alerón delantero (°)"),
    "rear_wing": ("Rear wing (°)", "Alerón trasero (°)"),
    "reset": ("Clear draft", "Borrar borrador"),
    "cancel": ("Cancel setup changes", "Anular cambios de reglaje"),
    "cancel_note": (
        "Cancel pending setup changes, including the driver’s. LFS keeps the fuel and tyre wear instructions. Symmetry resets. Check repairs in F12.",
        "Se anulan los cambios de reglaje pendientes, incluidos los del piloto. LFS conserva el combustible y el umbral de desgaste. Se reinicia la simetría. Revisa la reparación en F12.",
    ),
    "review": ("Review changes", "Revisar cambios"),
    "edit": ("Back", "Volver"),
    "send": ("Confirm and send", "Confirmar y enviar"),
    "cancel_send": ("Confirm cancellation", "Confirmar anulación"),
    "empty": ("Choose at least one change.", "Elige al menos un cambio."),
    "invalid": ("Check the highlighted field.", "Revisa el campo marcado."),
    "invalid_fuel": (
        "Enter zero or more laps with up to one decimal.",
        "Indica cero o más vueltas con un decimal como máximo.",
    ),
    "invalid_wear": ("Enter a whole number from 1 to 99.", "Introduce un entero entre 1 y 99."),
    "invalid_pressure": (
        "Use 0.01 to 99.99 bar with up to two decimals.",
        "Usa de 0,01 a 99,99 bar con hasta dos decimales.",
    ),
    "invalid_camber": (
        "Use −4.5° to 4.5° with up to one decimal.",
        "Usa de −4,5° a 4,5° con un decimal como máximo.",
    ),
    "invalid_wing": (
        "Enter a whole number from −180° to 180°.",
        "Introduce un entero entre −180° y 180°.",
    ),
    "sending": ("Sending to LFS…", "Enviando a LFS…"),
    "cancelled": ("Cancellation sent.", "Cancelación enviada."),
    "adjusted": ("Adjusted by LFS", "Ajustado por LFS"),
    "missing": ("Unconfirmed", "Sin confirmar"),
    "sent": (
        "Sent to LFS. Check F12. This does not confirm the work was done.",
        "Enviado a LFS. Comprueba F12. El envío no confirma que se haya hecho el trabajo.",
    ),
    "rejected": (
        "Invalid instructions. Check the values.",
        "Orden incorrecta. Revisa los valores.",
    ),
    "busy": (
        "Unavailable now. Check the driver and session.",
        "No disponible ahora. Comprueba el piloto y la sesión.",
    ),
    "wait": ("Please wait before sending again.", "Espera antes de volver a enviar."),
    "unknown": (
        "Delivery unconfirmed. Check F12 before sending again.",
        "Envío sin confirmar. Comprueba F12 antes de volver a enviar.",
    ),
}


def pit_strings(language: str) -> dict[str, str]:
    """Labels for the Observer's existing strings document."""
    return {"f12_" + key: pair[1 if language == "es" else 0] for key, pair in _LABELS.items()}


PITS_PANEL = r"""
        <details id="engineer-pits" class="block" hidden>
          <summary>
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3v18m0-16c5-6 10 5 15-1v10c-5 5-10-6-15 0"/></svg>
            <span id="f12-title"></span>
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m6 9 6 6 6-6"/></svg>
          </summary>
          <p id="f12-status" role="status" aria-live="polite"></p>
          <ul id="f12-results" aria-live="polite"></ul>
          <fieldset id="f12-draft" disabled></fieldset>
          <div id="f12-projection"></div>
          <p id="f12-volume"></p>
          <div id="f12-review" hidden>
            <ul id="f12-order"></ul>
            <div class="pit-actions">
              <button type="button" id="f12-edit"></button>
              <button type="button" id="f12-send"></button>
            </div>
          </div>
        </details>
"""

PITS_STYLE = r"""
  main:not([data-view=driver]) #engineer-pits { display:none; }
  #me #engineer-pits { grid-column:1/-1; order:3; padding-block:4px;
    border:1px solid #41627e; font:600 14px/1.35 var(--font); color:var(--text); }
  #me #engineer-pits[open] { padding-bottom:12px; }
  .last-stop { grid-column:1/-1; order:2; font-size:13px; color:var(--dim); }
  .last-stop h3 { flex-wrap:wrap; }
  .last-stop h3 strong, .last-stop .stop-fuel b { color:var(--text); font:650 16px/1.3 var(--figures);
    white-space:nowrap; margin-left:3px; }
  .last-stop .stop-fuel, .last-stop .stop-work { display:flex; align-items:center;
    flex-wrap:wrap; gap:5px 14px; margin-top:7px; }
  .last-stop .stop-fuel .fuel-margin { margin:0; }
  .last-stop .stop-tyres { display:grid; grid-template-columns:repeat(4,minmax(0,1fr));
    gap:5px; margin-top:7px; }
  .last-stop .stop-tyres > span { display:flex; align-items:center; gap:6px; flex-wrap:wrap;
    padding:6px 9px; background:var(--panel); border-radius:6px; justify-content:space-between; }
  .last-stop .stop-work > span { display:inline-flex; align-items:center; gap:5px; }
  @container (max-width:570px) {
    .last-stop .stop-tyres { grid-template-columns:repeat(2,minmax(0,1fr)); }
  }
  #engineer-pits summary { display:flex; align-items:center; gap:9px; cursor:pointer;
    min-height:var(--control); color:var(--me); font:650 14px/1.4 var(--font); }
  #engineer-pits summary::-webkit-details-marker { display:none; }
  #engineer-pits summary svg:last-child { margin-left:auto; }
  #engineer-pits[open] summary svg:last-child { transform:rotate(180deg); }
  #engineer-pits summary:hover { color:var(--text); }
  #engineer-pits :is(summary,button,input,select):focus-visible {
    outline:2px solid var(--accent); outline-offset:2px; }
  #engineer-pits fieldset { border:0; margin:0; min-width:0; padding:0; }
  #engineer-pits .pit-wheel { display:grid; gap:6px; align-items:center;
    grid-template-columns:1.15fr 1fr 1fr; margin-top:5px; font-size:12px; }
  #engineer-pits .wheel-id { display:inline-block; min-width:28px; text-align:center;
    background:var(--panel); border:1px solid var(--line); border-radius:4px; padding:3px; margin-right:6px; }
  #engineer-pits .pit-wheel > span { min-width:0; overflow-wrap:anywhere; }
  #engineer-pits .pit-wheel label span { position:absolute; width:1px; height:1px;
    overflow:hidden; clip-path:inset(50%); }
  #engineer-pits .pit-wheel-title { color:var(--dim); }
  #engineer-pits :is(#f12-symmetric-field,#f12-tyres-group,#f12-wings) {
    padding-top:9px; margin-top:10px; border-top:1px solid var(--line); }
  #engineer-pits #f12-symmetric-field { grid-template-columns:1fr minmax(124px,auto); align-items:center; }
  #engineer-pits #f12-symmetric-field span { color:var(--text); }
  #engineer-pits p { margin:7px 0; color:var(--dim); font-size:13px; font-weight:400; }
  #engineer-pits p:empty { display:none; }
  #f12-projection:not(:empty) { margin-top:10px; padding:8px 10px; background:var(--panel);
    border-radius:5px; border:1px solid var(--line); }
  #f12-projection .fuel { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(99px,100%),1fr));
    gap:6px; margin:0; }
  #f12-projection .fuel-margin { margin-top:6px; font-variant-numeric:tabular-nums; }
  #engineer-pits .pit-group { display:grid; gap:8px; margin:8px 0; grid-template-columns:repeat(2,minmax(0,1fr)); }
  #engineer-pits #f12-tyres-field:has(+ [hidden]) { grid-column:1/-1; }
  #engineer-pits label { display:grid; align-content:end; gap:5px; min-width:0; color:var(--dim); }
  #engineer-pits label > span { display:flex; align-items:center; gap:5px; }
  #engineer-pits :is(input,select,button) { color:var(--text); padding:7px 9px; min-height:var(--control);
    background:var(--panel); border:1px solid #49627c; border-radius:7px; font:600 14px var(--font); }
  #engineer-pits :is(input,select) { width:100%; min-width:0; }
  #engineer-pits input { font:650 16px var(--figures); }
  #engineer-pits :is(input,select)[aria-invalid=true] { border-color:var(--bad); }
  #engineer-pits button { cursor:pointer; }
  #engineer-pits button:disabled { opacity:.5; cursor:default; }
  #engineer-pits :is(#f12-prepare,#f12-send) { color:var(--bg); background:var(--accent); border-color:var(--accent); }
  #engineer-pits :is(#f12-cancel,#f12-send.cancel) { color:var(--yellow); background:#30281b; border-color:#806739; }
  #engineer-pits button:enabled:hover { border-color:currentColor; }
  #engineer-pits .pit-actions { display:flex; flex-wrap:wrap; gap:8px; justify-content:end; margin-top:12px; }
  #engineer-pits #f12-cancel { margin-inline-end:auto; }
  #engineer-pits ul { display:grid; gap:4px; margin:8px 0; padding:0; list-style:none; }
  #engineer-pits li { display:flex; justify-content:space-between; align-items:center; gap:8px; }
  #engineer-pits li b { color:var(--me); text-align:end; font:650 16px/1.35 var(--figures); }
  #engineer-pits #f12-status { font-weight:600; }
  #engineer-pits #f12-status.ok { color:var(--good); }
  #engineer-pits #f12-status.warn, #engineer-pits li.warn b { color:var(--yellow); }
  #engineer-pits ul:empty { display:none; }
  #engineer-pits #f12-results li { flex-wrap:wrap; }
  @container (min-width:600px) {
    #engineer-pits #f12-tyres-group { grid-template-columns:repeat(auto-fit,minmax(135px,1fr)); }
    #engineer-pits #f12-tyres-field:has(+ [hidden]) { grid-column:auto; }
  }
  @container (max-width:540px) {
    #engineer-pits :is(summary,input,select,button) { min-height:42px; }
    #engineer-pits select { font-size:16px; padding-inline:4px; }
    #engineer-pits .pit-actions button { flex:auto; }
    #engineer-pits #f12-cancel { flex-basis:100%; }
  }
  @container (max-width:380px) {
    #engineer-pits .wheel-name { display:none; }
    #engineer-pits .pit-wheel { grid-template-columns:54px minmax(0,1fr) minmax(0,1fr); }
  }
  @container (max-width:315px) {
    #engineer-pits .pit-group { grid-template-columns:minmax(0,1fr); }
  }
"""

PITS_JS = r"""
// A historical receipt is read-only. It outlives the grant for the next stop.
function lastStop(stop) {
  if (!Number.isInteger(stop?.time_ms) || stop.time_ms <= 0) return "";
  const number = Number.isInteger(stop.number) ? " · "+stop.number : "";
  const duration = decimal((stop.time_ms/1000).toFixed(3))+" s";
  let html = '<div class="block last-stop"><h3>'+esc(say("f12_last")+number)
    +'<span>'+esc(say("f12_stopped"))+' <strong>'+esc(duration)+'</strong></span></h3>';
  if (!Array.isArray(stop.zones)) return html+'<div>'+esc(say("f12_partial"))+'</div></div>';
  const facts = [];
  if (Number.isInteger(stop.laps_done)) facts.push(esc(say("f12_completed_laps"))+' <b>'+esc(stop.laps_done)+'</b>');
  if (Number.isFinite(stop.fuel_laps)) facts.push(esc(say("f12_exit_range"))+' <b>'+esc(fuelLaps(stop.fuel_laps))+'</b>');
  const finish = fuelFinish(stop.margin_laps);
  if (facts.length || finish) html += '<div class="stop-fuel">'+facts.map(f=>'<span>'+f+'</span>').join("")+finish+'</div>';
  if (stop.tyres) {
    html += '<div class="stop-tyres">'+WHEEL_CORNERS.map(corner=>{
      const tyre = stop.tyres[corner];
      const label = tyre === null ? esc(say("f12_kept")) : tyre ? '<b class="good">'+esc(tyre)+'</b>' : "—";
      return '<span><b class="wheel-id">'+corner+'</b>'+label+'</span>';
    }).join("")+'</div>';
  }
  const work = [];
  if (stop.refuel) work.push(esc(say("f12_refuelled")));
  if (stop.zones.length) work.push(notice("repaired",say("f12_repairs"))
    +esc(stop.zones.map(zone=>say("zone_"+zone)).join(", ")));
  if (stop.setup) work.push(esc(say("f12_setup")));
  if (work.length) html += '<div class="stop-work">'+work.map(w=>'<span>'+w+'</span>').join("")+'</div>';
  return html+'</div>';
}

function pitDriver(state) {
  const session = state?.session;
  const row = state?.me && state.rows?.[state.me.row];
  return state?.live === true && session && !session.replay && !session.waiting_driver
    && row && driverKey(row) && !row.pit && !row.finished && !row.events?.retired ? row : null;
}

// The host supplies a per-operator grant. Never put it in the DOM, a URL or storage.
const syncPits = (() => {
  let panel, shortcut, fields, draft, review, send, edit, status, litres;
  let owner = "", grant = "", blocked = "", seen = 0, timer = null;
  let current = null, lapsLeft = null, staged = null, pending = null, symmetryChosen = false;

  // Only the engineer column scrolls. A long form must keep its start in view.
  function reveal(first, last=first) {
    if (!panel.open || panel.hidden || workspace?.dataset.view !== "driver") return;
    const driver = $("driver"), view = driver.getBoundingClientRect();
    const rect = first.getBoundingClientRect();
    const top = rect.top-view.top-8;
    const bottom = Math.max(rect.bottom,last.getBoundingClientRect().bottom)-view.bottom+8;
    const shift = Math.min(top,Math.max(0,bottom));
    if (shift) driver.scrollTop += shift;
  }
  function fieldGroup(input) {
    return input.closest(".pit-wheel,.pit-group") || input.parentElement;
  }
  function mount() {
    panel = $("engineer-pits");
    shortcut = $("open-next-stop");
    draft = $("f12-draft"); review = $("f12-review"); status = $("f12-status");
    send = $("f12-send"); edit = $("f12-edit"); litres = $("f12-volume");
    fields = [];
    updateText($("f12-title"),say("f12_title"));
    updateText(edit,say("f12_edit"));
    const yesNo = {yes:say("f12_yes"),no:say("f12_no")};
    const compounds = {r1:"R1",r2:"R2",r3:"R3",r4:"R4",normal:"Road Normal",super:"Road Super",
      hybrid:"Hybrid",knobbly:"Knobbly"};
    const types = {always:say("f12_always"),never:say("f12_never"),wear:say("f12_wear")};
    const symmetry = {no:say("f12_separate"),yes:say("f12_linked")};
    function field(key,label,options=null,group="",axis="") {
      const id = "f12-"+key;
      const title = axis ? axis+" · "+label : label;
      fields.push({key,id,label:title,options,group});
      const icon = key === "repair" ? notice("repairing",label) : "";
      const input = options
        ? '<select id="'+id+'">'+(key==="symmetric" ? "" : '<option value="">'+esc(say("f12_keep"))+'</option>')
          + Object.entries(options).map(([v,text])=>'<option value="'+v+'">'+esc(text)+'</option>').join("")
          + '</select>'
        : '<input id="'+id+'" inputmode="'+(key==="wear" ? "numeric" : key==="fuel" || key.includes("pressure") ? "decimal" : "text")
          + '" autocomplete="off" placeholder="—">';
      return '<label id="'+id+'-field"><span>'+icon+esc(title)+'</span>'+input+'</label>';
    }
    function wheel(prefix,axis,side="",name="") {
      const group = side ? "wheel" : "axle", suffix = side ? " · "+name : "";
      const code = (prefix+side.slice(1)).toUpperCase();
      const position = side ? '<b class="wheel-id">'+code+'</b><span class="wheel-name">'+esc(axis+suffix)+'</span>'
        : esc(axis);
      return '<div class="pit-wheel"><span title="'+esc(axis+suffix)+'">'+position+'</span>'
        +field(prefix+"pressure"+side,say("f12_pressure")+suffix,null,group,axis)
        +field(prefix+"camber"+side,say("f12_camber")+suffix,null,group,axis)+'</div>';
    }
    function pair(key,axis) {
      return wheel(key,axis,"_l",say("f12_left"))+wheel(key,axis,"_r",say("f12_right"));
    }
    const front = say("f12_front"), rear = say("f12_rear");
    draft.innerHTML = '<p>'+esc(say("f12_hint"))+'</p><div class="pit-group">'
      +field("fuel",say("f12_fuel"))+field("repair",say("f12_repair"),yesNo)
      +'</div><p>'+esc(say("f12_fuel_hint"))+'</p>'
      +'<div class="pit-group" id="f12-tyres-group">'
      +field("tyres",say("f12_tyres"),types)+field("wear",say("f12_threshold"),null,"wear")
      +field("ftyre",say("f12_front_compound"),compounds)+field("rtyre",say("f12_rear_compound"),compounds)+'</div>'
      +field("symmetric",say("f12_symmetric"),symmetry)
      +'<p id="f12-copy">'+esc(say("f12_split_hint"))+'</p>'
      +'<div class="pit-wheel pit-wheel-title"><span></span><span>'+esc(say("f12_pressure"))
      +'</span><span>'+esc(say("f12_camber"))+'</span></div>'
      +'<div id="f12-wheels">'+pair("f",front)+pair("r",rear)+'</div>'
      +'<div id="f12-axles">'+wheel("f",front)+wheel("r",rear)+'</div>'
      +'<div class="pit-group" id="f12-wings">'
      +field("fwing",say("f12_front_wing"))+field("rwing",say("f12_rear_wing"))+'</div>'
      +'<div class="pit-actions" id="f12-draft-actions"><button type="button" id="f12-cancel">'+esc(say("f12_cancel"))+'</button>'
      +'<button type="button" id="f12-reset">'+esc(say("f12_reset"))+'</button>'
      +'<button type="button" id="f12-prepare">'+esc(say("f12_review"))+'</button></div>';
    for (const f of fields) {
      f.input = $(f.id);
      f.wrapper = $(f.id+"-field");
    }
    draft.addEventListener("input",change);
    draft.addEventListener("change",change);
    panel.addEventListener("toggle",() => reveal(panel));
    shortcut.onclick = () => {
      if (!ready() || panel.hidden) return;
      panel.open = true;
      panel.querySelector("summary").focus({preventScroll:true});
      reveal(panel);
    };
    $("f12-reset").onclick = () => reset();
    $("f12-prepare").onclick = () => prepare(false);
    $("f12-cancel").onclick = () => prepare(true);
    edit.onclick = () => {
      if (!ready() || !staged) return;
      editor();
      // Focus a group rather than an input so a phone keeps its keyboard closed.
      const first = fields.find(f => !f.input.disabled && f.input.value.trim()
        && (f.key !== "symmetric" || symmetryChosen));
      const group = first ? fieldGroup(first.input) : draft;
      group.tabIndex = -1;
      group.focus({preventScroll:true});
      reveal(group);
    };
    send.onclick = submit;
    window.addEventListener("pagehide",disablePits);
  }

  function message(text="",kind="",anchor=$("f12-results")) {
    if (status.nextElementSibling !== anchor) anchor.before(status);
    status.className = kind;
    updateText(status,text);
    if (text) reveal(status,anchor);
  }
  // LFS only accepts whole tank percentages. Keep the driver's measured burn
  // as the conversion factor, even when the tank capacity in litres is unknown.
  function fuelTarget(raw) {
    if (!/^(?:\d+(?:[.,]\d)?|[.,]\d)$/.test(raw)) return null;
    const target = Number(raw.replace(",","."));
    if (!Number.isFinite(target)) return null;
    const burn = current?.fuel_burn_pct_per_lap, range = current?.fuel_laps;
    const level = current?.fuel_pct;
    if (!Number.isFinite(burn) || burn <= 0 || !Number.isFinite(range) || range < 0
        || !Number.isFinite(level) || level < 0 || level > 100) {
      return {order:target === 0 ? "0" : null, measured:false};
    }
    const needed = Math.min(100,target*burn)-level;
    // Ignore floating-point dust at exact integer boundaries.
    const add = Math.max(0,Math.ceil(needed-1e-9));
    const gain = Math.min(add,100-level)/burn;
    return {order:String(add), measured:true, gain, after:range+gain, full:target*burn>100+1e-9};
  }
  function fuelAdded(order) {
    if (order === "0") return say("f12_none");
    const level = current?.fuel_pct, burn = current?.fuel_burn_pct_per_lap;
    if (!Number.isFinite(level) || !Number.isFinite(burn) || burn <= 0) return say("f12_waiting");
    const added = Math.min(Number(order),100-level);
    const capacity = current?.fuel_capacity_l;
    const volume = Number.isFinite(capacity) && capacity>0
      ? " · "+decimal((capacity*added/100).toFixed(1))+" L" : "";
    return "+"+fuelLaps(added/burn)+volume;
  }
  function projection(fuel) {
    const range = current?.fuel_laps, margin = current?.fuel_margin_laps;
    const after = fuel.measured ? fuelLaps(fuel.after) : say("f12_waiting");
    let metrics = fuelMetric(say("f12_range"),after), finish = "";
    if (lapsLeft !== null) {
      // The line-based margin already accounts for the part of this lap driven.
      // Range minus that margin estimates the fraction still to drive.
      const distance = fuel.measured && Number.isFinite(margin) ? range-margin : null;
      if (distance !== null && distance > 0 && distance <= lapsLeft+0.01 && distance >= lapsLeft-1.01) {
        metrics += fuelMetric(say("f12_distance"),"≈ "+fuelLaps(distance));
        finish = fuelFinish(Number((margin+fuel.gain).toFixed(8)));
      } else {
        metrics += fuelMetric(say("f12_laps_left"),fuelLaps(lapsLeft,0));
      }
    }
    return '<div class="fuel">'+metrics+'</div>'+finish;
  }
  function estimate() {
    if (pending) return;
    const fuel = staged && staged.fuel === undefined ? null : fuelTarget($("f12-fuel").value.trim());
    if (staged?.fuel !== undefined && staged.fuel !== fuel?.order) {
      editor();
      message(say("f12_update"),"warn");
      return;
    }
    updateMarkup($("f12-projection"),fuel ? projection(fuel) : "");
    const note = fuel?.order != null && !staged ? say("f12_now")+" · "+fuelAdded(fuel.order) : "";
    updateText(litres,[note,fuel?.full ? say("f12_full") : ""].filter(Boolean).join(" · "));
  }
  function change(event) {
    if (pending || staged) return;
    message();
    updateMarkup($("f12-results"),"");
    const symmetry = $("f12-symmetric").value, wear = $("f12-tyres").value === "wear";
    if (event?.target === $("f12-symmetric")) symmetryChosen = true;
    updateHidden($("f12-wheels"),symmetry==="yes");
    updateHidden($("f12-axles"),symmetry!=="yes");
    updateHidden($("f12-copy"),symmetry!=="yes");
    for (const {input,group,wrapper} of fields) {
      const hidden = (group==="wear" && !wear) || (group==="wheel" && symmetry!=="no")
        || (group==="axle" && symmetry!=="yes");
      updateHidden(wrapper,hidden);
      updateDisabled(input,hidden);
      if (hidden) input.value = "";
      input.removeAttribute("aria-invalid");
      input.removeAttribute("aria-describedby");
    }
    estimate();
  }
  function editor() {
    staged = null;
    $("f12-tyres-group").before($("f12-projection"),litres);
    draft.disabled = draft.hidden = false;
    review.hidden = true;
    updateMarkup($("f12-order"),"");
    edit.disabled = send.disabled = false;
    change();
  }
  function reset() {
    for (const f of fields) f.input.value = "";
    $("f12-symmetric").value = "no";
    symmetryChosen = false;
    editor();
  }
  function close() {
    if (!grant) return;
    clearTimeout(timer);
    timer = null;
    pending?.abort();
    pending = current = lapsLeft = null;
    grant = owner = "";
    reset();
    panel.open = false;
    shortcut.hidden = panel.hidden = draft.disabled = send.disabled = edit.disabled = true;
  }
  function expire() {
    const left = LOST_MS - (Date.now()-seen);
    if (left <= 0) disablePits();
    else timer = setTimeout(expire,left);
  }
  function ready() {
    if (!grant || grant !== pitGrant || Date.now()-seen >= LOST_MS || remoteEnded || leaving) {
      close();
      return false;
    }
    return !pending && workspace.dataset.view === "driver";
  }
  function number(key,text) {
    if (key === "fuel") return fuelTarget(text)?.order ?? null;
    if (key === "wear") {
      const n = Number(text);
      return /^\d+$/.test(text) && n > 0 && n < 100 ? String(n) : null;
    }
    const clean = text.replace(",",".");
    if (!/^-?(?:\d+(?:\.\d+)?|\.\d+)$/.test(clean)) return null;
    const n = Number(clean);
    const decimals = clean.split(".")[1]?.length || 0;
    if (!Number.isFinite(n)) return null;
    if (key.includes("pressure") && (n <= 0 || n > 99.99 || decimals > 2)) return null;
    if (key.includes("camber") && (Math.abs(n) > 4.5 || decimals > 1)) return null;
    if (key.includes("wing") && (Math.abs(n) > 180 || decimals)) return null;
    return String(n);
  }
  function invalid(key) {
    if (key === "fuel") return say("f12_invalid_fuel");
    if (key === "wear") return say("f12_invalid_wear");
    if (key.includes("pressure")) return say("f12_invalid_pressure");
    if (key.includes("camber")) return say("f12_invalid_camber");
    if (key.includes("wing")) return say("f12_invalid_wing");
    return say("f12_invalid");
  }
  function prepare(cancel) {
    if (!ready() || staged) return;
    const plan = {}, lines = [];
    const wheelEdit = fields.some(f=>(f.group==="wheel" || f.group==="axle")
      && !f.input.disabled && f.input.value.trim());
    if (cancel) {
      plan.cancel = "yes";
      lines.push('<li>'+notice("warning",say("f12_cancel"))+esc(say("f12_cancel_note"))+'</li>');
    } else for (const {key,input,label,options} of fields) {
      if (input.disabled || (key==="symmetric" && !wheelEdit && !symmetryChosen)) continue;
      const raw = input.value.trim();
      if ((!raw && key !== "wear") || (key === "tyres" && raw === "wear")) continue;
      const value = options ? (Object.hasOwn(options,raw) ? raw : null) : number(key,raw);
      if (value === null) {
        input.setAttribute("aria-invalid","true");
        input.setAttribute("aria-describedby","f12-status");
        const waiting = key==="fuel" && fuelTarget(raw)?.order === null;
        message(label+" · "+(waiting ? say("f12_waiting") : invalid(key)),"warn",fieldGroup(input));
        input.focus({preventScroll:true});
        return;
      }
      plan[key==="wear" ? "tyres" : key] = value;
      const shown = key==="fuel" ? fuelAdded(value) : options ? options[raw] : decimal(value);
      lines.push('<li><span>'+esc(key==="fuel" ? say("f12_add") : label)+'</span><b>'+esc(shown)+'</b></li>');
    }
    if (!lines.length) return message(say("f12_empty"),"warn",$("f12-draft-actions"));
    message();
    updateMarkup($("f12-results"),"");
    staged = plan;
    review.before($("f12-projection"),litres);
    estimate();
    updateMarkup($("f12-order"),lines.join(""));
    draft.disabled = draft.hidden = true;
    review.hidden = false;
    send.classList.toggle("cancel",cancel);
    updateText(send,cancel ? say("f12_cancel_send") : say("f12_send"));
    edit.focus();
  }

  function showResults(plan,values) {
    let warning = false;
    const lines = Object.entries(plan).map(([key,requested])=>{
      const byWear = key === "tyres" && /^\d+$/.test(requested);
      const {label,options} = fields.find(f=>f.key === (byWear ? "wear" : key));
      const raw = values?.[key];
      let actual = typeof raw === "string" ? raw.trim() : "";
      if (key.includes("pressure")) actual = actual.replace(/\s*bar$/i,"");
      if (/^-?\d+(?:\.\d+)?$/.test(actual)) actual = String(Number(actual));
      const display = text => key==="fuel" ? fuelAdded(text)
        : options && Object.hasOwn(options,text) ? options[text] : decimal(text);
      const changed = actual !== requested;
      warning ||= changed;
      let shown = actual ? display(actual) : say("f12_missing");
      if (changed && actual) shown = say("f12_adjusted")+" · "+display(requested)+" → "+shown;
      return '<li'+(changed ? ' class="warn"' : '')+'><span>'+esc(key==="fuel" ? say("f12_add") : label)+'</span><b>'+esc(shown)+'</b></li>';
    });
    updateMarkup($("f12-results"),lines.join(""));
    message(say("f12_sent"),warning ? "warn" : "ok");
  }

  async function submit() {
    if (!ready() || !staged || pending) return;
    estimate();
    if (!staged) return;
    const plan = staged;
    const request = pending = new AbortController();
    const timeout = setTimeout(()=>request.abort(),7000);
    edit.disabled = send.disabled = true;
    message(say("f12_sending"));
    let code = 0, values = null;
    try {
      const response = await fetch("pits",{
        method:"POST", mode:"same-origin", credentials:"same-origin", cache:"no-store",
        redirect:"error", referrerPolicy:"origin", signal:request.signal,
        headers:{"Content-Type":"application/json",Authorization:"Bearer "+grant},
        body:JSON.stringify(plan)
      });
      // The response body can be interrupted after the headers arrive.
      // Even a cancellation returns a receipt with an empty values object.
      if (response.status === 200) {
        values = (await response.json())?.values;
        if (!request.signal.aborted && values && typeof values === "object" && !Array.isArray(values))
          code = 200;
      } else if (!request.signal.aborted) code = response.status;
    } catch { /* An interrupted order may already be in LFS. Never resend automatically. */ }
    finally { clearTimeout(timeout); }
    if (pending !== request) return;
    pending = null;
    if (code === 403) { blocked = grant; disablePits(); return; }
    if (grant !== pitGrant || Date.now()-seen >= LOST_MS || remoteEnded || leaving) return close();
    if (code === 400 || code === 429) editor();
    else reset();
    if (code === 200 && plan.cancel) message(say("f12_cancelled"),"ok");
    else if (code === 200) showResults(plan,values);
    else message(code === 400 ? say("f12_rejected") : code === 409 ? say("f12_busy")
      : code === 429 ? say("f12_wait") : say("f12_unknown"),"warn");
  }

  return function sync(state) {
    const row = pitDriver(state);
    if (!row || remoteEnded || leaving || typeof pitGrant !== "string" || !pitGrant || pitGrant === blocked
        || (globalThis.LFS_REMOTE && globalThis.LFS_REMOTE.engineer !== true)) {
      pitGrant = "";
      return close();
    }
    const {me,session} = state;
    const id = JSON.stringify([session.track,session.epoch,session.mode,row.plid,row.entry_id,
      row.handover?.count,row.name,row.stops]);
    if (grant !== pitGrant || id !== owner) {
      close();
      if (!panel) mount();
      grant = pitGrant;
      owner = id;
      reset();
      shortcut.hidden = panel.hidden = false;
    }
    current = me;
    lapsLeft = session.mode === "race" && !row.laps_down && !state.flags?.finish
      && Number.isInteger(session.laps_total) && Number.isInteger(row.lap)
      && row.lap > 0 && row.lap <= session.laps_total ? session.laps_total-row.lap+1 : null;
    seen = Date.now();
    timer ??= setTimeout(expire,LOST_MS);
    if (panel.open) estimate();
  };
})();
"""
