"""The Capture tab shows what the capture reported, not what its log says (ERR-47).

The tab used to work its state out of the text of the runner's log, which
keeps the last 400 lines: the LED was green from the moment Start was
pressed, the lap counter stalled once the log rotated (around the eighth
lap), the captures dock stopped being refreshed with it, and "Start
failed" was replaced by "Idle." half a second later.

Here the tab is driven by a stand-in runner that is fed events of the
capture's status channel, as the real runner is by the capture process.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

pytest.importorskip("PySide6")

from lfs_telemetry.app.capture_runner import CaptureProgress
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.theme import LED_IDLE_COLOR, LED_OK_COLOR
from lfs_telemetry.studio.widgets.capture_tab import LED_WAITING_COLOR, CaptureTab


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


class FakeRunner:
    """What the tab needs of a CaptureRunner, driven by the test."""

    def __init__(self) -> None:
        self.progress = CaptureProgress()
        self.is_running = False
        self.exit_code: int | None = None
        self.log: list[str] = []
        self.log_total = 0
        self.output = ""
        self.started: list[dict[str, Any]] = []
        self.start_error: Exception | None = None
        self.stops = 0

    @property
    def running(self) -> bool:
        return self.is_running

    def start(self, **options: Any) -> str:
        if self.start_error is not None:
            raise self.start_error
        self.started.append(options)
        self.progress = CaptureProgress()
        self.is_running = True
        self.exit_code = None
        self.output = str(Path(options["workspace"]) / "stint_1" / "stint_1.csv")
        return "Started: stint_1.csv"

    def stop(self) -> str:
        self.stops += 1
        return "Stopping\u2026" if self.is_running else "Not running"

    def status(self) -> dict[str, Any]:
        return {
            **self.progress.as_dict(),
            "running": self.is_running,
            "exit_code": self.exit_code,
            "log": list(self.log),
            "log_total": self.log_total,
            "cmd": "",
            "output": self.output,
            "live_file": "",
        }

    # -- what the capture process would do --------------------------------

    def event(self, name: str, text: str = "", level: str = "info", **data: Any) -> None:
        """The capture reports an event on its status channel."""
        self.progress.apply({"event": name, "level": level, "text": text, "data": data})

    def say(self, line: str) -> None:
        """The capture prints a line of text; the log keeps the last 400."""
        self.log = [*self.log, line][-400:]
        self.log_total += 1

    def end(self, exit_code: int = 0) -> None:
        self.is_running = False
        self.exit_code = exit_code


@pytest.fixture()
def tab(qapp, tmp_path):
    runner = FakeRunner()
    signals = SignalBus()
    widget = CaptureTab(tmp_path, signals, runner=runner)
    widget._timer.stop()  # the test says when the tab looks at the runner
    refreshes: list[int] = []
    signals.capture_lap_streamed.connect(lambda: refreshes.append(1))
    widget.fake = runner
    widget.refreshes = refreshes
    yield widget
    widget.close()
    widget.deleteLater()


def _led(tab: CaptureTab) -> str:
    """The colour of the LED, by name."""
    sheet = tab._led.styleSheet()
    for name, color in (
        ("grey", LED_IDLE_COLOR),
        ("amber", LED_WAITING_COLOR),
        ("green", LED_OK_COLOR),
    ):
        if f"background-color: {color};" in sheet:
            return name
    return sheet


# ---------------------------------------------------------------------------
# The LED
# ---------------------------------------------------------------------------


def test_the_led_is_grey_amber_or_green_by_the_events_of_the_capture(tab):
    assert _led(tab) == "grey"
    assert tab._led.toolTip() == tr("LFS InSim status: idle")

    tab._btn_start.click()  # the process is up and has said nothing yet
    assert _led(tab) == "amber"

    tab.fake.event("insim_waiting", host="127.0.0.1", port=29999)
    tab._poll()
    assert _led(tab) == "amber", "LFS is not running: it used to be green from here on"
    assert tab._led.toolTip() == tr("LFS InSim status: waiting for connection")
    assert tab._status.text().endswith(tr(" \u2014 waiting for LFS InSim"))

    tab.fake.event("insim_connected")
    tab._poll()
    assert _led(tab) == "green"
    assert tab._led.toolTip() == tr("LFS InSim status: connected")

    tab.fake.event("insim_lost")
    tab._poll()
    assert _led(tab) == "amber"
    assert tab._led.toolTip() == tr("LFS InSim status: connection lost, reconnecting")

    tab.fake.event("insim_connected")
    tab._poll()
    assert _led(tab) == "green"

    tab.fake.end(0)
    tab._poll()
    assert _led(tab) == "grey"


def test_the_led_does_not_depend_on_what_is_left_of_the_log(tab):
    """The lines that told the state scroll out of the 400 the runner keeps."""
    tab._btn_start.click()
    tab.fake.event("insim_connected")
    tab.fake.event("armed", speed_ms=12.0)
    for n in range(1000):
        tab.fake.say(f"[capture] {200 * n} samples")
    tab._poll()

    assert _led(tab) == "green"
    assert tab._status.text() == tr("\u25cf Recording \u2192 {file}{state}").format(
        file="stint_1.csv", state=""
    )
    assert tab._log.toPlainText().splitlines()[-1] == "[capture] 199800 samples"


# ---------------------------------------------------------------------------
# Laps and the captures dock
# ---------------------------------------------------------------------------


def _lap_written(runner: FakeRunner, index: int, *, complete: bool = True) -> None:
    runner.event(
        "lap_written",
        lap_index=index,
        path=f"C:/ws/stint_1/stint_1_XFG_BL1_lap{index:02d}.csv",
        rows=10_000,
        lap_time_ms=95_000 if complete else None,
        complete=complete,
    )
    for _ in range(47):  # what a lap of 95 s prints: a line every 200 samples
        runner.say("[capture] ... samples")


def test_twenty_laps_written_refresh_the_dock_twenty_times(tab):
    """The count of laps stalled, and the dock with it, when the log rotated."""
    tab._btn_start.click()
    tab.fake.event("insim_connected")
    _lap_written(tab.fake, 0, complete=False)  # the run from the pits to the line
    tab._poll()
    assert len(tab.refreshes) == 1

    for index in range(1, 21):
        _lap_written(tab.fake, index)
        tab._poll()
        tab._poll()  # looking twice at the same state refreshes nothing more

    assert len(tab.refreshes) == 21, "one refresh per lap file: the out-lap and 20 laps"
    assert tab._lap_counter.text() == tr("Laps recorded: {n}{out_tag}").format(
        n=20, out_tag=tr(" (+ out-lap)")
    )


def test_laps_written_between_two_looks_each_refresh_the_dock(tab):
    tab._btn_start.click()
    for index in range(1, 6):
        _lap_written(tab.fake, index)

    tab._poll()

    assert len(tab.refreshes) == 5
    assert tab._lap_counter.text() == tr("Laps recorded: {n}{out_tag}").format(n=5, out_tag="")


def test_a_new_capture_counts_its_laps_from_nothing(tab):
    tab._btn_start.click()
    _lap_written(tab.fake, 1)
    tab._poll()
    tab.fake.end(0)
    tab._poll()

    tab._btn_start.click()
    assert tab._lap_counter.text() == tr("Laps recorded: {n}{out_tag}").format(n=0, out_tag="")
    _lap_written(tab.fake, 1)
    tab._poll()

    assert len(tab.refreshes) == 2


# ---------------------------------------------------------------------------
# What the status line says
# ---------------------------------------------------------------------------


def test_a_start_that_failed_stays_on_show_until_the_next_action(tab):
    """It used to be replaced by "Idle." at the next look, half a second later."""
    tab.fake.start_error = PermissionError("[WinError 5] Access is denied: 'C:\\\\ws'")
    failed = tr("Start failed: {error}").format(error=tab.fake.start_error)

    tab._btn_start.click()
    assert tab._status.text() == failed
    for _ in range(5):
        tab._poll()
    assert tab._status.text() == failed
    assert tab._btn_start.isEnabled() and not tab._btn_stop.isEnabled()

    tab.fake.start_error = None
    tab._btn_start.click()  # the next action
    assert tab._status.text().startswith("\u25cf")


def test_a_capture_that_ended_on_an_error_says_so_and_keeps_saying_it(tab):
    tab._btn_start.click()
    tab.fake.event(
        "aborted",
        "aborted: UdpPortInUseError: UDP port 30000 (OutSim) on 127.0.0.1 is already in use",
        level="error",
        error="UdpPortInUseError",
    )
    tab.fake.end(1)

    for _ in range(3):
        tab._poll()

    assert tab._status.text() == tr("\u2716 Capture failed (code={code}): {error}").format(
        code=1,
        error="aborted: UdpPortInUseError: UDP port 30000 (OutSim) on 127.0.0.1 is already in use",
    )
    assert _led(tab) == "grey"
    assert tab._btn_start.isEnabled()


def test_a_capture_that_died_without_a_word_is_a_failure_too(tab):
    tab._btn_start.click()
    tab.fake.end(-9)
    tab._poll()

    assert tab._status.text() == tr(
        "\u2716 Capture failed (code={code}). See the log below."
    ).format(code=-9)


def test_stopping_shows_until_the_capture_has_ended(tab):
    """ "Stopping..." was replaced by "Recording" at the next look."""
    tab._btn_start.click()
    tab.fake.event("insim_connected")
    tab.fake.event("armed")
    tab._poll()

    tab._btn_stop.click()
    for _ in range(3):
        tab._poll()
        assert tab._status.text() == tr("Stopping\u2026")
        assert not tab._btn_stop.isEnabled() and not tab._btn_start.isEnabled()
    assert tab.fake.stops == 1

    tab.fake.end(0)
    tab._poll()
    assert tab._status.text() == tr("\u25a0 Finished (code={code}) \u2192 {file}").format(
        code=0, file="stint_1.csv"
    )
    assert tab._btn_start.isEnabled()


def test_the_states_of_a_capture_that_goes_well(tab):
    recording = tr("\u25cf Recording \u2192 {file}{state}")
    assert tab._status.text() == tr("Idle.")

    tab._btn_start.click()
    tab.fake.event("insim_waiting")
    tab.fake.event("insim_connected")
    tab._poll()
    assert tab._status.text() == recording.format(
        file="stint_1.csv", state=tr(" \u2014 waiting for car to move")
    )

    tab.fake.event("armed", speed_ms=4.2)
    tab._poll()
    assert tab._status.text() == recording.format(file="stint_1.csv", state="")

    tab.fake.event("insim_lost")
    tab._poll()
    assert tab._status.text() == recording.format(
        file="stint_1.csv", state=tr(" \u2014 connection to LFS lost, reconnecting")
    )


def test_overlay_only_does_not_claim_to_record(tab):
    tab._overlay_only.setChecked(True)
    tab._btn_start.click()
    tab.fake.event("insim_connected")
    tab.fake.event("armed")
    tab._poll()

    assert tab.fake.started[-1]["write_csv"] is False
    assert tab._status.text() == tr("\u25cf Overlay only, nothing is recorded{state}").format(
        state=""
    )

    tab.fake.end(0)
    tab._poll()
    assert tab._status.text() == tr("\u25a0 Overlay stopped.")


def test_the_log_is_shown_as_the_runner_has_it(tab):
    tab._btn_start.click()
    tab.fake.say("[capture] OutSim=30000, OutGauge=30001")
    tab.fake.say("waiting for LFS on 127.0.0.1:29999")
    tab._poll()

    assert tab._log.toPlainText() == (
        "[capture] OutSim=30000, OutGauge=30001\nwaiting for LFS on 127.0.0.1:29999"
    )
