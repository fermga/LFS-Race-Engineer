"""Shared built-in colours and typography. Safe to import without Qt."""

from __future__ import annotations

import colorsys
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

DEFAULT_SKIN = "engineer"
# The skin a user composes. It is never part of the built-in catalogue.
CUSTOM_SKIN = "custom"
CUSTOM_COLOURS = ("bg", "panel", "menu", "accent", "ink", "soft", "menu_ink")
CUSTOM_FONTS = ("title", "text", "figures")
# What a shared skin file and the saved entry say they are.
CUSTOM_FORMAT = "lfs-race-engineer-skin"
# The project's own typefaces, drawn by tools/race_fonts.py.
RACE_DISPLAY = "Race Engineer Display"
RACE_CLOCK = "Race Engineer Clock"


@dataclass(frozen=True, slots=True)
class Skin:
    key: str
    light: bool
    radius: int
    corner: int
    bg: str
    panel: str
    paper: str
    strip: str
    menu: str
    ink: str
    soft: str
    line: str
    rule: str
    grid: str
    accent: str
    active: str
    hit: str
    trim: str
    good: str
    bad: str
    warn: str
    blue: str
    lap: str
    base: str
    capture: str
    # Only a custom skin names its typefaces (titles, text, figures) and menu text.
    fonts: tuple[str, str, str] | None = None
    menu_text: str = ""

    @property
    def tile(self) -> str:
        return self.strip if self.key == "classic" else self.panel

    @property
    def text(self) -> str:
        """The typeface of running text. Empty for the application's own."""
        return self.fonts[1] if self.fonts else ""

    @property
    def title(self) -> str:
        if self.fonts:
            return self.fonts[0]
        if self.key in {"engineer", "aurora", "single", "neon"}:
            return "Oxanium"
        if self.key in {"rally", "voltage", "carbon"}:
            return "Bahnschrift"
        if self.key == "lfs":
            return RACE_DISPLAY
        return "Arial" if self.key == "nineties" else "Segoe UI"

    @property
    def figures(self) -> str:
        if self.fonts:
            return self.fonts[2]
        return {
            "emerald": "Consolas",
            "graphite": "Segoe UI",
            "cesav": "Segoe UI",
            "nineties": "Arial",
            "rally": "Bahnschrift",
            "blueprint": "Bahnschrift",
            "lfs": RACE_DISPLAY,
        }.get(self.key, "Oxanium")

    @property
    def race(self) -> bool:
        """Whether the figures wear the race lettering of the LFS skin."""
        return self.figures == RACE_DISPLAY

    @property
    def digits(self) -> str:
        """The typeface of figures in tables and readings."""
        return RACE_DISPLAY if self.race else "Oxanium"

    @property
    def clock(self) -> str:
        """The typeface of a running time. The race lettering has a stopwatch."""
        return RACE_CLOCK if self.race else "Oxanium"

    @property
    def menu_ink(self) -> str:
        if self.menu_text:
            return self.menu_text
        return self.ink if self.key in {"graphite", "blueprint"} else "#f5f8ff"


# Keep the original application palette for clients that use create_app()
# without opening a Studio window. It is not a selectable skin.
CLASSIC = Skin(
    "classic",
    False,
    6,
    3,
    bg="#101418",
    panel="#161b21",
    paper="#101418",
    strip="#1c232c",
    menu="#161b21",
    ink="#d8dde3",
    soft="#9aa4b0",
    line="#2e3744",
    rule="#262d36",
    grid="#262d36",
    accent="#a5deff",
    active="#183e5c",
    hit="#d6f1ff",
    trim="#52baff",
    good="#3fbf5a",
    bad="#e0433a",
    warn="#e0a030",
    blue="#5dade2",
    lap="#ec7063",
    base="#1a2028",
    capture="#e0433a",
)

# fmt: off
SKINS = {
    ("engineer", False): Skin(
        "engineer", False, 7, 5,
        bg="#09121d", panel="#111f2e", paper="#0b1623", strip="#1a2c3f", menu="#0b1725",
        ink="#f1f8ff", soft="#b0c4d7", line="#324960", rule="#253a50", grid="#263a4d",
        accent="#82d8ff", active="#70ceff", hit="#051e32", trim="#51b8ff",
        good="#73e8ae", bad="#ff968b", warn="#ffd27b", blue="#73cdff", lap="#ff947f",
        base="#162639", capture="#bd2b43",
    ),
    ("engineer", True): Skin(
        "engineer", True, 7, 5,
        bg="#e4eef6", panel="#ffffff", paper="#f9fcff", strip="#e8f2fa", menu="#0b1725",
        ink="#0e2842", soft="#3b5870", line="#aac3d8", rule="#d5e4f0", grid="#d7e5ef",
        accent="#006196", active="#00699f", hit="#ffffff", trim="#0084c4",
        good="#00693e", bad="#b2292f", warn="#805004", blue="#00639b", lap="#bd3024",
        base="#f1f7fc", capture="#b72640",
    ),
    ("aurora", False): Skin(
        "aurora", False, 12, 10,
        bg="#090e1b", panel="#131c31", paper="#0e162a", strip="#1c2943",
        menu="#0e1728", ink="#ecf6ff", soft="#b0c1db", line="#304367",
        rule="#253552", grid="#243354", accent="#64f3d9", active="#54ead3",
        hit="#02231f", trim="#42ead4", good="#68e0ae", bad="#ffa492",
        warn="#ffcf65", blue="#6dc5ff", lap="#ff8b79", base="#172238",
        capture="#ad2c51",
    ),
    ("aurora", True): Skin(
        "aurora", True, 12, 10,
        bg="#e6eff0", panel="#feffff", paper="#f8fcfc", strip="#e8f4f4",
        menu="#101f36", ink="#0c233c", soft="#39586e", line="#b6cdcf",
        rule="#d6e5e9", grid="#d4e4e9", accent="#006e68", active="#006e6a",
        hit="#ffffff", trim="#007c74", good="#126441", bad="#a5272c",
        warn="#865600", blue="#046bab", lap="#be3539", base="#f3f9f9",
        capture="#ad2c51",
    ),
    ("nineties", False): Skin(
        "nineties", False, 1, 1,
        bg="#101214", panel="#1a1e23", paper="#11151a", strip="#2a3036",
        menu="#0a0c0f", ink="#f5f7fb", soft="#c2cbd5", line="#445059",
        rule="#333b45", grid="#333c48", accent="#ffda35", active="#ffda35",
        hit="#121314", trim="#ffd532", good="#80f0b5", bad="#ff8a7a",
        warn="#ffdb27", blue="#60ceff", lap="#ff8d72", base="#242933",
        capture="#bd2635",
    ),
    ("nineties", True): Skin(
        "nineties", True, 1, 1,
        bg="#c9cfd5", panel="#f8f9fa", paper="#f5f7f9", strip="#dae0e5",
        menu="#222930", ink="#141a22", soft="#3b4b5a", line="#9ea9b1",
        rule="#c8d1d9", grid="#ccd6de", accent="#734a00", active="#ffda35",
        hit="#121314", trim="#d7aa0d", good="#006344", bad="#ae1e24",
        warn="#754000", blue="#065caf", lap="#c23226", base="#e6eaee",
        capture="#bd2635",
    ),
    ("single", False): Skin(
        "single", False, 3, 4,
        bg="#0e0e12", panel="#1a1b22", paper="#121318", strip="#272932",
        menu="#121217", ink="#f7f7fa", soft="#bebfcb", line="#393b47",
        rule="#30303a", grid="#363640", accent="#ff797f", active="#d21635",
        hit="#ffffff", trim="#fe304c", good="#64dcac", bad="#ff8c80",
        warn="#ffcf65", blue="#6dc5ff", lap="#ff8b79", base="#1f2027",
        capture="#b21733",
    ),
    ("single", True): Skin(
        "single", True, 3, 4,
        bg="#e6e6e9", panel="#ffffff", paper="#faf9fa", strip="#f0edef",
        menu="#17171d", ink="#1a1c24", soft="#4a4b56", line="#c1c2cb",
        rule="#e4e3e7", grid="#dedde4", accent="#bd1032", active="#d01232",
        hit="#ffffff", trim="#dc1636", good="#077557", bad="#b12930",
        warn="#865600", blue="#046bab", lap="#be3539", base="#f8f7f8",
        capture="#b21733",
    ),
    ("rally", False): Skin(
        "rally", False, 3, 4,
        bg="#0b172a", panel="#172943", paper="#0e1e35", strip="#22395d",
        menu="#0a2863", ink="#f7fbff", soft="#bfcee5", line="#3a5477",
        rule="#2e4667", grid="#304660", accent="#ffb266", active="#ff9e38",
        hit="#111f37", trim="#ff9325", good="#64dcac", bad="#ff8c80",
        warn="#ffcf65", blue="#6ad7ff", lap="#ff9786", base="#13243c",
        capture="#b72531",
    ),
    ("rally", True): Skin(
        "rally", True, 3, 4,
        bg="#dce4ef", panel="#ffffff", paper="#f9fbfe", strip="#e5ecf7",
        menu="#0a2863", ink="#102043", soft="#425675", line="#adbbd2",
        rule="#d6dfec", grid="#d7e2ee", accent="#153f96", active="#ff9e35",
        hit="#111f37", trim="#f37c14", good="#077557", bad="#b12930",
        warn="#865600", blue="#065aaf", lap="#bd3327", base="#f3f6fc",
        capture="#b72531",
    ),
    ("emerald", False): Skin(
        "emerald", False, 8, 5,
        bg="#071914", panel="#102b24", paper="#0c211d", strip="#1b3932",
        menu="#0a211c", ink="#fcf9ee", soft="#b6cdc4", line="#405d50",
        rule="#2b463c", grid="#2c463d", accent="#eccf91", active="#e7ca92",
        hit="#10251c", trim="#c5a669", good="#64dcac", bad="#ff8c80",
        warn="#ffcf65", blue="#88d5fc", lap="#ff998b", base="#132f28",
        capture="#a52f39",
    ),
    ("emerald", True): Skin(
        "emerald", True, 8, 5,
        bg="#e3e7df", panel="#fffef9", paper="#fcfcf7", strip="#edf0e9",
        menu="#0a211c", ink="#152e27", soft="#465d53", line="#adbdb3",
        rule="#d9e1d8", grid="#d9e1d6", accent="#79531b", active="#124538",
        hit="#fffef5", trim="#997030", good="#077557", bad="#b12930",
        warn="#865600", blue="#0a5b88", lap="#b43229", base="#f6f7f2",
        capture="#a52f39",
    ),
    ("neon", False): Skin(
        "neon", False, 10, 6,
        bg="#100d20", panel="#1b1733", paper="#121027", strip="#292147",
        menu="#17122c", ink="#f7f4ff", soft="#c7bddf", line="#463a69",
        rule="#31284e", grid="#332954", accent="#edacff", active="#d3afff",
        hit="#220941", trim="#c699ff", good="#64dcac", bad="#ff9a97",
        warn="#ffcf65", blue="#77d6ff", lap="#ff9ebe", base="#211b3c",
        capture="#b21c56",
    ),
    ("neon", True): Skin(
        "neon", True, 10, 6,
        bg="#eae7f5", panel="#ffffff", paper="#fbfaff", strip="#efecf9",
        menu="#17122c", ink="#24173d", soft="#51466c", line="#cbbfe3",
        rule="#e8e3f2", grid="#e2dcef", accent="#7024af", active="#5f2cb3",
        hit="#ffffff", trim="#8031c8", good="#077557", bad="#ad2240",
        warn="#865600", blue="#005ba0", lap="#bf234f", base="#f7f5fd",
        capture="#b21c56",
    ),
    ("graphite", False): Skin(
        "graphite", False, 4, 4,
        bg="#111214", panel="#1b1c1f", paper="#151618", strip="#25262a",
        menu="#151619", ink="#fafafa", soft="#c6c8cc", line="#404247",
        rule="#323337", grid="#303237", accent="#ffffff", active="#f2f3f5",
        hit="#141516", trim="#d4d7dc", good="#64dcac", bad="#ff8c80",
        warn="#ffcf65", blue="#78cfff", lap="#ff9684", base="#1e1f22",
        capture="#b72c37",
    ),
    ("graphite", True): Skin(
        "graphite", True, 4, 4,
        bg="#f0f1f3", panel="#ffffff", paper="#ffffff", strip="#f5f6f7",
        menu="#ffffff", ink="#121315", soft="#4d5259", line="#c5c7cc",
        rule="#e1e3e6", grid="#e0e2e5", accent="#101114", active="#191a1d",
        hit="#ffffff", trim="#1e2025", good="#077557", bad="#b12930",
        warn="#865600", blue="#005e9a", lap="#b63021", base="#fafafb",
        capture="#b72c37",
    ),
    ("carbon", False): Skin(
        "carbon", False, 11, 6,
        bg="#111113", panel="#201f20", paper="#171718", strip="#302e2e",
        menu="#151618", ink="#fff8f2", soft="#cbc3be", line="#494444",
        rule="#393535", grid="#383333", accent="#ffab69", active="#ff903e",
        hit="#231406", trim="#ff873f", good="#64dcac", bad="#ff8c82",
        warn="#f9d570", blue="#8bcfff", lap="#ff9e86", base="#262425",
        capture="#b52632",
    ),
    ("carbon", True): Skin(
        "carbon", True, 11, 6,
        bg="#e9e7e4", panel="#fffefa", paper="#fcfcfb", strip="#efeeeb",
        menu="#151618", ink="#212022", soft="#595451", line="#c8c4c0",
        rule="#e5e2df", grid="#dfdcd9", accent="#a33c03", active="#a94308",
        hit="#ffffff", trim="#dc5806", good="#077557", bad="#ab1d28",
        warn="#7c4a00", blue="#14659d", lap="#b92e20", base="#f6f5f2",
        capture="#b52632",
    ),
    ("blueprint", False): Skin(
        "blueprint", False, 1, 2,
        bg="#082950", panel="#103660", paper="#0e3259", strip="#19446e",
        menu="#0a2e56", ink="#f4faff", soft="#bfdaef", line="#497498",
        rule="#27517a", grid="#305579", accent="#99ebff", active="#a4ecff",
        hit="#092c51", trim="#73ddfa", good="#64dcac", bad="#ffaf9d",
        warn="#ffe08b", blue="#8de4ff", lap="#ffb48c", base="#123b67",
        capture="#b52639",
    ),
    ("blueprint", True): Skin(
        "blueprint", True, 1, 2,
        bg="#deebf3", panel="#f8fcff", paper="#eff7fd", strip="#e4f2fb",
        menu="#f8fcff", ink="#14325b", soft="#375879", line="#87a8c0",
        rule="#c9deed", grid="#bfd3e4", accent="#00599b", active="#164d89",
        hit="#ffffff", trim="#1565ae", good="#077557", bad="#b12930",
        warn="#984100", blue="#00578f", lap="#ac4121", base="#edf6fb",
        capture="#b52639",
    ),
    ("voltage", False): Skin(
        "voltage", False, 5, 4,
        bg="#0c0d10", panel="#1a1d22", paper="#131519", strip="#272b31",
        menu="#0d0f13", ink="#fafbfc", soft="#c1c6ce", line="#393f47",
        rule="#30343b", grid="#34383f", accent="#abff38", active="#abff38",
        hit="#0d0f13", trim="#abff38", good="#71ebbc", bad="#ff968c",
        warn="#abff38", blue="#71ccff", lap="#ff907a", base="#202329",
        capture="#bb2641",
    ),
    ("voltage", True): Skin(
        "voltage", True, 5, 4,
        bg="#e9ebed", panel="#ffffff", paper="#ffffff", strip="#eff1f3",
        menu="#0d0f13", ink="#12141a", soft="#464e59", line="#bcc2c9",
        rule="#dfe3e7", grid="#dce0e5", accent="#336100", active="#abff38",
        hit="#0d0f13", trim="#abff38", good="#006849", bad="#ab1b27",
        warn="#396900", blue="#065fa6", lap="#bf3321", base="#f7f8f9",
        capture="#bb2641",
    ),
    ("cesav", False): Skin(
        "cesav", False, 6, 4,
        bg="#27282b", panel="#37383c", paper="#2a2b2e", strip="#44454a",
        menu="#202124", ink="#ffffff", soft="#d3d5da", line="#74777e",
        rule="#52545a", grid="#4d4e54", accent="#ffbf48", active="#b51525",
        hit="#ffffff", trim="#f62d39", good="#82f0b4", bad="#ff9c95",
        warn="#ffcf60", blue="#86d4ff", lap="#ffa29b", base="#3c3e42",
        capture="#ae1224",
    ),
    ("cesav", True): Skin(
        "cesav", True, 6, 4,
        bg="#e5e5e8", panel="#ffffff", paper="#fafafa", strip="#eeeff2",
        menu="#202124", ink="#222327", soft="#4e5057", line="#b0b2b9",
        rule="#dcdde0", grid="#d9dbdf", accent="#ae0d22", active="#b51525",
        hit="#ffffff", trim="#e21a2d", good="#076943", bad="#ae1721",
        warn="#854b00", blue="#0d5f93", lap="#ae1721", base="#f5f5f6",
        capture="#ae1224",
    ),
    # The black, blue and golden orange of the game's name. Blue marks titles and
    # links, gold whatever is chosen.
    ("lfs", False): Skin(
        "lfs", False, 2, 2,
        bg="#060708", panel="#151719", paper="#0c0d0e", strip="#24272a",
        menu="#000000", ink="#ffffff", soft="#bac8cc", line="#454a4f",
        rule="#2c3033", grid="#2e3236", accent="#26b8eb", active="#f3c51b",
        hit="#000000", trim="#f3c51b", good="#78fdb1", bad="#fd645d",
        warn="#feb400", blue="#26b8eb", lap="#f97d16", base="#1b1e20",
        capture="#c4261d",
    ),
    ("lfs", True): Skin(
        "lfs", True, 2, 2,
        bg="#d9dcde", panel="#ffffff", paper="#fcfcfc", strip="#eceeef",
        menu="#000000", ink="#000000", soft="#3f474d", line="#9da4a9",
        rule="#d2d6d9", grid="#d8dcdf", accent="#00648f", active="#f3c51b",
        hit="#000000", trim="#f3c51b", good="#004a27", bad="#8a0006",
        warn="#785b00", blue="#0074a8", lap="#c54d00", base="#f4f5f6",
        capture="#c4261d",
    ),
}
# fmt: on


_HEX = re.compile(r"#[0-9a-f]{6}")
_FONT = re.compile(r"[^\x00-\x1f\x7f\"'\\;{}<>&]{1,64}")
# Above this relative luminance black text reads better than white.
_LIGHT_FROM = 0.179


def is_colour(value: object) -> bool:
    """Only ``#rrggbb`` in lower case: nothing a style sheet could read as more."""
    return isinstance(value, str) and _HEX.fullmatch(value) is not None


def is_typeface(value: object) -> bool:
    """A plain family name, safe between quotes in a style sheet or an attribute."""
    return isinstance(value, str) and _FONT.fullmatch(value) is not None


def _rgb(colour: str) -> tuple[int, int, int]:
    return int(colour[1:3], 16), int(colour[3:5], 16), int(colour[5:7], 16)


def _hex(channels: Iterable[float]) -> str:
    return "#" + "".join(f"{max(0, min(255, round(value))):02x}" for value in channels)


def _hls(colour: str) -> tuple[float, float, float]:
    red, green, blue = _rgb(colour)
    return colorsys.rgb_to_hls(red / 255, green / 255, blue / 255)


def luminance(colour: str) -> float:
    """WCAG relative luminance of ``#rrggbb``, from 0 for black to 1 for white."""
    return sum(
        weight * (x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4)
        for x, weight in zip(
            (value / 255 for value in _rgb(colour)), (0.2126, 0.7152, 0.0722), strict=True
        )
    )


def is_light(colour: str) -> bool:
    """Does black text read better than white on ``colour``?"""
    return luminance(colour) > _LIGHT_FROM


def contrast(first: str, second: str) -> float:
    """WCAG contrast ratio of two ``#rrggbb`` colours, from 1 to 21."""
    a, b = luminance(first) + 0.05, luminance(second) + 0.05
    return max(a, b) / min(a, b)


def _follow(tone: str, low: tuple[str, str], high: tuple[str, str]) -> str:
    """Move a tone by as much as the two it sits between have moved."""
    (old_low, new_low), (old_high, new_high) = low, high
    start, end = luminance(old_low), luminance(old_high)
    share = 0.5 if start == end else min(1.0, max(0.0, (luminance(tone) - start) / (end - start)))
    return _hex(
        own + (nl - ol) * (1 - share) + (nh - oh) * share
        for own, ol, nl, oh, nh in zip(
            _rgb(tone), _rgb(old_low), _rgb(new_low), _rgb(old_high), _rgb(new_high), strict=True
        )
    )


def _recolour(tone: str, old: str, new: str) -> str:
    """Turn a tone of the accent family by the same hue and strength as the accent."""
    if old == new:
        return tone
    hue, lightness, strength = _hls(tone)
    old_hue, _, old_strength = _hls(old)
    new_hue, _, new_strength = _hls(new)
    if old_strength < 0.05:
        hue, strength = new_hue, new_strength
    else:
        hue = (hue + new_hue - old_hue) % 1.0
        strength = min(1.0, strength * new_strength / old_strength)
    return _hex(value * 255 for value in colorsys.hls_to_rgb(hue, lightness, strength))


def _legible(colour: str, grounds: Sequence[str], ratio: float = 4.5) -> str:
    """Keep the hue of a colour that carries a meaning. Only its lightness adapts."""

    def worst(candidate: str) -> float:
        return min(contrast(candidate, ground) for ground in grounds)

    best, score = colour, worst(colour)
    if score >= ratio:
        return colour
    hue, lightness, strength = _hls(colour)
    for step in range(1, 41):
        for target in (lightness + step * 0.025, lightness - step * 0.025):
            if not 0.0 <= target <= 1.0:
                continue
            candidate = _hex(value * 255 for value in colorsys.hls_to_rgb(hue, target, strength))
            found = worst(candidate)
            if found >= ratio:
                return candidate
            if found > score:
                best, score = candidate, found
    return best


def custom_values(skin: Skin) -> tuple[dict[str, str], tuple[str, str, str]]:
    """The seven colours and three typefaces a user may change, as ``skin`` has them."""
    colours = {name: str(getattr(skin, name)) for name in CUSTOM_COLOURS}
    return colours, (skin.title, skin.text, skin.figures)


def custom_skin(base: str, colours: Mapping[str, str], fonts: Sequence[str]) -> Skin:
    """Complete a palette from the colours and typefaces a user chose.

    The remaining tones start from the built-in skin ``base``, in its light or
    dark variant, and follow the chosen ones. Colours with a meaning keep their
    hue. Left untouched, the result has exactly the colours of that skin.
    """
    c = {name: colours[name] for name in CUSTOM_COLOURS}
    light = is_light(c["panel"])
    ref = SKINS.get((base, light), SKINS[DEFAULT_SKIN, light])
    panel, ink = (ref.panel, c["panel"]), (ref.ink, c["ink"])
    tone = {
        name: _follow(getattr(ref, name), panel, ink)
        for name in ("strip", "base", "line", "rule", "grid")
    }
    paper = _follow(ref.paper, (ref.bg, c["bg"]), panel)
    active = _recolour(ref.active, ref.accent, c["accent"])
    hit = ref.hit
    if contrast(hit, active) < 4.5:
        hit = max(("#ffffff", "#101418", c["ink"], c["bg"]), key=lambda x: contrast(x, active))
    surfaces = (c["panel"], tone["base"], tone["strip"])
    return Skin(
        CUSTOM_SKIN,
        light,
        ref.radius,
        ref.corner,
        bg=c["bg"],
        panel=c["panel"],
        paper=paper,
        strip=tone["strip"],
        menu=c["menu"],
        ink=c["ink"],
        soft=c["soft"],
        line=tone["line"],
        rule=tone["rule"],
        grid=tone["grid"],
        accent=c["accent"],
        active=active,
        hit=hit,
        trim=_recolour(ref.trim, ref.accent, c["accent"]),
        good=_legible(ref.good, surfaces),
        bad=_legible(ref.bad, surfaces),
        warn=_legible(ref.warn, (c["panel"],)),
        blue=_legible(ref.blue, (paper,)),
        lap=_legible(ref.lap, (paper,)),
        base=tone["base"],
        capture=ref.capture,
        fonts=(fonts[0], fonts[1], fonts[2]),
        menu_text=c["menu_ink"],
    )


def dump_custom(base: str, colours: Mapping[str, str], fonts: Sequence[str]) -> dict[str, Any]:
    """What a profile or a shared file keeps of a custom skin."""
    return {
        "format": CUSTOM_FORMAT,
        "version": 1,
        "base": base,
        "colours": {name: colours[name] for name in CUSTOM_COLOURS},
        "fonts": dict(zip(CUSTOM_FONTS, fonts, strict=True)),
    }


def parse_custom(data: object) -> tuple[str, dict[str, str], tuple[str, str, str]]:
    """Check a saved or shared custom skin. Raise ``ValueError`` if it is not one.

    Only ``#rrggbb`` colours and plain typeface names pass. Nothing else of
    the document reaches a style sheet or a page.
    """
    if (
        not isinstance(data, dict)
        or data.get("format") != CUSTOM_FORMAT
        or data.get("version") != 1
    ):
        raise ValueError("not a custom skin")
    base, colours, fonts = data.get("base"), data.get("colours"), data.get("fonts")
    if not isinstance(base, str) or not isinstance(colours, dict) or not isinstance(fonts, dict):
        raise ValueError("incomplete custom skin")
    if (base, False) not in SKINS:
        base = DEFAULT_SKIN  # A design from a later version keeps its colours.
    chosen = {}
    for name in CUSTOM_COLOURS:
        value = colours.get(name)
        if not isinstance(value, str) or not is_colour(value.lower()):
            raise ValueError(f"colour {name}")
        chosen[name] = value.lower()
    faces = []
    for name in CUSTOM_FONTS:
        value = fonts.get(name)
        if not is_typeface(value) and not (value == "" and name == "text"):
            raise ValueError(f"typeface {name}")
        faces.append(str(value).strip())
    return base, chosen, (faces[0], faces[1], faces[2])
