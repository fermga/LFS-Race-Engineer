"""Manual telemetry connection steps using the capture's current ports."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QFontDatabase, QGuiApplication
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...lfs_config import manual_instructions
from ...telemetry.constants import INSIM_DEFAULT_PORT
from ..i18n import tr


class LfsConfigDialog(QDialog):
    """Show copyable settings for LFS on this computer without opening any game files."""

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        outsim_port: int | None = None,
        outgauge_port: int | None = None,
        insim_port: int = INSIM_DEFAULT_PORT,
    ) -> None:
        super().__init__(parent)
        overrides: dict[str, str] = {}
        if outsim_port is not None:
            overrides["OutSim Port"] = str(int(outsim_port))
        if outgauge_port is not None:
            overrides["OutGauge Port"] = str(int(outgauge_port))

        self.setWindowTitle(tr("Configure LFS for telemetry"))
        self.setModal(True)
        self.resize(640, 570)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.setSpacing(10)

        def instruction(text: str) -> None:
            label = QLabel(text, self)
            label.setWordWrap(True)
            layout.addWidget(label)

        instruction(
            tr(
                "Spectator timing only needs InSim. On Windows, Observer → Launch LFS "
                "for spectating enables it automatically."
            )
        )
        instruction(tr("<b>1. Set up telemetry on this PC</b>"))
        instruction(
            tr(
                "Close LFS and back up <code>cfg.txt</code>. Replace the <b>OutSim</b> and "
                "<b>OutGauge</b> lines with the block below. Avoid duplicate entries. "
                "The ports match your capture settings."
            )
        )
        snippet = manual_instructions(overrides)
        fixed = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        block = QPlainTextEdit(self)
        block.setObjectName("cfgSnippet")
        block.setReadOnly(True)
        block.setFont(fixed)
        block.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        block.setPlainText(snippet)
        layout.addWidget(block, 1)
        layout.addWidget(self._copy_button("copyCfg", tr("Copy cfg.txt lines"), snippet))
        instruction(tr("<b>2. Enable InSim when starting LFS manually</b>"))
        instruction(tr("In LFS, press T, enter this command in the chat and press Enter."))
        command = f"/insim {int(insim_port)}"
        command_label = QLabel(command, self)
        command_label.setObjectName("insimCommand")
        command_label.setFont(fixed)
        command_label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
            | Qt.TextInteractionFlag.TextSelectableByKeyboard
        )
        row = QHBoxLayout()
        row.addWidget(command_label)
        row.addWidget(self._copy_button("copyInSim", tr("Copy InSim command"), command))
        layout.addLayout(row)

        instruction(tr("<b>3. Check the overlay</b>"))
        instruction(
            tr(
                "Select Overlay only in Capture settings, start capture and enable Gear and "
                "Speed under Overlay → Car. Drive from the driver's view."
            )
        )
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
        buttons.rejected.connect(self.reject)
        self._feedback = QLabel(self)
        self._feedback.setWordWrap(True)
        footer = QHBoxLayout()
        footer.addWidget(self._feedback, 1)
        footer.addWidget(buttons)
        layout.addLayout(footer)

    def _copy_button(self, name: str, title: str, text: str) -> QPushButton:
        button = QPushButton(title, self)
        button.setObjectName(name)
        button.setAutoDefault(False)

        def copy_text() -> None:
            clipboard = QGuiApplication.clipboard()
            if clipboard is None:
                self._feedback.setText(
                    tr("Clipboard unavailable. Select and copy the text manually.")
                )
                return
            clipboard.setText(text)
            self._feedback.setText(tr("Copied to clipboard."))

        button.clicked.connect(copy_text)
        return button
