"""French translations for Studio, the overlay and Observer."""

from __future__ import annotations

FR: dict[str, str] = {
    "Choose laps": "Choisir les tours",
    "Close the lap list (Esc)": "Fermer la liste des tours (Échap)",
    "Pin": "Épingler",
    "Keep the list on the left": "Garder la liste à gauche",
    "Find a lap (Ctrl+L)": "Chercher un tour (Ctrl+L)",
    "Click to choose laps (Ctrl+L)": "Cliquer pour choisir les tours (Ctrl+L)",
    "vs L{n} (previous and best)": "vs L{n} (précédent et meilleur)",
    "Corner time": "Temps en virage",
    (
        "Time between the two edges of the numbered band. The time difference graph above the "
        "plots accumulates from the start of the lap."
    ): (
        "Temps passé entre les deux bords de la bande numérotée. Le graphique au-dessus des "
        "courbes indique l’écart cumulé depuis le début du tour."
    ),
    "Minimum speed": "Vitesse minimale",
    "Lowest recorded speed inside this corner.": (
        "Vitesse la plus basse enregistrée dans ce virage."
    ),
    "Full throttle after apex": "Plein gaz après la corde",
    "Time with at least one wheel spinning inside this corner.": (
        "Durée de patinage d’au moins une roue dans ce virage."
    ),
    "Exit speed": "Vitesse de sortie",
    ("Speed at the end of the numbered band, at the same distance on both laps."): (
        "Vitesse à la fin de la bande numérotée, à la même distance sur les deux tours."
    ),
    "Braking before apex": "Freinage avant la corde",
    "Entry speed": "Vitesse d’entrée",
    ("Speed at the start of the numbered band, at the same distance on both laps."): (
        "Vitesse au début de la bande numérotée, à la même distance sur les deux tours."
    ),
    "Time with at least one wheel locked inside this corner.": (
        "Durée de blocage d’au moins une roue dans ce virage."
    ),
    (
        "Largest suspension travel of either wheel on this axle in the corner, from the 0.5th "
        "to the 99.5th percentile. This does not measure ground clearance."
    ): (
        "Pour chaque roue de cet essieu, on mesure le débattement en virage du 0,5ᵉ au 99,5ᵉ "
        "centile. La valeur affichée est la plus grande des deux. Elle n’indique pas la garde au "
        "sol."
    ),
    ("Largest absolute body angle inside the corner, regardless of direction."): (
        "Angle maximal de la caisse en valeur absolue dans le virage, quel que soit le sens."
    ),
    "Peak roll": "Roulis maximal",
    "Peak pitch": "Tangage maximal",
    "Slip balance": "Écart de dérive",
    (
        "Median front minus rear slip angle within this band. Positive means more front slip, "
        "negative means more rear slip."
    ): (
        "Écart médian de dérive dans cette bande (avant moins arrière). Une valeur positive "
        "indique plus de dérive à l’avant, une valeur négative plus de dérive à l’arrière."
    ),
    "Largest absolute lateral acceleration recorded in the corner.": (
        "Accélération latérale maximale en valeur absolue dans le virage."
    ),
    ("Time with either wheel of this axle sliding sideways in this corner. Overlap counts once."): (
        "Durée de glissement latéral d’au moins une roue de cet essieu dans le virage. Les "
        "glissements simultanés ne comptent qu’une fois."
    ),
    "Largest sector loss": "Plus forte perte par secteur",
    "{share} % of the total time lost on this lap": "{share} % du temps total perdu sur ce tour",
    "Matches the best in every sector.": "Meilleur temps égalé dans chaque secteur.",
    "Two flying laps are needed for comparison.": "Il faut deux tours lancés pour comparer.",
    "Not a flying lap. Excluded from the comparison.": "Tour non lancé. Exclu de la comparaison.",
    "Select a lap in the table.": "Sélectionnez un tour dans le tableau.",
    " (baseline)": " (référence)",
    " (compared)": " (comparé)",
    "Largest high-speed share difference": "Part à haute vitesse : écart maximal",
    "No difference at this precision": "Aucun écart à cette précision",
    "No wheel has data in both laps": "Aucune roue ne dispose de mesures sur les deux tours.",
    "vs best L{n}": "vs meilleur L{n}",
    "vs previous L{n}": "vs précédent L{n}",
    "2 laps · one interval": "2 tours · un intervalle",
    (
        "Choose a lap to compare its time with the fastest eligible lap. The previous lap is "
        "shown only when both laps are consecutive in the same session. A negative gap means "
        "faster."
    ): (
        "Choisissez un tour pour comparer son chrono à celui du meilleur tour admissible. L’écart "
        "au tour précédent s’affiche uniquement pour deux tours consécutifs de la même session. "
        "Un écart négatif indique un gain de temps."
    ),
    "Grip and load": "Adhérence et charge",
    "Slip events": "Glissements",
    "Heat and load": "Température et charge",
    "Turn-in": "Mise en virage",
    "G-G · full lap": "G-G · tour complet",
    "Pedal response": "Réponse aux pédales",
    "Bias and lockup": "Répartition et blocage",
    "Travel and damping": "Débattement et amortissement",
    "Attitude and camber": "Assiette et carrossage",
    "Gear shifts": "Changements de rapport",
    "Corner exit": "Sortie de virage",
    "All charts": "Tous les graphiques",
    "Whole lap": "Tour complet",
    "Corner {n}": "Virage {n}",
    "Previous corner": "Virage précédent",
    "Next corner": "Virage suivant",
    "Manual zoom": "Zoom manuel",
    "Show or hide the time difference graph.": (
        "Afficher ou masquer le graphique des écarts de temps."
    ),
    "{name} (saved)": "{name} (enregistré)",
    "+ Add": "+ Ajouter",
    "Solo chart": "Isoler le graphique",
    "Actions": "Actions",
    "Assign to X": "Affecter à X",
    "Assign to Y": "Affecter à Y",
    "At cursor": "Au curseur",
    "Available ({n})": "Disponibles ({n})",
    "Δ time": "Δ temps",
    "Δ speed": "Δ vitesse",
    "Cursor readings": "Valeurs au curseur",
    "Group channels with matching units on one axis.": (
        "Regrouper les canaux de même unité sur un seul axe."
    ),
    (
        "Move over a graph or use map playback. Each column shows the nearest sample at this "
        "distance or time. L1 is the reference. Choose a lap to compare without changing the "
        "curves. Values keep their units even on a 0–1 plot. A dash means there is no sample."
    ): (
        "Survolez un graphique ou lancez la lecture sur la carte. Chaque colonne affiche "
        "l’échantillon le plus proche de cette distance ou de cet instant. L1 sert de "
        "référence. Choisissez un tour à comparer sans modifier les courbes. Les valeurs "
        "gardent leurs unités même sur un graphique de 0 à 1. Un tiret indique un échantillon "
        "absent."
    ),
    "Name, ID or unit…": "Nom, ID ou unité…",
    "No matching channels": "Aucun canal correspondant",
    "Selected": "Sélection",
    "Show or hide the time difference against L1.": "Afficher ou masquer l’écart de temps avec L1.",
    "Unavailable in these laps": "Indisponible sur ces tours",
    "Use the last cursor sample instead of the lap mean.": (
        "Utiliser le dernier échantillon au curseur au lieu de la moyenne du tour."
    ),
    (
        "The difference from the reference is in percentage points. For example, 62% against "
        "64% gives −2 pp."
    ): (
        "L’écart à la référence est en points de pourcentage. Par exemple, 62 % contre 64 % "
        "donne −2 pp."
    ),
    "The signed difference is the selected lap minus the reference.": (
        "L’écart signé est la valeur du tour sélectionné moins celle de la référence."
    ),
    "Recorded lap": "Tour enregistré",
    "Theoretical line": "Trajectoire théorique",
    "Theoretical line unavailable for {track}.": "Trajectoire théorique indisponible pour {track}.",
    "Draw a geometric estimate of the line through the circuit. It does not account for the car or the driver. Zoom the map to see where it runs on the road.": "Trace une estimation géométrique de la trajectoire sur le circuit. Elle ne tient compte ni de la voiture ni du pilote. Zoomez sur la carte pour voir où elle passe sur la piste.",
    "Fit": "Ajuster",
    "Show the entire track": "Afficher tout le circuit",
    (
        "Solid lines are the selected laps. In lap colours, the highlighted lap sits on top. "
        "The white dashed line is a geometric estimate for the circuit. It does not account "
        "for the car or the driver. Time colours show the local change per 100 m. Zoom with "
        "the wheel or the + and − buttons. Drag to pan. Double-click to fit the track."
    ): (
        "Les traits pleins représentent les tours sélectionnés. En mode Tour, le tour en "
        "surbrillance passe au premier plan. La ligne blanche en tirets représente une "
        "trajectoire théorique calculée d’après la géométrie du circuit, indépendamment de la "
        "voiture et du pilote. En mode Temps gagné / perdu, la couleur indique le gain ou la "
        "perte sur 100 m. Utilisez la molette ou les boutons + et − pour zoomer. Faites "
        "glisser la carte pour la déplacer. Double-cliquez pour afficher tout le circuit."
    ),
    "Select {n} visible": "Sélectionner les {n} visibles",
    "Clear selection": "Effacer la sélection",
    "{n} selected": "{n} sélectionnées",
    ("Click a row to select one capture. Use the boxes or Space to add or remove captures."): (
        "Cliquez sur une ligne pour sélectionner une capture. Utilisez les cases ou la barre "
        "d’espace pour ajouter ou retirer des captures."
    ),
    "Select 1 visible": "Sélectionner la capture visible",
    "1 selected": "1 sélectionnée",
    "best sum − theoretical": "meilleure somme − théorique",
    (
        "The difference between your best sector sum on one lap and the combination of the "
        "fastest sectors across laps. Zero means no time separates them at this precision."
    ): (
        "Écart entre la meilleure somme des secteurs sur un seul tour et la combinaison des "
        "meilleurs secteurs de tous les tours. Zéro indique une égalité à cette précision."
    ),
    "pp": "pp",
    "Yes": "Oui",
    "No": "Non",
    "Go to chart": "Voir le graphique",
    "Best sector sum": "Meilleure somme des secteurs",
    "Sector sum": "Somme des secteurs",
    "equal distances": "distances égales",
    "Sector times": "Temps par secteur",
    (
        "The smallest sum of sectors from a single flying lap. Sector times use interpolated "
        "crossings, so the sum can differ from the recorded lap time."
    ): (
        "Plus petite somme des temps de secteur d’un même tour lancé. La somme peut différer du "
        "chrono enregistré, car les temps de passage sont interpolés."
    ),
    (
        "Each difference is in seconds against the best in its column. Select a heading to "
        "sort. The last column adds the sectors of that lap, while the last row combines the "
        "fastest sectors across laps."
    ): (
        "Chaque écart en secondes est calculé par rapport au meilleur temps de la colonne. "
        "Cliquez sur un titre pour trier. La dernière colonne additionne les secteurs du "
        "tour. La dernière ligne combine les meilleurs secteurs de tous les tours."
    ),
    "Gap by sectors {gap} s": "Écart par secteurs {gap} s",
    "Change per lap": "Variation par tour",
    "Read lap": "Tour affiché",
    "All laps": "Tous les tours",
    (
        "Choose a lap to see its values beside each chart title. The vertical line marks the "
        "same lap on all charts."
    ): (
        "Choisissez un tour pour voir ses valeurs à côté du titre de chaque graphique. La "
        "ligne verticale repère ce même tour sur tous les graphiques."
    ),
    (
        "The dashed line is the best recorded lap. Hollow points are excluded from the "
        "average. Sector totals use interpolated crossing times and may differ slightly."
    ): (
        "Les pointillés indiquent le meilleur tour enregistré. Les points creux sont exclus "
        "de la moyenne. Les sommes des secteurs reposent sur des temps de passage interpolés "
        "et peuvent différer légèrement."
    ),
    "Front left": "Avant gauche",
    "Front right": "Avant droit",
    "Rear left": "Arrière gauche",
    "Rear right": "Arrière droit",
    "Bars": "Barres",
    "Outline": "Contour",
    "Showing the first two selected laps": "Deux premiers tours sélectionnés affichés",
    "High speed": "Haute vitesse",
    "Low speed": "Basse vitesse",
    "Excluded at 0 mm/s": "Exclu à 0 mm/s",
    (
        "Bars compare corners and straights on the same scale. Left means time gained, right "
        "means time lost."
    ): (
        "Les barres comparent virages et lignes droites à la même échelle. Gain à gauche, "
        "perte à droite."
    ),
    # --- Main window and menus ---------------------------------------------
    "Captures": "Captures",
    "Channels": "Canaux",
    "Track map": "Carte du circuit",
    "Elevation": "Dénivelé",
    "Workspace: {path}": "Espace de travail : {path}",
    "&File": "&Fichier",
    "Open Workspace…": "Ouvrir un espace de travail…",
    "Open folder…": "Ouvrir un dossier…",
    "Lap folder": "Dossier des tours",
    "Lap folders": "Dossiers des tours",
    "Lap folders…": "Dossiers des tours…",
    "See the folders laps are saved in, create others and move laps between them.": (
        "Voir les dossiers où les tours sont enregistrés, en créer d’autres et y déplacer des tours."
    ),
    "Laps are saved here, in folders by circuit, car and stint. Click to see the folders, move laps or choose another place.": (
        "Les tours sont enregistrés ici, dans des dossiers par circuit, voiture et relais. Cliquez pour voir les dossiers, déplacer des tours ou choisir un autre emplacement."
    ),
    "Each lap is saved here as soon as it ends, in the folder of its circuit, its car and the start of its stint, for example:": (
        "Chaque tour est enregistré ici dès qu’il se termine, dans le dossier de son circuit, de sa voiture et du début de son relais. Par exemple :"
    ),
    "Change…": "Changer…",
    "Folder": "Dossier",
    "New folder": "Nouveau dossier",
    "New folder…": "Nouveau dossier…",
    "Rename folder": "Renommer le dossier",
    "Rename…": "Renommer…",
    "Name of the folder:": "Nom du dossier :",
    "A folder cannot have that name. These are not allowed:": (
        "Un dossier ne peut pas porter ce nom. Caractères interdits :"
    ),
    "That name is already taken there.": "Ce nom y est déjà utilisé.",
    "Show its laps": "Afficher ses tours",
    "Open in Explorer": "Ouvrir dans l’Explorateur",
    "Move to folder…": "Déplacer vers un dossier…",
    "Show only its folder": "Afficher uniquement son dossier",
    "Open its folder": "Ouvrir son dossier",
    "Move the selected lap here": "Déplacer ici le tour sélectionné",
    "Move the selected laps here": "Déplacer ici les tours sélectionnés",
    "Move the {n} selected laps here": "Déplacer ici les {n} tours sélectionnés",
    "Select laps in the lap list first.": "Sélectionnez d’abord des tours dans la liste.",
    "Files moved: {n}.": "Fichiers déplacés : {n}.",
    "Files not moved: {n}. {why}": "Fichiers non déplacés : {n}. {why}",
    "Organise captures": "Organiser les captures",
    "Organise captures…": "Organiser les captures…",
    "Organise": "Organiser",
    "Captures outside the folder of their circuit and car: {n}.": (
        "Captures hors du dossier de leur circuit et de leur voiture : {n}."
    ),
    "Folders without laps left by earlier versions: {n}.": (
        "Dossiers sans tours laissés par des versions antérieures : {n}."
    ),
    "They will be removed.": "Ils seront supprimés.",
    "Folder now": "Dossier actuel",
    "Goes to": "Destination",
    "The marked captures go to the folder of their circuit, their car and the start of their stint. Files keep their names and none is replaced. Folders with a name of your own start unmarked.": (
        "Les captures cochées iront dans le dossier de leur circuit, de leur voiture et du début de leur relais. Les fichiers gardent leur nom et aucun n’est remplacé. Les dossiers que vous avez nommés vous-même ne sont pas cochés au départ."
    ),
    "Captures that do not say their car or circuit, and stay: {n}.": (
        "Captures sans voiture ou circuit indiqué, qui restent en place : {n}."
    ),
    ("Find lap CSVs in this folder and its subfolders. New captures go here too."): (
        "Chercher les CSV de tours dans ce dossier et ses sous-dossiers. Les nouvelles "
        "captures seront aussi enregistrées ici."
    ),
    "No laps match the filter.": "Aucun tour ne correspond au filtre.",
    "No laps found. Open a folder with lap CSVs or start a capture.": (
        "Aucun tour trouvé. Ouvrez un dossier de CSV de tours ou lancez une capture."
    ),
    "Clear Lap Cache": "Vider le cache des tours",
    "Import RAF…": "Importer un RAF…",
    (
        "Convert an LFS RAF (Replay Analyser File) into per-lap CSVs inside the current "
        "workspace, ready for comparison."
    ): (
        "Convertir un fichier RAF de LFS (Replay Analyser File) en un CSV par tour dans "
        "l’espace de travail actuel pour comparer les tours."
    ),
    "&Quit": "&Quitter",
    "&View": "&Affichage",
    "Reset Layout": "Réinitialiser la disposition",
    "&Language": "&Langue",
    "{author} (wuu in LFS, naiqun in CESAV) created LFS Race Engineer, inspired by his experience as a member of the CESAV community and the BRM team.": "{author} (wuu sur LFS, naiqun sur CESAV) a créé LFS Race Engineer en s’inspirant de son expérience au sein de la communauté CESAV et de l’équipe BRM.",
    "LFS Race Engineer is free. If you want to support its development, you can send a donation to one of these addresses.": "LFS Race Engineer est gratuit. Si vous souhaitez soutenir son développement, vous pouvez envoyer un don à l’une de ces adresses.",
    "JaumeAC (BRM) · Test driver and software tester": "JaumeAC (BRM) · Pilote d’essai et testeur de l’application",
    # Studio appearance
    "&Personalization": "&Personnalisation",
    "Skin": "Thème",
    "Aurora": "Aurore boréale",
    "90s": "Années 90",
    "Single-seater": "Monoplace",
    "Rally": "Rallye",
    "Emerald": "Émeraude",
    "Neon": "Néon",
    "Graphite": "Graphite",
    "Carbon": "Carbone",
    "Blueprint": "Plan technique",
    "Voltage": "Haute tension",
    "Dark mode": "Sombre",
    "Light mode": "Clair",
    "Startup sound": "Son au démarrage",
    "Custom image": "Image personnalisée",
    "No image": "Aucune image",
    "Choose image…": "Choisir une image…",
    "Custom skin": "Thème personnalisé",
    "Edit custom skin…": "Modifier le thème personnalisé…",
    "Based on": "Basé sur",
    "Colours": "Couleurs",
    "Typefaces": "Polices",
    "Background": "Arrière-plan",
    "Panels": "Panneaux",
    "Menu bar": "Barre de menus",
    "Accent": "Accent",
    "Text": "Texte",
    "Secondary text": "Texte secondaire",
    "Menu text": "Texte du menu",
    "Titles": "Titres",
    "Figures": "Chiffres",
    "Start again from this design": "Repartir de ce thème",
    "Open skin file…": "Ouvrir un fichier de thème…",
    "Save skin file…": "Enregistrer le fichier de thème…",
    "LFS Race Engineer skin (*.lfsre-skin)": "Thème LFS Race Engineer (*.lfsre-skin)",
    "This file is not a skin of LFS Race Engineer.": "Ce fichier n’est pas un thème LFS Race Engineer.",
    "The skin could not be saved. Check your storage space and permissions.": "Impossible d’enregistrer le thème. Vérifiez l’espace disponible et les autorisations.",
    "Low contrast: {first} on {second} ({ratio}:1)": "Contraste faible : {first} sur {second} ({ratio}:1)",
    "Colours with a meaning, such as faster and slower times or warnings, keep their hue. Studio only adjusts how light they are so that they stay readable. The map is never recoloured.": "Les couleurs qui ont un sens, comme celles des temps plus rapides ou plus lents et des alertes, gardent leur teinte. Studio ajuste seulement leur clarté pour qu’elles restent lisibles. La carte n’est jamais recolorée.",
    "Images (*.png *.jpg *.jpeg *.webp)": "Images (*.png *.jpg *.jpeg *.webp)",
    "Choose a PNG, JPG or WebP image up to 8 MB and 25 megapixels.": "Choisissez une image PNG, JPG ou WebP de 8 Mo et 25 mégapixels maximum.",
    "The image could not be saved. Check your storage space and permissions.": "Impossible d’enregistrer l’image. Vérifiez l’espace disponible et les droits d’écriture.",
    "Configure LFS…": "Configurer LFS…",
    "Set up OutSim, OutGauge and InSim automatically or follow the manual steps.": (
        "Configurez automatiquement OutSim, OutGauge et InSim ou suivez la procédure manuelle."
    ),
    "&Help": "A&ide",
    "Channel guide…": "Guide des canaux…",
    (
        "Open the telemetry guide: what each channel measures and how to read it, in plain "
        "language."
    ): (
        "Ouvrir le guide de télémétrie pour comprendre ce que mesure chaque canal et comment "
        "l’interpréter."
    ),
    "User manual…": "Manuel d’utilisation…",
    "About": "À propos",
    "Choose workspace folder": "Choisir le dossier de travail",
    "Capture folder unavailable": "Dossier de capture indisponible",
    (
        "Could not open the capture folder.\n{path}\n{error}\n\nChoose another folder to continue "
        "or cancel to close LFS Race Engineer."
    ): (
        "Impossible d’ouvrir le dossier de capture.\n{path}\n{error}\n\nChoisissez un autre "
        "dossier pour continuer ou annulez pour fermer LFS Race Engineer."
    ),
    "Lap cache cleared: {n} files, {mb:.0f} MB freed.": (
        "Cache des tours vidé : {n} fichiers, {mb:.0f} MB libérés."
    ),
    "Import RAF replay-analyser file": "Importer un fichier RAF d’analyse de replay",
    "LFS RAF files (*.raf);;All files (*)": "Fichiers RAF de LFS (*.raf);;Tous les fichiers (*)",
    (
        "LFS Race Engineer {version}\nNative dockable analyser built on PySide6 + pyqtgraph."
        "\n\nOn Windows, open Configure LFS… to review and apply the changes to cfg.txt with "
        "LFS closed. Manual steps are also available.\nWhen starting LFS manually, type "
        "/insim {port} in the chat."
    ): (
        "LFS Race Engineer {version}\nOutil d’analyse natif à panneaux ancrables basé sur "
        "PySide6 + pyqtgraph.\n\nSous Windows, fermez LFS et ouvrez « Configurer LFS… » pour "
        "vérifier et appliquer les changements dans cfg.txt. La procédure manuelle reste "
        "disponible.\nSi vous lancez LFS manuellement, saisissez /insim {port} dans le chat."
    ),
    "Language": "Langue",
    (
        "Language: {language}. The change takes effect the next time the application starts; "
        "until then the interface stays as it is.\n\nRestart now?"
    ): (
        "Langue : {language}. La modification prendra effet au prochain lancement. D’ici là, "
        "l’interface restera dans la langue actuelle.\n\nRedémarrer maintenant ?"
    ),
    "Unexpected error": "Erreur inattendue",
    (
        "Something went wrong: {error}\n\nThe application will keep running. Details were "
        "written to:\n{path}"
    ): (
        "Une erreur est survenue : {error}\n\nL’application reste ouverte. Détails enregistrés "
        "dans le fichier suivant :\n{path}"
    ),
    # --- Captures panel ----------------------------------------------------
    "Filter (file, car, track)…": "Filtrer (fichier, voiture, circuit)…",
    "Refresh Captures": "Actualiser les captures",
    "Refresh": "Actualiser",
    "0 captures": "0 capture",
    "{n} captures": "{n} captures",
    "reading {n}…": "lecture de {n}…",
    "File": "Fichier",
    "Type": "Type",
    "Car": "Voiture",
    "Track": "Circuit",
    "Samples": "Échantillons",
    "Lap (s)": "Tour (s)",
    "Dist (m)": "Dist. (m)",
    "Size (KB)": "Taille (KB)",
    "Session": "Session",
    "Import": "Tour importé",
    "Lap": "Tour",
    "{lap} (partial)": "{lap} (partiel)",
    "{lap} (start)": "{lap} (départ)",
    "Reading this capture…": "Lecture de cette capture…",
    "Session file: everything recorded in one run, not a lap.": (
        "Ce fichier contient toute la session enregistrée en une fois, pas un tour isolé."
    ),
    "Not a whole lap: left out of averages and trends.": (
        "Tour incomplet, exclu des moyennes et tendances."
    ),
    "Lap time reported by LFS.": "Temps au tour fourni par LFS.",
    "Lap time measured in the file (LFS reported none).": (
        "Temps au tour calculé à partir du fichier, faute de chrono fourni par LFS."
    ),
    "The file has no telemetry samples.": "Le fichier ne contient aucun échantillon de télémétrie.",
    # --- Channels panel ----------------------------------------------------
    "Clear all": "Tout effacer",
    "Defaults": "Par défaut",
    "Friction circle": "Cercle d’adhérence",
    (
        "Show the channels needed to read a friction-circle / g-g diagram: long+lat "
        "acceleration and per-wheel μ-use."
    ): (
        "Afficher les canaux du cercle d’adhérence (diagramme G-G) : accélérations "
        "longitudinale et latérale et utilisation de μ par roue."
    ),
    "Load transfer": "Transfert de charge",
    ("Show vertical-load per wheel plus longitudinal / lateral transfer."): (
        "Afficher la charge verticale par roue et les transferts longitudinal et latéral."
    ),
    "Expand": "Développer",
    "Collapse": "Réduire",
    "Saved channel selections. Pick one to apply it.": (
        "Sélections de canaux enregistrées. Choisissez-en une pour l’appliquer."
    ),
    "Save…": "Enregistrer…",
    "Save the current channel selection as a named preset.": (
        "Enregistrer la sélection de canaux actuelle comme préréglage nommé."
    ),
    "Delete": "Supprimer",
    "Delete the selected preset.": "Supprimer le préréglage sélectionné.",
    "Preset:": "Préréglage :",
    "Maximum {n} channels at once — untick one before adding another.": (
        "Maximum {n} canaux à la fois. Décochez-en un avant d’en ajouter un autre."
    ),
    "{n} / {max} channels selected ({hidden} not in this list).": (
        "{n} / {max} canaux sélectionnés ({hidden} hors liste)."
    ),
    "{n} / {max} channels selected.": "{n} / {max} canaux sélectionnés.",
    "(no preset)": "(aucun préréglage)",
    "Save preset": "Enregistrer le préréglage",
    "Tick at least one channel before saving a preset.": (
        "Cochez au moins un canal avant d’enregistrer un préréglage."
    ),
    "Save channel preset": "Enregistrer le préréglage de canaux",
    "Preset name (e.g. Qualifying, Race start, Brake balance):": (
        "Nom du préréglage (ex. Qualifications, Départ de course, Répartition du freinage) :"
    ),
    "Overwrite preset?": "Remplacer le préréglage ?",
    "A preset named ‘{name}’ already exists. Overwrite it?": (
        "Un préréglage nommé « {name} » existe déjà. Le remplacer ?"
    ),
    "Delete preset?": "Supprimer le préréglage ?",
    "Delete preset ‘{name}’?": "Supprimer le préréglage « {name} » ?",
    "Channel": "Canal",
    "Units": "Unités",
    "Edit chart": "Modifier le graphique",
    "Remove chart": "Supprimer le graphique",
    "Move chart up": "Monter le graphique",
    "Move chart down": "Descendre le graphique",
    "Edit chart…": "Modifier le graphique…",
    "Use “+ Add” to place a chart on this tab.": (
        "Utilisez « + Ajouter » pour placer un graphique dans cet onglet."
    ),
    "View": "Vue",
    ("Save all tabs and charts in this view. The lap files stay separate."): (
        "Enregistrer tous les onglets et graphiques de cette vue. Les fichiers de tours "
        "restent séparés."
    ),
    "Save this view under another name.": "Enregistrer cette vue sous un autre nom.",
    "Delete this saved view. Built-in views cannot be deleted.": (
        "Supprimer cette vue enregistrée. Les vues intégrées ne peuvent pas être supprimées."
    ),
    "Enlarge the active chart. Press again to restore the tab.": (
        "Agrandir le graphique actif. Appuyez à nouveau pour rétablir l’onglet."
    ),
    "Zoom and pan all graphs on this tab together.": (
        "Synchroniser le zoom et le déplacement des graphiques de cet onglet."
    ),
    ("Show the whole lap on all graphs in this tab. Double-click a graph to reset its zoom."): (
        "Afficher le tour complet sur tous les graphiques de cet onglet. Double-cliquez sur "
        "un graphique pour réinitialiser son zoom."
    ),
    ("Save an image of the active chart with the car, track, laps and lap times."): (
        "Enregistrer une image du graphique actif avec la voiture, le circuit, les tours et "
        "les chronos."
    ),
    "Active chart…": "Graphique actif…",
    "Whole tab…": "Onglet entier…",
    (
        "Save the active chart as a table with lap names, units and column details. Line "
        "graphs include each visible sample."
    ): (
        "Enregistrer le graphique actif sous forme de tableau avec les noms des tours, les "
        "unités et le détail des colonnes. Les courbes incluent chaque échantillon visible."
    ),
    "Active chart · all visible samples…": "Graphique actif · tous les échantillons visibles…",
    "Double-click a tab to rename it. Drag to reorder.": (
        "Double-cliquez sur un onglet pour le renommer. Faites-le glisser pour le déplacer."
    ),
    "Unsaved view": "Vue non enregistrée",
    "Delete view": "Supprimer la vue",
    "Export chart as PNG": "Exporter le graphique en PNG",
    "Export tab as PNG": "Exporter l’onglet en PNG",
    "Export chart data as CSV": "Exporter les données du graphique en CSV",
    "New tab": "Nouvel onglet",
    "Tab name": "Nom de l’onglet",
    "Rename tab": "Renommer l’onglet",
    "Rename tab…": "Renommer l’onglet…",
    "Close tab": "Fermer l’onglet",
    (
        "Start with the six tabs or choose Blank view. Select a chart and edit it in the "
        "Channels panel. The blue outline marks the active chart for export. Use + Add for "
        "another chart or tab. Save keeps all tabs and charts together so you can reuse them "
        "with other laps."
    ): (
        "Partez des six onglets ou choisissez Vue vide. Sélectionnez un graphique et modifiez-le "
        "dans le panneau Canaux. Le cadre bleu indique le graphique actif pour l’export. Utilisez "
        "+ Ajouter pour insérer un graphique ou un onglet. Cliquez sur Enregistrer pour "
        "réutiliser l’ensemble des onglets et graphiques avec d’autres tours."
    ),
    "Save view": "Enregistrer la vue",
    "View name": "Nom de la vue",
    "Select a chart to export first.": "Sélectionnez d’abord un graphique à exporter.",
    "This tab has nothing to export yet.": "Cet onglet ne contient encore rien à exporter.",
    "Load a lap and select channels before exporting.": (
        "Chargez un tour et sélectionnez des canaux avant l’export."
    ),
    "Tab": "Onglet",
    "A view needs at least one tab.": "Une vue doit contenir au moins un onglet.",
    "This version cannot display charts of type ‘{kind}’.": (
        "Cette version ne peut pas afficher les graphiques de type « {kind} »."
    ),
    "Active chart · one row every {step} m…": "Graphique actif · une ligne tous les {step} m…",
    "Whole tab · one row every {step} m…": "Onglet entier · une ligne tous les {step} m…",
    "Save changes to ‘{n}’ before switching views?": (
        "Enregistrer les modifications de « {n} » avant de changer de vue ?"
    ),
    "Saved view ‘{n}’.": "Vue « {n} » enregistrée.",
    "Delete the saved view ‘{n}’? This cannot be undone.": (
        "Supprimer la vue enregistrée « {n} » ? Cette action est irréversible."
    ),
    "Deleted view ‘{n}’.": "Vue « {n} » supprimée.",
    "Save changes to ‘{n}’ before closing?": (
        "Enregistrer les modifications de « {n} » avant de fermer ?"
    ),
    "Remove the tab ‘{n}’ from this view?": "Retirer l’onglet « {n} » de cette vue ?",
    "Could not update this chart ({error}).": "Impossible d’actualiser ce graphique ({error}).",
    ("Could not open ‘{file}’ ({err}). The file is unchanged. Showing the standard view."): (
        "Impossible d’ouvrir « {file} » ({err}). Le fichier reste intact. La vue standard "
        "s’affiche."
    ),
    "Tab {n}": "Onglet {n}",
    "Choose up to {n} channels per chart.": "Choisissez jusqu’à {n} canaux par graphique.",
    "‘{n}’ is reserved for a built-in view. Choose another name.": (
        "« {n} » désigne une vue intégrée. Choisissez un autre nom."
    ),
    "A view named ‘{n}’ already exists. Replace it?": (
        "Une vue nommée « {n} » existe déjà. La remplacer ?"
    ),
    "Could not delete the view ({err}).": "Impossible de supprimer la vue ({err}).",
    "Tab 1": "Onglet 1",
    "Could not open the view ({err}).": "Impossible d’ouvrir la vue ({err}).",
    "Could not update chart ‘{title}’ ({error}).": (
        "Impossible d’actualiser le graphique « {title} » ({error})."
    ),
    "Standard view": "Vue standard",
    "Blank view": "Vue vide",
    "My charts": "Mes graphiques",
    "Graph 1": "Graphique 1",
    "Pedals": "Pédales",
    "Pedal rates": "Vitesse d’actionnement des pédales",
    "Overlap and coasting": "Frein et gaz simultanés, roue libre",
    "Braking with steering input": "Freinage avec braquage",
    "Contact": "Contact",
    "Longitudinal slip": "Glissement longitudinal",
    "Slip angles": "Angles de dérive",
    "Tyre power loss": "Puissance dissipée par les pneus",
    "Tyre air temperature": "Température de l’air dans les pneus",
    "Loads": "Charges",
    "Load distribution": "Répartition des charges",
    "Axle compression": "Compression par essieu",
    "Compression difference": "Écart de compression",
    "Front wheel angles": "Angles des roues avant",
    "Steering torque": "Couple de direction",
    "Steering rate": "Vitesse de braquage",
    "Steering reversals": "Inversions de braquage",
    "Forces": "Forces",
    "Longitudinal forces": "Forces longitudinales",
    "Lateral forces": "Forces latérales",
    "Drivetrain": "Transmission",
    "Wheel rotation": "Rotation des roues",
    "Indicated and ground speed": "Vitesse indiquée et vitesse au sol",
    "Select X first, then Y in Channels.": "Dans Canaux, sélectionnez X puis Y.",
    "Tick channels in the side panel or use the pencil to choose them.": (
        "Cochez les canaux dans le panneau latéral ou utilisez le crayon pour les choisir."
    ),
    # --- Telemetry tab: workbooks, worksheets and components ---------------
    "Title": "Titre",
    "Graph": "Courbe",
    "Bar": "Barres",
    "XY scatter": "Nuage de points XY",
    "Overlay traces": "Superposer les courbes",
    "Normalize traces (0–1)": "Normaliser les courbes (0–1)",
    "X channel": "Canal X",
    "Y channel": "Canal Y",
    "{n} / {max} selected — over the limit.": "{n} / {max} sélectionnés — limite dépassée.",
    "{n} / {max} selected.": "{n} / {max} sélectionnés.",
    "An XY scatter needs one channel for each axis.": (
        "Un nuage de points XY nécessite un canal par axe."
    ),
    "Too many channels": "Trop de canaux",
    "lap mean": "moyenne du tour",
    "value at {where}": "valeur à {where}",
    "The bars follow the cursor of the graphs: move it over a graph.": (
        "Les barres suivent le curseur des courbes. Déplacez-le sur un graphique."
    ),
    "Overlaid": "Superposition",
    "Norm.": "Norm.",
    "(no channels)": "(aucun canal)",
    "{first} (+{rest} more)": "{first} (+{rest} autres)",
    "Save": "Enregistrer",
    "Save as…": "Enregistrer sous…",
    "X-axis: ": "Axe X : ",
    "Distance": "Distance",
    "Time": "Temps",
    "No laps selected": "Aucun tour sélectionné",
    "Link X": "Lier X",
    "Zoom in": "Zoom avant",
    "Zoom out": "Zoom arrière",
    "Reset zoom": "Réinitialiser le zoom",
    "Export PNG…": "Exporter en PNG…",
    "Export graph as PNG": "Exporter la courbe en PNG",
    "Export graph data as CSV": "Exporter les données de la courbe en CSV",
    "No data to export in this view.": "Aucune donnée à exporter dans cette vue.",
    "Export CSV…": "Exporter en CSV…",
    "Export a table by distance as CSV": "Exporter un tableau par distance en CSV",
    "A table by distance needs the x-axis set to Distance.": (
        "Pour un tableau par distance, réglez l’axe X sur Distance."
    ),
    # --- the analysis pages (widgets/question_page.py, question_pages.py) ---
    "Reference: {lap}": "Référence : {lap}",
    (
        "The lap the others are compared with. To fix one for this car and track, right-click "
        "a lap in the Captures panel."
    ): (
        "Tour auquel les autres sont comparés. Pour le définir pour cette voiture et ce "
        "circuit, faites un clic droit sur un tour dans le panneau Captures."
    ),
    # --- the summary page and its table of corners (widgets/corner_table.py) ---
    "Summary": "Résumé",
    "Analysis": "Analyse",
    "Included in averages": "Inclus dans les moyennes",
    "Counts for the best sectors": "Pris en compte pour les meilleurs secteurs",
    "Corner by corner": "Virage par virage",
    ("Distances are measured from the apex. Brackets compare with the reference lap."): (
        "Les distances sont mesurées depuis le point de corde. Les valeurs entre parenthèses "
        "comparent le tour à la référence."
    ),
    (
        "The numbered bands match the corners on the map. Compare entry speed, the lowest "
        "speed and how much speed each lap carries out onto the straight."
    ): (
        "Les bandes numérotées correspondent aux virages de la carte. Comparez les vitesses "
        "d’entrée, les vitesses minimales et la vitesse conservée à la sortie vers la ligne "
        "droite."
    ),
    "Throttle and brake": "Accélérateur et frein",
    (
        "Read the two pedals together. The space between releasing the brake and picking up "
        "the throttle shows where the car rolls freely. Compare that stretch with the reference."
    ): (
        "Observez les deux pédales ensemble. Entre le relâchement du frein et la remise des gaz, "
        "la voiture roule en roue libre. Comparez cette phase à celle du tour de référence."
    ),
    (
        "The trace shows the angle of the steered wheels. Changes of direction within the "
        "same corner can reveal corrections. Compare them with speed and pedal use."
    ): (
        "La courbe indique l’angle des roues directrices. Les changements de direction dans "
        "un même virage peuvent révéler des corrections. Comparez-les à la vitesse et à "
        "l’utilisation des pédales."
    ),
    "Corner": "Virage",
    "In [km/h]": "Entrée [km/h]",
    "Lowest [km/h]": "Mini [km/h]",
    "Out [km/h]": "Sortie [km/h]",
    "Brakes [m before]": "Frein [m avant]",
    "Slows [m before]": "Ralentit [m avant]",
    "Of another car only its positions are known: no pedals, steering or gear.": (
        "D’une autre voiture, seules les positions sont connues : ni pédales, ni volant, "
        "ni rapport."
    ),
    "Full throttle [m after]": "Plein gaz [m après]",
    "same metre": "au même endroit",
    "{n} m earlier": "{n} m plus tôt",
    "{n} m later": "{n} m plus tard",
    "About {title}": "À propos de {title}",
    "Corner {n} · Brakes {brake} · Full throttle {throttle}": (
        "Virage {n} · Frein {brake} · Plein gaz {throttle}"
    ),
    ("The apex is where the bend is tightest. Both laps use the same point."): (
        "Studio prend comme point de corde l’endroit où le virage est le plus serré. Les deux "
        "tours utilisent le même repère."
    ),
    ("Brakes measures metres before the apex at the first brake input above 2 %."): (
        "« Frein » indique à combien de mètres avant le point de corde l’enfoncement de la "
        "pédale dépasse 2 % pour la première fois."
    ),
    (
        "Full throttle measures metres after the apex when the throttle reaches 98 % from "
        "minimum speed onwards. A negative value means before the apex."
    ): (
        "« Plein gaz » indique la distance en mètres après le point de corde. À partir du point "
        "le plus lent du virage, Studio repère le premier instant où l’accélérateur atteint "
        "au moins 98 %. Une distance négative situe ce point avant la corde."
    ),
    (
        "Earlier or later in brackets compares your pedal position on the track with the "
        "reference lap. A dash means no point was detected. Speeds show the difference in km/h."
    ): (
        "Les mentions « plus tôt » ou « plus tard » comparent le point d’actionnement des "
        "pédales à celui du tour de référence. Un tiret indique qu’aucun point n’a été "
        "détecté. Les écarts de vitesse sont en km/h."
    ),
    (
        "Past the limit lists seconds of locking, wheelspin and sliding by axle. The two "
        "axles can slide together. Reaching the grip limit alone does not count."
    ): (
        "Au-delà de la limite indique, pour chaque essieu, la durée des blocages, patinages et "
        "glisses en secondes. Les deux essieux peuvent glisser en même temps. Le simple fait "
        "d’atteindre la limite d’adhérence ne compte pas."
    ),
    (
        "Time is the duration of this section. Δ shows time lost (+) or gained (−) against "
        "the reference."
    ): (
        "Temps indique la durée de cette portion. Δ indique le temps perdu (+) ou gagné (−) "
        "par rapport à la référence."
    ),
    (
        "At this distance, a positive value means time lost to the reference lap. A negative "
        "value means time gained."
    ): (
        "À cet endroit, une valeur positive indique un retard sur le tour de référence et une "
        "valeur négative une avance."
    ),
    "Past the limit [s]": "Au-delà de la limite [s]",
    "Δ ref [s]": "Δ réf. [s]",
    "Straights": "Lignes droites",
    "lock {seconds}": "blocage {seconds}",
    "spin {seconds}": "patinage {seconds}",
    "front slide {seconds}": "glisse avant {seconds}",
    "rear slide {seconds}": "glisse arrière {seconds}",
    ("Click a corner or select it and press Enter or Space to see it on the graphs and map."): (
        "Cliquez sur un virage ou sélectionnez-le puis appuyez sur Entrée ou Espace pour le "
        "voir sur les graphiques et la carte."
    ),
    # --- the Observer tab and the page it serves (widgets/observer_tab.py) ---
    "Observer": "Observateur",
    ("Live timing, driver tracking and map in your browser. Read-only by default."): (
        "Chronos en direct, suivi des pilotes et carte dans le navigateur. Lecture seule par "
        "défaut."
    ),
    "Browser access": "Accès par navigateur",
    (
        "The observed driver's position and the number of cars in the standings."
    ): "Position du pilote observé et nombre de voitures classées.",
    (
        "The lap of the observed driver. The leader may be on a different lap."
    ): "Tour du pilote observé. Le leader peut être dans un autre tour.",
    "Last lap and gap to this driver's best lap in this session.": (
        "Dernier tour et écart au meilleur tour de ce pilote dans la session."
    ),
    "Personal best and gap to the fastest lap of the session.": (
        "Record personnel et écart au meilleur tour de la session."
    ),
    "Personal best": "Record personnel",
    "{gap} s to PB": "{gap} s du record perso",
    "{gap} s to fastest": "{gap} s du meilleur tour",
    "Enable observer page": "Activer la page Observateur",
    "Spectator": "Spectateur",
    "Director": "Réalisation",
    "LFS panel": "Panneau LFS",
    "Tyres (F9)": "Pneus (F9)",
    "Damage (F10)": "Dégâts (F10)",
    "Cycle": "Alterner",
    "Off": "Désactivé",
    "Choose the driver and view shown in LFS and the shared video.": (
        "Choisissez le pilote et la vue à afficher dans LFS et la vidéo partagée."
    ),
    "Auto": "Auto",
    "Chase": "Poursuite",
    "Cockpit": "Cockpit",
    "Camera control unavailable": "Commande de la caméra indisponible",
    "Watch": "Voir",
    "TV": "TV",
    "Shots": "Plans",
    "Front": "Avant",
    "Side": "Côté",
    "Low": "Ras du sol",
    "Choose captions": "Choisir l’habillage",
    "Battle": "Lutte",
    "Captions": "Habillage",
    "Show the standings, the driver on camera and its battle over the picture": "Affiche sur l’image le classement, le pilote à l’écran et sa lutte",
    "Trackside": "Bord de piste",
    "Skip this camera": "Écarter cette caméra",
    "For a camera with something in front of it: it is not used again on this track": "Pour une caméra masquée par un obstacle : elle n’est plus utilisée sur ce circuit",
    "Use all again": "Tout rétablir",
    "Use again the cameras skipped on this track": "Réutilise les caméras écartées sur ce circuit",
    "Aerial": "Aérienne",
    "Choose a driver": "Choisir un pilote",
    "Driver ahead": "Pilote devant",
    "Driver behind": "Pilote derrière",
    "On camera": "À l’écran",
    "Waiting for LFS": "En attente de LFS",
    "Click {button} within five minutes and the video connects by itself. In a page that is already open, enter the code in the {view} panel on Session.": (
        "Cliquez sur {button} dans les cinq minutes et la vidéo se connecte toute seule. Si la page est déjà ouverte, saisissez le code dans le panneau {view} de Session."
    ),
    "Hide floating controls": "Masquer les commandes flottantes",
    "Share over the Internet": "Partager sur Internet",
    (
        "Share the link privately. You can authorize two browsers, one at a time. Each has its "
        "own code and a 10-minute window to join."
    ): (
        "Envoyez le lien en privé. Vous pouvez autoriser deux navigateurs, l’un après l’autre. "
        "Chacun a son propre code et 10 minutes pour se connecter."
    ),
    "Add device": "Ajouter un appareil",
    "Device 1": "Appareil 1",
    "Device 2": "Appareil 2",
    "Two devices authorized": "Deux appareils autorisés",
    "Waiting for browser": "En attente du navigateur",
    "Open the same link on the other device and request a new code.": (
        "Ouvrez le même lien sur l’autre appareil et demandez un nouveau code."
    ),
    "Guest code": "Code de l’invité",
    "Authorize": "Autoriser",
    (
        "Your guest clicks Request access and reads you the code. Enter it here and press "
        "Authorize within two minutes."
    ): (
        "Votre invité clique sur Demander l’accès et vous communique son code. Saisissez-le "
        "ici et cliquez sur Autoriser dans les deux minutes."
    ),
    "Private link for your guest": "Lien privé pour votre invité",
    "1  ·  Creating your link…": "1  ·  Création du lien…",
    "2  ·  Link ready to share": "2  ·  Lien prêt à partager",
    "3  ·  Enter the guest’s six digits here": "3  ·  Saisissez les six chiffres de l’invité ici",
    "3  ·  Access requested. Enter the code here": "3  ·  Accès demandé. Saisissez le code ici",
    "Private connection": "Connexion privée",
    "Let my guest choose the LFS driver and camera": (
        "Laisser mon invité choisir le pilote et la caméra LFS"
    ),
    (
        "A guest controls the shared camera. Clear the camera permission on their device to "
        "take back control."
    ): (
        "Un invité contrôle la caméra partagée. Pour reprendre la main, décochez "
        "l’autorisation de contrôle de la caméra pour son appareil."
    ),
    ("Everyone sees the same view. Only one guest can control the camera at a time."): (
        "Tout le monde voit la même image. Un seul invité à la fois peut contrôler la caméra."
    ),
    "Available when LFS allows spectator cameras and capture is off.": (
        "Disponible quand LFS autorise les caméras spectateur et que la capture est arrêtée."
    ),
    ("Waiting for Cloudflare to publish the address. This can take several minutes."): (
        "En attente de publication de l’adresse par Cloudflare. Cela peut prendre plusieurs "
        "minutes."
    ),
    "Connecting to Cloudflare…": "Connexion à Cloudflare…",
    "Waiting for your approval": "En attente de votre autorisation",
    "The address is still unavailable. Try Create private link again.": (
        "Adresse toujours indisponible. Réessayez avec Créer un lien privé."
    ),
    "Invalid or expired code. Check with your guest.": (
        "Code incorrect ou expiré. Vérifiez avec votre invité."
    ),
    "Include live game video": "Inclure la vidéo du jeu en direct",
    (
        "Up to 1080p at 30 fps, depending on the game window and the connection."
    ): "Jusqu’à 1080p à 30 images/s selon la fenêtre du jeu et la connexion.",
    "Video requires the Windows video components.": (
        "La vidéo nécessite les composants vidéo de Windows."
    ),
    "Create private link": "Créer un lien privé",
    "Copy private link": "Copier le lien privé",
    "Choose cloudflared.exe": "Choisir cloudflared.exe",
    (
        "Cloudflare connector (cloudflared.exe cloudflared-windows-amd64.exe)"
    ): "Connecteur Cloudflare (cloudflared.exe cloudflared-windows-amd64.exe)",
    "Get cloudflared": "Télécharger cloudflared",
    "Share timing, the map and driver tracking.": (
        "Partager les chronos, la carte et le suivi des pilotes."
    ),
    "Only you direct the camera until you allow it.": (
        "Vous seul dirigez la caméra tant que vous ne donnez pas votre accord."
    ),
    "The first device you authorize gets this permission as soon as LFS allows it. You can revoke it at any time.": (
        "Le premier appareil que vous autorisez reçoit cette permission dès que LFS le permet. Vous pouvez la retirer à tout moment."
    ),
    "Invite my engineer before driving": "Inviter mon ingénieur avant de prendre la piste",
    (
        "Your engineer sees fuel, tyres and driver inputs while you drive. Restarting a race "
        "keeps the link active. Closing Studio ends it."
    ): (
        "En piste, votre ingénieur peut suivre le niveau de carburant, l’état des pneus "
        "et vos actions sur le volant et les pédales. Le lien reste actif si vous relancez "
        "la course et expire à la fermeture de Studio."
    ),
    "The guest disconnected. Create a new link to share again.": (
        "L’invité s’est déconnecté. Créez un nouveau lien pour partager à nouveau."
    ),
    "Disconnect": "Déconnecter",
    ("Disconnect from Observer? You’ll need the host’s approval to join again."): (
        "Quitter l’Observateur ? Vous devrez obtenir à nouveau l’autorisation de l’hôte pour "
        "revenir."
    ),
    "Waiting for the driver": "En attente du pilote",
    "Connection lost. Retrying…": "Connexion perdue. Nouvelle tentative…",
    "Could not disconnect. Try again.": "Échec de la déconnexion. Réessayez.",
    "You’ve disconnected from Observer.": "Vous vous êtes déconnecté de l’Observateur.",
    (
        "Cloudflare carries the Observer page and data. Direct video shares both public IP "
        "addresses and may be blocked by some networks."
    ): (
        "La page et les données de l’Observateur transitent par Cloudflare. La vidéo directe "
        "révèle les deux adresses IP publiques et certains réseaux peuvent la bloquer."
    ),
    "Disable local network access before inviting a remote guest.": (
        "Désactivez l’accès au réseau local avant d’inviter une personne à distance."
    ),
    "Stop local video sharing first.": "Arrêtez d’abord le partage vidéo local.",
    "Choose the latest official cloudflared executable.": (
        "Choisissez la dernière version de l’exécutable officiel cloudflared."
    ),
    "Creating a temporary link…": "Création d’un lien temporaire…",
    "Send the link privately via Discord or Telegram": (
        "Envoyez le lien en privé sur Discord ou Telegram"
    ),
    "This invitation expired. Create a new link.": (
        "Cette invitation a expiré. Créez un nouveau lien."
    ),
    "Waiting for the authorized browser…": "En attente du navigateur autorisé…",
    "Video with audio": "Vidéo avec son",
    "Video without audio": "Vidéo sans son",
    "Guest connected": "Invité connecté",
    "Link closed. Create a new invitation to share again.": (
        "Lien fermé. Créez une invitation pour partager à nouveau."
    ),
    (
        "Could not create a protected link. Check cloudflared and the connection."
    ): "Impossible de créer un lien protégé. Vérifiez cloudflared et la connexion.",
    "Sharing stopped. The session, mode or connection changed.": (
        "Partage interrompu après un changement de session, de mode ou de connexion."
    ),
    "Waiting for verified driver telemetry.": "En attente de la télémétrie du pilote identifié.",
    ("Select cloudflared on the game PC. Your guest only needs a browser."): (
        "Sélectionnez cloudflared sur le PC du jeu. Un navigateur suffit à votre invité."
    ),
    "The guest can see the game window, including LFS menus and chat.": (
        "L’invité voit la fenêtre du jeu, y compris les menus et le chat de LFS."
    ),
    (
        "Watch Live for Speed live. Connecting video shares your public IP address with the "
        "host. Timing works without video."
    ): (
        "Regardez Live for Speed en direct. La connexion vidéo communique votre adresse IP "
        "publique à l’hôte. Les chronos fonctionnent sans vidéo."
    ),
    "Watch live": "Voir le direct",
    (
        "Could not connect directly to the host. Check both networks or try again. Timing "
        "continues."
    ): (
        "Connexion directe à l’hôte impossible. Vérifiez les deux réseaux ou réessayez. Les "
        "chronos restent actifs."
    ),
    "This device is disconnected. Ask the host to invite you again.": (
        "Cet appareil est déconnecté. Demandez une nouvelle invitation à l’hôte."
    ),
    "Video requires a browser with WebRTC. Timing continues.": (
        "La vidéo nécessite un navigateur compatible WebRTC. Les chronos restent actifs."
    ),
    "The host could not check a public IPv4 address for this browser. Turn off any VPN, proxy or WebRTC blocking, or try another browser or network. Timing continues.": "L’hôte n’a pas pu vérifier d’adresse IPv4 publique pour ce navigateur. Désactivez tout VPN, proxy ou blocage de WebRTC, ou essayez un autre navigateur ou un autre réseau. Les chronos restent actifs.",
    "The host's PC found no public address for the video. The host should check for a VPN or a firewall that blocks UDP. Timing continues.": "Le PC de l’hôte n’a trouvé aucune adresse publique pour la vidéo. L’hôte doit vérifier qu’aucun VPN ni pare-feu ne bloque l’UDP. Les chronos restent actifs.",
    "The host's PC could not capture the Live for Speed window. It must be open and not minimized. Timing continues.": "Le PC de l’hôte n’a pas pu capturer la fenêtre de Live for Speed. Elle doit être ouverte et non réduite. Les chronos restent actifs.",
    "Video did not connect: the host's network uses a different public port for each destination, which direct video rarely gets through. Timing continues.": "La vidéo ne s’est pas connectée : le réseau de l’hôte utilise un port public différent pour chaque destination, ce que la vidéo directe franchit rarement. Les chronos restent actifs.",
    "The video connection was lost. Try again. Timing continues.": "La connexion vidéo a été perdue. Réessayez. Les chronos restent actifs.",
    "The host is not sharing audio.": "L’hôte ne partage pas le son.",
    "Follow on map": "Suivre sur la carte",
    "Launch LFS for spectating": "Lancer LFS en spectateur",
    "Choose LFS.exe": "Choisir LFS.exe",
    "Live sessions and replays. Starts LFS with Studio’s InSim port.": (
        "Sessions en direct et replays. Lance LFS avec le port InSim de Studio."
    ),
    "Show pedals in LFS": "Afficher les pédales dans LFS",
    "Hide chase mirror": "Masquer le rétro en poursuite",
    (
        "Studio applies only the selected options available in cfg.txt and restores them when "
        "LFS closes."
    ): (
        "Studio applique uniquement les options cochées qui figurent dans cfg.txt, puis rétablit "
        "leurs valeurs d’origine à la fermeture de LFS."
    ),
    "Cockpit and Chase show the pedals. TV and Aerial hide them.": (
        "Les pédales s’affichent dans les vues Cockpit et Poursuite. Elles sont masquées dans les "
        "vues TV et Aérienne."
    ),
    "Cockpit mirrors stay unchanged.": "Les rétroviseurs du cockpit restent inchangés.",
    ("Restore the pending setting before choosing another LFS installation."): (
        "Rétablissez le réglage en attente avant de choisir une autre installation de LFS."
    ),
    "Set the InSim host to this PC first.": "Définissez d’abord ce PC comme hôte InSim.",
    "Choose the local LFS.exe file.": "Choisissez le fichier LFS.exe de ce PC.",
    "Studio could not save the LFS path.": "Studio n’a pas pu enregistrer le chemin de LFS.",
    "Stop capture before launching LFS.": "Arrêtez la capture avant de lancer LFS.",
    "Studio could not start the LFS helper.": "Studio n’a pas pu lancer l’utilitaire LFS.",
    "Checking for a pending LFS setting restore…": "Recherche d’un réglage LFS à rétablir…",
    "Select a live session or a replay in LFS.": (
        "Sélectionnez une session en direct ou un replay dans LFS."
    ),
    "The original LFS setting has been restored.": "Le réglage LFS d’origine a été rétabli.",
    "Another Studio helper is already watching LFS.": (
        "Un autre utilitaire de Studio surveille déjà LFS."
    ),
    "LFS is already open. Close it before using this button.": (
        "LFS est déjà ouvert. Fermez-le avant d’utiliser ce bouton."
    ),
    "Studio could not verify that LFS is closed.": "Studio n’a pas pu vérifier que LFS est fermé.",
    "Check the selected LFS.exe and the InSim port.": (
        "Vérifiez le fichier LFS.exe sélectionné et le port InSim."
    ),
    "LFS could not start. Check the selected LFS.exe.": (
        "Échec du lancement de LFS. Vérifiez le fichier LFS.exe sélectionné."
    ),
    "OutGauge was changed separately. Studio kept the new value.": (
        "Le réglage OutGauge a été modifié séparément. Studio a conservé la nouvelle valeur."
    ),
    ("Could not restore the LFS setting. Check cfg.txt with LFS closed and retry."): (
        "Impossible de rétablir le réglage LFS. Fermez LFS, vérifiez cfg.txt et réessayez."
    ),
    "Check the pending setting in cfg.txt before restarting LFS.": (
        "Vérifiez le réglage en attente dans cfg.txt avant de relancer LFS."
    ),
    "Driver inputs": "Commandes du pilote",
    (
        "Spectator timing only needs InSim. On Windows, Observer → Launch LFS for spectating "
        "enables it automatically."
    ): (
        "Les chronos en mode Spectateur nécessitent uniquement InSim. Sous Windows, "
        "Observateur → Lancer LFS en spectateur l’active automatiquement."
    ),
    "Fastest lap": "Meilleur tour",
    "Pole": "Pole",
    "Ahead of personal best at the last split": (
        "En avance sur le record personnel au dernier intermédiaire"
    ),
    "Behind personal best at the last split": (
        "En retard sur le record personnel au dernier intermédiaire"
    ),
    "Brake": "Frein",
    "Angle of the front wheels in degrees, with an arrow to the side they turn to. The drawing turns four times as far, so that you see small corrections.": "Angle des roues avant en degrés, avec une flèche du côté où elles tournent. Le dessin tourne quatre fois plus pour que vous voyiez les petites corrections.",
    "Monitor": "Moniteur",
    "Driver view": "Vue du pilote",
    (
        "Select cockpit view in LFS and choose the game window. Watch live at up to 1080p and "
        "30 fps. Stop video at any time without interrupting telemetry."
    ): (
        "Sélectionnez la vue Cockpit dans LFS et choisissez la fenêtre du jeu. Suivez le "
        "direct jusqu’à 1080p à 30 images/s. Vous pouvez couper la vidéo à tout moment sans "
        "interrompre la télémétrie."
    ),
    (
        "For local video, click Studio → Observer → Share LFS video on the PC running LFS. Enter the six-digit code shown in Studio here."
    ): (
        "Pour la vidéo en réseau local, cliquez sur Studio → Observateur → Partager la vidéo de "
        "LFS sur le PC du jeu. Saisissez ici le code à six chiffres affiché dans Studio."
    ),
    "Video help": "Aide vidéo",
    "Video code": "Code vidéo",
    "One device per code. You have five minutes to connect.": (
        "Un appareil par code. Vous avez cinq minutes pour vous connecter."
    ),
    ("Check the code in Studio. If it has expired, share again for a new one."): (
        "Vérifiez le code dans Studio. S’il a expiré, relancez le partage pour en obtenir un "
        "nouveau."
    ),
    ("Already paired. Stop video in Studio and share again to switch devices."): (
        "Appareil déjà associé. Pour changer d’appareil, arrêtez la vidéo dans Studio et "
        "relancez le partage."
    ),
    "Too many attempts. Wait 30 seconds and check the code in Studio.": (
        "Trop de tentatives. Attendez 30 secondes et vérifiez le code dans Studio."
    ),
    "Ask your engineer": "Interrogez votre ingénieur",
    "Ask your engineer…": "Interroger votre ingénieur…",
    "Connect your own assistant and ask it about your laps and your races.": "Connectez votre propre assistant et interrogez-le sur vos tours et vos courses.",
    "Engineer's button": "Bouton de l’ingénieur",
    "Close (Esc)": "Fermer (Échap)",
    "{name} is asking to read your laps.": "{name} demande à lire vos tours.",
    "Allow": "Autoriser",
    "Not now": "Pas maintenant",
    "Or install the plugin": "Ou installez le plugin",
    "Looking for the assistants on this PC…": "Recherche des assistants de ce PC…",
    "Your own assistant answers, with your laps in front of it. Which one do you use?": "C’est votre propre assistant qui répond, vos tours sous les yeux. Lequel utilisez-vous ?",
    "Your own assistant answers, with your laps in front of it. None of these is on this PC yet: {names}. The web page of an assistant cannot read your laps.": "C’est votre propre assistant qui répond, vos tours sous les yeux. Aucun de ceux-ci n’est encore sur ce PC : {names}. La page web d’un assistant ne peut pas lire vos tours.",
    "Its app for Windows, or Codex": "Son application pour Windows, ou Codex",
    "Its app for Windows": "Son application pour Windows",
    "In VS Code or in a terminal": "Dans VS Code ou dans un terminal",
    "Google's, with Gemini": "Celui de Google, avec Gemini",
    "In VS Code, its app or a terminal": "Dans VS Code, son application ou un terminal",
    "Cursor, with its new name": "Cursor, sous son nouveau nom",
    "With models that run on this PC": "Avec des modèles qui tournent sur ce PC",
    "Another assistant": "Un autre assistant",
    "See how": "Voir comment",
    "In use": "Utilisé",
    "It will be able to read your laps and the live session and to open them in Studio, never to change them. What it reads goes to its provider, like what you write to it.": "Il pourra lire vos tours et la session en direct et les ouvrir dans Studio, jamais les modifier. Ce qu’il lit est envoyé à son fournisseur, comme ce que vous lui écrivez.",
    "The settings of {name} are not as expected. Nothing was changed in them.": "Les paramètres de {name} ne sont pas ceux attendus. Rien n’y a été modifié.",
    "The settings of {name} could not be saved.": "Impossible d’enregistrer les paramètres de {name}.",
    "{name} could not do it: {detail}": "{name} n’a pas pu le faire : {detail}",
    "If your assistant takes MCP servers, add this one in its settings. Then close it and open it again.": "Si votre assistant accepte les serveurs MCP, ajoutez celui-ci dans ses paramètres. Ensuite, fermez-le et rouvrez-le.",
    "Settings for your assistant": "Paramètres pour votre assistant",
    "Copy": "Copier",
    "Done": "Terminé",
    "One step left: quit {name} completely, also with a right click on its icon next to the clock if it has one, and open it again.": "Dernière étape : quittez complètement {name}, y compris par un clic droit sur son icône près de l’horloge s’il en a une, puis rouvrez-le.",
    "One step left: open a chat in {name}, press the hammer and switch on {entry}.": "Dernière étape : ouvrez une discussion dans {name}, cliquez sur le marteau et activez {entry}.",
    "One step left: close your assistant and open it again.": "Dernière étape : fermez votre assistant et rouvrez-le.",
    "{name} no longer has the connection in its settings.": "{name} n’a plus la connexion dans ses paramètres.",
    "Connect again": "Reconnecter",
    "It can read all you have recorded, open or not.": "Il peut lire tout ce que vous avez enregistré, ouvert ou non.",
    "It can read this session as it goes, and all you have recorded.": "Il peut lire cette session en direct et tout ce que vous avez enregistré.",
    "On screen: {lap}": "À l’écran : {lap}",
    "Lap {n}": "Tour {n}",
    "Write your question…": "Écrivez votre question…",
    "Your question": "Votre question",
    "Ask": "Demander",
    "{name} opens with the question typed, and you send it.": "{name} s’ouvre avec la question déjà écrite, et c’est vous qui l’envoyez.",
    "The question is copied for you to paste it in {name}.": "La question est copiée pour que vous la colliez dans {name}.",
    "The question is copied for you to paste it in your assistant.": "La question est copiée pour que vous la colliez dans votre assistant.",
    "{name} is opening with your question. Send it there.": "{name} s’ouvre avec votre question. À vous de l’envoyer.",
    "Your question is copied. Paste it in {name}.": "Votre question est copiée. Collez-la dans {name}.",
    "Your question is copied. Paste it in your assistant.": "Votre question est copiée. Collez-la dans votre assistant.",
    "Last question: {time}.": "Dernière question : {time}.",
    "Change assistant": "Changer d’assistant",
    "Where do I lose time?": "Où est-ce que je perds du temps ?",
    "I have a lap open in LFS Race Engineer. Where do I lose time in it, and what should I do differently?": "J’ai un tour ouvert dans LFS Race Engineer. Où est-ce que j’y perds du temps, et que devrais-je faire autrement ?",
    "Compare it with my best": "Compare-le à mon meilleur",
    "Compare the lap I have open in LFS Race Engineer with my best one with the same car and track. What changes between them?": "Compare le tour que j’ai ouvert dans LFS Race Engineer à mon meilleur tour avec la même voiture sur le même circuit. Qu’est-ce qui change entre les deux ?",
    "How is the stint going?": "Comment se passe le relais ?",
    "Look in LFS Race Engineer at the stint of the lap I have open. How do the pace, the tyres and the fuel hold up?": "Regarde dans LFS Race Engineer le relais du tour que j’ai ouvert. Comment tiennent le rythme, les pneus et le carburant ?",
    "Where can I improve most?": "Où puis-je progresser le plus ?",
    "Go over everything I have recorded in LFS Race Engineer. Where can I improve most as a driver?": "Passe en revue tout ce que j’ai enregistré dans LFS Race Engineer. Où puis-je progresser le plus en tant que pilote ?",
    "Which corners cost me time?": "Quels virages me coûtent du temps ?",
    "Look in LFS Race Engineer at the laps of my last stint. In which corners do I keep losing time, and why?": "Regarde dans LFS Race Engineer les tours de mon dernier relais. Dans quels virages est-ce que je perds du temps à chaque fois, et pourquoi ?",
    "What should I practise?": "Que devrais-je travailler ?",
    "From what I have recorded in LFS Race Engineer, what should I practise today?": "D’après ce que j’ai enregistré dans LFS Race Engineer, que devrais-je travailler aujourd’hui ?",
    "How am I doing?": "Où en suis-je ?",
    "Look in LFS Race Engineer at the session I am driving. How am I doing, and what are the drivers around me doing?": "Regarde dans LFS Race Engineer la session que je suis en train de disputer. Où en suis-je, et que font les pilotes autour de moi ?",
    "When should I stop?": "Quand dois-je m’arrêter ?",
    "With the live data of LFS Race Engineer, when should I make my pit stop, and what should I change in it?": "Avec les données en direct de LFS Race Engineer, quand dois-je m’arrêter au stand, et que faut-il changer pendant l’arrêt ?",
    "How fast are the others?": "Quel est le rythme des autres ?",
    "Look in LFS Race Engineer at the pace of the cars ahead of me and behind me in this session. How does it compare with mine?": "Regarde dans LFS Race Engineer le rythme des voitures qui me précèdent et qui me suivent dans cette session. Comment se compare-t-il au mien ?",
    "Connect": "Connexion",
    "Connected": "Connecté",
    "Connecting…": "Connexion…",
    "Share video": "Partager la vidéo",
    "Share video and audio": "Partager la vidéo et le son",
    "Stop sharing": "Arrêter le partage",
    ("Enter this code on one trusted device to watch live with any audio you included."): (
        "Saisissez ce code sur un seul appareil de confiance pour suivre le direct avec le "
        "son si vous l’avez activé."
    ),
    ("Video link unavailable. Check the local network and use a new code."): (
        "Lien vidéo indisponible. Vérifiez le réseau local et utilisez un nouveau code."
    ),
    (
        "Choose the Live for Speed window. Video stays on this PC until you share it. Live "
        "sessions keep up to three minutes in memory."
    ): (
        "Choisissez la fenêtre de Live for Speed. La vidéo reste sur ce PC tant que vous ne "
        "la partagez pas. En direct, jusqu’à trois minutes sont conservées en mémoire."
    ),
    "Show LFS window": "Afficher la fenêtre LFS",
    "Stop video": "Arrêter la vidéo",
    "Share LFS video": "Partager la vidéo de LFS",
    "Stop sharing in the browser before starting another video.": (
        "Arrêtez le partage dans le navigateur avant de lancer une autre vidéo."
    ),
    "Video code  {code}": "Code vidéo  {code}",
    (
        "Open the address above on one device. In the {view} panel on Session, enter the "
        "code and press Connect within five minutes."
    ): (
        "Ouvrez l’adresse ci-dessus sur un seul appareil. Dans Session, panneau "
        "{view}, saisissez le code et appuyez sur Connexion dans les cinq minutes."
    ),
    "One device paired. To switch devices, stop video and share again.": (
        "Un appareil associé. Pour changer d’appareil, arrêtez la vidéo et relancez le partage."
    ),
    "If switching windows silences the game, enable “Sound when window is inactive” in the LFS sound options.": "Si le jeu devient silencieux quand vous changez de fenêtre, activez « Sound when window is inactive » dans les options audio de LFS.",
    (
        "Choose whether to include audio, then share LFS video to get a one-use code. Timing "
        "works without a code."
    ): (
        "Choisissez d’inclure ou non le son, puis partagez la vidéo de LFS pour obtenir un "
        "code à usage unique. Les chronos fonctionnent sans code."
    ),
    "Back 10 seconds": "Reculer de 10 secondes",
    "Forward 10 seconds": "Avancer de 10 secondes",
    "Resume playback": "Reprendre la lecture",
    "Pause playback": "Suspendre la lecture",
    "Slow motion": "Ralenti",
    "Playback position": "Position de lecture",
    "Delayed": "Différé",
    (
        "Playing earlier footage. Return to live to control the LFS camera."
    ): "Lecture en différé. Revenez au direct pour contrôler la caméra LFS.",
    "Live": "Direct",
    "Return to live": "Retour au direct",
    "Replay the lead-up to this event for {driver}": (
        "Revoir les instants précédant cet événement pour {driver}"
    ),
    "Focus in LFS": "Cadrer dans LFS",
    "Permission needed": "Autorisation requise",
    "To direct from this PC, choose Spectator in Studio with capture stopped and click {button}.": (
        "Pour piloter la réalisation depuis ce PC, arrêtez la capture, choisissez Spectateur dans Studio et cliquez sur {button}."
    ),
    "To direct from this device, tick {permission} in Studio, click {copy} and open that link here.": (
        "Pour piloter la réalisation depuis cet appareil, cochez {permission} dans Studio, cliquez sur {copy} et ouvrez ce lien ici."
    ),
    "The host can let this device choose the driver and the camera from Studio.": (
        "Depuis Studio, l’hôte peut autoriser cet appareil à choisir le pilote et la caméra."
    ),
    (
        "Window sharing is unavailable. Try Chrome or Edge on the PC running LFS."
    ): "Partage de fenêtre indisponible. Essayez Chrome ou Edge sur le PC de jeu.",
    "No window was shared.": "Aucune fenêtre partagée.",
    "Choose the LFS window instead of a screen or browser tab.": (
        "Choisissez la fenêtre LFS plutôt qu’un écran ou un onglet du navigateur."
    ),
    "Video unavailable. Keep LFS open in windowed mode and try again.": (
        "Vidéo indisponible. Gardez LFS ouvert en mode fenêtré et réessayez."
    ),
    "Window sharing ended.": "Partage de fenêtre terminé.",
    ("Live video only. This browser could not buffer the last three minutes."): (
        "Vidéo en direct uniquement. Ce navigateur n’a pas pu garder les trois dernières "
        "minutes en mémoire."
    ),
    "That moment has left the buffer. Back to live.": (
        "Cet instant n’est plus en mémoire. Retour au direct."
    ),
    "LFS did not confirm the change": "LFS n’a pas confirmé le changement",
    "No active alerts": "Aucune alerte en cours",
    "Close camera panel": "Fermer le panneau de la caméra",
    "First timed lap": "Premier tour chronométré",
    "Covering the field": "Tour d’horizon du plateau",
    "Battle for P{pos}": "Lutte pour P{pos}",
    "Pit lane": "Voie des stands",
    "Allow camera control": "Autoriser le contrôle de la caméra",
    "Allow next pit stop instructions (F12)": (
        "Autoriser les consignes pour le prochain arrêt (F12)"
    ),
    "Let this engineer manage my pit stops (F12)": "Confier mes arrêts à cet ingénieur (F12)",
    ("In a relay race, permission pauses in pit lane and during other drivers' turns."): (
        "En course par relais, l’autorisation est suspendue dans la voie des stands et lorsqu’un "
        "autre pilote prend le volant."
    ),
    ("Driver swap. Your engineer sees public timing only until you return."): (
        "Changement de pilote. Jusqu’à votre retour, votre ingénieur ne voit que les chronos "
        "publics."
    ),
    "Driver change": "Changement de pilote",
    "Driver swap · Public timing": "Relais · Chronos publics",
    "Tick this before you open the page to manage your next stop on this PC. Share the link only with your engineer. Anyone with the link can send instructions to LFS for your next stop.": (
        "Cochez la case avant d’ouvrir la page pour gérer votre prochain arrêt sur ce PC. Réservez le lien à votre ingénieur. Toute personne disposant du lien peut envoyer à LFS des consignes pour votre prochain arrêt."
    ),
    "One device at a time. Changes go directly to LFS.": (
        "Un appareil à la fois. Les modifications sont transmises directement à LFS."
    ),
    "Copy pit control link": "Copier le lien des commandes des stands",
    ("Check the full tank capacity before converting percentages to litres."): (
        "Vérifiez la capacité du réservoir avant de convertir les pourcentages en litres."
    ),
    "Full tank for {car}: {litres} L": "Réservoir ({car}) : {litres} L",
    "Copy control link": "Copier le lien de contrôle",
    "Ticked when you open the page on this PC. To direct from another device, share the control link only with someone you trust. Untick to revoke both.": (
        "Cochée à l’ouverture de la page sur ce PC. Pour piloter la réalisation depuis un autre appareil, partagez le lien de contrôle uniquement avec une personne de confiance. Décochez la case pour révoquer les deux accès."
    ),
    "To control the camera, enable the Observer page with capture stopped.": (
        "Pour contrôler la caméra, arrêtez la capture et activez la page Observateur."
    ),
    "Ticked when you open the page on this PC. Guests need separate permission.": (
        "Cochée à l’ouverture de la page sur ce PC. Les invités ont besoin d’une autorisation distincte."
    ),
    "Cars": "Voitures",
    "Object": "Objet",
    "Yellow flag": "Drapeau jaune",
    "Blue flag": "Drapeau bleu",
    "Spectate in LFS with InSim enabled and capture stopped.": (
        "Passez en spectateur dans LFS avec InSim activé et la capture arrêtée."
    ),
    (
        "Open the interactive camera panel over LFS. Join as a spectator with InSim enabled. "
        "No capture or browser is needed."
    ): (
        "Ouvrez le panneau interactif de la caméra par-dessus LFS. Rejoignez la session en "
        "spectateur avec InSim activé. Aucune capture ni aucun navigateur requis."
    ),
    "Viewing mode": "Mode d’observation",
    "LFS launch options": "Options de lancement de LFS",
    "Video and audio": "Vidéo et audio",
    "Local permissions": "Autorisations locales",
    (
        "Enable the Observer page to open it on this PC, share it on your network or "
        "create a private Internet link."
    ): (
        "Activez la page de l’Observateur pour l’ouvrir sur ce PC, la partager sur "
        "votre réseau ou créer un lien privé sur Internet."
    ),
    "Available when Studio detects you driving in LFS.": (
        "Disponible dès que Studio détecte que vous pilotez dans LFS."
    ),
    "Start capture to enable Race engineer.": (
        "Lancez une capture pour activer le mode Ingénieur de course."
    ),
    "Race engineer": "Ingénieur de course",
    (
        "Public timing and tracking for up to four drivers. Works while driving or spectating "
        "in LFS, without starting a capture."
    ): (
        "Chronos publics et suivi de quatre pilotes au maximum. Fonctionne au volant ou en "
        "spectateur dans LFS, sans lancer de capture."
    ),
    (
        "Share your telemetry and optional cockpit video. You can invite your engineer "
        "before you drive."
    ): (
        "Partagez votre télémétrie et, si vous le souhaitez, la vidéo du cockpit. Vous "
        "pouvez inviter votre ingénieur avant de prendre la piste."
    ),
    "Join a session in LFS and enable InSim. No capture is required.": (
        "Rejoignez une session dans LFS et activez InSim. Aucune capture requise."
    ),
    "InSim connected": "InSim connecté",
    "Waiting for drivers on track.": "En attente de pilotes en piste.",
    "Allow access from my local network": "Autoriser l’accès depuis mon réseau local",
    (
        "If enabled, anyone on your network can view the page without a password. Windows may "
        "ask for permission."
    ): (
        "Si vous activez cette option, toute personne sur votre réseau peut voir la page sans mot "
        "de passe. Windows peut demander votre autorisation."
    ),
    "Open in browser": "Ouvrir dans le navigateur",
    "Page address": "Adresse de la page",
    "Local network": "Réseau local",
    "Copied": "Copié",
    "Copy address": "Copier l’adresse",
    "Copy addresses": "Copier les adresses",
    ("No local network address found. The address above works on this computer."): (
        "Aucune adresse locale trouvée. L’adresse ci-dessus fonctionne sur cet ordinateur."
    ),
    "Inactive": "Inactif",
    "Enable the page to follow the session in a browser.": (
        "Activez la page pour suivre la session dans un navigateur."
    ),
    (
        "Enable InSim in LFS for public timing. To share your telemetry, also start capture. Overlay-only mode works too."
    ): (
        "Activez InSim dans LFS pour voir les temps publics. Pour partager votre télémétrie, lancez aussi la capture. Le mode overlay seul convient."
    ),
    "Data paused": "Données en pause",
    "The browser is showing the last update. Waiting for fresh data.": (
        "Le navigateur affiche la dernière mise à jour en attendant de nouvelles données."
    ),
    "Available": "Disponible",
    "Not served": "Hors ligne",
    "Not available: {error}": "Indisponible : {error}",
    "It opens on this computer only.": "La page s’ouvre uniquement sur cet ordinateur.",
    "On this computer, use {local}": "Sur cet ordinateur, utilisez {local}",
    "Live timing · LFS Race Engineer": "Chronos en direct · LFS Race Engineer",
    "Classification": "Classement",
    "Click to locate · Right-click to mark": "Clic pour localiser · Clic droit pour marquer",
    "Tap to locate · Hold to mark": "Toucher pour localiser · Appui long pour marquer",
    "Mark as {side}": "Marquer comme {side}",
    "Clear {side}": "Effacer {side}",
    "Improving laps": "Tours en amélioration",
    ("Cumulative time at the latest split compared with the same point on the reference lap."): (
        "Temps cumulé au dernier intermédiaire comparé au même point du tour de référence."
    ),
    "vs pole": "vs pole",
    "vs PB": "vs record perso",
    "Highlights only": "Temps forts uniquement",
    "No highlights in recent events": "Aucun temps fort récent",
    "No events recorded yet": "Aucun événement enregistré",
    "Actions unavailable": "Actions indisponibles",
    "sets the fastest race lap in {time}": "signe le meilleur tour en course en {time}",
    "takes provisional pole with {time}": "prend la pole provisoire en {time}",
    "sets the fastest practice time with {time}": "signe le meilleur temps des essais en {time}",
    "improves their personal best to {time}": "améliore son record personnel en {time}",
    "completes a lap in {time}": "boucle un tour en {time}",
    "completes S{sector} in {time} s": "boucle le secteur {sector} en {time} s",
    "takes the race lead": "prend la tête de la course",
    "enters the pit lane": "entre dans la voie des stands",
    "leaves the pit lane": "quitte la voie des stands",
    "records pit stop {number}": "effectue son arrêt n° {number}",
    "receives a penalty ({penalty})": "reçoit une pénalité ({penalty})",
    "no longer has a listed penalty ({penalty})": "n’a plus de pénalité affichée ({penalty})",
    "makes contact with another car": "touche une autre voiture",
    "hits an object": "heurte un objet",
    "makes contact with the wall": "touche le mur",
    "relative speed {speed} km/h": "vitesse relative de {speed} km/h",
    "starts repairs in the pits": "commence les réparations aux stands",
    "finishes a pit stop with repairs": "termine un arrêt avec réparations",
    "retires from the session": "abandonne la session",
    "goes off course": "sort de la piste",
    "receives a blue flag": "reçoit un drapeau bleu",
    "is no longer shown a blue flag": "n’a plus de drapeau bleu",
    "is marked by a yellow flag": "est signalé par un drapeau jaune",
    "is no longer marked by a yellow flag": "n’est plus signalé par un drapeau jaune",
    "takes the chequered flag": "passe sous le drapeau à damier",
    "takes the chequered flag in P{pos}": "passe sous le drapeau à damier en P{pos}",
    "Grid P{pos}": "Grille P{pos}",
    "Driver tracking": "Suivi",
    "Mark drivers on the map or in {view} to follow them here.": (
        "Marquez des pilotes sur la carte ou dans {view} pour les suivre ici."
    ),
    "Map": "Carte",
    "Drive-through penalty": "Pénalité de passage par la voie des stands",
    "Stop-go penalty": "Pénalité de stop-and-go",
    "Time penalty {time}": "Pénalité de temps {time}",
    "Followed on map": "Suivi sur la carte",
    "Car contact": "Contact entre voitures",
    "Object hit": "Choc avec un objet",
    "Wall contact": "Contact avec le mur",
    "Light": "Léger",
    "Moderate": "Modéré",
    "Strong": "Violent",
    "Closing speed {speed} km/h": "Vitesse de rapprochement {speed} km/h",
    "Off course": "Hors piste",
    "Retired": "Abandon",
    "front": "avant",
    "rear": "arrière",
    "front left": "avant gauche",
    "front right": "avant droit",
    "rear left": "arrière gauche",
    "rear right": "arrière droit",
    "minor bodywork": "dégâts légers de carrosserie",
    "major bodywork": "dégâts importants de carrosserie",
    "Engine damage": "Dégâts moteur",
    "Severe engine damage": "Dégâts moteur importants",
    "Oil pressure warning": "Alerte de pression d’huile",
    "Battery warning": "Alerte batterie",
    "Low fuel": "Réserve de carburant",
    "Full map": "Carte complète",
    "Observed driver": "Pilote observé",
    "Gap": "Écart",
    "Interval": "Intervalle",
    "Diff.": "Diff.",
    "Pits": "Stands",
    "laps": "tours",
    "Qualifying": "Qualifications",
    "Practice": "Essais",
    "Lap {lap} of {total}": "Tour {lap} sur {total}",
    "Fastest lap {time} · {who}": "Meilleur tour {time} · {who}",
    "Pole {time} · {who}": "Pole {time} · {who}",
    "Session best {time} · {who}": "Meilleur temps {time} · {who}",
    "live": "direct",
    "Replay": "Replay",
    "Paused": "Pause",
    "Waiting for the session…": "En attente de la session…",
    "Waiting for track or car positions…": "En attente du circuit ou des positions des voitures…",
    "No signal from the application": "Aucun signal de l’application",
    "TRACK CLEAR": "PISTE LIBRE",
    "YELLOW FLAG": "DRAPEAU JAUNE",
    "CHEQUERED FLAG": "DRAPEAU À DAMIER",
    "Ahead": "Devant",
    "Behind": "Derrière",
    "Leader": "Leader",
    "To leader {gap}": "Écart au leader {gap}",
    "Session best": "Meilleur temps",
    "To session best {gap}": "Écart au meilleur temps {gap}",
    "Finish ≈ {margin} laps": "Arrivée (tours) ≈ {margin}",
    "Performance": "Performance",
    "3-lap avg.": "Moy. 3 t.",
    "Front {change}": "Avant {change}",
    "Rear {change}": "Arrière {change}",
    "Left {change}": "Gauche {change}",
    "Right {change}": "Droite {change}",
    "Strategy": "Stratégie",
    "Avg. / lap": "Moy. / tour",
    "Range": "Autonomie",
    "Against the driver's best lap, at this point of the track": "Par rapport au meilleur tour du pilote, à cet endroit du circuit",
    "{change}/lap": "{change}/t",
    "Previous best": "Record précédent",
    "Sectors (s)": "Secteurs (s)",
    "S{n}": "S{n}",
    "Current lap in bright text, previous lap dimmed": (
        "Tour en cours en clair, tour précédent estompé"
    ),
    "This lap": "Ce tour",
    "against the best": "vs meilleur",
    "IN THE PITS": "AUX STANDS",
    "FINISHED": "ARRIVÉE",
    "First place": "Première place",
    "Second place": "Deuxième place",
    "Third place": "Troisième place",
    "Other cars": "Autres voitures",
    "Lapped by leader": "Doublé par le leader",
    # --- the lap fixed as reference (widgets/captures_dock.py) ---
    "Use as the reference lap": "Définir comme tour de référence",
    "Stop using it as the reference lap": "Retirer comme tour de référence",
    "Only a whole lap of a known car and track can be one.": (
        "La référence doit être un tour complet avec une voiture et un circuit connus."
    ),
    "Reference lap for this car and track.": "Tour de référence pour cette voiture et ce circuit.",
    "Lap:": "Tour :",
    "The lap the figures describe.": "Tour auquel se rapportent les chiffres.",
    "Select a lap in the Captures panel.": "Choisissez un tour dans le panneau Captures.",
    "ref {value}": "réf. {value}",
    "neutral": "neutre",
    "understeer": "sous-virage",
    "oversteer": "survirage",
    "Handling balance": "Équilibre de la voiture",
    "At the limit": "À la limite",
    (
        "Studio uses the LFS lap time when valid. Otherwise it measures the lap from the recording."
    ): (
        "Studio utilise le temps au tour de LFS s’il est valide. Sinon, il le mesure à partir "
        "de l’enregistrement."
    ),
    (
        "Highest speed over the ground during the lap. Studio uses the speedometer if ground "
        "speed is unavailable."
    ): (
        "Vitesse au sol maximale du tour. À défaut de vitesse au sol, Studio utilise le "
        "compteur de vitesse."
    ),
    "Percentage of lap time with the throttle at 98 % or more.": (
        "Pourcentage du temps au tour avec l’accélérateur à 98 % ou plus."
    ),
    "Percentage of lap time with the brake pedal pressed beyond 2 %.": (
        "Pourcentage du temps au tour où la pédale de frein est enfoncée à plus de 2 %."
    ),
    (
        "Percentage of lap time when at least 95 % of the contact patch of any tyre is sliding (SlipFraction ≥ 0.95). Lock-up, wheelspin and lateral slide alerts require additional conditions."
    ): (
        "Part du temps au tour où au moins 95 % de la surface de contact d’un pneu glisse (SlipFraction ≥ 0,95). Les alertes de blocage, de patinage et de glisse latérale exigent d’autres conditions."
    ),
    (
        "Estimated front slip angle minus rear slip angle, using the median from 0.5 g of lateral acceleration in either direction. Studio labels +0.5° and above as understeer, −0.5° and below as oversteer, and the range between them as neutral."
    ): (
        "Médiane de l’écart estimé entre les angles de dérive avant et arrière (avant moins arrière) dès 0,5 g latéral dans les deux sens. Studio indique un sous-virage à partir de +0,5°, un survirage à −0,5° ou moins et un équilibre neutre entre les deux."
    ),
    (
        "Seconds with at least one wheel turning too slowly for the car’s speed, from 25 "
        "km/h. Even a partial lock-up counts."
    ): (
        "Durée en secondes pendant laquelle au moins une roue tourne trop lentement par "
        "rapport à la vitesse de la voiture, à partir de 25 km/h. Un blocage même partiel compte."
    ),
    (
        "Seconds with at least one wheel spinning too fast for the car’s speed. If several "
        "wheels spin together, the time counts once."
    ): (
        "Durée en secondes pendant laquelle au moins une roue tourne trop vite par rapport à "
        "la vitesse de la voiture. Les patinages simultanés ne comptent qu’une fois."
    ),
    (
        "Seconds with at least one tyre sliding sideways past its grip limit while the car is "
        "travelling at 10.8 km/h or more."
    ): (
        "Durée en secondes pendant laquelle au moins un pneu glisse latéralement au-delà de "
        "sa limite d’adhérence à une vitesse de 10,8 km/h ou plus."
    ),
    (
        "The air temperature inside each tyre is averaged over the last two seconds of the "
        "lap. This shows the hottest tyre and its average."
    ): (
        "Studio calcule la température moyenne de l’air dans chaque pneu sur les deux dernières "
        "secondes du tour. L’indicateur affiche la moyenne la plus élevée et le pneu concerné."
    ),
    (
        "Seconds with at least one front tyre sliding sideways past its grip limit. If both "
        "slide together, the time counts once."
    ): (
        "Durée en secondes de glissement latéral d’au moins un pneu avant au-delà de sa "
        "limite d’adhérence. Les glissements simultanés ne comptent qu’une fois."
    ),
    (
        "Seconds with at least one rear tyre sliding sideways past its grip limit. If both "
        "slide together, the time counts once."
    ): (
        "Durée en secondes de glissement latéral d’au moins un pneu arrière au-delà de sa "
        "limite d’adhérence. Les glissements simultanés ne comptent qu’une fois."
    ),
    (
        "Lateral acceleration in either direction, in g. The 99th percentile reduces the "
        "effect of isolated spikes."
    ): ("Accélération latérale dans les deux sens, en g. Le 99e centile atténue les pics isolés."),
    ("Percentage of lap time with at least 0.5 g of lateral acceleration in either direction."): (
        "Pourcentage du temps au tour où l’accélération latérale atteint au moins 0,5 g dans "
        "un sens ou dans l’autre."
    ),
    (
        "Longitudinal deceleration in g. The 99th percentile reduces the effect of isolated spikes."
    ): "Décélération longitudinale en g. Le 99e centile atténue les pics isolés.",
    (
        "Each time the brake pedal goes above 2 %. Braking already in progress at the start "
        "of the lap counts once."
    ): (
        "Chaque franchissement de 2 % à l’enfoncement de la pédale de frein. Un freinage déjà "
        "en cours au début du tour compte une fois."
    ),
    (
        "Seconds with at least one front wheel locking up at 25 km/h or more. If both lock "
        "together, the time counts once."
    ): (
        "Durée en secondes de blocage d’au moins une roue avant à 25 km/h ou plus. Les "
        "blocages simultanés ne comptent qu’une fois."
    ),
    (
        "Seconds with at least one rear wheel locking up at 25 km/h or more. If both lock "
        "together, the time counts once."
    ): (
        "Durée en secondes de blocage d’au moins une roue arrière à 25 km/h ou plus. Les "
        "blocages simultanés ne comptent qu’une fois."
    ),
    (
        "Median percentage of the total braking force delivered by the front tyres when the "
        "brake pedal is pressed beyond 30 %."
    ): (
        "Part médiane de la force totale de freinage fournie par les pneus avant lorsque la "
        "pédale de frein est enfoncée à plus de 30 %."
    ),
    (
        "Suspension travel in mm at the front wheel that moved the most. The lowest and "
        "highest 0.5 % of readings are excluded."
    ): (
        "Débattement en mm de la suspension de la roue avant qui s’est le plus déplacée. Les "
        "0,5 % de valeurs les plus basses et les 0,5 % les plus hautes sont exclus."
    ),
    (
        "Suspension travel in mm at the rear wheel that moved the most. The lowest and "
        "highest 0.5 % of readings are excluded."
    ): (
        "Débattement en mm de la suspension de la roue arrière qui s’est le plus déplacée. "
        "Les 0,5 % de valeurs les plus basses et les 0,5 % les plus hautes sont exclus."
    ),
    (
        "Degrees of body roll per g of lateral acceleration. The median uses corners in both "
        "directions from 0.5 g."
    ): (
        "Degrés de roulis de la caisse par g d’accélération latérale. La médiane tient compte "
        "des virages dans les deux sens à partir de 0,5 g."
    ),
    (
        "Highest engine speed recorded during the lap, in revolutions per minute."
    ): "Régime moteur maximal enregistré sur le tour, en tours par minute.",
    (
        "Share of lap time with both throttle and brake at 2 % or less, at any speed. The coasting channel requires both pedals below 5 % and a speed above 3 m/s."
    ): (
        "Part du temps au tour avec l’accélérateur et le frein à 2 % ou moins, quelle que soit la vitesse. Le canal de roue libre exige moins de 5 % sur chaque pédale et une vitesse supérieure à 3 m/s."
    ),
    (
        "Number of changes from one engaged gear to another. Passing through neutral adds no "
        "extra change."
    ): (
        "Nombre de passages d’un rapport engagé à un autre. Le passage par le point mort ne "
        "compte pas comme un changement supplémentaire."
    ),
    (
        "Fuel level at the start of the lap minus the level at the end, as a percentage of "
        "the full tank."
    ): (
        "Niveau de carburant au début du tour moins celui en fin de tour, en pourcentage de "
        "la capacité du réservoir."
    ),
    "Locked": "Blocage",
    "Wheelspin": "Patinage",
    "Sliding": "Glisse",
    "Hottest tyre": "Pneu le plus chaud",
    "Tyre contact patch slip": "Glissement de la surface de contact du pneu",
    (
        "LFS reports the share of the tyre contact patch that is sliding. A reading of 95% or "
        "more counts towards time at the grip limit. Check the three event charts to see "
        "whether a wheel also locked, spun or slid sideways."
    ): (
        "LFS indique la proportion de la surface de contact du pneu qui glisse. Le temps à la "
        "limite d’adhérence correspond aux périodes où cette proportion atteint au moins 95 %. "
        "Consultez les trois graphiques d’événements pour repérer les blocages, les patinages et "
        "les glisses latérales."
    ),
    "Locked under braking": "Blocage au freinage",
    (
        "Each filled lane marks a wheel braking hard enough to turn too slowly for the car’s "
        "speed. Compare the first affected wheel with the brake pedal trace. Simultaneous "
        "events count once in the lap total."
    ): (
        "Chaque bande colorée indique une roue qui, au freinage, tourne trop lentement par "
        "rapport à la vitesse de la voiture. Repérez la première roue touchée et vérifiez la "
        "courbe de la pédale de frein à cet instant. Des blocages simultanés ne comptent qu’une "
        "fois dans le total du tour."
    ),
    (
        "A filled lane marks a wheel spinning too fast for the car’s speed. Check when it "
        "starts relative to throttle application and how long it lasts on corner exit."
    ): (
        "Une bande remplie indique une roue qui tourne trop vite par rapport à la vitesse de "
        "la voiture. Repérez le début du patinage par rapport à la remise des gaz et sa durée "
        "en sortie de virage."
    ),
    "Sliding sideways": "Glisse latérale",
    (
        "A filled lane marks excessive sideways slip. Compare the front and rear lanes at the "
        "same distance to see which axle starts sliding first."
    ): (
        "Une bande remplie indique un glissement latéral excessif. Comparez les bandes avant "
        "et arrière à la même distance pour voir quel essieu décroche en premier."
    ),
    "Tyre temperature": "Température des pneus",
    (
        "Air temperature inside the four tyres changes gradually. Compare the left and right "
        "tyres of each axle at the same point. The hottest tyre figure above averages the "
        "last two seconds."
    ): (
        "La température de l’air dans les quatre pneus évolue progressivement. Comparez les "
        "pneus gauche et droit de chaque essieu au même endroit. La valeur du pneu le plus "
        "chaud ci-dessus est une moyenne sur les deux dernières secondes."
    ),
    "Load on each tyre": "Charge sur chaque pneu",
    (
        "The four plots share a scale. Watch where load moves from the rear wheels to the "
        "front under braking, or between sides in a corner. Read it alongside the grip and "
        "slip traces."
    ): (
        "Les quatre graphiques ont la même échelle. Repérez les transferts de charge de "
        "l’arrière vers l’avant au freinage ou d’un côté à l’autre en virage. Comparez-les "
        "aux courbes d’adhérence et de glissement."
    ),
    "Balance in corners": "Équilibre en virage",
    "Front sliding": "Glisse avant",
    "Rear sliding": "Glisse arrière",
    "Peak lateral": "Pic latéral",
    "In corners": "En virage",
    "Slip angle balance": "Équilibre des angles de dérive",
    (
        "Estimated front slip angle minus rear slip angle. Positive values mean more slip at "
        "the front. The lap summary uses the median where lateral acceleration reaches at least "
        "0.5 g in either direction."
    ): (
        "Angle de dérive estimé à l’avant moins celui de l’arrière. Une valeur positive indique "
        "plus de dérive à l’avant. Le bilan du tour utilise la médiane des mesures à partir de "
        "0,5 g d’accélération latérale, à gauche comme à droite."
    ),
    "Measured and theoretical rotation": "Rotation mesurée et théorique",
    (
        "Compare the measured and theoretical rates of rotation in the same turn. When both "
        "have the same sign, the line farther from zero represents faster rotation. The "
        "theoretical trace is an estimate based on steering and speed."
    ): (
        "Comparez la vitesse de lacet mesurée à sa valeur théorique dans un même virage. À signe "
        "égal, la courbe la plus éloignée de zéro indique la rotation la plus rapide. La valeur "
        "théorique est estimée à partir du braquage et de la vitesse."
    ),
    (
        "Compare wheel angle and rotation at the same speed. More steering with little extra "
        "rotation can indicate understeer. Confirm it against front and rear slip."
    ): (
        "Comparez le braquage des roues et la rotation à vitesse égale. Si braquer davantage "
        "augmente peu la rotation, la voiture peut sous-virer. Vérifiez la dérive avant et "
        "arrière."
    ),
    "Sideslip of the car": "Dérive de la voiture",
    (
        "This angle measures how far the direction of travel differs from the direction the "
        "car points. Compare its peaks with steering corrections and rear slip."
    ): (
        "Cet angle mesure l’écart entre le sens de déplacement et l’orientation de la "
        "voiture. Comparez ses pics aux corrections de direction et à la dérive arrière."
    ),
    (
        "Each dot is one sample. Horizontal distance from the centre shows cornering. "
        "Vertical distance shows acceleration or braking. The outline shows the combinations "
        "reached on these laps."
    ): (
        "Chaque point représente un échantillon. L’axe horizontal indique l’accélération "
        "latérale et l’axe vertical l’accélération longitudinale ou le freinage. Le contour "
        "montre les combinaisons atteintes sur ces tours."
    ),
    "Peak braking": "Freinage maximal",
    "On the brakes": "Au freinage",
    "Brake applications": "Freinages",
    "Front locked": "Blocage avant",
    "Rear locked": "Blocage arrière",
    "Front share of braking": "Part de freinage avant",
    (
        "Compare the speed before braking and the minimum in the corner. Use the pedal trace "
        "to separate lifting off the throttle from applying the brakes."
    ): (
        "Comparez la vitesse avant le freinage à la vitesse minimale dans le virage. La courbe "
        "des pédales permet de distinguer le lever de pied du freinage."
    ),
    (
        "Follow the first rise, peak and release. Compare the release with turn-in and check "
        "whether any wheel locks during the same interval."
    ): (
        "Suivez la montée initiale, le pic et le relâchement. Comparez le relâchement à la "
        "mise en virage et cherchez un éventuel blocage de roue sur le même intervalle."
    ),
    "Longitudinal acceleration": "Accélération longitudinale",
    (
        "Negative values mean slowing down and positive values mean speeding up. The peak "
        "braking tile shows the magnitude as a positive number. Compare the trace with the "
        "pedal to distinguish braking from lifting off."
    ): (
        "Les valeurs négatives indiquent un ralentissement et les valeurs positives une "
        "accélération. La vignette de freinage maximal indique une valeur absolue positive. "
        "Comparez la courbe à celle de la pédale pour distinguer le freinage du lever de pied."
    ),
    "Front share of the braking force": "Part avant de la force de freinage",
    (
        "The measured front braking force is shown as a share of the total. Compare the "
        "straight part of braking with turn-in. The summary uses samples above 30% brake input."
    ): (
        "Le graphique indique la part de la force de freinage fournie par les pneus avant. "
        "Comparez la phase en ligne droite à l’entrée en virage. Le résumé utilise les relevés où "
        "la pédale de frein est enfoncée à plus de 30 %."
    ),
    "Brake power": "Puissance de freinage",
    (
        "Estimated braking power in kW, based on tyre force and speed when the brake pedal "
        "exceeds 5%. Compare peak power and duration at similar entry speeds. This does not "
        "measure brake temperature."
    ): (
        "Au-delà de 5 % de course de la pédale de frein, Studio estime la puissance en kW "
        "à partir de la force longitudinale nette de freinage des pneus et de la vitesse. "
        "Comparez l’amplitude et la durée des pics à vitesse d’entrée similaire. Ce calcul "
        "ne mesure pas la température des freins."
    ),
    "Front travel used": "Débattement avant utilisé",
    "Rear travel used": "Débattement arrière utilisé",
    "Roll per g": "Roulis par g",
    "Suspension travel": "Débattement de suspension",
    (
        "Compare each wheel’s compression through the same corner. Repeated flat peaks can "
        "indicate restricted travel. Check damper speed and tyre load before drawing conclusions."
    ): (
        "Comparez la compression des suspensions à chaque roue dans un même virage. Des plateaux "
        "répétés en fin de compression peuvent signaler un débattement limité. Vérifiez la "
        "vitesse de l’amortisseur et la charge du pneu avant de conclure."
    ),
    "Damper speed": "Vitesse d’amortisseur",
    (
        "Positive values indicate compression and negative values rebound. A short spike at "
        "one wheel may coincide with a kerb. Compare with the travel trace at that distance."
    ): (
        "Les valeurs positives indiquent la compression, les négatives la détente. Un pic "
        "bref sur une roue peut correspondre à un vibreur. Comparez-le au débattement à cette "
        "distance."
    ),
    "Roll and pitch of the body": "Roulis et tangage de la caisse",
    (
        "Roll describes side-to-side lean and pitch describes front-to-rear tilt. Compare "
        "roll with changes of direction and pitch with braking and acceleration."
    ): (
        "Le roulis est l’inclinaison latérale et le tangage l’inclinaison d’avant en arrière. "
        "Comparez le roulis aux changements de direction et le tangage au freinage et à "
        "l’accélération."
    ),
    "Camber to the road": "Carrossage par rapport à la piste",
    (
        "This is the angle of each wheel relative to the road as the car moves. Compare the "
        "outside wheels under similar load in left and right turns."
    ): (
        "Angle de chaque roue par rapport à la piste lorsque la voiture roule. Comparez les "
        "roues extérieures à charge similaire dans les virages à gauche et à droite."
    ),
    "Highest revs": "Régime maximal",
    "At full throttle": "Plein gaz",
    "On neither pedal": "Pédales relâchées",
    "Gear changes": "Changements de rapport",
    "Fuel used": "Carburant consommé",
    (
        "Read speed from the exit of a corner to the next braking point. Compare with "
        "throttle, revs and gear to see where the speed difference starts."
    ): (
        "Suivez la vitesse entre la sortie du virage et le prochain freinage. Pour repérer où "
        "l’écart se creuse, comparez la position de l’accélérateur, le régime et le rapport "
        "engagé."
    ),
    "Revs": "Régime",
    (
        "Compare the revs before and after each shift. Check the gear trace to distinguish a "
        "shift from a lift or a change in wheelspin."
    ): (
        "Comparez le régime avant et après chaque changement de rapport. La courbe des "
        "rapports permet de distinguer un changement de rapport d’un lever de pied ou d’une "
        "variation du patinage."
    ),
    (
        "Each step is a gear change. Zero is neutral and −1 is reverse. Compare the shift "
        "positions with speed and revs on both laps."
    ): (
        "Chaque saut d’un palier à l’autre marque un changement de rapport. Zéro correspond au "
        "point mort et −1 à la marche arrière. Comparez les points de passage des rapports, la "
        "vitesse et le régime sur les deux tours."
    ),
    (
        "Compare the first application and the point where you reach full throttle. Check "
        "wheelspin alongside the throttle trace on corner exit."
    ): (
        "Comparez le début de la remise des gaz au passage à plein gaz. En sortie de virage, "
        "observez le patinage en parallèle de la courbe d’accélérateur."
    ),
    # --- what an export says of itself (studio/export.py) ---
    "telemetry export": "export de télémétrie",
    "Title: {title}": "Titre : {title}",
    "Content: {content}": "Contenu : {content}",
    "Car: {car}": "Voiture : {car}",
    "Track: {track}": "Circuit : {track}",
    "Laps:": "Tours :",
    "Columns:": "Colonnes :",
    "Notes:": "Notes :",
    "lap": "tour",
    "name of the lap, as listed above": "nom du tour dans la liste ci-dessus",
    "reference lap": "tour de référence",
    "lap time {time}": "temps au tour {time}",
    "starts from the grid": "départ sur la grille",
    "not a complete lap": "tour incomplet",
    "whole lap": "tour complet",
    "from {lo} to {hi} {unit}": "de {lo} à {hi} {unit}",
    "X axis: distance on the lap in metres, 0 at the finish line": (
        "Axe X : distance parcourue sur le tour en mètres, 0 sur la ligne d’arrivée"
    ),
    "X axis: time in seconds from the first sample of the file": (
        "Axe X : temps en secondes depuis le premier échantillon du fichier"
    ),
    "position on the lap, metres from the finish line": (
        "position sur le tour, en mètres depuis la ligne d’arrivée"
    ),
    "seconds from the first sample of the file": (
        "secondes depuis le premier échantillon du fichier"
    ),
    ("where the step of {step} m starts on the lap, metres from the finish line"): (
        "début de l’intervalle de {step} m sur le tour, en mètres depuis la ligne d’arrivée"
    ),
    "Lap clock [s]": "Chrono du tour [s]",
    "seconds since the finish line when the car enters the step": (
        "secondes écoulées depuis la ligne d’arrivée au début de l’intervalle"
    ),
    (
        "time lost (+) or gained (-) to the reference lap up to this position; where it rises "
        "the lap is losing time, where it falls it is gaining"
    ): (
        "temps perdu (+) ou gagné (-) par rapport à la référence jusqu’à cette position. Une "
        "courbe ascendante indique une perte de temps, une courbe descendante un gain"
    ),
    "1 = yes, 0 = no": "1 = oui, 0 = non",
    "(capture column: {column})": "(colonne de capture : {column})",
    "(capture column: {column}, stored in {unit})": (
        "(colonne de capture : {column}, en {unit} dans le fichier)"
    ),
    "every sample of the stretch in view, one row per sample and lap": (
        "chaque échantillon de la portion visible, une ligne par échantillon et par tour"
    ),
    "every sample of the laps as a point, one row per sample and lap": (
        "un point pour chaque échantillon des tours, une ligne par échantillon et par tour"
    ),
    "the mean of each channel over the lap, one row per lap": (
        "moyenne de chaque canal sur le tour, une ligne par tour"
    ),
    "the value of each channel at {where}, one row per lap": (
        "valeur de chaque canal à {where}, une ligne par tour"
    ),
    (
        "one row for every {step} m of each lap: the mean of each channel over the step, the "
        "lap clock and the time lost or gained to the reference lap"
    ): (
        "une ligne tous les {step} m de chaque tour avec la moyenne de chaque canal sur "
        "l’intervalle, le chrono du tour et le temps perdu ou gagné sur la référence"
    ),
    (
        "A yes/no column is 1 when it was on at any moment of the step; a gear is the one "
        "engaged at the end of the step."
    ): (
        "Une colonne oui/non vaut 1 si le signal a été actif à un moment de l’intervalle. Le "
        "rapport indiqué est celui qui était engagé à la fin de l’intervalle."
    ),
    (
        "Values are in the units shown, not in those of the capture file; the capture column "
        "of each is named above."
    ): (
        "Les valeurs utilisent les unités affichées, qui peuvent différer de celles du "
        "fichier de capture. Les colonnes de capture correspondantes sont indiquées ci-dessus."
    ),
    ("FL, FR, RL, RR: front left, front right, rear left and rear right wheel."): (
        "FL, FR, RL et RR désignent respectivement les roues avant gauche, avant droite, arrière "
        "gauche et arrière droite."
    ),
    "An empty cell is a sample without that value.": (
        "Une cellule vide indique que l’échantillon ne contient pas cette valeur."
    ),
    ("The reference lap is the first lap of the selection; deltas are measured against it."): (
        "Le premier tour de la sélection sert de référence pour le calcul des écarts."
    ),
    (
        "A graph of one channel draws each lap in its colour; a graph shared by several "
        "channels gives each channel a colour and each lap a line style."
    ): (
        "Un graphique à canal unique affiche chaque tour dans sa couleur. Un graphique "
        "multicanal utilise une couleur par canal et un style de trait par tour."
    ),
    "Dotted vertical lines: the splits of LFS.": "Pointillés verticaux : intermédiaires de LFS.",
    ("Strips: one lane per lap, in the colour of the lap, filled where it is on."): (
        "Bandes : une ligne par tour, remplie dans la couleur du tour lorsque le signal est actif."
    ),
    "above zero the lap is behind the reference lap, below zero ahead": (
        "au-dessus de zéro, le tour est en retard sur la référence, en dessous il est en avance"
    ),
    "{n} (copy)": "{n} (copie)",
    "Failed to save: {err}": "Échec de l’enregistrement : {err}",
    "Telemetry channels": "Canaux de télémétrie",
    "Export": "Exporter",
    "PNG image (*.png)": "Image PNG (*.png)",
    "Exported ‘{title}’ to {path}.": "« {title} » exporté vers {path}.",
    "Could not write {path}.": "Écriture impossible dans {path}.",
    "CSV file (*.csv)": "Fichier CSV (*.csv)",
    "New graph": "Nouvelle courbe",
    "New bars": "Nouvelles barres",
    "Loading {n} of {total} lap(s)…": "Chargement du tour {n} sur {total}…",
    "Failed to load {name}: {error}": "Échec du chargement de {name} : {error}",
    "{n} lap(s)": "{n} tour(s)",
    "{n} of {total} lap(s) loaded": "{n} tour(s) chargé(s) sur {total}",
    "Throttle + Brake": "Accélérateur + frein",
    "Steering": "Direction",
    "Speed": "Vitesse",
    "Clutch": "Embrayage",
    "Tyres": "Pneus",
    "Suspension": "Suspension",
    "Damper velocity (4 wheels)": "Vitesse des amortisseurs (4 roues)",
    "Brakes": "Freins",
    "Brake pedal": "Pédale de frein",
    "G-G diagram": "Diagramme G-G",
    "Engine": "Moteur",
    "RPM": "RPM",
    "Gear": "Rapport",
    "Throttle": "Accélérateur",
    "normalized 0–1": "normalisé de 0 à 1",
    "(mixed)": "(mixte)",
    "Δt vs ref [s]": "Δt vs réf. [s]",
    "theoretical best (best sectors)": "meilleur tour théorique (meilleurs secteurs)",
    "Distance [m]": "Distance [m]",
    "Time [s]": "Temps [s]",
    (
        "Lap colours apply to lanes with a single channel. Lanes shared by several channels "
        "use one colour per channel and the line style shown here for each lap."
    ): (
        "Sur un graphique à un seul canal, chaque tour a sa propre couleur. Sur un graphique à "
        "plusieurs canaux, la couleur identifie le canal et le style de trait indiqué ici "
        "identifie le tour."
    ),
    " (ref)": " (réf.)",
    # --- Dampers tab -------------------------------------------------------
    "<i>no data</i>": "<i>aucune donnée</i>",
    "Rebound": "Détente",
    "Bump": "Compression",
    "Mean ({unit})": "Moyenne ({unit})",
    "% of samples": "% des échantillons",
    "damper speed ({unit})": "vitesse d’amortisseur ({unit})",
    "high rebound": "détente rapide",
    "low": "lente",
    "high bump": "compression rapide",
    "Low-speed boundary: ": "Seuil de basse vitesse : ",
    "No lap loaded.": "Aucun tour chargé.",
    "Loading {name}…": "Chargement de {name}…",
    "{name} — missing damper data for: {wheels}": (
        "{name} — données d’amortisseur absentes pour : {wheels}"
    ),
    "B could not be loaded: {name} ({error})": "Échec du chargement de B : {name} ({error})",
    # --- Sectors tab -------------------------------------------------------
    "InSim splits": "Intermédiaires InSim",
    "{secs} sectors ({src})": "{secs} secteurs ({src})",
    "Not counted for the best sectors (not flying laps): {laps}": (
        "Exclus des meilleurs secteurs (tours non lancés) : {laps}"
    ),
    "Not shown (no complete set of sector times): {laps}": (
        "Non affichés (temps de secteur incomplets) : {laps}"
    ),
    "Select two or more laps to see where each one loses time.": (
        "Sélectionnez au moins deux tours pour voir où chacun perd du temps."
    ),
    "No laps selected.": "Aucun tour sélectionné.",
    "Sectors unavailable (no usable distance/time data).": (
        "Secteurs indisponibles (données de distance ou de temps inutilisables)."
    ),
    "sum of the best sectors": "somme des meilleurs secteurs",
    "Time to find": "Temps à gagner",
    "Best S{n}": "Meilleur S{n}",
    "Lap time": "Temps au tour",
    "{name}: not a flying lap, its sectors do not count for the best": (
        "{name} : tour non lancé, exclu des meilleurs secteurs"
    ),
    "Time lost to the best of each sector ({unit})": (
        "Temps perdu sur le meilleur temps de chaque secteur ({unit})"
    ),
    "outline: a lap that does not count for the best": (
        "contour : tour exclu du calcul des meilleurs temps"
    ),
    "best": "meilleur",
    # --- Stint tab ---------------------------------------------------------
    "… and {n} more lap(s) that could not be loaded.": (
        "… et {n} autre(s) tour(s) impossible(s) à charger."
    ),
    "Loading {n} lap(s)…": "Chargement de {n} tour(s)…",
    "Laps": "Tours",
    "Mean lap": "Temps moyen",
    "over {n} lap(s)": "sur {n} tour(s)",
    "Theoretical best": "Meilleur tour théorique",
    "Counts all loaded laps, including those left out of the averages.": (
        "Inclut tous les tours chargés, même ceux exclus des moyennes."
    ),
    "Your fastest valid lap. The number after L identifies the lap.": (
        "Votre tour valide le plus rapide. Le numéro après L identifie le tour."
    ),
    (
        "Average time of your valid flying laps. It excludes standing starts, incomplete laps "
        "and laps into and out of the pits."
    ): (
        "Temps moyen des tours lancés valides. Les départs arrêtés, les tours incomplets et "
        "les tours d’entrée et de sortie des stands sont exclus."
    ),
    (
        "The standard deviation measures how much your lap times vary around the average. A "
        "smaller value means a steadier pace."
    ): (
        "L’écart type mesure la dispersion de vos temps au tour autour de la moyenne. Plus il "
        "est faible, plus votre rythme est régulier."
    ),
    ("Adds up your fastest valid sectors, even if you set them on different laps."): (
        "Somme de vos meilleurs secteurs valides, même s’ils ont été réalisés sur des tours "
        "différents."
    ),
    (
        "Estimates how your lap time changes each lap. Positive values mean you are getting "
        "slower and negative values mean you are getting faster."
    ): (
        "Estimation de l’évolution du chrono d’un tour à l’autre. Une valeur positive indique que "
        "vos tours sont de plus en plus lents, une valeur négative qu’ils sont de plus en plus "
        "rapides."
    ),
    (
        "Average percentage of a full tank used per valid lap. Laps with a refuelling stop "
        "are excluded."
    ): (
        "Pourcentage moyen du réservoir consommé par tour valide. Les tours avec "
        "ravitaillement sont exclus."
    ),
    (
        "Estimates how many more laps you could drive at your average consumption, using the "
        "last fuel reading from a valid lap."
    ): (
        "Estimation du nombre de tours encore possibles à votre consommation moyenne, à "
        "partir du dernier relevé de carburant d’un tour valide."
    ),
    ("Highest speed recorded across all displayed laps. The number after L identifies the lap."): (
        "Vitesse maximale enregistrée sur l’ensemble des tours affichés. Le numéro après L "
        "identifie le tour."
    ),
    "Acceleration or braking, whichever is stronger, in g. The 99th percentile reduces the effect of isolated spikes.": "Accélération ou freinage, selon le plus intense, en g. Le 99e centile atténue les pics isolés.",
    (
        "Fastest valid time in sector {n}. The number after L identifies the lap."
    ): "Meilleur temps valide du secteur {n}. Le numéro après L identifie le tour.",
    ("Each point shows the percentage of fuel left in the tank at the end of that lap."): (
        "Chaque point indique le pourcentage de carburant restant dans le réservoir à la fin "
        "du tour."
    ),
    (
        "Each bar shows the percentage of a full tank used on that lap. Laps with a "
        "refuelling stop have no bar."
    ): (
        "Chaque barre indique le pourcentage du réservoir consommé sur le tour. Les tours "
        "avec ravitaillement n’ont pas de barre."
    ),
    ("Each line shows the last recorded air temperature inside one tyre on each lap."): (
        "Chaque ligne indique la dernière température d’air enregistrée à l’intérieur d’un "
        "pneu pour chaque tour."
    ),
    (
        "Highest vertical force on each wheel per lap. A peak can coincide with a bump or a "
        "kerb strike."
    ): (
        "Force verticale maximale sur chaque roue par tour. Un pic peut correspondre à une "
        "bosse ou au passage sur un vibreur."
    ),
    (
        "About 5% of each wheel’s readings exceed this level of grip use on a lap. The line "
        "at 1.0 marks the estimated limit."
    ): (
        "Environ 5 % des relevés de chaque roue dépassent ce niveau d’utilisation de "
        "l’adhérence sur un tour. La ligne à 1,0 marque la limite estimée."
    ),
    "The grip each tyre kept in hand on average over the lap: the share of its contact patch that did not slide, as LFS reports it. A tyre that was worked harder reads lower.": "L’adhérence qu’il restait à chaque pneu en moyenne sur le tour : la part de sa surface de contact qui ne glissait pas, telle que LFS l’indique. Un pneu plus sollicité affiche une valeur plus basse.",
    (
        "Shows how fast each damper moves during a lap. The root mean square (RMS) gives more "
        "weight to fast movements."
    ): (
        "Indique la vitesse de mouvement de chaque amortisseur sur un tour. La moyenne "
        "quadratique (RMS) donne plus de poids aux mouvements rapides."
    ),
    (
        "Each bar compares a sector time with the fastest valid time for that sector. "
        "Outlines mark laps that cannot set a best time."
    ): (
        "Chaque barre compare le temps d’un secteur à son meilleur temps valide. Un contour "
        "indique les tours exclus du calcul du meilleur temps."
    ),
    (
        "Bars show the share of moving samples in rebound (left) and compression (right) at "
        "each damper speed. Low speeds fall between the dashed lines and high speeds outside "
        "them."
    ): (
        "Pour chaque vitesse d’amortisseur, les barres montrent la proportion d’échantillons "
        "en mouvement en détente (à gauche) et en compression (à droite). Les basses vitesses "
        "se situent entre les pointillés et les hautes vitesses à l’extérieur."
    ),
    "Consistency": "Régularité",
    "standard deviation": "écart type",
    "Pace trend": "Évolution du rythme",
    "Fuel per lap": "Conso par tour",
    "{total:.2f} % used in all": "{total:.2f} % consommés au total",
    "Fuel left": "Carburant restant",
    "{laps:.1f} laps": "{laps:.1f} tours",
    "{pct:.1f} % in the tank": "{pct:.1f} % dans le réservoir",
    "Top speed": "Vitesse maximale",
    "Peak lateral g": "Pic latéral (g)",
    "Peak longitudinal g": "Pic longitudinal (g)",
    "Not in the averages (standing start): {laps}": "Exclus des moyennes (départ arrêté) : {laps}",
    ("Not in the averages (standing start, pit stop or incomplete lap): {laps}"): (
        "Exclus des moyennes (départ arrêté, arrêt aux stands ou tour incomplet) : {laps}"
    ),
    "Pit stop in: {laps}": "Arrêt aux stands : {laps}",
    "Wheels:": "Roues :",
    "Lap times": "Temps au tour",
    "Fuel left at the end of the lap": "Carburant restant à la fin du tour",
    "Fuel used per lap": "Carburant consommé par tour",
    "Tyre temp end-of-lap": "Température des pneus en fin de tour",
    "Peak vertical load (suspension)": "Pic de charge verticale (suspension)",
    "Friction use p95 (circle saturation)": "Utilisation de l’adhérence p95 (saturation du cercle)",
    "Grip index (per wheel)": "Indice d’adhérence (par roue)",
    "Damper work — RMS shaft speed": "Travail des amortisseurs — vitesse RMS de la tige",
    "Stint build failed: {error}": "Échec de la création du relais : {error}",
    "PIT": "STANDS",
    "remaining @ end": "restant à la fin",
    # --- Capture bar, capture settings and capture log ---------------------
    "● CAPTURE": "● CAPTURE",
    "■ STOP": "■ ARRÊT",
    ("Start a capture with the stored settings. While one runs, the same button stops it."): (
        "Lancer une capture avec les paramètres enregistrés. En cours de capture, ce même "
        "bouton l’arrête."
    ),
    (
        "Link to LFS. Grey: LFS is not running. Amber: something is missing, and the text "
        "says what. Green: connected. Red: a capture is recording."
    ): (
        "Liaison avec LFS. Gris : LFS ne semble pas lancé. Orange : le message indique ce qui "
        "manque. Vert : connexion établie. Rouge : enregistrement en cours."
    ),
    "Settings…": "Paramètres…",
    "Capture settings…": "Paramètres de capture…",
    "Capture settings": "Paramètres de capture",
    "Capture log": "Journal de capture",
    "Share with other programs": "Partager avec d’autres logiciels",
    (
        "LFS sends its telemetry to one port only. To use another program at the same time, "
        "the capture passes on what it receives while it runs: LFS must send to the two ports "
        "above, not to the other program's."
    ): (
        "LFS envoie sa télémétrie à un seul port par flux. Pour utiliser un autre logiciel en "
        "même temps, la capture retransmet les données reçues. LFS doit les envoyer aux deux "
        "ports ci-dessus plutôt qu’à ceux de l’autre logiciel."
    ),
    "Crew Chief": "Crew Chief",
    "SimHub": "SimHub",
    "When a capture starts, open Crew Chief with LFS chosen and send it a copy of OutSim. If it is already open, it is left alone. While LFS runs on this PC, no port or cfg.txt change is needed.": "Au début d’une capture, ouvre Crew Chief avec LFS sélectionné et lui envoie une copie d’OutSim. S’il est déjà ouvert, il reste tel quel. Quand LFS tourne sur ce PC, il n’y a ni port ni cfg.txt à modifier.",
    "Studio will open Crew Chief with LFS chosen when you start a capture. Save these settings and the Crew Chief tab appears: there you choose what it tells you and whether it starts talking by itself.": "Studio ouvrira Crew Chief avec LFS sélectionné au début de la capture. Enregistrez ces réglages et l’onglet Crew Chief apparaîtra : vous y choisirez ce qu’il vous dit et s’il parle de lui-même.",
    "Start talking at once": "Parler dès l’ouverture",
    "Open minimized": "S’ouvrir en fenêtre réduite",
    "Cars alongside (spotter)": "Voitures à côté de vous (spotter)",
    "Gaps to other cars": "Écarts avec les autres voitures",
    "Yellow flags": "Drapeaux jaunes",
    "Blue flags": "Drapeaux bleus",
    "Tyre temperatures": "Températures des pneus",
    "Metric units": "Unités métriques",
    "Temperatures in Fahrenheit": "Températures en Fahrenheit",
    "Messages with swear words": "Messages avec des gros mots",
    "Gap to the car ahead": "Écart avec la voiture de devant",
    "Gap to the car behind": "Écart avec la voiture de derrière",
    "Lap times in the race": "Temps au tour en course",
    "Lap times in practice and qualifying": "Temps au tour en essais et en qualifications",
    "Sector times in the race": "Temps par secteur en course",
    "When you overtake": "Quand vous dépassez",
    "When you are overtaken": "Quand on vous dépasse",
    "Encouragement": "Encouragements",
    "The settings most used with LFS. Volume, voices, buttons and speech recognition are in the window of Crew Chief.": "Les réglages les plus utilisés avec LFS. Le volume, les voix, les boutons et la reconnaissance vocale se trouvent dans la fenêtre de Crew Chief.",
    "Open Crew Chief": "Ouvrir Crew Chief",
    "Otherwise it waits until you press the start button in its window.": "Sinon, il attend que vous appuyiez sur le bouton de démarrage dans sa fenêtre.",
    "When it opens": "À l’ouverture",
    "What it tells you": "Ce qu’il vous dit",
    "Units and language": "Unités et langage",
    "Discard changes": "Annuler les modifications",
    "How often it talks": "Fréquence des messages",
    "0 is never and 10 is as often as possible.": "0 signifie jamais et 10, le plus souvent possible.",
    "Saving…": "Enregistrement…",
    "Crew Chief is in the notification area, next to the Windows clock.": "Crew Chief se trouve dans la zone de notification, à côté de l’horloge de Windows.",
    "Opening Crew Chief…": "Ouverture de Crew Chief…",
    "Saved. Crew Chief is opening again.": "Réglages enregistrés. Crew Chief se rouvre.",
    "Saved. Crew Chief will use the new settings when it opens.": "Réglages enregistrés. Crew Chief les utilisera à sa prochaine ouverture.",
    "The settings were not saved. Close Crew Chief and try again.": "Les réglages n’ont pas été enregistrés. Fermez Crew Chief et réessayez.",
    "Crew Chief could not be opened.": "Impossible d’ouvrir Crew Chief.",
    "Open Crew Chief once. It creates its settings the first time, and then they appear here.": "Ouvrez Crew Chief une fois. Il crée ses réglages au premier lancement, puis ils apparaissent ici.",
    "The settings of Crew Chief cannot be read.": "Impossible de lire les réglages de Crew Chief.",
    "Crew Chief is closed. It opens when you start a capture.": "Crew Chief est fermé. Il s’ouvre quand vous lancez une capture.",
    "Crew Chief is open. The capture sends it a copy of OutSim.": "Crew Chief est ouvert. La capture lui envoie une copie d’OutSim.",
    "Crew Chief is open. It gets a copy of OutSim while a capture runs.": "Crew Chief est ouvert. Il reçoit une copie d’OutSim pendant les captures.",
    "Show its window": "Afficher sa fenêtre",
    "Save and restart Crew Chief": "Enregistrer et redémarrer Crew Chief",
    "If it restarts in mid-race, Crew Chief loses count of the laps. You can leave it for after the race.": "S’il redémarre en pleine course, Crew Chief perd le compte des tours. Vous pouvez attendre la fin de la course.",
    "Get Crew Chief": "Télécharger Crew Chief",
    "Choose CrewChiefV4.exe": "Choisir CrewChiefV4.exe",
    "Studio does not find Crew Chief on this PC. Download it or, if you already have it, choose its CrewChiefV4.exe.": "Studio ne trouve pas Crew Chief sur ce PC. Téléchargez-le ou, si vous l’avez déjà, choisissez son fichier CrewChiefV4.exe.",
    "Choose the local CrewChiefV4.exe file.": "Choisissez le fichier CrewChiefV4.exe de ce PC.",
    (
        "Send a copy of OutSim to port {outsim} and of OutGauge to port {outgauge}, where "
        "SimHub listens. Do not let SimHub configure LFS: it would make LFS send to SimHub alone."
    ): (
        "Envoyer une copie d’OutSim au port {outsim} et d’OutGauge au port {outgauge} "
        "utilisés par SimHub. Ne laissez pas SimHub configurer LFS, car il recevrait seul les "
        "données."
    ),
    "e.g. 4445, 192.168.1.20:30000": "ex. 4445, 192.168.1.20:30000",
    "e.g. 4444": "ex. 4444",
    "Also send OutSim to:": "Envoyer aussi OutSim à :",
    "Also send OutGauge to:": "Envoyer aussi OutGauge à :",
    (
        "The capture now listens on OutSim port {outsim} and OutGauge port {outgauge}. Save "
        "these settings, then update cfg.txt in Configure LFS… automatically on Windows or "
        "manually."
    ): (
        "La capture écoute désormais OutSim sur le port {outsim} et OutGauge sur le port "
        "{outgauge}. Enregistrez ces paramètres et ouvrez « Configurer LFS… » pour mettre à "
        "jour cfg.txt automatiquement sous Windows ou manuellement."
    ),
    (
        '"{text}" is not an address: write a port (30000) or a host and a port '
        "(192.168.1.20:30000), separated by commas."
    ): (
        "« {text} » n’est pas une adresse valide. Indiquez un port (30000) ou un hôte et un "
        "port (192.168.1.20:30000). Séparez les adresses par des virgules."
    ),
    "Choose different UDP ports for OutSim and OutGauge.": (
        "Choisissez des ports UDP différents pour OutSim et OutGauge."
    ),
    (
        "{target} is a port of this capture: another program cannot listen on it too. Give "
        "the capture another port."
    ): (
        "Le port {target} est utilisé par cette capture. Un autre logiciel ne peut pas "
        "l’écouter en même temps. Changez le port de la capture."
    ),
    (
        "File name, InSim address and the OutSim and OutGauge ports of the capture."
    ): "Nom du fichier, adresse InSim et ports OutSim et OutGauge de la capture.",
    "inside view": "vue intérieure",
    "outside view · switch to cockpit for OutSim (press V in LFS)": (
        "vue extérieure · passez en vue cockpit pour OutSim (touche V dans LFS)"
    ),
    "LFS is not running": "LFS n’est pas lancé",
    "LFS is running, but InSim is closed: type /insim {port} in LFS": (
        "LFS est lancé, mais InSim est fermé. Saisissez /insim {port} dans LFS"
    ),
    (
        "Cannot reach LFS InSim on {host}:{port}: type /insim {port} in LFS"
    ): "InSim inaccessible sur {host}:{port}. Saisissez /insim {port} dans LFS",
    (
        "{host}:{port} takes the connection but does not answer as LFS InSim"
    ): "{host}:{port} accepte la connexion mais ne répond pas comme InSim de LFS",
    (
        "LFS {version} speaks InSim {insim}; this program needs InSim {needed}"
    ): "LFS {version} utilise InSim {insim}. Ce logiciel nécessite InSim {needed}",
    "Looking for LFS…": "Recherche de LFS…",
    "{n} samples": "{n} échantillons",
    "These settings apply to the next capture. You can start capture before leaving the pits. Recording begins above 3 m/s (10.8 km/h). Studio saves each lap in its own file, including partial laps at the start and end, in the folder of its circuit, its car and its stint. Overlay-only mode saves no CSV files.": (
        "Ces réglages s’appliquent à la prochaine capture. Vous pouvez la lancer avant de quitter les stands. L’enregistrement commence au-delà de 3 m/s (10,8 km/h). Studio enregistre chaque tour dans son propre fichier, y compris les tours incomplets au début et à la fin, dans le dossier de son circuit, de sa voiture et de son relais. Le mode overlay seul ne crée aucun fichier CSV."
    ),
    (
        "TCP port for InSim. Save your changes, then open Configure LFS… to start LFS with "
        "InSim on Windows or copy the /insim command."
    ): (
        "Port TCP d’InSim. Enregistrez les modifications et ouvrez « Configurer LFS… » pour "
        "lancer LFS avec InSim sous Windows ou copier la commande /insim."
    ),
    "Filename stem:": "Base du nom de fichier :",
    "InSim host:": "Hôte InSim :",
    "InSim port:": "Port InSim :",
    "OutSim port:": "Port OutSim :",
    "OutGauge port:": "Port OutGauge :",
    "Overlay only (no CSV recording)": "Overlay seul (sans enregistrement CSV)",
    (
        "When enabled, the connection to LFS still drives the Overlay tab in real time, but "
        "no telemetry is buffered in memory and no per-lap or aggregate CSV is written to the "
        "workspace. Uncheck to record stints as usual."
    ): (
        "L’onglet Overlay reçoit les données de LFS en direct sans garder la télémétrie en "
        "mémoire ni écrire de CSV par tour ou par session dans le dossier de travail. "
        "Décochez pour enregistrer les relais comme d’habitude."
    ),
    "Capture": "Capture",
    "LFS InSim status: idle": "État InSim de LFS : inactif",
    "Idle.": "Inactif.",
    "Start failed: {error}": "Échec du lancement : {error}",
    "LFS InSim status: connected": "État InSim de LFS : connecté",
    "LFS InSim status: connection lost, reconnecting": (
        "État InSim de LFS : connexion perdue, reconnexion"
    ),
    "LFS InSim status: waiting for connection": "État InSim de LFS : en attente de connexion",
    " (+ out-lap)": " (+ tour de sortie)",
    "Laps recorded: {n}{out_tag}": "Tours enregistrés : {n}{out_tag}",
    "Stopping…": "Arrêt en cours…",
    " — connection to LFS lost, reconnecting": " — connexion à LFS perdue, reconnexion",
    " — waiting for LFS InSim": " — en attente d’InSim de LFS",
    " — waiting for car to move": " — en attente du départ de la voiture",
    "● Overlay only, nothing is recorded{state}": "● Overlay seul, aucun enregistrement{state}",
    "● Recording → {file}{state}": "● Enregistrement → {file}{state}",
    "✖ Capture error: {error}": "✖ Erreur de capture : {error}",
    "✖ Capture failed (code={code}): {error}": "✖ Échec de la capture (code={code}) : {error}",
    "✖ Capture failed (code={code}). See View → Capture log.": (
        "✖ Échec de la capture (code={code}). Voir Affichage → Journal de capture."
    ),
    "■ Overlay stopped.": "■ Overlay arrêté.",
    "■ Finished (code={code}) → {file}": "■ Terminé (code={code}) → {file}",
    "Dampers": "Amortisseurs",
    "Sectors": "Secteurs",
    "Stint": "Relais",
    "Overlay": "Overlay",
    # --- Overlay tab -------------------------------------------------------
    ("Choose a name to preview and adjust a layer. Tick its box to show it over the game."): (
        "Choisissez un nom pour prévisualiser et régler un calque. Cochez sa case pour "
        "l’afficher dans le jeu."
    ),
    "Show {layer}": "Afficher {layer}",
    "Preview with sample data": "Aperçu avec des données d’exemple",
    "Background opacity": "Opacité du fond",
    "Circuit image unavailable. Click to retry.": (
        "Image du circuit indisponible. Cliquez pour réessayer."
    ),
    "Original size": "Taille d’origine",
    "Display and VR": "Affichage et VR",
    "Lock-up": "Blocage",
    "Lateral slide": "Glisse latérale",
    "Green": "Vert",
    "Yellow": "Jaune",
    "Orange": "Orange",
    "Red": "Rouge",
    "Unloaded tyre or no reading": "Roue délestée ou mesure absente",
    (
        "Drag a layer to move it. Drag its lower right corner to resize it. Changes are saved "
        "automatically."
    ): (
        "Faites glisser un calque pour le déplacer et son coin inférieur droit pour le "
        "redimensionner. Les modifications sont enregistrées automatiquement."
    ),
    "Race": "Course",
    "Radar": "Radar",
    "Track traffic": "Trafic en piste",
    "Race circle": "Cercle de course",
    "Grip trend": "Évolution de l’adhérence",
    "Air by sector °C": "Air par secteur °C",
    "The grip each tyre kept in hand over your last ten whole laps: the higher, the more. The thick line is the mean of the four tyres and the thin ones are each tyre in its colour. The trend is how much grip you gain or lose with each lap.": "L’adhérence qu’il restait à chaque pneu sur vos dix derniers tours complets : plus c’est haut, plus il en restait. La ligne épaisse est la moyenne des quatre pneus et les fines sont chaque pneu dans sa couleur. L’évolution est ce que vous gagnez ou perdez d’adhérence à chaque tour.",
    "The lap as a circle, with every car where it is on the track, in the colours they have on the map. The finish line is at the top and the cars go round clockwise. A car in the pit lane is inside the circle. Use it to judge where you would rejoin after a pit stop.": "Le tour sous forme de cercle, avec chaque voiture là où elle se trouve sur la piste, dans les mêmes couleurs que sur la carte. La ligne d’arrivée est en haut et les voitures tournent dans le sens des aiguilles d’une montre. Une voiture dans la voie des stands est à l’intérieur du cercle. Il sert à estimer où vous ressortiriez après un arrêt aux stands.",
    "Change the map zoom": "Modifier le zoom de la carte",
    (
        "Arrows point where each car is facing. A P marks cars in the pit lane. "
        "To zoom, click the magnifier on the layer over the game. "
        "The closer map follows your car."
    ): (
        "Les flèches indiquent l’orientation des voitures. Un P signale celles qui sont dans la voie des stands."
        " Pour zoomer, cliquez sur la loupe du calque au-dessus du jeu. La carte rapprochée suit votre voiture."
    ),
    "The road turns under your car, with the theoretical line on it. When the line is not under the car, a lamp lights up on the side where it is. The figures are the share of this lap and of the last one that you drove on it. To zoom, click the magnifier on the layer over the game.": "La piste tourne sous votre voiture, avec la trajectoire théorique dessinée. Quand la trajectoire ne passe pas sous la voiture, un voyant s’allume du côté où elle se trouve. Les chiffres sont la part de ce tour et du précédent que vous avez parcourue dessus. Pour zoomer, cliquez sur la loupe du calque au-dessus du jeu.",
    "Your car": "Votre voiture",
    "Has lapped you": "Vous a pris un tour",
    "You have lapped": "Vous lui avez pris un tour",
    "Up to three cars ahead and three behind, on a strip of road and in the colors they have on the map. The closest are next to yours. Distances follow the track, including lapped cars.": "Jusqu’à trois voitures devant et trois derrière, sur un tronçon de piste et dans les mêmes couleurs que sur la carte. Les plus proches encadrent la vôtre. Les distances suivent le tracé et incluent les retardataires.",
    "Waiting for InSim": "En attente d’InSim",
    "Track reference unavailable": "Référence du circuit indisponible",
    "Track position unavailable": "Position en piste indisponible",
    "Partial data": "Données partielles",
    "No other cars on track": "Aucune autre voiture en piste",
    "Speed delta lights": "Voyants d’écart de vitesse",
    "Speed delta dial": "Cadran d’écart de vitesse",
    "Shift lights": "Voyants de régime",
    "Rev counter": "Compte-tours",
    "Speedometer": "Compteur de vitesse",
    "Fuel %": "Carburant %",
    "Laps of fuel": "Autonomie en tours",
    "Grip": "Adhérence",
    "Flags": "Drapeaux",
    "Time gained or lost against your best lap, at this point of the track. From the middle, green lamps light up to the left as you gain and red ones to the right as you lose.": "Temps gagné ou perdu par rapport à votre meilleur tour à cet endroit du circuit. Depuis le centre, des voyants verts s’allument vers la gauche si vous gagnez du temps et des rouges vers la droite si vous en perdez.",
    "Time gained or lost against your best lap, at this point of the track. The needle is upright while you are level.": "Temps gagné ou perdu par rapport à votre meilleur tour à cet endroit du circuit. L’aiguille est à la verticale quand il n’y a pas d’écart.",
    "Your speed now against your best lap at this point. From the middle, green lamps light up to the right if you are faster and red ones to the left if you are slower.": "Vitesse actuelle comparée à celle de votre meilleur tour au même endroit. Depuis le centre, des voyants verts s’allument vers la droite si vous êtes plus rapide et des rouges vers la gauche si vous êtes plus lent.",
    "Your speed now against your best lap at this point. The needle is upright while you are level.": "Vitesse actuelle comparée à celle de votre meilleur tour au même endroit. L’aiguille est à la verticale quand il n’y a pas d’écart.",
    "Position, lap, lap times, gaps and the standings": (
        "Position, tour, chronos, écarts et classement"
    ),
    "Seconds and metres to the car ahead of you in the standings": (
        "Secondes et mètres jusqu’à la voiture devant vous au classement"
    ),
    "Seconds and metres to the car behind you in the standings": (
        "Secondes et mètres jusqu’à la voiture derrière vous au classement"
    ),
    "Your last ten whole laps as a line: the higher, the faster. In a race it also shows the car ahead of you in the standings and the one behind. The trend is how much slower or faster you get with each lap.": "Vos dix derniers tours complets sur une ligne : plus elle est haute, plus le tour est rapide. En course, la voiture devant vous au classement et celle derrière y figurent aussi. L’évolution est ce que vous perdez ou gagnez à chaque tour.",
    "The gear, as one big digit": "Rapport engagé en grand format",
    "Lamps light up one by one as the revs rise, as on the wheel of a single-seater. The two orange ones at the end flash close to your rev limit: time to change up.": "Les voyants s’allument un par un quand le régime monte, comme sur le volant d’une monoplace. Les deux derniers, orange, clignotent près du régime maximal : c’est le moment de monter un rapport.",
    "Engine speed on a round dial with a needle, as in the car, and as a figure. Red starts where the orange shift lights begin to flash.": "Régime moteur sur un cadran à aiguille, comme dans la voiture, et en chiffres. Le rouge commence là où les voyants de régime orange se mettent à clignoter.",
    "Pedals and steering": "Pédales et direction",
    "Clutch, brake and throttle fill up as you press them. The steering wheel shows the angle of the front wheels, and its drawing turns four times as far so that you see small corrections.": "L’embrayage, le frein et l’accélérateur se remplissent à mesure que vous appuyez. Le volant indique l’angle des roues avant et son dessin tourne quatre fois plus pour que vous voyiez les petites corrections.",
    "Speed in km/h": "Vitesse en km/h",
    "Speed in km/h on a round dial with a needle, as in the car, and as a figure": "Vitesse en km/h sur un cadran à aiguille, comme dans la voiture, et en chiffres",
    "Fuel left in the tank": "Carburant restant dans le réservoir",
    "Beside the pump, the laps the fuel lasts. In a race, beside the chequered flag, the laps of fuel left over at the finish.": "À côté de la pompe, l’autonomie en tours. En course, à côté du drapeau à damier, les tours de carburant qui resteront à l’arrivée.",
    "Each tyre empties as it loses grip. It lights up with a sign when it locks, spins or slides.": "Chaque pneu se vide à mesure qu’il perd de l’adhérence. Il s’allume avec un symbole quand il se bloque, patine ou glisse.",
    "Braking, acceleration and cornering, as a dot on a dial": (
        "Freinage, accélération et virage représentés par un point sur un cadran"
    ),
    "Two lamps, blue on the left and yellow on the right. Each one lights up while its flag is out.": "Deux voyants, bleu à gauche et jaune à droite. Chacun s’allume tant que son drapeau est actif.",
    "An orange lamp is lit while the limiter is on, and flashes while you are too fast. The pit speed limit is always shown. In the pit lane or with the limiter on, so are your speed and the difference.": "Un voyant orange est allumé quand le limiteur est actif et clignote si vous roulez trop vite. La vitesse limite des stands est toujours affichée. Dans la voie des stands ou si le limiteur est activé, votre vitesse et l’écart le sont aussi.",
    "360° view, with the cars in the colors they have on the map. When one enters the red ring, the lamp on its side lights up.": "Vue à 360° où les voitures ont les mêmes couleurs que sur la carte. Quand l’une d’elles entre dans l’anneau rouge, le voyant de son côté s’allume.",
    "Select all": "Tout sélectionner",
    "Restore selection": "Rétablir la sélection",
    "Restore the layers you had selected before selecting or deselecting all.": "Rétablit les calques cochés avant de tout sélectionner ou désélectionner.",
    "Deselect all": "Tout désélectionner",
    "Hide every overlay module.": "Masquer tous les calques de l’overlay.",
    (
        "How solid the background of this module is. Its numbers stay solid. Remembered "
        "between sessions."
    ): (
        "Opacité du fond de ce calque. Les chiffres restent opaques. Le réglage est conservé "
        "entre les sessions."
    ),
    "Give this module its original size back.": "Rétablir la taille d’origine de ce calque.",
    "Scale:": "Échelle :",
    "Red:": "Rouge :",
    "Yellow:": "Jaune :",
    "White:": "Blanc :",
    "Full scale (±):": "Pleine échelle (±) :",
    "Delta lights": "Voyants de delta",
    "Delta dial": "Cadran de delta",
    "Delta": "Delta",
    "Lower the rev limit in Studio": "Baissez le régime maximal dans Studio",
    "Rev limit:": "Régime maximal :",
    "Full scale:": "Pleine échelle :",
    "G-meter": "Accéléromètre",
    (
        "Pit-lane speed limit used by the pit-limiter overlay to compute the speed vs limit "
        "delta. LFS default: 80 km/h."
    ): (
        "Limite de vitesse utilisée par l’overlay du limiteur de stands pour calculer l’écart "
        "entre vitesse et limite. Valeur par défaut de LFS : 80 km/h."
    ),
    "Speed limit:": "Limite de vitesse :",
    "Pit limiter": "Limiteur de stands",
    "Compact layout": "Vue compacte",
    (
        "Leave the standings out of the session window. A double click on the window changes "
        "the layout too."
    ): (
        "Masquer le classement dans la fenêtre de session. Un double-clic dans cette fenêtre "
        "change aussi la disposition."
    ),
    "Session info": "Infos de session",
    "Borderless window mode": "Mode fenêtré sans bordure",
    (
        "Use regular top-most windows for overlay modules. Helps visibility when LFS runs in "
        "windowed or borderless (Full screen window) mode.\n\nNOTE: Windows cannot draw any "
        "overlay over a true DirectX exclusive-fullscreen game. If overlays are invisible in "
        "LFS fullscreen, set 'Full screen window 1' in LFS\\cfg.txt or use windowed mode."
    ): (
        "Afficher les calques de l’overlay dans des fenêtres toujours au premier plan. Cette "
        "option améliore leur visibilité lorsque LFS fonctionne en mode fenêtré ou sans bordure "
        "(Full screen window).\n\nREMARQUE : le plein écran exclusif DirectX empêche Windows "
        "d’afficher l’overlay. Si l’overlay est invisible, passez en mode fenêtré ou fermez LFS "
        "avant de régler « Full screen window 1 » dans LFS\\cfg.txt."
    ),
    "Lock overlays (clicks go through to the game)": (
        "Verrouiller l’overlay (clics transmis au jeu)"
    ),
    (
        "Locked, the overlay modules ignore the mouse: a click or a drag over a module "
        "reaches the game underneath, and nothing can be moved or resized by accident. Untick "
        "to arrange the modules."
    ): (
        "Les calques verrouillés laissent passer les clics et les glissements de la souris vers "
        "le jeu. Vous évitez ainsi de les déplacer ou de les redimensionner par erreur. Décochez "
        "cette option pour les disposer."
    ),
    (
        "Tip: for overlays over LFS fullscreen, set 'Full screen window 1' in LFS\\cfg.txt "
        "(exclusive fullscreen blocks all overlays system-wide)."
    ): (
        "Astuce : pour afficher l’overlay en plein écran, fermez LFS puis réglez « Full screen "
        "window 1 » dans LFS\\cfg.txt. Le plein écran exclusif bloque tous les overlays."
    ),
    "Display compatibility": "Compatibilité de l’affichage",
    "Mirror in SteamVR": "Dupliquer dans SteamVR",
    (
        "Mirror visible layers in SteamVR. Position and size are saved separately for VR. "
        "Desktop opacity does not affect the headset."
    ): (
        "Dupliquer les calques visibles dans SteamVR. La position et la taille sont "
        "enregistrées séparément en VR. L’opacité sur le bureau n’affecte pas le casque."
    ),
    "VR": "VR",
    "VR layer": "Calque VR",
    "Position in VR…": "Placer en VR…",
    "Reset layer": "Réinitialiser le calque",
    "Horizontal": "Horizontal",
    "Vertical": "Vertical",
    "Width": "Largeur",
    (
        "Drag the marker to position the layer. Distance runs from the eyes to the panel "
        "centre. Only visible layers appear in the headset."
    ): (
        "Faites glisser le repère pour placer le calque. La distance va des yeux au centre du "
        "panneau. Seuls les calques visibles apparaissent dans le casque."
    ),
    "Anchor here (3 s)": "Ancrer ici (3 s)",
    "Cancel · {n} s": "Annuler · {n} s",
    "Enable mirroring to set the seat position.": (
        "Activez la duplication pour définir la position du siège."
    ),
    "Look straight ahead to fix all layers to your driving position.": (
        "Regardez droit devant pour ancrer tous les calques à votre position de conduite."
    ),
    "Sit in your driving position and look straight ahead.": (
        "Installez-vous en position de conduite et regardez droit devant."
    ),
    "Seat fixed until mirroring is turned off.": (
        "Siège ancré jusqu’à la désactivation de la duplication."
    ),
    "Headset tracking unavailable. Previous position kept.": (
        "Suivi du casque indisponible. Position précédente conservée."
    ),
    "unavailable": "indisponible",
    "VR mirror unavailable: ": "Duplication VR indisponible : ",
    ("SteamVR closed: the VR mirror was turned off. Tick the box again when SteamVR is running."): (
        "SteamVR a été fermé et la duplication VR désactivée. Cochez à nouveau la case une "
        "fois SteamVR lancé."
    ),
    "VR mirroring stopped after repeated errors. {error}": (
        "Duplication VR arrêtée après des erreurs répétées. {error}"
    ),
    "Retrying VR mirroring. {error}": "Nouvelle tentative de duplication VR. {error}",
    "Cannot place layer {layer}.": "Impossible de placer le calque {layer}.",
    "Cannot draw layer {layer}. {error}": "Impossible de dessiner le calque {layer}. {error}",
    "Cannot send layer {layer} to SteamVR.": "Impossible d’envoyer le calque {layer} à SteamVR.",
    "VR mirror active (SteamVR overlay).": "Duplication VR active (overlay SteamVR).",
    "HMD: ": "Casque VR : ",
    "HMD connected.": "Casque VR connecté.",
    "HMD not connected.": "Casque VR non connecté.",
    "LFS scene detected — overlays will composite over your VR view.": (
        "Scène LFS détectée — l’overlay se superposera à votre vue VR."
    ),
    "Scene app: ": "Application VR : ",
    ("No VR scene focused — start LFS in VR mode to see overlays in your headset."): (
        "Aucune scène VR active. Lancez LFS en VR pour voir l’overlay dans le casque."
    ),
    "Capture running: the layers show live data.": (
        "Capture en cours : les calques affichent les données en direct."
    ),
    "Capture stopped: the layers show NO DATA until the next capture.": "Capture arrêtée : les calques affichent AUCUNE DONNÉE jusqu’à la prochaine capture.",
    "Set up layers at any time. Press Capture above for live data.": (
        "Réglez les calques à tout moment. Appuyez sur Capture ci-dessus pour les données en "
        "direct."
    ),
    # --- Overlay modules (short texts: they are drawn in small windows) ----
    "NO DATA": "AUCUNE DONNÉE",
    "SPEED": "VITESSE",
    "AHEAD": "DEVANT",
    "BEHIND": "DERRIÈRE",
    "PIT LIMITER": "LIMITEUR",
    "PIT LIMITER OFF": "LIMITEUR INACTIF",
    "LIMIT {speed}": "LIMITE {speed}",
    "RACE": "COURSE",
    "QUALIFYING": "QUALIFS",
    "PRACTICE": "ESSAIS",
    "DELTA": "DELTA",
    "LAP": "TOUR",
    "CUR": "ACT.",
    "LAST": "DERN.",
    "BEST": "MEIL.",
    "LEADER": "LEADER",
    "DRIVER": "PILOTE",
    "GAP": "ÉCART",
    "INT": "INT.",
    "-- no classification yet --": "-- aucun classement --",
    "GRIP": "ADHÉRENCE",
    "no wheel telemetry": "aucune donnée de roue",
    # --- Track map panel ---------------------------------------------------
    "Colour by": "Couleur selon",
    (
        "What the line of the map is painted by. One lap is painted; the other selected laps "
        "are the thin lines under it."
    ): (
        "Choisissez la donnée qui colore la trajectoire sur la carte. Un tour est coloré. Les "
        "autres tours sélectionnés apparaissent en traits fins à l’arrière-plan."
    ),
    ("The lap that is painted. The other selected laps are the thin lines under it."): (
        "Tour représenté en couleur. Les autres tours sélectionnés sont tracés en traits fins "
        "en dessous."
    ),
    "Time gained / lost": "Temps gagné / perdu",
    "Throttle / brake": "Accélérateur / frein",
    "Tyre state": "État des pneus",
    "select two laps": "sélectionnez deux tours",
    (
        "Select two laps: the first is the reference, and the map shows where the other gains "
        "or loses time against it."
    ): (
        "Sélectionnez deux tours. Le premier sert de référence et la carte indique où l’autre "
        "gagne ou perd du temps par rapport à lui."
    ),
    "no lap position": "position sur le tour absente",
    ("One of the two laps has no lap position: they cannot be compared along the track."): (
        "La position sur le circuit manque pour l’un des tours. Impossible de les comparer point "
        "par point."
    ),
    "not in this capture": "absent de cette capture",
    "This capture does not hold that data.": "Cette capture ne contient pas ces données.",
    "The reference lap: the others are compared with it.": (
        "Tour de référence auquel les autres tours sont comparés."
    ),
    "{lap} (reference)": "{lap} (référence)",
    "Time gained (−) / lost (+)": "Temps gagné (−) / perdu (+)",
    "Brake (−) / throttle (+)": "Frein (−) / accélérateur (+)",
    "Tyres: the worst wheel": "Pneus : roue la plus en difficulté",
    "grip in hand": "réserve d’adhérence",
    "near the limit": "proche de la limite",
    "past the limit": "au-delà de la limite",
    "far past the limit": "limite largement dépassée",
    "Layers": "Calques",
    "Enlarge": "Agrandir",
    "Back": "Retour",
    "Full screen": "Plein écran",
    "Exit full screen": "Quitter le plein écran",
    "Full screen for the entire Observer": "Afficher tout l’Observateur en plein écran",
    "Show all timing columns": "Afficher toutes les colonnes de temps",
    "Fit timing columns to the panel": "Adapter les colonnes de temps au panneau",
    "The browser could not switch full screen mode.": (
        "Le navigateur n’a pas pu changer le mode plein écran."
    ),
    "LFS audio": "Son de LFS",
    "No audio": "Sans son",
    "Audio interrupted": "Son interrompu",
    "Waiting for audio to resume. Your mute setting will be kept.": (
        "En attente du retour du son. Votre réglage audio sera conservé."
    ),
    (
        "No audio track. On the LFS PC, restart sharing with LFS audio enabled. If you use the browser’s window picker, also allow the window’s audio."
    ): (
        "Vidéo sans piste audio. Sur le PC du jeu, relancez le partage avec le son de LFS activé. Si vous choisissez la fenêtre dans le navigateur, autorisez aussi le partage de son audio."
    ),
    "Video sharing ended. Use a new code to reconnect.": (
        "Partage vidéo terminé. Utilisez un nouveau code pour vous reconnecter."
    ),
    "Unmute": "Activer le son",
    "Mute": "Couper le son",
    (
        "Share only application audio. If you hear an echo, mute the video. The driver will "
        "still hear LFS."
    ): (
        "Partagez uniquement le son de l’application. En cas d’écho, coupez le son de la "
        "vidéo. Le pilote entendra toujours LFS."
    ),
    (
        "No application audio available. The video will play without sound."
    ): "Son de l’application indisponible. La vidéo sera lue sans son.",
    "Mute video": "Couper le son de la vidéo",
    "Unmute video": "Activer le son de la vidéo",
    "What is drawn on the map besides the laps.": (
        "Éléments affichés sur la carte en plus des tours."
    ),
    "Aerial picture": "Image aérienne",
    "Track edges": "Bords de piste",
    "Corner numbers": "Numéros des virages",
    "Finish line and sectors": "Ligne d’arrivée et secteurs",
    "Opacity of the aerial picture": "Opacité de l’image aérienne",
    "Finish": "Arrivée",
    "The capture does not say which track it is.": "La capture n’indique pas le circuit.",
    "Cannot draw track edges with an invalid track code.": (
        "Impossible de tracer les bords de piste avec un code de circuit invalide."
    ),
    "Track edges not drawn: there is no {file} in {folder}.": (
        "Bords de piste non tracés : {file} absent de {folder}."
    ),
    "Track edges not drawn: {error}": "Bords de piste non tracés : {error}",
    "Corner numbers not drawn: {reason}.": "Numéros des virages non affichés : {reason}.",
    "no corner was found on this track": "aucun virage détecté sur ce circuit",
    "Finish line and sectors not drawn: {reason}.": (
        "Ligne d’arrivée et secteurs non tracés : {reason}."
    ),
    "the laps do not reach the finish line": "les tours n’atteignent pas la ligne d’arrivée",
    "this lap has no lap position to place them with": (
        "la position sur le tour manque pour les placer"
    ),
    "Opacity": "Opacité",
    "Calibrate map…": "Calibrer la carte…",
    (
        "Nudge / scale the track image so it lines up with the racing line. Saved per "
        "environment under your user profile."
    ): (
        "Décalez ou redimensionnez l’image du circuit pour l’aligner sur la trajectoire. Le "
        "réglage est enregistré par environnement dans votre profil."
    ),
    "Back to start (keep paused)": "Revenir au début en restant en pause",
    "Slow motion (decrease playback speed)": "Ralenti (réduire la vitesse de lecture)",
    "Play / Pause animation along the lap": "Lire l’animation du tour ou la mettre en pause",
    "Stop and hide cursor": "Arrêter et masquer le curseur",
    "Speed up playback": "Accélérer la lecture",
    "Jump to end of lap": "Aller à la fin du tour",
    "Loop": "Boucle",
    "Restart from t=0 when the end of the lap is reached.": (
        "Reprendre à t=0 une fois la fin du tour atteinte."
    ),
    ("Scrub through the lap. Drag to seek; the cursor and chart crosshairs follow."): (
        "Parcourez le tour en faisant glisser le curseur. Les repères des graphiques suivent "
        "votre déplacement."
    ),
    "Pause animation": "Suspendre l’animation",
    "Play animation along the lap": "Lire l’animation du tour",
    "Track picture not shown: {file} could not be read.": (
        "Image du circuit non affichée : lecture de {file} impossible."
    ),
    "Calibrate map": "Calibrer la carte",
    (
        "Load a lap first so the map dock knows which environment (BL, AS, KY, …) you want to "
        "calibrate."
    ): (
        "Chargez d’abord un tour pour que le panneau de la carte identifie l’environnement "
        "(BL, AS, KY, …) à calibrer."
    ),
    "No track image is bundled for environment '{env}'.": (
        "Aucune image de circuit fournie pour l’environnement « {env} »."
    ),
    "Calibrate map · {env}": "Calibrer la carte · {env}",
    "Flip image vertically": "Retourner l’image verticalement",
    "dx (m, +east)": "dx (m, +est)",
    "dy (m, +north)": "dy (m, +nord)",
    "scale ×": "échelle ×",
    (
        "Track images are auto-aligned at 1 m/px centred on the world origin. These spinners "
        "apply optional residual nudges if a particular environment looks off. Save writes "
        "them to your user profile."
    ): (
        "Les images de circuit sont automatiquement alignées à 1 m/px et centrées sur "
        "l’origine du repère mondial. Si un décalage subsiste dans un environnement, utilisez "
        "ces réglages pour le corriger. Enregistrer conserve les valeurs dans votre profil."
    ),
    "Could not save calibration: {error}": "Échec de l’enregistrement du calibrage : {error}",
    "Saved calibration for {env} to:\n{path}": "Calibrage de {env} enregistré dans :\n{path}",
    # --- Elevation panel ---------------------------------------------------
    "lap position [m]": "position sur le tour [m]",
    "banking [deg]": "dévers [deg]",
    "{name} cannot be drawn: {error}": "Impossible de tracer {name} : {error}",
    "{name} has no lap position, so it has no place on this axis.": (
        "Impossible de placer {name} sur cet axe, car la position sur le tour est absente."
    ),
    "{name} has no height data.": "Aucune donnée d’altitude pour {name}.",
    "Reading the terrain of {name}…": "Lecture du terrain de {name}…",
    "Terrain, surface and banking from {file}.": "Terrain, surface et dévers issus de {file}.",
    "Terrain off: {file} could not be read ({error}).": (
        "Terrain désactivé : lecture de {file} impossible ({error})."
    ),
    "Terrain off: {file} has nothing along {track}.": (
        "Terrain désactivé : {file} ne contient rien le long de {track}."
    ),
    (
        "Terrain off: no SMX mesh of {name} in {folder} (a separate download from lfs.net, "
        "see the manual)."
    ): (
        "Terrain désactivé : aucun maillage SMX de {name} dans {folder} (téléchargement "
        "séparé sur lfs.net, voir le manuel)."
    ),
    "blind crest (less than {metres} m of road in sight)": (
        "crête sans visibilité (moins de {metres} m de piste visibles)"
    ),
    "ground within 25 m of the track": "terrain à moins de 25 m de la piste",
    "asphalt": "asphalte",
    "kerb": "vibreur",
    "run-off": "dégagement",
    "grass": "herbe",
    "banking (right-hand axis)": "dévers (axe droit)",
    # --- Race dashboard panel ----------------------------------------------
    "Fuel": "Carburant",
    "No live data. Waiting for the capture…": "Aucune donnée en direct. En attente de la capture…",
    "race": "course",
    "qualifying": "qualifications",
    "Position": "Position",
    "Current lap": "Tour en cours",
    "Last lap": "Dernier tour",
    "Best lap": "Meilleur tour",
    "Predicted": "Prévision",
    "Δ vs best": "Δ vs record",
    "SPB": "SPB",
    "Avg (stint)": "Moy. (relais)",
    "stint": "relais",
    "clean": "propre",
    "total": "total",
    "Gap ahead": "Écart devant",
    "Gap behind": "Écart derrière",
    "Pace": "Rythme",
    "Trend": "Évolution",
    "No whole laps yet": "Aucun tour complet pour l’instant",
    "Each lap appears here as it ends.": "Chaque tour apparaît ici dès qu’il se termine.",
    "{laps} left": "reste {laps}",
    "Stint {n}": "Relais {n}",
    "Start": "Départ",
    "Follow the newest lap": "Suivre le dernier tour",
    "Reference lap": "Tour de référence",
    "Lap to compare": "Tour à comparer",
    "Another whole lap is needed to compare two.": (
        "Il faut un autre tour complet pour en comparer deux."
    ),
    "Let this engineer see my laps": "Laisser cet ingénieur voir mes tours",
    "The laps of this session as you drive them, to compare two of them. The page cannot save them.": (
        "Les tours de cette session à mesure qu’ils sont bouclés, pour en comparer deux. La page ne peut pas les enregistrer."
    ),
    "Fuel laps left": "Autonomie en tours",
    "Timing": "Chronos",
    "Gaps to rivals": "Écarts avec les rivaux",
    "Fuel / Drive": "Carburant / Pilotage",
    "Race classification": "Classement de course",
    "Avg ({mode})": "Moy. ({mode})",
    "No classification data yet.": "Aucune donnée de classement pour le moment.",
    "Qualifying leaderboard": "Classement des qualifications",
    "Session leaderboard": "Classement de la session",
    "Pos": "Pos",
    "Driver": "Pilote",
    "Last": "Dernier",
    "Best": "Meilleur",
    "practice": "essais",
    "weather {value}": "météo {value}",
    "capture {state} · {n} samples": "capture {state} · {n} échantillons",
    "ARMED": "ARMÉE",
    "off": "désactivée",
    # --- Configure LFS dialog ----------------------------------------------
    "Choose LFS folder…": "Choisir le dossier de LFS…",
    "Choose the folder containing LFS.exe and cfg.txt.": (
        "Choisissez le dossier contenant LFS.exe et cfg.txt."
    ),
    "Automatic": "Automatique",
    "Manual": "Manuel",
    (
        "Close LFS and choose its folder to check cfg.txt. Studio only changes OutSim and "
        "OutGauge after you confirm."
    ): (
        "Fermez LFS et choisissez son dossier pour vérifier cfg.txt. Studio ne modifiera que"
        " les réglages OutSim et OutGauge, après votre confirmation."
    ),
    "Checking cfg.txt…": "Vérification de cfg.txt…",
    "Apply changes": "Appliquer les changements",
    "Undo": "Annuler les changements",
    "Changes to review: {keys}": "Changements à vérifier : {keys}",
    (
        "Apply these settings to cfg.txt? Studio will back up the affected entries outside "
        "the game folder."
    ): (
        "Appliquer ces réglages à cfg.txt ? Studio sauvegardera les entrées concernées en "
        "dehors du dossier du jeu."
    ),
    "Undo the last change to OutSim and OutGauge for this installation?": (
        "Annuler la dernière modification d’OutSim et d’OutGauge pour cette installation ?"
    ),
    "Saving settings…": "Enregistrement des réglages…",
    "Settings saved. You can undo this change with LFS closed.": (
        "Réglages enregistrés. Vous pouvez annuler ce changement lorsque LFS est fermé."
    ),
    "Settings restored.": "Réglages restaurés.",
    "OutSim and OutGauge already match Studio.": (
        "OutSim et OutGauge correspondent déjà aux réglages de Studio."
    ),
    "Check the selected installation. Open LFS once, then close it to create cfg.txt.": (
        "Vérifiez l’installation choisie. Lancez LFS une fois, puis fermez-le pour créer cfg.txt."
    ),
    "The settings changed or contain conflicting entries. Check cfg.txt and try again.": (
        "Les réglages ont changé ou "
        "comportent des entrées "
        "incompatibles. Vérifiez "
        "cfg.txt et réessayez."
    ),
    ("Studio could not access the configuration safely. Close LFS and check file permissions."): (
        "Studio n’a pas pu accéder à la configuration en toute sécurité. Fermez LFS et "
        "vérifiez les autorisations du fichier."
    ),
    "Display mode": "Mode d’affichage",
    "LFS default": "Selon LFS",
    "Windowed": "Fenêtré",
    "Keep the screen mode saved in LFS.": "Conservez le mode d’affichage enregistré dans LFS.",
    "Keep Studio and other windows accessible while driving.": (
        "Gardez accès à Studio et aux autres fenêtres pendant la conduite."
    ),
    "Use the whole screen. Desktop overlays may be hidden in exclusive full screen.": (
        "Utilisez tout l’écran. Le mode plein écran exclusif peut masquer les overlays de bureau."
    ),
    "InSim starts automatically. This button does not start capture or sharing.": (
        "InSim démarre automatiquement. Ce bouton ne lance ni la capture ni le partage."
    ),
    "Start LFS with InSim": "Lancer LFS avec InSim",
    "Driver / Engineer": "Pilote / Ingénieur",
    "Once per installation": "Une fois par installation",
    (
        "Close LFS and back up <code>cfg.txt</code> in its folder. Replace only the "
        "<b>OutSim</b> and <b>OutGauge</b> lines with this block, without duplicates. Save "
        "the file."
    ): (
        "Fermez LFS et faites une copie de sauvegarde de <code>cfg.txt</code> dans le "
        "dossier du jeu. Remplacez uniquement les lignes <b>OutSim</b> et <b>OutGauge</b> "
        "par ce bloc, sans doublons. Enregistrez le fichier."
    ),
    "Copy cfg.txt lines": "Copier les lignes pour cfg.txt",
    "Check copied lines": "Vérifier les lignes copiées",
    (
        "Copy only the OutSim and OutGauge lines from your file, then click here to compare "
        "them with Studio."
    ): (
        "Copiez uniquement les lignes OutSim et OutGauge de votre fichier, puis cliquez ici "
        "pour les comparer aux réglages de Studio."
    ),
    "The copied lines match Studio.": "Les lignes copiées correspondent aux réglages de Studio.",
    "Check these settings for missing, repeated or different values: {keys}": (
        "Des valeurs manquent, sont en double ou diffèrent. Vérifiez ces paramètres : {keys}"
    ),
    "No OutSim or OutGauge lines found. Copy those lines from your file first.": (
        "Aucune ligne OutSim ou OutGauge trouvée. Copiez-les d’abord depuis votre fichier."
    ),
    "Each manual start": "À chaque lancement manuel",
    "In LFS, press T, enter this command in the chat and press Enter.": (
        "Dans LFS, appuyez sur T, saisissez cette commande dans le chat et appuyez sur Entrée."
    ),
    "Copy InSim command": "Copier la commande InSim",
    "Check the connection": "Vérifier la connexion",
    (
        "With capture running, drive in cockpit view. Check wheel data (OutSim), gear and "
        "fuel (OutGauge)."
    ): (
        "Pendant la capture, roulez en vue cockpit. Vérifiez les données des roues (OutSim),"
        " le rapport engagé et le carburant (OutGauge)."
    ),
    "For spectator timing, open Observer and select Spectator. No capture is needed.": (
        "Pour suivre les temps, "
        "ouvrez Observateur et "
        "sélectionnez Spectateur. "
        "Aucune capture n’est "
        "nécessaire."
    ),
    ("If LFS runs on another PC, replace both IP addresses with this PC’s network address."): (
        "Si LFS tourne sur un autre PC, remplacez les deux adresses IP par l’adresse IP de "
        "ce PC sur le réseau."
    ),
    "These ports apply to the next capture.": (
        "Ces ports seront utilisés pour la prochaine capture."
    ),
    "Close": "Fermer",
    "Copied to clipboard.": "Copié dans le presse-papiers.",
    "Clipboard unavailable. Select and copy the text manually.": (
        "Presse-papiers indisponible. Sélectionnez et copiez le texte manuellement."
    ),
    # --- RAF import --------------------------------------------------------
    "Importing {0}…": "Importation de {0}…",
    "Cancel": "Annuler",
    "Import RAF": "Importer un RAF",
    "Reading {0}…": "Lecture de {0}…",
    "Converting {0}…": "Conversion de {0}…",
    "Writing the lap of {0}…": "Écriture du tour de {0}…",
    "No full lap recovered from this RAF.": "Aucun tour complet récupéré dans ce RAF.",
    "Imported {0} lap(s) into {1}.": "{0} tour(s) importé(s) dans {1}.",
    "Failed to read RAF: {0}": "Échec de la lecture du RAF : {0}",
    # --- Channel guide and user manual -------------------------------------
    "Unit": "Unité",
    "What it is &amp; how to read it": "Description &amp; interprétation",
    "Channel &amp; telemetry guide": "Guide des canaux &amp; de la télémétrie",
    (
        "This panel explains, in plain language, how to read every plot and what each channel "
        "measures. No telemetry background required."
    ): (
        "Ce panneau explique en termes simples comment lire chaque graphique et ce que mesure "
        "chaque canal. Aucune connaissance en télémétrie n’est nécessaire."
    ),
    "Key channels and how to read them": "Canaux clés et interprétation",
    "Channels by group": "Canaux par groupe",
    "Channel & telemetry guide": "Guide des canaux & de la télémétrie",
    "User manual": "Manuel d’utilisation",
    "Could not open user manual: {err}": "Impossible d’ouvrir le manuel d’utilisation : {err}",
    ("User manual file not found: reinstalling the application should bring it back."): (
        "Manuel d’utilisation introuvable. Une réinstallation de l’application devrait le rétablir."
    ),
    "Driver focus": "Point de vue du pilote",
    "Engineer focus": "Point de vue de l’ingénieur",
    "How to read it": "Interprétation",
    "Skins…": "Skins…",
    "Request skins": "Demander les skins",
    "Pause the replay in LFS first to avoid a jump in playback.": (
        "Mettez d’abord le replay en pause dans LFS pour éviter un saut de lecture."
    ),
    (
        "LFS will reload the replay at this pause point to request missing skins. Timing and "
        "selections may reset. High-resolution skins may cost LFS credits."
    ): (
        "Pour demander les skins manquantes, LFS rechargera le replay à cet instant. Les "
        "chronos et les sélections peuvent être réinitialisés. Les skins haute résolution "
        "peuvent coûter des crédits LFS."
    ),
    "Skin request sent to LFS.": "Demande de skins envoyée à LFS.",
    "LFS accepted the skin request.": "LFS a accepté la demande de skins.",
    "Skin request failed.": "Échec de la demande de skins.",
    "The camera or alert has changed. Choose again.": (
        "La caméra ou l’alerte a changé. Choisissez à nouveau."
    ),
    ("These controls change the view in LFS. The map and tracked drivers stay independent."): (
        "Ces commandes changent la vue dans LFS. La carte et les pilotes suivis restent "
        "indépendants."
    ),
}
