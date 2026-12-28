"""Channel metadata registry for MoTeC-style consumers.

Maps DataFrame column names → display label, units and group, so a
visualization app can build its "channel browser" tree without
hard-coding everything.

The registry is generated once from a small declaration table plus the
per-wheel naming convention used in :mod:`.replay` and :mod:`.derived`.

It is complete: every column of the capture schema and every column the
enrichment adds has an entry, in each language, and every help
text is keyed by a registered channel (``tests/test_channel_registry.py``
fails otherwise). Text columns such as ``car`` or ``ctx_track`` are
registered with ``plottable=False`` and left out of the default
:func:`channels_by_group` listing, which is the one channel browsers show.

Usage::

    from lfs_telemetry.telemetry.channels import CHANNELS, channel_info, ChannelInfo

    info = channel_info("speed_ms")
    info.label, info.units, info.group   # 'Speed', 'm/s', 'Vehicle'
"""

from __future__ import annotations

import html
from collections.abc import Callable
from dataclasses import dataclass

from .channel_interpretations import (
    _focus_notes_for,
    _interpretation_for,
    _interpretation_for_lang,
    channel_catalogue,
)
from .derived import TEXT_COLUMNS
from .protocol.packets import WHEEL_ORDER


def localized_group(group: str, language: str | None = None) -> str:
    """Localize the group label while preserving unknown group names."""
    catalogue = channel_catalogue(language)
    return catalogue.groups.get(group, group) if catalogue else group


@dataclass(frozen=True, slots=True)
class ChannelText:
    """The texts of one channel in one language.

    Plain text, not HTML: several of them contain ``<`` or ``>``
    ("throttle<0.05 ∧ brake<0.05"), so whoever puts them into rich text
    must escape them first.
    """

    label: str
    units: str
    group: str
    description: str
    interpretation: str
    engineer_focus: str
    driver_focus: str


@dataclass(frozen=True, slots=True)
class ChannelInfo:
    """Metadata for one telemetry channel."""

    column: str
    label: str
    units: str
    group: str
    description: str = ""
    interpretation: str = ""
    # False for text columns (car, track code, gear label...): described
    # in the registry, but not something a chart can draw.
    plottable: bool = True

    def localized(
        self,
        *,
        translate: Callable[[str], str] | None = None,
        language: str | None = None,
    ) -> ChannelText:
        """This channel's texts in the requested language.

        ``translate`` is the caller's own translator (the Studio passes
        its ``tr``): it is tried first, so an application can override a
        text, and the built-in tables fill in what it leaves
        untranslated. This is the one place that decides what a channel
        is called and how it is explained in each language; tooltips and
        the help dialog both render its result.
        """
        tr = translate or (lambda s: s)
        lang = (language or "en").lower()

        catalogue = channel_catalogue(lang)
        label = tr(self.label)
        if catalogue and label == self.label:
            label = catalogue.labels.get(self.label, self.label)
            # Handle wheel-suffixed labels like "Susp. travel FL" by
            # translating the base label and re-appending the corner code.
            if label == self.label:
                parts_lbl = self.label.rsplit(" ", 1)
                if len(parts_lbl) == 2 and parts_lbl[1] in WHEEL_ORDER:
                    base = tr(parts_lbl[0])
                    if base == parts_lbl[0]:
                        base = catalogue.labels.get(parts_lbl[0], parts_lbl[0])
                    label = f"{base} {parts_lbl[1]}"
        group = tr(self.group)
        if catalogue and group == self.group:
            group = catalogue.groups.get(self.group, self.group)

        description_text = self.description
        if catalogue and description_text:
            description_text = catalogue.descriptions.get(
                description_text,
                description_text,
            )
        description = tr(description_text) if description_text else ""

        interpretation_text = self.interpretation
        if catalogue:
            interpretation_text = _interpretation_for_lang(
                self.column,
                self.group,
                language=lang,
            )
        interpretation = tr(interpretation_text) if interpretation_text else ""

        engineer_focus, driver_focus = _focus_notes_for(
            self.column,
            self.group,
            language=lang,
        )
        return ChannelText(
            label=label,
            units=tr(self.units),
            group=group,
            description=description,
            interpretation=interpretation,
            engineer_focus=engineer_focus,
            driver_focus=driver_focus,
        )

    def tooltip_html(
        self,
        *,
        translate: Callable[[str], str] | None = None,
        language: str | None = None,
    ) -> str:
        """Rich HTML tooltip combining label, units, description and
        interpretation guidance. Safe to feed directly into Qt's
        ``ToolTipRole`` (Qt auto-detects HTML by the leading ``<``).

        The texts are escaped: unescaped, Qt's rich-text parser takes
        "<0.05 ∧ brake<0.05 ∧ ground speed>" for a tag and drops it.
        """
        lang = (language or "en").lower()
        text = self.localized(translate=translate, language=language)

        catalogue = channel_catalogue(lang)

        def tr(source: str) -> str:
            result = translate(source) if translate else source
            if catalogue and result == source:
                return catalogue.headings.get(source, source)
            return result

        def esc(value: str) -> str:
            return html.escape(value, quote=False)

        units = f" [{esc(text.units)}]" if text.units else ""
        parts = [
            f"<b>{esc(text.label)}</b>{units}",
            f"<i>{esc(text.group)} &middot; <code>{esc(self.column)}</code></i>",
        ]
        if text.description:
            parts.append(esc(text.description))
        for header, body in (
            (tr("How to read it"), text.interpretation),
            (tr("Engineer focus"), text.engineer_focus),
            (tr("Driver focus"), text.driver_focus),
        ):
            if body:
                parts.append(
                    f"<div style='margin-top:4px;'><u>{esc(header)}</u>: {esc(body)}</div>"
                )
        return "<div style='max-width:380px;'>" + "<br>".join(parts) + "</div>"


# (column, label, units, group, description)
_BASE: tuple[tuple[str, str, str, str, str], ...] = (
    # --- Lap position and time ---
    ("time_ms", "Time", "ms", "Lap", "LFS clock of the sample"),
    (
        "current_lap_dist_m",
        "Lap distance (driven)",
        "m",
        "Lap",
        "Distance the car has travelled since the start/finish line",
    ),
    (
        "indexed_distance_m",
        "Track position",
        "m",
        "Lap",
        "Position on the track ruler; wraps to 0 once per lap",
    ),
    # --- Vehicle ---
    (
        "speed_ms",
        "Speed",
        "m/s",
        "Vehicle",
        "Speedometer (from wheel rotation): drops under lock-up, overshoots under wheelspin",
    ),
    (
        "ground_speed_ms",
        "Ground speed",
        "m/s",
        "Vehicle",
        "Speed over the ground: magnitude of the OutSim velocity vector",
    ),
    # --- Engine / drivetrain ---
    ("rpm", "RPM", "rpm", "Engine", "Engine speed"),
    ("gear_lfs", "Gear", "", "Engine", "Canonical LFS gear (-1=R, 0=N, 1..N=forward)"),
    ("gear", "Gear (raw)", "", "Engine", "OutGauge gear byte: 0=R, 1=N, 2=1st (see gear_lfs)"),
    ("gear_label", "Gear label", "text", "Engine", "Gear as text: R, N, 1, 2, ..."),
    ("fuel", "Fuel", "frac", "Engine", "Fuel level (0..1)"),
    ("turbo_bar", "Turbo", "bar", "Engine", "Turbo boost"),
    ("eng_temp_c", "Engine temp", "°C", "Engine", "Always 0 in LFS. No usable OutGauge reading"),
    ("oil_temp_c", "Oil temp", "°C", "Engine", "Always 0 in LFS. No usable OutGauge reading"),
    (
        "oil_pressure_bar",
        "Oil pressure",
        "bar",
        "Engine",
        "Always 0 in LFS. No usable OutGauge reading",
    ),
    (
        "engine_ang_vel_rads",
        "Engine speed (OutSim)",
        "rad/s",
        "Engine",
        "Engine angular velocity (rpm × 2π/60)",
    ),
    (
        "max_torque_at_vel_nm",
        "Max torque at revs",
        "Nm",
        "Engine",
        "Engine torque available at full throttle at the current revs",
    ),
    # --- Driver inputs ---
    ("throttle", "Throttle", "frac", "Driver", "Throttle pedal (0..1)"),
    ("brake", "Brake", "frac", "Driver", "Brake pedal (0..1)"),
    ("clutch", "Clutch", "frac", "Driver", "Clutch pedal (0..1)"),
    ("input_throttle", "Throttle (OutSim)", "frac", "Driver", "Throttle input from OutSim (0..1)"),
    ("input_brake", "Brake (OutSim)", "frac", "Driver", "Brake input from OutSim (0..1)"),
    ("input_clutch", "Clutch (OutSim)", "frac", "Driver", "Clutch input from OutSim (0..1)"),
    (
        "input_steer",
        "Steer (raw)",
        "rad",
        "Driver",
        "Steering input as road-wheel angle (+ = left); not the steering-wheel angle",
    ),
    ("input_handbrake", "Handbrake", "frac", "Driver", "Handbrake input (0..1)"),
    (
        "steer_torque_nm",
        "Steer Torque",
        "Nm",
        "Driver",
        "Steering torque on the front wheels (LFS force feedback is proportional to it)",
    ),
    # --- Chassis dynamics ---
    # OutSim sends the angular velocity, the acceleration and the velocity
    # as world-frame vectors; the car-frame channels are derived from them
    # with the heading.
    (
        "ang_vel_x",
        "Ang. vel. X (world)",
        "rad/s",
        "Chassis",
        "World X (east) component of the angular velocity; not a roll or pitch rate",
    ),
    (
        "ang_vel_y",
        "Ang. vel. Y (world)",
        "rad/s",
        "Chassis",
        "World Y (north) component of the angular velocity; not a roll or pitch rate",
    ),
    ("ang_vel_z", "Yaw rate", "rad/s", "Chassis", "+ = anticlockwise from above (turning left)"),
    (
        "roll_rate_rads",
        "Roll rate",
        "rad/s",
        "Chassis",
        "Car frame: rotation about the car's nose (+ = right side going down)",
    ),
    (
        "pitch_rate_rads",
        "Pitch rate",
        "rad/s",
        "Chassis",
        "Car frame: rotation about the car's lateral axis (+ = nose going up)",
    ),
    ("heading", "Heading", "rad", "Chassis", "Anticlockwise from above; 0 = nose along world +Y"),
    ("pitch", "Pitch", "rad", "Chassis", "+ = nose up; includes the road gradient"),
    ("roll", "Roll", "rad", "Chassis", "+ = right side down; includes the road banking"),
    (
        "accel_x",
        "Accel. X (world)",
        "m/s²",
        "Chassis",
        "World X (east) component; not the car's longitudinal axis",
    ),
    (
        "accel_y",
        "Accel. Y (world)",
        "m/s²",
        "Chassis",
        "World Y (north) component; not the car's lateral axis",
    ),
    ("accel_z", "Vert. accel", "m/s²", "Chassis", "World Z, + = up (gravity not included)"),
    (
        "accel_long_mps2",
        "Long. accel",
        "m/s²",
        "Chassis",
        "Longitudinal acceleration, positive towards the front of the car",
    ),
    ("accel_lat_mps2", "Lat. accel", "m/s²", "Chassis", "Car frame: +right"),
    ("vel_x", "Vel. X (world)", "m/s", "Chassis", "World X (east) velocity"),
    ("vel_y", "Vel. Y (world)", "m/s", "Chassis", "World Y (north) velocity"),
    ("vel_z", "Vel. Z", "m/s", "Chassis", "World Z (up) velocity"),
    ("vel_long_mps", "Long. velocity", "m/s", "Chassis", "Car frame: +forward"),
    ("vel_lat_mps", "Lat. velocity", "m/s", "Chassis", "Car frame: +right (sideways motion)"),
    ("pos_x", "Pos. X", "m", "Chassis", "World X (east) position"),
    ("pos_y", "Pos. Y", "m", "Chassis", "World Y (north) position"),
    ("pos_z", "Pos. Z", "m", "Chassis", "World Z (up) position"),
    # --- Derived (chassis dynamics) ---
    ("yaw_rate_rads", "Yaw rate", "rad/s", "Derived", "Body yaw rate (z)"),
    (
        "yaw_rate_theoretical_rads",
        "Yaw rate (th)",
        "rad/s",
        "Derived",
        "Neutral-steer yaw rate from steered angle",
    ),
    (
        "understeer_index",
        "Understeer idx",
        "",
        "Derived",
        "Missing share of the neutral-steer yaw rate: + understeer, − oversteer",
    ),
    (
        "beta_deg",
        "Sideslip β",
        "°",
        "Derived",
        "atan2(v_lat, v_long); + = moving towards the car's right; NaN below 2 m/s",
    ),
    (
        "beta_rad",
        "Sideslip β (rad)",
        "rad",
        "Derived",
        "atan2(v_lat, v_long); + = moving towards the car's right; NaN below 2 m/s",
    ),
    (
        "transfer_long_n_real",
        "Long. transfer",
        "N",
        "Derived",
        "Load moved front → rear, from the wheel loads (+accel, −brake)",
    ),
    (
        "transfer_lat_n_real",
        "Lat. transfer",
        "N",
        "Derived",
        "Load moved right → left, from the wheel loads (+ in right-handers)",
    ),
    (
        "transfer_long_n_theoretical",
        "Long. transfer (th)",
        "N",
        "Derived",
        "Load moved front → rear, rigid-body estimate m·a_long·h/L",
    ),
    (
        "transfer_lat_n_theoretical",
        "Lat. transfer (th)",
        "N",
        "Derived",
        "Load moved right → left, rigid-body estimate m·a_lat·h/track",
    ),
    ("load_total_n", "Total load", "N", "Derived", "Sum of vertical loads"),
    ("load_front_frac", "Front load frac", "", "Derived", "Front axle share of the total load"),
    ("load_left_frac", "Left load frac", "", "Derived", "Left side share of the total load"),
    (
        "load_diag_fl_rr_frac",
        "Diag FL/RR frac",
        "",
        "Derived",
        "FL + RR share of the total load (cross weight)",
    ),
    (
        "brake_bias_front_real",
        "Brake bias front",
        "frac",
        "Derived",
        "Front share of net longitudinal tyre force with brake input above 5 %",
    ),
    (
        "ffb_load_ratio",
        "FFB load",
        "ratio",
        "Derived",
        "Absolute steering torque divided by the reference torque",
    ),
    ("steer_rate_rads", "Steer rate", "rad/s", "Derived", "d(input_steer)/dt"),
    (
        "steer_reversal_rate_hz",
        "Steer reversals",
        "Hz",
        "Derived",
        "Steering direction changes of at least 0.5° (road wheels) per second",
    ),
    ("throttle_rate_per_s", "Throttle rate", "1/s", "Derived", "d(throttle)/dt"),
    ("brake_rate_per_s", "Brake rate", "1/s", "Derived", "d(brake)/dt"),
    (
        "overlap_brake_throttle",
        "Brake/throttle overlap",
        "bool",
        "Derived",
        "throttle>0.05 ∧ brake>0.05 at the same time",
    ),
    # --- Derived (combined / synergy channels) ---
    (
        "g_total_g",
        "g-force total",
        "g",
        "Derived",
        "sqrt(a_long²+a_lat²)/g; friction-circle headline magnitude",
    ),
    (
        "susp_compression_front_avg_m",
        "Front compression",
        "m",
        "Derived",
        "Mean front-axle suspension compression",
    ),
    (
        "susp_compression_rear_avg_m",
        "Rear compression",
        "m",
        "Derived",
        "Mean rear-axle suspension compression",
    ),
    (
        "rake_compression_m",
        "Rake (Δ compression)",
        "m",
        "Derived",
        "Mean front suspension compression minus mean rear compression",
    ),
    (
        "slip_angle_balance_rad",
        "Slip balance (F−R)",
        "rad",
        "Derived",
        "Mean |tan(α)| at the front minus the rear. Small-angle approximation",
    ),
    (
        "brake_power_w",
        "Brake power",
        "W",
        "Derived",
        "Estimated braking power from net longitudinal tyre force and speed",
    ),
    (
        "throttle_reversal_rate_hz",
        "Throttle reversals",
        "Hz",
        "Derived",
        "Throttle direction changes of at least 2 % of travel per second",
    ),
    (
        "coasting",
        "Coasting",
        "bool",
        "Derived",
        "throttle<0.05 ∧ brake<0.05 ∧ ground speed>3 m/s",
    ),
    (
        "trail_brake_intensity",
        "Trail-brake intensity",
        "",
        "Derived",
        "brake × |input_steer| combines brake and steering inputs",
    ),
    (
        "chassis_roll_per_lat_g_rad_per_g",
        "Roll compliance",
        "rad/g",
        "Derived",
        "Suspension roll per g of lateral acceleration (+ = rolls away from the corner)",
    ),
    (
        "chassis_pitch_per_long_g_rad_per_g",
        "Pitch compliance",
        "rad/g",
        "Derived",
        "Suspension pitch per g of longitudinal acceleration (+ = dive / squat)",
    ),
    # --- Derived (track geometry; require a racing_lines/<TRACK>_racing.csv) ---
    ("track_node", "Track node", "", "Track", "Nearest row of the track table (0 = finish node)"),
    ("track_s_m", "Track s", "m", "Track", "Distance along the track line from the finish node"),
    ("track_z_m", "Track elevation", "m", "Track", "Height of the track line, interpolated"),
    (
        "track_heading_rad",
        "Track heading",
        "rad",
        "Track",
        "Direction of the track line, interpolated",
    ),
    ("track_curvature_1_per_m", "Track curvature", "1/m", "Track", "+left, -right"),
    ("track_radius_m", "Track radius", "m", "Track", "1/|curvature|, capped at 1e6 m"),
    ("track_slope_pct", "Track slope", "%", "Track", "100 · rise / horizontal run"),
    ("track_width_m", "Track width", "m", "Track", "Width of the drive corridor, interpolated"),
    (
        "track_offset_m",
        "Lateral offset",
        "m",
        "Track",
        "Signed distance to the track line, + = right",
    ),
    ("segment_id", "Segment id", "", "Track", "Geometry segment index"),
    ("segment_kind", "Segment kind", "text", "Track", "straight, left or right"),
    (
        "accel_x_road_mps2",
        "Long. accel (road)",
        "m/s²",
        "Derived",
        "Longitudinal acceleration corrected for the slope of the track",
    ),
    (
        "velocity_heading_rad",
        "Course",
        "rad",
        "Derived",
        "Direction of travel, atan2(vel_y, vel_x): anticlockwise from world +X",
    ),
    (
        "yaw_misalign_rad",
        "Course vs track",
        "rad",
        "Derived",
        "Direction of travel minus track direction (+ = heading to the track's left)",
    ),
    # --- Dash lights (OutGauge; the dl_* are the lamps that are lit) ---
    (
        "dash_lights",
        "Dash lights (fitted)",
        "bits",
        "Aids",
        "OutGauge DashLights: lamps this dashboard has (DL_x bit mask)",
    ),
    (
        "show_lights",
        "Dash lights (lit)",
        "bits",
        "Aids",
        "OutGauge ShowLights: lamps currently on (DL_x bit mask)",
    ),
    (
        "dl_tc_active",
        "TC lamp",
        "bool",
        "Aids",
        "Lit while traction control intervenes, and all the time when it is switched off",
    ),
    (
        "dl_abs_active",
        "ABS lamp",
        "bool",
        "Aids",
        "Lit while ABS intervenes, and all the time when it is switched off",
    ),
    ("dl_handbrake", "Handbrake on", "bool", "Aids", "Handbrake lamp lit"),
    ("dl_pit_limiter", "Pit limiter", "bool", "Aids", "Pit speed limiter lamp lit"),
    ("dl_oil_warn", "Oil warning", "bool", "Aids", "Oil pressure warning lamp lit"),
    ("dl_battery_warn", "Battery warn", "bool", "Aids", "Battery warning lamp lit"),
    ("dl_signal_l", "Indicator L", "bool", "Aids", "Left turn signal lit"),
    ("dl_signal_r", "Indicator R", "bool", "Aids", "Right turn signal lit"),
    ("dl_fullbeam", "Full beam", "bool", "Aids", "Full beam lamp lit"),
    ("dl_shift_light", "Shift light", "bool", "Aids", "Shift light lit"),
    # --- Session context (OutGauge identity + InSim state at capture time) ---
    ("car", "Car", "text", "Context", "Car code from OutGauge (e.g. XFG, or a mod's id)"),
    ("og_flags", "OutGauge flags", "bits", "Context", "OG_x bits: keys held, display units"),
    ("og_player_id", "OutGauge PLID", "", "Context", "Player id of the car OutGauge reports"),
    ("ctx_track", "Track", "text", "Context", "Track code from InSim (e.g. BL1)"),
    ("ctx_weather", "Weather", "enum", "Context", "InSim weather index of the track (0, 1, 2...)"),
    ("ctx_wind", "Wind", "enum", "Context", "InSim wind setting: 0 = off, 1 = weak, 2 = strong"),
    ("ctx_view_plid", "Viewed PLID", "", "Context", "InSim player id of the viewed car"),
    ("ctx_view_car", "Viewed car", "text", "Context", "Car of the viewed player"),
    (
        "ctx_race_in_progress",
        "Session type",
        "enum",
        "Context",
        "InSim RaceInProg: 0 = no race, 1 = race, 2 = qualifying",
    ),
    (
        "ctx_race_laps",
        "Race laps (code)",
        "",
        "Context",
        (
            "InSim RaceLaps codes. 0 = practice, 1–99 = lap count, 100–190 = 100–1000 laps "
            "in steps of 10, 191–238 = 1–48 hours, 255 = timing off"
        ),
    ),
    ("ctx_qual_minutes", "Qualifying length", "min", "Context", "InSim QualMins (0 in a race)"),
    ("ctx_lfs_version", "LFS version", "text", "Context", "LFS version reported by InSim"),
    ("ctx_view_lap_count", "Laps completed", "", "Context", "Laps completed by the viewed car"),
    ("ctx_view_last_lap_ms", "Last lap time", "ms", "Context", "Last lap time from InSim"),
    ("ctx_view_last_split1_ms", "Last split 1", "ms", "Context", "Last split 1 time from InSim"),
    ("ctx_view_last_split2_ms", "Last split 2", "ms", "Context", "Last split 2 time from InSim"),
    ("ctx_view_last_split3_ms", "Last split 3", "ms", "Context", "Last split 3 time from InSim"),
    (
        "ctx_view_last_hlv_code",
        "Last HLVC code",
        "enum",
        "Context",
        "Last hot-lap violation: 0 ground, 1 wall, 4 speeding, 5 out of bounds",
    ),
    (
        "ctx_view_last_hlv_name",
        "Last HLVC",
        "text",
        "Context",
        "Last hot-lap violation, as text",
    ),
    (
        "ctx_view_last_hlv_speed_ms",
        "Last HLVC speed",
        "m/s",
        "Context",
        "Car speed at the last hot-lap violation",
    ),
    ("ctx_view_handicap_mass_kg", "Handicap mass", "kg", "Context", "Added mass handicap"),
    (
        "ctx_view_handicap_t_res",
        "Intake restriction",
        "%",
        "Context",
        "Intake restriction handicap",
    ),
    (
        "ctx_view_tyre_compounds",
        "Tyre compounds",
        "text",
        "Context",
        "InSim compound codes, rear-left|rear-right|front-left|front-right",
    ),
    ("ctx_obh_count", "Object hits", "", "Context", "Object hits counted so far in the capture"),
    ("ctx_pit_stop_count", "Pit stops", "", "Context", "Pit stops counted so far in the capture"),
    (
        "ctx_session_generation",
        "Session number",
        "",
        "Context",
        "Session counter. A race restart or InSim reconnection starts a new lap sequence",
    ),
)

# Per-wheel template: (suffix, label, units, group, description).
_WHEEL_TEMPLATE: tuple[tuple[str, str, str, str, str], ...] = (
    ("susp_deflect_m", "Susp. travel", "m", "Suspension", "Compression from unloaded"),
    ("vertical_load_n", "Vert. load", "N", "Suspension", "Load perpendicular to the surface"),
    ("slip_ratio", "Slip ratio", "", "Tyre", "Longitudinal slip (+drive, -brake)"),
    ("tan_slip_angle", "tan(α)", "", "Tyre", "Tangent of the tyre slip angle"),
    # OutSim wheel forces are in car axes; the tyre-frame split is derived.
    ("x_force_n", "Force X (car)", "N", "Tyre", "Wheel force towards the car's right (car axes)"),
    ("y_force_n", "Force Y (car)", "N", "Tyre", "Wheel force forwards (car axes)"),
    ("ang_vel_rads", "Wheel ω", "rad/s", "Tyre", "Wheel angular velocity"),
    ("lean_rel_road_rad", "Camber rel.", "rad", "Suspension", "Wheel lean relative to the road"),
    ("air_temp_c", "Tyre air temp", "°C", "Tyre", "Temperature of the air inside the tyre"),
    ("slip_fraction", "Slip frac", "", "Tyre", "Sliding contact fraction"),
    ("touching", "Touching", "bool", "Tyre", "1 = the tyre touches the ground"),
    (
        "steer_rad",
        "Wheel steer",
        "rad",
        "Suspension",
        "Steer angle incl. Ackermann and toe (+ left)",
    ),
)


# Per-wheel template for *derived* columns.
_WHEEL_DERIVED: tuple[tuple[str, str, str, str, str], ...] = (
    (
        "wheel_{c}_tyre_long_force_n",
        "Tyre long. force",
        "N",
        "Tyre",
        "Force along the tyre's rolling direction (+drive, -brake)",
    ),
    (
        "wheel_{c}_tyre_lat_force_n",
        "Tyre lat. force",
        "N",
        "Tyre",
        "Force across the tyre (+ = towards its right)",
    ),
    (
        "friction_use_{c}",
        "Friction use",
        "",
        "Derived",
        "Share of the tyre's friction ellipse in use (tyre μ × measured load); NaN when unloaded",
    ),
    ("tyre_work_w_{c}", "Tyre work", "W", "Derived", "Estimated power loss from tyre slip"),
    (
        "wheel_{c}_susp_speed_mps",
        "Susp. speed",
        "m/s",
        "Suspension",
        "Damper velocity (>0 bump, <0 rebound)",
    ),
    (
        "wheel_{c}_lockup",
        "Lockup",
        "bool",
        "Derived",
        "Lock-up detected from negative slip and sliding contact",
    ),
    (
        "wheel_{c}_wheelspin",
        "Wheelspin",
        "bool",
        "Derived",
        "Wheelspin detected from positive slip and sliding contact",
    ),
    (
        "wheel_{c}_sliding",
        "Sliding",
        "bool",
        "Derived",
        "Lateral slide detected from slip angle and sliding contact",
    ),
)


def _build_registry() -> dict[str, ChannelInfo]:
    out: dict[str, ChannelInfo] = {}
    for col, lbl, units, group, desc in _BASE:
        out[col] = ChannelInfo(
            col,
            lbl,
            units,
            group,
            desc,
            _interpretation_for(col, group),
            plottable=col not in TEXT_COLUMNS,
        )
    for c in WHEEL_ORDER:
        for suffix, lbl, units, group, desc in _WHEEL_TEMPLATE:
            col = f"wheel_{c}_{suffix}"
            out[col] = ChannelInfo(
                col,
                f"{lbl} {c}",
                units,
                group,
                desc,
                _interpretation_for(col, group),
            )
        for tmpl, lbl, units, group, desc in _WHEEL_DERIVED:
            col = tmpl.format(c=c)
            out[col] = ChannelInfo(
                col,
                f"{lbl} {c}",
                units,
                group,
                desc,
                _interpretation_for(col, group),
            )
    return out


CHANNELS: dict[str, ChannelInfo] = _build_registry()


def channel_info(column: str) -> ChannelInfo:
    """Return :class:`ChannelInfo` for ``column``; falls back to bare metadata."""
    info = CHANNELS.get(column)
    if info is not None:
        return info
    # Unknown column → best-effort fallback so the UI never blows up. The
    # interpretation tables are still consulted: a column that follows a
    # known naming pattern gets that pattern's help text.
    return ChannelInfo(
        column=column,
        label=column,
        units="",
        group="Other",
        interpretation=_interpretation_for(column, "Other"),
    )


def group_help(group: str, language: str | None = None) -> str:
    """What a channel group is about, in the requested language.

    The paragraph the per-channel help falls back to for a channel
    without a text of its own; empty for an unknown group.
    """
    # An empty column name matches no per-channel rule: the group's text is left.
    return _interpretation_for_lang("", group, language=(language or "en").lower())


#: The order in which a browser of channels lists the groups. One that is not
#: here, such as that of the columns of a file which the registry does not
#: know, goes after them, by name.
GROUP_ORDER: tuple[str, ...] = (
    "Driver",
    "Vehicle",
    "Engine",
    "Chassis",
    "Suspension",
    "Tyre",
    "Derived",
    "Track",
    "Aids",
    "Lap",
    "Context",
)


def channels_by_group(columns: list[str] | None = None) -> dict[str, list[ChannelInfo]]:
    """Group known channels by ``group`` for tree-style channel browsers.

    The groups come in the order of :data:`GROUP_ORDER`, and the channels
    of each one by their label.

    If ``columns`` is given, restrict the listing to those (handy after
    inspecting a real DataFrame's ``df.columns``); every one of them is
    returned. Without ``columns`` the whole registry is listed as a
    channel browser needs it: only the channels a chart can draw
    (``plottable``), not the text columns.
    """
    if columns is not None:
        infos = [channel_info(col) for col in columns]
    else:
        infos = [info for info in CHANNELS.values() if info.plottable]
    groups: dict[str, list[ChannelInfo]] = {}
    for info in infos:
        groups.setdefault(info.group, []).append(info)
    for items in groups.values():
        items.sort(key=lambda i: i.label)
    known = [group for group in GROUP_ORDER if group in groups]
    return {group: groups[group] for group in known + sorted(groups.keys() - set(known))}


__all__ = [
    "CHANNELS",
    "ChannelInfo",
    "ChannelText",
    "channel_info",
    "channels_by_group",
    "group_help",
    "localized_group",
]
