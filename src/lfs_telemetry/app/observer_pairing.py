"""Self-contained guest approval screen, before any Observer data is available."""

from html import escape


def device_notice(full: bool) -> bytes:
    """Return a readable refusal on mobile, without any Observer state or scripts."""
    es, en, fr, de, it, pt, ru, zh, tr = (
        (
            "Ya hay dos dispositivos autorizados. Pide al anfitrión que desconecte uno, "
            "pulse «Añadir dispositivo» y después actualiza esta página.",
            "Two devices are already authorized. Ask the host to disconnect one and click "
            "Add device, then refresh this page.",
            "Deux appareils sont déjà autorisés. Demandez à l’hôte d’en déconnecter un "
            "et de cliquer sur « Ajouter un appareil », puis actualisez cette page.",
            "Zwei Geräte sind bereits zugelassen. Bitte den Gastgeber, ein Gerät zu trennen "
            "und auf „Gerät hinzufügen“ zu klicken. Lade dann die Seite neu.",
            "Due dispositivi sono già autorizzati. Chiedi a chi ti ha invitato di scollegarne "
            "uno e di fare clic su «Aggiungi dispositivo», poi aggiorna la pagina.",
            "Já há dois dispositivos autorizados. Peça a quem fez o convite para desligar um "
            "e clicar em «Adicionar dispositivo». Depois atualize a página.",
            "Уже подключены два устройства. Попросите пригласившего отключить одно из них "
            "и нажать «Добавить устройство». Затем обновите страницу.",
            "已有两台设备获授权。请让邀请人断开其中一台设备，点击“添加设备”，然后刷新此页面。",
            "İki cihaz zaten yetkilendirilmiş. Ev sahibinden bunlardan birinin bağlantısını "
            "kesip “Cihaz ekle” düğmesine tıklamasını isteyin, ardından bu sayfayı yenileyin.",
        )
        if full
        else (
            "Pide al anfitrión que pulse «Añadir dispositivo» en Studio. Después actualiza "
            "esta página y solicita tu propio código.",
            "Ask the host to click Add device in Studio. Then refresh this page and "
            "request your own code.",
            "Demandez à l’hôte de cliquer sur « Ajouter un appareil » dans Studio. "
            "Actualisez cette page et demandez votre propre code.",
            "Bitte den Gastgeber, in Studio auf „Gerät hinzufügen“ zu klicken. "
            "Lade dann diese Seite neu und fordere deinen eigenen Code an.",
            "Chiedi a chi ti ha invitato di fare clic su «Aggiungi dispositivo» in Studio. "
            "Aggiorna questa pagina e richiedi il tuo codice.",
            "Peça a quem fez o convite para clicar em «Adicionar dispositivo» no Studio. "
            "Atualize esta página e peça o seu código.",
            "Попросите пригласившего нажать «Добавить устройство» в Studio. "
            "Затем обновите страницу и запросите свой код.",
            "请让邀请人在 Studio 中点击“添加设备”，然后刷新此页面并申请自己的验证码。",
            "Ev sahibinden Studio’da “Cihaz ekle” düğmesine tıklamasını isteyin. Ardından bu "
            "sayfayı yenileyin ve kendi kodunuzu isteyin.",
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
<body><main><h1>LFS Race Engineer</h1><p lang="es">{es}</p><p>{en}</p>
<p lang="fr">{fr}</p><p lang="de">{de}</p>
<p lang="it">{it}</p><p lang="pt">{pt}</p><p lang="ru">{ru}</p><p lang="zh">{zh}</p>
<p lang="tr">{tr}</p></main></body></html>""".encode()


def pairing_page(nonce: str) -> bytes:
    """Render the language selector without granting access or requesting a code."""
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
  header { display:flex; flex-wrap:wrap; align-items:center; gap:9px; font-size:15px; font-weight:650;
    padding-bottom:18px; border-bottom:1px solid #2a3541; }
  svg { flex:none; width:24px; height:24px; color:#82d8ff; }
  h1 { margin:22px 0 10px; font-size:clamp(21px,5vw,25px); line-height:1.25; }
  p { margin:0; color:#bbc8d6; }
  button { font:inherit; font-weight:650; cursor:pointer; border:0; border-radius:8px;
    min-height:44px; background:#82d8ff; color:#092033; }
  :is(button,select):focus-visible { outline:3px solid white; outline-offset:3px; }
  button:hover:enabled { filter:brightness(1.12); }
  button:disabled { opacity:.65; cursor:wait; }
  #language { margin-left:auto; background:#1c2631; color:#9fdfff;
    border:1px solid #354354; padding:8px; border-radius:8px; font:inherit; cursor:pointer; }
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
    <select id="language" hidden>
      <option value="en" lang="en">English</option>
      <option value="es" lang="es">Español</option>
      <option value="fr" lang="fr">Français</option>
      <option value="de" lang="de">Deutsch</option>
      <option value="it" lang="it">Italiano</option>
      <option value="pt" lang="pt">Português</option>
      <option value="ru" lang="ru">Русский</option>
      <option value="zh" lang="zh">简体中文</option>
      <option value="tr" lang="tr">Türkçe</option>
    </select>
  </header>
  <noscript>Enable JavaScript to request access. Activa JavaScript para solicitar acceso.
    Activez JavaScript pour demander l’accès. Aktiviere JavaScript, um Zugriff anzufordern.
    Attiva JavaScript per richiedere l’accesso. Ative o JavaScript para pedir acesso.
    Для запроса доступа включите JavaScript. 请启用 JavaScript 以申请访问。
    Erişim istemek için JavaScript’i etkinleştirin.</noscript>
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
    language:"Idioma",
    title:"Acceso al Observador", request:"Solicitar acceso", again:"Solicitar otro código",
    intro:"Solicita acceso desde este navegador. Verás un código de seis cifras para el anfitrión.",
    guide:"Deja esta página abierta. Comunica el código al anfitrión en privado para que lo introduzca en Studio.",
    sending:"Solicitando acceso…", waiting:"Esperando la aprobación del anfitrión…",
    retry:"Se ha interrumpido la conexión. Vuelve a solicitar acceso.",
    reconnecting:"Reconectando para comprobar la aprobación…",
    expires:"El código caduca en", busy:"Demasiadas solicitudes. Espera", expired:"El código ha caducado.",
    approved:"Acceso aprobado. Entrando…", closed:"El enlace ya no está disponible. Pide otro al anfitrión."
  },
  en: {
    language:"Language",
    title:"Observer access", request:"Request access", again:"Request a new code",
    intro:"Request access from this browser to get a six-digit code for your host.",
    guide:"Keep this page open. Give the code to your host privately so they can enter it in Studio.",
    sending:"Requesting access…", waiting:"Waiting for the host to approve…",
    retry:"Connection interrupted. Request access again.",
    reconnecting:"Reconnecting to check approval…",
    expires:"Code expires in", busy:"Too many requests. Please wait", expired:"This code has expired.",
    approved:"Access approved. Joining…", closed:"This link is no longer available. Ask the host for a new one."
  },
  fr: {
    language:"Langue", title:"Accès à l’Observateur", request:"Demander l’accès", again:"Demander un nouveau code",
    intro:"Demandez l’accès depuis ce navigateur pour obtenir un code à six chiffres à transmettre à l’hôte.",
    guide:"Gardez cette page ouverte. Communiquez le code en privé à l’hôte pour qu’il le saisisse dans Studio.",
    sending:"Envoi de la demande…", waiting:"En attente de l’accord de l’hôte…",
    retry:"Connexion interrompue. Demandez à nouveau l’accès.",
    reconnecting:"Reconnexion pour vérifier l’autorisation…",
    expires:"Expiration du code dans", busy:"Trop de demandes. Patientez", expired:"Ce code a expiré.",
    approved:"Accès autorisé. Connexion…", closed:"Ce lien n’est plus disponible. Demandez-en un autre à l’hôte."
  },
  de: {
    language:"Sprache", title:"Zugriff auf den Beobachter", request:"Zugriff anfordern", again:"Neuen Code anfordern",
    intro:"Fordere in diesem Browser Zugriff an. Du erhältst einen sechsstelligen Code für den Gastgeber.",
    guide:"Lass diese Seite geöffnet. Teile dem Gastgeber den Code privat mit, damit er ihn in Studio eingeben kann.",
    sending:"Zugriff wird angefordert…", waiting:"Warte auf die Freigabe des Gastgebers…",
    retry:"Verbindung unterbrochen. Fordere den Zugriff erneut an.",
    reconnecting:"Verbindung wird wiederhergestellt, um die Freigabe zu prüfen…",
    expires:"Code läuft ab in", busy:"Zu viele Anfragen. Bitte warten", expired:"Der Code ist abgelaufen.",
    approved:"Zugriff erlaubt. Verbindung wird hergestellt…", closed:"Dieser Link ist nicht mehr verfügbar. Bitte den Gastgeber um einen neuen Link."
  },
  it: {
    language:"Lingua", title:"Accesso all’Osservatore", request:"Richiedi accesso", again:"Richiedi un altro codice",
    intro:"Richiedi l’accesso da questo browser. Vedrai un codice di sei cifre da comunicare a chi ti ha invitato.",
    guide:"Lascia aperta la pagina. Comunica il codice in privato a chi ti ha invitato perché lo inserisca in Studio.",
    sending:"Invio della richiesta…", waiting:"In attesa di autorizzazione…",
    retry:"Connessione interrotta. Richiedi di nuovo l’accesso.",
    reconnecting:"Riconnessione per verificare l’autorizzazione…",
    expires:"Il codice scade tra", busy:"Troppe richieste. Attendi", expired:"Codice scaduto.",
    approved:"Accesso autorizzato. Connessione in corso…", closed:"Il link non è più attivo. Chiedine uno nuovo a chi ti ha invitato."
  },
  pt: {
    language:"Idioma", title:"Acesso ao Observador", request:"Pedir acesso", again:"Pedir outro código",
    intro:"Peça acesso neste navegador. Vai receber um código de seis algarismos para enviar a quem fez o convite.",
    guide:"Mantenha esta página aberta. Envie o código em privado a quem fez o convite para que o introduza no Studio.",
    sending:"A pedir acesso…", waiting:"A aguardar autorização…",
    retry:"Ligação interrompida. Volte a pedir acesso.",
    reconnecting:"A restabelecer a ligação para verificar a autorização…",
    expires:"O código expira em", busy:"Demasiados pedidos. Aguarde", expired:"O código expirou.",
    approved:"Acesso autorizado. A estabelecer ligação…", closed:"Esta ligação já não está disponível. Peça um novo convite."
  },
  ru: {
    language:"Язык", title:"Доступ к наблюдателю", request:"Запросить доступ", again:"Запросить новый код",
    intro:"Запросите доступ в этом браузере. На экране появится шестизначный код.",
    guide:"Оставьте страницу открытой. Отправьте код в личном сообщении тому, кто вас пригласил. Нужно ввести код в Studio.",
    sending:"Отправка запроса…", waiting:"Ожидание разрешения…",
    retry:"Соединение прервано. Запросите доступ ещё раз.",
    reconnecting:"Восстанавливаем соединение для проверки доступа…",
    expires:"Код истечёт через", busy:"Слишком много запросов. Подождите", expired:"Срок действия кода истёк.",
    approved:"Доступ разрешён. Подключение…", closed:"Ссылка больше не действует. Попросите прислать новую."
  },
  zh: {
    language:"语言", title:"访问观察台", request:"申请访问", again:"申请新验证码",
    intro:"请在此浏览器中申请访问。页面会显示六位验证码。",
    guide:"请保持此页面打开，私下将验证码发给邀请人，由对方在 Studio 中输入。",
    sending:"正在申请访问…", waiting:"正在等待邀请人授权…",
    retry:"连接已中断，请重新申请访问。",
    reconnecting:"正在重新连接以确认授权状态…",
    expires:"验证码剩余有效时间", busy:"请求过多，请稍候", expired:"验证码已过期。",
    approved:"已授权，正在连接…", closed:"此链接已失效，请向邀请人索取新链接。"
  },
  tr: {
    language:"Dil", title:"Gözlemci erişimi", request:"Erişim iste", again:"Yeni kod iste",
    intro:"Ev sahibinize vereceğiniz altı haneli kodu almak için bu tarayıcıdan erişim isteyin.",
    guide:"Bu sayfayı açık tutun. Kodu, Studio’ya girebilmesi için ev sahibinize özel olarak iletin.",
    sending:"Erişim isteniyor…", waiting:"Ev sahibinin onayı bekleniyor…",
    retry:"Bağlantı kesildi. Yeniden erişim isteyin.",
    reconnecting:"Onayı kontrol etmek için yeniden bağlanılıyor…",
    expires:"Kodun kalan süresi", busy:"Çok fazla istek. Bekleme süresi", expired:"Bu kodun süresi doldu.",
    approved:"Erişim onaylandı. Katılınıyor…", closed:"Bu bağlantı artık kullanılamıyor. Ev sahibinden yeni bir bağlantı isteyin."
  }
};
const $ = id => document.getElementById(id);
let lang = (navigator.languages || [navigator.language])
  .map(tag => tag.toLowerCase().split("-")[0]).find(code => Object.hasOwn(words,code)) || "en";
let phase = "idle", code = "", expires = 0, retry = 0, clock;
let missedCheck = false;
function paint() {
  const t = words[lang];
  document.documentElement.lang = lang;
  document.title = t.title + " · LFS Race Engineer";
  $("title").textContent = t.title;
  $("language").value = lang;
  $("language").ariaLabel = t.language;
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
$("language").addEventListener("change",()=>{
  lang = $("language").value;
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
