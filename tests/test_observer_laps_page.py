"""The Laps tab of the engineer's page: two laps compared as Studio compares them.

The page gets one document for each lap and subtracts. These tests run its
script under Node, hand it the documents of the two laps the repository
carries, and compare what it works out with what the functions of the Studio
tabs say of the same two laps: the time lost along the lap, where it goes, and
what the map of Analysis paints a lap by.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from lfs_telemetry.app.observer_laps import LAPS_CORNER_VIEW, LAPS_KEPT
from lfs_telemetry.app.observer_layers import MAP_LAYERS
from lfs_telemetry.app.observer_page import PAGE
from lfs_telemetry.telemetry.car_laps import CarLap
from lfs_telemetry.telemetry.comparison import LapComparison
from lfs_telemetry.telemetry.display import colour_limits
from lfs_telemetry.telemetry.lap import LapTelemetry
from lfs_telemetry.telemetry.session_laps import SessionLaps, lap_grid
from lfs_telemetry.telemetry.track_map import (
    DELTA_SLOPE_COLUMN,
    PAINT_DELTA,
    PAINT_KINDS,
    PAINT_LAP,
    PAINT_PEDALS,
    PAINT_SPEED,
    PAINT_TYRES,
    LinePaint,
    delta_slope,
    lap_trace,
    line_paint,
    paint_colours,
)
from tests.test_observer_server import _DRIVER_DOM, _run_page_script

_SAMPLES = Path(__file__).resolve().parents[1] / "assets"
_ASSERT = 'const assert = require("node:assert/strict");\n'


@pytest.fixture(scope="module")
def sample() -> SimpleNamespace:
    """The two laps of Blackwood, as Studio loads them and as the page receives them."""
    reference, lap = (
        LapTelemetry.from_csv(_SAMPLES / f"synthetic_BL1_FBM_lap0{n}.csv", cache=False)
        for n in (1, 2)
    )
    session = SessionLaps()
    (_, one), (_, other) = session.add(reference), session.add(lap)
    grid = lap_grid(one["length_m"])
    return SimpleNamespace(
        reference=reference,
        lap=lap,
        one=one,
        other=other,
        listing={"revision": 7, **session.listing()},
        grid=grid,
        step=float(grid[1] - grid[0]),
    )


def _documents(sample: SimpleNamespace) -> str:
    return (
        f"const A = {json.dumps(sample.one)}, B = {json.dumps(sample.other)}, "
        f"LIST = {json.dumps(sample.listing)}, STEP = {sample.step};\n"
    )


# ---------------------------------------------------------------------------
# What takes two laps
# ---------------------------------------------------------------------------


def test_the_time_lost_along_the_lap_is_the_delta_of_the_comparison_of_studio(sample):
    studio = LapComparison.from_laps(sample.reference, sample.lap, n_points=sample.grid.size)
    expected = np.interp(sample.grid, studio.distance_grid_m, studio.delta_time_s)
    # Studio counts from the first place both files hold, a few metres after the line.
    start = int(np.searchsorted(sample.grid, studio.distance_grid_m[0]))
    _run_page_script(
        _ASSERT
        + _documents(sample)
        + f"""
const expected = {json.dumps(expected.tolist())}, first = {start};
const delta = lapsDelta(A,B);
assert.equal(delta.length,expected.length);
assert.equal(delta[0],0);
for (let i = first; i < delta.length; i++)
  assert.ok(Math.abs(delta[i]-delta[first]-expected[i]) < 0.004,`at ${{i}}: ${{delta[i]}} and ${{expected[i]}}`);
assert.ok(Math.abs(delta.at(-1)-{studio.total_delta_s}) < 0.004);
// A place that one of the two laps does not have is not a zero.
const holed = {{traces:{{t:B.traces.t.map((t,i) => i > 9 && i < 20 ? null : t)}}}};
const withHole = lapsDelta(A,holed);
assert.equal(withHole[15],null);
assert.equal(withHole[30],delta[30]);
// The laps are level at the first place both have, whatever their clocks read there.
assert.deepEqual(lapsDelta({{traces:{{t:[5,1005,2005]}}}},{{traces:{{t:[30,1030,2040]}}}}),[0,0,0.01]);
assert.deepEqual(lapsDelta({{traces:{{t:[null,1000,2000]}}}},{{traces:{{t:[0,1010,2030]}}}}),[null,0,0.02]);
"""
    )


def test_where_the_time_goes_is_the_slope_studio_paints_its_map_by(sample):
    position, slope = delta_slope(sample.reference, sample.lap, step_m=sample.step)
    expected = np.interp(sample.grid, position, slope)
    limits = colour_limits(DELTA_SLOPE_COLUMN, slope)
    assert limits is not None
    _run_page_script(
        _ASSERT
        + _documents(sample)
        + f"""
const expected = {json.dumps(expected.tolist())}, studio = {json.dumps(slope.tolist())};
const delta = lapsDelta(A,B), slope = lapsSlope(delta,STEP), length = A.length_m;
assert.equal(slope.length,expected.length);
let worst = 0;
slope.forEach((value,i) => {{
  const metres = i*STEP;
  // At both ends Studio has a few metres less of the lap to average over.
  if (metres > 60 && metres < length-60) worst = Math.max(worst,Math.abs(value-expected[i]));
}});
assert.ok(worst*100 < 0.01,`${{worst*100}} s every 100 m`);
// The ends of the colours are those of Studio, for its slope and for the page's.
assert.equal(lapsReach(studio),{limits[1]});
assert.equal(lapsReach(slope),{limits[1]});
// And so the lap is painted on its scale, in its unit, a value for each stretch.
const paint = lapsPainted("delta",A,B,delta);
assert.deepEqual([paint.low,paint.high,paint.unit],[{limits[0]},{limits[1]},"s/100 m"]);
assert.equal(paint.values.length,slope.length-1);
assert.ok(Math.abs(paint.values[400]-(slope[400]+slope[401])/2*100) < 1e-12);
// A place without a time has no slope, and the stretches beside it have no colour.
const holed = delta.map((value,i) => i === 500 ? null : value);
assert.equal(lapsSlope(holed,STEP)[500],null);
// Averaging over some metres neither adds time nor takes any away: a second lost at one
// place is still a second, spread over the metres Studio smooths it by.
const lost = Array.from({{length:400}},(_,i) => i < 200 ? 0 : 1), spread = lapsSlope(lost,2);
assert.ok(Math.abs(spread.reduce((sum,value) => sum+value,0)*2-1) < 1e-9);
assert.equal(spread.filter(value => value > 0).length,Math.round(LAPS.paint.smooth_m/2)+2);
assert.equal(lapsPainted("delta",A,{{...B, traces:{{...B.traces, t:B.traces.t.map((t,i) => i === 500 ? null : t)}}}},holed).values[500],null);
"""
    )


@pytest.mark.parametrize("seed", range(6))
def test_the_ends_of_the_colours_follow_the_rule_of_studio(seed):
    """The bulk of the values, as far on one side of zero as on the other, in round steps."""
    rng = np.random.default_rng(seed)
    scale = (0.00002, 0.0002, 0.0009, 0.004, 0.02, 0.3)[seed]
    slope = rng.normal(scale / 3 * (seed % 3 - 1), scale, 400)
    limits = colour_limits(DELTA_SLOPE_COLUMN, slope)
    assert limits is not None and limits[0] == -limits[1]
    _run_page_script(
        _ASSERT
        + f"""
const reach = lapsReach({json.dumps(slope.tolist())});
assert.ok(Math.abs(reach-{limits[1]}) < 1e-9,`${{reach}} and {limits[1]}`);
assert.equal(lapsReach([null,null]),null);
"""
    )


@pytest.mark.parametrize(
    ("kind", "low", "high"),
    [
        (PAINT_DELTA, -0.06, 0.06),
        (PAINT_SPEED, 80.0, 220.0),
        (PAINT_PEDALS, -100.0, 100.0),
        (PAINT_TYRES, 0.5, 4.5),
    ],
)
def test_a_stretch_takes_the_colour_studio_gives_it(kind, low, high):
    count = len(paint_colours(kind))
    span = high - low
    values = np.concatenate(
        (
            [low - span, low, high, high + span, (low + high) / 2, np.nan],
            np.linspace(low, high, 4 * count + 1),
            [1.0, 2.0, 3.0, 4.0],
        )
    )
    paint = LinePaint(kind, np.zeros(values.size + 1), np.zeros(values.size + 1), values, low, high)
    expected = paint.levels(count).tolist()
    assert expected[:4] == [0, 0, count - 1, count - 1] and expected[5] == -1
    given = json.dumps([None if np.isnan(v) else float(v) for v in values])
    _run_page_script(
        _ASSERT
        + f"""
assert.equal(LAPS.paint.colours.{kind}.length,{count});
assert.deepEqual(lapsLevels({given},{low},{high},{count}),{json.dumps(expected)});
// A scale without a span paints nothing.
assert.deepEqual(lapsLevels([1,2],{low},{low},{count}),[-1,-1]);
"""
    )


def test_the_colours_and_the_figures_of_the_painted_lap_are_those_of_studio():
    from lfs_telemetry.telemetry.display import COLOUR_PERCENTILES, display_for
    from lfs_telemetry.telemetry.map_style import MAP_CASING_WIDTH, MAP_PAINT_WIDTH
    from lfs_telemetry.telemetry.track_map import DELTA_SMOOTH_M, TYRE_FAR, TYRE_GOOD

    slope = display_for(DELTA_SLOPE_COLUMN)
    expected = {
        "kinds": list(PAINT_KINDS),
        "colours": {kind: paint_colours(kind) for kind in PAINT_KINDS[1:]},
        "smooth_m": DELTA_SMOOTH_M,
        "percentiles": list(COLOUR_PERCENTILES),
        "slope": {"factor": slope.factor, "least": slope.min_span, "unit": slope.unit},
        "units": {"speed": "km/h", "pedals": "%"},
        "tyres": [TYRE_GOOD - 0.5, TYRE_FAR + 0.5],
        "widths": {"line": MAP_PAINT_WIDTH, "rim": MAP_CASING_WIDTH},
    }
    assert PAINT_KINDS == (PAINT_LAP, PAINT_DELTA, PAINT_SPEED, PAINT_PEDALS, PAINT_TYRES)
    _run_page_script(
        _ASSERT
        + f"""
assert.deepEqual(LAPS.paint,{json.dumps(expected)});
assert.deepEqual(LAPS.corner,{json.dumps(LAPS_CORNER_VIEW)});
// The layers are those of the map of Analysis, and start as they start there.
assert.deepEqual(LAYERS.shown,{json.dumps(MAP_LAYERS)});
assert.deepEqual(LAYERS.names,{json.dumps(list(MAP_LAYERS))});
assert.deepEqual(mapLayers,LAYERS.shown);
"""
    )


def test_the_lap_is_painted_by_what_the_map_of_studio_paints_it_by(sample):
    """Speed, pedals and tyres: the scale of Studio, and its colour at the same places."""
    trace = lap_trace(sample.lap)
    starts = trace.stretches(sample.step)
    where = trace.position_m[starts]
    middle = (sample.grid[:-1] + sample.grid[1:]) / 2
    at = np.clip(np.searchsorted(where, middle, side="right") - 1, 0, starts.size - 1)
    studio = {}
    for kind in (PAINT_SPEED, PAINT_PEDALS, PAINT_TYRES):
        paint = line_paint(kind, sample.lap, trace)
        assert paint is not None
        studio[kind] = {
            "low": paint.low,
            "high": paint.high,
            "unit": paint.unit,
            "levels": paint.levels(len(paint_colours(kind)))[at].tolist(),
        }
    _run_page_script(
        _ASSERT
        + _documents(sample)
        + f"""
const studio = {json.dumps(studio)};
// How many stretches take the colour of Studio, or one within "near" of it: the page reads
// the lap every two metres of the track, and Studio cuts the path driven in its own stretches.
const same = (kind,near) => {{
  const paint = lapsPainted(kind,A,B,null), count = LAPS.paint.colours[kind].length;
  assert.deepEqual([paint.low,paint.high,paint.unit],[studio[kind].low,studio[kind].high,studio[kind].unit],kind);
  const levels = lapsLevels(paint.values,paint.low,paint.high,count), theirs = studio[kind].levels;
  assert.equal(levels.length,theirs.length);
  assert.equal(levels.length,B.traces.t.length-1);
  return levels.filter((level,i) => level >= 0 && Math.abs(level-theirs[i]) <= near).length/levels.length;
}};
const speed = same("speed",1), pedals = same("pedals",2), tyres = same("tyres",0);
assert.ok(speed > 0.99,"speed "+speed);
assert.ok(pedals > 0.95,"pedals "+pedals);
assert.ok(tyres > 0.9,"tyres "+tyres);
// The throttle over zero and the brake under it, whichever is pressed harder.
const feet = {{...B, traces:{{...B.traces, throttle:[100,100,0,0,null], brake:[0,0,60,60,0]}}}};
assert.deepEqual(lapsPainted("pedals",A,feet,null).values,[100,50,-60,null]);
// What the worst tyre does comes ready from the server, a value for each stretch.
assert.deepEqual(lapsPainted("tyres",A,{{...B, traces:{{...B.traces, tyre:[1,3,null,2,2]}}}},null).values,[1,3,null,2]);
"""
    )


def test_what_paints_the_lap_is_the_choice_of_the_engineer_when_the_lap_holds_it(sample):
    _run_page_script(
        _ASSERT
        + _documents(sample)
        + """
// Until the engineer chooses: the laps in their colours for one lap, the time gained for two.
assert.equal(lapsPaint,null);
assert.equal(lapsPaintKind(null,B),"lap");
assert.equal(lapsPaintKind(A,B),"delta");
for (const kind of LAPS.paint.kinds) assert.equal(lapsPaintProblem(kind,A,B),"",kind);
// Where the time went takes two laps.
assert.equal(lapsPaintProblem("delta",null,B),"two");
lapsPaint = "delta";
assert.equal(lapsPaintKind(null,B),"lap");
// The rest takes its channel, and the speed the scale of its colours.
const without = (...names) => ({...B, speed_scale:names.includes("speed_scale") ? null : B.speed_scale,
  traces:Object.fromEntries(Object.entries(B.traces).filter(([name]) => !names.includes(name)))});
for (const [kind,name] of [["speed","speed"],["speed","speed_scale"],["pedals","throttle"],["pedals","brake"],["tyres","tyre"]]) {
  assert.equal(lapsPaintProblem(kind,A,without(name)),"missing",kind+" without "+name);
  lapsPaint = kind;
  assert.equal(lapsPaintKind(A,B),kind);
  assert.equal(lapsPaintKind(A,without(name)),"lap");
}
assert.equal(lapsPaintProblem("lap",null,without("speed","throttle","tyre")),"");
// What a browser kept from another version of the page is not a choice.
for (const kept of ["grip",7,{},""]) {
  lapsPaint = kept;
  assert.equal(lapsPaintKind(A,B),"delta");
}
"""
    )


def test_under_the_map_the_colours_are_explained_as_studio_explains_them():
    _run_page_script(
        _ASSERT
        + """
T = {laps_legend_delta:"Time gained (−) / lost (+)", laps_legend_speed:"Speed",
  laps_legend_pedals:"Brake (−) / throttle (+)", laps_legend_tyres:"Tyres: the worst wheel",
  laps_band_1:"grip in hand", laps_band_2:"near the limit", laps_band_3:"past the limit", laps_band_4:"far past <the> limit"};
const legend = (kind,low,high,unit) => lapsLegend({kind, low, high, unit, colours:LAPS.paint.colours[kind]});
const marks = html => [...html.matchAll(/<span>([^<]*)<\\/span>/g)].map(match => match[1]);
const cells = html => (html.match(/<u style="background:#[0-9a-f]{6}"><\\/u>/g) || []).length;
let html = legend("delta",-0.06,0.06,"s/100 m");
assert.match(html,/<b>Time gained \\(−\\) \\/ lost \\(\\+\\) · s\\/100 m<\\/b>/);
assert.deepEqual(marks(html),["−0.06","0","+0.06"]);
assert.equal(cells(html),21);
html = legend("speed",80,220,"km/h");
assert.match(html,/<b>Speed · km\\/h<\\/b>/);
assert.deepEqual(marks(html),["80","150","220"]);  // a speed has no sign
assert.equal(cells(html),24);
assert.deepEqual(marks(legend("pedals",-100,100,"%")),["−100","0","+100"]);
assert.deepEqual(marks(legend("delta",-0.25,0.25,"s/100 m")),["−0.25","0","+0.25"]);
// The four bands of a tyre by name, each beside its colour; a name is never markup.
html = legend("tyres",0.5,4.5,"");
assert.match(html,/^<div class="laps-legend bands"><b>Tyres: the worst wheel<\\/b>/);
assert.deepEqual([...html.matchAll(/<em style="background:(#[0-9a-f]{6})"><\\/em>([^<]*)</g)].map(match => match.slice(1)),
  LAPS.paint.colours.tyres.map((colour,i) => [colour,["grip in hand","near the limit","past the limit","far past &lt;the&gt; limit"][i]]));
"""
    )


def test_the_end_of_a_scale_is_a_round_figure_that_holds_the_value():
    _run_page_script(
        _ASSERT
        + """
const close = (value,expected) => assert.ok(Math.abs(lapsRound(value)-expected) < 1e-12,value+": "+lapsRound(value));
for (const [value,expected] of [[0.05,0.05],[0.051,0.1],[0.139,0.2],[0.2,0.2],[0.21,0.3],[0.31,0.5],[0.5,0.5],
                               [0.51,1],[1,1],[1.2,2],[4.9,5],[5.1,10],[12,20],[99,100]])
  close(value,expected);
"""
    )


def test_the_corners_and_the_straights_add_up_to_the_difference_of_the_lap_times(sample):
    _run_page_script(
        _ASSERT
        + _documents(sample)
        + """
const {rows, straights, whole} = lapsCorners(LIST,A,B);
assert.equal(rows.length,LIST.corners.length);
assert.deepEqual(rows.map(row => row.n),LIST.corners.map(corner => corner.n));
assert.deepEqual(rows.map(row => row.i),LIST.corners.map((_,i) => i));
assert.equal(whole,(B.time_ms-A.time_ms)/1000);
const sum = rows.reduce((total,row) => total+row.lost,0)+straights;
assert.ok(Math.abs(sum-whole) < 1e-9);
rows.forEach((row,i) => assert.equal(row.lost,(B.corners[i].time_ms-A.corners[i].time_ms)/1000));
// A corner that one of the laps does not cover is left out, and its time goes with the rest.
const cut = {...B, corners:B.corners.map((corner,i) => i ? corner : null)};
const fewer = lapsCorners(LIST,A,cut);
assert.equal(fewer.rows.length,rows.length-1);
assert.equal(fewer.rows[0].i,1);  // each row knows which corner of the list it is
assert.ok(Math.abs(fewer.straights-straights-rows[0].lost) < 1e-9);
"""
    )


# ---------------------------------------------------------------------------
# Which laps
# ---------------------------------------------------------------------------

_LAPS = """
const lap = (id,time_ms,more = {}) => ({id, lap:id, stint:1, time_ms, flying:true, ...more});
const list = laps => ({laps, corners:[], zones:[], stint:{}});
const free = {reference:null, compared:null, follow:true};
"""


def test_the_newest_lap_is_compared_with_the_best_of_the_others():
    _run_page_script(
        _ASSERT
        + _LAPS
        + """
const laps = [lap(1,90000,{flying:false}),lap(2,81000),lap(3,80000),lap(4,80500)];
assert.deepEqual(lapsPair(list(laps),free),{reference:3, compared:4});
// The newest is the best one: against the best before it.
assert.deepEqual(lapsPair(list([...laps,lap(5,79000)]),free),{reference:3, compared:5});
// A launch from the grid is no reference while there is a flying lap.
assert.deepEqual(lapsPair(list([lap(1,70000,{flying:false}),lap(2,81000),lap(3,82000)]),free),{reference:2, compared:3});
assert.deepEqual(lapsPair(list([lap(1,70000,{flying:false}),lap(2,81000)]),free),{reference:1, compared:2});
// One lap has nothing to be compared with, and no lap is nothing.
assert.deepEqual(lapsPair(list([lap(1,80000)]),free),{reference:null, compared:1});
assert.deepEqual(lapsPair(list([]),free),{reference:null, compared:null});
"""
    )


def test_a_lap_that_was_chosen_stays_until_the_newest_is_followed_again():
    _run_page_script(
        _ASSERT
        + _LAPS
        + """
const laps = [lap(1,82000),lap(2,81000),lap(3,80000),lap(4,80500)];
const chosen = {reference:1, compared:2, follow:false};
assert.deepEqual(lapsPair(list(laps),chosen),{reference:1, compared:2});
assert.deepEqual(lapsPair(list([...laps,lap(5,83000)]),chosen),{reference:1, compared:2});
// Following the newest keeps the reference that was chosen.
assert.deepEqual(lapsPair(list([...laps,lap(5,83000)]),{...chosen,follow:true}),{reference:1, compared:5});
// A lap is not compared with itself, and one that is gone is not kept.
assert.deepEqual(lapsPair(list(laps),{reference:2, compared:2, follow:false}),{reference:3, compared:2});
assert.deepEqual(lapsPair(list(laps),{reference:9, compared:8, follow:false}),{reference:3, compared:4});
"""
    )


# ---------------------------------------------------------------------------
# The tab
# ---------------------------------------------------------------------------

_TEXTS = (
    'T = {lang:"en", laps:"Laps", laps_none:"No whole laps yet", laps_soon:"Each lap appears here.",'
    ' laps_one:"Another whole lap is needed.", laps_loading:"Loading {name}…", h_lap:"Lap",'
    ' laps_stint:"Stint {n}", laps_start:"Start", laps_pit:"Pits", me_per_lap:"{change}/lap",'
    ' laps_range:"{laps} left", lap_down:"lap", laps_down:"laps", laps_ref:" (ref)",'
    ' laps_paint_lap:"Lap", laps_paint_delta:"Time gained / lost", laps_paint_speed:"Speed",'
    ' laps_paint_pedals:"Throttle / brake", laps_paint_tyres:"Tyre state",'
    ' laps_paint_missing:"not in this capture", laps_legend_delta:"Time gained (−) / lost (+)",'
    ' laps_legend_speed:"Speed", map_layer_line:"Theoretical line", laps_delta:"Δ time"};\n'
)
#: The page asks the server, and draws its map with the next frame of the screen.
_SERVED = """
const asked = [], frames = [];
let served = {};
globalThis.fetch = async path => {
  asked.push(path);
  const body = served[path];
  return {ok:body !== undefined, status:body === undefined ? 404 : 200, json:async () => body};
};
globalThis.requestAnimationFrame = draw => frames.push(draw);
globalThis.Path2D = class { moveTo() {} lineTo() {} };
workspace = {dataset:{view:"laps"}};
lapsGrant = true;
const engineer = revision => ({me:{laps:revision}});
"""


def test_the_tab_lists_the_laps_and_compares_two_of_them(sample):
    _run_page_script(
        _DRIVER_DOM
        + _documents(sample)
        + _TEXTS
        + _SERVED
        + """
served = {"laps.json":LIST, "laps/1.json":A, "laps/2.json":B};
(async () => {
  await syncLaps(engineer(7));
  assert.deepEqual(asked,["laps.json","laps/1.json","laps/2.json"]);
  assert.equal($("laps-empty").textContent,"");
  assert.equal($("laps-body").hidden,false);
  assert.equal($("laps-note").textContent,"BL1 · FBM");
  // The newest lap first, the slower one compared with the faster one.
  const rows = $("laps-list").innerHTML.match(/<tr data-lap="\\d+" class="\\w*">/g);
  assert.deepEqual(rows,['<tr data-lap="2" class="compared">','<tr data-lap="1" class="reference">']);
  assert.match($("laps-list").innerHTML,/<td class="best">1:18\\.096<\\/td>/);
  assert.equal($("laps-total").textContent,"+0.656 s");
  assert.equal($("laps-total").className,"bad");
  assert.equal($("laps-where").hidden,false);
  assert.equal($("laps-charts").hidden,false);
  assert.equal($("laps-wait").textContent,"");
  assert.equal($("laps-reference-choice").hidden,false);
  // Each lap can be the one looked at; the one it is compared with is another.
  assert.deepEqual($("laps-compared").innerHTML.match(/value="\\d+"( selected)?/g),['value="2" selected','value="1"']);
  assert.deepEqual($("laps-reference").innerHTML.match(/value="\\d+"( selected)?/g),['value="1" selected']);
  // A row for each corner, which can be pressed, one for the straights and one for the lap.
  const corners = $("laps-corners").innerHTML;
  assert.deepEqual(corners.match(/<tr data-corner="-?\\d+" tabindex="0"/g).map(row => Number(row.match(/-?\\d+/)[0])),
    [...LIST.corners.map((_,i) => i),-1]);
  assert.equal((corners.match(/<tr/g) || []).length,1+LIST.corners.length+2);
  // The nine columns of the table of the Summary of Studio.
  assert.deepEqual(corners.match(/<th[^>]*>[^<]*<\\/th>/g).map(th => th.replace(/<[^>]*>/g,"")),
    ["laps_corner","laps_in_kmh","laps_low_kmh","laps_out_kmh","laps_brakes","laps_floored","laps_limit","laps_time_s","laps_lost"]);
  // Each corner: its number with the way it turns, each figure with its difference to the
  // reference in brackets, the pedals as metres earlier or later, its time and what it lost.
  const [first] = lapsCorners(LIST,A,B).rows, shown = corners.match(/<tr data-corner="0".*?<\\/tr>/)[0];
  const texts = shown.match(/<td[^>]*>.*?<\\/td>/g).map(cell => cell.replace(/<span class="laps-bar.*?<\\/span>|<[^>]*>/g,""));
  assert.equal(texts[0],first.n+"  "+(LIST.corners[0].kind === "left" ? "↰" : "↱"));
  for (const [column,key] of [[1,"entry_kmh"],[2,"min_kmh"],[3,"exit_kmh"]])
    assert.equal(texts[column],first.b[key].toFixed(0)+" ("+signed(first.b[key]-first.a[key],0,"±")+")",key);
  assert.match(texts[4],/^\\d+ \\((laps_same_metre|laps_earlier|laps_later)\\)$/);
  assert.match(texts[5],/^-?\\d+ \\((laps_same_metre|laps_earlier|laps_later)\\)$/);
  assert.equal(texts[7],(first.b.time_ms/1000).toFixed(2));
  assert.equal(texts[8],signed(first.lost,2,"±"));
  // At the foot, the straights together and the lap: their times and what they lost, to the hundredth.
  const inCorners = B.corners.reduce((sum,corner) => sum+(corner ? corner.time_ms : 0),0);
  assert.ok(corners.includes(`<td>laps_straights</td><td colspan="6"></td><td class="laps-clock">${((B.time_ms-inCorners)/1000).toFixed(2)}</td>`));
  assert.ok(corners.endsWith('<tr data-corner="-1" tabindex="0" class="laps-whole"><td>Lap</td><td colspan="6"></td>'
    + '<td class="laps-clock">78.75</td><td class="laps-delta bad">+0.66</td></tr></tbody></table>'));
  // One scale for the bars of the corners and the straights, and none for the lap, which is their sum.
  assert.equal((corners.match(/<span class="laps-bar laps-bars">/g) || []).length,LIST.corners.length+1);
  // The charts of both laps: the delta, and the lap it is compared with in dashes.
  const charts = $("laps-rows").innerHTML;
  for (const id of ["delta","speed","pedals","steer","gear"])
    assert.ok(charts.includes(`id="laps-read-${id}"`) && charts.includes(`<svg id="laps-plot-${id}" viewBox="0.000 -3 100.000 106"`),id);
  assert.equal((charts.match(/<path class="delta"/g) || []).length,1);
  assert.equal((charts.match(/<path class="reference/g) || []).length,5);
  assert.equal((charts.match(/<path class="compared/g) || []).length,5);
  assert.match(charts,/<path class="compared throttle"/);
  assert.match(charts,/<path class="reference brake"/);
  assert.match($("laps-key").innerHTML,/L2 · 1:18\\.752<\\/span>.*L1 · 1:18\\.096 \\(ref\\)<\\/span>/);
  // Behind them, a band for each corner with its number, and the metres of the lap under them.
  assert.equal(($("laps-bands").innerHTML.match(/<i style="left:/g) || []).length,LIST.corners.length);
  assert.deepEqual($("laps-bands").innerHTML.match(/<b [^>]*>\\d+/g).map(number => number.replace(/.*>/,"")),
    LIST.corners.map(corner => String(corner.n)));
  assert.deepEqual($("laps-metres").innerHTML.match(/>\\d+ m</g),[">0 m<",">1000 m<",">2000 m<",">3000 m<"]);
  assert.ok($("laps-span-out").disabled && $("laps-span-all").disabled && !$("laps-span-in").disabled);
  assert.match($("laps-tiles").innerHTML,/1:18\\.096/);
  // With two laps the map is painted by where the time went, and says so under it.
  assert.equal(lapsShown.paint.kind,"delta");
  assert.match($("laps-paint").innerHTML,/<option value="delta" selected>Time gained \\/ lost<\\/option>/);
  assert.ok(!$("laps-paint").innerHTML.includes("disabled"));
  assert.match($("laps-map-key").innerHTML,/^<div class="laps-legend"><b>Time gained \\(−\\) \\/ lost \\(\\+\\) · s\\/100 m<\\/b>/);
  assert.equal(frames.length,1);
  // The same picture is not asked for or drawn again.
  const writes = $("laps-rows").writes;
  await syncLaps(engineer(7));
  assert.equal(asked.length,3);
  assert.equal($("laps-rows").writes,writes);
  assert.equal(frames.length,1);
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )


def test_a_new_lap_is_asked_for_once_and_the_page_keeps_only_a_few(sample):
    _run_page_script(
        _DRIVER_DOM
        + _documents(sample)
        + _TEXTS
        + _SERVED
        + f"""
const entry = id => ({{...LIST.laps[1], id, lap:id, time_ms:78752+id}});
const many = n => ({{...LIST, revision:n, laps:[LIST.laps[0],...Array.from({{length:n-1}},(_,k) => entry(k+2))]}});
served = {{"laps.json":many(2), "laps/1.json":A, "laps/2.json":B}};
(async () => {{
  await syncLaps(engineer(2));
  for (let n = 3; n <= {LAPS_KEPT + 4}; n++) {{
    served["laps.json"] = many(n);
    served["laps/"+n+".json"] = {{...B, id:n}};
    asked.length = 0;
    await syncLaps(engineer(n));
    // The list and the lap that is new: the reference is already here.
    assert.deepEqual(asked,["laps.json","laps/"+n+".json"]);
    assert.ok(lapsDocs.size <= {LAPS_KEPT},String(lapsDocs.size));
    assert.ok(lapsDocs.has(1) && lapsDocs.has(n));
  }}
  // Another tab is showing: the list waits until this one is looked at again.
  workspace.dataset.view = "driver";
  asked.length = 0;
  await syncLaps(engineer(99));
  assert.deepEqual(asked,[]);
}})().catch(error => {{ console.error(error); process.exitCode = 1; }});
"""
    )


def test_without_laps_the_tab_says_so_and_one_lap_is_shown_alone(sample):
    _run_page_script(
        _DRIVER_DOM
        + _documents(sample)
        + _TEXTS
        + _SERVED
        + """
(async () => {
  // Studio has no list yet: nothing is asked for.
  await syncLaps(engineer(0));
  assert.deepEqual(asked,[]);
  assert.equal($("laps-empty").textContent,"No whole laps yet. Each lap appears here.");
  assert.equal($("laps-body").hidden,true);
  assert.equal(lapsShown,null);
  // One lap: its charts, its corners and the map, with nothing to compare it with.
  served = {"laps.json":{...LIST, laps:[LIST.laps[0]]}, "laps/1.json":A};
  await syncLaps(engineer(3));
  assert.deepEqual(asked,["laps.json","laps/1.json"]);
  assert.equal($("laps-body").hidden,false);
  assert.equal($("laps-wait").textContent,"Another whole lap is needed.");
  assert.equal($("laps-where").hidden,false);
  assert.equal($("laps-charts").hidden,false);
  assert.equal($("laps-total").textContent,"");
  assert.equal($("laps-total").className,"");
  assert.equal($("laps-reference-choice").hidden,true);
  assert.deepEqual([lapsShown.reference,lapsShown.delta,lapsShown.paint],[null,null,null]);
  const charts = $("laps-rows").innerHTML+$("laps-key").innerHTML;
  assert.ok(!charts.includes('class="delta"') && !charts.includes('class="reference') && !charts.includes("(ref)"));
  assert.equal((charts.match(/<path class="compared/g) || []).length,5);
  const corners = $("laps-corners").innerHTML;
  assert.equal((corners.match(/<tr data-corner="\\d+"/g) || []).length,LIST.corners.length);
  // The same nine columns as in Studio, with a dash where a lap alone has lost nothing to
  // another: in every corner, in the straights and in the lap. And no figure has brackets.
  assert.equal((corners.match(/<th[ >]/g) || []).length,9);
  assert.equal((corners.match(/<td class="laps-delta off">—<\\/td>/g) || []).length,LIST.corners.length+2);
  assert.ok(corners.includes('data-corner="-1"') && !corners.includes("laps-bar") && !corners.includes("("));
  // The laps in their colours; where the time went waits for another lap.
  assert.match($("laps-paint").innerHTML,/<option value="lap" selected>Lap<\\/option><option value="delta" disabled>Time gained \\/ lost<\\/option>/);
  assert.equal($("laps-map-key").innerHTML.includes("laps-legend"),false);
  // The list could not be read: it is asked for again with the next picture.
  served = {};
  asked.length = 0;
  await syncLaps(engineer(4));
  await syncLaps(engineer(4));
  assert.deepEqual(asked,["laps.json","laps.json"]);
  assert.equal($("laps-body").hidden,false);
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )


def test_a_lap_that_lacks_a_channel_says_so_beside_what_it_cannot_be_painted_by(sample):
    bare = {
        **sample.other,
        "speed_scale": None,
        "traces": {k: v for k, v in sample.other["traces"].items() if k in ("t", "x", "y")},
    }
    _run_page_script(
        _DRIVER_DOM
        + _documents(sample)
        + _TEXTS
        + _SERVED
        + f"""
served = {{"laps.json":LIST, "laps/1.json":A, "laps/2.json":{json.dumps(bare)}}};
(async () => {{
  lapsPaint = "tyres";
  await syncLaps(engineer(7));
  const options = $("laps-paint").innerHTML.match(/<option[^>]*>[^<]*/g).map(option => option.replace(/<option value="\\w+"/,""));
  assert.deepEqual(options,[" selected>Lap",">Time gained / lost"," disabled>Speed (not in this capture)",
    " disabled>Throttle / brake (not in this capture)"," disabled>Tyre state (not in this capture)"]);
  assert.equal(lapsShown.paint,null);
  // Only the time is left to draw, and the lap it is compared with has the rest.
  const charts = $("laps-rows").innerHTML;
  assert.equal((charts.match(/<path class="delta"/g) || []).length,1);
  assert.equal((charts.match(/<path class="compared/g) || []).length,0);
  assert.equal((charts.match(/<path class="reference/g) || []).length,5);
}})().catch(error => {{ console.error(error); process.exitCode = 1; }});
"""
    )


def test_when_the_permission_goes_the_laps_go_with_it(sample):
    _run_page_script(
        _DRIVER_DOM
        + _documents(sample)
        + _TEXTS
        + _SERVED
        + """
served = {"laps.json":LIST, "laps/1.json":A, "laps/2.json":B};
(async () => {
  await syncLaps(engineer(7));
  assert.equal(lapsDocs.size,2);
  assert.ok(lapsOffered(true) && !lapsOffered(false));
  // Studio took the permission back, or the driver left the car.
  for (const state of [{me:null},{me:{laps:7}}]) {
    lapsGrant = !!state.me && false;
    await syncLaps(state);
    assert.equal(lapsDocs.size,0);
    assert.equal(lapsList,null);
    assert.equal(lapsShown,null);
    assert.equal($("laps-body").hidden,true);
  }
  // Given again: everything is asked for anew.
  lapsGrant = true;
  asked.length = 0;
  await syncLaps(engineer(7));
  assert.deepEqual(asked,["laps.json","laps/1.json","laps/2.json"]);
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )


def test_the_top_speed_of_each_lap_of_the_stint_is_drawn_with_the_fastest_marked():
    _run_page_script(
        _DRIVER_DOM
        + _TEXTS
        + r"""
const count = (text,piece) => text.split(piece).length-1;
const lap = (id,stint,top_kmh) => ({id,lap:id,stint,top_kmh,time_ms:80000,flying:true});
// The laps of the run in progress: the one before the stop is left out, whatever it reached.
const list = {laps:[lap(1,1,250),lap(2,2,181.4),lap(3,2,null),lap(4,2,186.26),lap(5,2,184)]};
const {best,figure} = lapsTop(list);
assert.equal(best,186.26);
// The scale is in round figures that hold every lap.
assert.deepEqual([...figure.matchAll(/<i style="top:([0-9.]+)%">(\d+)<\/i>/g)].map(found => [found[1],found[2]]),
  [["100.0","180"],["50.0","185"],["0.0","190"]]);
// A dot to each lap that has a figure, the fastest marked and its level drawn across.
assert.ok(figure.includes('<path class="line" stroke-linejoin="round" d="M0.0 86.0L66.7 37.4L100.0 60.0"/>'));
assert.deepEqual([count(figure,'<path class="dots"'),count(figure,'<path class="fastest"')],[2,1]);
assert.ok(figure.includes('<path class="fastest" stroke-linecap="round" d="M66.7 37.4h.01"/>'));
assert.ok(figure.includes('<path class="level" d="M0 37.4H100"/>'));
// Under them, the four laps of the run.
assert.equal(count(figure,"<u style="),4);
// A slow run keeps ten km/h from the foot to the top, so that two laps alike are not a mountain.
const flat = lapsTop({laps:[lap(1,1,151),lap(2,1,151.2)]}).figure;
assert.deepEqual([...flat.matchAll(/<i style="top:[0-9.]+%">(\d+)<\/i>/g)].map(found => found[1]),["150","155","160"]);
// Laps without the figure, or no laps at all: nothing to draw.
for (const none of [{laps:[]},{laps:[lap(1,1,null),lap(2,1,undefined)]}])
  assert.deepEqual(lapsTop(none),{figure:"",best:null});
"""
    )


def test_the_tab_shows_the_top_speed_of_the_laps_with_the_best_of_them_in_its_heading(sample):
    _run_page_script(
        _DRIVER_DOM
        + _documents(sample)
        + _TEXTS
        + _SERVED
        + """
served = {"laps.json":LIST, "laps/1.json":A, "laps/2.json":B};
(async () => {
  await syncLaps(engineer(7));
  const tops = LIST.laps.map(lap => lap.top_kmh), best = Math.max(...tops);
  assert.ok(tops.length === 2 && tops.every(Number.isFinite));
  assert.equal($("laps-top-note").textContent,best.toFixed(1)+" km/h");
  const figure = $("laps-top").innerHTML;
  assert.equal(figure,lapsTop(LIST).figure);
  // Every lap that reached the best speed is marked: on a long straight that can be all of them.
  assert.equal(figure.split('<path class="fastest"').length-1,tops.filter(top => top === best).length);
  assert.equal(figure.split('<path class="ring"').length-1,2);
  // The air of the tyres is no longer here: it is in the view of the driver, sector by sector.
  assert.ok(!("tyres_c" in LIST.laps[0]));
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )
    assert '<div id="laps-top"></div>' in PAGE and "laps-tyres" not in PAGE
    assert '$("h-laps-top").textContent = say("laps_top");' in PAGE


@pytest.mark.parametrize("label", ["#laps-metres u", ".laps-figure u", ".pace-lap i"])
def test_the_name_under_a_point_of_a_chart_stays_in_one_line(label):
    """At the right end there is no room left: «第8圈» was written one character to a line."""
    (rule,) = re.findall(re.escape(label) + r" \{([^}]*translateX\(-50%\)[^}]*)\}", PAGE)
    assert re.search(r"white-space:\s*nowrap", rule)


def test_what_a_lap_says_never_becomes_markup(sample):
    """The names of the track and the car come from the game and from mods."""
    hostile = '<img src=x onerror="globalThis.PWNED=1">'
    listing = {**sample.listing, "track": hostile, "car": hostile}
    _run_page_script(
        _DRIVER_DOM
        + _documents(sample)
        + _TEXTS
        + _SERVED
        + f"""
served = {{"laps.json":{json.dumps(listing)}, "laps/1.json":A, "laps/2.json":B}};
(async () => {{
  await syncLaps(engineer(7));
  assert.equal($("laps-note").textContent,{json.dumps(hostile + " · " + hostile)});
  for (const id of ["laps-note","laps-list","laps-tiles","laps-corners","laps-rows","laps-key","laps-bands","laps-map-key","laps-pace",
                    "laps-top","laps-paint","laps-compared","laps-reference"])
    assert.ok(!$(id).innerHTML.includes("<img"),id);
}})().catch(error => {{ console.error(error); process.exitCode = 1; }});
"""
    )


def test_what_a_lap_did_past_the_limit_is_a_small_sign_of_each_kind_with_its_seconds(sample):
    did = [
        {"locked_s": 0.72, "spinning_s": 0.04, "sliding_front_s": 0.1, "sliding_rear_s": 0.26},
        {"locked_s": 0.0, "spinning_s": 0.38, "sliding_front_s": 0.0, "sliding_rear_s": 0.049},
        {"locked_s": 0.0, "spinning_s": 0.0, "sliding_front_s": 0.05, "sliding_rear_s": 0.0},
    ]
    calm = {"locked_s": 0.0, "spinning_s": 0.0, "sliding_front_s": 0.0, "sliding_rear_s": 0.0}
    corners = [
        {**corner, **(did[place] if place < len(did) else calm)}
        for place, corner in enumerate(sample.other["corners"])
    ]
    _run_page_script(
        _ASSERT
        + _documents(sample)
        + f"const LAP = {{...B, corners:{json.dumps(corners)}}};"
        + """
T = {lang:"en", laps_past_lock:"lock {seconds}", laps_past_spin:"spin {seconds}",
  laps_past_front:"front slide {seconds}", laps_past_rear:"rear slide {seconds}",
  me_front:"Front {change}", me_rear:"Rear {change}"};
const cells = lap => lapsCornerTable(LIST,null,lap).match(/<tr data-corner="\\d+"[^>]*>.*?<\\/tr>/g)
  .map(row => row.match(/<td[^>]*>.*?<\\/td>/g)[6]);
const sign = (kind,lines,title) => `<span class="laps-past ${kind}" title="${title}">${signIcon(kind)}<span>${lines.join("<br>")}</span></span>`;
const cell = (lanes,...drawn) => `<td class="laps-pasts-cell"><span class="laps-pasts" style="grid-template-columns:${lanes}">${drawn.join("")}</span></td>`;
const none = "<i></i>", nothing = '<td class="laps-pasts-cell">—</td>';
let drawn = cells(LAP);
// A place for each kind that the lap has: the lock, the spin, the slide. Less than five
// hundredths of a second is nothing, as in Studio.
assert.equal(drawn[0],cell("44px 44px 1fr",sign("lock",["0.7"],"lock 0.7"),none,
  sign("slide",["Front 0.1","Rear 0.3"],"front slide 0.1 · rear slide 0.3")));
assert.equal(drawn[1],cell("44px 44px 1fr",none,sign("spin",["0.4"],"spin 0.4"),none));
// A slide is told once, with the axle that slid.
assert.equal(drawn[2],cell("44px 44px 1fr",none,none,sign("slide",["Front 0.1"],"front slide 0.1")));
assert.equal(drawn[3],nothing);
assert.equal(drawn.length,LIST.corners.length);
const rear = LAP.corners.map((corner,i) => i === 2 ? {...corner, sliding_front_s:0, sliding_rear_s:1.25} : corner);
assert.equal(cells({...LAP, corners:rear})[2],cell("44px 44px 1fr",none,none,sign("slide",["Rear 1.3"],"rear slide 1.3")));
// The heading of the column begins where its signs do.
assert.ok(lapsCornerTable(LIST,null,LAP).includes('<th class="laps-pasts-cell">laps_limit</th>'));
assert.equal((lapsCornerTable(LIST,null,LAP).match(/class="laps-pasts-cell"/g) || []).length,1+LIST.corners.length);
// A kind that the lap never did has no place: the others move up.
const still = corner => ({...corner, sliding_front_s:0, sliding_rear_s:0});
drawn = cells({...LAP, corners:LAP.corners.map(still)});
assert.equal(drawn[0],cell("44px 44px",sign("lock",["0.7"],"lock 0.7"),none));
assert.equal(drawn[1],cell("44px 44px",none,sign("spin",["0.4"],"spin 0.4")));
assert.equal(drawn[2],nothing);
drawn = cells({...LAP, corners:LAP.corners.map(still).map(corner => ({...corner, locked_s:0}))});
assert.deepEqual(drawn.slice(0,3),[nothing,cell("44px",sign("spin",["0.4"],"spin 0.4")),nothing]);
// A lap that kept within the limit says so in every corner.
const within = {...LAP, corners:LAP.corners.map(corner => ({...corner, locked_s:0, spinning_s:0, sliding_front_s:0, sliding_rear_s:0}))};
assert.ok(cells(within).every(html => html === nothing));
// The seconds as the language of the page writes them, and its words for the two ends.
T = {...T, lang:"es", laps_past_lock:"bloq. {seconds}", me_front:"Delante {change}", me_rear:"Detrás {change}"};
assert.equal(cells(LAP)[0],cell("44px 44px 1fr",sign("lock",["0,7"],"bloq. 0,7"),none,
  sign("slide",["Delante 0,1","Detrás 0,3"],"front slide 0,1 · rear slide 0,3")));
// What a text says never becomes markup, in the sign or in what it says when pointed at.
T = {...T, laps_past_lock:'"><img src=x>{seconds}', me_front:"<img src=x>{change}"};
const hostile = cells(LAP)[0];
assert.ok(!hostile.includes("<img") && hostile.includes("&quot;&gt;&lt;img src=x&gt;0,7"));
"""
    )


def test_the_signs_of_the_corners_take_the_colours_of_the_lamps_of_the_tyres():
    from lfs_telemetry.app.observer_laps import LAPS_STYLE
    from lfs_telemetry.app.observer_wheels import WHEELS_STYLE

    # On the dark ground of the page, the light that each lamp gives on the tyres.
    assert "--lock: #ff5050; --spin: #ffffff; --slide: #33bbfd;" in LAPS_STYLE
    for kind, colour in (("lock", "#ff5050"), ("spin", "#ffffff"), ("slide", "#33bbfd")):
        assert f".glow .{kind} {{ stop-color: {colour}; }}" in WHEELS_STYLE
        assert f".laps-past.{kind} {{ --past: var(--{kind}); }}" in LAPS_STYLE
    # On a light ground a lock is the dark red of its lamp, and the other two are darker.
    assert ".lamp .lock { stop-color: #9c0a22; }" in WHEELS_STYLE
    assert (
        ':root[data-mode="light"] #laps-panel { --lock: #9c0a22; --spin: #5b5f6b; --slide: #0b7fc4; }'
        in LAPS_STYLE
    )
    # Each sign is small, and so is what it says.
    assert ".laps-past .sign { width: auto; height: 9px; }" in LAPS_STYLE
    assert "font: 600 11px/15px var(--figures); }" in LAPS_STYLE
    # The column begins at its left, and the bars beside the time lost are left out of a
    # box that has no room for them.
    assert "#laps-panel :is(th,td).laps-pasts-cell { text-align: left; }" in LAPS_STYLE
    assert (
        "#laps-corners-box { min-width: 0; overflow-x: auto; container: laps-corners / inline-size; }"
        in LAPS_STYLE
    )
    narrow = LAPS_STYLE.split("@container laps-corners (max-width: 980px) {", 1)[1].split("}", 1)[0]
    assert narrow.strip() == "#laps-corners .laps-bars { display: none;"


def test_the_tab_is_part_of_the_page_and_offered_to_the_engineer_alone():
    assert PAGE.count('data-view="laps"') == 1 and PAGE.count('<section id="laps-panel"') == 1
    assert "__LAPS" not in PAGE and "__MAP_" not in PAGE
    # Every part of the page is found by a name of its own: the counter of laps of the
    # header was there before the tab, and is called "laps".
    markup = PAGE.split("<script>", 1)[0] + PAGE.split("</script>", 1)[1]
    names = re.findall(r'\sid="([^"]+)"', markup)
    assert sorted(name for name in set(names) if names.count(name) > 1) == []
    assert names.count("laps") == 1 and '<span class="laps" id="laps">' in markup
    _run_page_script(
        _ASSERT
        + """
lapsGrant = false;
assert.equal(tabOffered("laps",true),false);
lapsGrant = true;
assert.equal(tabOffered("laps",true),true);
assert.equal(tabOffered("laps",false),false);
assert.equal(tabOffered("driver",true),true);
// The map of the session is not drawn under the laps.
workspace = {dataset:{view:"laps"}};
globalThis.matchMedia = () => ({matches:false});
assert.equal(mapHidden(),true);
workspace.dataset.view = "overview";
assert.equal(mapHidden(),false);
"""
    )


# ---------------------------------------------------------------------------
# The map of the tab: the circuit of the other maps, the laps and the car
# ---------------------------------------------------------------------------

#: A round lap of 400 points on a square circuit, a canvas that says what is
#: drawn on it and the tab already showing two laps.
_MAP = (
    _DRIVER_DOM
    + _TEXTS
    + _SERVED
    + """
global.window = {devicePixelRatio:1};
const made = [];
global.Path2D = class { constructor() { this.points = []; made.push(this); }
  moveTo(x,y) { this.points.push(["M",x,y]); } lineTo(x,y) { this.points.push(["L",x,y]); } closePath() {} };
function context() {
  return {
    photos:[], copies:0, roads:0, clears:0, strokes:[], widths:[], texts:[], cars:0, dashes:0, scales:[],
    setTransform(){}, clearRect(){ this.clears++; },
    save(){}, restore(){}, translate(){}, scale(x){ this.scales.push(x); }, rotate(){},
    beginPath(){}, closePath(){}, moveTo(){}, lineTo(){}, arc(){}, rect(){},
    setLineDash(){ this.dashes++; }, measureText:text => ({width:6*String(text).length}),
    fill(path){ if (path) this.roads++; else this.cars++; },
    fillRect(){}, fillText(text){ this.texts.push(text); },
    stroke(path){ this.strokes.push(this.strokeStyle); this.widths.push(this.lineWidth); },
    drawImage(image){ if (image === surface) this.copies++; else this.photos.push(image); },
  };
}
const screen = context(), base = context(), box = {left:100,top:50,width:400,height:300};
const surface = {getContext:() => base};
const canvas = $("laps-map"), handlers = {};
canvas.getContext = () => screen;
canvas.getBoundingClientRect = () => box;
canvas.addEventListener = (name,heard) => { (handlers[name] ??= []).push(heard); };
canvas.setPointerCapture = () => {};
const send = (name,event = {}) => { for (const heard of handlers[name] || []) heard(event); };
document.createElement = () => surface;
document.addEventListener = () => {};
for (const id of ["laps-reference","laps-compared","laps-follow","laps-list","laps-charts","laps-paint","laps-corners",
                  "laps-layers","laps-zoom-in","laps-zoom-out","laps-zoom-reset","map-layers",
                  "laps-span-in","laps-span-out","laps-span-all",
                  ...LAYERS.names.flatMap(name => ["laps-layer-"+name,"map-layer-"+name])]) {
  const node = $(id), heard = {};
  node.addEventListener = (name,listener) => { heard[name] = listener; };
  node.send = (name,event = {}) => heard[name]({target:node, preventDefault(){}, ...event});
}
// The plots of the charts are 800 pixels wide, from 200 on: four to a metre of the lap.
$("laps-metres").getBoundingClientRect = () => ({left:200, right:1000, width:800});
const over = (x,more = {}) => ({clientX:x, pointerId:1, button:0, pointerType:"mouse", ...more});
const kept = {};
globalThis.localStorage = {getItem:name => kept[name] ?? null, setItem:(name,value) => { kept[name] = value; }};
const paint = () => { while (frames.length) frames.shift()(); };
// Each lap a round of a square of 100 m, the second a metre inside the first.
const round = inset => {
  const xs = [], ys = [], side = 100-2*inset;
  for (let i = 0; i <= 400; i++) {
    const along = (i % 100)/100*side, leg = Math.floor(i/100) % 4;
    xs.push(leg === 0 ? inset+along : leg === 1 ? 100-inset : leg === 2 ? 100-inset-along : inset);
    ys.push(leg === 0 ? inset : leg === 1 ? inset+along : leg === 2 ? 100-inset : 100-inset-along);
  }
  return {x:xs, y:ys};
};
const lapOf = (id,inset,time_ms) => ({id, lap:id, time_ms, length_m:400, speed_scale:[50,150],
  corners:[{time_ms:2000+id},{time_ms:3000}],
  traces:{t:Array.from({length:401},(_,i) => i*time_ms/400), speed:Array.from({length:401},(_,i) => 50+i/4),
    throttle:Array(401).fill(100), brake:Array(401).fill(0), tyre:Array(401).fill(1), ...round(inset)}});
const A = lapOf(1,0,40000), B = lapOf(2,1,39000);
const LIST = {track:"SQ1", car:"FBM", length_m:400, zones:[], stint:{},
  corners:[{n:1, start_m:90, apex_m:100, end_m:110, number:[100,0,0.7,-0.7]},
           {n:2, start_m:190, apex_m:200, end_m:210, number:null}],
  laps:[{id:1, lap:1, stint:1, time_ms:40000, flying:true},{id:2, lap:2, stint:1, time_ms:39000, flying:true}]};
const photo = {naturalWidth:200,naturalHeight:200};
track = {track:"SQ1", bounds:[-20,-20,120,120], width:10, closed:true,
  xy:[[0,0],[100,0],[100,100],[0,100]], edges:[[0,5,0,-5],[105,0,95,0],[100,95,100,105],[-5,100,5,100]],
  line:[[0,0],[100,0],[100,100]], corners:[[1,100,0,0.7,-0.7],[2,100,100,0.7,0.7]],
  image:{environment:"SQ", scale:1, dx_m:50, dy_m:50, flip_y:true}};
last = {me:{laps:7}, session:{split_lines:[[50,0,0,1]]}};
// The picture comes when its layer is ticked, as the page fetches it; here it is at hand.
let fetched = 0;
syncCircuitImage = async () => { fetched++; circuitImage = mapLayers.picture && track?.image ? photo : null; lapsMapChanged(); };
setupLayers("map",circuitLayers,name => { if (name === "picture") void syncCircuitImage(true); });
circuitImage = photo;
served = {"laps.json":LIST, "laps/1.json":A, "laps/2.json":B};
const reset = () => { for (const g of [screen,base]) for (const name of Object.keys(g))
  if (Array.isArray(g[name])) g[name].length = 0; else if (typeof g[name] === "number") g[name] = 0; };
"""
)


def test_the_map_is_the_circuit_of_the_other_maps_with_the_layers_that_are_ticked():
    _run_page_script(
        _MAP
        + """
(async () => {
  setupLaps();
  await syncLaps(engineer(7));
  paint();
  // Everything but the car is one picture, drawn once and copied to the screen.
  assert.deepEqual([screen.copies,base.clears,screen.cars],[1,1,0]);
  assert.deepEqual(base.photos,[photo]);
  assert.equal(base.roads,1);
  assert.ok(base.strokes.includes(MAP_STYLE.edge) && base.strokes.includes(MAP_STYLE.sector) && base.strokes.includes(MAP_STYLE.finish));
  assert.deepEqual(base.texts,["1","2"]);  // the numbers of the circuit, as on its other maps
  assert.equal(base.dashes,0);             // the theoretical line starts hidden, as in Studio
  assert.deepEqual(LAYERS.names.map(name => $("laps-layer-"+name).checked),[true,true,true,true,false]);
  assert.ok(LAYERS.names.every(name => !$("laps-layer-"+name).disabled && !$("laps-layer-"+name+"-row").hidden));
  const tick = (name,on) => { const node = $("laps-layer-"+name); node.checked = on; node.send("change"); };
  const drawn = async () => { await null; await null; await null; reset(); paint(); };
  tick("picture",false); await drawn();
  assert.deepEqual([base.photos.length,base.roads,base.texts.length,fetched],[0,1,2,1]);
  // The maps of the page are one map: what is ticked here is ticked on the others.
  assert.equal($("map-layer-picture").checked,false);
  tick("edges",false); await drawn();
  assert.ok(base.roads === 0 && !base.strokes.includes(MAP_STYLE.edge) && base.strokes.includes(MAP_STYLE.sector));
  tick("sectors",false); await drawn();
  assert.ok(!base.strokes.includes(MAP_STYLE.sector) && !base.strokes.includes(MAP_STYLE.finish));
  tick("corners",false); await drawn();
  assert.deepEqual(base.texts,[]);
  tick("line",true); await drawn();
  assert.ok(base.dashes === 1 && base.strokes.includes(MAP_STYLE.line));
  assert.match($("laps-map-key").innerHTML,/class="laps-swatch line"><\\/i>Theoretical line/);
  // The choice is kept in this browser, and it is the one of the next visit.
  assert.deepEqual(JSON.parse(kept["observer-map-layers"]),{picture:false, edges:false, corners:false, sectors:false, line:true});
  // A circuit without what a layer draws greys it; one of another track draws only the laps.
  track = {...track, image:null, line:null};
  lapsMapChanged(); await drawn();
  assert.deepEqual(["picture","line","edges"].map(name => $("laps-layer-"+name).disabled),[true,true,false]);
  track = {...track, track:"OTHER"};
  for (const name of LAYERS.names) mapLayers[name] = true;
  lapsMapChanged(); await drawn();
  // The numbers are then the ones beside the line of the first lap: one corner has a place.
  assert.deepEqual([base.photos.length,base.roads,base.dashes],[0,0,0]);
  assert.deepEqual(base.texts,["1"]);
  assert.deepEqual(["picture","edges","sectors","line","corners"].map(name => $("laps-layer-"+name).disabled),[true,true,true,true,false]);
  assert.ok(lapsView && base.strokes.length > 0);  // as large as the lap
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )


def test_the_lap_is_painted_on_a_dark_rim_or_each_lap_takes_its_colour():
    _run_page_script(
        _MAP
        + """
(async () => {
  setupLaps();
  for (const name of LAYERS.names) mapLayers[name] = false;
  circuitImage = null;
  const choose = async kind => { $("laps-paint").value = kind; $("laps-paint").send("change",{target:{value:kind}});
    await null; await null; await null; reset(); paint(); };
  await syncLaps(engineer(7));
  await choose("speed");
  assert.equal(JSON.parse(kept["observer-laps-paint"]),"speed");
  const colours = LAPS.paint.colours.speed, {rim, line} = LAPS.paint.widths, k = base.scales[0];
  // Both laps as thin lines, the rim, and a path for each colour that the lap takes.
  assert.deepEqual(base.strokes.slice(0,3),[MAP_STYLE.neutralLap,MAP_STYLE.neutralLap,MAP_STYLE.casing]);
  assert.deepEqual(base.widths.slice(0,3).map(width => Math.round(width*k*100)/100),[1,1,rim]);
  const painted = base.strokes.slice(3);
  assert.deepEqual(painted,colours.filter(colour => painted.includes(colour)));  // from slow to fast
  assert.ok(painted.length > 10 && painted[0] === colours[0] && painted.at(-1) === colours.at(-1));
  assert.ok(base.widths.slice(3).every(width => Math.abs(width*k-line) < 1e-9));
  assert.match($("laps-map-key").innerHTML,/<b>Speed · km\\/h<\\/b>.*<span>50<\\/span><span>100<\\/span><span>150<\\/span>/);
  // Every stretch of the lap is in the path of its colour, and all of them under the rim.
  const paths = lapsShown.paint.paths, steps = path => path.points.filter(([pen]) => pen === "L").length;
  assert.equal(steps(paths.all),400);
  assert.equal(paths.by.reduce((total,path) => total+(path ? steps(path) : 0),0),400);
  assert.equal(paths.all.points.filter(([pen]) => pen === "M").length,1);
  // Nothing paints it: the lap looked at over the one it is compared with, which is wider.
  await choose("lap");
  assert.equal(lapsShown.paint,null);
  assert.deepEqual(base.strokes,[MAP_STYLE.casing,MAP_STYLE.casing,LAPS.lines.reference,LAPS.lines.lap]);
  assert.deepEqual(base.widths.map(width => Math.round(width*k*10)/10),[6.6,4.4,4.6,2.4]);
  assert.match($("laps-map-key").innerHTML,/^<span><i class="laps-swatch "[^>]*><\\/i>L2<\\/span><span>.*L1 \\(ref\\)<\\/span>$/);
  // A stretch without a value has no colour, and the paths are cut there.
  B.traces.speed[200] = null;
  lapsList = {...LIST};
  await drawLaps();
  await choose("speed");
  assert.equal(steps(lapsShown.paint.paths.all),398);
  assert.equal(lapsShown.paint.paths.all.points.filter(([pen]) => pen === "M").length,2);
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )


def test_the_map_is_zoomed_and_moved_as_the_other_maps_are():
    _run_page_script(
        _MAP
        + """
(async () => {
  setupLaps();
  await syncLaps(engineer(7));
  paint();
  const plus = $("laps-zoom-in"), minus = $("laps-zoom-out"), whole = $("laps-zoom-reset");
  assert.deepEqual([plus.title,minus.title,whole.title],["map_zoom_in","map_zoom_out","map_zoom_reset"]);
  assert.ok(!plus.disabled && minus.disabled && whole.disabled);
  assert.equal(canvas.style.cursor,"");
  // The whole circuit, with the room the other maps leave round it.
  const fit = Math.min((400-48)/140,(300-48)/140);
  assert.ok(Math.abs(lapsView.scale-fit) < 1e-12 && lapsView.zoom === 1);
  plus.send("click"); plus.send("click");
  assert.equal(frames.length,1);  // one frame, however many presses
  paint();
  assert.ok(Math.abs(lapsView.zoom-2.25) < 1e-12 && !minus.disabled && !whole.disabled);
  assert.equal(canvas.style.cursor,"grab");
  // The wheel zooms about the pointer: what was under it stays under it.
  const at = (x,y,more = {}) => ({clientX:box.left+x, clientY:box.top+y, isPrimary:true, button:0, pointerId:1, pointerType:"mouse", ...more});
  const under = point => { const {k,cx,cy} = projectMap({...lapsView},track.bounds,box);
    return [cx+(point.clientX-box.left-box.width/2)/k, cy-(point.clientY-box.top-box.height/2)/k]; };
  const pointer = at(300,100), before = under(pointer);
  let stopped = 0;
  send("wheel",{...pointer, deltaY:-120, preventDefault(){ stopped++; }});
  send("wheel",{...pointer, deltaY:-120, ctrlKey:true, preventDefault(){ stopped++; }});  // the zoom of the browser
  paint();
  assert.equal(stopped,1);
  assert.ok(lapsView.zoom > 2.25);
  under(pointer).forEach((metres,i) => assert.ok(Math.abs(metres-before[i]) < 1e-9));
  // Dragging moves it, by as many metres as the pointer travels.
  const grabbed = under(at(200,150));
  send("pointerdown",at(200,150));
  send("pointermove",at(230,140));
  assert.equal(lapsView.dragging,true);
  paint();
  assert.equal(canvas.style.cursor,"grabbing");
  under(at(230,140)).forEach((metres,i) => assert.ok(Math.abs(metres-grabbed[i]) < 1e-9));
  send("pointerup");
  assert.equal(canvas.style.cursor,"grab");
  send("pointermove",at(260,150));  // nothing is held any more
  assert.equal(frames.length,0);
  // A finger scrolls the page; the mouse does not drag a map that shows the whole circuit.
  send("pointerdown",at(200,150,{pointerType:"touch"}));
  send("pointermove",at(240,150,{pointerType:"touch"}));
  assert.equal(frames.length,0);
  send("dblclick");
  paint();
  assert.deepEqual([lapsView.zoom,lapsView.x,lapsView.y],[1,0,0]);
  assert.ok(minus.disabled && whole.disabled);
  send("pointerdown",at(200,150));
  send("pointermove",at(230,140));
  assert.equal(frames.length,0);
  // Another circuit starts from its whole picture.
  plus.send("click"); paint();
  lapsMapChanged(true); paint();
  assert.equal(lapsView.zoom,1);
  // The map waits while it is not in sight, and keeps its view.
  plus.send("click"); paint();
  box.width = 0;
  lapsMapChanged(); paint();
  assert.equal(lapsView.zoom,1.5);
  workspace.dataset.view = "overview";
  lapsMapChanged();
  assert.equal(frames.length,0);
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )


def test_looking_at_a_place_of_the_lap_shows_the_car_there_and_the_map_goes_with_it():
    _run_page_script(
        _MAP
        + """
(async () => {
  setupLaps();
  await syncLaps(engineer(7));
  paint();
  assert.equal(screen.cars,0);
  const charts = $("laps-charts");
  // The pointer over the plots looks at that place; over their margin it looks at nothing new.
  charts.send("pointermove",over(400));
  assert.equal(lapsCursor,100);
  charts.send("pointermove",over(150));
  charts.send("pointermove",over(1100));
  assert.equal(lapsCursor,100);
  assert.equal($("laps-at").textContent,"100 m");
  assert.equal($("laps-cursor").hidden,false);
  assert.equal($("laps-cursor").style.left,"calc(var(--gutter) + (100% - var(--gutter)) * 0.2500)");
  reset(); paint();
  // The car of the driver over the picture that was already drawn: only the car is new.
  assert.deepEqual([screen.cars,screen.copies,base.clears],[1,1,0]);
  // Where the lap was and the way it was going: north here, and west a leg later.
  assert.deepEqual(lapsPlace(B,150),{x:99, y:50, heading_rad:0});
  assert.ok(Math.abs(lapsPlace(B,250).heading_rad-Math.PI/2) < 1e-12);
  assert.ok(Number.isNaN(lapsPlace({traces:{x:[5], y:[5]}},0).heading_rad));
  assert.equal(lapsPlace({traces:{x:[null], y:[5]}},0),null);
  // The place stays looked at when the pointer leaves; a double click lets go of it.
  charts.send("dblclick");
  assert.equal(lapsCursor,null);
  reset(); paint();
  assert.equal(screen.cars,0);
  // Zoomed in, the map goes with the place when it leaves the picture ...
  const shown = () => { const {X,Y} = projectMap({...lapsView},track.bounds,box), {x,y} = lapsPlace(B,lapsCursor);
    return [X(x),Y(y)]; };
  const inside = () => { const [x,y] = shown(); return x >= 36 && x <= 364 && y >= 36 && y <= 264; };
  for (let i = 0; i < 6; i++) $("laps-zoom-in").send("click");
  paint();
  charts.send("pointermove",over(800));  // the far side of the lap
  assert.equal(lapsCursor,300);
  paint();
  assert.ok(inside(),String(shown()));
  // ... and stays where the engineer moved it until another place is looked at.
  const at = (x,y) => ({clientX:box.left+x, clientY:box.top+y, isPrimary:true, button:0, pointerId:1, pointerType:"mouse"});
  send("pointerdown",at(200,150));
  for (let x = 200; x > -4000; x -= 300) send("pointermove",at(x,150));
  send("pointerup");
  paint();
  assert.ok(!inside(),String(shown()));
  charts.send("pointermove",over(810));
  paint();
  assert.ok(inside(),String(shown()));
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )


def test_a_lap_of_the_list_is_looked_at_by_pressing_it_until_the_newest_is_followed_again():
    _run_page_script(
        _MAP
        + """
(async () => {
  setupLaps();
  await syncLaps(engineer(7));
  const shown = () => [lapsShown.lap.id,lapsShown.reference.id,$("laps-follow").checked];
  assert.deepEqual(shown(),[2,1,true]);
  // Pressing the older lap looks at it: the other becomes what it is compared with.
  $("laps-list").send("click",{target:{closest:() => ({dataset:{lap:"1"}})}});
  await drawLaps();
  assert.deepEqual(shown(),[1,2,false]);
  assert.match($("laps-list").innerHTML,/<tr data-lap="1" class="compared">/);
  // A press beside the rows changes nothing.
  $("laps-list").send("click",{target:{closest:() => null}});
  await drawLaps();
  assert.deepEqual(shown(),[1,2,false]);
  // Following the newest lap again brings it back.
  $("laps-follow").send("change",{target:{checked:true}});
  await drawLaps();
  assert.deepEqual(shown(),[2,1,true]);
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )


def test_pressing_a_corner_of_the_table_shows_it_on_the_map_as_studio_does():
    _run_page_script(
        _MAP
        + f"""
const {{along_m, around_m, padding}} = {json.dumps(LAPS_CORNER_VIEW)};
(async () => {{
  setupLaps();
  await syncLaps(engineer(7));
  paint();
  const row = index => ({{target:{{closest:() => ({{dataset:{{corner:String(index)}}}})}}}});
  $("laps-corners").send("click",row(0));
  // The place looked at goes to the apex of the corner ...
  assert.equal(lapsCursor,100);
  paint();
  // ... and the map shows both laps from some metres before it to some after, with room.
  const from = 90-along_m, to = 110+along_m;
  const xs = [], ys = [];
  for (const doc of [A,B]) for (let i = from; i <= to; i++) {{ xs.push(doc.traces.x[i]); ys.push(doc.traces.y[i]); }}
  const x0 = Math.min(...xs)-around_m, x1 = Math.max(...xs)+around_m, y0 = Math.min(...ys)-around_m, y1 = Math.max(...ys)+around_m;
  const k = Math.min(box.width/((x1-x0)*(1+2*padding)),box.height/((y1-y0)*(1+2*padding)));
  const view = projectMap({{...lapsView}},track.bounds,box);
  assert.ok(Math.abs(view.k-k) < 1e-9,view.k+" and "+k);
  assert.ok(Math.abs(view.cx-(x0+x1)/2) < 1e-9 && Math.abs(view.cy-(y0+y1)/2) < 1e-9);
  assert.equal(screen.cars,1);
  // The keys press it too, and other keys do not.
  let stopped = 0;
  $("laps-corners").send("keydown",{{...row(1), key:"Enter", preventDefault(){{ stopped++; }}}});
  assert.equal(lapsCursor,200);
  $("laps-corners").send("keydown",{{...row(0), key:"a", preventDefault(){{ stopped++; }}}});
  assert.deepEqual([lapsCursor,stopped],[200,1]);
  paint();
  // Every chart shows the corner too, with a hundred metres of the lap before it and after.
  const span = (corner,charts_m = 100) => [(corner.start_m-charts_m)/400,(corner.end_m+charts_m)/400];
  assert.deepEqual(lapsSpan,span(LIST.corners[1]));
  assert.equal($("laps-plot-speed").getAttribute("viewBox"),"22.500 -3 55.000 106");
  assert.match($("laps-bands").innerHTML,/^<i style="left:0\\.00%;width:9\\.09%"><\\/i><b[^>]*>1<\\/b><i style="left:45\\.45%;width:9\\.09%"><\\/i><b style="left:50\\.00%">2<\\/b>$/);
  assert.deepEqual($("laps-metres").innerHTML.match(/>\\d+ m</g),[">100 m<",">150 m<",">200 m<",">250 m<",">300 m<"]);
  assert.equal($("laps-cursor").style.left,"calc(var(--gutter) + (100% - var(--gutter)) * 0.5000)");
  // The first corner is near the line: the charts begin at the line, not before it.
  $("laps-corners").send("click",row(0));
  assert.deepEqual(lapsSpan,[0,span(LIST.corners[0])[1]]);
  paint();
  // The row of the lap shows the whole circuit and the whole lap again; a press beside the rows does nothing.
  $("laps-corners").send("click",row(-1));
  paint();
  assert.deepEqual([lapsView.zoom,lapsView.x,lapsView.y],[1,0,0]);
  assert.deepEqual(lapsSpan,[0,1]);
  assert.equal($("laps-plot-speed").getAttribute("viewBox"),"0.000 -3 100.000 106");
  $("laps-corners").send("click",{{target:{{closest:() => null}}}});
  assert.equal(frames.length,0);
  // A corner that is wider than the picture is shown as close as the map goes.
  lapsFocus = [49.9,49.9,50.1,50.1];
  lapsMapChanged(); paint();
  assert.equal(lapsView.zoom,lapsView.max);
}})().catch(error => {{ console.error(error); process.exitCode = 1; }});
"""
    )


def test_the_layers_of_this_map_are_those_of_every_map_of_the_page():
    """One choice for all of them: the picture is fetched by the map that first wants it."""
    _run_page_script(
        _MAP
        + """
(async () => {
  setupLaps();
  mapLayers.picture = false;
  circuitImage = null;
  await syncLaps(engineer(7));
  paint();
  assert.deepEqual([base.photos.length,fetched],[0,0]);
  // Ticked on this map, it is fetched as the map of the session fetches it, and drawn here.
  const box = $("laps-layer-picture");
  box.checked = true; box.send("change");
  await null; await null; await null;
  reset(); paint();
  assert.deepEqual([base.photos,fetched],[[photo],1]);
  assert.equal($("map-layer-picture").checked,true);
  // And ticked on the map of the session, this one follows.
  const line = $("map-layer-line");
  line.checked = true; line.send("change");
  assert.equal(mapLayers.line,true);
  await null; await null; await null;
  reset(); paint();
  assert.equal(base.dashes,1);
  assert.equal($("laps-layer-line").checked,true);
  // The engineer is offered the line on the map of the session; a spectator is not.
  assert.equal(circuitLayers().line,true);
  last = {session:{}};
  assert.equal(circuitLayers().line,null);
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )


def test_the_charts_are_zoomed_and_moved_along_the_lap_as_a_map_is():
    _run_page_script(
        _MAP
        + """
(async () => {
  setupLaps();
  await syncLaps(engineer(7));
  paint();
  const charts = $("laps-charts"), plus = $("laps-span-in"), minus = $("laps-span-out"), whole = $("laps-span-all");
  const close = (a,b) => assert.ok(Math.abs(a-b) < 1e-9,a+" and "+b);
  // The place of the lap under a point of the plots, in metres.
  const under = x => (lapsSpan[0]+(x-200)/800*(lapsSpan[1]-lapsSpan[0]))*400;
  assert.deepEqual([plus.title,minus.title,whole.title],["map_zoom_in","map_zoom_out","map_zoom_reset"]);
  assert.deepEqual([lapsSpan,plus.disabled,minus.disabled,whole.disabled],[[0,1],false,true,true]);
  // On the whole lap there is nothing to drag: pressing a place looks at it.
  charts.send("pointerdown",over(600));
  assert.deepEqual([lapsCursor,$("laps-plots").classList.contains("held")],[200,false]);
  charts.send("pointerup",over(600));
  charts.send("dblclick");
  assert.equal(lapsCursor,null);
  // The wheel zooms about the pointer: what was under it stays under it.
  let stopped = 0;
  const wheel = (x,deltaY,more = {}) => charts.send("wheel",{...over(x), deltaY, preventDefault(){ stopped++; }, ...more});
  wheel(500,-300);
  close(lapsSpan[1]-lapsSpan[0],1/Math.E);
  close(under(500),150);
  wheel(500,-300,{ctrlKey:true});  // the zoom of the browser is the browser's
  assert.equal(stopped,1);
  assert.ok(!minus.disabled && !whole.disabled);
  // Every row is cut to the stretch, without drawing its lines again.
  const cut = `${(lapsSpan[0]*100).toFixed(3)} -3 ${((lapsSpan[1]-lapsSpan[0])*100).toFixed(3)} 106`;
  for (const id of ["delta","speed","pedals","steer","gear"]) assert.equal($("laps-plot-"+id).getAttribute("viewBox"),cut);
  const rows = $("laps-rows").writes;
  // Dragging moves the lap along, by as much as the pointer travels, and looks at no new place.
  charts.send("pointermove",over(600));
  const looked = lapsCursor, before = under(600);
  charts.send("pointerdown",over(600));
  assert.equal($("laps-plots").classList.contains("held"),true);
  charts.send("pointermove",over(560));
  close(under(560),before);
  assert.equal(lapsCursor,looked);
  charts.send("pointerup",over(560));
  assert.equal($("laps-plots").classList.contains("held"),false);
  charts.send("pointermove",over(560));  // the place that was dragged is still under the pointer
  assert.equal(lapsCursor,looked);
  charts.send("pointermove",over(700));  // let go: the pointer looks at places again
  assert.notEqual(lapsCursor,looked);
  // It stops at the line: there is no lap before it or after it.
  charts.send("pointerdown",over(300));
  charts.send("pointermove",over(5000));
  charts.send("pointerleave",over(5000));
  assert.equal(lapsSpan[0],0);
  charts.send("pointerdown",over(900));
  charts.send("pointermove",over(-5000));
  charts.send("pointercancel",over(-5000));
  close(lapsSpan[1],1);
  // The place looked at has its line only while the stretch holds it.
  lapsLook(5);
  assert.equal($("laps-cursor").hidden,true);
  assert.equal($("laps-at").textContent,"5 m");
  // The buttons zoom about the place looked at while it is in sight, and about the middle if not.
  let middle = under(600);
  plus.send("click");
  close(under(600),middle);
  whole.send("click");
  assert.deepEqual([lapsSpan,$("laps-cursor").hidden],[[0,1],false]);
  plus.send("click");
  close(under(200+800*5/400),5);
  close(lapsSpan[1]-lapsSpan[0],1/1.5);
  minus.send("click"); minus.send("click");
  assert.deepEqual(lapsSpan,[0,1]);
  // No closer than a few metres of the lap, however far the wheel turns.
  for (let i = 0; i < 40; i++) wheel(600,-300);
  close((lapsSpan[1]-lapsSpan[0])*400,LAPS.least_m);
  assert.equal(plus.disabled,true);
  // Two fingers zoom and move it; one finger is left to look at a place.
  whole.send("click");
  const fingers = (...xs) => { const touches = xs.map(x => ({clientX:x, clientY:0}));
    return {touches, targetTouches:touches, cancelable:true, preventDefault(){ stopped++; }}; };
  charts.send("touchstart",fingers(500));
  charts.send("touchmove",fingers(540));
  assert.deepEqual(lapsSpan,[0,1]);
  charts.send("touchstart",fingers(400,600));
  charts.send("touchmove",fingers(300,700));
  close(lapsSpan[1]-lapsSpan[0],0.5);
  close(under(500),150);
  charts.send("touchend",fingers());
  charts.send("pointermove",over(500,{pointerType:"touch"}));
  assert.equal(lapsCursor,150);
  // A double click shows the whole lap again; on the whole lap it lets go of the place.
  charts.send("dblclick");
  assert.deepEqual([lapsSpan,lapsCursor],[[0,1],150]);
  charts.send("dblclick");
  assert.equal(lapsCursor,null);
  // None of it drew the lines of the laps again.
  assert.equal($("laps-rows").writes,rows);
  // Without laps there is nothing to zoom, and the next laps are shown whole.
  wheel(500,-300);
  lapsGrant = false;
  await syncLaps(engineer(7));
  assert.deepEqual([lapsShown,lapsSpan],[null,[0,1]]);
  wheel(500,-300); plus.send("click");
  assert.deepEqual(lapsSpan,[0,1]);
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )


# ---------------------------------------------------------------------------
# The best lap of another car as what a lap is compared with
# ---------------------------------------------------------------------------

_RIVAL_TEXTS = (
    'Object.assign(T,{laps_rivals:"Other cars", laps_slows:"Slows [m before]",'
    ' laps_brakes:"Brakes [m before]", laps_rival_note:"Only its positions are known."});\n'
)


def _rival_of(
    sample: SimpleNamespace, document: dict, *, plid: int = 7, driver: str = "Ana"
) -> dict:
    """What the server serves of a car that was seen at every place of ``document``."""
    session = SessionLaps()
    session.add(sample.reference)
    traces = document["traces"]
    seen = CarLap(
        number=5,
        time_ms=document["time_ms"],
        driver=driver,
        along_m=sample.grid,
        clock_s=np.array(traces["t"], dtype=float) / 1000.0,
        kmh=np.array(traces["speed"], dtype=float),
        x=np.array(traces["x"], dtype=float),
        y=np.array(traces["y"], dtype=float),
    )
    return {"id": f"r{plid}", **session.rival(seen, document["length_m"])}


def _rivals(sample: SimpleNamespace) -> str:
    """The two laps of the driver, and the lap of another car that drove the quicker of them."""
    rival = _rival_of(sample, sample.one)
    return (
        _DRIVER_DOM
        + _documents(sample)
        + _TEXTS
        + _RIVAL_TEXTS
        + _SERVED
        + f"""
const R = {json.dumps(rival)};
const RIVALS = [{{id:"r7", driver:"Ana", lap:5, time_ms:R.time_ms}},
                {{id:"r12", driver:"Bea & <b>", lap:3, time_ms:R.time_ms+900}}];
served = {{"laps.json":{{...LIST, rivals:RIVALS}}, "laps/1.json":A, "laps/2.json":B, "laps/r7.json":R}};
const cells = () => $("laps-corners").innerHTML.match(/<tr data-corner="\\d+"[^>]*>.*?<\\/tr>/g)
  .map(row => row.match(/<td[^>]*>.*?<\\/td>/g)
    .map(cell => cell.replace(/<td[^>]*>|<\\/td>|<span class="laps-bar.*?<\\/span>/g,"")));
"""
    )


def test_the_best_lap_of_another_car_is_offered_and_not_read_until_it_is_chosen(sample):
    _run_page_script(
        _rivals(sample)
        + """
(async () => {
  await syncLaps(engineer(7));
  // The newest lap is still set beside the best of the driver's own.
  assert.deepEqual(asked,["laps.json","laps/1.json","laps/2.json"]);
  assert.equal(lapsShown.reference.id,1);
  assert.equal($("laps-wait").textContent,"");
  // After his laps, the best lap of each other car as the list gives them, the quickest first.
  assert.equal($("laps-reference").innerHTML,
    '<option value="1" selected>L1 · 1:18.096</option><optgroup label="Other cars">'
    + '<option value="r7">Ana · L5 · 1:18.096</option>'
    + '<option value="r12">Bea &amp; &lt;b&gt; · L3 · 1:18.996</option></optgroup>');
  // The lap that is looked at is one of his.
  assert.deepEqual($("laps-compared").innerHTML.match(/value="[^"]*"/g),['value="2"','value="1"']);
  assert.ok(!$("laps-list").innerHTML.includes("Ana"));
  // With a lap of his own he compares it with his: the place where the brake went on.
  assert.ok($("laps-corners").innerHTML.includes("<th>Brakes [m before]</th>"));
  assert.ok(!$("laps-corners").innerHTML.includes("Slows"));
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )


def test_a_lap_is_compared_with_the_best_lap_of_another_car_as_with_one_of_the_driver(sample):
    # A corner where the lap began to slow down some metres before its brake went on.
    apart = next(
        place
        for place, corner in enumerate(sample.other["corners"])
        if corner["slows_m"] is not None
        and corner["brake_m"] is not None
        and round(corner["slows_m"]) != round(corner["brake_m"])
    )
    _run_page_script(
        _rivals(sample)
        + f"const APART = {apart};"
        + """
(async () => {
  await syncLaps(engineer(7));
  const own = {delta:lapsShown.delta.slice(), cells:cells(), paint:lapsShown.paint.values.slice()};
  lapsPick.reference = "r7";
  await drawLaps();
  // Its lap is read now, and named by who drove it.
  assert.deepEqual(asked.slice(3),["laps/r7.json"]);
  assert.equal(lapsShown.reference.id,"r7");
  assert.match($("laps-reference").innerHTML,/<option value="r7" selected>Ana · L5 · 1:18\\.096<\\/option>/);
  assert.ok(!$("laps-reference").innerHTML.includes('value="1" selected'));
  assert.equal($("laps-wait").textContent,"Only its positions are known.");
  assert.equal($("laps-corners-note").textContent,"L2 · Ana (ref)");
  assert.match($("laps-key").innerHTML,/L2 · 1:18\\.752<\\/span>.*Ana · 1:18\\.096 \\(ref\\)<\\/span>/);
  // The two lap times are those of LFS: to the thousandth.
  assert.equal($("laps-total").textContent,"+0.656 s");
  assert.ok($("laps-corners").innerHTML.endsWith('<td class="laps-delta bad">+0.66</td></tr></tbody></table>'));
  // The car drove the quicker lap of the driver: the time lost along the lap is the same.
  assert.equal(lapsShown.delta.length,own.delta.length);
  lapsShown.delta.forEach((value,i) => assert.ok(Math.abs(value-own.delta[i]) < 1e-9,String(i)));
  assert.equal(lapsShown.paint.kind,"delta");
  lapsShown.paint.values.forEach((value,i) => assert.ok(Math.abs(value-own.paint[i]) < 1e-9,String(i)));
  // Corner by corner, to the hundredth as in Studio; and where each began to slow down, in
  // place of where the brake went on.
  const corners = $("laps-corners").innerHTML, table = cells();
  assert.ok(corners.includes("<th>Slows [m before]</th>") && !corners.includes("Brakes"));
  assert.equal((corners.match(/<th[ >]/g) || []).length,own.cells[0].length);
  const {rows, straights} = lapsCorners(LIST,R,B);
  rows.forEach((row,i) => {
    assert.equal(table[i][8],signed(row.lost,2,"±"));
    assert.ok(Math.abs(row.lost-Number(own.cells[i][8].replace("−","-").replace("±",""))) < 0.011);
  });
  assert.ok(corners.includes("</span>"+signed(straights,2,"±")+"</td>"));
  assert.ok(table.every(row => /\\.\\d\\d$/.test(row[8])) && own.cells.every(row => /\\.\\d\\d$/.test(row[8])));
  const slows = Math.round(B.corners[APART].slows_m), brakes = Math.round(B.corners[APART].brake_m);
  assert.ok(table[APART][4].startsWith(slows+" (") && own.cells[APART][4].startsWith(brakes+" ("));
  assert.notEqual(slows,brakes);
  // The car slowed down where the lap it drove did: beside it, his lap says how many metres apart.
  const apart = Math.round(R.corners[APART].slows_m-B.corners[APART].slows_m);
  assert.equal(table[APART][4],slows+" ("+(apart ? (apart < 0 ? "laps_earlier" : "laps_later") : "laps_same_metre")+")");
  // What only his lap has is told of it alone, without brackets.
  assert.deepEqual(table.map(row => row[5]),own.cells.map(row => row[5].replace(/ \\(.*/,"")));
  assert.ok(!table.some(row => row[5].includes("(")) && own.cells.some(row => row[5].includes("(")));
  assert.deepEqual(table.map(row => row[6]),own.cells.map(row => row[6]));
  // The charts: the time lost and the speed of both; the pedals, the steering and the gear, his.
  const charts = $("laps-rows").innerHTML;
  assert.equal((charts.match(/<path class="delta"/g) || []).length,1);
  assert.deepEqual(charts.match(/<path class="reference[^"]*"/g),['<path class="reference"']);
  assert.equal((charts.match(/<path class="compared/g) || []).length,5);
  assert.ok(charts.indexOf('<path class="reference"') > charts.indexOf('id="laps-plot-speed"'));
  assert.ok(charts.indexOf('<path class="reference"') < charts.indexOf('id="laps-plot-pedals"'));
  // At a place of the lap: the time lost to the hundredth, the speed of both and the rest of his.
  lapsLook(500);
  assert.match($("laps-read-delta").innerHTML,/^[+−]\\d\\.\\d\\d s$/);
  assert.match($("laps-read-speed").innerHTML,/^\\d+ km\\/h<small>R \\d+ km\\/h<\\/small>$/);
  for (const id of ["steer","gear","pedals"]) assert.ok($("laps-read-"+id).innerHTML && !$("laps-read-"+id).innerHTML.includes("<small>"),id);
  // Back with a lap of his own, to the thousandth again.
  lapsPick.reference = 1;
  await drawLaps();
  lapsLook(500);
  assert.match($("laps-read-delta").innerHTML,/^[+−]\\d\\.\\d\\d\\d s$/);
  assert.match($("laps-read-gear").innerHTML,/<small>R \\d<\\/small>/);
  assert.equal($("laps-wait").textContent,"");
  assert.deepEqual(cells(),own.cells);
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )


def test_the_lap_of_another_car_is_read_again_when_the_car_betters_it_and_dropped_with_it(sample):
    _run_page_script(
        _rivals(sample)
        + """
(async () => {
  lapsPick.reference = "r7";
  await syncLaps(engineer(7));
  assert.deepEqual(asked,["laps.json","laps/r7.json","laps/2.json"]);
  assert.equal(lapsShown.reference.id,"r7");
  // A newer list that names the same lap of the car: only the list is read.
  served["laps.json"] = {...LIST, revision:8, rivals:RIVALS};
  asked.length = 0;
  await syncLaps(engineer(8));
  assert.deepEqual(asked,["laps.json"]);
  // The car betters its lap, which goes by the same name: that lap is read again.
  const better = {...R, lap:8, time_ms:R.time_ms-500};
  served["laps.json"] = {...LIST, revision:9, rivals:[{...RIVALS[0], lap:8, time_ms:better.time_ms},RIVALS[1]]};
  served["laps/r7.json"] = better;
  asked.length = 0;
  await syncLaps(engineer(9));
  assert.deepEqual(asked,["laps.json","laps/r7.json"]);
  assert.equal(lapsShown.reference.lap,8);
  assert.equal($("laps-total").textContent,"+1.156 s");
  assert.match($("laps-reference").innerHTML,/<option value="r7" selected>Ana · L8 · 1:17\\.596<\\/option>/);
  // The same time on another lap is another lap too.
  served["laps.json"] = {...LIST, revision:10, rivals:[{...RIVALS[0], lap:9, time_ms:better.time_ms},RIVALS[1]]};
  served["laps/r7.json"] = {...better, lap:9};
  asked.length = 0;
  await syncLaps(engineer(10));
  assert.deepEqual(asked,["laps.json","laps/r7.json"]);
  assert.ok(lapsDocs.has("r7") && lapsDocs.size === 2);
  // And so is the lap of that number in another time: the one of a session that began again.
  served["laps.json"] = {...LIST, revision:10.5, rivals:[{...RIVALS[0], lap:9, time_ms:better.time_ms+40},RIVALS[1]]};
  served["laps/r7.json"] = {...better, lap:9, time_ms:better.time_ms+40};
  asked.length = 0;
  await syncLaps(engineer(10.5));
  assert.deepEqual(asked,["laps.json","laps/r7.json"]);
  assert.equal($("laps-total").textContent,"+1.116 s");
  // The list names the car no more: its lap is forgotten and the lap of the driver is
  // set beside his own best again.
  served["laps.json"] = {...LIST, revision:11, rivals:[RIVALS[1]]};
  asked.length = 0;
  await syncLaps(engineer(11));
  assert.deepEqual(asked,["laps.json","laps/1.json"]);
  assert.equal(lapsShown.reference.id,1);
  assert.equal(lapsPick.reference,null);
  assert.ok(!lapsDocs.has("r7"));
  assert.equal($("laps-wait").textContent,"");
  // Another car that comes to go by that name is not the one that was chosen.
  served["laps.json"] = {...LIST, revision:12, rivals:RIVALS};
  await syncLaps(engineer(12));
  assert.equal(lapsShown.reference.id,1);
  // A lap of his own that was chosen stays chosen whatever the other cars do.
  lapsPick.reference = 1;
  served["laps.json"] = {...LIST, revision:13, rivals:[]};
  await syncLaps(engineer(13));
  assert.equal(lapsPick.reference,1);
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )


def test_one_lap_of_the_driver_can_be_set_beside_the_best_lap_of_another_car(sample):
    _run_page_script(
        _rivals(sample)
        + """
(async () => {
  served["laps.json"] = {...LIST, laps:[LIST.laps[1]], rivals:RIVALS};
  await syncLaps(engineer(3));
  assert.deepEqual(asked,["laps.json","laps/2.json"]);
  // Nothing of his own to compare it with: the other cars are offered, and none is chosen.
  assert.equal(lapsShown.reference,null);
  assert.equal($("laps-wait").textContent,"Another whole lap is needed.");
  assert.equal($("laps-reference-choice").hidden,false);
  assert.match($("laps-reference").innerHTML,/^<option value="" selected>—<\\/option><optgroup label="Other cars"><option value="r7">/);
  lapsPick.reference = "r7";
  await drawLaps();
  assert.equal(lapsShown.reference.id,"r7");
  assert.equal($("laps-total").textContent,"+0.656 s");
  assert.match($("laps-reference").innerHTML,/^<optgroup label="Other cars"><option value="r7" selected>/);
  // Without other cars and with one lap there is nothing to choose.
  served["laps.json"] = {...LIST, revision:9, laps:[LIST.laps[1]]};
  await syncLaps(engineer(9));
  assert.equal($("laps-reference-choice").hidden,true);
  assert.equal(lapsShown.reference,null);
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )


def test_the_name_of_another_driver_never_becomes_markup(sample):
    """It is whatever the other player typed."""
    hostile = '<img src=x onerror="globalThis.PWNED=1">'
    _run_page_script(
        _rivals(sample)
        + f"""
const hostile = {json.dumps(hostile)};
served["laps.json"] = {{...LIST, rivals:[{{...RIVALS[0], driver:hostile}}]}};
served["laps/r7.json"] = {{...R, driver:hostile}};
(async () => {{
  lapsPick.reference = "r7";
  await syncLaps(engineer(7));
  assert.equal(lapsShown.reference.driver,hostile);
  assert.equal($("laps-corners-note").textContent,"L2 · "+hostile+" (ref)");
  lapsLook(500);
  for (const id of ["laps-list","laps-tiles","laps-corners","laps-rows","laps-key","laps-bands","laps-map-key",
                    "laps-paint","laps-compared","laps-reference","laps-read-speed","laps-read-delta"])
    assert.ok(!$(id).innerHTML.includes("<img"),id);
  assert.ok($("laps-reference").innerHTML.includes("&lt;img src=x onerror=&quot;"));
  // A car without a name is still a car that can be chosen.
  served["laps.json"] = {{...LIST, revision:8, rivals:[{{...RIVALS[0], driver:""}}]}};
  served["laps/r7.json"] = {{...R, driver:""}};
  await syncLaps(engineer(8));
  assert.match($("laps-reference").innerHTML,/<option value="r7" selected>— · L5 · /);
}})().catch(error => {{ console.error(error); process.exitCode = 1; }});
"""
    )


def test_the_newest_lap_is_set_beside_another_car_only_when_that_car_is_chosen():
    _run_page_script(
        _ASSERT
        + _LAPS
        + """
const laps = [lap(1,90000,{flying:false}),lap(2,81000),lap(3,80000),lap(4,80500)];
const rivals = [{id:"r7", driver:"Ana", lap:5, time_ms:79000}];
const among = laps => ({...list(laps), rivals});
// A quicker car is not what a lap is compared with unasked.
assert.deepEqual(lapsPair(among(laps),free),{reference:3, compared:4});
assert.deepEqual(lapsPair(among(laps),{...free, reference:"r7"}),{reference:"r7", compared:4});
assert.deepEqual(lapsPair(among(laps),{reference:"r7", compared:2, follow:false}),{reference:"r7", compared:2});
// With one lap of his own there is still that car.
assert.deepEqual(lapsPair(among([lap(1,80000)]),free),{reference:null, compared:1});
assert.deepEqual(lapsPair(among([lap(1,80000)]),{...free, reference:"r7"}),{reference:"r7", compared:1});
// A car that the list does not name is not there to be compared with.
assert.deepEqual(lapsPair(list(laps),{...free, reference:"r7"}),{reference:3, compared:4});
assert.deepEqual(lapsPair(among(laps),{...free, reference:"r8"}),{reference:3, compared:4});
// What names the lap of another car, and what does not.
assert.deepEqual(["r7","r255","7",7,"r","rx","r7x","xr7",null,undefined].map(lapsRivalId),
  [true,true,false,false,false,false,false,false,false,false]);
assert.deepEqual([{driver:"Ana"},{driver:""},{lap:3},null].map(lapsRival),[true,true,false,false]);
assert.deepEqual([{driver:"Ana", lap:5},{driver:"", lap:5},{lap:null}].map(lapsName),["Ana","—","—"]);
"""
    )


def test_another_car_is_chosen_in_the_menu_of_what_a_lap_is_compared_with():
    _run_page_script(
        _MAP
        + _RIVAL_TEXTS
        + """
(async () => {
  setupLaps();
  served["laps.json"] = {...LIST, rivals:[{id:"r3", driver:"Bea", lap:4, time_ms:38500}]};
  served["laps/r3.json"] = {...lapOf("r3",2,38500), lap:4, driver:"Bea"};
  await syncLaps(engineer(7));
  const pick = async value => { $("laps-reference").value = value; $("laps-reference").send("change"); await drawLaps(); };
  await pick("r3");
  assert.equal(lapsPick.reference,"r3");
  assert.equal(lapsShown.reference.id,"r3");
  assert.equal($("laps-total").textContent,"+0.500 s");
  // The map draws its line under the lap of the driver, and a corner pressed shows both.
  lapsPaint = "lap";
  await drawLaps();
  reset(); paint();
  assert.ok(base.strokes.includes(LAPS.lines.reference) && base.strokes.includes(LAPS.lines.lap));
  $("laps-corners").send("click",{target:{closest:() => ({dataset:{corner:"0"}})}});
  paint();
  assert.ok(lapsView.zoom > 1);
  // A lap of his own by its number, and no lap at all.
  await pick("1");
  assert.equal(lapsPick.reference,1);
  assert.equal(lapsShown.reference.id,1);
  await pick("");
  assert.equal(lapsPick.reference,null);
  // What is no name of a lap chooses nothing.
  for (const name of ["rx","r3x","xr3","r"]) {
    await pick(name);
    assert.equal(lapsPick.reference,null,name);
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )


def test_the_corner_table_of_the_page_borrows_the_headings_and_the_level_of_the_one_of_studio():
    pytest.importorskip("PySide6")
    from lfs_telemetry.app.observer_laps import LAPS_LEVEL_S
    from lfs_telemetry.studio.i18n import tr
    from lfs_telemetry.studio.widgets import corner_table
    from lfs_telemetry.studio.widgets.observer_tab import page_strings

    texts = page_strings()
    keys = (
        "laps_corner",
        "laps_in_kmh",
        "laps_low_kmh",
        "laps_out_kmh",
        "laps_brakes",
        "laps_floored",
        "laps_limit",
        "laps_time_s",
        "laps_lost",
    )
    assert [texts[key] for key in keys] == [tr(text) for text in corner_table._HEADERS]
    assert texts["laps_same_metre"] == tr("same metre")
    assert texts["laps_earlier"] == tr("{n} m earlier") and texts["laps_later"] == tr("{n} m later")
    assert LAPS_LEVEL_S == corner_table.LEVEL_S


def test_the_pedals_say_how_many_metres_earlier_or_later_and_a_level_time_is_no_loss(sample):
    """As the table of Studio: earlier and later are places on the track, for both pedals."""
    _run_page_script(
        _ASSERT
        + _documents(sample)
        + """
T = {lang:"en", laps_same_metre:"same metre", laps_earlier:"{n} m earlier", laps_later:"{n} m later"};
const with_ = (lap,changes) => ({...lap, corners:lap.corners.map((corner,i) => changes[i] ? {...corner, ...changes[i]} : corner)});
// The reference brakes 100 m before the apex of each of the first three corners and is flat out 20 m after it.
const ref = with_(A,[{brake_m:100, floored_m:20, time_ms:4000},{brake_m:100, floored_m:20, time_ms:4000},{brake_m:100, floored_m:20, time_ms:4000}]);
const lap = with_(B,[{brake_m:110.4, floored_m:25.2, time_ms:4030},   // brakes sooner, flat out later, level
                     {brake_m:92, floored_m:-3, time_ms:4200},        // brakes later, flat out before the apex
                     {brake_m:100.3, floored_m:19.8, time_ms:3800}]); // the same metre for both, and quicker
const rows = lapsCornerTable(LIST,ref,lap).match(/<tr data-corner="\\d+"[^>]*>.*?<\\/tr>/g)
  .map(row => row.match(/<td[^>]*>.*?<\\/td>/g));
const text = cell => cell.replace(/<span class="laps-bar.*?<\\/span>|<[^>]*>/g,"");
assert.deepEqual(rows.slice(0,3).map(row => [text(row[4]),text(row[5])]),
  [["110 (10 m earlier)","25 (5 m later)"],["92 (8 m later)","-3 (23 m earlier)"],["100 (same metre)","20 (same metre)"]]);
// Under five hundredths it is neither a gain nor a loss: no colour in the figure or in its bar.
const lost = rows.slice(0,3).map(row => [row[8].match(/class="laps-delta ?(\\w*)"/)[1],row[8].match(/background:([^"]*)"/)[1],text(row[8])]);
assert.deepEqual(lost,[["","var(--dim)","+0.03"],["bad","var(--bad)","+0.20"],["good","var(--good)","−0.20"]]);
// Without a reference each pedal is its distance alone.
const alone = lapsCornerTable(LIST,null,lap).match(/<tr data-corner="0"[^>]*>.*?<\\/tr>/)[0].match(/<td[^>]*>.*?<\\/td>/g);
assert.deepEqual([text(alone[4]),text(alone[5])],["110","25"]);
"""
    )


def test_a_list_that_starts_again_does_not_show_the_laps_kept_from_the_one_before(sample):
    """A session that starts again counts its laps from 1 once more.

    The page kept whole laps by their number and showed the one it had: under
    the list of the race, the traces and the corners of a lap of qualifying.
    """
    _run_page_script(
        _DRIVER_DOM
        + _documents(sample)
        + _TEXTS
        + _SERVED
        + """
served = {"laps.json":LIST, "laps/1.json":A, "laps/2.json":B};
(async () => {
  await syncLaps(engineer(7));
  assert.equal(lapsDocs.size,2);
  lapsPick.compared = 2; lapsPick.follow = false;
  // Another session: its first two laps go by the numbers 1 and 2, and they are other laps.
  const first = {...A, time_ms:A.time_ms+1234}, second = {...B, time_ms:B.time_ms+2345};
  const lines = LIST.laps.slice(0,2).map((line,i) => ({...line, time_ms:[first,second][i].time_ms}));
  served = {"laps.json":{...LIST, laps:lines}, "laps/1.json":first, "laps/2.json":second};
  asked.length = 0;
  await syncLaps(engineer(8));
  assert.ok(asked.includes("laps/1.json") && asked.includes("laps/2.json"),String(asked));
  assert.equal(lapsDocs.get(1).time_ms,first.time_ms);
  assert.equal(lapsDocs.get(2).time_ms,second.time_ms);
  assert.deepEqual([lapsPick.reference,lapsPick.compared,lapsPick.follow],[null,null,true]);
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    )
