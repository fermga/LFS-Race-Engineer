"""The studio and the overlay share one process-local display font."""

from __future__ import annotations

import logging
from functools import cache

from PySide6.QtGui import QFont, QFontDatabase

from ...app_paths import data_dir

LOG = logging.getLogger(__name__)
FONT_FAMILY = "Segoe UI"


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
def display_family() -> str:
    """Register the bundled display face only after Qt has started."""
    handle = QFontDatabase.addApplicationFont(str(data_dir() / "fonts" / "Oxanium.ttf"))
    if handle >= 0:
        families = QFontDatabase.applicationFontFamilies(handle)
        if families:
            return families[0]
    LOG.warning("Could not load Oxanium. Using %s.", FONT_FAMILY)
    return FONT_FAMILY
