"""Italian channel labels, descriptions, interpretations and coaching notes."""

from .channel_catalogue import ChannelCatalogue, ChannelHelp

IT = ChannelCatalogue(
    groups={
        "Driver": "Pilota",
        "Vehicle": "Veicolo",
        "Engine": "Motore",
        "Chassis": "Telaio",
        "Suspension": "Sospensioni",
        "Tyre": "Gomme",
        "Derived": "Canali calcolati",
        "Track": "Circuito",
        "Aids": "Ausili",
        "Context": "Contesto",
        "Lap": "Giro",
        "Other": "Altro",
    },
    labels={
        "Time": "Tempo",
        "Lap distance (driven)": "Distanza percorsa sul giro",
        "Track position": "Posizione in pista",
        "Speed": "Velocità",
        "Ground speed": "Velocità al suolo",
        "RPM": "RPM",
        "Gear": "Marcia",
        "Gear (raw)": "Marcia (grezza)",
        "Gear label": "Indicazione marcia",
        "Fuel": "Carburante",
        "Turbo": "Turbo",
        "Engine temp": "Temp. motore",
        "Oil temp": "Temp. olio",
        "Oil pressure": "Pressione olio",
        "Engine speed (OutSim)": "Regime motore (OutSim)",
        "Max torque at revs": "Coppia max al regime",
        "Throttle": "Acceleratore",
        "Brake": "Freno",
        "Clutch": "Frizione",
        "Throttle (OutSim)": "Acceleratore (OutSim)",
        "Brake (OutSim)": "Freno (OutSim)",
        "Clutch (OutSim)": "Frizione (OutSim)",
        "Steer (raw)": "Sterzo (grezzo)",
        "Handbrake": "Freno a mano",
        "Steer Torque": "Coppia allo sterzo",
        "Ang. vel. X (world)": "Vel. ang. X (globale)",
        "Ang. vel. Y (world)": "Vel. ang. Y (globale)",
        "Roll rate": "Vel. di rollio",
        "Pitch rate": "Vel. di beccheggio",
        "Yaw rate": "Vel. di imbardata",
        "Heading": "Orientamento",
        "Pitch": "Beccheggio",
        "Roll": "Rollio",
        "Accel. X (world)": "Accel. X (globale)",
        "Accel. Y (world)": "Accel. Y (globale)",
        "Long. accel": "Accel. long.",
        "Lat. accel": "Accel. lat.",
        "Vert. accel": "Accel. vert.",
        "Vel. X (world)": "Vel. X (globale)",
        "Vel. Y (world)": "Vel. Y (globale)",
        "Vel. Z": "Vel. Z",
        "Long. velocity": "Vel. longitudinale",
        "Lat. velocity": "Vel. laterale",
        "Pos. X": "Pos. X",
        "Pos. Y": "Pos. Y",
        "Pos. Z": "Pos. Z",
        "Yaw rate (th)": "Vel. imbardata (teor.)",
        "Understeer idx": "Indice sottosterzo",
        "Sideslip β": "Angolo di assetto β",
        "Sideslip β (rad)": "Angolo di assetto β (rad)",
        "Long. transfer": "Trasfer. long.",
        "Lat. transfer": "Trasfer. lat.",
        "Long. transfer (th)": "Trasfer. long. (teor.)",
        "Lat. transfer (th)": "Trasfer. lat. (teor.)",
        "Total load": "Carico totale",
        "Front load frac": "Quota carico ant.",
        "Left load frac": "Quota carico sx",
        "Diag FL/RR frac": "Quota diag. FL/RR",
        "Brake bias front": "Ripartizione freni ant.",
        "FFB load": "Carico FFB",
        "Steer rate": "Velocità di sterzata",
        "Steer reversals": "Inversioni dello sterzo",
        "Throttle rate": "Velocità pedale gas",
        "Brake rate": "Velocità pedale freno",
        "Brake/throttle overlap": "Freno e gas simultanei",
        "g-force total": "Accelerazione totale in g",
        "Front compression": "Compressione ant.",
        "Rear compression": "Compressione post.",
        "Rake (Δ compression)": "Assetto (Δ compressione)",
        "Slip balance (F−R)": "Deriva (ant. − post.)",
        "Brake power": "Potenza frenante",
        "Throttle reversals": "Inversioni acceleratore",
        "Coasting": "Avanzamento per inerzia",
        "Trail-brake intensity": "Intensità frenata in inserimento",
        "Roll compliance": "Gradiente di rollio",
        "Pitch compliance": "Gradiente di beccheggio",
        "Long. accel (road)": "Accel. long. (pista)",
        "Course": "Direzione di marcia",
        "Course vs track": "Direzione vs pista",
        "Track node": "Nodo pista",
        "Track s": "Ascissa pista",
        "Track elevation": "Quota pista",
        "Track heading": "Orientamento pista",
        "Track curvature": "Curvatura pista",
        "Track radius": "Raggio curva",
        "Track slope": "Pendenza pista",
        "Track width": "Larghezza pista",
        "Lateral offset": "Scostamento laterale",
        "Segment id": "ID tratto",
        "Segment kind": "Tipo di tratto",
        "Dash lights (fitted)": "Spie presenti",
        "Dash lights (lit)": "Spie accese",
        "TC lamp": "Spia TC",
        "ABS lamp": "Spia ABS",
        "Handbrake on": "Freno a mano attivo",
        "Pit limiter": "Limitatore box",
        "Oil warning": "Spia olio",
        "Battery warn": "Spia batteria",
        "Indicator L": "Freccia sx",
        "Indicator R": "Freccia dx",
        "Full beam": "Abbaglianti",
        "Shift light": "Spia cambio marcia",
        "Car": "Auto",
        "OutGauge flags": "Flag OutGauge",
        "OutGauge PLID": "PLID OutGauge",
        "Track": "Circuito",
        "Weather": "Meteo",
        "Wind": "Vento",
        "Viewed PLID": "PLID osservato",
        "Viewed car": "Auto osservata",
        "Session type": "Tipo di sessione",
        "Race laps (code)": "Giri gara (codice)",
        "Qualifying length": "Durata qualifiche",
        "LFS version": "Versione LFS",
        "Laps completed": "Giri completati",
        "Last lap time": "Tempo ultimo giro",
        "Last split 1": "Ultimo intertempo 1",
        "Last split 2": "Ultimo intertempo 2",
        "Last split 3": "Ultimo intertempo 3",
        "Last HLVC code": "Ultimo codice HLVC",
        "Last HLVC": "Ultima HLVC",
        "Last HLVC speed": "Velocità ultima HLVC",
        "Handicap mass": "Zavorra",
        "Intake restriction": "Restrizione aspirazione",
        "Tyre compounds": "Mescole gomme",
        "Object hits": "Urti con oggetti",
        "Pit stops": "Soste ai box",
        "Session number": "Numero sessione",
        "Susp. travel": "Escursione sosp.",
        "Vert. load": "Carico vert.",
        "Slip ratio": "Rapporto di slittamento",
        "tan(α)": "tan(α)",
        "Force X (car)": "Forza X (auto)",
        "Force Y (car)": "Forza Y (auto)",
        "Tyre long. force": "Forza long. pneumatico",
        "Tyre lat. force": "Forza lat. pneumatico",
        "Wheel ω": "ω ruota",
        "Camber rel.": "Campanatura rel.",
        "Tyre air temp": "Temp. aria pneumatico",
        "Slip frac": "Quota in slittamento",
        "Touching": "Contatto a terra",
        "Wheel steer": "Sterzata ruota",
        "Friction use": "Uso dell’attrito",
        "Tyre work": "Lavoro pneumatico",
        "Susp. speed": "Velocità sosp.",
        "Lockup": "Bloccaggio",
        "Wheelspin": "Pattinamento",
        "Sliding": "Scivolamento",
    },
    descriptions={
        "LFS clock of the sample": "Istante del campione secondo l’orologio di LFS",
        "Distance the car has travelled since the start/finish line": "Distanza percorsa dall’auto dalla linea di partenza e arrivo",
        "Position on the track ruler; wraps to 0 once per lap": "Posizione lungo il tracciato, torna a 0 una volta per giro",
        "Speedometer (from wheel rotation): drops under lock-up, overshoots under wheelspin": (
            "Tachimetro basato sulla rotazione delle ruote. Sottostima nei bloccaggi e "
            "sovrastima nei pattinamenti"
        ),
        "Speed over the ground: magnitude of the OutSim velocity vector": "Velocità al suolo data dal modulo del vettore velocità di OutSim",
        "Engine speed": "Regime motore",
        "Canonical LFS gear (-1=R, 0=N, 1..N=forward)": "Marcia nella convenzione di LFS (−1 = R, 0 = N, da 1 in su = marce avanti)",
        "OutGauge gear byte: 0=R, 1=N, 2=1st (see gear_lfs)": "Byte della marcia di OutGauge (0 = R, 1 = N, 2 = prima, vedi gear_lfs)",
        "Gear as text: R, N, 1, 2, ...": "Marcia come testo (R, N, 1, 2, …)",
        "Fuel level (0..1)": "Livello del carburante (0–1)",
        "Turbo boost": "Pressione di sovralimentazione",
        "Always 0 in LFS. No usable OutGauge reading": "In LFS vale sempre 0. Nessun dato utilizzabile da OutGauge",
        "Engine angular velocity (rpm × 2π/60)": "Velocità angolare del motore (rpm × 2π/60)",
        "Engine torque available at full throttle at the current revs": "Coppia motrice disponibile a pieno gas al regime attuale",
        "Throttle pedal (0..1)": "Pedale dell’acceleratore (0–1)",
        "Brake pedal (0..1)": "Pedale del freno (0–1)",
        "Clutch pedal (0..1)": "Pedale della frizione (0–1)",
        "Throttle input from OutSim (0..1)": "Comando acceleratore da OutSim (0–1)",
        "Brake input from OutSim (0..1)": "Comando freno da OutSim (0–1)",
        "Clutch input from OutSim (0..1)": "Comando frizione da OutSim (0–1)",
        "Steering input as road-wheel angle (+ = left); not the steering-wheel angle": (
            "Angolo di sterzata richiesto alle ruote (+ = sinistra), diverso dall’angolo del "
            "volante"
        ),
        "Handbrake input (0..1)": "Comando del freno a mano (0–1)",
        "Steering torque on the front wheels (LFS force feedback is proportional to it)": (
            "Coppia sterzante sulle ruote anteriori, a cui è proporzionale il force feedback di LFS"
        ),
        "World X (east) component of the angular velocity; not a roll or pitch rate": (
            "Componente X globale (est) della velocità angolare, distinta dalle velocità di "
            "rollio e beccheggio"
        ),
        "World Y (north) component of the angular velocity; not a roll or pitch rate": (
            "Componente Y globale (nord) della velocità angolare, distinta dalle velocità di "
            "rollio e beccheggio"
        ),
        "+ = anticlockwise from above (turning left)": "+ = senso antiorario visto dall’alto (curva a sinistra)",
        "Car frame: rotation about the car's nose (+ = right side going down)": (
            "Assi dell’auto, rotazione attorno all’asse longitudinale (+ = lato destro che scende)"
        ),
        "Car frame: rotation about the car's lateral axis (+ = nose going up)": "Assi dell’auto, rotazione attorno all’asse trasversale (+ = muso che sale)",
        "Anticlockwise from above; 0 = nose along world +Y": (
            "Senso antiorario visto dall’alto, 0 = muso lungo +Y globale"
        ),
        "+ = nose up; includes the road gradient": "+ = muso in alto, include la pendenza della pista",
        "+ = right side down; includes the road banking": "+ = lato destro in basso, include l’inclinazione trasversale della pista",
        "World X (east) component; not the car's longitudinal axis": (
            "Componente X globale (est), distinta da quella longitudinale dell’auto"
        ),
        "World Y (north) component; not the car's lateral axis": (
            "Componente Y globale (nord), distinta da quella laterale dell’auto"
        ),
        "World Z, + = up (gravity not included)": "Asse Z globale, + = in alto (gravità esclusa)",
        "Longitudinal acceleration, positive towards the front of the car": "Accelerazione longitudinale, positiva verso l’anteriore dell’auto",
        "Car frame: +right": "Assi dell’auto, + verso destra",
        "World X (east) velocity": "Velocità lungo X globale (est)",
        "World Y (north) velocity": "Velocità lungo Y globale (nord)",
        "World Z (up) velocity": "Velocità lungo Z globale (alto)",
        "Car frame: +forward": "Assi dell’auto, + in avanti",
        "Car frame: +right (sideways motion)": "Assi dell’auto, + verso destra (moto laterale)",
        "World X (east) position": "Posizione X globale (est)",
        "World Y (north) position": "Posizione Y globale (nord)",
        "World Z (up) position": "Posizione Z globale (alto)",
        "Body yaw rate (z)": "Velocità di imbardata della scocca (z)",
        "Neutral-steer yaw rate from steered angle": "Velocità di imbardata a comportamento neutro ricavata dall’angolo di sterzata",
        "Missing share of the neutral-steer yaw rate: + understeer, − oversteer": (
            "Quota mancante rispetto alla velocità di imbardata neutra (+ sottosterzo, − "
            "sovrasterzo)"
        ),
        "atan2(v_lat, v_long); + = moving towards the car's right; NaN below 2 m/s": (
            "atan2(v_lat, v_long), + = spostamento verso la destra dell’auto, NaN sotto 2 m/s"
        ),
        "Load moved front → rear, from the wheel loads (+accel, −brake)": (
            "Carico trasferito dall’anteriore al posteriore, dai carichi sulle ruote (+ "
            "accelerazione, − frenata)"
        ),
        "Load moved right → left, from the wheel loads (+ in right-handers)": (
            "Carico trasferito da destra a sinistra, dai carichi sulle ruote (+ nelle curve a "
            "destra)"
        ),
        "Load moved front → rear, rigid-body estimate m·a_long·h/L": (
            "Trasferimento anteriore → posteriore, stima a corpo rigido m·a_long·h/L"
        ),
        "Load moved right → left, rigid-body estimate m·a_lat·h/track": (
            "Trasferimento destra → sinistra, stima a corpo rigido m·a_lat·h/carreggiata"
        ),
        "Sum of vertical loads": "Somma dei carichi verticali",
        "Front axle share of the total load": "Quota del carico totale sull’asse anteriore",
        "Left side share of the total load": "Quota del carico totale sul lato sinistro",
        "FL + RR share of the total load (cross weight)": "Quota del carico totale su FL + RR (peso incrociato)",
        "Front share of net longitudinal tyre force with brake input above 5 %": (
            "Quota anteriore della forza longitudinale netta degli pneumatici con il pedale "
            "del freno oltre il 5 %"
        ),
        "Absolute steering torque divided by the reference torque": (
            "Valore assoluto della coppia allo sterzo diviso per la coppia di riferimento"
        ),
        "d(input_steer)/dt": "d(input_steer)/dt",
        "Steering direction changes of at least 0.5° (road wheels) per second": "Cambi di direzione dello sterzo di almeno 0,5° alle ruote, al secondo",
        "d(throttle)/dt": "d(throttle)/dt",
        "d(brake)/dt": "d(brake)/dt",
        "throttle>0.05 ∧ brake>0.05 at the same time": "throttle>0.05 ∧ brake>0.05 contemporaneamente",
        "sqrt(a_long²+a_lat²)/g; friction-circle headline magnitude": "sqrt(a_long²+a_lat²)/g, intensità risultante sul cerchio di aderenza",
        "Mean front-axle suspension compression": "Compressione media delle sospensioni anteriori",
        "Mean rear-axle suspension compression": "Compressione media delle sospensioni posteriori",
        "Mean front suspension compression minus mean rear compression": "Compressione media anteriore meno quella posteriore",
        "Mean |tan(α)| at the front minus the rear. Small-angle approximation": (
            "Media di |tan(α)| anteriore meno quella posteriore. Approssimazione per piccoli angoli"
        ),
        "Estimated braking power from net longitudinal tyre force and speed": (
            "Potenza frenante stimata dalla forza longitudinale netta degli pneumatici e "
            "dalla velocità"
        ),
        "Throttle direction changes of at least 2 % of travel per second": (
            "Inversioni del movimento dell’acceleratore di almeno il 2 % della corsa, al secondo"
        ),
        "throttle<0.05 ∧ brake<0.05 ∧ ground speed>3 m/s": "throttle<0.05 ∧ brake<0.05 ∧ velocità al suolo>3 m/s",
        "brake × |input_steer| combines brake and steering inputs": "brake × |input_steer| combina i comandi di freno e sterzo",
        "Suspension roll per g of lateral acceleration (+ = rolls away from the corner)": (
            "Rollio delle sospensioni per g di accelerazione laterale (+ = verso l’esterno "
            "della curva)"
        ),
        "Suspension pitch per g of longitudinal acceleration (+ = dive / squat)": (
            "Beccheggio delle sospensioni per g di accelerazione longitudinale (+ = "
            "affondamento anteriore o posteriore)"
        ),
        "Longitudinal acceleration corrected for the slope of the track": (
            "Accelerazione longitudinale corretta per la pendenza del circuito"
        ),
        "Direction of travel, atan2(vel_y, vel_x): anticlockwise from world +X": (
            "Direzione di marcia, atan2(vel_y, vel_x) in senso antiorario da +X globale"
        ),
        "Direction of travel minus track direction (+ = heading to the track's left)": (
            "Direzione di marcia meno direzione del tracciato (+ = verso sinistra rispetto "
            "alla pista)"
        ),
        "Nearest row of the track table (0 = finish node)": "Riga più vicina della tabella del circuito (0 = nodo del traguardo)",
        "Distance along the track line from the finish node": "Distanza lungo la linea del circuito dal nodo del traguardo",
        "Height of the track line, interpolated": "Quota interpolata della linea del circuito",
        "Direction of the track line, interpolated": "Direzione interpolata della linea del circuito",
        "+left, -right": "+ sinistra, − destra",
        "1/|curvature|, capped at 1e6 m": "1/|curvatura|, limitato a 1e6 m",
        "100 · rise / horizontal run": "100 · dislivello / distanza orizzontale",
        "Width of the drive corridor, interpolated": "Larghezza interpolata della sede percorribile",
        "Signed distance to the track line, + = right": "Distanza con segno dalla linea del circuito, + = destra",
        "Geometry segment index": "Indice del tratto nella geometria del circuito",
        "straight, left or right": "rettilineo, curva a sinistra o a destra",
        "OutGauge DashLights: lamps this dashboard has (DL_x bit mask)": (
            "DashLights di OutGauge, spie presenti sul quadro strumenti (maschera di bit DL_x)"
        ),
        "OutGauge ShowLights: lamps currently on (DL_x bit mask)": "ShowLights di OutGauge, spie attualmente accese (maschera di bit DL_x)",
        "Lit while traction control intervenes, and all the time when it is switched off": (
            "Accesa quando interviene il controllo di trazione e fissa quando è disattivato"
        ),
        "Lit while ABS intervenes, and all the time when it is switched off": (
            "Accesa quando interviene l’ABS e fissa quando è disattivato"
        ),
        "Handbrake lamp lit": "Spia del freno a mano accesa",
        "Pit speed limiter lamp lit": "Spia del limitatore box accesa",
        "Oil pressure warning lamp lit": "Spia della pressione dell’olio accesa",
        "Battery warning lamp lit": "Spia della batteria accesa",
        "Left turn signal lit": "Indicatore di direzione sinistro acceso",
        "Right turn signal lit": "Indicatore di direzione destro acceso",
        "Full beam lamp lit": "Spia degli abbaglianti accesa",
        "Shift light lit": "Spia di cambio marcia accesa",
        "Car code from OutGauge (e.g. XFG, or a mod's id)": "Codice auto da OutGauge (ad es. XFG o ID di una mod)",
        "OG_x bits: keys held, display units": "Bit OG_x per tasti premuti e unità visualizzate",
        "Player id of the car OutGauge reports": "ID del pilota dell’auto indicata da OutGauge",
        "Track code from InSim (e.g. BL1)": "Codice circuito da InSim (ad es. BL1)",
        "InSim weather index of the track (0, 1, 2...)": "Indice meteo del circuito da InSim (0, 1, 2, …)",
        "InSim wind setting: 0 = off, 1 = weak, 2 = strong": "Vento secondo InSim (0 = assente, 1 = debole, 2 = forte)",
        "InSim player id of the viewed car": "ID InSim del pilota dell’auto osservata",
        "Car of the viewed player": "Auto del pilota osservato",
        "InSim RaceInProg: 0 = no race, 1 = race, 2 = qualifying": "RaceInProg di InSim (0 = nessuna gara, 1 = gara, 2 = qualifiche)",
        (
            "InSim RaceLaps codes. 0 = practice, 1–99 = lap count, 100–190 = 100–1000 laps "
            "in steps of 10, 191–238 = 1–48 hours, 255 = timing off"
        ): (
            "Codici RaceLaps di InSim. 0 = prove, 1–99 = numero di giri, 100–190 = da 100 a "
            "1000 giri a passi di 10, 191–238 = da 1 a 48 ore, 255 = cronometraggio "
            "disattivato"
        ),
        "InSim QualMins (0 in a race)": "QualMins di InSim (0 in gara)",
        "LFS version reported by InSim": "Versione di LFS indicata da InSim",
        "Laps completed by the viewed car": "Giri completati dall’auto osservata",
        "Last lap time from InSim": "Ultimo tempo sul giro da InSim",
        "Last split 1 time from InSim": "Ultimo tempo al primo intermedio da InSim",
        "Last split 2 time from InSim": "Ultimo tempo al secondo intermedio da InSim",
        "Last split 3 time from InSim": "Ultimo tempo al terzo intermedio da InSim",
        "Last hot-lap violation: 0 ground, 1 wall, 4 speeding, 5 out of bounds": (
            "Ultima infrazione in hotlap (0 = terreno, 1 = muro, 4 = eccesso di velocità, 5 = "
            "fuori dai limiti)"
        ),
        "Last hot-lap violation, as text": "Ultima infrazione in hotlap come testo",
        "Car speed at the last hot-lap violation": "Velocità dell’auto all’ultima infrazione in hotlap",
        "Added mass handicap": "Massa aggiunta come penalizzazione",
        "Intake restriction handicap": "Restrizione dell’aspirazione come penalizzazione",
        "InSim compound codes, rear-left|rear-right|front-left|front-right": (
            "Codici delle mescole InSim, posteriore sinistra|posteriore destra|anteriore "
            "sinistra|anteriore destra"
        ),
        "Object hits counted so far in the capture": "Urti con oggetti contati finora nella registrazione",
        "Pit stops counted so far in the capture": "Soste ai box contate finora nella registrazione",
        "Session counter. A race restart or InSim reconnection starts a new lap sequence": (
            "Contatore di sessione. Il riavvio di una gara o la riconnessione di InSim avvia "
            "una nuova sequenza di giri"
        ),
        "Compression from unloaded": "Compressione rispetto alla posizione a ruota scarica",
        "Load perpendicular to the surface": "Carico perpendicolare alla superficie",
        "Longitudinal slip (+drive, -brake)": "Slittamento longitudinale (+ trazione, − frenata)",
        "Tangent of the tyre slip angle": "Tangente dell’angolo di deriva dello pneumatico",
        "Wheel force towards the car's right (car axes)": "Forza della ruota verso destra rispetto all’auto",
        "Wheel force forwards (car axes)": "Forza della ruota in avanti rispetto all’auto",
        "Wheel angular velocity": "Velocità angolare della ruota",
        "Wheel lean relative to the road": "Inclinazione della ruota rispetto alla pista",
        "Temperature of the air inside the tyre": "Temperatura dell’aria all’interno dello pneumatico",
        "Sliding contact fraction": "Frazione dell’impronta a terra in slittamento",
        "1 = the tyre touches the ground": "1 = lo pneumatico tocca terra",
        "Steer angle incl. Ackermann and toe (+ left)": "Angolo di sterzata con Ackermann e convergenza (+ sinistra)",
        "Force along the tyre's rolling direction (+drive, -brake)": "Forza lungo la direzione di rotolamento dello pneumatico (+ trazione, − frenata)",
        "Force across the tyre (+ = towards its right)": "Forza trasversale sullo pneumatico (+ = verso la sua destra)",
        "Share of the tyre's friction ellipse in use (tyre μ × measured load); NaN when unloaded": (
            "Quota utilizzata dell’ellisse di aderenza (μ dello pneumatico × carico "
            "misurato), NaN a ruota scarica"
        ),
        "Estimated power loss from tyre slip": "Potenza dissipata stimata per slittamento dello pneumatico",
        "Damper velocity (>0 bump, <0 rebound)": "Velocità dell’ammortizzatore (>0 compressione, <0 estensione)",
        "Lock-up detected from negative slip and sliding contact": (
            "Bloccaggio rilevato da slittamento negativo e scorrimento dell’impronta a terra"
        ),
        "Wheelspin detected from positive slip and sliding contact": (
            "Pattinamento rilevato da slittamento positivo e scorrimento dell’impronta a terra"
        ),
        "Lateral slide detected from slip angle and sliding contact": (
            "Scivolamento laterale rilevato dall’angolo di deriva e dallo scorrimento "
            "dell’impronta a terra"
        ),
    },
    headings={
        "Engineer focus": "Per l’ingegnere",
        "Driver focus": "Per il pilota",
        "How to read it": "Come leggerlo",
    },
    explanations=ChannelHelp(
        columns={
            "speed_ms": (
                "Velocità del tachimetro fornita da OutGauge in m/s. Dipende dalla rotazione "
                "delle ruote e può essere troppo bassa in caso di bloccaggio o troppo alta in "
                "caso di pattinamento. Per confrontare i giri usa ground_speed_ms se "
                "disponibile."
            ),
            "ground_speed_ms": (
                "Velocità al suolo in m/s ricavata dal vettore velocità di OutSim, inclusa la "
                "componente verticale se disponibile. Confronta la velocità minima in curva con "
                "quella in un punto fisso in uscita. Una maggiore velocità alla corda può "
                "costare tempo in uscita. Se il valore differisce da speed_ms, controlla lo "
                "slittamento delle ruote."
            ),
            "rpm": (
                "Regime del motore in giri/min fornito da OutGauge. Un tratto piatto al "
                "regime massimo può indicare l’intervento del limitatore. Sullo stesso "
                "rettilineo confronta il calo di regime a ogni passaggio alla marcia "
                "superiore e il tempo necessario per riprendere ad accelerare."
            ),
            "gear_lfs": (
                "Marcia di OutGauge convertita in −1 per la retromarcia, 0 per la folle e da "
                "1 in su per le marce avanti. Confronta le scalate con il rilascio del freno, "
                "il regime motore e lo slittamento delle ruote motrici."
            ),
            "fuel": (
                "OutGauge indica la frazione di carburante rimasta nel serbatoio, da 0 a 1. "
                "Confronta due letture a un giro completo di distanza per stimare il consumo. "
                "Un aumento improvviso ai box suggerisce un rifornimento. Escludi quel giro "
                "dalla media."
            ),
            "eng_temp_c": (
                "LFS invia sempre 0 nel campo EngTemp di OutGauge. Il canale non indica la "
                "temperatura del motore né eventuali surriscaldamenti."
            ),
            "oil_temp_c": (
                "LFS invia sempre 0 nel campo OilTemp di OutGauge. La temperatura dell’olio "
                "non è disponibile."
            ),
            "oil_pressure_bar": (
                "LFS invia sempre 0 nel campo OilPressure di OutGauge. Per la spia del "
                "cruscotto consulta dl_oil_warn. Questo canale non misura la pressione."
            ),
            "gear": (
                "Byte grezzo di OutGauge (0 = retromarcia, 1 = folle, 2 = prima, ecc.). Per "
                "grafici e confronti usa gear_lfs (−1 = R, 0 = N, 1 = prima)."
            ),
            "engine_ang_vel_rads": (
                "Velocità angolare del motore in rad/s fornita da OutSim. Per convertire il "
                "regime usa rpm × 2π / 60. Confronta i segnali nello stesso istante, perché "
                "OutGauge e OutSim possono aggiornarsi a frequenze diverse."
            ),
            "max_torque_at_vel_nm": (
                "Coppia disponibile a pieno gas al regime attuale in N·m secondo OutSim. "
                "Moltiplicala per engine_ang_vel_rads per ottenere la potenza disponibile in "
                "watt. A carico parziale la coppia richiesta può essere inferiore."
            ),
            "turbo_bar": (
                "Pressione di sovralimentazione in bar oltre la pressione atmosferica. "
                "Confrontane la salita a parità di regime, marcia e apertura del gas. Un calo "
                "può coincidere con un rilascio o una cambiata. La sola traccia non basta per "
                "stabilirne la causa."
            ),
            "throttle": (
                "Posizione dell’acceleratore fornita da OutGauge, da 0 a 1. Confronta la prima "
                "riapertura del gas in uscita con il punto da cui riesci a tenere il pedale a "
                "fondo. Se devi alleggerire più volte il gas, controlla il pattinamento delle "
                "ruote motrici."
            ),
            "brake": (
                "Posizione del pedale del freno fornita da OutGauge, da 0 a 1. Confronta "
                "l’inizio della frenata e il rilascio del pedale con l’inserimento in curva. Il "
                "pedale a fondo non conferma da solo un bloccaggio o l’intervento dell’ABS. "
                "Controlla lo slittamento delle ruote e la spia ABS."
            ),
            "clutch": (
                "Posizione del pedale della frizione fornita da OutGauge, da 0 a 1. Confronta "
                "il rilascio con il regime del motore e la velocità delle ruote motrici in "
                "partenza e durante le cambiate. Il solo pedale non misura lo slittamento "
                "della frizione."
            ),
            "input_steer": (
                "Angolo di sterzata richiesto alle ruote in radianti, positivo verso "
                "sinistra. Il volante che impugni può ruotare di più. A velocità simili "
                "confronta input_steer con l’angolo di ogni ruota anteriore e la velocità di "
                "imbardata."
            ),
            "steer_torque_nm": (
                "Coppia attorno agli assi di sterzata delle ruote anteriori in N·m. LFS la "
                "usa per il force feedback. La coppia percepita al volante dipende "
                "dall’hardware e dalle impostazioni. Se la traccia scende mentre aumenti lo "
                "sterzo, confronta carico, deriva e forza laterale all’anteriore."
            ),
            "input_handbrake": (
                "Comando del freno a mano da 0 a 1. Confrontane l’uso con la velocità delle "
                "ruote posteriori e la velocità di imbardata, soprattutto nelle curve strette."
            ),
            "accel_x": (
                "Accelerazione (m/s²) lungo l’asse fisso X di OutSim, orientato a est "
                "indipendentemente dalla direzione dell’auto. Combina frenata e percorrenza "
                "di curva secondo l’orientamento del veicolo. Usa accel_long_mps2 e "
                "accel_lat_mps2 per separare le due componenti."
            ),
            "accel_y": (
                "Accelerazione (m/s²) lungo l’asse fisso Y di OutSim, orientato a nord "
                "indipendentemente dalla direzione dell’auto. Per le accelerazioni laterale e "
                "longitudinale dell’auto usa accel_lat_mps2 e accel_long_mps2."
            ),
            "accel_long_mps2": (
                "Accelerazione orizzontale lungo l’asse dell’auto in m/s², positiva in "
                "avanti. Un valore negativo può dipendere da frenata, rilascio, resistenza "
                "aerodinamica o salita. Confronta pedali, velocità e pendenza."
            ),
            "accel_lat_mps2": (
                "Accelerazione orizzontale trasversale in m/s², positiva a destra e negativa "
                "a sinistra. Tracciala in funzione di accel_long_mps2 per vedere come si "
                "combinano frenata e curva. I picchi dipendono da velocità, traiettoria e "
                "inclinazione della pista. Da soli non misurano il margine di aderenza."
            ),
            "vel_long_mps": (
                "Componente orizzontale della velocità lungo l’asse dell’auto in m/s, "
                "negativa in retromarcia. Un movimento laterale o verticale può ridurne il "
                "valore assoluto rispetto alla velocità al suolo."
            ),
            "vel_lat_mps": (
                "Componente orizzontale della velocità trasversale in m/s, positiva a destra. "
                "Controlla beta_deg e la velocità longitudinale per distinguere una "
                "variazione della deriva da un cambio di velocità."
            ),
            "accel_z": (
                "Accelerazione verticale in m/s², positiva verso l’alto. Su una pista piana e "
                "liscia resta vicina allo zero. Confronta i picchi su sconnessioni, cordoli e "
                "dossi con l’escursione delle sospensioni e i carichi sulle ruote."
            ),
            "ang_vel_z": (
                "Velocità angolare attorno all’asse verticale in rad/s da OutSim, positiva in "
                "senso antiorario vista dall’alto. Una rotazione a sinistra dà un’imbardata "
                "positiva. Usa understeer_index per il confronto con il riferimento "
                "geometrico."
            ),
            "ang_vel_x": (
                "Componente della velocità angolare (rad/s) lungo l’asse fisso X di OutSim. "
                "L’asse punta sempre a est. La misura combina rollio e beccheggio secondo "
                "l’orientamento dell’auto. Usa roll_rate_rads e pitch_rate_rads per "
                "distinguerli."
            ),
            "ang_vel_y": (
                "Componente della velocità angolare (rad/s) lungo l’asse fisso Y di OutSim. "
                "L’asse punta sempre a nord. La misura combina rollio e beccheggio secondo "
                "l’orientamento dell’auto. Usa roll_rate_rads e pitch_rate_rads per "
                "distinguerli."
            ),
            "roll_rate_rads": (
                "Velocità di rollio (rad/s) ottenuta proiettando la velocità angolare di "
                "OutSim sull’asse longitudinale rivolto in avanti. È positiva quando il lato "
                "destro scende, come all’ingresso di una curva a sinistra. In una chicane "
                "confronta i picchi con le inversioni dello sterzo e il trasferimento di "
                "carico laterale."
            ),
            "pitch_rate_rads": (
                "Velocità di beccheggio (rad/s) ottenuta proiettando la velocità angolare di "
                "OutSim sull’asse trasversale. È positiva quando il muso sale. Cerca picchi "
                "negativi in frenata e positivi in accelerazione. Influiscono anche dossi e "
                "avvallamenti. Confronta pedali ed escursione di ciascun asse."
            ),
            "pitch": (
                "Beccheggio del telaio in radianti, positivo quando il muso si alza. La "
                "pendenza della pista influisce sulla misura. Usa "
                "chassis_pitch_per_long_g_rad_per_g per studiare il beccheggio partendo "
                "dall’escursione delle sospensioni."
            ),
            "roll": (
                "Rollio del telaio in radianti, positivo quando il lato destro si abbassa. La "
                "misura comprende l’inclinazione trasversale della pista. Per studiare il "
                "rollio della scocca confronta le escursioni dei due lati o usa "
                "chassis_roll_per_lat_g_rad_per_g."
            ),
            "heading": (
                "Orientamento del muso dell’auto nelle coordinate globali (rad). Si misura in "
                "senso antiorario dall’alto, con zero su +Y (nord della mappa LFS) e ritorno "
                "a ±π. È più facile da interpretare sulla mappa. La sola traccia nel tempo è "
                "poco indicativa."
            ),
            "current_lap_dist_m": (
                "Distanza percorsa dalla linea del traguardo (m) secondo OutSim. Una "
                "traiettoria larga allunga il giro. Dopo una partenza dalla griglia il valore "
                "resta fermo per tutto il primo giro. Usa indexed_distance_m per allineare le "
                "curve di giri diversi."
            ),
            "indexed_distance_m": (
                "Posizione sulla scala fissa del circuito (m) secondo OutSim. Uno stesso "
                "punto ha lo stesso valore indipendentemente dalla traiettoria. La misura "
                "torna a 0 vicino al traguardo a ogni giro e funziona fin dal primo giro. È "
                "l’asse orizzontale consigliato per confrontare i giri."
            ),
            "yaw_rate_rads": (
                "Velocità di imbardata attorno all’asse verticale in rad/s, positiva verso "
                "sinistra. Confrontala con yaw_rate_theoretical_rads e understeer_index a "
                "velocità e angoli di sterzo simili."
            ),
            "yaw_rate_theoretical_rads": (
                "Riferimento geometrico in rad/s, v × tan(δ) / passo. δ è l’angolo di "
                "sterzata richiesto alle ruote. Studio usa la velocità al suolo o, in "
                "mancanza, il tachimetro. Una stima errata del passo o lo slittamento delle "
                "ruote quando si usa il tachimetro possono falsare il risultato."
            ),
            "beta_deg": (
                "Angolo di assetto del veicolo in gradi, atan2(v_lat, v_long). È positivo se "
                "l’auto si sposta verso la propria destra e negativo verso sinistra. "
                "Confronta la stessa curva a parità di velocità. Una variazione brusca può "
                "segnalare una sbandata. Valore assente sotto 2 m/s di velocità orizzontale."
            ),
            "beta_rad": (
                "Angolo di assetto dell’auto in radianti, atan2(v_lat, v_long) nel riferimento "
                "del veicolo. È positivo se l’auto si sposta verso la propria destra. Sotto 2 "
                "m/s di velocità orizzontale il dato non è disponibile. Consulta beta_deg per "
                "leggere l’angolo in gradi."
            ),
            "understeer_index": (
                "d × (yaw_theoretical − yaw_measured) / |yaw_theoretical|. d assume il segno "
                "della velocità di imbardata misurata o di quella teorica se la misura è "
                "inferiore a 0,02 rad/s in valore assoluto. In entrambe le direzioni 0 "
                "corrisponde al riferimento. Il segno positivo suggerisce sottosterzo, quello "
                "negativo sovrasterzo. +1 indica rotazione nulla. Sotto −1 l’auto ruota in "
                "direzione opposta alla sterzata. Valore assente sotto 5 m/s o con angoli di "
                "sterzata inferiori a 0,02 rad."
            ),
            "transfer_long_n_real": (
                "Trasferimento di carico longitudinale in N. Studio moltiplica il carico "
                "totale sulle quattro ruote per la frazione di peso che grava "
                "sull’avantreno a vettura ferma e sottrae il carico attuale sull’asse "
                "anteriore. Un valore positivo indica un trasferimento verso il posteriore, "
                "uno negativo verso l’anteriore. Confronta gli stessi tratti di più giri "
                "con transfer_long_n_theoretical, che usa l’accelerazione e i dati "
                "dell’auto. Lo scarto da solo non ne indica la causa."
            ),
            "transfer_lat_n_real": (
                "Trasferimento laterale misurato (N) da destra a sinistra, (carico sinistro − "
                "carico destro) / 2. Positivo nelle curve a destra, dove le ruote sinistre "
                "sono esterne, negativo a sinistra. Sovrapponi transfer_lat_n_theoretical (m "
                "· a_lat · h_cg / carreggiata). Confronta i carichi destro e sinistro di "
                "ciascun asse per determinarne il contributo."
            ),
            "transfer_long_n_theoretical": (
                "Trasferimento longitudinale di un corpo rigido (N), m · a_long · h_cg / "
                "passo. Positivo in accelerazione (carico verso il posteriore), negativo in "
                "frenata. Stessa definizione e stesso segno di transfer_long_n_real per "
                "sovrapporre le due curve."
            ),
            "transfer_lat_n_theoretical": (
                "Trasferimento laterale di un corpo rigido (N), m · a_lat · h_cg / "
                "carreggiata media. Positivo nelle curve a destra (carico a sinistra). Stessa "
                "definizione e stesso segno di transfer_lat_n_real per sovrapporre le due "
                "curve."
            ),
            "load_total_n": (
                "Somma dei carichi verticali sulle quattro ruote in N. Osserva le variazioni "
                "su dossi e avvallamenti. Verifica carico e indicatore di contatto di ogni "
                "ruota per capire se si stacca da terra."
            ),
            "load_front_frac": (
                "Carico sull’asse anteriore diviso per il carico verticale totale. Confronta "
                "il valore in rettilineo a velocità costante con il massimo in frenata a "
                "velocità simile. La deportanza e la distribuzione dei pesi influiscono sul "
                "riferimento."
            ),
            "load_left_frac": (
                "Quota del carico totale sostenuta dal lato sinistro (da 0 a 1). Le curve a "
                "destra caricano questo lato. L’entità dipende dall’accelerazione laterale e "
                "dall’altezza del baricentro."
            ),
            "load_diag_fl_rr_frac": (
                "(FL + RR) / carico verticale totale. Confronta la diagonale con il suo "
                "valore su un rettilineo liscio. Curve, cordoli e sconnessioni possono "
                "modificare il rapporto. Uno scarto da 0,5 non dimostra da solo una torsione "
                "del telaio."
            ),
            "brake_bias_front_real": (
                "Somma delle forze longitudinali degli pneumatici anteriori divisa per quella "
                "dei quattro pneumatici. Disponibile oltre il 5 % di freno se il totale non è "
                "nullo. Forze opposte tra gli assi possono produrre valori fuori "
                "dall’intervallo 0–1. La ripartizione misurata agli pneumatici può differire "
                "dalla regolazione dei freni."
            ),
            "ffb_load_ratio": (
                "Valore assoluto della coppia allo sterzo diviso per una coppia di "
                "riferimento. Si usa prima quella specificata nel calcolo, poi "
                "steer_torque_ref_nm dell’auto o, in mancanza, il percentile 99,5 dei valori "
                "assoluti, di solito su un giro. Per confrontare i giri usa un riferimento "
                "comune. Superare 1 non dimostra che il force feedback sia saturo."
            ),
            "steer_rate_rads": (
                "Variazione dell’angolo di sterzata richiesto alle ruote in rad/s. Positiva "
                "verso sinistra, negativa verso destra. Confronta le variazioni brusche con "
                "la velocità di imbardata e la traiettoria."
            ),
            "throttle_rate_per_s": (
                "Variazione dell’acceleratore al secondo. Positiva quando premi, negativa "
                "quando rilasci. Un valore di 1/s mantenuto per un secondo corrisponde "
                "all’intera corsa del pedale. Confronta i picchi con lo slittamento delle "
                "ruote motrici."
            ),
            "brake_rate_per_s": (
                "Variazione del comando freno al secondo. Positiva quando premi, negativa "
                "quando rilasci. Confronta il rilascio con lo sterzo e i carichi anteriori "
                "per capire quanto la frenata si prolunga in inserimento."
            ),
            "overlap_brake_throttle": (
                "Attivo quando i comandi di freno e acceleratore superano entrambi il 5 %. "
                "Verifica dove avviene la sovrapposizione e quanto dura. Distingui il breve "
                "colpo di gas in scalata dalla pressione simultanea prolungata in curva."
            ),
            "steer_reversal_rate_hz": (
                "Inversioni dello sterzo al secondo, misurate per impostazione predefinita su "
                "un secondo. Un’inversione conta quando le ruote si spostano di almeno 0,5° "
                "in senso opposto. Confronta la stessa curva in più giri per distinguere le "
                "correzioni ripetute da un cambio di direzione previsto."
            ),
            "g_total_g": (
                "Accelerazione orizzontale combinata in g, √(a_long² + a_lat²) / g. Riassume "
                "l’effetto di frenata, accelerazione e curva. Confronta a velocità e "
                "traiettorie simili. Per stimare quanta aderenza usa ogni pneumatico "
                "controlla le sue forze e il carico."
            ),
            "susp_compression_front_avg_m": (
                "Compressione media delle due sospensioni anteriori in metri. Confronta i "
                "valori prima e durante la frenata. Un aumento della compressione può ridurre "
                "l’altezza da terra senza dimostrare che il fondo tocchi la pista."
            ),
            "susp_compression_rear_avg_m": (
                "Compressione media delle due sospensioni posteriori in metri. Alla "
                "riapertura del gas confrontane la variazione con quella dell’anteriore e con "
                "i carichi posteriori. L’altezza da terra dipende anche dalla geometria "
                "dell’auto."
            ),
            "rake_compression_m": (
                "Compressione media anteriore meno quella posteriore, in metri. Un valore "
                "positivo indica sospensioni anteriori più compresse. Studia il beccheggio in "
                "base alle variazioni rispetto a un riferimento stabile. La compressione a "
                "riposo può differire fra i due assi."
            ),
            "slip_angle_balance_rad": (
                "Media di |tan(α)| all’anteriore meno quella al posteriore. Per piccoli "
                "angoli di deriva, tan(α) ≈ α in radianti. Un valore positivo indica più "
                "deriva all’anteriore, uno negativo al posteriore. Verifica carichi e "
                "imbardata prima di giudicare il bilanciamento."
            ),
            "brake_power_w": (
                "Oltre il 5 % di freno la potenza in watt vale max(0, −ΣF_long) × v. F_long è "
                "la forza longitudinale di ogni pneumatico. Studio usa la velocità al suolo "
                "o, in mancanza, il tachimetro. Al 5 % o meno la potenza è nulla. Integra nel "
                "tempo per confrontare l’energia di frenata in joule. Il canale non misura la "
                "temperatura dei dischi."
            ),
            "throttle_reversal_rate_hz": (
                "Inversioni del movimento dell’acceleratore al secondo, misurate per "
                "impostazione predefinita su un secondo. Un’inversione conta dopo almeno il 2 "
                "% di corsa in senso opposto. Un’apertura progressiva a gradini non conta. "
                "Confronta i rilasci ripetuti con lo slittamento delle ruote motrici."
            ),
            "coasting": (
                "Acceleratore e freno sono entrambi sotto il 5 % e la velocità supera 3 m/s. "
                "Studio usa la velocità al suolo o, se manca, quella del tachimetro. Confronta "
                "il tempo tra il rilascio del freno e la riapertura del gas. Il freno motore e "
                "la resistenza aerodinamica possono comunque rallentare l’auto."
            ),
            "trail_brake_intensity": (
                "Posizione del pedale del freno moltiplicata per il valore assoluto dell’angolo "
                "di sterzata richiesto alle ruote. Un valore diverso da zero segnala che il "
                "pilota sta frenando e sterzando insieme. Verifica carico e deriva "
                "all’anteriore per valutare la reazione dell’auto."
            ),
            "chassis_roll_per_lat_g_rad_per_g": (
                "Rollio stimato dall’escursione delle sospensioni destre e sinistre rispetto "
                "a un riferimento a bassa accelerazione, in rad/g. Positivo se la scocca si "
                "inclina verso l’esterno della curva. Visibile solo oltre 2 m/s² di "
                "accelerazione laterale in valore assoluto. Confronta le fasi stabili lontano "
                "dai cordoli."
            ),
            "chassis_pitch_per_long_g_rad_per_g": (
                "Beccheggio stimato dall’escursione delle sospensioni anteriori e posteriori "
                "rispetto a un riferimento a bassa accelerazione, in rad/g. Positivo se il "
                "muso affonda in frenata o il posteriore si abbassa in accelerazione. "
                "Visibile solo oltre 2 m/s² di accelerazione longitudinale in valore assoluto."
            ),
            "accel_x_road_mps2": (
                "Studio aggiunge g × sin(angolo di pendenza) ad accel_long_mps2 per "
                "compensare la pendenza. Puoi così confrontare l’accelerazione in salita e "
                "discesa. La resistenza aerodinamica e quella al rotolamento influiscono "
                "ancora sul risultato."
            ),
            "velocity_heading_rad": (
                "Direzione di marcia in radianti, atan2(vel_y, vel_x), misurata in senso "
                "antiorario dall’asse globale +X. L’orientamento dell’auto usa +Y. "
                "Disponibile solo oltre 1 m/s di velocità orizzontale. Usa yaw_misalign_rad "
                "per confrontarla con track_heading_rad."
            ),
            "yaw_misalign_rad": (
                "Direzione di marcia meno direzione della pista in radianti, tra −π e +π. Il "
                "segno positivo indica uno spostamento verso sinistra rispetto alla linea di "
                "riferimento, quello negativo verso destra. Zero indica moto parallelo nello "
                "stesso senso, qualunque sia lo scostamento laterale. Per l’angolo di assetto "
                "del veicolo vedi beta_deg."
            ),
            "track_node": (
                "Riga più vicina della tabella del circuito, numerata dal nodo del traguardo "
                "(riga 0). Questo intero è diverso dall’identificativo dei file di LFS. Utile "
                "come chiave di collegamento, poco adatto all’asse verticale di un grafico."
            ),
            "track_s_m": (
                "Distanza in metri lungo la linea di riferimento del circuito dal nodo del "
                "traguardo. Studio proietta su questa linea la posizione dell’auto. La "
                "distanza torna a zero al nodo. Usa lo stesso riferimento per entrambi i "
                "giri, perché la proiezione può differire da indexed_distance_m."
            ),
            "track_z_m": (
                "Quota della linea del circuito in corrispondenza dell’auto (m), interpolata "
                "fra i due nodi adiacenti."
            ),
            "track_heading_rad": (
                "Direzione della linea del circuito in corrispondenza dell’auto (rad), "
                "interpolata tra i nodi. Come velocity_heading_rad si misura in senso "
                "antiorario da +X. Il canale heading parte da +Y. yaw_misalign_rad fornisce "
                "la direzione di marcia rispetto alla linea."
            ),
            "track_curvature_1_per_m": (
                "Curvatura con segno κ della linea di riferimento in 1/m. Positiva a "
                "sinistra, negativa a destra e vicina a zero in rettilineo. Il raggio vale "
                "1/|κ|."
            ),
            "track_radius_m": (
                "Raggio della linea di riferimento in metri, 1/|κ|, limitato a 1000 km. Più "
                "il raggio è piccolo, più la curva è stretta. La tua traiettoria può avere un "
                "raggio diverso. Questo canale da solo non consente di prevedere la velocità "
                "di percorrenza."
            ),
            "track_slope_pct": (
                "Pendenza locale (%) calcolata in base al dislivello e alla distanza "
                "orizzontale lungo la pista. Positiva in salita. Si combina con "
                "accel_long_mps2 per correggere l’effetto della pendenza."
            ),
            "track_width_m": (
                "Larghezza della sede percorribile in metri, interpolata tra i nodi del "
                "circuito. I bordi possono differire dai margini dell’asfalto e dai limiti di "
                "pista applicati da LFS."
            ),
            "track_offset_m": (
                "Distanza perpendicolare alla linea del circuito (m). Positiva a destra nel "
                "senso di marcia, negativa a sinistra. Confronta i giri per capire dove "
                "sfrutti più pista. La larghezza è track_width_m ma la linea può essere "
                "decentrata."
            ),
            "segment_kind": (
                "Tipo di tratto attuale, straight (rettilineo), left (curva a sinistra) o "
                "right (curva a destra). Consente di raggruppare le statistiche per tipo di "
                "tratto."
            ),
            "segment_id": (
                "Identificativo intero del tratto attuale, rettilineo o curva. Il tratto 0 "
                "contiene il traguardo e copre entrambe le estremità del giro. Usalo per "
                "raggruppare le misure di ogni curva su più giri e stint."
            ),
            "dl_tc_active": (
                "Spia del controllo di trazione. Lampeggia quando il TC riduce la potenza. "
                "Accesa fissa indica che il TC è disattivato. Se gli interventi si ripetono "
                "in uscita, verifica lo slittamento delle ruote motrici quando riapri il gas "
                "e accelera con più gradualità. Sempre a 0 in assenza della spia."
            ),
            "dl_abs_active": (
                "Spia ABS. Lampeggia quando l’ABS riduce la pressione frenante. Accesa fissa "
                "indica che l’ABS è disattivato. Confronta freno e slittamento delle ruote "
                "per localizzare gli interventi in rettilineo o in sterzata. Sempre a 0 in "
                "assenza della spia."
            ),
            "dl_pit_limiter": "Limitatore di velocità in corsia box attivo.",
            "dl_handbrake": "Spia del freno a mano inserito.",
            "dl_shift_light": (
                "Spia di cambio marcia di LFS. Confronta l’accensione con il regime, la "
                "cambiata e l’accelerazione successiva. La sola spia non determina il punto "
                "di cambiata più veloce."
            ),
            "dash_lights": (
                "Maschera di bit DashLights di OutGauge che indica le spie installate. Resta "
                "costante per una data auto e non dà informazioni sul giro. I canali dl_* "
                "sono decodificati da show_lights."
            ),
            "show_lights": (
                "Maschera di bit ShowLights di OutGauge che indica le spie accese (stessi bit "
                "DL_x di dash_lights). Ogni canale dl_* rappresenta un bit."
            ),
            "ctx_wind": (
                "Impostazione del vento secondo InSim (0 = assente, 1 = debole, 2 = forte). "
                "LFS non comunica la velocità misurata né la direzione del vento."
            ),
            "dl_oil_warn": (
                "Spia della pressione dell’olio ricavata da ShowLights di OutGauge. Il bit "
                "indica se la spia è accesa. In questi canali LFS non fornisce misure "
                "utilizzabili della pressione o della temperatura dell’olio."
            ),
            "dl_battery_warn": "Spia batteria o alternatore.",
            "dl_fullbeam": "Abbaglianti accesi.",
            "dl_signal_l": "Indicatore di direzione sinistro.",
            "dl_signal_r": "Indicatore di direzione destro.",
        },
        suffixes=(
            (
                "_susp_deflect_m",
                (
                    "Compressione della sospensione di questa ruota in metri rispetto alla "
                    "posizione senza carico. Confronta le quattro tracce in frenata, in curva "
                    "e sui cordoli. Un picco su un solo lato può segnalare una sconnessione o "
                    "un cordolo."
                ),
            ),
            (
                "_vertical_load_n",
                (
                    "Carico perpendicolare alla pista in newton. Un valore vicino a zero "
                    "indica uno pneumatico molto scarico. Verifica il contatto a terra con il "
                    "segnale touching della ruota. Confronta i due lati di ogni asse per "
                    "seguire i trasferimenti di carico."
                ),
            ),
            (
                "_slip_ratio",
                (
                    "Rapporto di slittamento longitudinale. Zero indica rotolamento senza "
                    "slittamento. È positivo se la ruota gira troppo velocemente rispetto "
                    "all’avanzamento, negativo se gira troppo lentamente. A parità di carico "
                    "individua il punto oltre il quale aumentare lo slittamento non produce "
                    "più forza longitudinale."
                ),
            ),
            (
                "_tan_slip_angle",
                (
                    "Tangente dell’angolo tra orientamento della ruota e direzione del suo "
                    "movimento. Usa atan per ricavare l’angolo in radianti. Confronta la "
                    "forza laterale a parità di carico. L’angolo di deriva alla forza massima "
                    "può variare con lo pneumatico e le condizioni."
                ),
            ),
            (
                "_x_force_n",
                (
                    "Forza della ruota lungo l’asse X dell’auto in newton, positiva a destra. "
                    "A ruota sterzata questo valore combina le forze laterale e "
                    "longitudinale. Usa tyre_lat_force e tyre_long_force per leggerle nel "
                    "riferimento della ruota."
                ),
            ),
            (
                "_y_force_n",
                (
                    "Forza della ruota in avanti nel riferimento del veicolo (N) da OutSim. A "
                    "ruota sterzata una parte della forza laterale (F_lat·sin(steer)) può "
                    "apparire come una frenata. Usa tyre_long_force per distinguere trazione "
                    "e frenata."
                ),
            ),
            (
                "_tyre_lat_force_n",
                (
                    "Forza laterale dello pneumatico in newton, positiva verso la sua destra. "
                    "Studio tiene conto dell’angolo di sterzata di questa ruota per cambiare "
                    "riferimento. Confronta forza e deriva a carichi e frenate simili prima "
                    "di interpretare un tratto piatto come limite di aderenza."
                ),
            ),
            (
                "_tyre_long_force_n",
                (
                    "Forza longitudinale nell’impronta a terra (N), nella direzione di "
                    "rotolamento. Positiva in trazione, negativa in frenata e vicina a zero "
                    "quando l’auto procede per inerzia, anche in curva. Secondo l’ellisse di "
                    "aderenza, una forte sollecitazione laterale riduce la forza "
                    "longitudinale ancora disponibile."
                ),
            ),
            (
                "_ang_vel_rads",
                (
                    "Velocità angolare della ruota in rad/s. Moltiplicala per il raggio di "
                    "rotolamento effettivo per stimare la velocità del battistrada. Per lo "
                    "slittamento longitudinale usa il rapporto di ciascuna ruota, perché in "
                    "curva le ruote possono avanzare a velocità diverse."
                ),
            ),
            (
                "_lean_rel_road_rad",
                (
                    "Campanatura della ruota rispetto alla pista in radianti. Confrontala con "
                    "carico e forza laterale nella stessa fase della curva. L’angolo varia "
                    "con l’escursione della sospensione."
                ),
            ),
            (
                "_air_temp_c",
                (
                    "Temperatura dell’aria all’interno dello pneumatico in °C. Confronta la "
                    "stessa ruota nello stesso punto su più giri. Se aumenta, controlla anche "
                    "lo slittamento e il carico. OutSim e OutGauge non forniscono temperature "
                    "separate di battistrada e carcassa."
                ),
            ),
            (
                "_slip_fraction",
                (
                    "Quota della superficie di contatto dello pneumatico che scivola, da 0 a "
                    "1. Vicino a 1 scivola quasi tutta la superficie. Confronta il rapporto "
                    "di slittamento e l’angolo di deriva per distinguere lo slittamento "
                    "longitudinale, laterale o combinato."
                ),
            ),
            (
                "_touching",
                (
                    "1 quando lo pneumatico tocca una superficie, 0 quando è sollevato da "
                    "terra. Usa questo canale per nascondere le misure prive di significato a "
                    "ruota sollevata."
                ),
            ),
            (
                "_steer_rad",
                (
                    "Angolo di questa ruota in radianti, positivo verso sinistra. Convergenza "
                    "e geometria dello sterzo possono produrre differenze tra le ruote. "
                    "Confronta entrambe le anteriori con input_steer nello stesso istante."
                ),
            ),
            (
                "_lockup",
                (
                    "Studio segnala il bloccaggio da 25 km/h quando lo pneumatico è sotto "
                    "carico, almeno il 95 % dell’impronta a terra scivola e lo slittamento "
                    "longitudinale negativo è sufficiente, eventualmente insieme alla deriva. "
                    "La ruota può ancora girare."
                ),
            ),
            (
                "_wheelspin",
                (
                    "Studio segnala il pattinamento quando lo pneumatico è sotto carico, "
                    "almeno il 95 % dell’impronta a terra scivola e lo slittamento "
                    "longitudinale positivo è sufficiente. La ruota può anche scivolare "
                    "lateralmente nello stesso istante. Verifica acceleratore e carico della "
                    "ruota."
                ),
            ),
            (
                "_sliding",
                (
                    "Studio segnala lo scivolamento laterale da 3 m/s quando lo pneumatico è "
                    "sotto carico, almeno il 95 % dell’impronta a terra scivola e la deriva è "
                    "sufficiente, da sola o insieme allo slittamento longitudinale. Confronta "
                    "i due assi nello stesso istante."
                ),
            ),
            (
                "_susp_speed_mps",
                (
                    "Velocità di variazione dell’escursione in m/s, positiva in compressione "
                    "e negativa in estensione. Le alte e basse velocità dell’istogramma "
                    "riguardano il movimento della sospensione. Localizza i picchi sul "
                    "circuito prima di attribuirli ai cordoli o ai movimenti della scocca."
                ),
            ),
        ),
        prefixes=(
            (
                "friction_use_",
                (
                    "Utilizzo stimato dell’ellisse di aderenza dello pneumatico, √((F_long / "
                    "(μ_long × Fz))² + (F_lat / (μ_lat × Fz))²). Fz è il carico misurato, "
                    "inclusa la deportanza. Il profilo dell’auto fornisce i coefficienti "
                    "dello pneumatico. Il limite del modello vale 1. Oltre tale valore "
                    "verifica slittamento, variazioni di carico e coefficienti. Il dato manca "
                    "senza contatto, sotto 50 N o sotto il 10 % del carico statico della "
                    "ruota."
                ),
            ),
            (
                "tyre_work_w_",
                (
                    "Potenza dissipata per slittamento dello pneumatico in watt, stimata con "
                    "v × (|F_long × slip_ratio| + |F_lat × tan(α)|). Studio usa la velocità "
                    "al suolo o, in mancanza, il tachimetro. Integra nel tempo separatamente "
                    "per ogni ruota per stimare l’energia in joule. Il canale non misura "
                    "l’usura e non prevede la pressione."
                ),
            ),
        ),
        groups={
            "Vehicle": (
                "Dati di base dell’auto, con velocità al tachimetro di OutGauge e velocità al "
                "suolo di OutSim."
            ),
            "Engine": (
                "OutGauge fornisce regime, marcia, livello carburante e sovralimentazione. "
                "OutSim fornisce la velocità angolare del motore e la coppia disponibile. In "
                "LFS le temperature del motore e dell’olio e la pressione dell’olio rimangono "
                "a 0."
            ),
            "Driver": (
                "Pedali, freno a mano, angolo di sterzata richiesto e coppia allo sterzo. "
                "Confronta i comandi e la reazione dell’auto nello stesso punto su più giri."
            ),
            "Chassis": (
                "Accelerazione, velocità, velocità angolare e orientamento da OutSim. Gli "
                "assi della mappa puntano a est (X), nord (Y) e in alto (Z). Studio usa "
                "l’orientamento per esprimere le componenti orizzontali lungo gli assi "
                "longitudinale e trasversale dell’auto."
            ),
            "Suspension": (
                "Escursione delle sospensioni, carico verticale, velocità dell’ammortizzatore "
                "e angolo di sterzata di ciascuna ruota."
            ),
            "Tyre": (
                "Rapporto di slittamento, tangente dell’angolo di deriva, forze, temperatura "
                "dell’aria e contatto a terra di ogni pneumatico."
            ),
            "Aids": (
                "Spie del cruscotto fornite da OutGauge. DashLights indica le spie "
                "installate, ShowLights quelle accese. Una spia TC o ABS sempre accesa può "
                "indicare che l’ausilio è disattivato."
            ),
            "Derived": (
                "Grandezze calcolate da Studio dai dati grezzi di OutSim e OutGauge, fra cui "
                "indice di sottosterzo, trasferimenti di carico e utilizzo dell’aderenza."
            ),
            "Lap": (
                "Tempi e distanze sul giro usati come ascissa e per allineare le curve di "
                "giri diversi."
            ),
            "Track": (
                "Geometria del circuito alla posizione proiettata dell’auto. Include "
                "curvatura, raggio, pendenza, larghezza della sede percorribile e scostamento "
                "laterale dell’auto rispetto alla linea di riferimento."
            ),
            "Context": (
                "Informazioni di sessione salvate con ogni campione, tra cui auto, circuito, "
                "meteo, vento e ultimi dati su giri e intertempi forniti da InSim per l’auto "
                "inquadrata. Usa questi campi per raggruppare le registrazioni e individuare "
                "i cambi di sessione."
            ),
        },
        default="",
    ),
    focus=ChannelHelp(
        columns={
            "speed_ms": (
                (
                    "Confronta con ground_speed_ms e verifica lo slittamento longitudinale di "
                    "ogni ruota quando le due velocità divergono."
                ),
                (
                    "Un valore del tachimetro troppo basso in frenata può indicare un "
                    "bloccaggio. Se è troppo alto in uscita, può rivelare un pattinamento."
                ),
            ),
            "ground_speed_ms": (
                (
                    "Confronta la velocità minima e quella in un punto fisso in uscita. "
                    "Verifica il distacco alla frenata successiva."
                ),
                (
                    "Se un ingresso più veloce ritarda il ritorno a pieno gas, confronta la "
                    "velocità sul rettilineo successivo."
                ),
            ),
            "throttle": (
                (
                    "Confronta la riapertura del gas con lo slittamento delle ruote motrici e "
                    "il tempo trascorso a pieno gas."
                ),
                (
                    "Se le ruote pattinano in uscita, prova a riaprire il gas mentre "
                    "raddrizzi il volante."
                ),
            ),
            "brake": (
                (
                    "Confronta inizio frenata, velocità di rilascio e velocità d’ingresso a "
                    "ogni giro."
                ),
                (
                    "Se le ruote anteriori si bloccano in inserimento, confronta il rilascio "
                    "del freno con un giro senza bloccaggi."
                ),
            ),
            "input_steer": (
                (
                    "Confronta correzioni e velocità di imbardata nello stesso punto su più "
                    "giri per valutare la risposta dell’auto."
                ),
                (
                    "Se correggi spesso, verifica se hai sterzato prima o affrontato la curva "
                    "più velocemente rispetto a un giro più stabile."
                ),
            ),
            "steer_torque_nm": (
                (
                    "Confronta la coppia allo sterzo con la deriva anteriore, i carichi sulle "
                    "ruote e la risposta in imbardata all’aumentare della sterzata."
                ),
                (
                    "Se lo sterzo si alleggerisce a centro curva, verifica se sterzare di più "
                    "stringe la traiettoria."
                ),
            ),
            "accel_long_mps2": (
                (
                    "Confronta la decelerazione a parità di velocità e individua l’inizio del "
                    "rilascio del freno."
                ),
                ("Controlla come rilasci il freno mentre sterzi e se l’auto rimane stabile."),
            ),
            "accel_lat_mps2": (
                (
                    "Confronta l’accelerazione laterale a velocità simili e verifica "
                    "traiettoria, inclinazione trasversale e carichi sugli pneumatici."
                ),
                (
                    "Se il picco è più alto in un giro, verifica se hai anche mantenuto una "
                    "velocità superiore in uscita."
                ),
            ),
            "understeer_index": (
                (
                    "Confronta i picchi in ingresso, alla corda e in uscita con il rilascio "
                    "del freno e la riapertura del gas."
                ),
                (
                    "Se l’auto allarga, controlla la velocità d’ingresso. Se il posteriore "
                    "perde aderenza in uscita, riapri il gas più gradualmente."
                ),
            ),
            "brake_bias_front_real": (
                (
                    "Confronta la quota anteriore della forza frenante con i carichi sugli "
                    "assi e lo slittamento delle ruote al rilascio del freno."
                ),
                (
                    "In caso di instabilità in ingresso, confronta il momento del rilascio e "
                    "quello della sterzata con un giro più stabile."
                ),
            ),
        },
        suffixes=(
            (
                "_slip_ratio",
                (
                    (
                        "A parità di carico, verifica se aumentando lo slittamento aumenta la "
                        "forza longitudinale in frenata o in accelerazione."
                    ),
                    (
                        "Verifica se un rilascio del freno o un’apertura del gas più dolci "
                        "riducono le brusche variazioni di slittamento."
                    ),
                ),
            ),
            (
                "_tan_slip_angle",
                (
                    (
                        "Confronta gli angoli di deriva anteriori e posteriori con le forze "
                        "degli pneumatici in ingresso, alla corda e in uscita."
                    ),
                    (
                        "Se le gomme anteriori scivolano, verifica se sterzare di più "
                        "modifica la traiettoria o aumenta solo la deriva."
                    ),
                ),
            ),
            (
                "_vertical_load_n",
                (
                    (
                        "Confronta i carichi sulle ruote interna ed esterna di ogni asse "
                        "quando sterzi e quando raddrizzi il volante."
                    ),
                    (
                        "Controlla come varia il carico sulla ruota interna mentre rilasci il "
                        "freno e sterzi."
                    ),
                ),
            ),
            (
                "_susp_speed_mps",
                (
                    (
                        "Confronta le velocità di compressione ed estensione sui cordoli e in "
                        "appoggio stabile."
                    ),
                    (
                        "Se l’auto rimbalza dopo un cordolo, confronta il momento della "
                        "riapertura del gas su traiettorie diverse."
                    ),
                ),
            ),
        ),
        prefixes=(
            (
                "friction_use_",
                (
                    (
                        "Individua la ruota che sfrutta di più l’aderenza stimata e "
                        "confrontane carico e slittamento tra i giri."
                    ),
                    (
                        "Se una ruota pattina in uscita, raddrizza di più il volante prima di "
                        "tornare a pieno gas."
                    ),
                ),
            ),
            (
                "tyre_work_w_",
                (
                    (
                        "Confronta le perdite di energia stimate per ruota con lo slittamento "
                        "e le variazioni di temperatura dell’aria nello pneumatico."
                    ),
                    (
                        "Individua le curve dove il pattinamento o lo scivolamento si "
                        "prolungano per più giri consecutivi."
                    ),
                ),
            ),
        ),
        groups={
            "Driver": (
                ("Confronta pedali e sterzo nello stesso punto su più giri."),
                (
                    "Individua una curva dove ripeti la stessa correzione e confronta la "
                    "velocità d’ingresso."
                ),
            ),
            "Engine": (
                (
                    "Confronta regime, cambiate e consumo nello stint. Considera solo i "
                    "canali con segnale valido."
                ),
                (
                    "Confronta l’accelerazione dopo una cambiata sullo stesso rettilineo in "
                    "giri diversi."
                ),
            ),
            "Chassis": (
                (
                    "Confronta velocità di imbardata e accelerazione laterale con la sterzata "
                    "per valutare la rapidità di risposta."
                ),
                (
                    "Individua dove l’auto inizia a girare o allarga. Controlla poi la "
                    "velocità d’ingresso e il rilascio del freno."
                ),
            ),
            "Suspension": (
                (
                    "Confronta escursione e carico alla ruota prima, durante e dopo il "
                    "passaggio su un cordolo."
                ),
                (
                    "Confronta le traiettorie sul cordolo per trovare quella che permette di "
                    "riaccelerare con meno correzioni."
                ),
            ),
            "Tyre": (
                (
                    "Confronta forza, slittamento e carico dello pneumatico nello stesso "
                    "punto su più giri."
                ),
                (
                    "Verifica se gli scivolamenti ripetuti iniziano in frenata, in sterzata o "
                    "alla riapertura del gas."
                ),
            ),
            "Track": (
                (
                    "Usa curvatura e pendenza per individuare differenze ricorrenti nei punti "
                    "di frenata e nella velocità in uscita tra i giri."
                ),
                (
                    "Usa la geometria per fissare riferimenti costanti in inserimento, alla "
                    "corda e in uscita."
                ),
            ),
        },
        default=(
            (
                "Confronta questo canale nello stesso settore di più giri per individuare "
                "scarti ricorrenti."
            ),
            ("Controlla volante e pedali dove la curva si discosta dal giro di riferimento."),
        ),
    ),
)
