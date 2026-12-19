"""The Set-up tab: what to change in the set-up, from the laps selected.

A page in the manner of the question pages. The question is "what should
I change in the set-up?", and the answer is short: what most of the laps
show (a wheel that locks first, a front axle that slides, a wheel that
spins alone...), and for each thing one change of the garage, with the
figures it was read from, what it should give and what it costs.

How it is meant to be used: choose what you are after, change **one**
thing, drive the same laps and compare. So the page puts one or two
changes in front and leaves the rest for later, and it can save the
change as a new set-up file for the garage of LFS, under a name of its
own: the set-up it was made from is never written over.

LFS does not say which set-up a lap was driven with, so the driver says
it here: the file of the garage (``data/setups/<CAR>_<name>.set``) the
laps were driven with. Without one the advice gives the direction and
the size of the step, not the value.

The reading of the laps and the rules are in
:mod:`lfs_telemetry.telemetry.setup_advice`; this module only puts them
into words.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ...lfs_paths import get_lfs_dir
from ...lfs_paths import settings as app_settings
from ...telemetry import LapTelemetry
from ...telemetry import setup_advice as sa
from ...telemetry.setup_file import CarSetup, SetupError, read_setup, write_setup
from ..i18n import tr
from ..models.lap_set import LapSet
from ..signals import SignalBus
from ..theme import (
    GRID_COLOR,
    KPI_LEVEL_COLORS,
    MUTED_COLOR,
    SECONDARY_TEXT_COLOR,
    TEXT_COLOR,
    TILE_COLOR,
)

LOG = logging.getLogger(__name__)

KEY_OBJECTIVE = "setup/objective"
KEY_FILES = "setup/files"
#: Laps from which one odd lap no longer decides what is advised.
MIN_LAPS = 3
#: Changes put in front; the rest are listed for later.
SHOWN_FIRST = 2


# ---------------------------------------------------------------------------
# Into words
# ---------------------------------------------------------------------------


def objective_names() -> dict[str, str]:
    """What the driver can be after, in the order offered."""
    return {
        sa.STABILITY: tr("A more stable car"),
        sa.BRAKING: tr("Better braking"),
        sa.CORNERING: tr("More speed through the corners"),
        sa.TRACTION: tr("Better traction out of the corners"),
        sa.TOP_SPEED: tr("More top speed"),
    }


def parameter_name(change: sa.Change) -> str:
    """What is changed, as the driver calls it."""
    return {
        sa.BRAKE_STRENGTH: tr("Brake strength"),
        sa.BRAKE_BALANCE: tr("Brake balance (front)"),
        sa.STEERING_LOCK: tr("Maximum steering lock"),
        sa.FRONT_ANTI_ROLL: tr("Front anti-roll bar"),
        sa.REAR_ANTI_ROLL: tr("Rear anti-roll bar"),
        sa.DIFF_POWER_LOCK: tr("Differential locking under power"),
        sa.FINAL_DRIVE: tr("Final drive ratio"),
    }[change.parameter]


def garage_place(change: sa.Change) -> str:
    """Where the setting is in the garage of LFS."""
    return {
        sa.BRAKE_STRENGTH: tr("Brakes: maximum per wheel"),
        sa.BRAKE_BALANCE: tr("Brakes: brake balance"),
        sa.STEERING_LOCK: tr("Steering: maximum lock"),
        sa.FRONT_ANTI_ROLL: tr("Suspension, front: anti-roll"),
        sa.REAR_ANTI_ROLL: tr("Suspension, rear: anti-roll"),
        sa.DIFF_POWER_LOCK: tr("Final drive: clutch pack differential, power locking"),
        sa.FINAL_DRIVE: tr("Final drive: final drive ratio"),
    }[change.parameter]


_DECIMALS = {sa.FRONT_ANTI_ROLL: 1, sa.REAR_ANTI_ROLL: 1, sa.FINAL_DRIVE: 2}


def _number(change: sa.Change, value: float) -> str:
    return f"{value:.{_DECIMALS.get(change.parameter, 0)}f}"


def change_value(change: sa.Change) -> str:
    """From what to what; or, when the set-up is not known, which way and how far."""
    if change.current is not None and change.target is not None:
        # A degree sign goes against its number; any other unit after a space.
        unit = change.unit if change.unit == "°" else (f" {change.unit}" if change.unit else "")
        return tr("{now} → {then}{unit}").format(
            now=_number(change, change.current), then=_number(change, change.target), unit=unit
        )
    more = change.direction > 0
    if change.parameter == sa.FINAL_DRIVE:
        pct = round(100 * change.step)
        if more:
            return tr("about {pct} % higher (shorter gears)").format(pct=pct)
        return tr("about {pct} % lower (longer gears)").format(pct=pct)
    if change.parameter == sa.BRAKE_BALANCE:
        points = round(change.step)
        if more:
            return tr("{points} points towards the front").format(points=points)
        return tr("{points} points towards the rear").format(points=points)
    if change.step >= 1.0:
        points = round(change.step)
        if more:
            return tr("{points} points more").format(points=points)
        return tr("{points} points less").format(points=points)
    pct = round(100 * change.step)
    if more:
        return tr("about {pct} % more").format(pct=pct)
    return tr("about {pct} % less").format(pct=pct)


#: Every figure a sentence may quote, so that one a lap did not give reads 0.
_NO_FIGURES = dict.fromkeys(
    (
        "front_lock_s",
        "rear_lock_s",
        "front_lock_pct",
        "rear_lock_pct",
        "front_slide_s",
        "rear_slide_s",
        "front_slide_pct",
        "rear_slide_pct",
        "spin_pct",
        "limiter_pct",
        "at_lock_pct",
        "lock_deg",
        "balance_deg",
        "spin_left_s",
        "spin_right_s",
        "limiter_s",
        "top_gear_rpm",
        "max_rpm",
    ),
    0.0,
)


def evidence_text(symptom: sa.Symptom) -> str:
    """What the laps show, with the figures it was read from."""
    templates = {
        sa.HARSH_BRAKING: tr(
            "The brake pedal goes from nothing to everything at once, and the front "
            "wheels are locked {front_lock_pct:.0f} % of the time on the brakes "
            "({front_lock_s:.1f} s a lap; the rear ones {rear_lock_s:.1f} s)."
        ),
        sa.FRONT_LOCKS_FIRST: tr(
            "The front wheels lock first: locked {front_lock_pct:.0f} % of the time on "
            "the brakes ({front_lock_s:.1f} s a lap), against {rear_lock_s:.1f} s of the "
            "rear ones."
        ),
        sa.REAR_LOCKS_FIRST: tr(
            "The rear wheels lock first: locked {rear_lock_pct:.0f} % of the time on "
            "the brakes ({rear_lock_s:.1f} s a lap), against {front_lock_s:.1f} s of the "
            "front ones."
        ),
        sa.STEERING_PAST_GRIP: tr(
            "The steering is at its end ({lock_deg:.0f}°) {at_lock_pct:.0f} % of the time "
            "in the corners, and the front tyres slide {front_slide_pct:.0f} % of it "
            "({front_slide_s:.1f} s a lap): they are turned further than they can grip."
        ),
        sa.UNDERSTEER: tr(
            "In the corners the front tyres work at {balance_deg:.1f}° more slip than the "
            "rear ones and slide {front_slide_pct:.0f} % of the time ({front_slide_s:.1f} s "
            "a lap): the car understeers."
        ),
        sa.OVERSTEER: tr(
            "In the corners the rear tyres slide {rear_slide_pct:.0f} % of the time "
            "({rear_slide_s:.1f} s a lap; the front ones {front_slide_s:.1f} s): the car "
            "oversteers."
        ),
        sa.ONE_WHEEL_SPIN: tr(
            "One driven wheel spins alone out of the corners, {spin_pct:.0f} % of the "
            "time on the throttle: {spin_left_s:.1f} s a lap the left one, "
            "{spin_right_s:.1f} s the right one."
        ),
        sa.HARSH_THROTTLE: tr(
            "The throttle goes from nothing to everything at once, and a driven wheel "
            "spins {spin_pct:.0f} % of the time on it ({spin_left_s:.1f} s a lap the left "
            "one, {spin_right_s:.1f} s the right one)."
        ),
        sa.ON_THE_LIMITER: tr(
            "The engine is on its limiter in top gear {limiter_pct:.1f} % of the lap "
            "({limiter_s:.1f} s)."
        ),
        sa.SHORT_OF_REVS: tr(
            "In top gear the engine only reaches {top_gear_rpm:.0f} rpm of the "
            "{max_rpm:.0f} it revs to."
        ),
    }
    return templates[symptom.key].format(**{**_NO_FIGURES, **symptom.figures})


def expected_text(advice: sa.Advice) -> str:
    """What the change should give."""
    change = advice.change
    if change is None:
        return ""
    more = change.direction > 0
    if change.parameter == sa.BRAKE_STRENGTH:
        return tr(
            "With the pedal at full the wheels stay at the edge of locking instead of past it."
        )
    if change.parameter == sa.BRAKE_BALANCE:
        if more:
            return tr("The rear wheels stop locking first: the car stays straight under braking.")
        return tr("The front wheels stop locking before the rear ones do their share.")
    if change.parameter == sa.STEERING_LOCK:
        return tr(
            "At full steering the front tyres are turned to about where they grip most, "
            "not past it."
        )
    if change.parameter == sa.FRONT_ANTI_ROLL:
        return tr("More grip at the front in the middle of the corner: less understeer.")
    if change.parameter == sa.REAR_ANTI_ROLL:
        return tr("More grip at the rear in the corner: less oversteer.")
    if change.parameter == sa.DIFF_POWER_LOCK:
        return tr("Both driven wheels pull out of the corner: the inside one stops spinning alone.")
    if more:
        return tr("The engine reaches its power in top gear: better acceleration everywhere.")
    return tr("Top gear no longer runs out before the braking point: more top speed.")


def cost_text(advice: sa.Advice) -> str:
    """What the change costs: no setting is free."""
    change = advice.change
    if change is None:
        return ""
    more = change.direction > 0
    if change.parameter == sa.BRAKE_STRENGTH:
        return tr("Once you press the pedal part of the way, you will want the strength back.")
    if change.parameter == sa.BRAKE_BALANCE:
        if more:
            return tr("Too far forward and the front locks early: longer stops.")
        return tr("Too far back and the rear locks first: the car turns round under braking.")
    if change.parameter == sa.STEERING_LOCK:
        return tr(
            "The tightest corner and catching a slide need lock: do not go under what they ask for."
        )
    if change.parameter == sa.FRONT_ANTI_ROLL:
        return tr("More roll, and a car slower to change direction.")
    if change.parameter == sa.REAR_ANTI_ROLL:
        return tr("Go too far and the car understeers.")
    if change.parameter == sa.DIFF_POWER_LOCK:
        if change.axle == "front":
            return tr("More understeer on the power: the front pulls straight on.")
        if change.axle == "rear":
            return tr("A sharper slide when the rear lets go on the power.")
        return tr(
            "More understeer on the power with front-wheel drive; a sharper slide with "
            "rear-wheel drive."
        )
    if more:
        return tr("On a longer straight top gear may run out.")
    return tr("Every gear gets longer: a little less acceleration.")


def driver_text(symptom: sa.Symptom) -> str:
    """What to say of a symptom that comes from the inputs."""
    if symptom.key == sa.HARSH_THROTTLE:
        return tr(
            "Nothing in the garage presses the throttle more gently. A less sensitive "
            "trigger (the dead zone and the curve of the controller, in the options of "
            "LFS) or pressing it part of the way out of slow corners is what takes the "
            "wheelspin away."
        )
    return tr(
        "This comes from the inputs more than from the car: a gamepad or a keyboard is "
        "all or nothing. The change makes the car forgive them."
    )


def proposed_name(change: sa.Change) -> str:
    """A short name for the set-up with ``change`` made, to tell it in the garage."""
    what = {
        sa.BRAKE_STRENGTH: "brake",
        sa.BRAKE_BALANCE: "bias",
        sa.STEERING_LOCK: "lock",
        sa.FRONT_ANTI_ROLL: "fbar",
        sa.REAR_ANTI_ROLL: "rbar",
        sa.DIFF_POWER_LOCK: "diff",
        sa.FINAL_DRIVE: "final",
    }[change.parameter]
    value = "" if change.target is None else _number(change, change.target).replace(".", "")
    return f"RE_{what}_{value}".rstrip("_")


def setup_files(car: str, folder: Path | None) -> list[Path]:
    """The set-ups of ``car`` saved in ``folder`` (LFS's ``data/setups``), by name."""
    if not car or folder is None or not folder.is_dir():
        return []
    prefix = f"{car.upper()}_"
    found = [
        path
        for path in folder.iterdir()
        if path.suffix.lower() == ".set" and path.name.upper().startswith(prefix)
    ]
    return sorted(found, key=lambda path: path.name.lower())


def lfs_setups_folder() -> Path | None:
    """``data/setups`` of the LFS folder the application was told of."""
    lfs = get_lfs_dir()
    return lfs / "data" / "setups" if lfs is not None else None


def _shown_name(path: Path) -> str:
    """The name LFS lists a set-up file under: what follows the car."""
    return path.stem.partition("_")[2] or path.stem


# ---------------------------------------------------------------------------
# Widgets
# ---------------------------------------------------------------------------


def _chip(text: str, colour: str) -> QLabel:
    chip = QLabel(text)
    chip.setStyleSheet(
        f"color: #101418; background: {colour}; border-radius: 3px; padding: 1px 7px;"
        " font-size: 8pt; font-weight: 700;"
    )
    return chip


class AdviceCard(QFrame):
    """One thing the laps show and what to do about it."""

    #: The button of the card was pressed (the card itself).
    save_requested = Signal(object)

    def __init__(self, advice: sa.Advice, rank: int, *, can_save: bool, why_not: str = "") -> None:
        super().__init__()
        self.advice = advice
        self.setObjectName("adviceCard")
        self.setStyleSheet(
            f"#adviceCard {{ background: {TILE_COLOR}; border: 1px solid {GRID_COLOR};"
            " border-radius: 5px; }"
        )
        symptom, change = advice.symptom, advice.change
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 12)
        layout.setSpacing(5)

        chips = QHBoxLayout()
        chips.setSpacing(6)
        chips.addWidget(_chip(str(rank), TEXT_COLOR))
        if symptom.driver:
            chips.addWidget(_chip(tr("DRIVING"), KPI_LEVEL_COLORS["warn"]))
        if symptom.of == 1:
            seen = QLabel(tr("in the only lap"))
        else:
            seen = QLabel(tr("in {laps} of {of} laps").format(laps=symptom.laps, of=symptom.of))
        seen.setStyleSheet(f"color: {SECONDARY_TEXT_COLOR}; font-size: 8pt;")
        chips.addWidget(seen)
        chips.addStretch(1)
        layout.addLayout(chips)

        if change is not None:
            headline = f"{parameter_name(change)}: {change_value(change)}"
        else:
            headline = tr("In the pedal, not in the set-up")
        self._title = QLabel(headline, self)
        self._title.setStyleSheet(f"color: {TEXT_COLOR}; font-size: 13pt; font-weight: 600;")
        self._title.setWordWrap(True)
        layout.addWidget(self._title)

        self._lines: list[tuple[str, str]] = [(tr("What the laps show"), evidence_text(symptom))]
        if change is not None:
            self._lines.append((tr("What it should give"), expected_text(advice)))
            self._lines.append((tr("What it costs"), cost_text(advice)))
            self._lines.append((tr("In the garage of LFS"), garage_place(change)))
        for caption, text in self._lines:
            line = QLabel(f"<span style='color:{SECONDARY_TEXT_COLOR}'>{caption}:</span> {text}")
            line.setTextFormat(Qt.TextFormat.RichText)
            line.setWordWrap(True)
            layout.addWidget(line)
        self._note = ""
        if symptom.driver:
            self._note = driver_text(symptom)
            note = QLabel(self._note, self)
            note.setWordWrap(True)
            note.setStyleSheet(f"color: {KPI_LEVEL_COLORS['warn']};")
            layout.addWidget(note)

        self._save: QPushButton | None = None
        self._status = QLabel("", self)
        self._status.setWordWrap(True)
        self._status.setStyleSheet(f"color: {SECONDARY_TEXT_COLOR};")
        if change is not None:
            row = QHBoxLayout()
            self._save = QPushButton(tr("Save a set-up with this change…"), self)
            self._save.setEnabled(can_save)
            self._save.setToolTip(why_not)
            self._save.clicked.connect(lambda: self.save_requested.emit(self))
            row.addWidget(self._save, 0)
            row.addWidget(self._status, 1)
            layout.addLayout(row)

    # What the card says (read by the tests).
    def title_text(self) -> str:
        return self._title.text()

    def lines(self) -> list[tuple[str, str]]:
        return list(self._lines)

    def note_text(self) -> str:
        return self._note

    def can_save(self) -> bool:
        return self._save is not None and self._save.isEnabled()

    def set_status(self, text: str) -> None:
        self._status.setText(text)

    def status_text(self) -> str:
        return self._status.text()


class SetupPage(QWidget):
    """What to change in the set-up, from the laps of the selection."""

    def __init__(self, lap_set: LapSet, signals: SignalBus, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._lap_set = lap_set  # kept: the page reads it whenever it is shown
        self._signals = signals
        self._car = ""
        self._setup: CarSetup | None = None
        self._setup_problem = ""
        self._message = ""
        self._cards: list[AdviceCard] = []
        self._left_out = 0
        self._dirty = True

        outer = QVBoxLayout(self)
        outer.setContentsMargins(12, 10, 12, 8)
        outer.setSpacing(8)
        question = QLabel(tr("What should I change in the set-up?"), self)
        question.setStyleSheet(f"color: {TEXT_COLOR}; font-size: 11pt; font-weight: 600;")
        outer.addWidget(question)
        how = QLabel(
            tr(
                "What most of the selected laps show, and one change of the garage for "
                "each thing. Change one thing, drive the same laps and compare."
            ),
            self,
        )
        how.setWordWrap(True)
        how.setStyleSheet(f"color: {SECONDARY_TEXT_COLOR};")
        outer.addWidget(how)

        controls = QHBoxLayout()
        controls.setSpacing(8)
        controls.addWidget(QLabel(tr("I am after:"), self))
        self._objective = QComboBox(self)
        for key, name in objective_names().items():
            self._objective.addItem(name, key)
        saved = str(app_settings().value(KEY_OBJECTIVE, sa.STABILITY))
        self._objective.setCurrentIndex(max(0, self._objective.findData(saved)))
        controls.addWidget(self._objective)
        controls.addSpacing(14)
        controls.addWidget(QLabel(tr("Set-up the laps were driven with:"), self))
        self._file = QComboBox(self)
        self._file.setMinimumWidth(200)
        self._file.setToolTip(
            tr(
                "LFS does not say which set-up a lap was driven with: choose its file. "
                "The set-ups that come with LFS have no file until you save them under a "
                "name in the garage."
            )
        )
        self._file.addItem(tr("Not a file (directions only)"), "")
        controls.addWidget(self._file)
        self._browse = QPushButton(tr("Browse…"), self)
        controls.addWidget(self._browse)
        controls.addStretch(1)
        outer.addLayout(controls)

        self._laps_lbl = QLabel("", self)
        self._laps_lbl.setStyleSheet(f"color: {SECONDARY_TEXT_COLOR};")
        outer.addWidget(self._laps_lbl)
        self._warning = QLabel("", self)
        self._warning.setWordWrap(True)
        self._warning.setStyleSheet(f"color: {KPI_LEVEL_COLORS['warn']};")
        self._warning.hide()
        outer.addWidget(self._warning)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._body = QWidget(scroll)
        self._body_layout = QVBoxLayout(self._body)
        self._body_layout.setContentsMargins(0, 0, 6, 0)
        self._body_layout.setSpacing(8)
        scroll.setWidget(self._body)
        outer.addWidget(scroll, 1)

        self._objective.currentIndexChanged.connect(self._on_objective)
        self._file.activated.connect(self._on_file_chosen)
        self._browse.clicked.connect(self._on_browse)
        lap_set.changed.connect(self._on_laps)
        signals.reference_lap_changed.connect(self._on_laps)

    # ------------------------------------------------------------------
    # What the page says (read by the tests)
    # ------------------------------------------------------------------

    def cards(self) -> list[AdviceCard]:
        return list(self._cards)

    def laps_text(self) -> str:
        return self._laps_lbl.text()

    def warning_text(self) -> str:
        return "" if self._warning.isHidden() else self._warning.text()

    def message_text(self) -> str:
        """The text shown in place of the advice, when there is none."""
        return self._message

    def setup(self) -> CarSetup | None:
        return self._setup

    def objective(self) -> str:
        return str(self._objective.currentData())

    def set_objective(self, key: str) -> None:
        self._objective.setCurrentIndex(max(0, self._objective.findData(key)))

    def file_names(self) -> list[str]:
        """The set-ups offered, as listed (the first one is "no file")."""
        return [self._file.itemText(i) for i in range(self._file.count())]

    # ------------------------------------------------------------------
    # The laps and the set-up
    # ------------------------------------------------------------------

    def laps(self) -> list[LapTelemetry]:
        """The laps the advice is read from.

        The selected laps of one car and track: those of the first one.
        A lap fixed as reference is somebody's best lap, not part of the
        stint, and is left out. So are, when there are whole flying laps,
        the ones that are not: a start from the grid spins the wheels of
        any set-up, and an out-lap is driven on cold tyres.
        """
        reference = self._signals.reference_lap()
        same = os.path.normcase(str(reference)) if reference is not None else None
        laps = [
            lap
            for lap in self._lap_set.laps()
            if same is None or os.path.normcase(str(lap.source_path or "")) != same
        ]
        self._left_out = 0
        if not laps:
            return []
        first = (laps[0].facts.car, laps[0].facts.track)
        stint = [lap for lap in laps if (lap.facts.car, lap.facts.track) == first]
        flying = [lap for lap in stint if lap.facts.is_flying]
        if flying:
            self._left_out = len(stint) - len(flying)
            return flying
        return stint

    def _remembered(self) -> dict[str, str]:
        try:
            found = json.loads(str(app_settings().value(KEY_FILES, "{}")))
        except ValueError:
            return {}
        return {str(k): str(v) for k, v in found.items()} if isinstance(found, dict) else {}

    def _fill_files(self, car: str) -> None:
        """The set-ups of ``car``: none, those of the LFS folder, and the one remembered."""
        self._file.blockSignals(True)
        self._file.clear()
        self._file.addItem(tr("Not a file (directions only)"), "")
        paths = setup_files(car, lfs_setups_folder())
        remembered = self._remembered().get(car, "")
        if remembered and Path(remembered).is_file() and Path(remembered) not in paths:
            paths.append(Path(remembered))
        for path in paths:
            self._file.addItem(_shown_name(path), str(path))
            self._file.setItemData(self._file.count() - 1, str(path), Qt.ItemDataRole.ToolTipRole)
        index = self._file.findData(remembered) if remembered else 0
        self._file.setCurrentIndex(max(0, index))
        self._file.blockSignals(False)
        self._read_setup()

    def _read_setup(self) -> None:
        path = str(self._file.currentData() or "")
        self._setup = None
        self._setup_problem = ""
        if not path:
            return
        try:
            self._setup = read_setup(path)
        except (OSError, SetupError) as exc:
            LOG.warning("the set-up %s cannot be read: %s", path, exc)
            self._setup_problem = tr("That set-up file cannot be read: {error}").format(error=exc)

    def choose_setup_file(self, path: Path | str | None) -> None:
        """Take ``path`` as the set-up of the laps (``None``: no file)."""
        text = str(path) if path else ""
        if text and self._file.findData(text) < 0:
            self._file.addItem(_shown_name(Path(text)), text)
        self._file.setCurrentIndex(max(0, self._file.findData(text)))
        if self._car:
            remembered = self._remembered()
            remembered[self._car] = text
            app_settings().setValue(KEY_FILES, json.dumps(remembered))
        self._read_setup()
        self._refresh()

    def _on_file_chosen(self, _index: int) -> None:
        self.choose_setup_file(str(self._file.currentData() or "") or None)

    def _on_browse(self) -> None:
        folder = lfs_setups_folder()
        chosen, _filter = QFileDialog.getOpenFileName(
            self,
            tr("Set-up the laps were driven with"),
            str(folder) if folder is not None else "",
            tr("LFS set-ups (*.set)"),
        )
        if chosen:
            self.choose_setup_file(chosen)

    def _on_objective(self, _index: int) -> None:
        app_settings().setValue(KEY_OBJECTIVE, self.objective())
        self._refresh()

    def _on_laps(self, *_args) -> None:
        self._dirty = True
        if self.isVisible():
            self._refresh()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if self._dirty:
            self._refresh()

    # ------------------------------------------------------------------
    # The advice
    # ------------------------------------------------------------------

    def _clear(self) -> None:
        self._cards = []
        while self._body_layout.count():
            item = self._body_layout.takeAt(0)
            widget = item.widget() if item is not None else None
            if widget is not None:
                widget.deleteLater()

    def _say(self, text: str) -> None:
        self._message = text
        label = QLabel(text, self._body)
        label.setWordWrap(True)
        label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        label.setStyleSheet(f"color: {MUTED_COLOR}; padding: 18px 4px;")
        self._body_layout.addWidget(label)
        self._body_layout.addStretch(1)

    def _heading(self, text: str) -> None:
        label = QLabel(text, self._body)
        label.setStyleSheet(
            f"color: {SECONDARY_TEXT_COLOR}; font-size: 8pt; font-weight: 600; padding-top: 4px;"
        )
        self._body_layout.addWidget(label)

    def _refresh(self) -> None:
        self._dirty = False
        self._clear()
        self._message = ""
        laps = self.laps()
        car = str(laps[0].facts.car or "") if laps else ""
        if car != self._car:
            self._car = car
            self._fill_files(car)
        self._warning.hide()
        if not laps:
            self._laps_lbl.setText("")
            self._say(
                tr(
                    "Select the laps of a stint in the Captures panel: three or more of "
                    "the same car and track."
                )
            )
            return

        track = str(laps[0].facts.track or "")
        if len(laps) == 1:
            said = tr("1 lap · {car} at {track}").format(car=car, track=track)
        else:
            said = tr("{count} laps · {car} at {track}").format(
                count=len(laps), car=car, track=track
            )
        if self._left_out:
            said += " " + tr("({count} left out: not whole flying laps)").format(
                count=self._left_out
            )
        self._laps_lbl.setText(said)
        warnings = []
        if len(laps) < MIN_LAPS:
            warnings.append(
                tr(
                    "With fewer than {count} laps one odd lap decides: take this as a first look."
                ).format(count=MIN_LAPS)
            )
        if not any(sa.has_wheel_data(lap) for lap in laps):
            warnings.append(
                tr(
                    "These laps say nothing of the tyres (they were recorded without the "
                    "wheel data of OutSim): only the gearing can be read from them."
                )
            )
        if self._setup_problem:
            warnings.append(self._setup_problem)
        if warnings:
            self._warning.setText(" ".join(warnings))
            self._warning.show()

        found = sa.symptoms(laps, self._setup)
        advice = sa.rank(found, self._setup, self.objective())
        if not advice:
            names = objective_names()
            others = [
                names[key]
                for key in sa.OBJECTIVES
                if key != self.objective() and sa.rank(found, None, key)
            ]
            text = tr("The laps show nothing to change for this.")
            if others:
                text += " " + tr("They do have something to say about: {others}.").format(
                    others=", ".join(others)
                )
            self._say(text)
            return

        no_file = tr(
            "Choose the file of the set-up the laps were driven with: the change is "
            "saved as a copy of it."
        )
        no_setting = tr("This set-up has no such setting to move.")
        for rank, item in enumerate(advice, start=1):
            if rank == 1:
                self._heading(tr("CHANGE THIS FIRST"))
            elif rank == SHOWN_FIRST + 1:
                self._heading(tr("LATER, ONE AT A TIME"))
            writable = item.change is not None and item.change.target is not None
            why_not = no_file if self._setup is None else ("" if writable else no_setting)
            card = AdviceCard(
                item, rank, can_save=writable and self._setup is not None, why_not=why_not
            )
            card.save_requested.connect(self.save_change)
            self._cards.append(card)
            self._body_layout.addWidget(card)
        self._body_layout.addStretch(1)

    # ------------------------------------------------------------------
    # Saving a change
    # ------------------------------------------------------------------

    def _ask_save_path(self, proposed: Path) -> Path | None:
        chosen, _filter = QFileDialog.getSaveFileName(
            self,
            tr("Save the changed set-up"),
            str(proposed),
            tr("LFS set-ups (*.set)"),
            options=QFileDialog.Option.DontConfirmOverwrite,
        )
        return Path(chosen) if chosen else None

    def save_change(self, card: object) -> Path | None:
        """Save the set-up of the laps with the change of ``card`` made, as a new file."""
        if not isinstance(card, AdviceCard):
            return None
        change, setup = card.advice.change, self._setup
        if change is None or setup is None or change.target is None:
            return None
        source = Path(str(self._file.currentData()))
        car = (setup.car or self._car).upper()
        chosen = self._ask_save_path(source.with_name(f"{car}_{proposed_name(change)}.set"))
        if chosen is None:
            return None
        name = chosen.name if chosen.suffix.lower() == ".set" else f"{chosen.name}.set"
        if car and not name.upper().startswith(f"{car}_"):
            name = f"{car}_{name}"  # LFS lists a set-up under the car its name starts with
        target = chosen.with_name(name)
        try:
            write_setup(target, sa.apply_change(setup, change))
        except FileExistsError:
            card.set_status(
                tr("There is a set-up called {name} already: give this one another name.").format(
                    name=_shown_name(target)
                )
            )
            return None
        except (OSError, ValueError) as exc:
            LOG.warning("the set-up %s could not be saved: %s", target, exc)
            card.set_status(tr("It could not be saved: {error}").format(error=exc))
            return None
        card.set_status(
            tr(
                "Saved as {name}. In the garage of LFS choose it in the list of set-ups, "
                "drive the same laps and compare."
            ).format(name=_shown_name(target))
        )
        return target


__all__ = [
    "KEY_FILES",
    "KEY_OBJECTIVE",
    "MIN_LAPS",
    "SHOWN_FIRST",
    "AdviceCard",
    "SetupPage",
    "change_value",
    "cost_text",
    "driver_text",
    "evidence_text",
    "expected_text",
    "garage_place",
    "lfs_setups_folder",
    "objective_names",
    "parameter_name",
    "proposed_name",
    "setup_files",
]
