"""The car, the flags and the controls of the engineer's page, with the signs of the overlay."""

from __future__ import annotations

import json
import re

import pytest

from lfs_telemetry import signs
from lfs_telemetry.app.observer_page import PAGE
from tests.test_observer_server import _DRIVER_DOM, _WHEEL_CLOCK, _run_page_script

_MARKUP = PAGE.split("<script>", 1)[0]


def test_the_page_draws_the_shapes_of_the_overlay():
    drawn = json.loads(re.search(r"const SIGNS = (.*?), GRIP = ", PAGE)[1])
    assert set(drawn) == set(signs.SIGNS)
    for name, sign in signs.SIGNS.items():
        assert drawn[name] == json.loads(json.dumps(sign._asdict())), name
    # The fuel, the finish and the fuel lamp of the dashboard are the same drawings.
    for use in ('signIcon("pump")', 'signIcon("chequered")', 'signArt("pump")'):
        assert use in PAGE


def test_a_tyre_has_the_colours_of_the_overlay():
    pytest.importorskip("PySide6")
    pytest.importorskip("pyqtgraph")
    from lfs_telemetry.studio.widgets.live_modules import tyre_risk

    colours = dict(re.findall(r"\.tyre\[data-level=(\w+)\] \{ --level: (#[\da-f]{6}); \}", PAGE))
    assert list(colours) == list(signs.GRIP_LEVELS)
    for level, (low, high) in signs.GRIP_LEVELS.items():
        for pct in (low, high):
            band = tyre_risk._reserve_band(pct)
            assert colours[level] == tyre_risk._BAND_COLORS[band].name(), (level, pct)
    absent = re.search(r"\.tyre \{ --level: (#[\da-f]{6});", PAGE)[1]
    assert absent == tyre_risk._BAND_COLORS[tyre_risk._reserve_band(None)].name()
    # Every whole per cent has one level, so no tyre can lose its colour.
    levels = [
        [name for name, (low, high) in signs.GRIP_LEVELS.items() if low <= pct <= high]
        for pct in range(101)
    ]
    assert all(len(found) == 1 for found in levels)


def test_a_tyre_is_as_full_as_its_grip_and_lights_up_whole():
    _run_page_script(
        _DRIVER_DOM
        + _WHEEL_CLOCK
        + r"""
T = {lang:"es",me_grip:"Agarre",me_no_grip:"Sin lectura",me_lock:"Bloqueo",me_slide:"Derrape"};
const tyre = $("tyre-FL"), fill = $("level-FL"), lights = $("lights-FL"), name = $("grip-FL");
const show = (grip, active=[]) => { fl.grip_pct = grip; fl.active = active; drawTyres(); };
const seen = () => [tyre.getAttribute("data-level"),fill.style.transform,name.textContent];
show(80);
assert.deepEqual(seen(),["good","scaleY(0.8)","FL · Agarre 80 %"]);
assert.equal(lights.innerHTML,"");
// It follows the grip in two readings, as the overlay does.
show(0);
assert.deepEqual(seen(),["good","scaleY(0.4)","FL · Agarre 40 %"]);
for (const [value,colour] of [[0,"near"],[0,"past"],[0,"past"],[0,"past"],[0,"past"],[0,"past"],[0,"far"]]) {
  show(value);
  assert.equal(seen()[0],colour,seen().join());
}
assert.equal(seen()[2],"FL · Agarre 0 %");
// In the air it has no figure, and it does not start again from the last one.
show(null);
assert.deepEqual(seen(),["none","scaleY(0)","FL · Sin lectura"]);
show(20);
assert.deepEqual(seen(),["near","scaleY(0.2)","FL · Agarre 20 %"]);
// One event takes the whole tyre. Two of them share it, in the order of the overlay.
show(20,["lock"]);
const stops = () => Array.from(lights.innerHTML.split('class="lamp"')[1].split("</linearGradient>")[0]
  .matchAll(/class="(\w+)" offset="([\d.]+)"/g),m => m.slice(1).join(" "));
assert.deepEqual(stops(),["lock 0","lock 1"]);
assert.ok(lights.innerHTML.includes(SIGNS.lock.solid) && !lights.innerHTML.includes("tyre-seam"));
assert.equal(name.textContent,"FL · Bloqueo");
const writes = lights.writes;
show(20,["lock"]);
assert.equal(lights.writes,writes);
show(20,["slide","lock","<fake>"]);
assert.deepEqual(stops(),["lock 0","lock 0.5","slide 0.5","slide 1"]);
assert.ok(lights.innerHTML.includes("tyre-seam") && lights.innerHTML.includes(SIGNS.slide.lines));
assert.equal(name.textContent,"FL · Bloqueo · Derrape");
assert.ok(!lights.innerHTML.includes("fake"));
// Each tyre has gradients of its own: an id shared by two would paint the wrong one.
rr.active = ["lock"];
show(20,["lock"]);
const ids = html => Array.from(html.matchAll(/id="([^"]+)"/g),m => m[1]);
assert.deepEqual(ids(lights.innerHTML),["glow-FL","lamp-FL"]);
assert.deepEqual(ids($("lights-RR").innerHTML),["glow-RR","lamp-RR"]);
// Without a signal nothing is lit and nothing is full.
state.live = false;
drawTyres();
assert.deepEqual(seen(),["none","scaleY(0)","FL · Sin lectura"]);
assert.equal(lights.innerHTML,"");
"""
    )


def test_the_two_flag_lamps_are_always_there_and_lit_by_their_own_flag():
    _run_page_script(
        _DRIVER_DOM
        + r"""
T = {me_blue:"Blue flag",me_yellow:"Yellow flag"};
const own = {plid:1,pos:2,name:"Me",lap:3}, other = {plid:2,pos:1,name:"Other",lap:3};
const state = {live:true,session:{mode:"race"},rows:[other,own],me:{row:1,tyres:[]},flags:{yellow:[]}};
const lamps = () => {
  drawDriver(state);
  return Array.from($("driver-times").innerHTML.matchAll(
    /class="flag-lamp (\w+)( on)?" role="img" title="([^"]+)" aria-label="\3" aria-hidden="(\w+)"/g),
    m => [m[1],!!m[2],m[3],m[4]]);
};
assert.deepEqual(lamps(),[["blue",false,"Blue flag","true"],["yellow",false,"Yellow flag","true"]]);
other.blue = true;  // a blue flag for somebody else is not this driver's
assert.deepEqual(lamps().map(lamp => lamp[1]),[false,false]);
own.blue = true;
assert.deepEqual(lamps().map(lamp => lamp.slice(1)),[[true,"Blue flag","false"],[false,"Yellow flag","true"]]);
own.blue = false;
state.flags.yellow = ["Other"];
assert.deepEqual(lamps().map(lamp => lamp[1]),[false,true]);
"""
    )
    # Greyed out without a signal, they must not go on telling a flag.
    lit = re.findall(r"([^{}]*\.flag-lamp\.\w+\.on) \{", PAGE)
    assert len(lit) == 2 and all("#driver:not(.offline)" in rule for rule in lit)


def test_the_header_has_the_yellow_lamp_beside_the_drivers_it_warns_of():
    _run_page_script(
        _DRIVER_DOM
        + r"""
T = {me_yellow:"Yellow flag",flag_yellow:"Yellow",flag_green:"Green",flag_finish:"Finish"};
const names = ["A","B","C",'D"<'], flag = $("flag");
const rows = names.map((name,i) => ({plid:i+1,pos:i+1,name,lap:3}));
const show = (yellow,finish = false,lost = false) => {
  drawHeader({live:true,session:{mode:"race"},rows,flags:{yellow,finish}},lost);
  const [lamp,lit] = flag.innerHTML.match(
    /^<span class="flag-lamp yellow( on)?" role="img" title="Yellow flag"[^>]*><\/span>/);
  return [!!lit,flag.className,flag.innerHTML.slice(lamp.length)];
};
// Dark but in place, and alone: a blue flag is for one driver.
assert.deepEqual(show([]),[false,"flag green","Green"]);
assert.deepEqual(show(names),[true,"flag yellow",'<span class="flag-label">Yellow</span>'
  + '<span class="yellow-drivers" title="A, B, C, D&quot;&lt;">A, B, C…</span>']);
// The chequered flag takes the place of the names, never that of the lamp.
const won = signIcon("chequered") + "Finish";
assert.deepEqual(show(["B"],true),[true,"flag finish",won]);
assert.deepEqual(show([],true),[false,"flag finish",won]);
assert.equal(flag.hidden,false);
show(["B"],false,true);
assert.equal(flag.hidden,true);
"""
    )


def test_the_pedals_stand_in_the_order_they_have_in_the_car():
    controls = _MARKUP[_MARKUP.index('id="driver-inputs"') :]
    order = re.findall(r'<div class="control-level" id="input-(\w+)">', controls)
    assert order == ["clutch", "brake", "throttle", "steer"]
    # Upright, they fill from the floor.
    bar = re.search(r"\.control-level em \{([^}]*)\}", PAGE)[1]
    assert "transform-origin:bottom;" in bar
    assert "scaleX(" not in PAGE
