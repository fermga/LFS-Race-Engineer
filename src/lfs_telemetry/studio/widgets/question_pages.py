"""The question pages of Studio: what each one asks and what it shows.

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
from .question_page import CORNERS, GRAPH, WHEELS, XY, PageSpec, Section, Tile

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
    question=tr_noop("Where do I gain and lose time, and why?"),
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
                "In brackets, the difference to the reference lap. The last column is the "
                "time each corner cost (+) or gave (−): start with the largest."
            ),
            CORNERS,
            (),
        ),
        Section(
            tr_noop("Speed"),
            tr_noop(
                "The shaded bands are the corners, numbered as on the map: compare how each "
                "lap arrives, how low it goes and how it leaves."
            ),
            GRAPH,
            ("speed_ms",),
        ),
        Section(
            tr_noop("Throttle and brake"),
            tr_noop("Where each pedal goes on and comes off around every corner."),
            GRAPH,
            ("throttle", "brake"),
        ),
        Section(
            tr_noop("Steering"),
            tr_noop("How much lock each corner takes, and whether it is corrected on the way."),
            GRAPH,
            ("input_steer",),
        ),
    ),
)

TYRES = PageSpec(
    key="tyres",
    title=tr_noop("Tyres"),
    question=tr_noop("Are the tyres working inside their grip?"),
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
            tr_noop("Grip used by each tyre"),
            tr_noop(
                "100 % is all the tyre has. Flat at 100 % it is past its limit: look below for how."
            ),
            WHEELS,
            ("wheel_*_slip_fraction",),
        ),
        Section(
            tr_noop("Locked under braking"),
            tr_noop("Filled where the wheel turns slower than the road."),
            GRAPH,
            _wheels("wheel_*_lockup"),
        ),
        Section(
            tr_noop("Wheelspin"),
            tr_noop("Filled where a driven wheel turns faster than the road."),
            GRAPH,
            _wheels("wheel_*_wheelspin"),
        ),
        Section(
            tr_noop("Sliding sideways"),
            tr_noop("Filled where the tyre is past its limit in a corner."),
            GRAPH,
            _wheels("wheel_*_sliding"),
        ),
        Section(
            tr_noop("Tyre temperature"),
            tr_noop("The air inside each tyre: it follows the work the tyre does, slowly."),
            WHEELS,
            ("wheel_*_air_temp_c",),
        ),
        Section(
            tr_noop("Load on each tyre"),
            tr_noop("What presses each tyre on the road: more load, more grip, up to a point."),
            WHEELS,
            ("wheel_*_vertical_load_n",),
        ),
    ),
)

BALANCE = PageSpec(
    key="balance",
    title=tr_noop("Handling balance"),
    question=tr_noop("Does the car understeer or oversteer, and where?"),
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
            tr_noop("Front against rear slip"),
            tr_noop(
                "Above zero the front tyres slip more than the rear ones (understeer); "
                "below, the rear ones (oversteer)."
            ),
            GRAPH,
            ("slip_angle_balance_rad",),
        ),
        Section(
            tr_noop("Rotation: what the car does against what the steering asks"),
            tr_noop(
                "Where the measured yaw rate falls short of the neutral one the car "
                "understeers; where it exceeds it, it oversteers."
            ),
            GRAPH,
            ("yaw_rate_rads", "yaw_rate_theoretical_rads"),
        ),
        Section(
            tr_noop("Steering"),
            tr_noop(
                "The angle of the front wheels: more lock with no more rotation is understeer."
            ),
            GRAPH,
            ("input_steer",),
        ),
        Section(
            tr_noop("Sideslip of the car"),
            tr_noop("The angle between where the car points and where it goes."),
            GRAPH,
            ("beta_deg",),
        ),
        Section(
            tr_noop("G-G diagram"),
            tr_noop(
                "Each point is an instant: sideways, the cornering; up and down, traction "
                "and braking. The edge of the cloud is the grip that was used."
            ),
            XY,
            ("accel_lat_mps2", "accel_long_mps2"),
        ),
    ),
)

BRAKES = PageSpec(
    key="brakes",
    title=tr_noop("Brakes"),
    question=tr_noop("Do I brake late, hard and without locking?"),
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
            tr_noop("Where each lap starts to slow down, and how low it goes."),
            GRAPH,
            ("speed_ms",),
        ),
        Section(
            tr_noop("Brake pedal"),
            tr_noop("A quick rise to the peak and a smooth release into the corner."),
            GRAPH,
            ("brake",),
        ),
        Section(
            tr_noop("Deceleration"),
            tr_noop("Below zero the car brakes: how hard, in g."),
            GRAPH,
            ("accel_long_mps2",),
        ),
        Section(
            tr_noop("Locked under braking"),
            tr_noop("Filled where the wheel turns slower than the road."),
            GRAPH,
            _wheels("wheel_*_lockup"),
        ),
        Section(
            tr_noop("Front share of the braking force"),
            tr_noop("What the front axle does of the braking, while braking."),
            GRAPH,
            ("brake_bias_front_real",),
        ),
        Section(
            tr_noop("Brake power"),
            tr_noop("The energy the brakes take out of the car each second."),
            GRAPH,
            ("brake_power_w",),
        ),
    ),
)

SUSPENSION = PageSpec(
    key="suspension",
    title=tr_noop("Suspension"),
    question=tr_noop("Does the suspension work inside its travel?"),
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
            tr_noop("How far each spring is compressed. A flat top is the bump stop."),
            WHEELS,
            ("wheel_*_susp_deflect_m",),
        ),
        Section(
            tr_noop("Damper speed"),
            tr_noop("Above zero the suspension compresses, below it extends."),
            WHEELS,
            ("wheel_*_susp_speed_mps",),
        ),
        Section(
            tr_noop("Roll and pitch of the body"),
            tr_noop("How much the body leans in the corners and dives under braking."),
            GRAPH,
            ("roll", "pitch"),
        ),
        Section(
            tr_noop("Camber to the road"),
            tr_noop(
                "The lean of each wheel against the tarmac. Look at it in the corners: a "
                "loaded tyre works best nearly upright."
            ),
            WHEELS,
            ("wheel_*_lean_rel_road_rad",),
        ),
    ),
)

ENGINE = PageSpec(
    key="engine",
    title=tr_noop("Engine"),
    question=tr_noop("Do I use the engine and the gearbox well?"),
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
            tr_noop("The result of everything below."),
            GRAPH,
            ("speed_ms",),
        ),
        Section(
            tr_noop("Revs"),
            tr_noop("Where the engine is held, and how far it drops at each change."),
            GRAPH,
            ("rpm",),
        ),
        Section(
            tr_noop("Gear"),
            tr_noop("Which gear in each corner and on each straight."),
            GRAPH,
            ("gear_lfs",),
        ),
        Section(
            tr_noop("Throttle"),
            tr_noop("How early it opens out of the corner and how long it stays floored."),
            GRAPH,
            ("throttle",),
        ),
        Section(
            tr_noop("Wheelspin"),
            tr_noop("Filled where a driven wheel turns faster than the road."),
            GRAPH,
            _wheels("wheel_*_wheelspin"),
        ),
    ),
)

#: The pages, in the order of their tabs.
PAGES: tuple[PageSpec, ...] = (SUMMARY, TYRES, BALANCE, BRAKES, SUSPENSION, ENGINE)

__all__ = ["BALANCE", "BRAKES", "ENGINE", "PAGES", "SUMMARY", "SUSPENSION", "TYRES"]
