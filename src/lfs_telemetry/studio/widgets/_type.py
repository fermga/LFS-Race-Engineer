"""The studio and the overlay share one process-local display font."""

from __future__ import annotations

import logging
from functools import cache

from PySide6.QtGui import QFontDatabase

from ...app_paths import data_dir

LOG = logging.getLogger(__name__)
FONT_FAMILY = "Segoe UI"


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
