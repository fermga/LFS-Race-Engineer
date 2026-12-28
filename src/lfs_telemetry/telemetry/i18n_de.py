"""German channel labels, descriptions, interpretations and coaching notes."""

from .channel_catalogue import ChannelCatalogue, ChannelHelp

DE = ChannelCatalogue(
    groups={
        "Driver": "Fahrer",
        "Vehicle": "Fahrzeug",
        "Engine": "Motor",
        "Chassis": "Chassis",
        "Suspension": "Federung",
        "Tyre": "Reifen",
        "Derived": "Berechnete Kanäle",
        "Track": "Strecke",
        "Aids": "Fahrhilfen",
        "Context": "Kontext",
        "Lap": "Runde",
        "Other": "Sonstige",
    },
    labels={
        "Time": "Zeit",
        "Lap distance (driven)": "Gefahrene Rundendistanz",
        "Track position": "Streckenposition",
        "Speed": "Geschwindigkeit",
        "Ground speed": "Geschwindigkeit über Grund",
        "RPM": "RPM",
        "Gear": "Gang",
        "Gear (raw)": "Gang (Rohwert)",
        "Gear label": "Ganganzeige",
        "Fuel": "Kraftstoff",
        "Turbo": "Turbo",
        "Engine temp": "Motortemperatur",
        "Oil temp": "Öltemperatur",
        "Oil pressure": "Öldruck",
        "Engine speed (OutSim)": "Motordrehzahl (OutSim)",
        "Max torque at revs": "Max. Drehmoment bei aktueller Drehzahl",
        "Throttle": "Gas",
        "Brake": "Bremse",
        "Clutch": "Kupplung",
        "Throttle (OutSim)": "Gas (OutSim)",
        "Brake (OutSim)": "Bremse (OutSim)",
        "Clutch (OutSim)": "Kupplung (OutSim)",
        "Steer (raw)": "Lenkung (Rohwert)",
        "Handbrake": "Handbremse",
        "Steer Torque": "Lenkmoment",
        "Ang. vel. X (world)": "Winkelgeschw. X (Welt)",
        "Ang. vel. Y (world)": "Winkelgeschw. Y (Welt)",
        "Roll rate": "Wankrate",
        "Pitch rate": "Nickrate",
        "Yaw rate": "Gierrate",
        "Heading": "Kurswinkel",
        "Pitch": "Nicken",
        "Roll": "Wanken",
        "Accel. X (world)": "Beschl. X (Welt)",
        "Accel. Y (world)": "Beschl. Y (Welt)",
        "Long. accel": "Längsbeschleunigung",
        "Lat. accel": "Querbeschleunigung",
        "Vert. accel": "Vertikalbeschleunigung",
        "Vel. X (world)": "Geschw. X (Welt)",
        "Vel. Y (world)": "Geschw. Y (Welt)",
        "Vel. Z": "Geschw. Z",
        "Long. velocity": "Längsgeschwindigkeit",
        "Lat. velocity": "Quergeschwindigkeit",
        "Pos. X": "Pos. X",
        "Pos. Y": "Pos. Y",
        "Pos. Z": "Pos. Z",
        "Yaw rate (th)": "Gierrate (theor.)",
        "Understeer idx": "Untersteuerindex",
        "Sideslip β": "Schwimmwinkel β",
        "Sideslip β (rad)": "Schwimmwinkel β (rad)",
        "Long. transfer": "Längslastverlagerung",
        "Lat. transfer": "Querlastverlagerung",
        "Long. transfer (th)": "Längslastverlagerung (theor.)",
        "Lat. transfer (th)": "Querlastverlagerung (theor.)",
        "Total load": "Gesamtlast",
        "Front load frac": "Lastanteil vorn",
        "Left load frac": "Lastanteil links",
        "Diag FL/RR frac": "Lastanteil FL/RR",
        "Brake bias front": "Bremsanteil vorn",
        "FFB load": "FFB-Last",
        "Steer rate": "Lenkgeschwindigkeit",
        "Steer reversals": "Lenkrichtungswechsel",
        "Throttle rate": "Gasänderungsrate",
        "Brake rate": "Bremsänderungsrate",
        "Brake/throttle overlap": "Bremse und Gas gleichzeitig",
        "g-force total": "Gesamtbeschleunigung",
        "Front compression": "Einfederung vorn",
        "Rear compression": "Einfederung hinten",
        "Rake (Δ compression)": "Anstellung (Δ Einfederung)",
        "Slip balance (F−R)": "Schlupfdifferenz (vorn−hinten)",
        "Brake power": "Bremsleistung",
        "Throttle reversals": "Richtungswechsel am Gaspedal",
        "Coasting": "Rollen",
        "Trail-brake intensity": "Bremsen beim Einlenken",
        "Roll compliance": "Wanknachgiebigkeit",
        "Pitch compliance": "Nicknachgiebigkeit",
        "Long. accel (road)": "Längsbeschl. auf der Fahrbahn",
        "Course": "Bewegungsrichtung",
        "Course vs track": "Fahrtrichtung zur Strecke",
        "Track node": "Streckenknoten",
        "Track s": "Streckenkoordinate s",
        "Track elevation": "Streckenhöhe",
        "Track heading": "Streckenrichtung",
        "Track curvature": "Streckenkrümmung",
        "Track radius": "Kurvenradius",
        "Track slope": "Streckenneigung",
        "Track width": "Streckenbreite",
        "Lateral offset": "Seitlicher Versatz",
        "Segment id": "Segment-ID",
        "Segment kind": "Segmenttyp",
        "Dash lights (fitted)": "Vorhandene Kontrollleuchten",
        "Dash lights (lit)": "Aktive Kontrollleuchten",
        "TC lamp": "TC-Leuchte",
        "ABS lamp": "ABS-Leuchte",
        "Handbrake on": "Handbremse angezogen",
        "Pit limiter": "Boxenlimiter",
        "Oil warning": "Ölwarnung",
        "Battery warn": "Batteriewarnung",
        "Indicator L": "Blinker links",
        "Indicator R": "Blinker rechts",
        "Full beam": "Fernlicht",
        "Shift light": "Schaltblitz",
        "Car": "Fahrzeug",
        "OutGauge flags": "OutGauge-Flags",
        "OutGauge PLID": "OutGauge-PLID",
        "Track": "Strecke",
        "Weather": "Wetter",
        "Wind": "Wind",
        "Viewed PLID": "PLID im Bild",
        "Viewed car": "Fahrzeug im Bild",
        "Session type": "Sitzungstyp",
        "Race laps (code)": "Rennrunden (Code)",
        "Qualifying length": "Qualifying-Dauer",
        "LFS version": "LFS-Version",
        "Laps completed": "Absolvierte Runden",
        "Last lap time": "Letzte Rundenzeit",
        "Last split 1": "Letzte Zwischenzeit 1",
        "Last split 2": "Letzte Zwischenzeit 2",
        "Last split 3": "Letzte Zwischenzeit 3",
        "Last HLVC code": "Letzter HLVC-Code",
        "Last HLVC": "Letzte HLVC-Meldung",
        "Last HLVC speed": "Letzte HLVC-Geschwindigkeit",
        "Handicap mass": "Zusatzgewicht",
        "Intake restriction": "Ansaugdrosselung",
        "Tyre compounds": "Reifenmischungen",
        "Object hits": "Objektkontakte",
        "Pit stops": "Boxenstopps",
        "Session number": "Sitzungsnummer",
        "Susp. travel": "Federweg",
        "Vert. load": "Radlast",
        "Slip ratio": "Längsschlupf",
        "tan(α)": "tan(α)",
        "Force X (car)": "Kraft X (Fahrzeug)",
        "Force Y (car)": "Kraft Y (Fahrzeug)",
        "Tyre long. force": "Reifenlängskraft",
        "Tyre lat. force": "Reifenseitenkraft",
        "Wheel ω": "Raddrehgeschw. ω",
        "Camber rel.": "Relativer Sturz",
        "Tyre air temp": "Reifenlufttemperatur",
        "Slip frac": "Schlupfanteil",
        "Touching": "Bodenkontakt",
        "Wheel steer": "Radlenkwinkel",
        "Friction use": "Haftungsausnutzung",
        "Tyre work": "Reifenarbeit",
        "Susp. speed": "Dämpfergeschwindigkeit",
        "Lockup": "Blockieren",
        "Wheelspin": "Durchdrehen",
        "Sliding": "Rutschen",
    },
    descriptions={
        "LFS clock of the sample": "LFS-Zeitstempel des Messpunkts",
        "Distance the car has travelled since the start/finish line": "Seit der Start- und Ziellinie zurückgelegte Strecke",
        "Position on the track ruler; wraps to 0 once per lap": "Position auf der Streckenskala mit Rücksprung auf null pro Runde",
        "Speedometer (from wheel rotation): drops under lock-up, overshoots under wheelspin": (
            "Tachowert aus der Raddrehzahl. Er fällt bei blockierenden Rädern ab und ist bei "
            "durchdrehenden Rädern zu hoch"
        ),
        "Speed over the ground: magnitude of the OutSim velocity vector": "Geschwindigkeit über Grund als Betrag des OutSim-Geschwindigkeitsvektors",
        "Engine speed": "Motordrehzahl",
        "Canonical LFS gear (-1=R, 0=N, 1..N=forward)": "Gang im LFS-Format (−1 = R, 0 = N, 1..N = Vorwärtsgänge)",
        "OutGauge gear byte: 0=R, 1=N, 2=1st (see gear_lfs)": "Gangbyte aus OutGauge (0 = R, 1 = N, 2 = 1. Gang, siehe gear_lfs)",
        "Gear as text: R, N, 1, 2, ...": "Gang als Text (R, N, 1, 2 …)",
        "Fuel level (0..1)": "Tankfüllstand (0 bis 1)",
        "Turbo boost": "Ladedruck",
        "Always 0 in LFS. No usable OutGauge reading": "In LFS immer 0. Kein verwertbarer Messwert aus OutGauge",
        "Engine angular velocity (rpm × 2π/60)": "Winkelgeschwindigkeit des Motors (rpm × 2π/60)",
        "Engine torque available at full throttle at the current revs": "Bei aktueller Drehzahl unter Vollgas verfügbares Motordrehmoment",
        "Throttle pedal (0..1)": "Gaspedal (0 bis 1)",
        "Brake pedal (0..1)": "Bremspedal (0 bis 1)",
        "Clutch pedal (0..1)": "Kupplungspedal (0 bis 1)",
        "Throttle input from OutSim (0..1)": "Gasstellung aus OutSim (0 bis 1)",
        "Brake input from OutSim (0..1)": "Bremsstellung aus OutSim (0 bis 1)",
        "Clutch input from OutSim (0..1)": "Kupplungsstellung aus OutSim (0 bis 1)",
        "Steering input as road-wheel angle (+ = left); not the steering-wheel angle": (
            "Angeforderter Lenkwinkel an den Rädern (+ nach links), unabhängig vom Lenkradwinkel"
        ),
        "Handbrake input (0..1)": "Handbremsstellung (0 bis 1)",
        "Steering torque on the front wheels (LFS force feedback is proportional to it)": (
            "Lenkmoment an den Vorderrädern, zu dem das Force Feedback in LFS proportional ist"
        ),
        "World X (east) component of the angular velocity; not a roll or pitch rate": (
            "Winkelgeschwindigkeit um die feste X-Achse (Osten), unabhängig von der Ausrichtung "
            "des Autos"
        ),
        "World Y (north) component of the angular velocity; not a roll or pitch rate": (
            "Winkelgeschwindigkeit um die feste Y-Achse (Norden), unabhängig von der Ausrichtung "
            "des Autos"
        ),
        "+ = anticlockwise from above (turning left)": "+ gegen den Uhrzeigersinn von oben gesehen (Linkskurve)",
        "Car frame: rotation about the car's nose (+ = right side going down)": "Drehung um die Fahrzeuglängsachse (+ bei absinkender rechter Seite)",
        "Car frame: rotation about the car's lateral axis (+ = nose going up)": "Drehung um die Fahrzeugquerachse (+ bei steigender Front)",
        "Anticlockwise from above; 0 = nose along world +Y": (
            "Von oben gegen den Uhrzeigersinn. 0 bei Fahrzeugfront in Richtung der festen +Y-Achse"
        ),
        "+ = nose up; includes the road gradient": "+ bei angehobener Front, einschließlich Fahrbahnsteigung",
        "+ = right side down; includes the road banking": "+ bei abgesenkter rechter Seite, einschließlich Fahrbahnquerneigung",
        "World X (east) component; not the car's longitudinal axis": (
            "Komponente entlang der festen X-Achse (Osten), unabhängig von der Fahrzeuglängsachse"
        ),
        "World Y (north) component; not the car's lateral axis": (
            "Komponente entlang der festen Y-Achse (Norden), unabhängig von der Fahrzeugquerachse"
        ),
        "World Z, + = up (gravity not included)": "Feste Z-Achse, + nach oben, ohne Erdbeschleunigung",
        "Longitudinal acceleration, positive towards the front of the car": "Längsbeschleunigung, positiv nach vorn",
        "Car frame: +right": "In Fahrzeugachsen, + nach rechts",
        "World X (east) velocity": "Geschwindigkeit entlang der festen X-Achse (Osten)",
        "World Y (north) velocity": "Geschwindigkeit entlang der festen Y-Achse (Norden)",
        "World Z (up) velocity": "Geschwindigkeit entlang der festen Z-Achse (oben)",
        "Car frame: +forward": "In Fahrzeugachsen, + nach vorn",
        "Car frame: +right (sideways motion)": "Seitliche Bewegung in Fahrzeugachsen, + nach rechts",
        "World X (east) position": "Position auf der festen X-Achse (Osten)",
        "World Y (north) position": "Position auf der festen Y-Achse (Norden)",
        "World Z (up) position": "Position auf der festen Z-Achse (oben)",
        "Body yaw rate (z)": "Gierrate des Aufbaus (z)",
        "Neutral-steer yaw rate from steered angle": "Gierrate bei neutralem Fahrverhalten aus dem Lenkwinkel",
        "Missing share of the neutral-steer yaw rate: + understeer, − oversteer": "Fehlender Anteil der neutralen Gierrate (+ Untersteuern, − Übersteuern)",
        "atan2(v_lat, v_long); + = moving towards the car's right; NaN below 2 m/s": (
            "atan2(v_lat, v_long), + bei Bewegung nach rechts im Fahrzeug, NaN unter 2 m/s"
        ),
        "Load moved front → rear, from the wheel loads (+accel, −brake)": (
            "Lastverlagerung vorn → hinten aus den Radlasten (+ Beschleunigen, − Bremsen)"
        ),
        "Load moved right → left, from the wheel loads (+ in right-handers)": "Lastverlagerung rechts → links aus den Radlasten (+ in Rechtskurven)",
        "Load moved front → rear, rigid-body estimate m·a_long·h/L": "Lastverlagerung vorn → hinten nach dem Starrkörpermodell (m·a_long·h/L)",
        "Load moved right → left, rigid-body estimate m·a_lat·h/track": (
            "Lastverlagerung rechts → links nach dem Starrkörpermodell (m·a_lat·h/Spurweite)"
        ),
        "Sum of vertical loads": "Summe der Radlasten",
        "Front axle share of the total load": "Anteil der Vorderachse an der Gesamtlast",
        "Left side share of the total load": "Anteil der linken Seite an der Gesamtlast",
        "FL + RR share of the total load (cross weight)": "Anteil der Diagonale FL + RR an der Gesamtlast",
        "Front share of net longitudinal tyre force with brake input above 5 %": (
            "Anteil der Vorderachse an der resultierenden Reifenlängskraft bei mehr als 5 % "
            "Bremspedalweg"
        ),
        "Absolute steering torque divided by the reference torque": "Betrag des Lenkmoments geteilt durch das Referenzmoment",
        "d(input_steer)/dt": "d(input_steer)/dt",
        "Steering direction changes of at least 0.5° (road wheels) per second": "Lenkrichtungswechsel um mindestens 0,5° an den Rädern pro Sekunde",
        "d(throttle)/dt": "d(throttle)/dt",
        "d(brake)/dt": "d(brake)/dt",
        "throttle>0.05 ∧ brake>0.05 at the same time": "Gleichzeitig throttle>0,05 ∧ brake>0,05",
        "sqrt(a_long²+a_lat²)/g; friction-circle headline magnitude": "sqrt(a_long²+a_lat²)/g, Gesamtbetrag im Reibkreis",
        "Mean front-axle suspension compression": "Mittlere Einfederung der Vorderachse",
        "Mean rear-axle suspension compression": "Mittlere Einfederung der Hinterachse",
        "Mean front suspension compression minus mean rear compression": "Mittlere Einfederung vorn minus mittlere Einfederung hinten",
        "Mean |tan(α)| at the front minus the rear. Small-angle approximation": "Mittlerer Betrag von tan(α) vorn minus hinten. Näherung für kleine Winkel",
        "Estimated braking power from net longitudinal tyre force and speed": (
            "Geschätzte Bremsleistung aus resultierender Reifenlängskraft und Geschwindigkeit"
        ),
        "Throttle direction changes of at least 2 % of travel per second": "Richtungswechsel am Gaspedal um mindestens 2 % des Pedalwegs pro Sekunde",
        "throttle<0.05 ∧ brake<0.05 ∧ ground speed>3 m/s": "throttle<0,05 ∧ brake<0,05 ∧ Geschwindigkeit über Grund>3 m/s",
        "brake × |input_steer| combines brake and steering inputs": "brake × |input_steer| kombiniert Bremspedalstellung und Lenkwinkel",
        "Suspension roll per g of lateral acceleration (+ = rolls away from the corner)": "Wankwinkel der Federung pro g Querbeschleunigung (+ nach außen)",
        "Suspension pitch per g of longitudinal acceleration (+ = dive / squat)": (
            "Nickwinkel der Federung pro g Längsbeschleunigung (+ beim Eintauchen vorn oder hinten)"
        ),
        "Longitudinal acceleration corrected for the slope of the track": (
            "Um die Streckenneigung korrigierte Längsbeschleunigung"
        ),
        "Direction of travel, atan2(vel_y, vel_x): anticlockwise from world +X": (
            "Bewegungsrichtung, atan2(vel_y, vel_x), von der festen +X-Achse gegen den "
            "Uhrzeigersinn"
        ),
        "Direction of travel minus track direction (+ = heading to the track's left)": "Bewegungsrichtung abzüglich Streckenrichtung (+ zum linken Streckenrand)",
        "Nearest row of the track table (0 = finish node)": "Nächste Zeile der Streckentabelle (0 = Zielknoten)",
        "Distance along the track line from the finish node": "Strecke entlang der Referenzlinie ab dem Zielknoten",
        "Height of the track line, interpolated": "Interpolierte Höhe der Referenzlinie",
        "Direction of the track line, interpolated": "Interpolierte Richtung der Referenzlinie",
        "+left, -right": "+ nach links, − nach rechts",
        "1/|curvature|, capped at 1e6 m": "1/|Krümmung|, begrenzt auf 1e6 m",
        "100 · rise / horizontal run": "100 · Höhenunterschied / horizontale Strecke",
        "Width of the drive corridor, interpolated": "Interpolierte Breite des befahrbaren Korridors",
        "Signed distance to the track line, + = right": "Abstand zur Referenzlinie mit Vorzeichen, + rechts",
        "Geometry segment index": "Index des Geometrieabschnitts",
        "straight, left or right": "Gerade, Links- oder Rechtskurve",
        "OutGauge DashLights: lamps this dashboard has (DL_x bit mask)": "Vorhandene Kontrollleuchten laut OutGauge DashLights (Bitmaske DL_x)",
        "OutGauge ShowLights: lamps currently on (DL_x bit mask)": "Aktive Kontrollleuchten laut OutGauge ShowLights (Bitmaske DL_x)",
        "Lit while traction control intervenes, and all the time when it is switched off": (
            "Leuchtet bei Eingriff der Traktionskontrolle und dauerhaft bei deaktiviertem System"
        ),
        "Lit while ABS intervenes, and all the time when it is switched off": "Leuchtet bei Eingriff des ABS und dauerhaft bei deaktiviertem System",
        "Handbrake lamp lit": "Handbremsleuchte an",
        "Pit speed limiter lamp lit": "Leuchte des Boxenlimiters an",
        "Oil pressure warning lamp lit": "Öldruckwarnleuchte an",
        "Battery warning lamp lit": "Batteriewarnleuchte an",
        "Left turn signal lit": "Linker Blinker an",
        "Right turn signal lit": "Rechter Blinker an",
        "Full beam lamp lit": "Fernlichtkontrollleuchte an",
        "Shift light lit": "Schaltblitz an",
        "Car code from OutGauge (e.g. XFG, or a mod's id)": "Fahrzeugcode aus OutGauge (z. B. XFG oder Mod-ID)",
        "OG_x bits: keys held, display units": "OG_x-Bits für gedrückte Tasten und Anzeigeeinheiten",
        "Player id of the car OutGauge reports": "Spieler-ID des von OutGauge gemeldeten Fahrzeugs",
        "Track code from InSim (e.g. BL1)": "Streckencode aus InSim (z. B. BL1)",
        "InSim weather index of the track (0, 1, 2...)": "Wetterindex der Strecke aus InSim (0, 1, 2 …)",
        "InSim wind setting: 0 = off, 1 = weak, 2 = strong": "Windeinstellung aus InSim (0 = aus, 1 = schwach, 2 = stark)",
        "InSim player id of the viewed car": "InSim-Spieler-ID des angezeigten Fahrzeugs",
        "Car of the viewed player": "Fahrzeug des gezeigten Fahrers",
        "InSim RaceInProg: 0 = no race, 1 = race, 2 = qualifying": "InSim RaceInProg (0 = kein Rennen, 1 = Rennen, 2 = Qualifying)",
        (
            "InSim RaceLaps codes. 0 = practice, 1–99 = lap count, 100–190 = 100–1000 laps "
            "in steps of 10, 191–238 = 1–48 hours, 255 = timing off"
        ): (
            "InSim-RaceLaps-Codes. 0 = Training, 1–99 = Rundenzahl, 100–190 = 100–1000 "
            "Runden in Zehnerschritten, 191–238 = 1–48 Stunden, 255 = Zeitnahme aus"
        ),
        "InSim QualMins (0 in a race)": "InSim QualMins (0 im Rennen)",
        "LFS version reported by InSim": "Von InSim gemeldete LFS-Version",
        "Laps completed by the viewed car": "Absolvierte Runden des angezeigten Fahrzeugs",
        "Last lap time from InSim": "Letzte Rundenzeit aus InSim",
        "Last split 1 time from InSim": "Letzte Zeit am 1. Messpunkt aus InSim",
        "Last split 2 time from InSim": "Letzte Zeit am 2. Messpunkt aus InSim",
        "Last split 3 time from InSim": "Letzte Zeit am 3. Messpunkt aus InSim",
        "Last hot-lap violation: 0 ground, 1 wall, 4 speeding, 5 out of bounds": (
            "Letzter Hotlap-Verstoß (0 = Boden, 1 = Mauer, 4 = zu schnell, 5 = außerhalb der "
            "Grenzen)"
        ),
        "Last hot-lap violation, as text": "Letzter Hotlap-Verstoß als Text",
        "Car speed at the last hot-lap violation": "Geschwindigkeit beim letzten Hotlap-Verstoß",
        "Added mass handicap": "Zusatzgewicht als Handicap",
        "Intake restriction handicap": "Ansaugdrosselung als Handicap",
        "InSim compound codes, rear-left|rear-right|front-left|front-right": (
            "InSim-Mischungscodes in der Reihenfolge hinten links|hinten rechts|vorn links|vorn "
            "rechts"
        ),
        "Object hits counted so far in the capture": "Seit Aufnahmebeginn gezählte Objektkontakte",
        "Pit stops counted so far in the capture": "Seit Aufnahmebeginn gezählte Boxenstopps",
        "Session counter. A race restart or InSim reconnection starts a new lap sequence": (
            "Sitzungszähler. Ein Rennneustart oder eine erneute InSim-Verbindung beginnt "
            "eine neue Rundenfolge"
        ),
        "Compression from unloaded": "Einfederung gegenüber der unbelasteten Federung",
        "Load perpendicular to the surface": "Last senkrecht zur Oberfläche",
        "Longitudinal slip (+drive, -brake)": "Längsschlupf (+ Antrieb, − Bremsen)",
        "Tangent of the tyre slip angle": "Tangens des Reifenschräglaufwinkels",
        "Wheel force towards the car's right (car axes)": "Radkraft nach rechts in Fahrzeugachsen",
        "Wheel force forwards (car axes)": "Radkraft nach vorn in Fahrzeugachsen",
        "Wheel angular velocity": "Winkelgeschwindigkeit des Rades",
        "Wheel lean relative to the road": "Radneigung gegenüber der Fahrbahn",
        "Temperature of the air inside the tyre": "Lufttemperatur im Reifen",
        "Sliding contact fraction": "Gleitender Anteil der Reifenaufstandsfläche",
        "1 = the tyre touches the ground": "1 bei Bodenkontakt des Reifens",
        "Steer angle incl. Ackermann and toe (+ left)": "Lenkwinkel einschließlich Ackermann-Geometrie und Spur (+ links)",
        "Force along the tyre's rolling direction (+drive, -brake)": "Kraft in Rollrichtung des Reifens (+ Antrieb, − Bremsen)",
        "Force across the tyre (+ = towards its right)": "Kraft quer zum Reifen (+ zu seiner rechten Seite)",
        "Share of the tyre's friction ellipse in use (tyre μ × measured load); NaN when unloaded": (
            "Ausgenutzter Anteil der Reibellipse (Reifen-μ × gemessene Radlast), NaN bei "
            "entlastetem Rad"
        ),
        "Estimated power loss from tyre slip": "Geschätzte Verlustleistung durch Reifenschlupf",
        "Damper velocity (>0 bump, <0 rebound)": "Dämpfergeschwindigkeit (>0 Druckstufe, <0 Zugstufe)",
        "Lock-up detected from negative slip and sliding contact": (
            "Blockieren anhand von negativem Längsschlupf und gleitender Aufstandsfläche erkannt"
        ),
        "Wheelspin detected from positive slip and sliding contact": (
            "Durchdrehen anhand von positivem Längsschlupf und gleitender Aufstandsfläche erkannt"
        ),
        "Lateral slide detected from slip angle and sliding contact": (
            "Seitliches Rutschen anhand von Schräglaufwinkel und gleitender Aufstandsfläche erkannt"
        ),
    },
    headings={
        "Engineer focus": "Ingenieurssicht",
        "Driver focus": "Fahrersicht",
        "How to read it": "Interpretation",
    },
    explanations=ChannelHelp(
        columns={
            "speed_ms": (
                "Tachogeschwindigkeit aus OutGauge in m/s. Sie folgt der Raddrehzahl und kann "
                "bei blockierenden Rädern zu niedrig oder bei durchdrehenden Rädern zu hoch "
                "ausfallen. Nutze zum Rundenvergleich ground_speed_ms, sofern verfügbar."
            ),
            "ground_speed_ms": (
                "Geschwindigkeit aus dem OutSim-Vektor einschließlich der "
                "Vertikalgeschwindigkeit, sofern verfügbar. Vergleiche das Minimum und das "
                "Tempo an einem festen Punkt am Ausgang. Mehr Tempo am Scheitelpunkt kann am "
                "Ausgang Zeit kosten. Prüfe bei Abweichungen von speed_ms den Radschlupf."
            ),
            "rpm": (
                "Motordrehzahl in U/min aus OutGauge. Ein Plateau an der Drehzahlgrenze kann auf Zeit "
                "im Begrenzer hindeuten. Vergleiche auf derselben Geraden den Drehzahlabfall beim "
                "Hochschalten mit der Zeit, bis das Auto wieder beschleunigt."
            ),
            "gear_lfs": (
                "Umgerechneter OutGauge-Gang mit −1 für den Rückwärtsgang, 0 für Leerlauf und 1 "
                "aufwärts für die Vorwärtsgänge. Vergleiche das Herunterschalten mit dem Lösen "
                "der Bremse, der Drehzahl und dem Schlupf der Antriebsräder."
            ),
            "fuel": (
                "OutGauge meldet den Tankfüllstand als Anteil von 0 bis 1. Vergleiche zwei "
                "Messwerte im Abstand einer vollen Runde, um den Verbrauch zu schätzen. Ein "
                "plötzlicher Anstieg beim Boxenstopp deutet auf Nachtanken hin. Lass diese "
                "Runde beim Mittelwert aus."
            ),
            "eng_temp_c": (
                "LFS sendet im OutGauge-Feld EngTemp immer 0. Der Kanal liefert keine Angaben "
                "zur Motortemperatur oder zu einer möglichen Überhitzung."
            ),
            "oil_temp_c": (
                "LFS sendet im OutGauge-Feld OilTemp immer 0. Die Öltemperatur ist nicht verfügbar."
            ),
            "oil_pressure_bar": (
                "LFS sendet im OutGauge-Feld OilPressure immer 0. Die Warnleuchte findest du "
                "unter dl_oil_warn. Ein Druckmesswert steht hier nicht zur Verfügung."
            ),
            "gear": (
                "Unverändertes Gangbyte aus OutGauge (0 = Rückwärtsgang, 1 = Leerlauf, 2 = erster "
                "Gang usw.). Für Diagramme und Vergleiche nutze gear_lfs (−1 = R, 0 = N, 1 = erster "
                "Gang)."
            ),
            "engine_ang_vel_rads": (
                "Winkelgeschwindigkeit des Motors in rad/s aus OutSim. Die Umrechnung aus der "
                "Drehzahl lautet rpm × 2π / 60. Vergleiche die Signale zum selben Zeitpunkt, da "
                "OutGauge und OutSim unterschiedliche Aktualisierungsraten haben können."
            ),
            "max_torque_at_vel_nm": (
                "Bei aktueller Drehzahl verfügbares Volllastmoment in N·m aus OutSim. "
                "Multipliziere es mit engine_ang_vel_rads für die verfügbare Leistung in Watt. "
                "Bei Teillast kann das angeforderte Drehmoment geringer sein."
            ),
            "turbo_bar": (
                "Ladedruck in bar über dem Atmosphärendruck. Vergleiche den Druckaufbau bei "
                "ähnlicher Drehzahl, gleichem Gang und ähnlicher Gaspedalstellung. Ein Einbruch "
                "kann mit Gaswegnehmen oder einem Schaltvorgang zusammenfallen. Die Kurve "
                "allein verrät die Ursache nicht."
            ),
            "throttle": (
                "Gaspedalstellung aus OutGauge von 0 bis 1. Vergleiche das erste Gasgeben am "
                "Ausgang mit dem Punkt, ab dem du Vollgas halten kannst. Musst du dazwischen "
                "mehrfach vom Gas, prüfe den Schlupf der Antriebsräder."
            ),
            "brake": (
                "Bremspedalstellung aus OutGauge von 0 bis 1. Vergleiche das Anbremsen und das "
                "Lösen beim Einlenken. Ein voll getretenes Pedal belegt weder ein blockierendes "
                "Rad noch einen ABS-Eingriff. Prüfe Radschlupf und ABS-Leuchte."
            ),
            "clutch": (
                "Kupplungspedalstellung aus OutGauge von 0 bis 1. Vergleiche das Einkuppeln "
                "beim Start und beim Schalten mit der Motordrehzahl und der Drehzahl der "
                "Antriebsräder. Die Pedalstellung allein zeigt nicht, wie stark die Kupplung "
                "rutscht."
            ),
            "input_steer": (
                "Angeforderter Lenkwinkel der Räder in Radiant, positiv nach links. Der "
                "Drehwinkel am Lenkrad kann größer sein. Vergleiche input_steer bei ähnlichem "
                "Tempo mit den Lenkwinkeln der beiden Vorderräder und der Gierrate."
            ),
            "steer_torque_nm": (
                "Drehmoment um die Lenkachsen der Vorderräder in N·m. LFS nutzt es für das "
                "Force Feedback. Das Moment am Lenkrad hängt von Hardware und Einstellungen ab. "
                "Fällt der Wert bei zunehmendem Lenkeinschlag, vergleiche Radlast, Schräglauf "
                "und Seitenkraft vorn."
            ),
            "input_handbrake": (
                "Handbremsbetätigung von 0 bis 1. Vergleiche sie besonders in engen Kurven mit "
                "der Drehzahl der Hinterräder und der Gierrate."
            ),
            "accel_x": (
                "Beschleunigung (m/s²) entlang der festen X-Achse von OutSim. Sie zeigt stets nach "
                "Osten. Je nach Fahrzeugausrichtung mischen sich Bremsen und Kurvenfahrt. Nutze "
                "accel_long_mps2 und accel_lat_mps2 für die getrennten Komponenten."
            ),
            "accel_y": (
                "Beschleunigung (m/s²) entlang der festen Y-Achse von OutSim. Sie zeigt stets nach "
                "Norden. Für die Quer- und Längsbeschleunigung des Autos nutze accel_lat_mps2 und "
                "accel_long_mps2."
            ),
            "accel_long_mps2": (
                "Horizontale Beschleunigung in Fahrzeuglängsrichtung in m/s², positiv nach "
                "vorn. Negative Werte können vom Bremsen, Gaswegnehmen, Fahrwiderstand oder "
                "einer Steigung herrühren. Vergleiche Pedalstellung, Geschwindigkeit und "
                "Streckenneigung."
            ),
            "accel_lat_mps2": (
                "Horizontale Querbeschleunigung in m/s², positiv nach rechts und negativ nach "
                "links. Trage sie über accel_long_mps2 auf, um Bremsen und Kurvenfahrt "
                "gemeinsam zu betrachten. Die Spitzen hängen von Tempo, Linie und Querneigung "
                "ab. Sie allein zeigen keine Gripreserve."
            ),
            "vel_long_mps": (
                "Horizontale Geschwindigkeit in Fahrzeuglängsrichtung in m/s, bei "
                "Rückwärtsfahrt negativ. Bei seitlicher oder vertikaler Bewegung kann der "
                "Betrag kleiner als die Geschwindigkeit über Grund sein."
            ),
            "vel_lat_mps": (
                "Horizontale Quergeschwindigkeit in m/s, positiv nach rechts. Prüfe beta_deg "
                "und die Längsgeschwindigkeit, um eine Änderung des Schwimmwinkels von einer "
                "Tempoänderung zu unterscheiden."
            ),
            "accel_z": (
                "Vertikalbeschleunigung in m/s², positiv nach oben. Auf glatter, ebener "
                "Fahrbahn liegt sie nahe null. Vergleiche Spitzen an Bodenwellen, Kerbs und "
                "Kuppen mit Federweg und Radlast."
            ),
            "ang_vel_z": (
                "Winkelgeschwindigkeit um die Hochachse in rad/s aus OutSim, von oben gesehen "
                "gegen den Uhrzeigersinn positiv. Eine Linksdrehung ergibt eine positive "
                "Gierrate. Zum Vergleich mit der geometrischen Referenz dient understeer_index."
            ),
            "ang_vel_x": (
                "Winkelgeschwindigkeit (rad/s) um die feste X-Achse von OutSim. Sie zeigt stets nach "
                "Osten. Je nach Fahrtrichtung mischen sich Wanken und Nicken. Nutze roll_rate_rads "
                "und pitch_rate_rads, um sie getrennt zu sehen."
            ),
            "ang_vel_y": (
                "Winkelgeschwindigkeit (rad/s) um die feste Y-Achse von OutSim. Sie zeigt stets nach "
                "Norden. Je nach Fahrtrichtung mischen sich Wanken und Nicken. Nutze roll_rate_rads "
                "und pitch_rate_rads, um sie getrennt zu sehen."
            ),
            "roll_rate_rads": (
                "Wankrate (rad/s) aus der Projektion der OutSim-Winkelgeschwindigkeit auf die nach "
                "vorn gerichtete Längsachse. Positiv, wenn die rechte Seite absinkt, etwa beim "
                "Einlenken nach links. Vergleiche in einer Schikane die Spitzen mit "
                "Lenkrichtungswechseln und seitlicher Lastverlagerung."
            ),
            "pitch_rate_rads": (
                "Nickrate (rad/s) aus der Projektion der OutSim-Winkelgeschwindigkeit auf die "
                "Querachse. Positiv bei steigender Front. Achte auf negative Spitzen beim Bremsen und "
                "positive beim Beschleunigen. Auch Kuppen und Senken wirken sich aus. Vergleiche mit "
                "Pedalstellung und Federweg je Achse."
            ),
            "pitch": (
                "Nickwinkel des Chassis in Radiant, positiv bei angehobener Front. Die Messung "
                "enthält die Streckenneigung. Nutze chassis_pitch_per_long_g_rad_per_g, um die "
                "Nickbewegung anhand der Federwege zu beurteilen."
            ),
            "roll": (
                "Wankwinkel des Chassis in Radiant, positiv bei abgesenkter rechter Seite. Die "
                "Messung enthält die Querneigung der Fahrbahn. Vergleiche die Federwege links "
                "und rechts oder nutze chassis_roll_per_lat_g_rad_per_g für die Wankbewegung "
                "des Aufbaus."
            ),
            "heading": (
                "Ausrichtung der Fahrzeugfront in Weltachsen (rad), von oben gegen den Uhrzeigersinn "
                "gemessen. 0 zeigt nach +Y (Norden auf der LFS-Karte). Bei ±π springt der Wert um. "
                "Besonders nützlich auf der Streckenkarte, als reine Zeitkurve wenig aussagekräftig."
            ),
            "current_lap_dist_m": (
                "Seit der Start- und Ziellinie gefahrene Strecke (m) aus OutSim. Eine weite Linie "
                "verlängert die Runde. Nach einem Start aus der Startaufstellung bleibt der Wert die "
                "ganze erste Runde stehen. Nutze indexed_distance_m zum Ausrichten von Kurven mehrerer "
                "Runden."
            ),
            "indexed_distance_m": (
                "Position auf der Streckenskala (m) aus OutSim. Derselbe Streckenpunkt ergibt "
                "unabhängig von der gefahrenen Linie denselben Wert. Er springt pro Runde nahe der "
                "Ziellinie auf 0 und gilt ab der ersten Runde. Empfohlene X-Achse für "
                "Rundenvergleiche."
            ),
            "yaw_rate_rads": (
                "Gierrate um die Hochachse in rad/s, positiv bei einer Linksdrehung. Vergleiche "
                "sie bei ähnlichem Tempo und Lenkwinkel mit yaw_rate_theoretical_rads und "
                "understeer_index."
            ),
            "yaw_rate_theoretical_rads": (
                "Geometrische Referenz in rad/s, v × tan(δ) / Radstand. δ ist der angeforderte "
                "Radlenkwinkel. Studio verwendet die Geschwindigkeit über Grund, ersatzweise "
                "den Tachowert. Ein falscher Radstand oder Radschlupf bei Verwendung des "
                "Tachowerts kann die Schätzung verfälschen."
            ),
            "beta_deg": (
                "Schwimmwinkel in Grad, atan2(v_lat, v_long). Positiv bei Bewegung nach rechts "
                "relativ zur Fahrzeuglängsachse, negativ nach links. Vergleiche dieselbe Kurve "
                "bei gleichem Tempo. Eine schnelle Änderung kann auf Rutschen hindeuten. Unter "
                "2 m/s horizontaler Geschwindigkeit bleibt der Wert leer."
            ),
            "beta_rad": (
                "Schwimmwinkel in Radiant, atan2(v_lat, v_long) in Fahrzeugachsen. Positiv bei "
                "Bewegung zur rechten Fahrzeugseite. Die Erklärung desselben Winkels in Grad steht "
                "unter beta_deg."
            ),
            "understeer_index": (
                "d × (yaw_theoretical − yaw_measured) / |yaw_theoretical|. d ist das Vorzeichen "
                "der gemessenen Gierrate. Liegt deren Betrag unter 0,02 rad/s, gilt das "
                "Vorzeichen der theoretischen Gierrate. In beiden Richtungen entspricht 0 der "
                "Referenz. Positive Werte deuten auf Untersteuern, negative auf Übersteuern "
                "hin. +1 bedeutet keine Drehung. Unter −1 dreht das Auto gegen den "
                "Lenkeinschlag. Unter 5 m/s oder bei weniger als 0,02 rad Lenkeinschlag bleibt "
                "der Wert leer."
            ),
            "transfer_long_n_real": (
                "Längslasttransfer in N. Studio multipliziert die aktuelle Summe der vier "
                "Radlasten mit dem statischen Gewichtsanteil der Vorderachse und zieht die "
                "aktuelle Vorderachslast ab. Positive Werte bedeuten eine Verlagerung nach "
                "hinten, negative nach vorn. Vergleiche dieselben Streckenabschnitte über "
                "mehrere Runden mit transfer_long_n_theoretical. Die Schätzung beruht auf "
                "Beschleunigung und Fahrzeugdaten. Die Abweichung allein verrät ihre "
                "Ursache nicht."
            ),
            "transfer_lat_n_real": (
                "Gemessene Querlastverlagerung (N) von rechts nach links, (Last links − Last rechts) "
                "/ 2. Positiv in Rechtskurven mit den linken Rädern außen, negativ in Linkskurven. "
                "Blende transfer_lat_n_theoretical ein (m · a_lat · h_cg / Spurweite). Vergleiche die "
                "Radlasten links und rechts je Achse, um deren Beitrag zu erkennen."
            ),
            "transfer_long_n_theoretical": (
                "Längslastverlagerung eines starren Fahrzeugs (N), m · a_long · h_cg / Radstand. "
                "Positiv beim Beschleunigen mit Last nach hinten, negativ beim Bremsen. Definition "
                "und Vorzeichen entsprechen transfer_long_n_real. Beide Kurven lassen sich direkt "
                "vergleichen."
            ),
            "transfer_lat_n_theoretical": (
                "Querlastverlagerung eines starren Fahrzeugs (N), m · a_lat · h_cg / mittlere "
                "Spurweite. Positiv in Rechtskurven mit Last auf den linken Rädern. Definition und "
                "Vorzeichen entsprechen transfer_lat_n_real. Beide Kurven lassen sich direkt "
                "vergleichen."
            ),
            "load_total_n": (
                "Summe der vier Radlasten in N. Achte auf Änderungen an Kuppen und in Senken. "
                "An Radlast und Bodenkontakt je Rad erkennst du, ob ein Rad abhebt."
            ),
            "load_front_frac": (
                "Vorderachslast geteilt durch die gesamte Radlast. Vergleiche den Wert bei "
                "gleichmäßigem Tempo auf der Geraden mit dem Spitzenwert beim Bremsen aus "
                "ähnlicher Geschwindigkeit. Abtrieb und Gewichtsverteilung beeinflussen den "
                "Ausgangswert."
            ),
            "load_left_frac": (
                "Anteil der linken Fahrzeugseite an der Gesamtlast (0 bis 1). Rechtskurven belasten "
                "diese Seite. Die Höhe hängt von Querbeschleunigung und Schwerpunkthöhe ab."
            ),
            "load_diag_fl_rr_frac": (
                "(FL + RR) / gesamte Radlast. Vergleiche die Diagonale mit ihrem Wert auf einer "
                "ebenen Geraden. Kurven, Kerbs und Unebenheiten können das Verhältnis ändern. "
                "Eine Abweichung von 0,5 allein belegt keine Verwindung des Chassis."
            ),
            "brake_bias_front_real": (
                "Summe der Längskräfte beider Vorderreifen geteilt durch die Summe der "
                "Längskräfte aller vier Reifen. Der Kanal liefert Werte bei mehr als 5 % "
                "Bremspedalweg und einer Gesamtkraft ungleich null. Die Rundenübersicht "
                "zeigt den Median bei mehr als 30 % Bremspedalweg. Wirken die Achskräfte "
                "gegeneinander, kann der Wert unter 0 oder über 1 liegen. Der gemessene "
                "Anteil kann von der eingestellten Bremsbalance abweichen."
            ),
            "ffb_load_ratio": (
                "Betrag des Lenkmoments geteilt durch den Referenzwert. Vorrang hat die Vorgabe "
                "für die Berechnung, dann steer_torque_ref_nm des Autos, sonst das 99,5. "
                "Perzentil der gemessenen Beträge, meist über eine Runde. Vergleiche Werte über "
                "mehrere Runden nur mit gleicher Referenz. Ein Wert über 1 allein belegt kein "
                "FFB-Clipping."
            ),
            "steer_rate_rads": (
                "Änderung des angeforderten Radlenkwinkels in rad/s. Positiv beim Lenken nach "
                "links, negativ nach rechts. Vergleiche abrupte Änderungen mit der Gierrate und "
                "der Linie durch die Kurve."
            ),
            "throttle_rate_per_s": (
                "Änderung der Gaspedalstellung pro Sekunde. Positiv beim Treten, negativ beim "
                "Lupfen. Ein Wert von 1/s über eine Sekunde entspricht dem gesamten Pedalweg. "
                "Vergleiche Spitzen mit dem Schlupf der Antriebsräder."
            ),
            "brake_rate_per_s": (
                "Änderung der Bremspedalstellung pro Sekunde. Positiv beim Treten, negativ beim "
                "Lösen. Vergleiche das Lösen mit dem Lenkwinkel und den Radlasten vorn, um die "
                "Überschneidung von Bremsen und Einlenken zu sehen."
            ),
            "overlap_brake_throttle": (
                "Aktiv, solange Gas und Bremse beide über 5 % liegen. Prüfe Ort und Dauer der "
                "Überschneidung. Unterscheide einen kurzen Zwischengasstoß beim "
                "Herunterschalten von längerem gleichzeitigen Treten in der Kurve."
            ),
            "steer_reversal_rate_hz": (
                "Lenkrichtungswechsel pro Sekunde, standardmäßig über eine Sekunde gemessen. "
                "Ein Wechsel zählt ab 0,5° Bewegung der Räder in die neue Richtung. Vergleiche "
                "dieselbe Kurve über mehrere Runden, um wiederholte Korrekturen von einem "
                "geplanten Richtungswechsel zu unterscheiden."
            ),
            "g_total_g": (
                "Resultierende horizontale Beschleunigung in g, √(a_long² + a_lat²) / g. Sie "
                "fasst Bremsen, Beschleunigen und Kurvenfahrt zusammen. Vergleiche ähnliche "
                "Geschwindigkeiten und Linien. Um die Gripausnutzung je Reifen zu schätzen, "
                "prüfe Kräfte und Radlast."
            ),
            "susp_compression_front_avg_m": (
                "Mittlere Einfederung der beiden Vorderräder in Metern. Vergleiche die Werte "
                "vor und während des Bremsens. Stärkeres Einfedern kann die Bodenfreiheit "
                "verringern, belegt aber kein Aufsetzen."
            ),
            "susp_compression_rear_avg_m": (
                "Mittlere Einfederung der beiden Hinterräder in Metern. Vergleiche die Änderung "
                "beim Herausbeschleunigen mit der Vorderachse und den Radlasten hinten. Die "
                "Bodenfreiheit hängt auch von der Fahrzeuggeometrie ab."
            ),
            "rake_compression_m": (
                "Mittlere Einfederung vorn minus hinten in Metern. Positive Werte bedeuten, "
                "dass die Vorderachse stärker eingefedert ist. Beurteile die Nickbewegung "
                "anhand der Änderung gegenüber einem stabilen Ausgangswert. Die statische "
                "Einfederung kann je Achse abweichen."
            ),
            "slip_angle_balance_rad": (
                "Mittelwert von |tan(α)| an der Vorderachse abzüglich des Mittelwerts an der "
                "Hinterachse. Für kleine Schräglaufwinkel gilt tan(α) ≈ α im Bogenmaß. Positive "
                "Werte zeigen mehr Schräglauf vorn, negative mehr hinten. Prüfe Radlasten "
                "und Gierrate, bevor du die Balance beurteilst."
            ),
            "brake_power_w": (
                "Bei mehr als 5 % Bremspedalweg schätzt Studio die Leistung in Watt mit "
                "max(0, −ΣF_long) × v. ΣF_long ist die Summe der Längskräfte aller vier "
                "Reifen und v die Geschwindigkeit über Grund oder ersatzweise der Tachowert. "
                "Bis einschließlich 5 % zeigt der Kanal null an. Das Zeitintegral liefert die "
                "geschätzte Bremsenergie in Joule. Der Kanal misst keine Bremsscheibentemperatur."
            ),
            "throttle_reversal_rate_hz": (
                "Richtungswechsel am Gaspedal pro Sekunde, standardmäßig über eine Sekunde "
                "gemessen. Ein Wechsel zählt ab 2 % Pedalweg in Gegenrichtung. Stufenweises "
                "Gasgeben allein zählt nicht. Vergleiche wiederholtes Lupfen mit dem Schlupf "
                "der Antriebsräder."
            ),
            "coasting": (
                "Gas und Bremse liegen jeweils unter 5 %, die Geschwindigkeit über 3 m/s. "
                "Studio nutzt die Geschwindigkeit über Grund oder ersatzweise den Tachowert. "
                "Vergleiche die Zeit zwischen dem Lösen der Bremse und dem Gasgeben. "
                "Motorbremse und Fahrwiderstände können das Fahrzeug weiterhin verzögern."
            ),
            "trail_brake_intensity": (
                "Bremspedalstellung mal Betrag des angeforderten Radlenkwinkels. Ein Wert "
                "ungleich null zeigt gleichzeitiges Bremsen und Lenken in beliebiger Richtung. "
                "Vergleiche diese Phasen mit Radlast und Schräglauf vorn, um die "
                "Fahrzeugreaktion einzuschätzen."
            ),
            "chassis_roll_per_lat_g_rad_per_g": (
                "Aus den Federwegen links und rechts geschätzter Wankwinkel relativ zu einem "
                "Referenzwert bei geringer Beschleunigung, in rad/g. Positiv bei Neigung zur "
                "Kurvenaußenseite. Nur bei einem Betrag der Querbeschleunigung über 2 m/s² "
                "sichtbar. Vergleiche gleichmäßige Abschnitte abseits von Kerbs."
            ),
            "chassis_pitch_per_long_g_rad_per_g": (
                "Aus den Federwegen vorn und hinten geschätzter Nickwinkel relativ zu einem "
                "Referenzwert bei geringer Beschleunigung, in rad/g. Positiv beim Eintauchen "
                "vorn unter Bremslast oder hinten beim Beschleunigen. Nur bei einem Betrag der "
                "Längsbeschleunigung über 2 m/s² sichtbar."
            ),
            "accel_x_road_mps2": (
                "Studio addiert g × sin(Steigungswinkel) zu accel_long_mps2, um das Gefälle "
                "oder die Steigung auszugleichen. Vergleiche damit die Beschleunigung bergauf "
                "und bergab. Luft- und Rollwiderstand wirken weiterhin."
            ),
            "velocity_heading_rad": (
                "Bewegungsrichtung in Radiant, atan2(vel_y, vel_x), gegen den Uhrzeigersinn ab "
                "der Weltachse +X gemessen. Der Fahrzeugkurs bezieht sich auf +Y. Nur über 1 "
                "m/s horizontaler Geschwindigkeit verfügbar. Nutze yaw_misalign_rad für den "
                "Vergleich mit track_heading_rad."
            ),
            "yaw_misalign_rad": (
                "Bewegungsrichtung minus Streckenrichtung in Radiant, auf ±π begrenzt. Positive "
                "Werte zeigen eine Bewegung nach links relativ zur Referenzlinie, negative nach "
                "rechts. Null bedeutet parallele Fahrt in derselben Richtung, unabhängig vom "
                "seitlichen Abstand. Den Schwimmwinkel des Autos zeigt beta_deg."
            ),
            "track_node": (
                "Nächste Zeile der Streckentabelle ab dem Zielknoten (Zeile 0). Diese Ganzzahl "
                "unterscheidet sich von der Knoten-ID in LFS-Dateien. Sie eignet sich zum Verknüpfen "
                "von Daten, weniger als Y-Achse."
            ),
            "track_s_m": (
                "Entfernung in Metern entlang der Streckenreferenzlinie ab dem Zielknoten. "
                "Studio projiziert die Fahrzeugposition auf diese Linie. Am Zielknoten beginnt "
                "die Zählung erneut. Nutze für beide Runden dieselbe Quelle, da die Projektion "
                "von indexed_distance_m abweichen kann."
            ),
            "track_z_m": (
                "Höhe der Referenzlinie am Fahrzeug (m), zwischen den beiden benachbarten Knoten "
                "interpoliert."
            ),
            "track_heading_rad": (
                "Richtung der Referenzlinie am Fahrzeug (rad), zwischen Knoten interpoliert. Wie "
                "velocity_heading_rad gegen den Uhrzeigersinn ab +X gemessen. Der Kanal heading "
                "beginnt bei +Y. yaw_misalign_rad zeigt die Bewegungsrichtung relativ zur Linie."
            ),
            "track_curvature_1_per_m": (
                "Vorzeichenbehaftete Krümmung κ der Referenzlinie in 1/m. Positiv in Links-, "
                "negativ in Rechtskurven und nahe null auf Geraden. Der Radius beträgt 1/|κ|."
            ),
            "track_radius_m": (
                "Radius der Streckenreferenzlinie in Metern, 1/|κ|, begrenzt auf 1000 km. Je "
                "kleiner der Radius, desto enger die Kurve. Deine Linie kann einen anderen "
                "Radius haben. Der Kanal allein liefert keine Vorhersage für deine "
                "Kurvengeschwindigkeit."
            ),
            "track_slope_pct": (
                "Örtliche Steigung (%) aus Höhenunterschied und horizontaler Strecke entlang der "
                "Referenzlinie. Positiv bergauf. Dient zusammen mit accel_long_mps2 zur Korrektur des "
                "Steigungseinflusses."
            ),
            "track_width_m": (
                "Zwischen den Streckenknoten interpolierte Breite des Fahrkorridors in Metern. "
                "Seine Ränder können vom sichtbaren Asphalt und von den in LFS geltenden "
                "Streckengrenzen abweichen."
            ),
            "track_offset_m": (
                "Senkrechter Abstand zur Referenzlinie (m). Positiv in Fahrtrichtung rechts, negativ "
                "links. Vergleiche Runden, um zu sehen, wo du mehr Strecke nutzt. Die Korridorbreite "
                "ist track_width_m, die Linie kann außermittig liegen."
            ),
            "segment_kind": (
                "Typ des aktuellen Abschnitts, straight (Gerade), left (Linkskurve) oder right "
                "(Rechtskurve). Damit lassen sich Statistiken nach Abschnittstyp gruppieren."
            ),
            "segment_id": (
                "Numerische ID der aktuellen Geraden oder Kurve. Abschnitt 0 enthält die Ziellinie "
                "und umfasst damit beide Rundenenden. Damit kannst du Messwerte je Kurve über mehrere "
                "Runden und Stints zusammenfassen."
            ),
            "dl_tc_active": (
                "Leuchte der Traktionskontrolle. Kurzes Aufleuchten zeigt eine Leistungsbegrenzung "
                "durch die TC. Dauerlicht bedeutet, dass die TC aus ist. Prüfe bei wiederholten "
                "Eingriffen am Ausgang den Schlupf der Antriebsräder und gib gleichmäßiger Gas. Ohne "
                "Leuchte immer 0."
            ),
            "dl_abs_active": (
                "ABS-Leuchte. Kurzes Aufleuchten zeigt, dass das ABS den Bremsdruck verringert. "
                "Dauerlicht bedeutet, dass das ABS aus ist. Vergleiche Bremse und Radschlupf, um "
                "Eingriffe auf der Geraden oder beim Einlenken zu erkennen. Ohne Leuchte immer 0."
            ),
            "dl_pit_limiter": "Boxenlimiter eingeschaltet.",
            "dl_handbrake": "Warnleuchte für die angezogene Handbremse.",
            "dl_shift_light": (
                "Schaltblitz aus LFS. Vergleiche den Zeitpunkt mit Drehzahl, Gangwechsel und "
                "anschließender Beschleunigung. Die Anzeige allein bestimmt nicht den "
                "schnellsten Schaltzeitpunkt."
            ),
            "dash_lights": (
                "Die OutGauge-Bitmaske DashLights zeigt die vorhandenen Kontrollleuchten. Sie bleibt "
                "je Fahrzeug konstant und gibt keine Auskunft über die Runde. Die Kanäle dl_* werden "
                "aus show_lights gewonnen."
            ),
            "show_lights": (
                "Die OutGauge-Bitmaske ShowLights zeigt die aktuell leuchtenden Anzeigen (gleiche "
                "DL_x-Bits wie dash_lights). Jeder Kanal dl_* steht für ein Bit."
            ),
            "ctx_wind": (
                "Windeinstellung der Sitzung aus InSim (0 = aus, 1 = schwach, 2 = stark). LFS liefert "
                "weder Windgeschwindigkeit noch Windrichtung."
            ),
            "dl_oil_warn": (
                "Öldruckwarnleuchte aus OutGauge ShowLights. Dieses Bit zeigt an, ob die "
                "Leuchte aktiv ist. Für Öldruck und Öltemperatur liefert LFS in diesen Kanälen "
                "keine verwertbaren Messwerte."
            ),
            "dl_battery_warn": "Warnung zu Batterie oder Lichtmaschine.",
            "dl_fullbeam": "Fernlicht eingeschaltet.",
            "dl_signal_l": "Linker Blinker.",
            "dl_signal_r": "Rechter Blinker.",
        },
        suffixes=(
            (
                "_susp_deflect_m",
                (
                    "Einfederung dieses Rads in Metern gegenüber der unbelasteten Position. "
                    "Vergleiche alle vier Kurven beim Bremsen, in Kurven und auf Kerbs. Eine "
                    "einseitige Spitze kann auf eine Bodenwelle oder einen Kerb hinweisen."
                ),
            ),
            (
                "_vertical_load_n",
                (
                    "Last senkrecht zur Fahrbahn in Newton. Nahe null trägt der Reifen kaum Last. "
                    "Prüfe den Bodenkontakt mit dem Signal touching des Rads. Vergleiche links und "
                    "rechts an jeder Achse, um die Lastverlagerung zu sehen."
                ),
            ),
            (
                "_slip_ratio",
                (
                    "Längsschlupf. Null entspricht reinem Rollen. Positive Werte bedeuten, dass "
                    "sich das Rad schneller dreht als beim reinen Rollen, negative langsamer. "
                    "Vergleiche die Längskraft bei ähnlicher Radlast und prüfe, ab wann mehr "
                    "Schlupf keine zusätzliche Kraft mehr bringt."
                ),
            ),
            (
                "_tan_slip_angle",
                (
                    "Tangens des Winkels zwischen Radausrichtung und Bewegungsrichtung des Rads. "
                    "Mit atan erhältst du den Winkel in Radiant. Vergleiche die Seitenkraft bei "
                    "ähnlicher Radlast. Der Schräglaufwinkel bei maximaler Kraft hängt von Reifen "
                    "und Bedingungen ab."
                ),
            ),
            (
                "_x_force_n",
                (
                    "Radkraft entlang der X-Achse des Autos in Newton, positiv nach rechts. Bei "
                    "eingeschlagenem Rad setzt sie sich aus Seiten- und Längskraft zusammen. Nutze "
                    "tyre_lat_force und tyre_long_force für die Kräfte im Radkoordinatensystem."
                ),
            ),
            (
                "_y_force_n",
                (
                    "Radkraft nach vorn in Fahrzeugachsen (N) aus OutSim. Bei eingeschlagenem Rad "
                    "erscheint ein Anteil der Seitenkraft (F_lat·sin(steer)) wie eine Bremskraft. Nutze "
                    "tyre_long_force für Antriebs- und Bremskräfte."
                ),
            ),
            (
                "_tyre_lat_force_n",
                (
                    "Reifenseitenkraft in Newton, positiv nach rechts relativ zum Reifen. Studio "
                    "rechnet die Kraft über den Radlenkwinkel aus dem Fahrzeugkoordinatensystem um. "
                    "Vergleiche Kraft und Schräglaufwinkel bei ähnlicher Radlast und Bremsung, "
                    "bevor du ein Plateau als Haftgrenze deutest."
                ),
            ),
            (
                "_tyre_long_force_n",
                (
                    "Längskraft in der Reifenaufstandsfläche (N) in Rollrichtung. Positiv beim Antrieb, "
                    "negativ beim Bremsen und beim freien Rollen auch in Kurven nahe null. Laut "
                    "Reibellipse verringert eine hohe Seitenkraft die gleichzeitig verfügbare Längskraft."
                ),
            ),
            (
                "_ang_vel_rads",
                (
                    "Winkelgeschwindigkeit des Rads in rad/s. Multipliziere sie mit dem wirksamen "
                    "Rollradius, um die Umfangsgeschwindigkeit zu schätzen. Nutze für den "
                    "Längsschlupf den Wert des einzelnen Rads, da die Räder in Kurven "
                    "unterschiedlich schnell rollen können."
                ),
            ),
            (
                "_lean_rel_road_rad",
                (
                    "Radsturz relativ zur Fahrbahn in Radiant. Vergleiche ihn mit Radlast und "
                    "Seitenkraft in derselben Kurvenphase. Der Winkel ändert sich mit der "
                    "Federbewegung."
                ),
            ),
            (
                "_air_temp_c",
                (
                    "Lufttemperatur im Reifen in °C. Vergleiche dasselbe Rad an derselben Stelle "
                    "über mehrere Runden. Prüfe bei einem Anstieg auch Schlupf und Radlast. OutSim "
                    "und OutGauge liefern keine getrennten Temperaturen für Lauffläche und "
                    "Karkasse."
                ),
            ),
            (
                "_slip_fraction",
                (
                    "Gleitender Anteil der Reifenaufstandsfläche von 0 bis 1. Nahe 1 gleitet fast "
                    "die gesamte Fläche. Prüfe Längsschlupf und Schräglaufwinkel, um Längs-, Quer- "
                    "und kombiniertes Rutschen zu unterscheiden."
                ),
            ),
            (
                "_touching",
                (
                    "1 bei Oberflächenkontakt, 0 bei abgehobenem Rad. Blende damit Reifenwerte aus, die "
                    "ohne Kontakt ihre Aussagekraft verlieren."
                ),
            ),
            (
                "_steer_rad",
                (
                    "Winkel dieses Rads in Radiant, positiv nach links. Spur und Lenkgeometrie "
                    "können zu unterschiedlichen Winkeln führen. Vergleiche beide Vorderräder zum "
                    "selben Zeitpunkt mit input_steer."
                ),
            ),
            (
                "_lockup",
                (
                    "Studio meldet Blockieren ab 25 km/h, wenn ein belasteter Reifen Bodenkontakt "
                    "hat, mindestens 95 % seiner Aufstandsfläche gleiten und der negative "
                    "Längsschlupf ausreicht, gegebenenfalls zusammen mit Schräglauf. Das Rad kann "
                    "sich noch drehen."
                ),
            ),
            (
                "_wheelspin",
                (
                    "Studio meldet Durchdrehen, wenn ein belasteter Reifen Bodenkontakt hat, "
                    "mindestens 95 % seiner Aufstandsfläche gleiten und der positive Längsschlupf "
                    "ausreicht. Das Rad kann dabei gleichzeitig seitlich rutschen. Prüfe "
                    "Gaspedalstellung und Radlast."
                ),
            ),
            (
                "_sliding",
                (
                    "Studio meldet seitliches Rutschen ab 3 m/s, wenn ein belasteter Reifen "
                    "Bodenkontakt hat, mindestens 95 % seiner Aufstandsfläche gleiten und der "
                    "Schräglauf ausreicht, gegebenenfalls zusammen mit Längsschlupf. Vergleiche die "
                    "beiden Achsen zum selben Zeitpunkt."
                ),
            ),
            (
                "_susp_speed_mps",
                (
                    "Änderung des Federwegs in m/s, positiv beim Einfedern und negativ beim "
                    "Ausfedern. Hohe und niedrige Geschwindigkeiten im Dämpferhistogramm beziehen "
                    "sich auf die Federbewegung. Prüfe, wo Spitzen auftreten, bevor du sie Kerbs "
                    "oder Aufbaubewegungen zuordnest."
                ),
            ),
        ),
        prefixes=(
            (
                "friction_use_",
                (
                    "Geschätzte Ausnutzung der Reibungsellipse, √((F_long / (μ_long × Fz))² + "
                    "(F_lat / (μ_lat × Fz))²). Fz ist die gemessene Radlast einschließlich Abtrieb. "
                    "Die Reifenkoeffizienten stammen aus dem Fahrzeugprofil. Bei 1 ist die "
                    "Modellgrenze erreicht. Prüfe darüber Schlupf, Lastwechsel und Koeffizienten. "
                    "Kein Wert ohne Bodenkontakt, unter 50 N oder unter 10 % der statischen "
                    "Radlast."
                ),
            ),
            (
                "tyre_work_w_",
                (
                    "Geschätzte Verlustleistung dieses Reifens durch Schlupf in Watt, v × (|F_long "
                    "× slip_ratio| + |F_lat × tan(α)|). Studio nutzt die Geschwindigkeit über Grund "
                    "oder ersatzweise den Tachowert. Integriere für jedes Rad getrennt über die "
                    "Zeit, um die Energie in Joule zu schätzen. Der Kanal misst keinen Verschleiß "
                    "und sagt keinen Reifendruck voraus."
                ),
            ),
        ),
        groups={
            "Vehicle": (
                "Grunddaten des Fahrzeugs mit Tachowert aus OutGauge und tatsächlicher "
                "Geschwindigkeit über Grund aus OutSim."
            ),
            "Engine": (
                "OutGauge liefert Drehzahl, Gang, Kraftstoffstand und Ladedruck. OutSim liefert "
                "Motorwinkelgeschwindigkeit und verfügbares Drehmoment. Motor- und Öltemperatur sowie "
                "Öldruck bleiben in LFS bei 0."
            ),
            "Driver": (
                "Pedale, Handbremse, angeforderter Lenkwinkel und Lenkmoment. Vergleiche den "
                "Zeitpunkt der Eingaben und die Fahrzeugreaktion an derselben Stelle in "
                "verschiedenen Runden."
            ),
            "Chassis": (
                "Beschleunigung, Geschwindigkeit, Winkelgeschwindigkeit und Ausrichtung aus "
                "OutSim. Die Kartenachsen zeigen nach Osten (X), Norden (Y) und oben (Z). "
                "Studio nutzt den Fahrzeugkurs, um die horizontalen Komponenten in "
                "Fahrzeuglängs- und Querrichtung anzugeben."
            ),
            "Suspension": ("Federweg, Radlast, Dämpfergeschwindigkeit und Lenkwinkel je Rad."),
            "Tyre": (
                "Längsschlupf, Tangens des Schräglaufwinkels, Kräfte, Lufttemperatur und "
                "Bodenkontakt je Reifen."
            ),
            "Aids": (
                "Kontrollleuchten aus OutGauge. DashLights nennt die vorhandenen Leuchten, "
                "ShowLights die aktuell aktiven. Eine dauerhaft leuchtende TC- oder ABS-Anzeige "
                "kann auf eine deaktivierte Fahrhilfe hinweisen."
            ),
            "Derived": (
                "Von Studio aus OutSim- und OutGauge-Rohdaten berechnete Größen wie Untersteuerindex, "
                "Lastverlagerung und Haftungsausnutzung."
            ),
            "Lap": (
                "Zeit und Distanzen innerhalb der Runde für die X-Achse und zum Ausrichten der Kurven "
                "mehrerer Runden."
            ),
            "Track": (
                "Streckengeometrie an der projizierten Fahrzeugposition mit Krümmung, Radius, "
                "Steigung, Korridorbreite und seitlichem Abstand zur Referenzlinie."
            ),
            "Context": (
                "Sitzungsdaten zu jedem Messpunkt, darunter Fahrzeug, Strecke, Wetter, Wind und "
                "die letzten InSim-Runden- und Zwischenzeiten des Fahrzeugs im Bild. Gruppiere "
                "damit Aufnahmen und erkenne Sitzungswechsel."
            ),
        },
        default="",
    ),
    focus=ChannelHelp(
        columns={
            "speed_ms": (
                (
                    "Vergleiche mit ground_speed_ms. Weichen die Werte voneinander ab, prüfe den "
                    "Längsschlupf je Rad."
                ),
                (
                    "Ein zu niedriger Tachowert beim Bremsen kann Blockieren bedeuten, ein zu hoher am "
                    "Ausgang Durchdrehen."
                ),
            ),
            "ground_speed_ms": (
                (
                    "Vergleiche das Mindesttempo und die Geschwindigkeit an einem festen Punkt am "
                    "Ausgang. Prüfe den Zeitabstand am nächsten Bremspunkt."
                ),
                (
                    "Wenn du nach schnellerer Einfahrt später Vollgas geben kannst, vergleiche dein "
                    "Tempo auf der folgenden Geraden."
                ),
            ),
            "throttle": (
                ("Vergleiche das Gasgeben mit dem Schlupf der Antriebsräder und der Vollgaszeit."),
                "Drehen die Räder am Ausgang durch, gib beim Öffnen der Lenkung zunehmend Gas.",
            ),
            "brake": (
                (
                    "Vergleiche Bremspunkt, Lösegeschwindigkeit und Eingangstempo von Runde zu Runde."
                ),
                (
                    "Blockieren die Vorderräder beim Einlenken, vergleiche das Lösen der Bremse mit "
                    "einer Runde ohne Blockieren."
                ),
            ),
            "input_steer": (
                (
                    "Vergleiche Lenkkorrekturen und Gierrate an derselben Stelle mehrerer Runden, um die "
                    "Reaktion zu beurteilen."
                ),
                (
                    "Korrigierst du mehrfach, prüfe, ob du früher eingelenkt hast oder schneller "
                    "eingefahren bist als in einer ruhigeren Runde."
                ),
            ),
            "steer_torque_nm": (
                (
                    "Vergleiche bei zunehmendem Lenkeinschlag das Lenkmoment mit Schräglauf vorn, "
                    "Radlast und Gierreaktion."
                ),
                (
                    "Wird die Lenkung in der Kurvenmitte leichter, prüfe, ob mehr Lenkeinschlag "
                    "deine Linie enger macht."
                ),
            ),
            "accel_long_mps2": (
                (
                    "Vergleiche die Verzögerung bei gleichem Tempo und prüfe, wann das Lösen der "
                    "Bremse beginnt."
                ),
                "Achte darauf, wie du die Bremse beim Einlenken löst und ob das Auto stabil bleibt.",
            ),
            "accel_lat_mps2": (
                (
                    "Vergleiche die Querbeschleunigung bei ähnlichem Tempo und prüfe Linie, "
                    "Querneigung und Radlasten."
                ),
                "Prüfe bei einer höheren Spitze, ob du am Ausgang auch schneller warst.",
            ),
            "understeer_index": (
                (
                    "Vergleiche die Spitzen am Eingang, Scheitelpunkt und Ausgang mit dem Lösen der "
                    "Bremse und dem Gasgeben."
                ),
                (
                    "Trägt es dich nach außen, prüfe das Eingangstempo. Bricht das Heck am Ausgang aus, "
                    "gib sanfter Gas."
                ),
            ),
            "brake_bias_front_real": (
                (
                    "Vergleiche den vorderen Bremskraftanteil beim Lösen der Bremse mit Achslasten und "
                    "Radschlupf."
                ),
                (
                    "Wird das Auto am Eingang unruhig, vergleiche Löse- und Einlenkzeitpunkt mit einer "
                    "stabileren Runde."
                ),
            ),
        },
        suffixes=(
            (
                "_slip_ratio",
                (
                    (
                        "Prüfe bei ähnlicher Radlast, ob mehr Schlupf beim Bremsen oder Beschleunigen mehr "
                        "Längskraft erzeugt."
                    ),
                    (
                        "Prüfe, ob sanfteres Lösen der Bremse oder Gasgeben abrupte Schlupfänderungen "
                        "reduziert."
                    ),
                ),
            ),
            (
                "_tan_slip_angle",
                (
                    (
                        "Vergleiche die Schräglaufwinkel vorn und hinten mit den Reifenkräften am "
                        "Eingang, Scheitelpunkt und Ausgang."
                    ),
                    (
                        "Rutschen die Vorderreifen, prüfe, ob mehr Lenkeinschlag die Linie ändert oder "
                        "nur den Schräglauf erhöht."
                    ),
                ),
            ),
            (
                "_vertical_load_n",
                (
                    (
                        "Vergleiche beim Einlenken und Öffnen der Lenkung die inneren und äußeren Radlasten "
                        "je Achse."
                    ),
                    (
                        "Prüfe, wie sich die Last am kurveninneren Rad beim Lösen der Bremse und beim "
                        "Einlenken ändert."
                    ),
                ),
            ),
            (
                "_susp_speed_mps",
                (
                    (
                        "Vergleiche die Ein- und Ausfedergeschwindigkeit auf Kerbs und in gleichmäßigen "
                        "Kurven."
                    ),
                    (
                        "Springt das Auto nach einem Kerb, vergleiche auf verschiedenen Linien, wann du "
                        "wieder Gas geben kannst."
                    ),
                ),
            ),
        ),
        prefixes=(
            (
                "friction_use_",
                (
                    (
                        "Ermittle das Rad mit der höchsten geschätzten Haftungsausnutzung und vergleiche Last "
                        "und Schlupf über mehrere Runden."
                    ),
                    (
                        "Dreht am Ausgang ein Rad durch, öffne die Lenkung weiter, bevor du Vollgas gibst."
                    ),
                ),
            ),
            (
                "tyre_work_w_",
                (
                    (
                        "Vergleiche den geschätzten Energieverlust je Rad mit Schlupfereignissen und "
                        "Änderungen der Reifenlufttemperatur."
                    ),
                    (
                        "Prüfe, in welchen Kurven die Räder über mehrere Runden hinweg länger "
                        "durchdrehen oder rutschen."
                    ),
                ),
            ),
        ),
        groups={
            "Driver": (
                (
                    "Vergleiche Pedalstellung und Lenkwinkel an derselben Stelle in verschiedenen "
                    "Runden."
                ),
                (
                    "Suche eine Kurve, in der du wiederholt gleich korrigierst, und vergleiche "
                    "deine Eingangsgeschwindigkeit."
                ),
            ),
            "Engine": (
                (
                    "Vergleiche Drehzahl, Schaltpunkte und Verbrauch im Stint. Nutze nur Kanäle mit "
                    "gültigem Signal."
                ),
                (
                    "Vergleiche die Beschleunigung nach dem Schalten auf derselben Geraden in "
                    "verschiedenen Runden."
                ),
            ),
            "Chassis": (
                (
                    "Vergleiche Gierrate und Querbeschleunigung mit dem Lenkeinschlag, um die "
                    "Reaktionszeit zu beurteilen."
                ),
                (
                    "Achte darauf, wo das Auto eindreht oder nach außen schiebt. Prüfe dann Eingangstempo "
                    "und Lösezeitpunkt der Bremse."
                ),
            ),
            "Suspension": (
                (
                    "Vergleiche Federweg und Radlast vor, während und nach dem Überfahren eines Kerbs."
                ),
                (
                    "Vergleiche Linien über den Kerb und prüfe, welche beim Beschleunigen die wenigsten "
                    "Lenkkorrekturen erfordert."
                ),
            ),
            "Tyre": (
                (
                    "Vergleiche Reifenkraft, Schlupf und Radlast an derselben Stelle in "
                    "aufeinanderfolgenden Runden."
                ),
                ("Prüfe, ob wiederholtes Rutschen beim Bremsen, Einlenken oder Gasgeben beginnt."),
            ),
            "Track": (
                (
                    "Nutze Krümmung und Steigung, um wiederkehrende Unterschiede bei Bremspunkten und "
                    "Ausgangstempo zu finden."
                ),
                (
                    "Nutze die Geometrie für feste Bezugspunkte beim Einlenken, am Scheitelpunkt und am "
                    "Ausgang."
                ),
            ),
        },
        default=(
            (
                "Vergleiche diesen Kanal im selben Sektor mehrerer Runden, um wiederkehrende "
                "Unterschiede zu finden."
            ),
            "Prüfe Lenkung und Pedale dort, wo die Kurve von der Referenzrunde abweicht.",
        ),
    ),
)
