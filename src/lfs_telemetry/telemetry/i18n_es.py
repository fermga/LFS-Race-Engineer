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
    "Always 0: LFS does not simulate it": "Siempre 0: LFS no lo simula",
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
    "Car frame: +forward, -brake": "Ejes del coche: +adelante, -frenada",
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
    "Real, when braking": "Real, al frenar",
    "|steer torque| / reference (car's, else this lap's 99.5th percentile)": (
        "|par de dirección| / referencia (la del coche; si no, el percentil 99,5 de esta vuelta)"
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
    "Front − rear axle compression; +ve = nose-down": (
        "Compresión delantera − trasera; positivo = morro abajo"
    ),
    "mean|α_front|−mean|α_rear|; +ve=understeer": (
        "media|α_delante|−media|α_detrás|; positivo = subviraje"
    ),
    "|F_long_total|·ground speed while braking; brake-heat proxy": (
        "|F_long_total|·velocidad sobre el suelo al frenar; indicador del calor de frenos"
    ),
    "Throttle direction changes of at least 2 % of travel per second": (
        "Cambios de sentido del acelerador de al menos un 2 % de recorrido por segundo"
    ),
    "throttle<0.05 ∧ brake<0.05 ∧ ground speed>3 m/s": (
        "throttle<0,05 ∧ brake<0,05 ∧ velocidad sobre el suelo>3 m/s"
    ),
    "brake × |input_steer|; combined corner-entry load": (
        "brake × |input_steer|; carga combinada en la entrada a curva"
    ),
    "Suspension roll per g of lateral acceleration (+ = rolls away from the corner)": (
        "Balanceo de suspensión por g de aceleración lateral (+ = hacia el exterior de la curva)"
    ),
    "Suspension pitch per g of longitudinal acceleration (+ = dive / squat)": (
        "Cabeceo de suspensión por g de aceleración longitudinal (+ = se hunde el morro al frenar, la zaga al acelerar)"
    ),
    "Long. accel with road-grade gravity removed (+engine, -brake)": (
        "Acel. long. sin la gravedad de la pendiente (+motor, -freno)"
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
    "InSim RaceLaps code: 0 practice, 1-99 laps, 100-190 = 100-1000 laps, 191-238 hours": (
        "Código RaceLaps de InSim: 0 práctica, 1-99 vueltas, 100-190 = 100-1000 vueltas,"
        " 191-238 horas"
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
    "Goes up by one at each race restart or InSim reconnection: laps before it are gone": (
        "Sube en uno con cada reinicio de carrera o reconexión de InSim: "
        "las vueltas anteriores ya no cuentan"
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
    "Mech. power into tyre": "Potencia mecánica que entra en el neumático",
    "Damper velocity (>0 bump, <0 rebound)": (
        "Velocidad del amortiguador (>0 compresión, <0 extensión)"
    ),
    "The tyre is past its limit under braking: the wheel turns slower than the road": (
        "El neumático ha pasado su límite al frenar: la rueda gira más despacio que el asfalto"
    ),
    "The tyre is past its limit under power: the wheel turns faster than the road": (
        "El neumático ha pasado su límite al acelerar: la rueda gira más deprisa que el asfalto"
    ),
    "The tyre is past its limit sideways: it does not go where it points": (
        "El neumático ha pasado su límite de lado: no va hacia donde apunta"
    ),
}
_INTERP_BY_COLUMN_ES: dict[str, str] = {
    # -------- Vehículo / Motor (OutGauge + OutSim) --------
    "speed_ms": (
        "Lo que marca el velocímetro (m/s), desde OutGauge. LFS lo"
        " calcula con el giro de las ruedas, no con el movimiento del"
        " coche: cae hacia cero cuando las ruedas se bloquean al frenar"
        " y salta por encima de la velocidad real cuando patinan. Úsalo"
        " para detectar justo esos episodios; para comparar velocidades"
        " entre vueltas usa ground_speed_ms."
    ),
    "ground_speed_ms": (
        "Velocidad real del coche sobre el suelo (m/s): el módulo del"
        " vector velocidad de OutSim. Superpón dos vueltas en la misma"
        " curva: la que conserva más velocidad en el ápice suele ser la"
        " mejor trazada. Caídas bruscas indican frenada; las mesetas"
        " planas largas marcan tramos limitados por la resistencia aerodinámica más que"
        " por agarre. Una diferencia con speed_ms significa ruedas"
        " bloqueadas (velocímetro bajo) o patinando (velocímetro alto)."
    ),
    "rpm": (
        "Régimen del motor (rev/min) desde OutGauge. Trazas planas"
        " contra el corte de revoluciones = subiste tarde de marcha"
        " (estás golpeando el limitador); caídas grandes de rpm en"
        " el cambio = relación demasiado larga o cambio fuera de la"
        " zona de par. En motores atmosféricos el punto dulce es"
        " mantenerse en el tercio superior de la curva de par."
    ),
    "gear_lfs": (
        "Marcha engranada actual (R, N, 1..N) desde OutGauge."
        " Úsala para auditar puntos de cambio y reducciones: bajar"
        " una marcha antes de soltar el freno carga el eje motriz"
        " a mitad de curva y puede desestabilizar el coche."
        " Compárala con las trazas de gas y freno."
    ),
    "fuel": (
        "Nivel de combustible como fracción de la capacidad del"
        " depósito (0..1) desde OutGauge. La pendiente de bajada es el"
        " consumo instantáneo; el módulo FuelTracker la convierte en"
        " vueltas restantes y ventanas de parada. Una subida repentina"
        " es un repostaje en una parada en boxes."
    ),
    "eng_temp_c": (
        "Campo 'EngTemp' de OutGauge (°C). LFS no simula la"
        " temperatura del refrigerante y envía siempre 0, así que este"
        " canal no aporta información; se conserva porque forma parte"
        " del formato de captura."
    ),
    "oil_temp_c": (
        "Campo 'OilTemp' de OutGauge (°C). LFS no simula la"
        " temperatura del aceite y envía siempre 0, así que este canal"
        " no aporta información."
    ),
    "oil_pressure_bar": (
        "Campo 'OilPressure' de OutGauge (bar). LFS no simula la"
        " presión de aceite y envía siempre 0, así que este canal no"
        " aporta información."
    ),
    "gear": (
        "Byte de marcha tal como lo envía OutGauge: 0 = marcha atrás,"
        " 1 = punto muerto, 2 = primera, etc. Usa gear_lfs (−1 = R,"
        " 0 = N, 1 = primera) para gráficas y comparaciones."
    ),
    "engine_ang_vel_rads": (
        "Velocidad angular del motor (rad/s) desde OutSim; rpm × 2π /"
        " 60. La misma información que rpm, a la cadencia completa de"
        " OutSim y sin el suavizado de la aguja del cuadro."
    ),
    "max_torque_at_vel_nm": (
        "Par (N·m) que entregaría el motor a fondo a su régimen"
        " actual, desde OutSim. Trazado durante una aceleración por"
        " todas las marchas dibuja la curva de par del motor;"
        " multiplícalo por engine_ang_vel_rads para obtener la"
        " potencia disponible."
    ),
    "turbo_bar": (
        "Presión de soplado del turbo (bar) sobre la atmosférica."
        " Traza plana en pico = wastegate regulando bien. Subidas"
        " lentas a bajo régimen son retraso del turbo (lag); caídas"
        " bruscas con medio gas son la válvula de descarga o una"
        " wastegate que oscila."
    ),
    # -------- Entradas del piloto (OutGauge) --------
    "throttle": (
        "Posición del pedal de gas (0..1) desde OutGauge. La forma"
        " ideal a la salida es una rampa monótona suave de 0 a 1;"
        " entradas a escalones que rebotan contra 1.0 indican gas"
        " agresivo que el eje trasero puede no aceptar. Mesetas"
        " largas en 1.0 marcan tramos a fondo; puedes medir 'tiempo"
        " a fondo' por vuelta para comparar estilos."
    ),
    "brake": (
        "Posición del pedal de freno (0..1) desde OutGauge. Una"
        " buena traza sube rápido a un pico alto (justo por debajo"
        " del bloqueo) y luego baja suave al girar (trail-braking)."
        " Liberaciones a escalones revelan modulación del pedal o"
        " ciclos de ABS; mesetas muy planas cerca de 1.0 significan"
        " que estás metiendo el freno en ABS o bloqueo."
    ),
    "clutch": (
        "Embrague (0..1). Solo relevante en salidas paradas y"
        " cambios. Una traza larga en parcial al lanzar es"
        " patinamiento de embrague (usado a propósito para gestionar"
        " el patinaje)."
    ),
    "input_steer": (
        "Mando de dirección (rad), positivo = izquierda, expresado"
        " como ángulo de giro de las ruedas: sigue a la media de los"
        " dos canales wheel_steer delanteros y su máximo es el tope de"
        " dirección del coche (20° en el FBM, 30° en el XFG), no el"
        " ángulo del volante que tienes en las manos. Trazas suaves y"
        " en un solo arco indican entrada bien juzgada; un patrón en"
        " 'sierra' de pequeñas inversiones muestra corrección excesiva"
        " o un chasis nervioso. La amplitud pico ligada al radio de"
        " curva apunta al balance de subviraje/sobreviraje."
    ),
    "steer_torque_nm": (
        "Par de dirección que actúa sobre las ruedas delanteras (N·m),"
        " tal como lo da OutSim. El force feedback de LFS es"
        " proporcional a él, pero no es el par en la columna ni en tu"
        " volante: un coche de calle llega aquí a 100–300 N·m. Cambios"
        " bruscos de signo delatan un latigazo del tren trasero; un par que deja de"
        " crecer, o cae, mientras añades giro en mitad de curva indica"
        " que las gomas delanteras están saturadas (subviraje)."
    ),
    "input_handbrake": (
        "Freno de mano (0..1). Solo se usa para giros de freno de"
        " mano, drift o rallycross. Un pico en carrera normal es"
        " casi siempre un error."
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
        "Aceleración longitudinal en ejes del coche (m/s²): la"
        " aceleración de OutSim (ejes del mundo) proyectada sobre el"
        " morro. Positiva = acelerando, negativa = frenando. Una buena"
        " traza de frenada muestra un escalón negativo nítido hasta"
        " el límite de fricción y se mantiene plana (deceleración"
        " constante) antes de bajar a 0 en el punto de giro."
        " Referencias: ~1 g de frenada = 9,81 m/s²; los slicks de"
        " carrera tiran de 1,5–2 g."
    ),
    "accel_lat_mps2": (
        "Aceleración lateral en ejes del coche (m/s²): la aceleración"
        " de OutSim (ejes del mundo) proyectada a lo ancho del coche."
        " Positiva = hacia la derecha del coche (curva a derechas),"
        " negativa = curva a izquierdas. Su pico absoluto en una curva"
        " equivale al agarre lateral realmente usado. Cruzada con"
        " accel_long_mps2 (diagrama g–g) revela cómo llenas la elipse"
        " de fricción — cuadrantes vacíos delatan zonas donde dejas"
        " agarre sin usar."
    ),
    "vel_long_mps": (
        "Componente hacia delante de la velocidad del coche (m/s), a"
        " partir de la velocidad de OutSim (ejes del mundo) y el rumbo."
        " Coincide con la velocidad sobre el suelo mientras el coche"
        " avanza hacia donde apunta; baja cuando desliza de lado y es"
        " negativa marcha atrás."
    ),
    "vel_lat_mps": (
        "Componente lateral de la velocidad del coche (m/s), positiva"
        " hacia la derecha. Casi cero en recta; unos pocos m/s en"
        " curva son deriva normal de la carrocería, valores grandes"
        " indican un derrape o un trompo."
    ),
    "accel_z": (
        "Aceleración vertical (m/s², + arriba) en ejes del mundo. Es"
        " la aceleración del movimiento del coche: no incluye la"
        " gravedad, así que ronda 0 en una pista lisa y llana. Los"
        " picos son baches, golpes de piano o aterrizajes tras una"
        " cresta; valores positivos sostenidos marcan una compresión"
        " (vaguada) y los negativos una cresta."
    ),
    "ang_vel_z": (
        "Velocidad de guiñada (rad/s) en torno al eje vertical: con qué"
        " rapidez gira el coche visto en planta; positiva = sentido"
        " antihorario visto desde arriba, es decir, girando a la"
        " izquierda. La expectativa pura de geometría es v / R"
        " (velocidad ÷ radio de curva); ver understeer_index para la"
        " desviación."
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
        "Velocidad de balanceo (rad/s) en torno al eje longitudinal del coche:"
        " la velocidad angular de OutSim proyectada sobre el morro."
        " Positiva = el lado derecho baja (el coche balancea hacia su"
        " derecha, como al entrar en una curva a izquierdas). Picos"
        " grandes en cambios rápidos de apoyo (chicanes) indican barras"
        " estabilizadoras o muelles blandos y transferencia lenta."
    ),
    "pitch_rate_rads": (
        "Velocidad de cabeceo (rad/s) en torno al eje transversal del coche: la"
        " velocidad angular de OutSim proyectada a lo ancho del coche."
        " Positiva = el morro sube. Pulsos negativos al pisar el freno"
        " (clavada del morro), positivos al acelerar (cuclillas). La"
        " magnitud escala con la fuerza de freno/gas dividida por la"
        " rigidez delantera/trasera; también sigue a la pista en"
        " crestas y vaguadas."
    ),
    "pitch": (
        "Ángulo de cabeceo del chasis (rad) en ejes del mundo, positivo"
        " = morro arriba. Es una actitud absoluta: contiene la"
        " pendiente de la pista (cuesta arriba lee positivo) además del"
        " hundimiento del morro en frenada (negativo) y el de la zaga al acelerar"
        " (positivo), así que en un circuito con desnivel la mayor"
        " parte de la traza es la pista. Para el movimiento propio de"
        " la carrocería usa rake_compression_m o"
        " chassis_pitch_per_long_g_rad_per_g."
    ),
    "roll": (
        "Ángulo de balanceo del chasis (rad) en ejes del mundo,"
        " positivo = lado derecho abajo. Es una actitud absoluta:"
        " contiene el peralte de la pista además del balanceo de la"
        " carrocería (una curva a izquierdas la balancea a la derecha:"
        " positivo). Para el balanceo propio de la carrocería sobre su"
        " suspensión usa chassis_roll_per_lat_g_rad_per_g o los cuatro"
        " canales susp_deflect."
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
        " abierta hace una vuelta más larga) y se queda en 0 durante"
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
        "Velocidad de guiñada medida (rad/s). Comparada con la teórica"
        " de coche neutro indica el balance: ver understeer_index."
    ),
    "yaw_rate_theoretical_rads": (
        "Velocidad de guiñada que tendría un coche perfectamente neutro"
        " a esta velocidad y ángulo de dirección (v · tan(δ) /"
        " batalla). La diferencia con la medida es lo que están"
        " entregando realmente los ejes delantero/trasero."
    ),
    "beta_deg": (
        "Ángulo de deriva de la carrocería (°): el ángulo entre hacia"
        " dónde apunta el coche y hacia dónde va realmente,"
        " atan2(v_lat, v_long) con la velocidad en ejes del coche."
        " Positivo = el coche se desplaza hacia su derecha, es decir,"
        " el morro apunta a la izquierda de la trayectoria (la actitud"
        " habitual en una curva rápida a izquierdas); negativo = lo"
        " simétrico (curva a derechas). Un par de grados es normal y"
        " en el límite aparecen hasta ~6°; un valor sostenido por"
        " encima de ~8° significa que el coche está derrapando y"
        " probablemente perdiendo tiempo, y un trompo recorre hasta"
        " ±180°. Sin definir (en blanco) por debajo de 2 m/s."
    ),
    "beta_rad": (
        "Ángulo de deriva de la carrocería en radianes:"
        " atan2(v_lat, v_long) con la velocidad en ejes del coche,"
        " positivo cuando el coche se desplaza hacia su derecha. Es"
        " el mismo canal que beta_deg; allí se explica cómo leerlo."
    ),
    "understeer_index": (
        "Parte de la guiñada de coche neutro que el coche no entrega:"
        " (yaw_teórica − yaw_medida) / |yaw_teórica|, medida en el"
        " sentido en que el coche gira realmente, así que se lee igual"
        " en curvas a izquierdas y a derechas. 0 = neutro; hacia +1 ="
        " subviraje (el delantero se va abierto; +1 = no rota nada);"
        " negativo = sobreviraje (el trasero rota más de lo que pide"
        " el volante); por debajo de −1 = el coche rota en contra de"
        " la dirección (contravolante). En blanco por debajo de 5 m/s"
        " y con menos de ~1° de dirección. La mayoría de coches se"
        " ponen a punto para subvirar a alta velocidad, así que espera"
        " valores positivos en curvas rápidas y fíjate en cómo cambia"
        " el nivel: entrada, mitad o salida diagnostican problemas"
        " distintos (geometría delantera, transferencia, diferencial)."
    ),
    "transfer_long_n_real": (
        "Transferencia longitudinal de carga medida (N): la carga que"
        " pasa del eje delantero al trasero, a partir de las cuatro"
        " cargas por rueda (parte estática delantera × total −"
        " delantera). Positiva en aceleración (la carga va atrás),"
        " negativa en frenada (la carga va adelante). Superponla con"
        " transfer_long_n_theoretical, que es la misma magnitud"
        " calculada como m · a_long · h_cg / batalla: una diferencia"
        " sostenida indica que la ficha del coche (masa, altura del"
        " CG, reparto de pesos) o el balance aerodinámico no son los"
        " que supone la fórmula."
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
        "Transferencia lateral de carga medida (N): la carga que pasa"
        " de las ruedas derechas a las izquierdas, (izquierda −"
        " derecha) / 2. Positiva en curvas a derechas (el lado"
        " izquierdo es el exterior), negativa a izquierdas. Superponla"
        " con transfer_lat_n_theoretical (m · a_lat · h_cg / vía). El"
        " reparto del total entre eje delantero y trasero depende de"
        " la rigidez al balanceo: sesgarla hacia delante añade"
        " transferencia delantera (más subviraje) y viceversa."
    ),
    "load_total_n": (
        "Suma de las cuatro cargas verticales (N). Debe rondar el"
        " peso del coche (m · g) más la carga aerodinámica. Bajadas"
        " breves por debajo del peso estático indican una rueda en"
        " el aire o descarga general al pasar una cresta."
    ),
    "load_front_frac": (
        "Fracción de la carga vertical total que soporta el eje"
        " delantero (0..1). Los valores estáticos en coches de calle"
        " rondan 0,55–0,60 (motor delantero) o 0,40–0,45 (motor"
        " trasero); los transitorios de frenada pueden empujarla"
        " por encima de 0,75."
    ),
    "load_left_frac": (
        "Fracción de la carga total en el lado izquierdo (0..1)."
        " Las curvas a derechas cargan el lado izquierdo; la"
        " magnitud depende del g lateral y de la altura del CG."
    ),
    "load_diag_fl_rr_frac": (
        "Carga diagonal: (FL + RR) / total. Diferencias respecto a"
        " 0,5 en curva estable indican peso cruzado en el chasis; en"
        " transitorio revela torsión del chasis (especialmente en"
        " pianos y crestas)."
    ),
    "brake_bias_front_real": (
        "Reparto real de frenada delantera bajo frenada"
        " (fuerza_freno_delantera / fuerza_freno_total). Si se"
        " separa del valor configurado, o el ABS está interviniendo"
        " en un eje o las ruedas de un eje se han bloqueado. Demasiado"
        " adelante = bloqueo delantero; demasiado atrás = bloqueo"
        " trasero y sobreviraje brusco."
    ),
    "ffb_load_ratio": (
        "Par de dirección como cociente respecto a un par de"
        " referencia (de 0 a 1 aproximadamente; los golpes de piano"
        " suben más). Si el coche tiene referencia"
        " (steer_torque_ref_nm en cars.json, p. ej. el par al que"
        " satura tu volante), 1,0 es ese par y el tiempo en 1,0 o por"
        " encima es saturación (clipping) del force feedback: baja la fuerza del"
        " FFB hasta que quepan los picos, porque el FFB saturado pierde"
        " información del tren delantero. Sin referencia se usa el"
        " percentil 99,5 de |par| de esta vuelta, así que 1,0 solo"
        " significa 'más o menos el par máximo de esta vuelta': mira la"
        " forma, no el nivel, y no compares vueltas con este canal."
    ),
    "steer_rate_rads": (
        "Velocidad de cambio del mando de dirección (rad/s en las"
        " ruedas, es decir, la velocidad del volante dividida por la"
        " relación de dirección). Picos altos son correcciones"
        " bruscas; un piloto fino muestra picos bajos y redondeados"
        " al girar."
    ),
    "throttle_rate_per_s": (
        "Rapidez con que se mueve el pedal del acelerador (recorrido"
        " de pedal por segundo): positiva mientras se pisa, negativa"
        " al levantar. 1/s equivale a todo el recorrido en un segundo;"
        " los picos positivos bruscos a la salida de curva son los"
        " golpes de gas que rompen la tracción."
    ),
    "brake_rate_per_s": (
        "Rapidez con que se mueve el pedal de freno (recorrido de"
        " pedal por segundo): positiva mientras sube la presión,"
        " negativa al soltar. La velocidad de suelta hacia la curva es"
        " la firma del trail-braking: lenta y constante es lo que"
        " mantiene cargado el tren delantero."
    ),
    "overlap_brake_throttle": (
        "1 mientras ambos pedales están pisados más de un 5 % a la"
        " vez: frenada con el pie izquierdo, o un pie perezoso."
        " Deliberado en algunos coches para asentar el tren trasero;"
        " si no, malgasta combustible y frenos."
    ),
    "steer_reversal_rate_hz": (
        "Inversiones de dirección por segundo, contadas en el último"
        " segundo. Una inversión es un cambio de sentido del volante"
        " seguido de al menos 0,5° de ángulo de rueda en el otro"
        " sentido, esté donde esté el volante: serrar en mitad de una"
        " curva cuenta, un giro de entrada limpio no. Valores altos"
        " sostenidos (>2 Hz) revelan 'pelearse' con el volante e"
        " inestabilidad a la salida; valores bajos y estables"
        " caracterizan una vuelta limpia y 'plantada'."
    ),
    "g_total_g": (
        "Magnitud total de la aceleración horizontal en g,"
        " sqrt(a_long²+a_lat²)/g. Es el"
        " número titular del diagrama g–g: cuánto se acerca el coche"
        " a la envolvente de agarre combinado en cada instante."
        " Valores sostenidos cerca del límite del neumático/aero"
        " indican que queda poco margen para dirección o gas."
    ),
    "susp_compression_front_avg_m": (
        "Compresión media de la suspensión delantera (m). Aproximación"
        " directa a la altura libre delantera; sube al frenar y con"
        " carga aerodinámica, baja en las crestas. La tendencia a lo"
        " largo de la vuelta delata riesgo de tocar fondo y la"
        " estabilidad de la plataforma aerodinámica."
    ),
    "susp_compression_rear_avg_m": (
        "Compresión media de la suspensión trasera (m). Misma idea"
        " que el canal delantero pero para la altura trasera; sube"
        " cuando la zaga se hunde al acelerar y con la carga"
        " aerodinámica, baja en crestas y al levantar el pie."
    ),
    "rake_compression_m": (
        "Compresión delantera menos trasera (m). Positivo ⇒ actitud"
        " 'morro abajo' (típica en entrada / frenada fuerte);"
        " negativo ⇒ 'cola abajo' (a tope de gas, mucha carga atrás)."
        " Los coches sensibles a la aero son muy exigentes en"
        " mantener esta traza dentro de un margen estrecho durante"
        " la curva."
    ),
    "slip_angle_balance_rad": (
        "Balance cinemático: media(|α_delantero|) −"
        " media(|α_trasero|) en rad. Positivo ⇒ los delanteros"
        " deslizan más (subviraje); negativo ⇒ el tren trasero"
        " desliza más (sobreviraje). Complementa understeer_index —"
        " éste es una lectura directa del ángulo de deriva, el otro"
        " se basa en la velocidad de guiñada."
    ),
    "brake_power_w": (
        "Potencia mecánica instantánea hacia los frenos (W) mientras"
        " el pedal está pisado: |suma de fuerzas longitudinales| ×"
        " velocidad sobre el suelo. Integrada por vuelta o por zona de"
        " frenada da"
        " un indicador fiable del calor y del desgaste de pastillas, y"
        " muestra dónde hay que ajustar reparto o refrigeración."
    ),
    "throttle_reversal_rate_hz": (
        "Inversiones del acelerador por segundo, contadas en el último"
        " segundo con la misma definición que steer_reversal_rate_hz:"
        " un cambio de sentido del pedal seguido de al menos un 2 % de"
        " recorrido en el otro sentido. Una rampa aplicada a escalones"
        " no es una inversión. Valores altos sostenidos indican"
        " conducir a golpecitos de gas, lo que descompensa el"
        " balance longitudinal y castiga los neumáticos motrices. Los"
        " pilotos limpios la mantienen baja salvo en gestiones"
        " puntuales de tracción."
    ),
    "coasting": (
        "Indicador booleano: throttle < 0,05 ∧ brake < 0,05 ∧"
        " velocidad sobre el suelo > 3 m/s. Marca las fases en que el"
        " coche rueda por inercia, sin gas ni freno, como al levantar"
        " el pie en mitad de curva — útil para estudiar el sobreviraje"
        " al levantar el pie y para cuantificar cuánta vuelta se pasa"
        " sin frenar ni acelerar."
    ),
    "trail_brake_intensity": (
        "brake × |input_steer|. Solo es distinto de cero cuando"
        " coinciden pedal y volante, es decir, en la entrada a"
        " curva con trail-braking. Picos más altos ⇒ más carga"
        " combinada en el tren delantero; compara por curva para"
        " equilibrar rotación de entrada y sobrecarga del eje"
        " delantero."
    ),
    "chassis_roll_per_lat_g_rad_per_g": (
        "Gradiente de balanceo en rad/g: cuánto balancea la carrocería"
        " sobre su suspensión por cada g de aceleración lateral. El"
        " balanceo sale de los recorridos de suspensión"
        " izquierda/derecha respecto al coche en reposo, así que el"
        " peralte de la pista no entra. Positivo = la carrocería"
        " balancea hacia el exterior de la curva, tanto a izquierdas"
        " como a derechas; un coche de calle da aproximadamente"
        " 0,03–0,10 rad/g (2–6°/g) y un monoplaza rígido mucho menos."
        " En blanco por debajo de ~0,2 g lateral. Indicador directo"
        " para barras estabilizadoras y muelles — un salto brusco en"
        " una fase de curva suele significar que la suspensión ha"
        " tocado tope o que la rueda interior se ha aliviado."
    ),
    "chassis_pitch_per_long_g_rad_per_g": (
        "Gradiente de cabeceo en rad/g: cuánto cabecea la carrocería"
        " sobre su suspensión por cada g de aceleración longitudinal."
        " El cabeceo sale de los recorridos de suspensión"
        " delante/detrás respecto al coche en reposo, así que la"
        " pendiente de la pista no entra. Positivo = hundimiento del"
        " morro al frenar y de la zaga al acelerar (el comportamiento"
        " normal); compara ambas fases para juzgar el anti-dive /"
        " anti-squat y los muelles de cada eje. En blanco por debajo"
        " de ~0,2 g longitudinal."
    ),
    "accel_x_road_mps2": (
        "Aceleración longitudinal (ejes del coche) corregida por la"
        " pendiente. Aísla lo que hacen realmente frenos y motor de la"
        " ayuda o penalización de la pendiente. Úsala en lugar de"
        " accel_long_mps2 para análisis de freno y motor en circuitos"
        " ondulados."
    ),
    "velocity_heading_rad": (
        "Rumbo de marcha del coche (rad): la dirección de su vector"
        " velocidad en el marco del mundo, atan2(vel_y, vel_x), es"
        " decir, antihorario desde +X del mundo (ojo: heading se mide"
        " desde +Y). En blanco por debajo de 1 m/s. Comparado con la"
        " dirección de la pista da yaw_misalign_rad; para el ángulo de"
        " deriva del propio coche mira beta_deg."
    ),
    "yaw_misalign_rad": (
        "Dirección de marcha menos la dirección de la línea de pista en"
        " la posición del coche (rad), acotada a ±π. Positivo = el coche"
        " se mueve hacia la izquierda de la dirección de la pista,"
        " negativo = hacia la derecha; pasa por cero al cruzar de un"
        " lado a otro de la calzada entre entrada, ápice y salida."
        " Describe la trazada, no la actitud del coche: el ángulo de"
        " deriva de la carrocería es beta_deg."
    ),
    # -------- Geometría de pista (racing_lines/<TRACK>_racing.csv) --------
    "track_node": (
        "Fila más cercana de la tabla de pista, contada desde el nodo"
        " de meta (fila 0); no es el identificador de nodo que usa LFS"
        " en sus archivos. Entero discreto; útil como clave de unión"
        " pero no como eje Y."
    ),
    "track_s_m": (
        "Distancia a lo largo de la línea de pista desde el nodo de"
        " meta (m), obtenida proyectando el coche sobre la línea:"
        " continua, 0 en el nodo de meta y la longitud de la vuelta"
        " justo antes de él. Ideal como eje X al comparar vueltas;"
        " coincide con indexed_distance_m con un margen de centímetros."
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
        "Curvatura con signo κ de la línea de pista en la posición del"
        " coche (1/m), interpolada entre nodos; + = curva a izquierdas,"
        " − = a derechas, ~0 = recta. Su recíproco da el radio local de"
        " la curva."
    ),
    "track_radius_m": (
        "Radio local de curva R = 1/|κ| (m), limitado a 1 000 km en"
        " recta. Menor radio = curva más cerrada. Acota la velocidad"
        " máxima de paso por curva vía v = sqrt(μ · g · R) para un"
        " agarre dado."
    ),
    "track_slope_pct": (
        "Pendiente de la pista (%) en la posición del coche: desnivel"
        " entre distancia horizontal a lo largo de la línea de pista."
        " Positivo = cuesta arriba. Se usa junto con accel_long_mps2"
        " para eliminar el efecto de la pendiente."
    ),
    "track_width_m": (
        "Ancho del corredor de conducción de la IA (m) en la posición"
        " del coche — el asfalto utilizable, interpolado entre nodos."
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
        "Testigo del control de tracción en el salpicadero. LFS lo"
        " enciende mientras el TC corta potencia y también lo deja"
        " encendido cuando el TC está desconectado, así que un testigo"
        " que no se apaga nunca significa 'TC desconectado', no 'TC"
        " actuando toda la vuelta'. Los destellos cortos son"
        " intervenciones: si son frecuentes, estás pidiendo más agarre"
        " longitudinal del que las gomas motrices pueden dar — levanta"
        " el gas a la salida o ablanda el diferencial. Siempre 0 en"
        " coches sin ese testigo."
    ),
    "dl_abs_active": (
        "Testigo del ABS en el salpicadero. LFS lo enciende mientras el"
        " ABS suelta presión de freno y también lo deja encendido"
        " cuando el ABS está desconectado, así que un testigo que no se"
        " apaga nunca significa 'ABS desconectado'. Los destellos cortos"
        " son intervenciones: si son frecuentes, la presión de freno"
        " supera el umbral de bloqueo de esas gomas — alivia o desplaza"
        " el reparto hacia el eje que satura. Siempre 0 en coches sin"
        " ese testigo."
    ),
    "dl_pit_limiter": "Limitador de la calle de boxes activado.",
    "dl_handbrake": "Aviso de freno de mano accionado.",
    "dl_shift_light": (
        "Luz de cambio encendida (motor cerca de su régimen óptimo de"
        " cambio). Compárala con la traza de rpm para revisar los"
        " puntos de cambio."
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
    "dl_oil_warn": "Aviso de aceite (presión baja o temperatura alta).",
    "dl_battery_warn": "Aviso de batería / alternador.",
    "dl_fullbeam": "Luces largas encendidas.",
    "dl_signal_l": "Intermitente izquierdo.",
    "dl_signal_r": "Intermitente derecho.",
}
_INTERP_BY_SUFFIX_ES: tuple[tuple[str, str], ...] = (
    (
        "_susp_deflect_m",
        (
            "Recorrido de suspensión en esta esquina (m). Positivo ="
            " comprimida respecto a la altura de reposo. Picos cortos"
            " son baches; compresiones sostenidas reflejan transferencia"
            " de carga estable. Mirar las cuatro esquinas a la vez revela"
            " balanceo, cabeceo y carga diagonal."
        ),
    ),
    (
        "_vertical_load_n",
        (
            "Carga vertical (N) sobre esta goma. Si toca 0, la rueda"
            " está en el aire (sin agarre). Un desequilibrio"
            " izquierda/derecha estable indica balanceo; uno"
            " delantero/trasero indica cabeceo."
        ),
    ),
    (
        "_slip_ratio",
        (
            "Deslizamiento longitudinal (slip ratio, adimensional). 0 = rodadura pura;"
            " positivo = tracción (la goma gira más rápido que el"
            " suelo), negativo = frenada (la goma gira más despacio)."
            " El pico de agarre longitudinal está en torno a |0,10–0,15|;"
            " valores sostenidos por encima significan que la goma está"
            " deslizando."
        ),
    ),
    (
        "_tan_slip_angle",
        (
            "tan(α), donde α es el ángulo de deriva de la goma — el"
            " ángulo entre la dirección a la que apunta la goma y su vector velocidad."
            " El pico de agarre lateral vive en torno a α ≈ 6–8°"
            " (tan ≈ 0,10–0,14). Más significa que la goma desliza"
            " lateralmente en vez de agarrar."
        ),
    ),
    (
        "_x_force_n",
        (
            "Fuerza de esta rueda sobre el coche hacia la derecha del"
            " coche (N), en ejes del coche, tal como la envía OutSim. En"
            " las ruedas traseras es la fuerza lateral de la goma; en"
            " una delantera girada mezcla fuerza lateral y longitudinal"
            " de la goma: usa los canales tyre_lat_force /"
            " tyre_long_force para leer el neumático."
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
            "Fuerza lateral generada por la huella de la goma (N),"
            " perpendicular al neumático: la fuerza de la rueda en ejes"
            " del coche rotada con el ángulo de dirección de esa rueda."
            " Positiva = hacia la derecha del neumático, así que su"
            " signo sigue al sentido de la curva. La saturación en una"
            " meseta plana es el máximo agarre lateral que puede"
            " entregar."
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
            "Velocidad angular de la rueda (rad/s). Multiplicada por el"
            " radio de la goma da la velocidad de rodadura; comparada"
            " con la velocidad del coche da el deslizamiento longitudinal."
        ),
    ),
    (
        "_lean_rel_road_rad",
        (
            "Caída de la rueda respecto al asfalto (rad): la caída"
            " dinámica, que es la que realmente ve la goma, y el dato"
            " clave para el agarre lateral de un neumático inclinado."
        ),
    ),
    (
        "_air_temp_c",
        (
            "Temperatura del aire interno de la goma (°C) según el"
            " modelo de LFS. Sube con la energía de entrada y es el"
            " indicador más estable del trabajo de la goma; una subida"
            " repentina señala maltrato (bloqueos, deslizamientos). Las"
            " temperaturas de carcasa y superficie no están disponibles"
            " por separado en OutSim/OutGauge."
        ),
    ),
    (
        "_slip_fraction",
        (
            "Fracción de la huella que está deslizando (0..1). Valores"
            " cerca de 1 indican que la goma está más allá de la zona"
            " lineal; muy útil para detectar el arrastre de la goma en el límite."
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
            "Ángulo de dirección de esta rueda (rad), positivo ="
            " izquierda, incluidas la convergencia y la geometría"
            " Ackermann (la rueda interior gira más que la exterior en"
            " curva cerrada). input_steer es la demanda media para las"
            " dos ruedas delanteras; las traseras solo muestran su"
            " convergencia estática."
        ),
    ),
    (
        "_susp_speed_mps",
        (
            "Velocidad del amortiguador (m/s). Positiva = compresión;"
            " negativa = extensión. El histograma de la pestaña"
            " Amortiguadores la divide en alta velocidad (baches y"
            " pianos) y baja velocidad (movimiento del chasis); un"
            " coche equilibrado tiene lóbulos de baja"
            " velocidad bien llenos y colas de alta velocidad breves y"
            " contenidas."
        ),
    ),
)
_INTERP_BY_PATTERN_ES: tuple[tuple[str, str], ...] = (
    (
        "friction_use_",
        (
            "Uso de la elipse de fricción de la goma = sqrt((F_long /"
            " (μ_long·Fz))² + (F_lat / (μ_lat·Fz))²), con la carga"
            " vertical medida de la rueda Fz (incluye la carga"
            " aerodinámica) y los coeficientes del neumático de la ficha"
            " del coche. En torno a 1,0 la huella está plenamente usada"
            " y no puedes añadir más fuerza lateral o longitudinal sin"
            " perder agarre en otro lado. Picos por encima de 1 indican"
            " que la goma dio más que el μ de la ficha (los valores por"
            " defecto son conservadores: calibra el coche) o un"
            " transitorio de carga. En blanco mientras la rueda está en"
            " el aire o lleva menos del 10 % de su carga estática. Si"
            " solo una rueda satura mientras las demás se quedan cortas,"
            " los reglajes están desequilibrados (estabilizadoras, altura, presiones,"
            " alineación)."
        ),
    ),
    (
        "tyre_work_w_",
        (
            "Potencia mecánica disipada por la goma (W) — la energía que"
            " se va a calor y desgaste. Intégrala por vuelta y reparte"
            " entre las cuatro gomas para ver cuál es la esquina más"
            " trabajada y la primera en degradarse."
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
        "Entradas del piloto: gas, freno, embrague, freno de mano,"
        " dirección y par de FFB. El indicador más limpio del"
        " estilo de conducción."
    ),
    "Chassis": (
        "Dinámica de chasis de OutSim: aceleración (m/s²), velocidad,"
        " velocidad angular (rad/s) y ángulos de actitud. OutSim envía"
        " los vectores en ejes del mundo (X este, Y norte, Z arriba);"
        " los canales longitudinal / lateral son esos vectores rotados"
        " con el rumbo."
    ),
    "Suspension": (
        "Estado por esquina de la suspensión: recorrido, carga"
        " vertical, velocidad del amortiguador y ángulo de"
        " dirección de la rueda."
    ),
    "Tyre": (
        "Comportamiento por esquina de la goma: deslizamiento longitudinal, ángulo"
        " de deriva, fuerzas longitudinal/lateral, temperatura"
        " interna e indicadores de contacto."
    ),
    "Aids": (
        "Máscara de bits ShowLights de OutGauge: estado de TC, ABS,"
        " limitador de boxes, intermitentes y testigos de aviso."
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
        "Geometría estática de pista muestreada en el nodo actual"
        " de la trazada: curvatura, radio, pendiente, ancho y"
        " desplazamiento lateral del coche dentro del corredor."
    ),
    "Context": (
        "Contexto de sesión grabado con cada muestra: coche, pista,"
        " ajustes de clima y viento, y lo último que InSim informó"
        " del coche observado (vueltas, parciales, penalizaciones). Se"
        " usa para filtrar y agrupar capturas más que para representarlo."
    ),
}
_FOCUS_BY_COLUMN_ES: dict[str, tuple[str, str]] = {
    "speed_ms": (
        "Ingeniero: compáralo con ground_speed_ms para localizar bloqueos"
        " (velocímetro bajo) y patinaje (velocímetro alto) antes de tocar"
        " el reparto de frenada o el diferencial.",
        "Piloto: un velocímetro que se hunde al frenar es una rueda"
        " bloqueada; uno que salta a la salida es patinaje.",
    ),
    "ground_speed_ms": (
        "Ingeniero: compara velocidad mínima y de salida por vuelta y"
        " sector para separar pérdidas por trazada y por potencia.",
        "Piloto: prioriza conservar velocidad de entrada sin retrasar"
        " la apertura de gas en el ápice.",
    ),
    "throttle": (
        "Ingeniero: mide suavidad de gas y tiempo a fondo; picos suelen"
        " correlacionar con falta de tracción.",
        "Piloto: construye una rampa limpia de gas en salida, evita golpecitos repetidos.",
    ),
    "brake": (
        "Ingeniero: revisa mordida inicial, velocidad de liberación y"
        " consistencia para ajustar reparto y mapa de freno.",
        "Piloto: frena fuerte al inicio y suelta de forma progresiva al empezar el giro.",
    ),
    "input_steer": (
        "Ingeniero: oscilaciones de dirección apuntan a inestabilidad"
        " o exceso de sensibilidad del tren delantero.",
        "Piloto: reduce microcorrecciones; un arco claro suele ser más"
        " rápido que varias correcciones pequeñas.",
    ),
    "steer_torque_nm": (
        "Ingeniero: mira dónde el par deja de crecer con el ángulo de"
        " dirección; ahí se queda sin agarre el tren delantero.",
        "Piloto: si el volante se queda 'muerto' en ápice, pide menos"
        " ángulo y reequilibra la entrada.",
    ),
    "accel_long_mps2": (
        "Ingeniero: compara el pico de deceleración y el momento en que"
        " se suelta el freno para evaluar la frenada.",
        "Piloto: maximiza frenada en recta y libera progresivamente al añadir dirección.",
    ),
    "accel_lat_mps2": (
        "Ingeniero: usa pico de g lateral por curva para detectar dónde"
        " no se está explotando el agarre.",
        "Piloto: busca picos de g lateral repetibles sin arrastrar velocidad en mitad de curva.",
    ),
    "understeer_index": (
        "Ingeniero: localiza picos por fase de curva para decidir si"
        " tocar geometría delantera, apoyo trasero o diferencial.",
        "Piloto: picos positivos piden esperar rotación; negativos piden suavizar gas/dirección.",
    ),
    "brake_bias_front_real": (
        "Ingeniero: sigue cómo varía el reparto bajo carga para validar los reglajes y la actuación del ABS.",
        "Piloto: si el eje trasero se mueve en entrada, adelanta un"
        " poco; si bloquea delante, atrasa.",
    ),
}
