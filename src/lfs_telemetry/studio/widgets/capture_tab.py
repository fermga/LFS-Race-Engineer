"""Capture tab — start / stop the bundled ``lfs-telemetry capture``
subprocess from inside Studio.

Records every piece driven to a separate CSV (the run from the pits or
the grid to the first start/finish crossing as ``_lap00.csv``, each lap,
and the lap cut short by Stop) and stops only when the user clicks Stop.
No warm-up trickery, no lap count cap: press Start, drive, press Stop.

What the tab shows is what the capture *reported*: the runner folds the
events of the capture's status channel into a
:class:`~lfs_telemetry.app.capture_runner.CaptureProgress`, and the tab
reads that. The log underneath is for people to read; nothing is worked
out from its text, so nothing stops working when it rotates.

* the LED is grey while no capture runs, amber while one runs without
  its InSim connection (waiting for LFS, or reconnecting), green once
  LFS is connected;
* the lap counter counts the lap files written;
* each lap file written refreshes the captures dock once;
* a message about something that went wrong (a start that failed, a
  capture that ended on an error) stays until the next Start or Stop.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QCheckBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from ...app.capture_runner import INSIM_CONNECTED, INSIM_LOST, CaptureRunner
from ...telemetry.constants import (
    INSIM_DEFAULT_PORT,
    OUTGAUGE_DEFAULT_PORT,
    OUTSIM_DEFAULT_PORT,
)
from ..i18n import tr
from ..signals import SignalBus
from ..theme import LED_IDLE_COLOR, LED_OK_COLOR, MUTED_COLOR

#: Amber LED: a capture is running and has no InSim connection (yet).
LED_WAITING_COLOR = "#e0a030"
#: Milliseconds between two looks at the capture.
POLL_INTERVAL_MS = 500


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


class CaptureTab(QWidget):
    """Form + log + start/stop for a managed UDP capture subprocess."""

    def __init__(
        self,
        workspace: Path,
        signals: SignalBus,
        parent: QWidget | None = None,
        *,
        runner: Any = None,
    ) -> None:
        super().__init__(parent)
        self._workspace = Path(workspace)
        self._signals = signals
        # ``runner`` is anything with the ``running``, ``start``, ``stop``
        # and ``status`` of a CaptureRunner (a stand-in, in tests).
        self._runner = runner if runner is not None else CaptureRunner()
        # Public alias so the Live tab can locate live.json without
        # poking at private state.
        self.runner = self._runner
        # What the last Start or Stop had to say that the state of the
        # capture does not: it stays on show until the next of them.
        self._notice = ""
        # Stop was pressed and the capture has not ended yet.
        self._stopping = False
        # The capture in progress (or the last one) records nothing.
        self._overlay_run = False
        # Lap files already announced to the captures dock, so that each
        # one refreshes it exactly once.
        self._lap_files_seen = 0
        # ``log_total`` of the log on show: it is only redrawn when it grew.
        self._log_shown = -1

        # ----- Form ----------------------------------------------------
        self._stem = QLineEdit("stint", self)

        self._insim_host = QLineEdit("127.0.0.1", self)
        self._insim_port = QSpinBox(self)
        self._insim_port.setRange(1, 65535)
        self._insim_port.setValue(INSIM_DEFAULT_PORT)
        self._insim_port.setToolTip(
            tr(
                "TCP port LFS uses for InSim. Enable it inside LFS at "
                "runtime with  /insim 29999  in the console (or launch "
                "LFS.exe with /insim=29999). InSim has no cfg.txt entry.",
            )
        )

        self._outsim_port = QSpinBox(self)
        self._outsim_port.setRange(1, 65535)
        self._outsim_port.setValue(OUTSIM_DEFAULT_PORT)

        self._outgauge_port = QSpinBox(self)
        self._outgauge_port.setRange(1, 65535)
        self._outgauge_port.setValue(OUTGAUGE_DEFAULT_PORT)

        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        form.addRow(tr("Filename stem:"), self._stem)
        form.addRow(tr("InSim host:"), self._insim_host)
        form.addRow(tr("InSim port:"), self._insim_port)
        form.addRow(tr("OutSim port:"), self._outsim_port)
        form.addRow(tr("OutGauge port:"), self._outgauge_port)

        # Overlay-only mode: keep the live snapshot updating for the
        # Overlay tab but skip buffering samples and writing CSVs. The
        # session catalog is left untouched, no per-lap files are
        # produced — ideal for users who only want the in-game HUD.
        self._overlay_only = QCheckBox(
            tr("Overlay only (no CSV recording)"),
            self,
        )
        self._overlay_only.setToolTip(
            tr(
                "When enabled, the connection to LFS still drives the "
                "Overlay tab in real time, but no telemetry is buffered "
                "in memory and no per-lap or aggregate CSV is written "
                "to the workspace. Uncheck to record stints as usual.",
            )
        )
        form.addRow("", self._overlay_only)

        form_box = QGroupBox(tr("Capture"), self)
        form_box.setLayout(form)

        # ----- Buttons + status ---------------------------------------
        self._btn_start = QPushButton(tr("Start"), self)
        self._btn_stop = QPushButton(tr("Stop"), self)
        self._btn_stop.setEnabled(False)
        self._btn_start.clicked.connect(self._on_start)
        self._btn_stop.clicked.connect(self._on_stop)

        # LFS connection LED.
        self._led = QLabel(self)
        self._led.setStyleSheet(_led_qss(LED_IDLE_COLOR))  # grey = idle
        self._led.setToolTip(tr("LFS InSim status: idle"))
        self._led_label = QLabel(tr("LFS"), self)
        self._led_label.setStyleSheet(f"color: {MUTED_COLOR};")

        btn_row = QHBoxLayout()
        btn_row.addWidget(self._btn_start)
        btn_row.addWidget(self._btn_stop)
        btn_row.addStretch(1)
        btn_row.addWidget(self._led)
        btn_row.addWidget(self._led_label)

        self._status = QLabel(tr("Idle."), self)
        self._status.setStyleSheet(f"color: {MUTED_COLOR};")

        self._lap_counter = QLabel(tr("Laps recorded: 0"), self)

        self._workspace_label = QLabel(
            tr("Workspace: {path}").format(path=self._workspace),
            self,
        )
        self._workspace_label.setStyleSheet(f"color: {MUTED_COLOR};")
        self._workspace_label.setWordWrap(True)

        # ----- Log ----------------------------------------------------
        self._log = QPlainTextEdit(self)
        self._log.setReadOnly(True)
        self._log.setMaximumBlockCount(2000)
        self._log.setStyleSheet(
            "QPlainTextEdit { background-color: #0f1418; "
            "color: #cfd6dc; font-family: Consolas, monospace; }"
        )

        info = QLabel(
            tr(
                "Records LFS UDP telemetry. You can press Start at any "
                "time (menu, pre-race countdown, pit, or already on "
                "track): the capture waits for LFS InSim to come up and "
                "only begins recording when the car actually starts "
                "moving. Every lap is saved as soon as you complete it; "
                "the out-lap and the lap you stop in are saved too. Enable "
                "InSim in LFS first: <code>/insim 29999</code>.",
            ),
            self,
        )
        info.setStyleSheet(f"color: {MUTED_COLOR};")
        info.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)
        layout.addWidget(info)
        layout.addWidget(self._workspace_label)
        layout.addWidget(form_box)
        layout.addLayout(btn_row)
        layout.addWidget(self._status)
        layout.addWidget(self._lap_counter)
        layout.addWidget(QLabel(tr("Log:"), self))
        layout.addWidget(self._log, 1)

        # Workspace updates from the rest of the app.
        signals.workspace_changed.connect(self._on_workspace_changed)

        # Polling timer.
        self._timer = QTimer(self)
        self._timer.setInterval(POLL_INTERVAL_MS)
        self._timer.timeout.connect(self._poll)
        self._timer.start()

    # ------------------------------------------------------------------

    def _on_workspace_changed(self, ws: Path) -> None:
        self._workspace = Path(ws)
        self._workspace_label.setText(
            tr("Workspace: {path}").format(path=self._workspace),
        )

    def _on_start(self) -> None:
        if self._runner.running:
            return
        self._notice = ""
        self._stopping = False
        overlay_only = self._overlay_only.isChecked()
        try:
            self._runner.start(
                workspace=self._workspace,
                stem=self._stem.text() or "stint",
                seconds=0.0,
                laps=0,
                warmup_laps=0,
                per_lap=True,
                # Capture everything by default: out-lap as lap00 + every
                # flying lap. The user decides afterwards which laps are
                # useful instead of the recorder silently dropping data.
                include_out_lap=True,
                insim_host=self._insim_host.text() or "127.0.0.1",
                insim_port=int(self._insim_port.value()),
                outsim_port=int(self._outsim_port.value()),
                outgauge_port=int(self._outgauge_port.value()),
                write_csv=not overlay_only,
            )
        except Exception as exc:
            # Stays until the next Start or Stop: the next look at the
            # runner must not replace it with "Idle.".
            self._notice = tr("Start failed: {error}").format(error=exc)
            self._poll()
            return
        self._overlay_run = overlay_only
        self._lap_files_seen = 0
        self._log_shown = -1
        self._log.clear()
        self._poll()

    def _on_stop(self) -> None:
        self._notice = ""
        if self._runner.running:
            self._stopping = True
        self._runner.stop()
        self._poll()

    def ports(self) -> dict[str, int]:
        """Ports currently selected in the form (InSim TCP, OutSim/OutGauge UDP)."""
        return {
            "insim": int(self._insim_port.value()),
            "outsim": int(self._outsim_port.value()),
            "outgauge": int(self._outgauge_port.value()),
        }

    # ------------------------------------------------------------------
    # Following the capture
    # ------------------------------------------------------------------

    def _poll(self) -> None:
        """Look at the capture and show what it says."""
        st = self._runner.status()
        self._show_log(st)
        self._announce_lap_files(st)
        self._show_led(st)
        self._show_laps(st)
        running = bool(st.get("running"))
        if not running:
            self._stopping = False
        self._status.setText(self._status_text(st))
        self._btn_start.setEnabled(not running)
        self._btn_stop.setEnabled(running and not self._stopping)

    def _show_log(self, st: dict[str, Any]) -> None:
        lines = list(st.get("log") or ())
        total = int(st.get("log_total", len(lines)))
        if total == self._log_shown:
            return
        self._log_shown = total
        self._log.setPlainText("\n".join(lines))
        sb = self._log.verticalScrollBar()
        sb.setValue(sb.maximum())

    def _announce_lap_files(self, st: dict[str, Any]) -> None:
        """Have the captures dock rescan once for every new lap file."""
        written = int(st.get("lap_files") or 0)
        new = written - self._lap_files_seen
        self._lap_files_seen = written
        for _ in range(max(0, new)):
            self._signals.capture_lap_streamed.emit()

    def _show_led(self, st: dict[str, Any]) -> None:
        insim = st.get("insim") or ""
        if not st.get("running"):
            color = LED_IDLE_COLOR
            tip = tr("LFS InSim status: idle")
        elif insim == INSIM_CONNECTED:
            color = LED_OK_COLOR
            tip = tr("LFS InSim status: connected")
        elif insim == INSIM_LOST:
            color = LED_WAITING_COLOR
            tip = tr("LFS InSim status: connection lost, reconnecting")
        else:
            color = LED_WAITING_COLOR
            tip = tr("LFS InSim status: waiting for connection")
        qss = _led_qss(color)
        if qss != self._led.styleSheet():
            self._led.setStyleSheet(qss)
        self._led.setToolTip(tip)

    def _show_laps(self, st: dict[str, Any]) -> None:
        laps = int(st.get("laps") or 0)
        out_tag = tr(" (+ out-lap)") if int(st.get("partial_laps") or 0) > 0 else ""
        self._lap_counter.setText(tr("Laps recorded: {n}{out_tag}").format(n=laps, out_tag=out_tag))

    def _status_text(self, st: dict[str, Any]) -> str:
        out = st.get("output") or ""
        out_name = Path(out).name if out else ""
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

    def _running_text(self, st: dict[str, Any], out_name: str) -> str:
        if self._stopping:
            return tr("Stopping\u2026")
        insim = st.get("insim") or ""
        state = ""
        if insim == INSIM_LOST:
            state = tr(" \u2014 connection to LFS lost, reconnecting")
        elif insim != INSIM_CONNECTED:
            state = tr(" \u2014 waiting for LFS InSim")
        elif not st.get("armed"):
            state = tr(" \u2014 waiting for car to move")
        if self._overlay_run:
            return tr("\u25cf Overlay only, nothing is recorded{state}").format(state=state)
        return tr("\u25cf Recording \u2192 {file}{state}").format(file=out_name, state=state)

    def _ended_text(self, code: int, error: str, out_name: str) -> str:
        if error:
            return tr("\u2716 Capture failed (code={code}): {error}").format(code=code, error=error)
        if code != 0:
            return tr("\u2716 Capture failed (code={code}). See the log below.").format(code=code)
        if self._overlay_run:
            return tr("\u25a0 Overlay stopped.")
        return tr("\u25a0 Finished (code={code}) \u2192 {file}").format(code=code, file=out_name)


__all__ = ["LED_WAITING_COLOR", "CaptureTab"]
