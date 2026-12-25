"""A pilot lamp, as on a control panel: a domed lens in a metal ring, and its flash."""

from __future__ import annotations

import time
from typing import Any

from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QColor, QLinearGradient, QPainter, QPen, QRadialGradient

from ...theme import OVERLAY_INK, OVERLAY_METAL
from ..live_data_source import LiveDataSource
from ._base import _LiveModuleWindow

#: Radius of the ring in the units the lamp is drawn in.
_RING = 28.0
#: And how far the light of a lit lamp reaches, in radii of its ring.
_GLOW_REACH = 1.5
#: How long a lamp that flashes stays lit, and then dark: four times a second.
FLASH_S = 0.125


def _faded(colour: QColor, alpha: int) -> QColor:
    faded = QColor(colour)
    faded.setAlpha(alpha)
    return faded


def paint_glow(p: QPainter, middle: QPointF, radius: float, colour: QColor) -> None:
    """The light around a lit lamp. In a row of lamps it goes before all of them."""
    reach = radius * _GLOW_REACH
    glow = QRadialGradient(middle, reach)
    glow.setStops([(at, _faded(colour, a)) for at, a in ((0.64, 170), (0.82, 56), (1, 0))])
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(glow)
    p.drawEllipse(middle, reach, reach)


def paint_lamp(p: QPainter, middle: QPointF, radius: float, colour: QColor, lit: bool) -> None:
    """A lamp of a *radius*, its ring included. Off, the lens keeps a trace of its colour."""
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

    def __init__(
        self, source: LiveDataSource, *, size: tuple[int, int], title: str, opacity: float = 0.85
    ) -> None:
        super().__init__(source, size=size, title=title, opacity=opacity)
        # When the flash began (``None`` while there is none).
        self._since: float | None = None
        self._clock = time.monotonic  # tests replace it
        # The data come ten times a second, too few to keep the beat. Only
        # a window on screen needs the timer, and only while it flashes: a
        # hidden one looks at the clock when its picture is taken for VR.
        self._beat = QTimer(self)
        self._beat.setTimerType(Qt.TimerType.PreciseTimer)
        self._beat.setInterval(25)
        self._beat.timeout.connect(self._refresh)

    def _flashing(self) -> bool:
        raise NotImplementedError

    def _flash_lit(self) -> bool:
        """The lit half of the beat. It comes first: a warning does not wait."""
        return self._since is not None and not int((self._clock() - self._since) / FLASH_S) % 2

    def _keep_the_beat(self) -> None:
        """Start or end the flash. For new data, and for a setting that decides on it."""
        if not self._flashing():
            self._since = None
            self._beat.stop()
            return
        if self._since is None:
            self._since = self._clock()
        if self.isVisible() and not self._beat.isActive():
            self._beat.start()

    def _ingest(self, snap: dict[str, Any]) -> None:
        self._keep_the_beat()

    def hideEvent(self, event) -> None:
        self._beat.stop()
        super().hideEvent(event)
