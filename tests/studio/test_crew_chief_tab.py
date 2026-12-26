"""The Crew Chief tab reads its settings, saves what was changed and restarts it when told.

No Crew Chief here: ``find``, ``look`` and ``launch`` are stand-ins and the
profile is a file of the test.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtWidgets import QApplication, QCheckBox, QSlider

from lfs_telemetry.app import crew_chief, crew_chief_profile
from lfs_telemetry.app.crew_chief import Result
from lfs_telemetry.app.crew_chief_profile import OPTIONS
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.main_window import MainWindow
from lfs_telemetry.studio.widgets.capture_settings_dialog import CaptureSettings
from lfs_telemetry.studio.widgets.crew_chief_tab import CrewChiefTab

_WINDOW = 1234


@pytest.fixture(scope="module")
def qapp():
    from lfs_telemetry.studio.app import create_app

    return QApplication.instance() or create_app([])


@pytest.fixture
def saved(tmp_path, monkeypatch) -> Path:
    """The profile, as Crew Chief left it: gaps on, everything else as it comes."""
    path = tmp_path / "Profiles" / "defaultSettings.json"
    path.parent.mkdir()
    settings = {key: option.span is None for key, option in OPTIONS.items()}
    settings |= {key: 4 for key, option in OPTIONS.items() if option.span}
    _write(path, settings)
    monkeypatch.setattr(crew_chief_profile, "folder", lambda: path.parent)
    return path


def _write(path: Path, settings: dict) -> None:
    path.write_text(json.dumps({"userSettings": settings}, indent=2), encoding="utf-8")
    later = path.stat().st_mtime_ns + 1_000_000_000  # two writes in the same tick of the disk
    os.utime(path, ns=(later, later))


@pytest.fixture
def program(monkeypatch):
    """Crew Chief, and the process that opens it or saves its settings."""
    state = SimpleNamespace(seen=(False, 0), code=None, asked=[], copies=[], shown=[])

    def launch(changes=None, *, preferred=""):
        state.asked.append(changes)
        state.copies.append(preferred)
        state.code = None
        return SimpleNamespace(poll=lambda: state.code)

    monkeypatch.setattr(crew_chief, "look", lambda: state.seen)
    monkeypatch.setattr(crew_chief, "launch", launch)
    monkeypatch.setattr(crew_chief, "show", state.shown.append)
    return state


@pytest.fixture
def tab(qapp, saved, program):
    widget = CrewChiefTab(SimpleNamespace(running=False))
    widget.resize(900, 700)
    widget.show()
    qapp.processEvents()
    yield widget
    widget.close()
    widget.deleteLater()


def _end(tab: CrewChiefTab, program, code: Result) -> str:
    """The process ends, the tab looks, and this is what it says."""
    program.code = code
    tab._look()
    return tab._message.text()


def test_every_setting_there_is_can_be_chosen_once(tab):
    assert list(tab._controls) == list(dict.fromkeys(tab._controls))
    assert set(tab._controls) == set(OPTIONS)
    for key, control in tab._controls.items():
        assert isinstance(control, QCheckBox if OPTIONS[key].span is None else QSlider)
        assert control.isVisible() and not tab.changes()
    slider = tab._controls["frequency_of_pearls_of_wisdom"]
    assert (slider.minimum(), slider.value(), slider.maximum()) == (0, 4, 10)
    assert slider.accessibleName() == tr("Encouragement")


def test_only_what_was_changed_is_saved_and_nothing_until_it_is_asked(tab, program, saved):
    original = saved.read_bytes()
    assert not tab._save.isEnabled() and not tab._discard.isEnabled()
    tab._controls["enable_fuel_messages"].click()
    tab._controls["frequency_of_overtaking_messages"].setValue(9)
    tab._controls["use_metric"].click()
    tab._controls["use_metric"].click()  # changed back: nothing to save
    changes = {"enable_fuel_messages": False, "frequency_of_overtaking_messages": 9}
    assert tab.changes() == changes and program.asked == []

    tab._save.click()
    assert program.asked == [changes] and saved.read_bytes() == original
    assert not tab._save.isEnabled() and not tab._settings.isEnabled()
    tab._save.click()
    tab._show.click()
    assert len(program.asked) == 1, "one thing at a time"

    _write(saved, {**crew_chief_profile.read(saved), **changes})  # what the process does
    assert _end(tab, program, Result.SAVED) == tr(
        "Saved. Crew Chief will use the new settings when it opens."
    )
    assert not tab.changes() and tab._settings.isEnabled() and not tab._save.isEnabled()
    assert tab._controls["enable_fuel_messages"].isChecked() is False


def test_the_button_says_that_an_open_one_is_restarted(tab, program):
    assert tab._save.text() == tr("Save") and tab._show.text() == tr("Open Crew Chief")
    program.seen = (True, _WINDOW)
    tab._look()
    assert tab._save.text() == tr("Save and restart Crew Chief")
    assert tab._show.text() == tr("Show its window")
    tab._controls["use_fahrenheit"].click()
    tab._save.click()
    assert _end(tab, program, Result.RESTARTED) == tr("Saved. Crew Chief is opening again.")


def test_what_a_restart_costs_in_a_race_is_told_before_the_button_is_pressed(qapp, tab, program):
    """Crew Chief loses count of the laps if it opens during a race. It can wait."""
    warning, saves = tab._warning, tab._save
    program.seen = (True, _WINDOW)
    tab._runner.running = True
    tab._look()
    assert not warning.isVisible(), "there is nothing to save"
    tab._controls["use_metric"].click()
    assert warning.isVisible() and saves.isEnabled()
    assert warning.text() == saves.accessibleDescription()
    assert warning.text() == tr(
        "If it restarts in mid-race, Crew Chief loses count of the laps. "
        "You can leave it for after the race."
    )
    tab.resize(460, 700)
    qapp.processEvents()
    assert tab.width() == 460, "a long line takes two, it does not widen the window"
    assert warning.height() >= warning.heightForWidth(warning.width()), "all of it is in sight"

    # Only while saving would restart it with a capture running.
    tab._runner.running = False
    tab._look()
    assert not warning.isVisible() and not saves.accessibleDescription()
    tab._runner.running, program.seen = True, (False, 0)
    tab._look()
    assert not warning.isVisible()
    program.seen = (True, _WINDOW)
    tab._look()
    assert warning.isVisible()
    tab._discard.click()
    assert not warning.isVisible()
    tab._controls["use_metric"].click()
    assert warning.isVisible()
    saves.click()
    assert not warning.isVisible(), "it is already on its way"


def test_changes_that_could_not_be_saved_are_still_there(tab, program):
    tab._controls["enable_spotter"].click()
    tab._save.click()
    assert _end(tab, program, Result.FAILED) == tr(
        "The settings were not saved. Close Crew Chief and try again."
    )
    assert tab.changes() == {"enable_spotter": False} and tab._save.isEnabled()
    tab._controls["enable_fuel_messages"].click()
    assert tab._message.text() == "", "it was about the ones before"
    tab._discard.click()
    assert tab.changes() == {} and tab._controls["enable_spotter"].isChecked()


def test_what_crew_chief_changes_itself_is_followed_without_losing_the_users(tab, saved):
    tab._controls["frequency_of_gap_ahead_reports"].setValue(8)
    _write(saved, {**crew_chief_profile.read(saved), "enable_blue_flag_messages": False})
    tab._look()
    assert tab._controls["enable_blue_flag_messages"].isChecked() is False
    assert tab.changes() == {"frequency_of_gap_ahead_reports": 8}

    # Another profile chosen in Crew Chief: those changes were for the first.
    other = saved.with_name("other.json")
    _write(other, {**crew_chief_profile.read(saved), "enable_spotter": False})
    crew_chief_profile._chosen = lambda: other.name  # undone by the fixture of conftest
    tab._look()
    assert tab.changes() == {} and tab._controls["enable_spotter"].isChecked() is False


def test_a_setting_its_version_lacks_or_has_otherwise_is_not_offered(tab, saved):
    settings = crew_chief_profile.read(saved)
    del settings["use_fahrenheit"]
    settings["frequency_of_gap_ahead_reports"] = 40
    _write(saved, settings)
    tab._look()
    for key in ("use_fahrenheit", "frequency_of_gap_ahead_reports"):
        assert not any(widget.isVisible() for widget in tab._rows[key])
    assert tab._controls["use_metric"].isVisible() and tab.changes() == {}


def test_how_often_it_tells_gaps_needs_the_gaps(tab):
    ahead = tab._controls["frequency_of_gap_ahead_reports"]
    overtaking = tab._controls["frequency_of_overtaking_messages"]
    assert ahead.isEnabled()
    tab._controls["enable_gap_messages"].click()
    assert not ahead.isEnabled() and overtaking.isEnabled()
    tab._controls["enable_gap_messages"].click()
    assert ahead.isEnabled()


def test_it_is_opened_or_brought_to_the_front(tab, program):
    tab._show.click()
    assert program.asked == [None] and tab._message.text() == tr("Opening Crew Chief…")
    assert tab._settings.isEnabled(), "opening it saves nothing"
    program.seen = (True, _WINDOW)
    assert _end(tab, program, Result.OPENED) == ""
    tab._show.click()
    assert program.shown == [_WINDOW] and len(program.asked) == 1
    program.seen = (True, 0)
    tab._show.click()
    assert tab._message.text() == tr(
        "Crew Chief is in the notification area, next to the Windows clock."
    )
    assert program.shown == [_WINDOW] and len(program.asked) == 1

    program.seen = (False, 0)
    tab._show.click()
    assert _end(tab, program, Result.FAILED) == tr("Crew Chief could not be opened.")


def test_a_process_that_does_not_start_is_told(tab, monkeypatch):
    def fail(changes=None, *, preferred=""):
        raise OSError("blocked")

    monkeypatch.setattr(crew_chief, "launch", fail)
    tab._controls["use_metric"].click()
    tab._save.click()
    assert tab._message.text() == tr("Start failed: {error}").format(error="blocked")
    assert tab.changes() == {"use_metric": False} and tab._save.isEnabled()


def test_it_says_whether_the_capture_reaches_it(tab, program):
    closed = tab._state.text()
    assert closed == tr("Crew Chief is closed. It opens when you start a capture.")
    program.seen = (True, _WINDOW)
    tab._look()
    assert tab._state.text() == tr(
        "Crew Chief is open. It gets a copy of OutSim while a capture runs."
    )
    tab._runner.running = True
    tab._look()
    assert tab._state.text() == tr("Crew Chief is open. The capture sends it a copy of OutSim.")


def test_before_its_first_time_there_is_only_the_way_to_open_it(tab, saved, program):
    text = saved.read_text(encoding="utf-8")
    saved.unlink()
    tab._look()
    assert not tab._settings.isVisible() and not tab._save.isVisible()
    assert tab._show.isVisible() and tab._show.isEnabled()
    assert tab._state.text() == tr(
        "Open Crew Chief once. It creates its settings the first time, and then they appear here."
    )
    saved.write_text("half writ", encoding="utf-8")
    tab._look()
    assert tab._state.text() == tr("The settings of Crew Chief cannot be read.")
    assert not tab._settings.isVisible()
    saved.write_text(text, encoding="utf-8")
    tab._look()
    assert tab._settings.isVisible() and tab._save.isVisible()


def test_it_looks_only_while_somebody_is_there_or_something_is_being_done(tab, program):
    assert tab._timer.isActive()
    tab.hide()
    assert not tab._timer.isActive()
    tab.show()
    tab._controls["use_metric"].click()
    tab._save.click()
    tab.hide()
    assert tab._timer.isActive(), "the process has not said how it went"
    _end(tab, program, Result.SAVED)
    assert not tab._timer.isActive()


def test_the_wheel_scrolls_the_page_and_moves_no_slider(tab):
    slider = tab._controls["frequency_of_overtaking_messages"]
    centre = QPointF(slider.rect().center())
    event = QWheelEvent(
        centre,
        slider.mapToGlobal(centre),
        QPoint(),
        QPoint(0, 120),
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
        Qt.ScrollPhase.NoScrollPhase,
        False,
    )
    QApplication.sendEvent(slider, event)
    assert slider.value() == 4 and not event.isAccepted()


def test_the_cards_stack_when_there_is_no_room_for_two_columns(qapp, tab):
    first = tab._controls["enable_spotter"]
    second = tab._controls["use_metric"]
    assert first.mapTo(tab, QPoint()).x() < second.mapTo(tab, QPoint()).x()
    tab.resize(520, 700)
    qapp.processEvents()
    assert first.mapTo(tab, QPoint()).x() == second.mapTo(tab, QPoint()).x()


def test_what_there_is_to_save_stays_by_the_cards_in_a_wide_window(qapp, tab):
    tab.resize(1800, 1000)
    qapp.processEvents()
    ends = [button.mapTo(tab, QPoint(button.width(), 0)).x() for button in (tab._show, tab._save)]
    assert ends[0] < 1500 and abs(ends[0] - ends[1]) < 16


def test_the_tab_is_offered_only_while_it_is_shared_and_found(
    qapp, tmp_path, monkeypatch, saved, program
):
    exe = tmp_path / "CrewChiefV4.exe"
    CaptureSettings(share_crew_chief=True, crew_chief_exe="chosen").save()
    window = MainWindow(tmp_path)
    try:
        window.show()
        tabs = window._center
        button = tabs._modes.button(tabs.indexOf(tabs.crew_chief))
        assert button.isHidden(), "it is not on this PC"
        # Installed while Studio was behind: seen as soon as the user is back.
        monkeypatch.setattr(crew_chief, "find", {"chosen": exe, "": exe}.get)
        qapp.sendEvent(window, QEvent(QEvent.Type.ActivationChange))
        assert button.isVisible()
        button.click()
        assert tabs.currentWidget() is tabs.crew_chief and tabs.crew_chief.isVisible()
        assert tabs.tabBar().isHidden()
        tabs.crew_chief._show.click()
        assert program.copies == [str(exe)], "the copy that was found is the one opened"
        # No longer shared: the tab goes, and Studio with it to the analysis.
        window._capture.apply_settings(CaptureSettings())
        assert button.isHidden() and tabs.currentIndex() == 0
        assert tabs.tabBar().isVisible() and tabs._modes.button(0).isChecked()
        window._capture.apply_settings(CaptureSettings(share_crew_chief=True))
        assert button.isVisible() and tabs.currentIndex() == 0
    finally:
        window.close()
        window.deleteLater()
