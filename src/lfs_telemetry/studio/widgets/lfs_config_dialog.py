"""Connection guide for drivers and spectators. Explicit, local setup only."""

from __future__ import annotations

import sys
from collections.abc import Callable

from PySide6.QtCore import Qt, QTimer, Signal, Slot
from PySide6.QtGui import QColor, QFont, QFontDatabase, QGuiApplication, QTextCursor
from PySide6.QtWidgets import (
    QButtonGroup,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QScrollArea,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from ...lfs_config import differing_settings, manual_instructions
from ...lfs_program import LFS_WINDOW_TITLE
from ...telemetry.constants import INSIM_DEFAULT_PORT, OUTGAUGE_DEFAULT_PORT, OUTSIM_DEFAULT_PORT
from .. import theme
from ..i18n import tr
from ..lfs_link import (
    INSIM_CLOSED,
    NOT_RUNNING,
    OFF,
    SEARCHING,
    UNREACHABLE,
    LinkState,
    is_local_host,
)
from ._automatic_setup import AutomaticSetup, guide_button
from .capture_bar import ElidedLabel, link_text
from .capture_settings_dialog import CaptureSettings


def _label(text: str = "", *, rich: bool = False) -> QLabel:
    label = QLabel()
    label.setTextFormat(Qt.TextFormat.RichText if rich else Qt.TextFormat.PlainText)
    label.setText(text)
    label.setWordWrap(True)
    return label


def _panel() -> tuple[QFrame, QVBoxLayout]:
    panel = QFrame()
    panel.setObjectName("connectionStep")
    theme.set_style(
        panel,
        "QFrame#connectionStep {background:@panel; border:1px solid @line; border-radius:7px;}",
    )
    layout = QVBoxLayout(panel)
    layout.setContentsMargins(14, 11, 14, 11)
    layout.setSpacing(7)
    return panel, layout


def _title(text: str) -> QLabel:
    label = _label(text)
    label.setObjectName("sectionHeading")
    return label


class LfsConfigDialog(QDialog):
    """Explain the current target without opening another network connection."""

    settings_requested = Signal()

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        capturing: Callable[[], bool] = lambda: False,
        outsim_port: int = OUTSIM_DEFAULT_PORT,
        outgauge_port: int = OUTGAUGE_DEFAULT_PORT,
        insim_port: int = INSIM_DEFAULT_PORT,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Configure LFS…").rstrip("…"))
        self.setModal(True)
        self._state = LinkState(port=insim_port)
        self._settings = CaptureSettings(
            outsim_port=outsim_port, outgauge_port=outgauge_port, insim_port=insim_port
        )
        self._overrides: dict[str, str] = {}
        outer = QVBoxLayout(self)
        outer.setContentsMargins(16, 14, 16, 12)
        outer.setSpacing(10)
        modes = QButtonGroup(self)
        header = QHBoxLayout()
        self._busy = False
        self._setup = AutomaticSetup(capturing)
        self._spectator = guide_button("spectatorGuide", tr("Spectator"))
        driver = guide_button("driverGuide", tr("Driver / Engineer"))
        for mode in (driver, self._spectator):
            modes.addButton(mode)
            mode.setCheckable(True)
            header.addWidget(mode)
        driver.setChecked(True)
        header.addStretch()
        settings = guide_button("captureSettings", tr("Capture settings…"))
        settings.setToolTip(
            tr("File name, InSim address and the OutSim and OutGauge ports of the capture.")
        )
        settings.clicked.connect(self.settings_requested)
        header.addWidget(settings)
        outer.addLayout(header)

        self._address = ElidedLabel()
        self._address.setObjectName("sectionHeading")
        self._address.setMaximumWidth(300)
        self._status = _label()
        self._status.setObjectName("connectionStatus")
        status = QHBoxLayout()
        status.setSpacing(14)
        status.addWidget(self._address)
        status.addWidget(self._status, 1)
        outer.addLayout(status)

        self._scroll = QScrollArea()
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setWidgetResizable(True)
        content = QWidget()
        content.setObjectName("connectionBody")
        theme.set_style(content, "QWidget#connectionBody {background:@bg;}")
        body = self._body = QVBoxLayout(content)
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(9)
        self._scroll.setWidget(content)
        outer.addWidget(self._scroll, 1)
        self._launcher_tip = _label(
            tr(
                "Spectator timing only needs InSim. On Windows, Observer → Launch LFS "
                "for spectating enables it automatically."
            )
        )
        body.addWidget(self._launcher_tip)
        self._telemetry = self._telemetry_panel()
        body.addWidget(self._telemetry)
        self._manual_start = self._insim_panel()
        body.addWidget(self._manual_start)
        check, check_layout = _panel()
        self._check_title = _title("")
        self._check_hint = _label()
        check_layout.addWidget(self._check_title)
        check_layout.addWidget(self._check_hint)
        body.addWidget(check)
        body.addStretch()

        self._feedback = _label()
        self._feedback.setObjectName("connectionFeedback")
        close = guide_button("closeGuide", tr("Close"))
        close.clicked.connect(self.reject)
        footer = QHBoxLayout()
        footer.addWidget(self._feedback, 1)
        footer.addWidget(close)
        outer.addLayout(footer)
        self._locked_controls = (
            driver,
            self._spectator,
            self._method,
            settings,
            close,
            self._setup,
        )
        self._setup.busy_changed.connect(self._lock)
        self._setup.changed.connect(self._setup_changed)
        self._spectator.toggled.connect(self._show_guide)
        self._manual_toggle.toggled.connect(self._show_guide)
        self.resize(min(790, self.screen().availableGeometry().width() - 40), 540)
        self.update_settings(self._settings)
        # Account for the final font metrics after Qt has polished the controls.
        QTimer.singleShot(0, self, self._fit_guide)

    def _telemetry_panel(self) -> QFrame:
        panel, layout = _panel()
        row = QHBoxLayout()
        row.setSpacing(18)
        choice = QVBoxLayout()
        choice.setSpacing(8)
        self._step_title = _title("")
        choice.addWidget(self._step_title)
        self._method = QWidget()
        methods = QHBoxLayout(self._method)
        methods.setContentsMargins(0, 0, 0, 0)
        group = QButtonGroup(self)
        self._auto_toggle = guide_button("automaticSetup", tr("Automatic"))
        self._manual_toggle = guide_button("manualSetup", tr("Manual"))
        for button in (self._auto_toggle, self._manual_toggle):
            group.addButton(button)
            button.setCheckable(True)
            methods.addWidget(button)
        methods.addStretch()
        self._auto_toggle.setChecked(True)
        choice.addWidget(self._method)
        choice.addWidget(self._setup, 1)
        self._manual = QWidget()
        instructions = QVBoxLayout(self._manual)
        instructions.setContentsMargins(0, 0, 0, 0)
        instructions.setSpacing(8)
        instructions.addWidget(
            _label(
                tr(
                    "Close LFS and back up <code>cfg.txt</code> in its folder. Replace only "
                    "the <b>OutSim</b> and <b>OutGauge</b> lines with this block, without "
                    "duplicates. Save the file."
                ),
                rich=True,
            )
        )
        self._remote_hint = _label(
            tr(
                "If LFS runs on another PC, replace both IP addresses with this PC’s network address."
            )
        )
        theme.set_style(self._remote_hint, "color:@warn;")
        instructions.addWidget(self._remote_hint)
        self._copy_cfg = guide_button("copyCfg", tr("Copy cfg.txt lines"))
        instructions.addWidget(self._copy_cfg, 0, Qt.AlignmentFlag.AlignLeft)
        instructions.addStretch()
        self._compare = guide_button("checkCfg", tr("Check copied lines"))
        self._compare.clicked.connect(self._check_lines)
        self._compare_hint = _label(
            tr(
                "Copy only the OutSim and OutGauge lines from your file, then click here "
                "to compare them with Studio."
            )
        )
        theme.set_style(self._compare_hint, "color:@soft;")
        instructions.addWidget(self._compare_hint)
        instructions.addWidget(self._compare, 0, Qt.AlignmentFlag.AlignLeft)
        choice.addWidget(self._manual, 1)
        row.addLayout(choice, 3)

        fixed = QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont)
        self._block = QPlainTextEdit()
        self._copy_cfg.clicked.connect(lambda: self._copy(self._block.toPlainText()))
        self._block.setObjectName("cfgSnippet")
        self._block.setReadOnly(True)
        self._block.setTabChangesFocus(True)
        self._block.setFont(fixed)
        self._block.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self._block.setAccessibleName("cfg.txt · OutSim / OutGauge")
        theme.set_style(
            self._block,
            "QPlainTextEdit { background:@base; color:@ink; border:1px solid @line;"
            "border-radius:5px; padding:5px; }",
        )
        metrics = self._block.fontMetrics()
        lines = manual_instructions().splitlines()
        self._block.setMinimumWidth(max(map(metrics.horizontalAdvance, lines)) + 42)
        self._block.setMinimumHeight(metrics.height() * len(lines) + 24)
        row.addWidget(self._block, 2)
        self._display_options = self._setup.display_options()
        row.addWidget(self._display_options, 2)
        layout.addLayout(row)
        self._conflict = _label(tr("Choose different UDP ports for OutSim and OutGauge."))
        theme.set_style(self._conflict, "font-weight:600; color:@bad;")
        layout.addWidget(self._conflict)
        return panel

    def _insim_panel(self) -> QFrame:
        panel, layout = _panel()
        self._insim_title = _title("")
        layout.addWidget(self._insim_title)
        layout.addWidget(
            _label(tr("In LFS, press T, enter this command in the chat and press Enter."))
        )
        self._command = QLabel()
        self._command.setObjectName("insimCommand")
        self._command.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
        self._command.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
            | Qt.TextInteractionFlag.TextSelectableByKeyboard
        )
        theme.set_style(
            self._command,
            "color:@ink; background:@base; font-size:11pt; font-weight:600;"
            "padding:6px 10px; border:1px solid @line; border-radius:5px;",
        )
        copy = guide_button("copyInSim", tr("Copy InSim command"))
        copy.clicked.connect(lambda: self._copy(self._command.text()))
        row = QHBoxLayout()
        row.addWidget(self._command, 1)
        row.addWidget(copy)
        layout.addLayout(row)
        return panel

    @Slot(object)
    def update_settings(self, settings: CaptureSettings) -> None:
        """Refresh both copy actions even when Settings is opened from this dialog."""
        changed = settings.ports() != self._settings.ports()
        self._settings = settings
        self._overrides = {
            "OutSim Port": str(settings.outsim_port),
            "OutGauge Port": str(settings.outgauge_port),
        }
        self._block.setPlainText(manual_instructions(self._overrides))
        command = f"/insim {settings.insim_port}"
        self._command.setText(command)
        conflict = settings.outsim_port == settings.outgauge_port
        self._copy_cfg.setEnabled(not conflict)
        self._compare.setEnabled(not conflict)
        self._conflict.setVisible(conflict)
        # The template targets this PC. We can't validate a second PC's
        # destination address using the InSim server address.
        local = is_local_host(settings.insim_host)
        self._remote_hint.setVisible(not local)
        self._compare_hint.setVisible(local)
        self._compare.setVisible(local)
        self._method.setVisible(local and sys.platform == "win32")
        self._setup.setEnabled(not conflict)
        self._setup.update_target(settings)
        self._show_guide()
        if changed:
            self._feedback.setText(tr("These ports apply to the next capture."))

    def _show_guide(self) -> None:
        spectator = self._spectator.isChecked()
        self._feedback.clear()
        auto = self._auto_toggle.isChecked() and not self._method.isHidden()
        self._manual.setVisible(not auto)
        self._setup.setVisible(auto)
        self._telemetry.setVisible(not spectator)
        self._launcher_tip.setVisible(
            spectator and sys.platform == "win32" and is_local_host(self._settings.insim_host)
        )
        self._insim_title.setText(
            ("1   " if spectator else "2   ") + tr("Each manual start") + "  ·  InSim"
        )
        if spectator:
            self._check_title.setText("2   " + tr("Observer") + " → " + tr("Enable observer page"))
            self._check_hint.setText(
                tr(
                    "For spectator timing, open Observer and select Spectator. No capture is needed."
                )
            )
        else:
            self._check_hint.setText(
                tr(
                    "With capture running, drive in cockpit view. Check wheel data (OutSim), "
                    "gear and fuel (OutGauge)."
                )
            )
        self._scroll.verticalScrollBar().setValue(0)
        self.set_link_state(self._state)
        self._setup_changed()

    def _lock(self, busy: bool) -> None:
        self._busy = busy
        for widget in self._locked_controls:
            widget.setEnabled(not busy)

    def reject(self) -> None:
        if not self._busy:
            super().reject()

    def _setup_changed(self) -> None:
        auto = not self._setup.isHidden()
        ready = auto and self._setup.ready
        self._step_title.setText(
            "1   " + (LFS_WINDOW_TITLE if ready else tr("Once per installation"))
        )
        self._block.setVisible(not ready)
        self._display_options.setVisible(ready)
        self._highlight(self._setup.changes if auto else ())
        self._sync_steps()
        self._fit_guide()

    def _sync_steps(self) -> None:
        # A driver starting from Studio doesn't need to repeat the chat command.
        spectator = self._spectator.isChecked()
        manual = self._setup.isHidden() or self._state.status in (INSIM_CLOSED, UNREACHABLE)
        visible = spectator or manual
        if self._manual_start.isHidden() == visible:
            self._manual_start.setVisible(visible)
            self._fit_guide()
        if not spectator:
            self._check_title.setText(("3   " if manual else "2   ") + tr("Check the connection"))

    def _fit_guide(self) -> None:
        # Fit the shorter spectator guide too. Only the steps scroll on a
        # small screen, keeping the status and the copy result in sight.
        if not self.isMaximized():
            height = self._body.totalHeightForWidth(self.width() - 32)
            self.resize(
                self.width(), min(self.screen().availableGeometry().height() - 80, height + 138)
            )

    @Slot(object)
    def set_link_state(self, state: LinkState) -> None:
        """InSim is observable without capture. Never infer UDP health from it."""
        self._state = state
        host, port = self._settings.insim_host, self._settings.insim_port
        self._address.setText(f"InSim  ·  {host}:{port}")
        if (state.host, state.port) != (host, port):
            state = LinkState(host=host, port=port)
        if state.connected:
            detail = (
                " · ".join(filter(None, (state.track, state.car)))
                if self._spectator.isChecked()
                else link_text(state)
            )
            message = " · ".join(filter(None, (tr("Connected"), detail)))
            color = "@good"
        else:
            message = link_text(state) or tr("LFS InSim status: idle")
            color = "@soft" if state.status in (OFF, SEARCHING, NOT_RUNNING) else "@warn"
        theme.set_style(self._status, f"color:{color};font-weight:600;")
        self._status.setText(message)
        self._sync_steps()

    def _copy(self, text: str) -> None:
        clipboard = QGuiApplication.clipboard()
        if clipboard is None:
            self._feedback.setText(tr("Clipboard unavailable. Select and copy the text manually."))
            return
        clipboard.setText(text)
        self._feedback.setText(tr("Copied to clipboard."))

    def _check_lines(self) -> None:
        """Only read the clipboard on request. Never show or store the supplied values."""
        clipboard = QGuiApplication.clipboard()
        self._block.setExtraSelections([])
        if clipboard is None:
            self._feedback.setText(tr("Clipboard unavailable. Select and copy the text manually."))
            return
        keys = differing_settings(clipboard.text(), self._overrides)
        if keys is None:
            self._feedback.setText(
                tr("No OutSim or OutGauge lines found. Copy those lines from your file first.")
            )
            return
        if not keys:
            self._feedback.setText(tr("The copied lines match Studio."))
            return
        self._feedback.setText(
            tr("Check these settings for missing, repeated or different values: {keys}").format(
                keys=", ".join(keys)
            )
        )
        self._highlight(keys)

    def _highlight(self, keys: list[str] | tuple[str, ...]) -> None:
        selections = []
        for key in keys:
            cursor = self._block.document().find(key)
            cursor.select(QTextCursor.SelectionType.BlockUnderCursor)
            mark = QTextEdit.ExtraSelection()
            mark.cursor = cursor
            mark.format.setForeground(QColor(theme.current_skin().bad))
            mark.format.setFontWeight(QFont.Weight.Bold)
            selections.append(mark)
        self._block.setExtraSelections(selections)
