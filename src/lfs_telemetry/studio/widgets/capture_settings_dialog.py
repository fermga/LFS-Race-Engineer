"""What a capture started from the capture bar uses, and the dialog that edits it.

The fields used to be a form on the Capture tab, and went back to their
defaults at every start of the application. They are now kept in the
application settings under ``capture/...`` (:class:`CaptureSettings`), read
by the bar each time it starts a capture and edited in the dialog
**Capture settings…** (:class:`CaptureSettingsDialog`).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QEvent, Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ...app import crew_chief
from ...lfs_paths import settings as app_settings
from ...lfs_paths import settings_bool, settings_int
from ...telemetry.constants import (
    INSIM_DEFAULT_PORT,
    OUTGAUGE_DEFAULT_PORT,
    OUTSIM_DEFAULT_PORT,
)
from .. import theme
from ..i18n import tr
from ..lfs_link import is_local_host

KEY_STEM = "capture/stem"
KEY_INSIM_HOST = "capture/insim_host"
KEY_INSIM_PORT = "capture/insim_port"
KEY_OUTSIM_PORT = "capture/outsim_port"
KEY_OUTGAUGE_PORT = "capture/outgauge_port"
KEY_OVERLAY_ONLY = "capture/overlay_only"
KEY_SHARE_CREW_CHIEF = "capture/share_crew_chief"
KEY_CREW_CHIEF_EXE = "capture/crew_chief_exe"
KEY_SHARE_SIMHUB = "capture/share_simhub"
KEY_FORWARD_OUTSIM = "capture/forward_outsim"
KEY_FORWARD_OUTGAUGE = "capture/forward_outgauge"

#: Where SimHub listens for LFS: its LFS reader (seen listening on both with
#: SimHub 9 and LFS 0.8D). Crew Chief's port is in :mod:`.app.crew_chief`.
SIMHUB_OUTSIM_PORT = 63393
SIMHUB_OUTGAUGE_PORT = 63392
#: The port offered to the capture when the one it has is the one of a
#: program it is asked to share with.
SHARED_OUTSIM_PORT = 30002
SHARED_OUTGAUGE_PORT = 30003

DEFAULT_STEM = "stint"
DEFAULT_INSIM_HOST = "127.0.0.1"


def forward_targets(text: str) -> list[str]:
    """The ``[HOST:]PORT`` addresses written in a field, as the capture takes them.

    Separated by commas, semicolons or spaces. Raises :class:`ValueError`
    naming the first one that is not an address.
    """
    targets: list[str] = []
    for token in re.split(r"[,;\s]+", text.strip()):
        if not token:
            continue
        host, _, port_text = token.rpartition(":")
        if not port_text.isdigit() or not 1 <= int(port_text) <= 65535:
            raise ValueError(token)
        targets.append(f"{host}:{int(port_text)}" if host else str(int(port_text)))
    return targets


def _target_port(target: str) -> tuple[bool, int]:
    """``(on this machine, port)`` of a ``[HOST:]PORT`` address."""
    host, _, port = target.rpartition(":")
    return (host in ("", "127.0.0.1", "localhost"), int(port))


def _port(raw: object, default: int) -> int:
    """A port as it comes back from the settings; ``default`` if it is none."""
    port = settings_int(raw, default)
    return port if 1 <= port <= 65535 else default


@dataclass(frozen=True)
class CaptureSettings:
    """The options of a capture started from Studio."""

    #: First part of the names of the lap files.
    stem: str = DEFAULT_STEM
    insim_host: str = DEFAULT_INSIM_HOST
    insim_port: int = INSIM_DEFAULT_PORT
    outsim_port: int = OUTSIM_DEFAULT_PORT
    outgauge_port: int = OUTGAUGE_DEFAULT_PORT
    #: Feed the overlay and write no file.
    overlay_only: bool = False
    #: Pass the telemetry on to Crew Chief and to SimHub, on the ports they
    #: listen on, and to the other addresses written out (``[HOST:]PORT``,
    #: separated by commas). Crew Chief is also opened with the capture.
    share_crew_chief: bool = False
    #: The copy of Crew Chief the user chose. Empty, the installed one.
    crew_chief_exe: str = ""
    share_simhub: bool = False
    forward_outsim: str = ""
    forward_outgauge: str = ""

    def forwards(self) -> tuple[list[str], list[str]]:
        """The addresses that get a copy of OutSim, and of OutGauge.

        What cannot be read in the two free fields is left out: the dialog
        does not let it be stored, and a settings file edited by hand must
        not keep the capture from starting.
        """
        outsim: list[str] = []
        outgauge: list[str] = []
        served: set[tuple[bool, int]] = set()
        if self.share_crew_chief:
            if is_local_host(self.insim_host):
                # Next to the capture, on the same port: see the module.
                outsim.append(f"{crew_chief.LOOPBACK}:{crew_chief.OUTSIM_PORT}")
            else:
                # The capture then listens on every address, as Crew Chief does.
                outsim.append(str(crew_chief.OUTSIM_PORT))
            served.add((True, crew_chief.OUTSIM_PORT))
        if self.share_simhub:
            outsim.append(str(SIMHUB_OUTSIM_PORT))
            outgauge.append(str(SIMHUB_OUTGAUGE_PORT))
        for text, targets in ((self.forward_outsim, outsim), (self.forward_outgauge, outgauge)):
            try:
                extra = forward_targets(text)
            except ValueError:
                extra = []
            targets.extend(
                target
                for target in extra
                # Crew Chief written out as well: one copy is enough.
                if target not in targets
                and not (targets is outsim and _target_port(target) in served)
            )
        return outsim, outgauge

    def port_clash(self) -> str:
        """The address shared with that is one of the capture's own ports; "" if none.

        The capture cannot listen where another program does, and it refuses
        to send its packets to itself.
        """
        own = {self.outsim_port, self.outgauge_port}
        for target in (*self.forwards()[0], *self.forwards()[1]):
            local, port = _target_port(target)
            if local and port in own:
                return target
        return ""

    def ports(self) -> dict[str, int]:
        """The three ports (InSim TCP, OutSim and OutGauge UDP), by name."""
        return {
            "insim": self.insim_port,
            "outsim": self.outsim_port,
            "outgauge": self.outgauge_port,
        }

    @classmethod
    def load(cls) -> CaptureSettings:
        """The stored settings; the default for whatever is not stored."""
        store = app_settings()
        return cls(
            stem=str(store.value(KEY_STEM, "") or "").strip() or DEFAULT_STEM,
            insim_host=str(store.value(KEY_INSIM_HOST, "") or "").strip() or DEFAULT_INSIM_HOST,
            insim_port=_port(store.value(KEY_INSIM_PORT), INSIM_DEFAULT_PORT),
            outsim_port=_port(store.value(KEY_OUTSIM_PORT), OUTSIM_DEFAULT_PORT),
            outgauge_port=_port(store.value(KEY_OUTGAUGE_PORT), OUTGAUGE_DEFAULT_PORT),
            overlay_only=settings_bool(store.value(KEY_OVERLAY_ONLY), False),
            share_crew_chief=settings_bool(store.value(KEY_SHARE_CREW_CHIEF), False),
            crew_chief_exe=str(store.value(KEY_CREW_CHIEF_EXE, "") or "").strip(),
            share_simhub=settings_bool(store.value(KEY_SHARE_SIMHUB), False),
            forward_outsim=str(store.value(KEY_FORWARD_OUTSIM, "") or "").strip(),
            forward_outgauge=str(store.value(KEY_FORWARD_OUTGAUGE, "") or "").strip(),
        )

    def save(self) -> None:
        store = app_settings()
        store.setValue(KEY_STEM, self.stem)
        store.setValue(KEY_INSIM_HOST, self.insim_host)
        store.setValue(KEY_INSIM_PORT, int(self.insim_port))
        store.setValue(KEY_OUTSIM_PORT, int(self.outsim_port))
        store.setValue(KEY_OUTGAUGE_PORT, int(self.outgauge_port))
        store.setValue(KEY_OVERLAY_ONLY, bool(self.overlay_only))
        store.setValue(KEY_SHARE_CREW_CHIEF, bool(self.share_crew_chief))
        store.setValue(KEY_CREW_CHIEF_EXE, self.crew_chief_exe)
        store.setValue(KEY_SHARE_SIMHUB, bool(self.share_simhub))
        store.setValue(KEY_FORWARD_OUTSIM, self.forward_outsim)
        store.setValue(KEY_FORWARD_OUTGAUGE, self.forward_outgauge)


def _port_box(value: int, parent: QWidget) -> QSpinBox:
    box = QSpinBox(parent)
    box.setRange(1, 65535)
    box.setValue(int(value))
    return box


class CaptureSettingsDialog(QDialog):
    """The form of the capture: name, InSim address, UDP ports, overlay only.

    It edits a copy: :meth:`values` is what the form holds, and whoever
    opened the dialog stores it when the dialog is accepted.
    """

    def __init__(
        self,
        settings: CaptureSettings,
        workspace: Path,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Capture settings"))
        self.setModal(True)
        self.setMinimumWidth(460)

        info = QLabel(
            tr(
                "These settings apply to the next capture. You can start capture before leaving "
                "the pits. Recording begins above 3 m/s (10.8 km/h). Studio saves each lap in "
                "its own file, including partial laps at the start and end, in the folder of "
                "its circuit, its car and its stint. Overlay-only mode saves no CSV files.",
            ),
            self,
        )
        theme.set_style(info, "color: @soft;")
        info.setWordWrap(True)

        workspace_label = QLabel(tr("Workspace: {path}").format(path=workspace), self)
        theme.set_style(workspace_label, "color: @soft;")
        workspace_label.setWordWrap(True)

        self._stem = QLineEdit(settings.stem, self)
        self._insim_host = QLineEdit(settings.insim_host, self)
        self._insim_port = _port_box(settings.insim_port, self)
        self._insim_port.setToolTip(
            tr(
                "TCP port for InSim. Save your changes, then open Configure LFS… to start "
                "LFS with InSim on Windows or copy the /insim command.",
            )
        )
        self._outsim_port = _port_box(settings.outsim_port, self)
        self._outgauge_port = _port_box(settings.outgauge_port, self)

        # Overlay only: the live snapshot keeps the overlay modules and the
        # race dashboard going, and nothing is buffered or written.
        self._overlay_only = QCheckBox(tr("Overlay only (no CSV recording)"), self)
        self._overlay_only.setChecked(settings.overlay_only)
        self._overlay_only.setToolTip(
            tr(
                "When enabled, the connection to LFS still drives the "
                "Overlay tab in real time, but no telemetry is buffered "
                "in memory and no per-lap or aggregate CSV is written "
                "to the workspace. Uncheck to record stints as usual.",
            )
        )

        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        form.addRow(tr("Filename stem:"), self._stem)
        form.addRow(tr("InSim host:"), self._insim_host)
        form.addRow(tr("InSim port:"), self._insim_port)
        form.addRow(tr("OutSim port:"), self._outsim_port)
        form.addRow(tr("OutGauge port:"), self._outgauge_port)
        form.addRow("", self._overlay_only)

        # ---- Sharing the telemetry with other programs ----------------
        # LFS sends OutSim and OutGauge to one port each, and one program
        # can listen on a port: the capture passes on what it receives.
        share_info = QLabel(
            tr(
                "LFS sends its telemetry to one port only. To use another "
                "program at the same time, the capture passes on what it "
                "receives while it runs: LFS must send to the two ports above, "
                "not to the other program's.",
            ),
            self,
        )
        theme.set_style(share_info, "color: @soft;")
        share_info.setWordWrap(True)
        self._share_crew_chief = QCheckBox(tr("Crew Chief"), self)
        self._share_crew_chief.setChecked(settings.share_crew_chief)
        self._share_crew_chief.setToolTip(
            tr(
                "When a capture starts, open Crew Chief with LFS chosen and send it a copy "
                "of OutSim. If it is already open, it is left alone. While LFS runs on this "
                "PC, no port or cfg.txt change is needed."
            )
        )
        # Under its box while it is ticked: where it is, or the two ways to get there.
        self._crew_chief_exe = settings.crew_chief_exe
        self._crew_chief_path = QLineEdit(self)
        self._crew_chief_path.setReadOnly(True)
        self._get_crew_chief = QPushButton(tr("Get Crew Chief"), self)
        self._get_crew_chief.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl(crew_chief.DOWNLOAD))
        )
        self._choose_crew_chief = QPushButton(tr("Choose CrewChiefV4.exe"), self)
        self._choose_crew_chief.clicked.connect(self._browse_crew_chief)
        self._crew_chief_row = QWidget(self)
        place = QHBoxLayout(self._crew_chief_row)
        place.setContentsMargins(0, 0, 0, 0)
        place.addStretch()
        place.addWidget(self._crew_chief_path, 1)
        for button in (self._get_crew_chief, self._choose_crew_chief):
            button.setAutoDefault(False)
            place.addWidget(button)
        self._share_simhub = QCheckBox(tr("SimHub"), self)
        self._share_simhub.setChecked(settings.share_simhub)
        self._share_simhub.setToolTip(
            tr(
                "Send a copy of OutSim to port {outsim} and of OutGauge to port "
                "{outgauge}, where SimHub listens. Do not let SimHub configure LFS: "
                "it would make LFS send to SimHub alone."
            ).format(outsim=SIMHUB_OUTSIM_PORT, outgauge=SIMHUB_OUTGAUGE_PORT)
        )
        self._forward_outsim = QLineEdit(settings.forward_outsim, self)
        self._forward_outsim.setPlaceholderText(tr("e.g. 4445, 192.168.1.20:30000"))
        self._forward_outgauge = QLineEdit(settings.forward_outgauge, self)
        self._forward_outgauge.setPlaceholderText(tr("e.g. 4444"))
        self._share_notice = QLabel("", self)
        self._share_notice.setWordWrap(True)
        self._share_notice.setTextFormat(Qt.TextFormat.PlainText)
        share = QGroupBox(tr("Share with other programs"), self)
        # The text goes above the form, not in it: when a row appears, QFormLayout
        # can give a wrapped text the height of another width and cut its last line.
        share_rows = QVBoxLayout(share)
        share_rows.addWidget(share_info)
        share_form = QFormLayout()
        share_rows.addLayout(share_form)
        share_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        share_form.addRow("", self._share_crew_chief)
        share_form.addRow(self._crew_chief_row)
        share_form.addRow("", self._share_simhub)
        share_form.addRow(tr("Also send OutSim to:"), self._forward_outsim)
        share_form.addRow(tr("Also send OutGauge to:"), self._forward_outgauge)
        self._share_crew_chief.toggled.connect(self._explain_crew_chief)
        self._share_crew_chief.toggled.connect(self._make_room)
        self._share_simhub.toggled.connect(self._make_room)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            self,
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        # Keep port changes and errors in sight even when the translated
        # instructions need more room than a small screen can offer.
        body = QWidget()
        fields = QVBoxLayout(body)
        fields.setContentsMargins(0, 0, 0, 0)
        fields.addWidget(info)
        fields.addWidget(workspace_label)
        fields.addLayout(form)
        fields.addWidget(share)
        fields.addStretch()
        scroll = QScrollArea()
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidgetResizable(True)
        scroll.setWidget(body)
        layout = QVBoxLayout(self)
        layout.addWidget(scroll)
        layout.addWidget(self._share_notice)
        layout.addWidget(buttons)
        self.resize(640, min(580, self.screen().availableGeometry().height() - 80))
        if self._place_crew_chief() is None and settings.share_crew_chief:
            self._explain_crew_chief(True)

    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        # Back from the browser or from its installer: it may be here by now.
        if (
            event.type() == QEvent.Type.ActivationChange
            and not self._get_crew_chief.isHidden()
            and self._share_crew_chief.isChecked()
            and crew_chief.find(self._crew_chief_exe) is not None
        ):
            self._explain_crew_chief(True)

    def _place_crew_chief(self) -> Path | None:
        """Show where Crew Chief is, or how to get it. Nothing while its box is clear."""
        on = self._share_crew_chief.isChecked()
        exe = crew_chief.find(self._crew_chief_exe) if on else None
        self._crew_chief_row.setVisible(on)
        self._crew_chief_path.setVisible(exe is not None)
        self._crew_chief_path.setText(str(exe or ""))
        self._crew_chief_path.setToolTip(self._crew_chief_path.text())
        self._crew_chief_path.setCursorPosition(0)
        self._get_crew_chief.setVisible(exe is None)
        return exe

    def _browse_crew_chief(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            tr("Choose CrewChiefV4.exe"),
            self._crew_chief_path.text() or self._crew_chief_exe,
            "Crew Chief (CrewChiefV4.exe)",
        )
        if not path:
            return
        chosen = Path(path)
        if crew_chief.find(str(chosen)) != chosen:
            self._share_notice.setText(tr("Choose the local CrewChiefV4.exe file."))
            return
        # Of the installed one there is nothing to note: it is found wherever it goes.
        self._crew_chief_exe = "" if chosen == crew_chief.find() else str(chosen)
        self._explain_crew_chief(True)

    def _explain_crew_chief(self, on: bool) -> None:
        """Say what will happen, or that there is no Crew Chief to open."""
        exe = self._place_crew_chief()
        if not on:
            text = ""
        elif exe is None:
            text = tr(
                "Studio does not find Crew Chief on this PC. Download it or, if you already "
                "have it, choose its CrewChiefV4.exe."
            )
        else:
            text = tr(
                "Studio will open Crew Chief with LFS chosen when you start a capture. Save these "
                "settings and the Crew Chief tab appears: there you choose what it tells you and "
                "whether it starts talking by itself."
            )
        self._share_notice.setText(text)

    def _make_room(self) -> None:
        """Move the capture off a port of a program it is to share with.

        With LFS on another PC the capture listens on every address, and
        cannot do so on port 30000 next to Crew Chief. If the capture changes
        ports, show where to find the new settings to copy into cfg.txt.
        """
        moved = False
        while self.values().port_clash():
            _local, port = _target_port(self.values().port_clash())
            if self._outsim_port.value() == port:
                self._outsim_port.setValue(_free_port(SHARED_OUTSIM_PORT, self.values()))
            else:
                self._outgauge_port.setValue(_free_port(SHARED_OUTGAUGE_PORT, self.values()))
            moved = True
        if moved:
            self._share_notice.setText(
                tr(
                    "The capture now listens on OutSim port {outsim} and OutGauge port "
                    "{outgauge}. Save these settings, then update cfg.txt in Configure LFS… "
                    "automatically on Windows or manually."
                ).format(outsim=self._outsim_port.value(), outgauge=self._outgauge_port.value())
            )

    def accept(self) -> None:
        """Store nothing that would keep the capture from starting."""
        if self._outsim_port.value() == self._outgauge_port.value():
            self._share_notice.setText(tr("Choose different UDP ports for OutSim and OutGauge."))
            self._outgauge_port.setFocus()
            return
        for field in (self._forward_outsim, self._forward_outgauge):
            try:
                forward_targets(field.text())
            except ValueError as exc:
                self._share_notice.setText(
                    tr(
                        '"{text}" is not an address: write a port (30000) or a '
                        "host and a port (192.168.1.20:30000), separated by commas."
                    ).format(text=exc)
                )
                field.setFocus()
                return
        clash = self.values().port_clash()
        if clash:
            self._share_notice.setText(
                tr(
                    "{target} is a port of this capture: another program cannot "
                    "listen on it too. Give the capture another port."
                ).format(target=clash)
            )
            return
        super().accept()

    def values(self) -> CaptureSettings:
        """What the form holds now (an empty name or host is its default)."""
        return CaptureSettings(
            stem=self._stem.text().strip() or DEFAULT_STEM,
            insim_host=self._insim_host.text().strip() or DEFAULT_INSIM_HOST,
            insim_port=int(self._insim_port.value()),
            outsim_port=int(self._outsim_port.value()),
            outgauge_port=int(self._outgauge_port.value()),
            overlay_only=self._overlay_only.isChecked(),
            share_crew_chief=self._share_crew_chief.isChecked(),
            crew_chief_exe=self._crew_chief_exe,
            share_simhub=self._share_simhub.isChecked(),
            forward_outsim=self._forward_outsim.text().strip(),
            forward_outgauge=self._forward_outgauge.text().strip(),
        )


def _free_port(first: int, settings: CaptureSettings) -> int:
    """The first port from ``first`` that nothing in ``settings`` uses."""
    taken = {settings.insim_port, settings.outsim_port, settings.outgauge_port}
    for target in (*settings.forwards()[0], *settings.forwards()[1]):
        taken.add(_target_port(target)[1])
    port = first
    while port in taken:
        port += 1
    return port


__all__ = [
    "DEFAULT_INSIM_HOST",
    "DEFAULT_STEM",
    "KEY_INSIM_HOST",
    "KEY_INSIM_PORT",
    "KEY_OUTGAUGE_PORT",
    "KEY_OUTSIM_PORT",
    "KEY_OVERLAY_ONLY",
    "KEY_STEM",
    "CaptureSettings",
    "CaptureSettingsDialog",
    "forward_targets",
]
