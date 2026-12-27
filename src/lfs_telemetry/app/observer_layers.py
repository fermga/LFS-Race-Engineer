"""The layers of the maps of the page: what a map draws of the circuit.

They are the layers of the map of Analysis in Studio
(``studio/widgets/track_map_dock.py``): the aerial picture, the edges of
the track, the numbers of the corners, the finish line with the sectors
and the theoretical line. Every map of the page has the same menu, and
all of them share one choice, which the browser keeps: the map of the
session, the large one, the one beside the broadcast and the one of the
laps are one map.
"""

from __future__ import annotations

import json

#: The layers, in the order of the menu, and whether each is drawn until
#: somebody says otherwise: as in Studio, whose ``reference`` is ``line`` here.
MAP_LAYERS: dict[str, bool] = {
    "picture": True,
    "edges": True,
    "corners": True,
    "sectors": True,
    "line": False,
}


def layers_menu(prefix: str, controls: str) -> str:
    """The menu of the layers of the map ``controls``, its parts named after ``prefix``."""
    boxes = "".join(
        f'<label id="{prefix}-layer-{name}-row"><input type="checkbox" id="{prefix}-layer-{name}"'
        f' aria-controls="{controls}"><span id="{prefix}-layer-{name}-text"></span></label>'
        for name in MAP_LAYERS
    )
    return f"""<details class="map-layers" id="{prefix}-layers">
        <summary class="map-action" id="{prefix}-layers-button">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m12 3 9 5-9 5-9-5zM3 12l9 5 9-5M3 16l9 5 9-5"/></svg>
          <span id="{prefix}-layers-name"></span>
        </summary>
        <div class="map-layer-list" id="{prefix}-layer-list">{boxes}</div>
      </details>"""


LAYERS_STYLE = """
  /* The layers of a map: a button that opens their list over the map. */
  .map-layers { position: relative; letter-spacing: 0; text-transform: none; }
  .map-layers summary { margin-left: 0; list-style: none; }
  .map-layers summary::-webkit-details-marker { display: none; }
  .map-layers[open] summary { border-color: var(--me); }
  .map-layer-list { position: absolute; z-index: 4; top: calc(100% + 4px); right: 0; display: grid; gap: 2px;
    min-width: 215px; padding: 6px; background: var(--panel); border: 1px solid var(--outline); border-radius: 8px;
    box-shadow: 0 8px 24px #0008; color: var(--text); font: 500 13px var(--font); }
  .map-layer-list label { display: flex; align-items: center; gap: 8px; min-height: 30px; padding: 0 6px;
    border-radius: 5px; cursor: pointer; }
  .map-layer-list label:hover { background: var(--tile); }
  .map-layer-list label:has(:disabled) { color: var(--dim); cursor: default; }
  .map-layer-list label[aria-busy=true] { opacity: .65; cursor: progress; }
"""

LAYERS_JS = r"""
// ---- The layers of a map: those of the map of Analysis, one choice for every map --------
const LAYERS = __LAYERS__;
const mapLayers = {...LAYERS.shown};
const layerMenus = [];
const layersKey = () => LAYERS.names.map(name => +mapLayers[name]).join("");
// What this browser kept. Before there was a menu, the line had a button and a key of its own.
function recallLayers() {
  const kept = recall("observer-map-layers");
  for (const name of LAYERS.names) if (typeof kept?.[name] === "boolean") mapLayers[name] = kept[name];
  if (typeof kept?.line !== "boolean" && recall("observer-map-line") === true) mapLayers.line = true;
}
// The menu of one map. "can" says which layers that map can draw now: one it cannot is
// greyed, and one it says null of is not offered. "changed" hears which layer was ticked.
function setupLayers(prefix, can, changed) {
  const menu = $(prefix+"-layers"), button = $(prefix+"-layers-button");
  $(prefix+"-layers-name").textContent = button.title = say("map_layers");
  $(prefix+"-layer-line-row").title = say("map_line_hint");
  for (const name of LAYERS.names) {
    const box = $(prefix+"-layer-"+name);
    $(prefix+"-layer-"+name+"-text").textContent = say("map_layer_"+name);
    box.addEventListener("change",() => {
      mapLayers[name] = box.checked;
      remember("observer-map-layers",mapLayers);
      for (const other of layerMenus) other.changed(name);
    });
  }
  document.addEventListener("pointerdown",event => { if (menu.open && !menu.contains(event.target)) menu.open = false; });
  menu.addEventListener("keydown",event => {
    if (event.key !== "Escape" || !menu.open) return;
    menu.open = false;
    button.focus();
  });
  layerMenus.push({prefix, can, changed});
}
// Each menu as the layers are ticked and as its map can draw them.
function syncLayers() {
  for (const {prefix, can} of layerMenus) {
    const able = can();
    for (const name of LAYERS.names) {
      const box = $(prefix+"-layer-"+name);
      updateHidden($(prefix+"-layer-"+name+"-row"),able[name] == null);
      updateDisabled(box,!able[name]);
      if (box.checked !== mapLayers[name]) box.checked = mapLayers[name];
    }
  }
}
// The row of the picture says that it is on its way, or that it did not come.
function layersPicture(busy, failed) {
  for (const {prefix} of layerMenus) {
    const row = $(prefix+"-layer-picture-row");
    row.setAttribute("aria-busy",String(busy));
    if (failed !== undefined) row.title = failed ? say("map_photo_retry") : "";
  }
}
""".replace(
    "__LAYERS__",
    json.dumps({"names": list(MAP_LAYERS), "shown": MAP_LAYERS}, separators=(",", ":")),
)
