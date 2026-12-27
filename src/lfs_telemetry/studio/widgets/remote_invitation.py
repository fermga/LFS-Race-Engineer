"""One explicit, temporary remote Observer invite. No settings store for guests."""

from __future__ import annotations

import sys
import time
from pathlib import Path

from PySide6.QtCore import QSignalBlocker, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QGuiApplication, QResizeEvent
from PySide6.QtWidgets import (
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ...app.observer_remote import RemoteShare
from ...app.observer_server import ObserverServer
from ...app.observer_tunnel import find_cloudflared
from ...lfs_paths import settings
from .. import theme
from ..i18n import tr
from ._observer_controls import ObserverCheckBox

_TOOL_KEY = "observer/tunnel_executable"
_DOWNLOADS = "https://developers.cloudflare.com/tunnel/downloads/"


class RemoteInvitation(QFrame):
    active_changed = Signal(bool)
    step_changed = Signal()
    camera_changed = Signal(bool)

    def __init__(self, source: ObserverServer, *, video_available: bool):
        super().__init__()
        self._source = source
        self._video_available = video_available
        self._share: RemoteShare | None = None
        self._url = ""
        self._started = 0.0
        self._stage = ""
        self._engineer = False
        self._on_grid = False
        self._can_direct = False
        self._can_plan = False
        self._pit_scope: tuple[object, ...] | None = None
        self._pit_choice: tuple[int, object] | None = None
        # Ticked before inviting: the first device that gets its permission, or
        # 0 until one is authorized.
        self._promise: int | None = None
        self._driver_away = False
        self._executable: Path | None = None
        self._timer = QTimer(self)
        self._timer.setInterval(500)
        self._timer.timeout.connect(self._check)

        self.setObjectName("remoteInvite")
        # A horizontal row from a previous size must not force a scroll bar
        # before resizeEvent has a chance to stack its controls.
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Maximum)
        theme.set_style(
            self,
            """
            QFrame#remoteInvite {background:@panel; border:1px solid @line; border-radius:6px;}
            QFrame#observerDevice, QFrame#observerPairing {
                background:@strip; border:1px solid @line; border-radius:6px;
            }
            QPushButton#inviteToggle, QPushButton#inviteApprove {font-weight:600;}
            QPushButton#inviteToggle:checked:enabled, QPushButton#remoteCopy,
            QPushButton#remoteCreate {color:@hit; background:@active; border:1px solid @active; font-weight:600;}
            QPushButton#inviteApprove:enabled {background:@good; color:@panel; border:1px solid @good;}
            QPushButton#inviteApprove:disabled, QPushButton#inviteToggle:disabled {
                color:@soft; background:@panel; border:1px dashed @line;
            }
            QPushButton#remoteStop {color:@bad; background:@panel; border:1px solid @bad;}
            QPushButton#remoteStop:hover, QPushButton#remoteDisconnect:hover {background:@bad; color:@panel;}
            QPushButton:enabled:focus, QPushButton:enabled:hover {border-color:@accent;}
            QLineEdit#inviteUrl, QLineEdit#inviteCode {
                color:@ink; background:@paper; border:1px solid @line; border-radius:5px; padding:5px 8px;
            }
            QLineEdit#inviteCode {font-family:'@figures'; font-size:21px; font-weight:600;}
            QLineEdit#inviteUrl:focus, QLineEdit#inviteCode:focus {border:2px solid @accent; padding:4px 7px;}
            QProgressBar {background:@strip; border:none; border-radius:2px;}
            QProgressBar::chunk {background:@accent; border-radius:2px;}
            """,
        )
        panel = QVBoxLayout(self)
        panel.setContentsMargins(14, 12, 14, 12)
        panel.setSpacing(10)
        head = self._head = QHBoxLayout()
        head.setSpacing(12)
        self._toggle = QPushButton(tr("Share over the Internet"))
        self._toggle.setObjectName("inviteToggle")
        self._toggle.setCheckable(True)
        self._toggle.toggled.connect(self._expand)
        head.addWidget(self._toggle)
        self._step = self._caption("")
        theme.set_style(
            self._step, "font-family:'@title'; font-size:15px; font-weight:600; color:@accent;"
        )
        head.addWidget(self._step)
        self._scope = self._caption("")
        head.addWidget(self._scope, 1)
        panel.addLayout(head)

        self._form = QWidget()
        form = QVBoxLayout(self._form)
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(8)
        form.addWidget(
            self._caption(
                tr(
                    "Share the link privately. You can authorize two browsers, one at a time. "
                    "Each has its own code and a 10-minute window to join."
                )
            )
        )
        self._before_start = ObserverCheckBox(tr("Invite my engineer before driving"))
        self._before_start.hide()
        self._before_start.toggled.connect(self._scope_text)
        self._row = QHBoxLayout()
        self._row.addWidget(self._before_start)
        self._video = ObserverCheckBox(tr("Include live game video"))
        self._audio = ObserverCheckBox(tr("LFS audio"))
        self._video.setEnabled(video_available)
        if video_available:
            self._video.setToolTip(
                tr("Up to 1080p at 30 fps, depending on the game window and the connection.")
            )
        else:
            self._video.setToolTip(tr("Video requires the Windows video components."))
        self._audio.setEnabled(False)
        self._video.toggled.connect(self._with_video)
        self._row.addWidget(self._video)
        self._row.addWidget(self._audio)
        form.addLayout(self._row)
        # The permission that each device has later, ticked before anyone arrives.
        self._permit = ObserverCheckBox()
        self._permit.setToolTip(
            tr(
                "The first device you authorize gets this permission as soon as LFS allows it. "
                "You can revoke it at any time."
            )
        )
        self._permit.setAccessibleDescription(self._permit.toolTip())
        self._permit.toggled.connect(self._scope_text)
        form.addWidget(self._permit)
        self._privacy = self._caption("")
        theme.set_style(
            self._privacy, "color:@soft; background:@strip; padding:7px 10px; border-radius:5px;"
        )
        form.addWidget(self._privacy)
        self._tools = QHBoxLayout()
        self._pick = QPushButton(tr("Choose cloudflared.exe"))
        self._pick.clicked.connect(self._select)
        self._download = QPushButton(tr("Get cloudflared"))
        self._download.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(_DOWNLOADS)))
        self._tools.addWidget(self._pick)
        self._tools.addWidget(self._download)
        form.addLayout(self._tools)
        panel.addWidget(self._form)
        self._progress = QProgressBar()
        self._progress.setRange(0, 0)
        self._progress.setTextVisible(False)
        self._progress.setFixedHeight(5)
        self._progress.setAccessibleName(tr("Creating a temporary link…"))
        panel.addWidget(self._progress)
        self._link_row = QHBoxLayout()
        self._address = QLineEdit()
        self._address.setObjectName("inviteUrl")
        self._address.setMinimumHeight(34)
        self._address.setReadOnly(True)
        self._address.setAccessibleName(tr("Private link for your guest"))
        self._copy = QPushButton(tr("Copy private link"))
        self._copy.setObjectName("remoteCopy")
        self._link_row.addWidget(self._address, 1)
        self._link_row.addWidget(self._copy)
        panel.addLayout(self._link_row)
        self._pairing = QFrame()
        self._pairing.setObjectName("observerPairing")
        pair_panel = QVBoxLayout(self._pairing)
        pair_panel.setContentsMargins(11, 9, 11, 10)
        pair_panel.setSpacing(7)
        self._code_title = self._caption(tr("3  ·  Enter the guest’s six digits here"))
        theme.set_style(
            self._code_title,
            "font-family:'@title'; font-size:14px; font-weight:600; color:@accent;",
        )
        pair_panel.addWidget(self._code_title)
        pairing = self._pair_line = QHBoxLayout()
        pairing.setSpacing(12)
        pair_panel.addLayout(pairing)
        self._code = QLineEdit()
        self._code.setAccessibleName(tr("Guest code"))
        self._code.setPlaceholderText("000 000")
        self._code.setInputMask("000 000;_")
        self._code.setFixedWidth(138)
        self._code.setObjectName("inviteCode")
        self._code_title.setBuddy(self._code)
        self._code.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._approve = QPushButton(tr("Authorize"))
        self._approve.setObjectName("inviteApprove")
        self._approve.setMinimumHeight(36)
        self._approve.setEnabled(False)
        self._code.textChanged.connect(self._code_changed)
        self._code.returnPressed.connect(self._approve.click)
        self._approve.clicked.connect(self._authorize)
        self._instructions = self._caption("")
        code_row = self._code_row = QHBoxLayout()
        code_row.setSpacing(8)
        code_row.addWidget(self._code)
        code_row.addWidget(self._approve)
        pairing.addLayout(code_row)
        pairing.addWidget(self._instructions, 1)
        panel.addWidget(self._pairing)
        self._device_rows: dict[int, QWidget] = {}
        self._device_lights: dict[int, QFrame] = {}
        self._device_labels: dict[int, QLabel] = {}
        self._cameras: dict[int, ObserverCheckBox] = {}
        self._pit_boxes: dict[int, ObserverCheckBox] = {}
        self._lap_boxes: dict[int, ObserverCheckBox] = {}
        self._disconnects: dict[int, QPushButton] = {}
        self._devices = QHBoxLayout()
        self._devices.setSpacing(10)
        panel.addLayout(self._devices)
        for number in (1, 2):
            row = self._device_rows[number] = QFrame()
            row.setObjectName("observerDevice")
            body = QVBoxLayout(row)
            body.setContentsMargins(11, 9, 11, 9)
            body.setSpacing(6)
            line = QHBoxLayout()
            light = self._device_lights[number] = QFrame()
            light.setFixedSize(8, 8)
            line.addWidget(light)
            label = self._device_labels[number] = self._caption("")
            theme.set_style(label, "color:@ink; font-weight:600;")
            line.addWidget(label, 1)
            remove = self._disconnects[number] = QPushButton(tr("Disconnect"))
            remove.setObjectName("remoteDisconnect")
            remove.clicked.connect(lambda _checked=False, n=number: self._disconnect(n))
            line.addWidget(remove)
            body.addLayout(line)
            camera = self._cameras[number] = ObserverCheckBox(
                tr("Let my guest choose the LFS driver and camera")
            )
            camera.toggled.connect(lambda checked, n=number: self._set_camera(checked, n))
            body.addWidget(camera)
            pits = self._pit_boxes[number] = ObserverCheckBox(
                tr("Let this engineer manage my pit stops (F12)")
            )
            pits.setToolTip(
                tr("One device at a time. Changes go directly to LFS.")
                + " "
                + tr(
                    "In a relay race, permission pauses in pit lane and during other drivers' turns."
                )
            )
            pits.toggled.connect(lambda checked, n=number: self._set_pits(checked, n))
            pits.setAccessibleDescription(pits.toolTip())
            body.addWidget(pits)
            laps = self._lap_boxes[number] = ObserverCheckBox(tr("Let this engineer see my laps"))
            laps.setToolTip(
                tr(
                    "The laps of this session as you drive them, to compare two of them. "
                    "The page cannot save them."
                )
            )
            laps.setAccessibleDescription(laps.toolTip())
            laps.toggled.connect(lambda checked, n=number: self._set_laps(checked, n))
            body.addWidget(laps)
            self._devices.addWidget(row, 1)
        self._camera = self._cameras[1]
        self._camera_note = self._caption("")
        panel.addWidget(self._camera_note)
        self._pits_note = self._caption(self._pit_boxes[1].toolTip())
        panel.addWidget(self._pits_note)
        self._add = QPushButton(tr("Add device"))
        self._add.clicked.connect(self._toggle_device)
        self._actions = QHBoxLayout()
        self._create = QPushButton(tr("Create private link"))
        self._create.setObjectName("remoteCreate")
        self._tools.addStretch()
        self._tools.addWidget(self._create)
        self._stop = QPushButton(tr("Stop sharing"))
        self._stop.setObjectName("remoteStop")
        self._create.clicked.connect(self._start)
        self._copy.clicked.connect(self._copy_url)
        self._stop.clicked.connect(self.stop)
        self._status = self._caption("")
        self._actions.addWidget(self._status, 1)
        self._device_actions = QHBoxLayout()
        self._device_actions.addWidget(self._add)
        self._device_actions.addWidget(self._stop)
        self._actions.addLayout(self._device_actions)
        panel.addLayout(self._actions)
        for button in self.findChildren(QPushButton):
            button.setMinimumHeight(max(button.minimumHeight(), 34))
            button.setCursor(Qt.CursorShape.PointingHandCursor)
        theme.on_skin_change(self._fit_height)
        self._scope_text()
        self._display()
        self.hide()

    @property
    def active(self) -> bool:
        return self._share is not None

    @property
    def spectator_video(self) -> bool:
        return self.active and not self._engineer and self._video.isChecked()

    @property
    def spectator_streaming(self) -> bool:
        """A guest is actually receiving video, independently of camera control."""
        return bool(self._share and not self._engineer and self._share.spectator_streaming)

    def _code_changed(self, text: str) -> None:
        self._approve.setEnabled(len(text.replace(" ", "")) == 6)
        message = tr(
            "Your guest clicks Request access and reads you the code. Enter it here and press Authorize within two minutes."
        )
        if self._instructions.text() != message:
            self._instructions.setText(message)
            theme.set_style(self._instructions, "color:@ink;")
            self._fit_height()

    def _authorize(self) -> None:
        if not self._share or not self._url or not self._share.inviting:
            return
        code = self._code.text().replace(" ", "")
        self._code.clear()
        if not self._share.approve(code):
            self._instructions.setText(tr("Invalid or expired code. Check with your guest."))
            theme.set_style(self._instructions, "color:@warn; font-weight:600;")
            self._fit_height()
            self._code.setFocus()
            return
        self._check()

    def _toggle_device(self) -> None:
        share = self._share
        if not share or not share.devices:
            return
        # Honour the displayed Cancel action even if the invitation expired
        # between the last refresh and this click.
        if self._stage in ("link", "code"):
            share.cancel_add()
        elif not share.add_device():
            return
        self._code.clear()
        self._code_changed("")
        self._copy.setText(tr("Copy private link"))
        self._check()

    def _disconnect(self, number: int) -> None:
        if self._share:
            self._share.disconnect(number)
            self._check()

    @staticmethod
    def _caption(message: str) -> QLabel:
        label = QLabel(message)
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setWordWrap(True)
        theme.set_style(label, "color:@soft;")
        return label

    def sync(self, engineer: bool) -> None:
        if engineer != self._engineer:
            self.stop()
        self._engineer = engineer
        self.setVisible(sys.platform == "win32" and self._source.is_running())
        self._scope_text()
        self._display()

    def set_grid(self, available: bool) -> None:
        if self._on_grid == available:
            return
        self._on_grid = available
        if not available:
            self._before_start.setChecked(False)
        self._display()

    @property
    def keeps_engineer(self) -> bool:
        return self.active and self._engineer

    @property
    def camera_operator(self) -> RemoteShare | None:
        if self._share and self._share.camera_allowed:
            return self._share
        return None

    def set_driver_away(self, away: bool) -> None:
        if self._driver_away == away:
            return
        self._driver_away = away
        if self.keeps_engineer and self._share:
            self._share.set_driver_away(away)
        self._scope_text()

    def allow_pit_planning(
        self, available: bool, *, race: tuple[object, ...] | None = None, suspend: bool = False
    ) -> None:
        # A race preference belongs to a paired browser. A live token is
        # short lived and never travels across a pit visit or a driver swap.
        if suspend:
            race = self._pit_scope
        if self._can_plan == available and self._pit_scope == race:
            return
        if self._pit_scope != race or race is None:
            self._pit_choice = None
        self._pit_scope = race
        self._can_plan = available
        if available and self._share and self._pit_choice:
            number, device = self._pit_choice
            if not self._share.set_pits(number, True, expected=device):
                self._pit_choice = None
        if self._share:
            self._display()

    def _set_pits(self, checked: bool, number: int) -> None:
        self._promise = None
        share = self._share
        if share:
            identity = share.pit_device(number)
            enabled = checked and self._can_plan and self._engineer
            if not checked and self._pit_choice and self._pit_choice[0] == number:
                self._pit_choice = None
            if identity and share.set_pits(number, enabled, expected=identity):
                self._pit_choice = (number, identity) if self._pit_scope else None
        self._display()

    def _set_laps(self, checked: bool, number: int) -> None:
        """A permission to read, for each engineer by itself."""
        share = self._share
        if share:
            share.set_laps(number, checked, expected=share.pit_device(number))
        self._display()

    def allow_spectator_camera(self, available: bool) -> None:
        if self._can_direct == available:
            return
        self._can_direct = available
        if not available:
            self._clear_cameras()
        self._display()

    def _clear_cameras(self) -> None:
        for number, box in self._cameras.items():
            if number != self._promise:
                box.setChecked(False)

    def _keep_promise(self, devices: dict[int, bool], joining: int) -> None:
        """Give the first guest what the host ticked before inviting, once it is possible."""
        if self._promise is None:
            return
        number = self._promise or min(devices, default=joining)
        if number and number != joining and number not in devices:
            self._promise = None  # That guest has gone. The next one asks again.
            self._scope_text()
        elif devices.get(number) and (self._can_plan if self._engineer else self._can_direct):
            (self._set_pits if self._engineer else self._set_camera)(True, number)
        else:
            self._promise = number

    def _set_camera(self, checked: bool, number: int) -> None:
        self._promise = None
        share = self._share
        if checked and not (
            self._can_direct and not self._engineer and share and number in share.devices
        ):
            self._cameras[number].setChecked(False)
            return
        if share:
            if checked:
                self._cameras[3 - number].setChecked(False)
                share.set_camera(True, device=number)
            elif share.operator == number:
                share.set_camera(False)
        self.camera_changed.emit(checked)
        self._scope_text()

    def _scope_text(self) -> None:
        permission = (
            tr("Let this engineer manage my pit stops (F12)")
            if self._engineer or self._before_start.isChecked()
            else tr("Let my guest choose the LFS driver and camera")
        )
        if self._permit.text() != permission:
            # A tick for one permission never becomes a tick for the other.
            with QSignalBlocker(self._permit):
                self._permit.setChecked(False)
            self._permit.setText(permission)
        if self._source.on_lan():
            text = tr("Disable local network access before inviting a remote guest.")
        elif self._engineer and self._driver_away:
            text = tr("Driver swap. Your engineer sees public timing only until you return.")
        elif self._engineer or self._before_start.isChecked():
            text = tr(
                "Your engineer sees fuel, tyres and driver inputs while you drive. Restarting a "
                "race keeps the link active. Closing Studio ends it."
            )
        elif self._share and (operator := self._share.operator):
            device = tr("Device 1") if operator == 1 else tr("Device 2")
            text = f"{tr('Director')}  ·  {device}"
        else:
            text = tr("Share timing, the map and driver tracking.")
            if self._promise is None and not self._permit.isChecked():
                text += " " + tr("Only you direct the camera until you allow it.")
        if self._scope.text() != text:
            self._scope.setText(text)
            self._toggle.setAccessibleDescription(text)
            self._fit_height()

    def _display(self) -> None:
        active = self._share is not None
        edit = self._toggle.isChecked() and not active and not self._source.on_lan()
        self._form.setVisible(edit)
        self._before_start.setVisible(edit and self._on_grid and not self._engineer)
        self._create.setVisible(edit)
        pending = bool(self._share and self._url and self._share.inviting)
        creating = active and not self._url
        self._toggle.setVisible(not active)
        self._step.setVisible(active)
        self._progress.setVisible(creating)
        self._address.setVisible(pending)
        self._code_title.setVisible(pending)
        devices = self._share.devices if self._share else {}
        joining = self._share.joining if self._share else 0
        self._keep_promise(devices, joining)
        operator = self._share.operator if self._share else 0
        engineer = self._share.pit_operator() if self._share and self._engineer else 0
        if self._share and self._pit_choice:
            selected, identity = self._pit_choice
            if self._share.pit_device(selected) is not identity:
                self._pit_choice = None
            elif not self._can_plan:
                engineer = selected  # Suspended permission remains revocable.
            elif engineer != selected:
                self._pit_choice = None
        if self._promise and self._engineer:
            engineer = self._promise  # Already ticked, and revocable while it waits.
        elif self._promise:
            operator = self._promise
        for number, row in self._device_rows.items():
            known = number in devices or joining == number
            row.setVisible(known)
            box = self._cameras[number]
            box.setVisible(known and not self._engineer)
            box.setEnabled(
                not self._engineer
                and (self._promise == number or (number in devices and self._can_direct))
            )
            pits = self._pit_boxes[number]
            pits.setVisible(known and self._engineer)
            pits.setEnabled(
                bool(
                    self._engineer
                    and (engineer == number or (self._can_plan and devices.get(number)))
                )
            )
            with QSignalBlocker(pits):
                pits.setChecked(engineer == number)
            laps = self._lap_boxes[number]
            laps.setVisible(known and self._engineer)
            laps.setEnabled(self._engineer and number in devices)
            with QSignalBlocker(laps):
                laps.setChecked(bool(self._share and self._share.laps_allowed(number)))
            if box.isChecked() != (operator == number):
                with QSignalBlocker(box):
                    box.setChecked(operator == number)
                if operator != number:
                    self.camera_changed.emit(False)
                    self._scope_text()
            if known:
                name = tr("Device 1") if number == 1 else tr("Device 2")
                state = tr("Connected") if devices.get(number) else tr("Waiting for browser")
                label = self._device_labels[number]
                description = f"{name}  ·  {state}"
                if label.text() != description:
                    label.setText(description)
                    tone = "@good" if devices.get(number) else "@warn"
                    theme.set_style(
                        self._device_lights[number],
                        f"background:{tone}; border-radius:4px;",
                    )
                box.setAccessibleName(f"{name} · {box.text()}")
                pits.setAccessibleName(f"{name} · {pits.text()}")
                laps.setAccessibleName(f"{name} · {laps.text()}")
                remove = self._disconnects[number]
                remove.setVisible(bool(devices))
                remove.setText(tr("Cancel") if joining == number else tr("Disconnect"))
                remove.setAccessibleName(f"{name} · {remove.text()}")
        self._add.setVisible(len(devices) == 1 and not joining)
        self._add.setText(tr("Cancel") if pending else tr("Add device"))
        paired = bool(devices and not self._engineer)
        self._camera_note.setVisible(paired)
        self._pits_note.setVisible(bool(devices and self._engineer))
        if paired:
            note = (
                tr("Everyone sees the same view. Only one guest can control the camera at a time.")
                if self._can_direct
                else tr("Available when LFS allows spectator cameras and capture is off.")
            )
            if self._camera_note.text() != note:
                self._camera_note.setText(note)
                theme.set_style(
                    self._camera_note,
                    "color:@soft;" if self._can_direct else "color:@warn;",
                )
                for camera in self._cameras.values():
                    camera.setToolTip(note)
                    camera.setAccessibleDescription(note)
        if not pending:
            self._address.clear()
        elif self._address.text() != self._url:
            self._address.setText(self._url)
            self._address.setCursorPosition(0)
        stage = ""
        if creating:
            stage = "create"
        elif pending and self._share:
            stage = "code" if self._share.code_pending else "link"
        elif active:
            stage = "paired"
        if self._stage != stage:
            if self._stage == "code":
                # The request ended. Do not leave an expired code ready to submit.
                self._code.clear()
            self._stage = stage
            self._step.setText(
                {
                    "create": tr("1  ·  Creating your link…"),
                    "link": tr("2  ·  Link ready to share"),
                    "code": tr("2  ·  Link ready to share"),
                    "paired": tr("Private connection"),
                    "": "",
                }[stage]
            )
            self._code_title.setText(
                tr("3  ·  Access requested. Enter the code here")
                if stage == "code"
                else tr("3  ·  Enter the guest’s six digits here")
            )
            if stage == "code" and self.window().isActiveWindow():
                self._code.setFocus()
            if active:
                self.step_changed.emit()
        self._pairing.setVisible(pending)
        self._copy.setVisible(pending)
        self._stop.setVisible(active)
        self._status.setVisible((active or edit) and bool(self._status.text()))
        self._toggle.setEnabled(not active and not self._source.on_lan())
        self._fit_height()

    def _fit_height(self) -> None:
        """Stack rows before translated controls would clip, including on a live skin switch."""
        layout = self.layout()
        if layout is None or not self.isVisible():
            return
        width = self.contentsRect().marginsRemoved(layout.contentsMargins()).width()
        direction = QHBoxLayout.Direction

        def arrange(row: QHBoxLayout, needed: int) -> None:
            row.setDirection(direction.TopToBottom if width < needed else direction.LeftToRight)

        def span(*widgets: QWidget) -> int:
            return sum(
                min(w.maximumWidth(), w.sizeHint().width()) + 10
                for w in widgets
                if not w.isHidden()
            )

        self._step.setWordWrap(
            width < self._step.fontMetrics().horizontalAdvance(self._step.text()) + 6
        )
        arrange(self._head, 300 + span(self._toggle, self._step))
        arrange(self._row, span(self._before_start, self._video, self._audio))
        arrange(self._tools, span(self._pick, self._download, self._create))
        arrange(self._link_row, 320 + span(self._copy))
        arrange(self._code_row, 24 + span(self._code, self._approve))
        arrange(self._pair_line, 330 + span(self._code, self._approve))
        arrange(self._devices, 760)
        actions = span(self._add, self._stop)
        arrange(self._actions, 280 + actions if actions else 0)
        arrange(self._device_actions, actions)

        # The surrounding scroll area must respect wrapped labels and checkboxes.
        height = max(layout.minimumSize().height(), layout.totalHeightForWidth(self.width()))
        if height > 0 and height != self.minimumHeight():
            self.setMinimumHeight(height)

    def _expand(self, enabled: bool) -> None:
        if not enabled:
            self._before_start.setChecked(False)
            self._permit.setChecked(False)
            self._video.setChecked(False)
        if enabled:
            previous = str(settings().value(_TOOL_KEY, "") or "")
            self._executable = find_cloudflared(previous)
            self._pick.setToolTip(str(self._executable or ""))
            self._download.setVisible(self._executable is None)
            self._message(
                ""
                if self._executable
                else tr("Select cloudflared on the game PC. Your guest only needs a browser.")
            )
            self._with_video(self._video.isChecked())
            self._create.setFocus()
        self._display()

    def _with_video(self, enabled: bool) -> None:
        self._audio.setEnabled(enabled)
        if not enabled:
            self._audio.setChecked(False)
        self._privacy.setText(
            tr(
                "Cloudflare carries the Observer page and data. Direct video shares both public IP addresses and may be blocked by some networks."
            )
            + (
                " " + tr("The guest can see the game window, including LFS menus and chat.")
                if enabled
                else ""
            )
        )
        self._fit_height()

    def _select(self) -> bool:
        path, _ = QFileDialog.getOpenFileName(
            self,
            tr("Choose cloudflared.exe"),
            str(self._executable or ""),
            tr("Cloudflare connector (cloudflared.exe cloudflared-windows-amd64.exe)"),
        )
        if not path:
            return False
        self._executable = Path(path)
        self._pick.setToolTip(path)
        self._download.hide()
        self._message("")
        return True

    def _message(self, text: str, *, error: bool = False) -> None:
        if self._status.text() != text:
            self._status.setText(text)
            theme.set_style(
                self._status, "color:@warn; font-weight:600;" if error else "color:@ink;"
            )
        self._display()

    def _start(self) -> None:
        if self._share or not self._source.is_running() or self._source.on_lan():
            return
        if not self._executable and not self._select():
            return
        if not self._executable or not self._toggle.isChecked():
            return
        prepare = self._before_start.isChecked() and self._on_grid
        if not prepare and self._source.remote_session(self._engineer) is None:
            self._message(tr("Waiting for verified driver telemetry."), error=True)
            return
        if self._source.game_video_status()[0]:
            self._message(tr("Stop local video sharing first."), error=True)
            return
        try:
            self._share = RemoteShare(
                self._source,
                self._executable,
                engineer=self._engineer or prepare,
                before_start=prepare,
                video=self._video_available and self._video.isChecked(),
                audio=self._audio.isChecked(),
            )
        except (OSError, RuntimeError, ValueError):
            self._error("start")
            return
        if prepare:
            self._engineer = True
            self._before_start.setChecked(False)
        self._promise = 0 if self._permit.isChecked() else None
        self._permit.setChecked(False)
        self._code_changed("")
        self._started = time.monotonic()
        self._message(tr("Creating a temporary link…"))
        self.active_changed.emit(True)
        self._timer.start()

    def _check(self) -> None:
        if not self._share:
            return
        url, error, connected = self._share.status()
        if error:
            if error == "left":
                self.stop()
                self._message(tr("The guest disconnected. Create a new link to share again."))
            else:
                self._error(error)
        elif not url:
            elapsed = max(0, int(time.monotonic() - self._started))
            note = (
                tr("Waiting for Cloudflare to publish the address. This can take several minutes.")
                if self._share.waiting_dns
                else tr("Connecting to Cloudflare…")
            )
            self._message(f"{elapsed // 60:02d}:{elapsed % 60:02d}   {note}")
        else:
            if not self._url:
                self._url = url
                settings().setValue(_TOOL_KEY, str(self._executable))
            if self._share.inviting and self._share.devices:
                status = tr("Open the same link on the other device and request a new code.")
            elif len(self._share.devices) == 2:
                status = tr("Two devices authorized")
            elif self._share.approved:
                status = (
                    tr("Guest connected")
                    if connected
                    else tr("Waiting for the authorized browser…")
                )
            elif self._share.code_pending:
                status = tr("Waiting for your approval")
            else:
                status = tr("Send the link privately via Discord or Telegram")
            if self._driver_away and self._engineer:
                status += " · " + tr("Driver swap · Public timing")
            elif self._video.isChecked():
                status += " · " + (
                    tr("Video with audio") if self._audio.isChecked() else tr("Video without audio")
                )
            self._message(status)

    def _error(self, error: str) -> None:
        self.stop()
        if error in ("version", "missing", "config"):
            self._executable = None
            self._pick.setToolTip("")
            self._download.show()
            message = tr("Choose the latest official cloudflared executable.")
        elif error == "expired":
            message = tr("This invitation expired. Create a new link.")
        elif error == "timeout":
            message = tr("The address is still unavailable. Try Create private link again.")
        elif error == "closed":
            message = tr("Sharing stopped. The session, mode or connection changed.")
        else:
            message = tr("Could not create a protected link. Check cloudflared and the connection.")
        self._message(message, error=True)

    def _copy_url(self) -> None:
        if self._share and self._url and self._share.status()[0] == self._url:
            QGuiApplication.clipboard().setText(self._url)
            self._copy.setText(tr("Copied"))

    def stop(self) -> None:
        self._pit_choice = None
        self._driver_away = False
        if not self._share:
            # Closing the page or changing mode also cancels an unsubmitted invite.
            self._before_start.setChecked(False)
            self._permit.setChecked(False)
            self._video.setChecked(False)
            return
        self._timer.stop()
        self._promise = None
        self._clear_cameras()
        share, self._share = self._share, None
        self._url = ""
        share.close()
        self._copy.setText(tr("Copy private link"))
        self._video.setChecked(False)
        self._code.clear()
        self._scope_text()
        self._message(tr("Link closed. Create a new invitation to share again."))
        self.active_changed.emit(False)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._fit_height()
