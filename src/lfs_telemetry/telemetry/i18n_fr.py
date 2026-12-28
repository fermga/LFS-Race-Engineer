"""French channel labels, descriptions, interpretations and coaching notes."""

from .channel_catalogue import ChannelCatalogue, ChannelHelp

FR = ChannelCatalogue(
    groups={
        "Driver": "Pilote",
        "Vehicle": "Véhicule",
        "Engine": "Moteur",
        "Chassis": "Châssis",
        "Suspension": "Suspension",
        "Tyre": "Pneus",
        "Derived": "Canaux calculés",
        "Track": "Circuit",
        "Aids": "Aides",
        "Context": "Contexte",
        "Lap": "Tour",
        "Other": "Autres",
    },
    labels={
        "Time": "Temps",
        "Lap distance (driven)": "Distance parcourue sur le tour",
        "Track position": "Position sur le circuit",
        "Speed": "Vitesse",
        "Ground speed": "Vitesse au sol",
        "RPM": "RPM",
        "Gear": "Rapport",
        "Gear (raw)": "Rapport (brut)",
        "Gear label": "Rapport affiché",
        "Fuel": "Carburant",
        "Turbo": "Turbo",
        "Engine temp": "Temp. moteur",
        "Oil temp": "Temp. d’huile",
        "Oil pressure": "Pression d’huile",
        "Engine speed (OutSim)": "Régime moteur (OutSim)",
        "Max torque at revs": "Couple maxi à ce régime",
        "Throttle": "Accélérateur",
        "Brake": "Frein",
        "Clutch": "Embrayage",
        "Throttle (OutSim)": "Accélérateur (OutSim)",
        "Brake (OutSim)": "Frein (OutSim)",
        "Clutch (OutSim)": "Embrayage (OutSim)",
        "Steer (raw)": "Direction (brute)",
        "Handbrake": "Frein à main",
        "Steer Torque": "Couple de direction",
        "Ang. vel. X (world)": "Vit. angulaire X (monde)",
        "Ang. vel. Y (world)": "Vit. angulaire Y (monde)",
        "Roll rate": "Vitesse de roulis",
        "Pitch rate": "Vitesse de tangage",
        "Yaw rate": "Vitesse de lacet",
        "Heading": "Cap",
        "Pitch": "Tangage",
        "Roll": "Roulis",
        "Accel. X (world)": "Accél. X (monde)",
        "Accel. Y (world)": "Accél. Y (monde)",
        "Long. accel": "Accél. longitudinale",
        "Lat. accel": "Accél. latérale",
        "Vert. accel": "Accél. verticale",
        "Vel. X (world)": "Vit. X (monde)",
        "Vel. Y (world)": "Vit. Y (monde)",
        "Vel. Z": "Vit. Z",
        "Long. velocity": "Vitesse longitudinale",
        "Lat. velocity": "Vitesse latérale",
        "Pos. X": "Pos. X",
        "Pos. Y": "Pos. Y",
        "Pos. Z": "Pos. Z",
        "Yaw rate (th)": "Vit. de lacet (théor.)",
        "Understeer idx": "Indice de sous-virage",
        "Sideslip β": "Dérive du véhicule β",
        "Sideslip β (rad)": "Dérive du véhicule β (rad)",
        "Long. transfer": "Transfert longitudinal",
        "Lat. transfer": "Transfert latéral",
        "Long. transfer (th)": "Transfert long. (théor.)",
        "Lat. transfer (th)": "Transfert lat. (théor.)",
        "Total load": "Charge totale",
        "Front load frac": "Part de charge à l’avant",
        "Left load frac": "Part de charge à gauche",
        "Diag FL/RR frac": "Part diagonale FL/RR",
        "Brake bias front": "Freinage à l’avant",
        "FFB load": "Effort FFB",
        "Steer rate": "Vitesse de braquage",
        "Steer reversals": "Inversions de braquage",
        "Throttle rate": "Variation de l’accélérateur",
        "Brake rate": "Variation du frein",
        "Brake/throttle overlap": "Frein et gaz simultanés",
        "g-force total": "Accélération résultante",
        "Front compression": "Compression avant",
        "Rear compression": "Compression arrière",
        "Rake (Δ compression)": "Assiette (Δ compression)",
        "Slip balance (F−R)": "Écart de glissement (AV−AR)",
        "Brake power": "Puissance de freinage",
        "Throttle reversals": "Inversions d’accélérateur",
        "Coasting": "Roue libre",
        "Trail-brake intensity": "Intensité du freinage dégressif",
        "Roll compliance": "Souplesse en roulis",
        "Pitch compliance": "Souplesse en tangage",
        "Long. accel (road)": "Accél. long. sur la piste",
        "Course": "Direction de déplacement",
        "Course vs track": "Direction par rapport à la piste",
        "Track node": "Nœud de piste",
        "Track s": "Abscisse s sur la piste",
        "Track elevation": "Altitude de la piste",
        "Track heading": "Cap de la piste",
        "Track curvature": "Courbure de la piste",
        "Track radius": "Rayon de courbure",
        "Track slope": "Pente de la piste",
        "Track width": "Largeur de piste",
        "Lateral offset": "Décalage latéral",
        "Segment id": "Identifiant du segment",
        "Segment kind": "Type de segment",
        "Dash lights (fitted)": "Voyants installés",
        "Dash lights (lit)": "Voyants allumés",
        "TC lamp": "Voyant TC",
        "ABS lamp": "Voyant ABS",
        "Handbrake on": "Frein à main serré",
        "Pit limiter": "Limiteur de stands",
        "Oil warning": "Alerte d’huile",
        "Battery warn": "Alerte de batterie",
        "Indicator L": "Clignotant gauche",
        "Indicator R": "Clignotant droit",
        "Full beam": "Feux de route",
        "Shift light": "Voyant de changement de rapport",
        "Car": "Voiture",
        "OutGauge flags": "Indicateurs OutGauge",
        "OutGauge PLID": "PLID OutGauge",
        "Track": "Circuit",
        "Weather": "Météo",
        "Wind": "Vent",
        "Viewed PLID": "PLID à l’écran",
        "Viewed car": "Voiture à l’écran",
        "Session type": "Type de session",
        "Race laps (code)": "Tours de course (code)",
        "Qualifying length": "Durée des qualifications",
        "LFS version": "Version de LFS",
        "Laps completed": "Tours bouclés",
        "Last lap time": "Dernier tour",
        "Last split 1": "Dernier intermédiaire 1",
        "Last split 2": "Dernier intermédiaire 2",
        "Last split 3": "Dernier intermédiaire 3",
        "Last HLVC code": "Dernier code HLVC",
        "Last HLVC": "Dernier contrôle HLVC",
        "Last HLVC speed": "Dernière vitesse HLVC",
        "Handicap mass": "Lest",
        "Intake restriction": "Restriction d’admission",
        "Tyre compounds": "Gommes",
        "Object hits": "Chocs avec des objets",
        "Pit stops": "Arrêts aux stands",
        "Session number": "N° de session",
        "Susp. travel": "Débattement",
        "Vert. load": "Charge verticale",
        "Slip ratio": "Glissement longitudinal",
        "tan(α)": "tan(α)",
        "Force X (car)": "Force X (voiture)",
        "Force Y (car)": "Force Y (voiture)",
        "Tyre long. force": "Force long. du pneu",
        "Tyre lat. force": "Force lat. du pneu",
        "Wheel ω": "Vitesse de roue ω",
        "Camber rel.": "Carrossage relatif",
        "Tyre air temp": "Temp. d’air du pneu",
        "Slip frac": "Part de glissement",
        "Touching": "Contact au sol",
        "Wheel steer": "Braquage de la roue",
        "Friction use": "Adhérence utilisée",
        "Tyre work": "Travail du pneu",
        "Susp. speed": "Vit. d’amortisseur",
        "Lockup": "Blocage",
        "Wheelspin": "Patinage",
        "Sliding": "Glisse",
    },
    descriptions={
        "LFS clock of the sample": "Temps de l’échantillon selon l’horloge de LFS",
        "Distance the car has travelled since the start/finish line": "Distance parcourue depuis la ligne de départ et d’arrivée",
        "Position on the track ruler; wraps to 0 once per lap": "Position sur l’échelle du circuit, remise à zéro à chaque tour",
        "Speedometer (from wheel rotation): drops under lock-up, overshoots under wheelspin": (
            "Vitesse au compteur calculée à partir des roues. Elle chute au blocage et surestime "
            "la vitesse en cas de patinage"
        ),
        "Speed over the ground: magnitude of the OutSim velocity vector": "Vitesse au sol donnée par la norme du vecteur vitesse d’OutSim",
        "Engine speed": "Régime moteur",
        "Canonical LFS gear (-1=R, 0=N, 1..N=forward)": "Rapport au format LFS (−1 = R, 0 = N, 1..N = marche avant)",
        "OutGauge gear byte: 0=R, 1=N, 2=1st (see gear_lfs)": "Octet du rapport OutGauge (0 = R, 1 = N, 2 = 1re, voir gear_lfs)",
        "Gear as text: R, N, 1, 2, ...": "Rapport sous forme de texte (R, N, 1, 2…)",
        "Fuel level (0..1)": "Niveau de carburant (0 à 1)",
        "Turbo boost": "Pression de suralimentation",
        "Always 0 in LFS. No usable OutGauge reading": "Toujours à 0 dans LFS. Aucune mesure exploitable dans OutGauge",
        "Engine angular velocity (rpm × 2π/60)": "Vitesse angulaire du moteur (rpm × 2π/60)",
        "Engine torque available at full throttle at the current revs": "Couple moteur disponible à pleine charge au régime actuel",
        "Throttle pedal (0..1)": "Pédale d’accélérateur (0 à 1)",
        "Brake pedal (0..1)": "Pédale de frein (0 à 1)",
        "Clutch pedal (0..1)": "Pédale d’embrayage (0 à 1)",
        "Throttle input from OutSim (0..1)": "Commande d’accélérateur transmise par OutSim (0 à 1)",
        "Brake input from OutSim (0..1)": "Commande de frein transmise par OutSim (0 à 1)",
        "Clutch input from OutSim (0..1)": "Commande d’embrayage transmise par OutSim (0 à 1)",
        "Steering input as road-wheel angle (+ = left); not the steering-wheel angle": (
            "Angle de braquage demandé aux roues (+ à gauche), indépendamment de la rotation du "
            "volant"
        ),
        "Handbrake input (0..1)": "Commande de frein à main (0 à 1)",
        "Steering torque on the front wheels (LFS force feedback is proportional to it)": (
            "Couple de direction aux roues avant, auquel le retour de force de LFS est "
            "proportionnel"
        ),
        "World X (east) component of the angular velocity; not a roll or pitch rate": (
            "Composante de la vitesse angulaire selon l’axe fixe X (est), distincte des vitesses "
            "de roulis et de tangage"
        ),
        "World Y (north) component of the angular velocity; not a roll or pitch rate": (
            "Composante de la vitesse angulaire selon l’axe fixe Y (nord), distincte des vitesses "
            "de roulis et de tangage"
        ),
        "+ = anticlockwise from above (turning left)": "+ dans le sens antihoraire vu de dessus (virage à gauche)",
        "Car frame: rotation about the car's nose (+ = right side going down)": (
            "Rotation autour de l’axe longitudinal de la voiture (+ si le côté droit descend)"
        ),
        "Car frame: rotation about the car's lateral axis (+ = nose going up)": "Rotation autour de l’axe transversal de la voiture (+ si le nez se lève)",
        "Anticlockwise from above; 0 = nose along world +Y": (
            "Sens antihoraire vu de dessus, 0 si le nez pointe vers +Y dans le repère du monde"
        ),
        "+ = nose up; includes the road gradient": "+ si le nez se lève, pente de la piste comprise",
        "+ = right side down; includes the road banking": "+ si le côté droit descend, dévers de la piste compris",
        "World X (east) component; not the car's longitudinal axis": (
            "Composante selon l’axe fixe X (est), distinct de l’axe longitudinal de la voiture"
        ),
        "World Y (north) component; not the car's lateral axis": (
            "Composante selon l’axe fixe Y (nord), distinct de l’axe transversal de la voiture"
        ),
        "World Z, + = up (gravity not included)": "Axe fixe Z, + vers le haut, sans gravité",
        "Longitudinal acceleration, positive towards the front of the car": "Accélération longitudinale, positive vers l’avant de la voiture",
        "Car frame: +right": "Dans le repère de la voiture, + vers la droite",
        "World X (east) velocity": "Vitesse selon l’axe fixe X (est)",
        "World Y (north) velocity": "Vitesse selon l’axe fixe Y (nord)",
        "World Z (up) velocity": "Vitesse selon l’axe fixe Z (haut)",
        "Car frame: +forward": "Dans le repère de la voiture, + vers l’avant",
        "Car frame: +right (sideways motion)": "Vitesse latérale dans le repère de la voiture, + vers la droite",
        "World X (east) position": "Position selon l’axe fixe X (est)",
        "World Y (north) position": "Position selon l’axe fixe Y (nord)",
        "World Z (up) position": "Position selon l’axe fixe Z (haut)",
        "Body yaw rate (z)": "Vitesse de lacet de la caisse (z)",
        "Neutral-steer yaw rate from steered angle": "Vitesse de lacet en comportement neutre, calculée à partir du braquage",
        "Missing share of the neutral-steer yaw rate: + understeer, − oversteer": (
            "Fraction manquante de la vitesse de lacet neutre (+ sous-virage, − survirage)"
        ),
        "atan2(v_lat, v_long); + = moving towards the car's right; NaN below 2 m/s": (
            "atan2(v_lat, v_long), + si la voiture se déplace vers sa droite, NaN sous 2 m/s"
        ),
        "Load moved front → rear, from the wheel loads (+accel, −brake)": (
            "Transfert de charge avant → arrière selon les charges des roues (+ accélération, − "
            "freinage)"
        ),
        "Load moved right → left, from the wheel loads (+ in right-handers)": (
            "Transfert de charge droite → gauche selon les charges des roues (+ en virage à droite)"
        ),
        "Load moved front → rear, rigid-body estimate m·a_long·h/L": (
            "Transfert de charge avant → arrière estimé pour un corps rigide (m·a_long·h/L)"
        ),
        "Load moved right → left, rigid-body estimate m·a_lat·h/track": (
            "Transfert de charge droite → gauche estimé pour un corps rigide (m·a_lat·h/voie)"
        ),
        "Sum of vertical loads": "Somme des charges verticales",
        "Front axle share of the total load": "Part de la charge totale sur l’essieu avant",
        "Left side share of the total load": "Part de la charge totale du côté gauche",
        "FL + RR share of the total load (cross weight)": "Part de la charge totale sur la diagonale FL + RR",
        "Front share of net longitudinal tyre force with brake input above 5 %": (
            "Part du train avant dans la force longitudinale nette des pneus au-delà de 5 % "
            "de frein"
        ),
        "Absolute steering torque divided by the reference torque": (
            "Valeur absolue du couple de direction divisée par le couple de référence"
        ),
        "d(input_steer)/dt": "d(input_steer)/dt",
        "Steering direction changes of at least 0.5° (road wheels) per second": "Inversions de braquage d’au moins 0,5° aux roues par seconde",
        "d(throttle)/dt": "d(throttle)/dt",
        "d(brake)/dt": "d(brake)/dt",
        "throttle>0.05 ∧ brake>0.05 at the same time": "throttle>0,05 ∧ brake>0,05 simultanément",
        "sqrt(a_long²+a_lat²)/g; friction-circle headline magnitude": "sqrt(a_long²+a_lat²)/g, intensité résultante sur le cercle d’adhérence",
        "Mean front-axle suspension compression": "Compression moyenne de la suspension avant",
        "Mean rear-axle suspension compression": "Compression moyenne de la suspension arrière",
        "Mean front suspension compression minus mean rear compression": "Compression moyenne de la suspension avant moins celle de l’arrière",
        "Mean |tan(α)| at the front minus the rear. Small-angle approximation": (
            "Moyenne de |tan(α)| à l’avant moins celle à l’arrière. Approximation pour les "
            "petits angles"
        ),
        "Estimated braking power from net longitudinal tyre force and speed": (
            "Puissance de freinage estimée à partir de la force longitudinale nette des "
            "pneus et de la vitesse"
        ),
        "Throttle direction changes of at least 2 % of travel per second": (
            "Inversions du mouvement de l’accélérateur d’au moins 2 % de la course par seconde"
        ),
        "throttle<0.05 ∧ brake<0.05 ∧ ground speed>3 m/s": "throttle<0,05 ∧ brake<0,05 ∧ vitesse au sol>3 m/s",
        "brake × |input_steer| combines brake and steering inputs": "brake × |input_steer| combine la commande de frein et l’angle de braquage",
        "Suspension roll per g of lateral acceleration (+ = rolls away from the corner)": (
            "Roulis de suspension par g d’accélération latérale (+ vers l’extérieur du virage)"
        ),
        "Suspension pitch per g of longitudinal acceleration (+ = dive / squat)": (
            "Tangage de suspension par g d’accélération longitudinale (+ en plongée ou cabrage)"
        ),
        "Longitudinal acceleration corrected for the slope of the track": (
            "Accélération longitudinale corrigée de la pente du circuit"
        ),
        "Direction of travel, atan2(vel_y, vel_x): anticlockwise from world +X": (
            "Direction de déplacement, atan2(vel_y, vel_x), sens antihoraire à partir de l’axe "
            "fixe +X"
        ),
        "Direction of travel minus track direction (+ = heading to the track's left)": (
            "Direction du déplacement moins celle de la piste (+ vers la gauche de la piste)"
        ),
        "Nearest row of the track table (0 = finish node)": "Ligne la plus proche du tableau du circuit (0 = nœud d’arrivée)",
        "Distance along the track line from the finish node": "Distance le long de la ligne de piste depuis le nœud d’arrivée",
        "Height of the track line, interpolated": "Altitude interpolée de la ligne de piste",
        "Direction of the track line, interpolated": "Direction interpolée de la ligne de piste",
        "+left, -right": "+ à gauche, − à droite",
        "1/|curvature|, capped at 1e6 m": "1/|courbure|, limité à 1e6 m",
        "100 · rise / horizontal run": "100 · dénivelé / distance horizontale",
        "Width of the drive corridor, interpolated": "Largeur interpolée du couloir de conduite",
        "Signed distance to the track line, + = right": "Distance signée à la ligne de piste, + à droite",
        "Geometry segment index": "Indice du segment géométrique",
        "straight, left or right": "Ligne droite, virage à gauche ou à droite",
        "OutGauge DashLights: lamps this dashboard has (DL_x bit mask)": (
            "Voyants disponibles au tableau de bord selon OutGauge DashLights (masque de bits DL_x)"
        ),
        "OutGauge ShowLights: lamps currently on (DL_x bit mask)": "Voyants allumés selon OutGauge ShowLights (masque de bits DL_x)",
        "Lit while traction control intervenes, and all the time when it is switched off": (
            "Allumé pendant l’intervention de l’antipatinage et en permanence quand il est "
            "désactivé"
        ),
        "Lit while ABS intervenes, and all the time when it is switched off": (
            "Allumé pendant l’intervention de l’ABS et en permanence quand il est désactivé"
        ),
        "Handbrake lamp lit": "Voyant de frein à main allumé",
        "Pit speed limiter lamp lit": "Voyant du limiteur de vitesse des stands allumé",
        "Oil pressure warning lamp lit": "Voyant de pression d’huile allumé",
        "Battery warning lamp lit": "Voyant de batterie allumé",
        "Left turn signal lit": "Clignotant gauche allumé",
        "Right turn signal lit": "Clignotant droit allumé",
        "Full beam lamp lit": "Voyant de feux de route allumé",
        "Shift light lit": "Voyant de changement de rapport allumé",
        "Car code from OutGauge (e.g. XFG, or a mod's id)": "Code voiture fourni par OutGauge (XFG ou identifiant de mod, par exemple)",
        "OG_x bits: keys held, display units": "Bits OG_x indiquant les touches enfoncées et les unités d’affichage",
        "Player id of the car OutGauge reports": "Identifiant du pilote de la voiture suivie par OutGauge",
        "Track code from InSim (e.g. BL1)": "Code du circuit selon InSim (BL1, par exemple)",
        "InSim weather index of the track (0, 1, 2...)": "Indice météo du circuit selon InSim (0, 1, 2…)",
        "InSim wind setting: 0 = off, 1 = weak, 2 = strong": "Réglage du vent selon InSim (0 = nul, 1 = faible, 2 = fort)",
        "InSim player id of the viewed car": "Identifiant InSim du pilote de la voiture à l’écran",
        "Car of the viewed player": "Voiture du pilote à l’écran",
        "InSim RaceInProg: 0 = no race, 1 = race, 2 = qualifying": "InSim RaceInProg (0 = hors course, 1 = course, 2 = qualifications)",
        (
            "InSim RaceLaps codes. 0 = practice, 1–99 = lap count, 100–190 = 100–1000 laps "
            "in steps of 10, 191–238 = 1–48 hours, 255 = timing off"
        ): (
            "Codes RaceLaps d’InSim. 0 = essais, 1–99 = nombre de tours, 100–190 = 100 à 1 "
            "000 tours par pas de 10, 191–238 = 1 à 48 heures, 255 = chronométrage "
            "désactivé"
        ),
        "InSim QualMins (0 in a race)": "InSim QualMins (0 en course)",
        "LFS version reported by InSim": "Version de LFS indiquée par InSim",
        "Laps completed by the viewed car": "Tours bouclés par la voiture à l’écran",
        "Last lap time from InSim": "Dernier temps au tour transmis par InSim",
        "Last split 1 time from InSim": "Dernier temps au 1er intermédiaire transmis par InSim",
        "Last split 2 time from InSim": "Dernier temps au 2e intermédiaire transmis par InSim",
        "Last split 3 time from InSim": "Dernier temps au 3e intermédiaire transmis par InSim",
        "Last hot-lap violation: 0 ground, 1 wall, 4 speeding, 5 out of bounds": (
            "Dernière infraction en hotlap (0 = sol, 1 = mur, 4 = excès de vitesse, 5 = hors "
            "limites)"
        ),
        "Last hot-lap violation, as text": "Dernière infraction en hotlap sous forme de texte",
        "Car speed at the last hot-lap violation": "Vitesse de la voiture lors de la dernière infraction en hotlap",
        "Added mass handicap": "Masse ajoutée à titre de handicap",
        "Intake restriction handicap": "Bride d’admission imposée à titre de handicap",
        "InSim compound codes, rear-left|rear-right|front-left|front-right": (
            "Codes de gomme InSim dans l’ordre arrière gauche|arrière droit|avant gauche|avant "
            "droit"
        ),
        "Object hits counted so far in the capture": "Chocs avec des objets comptabilisés depuis le début de la capture",
        "Pit stops counted so far in the capture": "Arrêts aux stands comptabilisés depuis le début de la capture",
        "Session counter. A race restart or InSim reconnection starts a new lap sequence": (
            "Compteur de session. Une nouvelle série de tours commence à chaque redémarrage "
            "de course ou reconnexion d’InSim"
        ),
        "Compression from unloaded": "Compression par rapport à la suspension détendue",
        "Load perpendicular to the surface": "Charge perpendiculaire à la surface",
        "Longitudinal slip (+drive, -brake)": "Glissement longitudinal (+ en traction, − au freinage)",
        "Tangent of the tyre slip angle": "Tangente de l’angle de dérive du pneu",
        "Wheel force towards the car's right (car axes)": "Force à la roue vers la droite de la voiture, dans le repère du véhicule",
        "Wheel force forwards (car axes)": "Force à la roue vers l’avant dans le repère du véhicule",
        "Wheel angular velocity": "Vitesse angulaire de la roue",
        "Wheel lean relative to the road": "Inclinaison de la roue par rapport à la piste",
        "Temperature of the air inside the tyre": "Température de l’air à l’intérieur du pneu",
        "Sliding contact fraction": "Part de la surface de contact en glissement",
        "1 = the tyre touches the ground": "1 si le pneu touche le sol",
        "Steer angle incl. Ackermann and toe (+ left)": "Angle de braquage avec géométrie d’Ackermann et parallélisme (+ à gauche)",
        "Force along the tyre's rolling direction (+drive, -brake)": "Force dans le sens de roulement du pneu (+ en traction, − au freinage)",
        "Force across the tyre (+ = towards its right)": "Force transversale du pneu (+ vers sa droite)",
        "Share of the tyre's friction ellipse in use (tyre μ × measured load); NaN when unloaded": (
            "Part de l’ellipse d’adhérence utilisée (μ du pneu × charge mesurée), NaN sans charge"
        ),
        "Estimated power loss from tyre slip": "Estimation de la puissance dissipée par glissement du pneu",
        "Damper velocity (>0 bump, <0 rebound)": "Vitesse de l’amortisseur (>0 en compression, <0 en détente)",
        "Lock-up detected from negative slip and sliding contact": (
            "Blocage détecté par glissement longitudinal négatif et glissement de la "
            "surface de contact"
        ),
        "Wheelspin detected from positive slip and sliding contact": (
            "Patinage détecté par glissement longitudinal positif et glissement de la "
            "surface de contact"
        ),
        "Lateral slide detected from slip angle and sliding contact": (
            "Glissade latérale détectée à partir de l’angle de dérive et du glissement au sol"
        ),
    },
    headings={
        "Engineer focus": "Point de vue de l’ingénieur",
        "Driver focus": "Point de vue du pilote",
        "How to read it": "Interprétation",
    },
    explanations=ChannelHelp(
        columns={
            "speed_ms": (
                "Vitesse au compteur fournie par OutGauge en m/s. Elle dépend de la rotation "
                "des roues et peut être trop faible en cas de blocage ou trop élevée en cas de "
                "patinage. Pour comparer des tours, privilégiez ground_speed_ms si disponible."
            ),
            "ground_speed_ms": (
                "Vitesse calculée à partir du vecteur d’OutSim, composante verticale comprise "
                "si disponible. Comparez le minimum et la vitesse à un point fixe en sortie. Un "
                "passage plus rapide à la corde peut coûter du temps en sortie. En cas d’écart "
                "avec speed_ms, vérifiez le glissement des roues."
            ),
            "rpm": (
                "Régime moteur en tr/min fourni par OutGauge. Un palier au régime maximal peut "
                "indiquer un passage au rupteur. Sur la même ligne droite, comparez la chute de "
                "régime à chaque montée de rapport et le délai de reprise de l’accélération."
            ),
            "gear_lfs": (
                "Rapport OutGauge converti en −1 pour la marche arrière, 0 pour le point mort "
                "et 1 ou plus pour la marche avant. Comparez les rétrogradages au relâchement "
                "du frein, au régime moteur et au glissement des roues motrices."
            ),
            "fuel": (
                "OutGauge indique la fraction de carburant restante dans le réservoir, de 0 à "
                "1. Comparez deux relevés espacés d’un tour complet pour estimer la "
                "consommation. Une hausse soudaine aux stands suggère un ravitaillement. "
                "Excluez ce tour de la moyenne."
            ),
            "eng_temp_c": (
                "LFS envoie toujours 0 dans le champ EngTemp d’OutGauge. Ce canal ne renseigne "
                "ni sur la température moteur ni sur une éventuelle surchauffe."
            ),
            "oil_temp_c": (
                "LFS envoie toujours 0 dans le champ OilTemp d’OutGauge. La température d’huile "
                "est indisponible."
            ),
            "oil_pressure_bar": (
                "LFS envoie toujours 0 dans le champ OilPressure d’OutGauge. Consultez "
                "dl_oil_warn pour le voyant du tableau de bord. Ce canal ne mesure pas la "
                "pression."
            ),
            "gear": (
                "Octet brut d’OutGauge (0 = marche arrière, 1 = point mort, 2 = première, etc.). Pour "
                "les graphiques et comparaisons, utilisez gear_lfs (−1 = R, 0 = N, 1 = première)."
            ),
            "engine_ang_vel_rads": (
                "Vitesse angulaire du moteur en rad/s fournie par OutSim. La conversion depuis "
                "le régime vaut rpm × 2π / 60. Comparez les signaux au même instant, car "
                "OutGauge et OutSim peuvent s’actualiser à des fréquences différentes."
            ),
            "max_torque_at_vel_nm": (
                "Couple disponible à pleine charge au régime actuel en N·m selon OutSim. "
                "Multipliez-le par engine_ang_vel_rads pour obtenir la puissance disponible en "
                "watts. À charge partielle, le couple demandé peut être plus faible."
            ),
            "turbo_bar": (
                "Pression de suralimentation en bars au-dessus de la pression atmosphérique. "
                "Comparez sa montée à régime, rapport et accélérateur comparables. Une baisse "
                "peut coïncider avec un lever de pied ou un changement de rapport. La courbe "
                "seule ne permet pas d’en identifier la cause."
            ),
            "throttle": (
                "Commande d’accélérateur OutGauge de 0 à 1. Comparez la première remise des gaz "
                "en sortie au point où vous pouvez rester à fond. Si vous devez lever le pied "
                "plusieurs fois entre les deux, vérifiez le patinage des roues motrices."
            ),
            "brake": (
                "Commande de frein OutGauge de 0 à 1. Comparez l’attaque de la pédale et son "
                "relâchement à l’inscription. Une pédale en butée ne suffit pas à confirmer un "
                "blocage ou une intervention de l’ABS. Vérifiez le glissement des roues et le "
                "voyant ABS."
            ),
            "clutch": (
                "Position de la pédale d’embrayage fournie par OutGauge, de 0 à 1. Comparez le "
                "relâchement au régime moteur et à la vitesse des roues motrices au départ et "
                "lors des changements de rapport. La pédale seule ne mesure pas le patinage de "
                "l’embrayage."
            ),
            "input_steer": (
                "Angle de braquage demandé aux roues en radians, positif vers la gauche. "
                "L’angle de rotation du volant peut être plus grand. À vitesse comparable, "
                "comparez input_steer au braquage de chaque roue avant et à la vitesse de lacet."
            ),
            "steer_torque_nm": (
                "Couple autour des axes de pivot des roues avant en N·m. LFS l’utilise pour le "
                "retour de force. Le couple ressenti au volant dépend du matériel et de ses "
                "réglages. Si la courbe baisse alors que vous braquez davantage, comparez "
                "charge, dérive et force latérale à l’avant."
            ),
            "input_handbrake": (
                "Commande de frein à main de 0 à 1. Comparez son utilisation à la vitesse des "
                "roues arrière et à la vitesse de lacet, surtout dans les virages serrés."
            ),
            "accel_x": (
                "Accélération (m/s²) sur l’axe fixe X d’OutSim, orienté vers l’est, quel que soit le "
                "cap. Elle mêle freinage et virage selon l’orientation du véhicule. Utilisez "
                "accel_long_mps2 et accel_lat_mps2 pour séparer ces composantes."
            ),
            "accel_y": (
                "Accélération (m/s²) sur l’axe fixe Y d’OutSim, orienté vers le nord, quel que soit "
                "le cap. Pour mesurer les accélérations latérale et longitudinale de la voiture, "
                "utilisez accel_lat_mps2 et accel_long_mps2."
            ),
            "accel_long_mps2": (
                "Accélération horizontale dans l’axe de la voiture en m/s², positive vers "
                "l’avant. Une valeur négative peut venir du freinage, d’un lever de pied, de la "
                "traînée ou d’une montée. Comparez les pédales, la vitesse et la pente."
            ),
            "accel_lat_mps2": (
                "Accélération horizontale transversale en m/s², positive à droite et négative à "
                "gauche. Tracez-la en fonction de accel_long_mps2 pour voir comment se "
                "combinent freinage et virage. Les pics dépendent de la vitesse, de la "
                "trajectoire et du dévers. Ils ne suffisent pas à mesurer la réserve "
                "d’adhérence."
            ),
            "vel_long_mps": (
                "Composante horizontale de la vitesse dans l’axe de la voiture en m/s, négative "
                "en marche arrière. Un déplacement latéral ou vertical peut réduire sa valeur "
                "absolue par rapport à la vitesse au sol."
            ),
            "vel_lat_mps": (
                "Composante horizontale de la vitesse transversale en m/s, positive vers la "
                "droite. Vérifiez beta_deg et la vitesse longitudinale pour distinguer une "
                "variation de dérive d’un changement de vitesse."
            ),
            "accel_z": (
                "Accélération verticale en m/s², positive vers le haut. Sur une piste plane et "
                "lisse, elle reste proche de zéro. Comparez les pics sur les bosses, les "
                "vibreurs et les crêtes au débattement des suspensions et aux charges des "
                "roues."
            ),
            "ang_vel_z": (
                "Vitesse angulaire autour de l’axe vertical en rad/s selon OutSim, positive "
                "dans le sens antihoraire vu de dessus. Une rotation vers la gauche donne une "
                "vitesse de lacet positive. Utilisez understeer_index pour la comparaison avec "
                "la référence géométrique."
            ),
            "ang_vel_x": (
                "Composante de la vitesse angulaire (rad/s) selon l’axe fixe X d’OutSim. L’axe pointe "
                "toujours vers l’est. La mesure combine donc roulis et tangage selon le cap. Utilisez "
                "roll_rate_rads et pitch_rate_rads pour les distinguer."
            ),
            "ang_vel_y": (
                "Composante de la vitesse angulaire (rad/s) selon l’axe fixe Y d’OutSim. L’axe pointe "
                "toujours vers le nord. La mesure combine donc roulis et tangage selon le cap. "
                "Utilisez roll_rate_rads et pitch_rate_rads pour les distinguer."
            ),
            "roll_rate_rads": (
                "Vitesse de roulis (rad/s) obtenue en projetant la vitesse angulaire d’OutSim sur "
                "l’axe longitudinal dirigé vers l’avant. Positive quand le côté droit descend, comme "
                "à l’entrée d’un virage à gauche. Dans une chicane, comparez les pics aux inversions "
                "de braquage et au transfert de charge latéral."
            ),
            "pitch_rate_rads": (
                "Vitesse de tangage (rad/s) obtenue en projetant la vitesse angulaire d’OutSim sur "
                "l’axe transversal. Positive quand le nez se lève. Cherchez des pics négatifs au "
                "freinage et positifs à l’accélération. Les crêtes et les creux interviennent aussi. "
                "Comparez avec les pédales et le débattement de chaque essieu."
            ),
            "pitch": (
                "Tangage du châssis en radians, positif quand le nez se lève. La pente de la "
                "piste influe sur la mesure. Utilisez chassis_pitch_per_long_g_rad_per_g pour "
                "étudier le tangage à partir du débattement des suspensions."
            ),
            "roll": (
                "Roulis du châssis en radians, positif quand le côté droit s’abaisse. La mesure "
                "inclut le dévers de la piste. Pour étudier le roulis de caisse, comparez les "
                "débattements de chaque côté ou utilisez chassis_roll_per_lat_g_rad_per_g."
            ),
            "heading": (
                "Direction du nez de la voiture dans le repère du monde (rad). Mesure antihoraire vue "
                "de dessus, zéro sur +Y (nord de la carte LFS), avec retour à ±π. Le cap s’interprète "
                "surtout sur la carte du circuit. Seul, le tracé temporel est peu parlant."
            ),
            "current_lap_dist_m": (
                "Distance parcourue depuis la ligne de départ et d’arrivée (m) selon OutSim. Une "
                "trajectoire large allonge le tour. Après un départ sur la grille, la valeur ne bouge "
                "pas pendant tout le premier tour. Préférez indexed_distance_m pour aligner les virages "
                "de plusieurs tours."
            ),
            "indexed_distance_m": (
                "Position sur l’échelle propre au circuit (m) selon OutSim. Un point donné a la même "
                "valeur quelle que soit la trajectoire. Le compteur revient à 0 près de la ligne à "
                "chaque tour et fonctionne dès le premier tour. C’est l’axe horizontal à privilégier "
                "pour comparer les tours."
            ),
            "yaw_rate_rads": (
                "Vitesse de lacet autour de l’axe vertical en rad/s, positive vers la gauche. "
                "Comparez-la à yaw_rate_theoretical_rads et understeer_index à vitesse et "
                "braquage similaires."
            ),
            "yaw_rate_theoretical_rads": (
                "Référence géométrique en rad/s, v × tan(δ) / empattement. δ est le braquage "
                "demandé aux roues. Studio utilise la vitesse au sol ou, à défaut, le compteur. "
                "Une erreur d’empattement ou le glissement des roues si le compteur est utilisé "
                "peut fausser cette estimation."
            ),
            "beta_deg": (
                "Angle de dérive du véhicule en degrés, atan2(v_lat, v_long). Il est positif si "
                "la voiture se déplace vers la droite par rapport à son axe et négatif vers la "
                "gauche. Comparez le même virage à vitesse égale. Une variation brusque peut "
                "signaler une glissade. Valeur absente sous 2 m/s de vitesse horizontale."
            ),
            "beta_rad": (
                "Angle de dérive de la voiture en radians, atan2(v_lat, v_long) dans le repère du "
                "véhicule. Positif si la voiture se déplace vers sa droite. Consultez beta_deg pour "
                "l’interprétation du même angle en degrés."
            ),
            "understeer_index": (
                "d × (yaw_theoretical − yaw_measured) / |yaw_theoretical|. d prend le signe de "
                "la vitesse de lacet mesurée ou celui de la vitesse théorique si la mesure est "
                "inférieure à 0,02 rad/s en valeur absolue. Dans les deux sens, 0 correspond à "
                "la référence. Un signe positif suggère du sous-virage et un signe négatif du "
                "survirage. +1 indique une rotation nulle. Sous −1, la voiture tourne à "
                "l’opposé du braquage. Valeur absente sous 5 m/s ou sous 0,02 rad de braquage."
            ),
            "transfer_long_n_real": (
                "Transfert de charge longitudinal en N. Studio multiplie la charge totale "
                "des quatre roues par la part du poids sur l’avant à l’arrêt, puis "
                "soustrait la charge actuelle de l’essieu avant. Une valeur positive "
                "indique un transfert vers l’arrière, une valeur négative vers l’avant. "
                "Comparez les mêmes portions sur plusieurs tours avec "
                "transfer_long_n_theoretical, calculé à partir de l’accélération et des "
                "données de la voiture. Un écart seul ne permet pas d’en identifier la "
                "cause."
            ),
            "transfer_lat_n_real": (
                "Transfert latéral mesuré (N) de droite à gauche, (charge gauche − charge droite) / "
                "2. Positif dans un virage à droite, où les roues gauches sont à l’extérieur, négatif "
                "à gauche. Superposez transfer_lat_n_theoretical (m · a_lat · h_cg / voie). Comparez "
                "les charges gauche et droite de chaque essieu pour connaître sa contribution."
            ),
            "transfer_long_n_theoretical": (
                "Transfert longitudinal d’un corps rigide (N), m · a_long · h_cg / empattement. "
                "Positif à l’accélération (charge vers l’arrière), négatif au freinage. Même "
                "définition et même signe que transfer_long_n_real pour superposer les deux courbes."
            ),
            "transfer_lat_n_theoretical": (
                "Transfert latéral d’un corps rigide (N), m · a_lat · h_cg / voie moyenne. Positif en "
                "virage à droite (charge à gauche). Même définition et même signe que "
                "transfer_lat_n_real pour superposer les deux courbes."
            ),
            "load_total_n": (
                "Somme des charges verticales des quatre roues en N. Repérez les variations sur "
                "les bosses et dans les creux. Vérifiez la charge et l’indicateur de contact de "
                "chaque roue pour voir si elle quitte le sol."
            ),
            "load_front_frac": (
                "Charge du train avant divisée par la charge verticale totale. Comparez la "
                "valeur en ligne droite à vitesse constante au maximum au freinage à vitesse "
                "similaire. L’appui et la répartition des masses influent sur la référence."
            ),
            "load_left_frac": (
                "Part de la charge totale portée par le côté gauche (0 à 1). Les virages à droite "
                "chargent ce côté. L’ampleur dépend de l’accélération latérale et de la hauteur du "
                "centre de gravité."
            ),
            "load_diag_fl_rr_frac": (
                "(FL + RR) / charge verticale totale. Comparez la diagonale à sa valeur sur une "
                "ligne droite lisse. Les virages, les vibreurs et les bosses peuvent modifier "
                "le rapport. Un écart à 0,5 ne démontre pas à lui seul une torsion du châssis."
            ),
            "brake_bias_front_real": (
                "Somme des forces longitudinales des pneus avant divisée par celle des quatre "
                "pneus. Le canal fournit une valeur au-delà de 5 % de frein si la somme est "
                "non nulle. Le résumé du tour utilise la médiane des relevés au-delà de 30 % "
                "de frein. Si les forces des essieux s’opposent, le rapport peut être négatif "
                "ou dépasser 1. La répartition mesurée peut différer du réglage des freins."
            ),
            "ffb_load_ratio": (
                "La valeur absolue du couple de direction est divisée par une référence. "
                "Priorité à celle du calcul, puis à steer_torque_ref_nm de la voiture et à "
                "défaut au 99,5e percentile des valeurs absolues, généralement sur un tour. "
                "Comparez les niveaux entre tours avec une référence commune. Dépasser 1 ne "
                "prouve pas une saturation du retour de force."
            ),
            "steer_rate_rads": (
                "Variation du braquage demandé aux roues en rad/s. Positive vers la gauche, "
                "négative vers la droite. Comparez les variations brusques à la vitesse de "
                "lacet et à la trajectoire."
            ),
            "throttle_rate_per_s": (
                "Variation de l’accélérateur par seconde. Positive à l’enfoncement, négative au "
                "relâchement. Une valeur de 1/s maintenue une seconde correspond à toute la "
                "course de la pédale. Comparez les pics au glissement des roues motrices."
            ),
            "brake_rate_per_s": (
                "Variation de la commande de frein par seconde. Positive à l’enfoncement, "
                "négative au relâchement. Comparez le relâchement au braquage et aux charges "
                "avant pour voir comment le freinage se prolonge à l’inscription."
            ),
            "overlap_brake_throttle": (
                "Actif quand les commandes de frein et d’accélérateur dépassent toutes deux 5 "
                "%. Vérifiez le lieu et la durée du chevauchement. Distinguez le bref coup de "
                "gaz au rétrogradage d’un appui simultané prolongé en virage."
            ),
            "steer_reversal_rate_hz": (
                "Inversions de braquage par seconde, mesurées sur une seconde par défaut. Une "
                "inversion compte après un mouvement des roues d’au moins 0,5° dans l’autre "
                "sens. Comparez le même virage sur plusieurs tours pour distinguer les "
                "corrections répétées d’un changement de direction prévu."
            ),
            "g_total_g": (
                "Accélération horizontale combinée en g, √(a_long² + a_lat²) / g. Elle résume "
                "l’effet du freinage, de l’accélération et du virage. Comparez à vitesse et "
                "trajectoire similaires. Pour estimer l’adhérence utilisée par chaque pneu, "
                "vérifiez ses forces et sa charge."
            ),
            "susp_compression_front_avg_m": (
                "Compression moyenne des deux suspensions avant en mètres. Comparez les valeurs "
                "avant et pendant le freinage. Une compression accrue peut réduire la garde au "
                "sol sans prouver que le plancher touche la piste."
            ),
            "susp_compression_rear_avg_m": (
                "Compression moyenne des deux suspensions arrière en mètres. À la "
                "réaccélération, comparez sa variation à celle du train avant et aux charges "
                "arrière. La garde au sol dépend aussi de la géométrie de la voiture."
            ),
            "rake_compression_m": (
                "Compression moyenne avant moins arrière en mètres. Une valeur positive indique "
                "une suspension avant plus comprimée. Étudiez le tangage à partir des "
                "variations par rapport à une référence stable. La compression au repos peut "
                "différer entre les essieux."
            ),
            "slip_angle_balance_rad": (
                "Moyenne de |tan(α)| à l’avant moins la moyenne à l’arrière. Pour les petits "
                "angles de dérive, tan(α) ≈ α en radians. Une valeur positive indique davantage "
                "de dérive à l’avant, une valeur négative davantage à l’arrière. Vérifiez les "
                "charges et la vitesse de lacet avant de juger l’équilibre."
            ),
            "brake_power_w": (
                "Au-delà de 5 % de frein, la puissance estimée en watts vaut max(0, −ΣF_long) × v. "
                "ΣF_long est la somme des forces longitudinales des quatre pneus et v la vitesse "
                "au sol ou, à défaut, au compteur. À 5 % de frein ou moins, le canal indique "
                "zéro. L’aire sous la courbe en fonction du temps donne l’énergie de freinage "
                "estimée en joules. Ce canal ne mesure pas la température des disques."
            ),
            "throttle_reversal_rate_hz": (
                "Inversions de mouvement de l’accélérateur par seconde, mesurées sur une "
                "seconde par défaut. Une inversion compte après au moins 2 % de course en sens "
                "inverse. Une montée par paliers ne compte pas. Comparez les levers de pied "
                "répétés au glissement des roues motrices."
            ),
            "coasting": (
                "L’accélérateur et le frein sont chacun à moins de 5 % et la vitesse dépasse "
                "3 m/s. Studio utilise la vitesse au sol ou, à défaut, celle du compteur. "
                "Comparez le délai entre le relâchement du frein et la remise des gaz. "
                "Le frein moteur et la traînée peuvent encore ralentir la voiture."
            ),
            "trail_brake_intensity": (
                "Commande de frein multipliée par la valeur absolue du braquage demandé aux "
                "roues. Une valeur non nulle signale un freinage et un braquage simultanés dans "
                "un sens ou dans l’autre. Vérifiez à ces instants les charges et la dérive à "
                "l’avant pour évaluer la réaction de la voiture."
            ),
            "chassis_roll_per_lat_g_rad_per_g": (
                "Roulis estimé à partir du débattement des suspensions gauche et droite par "
                "rapport à une référence à faible accélération, en rad/g. Positif si la caisse "
                "s’incline vers l’extérieur du virage. Affiché uniquement au-delà de 2 m/s² "
                "d’accélération latérale en valeur absolue. Comparez les phases stables hors "
                "vibreurs."
            ),
            "chassis_pitch_per_long_g_rad_per_g": (
                "Tangage estimé à partir du débattement des suspensions avant et arrière par "
                "rapport à une référence à faible accélération, en rad/g. Positif si l’avant "
                "plonge au freinage ou si l’arrière s’affaisse à l’accélération. Affiché "
                "uniquement au-delà de 2 m/s² d’accélération longitudinale en valeur absolue."
            ),
            "accel_x_road_mps2": (
                "Studio ajoute g × sin(angle de pente) à accel_long_mps2 pour compenser la "
                "pente. Comparez ainsi l’accélération en montée et en descente. La traînée et "
                "la résistance au roulement influent encore sur le résultat."
            ),
            "velocity_heading_rad": (
                "Direction du déplacement en radians, atan2(vel_y, vel_x), mesurée dans le sens "
                "antihoraire depuis l’axe +X du monde. Le cap de la voiture utilise +Y. "
                "Disponible uniquement au-delà de 1 m/s de vitesse horizontale. Utilisez "
                "yaw_misalign_rad pour la comparer à track_heading_rad."
            ),
            "yaw_misalign_rad": (
                "Direction du déplacement moins celle de la piste en radians, entre −π et +π. "
                "Le signe positif indique un mouvement vers la gauche par rapport à la ligne de "
                "référence et le signe négatif vers la droite. Zéro indique un déplacement "
                "parallèle dans le même sens, quel que soit le décalage latéral. Voir beta_deg "
                "pour la dérive du véhicule."
            ),
            "track_node": (
                "Ligne la plus proche du tableau du circuit, numérotée à partir du nœud d’arrivée "
                "(ligne 0). Cet entier diffère de l’identifiant des fichiers de LFS. Utile comme clé "
                "de jointure, peu adapté à l’axe vertical d’un graphique."
            ),
            "track_s_m": (
                "Distance en mètres le long de la ligne de référence du circuit à partir du "
                "nœud d’arrivée. Studio y projette la position de la voiture. La distance "
                "revient à zéro à ce nœud. Utilisez la même référence pour les deux tours car "
                "la projection peut différer de indexed_distance_m."
            ),
            "track_z_m": (
                "Altitude de la ligne de piste à la position de la voiture (m), interpolée entre les "
                "deux nœuds voisins."
            ),
            "track_heading_rad": (
                "Direction de la ligne de piste à la position de la voiture (rad), interpolée entre "
                "nœuds. Mesurée comme velocity_heading_rad dans le sens antihoraire depuis +X. Le "
                "canal heading part de +Y. yaw_misalign_rad donne la direction du déplacement par "
                "rapport à cette ligne."
            ),
            "track_curvature_1_per_m": (
                "Courbure signée κ de la ligne de référence en 1/m. Positive à gauche, négative "
                "à droite et proche de zéro en ligne droite. Le rayon vaut 1/|κ|."
            ),
            "track_radius_m": (
                "Rayon de la ligne de référence en mètres, 1/|κ|, plafonné à 1 000 km. Plus le "
                "rayon est petit, plus le virage est serré. Votre trajectoire peut avoir un "
                "rayon différent. Ce canal seul ne permet pas de prévoir la vitesse de passage."
            ),
            "track_slope_pct": (
                "Pente locale (%) calculée à partir du dénivelé et de la distance horizontale le long "
                "de la piste. Positive en montée. Associée à accel_long_mps2 pour corriger l’effet de "
                "la pente."
            ),
            "track_width_m": (
                "Largeur du couloir de circulation en mètres, interpolée entre les nœuds du "
                "circuit. Ses bords peuvent différer de ceux de l’asphalte et des limites de "
                "piste appliquées par LFS."
            ),
            "track_offset_m": (
                "Distance perpendiculaire à la ligne de piste (m). Positive à droite dans le sens de "
                "la marche, négative à gauche. Comparez les tours pour voir où vous utilisez plus de "
                "piste. Le couloir a une largeur track_width_m mais la ligne peut être décentrée."
            ),
            "segment_kind": (
                "Type du segment actuel, straight (ligne droite), left (virage à gauche) ou right "
                "(virage à droite). Permet de regrouper les statistiques par type de segment."
            ),
            "segment_id": (
                "Identifiant entier du segment actuel, ligne droite ou virage. Le segment 0 contient "
                "la ligne d’arrivée et couvre les deux extrémités du tour. Utilisez-le pour regrouper "
                "les mesures par virage sur plusieurs tours et relais."
            ),
            "dl_tc_active": (
                "Voyant d’antipatinage. Il clignote quand le TC réduit la puissance. Allumé en "
                "continu, il indique que le TC est désactivé. Si les interventions se répètent en "
                "sortie, vérifiez le glissement des roues motrices à la remise des gaz et accélérez "
                "plus progressivement. Toujours à 0 en l’absence de voyant."
            ),
            "dl_abs_active": (
                "Voyant d’ABS. Il clignote quand l’ABS réduit la pression de freinage. Allumé en "
                "continu, il indique que l’ABS est désactivé. Comparez le frein et le glissement des "
                "roues pour situer les interventions en ligne droite ou au braquage. Toujours à 0 en "
                "l’absence de voyant."
            ),
            "dl_pit_limiter": "Limiteur de vitesse des stands activé.",
            "dl_handbrake": "Voyant de frein à main serré.",
            "dl_shift_light": (
                "Voyant de changement de rapport de LFS. Comparez son allumage au régime "
                "moteur, au passage du rapport et à l’accélération qui suit. Le voyant seul ne "
                "détermine pas le moment de passage le plus rapide."
            ),
            "dash_lights": (
                "Masque de bits DashLights d’OutGauge indiquant les voyants installés. Il reste "
                "constant pour une voiture et ne renseigne pas sur le tour. Les canaux dl_* sont "
                "décodés à partir de show_lights."
            ),
            "show_lights": (
                "Masque de bits ShowLights d’OutGauge indiquant les voyants allumés (mêmes bits DL_x "
                "que dash_lights). Chaque canal dl_* représente un bit."
            ),
            "ctx_wind": (
                "Réglage du vent selon InSim (0 = nul, 1 = faible, 2 = fort). LFS ne transmet ni la "
                "vitesse mesurée ni la direction du vent."
            ),
            "dl_oil_warn": (
                "Voyant de pression d’huile issu du champ ShowLights d’OutGauge. Ce bit indique "
                "si le voyant est allumé. LFS ne fournit pas de mesure exploitable de la "
                "pression ni de la température d’huile dans ces canaux."
            ),
            "dl_battery_warn": "Alerte de batterie ou d’alternateur.",
            "dl_fullbeam": "Feux de route allumés.",
            "dl_signal_l": "Clignotant gauche.",
            "dl_signal_r": "Clignotant droit.",
        },
        suffixes=(
            (
                "_susp_deflect_m",
                (
                    "Compression de la suspension de cette roue en mètres par rapport à la position "
                    "sans charge. Comparez les quatre courbes au freinage, en virage et sur les "
                    "vibreurs. Un pic d’un seul côté peut signaler une bosse ou un vibreur."
                ),
            ),
            (
                "_vertical_load_n",
                (
                    "Charge perpendiculaire à la chaussée en newtons. Une valeur proche de zéro "
                    "indique un pneu très peu chargé. Vérifiez le contact au sol avec l’indicateur "
                    "touching de la roue. Comparez les deux côtés de chaque essieu pour suivre les "
                    "transferts de charge."
                ),
            ),
            (
                "_slip_ratio",
                (
                    "Taux de glissement longitudinal. Zéro indique un roulement sans glissement. Il "
                    "est positif si la roue tourne trop vite par rapport à l’avancement, négatif si "
                    "elle tourne trop lentement. À charge comparable, repérez le point où davantage "
                    "de glissement ne produit plus de force longitudinale supplémentaire."
                ),
            ),
            (
                "_tan_slip_angle",
                (
                    "Tangente de l’angle entre l’orientation de la roue et son déplacement. "
                    "Utilisez atan pour retrouver l’angle en radians. Comparez la force latérale à "
                    "charge similaire. L’angle de dérive à la force maximale peut varier selon le "
                    "pneu et les conditions."
                ),
            ),
            (
                "_x_force_n",
                (
                    "Force de la roue suivant l’axe X de la voiture en newtons, positive à droite. "
                    "Quand la roue est braquée, cette valeur combine les forces latérale et "
                    "longitudinale. Utilisez tyre_lat_force et tyre_long_force pour les lire dans "
                    "le repère de la roue."
                ),
            ),
            (
                "_y_force_n",
                (
                    "Force de la roue vers l’avant dans le repère du véhicule (N) selon OutSim. Sur une "
                    "roue braquée, une partie de la force latérale (F_lat·sin(steer)) ressemble à un "
                    "freinage. Utilisez tyre_long_force pour distinguer traction et freinage."
                ),
            ),
            (
                "_tyre_lat_force_n",
                (
                    "Force latérale du pneu en newtons, positive vers sa droite. Studio tient "
                    "compte de l’angle de braquage de cette roue pour changer de repère. Comparez "
                    "la force et la dérive à charge et freinage similaires avant d’interpréter un "
                    "plateau comme une limite d’adhérence."
                ),
            ),
            (
                "_tyre_long_force_n",
                (
                    "Force longitudinale dans l’empreinte au sol (N), dans le sens de roulement. Positive "
                    "en traction, négative au freinage et proche de zéro en roue libre, même en virage. "
                    "D’après l’ellipse d’adhérence, une forte sollicitation latérale réduit la force "
                    "longitudinale encore disponible."
                ),
            ),
            (
                "_ang_vel_rads",
                (
                    "Vitesse angulaire de la roue en rad/s. Multipliez-la par le rayon de roulement "
                    "effectif pour estimer la vitesse de la bande de roulement. Pour le glissement "
                    "longitudinal, utilisez le taux de chaque roue, car elles peuvent rouler à des "
                    "vitesses différentes en virage."
                ),
            ),
            (
                "_lean_rel_road_rad",
                (
                    "Carrossage de la roue par rapport à la piste en radians. Comparez-le à la "
                    "charge et à la force latérale dans la même phase du virage. L’angle varie avec "
                    "le débattement de la suspension."
                ),
            ),
            (
                "_air_temp_c",
                (
                    "Température de l’air à l’intérieur du pneu en °C. Comparez la même roue au "
                    "même endroit sur plusieurs tours. En cas de hausse, vérifiez aussi le "
                    "glissement et la charge. OutSim et OutGauge ne fournissent pas séparément les "
                    "températures de la bande de roulement et de la carcasse."
                ),
            ),
            (
                "_slip_fraction",
                (
                    "Part de la surface de contact du pneu qui glisse, de 0 à 1. Près de 1, presque "
                    "toute la surface glisse. Comparez le taux de glissement et l’angle de dérive "
                    "pour distinguer glissement longitudinal, latéral ou combiné."
                ),
            ),
            (
                "_touching",
                (
                    "1 quand le pneu touche une surface, 0 quand il est en l’air. Utilisez ce canal pour "
                    "masquer les mesures du pneu sans signification en vol."
                ),
            ),
            (
                "_steer_rad",
                (
                    "Angle de cette roue en radians, positif vers la gauche. Le parallélisme et la "
                    "géométrie de direction peuvent entraîner des écarts entre les roues. Comparez "
                    "les deux roues avant à input_steer au même instant."
                ),
            ),
            (
                "_lockup",
                (
                    "Studio signale un blocage à partir de 25 km/h quand le pneu est en appui, "
                    "qu’au moins 95 % de la surface de contact glisse et que le glissement "
                    "longitudinal négatif est suffisant, éventuellement avec de la dérive. La roue "
                    "peut encore tourner."
                ),
            ),
            (
                "_wheelspin",
                (
                    "Studio signale un patinage quand le pneu est en appui, qu’au moins 95 % de sa "
                    "surface de contact glisse et que le glissement longitudinal positif est "
                    "suffisant. La roue peut aussi glisser latéralement en même temps. Vérifiez "
                    "l’accélérateur et la charge de la roue."
                ),
            ),
            (
                "_sliding",
                (
                    "Studio signale une glissade latérale à partir de 3 m/s quand le pneu est en "
                    "appui, qu’au moins 95 % de sa surface de contact glisse et que la dérive est "
                    "suffisante, seule ou avec du glissement longitudinal. Comparez les deux "
                    "essieux au même instant."
                ),
            ),
            (
                "_susp_speed_mps",
                (
                    "Vitesse de variation du débattement en m/s, positive en compression et "
                    "négative en détente. Les hautes et basses vitesses de l’histogramme concernent "
                    "le mouvement de la suspension. Localisez les pics sur le circuit avant de les "
                    "attribuer aux vibreurs ou aux mouvements de caisse."
                ),
            ),
        ),
        prefixes=(
            (
                "friction_use_",
                (
                    "Utilisation estimée de l’ellipse d’adhérence du pneu, √((F_long / (μ_long × "
                    "Fz))² + (F_lat / (μ_lat × Fz))²). Fz est la charge mesurée, appui "
                    "aérodynamique inclus. Le profil de la voiture fournit les coefficients du "
                    "pneu. La limite du modèle vaut 1. Au-delà, vérifiez le glissement, les "
                    "variations de charge et les coefficients. Valeur absente sans contact, sous 50 "
                    "N ou sous 10 % de la charge statique de la roue."
                ),
            ),
            (
                "tyre_work_w_",
                (
                    "Puissance dissipée par glissement de ce pneu en watts, estimée par v × "
                    "(|F_long × slip_ratio| + |F_lat × tan(α)|). Studio utilise la vitesse au sol "
                    "ou, à défaut, le compteur. Intégrez chaque roue séparément dans le temps pour "
                    "estimer l’énergie en joules. Ce canal ne mesure pas l’usure et ne prédit pas "
                    "la pression."
                ),
            ),
        ),
        groups={
            "Vehicle": (
                "État de base de la voiture, avec la vitesse au compteur d’OutGauge et la vitesse "
                "réelle au sol d’OutSim."
            ),
            "Engine": (
                "OutGauge fournit régime, rapport, niveau de carburant et suralimentation. OutSim "
                "fournit vitesse angulaire du moteur et couple disponible. Les températures moteur et "
                "huile et la pression d’huile restent à 0 dans LFS."
            ),
            "Driver": (
                "Pédales, frein à main, braquage demandé et couple de direction. Comparez les "
                "commandes et la réaction de la voiture au même endroit sur plusieurs tours."
            ),
            "Chassis": (
                "Accélération, vitesse, vitesse angulaire et orientation fournies par OutSim. "
                "Les axes de la carte pointent vers l’est (X), le nord (Y) et le haut (Z). "
                "Studio utilise le cap pour exprimer les composantes horizontales selon les "
                "axes longitudinal et transversal de la voiture."
            ),
            "Suspension": (
                "Débattement de suspension, charge verticale, vitesse d’amortisseur et angle de "
                "braquage de chaque roue."
            ),
            "Tyre": (
                "Taux de glissement, tangente de l’angle de dérive, forces, température de "
                "l’air et contact au sol de chaque pneu."
            ),
            "Aids": (
                "Voyants du tableau de bord fournis par OutGauge. DashLights indique les "
                "voyants installés, ShowLights ceux qui sont allumés. Un voyant TC ou ABS "
                "allumé en permanence peut indiquer que l’aide est désactivée."
            ),
            "Derived": (
                "Grandeurs calculées par Studio à partir des données brutes OutSim et OutGauge, dont "
                "l’indice de sous-virage, les transferts de charge et l’utilisation de l’adhérence."
            ),
            "Lap": (
                "Temps et distances sur le tour utilisés en abscisse et pour aligner les courbes de "
                "différents tours."
            ),
            "Track": (
                "Géométrie du circuit à la position projetée de la voiture. Elle comprend la "
                "courbure, le rayon, la pente, la largeur du couloir et le décalage latéral de "
                "la voiture par rapport à la ligne de référence."
            ),
            "Context": (
                "Informations de session enregistrées avec chaque échantillon, dont la voiture, "
                "le circuit, la météo, le vent et les dernières données de tour et "
                "d’intermédiaires fournies par InSim pour la voiture à l’écran. Utilisez ces "
                "champs pour grouper les captures et repérer les changements de session."
            ),
        },
        default="",
    ),
    focus=ChannelHelp(
        columns={
            "speed_ms": (
                (
                    "Comparez avec ground_speed_ms et vérifiez le glissement longitudinal de chaque roue "
                    "quand les deux vitesses divergent."
                ),
                (
                    "Un compteur trop bas au freinage peut indiquer un blocage. Trop haut en sortie, il "
                    "peut révéler un patinage."
                ),
            ),
            "ground_speed_ms": (
                (
                    "Comparez la vitesse minimale et celle à un point fixe en sortie. Vérifiez "
                    "l’écart de temps au freinage suivant."
                ),
                (
                    "Si une entrée plus rapide retarde la remise des gaz à fond, comparez votre "
                    "vitesse sur la ligne droite suivante."
                ),
            ),
            "throttle": (
                (
                    "Comparez la remise des gaz au glissement des roues motrices et au temps passé "
                    "à pleine charge."
                ),
                (
                    "Si les roues patinent en sortie, essayez de remettre les gaz en redressant le "
                    "volant."
                ),
            ),
            "brake": (
                (
                    "Comparez le début du freinage, la vitesse de relâchement et la vitesse d’entrée à "
                    "chaque tour."
                ),
                (
                    "Si les roues avant se bloquent à l’inscription, comparez le relâchement du "
                    "frein à un tour sans blocage."
                ),
            ),
            "input_steer": (
                (
                    "Comparez corrections et vitesse de lacet au même endroit sur plusieurs tours pour "
                    "évaluer la réponse de la voiture."
                ),
                (
                    "Si vous corrigez souvent, vérifiez si vous avez braqué plus tôt ou abordé le "
                    "virage plus vite que lors d’un tour plus stable."
                ),
            ),
            "steer_torque_nm": (
                (
                    "Comparez le couple de direction à la dérive avant, aux charges des roues et à "
                    "la réponse en lacet quand le braquage augmente."
                ),
                (
                    "Si la direction s’allège en milieu de virage, vérifiez si braquer davantage "
                    "resserre votre trajectoire."
                ),
            ),
            "accel_long_mps2": (
                (
                    "Comparez la décélération à vitesse égale et repérez le début du relâchement du "
                    "frein."
                ),
                (
                    "Vérifiez comment vous relâchez le frein en braquant et si la voiture reste stable."
                ),
            ),
            "accel_lat_mps2": (
                (
                    "Comparez l’accélération latérale à vitesse similaire et vérifiez la "
                    "trajectoire, le dévers et les charges des pneus."
                ),
                (
                    "Si le pic est plus élevé sur un tour, vérifiez si vous avez aussi conservé "
                    "davantage de vitesse en sortie."
                ),
            ),
            "understeer_index": (
                (
                    "Comparez les pics à l’entrée, à la corde et en sortie avec le relâchement du frein "
                    "et la remise des gaz."
                ),
                (
                    "Si la voiture élargit, vérifiez la vitesse d’entrée. Si l’arrière décroche en "
                    "sortie, remettez les gaz plus progressivement."
                ),
            ),
            "brake_bias_front_real": (
                (
                    "Comparez la part avant de la force de freinage aux charges par essieu et au "
                    "glissement des roues au relâchement du frein."
                ),
                (
                    "En cas d’instabilité à l’entrée, comparez le moment du relâchement et celui du "
                    "braquage à un tour plus stable."
                ),
            ),
        },
        suffixes=(
            (
                "_slip_ratio",
                (
                    (
                        "À charge similaire, vérifiez si davantage de glissement augmente la force "
                        "longitudinale au freinage ou à l’accélération."
                    ),
                    (
                        "Vérifiez si un relâchement du frein ou une remise des gaz plus souple réduit les "
                        "variations brusques de glissement."
                    ),
                ),
            ),
            (
                "_tan_slip_angle",
                (
                    (
                        "Comparez les angles de dérive avant et arrière aux forces des pneus en entrée, "
                        "à la corde et en sortie."
                    ),
                    (
                        "Si les pneus avant glissent, vérifiez si braquer davantage modifie la "
                        "trajectoire ou augmente seulement la dérive."
                    ),
                ),
            ),
            (
                "_vertical_load_n",
                (
                    (
                        "Comparez les charges intérieure et extérieure de chaque essieu au braquage et au "
                        "débraquage."
                    ),
                    (
                        "Vérifiez comment la charge de la roue intérieure évolue en relâchant le frein "
                        "et en braquant."
                    ),
                ),
            ),
            (
                "_susp_speed_mps",
                (
                    (
                        "Comparez les vitesses de compression et de détente sur les vibreurs et en "
                        "appui stable."
                    ),
                    (
                        "Si la voiture rebondit après un vibreur, comparez le moment de la remise des "
                        "gaz sur plusieurs trajectoires."
                    ),
                ),
            ),
        ),
        prefixes=(
            (
                "friction_use_",
                (
                    (
                        "Identifiez la roue qui sollicite le plus son adhérence estimée et comparez sa charge "
                        "et son glissement entre les tours."
                    ),
                    (
                        "Si une roue patine en sortie, débraquez davantage avant de remettre les gaz à fond."
                    ),
                ),
            ),
            (
                "tyre_work_w_",
                (
                    (
                        "Comparez les pertes d’énergie estimées par roue aux glissements et aux "
                        "variations de température de l’air dans le pneu."
                    ),
                    (
                        "Repérez les virages où le patinage ou la glissade se prolonge sur plusieurs "
                        "tours consécutifs."
                    ),
                ),
            ),
        ),
        groups={
            "Driver": (
                ("Comparez les pédales et le braquage au même endroit sur plusieurs tours."),
                (
                    "Repérez un virage où vous répétez la même correction et comparez votre vitesse "
                    "d’entrée."
                ),
            ),
            "Engine": (
                (
                    "Comparez le régime, les changements de rapport et la consommation sur le "
                    "relais. Retenez uniquement les canaux dont le signal est valide."
                ),
                (
                    "Comparez l’accélération après le passage d’un rapport sur la même ligne droite "
                    "à différents tours."
                ),
            ),
            "Chassis": (
                (
                    "Comparez vitesse de lacet et accélération latérale au braquage pour évaluer la "
                    "rapidité de réaction."
                ),
                (
                    "Repérez où la voiture commence à tourner ou élargit. Vérifiez ensuite la vitesse "
                    "d’entrée et le relâchement du frein."
                ),
            ),
            "Suspension": (
                (
                    "Comparez débattement et charge à la roue avant, pendant et après le passage sur un "
                    "vibreur."
                ),
                (
                    "Comparez les trajectoires sur le vibreur pour trouver celle qui permet de "
                    "réaccélérer avec le moins de corrections."
                ),
            ),
            "Tyre": (
                (
                    "Comparez force, glissement et charge du pneu au même endroit sur plusieurs "
                    "tours."
                ),
                (
                    "Vérifiez si les glissades répétées commencent au freinage, au braquage ou à la "
                    "remise des gaz."
                ),
            ),
            "Track": (
                (
                    "Utilisez courbure et pente pour repérer les écarts récurrents de points de freinage "
                    "et de vitesse de sortie entre les tours."
                ),
                (
                    "Utilisez la géométrie pour fixer des repères réguliers au braquage, à la corde et en "
                    "sortie."
                ),
            ),
        },
        default=(
            (
                "Comparez ce canal dans le même secteur de plusieurs tours pour identifier les écarts "
                "récurrents."
            ),
            ("Examinez le volant et les pédales là où la courbe s’écarte du tour de référence."),
        ),
    ),
)
