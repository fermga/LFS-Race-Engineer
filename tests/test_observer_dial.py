"""The round instrument of the engineer's page has the colours and the measures of the overlay."""

from __future__ import annotations

import json
import re

import pytest

from lfs_telemetry import signs
from lfs_telemetry.app.observer_page import PAGE
from lfs_telemetry.telemetry.map_markers import MAP_ARROW_HEX
from tests.test_observer_server import _DRIVER_DOM, _run_page_script

#: A canvas that keeps every shape it is told to paint: what, colour, width and solidity.
_CANVAS = r"""
const painted = [];
let path = [];
const g = new Proxy({
  globalAlpha:1,
  beginPath() { path = []; }, arc(x,y,r,from,to) { path.push(["arc",r,from,to]); },
  moveTo(x,y) { path.push([x,y]); }, lineTo(x,y) { path.push([x,y]); },
  quadraticCurveTo(a,b,x,y) { path.push([x,y]); },
  fill() { painted.push(["fill",this.fillStyle,0,this.globalAlpha,path]); },
  stroke() { painted.push(["stroke",this.strokeStyle,this.lineWidth,this.globalAlpha,path]); },
  fillRect(x,y,w,h) { painted.push(["fill",this.fillStyle,0,this.globalAlpha,[[x,y],[x+w,y+h]]]); },
  createLinearGradient() {
    const stops = [];
    return {stops,addColorStop(at,colour) { stops.push([at,colour]); }};
  },
},{get:(obj,key) => obj[key] ?? (() => {})});
"""


def test_the_face_the_ring_and_the_lamps_are_those_of_the_overlay():
    pytest.importorskip("PySide6")
    from lfs_telemetry.studio import theme

    ring = [
        [at, theme.OVERLAY_METAL.darker(f).name()] for at, f in ((0, 100), (0.5, 205), (1, 480))
    ]
    names = {
        "face": theme.OVERLAY_CARD,
        "ground": theme.OVERLAY_INSET.darker(175),
        "ink": theme.OVERLAY_INK,
        "off": theme.OVERLAY_INSET,
    }
    colours = {name: colour.name() for name, colour in names.items()}
    lamp = [signs.SIDE_LAMP, signs.SIDE_LAMP_EDGE, signs.SIDE_LAMP_HALO, signs.SIDE_LAMP_GLOW]
    _run_page_script(
        _DRIVER_DOM
        + _CANVAS
        + f"const ring = {json.dumps(ring)}, colours = {json.dumps(colours)};"
        + f"const [wide,edge,halo,glow] = {json.dumps(lamp)}, reach = {signs.SIDE_LAMP_DEG}*Math.PI/180;"
        + f"const glass = {signs.DIAL_GLASS}, lamps = {signs.DIAL_LAMPS};"
        + r"""
dialFace(g);
const [face,metal,ground,...off] = painted;
assert.deepEqual([face[1],ground[1]],[colours.face,colours.ground]);
assert.deepEqual([metal[1].stops,metal[2],metal[4][0][1]],[ring,3,96]);
assert.equal(ground[4][0][1],glass);
// Two lamps, off, each in its dark edge and round the middle of its side.
const arcs = off.map(([,colour,width,,[[,radius,from,to]]]) =>
  [colour,width,radius,Math.round(180*(from+to)/2/Math.PI),(to-from)/2]);
assert.deepEqual(arcs,[180,0].flatMap(side =>
  [[colours.ink,edge,lamps,side],[colours.off,wide,lamps,side]]).map((arc,i) => [...arc,arcs[i][4]]));
assert.ok(arcs.every(arc => Math.abs(arc[4]-reach) < 1e-9));
// Lit, with its halo under it. A part of it is round the same middle.
painted.length = 0;
lightDialLamp(g,true,"#123456",.5,.4);
assert.deepEqual(painted.map(shape => shape.slice(1,4)),[["#123456",halo,.4*glow],["#123456",wide,.4]]);
assert.ok(painted.every(([,,,,[[,,from,to]]]) => Math.abs(to-reach/2)+Math.abs(from+reach/2) < 1e-9));
assert.equal(g.globalAlpha,1);
// The glass of the line is cut at its foot, over the figures.
painted.length = 0;
dialFace(g,LINE.foot);
const [,radius,from] = painted[2][4][0];
assert.deepEqual([radius,Math.round(radius*Math.sin(from))],[glass,LINE.foot]);
"""
    )


def test_the_road_the_line_and_the_letters_have_the_colours_of_the_overlay():
    pytest.importorskip("PySide6")
    from lfs_telemetry.studio import theme

    guide, road, edge, pits = (
        colour.name()
        for colour in (
            theme.OVERLAY_GUIDE,
            theme.OVERLAY_ROAD,
            theme.OVERLAY_ROAD_EDGE,
            theme.OVERLAY_PIT_LANE,
        )
    )
    assert f'"colour": "{guide}"' in PAGE
    assert f'"sector_colour": "{theme.MAP_SECTOR_COLOR}"' in PAGE
    assert f'"finish_colour": "{theme.MAP_FINISH_COLOR}"' in PAGE
    painting = PAGE[PAGE.index("function paintLineDial(") : PAGE.index("let lineEmpty")]
    assert f'g.strokeStyle = "{edge}"' in painting
    assert f'surface(scene.road,"{road}")' in painting and f'surface(lane,"{pits}")' in painting
    # And the same road under the list of the cars around.
    strip = re.search(r"#traffic-rows:not\(:empty\)::before \{([^}]*)\}", PAGE)[1]
    assert f"border:solid {edge}" in strip and f"background:{road}" in strip
    text, caption = theme.OVERLAY_TEXT.name(), theme.OVERLAY_CAPTION.name()
    assert (
        f".dial-face :is(b,small,p) {{ position:absolute; text-align:center; color:{caption}; }}"
        in PAGE
    )
    assert f".dial-face .known {{ color:{text}; }}" in PAGE
    assert f".dial-face .under {{ color:{guide}; }}" in PAGE


def test_every_car_is_the_arrow_of_the_overlay_and_only_its_colour_changes():
    """On the map, on both dials and in the list along the track."""
    own = MAP_ARROW_HEX["own"]
    rows = [
        {"plid": 1, "pos": 4, "name": "Local", "me": True, "x": 0, "y": 0, "heading_rad": 0},
        {"plid": 2, "pos": 5, "name": "Behind", "arrow": "behind", "heading_rad": 1},
        {"plid": 3, "pos": 9, "name": "Lapped", "arrow": "lap_behind", "laps_down": 1},
    ]
    _run_page_script(
        _DRIVER_DOM
        + _CANVAS
        + f"const points = {json.dumps(signs.CAR_POINTS)}, rows = {json.dumps(rows)}, own = {json.dumps(own)};"
        + r"""
const shape = r => points.map(([x,y]) => [x*r,y*r]);
assert.deepEqual([CAR.points,CAR.radius],[points,__RADIUS__]);
const state = {live:true,session:{mode:"race"},rows,me:{row:0}};
const looks = rows.map(row => { const mark = markOf(state,row); return [mark,markColour(mark)]; });
assert.equal(looks[0][1],own);
assert.equal(new Set(looks.map(look => look[1])).size,3);
for (const [mark,colour] of looks) {
  painted.length = 0;
  paintCar(g,CAR.radius,colour,mark);
  // A dark edge, and the colour over it. A car that is a lap down is hollow.
  const [edge,body,...rim] = painted, dark = "#0b1118";
  assert.ok(painted.every(part => JSON.stringify(part[4]) === JSON.stringify(shape(CAR.radius))));
  assert.deepEqual([edge[0],edge[1],body[0]],["stroke",dark,"fill"]);
  assert.deepEqual([body[1],rim.map(part => part.slice(0,2))],
    mark.lapped ? [dark,[["stroke",colour]]] : [colour,[]]);
  // On the map it is the same drawing.
  const dial = JSON.stringify(painted);
  painted.length = 0;
  drawCar(g,{...mark,c:{...mark.c,heading_rad:1},x:5,y:5,r:CAR.radius});
  assert.equal(JSON.stringify(painted),dial);
  // And in the list, as a path.
  const line = trafficRow(state,[rows.indexOf(mark.c),20],"me_ahead");
  assert.ok(line.includes(`style="color:${colour}"><path d="${CAR.path}"/>`));
  assert.equal(line.includes('class="road-car lapped"'),mark.lapped);
}
// Without a heading there is nothing to point at.
painted.length = 0;
drawCar(g,{c:{},x:5,y:5,r:CAR.radius});
assert.ok(painted.every(part => !part[4].length));
""".replace("__RADIUS__", str(signs.CAR_RADIUS))
    )
    ends = re.findall(r"[ML](-?[\d.]+)[ ,](-?[\d.]+)", signs.CAR_ARROW)
    assert [(float(x), float(y)) for x, y in ends] == list(signs.CAR_POINTS)
