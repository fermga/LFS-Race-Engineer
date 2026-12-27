"""The tyres lap after lap on the engineer's page: the screen of the grip and that of the air."""

from __future__ import annotations

import json
from typing import Any

from lfs_telemetry.telemetry.constants import WHEEL_DARK_COLORS
from lfs_telemetry.telemetry.observer_feed import observer_state
from lfs_telemetry.telemetry.tyre_trend import MEAN, MEAN_COLOUR, TREND_COLOURS
from tests.test_observer_server import _DRIVER_DOM, _run_page_script

WHEELS = ("FL", "FR", "RL", "RR")


def _lap(number: int, grip: tuple[float, ...], *air: tuple[float, ...]) -> dict[str, Any]:
    return {
        "lap": number,
        "grip_pct": dict(zip(WHEELS, grip, strict=True)),
        "sectors_c": [dict(zip(WHEELS, sector, strict=True)) for sector in air],
    }


#: Four laps of a run in which the tyres give less and less, and get warmer.
LAPS = [
    _lap(3, (60, 64, 70, 72), (50, 52, 40, 42), (52, 54, 41, 43)),
    _lap(4, (58, 62, 69, 71), (53, 55, 42, 44), (54, 56, 43, 45)),
    _lap(5, (57, 60, 68, 70), (55, 57, 44, 46), (56, 58, 45, 47)),
    _lap(6, (55, 59, 66, 69), (57, 59, 46, 48), (58, 60, 47, 49)),
]


def _me(laps: list[dict[str, Any]], **facts: Any) -> dict[str, Any]:
    """The observed driver as the page is sent it, with these laps of its tyres."""
    row = {"pos": 1, "plid": 1, "name": "Me", "lap": 7, "view": True}
    snap = {"ts": 1.0, "track": "BL1", "session_mode": "race", "standings": [row]}
    return observer_state({**snap, "tyre_trend": {"laps": laps}, **facts})["me"]


def _path(lines: list[list[list[float]]]) -> str:
    return "".join(
        "M" + "L".join(f"{100 * x:.1f} {100 * y:.1f}" for x, y in line) for line in lines
    )


_TEXTS = r"""
T = {lang:"es",pace_trend:"Tendencia",pace_none:"Aún no hay vueltas completas",me_change:"Cambio por vuelta",
     me_per_lap:"{change}/v",lap_down:"vuelta",laps_down:"vueltas"};
const count = (text,piece) => text.split(piece).length-1;
"""


def _script(me: dict[str, Any], checks: str, **values: Any) -> None:
    for name, value in values.items():
        checks = checks.replace(f"__{name.upper()}__", json.dumps(value))
    _run_page_script(
        _DRIVER_DOM
        + _TEXTS
        + f"const me = {json.dumps(me)}, state = {{live:true,me,rows:[{{}}]}};"
        + checks
    )


def test_the_grip_is_drawn_in_the_format_of_the_pace_with_the_mean_over_the_four_tyres():
    me = _me(LAPS)
    grip = me["grip_trend"]
    mean, *tyres = grip["tyres"]
    assert mean["wheel"] == MEAN and [tyre["wheel"] for tyre in tyres] == list(WHEELS)
    _script(
        me,
        r"""
drawTyreTrends(state);
const shown = $("grip-screen").innerHTML;
// What the mean changes a lap, over the picture: less grip in hand is the bad way.
assert.ok(shown.startsWith('<p class="pace-trend" title="Cambio por vuelta">Tendencia<b class="bad">−1,4 %/v</b></p>'
  + '<div class="pace-plot"><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">'));
assert.equal($("grip-laps").textContent,"4 vueltas");
// The four tyres behind, each a thin line in its colour, and the mean over them with a dot a lap.
const lines = [...shown.matchAll(/<path class="tyre" stroke="([^"]+)" d="([^"]+)"\/>/g)].map(found => [found[1],found[2]]);
assert.deepEqual(lines,__TYRES__);
const own = `<path class="own" stroke="${__MEAN__}" d="${__OWN__}"/>`;
assert.equal(count(shown,own),1);
assert.ok(shown.indexOf(own) > shown.lastIndexOf('<path class="tyre"'));
const dots = shown.match(/<path class="dots" stroke="#ffdc3c" d="([^"]+)"\/>/)[1];
assert.equal(count(dots,"h.01"),4);
// The lines across, with their figure where no line runs through it.
assert.equal(count(shown,'<path class="second"'),__MARKS__.length);
for (const [down,value,far,under] of __MARKS__)
  assert.ok(shown.includes(`<i class="${far ? "far" : ""}${under ? " under" : ""}" style="top:${(100*down).toFixed(1)}%">${value}</i>`));
// Under them, the first and the last lap.
assert.ok(shown.includes('<p class="pace-lap"><i style="left:0.0%">3</i><i style="left:75.0%">6</i></p>'));
// Beside them, the mean first and bigger, and then each tyre with what it reads.
const rows = [...shown.matchAll(/<li( class="mean")? style="--car:([^"]+)">([^<]+)<b>([^<]+)<\/b><\/li>/g)]
  .map(found => [!!found[1],found[2],found[3],found[4]]);
assert.deepEqual(rows,__ROWS__);
assert.ok(shown.includes('<ol class="pace-cars trend-tyres">'));
""",
        tyres=[[TREND_COLOURS[tyre["wheel"]], _path(tyre["lines"])] for tyre in tyres],
        mean=MEAN_COLOUR,
        own=_path(mean["lines"]),
        marks=grip["marks"],
        rows=[[True, MEAN_COLOUR, "Ø", "62"]]
        + [
            [False, TREND_COLOURS[wheel], wheel, str(figure)]
            for wheel, figure in zip(WHEELS, (55, 59, 66, 69), strict=True)
        ],
    )
    # The four tyres are behind the mean: none of them has its colour.
    assert MEAN_COLOUR not in [TREND_COLOURS[wheel] for wheel in WHEELS]
    assert len(set(TREND_COLOURS.values())) == 5


def test_the_air_is_drawn_sector_by_sector_in_the_colours_of_studio_with_the_air_of_now_beside():
    me = _me(LAPS, tyres=[{"corner": "FL", "temp_c": 61.4}, {"corner": "RR", "temp_c": 50.6}])
    air = me["air_trend"]
    assert [tyre["wheel"] for tyre in air["tyres"]] == list(WHEELS)
    # Two sectors a lap: eight points to a tyre.
    assert [len(tyre["lines"][0]) for tyre in air["tyres"]] == [8, 8, 8, 8]
    _script(
        me,
        r"""
drawTyreTrends(state);
const shown = $("air-screen").innerHTML;
// No mean and no trend: the picture is the whole screen.
assert.ok(shown.startsWith('<div class="pace-plot"><svg '));
assert.ok(!shown.includes("pace-trend") && !shown.includes('class="own"') && !shown.includes('class="dots"'));
const lines = [...shown.matchAll(/<path stroke="([^"]+)" d="([^"]+)"\/>/g)].map(found => [found[1],found[2]]);
assert.deepEqual(lines,__TYRES__);
// Beside each line the air of now, which moves along a lap, or its last sector until there is a reading.
const rows = [...shown.matchAll(/<li style="--car:([^"]+)">([^<]+)<b>([^<]+)<\/b><\/li>/g)].map(found => found.slice(1,4));
assert.deepEqual(rows,__ROWS__);
const drawn = $("air-screen").writes, grip = $("grip-screen").writes;
drawTyreTrends(JSON.parse(JSON.stringify(state)));
assert.deepEqual([$("air-screen").writes,$("grip-screen").writes],[drawn,grip]);
// A degree more in a tyre is written at once, and the grip is left alone.
me.tyres.find(tyre => tyre.corner === "FL").temp_c = 62.6;
drawTyreTrends(state);
assert.ok($("air-screen").innerHTML.includes("FL<b>63°</b>"));
assert.deepEqual([$("air-screen").writes,$("grip-screen").writes],[drawn+1,grip]);
""",
        tyres=[[WHEEL_DARK_COLORS[tyre["wheel"]], _path(tyre["lines"])] for tyre in air["tyres"]],
        rows=[
            [WHEEL_DARK_COLORS[wheel], wheel, figure]
            for wheel, figure in zip(WHEELS, ("61°", "60°", "47°", "51°"), strict=True)
        ],
    )


def test_without_a_whole_lap_the_screens_say_so_and_they_follow_the_language():
    _script(
        _me([]),
        r"""
drawTyreTrends(state);
assert.equal($("grip-screen").innerHTML,'<p class="pace-trend" title="Cambio por vuelta">Tendencia<b class="">—</b></p>'
  + '<p class="pace-none">Aún no hay vueltas completas</p>');
assert.equal($("air-screen").innerHTML,'<p class="pace-none">Aún no hay vueltas completas</p>');
assert.equal($("grip-laps").textContent,"");
// Another language is another text, without waiting for a lap.
T = {...T,lang:"en",pace_trend:"Trend",pace_none:"No whole laps yet",me_change:"Change per lap"};
drawTyreTrends(state);
assert.ok($("grip-screen").innerHTML.startsWith('<p class="pace-trend" title="Change per lap">Trend<b'));
assert.ok($("grip-screen").innerHTML.endsWith('<p class="pace-none">No whole laps yet</p>'));
assert.equal($("air-screen").innerHTML,'<p class="pace-none">No whole laps yet</p>');
// Without the observed driver nothing is asked of the screens.
const writes = () => Array.from(nodes,([id,node]) => [id,node.writes]);
const before = writes();
for (const none of [null,undefined,{live:true,me:null,rows:[]},{live:true,me:{row:0},rows:[{}]}]) drawTyreTrends(none);
assert.deepEqual(writes(),before);
""",
    )


def test_three_laps_have_a_picture_and_no_trend_yet_and_one_lap_is_a_lap():
    _script(
        _me(LAPS[:3]),
        r"""
drawTyreTrends(state);
assert.ok($("grip-screen").innerHTML.includes('<b class="">—</b></p><div class="pace-plot">'));
assert.equal($("grip-laps").textContent,"3 vueltas");
me.grip_trend = __ONE__;
drawTyreTrends(state);
assert.equal($("grip-laps").textContent,"1 vuelta");
// A lap alone is a dot of each tyre.
assert.equal(count($("grip-screen").innerHTML,'<path class="tyre"'),4);
assert.ok(/<path class="tyre" stroke="[^"]+" d="M[0-9. ]+h\.01"\/>/.test($("grip-screen").innerHTML));
""",
        one=_me(LAPS[:1])["grip_trend"],
    )


def test_the_grip_is_drawn_again_when_its_panel_is_built_again():
    """A guest who is made to wait loses the panel, and gets it back with the same laps."""
    _script(
        _me(LAPS),
        r"""
drawTyreTrends(state);
const shown = $("grip-screen").innerHTML;
assert.ok(shown.includes('class="own"'));
// The panel is built again: its screen and its count of laps are new nodes.
nodes.delete("grip-screen");
nodes.delete("grip-laps");
drawTyreTrends(state);
assert.equal($("grip-screen").innerHTML,shown);
assert.equal($("grip-laps").textContent,"4 vueltas");
const writes = $("grip-screen").writes;
drawTyreTrends(state);
assert.equal($("grip-screen").writes,writes);
""",
    )


def test_a_line_that_is_none_of_the_tyres_is_not_drawn():
    me = _me(LAPS)
    stranger = {"wheel": '"><img src=x onerror=alert(1)>', "last": 1, "lines": [[[0, 0], [1, 1]]]}
    me["grip_trend"]["tyres"].append(stranger)
    me["air_trend"]["tyres"].append(stranger)
    _script(
        me,
        r"""
drawTyreTrends(state);
for (const id of ["grip-screen","air-screen"]) {
  const shown = $(id).innerHTML;
  assert.doesNotMatch(shown,/<img|undefined|onerror/,id);
  assert.equal(count(shown,"<li"),id === "grip-screen" ? 5 : 4,id);
}
""",
    )
