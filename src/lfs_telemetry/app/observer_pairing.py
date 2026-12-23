"""Self-contained guest approval screen, before any Observer data is available."""

from html import escape


def device_notice(full: bool) -> bytes:
    """Return a readable refusal on mobile, without any Observer state or scripts."""
    es, en = (
        (
            "Ya hay dos dispositivos autorizados. Pide al anfitrión que desconecte uno, "
            "pulse «Añadir dispositivo» y después actualiza esta página.",
            "Two devices are already authorized. Ask the host to disconnect one and click "
            "Add device, then refresh this page.",
        )
        if full
        else (
            "Pide al anfitrión que pulse «Añadir dispositivo» en Studio. Después actualiza "
            "esta página y solicita tu propio código.",
            "Ask the host to click Add device in Studio. Then refresh this page and "
            "request your own code.",
        )
    )
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="icon" href="data:,"><title>LFS Race Engineer</title>
<style>
body {{color-scheme:dark; margin:0; background:#101418; color:#e7edf4;
  font:16px/1.5 "Segoe UI",system-ui,sans-serif; padding:24px}}
main {{max-width:420px; margin:8vh auto; border:1px solid #33404e; border-radius:16px;
  background:#161b21; padding:20px}}
h1 {{font-size:19px; margin:0; color:#82d8ff}} p {{margin:16px 0 0}}
p+p {{padding-top:16px; border-top:1px solid #33404e}}
</style></head>
<body><main><h1>LFS Race Engineer</h1><p lang="es">{es}</p><p>{en}</p></main></body></html>""".encode()


def pairing_page(nonce: str) -> bytes:
    """Render a bilingual prompt. Only an explicit click requests an invitation code."""
    return _PAGE.replace("__NONCE__", escape(nonce, quote=True)).encode("utf-8")


_PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<link rel="icon" href="data:,">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer">
<title>LFS Race Engineer</title>
<style>
  :root { color-scheme:dark; font:16px/1.5 "Segoe UI",system-ui,sans-serif;
    background:#101418; color:#e7edf4; }
  * { box-sizing:border-box; }
  [hidden] { display:none !important; }
  body { min-height:100vh; min-height:100dvh; margin:0; display:grid;
    place-items:center; padding:16px; }
  main { width:min(100%,440px); border:1px solid #33404e; border-radius:16px;
    background:#161b21; padding:clamp(18px,5vw,32px); box-shadow:0 12px 42px #0003; }
  header { display:flex; align-items:center; gap:9px; font-size:15px; font-weight:650;
    padding-bottom:18px; border-bottom:1px solid #2a3541; }
  svg { flex:none; width:24px; height:24px; color:#82d8ff; }
  h1 { margin:22px 0 10px; font-size:clamp(21px,5vw,25px); line-height:1.25; }
  p { margin:0; color:#bbc8d6; }
  button { font:inherit; font-weight:650; cursor:pointer; border:0; border-radius:8px;
    min-height:44px; background:#82d8ff; color:#092033; }
  button:focus-visible { outline:3px solid white; outline-offset:3px; }
  button:hover:enabled { filter:brightness(1.12); }
  button:disabled { opacity:.65; cursor:wait; }
  #language { margin-left:auto; background:#1c2631; color:#9fdfff;
    border:1px solid #354354; padding:5px 12px; font-size:14px; }
  #request { width:100%; margin-top:22px; padding:11px; }
  #ticket { margin-top:20px; background:#101820; border-radius:12px;
    border:1px solid #385365; text-align:center; padding:14px 4px; }
  #code { display:block; font-size:clamp(25px,10vw,48px); font-weight:700; line-height:1.35;
    color:#9fe2ff; letter-spacing:.12em; padding-left:.12em; user-select:all; }
  #ticket, #status { font-variant-numeric:tabular-nums; }
  #expiry { font-size:14px; color:#acb9c9; }
  #status { color:#82d8ff; font-size:15px; margin-top:16px; }
  #status:empty { display:none; }
</style>
</head>
<body>
<main>
  <header>
    <svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
      <path d="M2 3h2v18H2zM5 3h5v5H5zm10 0h5v5h-5zM10 8h5v5h-5zm-5 5h5v5H5zm10 0h5v5h-5z"/>
    </svg>
    LFS Race Engineer
    <button id="language" type="button" hidden></button>
  </header>
  <noscript>Enable JavaScript to request access. Activa JavaScript para solicitar acceso.</noscript>
  <h1 id="title"></h1>
  <p id="guide"></p>
  <div id="ticket" hidden>
    <strong id="code" dir="ltr" aria-live="polite"></strong>
    <span id="expiry"></span>
  </div>
  <p id="status" role="status"></p>
  <button id="request" type="button" hidden></button>
</main>
<script nonce="__NONCE__">
"use strict";
const words = {
  es: {
    title:"Acceso al Observador", request:"Solicitar acceso", again:"Solicitar otro código",
    intro:"Solicita un código para unirte a la sesión. El anfitrión aprobará tu acceso en su equipo.",
    guide:"Lee el código al anfitrión o envíaselo por chat privado. Mantén esta página abierta.",
    sending:"Solicitando acceso…", waiting:"Esperando la aprobación del anfitrión…",
    retry:"Se ha interrumpido la conexión. Vuelve a solicitar acceso.",
    reconnecting:"Reconectando para comprobar la aprobación…",
    expires:"El código caduca en", busy:"Demasiadas solicitudes. Espera", expired:"El código ha caducado.",
    approved:"Acceso aprobado. Entrando…", closed:"El enlace ya no está disponible. Pide otro al anfitrión."
  },
  en: {
    title:"Observer access", request:"Request access", again:"Request a new code",
    intro:"Request a code to join the session. The host will approve your access on their computer.",
    guide:"Read the code to the host or send it in a private chat. Keep this page open.",
    sending:"Requesting access…", waiting:"Waiting for the host to approve…",
    retry:"Connection interrupted. Request access again.",
    reconnecting:"Reconnecting to check approval…",
    expires:"Code expires in", busy:"Too many requests. Please wait", expired:"This code has expired.",
    approved:"Access approved. Joining…", closed:"This link is no longer available. Ask the host for a new one."
  }
};
const $ = id => document.getElementById(id);
let lang = /^es\b/i.test(navigator.language) ? "es" : "en";
let phase = "idle", code = "", expires = 0, retry = 0, clock;
let missedCheck = false;
function paint() {
  const t = words[lang], other = lang === "en" ? "es" : "en";
  document.documentElement.lang = lang;
  document.title = t.title + " · LFS Race Engineer";
  $("title").textContent = t.title;
  $("language").lang = other;
  $("language").textContent = other === "en" ? "English" : "Español";
  $("language").hidden = false;
  const done = phase === "closed" || phase === "approved";
  $("guide").textContent = done ? "" : code ? t.guide : t.intro;
  $("request").hidden = done || !!code;
  $("request").disabled = !["idle","expired","retry"].includes(phase);
  $("request").textContent = phase === "expired" ? t.again : t.request;
  if ($("code").textContent !== code) $("code").textContent = code;
  updateClock();
}
function updateClock() {
  const t = words[lang];
  const status = phase === "busy" ? t.busy + " " + seconds(retry) + " s" : t[phase] || "";
  if ($("status").textContent !== status) $("status").textContent = status;
  const left = seconds(expires);
  $("ticket").hidden = !code || !left;
  $("expiry").textContent = t.expires + " " + Math.floor(left/60) + ":" + String(left%60).padStart(2,"0");
}
function seconds(until) {
  return Math.max(0,Math.ceil((until-Date.now())/1000));
}
function show(next) {
  clearInterval(clock);
  phase = next;
  if (next === "busy" || next === "waiting" || next === "reconnecting")
    clock = setInterval(updateClock,1000);
  else code = "";
  paint();
}
function interrupted(action) {
  // Never create another ticket automatically. Retry a lost check in the
  // background only while the displayed code is valid.
  missedCheck = action === "check";
  if (!code) return show("retry");
  const left = expires-Date.now();
  if (left <= 0) return show("expired");
  show("reconnecting");
  setTimeout(()=>Date.now() < expires ? pair("check") : show("expired"),Math.min(left,2000));
}
// Kept in memory only. If the approval response is lost, the same page can
// finish the original check without requesting or granting another device.
const checkId = globalThis.crypto?.randomUUID?.();
async function pair(action, recover = false) {
  const controller = new AbortController();
  const limit = setTimeout(()=>controller.abort(),8000);
  try {
    // The secure browser cookie identifies the request. The code only travels to the guest.
    const headers = {"Content-Type":"application/json"};
    if (action === "check" && checkId) headers["X-LFS-Check"] = checkId;
    const response = await fetch("pair",{
      method:"POST", mode:"same-origin", credentials:"same-origin", redirect:"error", cache:"no-store",
      referrerPolicy:"origin",
      headers, body:JSON.stringify({action}), signal:controller.signal
    });
    if (response.status === 410) {
      missedCheck = false;
      return recover ? pair("request") : show("expired");
    }
    if (response.status === 429) {
      const ms = Math.min(300,Math.max(1,Number(response.headers?.get?.("Retry-After")) || 10))*1000;
      retry = Date.now()+ms;
      show("busy");
      setTimeout(()=>code ? pair("check") : show("idle"),ms);
      return;
    }
    if (response.status === 408 || response.status >= 500) return interrupted(action);
    if (response.status !== 200) return show("closed");
    const result = await response.json();
    missedCheck = false;
    if (result.approved === true) {
      show("approved");
      location.reload();
      return;
    }
    if (typeof result.code !== "string" || !/^\d{6}$/.test(result.code)
        || !Number.isFinite(result.expires)) return show("closed");
    if (result.expires <= 0) return show("expired");
    code = result.code;
    expires = Date.now()+result.expires*1000;
    show("waiting");
    setTimeout(()=>pair("check"),2000);
  } catch {
    interrupted(action);
  } finally { clearTimeout(limit); }
}
$("language").addEventListener("click",()=>{
  lang = lang === "es" ? "en" : "es";
  paint();
});
$("request").addEventListener("click",()=>{
  if ($("request").disabled) return;
  show("sending");
  // Approval may have reached Studio just before the last check timed out.
  // Only an explicit click may recover it after the displayed code expires.
  if (missedCheck) void pair("check",true);
  else void pair("request");
});
paint();
</script>
</body>
</html>
"""
