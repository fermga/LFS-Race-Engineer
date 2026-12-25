"""Short explanations on demand. Hovering over a plot never opens them."""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QFrame, QLabel, QPushButton, QVBoxLayout

from .. import theme
from ..i18n import tr


class _Explanation(QFrame):
    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.close()
        else:
            super().keyPressEvent(event)


class InfoButton(QPushButton):
    """A keyboard-accessible information button next to a figure or chart."""

    def __init__(
        self,
        title: str,
        explanation: str | Callable[[], str],
        value: Callable[[], str] | None = None,
    ) -> None:
        super().__init__("i")
        self._title = title
        self._explanation = explanation
        self._value = value
        self.setAccessibleName(tr("About {title}").format(title=title))
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        side = max(18, self.fontMetrics().height() + 2)
        self.setFixedSize(side, side)
        theme.set_style(
            self,
            "QPushButton { padding: 0; background: transparent; color: @soft;"
            f" border: 1px solid @line; border-radius: {side // 2}px; font-weight: 700; }}"
            "QPushButton:hover, QPushButton:focus { background: @strip; color: @ink;"
            " border-color: @accent; }",
        )
        self.clicked.connect(self._show_help)

    def _show_help(self) -> None:
        popup = _Explanation(self, Qt.WindowType.Popup)
        popup.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        popup.setAttribute(Qt.WidgetAttribute.WA_NoMouseReplay)
        popup.setObjectName("figureHelp")
        theme.set_style(
            popup,
            "#figureHelp { background: @panel; border: 1px solid @line; }"
            "#figureHelp QLabel { background: transparent; color: @ink; }",
        )
        screen = self.screen().availableGeometry()
        popup.setFixedWidth(
            min(screen.width(), max(360, self.fontMetrics().averageCharWidth() * 62))
        )
        layout = QVBoxLayout(popup)
        layout.setContentsMargins(15, 12, 15, 14)
        layout.setSpacing(8)
        body = self._explanation() if callable(self._explanation) else self._explanation
        texts = [self._title, self._value() if self._value else "", body]
        for index, text in enumerate(texts):
            if not text:
                continue
            label = QLabel(popup)
            label.setWordWrap(True)
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setText(text)
            if index < 2:
                theme.set_style(label, "color: @accent; font-weight: 600;")
            layout.addWidget(label)
        popup.adjustSize()
        anchor = self.mapToGlobal(QPoint(0, 0))
        x = min(anchor.x(), screen.right() - popup.width() + 1)
        y = anchor.y() + self.height() + 5
        if y + popup.height() > screen.bottom():
            y = anchor.y() - popup.height() - 5
        popup.move(max(screen.left(), x), max(screen.top(), y))
        popup.show()
