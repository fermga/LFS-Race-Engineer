"""The Set-up tab: what the laps show, put into words, and a change saved as a new set-up."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import QObject, Signal

from lfs_telemetry.lfs_paths import settings as app_settings
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets import setup_page
from lfs_telemetry.studio.widgets.setup_page import (
    KEY_FILES,
    KEY_OBJECTIVE,
    MIN_LAPS,
    SetupPage,
    change_value,
    cost_text,
    driver_text,
    evidence_text,
    expected_text,
    garage_place,
    objective_names,
    parameter_name,
    proposed_name,
    setup_files,
)
from lfs_telemetry.telemetry import LapTelemetry
from lfs_telemetry.telemetry import setup_advice as sa
from lfs_telemetry.telemetry.lap import LapFacts
from lfs_telemetry.telemetry.setup_file import read_setup
from tests.studio._live_fixtures import dispose
from tests.test_setup_advice import N, _lap, _on, _progressive, _switch
from tests.test_setup_file import build_setup


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture(autouse=True)
def _own_settings(monkeypatch):
    for key in (KEY_OBJECTIVE, KEY_FILES):
        app_settings().remove(key)
    # No LFS folder unless a test gives one: the user's is never looked at.
    monkeypatch.setattr(setup_page, "lfs_setups_folder", lambda: None)
    yield
    for key in (KEY_OBJECTIVE, KEY_FILES):
        app_settings().remove(key)


class _Laps(QObject):
    """Stands in for the lap set of the tabs: the laps the test gives it."""

    changed = Signal(list)

    def __init__(self) -> None:
        super().__init__()
        self._laps: list[LapTelemetry] = []

    def laps(self) -> list[LapTelemetry]:
        return list(self._laps)

    def give(self, *laps: LapTelemetry) -> None:
        self._laps = list(laps)
        self.changed.emit(self.laps())


def lap(name: str, *, car: str = "XFG", track: str = "BL1", flying: bool = True, **channels):
    """A lap of ``car`` at ``track`` with the channels given (see the adviser's tests)."""
    made = _lap(name, **channels)
    made.__dict__["facts"] = LapFacts(
        kind="lap",
        lap_index=1,
        complete=flying,
        is_race_start=False,
        lap_time_s=100.0,
        lap_time_source=None,
        duration_s=100.0,
        distance_m=3000.0,
        laps=1,
        samples=N,
        start_time_ms=0.0,
        car=car,
        track=track,
    )
    return made


def harsh(name: str = "harsh.csv", **facts) -> LapTelemetry:
    """A brake used as a switch, with the front wheels locked 20 s."""
    return lap(name, brake=_switch((100, 300)), wheel_FL_lockup=_on((100, 300)), **facts)


def clean(name: str = "clean.csv", **facts) -> LapTelemetry:
    return lap(name, brake=_progressive((100, 150)), **facts)


@pytest.fixture
def made(qapp):
    """``(page, laps, signals)`` of a page on screen."""
    laps, signals = _Laps(), SignalBus()
    page = SetupPage(laps, signals)
    page.show()
    try:
        yield page, laps, signals
    finally:
        dispose(page)


@pytest.fixture
def setup_file(tmp_path: Path) -> Path:
    path = tmp_path / "setups" / "XFG_race.set"
    path.parent.mkdir()
    path.write_bytes(build_setup())
    return path


# ---------------------------------------------------------------------------
# The page
# ---------------------------------------------------------------------------


def test_without_laps_it_asks_for_them(made):
    page, _laps, _signals = made
    assert page.cards() == []
    assert page.message_text() == tr(
        "Select the laps of a stint in the Captures panel: three or more of the same car and track."
    )
    assert page.laps_text() == "" and page.warning_text() == ""


def test_what_the_laps_show_becomes_a_card_with_its_figures(made):
    page, laps, _signals = made
    laps.give(harsh("1.csv"), harsh("2.csv"), harsh("3.csv"))
    (card,) = page.cards()
    change = card.advice.change
    assert card.advice.symptom.key == sa.HARSH_BRAKING
    assert card.title_text() == f"{parameter_name(change)}: {change_value(change)}"
    assert card.title_text().endswith(tr("about {pct} % less").format(pct=15))
    captions = [caption for caption, _text in card.lines()]
    assert captions == [
        tr("What the laps show"),
        tr("What it should give"),
        tr("What it costs"),
        tr("In the garage of LFS"),
    ]
    texts = dict(card.lines())
    assert "20.0" in texts[tr("What the laps show")], "the seconds the front wheels were locked"
    assert texts[tr("In the garage of LFS")] == garage_place(change)
    assert card.note_text() == driver_text(card.advice.symptom), "it comes from the pedal"
    assert not card.can_save(), "no set-up file: the value to set is not known"
    assert page.laps_text() == tr("{count} laps · {car} at {track}").format(
        count=3, car="XFG", track="BL1"
    )
    assert page.warning_text() == "" and page.message_text() == ""


def test_with_the_set_up_file_the_change_is_a_value(made, setup_file):
    page, laps, _signals = made
    laps.give(harsh("1.csv"), harsh("2.csv"), harsh("3.csv"))
    page.choose_setup_file(setup_file)
    assert page.setup() is not None and page.setup().brake_strength_nm == pytest.approx(600.0)
    (card,) = page.cards()
    assert card.title_text() == f"{tr('Brake strength')}: 600 → 510 Nm"
    assert card.can_save()


def test_few_laps_are_a_first_look(made):
    page, laps, _signals = made
    laps.give(harsh("1.csv"), harsh("2.csv"))
    assert len(page.cards()) == 1
    assert page.warning_text() == tr(
        "With fewer than {count} laps one odd lap decides: take this as a first look."
    ).format(count=MIN_LAPS)
    laps.give(harsh("1.csv"))
    assert page.laps_text() == tr("1 lap · {car} at {track}").format(car="XFG", track="BL1")


def test_nothing_to_change_says_so_and_names_what_has_something(made):
    page, laps, _signals = made
    laps.give(harsh("1.csv"), harsh("2.csv"), harsh("3.csv"))
    page.set_objective(sa.TOP_SPEED)
    assert page.cards() == []
    names = objective_names()
    assert page.message_text() == (
        tr("The laps show nothing to change for this.")
        + " "
        + tr("They do have something to say about: {others}.").format(
            others=", ".join((names[sa.STABILITY], names[sa.BRAKING]))
        )
    )
    laps.give(clean("1.csv"), clean("2.csv"), clean("3.csv"))
    assert page.message_text() == tr("The laps show nothing to change for this.")


def test_what_is_asked_for_decides_the_cards_and_is_remembered(qapp, made):
    page, laps, signals = made
    spin = {"throttle": _switch((400, 700)), "wheel_FR_wheelspin": _on((400, 460))}
    spin["wheel_FL_wheelspin"] = _on((400, 450))
    laps.give(*(harsh(f"{n}.csv", **spin) for n in range(3)))
    page.set_objective(sa.BRAKING)
    assert [card.advice.symptom.key for card in page.cards()] == [sa.HARSH_BRAKING]
    page.set_objective(sa.TRACTION)
    (card,) = page.cards()
    assert card.advice.symptom.key == sa.HARSH_THROTTLE and card.advice.change is None
    assert card.title_text() == tr("In the pedal, not in the set-up")
    assert [caption for caption, _text in card.lines()] == [tr("What the laps show")]
    assert not card.can_save()
    assert app_settings().value(KEY_OBJECTIVE) == sa.TRACTION

    again = SetupPage(_Laps(), signals)
    try:
        assert again.objective() == sa.TRACTION
    finally:
        dispose(again)


def test_the_page_waits_until_it_is_on_screen(qapp):
    laps = _Laps()
    page = SetupPage(laps, SignalBus())
    try:
        laps.give(harsh("1.csv"), harsh("2.csv"), harsh("3.csv"))
        assert page.cards() == [], "nothing is worked out for a tab nobody looks at"
        page.show()
        assert len(page.cards()) == 1
    finally:
        dispose(page)


# ---------------------------------------------------------------------------
# Which laps count
# ---------------------------------------------------------------------------


def test_the_fixed_reference_lap_is_not_part_of_the_stint(made):
    page, laps, signals = made
    reference = clean("reference.csv")
    signals.set_reference_lap(Path("reference.csv"), announce=False)
    laps.give(reference, harsh("1.csv"), harsh("2.csv"), harsh("3.csv"))
    assert [item.source_path.name for item in page.laps()] == ["1.csv", "2.csv", "3.csv"]
    (card,) = page.cards()
    assert (card.advice.symptom.laps, card.advice.symptom.of) == (3, 3)


def test_laps_that_are_not_whole_flying_laps_are_left_out_when_there_are_some(made):
    page, laps, _signals = made
    laps.give(harsh("out.csv", flying=False), clean("1.csv"), clean("2.csv"), clean("3.csv"))
    assert [item.source_path.name for item in page.laps()] == ["1.csv", "2.csv", "3.csv"]
    assert page.cards() == []
    assert page.laps_text().endswith(
        tr("({count} left out: not whole flying laps)").format(count=1)
    )
    # With nothing else to go by, they are what there is.
    laps.give(harsh("out.csv", flying=False))
    assert len(page.laps()) == 1 and len(page.cards()) == 1


def test_only_the_laps_of_the_first_car_and_track_count(made):
    page, laps, _signals = made
    laps.give(clean("1.csv"), harsh("other.csv", car="FBM"), harsh("there.csv", track="AS1"))
    assert [item.source_path.name for item in page.laps()] == ["1.csv"]
    assert page.cards() == []


# ---------------------------------------------------------------------------
# The set-up files
# ---------------------------------------------------------------------------


def test_the_set_ups_of_a_car_are_those_its_name_starts(tmp_path: Path):
    for name in ("XFG_race.set", "xfg_Wet.SET", "XFG_a.set", "XRG_race.set", "XFG_notes.txt"):
        (tmp_path / name).write_bytes(b"")
    assert [path.name for path in setup_files("XFG", tmp_path)] == [
        "XFG_a.set",
        "XFG_race.set",
        "xfg_Wet.SET",
    ]
    assert setup_files("", tmp_path) == [] and setup_files("XFG", None) == []
    assert setup_files("XFG", tmp_path / "nowhere") == []


def test_the_page_offers_the_set_ups_of_the_car_and_remembers_the_one_chosen(
    qapp, made, setup_file, monkeypatch
):
    page, laps, signals = made
    (setup_file.parent / "XFG_wet.set").write_bytes(build_setup())
    (setup_file.parent / "FBM_race.set").write_bytes(build_setup())
    monkeypatch.setattr(setup_page, "lfs_setups_folder", lambda: setup_file.parent)
    laps.give(harsh("1.csv"), harsh("2.csv"), harsh("3.csv"))
    assert page.file_names() == [tr("Not a file (directions only)"), "race", "wet"]
    assert page.setup() is None

    page.choose_setup_file(setup_file)
    assert json.loads(app_settings().value(KEY_FILES)) == {"XFG": str(setup_file)}

    other = _Laps()
    again = SetupPage(other, signals)
    again.show()
    try:
        other.give(harsh("1.csv"))
        assert again.setup() is not None and again.cards()[0].can_save()
    finally:
        dispose(again)

    page.choose_setup_file(None)
    assert page.setup() is None and not page.cards()[0].can_save()


def test_a_file_that_is_not_a_set_up_is_said_and_not_used(made, tmp_path: Path):
    page, laps, _signals = made
    bad = tmp_path / "XFG_bad.set"
    bad.write_bytes(b"not a set-up")
    laps.give(harsh("1.csv"), harsh("2.csv"), harsh("3.csv"))
    page.choose_setup_file(bad)
    assert page.setup() is None
    assert page.warning_text().startswith(
        tr("That set-up file cannot be read: {error}").format(error="")
    )
    assert not page.cards()[0].can_save()


# ---------------------------------------------------------------------------
# Saving a change
# ---------------------------------------------------------------------------


@pytest.fixture
def ready(made, setup_file):
    """A page with one card that can be saved, and the set-up file it comes from."""
    page, laps, _signals = made
    laps.give(harsh("1.csv"), harsh("2.csv"), harsh("3.csv"))
    page.choose_setup_file(setup_file)
    (card,) = page.cards()
    return page, card, setup_file


def test_the_change_is_saved_as_a_new_set_up_and_the_old_one_stays(ready, monkeypatch):
    page, card, source = ready
    asked: list[Path] = []

    def ask(proposed: Path) -> Path:
        asked.append(proposed)
        return proposed

    monkeypatch.setattr(page, "_ask_save_path", ask)
    saved = page.save_change(card)
    assert asked == [source.with_name("XFG_RE_brake_510.set")] and saved == asked[0]
    assert read_setup(saved).brake_strength_nm == pytest.approx(510.0)
    assert source.read_bytes() == build_setup(), "the set-up it was made from is as it was"
    assert card.status_text() == tr(
        "Saved as {name}. In the garage of LFS choose it in the list of set-ups, drive "
        "the same laps and compare."
    ).format(name="RE_brake_510")


def test_the_button_of_a_card_saves_it(ready, monkeypatch):
    page, card, source = ready
    monkeypatch.setattr(page, "_ask_save_path", lambda proposed: proposed)
    card._save.click()
    assert source.with_name("XFG_RE_brake_510.set").is_file()


@pytest.mark.parametrize(
    ("typed", "written"),
    [
        ("softer", "XFG_softer.set"),
        ("softer.set", "XFG_softer.set"),
        ("xfg_mine.SET", "xfg_mine.SET"),
    ],
)
def test_a_name_gets_the_car_and_the_extension_lfs_needs(ready, monkeypatch, typed, written):
    page, card, source = ready
    monkeypatch.setattr(page, "_ask_save_path", lambda proposed: source.with_name(typed))
    assert page.save_change(card) == source.with_name(written)
    assert source.with_name(written).is_file()


def test_a_set_up_that_exists_is_never_written_over(ready, monkeypatch):
    page, card, source = ready
    monkeypatch.setattr(page, "_ask_save_path", lambda proposed: source)
    assert page.save_change(card) is None
    assert source.read_bytes() == build_setup()
    assert card.status_text() == tr(
        "There is a set-up called {name} already: give this one another name."
    ).format(name="race")


def test_cancelling_saves_nothing(ready, monkeypatch):
    page, card, source = ready
    monkeypatch.setattr(page, "_ask_save_path", lambda proposed: None)
    assert page.save_change(card) is None
    assert sorted(path.name for path in source.parent.iterdir()) == ["XFG_race.set"]
    assert card.status_text() == ""


def test_a_folder_that_cannot_be_written_is_said(ready, monkeypatch):
    page, card, source = ready
    nowhere = source.parent / "missing" / "XFG_x.set"
    monkeypatch.setattr(page, "_ask_save_path", lambda proposed: nowhere)
    assert page.save_change(card) is None
    assert card.status_text().startswith(tr("It could not be saved: {error}").format(error=""))


# ---------------------------------------------------------------------------
# Into words
# ---------------------------------------------------------------------------


def _change(parameter: str, direction: int, now, then, unit: str, step: float) -> sa.Change:
    return sa.Change(parameter, direction, now, then, unit, step)


def test_a_change_reads_from_what_to_what_in_the_units_of_the_garage(qapp):
    assert change_value(_change(sa.BRAKE_STRENGTH, -1, 604.0, 515.0, "Nm", 0.15)) == "604 → 515 Nm"
    assert change_value(_change(sa.STEERING_LOCK, -1, 30.0, 24.0, "°", 0.2)) == "30 → 24°"
    assert change_value(_change(sa.FRONT_ANTI_ROLL, -1, 12.0, 10.8, "kN/m", 0.1)) == (
        "12.0 → 10.8 kN/m"
    )
    assert change_value(_change(sa.FINAL_DRIVE, -1, 3.889, 3.772, "", 0.03)) == "3.89 → 3.77"
    assert change_value(_change(sa.BRAKE_BALANCE, 1, 64.0, 66.0, "%", 2.0)) == "64 → 66 %"


def test_without_the_set_up_a_change_reads_which_way_and_how_far(qapp):
    def said(parameter: str, direction: int, unit: str, step: float) -> str:
        return change_value(_change(parameter, direction, None, None, unit, step))

    assert said(sa.BRAKE_STRENGTH, -1, "Nm", 0.15) == tr("about {pct} % less").format(pct=15)
    assert said(sa.FRONT_ANTI_ROLL, 1, "kN/m", 0.1) == tr("about {pct} % more").format(pct=10)
    assert said(sa.BRAKE_BALANCE, -1, "%", 2.0) == tr("{points} points towards the rear").format(
        points=2
    )
    assert said(sa.BRAKE_BALANCE, 1, "%", 2.0) == tr("{points} points towards the front").format(
        points=2
    )
    assert said(sa.DIFF_POWER_LOCK, 1, "%", 10.0) == tr("{points} points more").format(points=10)
    assert said(sa.DIFF_POWER_LOCK, -1, "%", 10.0) == tr("{points} points less").format(points=10)
    assert said(sa.FINAL_DRIVE, -1, "", 0.03) == tr("about {pct} % lower (longer gears)").format(
        pct=3
    )
    assert said(sa.FINAL_DRIVE, 1, "", 0.03) == tr("about {pct} % higher (shorter gears)").format(
        pct=3
    )


_SYMPTOMS = (
    sa.HARSH_BRAKING,
    sa.FRONT_LOCKS_FIRST,
    sa.REAR_LOCKS_FIRST,
    sa.STEERING_PAST_GRIP,
    sa.UNDERSTEER,
    sa.OVERSTEER,
    sa.ONE_WHEEL_SPIN,
    sa.HARSH_THROTTLE,
    sa.ON_THE_LIMITER,
    sa.SHORT_OF_REVS,
)


@pytest.mark.parametrize("key", _SYMPTOMS)
def test_every_symptom_has_its_sentence_whatever_figures_it_brings(qapp, key):
    bare = evidence_text(sa.Symptom(key, 2, 3, 0.5, {}))
    assert bare and "{" not in bare
    full = evidence_text(sa.Symptom(key, 2, 3, 0.5, {"front_lock_s": 7.25, "limiter_s": 2.5}))
    assert "{" not in full


@pytest.mark.parametrize("key", _SYMPTOMS)
def test_every_change_says_where_it_is_what_it_gives_and_what_it_costs(qapp, key):
    symptom = sa.Symptom(key, 3, 3, 0.5, {}, key in sa._DRIVER_SYMPTOMS)
    change = sa.change_for(symptom, None)
    advice = sa.Advice(symptom, change, 1.0)
    if change is None:
        assert key == sa.HARSH_THROTTLE
        assert expected_text(advice) == "" and cost_text(advice) == ""
        assert driver_text(symptom)
        return
    for text in (
        parameter_name(change),
        garage_place(change),
        change_value(change),
        expected_text(advice),
        cost_text(advice),
    ):
        assert text and "{" not in text
    assert proposed_name(change).startswith("RE_")


def test_the_two_ways_of_a_setting_do_not_read_the_same(qapp):
    def texts(key: str) -> tuple[str, str]:
        symptom = sa.Symptom(key, 3, 3, 0.5, {})
        advice = sa.Advice(symptom, sa.change_for(symptom, None), 1.0)
        return expected_text(advice), cost_text(advice)

    assert texts(sa.FRONT_LOCKS_FIRST) != texts(sa.REAR_LOCKS_FIRST)
    assert texts(sa.ON_THE_LIMITER) != texts(sa.SHORT_OF_REVS)


def test_the_cost_of_more_locking_is_that_of_the_axle_that_has_it(qapp):
    def cost(axle: str) -> str:
        change = sa.Change(sa.DIFF_POWER_LOCK, 1, 30.0, 40.0, "%", 10.0, axle)
        return cost_text(sa.Advice(sa.Symptom(sa.ONE_WHEEL_SPIN, 3, 3, 0.5, {}), change, 1.0))

    assert cost("front") == tr("More understeer on the power: the front pulls straight on.")
    assert cost("rear") == tr("A sharper slide when the rear lets go on the power.")
    assert len({cost("front"), cost("rear"), cost("")}) == 3


def test_laps_without_wheel_data_are_said_to_be_so(made):
    page, laps, _signals = made
    bare = [lap(f"{n}.csv", brake=_switch((100, 300))) for n in range(3)]
    laps.give(*bare)
    assert page.cards() == []
    assert page.warning_text() == tr(
        "These laps say nothing of the tyres (they were recorded without the wheel data "
        "of OutSim): only the gearing can be read from them."
    )
    laps.give(harsh("1.csv"), harsh("2.csv"), harsh("3.csv"))
    assert page.warning_text() == ""


def test_the_figures_of_a_card_are_shares_and_seconds(made):
    page, laps, _signals = made
    laps.give(harsh("1.csv"), harsh("2.csv"), harsh("3.csv"))
    shown = dict(page.cards()[0].lines())[tr("What the laps show")]
    assert "100 %" in shown and "20.0 s" in shown  # all the braking, 20 s of it


def test_the_name_proposed_tells_the_change_in_the_garage(qapp):
    assert proposed_name(_change(sa.BRAKE_STRENGTH, -1, 604.0, 515.0, "Nm", 0.15)) == (
        "RE_brake_515"
    )
    assert proposed_name(_change(sa.FINAL_DRIVE, -1, 3.889, 3.772, "", 0.03)) == "RE_final_377"
    assert proposed_name(_change(sa.FRONT_ANTI_ROLL, -1, 12.0, 10.8, "kN/m", 0.1)) == (
        "RE_fbar_108"
    )
    assert proposed_name(_change(sa.DIFF_POWER_LOCK, 1, None, None, "%", 10.0)) == "RE_diff"


# ---------------------------------------------------------------------------
# In the window
# ---------------------------------------------------------------------------


def test_the_tab_comes_after_the_pages_that_answer_a_question(qapp, tmp_path: Path):
    from lfs_telemetry.studio.main_window import MainWindow

    captures = tmp_path / "captures"
    captures.mkdir()
    window = MainWindow(captures)
    try:
        tabs = window._center
        names = [tabs.tabText(i) for i in range(tabs.count())]
        assert names.index(tr("Set-up")) == names.index(tr("Engine")) + 1
        assert tabs.widget(names.index(tr("Set-up"))) is tabs.setup
    finally:
        window.close()
