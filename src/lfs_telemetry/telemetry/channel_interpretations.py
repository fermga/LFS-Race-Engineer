"""Resolve channel interpretations and driver and engineer notes in the selected language."""

from __future__ import annotations

from ..languages import (
    LANG_CHINESE,
    LANG_FRENCH,
    LANG_GERMAN,
    LANG_ITALIAN,
    LANG_PORTUGUESE,
    LANG_RUSSIAN,
    LANG_SPANISH,
    LANG_TURKISH,
)
from .channel_catalogue import ChannelCatalogue, ChannelHelp
from .i18n_es import (
    _DESCRIPTION_ES_FALLBACK,
    _FOCUS_BY_COLUMN_ES,
    _GROUP_ES_FALLBACK,
    _INTERP_BY_COLUMN_ES,
    _INTERP_BY_GROUP_ES,
    _INTERP_BY_PATTERN_ES,
    _INTERP_BY_SUFFIX_ES,
    _LABEL_ES_FALLBACK,
)

__all__ = [
    "_focus_notes_for",
    "_interpretation_for",
    "_interpretation_for_lang",
    "channel_catalogue",
]


_FOCUS_BY_COLUMN_EN: dict[str, tuple[str, str]] = {
    "speed_ms": (
        "Compare with ground_speed_ms and check the slip ratio of each wheel when the "
        "two speeds diverge.",
        "A low speedometer reading under braking can signal a lock-up. A high reading "
        "on exit can signal wheelspin.",
    ),
    "ground_speed_ms": (
        "Compare minimum speed and speed at a fixed point on exit. Check the time "
        "difference at the next braking point.",
        ("If a faster entry delays full throttle, compare your speed down the following straight."),
    ),
    "throttle": (
        "Compare throttle application with driven-wheel slip and the time spent at full throttle.",
        "If the wheels spin on exit, try feeding in power as you unwind the steering.",
    ),
    "brake": (
        "Compare where braking starts, how quickly the pedal is released and how much "
        "speed the car carries into the turn on each lap.",
        (
            "If the front wheels lock at turn-in, compare the brake release with a lap "
            "where they kept rolling."
        ),
    ),
    "input_steer": (
        "Compare steering corrections with yaw rate to see how the car responds at the "
        "same point on successive laps.",
        "If you make repeated corrections, check whether you turned in earlier or "
        "carried more speed than on a steadier lap.",
    ),
    "steer_torque_nm": (
        "Compare steering torque with front slip angle, wheel load and yaw response as "
        "steering increases.",
        (
            "If the steering gets lighter mid-corner, check whether adding lock actually "
            "tightens your line."
        ),
    ),
    "accel_long_mps2": (
        "Compare deceleration at the same speed and check when brake release begins.",
        "Check how you release the brake as you steer and whether the car stays stable.",
    ),
    "accel_lat_mps2": (
        ("Compare lateral acceleration at similar speeds and check line, banking and tyre loads."),
        "When one lap shows a higher peak, check whether you also kept more speed on exit.",
    ),
    "understeer_index": (
        "Compare peaks on entry, at the apex and on exit with brake release and "
        "throttle application.",
        "If the car runs wide, check your entry speed. If the rear steps out on exit, "
        "try applying the throttle more gradually.",
    ),
    "brake_bias_front_real": (
        "Compare the front share of braking force with axle loads and wheel slip as the "
        "driver releases the brake.",
        "If the car loses stability on entry, compare when you release the brake and "
        "start turning with a steadier lap.",
    ),
}


_FOCUS_BY_SUFFIX_EN: tuple[tuple[str, tuple[str, str]], ...] = (
    (
        "_slip_ratio",
        (
            "Check whether more slip produces more longitudinal force at a similar wheel "
            "load under braking or acceleration.",
            "Check whether releasing the brake or applying the throttle more smoothly "
            "reduces sudden changes in slip.",
        ),
    ),
    (
        "_tan_slip_angle",
        (
            "Compare front and rear slip angles with tyre forces at entry, apex and exit.",
            "If the front tyres slide, check whether more steering changes your line or "
            "only increases slip.",
        ),
    ),
    (
        "_vertical_load_n",
        (
            "Compare the inside and outside wheel loads on each axle as the car turns in "
            "and straightens out.",
            "Check how the inside wheel load changes as you release the brake and apply steering.",
        ),
    ),
    (
        "_susp_speed_mps",
        (
            "Compare compression and rebound speeds on kerbs with those in steady corners.",
            "If the car bounces after a kerb, compare how soon you can get back on the "
            "throttle on different lines.",
        ),
    ),
)
_FOCUS_BY_SUFFIX_ES: tuple[tuple[str, tuple[str, str]], ...] = (
    (
        "_slip_ratio",
        (
            "A igual carga por rueda, comprueba si un mayor deslizamiento genera más fuerza "
            "longitudinal al frenar o acelerar.",
            "Comprueba si al soltar el freno o dar gas con más suavidad se reducen los "
            "cambios bruscos de deslizamiento.",
        ),
    ),
    (
        "_tan_slip_angle",
        (
            "Compara la deriva delantera y trasera con las fuerzas de los neumáticos a la "
            "entrada, en el vértice y a la salida.",
            "Si deslizan los neumáticos delanteros, comprueba si girar más cambia tu "
            "trazada o solo aumenta la deriva.",
        ),
    ),
    (
        "_vertical_load_n",
        (
            "Compara la carga de las ruedas interior y exterior de cada eje al iniciar el "
            "giro y al enderezar el coche.",
            "Comprueba cómo cambia la carga de la rueda interior al soltar el freno y "
            "empezar a girar.",
        ),
    ),
    (
        "_susp_speed_mps",
        (
            "Compara las velocidades de compresión y extensión sobre los pianos y en apoyos "
            "estables.",
            "Si el coche rebota tras un piano, compara cuándo puedes volver a dar gas con "
            "distintas trazadas.",
        ),
    ),
)
_FOCUS_BY_PATTERN_EN: tuple[tuple[str, tuple[str, str]], ...] = (
    (
        "friction_use_",
        (
            "Check which wheel reaches the highest estimated utilisation and compare its "
            "load and slip across laps.",
            "If a wheel spins on exit, try unwinding the steering further before going to "
            "full throttle.",
        ),
    ),
    (
        "tyre_work_w_",
        (
            "Compare estimated energy loss by wheel with slip events and changes in tyre "
            "air temperature.",
            "Check which corners cause prolonged wheelspin or sliding on successive laps.",
        ),
    ),
)
_FOCUS_BY_PATTERN_ES: tuple[tuple[str, tuple[str, str]], ...] = (
    (
        "friction_use_",
        (
            "Identifica qué rueda alcanza el mayor uso estimado de agarre y compara su "
            "carga y deslizamiento entre vueltas.",
            "Si una rueda patina a la salida, prueba a enderezar más el volante antes de "
            "acelerar a fondo.",
        ),
    ),
    (
        "tyre_work_w_",
        (
            "Compara la pérdida de energía estimada por rueda con los deslizamientos y la "
            "evolución de la temperatura del aire del neumático.",
            "Localiza las curvas en las que las ruedas patinan o deslizan durante más "
            "tiempo en varias vueltas seguidas.",
        ),
    ),
)
_FOCUS_BY_GROUP_EN: dict[str, tuple[str, str]] = {
    "Driver": (
        "Compare pedal and steering inputs at the same point on different laps.",
        (
            "Look for a corner where the same correction keeps appearing and compare your "
            "entry speed."
        ),
    ),
    "Engine": (
        (
            "Compare RPM, shift points and fuel use over the stint. Use only channels with "
            "a valid signal."
        ),
        "Compare acceleration after shifting on the same straight in different laps.",
    ),
    "Chassis": (
        "Compare yaw rate and lateral acceleration with steering input to see how "
        "quickly the car responds.",
        "Check where the car starts to turn or runs wide, then review your entry speed "
        "and when you release the brake.",
    ),
    "Suspension": (
        "Compare suspension travel and wheel load before, during and after a kerb strike.",
        "Compare lines over the kerb and check which lets you accelerate again with "
        "fewer steering corrections.",
    ),
    "Tyre": (
        "Compare tyre force, slip and load at the same point on successive laps.",
        "Check whether repeated slides start when you brake, turn or apply power.",
    ),
    "Track": (
        "Use curvature and slope to locate repeatable differences in braking points and "
        "exit speed between laps.",
        "Use geometry channels to commit to consistent references for turn-in, apex and exit.",
    ),
}
_FOCUS_BY_GROUP_ES: dict[str, tuple[str, str]] = {
    "Driver": (
        "Compara los pedales y la dirección en el mismo punto de distintas vueltas.",
        "Busca una curva en la que repitas una corrección y compara tu velocidad de entrada.",
    ),
    "Engine": (
        (
            "Compara el régimen, los puntos de cambio y el consumo durante la tanda. Usa "
            "solo canales con una señal válida."
        ),
        "Compara la aceleración tras cambiar de marcha en la misma recta de varias vueltas.",
    ),
    "Chassis": (
        "Compara la velocidad de guiñada y la aceleración lateral con el giro del "
        "volante para ver cuánto tarda en reaccionar el coche.",
        "Observa dónde empieza a girar el coche o se abre la trazada. Revisa la "
        "velocidad de entrada y cuándo sueltas el freno.",
    ),
    "Suspension": (
        "Compara el recorrido de suspensión y la carga por rueda antes, durante y "
        "después de pisar un piano.",
        "Compara las trazadas sobre el piano y observa cuál te permite volver a "
        "acelerar con menos correcciones de volante.",
    ),
    "Tyre": (
        "Compara la fuerza, el deslizamiento y la carga del neumático en el mismo punto "
        "de vueltas sucesivas.",
        "Comprueba si los deslizamientos repetidos empiezan al frenar, al girar o al dar gas.",
    ),
    "Track": (
        "Usa la curvatura y la pendiente para localizar diferencias que se repiten "
        "entre vueltas en los puntos de frenada y la velocidad de salida.",
        "Usa la geometría para fijar referencias consistentes de entrada, ápice y salida.",
    ),
}


_INTERP_BY_COLUMN: dict[str, str] = {
    # -------- Vehicle / Engine (OutGauge + OutSim) --------
    "speed_ms": (
        "Speedometer reading in m/s from OutGauge. It follows wheel rotation and can "
        "fall below ground speed under lock-up or exceed it during wheelspin. Compare "
        "laps using ground_speed_ms when available."
    ),
    "ground_speed_ms": (
        "Speed from the OutSim velocity vector, including vertical speed when "
        "available. Compare the minimum speed and the speed at a fixed point on exit. A "
        "higher apex speed may cost time on exit. If speed_ms differs, check wheel "
        "slip."
    ),
    "rpm": (
        "Engine speed (revs/min) from OutGauge. A flat trace at the rev limit "
        "can indicate time spent on the limiter. Compare the RPM drop after each "
        "upshift with the time it takes to regain acceleration on the same "
        "straight."
    ),
    "gear_lfs": (
        "OutGauge gear converted to −1 for reverse, 0 for neutral and 1 upwards for "
        "forward gears. Compare downshifts with brake release, RPM and driven-wheel "
        "slip."
    ),
    "fuel": (
        "OutGauge reports the fraction of the tank remaining, from 0 to 1. Compare "
        "readings one full lap apart to estimate consumption. A sudden rise during a "
        "pit stop suggests refuelling. Exclude that lap from the average."
    ),
    "eng_temp_c": (
        "LFS always sends 0 in the OutGauge EngTemp field. This channel gives no "
        "information about engine temperature or overheating."
    ),
    "oil_temp_c": (
        "LFS always sends 0 in the OutGauge OilTemp field. Oil temperature is unavailable."
    ),
    "oil_pressure_bar": (
        "LFS always sends 0 in the OutGauge OilPressure field. Read dl_oil_warn for the "
        "dashboard warning. There is no pressure measurement here."
    ),
    "gear": (
        "Gear byte exactly as OutGauge sends it: 0 = reverse, 1 = "
        "neutral, 2 = first gear, and so on. Use gear_lfs (−1 = R, "
        "0 = N, 1 = first) for plots and comparisons."
    ),
    "engine_ang_vel_rads": (
        "Engine angular velocity in rad/s from OutSim. Convert from rpm with rpm × 2π / "
        "60. Compare the signals at the same time because OutGauge and OutSim can "
        "update at different rates."
    ),
    "max_torque_at_vel_nm": (
        "Full-throttle torque available at the current engine speed in N·m from OutSim. "
        "Multiply by engine_ang_vel_rads for available power in watts. The driver may "
        "be requesting less at part throttle."
    ),
    "turbo_bar": (
        "Boost pressure above atmospheric pressure in bar. Compare its rise at similar "
        "RPM, gear and throttle. A dip can coincide with a lift or a shift. The trace "
        "alone cannot identify its cause."
    ),
    # -------- Driver inputs (OutGauge) --------
    "throttle": (
        "OutGauge throttle input from 0 to 1. Compare the first application on exit "
        "with the point where you can hold full throttle. Check for driven-wheel slip "
        "if you repeatedly lift between those points."
    ),
    "brake": (
        "OutGauge brake input from 0 to 1. Compare the initial application and release "
        "as you turn in. Full pedal travel alone cannot confirm wheel lock or ABS "
        "intervention. Check wheel slip and the ABS lamp."
    ),
    "clutch": (
        "OutGauge clutch pedal position from 0 to 1. Compare the release with RPM and "
        "driven-wheel speed at the start and during shifts. Pedal position alone cannot "
        "tell you how much the clutch slips."
    ),
    "input_steer": (
        "Requested road-wheel angle in radians, positive to the left. The steering "
        "wheel in your hands can turn through a larger angle. Compare input_steer with "
        "the individual front-wheel angles and yaw rate at similar speeds."
    ),
    "steer_torque_nm": (
        "Torque about the steering axes of the front wheels in N·m. LFS uses it for "
        "force feedback. The torque at your steering wheel depends on the hardware and "
        "settings. If the trace falls as you add steering, compare front tyre load, "
        "slip and lateral force."
    ),
    "input_handbrake": (
        "Handbrake input from 0 to 1. Compare any application with the rear wheel "
        "speeds and yaw rate, especially in tight turns."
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
        "Horizontal acceleration along the car’s heading in m/s². Positive points "
        "forward. Negative values can reflect braking, lifting, drag or a climb. "
        "Compare with the pedal traces, speed and track slope."
    ),
    "accel_lat_mps2": (
        "Horizontal acceleration across the car in m/s², positive to the right and "
        "negative to the left. Plot against accel_long_mps2 to see how braking and "
        "cornering overlap. The peaks depend on speed, line and banking. They cannot "
        "establish the remaining grip on their own."
    ),
    "vel_long_mps": (
        "Horizontal velocity along the car’s heading in m/s, negative in reverse. "
        "Sideways or vertical motion can make the magnitude smaller than ground speed."
    ),
    "vel_lat_mps": (
        "Horizontal velocity across the car in m/s, positive to the right. Check "
        "beta_deg and forward speed to distinguish a change of sideslip angle from a "
        "change of speed."
    ),
    "accel_z": (
        "Vertical acceleration in m/s², positive upwards. On smooth level ground it "
        "stays near zero. Compare spikes over bumps, kerbs and crests with suspension "
        "travel and wheel loads."
    ),
    "ang_vel_z": (
        "OutSim angular velocity about the vertical axis in rad/s, positive "
        "anticlockwise when seen from above. A left turn gives a positive yaw rate. Use "
        "understeer_index for a comparison with the geometric reference."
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
        "Roll rate (rad/s) about the car's longitudinal axis, given by the "
        "OutSim angular velocity projected along the car towards the nose. "
        "Positive = the right side is going down, as on entry to a left-hander. "
        "In a chicane, compare the roll rate peaks with steering reversals and "
        "the transfer of load from one side to the other."
    ),
    "pitch_rate_rads": (
        "Pitch rate (rad/s) about the car's lateral axis, given by the OutSim "
        "angular velocity projected across the car. Positive = the nose is "
        "rising. Look for negative pulses when braking and positive ones under "
        "throttle. Crests and dips also affect pitch rate. Compare with the "
        "pedal traces and the suspension travel on each axle."
    ),
    "pitch": (
        "Chassis pitch in radians, positive with the nose up. The reading includes road "
        "gradient. Use chassis_pitch_per_long_g_rad_per_g to study pitch from "
        "suspension travel."
    ),
    "roll": (
        "Chassis roll in radians, positive with the right side down. The reading "
        "includes road banking. Compare the left and right suspension travel or use "
        "chassis_roll_per_lat_g_rad_per_g to study body roll."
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
        "driven (a wide line makes a longer lap) and LFS does not move it "
        "during the whole first lap of a race started from the grid. To "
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
        "Yaw rate about the vertical axis in rad/s, positive for a left turn. Compare "
        "with yaw_rate_theoretical_rads and understeer_index at similar speeds and "
        "steering angles."
    ),
    "yaw_rate_theoretical_rads": (
        "Geometric reference in rad/s, v × tan(δ) / wheelbase. δ is the requested "
        "road-wheel angle. Studio uses ground speed when available and the speedometer "
        "otherwise. Wheelbase errors and wheel slip with a speedometer reading can bias "
        "this estimate."
    ),
    "beta_deg": (
        "Body sideslip in degrees, atan2(v_lat, v_long). Positive means the car moves "
        "to its right relative to its nose, negative to its left. Compare at the same "
        "corner and speed. A rapid change can indicate a slide. Blank below 2 m/s "
        "horizontal speed."
    ),
    "beta_rad": (
        "Body sideslip angle in radians: atan2(v_lat, v_long) with "
        "the car-frame velocity, positive when the car travels "
        "towards its right. Same channel as beta_deg; see there for "
        "how to read it."
    ),
    "understeer_index": (
        "d × (yaw_theoretical − yaw_measured) / |yaw_theoretical|. d is the sign of "
        "measured yaw rate, or of theoretical yaw rate below 0.02 rad/s in magnitude. "
        "In either direction, 0 means the car matches the reference. Positive suggests "
        "understeer, negative suggests oversteer. A value of +1 means no rotation. "
        "Below −1 the car turns against the steering. Blank below 5 m/s or with less "
        "than 0.02 rad of steering."
    ),
    "transfer_long_n_real": (
        "Longitudinal load transfer in N. Multiply the current total wheel load by the "
        "static front weight fraction and subtract the current front axle load. Positive "
        "means load has shifted rearwards, negative forwards. Compare with "
        "transfer_long_n_theoretical at similar points over several laps. The estimate uses "
        "acceleration and car geometry. A difference alone cannot identify its cause."
    ),
    "transfer_lat_n_real": (
        "Measured lateral weight transfer (N), the load moved from the right "
        "wheels to the left wheels, (left − right) / 2. Positive in right-hand "
        "corners (the left side is the outside one), negative in left-handers. "
        "Overlay it with transfer_lat_n_theoretical (m · a_lat · h_cg / track). "
        "Compare the left and right wheel loads on each axle to see how much "
        "each contributes to the total."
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
        "Sum of the four vertical wheel loads in N. Look for changes over crests and "
        "dips. Check each wheel’s load and contact flag to see whether it leaves the "
        "road."
    ),
    "load_front_frac": (
        "Front axle load divided by total vertical load. Compare the value on a "
        "straight at steady speed with the peak under braking at a similar speed. "
        "Downforce and weight distribution affect the baseline."
    ),
    "load_left_frac": (
        "Fraction of total load on the left side of the car (0..1). "
        "Right-hand corners load the left side; magnitude depends on "
        "lateral g and CG height."
    ),
    "load_diag_fl_rr_frac": (
        "(FL + RR) / total vertical load. Compare this diagonal with its value on a "
        "smooth straight. Cornering, kerbs and an uneven road can all change the ratio. "
        "A departure from 0.5 alone cannot establish chassis twist."
    ),
    "brake_bias_front_real": (
        "Sum of the front tyres’ longitudinal forces divided by the sum for all four "
        "tyres. Shown above 5 % brake input when the total is nonzero. Opposing axle "
        "forces can take the ratio outside 0–1. This is the force measured at the "
        "tyres, not the brake balance setting."
    ),
    "ffb_load_ratio": (
        "Absolute steering torque divided by a fixed reference if supplied, then the "
        "car’s steer_torque_ref_nm, otherwise the 99.5th percentile of the measured "
        "magnitudes, usually over one lap. Compare levels between laps only with a "
        "common reference. A value above 1 alone does not prove FFB clipping."
    ),
    "steer_rate_rads": (
        "Rate of change of the requested road-wheel angle in rad/s. Positive means "
        "steering towards the left, negative towards the right. Check abrupt changes "
        "against yaw rate and the line through the corner."
    ),
    "throttle_rate_per_s": (
        "Rate of change of throttle input per second. Positive while pressing, negative "
        "while lifting. A rate of 1/s sustained for one second covers full pedal "
        "travel. Compare peaks with driven-wheel slip."
    ),
    "brake_rate_per_s": (
        "Rate of change of brake input per second. Positive while pressing, negative "
        "while releasing. Compare the release with steering angle and front wheel loads "
        "to see how braking overlaps turn-in."
    ),
    "overlap_brake_throttle": (
        "Active while both throttle and brake exceed 5 %. Check the duration and "
        "location of each overlap. A brief throttle blip during a downshift differs "
        "from sustained overlap through a corner."
    ),
    "steer_reversal_rate_hz": (
        "Steering reversals per second, measured over one second by default. The "
        "requested road-wheel angle must change by at least 0.5° before the turning "
        "point and at least 0.5° back afterwards. It can stay on the same side of "
        "centre. Compare corrections in the same corner across laps."
    ),
    "g_total_g": (
        "Combined horizontal acceleration in g, √(a_long² + a_lat²) / g. It shows the "
        "magnitude of braking, acceleration and cornering combined. Compare similar "
        "speeds and lines. To estimate how much grip each tyre is using, check its "
        "forces and load."
    ),
    "susp_compression_front_avg_m": (
        "Mean compression of the two front suspension units in metres. Compare it "
        "before and during braking. More compression can reduce ground clearance, but "
        "this value alone cannot show whether the floor touches the road."
    ),
    "susp_compression_rear_avg_m": (
        "Mean compression of the two rear suspension units in metres. Compare the "
        "change as you accelerate out of the corner with the front axle and the rear "
        "wheel loads. Absolute ground clearance also depends on the car’s geometry."
    ),
    "rake_compression_m": (
        "Mean front compression minus mean rear compression in metres. Positive means "
        "the front suspension is more compressed. Compare changes from a steady "
        "baseline to see how the car pitches. The static offset can differ between "
        "axles."
    ),
    "slip_angle_balance_rad": (
        "Mean |tan(α)| at the front minus the same mean at the rear. For small slip "
        "angles tan(α) ≈ α in radians. A positive value means greater slip angle at the "
        "front, a negative value at the rear. Check wheel loads and yaw before judging "
        "balance."
    ),
    "brake_power_w": (
        "Above 5 % brake input, power in watts is max(0, −ΣF_long) × v. F_long is each "
        "tyre’s longitudinal force. Studio uses ground speed or, if missing, the "
        "speedometer. Otherwise power is zero. Integrate over time to compare braking "
        "energy in joules. This does not measure disc temperature."
    ),
    "throttle_reversal_rate_hz": (
        "Throttle reversals per second, measured over one second by default. The pedal "
        "must move by at least 2 % of its travel in one direction and then at least 2 "
        "% back. A pause alone does not count. Compare repeated lifts with "
        "driven-wheel slip."
    ),
    "coasting": (
        "Both pedals are below 5 % and speed exceeds 3 m/s. Studio uses ground speed "
        "or, if missing, the speedometer. Compare how long you wait between releasing "
        "the brake and picking up the throttle. The car can still slow through engine "
        "braking and drag."
    ),
    "trail_brake_intensity": (
        "Brake input multiplied by the absolute requested road-wheel angle. A nonzero "
        "value marks simultaneous braking and steering in either direction. Compare the "
        "timing with front tyre loads and slip to see how the car responds."
    ),
    "chassis_roll_per_lat_g_rad_per_g": (
        "Roll estimated from left and right suspension travel relative to a "
        "low-acceleration baseline, in rad/g. Positive when the body rolls towards the "
        "outside of either turn. Shown only when lateral acceleration exceeds 2 m/s² in "
        "magnitude. Compare steady sections clear of kerbs."
    ),
    "chassis_pitch_per_long_g_rad_per_g": (
        "Pitch estimated from front and rear suspension travel relative to a "
        "low-acceleration baseline, in rad/g. Positive for nose dive under braking or "
        "rear squat under acceleration. Shown only when longitudinal acceleration "
        "exceeds 2 m/s² in magnitude."
    ),
    "accel_x_road_mps2": (
        "Studio adds g × sin(slope angle) to accel_long_mps2 to compensate for the road "
        "gradient. Use it to compare acceleration uphill and downhill. Air and rolling "
        "resistance still affect the result."
    ),
    "velocity_heading_rad": (
        "Direction of travel in radians, atan2(vel_y, vel_x), measured anticlockwise "
        "from world +X. The car’s heading uses +Y. Available only above 1 m/s "
        "horizontal speed. Compare with track_heading_rad using yaw_misalign_rad."
    ),
    "yaw_misalign_rad": (
        "Direction of travel minus track direction in radians, wrapped to ±π. Positive "
        "means moving towards the left relative to the reference line, negative towards "
        "the right. Zero means moving parallel to the line in the same direction, "
        "regardless of lateral offset. See beta_deg for body sideslip."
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
        "Distance in metres along the track reference line from the finish node. Studio "
        "projects the car’s position onto this line. Distance wraps at the finish node. "
        "Use one distance source for both laps because this projection can differ from "
        "indexed_distance_m."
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
        "Signed curvature κ of the reference line in 1/m. Positive in left turns, "
        "negative in right turns and near zero on straights. The radius is 1/|κ|."
    ),
    "track_radius_m": (
        "Radius of the track reference line in metres, 1/|κ|, capped at 1,000 km. A "
        "smaller radius means a tighter bend. The radius of your own line can differ, "
        "so this channel alone cannot predict your corner speed."
    ),
    "track_slope_pct": (
        "Track gradient (%) at the car's position: rise over "
        "horizontal distance along the track line. Positive = uphill. "
        "Used together with accel_long_mps2 to remove slope effects."
    ),
    "track_width_m": (
        "Width of the driving corridor in metres, interpolated between track nodes. The "
        "corridor can differ from the visible asphalt or the track limits enforced by "
        "LFS."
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
        "Traction-control lamp on the dashboard. LFS lights it while TC is "
        "cutting power and also keeps it lit when TC is switched off, so a lamp "
        "that never goes out means ‘TC off’. Short flashes mark interventions. "
        "If they recur on exit, check the slip of the driven wheels as you apply "
        "the throttle and try a more gradual application. Always 0 on cars "
        "without the lamp."
    ),
    "dl_abs_active": (
        "ABS lamp on the dashboard. LFS lights it while ABS is releasing brake "
        "pressure and also keeps it lit when ABS is switched off, so a lamp that "
        "never goes out means ‘ABS off’. Short flashes mark interventions. "
        "Compare brake input and wheel slip to see whether they occur in a "
        "straight line or as you turn in. Always 0 on cars without the lamp."
    ),
    "dl_pit_limiter": "Pit-lane speed limiter engaged.",
    "dl_handbrake": "Handbrake engaged warning.",
    "dl_shift_light": (
        "Shift light reported by LFS. Compare its timing with RPM, the gear change and "
        "acceleration after the shift. The lamp alone cannot establish the quickest "
        "shift point."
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
    "dl_oil_warn": (
        "Oil pressure warning lamp from OutGauge ShowLights. This bit reports whether "
        "the light is on. LFS provides no usable oil pressure or oil temperature "
        "reading in these channels."
    ),
    "dl_battery_warn": "Battery / alternator warning.",
    "dl_fullbeam": "High beam on.",
    "dl_signal_l": "Left turn indicator.",
    "dl_signal_r": "Right turn indicator.",
}
_INTERP_BY_SUFFIX: tuple[tuple[str, str], ...] = (
    (
        "_susp_deflect_m",
        (
            "Suspension compression at this wheel in metres relative to the unloaded "
            "position. Compare all four traces to see how braking, cornering and kerbs "
            "affect the suspension. A spike on one side alone can point to a bump or kerb."
        ),
    ),
    (
        "_vertical_load_n",
        (
            "Load normal to the road in newtons. A value near zero means the tyre carries "
            "little load. Check the wheel’s touching flag for ground contact. Compare left "
            "and right at each axle to see how the load shifts."
        ),
    ),
    (
        "_slip_ratio",
        (
            "Longitudinal slip ratio. Zero means pure rolling. Positive means the wheel "
            "turns faster than needed for rolling, negative means slower. Compare "
            "longitudinal force at similar wheel loads to see where additional slip stops "
            "producing more force."
        ),
    ),
    (
        "_tan_slip_angle",
        (
            "Tangent of the angle between the wheel’s pointing direction and its direction "
            "of travel. Use atan to recover the angle in radians. Compare lateral force at "
            "similar wheel loads. The slip angle at peak force can vary with tyre and "
            "conditions."
        ),
    ),
    (
        "_x_force_n",
        (
            "Wheel force along the car’s X axis in newtons, positive to the right. When the "
            "wheel is steered this mixes lateral and longitudinal tyre force. Use the "
            "tyre_lat_force and tyre_long_force channels for forces relative to the wheel."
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
            "Lateral force across the tyre in newtons, positive towards its right. Studio "
            "rotates the car-frame force by this wheel’s steer angle. Compare the force "
            "with slip angle at similar loads and braking levels before treating a plateau "
            "as a grip limit."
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
            "Wheel angular velocity in rad/s. Multiplying by the effective rolling radius "
            "gives an approximate tread speed. For longitudinal slip use this wheel’s slip "
            "ratio, since the four wheels can travel at different speeds in a turn."
        ),
    ),
    (
        "_lean_rel_road_rad",
        (
            "Wheel camber relative to the road in radians. Compare it with tyre load and "
            "lateral force in the same part of a corner. The angle changes as the "
            "suspension moves."
        ),
    ),
    (
        "_air_temp_c",
        (
            "Temperature of the air inside the tyre in °C. Compare the same wheel at the "
            "same track position over several laps. Check slip and load alongside a rise. "
            "OutSim and OutGauge provide no separate tread or carcass temperatures."
        ),
    ),
    (
        "_slip_fraction",
        (
            "Share of the tyre’s contact patch that is sliding, from 0 to 1. Near 1 almost "
            "all of the patch slides. Check slip ratio and slip angle to tell whether "
            "sliding is longitudinal, lateral or both."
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
            "Individual road-wheel angle in radians, positive to the left. Toe and steering "
            "geometry can make the angles differ between wheels. Compare both front wheels "
            "with input_steer at the same instant."
        ),
    ),
    (
        "_lockup",
        (
            "Studio flags a lock-up from 25 km/h when a loaded tyre in contact with the "
            "road has at least 95 % of its contact patch sliding and enough negative "
            "longitudinal slip, possibly combined with lateral slip. The wheel may still be "
            "turning."
        ),
    ),
    (
        "_wheelspin",
        (
            "Studio flags wheelspin when a loaded tyre in contact with the road has at "
            "least 95 % of its contact patch sliding and enough positive longitudinal slip. "
            "It can spin and slide sideways at the same time. Check throttle and wheel "
            "load."
        ),
    ),
    (
        "_sliding",
        (
            "Studio flags a lateral slide from 3 m/s when a loaded tyre in contact with the "
            "road has at least 95 % of its contact patch sliding and enough lateral slip, "
            "possibly combined with longitudinal slip. Compare the front and rear wheels at "
            "the same instant."
        ),
    ),
    (
        "_susp_speed_mps",
        (
            "Rate of change of suspension compression in m/s, positive in compression and "
            "negative in rebound. High and low speed in the damper histogram refer to "
            "suspension movement. Check where peaks occur on the track before attributing "
            "them to kerbs or body motion."
        ),
    ),
)
_INTERP_BY_PATTERN: tuple[tuple[str, str], ...] = (
    (
        "friction_use_",
        (
            "Estimated use of the tyre’s friction ellipse, √((F_long / (μ_long × Fz))² + "
            "(F_lat / (μ_lat × Fz))²). Fz is the measured load including downforce. The car "
            "profile supplies the tyre coefficients. A value of 1 is the model’s limit. "
            "Above 1, check slip, load changes and the assumed coefficients. Blank without "
            "ground contact, below 50 N or below 10 % of the wheel’s static load."
        ),
    ),
    (
        "tyre_work_w_",
        (
            "Estimated slip power at this tyre in watts, v × (|F_long × slip_ratio| + "
            "|F_lat × tan(α)|). Studio uses ground speed or, if missing, the speedometer. "
            "Integrate each wheel separately over time for an energy estimate in joules. "
            "This channel cannot measure wear or predict pressure."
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
        "Pedals, handbrake, requested steering angle and steering torque. Compare the "
        "timing of inputs with the car’s response at the same point on different laps."
    ),
    "Chassis": (
        "OutSim acceleration, velocity, angular velocity and orientation. The map axes "
        "point east (X), north (Y) and up (Z). Studio uses the heading to express "
        "horizontal components along and across the car."
    ),
    "Suspension": (
        "Suspension travel, vertical load, damper velocity and steering angle for each wheel."
    ),
    "Tyre": (
        "Slip ratio, tangent of slip angle, forces, air temperature and ground contact "
        "for each tyre."
    ),
    "Aids": (
        "Dashboard lamps reported by OutGauge. DashLights lists the lamps fitted to the "
        "car. ShowLights gives their current state. A steady TC or ABS light can mean "
        "the aid is disabled."
    ),
    "Derived": (
        "Quantities computed by Studio from the raw OutSim/OutGauge "
        "channels — understeer index, weight transfers, friction "
        "utilisation, etc."
    ),
    "Lap": ("Time and lap-relative distances used as x-axis and to align traces between laps."),
    "Track": (
        "Track geometry at the car’s projected position, including curvature, radius, "
        "slope, corridor width and the car’s lateral offset from the reference line."
    ),
    "Context": (
        "Session information recorded with each sample, including the car, track, "
        "weather and wind settings, plus the latest InSim lap and split data for the "
        "car in view. Use these fields to group captures and identify session changes."
    ),
}


_EN_HELP = ChannelHelp(
    _INTERP_BY_COLUMN, _INTERP_BY_SUFFIX, _INTERP_BY_PATTERN, _INTERP_BY_GROUP, ""
)
_EN_FOCUS = ChannelHelp(
    _FOCUS_BY_COLUMN_EN,
    _FOCUS_BY_SUFFIX_EN,
    _FOCUS_BY_PATTERN_EN,
    _FOCUS_BY_GROUP_EN,
    (
        "Compare this channel in the same sector across laps to identify recurring differences.",
        "Check your steering and pedal inputs where the trace diverges from the reference lap.",
    ),
)

_ES = ChannelCatalogue(
    groups=_GROUP_ES_FALLBACK,
    labels=_LABEL_ES_FALLBACK,
    descriptions=_DESCRIPTION_ES_FALLBACK,
    headings={
        "Engineer focus": "Foco ingeniero",
        "Driver focus": "Foco piloto",
        "How to read it": "Cómo leerlo",
    },
    explanations=ChannelHelp(
        _INTERP_BY_COLUMN_ES, _INTERP_BY_SUFFIX_ES, _INTERP_BY_PATTERN_ES, _INTERP_BY_GROUP_ES, ""
    ),
    focus=ChannelHelp(
        _FOCUS_BY_COLUMN_ES,
        _FOCUS_BY_SUFFIX_ES,
        _FOCUS_BY_PATTERN_ES,
        _FOCUS_BY_GROUP_ES,
        (
            "Compara este canal en el mismo sector de varias vueltas para identificar "
            "diferencias que se repiten.",
            "Revisa qué hiciste con el volante y los pedales donde la traza se separa de la "
            "vuelta de referencia.",
        ),
    ),
)


def channel_catalogue(language: str | None) -> ChannelCatalogue | None:
    """Return a channel translation catalogue, or None for the English defaults."""
    code = (language or "").lower()
    if code == LANG_SPANISH:
        return _ES
    if code == LANG_FRENCH:
        from .i18n_fr import FR

        return FR
    if code == LANG_GERMAN:
        from .i18n_de import DE

        return DE
    if code == LANG_ITALIAN:
        from .i18n_it import IT

        return IT
    if code == LANG_PORTUGUESE:
        from .i18n_pt import PT

        return PT
    if code == LANG_RUSSIAN:
        from .i18n_ru import RU

        return RU
    if code == LANG_CHINESE:
        from .i18n_zh import ZH

        return ZH
    if code == LANG_TURKISH:
        from .i18n_tr import TR

        return TR
    return None


def _interpretation_for(column: str, group: str) -> str:
    """English channel help supplied by the registry."""
    return _EN_HELP.lookup(column, group)


def _interpretation_for_lang(column: str, group: str, *, language: str) -> str:
    catalogue = channel_catalogue(language)
    if catalogue and (result := catalogue.explanations.lookup(column, group)):
        return result
    return _interpretation_for(column, group)


def _focus_notes_for(column: str, group: str, *, language: str) -> tuple[str, str]:
    catalogue = channel_catalogue(language)
    notes = catalogue.focus if catalogue else _EN_FOCUS
    return notes.lookup(column, group)
