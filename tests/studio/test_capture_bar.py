"""The capture bar shows what the capture reported, not what its log says (ERR-47).

The Capture tab this bar replaces used to work its state out of the text
of the runner's log, which keeps the last 400 lines: the LED was green
from the moment Start was pressed, the lap counter stalled once the log
rotated (around the eighth lap), the captures dock stopped being refreshed
with it, and "Start failed" was replaced by "Idle." half a second later.

Here the bar is driven by a stand-in runner that is fed events of the
capture's status channel, as the real runner is by the capture process.
The first part of this file is the tests of that tab, on the bar; the
second part is what is new with the bar: one button, the light of the
link to LFS in its four colours, and the stored settings.
"""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QDialog, QLabel

from lfs_telemetry.app import crew_chief
from lfs_telemetry.app.capture_runner import CaptureProgress
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.lfs_link import (
    CAMERA_INSIDE,
    CAMERA_OUTSIDE,
    CONNECTED,
    INCOMPATIBLE,
    INSIM_CLOSED,
    NOT_RUNNING,
    REJECTED,
    SEARCHING,
    UNREACHABLE,
    LinkState,
)
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.theme import (
    LED_IDLE_COLOR,
    LED_OK_COLOR,
    LED_RECORDING_COLOR,
    LED_WAITING_COLOR,
)
from lfs_telemetry.studio.widgets.capture_bar import (
    STARTING_MAX_S,
    CaptureBar,
    CaptureLogPanel,
    ElidedLabel,
)
from lfs_telemetry.studio.widgets.capture_settings_dialog import (
    CaptureSettings,
    CaptureSettingsDialog,
)
from tests.studio._workbook_fixtures import dispose


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


#: Where the laps of the capture of the tests go, in the workspace.
STINT = str(Path("BL1", "XFG", "2026-12-26 10-15-30"))


class FakeRunner:
    """What the bar needs of a CaptureRunner, driven by the test."""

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
        self.log, self.log_total = [], 0  # the log of a capture starts empty
        self.is_running = True
        self.exit_code = None
        self.output = str(Path(options["workspace"]) / STINT)
        return "Started: stint_1"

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

    def note(self, line: str) -> None:
        self.say(line)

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


class Clock:
    """The time the bar goes by, moved by the test."""

    def __init__(self) -> None:
        self.now = 100.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture()
def bar(qapp, tmp_path):
    runner = FakeRunner()
    signals = SignalBus()
    log = CaptureLogPanel()
    clock = Clock()
    widget = CaptureBar(tmp_path, signals, runner=runner, log=log, clock=clock)
    widget._timer.stop()  # the test says when the bar looks at the runner
    refreshes: list[int] = []
    signals.capture_lap_streamed.connect(lambda: refreshes.append(1))
    widget.fake = runner
    widget.refreshes = refreshes
    widget.log = log
    widget.clock = clock
    widget.signals = signals
    yield widget
    dispose(widget)
    dispose(log)


def test_legacy_conflicting_udp_settings_never_start_a_capture(bar):
    bar._settings = CaptureSettings(outsim_port=30000, outgauge_port=30000)
    _press(bar)
    assert not bar.fake.started
    assert "OutGauge" in bar._notice


def _led(bar: CaptureBar) -> str:
    """The colour of the light, by name."""
    sheet = bar._led.styleSheet()
    for name, color in (
        ("grey", LED_IDLE_COLOR),
        ("amber", LED_WAITING_COLOR),
        ("green", LED_OK_COLOR),
        ("red", LED_RECORDING_COLOR),
    ):
        if f"background-color: {color};" in sheet:
            return name
    return sheet


def _press(bar: CaptureBar) -> None:
    """Press the button of the bar: Capture, or Stop while a capture runs."""
    assert bar._button.isEnabled(), "the button cannot be pressed now"
    bar._button.click()


def _start(bar: CaptureBar, *events: str) -> None:
    """Start a capture; it reports ``events`` (after the word every capture begins with)."""
    _press(bar)
    for name in ("starting", *events):
        bar.fake.event(name)
    bar._poll()


# ---------------------------------------------------------------------------
# The light, as the capture drives it
# ---------------------------------------------------------------------------


def test_the_led_is_grey_amber_or_red_by_the_events_of_the_capture(bar):
    assert _led(bar) == "grey"
    assert bar._link_label.text() == tr("LFS InSim status: idle")

    _press(bar)  # the process is up and has said nothing yet
    assert _led(bar) == "amber"

    bar.fake.event("insim_waiting", host="127.0.0.1", port=29999)
    bar._poll()
    assert _led(bar) == "amber", "LFS is not running: it used to show as connected from here on"
    assert bar._link_label.text() == tr("LFS InSim status: waiting for connection")
    assert bar._status.text().endswith(tr(" \u2014 waiting for LFS InSim"))

    bar.fake.event("insim_connected")
    bar._poll()
    assert _led(bar) == "red", "connected and recording"
    assert bar._link_label.text() == tr("LFS InSim status: connected")

    bar.fake.event("insim_lost")
    bar._poll()
    assert _led(bar) == "amber"
    assert bar._link_label.text() == tr("LFS InSim status: connection lost, reconnecting")

    bar.fake.event("insim_connected")
    bar._poll()
    assert _led(bar) == "red"

    bar.fake.end(0)
    bar._poll()
    assert _led(bar) == "grey"


def test_the_led_does_not_depend_on_what_is_left_of_the_log(bar):
    """The lines that told the state scroll out of the 400 the runner keeps."""
    _press(bar)
    bar.fake.event("insim_connected")
    bar.fake.event("armed", speed_ms=12.0)
    for n in range(1000):
        bar.fake.say(f"[capture] {200 * n} samples")
    bar._poll()

    assert _led(bar) == "red"
    assert bar._status.text() == tr("\u25cf Recording \u2192 {file}{state}").format(
        file=STINT, state=""
    )
    assert bar.log.toPlainText().splitlines()[-1] == "[capture] 199800 samples"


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


def test_twenty_laps_written_refresh_the_dock_twenty_times(bar):
    """The count of laps stalled, and the dock with it, when the log rotated."""
    _press(bar)
    bar.fake.event("insim_connected")
    _lap_written(bar.fake, 0, complete=False)  # the run from the pits to the line
    bar._poll()
    assert len(bar.refreshes) == 1

    for index in range(1, 21):
        _lap_written(bar.fake, index)
        bar._poll()
        bar._poll()  # looking twice at the same state refreshes nothing more

    assert len(bar.refreshes) == 21, "one refresh per lap file: the out-lap and 20 laps"
    assert bar._lap_counter.text() == tr("Laps recorded: {n}{out_tag}").format(
        n=20, out_tag=tr(" (+ out-lap)")
    )


def test_laps_written_between_two_looks_each_refresh_the_dock(bar):
    _press(bar)
    for index in range(1, 6):
        _lap_written(bar.fake, index)

    bar._poll()

    assert len(bar.refreshes) == 5
    assert bar._lap_counter.text() == tr("Laps recorded: {n}{out_tag}").format(n=5, out_tag="")


def test_a_new_capture_counts_its_laps_from_nothing(bar):
    _press(bar)
    _lap_written(bar.fake, 1)
    bar._poll()
    bar.fake.end(0)
    bar._poll()

    _press(bar)
    assert bar._lap_counter.text() == tr("Laps recorded: {n}{out_tag}").format(n=0, out_tag="")
    _lap_written(bar.fake, 1)
    bar._poll()

    assert len(bar.refreshes) == 2


# ---------------------------------------------------------------------------
# What the status line says
# ---------------------------------------------------------------------------


def test_a_start_that_failed_stays_on_show_until_the_next_action(bar):
    """It used to be replaced by "Idle." at the next look, half a second later."""
    bar.fake.start_error = PermissionError("[WinError 5] Access is denied: 'C:\\\\ws'")
    failed = tr("Start failed: {error}").format(error=bar.fake.start_error)

    _press(bar)
    assert bar._status.text() == failed
    for _ in range(5):
        bar._poll()
    assert bar._status.text() == failed
    assert bar._button.isEnabled() and bar._button.text() == tr("\u25cf CAPTURE")

    bar.fake.start_error = None
    _press(bar)  # the next action
    assert bar._status.text().startswith("\u25cf")


def test_write_error_is_visible_before_capture_stops(bar):
    _press(bar)
    bar.fake.event("write_failed", "disk full", level="error")
    bar.fake.event("progress", "new samples", samples=123)
    bar._poll()
    assert "disk full" in bar._status.text()
    assert bar._button.isEnabled()


def test_a_capture_that_ended_on_an_error_says_so_and_keeps_saying_it(bar):
    _press(bar)
    bar.fake.event(
        "aborted",
        "aborted: UdpPortInUseError: UDP port 30000 (OutSim) on 127.0.0.1 is already in use",
        level="error",
        error="UdpPortInUseError",
    )
    bar.fake.end(1)

    for _ in range(3):
        bar._poll()

    assert bar._status.text() == tr("\u2716 Capture failed (code={code}): {error}").format(
        code=1,
        error="aborted: UdpPortInUseError: UDP port 30000 (OutSim) on 127.0.0.1 is already in use",
    )
    assert _led(bar) == "grey"
    assert bar._button.isEnabled() and bar._button.text() == tr("\u25cf CAPTURE")


def test_a_capture_that_died_without_a_word_is_a_failure_too(bar):
    _press(bar)
    bar.fake.end(-9)
    bar._poll()

    # The log is a panel of its own now: the text says where to find it.
    said = bar._status.text()
    assert said == tr("\u2716 Capture failed (code={code}). See View \u2192 Capture log.").format(
        code=-9
    )
    assert tr("&View").replace("&", "") in said and tr("Capture log") in said


def test_stopping_shows_until_the_capture_has_ended(bar):
    """ "Stopping..." was replaced by "Recording" at the next look."""
    _start(bar, "insim_connected", "armed")

    _press(bar)
    for _ in range(3):
        bar._poll()
        assert bar._status.text() == tr("Stopping\u2026")
        assert not bar._button.isEnabled()
    assert bar.fake.stops == 1

    bar.fake.end(0)
    bar._poll()
    assert bar._status.text() == tr("\u25a0 Finished (code={code}) \u2192 {file}").format(
        code=0, file=STINT
    )
    assert bar._button.isEnabled() and bar._button.text() == tr("\u25cf CAPTURE")


def test_the_states_of_a_capture_that_goes_well(bar):
    recording = tr("\u25cf Recording \u2192 {file}{state}")
    assert bar._status.text() == tr("Idle.")

    _press(bar)
    bar.fake.event("insim_waiting")
    bar.fake.event("insim_connected")
    bar._poll()
    assert bar._status.text() == recording.format(
        file=STINT, state=tr(" \u2014 waiting for car to move")
    )

    bar.fake.event("armed", speed_ms=4.2)
    bar._poll()
    assert bar._status.text() == recording.format(file=STINT, state="")

    bar.fake.event("insim_lost")
    bar._poll()
    assert bar._status.text() == recording.format(
        file=STINT, state=tr(" \u2014 connection to LFS lost, reconnecting")
    )


def test_the_status_names_the_folder_of_the_laps_from_the_workspace_on(bar, tmp_path):
    recording = tr("\u25cf Recording \u2192 {file}{state}")
    _start(bar, "insim_connected", "armed")
    bar.fake.output = str(tmp_path)  # no lap has ended yet
    bar._poll()
    assert bar._status.text() == recording.format(file=tmp_path.name, state="")
    bar.fake.output = str(tmp_path / STINT)
    bar._poll()
    assert bar._status.text() == recording.format(file=STINT, state="")
    # Another workspace is opened while the capture goes on in the first one.
    bar.signals.workspace_changed.emit(tmp_path / "another")
    bar._poll()
    assert bar._status.text() == recording.format(file=Path(STINT).name, state="")


def test_overlay_only_does_not_claim_to_record(bar):
    bar.apply_settings(replace(bar.settings, overlay_only=True))
    _press(bar)
    bar.fake.event("insim_connected")
    bar.fake.event("armed")
    bar._poll()

    assert bar.fake.started[-1]["write_csv"] is False
    assert bar._status.text() == tr("\u25cf Overlay only, nothing is recorded{state}").format(
        state=""
    )
    assert _led(bar) == "green", "red is for samples going to disk"
    assert bar._lap_counter.isHidden() and bar._samples.isHidden()

    bar.fake.end(0)
    bar._poll()
    assert bar._status.text() == tr("\u25a0 Overlay stopped.")


def test_the_log_is_shown_as_the_runner_has_it(bar):
    _press(bar)
    bar.fake.say("[capture] OutSim=30000, OutGauge=30001")
    bar.fake.say("waiting for LFS on 127.0.0.1:29999")
    bar._poll()

    assert bar.log.toPlainText() == (
        "[capture] OutSim=30000, OutGauge=30001\nwaiting for LFS on 127.0.0.1:29999"
    )

    # A new capture starts with an empty log, even if it says as many lines.
    bar.fake.end(0)
    bar._poll()
    _press(bar)
    bar.fake.log, bar.fake.log_total = ["[capture] second run", "armed"], 2
    bar._poll()
    assert bar.log.toPlainText() == "[capture] second run\narmed"


# ---------------------------------------------------------------------------
# One button
# ---------------------------------------------------------------------------


def test_the_button_starts_then_stops_and_waits_in_between(bar):
    button = bar._button
    assert button.text() == tr("\u25cf CAPTURE") and button.isEnabled()

    button.click()
    assert len(bar.fake.started) == 1
    assert button.text() == tr("\u25a0 STOP")
    assert not button.isEnabled(), "starting: the capture has not said a word yet"
    button.click()  # the second half of a double click
    assert bar.fake.stops == 0 and len(bar.fake.started) == 1

    bar.fake.event("starting")
    bar._poll()
    assert button.isEnabled() and button.text() == tr("\u25a0 STOP")

    button.click()
    assert bar.fake.stops == 1
    assert not button.isEnabled(), "stopping: it has not ended yet"
    button.click()
    assert bar.fake.stops == 1

    bar.fake.end(0)
    bar._poll()
    assert button.isEnabled() and button.text() == tr("\u25cf CAPTURE")


def test_a_capture_that_says_nothing_can_still_be_stopped(bar):
    """The wait after a start has an end: a mute capture must not lock the button."""
    bar._button.click()
    bar.clock.now += STARTING_MAX_S / 2
    bar._poll()
    assert not bar._button.isEnabled()

    bar.clock.now += STARTING_MAX_S
    bar._poll()
    assert bar._button.isEnabled() and bar._button.text() == tr("\u25a0 STOP")


def test_a_capture_that_died_while_starting_gives_the_button_back(bar):
    bar._button.click()
    bar.fake.end(1)
    bar._poll()
    assert bar._button.isEnabled() and bar._button.text() == tr("\u25cf CAPTURE")


def test_stop_pressed_on_a_capture_that_just_ended_starts_no_new_one(bar):
    """The button does what it said when it was pressed."""
    _start(bar, "insim_connected")
    assert bar._button.text() == tr("\u25a0 STOP")

    bar.fake.end(0)  # ended by itself; the bar has not looked yet
    bar._button.click()

    assert len(bar.fake.started) == 1
    assert bar._button.text() == tr("\u25cf CAPTURE")


# ---------------------------------------------------------------------------
# The light, as Studio's own look at LFS drives it
# ---------------------------------------------------------------------------

_BL1_XFG = LinkState(
    CONNECTED,
    "127.0.0.1",
    29999,
    lfs_version="0.8D",
    lfs_product="S3",
    track="BL1",
    car="XFG",
    camera=CAMERA_INSIDE,
)


def test_grey_when_lfs_is_not_running(bar):
    bar.set_link_state(LinkState(NOT_RUNNING, "127.0.0.1", 29999))
    assert _led(bar) == "grey"
    assert bar._link_label.text() == tr("LFS is not running")

    bar.set_link_state(LinkState(SEARCHING, "127.0.0.1", 29999))
    assert _led(bar) == "grey"
    assert bar._link_label.text() == tr("Looking for LFS\u2026")


def test_amber_with_what_to_type_when_insim_is_closed(bar):
    bar.set_link_state(LinkState(INSIM_CLOSED, "127.0.0.1", 30123))
    assert _led(bar) == "amber"
    said = bar._link_label.text()
    assert said == tr("LFS is running, but InSim is closed: type /insim {port} in LFS").format(
        port=30123
    )
    assert "/insim 30123" in said, "the port of the settings, not the default"

    # Where nobody can tell whether LFS runs: one state, the same hint.
    bar.set_link_state(LinkState(UNREACHABLE, "192.168.1.20", 30123))
    assert _led(bar) == "amber"
    said = bar._link_label.text()
    assert "192.168.1.20:30123" in said and "/insim 30123" in said


def test_amber_when_what_answers_cannot_be_used(bar):
    bar.set_link_state(LinkState(REJECTED, "127.0.0.1", 29999))
    assert _led(bar) == "amber"
    assert "127.0.0.1:29999" in bar._link_label.text()

    old = LinkState(INCOMPATIBLE, "127.0.0.1", 29999, lfs_version="0.6R", insim_version=8)
    bar.set_link_state(old)
    assert _led(bar) == "amber"
    assert bar._link_label.text() == tr(
        "LFS {version} speaks InSim {insim}; this program needs InSim {needed}"
    ).format(version="0.6R", insim=8, needed=10)


def test_green_with_version_track_car_and_camera(bar):
    bar.set_link_state(_BL1_XFG)
    assert _led(bar) == "green"
    assert bar._link_label.text() == "LFS 0.8D \u00b7 BL1 \u00b7 XFG \u00b7 " + tr("inside view")

    # In the entry screen there is no track and no car to name.
    bar.set_link_state(replace(_BL1_XFG, track="", car="", camera=""))
    assert _led(bar) == "green"
    assert bar._link_label.text() == "LFS 0.8D"


def test_an_outside_camera_is_a_warning_in_the_text(bar):
    bar.set_link_state(replace(_BL1_XFG, camera=CAMERA_OUTSIDE))
    assert _led(bar) == "green"
    said = bar._link_label.text()
    warning = tr("outside view · switch to cockpit for OutSim (press V in LFS)")
    assert said == "LFS 0.8D \u00b7 BL1 \u00b7 XFG \u00b7 " + warning
    assert tr("inside view") not in said


def test_red_with_laps_and_samples_while_recording(bar):
    bar.set_link_state(_BL1_XFG)
    _start(bar, "insim_connected", "armed")
    _lap_written(bar.fake, 0, complete=False)
    _lap_written(bar.fake, 1)
    _lap_written(bar.fake, 2)
    bar.fake.event("progress", samples=18_130)
    bar._poll()

    assert _led(bar) == "red"
    # What Studio knows of LFS stays beside the light ...
    assert bar._link_label.text() == "LFS 0.8D \u00b7 BL1 \u00b7 XFG \u00b7 " + tr("inside view")
    # ... and the line of the capture counts laps and samples.
    assert not bar._lap_counter.isHidden() and not bar._samples.isHidden()
    assert bar._lap_counter.text() == tr("Laps recorded: {n}{out_tag}").format(
        n=2, out_tag=tr(" (+ out-lap)")
    )
    assert bar._samples.text() == "\u00b7 " + tr("{n} samples").format(n="18\u00a0130")

    # The camera warning matters most now: nothing would be recorded.
    bar.set_link_state(replace(_BL1_XFG, camera=CAMERA_OUTSIDE))
    assert _led(bar) == "red"
    assert tr("outside view · switch to cockpit for OutSim (press V in LFS)") in (
        bar._link_label.text()
    )


def test_a_capture_that_waits_says_why_when_studio_knows(bar):
    _press(bar)
    bar.fake.event("insim_waiting")
    bar.set_link_state(LinkState(INSIM_CLOSED, "127.0.0.1", 29999))
    assert _led(bar) == "amber"
    assert "/insim 29999" in bar._link_label.text()

    bar.set_link_state(LinkState(NOT_RUNNING, "127.0.0.1", 29999))
    assert _led(bar) == "amber", "a capture is waiting: not the grey of nothing going on"
    assert bar._link_label.text() == tr("LFS is not running")

    # Studio sees LFS before the capture has connected: the capture decides.
    bar.set_link_state(_BL1_XFG)
    assert _led(bar) == "amber"
    assert bar._link_label.text() == tr("LFS InSim status: waiting for connection")


def test_nothing_is_counted_before_the_first_capture(bar):
    assert bar._lap_counter.isHidden() and bar._samples.isHidden()
    assert bar._status.text() == tr("Idle.")


# ---------------------------------------------------------------------------
# The settings the bar captures with
# ---------------------------------------------------------------------------

_OTHER = CaptureSettings(
    stem="race",
    insim_host="192.168.1.20",
    insim_port=30123,
    outsim_port=31000,
    outgauge_port=31001,
    overlay_only=True,
)


def test_a_capture_starts_with_the_stored_settings(bar, tmp_path):
    assert bar.settings == CaptureSettings(), "nothing stored: the defaults"
    changes: list[CaptureSettings] = []
    bar.settings_changed.connect(changes.append)

    bar.apply_settings(_OTHER)
    bar.apply_settings(_OTHER)  # the same again is no change
    assert changes == [_OTHER]
    assert CaptureSettings.load() == _OTHER, "kept for the next start of the application"
    assert bar.ports() == {"insim": 30123, "outsim": 31000, "outgauge": 31001}

    _press(bar)
    options = bar.fake.started[-1]
    assert options["workspace"] == tmp_path
    assert (options["stem"], options["insim_host"], options["insim_port"]) == (
        "race",
        "192.168.1.20",
        30123,
    )
    assert (options["outsim_port"], options["outgauge_port"]) == (31000, 31001)
    assert options["write_csv"] is False
    # Everything driven is kept, and only Stop ends the capture.
    assert options["per_lap"] is True and options["include_out_lap"] is True
    assert (options["seconds"], options["laps"], options["warmup_laps"]) == (0.0, 0, 0)


@pytest.fixture
def helpers(monkeypatch):
    """The helper processes that were asked to open Crew Chief."""
    made: list[SimpleNamespace] = []

    def launch(*, preferred: str) -> SimpleNamespace:
        made.append(SimpleNamespace(code=None, preferred=preferred, poll=lambda: made[-1].code))
        return made[-1]

    monkeypatch.setattr(crew_chief, "launch", launch)
    return made


@pytest.mark.parametrize(
    ("code", "said"),
    [
        (crew_chief.Result.OPENED, "opened with LFS chosen"),
        (crew_chief.Result.ALREADY_OPEN, "already open"),
        (crew_chief.Result.MISSING, "not found on this PC"),
        (crew_chief.Result.FAILED, "could not be opened"),
        (1, "could not be opened (code=1)"),
    ],
)
def test_a_capture_shared_with_crew_chief_opens_it_and_says_how_it_went(bar, helpers, code, said):
    bar.apply_settings(replace(bar.settings, share_crew_chief=True, crew_chief_exe="chosen"))
    assert not helpers, "ticking the box opens nothing"
    _start(bar)
    assert len(helpers) == 1 and bar.fake.running and helpers[0].preferred == "chosen"
    assert bar.fake.started[-1]["forward_outsim"] == ["127.0.0.2:30000"]
    bar._poll()
    assert not bar.fake.log, "nothing to say yet"

    helpers[0].code = int(code)
    bar._poll()
    bar._poll()
    assert len(bar.fake.log) == 1 and said in bar.fake.log[0]


def test_crew_chief_is_opened_once_and_never_without_a_capture_or_the_box(bar, helpers):
    _start(bar)
    assert not helpers, "the box is not ticked"
    bar.fake.end()
    bar._poll()

    bar.apply_settings(replace(bar.settings, share_crew_chief=True))
    bar.fake.start_error = OSError("no Python")
    _press(bar)
    assert not helpers, "there is no capture to share"
    bar.fake.start_error = None

    _start(bar)
    _press(bar)  # Stop
    bar.fake.end()
    bar._poll()
    _start(bar)
    assert len(helpers) == 1, "the first helper is still looking"
    helpers[0].code = 0
    bar.fake.end()
    bar._poll()
    _start(bar)
    assert len(helpers) == 2, "a new capture looks again"


def test_a_helper_that_cannot_start_leaves_the_capture_running(bar, monkeypatch):
    def broken(**_asked):
        raise OSError("blocked")

    monkeypatch.setattr(crew_chief, "launch", broken)
    bar.apply_settings(replace(bar.settings, share_crew_chief=True))
    _start(bar)
    assert bar.fake.running and "could not be opened: blocked" in bar.fake.log[0]


def test_a_new_bar_reads_what_the_last_one_stored(qapp, bar, tmp_path):
    bar.apply_settings(_OTHER)
    again = CaptureBar(tmp_path, SignalBus(), runner=FakeRunner())
    try:
        assert again.settings == _OTHER
    finally:
        again.shutdown()
        dispose(again)


def test_the_capture_goes_to_the_workspace_of_the_moment(bar, tmp_path):
    other = tmp_path / "another workspace"
    bar.signals.workspace_changed.emit(other)
    _press(bar)
    assert bar.fake.started[-1]["workspace"] == other


def test_the_settings_button_opens_the_dialog_and_keeps_what_it_is_closed_with(bar, monkeypatch):
    shown: list[CaptureSettingsDialog] = []

    def accept(dialog: CaptureSettingsDialog) -> QDialog.DialogCode:
        shown.append(dialog)
        dialog._insim_port.setValue(30123)
        return QDialog.DialogCode.Accepted

    monkeypatch.setattr(CaptureSettingsDialog, "exec", accept)
    bar._btn_settings.click()
    assert len(shown) == 1
    assert bar.settings.insim_port == 30123 and CaptureSettings.load().insim_port == 30123

    def cancel(dialog: CaptureSettingsDialog) -> QDialog.DialogCode:
        dialog._insim_port.setValue(31999)
        return QDialog.DialogCode.Rejected

    monkeypatch.setattr(CaptureSettingsDialog, "exec", cancel)
    bar.open_settings()
    assert bar.settings.insim_port == 30123, "a dialog that was cancelled changes nothing"


# ---------------------------------------------------------------------------
# A long text does not widen the window
# ---------------------------------------------------------------------------


def test_a_text_too_long_is_cut_and_kept_whole_as_the_tooltip(qapp):
    label = ElidedLabel()
    label.set_hint("what this is")
    label.show()  # off-screen; a widget never shown gets no resize event
    try:
        long_text = "\u2716 Capture failed (code=1): " + "UDP port 30000 is already in use. " * 6
        label.resize(200, 20)
        qapp.processEvents()
        label.setText(long_text)

        assert label.text() == long_text, "text() is the whole text"
        drawn = QLabel.text(label)
        assert drawn.endswith("\u2026") and len(drawn) < len(long_text)
        assert label.toolTip() == long_text
        assert label.minimumSizeHint().width() == 0, "it gives way instead of pushing"
        assert label.sizeHint().width() > 200, "and takes the room when there is some"

        label.setText("Idle.")
        assert QLabel.text(label) == "Idle."
        assert label.toolTip() == "what this is"

        label.setText(long_text)
        label.resize(label.sizeHint().width() + 20, 20)
        qapp.processEvents()
        assert QLabel.text(label) == long_text
    finally:
        dispose(label)
