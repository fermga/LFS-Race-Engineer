"""The capture bar: start and stop a capture, and see the link to LFS.

A strip under the menu bar, on show whatever tab is open. It holds

* the button that starts a capture with the stored settings
  (:class:`~.capture_settings_dialog.CaptureSettings`) and, while one
  runs, stops it;
* a light with a line of text for the link to LFS;
* a line for the capture itself: what it is doing, the laps written and
  the samples taken;
* the button that opens **Capture settings…**.

The capture is the bundled ``lfs-telemetry capture``, run as a child
process by a :class:`~lfs_telemetry.app.capture_runner.CaptureRunner`. It
records every piece driven to a separate CSV (the run from the pits or the
grid to the first start/finish crossing as ``_lap00.csv``, each lap, and
the lap cut short by Stop) and stops only when asked to.

What the bar shows of a capture is what the capture *reported*: the runner
folds the events of the capture's status channel into a
:class:`~lfs_telemetry.app.capture_runner.CaptureProgress`, and the bar
reads that twice a second. The text of the capture goes to the
:class:`CaptureLogPanel` for people to read; nothing is worked out from it,
so nothing stops working when it rotates.

The light
---------
* grey: LFS is not running (or nothing looks: no capture and no monitor);
* amber: something is missing, and the text says what: LFS runs with InSim
  closed (type ``/insim <port>``), or a capture runs without its InSim
  connection (waiting for LFS, or reconnecting);
* green: connected. The text names the LFS version, the track, the car on
  screen and the camera, with a warning for an outside camera, where
  OutSim can be missing even while OutGauge continues;
* red: InSim is connected for CSV recording. The sample count tracks actual data.

While no capture runs the light follows Studio's own look at LFS
(:class:`~lfs_telemetry.studio.lfs_link.LfsLink`, handed over through
:meth:`CaptureBar.set_link_state`). While one runs, the capture's own
InSim connection decides the colour, and the monitor adds what it knows.

Other rules kept from the tab this bar replaces: each lap file written
refreshes the captures panel once, and a message about something that went
wrong (a start that failed, a capture that ended on an error) stays until
the next press of the button.
"""

from __future__ import annotations

import subprocess
import time
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from PySide6.QtCore import QSize, Qt, QTimer, Signal, Slot
from PySide6.QtGui import QResizeEvent
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ...app import crew_chief
from ...app.capture_runner import INSIM_CONNECTED, INSIM_LOST, CaptureRunner
from ...telemetry.protocol.packets import INSIM_VERSION
from .. import theme
from ..i18n import tr
from ..lfs_link import (
    CAMERA_INSIDE,
    CAMERA_OUTSIDE,
    INCOMPATIBLE,
    INSIM_CLOSED,
    NOT_RUNNING,
    OFF,
    REJECTED,
    SEARCHING,
    UNREACHABLE,
    LinkState,
)
from ..signals import SignalBus
from ..theme import (
    LED_IDLE_COLOR,
    LED_OK_COLOR,
    LED_RECORDING_COLOR,
    LED_WAITING_COLOR,
)
from .capture_settings_dialog import CaptureSettings, CaptureSettingsDialog

#: Milliseconds between two looks at the capture.
POLL_INTERVAL_MS = 500
#: Seconds the button stays disabled after a start, unless the capture
#: says its first word before: a second click of a double click must not
#: stop the capture the first one started.
STARTING_MAX_S = 3.0

#: States of the monitor in which LFS is there, or may be, and something
#: is missing: the light is amber.
_SOMETHING_MISSING = (INSIM_CLOSED, UNREACHABLE, REJECTED, INCOMPATIBLE)
#: States of the monitor that say why a capture has no InSim connection.
_NO_ANSWER = (NOT_RUNNING, *_SOMETHING_MISSING)

# The main button: filled red to start a capture, outlined to stop one.
_BUTTON_QSS = (
    "QPushButton {{ background: {fill}; color: {text}; border: 2px solid {edge}; "
    "border-radius: 5px; padding: 6px 18px; font-size: 15px; font-weight: 700; "
    "min-width: 130px; min-height: 28px; }} "
    "QPushButton:disabled {{ background: {off}; color: {off_text}; border-color: {off_text}; }}"
)


def _led_qss(color: str) -> str:
    """Stylesheet for a 14 px circular LED of ``color``."""
    return (
        "QLabel { "
        f"background-color: {color}; "
        "border-radius: 7px; "
        "min-width: 14px; max-width: 14px; "
        "min-height: 14px; max-height: 14px; "
        "border: 1px solid #1c1f24; "
        "}"
    )


def _button_qss(stops: bool) -> str:
    """Stylesheet of the main button, as it starts a capture or stops one."""
    return _BUTTON_QSS.format(
        fill="@panel" if stops else "@capture",
        text="@ink" if stops else "#ffffff",
        edge="@capture",
        off="@panel",
        off_text="@soft",
    )


def _grouped(number: int) -> str:
    """``18130`` as ``18 130`` (a space that does not break the line)."""
    return f"{number:,}".replace(",", "\u00a0")


def link_text(state: LinkState) -> str:
    """What the monitor knows of LFS, in a line; empty when it is off."""
    status = state.status
    if state.connected:
        parts = [f"LFS {state.lfs_version}".strip(), state.track, state.car]
        if state.camera == CAMERA_INSIDE:
            parts.append(tr("inside view"))
        elif state.camera == CAMERA_OUTSIDE:
            parts.append(tr("outside view · switch to cockpit for OutSim (press V in LFS)"))
        return " · ".join(part for part in parts if part)
    if status == NOT_RUNNING:
        return tr("LFS is not running")
    if status == INSIM_CLOSED:
        return tr("LFS is running, but InSim is closed: type /insim {port} in LFS").format(
            port=state.port
        )
    if status == UNREACHABLE:
        return tr("Cannot reach LFS InSim on {host}:{port}: type /insim {port} in LFS").format(
            host=state.host, port=state.port
        )
    if status == REJECTED:
        return tr("{host}:{port} takes the connection but does not answer as LFS InSim").format(
            host=state.host, port=state.port
        )
    if status == INCOMPATIBLE:
        return tr("LFS {version} speaks InSim {insim}; this program needs InSim {needed}").format(
            version=state.lfs_version, insim=state.insim_version, needed=INSIM_VERSION
        )
    if status == SEARCHING:
        return tr("Looking for LFS…")
    return ""


class ElidedLabel(QLabel):
    """A one-line label that shortens a text too long for it.

    A plain label is as wide as its text, and the window with it: an
    error message would make the window grow. This one may shrink; it
    then ends the text with an ellipsis and shows the whole of it as its
    tooltip. :meth:`text` is always the whole text.
    """

    def __init__(self, text: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._whole = ""
        self._hint = ""
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        self.setText(text)

    def text(self) -> str:
        return self._whole

    def setText(self, text: str) -> None:
        if text == self._whole:
            return
        self._whole = text
        self.updateGeometry()
        self._fit()

    def set_hint(self, hint: str) -> None:
        """The tooltip while the text is shown whole."""
        self._hint = hint
        self._fit()

    def sizeHint(self) -> QSize:
        hint = super().sizeHint()
        frame = self.width() - self.contentsRect().width()
        return QSize(self.fontMetrics().horizontalAdvance(self._whole) + frame + 2, hint.height())

    def minimumSizeHint(self) -> QSize:
        return QSize(0, super().minimumSizeHint().height())

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        self._fit()

    def _fit(self) -> None:
        room = max(0, self.contentsRect().width())
        shown = self.fontMetrics().elidedText(self._whole, Qt.TextElideMode.ElideRight, room)
        super().setText(shown)
        super().setToolTip(self._whole if shown != self._whole else self._hint)


class CaptureLogPanel(QPlainTextEdit):
    """What the capture printed: the last lines its runner keeps."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setReadOnly(True)
        self.setMaximumBlockCount(2000)
        theme.set_style(
            self,
            "QPlainTextEdit { background-color: @paper; "
            "color: @ink; font-family: Consolas, monospace; }",
        )
        # ``log_total`` of the log on show: it is only redrawn when it grew.
        self._shown = -1

    def show_log(self, lines: Sequence[str], total: int) -> None:
        """Show ``lines``; ``total`` (lines ever logged) tells whether they changed."""
        if total == self._shown:
            return
        self._shown = total
        self.setPlainText("\n".join(lines))
        bar = self.verticalScrollBar()
        bar.setValue(bar.maximum())

    def start_over(self) -> None:
        """A new capture: its log starts empty."""
        self._shown = -1
        self.clear()


class CaptureBar(QWidget):
    """The strip: capture button, link light, capture status, settings button.

    ``runner`` is anything with the ``running``, ``start``, ``stop`` and
    ``status`` of a CaptureRunner (a stand-in, in tests). ``log`` is the
    panel the text of the capture is shown in, if there is one.
    """

    #: The capture settings were changed in the dialog. Argument: the new
    #: :class:`~.capture_settings_dialog.CaptureSettings`.
    settings_changed = Signal(object)

    def __init__(
        self,
        workspace: Path,
        signals: SignalBus,
        parent: QWidget | None = None,
        *,
        runner: Any = None,
        log: CaptureLogPanel | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        super().__init__(parent)
        self._workspace = Path(workspace)
        self._signals = signals
        self._runner = runner if runner is not None else CaptureRunner()
        # Public alias: the Overlay tab and the race dashboard find the
        # live snapshot of the capture through its runner.
        self.runner = self._runner
        self._log = log
        self._clock = clock
        self._settings = CaptureSettings.load()
        # What Studio's own monitor says of LFS (off until it is started).
        self._link = LinkState()
        # What the last press of the button had to say that the state of
        # the capture does not: it stays on show until the next press.
        self._notice = ""
        # The helper that opens Crew Chief, until it has said how it went.
        self._crew_chief: subprocess.Popen[bytes] | None = None
        # Stop was pressed and the capture has not ended yet.
        self._stopping = False
        # When the capture was started, until it has said its first word.
        self._started_at: float | None = None
        # The capture in progress (or the last one) records nothing.
        self._overlay_run = False
        # Lap files already announced to the captures panel, so that each
        # one refreshes it exactly once.
        self._lap_files_seen = 0
        # What a press of the button does, as the button says it.
        self._button_stops = False

        # ----- The button -----------------------------------------------
        self._button = QPushButton(tr("● CAPTURE"), self)
        self._button.setToolTip(
            tr(
                "Start a capture with the stored settings. While one runs, "
                "the same button stops it.",
            )
        )
        theme.set_style(self._button, _button_qss(False))
        self._button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._button.clicked.connect(self._on_click)

        # ----- The link to LFS ------------------------------------------
        legend = tr(
            "Link to LFS. Grey: LFS is not running. Amber: something is "
            "missing, and the text says what. Green: connected. Red: a "
            "capture is recording.",
        )
        self._led = QLabel(self)
        self._led.setStyleSheet(_led_qss(LED_IDLE_COLOR))
        self._led.setToolTip(legend)
        self._link_label = ElidedLabel(tr("LFS InSim status: idle"), self)
        self._link_label.set_hint(legend)

        link_row = QHBoxLayout()
        link_row.setSpacing(8)
        link_row.addWidget(self._led)
        link_row.addWidget(self._link_label)
        link_row.addStretch(1)

        # ----- The capture ----------------------------------------------
        self._status = ElidedLabel(tr("Idle."), self)
        theme.set_style(self._status, "color: @soft;")
        self._lap_counter = QLabel("", self)
        self._samples = QLabel("", self)
        self._lap_counter.hide()
        self._samples.hide()

        status_row = QHBoxLayout()
        status_row.setSpacing(8)
        status_row.addWidget(self._status)
        status_row.addWidget(self._lap_counter)
        status_row.addWidget(self._samples)
        status_row.addStretch(1)

        lines = QVBoxLayout()
        lines.setSpacing(2)
        lines.addLayout(link_row)
        lines.addLayout(status_row)

        # ----- Settings -------------------------------------------------
        self._btn_settings = QPushButton(tr("Settings…"), self)
        self._btn_settings.setToolTip(
            tr("File name, InSim address and the OutSim and OutGauge ports of the capture."),
        )
        self._btn_settings.clicked.connect(self.open_settings)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(6, 2, 6, 2)
        self._controls = layout
        layout.setSpacing(14)
        layout.addWidget(self._button)
        layout.addLayout(lines, 1)
        self._navigation = QHBoxLayout()
        layout.addLayout(self._navigation)
        layout.addWidget(self._btn_settings)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        # Workspace updates from the rest of the app.
        signals.workspace_changed.connect(self._on_workspace_changed)

        # Polling timer.
        self._timer = QTimer(self)
        self._timer.setInterval(POLL_INTERVAL_MS)
        self._timer.timeout.connect(self._poll)
        self._timer.start()
        self._poll()

    def add_lap_selector(self, button: QPushButton) -> None:
        """Anchor the lap flyout at the far left in every workspace."""
        self._controls.insertWidget(0, button)

    def add_navigation(self, navigation: QWidget) -> None:
        """Keep workspace switches available even with both side docks open."""
        self._navigation.addWidget(navigation)

    # ------------------------------------------------------------------
    # For the window
    # ------------------------------------------------------------------

    @property
    def settings(self) -> CaptureSettings:
        """The settings the next capture will use."""
        return self._settings

    def ports(self) -> dict[str, int]:
        """The ports of the capture (InSim TCP, OutSim and OutGauge UDP)."""
        return self._settings.ports()

    @Slot(object)
    def set_link_state(self, state: LinkState) -> None:
        """Take what Studio's monitor says of LFS and show it."""
        self._link = state
        self._poll()

    def open_settings(self, *, parent: QWidget | None = None) -> None:
        """Run the **Capture settings…** dialog and keep what it is closed with."""
        dialog = CaptureSettingsDialog(self._settings, self._workspace, parent or self.window())
        accepted = dialog.exec() == QDialog.DialogCode.Accepted
        values = dialog.values()
        dialog.deleteLater()  # a child of the window would otherwise live as long as it
        if accepted:
            self.apply_settings(values)

    def apply_settings(self, settings: CaptureSettings) -> None:
        """Store ``settings`` and use them from the next capture on."""
        if settings == self._settings:
            return
        self._settings = settings
        settings.save()
        self.settings_changed.emit(settings)

    def shutdown(self) -> None:
        """Stop looking at the capture (the window is closing)."""
        self._timer.stop()

    # ------------------------------------------------------------------

    def _on_workspace_changed(self, ws: Path) -> None:
        self._workspace = Path(ws)

    def _on_click(self) -> None:
        # By what the button said when it was pressed: a capture that
        # ended by itself half a second ago must not be answered with a
        # new one because "Stop" was clicked.
        if self._button_stops:
            self._stop()
        else:
            self._start()

    def _start(self) -> None:
        if self._runner.running:
            return
        self._notice = ""
        self._stopping = False
        settings = self._settings
        # Older profiles may have saved both listeners on the same port.
        if settings.outsim_port == settings.outgauge_port:
            self._notice = tr("Choose different UDP ports for OutSim and OutGauge.")
            self._poll()
            return
        try:
            self._runner.start(
                workspace=self._workspace,
                stem=settings.stem or "stint",
                seconds=0.0,
                laps=0,
                warmup_laps=0,
                per_lap=True,
                # Capture everything by default: out-lap as lap00 + every
                # flying lap. The user decides afterwards which laps are
                # useful instead of the recorder silently dropping data.
                include_out_lap=True,
                insim_host=settings.insim_host or "127.0.0.1",
                insim_port=int(settings.insim_port),
                outsim_port=int(settings.outsim_port),
                outgauge_port=int(settings.outgauge_port),
                write_csv=not settings.overlay_only,
                forward_outsim=settings.forwards()[0],
                forward_outgauge=settings.forwards()[1],
            )
        except Exception as exc:
            # Stays until the next press: the next look at the runner must
            # not replace it with "Idle.".
            self._notice = tr("Start failed: {error}").format(error=exc)
            self._poll()
            return
        self._started_at = self._clock()
        self._overlay_run = settings.overlay_only
        self._lap_files_seen = 0
        if self._log is not None:
            self._log.start_over()
        if settings.share_crew_chief:
            self._open_crew_chief()
        self._poll()

    def _open_crew_chief(self) -> None:
        """Open Crew Chief for the driver who shares the capture with it.

        The capture goes on whatever comes of it: the log says how it went.
        """
        if self._crew_chief is not None and self._crew_chief.poll() is None:
            return  # still at it since the last start
        try:
            self._crew_chief = crew_chief.launch(preferred=self._settings.crew_chief_exe)
        except OSError as exc:
            self._crew_chief = None
            self._runner.note(crew_chief.log_line(exc))

    def _follow_crew_chief(self) -> None:
        code = self._crew_chief.poll() if self._crew_chief is not None else None
        if code is None:
            return
        self._crew_chief = None
        self._runner.note(crew_chief.log_line(code))

    def _stop(self) -> None:
        self._notice = ""
        if self._runner.running:
            self._stopping = True
        self._runner.stop()
        self._poll()

    # ------------------------------------------------------------------
    # Following the capture
    # ------------------------------------------------------------------

    def _poll(self) -> None:
        """Look at the capture and show what it says."""
        self._follow_crew_chief()
        st = self._runner.status()
        if self._log is not None:
            lines = list(st.get("log") or ())
            self._log.show_log(lines, int(st.get("log_total", len(lines))))
        self._announce_lap_files(st)
        running = bool(st.get("running"))
        if not running:
            self._stopping = False
        self._show_link(st)
        self._show_counters(st)
        self._status.setText(self._status_text(st))
        self._show_button(running, enabled=not self._stopping and not self._starting(st))

    def _starting(self, st: dict[str, Any]) -> bool:
        """Was the capture started a moment ago, with nothing heard of it yet?"""
        if self._started_at is None:
            return False
        waited = self._clock() - self._started_at
        if not st.get("running") or int(st.get("events") or 0) > 0 or waited >= STARTING_MAX_S:
            self._started_at = None
            return False
        return True

    def _show_button(self, running: bool, *, enabled: bool) -> None:
        if running != self._button_stops:
            self._button_stops = running
            theme.set_style(self._button, _button_qss(running))
        self._button.setText(tr("■ STOP") if running else tr("● CAPTURE"))
        self._button.setEnabled(enabled)

    def _announce_lap_files(self, st: dict[str, Any]) -> None:
        """Have the captures panel rescan once for every new lap file."""
        written = int(st.get("lap_files") or 0)
        new = written - self._lap_files_seen
        self._lap_files_seen = written
        for _ in range(max(0, new)):
            self._signals.capture_lap_streamed.emit()

    def _show_link(self, st: dict[str, Any]) -> None:
        color, text = self._link_light(st)
        qss = _led_qss(color)
        if qss != self._led.styleSheet():
            self._led.setStyleSheet(qss)
        self._link_label.setText(text)

    def _link_light(self, st: dict[str, Any]) -> tuple[str, str]:
        """Colour of the light and the text beside it."""
        link = self._link
        if not st.get("running"):
            if link.status == OFF:
                return LED_IDLE_COLOR, tr("LFS InSim status: idle")
            if link.connected:
                return LED_OK_COLOR, link_text(link)
            if link.status in _SOMETHING_MISSING:
                return LED_WAITING_COLOR, link_text(link)
            return LED_IDLE_COLOR, link_text(link)  # not running, or still looking
        insim = st.get("insim") or ""
        if insim == INSIM_CONNECTED:
            # Red is for samples going to disk: an overlay-only run stays green.
            color = LED_OK_COLOR if self._overlay_run else LED_RECORDING_COLOR
            return color, link_text(link) if link.connected else tr("LFS InSim status: connected")
        # The capture runs without its InSim connection.
        if link.status in _NO_ANSWER:
            return LED_WAITING_COLOR, link_text(link)  # the monitor knows why
        if insim == INSIM_LOST:
            return LED_WAITING_COLOR, tr("LFS InSim status: connection lost, reconnecting")
        return LED_WAITING_COLOR, tr("LFS InSim status: waiting for connection")

    def _show_counters(self, st: dict[str, Any]) -> None:
        """Laps written and samples taken by the capture in progress, or the last one."""
        recorded = bool(st.get("output")) and not self._overlay_run
        self._lap_counter.setVisible(recorded)
        self._samples.setVisible(recorded)
        if not recorded:
            return
        laps = int(st.get("laps") or 0)
        out_tag = tr(" (+ out-lap)") if int(st.get("partial_laps") or 0) > 0 else ""
        self._lap_counter.setText(tr("Laps recorded: {n}{out_tag}").format(n=laps, out_tag=out_tag))
        samples = _grouped(int(st.get("samples") or 0))
        self._samples.setText("· " + tr("{n} samples").format(n=samples))

    def _status_text(self, st: dict[str, Any]) -> str:
        out = st.get("output") or ""
        out_name = self._folder_text(Path(out)) if out else ""
        if st.get("running"):
            return self._running_text(st, out_name)
        if self._notice:
            return self._notice
        if not out:
            return tr("Idle.")
        code = st.get("exit_code")
        if code is None:
            # The process has just ended and its exit code is on its way.
            return self._status.text()
        return self._ended_text(code, str(st.get("error") or ""), out_name)

    def _folder_text(self, folder: Path) -> str:
        """The folder of the last lap as it is in the workspace: ``BL1\\XFG\\2026-…``."""
        try:
            inside = folder.relative_to(self._workspace)
        except ValueError:
            return folder.name  # another workspace was opened meanwhile
        return str(inside) if inside.parts else folder.name

    def _running_text(self, st: dict[str, Any], out_name: str) -> str:
        if self._stopping:
            return tr("Stopping…")
        if st.get("error"):
            return tr("✖ Capture error: {error}").format(error=st["error"])
        insim = st.get("insim") or ""
        state = ""
        if insim == INSIM_LOST:
            state = tr(" — connection to LFS lost, reconnecting")
        elif insim != INSIM_CONNECTED:
            state = tr(" — waiting for LFS InSim")
        elif not st.get("armed"):
            state = tr(" — waiting for car to move")
        if self._overlay_run:
            return tr("● Overlay only, nothing is recorded{state}").format(state=state)
        return tr("● Recording → {file}{state}").format(file=out_name, state=state)

    def _ended_text(self, code: int, error: str, out_name: str) -> str:
        if error:
            return tr("✖ Capture failed (code={code}): {error}").format(code=code, error=error)
        if code != 0:
            return tr("✖ Capture failed (code={code}). See View → Capture log.").format(code=code)
        if self._overlay_run:
            return tr("■ Overlay stopped.")
        return tr("■ Finished (code={code}) → {file}").format(code=code, file=out_name)


__all__ = ["POLL_INTERVAL_MS", "CaptureBar", "CaptureLogPanel", "ElidedLabel", "link_text"]
