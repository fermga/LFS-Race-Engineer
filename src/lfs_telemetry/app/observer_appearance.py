"""Translate the bundled Studio colour catalogue to Observer CSS without Qt."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from ..appearance import (
    CUSTOM_SKIN,
    RACE_CLOCK,
    RACE_DISPLAY,
    SKINS,
    Skin,
    is_colour,
    is_typeface,
)

# The custom properties a skin colours, and where each comes from.
CUSTOM_COLOURS = {
    "--bg": "bg",
    "--panel": "panel",
    "--tile": "strip",
    "--field": "paper",
    "--line": "line",
    "--outline": "line",
    "--rule": "rule",
    "--text": "ink",
    "--dim": "soft",
    "--accent": "accent",
    "--trim": "trim",
    "--solid": "active",
    "--ink-on-accent": "hit",
    "--raised": "strip",
    "--active": "strip",
    "--good": "good",
    "--bad": "bad",
    "--warn": "warn",
}
# Every property a page sets for a custom skin and clears for a built-in one.
CUSTOM_PROPERTIES = (
    *CUSTOM_COLOURS,
    "--radius",
    "--title-font",
    "--figure-font",
    "--clock-font",
    "--font",
)


def custom_appearance(s: Skin) -> dict[str, Any]:
    """What a page needs of the user's own skin. Raise ``ValueError`` for anything else.

    Only ``#rrggbb`` colours, a corner radius and plain typeface names leave
    Studio. No path, image or free text can ride along.
    """
    colours = {name: getattr(s, field) for name, field in CUSTOM_COLOURS.items()}
    fonts = {"title": s.title, "text": s.text, "figures": s.figures}
    if (
        s.key != CUSTOM_SKIN
        or type(s.light) is not bool
        or type(s.radius) is not int
        or not 0 <= s.radius <= 24
        or not all(is_colour(value) for value in colours.values())
        or not is_typeface(fonts["title"])
        or not is_typeface(fonts["figures"])
        or not (fonts["text"] == "" or is_typeface(fonts["text"]))
    ):
        raise ValueError("Invalid Observer appearance")
    return {
        "skin": CUSTOM_SKIN,
        "light": s.light,
        "colours": colours,
        "radius": s.radius,
        "fonts": fonts,
    }


def custom_style(appearance: Mapping[str, Any]) -> str:
    """The same properties as one declaration list, for the first paint of a page."""
    fonts = appearance["fonts"]
    parts = [f"{name}:{value}" for name, value in appearance["colours"].items()]
    parts.append(f"--radius:{appearance['radius']}px")
    parts.append(f"--title-font:'{fonts['title']}',var(--font)")
    parts.append(f"--figure-font:'{fonts['figures']}',Oxanium,var(--font)")
    if fonts["figures"] == RACE_DISPLAY:
        parts.append(f"--clock-font:'{RACE_CLOCK}',var(--figure-font)")
    if fonts["text"]:
        parts.append(f"--font:'{fonts['text']}','Segoe UI',system-ui,sans-serif")
    parts.append(f"color-scheme:{'light' if appearance['light'] else 'dark'}")
    return ";".join(parts)


def _palette(s: Skin) -> str:
    mode = "light" if s.light else "dark"
    clock = f' --clock-font:"{s.clock}",var(--figure-font);' if s.race else ""
    # Keep tinted surfaces and solid buttons independent for text contrast.
    return f"""
    :root[data-skin="{s.key}"][data-mode="{mode}"] {{
      color-scheme:{mode}; --bg:{s.bg}; --panel:{s.panel}; --tile:{s.strip};
      --field:{s.paper}; --line:{s.line}; --outline:{s.line}; --rule:{s.rule};
      --text:{s.ink}; --dim:{s.soft}; --accent:{s.accent}; --trim:{s.trim};
      --solid:{s.active}; --ink-on-accent:{s.hit}; --raised:{s.strip}; --active:{s.strip};
      --good:{s.good}; --bad:{s.bad}; --warn:{s.warn}; --radius:{s.radius}px;
      --title-font:"{s.title}",var(--font); --figure-font:"{s.figures}",Oxanium,var(--font);
      --figures:var(--figure-font);{clock}
    }}"""


# No selector targets a canvas, a video element or a broadcast filter.
OBSERVER_STYLE = (
    "".join(_palette(s) for s in SKINS.values())
    + """
  :root[data-mode="light"] {
    --yellow:#855100; --purple:#7738ad; --blue-flag:#1450aa; --penalty:#8f4200;
    --off-course:#006d71; --retired:#4a4b56; --impact:#9e156d; --wall:#a41b3c;
    --object:#853676; --repair:#5d398b;
  }
  :root[data-skin] #views button, :root[data-skin] section h2 {
    font-family:var(--title-font);
  }
  :root[data-skin] #views button[aria-pressed=true] {
    background:var(--solid); color:var(--ink-on-accent); box-shadow:inset 0 -3px var(--trim);
  }
  :root[data-skin] .brand { font-family:Oxanium,var(--font); }
  :root[data-mode="light"] .brand::before {
    background:linear-gradient(90deg,#0065a3 0 25%,transparent 25% 38%,#188cc4 38% 63%,
      transparent 63% 76%,#50b3db 76% 100%);
  }
  /* A constant height avoids resizing the map when switching themes. */
  :root[data-skin] header { border-top:3px solid var(--trim); }
  :root[data-skin="engineer"] header {
    border-image:linear-gradient(90deg,#51b8ff 33.3%,#84d9ff 33.3% 66.6%,#dcf4ff 66.6%) 1; }
  :root[data-skin="cesav"] header {
    border-image:linear-gradient(90deg,#ad0c18,#f42133 65%,#ffb719 65% 79%,#f42133 79%,#ad0c18) 1; }
  :root[data-skin="cesav"] section h2 { box-shadow:inset 3px 0 var(--trim); }
  :root[data-skin="lfs"] header {
    border-image:linear-gradient(90deg,#26b8eb 40%,#f3c51b 40%) 1; }
  :root[data-skin="lfs"] :is(section h2,#log-label) { color:var(--accent); }
  :root[data-skin="lfs"] #board-hint { font-family:var(--font); }
  :root:is([data-skin="nineties"],[data-skin="single"],[data-skin="voltage"]) #views button,
  :root:is([data-skin="nineties"],[data-skin="single"]) section h2 { font-style:italic; }
  :root:is([data-skin="single"],[data-skin="nineties"],[data-skin="rally"]) section h2 {
    box-shadow:inset 4px 0 var(--trim);
  }
  :root[data-skin="aurora"] #views button[aria-pressed=true] {
    background:var(--active); color:var(--accent); border-radius:var(--radius);
  }
  :root[data-skin="aurora"] header {
    border-image:linear-gradient(90deg,#3adcc5,#a996ff) 1; }
  :root[data-skin="neon"] header {
    border-image:linear-gradient(90deg,#ff8edb,#a996ff) 1; }
  :root:is([data-skin="carbon"],[data-skin="neon"]) section h2 {
    background:linear-gradient(var(--tile),var(--panel));
  }
  :root[data-mode="light"] .state.away { color:#234f91; }
  :root[data-mode="light"] .flag.green { background:#daf3e7; color:#08643e; }
  :root[data-mode="light"] .flag.yellow { background:#ffdc3c; color:#181818; }
  :root[data-mode="light"] .flag.finish { background:#dee5ee; }
  :root[data-mode="light"] .penalty { background:#fff0d6; }
  :root[data-mode="light"] .notice:not(.compare) { background:var(--field); }
  :root[data-mode="light"] .camera-alert[data-kind=incident] { --tone:var(--wall); }
  :root[data-mode="light"] .camera-alert[data-kind=pit] { --tone:var(--warn); }
  :root[data-mode="light"] .camera-alert[data-kind=improving] { --tone:var(--good); }
  :root[data-mode="light"] .camera-alert[data-kind=pole] { --tone:var(--purple); }
  :root[data-mode="light"] #camera-panel #camera-auto[aria-pressed=true] {
    color:var(--good); background:var(--active); border-color:var(--good);
  }
  :root[data-mode="light"] #remote-leave:enabled:hover, :root[data-mode="light"] #remote-error {
    color:var(--bad);
  }
  :root[data-mode="light"] .wheels .up { color:#944200; }
  :root[data-mode="light"] .wheels .down { color:#1b5b95; }
  :root[data-mode="light"] .event:not(.active) { color:var(--dim); }
  :root[data-mode="light"] #driver-menu b { background:#15202e; border-radius:4px; }
  :root[data-mode="light"] .legend { background:#121c28; color:#d5e0ed; }
  /* The same LFS hues on light surfaces, without badges behind driver names.
     The on-air label is always over video and keeps the original LFS palette. */
  .lfs-ink.c0 { --day-ink:#111318; }
  .lfs-ink.c1 { --day-ink:#a31b2c; }
  .lfs-ink.c2 { --day-ink:#006135; }
  .lfs-ink.c3 { --day-ink:#744f00; }
  .lfs-ink.c4 { --day-ink:#174eae; }
  .lfs-ink.c5 { --day-ink:#901c8e; }
  .lfs-ink.c6 { --day-ink:#005e6f; }
  .lfs-ink.c7 { --day-ink:#4e5867; }
  :root[data-mode="light"] .lfs-ink:not(#bc-on-air *,#bc-graphics *) {
    color:var(--day-ink); text-shadow:none;
  }
"""
)
