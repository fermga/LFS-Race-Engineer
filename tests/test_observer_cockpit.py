"""The instruments of the driver's overlay, on the page of the engineer."""

from __future__ import annotations

import json
import re

import pytest

from lfs_telemetry import signs
from lfs_telemetry.app.observer_page import PAGE
from tests.test_observer_server import _DRIVER_DOM, _run_page_script

_MARKUP = PAGE.split("<script>", 1)[0]
_CONTROLS = _MARKUP[_MARKUP.index('id="driver-inputs"') : _MARKUP.index('id="driver-extras"')]

#: The clock of the lamps that flash, in place of the browser's.
_BEAT = """
const beats = new Map(), motion = {matches:false};
const setInterval = (fn,ms) => { beats.set(fn,ms); return fn; }, clearInterval = fn => beats.delete(fn);
globalThis.matchMedia = () => motion;
"""


def _drawing(control: str) -> str:
    return _CONTROLS[_CONTROLS.index(f'id="input-{control}"') :].split("</svg>", 1)[0]


def test_the_pedals_and_the_wheel_are_the_drawings_of_the_overlay():
    order = re.findall(r'<div class="control-level" id="input-(\w+)">', _CONTROLS)
    assert order == ["steer", "clutch", "brake", "throttle"] == ["steer", *signs.PEDALS]
    for name, shape in signs.PEDALS.items():
        # The rubber, its edge and the outline that cuts the level.
        assert _drawing(name).count(f' d="{shape}"') == 3, name
        assert f' d="{signs.PEDAL_GROOVES[name]}"' in _drawing(name)
    # Upright, they fill from the floor.
    level = re.search(r"\.pedal-level \{([^}]*)\}", PAGE)[1]
    assert f"transform-origin:0 {signs.PEDAL_HEIGHT / 2:.0f}px;" in level
    assert re.findall(r' d="([^"]+)"', _drawing("steer")) == [
        signs.WHEEL_SPOKES,
        signs.WHEEL_RIM,
        signs.WHEEL_GRIPS,
        signs.WHEEL_MARK,
    ]


def test_the_controls_and_the_limiter_have_the_colours_of_the_overlay():
    pytest.importorskip("PySide6")
    from lfs_telemetry.studio import theme

    pedals = dict(re.findall(r"#input-(\w+) \{ --level:(#[\da-f]{6}); \}", PAGE))
    assert pedals == {name: colour.name() for name, colour in theme.PEDAL_COLORS.items()}
    mark = re.search(r"\.wheel-mark \{ fill:(#[\da-f]{6});", PAGE)[1]
    assert mark == theme.WHEEL_MARK_COLOR.name()
    limiter = re.search(r"\.flag-lamp\.limiter\.on \{([^}]*)\}", PAGE)[1]
    assert limiter.count(theme.LAMP_ORANGE.name()) == 3


def test_the_wheel_turns_as_far_as_on_the_overlay():
    turns = [[angle, signs.wheel_turn(angle)] for angle in (0, 2.5, -6.4, 30, 42.5, 60, -60)]
    assert turns[-1] == [-60, -signs.STEER_REACH]  # never past the point where it says a side
    _run_page_script(
        _DRIVER_DOM
        + f"for (const [angle,turn] of {json.dumps(turns)}) {{"
        + r"""
  moveDash({steer_deg:angle});
  assert.equal($("steer-wheel").style.transform,`rotate(${(-turn).toFixed(1)}deg)`,String(angle));
}
"""
    )


def test_the_gear_is_shown_in_the_colour_it_has_on_the_overlay():
    pytest.importorskip("PySide6")
    from lfs_telemetry.studio import theme

    colours = dict(re.findall(r"#gear\[data-gear=(\w)\] \{ color:(#[\da-f]{6}); \}", PAGE))
    assert colours == {"N": theme.OVERLAY_DRIVER.name(), "R": theme.OVERLAY_CAUTION.name()}
    _run_page_script(
        _DRIVER_DOM
        + r"""
for (const [gear,shown] of [["4","4"],["N","N"],["R","R"],[undefined,"—"]]) {
  drawInputs({gear});
  assert.deepEqual([$("gear").textContent,$("gear").dataset.gear],[shown,shown]);
}
"""
    )


def test_the_pedals_move_on_the_beat_and_their_figures_with_the_readings():
    _run_page_script(
        _DRIVER_DOM
        + r"""
T = {lang:"en"};
const level = id => $("bar-"+id).style.transform, figure = id => $("val-"+id).textContent;
drawInputs({throttle_pct:62.4,brake_pct:0});
moveDash({throttle_pct:62.4,brake_pct:0});
assert.deepEqual(["throttle","brake","clutch"].map(level),["scaleY(0.624)","scaleY(0.000)","scaleY(0.000)"]);
assert.deepEqual(["throttle","brake","clutch"].map(figure),["62%","0%","—"]);
assert.deepEqual(["brake","clutch"].map(id => $("input-"+id).classList.contains("missing")),[false,true]);
// Between two readings only the drawing goes on.
moveDash({throttle_pct:80});
assert.deepEqual([level("throttle"),figure("throttle")],["scaleY(0.800)","62%"]);
// A reading out of range is none.
drawInputs({throttle_pct:180});
moveDash({throttle_pct:180});
assert.deepEqual([level("throttle"),figure("throttle")],["scaleY(0.000)","—"]);
"""
    )


def test_the_gaps_have_one_decimal_and_say_which_car_comes_closer():
    _run_page_script(
        _DRIVER_DOM
        + r"""
T = {lang:"en",me_ahead:"Ahead",me_behind:"Behind",me_leader:"Leader",me_gaps:"Gaps to rivals",
     me_change:"Change per lap",me_per_lap:"{change}/lap"};
const state = {live:true,session:{mode:"race"},rows:[{pos:4},{pos:2}],me:{row:1,
  ahead:{plid:1,pos:1,name:"<A>",gap_s:1.849,gap_ms:9999,trend_s:-.21},
  behind:{plid:3,pos:3,name:"C",gap_ms:640,trend_s:-.12}}};
const shown = () => raceGaps(state).split("<li>").slice(1).map(row =>
  [row.replace(/<[^>]*>/g,"|").replace(/\|+/g,"|"),row.match(/class="trend (\w*)"/)?.[1]]);
// The driver gains on the car ahead, and the one behind gains on the driver.
assert.deepEqual(shown(),[["|▲|P1|&lt;A&gt;|1.8| s|−0.2/lap|","good"],["|▼|P3|C|0.6| s|−0.1/lap|","bad"]]);
state.me.ahead.trend_s = .3;
state.me.behind.trend_s = .3;
assert.deepEqual(shown().map(row => row[1]),["bad","good"]);
// Below a tenth nobody comes closer.
state.me.ahead.trend_s = -.04;
assert.deepEqual(shown()[0],["|▲|P1|&lt;A&gt;|1.8| s|±0.0/lap|",""]);
// On a lap without a clean reading there is no change, and no gap is made up.
state.me.ahead.trend_s = null;
state.me.behind = {plid:3,pos:3,name:"C",gap_s:null,gap_ms:null,trend_s:.3};
assert.deepEqual(shown().map(row => row[0]),["|▲|P1|&lt;A&gt;|1.8| s|","|▼|P3|C|—|"]);
// First and last, and a car ahead that the picture does not have.
state.me.ahead = state.me.behind = null;
assert.deepEqual(shown().map(row => row[0]),["|▲|—|","|▼|—|"]);
state.rows[1].pos = 1;
assert.deepEqual(shown().map(row => row[0]),["|▲|Leader|","|▼|—|"]);
// Outside a race the car on the road is not a rival, and an old gap is no gap.
for (const change of [{live:false},{session:{mode:"qualifying"}}]) {
  assert.equal(raceGaps({...state,...change}),"");
}
"""
    )


def test_the_limiter_flashes_only_while_the_car_is_too_fast_for_the_pit_lane():
    limit, band = signs.PIT_LIMIT_KMH, signs.PIT_SPEED_TOLERANCE_KMH
    _run_page_script(
        _DRIVER_DOM
        + _BEAT
        + f"const limit = {limit}, band = {band};"
        + r"""
T = {lang:"en",me_limiter:"Pit limiter"};
const lamp = (me,live = true) => {
  const [,on,title] = limiterLamp({live,me}).match(/class="flag-lamp limiter([ a-z]*)".* title="([^"]+)"/);
  return [on.trim(),title.split(" · ")[1]];
};
assert.deepEqual(lamp({limiter:true,speed_kmh:limit+band}),["on","80 km/h"]);
assert.deepEqual(lamp({limiter:true,speed_kmh:limit+band+.1}),["flash on","80 km/h"]);
// Some servers have another limit: the driver's overlay has it.
assert.deepEqual(lamp({limiter:true,speed_kmh:52,dash:{pit_limit_kmh:50}}),["flash on","50 km/h"]);
assert.deepEqual(lamp({limiter:true,speed_kmh:null}),["on","80 km/h"]);
assert.equal(beats.size,0);
// Without the limiter, a fast car is just a car on the track.
for (const limiter of [false,null]) assert.equal(lamp({limiter,speed_kmh:180})[0],"");
assert.equal(lamp({limiter:true,speed_kmh:180},false)[0],"");
"""
    )


def test_a_lamp_that_flashes_has_a_beat_that_a_new_frame_does_not_restart():
    _run_page_script(
        _DRIVER_DOM
        + _BEAT
        + r"""
T = {lang:"en"};
const dark = () => $("driver").classList.contains("unlit");
const drive = speed_kmh => limiterLamp({live:true,me:{limiter:true,speed_kmh}});
drive(120);
assert.deepEqual([...beats.values()],[COCKPIT.flash_ms]);
const [beatOnce] = beats.keys();
beatOnce();
assert.ok(dark());
drive(119);
assert.deepEqual([...beats.keys()],[beatOnce]);
assert.ok(dark());
beatOnce();
assert.ok(!dark());
// It never stops in the dark, whether the car slows down or its signal goes.
for (const end of [() => drive(70),() => restCockpit({live:true,me:{}})]) {
  drive(120);
  const [again] = beats.keys();
  again();
  assert.ok(dark());
  end();
  assert.equal(beats.size,0);
  assert.ok(!dark());
}
// Whoever has asked for less motion has it lit without flashing.
motion.matches = true;
assert.match(drive(120),/limiter flash on/);
assert.equal(beats.size,0);
assert.ok(!dark());
"""
    )
    assert f'"flash_ms": {1000 * signs.FLASH_S:.0f}' in PAGE


def test_the_half_dials_are_never_smaller_than_the_dials_beside_them():
    """A low window takes room from every instrument, down to a size that can still be read.

    In a browser with its bars on a laptop of 768 lines they were 55 px wide, with figures of 4.
    """
    dial = re.search(r"#driver-inputs \{ --dial:clamp\((\d+)px,", PAGE)
    half = re.search(
        r"#driver-deltas \.gauge \{ max-width:clamp\((\d+)px,1\.45\*var\(--dial-room,100vh\),(\d+)px\); \}",
        PAGE,
    )
    assert dial and half, "the least size of the instruments is no longer where it was"
    assert int(half[1]) >= int(dial[1]) and int(half[2]) > int(half[1])


def test_what_is_left_at_the_finish_goes_with_the_signal():
    """It is an estimate of the moment. The fuel in the tank is a reading, and stays."""
    hidden = re.search(r"#driver\.offline :is\(([^)]*)\) \{\s*visibility: hidden; \}", PAGE)
    assert hidden and ".at-finish" in [name.strip() for name in hidden[1].split(",")]
    # A failed poll draws the header again and nothing else: only this rule clears the row.
    _run_page_script(
        r"""
const assert = require("node:assert/strict");
T = {lang:"en", me_range:"Laps left", me_burn:"used per lap", me_per_lap:"{change}/lap",
  me_fuel_margin:"{margin} laps over at the finish"};
const rows = html => html.match(/<p(?: [^>]*)?>/g);
const both = rows(rangeScreen(11.4,0.9,4.12));
assert.equal(both.length,2);
assert.doesNotMatch(both[0],/class=/);
assert.match(both[1],/^<p class="at-finish" /);
// Without it, as when the picture is drawn after the signal is lost, there is one row.
for (const margin of [null,undefined,NaN]) {
  const alone = rows(rangeScreen(11.4,margin,4.12));
  assert.equal(alone.length,1);
  assert.doesNotMatch(alone[0],/at-finish/);
}
assert.doesNotMatch(tankScreen(47.3),/at-finish/);
"""
    )
