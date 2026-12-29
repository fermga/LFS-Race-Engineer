"""German translations of the English Studio and Observer interface strings."""

from __future__ import annotations

DE: dict[str, str] = {
    "Choose laps": "Runden wählen",
    "Close the lap list (Esc)": "Rundenliste schließen (Esc)",
    "Pin": "Anheften",
    "Keep the list on the left": "Liste links angeheftet lassen",
    "Find a lap (Ctrl+L)": "Runde suchen (Strg+L)",
    "Click to choose laps (Ctrl+L)": "Klicken, um Runden auszuwählen (Strg+L)",
    "vs L{n} (previous and best)": "ggü. L{n} (Vorrunde und Bestzeit)",
    "Corner time": "Kurvenzeit",
    (
        "Time between the two edges of the numbered band. The time difference graph above the "
        "plots accumulates from the start of the lap."
    ): (
        "Fahrzeit vom Anfang bis zum Ende des nummerierten Abschnitts. Das Zeitdelta über den "
        "Diagrammen zeigt den aufgelaufenen Unterschied seit Rundenbeginn."
    ),
    "Minimum speed": "Min. Tempo",
    "Lowest recorded speed inside this corner.": "Niedrigste gemessene Geschwindigkeit in dieser Kurve.",
    "Full throttle after apex": "Vollgas nach dem Scheitelpunkt",
    "Time with at least one wheel spinning inside this corner.": "Zeit mit mindestens einem durchdrehenden Rad in dieser Kurve.",
    "Exit speed": "Ausgangstempo",
    "Speed at the end of the numbered band, at the same distance on both laps.": (
        "Geschwindigkeit am Ende des nummerierten Bereichs, auf beiden Runden am gleichen "
        "Streckenpunkt."
    ),
    "Braking before apex": "Bremsen vor dem Scheitelpunkt",
    "Entry speed": "Eingangstempo",
    "Speed at the start of the numbered band, at the same distance on both laps.": (
        "Geschwindigkeit am Anfang des nummerierten Bereichs, auf beiden Runden am gleichen "
        "Streckenpunkt."
    ),
    "Time with at least one wheel locked inside this corner.": "Zeit mit mindestens einem blockierenden Rad in dieser Kurve.",
    (
        "Largest suspension travel of either wheel on this axle in the corner, from the 0.5th "
        "to the 99.5th percentile. This does not measure ground clearance."
    ): (
        "Federweg des Rads, das sich auf dieser Achse in der Kurve am weitesten bewegt hat. "
        "Gemessen wird die Spanne vom 0,5. bis zum 99,5. Perzentil. Daraus lässt sich die "
        "Bodenfreiheit nicht ablesen."
    ),
    "Largest absolute body angle inside the corner, regardless of direction.": "Größter Neigungswinkel der Karosserie in der Kurve, unabhängig von der Richtung.",
    "Peak roll": "Max. Wankwinkel",
    "Peak pitch": "Max. Nickwinkel",
    "Slip balance": "Schräglaufbalance",
    (
        "Median front minus rear slip angle within this band. Positive means more front slip, "
        "negative means more rear slip."
    ): (
        "Median der Schräglaufdifferenz in diesem Abschnitt (vorn minus hinten). Positive "
        "Werte bedeuten mehr Schräglauf an der Vorderachse, negative mehr an der Hinterachse."
    ),
    "Largest absolute lateral acceleration recorded in the corner.": "Größter Betrag der Querbeschleunigung in dieser Kurve.",
    ("Time with either wheel of this axle sliding sideways in this corner. Overlap counts once."): (
        "Zeit, in der mindestens ein Rad dieser Achse in der Kurve seitlich rutscht. "
        "Überschneidungen zählen nur einmal."
    ),
    "Largest sector loss": "Größter Sektorverlust",
    "{share} % of the total time lost on this lap": "{share} % des gesamten Zeitverlusts dieser Runde",
    "Matches the best in every sector.": "Bestzeit in jedem Sektor erreicht.",
    "Two flying laps are needed for comparison.": "Für den Vergleich sind zwei fliegende Runden nötig.",
    "Not a flying lap. Excluded from the comparison.": "Keine fliegende Runde. Vom Vergleich ausgeschlossen.",
    "Select a lap in the table.": "Wähle eine Runde in der Tabelle aus.",
    " (baseline)": " (Basis)",
    " (compared)": " (Vergleich)",
    "Largest high-speed share difference": "Größter Unterschied im Schnellbereich",
    "No difference at this precision": "Bei dieser Genauigkeit kein Unterschied",
    "No wheel has data in both laps": "Für kein Rad liegen Daten aus beiden Runden vor",
    "vs best L{n}": "ggü. L{n} (Bestzeit)",
    "vs previous L{n}": "ggü. L{n} (Vorrunde)",
    "2 laps · one interval": "2 Runden · ein Intervall",
    (
        "Choose a lap to compare its time with the fastest eligible lap. The previous lap is "
        "shown only when both laps are consecutive in the same session. A negative gap means "
        "faster."
    ): (
        "Vergleiche eine Runde mit der schnellsten gewerteten Runde. Die Differenz zur "
        "Vorrunde erscheint nur bei direkt aufeinanderfolgenden Runden derselben Sitzung. Ein "
        "negatives Delta bedeutet, dass du schneller warst."
    ),
    "Grip and load": "Grip und Radlast",
    "Slip events": "Schlupfereignisse",
    "Heat and load": "Temperatur und Radlast",
    "Turn-in": "Einlenken",
    "G-G · full lap": "G-G · ganze Runde",
    "Pedal response": "Pedalreaktion",
    "Bias and lockup": "Bremsbalance und Blockieren",
    "Travel and damping": "Federweg und Dämpfung",
    "Attitude and camber": "Fahrzeuglage und Sturz",
    "Gear shifts": "Gangwechsel",
    "Corner exit": "Kurvenausgang",
    "All charts": "Alle Diagramme",
    "Whole lap": "Ganze Runde",
    "Corner {n}": "Kurve {n}",
    "Previous corner": "Vorige Kurve",
    "Next corner": "Nächste Kurve",
    "Manual zoom": "Manueller Zoom",
    "Show or hide the time difference graph.": "Zeitvergleich ein- oder ausblenden.",
    "{name} (saved)": "{name} (gespeichert)",
    "+ Add": "+ Hinzufügen",
    "Solo chart": "Nur dieses Diagramm",
    "Actions": "Aktionen",
    "Assign to X": "X zuweisen",
    "Assign to Y": "Y zuweisen",
    "At cursor": "Am Cursor",
    "Available ({n})": "Verfügbar ({n})",
    "Δ time": "Δ Zeit",
    "Δ speed": "Δ Tempo",
    "Cursor readings": "Cursorwerte",
    "Group channels with matching units on one axis.": "Kanäle mit gleicher Einheit auf einer Achse gruppieren.",
    (
        "Move over a graph or use map playback. Each column shows the nearest sample at this "
        "distance or time. L1 is the reference. Choose a lap to compare without changing the "
        "curves. Values keep their units even on a 0–1 plot. A dash means there is no sample."
    ): (
        "Bewege den Cursor über ein Diagramm oder spiele die Runde auf der Karte ab. Jede "
        "Spalte zeigt den Messwert, der der gewählten Position oder Zeit am nächsten liegt. "
        "L1 ist die Referenz. Du kannst die Vergleichsrunde wechseln, ohne die angezeigten "
        "Verläufe zu ändern. Auch bei einer Skala von 0 bis 1 behalten die Werte ihre "
        "Einheiten. Ein Strich steht für einen fehlenden Messwert."
    ),
    "Name, ID or unit…": "Name, ID oder Einheit…",
    "No matching channels": "Keine passenden Kanäle",
    "Selected": "Ausgewählt",
    "Show or hide the time difference against L1.": "Zeitdifferenz zu L1 ein- oder ausblenden.",
    "Unavailable in these laps": "In diesen Runden nicht verfügbar",
    "Use the last cursor sample instead of the lap mean.": "Letzten Messwert am Cursor anstelle des Rundenmittels verwenden.",
    (
        "The difference from the reference is in percentage points. For example, 62% against "
        "64% gives −2 pp."
    ): (
        "Die Differenz zur Referenz wird in Prozentpunkten angegeben. 62 % gegenüber 64 % "
        "ergeben beispielsweise −2 Pp."
    ),
    "The signed difference is the selected lap minus the reference.": (
        "Die Differenz mit Vorzeichen ergibt sich aus der gewählten Runde minus der Referenz."
    ),
    "Recorded lap": "Aufgezeichnete Runde",
    "Theoretical line": "Theoretische Linie",
    "Theoretical line unavailable for {track}.": "Für {track} ist keine theoretische Linie verfügbar.",
    "Draw a geometric estimate of the line through the circuit. It does not account for the car or the driver. Zoom the map to see where it runs on the road.": "Zeichnet eine geometrische Schätzung der Linie durch die Strecke. Sie berücksichtigt weder das Fahrzeug noch den Fahrer. Vergrößere die Karte, um zu sehen, wo sie auf der Fahrbahn verläuft.",
    "Fit": "Einpassen",
    "Show the entire track": "Gesamte Strecke anzeigen",
    (
        "Solid lines are the selected laps. In lap colours, the highlighted lap sits on top. "
        "The white dashed line is a geometric estimate for the circuit. It does not account "
        "for the car or the driver. Time colours show the local change per 100 m. Zoom with "
        "the wheel or the + and − buttons. Drag to pan. Double-click to fit the track."
    ): (
        "Durchgezogene Linien zeigen die gewählten Runden. Bei Rundenfarben liegt die "
        "hervorgehobene Runde oben. Die weiß gestrichelte Linie ist eine geometrische "
        "Schätzung für die Strecke. Fahrzeug und Fahrer bleiben dabei unberücksichtigt. "
        "Zeitfarben zeigen die lokale Änderung pro 100 m. Zoome mit dem Mausrad oder den "
        "Tasten + und −. Ziehe die Karte zum Verschieben. Ein Doppelklick zeigt die ganze "
        "Strecke."
    ),
    "Select {n} visible": "{n} sichtbare auswählen",
    "Clear selection": "Auswahl aufheben",
    "{n} selected": "{n} ausgewählt",
    ("Click a row to select one capture. Use the boxes or Space to add or remove captures."): (
        "Klicke auf eine Zeile, um eine Aufnahme auszuwählen. Mit den Kästchen oder der "
        "Leertaste kannst du Aufnahmen hinzufügen oder abwählen."
    ),
    "Select 1 visible": "1 sichtbare auswählen",
    "1 selected": "1 ausgewählt",
    "best sum − theoretical": "Beste Summe − theoretisch",
    (
        "The difference between your best sector sum on one lap and the combination of the "
        "fastest sectors across laps. Zero means no time separates them at this precision."
    ): (
        "Differenz zwischen deiner besten Sektorsumme aus einer Runde und der Kombination der "
        "schnellsten Sektoren aller Runden. Null bedeutet, dass bei dieser Genauigkeit kein "
        "Unterschied messbar ist."
    ),
    "pp": "Pp.",
    "Yes": "Ja",
    "No": "Nein",
    "Go to chart": "Zum Diagramm",
    "Best sector sum": "Beste Sektorsumme",
    "Sector sum": "Sektorsumme",
    "equal distances": "gleich lange Abschnitte",
    "Sector times": "Sektorzeiten",
    (
        "The smallest sum of sectors from a single flying lap. Sector times use interpolated "
        "crossings, so the sum can differ from the recorded lap time."
    ): (
        "Kleinste Sektorsumme aus einer einzelnen fliegenden Runde. Die Durchfahrtszeiten "
        "werden interpoliert, daher kann die Summe von der aufgezeichneten Rundenzeit abweichen."
    ),
    (
        "Each difference is in seconds against the best in its column. Select a heading to "
        "sort. The last column adds the sectors of that lap, while the last row combines the "
        "fastest sectors across laps."
    ): (
        "Die Differenzen beziehen sich auf die Bestzeit der jeweiligen Spalte und sind in "
        "Sekunden angegeben. Klicke zum Sortieren auf eine Überschrift. Die letzte Spalte "
        "summiert die Sektoren einer Runde. Die letzte Zeile kombiniert die schnellsten "
        "Sektoren aller Runden."
    ),
    "Gap by sectors {gap} s": "Potenzial laut Sektoren {gap} s",
    "Change per lap": "Änderung pro Runde",
    "Read lap": "Runde ablesen",
    "All laps": "Alle Runden",
    (
        "Choose a lap to see its values beside each chart title. The vertical line marks the "
        "same lap on all charts."
    ): (
        "Wähle eine Runde, um ihre Werte neben jedem Diagrammtitel zu sehen. Die senkrechte "
        "Linie markiert in allen Diagrammen dieselbe Runde."
    ),
    (
        "The dashed line is the best recorded lap. Hollow points are excluded from the average. "
        "Sector totals use interpolated crossing times and may differ slightly."
    ): (
        "Die gestrichelte Linie zeigt die beste aufgezeichnete Runde. Ungefüllte Punkte zählen "
        "nicht zum Mittelwert. Sektorsummen basieren auf interpolierten Durchfahrtszeiten und "
        "können leicht abweichen."
    ),
    "Front left": "Vorn links",
    "Front right": "Vorn rechts",
    "Rear left": "Hinten links",
    "Rear right": "Hinten rechts",
    "Bars": "Balken",
    "Outline": "Umriss",
    "Showing the first two selected laps": "Die ersten beiden gewählten Runden werden angezeigt",
    "High speed": "Schnell",
    "Low speed": "Langsam",
    "Excluded at 0 mm/s": "Bei 0 mm/s ausgeschlossen",
    (
        "Bars compare corners and straights on the same scale. Left means time gained, right "
        "means time lost."
    ): (
        "Die Balken vergleichen Kurven und Geraden im selben Maßstab. Links bedeutet "
        "Zeitgewinn, rechts Zeitverlust."
    ),
    "Captures": "Aufnahmen",
    "Channels": "Kanäle",
    "Track map": "Streckenkarte",
    "Elevation": "Höhenprofil",
    "Workspace: {path}": "Arbeitsbereich: {path}",
    "&File": "&Datei",
    "Open Workspace…": "Arbeitsbereich öffnen…",
    "Open folder…": "Ordner öffnen…",
    "Lap folder": "Rundenordner",
    "Lap folders": "Rundenordner",
    "Lap folders…": "Rundenordner…",
    "See the folders laps are saved in, create others and move laps between them.": (
        "Zeigt die Ordner, in denen Runden gespeichert werden. Du kannst weitere anlegen und Runden verschieben."
    ),
    "Laps are saved here, in folders by circuit, car and stint. Click to see the folders, move laps or choose another place.": (
        "Runden werden hier gespeichert, in Ordnern nach Strecke, Fahrzeug und Stint. Klicke, um die Ordner zu sehen, Runden zu verschieben oder einen anderen Ort zu wählen."
    ),
    "Each lap is saved here as soon as it ends, in the folder of its circuit, its car and the start of its stint, for example:": (
        "Jede Runde wird hier gespeichert, sobald sie endet, im Ordner ihrer Strecke, ihres Fahrzeugs und des Stintbeginns. Zum Beispiel:"
    ),
    "Change…": "Ändern…",
    "Folder": "Ordner",
    "New folder": "Neuer Ordner",
    "New folder…": "Neuer Ordner…",
    "Rename folder": "Ordner umbenennen",
    "Rename…": "Umbenennen…",
    "Name of the folder:": "Name des Ordners:",
    "A folder cannot have that name. These are not allowed:": (
        "Ein Ordner kann nicht so heißen. Nicht erlaubt sind:"
    ),
    "That name is already taken there.": "Dieser Name ist dort schon vergeben.",
    "Show its laps": "Runden anzeigen",
    "Open in Explorer": "Im Explorer öffnen",
    "Move to folder…": "In einen Ordner verschieben…",
    "Show only its folder": "Nur den zugehörigen Ordner anzeigen",
    "Open its folder": "Zugehörigen Ordner öffnen",
    "Move the selected lap here": "Gewählte Runde hierher verschieben",
    "Move the selected laps here": "Gewählte Runden hierher verschieben",
    "Move the {n} selected laps here": "{n} gewählte Runden hierher verschieben",
    "Select laps in the lap list first.": "Wähle zuerst Runden in der Rundenliste.",
    "Files moved: {n}.": "Verschobene Dateien: {n}.",
    "Files not moved: {n}. {why}": "Nicht verschobene Dateien: {n}. {why}",
    "Organise captures": "Aufnahmen ordnen",
    "Organise captures…": "Aufnahmen ordnen…",
    "Organise": "Ordnen",
    "Captures outside the folder of their circuit and car: {n}.": (
        "Aufnahmen außerhalb des Ordners ihrer Strecke und ihres Fahrzeugs: {n}."
    ),
    "Folders without laps left by earlier versions: {n}.": (
        "Ordner ohne Runden aus früheren Versionen: {n}."
    ),
    "They will be removed.": "Sie werden entfernt.",
    "Folder now": "Jetziger Ordner",
    "Goes to": "Ziel",
    "The marked captures go to the folder of their circuit, their car and the start of their stint. Files keep their names and none is replaced. Folders with a name of your own start unmarked.": (
        "Die markierten Aufnahmen kommen in den Ordner ihrer Strecke, ihres Fahrzeugs und ihres Stintbeginns. Die Dateien behalten ihren Namen und keine wird ersetzt. Ordner, die du selbst benannt hast, sind anfangs nicht markiert."
    ),
    "Captures that do not say their car or circuit, and stay: {n}.": (
        "Aufnahmen ohne Angabe von Fahrzeug oder Strecke, die bleiben, wo sie sind: {n}."
    ),
    "Find lap CSVs in this folder and its subfolders. New captures go here too.": (
        "In diesem Ordner und allen Unterordnern nach Runden-CSVs suchen. Neue Aufnahmen werden "
        "ebenfalls hier gespeichert."
    ),
    "No laps match the filter.": "Keine Runde entspricht dem Filter.",
    "No laps found. Open a folder with lap CSVs or start a capture.": (
        "Keine Runden gefunden. Öffne einen Ordner mit Runden-CSVs oder starte eine Aufnahme."
    ),
    "Clear Lap Cache": "Rundencache leeren",
    "Import RAF…": "RAF importieren…",
    (
        "Convert an LFS RAF (Replay Analyser File) into per-lap CSVs inside the current "
        "workspace, ready for comparison."
    ): (
        "Eine Runde aus einer LFS-RAF-Datei (Replay Analyser File) als CSV für den Vergleich "
        "im aktuellen Arbeitsbereich speichern."
    ),
    "&Quit": "&Beenden",
    "&View": "&Ansicht",
    "Reset Layout": "Anordnung zurücksetzen",
    "&Language": "&Sprache",
    "{author} (wuu in LFS, naiqun in CESAV) created LFS Race Engineer, inspired by his experience as a member of the CESAV community and the BRM team.": "{author} (wuu in LFS, naiqun bei CESAV) entwickelte LFS Race Engineer. Die Idee entstand durch seine Erfahrungen in der CESAV-Community und im Team BRM.",
    "LFS Race Engineer is free. If you want to support its development, you can send a donation to one of these addresses.": "LFS Race Engineer ist kostenlos. Wenn du die Entwicklung unterstützen möchtest, kannst du eine Spende an eine dieser Adressen senden.",
    "JaumeAC (BRM) · Test driver and software tester": "JaumeAC (BRM) · Testfahrer und Softwaretester",
    # Studio appearance
    "&Personalization": "&Personalisierung",
    "Skin": "Design",
    "Aurora": "Polarlicht",
    "90s": "90er-Jahre",
    "Single-seater": "Formelwagen",
    "Rally": "Rallye",
    "Emerald": "Smaragd",
    "Neon": "Neon",
    "Graphite": "Graphit",
    "Carbon": "Carbon",
    "Blueprint": "Blaupause",
    "Voltage": "Hochspannung",
    "Dark mode": "Dunkel",
    "Light mode": "Hell",
    "Startup sound": "Startton",
    "Custom image": "Eigenes Bild",
    "No image": "Kein Bild",
    "Choose image…": "Bild auswählen…",
    "Custom skin": "Eigenes Design",
    "Edit custom skin…": "Eigenes Design bearbeiten…",
    "Based on": "Basiert auf",
    "Colours": "Farben",
    "Typefaces": "Schriftarten",
    "Background": "Hintergrund",
    "Panels": "Paneele",
    "Menu bar": "Menüleiste",
    "Accent": "Akzent",
    "Text": "Text",
    "Secondary text": "Sekundärtext",
    "Menu text": "Menütext",
    "Titles": "Überschriften",
    "Figures": "Zahlen",
    "Start again from this design": "Von diesem Design neu beginnen",
    "Open skin file…": "Design-Datei öffnen…",
    "Save skin file…": "Design-Datei speichern…",
    "LFS Race Engineer skin (*.lfsre-skin)": "LFS-Race-Engineer-Design (*.lfsre-skin)",
    "This file is not a skin of LFS Race Engineer.": "Diese Datei ist kein Design von LFS Race Engineer.",
    "The skin could not be saved. Check your storage space and permissions.": "Das Design konnte nicht gespeichert werden. Prüfe Speicherplatz und Berechtigungen.",
    "Low contrast: {first} on {second} ({ratio}:1)": "Geringer Kontrast: {first} auf {second} ({ratio}:1)",
    "Colours with a meaning, such as faster and slower times or warnings, keep their hue. Studio only adjusts how light they are so that they stay readable. The map is never recoloured.": "Farben mit Bedeutung, etwa für schnellere und langsamere Zeiten oder Warnungen, behalten ihren Farbton. Studio passt nur ihre Helligkeit an, damit sie lesbar bleiben. Die Karte wird nie umgefärbt.",
    "Images (*.png *.jpg *.jpeg *.webp)": "Bilder (*.png *.jpg *.jpeg *.webp)",
    "Choose a PNG, JPG or WebP image up to 8 MB and 25 megapixels.": "Wähle ein PNG-, JPG- oder WebP-Bild mit höchstens 8 MB und 25 Megapixeln.",
    "The image could not be saved. Check your storage space and permissions.": "Das Bild konnte nicht gespeichert werden. Prüfe den freien Speicherplatz und die Schreibrechte.",
    "Configure LFS…": "LFS konfigurieren…",
    "Set up OutSim, OutGauge and InSim automatically or follow the manual steps.": (
        "Richte OutSim, OutGauge und InSim automatisch ein oder folge der manuellen Anleitung."
    ),
    "&Help": "&Hilfe",
    "Channel guide…": "Kanalübersicht…",
    (
        "Open the telemetry guide: what each channel measures and how to read it, in plain "
        "language."
    ): (
        "Telemetriehilfe öffnen. Sie erklärt, was jeder Kanal misst und wie du die Werte "
        "interpretierst."
    ),
    "User manual…": "Benutzerhandbuch…",
    "About": "Über",
    "Choose workspace folder": "Ordner für den Arbeitsbereich wählen",
    "Capture folder unavailable": "Aufnahmeordner nicht verfügbar",
    (
        "Could not open the capture folder.\n{path}\n{error}\n\nChoose another folder to continue "
        "or cancel to close LFS Race Engineer."
    ): (
        "Der Aufnahmeordner konnte nicht geöffnet werden.\n{path}\n{error}\n\nWähle einen anderen "
        "Ordner, um fortzufahren, oder brich ab, um LFS Race Engineer zu schließen."
    ),
    "Lap cache cleared: {n} files, {mb:.0f} MB freed.": "Rundencache geleert. {n} Dateien entfernt, {mb:.0f} MB freigegeben.",
    "Import RAF replay-analyser file": "RAF-Datei aus LFS importieren",
    "LFS RAF files (*.raf);;All files (*)": "LFS-RAF-Dateien (*.raf);;Alle Dateien (*)",
    (
        "LFS Race Engineer {version}\nNative dockable analyser built on PySide6 + pyqtgraph."
        "\n\nOn Windows, open Configure LFS… to review and apply the changes to cfg.txt with "
        "LFS closed. Manual steps are also available.\nWhen starting LFS manually, type "
        "/insim {port} in the chat."
    ): (
        "LFS Race Engineer {version}\nNative Analyse mit andockbaren Fenstern auf Basis von "
        "PySide6 + pyqtgraph.\n\nSchließe unter Windows LFS und öffne „LFS konfigurieren…“, um"
        " die Änderungen an cfg.txt zu prüfen und zu übernehmen. Dort findest du auch die "
        "manuelle Anleitung.\nWenn du LFS manuell startest, gib /insim {port} im Chat ein."
    ),
    "Language": "Sprache",
    (
        "Language: {language}. The change takes effect the next time the application starts; "
        "until then the interface stays as it is.\n\nRestart now?"
    ): (
        "Sprache: {language}. Die Umstellung erfolgt beim nächsten Anwendungsstart. Bis dahin "
        "bleibt die Oberfläche unverändert.\n\nJetzt neu starten?"
    ),
    "Unexpected error": "Unerwarteter Fehler",
    (
        "Something went wrong: {error}\n\nThe application will keep running. Details were written "
        "to:\n{path}"
    ): (
        "Ein Fehler ist aufgetreten: {error}\n\nDie Anwendung läuft weiter. Details findest du "
        "hier:\n{path}"
    ),
    "Filter (file, car, track)…": "Filter (Datei, Fahrzeug, Strecke)…",
    "Refresh Captures": "Aufnahmen aktualisieren",
    "Refresh": "Aktualisieren",
    "0 captures": "0 Aufnahmen",
    "{n} captures": "{n} Aufnahmen",
    "reading {n}…": "{n} werden gelesen…",
    "File": "Datei",
    "Type": "Typ",
    "Car": "Fahrzeug",
    "Track": "Strecke",
    "Samples": "Messwerte",
    "Lap (s)": "Runde (s)",
    "Dist (m)": "Distanz (m)",
    "Size (KB)": "Größe (KB)",
    "Session": "Sitzung",
    "Import": "Import",
    "Lap": "Runde",
    "{lap} (partial)": "{lap} (Teilrunde)",
    "{lap} (start)": "{lap} (Start)",
    "Reading this capture…": "Aufnahme wird gelesen…",
    "Session file: everything recorded in one run, not a lap.": "Sitzungsdatei mit allen Daten einer Aufnahme, keine Einzelrunde.",
    "Not a whole lap: left out of averages and trends.": "Unvollständige Runde. Sie zählt nicht für Mittelwerte und Trends.",
    "Lap time reported by LFS.": "Von LFS gemeldete Rundenzeit.",
    "Lap time measured in the file (LFS reported none).": "Aus der Datei ermittelte Rundenzeit (keine Zeit von LFS).",
    "The file has no telemetry samples.": "Die Datei enthält keine Telemetriedaten.",
    "Clear all": "Alle abwählen",
    "Defaults": "Standardwerte",
    "Friction circle": "Reibkreis",
    (
        "Show the channels needed to read a friction-circle / g-g diagram: long+lat "
        "acceleration and per-wheel μ-use."
    ): (
        "Kanäle für den Reibkreis im G-G-Diagramm anzeigen. Dazu gehören Längs- und "
        "Querbeschleunigung sowie die Reibwertausnutzung je Rad."
    ),
    "Load transfer": "Lastverlagerung",
    "Show vertical-load per wheel plus longitudinal / lateral transfer.": "Radlasten und Lastverlagerung in Längs- und Querrichtung anzeigen.",
    "Expand": "Aufklappen",
    "Collapse": "Zuklappen",
    "Saved channel selections. Pick one to apply it.": "Gespeicherte Kombinationen von Kanälen. Wähle eine Voreinstellung aus, um sie anzuwenden.",
    "Save…": "Speichern…",
    "Save the current channel selection as a named preset.": "Aktuelle Kanalauswahl als benannte Voreinstellung speichern.",
    "Delete": "Löschen",
    "Delete the selected preset.": "Gewählte Voreinstellung löschen.",
    "Preset:": "Voreinstellung:",
    "Maximum {n} channels at once — untick one before adding another.": (
        "Höchstens {n} Kanäle gleichzeitig. Wähle erst einen ab, um einen anderen hinzuzufügen."
    ),
    "{n} / {max} channels selected ({hidden} not in this list).": "{n} / {max} Kanäle gewählt ({hidden} fehlen in dieser Liste).",
    "{n} / {max} channels selected.": "{n} / {max} Kanäle gewählt.",
    "(no preset)": "(keine Voreinstellung)",
    "Save preset": "Voreinstellung speichern",
    "Tick at least one channel before saving a preset.": "Wähle mindestens einen Kanal aus, bevor du eine Voreinstellung speicherst.",
    "Save channel preset": "Kanalvoreinstellung speichern",
    "Preset name (e.g. Qualifying, Race start, Brake balance):": "Name der Voreinstellung (z. B. Qualifying, Rennstart, Bremsbalance):",
    "Overwrite preset?": "Voreinstellung überschreiben?",
    "A preset named ‘{name}’ already exists. Overwrite it?": "Es gibt bereits eine Voreinstellung namens „{name}“. Überschreiben?",
    "Delete preset?": "Voreinstellung löschen?",
    "Delete preset ‘{name}’?": "Voreinstellung „{name}“ löschen?",
    "Channel": "Kanal",
    "Units": "Einheiten",
    "Edit chart": "Diagramm bearbeiten",
    "Remove chart": "Diagramm entfernen",
    "Move chart up": "Diagramm nach oben",
    "Move chart down": "Diagramm nach unten",
    "Edit chart…": "Diagramm bearbeiten…",
    "Use “+ Add” to place a chart on this tab.": "Mit „+ Hinzufügen“ fügst du diesem Tab ein Diagramm hinzu.",
    "View": "Ansicht",
    "Save all tabs and charts in this view. The lap files stay separate.": (
        "Alle Tabs und Diagramme dieser Ansicht speichern. Die Rundendateien bleiben separat."
    ),
    "Save this view under another name.": "Diese Ansicht unter einem anderen Namen speichern.",
    "Delete this saved view. Built-in views cannot be deleted.": (
        "Diese gespeicherte Ansicht löschen. Mitgelieferte Ansichten lassen sich nicht löschen."
    ),
    "Enlarge the active chart. Press again to restore the tab.": "Aktives Diagramm vergrößern. Erneut drücken, um den Tab wiederherzustellen.",
    "Zoom and pan all graphs on this tab together.": "Alle Diagramme in diesem Tab gemeinsam zoomen und verschieben.",
    ("Show the whole lap on all graphs in this tab. Double-click a graph to reset its zoom."): (
        "Auf allen Diagrammen in diesem Tab die ganze Runde anzeigen. Ein Doppelklick auf ein "
        "Diagramm setzt dessen Zoom zurück."
    ),
    "Save an image of the active chart with the car, track, laps and lap times.": (
        "Bild des aktiven Diagramms mit Fahrzeug, Strecke, Runden und Rundenzeiten speichern."
    ),
    "Active chart…": "Aktives Diagramm…",
    "Whole tab…": "Ganzer Tab…",
    (
        "Save the active chart as a table with lap names, units and column details. Line graphs "
        "include each visible sample."
    ): (
        "Aktives Diagramm als Tabelle mit Rundennamen, Einheiten und Spaltenangaben speichern. "
        "Liniendiagramme enthalten jeden sichtbaren Messwert."
    ),
    "Active chart · all visible samples…": "Aktives Diagramm · alle sichtbaren Messwerte…",
    "Double-click a tab to rename it. Drag to reorder.": "Tab zum Umbenennen doppelt anklicken. Zum Umsortieren ziehen.",
    "Unsaved view": "Ungespeicherte Ansicht",
    "Delete view": "Ansicht löschen",
    "Export chart as PNG": "Diagramm als PNG exportieren",
    "Export tab as PNG": "Tab als PNG exportieren",
    "Export chart data as CSV": "Diagrammdaten als CSV exportieren",
    "New tab": "Neuer Tab",
    "Tab name": "Tabname",
    "Rename tab": "Tab umbenennen",
    "Rename tab…": "Tab umbenennen…",
    "Close tab": "Tab schließen",
    (
        "Start with the six tabs or choose Blank view. Select a chart and edit it in the "
        "Channels panel. The blue outline marks the active chart for export. Use + Add for "
        "another chart or tab. Save keeps all tabs and charts together so you can reuse them "
        "with other laps."
    ): (
        "Beginne mit den sechs Tabs oder wähle „Leere Ansicht“. Wähle ein Diagramm und "
        "bearbeite es im Bereich „Kanäle“. Der blaue Rahmen markiert das aktive Diagramm für "
        "den Export. Mit „+ Hinzufügen“ erstellst du ein weiteres Diagramm oder einen Tab. "
        "„Speichern“ sichert alle Tabs und Diagramme zusammen, damit du sie für andere Runden "
        "wiederverwenden kannst."
    ),
    "Save view": "Ansicht speichern",
    "View name": "Name der Ansicht",
    "Select a chart to export first.": "Wähle zuerst ein Diagramm für den Export aus.",
    "This tab has nothing to export yet.": "Dieser Tab enthält noch keine exportierbaren Daten.",
    "Load a lap and select channels before exporting.": "Lade vor dem Export eine Runde und wähle Kanäle aus.",
    "Tab": "Tab",
    "A view needs at least one tab.": "Eine Ansicht braucht mindestens einen Tab.",
    "This version cannot display charts of type ‘{kind}’.": "Diese Version kann Diagramme des Typs „{kind}“ nicht anzeigen.",
    "Active chart · one row every {step} m…": "Aktives Diagramm · eine Zeile alle {step} m…",
    "Whole tab · one row every {step} m…": "Ganzer Tab · eine Zeile alle {step} m…",
    "Save changes to ‘{n}’ before switching views?": "Änderungen an „{n}“ vor dem Ansichtswechsel speichern?",
    "Saved view ‘{n}’.": "Ansicht „{n}“ gespeichert.",
    "Delete the saved view ‘{n}’? This cannot be undone.": "Gespeicherte Ansicht „{n}“ löschen? Das lässt sich nicht rückgängig machen.",
    "Deleted view ‘{n}’.": "Ansicht „{n}“ gelöscht.",
    "Save changes to ‘{n}’ before closing?": "Änderungen an „{n}“ vor dem Schließen speichern?",
    "Remove the tab ‘{n}’ from this view?": "Tab „{n}“ aus dieser Ansicht entfernen?",
    "Could not update this chart ({error}).": "Diagramm konnte nicht aktualisiert werden ({error}).",
    "Could not open ‘{file}’ ({err}). The file is unchanged. Showing the standard view.": (
        "„{file}“ konnte nicht geöffnet werden ({err}). Die Datei bleibt unverändert. Die "
        "Standardansicht wird angezeigt."
    ),
    "Tab {n}": "Tab {n}",
    "Choose up to {n} channels per chart.": "Wähle bis zu {n} Kanäle pro Diagramm.",
    "‘{n}’ is reserved for a built-in view. Choose another name.": "„{n}“ ist für eine mitgelieferte Ansicht reserviert. Wähle einen anderen Namen.",
    "A view named ‘{n}’ already exists. Replace it?": "Es gibt bereits eine Ansicht namens „{n}“. Ersetzen?",
    "Could not delete the view ({err}).": "Ansicht konnte nicht gelöscht werden ({err}).",
    "Tab 1": "Tab 1",
    "Could not open the view ({err}).": "Ansicht konnte nicht geöffnet werden ({err}).",
    "Could not update chart ‘{title}’ ({error}).": "Diagramm „{title}“ konnte nicht aktualisiert werden ({error}).",
    "Standard view": "Standardansicht",
    "Blank view": "Leere Ansicht",
    "My charts": "Meine Diagramme",
    "Graph 1": "Diagramm 1",
    "Pedals": "Pedale",
    "Pedal rates": "Pedalgeschwindigkeiten",
    "Overlap and coasting": "Pedalüberlappung und Rollenlassen",
    "Braking with steering input": "Bremsen mit Lenkeinschlag",
    "Contact": "Kontakt",
    "Longitudinal slip": "Längsschlupf",
    "Slip angles": "Schräglaufwinkel",
    "Tyre power loss": "Verlustleistung der Reifen",
    "Tyre air temperature": "Reifenlufttemperatur",
    "Loads": "Radlasten",
    "Load distribution": "Lastverteilung",
    "Axle compression": "Einfederung je Achse",
    "Compression difference": "Einfederungsdifferenz",
    "Front wheel angles": "Vorderradwinkel",
    "Steering torque": "Lenkmoment",
    "Steering rate": "Lenkgeschwindigkeit",
    "Steering reversals": "Lenkrichtungswechsel",
    "Forces": "Kräfte",
    "Longitudinal forces": "Längskräfte",
    "Lateral forces": "Seitenkräfte",
    "Drivetrain": "Antriebsstrang",
    "Wheel rotation": "Winkelgeschwindigkeit der Räder",
    "Indicated and ground speed": "Tacho und tatsächliche Geschwindigkeit",
    "Select X first, then Y in Channels.": "Wähle unter „Kanäle“ zuerst X und dann Y.",
    "Tick channels in the side panel or use the pencil to choose them.": "Markiere die Kanäle in der Seitenleiste oder wähle sie über den Stift aus.",
    "Title": "Titel",
    "Graph": "Liniendiagramm",
    "Bar": "Balken",
    "XY scatter": "XY-Streudiagramm",
    "Overlay traces": "Kurven überlagern",
    "Normalize traces (0–1)": "Kurven normieren (0–1)",
    "X channel": "X-Kanal",
    "Y channel": "Y-Kanal",
    "{n} / {max} selected — over the limit.": "{n} / {max} gewählt – Höchstzahl überschritten.",
    "{n} / {max} selected.": "{n} / {max} gewählt.",
    "An XY scatter needs one channel for each axis.": "Ein XY-Streudiagramm benötigt einen Kanal pro Achse.",
    "Too many channels": "Zu viele Kanäle",
    "lap mean": "Rundenmittel",
    "value at {where}": "Wert bei {where}",
    "The bars follow the cursor of the graphs: move it over a graph.": "Die Balken folgen dem Cursor der Diagramme. Bewege ihn über ein Diagramm.",
    "Overlaid": "Überlagert",
    "Norm.": "Norm.",
    "(no channels)": "(keine Kanäle)",
    "{first} (+{rest} more)": "{first} (+{rest} weitere)",
    "Save": "Speichern",
    "Save as…": "Speichern unter…",
    "X-axis: ": "X-Achse: ",
    "Distance": "Distanz",
    "Time": "Zeit",
    "No laps selected": "Keine Runden ausgewählt",
    "Link X": "X koppeln",
    "Zoom in": "Vergrößern",
    "Zoom out": "Verkleinern",
    "Reset zoom": "Zoom zurücksetzen",
    "Export PNG…": "PNG exportieren…",
    "Export graph as PNG": "Diagramm als PNG exportieren",
    "Export graph data as CSV": "Diagrammdaten als CSV exportieren",
    "No data to export in this view.": "Diese Ansicht enthält keine exportierbaren Daten.",
    "Export CSV…": "CSV exportieren…",
    "Export a table by distance as CSV": "Tabelle nach Distanz als CSV exportieren",
    "A table by distance needs the x-axis set to Distance.": "Stelle die X-Achse auf „Distanz“, um eine Tabelle nach Distanz zu erhalten.",
    "Reference: {lap}": "Referenz: {lap}",
    (
        "The lap the others are compared with. To fix one for this car and track, right-click a "
        "lap in the Captures panel."
    ): (
        "Runde für den Vergleich mit allen anderen. Um eine Referenz für dieses Fahrzeug und "
        "diese Strecke festzulegen, klicke unter „Aufnahmen“ mit der rechten Maustaste auf eine "
        "Runde."
    ),
    "Summary": "Übersicht",
    "Analysis": "Analyse",
    "Included in averages": "Im Mittelwert enthalten",
    "Counts for the best sectors": "Zählt für die besten Sektoren",
    "Corner by corner": "Kurve für Kurve",
    "Distances are measured from the apex. Brackets compare with the reference lap.": (
        "Die Abstände beziehen sich auf den Scheitelpunkt. Die Klammern zeigen den Vergleich "
        "mit der Referenzrunde."
    ),
    (
        "The numbered bands match the corners on the map. Compare entry speed, the lowest speed "
        "and how much speed each lap carries out onto the straight."
    ): (
        "Die nummerierten Abschnitte entsprechen den Kurven auf der Karte. Vergleiche das "
        "Tempo am Kurveneingang, die niedrigste Geschwindigkeit und das Tempo, das du auf die "
        "nächste Gerade mitnimmst."
    ),
    "Throttle and brake": "Gas und Bremse",
    (
        "Read the two pedals together. The space between releasing the brake and picking up the "
        "throttle shows where the car rolls freely. Compare that stretch with the reference."
    ): (
        "Betrachte beide Pedale zusammen. Zwischen dem Lösen der Bremse und dem erneuten "
        "Gasgeben rollt das Fahrzeug frei. Vergleiche die Länge dieser Phase mit der "
        "Referenzrunde."
    ),
    (
        "The trace shows the angle of the steered wheels. Changes of direction within the same "
        "corner can reveal corrections. Compare them with speed and pedal use."
    ): (
        "Der Verlauf zeigt den Einschlag der gelenkten Räder. Richtungswechsel innerhalb "
        "einer Kurve können auf Lenkkorrekturen hindeuten. Vergleiche sie mit Geschwindigkeit "
        "und Pedalstellung."
    ),
    "Corner": "Kurve",
    "In [km/h]": "Ein [km/h]",
    "Lowest [km/h]": "Min. [km/h]",
    "Out [km/h]": "Aus [km/h]",
    "Brakes [m before]": "Bremse [m davor]",
    "Slows [m before]": "Verzögert [m davor]",
    "Of another car only its positions are known: no pedals, steering or gear.": (
        "Von einem anderen Auto sind nur die Positionen bekannt: keine Pedale, Lenkung oder Gang."
    ),
    "Full throttle [m after]": "Vollgas [m danach]",
    "same metre": "gleiche Stelle",
    "{n} m earlier": "{n} m früher",
    "{n} m later": "{n} m später",
    "About {title}": "Info zu {title}",
    "Corner {n} · Brakes {brake} · Full throttle {throttle}": "Kurve {n} · Bremse {brake} · Vollgas {throttle}",
    "The apex is where the bend is tightest. Both laps use the same point.": (
        "Studio verwendet für beide Runden die engste Stelle der Kurve als Scheitelpunkt."
    ),
    "Brakes measures metres before the apex at the first brake input above 2 %.": (
        "„Bremse“ zeigt, wie viele Meter vor dem Scheitelpunkt du das Bremspedal erstmals "
        "um mehr als 2 % des Pedalwegs betätigt hast."
    ),
    (
        "Full throttle measures metres after the apex when the throttle reaches 98 % from "
        "minimum speed onwards. A negative value means before the apex."
    ): (
        "„Vollgas“ zeigt, wie viele Meter nach dem Scheitelpunkt du erstmals wieder "
        "mindestens 98 % Gas gegeben hast. Die Suche beginnt an der Stelle mit der "
        "niedrigsten Geschwindigkeit. Negative Werte liegen vor dem Scheitelpunkt."
    ),
    (
        "Earlier or later in brackets compares your pedal position on the track with the "
        "reference lap. A dash means no point was detected. Speeds show the difference in km/h."
    ): (
        "„Früher“ oder „später“ vergleicht die Stelle der Pedalbetätigung mit der "
        "Referenzrunde. Ein Strich bedeutet, dass kein Punkt erkannt wurde. "
        "Geschwindigkeitsdifferenzen sind in km/h angegeben."
    ),
    (
        "Past the limit lists seconds of locking, wheelspin and sliding by axle. The two axles "
        "can slide together. Reaching the grip limit alone does not count."
    ): (
        "„Über dem Limit“ zeigt pro Achse, wie lange Räder blockiert haben, durchgedreht "
        "haben oder seitlich gerutscht sind. Die Zeiten sind in Sekunden angegeben und können "
        "sich überschneiden. Das bloße Erreichen der Haftgrenze zählt nicht."
    ),
    (
        "Time is the duration of this section. Δ shows time lost (+) or gained (−) against the "
        "reference."
    ): (
        "„Zeit“ ist die Dauer dieses Abschnitts. Δ zeigt Zeitverlust (+) oder Zeitgewinn (−) "
        "gegenüber der Referenz."
    ),
    (
        "At this distance, a positive value means time lost to the reference lap. A negative "
        "value means time gained."
    ): (
        "Ein positiver Wert bedeutet, dass du bis zu diesem Streckenpunkt Zeit gegenüber der "
        "Referenzrunde verloren hast. Ein negativer Wert bedeutet Zeitgewinn."
    ),
    "Past the limit [s]": "Über dem Limit [s]",
    "Δ ref [s]": "Δ Ref. [s]",
    "Straights": "Geraden",
    "lock {seconds}": "Blockieren {seconds}",
    "spin {seconds}": "Durchdrehen {seconds}",
    "front slide {seconds}": "Rutschen vorn {seconds}",
    "rear slide {seconds}": "Rutschen hinten {seconds}",
    ("Click a corner or select it and press Enter or Space to see it on the graphs and map."): (
        "Klicke auf eine Kurve oder wähle sie aus und drücke die Eingabe- oder Leertaste, um "
        "sie in den Diagrammen und auf der Karte zu sehen."
    ),
    "Observer": "Beobachter",
    "Live timing, driver tracking and map in your browser. Read-only by default.": "Live-Zeiten, Fahrerverfolgung und Karte im Browser. Standardmäßig nur Lesezugriff.",
    "Browser access": "Browserzugriff",
    "The observed driver's position and the number of cars in the standings.": "Position des beobachteten Fahrers und Anzahl der Fahrzeuge im Klassement.",
    "The lap of the observed driver. The leader may be on a different lap.": (
        "Runde des beobachteten Fahrers. Der Führende kann sich auf einer anderen Runde befinden."
    ),
    "Last lap and gap to this driver's best lap in this session.": "Letzte Runde und Abstand zur persönlichen Bestzeit dieser Sitzung.",
    "Personal best and gap to the fastest lap of the session.": "Persönliche Bestzeit und Abstand zur schnellsten Runde der Sitzung.",
    "Personal best": "Persönliche Bestzeit",
    "{gap} s to PB": "{gap} s zur pers. Bestzeit",
    "{gap} s to fastest": "{gap} s zur Bestzeit",
    "Enable observer page": "Beobachterseite aktivieren",
    "Spectator": "Zuschauer",
    "Director": "Regie",
    "LFS panel": "LFS-Anzeige",
    "Tyres (F9)": "Reifen (F9)",
    "Damage (F10)": "Schäden (F10)",
    "Cycle": "Wechsel",
    "Off": "Aus",
    "Choose the driver and view shown in LFS and the shared video.": "Wähle Fahrer und Ansicht für LFS und das freigegebene Video.",
    "Auto": "Auto",
    "Chase": "Verfolger",
    "Cockpit": "Cockpit",
    "Camera control unavailable": "Kamerasteuerung nicht verfügbar",
    "Watch": "Ansehen",
    "TV": "TV",
    "Shots": "Fahrten",
    "Front": "Front",
    "Side": "Seite",
    "Low": "Bodennah",
    "Choose captions": "Einblendungen wählen",
    "Battle": "Zweikampf",
    "Captions": "Einblendungen",
    "Show the standings, the driver on camera and its battle over the picture": "Zeigt über dem Bild die Rangliste, den Fahrer im Bild und seinen Zweikampf",
    "Trackside": "Strecke",
    "Skip this camera": "Diese Kamera auslassen",
    "For a camera with something in front of it: it is not used again on this track": "Für eine Kamera, vor der etwas steht: Sie wird auf dieser Strecke nicht mehr verwendet",
    "Use all again": "Alle wieder nutzen",
    "Use again the cameras skipped on this track": "Nutzt die auf dieser Strecke ausgelassenen Kameras wieder",
    "Aerial": "Luftbild",
    "Choose a driver": "Fahrer wählen",
    "Driver ahead": "Vordermann",
    "Driver behind": "Hintermann",
    "On camera": "Im Bild",
    "Waiting for LFS": "Warte auf LFS",
    "Click {button} within five minutes and the video connects by itself. In a page that is already open, enter the code in the {view} panel on Session.": (
        "Klicke innerhalb von fünf Minuten auf „{button}“, dann verbindet sich das Video von selbst. Ist die Seite schon offen, gib den Code unter „Sitzung“ im Bereich „{view}“ ein."
    ),
    "Hide floating controls": "Schwebende Steuerung ausblenden",
    "Share over the Internet": "Über das Internet teilen",
    (
        "Share the link privately. You can authorize two browsers, one at a time. Each has its "
        "own code and a 10-minute window to join."
    ): (
        "Sende den Link privat. Du kannst zwei Browser nacheinander zulassen. Jeder hat einen "
        "eigenen Code und 10 Minuten Zeit für die Verbindung."
    ),
    "Add device": "Gerät hinzufügen",
    "Device 1": "Gerät 1",
    "Device 2": "Gerät 2",
    "Two devices authorized": "Zwei Geräte freigegeben",
    "Waiting for browser": "Warte auf Browser",
    "Open the same link on the other device and request a new code.": "Öffne denselben Link auf dem anderen Gerät und fordere einen neuen Code an.",
    "Guest code": "Gastcode",
    "Authorize": "Freigeben",
    (
        "Your guest clicks Request access and reads you the code. Enter it here and press "
        "Authorize within two minutes."
    ): (
        "Dein Gast klickt auf „Zugriff anfordern“ und nennt dir den Code. Gib ihn hier ein und "
        "klicke innerhalb von zwei Minuten auf „Freigeben“."
    ),
    "Private link for your guest": "Privater Link für deinen Gast",
    "1  ·  Creating your link…": "1  ·  Link wird erstellt…",
    "2  ·  Link ready to share": "2  ·  Link bereit zum Teilen",
    "3  ·  Enter the guest’s six digits here": "3  ·  Sechsstelligen Gastcode hier eingeben",
    "3  ·  Access requested. Enter the code here": "3  ·  Zugriff angefordert. Code hier eingeben",
    "Private connection": "Private Verbindung",
    "Let my guest choose the LFS driver and camera": "Gast darf Fahrer und Kamera in LFS wählen",
    (
        "A guest controls the shared camera. Clear the camera permission on their device to "
        "take back control."
    ): (
        "Ein Gast steuert die gemeinsame Kamera. Entziehe seinem Gerät die Berechtigung zur "
        "Kamerasteuerung, um wieder selbst zu steuern."
    ),
    "Everyone sees the same view. Only one guest can control the camera at a time.": "Alle sehen dieselbe Ansicht. Nur ein Gast kann die Kamera gleichzeitig steuern.",
    "Available when LFS allows spectator cameras and capture is off.": "Verfügbar, wenn LFS Zuschauerkameras zulässt und die Aufnahme aus ist.",
    "Waiting for Cloudflare to publish the address. This can take several minutes.": (
        "Warte auf die Veröffentlichung der Adresse durch Cloudflare. Dies kann mehrere Minuten "
        "dauern."
    ),
    "Connecting to Cloudflare…": "Verbindung zu Cloudflare wird hergestellt…",
    "Waiting for your approval": "Warte auf deine Freigabe",
    "The address is still unavailable. Try Create private link again.": "Die Adresse ist noch nicht verfügbar. Klicke erneut auf „Privaten Link erstellen“.",
    "Invalid or expired code. Check with your guest.": "Code ungültig oder abgelaufen. Frag bei deinem Gast nach.",
    "Include live game video": "Live-Video aus dem Spiel teilen",
    "Up to 1080p at 30 fps, depending on the game window and the connection.": "Bis zu 1080p mit 30 fps, abhängig vom Spielfenster und der Verbindung.",
    "Video requires the Windows video components.": "Video erfordert die Windows-Videokomponenten.",
    "Create private link": "Privaten Link erstellen",
    "Copy private link": "Privaten Link kopieren",
    "Choose cloudflared.exe": "cloudflared.exe wählen",
    "Cloudflare connector (cloudflared.exe cloudflared-windows-amd64.exe)": "Cloudflare-Verbindung (cloudflared.exe cloudflared-windows-amd64.exe)",
    "Get cloudflared": "cloudflared herunterladen",
    "Share timing, the map and driver tracking.": "Zeiten, Karte und Fahrerverfolgung teilen.",
    "Only you direct the camera until you allow it.": (
        "Nur du steuerst die Kamera, bis du es anderen erlaubst."
    ),
    "The first device you authorize gets this permission as soon as LFS allows it. You can revoke it at any time.": (
        "Das erste Gerät, das du freigibst, erhält diese Berechtigung, sobald LFS es zulässt. Du kannst sie jederzeit entziehen."
    ),
    "Invite my engineer before driving": "Ingenieur vor Fahrtbeginn einladen",
    (
        "Your engineer sees fuel, tyres and driver inputs while you drive. Restarting a race "
        "keeps the link active. Closing Studio ends it."
    ): (
        "Während du fährst, sieht dein Ingenieur Tankfüllstand, Reifenzustand sowie "
        "Lenk- und Pedaleingaben. Der Link bleibt bei einem Rennneustart gültig und "
        "verfällt, wenn du Studio schließt."
    ),
    "The guest disconnected. Create a new link to share again.": (
        "Der Gast hat die Verbindung getrennt. Erstelle zum erneuten Teilen einen neuen Link."
    ),
    "Disconnect": "Trennen",
    "Disconnect from Observer? You’ll need the host’s approval to join again.": (
        "Verbindung zum Beobachter trennen? Zum erneuten Beitritt brauchst du die Freigabe des "
        "Gastgebers."
    ),
    "Waiting for the driver": "Warte auf Fahrer",
    "Connection lost. Retrying…": "Verbindung verloren. Neuer Versuch…",
    "Could not disconnect. Try again.": "Trennen fehlgeschlagen. Versuche es erneut.",
    "You’ve disconnected from Observer.": "Du hast die Verbindung zum Beobachter getrennt.",
    (
        "Cloudflare carries the Observer page and data. Direct video shares both public IP "
        "addresses and may be blocked by some networks."
    ): (
        "Cloudflare überträgt die Beobachterseite und die Daten. Bei einer direkten "
        "Videoverbindung sehen Gastgeber und Gast gegenseitig ihre öffentliche IP-Adresse. "
        "Manche Netzwerke blockieren das Video."
    ),
    "Disable local network access before inviting a remote guest.": (
        "Deaktiviere den Zugriff aus dem lokalen Netzwerk, bevor du jemanden über das Internet "
        "einlädst."
    ),
    "Stop local video sharing first.": "Beende zuerst die lokale Videofreigabe.",
    "Choose the latest official cloudflared executable.": "Wähle die aktuelle offizielle Programmdatei von cloudflared.",
    "Creating a temporary link…": "Temporärer Link wird erstellt…",
    "Send the link privately via Discord or Telegram": "Sende den Link als private Nachricht über Discord oder Telegram",
    "This invitation expired. Create a new link.": "Einladung abgelaufen. Erstelle einen neuen Link.",
    "Waiting for the authorized browser…": "Warte auf den freigegebenen Browser…",
    "Video with audio": "Video mit Ton",
    "Video without audio": "Video ohne Ton",
    "Guest connected": "Gast verbunden",
    "Link closed. Create a new invitation to share again.": "Link geschlossen. Erstelle zum erneuten Teilen eine neue Einladung.",
    "Could not create a protected link. Check cloudflared and the connection.": (
        "Geschützter Link konnte nicht erstellt werden. Prüfe cloudflared und die Verbindung."
    ),
    "Sharing stopped. The session, mode or connection changed.": "Freigabe beendet. Sitzung, Modus oder Verbindung haben sich geändert.",
    "Waiting for verified driver telemetry.": "Warte auf bestätigte Fahrertelemetrie.",
    "Select cloudflared on the game PC. Your guest only needs a browser.": (
        "Wähle cloudflared auf dem Spiel-PC aus. Dein Gast braucht nur einen Browser."
    ),
    "The guest can see the game window, including LFS menus and chat.": "Der Gast sieht das Spielfenster einschließlich LFS-Menüs und Chat.",
    (
        "Watch Live for Speed live. Connecting video shares your public IP address with the "
        "host. Timing works without video."
    ): (
        "Verfolge die Sitzung in Live for Speed. Wenn du das Video verbindest, erfährt der "
        "Gastgeber deine öffentliche IP-Adresse. Die Zeitnahme funktioniert auch ohne Video."
    ),
    "Watch live": "Live ansehen",
    (
        "Could not connect directly to the host. Check both networks or try again. Timing "
        "continues."
    ): (
        "Keine direkte Verbindung zum Gastgeber möglich. Prüfe beide Netzwerke oder versuche es "
        "erneut. Die Zeitnahme läuft weiter."
    ),
    "This device is disconnected. Ask the host to invite you again.": "Dieses Gerät ist getrennt. Bitte den Gastgeber um eine neue Einladung.",
    "Video requires a browser with WebRTC. Timing continues.": "Für Video brauchst du einen Browser mit WebRTC. Die Zeitnahme läuft weiter.",
    "The host could not check a public IPv4 address for this browser. Turn off any VPN, proxy or WebRTC blocking, or try another browser or network. Timing continues.": "Der Gastgeber konnte keine öffentliche IPv4-Adresse dieses Browsers prüfen. Schalte VPN, Proxy oder WebRTC-Blocker aus oder versuche es mit einem anderen Browser oder Netzwerk. Die Zeitnahme läuft weiter.",
    "The host's PC found no public address for the video. The host should check for a VPN or a firewall that blocks UDP. Timing continues.": "Der PC des Gastgebers hat keine öffentliche Adresse für das Video gefunden. Der Gastgeber sollte prüfen, ob ein VPN oder eine Firewall UDP blockiert. Die Zeitnahme läuft weiter.",
    "The host's PC could not capture the Live for Speed window. It must be open and not minimized. Timing continues.": "Der PC des Gastgebers konnte das Fenster von Live for Speed nicht aufnehmen. Es muss geöffnet und darf nicht minimiert sein. Die Zeitnahme läuft weiter.",
    "Video did not connect: the host's network uses a different public port for each destination, which direct video rarely gets through. Timing continues.": "Das Video wurde nicht verbunden: Das Netzwerk des Gastgebers nutzt für jedes Ziel einen anderen öffentlichen Port, und da kommt direktes Video selten durch. Die Zeitnahme läuft weiter.",
    "The video connection was lost. Try again. Timing continues.": "Die Videoverbindung ist abgebrochen. Versuche es erneut. Die Zeitnahme läuft weiter.",
    "The host is not sharing audio.": "Der Gastgeber überträgt keinen Ton.",
    "Follow on map": "Auf Karte folgen",
    "Launch LFS for spectating": "LFS als Zuschauer starten",
    "Choose LFS.exe": "LFS.exe wählen",
    "Live sessions and replays. Starts LFS with Studio’s InSim port.": "Live-Sitzungen und Wiederholungen. Startet LFS mit dem InSim-Port von Studio.",
    "Show pedals in LFS": "Pedale in LFS anzeigen",
    "Hide chase mirror": "Spiegel in Verfolgeransicht ausblenden",
    (
        "Studio applies only the selected options available in cfg.txt and restores them when "
        "LFS closes."
    ): (
        "Studio ändert nur die gewählten, in cfg.txt verfügbaren Optionen und stellt sie beim "
        "Schließen von LFS wieder her."
    ),
    "Cockpit and Chase show the pedals. TV and Aerial hide them.": "Cockpit und Verfolgeransicht zeigen die Pedale. TV und Luftbild blenden sie aus.",
    "Cockpit mirrors stay unchanged.": "Die Cockpitspiegel bleiben unverändert.",
    "Restore the pending setting before choosing another LFS installation.": (
        "Stelle die ausstehende Einstellung wieder her, bevor du eine andere LFS-Installation auswählst."
    ),
    "Set the InSim host to this PC first.": "Stelle als InSim-Host zuerst diesen PC ein.",
    "Choose the local LFS.exe file.": "Wähle die lokale Datei LFS.exe.",
    "Studio could not save the LFS path.": "Studio konnte den LFS-Pfad nicht speichern.",
    "Stop capture before launching LFS.": "Beende die Aufnahme, bevor du LFS startest.",
    "Studio could not start the LFS helper.": "Studio konnte das LFS-Hilfsprogramm nicht starten.",
    "Checking for a pending LFS setting restore…": "Prüfe, ob eine LFS-Einstellung wiederhergestellt werden muss…",
    "Select a live session or a replay in LFS.": "Wähle in LFS eine Live-Sitzung oder Wiederholung.",
    "The original LFS setting has been restored.": "Die ursprüngliche LFS-Einstellung wurde wiederhergestellt.",
    "Another Studio helper is already watching LFS.": "Ein anderes Studio-Hilfsprogramm überwacht LFS bereits.",
    "LFS is already open. Close it before using this button.": "LFS ist bereits geöffnet. Schließe es, bevor du diese Schaltfläche verwendest.",
    "Studio could not verify that LFS is closed.": "Studio konnte nicht bestätigen, dass LFS geschlossen ist.",
    "Check the selected LFS.exe and the InSim port.": "Prüfe die gewählte LFS.exe und den InSim-Port.",
    "LFS could not start. Check the selected LFS.exe.": "LFS konnte nicht starten. Prüfe die gewählte LFS.exe.",
    "OutGauge was changed separately. Studio kept the new value.": "OutGauge wurde separat geändert. Studio hat den neuen Wert beibehalten.",
    "Could not restore the LFS setting. Check cfg.txt with LFS closed and retry.": (
        "LFS-Einstellung konnte nicht wiederhergestellt werden. Prüfe cfg.txt bei geschlossenem "
        "LFS und versuche es erneut."
    ),
    "Check the pending setting in cfg.txt before restarting LFS.": "Prüfe vor dem Neustart von LFS die ausstehende Einstellung in cfg.txt.",
    "Driver inputs": "Fahrereingaben",
    (
        "Spectator timing only needs InSim. On Windows, Observer → Launch LFS for spectating "
        "enables it automatically."
    ): (
        "Die Zeitnahme für Zuschauer erfordert nur InSim. Unter Windows aktiviert „Beobachter → "
        "LFS als Zuschauer starten“ InSim automatisch."
    ),
    "Fastest lap": "Schnellste Runde",
    "Pole": "Pole",
    "Ahead of personal best at the last split": "An der letzten Zwischenzeit auf persönlichem Bestzeitkurs",
    "Behind personal best at the last split": "An der letzten Zwischenzeit hinter der persönlichen Bestzeit",
    "Brake": "Bremse",
    "Angle of the front wheels in degrees, with an arrow to the side they turn to. The drawing turns four times as far, so that you see small corrections.": "Winkel der Vorderräder in Grad, mit einem Pfeil zur Einschlagseite. Die Zeichnung dreht sich viermal so weit, damit du kleine Korrekturen siehst.",
    "Monitor": "Monitor",
    "Driver view": "Fahrersicht",
    (
        "Select cockpit view in LFS and choose the game window. Watch live at up to 1080p and "
        "30 fps. Stop video at any time without interrupting telemetry."
    ): (
        "Schalte in LFS auf Cockpit und wähle das Spielfenster. Verfolge das Rennen live mit "
        "bis zu 1080p und 30 fps. Du kannst das Video jederzeit beenden, ohne die Telemetrie zu "
        "unterbrechen."
    ),
    (
        "For local video, click Studio → Observer → Share LFS video on the PC running LFS. Enter the six-digit code shown in Studio here."
    ): (
        "Für Video im lokalen Netz wähle auf dem LFS-PC Studio → Beobachter → LFS-Video teilen. "
        "Gib hier den sechsstelligen Code aus Studio ein."
    ),
    "Video help": "Videohilfe",
    "Video code": "Videocode",
    "One device per code. You have five minutes to connect.": "Ein Gerät pro Code. Du hast fünf Minuten für die Verbindung.",
    "Check the code in Studio. If it has expired, share again for a new one.": (
        "Prüfe den Code in Studio. Falls er abgelaufen ist, teile das Video erneut, um einen "
        "neuen Code zu erhalten."
    ),
    "Already paired. Stop video in Studio and share again to switch devices.": (
        "Bereits gekoppelt. Beende das Video in Studio und teile es erneut, um das Gerät zu "
        "wechseln."
    ),
    "Too many attempts. Wait 30 seconds and check the code in Studio.": "Zu viele Versuche. Warte 30 Sekunden und prüfe den Code in Studio.",
    "Ask your engineer": "Frag deinen Ingenieur",
    "Ask your engineer…": "Deinen Ingenieur fragen…",
    "Connect your own assistant and ask it about your laps and your races.": "Verbinde deinen eigenen Assistenten und frag ihn nach deinen Runden und Rennen.",
    "Engineer's button": "Ingenieur-Schaltfläche",
    "Close (Esc)": "Schließen (Esc)",
    "{name} is asking to read your laps.": "{name} möchte deine Runden lesen.",
    "Allow": "Erlauben",
    "Not now": "Nicht jetzt",
    "Or install the plugin": "Oder installiere das Plugin",
    "Looking for the assistants on this PC…": "Assistenten auf diesem PC werden gesucht…",
    "Your own assistant answers, with your laps in front of it. Which one do you use?": "Es antwortet dein eigener Assistent, mit deinen Runden vor Augen. Welchen benutzt du?",
    "Your own assistant answers, with your laps in front of it. None of these is on this PC yet: {names}. The web page of an assistant cannot read your laps.": "Es antwortet dein eigener Assistent, mit deinen Runden vor Augen. Auf diesem PC ist noch keiner von diesen: {names}. Die Webseite eines Assistenten kann deine Runden nicht lesen.",
    "Its app for Windows, or Codex": "Seine App für Windows oder Codex",
    "Its app for Windows": "Seine App für Windows",
    "In VS Code or in a terminal": "In VS Code oder im Terminal",
    "Google's, with Gemini": "Der von Google, mit Gemini",
    "In VS Code, its app or a terminal": "In VS Code, seiner App oder im Terminal",
    "Cursor, with its new name": "Cursor unter neuem Namen",
    "With models that run on this PC": "Mit Modellen, die auf diesem PC laufen",
    "Another assistant": "Ein anderer Assistent",
    "See how": "So geht es",
    "In use": "Aktiv",
    "It will be able to read your laps and the live session and to open them in Studio, never to change them. What it reads goes to its provider, like what you write to it.": "Er kann dann deine Runden und die laufende Sitzung lesen und sie in Studio öffnen, aber nie ändern. Was er liest, geht an seinen Anbieter, genau wie das, was du ihm schreibst.",
    "The settings of {name} are not as expected. Nothing was changed in them.": "Die Einstellungen von {name} sehen anders aus als erwartet. Es wurde nichts daran geändert.",
    "The settings of {name} could not be saved.": "Die Einstellungen von {name} konnten nicht gespeichert werden.",
    "{name} could not do it: {detail}": "{name} konnte es nicht ausführen: {detail}",
    "If your assistant takes MCP servers, add this one in its settings. Then close it and open it again.": "Wenn dein Assistent MCP-Server unterstützt, trage diesen in seinen Einstellungen ein. Schließe ihn danach und öffne ihn wieder.",
    "Settings for your assistant": "Einstellungen für deinen Assistenten",
    "Copy": "Kopieren",
    "Done": "Fertig",
    "One step left: quit {name} completely, also with a right click on its icon next to the clock if it has one, and open it again.": "Noch ein Schritt: Beende {name} ganz, auch per Rechtsklick auf das Symbol neben der Uhr, falls es eines gibt, und öffne es wieder.",
    "One step left: open a chat in {name}, press the hammer and switch on {entry}.": "Noch ein Schritt: Öffne in {name} einen Chat, klicke auf den Hammer und schalte {entry} ein.",
    "One step left: close your assistant and open it again.": "Noch ein Schritt: Schließe deinen Assistenten und öffne ihn wieder.",
    "{name} no longer has the connection in its settings.": "Die Verbindung steht nicht mehr in den Einstellungen von {name}.",
    "Connect again": "Neu verbinden",
    "It can read all you have recorded, open or not.": "Er kann alles lesen, was du aufgezeichnet hast, ob geöffnet oder nicht.",
    "It can read this session as it goes, and all you have recorded.": "Er kann diese Sitzung live lesen und alles, was du aufgezeichnet hast.",
    "On screen: {lap}": "Auf dem Bildschirm: {lap}",
    "Lap {n}": "Runde {n}",
    "Write your question…": "Schreib deine Frage…",
    "Your question": "Deine Frage",
    "Ask": "Fragen",
    "{name} opens with the question typed, and you send it.": "{name} öffnet sich mit der fertigen Frage, und du schickst sie ab.",
    "The question is copied for you to paste it in {name}.": "Die Frage wird kopiert, damit du sie in {name} einfügen kannst.",
    "The question is copied for you to paste it in your assistant.": "Die Frage wird kopiert, damit du sie in deinen Assistenten einfügen kannst.",
    "{name} is opening with your question. Send it there.": "{name} öffnet sich mit deiner Frage. Schick sie dort ab.",
    "Your question is copied. Paste it in {name}.": "Deine Frage ist kopiert. Füge sie in {name} ein.",
    "Your question is copied. Paste it in your assistant.": "Deine Frage ist kopiert. Füge sie in deinen Assistenten ein.",
    "Last question: {time}.": "Letzte Frage: {time}.",
    "Change assistant": "Assistent wechseln",
    "Where do I lose time?": "Wo verliere ich Zeit?",
    "I have a lap open in LFS Race Engineer. Where do I lose time in it, and what should I do differently?": "Ich habe in LFS Race Engineer eine Runde geöffnet. Wo verliere ich darin Zeit, und was sollte ich anders machen?",
    "Compare it with my best": "Mit meiner besten vergleichen",
    "Compare the lap I have open in LFS Race Engineer with my best one with the same car and track. What changes between them?": "Vergleiche die Runde, die ich in LFS Race Engineer geöffnet habe, mit meiner besten im selben Fahrzeug auf derselben Strecke. Worin unterscheiden sich die beiden?",
    "How is the stint going?": "Wie läuft der Stint?",
    "Look in LFS Race Engineer at the stint of the lap I have open. How do the pace, the tyres and the fuel hold up?": "Sieh dir in LFS Race Engineer den Stint zu der Runde an, die ich geöffnet habe. Wie entwickeln sich Tempo, Reifen und Kraftstoff?",
    "Where can I improve most?": "Wo kann ich am meisten zulegen?",
    "Go over everything I have recorded in LFS Race Engineer. Where can I improve most as a driver?": "Geh alles durch, was ich in LFS Race Engineer aufgezeichnet habe. Wo kann ich beim Fahren am meisten zulegen?",
    "Which corners cost me time?": "Welche Kurven kosten mich Zeit?",
    "Look in LFS Race Engineer at the laps of my last stint. In which corners do I keep losing time, and why?": "Sieh dir in LFS Race Engineer die Runden meines letzten Stints an. In welchen Kurven verliere ich immer wieder Zeit, und warum?",
    "What should I practise?": "Was sollte ich üben?",
    "From what I have recorded in LFS Race Engineer, what should I practise today?": "Was sollte ich heute üben, nach dem, was ich in LFS Race Engineer aufgezeichnet habe?",
    "How am I doing?": "Wie liege ich?",
    "Look in LFS Race Engineer at the session I am driving. How am I doing, and what are the drivers around me doing?": "Sieh dir in LFS Race Engineer die Sitzung an, die ich gerade fahre. Wie liege ich, und was machen die Fahrer um mich herum?",
    "When should I stop?": "Wann soll ich an die Box?",
    "With the live data of LFS Race Engineer, when should I make my pit stop, and what should I change in it?": "Wann soll ich nach den Live-Daten von LFS Race Engineer meinen Boxenstopp machen, und was soll ich dabei ändern?",
    "How fast are the others?": "Wie schnell sind die anderen?",
    "Look in LFS Race Engineer at the pace of the cars ahead of me and behind me in this session. How does it compare with mine?": "Sieh dir in LFS Race Engineer das Tempo der Fahrzeuge vor und hinter mir in dieser Sitzung an. Wie steht es im Vergleich zu meinem?",
    "Connect": "Verbinden",
    "Connected": "Verbunden",
    "Connecting…": "Verbindung wird hergestellt…",
    "Share video": "Video teilen",
    "Share video and audio": "Video und Ton teilen",
    "Stop sharing": "Freigabe beenden",
    "Enter this code on one trusted device to watch live with any audio you included.": (
        "Gib diesen Code auf einem vertrauenswürdigen Gerät ein, um das Livebild und den "
        "gegebenenfalls freigegebenen Spielton zu empfangen."
    ),
    "Video link unavailable. Check the local network and use a new code.": (
        "Videoverbindung nicht verfügbar. Prüfe das lokale Netzwerk und verwende einen neuen Code."
    ),
    (
        "Choose the Live for Speed window. Video stays on this PC until you share it. Live "
        "sessions keep up to three minutes in memory."
    ): (
        "Wähle das Fenster von Live for Speed. Bis zur Freigabe bleibt das Video auf diesem PC. "
        "In Live-Sitzungen werden bis zu drei Minuten zwischengespeichert."
    ),
    "Show LFS window": "LFS-Fenster anzeigen",
    "Stop video": "Video beenden",
    "Share LFS video": "LFS-Video teilen",
    "Stop sharing in the browser before starting another video.": "Beende die Freigabe im Browser, bevor du ein weiteres Video startest.",
    "Video code  {code}": "Videocode  {code}",
    (
        "Open the address above on one device. In the {view} panel on Session, enter the code "
        "and press Connect within five minutes."
    ): (
        "Öffne die obige Adresse auf einem Gerät. Gib unter „Sitzung“ im Bereich „{view}“ den "
        "Code ein und drücke innerhalb von fünf Minuten auf „Verbinden“."
    ),
    "One device paired. To switch devices, stop video and share again.": "Ein Gerät gekoppelt. Beende zum Gerätewechsel das Video und teile es erneut.",
    "If switching windows silences the game, enable “Sound when window is inactive” in the LFS sound options.": "Verstummt das Spiel beim Fensterwechsel, aktiviere in den LFS-Tonoptionen „Sound when window is inactive“.",
    (
        "Choose whether to include audio, then share LFS video to get a one-use code. Timing "
        "works without a code."
    ): (
        "Wähle, ob du Ton übertragen möchtest. Teile dann das LFS-Video, um einen Einmalcode zu "
        "erhalten. Die Zeitnahme funktioniert ohne Code."
    ),
    "Back 10 seconds": "10 Sekunden zurück",
    "Forward 10 seconds": "10 Sekunden vor",
    "Resume playback": "Wiedergabe fortsetzen",
    "Pause playback": "Wiedergabe pausieren",
    "Slow motion": "Zeitlupe",
    "Playback position": "Wiedergabeposition",
    "Delayed": "Zeitversetzt",
    "Playing earlier footage. Return to live to control the LFS camera.": (
        "Zeitversetzte Wiedergabe. Kehre zur Live-Ansicht zurück, um die LFS-Kamera zu steuern."
    ),
    "Live": "Live",
    "Return to live": "Zurück zu Live",
    "Replay the lead-up to this event for {driver}": "Szene vor diesem Ereignis mit {driver} wiedergeben",
    "Focus in LFS": "In LFS zeigen",
    "Permission needed": "Freigabe nötig",
    "To direct from this PC, choose Spectator in Studio with capture stopped and click {button}.": (
        "Um von diesem PC aus Regie zu führen, beende die Aufnahme, wähle in Studio „Zuschauer“ und klicke auf „{button}“."
    ),
    "To direct from this device, tick {permission} in Studio, click {copy} and open that link here.": (
        "Um von diesem Gerät aus Regie zu führen, setze in Studio das Häkchen bei „{permission}“, klicke auf „{copy}“ und öffne den Link hier."
    ),
    "The host can let this device choose the driver and the camera from Studio.": (
        "Der Gastgeber kann diesem Gerät in Studio erlauben, Fahrer und Kamera zu wählen."
    ),
    "Window sharing is unavailable. Try Chrome or Edge on the PC running LFS.": "Fensterfreigabe nicht verfügbar. Versuche es mit Chrome oder Edge auf dem LFS-PC.",
    "No window was shared.": "Kein Fenster freigegeben.",
    "Choose the LFS window instead of a screen or browser tab.": "Wähle das LFS-Fenster anstelle eines Bildschirms oder Browser-Tabs.",
    "Video unavailable. Keep LFS open in windowed mode and try again.": "Video nicht verfügbar. Lass LFS im Fenstermodus geöffnet und versuche es erneut.",
    "Window sharing ended.": "Fensterfreigabe beendet.",
    "Live video only. This browser could not buffer the last three minutes.": (
        "Nur Live-Video. Dieser Browser konnte die letzten drei Minuten nicht zwischenspeichern."
    ),
    "That moment has left the buffer. Back to live.": "Dieser Zeitpunkt liegt außerhalb des Puffers. Zurück zu Live.",
    "LFS did not confirm the change": "LFS hat die Änderung nicht bestätigt",
    "No active alerts": "Keine aktiven Hinweise",
    "Close camera panel": "Kamerasteuerung schließen",
    "First timed lap": "Erste gezeitete Runde",
    "Covering the field": "Rundgang durchs Feld",
    "Battle for P{pos}": "Kampf um P{pos}",
    "Pit lane": "Boxengasse",
    "Allow camera control": "Kamerasteuerung erlauben",
    "Allow next pit stop instructions (F12)": "Anweisungen für den nächsten Boxenstopp erlauben (F12)",
    "Let this engineer manage my pit stops (F12)": "Dieser Ingenieur darf meine Boxenstopps planen (F12)",
    "In a relay race, permission pauses in pit lane and during other drivers' turns.": (
        "Bei einem Rennen mit Fahrerwechsel ruht die Freigabe in der Boxengasse und während "
        "der Stints anderer Fahrer."
    ),
    "Driver swap. Your engineer sees public timing only until you return.": "Fahrerwechsel. Bis zu deiner Rückkehr sieht dein Ingenieur nur öffentliche Zeiten.",
    "Driver change": "Fahrerwechsel",
    "Driver swap · Public timing": "Fahrerwechsel · Öffentliche Zeiten",
    "Tick this before you open the page to manage your next stop on this PC. Share the link only with your engineer. Anyone with the link can send instructions to LFS for your next stop.": (
        "Setze das Häkchen, bevor du die Seite öffnest, um deinen nächsten Boxenstopp auf diesem PC zu planen. Gib den Link nur deinem Ingenieur. Wer ihn hat, kann Anweisungen für deinen nächsten Boxenstopp an LFS senden."
    ),
    "One device at a time. Changes go directly to LFS.": "Immer nur ein Gerät. Bestätigte Anweisungen gehen direkt an LFS.",
    "Copy pit control link": "Link zur Boxensteuerung kopieren",
    "Check the full tank capacity before converting percentages to litres.": "Prüfe das Tankvolumen, bevor du Prozentangaben in Liter umrechnest.",
    "Full tank for {car}: {litres} L": "Tankvolumen für {car}: {litres} L",
    "Copy control link": "Steuerungslink kopieren",
    "Ticked when you open the page on this PC. To direct from another device, share the control link only with someone you trust. Untick to revoke both.": (
        "Wird gesetzt, wenn du die Seite auf diesem PC öffnest. Um von einem anderen Gerät aus Regie zu führen, teile den Steuerungslink nur mit einer Person, der du vertraust. Entferne das Häkchen, um beide Zugänge zu sperren."
    ),
    "To control the camera, enable the Observer page with capture stopped.": (
        "Um die Kamera zu steuern, beende die Aufnahme und aktiviere die Beobachterseite."
    ),
    "Ticked when you open the page on this PC. Guests need separate permission.": (
        "Wird gesetzt, wenn du die Seite auf diesem PC öffnest. Gäste benötigen eine eigene Freigabe."
    ),
    "Cars": "Fahrzeuge",
    "Object": "Objekt",
    "Yellow flag": "Gelbe Flagge",
    "Blue flag": "Blaue Flagge",
    "Spectate in LFS with InSim enabled and capture stopped.": "Schau in LFS mit aktiviertem InSim und gestoppter Aufnahme zu.",
    (
        "Open the interactive camera panel over LFS. Join as a spectator with InSim enabled. No "
        "capture or browser is needed."
    ): (
        "Interaktive Kamerasteuerung über LFS öffnen. Tritt mit aktiviertem InSim als Zuschauer "
        "bei. Du brauchst weder eine Aufnahme noch einen Browser."
    ),
    "Viewing mode": "Beobachtungsmodus",
    "LFS launch options": "LFS-Startoptionen",
    "Video and audio": "Video und Audio",
    "Local permissions": "Lokale Berechtigungen",
    (
        "Enable the Observer page to open it on this PC, share it on your network or "
        "create a private Internet link."
    ): (
        "Aktiviere die Beobachterseite, um sie auf diesem PC zu öffnen, im Netzwerk "
        "zu teilen oder einen privaten Internetlink zu erstellen."
    ),
    "Available when Studio detects you driving in LFS.": (
        "Verfügbar, sobald Studio erkennt, dass du in LFS fährst."
    ),
    "Start capture to enable Race engineer.": (
        "Starte die Aufnahme, um den Modus „Renningenieur“ zu aktivieren."
    ),
    "Race engineer": "Renningenieur",
    (
        "Public timing and tracking for up to four drivers. Works while driving or spectating "
        "in LFS, without starting a capture."
    ): (
        "Öffentliche Zeitnahme und Verfolgung von bis zu vier Fahrern. Funktioniert ohne "
        "Aufnahme, auch wenn du selbst in LFS fährst."
    ),
    (
        "Share your telemetry and optional cockpit video. You can invite your engineer "
        "before you drive."
    ): (
        "Teile deine Telemetrie und auf Wunsch das Cockpitvideo. Du kannst deinen Ingenieur "
        "vor Fahrtbeginn einladen."
    ),
    "Join a session in LFS and enable InSim. No capture is required.": (
        "Tritt in LFS einer Sitzung bei und aktiviere InSim. Eine Aufnahme ist nicht erforderlich."
    ),
    "InSim connected": "InSim verbunden",
    "Waiting for drivers on track.": "Warte auf Fahrer auf der Strecke.",
    "Allow access from my local network": "Zugriff aus meinem lokalen Netzwerk erlauben",
    (
        "If enabled, anyone on your network can view the page without a password. Windows may "
        "ask for permission."
    ): (
        "Damit kann jeder in deinem Netzwerk die Seite ohne Passwort öffnen. Windows fragt "
        "eventuell nach einer Freigabe."
    ),
    "Open in browser": "Im Browser öffnen",
    "Page address": "Seitenadresse",
    "Local network": "Lokales Netzwerk",
    "Copied": "Kopiert",
    "Copy address": "Adresse kopieren",
    "Copy addresses": "Adressen kopieren",
    "No local network address found. The address above works on this computer.": (
        "Keine lokale Netzwerkadresse gefunden. Die obige Adresse funktioniert auf diesem PC."
    ),
    "Inactive": "Inaktiv",
    "Enable the page to follow the session in a browser.": "Aktiviere die Seite, um die Sitzung im Browser zu verfolgen.",
    "Enable InSim in LFS for public timing. To share your telemetry, also start capture. Overlay-only mode works too.": "Aktiviere InSim in LFS für die öffentliche Zeitnahme. Starte zusätzlich die Aufzeichnung, um deine Telemetrie zu teilen. Der reine Overlay-Modus genügt.",
    "Data paused": "Daten pausiert",
    "The browser is showing the last update. Waiting for fresh data.": "Der Browser zeigt den letzten Stand. Warte auf neue Daten.",
    "Available": "Verfügbar",
    "Not served": "Seite inaktiv",
    "Not available: {error}": "Nicht verfügbar: {error}",
    "It opens on this computer only.": "Nur auf diesem PC aufrufbar.",
    "On this computer, use {local}": "Auf diesem PC verwende {local}",
    "Live timing · LFS Race Engineer": "Live-Zeitnahme · LFS Race Engineer",
    "Classification": "Klassement",
    "Click to locate · Right-click to mark": "Klick zum Finden · Rechtsklick zum Markieren",
    "Tap to locate · Hold to mark": "Tippen zum Finden · Halten zum Markieren",
    "Mark as {side}": "Als {side} markieren",
    "Clear {side}": "{side} entfernen",
    "Improving laps": "Auf Bestzeitkurs",
    ("Cumulative time at the latest split compared with the same point on the reference lap."): (
        "Gesamtzeit bis zur letzten Zwischenzeit im Vergleich zur gleichen Stelle der "
        "Referenzrunde."
    ),
    "vs pole": "ggü. Pole",
    "vs PB": "ggü. PB",
    "Highlights only": "Nur Höhepunkte",
    "No highlights in recent events": "Keine Höhepunkte unter den letzten Ereignissen",
    "No events recorded yet": "Noch keine Ereignisse erfasst",
    "Actions unavailable": "Aktionen nicht verfügbar",
    "sets the fastest race lap in {time}": "fährt mit {time} die schnellste Rennrunde",
    "takes provisional pole with {time}": "übernimmt mit {time} die vorläufige Pole",
    "sets the fastest practice time with {time}": "fährt mit {time} die schnellste Trainingszeit",
    "improves their personal best to {time}": "verbessert die persönliche Bestzeit auf {time}",
    "completes a lap in {time}": "beendet eine Runde in {time}",
    "completes S{sector} in {time} s": "fährt S{sector} in {time} s",
    "takes the race lead": "übernimmt die Führung",
    "enters the pit lane": "fährt in die Boxengasse",
    "leaves the pit lane": "verlässt die Boxengasse",
    "records pit stop {number}": "absolviert Boxenstopp {number}",
    "receives a penalty ({penalty})": "erhält eine Strafe ({penalty})",
    "no longer has a listed penalty ({penalty})": "hat keine aktive Strafe mehr ({penalty})",
    "makes contact with another car": "berührt ein anderes Fahrzeug",
    "hits an object": "trifft ein Objekt",
    "makes contact with the wall": "berührt die Mauer",
    "relative speed {speed} km/h": "Relativgeschwindigkeit {speed} km/h",
    "starts repairs in the pits": "beginnt mit Reparaturen an der Box",
    "finishes a pit stop with repairs": "beendet einen Boxenstopp mit Reparaturen",
    "retires from the session": "scheidet aus",
    "goes off course": "kommt von der Strecke ab",
    "receives a blue flag": "sieht die blaue Flagge",
    "is no longer shown a blue flag": "sieht keine blaue Flagge mehr",
    "is marked by a yellow flag": "wird mit einer gelben Flagge markiert",
    "is no longer marked by a yellow flag": "ist nicht mehr mit einer gelben Flagge markiert",
    "takes the chequered flag": "wird abgewinkt",
    "takes the chequered flag in P{pos}": "wird auf P{pos} abgewinkt",
    "Grid P{pos}": "Startplatz P{pos}",
    "Driver tracking": "Fahrerverfolgung",
    "Mark drivers on the map or in {view} to follow them here.": (
        "Markiere Fahrer auf der Karte oder unter {view}, um sie hier zu verfolgen."
    ),
    "Map": "Karte",
    "Drive-through penalty": "Durchfahrtsstrafe",
    "Stop-go penalty": "Stop-and-Go-Strafe",
    "Time penalty {time}": "Zeitstrafe {time}",
    "Followed on map": "Auf der Karte verfolgt",
    "Car contact": "Fahrzeugkontakt",
    "Object hit": "Objekt getroffen",
    "Wall contact": "Mauerkontakt",
    "Light": "Leicht",
    "Moderate": "Mittel",
    "Strong": "Stark",
    "Closing speed {speed} km/h": "Annäherungsgeschwindigkeit {speed} km/h",
    "Off course": "Neben der Strecke",
    "Retired": "Ausgeschieden",
    "front": "vorn",
    "rear": "hinten",
    "front left": "vorn links",
    "front right": "vorn rechts",
    "rear left": "hinten links",
    "rear right": "hinten rechts",
    "minor bodywork": "leichter Karosserieschaden",
    "major bodywork": "schwerer Karosserieschaden",
    "Engine damage": "Motorschaden",
    "Severe engine damage": "Schwerer Motorschaden",
    "Oil pressure warning": "Öldruckwarnung",
    "Battery warning": "Batteriewarnung",
    "Low fuel": "Wenig Kraftstoff",
    "Full map": "Gesamte Karte",
    "Observed driver": "Beobachteter Fahrer",
    "Gap": "Abstand",
    "Interval": "Intervall",
    "Diff.": "Diff.",
    "Pits": "Box",
    "laps": "Runden",
    "Qualifying": "Qualifying",
    "Practice": "Training",
    "Lap {lap} of {total}": "Runde {lap} von {total}",
    "Fastest lap {time} · {who}": "Schnellste Runde {time} · {who}",
    "Pole {time} · {who}": "Pole {time} · {who}",
    "Session best {time} · {who}": "Bestzeit {time} · {who}",
    "live": "live",
    "Replay": "Wiederholung",
    "Paused": "Pausiert",
    "Waiting for the session…": "Warte auf die Sitzung…",
    "Waiting for track or car positions…": "Warte auf Strecke oder Fahrzeugpositionen…",
    "No signal from the application": "Kein Signal von der Anwendung",
    "TRACK CLEAR": "STRECKE FREI",
    "YELLOW FLAG": "GELBE FLAGGE",
    "CHEQUERED FLAG": "ZIELFLAGGE",
    "Ahead": "Davor",
    "Behind": "Dahinter",
    "Leader": "Führender",
    "To leader {gap}": "Zum Führenden {gap}",
    "Session best": "Sitzungsbestzeit",
    "To session best {gap}": "Zur Bestzeit {gap}",
    "Finish ≈ {margin} laps": "Ziel (Runden) ≈ {margin}",
    "Performance": "Leistung",
    "3-lap avg.": "Ø 3 Rd.",
    "Front {change}": "Vorn {change}",
    "Rear {change}": "Hinten {change}",
    "Left {change}": "Links {change}",
    "Right {change}": "Rechts {change}",
    "Strategy": "Strategie",
    "Avg. / lap": "Ø / Runde",
    "Range": "Reichweite",
    "Against the driver's best lap, at this point of the track": "Gegenüber der besten Runde des Fahrers an diesem Streckenpunkt",
    "{change}/lap": "{change}/Rd.",
    "Previous best": "Bisherige Bestzeit",
    "Sectors (s)": "Sektoren (s)",
    "S{n}": "S{n}",
    "Current lap in bright text, previous lap dimmed": "Aktuelle Runde hell, vorige Runde abgedunkelt",
    "This lap": "Diese Runde",
    "against the best": "ggü. Bestzeit",
    "IN THE PITS": "AN DER BOX",
    "FINISHED": "IM ZIEL",
    "First place": "Erster Platz",
    "Second place": "Zweiter Platz",
    "Third place": "Dritter Platz",
    "Other cars": "Weitere Fahrzeuge",
    "Lapped by leader": "Vom Führenden überrundet",
    "Use as the reference lap": "Als Referenzrunde festlegen",
    "Stop using it as the reference lap": "Als Referenzrunde entfernen",
    "Only a whole lap of a known car and track can be one.": (
        "Nur eine vollständige Runde mit bekanntem Fahrzeug und bekannter Strecke kann als "
        "Referenz dienen."
    ),
    "Reference lap for this car and track.": "Referenzrunde für dieses Fahrzeug und diese Strecke.",
    "Lap:": "Runde:",
    "The lap the figures describe.": "Runde, auf die sich die Werte beziehen.",
    "Select a lap in the Captures panel.": "Wähle unter „Aufnahmen“ eine Runde aus.",
    "ref {value}": "Ref. {value}",
    "neutral": "neutral",
    "understeer": "untersteuernd",
    "oversteer": "übersteuernd",
    "Handling balance": "Fahrbalance",
    "At the limit": "Am Limit",
    (
        "Studio uses the LFS lap time when valid. Otherwise it measures the lap from the recording."
    ): (
        "Studio verwendet die Rundenzeit von LFS, wenn sie gültig ist. Sonst ermittelt Studio "
        "die Zeit aus der Aufnahme."
    ),
    (
        "Highest speed over the ground during the lap. Studio uses the speedometer if ground "
        "speed is unavailable."
    ): (
        "Höchste Geschwindigkeit über Grund auf dieser Runde. Ist sie nicht verfügbar, "
        "verwendet Studio die Tachogeschwindigkeit."
    ),
    "Percentage of lap time with the throttle at 98 % or more.": "Anteil der Rundenzeit mit mindestens 98 % Gas.",
    "Percentage of lap time with the brake pedal pressed beyond 2 %.": "Anteil der Rundenzeit mit mehr als 2 % Bremsbetätigung.",
    (
        "Percentage of lap time when at least 95 % of the contact patch of any tyre is sliding (SlipFraction ≥ 0.95). Lock-up, wheelspin and lateral slide alerts require additional conditions."
    ): (
        "Anteil der Rundenzeit, in der bei mindestens einem Reifen 95 % oder mehr der Aufstandsfläche gleiten (SlipFraction ≥ 0,95). Für die Warnungen vor Blockieren, Durchdrehen und seitlichem Rutschen gelten weitere Bedingungen."
    ),
    (
        "Estimated front slip angle minus rear slip angle, using the median from 0.5 g of lateral acceleration in either direction. Studio labels +0.5° and above as understeer, −0.5° and below as oversteer, and the range between them as neutral."
    ): (
        "Median der geschätzten Schräglaufwinkeldifferenz (vorne minus hinten) ab 0,5 g Querbeschleunigung in beiden Richtungen. Studio zeigt ab +0,5° Untersteuern, bei −0,5° oder weniger Übersteuern und dazwischen ein neutrales Verhalten an."
    ),
    (
        "Seconds with at least one wheel turning too slowly for the car’s speed, from 25 km/h. "
        "Even a partial lock-up counts."
    ): (
        "Sekunden, in denen sich bei mindestens 25 km/h ein oder mehrere Räder für das "
        "Fahrzeugtempo zu langsam drehen. Auch teilweises Blockieren zählt."
    ),
    (
        "Seconds with at least one wheel spinning too fast for the car’s speed. If several "
        "wheels spin together, the time counts once."
    ): (
        "Sekunden, in denen sich mindestens ein Rad für das Fahrzeugtempo zu schnell dreht. "
        "Gleichzeitiges Durchdrehen mehrerer Räder zählt nur einmal."
    ),
    (
        "Seconds with at least one tyre sliding sideways past its grip limit while the car is "
        "travelling at 10.8 km/h or more."
    ): (
        "Sekunden, in denen ab 10,8 km/h mindestens ein Reifen über die Haftgrenze hinaus "
        "seitlich rutscht."
    ),
    (
        "The air temperature inside each tyre is averaged over the last two seconds of the lap. "
        "This shows the hottest tyre and its average."
    ): (
        "Studio mittelt die Lufttemperatur in jedem Reifen über die letzten beiden Sekunden "
        "der Runde. Die Anzeige nennt den höchsten Mittelwert und den zugehörigen Reifen."
    ),
    (
        "Seconds with at least one front tyre sliding sideways past its grip limit. If both "
        "slide together, the time counts once."
    ): (
        "Sekunden, in denen mindestens ein Vorderreifen über die Haftgrenze hinaus seitlich "
        "rutscht. Gleichzeitiges Rutschen beider Reifen zählt nur einmal."
    ),
    (
        "Seconds with at least one rear tyre sliding sideways past its grip limit. If both "
        "slide together, the time counts once."
    ): (
        "Sekunden, in denen mindestens ein Hinterreifen über die Haftgrenze hinaus seitlich "
        "rutscht. Gleichzeitiges Rutschen beider Reifen zählt nur einmal."
    ),
    (
        "Lateral acceleration in either direction, in g. The 99th percentile reduces the effect "
        "of isolated spikes."
    ): (
        "Querbeschleunigung in beide Richtungen in g. Das 99. Perzentil verringert den Einfluss "
        "einzelner Spitzen."
    ),
    ("Percentage of lap time with at least 0.5 g of lateral acceleration in either direction."): (
        "Anteil der Rundenzeit mit mindestens 0,5 g Querbeschleunigung nach links oder rechts."
    ),
    (
        "Longitudinal deceleration in g. The 99th percentile reduces the effect of isolated spikes."
    ): ("Längsverzögerung in g. Das 99. Perzentil verringert den Einfluss einzelner Spitzen."),
    (
        "Each time the brake pedal goes above 2 %. Braking already in progress at the start of "
        "the lap counts once."
    ): (
        "Jedes Überschreiten von 2 % Bremsbetätigung. Eine bei Rundenbeginn bereits laufende "
        "Bremsung zählt einmal."
    ),
    (
        "Seconds with at least one front wheel locking up at 25 km/h or more. If both lock "
        "together, the time counts once."
    ): (
        "Sekunden, in denen ab 25 km/h mindestens ein Vorderrad blockiert. Gleichzeitiges "
        "Blockieren beider Räder zählt nur einmal."
    ),
    (
        "Seconds with at least one rear wheel locking up at 25 km/h or more. If both lock "
        "together, the time counts once."
    ): (
        "Sekunden, in denen ab 25 km/h mindestens ein Hinterrad blockiert. Gleichzeitiges "
        "Blockieren beider Räder zählt nur einmal."
    ),
    (
        "Median percentage of the total braking force delivered by the front tyres when the "
        "brake pedal is pressed beyond 30 %."
    ): (
        "Median des prozentualen Anteils der Vorderreifen an der gesamten Bremskraft bei mehr "
        "als 30 % Bremsbetätigung."
    ),
    (
        "Suspension travel in mm at the front wheel that moved the most. The lowest and highest "
        "0.5 % of readings are excluded."
    ): (
        "Federweg in mm für das Vorderrad mit der größten Bewegung. Die niedrigsten und "
        "höchsten 0,5 % der Messwerte bleiben unberücksichtigt."
    ),
    (
        "Suspension travel in mm at the rear wheel that moved the most. The lowest and highest "
        "0.5 % of readings are excluded."
    ): (
        "Federweg in mm für das Hinterrad mit der größten Bewegung. Die niedrigsten und "
        "höchsten 0,5 % der Messwerte bleiben unberücksichtigt."
    ),
    (
        "Degrees of body roll per g of lateral acceleration. The median uses corners in both "
        "directions from 0.5 g."
    ): (
        "Wankwinkel der Karosserie in Grad pro g Querbeschleunigung. Der Median berücksichtigt "
        "Links- und Rechtskurven ab 0,5 g."
    ),
    "Highest engine speed recorded during the lap, in revolutions per minute.": "Höchste auf der Runde gemessene Motordrehzahl in Umdrehungen pro Minute.",
    "Share of lap time with both throttle and brake at 2 % or less, at any speed. The coasting channel requires both pedals below 5 % and a speed above 3 m/s.": "Anteil der Rundenzeit mit Gas und Bremse bei höchstens 2 %, unabhängig vom Tempo. Der Kanal für das Rollen ohne Gas und Bremse erfordert weniger als 5 % an beiden Pedalen und mehr als 3 m/s.",
    (
        "Number of changes from one engaged gear to another. Passing through neutral adds no "
        "extra change."
    ): (
        "Anzahl der Wechsel zwischen zwei eingelegten Gängen. Ein zwischenzeitlicher Leerlauf "
        "zählt nicht als zusätzlicher Wechsel."
    ),
    (
        "Fuel level at the start of the lap minus the level at the end, as a percentage of the "
        "full tank."
    ): ("Kraftstoffstand zu Rundenbeginn minus Stand am Rundenende, in Prozent des Tankvolumens."),
    "Locked": "Blockieren",
    "Wheelspin": "Durchdrehen",
    "Sliding": "Rutschen",
    "Hottest tyre": "Heißester Reifen",
    "Tyre contact patch slip": "Schlupf in der Reifenaufstandsfläche",
    (
        "LFS reports the share of the tyre contact patch that is sliding. A reading of 95% or "
        "more counts towards time at the grip limit. Check the three event charts to see "
        "whether a wheel also locked, spun or slid sideways."
    ): (
        "LFS meldet, welcher Anteil der Reifenaufstandsfläche gleitet. Ab 95 % zählt die Zeit "
        "als Fahrt an der Haftgrenze. In den drei Ereignisdiagrammen siehst du, ob ein Rad "
        "dabei auch blockierte, durchdrehte oder seitlich rutschte."
    ),
    "Locked under braking": "Blockieren beim Bremsen",
    (
        "Each filled lane marks a wheel braking hard enough to turn too slowly for the car’s "
        "speed. Compare the first affected wheel with the brake pedal trace. Simultaneous "
        "events count once in the lap total."
    ): (
        "Eine ausgefüllte Spur bedeutet, dass ein Rad so stark gebremst wird, dass es sich für "
        "das Fahrzeugtempo zu langsam dreht. Vergleiche das zuerst betroffene Rad mit dem "
        "Bremspedalverlauf. Gleichzeitige Ereignisse zählen in der Rundensumme nur einmal."
    ),
    (
        "A filled lane marks a wheel spinning too fast for the car’s speed. Check when it "
        "starts relative to throttle application and how long it lasts on corner exit."
    ): (
        "Eine ausgefüllte Spur zeigt ein Rad, das sich für das Fahrzeugtempo zu schnell dreht. "
        "Achte darauf, wann das Durchdrehen beim Gasgeben einsetzt und wie lange es am "
        "Kurvenausgang anhält."
    ),
    "Sliding sideways": "Seitliches Rutschen",
    (
        "A filled lane marks excessive sideways slip. Compare the front and rear lanes at the "
        "same distance to see which axle starts sliding first."
    ): (
        "Eine ausgefüllte Spur zeigt übermäßigen Seitenschlupf. Vergleiche die vorderen und "
        "hinteren Spuren am selben Streckenpunkt, um zu erkennen, welche Achse zuerst rutscht."
    ),
    "Tyre temperature": "Reifentemperatur",
    (
        "Air temperature inside the four tyres changes gradually. Compare the left and right "
        "tyres of each axle at the same point. The hottest tyre figure above averages the last "
        "two seconds."
    ): (
        "Die Lufttemperatur in den vier Reifen ändert sich allmählich. Vergleiche die linke und "
        "rechte Seite jeder Achse am gleichen Streckenpunkt. Der Wert für den heißesten Reifen "
        "oben ist der Mittelwert der letzten beiden Sekunden."
    ),
    "Load on each tyre": "Radlast je Reifen",
    (
        "The four plots share a scale. Watch where load moves from the rear wheels to the front "
        "under braking, or between sides in a corner. Read it alongside the grip and slip "
        "traces."
    ): (
        "Alle vier Diagramme haben dieselbe Skala. Achte beim Bremsen auf die Lastverlagerung "
        "nach vorn und in Kurven auf die Verlagerung zur Außenseite. Vergleiche die Verläufe "
        "mit Grip und Schlupf."
    ),
    "Balance in corners": "Kurvenbalance",
    "Front sliding": "Rutschen vorn",
    "Rear sliding": "Rutschen hinten",
    "Peak lateral": "Max. Querbeschl.",
    "In corners": "In Kurven",
    "Slip angle balance": "Schräglaufwinkelbalance",
    (
        "Estimated front slip angle minus rear slip angle. Positive values mean more slip at "
        "the front. The lap summary uses the median where lateral acceleration reaches at least "
        "0.5 g in either direction."
    ): (
        "Geschätzter Schräglaufwinkel vorn abzüglich des hinteren Winkels. Positive Werte "
        "bedeuten mehr Schräglauf vorn. Die Rundenübersicht zeigt den Median aller Messwerte ab "
        "0,5 g Querbeschleunigung in beiden Richtungen."
    ),
    "Measured and theoretical rotation": "Gemessene und theoretische Gierrate",
    (
        "Compare the measured and theoretical rates of rotation in the same turn. When both "
        "have the same sign, the line farther from zero represents faster rotation. The "
        "theoretical trace is an estimate based on steering and speed."
    ): (
        "Vergleiche die gemessene Gierrate mit der Schätzung aus Lenkwinkel und "
        "Geschwindigkeit. Bei gleichem Vorzeichen zeigt die weiter von null entfernte Linie, "
        "dass sich das Fahrzeug schneller um die Hochachse dreht."
    ),
    (
        "Compare wheel angle and rotation at the same speed. More steering with little extra "
        "rotation can indicate understeer. Confirm it against front and rear slip."
    ): (
        "Vergleiche Radeinschlag und Drehung bei gleicher Geschwindigkeit. Mehr Lenkeinschlag "
        "bei kaum stärkerer Drehung kann auf Untersteuern hindeuten. Prüfe dazu den Schräglauf "
        "vorn und hinten."
    ),
    "Sideslip of the car": "Schwimmwinkel des Fahrzeugs",
    (
        "This angle measures how far the direction of travel differs from the direction the car "
        "points. Compare its peaks with steering corrections and rear slip."
    ): (
        "Dieser Winkel zeigt, wie stark die Bewegungsrichtung von der Ausrichtung des Fahrzeugs "
        "abweicht. Vergleiche die Spitzen mit Lenkkorrekturen und dem Schräglauf hinten."
    ),
    (
        "Each dot is one sample. Horizontal distance from the centre shows cornering. Vertical "
        "distance shows acceleration or braking. The outline shows the combinations reached on "
        "these laps."
    ): (
        "Jeder Punkt ist eine Messung. Der horizontale Abstand zur Mitte zeigt die "
        "Querbeschleunigung, der vertikale das Beschleunigen oder Bremsen. Der Umriss zeigt die "
        "Kombinationen, die auf diesen Runden erreicht wurden."
    ),
    "Peak braking": "Max. Verzögerung",
    "On the brakes": "Auf der Bremse",
    "Brake applications": "Bremsvorgänge",
    "Front locked": "Blockieren vorn",
    "Rear locked": "Blockieren hinten",
    "Front share of braking": "Bremsanteil vorn",
    (
        "Compare the speed before braking and the minimum in the corner. Use the pedal trace to "
        "separate lifting off the throttle from applying the brakes."
    ): (
        "Vergleiche die Geschwindigkeit vor dem Bremsen mit dem Minimum in der Kurve. Der "
        "Pedalverlauf zeigt, wann du vom Gas gehst und wann du bremst."
    ),
    (
        "Follow the first rise, peak and release. Compare the release with turn-in and check "
        "whether any wheel locks during the same interval."
    ): (
        "Achte auf den ersten Anstieg, den Spitzenwert und das Lösen der Bremse. Vergleiche das "
        "Lösen mit dem Einlenken und prüfe, ob in dieser Phase ein Rad blockiert."
    ),
    "Longitudinal acceleration": "Längsbeschleunigung",
    (
        "Negative values mean slowing down and positive values mean speeding up. The peak "
        "braking tile shows the magnitude as a positive number. Compare the trace with the "
        "pedal to distinguish braking from lifting off."
    ): (
        "Negative Werte bedeuten Verzögerung, positive Beschleunigung. Die Anzeige für die "
        "maximale Verzögerung zeigt den Betrag als positive Zahl. Vergleiche den Verlauf mit "
        "der Pedalstellung, um Bremsen und Gaswegnehmen zu unterscheiden."
    ),
    "Front share of the braking force": "Bremskraftanteil vorn",
    (
        "The measured front braking force is shown as a share of the total. Compare the "
        "straight part of braking with turn-in. The summary uses samples above 30% brake input."
    ): (
        "Die gemessene Bremskraft vorn wird als Anteil der gesamten Bremskraft angezeigt. "
        "Vergleiche das Bremsen auf der Geraden mit dem Einlenken. Die Übersicht berücksichtigt "
        "Messwerte bei mehr als 30 % Bremsbetätigung."
    ),
    "Brake power": "Bremsleistung",
    (
        "Estimated braking power in kW, based on tyre force and speed when the brake pedal "
        "exceeds 5%. Compare peak power and duration at similar entry speeds. This does not "
        "measure brake temperature."
    ): (
        "Bei mehr als 5 % Bremspedalweg schätzt Studio die Bremsleistung in kW aus der "
        "resultierenden Bremskraft aller Reifen in Längsrichtung und der Geschwindigkeit. "
        "Vergleiche Höhe und Dauer der Spitzen bei ähnlichem Eingangstempo. Die "
        "Bremstemperatur lässt sich daraus nicht ablesen."
    ),
    "Front travel used": "Federweg vorn",
    "Rear travel used": "Federweg hinten",
    "Roll per g": "Wankwinkel pro g",
    "Suspension travel": "Federweg",
    (
        "Compare each wheel’s compression through the same corner. Repeated flat peaks can "
        "indicate restricted travel. Check damper speed and tyre load before drawing "
        "conclusions."
    ): (
        "Vergleiche die Einfederung jedes Rads in derselben Kurve. Wiederholt abgeflachte "
        "Spitzen können auf begrenzten Federweg hindeuten. Prüfe dazu auch "
        "Dämpfergeschwindigkeit und Radlast."
    ),
    "Damper speed": "Dämpfergeschwindigkeit",
    (
        "Positive values indicate compression and negative values rebound. A short spike at one "
        "wheel may coincide with a kerb. Compare with the travel trace at that distance."
    ): (
        "Positive Werte bedeuten Einfedern, negative Ausfedern. Eine kurze Spitze an einem "
        "Rad kann beim Überfahren eines Kerbs entstehen. Vergleiche sie mit dem Federweg an "
        "dieser Stelle."
    ),
    "Roll and pitch of the body": "Wanken und Nicken der Karosserie",
    (
        "Roll describes side-to-side lean and pitch describes front-to-rear tilt. Compare roll "
        "with changes of direction and pitch with braking and acceleration."
    ): (
        "Wanken bezeichnet die seitliche Neigung, Nicken die Neigung nach vorn oder hinten. "
        "Vergleiche Wanken mit Richtungswechseln und Nicken mit Bremsen und Beschleunigen."
    ),
    "Camber to the road": "Sturz zur Fahrbahn",
    (
        "This is the angle of each wheel relative to the road as the car moves. Compare the "
        "outside wheels under similar load in left and right turns."
    ): (
        "Sturz jedes Rads relativ zur Fahrbahn während der Fahrt. Vergleiche bei ähnlicher "
        "Last die kurvenäußeren Räder in Links- und Rechtskurven."
    ),
    "Highest revs": "Max. Drehzahl",
    "At full throttle": "Vollgas",
    "On neither pedal": "Beide Pedale frei",
    "Gear changes": "Gangwechsel",
    "Fuel used": "Verbrauch",
    (
        "Read speed from the exit of a corner to the next braking point. Compare with throttle, "
        "revs and gear to see where the speed difference starts."
    ): (
        "Verfolge die Geschwindigkeit vom Kurvenausgang bis zum nächsten Bremspunkt. Vergleiche "
        "sie mit Gasstellung, Drehzahl und Gang, um zu erkennen, wo der "
        "Geschwindigkeitsunterschied entsteht."
    ),
    "Revs": "Drehzahl",
    (
        "Compare the revs before and after each shift. Check the gear trace to distinguish a "
        "shift from a lift or a change in wheelspin."
    ): (
        "Vergleiche die Drehzahl vor und nach jedem Schaltvorgang. Prüfe am Gangverlauf, ob "
        "eine Drehzahländerung mit einem Gangwechsel zusammenfällt. Prüfe andernfalls, ob du "
        "vom Gas gegangen bist oder sich der Antriebsschlupf geändert hat."
    ),
    (
        "Each step is a gear change. Zero is neutral and −1 is reverse. Compare the shift "
        "positions with speed and revs on both laps."
    ): (
        "Jede Stufe zeigt einen Gangwechsel. Null steht für Leerlauf, −1 für den Rückwärtsgang. "
        "Vergleiche die Schaltpunkte beider Runden mit Geschwindigkeit und Drehzahl."
    ),
    (
        "Compare the first application and the point where you reach full throttle. Check "
        "wheelspin alongside the throttle trace on corner exit."
    ): (
        "Vergleiche, wo du zuerst Gas gibst und wo du Vollgas erreichst. Prüfe am "
        "Kurvenausgang, ob die Räder beim Gasgeben durchdrehen."
    ),
    "telemetry export": "Telemetrieexport",
    "Title: {title}": "Titel: {title}",
    "Content: {content}": "Inhalt: {content}",
    "Car: {car}": "Fahrzeug: {car}",
    "Track: {track}": "Strecke: {track}",
    "Laps:": "Runden:",
    "Columns:": "Spalten:",
    "Notes:": "Hinweise:",
    "lap": "Runde",
    "name of the lap, as listed above": "Name der Runde wie oben aufgeführt",
    "reference lap": "Referenzrunde",
    "lap time {time}": "Rundenzeit {time}",
    "starts from the grid": "stehender Start",
    "not a complete lap": "unvollständige Runde",
    "whole lap": "ganze Runde",
    "from {lo} to {hi} {unit}": "von {lo} bis {hi} {unit}",
    "X axis: distance on the lap in metres, 0 at the finish line": "X-Achse: Rundendistanz in Metern, 0 an der Ziellinie",
    "X axis: time in seconds from the first sample of the file": "X-Achse: Zeit in Sekunden seit dem ersten Messwert der Datei",
    "position on the lap, metres from the finish line": "Position auf der Runde in Metern ab der Ziellinie",
    "seconds from the first sample of the file": "Sekunden seit dem ersten Messwert der Datei",
    "where the step of {step} m starts on the lap, metres from the finish line": "Beginn des {step} m langen Abschnitts auf der Runde in Metern ab der Ziellinie",
    "Lap clock [s]": "Rundenzeit [s]",
    "seconds since the finish line when the car enters the step": "bei Abschnittsbeginn verstrichene Sekunden seit der letzten Zieldurchfahrt",
    (
        "time lost (+) or gained (-) to the reference lap up to this position; where it rises "
        "the lap is losing time, where it falls it is gaining"
    ): (
        "Zeitverlust (+) oder Zeitgewinn (-) gegenüber der Referenzrunde bis zu dieser Stelle. "
        "Steigt die Kurve, geht Zeit verloren. Fällt sie, wird Zeit gewonnen."
    ),
    "1 = yes, 0 = no": "1 = ja, 0 = nein",
    "(capture column: {column})": "(Aufnahmespalte: {column})",
    "(capture column: {column}, stored in {unit})": "(Aufnahmespalte: {column}, gespeichert in {unit})",
    "every sample of the stretch in view, one row per sample and lap": "jeder Messwert im sichtbaren Abschnitt, eine Zeile pro Messwert und Runde",
    "every sample of the laps as a point, one row per sample and lap": "jeder Messwert der Runden als Punkt, eine Zeile pro Messwert und Runde",
    "the mean of each channel over the lap, one row per lap": "Mittelwert jedes Kanals über die Runde, eine Zeile pro Runde",
    "the value of each channel at {where}, one row per lap": "Wert jedes Kanals bei {where}, eine Zeile pro Runde",
    (
        "one row for every {step} m of each lap: the mean of each channel over the step, the "
        "lap clock and the time lost or gained to the reference lap"
    ): (
        "eine Zeile pro {step} m jeder Runde mit dem Mittelwert jedes Kanals im Abschnitt, der "
        "laufenden Rundenzeit und dem Zeitverlust oder -gewinn gegenüber der Referenzrunde"
    ),
    (
        "A yes/no column is 1 when it was on at any moment of the step; a gear is the one "
        "engaged at the end of the step."
    ): (
        "Eine Ja/Nein-Spalte enthält eine 1, wenn das Signal im Abschnitt mindestens einmal "
        "aktiv war. Beim Gang zählt der letzte verfügbare Wert im Abschnitt."
    ),
    (
        "Values are in the units shown, not in those of the capture file; the capture column of "
        "each is named above."
    ): (
        "Die Werte verwenden die angezeigten Einheiten anstelle der Einheiten der "
        "Aufnahmedatei. Die jeweilige Aufnahmespalte ist oben angegeben."
    ),
    "FL, FR, RL, RR: front left, front right, rear left and rear right wheel.": "FL, FR, RL, RR: Rad vorn links, vorn rechts, hinten links und hinten rechts.",
    "An empty cell is a sample without that value.": "Eine leere Zelle bedeutet, dass dieser Wert in der Messung fehlt.",
    ("The reference lap is the first lap of the selection; deltas are measured against it."): (
        "Die erste Runde der Auswahl ist die Referenzrunde. Alle Deltas beziehen sich darauf."
    ),
    (
        "A graph of one channel draws each lap in its colour; a graph shared by several "
        "channels gives each channel a colour and each lap a line style."
    ): (
        "Bei einem einzelnen Kanal hat jede Runde ihre eigene Farbe. Bei mehreren Kanälen hat "
        "jeder Kanal eine eigene Farbe und jede Runde einen eigenen Linienstil."
    ),
    "Dotted vertical lines: the splits of LFS.": "Gepunktete senkrechte Linien markieren die Zwischenzeiten von LFS.",
    "Strips: one lane per lap, in the colour of the lap, filled where it is on.": (
        "Streifen zeigen pro Runde eine Spur in der Rundenfarbe. Sie ist dort gefüllt, wo der "
        "Wert aktiv ist."
    ),
    "above zero the lap is behind the reference lap, below zero ahead": "über null liegt die Runde hinter der Referenzrunde, unter null davor",
    "{n} (copy)": "{n} (Kopie)",
    "Failed to save: {err}": "Speichern fehlgeschlagen: {err}",
    "Telemetry channels": "Telemetriekanäle",
    "Export": "Export",
    "PNG image (*.png)": "PNG-Bild (*.png)",
    "Exported ‘{title}’ to {path}.": "„{title}“ nach {path} exportiert.",
    "Could not write {path}.": "{path} konnte nicht geschrieben werden.",
    "CSV file (*.csv)": "CSV-Datei (*.csv)",
    "New graph": "Neues Liniendiagramm",
    "New bars": "Neues Balkendiagramm",
    "Loading {n} of {total} lap(s)…": "Lade Runde {n} von {total}…",
    "Failed to load {name}: {error}": "{name} konnte nicht geladen werden: {error}",
    "{n} lap(s)": "Runden: {n}",
    "{n} of {total} lap(s) loaded": "{n} von {total} Runden geladen",
    "Throttle + Brake": "Gas + Bremse",
    "Steering": "Lenkung",
    "Speed": "Geschwindigkeit",
    "Clutch": "Kupplung",
    "Tyres": "Reifen",
    "Suspension": "Federung",
    "Damper velocity (4 wheels)": "Dämpfergeschwindigkeit (4 Räder)",
    "Brakes": "Bremsen",
    "Brake pedal": "Bremspedal",
    "G-G diagram": "G-G-Diagramm",
    "Engine": "Motor",
    "RPM": "RPM",
    "Gear": "Gang",
    "Throttle": "Gas",
    "normalized 0–1": "normiert 0–1",
    "(mixed)": "(gemischt)",
    "Δt vs ref [s]": "Δt ggü. Ref. [s]",
    "theoretical best (best sectors)": "theoretische Bestzeit (beste Sektoren)",
    "Distance [m]": "Distanz [m]",
    "Time [s]": "Zeit [s]",
    (
        "Lap colours apply to lanes with a single channel. Lanes shared by several channels use "
        "one colour per channel and the line style shown here for each lap."
    ): (
        "Rundenfarben gelten für Spuren mit nur einem Kanal. Bei mehreren Kanälen hat jeder "
        "Kanal eine eigene Farbe und jede Runde den hier gezeigten Linienstil."
    ),
    " (ref)": " (Ref.)",
    "<i>no data</i>": "<i>keine Daten</i>",
    "Rebound": "Zugstufe",
    "Bump": "Druckstufe",
    "Mean ({unit})": "Mittelwert ({unit})",
    "% of samples": "% der Messwerte",
    "damper speed ({unit})": "Dämpfergeschwindigkeit ({unit})",
    "high rebound": "Zug schnell",
    "low": "langsam",
    "high bump": "Druck schnell",
    "Low-speed boundary: ": "Grenze für langsame Bewegung: ",
    "No lap loaded.": "Keine Runde geladen.",
    "Loading {name}…": "{name} wird geladen…",
    "{name} — missing damper data for: {wheels}": "{name} – Dämpferdaten fehlen für: {wheels}",
    "B could not be loaded: {name} ({error})": "B konnte nicht geladen werden: {name} ({error})",
    "InSim splits": "InSim-Zwischenzeiten",
    "{secs} sectors ({src})": "{secs} Sektoren ({src})",
    "Not counted for the best sectors (not flying laps): {laps}": "Für die besten Sektoren nicht gewertet (keine fliegenden Runden): {laps}",
    "Not shown (no complete set of sector times): {laps}": "Nicht angezeigt (unvollständige Sektorzeiten): {laps}",
    "Select two or more laps to see where each one loses time.": "Wähle mindestens zwei Runden, um zu sehen, wo jede Runde Zeit verliert.",
    "No laps selected.": "Keine Runden ausgewählt.",
    "Sectors unavailable (no usable distance/time data).": "Sektoren nicht verfügbar (keine verwertbaren Distanz- oder Zeitdaten).",
    "sum of the best sectors": "Summe der besten Sektoren",
    "Time to find": "Zeitpotenzial",
    "Best S{n}": "Bestzeit S{n}",
    "Lap time": "Rundenzeit",
    "{name}: not a flying lap, its sectors do not count for the best": "{name}: keine fliegende Runde. Ihre Sektorzeiten zählen nicht für die Bestzeit.",
    "Time lost to the best of each sector ({unit})": "Zeitverlust zur jeweiligen Sektorbestzeit ({unit})",
    "outline: a lap that does not count for the best": "Umriss kennzeichnet eine Runde, die nicht für die Bestzeit zählt",
    "best": "Bestzeit",
    "… and {n} more lap(s) that could not be loaded.": "… und {n} weitere Runden, die nicht geladen werden konnten.",
    "Loading {n} lap(s)…": "Runden werden geladen ({n})…",
    "Laps": "Runden",
    "Mean lap": "Ø Runde",
    "over {n} lap(s)": "über {n} Runden",
    "Theoretical best": "Theor. Bestzeit",
    "Counts all loaded laps, including those left out of the averages.": "Zählt alle geladenen Runden, auch die vom Mittelwert ausgeschlossenen.",
    "Your fastest valid lap. The number after L identifies the lap.": "Deine schnellste gültige Runde. Die Zahl nach L gibt die Runde an.",
    (
        "Average time of your valid flying laps. It excludes standing starts, incomplete laps "
        "and laps into and out of the pits."
    ): (
        "Mittlere Zeit deiner gültigen fliegenden Runden. Stehende Starts, unvollständige "
        "Runden sowie Runden mit Boxenein- oder -ausfahrt zählen nicht."
    ),
    (
        "The standard deviation measures how much your lap times vary around the average. A "
        "smaller value means a steadier pace."
    ): (
        "Die Standardabweichung zeigt, wie stark deine Rundenzeiten um den Mittelwert streuen. "
        "Je kleiner der Wert, desto gleichmäßiger dein Tempo."
    ),
    "Adds up your fastest valid sectors, even if you set them on different laps.": (
        "Summiert deine schnellsten gültigen Sektoren, auch wenn sie aus verschiedenen Runden "
        "stammen."
    ),
    (
        "Estimates how your lap time changes each lap. Positive values mean you are getting "
        "slower and negative values mean you are getting faster."
    ): (
        "Schätzt, wie sich deine Zeit von Runde zu Runde verändert. Bei positiven Werten wirst "
        "du langsamer, bei negativen schneller."
    ),
    (
        "Average percentage of a full tank used per valid lap. Laps with a refuelling stop are "
        "excluded."
    ): (
        "Durchschnittlicher Verbrauch pro gültiger Runde in Prozent des Tankvolumens. Runden "
        "mit Tankstopp zählen nicht."
    ),
    (
        "Estimates how many more laps you could drive at your average consumption, using the "
        "last fuel reading from a valid lap."
    ): (
        "Schätzt, wie viele Runden du mit deinem Durchschnittsverbrauch noch fahren kannst. "
        "Grundlage ist der letzte Tankfüllstand aus einer gültigen Runde."
    ),
    ("Highest speed recorded across all displayed laps. The number after L identifies the lap."): (
        "Höchste Geschwindigkeit aller angezeigten Runden. Die Zahl nach L gibt die Runde an."
    ),
    "Acceleration or braking, whichever is stronger, in g. The 99th percentile reduces the effect of isolated spikes.": "Beschleunigung oder Verzögerung in g, je nachdem, welche stärker ist. Das 99. Perzentil verringert den Einfluss einzelner Spitzen.",
    "Fastest valid time in sector {n}. The number after L identifies the lap.": "Schnellste gültige Zeit in Sektor {n}. Die Zahl nach L gibt die Runde an.",
    "Each point shows the percentage of fuel left in the tank at the end of that lap.": "Jeder Punkt zeigt den Tankfüllstand in Prozent am Ende der jeweiligen Runde.",
    (
        "Each bar shows the percentage of a full tank used on that lap. Laps with a refuelling "
        "stop have no bar."
    ): (
        "Jeder Balken zeigt den Rundenverbrauch in Prozent des Tankvolumens. Runden mit "
        "Tankstopp haben keinen Balken."
    ),
    "Each line shows the last recorded air temperature inside one tyre on each lap.": "Jede Linie zeigt für einen Reifen die letzte gemessene Lufttemperatur jeder Runde.",
    (
        "Highest vertical force on each wheel per lap. A peak can coincide with a bump or a "
        "kerb strike."
    ): (
        "Höchste Vertikalkraft an jedem Rad pro Runde. Eine Spitze kann beim Überfahren einer "
        "Bodenwelle oder eines Kerbs entstehen."
    ),
    (
        "About 5% of each wheel’s readings exceed this level of grip use on a lap. The line at "
        "1.0 marks the estimated limit."
    ): (
        "Etwa 5 % der Messwerte des jeweiligen Rads liegen auf dieser Runde über der "
        "angezeigten Reibwertausnutzung. Die Linie bei 1,0 markiert die geschätzte "
        "Haftgrenze."
    ),
    "The grip each tyre kept in hand on average over the lap: the share of its contact patch that did not slide, as LFS reports it. A tyre that was worked harder reads lower.": "Der Grip, den jeder Reifen im Mittel der Runde übrig hatte: der Anteil seiner Aufstandsfläche, der nicht rutschte, wie LFS ihn meldet. Ein stärker beanspruchter Reifen zeigt einen niedrigeren Wert.",
    (
        "Shows how fast each damper moves during a lap. The root mean square (RMS) gives more "
        "weight to fast movements."
    ): (
        "Zeigt, wie schnell sich jeder Dämpfer während einer Runde bewegt. Das quadratische "
        "Mittel (RMS) gewichtet schnelle Bewegungen stärker."
    ),
    (
        "Each bar compares a sector time with the fastest valid time for that sector. Outlines "
        "mark laps that cannot set a best time."
    ): (
        "Jeder Balken vergleicht eine Sektorzeit mit der schnellsten gültigen Zeit dieses "
        "Sektors. Umrisse markieren Runden, die keine Bestzeit setzen können."
    ),
    (
        "Bars show the share of moving samples in rebound (left) and compression (right) at "
        "each damper speed. Low speeds fall between the dashed lines and high speeds outside "
        "them."
    ): (
        "Die Balken zeigen für jede Dämpfergeschwindigkeit den Anteil der Messwerte beim "
        "Ausfedern (links) und Einfedern (rechts). Stillstand zählt nicht. Niedrige "
        "Geschwindigkeiten liegen zwischen den gestrichelten Linien, hohe außerhalb."
    ),
    "Consistency": "Konstanz",
    "standard deviation": "Standardabweichung",
    "Pace trend": "Tempotrend",
    "Fuel per lap": "Verbrauch pro Runde",
    "{total:.2f} % used in all": "insgesamt {total:.2f} % verbraucht",
    "Fuel left": "Restkraftstoff",
    "{laps:.1f} laps": "{laps:.1f} Runden",
    "{pct:.1f} % in the tank": "{pct:.1f} % im Tank",
    "Top speed": "Höchsttempo",
    "Peak lateral g": "Max. Quer-g",
    "Peak longitudinal g": "Max. Längs-g",
    "Not in the averages (standing start): {laps}": "Nicht im Mittelwert (stehender Start): {laps}",
    "Not in the averages (standing start, pit stop or incomplete lap): {laps}": (
        "Nicht im Mittelwert (stehender Start, Boxenstopp oder unvollständige Runde): {laps}"
    ),
    "Pit stop in: {laps}": "Boxenstopp in: {laps}",
    "Wheels:": "Räder:",
    "Lap times": "Rundenzeiten",
    "Fuel left at the end of the lap": "Restkraftstoff am Rundenende",
    "Fuel used per lap": "Kraftstoffverbrauch pro Runde",
    "Tyre temp end-of-lap": "Reifentemperatur am Rundenende",
    "Peak vertical load (suspension)": "Max. Vertikallast (Federung)",
    "Friction use p95 (circle saturation)": "Reibwertausnutzung P95 (Reibkreis)",
    "Grip index (per wheel)": "Gripindex (pro Rad)",
    "Damper work — RMS shaft speed": "Dämpfergeschwindigkeit – Effektivwert (RMS)",
    "Stint build failed: {error}": "Stint konnte nicht erstellt werden: {error}",
    "PIT": "BOX",
    "remaining @ end": "Rest am Ende",
    "● CAPTURE": "● AUFNEHMEN",
    "■ STOP": "■ STOPP",
    ("Start a capture with the stored settings. While one runs, the same button stops it."): (
        "Aufnahme mit den gespeicherten Einstellungen starten. Erneut drücken, um sie zu stoppen."
    ),
    (
        "Link to LFS. Grey: LFS is not running. Amber: something is missing, and the text says "
        "what. Green: connected. Red: a capture is recording."
    ): (
        "Verbindung zu LFS. Grau bedeutet, dass Studio LFS noch nicht erkannt hat. Gelb "
        "verweist auf den Hinweis neben der Leuchte. Grün bestätigt die InSim-Verbindung, Rot "
        "den aktiven CSV-Aufnahmemodus."
    ),
    "Settings…": "Einstellungen…",
    "Capture settings…": "Aufnahmeeinstellungen…",
    "Capture settings": "Aufnahmeeinstellungen",
    "Capture log": "Aufnahmeprotokoll",
    "Share with other programs": "Mit anderen Programmen teilen",
    (
        "LFS sends its telemetry to one port only. To use another program at the same time, the "
        "capture passes on what it receives while it runs: LFS must send to the two ports "
        "above, not to the other program's."
    ): (
        "LFS sendet OutSim und OutGauge an jeweils einen Port. Für den Parallelbetrieb leitet "
        "Studio die eingehenden Daten während der Aufnahme weiter. Trage in LFS die beiden "
        "oben gewählten Ports von Studio ein. Die Ports des anderen Programms gibst du hier "
        "als Ziele an."
    ),
    "Crew Chief": "Crew Chief",
    "SimHub": "SimHub",
    "When a capture starts, open Crew Chief with LFS chosen and send it a copy of OutSim. If it is already open, it is left alone. While LFS runs on this PC, no port or cfg.txt change is needed.": "Öffnet beim Start einer Aufnahme Crew Chief mit ausgewähltem LFS und sendet ihm eine Kopie von OutSim. Ist Crew Chief bereits geöffnet, bleibt es unverändert. Läuft LFS auf diesem PC, müssen weder Ports noch cfg.txt geändert werden.",
    "Studio will open Crew Chief with LFS chosen when you start a capture. Save these settings and the Crew Chief tab appears: there you choose what it tells you and whether it starts talking by itself.": "Studio öffnet Crew Chief mit ausgewähltem LFS, sobald du eine Aufnahme startest. Speichere diese Einstellungen, dann erscheint der Tab Crew Chief: Dort wählst du, was es dir sagt und ob es von selbst spricht.",
    "Start talking at once": "Sofort sprechen",
    "Open minimized": "Minimiert öffnen",
    "Cars alongside (spotter)": "Fahrzeuge neben dir (Spotter)",
    "Gaps to other cars": "Abstände zu anderen Fahrzeugen",
    "Yellow flags": "Gelbe Flaggen",
    "Blue flags": "Blaue Flaggen",
    "Tyre temperatures": "Reifentemperaturen",
    "Metric units": "Metrische Einheiten",
    "Temperatures in Fahrenheit": "Temperaturen in Fahrenheit",
    "Messages with swear words": "Meldungen mit Schimpfwörtern",
    "Gap to the car ahead": "Abstand zum Fahrzeug vor dir",
    "Gap to the car behind": "Abstand zum Fahrzeug hinter dir",
    "Lap times in the race": "Rundenzeiten im Rennen",
    "Lap times in practice and qualifying": "Rundenzeiten in Training und Qualifying",
    "Sector times in the race": "Sektorzeiten im Rennen",
    "When you overtake": "Wenn du überholst",
    "When you are overtaken": "Wenn du überholt wirst",
    "Encouragement": "Aufmunterung",
    "The settings most used with LFS. Volume, voices, buttons and speech recognition are in the window of Crew Chief.": "Die mit LFS am häufigsten genutzten Einstellungen. Lautstärke, Stimmen, Tasten und Spracherkennung findest du im Fenster von Crew Chief.",
    "Open Crew Chief": "Crew Chief öffnen",
    "Otherwise it waits until you press the start button in its window.": "Andernfalls wartet es, bis du in seinem Fenster auf Start klickst.",
    "When it opens": "Beim Öffnen",
    "What it tells you": "Was es dir sagt",
    "Units and language": "Einheiten und Ausdrucksweise",
    "Discard changes": "Änderungen verwerfen",
    "How often it talks": "Wie oft es spricht",
    "0 is never and 10 is as often as possible.": "0 bedeutet nie, 10 so oft wie möglich.",
    "Saving…": "Wird gespeichert…",
    "Crew Chief is in the notification area, next to the Windows clock.": "Crew Chief befindet sich im Infobereich neben der Windows-Uhr.",
    "Opening Crew Chief…": "Crew Chief wird geöffnet…",
    "Saved. Crew Chief is opening again.": "Gespeichert. Crew Chief wird wieder geöffnet.",
    "Saved. Crew Chief will use the new settings when it opens.": "Gespeichert. Crew Chief verwendet die neuen Einstellungen beim nächsten Öffnen.",
    "The settings were not saved. Close Crew Chief and try again.": "Die Einstellungen wurden nicht gespeichert. Schließe Crew Chief und versuche es erneut.",
    "Crew Chief could not be opened.": "Crew Chief konnte nicht geöffnet werden.",
    "Open Crew Chief once. It creates its settings the first time, and then they appear here.": "Öffne Crew Chief einmal. Beim ersten Mal legt es seine Einstellungen an, danach erscheinen sie hier.",
    "The settings of Crew Chief cannot be read.": "Die Einstellungen von Crew Chief können nicht gelesen werden.",
    "Crew Chief is closed. It opens when you start a capture.": "Crew Chief ist geschlossen. Es öffnet sich, sobald du eine Aufnahme startest.",
    "Crew Chief is open. The capture sends it a copy of OutSim.": "Crew Chief ist geöffnet. Die Aufnahme sendet ihm eine Kopie von OutSim.",
    "Crew Chief is open. It gets a copy of OutSim while a capture runs.": "Crew Chief ist geöffnet. Während einer Aufnahme erhält es eine Kopie von OutSim.",
    "Show its window": "Fenster anzeigen",
    "Save and restart Crew Chief": "Speichern und Crew Chief neu starten",
    "If it restarts in mid-race, Crew Chief loses count of the laps. You can leave it for after the race.": "Startet Crew Chief mitten im Rennen neu, verzählt es sich bei den Runden. Du kannst damit bis nach dem Rennen warten.",
    "Get Crew Chief": "Crew Chief herunterladen",
    "Choose CrewChiefV4.exe": "CrewChiefV4.exe wählen",
    "Studio does not find Crew Chief on this PC. Download it or, if you already have it, choose its CrewChiefV4.exe.": "Studio findet Crew Chief auf diesem PC nicht. Lade es herunter oder wähle seine CrewChiefV4.exe, wenn du es schon hast.",
    "Choose the local CrewChiefV4.exe file.": "Wähle die lokale Datei CrewChiefV4.exe.",
    (
        "Send a copy of OutSim to port {outsim} and of OutGauge to port {outgauge}, where "
        "SimHub listens. Do not let SimHub configure LFS: it would make LFS send to SimHub "
        "alone."
    ): (
        "OutSim-Daten an Port {outsim} und OutGauge-Daten an Port {outgauge} für SimHub "
        "weiterleiten. Lass SimHub nicht LFS konfigurieren, sonst sendet LFS nur noch an SimHub."
    ),
    "e.g. 4445, 192.168.1.20:30000": "z. B. 4445, 192.168.1.20:30000",
    "e.g. 4444": "z. B. 4444",
    "Also send OutSim to:": "OutSim auch senden an:",
    "Also send OutGauge to:": "OutGauge auch senden an:",
    (
        "The capture now listens on OutSim port {outsim} and OutGauge port {outgauge}. Save "
        "these settings, then update cfg.txt in Configure LFS… automatically on Windows or "
        "manually."
    ): (
        "Für die Aufnahme sind jetzt Port {outsim} für OutSim und Port {outgauge} für "
        "OutGauge vorgesehen. Speichere die Einstellungen und öffne „LFS konfigurieren…“, um"
        " cfg.txt unter Windows automatisch oder von Hand zu aktualisieren."
    ),
    (
        '"{text}" is not an address: write a port (30000) or a host and a port '
        "(192.168.1.20:30000), separated by commas."
    ): (
        "„{text}“ ist keine gültige Adresse. Gib einen Port (30000) oder Host und Port "
        "(192.168.1.20:30000) an. Trenne mehrere Einträge durch Kommas."
    ),
    "Choose different UDP ports for OutSim and OutGauge.": "Wähle unterschiedliche UDP-Ports für OutSim und OutGauge.",
    (
        "{target} is a port of this capture: another program cannot listen on it too. Give the "
        "capture another port."
    ): (
        "Die Aufnahme verwendet bereits Port {target}. Ein anderes Programm kann dort nicht "
        "gleichzeitig lauschen. Weise der Aufnahme einen anderen Port zu."
    ),
    "File name, InSim address and the OutSim and OutGauge ports of the capture.": "Dateiname, InSim-Adresse sowie OutSim- und OutGauge-Ports der Aufnahme.",
    "inside view": "Innenansicht",
    "outside view · switch to cockpit for OutSim (press V in LFS)": "Außenansicht · für OutSim ins Cockpit wechseln (V in LFS drücken)",
    "LFS is not running": "LFS läuft nicht",
    "LFS is running, but InSim is closed: type /insim {port} in LFS": "LFS läuft, aber InSim ist aus. Gib /insim {port} in LFS ein",
    "Cannot reach LFS InSim on {host}:{port}: type /insim {port} in LFS": "LFS InSim auf {host}:{port} nicht erreichbar. Gib /insim {port} in LFS ein",
    "{host}:{port} takes the connection but does not answer as LFS InSim": "{host}:{port} nimmt die Verbindung an, antwortet aber nicht als LFS InSim",
    "LFS {version} speaks InSim {insim}; this program needs InSim {needed}": "LFS {version} verwendet InSim {insim}. Dieses Programm benötigt InSim {needed}",
    "Looking for LFS…": "Suche LFS…",
    "{n} samples": "{n} Messwerte",
    "These settings apply to the next capture. You can start capture before leaving the pits. Recording begins above 3 m/s (10.8 km/h). Studio saves each lap in its own file, including partial laps at the start and end, in the folder of its circuit, its car and its stint. Overlay-only mode saves no CSV files.": (
        "Diese Einstellungen gelten für die nächste Aufnahme. Du kannst sie schon in der Box starten. Studio zeichnet ab einer Geschwindigkeit von mehr als 3 m/s (10,8 km/h) auf und speichert jede Runde in einer eigenen Datei im Ordner ihrer Strecke, ihres Fahrzeugs und ihres Stints, auch unvollständige Runden zu Beginn und am Ende. Im reinen Overlay-Modus entstehen keine CSV-Dateien."
    ),
    (
        "TCP port for InSim. Save your changes, then open Configure LFS… to start LFS with "
        "InSim on Windows or copy the /insim command."
    ): (
        "TCP-Port für InSim. Speichere die Änderungen und öffne „LFS konfigurieren…“, um LFS"
        " unter Windows mit InSim zu starten oder den Befehl /insim zu kopieren."
    ),
    "Filename stem:": "Basisdateiname:",
    "InSim host:": "InSim-Host:",
    "InSim port:": "InSim-Port:",
    "OutSim port:": "OutSim-Port:",
    "OutGauge port:": "OutGauge-Port:",
    "Overlay only (no CSV recording)": "Nur Overlay (keine CSV-Aufnahme)",
    (
        "When enabled, the connection to LFS still drives the Overlay tab in real time, but no "
        "telemetry is buffered in memory and no per-lap or aggregate CSV is written to the "
        "workspace. Uncheck to record stints as usual."
    ): (
        "Das Overlay empfängt weiterhin Live-Daten aus LFS. Studio sammelt dabei keine "
        "Messwerte für Runden- oder Sitzungs-CSVs. Entferne das Häkchen, um deine Stints "
        "wieder aufzuzeichnen."
    ),
    "Capture": "Aufnahme",
    "LFS InSim status: idle": "LFS InSim: inaktiv",
    "Idle.": "Inaktiv.",
    "Start failed: {error}": "Start fehlgeschlagen: {error}",
    "LFS InSim status: connected": "LFS InSim: verbunden",
    "LFS InSim status: connection lost, reconnecting": "LFS InSim: Verbindung verloren, erneuter Verbindungsaufbau",
    "LFS InSim status: waiting for connection": "LFS InSim: warte auf Verbindung",
    " (+ out-lap)": " (+ Ausfahrrunde)",
    "Laps recorded: {n}{out_tag}": "Aufgezeichnete Runden: {n}{out_tag}",
    "Stopping…": "Wird beendet…",
    " — connection to LFS lost, reconnecting": " – Verbindung zu LFS verloren, erneuter Verbindungsaufbau",
    " — waiting for LFS InSim": " – warte auf LFS InSim",
    " — waiting for car to move": " – warte auf das Anfahren",
    "● Overlay only, nothing is recorded{state}": "● Nur Overlay, keine Aufzeichnung{state}",
    "● Recording → {file}{state}": "● Aufnahme → {file}{state}",
    "✖ Capture error: {error}": "✖ Aufnahmefehler: {error}",
    "✖ Capture failed (code={code}): {error}": "✖ Aufnahme fehlgeschlagen (Code={code}): {error}",
    "✖ Capture failed (code={code}). See View → Capture log.": "✖ Aufnahme fehlgeschlagen (Code={code}). Siehe „Ansicht → Aufnahmeprotokoll“.",
    "■ Overlay stopped.": "■ Overlay beendet.",
    "■ Finished (code={code}) → {file}": "■ Beendet (Code={code}) → {file}",
    "Dampers": "Dämpfer",
    "Sectors": "Sektoren",
    "Stint": "Stint",
    "Overlay": "Overlay",
    ("Choose a name to preview and adjust a layer. Tick its box to show it over the game."): (
        "Wähle den Namen einer Ebene für Vorschau und Anpassung. Setze das Häkchen, um sie über "
        "dem Spiel anzuzeigen."
    ),
    "Show {layer}": "{layer} anzeigen",
    "Preview with sample data": "Vorschau mit Beispieldaten",
    "Background opacity": "Hintergrunddeckkraft",
    "Circuit image unavailable. Click to retry.": "Streckenbild nicht verfügbar. Zum erneuten Laden klicken.",
    "Original size": "Originalgröße",
    "Display and VR": "Anzeige und VR",
    "Lock-up": "Blockieren",
    "Lateral slide": "Seitliches Rutschen",
    "Green": "Grün",
    "Yellow": "Gelb",
    "Orange": "Orange",
    "Red": "Rot",
    "Unloaded tyre or no reading": "Entlasteter Reifen oder kein Messwert",
    (
        "Drag a layer to move it. Drag its lower right corner to resize it. Changes are saved "
        "automatically."
    ): (
        "Ziehe eine Ebene, um sie zu verschieben. Ziehe an der unteren rechten Ecke, um die "
        "Größe zu ändern. Änderungen werden automatisch gespeichert."
    ),
    "Race": "Rennen",
    "Radar": "Radar",
    "Track traffic": "Verkehr",
    "Race circle": "Rennkreis",
    "Grip trend": "Grip-Trend",
    "Air by sector °C": "Luft je Sektor °C",
    "The grip each tyre kept in hand over your last ten whole laps: the higher, the more. The thick line is the mean of the four tyres and the thin ones are each tyre in its colour. The trend is how much grip you gain or lose with each lap.": "Der Grip, den jeder Reifen in deinen letzten zehn ganzen Runden übrig hatte: je höher, desto mehr. Die dicke Linie ist der Mittelwert der vier Reifen, die dünnen sind die einzelnen Reifen in ihrer Farbe. Der Trend ist das, was du mit jeder Runde an Grip gewinnst oder verlierst.",
    "The lap as a circle, with every car where it is on the track, in the colours they have on the map. The finish line is at the top and the cars go round clockwise. A car in the pit lane is inside the circle. Use it to judge where you would rejoin after a pit stop.": "Die Runde als Kreis, mit jedem Fahrzeug dort, wo es auf der Strecke ist, in den Farben der Karte. Die Ziellinie ist oben und die Fahrzeuge fahren im Uhrzeigersinn. Ein Fahrzeug in der Boxengasse steht innerhalb des Kreises. So schätzt du ab, wo du nach einem Boxenstopp wieder herauskämst.",
    "Change the map zoom": "Kartenzoom ändern",
    (
        "Arrows point where each car is facing. A P marks cars in the pit lane. "
        "To zoom, click the magnifier on the layer over the game. "
        "The closer map follows your car."
    ): (
        "Die Pfeile zeigen die Ausrichtung der Fahrzeuge. Ein P kennzeichnet Fahrzeuge in der Boxengasse."
        " Zum Zoomen auf die Lupe der Ebene über dem Spiel klicken. Die nähere Karte folgt deinem Fahrzeug."
    ),
    "The road turns under your car, with the theoretical line on it. When the line is not under the car, a lamp lights up on the side where it is. The figures are the share of this lap and of the last one that you drove on it. To zoom, click the magnifier on the layer over the game.": "Die Strecke dreht sich unter deinem Fahrzeug, mit der theoretischen Linie darauf. Verläuft die Linie nicht unter dem Fahrzeug, leuchtet ein Licht auf der Seite, auf der sie liegt. Die Zahlen zeigen, welchen Teil dieser und der letzten Runde du auf ihr gefahren bist. Zum Zoomen auf die Lupe der Ebene über dem Spiel klicken.",
    "Your car": "Dein Fahrzeug",
    "Has lapped you": "Hat dich überrundet",
    "You have lapped": "Von dir überrundet",
    "Up to three cars ahead and three behind, on a strip of road and in the colors they have on the map. The closest are next to yours. Distances follow the track, including lapped cars.": "Bis zu drei Fahrzeuge vor und drei hinter dir, auf einem Stück Strecke und in den Farben der Karte. Die nächsten stehen direkt vor und hinter deinem. Die Abstände folgen dem Streckenverlauf und berücksichtigen auch überrundete Fahrzeuge.",
    "Waiting for InSim": "Warte auf InSim",
    "Track reference unavailable": "Streckenreferenz nicht verfügbar",
    "Track position unavailable": "Streckenposition nicht verfügbar",
    "Partial data": "Daten unvollständig",
    "No other cars on track": "Keine weiteren Fahrzeuge auf der Strecke",
    "Speed delta lights": "Tempodelta-Lichter",
    "Speed delta dial": "Tempodelta-Anzeige",
    "Shift lights": "Schaltlichter",
    "Rev counter": "Drehzahlmesser",
    "Speedometer": "Tachometer",
    "Fuel %": "Kraftstoff %",
    "Laps of fuel": "Reichweite in Runden",
    "Grip": "Grip",
    "Flags": "Flaggen",
    "Time gained or lost against your best lap, at this point of the track. From the middle, green lamps light up to the left as you gain and red ones to the right as you lose.": "Zeitgewinn oder -verlust gegenüber deiner besten Runde an diesem Streckenpunkt. Von der Mitte aus leuchten grüne Lichter nach links, wenn du Zeit gewinnst, und rote nach rechts, wenn du verlierst.",
    "Time gained or lost against your best lap, at this point of the track. The needle is upright while you are level.": "Zeitgewinn oder -verlust gegenüber deiner besten Runde an diesem Streckenpunkt. Der Zeiger steht senkrecht, wenn es keinen Unterschied gibt.",
    "Your speed now against your best lap at this point. From the middle, green lamps light up to the right if you are faster and red ones to the left if you are slower.": "Aktuelle Geschwindigkeit im Vergleich zur besten Runde an dieser Stelle. Von der Mitte aus leuchten grüne Lichter nach rechts, wenn du schneller bist, und rote nach links, wenn du langsamer bist.",
    "Your speed now against your best lap at this point. The needle is upright while you are level.": "Aktuelle Geschwindigkeit im Vergleich zur besten Runde an dieser Stelle. Der Zeiger steht senkrecht, wenn es keinen Unterschied gibt.",
    "Position, lap, lap times, gaps and the standings": "Position, Runde, Rundenzeiten, Abstände und Klassement",
    "Seconds and metres to the car ahead of you in the standings": "Sekunden und Meter zum Fahrzeug vor dir im Klassement",
    "Seconds and metres to the car behind you in the standings": "Sekunden und Meter zum Fahrzeug hinter dir im Klassement",
    "Your last ten whole laps as a line: the higher, the faster. In a race it also shows the car ahead of you in the standings and the one behind. The trend is how much slower or faster you get with each lap.": "Deine letzten zehn ganzen Runden als Linie: je höher, desto schneller. Im Rennen auch die des Fahrzeugs vor dir und hinter dir im Klassement. Der Trend ist das, was du mit jeder Runde verlierst oder gewinnst.",
    "The gear, as one big digit": "Eingelegter Gang als große Ziffer",
    "Lamps light up one by one as the revs rise, as on the wheel of a single-seater. The two orange ones at the end flash close to your rev limit: time to change up.": "Die Lichter gehen mit steigender Drehzahl nacheinander an, wie am Lenkrad eines Formelwagens. Die beiden orangefarbenen am Ende blinken kurz vor der Drehzahlgrenze: Zeit zum Hochschalten.",
    "Engine speed on a round dial with a needle, as in the car, and as a figure. Red starts where the orange shift lights begin to flash.": "Motordrehzahl auf einem Rundinstrument mit Zeiger wie im Auto und zusätzlich als Zahl. Rot beginnt dort, wo die orangefarbenen Schaltlichter zu blinken beginnen.",
    "Pedals and steering": "Pedale und Lenkung",
    "Clutch, brake and throttle fill up as you press them. The steering wheel shows the angle of the front wheels, and its drawing turns four times as far so that you see small corrections.": "Kupplung, Bremse und Gas füllen sich, wenn du sie trittst. Das Lenkrad zeigt den Winkel der Vorderräder, und seine Zeichnung dreht sich viermal so weit, damit du kleine Korrekturen siehst.",
    "Speed in km/h": "Geschwindigkeit in km/h",
    "Speed in km/h on a round dial with a needle, as in the car, and as a figure": "Geschwindigkeit in km/h auf einem Rundinstrument mit Zeiger wie im Auto und zusätzlich als Zahl",
    "Fuel left in the tank": "Restkraftstoff im Tank",
    "Beside the pump, the laps the fuel lasts. In a race, beside the chequered flag, the laps of fuel left over at the finish.": "Neben der Zapfsäule die Runden, die der Kraftstoff reicht. Im Rennen neben der Zielflagge die Runden, für die im Ziel noch Kraftstoff übrig ist.",
    "Each tyre empties as it loses grip. It lights up with a sign when it locks, spins or slides.": "Jeder Reifen leert sich, wenn er Grip verliert. Beim Blockieren, Durchdrehen oder Rutschen leuchtet er mit einem Symbol auf.",
    "Braking, acceleration and cornering, as a dot on a dial": "Bremsen, Beschleunigen und Kurvenfahrt als Punkt auf einer Skala",
    "Two lamps, blue on the left and yellow on the right. Each one lights up while its flag is out.": "Zwei Kontrollleuchten, links blau und rechts gelb. Jede leuchtet, solange ihre Flagge aktiv ist.",
    "An orange lamp is lit while the limiter is on, and flashes while you are too fast. The pit speed limit is always shown. In the pit lane or with the limiter on, so are your speed and the difference.": "Eine orangefarbene Leuchte zeigt den aktiven Limiter an und blinkt, solange du zu schnell bist. Das Tempolimit der Boxengasse ist immer zu sehen. In der Boxengasse oder bei aktivem Limiter siehst du auch dein Tempo und die Differenz.",
    "360° view, with the cars in the colors they have on the map. When one enters the red ring, the lamp on its side lights up.": "360°-Ansicht mit den Fahrzeugen in den Farben der Karte. Kommt eines in den roten Ring, leuchtet das Licht auf seiner Seite.",
    "Select all": "Alle auswählen",
    "Restore selection": "Auswahl wiederherstellen",
    "Restore the layers you had selected before selecting or deselecting all.": "Stellt die Auswahl vor dem An- oder Abwählen aller Ebenen wieder her.",
    "Deselect all": "Alle abwählen",
    "Hide every overlay module.": "Alle Overlay-Ebenen ausblenden.",
    (
        "How solid the background of this module is. Its numbers stay solid. Remembered between "
        "sessions."
    ): (
        "Deckkraft des Hintergrunds dieser Ebene. Die Ziffern bleiben deckend. Die "
        "Einstellung bleibt zwischen Sitzungen erhalten."
    ),
    "Give this module its original size back.": "Diese Ebene auf Originalgröße zurücksetzen.",
    "Scale:": "Skalierung:",
    "Red:": "Rot:",
    "Yellow:": "Gelb:",
    "White:": "Weiß:",
    "Full scale (±):": "Skalenendwert (±):",
    "Delta lights": "Deltalichter",
    "Delta dial": "Deltaanzeige",
    "Delta": "Delta",
    "Lower the rev limit in Studio": "Senke die Drehzahlgrenze in Studio",
    "Rev limit:": "Drehzahlgrenze:",
    "Full scale:": "Skalenendwert:",
    "G-meter": "G-Messer",
    (
        "Pit-lane speed limit used by the pit-limiter overlay to compute the speed vs limit "
        "delta. LFS default: 80 km/h."
    ): (
        "Stelle das Tempolimit der Boxengasse ein. Das Overlay zeigt die Differenz zur "
        "aktuellen Geschwindigkeit. Die Einstellung ändert nur die Anzeige. Vorgabe in LFS: "
        "80 km/h."
    ),
    "Speed limit:": "Tempolimit:",
    "Pit limiter": "Boxenlimiter",
    "Compact layout": "Kompaktansicht",
    (
        "Leave the standings out of the session window. A double click on the window changes "
        "the layout too."
    ): (
        "Klassement in der Sitzungsinfo ausblenden. Bei entsperrtem Overlay wechselst du auch "
        "mit einem Doppelklick auf das Fenster die Ansicht."
    ),
    "Session info": "Sitzungsinfo",
    "Borderless window mode": "Randloser Fenstermodus",
    (
        "Use regular top-most windows for overlay modules. Helps visibility when LFS runs in "
        "windowed or borderless (Full screen window) mode.\n\nNOTE: Windows cannot draw any "
        "overlay over a true DirectX exclusive-fullscreen game. If overlays are invisible in "
        "LFS fullscreen, set 'Full screen window 1' in LFS\\cfg.txt or use windowed mode."
    ): (
        "Die Overlay-Fenster im Vordergrund halten, wenn LFS im Fenster oder als randloses Vollbildfenster läuft.\n\nHINWEIS: Im exklusiven DirectX-Vollbild kann Windows diese Fenster nicht über LFS anzeigen. Verwende den Fenstermodus oder setze bei geschlossenem LFS in LFS\\cfg.txt „Full screen window 1“."
    ),
    "Lock overlays (clicks go through to the game)": "Overlays sperren (Klicks erreichen das Spiel)",
    (
        "Locked, the overlay modules ignore the mouse: a click or a drag over a module reaches "
        "the game underneath, and nothing can be moved or resized by accident. Untick to "
        "arrange the modules."
    ): (
        "Bei gesperrtem Overlay erreichen Klicks und Ziehen das darunterliegende Spiel. "
        "Position und Größe der Ebenen bleiben unverändert. Entferne das Häkchen, um die "
        "Ebenen anzuordnen."
    ),
    (
        "Tip: for overlays over LFS fullscreen, set 'Full screen window 1' in LFS\\cfg.txt "
        "(exclusive fullscreen blocks all overlays system-wide)."
    ): (
        "Tipp: Für das Overlay im Vollbild schließe LFS und setze in LFS\\cfg.txt „Full screen "
        "window 1“. Im exklusiven Vollbild bleiben die Overlay-Fenster unsichtbar."
    ),
    "Display compatibility": "Anzeigekompatibilität",
    "Mirror in SteamVR": "In SteamVR spiegeln",
    (
        "Mirror visible layers in SteamVR. Position and size are saved separately for VR. "
        "Desktop opacity does not affect the headset."
    ): (
        "Sichtbare Ebenen in SteamVR spiegeln. Position und Größe werden für VR separat "
        "gespeichert. Die Deckkraft auf dem Desktop hat keinen Einfluss auf das Headset."
    ),
    "VR": "VR",
    "VR layer": "VR-Ebene",
    "Position in VR…": "In VR platzieren…",
    "Reset layer": "Ebene zurücksetzen",
    "Horizontal": "Horizontal",
    "Vertical": "Vertikal",
    "Width": "Breite",
    (
        "Drag the marker to position the layer. Distance runs from the eyes to the panel "
        "centre. Only visible layers appear in the headset."
    ): (
        "Ziehe die Markierung zum Platzieren der Ebene. Die Distanz gilt von den Augen bis "
        "zur Mitte der Anzeige. Im Headset siehst du die eingeblendeten Ebenen."
    ),
    "Anchor here (3 s)": "Hier fixieren (3 s)",
    "Cancel · {n} s": "Abbrechen · {n} s",
    "Enable mirroring to set the seat position.": "Aktiviere die Spiegelung, um die Sitzposition festzulegen.",
    "Look straight ahead to fix all layers to your driving position.": "Blicke geradeaus, um alle Ebenen an deiner Fahrposition zu fixieren.",
    "Sit in your driving position and look straight ahead.": "Nimm deine Fahrposition ein und blicke geradeaus.",
    "Seat fixed until mirroring is turned off.": "Sitzposition bis zum Abschalten der Spiegelung fixiert.",
    "Headset tracking unavailable. Previous position kept.": "Headset-Tracking nicht verfügbar. Vorige Position beibehalten.",
    "unavailable": "nicht verfügbar",
    "VR mirror unavailable: ": "VR-Spiegelung nicht verfügbar: ",
    ("SteamVR closed: the VR mirror was turned off. Tick the box again when SteamVR is running."): (
        "SteamVR geschlossen. Die VR-Spiegelung wurde deaktiviert. Setze das Häkchen erneut, "
        "wenn SteamVR läuft."
    ),
    "VR mirroring stopped after repeated errors. {error}": "VR-Spiegelung nach wiederholten Fehlern beendet. {error}",
    "Retrying VR mirroring. {error}": "Neuer Versuch der VR-Spiegelung. {error}",
    "Cannot place layer {layer}.": "Ebene {layer} lässt sich nicht platzieren.",
    "Cannot draw layer {layer}. {error}": "Ebene {layer} lässt sich nicht zeichnen. {error}",
    "Cannot send layer {layer} to SteamVR.": "Ebene {layer} lässt sich nicht an SteamVR senden.",
    "VR mirror active (SteamVR overlay).": "VR-Spiegelung aktiv (SteamVR-Overlay).",
    "HMD: ": "HMD: ",
    "HMD connected.": "HMD verbunden.",
    "HMD not connected.": "HMD nicht verbunden.",
    "LFS scene detected — overlays will composite over your VR view.": "LFS-Szene erkannt – Overlays werden in der VR-Ansicht eingeblendet.",
    "Scene app: ": "Szenen-App: ",
    "No VR scene focused — start LFS in VR mode to see overlays in your headset.": "Keine VR-Szene im Fokus. Starte LFS im VR-Modus, um Overlays im Headset zu sehen.",
    "Capture running: the layers show live data.": "Aufnahme läuft: Die Ebenen zeigen Live-Daten.",
    "Capture stopped: the layers show NO DATA until the next capture.": "Aufnahme beendet: Die Ebenen zeigen KEINE DATEN bis zur nächsten Aufnahme.",
    "Set up layers at any time. Press Capture above for live data.": "Ebenen jederzeit einrichten. Für Live-Daten oben „Aufnehmen“ drücken.",
    "NO DATA": "KEINE DATEN",
    "SPEED": "TEMPO",
    "AHEAD": "DAVOR",
    "BEHIND": "DAHINTER",
    "PIT LIMITER": "BOXENLIMITER",
    "PIT LIMITER OFF": "BOXENLIMITER AUS",
    "LIMIT {speed}": "LIMIT {speed}",
    "RACE": "RENNEN",
    "QUALIFYING": "QUALIFYING",
    "PRACTICE": "TRAINING",
    "DELTA": "DELTA",
    "LAP": "RUNDE",
    "CUR": "AKT.",
    "LAST": "LETZTE",
    "BEST": "BESTE",
    "LEADER": "SPITZE",
    "DRIVER": "FAHRER",
    "GAP": "ABST.",
    "INT": "INT.",
    "-- no classification yet --": "-- noch kein Klassement --",
    "GRIP": "GRIP",
    "no wheel telemetry": "keine Radtelemetrie",
    "Colour by": "Färben nach",
    (
        "What the line of the map is painted by. One lap is painted; the other selected laps "
        "are the thin lines under it."
    ): (
        "Wähle die Farbdarstellung der Fahrlinien. In den Datenmodi ist die ausgewählte Runde "
        "farbig. Die übrigen Runden liegen als dünne Linien darunter."
    ),
    "The lap that is painted. The other selected laps are the thin lines under it.": (
        "Die eingefärbte Runde. Die übrigen gewählten Runden liegen als dünne Linien darunter."
    ),
    "Time gained / lost": "Zeitgewinn / -verlust",
    "Throttle / brake": "Gas / Bremse",
    "Tyre state": "Reifenzustand",
    "select two laps": "zwei Runden wählen",
    (
        "Select two laps: the first is the reference, and the map shows where the other gains "
        "or loses time against it."
    ): (
        "Wähle zwei Runden. Die erste ist die Referenz. Die Karte zeigt, wo die andere Runde im "
        "Vergleich Zeit gewinnt oder verliert."
    ),
    "no lap position": "keine Rundenposition",
    "One of the two laps has no lap position: they cannot be compared along the track.": (
        "Für eine der beiden Runden fehlt die Rundenposition. Ein Vergleich entlang der Strecke "
        "ist nicht möglich."
    ),
    "not in this capture": "fehlt in dieser Aufnahme",
    "This capture does not hold that data.": "Diese Aufnahme enthält die benötigten Daten nicht.",
    "The reference lap: the others are compared with it.": "Referenzrunde für den Vergleich mit allen anderen Runden.",
    "{lap} (reference)": "{lap} (Referenz)",
    "Time gained (−) / lost (+)": "Zeitgewinn (−) / -verlust (+)",
    "Brake (−) / throttle (+)": "Bremse (−) / Gas (+)",
    "Tyres: the worst wheel": "Reifen: kritischstes Rad",
    "grip in hand": "Gripreserve",
    "near the limit": "nahe am Limit",
    "past the limit": "über dem Limit",
    "far past the limit": "weit über dem Limit",
    "Layers": "Ebenen",
    "Enlarge": "Vergrößern",
    "Back": "Zurück",
    "Full screen": "Vollbild",
    "Exit full screen": "Vollbild beenden",
    "Full screen for the entire Observer": "Gesamten Beobachter im Vollbild anzeigen",
    "Show all timing columns": "Alle Zeitspalten anzeigen",
    "Fit timing columns to the panel": "Zeitspalten an Fensterbreite anpassen",
    "The browser could not switch full screen mode.": "Der Browser konnte den Vollbildmodus nicht umschalten.",
    "LFS audio": "LFS-Ton",
    "No audio": "Kein Ton",
    "Audio interrupted": "Ton unterbrochen",
    "Waiting for audio to resume. Your mute setting will be kept.": "Warte, bis der Ton zurückkehrt. Deine Stummschaltung bleibt erhalten.",
    (
        "No audio track. On the LFS PC, restart sharing with LFS audio enabled. If you use the browser’s window picker, also allow the window’s audio."
    ): (
        "Keine Tonspur. Starte die Übertragung am Spiel-PC mit aktiviertem LFS-Ton neu. Wenn du das Fenster im Browser auswählst, gib dort auch dessen Ton frei."
    ),
    "Video sharing ended. Use a new code to reconnect.": "Videofreigabe beendet. Verwende zur erneuten Verbindung einen neuen Code.",
    "Unmute": "Ton ein",
    "Mute": "Stumm",
    (
        "Share only application audio. If you hear an echo, mute the video. The driver will "
        "still hear LFS."
    ): (
        "Gib nur den Ton der Anwendung frei. Falls du ein Echo hörst, schalte das Video stumm. "
        "Der Fahrer hört LFS weiterhin."
    ),
    "No application audio available. The video will play without sound.": "Kein Anwendungston verfügbar. Das Video läuft ohne Ton.",
    "Mute video": "Video stummschalten",
    "Unmute video": "Videoton einschalten",
    "What is drawn on the map besides the laps.": "Zusätzliche Elemente auf der Karte neben den Runden.",
    "Aerial picture": "Luftbild",
    "Track edges": "Streckenränder",
    "Corner numbers": "Kurvennummern",
    "Finish line and sectors": "Ziellinie und Sektoren",
    "Opacity of the aerial picture": "Deckkraft des Luftbilds",
    "Finish": "Ziel",
    "The capture does not say which track it is.": "In der Aufnahme fehlt die Streckenangabe.",
    "Cannot draw track edges with an invalid track code.": "Bei ungültigem Streckencode können die Streckenränder nicht gezeichnet werden.",
    "Track edges not drawn: there is no {file} in {folder}.": "Streckenränder fehlen. {file} ist in {folder} nicht vorhanden.",
    "Track edges not drawn: {error}": "Streckenränder fehlen: {error}",
    "Corner numbers not drawn: {reason}.": "Kurvennummern fehlen: {reason}.",
    "no corner was found on this track": "auf dieser Strecke wurde keine Kurve gefunden",
    "Finish line and sectors not drawn: {reason}.": "Ziellinie und Sektoren fehlen: {reason}.",
    "the laps do not reach the finish line": "die Runden erreichen die Ziellinie nicht",
    "this lap has no lap position to place them with": "in dieser Runde fehlt die Rundenposition zur Platzierung",
    "Opacity": "Deckkraft",
    "Calibrate map…": "Karte kalibrieren…",
    (
        "Nudge / scale the track image so it lines up with the racing line. Saved per "
        "environment under your user profile."
    ): (
        "Verschiebe oder skaliere das Streckenbild, bis es zur Fahrlinie passt. Die Einstellung "
        "wird pro Umgebung in deinem Benutzerprofil gespeichert."
    ),
    "Back to start (keep paused)": "Zurück zum Start (pausiert bleiben)",
    "Slow motion (decrease playback speed)": "Zeitlupe (Wiedergabe verlangsamen)",
    "Play / Pause animation along the lap": "Rundenanimation abspielen / pausieren",
    "Stop and hide cursor": "Anhalten und Cursor ausblenden",
    "Speed up playback": "Wiedergabe beschleunigen",
    "Jump to end of lap": "Zum Rundenende springen",
    "Loop": "Schleife",
    "Restart from t=0 when the end of the lap is reached.": "Am Rundenende wieder bei t=0 beginnen.",
    "Scrub through the lap. Drag to seek; the cursor and chart crosshairs follow.": (
        "Ziehe den Regler zur gewünschten Stelle der Runde. Die Cursor in den Diagrammen "
        "folgen der Wiedergabe."
    ),
    "Pause animation": "Animation pausieren",
    "Play animation along the lap": "Rundenanimation abspielen",
    "Track picture not shown: {file} could not be read.": "Streckenbild fehlt. {file} konnte nicht gelesen werden.",
    "Calibrate map": "Karte kalibrieren",
    (
        "Load a lap first so the map dock knows which environment (BL, AS, KY, …) you want to "
        "calibrate."
    ): (
        "Lade zuerst eine Runde, damit das Kartenfenster die zu kalibrierende Umgebung (BL, AS, "
        "KY, …) erkennt."
    ),
    "No track image is bundled for environment '{env}'.": "Für die Umgebung „{env}“ wird kein Streckenbild mitgeliefert.",
    "Calibrate map · {env}": "Karte kalibrieren · {env}",
    "Flip image vertically": "Bild vertikal spiegeln",
    "dx (m, +east)": "dx (m, +Osten)",
    "dy (m, +north)": "dy (m, +Norden)",
    "scale ×": "Skalierung ×",
    (
        "Track images are auto-aligned at 1 m/px centred on the world origin. These spinners "
        "apply optional residual nudges if a particular environment looks off. Save writes them "
        "to your user profile."
    ): (
        "Streckenbilder werden automatisch mit 1 m/px am Weltursprung zentriert. Falls die "
        "Ausrichtung einer Umgebung abweicht, kannst du sie mit diesen Feldern nachjustieren. "
        "„Speichern“ übernimmt die Werte in dein Benutzerprofil."
    ),
    "Could not save calibration: {error}": "Kalibrierung konnte nicht gespeichert werden: {error}",
    "Saved calibration for {env} to:\n{path}": "Kalibrierung für {env} gespeichert unter:\n{path}",
    "lap position [m]": "Rundenposition [m]",
    "banking [deg]": "Querneigung [deg]",
    "{name} cannot be drawn: {error}": "{name} lässt sich nicht zeichnen: {error}",
    "{name} has no lap position, so it has no place on this axis.": "Für {name} fehlt die Rundenposition zur Darstellung auf dieser Achse.",
    "{name} has no height data.": "Für {name} fehlen Höhendaten.",
    "Reading the terrain of {name}…": "Gelände von {name} wird eingelesen…",
    "Terrain, surface and banking from {file}.": "Gelände, Belag und Querneigung aus {file}.",
    "Terrain off: {file} could not be read ({error}).": "Gelände aus. {file} konnte nicht gelesen werden ({error}).",
    "Terrain off: {file} has nothing along {track}.": "Gelände aus. {file} enthält keine Daten entlang von {track}.",
    (
        "Terrain off: no SMX mesh of {name} in {folder} (a separate download from lfs.net, see "
        "the manual)."
    ): (
        "Gelände aus. Kein SMX-Modell von {name} in {folder} gefunden (separater Download von "
        "lfs.net, siehe Handbuch)."
    ),
    "blind crest (less than {metres} m of road in sight)": "unübersichtliche Kuppe (weniger als {metres} m Fahrbahn sichtbar)",
    "ground within 25 m of the track": "Gelände bis 25 m neben der Strecke",
    "asphalt": "Asphalt",
    "kerb": "Kerb",
    "run-off": "Auslaufzone",
    "grass": "Gras",
    "banking (right-hand axis)": "Querneigung (rechte Achse)",
    "Fuel": "Kraftstoff",
    "No live data. Waiting for the capture…": "Keine Live-Daten. Warte auf Aufnahme…",
    "race": "Rennen",
    "qualifying": "Qualifying",
    "Position": "Position",
    "Current lap": "Aktuelle Runde",
    "Last lap": "Letzte Runde",
    "Best lap": "Beste Runde",
    "Predicted": "Prognose",
    "Δ vs best": "Δ zur Bestzeit",
    "SPB": "SPB",
    "Avg (stint)": "Ø (Stint)",
    "stint": "Stint",
    "clean": "sauber",
    "total": "gesamt",
    "Gap ahead": "Abstand nach vorn",
    "Gap behind": "Abstand nach hinten",
    "Pace": "Rundentempo",
    "Trend": "Trend",
    "No whole laps yet": "Noch keine ganze Runde",
    "Each lap appears here as it ends.": "Jede Runde erscheint hier, sobald sie beendet ist.",
    "{laps} left": "noch {laps}",
    "Stint {n}": "Stint {n}",
    "Start": "Start",
    "Follow the newest lap": "Der neuesten Runde folgen",
    "Reference lap": "Referenzrunde",
    "Lap to compare": "Vergleichsrunde",
    "Another whole lap is needed to compare two.": (
        "Zum Vergleichen fehlt noch eine weitere ganze Runde."
    ),
    "Let this engineer see my laps": "Dieser Ingenieur darf meine Runden sehen",
    "The laps of this session as you drive them, to compare two of them. The page cannot save them.": (
        "Die Runden dieser Sitzung, sobald sie gefahren sind, um zwei davon zu vergleichen. Die Seite kann sie nicht speichern."
    ),
    "Fuel laps left": "Reichweite in Runden",
    "Timing": "Zeitnahme",
    "Gaps to rivals": "Abstände zu Gegnern",
    "Fuel / Drive": "Kraftstoff / Antrieb",
    "Race classification": "Rennklassement",
    "Avg ({mode})": "Ø ({mode})",
    "No classification data yet.": "Noch kein Klassement verfügbar.",
    "Qualifying leaderboard": "Qualifying-Zeiten",
    "Session leaderboard": "Sitzungszeiten",
    "Pos": "Pos.",
    "Driver": "Fahrer",
    "Last": "Letzte",
    "Best": "Beste",
    "practice": "Training",
    "weather {value}": "Wetter {value}",
    "capture {state} · {n} samples": "Aufnahme {state} · {n} Messwerte",
    "ARMED": "BEREIT",
    "off": "aus",
    "Choose LFS folder…": "LFS-Ordner wählen…",
    "Choose the folder containing LFS.exe and cfg.txt.": (
        "Wähle den Ordner mit LFS.exe und cfg.txt."
    ),
    "Automatic": "Automatisch",
    "Manual": "Manuell",
    (
        "Close LFS and choose its folder to check cfg.txt. Studio only changes OutSim and "
        "OutGauge after you confirm."
    ): (
        "Schließe LFS und wähle den Spielordner, um cfg.txt zu prüfen. Studio ändert nur "
        "OutSim und OutGauge und erst nach deiner Bestätigung."
    ),
    "Checking cfg.txt…": "cfg.txt wird geprüft…",
    "Apply changes": "Änderungen übernehmen",
    "Undo": "Rückgängig",
    "Changes to review: {keys}": "Änderungen prüfen: {keys}",
    (
        "Apply these settings to cfg.txt? Studio will back up the affected entries outside "
        "the game folder."
    ): (
        "Diese Einstellungen in cfg.txt übernehmen? Studio sichert die betroffenen Einträge "
        "außerhalb des Spielordners."
    ),
    "Undo the last change to OutSim and OutGauge for this installation?": (
        "Die letzte Änderung an OutSim und OutGauge für diese Installation rückgängig machen?"
    ),
    "Saving settings…": "Einstellungen werden gespeichert…",
    "Settings saved. You can undo this change with LFS closed.": (
        "Einstellungen gespeichert. Bei geschlossenem LFS kannst du die Änderung rückgängig machen."
    ),
    "Settings restored.": "Einstellungen wiederhergestellt.",
    "OutSim and OutGauge already match Studio.": (
        "OutSim und OutGauge stimmen bereits mit den Einstellungen in Studio überein."
    ),
    "Check the selected installation. Open LFS once, then close it to create cfg.txt.": (
        "Prüfe die gewählte "
        "Installation. Starte LFS "
        "einmal und schließe es "
        "wieder, um cfg.txt zu "
        "erstellen."
    ),
    "The settings changed or contain conflicting entries. Check cfg.txt and try again.": (
        "Die Einstellungen haben sich"
        " geändert oder enthalten "
        "widersprüchliche Einträge. "
        "Prüfe cfg.txt und versuche "
        "es erneut."
    ),
    ("Studio could not access the configuration safely. Close LFS and check file permissions."): (
        "Studio konnte nicht sicher auf die Konfiguration zugreifen. Schließe LFS und prüfe "
        "die Dateiberechtigungen."
    ),
    "Display mode": "Anzeigemodus",
    "LFS default": "Wie in LFS",
    "Windowed": "Fenster",
    "Keep the screen mode saved in LFS.": "Verwende den in LFS gespeicherten Anzeigemodus.",
    "Keep Studio and other windows accessible while driving.": (
        "Studio und andere Fenster bleiben während der Fahrt erreichbar."
    ),
    "Use the whole screen. Desktop overlays may be hidden in exclusive full screen.": (
        "Nutze den ganzen Bildschirm."
        " Im exklusiven Vollbildmodus"
        " können Desktop-Overlays "
        "unsichtbar sein."
    ),
    "InSim starts automatically. This button does not start capture or sharing.": (
        "InSim startet automatisch. "
        "Diese Schaltfläche startet "
        "weder die Aufnahme noch die "
        "Freigabe."
    ),
    "Start LFS with InSim": "LFS mit InSim starten",
    "Driver / Engineer": "Fahrer / Ingenieur",
    "Once per installation": "Einmal pro Installation",
    (
        "Close LFS and back up <code>cfg.txt</code> in its folder. Replace only the "
        "<b>OutSim</b> and <b>OutGauge</b> lines with this block, without duplicates. Save "
        "the file."
    ): (
        "Schließe LFS und sichere die Datei <code>cfg.txt</code> im Spielordner. Ersetze nur"
        " die Zeilen für <b>OutSim</b> und <b>OutGauge</b> durch diesen Block. Vermeide "
        "doppelte Einträge und speichere die Datei."
    ),
    "Copy cfg.txt lines": "Zeilen für cfg.txt kopieren",
    "Check copied lines": "Kopierte Zeilen prüfen",
    (
        "Copy only the OutSim and OutGauge lines from your file, then click here to compare "
        "them with Studio."
    ): (
        "Kopiere nur die OutSim- und OutGauge-Zeilen aus deiner Datei. Klicke dann hier, um "
        "sie mit den Einstellungen in Studio zu vergleichen."
    ),
    "The copied lines match Studio.": (
        "Die kopierten Zeilen stimmen mit den Einstellungen in Studio überein."
    ),
    "Check these settings for missing, repeated or different values: {keys}": (
        "Prüfe diese Einstellungen auf fehlende, doppelte oder abweichende Werte: {keys}"
    ),
    "No OutSim or OutGauge lines found. Copy those lines from your file first.": (
        "Keine OutSim- oder OutGauge-Zeilen gefunden. Kopiere sie zuerst aus deiner Datei."
    ),
    "Each manual start": "Bei jedem manuellen Start",
    "In LFS, press T, enter this command in the chat and press Enter.": (
        "Drücke in LFS die Taste T, gib diesen Befehl im Chat ein und drücke die Eingabetaste."
    ),
    "Copy InSim command": "InSim-Befehl kopieren",
    "Check the connection": "Verbindung prüfen",
    (
        "With capture running, drive in cockpit view. Check wheel data (OutSim), gear and "
        "fuel (OutGauge)."
    ): (
        "Fahre bei laufender Aufnahme in der Cockpitansicht. Prüfe die Raddaten (OutSim), "
        "den Gang und den Kraftstoffstand (OutGauge)."
    ),
    "For spectator timing, open Observer and select Spectator. No capture is needed.": (
        "Öffne für die Zeitnahme den "
        "Beobachter und wähle "
        "„Zuschauer“. Du brauchst "
        "keine Aufnahme zu starten."
    ),
    ("If LFS runs on another PC, replace both IP addresses with this PC’s network address."): (
        "Wenn LFS auf einem anderen PC läuft, ersetze beide IP-Adressen durch die "
        "Netzwerkadresse dieses PCs."
    ),
    "These ports apply to the next capture.": "Diese Ports gelten für die nächste Aufnahme.",
    "Close": "Schließen",
    "Copied to clipboard.": "In die Zwischenablage kopiert.",
    "Clipboard unavailable. Select and copy the text manually.": "Zwischenablage nicht verfügbar. Markiere und kopiere den Text manuell.",
    "Importing {0}…": "Importiere {0}…",
    "Cancel": "Abbrechen",
    "Import RAF": "RAF importieren",
    "Reading {0}…": "Lese {0}…",
    "Converting {0}…": "Konvertiere {0}…",
    "Writing the lap of {0}…": "Schreibe die Runde aus {0}…",
    "No full lap recovered from this RAF.": "In dieser RAF-Datei wurde keine vollständige Runde gefunden.",
    "Imported {0} lap(s) into {1}.": "{0} Runde(n) nach {1} importiert.",
    "Failed to read RAF: {0}": "RAF-Datei konnte nicht gelesen werden: {0}",
    "Unit": "Einheit",
    "What it is &amp; how to read it": "Bedeutung &amp; Interpretation",
    "Channel &amp; telemetry guide": "Kanal- &amp; Telemetriehilfe",
    (
        "This panel explains, in plain language, how to read every plot and what each channel "
        "measures. No telemetry background required."
    ): (
        "Hier erfährst du in einfachen Worten, wie du die Diagramme liest und was jeder Kanal "
        "misst. Vorkenntnisse in Telemetrie sind nicht nötig."
    ),
    "Key channels and how to read them": "Wichtige Kanäle und ihre Interpretation",
    "Channels by group": "Kanäle nach Gruppe",
    "Channel & telemetry guide": "Kanal- & Telemetriehilfe",
    "User manual": "Benutzerhandbuch",
    "Could not open user manual: {err}": "Benutzerhandbuch konnte nicht geöffnet werden: {err}",
    "User manual file not found: reinstalling the application should bring it back.": "Benutzerhandbuch nicht gefunden. Eine Neuinstallation sollte es wiederherstellen.",
    "Driver focus": "Fahrersicht",
    "Engineer focus": "Ingenieurssicht",
    "How to read it": "Interpretation",
    "Skins…": "Skins…",
    "Request skins": "Skins anfordern",
    "Pause the replay in LFS first to avoid a jump in playback.": (
        "Pausiere zuerst die Wiederholung in LFS, um einen Sprung in der Wiedergabe zu vermeiden."
    ),
    (
        "LFS will reload the replay at this pause point to request missing skins. Timing and "
        "selections may reset. High-resolution skins may cost LFS credits."
    ): (
        "LFS lädt die Wiederholung an der Pausenposition neu, um fehlende Skins anzufordern. "
        "Zeiten und Auswahl können zurückgesetzt werden. Hochauflösende Skins können "
        "LFS-Guthaben kosten."
    ),
    "Skin request sent to LFS.": "Skin-Anfrage an LFS gesendet.",
    "LFS accepted the skin request.": "LFS hat die Skin-Anfrage angenommen.",
    "Skin request failed.": "Skin-Anfrage fehlgeschlagen.",
    "The camera or alert has changed. Choose again.": "Die Kamera oder der Hinweis hat sich geändert. Wähle erneut.",
    ("These controls change the view in LFS. The map and tracked drivers stay independent."): (
        "Diese Steuerung ändert die Ansicht in LFS. Karte und verfolgte Fahrer bleiben "
        "unabhängig davon."
    ),
}
