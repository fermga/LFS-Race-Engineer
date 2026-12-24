"""The subjects, figures and sections of the Studio analysis pages.

One :class:`~.question_page.PageSpec` per page, in the order of the tabs.
The texts are English, marked with ``tr_noop`` and translated when the
page is built. The figures come from :mod:`lfs_telemetry.telemetry.lap_kpis`;
what "locked", "spinning", "sliding" and "at the limit" mean is decided
there and in :mod:`lfs_telemetry.telemetry.tyre_state`, not here.
"""

from __future__ import annotations

from ...telemetry import LapTelemetry
from ...telemetry import lap_kpis as kpis
from ..i18n import tr, tr_noop
from .question_page import CORNERS, GRAPH, WHEELS, XY, ChartGroup, PageSpec, Section, Tile

_FL_FR_RL_RR = ("FL", "FR", "RL", "RR")


def _wheels(pattern: str) -> tuple[str, ...]:
    """The four columns of ``pattern`` (the wheel written as ``*``), front left first."""
    return tuple(pattern.replace("*", wheel) for wheel in _FL_FR_RL_RR)


def _hottest_wheel(lap: LapTelemetry) -> str:
    return kpis.hottest_tyre(lap)[0]


def _balance_word(lap: LapTelemetry) -> str:
    """The balance in a word, for the note of its figure."""
    balance = kpis.cornering_balance(lap).value
    if balance is None:
        return ""
    if abs(balance) < 0.5:
        return tr("neutral")
    return tr("understeer") if balance > 0 else tr("oversteer")


SUMMARY = PageSpec(
    key="summary",
    title=tr_noop("Summary"),
    tiles=(
        Tile("lap", tr_noop("Lap time"), kpis.lap_time),
        Tile("top", tr_noop("Top speed"), kpis.top_speed),
        Tile("full", tr_noop("At full throttle"), kpis.full_throttle_share),
        Tile("braking", tr_noop("On the brakes"), kpis.braking_share),
        Tile("limit", tr_noop("At the limit"), kpis.at_the_limit_share),
        Tile("balance", tr_noop("Balance in corners"), kpis.cornering_balance, note=_balance_word),
    ),
    sections=(
        Section(
            tr_noop("Corner by corner"),
            tr_noop(
                "Distances are measured from the apex. Brackets compare with the reference lap."
            ),
            CORNERS,
            (),
        ),
        Section(
            tr_noop("Speed"),
            tr_noop(
                "The numbered bands match the corners on the map. Compare entry speed, the "
                "lowest speed and how much speed each lap carries out onto the straight."
            ),
            GRAPH,
            ("speed_ms",),
        ),
        Section(
            tr_noop("Throttle and brake"),
            tr_noop(
                "Read the two pedals together. The space between releasing the brake and "
                "picking up the throttle shows where the car rolls freely. Compare that "
                "stretch with the reference."
            ),
            GRAPH,
            ("throttle", "brake"),
        ),
        Section(
            tr_noop("Steering"),
            tr_noop(
                "The trace shows the angle of the steered wheels. Changes of direction "
                "within the same corner can reveal corrections. Compare them with speed and "
                "pedal use."
            ),
            GRAPH,
            ("input_steer",),
        ),
    ),
)

TYRES = PageSpec(
    key="tyres",
    title=tr_noop("Tyres"),
    groups=(
        ChartGroup(tr_noop("Grip and load"), (0, 5)),
        ChartGroup(tr_noop("Slip events"), (1, 2, 3)),
        ChartGroup(tr_noop("Heat and load"), (4, 5)),
    ),
    tiles=(
        Tile("limit", tr_noop("At the limit"), kpis.at_the_limit_share),
        Tile("locked", tr_noop("Locked"), lambda lap: kpis.flag_seconds(lap, "wheel_*_lockup")),
        Tile(
            "spinning",
            tr_noop("Wheelspin"),
            lambda lap: kpis.flag_seconds(lap, "wheel_*_wheelspin"),
        ),
        Tile("sliding", tr_noop("Sliding"), lambda lap: kpis.flag_seconds(lap, "wheel_*_sliding")),
        Tile(
            "hottest",
            tr_noop("Hottest tyre"),
            lambda lap: kpis.hottest_tyre(lap)[1],
            note=_hottest_wheel,
        ),
    ),
    sections=(
        Section(
            tr_noop("Tyre contact patch slip"),
            tr_noop(
                "LFS reports the share of the tyre contact patch that is sliding. A reading "
                "of 95% or more counts towards time at the grip limit. Check the three "
                "event charts to see whether a wheel also locked, spun or slid sideways."
            ),
            WHEELS,
            ("wheel_*_slip_fraction",),
        ),
        Section(
            tr_noop("Locked under braking"),
            tr_noop(
                "Each filled lane marks a wheel braking hard enough to turn too slowly for "
                "the car’s speed. Compare the first affected wheel with the brake pedal "
                "trace. Simultaneous events count once in the lap total."
            ),
            GRAPH,
            _wheels("wheel_*_lockup"),
        ),
        Section(
            tr_noop("Wheelspin"),
            tr_noop(
                "A filled lane marks a wheel spinning too fast for the car’s speed. Check "
                "when it starts relative to throttle application and how long it lasts on "
                "corner exit."
            ),
            GRAPH,
            _wheels("wheel_*_wheelspin"),
        ),
        Section(
            tr_noop("Sliding sideways"),
            tr_noop(
                "A filled lane marks excessive sideways slip. Compare the front and rear "
                "lanes at the same distance to see which axle starts sliding first."
            ),
            GRAPH,
            _wheels("wheel_*_sliding"),
        ),
        Section(
            tr_noop("Tyre temperature"),
            tr_noop(
                "Air temperature inside the four tyres changes gradually. Compare the left "
                "and right tyres of each axle at the same point. The hottest tyre figure "
                "above averages the last two seconds."
            ),
            WHEELS,
            ("wheel_*_air_temp_c",),
        ),
        Section(
            tr_noop("Load on each tyre"),
            tr_noop(
                "The four plots share a scale. Watch where load moves from the rear wheels "
                "to the front under braking, or between sides in a corner. Read it "
                "alongside the grip and slip traces."
            ),
            WHEELS,
            ("wheel_*_vertical_load_n",),
        ),
    ),
)

BALANCE = PageSpec(
    key="balance",
    title=tr_noop("Handling balance"),
    groups=(
        ChartGroup(tr_noop("Turn-in"), (0, 1, 2)),
        ChartGroup(tr_noop("Slip angles"), (0, 3)),
        ChartGroup(tr_noop("G-G · full lap"), (4,)),
    ),
    tiles=(
        Tile("balance", tr_noop("Balance in corners"), kpis.cornering_balance, note=_balance_word),
        Tile(
            "front",
            tr_noop("Front sliding"),
            lambda lap: kpis.flag_seconds(lap, "wheel_*_sliding", kpis.FRONT),
        ),
        Tile(
            "rear",
            tr_noop("Rear sliding"),
            lambda lap: kpis.flag_seconds(lap, "wheel_*_sliding", kpis.REAR),
        ),
        Tile("lateral", tr_noop("Peak lateral"), kpis.peak_lateral_g),
        Tile("cornering", tr_noop("In corners"), kpis.cornering_share),
    ),
    sections=(
        Section(
            tr_noop("Slip angle balance"),
            tr_noop(
                "Estimated front slip angle minus rear slip angle. Positive values mean more "
                "slip at the front. The lap summary uses the median where lateral acceleration "
                "reaches at least 0.5 g in either direction."
            ),
            GRAPH,
            ("slip_angle_balance_rad",),
        ),
        Section(
            tr_noop("Measured and theoretical rotation"),
            tr_noop(
                "Compare the measured and theoretical rates of rotation in the same turn. "
                "When both have the same sign, the line farther from zero represents faster "
                "rotation. The theoretical trace is an estimate based on steering and "
                "speed."
            ),
            GRAPH,
            ("yaw_rate_rads", "yaw_rate_theoretical_rads"),
        ),
        Section(
            tr_noop("Steering"),
            tr_noop(
                "Compare wheel angle and rotation at the same speed. More steering with "
                "little extra rotation can indicate understeer. Confirm it against front "
                "and rear slip."
            ),
            GRAPH,
            ("input_steer",),
        ),
        Section(
            tr_noop("Sideslip of the car"),
            tr_noop(
                "This angle measures how far the direction of travel differs from the "
                "direction the car points. Compare its peaks with steering corrections and "
                "rear slip."
            ),
            GRAPH,
            ("beta_deg",),
        ),
        Section(
            tr_noop("G-G diagram"),
            tr_noop(
                "Each dot is one sample. Horizontal distance from the centre shows "
                "cornering. Vertical distance shows acceleration or braking. The outline "
                "shows the combinations reached on these laps."
            ),
            XY,
            ("accel_lat_mps2", "accel_long_mps2"),
        ),
    ),
)

BRAKES = PageSpec(
    key="brakes",
    title=tr_noop("Brakes"),
    groups=(
        ChartGroup(tr_noop("Pedal response"), (0, 1, 2)),
        ChartGroup(tr_noop("Bias and lockup"), (1, 3, 4)),
        ChartGroup(tr_noop("Brake power"), (0, 1, 5)),
    ),
    tiles=(
        Tile("peak", tr_noop("Peak braking"), kpis.peak_braking_g),
        Tile("share", tr_noop("On the brakes"), kpis.braking_share),
        Tile("applications", tr_noop("Brake applications"), kpis.brake_applications),
        Tile(
            "front",
            tr_noop("Front locked"),
            lambda lap: kpis.flag_seconds(lap, "wheel_*_lockup", kpis.FRONT),
        ),
        Tile(
            "rear",
            tr_noop("Rear locked"),
            lambda lap: kpis.flag_seconds(lap, "wheel_*_lockup", kpis.REAR),
        ),
        Tile("bias", tr_noop("Front share of braking"), kpis.brake_bias_front),
    ),
    sections=(
        Section(
            tr_noop("Speed"),
            tr_noop(
                "Compare the speed before braking and the minimum in the corner. Use the "
                "pedal trace to separate lifting off the throttle from applying the brakes."
            ),
            GRAPH,
            ("speed_ms",),
        ),
        Section(
            tr_noop("Brake pedal"),
            tr_noop(
                "Follow the first rise, peak and release. Compare the release with turn-in "
                "and check whether any wheel locks during the same interval."
            ),
            GRAPH,
            ("brake",),
        ),
        Section(
            tr_noop("Longitudinal acceleration"),
            tr_noop(
                "Negative values mean slowing down and positive values mean speeding up. "
                "The peak braking tile shows the magnitude as a positive number. Compare "
                "the trace with the pedal to distinguish braking from lifting off."
            ),
            GRAPH,
            ("accel_long_mps2",),
        ),
        Section(
            tr_noop("Locked under braking"),
            tr_noop(
                "Each filled lane marks a wheel braking hard enough to turn too slowly for "
                "the car’s speed. Compare the first affected wheel with the brake pedal "
                "trace. Simultaneous events count once in the lap total."
            ),
            GRAPH,
            _wheels("wheel_*_lockup"),
        ),
        Section(
            tr_noop("Front share of the braking force"),
            tr_noop(
                "The measured front braking force is shown as a share of the total. Compare "
                "the straight part of braking with turn-in. The summary uses samples above "
                "30% brake input."
            ),
            GRAPH,
            ("brake_bias_front_real",),
        ),
        Section(
            tr_noop("Brake power"),
            tr_noop(
                "Estimated braking power in kW, based on tyre force and speed when the brake "
                "pedal exceeds 5%. Compare peak power and duration at similar entry speeds. "
                "This does not measure brake temperature."
            ),
            GRAPH,
            ("brake_power_w",),
        ),
    ),
)

SUSPENSION = PageSpec(
    key="suspension",
    title=tr_noop("Suspension"),
    groups=(
        ChartGroup(tr_noop("Travel and damping"), (0, 1)),
        ChartGroup(tr_noop("Attitude and camber"), (2, 3)),
    ),
    tiles=(
        Tile(
            "front",
            tr_noop("Front travel used"),
            lambda lap: kpis.suspension_travel(lap, kpis.FRONT),
        ),
        Tile(
            "rear", tr_noop("Rear travel used"), lambda lap: kpis.suspension_travel(lap, kpis.REAR)
        ),
        Tile("roll", tr_noop("Roll per g"), kpis.roll_per_g),
        Tile("lateral", tr_noop("Peak lateral"), kpis.peak_lateral_g),
    ),
    sections=(
        Section(
            tr_noop("Suspension travel"),
            tr_noop(
                "Compare each wheel’s compression through the same corner. Repeated flat "
                "peaks can indicate restricted travel. Check damper speed and tyre load "
                "before drawing conclusions."
            ),
            WHEELS,
            ("wheel_*_susp_deflect_m",),
        ),
        Section(
            tr_noop("Damper speed"),
            tr_noop(
                "Positive values indicate compression and negative values rebound. A short "
                "spike at one wheel may coincide with a kerb. Compare with the travel trace "
                "at that distance."
            ),
            WHEELS,
            ("wheel_*_susp_speed_mps",),
        ),
        Section(
            tr_noop("Roll and pitch of the body"),
            tr_noop(
                "Roll describes side-to-side lean and pitch describes front-to-rear tilt. "
                "Compare roll with changes of direction and pitch with braking and "
                "acceleration."
            ),
            GRAPH,
            ("roll", "pitch"),
        ),
        Section(
            tr_noop("Camber to the road"),
            tr_noop(
                "This is the angle of each wheel relative to the road as the car moves. "
                "Compare the outside wheels under similar load in left and right turns."
            ),
            WHEELS,
            ("wheel_*_lean_rel_road_rad",),
        ),
    ),
)

ENGINE = PageSpec(
    key="engine",
    title=tr_noop("Engine"),
    groups=(
        ChartGroup(tr_noop("Gear shifts"), (0, 1, 2)),
        ChartGroup(tr_noop("Corner exit"), (0, 3, 4)),
    ),
    tiles=(
        Tile("top", tr_noop("Top speed"), kpis.top_speed),
        Tile("rpm", tr_noop("Highest revs"), kpis.max_rpm),
        Tile("full", tr_noop("At full throttle"), kpis.full_throttle_share),
        Tile("coasting", tr_noop("On neither pedal"), kpis.coasting_share),
        Tile("changes", tr_noop("Gear changes"), kpis.gear_changes),
        Tile("fuel", tr_noop("Fuel used"), kpis.fuel_used),
    ),
    sections=(
        Section(
            tr_noop("Speed"),
            tr_noop(
                "Read speed from the exit of a corner to the next braking point. Compare "
                "with throttle, revs and gear to see where the speed difference starts."
            ),
            GRAPH,
            ("speed_ms",),
        ),
        Section(
            tr_noop("Revs"),
            tr_noop(
                "Compare the revs before and after each shift. Check the gear trace to "
                "distinguish a shift from a lift or a change in wheelspin."
            ),
            GRAPH,
            ("rpm",),
        ),
        Section(
            tr_noop("Gear"),
            tr_noop(
                "Each step is a gear change. Zero is neutral and −1 is reverse. Compare the "
                "shift positions with speed and revs on both laps."
            ),
            GRAPH,
            ("gear_lfs",),
        ),
        Section(
            tr_noop("Throttle"),
            tr_noop(
                "Compare the first application and the point where you reach full throttle. "
                "Check wheelspin alongside the throttle trace on corner exit."
            ),
            GRAPH,
            ("throttle",),
        ),
        Section(
            tr_noop("Wheelspin"),
            tr_noop(
                "A filled lane marks a wheel spinning too fast for the car’s speed. Check "
                "when it starts relative to throttle application and how long it lasts on "
                "corner exit."
            ),
            GRAPH,
            _wheels("wheel_*_wheelspin"),
        ),
    ),
)

#: The pages, in the order of their tabs.
PAGES: tuple[PageSpec, ...] = (SUMMARY, BRAKES, ENGINE, BALANCE, TYRES, SUSPENSION)

__all__ = ["BALANCE", "BRAKES", "ENGINE", "PAGES", "SUMMARY", "SUSPENSION", "TYRES"]
