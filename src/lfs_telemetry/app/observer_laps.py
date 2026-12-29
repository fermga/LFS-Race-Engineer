"""The laps of the session on the engineer's page: their list, and two of them compared.

Studio hands the server the list of the laps of the session and each lap
reduced to a few channels every two metres
(:mod:`lfs_telemetry.telemetry.session_laps`). Here the page lists them as
they are driven and compares two: the time gained along the lap, the
speed, the pedals, the steering and the gear, a table of the corners, and
the circuit with the place of the car at the point of the lap that is
being looked at.

Everything in a lap document belongs to one lap. What takes two is a
subtraction, done here, with the rule of
:class:`~lfs_telemetry.telemetry.comparison.LapComparison` so that the
page and Studio say the same; the tests compare the results with its.

The lap that another is compared with can be the best lap of another car.
The list names those as ``rivals`` and each comes as a document of the
same kind, made of the places LFS says the car was at
(:mod:`lfs_telemetry.telemetry.car_laps`): it has the lap clock, the speed
and the path, and nothing of the pedals, the steering or the gear, so the
charts of those show the lap of the driver alone. Where a car brakes
cannot be known without its pedal: beside another car, the table says
where each of the two began to slow down, read off the speed.

The map is the one of the other tabs: the page draws the circuit with the
same code as its map of the session, with the same layers
(:mod:`.observer_layers`), and offers what the map of Analysis in Studio
does besides them: what the lap is painted by (the time
gained or lost, the speed, the pedals, the state of the tyres), with the
colours, the scales and the rules of that map
(:mod:`lfs_telemetry.telemetry.track_map`), which the tests compare.
Pressing a corner of the table shows it on the map, as in Studio.

The page keeps the laps it has read in memory, a few of them, and nothing
anywhere else: there is no button to save a lap, and closing the page
forgets them.
"""

from __future__ import annotations

import json

from ..telemetry.display import COLOUR_PERCENTILES, display_for
from ..telemetry.map_style import MAP_CASING_WIDTH, MAP_PAINT_WIDTH, MAP_STYLE
from ..telemetry.track_map import (
    DELTA_SLOPE_COLUMN,
    DELTA_SMOOTH_M,
    PAINT_KINDS,
    TYRE_FAR,
    TYRE_GOOD,
    paint_colours,
)
from .observer_layers import layers_menu

#: Laps the page keeps whole in memory: the two it compares and the ones before them.
LAPS_KEPT = 8
#: The two laps on the map while nothing paints them. It lies on a dark
#: picture whatever the skin of the page: the lap that is looked at, and
#: the one it is compared with under it (wider, so that it shows as a rim
#: where both take the same line).
LAPS_MAP_LINES = {"lap": "#6dceff", "reference": "#cdd4dc"}
#: A corner pressed in the table is shown on the map with this much road
#: before and after it, this much room around the laps and this share of
#: the picture left free on each side: the figures of the map of Analysis
#: (``TrackMapDock.focus_corner``). The charts show it with ``charts_m`` of
#: the lap before and after, as the charts of Analysis do
#: (``question_page.CORNER_MARGIN_M``).
LAPS_CORNER_VIEW = {"along_m": 20.0, "around_m": 8.0, "padding": 0.08, "charts_m": 100.0}
#: The least of the lap that the charts show, zoomed in as far as they go.
LAPS_LEAST_SPAN_M = 30.0

_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 4v16h16M8 15l4-5 3 3 5-7"/></svg>'

LAPS_TAB = f"""
    <button type="button" data-view="laps" aria-pressed="false" id="view-laps-tab" hidden>
      {_ICON}
      <span id="view-laps"></span>
    </button>
"""

#: A difference of time under this, in seconds, is neither a gain nor a loss: the
#: ``LEVEL_S`` of the corner table of Studio, which the table of the page copies.
LAPS_LEVEL_S = 0.05

LAPS_PANEL = f"""
  <section id="laps-panel" aria-labelledby="h-laps">
    <h2>
      {_ICON}
      <span id="h-laps"></span>
      <span id="laps-note"></span>
    </h2>
    <p id="laps-empty" role="status"></p>
    <div id="laps-body" hidden>
      <div id="laps-session">
        <div id="laps-tiles"></div>
        <div id="laps-list"></div>
        <div class="block">
          <h3><span id="h-laps-pace"></span><span id="laps-pace-note"></span></h3>
          <div id="laps-pace"></div>
        </div>
        <div class="block">
          <h3><span id="h-laps-top"></span><span id="laps-top-note"></span></h3>
          <div id="laps-top"></div>
        </div>
      </div>
      <div id="laps-compare">
        <div id="laps-pick">
          <label class="laps-choice"><b class="laps-mark compared">L</b>
            <select id="laps-compared"></select></label>
          <label class="laps-choice" id="laps-reference-choice"><b class="laps-mark reference">R</b>
            <select id="laps-reference"></select></label>
          <label class="laps-follow"><input type="checkbox" id="laps-follow" checked>
            <span id="laps-follow-text"></span></label>
          <b id="laps-total"></b>
        </div>
        <p id="laps-wait" role="status"></p>
        <div id="laps-where" hidden>
          <div class="block" id="laps-map-box">
            <div id="laps-map-tools">
              <select id="laps-paint"></select>
              __LAPS_LAYERS__
              <span class="map-zoom">
                <button type="button" class="map-action" id="laps-zoom-out" aria-controls="laps-map" disabled>−</button>
                <button type="button" class="map-action" id="laps-zoom-reset" aria-controls="laps-map" disabled>
                  <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9V4h5m6 0h5v5m0 6v5h-5m-6 0H4v-5"/>
                    <circle cx="12" cy="12" r="3"/></svg>
                </button>
                <button type="button" class="map-action" id="laps-zoom-in" aria-controls="laps-map" disabled>+</button>
              </span>
            </div>
            <div class="circuit"><canvas id="laps-map" tabindex="-1"></canvas></div>
            <div id="laps-map-key"></div>
          </div>
          <div class="block" id="laps-corners-box">
            <h3><span id="h-laps-corners"></span><span id="laps-corners-note"></span></h3>
            <div id="laps-corners"></div>
          </div>
        </div>
        <div class="block" id="laps-charts" hidden>
          <div id="laps-charts-top">
            <p class="laps-key" id="laps-key"></p>
            <output id="laps-at"></output>
            <span class="map-zoom">
              <button type="button" class="map-action" id="laps-span-out" disabled>−</button>
              <button type="button" class="map-action" id="laps-span-all" disabled>
                <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9V4h5m6 0h5v5m0 6v5h-5m-6 0H4v-5"/>
                  <circle cx="12" cy="12" r="3"/></svg>
              </button>
              <button type="button" class="map-action" id="laps-span-in" disabled>+</button>
            </span>
          </div>
          <div id="laps-plots">
            <div id="laps-bands"></div>
            <div id="laps-rows"></div>
            <div id="laps-metres"></div>
            <div id="laps-cursor" hidden></div>
          </div>
        </div>
      </div>
    </div>
  </section>
"""

LAPS_STYLE = """
  /* The laps of the session take the whole page: their list beside two of them compared. */
  main:not([data-view=laps]) #laps-panel { display: none; }
  main[data-view=laps] { grid-template-columns: minmax(0,1fr); }
  /* Nothing else stays beside them, whatever state the picture of the driver is in. */
  main[data-view=laps]:not([data-fullscreen],.remote-hold) > :not(#laps-panel,#remote-wait) {
    display: none !important; }
  #laps-panel { grid-area: 1 / 1; flex: 1; container: laps / inline-size;
    --reference: var(--text); --compared: var(--accent); --throttle: var(--good); --brake: var(--bad);
    /* What a tyre does past its limit, in the colours of its lamps on the overlay. */
    --lock: #ff5050; --spin: #ffffff; --slide: #33bbfd;
    /* The map, with what is said under it, and the rows of the charts share the height
       of the window. */
    --map: clamp(230px,33vh,430px); --unit: clamp(30px,(100vh - 340px - var(--map))/7.7,64px); }
  /* On a light ground the lamps would not show: the red of a lock as Studio has it, and
     the white and the blue darker. */
  :root[data-mode="light"] #laps-panel { --lock: #9c0a22; --spin: #5b5f6b; --slide: #0b7fc4; }
  #laps-note { margin-left: auto; color: var(--dim); font: 500 13px var(--font); }
  #laps-empty { margin: auto; padding: var(--pad); color: var(--dim); text-align: center; }
  #laps-empty:empty, #laps-wait:empty, #laps-map-key:empty { display: none; }
  #laps-body { flex: 1; min-height: 0; overflow-y: auto; display: grid; gap: var(--gap); padding: var(--pad);
    grid-template-columns: minmax(330px,31fr) minmax(0,69fr); align-items: start; }
  #laps-body[hidden], #laps-where[hidden], #laps-charts[hidden] { display: none; }
  #laps-session, #laps-compare { display: flex; flex-direction: column; gap: 8px; min-width: 0; }
  #laps-panel h3 { display: flex; align-items: center; gap: 8px; margin: 0 0 6px; color: var(--me);
    font: 650 12.5px/1.35 var(--font); letter-spacing: .055em; text-transform: uppercase; }
  #laps-panel h3 > span + span { margin-left: auto; color: var(--dim); font: 500 12px/1.35 var(--font);
    letter-spacing: 0; text-align: right; text-transform: none; }
  #laps-tiles { display: grid; grid-template-columns: repeat(4,minmax(0,1fr)); gap: 6px; }
  #laps-tiles .block { display: flex; flex-direction: column; padding: 6px 8px; }
  #laps-tiles i { color: var(--dim); font: 600 10.5px/1.2 var(--figures); font-style: normal;
    letter-spacing: .04em; overflow-wrap: anywhere; text-transform: uppercase; }
  #laps-tiles b { margin-top: auto; padding-top: 3px; font: 700 17px/1.25 var(--figures); }
  #laps-tiles small { min-height: 1.25em; color: var(--dim); font: 500 11.5px/1.25 var(--figures); }
  #laps-panel table { width: 100%; border-collapse: collapse; color: var(--text); font: 500 13px var(--figures);
    font-variant-numeric: tabular-nums; }
  #laps-panel th { padding: 3px 6px; color: var(--dim); font: 600 10.5px/1.2 var(--figures); letter-spacing: .04em;
    text-align: right; text-transform: uppercase; vertical-align: bottom; white-space: nowrap; }
  #laps-panel td { padding: 4px 6px; border-top: 1px solid var(--rule); text-align: right; white-space: nowrap; }
  #laps-panel :is(th,td):first-child { text-align: left; }
  #laps-list { max-height: 42vh; overflow-y: auto; }
  #laps-list tr[data-lap] { cursor: pointer; }
  #laps-list tr.reference td { background: color-mix(in srgb,var(--reference) 8%,transparent); }
  #laps-list tr.compared td { background: color-mix(in srgb,var(--compared) 15%,transparent); }
  #laps-list .stint td { padding: 7px 6px 3px; color: var(--me); font: 700 11px var(--figures);
    letter-spacing: .06em; text-transform: uppercase; text-align: left; border-top: 0; }
  #laps-panel .best { color: var(--good); }
  #laps-panel .off { color: var(--dim); }
  #laps-panel .chip { margin-left: 4px; padding: 1px 6px; border-radius: 8px; background: var(--raised);
    color: var(--dim); font: 600 10.5px var(--font); }
  .laps-mark { display: inline-block; width: 18px; height: 18px; margin-right: 6px; border-radius: 50%;
    font: 700 11px/18px var(--figures); text-align: center; vertical-align: middle; color: var(--ink-on-accent); }
  .laps-mark.reference { background: var(--reference); }
  .laps-mark.compared { background: var(--compared); }
  .laps-mark.none { background: none; box-shadow: inset 0 0 0 1px var(--line); }
  #laps-pick { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 12px; }
  .laps-choice { display: inline-flex; align-items: center; }
  #laps-pick select { min-height: var(--control); padding: 0 8px; border: 1px solid var(--line); border-radius: 8px;
    background: var(--field); color: var(--text); font: 600 14px var(--figures); }
  .laps-follow { display: inline-flex; align-items: center; gap: 6px; color: var(--dim); font-size: 13px; }
  #laps-total { margin-left: auto; font: 700 22px var(--figures); }
  #laps-total.good { color: var(--good); }
  #laps-total.bad { color: var(--bad); }
  #laps-wait { margin: 0; color: var(--dim); }
  #laps-where { display: grid; gap: 8px; grid-template-columns: minmax(280px,40fr) minmax(0,60fr); align-items: start; }
  /* The circuit, as on the other maps, with the buttons of their zoom; before them, what
     the lap is painted by and the layers, as on the map of Analysis. */
  #laps-map-box { --control: 28px; container: laps-map / inline-size; }
  @container laps-map (max-width: 420px) {
    #laps-layers-name { display: none; }
  }
  #laps-map-tools { display: flex; align-items: center; gap: 6px; margin: 0 0 6px; }
  #laps-paint { flex: 1; min-width: 0; min-height: var(--control); padding: 0 6px; border: 1px solid var(--line);
    border-radius: 5px; background: var(--field); color: var(--text); font: 600 13px var(--font); }
  #laps-map-box .map-zoom { margin-left: 0; }
  #laps-map-box .circuit { flex: none; height: calc(var(--map) - 56px); overflow: hidden; border-radius: 4px 4px 0 0; }
  #laps-map { position: absolute; inset: 0; width: 100%; height: 100%; display: block; touch-action: manipulation; }
  .laps-key { display: flex; flex-wrap: wrap; align-items: center; gap: 3px 14px; margin: 6px 0 0;
    color: var(--text); font: 500 12px var(--figures); }
  /* What the map shows is told on its own ground, dark whatever the skin. */
  #laps-map-key { display: flex; flex-wrap: wrap; align-items: center; gap: 2px 14px; min-height: 56px;
    padding: 4px 8px; border-radius: 0 0 4px 4px; background: __MAP_BG__; color: __MAP_TEXT__;
    font: 500 12px var(--figures); }
  .laps-legend { flex: 1; display: grid; grid-template-columns: repeat(3,1fr); gap: 2px 0; }
  .laps-legend b { grid-column: 1 / -1; font-weight: 600; text-align: center; }
  .laps-legend i { grid-column: 1 / -1; display: flex; height: 8px; overflow: hidden; border-radius: 2px; }
  .laps-legend u { flex: 1; }
  .laps-legend span:nth-of-type(2) { text-align: center; }
  .laps-legend span:nth-of-type(3) { text-align: right; }
  .laps-legend.bands { grid-template-columns: repeat(2,1fr); gap: 2px 10px; }
  .laps-legend.bands span { text-align: left; }
  .laps-legend.bands em { display: inline-block; width: 10px; height: 10px; margin-right: 6px; border-radius: 2px;
    vertical-align: -1px; }
  .laps-swatch { display: inline-block; width: 18px; height: 0; margin-right: 6px; vertical-align: middle;
    border-top: 2px solid var(--compared); }
  .laps-swatch.reference { border-top: 2px dashed var(--reference); }
  .laps-swatch.throttle { border-color: var(--throttle); }
  .laps-swatch.brake { border-color: var(--brake); }
  #laps-map-key .laps-swatch { border-top-width: 3px; }
  #laps-map-key .laps-swatch.line { border-top: 2px dashed #fff; }
  #laps-corners-box { min-width: 0; overflow-x: auto; container: laps-corners / inline-size; }
  /* Nine columns, as in Studio: less air between them, and the bars beside the time lost
     only in a box with room for them. */
  #laps-corners :is(th,td) { padding-inline: 4px; }
  @container laps-corners (max-width: 980px) {
    #laps-corners .laps-bars { display: none; }
  }
  #laps-corners th { white-space: normal; }
  /* A corner is shown on the map by pressing it. */
  #laps-corners tr[data-corner] { cursor: pointer; }
  #laps-corners tr[data-corner]:is(:hover,:focus-visible) td { background: color-mix(in srgb,var(--compared) 12%,transparent); }
  #laps-corners tr[data-corner]:focus-visible { outline: 2px solid var(--accent); outline-offset: -2px; }
  #laps-corners small { margin-left: 3px; font-size: 11px; }
  /* As in the Summary of Studio: the corner is a link, the times are clocks, the lap is the foot. */
  #laps-corners .laps-corner { color: var(--accent); white-space: pre; }
  #laps-corners :is(.laps-clock,.laps-delta) { font-variant-numeric: tabular-nums; }
  #laps-corners .laps-delta .laps-bar { margin-right: 6px; vertical-align: middle; }
  #laps-corners tr.laps-whole td { background: var(--tile); font-weight: 700; }
  #laps-corners .good { color: var(--good); }
  #laps-corners .bad { color: var(--bad); }
  /* Past the limit: a small sign and its seconds for each thing the tyres did, on a
     patch of its colour. Each kind in a place of its own, from the left of the column. */
  #laps-panel :is(th,td).laps-pasts-cell { text-align: left; }
  .laps-pasts { display: grid; gap: 3px; justify-items: start; align-items: center; }
  .laps-past { display: inline-flex; align-items: center; gap: 3px; padding: 0 5px; border-radius: 4px;
    color: var(--past); background: color-mix(in srgb,var(--past) 16%,transparent);
    font: 600 11px/15px var(--figures); }
  .laps-past .sign { width: auto; height: 9px; }
  .laps-past.lock { --past: var(--lock); }
  .laps-past.spin { --past: var(--spin); }
  .laps-past.slide { --past: var(--slide); }
  .laps-bar { display: inline-block; position: relative; width: 74px; height: 10px; vertical-align: middle;
    background: linear-gradient(90deg,transparent 49%,var(--line) 49%,var(--line) 51%,transparent 51%); }
  .laps-bar i { position: absolute; top: 1px; height: 8px; border-radius: 2px; }
  /* The channels of both laps over the same places of the lap: the name of each and the
     ends of its scale in the margin, its lines alone in the plot. The corners are bands
     behind the lines, never over them. */
  #laps-charts { --gutter: 134px; padding: 8px 10px 4px; touch-action: pan-y; }
  #laps-charts-top { display: flex; align-items: center; gap: 4px 10px; margin: 0 0 2px; --control: 26px; }
  #laps-charts-top .laps-key { flex: 1; margin: 0; }
  #laps-charts-top .map-zoom { margin-left: 0; }
  #laps-at { color: var(--dim); font: 500 12px var(--figures); white-space: nowrap; }
  #laps-plots.held { cursor: grabbing; }
  #laps-plots { position: relative; padding-top: 16px; }
  #laps-bands { position: absolute; inset: 16px 0 16px var(--gutter); pointer-events: none; }
  #laps-bands i { position: absolute; top: 0; bottom: 0; background: color-mix(in srgb,var(--text) 6%,transparent); }
  #laps-bands b { position: absolute; top: -16px; transform: translateX(-50%); color: var(--dim);
    font: 600 11px/16px var(--figures); }
  .laps-row { position: relative; display: grid; grid-template-columns: calc(var(--gutter) - 42px) 42px minmax(0,1fr);
    border-top: 1px solid var(--rule); }
  .laps-name { display: flex; flex-direction: column; justify-content: center; min-width: 0; padding-right: 4px; }
  .laps-name b { color: var(--dim); font: 700 10.5px/1.25 var(--figures); letter-spacing: .05em;
    overflow-wrap: anywhere; text-transform: uppercase; }
  .laps-name output { display: flex; flex-wrap: wrap; align-items: baseline; column-gap: 6px; min-height: 1.3em;
    font: 600 12.5px/1.3 var(--figures); white-space: nowrap; }
  .laps-name small { color: var(--dim); font-size: 11px; font-weight: 500; }
  .laps-scale { display: flex; flex-direction: column; justify-content: space-between; padding: 1px 6px 1px 0;
    color: var(--dim); font: 600 10.5px/1 var(--figures); text-align: right; }
  .laps-scale i { font-style: normal; }
  /* A plot shows a stretch of the lap: what lies outside it is cut off. */
  .laps-plot { position: relative; min-width: 0; overflow: hidden; }
  .laps-plot svg, .laps-figure svg { display: block; width: 100%; height: 100%; }
  .laps-figure svg { overflow: visible; }
  :is(.laps-plot,.laps-figure) path { fill: none; vector-effect: non-scaling-stroke; }
  .laps-plot .zero { stroke: var(--outline); stroke-width: 1; }
  .laps-plot .reference { stroke: var(--reference); stroke-width: 1.5; stroke-dasharray: 5 4; stroke-linecap: butt; }
  .laps-plot .compared { stroke: var(--compared); stroke-width: 2; }
  .laps-plot .delta { stroke: var(--yellow); stroke-width: 2; }
  .laps-plot .throttle { stroke: var(--throttle); }
  .laps-plot .brake { stroke: var(--brake); }
  #laps-metres { position: relative; height: 16px; margin-left: var(--gutter); border-top: 1px solid var(--rule); }
  #laps-metres u { position: absolute; top: 2px; color: var(--dim); font: 600 10.5px/14px var(--figures);
    text-decoration: none; transform: translateX(-50%); white-space: nowrap; }
  #laps-metres u.first { transform: none; }
  #laps-cursor { position: absolute; top: 16px; bottom: 16px; width: 1px; background: var(--text);
    pointer-events: none; }
  #laps-cursor[hidden] { display: none; }
  /* One figure a lap: the laps along and the figure up. */
  .laps-figure { position: relative; height: 96px; margin: 6px 8px 20px 46px; }
  .laps-figure .grid { stroke: var(--rule); stroke-width: 1; }
  .laps-figure .level { stroke: var(--dim); stroke-width: 1.5; stroke-dasharray: 6 4; stroke-linecap: butt; }
  .laps-figure .line { stroke: var(--accent); stroke-width: 2; }
  .laps-figure .ring { stroke: var(--tile); stroke-width: 12; }
  .laps-figure .dots { stroke: var(--accent); stroke-width: 8; }
  .laps-figure .out { stroke: var(--dim); stroke-width: 8; }
  .laps-figure .fastest { stroke: var(--good); stroke-width: 10; }
  .laps-figure i { position: absolute; left: -46px; width: 42px; transform: translateY(-50%); color: var(--dim);
    font: 600 10.5px var(--figures); font-style: normal; text-align: right; }
  .laps-figure u { position: absolute; top: calc(100% + 5px); transform: translateX(-50%); color: var(--dim);
    font: 600 10.5px var(--figures); text-decoration: none; white-space: nowrap; }
  html[data-touch-scroll] :is(#laps-map,#laps-charts,#laps-charts *) { touch-action: none; }
  /* The corner table has the nine columns of Studio: on a screen that is not wide it takes
     room from the map and writes a little smaller. */
  @container laps (max-width: 1600px) {
    #laps-where { grid-template-columns: minmax(230px,26fr) minmax(0,74fr); }
    #laps-corners :is(th,td) { font-size: 12px; padding-inline: 3px; }
    #laps-corners th { font-size: 9.5px; }
  }
  @container laps (max-width: 900px) {
    #laps-body { grid-template-columns: minmax(0,1fr); }
    #laps-where { grid-template-columns: minmax(0,1fr); }
    #laps-list { max-height: none; }
  }
  @container laps (max-width: 520px) {
    #laps-tiles { grid-template-columns: repeat(2,minmax(0,1fr)); }
    #laps-total { flex: 1 0 100%; margin-left: 0; }
    /* The name of each chart goes over it, and leaves the margin to the scale. */
    #laps-charts { --gutter: 42px; }
    .laps-row { grid-template-columns: 42px minmax(0,1fr); }
    .laps-name { grid-column: 1 / -1; flex-direction: row; align-items: baseline; justify-content: space-between;
      position: relative; z-index: 1; padding: 3px 0 1px; background: var(--tile); }
    /* The lists keep to the width of a telephone. */
    #laps-panel :is(th,td) { padding-inline: 3px; }
    #laps-panel table { font-size: 12px; }
    #laps-list th:last-child { font-size: 0; }
    #laps-list th:last-child::after { content: "%"; font-size: 10.5px; }
    #laps-corners .laps-bars { display: none; }
  }
"""

LAPS_PANEL = LAPS_PANEL.replace("__LAPS_LAYERS__", layers_menu("laps", "laps-map"))
LAPS_STYLE = LAPS_STYLE.replace("__MAP_BG__", str(MAP_STYLE["background"])).replace(
    "__MAP_TEXT__", str(MAP_STYLE["labelText"])
)

LAPS_JS = r"""
// ---- The laps of the session: their list, and two of them compared ----------------------
const LAPS = __LAPS__;
let lapsGrant = false;        // Studio lets this page see the laps
let lapsList = null;          // the list as the server last gave it
let lapsAsked = -1;           // the revision of the list that was last asked for (-1: none yet)
let lapsLoading = false;
const lapsDocs = new Map();   // the laps read whole, the newest read last. Nothing is stored.
const lapsPick = {reference:null, compared:null, follow:true};
let lapsShown = null;         // what is on screen: the lap looked at and the one it is compared with
let lapsCursor = null;        // the place of the lap that is looked at, in points of its channels
const lapsOffered = observed => observed && lapsGrant;

// A lap by its own number, as the other tabs call it ("L7"), and the best lap of another
// car by who drove it.
const lapsName = lap => lap.driver != null ? lap.driver || "—" : lap.lap == null ? "—" : lapLabel(lap.lap,true);
// Whether a lap, or the name of one, is the best lap of another car: "r" and its number.
const lapsRival = lap => lap?.driver != null;
const lapsRivalId = id => /^r\d+$/.test(id);

// What takes two laps. Each is a document of the server: channels read at the same places.
// The time lost so far, in seconds: that of LapComparison, which counts from the line.
function lapsDelta(reference, lap) {
  const a = reference.traces.t, b = lap.traces.t, out = new Array(Math.min(a.length,b.length));
  let start = null;
  for (let i = 0; i < out.length; i++) {
    const known = a[i] != null && b[i] != null;
    if (known && start == null) start = b[i]-a[i];
    out[i] = known ? (b[i]-a[i]-start)/1000 : null;
  }
  return out;
}
// The corners of both laps side by side, the straights together and the lap: seconds lost
// in each, which add up to the difference of the two lap times.
function lapsCorners(list, reference, lap) {
  const rows = [];
  let inCorners = 0;
  list.corners.forEach((corner,i) => {
    const a = reference.corners[i], b = lap.corners[i];
    if (!a || !b) return;
    const lost = (b.time_ms-a.time_ms)/1000;
    inCorners += lost;
    rows.push({n:corner.n, i, a, b, lost});
  });
  const whole = (lap.time_ms-reference.time_ms)/1000;
  return {rows, straights:whole-inCorners, whole};
}
// The laps to compare. The newest one, unless another was chosen, with the best of the
// others: the best lap of all, or the best before it when the newest is that one. The best
// lap of another car is compared with only when it is chosen.
function lapsPair(list, pick) {
  const laps = list.laps, byId = id => laps.find(lap => lap.id === id);
  if (!laps.length) return {reference:null, compared:null};
  let compared = pick.follow ? null : byId(pick.compared);
  compared ??= laps[laps.length-1];
  let reference = byId(pick.reference) ?? (list.rivals || []).find(rival => rival.id === pick.reference);
  if (!reference || reference.id === compared.id) {
    const others = laps.filter(lap => lap.id !== compared.id);
    const flying = others.filter(lap => lap.flying);
    reference = (flying.length ? flying : others).reduce((best,lap) => !best || lap.time_ms < best.time_ms ? lap : best,null);
  }
  return {reference:reference?.id ?? null, compared:compared.id};
}
// ---- What paints the lap on the map: the choices of the map of Analysis -----------------
let lapsPaint = null;         // the choice of the engineer: none until there is one
// Why a lap cannot be painted by a datum, "" when it can: where the time went takes two
// laps, and the rest takes its channel in the capture.
function lapsPaintProblem(kind, reference, lap) {
  if (kind === "lap") return "";
  if (kind === "delta") return reference ? "" : "two";
  const traces = lap.traces;
  const held = kind === "speed" ? traces.speed && lap.speed_scale
    : kind === "pedals" ? traces.throttle && traces.brake : traces.tyre;
  return held ? "" : "missing";
}
// What paints it now: the choice of the engineer and, until there is one, the laps in their
// colours for one lap and the time gained for two.
function lapsPaintKind(reference, lap) {
  const wanted = LAPS.paint.kinds.includes(lapsPaint) ? lapsPaint : reference ? "delta" : "lap";
  return lapsPaintProblem(wanted,reference,lap) ? "lap" : wanted;
}
// Where the time is lost, in seconds a metre: the slope of the delta averaged over some
// metres (telemetry/track_map.py, delta_slope). The ends are held, as numpy pads them.
function lapsSlope(delta, stepM) {
  const n = delta.length, raw = new Array(n);
  for (let i = 0; i < n; i++) {
    const before = Math.max(0,i-1), after = Math.min(n-1,i+1);
    raw[i] = after > before && delta[after] != null && delta[before] != null
      ? (delta[after]-delta[before])/((after-before)*stepM) : null;
  }
  const width = Math.max(Math.round(LAPS.paint.smooth_m/stepM),1) | 1, half = width >> 1;
  if (width < 2 || n < width) return raw;
  return raw.map((_,i) => {
    let sum = 0;
    for (let k = i-half; k <= i+half; k++) {
      const value = raw[Math.max(0,Math.min(n-1,k))];
      if (value == null) return null;
      sum += value;
    }
    return sum/width;
  });
}
// The two ends of the colours of the time lost, in seconds every hundred metres: the bulk
// of the values, the same on both sides of zero and rounded (telemetry/display.py,
// colour_limits).
function lapsReach(slope) {
  const {factor, least} = LAPS.paint.slope;
  const shown = slope.filter(value => value != null).map(value => value*factor).sort((a,b) => a-b);
  if (!shown.length) return null;
  const at = share => {
    const place = share/100*(shown.length-1), low = Math.floor(place), high = Math.ceil(place);
    return shown[low]+(shown[high]-shown[low])*(place-low);
  };
  const reach = Math.max(Math.abs(at(LAPS.paint.percentiles[0])),Math.abs(at(LAPS.paint.percentiles[1])),least/2);
  const raw = 2*reach/8, power = 10**Math.floor(Math.log10(raw));
  const step = [1,2,2.5,5,10].find(m => m*power >= raw*(1-1e-9))*power;
  return Math.ceil(reach/step-1e-9)*step;
}
// The value that paints each stretch between two points of the lap, with the two ends of
// its scale and its unit: what line_paint gives the map of Analysis (telemetry/track_map.py).
function lapsPainted(kind, reference, lap, delta) {
  const mean = values => Array.from({length:values.length-1},(_,i) =>
    values[i] == null || values[i+1] == null ? null : (values[i]+values[i+1])/2);
  if (kind === "delta") {
    const slope = lapsSlope(delta,lap.length_m/(lap.traces.t.length-1)), reach = lapsReach(slope);
    if (!reach) return null;
    const factor = LAPS.paint.slope.factor;
    return {kind, low:-reach, high:reach, unit:LAPS.paint.slope.unit,
      values:mean(slope).map(value => value == null ? null : value*factor)};
  }
  if (kind === "speed") return {kind, low:lap.speed_scale[0], high:lap.speed_scale[1], unit:LAPS.paint.units.speed,
    values:mean(lap.traces.speed)};
  if (kind === "pedals") {
    // The throttle over zero and the brake under it, whichever is pressed harder.
    const throttle = mean(lap.traces.throttle), brake = mean(lap.traces.brake);
    return {kind, low:-100, high:100, unit:LAPS.paint.units.pedals,
      values:throttle.map((gas,i) => gas == null || brake[i] == null ? null : brake[i] > gas ? -brake[i] : gas)};
  }
  // What the worst tyre does over each stretch: the server has taken the worst of its samples.
  return {kind, low:LAPS.paint.tyres[0], high:LAPS.paint.tyres[1], unit:"", values:lap.traces.tyre.slice(0,-1)};
}
// Which colour each stretch takes: the first at the low end of the scale and under it, the
// last at the high end and over it, -1 without a value (LinePaint.levels).
function lapsLevels(values, low, high, count) {
  const span = high-low;
  return values.map(value => value == null || !(span > 0) ? -1
    : Math.max(0,Math.min(count-1,Math.floor((value-low)/span*count))));
}
// The stretches of each colour as one path, and all those with a colour as another, for
// the dark rim under them.
function lapsPaintPaths(doc, levels, count) {
  const xs = doc.traces.x, ys = doc.traces.y;
  if (!xs || !ys || typeof Path2D === "undefined") return null;
  const by = new Array(count).fill(null);
  let all = null, before = -1;
  levels.forEach((level,i) => {
    const drawn = level >= 0 && xs[i] != null && ys[i] != null && xs[i+1] != null && ys[i+1] != null;
    if (drawn) {
      all ??= new Path2D();
      by[level] ??= new Path2D();
      // A stretch goes on from the one before it; a new colour starts a new line.
      if (before < 0) all.moveTo(xs[i],ys[i]);
      if (before !== level) by[level].moveTo(xs[i],ys[i]);
      all.lineTo(xs[i+1],ys[i+1]);
      by[level].lineTo(xs[i+1],ys[i+1]);
    }
    before = drawn ? level : -1;
  });
  return all && {by, all};
}
// What the colours of the painted lap mean, as the map of Analysis says it: the scale with
// its two ends and its middle, or the four bands of a tyre by name.
function lapsLegend(paint) {
  if (paint.kind === "tyres") return `<div class="laps-legend bands"><b>${esc(say("laps_legend_tyres"))}</b>`
    + paint.colours.map((colour,i) => `<span><em style="background:${colour}"></em>${esc(say("laps_band_"+(i+1)))}</span>`).join("")
    + "</div>";
  const signs = paint.kind !== "speed";
  const number = value => !value ? "0" : (signs && value > 0 ? "+" : "")+String(Number(value.toPrecision(6))).replace("-","−");
  return `<div class="laps-legend"><b>${esc(say("laps_legend_"+paint.kind)+" · "+paint.unit)}</b>`
    + `<i>${paint.colours.map(colour => `<u style="background:${colour}"></u>`).join("")}</i>`
    + [paint.low,(paint.low+paint.high)/2,paint.high].map(value => `<span>${number(value)}</span>`).join("") + "</div>";
}

// The end of a scale: a round figure that is not less than the value.
function lapsRound(value) {
  const power = 10**Math.floor(Math.log10(value)), unit = value/power;
  return [1,2,3,5,10].find(step => step >= unit-1e-9)*power;
}

async function lapsFetch(path) {
  const request = {cache:"no-store"};
  if (globalThis.LFS_REMOTE) Object.assign(request,{mode:"same-origin",credentials:"same-origin",redirect:"error"});
  // A refusal here is a permission that Studio took back, not the end of the invitation.
  const answer = await fetch(path,request);
  return answer.ok ? await answer.json() : null;
}
// "listed" is the line of the list for the best lap of another car. It goes by the same
// name when the car betters it: the one read before is then not the one the list names.
async function lapsDocument(id, listed = null) {
  const kept = lapsDocs.get(id);
  if (kept && (!listed || (kept.lap === listed.lap && kept.time_ms === listed.time_ms))) {
    lapsDocs.delete(id);
    lapsDocs.set(id,kept);  // used last
    return kept;
  }
  const lap = await lapsFetch("laps/"+id+".json").catch(() => null);
  if (!lap?.traces?.t) return null;
  lapsDocs.delete(id);
  lapsDocs.set(id,lap);
  for (const old of lapsDocs.keys()) {
    if (lapsDocs.size <= LAPS.kept) break;
    lapsDocs.delete(old);
  }
  return lap;
}
// Called with every picture of the timing: asks for the list when Studio has a newer one.
async function syncLaps(state) {
  const revision = state?.me?.laps ?? 0, offered = lapsOffered(!!state?.me);
  if (!offered) {
    if (lapsList || lapsDocs.size || lapsAsked !== -1) { lapsList = null; lapsDocs.clear(); lapsAsked = -1; void drawLaps(); }
    return;
  }
  if (workspace?.dataset.view !== "laps" || lapsLoading || revision === lapsAsked) return;
  lapsLoading = true;
  try {
    const list = revision ? await lapsFetch("laps.json").catch(() => null) : {laps:[], corners:[], zones:[], stint:{}};
    if (!list || !Array.isArray(list.laps)) return;  // asked again with the next picture
    lapsAsked = revision;
    lapsList = list;
    const named = [...list.laps,...(list.rivals || [])];
    // A lap that was read goes when the list has none by its number, and when it has another
    // one: a session that starts again counts its laps from 1 once more, and what was
    // chosen to compare was chosen among the laps of the one before.
    let again = false;
    for (const [id,kept] of [...lapsDocs]) {
      const line = named.find(lap => lap.id === id);
      const same = !!line && kept.lap === line.lap && kept.time_ms === line.time_ms;
      if (!same) lapsDocs.delete(id);
      if (line && !same && !lapsRivalId(id)) again = true;
    }
    if (again) Object.assign(lapsPick,{reference:null,compared:null,follow:true});
    await drawLaps();
  } finally { lapsLoading = false; }
}

const lapsSeconds = (ms, digits = 3) => ms == null ? "—" : (ms/1000).toFixed(digits);
const lapsGear = gear => gear < 0 ? "R" : gear === 0 ? "N" : String(gear);
function lapsTiles(list) {
  const stint = list.stint || {}, laps = list.laps;
  const counted = stint.counted?.length || 0;
  const bestLap = laps.find((lap,i) => stint.counted?.includes(i) && lap.time_ms === stint.best_ms);
  const tile = (name,figure,note = "") => `<div class="block"><i>${esc(name)}</i><b>${esc(figure)}</b><small>${esc(note)}</small></div>`;
  const behind = stint.theoretical_ms != null && stint.best_ms != null ? signed((stint.theoretical_ms-stint.best_ms)/1000,3) : "";
  const use = stint.fuel_pct_per_lap;
  return tile(say("laps_best"),lapTime(stint.best_ms),bestLap ? lapsName(bestLap) : "")
    + tile(say("laps_mean"),lapTime(stint.mean_ms),counted ? counted+" "+lapUnit(counted) : "")
    + tile(say("laps_theoretical"),lapTime(stint.theoretical_ms),behind)
    + tile(say("laps_fuel"),use != null ? say("me_per_lap",{change:percent(use,2)}) : "—",
        stint.fuel_laps != null ? say("laps_range",{laps:decimal(stint.fuel_laps.toFixed(1))+" "+lapUnit(stint.fuel_laps)}) : "");
}
function lapsTable(list, pair) {
  const laps = list.laps, sectors = Math.max(0,...laps.map(lap => lap.sectors_ms?.length || 0));
  const bestSector = Array.from({length:sectors},(_,k) =>
    Math.min(...laps.filter(lap => lap.flying && lap.sectors_ms?.length === sectors).map(lap => lap.sectors_ms[k])));
  const bestTime = Math.min(...laps.filter(lap => lap.flying).map(lap => lap.time_ms));
  const stints = new Set(laps.map(lap => lap.stint)).size;
  let rows = "", stint = null;
  for (const lap of [...laps].reverse()) {
    if (stints > 1 && lap.stint !== stint) {
      stint = lap.stint;
      rows += `<tr class="stint"><td colspan="${3+sectors}">${esc(say("laps_stint",{n:stint}))}</td></tr>`;
    }
    const role = lap.id === pair.compared ? "compared" : lap.id === pair.reference ? "reference" : "";
    const mark = role ? `<b class="laps-mark ${role}">${role === "reference" ? "R" : "L"}</b>` : `<b class="laps-mark none"></b>`;
    const chips = (lap.race_start ? `<span class="chip">${esc(say("laps_start"))}</span>` : "")
      + (lap.pit_in ? `<span class="chip">${esc(say("laps_pit"))}</span>` : "");
    const cells = Array.from({length:sectors},(_,k) => {
      const value = lap.sectors_ms?.length === sectors ? lap.sectors_ms[k] : null;
      const cls = value == null || !lap.flying ? "off" : value === bestSector[k] ? "best" : "";
      return `<td class="${cls}">${lapsSeconds(value)}</td>`;
    }).join("");
    rows += `<tr data-lap="${lap.id}" class="${role}"><td>${mark}${esc(lapsName(lap))}${chips}</td>`
      + `<td class="${lap.flying && lap.time_ms === bestTime ? "best" : lap.flying ? "" : "off"}">${lapTime(lap.time_ms)}</td>`
      + cells + `<td>${lap.fuel_used_pct == null ? "—" : decimal(lap.fuel_used_pct.toFixed(2))}</td></tr>`;
  }
  const heads = Array.from({length:sectors},(_,k) => `<th>S${k+1}</th>`).join("");
  return `<table><thead><tr><th>${esc(say("h_lap"))}</th><th>${esc(say("laps_time"))}</th>${heads}`
    + `<th>${esc(say("laps_fuel_pct"))}</th></tr></thead><tbody>${rows}</tbody></table>`;
}
// A small chart of one figure a lap: the laps along and the figure up.
function lapsFigure(laps, lines, {low, high, mark, labels, level = null}) {
  const n = laps.length, x = i => n > 1 ? 100*i/(n-1) : 50;
  const y = value => 100*(1-(Math.min(high,Math.max(low,value))-low)/((high-low) || 1));
  const point = (i,value) => x(i).toFixed(1)+" "+y(value).toFixed(1);
  let svg = labels.map(value => `<path class="grid" d="M0 ${y(value).toFixed(1)}H100"/>`).join("");
  if (level != null) svg += `<path class="level" d="M0 ${y(level).toFixed(1)}H100"/>`;
  for (const line of lines) {
    const known = line.values.map((value,i) => value == null ? null : point(i,value)).filter(Boolean);
    if (known.length > 1) svg += `<path class="${line.cls}" stroke-linejoin="round" d="M${known.join("L")}"/>`;
    // A dot is a line without length and with round ends, on a ring of the ground it lies on.
    if (line.dots) svg += line.values.map((value,i) => value == null ? "" :
      `<path class="ring" stroke-linecap="round" d="M${point(i,value)}h.01"/>`
      + `<path class="${line.dots(i)}" stroke-linecap="round" d="M${point(i,value)}h.01"/>`).join("");
  }
  const every = Math.max(1,Math.ceil(n/9));
  return `<div class="laps-figure"><svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">${svg}</svg>`
    + labels.map(value => `<i style="top:${y(value).toFixed(1)}%">${esc(mark(value))}</i>`).join("")
    + laps.map((lap,i) => i % every ? "" : `<u style="left:${x(i).toFixed(1)}%">${esc(lapsName(lap))}</u>`).join("")
    + "</div>";
}
function lapsPace(list) {
  const laps = list.laps.filter(lap => lap.stint === list.laps.at(-1)?.stint);
  const first = list.laps.length-laps.length, counted = new Set((list.stint.counted || []).map(i => i-first));
  const times = laps.map(lap => lap.time_ms/1000), good = times.filter((_,i) => counted.has(i));
  if (!good.length) return "";
  // The laps that count set the scale: a lap out of the pits would flatten the others.
  const best = Math.min(...good), worst = Math.max(...good), room = Math.max(0.5,(worst-best)*0.25);
  const low = best-room/2, high = worst+room;
  const step = [0.5,1,2,5,10,30].find(s => (high-low)/s <= 4) || 60;
  const labels = [];
  for (let value = Math.ceil(low/step)*step; value <= high; value += step) labels.push(value);
  return lapsFigure(laps,[{cls:"line", values:times.map((t,i) => counted.has(i) ? t : null),
    dots:i => times[i] === best ? "fastest" : "dots"},
    {cls:"out", values:times.map((t,i) => counted.has(i) ? null : Math.min(t,high)), dots:() => "out"}],
    {low, high, labels, level:best, mark:value => lapTime(Math.round(value*1000)).replace(/\.000$/,"").replace(/00$/,"")});
}
// The top speed of each lap of the stint: a tow, the wind or a car that is damaged show in it.
// The fastest of them is marked, and its level is drawn across.
function lapsTop(list) {
  const laps = list.laps.filter(lap => lap.stint === list.laps.at(-1)?.stint);
  const speeds = laps.map(lap => Number.isFinite(lap.top_kmh) ? lap.top_kmh : null);
  const known = speeds.filter(value => value != null);
  if (!known.length) return {figure:"", best:null};
  const best = Math.max(...known), least = Math.min(...known);
  const low = Math.floor((least-1)/5)*5, high = Math.max(low+10,Math.ceil((best+1)/5)*5);
  const step = [5,10,20,50].find(size => (high-low)/size <= 4) || 100;
  const labels = [];
  for (let value = Math.ceil(low/step)*step; value <= high; value += step) labels.push(value);
  return {best, figure:lapsFigure(laps,[{cls:"line", values:speeds, dots:i => speeds[i] === best ? "fastest" : "dots"}],
    {low, high, labels, level:best, mark:value => String(Math.round(value))})};
}
// The corners of the lap, as the table of the Summary of Studio has them: each figure with its
// difference to the reference in brackets, the pedals as metres earlier or later on the track,
// the time of each corner and what it lost or gained with its bar beside it, and at the foot
// the straights together and the whole lap.
function lapsCornerTable(list, reference, lap) {
  const compared = reference ? lapsCorners(list,reference,lap) : null;
  const rows = compared ? compared.rows
    : list.corners.map((corner,i) => ({n:corner.n, i, a:null, b:lap.corners[i], lost:null})).filter(row => row.b);
  // Beside another car, where each began to slow down takes the place of where the brake went on.
  const rival = lapsRival(reference), slows = rival ? "slows_m" : "brake_m";
  const change = (value,digits) => signed(value,digits,"±");
  // "81 (+4)": a figure and, with a reference, its difference to it.
  const figure = (a,b,digits = 0) => b == null ? "—" : b.toFixed(digits)+(a == null ? "" : ` (${change(b-a,digits)})`);
  // Metres from the apex, and against the reference where on the track: earlier or later.
  const pedal = (a,b,before) => {
    if (b == null) return "—";
    if (a == null) return String(Math.round(b));
    const shift = Math.round(before ? a-b : b-a);
    const where = !shift ? say("laps_same_metre")
      : shift < 0 ? say("laps_earlier",{n:-shift}) : say("laps_later",{n:shift});
    return `${Math.round(b)} (${where})`;
  };
  // One scale for the corners and the straights: the lap is their sum, not one more of them.
  const losses = compared ? [...rows.map(row => row.lost),compared.straights] : [];
  const scale = Math.max(0,...losses.map(value => Math.abs(Number(value.toFixed(2)))));
  const level = value => Math.abs(value) <= LAPS.level_s;
  const bar = value => {
    const size = scale ? Math.abs(Number(value.toFixed(2)))/scale*36 : 0;
    const colour = level(value) ? "var(--dim)" : value > 0 ? "var(--bad)" : "var(--good)";
    return `<span class="laps-bar laps-bars"><i style="width:${size.toFixed(1)}px;left:${(value > 0 ? 38 : 36-size).toFixed(1)}px;background:${colour}"></i></span>`;
  };
  const lost = (value,barred = true) => value == null ? `<td class="laps-delta off">—</td>`
    : `<td class="laps-delta ${level(value) ? "" : value > 0 ? "bad" : "good"}">${barred ? bar(value) : ""}${change(value,2)}</td>`;
  const time = ms => `<td class="laps-clock">${(ms/1000).toFixed(2)}</td>`;
  // What the lap did past the limit in each corner: locked, spun, slid. For each, the sign
  // that the tyres of the overlay light, small and in the colour of its lamp, with the
  // seconds; pointing at it says what it is, in the words of Studio. A slide is one thing
  // with two ends: it names the axle that slid, and both on two lines when both did. Each
  // kind that the lap has keeps its own place across the rows, to be read down the table.
  const seconds = (b,key) => b[key] >= 0.05 ? decimal(b[key].toFixed(1)) : null;
  const sign = (kind,lines,title) => `<span class="laps-past ${kind}" title="${esc(title)}">${signIcon(kind)}`
    + `<span>${lines.map(esc).join("<br>")}</span></span>`;
  const one = (kind,key) => b => {
    const lasted = seconds(b,key);
    return lasted && sign(kind,[lasted],say("laps_past_"+kind,{seconds:lasted}));
  };
  const slide = b => {
    const ends = [["front","sliding_front_s"],["rear","sliding_rear_s"]]
      .map(([end,key]) => [end,seconds(b,key)]).filter(([,lasted]) => lasted);
    return ends.length ? sign("slide",ends.map(([end,lasted]) => say("me_"+end,{change:lasted})),
      ends.map(([end,lasted]) => say("laps_past_"+end,{seconds:lasted})).join(" · ")) : null;
  };
  const past = [[one("lock","locked_s"),"44px"],[one("spin","spinning_s"),"44px"],[slide,"1fr"]]
    .filter(([draw]) => rows.some(row => draw(row.b)));
  const events = b => !past.some(([draw]) => draw(b)) ? "—"
    : `<span class="laps-pasts" style="grid-template-columns:${past.map(([,wide]) => wide).join(" ")}">`
      + past.map(([draw]) => draw(b) || "<i></i>").join("") + "</span>";
  const head = [say("laps_corner"),say("laps_in_kmh"),say("laps_low_kmh"),say("laps_out_kmh"),
    rival ? say("laps_slows") : say("laps_brakes"),say("laps_floored"),say("laps_limit"),say("laps_time_s"),say("laps_lost")]
    .map((name,i) => `<th${i === 6 ? ' class="laps-pasts-cell"' : ""}>${esc(name)}</th>`).join("");
  const inCorners = lap.corners.reduce((sum,corner) => sum+(corner ? corner.time_ms : 0),0);
  return `<table><thead><tr>${head}</tr></thead><tbody>`
    + rows.map(({n,i,a,b,lost:value}) => `<tr data-corner="${i}" tabindex="0"><td class="laps-corner">${n}  ${list.corners[i].kind === "left" ? "↰" : "↱"}</td>`
      + `<td>${figure(a?.entry_kmh,b.entry_kmh)}</td><td>${figure(a?.min_kmh,b.min_kmh)}</td><td>${figure(a?.exit_kmh,b.exit_kmh)}</td>`
      + `<td>${pedal(a?.[slows],b[slows],true)}</td><td>${pedal(a?.floored_m,b.floored_m,false)}</td>`
      + `<td class="laps-pasts-cell">${events(b)}</td>${time(b.time_ms)}${lost(value)}</tr>`).join("")
    + `<tr><td>${esc(say("laps_straights"))}</td><td colspan="6"></td>${time(lap.time_ms-inCorners)}${lost(compared ? compared.straights : null)}</tr>`
    + `<tr data-corner="-1" tabindex="0" class="laps-whole"><td>${esc(say("h_lap"))}</td><td colspan="6"></td>${time(lap.time_ms)}${lost(compared ? compared.whole : null,false)}</tr>`
    + "</tbody></table>";
}
// One row of the charts: its name and what it reads at the place looked at, the two ends
// of its scale, and the lines of the laps over the same places of the lap.
function lapsRow(id, name, weight, lines, {low, high, top, bottom, zero = false}) {
  const span = (high-low) || 1, y = value => (100*(1-(Math.min(high,Math.max(low,value))-low)/span)).toFixed(1);
  const path = values => {
    const n = values.length;
    let d = "", pen = false;
    values.forEach((value,i) => {
      if (value == null) { pen = false; return; }
      d += (pen ? "L" : "M")+(100*i/(n-1)).toFixed(2)+" "+y(value);
      pen = true;
    });
    return d;
  };
  return `<div class="laps-row"><div class="laps-name"><b>${esc(name)}</b><output id="laps-read-${id}"></output></div>`
    + `<div class="laps-scale"><i>${esc(top)}</i><i>${esc(bottom)}</i></div>`
    + `<div class="laps-plot" style="height:calc(var(--unit)*${weight})"><svg id="laps-plot-${id}" viewBox="${lapsViewBox()}" preserveAspectRatio="none" aria-hidden="true">`
    + (zero ? `<path class="zero" d="M0 ${y(0)}H100"/>` : "")
    + lines.map(line => line.values ? `<path class="${line.cls}" stroke-linejoin="round" d="${path(line.values)}"/>` : "").join("")
    + `</svg></div></div>`;
}
// The charts of the lap looked at, over those of the lap it is compared with when there is
// one: the rows, and which lap is which line.
function lapsCharts(reference, lap, delta) {
  const both = key => [reference?.traces[key],lap.traces[key]].filter(Boolean).flat().filter(value => value != null);
  const lines = (key,cls = "") => [reference && {cls:"reference"+cls, values:reference.traces[key]},
    {cls:"compared"+cls, values:lap.traces[key]}].filter(Boolean);
  const figure = value => String(Number(value.toPrecision(2)));
  let rows = "";
  if (delta) {
    const reach = lapsRound(Math.max(0.05,...delta.filter(value => value != null).map(Math.abs)));
    rows += lapsRow("delta",say("laps_delta"),1.4,[{cls:"delta", values:delta}],
      {low:-reach, high:reach, zero:true, top:"+"+figure(reach), bottom:"−"+figure(reach)});
  }
  const speeds = both("speed");
  if (speeds.length) {
    const low = Math.floor(Math.min(...speeds)/20)*20, high = Math.ceil(Math.max(...speeds)/20)*20;
    rows += lapsRow("speed",say("laps_speed"),2.6,lines("speed"),{low, high, top:String(high), bottom:String(low)});
  }
  const pedals = both("throttle").length > 0;
  if (pedals) rows += lapsRow("pedals",say("laps_pedals"),1.4,[...lines("brake"," brake"),...lines("throttle"," throttle")],
    {low:0, high:100, top:"100", bottom:"0"});
  const steer = both("steer");
  if (steer.length) {
    const most = Math.ceil(Math.max(5,...steer.map(Math.abs))/5)*5;
    rows += lapsRow("steer",say("laps_steering"),1.3,lines("steer"),
      {low:-most, high:most, zero:true, top:"+"+most+"°", bottom:"−"+most+"°"});
  }
  const gears = both("gear");
  if (gears.length) {
    const low = Math.min(...gears), high = Math.max(...gears);
    rows += lapsRow("gear",say("laps_gear"),1,lines("gear"),{low:low-0.5, high:high+0.5, top:lapsGear(high), bottom:lapsGear(low)});
  }
  const swatch = (cls,text) => `<span><i class="laps-swatch ${cls}"></i>${esc(text)}</span>`;
  return {rows, key:swatch("compared",lapsName(lap)+" · "+lapTime(lap.time_ms))
    + (reference ? swatch("reference",lapsName(reference)+" · "+lapTime(reference.time_ms)+say("laps_ref")) : "")
    + (pedals ? swatch("throttle",say("laps_throttle"))+swatch("brake",say("laps_brake")) : "")};
}

// ---- The stretch of the lap that the charts show: all of it, or what they are zoomed to --
let lapsSpan = [0,1];         // shares of the lap, from the line to the line
const LAPS_ROWS = ["delta","speed","pedals","steer","gear"];
// Each row is drawn over the whole lap once; zooming only moves what of it is in sight.
const lapsViewBox = () => `${(lapsSpan[0]*100).toFixed(3)} -3 ${((lapsSpan[1]-lapsSpan[0])*100).toFixed(3)} 106`;
// The box of the plots in the window: where the pointer is over the lap.
const lapsPlotBox = () => $("laps-metres").getBoundingClientRect();
// Show the stretch: every row cut to it, the corners in it as bands behind the rows with
// their numbers over them, the metres under them and the place that is looked at.
function lapsShowSpan() {
  const shown = lapsShown;
  if (!shown) return;
  const [from,to] = lapsSpan, wide = to-from, length = shown.lap.length_m;
  const place = metres => (metres/length-from)/wide*100;
  for (const id of LAPS_ROWS) $("laps-plot-"+id)?.setAttribute("viewBox",lapsViewBox());
  let last = -Infinity;
  updateMarkup($("laps-bands"),shown.list.corners.map(corner => {
    const left = Math.max(0,place(corner.start_m)), right = Math.min(100,place(corner.end_m));
    if (right <= left) return "";
    const middle = (left+right)/2, room = middle-last > 1.4 && middle > 1 && middle < 99;
    if (room) last = middle;
    return `<i style="left:${left.toFixed(2)}%;width:${(right-left).toFixed(2)}%"></i>`
      + (room ? `<b style="left:${middle.toFixed(2)}%">${corner.n}</b>` : "");
  }).join(""));
  const every = [10,25,50,100,250,500,1000,2000].find(step => wide*length/step <= 6) || 5000;
  let marks = "";
  for (let at = Math.ceil(from*length/every-1e-9)*every; at <= to*length+1e-9; at += every) {
    const left = Math.max(0,place(at));
    if (left <= 96) marks += `<u${left < 3 ? ' class="first"' : ""} style="left:${left.toFixed(2)}%">${at} m</u>`;
  }
  updateMarkup($("laps-metres"),marks);
  updateDisabled($("laps-span-in"),wide*length <= LAPS.least_m+1e-9);
  updateDisabled($("laps-span-out"),wide >= 1);
  updateDisabled($("laps-span-all"),wide >= 1);
  lapsRead(shown,lapsCursor);
}
// Zoom the charts about a place of the screen and move them so that what was under one
// place is under another: the wheel, two fingers and dragging, as on the maps.
function lapsSpanGesture(factor, point, from = point) {
  const plot = lapsShown && lapsPlotBox();
  if (!plot?.width || !Number.isFinite(factor)) return;
  const [start,end] = lapsSpan, wide = end-start, least = Math.min(1,LAPS.least_m/lapsShown.lap.length_m);
  const share = at => (at.clientX-plot.left)/plot.width;
  const held = start+share(from)*wide;  // the place of the lap that was under the first point
  const next = Math.max(least,Math.min(1,wide/factor));
  const first = Math.max(0,Math.min(1-next,held-share(point)*next));
  lapsSpan = [first,first+next];
  lapsShowSpan();
}
// The buttons zoom about the place looked at while it is in sight, else about the middle;
// a factor of 0 shows the whole lap again.
function lapsZoomSpan(factor) {
  const plot = lapsShown && lapsPlotBox();
  if (!plot?.width) return;
  if (!factor) {
    lapsSpan = [0,1];
    return lapsShowSpan();
  }
  const [from,to] = lapsSpan, at = lapsCursor == null ? null : lapsCursor/(lapsShown.lap.traces.t.length-1);
  const share = at != null && at >= from && at <= to ? (at-from)/(to-from) : 0.5;
  lapsSpanGesture(factor,{clientX:plot.left+share*plot.width});
}
// What the laps read at the place that is looked at.
function lapsRead(shown, at) {
  const {reference, lap, delta} = shown;
  const set = (id,html) => { const node = $("laps-read-"+id); if (node) updateMarkup(node,html); };
  const value = (doc,key) => at == null ? null : doc?.traces[key]?.[at];
  // The lap looked at and, smaller, the one it is compared with.
  const two = (key,text) => {
    const b = value(lap,key), a = value(reference,key);
    return b == null ? "" : esc(text(b))+(a == null ? "" : `<small>R ${esc(text(a))}</small>`);
  };
  set("delta",at == null || delta?.[at] == null ? "" : esc(signed(delta[at],lapsRival(reference) ? 2 : 3)+" s"));
  set("speed",two("speed",kmh => decimal(kmh.toFixed(0))+" km/h"));
  set("steer",two("steer",degrees => decimal(degrees.toFixed(1))+"°"));
  set("gear",two("gear",lapsGear));
  const gas = value(lap,"throttle"), brake = value(lap,"brake");
  set("pedals",gas == null ? "" : esc(percent(gas,0)+" · "+percent(brake ?? 0,0)));
  const points = lap.traces.t.length, cursor = $("laps-cursor");
  updateText($("laps-at"),at == null ? "" : Math.round(at*lap.length_m/(points-1))+" m");
  // Its line on the charts, while the stretch they show holds it.
  const share = at == null ? -1 : (at/(points-1)-lapsSpan[0])/(lapsSpan[1]-lapsSpan[0]);
  updateHidden(cursor,share < 0 || share > 1);
  if (!cursor.hidden) cursor.style.left = `calc(var(--gutter) + (100% - var(--gutter)) * ${share.toFixed(4)})`;
}
// Look at a place of the lap: the charts read it and the map shows the car there.
function lapsLook(at) {
  if (!lapsShown) return;
  lapsCursor = at;
  lapsRead(lapsShown,at);
  lapsMapChanged(false,true);
}
// A corner of the table is pressed: the map shows it as large as it fits, with some road
// before and after it, every chart shows it with some of the lap round it, and the place
// looked at goes to its apex. As in Studio.
function lapsShowCorner(index) {
  const shown = lapsShown, corner = shown?.list.corners[index];
  if (!corner) return;
  const length = shown.lap.length_m, points = shown.lap.traces.t.length, step = length/(points-1);
  const {along_m, around_m, charts_m} = LAPS.corner;
  lapsSpan = [Math.max(0,(corner.start_m-charts_m)/length),Math.min(1,(corner.end_m+charts_m)/length)];
  const from = Math.max(0,Math.floor((corner.start_m-along_m)/step)), to = Math.min(points-1,Math.ceil((corner.end_m+along_m)/step));
  let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity;
  for (const doc of [shown.reference,shown.lap]) {
    const xs = doc?.traces.x, ys = doc?.traces.y;
    for (let i = from; xs && ys && i <= to; i++) {
      if (xs[i] == null || ys[i] == null) continue;
      x0 = Math.min(x0,xs[i]); x1 = Math.max(x1,xs[i]);
      y0 = Math.min(y0,ys[i]); y1 = Math.max(y1,ys[i]);
    }
  }
  if (x0 <= x1) lapsFocus = [x0-around_m,y0-around_m,x1+around_m,y1+around_m];
  lapsCursor = Math.max(0,Math.min(points-1,Math.round(corner.apex_m/step)));
  lapsShowSpan();
  lapsMapChanged(false,true);
}

// ---- The circuit, as the other maps draw it, and where the car was ----------------------
let lapsView = null, lapsMapFrame = null, lapsBase = null, lapsFollowing = false;
let lapsFocus = null;         // a rectangle of the world that the map has been asked to show
// The circuit of these laps, while it is the one of the session on screen.
const lapsCircuit = () => track && lapsList?.track && track.track === lapsList.track ? track : null;
// A track without a road of its own, while it is the one of these laps: where the picture
// of its environment lies. The map stays as large as the lap, which is what is looked at.
const lapsVenue = () => venue && lapsList?.track && venue.track === lapsList.track ? venue : null;
// Where the numbers of the corners go: the circuit says it, and a track that the
// application has no table of takes them from beside the line of the first lap.
const lapsCornerNumbers = circuit => circuit?.corners
  ?? (lapsList?.corners ?? []).filter(corner => corner.number).map(corner => [corner.n,...corner.number]);
// What this map can draw of the circuit: the layers of every map of the page.
const lapsLayers = () => {
  const circuit = lapsCircuit();
  return {picture:!!(circuit ?? lapsVenue())?.image, edges:!!circuit, sectors:!!circuit, line:!!circuit?.line,
    corners:lapsCornerNumbers(circuit).length > 0};
};
// Draw the map with the next frame of the screen, however many times it is asked for. A new
// circuit starts from the whole picture; "follow" lets the map go with the place looked at.
function lapsMapChanged(reset = false, follow = false) {
  if (reset) lapsView = null;
  if (follow) lapsFollowing = true;
  if (workspace?.dataset.view !== "laps") return;
  lapsMapFrame ??= requestAnimationFrame(drawLapsMap);
}
function changeLapsView(factor, point, from = point) {
  const v = lapsView;
  if (!v || !Number.isFinite(factor)) return;
  zoomView(v,factor,$("laps-map"),point,from);
  // A button zooms on the middle of the map: the place looked at is brought back to it.
  lapsMapChanged(false,!point);
}
function syncLapsZoom() {
  const v = lapsView, canvas = $("laps-map");
  updateDisabled($("laps-zoom-in"),!v || v.zoom >= v.max);
  updateDisabled($("laps-zoom-out"),!v || v.zoom <= v.min);
  updateDisabled($("laps-zoom-reset"),!v || (v.zoom === 1 && !v.x && !v.y));
  const cursor = v?.dragging ? "grabbing" : v?.zoom > 1 ? "grab" : "";
  if (canvas.style.cursor !== cursor) canvas.style.cursor = cursor;
}
// The path a lap drove, in metres of the world: built once for each lap.
const lapsPaths = new WeakMap();
function lapsPath(doc) {
  if (!doc || typeof Path2D === "undefined") return null;
  if (lapsPaths.has(doc)) return lapsPaths.get(doc);
  const xs = doc.traces.x, ys = doc.traces.y;
  let path = null, pen = false;
  for (let i = 0; i < (xs && ys ? xs.length : 0); i++) {
    if (xs[i] == null || ys[i] == null) { pen = false; continue; }
    path ??= new Path2D();
    if (pen) path.lineTo(xs[i],ys[i]);
    else path.moveTo(xs[i],ys[i]);
    pen = true;
  }
  lapsPaths.set(doc,path);
  return path;
}
// Where the car was at a point of a lap and the way it was going: anticlockwise from
// north, as InSim says it of the cars of the other maps.
function lapsPlace(doc, at) {
  const xs = doc.traces.x, ys = doc.traces.y;
  if (!xs || !ys || xs[at] == null || ys[at] == null) return null;
  const a = Math.max(0,at-1), b = Math.min(xs.length-1,at+1);
  const known = xs[a] != null && ys[a] != null && xs[b] != null && ys[b] != null;
  const dx = known ? xs[b]-xs[a] : 0, dy = known ? ys[b]-ys[a] : 0;
  return {x:xs[at], y:ys[at], heading_rad:dx || dy ? Math.atan2(-dx,dy)+0 : NaN};
}
// Without a circuit to draw, the map is as large as the lap.
function lapsBounds(doc) {
  const xs = doc?.traces.x?.filter(value => value != null), ys = doc?.traces.y?.filter(value => value != null);
  if (!xs?.length || !ys?.length) return null;
  const x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
  const margin = Math.max(x1-x0,y1-y0)*0.03+5;
  return [x0-margin,y0-margin,x1+margin,y1+margin];
}
// Everything on the map but the car: the circuit with the layers that are ticked, the
// two laps and the numbers of the corners.
function lapsPaintMap(g, box, {k,X,Y}, circuit, shown, splits) {
  g.lineJoin = "round"; g.lineCap = "round";
  if (circuit) {
    // The circuit as every map of the page draws it, with the layers that are ticked.
    const profile = roadProfile(circuit);
    paintMapBase(g,profile,X,Y,k,box,false,{line:mapLayers.line});
    if (mapLayers.sectors && (profile || splits.length))
      drawSplits(g,splits,X,Y,Math.max(8,circuit.width*k),box,profile,k);
  // Without a road, the picture of where it was driven lies under the laps, as clear as
  // on the map of the session.
  } else if (lapsVenue()) paintCircuitImage(g,lapsVenue(),X,Y,k,box,true);
  const paint = shown?.paint, paths = [lapsPath(shown?.reference),lapsPath(shown?.lap)];
  g.save();
  g.translate(X(0),Y(0));
  g.scale(k,-k);
  g.lineJoin = "round"; g.lineCap = "round";
  if (paint) {
    // Under the painted lap, the laps are thin lines: where it has no colour, its line shows.
    g.strokeStyle = MAP_STYLE.neutralLap; g.lineWidth = 1/k;
    for (const path of paths) if (path) g.stroke(path);
    g.strokeStyle = MAP_STYLE.casing; g.lineWidth = LAPS.paint.widths.rim/k; g.stroke(paint.paths.all);
    g.lineWidth = LAPS.paint.widths.line/k;
    paint.paths.by.forEach((path,level) => {
      if (!path) return;
      g.strokeStyle = paint.colours[level];
      g.stroke(path);
    });
  } else {
    // Each lap in its colour. The one it is compared with lies under the lap looked at,
    // and wider: where both take the same line it stays in sight as a rim.
    const lines = [[paths[0],LAPS.lines.reference,4.6],[paths[1],LAPS.lines.lap,2.4]].filter(([path]) => path);
    g.strokeStyle = MAP_STYLE.casing;
    for (const [path,,width] of lines) { g.lineWidth = (width+2)/k; g.stroke(path); }
    for (const [path,colour,width] of lines) { g.strokeStyle = colour; g.lineWidth = width/k; g.stroke(path); }
  }
  g.restore();
  if (!circuit && mapLayers.corners) paintCornerNumbers(g,lapsCornerNumbers(null),X,Y,box);
}
// All of that changes far less often than the place that is looked at: it is kept as one
// picture, at most 16 MiB of it, and the car is drawn over it.
function lapsMapBase(canvas, box, ratio, view, circuit, shown, splits) {
  const {width,height} = canvas;
  if (width*height > 4*1024*1024 || Math.max(width,height) > 4096) return null;
  const key = [circuit,lapsVenue(),lapsList?.corners,circuitImage,layersKey(),view.k,view.cx,view.cy,box.width,box.height,
    ratio,shown,JSON.stringify(splits)];
  if (lapsBase && lapsBase.key.every((value,i) => value === key[i])) return lapsBase.surface;
  const surface = lapsBase?.surface ?? document.createElement?.("canvas");
  const g = surface?.getContext?.("2d");
  if (!g) return null;
  if (surface.width !== width || surface.height !== height) {
    surface.width = 0;
    surface.height = height;
    surface.width = width;
  }
  g.setTransform(ratio,0,0,ratio,0,0);
  g.clearRect(0,0,width/ratio,height/ratio);
  lapsPaintMap(g,box,view,circuit,shown,splits);
  lapsBase = {surface,key};
  return surface;
}
function drawLapsMap() {
  lapsMapFrame = null;
  const canvas = $("laps-map"), box = canvas.getBoundingClientRect();
  // A change of tab can hide the canvas for a moment: the map keeps its view.
  if (!box.width || !box.height) return;
  const ratio = window.devicePixelRatio || 1;
  const width = Math.max(1,Math.round(box.width*ratio)), height = Math.max(1,Math.round(box.height*ratio));
  if (canvas.width !== width) canvas.width = width;
  if (canvas.height !== height) canvas.height = height;
  const g = canvas.getContext("2d");
  g.setTransform(ratio,0,0,ratio,0,0);
  g.clearRect(0,0,width/ratio,height/ratio);
  const shown = lapsShown, circuit = lapsCircuit(), b = circuit?.bounds ?? lapsBounds(shown?.lap);
  syncLayers();
  if (!b) lapsView = null;
  else lapsView ??= {zoom:1,x:0,y:0};
  const v = lapsView, follow = lapsFollowing;
  lapsFollowing = false;
  if (!v) return syncLapsZoom();
  let view = projectMap(v,b,box);
  if (lapsFocus) {
    // The rectangle asked for, as large as it fits with some of the picture free round it.
    const [x0,y0,x1,y1] = lapsFocus, room = 1+2*LAPS.corner.padding;
    lapsFocus = null;
    v.zoom = Math.max(v.min,Math.min(v.max,Math.min(box.width/((x1-x0)*room),box.height/((y1-y0)*room))/v.scale));
    v.x = (x0+x1)/2-(b[0]+b[2])/2;
    v.y = (y0+y1)/2-(b[1]+b[3])/2;
    view = projectMap(v,b,box);
  }
  const at = shown && lapsCursor != null ? lapsPlace(shown.lap,lapsCursor) : null;
  // Zoomed in, the map goes with the place that is looked at when it leaves the picture.
  if (at && follow && v.zoom > 1) {
    const x = view.X(at.x), y = view.Y(at.y), edge = Math.min(36,box.width/5,box.height/5);
    if (x < edge || x > box.width-edge || y < edge || y > box.height-edge) {
      v.x = at.x-(b[0]+b[2])/2;
      v.y = at.y-(b[1]+b[3])/2;
      view = projectMap(v,b,box);
    }
  }
  syncLapsZoom();
  const splits = last?.session?.split_lines ?? [];
  const surface = g.drawImage && lapsMapBase(canvas,box,ratio,view,circuit,shown,splits);
  if (surface) {
    g.setTransform(1,0,0,1,0,0);
    g.drawImage(surface,0,0);
    g.setTransform(ratio,0,0,ratio,0,0);
  } else lapsPaintMap(g,box,view,circuit,shown,splits);
  // The car of the driver, as on every map.
  if (at) drawCar(g,{c:{me:true, heading_rad:at.heading_rad}, x:view.X(at.x), y:view.Y(at.y), r:8});
}

async function drawLaps() {
  const list = lapsList, laps = list?.laps || [];
  updateText($("laps-empty"),laps.length ? "" : say("laps_none")+". "+say("laps_soon"));
  updateHidden($("laps-body"),!laps.length);
  updateText($("laps-note"),laps.length && list.track ? list.track+" · "+(list.car || "") : "");
  if (!laps.length) { lapsShown = null; lapsSpan = [0,1]; return; }
  // The best lap of another car that the list names no more is not the one that was chosen:
  // another car can come to go by that name.
  const rivals = list.rivals || [];
  if (lapsRivalId(lapsPick.reference) && !rivals.some(rival => rival.id === lapsPick.reference)) lapsPick.reference = null;
  const pair = lapsPair(list,lapsPick);
  updateMarkup($("laps-tiles"),lapsTiles(list));
  updateMarkup($("laps-list"),lapsTable(list,pair));
  const stint = list.stint || {};
  updateText($("laps-pace-note"),[stint.trend_ms_per_lap != null ? say("pace_trend")+" "+say("me_per_lap",{change:signed(stint.trend_ms_per_lap/1000,2,"±")+" s"}) : "",
    stint.spread_ms != null ? say("laps_spread")+" "+(stint.spread_ms/1000).toFixed(2)+" s" : ""].filter(Boolean).join(" · "));
  updateMarkup($("laps-pace"),lapsPace(list));
  const top = lapsTop(list);
  updateText($("laps-top-note"),top.best == null ? "" : decimal(top.best.toFixed(1))+" km/h");
  updateMarkup($("laps-top"),top.figure);
  const option = (id,chosen,text) => `<option value="${esc(id)}"${id === chosen ? " selected" : ""}>${esc(text)}</option>`;
  const options = (chosen,skip) => laps.slice().reverse().filter(lap => lap.id !== skip).map(lap =>
    option(lap.id,chosen,lapsName(lap)+" · "+lapTime(lap.time_ms))).join("");
  // What a lap is compared with: another lap of the driver or, after those, the best lap
  // of another car, the quickest first. With a single lap of his own, only those.
  const others = rivals.length ? `<optgroup label="${esc(say("laps_rivals"))}">`
    + rivals.map(rival => option(rival.id,pair.reference,lapsName(rival)+" · "+lapLabel(rival.lap,true)+" · "+lapTime(rival.time_ms))).join("")
    + "</optgroup>" : "";
  const none = pair.reference == null ? `<option value="" selected>—</option>` : "";
  for (const [id,html] of [["laps-compared",options(pair.compared,null)],
      ["laps-reference",none+options(pair.reference,pair.compared)+others]]) {
    const select = $(id);
    if (document.activeElement !== select) updateMarkup(select,html);
  }
  updateHidden($("laps-reference-choice"),pair.reference == null && !rivals.length);
  $("laps-follow").checked = lapsPick.follow;
  const listed = rivals.find(rival => rival.id === pair.reference) ?? null;
  const asked = [pair.reference,pair.compared].filter(id => id != null);
  const loading = say("laps_loading",{name:lapsName(laps.find(lap => lap.id === pair.compared))});
  const alone = pair.reference == null ? say("laps_one") : listed ? say("laps_rival_note") : "";
  updateText($("laps-wait"),asked.every(id => lapsDocs.has(id)) ? alone : loading);
  const [reference,lap] = await Promise.all([pair.reference == null ? null : lapsDocument(pair.reference,listed),lapsDocument(pair.compared)]);
  // Another list, or another choice, may have come while the laps were on their way.
  if (list !== lapsList) return;
  const now = lapsPair(list,lapsPick);
  if (now.reference !== pair.reference || now.compared !== pair.compared) return;
  if (!lap || (pair.reference != null && !reference)) { updateText($("laps-wait"),loading); return; }
  updateText($("laps-wait"),alone);
  const delta = reference ? lapsDelta(reference,lap) : null;
  // What paints the lap: its choices as the map of Analysis offers them, with the reason
  // beside one that this lap cannot be painted by.
  const kind = lapsPaintKind(reference,lap), paint = kind === "lap" ? null : lapsPainted(kind,reference,lap,delta);
  if (paint) {
    paint.colours = LAPS.paint.colours[kind];
    paint.paths = lapsPaintPaths(lap,lapsLevels(paint.values,paint.low,paint.high,paint.colours.length),paint.colours.length);
  }
  lapsShown = {list, reference, lap, delta, paint:paint?.paths ? paint : null};
  const kinds = $("laps-paint");
  if (document.activeElement !== kinds) updateMarkup(kinds,LAPS.paint.kinds.map(name => {
    const problem = lapsPaintProblem(name,reference,lap);
    return `<option value="${name}"${name === kind ? " selected" : ""}${problem ? " disabled" : ""}>`
      + esc(say("laps_paint_"+name)+(problem === "missing" ? " ("+say("laps_paint_missing")+")" : ""))+"</option>";
  }).join(""));
  if (lapsCursor != null && lapsCursor >= lap.traces.t.length) lapsCursor = null;
  const total = $("laps-total"), whole = reference ? (lap.time_ms-reference.time_ms)/1000 : null;
  updateText(total,whole == null ? "" : signed(whole,3)+" s");
  total.className = whole == null ? "" : tone(whole,true,3);
  updateHidden($("laps-where"),false); updateHidden($("laps-charts"),false);
  updateText($("laps-corners-note"),lapsName(lap)+(reference ? " · "+lapsName(reference)+say("laps_ref") : ""));
  updateMarkup($("laps-corners"),lapsCornerTable(list,reference,lap));
  // Under the map, what its colours mean, or which lap is which, and the theoretical line.
  const swatch = (cls,colour,text) => `<span><i class="laps-swatch ${cls}"${colour ? ` style="border-color:${colour}"` : ""}></i>${esc(text)}</span>`;
  updateMarkup($("laps-map-key"),(lapsShown.paint ? lapsLegend(lapsShown.paint)
      : swatch("",LAPS.lines.lap,lapsName(lap))+(reference ? swatch("",LAPS.lines.reference,lapsName(reference)+say("laps_ref")) : ""))
    + (mapLayers.line && lapsCircuit()?.line ? swatch("line","",say("map_layer_line")) : ""));
  const charts = lapsCharts(reference,lap,delta);
  updateMarkup($("laps-key"),charts.key);
  updateMarkup($("laps-rows"),charts.rows);
  lapsShowSpan();
  lapsMapChanged();
}
function setupLaps() {
  $("view-laps").textContent = $("h-laps").textContent = say("laps");
  $("h-laps-pace").textContent = say("pace");
  $("h-laps-top").textContent = say("laps_top");
  $("laps-follow-text").textContent = say("laps_follow");
  $("laps-map").setAttribute("aria-label",say("h_map"));
  $("laps-paint").setAttribute("aria-label",say("laps_paint"));
  $("laps-paint").title = say("laps_paint");
  lapsPaint = recall("observer-laps-paint");
  $("laps-paint").addEventListener("change",event => {
    remember("observer-laps-paint",lapsPaint = event.target.value);
    void drawLaps();
  });
  // A corner of the table is shown on the map by pressing it; the line of the lap shows it whole again.
  const press = event => {
    const row = event.target.closest?.("tr[data-corner]");
    if (!row) return;
    const index = Number(row.dataset.corner);
    if (index >= 0) return lapsShowCorner(index);
    changeLapsView(0);
    lapsZoomSpan(0);
  };
  $("laps-corners").addEventListener("click",press);
  $("laps-corners").addEventListener("keydown",event => {
    if (event.key !== "Enter" && event.key !== " ") return;
    event.preventDefault();
    press(event);
  });
  $("h-laps-corners").textContent = say("laps_corners");
  $("laps-reference").setAttribute("aria-label",say("laps_reference"));
  $("laps-compared").setAttribute("aria-label",say("laps_compared"));
  const choose = () => {
    const reference = $("laps-reference").value;
    lapsPick.reference = lapsRivalId(reference) ? reference : Number(reference) || null;
    lapsPick.compared = Number($("laps-compared").value) || null;
    void drawLaps();
  };
  $("laps-reference").addEventListener("change",choose);
  $("laps-compared").addEventListener("change",() => { lapsPick.follow = false; choose(); });
  $("laps-follow").addEventListener("change",event => { lapsPick.follow = event.target.checked; void drawLaps(); });
  // A lap of the list is looked at by pressing it.
  $("laps-list").addEventListener("click",event => {
    const id = Number(event.target.closest("tr[data-lap]")?.dataset.lap);
    if (!id) return;
    lapsPick.follow = false;
    lapsPick.compared = id;
    void drawLaps();
  });
  // The pointer over the charts looks at that place of the lap, and it stays looked at
  // when the pointer leaves, to go to the map.
  const charts = $("laps-charts"), plots = $("laps-plots");
  let held = null;
  const point = event => {
    const plot = lapsShown && lapsPlotBox();
    if (!plot?.width || event.clientX < plot.left-1 || event.clientX > plot.right+1) return;
    const share = Math.max(0,Math.min(1,(event.clientX-plot.left)/plot.width));
    lapsLook(Math.round((lapsSpan[0]+share*(lapsSpan[1]-lapsSpan[0]))*(lapsShown.lap.traces.t.length-1)));
  };
  const letGo = () => {
    held = null;
    plots.classList.toggle("held",false);
  };
  // Zoomed in, the mouse drags the lap along; the wheel and two fingers zoom it, as a map.
  charts.addEventListener("pointerdown",event => {
    letGo();
    const zoomed = lapsSpan[1]-lapsSpan[0] < 1;
    if (!zoomed || event.pointerType === "touch" || event.button !== 0) return point(event);
    held = {id:event.pointerId, clientX:event.clientX};
    plots.classList.toggle("held",true);
  });
  charts.addEventListener("pointermove",event => {
    if (!held || held.id !== event.pointerId) return point(event);
    lapsSpanGesture(1,event,held);
    held.clientX = event.clientX;
  });
  for (const type of ["pointerup","pointercancel","pointerleave"]) charts.addEventListener(type,letGo);
  zoomGestures(charts,() => lapsShown,lapsSpanGesture);
  // A double click shows the whole lap again; on the whole lap, it lets go of the place.
  charts.addEventListener("dblclick",() => lapsSpan[1]-lapsSpan[0] < 1 ? lapsZoomSpan(0) : lapsLook(null));
  for (const [id,factor,label] of [["in",1.5,"map_zoom_in"],["out",1/1.5,"map_zoom_out"],["all",0,"map_zoom_reset"]]) {
    const button = $("laps-span-"+id);
    button.title = say(label);
    button.setAttribute("aria-label",say(label));
    button.addEventListener("click",() => lapsZoomSpan(factor));
  }

  // The map: the layers of every map of the page. One that is ticked draws this map again.
  setupLayers("laps",lapsLayers,() => void drawLaps());
  // Its zoom, with the buttons and the gestures of the other maps.
  for (const [id,factor,label] of [["in",1.5,"map_zoom_in"],["out",1/1.5,"map_zoom_out"],["reset",0,"map_zoom_reset"]]) {
    const button = $("laps-zoom-"+id);
    button.title = say(label);
    button.setAttribute("aria-label",say(label));
    button.addEventListener("click",() => changeLapsView(factor));
  }
  const canvas = $("laps-map");
  zoomGestures(canvas,() => lapsView,changeLapsView);
  let drag = null;
  const endDrag = () => {
    if (drag) drag.view.dragging = false;
    drag = null;
    syncLapsZoom();
  };
  canvas.addEventListener("pointerdown",event => {
    endDrag();
    if (event.pointerType === "touch" || !event.isPrimary || event.button !== 0 || !(lapsView?.zoom > 1)) return;
    drag = {id:event.pointerId, view:lapsView, clientX:event.clientX, clientY:event.clientY};
    canvas.setPointerCapture?.(event.pointerId);
  });
  canvas.addEventListener("pointermove",event => {
    if (!drag || drag.id !== event.pointerId || drag.view !== lapsView) return;
    drag.view.dragging = true;
    changeLapsView(1,event,drag);
    drag.clientX = event.clientX; drag.clientY = event.clientY;
  });
  for (const type of ["pointerup","pointercancel","lostpointercapture"]) canvas.addEventListener(type,endDrag);
  canvas.addEventListener("dblclick",() => changeLapsView(0));
  // The canvas is as large as its box: when the box changes, so does the map.
  if (typeof ResizeObserver !== "undefined") new ResizeObserver(() => lapsMapChanged()).observe(canvas);
}
""".replace(
    "__LAPS__",
    json.dumps(
        {
            "kept": LAPS_KEPT,
            "level_s": LAPS_LEVEL_S,
            "lines": LAPS_MAP_LINES,
            "corner": LAPS_CORNER_VIEW,
            "least_m": LAPS_LEAST_SPAN_M,
            "paint": {
                "kinds": list(PAINT_KINDS),
                "colours": {kind: paint_colours(kind) for kind in PAINT_KINDS[1:]},
                "smooth_m": DELTA_SMOOTH_M,
                "percentiles": list(COLOUR_PERCENTILES),
                "slope": {
                    "factor": display_for(DELTA_SLOPE_COLUMN).factor,
                    "least": display_for(DELTA_SLOPE_COLUMN).min_span,
                    "unit": display_for(DELTA_SLOPE_COLUMN).unit,
                },
                "units": {
                    "speed": display_for("speed_ms").unit,
                    "pedals": display_for("throttle").unit,
                },
                "tyres": [TYRE_GOOD - 0.5, TYRE_FAR + 0.5],
                "widths": {"line": MAP_PAINT_WIDTH, "rim": MAP_CASING_WIDTH},
            },
        },
        separators=(",", ":"),
    ),
)
