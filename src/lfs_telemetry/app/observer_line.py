"""The dial of the theoretical line on the engineer's page, as the overlay shows it in the car.

The car stays and the road turns under it, in the instrument of
:mod:`.observer_dial`. The measures of the road come from
:data:`lfs_telemetry.signs.ROAD_DIAL`, which the overlay uses too. The road, the
line, the way through the pits and the ends of the sectors are those of the map,
which the page already has.
"""

from __future__ import annotations

import json

from ..signs import ROAD_DIAL
from ..telemetry.line_share import LOST_M, NEARBY_M, UNDER_M
from ..telemetry.map_style import MAP_PIT_WIDTH_M, MAP_STYLE

LINE_PANEL = r"""
        <div id="engineer-line" class="block">
          <h3><span id="h-line"></span></h3>
          <div class="dial-face">
            <canvas id="line-dial" width="392" height="392" aria-hidden="true"></canvas>
            <b id="line-lap"></b><small id="line-last"></small><p id="line-note"></p>
          </div>
        </div>
"""

LINE_STYLE = r"""
  #engineer-line { grid-area:line; display:flex; flex-direction:column; gap:5px; }
  #me #h-line { font:inherit; color:inherit; text-transform:inherit; letter-spacing:inherit; }
  /* This lap in the gap at the foot and, smaller, the last one. */
  #line-lap { top:77.5%; font:700 12.6cqw/1 var(--clock-font); }
  .dial-face .known { color:#f0f0f6; }
  .dial-face .under { color:#6de0fb; }
  #line-last { top:89%; }
  #line-note { inset:0 18% 14%; display:grid; place-items:center; margin:0; font-size:13px; }
  #line-note:empty { display:none; }
"""

LINE_JS = r"""
// The dial of the theoretical line, with the measures of the overlay. The car
// stays where it is, and the road comes towards it and turns.
const LINE = __LINE__;

// A closed path, by the metres driven along it. Where it passes close to
// itself, a car stays on the branch it was on.
function pathFollower(points) {
  const from = [0], count = points.length-1;
  for (let i=0; i<count; i++)
    from.push(from[i]+Math.hypot(points[i+1][0]-points[i][0],points[i+1][1]-points[i][1]));
  const whole = from[count];
  let last = null;
  function locate(x,y) {
    let best = null, near = null;
    for (let i=0; i<count; i++) {
      const [ax,ay] = points[i], length = from[i+1]-from[i];
      if (!length) continue;
      const ux = (points[i+1][0]-ax)/length, uy = (points[i+1][1]-ay)/length;
      const done = Math.max(0,Math.min(length,(x-ax)*ux+(y-ay)*uy));
      const spot = {x:ax+done*ux, y:ay+done*uy, along:from[i]+done};
      spot.gap = Math.hypot(x-spot.x,y-spot.y);
      if (!best || spot.gap < best.gap) best = spot;
      const away = last === null ? Infinity : Math.abs((spot.along-last+1.5*whole)%whole-whole/2);
      if (away <= LINE.nearby && (!near || spot.gap < near.gap)) near = spot;
    }
    const spot = near && near.gap <= LINE.lost ? near : best;
    last = spot.along;
    return spot;
  }
  // Which points go from a place back to a place ahead, in order.
  function stretch(along,back,ahead) {
    const end = along+Math.min(ahead,whole/2), start = along-Math.min(back,whole/2), out = [];
    let turn = Math.floor(start/whole)*whole, i = count-1;
    while (turn+from[i] > start) i--;
    do {
      out.push(i);
      if (++i === count) { i = 0; turn += whole; }
    } while (turn+from[i] < end && out.length < count);
    return [...out,i];
  }
  return {locate,stretch};
}

// Both edges through the same nodes, but curved between them: joined by
// straight lines, a hairpin seen from the car would be a polygon. A closed
// road ends where it begins. *rows* is which of the points every node is.
function roundedRoad(edges,closed=true) {
  const points = [], rows = [], count = edges.length;
  const node = i => edges[closed ? (i+count)%count : Math.max(0,Math.min(count-1,i))];
  for (let i=0; i<(closed ? count : count-1); i++) {
    const [a,b,c,d] = [-1,0,1,2].map(n => node(i+n));
    const steps = Math.ceil(Math.max(1,Math.hypot(c[0]-b[0],c[1]-b[1]),
      Math.hypot(c[2]-b[2],c[3]-b[3]))/LINE.step);
    rows.push(points.length);
    for (let s=0; s<steps; s++) {
      const t = s/steps;
      points.push(b.map((v,k) => v+t*(c[k]-a[k]+t*(2*a[k]-5*v+4*c[k]-d[k]+t*(3*(v-c[k])+d[k]-a[k])))/2));
    }
  }
  points.push(node(closed ? 0 : count-1));
  return {points,rows};
}
// The two sides of a way through the pits. It opens from the road and closes into it.
function pitLane(path) {
  const from = [0], last = path.length-1;
  for (let i=0; i<last; i++) from.push(from[i]+Math.hypot(path[i+1][0]-path[i][0],path[i+1][1]-path[i][1]));
  return roundedRoad(path.map(([x,y],i) => {
    const [ax,ay] = path[Math.max(0,i-1)], [bx,by] = path[Math.min(last,i+1)];
    const wide = LINE.pit_m/2*Math.min(1,from[i]/LINE.lane_opens_m,(from[last]-from[i])/LINE.lane_opens_m);
    const k = wide/Math.max(1e-6,Math.hypot(bx-ax,by-ay)), nx = (ay-by)*k, ny = (bx-ax)*k;
    return [x+nx,y+ny,x-nx,y-ny];
  }),false).points;
}
function evenSteps(points) {
  const out = [];
  for (let i=0; i<points.length-1; i++) {
    const [ax,ay] = points[i], [bx,by] = points[i+1];
    const steps = Math.max(1,Math.ceil(Math.hypot(bx-ax,by-ay)/LINE.step));
    for (let s=0; s<steps; s++) out.push([ax+(bx-ax)*s/steps,ay+(by-ay)*s/steps]);
  }
  return [...out,points.at(-1)];
}

let roadCourse = null;
function courseOf(outline) {
  if (!outline?.line || !outline.edges || !outline.closed) return null;
  if (roadCourse?.outline !== outline) {
    const {points:edges,rows} = roundedRoad(outline.edges), line = evenSteps(outline.line);
    roadCourse = {outline,edges,line,onLine:pathFollower(line),
      onRoad:pathFollower(edges.map(([lx,ly,rx,ry]) => [(lx+rx)/2,(ly+ry)/2])),
      rowAt:new Map(outline.xy.map((point,i) => [point.join("/"),rows[i]])),
      pits:(outline.pit_paths ?? []).map(pitLane)};
  }
  return roadCourse;
}

// The ground round the car, in pixels of the drawing from its centre. *splits*
// are the ends of the sectors, as on the map.
function roadScene(course,car,splits=[]) {
  const sin = Math.sin(car.heading_rad), cos = Math.cos(car.heading_rad);
  const scale = (LINE.top-LINE.pivot)/LINE.ahead_m;
  const turned = (x,y) => [(x-car.x)*cos+(y-car.y)*sin,(y-car.y)*cos-(x-car.x)*sin];
  const seen = ([right,ahead]) => {
    const q = Math.max(ahead*scale+LINE.pivot,LINE.nearest), z = 1+LINE.depth*q;
    return [right*scale/z,-LINE.lean*q/z];
  };
  const spot = course.onLine.locate(car.x,car.y), {along} = course.onRoad.locate(car.x,car.y);
  // The road that is seen is the one the car points along: the one behind it
  // after a spin, and both ways across the track.
  const short = course.onRoad.stretch(along,1,1).map(i => course.edges[i]);
  const [ax,ay,bx,by] = short[0], [cx,cy,dx,dy] = short.at(-1);
  const wayX = cx+dx-ax-bx, wayY = cy+dy-ay-by, way = (wayY*cos-wayX*sin)/Math.hypot(wayX,wayY);
  const far = 2*LINE.ahead_m, near = .3*LINE.ahead_m;
  const back = way < .5 ? far : near, ahead = way > -.5 ? far : near;
  const road = course.onRoad.stretch(along,back,ahead);
  // Paint on the ground is as wide at every zoom, and wider far away.
  const paint = y => Math.max(1,.4+y*scale/LINE.line_far)/scale;
  const both = shape => ({left:shape.map(([x,y]) => seen(turned(x,y))),
    right:shape.map(([,,x,y]) => seen(turned(x,y)))});
  // Of the way through the pits, what is neither behind the eye nor out of sight.
  const pits = [];
  for (const lane of course.pits) {
    let part = [];
    for (const point of lane) {
      const [x,y] = turned((point[0]+point[2])/2,(point[1]+point[3])/2);
      if (y > -near && y < far && Math.abs(x) < far) part.push(point);
      else if (part.length) { pits.push(part); part = []; }
    }
    pits.push(part);
  }
  // Across the road, so many squares from edge to edge and two deep.
  const across = (at,half,squares=1) => {
    const [lx,ly,rx,ry] = course.edges[at], wx = rx-lx, wy = ry-ly;
    const deep = half*paint(turned((lx+rx)/2,(ly+ry)/2)[1])/Math.max(1e-6,Math.hypot(wx,wy));
    const spot = (i,k) => seen(turned(lx+wx*i/squares-wy*deep*k,ly+wy*i/squares+wx*deep*k));
    return {whole:[spot(0,-1),spot(squares,-1),spot(squares,1),spot(0,1)],
      dark:Array.from({length:squares},(_,i) =>
        [spot(i,i%2-1),spot(i+1,i%2-1),spot(i+1,i%2),spot(i,i%2)])};
  };
  const marks = splits.map(([x,y]) => course.rowAt.get(x+"/"+y));
  // A ribbon on the ground.
  const line = course.onLine.stretch(spot.along,back,ahead).map(i => turned(...course.line[i]));
  const ribbon = half => {
    const sides = [[],[]];
    line.forEach(([x,y],i) => {
      const [px,py] = line[Math.max(0,i-1)], [nx,ny] = line[Math.min(line.length-1,i+1)];
      const length = Math.max(1e-6,Math.hypot(nx-px,ny-py));
      const wide = half*paint(y)/length;
      sides[0].push(seen([x-(ny-py)*wide,y+(nx-px)*wide]));
      sides[1].push(seen([x+(ny-py)*wide,y-(nx-px)*wide]));
    });
    return [...sides[0],...sides[1].reverse()];
  };
  return {
    road:both(road.map(i => course.edges[i])),
    pits:pits.filter(part => part.length > 1).map(both),
    sectors:marks.filter(at => road.includes(at)).map(at => across(at,LINE.sector).whole),
    finish:road.includes(0) ? across(0,LINE.finish,LINE.squares) : null,
    line:[ribbon(LINE.line_edge),ribbon(LINE.line)],
    metres:spot.gap,
    onRight:turned(spot.x,spot.y)[0] > 0,
  };
}

function paintLineDial(g,scene,pit) {
  const trace = points => {
    g.beginPath();
    points.forEach(([x,y],i) => i ? g.lineTo(x,y) : g.moveTo(x,y));
  };
  dialFace(g,LINE.foot);
  if (scene) {
    g.save();
    dialGlass(g,LINE.foot); g.clip();
    // The surfaces cover the inner half of the edges, and all of them where the
    // way to the pits leaves the road: it opens there as in the circuit.
    g.strokeStyle = "#bfc3ca"; g.lineWidth = 2.6; g.lineJoin = "round"; g.lineCap = "butt";
    for (const {left,right} of [...scene.pits,scene.road])
      for (const side of [left,right]) { trace(side); g.stroke(); }
    const fill = (points,colour) => { trace(points); g.fillStyle = colour; g.fill(); };
    const surface = ({left,right},colour) => fill([...left,...right.slice().reverse()],colour);
    for (const lane of scene.pits) surface(lane,"#42444d");
    surface(scene.road,"#5d5f69");
    for (const mark of scene.sectors) fill(mark,LINE.sector_colour);
    if (scene.finish) {
      fill(scene.finish.whole,LINE.finish_colour);
      for (const square of scene.finish.dark) fill(square,"#121216");
    }
    scene.line.forEach((points,i) => fill(points,i ? LINE.colour : "#121216"));
    g.translate(0,LINE.car_y);
    paintCar(g,CAR.radius,MAP_COLORS.own);
    g.restore();
  }
  dialRim(g,LINE.foot);
  const out = scene ? scene.metres-LINE.under : 0;
  if (out > 0 && !pit)
    lightDialLamp(g,scene.onRight,LINE.colour,Math.min(1,.3+out/4),Math.min(1,out/LINE.lit_m));
  return out;
}

let lineEmpty = false;
function drawLineDial(state) {
  // Without a signal the instrument is there, with nothing on its glass.
  if (!state && lineEmpty) return;
  const g = $("line-dial").getContext("2d");
  if (!g) return;
  lineEmpty = !state;
  const me = state?.me, car = state?.rows[me.row], course = courseOf(track);
  const placed = car && hasPosition(car) && Number.isFinite(car.heading_rad);
  const scene = course && placed ? roadScene(course,car,state.session.split_lines ?? []) : null;
  const out = paintLineDial(g,scene,car?.pit);
  const {lap,last} = me?.line ?? {}, known = !!scene && Number.isFinite(lap);
  const look = known ? out > 0 ? "known" : "known under" : "", figure = $("line-lap");
  updateText(figure,scene ? known ? percentage(String(lap),"") : "—" : "");
  if (figure.className !== look) figure.className = look;
  updateText($("line-last"),scene && Number.isFinite(last) ? percentage(String(last),"") : "");
  updateText($("line-note"),scene || !track || !car ? "" : course ? say("line_no_place") : say("line_none"));
}
""".replace(
    "__LINE__",
    json.dumps(
        {
            **ROAD_DIAL._asdict(),
            "pivot": round(ROAD_DIAL.pivot, 4),
            "top": round(ROAD_DIAL.top, 4),
            "nearest": round(ROAD_DIAL.nearest, 4),
            "step": 2,
            "nearby": NEARBY_M,
            "lost": LOST_M,
            "under": UNDER_M,
            "pit_m": MAP_PIT_WIDTH_M,
            "colour": "#6de0fb",
            "sector_colour": MAP_STYLE["sector"],
            "finish_colour": MAP_STYLE["finish"],
        }
    ),
)
