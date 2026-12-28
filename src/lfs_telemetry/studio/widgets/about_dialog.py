"""Studio version, simulator connection steps and credits."""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QFont, QIcon, QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ... import __author__
from ...app_paths import data_dir
from ...build_info import get_build_info
from ...lfs_program import LFS_WINDOW_TITLE
from .. import theme
from ..i18n import tr
from ._type import FONT_FAMILY, display_family

_LFS_HOME = "https://www.lfs.net/"


class AboutDialog(QDialog):
    """Keep the simulator link separate from Studio's own name and version."""

    def __init__(self, parent: QWidget | None = None, *, insim_port: int) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("About"))
        self.setFont(QFont(FONT_FAMILY, 10))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 18, 22, 16)
        layout.setSpacing(12)

        # All translations share the title, summary and instructions layout.
        about = tr(
            "LFS Race Engineer {version}\n"
            "Native dockable analyser built on PySide6 + pyqtgraph.\n\n"
            "On Windows, open Configure LFS… to review and apply the changes to cfg.txt "
            "with LFS closed. Manual steps are also available.\n"
            "When starting LFS manually, type /insim {port} in the chat.",
        ).format(version="", port=insim_port)
        title, _, body = about.partition("\n")
        summary, _, instructions = body.partition("\n\n")

        def paragraph(text: str) -> QLabel:
            label = QLabel(text)
            label.setWordWrap(True)
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            return label

        header = QHBoxLayout()
        branding = data_dir() / "branding"
        mark = QPixmap(str(branding / "race-engineer.png"))
        if not mark.isNull():
            ratio = self.devicePixelRatioF()
            mark = mark.scaledToWidth(round(36 * ratio), Qt.TransformationMode.SmoothTransformation)
            mark.setDevicePixelRatio(ratio)
            emblem = QLabel()
            emblem.setPixmap(mark)
            header.addWidget(emblem)
        name = QLabel(title.strip())
        name.setFont(QFont(display_family(), 18, QFont.Weight.Bold))
        header.addWidget(name)
        header.addStretch()
        version = QLabel(get_build_info().describe())
        version.setTextFormat(Qt.TextFormat.PlainText)
        version.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        theme.set_style(version, "color: @accent; font-weight: 600;")
        header.addWidget(version)
        layout.addLayout(header)
        caption = paragraph(summary)
        theme.set_style(caption, "color: @soft;")
        layout.addWidget(caption)

        connection = QFrame()
        connection.setObjectName("connection")
        theme.set_style(
            connection,
            "QFrame#connection {background: @panel; border: 1px solid @line;border-radius: 8px;}",
        )
        row = QHBoxLayout(connection)
        row.setContentsMargins(10, 12, 14, 12)
        row.setSpacing(14)
        logo = QToolButton()
        logo.setAccessibleName(LFS_WINDOW_TITLE)
        logo.setToolTip(_LFS_HOME)
        logo.setCursor(Qt.CursorShape.PointingHandCursor)
        theme.set_style(
            logo,
            "QToolButton {background: transparent; padding: 5px; border: 1px solid transparent;"
            "border-radius: 5px;} QToolButton:hover, QToolButton:focus {border-color: @accent;}",
        )
        icon = QIcon(str(branding / "LFS_logo_plain.png"))
        if icon.isNull():
            logo.setText(LFS_WINDOW_TITLE)
        else:
            logo.setIcon(icon)
            logo.setIconSize(icon.actualSize(QSize(128, 64)))
        logo.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(_LFS_HOME)))
        row.addWidget(logo)
        row.addWidget(paragraph(instructions), 1)
        layout.addWidget(connection)

        credit = tr(
            "{author} (wuu in LFS, naiqun in CESAV) created LFS Race Engineer, inspired "
            "by his experience as a member of the CESAV community and the BRM team."
        ).format(author=__author__)
        layout.addWidget(paragraph(credit))
        layout.addWidget(paragraph(tr("JaumeAC (BRM) · Test driver and software tester")))
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        buttons.button(QDialogButtonBox.StandardButton.Close).setFocus()
        self.resize(600, layout.totalHeightForWidth(600))
