"""Use the guest approval page with a simulated browser, clock and HTTP responses."""

import pytest

from lfs_telemetry.app.observer_pairing import pairing_page
from tests.test_observer_peer import _check

_GUEST = r"""
const fields = {}, queue = [], actions = [];
const expectedCheckId = "ff75afbb-dbc7-4e06-bcbc-ed5e102fc9c8";
Object.defineProperty(globalThis,"crypto",{value:{randomUUID:()=>expectedCheckId}});
let now=10000, reloads=0;
Date.now=()=>now;
globalThis.setInterval=()=>1;
globalThis.clearInterval=()=>{};
globalThis.document={documentElement:{},getElementById:id=>fields[id]||={
  addEventListener(name,fn){this[name]=fn;}
}};
Object.defineProperty(globalThis,"navigator",{value:{language:"es"}});
globalThis.location={reload:()=>reloads++};
globalThis.fetch=async (url,options)=>{
  assert.equal(url,"pair");
  assert.equal(options.credentials,"same-origin");
  const cmd=JSON.parse(options.body);
  assert.deepEqual(Object.keys(cmd),["action"]);
  assert.equal(options.headers["X-LFS-Check"],cmd.action==="check" ? expectedCheckId : undefined);
  actions.push(cmd.action);
  const result=queue.shift();
  if(result==="offline") throw new TypeError("disconnected");
  const timeout=()=>new Promise((resolve,reject)=>{
    options.signal.addEventListener("abort",()=>reject(options.signal.reason));
  });
  if(result==="timeout") return timeout();
  if(result==="lostBody") return {status:200,json:timeout};
  return {status:typeof result==="number"?result:200,json:async()=>result};
};
async function step(ms){now+=ms;await advance(ms);}
"""


def _guest(script: str) -> None:
    page = pairing_page("test").decode()
    js = page.split('<script nonce="test">', 1)[1].split("</script>", 1)[0]
    _check(_GUEST + js + script)


@pytest.mark.parametrize(
    ("browser", "code", "title"),
    [
        ("fr-CA", "fr", "Accès à l’Observateur"),
        ("de-AT", "de", "Zugriff auf den Beobachter"),
        ("it-IT", "it", "Accesso all’Osservatore"),
        ("pt-PT", "pt", "Acesso ao Observador"),
        ("pt-BR", "pt", "Acesso ao Observador"),
        ("ru-RU", "ru", "Доступ к наблюдателю"),
        ("zh-CN", "zh", "访问观察台"),
        ("tr-TR", "tr", "Gözlemci erişimi"),
        ("xx", "en", "Observer access"),
    ],
)
def test_browser_locale_and_manual_switch_never_request_access(browser, code, title):
    page = pairing_page("test").decode()
    js = page.split('<script nonce="test">', 1)[1].split("</script>", 1)[0]
    _check(
        _GUEST.replace('language:"es"', f'language:"{browser}"')
        + js
        + f"""
assert.equal($("title").textContent,"{title}");
assert.equal($("language").value,"{code}");
for(const lang of ["en","es","fr","de","it","pt","ru","zh","tr"]) {{
  $("language").value=lang;
  $("language").change();
  assert.equal(document.documentElement.lang,lang);
  assert.ok($("language").ariaLabel && $("request").textContent);
}}
assert.deepEqual(actions,[]);
"""
    )


def test_transient_failures_keep_the_ticket_and_retry_only_checks():
    _guest(r"""
queue.push({code:"000042",expires:120},"offline",503,"timeout",{approved:true});
assert.equal(actions.length,0);
$("request").click();
await flush();
await step(2000);
assert.match($("status").textContent,/Reconectando/);
assert.equal($("code").textContent,"000042");
$("language").value="en";
$("language").change();
assert.match($("status").textContent,/Reconnecting/);
await step(2000);
await step(2000);
await step(8000);
assert.ok(!$("ticket").hidden && $("request").disabled);
assert.equal($("code").textContent,"000042");
await step(2000);
assert.equal(reloads,1);
assert.deepEqual(actions,["request","check","check","check","check"]);
assert.ok(!timers.size && $("ticket").hidden);
""")


def test_initial_failure_requires_an_explicit_retry_and_denial_is_final():
    _guest(r"""
queue.push("timeout",502,{code:"123456",expires:90},403);
$("request").click();
await step(8000);
assert.ok(!$("request").hidden && !$("request").disabled);
assert.match($("status").textContent,/Vuelve a solicitar/);
await step(10000);
assert.deepEqual(actions,["request"]);
$("request").click();
await flush();
assert.ok(!$("request").disabled);
$("request").click();
await flush();
await step(2000);
assert.ok($("request").hidden && $("ticket").hidden);
assert.deepEqual(actions,["request","request","request","check"]);
assert.ok(!timers.size && !reloads);
""")


def test_a_failed_check_never_extends_or_automatically_replaces_an_expired_code():
    _guest(r"""
queue.push({code:"111222",expires:3},504);
$("request").click();
await flush();
await step(2000);
assert.equal($("code").textContent,"111222");
await step(1000);
assert.deepEqual(actions,["request","check"]);
assert.ok($("ticket").hidden && !$("request").disabled);
assert.ok(!timers.size && !reloads);
""")


@pytest.mark.parametrize("failure", ["timeout", "lostBody"])
def test_explicit_retry_can_recover_an_approval_lost_just_before_expiry(failure):
    _guest(
        f'const failure="{failure}";'
        + r"""
queue.push({code:"111222",expires:3},failure,{approved:true});
$("request").click();
await flush();
await step(2000);
await step(8000);
assert.ok(!timers.size && $("ticket").hidden && !$("request").disabled);
assert.deepEqual(actions,["request","check"]);
$("request").click();
await flush();
assert.deepEqual(actions,["request","check","check"]);
assert.equal(reloads,1);
assert.ok(!timers.size && $("request").hidden);
"""
    )


def test_explicit_retry_only_requests_a_new_code_if_the_server_confirms_expiry():
    _guest(r"""
queue.push({code:"111222",expires:3},503,410,{code:"333444",expires:120});
$("request").click();
await flush();
await step(2000);
await step(1000);
$("request").click();
await flush();
assert.deepEqual(actions,["request","check","check","request"]);
assert.equal($("code").textContent,"333444");
assert.equal(reloads,0);
""")


def test_explicit_retry_of_a_denied_approval_does_not_request_another_ticket():
    _guest(r"""
queue.push({code:"111222",expires:3},"timeout",403);
$("request").click();
await flush();
await step(2000);
await step(8000);
$("request").click();
await flush();
assert.deepEqual(actions,["request","check","check"]);
assert.ok(!timers.size && !reloads && $("request").hidden);
""")
