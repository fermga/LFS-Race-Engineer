"""The zoom of a layer, changed on the layer itself.

A magnifier in its corner switches the other controls on, so that a stray
click or turn of the wheel over the game changes nothing until it is pressed.
"""

from __future__ import annotations

from functools import partial

from PySide6.QtCore import QEvent, QPointF, QRectF, QSizeF, Qt
from PySide6.QtGui import QColor, QHelpEvent, QMouseEvent, QPainter, QPen, QWheelEvent
from PySide6.QtWidgets import QToolTip

from ...i18n import tr
from ...theme import OVERLAY_BORDER, OVERLAY_CARD, OVERLAY_DRIVER, OVERLAY_INK, OVERLAY_TEXT
from ..live_data_source import LiveDataSource
from ._base import DEFAULT_OPACITY, _LiveModuleWindow
from ._stamp import stamp

#: One wheel notch or button press, as on the Analysis map.
ZOOM_STEP = 1.25


class _ZoomWindow(_LiveModuleWindow):
    """A layer that shows more or less of the road, as the user chooses on it."""

    #: Its controls. The first one switches the rest on.
    CONTROLS: tuple[str, ...] = ("adjust", "out", "in", "fit")

    def __init__(
        self,
        source: LiveDataSource,
        *,
        size: tuple[int, int],
        title: str,
        opacity: float = DEFAULT_OPACITY,
    ) -> None:
        # The zoom answers the mouse only while the user has switched it on.
        self._adjusting = False
        self._pressed_control = ""
        super().__init__(source, size=size, title=title, opacity=opacity)

    # ----- What each layer says about its view ------------------------------

    def _has_zoom(self) -> bool:
        """Is there a road on show, to bring closer?"""
        raise NotImplementedError

    def zoom(self, steps: float) -> None:
        """Bring the road closer by *steps* notches, or back when negative."""
        raise NotImplementedError

    def _reset_zoom(self) -> None:
        """Back to the view the layer has until the user changes it."""
        raise NotImplementedError

    def _can_zoom(self, name: str) -> bool:
        """Is there anything left for a zoom control to do?"""
        raise NotImplementedError

    def _zoom_area(self) -> QRectF:
        """Where a double click brings the first view back."""
        return QRectF(self.rect())

    def _control_place(self, index: int, side: float) -> QPointF:
        """The top left corner of a control: a row from the lower left corner."""
        step = side + max(3.0, self._px(3.0))
        return QPointF(self._px(8.0) + index * step, self.height() - self._px(9.0) - side)

    # ----- Controls on the layer --------------------------------------------

    def set_adjusting(self, on: bool) -> None:
        """Let the wheel and the buttons of the layer change the zoom, or not."""
        on = bool(on) and not self._locked and not self._example
        if on != self._adjusting:
            self._adjusting = on
            self.update()

    def _controls(self) -> dict[str, QRectF]:
        """The buttons on show, each with its place on the layer.

        Only the magnifier is there until it is pressed. The others then stay
        in view, to show that the zoom still answers. A locked layer has none:
        it does not see the mouse.
        """
        if self._locked or self._example or self._exporting or not self._has_zoom():
            return {}
        side = max(17.0, self._px(18.0))
        names = self.CONTROLS if self._adjusting else self.CONTROLS[:1]
        return {
            name: QRectF(self._control_place(index, side), QSizeF(side, side))
            for index, name in enumerate(names)
        }

    def _control_at(self, pos: QPointF) -> str:
        for name, box in self._controls().items():
            if box.contains(pos):
                return name
        return ""

    def _control_tip(self, name: str) -> str:
        return {
            "adjust": tr("Change the map zoom"),
            "out": tr("Zoom out"),
            "in": tr("Zoom in"),
            "fit": tr("Full map"),
        }[name]

    def _activate(self, name: str) -> None:
        if name == "adjust":
            self.set_adjusting(not self._adjusting)
        elif name == "fit":
            self._reset_zoom()
        elif self._can_zoom(name):
            self.zoom(1 if name == "in" else -1)

    def set_locked(self, locked: bool) -> None:
        if locked:
            self._adjusting = False
            self._pressed_control = ""
        super().set_locked(locked)

    def hideEvent(self, event) -> None:
        if not self._reflagging:
            # Never left switched on where it cannot be seen.
            self._adjusting = False
        super().hideEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._pressed_control = self._control_at(event.position())
            if self._pressed_control:
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._pressed_control:
            event.accept()  # a press on a button never drags the layer
        elif (
            self._drag_offset is None and not self._resizing and self._control_at(event.position())
        ):
            self.setCursor(Qt.CursorShape.PointingHandCursor)
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        name, self._pressed_control = self._pressed_control, ""
        if not name:
            super().mouseReleaseEvent(event)
            return
        if self._control_at(event.position()) == name:
            self._activate(name)
        event.accept()

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        pos = event.position()
        if (
            event.button() == Qt.MouseButton.LeftButton
            and self._adjusting
            and not self._control_at(pos)
            and self._zoom_area().contains(pos)
        ):
            # As on the Analysis and Observer maps.
            self._reset_zoom()
            event.accept()
            return
        # Qt hands it on as a press: the second click of a quick pair on a
        # button counts like the first, and elsewhere it can start a drag.
        super().mouseDoubleClickEvent(event)

    def wheelEvent(self, event: QWheelEvent) -> None:
        delta = event.angleDelta().y() or event.pixelDelta().y()
        if not self._adjusting or self._locked or not delta:
            event.ignore()
            return
        self.zoom(delta / 120.0)
        event.accept()

    def event(self, event: QEvent) -> bool:
        if event.type() == QEvent.Type.ToolTip and isinstance(event, QHelpEvent):
            name = self._control_at(QPointF(event.pos()))
            if name:
                QToolTip.showText(event.globalPos(), self._control_tip(name), self)
            else:
                QToolTip.hideText()
                event.ignore()
            return True
        return super().event(event)

    def _paint_controls(self, p: QPainter) -> None:
        unit = max(1.0, self._unit())
        for name, box in self._controls().items():
            armed = name == "adjust" and self._adjusting
            usable = name == "adjust" or self._can_zoom(name)
            room = QRectF(QPointF(), box.size())
            stamp(
                p,
                box.topLeft(),
                ("control", name, unit, box.width(), armed, usable),
                partial(room.adjusted, -1.0, -1.0, 1.0, 1.0),
                partial(
                    _paint_control,
                    name=name,
                    box=room,
                    unit=unit,
                    armed=armed,
                    usable=usable,
                ),
            )


def _paint_control(
    p: QPainter, *, name: str, box: QRectF, unit: float, armed: bool, usable: bool
) -> None:
    back = QColor(OVERLAY_DRIVER if armed else OVERLAY_CARD)
    back.setAlpha(245)
    p.setPen(QPen(OVERLAY_BORDER, 1))
    p.setBrush(back)
    p.drawRoundedRect(box, 4 * unit, 4 * unit)
    ink = QColor(OVERLAY_INK if armed else OVERLAY_TEXT)
    if not usable:
        ink.setAlphaF(0.32)
    pen = QPen(ink, max(1.6, 1.7 * unit))
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    centre, reach = box.center(), box.width() * 0.26
    if name == "adjust":
        # A magnifier: the glass up and to the left, the handle down to the right.
        glass = QPointF(centre.x() - reach * 0.3, centre.y() - reach * 0.3)
        p.drawEllipse(glass, reach * 0.85, reach * 0.85)
        grip = QPointF(reach * 0.62, reach * 0.62)
        p.drawLine(glass + grip, glass + grip * 2.15)
    elif name == "fit":
        # The four corners of a frame around everything.
        for dx, dy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            corner = QPointF(centre.x() + dx * reach, centre.y() + dy * reach)
            p.drawLine(corner, QPointF(corner.x() - dx * reach * 0.7, corner.y()))
            p.drawLine(corner, QPointF(corner.x(), corner.y() - dy * reach * 0.7))
    else:
        p.drawLine(QPointF(centre.x() - reach, centre.y()), QPointF(centre.x() + reach, centre.y()))
        if name == "in":
            p.drawLine(
                QPointF(centre.x(), centre.y() - reach), QPointF(centre.x(), centre.y() + reach)
            )
