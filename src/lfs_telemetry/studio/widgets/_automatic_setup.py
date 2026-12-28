"""Opt-in local telemetry setup. Nothing probes LFS when Studio starts."""

from __future__ import annotations

import subprocess
from collections.abc import Callable
from functools import partial
from pathlib import Path

from PySide6.QtCore import QRect, Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...app import telemetry_config as config
from ...app.replay_launch import Result
from ...lfs_paths import settings as app_settings
from ...lfs_program import is_lfs_exe
from .. import theme
from ..i18n import tr
from ._background import BackgroundJobs
from .capture_bar import ElidedLabel
from .capture_settings_dialog import CaptureSettings
from .replay_launcher import _supervisor, launch_error

_LAST_SETUP = "connection/driver_installation"


def guide_button(name: str, text: str) -> QPushButton:
    button = QPushButton(text)
    button.setObjectName(name)
    button.setAutoDefault(False)
    button.setMinimumHeight(30)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    return button


def _apply_and_check(
    inspect: Callable[[], config.Preview], action: Callable[[], None] | None
) -> config.Preview:
    if action is not None:
        action()
    return inspect()


class AutomaticSetup(QWidget):
    """Review, save or undo the settings for one explicitly selected installation."""

    changed = Signal()
    busy_changed = Signal(bool)

    def __init__(self, capturing: Callable[[], bool]) -> None:
        super().__init__()
        self._capturing = capturing
        self._settings = CaptureSettings()
        self._exe: Path | None = None
        self._ready_ports = ""
        saved = app_settings().value(_LAST_SETUP, "")
        if isinstance(saved, str):
            ports, _, name = saved.partition("|")
            if is_lfs_exe(name):
                self._exe = Path(name)
                self._ready_ports = ports
        self._preview: config.Preview | None = None
        self._jobs = BackgroundJobs(self)
        self._process: subprocess.Popen[bytes] | None = None
        self._poll = QTimer(self)
        self._poll.setInterval(700)
        self._poll.timeout.connect(self._launched)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        note = self._note = QLabel(
            tr(
                "Close LFS and choose its folder to check cfg.txt. Studio only changes "
                "OutSim and OutGauge after you confirm."
            )
        )
        note.setWordWrap(True)
        layout.addWidget(note)
        choose = self._choose = guide_button("chooseLfs", tr("Choose LFS folder…"))
        choose.setToolTip(tr("Choose the folder containing LFS.exe and cfg.txt."))
        choose.clicked.connect(self._browse)
        self._refresh = guide_button("checkLfs", tr("Refresh"))
        self._refresh.clicked.connect(self._inspect)
        pick = QHBoxLayout()
        pick.addWidget(choose)
        pick.addWidget(self._refresh)
        pick.addStretch()
        layout.addLayout(pick)
        self._path = ElidedLabel()
        if self._exe is not None:
            self._path.setText(str(self._exe.parent))
        theme.set_style(self._path, "color:@soft;")
        layout.addWidget(self._path)
        self._status = QLabel()
        self._status.setTextFormat(Qt.TextFormat.PlainText)
        self._status.setWordWrap(True)
        self._status.setObjectName("setupResult")
        layout.addWidget(self._status)
        layout.addStretch()
        actions = QHBoxLayout()
        self._apply = guide_button("applyConfig", tr("Apply changes"))
        self._apply.clicked.connect(lambda: self._confirm(undo=False))
        self._undo = guide_button("undoConfig", tr("Undo"))
        self._undo.clicked.connect(lambda: self._confirm(undo=True))
        self._launch = guide_button("startWithInSim", tr("Start LFS with InSim"))
        self._launch.clicked.connect(self._start)
        for primary in (self._apply, self._launch):
            theme.set_style(
                primary,
                "QPushButton:enabled{color:@hit;background:@active;font-weight:600;}"
                "QPushButton:enabled:hover{border:1px solid @ink;}",
            )
        for button in (self._apply, self._launch, self._undo):
            actions.addWidget(button)
        actions.addStretch()
        layout.addLayout(actions)
        self._display = QComboBox()
        self._display.setObjectName("displayMode")
        self._display.setAccessibleName(tr("Display mode"))
        self._display.addItem(tr("LFS default"), "")
        self._display.addItem(tr("Windowed"), "yes")
        self._display.addItem(tr("Full screen"), "no")
        self._sync()

    def display_options(self) -> QWidget:
        """Replace the telemetry preview with the launch options once configured."""
        panel = QWidget()
        panel.setObjectName("launchOptions")
        theme.set_style(
            panel,
            "QWidget#launchOptions { background:@base; border:1px solid @line; border-radius:5px; }",
        )
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(14, 14, 14, 14)
        title = QLabel(tr("Display mode"))
        title.setObjectName("sectionHeading")
        title.setBuddy(self._display)
        layout.addWidget(title)
        layout.addWidget(self._display)
        explanations = [
            tr("Keep the screen mode saved in LFS."),
            tr("Keep Studio and other windows accessible while driving."),
            tr("Use the whole screen. Desktop overlays may be hidden in exclusive full screen."),
        ]
        hint = QLabel(explanations[0])
        hint.setWordWrap(True)
        # Reserve the longest explanation so the start button and the dialog
        # stay put when the user compares screen modes.
        hint.setMinimumHeight(
            max(
                hint.fontMetrics()
                .boundingRect(QRect(0, 0, 225, 1000), Qt.TextFlag.TextWordWrap, text)
                .height()
                for text in explanations
            )
        )
        self._display.currentIndexChanged.connect(lambda index: hint.setText(explanations[index]))
        layout.addWidget(hint)
        layout.addStretch()
        tip = QLabel(
            tr("InSim starts automatically. This button does not start capture or sharing.")
        )
        tip.setWordWrap(True)
        theme.set_style(tip, "color:@soft;")
        layout.addWidget(tip)
        return panel

    @property
    def ready(self) -> bool:
        return self._ready_ports == self._ports()

    def _ports(self) -> str:
        return f"{self._settings.outsim_port},{self._settings.outgauge_port}"

    @property
    def changes(self) -> tuple[str, ...]:
        return self._preview.changes if self._preview is not None else ()

    def update_target(self, settings: CaptureSettings) -> None:
        if (
            self._settings.ports() != settings.ports()
            or self._settings.insim_host != settings.insim_host
        ):
            self._preview = None
            self._status.clear()
        self._settings = settings
        self._sync()

    def _sync(self) -> None:
        self._refresh.setVisible(self._exe is not None)
        self._path.setVisible(self._exe is not None)
        self._status.setVisible(bool(self._status.text()))
        self._apply.setVisible(bool(self.changes))
        self._undo.setVisible(self._preview is not None and self._preview.can_undo)
        self._note.setVisible(not self.ready)
        self._launch.setVisible(self.ready)
        self._launch.setEnabled(self._process is None)
        self._choose.setEnabled(self._process is None)
        self._refresh.setEnabled(self._process is None)
        self._display.setEnabled(self._process is None)
        self.changed.emit()

    def _message(self, text: str, color: str = "@ink") -> None:
        self._status.setText(text)
        theme.set_style(self._status, f"font-weight:600; color:{color};")
        self._sync()

    def _browse(self) -> None:
        path = QFileDialog.getExistingDirectory(
            self, tr("Choose LFS folder…"), str(self._exe.parent) if self._exe else ""
        )
        if path:
            self._exe = Path(path) / "LFS.exe"
            self._path.setText(str(self._exe.parent))
            self._inspect()

    def _inspect(self) -> None:
        self._run()

    def _confirm(self, *, undo: bool) -> None:
        preview = self._preview
        if preview is None or not (preview.can_undo if undo else preview.changes):
            return
        question = (
            tr("Undo the last change to OutSim and OutGauge for this installation?")
            if undo
            else tr(
                "Apply these settings to cfg.txt? Studio will back up the affected entries outside the game folder."
            )
        )
        box = QMessageBox(self)
        box.setWindowTitle(tr("Undo") if undo else tr("Apply changes"))
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.setText(question)
        info = str(self._exe)
        if not undo:
            info += "\n\n" + tr("Changes to review: {keys}").format(keys=", ".join(self.changes))
        box.setInformativeText(info)
        box.setStandardButtons(QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel)
        box.setDefaultButton(QMessageBox.StandardButton.Cancel)
        if box.exec() != QMessageBox.StandardButton.Yes:
            return
        action = config.undo_config if undo else config.apply_config
        message = (
            tr("Settings restored.")
            if undo
            else tr("Settings saved. You can undo this change with LFS closed.")
        )
        self._run(partial(action, preview), message)

    def _run(self, action: Callable[[], None] | None = None, success: str = "") -> None:
        if self._exe is None or self._jobs.pending:
            return
        self._preview = None
        self._ready_ports = ""
        self.busy_changed.emit(True)
        self._message(tr("Saving settings…") if action else tr("Checking cfg.txt…"))
        inspect = partial(
            config.inspect_config,
            self._exe,
            outsim_port=self._settings.outsim_port,
            outgauge_port=self._settings.outgauge_port,
        )
        self._jobs.submit(
            "setup", partial(_apply_and_check, inspect, action), partial(self._finished, success)
        )

    def _finished(
        self, success: str, preview: config.Preview | None, error: BaseException | None
    ) -> None:
        self.busy_changed.emit(False)
        if error is not None or preview is None:
            code = error.code if isinstance(error, config.ConfigError) else "failed"
            messages = {
                "busy": tr("LFS is already open. Close it before using this button."),
                "invalid": tr(
                    "Check the selected installation. Open LFS once, then close it to create cfg.txt."
                ),
                "conflict": tr(
                    "The settings changed or contain conflicting entries. Check cfg.txt and try again."
                ),
            }
            self._message(
                messages.get(
                    code,
                    tr(
                        "Studio could not access the configuration safely. Close LFS and check file permissions."
                    ),
                ),
                "@warn",
            )
            return
        self._preview = preview
        # A future explicit start can reuse this path without inspecting
        # cfg.txt. Only Refresh or choosing a file requests a new review.
        if not self.changes:
            self._ready_ports = self._ports()
        app_settings().setValue(_LAST_SETUP, f"{self._ready_ports}|{self._exe}")
        if success:
            self._message(success, "@good")
        elif self.changes:
            self._message(tr("Changes to review: {keys}").format(keys=", ".join(self.changes)))
        else:
            self._message(tr("OutSim and OutGauge already match Studio."), "@good")

    def _start(self) -> None:
        if self._exe is None or self._process or self._ready_ports != self._ports():
            return
        if self._capturing():
            self._message(tr("Stop capture before launching LFS."), "@warn")
            return
        try:
            # No spectator display switches and never recover another session here.
            args = ["--insim", str(self._settings.insim_port)]
            if display := self._display.currentData():
                args.extend(["--windowed", display])
            self._process = _supervisor(str(self._exe), *args)
        except OSError:
            self._message(tr("Studio could not start the LFS helper."), "@warn")
            return
        self._preview = None
        self._message(tr("Looking for LFS…"))
        self._poll.start()

    def _launched(self) -> None:
        if self._process is None:
            return
        code = self._process.poll()
        if code is None:
            if self._status.text() == tr("Looking for LFS…"):
                self._message(tr("Select a live session or a replay in LFS."))
            return
        self._poll.stop()
        self._process = None
        if code == Result.OK:
            self._message("")
        else:
            self._message(launch_error(code), "@warn")
