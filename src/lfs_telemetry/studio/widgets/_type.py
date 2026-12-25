"""The typefaces Studio and the overlay share, local to the process."""

from __future__ import annotations

import logging
from functools import cache

from PySide6.QtGui import QFont, QFontDatabase

from ...app_paths import data_dir
from ...appearance import RACE_CLOCK, RACE_DISPLAY

LOG = logging.getLogger(__name__)
FONT_FAMILY = "Segoe UI"
# The typefaces that come with the application, and their files.
_BUNDLED = {
    "Oxanium": "Oxanium.ttf",
    RACE_DISPLAY: "RaceEngineerDisplay.ttf",
    RACE_CLOCK: "RaceEngineerClock.ttf",
}


def tabular_font(source: QFont, *, minimum: float = 0, weight: QFont.Weight | None = None) -> QFont:
    """Keep digits aligned across timing rows and changing live values."""
    font = QFont(source)
    if weight is not None:
        font.setWeight(weight)
    if 0 < font.pointSizeF() < minimum:
        font.setPointSizeF(minimum)
    # Qt 6.7 exposes Tag, but cannot yet construct one from a feature name.
    if hasattr(QFont.Tag, "fromString"):
        font.setFeature(QFont.Tag.fromString("tnum"), 1)
    return font


@cache
def installed_family(name: str) -> str:
    """The family to ask Qt for. A bundled one is registered first, once Qt has started."""
    file = _BUNDLED.get(name)
    if file is None:
        return name
    handle = QFontDatabase.addApplicationFont(str(data_dir() / "fonts" / file))
    if handle >= 0:
        families = QFontDatabase.applicationFontFamilies(handle)
        if families:
            return families[0]
    LOG.warning("Could not load %s. Using %s.", name, FONT_FAMILY)
    return FONT_FAMILY


def display_family() -> str:
    return installed_family("Oxanium")


def register_typefaces() -> None:
    """Let style sheets and the custom skin editor name every bundled typeface."""
    for name in _BUNDLED:
        installed_family(name)
