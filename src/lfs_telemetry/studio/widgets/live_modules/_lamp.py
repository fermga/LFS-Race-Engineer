"""A pilot lamp, as on a control panel: a domed lens in a metal ring, and its flash."""

from __future__ import annotations

from collections.abc import Iterable

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPen, QRadialGradient

from ....signs import FLASH_S
from ...theme import OVERLAY_INK, OVERLAY_LINE, OVERLAY_METAL
from ._base import _LiveModuleWindow
from ._stamp import stamp

#: Radius of the ring in the units the lamp is drawn in.
_RING = 28.0
#: And how far the light of a lit lamp reaches, in radii of its ring.
_GLOW_REACH = 1.5
#: The radius of the lamps of a row, in pixels of the design.
_ROW_LAMP = 6.2


def _faded(colour: QColor, alpha: int) -> QColor:
    faded = QColor(colour)
    faded.setAlpha(alpha)
    return faded


def _around(reach: float) -> QRectF:
    return QRectF(-reach, -reach, 2.0 * reach, 2.0 * reach)


def paint_glow(p: QPainter, middle: QPointF, radius: float, colour: QColor) -> None:
    """The light around a lit lamp. In a row of lamps it goes before all of them."""
    reach = radius * _GLOW_REACH

    def paint(p: QPainter) -> None:
        glow = QRadialGradient(QPointF(), reach)
        glow.setStops([(at, _faded(colour, a)) for at, a in ((0.64, 170), (0.82, 56), (1, 0))])
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(glow)
        p.drawEllipse(QPointF(), reach, reach)

    stamp(p, middle, ("glow", radius, colour.rgba()), lambda: _around(reach), paint)


def paint_row(
    p: QPainter, strip: QRectF, unit: float, lamps: Iterable[tuple[float, QColor, float]]
) -> None:
    """Small lamps in a dark strip, as on the wheel of a single-seater.

    Each is where it is along the strip, its colour and its light, from 0 to 1.
    """
    corner, room = strip.topLeft(), QRectF(QPointF(), strip.size())
    row = [(QPointF(x, strip.center().y()), colour, light) for x, colour, light in lamps]
    radius, whole = _ROW_LAMP * unit, p.opacity()

    def ground(p: QPainter) -> None:
        p.setPen(QPen(OVERLAY_LINE, max(1.0, unit)))
        p.setBrush(OVERLAY_INK)
        p.drawRoundedRect(room, room.height() / 2.0, room.height() / 2.0)

    def unlit(p: QPainter) -> None:
        for at, colour, _light in row:
            _lamp(p, at - corner, radius, colour, False)

    def bounds() -> QRectF:
        return room.adjusted(-unit, -unit, unit, unit)

    size = (unit, room.width(), room.height())
    stamp(p, corner, ("strip", *size), bounds, ground)
    for at, colour, light in row:
        if light:
            p.setOpacity(whole * light)
            paint_glow(p, at, radius, colour)
    p.setOpacity(whole)
    key = ("lamps", *size, *((at.x() - corner.x(), colour.rgba()) for at, colour, _ in row))
    stamp(p, corner, key, bounds, unlit)
    for at, colour, light in row:
        if light:
            p.setOpacity(whole * light)
            paint_lamp(p, at, radius, colour, True)
    p.setOpacity(whole)


def paint_lamp(p: QPainter, middle: QPointF, radius: float, colour: QColor, lit: bool) -> None:
    """A lamp of a *radius*, its ring included. Off, the lens keeps a trace of its colour."""
    stamp(
        p,
        middle,
        ("lamp", radius, colour.rgba(), lit),
        lambda: _around(radius * 1.1),
        lambda p: _lamp(p, QPointF(), radius, colour, lit),
    )


def _lamp(p: QPainter, middle: QPointF, radius: float, colour: QColor, lit: bool) -> None:
    p.save()
    p.translate(middle)
    p.scale(radius / _RING, radius / _RING)
    centre = QPointF()
    ring = QLinearGradient(-18, -22, 18, 22)
    ring.setStops([(at, OVERLAY_METAL.darker(f)) for at, f in ((0, 100), (0.5, 205), (1, 480))])
    p.setPen(QPen(OVERLAY_INK, 1.5))
    p.setBrush(ring)
    p.drawEllipse(centre, _RING, _RING)
    lens = QRadialGradient(centre, 23, QPointF(0, -7))
    if lit:
        # Most of the lens keeps the exact warning colour.
        lens.setStops(
            [(0, colour.lighter(150)), (0.4, colour), (0.8, colour), (1, colour.darker(130))]
        )
    else:
        lens.setStops([(0, colour.darker(260)), (1, colour.darker(560))])
    p.setBrush(lens)
    p.drawEllipse(centre, 23, 23)
    shine = QLinearGradient(0, -19, 0, -4)
    shine.setStops([(0, _faded(OVERLAY_METAL, 190 if lit else 80)), (1, _faded(OVERLAY_METAL, 0))])
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(shine)
    p.drawEllipse(QPointF(0, -11.5), 13, 7.5)
    p.restore()


class _FlashingWindow(_LiveModuleWindow):
    """A window with lamps that flash while :meth:`_flashing` says so."""

    # When the flash began (``None`` while there is none).
    _since: float | None = None

    def _flashing(self) -> bool:
        raise NotImplementedError

    def _moving(self) -> bool:
        return self._flashing()

    def _flash_lit(self) -> bool:
        """Is it the lit half of the flash? It comes first: a warning does not wait."""
        if not self._flashing():
            self._since = None
            return False
        now = self._source.moment
        if self._since is None:
            self._since = now
        return not int((now - self._since) / FLASH_S) % 2
