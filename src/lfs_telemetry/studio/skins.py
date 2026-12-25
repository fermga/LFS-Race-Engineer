"""Built-in Studio themes. No Qt objects, user code or external style files."""

from __future__ import annotations

from ..appearance import CLASSIC, DEFAULT_SKIN, SKINS, Skin
from .i18n import tr_noop

__all__ = ["CLASSIC", "DEFAULT_SKIN", "SKINS", "SKIN_NAMES", "Skin", "skin_colors"]

# Keys are stable across languages. Menu labels may change independently.
SKIN_NAMES = {
    DEFAULT_SKIN: "LFS Race Engineer",
    "aurora": tr_noop("Aurora"),
    "nineties": tr_noop("90s"),
    "single": tr_noop("Single-seater"),
    "rally": tr_noop("Rally"),
    "emerald": tr_noop("Emerald"),
    "neon": tr_noop("Neon"),
    "graphite": tr_noop("Graphite"),
    "carbon": tr_noop("Carbon"),
    "blueprint": tr_noop("Blueprint"),
    "voltage": tr_noop("Voltage"),
    "cesav": "CESAV",
    "lfs": "LFS",
}


def skin_colors(key: str, light: bool) -> tuple[str, str]:
    """Two representative colours for a menu sample."""
    skin = SKINS[key, light]
    return {
        "engineer": ("#51b8ff", "#dcf4ff"),
        "aurora": (skin.trim, "#6046b6" if light else "#ac9aff"),
        "cesav": ("#ed182c", "#ffb719"),
        "rally": ("#245cce", skin.trim),
        "emerald": ("#2c916f", "#d8b877"),
        "neon": ("#ad7eff", "#ff80d4"),
        "graphite": (skin.trim, "#838994"),
        "blueprint": ("#215994", "#83e2ff"),
        "lfs": ("#26b8eb", "#f3c51b"),
    }.get(key, (skin.trim, "#50565f"))
