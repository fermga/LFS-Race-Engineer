"""The engineer's pit controls must never silently issue or repeat an instruction."""

from __future__ import annotations

import json
import re
import shutil
import subprocess

import pytest

from lfs_telemetry.app.observer_page import PAGE
from lfs_telemetry.app.observer_pits import PITS_JS, PITS_PANEL, pit_strings


def test_hidden_by_default_with_complete_translations():
    assert PITS_PANEL in PAGE and PITS_JS in PAGE
    assert 'id="engineer-pits" class="block" hidden' in PITS_PANEL
    assert 'id="f12-draft" disabled' in PITS_PANEL
    assert "F12" not in PITS_PANEL and "f12-more" not in PITS_JS
    keys = set(re.findall(r'say\("(f12_\w+)"', PITS_JS))
    for language in ("en", "es", "de", "fr", "it", "pt", "ru", "zh", "tr"):
        assert keys == set(pit_strings(language))
    assert pit_strings("de")["f12_title"] == "Nächster Stopp"
    assert pit_strings("fr")["f12_title"] == "Prochain arrêt"
    assert pit_strings("it")["f12_title"] == "Prossima sosta"
    assert pit_strings("pt")["f12_title"] == "Próxima paragem"
    assert pit_strings("ru")["f12_title"] == "Следующий пит-стоп"
    assert pit_strings("zh")["f12_title"] == "下次进站"
    assert pit_strings("tr")["f12_title"] == "Sonraki pit stop"
    assert pit_strings("xx") == pit_strings("en")
    assert pit_strings("es")["f12_title"] == "Próxima parada"
    assert pit_strings("en")["f12_title"] == "Next stop"
    assert "combustible" in pit_strings("es")["f12_cancel_note"]
    assert "fuel" in pit_strings("en")["f12_cancel_note"].lower()
    assert "symmetry" in pit_strings("en")["f12_cancel_note"].lower()
    assert "simetría" in pit_strings("es")["f12_cancel_note"]


_BROWSER = r"""
const assert = require("node:assert/strict");
workspace = {dataset:{view:"driver"},classList:{toggle(){}}};
let now = 100;
const timers = new Map(), nodes = new Map(), listeners = {};
Date.now = ()=>now;
globalThis.setTimeout = (fn,ms)=>{timers.set(fn,now+ms);return fn;};
globalThis.clearTimeout = fn=>timers.delete(fn);
function advance(ms) {
  now += ms;
  for (const [fn,time] of [...timers]) if (time<=now && timers.delete(fn)) fn();
}
globalThis.window = {addEventListener(key,fn){assert.ok(!listeners[key]);listeners[key]=fn;}};
globalThis.document = {getElementById(id) {
  if (!nodes.has(id)) nodes.set(id,{
    value:"",hidden:id==="open-next-stop",handlers:{},classList:{toggle(){}},
    focus(options){document.activeElement=this;this.focusOptions=options;},
    before(child){child.nextElementSibling=this;},
    closest(){return $(id+"-group");},querySelector(selector){return $(id+" "+selector);},
    getBoundingClientRect(){return {top:8,bottom:9};},
    addEventListener(key,fn){this.handlers[key]=fn;},
    setAttribute(k,v){this[k]=v;}, removeAttribute(k){delete this[k];}
  });
  return nodes.get(id);
}};
const p = key=>$("f12-"+key), panel = $("engineer-pits");
panel.hidden = true;
const set = (key,v)=>{p(key).value=v;p("draft").handlers.input({target:p(key)});};
const state = {live:true,flags:{yellow:[]},session:{track:"BL1",epoch:7,mode:"race"},me:{
    row:0, fuel_capacity_l:65, fuel_pct:40, fuel_laps:8, fuel_burn_pct_per_lap:5},
  rows:[{plid:3,name:"Me",me:true,stops:0}]};
function grant(key="abc") {
  pitGrant = key;
  syncPits(state);
  assert.equal(panel.hidden,false);
  panel.open = true;
}
const calls = [];
let respond = async()=>({status:200,json:async()=>({values:{}})});
globalThis.fetch = (path,opts)=>{calls.push({path,...opts});return respond(opts);};
const prepare = ()=>{set("fuel","14");p("prepare").onclick();};
"""


def _run(script: str, language: str = "en", *, setup: str = "") -> None:
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is needed to exercise the pit controls")
    labels = {
        "lang": language,
        "lap_down": "vuelta" if language == "es" else "lap",
        "laps_down": "vueltas" if language == "es" else "laps",
        "me_fuel_margin": "Meta ≈ {margin} v" if language == "es" else "Finish ≈ {margin} laps",
        **pit_strings(language),
    }
    page = PAGE.split("<script>", 1)[1].split("start();", 1)[0]
    js = f'"use strict";\n{setup}\n{page}\nT={json.dumps(labels)};\n{_BROWSER}\n'
    js += "(async()=>{\n" + script + "\n})().catch(err=>{console.error(err);process.exitCode=1;});"
    subprocess.run(
        [node, "--unhandled-rejections=strict", "-"],
        input=js.encode(),
        timeout=8,
        check=True,
    )


def test_lap_labels_and_fuel_use_the_displayed_number_in_each_language():
    _run(
        """
        T.lap_down = "круг";
        T.laps_down = "кругов";
        assert.equal(fuelLaps(21, 0), "21 круг");
        assert.equal(fuelLaps(22, 0), "22 круга");
        assert.equal(fuelLaps(12, 0), "12 кругов");
        assert.equal(fuelLaps(3.2), "3,2 круга");
        assert.equal(lapUnit(-14), "кругов");
        assert.equal(lapUnit(-4), "круга");
        assert.equal(lapLabel(7, true), "К7");
        T.lang = "zh";
        assert.equal(lapLabel(7, true), "第7圈");
        assert.equal(lapLabel(7), "第7圈");
        T.lang = "tr";
        T.lap_down = T.laps_down = "tur";
        assert.equal(lapLabel(7, true), "T7");
        assert.equal(fuelLaps(1, 0), "1 tur");
        assert.equal(fuelLaps(3.2), "3,2 tur");
        """,
        "ru",
    )


def test_last_stop_is_read_only_even_when_pit_access_expires():
    _run(
        r"""
        T.zone_fl = "delantera izquierda";
        const stop = {number:2, time_ms:8420, laps_done:18, refuel:true, setup:true,
          tyres:{RL:null,RR:null,FL:"R2",FR:"R2"}, zones:["fl"], fuel_laps:12.4, margin_laps:0.8};
        const report = lastStop(stop);
        assert.match(report,/Última parada · 2.*8,420 s.*18.*12,4 vueltas.*Meta ≈ \+0,8 v/);
        assert.match(report,/FL.*R2.*FR.*R2.*RL.*Conservada.*RR.*Conservada/);
        assert.match(report,/Repostaje.*notice repaired.*delantera izquierda.*Reglaje ajustado/);
        assert.doesNotMatch(report,/<button|<input|%/);
        grant();
        disablePits();
        assert.equal(lastStop(stop),report);
        assert.equal(calls.length,0);
        assert.equal(lastStop(null),"");
        assert.equal(lastStop({time_ms:0}),"");
        const orphan = lastStop({time_ms:12030});
        assert.match(orphan,/12,030 s.*Sin detalle/);
        assert.doesNotMatch(orphan,/Autonomía|notice|R1|Conservada|Reglaje|Repostaje/);
        const partial = lastStop({time_ms:3500,zones:[],tyres:{FR:"<b>R1</b>"},margin_laps:-0.2});
        assert.match(partial,/fuel-margin bad.*−0,2 v.*FL.*—.*FR.*&lt;b&gt;R1/);
        assert.doesNotMatch(partial,/notice|Conservada|<b>R1/);
        """,
        "es",
    )


def test_shortcut_reopens_and_reveals_only_an_authorised_pit_panel():
    _run(
        r"""
        const shortcut = $("open-next-stop"), driver = $("driver");
        syncPits(state);
        assert.ok(shortcut.hidden);
        grant();
        assert.ok(!shortcut.hidden);
        driver.scrollTop = 0;
        driver.getBoundingClientRect = () => ({top:140,bottom:740});
        panel.getBoundingClientRect = () => ({top:950-driver.scrollTop,bottom:1930-driver.scrollTop});
        panel.open = false;
        shortcut.onclick();
        assert.equal(panel.open,true);
        assert.equal(document.activeElement,panel.querySelector("summary"));
        assert.equal(driver.scrollTop,802);
        panel.handlers.toggle();
        assert.equal(driver.scrollTop,802);
        set("fuel","14");
        driver.scrollTop = 10;
        shortcut.onclick();
        assert.equal(driver.scrollTop,802);
        assert.equal(p("fuel").value,"14");
        advance(4000);
        assert.ok(shortcut.hidden && panel.hidden);
        shortcut.onclick();
        assert.equal(panel.open,false);
        assert.equal(calls.length,0);
        """
    )


def test_draft_feedback_and_back_are_visible_without_focusing_an_input_on_return():
    _run(
        r"""
        grant();
        const driver = $("driver"), group = p("rcamber_r").closest(".pit-wheel");
        driver.scrollTop = 500;
        driver.getBoundingClientRect = () => ({top:100,bottom:600});
        const place = (node,y,h) => {
          node.getBoundingClientRect = () => ({top:y-driver.scrollTop,bottom:y+h-driver.scrollTop});
        };
        place(p("status"),350,36);
        place(group,390,48);
        set("rcamber_r","-9");
        p("prepare").onclick();
        assert.equal(p("rcamber_r")["aria-describedby"],"f12-status");
        assert.equal(p("status").nextElementSibling,group);
        assert.equal(driver.scrollTop,242);
        set("rcamber_r","-2.5");
        assert.equal(p("rcamber_r")["aria-describedby"],undefined);
        p("prepare").onclick();
        driver.scrollTop = 550;
        p("edit").onclick();
        assert.equal(p("rcamber_r").value,"-2.5");
        assert.equal(document.activeElement,group);
        assert.ok(group.focusOptions.preventScroll);
        assert.equal(driver.scrollTop,282);
        assert.equal(calls.length,0);
        p("prepare").onclick();
        driver.scrollTop = 530;
        place(p("results"),390,100);
        await p("send").onclick();
        assert.equal(p("status").nextElementSibling,p("results"));
        assert.equal(p("status").textContent,T.f12_sent);
        assert.equal(driver.scrollTop,242);
        assert.equal(calls.length,1);
        """
    )


def test_opening_the_draft_only_scrolls_the_driver_panel_as_far_as_needed():
    _run(
        r"""
        grant();
        const driver = $("driver");
        driver.scrollTop = 100;
        driver.getBoundingClientRect = () => ({top:200,bottom:750});
        panel.getBoundingClientRect = () => ({top:540,bottom:1150});
        panel.handlers.toggle();
        assert.equal(driver.scrollTop,432);  // Keep the summary in sight on a short screen.
        panel.getBoundingClientRect = () => ({top:420,bottom:780});
        panel.handlers.toggle();
        assert.equal(driver.scrollTop,470);  // Reveal the final fields on a tall screen.
        panel.getBoundingClientRect = () => ({top:260,bottom:690});
        panel.handlers.toggle();
        workspace.dataset.view="overview";
        panel.getBoundingClientRect = () => ({top:710,bottom:1200});
        panel.handlers.toggle();
        workspace.dataset.view="driver";
        panel.open=false;
        panel.handlers.toggle();
        assert.equal(driver.scrollTop,470);
        assert.equal(calls.length,0);
        """
    )


@pytest.mark.parametrize("language", ["fr", "de", "it", "pt", "ru", "zh", "tr"])
def test_local_decimal_inputs_keep_the_same_pit_command(language):
    _run(
        r"""
        grant();
        set("fuel","14,0");
        assert.ok(p("volume").textContent.includes(T.lang === "zh" ? "19.5 L" : "19,5 L"));
        set("fcamber_l","-2,5");
        set("fpressure_l","1,2");
        p("prepare").onclick();
        assert.equal(calls.length,0);
        await p("send").onclick();
        assert.equal(calls.length,1);
        const order = JSON.parse(calls[0].body);
        assert.equal(order.fuel,"30");
        assert.equal(order.fcamber_l,"-2.5");
        assert.equal(order.fpressure_l,"1.2");
        """,
        language=language,
    )


def test_confirm_exact_fields_and_render_the_game_reply_in_spanish():
    _run(
        r"""
        grant();
        assert.equal(p("title").textContent,"Próxima parada");
        assert.ok(p("draft").innerHTML.includes("repairing"));
        assert.equal(p("symmetric").value,"no");
        assert.ok(!p("fcamber_l").disabled && p("fcamber").disabled);
        assert.equal(p("wheels").hidden,false);
        assert.equal(p("axles").hidden,true);
        assert.equal(p("copy").hidden,true);
        assert.ok(p("draft").innerHTML.includes("Autonomía al salir (vueltas)"));
        assert.doesNotMatch(p("draft").innerHTML,/<details|f12-more/);
        set("fuel","14");
        assert.match(p("volume").textContent,/\+6,0 vueltas · 19,5 L/);
        set("tyres","always");
        set("repair","yes");
        set("symmetric","no");
        set("ftyre","hybrid");
        set("fcamber_l","-2,5");
        set("fpressure_l","1,2");
        set("fwing","3");
        p("prepare").onclick();
        assert.equal(p("review").hidden,false);
        assert.ok(p("order").innerHTML.includes("Siempre"));
        assert.ok(p("order").innerHTML.includes("Delante · Caída (°) · Izquierda"));
        assert.equal(calls.length,0);
        const plan = {fuel:"30",tyres:"always",repair:"yes",symmetric:"no",ftyre:"hybrid",
          fcamber_l:"-2.5",fpressure_l:"1.2",fwing:"3"};
        respond = async()=>({status:200,json:async()=>({values:{...plan,fpressure_l:"1.20 bar",
          ftyre:"super",fwing:"4",repair:undefined}})});
        await p("send").onclick();
        assert.equal(calls.length,1);
        const req = calls[0];
        assert.deepEqual(JSON.parse(req.body),plan);
        assert.deepEqual(req.headers,{"Content-Type":"application/json",Authorization:"Bearer abc"});
        assert.equal(req.method,"POST");
        assert.equal(req.path,"pits");
        assert.equal(req.mode,"same-origin");
        assert.equal(req.credentials,"same-origin");
        assert.equal(req.redirect,"error");
        assert.equal(req.cache,"no-store");
        assert.equal(p("fuel").value,"");
        assert.equal(p("status").textContent,T.f12_sent);
        const html = p("results").innerHTML;
        assert.equal(html.match(/Ajustado por LFS/g).length,2);
        assert.ok(html.includes("Hybrid → Road Super") && html.includes("3 → 4"));
        assert.ok(html.includes("Sin confirmar") && html.includes("1,2"));
        assert.match(html,/Repostaje.*\+6,0 vueltas/);
        assert.doesNotMatch(html,/%/);
        set("fuel","10");
        assert.equal(p("volume").textContent,"Si paras ahora · +2,0 vueltas · 6,5 L");
        for (const missing of [null,undefined,NaN,0,-1,"65"]) {
          state.me.fuel_capacity_l = missing;
          syncPits(state);
          assert.equal(p("volume").textContent,"Si paras ahora · +2,0 vueltas");
        }
        set("fuel","11");
        assert.equal(p("volume").textContent,"Si paras ahora · +3,0 vueltas");
        state.me.fuel_pct = null;
        syncPits(state);
        assert.equal(p("volume").textContent,"");
        """,
        "es",
    )


def test_fuel_projection_tracks_the_draft_and_review_without_changing_the_order():
    _run(
        r"""
        state.session.laps_total = 12;
        state.rows[0].lap = 3;
        Object.assign(state.me, {fuel_pct:40, fuel_laps:8, fuel_burn_pct_per_lap:5,
          fuel_margin_laps:-1.6, fuel_capacity_l:null});
        grant();
        const view = ()=>p("projection").innerHTML;
        assert.equal(view(),"");
        set("fuel","0");
        assert.match(view(),/8,0 vueltas.*Hasta meta.*9,6 vueltas.*fuel-margin bad.*−1,6 v/);
        set("fuel","9,6");
        assert.match(view(),/9,6 vueltas.*fuel-margin low.*Meta ≈ 0,0 v/);
        set("fuel","10");
        assert.match(view(),/10,0 vueltas.*fuel-margin low.*\+0,4 v/);
        set("fuel","10.2");
        assert.match(view(),/fuel-margin good.*\+0,6 v/);
        for (const invalid of ["","1.23","-1","NaN"]) {
          set("fuel",invalid);
          assert.equal(view(),"");
        }
        set("fuel","11");
        const draft = view();
        assert.match(draft,/Tras repostar.*11,0 vueltas.*9,6 vueltas.*fuel-margin good.*\+1,4 v/);
        assert.doesNotMatch(draft,/%/);
        p("prepare").onclick();
        assert.equal(view(),draft);
        assert.equal(calls.length,0);
        state.rows[0].lap = 4;
        Object.assign(state.me,{fuel_pct:37,fuel_laps:7.4});
        syncPits(state);
        assert.match(view(),/11,0 vueltas.*9,0 vueltas.*\+2,0 v/);
        assert.equal(p("status").textContent,T.f12_update);
        assert.equal(p("review").hidden,true);
        await p("send").onclick();
        assert.equal(calls.length,0);
        p("prepare").onclick();
        assert.doesNotMatch(p("order").innerHTML,/%/);
        await p("send").onclick();
        assert.deepEqual(JSON.parse(calls[0].body),{fuel:"18"});
        assert.equal(view(),"");
        """,
        "es",
    )


def test_fuel_projection_caps_the_tank_and_drops_unreliable_finish_margins():
    _run(
        r"""
        state.session.laps_total = 22;
        state.rows[0].lap = 3;
        state.me.fuel_pct = 95;
        state.me.fuel_burn_pct_per_lap = null;
        grant();
        set("fuel","22");
        const view = ()=>p("projection").innerHTML;
        assert.match(view(),/Waiting for fuel use data.*20 laps/);
        assert.doesNotMatch(view(),/fuel-margin/);
        p("prepare").onclick();
        assert.equal(p("review").hidden,true);
        assert.match(p("status").textContent,/Waiting for fuel use data/);
        Object.assign(state.me,{fuel_burn_pct_per_lap:5, fuel_laps:19, fuel_margin_laps:-0.5});
        syncPits(state);
        assert.match(view(),/20\.0 laps.*19\.5 laps.*fuel-margin good.*\+0\.5 laps/);
        assert.match(p("volume").textContent,/3.3 L.*exceeds the range/);
        for (const bad of [null,undefined,0,-1,Infinity,NaN]) {
          state.me.fuel_burn_pct_per_lap = bad;
          syncPits(state);
          assert.doesNotMatch(view(),/fuel-margin|NaN|Infinity|20\.0 laps/);
        }
        state.me.fuel_burn_pct_per_lap = 5;
        for (const edit of [
          ()=>state.rows[0].laps_down = 1,
          ()=>{state.rows[0].laps_down = 0; state.flags.finish = true;},
          ()=>{state.flags.finish = false; state.session.laps_total = null;},
          ()=>{state.session.laps_total = 22; state.me.fuel_margin_laps = null;},
          ()=>state.me.fuel_margin_laps = 12
        ]) {
          edit();
          syncPits(state);
          assert.match(view(),/20\.0 laps/);
          assert.doesNotMatch(view(),/fuel-margin|To the flag/);
        }
        state.me.fuel_margin_laps = -0.5;
        for (const mode of ["practice","qualifying"]) {
          state.session.mode = mode;
          grant();
          set("fuel","22");
          assert.match(view(),/20\.0 laps/);
          assert.doesNotMatch(view(),/fuel-margin|To the flag|Laps left/);
        }
        p("cancel").onclick();
        assert.equal(view(),"");
        assert.equal(calls.length,0);
        """
    )


def test_target_is_total_range_and_rounds_up_only_the_extra_fuel():
    _run(
        r"""
        grant();
        const order = async(target,expected) => {
          set("fuel",target);
          p("prepare").onclick();
          assert.equal(p("review").hidden,false);
          assert.doesNotMatch(p("projection").innerHTML+p("order").innerHTML,/%|NaN|undefined/);
          if (expected==="0") assert.match(p("order").innerHTML,/No refuelling/);
          await p("send").onclick();
          assert.deepEqual(JSON.parse(calls.at(-1).body),{fuel:expected});
        };
        // 40% on board at 5% per lap. The next whole tank unit buys 0.2 laps.
        set("fuel","8.1");
        assert.match(p("projection").innerHTML,/8\.2 laps/);
        await order("8.1","1");
        await order("8,2","1");
        await order("8.5","3");
        await order("8","0");
        await order("7","0");
        await order("21","60");
        Object.assign(state.me,{fuel_burn_pct_per_lap:2.5,fuel_pct:23.25,fuel_laps:9.3});
        syncPits(state);
        await order("10.1","2");
        state.me.fuel_burn_pct_per_lap = null;
        syncPits(state);
        await order("0","0");
        set("fuel","");
        set("repair","no");
        p("prepare").onclick();
        await p("send").onclick();
        assert.deepEqual(JSON.parse(calls.at(-1).body),{repair:"no"});
        """
    )


def test_review_does_not_send_and_tyre_rules_are_separate_from_compounds():
    _run(
        r"""
        grant();
        set("tyres","wear");
        set("wear","25");
        p("prepare").onclick();
        assert.equal(calls.length,0);
        assert.equal(p("send").textContent,"Confirmar y enviar");
        assert.equal(p("edit").textContent,"Volver");
        p("edit").onclick();
        await p("send").onclick();
        assert.equal(calls.length,0);
        set("tyres","");
        set("ftyre","r2");
        set("rtyre","r3");
        p("prepare").onclick();
        assert.equal(calls.length,0);
        assert.match(p("order").innerHTML,/Compuesto delantero.*R2.*Compuesto trasero.*R3/);
        assert.doesNotMatch(p("order").innerHTML,/desgaste|cambiar gomas/i);
        await p("send").onclick();
        await p("send").onclick();
        assert.equal(calls.length,1);
        assert.deepEqual(JSON.parse(calls[0].body),{ftyre:"r2",rtyre:"r3"});
        """,
        "es",
    )


def test_visible_wheel_controls_apply_only_to_the_chosen_corner():
    _run(
        r"""
        grant();
        for (const [prefix,side] of [["f","l"],["f","r"],["r","l"],["r","r"]]) {
          const pressure = prefix+"pressure_"+side, camber = prefix+"camber_"+side;
          assert.equal(p(pressure).disabled,false);
          assert.equal(p(camber).disabled,false);
          set(pressure,"1,35");
          set(camber,"-1.6");
          p("prepare").onclick();
          await p("send").onclick();
          assert.deepEqual(JSON.parse(calls.at(-1).body),
            {symmetric:"no",[pressure]:"1.35",[camber]:"-1.6"});
        }
        """
    )


def test_axle_wheel_and_wear_controls_drop_hidden_values_and_cancel_separately():
    _run(
        r"""
        grant();
        p("prepare").onclick();
        assert.equal(p("status").textContent,T.f12_empty);
        set("symmetric","no");
        set("rpressure_r","1.4");
        set("symmetric","yes");
        assert.equal(p("copy").hidden,false);
        assert.equal(p("wheels").hidden,true);
        assert.equal(p("axles").hidden,false);
        assert.ok(p("rpressure_r").disabled && !p("rpressure").disabled);
        assert.equal(p("rpressure_r").value,"");
        set("rpressure","1.55");
        set("tyres","wear");
        p("prepare").onclick();
        assert.equal(p("wear")["aria-invalid"],"true");
        set("wear","20");
        p("prepare").onclick();
        p("edit").onclick();
        await p("send").onclick();
        assert.equal(calls.length,0);
        p("prepare").onclick();
        await p("send").onclick();
        assert.deepEqual(JSON.parse(calls[0].body),{tyres:"20",symmetric:"yes",rpressure:"1.55"});
        set("fuel","0");
        set("tyres","wear");
        set("wear","10");
        set("tyres","never");
        assert.equal(p("wear").value,"");
        p("cancel").onclick();
        assert.ok(p("order").innerHTML.includes(T.f12_cancel_note));
        assert.equal(calls.length,1);
        await p("send").onclick();
        assert.deepEqual(JSON.parse(calls[1].body),{cancel:"yes"});
        assert.equal(p("status").textContent,T.f12_cancelled);
        assert.equal(p("results").innerHTML,"");
        """,
    )


def test_reject_invalid_numbers_but_allow_other_cars_ranges():
    _run(
        r"""
        grant();
        set("symmetric","yes");
        for (const [key,invalid] of [
          ["fuel",["-1","1.22","2,0.1","NaN","1e2"]],
          ["fpressure",["0","-1","1.123","100"]],
          ["fcamber",["0.11","0.1.1","NaN","-4.6","5"]],
          ["fwing",["181","-181","1.5"]]
        ]) {
          for(const bad of invalid) {
            set(key,bad);
            p("prepare").onclick();
            assert.equal(p(key)["aria-invalid"],"true",bad);
            assert.equal(p("review").hidden,true);
          }
          set(key,"");
        }
        set("tyres","wear");
        for (const bad of ["0","100","0.1"]) {
          set("wear",bad);
          p("prepare").onclick();
          assert.equal(p("wear")["aria-invalid"],"true");
        }
        set("tyres","never");
        set("fpressure","2.21");
        set("fwing","32");
        set("fcamber","-3.5");
        set("fuel","0");
        p("prepare").onclick();
        assert.equal(p("review").hidden,false);
        assert.equal(calls.length,0);
        """,
    )


def test_requires_live_driver_and_permission_and_forgets_all_previous_entries():
    _run(
        r"""
        syncPits(state);
        assert.equal(panel.hidden,true);
        for (const bad of [null,{...state,me:null},{...state,live:false},{...state,rows:[]},
          {...state,session:{waiting_driver:true}},{...state,session:{replay:true}},
          {...state,rows:[{plid:3,pit:true}]},{...state,rows:[{plid:3,finished:true}]},
          {...state,rows:[{plid:3,events:{retired:true}}]}]) {
          pitGrant = "abc";
          syncPits(bad);
          assert.equal(panel.hidden,true);
          assert.equal(pitGrant,"");
        }
        pitGrant = "abc";
        globalThis.LFS_REMOTE = {engineer:false};
        syncPits(state);
        assert.equal(panel.hidden,true);
        globalThis.LFS_REMOTE.engineer = true;
        grant();
        for (const change of [()=>state.session.epoch++,()=>state.rows[0].plid++,
          ()=>state.rows[0].stops++,()=>pitGrant="replacement"]) {
          panel.open = true;
          prepare();
          change();
          syncPits(state);
          assert.equal(panel.open,false);
          assert.equal(p("fuel").value,"");
          assert.equal(p("review").hidden,true);
          await p("send").onclick();
        }
        for (const lose of [()=>syncPits(null),()=>advance(4000),()=>listeners.pagehide(),
          ()=>{pitGrant="";syncPits(state);},()=>{leaving=true;syncPits(state);leaving=false;}]) {
          grant();
          prepare();
          lose();
          assert.ok(panel.hidden && p("draft").disabled && p("send").disabled);
          assert.equal(p("fuel").value,"");
          assert.equal(p("order").innerHTML,"");
          await p("send").onclick();
        }
        assert.equal(calls.length,0);
        """,
    )


def test_stale_reply_cannot_overwrite_a_different_drivers_plan():
    _run(
        r"""
        grant();
        let reply;
        respond = ()=>new Promise(resolve=>reply=resolve);
        prepare();
        const previous = p("send").onclick();
        await p("send").onclick();
        assert.equal(calls.length,1);
        syncPits(null);
        assert.ok(calls[0].signal.aborted);
        grant("new-driver");
        set("fuel","15");
        reply({status:200,json:async()=>({values:{fuel:"30"}})});
        await previous;
        assert.equal(p("fuel").value,"15");
        assert.equal(p("status").textContent,"");
        assert.equal(p("results").innerHTML,"");
        """,
    )


def test_missing_or_interrupted_receipt_never_confirms_an_order_or_a_cancellation():
    _run(
        r"""
        grant();
        for (const cancel of [false,true]) {
          for (const body of [null, {}, {values:[]}, "<html>offline</html>"]) {
            const earlier = calls.length;
            respond = async()=>({status:200,json:async()=>{
              if (typeof body === "string") throw SyntaxError();
              return body;
            }});
            if (cancel) p("cancel").onclick(); else prepare();
            await p("send").onclick();
            assert.equal(p("status").textContent,T.f12_unknown);
            assert.equal(p("results").innerHTML,"");
            await p("send").onclick();
            assert.equal(calls.length,earlier+1);
          }
        }
        """,
    )


def test_no_repeat_on_timeout_server_error_or_revocation():
    _run(
        r"""
        grant();
        for (const [status,text] of [[400,T.f12_rejected],[409,T.f12_busy],[429,T.f12_wait],
          [500,T.f12_unknown],[0,T.f12_unknown]]) {
          const earlier = calls.length;
          respond = async()=>{if (!status) throw Error(); return {status};};
          prepare();
          await p("send").onclick();
          assert.equal(p("status").textContent,text);
          await p("send").onclick();
          assert.equal(calls.length,earlier+1);
        }
        respond = opts=>new Promise((resolve,reject)=>opts.signal.addEventListener("abort",()=>reject(Error())));
        prepare();
        const waiting = p("send").onclick();
        advance(3500);
        syncPits(state);
        advance(3500);
        await waiting;
        assert.ok(calls.at(-1).signal.aborted);
        assert.equal(p("status").textContent,T.f12_unknown);
        respond = async()=>({status:403});
        prepare();
        await p("send").onclick();
        syncPits(state);
        assert.equal(panel.hidden,true);
        grant("new");
        assert.equal(calls.length,7);
        """,
    )


_LOCAL_LINK = r"""
const operatorSecret = "p0_Q".repeat(10);
const pageUrl = "http://localhost:8765/";
globalThis.location = {hash:"#pits="+operatorSecret, href:pageUrl+"#pits="+operatorSecret,protocol:"http:"};
globalThis.history = {replaceState(state,title,url) {
  if (url!==pageUrl) throw Error("Unexpected link");
  location.hash = "";
  location.href = url;
}};
"""

_TIMING = r"""
draw = updateTrack = updateSectorLights = drawHeader = syncFollow = stopMotion = closeDriverMenu = ()=>{};
resetTrack = resetLog = resetWheels = restInstruments = ()=>{};
let token = "from-timing";
respond = async opts=>({ok:true,status:200,headers:{get:k=>k==="X-LFS-Pits" ? token : null},
  json:async()=>opts.method === "POST" ? {values:{fuel:"30"}} : state});
"""


def test_local_fragment_only_authenticates_the_timing_request():
    _run(
        _TIMING
        + r"""
        assert.equal(location.hash,"");
        assert.equal(location.href,pageUrl);
        for (const path of ["strings.json","events.json","track.json","video.json"]) {
          await json(path);
          assert.equal(calls.at(-1).headers?.Authorization,undefined);
          assert.equal(pitGrant,"");
        }
        await tick();
        const request = calls.at(-1);
        assert.equal(request.path,"state.json");
        assert.equal(request.headers.Authorization,"Bearer "+operatorSecret);
        assert.equal(request.mode,"same-origin");
        assert.equal(request.credentials,"same-origin");
        assert.equal(request.redirect,"error");
        assert.equal(request.cache,"no-store");
        assert.equal(pitGrant,token);
        assert.equal(panel.hidden,false);
        prepare();
        await p("send").onclick();
        const order = calls.at(-1);
        assert.equal(order.path,"pits");
        assert.equal(order.headers.Authorization,"Bearer "+token);
        assert.ok(!JSON.stringify(order).includes(operatorSecret));
        assert.ok(!JSON.stringify(state).includes(token));
        prepare();
        token = null;
        await tick();
        assert.equal(pitGrant,"");
        assert.equal(panel.hidden,true);
        assert.equal(p("fuel").value,"");
        token = "next-grant";
        await tick();
        assert.equal(pitGrant,token);
        prepare();
        respond = async()=>{ throw Error("Disconnected"); };
        await tick();
        assert.equal(pitGrant,"");
        assert.ok(panel.hidden && p("review").hidden);
        """,
        setup=_LOCAL_LINK,
    )


@pytest.mark.parametrize(
    "setup",
    [
        "",
        _LOCAL_LINK + 'location.hash="#pits=short";',
        _LOCAL_LINK + 'location.protocol="file:";',
        _LOCAL_LINK + "history.replaceState=()=>{throw Error()};",
        _LOCAL_LINK + "globalThis.LFS_REMOTE={engineer:false};",
    ],
)
def test_no_local_secret_or_controls_for_an_ordinary_link_or_spectator(setup):
    _run(
        _TIMING
        + r"""
        await tick();
        assert.equal(calls.length,1);
        assert.equal(calls[0].headers?.Authorization,undefined);
        assert.equal(pitGrant,"");
        assert.ok(panel.hidden);
        """,
        setup=setup,
    )


def test_remote_engineer_uses_only_the_approved_header_and_loses_the_plan_when_waiting():
    _run(
        _TIMING
        + r"""
        await tick();
        assert.equal(calls[0].headers?.Authorization,undefined);
        assert.equal(calls[0].mode,"same-origin");
        assert.equal(pitGrant,"from-timing");
        assert.equal(panel.hidden,false);
        prepare();
        await p("send").onclick();
        assert.equal(calls[1].headers.Authorization,"Bearer "+token);
        assert.ok(!JSON.stringify(calls).includes(operatorSecret));
        prepare();
        state.session.waiting_driver = true;
        await tick();
        assert.equal(pitGrant,"");
        assert.equal(p("fuel").value,"");
        assert.equal(panel.hidden,true);
        state.session.waiting_driver = false;
        await tick();
        assert.equal(panel.hidden,false);
        state.me = null;
        await tick();
        assert.equal(pitGrant,"");
        assert.equal(panel.hidden,true);
        """,
        setup=_LOCAL_LINK + "globalThis.LFS_REMOTE={engineer:true};",
    )
