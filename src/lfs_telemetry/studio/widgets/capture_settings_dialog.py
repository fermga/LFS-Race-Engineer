"""What a capture started from the capture bar uses, and the dialog that edits it.

The fields used to be a form on the Capture tab, and went back to their
defaults at every start of the application. They are now kept in the
application settings under ``capture/...`` (:class:`CaptureSettings`), read
by the bar each time it starts a capture and edited in the dialog
**Capture settings…** (:class:`CaptureSettingsDialog`).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ...lfs_paths import settings as app_settings
from ...lfs_paths import settings_bool, settings_int
from ...telemetry.constants import (
    INSIM_DEFAULT_PORT,
    OUTGAUGE_DEFAULT_PORT,
    OUTSIM_DEFAULT_PORT,
)
from ..i18n import tr
from ..theme import MUTED_COLOR

KEY_STEM = "capture/stem"
KEY_INSIM_HOST = "capture/insim_host"
KEY_INSIM_PORT = "capture/insim_port"
KEY_OUTSIM_PORT = "capture/outsim_port"
KEY_OUTGAUGE_PORT = "capture/outgauge_port"
KEY_OVERLAY_ONLY = "capture/overlay_only"

DEFAULT_STEM = "stint"
DEFAULT_INSIM_HOST = "127.0.0.1"


def _port(raw: object, default: int) -> int:
    """A port as it comes back from the settings; ``default`` if it is none."""
    port = settings_int(raw, default)
    return port if 1 <= port <= 65535 else default


@dataclass(frozen=True)
class CaptureSettings:
    """The options of a capture started from Studio."""

    #: First part of the name of the capture's folder and files.
    stem: str = DEFAULT_STEM
    insim_host: str = DEFAULT_INSIM_HOST
    insim_port: int = INSIM_DEFAULT_PORT
    outsim_port: int = OUTSIM_DEFAULT_PORT
    outgauge_port: int = OUTGAUGE_DEFAULT_PORT
    #: Feed the overlay and write no file.
    overlay_only: bool = False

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
        )

    def save(self) -> None:
        store = app_settings()
        store.setValue(KEY_STEM, self.stem)
        store.setValue(KEY_INSIM_HOST, self.insim_host)
        store.setValue(KEY_INSIM_PORT, int(self.insim_port))
        store.setValue(KEY_OUTSIM_PORT, int(self.outsim_port))
        store.setValue(KEY_OUTGAUGE_PORT, int(self.outgauge_port))
        store.setValue(KEY_OVERLAY_ONLY, bool(self.overlay_only))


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
                "A capture records the telemetry LFS sends. You can press "
                "Capture at any time (menu, pre-race countdown, pit, or "
                "already on track): the capture waits for LFS InSim to come "
                "up and only begins recording when the car actually starts "
                "moving. Every lap is saved as soon as you complete it; the "
                "out-lap and the lap you stop in are saved too. What you "
                "change here is used by the next capture.",
            ),
            self,
        )
        info.setStyleSheet(f"color: {MUTED_COLOR};")
        info.setWordWrap(True)

        workspace_label = QLabel(tr("Workspace: {path}").format(path=workspace), self)
        workspace_label.setStyleSheet(f"color: {MUTED_COLOR};")
        workspace_label.setWordWrap(True)

        self._stem = QLineEdit(settings.stem, self)
        self._insim_host = QLineEdit(settings.insim_host, self)
        self._insim_port = _port_box(settings.insim_port, self)
        self._insim_port.setToolTip(
            tr(
                "TCP port LFS uses for InSim. Enable it inside LFS at "
                "runtime with  /insim 29999  in the console (or launch "
                "LFS.exe with /insim=29999). InSim has no cfg.txt entry.",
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

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            self,
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(info)
        layout.addWidget(workspace_label)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def values(self) -> CaptureSettings:
        """What the form holds now (an empty name or host is its default)."""
        return CaptureSettings(
            stem=self._stem.text().strip() or DEFAULT_STEM,
            insim_host=self._insim_host.text().strip() or DEFAULT_INSIM_HOST,
            insim_port=int(self._insim_port.value()),
            outsim_port=int(self._outsim_port.value()),
            outgauge_port=int(self._outgauge_port.value()),
            overlay_only=self._overlay_only.isChecked(),
        )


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
]
