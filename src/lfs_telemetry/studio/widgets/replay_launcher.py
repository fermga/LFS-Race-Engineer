"""Local-only spectator controls. The browser has no route to this launcher."""

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QSettings, Qt, QTimer
from PySide6.QtGui import QResizeEvent
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...app.replay_launch import Result, has_pending
from ...lfs_paths import settings, settings_bool
from .. import theme
from ..i18n import tr
from ..lfs_link import is_local_host
from ._observer_controls import ObserverCheckBox

_KEY = "observer/spectator_exe"
_PEDALS = "observer/spectator_show_pedals"
_MIRROR = "observer/spectator_hide_chase_mirror"


def _supervisor(exe: str, *args: str) -> subprocess.Popen[bytes]:
    env = os.environ.copy()
    command = [sys.executable]
    if getattr(sys, "frozen", False):
        env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    else:
        command.extend(["-m", "lfs_telemetry.studio"])
    # No pipes or Qt ownership. Closing Studio cannot cancel restoration.
    return subprocess.Popen(
        [*command, "--replay-launch", exe, *args],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        env=env,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )


class SpectatorLauncher(QWidget):
    """Offer one explicit action, independent of sharing and camera control."""

    def __init__(self, capturing: Callable[[], bool]) -> None:
        super().__init__()
        self._capturing = capturing
        self._exe = str(settings().value(_KEY, "") or "")
        self._host = ""
        self._insim = 0
        self._worker: subprocess.Popen[bytes] | None = None
        self._recovering = False
        self._checked = False
        self._poll = QTimer(self)
        self._poll.setInterval(700)
        self._poll.timeout.connect(self._finish)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        row = self._buttons = QHBoxLayout()
        self._start = QPushButton(tr("Launch LFS for spectating"))
        self._start.setEnabled(False)
        self._start.clicked.connect(self._launch)
        self._choose = QPushButton(tr("Choose LFS.exe"))
        self._choose.setAccessibleName(tr("Choose LFS.exe"))
        self._choose.clicked.connect(self._browse)
        self._choose.setToolTip(self._exe or tr("Choose LFS.exe"))
        for button in (self._start, self._choose):
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            row.addWidget(button)
        row.addStretch()
        layout.addLayout(row)
        self._pedals = ObserverCheckBox(tr("Show pedals in LFS"))
        self._pedals.setChecked(settings_bool(settings().value(_PEDALS, True), True))
        self._pedals.toggled.connect(lambda checked: self._set_option(_PEDALS, checked))
        options = self._options = QHBoxLayout()
        options.addWidget(self._pedals)
        self._mirror = ObserverCheckBox(tr("Hide chase mirror"))
        self._mirror.setChecked(settings_bool(settings().value(_MIRROR, True), True))
        self._mirror.toggled.connect(lambda checked: self._set_option(_MIRROR, checked))
        options.addWidget(self._mirror)
        options.addStretch(1)
        layout.addLayout(options)
        self._note = QLabel()
        self._note.setTextFormat(Qt.TextFormat.PlainText)
        theme.set_style(self._note, "color: @soft;")
        self._note.setWordWrap(True)
        self._update_note()
        layout.addWidget(self._note)
        self._status = QLabel()
        self._status.setTextFormat(Qt.TextFormat.PlainText)
        self._status.setWordWrap(True)
        self._status.hide()
        layout.addWidget(self._status)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        direction = QHBoxLayout.Direction
        for layout, controls in (
            (self._buttons, (self._start, self._choose)),
            (self._options, (self._pedals, self._mirror)),
        ):
            width = sum(item.sizeHint().width() for item in controls) + 18
            layout.setDirection(
                direction.LeftToRight if event.size().width() >= width else direction.TopToBottom
            )

    def _set_option(self, key: str, checked: bool) -> None:
        settings().setValue(key, checked)
        self._update_note()

    def _update_note(self) -> None:
        text = tr("Live sessions and replays. Starts LFS with Studio’s InSim port.")
        if self._pedals.isChecked() or self._mirror.isChecked():
            text += " " + tr(
                "Studio applies only the selected options available in cfg.txt and restores "
                "them when LFS closes."
            )
        if self._pedals.isChecked():
            text += " " + tr("Cockpit and Chase show the pedals. TV and Aerial hide them.")
        if self._mirror.isChecked():
            text += " " + tr("Cockpit mirrors stay unchanged.")
        self._note.setText(text)

    def set_target(self, host: str, insim: int) -> None:
        self._host, self._insim = host, insim
        self._sync()
        if sys.platform == "win32" and not self._checked:
            self._checked = True
            if has_pending():
                self._begin(recover=True)

    def _sync(self) -> None:
        local = is_local_host(self._host)
        self._start.setEnabled(local and self._worker is None)
        self._start.setToolTip(self._exe if local else tr("Set the InSim host to this PC first."))
        self._choose.setEnabled(local and self._worker is None)
        self._pedals.setEnabled(local and self._worker is None)
        self._mirror.setEnabled(local and self._worker is None)

    def _message(self, message: str, *, error: bool = False) -> None:
        theme.set_style(self._status, "color: @warn;" if error else "color: @accent;")
        self._status.setText(message)
        self._status.show()

    def _browse(self) -> bool:
        path, _ = QFileDialog.getOpenFileName(
            self, tr("Choose LFS.exe"), self._exe, "LFS.exe (LFS.exe)"
        )
        if not path:
            return False
        exe = Path(path)
        if exe.name.lower() != "lfs.exe" or not exe.is_absolute() or str(exe).startswith("\\\\"):
            self._message(tr("Choose the local LFS.exe file."), error=True)
            return False
        if has_pending() and self._exe and exe != Path(self._exe):
            self._message(
                tr("Restore the pending setting before choosing another LFS installation."),
                error=True,
            )
            return False
        store = settings()
        store.setValue(_KEY, str(exe))
        store.sync()
        if store.status() != QSettings.Status.NoError:
            self._message(tr("Studio could not save the LFS path."), error=True)
            return False
        self._exe = str(exe)
        self._choose.setToolTip(self._exe)
        self._status.hide()
        self._sync()
        return True

    def _launch(self) -> None:
        if self._worker is not None or not is_local_host(self._host):
            return
        if self._capturing():
            self._message(tr("Stop capture before launching LFS."), error=True)
            return
        if has_pending():
            self._begin(recover=True)
            return
        if not self._exe and not self._browse():
            return
        if not self._capturing():
            self._begin(recover=False)

    def _begin(self, *, recover: bool) -> None:
        args = ["--recover"] if recover else ["--insim", str(self._insim)]
        if not recover and self._pedals.isChecked():
            args.append("--show-pedals")
        if not recover and self._mirror.isChecked():
            args.append("--hide-chase-mirror")
        try:
            self._worker = _supervisor(self._exe, *args)
        except OSError:
            self._message(tr("Studio could not start the LFS helper."), error=True)
            return
        self._recovering = recover
        self._sync()
        self._message(
            tr("Checking for a pending LFS setting restore…")
            if recover
            else tr("Select a live session or a replay in LFS.")
        )
        self._poll.start()

    def _finish(self) -> None:
        if self._worker is None or (code := self._worker.poll()) is None:
            return
        self._poll.stop()
        self._worker = None
        self._sync()
        if code == Result.OK and not self._recovering:
            self._status.hide()
            return
        self._message(
            launch_error(code, recovering=self._recovering),
            error=code not in (Result.OK, Result.SUPERVISED),
        )


def launch_error(code: int, *, recovering: bool = False) -> str:
    """Explain a supervisor exit to either local launcher."""
    messages: dict[int, str] = {
        Result.OK: tr("The original LFS setting has been restored."),
        Result.SUPERVISED: tr("Another Studio helper is already watching LFS."),
        Result.BUSY: tr("LFS is already open. Close it before using this button."),
        Result.CHECK: tr("Studio could not verify that LFS is closed."),
        Result.CONFIG: tr("Check the selected LFS.exe and the InSim port."),
        Result.START: tr("LFS could not start. Check the selected LFS.exe."),
        Result.CHANGED: tr("OutGauge was changed separately. Studio kept the new value."),
        Result.RESTORE: tr(
            "Could not restore the LFS setting. Check cfg.txt with LFS closed and retry."
        ),
    }
    fallback = (
        tr("Check the pending setting in cfg.txt before restarting LFS.")
        if recovering
        else messages[Result.START]
    )
    return messages.get(code, fallback)
