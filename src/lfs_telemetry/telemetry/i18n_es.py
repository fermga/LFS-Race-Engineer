"""Spanish i18n tables for channel labels, descriptions and interpretations.

Extracted from :mod:`lfs_telemetry.telemetry.channels` to keep that
module focused on the channel registry and rendering logic.
"""

from __future__ import annotations

__all__ = [
    "_DESCRIPTION_ES_FALLBACK",
    "_FOCUS_BY_COLUMN_ES",
    "_GROUP_ES_FALLBACK",
    "_INTERP_BY_COLUMN_ES",
    "_INTERP_BY_GROUP_ES",
    "_INTERP_BY_PATTERN_ES",
    "_INTERP_BY_SUFFIX_ES",
    "_LABEL_ES_FALLBACK",
]


_GROUP_ES_FALLBACK: dict[str, str] = {
    "Driver": "Piloto",
    "Vehicle": "Vehículo",
    "Engine": "Motor",
    "Chassis": "Chasis",
    "Suspension": "Suspensión",
    "Tyre": "Neumáticos",
    "Derived": "Derivados",
    "Track": "Circuito",
    "Aids": "Ayudas",
    "Context": "Contexto",
    "Lap": "Vuelta",
    "Other": "Otros",
}
_LABEL_ES_FALLBACK: dict[str, str] = {
    # --- Lap ---
    "Time": "Tiempo",
    "Lap distance (driven)": "Distancia de vuelta (recorrida)",
    "Track position": "Posición en pista",
    # --- Vehicle / Engine ---
    "Speed": "Velocidad",
    "Ground speed": "Velocidad sobre el suelo",
    "RPM": "RPM",
    "Gear": "Marcha",
    "Gear (raw)": "Marcha (bruta)",
    "Gear label": "Marcha (texto)",
    "Fuel": "Combustible",
    "Turbo": "Turbo",
    "Engine temp": "Temp. motor",
    "Oil temp": "Temp. aceite",
    "Oil pressure": "Presión de aceite",
    "Engine speed (OutSim)": "Régimen motor (OutSim)",
    "Max torque at revs": "Par máx. al régimen",
    # --- Driver inputs ---
    "Throttle": "Acelerador",
    "Brake": "Freno",
    "Clutch": "Embrague",
    "Throttle (OutSim)": "Acelerador (OutSim)",
    "Brake (OutSim)": "Freno (OutSim)",
    "Clutch (OutSim)": "Embrague (OutSim)",
    "Steer (raw)": "Dirección (bruta)",
    "Handbrake": "Freno de mano",
    "Steer Torque": "Par de dirección",
    # --- Chassis ---
    "Ang. vel. X (world)": "Vel. angular X (mundo)",
    "Ang. vel. Y (world)": "Vel. angular Y (mundo)",
    "Roll rate": "Vel. de balanceo",
    "Pitch rate": "Vel. de cabeceo",
    "Yaw rate": "Vel. de guiñada",
    "Heading": "Rumbo",
    "Pitch": "Cabeceo",
    "Roll": "Balanceo",
    "Accel. X (world)": "Acel. X (mundo)",
    "Accel. Y (world)": "Acel. Y (mundo)",
    "Long. accel": "Acel. long.",
    "Lat. accel": "Acel. lat.",
    "Vert. accel": "Acel. vertical",
    "Vel. X (world)": "Vel. X (mundo)",
    "Vel. Y (world)": "Vel. Y (mundo)",
    "Vel. Z": "Vel. Z",
    "Long. velocity": "Velocidad long.",
    "Lat. velocity": "Velocidad lat.",
    "Pos. X": "Pos. X",
    "Pos. Y": "Pos. Y",
    "Pos. Z": "Pos. Z",
    # --- Derived ---
    "Yaw rate (th)": "Vel. de guiñada (teór.)",
    "Understeer idx": "Índice de subviraje",
    "Sideslip β": "Deriva β",
    "Sideslip β (rad)": "Deriva β (rad)",
    "Long. transfer": "Transferencia long.",
    "Lat. transfer": "Transferencia lat.",
    "Long. transfer (th)": "Transferencia long. (teór.)",
    "Lat. transfer (th)": "Transferencia lat. (teór.)",
    "Total load": "Carga total",
    "Front load frac": "Carga delantera (frac.)",
    "Left load frac": "Carga izquierda (frac.)",
    "Diag FL/RR frac": "Diagonal FL/RR (frac.)",
    "Brake bias front": "Reparto de frenada delante",
    "FFB load": "Carga FFB",
    "Steer rate": "Velocidad de dirección",
    "Steer reversals": "Inversiones de dirección",
    "Throttle rate": "Velocidad del acelerador",
    "Brake rate": "Velocidad del freno",
    "Brake/throttle overlap": "Solape freno/acelerador",
    "g-force total": "Fuerza g total",
    "Front compression": "Compresión delantera",
    "Rear compression": "Compresión trasera",
    "Rake (Δ compression)": "Rake (Δ compresión)",
    "Slip balance (F−R)": "Balance de deriva (D−T)",
    "Brake power": "Potencia de frenada",
    "Throttle reversals": "Inversiones del acelerador",
    "Coasting": "Marcha por inercia",
    "Trail-brake intensity": "Intensidad de trail-braking",
    "Roll compliance": "Flexibilidad al balanceo",
    "Pitch compliance": "Flexibilidad al cabeceo",
    "Long. accel (road)": "Acel. long. (pista)",
    "Course": "Rumbo de marcha",
    "Course vs track": "Rumbo frente a la pista",
    # --- Track ---
    "Track node": "Nodo de pista",
    "Track s": "Distancia de pista",
    "Track elevation": "Elevación de pista",
    "Track heading": "Rumbo de pista",
    "Track curvature": "Curvatura de pista",
    "Track radius": "Radio de pista",
    "Track slope": "Pendiente de pista",
    "Track width": "Ancho de pista",
    "Lateral offset": "Desplazamiento lateral",
    "Segment id": "ID de segmento",
    "Segment kind": "Tipo de segmento",
    # --- Aids ---
    "Dash lights (fitted)": "Testigos (instalados)",
    "Dash lights (lit)": "Testigos (encendidos)",
    "TC lamp": "Testigo TC",
    "ABS lamp": "Testigo ABS",
    "Handbrake on": "Freno de mano puesto",
    "Pit limiter": "Limitador de boxes",
    "Oil warning": "Aviso de aceite",
    "Battery warn": "Aviso de batería",
    "Indicator L": "Intermitente I",
    "Indicator R": "Intermitente D",
    "Full beam": "Luces largas",
    "Shift light": "Luz de cambio",
    # --- Context ---
    "Car": "Coche",
    "OutGauge flags": "Indicadores de OutGauge",
    "OutGauge PLID": "PLID de OutGauge",
    "Track": "Circuito",
    "Weather": "Clima",
    "Wind": "Viento",
    "Viewed PLID": "PLID observado",
    "Viewed car": "Coche observado",
    "Session type": "Tipo de sesión",
    "Race laps (code)": "Vueltas de carrera (código)",
    "Qualifying length": "Duración de la clasificación",
    "LFS version": "Versión de LFS",
    "Laps completed": "Vueltas completadas",
    "Last lap time": "Última vuelta",
    "Last split 1": "Último parcial 1",
    "Last split 2": "Último parcial 2",
    "Last split 3": "Último parcial 3",
    "Last HLVC code": "Último HLVC (código)",
    "Last HLVC": "Último HLVC",
    "Last HLVC speed": "Velocidad en el último HLVC",
    "Handicap mass": "Lastre",
    "Intake restriction": "Restricción de admisión",
    "Tyre compounds": "Compuestos",
    "Object hits": "Golpes a objetos",
    "Pit stops": "Paradas en boxes",
    "Session number": "Número de sesión",
    # --- Suspension / Tyre (per wheel base labels) ---
    "Susp. travel": "Recorrido susp.",
    "Vert. load": "Carga vertical",
    "Slip ratio": "Desliz. long.",
    "tan(α)": "tan(α)",
    "Force X (car)": "Fuerza X (coche)",
    "Force Y (car)": "Fuerza Y (coche)",
    "Tyre long. force": "Fuerza long. neumático",
    "Tyre lat. force": "Fuerza lat. neumático",
    "Wheel ω": "ω rueda",
    "Camber rel.": "Caída rel.",
    "Tyre air temp": "Temp. aire neum.",
    "Slip frac": "Frac. deslizante",
    "Touching": "En contacto",
    "Wheel steer": "Dirección rueda",
    "Friction use": "Uso de fricción",
    "Tyre work": "Trabajo del neum.",
    "Susp. speed": "Velocidad susp.",
    "Lockup": "Bloqueo",
    "Wheelspin": "Patinaje",
    "Sliding": "Deslizamiento",
}
_DESCRIPTION_ES_FALLBACK: dict[str, str] = {
    # --- Lap ---
    "LFS clock of the sample": "Reloj de LFS de la muestra",
    "Distance the car has travelled since the start/finish line": (
        "Distancia recorrida por el coche desde la línea de meta"
    ),
    "Position on the track ruler; wraps to 0 once per lap": (
        "Posición en la regla del circuito; vuelve a 0 una vez por vuelta"
    ),
    # --- Vehicle / Engine ---
    "Speedometer (from wheel rotation): drops under lock-up, overshoots under wheelspin": (
        "Velocímetro (según el giro de las ruedas): cae al bloquear, se dispara al patinar"
    ),
    "Speed over the ground: magnitude of the OutSim velocity vector": (
        "Velocidad sobre el suelo: módulo del vector velocidad de OutSim"
    ),
    "Engine speed": "Régimen del motor",
    "Canonical LFS gear (-1=R, 0=N, 1..N=forward)": (
        "Marcha canónica de LFS (-1=R, 0=N, 1..N=hacia delante)"
    ),
    "OutGauge gear byte: 0=R, 1=N, 2=1st (see gear_lfs)": (
        "Byte de marcha de OutGauge: 0=R, 1=N, 2=1ª (ver gear_lfs)"
    ),
    "Gear as text: R, N, 1, 2, ...": "Marcha como texto: R, N, 1, 2, ...",
    "Fuel level (0..1)": "Nivel de combustible (0..1)",
    "Turbo boost": "Presión de soplado del turbo",
    "Always 0 in LFS. No usable OutGauge reading": "Siempre 0 en LFS. OutGauge no ofrece una medición útil",
    "Engine angular velocity (rpm × 2π/60)": "Velocidad angular del motor (rpm × 2π/60)",
    "Engine torque available at full throttle at the current revs": (
        "Par motor disponible a fondo al régimen actual"
    ),
    # --- Driver inputs ---
    "Throttle pedal (0..1)": "Pedal de acelerador (0..1)",
    "Brake pedal (0..1)": "Pedal de freno (0..1)",
    "Clutch pedal (0..1)": "Pedal de embrague (0..1)",
    "Throttle input from OutSim (0..1)": "Acelerador según OutSim (0..1)",
    "Brake input from OutSim (0..1)": "Freno según OutSim (0..1)",
    "Clutch input from OutSim (0..1)": "Embrague según OutSim (0..1)",
    "Steering input as road-wheel angle (+ = left); not the steering-wheel angle": (
        "Dirección como ángulo de las ruedas (+ = izquierda); no es el ángulo del volante"
    ),
    "Handbrake input (0..1)": "Freno de mano (0..1)",
    "Steering torque on the front wheels (LFS force feedback is proportional to it)": (
        "Par de dirección en las ruedas delanteras (el force feedback de LFS es proporcional)"
    ),
    # --- Chassis ---
    "World X (east) component of the angular velocity; not a roll or pitch rate": (
        "Componente X del mundo (este) de la velocidad angular; no es balanceo ni cabeceo"
    ),
    "World Y (north) component of the angular velocity; not a roll or pitch rate": (
        "Componente Y del mundo (norte) de la velocidad angular; no es balanceo ni cabeceo"
    ),
    "+ = anticlockwise from above (turning left)": (
        "+ = antihorario visto desde arriba (girando a la izquierda)"
    ),
    "Car frame: rotation about the car's nose (+ = right side going down)": (
        "Ejes del coche: giro en torno al eje longitudinal (+ = baja el lado derecho)"
    ),
    "Car frame: rotation about the car's lateral axis (+ = nose going up)": (
        "Ejes del coche: giro en torno al eje transversal (+ = sube el morro)"
    ),
    "Anticlockwise from above; 0 = nose along world +Y": (
        "Antihorario visto desde arriba; 0 = morro hacia +Y del mundo"
    ),
    "+ = nose up; includes the road gradient": (
        "+ = morro arriba; incluye la pendiente de la pista"
    ),
    "+ = right side down; includes the road banking": (
        "+ = lado derecho abajo; incluye el peralte de la pista"
    ),
    "World X (east) component; not the car's longitudinal axis": (
        "Componente X del mundo (este); no es el eje longitudinal del coche"
    ),
    "World Y (north) component; not the car's lateral axis": (
        "Componente Y del mundo (norte); no es el eje lateral del coche"
    ),
    "World Z, + = up (gravity not included)": "Z del mundo, + = arriba (sin la gravedad)",
    "Longitudinal acceleration, positive towards the front of the car": "Aceleración longitudinal, positiva hacia el morro",
    "Car frame: +right": "Ejes del coche: +derecha",
    "World X (east) velocity": "Velocidad en X del mundo (este)",
    "World Y (north) velocity": "Velocidad en Y del mundo (norte)",
    "World Z (up) velocity": "Velocidad en Z del mundo (arriba)",
    "Car frame: +forward": "Ejes del coche: +adelante",
    "Car frame: +right (sideways motion)": "Ejes del coche: +derecha (movimiento lateral)",
    "World X (east) position": "Posición en X del mundo (este)",
    "World Y (north) position": "Posición en Y del mundo (norte)",
    "World Z (up) position": "Posición en Z del mundo (arriba)",
    # --- Derived ---
    "Body yaw rate (z)": "Velocidad de guiñada de la carrocería (z)",
    "Neutral-steer yaw rate from steered angle": (
        "Velocidad de guiñada de un coche neutro según el ángulo de dirección"
    ),
    "Missing share of the neutral-steer yaw rate: + understeer, − oversteer": (
        "Parte que falta de la guiñada de un coche neutro: + subviraje, − sobreviraje"
    ),
    "atan2(v_lat, v_long); + = moving towards the car's right; NaN below 2 m/s": (
        "atan2(v_lat, v_long); + = el coche se desplaza hacia su derecha; NaN por debajo de 2 m/s"
    ),
    "Load moved front → rear, from the wheel loads (+accel, −brake)": (
        "Carga que pasa de delante a atrás, según las cargas por rueda (+acel., −frenada)"
    ),
    "Load moved right → left, from the wheel loads (+ in right-handers)": (
        "Carga que pasa de derecha a izquierda, según las cargas por rueda (+ a derechas)"
    ),
    "Load moved front → rear, rigid-body estimate m·a_long·h/L": (
        "Carga que pasa de delante a atrás, estimación de sólido rígido m·a_long·h/L"
    ),
    "Load moved right → left, rigid-body estimate m·a_lat·h/track": (
        "Carga que pasa de derecha a izquierda, estimación de sólido rígido m·a_lat·h/vía"
    ),
    "Sum of vertical loads": "Suma de las cargas verticales",
    "Front axle share of the total load": "Parte de la carga total en el eje delantero",
    "Left side share of the total load": "Parte de la carga total en el lado izquierdo",
    "FL + RR share of the total load (cross weight)": (
        "Parte de la carga total en FL + RR (peso cruzado)"
    ),
    "Front share of net longitudinal tyre force with brake input above 5 %": (
        "Fracción de la fuerza longitudinal neta de los neumáticos que corresponde al "
        "eje delantero con más de un 5 % de freno"
    ),
    "Absolute steering torque divided by the reference torque": (
        "Valor absoluto del par de dirección dividido por el par de referencia"
    ),
    "d(input_steer)/dt": "d(input_steer)/dt",
    "Steering direction changes of at least 0.5° (road wheels) per second": (
        "Cambios de sentido de la dirección de al menos 0,5° (en rueda) por segundo"
    ),
    "d(throttle)/dt": "d(throttle)/dt",
    "d(brake)/dt": "d(brake)/dt",
    "throttle>0.05 ∧ brake>0.05 at the same time": "throttle>0,05 ∧ brake>0,05 a la vez",
    "sqrt(a_long²+a_lat²)/g; friction-circle headline magnitude": (
        "sqrt(a_long²+a_lat²)/g; magnitud titular del círculo de fricción"
    ),
    "Mean front-axle suspension compression": "Compresión media de la suspensión delantera",
    "Mean rear-axle suspension compression": "Compresión media de la suspensión trasera",
    "Mean front suspension compression minus mean rear compression": (
        "Compresión media de la suspensión delantera menos la trasera"
    ),
    "Mean |tan(α)| at the front minus the rear. Small-angle approximation": (
        "Media de |tan(α)| delante menos la media detrás. Aproximación para ángulos pequeños"
    ),
    "Estimated braking power from net longitudinal tyre force and speed": (
        "Potencia de frenado estimada con la fuerza longitudinal neta de los neumáticos "
        "y la velocidad"
    ),
    "Throttle direction changes of at least 2 % of travel per second": (
        "Cambios de sentido del acelerador de al menos un 2 % de recorrido por segundo"
    ),
    "throttle<0.05 ∧ brake<0.05 ∧ ground speed>3 m/s": (
        "throttle<0,05 ∧ brake<0,05 ∧ velocidad sobre el suelo>3 m/s"
    ),
    "brake × |input_steer| combines brake and steering inputs": (
        "brake × |input_steer| combina el pedal de freno y el ángulo de giro"
    ),
    "Suspension roll per g of lateral acceleration (+ = rolls away from the corner)": (
        "Balanceo de suspensión por g de aceleración lateral (+ = hacia el exterior de la curva)"
    ),
    "Suspension pitch per g of longitudinal acceleration (+ = dive / squat)": (
        "Cabeceo de suspensión por g de aceleración longitudinal (+ = se hunde el morro al frenar, la zaga al acelerar)"
    ),
    "Longitudinal acceleration corrected for the slope of the track": (
        "Aceleración longitudinal corregida por la pendiente de la pista"
    ),
    "Direction of travel, atan2(vel_y, vel_x): anticlockwise from world +X": (
        "Dirección de marcha, atan2(vel_y, vel_x): antihorario desde +X del mundo"
    ),
    "Direction of travel minus track direction (+ = heading to the track's left)": (
        "Dirección de marcha menos dirección de la pista (+ = hacia la izquierda de la pista)"
    ),
    # --- Track ---
    "Nearest row of the track table (0 = finish node)": (
        "Fila más cercana de la tabla de pista (0 = nodo de meta)"
    ),
    "Distance along the track line from the finish node": (
        "Distancia a lo largo de la línea de pista desde el nodo de meta"
    ),
    "Height of the track line, interpolated": "Altura de la línea de pista, interpolada",
    "Direction of the track line, interpolated": "Dirección de la línea de pista, interpolada",
    "+left, -right": "+izquierda, -derecha",
    "1/|curvature|, capped at 1e6 m": "1/|curvatura|, limitado a 1e6 m",
    "100 · rise / horizontal run": "100 · desnivel / distancia horizontal",
    "Width of the drive corridor, interpolated": "Ancho del corredor de conducción, interpolado",
    "Signed distance to the track line, + = right": (
        "Distancia con signo a la línea de pista, + = derecha"
    ),
    "Geometry segment index": "Índice del segmento de geometría",
    "straight, left or right": "recta, izquierda o derecha (straight / left / right)",
    # --- Aids ---
    "OutGauge DashLights: lamps this dashboard has (DL_x bit mask)": (
        "DashLights de OutGauge: testigos que tiene este salpicadero (máscara de bits DL_x)"
    ),
    "OutGauge ShowLights: lamps currently on (DL_x bit mask)": (
        "ShowLights de OutGauge: testigos encendidos ahora (máscara de bits DL_x)"
    ),
    "Lit while traction control intervenes, and all the time when it is switched off": (
        "Encendido mientras actúa el control de tracción, y siempre cuando está desconectado"
    ),
    "Lit while ABS intervenes, and all the time when it is switched off": (
        "Encendido mientras actúa el ABS, y siempre cuando está desconectado"
    ),
    "Handbrake lamp lit": "Testigo del freno de mano encendido",
    "Pit speed limiter lamp lit": "Testigo del limitador de boxes encendido",
    "Oil pressure warning lamp lit": "Testigo de presión de aceite encendido",
    "Battery warning lamp lit": "Testigo de batería encendido",
    "Left turn signal lit": "Intermitente izquierdo encendido",
    "Right turn signal lit": "Intermitente derecho encendido",
    "Full beam lamp lit": "Testigo de luces largas encendido",
    "Shift light lit": "Luz de cambio encendida",
    # --- Context ---
    "Car code from OutGauge (e.g. XFG, or a mod's id)": (
        "Código del coche según OutGauge (p. ej. XFG, o el id de un mod)"
    ),
    "OG_x bits: keys held, display units": "Bits OG_x: teclas pulsadas, unidades del cuadro",
    "Player id of the car OutGauge reports": "Id de jugador del coche que reporta OutGauge",
    "Track code from InSim (e.g. BL1)": "Código del circuito según InSim (p. ej. BL1)",
    "InSim weather index of the track (0, 1, 2...)": (
        "Índice de clima del circuito según InSim (0, 1, 2...)"
    ),
    "InSim wind setting: 0 = off, 1 = weak, 2 = strong": (
        "Ajuste de viento de InSim: 0 = sin viento, 1 = flojo, 2 = fuerte"
    ),
    "InSim player id of the viewed car": "Id de jugador (InSim) del coche observado",
    "Car of the viewed player": "Coche del jugador observado",
    "InSim RaceInProg: 0 = no race, 1 = race, 2 = qualifying": (
        "RaceInProg de InSim: 0 = sin carrera, 1 = carrera, 2 = clasificación"
    ),
    (
        "InSim RaceLaps codes. 0 = practice, 1–99 = lap count, 100–190 = 100–1000 laps "
        "in steps of 10, 191–238 = 1–48 hours, 255 = timing off"
    ): (
        "Códigos RaceLaps de InSim. 0 = práctica, 1–99 = vueltas, 100–190 = "
        "100–1000 vueltas de 10 en 10, 191–238 = 1–48 horas, 255 = sin cronometraje"
    ),
    "InSim QualMins (0 in a race)": "QualMins de InSim (0 en carrera)",
    "LFS version reported by InSim": "Versión de LFS que reporta InSim",
    "Laps completed by the viewed car": "Vueltas completadas por el coche observado",
    "Last lap time from InSim": "Tiempo de la última vuelta según InSim",
    "Last split 1 time from InSim": "Tiempo del último parcial 1 según InSim",
    "Last split 2 time from InSim": "Tiempo del último parcial 2 según InSim",
    "Last split 3 time from InSim": "Tiempo del último parcial 3 según InSim",
    "Last hot-lap violation: 0 ground, 1 wall, 4 speeding, 5 out of bounds": (
        "Última infracción HLVC: 0 suelo, 1 muro, 4 exceso de velocidad, 5 fuera de límites"
    ),
    "Last hot-lap violation, as text": "Última infracción HLVC, como texto",
    "Car speed at the last hot-lap violation": "Velocidad del coche en la última infracción HLVC",
    "Added mass handicap": "Hándicap de masa añadida",
    "Intake restriction handicap": "Hándicap de restricción de admisión",
    "InSim compound codes, rear-left|rear-right|front-left|front-right": (
        "Códigos de compuesto de InSim, trasera izq.|trasera der.|delantera izq.|delantera der."
    ),
    "Object hits counted so far in the capture": "Golpes a objetos contados en la captura",
    "Pit stops counted so far in the capture": "Paradas en boxes contadas en la captura",
    "Session counter. A race restart or InSim reconnection starts a new lap sequence": (
        "Contador de sesión. Cada reinicio de carrera o reconexión de InSim inicia una "
        "nueva serie de vueltas"
    ),
    # --- Suspension / Tyre (per wheel) ---
    "Compression from unloaded": "Compresión desde la posición sin carga",
    "Load perpendicular to the surface": "Carga perpendicular a la superficie",
    "Longitudinal slip (+drive, -brake)": "Deslizamiento longitudinal (+tracción, -frenada)",
    "Tangent of the tyre slip angle": "Tangente del ángulo de deriva del neumático",
    "Wheel force towards the car's right (car axes)": (
        "Fuerza de la rueda hacia la derecha del coche (ejes del coche)"
    ),
    "Wheel force forwards (car axes)": "Fuerza de la rueda hacia delante (ejes del coche)",
    "Wheel angular velocity": "Velocidad angular de la rueda",
    "Wheel lean relative to the road": "Inclinación de la rueda respecto al asfalto",
    "Temperature of the air inside the tyre": "Temperatura del aire dentro del neumático",
    "Sliding contact fraction": "Fracción de la huella que desliza",
    "1 = the tyre touches the ground": "1 = el neumático toca el suelo",
    "Steer angle incl. Ackermann and toe (+ left)": (
        "Ángulo de dirección con Ackermann y convergencia (+ izquierda)"
    ),
    "Force along the tyre's rolling direction (+drive, -brake)": (
        "Fuerza en la dirección de rodadura del neumático (+tracción, -frenada)"
    ),
    "Force across the tyre (+ = towards its right)": (
        "Fuerza perpendicular al neumático (+ = hacia su derecha)"
    ),
    "Share of the tyre's friction ellipse in use (tyre μ × measured load); NaN when unloaded": (
        "Parte de la elipse de fricción de la goma en uso (μ del neumático × carga medida);"
        " NaN sin carga"
    ),
    "Estimated power loss from tyre slip": "Potencia disipada estimada por deslizamiento del neumático",
    "Damper velocity (>0 bump, <0 rebound)": (
        "Velocidad del amortiguador (>0 compresión, <0 extensión)"
    ),
    "Lock-up detected from negative slip and sliding contact": (
        "Indicio de bloqueo por deslizamiento longitudinal negativo y pérdida de "
        "adherencia en la huella"
    ),
    "Wheelspin detected from positive slip and sliding contact": (
        "Indicio de patinaje por deslizamiento longitudinal positivo y pérdida de "
        "adherencia en la huella"
    ),
    "Lateral slide detected from slip angle and sliding contact": (
        "Indicio de deslizamiento lateral por deriva y pérdida de adherencia en la huella"
    ),
}
_INTERP_BY_COLUMN_ES: dict[str, str] = {
    # -------- Vehículo / Motor (OutGauge + OutSim) --------
    "speed_ms": (
        "Velocímetro de OutGauge en m/s. Se basa en el giro de las ruedas y puede "
        "marcar de menos si se bloquean o de más si patinan. Para comparar vueltas, usa "
        "ground_speed_ms cuando esté disponible."
    ),
    "ground_speed_ms": (
        "Velocidad obtenida del vector de OutSim, con la componente vertical cuando "
        "está disponible. Compara la mínima y la velocidad en un punto fijo a la "
        "salida. Pasar más rápido por el vértice puede costarte tiempo al salir. Si "
        "difiere de speed_ms, revisa el deslizamiento de las ruedas."
    ),
    "rpm": (
        "Régimen del motor (rev/min) según OutGauge. Una meseta en el límite de"
        " revoluciones puede indicar que actúa el limitador. Compara la caída de"
        " rpm al subir de marcha con el tiempo que tardas en recuperar la"
        " aceleración en la misma recta."
    ),
    "gear_lfs": (
        "Marcha de OutGauge convertida a −1 para marcha atrás, 0 para punto muerto y 1 "
        "en adelante para las marchas de avance. Compara las reducciones con la suelta "
        "del freno, las rpm y el deslizamiento de las ruedas motrices."
    ),
    "fuel": (
        "OutGauge indica la fracción de combustible que queda en el depósito, de 0 a 1. "
        "Compara dos lecturas separadas por una vuelta completa para estimar el "
        "consumo. Una subida repentina en boxes puede indicar un repostaje. Excluye esa "
        "vuelta de la media."
    ),
    "eng_temp_c": (
        "LFS siempre envía 0 en el campo EngTemp de OutGauge. Este canal no permite "
        "valorar la temperatura del motor ni detectar un sobrecalentamiento."
    ),
    "oil_temp_c": (
        "LFS siempre envía 0 en el campo OilTemp de OutGauge. La temperatura del aceite "
        "no está disponible."
    ),
    "oil_pressure_bar": (
        "LFS siempre envía 0 en el campo OilPressure de OutGauge. Consulta el testigo "
        "del cuadro en dl_oil_warn. Este canal no proporciona una medición de presión."
    ),
    "gear": (
        "Byte de marcha tal como lo envía OutGauge: 0 = marcha atrás,"
        " 1 = punto muerto, 2 = primera, etc. Usa gear_lfs (−1 = R,"
        " 0 = N, 1 = primera) para gráficas y comparaciones."
    ),
    "engine_ang_vel_rads": (
        "Velocidad angular del motor en rad/s según OutSim. Se obtiene a partir de las "
        "rpm con rpm × 2π / 60. Compara ambas señales en el mismo instante, ya que "
        "OutGauge y OutSim pueden actualizarse a ritmos distintos."
    ),
    "max_torque_at_vel_nm": (
        "Par disponible a pleno gas al régimen actual en N·m según OutSim. Multiplícalo "
        "por engine_ang_vel_rads para obtener la potencia disponible en vatios. A medio "
        "gas, el par solicitado puede ser menor."
    ),
    "turbo_bar": (
        "Presión de sobrealimentación en bares por encima de la atmosférica. Compara su "
        "subida a igual régimen, marcha y acelerador. Una caída puede coincidir con una "
        "suelta de gas o un cambio de marcha. La curva por sí sola no identifica la "
        "causa."
    ),
    # -------- Entradas del piloto (OutGauge) --------
    "throttle": (
        "Acelerador de OutGauge, de 0 a 1. Compara el momento en que vuelves a dar gas "
        "a la salida con el punto en que ya puedes mantenerlo a fondo. Si levantas "
        "varias veces entre ambos, revisa si patinan las ruedas motrices."
    ),
    "brake": (
        "Pedal de freno de OutGauge, de 0 a 1. Compara cómo empiezas a frenar y cómo "
        "sueltas el pedal al girar. Llegar a fondo no confirma un bloqueo ni una "
        "intervención del ABS. Comprueba el deslizamiento de cada rueda y el testigo "
        "del ABS."
    ),
    "clutch": (
        "Posición del pedal de embrague de OutGauge, de 0 a 1. Compara la suelta con "
        "las rpm y la velocidad de las ruedas motrices en la salida y los cambios de "
        "marcha. La posición del pedal no mide cuánto patina el embrague."
    ),
    "input_steer": (
        "Ángulo de giro pedido a las ruedas en radianes, positivo hacia la izquierda. "
        "El volante puede girar un ángulo mayor. Compara input_steer con el ángulo de "
        "cada rueda delantera y con la velocidad de guiñada a velocidades similares."
    ),
    "steer_torque_nm": (
        "Par alrededor de los ejes de dirección de las ruedas delanteras en N·m. LFS lo "
        "usa para la respuesta de fuerza. El par que recibes en el volante depende del "
        "equipo y de su configuración. Si cae al girar más, compara la carga, la deriva "
        "y la fuerza lateral delanteras."
    ),
    "input_handbrake": (
        "Accionamiento del freno de mano, de 0 a 1. Compáralo con la velocidad de las "
        "ruedas traseras y la velocidad de guiñada, sobre todo en giros cerrados."
    ),
    # -------- Chasis (OutSim — vectores en ejes del mundo + rotación a ejes del coche) --------
    "accel_x": (
        "Componente X de la aceleración en ejes del mundo (m/s²), tal"
        " como la envía OutSim: X apunta al este del mapa, mire hacia"
        " donde mire el coche. Mezcla frenada y paso por curva según"
        " el rumbo, así que no es una aceleración longitudinal; usa"
        " accel_long_mps2 y accel_lat_mps2."
    ),
    "accel_y": (
        "Componente Y de la aceleración en ejes del mundo (m/s²), tal"
        " como la envía OutSim: Y apunta al norte del mapa, mire hacia"
        " donde mire el coche. No es una aceleración lateral; usa"
        " accel_lat_mps2 y accel_long_mps2."
    ),
    "accel_long_mps2": (
        "Aceleración horizontal en la dirección del coche en m/s². El signo positivo "
        "apunta hacia delante. Un valor negativo puede deberse al freno, a levantar el "
        "pie, a la resistencia al avance o a una subida. Contrasta los pedales, la "
        "velocidad y la pendiente."
    ),
    "accel_lat_mps2": (
        "Aceleración horizontal transversal en m/s², positiva a la derecha y negativa a "
        "la izquierda. Crúzala con accel_long_mps2 para ver cómo se combinan frenada y "
        "giro. Los picos dependen de la velocidad, la trazada y el peralte. Por sí "
        "solos no miden el agarre disponible."
    ),
    "vel_long_mps": (
        "Componente horizontal de la velocidad en la dirección del coche en m/s, "
        "negativa marcha atrás. Si hay movimiento lateral o vertical, su magnitud puede "
        "ser menor que la velocidad sobre el suelo."
    ),
    "vel_lat_mps": (
        "Componente horizontal de la velocidad transversal en m/s, positiva hacia la "
        "derecha. Comprueba beta_deg y la velocidad de avance para distinguir una "
        "variación de la deriva de un cambio de velocidad."
    ),
    "accel_z": (
        "Aceleración vertical en m/s², positiva hacia arriba. En una superficie lisa y "
        "llana se mantiene cerca de cero. Compara los picos en baches, pianos y "
        "rasantes con el recorrido de la suspensión y la carga por rueda."
    ),
    "ang_vel_z": (
        "Velocidad angular de OutSim alrededor del eje vertical en rad/s. Es positiva "
        "al girar en sentido antihorario visto desde arriba, hacia la izquierda. Usa "
        "understeer_index para compararla con la referencia geométrica."
    ),
    "ang_vel_x": (
        "Componente X, en ejes del mundo, del vector velocidad angular"
        " (rad/s), tal como lo envía OutSim. X apunta al este del mapa"
        " mire hacia donde mire el coche, así que no es ni la velocidad de"
        " balanceo ni la de cabeceo: es una mezcla de ambas que depende"
        " del rumbo. Usa roll_rate_rads y pitch_rate_rads."
    ),
    "ang_vel_y": (
        "Componente Y, en ejes del mundo, del vector velocidad angular"
        " (rad/s), tal como lo envía OutSim. Y apunta al norte del mapa"
        " mire hacia donde mire el coche, así que no es ni la velocidad de"
        " balanceo ni la de cabeceo. Usa roll_rate_rads y"
        " pitch_rate_rads."
    ),
    "roll_rate_rads": (
        "Velocidad de balanceo (rad/s) en torno al eje longitudinal del coche,"
        " obtenida al proyectar la velocidad angular de OutSim hacia el morro."
        " Positiva = el lado derecho baja, como al entrar en una curva a"
        " izquierdas. En una chicane, compara los picos de balanceo con los"
        " cambios de sentido del volante y la transferencia de carga de un lado"
        " al otro."
    ),
    "pitch_rate_rads": (
        "Velocidad de cabeceo (rad/s) en torno al eje transversal del coche,"
        " obtenida al proyectar la velocidad angular de OutSim a lo ancho del"
        " coche. Positiva = el morro sube. Busca pulsos negativos al frenar y"
        " positivos al acelerar. Las crestas y vaguadas también afectan al"
        " cabeceo. Compara con las trazas de los pedales y el recorrido de"
        " suspensión de cada eje."
    ),
    "pitch": (
        "Cabeceo del chasis en radianes, positivo cuando sube el morro. La lectura "
        "incluye la pendiente de la pista. Usa chassis_pitch_per_long_g_rad_per_g para "
        "estudiar el cabeceo a partir del recorrido de la suspensión."
    ),
    "roll": (
        "Balanceo del chasis en radianes, positivo cuando baja el lado derecho. La "
        "lectura incluye el peralte de la pista. Para estudiar el balanceo de la "
        "carrocería, compara los recorridos de suspensión de ambos lados o usa "
        "chassis_roll_per_lat_g_rad_per_g."
    ),
    "heading": (
        "Dirección hacia la que apunta el morro en el marco del mundo"
        " (rad): se mide en sentido antihorario visto desde arriba, 0"
        " = hacia +Y del mundo (el norte del mapa de LFS), con salto en"
        " ±π. Útil sobre todo al superponer sobre el mapa del circuito;"
        " poco informativo como traza temporal por sí solo."
    ),
    # -------- Vuelta / distancia en pista (campos de distancia de OutSim) --------
    "current_lap_dist_m": (
        "Distancia que ha recorrido el coche desde que cruzó la línea"
        " de meta (m), desde OutSim. Depende de la trazada (una línea"
        " abierta hace una vuelta más larga) y LFS no la mueve durante"
        " toda la primera vuelta de una carrera con salida desde"
        " parrilla. Para alinear curvas entre vueltas es preferible"
        " indexed_distance_m."
    ),
    "indexed_distance_m": (
        "Posición del coche a lo largo de la regla propia del circuito"
        " (m), desde OutSim: el mismo punto de la pista da siempre el"
        " mismo valor, sea cual sea la trazada. Vuelve a 0 una vez por"
        " vuelta, cerca de la línea de meta, y es válida desde la"
        " primera vuelta. Es el eje X preferido para comparar vueltas."
    ),
    # -------- Dinámica de chasis derivada --------
    "yaw_rate_rads": (
        "Velocidad de guiñada alrededor del eje vertical en rad/s, positiva al girar a "
        "la izquierda. Compárala con yaw_rate_theoretical_rads y understeer_index a "
        "velocidades y ángulos de giro similares."
    ),
    "yaw_rate_theoretical_rads": (
        "Referencia geométrica en rad/s, v × tan(δ) / batalla. δ es el ángulo pedido a "
        "las ruedas. Studio usa la velocidad sobre el suelo o, si falta, el "
        "velocímetro. Una batalla incorrecta o el deslizamiento de las ruedas al usar "
        "el velocímetro pueden sesgar la estimación."
    ),
    "beta_deg": (
        "Deriva de la carrocería en grados, atan2(v_lat, v_long). Es positiva si el "
        "coche se desplaza a la derecha respecto al morro y negativa hacia la "
        "izquierda. Compara la misma curva a igual velocidad. Un cambio brusco puede "
        "indicar un deslizamiento. Sin valor por debajo de 2 m/s de velocidad "
        "horizontal."
    ),
    "beta_rad": (
        "Ángulo de deriva de la carrocería en radianes:"
        " atan2(v_lat, v_long) con la velocidad en ejes del coche,"
        " positivo cuando el coche se desplaza hacia su derecha. Es"
        " el mismo canal que beta_deg; allí se explica cómo leerlo."
    ),
    "understeer_index": (
        "d × (yaw_theoretical − yaw_measured) / |yaw_theoretical|. d es el signo de la "
        "velocidad de guiñada medida o, si su magnitud es inferior a 0,02 rad/s, el de "
        "la teórica. En ambos sentidos, 0 indica que el coche sigue la referencia. Un "
        "valor positivo sugiere subviraje y uno negativo, sobreviraje. +1 indica que el "
        "coche no rota. Por debajo de −1 gira en sentido opuesto a la dirección. Sin "
        "valor por debajo de 5 m/s o con menos de 0,02 rad de giro."
    ),
    "transfer_long_n_real": (
        "Transferencia longitudinal de carga en N. Studio multiplica la carga total de las "
        "cuatro ruedas por la fracción de peso estático delantero y resta la carga actual "
        "del eje delantero. Un valor positivo indica transferencia hacia atrás y uno "
        "negativo, hacia delante. Compara los mismos tramos de varias vueltas con "
        "transfer_long_n_theoretical, que usa la aceleración y los datos del coche. Una "
        "diferencia por sí sola no identifica la causa."
    ),
    "transfer_long_n_theoretical": (
        "Transferencia longitudinal de carga que tendría un coche"
        " rígido (N): m · a_long · h_cg / batalla, positiva en"
        " aceleración (carga hacia atrás), negativa en frenada. Mismo"
        " signo y definición que transfer_long_n_real, para poder"
        " superponerlas."
    ),
    "transfer_lat_n_theoretical": (
        "Transferencia lateral de carga que tendría un coche rígido"
        " (N): m · a_lat · h_cg / vía media, positiva en curvas a"
        " derechas (carga hacia las ruedas izquierdas). Mismo signo y"
        " definición que transfer_lat_n_real, para poder superponerlas."
    ),
    "transfer_lat_n_real": (
        "Transferencia lateral de carga medida (N), la carga que pasa de las"
        " ruedas derechas a las izquierdas, (izquierda − derecha) / 2. Positiva"
        " en curvas a derechas (el lado izquierdo es el exterior), negativa a"
        " izquierdas. Superponla con transfer_lat_n_theoretical (m · a_lat · h_cg"
        " / vía). Compara las cargas izquierda y derecha de cada eje para ver"
        " cuánto aporta cada eje al total."
    ),
    "load_total_n": (
        "Suma de las cargas verticales de las cuatro ruedas en N. Observa los cambios "
        "en rasantes y compresiones. Comprueba la carga y el indicador de contacto de "
        "cada rueda para saber si se despega del suelo."
    ),
    "load_front_frac": (
        "Carga del eje delantero dividida por la carga vertical total. Compara el valor "
        "en recta a velocidad constante con el máximo al frenar a una velocidad "
        "similar. El apoyo aerodinámico y el reparto de pesos influyen en la "
        "referencia."
    ),
    "load_left_frac": (
        "Fracción de la carga total en el lado izquierdo (0..1)."
        " Las curvas a derechas cargan el lado izquierdo; la"
        " magnitud depende del g lateral y de la altura del CG."
    ),
    "load_diag_fl_rr_frac": (
        "(FL + RR) / carga vertical total. Compara esta diagonal con su valor en una "
        "recta lisa. El giro, los pianos y los baches pueden cambiar la proporción. "
        "Apartarse de 0,5 no demuestra por sí solo que el chasis se retuerza."
    ),
    "brake_bias_front_real": (
        "Suma de las fuerzas longitudinales delanteras dividida por la suma de las "
        "cuatro ruedas. Se muestra con más de un 5 % de freno y una fuerza total "
        "distinta de cero. Si los ejes ejercen fuerzas opuestas, el valor puede salir "
        "del intervalo 0–1. El reparto medido en los neumáticos puede diferir del "
        "configurado en los frenos."
    ),
    "ffb_load_ratio": (
        "El valor absoluto del par de dirección se divide por una referencia. Se usa "
        "primero la indicada para el cálculo, luego steer_torque_ref_nm del coche y, si "
        "falta, el percentil 99,5 de las magnitudes medidas, normalmente de una vuelta. "
        "Compara niveles entre vueltas solo con una referencia común. Superar 1 no "
        "demuestra por sí solo que el FFB se sature."
    ),
    "steer_rate_rads": (
        "Variación del ángulo pedido a las ruedas en rad/s. Positiva al girar hacia la "
        "izquierda y negativa hacia la derecha. Contrasta los cambios bruscos con la "
        "velocidad de guiñada y la trazada."
    ),
    "throttle_rate_per_s": (
        "Variación del acelerador por segundo. Es positiva al pisar y negativa al "
        "levantar. Un valor de 1/s mantenido un segundo equivale al recorrido completo "
        "del pedal. Compara los picos con el deslizamiento de las ruedas motrices."
    ),
    "brake_rate_per_s": (
        "Variación del pedal de freno por segundo. Es positiva al pisar y negativa al "
        "soltar. Compara la suelta con el giro de las ruedas y las cargas delanteras "
        "para ver cuánto se solapan la frenada y la entrada en curva."
    ),
    "overlap_brake_throttle": (
        "Se activa cuando el acelerador y el freno superan simultáneamente el 5 %. "
        "Revisa dónde ocurre y cuánto dura. Un golpe de gas al reducir es distinto de "
        "mantener los dos pedales pisados en curva."
    ),
    "steer_reversal_rate_hz": (
        "Cambios de sentido de la dirección por segundo, medidos por defecto durante "
        "un segundo. El ángulo solicitado a las ruedas debe variar al menos 0,5° en un "
        "sentido y después al menos 0,5° en el contrario. El volante puede seguir "
        "girado hacia el mismo lado. Compara las correcciones en la misma curva de "
        "distintas vueltas."
    ),
    "g_total_g": (
        "Aceleración horizontal combinada en g, √(a_long² + a_lat²) / g. Resume la "
        "magnitud conjunta de la frenada, la aceleración y el giro. Compara velocidades "
        "y trazadas similares. Para estimar el agarre utilizado en cada neumático, "
        "revisa sus fuerzas y su carga."
    ),
    "susp_compression_front_avg_m": (
        "Compresión media de las dos suspensiones delanteras en metros. Compara el "
        "valor antes de frenar y durante la frenada. Al comprimirse puede disminuir la "
        "altura libre, pero este dato por sí solo no confirma que los bajos toquen el "
        "suelo."
    ),
    "susp_compression_rear_avg_m": (
        "Compresión media de las dos suspensiones traseras en metros. Al acelerar a la "
        "salida, compara su variación con la del eje delantero y las cargas traseras. "
        "La altura libre también depende de la geometría del coche."
    ),
    "rake_compression_m": (
        "Compresión media delantera menos trasera en metros. Un valor positivo indica "
        "que la suspensión delantera está más comprimida. Para estudiar el cabeceo, "
        "compara los cambios respecto a una referencia estable. La compresión en reposo "
        "puede diferir entre ejes."
    ),
    "slip_angle_balance_rad": (
        "Media de |tan(α)| delante menos la misma media detrás. Para ángulos de deriva "
        "pequeños, tan(α) ≈ α en radianes. Un valor positivo indica más deriva delante "
        "y uno negativo, detrás. Comprueba las cargas y la guiñada antes de valorar el "
        "equilibrio."
    ),
    "brake_power_w": (
        "Con más de un 5 % de freno, la potencia en vatios es max(0, −ΣF_long) × v. "
        "F_long es la fuerza longitudinal de cada neumático. Studio usa la velocidad "
        "sobre el suelo o, si falta, el velocímetro. Con un 5 % de freno o menos, la "
        "potencia es cero. Integra en el tiempo para comparar energía de frenado en "
        "julios. Este dato no mide la temperatura de los discos."
    ),
    "throttle_reversal_rate_hz": (
        "Cambios de sentido del acelerador por segundo, medidos por defecto durante un "
        "segundo. El pedal debe moverse al menos un 2 % de su recorrido en un sentido "
        "y después un 2 % o más en el contrario. Una pausa no cuenta. Compara las "
        "correcciones con el patinaje de las ruedas motrices."
    ),
    "coasting": (
        "Ambos pedales están por debajo del 5 % y la velocidad supera 3 m/s. Studio usa "
        "la velocidad sobre el suelo o, si falta, el velocímetro. Compara cuánto tardas "
        "en dar gas tras soltar el freno. El coche aún puede perder velocidad por el "
        "freno motor y la resistencia al avance."
    ),
    "trail_brake_intensity": (
        "Pedal de freno multiplicado por el valor absoluto del ángulo de giro pedido a "
        "las ruedas. Un valor distinto de cero indica frenada y giro simultáneos en "
        "cualquier sentido. Compara esos instantes con la carga y la deriva delanteras "
        "para ver cómo responde el coche."
    ),
    "chassis_roll_per_lat_g_rad_per_g": (
        "Balanceo estimado a partir del recorrido de la suspensión a ambos lados "
        "respecto a una referencia de baja aceleración, en rad/g. Es positivo cuando la "
        "carrocería se inclina hacia el exterior de la curva. Solo se muestra si la "
        "aceleración lateral supera 2 m/s² en valor absoluto. Compara tramos estables "
        "sin pisar pianos."
    ),
    "chassis_pitch_per_long_g_rad_per_g": (
        "Cabeceo estimado a partir del recorrido de la suspensión delantera y trasera "
        "respecto a una referencia de baja aceleración, en rad/g. Es positivo cuando "
        "baja el morro al frenar o la parte trasera al acelerar. Solo se muestra si la "
        "aceleración longitudinal supera 2 m/s² en valor absoluto."
    ),
    "accel_x_road_mps2": (
        "Studio suma g × sen(ángulo de la pendiente) a accel_long_mps2 para compensar "
        "el desnivel. Úsalo para comparar la aceleración en subida y bajada. La "
        "resistencia del aire y la de rodadura siguen influyendo."
    ),
    "velocity_heading_rad": (
        "Dirección de avance en radianes, atan2(vel_y, vel_x), medida en sentido "
        "antihorario desde +X del mapa. El rumbo del coche usa +Y. Solo se muestra por "
        "encima de 1 m/s de velocidad horizontal. Usa yaw_misalign_rad para compararla "
        "con track_heading_rad."
    ),
    "yaw_misalign_rad": (
        "Dirección de avance menos dirección de la pista en radianes, entre −π y +π. El "
        "signo positivo indica movimiento hacia la izquierda respecto a la línea de "
        "referencia y el negativo, hacia la derecha. Cero indica avance paralelo en el "
        "mismo sentido, con independencia de la distancia lateral. Consulta beta_deg "
        "para la deriva del coche."
    ),
    # -------- Geometría de pista (racing_lines/<TRACK>_racing.csv) --------
    "track_node": (
        "Fila más cercana de la tabla de pista, contada desde el nodo"
        " de meta (fila 0); no es el identificador de nodo que usa LFS"
        " en sus archivos. Entero discreto; útil como clave de unión"
        " pero no como eje Y."
    ),
    "track_s_m": (
        "Distancia en metros por la línea de referencia del circuito desde el nodo de "
        "meta. Studio proyecta la posición del coche sobre esa línea. Al pasar por el "
        "nodo vuelve a cero. Usa la misma referencia en ambas vueltas porque la "
        "proyección puede diferir de indexed_distance_m."
    ),
    "track_z_m": (
        "Altura de la línea de pista en la posición del coche (m),"
        " interpolada entre los dos nodos que lo rodean."
    ),
    "track_heading_rad": (
        "Dirección de la línea de pista en la posición del coche (rad),"
        " interpolada entre nodos y medida en sentido antihorario desde"
        " +X del mundo, igual que velocity_heading_rad (el canal heading"
        " del coche se mide desde +Y). yaw_misalign_rad es la dirección"
        " de marcha respecto a ella."
    ),
    "track_curvature_1_per_m": (
        "Curvatura con signo κ de la línea de referencia en 1/m. Es positiva en curvas "
        "a izquierdas, negativa a derechas y cercana a cero en recta. El radio es "
        "1/|κ|."
    ),
    "track_radius_m": (
        "Radio de la línea de referencia en metros, 1/|κ|, limitado a 1000 km. Cuanto "
        "menor es, más cerrada es la curva. El radio de tu trazada puede ser distinto, "
        "así que este canal por sí solo no predice la velocidad de paso."
    ),
    "track_slope_pct": (
        "Pendiente de la pista (%) en la posición del coche: desnivel"
        " entre distancia horizontal a lo largo de la línea de pista."
        " Positivo = cuesta arriba. Se usa junto con accel_long_mps2"
        " para eliminar el efecto de la pendiente."
    ),
    "track_width_m": (
        "Anchura en metros del corredor de conducción interpolada entre nodos. Puede "
        "diferir de los bordes del asfalto y de los límites de pista que aplica LFS."
    ),
    "track_offset_m": (
        "Posición lateral del coche (m): distancia perpendicular a la"
        " línea de pista, positiva a la derecha del sentido de marcha y"
        " negativa a la izquierda. Compárala entre vueltas para ver"
        " dónde usas más pista; el corredor mide track_width_m de"
        " ancho, pero la línea no siempre va por su centro."
    ),
    "segment_kind": (
        "Etiqueta categórica del segmento de pista actual: recta |"
        " izquierda | derecha. Útil para agrupar estadísticas por"
        " tipo de segmento."
    ),
    "segment_id": (
        "ID entero del segmento actual (recta o curva). El segmento 0"
        " contiene la línea de meta, así que abarca los dos extremos de"
        " la vuelta. Permite agregar métricas por curva entre vueltas y"
        " stints."
    ),
    # -------- Ayudas / testigos del salpicadero (bits ShowLights de OutGauge) --------
    "dl_tc_active": (
        "Testigo del control de tracción en el salpicadero. LFS lo enciende"
        " mientras el TC corta potencia y también lo deja encendido cuando está"
        " desconectado, así que un testigo que nunca se apaga significa «TC"
        " desconectado». Los destellos cortos indican intervenciones. Si se"
        " repiten a la salida, revisa el deslizamiento de las ruedas motrices al"
        " dar gas y prueba a acelerar de forma más progresiva. Siempre 0 en"
        " coches sin ese testigo."
    ),
    "dl_abs_active": (
        "Testigo del ABS en el salpicadero. LFS lo enciende mientras el ABS"
        " reduce la presión de frenado y también lo deja encendido cuando está"
        " desconectado, así que un testigo que nunca se apaga significa «ABS"
        " desconectado». Los destellos cortos indican intervenciones. Compara la"
        " traza del freno y el deslizamiento de las ruedas para ver si se"
        " producen en recta o al iniciar el giro. Siempre 0 en coches sin ese"
        " testigo."
    ),
    "dl_pit_limiter": "Limitador de la calle de boxes activado.",
    "dl_handbrake": "Aviso de freno de mano accionado.",
    "dl_shift_light": (
        "Testigo de cambio de marcha de LFS. Compara cuándo se enciende con las rpm, el "
        "cambio de marcha y la aceleración posterior. El testigo por sí solo no indica "
        "el momento de cambio más rápido."
    ),
    "dash_lights": (
        "Máscara de bits DashLights de OutGauge: los testigos que"
        " tiene el salpicadero de este coche. Es constante para un"
        " coche y no dice nada de la vuelta; los canales dl_* se"
        " decodifican de show_lights."
    ),
    "show_lights": (
        "Máscara de bits ShowLights de OutGauge: los testigos que"
        " están encendidos en este instante (mismos bits DL_x que"
        " dash_lights). Los canales dl_* son sus bits individuales."
    ),
    # -------- Contexto de sesión (InSim) --------
    "ctx_wind": (
        "Ajuste de viento de la sesión según InSim: 0 = sin viento,"
        " 1 = flojo, 2 = fuerte. Es un ajuste, no una velocidad de"
        " viento medida; LFS no informa de la velocidad ni de la"
        " dirección del viento."
    ),
    "dl_oil_warn": (
        "Testigo de presión de aceite de ShowLights en OutGauge. Este bit indica si se "
        "enciende el testigo. Los canales de presión y temperatura de aceite de LFS no "
        "ofrecen una medición útil."
    ),
    "dl_battery_warn": "Aviso de batería / alternador.",
    "dl_fullbeam": "Luces largas encendidas.",
    "dl_signal_l": "Intermitente izquierdo.",
    "dl_signal_r": "Intermitente derecho.",
}
_INTERP_BY_SUFFIX_ES: tuple[tuple[str, str], ...] = (
    (
        "_susp_deflect_m",
        (
            "Compresión de la suspensión de esta rueda en metros respecto a su posición sin "
            "carga. Compara las cuatro curvas para ver el efecto de las frenadas, los giros "
            "y los pianos. Un pico en un solo lado puede indicar un bache o un piano."
        ),
    ),
    (
        "_vertical_load_n",
        (
            "Carga perpendicular al firme en newtons. Un valor cercano a cero indica que el "
            "neumático apenas soporta carga. Comprueba el indicador touching de la rueda "
            "para saber si toca el suelo. Compara ambos lados de cada eje para ver cómo se "
            "transfiere la carga."
        ),
    ),
    (
        "_slip_ratio",
        (
            "Deslizamiento longitudinal. Cero indica rodadura sin deslizamiento. Es "
            "positivo cuando la rueda gira más rápido de lo que corresponde al avance y "
            "negativo cuando gira más despacio. Compara la fuerza longitudinal a cargas "
            "similares para ver cuándo deja de aumentar al crecer el deslizamiento."
        ),
    ),
    (
        "_tan_slip_angle",
        (
            "Tangente del ángulo entre la orientación de la rueda y su dirección de avance. "
            "Usa atan para obtener el ángulo en radianes. Compara la fuerza lateral a "
            "cargas similares. La deriva que da la fuerza máxima varía según el neumático y "
            "las condiciones."
        ),
    ),
    (
        "_x_force_n",
        (
            "Fuerza de la rueda en el eje X del coche en newtons, positiva a la derecha. Si "
            "la rueda gira respecto al coche, mezcla fuerza lateral y longitudinal. "
            "Consulta tyre_lat_force y tyre_long_force para ver las fuerzas en los ejes de "
            "la rueda."
        ),
    ),
    (
        "_y_force_n",
        (
            "Fuerza de esta rueda sobre el coche hacia delante (N), en"
            " ejes del coche, tal como la envía OutSim. En una rueda"
            " girada aparece aquí parte de la fuerza de paso por curva"
            " (F_lat·sin(giro)) y parece frenada: usa el canal"
            " tyre_long_force para leer tracción y frenada."
        ),
    ),
    (
        "_tyre_lat_force_n",
        (
            "Fuerza lateral del neumático en newtons, positiva hacia su derecha. Studio "
            "transforma las fuerzas del coche según el giro de cada rueda. Antes de "
            "interpretar una meseta como límite de agarre, compara fuerza y deriva con "
            "cargas y frenadas similares."
        ),
    ),
    (
        "_tyre_long_force_n",
        (
            "Fuerza longitudinal en la huella (N), en la dirección de"
            " rodadura del neumático: positiva traccionando hacia"
            " delante, negativa frenando; casi cero en una rueda que"
            " rueda libre aunque esté en curva. Según la elipse de"
            " fricción, generar mucha fuerza lateral reduce la fuerza"
            " longitudinal máxima que puedes añadir al mismo tiempo."
        ),
    ),
    (
        "_ang_vel_rads",
        (
            "Velocidad angular de la rueda en rad/s. Multiplícala por el radio efectivo de "
            "rodadura para estimar la velocidad de la banda. Consulta el deslizamiento "
            "longitudinal de cada rueda, ya que las cuatro pueden recorrer distancias "
            "distintas en curva."
        ),
    ),
    (
        "_lean_rel_road_rad",
        (
            "Caída de la rueda respecto a la pista en radianes. Compárala con la carga y la "
            "fuerza lateral en la misma fase de la curva. El ángulo cambia al moverse la "
            "suspensión."
        ),
    ),
    (
        "_air_temp_c",
        (
            "Temperatura del aire dentro del neumático en °C. Compara la misma rueda en el "
            "mismo punto de distintas vueltas. Si sube, revisa también el deslizamiento y "
            "la carga. OutSim y OutGauge no dan por separado las temperaturas de la banda "
            "de rodadura y la carcasa."
        ),
    ),
    (
        "_slip_fraction",
        (
            "Fracción de la huella del neumático que desliza, de 0 a 1. Cerca de 1 desliza "
            "casi toda la huella. Consulta el deslizamiento longitudinal y la deriva para "
            "distinguir si el movimiento es longitudinal, lateral o combinado."
        ),
    ),
    (
        "_touching",
        (
            "1 cuando la goma está en contacto con una superficie, 0"
            " cuando está en el aire. Úsalo para enmascarar otros"
            " canales de la goma que pierden sentido en el aire."
        ),
    ),
    (
        "_steer_rad",
        (
            "Ángulo de esta rueda en radianes, positivo hacia la izquierda. La convergencia "
            "y la geometría de dirección pueden producir diferencias entre ruedas. Compara "
            "ambas delanteras con input_steer en el mismo instante."
        ),
    ),
    (
        "_lockup",
        (
            "Studio marca bloqueo a partir de 25 km/h si la rueda está apoyada y con carga, "
            "desliza al menos el 95 % de su huella y hay suficiente deslizamiento "
            "longitudinal negativo, a veces combinado con deriva. La rueda puede seguir "
            "girando."
        ),
    ),
    (
        "_wheelspin",
        (
            "Studio marca patinaje si la rueda está apoyada y con carga, desliza al menos "
            "el 95 % de su huella y el deslizamiento longitudinal positivo es suficiente. "
            "Puede patinar y deslizar lateralmente a la vez. Revisa el gas y la carga de "
            "esa rueda."
        ),
    ),
    (
        "_sliding",
        (
            "Studio marca deslizamiento lateral a partir de 3 m/s si la rueda está apoyada "
            "y con carga, desliza al menos el 95 % de su huella y hay suficiente deriva, a "
            "veces combinada con deslizamiento longitudinal. Compara ambos ejes en el mismo "
            "instante."
        ),
    ),
    (
        "_susp_speed_mps",
        (
            "Variación de la compresión de la suspensión en m/s, positiva al comprimirse y "
            "negativa al extenderse. Alta y baja velocidad en el histograma de "
            "amortiguadores se refieren al movimiento de la suspensión. Localiza los picos "
            "en pista antes de atribuirlos a pianos o movimientos de la carrocería."
        ),
    ),
)
_INTERP_BY_PATTERN_ES: tuple[tuple[str, str], ...] = (
    (
        "friction_use_",
        (
            "Uso estimado de la elipse de fricción del neumático, √((F_long / (μ_long × "
            "Fz))² + (F_lat / (μ_lat × Fz))²). Fz es la carga medida, incluido el apoyo "
            "aerodinámico. El perfil del coche aporta los coeficientes del neumático. El "
            "límite del modelo es 1. Si lo supera, revisa el deslizamiento, los cambios de "
            "carga y los coeficientes. Sin valor si no hay contacto, por debajo de 50 N o "
            "del 10 % de la carga estática de esa rueda."
        ),
    ),
    (
        "tyre_work_w_",
        (
            "Potencia disipada por deslizamiento en este neumático en vatios, v × (|F_long "
            "× slip_ratio| + |F_lat × tan(α)|). Studio usa la velocidad sobre el suelo o, "
            "si falta, el velocímetro. Integra cada rueda por separado en el tiempo para "
            "estimar la energía en julios. Este canal no mide el desgaste ni predice la "
            "presión."
        ),
    ),
)
_INTERP_BY_GROUP_ES: dict[str, str] = {
    "Vehicle": (
        "Estado básico del coche: la lectura del velocímetro desde"
        " OutGauge y la velocidad real sobre el suelo desde OutSim."
    ),
    "Engine": (
        "Canales del tren motriz: RPM, marcha, combustible y turbo"
        " desde OutGauge, régimen y par disponible desde OutSim. Los"
        " campos de temperatura de motor y aceite y de presión de"
        " aceite existen, pero LFS los deja en 0."
    ),
    "Driver": (
        "Pedales, freno de mano, ángulo de giro pedido y par de dirección. Compara "
        "cuándo actúas sobre los mandos y cómo responde el coche en el mismo punto de "
        "distintas vueltas."
    ),
    "Chassis": (
        "Aceleración, velocidad, velocidad angular y orientación según OutSim. Los ejes "
        "del mapa apuntan al este (X), al norte (Y) y hacia arriba (Z). Studio usa el "
        "rumbo para expresar las componentes horizontales en los ejes longitudinal y "
        "transversal del coche."
    ),
    "Suspension": (
        "Recorrido de la suspensión, carga vertical, velocidad del amortiguador y "
        "ángulo de giro de cada rueda."
    ),
    "Tyre": (
        "Deslizamiento longitudinal, tangente del ángulo de deriva, fuerzas, "
        "temperatura del aire y contacto con el suelo de cada neumático."
    ),
    "Aids": (
        "Testigos del cuadro según OutGauge. DashLights identifica los instalados y "
        "ShowLights los encendidos. Un testigo de TC o ABS encendido de forma continua "
        "puede indicar que la ayuda está desconectada."
    ),
    "Derived": (
        "Magnitudes calculadas por Studio a partir de los canales"
        " brutos de OutSim/OutGauge — índice de subviraje,"
        " transferencias de carga, uso de fricción, etc."
    ),
    "Lap": (
        "Tiempo y distancias relativas a la vuelta, usados como eje X"
        " y para alinear trazas entre vueltas."
    ),
    "Track": (
        "Geometría de la pista en la posición proyectada del coche. Incluye la "
        "curvatura, el radio, la pendiente, la anchura del corredor y la distancia "
        "lateral del coche a la línea de referencia."
    ),
    "Context": (
        "Información de la sesión guardada con cada muestra. Incluye el coche, el "
        "circuito, el tiempo, el viento y los últimos datos de vuelta y parciales que "
        "InSim comunicó sobre el coche en pantalla. Usa estos campos para agrupar "
        "capturas y detectar cambios de sesión."
    ),
}
_FOCUS_BY_COLUMN_ES: dict[str, tuple[str, str]] = {
    "speed_ms": (
        "Compara con ground_speed_ms y revisa el deslizamiento longitudinal de cada "
        "rueda cuando difieran ambas velocidades.",
        "Si el velocímetro marca de menos al frenar, puede haber un bloqueo. Si marca "
        "de más a la salida, puede haber patinaje.",
    ),
    "ground_speed_ms": (
        "Compara la velocidad mínima y la de un punto fijo a la salida. Revisa la "
        "diferencia de tiempo en la siguiente frenada.",
        "Si entrar más rápido retrasa el momento de dar gas a fondo, compara tu "
        "velocidad en la recta siguiente.",
    ),
    "throttle": (
        "Compara la aplicación del gas con el deslizamiento de las ruedas motrices y el "
        "tiempo a fondo.",
        ("Si las ruedas patinan a la salida, prueba a dar gas a medida que enderezas el volante."),
    ),
    "brake": (
        "Compara dónde comienza la frenada, la rapidez con que se suelta el freno y la "
        "velocidad de entrada en cada vuelta.",
        (
            "Si las ruedas delanteras se bloquean al girar, compara cómo sueltas el freno "
            "con una vuelta sin bloqueo."
        ),
    ),
    "input_steer": (
        "Compara el giro pedido con la velocidad de guiñada en el mismo punto de varias vueltas.",
        "Si corriges varias veces, revisa si giraste antes o entraste más rápido que en "
        "una vuelta más estable.",
    ),
    "steer_torque_nm": (
        "Compara el par de dirección con la deriva delantera, la carga por rueda y la "
        "guiñada a medida que aumenta el giro.",
        "Si el volante se aligera en mitad de la curva, comprueba si al girar más "
        "consigues cerrar la trazada.",
    ),
    "accel_long_mps2": (
        "Compara la deceleración a la misma velocidad y comprueba cuándo empieza a "
        "soltarse el freno.",
        "Revisa cómo sueltas el freno al girar y si el coche sigue estable.",
    ),
    "accel_lat_mps2": (
        "Compara la aceleración lateral a velocidades similares y revisa la trazada, el "
        "peralte y las cargas de los neumáticos.",
        (
            "Si una vuelta muestra un pico mayor, comprueba si también conservaste más "
            "velocidad a la salida."
        ),
    ),
    "understeer_index": (
        "Compara los picos en la entrada, el ápice y la salida con el momento de soltar "
        "el freno y de dar gas.",
        "Si el coche se abre, revisa la velocidad de entrada. Si la zaga se va a la "
        "salida, prueba a dar gas de forma más progresiva.",
    ),
    "brake_bias_front_real": (
        "Compara la fracción delantera de la fuerza de frenado con la carga por eje y "
        "el deslizamiento de las ruedas al soltar el freno.",
        "Si el coche pierde estabilidad en la entrada, compara cuándo sueltas el freno "
        "y empiezas a girar con una vuelta más estable.",
    ),
}
