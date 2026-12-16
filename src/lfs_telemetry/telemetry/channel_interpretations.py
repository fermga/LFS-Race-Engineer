"""EN interpretation tables, bilingual focus tables and the
helpers that resolve ``ChannelInfo.interpretation`` and the
engineer/driver focus pair for the tooltip renderer.

Extracted from :mod:`lfs_telemetry.telemetry.channels`. The
Spanish interpretation tables live in :mod:`.i18n_es` and are
re-imported here so the helpers can resolve either language.
"""

from __future__ import annotations

from .i18n_es import (
    _FOCUS_BY_COLUMN_ES,
    _INTERP_BY_COLUMN_ES,
    _INTERP_BY_GROUP_ES,
    _INTERP_BY_PATTERN_ES,
    _INTERP_BY_SUFFIX_ES,
)

__all__ = [
    "_focus_notes_for",
    "_interpretation_for",
    "_interpretation_for_lang",
]


_FOCUS_BY_COLUMN_EN: dict[str, tuple[str, str]] = {
    "speed_ms": (
        "Engineer: compare with ground_speed_ms to locate lock-ups"
        " (speedometer low) and wheelspin (speedometer high) before"
        " touching brake bias or the differential.",
        "Driver: a speedometer that dives under braking is a locked wheel;"
        " one that jumps on exit is wheelspin.",
    ),
    "ground_speed_ms": (
        "Engineer: compare minimum-speed and corner-exit speed by lap"
        " and sector to separate line losses from power losses.",
        "Driver: focus on carrying entry speed without delaying throttle pickup at the apex.",
    ),
    "throttle": (
        "Engineer: quantify throttle smoothness and time-at-full-"
        "throttle; spikes often correlate with traction instability.",
        "Driver: build one clean throttle ramp at exit instead of repeated stabs.",
    ),
    "brake": (
        "Engineer: check initial bite, release rate, and consistency"
        " across laps to tune bias and pedal map.",
        "Driver: brake hard early, then bleed pressure smoothly into turn-in to keep front grip.",
    ),
    "input_steer": (
        "Engineer: steering oscillations indicate instability or over-sensitive front axle setup.",
        "Driver: reduce micro-corrections; one decisive arc is usually"
        " faster than multiple small fixes.",
    ),
    "steer_torque_nm": (
        "Engineer: watch where the torque stops building with steering"
        " angle; that is where the front axle runs out of grip.",
        "Driver: if steering goes numb at apex, reduce steering angle demand and re-balance entry.",
    ),
    "accel_long_mps2": (
        "Engineer: compare peak decel and brake-release timing for"
        " braking performance benchmarking.",
        "Driver: maximize straight-line decel, then release progressively as steering is added.",
    ),
    "accel_lat_mps2": (
        "Engineer: use peak lateral-g by corner to identify where grip is under-used.",
        "Driver: aim to reach consistent lateral-g peaks without scrubbing mid-corner speed.",
    ),
    "understeer_index": (
        "Engineer: map peaks by corner phase to decide whether changes"
        " belong to front geometry, rear support, or diff.",
        "Driver: positive peaks suggest waiting for rotation; negative"
        " peaks ask for calmer throttle/steer timing.",
    ),
    "brake_bias_front_real": (
        "Engineer: track bias drift under load to validate setup and ABS behavior.",
        "Driver: if rear gets nervous on entry, move a touch forward;"
        " if front locks first, move rearward.",
    ),
}


def _interpretation_for_lang(
    column: str,
    group: str,
    *,
    language: str,
) -> str:
    if language != "es":
        return _interpretation_for(column, group)
    if column in _INTERP_BY_COLUMN_ES:
        return _INTERP_BY_COLUMN_ES[column]
    for suffix, text in _INTERP_BY_SUFFIX_ES:
        if column.endswith(suffix):
            return text
    for prefix, text in _INTERP_BY_PATTERN_ES:
        if column.startswith(prefix):
            return text
    if group in _INTERP_BY_GROUP_ES:
        return _INTERP_BY_GROUP_ES[group]
    # Nunca caer en texto vacío/genérico si no hay traducción puntual:
    # prioriza la explicación inglesa completa por canal.
    return _interpretation_for(column, group)


_FOCUS_BY_SUFFIX_EN: tuple[tuple[str, tuple[str, str]], ...] = (
    (
        "_slip_ratio",
        (
            "Engineer: find where each axle exceeds optimal slip under brake/"
            "traction to tune bias, diff and pedal maps.",
            "Driver: target one smooth brake release and one smooth throttle"
            " pickup to keep slip in the productive range.",
        ),
    ),
    (
        "_tan_slip_angle",
        (
            "Engineer: compare front vs rear slip-angle demand to localize"
            " understeer/oversteer by corner phase.",
            "Driver: avoid adding steering once the tyre is already sliding;"
            " prioritize rotation timing.",
        ),
    ),
    (
        "_vertical_load_n",
        (
            "Engineer: monitor load distribution across the axle to validate"
            " ARB/spring and ride-height changes.",
            "Driver: smoother pedal and steering transitions reduce abrupt"
            " load spikes and improve consistency.",
        ),
    ),
    (
        "_susp_speed_mps",
        (
            "Engineer: use HS/LS split to separate platform-control issues"
            " from curb/bump compliance issues.",
            "Driver: if the car feels bouncy after curbs, calm steering and"
            " throttle timing over rough sections.",
        ),
    ),
)
_FOCUS_BY_SUFFIX_ES: tuple[tuple[str, tuple[str, str]], ...] = (
    (
        "_slip_ratio",
        (
            "Ingeniero: identifica dónde cada eje supera el deslizamiento óptimo en"
            " frenada/tracción para ajustar reparto, diferencial y mapas.",
            "Piloto: busca una suelta de freno y una apertura de gas limpias"
            " para mantener el deslizamiento en su zona útil.",
        ),
    ),
    (
        "_tan_slip_angle",
        (
            "Ingeniero: compara demanda de deriva delante/detrás para localizar"
            " subviraje/sobreviraje por fase de curva.",
            "Piloto: evita pedir más volante cuando el neumático ya desliza;"
            " da prioridad al momento de la rotación.",
        ),
    ),
    (
        "_vertical_load_n",
        (
            "Ingeniero: monitoriza reparto de carga por eje para validar"
            " cambios de barras, muelles y alturas.",
            "Piloto: transiciones más suaves de pedales y volante reducen"
            " picos de carga y mejoran consistencia.",
        ),
    ),
    (
        "_susp_speed_mps",
        (
            "Ingeniero: usa el reparto HS/LS para separar problemas de"
            " plataforma de problemas de absorción de baches/pianos.",
            "Piloto: si el coche rebota tras piano, suaviza volante y gas"
            " al pasar por zonas rotas.",
        ),
    ),
)
_FOCUS_BY_PATTERN_EN: tuple[tuple[str, tuple[str, str]], ...] = (
    (
        "friction_use_",
        (
            "Engineer: identify which corner saturates first and redistribute"
            " load/grip with setup before chasing driving fixes.",
            "Driver: if one wheel saturates early, delay peak input and"
            " straighten exits before full throttle.",
        ),
    ),
    (
        "tyre_work_w_",
        (
            "Engineer: track thermal workload per corner to forecast tyre"
            " degradation and pressure evolution.",
            "Driver: reduce prolonged slides and wheelspin to keep tyre work"
            " and temperatures under control.",
        ),
    ),
)
_FOCUS_BY_PATTERN_ES: tuple[tuple[str, tuple[str, str]], ...] = (
    (
        "friction_use_",
        (
            "Ingeniero: localiza qué rueda satura primero y redistribuye"
            " carga/agarre con los reglajes antes de corregir al piloto.",
            "Piloto: si una rueda satura pronto, retrasa el pico de mando y"
            " endereza más antes de gas a fondo.",
        ),
    ),
    (
        "tyre_work_w_",
        (
            "Ingeniero: sigue trabajo térmico por rueda para anticipar"
            " degradación y evolución de presiones.",
            "Piloto: reduce deslizamientos largos y patinaje para mantener"
            " temperatura y desgaste bajo control.",
        ),
    ),
)
_FOCUS_BY_GROUP_EN: dict[str, tuple[str, str]] = {
    "Driver": (
        "Engineer: benchmark input timing and smoothness corner-by-corner"
        " to explain lap-time deltas.",
        "Driver: prioritize repeatable traces over one-off peaks; pace comes from consistency.",
    ),
    "Engine": (
        "Engineer: optimize shift points, thermal margins and fuel usage over stint length.",
        "Driver: keep the engine in its useful band and avoid limiter"
        " time that gives no extra acceleration.",
    ),
    "Chassis": (
        "Engineer: correlate inertia channels with setup changes to isolate"
        " balance and platform issues.",
        "Driver: read where the car rotates vs where it pushes, then adapt"
        " entry speed and release timing.",
    ),
    "Suspension": (
        "Engineer: verify platform control and curb compliance per corner"
        " to tune dampers/springs/ARBs.",
        "Driver: smoother curb usage and steering timing reduces upset and"
        " preserves grip on exits.",
    ),
    "Tyre": (
        "Engineer: monitor saturation, temperature trend and force balance"
        " to protect peak grip over the stint.",
        "Driver: avoid over-driving the tyre beyond peak slip windows; smoothness preserves speed.",
    ),
    "Track": (
        "Engineer: segment performance by curvature/slope/radius to target"
        " setup and gearing where it matters.",
        "Driver: use geometry channels to commit to consistent references"
        " for turn-in, apex and exit.",
    ),
}
_FOCUS_BY_GROUP_ES: dict[str, tuple[str, str]] = {
    "Driver": (
        "Ingeniero: compara el momento y la suavidad de los mandos curva a"
        " curva para explicar las diferencias de tiempo.",
        "Piloto: prioriza trazas repetibles frente a picos aislados;"
        " el ritmo llega por consistencia.",
    ),
    "Engine": (
        "Ingeniero: optimiza puntos de cambio, margen térmico y consumo durante el stint.",
        "Piloto: mantén el motor en su banda útil y evita tiempo en limitador que no acelera más.",
    ),
    "Chassis": (
        "Ingeniero: correlaciona canales inerciales con cambios de reglajes"
        " para aislar balance y plataforma.",
        "Piloto: identifica dónde rota y dónde empuja para ajustar"
        " velocidad de entrada y liberación.",
    ),
    "Suspension": (
        "Ingeniero: valida control de plataforma y absorción de piano por"
        " rueda para afinar amortiguación/muelles/barras.",
        "Piloto: un uso más limpio de piano y volante preserva apoyo y tracción de salida.",
    ),
    "Tyre": (
        "Ingeniero: vigila saturación, tendencia térmica y equilibrio de"
        " fuerzas para sostener agarre pico en el stint.",
        "Piloto: evita forzar el neumático más allá del deslizamiento de máximo agarre;"
        " la suavidad conserva neumático y ritmo.",
    ),
    "Track": (
        "Ingeniero: segmenta rendimiento por curvatura/pendiente/radio"
        " para enfocar reglajes y desarrollos.",
        "Piloto: usa la geometría para fijar referencias consistentes de entrada, ápice y salida.",
    ),
}


def _focus_notes_for(
    column: str,
    group: str,
    *,
    language: str,
) -> tuple[str, str]:
    if language == "es":
        if column in _FOCUS_BY_COLUMN_ES:
            return _FOCUS_BY_COLUMN_ES[column]
        for suffix, notes in _FOCUS_BY_SUFFIX_ES:
            if column.endswith(suffix):
                return notes
        for prefix, notes in _FOCUS_BY_PATTERN_ES:
            if column.startswith(prefix):
                return notes
        if group in _FOCUS_BY_GROUP_ES:
            return _FOCUS_BY_GROUP_ES[group]
        return (
            "Ingeniero: compara este canal por vuelta y por sector para"
            " separar problema de setup de problema de ejecución.",
            "Piloto: busca trazas limpias y repetibles; menor ruido suele"
            " traducirse en más confianza y ritmo.",
        )
    if column in _FOCUS_BY_COLUMN_EN:
        return _FOCUS_BY_COLUMN_EN[column]
    for suffix, notes in _FOCUS_BY_SUFFIX_EN:
        if column.endswith(suffix):
            return notes
    for prefix, notes in _FOCUS_BY_PATTERN_EN:
        if column.startswith(prefix):
            return notes
    if group in _FOCUS_BY_GROUP_EN:
        return _FOCUS_BY_GROUP_EN[group]
    return (
        "Engineer: use this channel to compare consistency by lap and"
        " sector, and to validate setup changes.",
        "Driver: track trend and repeatability; a cleaner, steadier trace usually means more pace.",
    )


_INTERP_BY_COLUMN: dict[str, str] = {
    # -------- Vehicle / Engine (OutGauge + OutSim) --------
    "speed_ms": (
        "What the speedometer shows (m/s), from OutGauge. LFS derives "
        "it from wheel rotation, not from the car's motion: it falls "
        "towards zero when the wheels lock under braking and jumps "
        "above the true speed with wheelspin. Use it to spot exactly "
        "those events; for speed comparisons between laps use "
        "ground_speed_ms."
    ),
    "ground_speed_ms": (
        "True speed of the car over the ground (m/s): the magnitude of "
        "the OutSim velocity vector. Overlay two laps on the same "
        "corner: the one carrying more speed at the apex is usually "
        "the better line. Sudden drops mean braking; long flat "
        "plateaus mark sections where you are speed-limited by "
        "aero/drag rather than grip. A gap to speed_ms means the "
        "wheels are locked (speedometer low) or spinning (speedometer "
        "high)."
    ),
    "rpm": (
        "Engine speed (revs/min) from OutGauge. Flat-top traces against "
        "the rev limit = upshifts left too late (you are hitting the "
        "limiter); large RPM drops on upshift = gear ratio too long or "
        "shift performed off the power band. For naturally-aspirated "
        "engines the sweet spot is staying inside the upper third of "
        "the torque curve."
    ),
    "gear_lfs": (
        "Currently engaged gear (R, N, 1..N) from OutGauge. Use this "
        "to audit shift points and downshifts: dropping a gear before "
        "the brakes are released loads the driven wheels mid-corner "
        "and can pitch the car. Compare with throttle/brake traces."
    ),
    "fuel": (
        "Fuel level as a fraction of tank capacity (0..1) from "
        "OutGauge. The downward slope is the instantaneous "
        "consumption rate; the FuelTracker module turns it into "
        "laps-remaining and pit windows. A sudden rise is a refuel "
        "at a pit stop."
    ),
    "eng_temp_c": (
        "OutGauge ‘EngTemp’ field (°C). LFS does not simulate coolant "
        "temperature and always sends 0, so this channel carries no "
        "information; it is kept because it is part of the capture "
        "format."
    ),
    "oil_temp_c": (
        "OutGauge ‘OilTemp’ field (°C). LFS does not simulate oil "
        "temperature and always sends 0, so this channel carries no "
        "information."
    ),
    "oil_pressure_bar": (
        "OutGauge ‘OilPressure’ field (bar). LFS does not simulate oil "
        "pressure and always sends 0, so this channel carries no "
        "information."
    ),
    "gear": (
        "Gear byte exactly as OutGauge sends it: 0 = reverse, 1 = "
        "neutral, 2 = first gear, and so on. Use gear_lfs (−1 = R, "
        "0 = N, 1 = first) for plots and comparisons."
    ),
    "engine_ang_vel_rads": (
        "Engine angular velocity (rad/s) from OutSim; rpm × 2π / 60. "
        "The same information as rpm, at the full OutSim rate and "
        "without the smoothing of the dashboard needle."
    ),
    "max_torque_at_vel_nm": (
        "Torque (N·m) the engine would deliver at full throttle at "
        "its current speed, from OutSim. Traced over a run through "
        "the gears it draws the engine's torque curve; multiply by "
        "engine_ang_vel_rads for the power available."
    ),
    "turbo_bar": (
        "Turbo boost pressure (bar) above atmospheric. A flat trace "
        "at peak boost = wastegate regulating correctly. Slow ramps "
        "at low RPM are turbo lag; sudden dips mid-throttle are "
        "blow-off events or wastegate flutter."
    ),
    # -------- Driver inputs (OutGauge) --------
    "throttle": (
        "Throttle pedal position (0..1) from OutGauge. The textbook "
        "shape exits a corner as a smooth, monotonic ramp from 0 to "
        "1; step inputs that bounce off 1.0 indicate aggressive "
        "throttle that the rear axle may not handle. Long 1.0 "
        "plateaus mark full-throttle sections; you can measure "
        "‘time at full throttle’ per lap to compare driving styles."
    ),
    "brake": (
        "Brake pedal position (0..1) from OutGauge. A good braking "
        "trace ramps quickly to a high initial peak (just below "
        "lock-up), then bleeds smoothly toward zero as you turn in "
        "(trail-braking). Stair-stepped releases reveal pedal "
        "modulation or ABS cycling; very flat plateaus near 1.0 mean "
        "you are pushing the brake into ABS or wheel lock."
    ),
    "clutch": (
        "Clutch pedal (0..1). Only meaningful around standing starts "
        "and gear shifts. A long partial-depress trace on launch is "
        "clutch slipping (used deliberately to manage wheelspin)."
    ),
    "input_steer": (
        "Steering input (rad), positive = left, expressed as the "
        "steer angle of the road wheels: it follows the mean of the "
        "two front wheel_steer channels and its maximum is the car's "
        "steering lock (20° on the FBM, 30° on the XFG), not the "
        "angle of the steering wheel in your hands. Smooth, single-arc "
        "traces indicate well-judged corner entry; a ‘sawtooth’ "
        "pattern of small reversals shows over-correction or a "
        "nervous chassis. The peak amplitude tied to corner radius "
        "hints at understeer/oversteer balance."
    ),
    "steer_torque_nm": (
        "Steering torque acting on the front wheels (N·m), as OutSim "
        "reports it. LFS force feedback is proportional to it, but it "
        "is not the torque at the steering column or at your wheel: "
        "a road car reaches 100–300 N·m here. Sudden sign changes "
        "denote rear snap; torque that stops growing, or falls, while "
        "you add lock mid-corner means the front tyres are saturated "
        "(understeer)."
    ),
    "input_handbrake": (
        "Handbrake input (0..1). Only used for handbrake turns, drift, "
        "or rallycross. A spike in normal racing is almost always a "
        "mistake."
    ),
    # -------- Chassis (OutSim — world-frame vectors + car-frame rotations) --------
    "accel_x": (
        "World-frame X component of the acceleration (m/s²), exactly as "
        "OutSim sends it: X points east on the map, whatever way the "
        "car is facing. It mixes braking and cornering depending on "
        "the heading, so it is not a longitudinal acceleration; plot "
        "accel_long_mps2 and accel_lat_mps2 instead."
    ),
    "accel_y": (
        "World-frame Y component of the acceleration (m/s²), exactly as "
        "OutSim sends it: Y points north on the map, whatever way the "
        "car is facing. It is not a lateral acceleration; plot "
        "accel_lat_mps2 and accel_long_mps2 instead."
    ),
    "accel_long_mps2": (
        "Longitudinal acceleration in the car frame (m/s²): the OutSim "
        "world-frame acceleration projected on the car's nose. "
        "Positive = accelerating, negative = braking. A clean braking "
        "trace shows a sharp negative step to the friction limit and "
        "stays flat (constant deceleration) before bleeding to 0 at "
        "turn-in. Reference figures: ~1 g braking = 9.81 m/s²; race "
        "slicks can pull 1.5–2 g."
    ),
    "accel_lat_mps2": (
        "Lateral acceleration in the car frame (m/s²): the OutSim "
        "world-frame acceleration projected across the car. Positive "
        "= towards the car's right (right-hand corner), negative = "
        "left-hand corner. Its absolute peak in a corner equals the "
        "lateral grip you actually used. Cross-plot against "
        "accel_long_mps2 (a ‘g–g diagram’) to see how well you fill "
        "the friction ellipse — missing quadrants reveal areas where "
        "you are leaving grip on the table."
    ),
    "vel_long_mps": (
        "Forward component of the car's velocity (m/s), from the OutSim "
        "world-frame velocity and the heading. Equal to the ground "
        "speed while the car travels where it points; it drops below "
        "it as the car slides sideways and turns negative in reverse."
    ),
    "vel_lat_mps": (
        "Sideways component of the car's velocity (m/s), positive to "
        "the car's right. Near zero on a straight; a few m/s in a "
        "corner is normal body slip, large values mean a slide or a "
        "spin."
    ),
    "accel_z": (
        "Vertical acceleration (m/s², + up) in world axes. It is the "
        "acceleration of the car's motion: gravity is not included, "
        "so it hovers around 0 on a smooth, flat road. Spikes are "
        "bumps, curb hits, or landings after a crest; sustained "
        "positive values mark a compression (dip), negative ones a "
        "crest."
    ),
    "ang_vel_z": (
        "Yaw rate (rad/s) about the vertical axis — how fast the car "
        "rotates in plan view; positive = anticlockwise seen from "
        "above, i.e. turning left. The pure-geometry expectation is "
        "v / R (speed ÷ corner radius); see understeer_index for the "
        "deviation."
    ),
    "ang_vel_x": (
        "World-frame X component of the angular velocity vector "
        "(rad/s), exactly as OutSim sends it. X points east on the "
        "map whatever way the car faces, so this is neither the roll "
        "rate nor the pitch rate: it is a heading-dependent mix of "
        "both. Plot roll_rate_rads and pitch_rate_rads instead."
    ),
    "ang_vel_y": (
        "World-frame Y component of the angular velocity vector "
        "(rad/s), exactly as OutSim sends it. Y points north on the "
        "map whatever way the car faces, so this is neither the roll "
        "rate nor the pitch rate. Plot roll_rate_rads and "
        "pitch_rate_rads instead."
    ),
    "roll_rate_rads": (
        "Roll rate (rad/s) about the car's longitudinal axis: the "
        "OutSim angular velocity projected on the nose. Positive = "
        "the right side is going down (the car is rolling to its "
        "right, as on entry to a left-hander). Big spikes in fast "
        "direction changes (chicanes) indicate soft anti-roll bars or "
        "springs and slow weight transfer."
    ),
    "pitch_rate_rads": (
        "Pitch rate (rad/s) about the car's lateral axis: the OutSim "
        "angular velocity projected across the car. Positive = the "
        "nose is rising. Negative pulses when the brakes go on "
        "(nose-dive), positive ones under throttle (squat). The "
        "magnitude scales with brake/throttle force divided by "
        "front/rear suspension stiffness; it also follows the road "
        "over crests and dips."
    ),
    "pitch": (
        "Chassis pitch angle (rad) in world axes, positive = nose up. "
        "It is an absolute attitude: it contains the gradient of the "
        "road (uphill reads positive) on top of brake dive (negative) "
        "and power squat (positive), so on a hilly track most of the "
        "trace is the road. For the body's own movement use "
        "rake_compression_m or chassis_pitch_per_long_g_rad_per_g."
    ),
    "roll": (
        "Chassis roll angle (rad) in world axes, positive = right "
        "side down. It is an absolute attitude: it contains the "
        "banking of the road on top of the body roll (a left-hander "
        "rolls the body to the right: positive). For the body's own "
        "roll on its suspension use chassis_roll_per_lat_g_rad_per_g "
        "or the four susp_deflect channels."
    ),
    "heading": (
        "Direction the car's nose points to in the world frame (rad): "
        "measured anticlockwise seen from above, 0 = along world +Y "
        "(north on the LFS map), wrapping at ±π. Mostly useful when "
        "overlaid on the track map; not very informative as a "
        "time-series trace by itself."
    ),
    # -------- Lap / track distance (OutSim distance fields) --------
    "current_lap_dist_m": (
        "Distance the car has travelled since it crossed the "
        "start/finish line (m), from OutSim. It depends on the line "
        "driven (a wide line makes a longer lap) and it stays at 0 "
        "for the whole first lap of a race started from the grid. To "
        "align corners between laps prefer indexed_distance_m."
    ),
    "indexed_distance_m": (
        "Position of the car along the track's own ruler (m), from "
        "OutSim: the same point of the track always reads the same "
        "value whatever line was driven. It wraps back to 0 once per "
        "lap, close to the start/finish line, and is valid from the "
        "first lap. The preferred x-axis to compare laps."
    ),
    # -------- Derived chassis dynamics --------
    "yaw_rate_rads": (
        "Measured yaw rate (rad/s). Compared against the theoretical "
        "neutral-car yaw rate it tells you the balance: see "
        "understeer_index."
    ),
    "yaw_rate_theoretical_rads": (
        "Yaw rate a perfectly neutral car would have at this speed "
        "and steering angle (v · tan(δ) / wheelbase). The gap to the "
        "measured yaw rate is what the front/rear axles are actually "
        "delivering."
    ),
    "beta_deg": (
        "Body sideslip angle (°): the angle between where the car "
        "points and where it is actually going, atan2(v_lat, v_long) "
        "with the car-frame velocity. Positive = the car travels "
        "towards its right, i.e. the nose points to the left of the "
        "direction of travel (the usual attitude in a fast left-"
        "hander); negative = mirrored (right-hander). A couple of "
        "degrees is normal and up to ~6° appears at the limit; a "
        "sustained value above ~8° means the car is sliding and "
        "probably losing time, and a spin sweeps towards ±180°. "
        "Undefined (blank) below 2 m/s."
    ),
    "beta_rad": (
        "Body sideslip angle in radians: atan2(v_lat, v_long) with "
        "the car-frame velocity, positive when the car travels "
        "towards its right. Same channel as beta_deg; see there for "
        "how to read it."
    ),
    "understeer_index": (
        "Share of the neutral-steer yaw rate the car does not "
        "deliver: (yaw_theoretical − yaw_measured) / |yaw_theoretical|, "
        "measured in the direction the car is actually turning, so it "
        "reads the same in left- and right-handers. 0 = neutral; "
        "towards +1 = understeer (front pushing wide; +1 = not "
        "rotating at all); negative = oversteer (rear yawing more "
        "than the steering asks for); below −1 = the car rotates "
        "against the steering (opposite lock). Blank below 5 m/s and "
        "with less than ~1° of steering. Most cars are set up to "
        "understeer at speed, so expect positive values in fast "
        "corners and watch how the level changes: entry, mid-corner or exit "
        "diagnose different setup problems (front geometry, weight "
        "transfer, diff)."
    ),
    "transfer_long_n_real": (
        "Measured longitudinal weight transfer (N): the load moved "
        "from the front axle to the rear axle, from the four wheel "
        "loads (front static share × total − front). Positive under "
        "acceleration (load shifts rearward), negative under braking "
        "(load shifts forward). Overlay it with "
        "transfer_long_n_theoretical, which is the same quantity from "
        "m · a_long · h_cg / wheelbase: a lasting gap means the car "
        "spec (mass, CG height, weight distribution) or the aero "
        "balance is not what the formula assumes."
    ),
    "transfer_lat_n_real": (
        "Measured lateral weight transfer (N): the load moved from "
        "the right wheels to the left wheels, (left − right) / 2. "
        "Positive in right-hand corners (the left side is the outside "
        "one), negative in left-handers. Overlay it with "
        "transfer_lat_n_theoretical (m · a_lat · h_cg / track). How "
        "the total splits between the front and rear axles depends on "
        "roll stiffness: biasing it forward adds front transfer (more "
        "understeer) and vice-versa."
    ),
    "transfer_long_n_theoretical": (
        "Longitudinal weight transfer a rigid car would have (N): "
        "m · a_long · h_cg / wheelbase, positive under acceleration "
        "(load to the rear), negative under braking. Same sign and "
        "definition as transfer_long_n_real, so the two can be "
        "overlaid."
    ),
    "transfer_lat_n_theoretical": (
        "Lateral weight transfer a rigid car would have (N): "
        "m · a_lat · h_cg / average track, positive in right-hand "
        "corners (load to the left wheels). Same sign and definition "
        "as transfer_lat_n_real, so the two can be overlaid."
    ),
    "load_total_n": (
        "Sum of all four wheel vertical loads (N). Should hover "
        "around the car’s weight (m · g) plus aero downforce. Brief "
        "dips below static weight indicate a wheel airborne or all-"
        "round unloading over a crest."
    ),
    "load_front_frac": (
        "Fraction of total vertical load carried by the front axle "
        "(0..1). Static values for road cars sit around 0.55–0.60 "
        "(front-engined) or 0.40–0.45 (rear-engined); braking "
        "transients can push it past 0.75."
    ),
    "load_left_frac": (
        "Fraction of total load on the left side of the car (0..1). "
        "Right-hand corners load the left side; magnitude depends on "
        "lateral g and CG height."
    ),
    "load_diag_fl_rr_frac": (
        "Diagonal load: (FL + RR) / total. Differences from 0.5 in "
        "steady-state cornering indicate chassis cross-weight; in "
        "transients it reveals chassis twist (especially on curbs "
        "and crests)."
    ),
    "brake_bias_front_real": (
        "Actual front brake bias under braking (front_brake_force / "
        "total_brake_force). If it diverges from the dialled-in "
        "value, either ABS is intervening on one axle or one set of "
        "tyres has locked up. Front-bias too high = front lock-up; "
        "too low = rear lock-up and snap oversteer."
    ),
    "ffb_load_ratio": (
        "Steering torque as a ratio to a reference torque (0 to about "
        "1; kerb strikes go higher). If the car has a reference "
        "(steer_torque_ref_nm in cars.json, e.g. the torque at which "
        "your wheel saturates), 1.0 is that torque and time at or "
        "above 1.0 is force-feedback clipping: lower the FFB strength "
        "until the peaks fit, because clipped FFB loses front-end "
        "information. Without one the reference is this lap's 99.5th "
        "percentile of |torque|, so 1.0 only means ‘about the highest "
        "torque of this lap’: read the shape, not the level, and do "
        "not compare laps by it."
    ),
    "steer_rate_rads": (
        "Rate of change of the steering input (rad/s at the road "
        "wheels, i.e. the steering-wheel speed divided by the "
        "steering ratio). High peaks are abrupt corrections; a smooth "
        "driver shows low, rounded peaks at turn-in."
    ),
    "throttle_rate_per_s": (
        "How fast the throttle pedal is moving (pedal travel per "
        "second): positive while it is being applied, negative while "
        "lifting. 1/s means the whole travel in one second; sharp "
        "positive spikes at corner exit are the stabs that break "
        "traction."
    ),
    "brake_rate_per_s": (
        "How fast the brake pedal is moving (pedal travel per "
        "second): positive while pressure builds, negative on "
        "release. The release rate into the corner is the signature "
        "of trail braking: slow and steady is what keeps the front "
        "loaded."
    ),
    "overlap_brake_throttle": (
        "1 while both pedals are pressed more than 5 % at the same "
        "time: left-foot braking, or a lazy foot. Deliberate on some "
        "cars to settle the rear; otherwise it wastes fuel and "
        "brakes."
    ),
    "steer_reversal_rate_hz": (
        "Steering reversals per second, counted over the last second. "
        "A reversal is a change of steering direction followed by at "
        "least 0.5° of road-wheel angle the other way, wherever the "
        "wheel is: sawing at the wheel in the middle of a corner "
        "counts, a steady turn-in does not. High values (>2 Hz "
        "sustained) reveal hand-wrestling and corner exit "
        "instability; low and steady values characterise a clean, "
        "‘planted’ lap."
    ),
    "g_total_g": (
        "Total horizontal acceleration magnitude in g, "
        "sqrt(a_long²+a_lat²)/g. The "
        "headline number on a friction-circle plot: how close the "
        "car is to the combined-grip envelope at any instant. "
        "Sustained values close to the tyre/aero limit mean little "
        "margin is left for steering or throttle."
    ),
    "susp_compression_front_avg_m": (
        "Mean of front-axle suspension compression (m). A direct "
        "ride-height proxy on the front axle; rises under braking "
        "and aero load, falls over crests. Trend across a lap "
        "exposes bottoming risk and aero-platform stability."
    ),
    "susp_compression_rear_avg_m": (
        "Mean of rear-axle suspension compression (m). Same idea as "
        "the front channel but for rear ride height; rises on power "
        "squat and high downforce, drops over crests and on lift-"
        "off."
    ),
    "rake_compression_m": (
        "Front-minus-rear axle compression (m). Positive ⇒ nose-down "
        "attitude (typical on entry / under heavy braking); negative "
        "⇒ tail-down (power-on, big aero on rear). Aero-sensitive "
        "cars are very fussy about this trace staying inside a "
        "narrow band through the corner."
    ),
    "slip_angle_balance_rad": (
        "Kinematic balance: mean(|α_front|) − mean(|α_rear|) in rad. "
        "Positive ⇒ front tyres are sliding more than the rear "
        "(understeer); negative ⇒ rear is sliding more (oversteer). "
        "Complements understeer_index — this one is a direct slip-"
        "angle reading, the other one is yaw-rate based."
    ),
    "brake_power_w": (
        "Instantaneous mechanical power going into the brakes (W) "
        "while the pedal is down: |sum of longitudinal tyre force| × "
        "ground speed. Integrate per lap or per braking zone to get a "
        "reliable brake-heat / pad-wear proxy and to spot zones "
        "where bias or cooling needs work."
    ),
    "throttle_reversal_rate_hz": (
        "Throttle reversals per second, counted over the last second "
        "with the same definition as steer_reversal_rate_hz: a change "
        "of pedal direction followed by at least 2 % of travel the "
        "other way. A ramp applied in steps is not a reversal. High "
        "sustained values mean pedal-tap / lift-stab driving which "
        "upsets longitudinal balance and burns the driven tyres. "
        "Smooth drivers keep this low except in clear "
        "traction-management bursts."
    ),
    "coasting": (
        "Boolean flag: throttle < 0.05 ∧ brake < 0.05 ∧ ground speed "
        "> 3 m/s. Marks mid-corner coasting / lift-off phases — useful "
        "to study lift-off oversteer technique and to quantify how "
        "much of the lap is spent neither braking nor accelerating."
    ),
    "trail_brake_intensity": (
        "brake × |input_steer|. Non-zero only when both pedal and "
        "hand are engaged, i.e. on trail-braking corner entry. "
        "Higher peaks ⇒ more combined load on the front tyres; "
        "compare per-corner to balance entry rotation against "
        "front-end overload."
    ),
    "chassis_roll_per_lat_g_rad_per_g": (
        "Roll gradient in rad/g: how far the body rolls on its "
        "suspension per g of lateral acceleration. The roll comes from "
        "the left/right suspension deflections relative to the car at "
        "rest, so road banking does not enter it. Positive = the body "
        "rolls away from the corner, in left- and right-handers alike; "
        "a road car shows roughly 0.03–0.10 rad/g (2–6°/g), a stiff "
        "single-seater far less. Blank below ~0.2 g lateral. Direct "
        "probe for ARB and spring choice — a sudden jump at a given "
        "corner phase usually means the suspension just hit a "
        "bump-stop or the inside wheel went light."
    ),
    "chassis_pitch_per_long_g_rad_per_g": (
        "Pitch gradient in rad/g: how far the body pitches on its "
        "suspension per g of longitudinal acceleration. The pitch "
        "comes from the front/rear suspension deflections relative to "
        "the car at rest, so the road gradient does not enter it. "
        "Positive = brake dive under braking and squat under power "
        "(the normal behaviour); compare the two phases to judge "
        "anti-dive / anti-squat and the springs of each axle. Blank "
        "below ~0.2 g longitudinal."
    ),
    "accel_x_road_mps2": (
        "Longitudinal (car-frame) acceleration corrected for road "
        "slope. Isolates what brakes/engine actually do from the help "
        "or hindrance of a slope. Use this instead of accel_long_mps2 "
        "for power-and-brake analysis on undulating tracks."
    ),
    "velocity_heading_rad": (
        "Course of the car (rad): the direction of its velocity "
        "vector in the world frame, atan2(vel_y, vel_x), i.e. "
        "anticlockwise from world +X (note that heading is measured "
        "from +Y). Blank below 1 m/s. Compared with the track "
        "direction it gives yaw_misalign_rad; for the car's own slip "
        "angle see beta_deg."
    ),
    "yaw_misalign_rad": (
        "Direction of travel minus the direction of the track line at "
        "the car's position (rad), wrapped to ±π. Positive = the car "
        "is moving towards the left of the track's direction, "
        "negative = towards the right; it swings through zero as you "
        "cross from one side of the road to the other between entry, "
        "apex and exit. It describes the line, not the attitude of "
        "the car: the body slip angle is beta_deg."
    ),
    # -------- Track geometry (racing_lines/<TRACK>_racing.csv) --------
    # The car is projected onto the track line (the path through the LFS
    # nodes) and every value is interpolated between the two nodes around it.
    "track_node": (
        "Nearest row of the track table, counted from the finish node "
        "(row 0); it is not the node id LFS uses in its own files. "
        "Discrete integer; useful as a join key but not as a y-axis."
    ),
    "track_s_m": (
        "Distance along the track line from the finish node (m), "
        "found by projecting the car onto the line: continuous, 0 at "
        "the finish node and the lap length just before it. Ideal as "
        "x-axis when comparing laps; it follows indexed_distance_m "
        "within centimetres."
    ),
    "track_z_m": (
        "Height of the track line at the car's position (m), "
        "interpolated between the two nodes around it."
    ),
    "track_heading_rad": (
        "Direction of the track line at the car's position (rad), "
        "interpolated between nodes and measured anticlockwise from "
        "world +X like velocity_heading_rad (the car's heading channel "
        "is measured from +Y instead). yaw_misalign_rad is the "
        "direction of travel relative to it."
    ),
    "track_curvature_1_per_m": (
        "Signed curvature κ of the track line at the car's position "
        "(1/m), interpolated between nodes; + = left-hander, − = "
        "right-hander, ~0 = straight. The reciprocal gives the local "
        "corner radius."
    ),
    "track_radius_m": (
        "Local corner radius R = 1/|κ| (m), capped at 1,000 km on a "
        "straight. Smaller radius = tighter corner. Sets the "
        "upper-bound cornering speed via v = sqrt(μ · g · R) for given "
        "grip."
    ),
    "track_slope_pct": (
        "Track gradient (%) at the car's position: rise over "
        "horizontal distance along the track line. Positive = uphill. "
        "Used together with accel_long_mps2 to remove slope effects."
    ),
    "track_width_m": (
        "Width of the AI drive corridor (m) at the car's position — "
        "the usable racing surface, interpolated between nodes."
    ),
    "track_offset_m": (
        "Lateral position of the car (m): perpendicular distance from "
        "the track line, positive to the right of the direction of "
        "travel and negative to the left. Compare it between laps to "
        "see where you use more road; the corridor is track_width_m "
        "wide but the line is not always in its middle."
    ),
    "segment_kind": (
        "Categorical tag for the current track segment: straight | "
        "left | right. Useful to group statistics by segment type."
    ),
    "segment_id": (
        "Integer ID of the current segment (straight or corner). "
        "Segment 0 contains the finish line, so it covers both ends of "
        "a lap. Lets you aggregate metrics per corner across laps and "
        "stints."
    ),
    # -------- Aids / dashboard lights (OutGauge ShowLights bits) --------
    "dl_tc_active": (
        "Traction-control lamp on the dashboard. LFS lights it while "
        "TC is cutting power and also keeps it lit when TC is switched "
        "off, so a lamp that never goes out means ‘TC off’, not ‘TC "
        "working all lap’. Short flashes are interventions: frequent "
        "ones mean you are asking for more longitudinal grip than the "
        "driven tyres can deliver — back off throttle on exits or "
        "soften the diff. Always 0 on cars without the lamp."
    ),
    "dl_abs_active": (
        "ABS lamp on the dashboard. LFS lights it while ABS is "
        "releasing brake pressure and also keeps it lit when ABS is "
        "switched off, so a lamp that never goes out means ‘ABS off’. "
        "Short flashes are interventions: frequent ones mean brake "
        "pressure exceeds the locking threshold for those tyres — "
        "ease off, or shift bias toward the saturating axle. Always 0 "
        "on cars without the lamp."
    ),
    "dl_pit_limiter": "Pit-lane speed limiter engaged.",
    "dl_handbrake": "Handbrake engaged warning.",
    "dl_shift_light": (
        "Shift-light trigger (engine near its optimum upshift RPM). "
        "Use as a coaching aid against the rpm trace."
    ),
    "dash_lights": (
        "OutGauge DashLights bit mask: the lamps this car's dashboard "
        "is fitted with. It is constant for a car and says nothing "
        "about the lap; the dl_* channels are decoded from "
        "show_lights."
    ),
    "show_lights": (
        "OutGauge ShowLights bit mask: the lamps that are lit right "
        "now (same DL_x bits as dash_lights). The dl_* channels are "
        "its individual bits."
    ),
    # -------- Session context (InSim) --------
    "ctx_wind": (
        "Wind setting of the session from InSim: 0 = off, 1 = weak, "
        "2 = strong. It is a setting, not a measured wind speed; LFS "
        "does not report the wind's speed or direction."
    ),
    "dl_oil_warn": "Oil warning (low pressure or high temperature).",
    "dl_battery_warn": "Battery / alternator warning.",
    "dl_fullbeam": "High beam on.",
    "dl_signal_l": "Left turn indicator.",
    "dl_signal_r": "Right turn indicator.",
}
_INTERP_BY_SUFFIX: tuple[tuple[str, str], ...] = (
    (
        "_susp_deflect_m",
        (
            "Suspension travel at this corner (m). Positive = compressed "
            "relative to ride height. Short spikes are bumps; sustained "
            "compression reflects steady weight transfer. Watching all "
            "four corners side-by-side reveals body roll, pitch and "
            "diagonal load."
        ),
    ),
    (
        "_vertical_load_n",
        (
            "Vertical load (N) on this tyre. If it touches 0 the tyre is "
            "airborne (no grip). A left/right imbalance in steady state "
            "indicates body roll; a front/rear imbalance indicates pitch."
        ),
    ),
    (
        "_slip_ratio",
        (
            "Longitudinal slip ratio (dimensionless). 0 = pure rolling; "
            "positive = driving (tyre spinning faster than ground), "
            "negative = braking (tyre rotating slower). Peak tyre "
            "longitudinal grip occurs around |0.10–0.15|; sustained "
            "values past that mean the tyre is sliding."
        ),
    ),
    (
        "_tan_slip_angle",
        (
            "tan(α), where α is the tyre slip angle — the angle between "
            "the tyre’s heading and its velocity vector. Peak lateral "
            "grip lives around α ≈ 6–8° (tan ≈ 0.10–0.14). Bigger means "
            "the tyre is sliding sideways rather than gripping."
        ),
    ),
    (
        "_x_force_n",
        (
            "Force of this wheel on the car towards the car's right (N), "
            "in car axes, as OutSim sends it. On the rear wheels it is "
            "the tyre's lateral force; on a steered front wheel it mixes "
            "lateral and longitudinal tyre force: use the "
            "tyre_lat_force / tyre_long_force channels to read the tyre."
        ),
    ),
    (
        "_y_force_n",
        (
            "Force of this wheel on the car forwards (N), in car axes, "
            "as OutSim sends it. On a steered wheel a share of the "
            "cornering force (F_lat·sin(steer)) appears here and looks "
            "like braking: use the tyre_long_force channel to read "
            "drive and brake forces."
        ),
    ),
    (
        "_tyre_lat_force_n",
        (
            "Lateral force generated by the tyre contact patch (N), "
            "across the tyre: the car-frame wheel force rotated by the "
            "wheel's steer angle. Positive = towards the tyre's right, "
            "so its sign tracks the cornering direction. Saturation at "
            "a flat plateau is the maximum lateral grip the tyre can "
            "provide."
        ),
    ),
    (
        "_tyre_long_force_n",
        (
            "Longitudinal force at the contact patch (N), along the "
            "tyre's rolling direction: positive when driving forward, "
            "negative when braking; close to zero on a free-rolling "
            "wheel even in a corner. Per the friction ellipse, "
            "generating large lateral force reduces the maximum "
            "longitudinal force you can add at the same time."
        ),
    ),
    (
        "_ang_vel_rads",
        (
            "Wheel angular velocity (rad/s). Multiply by tyre radius to "
            "get the rolling speed; comparing it with ground speed gives "
            "the slip ratio."
        ),
    ),
    (
        "_lean_rel_road_rad",
        (
            "Wheel camber angle relative to the road surface (rad). The "
            "dynamic camber — what the tyre actually sees — and the key "
            "input for lateral grip from a cambered tyre."
        ),
    ),
    (
        "_air_temp_c",
        (
            "Inflation-air temperature inside the tyre (°C) as modelled "
            "by LFS. It rises with energy input and is the most stable "
            "indicator of tyre work; a sudden rise signals abuse "
            "(lock-ups, slides). Carcass and surface temperatures are not "
            "available separately in OutSim/OutGauge."
        ),
    ),
    (
        "_slip_fraction",
        (
            "Fraction of the contact patch that is sliding (0..1). "
            "Values near 1 mean the tyre is past the linear region; "
            "very useful to spot ‘scrubbing’ on the limit."
        ),
    ),
    (
        "_touching",
        (
            "1 when the tyre is in contact with a surface, 0 when it is "
            "airborne. Use it to mask other tyre channels that become "
            "meaningless mid-air."
        ),
    ),
    (
        "_steer_rad",
        (
            "Steered angle of this road wheel (rad), positive = left, "
            "including toe and Ackermann geometry (the inner wheel "
            "steers more than the outer in a tight corner). input_steer "
            "is the mean demand for the two front wheels; the rear "
            "wheels only show their static toe."
        ),
    ),
    (
        "_susp_speed_mps",
        (
            "Damper velocity (m/s). Positive = compressing (bump); "
            "negative = extending (rebound). The HS/LS histogram in the "
            "Damper tab splits this into high-speed (bump strikes) and "
            "low-speed (chassis motion) regimes; a balanced car has "
            "well-filled low-speed lobes and brief, capped high-speed "
            "tails."
        ),
    ),
)
_INTERP_BY_PATTERN: tuple[tuple[str, str], ...] = (
    (
        "friction_use_",
        (
            "Tyre friction-ellipse utilisation = sqrt((F_long / "
            "(μ_long·Fz))² + (F_lat / (μ_lat·Fz))²), with the wheel's "
            "measured vertical load Fz (downforce included) and the "
            "tyre coefficients of the car spec. Around 1.0 the contact "
            "patch is fully used and you cannot add more lateral or "
            "longitudinal force without losing grip elsewhere. Peaks "
            "above 1 mean the tyre delivered more than the spec's μ "
            "(the defaults are conservative: calibrate the car) or a "
            "load transient. Blank while the wheel is in the air or "
            "carries under 10 % of its static load. If just one wheel "
            "reaches saturation while the others lag, the setup is "
            "unbalanced (anti-roll, ride height, pressures, alignment)."
        ),
    ),
    (
        "tyre_work_w_",
        (
            "Mechanical power dissipated by the tyre (W) — the energy "
            "going into heat and wear. Integrate over a lap and divide "
            "across the four tyres to see which corner is the hottest "
            "worked and likely degrading first."
        ),
    ),
)
_INTERP_BY_GROUP: dict[str, str] = {
    "Vehicle": (
        "Basic car state: the speedometer reading from OutGauge and "
        "the true ground speed from OutSim."
    ),
    "Engine": (
        "Powertrain channels: RPM, gear, fuel and turbo from OutGauge, "
        "engine speed and available torque from OutSim. The engine and "
        "oil temperature and oil pressure fields exist but LFS leaves "
        "them at 0."
    ),
    "Driver": (
        "Driver inputs: throttle, brake, clutch, handbrake, steering "
        "and FFB torque. The cleanest indicator of driving style."
    ),
    "Chassis": (
        "OutSim chassis dynamics: acceleration (m/s²), velocity, "
        "angular velocity (rad/s) and attitude angles. OutSim sends "
        "the vectors in world axes (X east, Y north, Z up); the "
        "longitudinal / lateral channels are those vectors rotated by "
        "the heading."
    ),
    "Suspension": (
        "Per-corner suspension state: travel, vertical load, damper "
        "velocity and steered wheel angle."
    ),
    "Tyre": (
        "Per-corner tyre behaviour: slip ratio, slip angle, "
        "longitudinal/lateral forces, inflation temperature and "
        "contact-patch flags."
    ),
    "Aids": (
        "OutGauge ShowLights bitfield: state of TC, ABS, pit limiter, indicators and warning lamps."
    ),
    "Derived": (
        "Quantities computed by Studio from the raw OutSim/OutGauge "
        "channels — understeer index, weight transfers, friction "
        "utilisation, etc."
    ),
    "Lap": ("Time and lap-relative distances used as x-axis and to align traces between laps."),
    "Track": (
        "Static track geometry sampled at the current racing-line "
        "node: curvature, radius, slope, width and the lateral "
        "offset of the car within the corridor."
    ),
    "Context": (
        "Session context recorded with each sample: car, track, "
        "weather and wind settings, and what InSim last reported for "
        "the viewed car (laps, splits, penalties). Used to filter and "
        "group captures rather than to plot."
    ),
}


def _interpretation_for(column: str, group: str) -> str:
    """English "how to read it" text for a column.

    Resolution order: exact column name, per-wheel suffix, derived-name
    prefix, group fallback, empty string. Every key of these tables must
    match at least one registered channel (see tests/test_channel_registry.py).
    """
    if column in _INTERP_BY_COLUMN:
        return _INTERP_BY_COLUMN[column]
    for suffix, text in _INTERP_BY_SUFFIX:
        if column.endswith(suffix):
            return text
    for prefix, text in _INTERP_BY_PATTERN:
        if column.startswith(prefix):
            return text
    return _INTERP_BY_GROUP.get(group, "")
