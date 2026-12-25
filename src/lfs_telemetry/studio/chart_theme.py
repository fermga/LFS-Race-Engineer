"""Colour the data plots, independently of the unfiltered circuit map.

Only the charts that opt in call these functions. A skin switch must not
touch the map, the overlay, the current axis limits or the cached samples.
"""

from __future__ import annotations

import html

import pyqtgraph as pg
from PySide6.QtGui import QFont

from . import theme


def style_axis(axis: pg.AxisItem) -> None:
    """Keep the chart's units, explicit ticks, font size and visibility."""
    skin = theme.current_skin()
    # The grid uses the axis pen with its own alpha. Keep enough contrast
    # for the grid to remain visible on paper as well as dark backgrounds.
    axis.setPen(skin.soft)
    axis.setTextPen(skin.ink)
    if axis.style.get("tickFont") is None:
        font = QFont(axis.font())
        if font.weight() < QFont.Weight.DemiBold:
            font.setWeight(QFont.Weight.DemiBold)
        axis.setTickFont(font)
    # Keep major and intermediate grid lines. The finest subdivisions
    # compete with traces in short rows. Some charts use only major ticks.
    if axis.style.get("maxTickLevel", 0) > 1:
        axis.setStyle(maxTickLevel=1)


def style_plot(plot: pg.PlotWidget) -> None:
    """Colour the canvas and the two main axes; extra axes belong to their chart."""
    plot.setBackground(theme.current_skin().paper)
    for position in ("bottom", "left"):
        style_axis(plot.getAxis(position))


def guide_color() -> str:
    """The same gold guide as on a dark chart or its darker shade on paper."""
    return "#865100" if theme.current_skin().light else theme.CURSOR_COLOR


def swatch_html(colour: str, text: str = "") -> str:
    """A legend square in a font with the glyph, followed by the normal label."""
    marker = f'<span style="color: {colour}; font-family: Segoe UI Symbol;">■</span>'
    return marker + "&nbsp;" + html.escape(text)
