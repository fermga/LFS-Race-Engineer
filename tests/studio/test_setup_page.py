"""The Set-up tab: a set-up file in, what the laps show, and one proposed set-up out as a file."""

from __future__ import annotations

import dataclasses
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import QMimeData, QObject, QUrl, Signal

from lfs_telemetry import user_dirs
from lfs_telemetry.lfs_paths import settings as app_settings
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.widgets import setup_page
from lfs_telemetry.studio.widgets.braking_panel import FRONT, REAR, figure_lines
from lfs_telemetry.studio.widgets.setup_page import (
    KEY_DEVELOPMENT,
    KEY_FILES,
    KEY_SAVE_DIR,
    MIN_LAPS,
    STINT_LAPS,
    SetupPage,
    calibration_about,
    calibration_title,
    calibrations_done,
    change_value,
    cost_text,
    default_save_folder,
    driver_text,
    evidence_text,
    expected_text,
    garage_place,
    pace_text,
    parameter_name,
    proposed_file_name,
    remember_setup,
    remembered_setup,
)
from lfs_telemetry.telemetry import LapTelemetry
from lfs_telemetry.telemetry import setup_advice as sa
from lfs_telemetry.telemetry.braking import (
    BrakeBalance,
    GripByLoad,
    balance_brakes,
    review_braking,
    size_brakes,
)
from lfs_telemetry.telemetry.gearing import review_gears
from lfs_telemetry.telemetry.lap import LapFacts
from lfs_telemetry.telemetry.setup_file import read_setup, with_values, write_setup
from tests.studio._live_fixtures import dispose
from tests.telemetry.test_braking import load_lap, sized_lap
from tests.telemetry.test_gearing import engine_lap
from tests.test_setup_advice import G, N, _lap, _on, _progressive, _switch
from tests.test_setup_file import build_setup


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture(autouse=True)
def _own_settings():
    for key in (KEY_FILES, KEY_SAVE_DIR, KEY_DEVELOPMENT):
        app_settings().remove(key)
    yield
    for key in (KEY_FILES, KEY_SAVE_DIR, KEY_DEVELOPMENT):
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


def wayward(name: str) -> LapTelemetry:
    """A lap that asks for less brake force and a softer rear bar, and has a pedal to mind."""
    return lap(
        name,
        brake=_switch((100, 300)),
        wheel_FL_lockup=_on((100, 300)),
        accel_lat_mps2=_on((400, 600)) * 0.9 * G,
        slip_angle_balance_rad=np.full(N, -0.06),  # the rear slips more
        wheel_RL_sliding=_on((450, 500)),
        throttle=_switch((600, 900)),
        wheel_FR_wheelspin=_on((600, 660)),
        wheel_FL_wheelspin=_on((600, 650)),
    )


def clean(name: str = "clean.csv", **facts) -> LapTelemetry:
    return lap(name, brake=_progressive((100, 150)), **facts)


def loose(name: str) -> LapTelemetry:
    """A lap whose rear slides in the corners, and nothing else."""
    return lap(
        name,
        accel_lat_mps2=_on((400, 600)) * 0.9 * G,
        slip_angle_balance_rad=np.full(N, -0.06),
        wheel_RL_sliding=_on((450, 500)),
    )


def on_disk(made: LapTelemetry, when: float, lap_time_s: float = 100.0) -> LapTelemetry:
    """``made`` with its file written at ``when`` (seconds of the clock) and that lap time."""
    path = Path(made.source_path)
    path.write_text("lap", encoding="utf-8")
    os.utime(path, (when, when))
    made.__dict__["facts"] = dataclasses.replace(made.facts, lap_time_s=lap_time_s)
    return made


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
    """A set-up file the driver has somewhere (600 Nm of brake, rear bar of 8 kN/m)."""
    path = tmp_path / "mine" / "XFG_race.set"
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
    assert page.file_text() == tr("none given") and not page.can_save()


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
    shown = texts[tr("What the laps show")]
    assert "100 %" in shown and "20.0 s" in shown  # all the braking, 20 s of it
    assert texts[tr("In the garage of LFS")] == garage_place(change)
    assert card.note_text() == driver_text(card.advice.symptom), "it comes from the pedal"
    assert page.laps_text() == tr("{count} laps · {car} at {track}").format(
        count=3, car="XFG", track="BL1"
    )
    assert page.warning_text() == "" and page.message_text() == ""


def test_everything_the_laps_show_is_on_the_page_each_thing_at_its_calibration(made):
    # No aim to choose: nothing the laps show is left out. But a change moves what
    # the next one is read from, so only the first calibration is proposed now.
    page, laps, _signals = made
    laps.give(wayward("1.csv"), wayward("2.csv"), wayward("3.csv"))
    assert page.calibration() == sa.BASE
    assert [card.advice.symptom.key for card in page.cards()] == [sa.HARSH_BRAKING]
    softer_rear, pedal = page.later_cards()
    assert softer_rear.advice.symptom.key == sa.OVERSTEER
    assert softer_rear.left_for_text() == tr(
        "Left for calibration {step} ({name}): it is read again from the laps driven with the "
        "set-up of this one, which may change it."
    ).format(step=2, name=tr("Handling balance"))
    assert not softer_rear.can_include(), "it is not part of the set-up of this calibration"
    assert pedal.advice.symptom.key == sa.HARSH_THROTTLE and pedal.advice.change is None
    assert pedal.title_text() == tr("In the pedal, not in the set-up")
    assert [caption for caption, _text in pedal.lines()] == [tr("What the laps show")]
    assert not pedal.can_include()


def test_the_page_says_which_calibration_it_is_at_and_what_it_waits_for(made, setup_file):
    page, laps, _signals = made
    assert page.calibration() == sa.BASE and not page.is_finished()
    assert page.steps_text() == [
        f"1 · {tr('Base')}",
        f"2 · {tr('Handling balance')}",
        f"3 · {tr('Final trim')}",
    ]
    assert page.ask_text() == f"{calibration_title(1)}. " + tr(
        "Drive {laps} flying laps with your set-up, select them in the Captures panel and "
        "give its file."
    ).format(laps=STINT_LAPS)

    # With the file given and no laps yet, it asks for the stint by the name of the file.
    page.choose_setup_file(setup_file)
    assert page.ask_text().endswith(
        tr("Drive {laps} flying laps with {name} and select them in the Captures panel.").format(
            laps=STINT_LAPS, name="XFG_race.set"
        )
    )
    laps.give(harsh("1.csv"), harsh("2.csv"), harsh("3.csv"))
    assert page.ask_text() == f"{calibration_title(1)}: {calibration_about(1)}. " + tr(
        "Save the proposed set-up, drive {laps} flying laps with it and select them here: "
        "the next calibration is read from them."
    ).format(laps=STINT_LAPS)
    page.choose_setup_file(None)
    assert page.ask_text().endswith(tr("Give the set-up file these laps were driven with."))


def test_a_calibration_with_nothing_to_change_is_gone_past_on_the_same_laps(made, setup_file):
    page, laps, _signals = made
    laps.give(loose("1.csv"), loose("2.csv"), loose("3.csv"))
    page.choose_setup_file(setup_file)
    assert page.calibration() == sa.BALANCE
    assert page.steps_text()[0] == f"✓ 1 · {tr('Base')}"
    assert tr("Nothing to change on these laps in: {names}.").format(names=tr("Base")) in (
        page.ask_text()
    )
    (card,) = page.cards()
    assert card.advice.change.parameter == sa.REAR_ANTI_ROLL and page.later_cards() == []


def test_few_laps_are_a_first_look(made):
    page, laps, _signals = made
    laps.give(harsh("1.csv"), harsh("2.csv"))
    assert len(page.cards()) == 1
    assert page.warning_text() == tr(
        "With fewer than {count} laps one odd lap decides: take this as a first look."
    ).format(count=MIN_LAPS)
    laps.give(harsh("1.csv"))
    assert page.laps_text() == tr("1 lap · {car} at {track}").format(car="XFG", track="BL1")


def test_laps_with_nothing_to_put_right_say_the_set_up_is_a_sound_base(made, setup_file):
    page, laps, _signals = made
    laps.give(clean("1.csv"), clean("2.csv"), clean("3.csv"))
    page.choose_setup_file(setup_file)
    assert page.cards() == []
    assert page.message_text() == tr(
        "The laps show nothing to put right: as far as these rules can read, the set-up is "
        "a sound base for the way these laps were driven."
    )
    assert not page.can_save()
    assert page.proposal_text() == tr("Nothing to change: the set-up proposed is the one you gave.")
    assert page.is_finished() and page.calibration() == sa.FINAL
    assert all(said.startswith("✓ ") for said in page.steps_text())
    assert page.ask_text() == tr(
        "The three calibrations ask for nothing more on these laps: this set-up is your base. "
        "From here it is taken further to your own driving."
    )


def test_laps_without_wheel_data_are_said_to_be_so(made):
    page, laps, _signals = made
    laps.give(*(lap(f"{n}.csv", brake=_switch((100, 300))) for n in range(3)))
    assert page.cards() == []
    assert page.warning_text() == tr(
        "These laps say nothing of the tyres (they were recorded without the wheel data "
        "of OutSim): only the gearing can be read from them."
    )
    laps.give(harsh("1.csv"), harsh("2.csv"), harsh("3.csv"))
    assert page.warning_text() == ""


def geared(name: str, scale: float, factors: dict[int, float] | None = None) -> LapTelemetry:
    """A lap that says what its engine and its gears do (see the tests of the gearing)."""
    made = engine_lap(scale, name=name, factors=factors)
    made.__dict__["facts"] = lap(name).facts
    return made


def test_the_page_says_what_the_gears_make_of_the_engine_changed_or_not(made, setup_file):
    page, laps, _signals = made
    long = [geared(f"{n}.csv", 0.9) for n in range(3)]
    laps.give(*long)
    page.choose_setup_file(setup_file)
    review = review_gears(long)
    said = tr(
        "Gearbox: at full throttle the gears keep {pct:.1f} % of the engine's peak power on "
        "tap, and at the top speed of the lap ({kmh:.0f} km/h) the engine has {top:.0f} % of "
        "it in top gear."
    ).format(pct=review.power_pct, kmh=3.6 * review.top_speed_ms, top=review.top_power_pct)
    assert page.gearing_text() == said, "there is something to change: the entry says the rest"
    (card,) = page.cards()
    assert card.advice.symptom.key == sa.GEARING
    assert f"{review.best_power_pct:.1f} %" in dict(card.lines())[tr("What the laps show")]
    assert card.title_text().startswith(f"{tr('Gear ratios')}: ")
    assert (
        tr("{gear} {now} → {then}").format(gear=tr("First"), now="3.190", then="")
        in card.title_text()
    )
    assert card.can_include() and page.can_save()

    right = [geared(f"{n}.csv", 0.9, review.factors) for n in range(3)]
    laps.give(*right)
    assert page.cards() == []
    left = review_gears(right)
    assert page.gearing_text().endswith(
        tr(
            "The most other gears would keep is {best:.1f} %: too little to show in the lap time."
        ).format(best=left.best_power_pct)
    )
    # Laps that do not carry the engine say nothing of the gears.
    laps.give(harsh("1.csv"), harsh("2.csv"), harsh("3.csv"))
    assert page.gearing_text() == ""


def test_the_page_draws_how_the_car_brakes_on_its_tyres(made):
    page, laps, _signals = made
    stint = [sized_lap(1.05, 0.30) for _ in range(3)]
    for index, one in enumerate(stint):
        one.__dict__["facts"] = lap(f"{index}.csv").facts
    laps.give(*stint)
    panel = page.braking_panel()
    assert panel is not None
    review = review_braking(stint)
    sizing = size_brakes(stint, review)
    # The curve of each axle as LFS showed it, with where it peaks...
    for axle, curve in ((FRONT, review.front_curve), (REAR, review.rear_curve)):
        slips, grips = panel.chart(axle).points()
        assert slips == pytest.approx([100 * slip for slip in curve.slip])
        assert grips == pytest.approx(list(curve.grip))
        assert panel.chart(axle).marks()["peak_slip"] == pytest.approx(100 * curve.peak_slip)
    # ...what the pedal at its end asks of it now, and what it would with the brakes sized.
    front = panel.chart(FRONT).marks()
    assert front["sized"] == pytest.approx(sizing.front_aim)
    assert front["now"] > front["peak_grip"], "the pedal at its end locks the front wheels"
    assert panel.chart(REAR).marks()["sized"] == pytest.approx(sizing.rear_aim)
    # Under each chart, where the axle spends the hard braking.
    hard = review.hard.rear
    assert panel.chart(REAR).shares() == pytest.approx(
        (hard.under_pct, hard.at_peak_pct, hard.past_pct, hard.locked_pct)
    )
    assert f"{review.rear_curve.locked_grip:.2f}" in panel.chart(REAR).caption()
    # And beside them the figures of the sizing.
    assert panel.lines() == figure_lines(review, sizing, balance_brakes(stint))
    assert f"{sizing.full_pedal_g:.2f} g" in panel.lines()[0]
    assert f"{sizing.best_g:.2f} g" in panel.lines()[0]
    # The change of the sizing is on the page.
    assert {card.advice.symptom.key for card in page.cards()} == {sa.BRAKES_PAST_GRIP}
    # Laps without the wheels of OutSim say nothing of the braking.
    laps.give(harsh("1.csv"), harsh("2.csv"), harsh("3.csv"))
    assert page.braking_panel() is None


def test_the_page_says_the_brake_balance_that_evens_the_axles(made, setup_file):
    """Tyres that hold both axles as near their limit with 74 % of the braking in front,
    and brakes that give them 80 %."""
    page, laps, _signals = made
    stint = [load_lap(front_share=0.80) for _ in range(3)]
    for index, one in enumerate(stint):
        one.__dict__["facts"] = lap(f"{index}.csv").facts
    laps.give(*stint)
    page.choose_setup_file(setup_file)  # 64 % to the front
    balance = balance_brakes(stint)
    (card,) = page.cards()
    assert card.advice.symptom.key == sa.BRAKE_BALANCE_OFF
    change = card.advice.change
    assert (change.current, change.target) == (64.0, 58.0)
    assert card.title_text() == f"{parameter_name(change)}: {change_value(change)}"
    said = dict(card.lines())[tr("What the laps show")]
    assert "80 %" in said and "74 %" in said and "20.0 s" in said
    assert said.endswith(
        tr(
            "As they are, the front tyres reach their limit first and the rear ones are "
            "left with grip to spare."
        )
    )
    # The other way, and with the rear tyres past their grip: the balance of the set-up.
    for one in stint:
        frame = one._enriched_cache
        sliding = np.where(frame["brake"] > 0.0, 0.5, 0.0)
        one._enriched_cache = frame.assign(wheel_RL_slip_ratio=sliding, wheel_RR_slip_ratio=sliding)
    laps.give(*stint)
    (card,) = page.cards()
    assert (card.advice.change.current, card.advice.change.target) == (64.0, 74.0)
    said = dict(card.lines())[tr("What the laps show")]
    assert "100 %" in said and "64 % " in said and "74 %" in said
    assert said.endswith(
        tr(
            "As they are, the rear tyres reach their limit first: a car whose rear wheels "
            "lock first turns round."
        )
    )
    # These laps do not show the curve of their tyres: nothing is drawn of the braking.
    assert balance is not None and review_braking(stint) is None
    assert page.braking_panel() is None


def test_the_figures_of_the_braking_say_the_even_balance_and_what_qualifying_can_take(qapp):
    review = review_braking([sized_lap(1.05, 0.30) for _ in range(3)])
    line = GripByLoad(1.8, 0.05, 6)
    balance = BrakeBalance(
        71.6, 76.4, 4.5, line, line, used_pct=72.0, front_past_pct=1.0, rear_past_pct=17.0
    )
    lines = figure_lines(review, None, balance)
    assert lines[0] == tr(
        "Brake balance: in the hard braking in a straight line the front tyres make "
        "{now:.0f} % of the force. With the load each wheel carries there, both axles "
        "are as near their limit with {even:.0f} %."
    ).format(now=71.6, even=76.4)
    assert "72 %" in lines[0] and "76 %" in lines[0]
    assert "17 %" in lines[1] and "1 %" in lines[1], "how long each axle is past its grip"
    without = figure_lines(review, None)
    assert without == lines[2:], "laps that do not say the split leave those lines out"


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
    signals.set_reference_lap(Path("reference.csv"), announce=False)
    laps.give(clean("reference.csv"), harsh("1.csv"), harsh("2.csv"), harsh("3.csv"))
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
# The set-up file the driver gives
# ---------------------------------------------------------------------------


def test_the_application_looks_for_no_set_up_by_itself():
    # Nothing in the page knows where the game is: the file is the one given.
    source = Path(setup_page.__file__).read_text(encoding="utf-8")
    for name in ("get_lfs_dir", "autodetect", "lfs_exe", "iterdir", "glob("):
        assert name not in source, name


def test_without_the_file_a_change_is_a_direction_and_nothing_can_be_saved(made):
    page, laps, _signals = made
    laps.give(harsh("1.csv"), harsh("2.csv"), harsh("3.csv"))
    (card,) = page.cards()
    assert not card.can_include() and not card.is_included()
    assert not page.can_save()
    assert page.proposal_text() == tr(
        "Give the set-up file of these laps and you get back a file with the set-up proposed."
    )


def test_with_the_file_given_the_change_is_a_value(made, setup_file):
    page, laps, _signals = made
    laps.give(harsh("1.csv"), harsh("2.csv"), harsh("3.csv"))
    page.choose_setup_file(setup_file)
    assert page.setup_file() == setup_file and page.file_text() == "XFG_race.set"
    assert page.setup().brake_strength_nm == pytest.approx(600.0)
    (card,) = page.cards()
    assert card.title_text() == f"{tr('Max per wheel')}: 600 Nm → 510 Nm"
    assert card.can_include() and card.is_included()
    assert page.can_save()


def test_the_file_given_is_remembered_for_its_car_and_can_be_removed(qapp, made, setup_file):
    page, laps, signals = made
    laps.give(harsh("1.csv"), harsh("2.csv"), harsh("3.csv"))
    page.choose_setup_file(setup_file)
    assert json.loads(app_settings().value(KEY_FILES)) == {"XFG": str(setup_file)}

    other = _Laps()
    again = SetupPage(other, signals)
    again.show()
    try:
        other.give(harsh("1.csv"))
        assert again.setup_file() == setup_file and again.cards()[0].can_include()
        other.give(harsh("f.csv", car="FBM"))
        assert again.setup_file() is None, "the set-up of one car is not that of another"
    finally:
        dispose(again)

    page._remove.click()
    assert page.setup_file() is None and page.setup() is None
    assert json.loads(app_settings().value(KEY_FILES)) == {}
    assert not page.cards()[0].can_include()


def test_a_file_given_before_any_lap_is_kept_for_the_laps_that_come(made, setup_file):
    page, laps, _signals = made
    page.choose_setup_file(setup_file)
    assert page.setup_file() == setup_file
    laps.give(harsh("1.csv"), harsh("2.csv"), harsh("3.csv"))
    assert page.setup_file() == setup_file and page.can_save()
    assert json.loads(app_settings().value(KEY_FILES)) == {"XFG": str(setup_file)}


def test_a_set_up_file_can_be_dropped_on_the_page(made, setup_file, tmp_path: Path):
    page, laps, _signals = made
    laps.give(harsh("1.csv"), harsh("2.csv"), harsh("3.csv"))

    def dragged(*paths: Path) -> QMimeData:
        mime = QMimeData()
        mime.setUrls([QUrl.fromLocalFile(str(path)) for path in paths])
        return mime

    assert page._dropped_setup(dragged(setup_file)) == setup_file
    assert page._dropped_setup(dragged(tmp_path / "lap.csv")) is None
    assert page._dropped_setup(dragged(setup_file, setup_file)) is None, "one file, not a pile"
    assert page._dropped_setup(QMimeData()) is None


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
    assert not page.can_save()


def test_a_set_up_named_for_another_car_is_pointed_out(made, tmp_path: Path):
    page, laps, _signals = made
    other = tmp_path / "FBM_race.set"
    other.write_bytes(build_setup())
    laps.give(harsh("1.csv"), harsh("2.csv"), harsh("3.csv"))
    page.choose_setup_file(other)
    assert page.warning_text() == tr(
        "That set-up file is named for the {other} and the laps are of the {car}: check "
        "that it is the right one."
    ).format(other="FBM", car="XFG")
    # A file with no car in its name says nothing about it.
    plain = tmp_path / "race.set"
    plain.write_bytes(build_setup())
    page.choose_setup_file(plain)
    assert page.warning_text() == ""


# ---------------------------------------------------------------------------
# The set-up proposed
# ---------------------------------------------------------------------------


@pytest.fixture
def ready(made, setup_file, tmp_path: Path, monkeypatch):
    """A page with a set-up given and two changes to make; saving goes where the test says."""
    page, laps, _signals = made
    laps.give(wayward("1.csv"), wayward("2.csv"), wayward("3.csv"))
    page.choose_setup_file(setup_file)
    out = tmp_path / "out"
    out.mkdir()
    monkeypatch.setattr(user_dirs, "home_override", lambda: tmp_path / "home")
    asked: list[Path] = []

    def ask(proposed: Path) -> Path:
        asked.append(proposed)
        return out / proposed.name

    monkeypatch.setattr(page, "_ask_save_path", ask)
    return page, setup_file, out, asked


def test_the_proposed_set_up_is_the_one_given_with_the_changes_of_the_calibration(ready):
    page, source, out, _asked = ready
    assert [c.parameter for c in page.proposed_changes()] == [sa.BRAKE_STRENGTH]
    assert page.proposal_text() == tr("The proposed set-up: yours with {changes}.").format(
        changes=f"{tr('Max per wheel')} 600 Nm → 510 Nm"
    )
    saved = page.save_proposal()
    assert saved == out / "XFG_race_RE1.set"
    proposed, given = read_setup(saved), read_setup(source)
    assert proposed.brake_strength_nm == pytest.approx(510.0)
    # Everything else is the set-up given: the rear bar waits for its calibration.
    assert proposed.rear.anti_roll_n_per_m == given.rear.anti_roll_n_per_m
    assert proposed.front.anti_roll_n_per_m == given.front.anti_roll_n_per_m
    assert proposed.steering_lock_deg == given.steering_lock_deg
    assert proposed.gears() == given.gears()
    assert source.read_bytes() == build_setup(), "the file given is as it was"
    assert page.status_text() == tr(
        "Saved: {path}. Copy it to data\\setups of your LFS folder, choose it in the garage "
        "and drive {laps} flying laps with it: they are read with this file, which is now the "
        "one given."
    ).format(path=saved, laps=STINT_LAPS)
    # The work goes on with the set-up saved, at the calibration that follows.
    assert page.setup_file() == saved and calibrations_done(saved) == 1
    assert page.calibration() == sa.BALANCE


def test_the_work_goes_on_with_the_set_up_saved_and_waits_for_its_stint(
    made, setup_file, tmp_path: Path, monkeypatch
):
    page, laps, _signals = made
    now = time.time()
    first = [on_disk(wayward(str(tmp_path / f"a{n}.csv")), now - 600.0) for n in range(3)]
    laps.give(*first)
    page.choose_setup_file(setup_file)
    monkeypatch.setattr(page, "_ask_save_path", lambda proposed: tmp_path / proposed.name)
    saved = page.save_proposal()
    assert saved == tmp_path / "XFG_race_RE1.set" and page.setup_file() == saved

    # The laps on show were recorded before it was saved: they are not its stint.
    assert page.calibration() == sa.BALANCE and page.cards() == [] and not page.can_save()
    assert page.message_text() == tr(
        "{name} was saved after these laps were recorded: they were not driven with it. Put "
        "it in LFS (copy it to data\\setups of your LFS folder and choose it in the garage), "
        "drive {laps} flying laps with it and select them here."
    ).format(name=saved.name, laps=STINT_LAPS)
    assert page.ask_text() == f"{calibration_title(2)}. " + tr(
        "It is waiting for its stint: {laps} flying laps driven with {name}."
    ).format(laps=STINT_LAPS, name=saved.name)
    assert page.pace_text() == "" and page.steps_text()[0].startswith("✓ ")

    # The stint driven with it: read for the second calibration, and compared.
    second = [on_disk(loose(str(tmp_path / f"b{n}.csv")), now + 600.0, 99.6) for n in range(3)]
    laps.give(*second)
    assert page.calibration() == sa.BALANCE and page.message_text() == ""
    assert [card.advice.change.parameter for card in page.cards()] == [sa.REAR_ANTI_ROLL]
    assert page.pace_text() == pace_text(99.6, 100.0)
    assert "0.40" in page.pace_text() and page.pace_text() != pace_text(100.4, 100.0)
    again = page.save_proposal()
    assert again == tmp_path / "XFG_race_RE2.set" and calibrations_done(again) == 2
    assert read_setup(again).brake_strength_nm == pytest.approx(510.0), "what was done stays"
    assert read_setup(again).rear.anti_roll_n_per_m == pytest.approx(7200.0)


def test_two_stints_at_the_same_pace_are_said_to_be_so(qapp):
    same = pace_text(100.02, 100.0)
    assert same == tr(
        "These laps average {now}; the stint this set-up was read from, {before}: the same, "
        "to within what laps vary."
    ).format(now="1:40.020", before="1:40.000")
    assert pace_text(100.3, 100.0).endswith(
        tr(
            "These laps average {now}; the stint this set-up was read from, {before}: {gap} s "
            "a lap slower."
        ).format(now="1:40.300", before="1:40.000", gap="0.30")
    )


def test_a_set_up_is_known_by_its_content_and_failing_that_by_its_name(qapp, tmp_path: Path):
    saved = tmp_path / "XFG_x.set"
    saved.write_bytes(build_setup())
    assert calibrations_done(saved) == 0 and remembered_setup(saved) is None
    remember_setup(saved, 2, 99.1)
    copied = tmp_path / "XFG_whatever it is called now.set"
    copied.write_bytes(saved.read_bytes())
    assert calibrations_done(copied) == 2 and remembered_setup(copied)["mean_s"] == 99.1
    # Changed in the garage since: no longer the file saved, but its name still says.
    touched = tmp_path / "XFG_race_RE1.set"
    write_setup(touched, with_values(read_setup(saved), brake_balance_front_pct=70))
    assert remembered_setup(touched) is None and calibrations_done(touched) == 1
    assert calibrations_done(tmp_path / "XFG_gone_RE3b.set") == 3
    assert calibrations_done(tmp_path / "XFG_RE.set") == 0, "no calibration in the name"
    remember_setup(tmp_path / "missing.set", 1, None)  # nothing to know it by: not kept
    assert json.loads(str(app_settings().value(KEY_DEVELOPMENT))).keys() == {
        next(iter(json.loads(str(app_settings().value(KEY_DEVELOPMENT)))))
    }


def test_laps_driven_with_other_gears_than_those_of_the_file_are_pointed_out(
    made, setup_file, tmp_path: Path
):
    page, laps, _signals = made
    said = tr(
        "The gears of these laps are not spaced like the ones in this file: they look driven "
        "with another set-up. Give the file they were driven with."
    )
    laps.give(*(geared(f"{n}.csv", 1.0) for n in range(3)))
    page.choose_setup_file(setup_file)
    assert said in page.warning_text()
    # A file with the gears of the laps (whatever its final drive) is taken as theirs.
    theirs = tmp_path / "XFG_theirs.set"
    ratios = {1: 3.0, 2: 2.0, 3: 1.5, 4: 1.2}
    write_setup(theirs, with_values(read_setup(setup_file), gear_ratios=ratios))
    page.choose_setup_file(theirs)
    assert said not in page.warning_text()
    # Laps that say nothing of their gears are not judged.
    laps.give(harsh("1.csv"), harsh("2.csv"), harsh("3.csv"))
    page.choose_setup_file(setup_file)
    assert page.warning_text() == ""


def test_it_is_offered_in_the_applications_own_folder_not_beside_the_file_given(ready):
    page, source, out, asked = ready
    page.save_proposal()
    (offered,) = asked
    assert offered == user_dirs.setups_dir() / "XFG_race_RE1.set"
    assert offered.parent != source.parent
    # The folder it went to is the one offered next time, for the calibration that follows.
    assert default_save_folder() == out
    asked.clear()
    page.save_proposal()
    assert asked == [out / "XFG_race_RE2.set"]


def test_a_change_that_is_unticked_stays_out_of_the_file(ready):
    page, _source, _out, _asked = ready
    (less_brake,) = page.cards()
    less_brake.set_included(False)
    assert page.proposed_changes() == []
    assert not page.can_save() and page.save_proposal() is None
    assert page.proposal_text() == tr("Nothing is ticked to go into the proposed set-up.")
    less_brake.set_included(True)
    assert read_setup(page.save_proposal()).brake_strength_nm == pytest.approx(510.0)

    # At the calibration that follows there are two changes: the one unticked stays out.
    less_brake, _softer_rear = page.cards()
    less_brake.set_included(False)
    assert page.status_text() == "", "what was said of the file saved before is no longer so"
    assert [c.parameter for c in page.proposed_changes()] == [sa.REAR_ANTI_ROLL]
    proposed = read_setup(page.save_proposal())
    assert proposed.brake_strength_nm == pytest.approx(510.0)
    assert proposed.rear.anti_roll_n_per_m == pytest.approx(7200.0)


def test_the_button_saves_the_proposal(ready):
    page, _source, out, _asked = ready
    page._save.click()
    assert (out / "XFG_race_RE1.set").is_file()


@pytest.mark.parametrize(
    ("typed", "written"),
    [
        ("softer", "XFG_softer.set"),
        ("softer.set", "XFG_softer.set"),
        ("xfg_mine.SET", "xfg_mine.SET"),
    ],
)
def test_a_name_gets_the_car_and_the_extension_lfs_needs(ready, monkeypatch, typed, written):
    page, _source, out, _asked = ready
    monkeypatch.setattr(page, "_ask_save_path", lambda proposed: out / typed)
    assert page.save_proposal() == out / written
    assert (out / written).is_file()


def test_a_file_that_exists_is_never_written_over(ready, monkeypatch):
    page, source, _out, _asked = ready
    monkeypatch.setattr(page, "_ask_save_path", lambda proposed: source)
    assert page.save_proposal() is None
    assert source.read_bytes() == build_setup()
    assert page.status_text() == tr(
        "There is a file called {name} there already: give this one another name."
    ).format(name="XFG_race.set")


def test_cancelling_saves_nothing(ready, monkeypatch):
    page, _source, out, _asked = ready
    monkeypatch.setattr(page, "_ask_save_path", lambda proposed: None)
    assert page.save_proposal() is None
    assert list(out.iterdir()) == [] and page.status_text() == ""


def test_a_folder_that_cannot_be_written_is_said(ready, monkeypatch):
    page, _source, out, _asked = ready
    monkeypatch.setattr(page, "_ask_save_path", lambda proposed: out / "missing" / "XFG_x.set")
    assert page.save_proposal() is None
    assert page.status_text().startswith(tr("It could not be saved: {error}").format(error=""))


def test_the_name_offered_says_the_calibration_the_set_up_came_out_of(qapp):
    assert proposed_file_name("XFG", Path("XFG_race.set"), 1) == "XFG_race_RE1.set"
    assert proposed_file_name("XFG", Path("XFG_race_RE1.set"), 2) == "XFG_race_RE2.set"
    assert proposed_file_name("XFG", Path("XFG_race_RE2.set"), 3) == "XFG_race_RE3.set"
    # The last calibration read again counts on with a letter.
    assert proposed_file_name("XFG", Path("XFG_race_RE3.set"), 3) == "XFG_race_RE3b.set"
    assert proposed_file_name("XFG", Path("XFG_race_RE3b.set"), 3) == "XFG_race_RE3c.set"
    # A calibration gone past leaves no file of its own.
    assert proposed_file_name("XFG", Path("XFG_race.set"), 2) == "XFG_race_RE2.set"
    assert proposed_file_name("XFG", Path("my set-up.set"), 1) == "XFG_my set-up_RE1.set"
    assert proposed_file_name("", Path("loose.set"), 1) == "loose_RE1.set"


def test_the_folder_offered_is_the_applications_until_another_is_used(tmp_path, monkeypatch):
    monkeypatch.setattr(user_dirs, "home_override", lambda: tmp_path / "home")
    assert default_save_folder() == tmp_path / "home" / "setups"
    app_settings().setValue(KEY_SAVE_DIR, str(tmp_path / "gone"))
    assert default_save_folder() == tmp_path / "home" / "setups", "a folder no longer there"
    app_settings().setValue(KEY_SAVE_DIR, str(tmp_path))
    assert default_save_folder() == tmp_path


# ---------------------------------------------------------------------------
# Into words
# ---------------------------------------------------------------------------


def _change(parameter: str, direction: int, now, then, unit: str, step: float) -> sa.Change:
    return sa.Change(parameter, direction, now, then, unit, step)


def test_a_change_reads_from_what_to_what_in_the_units_of_the_garage(qapp):
    assert change_value(_change(sa.BRAKE_STRENGTH, -1, 604.0, 515.0, "Nm", 0.15)) == (
        "604 Nm → 515 Nm"
    )
    assert change_value(_change(sa.STEERING_LOCK, -1, 30.0, 24.0, "°", 0.2)) == "30.0° → 24.0°"
    assert change_value(_change(sa.FRONT_ANTI_ROLL, -1, 12.0, 10.8, "kN/m", 0.1)) == (
        "12.0 kN/m → 10.8 kN/m"
    )
    assert change_value(_change(sa.BRAKE_BALANCE, 1, 64.0, 66.0, "%", 2.0)) == "64% → 66%"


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


def test_gear_ratios_read_gear_by_gear(qapp):
    moved = (
        sa.GearChange(2, 0.92, 1.17, 1.076),
        sa.GearChange(3, 1.0, 0.879, 0.879),  # left where it is: not said
        sa.GearChange(4, 1.07, 0.721, 0.771),
    )
    known = sa.Change(sa.GEAR_RATIOS, 0, None, None, "", 0.08, "", moved)
    assert known.has_value
    assert change_value(known) == "; ".join(
        (
            tr("{gear} {now} → {then}").format(gear=tr("Second"), now="1.170", then="1.076"),
            tr("{gear} {now} → {then}").format(gear=tr("Fourth"), now="0.721", then="0.771"),
        )
    )
    blind = sa.Change(
        sa.GEAR_RATIOS,
        0,
        None,
        None,
        "",
        0.08,
        "",
        (sa.GearChange(2, 0.92), sa.GearChange(4, 1.07)),
    )
    assert not blind.has_value
    assert change_value(blind) == "; ".join(
        (
            tr("{gear} {pct} % longer").format(gear=tr("Second"), pct="8"),
            tr("{gear} {pct} % shorter").format(gear=tr("Fourth"), pct="7"),
        )
    )


_SYMPTOMS = (
    sa.HARSH_BRAKING,
    sa.FRONT_LOCKS_FIRST,
    sa.REAR_LOCKS_FIRST,
    sa.BRAKE_BALANCE_OFF,
    sa.BRAKES_SHORT_OF_GRIP,
    sa.BRAKES_PAST_GRIP,
    sa.STEERING_PAST_GRIP,
    sa.UNDERSTEER,
    sa.OVERSTEER,
    sa.ONE_WHEEL_SPIN,
    sa.HARSH_THROTTLE,
    sa.GEARING,
    sa.FRONT_TYRES_LEAN_OUT,
    sa.REAR_TYRES_LEAN_OUT,
)


def test_every_symptom_the_adviser_knows_is_put_into_words():
    assert set(_SYMPTOMS) == set(sa._ORDER)


@pytest.mark.parametrize("key", _SYMPTOMS)
def test_every_symptom_has_its_sentence_whatever_figures_it_brings(qapp, key):
    bare = evidence_text(sa.Symptom(key, 2, 3, 0.5, {}))
    assert bare and "{" not in bare
    full = evidence_text(sa.Symptom(key, 2, 3, 0.5, {"front_lock_s": 7.25, "limiter_s": 2.5}))
    assert "{" not in full


@pytest.mark.parametrize("key", _SYMPTOMS)
def test_every_change_says_where_it_is_what_it_gives_and_what_it_costs(qapp, key):
    figures = {"gear_2": 1.05} if key == sa.GEARING else {}
    symptom = sa.Symptom(key, 3, 3, 0.5, figures, key in sa._DRIVER_SYMPTOMS)
    change = sa.change_for(symptom, None)
    advice = sa.Advice(symptom, change)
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


def test_the_two_ways_of_a_setting_do_not_read_the_same(qapp):
    def texts(key: str) -> tuple[str, str]:
        symptom = sa.Symptom(key, 3, 3, 0.5, {})
        advice = sa.Advice(symptom, sa.change_for(symptom, None))
        return expected_text(advice), cost_text(advice)

    assert texts(sa.FRONT_LOCKS_FIRST) != texts(sa.REAR_LOCKS_FIRST)
    # Less brake force for a pedal used as a switch, more for brakes short of the tyres.
    assert texts(sa.HARSH_BRAKING) != texts(sa.BRAKES_SHORT_OF_GRIP)


def test_the_cost_of_more_locking_is_that_of_the_axle_that_has_it(qapp):
    def cost(axle: str) -> str:
        change = sa.Change(sa.DIFF_POWER_LOCK, 1, 30.0, 40.0, "%", 10.0, axle)
        return cost_text(sa.Advice(sa.Symptom(sa.ONE_WHEEL_SPIN, 3, 3, 0.5, {}), change))

    assert cost("front") == tr("More understeer on the power: the front pulls straight on.")
    assert cost("rear") == tr("A sharper slide when the rear lets go on the power.")
    assert len({cost("front"), cost("rear"), cost("")}) == 3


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
