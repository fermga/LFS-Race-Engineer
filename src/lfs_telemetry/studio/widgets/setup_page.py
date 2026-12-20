"""The Set-up tab: one set-up for the whole lap, from the laps selected.

A page in the manner of the question pages. The question is "what should
I change in the set-up?". The driver gives the set-up file the laps were
driven with; the page tells what most of the laps show (a wheel that
locks first, a front axle that slides, a wheel that spins alone...), and
for each thing one change of the garage, with the figures it was read
from, what it should give and what it costs. All the changes together
are the set-up it proposes, and the page gives it back as a file.

What that set-up is meant to be: a stable base. One set-up for every
corner and every straight of the lap, with what unsettles the car taken
away, from which the driver goes further to his own driving. There is no
aim to choose: the laps are read whole.

It is not reached in one go. A change moves what the next one is read
from, so the work is done in three calibrations (base, balance, final
trim: see ``setup_advice``), and the driver takes part in it: each
calibration is read from a stint of his, driven with the set-up of the
one before. The page says at every moment which calibration it is at and
what it is waiting for; it knows the set-ups it has saved by their
content, and so how far each one has come and how the stint driven with
it compares with the one it was read from.

The application reads nothing from the game and writes nothing to it.
LFS does not say which set-up a lap was driven with, so the driver gives
its file (chosen in a dialog or dropped on the page); the proposed
set-up is saved where the driver says, in the application's own folder
unless told otherwise, as a new file: the one given is never written
over. Putting it in the game is the driver's doing.

The reading of the laps and the rules are in
:mod:`lfs_telemetry.telemetry.setup_advice`; this module only puts them
into words.
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import logging
import os
import re
import time
from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ...lfs_paths import settings as app_settings
from ...telemetry import LapTelemetry
from ...telemetry import setup_advice as sa
from ...telemetry.braking import BrakeSizing, BrakingReview, review_braking, size_brakes
from ...telemetry.gearing import review_gears, same_gearbox
from ...telemetry.setup_file import CarSetup, SetupError, read_setup, write_setup
from ...user_dirs import setups_dir
from ..i18n import tr
from ..models.lap_set import LapSet
from ..signals import SignalBus
from ..theme import (
    BG_COLOR,
    CURSOR_COLOR,
    GRID_COLOR,
    KPI_LEVEL_COLORS,
    MUTED_COLOR,
    SECONDARY_TEXT_COLOR,
    TEXT_COLOR,
    TILE_COLOR,
)
from ._format import format_lap_time_s

LOG = logging.getLogger(__name__)

KEY_FILES = "setup/files"
KEY_SAVE_DIR = "setup/save_dir"
#: What is remembered of the set-ups saved: see :func:`calibrations_done`.
KEY_DEVELOPMENT = "setup/development"
#: Laps from which one odd lap no longer decides what is advised.
MIN_LAPS = 3
#: Flying laps the driver is asked for at each calibration.
STINT_LAPS = 5
#: Set-ups remembered; past this the oldest are forgotten.
REMEMBERED_SETUPS = 200
#: Seconds a lap between two stints under which they are the same pace.
SAME_PACE_S = 0.05


# ---------------------------------------------------------------------------
# Into words
# ---------------------------------------------------------------------------


def calibration_name(step: int) -> str:
    """A calibration by its name."""
    return {
        sa.BASE: tr("Base"),
        sa.BALANCE: tr("Handling balance"),
        sa.FINAL: tr("Final trim"),
    }[step]


def calibration_about(step: int) -> str:
    """What a calibration puts right, in a line."""
    return {
        sa.BASE: tr(
            "the brakes, the steering and the gearbox, which every other reading depends on"
        ),
        sa.BALANCE: tr("the grip of each axle in the corners"),
        sa.FINAL: tr("the way out of the corners, and everything again with all the changes in"),
    }[step]


def calibration_title(step: int) -> str:
    """``Calibration 2 of 3 · Balance``."""
    return tr("Calibration {step} of {count} · {name}").format(
        step=step, count=len(sa.CALIBRATIONS), name=calibration_name(step)
    )


def pace_text(now_s: float, before_s: float) -> str:
    """The stint on show against the one its set-up was read from."""
    gap = now_s - before_s
    now, before = format_lap_time_s(now_s), format_lap_time_s(before_s)
    if abs(gap) < SAME_PACE_S:
        return tr(
            "These laps average {now}; the stint this set-up was read from, {before}: the "
            "same, to within what laps vary."
        ).format(now=now, before=before)
    if gap < 0:
        return tr(
            "These laps average {now}; the stint this set-up was read from, {before}: "
            "{gap} s a lap faster."
        ).format(now=now, before=before, gap=f"{-gap:.2f}")
    return tr(
        "These laps average {now}; the stint this set-up was read from, {before}: "
        "{gap} s a lap slower."
    ).format(now=now, before=before, gap=f"{gap:.2f}")


def parameter_name(change: sa.Change) -> str:
    """What is changed, by the name the garage of LFS gives it."""
    return {
        sa.BRAKE_STRENGTH: tr("Max per wheel"),
        sa.BRAKE_BALANCE: tr("Brake balance (front)"),
        sa.STEERING_LOCK: tr("Maximum lock"),
        sa.FRONT_ANTI_ROLL: tr("Anti roll (front)"),
        sa.REAR_ANTI_ROLL: tr("Anti roll (rear)"),
        sa.DIFF_POWER_LOCK: tr("Locking (power)"),
        sa.GEAR_RATIOS: tr("Gear ratios"),
    }[change.parameter]


def garage_place(change: sa.Change) -> str:
    """The tab of the garage of LFS the setting is on, by the name LFS gives it."""
    return {
        sa.BRAKE_STRENGTH: tr("Brakes"),
        sa.BRAKE_BALANCE: tr("Brakes"),
        sa.STEERING_LOCK: tr("Steering"),
        sa.FRONT_ANTI_ROLL: tr("Suspension, front"),
        sa.REAR_ANTI_ROLL: tr("Suspension, rear"),
        sa.DIFF_POWER_LOCK: tr("Final drive, differential"),
        sa.GEAR_RATIOS: tr("Final drive"),
    }[change.parameter]


#: How the garage of LFS writes each value: digits and unit.
_FORMATS = {
    sa.BRAKE_STRENGTH: "{:.0f} Nm",
    sa.BRAKE_BALANCE: "{:.0f}%",
    sa.STEERING_LOCK: "{:.1f}°",
    sa.FRONT_ANTI_ROLL: "{:.1f} kN/m",
    sa.REAR_ANTI_ROLL: "{:.1f} kN/m",
    sa.DIFF_POWER_LOCK: "{:.0f}%",
}


def _number(change: sa.Change, value: float) -> str:
    return _FORMATS[change.parameter].format(value)


def gear_name(gear: int) -> str:
    """A gear by the name the garage of LFS lists its ratio under."""
    names = (
        tr("First"),
        tr("Second"),
        tr("Third"),
        tr("Fourth"),
        tr("Fifth"),
        tr("Sixth"),
        tr("Seventh"),
    )
    return names[gear - 1] if 1 <= gear <= len(names) else str(gear)


def _gear_value(gear: sa.GearChange) -> str:
    """One gear: from what ratio to what, or how much shorter or longer."""
    if gear.current is not None and gear.target is not None:
        return tr("{gear} {now} → {then}").format(
            gear=gear_name(gear.gear), now=f"{gear.current:.3f}", then=f"{gear.target:.3f}"
        )
    pct = f"{100 * abs(gear.factor - 1):.0f}"
    if gear.factor > 1.0:
        return tr("{gear} {pct} % shorter").format(gear=gear_name(gear.gear), pct=pct)
    return tr("{gear} {pct} % longer").format(gear=gear_name(gear.gear), pct=pct)


def change_value(change: sa.Change) -> str:
    """From what to what; or, when the set-up is not known, which way and how far."""
    if change.current is not None and change.target is not None:
        return tr("{now} → {then}").format(
            now=_number(change, change.current), then=_number(change, change.target)
        )
    if change.parameter == sa.GEAR_RATIOS:
        return "; ".join(_gear_value(gear) for gear in change.gears if abs(gear.factor - 1) > 5e-4)
    more = change.direction > 0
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
        "full_pedal_g",
        "best_g",
        "gain_pct",
        "front_now_pct",
        "best_front_pct",
        "front_peak",
        "rear_peak",
        "front_aim",
        "rear_aim",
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
        "power_pct",
        "power_best_pct",
        "top_kmh",
        "top_gear_rpm",
        "top_gear_best_rpm",
        "top_power_pct",
        "top_power_best_pct",
        "peak_power_rpm",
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
        sa.BRAKE_BALANCE_OFF: tr(
            "With the pedal at its end the car slows at {full_pedal_g:.2f} g; with both axles "
            "at the grip their tyres showed in these laps ({front_peak:.2f} in front, "
            "{rear_peak:.2f} behind) it would at {best_g:.2f} g. For that the front axle has "
            "to make {best_front_pct:.0f} % of the braking force; the brakes give it "
            "{front_now_pct:.0f} %."
        ),
        sa.BRAKES_SHORT_OF_GRIP: tr(
            "With the pedal at its end the car slows at {full_pedal_g:.2f} g. Its tyres showed "
            "a grip of {front_peak:.2f} in front and {rear_peak:.2f} behind in these laps: "
            "with both axles at it the car would slow at {best_g:.2f} g, {gain_pct:.0f} % "
            "more. The brakes run out before the tyres do."
        ),
        sa.BRAKES_PAST_GRIP: tr(
            "The pedal at its end asks the tyres for more than they hold: they showed a grip "
            "of {front_peak:.2f} in front and {rear_peak:.2f} behind in these laps, and the "
            "wheels lock before the pedal gets there."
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
        sa.GEARING: tr(
            "At full throttle the gears keep {power_pct:.1f} % of the engine's peak power on "
            "tap; these would keep {power_best_pct:.1f} %. At the top speed of the lap "
            "({top_kmh:.0f} km/h) top gear turns {top_gear_rpm:.0f} rpm, with the power "
            "peaking at {peak_power_rpm:.0f}: the engine has {top_power_pct:.0f} % of it "
            "there, and would have {top_power_best_pct:.0f} % at {top_gear_best_rpm:.0f} rpm."
        ),
    }
    said = templates[symptom.key].format(**{**_NO_FIGURES, **symptom.figures})
    locks_first = symptom.key in (sa.FRONT_LOCKS_FIRST, sa.REAR_LOCKS_FIRST)
    if locks_first and "best_front_pct" in symptom.figures:
        said += " " + tr(
            "Braking as hard as its tyres allow ({best_g:.2f} g), both axles reach their grip "
            "together when the front one makes {best_front_pct:.0f} % of the braking force; "
            "the brakes give it {front_now_pct:.0f} %."
        ).format(**{**_NO_FIGURES, **symptom.figures})
    if symptom.figures.get("pedal_held"):
        said += " " + tr(
            "You hold the pedal at its end, so the brakes are sized for what the tyres still "
            "give once past their peak ({front_aim:.2f} in front, {rear_aim:.2f} behind): a "
            "wheel that slips then comes back instead of locking."
        ).format(**{**_NO_FIGURES, **symptom.figures})
    return said


def expected_text(advice: sa.Advice) -> str:
    """What the change should give."""
    change = advice.change
    if change is None:
        return ""
    more = change.direction > 0
    if change.parameter == sa.BRAKE_STRENGTH:
        if more:
            return tr(
                "With the pedal at its end the tyres work at the edge of their grip: the car "
                "stops in less road."
            )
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
    return tr(
        "The engine works nearer its peak out of every corner and down every straight, "
        "and is at its power at the end of the longest one: the most top speed it can "
        "give there."
    )


def cost_text(advice: sa.Advice) -> str:
    """What the change costs: no setting is free."""
    change = advice.change
    if change is None:
        return ""
    more = change.direction > 0
    if change.parameter == sa.BRAKE_STRENGTH:
        if more:
            return tr(
                "A pedal pressed to its end can now lock a wheel where the road grips less: "
                "ease it there."
            )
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
    return tr(
        "They are gears for this track: on another one the slowest corner and the "
        "longest straight are others."
    )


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


def braking_text(review: BrakingReview, sizing: BrakeSizing | None) -> str:
    """How the car brakes on the tyres of LFS, as the laps showed it: a paragraph."""
    front, rear = review.front_curve, review.rear_curve
    said = [
        tr(
            "Braking in a straight line, the tyres of LFS gave most at {front_slip:.1f} % of "
            "slip in front ({front_grip:.2f} of their load) and at {rear_slip:.1f} % behind "
            "({rear_grip:.2f})."
        ).format(
            front_slip=100 * front.peak_slip,
            front_grip=front.peak_grip,
            rear_slip=100 * rear.peak_slip,
            rear_grip=rear.peak_grip,
        )
    ]
    if not front.peak_seen:
        said.append(
            tr("The front tyres were not taken to their peak: that is the most they showed.")
        )
    if not rear.peak_seen:
        said.append(
            tr("The rear tyres were not taken to their peak: that is the most they showed.")
        )
    locked = rear.locked_grip if rear.locked_grip is not None else front.locked_grip
    if locked is not None:
        said.append(tr("A locked wheel gave {locked:.2f}.").format(locked=locked))
    hard = review.hard
    if hard is not None:
        said.append(
            tr(
                "In the hard braking of these laps ({seconds:.1f} s a lap at {decel:.2f} g; the "
                "hardest, {peak:.2f} g) the front tyres are under their peak {front_under:.0f} % "
                "of the time and at it {front_at:.0f} %; the rear ones are past theirs "
                "{rear_past:.0f} % and locked {rear_locked:.0f} %. The front axle carries "
                "{load:.0f} % of the weight there and makes {force:.0f} % of the braking force."
            ).format(
                seconds=hard.seconds,
                decel=hard.decel_g,
                peak=review.peak_decel_g,
                front_under=hard.front.under_pct,
                front_at=hard.front.at_peak_pct,
                rear_past=hard.rear.past_pct,
                rear_locked=hard.rear.locked_pct,
                load=hard.front_load_pct,
                force=hard.front_force_pct,
            )
        )
    entry = review.entry
    if entry is not None:
        said.append(
            tr(
                "On the way into the corners ({seconds:.1f} s a lap braking and turning) the "
                "rear axle is locked {locked:.1f} s, and its tyres use {used:.2f} of their load."
            ).format(seconds=entry.seconds, locked=entry.rear_locked_s, used=entry.rear.grip_used)
        )
    for side, sentence in (
        (
            review.rear_side,
            tr(
                "A rear tyre that is braking gives less sideways: {braked:.2f} of its load with "
                "{pct:.1f} % of brake slip, against {free:.2f} with none."
            ),
        ),
        (
            review.front_side,
            tr(
                "A front tyre that is braking gives {braked:.2f} of its load sideways with "
                "{pct:.1f} % of brake slip, against {free:.2f} with none."
            ),
        ),
    ):
        if side is not None and len(side.grip) >= 2:
            said.append(
                sentence.format(braked=side.grip[-1], pct=100 * side.slip[-1], free=side.grip[0])
            )
    if sizing is not None:
        said.append(
            tr(
                "With the pedal at its end the car slows at {now:.2f} g; with the brakes sized "
                "for its tyres it would at {best:.2f} g. The front axle carries {static:.0f} % of "
                "the weight at rest and {transfer:.0f} points more for each g; the air and the "
                "slope add {other:.2f} g."
            ).format(
                now=sizing.full_pedal_g,
                best=sizing.best_g,
                static=sizing.front_static_pct,
                transfer=sizing.transfer_pct_per_g,
                other=sizing.other_g,
            )
        )
    return " ".join(said)


def proposed_file_name(car: str, given: Path, step: int = sa.BASE) -> str:
    """The name offered for the set-up of a calibration: the one given, marked ``_RE<step>``.

    ``XFG_race.set`` gives ``XFG_race_RE1.set`` at the first calibration,
    and that one ``XFG_race_RE2.set`` at the second. The last one can be
    read again, and then counts on with a letter (``_RE3b``). LFS lists a
    set-up under the car its file name starts with, so the car goes in
    front.
    """
    name = _shown_name(given)
    marked = re.fullmatch(r"(.*)_RE(\d)([a-y]?)", name)
    again = ""
    if marked:
        name = marked.group(1)
        if int(marked.group(2)) == step:
            again = chr(ord(marked.group(3) or "a") + 1)
    name = f"{name}_RE{step}{again}"
    return f"{car}_{name}.set" if car else f"{name}.set"


def _fingerprint(path: Path) -> str:
    """What tells a set-up file from any other, whatever it is called ("": unreadable)."""
    try:
        return hashlib.sha1(path.read_bytes(), usedforsecurity=False).hexdigest()
    except OSError:
        return ""


def _development() -> dict[str, dict[str, Any]]:
    try:
        found = json.loads(str(app_settings().value(KEY_DEVELOPMENT, "{}")))
    except ValueError:
        return {}
    if not isinstance(found, dict):
        return {}
    return {str(key): value for key, value in found.items() if isinstance(value, dict)}


def remembered_setup(path: Path) -> dict[str, Any] | None:
    """What the application remembers of a set-up it saved (``None``: it is not one).

    ``step``: the calibration it came out of. ``saved``: when, in seconds
    of the clock. ``mean_s``: the mean lap of the stint it was read from.
    """
    return _development().get(_fingerprint(path) or "-")


def remember_setup(path: Path, step: int, mean_s: float | None) -> None:
    """Remember that the set-up in ``path`` came out of calibration ``step``."""
    mark = _fingerprint(path)
    if not mark:
        return
    kept = _development()
    kept.pop(mark, None)
    kept[mark] = {"step": int(step), "saved": time.time(), "mean_s": mean_s}
    while len(kept) > REMEMBERED_SETUPS:
        kept.pop(next(iter(kept)))
    app_settings().setValue(KEY_DEVELOPMENT, json.dumps(kept))


def calibrations_done(path: Path) -> int:
    """How many calibrations the set-up in ``path`` has been through.

    What the application remembers of the files it saved, which it knows
    by their content: renamed, or copied into LFS, they are still known.
    Failing that, what the name says (``_RE2``: two). 0 for any other
    file: the work starts from it.
    """
    known = remembered_setup(path)
    if known is not None:
        step = int(known.get("step") or 0)
    else:
        named = re.fullmatch(r".*_RE([1-3])[a-z]?", path.stem)
        step = int(named.group(1)) if named else 0
    return min(max(step, 0), sa.FINAL)


def _stint_mean(laps: list[LapTelemetry]) -> float | None:
    times = [float(lap.facts.lap_time_s) for lap in laps if lap.facts.lap_time_s]
    return sum(times) / len(times) if times else None


def _recorded(lap: LapTelemetry) -> float | None:
    """When the file of a lap was written, in seconds of the clock (``None``: no file)."""
    try:
        return Path(lap.source_path).stat().st_mtime if lap.source_path else None
    except OSError:
        return None


def default_save_folder() -> Path:
    """Where a proposed set-up is offered to be saved.

    The folder the last one went to, or the application's own. Never the
    folder of the game: what goes there is put there by the driver.
    """
    last = str(app_settings().value(KEY_SAVE_DIR, "") or "")
    if last and Path(last).is_dir():
        return Path(last)
    return setups_dir()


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

    #: The box of the card was ticked or unticked.
    included_changed = Signal()

    def __init__(
        self,
        advice: sa.Advice,
        rank: int,
        *,
        can_include: bool,
        included: bool = False,
        why_not: str = "",
        left_for: str = "",
    ) -> None:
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

        # Left for a later calibration: said, and no box to put it in this one.
        self._left_for = left_for
        if left_for:
            later = QLabel(left_for, self)
            later.setWordWrap(True)
            later.setStyleSheet(f"color: {SECONDARY_TEXT_COLOR}; font-style: italic;")
            layout.addWidget(later)

        self._include: QCheckBox | None = None
        if change is not None and not left_for:
            self._include = QCheckBox(tr("Put this change in the proposed set-up"), self)
            self._include.setEnabled(can_include)
            self._include.setChecked(can_include and included)
            self._include.setToolTip(why_not)
            self._include.toggled.connect(lambda _on: self.included_changed.emit())
            layout.addWidget(self._include)

    # What the card says (read by the tests).
    def title_text(self) -> str:
        return self._title.text()

    def lines(self) -> list[tuple[str, str]]:
        return list(self._lines)

    def note_text(self) -> str:
        return self._note

    def left_for_text(self) -> str:
        """Why it is not part of this calibration ("" when it is)."""
        return self._left_for

    def can_include(self) -> bool:
        return self._include is not None and self._include.isEnabled()

    def is_included(self) -> bool:
        return self._include is not None and self._include.isChecked()

    def set_included(self, on: bool) -> None:
        if self._include is not None and self._include.isEnabled():
            self._include.setChecked(on)


class SetupPage(QWidget):
    """What to change in the set-up, from the laps of the selection."""

    def __init__(self, lap_set: LapSet, signals: SignalBus, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._lap_set = lap_set  # kept: the page reads it whenever it is shown
        self._signals = signals
        self._car = ""
        self._file: Path | None = None
        self._setup: CarSetup | None = None
        self._setup_problem = ""
        self._message = ""
        self._cards: list[AdviceCard] = []
        self._later_cards: list[AdviceCard] = []
        self._left_out = 0
        self._dirty = True
        #: Calibrations the set-up given has been through, and what is
        #: remembered of it when the application saved it.
        self._done = 0
        self._known: dict[str, Any] | None = None
        #: The calibration on show.
        self._step = sa.BASE
        self._finished = False
        #: The set-up given was saved after the laps on show: its stint is still to come.
        self._waiting = False
        self.setAcceptDrops(True)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(12, 10, 12, 8)
        outer.setSpacing(8)
        question = QLabel(tr("What should I change in the set-up?"), self)
        question.setStyleSheet(f"color: {TEXT_COLOR}; font-size: 11pt; font-weight: 600;")
        outer.addWidget(question)
        how = QLabel(
            tr(
                "The set-up is worked out in three calibrations, each read from a stint of "
                "{laps} flying laps driven with the set-up of the one before. At each one, give "
                "the set-up file of the selected laps: it tells what most of them show, over "
                "the whole lap, and gives you back the set-up for the next stint. What comes "
                "out is meant as a stable base, to take further from there to your own "
                "driving. It reads nothing from the game and writes nothing to it."
            ).format(laps=STINT_LAPS),
            self,
        )
        how.setWordWrap(True)
        how.setStyleSheet(f"color: {SECONDARY_TEXT_COLOR};")
        outer.addWidget(how)

        # Where the work is: the three calibrations, the one on show marked.
        steps = QHBoxLayout()
        steps.setSpacing(6)
        self._step_lbls: list[QLabel] = []
        for step in sa.CALIBRATIONS:
            label = QLabel("", self)
            label.setToolTip(calibration_about(step).capitalize() + ".")
            self._step_lbls.append(label)
            steps.addWidget(label)
        steps.addStretch(1)
        outer.addLayout(steps)
        # What the page is waiting for from the driver.
        self._ask_lbl = QLabel("", self)
        self._ask_lbl.setWordWrap(True)
        self._ask_lbl.setStyleSheet(f"color: {TEXT_COLOR};")
        outer.addWidget(self._ask_lbl)

        controls = QHBoxLayout()
        controls.setSpacing(8)
        controls.addWidget(QLabel(tr("Set-up of these laps:"), self))
        self._file_lbl = QLabel("", self)
        self._file_lbl.setStyleSheet(f"color: {TEXT_COLOR}; font-weight: 600;")
        controls.addWidget(self._file_lbl)
        self._choose = QPushButton(tr("Choose the set-up file…"), self)
        self._choose.setToolTip(
            tr(
                "LFS does not say which set-up a lap was driven with: give its file (you can "
                "also drop it on this page). LFS keeps them in data\\setups of its folder, "
                "as CAR_name.set; the set-ups that come with LFS have no file until you save "
                "them under a name in the garage. The application only reads the file you "
                "give it."
            )
        )
        controls.addWidget(self._choose)
        self._remove = QPushButton(tr("Remove"), self)
        controls.addWidget(self._remove)
        controls.addStretch(1)
        outer.addLayout(controls)

        self._laps_lbl = QLabel("", self)
        self._laps_lbl.setStyleSheet(f"color: {SECONDARY_TEXT_COLOR};")
        outer.addWidget(self._laps_lbl)
        # What the gears make of the engine over these laps: said whether or
        # not there is anything to change, so that a driver sees what that
        # part of the set-up is worth.
        self._gearing_lbl = QLabel("", self)
        self._gearing_lbl.setWordWrap(True)
        self._gearing_lbl.setStyleSheet(f"color: {SECONDARY_TEXT_COLOR};")
        self._gearing_lbl.hide()
        outer.addWidget(self._gearing_lbl)
        # What the brakes make of the tyres over these laps, said the same way.
        self._braking_lbl = QLabel("", self)
        self._braking_lbl.setWordWrap(True)
        self._braking_lbl.setStyleSheet(f"color: {SECONDARY_TEXT_COLOR};")
        self._braking_lbl.hide()
        outer.addWidget(self._braking_lbl)
        # The stint on show against the one its set-up was read from.
        self._pace_lbl = QLabel("", self)
        self._pace_lbl.setWordWrap(True)
        self._pace_lbl.setStyleSheet(f"color: {SECONDARY_TEXT_COLOR};")
        self._pace_lbl.hide()
        outer.addWidget(self._pace_lbl)
        self._warning = QLabel("", self)
        self._warning.setWordWrap(True)
        self._warning.setStyleSheet(f"color: {KPI_LEVEL_COLORS['warn']};")
        self._warning.hide()
        outer.addWidget(self._warning)

        # The set-up proposed: what goes into it, and the button that gives the file.
        proposal = QFrame(self)
        proposal.setObjectName("proposal")
        proposal.setStyleSheet(
            f"#proposal {{ background: {TILE_COLOR}; border: 1px solid {GRID_COLOR};"
            " border-radius: 5px; }"
        )
        bar = QHBoxLayout(proposal)
        bar.setContentsMargins(14, 8, 14, 8)
        said = QVBoxLayout()
        said.setSpacing(2)
        self._proposal_lbl = QLabel("", proposal)
        self._proposal_lbl.setWordWrap(True)
        said.addWidget(self._proposal_lbl)
        self._status = QLabel("", proposal)
        self._status.setWordWrap(True)
        self._status.setStyleSheet(f"color: {SECONDARY_TEXT_COLOR};")
        self._status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self._status.hide()
        said.addWidget(self._status)
        bar.addLayout(said, 1)
        self._save = QPushButton(tr("Save the proposed set-up…"), proposal)
        bar.addWidget(self._save, 0, Qt.AlignmentFlag.AlignTop)
        outer.addWidget(proposal)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._body = QWidget(scroll)
        self._body_layout = QVBoxLayout(self._body)
        self._body_layout.setContentsMargins(0, 0, 6, 0)
        self._body_layout.setSpacing(8)
        scroll.setWidget(self._body)
        outer.addWidget(scroll, 1)

        self._choose.clicked.connect(self._on_choose)
        self._remove.clicked.connect(lambda: self.choose_setup_file(None))
        self._save.clicked.connect(self.save_proposal)
        lap_set.changed.connect(self._on_laps)
        signals.reference_lap_changed.connect(self._on_laps)
        self._show_file()
        self._show_steps(sa.BASE)
        self._show_proposal()

    # ------------------------------------------------------------------
    # What the page says (read by the tests)
    # ------------------------------------------------------------------

    def cards(self) -> list[AdviceCard]:
        """The cards of the calibration on show."""
        return list(self._cards)

    def later_cards(self) -> list[AdviceCard]:
        """What the laps also show and is left for a later calibration."""
        return list(self._later_cards)

    def calibration(self) -> int:
        """The calibration on show: 1, 2 or 3."""
        return self._step

    def is_finished(self) -> bool:
        """No calibration asks for anything more on the laps on show."""
        return self._finished

    def steps_text(self) -> list[str]:
        return [label.text() for label in self._step_lbls]

    def ask_text(self) -> str:
        """What the page is waiting for from the driver."""
        return self._ask_lbl.text()

    def pace_text(self) -> str:
        """The stint against the one before ("" when there is nothing to compare)."""
        return "" if self._pace_lbl.isHidden() else self._pace_lbl.text()

    def laps_text(self) -> str:
        return self._laps_lbl.text()

    def warning_text(self) -> str:
        return "" if self._warning.isHidden() else self._warning.text()

    def gearing_text(self) -> str:
        """What is said of the gears over these laps ("" when the laps do not say)."""
        return "" if self._gearing_lbl.isHidden() else self._gearing_lbl.text()

    def braking_text(self) -> str:
        """What is said of the braking over these laps ("" when the laps do not say)."""
        return "" if self._braking_lbl.isHidden() else self._braking_lbl.text()

    def message_text(self) -> str:
        """The text shown in place of the advice, when there is none."""
        return self._message

    def setup(self) -> CarSetup | None:
        return self._setup

    def setup_file(self) -> Path | None:
        """The set-up file given for the laps on show (``None``: none)."""
        return self._file

    def file_text(self) -> str:
        return self._file_lbl.text()

    def proposal_text(self) -> str:
        return self._proposal_lbl.text()

    def status_text(self) -> str:
        return "" if self._status.isHidden() else self._status.text()

    def can_save(self) -> bool:
        return self._save.isEnabled()

    # ------------------------------------------------------------------
    # The laps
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

    def _sizing(self, laps: list[LapTelemetry], braking: BrakingReview) -> BrakeSizing | None:
        """The sizing of the brakes of ``laps``, with the brake balance of the set-up given."""
        balance = float(self._setup.brake_balance_front_pct) if self._setup is not None else None
        held = sa.pedal_held(laps)
        return size_brakes(laps, braking, balance_front_pct=balance, pedal_held=held)

    def _on_laps(self, *_args) -> None:
        self._dirty = True
        if self.isVisible():
            self._refresh()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if self._dirty:
            self._refresh()

    # ------------------------------------------------------------------
    # The set-up file the driver gives
    # ------------------------------------------------------------------

    def _remembered(self) -> dict[str, str]:
        try:
            found = json.loads(str(app_settings().value(KEY_FILES, "{}")))
        except ValueError:
            return {}
        return {str(k): str(v) for k, v in found.items()} if isinstance(found, dict) else {}

    def _remember(self, car: str, path: Path | None) -> None:
        if not car:
            return
        remembered = self._remembered()
        if path is None:
            remembered.pop(car, None)
        else:
            remembered[car] = str(path)
        app_settings().setValue(KEY_FILES, json.dumps(remembered))

    def _read_setup(self) -> None:
        self._setup = None
        self._setup_problem = ""
        self._done, self._known = 0, None
        if self._file is None:
            return
        try:
            self._setup = read_setup(self._file)
        except (OSError, SetupError) as exc:
            LOG.warning("the set-up %s cannot be read: %s", self._file, exc)
            self._setup_problem = tr("That set-up file cannot be read: {error}").format(error=exc)
            return
        self._done = calibrations_done(self._file)
        self._known = remembered_setup(self._file)

    def _show_file(self) -> None:
        if self._file is None:
            self._file_lbl.setText(tr("none given"))
            self._file_lbl.setToolTip("")
        else:
            self._file_lbl.setText(self._file.name)
            self._file_lbl.setToolTip(str(self._file))
        self._remove.setEnabled(self._file is not None)

    def choose_setup_file(self, path: Path | str | None) -> None:
        """Take ``path`` as the set-up the laps were driven with (``None``: none)."""
        self._file = Path(path) if path else None
        self._remember(self._car, self._file)
        self._read_setup()
        self._show_file()
        self._hide_status()
        self._refresh()

    def _on_choose(self) -> None:
        start = self._file.parent if self._file is not None else Path()
        chosen, _filter = QFileDialog.getOpenFileName(
            self, tr("Set-up file of these laps"), str(start), tr("LFS set-ups (*.set)")
        )
        if chosen:
            self.choose_setup_file(chosen)

    @staticmethod
    def _dropped_setup(mime) -> Path | None:
        """The one ``.set`` file dragged over the page, if that is what it is."""
        urls = mime.urls() if mime.hasUrls() else []
        if len(urls) != 1 or not urls[0].isLocalFile():
            return None
        path = Path(urls[0].toLocalFile())
        return path if path.suffix.lower() == ".set" else None

    def dragEnterEvent(self, event) -> None:
        if self._dropped_setup(event.mimeData()) is not None:
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:
        path = self._dropped_setup(event.mimeData())
        if path is not None:
            event.acceptProposedAction()
            self.choose_setup_file(path)

    # ------------------------------------------------------------------
    # The advice
    # ------------------------------------------------------------------

    def _clear(self) -> None:
        self._cards = []
        self._later_cards = []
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
        self._show_proposal()

    def _heading(self, text: str) -> None:
        label = QLabel(text, self._body)
        label.setStyleSheet(
            f"color: {SECONDARY_TEXT_COLOR}; font-size: 8pt; font-weight: 600; padding-top: 4px;"
        )
        self._body_layout.addWidget(label)

    def _show_steps(self, step: int, *, finished: bool = False) -> None:
        """Mark calibration ``step`` as the one on show (all of them done when ``finished``)."""
        self._step, self._finished = step, finished
        for number, label in zip(sa.CALIBRATIONS, self._step_lbls, strict=True):
            name = f"{number} · {calibration_name(number)}"
            done, now = finished or number < step, number == step and not finished
            label.setText(f"✓ {name}" if done else name)
            ink = BG_COLOR if now else (TEXT_COLOR if done else MUTED_COLOR)
            fill, edge = (CURSOR_COLOR, CURSOR_COLOR) if now else (TILE_COLOR, GRID_COLOR)
            label.setStyleSheet(
                f"color: {ink}; background: {fill}; border: 1px solid {edge};"
                f" border-radius: 3px; padding: 2px 9px; font-size: 9pt;"
                f" font-weight: {700 if now else 400};"
            )

    def _ask(self, text: str) -> None:
        self._ask_lbl.setText(text)

    def _waiting_for_its_stint(self, laps: list[LapTelemetry]) -> bool:
        """The set-up given was saved after every one of ``laps`` was recorded.

        They cannot have been driven with it: the calibration that
        follows is waiting for its stint. Only said of a set-up the
        application saved, and of laps that have a file.
        """
        saved = float((self._known or {}).get("saved") or 0.0)
        recorded = [_recorded(lap) for lap in laps]
        return bool(saved) and all(when is not None and when < saved for when in recorded)

    def _take_car(self, car: str) -> None:
        """The laps are of another car: its set-up file is the one given for it."""
        if car == self._car:
            return
        given_before_any_lap = not self._car and self._file is not None
        self._car = car
        if given_before_any_lap:
            self._remember(car, self._file)
            return
        remembered = self._remembered().get(car, "")
        self._file = Path(remembered) if remembered and Path(remembered).is_file() else None
        self._read_setup()
        self._show_file()
        self._hide_status()

    def _refresh(self) -> None:
        self._dirty = False
        self._clear()
        self._message = ""
        laps = self.laps()
        self._take_car(str(laps[0].facts.car or "") if laps else "")
        car = self._car
        self._warning.hide()
        self._gearing_lbl.hide()
        self._braking_lbl.hide()
        self._pace_lbl.hide()
        self._waiting = False
        coming = min(self._done + 1, sa.FINAL)
        if not laps:
            self._laps_lbl.setText("")
            self._show_steps(coming)
            if self._file is None:
                asked = tr(
                    "Drive {laps} flying laps with your set-up, select them in the Captures "
                    "panel and give its file."
                )
            else:
                asked = tr(
                    "Drive {laps} flying laps with {name} and select them in the Captures panel."
                )
            self._ask(
                f"{calibration_title(coming)}. "
                + asked.format(laps=STINT_LAPS, name=self._file.name if self._file else "")
            )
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
        gearing = review_gears(laps)
        if gearing is not None:
            text = tr(
                "Gearbox: at full throttle the gears keep {pct:.1f} % of the engine's peak "
                "power on tap, and at the top speed of the lap ({kmh:.0f} km/h) the engine "
                "has {top:.0f} % of it in top gear."
            ).format(
                pct=gearing.power_pct, kmh=3.6 * gearing.top_speed_ms, top=gearing.top_power_pct
            )
            if not sa.gearing_worth_changing(gearing):
                text += " " + tr(
                    "The most other gears would keep is {best:.1f} %: too little to show in "
                    "the lap time."
                ).format(best=gearing.best_power_pct)
            self._gearing_lbl.setText(text)
            self._gearing_lbl.show()
        braking = review_braking(laps)
        if braking is not None:
            self._braking_lbl.setText(
                tr("Brakes: {text}").format(text=braking_text(braking, self._sizing(laps, braking)))
            )
            self._braking_lbl.show()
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
        other = self._setup.car.upper() if self._setup is not None else ""
        if other and car and other != car.upper():
            warnings.append(
                tr(
                    "That set-up file is named for the {other} and the laps are of the "
                    "{car}: check that it is the right one."
                ).format(other=other, car=car)
            )
        waiting = self._file is not None and self._waiting_for_its_stint(laps)
        self._waiting = waiting
        if (
            not waiting
            and self._setup is not None
            and same_gearbox(laps, self._setup.gears()) is False
        ):
            warnings.append(
                tr(
                    "The gears of these laps are not spaced like the ones in this file: "
                    "they look driven with another set-up. Give the file they were driven with."
                )
            )
        if warnings:
            self._warning.setText(" ".join(warnings))
            self._warning.show()

        if waiting and self._file is not None:
            # Saved after these laps: the next calibration has no stint yet.
            self._show_steps(coming)
            self._ask(
                f"{calibration_title(coming)}. "
                + tr("It is waiting for its stint: {laps} flying laps driven with {name}.").format(
                    laps=STINT_LAPS, name=self._file.name
                )
            )
            self._say(
                tr(
                    "{name} was saved after these laps were recorded: they were not driven "
                    "with it. Put it in LFS (copy it to data\\setups of your LFS folder and "
                    "choose it in the garage), drive {laps} flying laps with it and select "
                    "them here."
                ).format(name=self._file.name, laps=STINT_LAPS)
            )
            return

        before = (self._known or {}).get("mean_s")
        now = _stint_mean(laps)
        if before and now:
            self._pace_lbl.setText(pace_text(now, float(before)))
            self._pace_lbl.show()

        calibration = sa.calibrate(laps, self._setup, self._done)
        step = calibration.step
        self._show_steps(step, finished=calibration.finished)
        passed = ""
        if calibration.passed and not calibration.finished:
            names = ", ".join(calibration_name(number) for number in calibration.passed)
            passed = " " + tr("Nothing to change on these laps in: {names}.").format(names=names)
        if calibration.finished:
            self._ask(
                tr(
                    "The three calibrations ask for nothing more on these laps: this set-up "
                    "is your base. From here it is taken further to your own driving."
                )
            )
        elif self._setup is None:
            self._ask(
                f"{calibration_title(step)}: {calibration_about(step)}.{passed} "
                + tr("Give the set-up file these laps were driven with.")
            )
        elif step < sa.FINAL:
            self._ask(
                f"{calibration_title(step)}: {calibration_about(step)}.{passed} "
                + tr(
                    "Save the proposed set-up, drive {laps} flying laps with it and select "
                    "them here: the next calibration is read from them."
                ).format(laps=STINT_LAPS)
            )
        else:
            self._ask(
                f"{calibration_title(step)}: {calibration_about(step)}.{passed} "
                + tr(
                    "Save the proposed set-up and drive it: bring another stint whenever "
                    "you want it read again."
                )
            )
        if not calibration.advice:
            self._say(
                tr(
                    "The laps show nothing to put right: as far as these rules can read, "
                    "the set-up is a sound base for the way these laps were driven."
                )
            )
            return

        no_file = tr("Give the set-up file of these laps: the change is made on a copy of it.")
        no_setting = tr("This set-up has no such setting to move.")
        self._heading(tr("WHAT THE LAPS SHOW, WHAT UNSETTLES THE CAR MOST FIRST"))
        for rank, item in enumerate(calibration.advice, start=1):
            writable = item.change is not None and item.change.has_value
            why_not = no_file if self._setup is None else ("" if writable else no_setting)
            card = AdviceCard(
                item,
                rank,
                can_include=writable and self._setup is not None,
                included=True,
                why_not=why_not,
            )
            card.included_changed.connect(self._on_included)
            self._cards.append(card)
            self._body_layout.addWidget(card)
        if calibration.later:
            self._heading(tr("ALSO IN THESE LAPS, LEFT FOR A LATER CALIBRATION"))
        for rank, item in enumerate(calibration.later, start=len(calibration.advice) + 1):
            left_for = tr(
                "Left for calibration {step} ({name}): it is read again from the laps driven "
                "with the set-up of this one, which may change it."
            ).format(step=item.step, name=calibration_name(item.step))
            card = AdviceCard(item, rank, can_include=False, left_for=left_for)
            self._later_cards.append(card)
            self._body_layout.addWidget(card)
        self._body_layout.addStretch(1)
        self._show_proposal()

    # ------------------------------------------------------------------
    # The set-up proposed
    # ------------------------------------------------------------------

    def proposed_changes(self) -> list[sa.Change]:
        """The changes ticked to go into the proposed set-up, the first card first."""
        return [
            card.advice.change
            for card in self._cards
            if card.is_included() and card.advice.change is not None
        ]

    def _on_included(self) -> None:
        self._hide_status()
        self._show_proposal()

    def _hide_status(self) -> None:
        self._status.setText("")
        self._status.hide()

    def _say_status(self, text: str) -> None:
        self._status.setText(text)
        self._status.show()

    def _show_proposal(self) -> None:
        changes = self.proposed_changes()
        if self._setup is None:
            text = tr(
                "Give the set-up file of these laps and you get back a file with the "
                "set-up proposed."
            )
        elif self._waiting:
            text = tr("Nothing is proposed until the stint driven with this set-up is here.")
        elif not any(card.can_include() for card in self._cards):
            text = tr("Nothing to change: the set-up proposed is the one you gave.")
        elif not changes:
            text = tr("Nothing is ticked to go into the proposed set-up.")
        else:
            text = tr("The proposed set-up: yours with {changes}.").format(
                changes="; ".join(f"{parameter_name(c)} {change_value(c)}" for c in changes)
            )
        self._proposal_lbl.setText(text)
        self._save.setEnabled(self._setup is not None and bool(changes))

    def _ask_save_path(self, proposed: Path) -> Path | None:
        chosen, _filter = QFileDialog.getSaveFileName(
            self,
            tr("Save the proposed set-up"),
            str(proposed),
            tr("LFS set-ups (*.set)"),
            options=QFileDialog.Option.DontConfirmOverwrite,
        )
        return Path(chosen) if chosen else None

    def save_proposal(self, *_args) -> Path | None:
        """Write the set-up given with the ticked changes made, as a new file.

        Where the driver says: the folder offered is the application's
        own (or the last one used), never the folder of the game. A file
        that exists is never written over.
        """
        setup, changes, given = self._setup, self.proposed_changes(), self._file
        if setup is None or given is None or not changes:
            return None
        car = (setup.car or self._car).upper()
        folder = default_save_folder()
        with contextlib.suppress(OSError):
            folder.mkdir(parents=True, exist_ok=True)
        step = self._step
        chosen = self._ask_save_path(folder / proposed_file_name(car, given, step))
        if chosen is None:
            return None
        name = chosen.name if chosen.suffix.lower() == ".set" else f"{chosen.name}.set"
        if car and not name.upper().startswith(f"{car}_"):
            name = f"{car}_{name}"  # LFS lists a set-up under the car its name starts with
        target = chosen.with_name(name)
        try:
            proposed = setup
            for change in changes:
                proposed = sa.apply_change(proposed, change)
            write_setup(target, proposed)
        except FileExistsError:
            self._say_status(
                tr(
                    "There is a file called {name} there already: give this one another name."
                ).format(name=target.name)
            )
            return None
        except (OSError, ValueError) as exc:
            LOG.warning("the set-up %s could not be saved: %s", target, exc)
            self._say_status(tr("It could not be saved: {error}").format(error=exc))
            return None
        app_settings().setValue(KEY_SAVE_DIR, str(target.parent))
        remember_setup(target, step, _stint_mean(self.laps()))
        # The work goes on with the set-up saved: the page now waits for its stint.
        self.choose_setup_file(target)
        self._say_status(
            tr(
                "Saved: {path}. Copy it to data\\setups of your LFS folder, choose it in "
                "the garage and drive {laps} flying laps with it: they are read with this "
                "file, which is now the one given."
            ).format(path=target, laps=STINT_LAPS)
        )
        return target


__all__ = [
    "KEY_DEVELOPMENT",
    "KEY_FILES",
    "KEY_SAVE_DIR",
    "MIN_LAPS",
    "STINT_LAPS",
    "AdviceCard",
    "SetupPage",
    "braking_text",
    "calibration_about",
    "calibration_name",
    "calibration_title",
    "calibrations_done",
    "change_value",
    "cost_text",
    "default_save_folder",
    "driver_text",
    "evidence_text",
    "expected_text",
    "garage_place",
    "gear_name",
    "pace_text",
    "parameter_name",
    "proposed_file_name",
    "remember_setup",
    "remembered_setup",
]
