"""The beat that everything that moves on the page shares.

Readings reach a browser about ten times a second, and never at even times. Drawn
as they come, a car or a needle would go in jerks. So the page is always a little
behind the last reading, by the same time, and at every refresh of the screen it
draws what lies between the two readings round that moment. It never goes past a
reading: a car is only seen where it has been.

How far behind depends on how unevenly the readings come. It grows at once when one
is late, which cannot be seen because the picture was already waiting for it, and
it shrinks too slowly to be noticed.
"""

from __future__ import annotations

import json

#: Two readings with more than this between them are not joined.
GAP_MS = 500
#: Places reported this close together are the same report, told twice.
SAME_MS = 5
#: How many readings say how late the next one can be.
KEPT = 50
#: How much of the time that passes may be used to catch up with the readings.
CATCH_UP = 0.01
#: More metres than this in a millisecond is a jump. The fastest cars do a third of it.
JUMP_M_PER_MS = 0.3
#: Faster screens skip refreshes, evenly, because nobody would see the difference.
FRAME_MS = 10.5

MOTION_JS = r"""
// Everything that moves on this page is drawn on one beat, from the same two
// readings. Their temporary copies never change the timing data, the marked
// drivers or the next reading.
const MOTION = __MOTION__;
let readings = [], late = [], behind = 0, behindAt = 0, readingPace = 1;
let beatFrame = null, beatAt = -Infinity, mapViewPending = false;

function forgetReadings() {
  readings = []; late = [];
}
// In slow motion a recorded reading lasts longer.
function takeReading(state) {
  if (!state.live) return forgetReadings();
  const pace = broadcast?.pace?.() || 1, newest = readings.at(-1), now = performance.now();
  if (newest?.state === state && pace === readingPace) return;
  const {at_ms:told} = state.session, at = Number.isFinite(told) ? told/pace : now;
  const reading = {at,state,step:null};
  if (newest && pace === readingPace) {
    if (Math.abs(at-newest.at) < MOTION.same_ms) {
      newest.state = state;
      newest.step = readings.length > 1 ? stepBetween(readings.at(-2),newest) : null;
      return;
    }
    if (at > newest.at && at-newest.at <= MOTION.gap_ms/pace && continues(newest.state,state)) {
      // The picture may have to wait for the next one as long as it did for this one.
      late.push(now-newest.at);
      if (late.length > MOTION.kept) late.shift();
      reading.step = stepBetween(newest,reading);
      readings.push(reading);
      momentShown(now);
      return;
    }
  }
  // Another session, a jump of the replay or a long silence: start from what is known now.
  readings = [reading]; late = []; readingPace = pace;
  behind = now-at; behindAt = now;
}
function continues(before,after) {
  const a = before.session, b = after.session;
  return a.track === b.track && a.epoch === b.epoch && a.mode === b.mode && !a.paused
    && !(Number.isFinite(a.replay_ms) && Number.isFinite(b.replay_ms) && b.replay_ms < a.replay_ms);
}
// The moment that is seen at *now*. Readings that are over by then are dropped.
function momentShown(now) {
  const passed = Math.max(0,now-behindAt);
  behindAt = now;
  behind = Math.max(behind-MOTION.catch_up*passed,...late);
  while (readings.length > 1 && readings[1].at <= now-behind) readings.shift();
  return now-behind;
}

// What goes from one reading to the next. A garage jump, a replacement car or a
// lost position is a cut: the car is at once where the new reading has it.
const angleTo = (from,to,turn) => {
  const way = (to-from)%turn;
  return way > turn/2 ? way-turn : way < -turn/2 ? way+turn : way;
};
function drivesOn(p, r, ms) {
  const entry = entryKey(r);
  return !!p && entry === entryKey(p) && (entry || esc(p.name) === esc(r.name))
    && p.pit === r.pit && p.stops === r.stops && !(r.lap < p.lap)
    && [p.x,p.y,p.heading_rad,r.x,r.y,r.heading_rad].every(Number.isFinite)
    && Math.hypot(r.x-p.x,r.y-p.y) <= MOTION.jump_m_per_ms*ms*readingPace;
}
const DRIVEN = ["speed_kmh","rpm","delta_ms","speed_delta_kmh",
  "throttle_pct","brake_pct","clutch_pct","steer_deg"];
function stepBetween(before, after) {
  const a = before.state, b = after.state, ms = after.at-before.at, moves = [];
  const known = new Map(a.rows.map(r => [driverKey(r),r]));
  const view = {...b,rows:b.rows.map(r => {
    const id = driverKey(r), p = id && known.get(id);
    if (!p || !drivesOn(p,r,ms)) return r;
    const turn = angleTo(p.heading_rad,r.heading_rad,2*Math.PI);
    if (p.x === r.x && p.y === r.y && !turn) return r;
    const car = {...r};
    moves.push([car,"x",p.x,r.x-p.x],[car,"y",p.y,r.y-p.y],[car,"heading_rad",p.heading_rad,turn]);
    return car;
  })};
  // The instruments go on only with the same car.
  const own = a.me && driverKey(a.rows[a.me.row] ?? {});
  if (own && b.me && own === driverKey(b.rows[b.me.row] ?? {})) {
    const me = view.me = {...b.me};
    for (const key of DRIVEN) {
      const from = a.me[key], to = me[key];
      if (Number.isFinite(from) && Number.isFinite(to) && from !== to) moves.push([me,key,from,to-from]);
    }
    if (a.me.radar && b.me.radar) {
      const near = new Map(a.me.radar.cars.map(car => [driverKey(a.rows[car[3]] ?? {}),car]));
      me.radar = {...b.me.radar,cars:b.me.radar.cars.map(car => {
        const id = driverKey(b.rows[car[3]] ?? {}), p = id && near.get(id);
        if (!p || Math.hypot(car[0]-p[0],car[1]-p[1]) > MOTION.jump_m_per_ms*ms*readingPace) return car;
        const spot = [...car];
        moves.push([spot,0,p[0],car[0]-p[0]],[spot,1,p[1],car[1]-p[1]],[spot,2,p[2],angleTo(p[2],car[2],360)]);
        return spot;
      })};
    }
  }
  return moves.length ? {view,moves} : null;
}

// *state* as it is seen at *now*: the last reading is reached a little later.
function seen(state, now = performance.now()) {
  if (readings.at(-1)?.state !== state) return state;
  const at = momentShown(now), [from,to] = readings;
  if (!to) return state;
  if (!to.step) return to.state;
  const share = Math.max(0,(at-from.at)/(to.at-from.at));
  for (const [on,key,start,way] of to.step.moves) on[key] = start+share*way;
  return to.step.view;
}

const instrumentsShown = () => workspace?.dataset.view === "driver";
function onBeat(now) {
  beatFrame = null;
  if (now-beatAt >= MOTION.frame_ms) {
    beatAt = now;
    const state = readings.at(-1)?.state ?? currentState(), picture = seen(state,now);
    // The map comes first, because it reads its place on the page.
    if (!mapHidden()) drawMap(picture);
    if (instrumentsShown()) moveInstruments(picture,state);
  }
  syncBeat();
}
// Nothing runs while nothing moves, or while nobody can see it.
function syncBeat() {
  const moving = readings.some((reading,i) => i && reading.step);
  if ((moving && instrumentsShown()) || ((moving || mapViewPending) && !mapHidden()))
    beatFrame ??= requestAnimationFrame(onBeat);
  else if (beatFrame !== null) {
    cancelAnimationFrame(beatFrame);
    beatFrame = null;
  }
}
function stopMotion() {
  forgetReadings();
  mapViewPending = false;
  syncBeat();
}
""".replace(
    "__MOTION__",
    json.dumps(
        {
            "gap_ms": GAP_MS,
            "same_ms": SAME_MS,
            "kept": KEPT,
            "catch_up": CATCH_UP,
            "jump_m_per_ms": JUMP_M_PER_MS,
            "frame_ms": FRAME_MS,
        }
    ),
)
