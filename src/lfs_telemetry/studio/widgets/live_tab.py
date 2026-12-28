"""Live tab: enable, configure, and place every overlay module.

Every datum in the live snapshot is exposed as its own toggleable,
draggable, **resizable** frameless top-most window. Tick a module's
checkbox to show it; drag it to move it and drag its bottom-right corner
to resize it. "Lock overlays" makes every module ignore the mouse, so
that clicks over the game reach the game.

The list separates selecting a layer from making it visible. Its editor
shows an isolated example at design size and just that layer's controls.
The lock stays within reach even when the layer list is scrolled.

What is ticked, every setting of this page and each module's place, size
and opacity are kept in the application settings: the overlay comes back
as it was the next time Studio starts.
"""

from __future__ import annotations

import math
from collections.abc import Callable

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QSpinBox,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ...app.capture_runner import CaptureRunner
from ...lfs_paths import settings as app_settings
from ...lfs_paths import settings_bool, settings_float
from ...signs import (
    DELTA_SCALE_MS,
    G_SCALE,
    PIT_LIMIT_KMH,
    PIT_LIMIT_RANGE_KMH,
    RADAR_RED_M,
    RADAR_SCALE_M,
    RADAR_WHITE_M,
    RADAR_YELLOW_M,
    REV_LIMIT_RPM,
    SPEED_SCALE_KMH,
)
from .. import theme
from ..i18n import tr, tr_noop
from ..signals import SignalBus
from ..theme import PROXIMITY_RED, PROXIMITY_WHITE, PROXIMITY_YELLOW
from ..vr import VrMirror
from ..vr.placement import pose_for
from ..vr.vr_mirror import REASON_QUIT, STATE_FAILING, STATE_STOPPED
from ._overlay_preview import LayerPreview, grip_legend, map_legend
from .live_data_source import LiveDataSource, shared_live_source
from .live_modules import (
    ControlsWindow,
    DeltaDialWindow,
    DeltaLightsWindow,
    FlagsWindow,
    FuelLapsRemainingWindow,
    FuelPctWindow,
    GapAheadWindow,
    GapBehindWindow,
    GearWindow,
    GMeterWindow,
    GripTrendWindow,
    PaceWindow,
    PitLimiterWindow,
    RaceCircleWindow,
    RadarWindow,
    RpmDialWindow,
    RpmWindow,
    SessionInfoWindow,
    SpeedDeltaDialWindow,
    SpeedDeltaLightsWindow,
    SpeedDialWindow,
    SpeedWindow,
    TheoreticalLineWindow,
    TrackMapWindow,
    TrackTrafficWindow,
    TyreRiskWindow,
)
from .live_modules._base import DEFAULT_OPACITY, KEY_LOCKED, _LiveModuleWindow
from .live_modules._example import ExampleSource
from .live_modules._layout import clear_map_slot
from .vr_placement import VrPlacementPanel

_ModuleFactory = Callable[[LiveDataSource, float], _LiveModuleWindow]


def _factory(cls: Callable[..., _LiveModuleWindow]) -> _ModuleFactory:
    def make(src: LiveDataSource, op: float) -> _LiveModuleWindow:
        return cls(src, opacity=op)

    return make


# Registry: (id, name, factory(source, opacity) -> widget), in the order
# of the list on the page.
_MODULES: list[tuple[str, str, _ModuleFactory]] = [
    # Timing
    ("delta", tr_noop("Delta lights"), _factory(DeltaLightsWindow)),
    ("delta_dial", tr_noop("Delta dial"), _factory(DeltaDialWindow)),
    ("speed_delta", tr_noop("Speed delta lights"), _factory(SpeedDeltaLightsWindow)),
    ("speed_delta_dial", tr_noop("Speed delta dial"), _factory(SpeedDeltaDialWindow)),
    ("session_info", tr_noop("Session info"), _factory(SessionInfoWindow)),
    ("gap_ahead", tr_noop("Gap ahead"), _factory(GapAheadWindow)),
    ("gap_behind", tr_noop("Gap behind"), _factory(GapBehindWindow)),
    ("pace", tr_noop("Pace"), _factory(PaceWindow)),
    # Car
    ("gear", tr_noop("Gear"), _factory(GearWindow)),
    ("rpm", tr_noop("Shift lights"), _factory(RpmWindow)),
    ("rpm_dial", tr_noop("Rev counter"), _factory(RpmDialWindow)),
    ("speed", tr_noop("Speed"), _factory(SpeedWindow)),
    ("speed_dial", tr_noop("Speedometer"), _factory(SpeedDialWindow)),
    ("controls", tr_noop("Pedals and steering"), _factory(ControlsWindow)),
    ("fuel_pct", tr_noop("Fuel %"), _factory(FuelPctWindow)),
    ("fuel_laps", tr_noop("Laps of fuel"), _factory(FuelLapsRemainingWindow)),
    ("grip", tr_noop("Grip"), _factory(TyreRiskWindow)),
    ("grip_trend", tr_noop("Grip trend"), _factory(GripTrendWindow)),
    ("gmeter", tr_noop("G-meter"), _factory(GMeterWindow)),
    # Race
    ("flags", tr_noop("Flags"), _factory(FlagsWindow)),
    ("pit_limiter", tr_noop("Pit limiter"), _factory(PitLimiterWindow)),
    ("radar", tr_noop("Radar"), _factory(RadarWindow)),
    ("track_traffic", tr_noop("Track traffic"), _factory(TrackTrafficWindow)),
    ("race_circle", tr_noop("Race circle"), _factory(RaceCircleWindow)),
    ("track_map", tr_noop("Track map"), _factory(TrackMapWindow)),
    ("theoretical_line", tr_noop("Theoretical line"), _factory(TheoreticalLineWindow)),
]

# The headings of the list, and the modules under each.
_GROUPS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        tr_noop("Timing"),
        (
            "delta",
            "delta_dial",
            "speed_delta",
            "speed_delta_dial",
            "session_info",
            "gap_ahead",
            "gap_behind",
            "pace",
        ),
    ),
    (
        tr_noop("Car"),
        (
            "gear",
            "rpm",
            "rpm_dial",
            "speed",
            "speed_dial",
            "controls",
            "fuel_pct",
            "fuel_laps",
            "grip",
            "grip_trend",
            "gmeter",
        ),
    ),
    (
        tr_noop("Race"),
        (
            "flags",
            "pit_limiter",
            "radar",
            "track_traffic",
            "race_circle",
            "track_map",
            "theoretical_line",
        ),
    ),
)

# What each module shows, in one line.
_DESCRIPTIONS: dict[str, str] = {
    "delta": tr_noop(
        "Time gained or lost against your best lap, at this point of the track. "
        "From the middle, green lamps light up to the left as you gain and red ones to the right as you lose."
    ),
    "delta_dial": tr_noop(
        "Time gained or lost against your best lap, at this point of the track. "
        "The needle is upright while you are level."
    ),
    "speed_delta": tr_noop(
        "Your speed now against your best lap at this point. "
        "From the middle, green lamps light up to the right if you are faster and red ones to the left if you are slower."
    ),
    "speed_delta_dial": tr_noop(
        "Your speed now against your best lap at this point. "
        "The needle is upright while you are level."
    ),
    "session_info": tr_noop("Position, lap, lap times, gaps and the standings"),
    "gap_ahead": tr_noop("Seconds and metres to the car ahead of you in the standings"),
    "gap_behind": tr_noop("Seconds and metres to the car behind you in the standings"),
    "pace": tr_noop(
        "Your last ten whole laps as a line: the higher, the faster. "
        "In a race it also shows the car ahead of you in the standings and the one behind. "
        "The trend is how much slower or faster you get with each lap."
    ),
    "gear": tr_noop("The gear, as one big digit"),
    "rpm": tr_noop(
        "Lamps light up one by one as the revs rise, as on the wheel of a single-seater. "
        "The two orange ones at the end flash close to your rev limit: time to change up."
    ),
    "rpm_dial": tr_noop(
        "Engine speed on a round dial with a needle, as in the car, and as a figure. "
        "Red starts where the orange shift lights begin to flash."
    ),
    "speed": tr_noop("Speed in km/h"),
    "speed_dial": tr_noop(
        "Speed in km/h on a round dial with a needle, as in the car, and as a figure"
    ),
    "controls": tr_noop(
        "Clutch, brake and throttle fill up as you press them. The steering wheel shows the angle "
        "of the front wheels, and its drawing turns four times as far so that you see small corrections."
    ),
    "fuel_pct": tr_noop("Fuel left in the tank"),
    "fuel_laps": tr_noop(
        "Beside the pump, the laps the fuel lasts. In a race, beside the chequered flag, "
        "the laps of fuel left over at the finish."
    ),
    "grip": tr_noop(
        "Each tyre empties as it loses grip. It lights up with a sign when it locks, spins or slides."
    ),
    "grip_trend": tr_noop(
        "The grip each tyre kept in hand over your last ten whole laps: the higher, the more. "
        "The thick line is the mean of the four tyres and the thin ones are each tyre in its colour. "
        "The trend is how much grip you gain or lose with each lap."
    ),
    "gmeter": tr_noop("Braking, acceleration and cornering, as a dot on a dial"),
    "flags": tr_noop(
        "Two lamps, blue on the left and yellow on the right. Each one lights up while its flag is out."
    ),
    "pit_limiter": tr_noop(
        "An orange lamp is lit while the limiter is on, and flashes while you are too fast. "
        "The pit speed limit is always shown. In the pit lane or with the limiter on, "
        "so are your speed and the difference."
    ),
    "radar": tr_noop(
        "360° view, with the cars in the colors they have on the map. "
        "When one enters the red ring, the lamp on its side lights up."
    ),
    "track_traffic": tr_noop(
        "Up to three cars ahead and three behind, on a strip of road and in the colors they have on the map. "
        "The closest are next to yours. Distances follow the track, including lapped cars."
    ),
    "race_circle": tr_noop(
        "The lap as a circle, with every car where it is on the track, in the colours they have on the map. "
        "The finish line is at the top and the cars go round clockwise. A car in the pit lane is inside the circle. "
        "Use it to judge where you would rejoin after a pit stop."
    ),
    "track_map": tr_noop(
        "Arrows point where each car is facing. A P marks cars in the pit lane. "
        "To zoom, click the magnifier on the layer over the game. "
        "The closer map follows your car."
    ),
    "theoretical_line": tr_noop(
        "The road turns under your car, with the theoretical line on it. "
        "When the line is not under the car, a lamp lights up on the side where it is. "
        "The figures are the share of this lap and of the last one that you drove on it. "
        "To zoom, click the magnifier on the layer over the game."
    ),
}


# Settings keys of the values of this page (the per-module opacity,
# geometry and "enabled" keys are ``overlay/<module id>/...``).
_KEY_RADAR_SCALE = "overlay/radar/scale_m"
_KEY_RADAR_RED = "overlay/radar/red_m"
_KEY_RADAR_YELLOW = "overlay/radar/yellow_m"
_KEY_RADAR_WHITE = "overlay/radar/white_m"
_KEY_DELTA_SCALE = "overlay/delta/full_scale_ms"
_KEY_REV_LIMIT = "overlay/rpm/redline"  # saved under the name it had until 0.7.3
_KEY_SPEED_SCALE = "overlay/speed_dial/full_scale_kmh"
_KEY_G_SCALE = "overlay/gmeter/full_scale_g"
_KEY_PIT_LIMIT = "overlay/pit_limiter/limit_kmh"
_KEY_PREVIOUS_SELECTION = "overlay/previous_selection"


def _stored_number(key: str, default: float) -> float:
    """A number of this page as saved, or *default* (the spin box clamps it)."""
    raw = app_settings().value(key)
    if raw is None:
        return default
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return default
    return value if math.isfinite(value) else default


def _enabled_key(module_id: str) -> str:
    return f"overlay/{module_id}/enabled"


class LiveTab(QWidget):
    """Per-module enable/disable + light configuration."""

    radar_config_changed = Signal(float, float, float, float)
    dash_config_changed = Signal(int, int, float, int)

    def __init__(
        self,
        runner: CaptureRunner,
        signals: SignalBus,
        parent: QWidget | None = None,
        *,
        source: LiveDataSource | None = None,
    ) -> None:
        super().__init__(parent)
        self._runner = runner
        self._signals = signals

        # The reader of live.json is shared with the race dashboard (one
        # per capture runner). It follows the runner's live file by
        # itself and only runs while a viewer needs the data.
        self._source = source if source is not None else shared_live_source(runner)

        self._widgets: dict[str, _LiveModuleWindow | None] = {
            mid: None for mid, _label, _f in _MODULES
        }
        self._checkboxes: dict[str, QCheckBox] = {}
        self._opacity_spins: dict[str, QSpinBox] = {}
        self._reset_buttons: dict[str, QToolButton] = {}

        # VR mirror is created lazily on first enable so absence of
        # SteamVR / openvr is silent when the user never opts in.
        self._vr_mirror: VrMirror | None = None
        # While the mirror is on, re-poll the SteamVR runtime so the
        # status label reflects LFS entering/leaving the VR scene live
        # (e.g. the moment LFS starts presenting to the headset).
        self._vr_status_timer = QTimer(self)
        self._vr_status_timer.setInterval(1500)
        self._vr_status_timer.timeout.connect(self._refresh_vr_status)
        settings = app_settings()
        # ----- Radar config -------------------------------------------
        self._radar_scale = QDoubleSpinBox(self)
        self._radar_scale.setRange(5.0, 200.0)
        self._radar_scale.setSingleStep(5.0)
        self._radar_scale.setSuffix(" m")
        self._radar_scale.setValue(_stored_number(_KEY_RADAR_SCALE, RADAR_SCALE_M))

        self._red_m = QDoubleSpinBox(self)
        self._red_m.setRange(0.5, 50.0)
        self._red_m.setSingleStep(0.5)
        self._red_m.setSuffix(" m")
        self._red_m.setValue(_stored_number(_KEY_RADAR_RED, RADAR_RED_M))

        self._yellow_m = QDoubleSpinBox(self)
        self._yellow_m.setRange(1.0, 80.0)
        self._yellow_m.setSingleStep(0.5)
        self._yellow_m.setSuffix(" m")
        self._yellow_m.setValue(_stored_number(_KEY_RADAR_YELLOW, RADAR_YELLOW_M))

        self._white_m = QDoubleSpinBox(self)
        self._white_m.setRange(2.0, 200.0)
        self._white_m.setSingleStep(1.0)
        self._white_m.setSuffix(" m")
        self._white_m.setValue(_stored_number(_KEY_RADAR_WHITE, RADAR_WHITE_M))

        radar_form = QFormLayout()
        radar_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        radar_form.addRow(tr("Scale:"), self._radar_scale)
        radar_form.addRow(tr("Red:"), self._red_m)
        radar_form.addRow(tr("Yellow:"), self._yellow_m)
        radar_form.addRow(tr("White:"), self._white_m)
        for field, tone in (
            (self._red_m, PROXIMITY_RED),
            (self._yellow_m, PROXIMITY_YELLOW),
            (self._white_m, PROXIMITY_WHITE),
        ):
            field.setStyleSheet(f"border-left: 3px solid {tone.name()}; padding-left: 4px;")
        radar_box = QGroupBox(tr("Radar"), self)
        radar_box.setLayout(radar_form)

        # ----- Delta config -------------------------------------------
        self._delta_scale = QSpinBox(self)
        self._delta_scale.setRange(200, 10_000)
        self._delta_scale.setSingleStep(100)
        self._delta_scale.setSuffix(" ms")
        self._delta_scale.setValue(round(_stored_number(_KEY_DELTA_SCALE, DELTA_SCALE_MS)))
        delta_form = QFormLayout()
        delta_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        delta_form.addRow(tr("Full scale (\u00b1):"), self._delta_scale)
        delta_box = QGroupBox(tr("Delta"), self)
        delta_box.setLayout(delta_form)

        # ----- Rev limit ----------------------------------------------
        self._rev_limit = QSpinBox(self)
        self._rev_limit.setRange(2000, 20_000)
        self._rev_limit.setSingleStep(500)
        self._rev_limit.setSuffix(" rpm")
        self._rev_limit.setValue(round(_stored_number(_KEY_REV_LIMIT, REV_LIMIT_RPM)))
        rpm_form = QFormLayout()
        rpm_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        rpm_form.addRow(tr("Rev limit:"), self._rev_limit)
        rpm_box = QGroupBox(tr("RPM"), self)
        rpm_box.setLayout(rpm_form)

        # ----- Speedometer --------------------------------------------
        self._speed_scale = QSpinBox(self)
        self._speed_scale.setRange(100, 500)
        self._speed_scale.setSingleStep(50)
        self._speed_scale.setSuffix(" km/h")
        self._speed_scale.setValue(round(_stored_number(_KEY_SPEED_SCALE, SPEED_SCALE_KMH)))
        speed_form = QFormLayout()
        speed_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        speed_form.addRow(tr("Full scale:"), self._speed_scale)
        speed_box = QGroupBox(tr("Speedometer"), self)
        speed_box.setLayout(speed_form)

        # ----- G-meter ------------------------------------------------
        self._g_full_scale = QDoubleSpinBox(self)
        self._g_full_scale.setRange(0.5, 4.0)
        self._g_full_scale.setSingleStep(0.25)
        self._g_full_scale.setSuffix(" g")
        self._g_full_scale.setValue(_stored_number(_KEY_G_SCALE, G_SCALE))
        gmeter_form = QFormLayout()
        gmeter_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        gmeter_form.addRow(tr("Full scale:"), self._g_full_scale)
        gmeter_box = QGroupBox(tr("G-meter"), self)
        gmeter_box.setLayout(gmeter_form)

        # ----- Pit limiter --------------------------------------------
        self._pit_limit_kmh = QDoubleSpinBox(self)
        self._pit_limit_kmh.setRange(*PIT_LIMIT_RANGE_KMH)
        self._pit_limit_kmh.setSingleStep(1.0)
        self._pit_limit_kmh.setDecimals(1)
        self._pit_limit_kmh.setSuffix(" km/h")
        self._pit_limit_kmh.setValue(_stored_number(_KEY_PIT_LIMIT, PIT_LIMIT_KMH))
        self._pit_limit_kmh.setToolTip(
            tr(
                "Pit-lane speed limit used by the pit-limiter overlay "
                "to compute the speed vs limit delta. LFS default: 80 km/h.",
            ),
        )
        pit_form = QFormLayout()
        pit_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        pit_form.addRow(tr("Speed limit:"), self._pit_limit_kmh)
        pit_box = QGroupBox(tr("Pit limiter"), self)
        pit_box.setLayout(pit_form)

        # ----- Session info -------------------------------------------
        self._session_compact = QCheckBox(tr("Compact layout"), self)
        self._session_compact.setToolTip(
            tr(
                "Leave the standings out of the session window. A double click on "
                "the window changes the layout too.",
            ),
        )
        self._session_compact.setChecked(
            settings_bool(settings.value("overlay/session_info/compact"), False)
        )
        session_form = QVBoxLayout()
        session_form.addWidget(self._session_compact)
        session_box = QGroupBox(tr("Session info"), self)
        session_box.setLayout(session_form)

        # ----- Track map ----------------------------------------------
        self._map_line = QCheckBox(tr("Theoretical line"), self)
        self._map_line.setToolTip(
            tr(
                "Draw a geometric estimate of the line through the circuit. It does not "
                "account for the car or the driver. Zoom the map to see where it runs on "
                "the road.",
            ),
        )
        self._map_line.setChecked(
            settings_bool(settings.value("overlay/track_map/theoretical_line"), False)
        )
        map_form = QVBoxLayout()
        map_form.addWidget(self._map_line)
        map_box = QGroupBox(tr("Track map"), self)
        map_box.setLayout(map_form)

        # ----- Display compatibility ----------------------------------
        self._fullscreen_compat = QCheckBox(
            tr("Borderless window mode"),
            self,
        )
        self._fullscreen_compat.setToolTip(
            tr(
                "Use regular top-most windows for overlay modules. "
                "Helps visibility when LFS runs in windowed or "
                "borderless (Full screen window) mode.\n\n"
                "NOTE: Windows cannot draw any overlay over a true "
                "DirectX exclusive-fullscreen game. If overlays are "
                "invisible in LFS fullscreen, set 'Full screen window 1' "
                "in LFS\\cfg.txt or use windowed mode.",
            ),
        )
        self._fullscreen_compat.setChecked(
            settings_bool(settings.value("overlay/fullscreen_compat"), True)
        )

        self._lock = QCheckBox(tr("Lock overlays (clicks go through to the game)"), self)
        self._lock.setToolTip(
            tr(
                "Locked, the overlay modules ignore the mouse: a click or a "
                "drag over a module reaches the game underneath, and nothing "
                "can be moved or resized by accident. Untick to arrange the "
                "modules.",
            ),
        )
        self._lock.setChecked(settings_bool(settings.value(KEY_LOCKED), False))

        self._fullscreen_hint = QLabel(
            tr(
                "Tip: for overlays over LFS fullscreen, set "
                "'Full screen window 1' in LFS\\cfg.txt (exclusive "
                "fullscreen blocks all overlays system-wide).",
            ),
            self,
        )
        self._fullscreen_hint.setWordWrap(True)
        theme.set_style(self._fullscreen_hint, "color: @soft;")

        display_layout = QVBoxLayout()
        display_layout.addWidget(self._fullscreen_compat)
        display_layout.addWidget(self._fullscreen_hint)
        display_box = QGroupBox(tr("Display compatibility"), self)
        display_box.setLayout(display_layout)

        # ----- VR mirror ----------------------------------------------
        # Same content layer as the desktop overlay — the mirror reads
        # render_to_image() from each visible module and uploads it to
        # SteamVR as an IVROverlay. Toggle is a no-op if SteamVR isn't
        # running or the optional ``openvr`` dep isn't installed.
        self._vr_enable = QCheckBox(
            tr("Mirror in SteamVR"),
            self,
        )
        self._vr_enable.setToolTip(
            tr(
                "Mirror visible layers in SteamVR. Position and size are saved "
                "separately for VR. Desktop opacity does not affect the headset.",
            ),
        )
        self._vr_enable.toggled.connect(self._toggle_vr_mirror)
        self._vr_status = QLabel("", self)
        self._vr_status.setWordWrap(True)
        vr_form = QVBoxLayout()
        vr_form.addWidget(self._vr_enable)
        vr_form.addWidget(self._vr_status)
        self._vr_placement = VrPlacementPanel(
            [(mid, tr(label)) for mid, label, _ in _MODULES], self
        )
        self._vr_placement.pose_changed.connect(self._apply_vr_pose)
        self._vr_placement.anchor_requested.connect(self._anchor_vr)
        vr_form.addWidget(self._vr_placement)
        vr_box = QGroupBox(tr("VR"), self)
        vr_box.setLayout(vr_form)

        # ----- Status line (what the capture is doing: see _poll_runner) --
        self._status = QLabel("", self)
        self._status.setWordWrap(True)

        self._specific = {
            "radar": radar_box,
            "delta": delta_box,
            "delta_dial": delta_box,  # one scale for the two
            "rpm": rpm_box,
            "rpm_dial": rpm_box,  # one limit for the two
            "speed_dial": speed_box,
            "gmeter": gmeter_box,
            "session_info": session_box,
            "pit_limiter": pit_box,
            "track_map": map_box,
        }
        for form in (
            radar_form,
            delta_form,
            rpm_form,
            speed_form,
            gmeter_form,
            pit_form,
        ):
            form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint)
            form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
            form.setFormAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self._build_picker(display_box, vr_box)

        # ----- Wiring -------------------------------------------------
        self._radar_scale.valueChanged.connect(self._apply_radar_config)
        self._red_m.valueChanged.connect(self._apply_radar_config)
        self._yellow_m.valueChanged.connect(self._apply_radar_config)
        self._white_m.valueChanged.connect(self._apply_radar_config)
        self._delta_scale.valueChanged.connect(self._apply_delta_config)
        self._rev_limit.valueChanged.connect(self._apply_rpm_config)
        self._speed_scale.valueChanged.connect(self._apply_speed_scale)
        self._g_full_scale.valueChanged.connect(self._apply_g_config)
        self._pit_limit_kmh.valueChanged.connect(self._apply_pit_limiter_config)
        for box in (self._delta_scale, self._rev_limit, self._pit_limit_kmh, self._speed_scale):
            box.valueChanged.connect(self._tell_dash_config)
        self._session_compact.toggled.connect(self._apply_session_overlay_mode)
        self._map_line.toggled.connect(self._apply_map_line)
        self._fullscreen_compat.toggled.connect(
            self._apply_fullscreen_compat_mode,
        )
        self._lock.toggled.connect(self._apply_lock)

        fields: tuple[QSpinBox | QDoubleSpinBox, ...] = (
            self._radar_scale,
            self._red_m,
            self._yellow_m,
            self._white_m,
            self._delta_scale,
            self._rev_limit,
            self._speed_scale,
            self._g_full_scale,
            self._pit_limit_kmh,
            *self._opacity_spins.values(),
        )
        for control in fields:
            control.valueChanged.connect(self._refresh_example)
        self._session_compact.toggled.connect(self._refresh_example)
        self._map_line.toggled.connect(self._refresh_example)
        self._lock.toggled.connect(self._refresh_example)

        # Capture lifecycle, for the status line. Only while this page is
        # on screen (see showEvent / hideEvent).
        self._timer = QTimer(self)
        self._timer.setInterval(500)
        self._timer.timeout.connect(self._poll_runner)
        self._poll_runner()

        # The overlay as the user left it: the modules that were ticked
        # come back, each where it was (the module restores its own
        # place, size and opacity).
        for mid, cb in self._checkboxes.items():
            if settings_bool(settings.value(_enabled_key(mid)), False):
                cb.setChecked(True)

        self._update_count()
        self._select_layer(
            next((mid for mid, cb in self._checkboxes.items() if cb.isChecked()), "delta")
        )

    def _build_picker(self, display: QGroupBox, vr: QGroupBox) -> None:
        """A visibility check and an independent settings button for each layer."""
        self._selected = ""
        self._buttons: dict[str, QPushButton] = {}
        self._choices = QButtonGroup(self)
        self._choices.setExclusive(True)
        labels = {mid: label for mid, label, _f in _MODULES}
        settings = app_settings()
        self._instructions = QLabel(
            tr(
                "Choose a name to preview and adjust a layer. Tick its box to show it over the game."
            )
        )
        self._instructions.setWordWrap(True)
        theme.set_style(self._instructions, "color: @soft;")
        self._count = QLabel()
        theme.set_style(self._count, "font-weight: 600; color: @accent;")
        # An empty string is a valid snapshot when starting with no layers.
        saved = settings.value(_KEY_PREVIOUS_SELECTION)
        self._previous_selection = (
            set(saved.split()) & labels.keys() if isinstance(saved, str) else None
        )
        self._restore_selection_btn = QPushButton(tr("Restore selection"), self)
        self._restore_selection_btn.setToolTip(
            tr("Restore the layers you had selected before selecting or deselecting all.")
        )
        self._restore_selection_btn.clicked.connect(self._restore_selection)
        self._select_all_btn = QPushButton(tr("Select all"), self)
        self._select_all_btn.clicked.connect(lambda: self._set_all_modules(True))
        self._deselect_all_btn = QPushButton(tr("Deselect all"), self)
        self._deselect_all_btn.setToolTip(tr("Hide every overlay module."))
        self._deselect_all_btn.clicked.connect(lambda: self._set_all_modules(False))
        for action in (self._restore_selection_btn, self._select_all_btn, self._deselect_all_btn):
            theme.set_style(
                action,
                "QPushButton {padding: 4px 6px;}"
                "QPushButton:disabled {background: @panel; color: @soft;}",
            )
        selector = QWidget()
        left = QVBoxLayout(selector)
        left.setContentsMargins(0, 0, 0, 0)
        left.setSpacing(6)
        tools = QHBoxLayout()
        tools.addWidget(self._count)
        tools.addStretch()
        tools.addWidget(self._restore_selection_btn)
        left.addLayout(tools)
        bulk = QHBoxLayout()
        bulk.addWidget(self._select_all_btn, 1)
        bulk.addWidget(self._deselect_all_btn, 1)
        left.addLayout(bulk)
        rows = QWidget()
        theme.set_style(
            rows,
            """
            QPushButton { text-align: left; background: transparent; padding: 4px 7px;
                border: 1px solid transparent; border-left: 3px solid transparent; }
            QPushButton:hover { background: @strip; }
            QPushButton:checked { background: @active; border-left-color: @accent;
                color: @hit; font-weight: 600; }
            QPushButton:focus { border-color: @accent; }
            QCheckBox::indicator { width: 16px; height: 16px; }
            QCheckBox::indicator:unchecked:hover { border-color: @accent; }
        """,
        )
        grid = QGridLayout(rows)
        grid.setContentsMargins(4, 0, 4, 3)
        grid.setHorizontalSpacing(5)
        grid.setVerticalSpacing(2)
        grid.setColumnStretch(1, 1)
        row = 0
        self._common: dict[str, QWidget] = {}
        for title, members in _GROUPS:
            heading = QLabel(tr(title))
            theme.set_style(heading, "color: @soft; font-weight: 600; padding: 7px 0px 3px;")
            grid.addWidget(heading, row, 0, 1, 2)
            row += 1
            for mid in members:
                name = tr(labels[mid])
                cb = QCheckBox()
                cb.setAccessibleName(tr("Show {layer}").format(layer=name))
                cb.toggled.connect(lambda on, m=mid: self._toggle_module(m, on))
                self._checkboxes[mid] = cb
                button = QPushButton(name)
                button.setCheckable(True)
                self._choices.addButton(button)
                self._buttons[mid] = button
                button.clicked.connect(lambda _on, m=mid: self._select_layer(m))
                cb.clicked.connect(lambda _on, m=mid: self._select_layer(m))
                grid.addWidget(cb, row, 0)
                grid.addWidget(button, row, 1)
                row += 1
                self._common[mid] = self._layer_controls(
                    mid,
                    round(
                        settings_float(settings.value(f"overlay/{mid}/opacity"), DEFAULT_OPACITY)
                        * 100
                    ),
                )
        grid.setRowStretch(row, 1)
        self._list_scroll = self._scroller(rows)
        self._list_scroll.setMinimumWidth(rows.minimumSizeHint().width() + 16)
        left.addWidget(self._list_scroll, 1)
        self._display_btn = QPushButton(tr("Display and VR"))
        self._display_btn.setCheckable(True)
        theme.set_style(
            self._display_btn,
            "QPushButton:checked {background: @active; color: @hit; border-color: @accent;}",
        )
        self._choices.addButton(self._display_btn)
        self._display_btn.clicked.connect(lambda: self._select_layer(""))
        left.addWidget(self._display_btn)
        selector.setMaximumWidth(max(280, selector.minimumSizeHint().width()))

        # One editor, one preview, and just the relevant fields. Hidden
        # fields keep their values and are never in the keyboard tab order.
        details = QWidget()
        right = QVBoxLayout(details)
        right.setContentsMargins(12, 4, 12, 8)
        right.setSpacing(10)
        self._title = QLabel()
        theme.set_style(self._title, "font-size: 19px; font-weight: 600; color: @ink;")
        self._about = QLabel()
        self._about.setWordWrap(True)
        theme.set_style(self._about, "color: @soft;")
        right.addWidget(self._title)
        right.addWidget(self._about)
        self._example_label = QLabel(tr("Preview with sample data"))
        theme.set_style(self._example_label, "color: @soft; font-weight: 600; padding-top: 6px;")
        example_header = QHBoxLayout()
        self._example_label.setWordWrap(True)
        example_header.addWidget(self._example_label, 1)
        self._vr_position_btn = QPushButton(tr("Position in VR…"))
        self._vr_position_btn.clicked.connect(self._show_vr_position)
        example_header.addWidget(self._vr_position_btn)
        right.addLayout(example_header)
        self._preview = LayerPreview()
        right.addWidget(self._preview)
        self._legend = grip_legend()
        right.addWidget(self._legend)
        self._map_legend = map_legend()
        right.addWidget(self._map_legend)
        for controls in self._common.values():
            right.addWidget(controls)
        for box in dict.fromkeys(self._specific.values()):
            right.addWidget(box)
        self._arrange = QLabel(
            tr(
                "Drag a layer to move it. Drag its lower right corner to resize it. Changes are saved automatically."
            )
        )
        theme.set_style(self._arrange, "color: @soft;")
        self._arrange.setWordWrap(True)
        right.addWidget(self._arrange)
        self._display_boxes = (display, vr)
        for box in self._display_boxes:
            right.addWidget(box)
        right.addStretch()
        self._details_scroll = self._scroller(details)
        self._details_scroll.setMinimumWidth(max(280, self._legend.minimumSizeHint().width() + 38))
        theme.set_style(
            self._details_scroll, "QScrollArea {border: 1px solid @line; border-radius: 5px;}"
        )
        body = QHBoxLayout()
        body.setSpacing(14)
        body.addWidget(selector, 1)
        body.addWidget(self._details_scroll, 3)
        layout = QVBoxLayout(self)
        intro = QHBoxLayout()
        intro.addWidget(self._instructions, 1)
        # A clickable desktop controller, separate from the click-through driving layers.
        self.spectator_camera = QCheckBox(tr("Director"))
        self.spectator_camera.setToolTip(
            tr(
                "Open the interactive camera panel over LFS. Join as a spectator with InSim enabled. No capture or browser is needed."
            )
        )
        theme.set_style(self.spectator_camera, "font-weight: 600; color: @accent; padding: 4px;")
        self.spectator_camera.toggled.connect(self._update_count)
        self.spectator_camera.toggled.connect(self._poll_runner)
        intro.addWidget(self.spectator_camera)
        layout.addLayout(intro)
        layout.addLayout(body, 1)
        footer = QHBoxLayout()
        footer.addWidget(self._lock)
        self._status.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        theme.set_style(self._status, "color: @soft;")
        self._status.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        footer.addWidget(self._status, 1)
        layout.addLayout(footer)

    @staticmethod
    def _scroller(contents: QWidget) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setWidget(contents)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setMinimumHeight(190)
        return scroll

    def _layer_controls(self, mid: str, pct: int) -> QWidget:
        common = QWidget()
        layout = QVBoxLayout(common)
        layout.setContentsMargins(0, 6, 0, 0)
        header = QHBoxLayout()
        header.addWidget(QLabel(tr("Background opacity")))
        header.addStretch()
        reset = QToolButton()
        reset.setText(tr("Original size"))
        reset.setToolTip(tr("Give this module its original size back."))
        reset.clicked.connect(lambda: self._reset_module_size(mid))
        self._reset_buttons[mid] = reset
        header.addWidget(reset)
        layout.addLayout(header)
        row = QHBoxLayout()
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(0, 100)
        slider.setAccessibleName(tr("Background opacity"))
        spin = QSpinBox()
        spin.setRange(0, 100)
        spin.setSuffix(" %")
        spin.setAccessibleName(tr("Background opacity"))
        spin.setToolTip(
            tr(
                "How solid the background of this module is. Its numbers stay solid. Remembered between sessions."
            )
        )
        slider.valueChanged.connect(spin.setValue)
        spin.valueChanged.connect(slider.setValue)
        spin.setValue(pct)
        slider.setValue(spin.value())
        spin.valueChanged.connect(lambda value: self._apply_module_opacity(mid, value))
        self._opacity_spins[mid] = spin
        row.addWidget(slider, 1)
        row.addWidget(spin)
        layout.addLayout(row)
        return common

    def _checked_layers(self) -> set[str]:
        return {mid for mid, cb in self._checkboxes.items() if cb.isChecked()}

    def _update_count(self) -> None:
        checked = self._checked_layers()
        n = len(checked)
        self._count.setText(f"{tr('Layers')}   {n} / {len(self._checkboxes)}")
        self._select_all_btn.setEnabled(n < len(self._checkboxes))
        self._restore_selection_btn.setEnabled(
            self._previous_selection is not None and self._previous_selection != checked
        )
        self._deselect_all_btn.setEnabled(bool(n) or self.spectator_camera.isChecked())

    def _select_layer(self, mid: str) -> None:
        """Selecting a name must never toggle, move or start a live window."""
        self._selected = mid
        button = self._buttons[mid] if mid else self._display_btn
        button.setChecked(True)
        self._title.setText(button.text())
        self._about.setText(tr(_DESCRIPTIONS[mid]) if mid else "")
        for widget in (self._about, self._example_label, self._preview, self._arrange):
            widget.setVisible(bool(mid))
        self._legend.setVisible(mid == "grip")
        self._map_legend.setVisible(mid == "track_map")
        self._vr_position_btn.setVisible(bool(mid))
        for key, controls in self._common.items():
            controls.setVisible(key == mid)
        for box in dict.fromkeys(self._specific.values()):
            box.setVisible(box is self._specific.get(mid))
        for box in self._display_boxes:
            box.setVisible(not mid)
        self._details_scroll.verticalScrollBar().setValue(0)
        self._refresh_example()

    def _refresh_example(self) -> None:
        """Only on selection or edits. No timer, real data or running window."""
        mid = self._selected
        if not mid or not self.isVisible():
            return
        factory = next(f for key, _label, f in _MODULES if key == mid)
        example = factory(ExampleSource(mid), self._opacity_spins[mid].value() / 100)
        try:
            # Pit and session constructors already read the saved values.
            # Their live setters also write settings and wire up signals.
            if mid not in ("pit_limiter", "session_info"):
                self._configure_freshly_created(mid, example)
            self._preview.set_image(example.render_to_image())
        finally:
            example.deleteLater()

    # ------------------------------------------------------------------
    # Toggle dispatch
    # ------------------------------------------------------------------

    def _set_all_modules(self, enabled: bool) -> None:
        """Keep the driver's choice when alternating between all and none."""
        checked = self._checked_layers()
        if self._previous_selection is None or 0 < len(checked) < len(self._checkboxes):
            self._previous_selection = checked
            app_settings().setValue(_KEY_PREVIOUS_SELECTION, " ".join(sorted(checked)))
        # The interactive camera controller always requires an explicit opt-in.
        if not enabled:
            self.spectator_camera.setChecked(False)
        for cb in self._checkboxes.values():
            cb.setChecked(enabled)

    def _restore_selection(self) -> None:
        previous = self._previous_selection
        if previous is None:
            return
        self._previous_selection = None
        app_settings().remove(_KEY_PREVIOUS_SELECTION)
        for mid, cb in self._checkboxes.items():
            cb.setChecked(mid in previous)

    def _show_vr_position(self) -> None:
        self._vr_placement.select_layer(self._selected)
        self._select_layer("")
        self._vr_placement.layer.setFocus()
        self._details_scroll.ensureWidgetVisible(self._vr_placement.layer)

    def _apply_vr_pose(self, mid: str) -> None:
        if self._vr_mirror is not None:
            self._vr_mirror.set_pose(mid, pose_for(mid))

    def _anchor_vr(self) -> None:
        ok = self._vr_mirror is not None and self._vr_mirror.anchor_here()
        self._vr_placement.anchor_result(ok)

    def _toggle_vr_mirror(self, on: bool) -> None:
        """Enable/disable the SteamVR mirror of every visible module.

        Same widgets, same paint pipeline — the mirror just polls
        ``render_to_image()`` and uploads the bytes to OpenVR.
        """
        if on:
            if self._vr_mirror is None:
                # Pass a callable so the mirror always sees the *current*
                # widget map, including modules toggled on after enable.
                self._vr_mirror = VrMirror(
                    provider=lambda: dict(self._widgets),
                    parent=self,
                )
                self._vr_mirror.state_changed.connect(self._on_vr_state_changed)
            for mid, _label, _factory in _MODULES:
                self._apply_vr_pose(mid)
            ok = self._vr_mirror.enable()
            self._vr_placement.set_mirroring(ok)
            if ok:
                self._vr_status.setText(self._compose_vr_status_text())
                self._vr_status_timer.start()
            else:
                self._vr_status_timer.stop()
                err = self._vr_mirror.init_error or tr("unavailable")
                self._vr_status.setText(tr("VR mirror unavailable: ") + str(err))
                # Bounce the checkbox back so the UI matches reality.
                self._set_vr_checkbox(False)
        else:
            self._vr_status_timer.stop()
            self._vr_placement.set_mirroring(False)
            if self._vr_mirror is not None:
                # Release the OpenVR session too: while it is open somebody
                # has to answer SteamVR's quit request, and a mirror that is
                # off no longer reads its events.
                self._vr_mirror.shutdown()
            self._vr_status.setText("")

    def _set_vr_checkbox(self, on: bool) -> None:
        """Set the VR checkbox without running the toggle handler."""
        self._vr_enable.blockSignals(True)
        self._vr_enable.setChecked(on)
        self._vr_enable.blockSignals(False)

    def _on_vr_state_changed(self, state: str) -> None:
        """Show at once what the mirror reports, above all when it stops."""
        mirror = self._vr_mirror
        if mirror is None:
            return
        if state == STATE_STOPPED:
            # The mirror gave up by itself (SteamVR closed, or it keeps
            # refusing the overlays): the box must not stay ticked over a
            # mirror that is no longer running.
            self._vr_status_timer.stop()
            self._set_vr_checkbox(False)
            self._vr_placement.set_mirroring(False)
            if mirror.stop_reason == REASON_QUIT:
                text = tr(
                    "SteamVR closed: the VR mirror was turned off. "
                    "Tick the box again when SteamVR is running."
                )
            else:
                text = tr("VR mirroring stopped after repeated errors. {error}").format(
                    error=mirror.last_error or ""
                )
            self._vr_status.setText(text)
        elif mirror.is_enabled:
            self._vr_status.setText(self._compose_vr_status_text())

    def _refresh_vr_status(self) -> None:
        """Live-update the VR status label while the mirror is enabled.

        Stops itself if the mirror was torn down, so a stale timer can
        never poke a dead sink.
        """
        mirror = self._vr_mirror
        if mirror is None or not mirror.is_enabled:
            self._vr_status_timer.stop()
            return
        self._vr_status.setText(self._compose_vr_status_text())

    def _compose_vr_status_text(self) -> str:
        """Describe the headset and active scene reported by SteamVR."""
        mirror = self._vr_mirror
        if mirror is not None and mirror.state == STATE_FAILING:
            # Not "active": the overlays are not reaching the headset.
            lines: list[str] = [
                tr("Retrying VR mirroring. {error}").format(error=mirror.last_error or "")
            ]
        else:
            lines = [tr("VR mirror active (SteamVR overlay).")]

        status = mirror.runtime_status() if mirror is not None else None

        if status is not None:
            if status.hmd_connected:
                if status.hmd_model:
                    lines.append(
                        tr("HMD: ") + str(status.hmd_model),
                    )
                else:
                    lines.append(tr("HMD connected."))
            else:
                lines.append(tr("HMD not connected."))

            if status.scene_app_is_lfs:
                lines.append(
                    tr("LFS scene detected — overlays will composite over your VR view."),
                )
            elif status.scene_app_name:
                lines.append(
                    tr("Scene app: ") + status.scene_app_name,
                )
            else:
                lines.append(
                    tr(
                        "No VR scene focused — start LFS in VR mode "
                        "to see overlays in your headset."
                    ),
                )

        return "\n".join(lines)

    def _toggle_module(self, mid: str, on: bool) -> None:
        self._update_count()
        # Ticked or not is remembered here, where the user decides it;
        # closing the application does not untick anything.
        app_settings().setValue(_enabled_key(mid), bool(on))
        if not on and self._widgets.get(mid) is None:
            return
        w = self._ensure_module(mid)
        if w is None:
            return
        w.setVisible(on)

    def _ensure_module(self, mid: str) -> _LiveModuleWindow | None:
        """The window of module *mid*, created (hidden) on first use."""
        w = self._widgets.get(mid)
        if w is not None:
            return w
        factory = next((f for k, _label, f in _MODULES if k == mid), None)
        if factory is None:
            return None
        # Pass the spinbox value as fallback; the module will
        # prefer its persisted per-module opacity if present.
        op = self._opacity_spins[mid].value() / 100.0
        w = factory(self._source, op)
        self._widgets[mid] = w
        self._configure_freshly_created(mid, w)
        # Sync the spinner with whatever the module actually
        # ended up with (restored from disk on first creation).
        try:
            pct = int(w.current_opacity_pct())
            spin = self._opacity_spins[mid]
            spin.blockSignals(True)
            spin.setValue(pct)
            spin.blockSignals(False)
        except (AttributeError, TypeError, ValueError):
            pass
        return w

    def _configure_freshly_created(self, mid: str, w: _LiveModuleWindow) -> None:
        """Push current config values into a newly-instantiated widget."""
        if mid == "radar" and isinstance(w, RadarWindow):
            scale, red, yellow, white = self.radar_config()
            w.set_radar_scale(scale)
            w.set_thresholds(red_m=red, yellow_m=yellow, white_m=white)
        elif isinstance(w, DeltaLightsWindow | DeltaDialWindow):
            w.set_full_scale_ms(self._delta_scale.value())
        elif isinstance(w, RpmWindow | RpmDialWindow):
            w.set_rev_limit(self._rev_limit.value())
        elif isinstance(w, SpeedDialWindow):
            w.set_full_scale_kmh(self._speed_scale.value())
        elif mid == "gmeter" and isinstance(w, GMeterWindow):
            w.set_full_scale_g(self._g_full_scale.value())
        elif mid == "pit_limiter" and isinstance(w, PitLimiterWindow):
            w.set_limit_kmh(self._pit_limit_kmh.value())
        elif mid == "track_map" and isinstance(w, TrackMapWindow):
            w.set_theoretical_line(self._map_line.isChecked())
            if not app_settings().contains("overlay/track_map/geometry"):
                occupied = [
                    panel.geometry()
                    for panel in self._widgets.values()
                    if panel is not None and panel is not w
                ]
                w.setGeometry(
                    clear_map_slot(
                        w.screen().availableGeometry(), w.geometry(), w.minimumWidth(), occupied
                    )
                )
        elif mid == "session_info" and isinstance(w, SessionInfoWindow):
            w.set_compact_mode(self._session_compact.isChecked())
            # A double click on the module changes the layout too.
            w.compact_changed.connect(self._on_session_compact_changed)

    def _reset_module_size(self, mid: str) -> None:
        """Original size for module *mid*, also when it is not on screen."""
        w = self._ensure_module(mid)
        if w is not None:
            w.reset_size()

    def _on_session_compact_changed(self, compact: bool) -> None:
        self._session_compact.blockSignals(True)
        self._session_compact.setChecked(bool(compact))
        self._session_compact.blockSignals(False)
        if self._selected == "session_info":
            self._refresh_example()

    # ------------------------------------------------------------------
    # Config propagation
    # ------------------------------------------------------------------

    def _apply_lock(self, locked: bool) -> None:
        app_settings().setValue(KEY_LOCKED, bool(locked))
        for w in self._widgets.values():
            if w is not None:
                w.set_locked(bool(locked))

    def radar_config(self) -> tuple[float, float, float, float]:
        """Current range and proximity bands, even with no floating window."""
        return (
            self._radar_scale.value(),
            self._red_m.value(),
            self._yellow_m.value(),
            self._white_m.value(),
        )

    def dash_config(self) -> tuple[int, int, float, int]:
        """What the driver set of the instruments the engineer reads too.

        The scale of the time difference in ms, the rev limit in rpm, the pit
        limit and the end of the speedometer in km/h.
        """
        return (
            self._delta_scale.value(),
            self._rev_limit.value(),
            self._pit_limit_kmh.value(),
            self._speed_scale.value(),
        )

    def _tell_dash_config(self) -> None:
        self.dash_config_changed.emit(*self.dash_config())

    def _apply_radar_config(self) -> None:
        scale, red, yellow, white = self.radar_config()
        s = app_settings()
        s.setValue(_KEY_RADAR_SCALE, scale)
        s.setValue(_KEY_RADAR_RED, red)
        s.setValue(_KEY_RADAR_YELLOW, yellow)
        s.setValue(_KEY_RADAR_WHITE, white)
        w = self._widgets.get("radar")
        if isinstance(w, RadarWindow):
            w.set_radar_scale(scale)
            w.set_thresholds(red_m=red, yellow_m=yellow, white_m=white)
        self.radar_config_changed.emit(scale, red, yellow, white)

    def _apply_delta_config(self) -> None:
        app_settings().setValue(_KEY_DELTA_SCALE, int(self._delta_scale.value()))
        for mid in ("delta", "delta_dial"):
            w = self._widgets.get(mid)
            if isinstance(w, DeltaLightsWindow | DeltaDialWindow):
                w.set_full_scale_ms(self._delta_scale.value())

    def _apply_rpm_config(self) -> None:
        app_settings().setValue(_KEY_REV_LIMIT, int(self._rev_limit.value()))
        for mid in ("rpm", "rpm_dial"):
            w = self._widgets.get(mid)
            if isinstance(w, RpmWindow | RpmDialWindow):
                w.set_rev_limit(self._rev_limit.value())

    def _apply_speed_scale(self) -> None:
        app_settings().setValue(_KEY_SPEED_SCALE, int(self._speed_scale.value()))
        w = self._widgets.get("speed_dial")
        if isinstance(w, SpeedDialWindow):
            w.set_full_scale_kmh(self._speed_scale.value())

    def _apply_g_config(self) -> None:
        app_settings().setValue(_KEY_G_SCALE, float(self._g_full_scale.value()))
        w = self._widgets.get("gmeter")
        if isinstance(w, GMeterWindow):
            w.set_full_scale_g(self._g_full_scale.value())

    def _apply_pit_limiter_config(self) -> None:
        w = self._widgets.get("pit_limiter")
        if isinstance(w, PitLimiterWindow):
            w.set_limit_kmh(self._pit_limit_kmh.value())
        else:
            # Module not instantiated yet — persist directly so the
            # widget picks the user's value up on creation.
            app_settings().setValue(
                _KEY_PIT_LIMIT,
                float(self._pit_limit_kmh.value()),
            )

    def _apply_map_line(self, on: bool) -> None:
        app_settings().setValue("overlay/track_map/theoretical_line", bool(on))
        w = self._widgets.get("track_map")
        if isinstance(w, TrackMapWindow):
            w.set_theoretical_line(bool(on))

    def _apply_session_overlay_mode(self, on: bool) -> None:
        app_settings().setValue("overlay/session_info/compact", bool(on))
        w = self._widgets.get("session_info")
        if isinstance(w, SessionInfoWindow):
            w.set_compact_mode(bool(on))

    def _apply_module_opacity(self, mid: str, pct: int) -> None:
        w = self._widgets.get(mid)
        if w is not None:
            w.set_opacity_pct(pct)
        else:
            # Module not instantiated yet — still persist so the next
            # toggle picks the user's intent up.
            app_settings().setValue(
                f"overlay/{mid}/opacity",
                pct / 100.0,
            )

    def _apply_fullscreen_compat_mode(self, on: bool) -> None:
        app_settings().setValue("overlay/fullscreen_compat", bool(on))
        # Recreate instantiated modules so new window flags take effect.
        for mid, w in list(self._widgets.items()):
            if w is None:
                continue
            was_enabled = self._checkboxes[mid].isChecked()
            w.close()
            w.deleteLater()  # replaced: it must not stay connected to the source
            self._widgets[mid] = None
            if was_enabled:
                self._toggle_module(mid, True)

    # ------------------------------------------------------------------
    # Runner polling
    # ------------------------------------------------------------------

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._refresh_example()
        if self._selected:
            self._list_scroll.ensureWidgetVisible(self._buttons[self._selected])
        self._poll_runner()
        self._timer.start()

    def hideEvent(self, event) -> None:
        self._timer.stop()
        super().hideEvent(event)

    def _poll_runner(self) -> None:
        """Refresh the status line (the source follows the file by itself)."""
        if self.spectator_camera.isChecked():
            self._status.setText(tr("Spectate in LFS with InSim enabled and capture stopped."))
            return
        st = self._runner.status()
        if st.get("running"):
            self._status.setText(tr("Capture running: the layers show live data."))
        elif st.get("live_file"):
            # They drop it once the file stops changing (STALE_AFTER_S).
            self._status.setText(
                tr("Capture stopped: the layers show NO DATA until the next capture.")
            )
        else:
            self._status.setText(
                tr("Set up layers at any time. Press Capture above for live data.")
            )

    # ------------------------------------------------------------------
    # Cleanup
    # ------------------------------------------------------------------

    def shutdown(self) -> None:
        """Stop the timers, release the VR session and close the modules.

        The main window calls this when it closes: a tab page is a child
        widget and never receives a close event of its own. Safe to call
        more than once.
        """
        self.spectator_camera.setChecked(False)
        self._timer.stop()
        self._vr_status_timer.stop()
        self._vr_placement.set_mirroring(False)
        if self._vr_mirror is not None:
            self._vr_mirror.shutdown()
            self._vr_mirror = None
        # Closing a module takes it off the shared source; the source
        # stops polling when its last viewer has gone.
        for w in self._widgets.values():
            if w is not None:
                w.close()

    def closeEvent(self, event) -> None:
        self.shutdown()
        super().closeEvent(event)


__all__ = ["LiveTab"]
