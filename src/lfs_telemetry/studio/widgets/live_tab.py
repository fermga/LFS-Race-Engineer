"""Live tab: enable, configure, and place every overlay module.

Every datum in the live snapshot is exposed as its own toggleable,
draggable, **resizable** frameless top-most window. Tick a module's
checkbox to show it; drag it to move it and drag its bottom-right corner
to resize it. "Lock overlays" makes every module ignore the mouse, so
that clicks over the game reach the game.

The modules are listed in three groups (timing, the car, the race), one
compact row each: its box, a line on what it shows, the opacity of its
background and the button that gives it its original size back. The
page never needs a horizontal scroll bar: the descriptions are cut to
the room there is (the whole text is in the tool tip).

What is ticked, every setting of this page and each module's place, size
and opacity are kept in the application settings: the overlay comes back
as it was the next time Studio starts.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from pathlib import Path
from typing import Any

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import (
    QCheckBox,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QGroupBox,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from ...app.capture_runner import CaptureRunner
from ...lfs_paths import settings as app_settings
from ...lfs_paths import settings_bool, settings_float
from ..i18n import tr, tr_noop
from ..signals import SignalBus
from ..theme import MUTED_COLOR
from ..vr import VrMirror
from ..vr.lfs_vr_mode import LfsVrModeReader
from ..vr.vr_mirror import REASON_QUIT, STATE_FAILING, STATE_STOPPED
from .live_data_source import LiveDataSource, shared_live_source
from .live_modules import (
    DeltaBarWindow,
    FlagsWindow,
    FuelLapsRemainingWindow,
    FuelPctWindow,
    GapAheadWindow,
    GapBehindWindow,
    GearWindow,
    GMeterWindow,
    PitLimiterWindow,
    RadarWindow,
    RpmWindow,
    SessionInfoWindow,
    SpeedDeltaBarWindow,
    SpeedWindow,
    TyreRiskWindow,
)
from .live_modules._base import KEY_LOCKED, _LiveModuleWindow

_ModuleFactory = Callable[[LiveDataSource, float], _LiveModuleWindow]


def _factory(cls: type[_LiveModuleWindow], **kw: Any) -> _ModuleFactory:
    def make(src: LiveDataSource, op: float) -> _LiveModuleWindow:
        return cls(src, opacity=op, **kw)

    return make


# Registry: (id, name, factory(source, opacity) -> widget), in the order
# of the list on the page.
_MODULES: list[tuple[str, str, _ModuleFactory]] = [
    # Timing
    ("delta", tr_noop("Delta bar"), _factory(DeltaBarWindow)),
    ("speed_delta", tr_noop("Speed delta"), _factory(SpeedDeltaBarWindow)),
    ("session_info", tr_noop("Session info"), _factory(SessionInfoWindow)),
    ("gap_ahead", tr_noop("Gap ahead"), _factory(GapAheadWindow)),
    ("gap_behind", tr_noop("Gap behind"), _factory(GapBehindWindow)),
    # Car
    ("gear", tr_noop("Gear"), _factory(GearWindow)),
    ("rpm", tr_noop("RPM bar"), _factory(RpmWindow)),
    ("speed", tr_noop("Speed"), _factory(SpeedWindow)),
    ("fuel_pct", tr_noop("Fuel %"), _factory(FuelPctWindow)),
    ("fuel_laps", tr_noop("Laps of fuel"), _factory(FuelLapsRemainingWindow)),
    ("grip", tr_noop("Grip"), _factory(TyreRiskWindow)),
    ("gmeter", tr_noop("G-meter"), _factory(GMeterWindow)),
    # Race
    ("flags", tr_noop("Flags"), _factory(FlagsWindow)),
    ("pit_limiter", tr_noop("Pit limiter"), _factory(PitLimiterWindow)),
    ("radar", tr_noop("Radar"), _factory(RadarWindow)),
]

# The headings of the list, and the modules under each.
_GROUPS: tuple[tuple[str, tuple[str, ...]], ...] = (
    (tr_noop("Timing"), ("delta", "speed_delta", "session_info", "gap_ahead", "gap_behind")),
    (tr_noop("Car"), ("gear", "rpm", "speed", "fuel_pct", "fuel_laps", "grip", "gmeter")),
    (tr_noop("Race"), ("flags", "pit_limiter", "radar")),
)

# What each module shows, in one line.
_DESCRIPTIONS: dict[str, str] = {
    "delta": tr_noop("Time gained or lost against your best lap, at this point of the track"),
    "speed_delta": tr_noop("Your speed now against your best lap at this point"),
    "session_info": tr_noop("Position, lap, lap times, gaps and the standings"),
    "gap_ahead": tr_noop("Seconds and metres to the car ahead of you in the standings"),
    "gap_behind": tr_noop("Seconds and metres to the car behind you in the standings"),
    "gear": tr_noop("The gear, as one big digit"),
    "rpm": tr_noop("The revs, on a bar that ends at the red line set below"),
    "speed": tr_noop("Speed in km/h"),
    "fuel_pct": tr_noop("Fuel left in the tank"),
    "fuel_laps": tr_noop("Laps the fuel lasts and, in a race, the margin at the flag"),
    "grip": tr_noop("Grip each tyre has in hand, and how it went past its limit"),
    "gmeter": tr_noop("Braking, acceleration and cornering, as a dot on a dial"),
    "flags": tr_noop("Blue flag and yellow flag"),
    "pit_limiter": tr_noop("Limiter on or off, and your speed against the pit lane limit"),
    "radar": tr_noop("The cars around yours seen from above, and a warning of a car alongside"),
}


class _ElidedLabel(QLabel):
    """A one-line label that is cut with "…" to the width it is given.

    A plain label asks for the width of its whole text, which is what
    put a horizontal scroll bar under the list of modules. This one asks
    for none: it takes what the row has left, and the whole text is its
    tool tip.
    """

    def __init__(self, text: str, parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self.setToolTip(text)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)

    def minimumSizeHint(self) -> QSize:
        return QSize(0, super().minimumSizeHint().height())

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setPen(self.palette().color(self.foregroundRole()))
        shown = self.fontMetrics().elidedText(
            self.text(), Qt.TextElideMode.ElideRight, self.width()
        )
        painter.drawText(
            self.rect(), int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter), shown
        )
        painter.end()


# Settings keys of the values of this page (the per-module opacity,
# geometry and "enabled" keys are ``overlay/<module id>/...``).
_KEY_RADAR_SCALE = "overlay/radar/scale_m"
_KEY_RADAR_RED = "overlay/radar/red_m"
_KEY_RADAR_YELLOW = "overlay/radar/yellow_m"
_KEY_RADAR_WHITE = "overlay/radar/white_m"
_KEY_DELTA_SCALE = "overlay/delta/full_scale_ms"
_KEY_RPM_REDLINE = "overlay/rpm/redline"
_KEY_G_SCALE = "overlay/gmeter/full_scale_g"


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
        # itself and only runs while a module, or the dashboard, is on
        # screen: the modules register as viewers when they are shown.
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
        # The status also says what LFS's cfg.txt selects; the file is
        # parsed again only when it changes.
        self._vr_mode_reader = LfsVrModeReader()

        # ----- The modules: three groups of compact rows ---------------
        settings = app_settings()
        self._instructions = QLabel(
            tr(
                "Tick a module to show it over the game. Drag a module to move it and "
                "drag its bottom-right corner to resize it. What is ticked and each "
                "module's place, size and opacity are remembered.",
            ),
            self,
        )
        self._instructions.setWordWrap(True)

        # Bulk action: turn every overlay module off in one click,
        # useful when the screen is cluttered or when switching
        # between configurations (race vs hot-lap vs setup work).
        self._deselect_all_btn = QPushButton(tr("Deselect all"), self)
        self._deselect_all_btn.setToolTip(tr("Hide every overlay module."))
        self._deselect_all_btn.clicked.connect(self._deselect_all_modules)

        modules_panel = QWidget(self)
        modules_layout = QGridLayout(modules_panel)
        modules_layout.setContentsMargins(0, 0, 0, 0)
        modules_layout.setHorizontalSpacing(10)
        modules_layout.setVerticalSpacing(1)
        # Fifteen rows have to fit above the settings: small buttons.
        modules_panel.setStyleSheet("QToolButton { padding: 0px 6px; }")
        modules_layout.setColumnStretch(1, 1)  # the description takes what is left
        labels = {mid: label for mid, label, _f in _MODULES}
        row = 0
        for title, members in _GROUPS:
            heading = QLabel(tr(title), modules_panel)
            heading.setStyleSheet("font-weight: 600;")
            if row:
                modules_layout.setRowMinimumHeight(row, 6)
                row += 1
            modules_layout.addWidget(heading, row, 0, 1, 2)
            if row == 0:
                modules_layout.addWidget(
                    self._deselect_all_btn, row, 2, 1, 2, Qt.AlignmentFlag.AlignRight
                )
            row += 1
            rule = QFrame(modules_panel)
            rule.setFrameShape(QFrame.Shape.HLine)
            rule.setStyleSheet(f"color: {MUTED_COLOR};")
            modules_layout.addWidget(rule, row, 0, 1, 4)
            row += 1
            for mid in members:
                cb = QCheckBox(tr(labels[mid]), modules_panel)
                cb.toggled.connect(lambda on, m=mid: self._toggle_module(m, on))
                self._checkboxes[mid] = cb
                modules_layout.addWidget(cb, row, 0)

                about = _ElidedLabel(tr(_DESCRIPTIONS[mid]), modules_panel)
                about.setStyleSheet("color: #8a93a0;")
                modules_layout.addWidget(about, row, 1)

                spin = QSpinBox(modules_panel)
                spin.setRange(20, 100)
                spin.setSuffix(" %")
                spin.setToolTip(
                    tr(
                        "How solid the background of this module is. Its numbers stay "
                        "solid. Remembered between sessions.",
                    ),
                )
                stored = settings.value(
                    f"overlay/{mid}/opacity",
                    None,
                )
                pct = round(settings_float(stored, 0.85) * 100)
                spin.setValue(max(20, min(100, pct)))
                spin.valueChanged.connect(lambda v, m=mid: self._apply_module_opacity(m, v))
                self._opacity_spins[mid] = spin
                modules_layout.addWidget(spin, row, 2)

                reset = QToolButton(modules_panel)
                reset.setText("\u21ba")
                reset.setToolTip(tr("Give this module its original size back."))
                reset.setFixedHeight(spin.sizeHint().height())
                reset.clicked.connect(lambda _checked=False, m=mid: self._reset_module_size(m))
                self._reset_buttons[mid] = reset
                modules_layout.addWidget(reset, row, 3)
                row += 1
        modules_layout.setRowStretch(row, 1)

        # The list scrolls up and down when the window is short, never
        # sideways: it is as wide as the page, and the page cannot be made
        # narrower than a row needs.
        scroll = QScrollArea(self)
        scroll.setWidget(modules_panel)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setMinimumHeight(200)
        scroll.setMinimumWidth(
            modules_panel.minimumSizeHint().width() + scroll.verticalScrollBar().sizeHint().width()
        )

        # ----- Radar config -------------------------------------------
        self._radar_scale = QDoubleSpinBox(self)
        self._radar_scale.setRange(5.0, 200.0)
        self._radar_scale.setSingleStep(5.0)
        self._radar_scale.setSuffix(" m")
        self._radar_scale.setValue(_stored_number(_KEY_RADAR_SCALE, 30.0))

        self._red_m = QDoubleSpinBox(self)
        self._red_m.setRange(0.5, 50.0)
        self._red_m.setSingleStep(0.5)
        self._red_m.setSuffix(" m")
        self._red_m.setValue(_stored_number(_KEY_RADAR_RED, 2.0))

        self._yellow_m = QDoubleSpinBox(self)
        self._yellow_m.setRange(1.0, 80.0)
        self._yellow_m.setSingleStep(0.5)
        self._yellow_m.setSuffix(" m")
        self._yellow_m.setValue(_stored_number(_KEY_RADAR_YELLOW, 5.0))

        self._white_m = QDoubleSpinBox(self)
        self._white_m.setRange(2.0, 200.0)
        self._white_m.setSingleStep(1.0)
        self._white_m.setSuffix(" m")
        self._white_m.setValue(_stored_number(_KEY_RADAR_WHITE, 12.0))

        radar_form = QFormLayout()
        radar_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        radar_form.addRow(tr("Scale:"), self._radar_scale)
        radar_form.addRow(tr("Red:"), self._red_m)
        radar_form.addRow(tr("Yellow:"), self._yellow_m)
        radar_form.addRow(tr("White:"), self._white_m)
        radar_box = QGroupBox(tr("Radar"), self)
        radar_box.setLayout(radar_form)

        # ----- Delta config -------------------------------------------
        self._delta_scale = QSpinBox(self)
        self._delta_scale.setRange(200, 10_000)
        self._delta_scale.setSingleStep(100)
        self._delta_scale.setSuffix(" ms")
        self._delta_scale.setValue(round(_stored_number(_KEY_DELTA_SCALE, 2000)))
        delta_form = QFormLayout()
        delta_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        delta_form.addRow(tr("Full scale (\u00b1):"), self._delta_scale)
        delta_box = QGroupBox(tr("Delta bar"), self)
        delta_box.setLayout(delta_form)

        # ----- RPM redline --------------------------------------------
        self._rpm_redline = QSpinBox(self)
        self._rpm_redline.setRange(2000, 20_000)
        self._rpm_redline.setSingleStep(500)
        self._rpm_redline.setSuffix(" rpm")
        self._rpm_redline.setValue(round(_stored_number(_KEY_RPM_REDLINE, 8000)))
        rpm_form = QFormLayout()
        rpm_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        rpm_form.addRow(tr("Redline:"), self._rpm_redline)
        rpm_box = QGroupBox(tr("RPM"), self)
        rpm_box.setLayout(rpm_form)

        # ----- G-meter ------------------------------------------------
        self._g_full_scale = QDoubleSpinBox(self)
        self._g_full_scale.setRange(0.5, 4.0)
        self._g_full_scale.setSingleStep(0.25)
        self._g_full_scale.setSuffix(" g")
        self._g_full_scale.setValue(_stored_number(_KEY_G_SCALE, 2.0))
        gmeter_form = QFormLayout()
        gmeter_form.setLabelAlignment(Qt.AlignmentFlag.AlignRight)
        gmeter_form.addRow(tr("Full scale:"), self._g_full_scale)
        gmeter_box = QGroupBox(tr("G-meter"), self)
        gmeter_box.setLayout(gmeter_form)

        # ----- Pit limiter --------------------------------------------
        self._pit_limit_kmh = QDoubleSpinBox(self)
        self._pit_limit_kmh.setRange(20.0, 200.0)
        self._pit_limit_kmh.setSingleStep(1.0)
        self._pit_limit_kmh.setDecimals(1)
        self._pit_limit_kmh.setSuffix(" km/h")
        pit_raw = settings.value("overlay/pit_limiter/limit_kmh", 80.0)
        pit_default = max(20.0, min(200.0, settings_float(pit_raw, 80.0)))
        self._pit_limit_kmh.setValue(pit_default)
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
        session_form = QFormLayout()
        session_form.addRow("", self._session_compact)
        session_box = QGroupBox(tr("Session info"), self)
        session_box.setLayout(session_form)

        # ----- Display compatibility ----------------------------------
        self._fullscreen_compat = QCheckBox(
            tr("Borderless / windowed-fullscreen compat"),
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
        self._fullscreen_hint.setStyleSheet("color: #888; font-size: 10px;")

        display_layout = QVBoxLayout()
        display_layout.addWidget(self._lock)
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
            tr("Mirror overlays to VR (SteamVR / OpenVR)"),
            self,
        )
        self._vr_enable.setToolTip(
            tr(
                "Show the same overlay modules inside your VR headset "
                "via SteamVR. Requires SteamVR running and the optional "
                "'openvr' Python package. Each module shows the same "
                "content as on the desktop, at a fixed place in front of "
                "the seat: the position, size and opacity chosen on the "
                "desktop do not apply in VR.",
            ),
        )
        self._vr_enable.toggled.connect(self._toggle_vr_mirror)
        self._vr_status = QLabel("", self)
        self._vr_status.setWordWrap(True)
        vr_form = QFormLayout()
        vr_form.addRow("", self._vr_enable)
        vr_form.addRow("", self._vr_status)
        vr_box = QGroupBox(tr("VR"), self)
        vr_box.setLayout(vr_form)

        # ----- Status line (what the capture is doing: see _poll_runner) --
        self._status = QLabel("", self)
        self._status.setWordWrap(True)

        # ----- Layout -------------------------------------------------
        layout = QVBoxLayout(self)
        layout.addWidget(self._instructions)
        layout.addWidget(scroll, 1)
        grid = QGridLayout()
        # The two columns of settings are equally wide.
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        # Row 0: visual aids / timing
        grid.addWidget(radar_box, 0, 0)
        grid.addWidget(delta_box, 0, 1)
        # Row 1: drivetrain / forces
        grid.addWidget(rpm_box, 1, 0)
        grid.addWidget(gmeter_box, 1, 1)
        # Row 2: situational / pit
        grid.addWidget(session_box, 2, 0)
        grid.addWidget(pit_box, 2, 1)
        # Row 3: window-mode plumbing (full-width, applies to every module)
        grid.addWidget(display_box, 3, 0, 1, 2)
        # Row 4: VR mirror (full-width, applies to every module)
        grid.addWidget(vr_box, 4, 0, 1, 2)
        layout.addLayout(grid)
        layout.addWidget(self._status)

        # ----- Wiring -------------------------------------------------
        self._radar_scale.valueChanged.connect(self._apply_radar_config)
        self._red_m.valueChanged.connect(self._apply_radar_config)
        self._yellow_m.valueChanged.connect(self._apply_radar_config)
        self._white_m.valueChanged.connect(self._apply_radar_config)
        self._delta_scale.valueChanged.connect(self._apply_delta_config)
        self._rpm_redline.valueChanged.connect(self._apply_rpm_config)
        self._g_full_scale.valueChanged.connect(self._apply_g_config)
        self._pit_limit_kmh.valueChanged.connect(self._apply_pit_limiter_config)
        self._session_compact.toggled.connect(self._apply_session_overlay_mode)
        self._fullscreen_compat.toggled.connect(
            self._apply_fullscreen_compat_mode,
        )
        self._lock.toggled.connect(self._apply_lock)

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

    # ------------------------------------------------------------------
    # Toggle dispatch
    # ------------------------------------------------------------------

    def _deselect_all_modules(self) -> None:
        """Untick every module checkbox; the toggle handler hides each
        open window and remembers that it is off.
        """
        for cb in self._checkboxes.values():
            if cb.isChecked():
                cb.setChecked(False)

    def _toggle_vr_mirror(self, on: bool) -> None:
        """Enable/disable the SteamVR mirror of every visible module.

        Same widgets, same paint pipeline — the mirror just polls
        ``render_to_image()`` and uploads the bytes to OpenVR.
        """
        if on:
            # The LFS folder may have been configured since the last time.
            self._vr_mode_reader.forget()
            if self._vr_mirror is None:
                # Pass a callable so the mirror always sees the *current*
                # widget map, including modules toggled on after enable.
                self._vr_mirror = VrMirror(
                    provider=lambda: dict(self._widgets),
                    parent=self,
                )
                self._vr_mirror.state_changed.connect(self._on_vr_state_changed)
            ok = self._vr_mirror.enable()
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
            if mirror.stop_reason == REASON_QUIT:
                text = tr(
                    "SteamVR closed: the VR mirror was turned off. "
                    "Tick the box again when SteamVR is running."
                )
            else:
                text = tr("VR mirror stopped, SteamVR keeps refusing the overlays: ") + str(
                    mirror.last_error or ""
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
        """Build the multi-line status shown after a successful enable.

        Surfaces three pieces of evidence so the user can confirm the
        whole VR pipeline is wired up *before* putting on the headset:

        * HMD model from SteamVR (proves we're talking to the runtime),
        * the active scene-app, with a special ``LFS scene detected``
          callout when ``LFS.exe`` owns the compositor,
        * the LFS ``cfg.txt`` VR-mode setting when LFS is configured
          for OpenVR/Oculus but isn't focused yet.
        """
        mirror = self._vr_mirror
        if mirror is not None and mirror.state == STATE_FAILING:
            # Not "active": the overlays are not reaching the headset.
            lines: list[str] = [
                tr("VR mirror: SteamVR is refusing the overlays, retrying: ")
                + str(mirror.last_error or "")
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

        # LFS cfg.txt, for the selected display device (best-effort).
        # This is the pre-flight complement to the runtime scene check:
        # it tells the user whether LFS will even try to enter VR.
        cfg_found, vr_mode = self._vr_mode_reader.read()
        if cfg_found:
            if vr_mode is not None:
                backend, _system = vr_mode
                lines.append(
                    tr("LFS display device: VR headset (") + backend + ").",
                )
            else:
                lines.append(
                    tr(
                        "LFS is not set to a VR headset (Options \u2192 "
                        "Display \u2192 3D/VR). It renders to the flat "
                        "monitor, so SteamVR shows the desktop, not your "
                        "overlays."
                    ),
                )

        return "\n".join(lines)

    def _toggle_module(self, mid: str, on: bool) -> None:
        # Ticked or not is remembered here, where the user decides it;
        # closing the application does not untick anything.
        app_settings().setValue(_enabled_key(mid), bool(on))
        if not on and self._widgets.get(mid) is None:
            return
        w = self._ensure_module(mid)
        if w is None:
            return
        if on:
            w.show()
        else:
            w.hide()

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
            spin.setValue(max(20, min(100, pct)))
            spin.blockSignals(False)
        except (AttributeError, TypeError, ValueError):
            pass
        return w

    def _configure_freshly_created(self, mid: str, w: _LiveModuleWindow) -> None:
        """Push current config values into a newly-instantiated widget."""
        if mid == "radar" and isinstance(w, RadarWindow):
            w.set_radar_scale(self._radar_scale.value())
            w.set_thresholds(
                red_m=self._red_m.value(),
                yellow_m=self._yellow_m.value(),
                white_m=self._white_m.value(),
            )
        elif mid == "delta" and isinstance(w, DeltaBarWindow):
            w.set_full_scale_ms(self._delta_scale.value())
        elif mid == "rpm" and isinstance(w, RpmWindow):
            w.set_rpm_redline(self._rpm_redline.value())
        elif mid == "gmeter" and isinstance(w, GMeterWindow):
            w.set_full_scale_g(self._g_full_scale.value())
        elif mid == "pit_limiter" and isinstance(w, PitLimiterWindow):
            w.set_limit_kmh(self._pit_limit_kmh.value())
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

    # ------------------------------------------------------------------
    # Config propagation
    # ------------------------------------------------------------------

    def _apply_lock(self, locked: bool) -> None:
        app_settings().setValue(KEY_LOCKED, bool(locked))
        for w in self._widgets.values():
            if w is not None:
                w.set_locked(bool(locked))

    def _apply_radar_config(self) -> None:
        s = app_settings()
        s.setValue(_KEY_RADAR_SCALE, float(self._radar_scale.value()))
        s.setValue(_KEY_RADAR_RED, float(self._red_m.value()))
        s.setValue(_KEY_RADAR_YELLOW, float(self._yellow_m.value()))
        s.setValue(_KEY_RADAR_WHITE, float(self._white_m.value()))
        w = self._widgets.get("radar")
        if isinstance(w, RadarWindow):
            w.set_radar_scale(self._radar_scale.value())
            w.set_thresholds(
                red_m=self._red_m.value(),
                yellow_m=self._yellow_m.value(),
                white_m=self._white_m.value(),
            )

    def _apply_delta_config(self) -> None:
        app_settings().setValue(_KEY_DELTA_SCALE, int(self._delta_scale.value()))
        w = self._widgets.get("delta")
        if isinstance(w, DeltaBarWindow):
            w.set_full_scale_ms(self._delta_scale.value())

    def _apply_rpm_config(self) -> None:
        app_settings().setValue(_KEY_RPM_REDLINE, int(self._rpm_redline.value()))
        w = self._widgets.get("rpm")
        if isinstance(w, RpmWindow):
            w.set_rpm_redline(self._rpm_redline.value())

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
                "overlay/pit_limiter/limit_kmh",
                float(self._pit_limit_kmh.value()),
            )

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
            was_visible = w.isVisible()
            w.close()
            w.deleteLater()  # replaced: it must not stay connected to the source
            self._widgets[mid] = None
            if was_visible:
                self._toggle_module(mid, True)

    # ------------------------------------------------------------------
    # Runner polling
    # ------------------------------------------------------------------

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._poll_runner()
        self._timer.start()

    def hideEvent(self, event) -> None:
        self._timer.stop()
        super().hideEvent(event)

    def _poll_runner(self) -> None:
        """Refresh the status line (the source follows the file by itself)."""
        st = self._runner.status()
        path_str = st.get("live_file") or ""
        path = Path(path_str) if path_str else None
        running = bool(st.get("running"))
        if running and path is not None:
            self._status.setText(tr("Capture running. Reading: {path}").format(path=path))
        elif path is not None:
            self._status.setText(tr("Capture stopped. Last file: {path}").format(path=path))
        else:
            self._status.setText(
                tr("Press Capture in the bar above, then enable the modules you want.")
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
        self._timer.stop()
        self._vr_status_timer.stop()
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
