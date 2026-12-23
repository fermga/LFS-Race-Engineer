"""Plain-text driver names with the colour spans supplied by LFS."""

from __future__ import annotations

from collections.abc import Mapping
from html import escape
from typing import Any

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen, QTextCharFormat, QTextLayout

from ..theme import OVERLAY_INK

NameRuns = tuple[tuple[int, str], ...]
_COLOURS = tuple(
    QColor(colour)
    for colour in (
        "#101318",
        "#ff666e",
        "#53e884",
        "#ffe357",
        "#5793ff",
        "#ef83ff",
        "#56e4ff",
        "#ffffff",
    )
)
_LIGHT_EDGE = QColor("#dae7fa")


def name_runs(row: Mapping[str, Any]) -> NameRuns:
    """Keep immutable spans only when they describe this exact display name."""
    data = row.get("name_runs")
    if not isinstance(data, (tuple, list)) or not data:
        return ()
    runs = []
    for part in data:
        if not isinstance(part, (tuple, list)) or len(part) != 2:
            return ()
        code, text = part
        if type(code) is not int or not 0 <= code <= 8 or not isinstance(text, str):
            return ()
        if text:
            runs.append((code, text))
    if not any(code != 8 for code, _ in runs) or "".join(t for _, t in runs) != row.get("name"):
        return ()
    return tuple(runs)


def rich_name(row: Mapping[str, Any]) -> str:
    """Escaped driver text for word-wrapped Qt captions on a dark background."""
    runs = name_runs(row)
    if not runs:
        return escape(str(row.get("name") or ""))
    parts = []
    for code, text in runs:
        if code == 8:
            parts.append(escape(text))
            continue
        style = f"color:{_COLOURS[code].name()}"
        if code == 0:
            style += f";background-color:{_LIGHT_EDGE.name()}"
        parts.append(f'<span style="{style}">{escape(text)}</span>')
    return "".join(parts)


def draw_name(
    p: QPainter,
    rect: QRectF,
    text: str,
    runs: NameRuns,
    font: QFont,
    default: QColor,
    *,
    right: bool = False,
    edged: bool = False,
) -> None:
    """Draw the already elided name as one shaped line, never as markup."""
    if not text or rect.isEmpty():
        return
    layout = QTextLayout(text, font)
    spans = []
    edges = []
    start = 0
    # Qt addresses characters in UTF-16 units. Leave the ellipsis in the
    # surrounding text colour when the caller has shortened the name.
    full = "".join(t for _, t in runs)
    limit = len(text.removesuffix("…") if text != full else text)
    for code, part in runs:
        if limit <= 0:
            break
        span = QTextLayout.FormatRange()
        span.start = start
        span.length = len(part[:limit].encode("utf-16-le", "surrogatepass")) // 2
        style = QTextCharFormat()
        style.setForeground(_COLOURS[code] if code < 8 else default)
        span.format = style
        spans.append(span)
        if edged or code in (0, 4):
            edge = QTextLayout.FormatRange()
            edge.start, edge.length = span.start, span.length
            colour = _LIGHT_EDGE if code in (0, 4) else OVERLAY_INK
            style.setTextOutline(QPen(colour, max(1.7, font.pointSizeF() / 8)))
            edge.format = style
            edges.append(edge)
        start += span.length
        limit -= len(part)
    layout.setFormats(spans)
    layout.beginLayout()
    line = layout.createLine()
    line.setNumColumns(len(text.encode("utf-16-le", "surrogatepass")) // 2)
    layout.endLayout()
    x = rect.right() - line.naturalTextWidth() if right else rect.left()
    origin = QPointF(x, rect.center().y() - line.height() / 2)
    p.save()
    p.setClipRect(rect, Qt.ClipOperation.IntersectClip)
    p.setPen(default)
    if edges:
        layout.draw(p, origin, edges)
    layout.draw(p, origin)
    p.restore()
