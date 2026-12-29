"""Italian catalogue for Studio, overlay layers and Observer."""

IT: dict[str, str] = {
    "Choose laps": "Scegli giri",
    "Close the lap list (Esc)": "Chiudi l’elenco dei giri (Esc)",
    "Pin": "Fissa",
    "Keep the list on the left": "Mantieni l’elenco a sinistra",
    "Find a lap (Ctrl+L)": "Cerca un giro (Ctrl+L)",
    "Click to choose laps (Ctrl+L)": "Fai clic per scegliere i giri (Ctrl+L)",
    "vs L{n} (previous and best)": "vs L{n} (precedente e migliore)",
    "Corner time": "Tempo in curva",
    (
        "Time between the two edges of the numbered band. The time difference graph above the "
        "plots accumulates from the start of the lap."
    ): (
        "Tempo tra i due bordi della fascia numerata. Il grafico sopra le curve mostra il "
        "distacco accumulato dall’inizio del giro."
    ),
    "Minimum speed": "Velocità minima",
    "Lowest recorded speed inside this corner.": "Velocità più bassa registrata in questa curva.",
    "Full throttle after apex": "Pieno gas dopo il punto di corda",
    "Time with at least one wheel spinning inside this corner.": "Tempo trascorso in questa curva con almeno una ruota in pattinamento.",
    "Exit speed": "Velocità in uscita",
    "Speed at the end of the numbered band, at the same distance on both laps.": "Velocità alla fine della fascia numerata, alla stessa distanza nei due giri.",
    "Braking before apex": "Frenata prima del punto di corda",
    "Entry speed": "Velocità in ingresso",
    "Speed at the start of the numbered band, at the same distance on both laps.": "Velocità all’inizio della fascia numerata, alla stessa distanza nei due giri.",
    "Time with at least one wheel locked inside this corner.": "Tempo trascorso in questa curva con almeno una ruota bloccata.",
    (
        "Largest suspension travel of either wheel on this axle in the corner, from the 0.5th to "
        "the 99.5th percentile. This does not measure ground clearance."
    ): (
        "Escursione massima fra le due ruote dell’asse in questa curva, calcolata fra i "
        "percentili 0,5 e 99,5. Non misura l’altezza da terra."
    ),
    "Largest absolute body angle inside the corner, regardless of direction.": "Angolo massimo della scocca in valore assoluto nella curva, in entrambe le direzioni.",
    "Peak roll": "Rollio massimo",
    "Peak pitch": "Beccheggio massimo",
    "Slip balance": "Differenza di deriva",
    (
        "Median front minus rear slip angle within this band. Positive means more front slip, "
        "negative means more rear slip."
    ): (
        "Mediana della differenza di deriva in questa fascia (anteriore meno posteriore). Un "
        "valore positivo indica più deriva all’anteriore, uno negativo al posteriore."
    ),
    "Largest absolute lateral acceleration recorded in the corner.": "Accelerazione laterale massima registrata in curva, in valore assoluto.",
    ("Time with either wheel of this axle sliding sideways in this corner. Overlap counts once."): (
        "Tempo in cui almeno una ruota dell’asse scivola lateralmente in curva. Le "
        "sovrapposizioni si contano una volta sola."
    ),
    "Largest sector loss": "Perdita maggiore per settore",
    "{share} % of the total time lost on this lap": "{share} % del tempo totale perso in questo giro",
    "Matches the best in every sector.": "Eguagli il miglior tempo in ogni settore.",
    "Two flying laps are needed for comparison.": "Servono due giri lanciati per il confronto.",
    "Not a flying lap. Excluded from the comparison.": "Giro non lanciato. Escluso dal confronto.",
    "Select a lap in the table.": "Seleziona un giro nella tabella.",
    " (baseline)": " (riferimento)",
    " (compared)": " (a confronto)",
    "Largest high-speed share difference": "Scarto massimo della quota ad alta velocità",
    "No difference at this precision": "Nessuna differenza con questa precisione",
    "No wheel has data in both laps": "Nessuna ruota ha dati in entrambi i giri",
    "vs best L{n}": "vs migliore L{n}",
    "vs previous L{n}": "vs precedente L{n}",
    "2 laps · one interval": "2 giri · un intervallo",
    (
        "Choose a lap to compare its time with the fastest eligible lap. The previous lap is "
        "shown only when both laps are consecutive in the same session. A negative gap means "
        "faster."
    ): (
        "Scegli un giro per confrontarne il tempo con quello del giro valido più veloce. Il "
        "distacco dal precedente compare solo per due giri consecutivi della stessa sessione. Un "
        "valore negativo indica un guadagno."
    ),
    "Grip and load": "Aderenza e carico",
    "Slip events": "Eventi di slittamento",
    "Heat and load": "Temperatura e carico",
    "Turn-in": "Inserimento",
    "G-G · full lap": "G-G · giro completo",
    "Pedal response": "Risposta ai pedali",
    "Bias and lockup": "Ripartizione e bloccaggi",
    "Travel and damping": "Escursione e smorzamento",
    "Attitude and camber": "Assetto e campanatura",
    "Gear shifts": "Cambi marcia",
    "Corner exit": "Uscita di curva",
    "All charts": "Tutti i grafici",
    "Whole lap": "Giro completo",
    "Corner {n}": "Curva {n}",
    "Previous corner": "Curva precedente",
    "Next corner": "Curva successiva",
    "Manual zoom": "Zoom manuale",
    "Show or hide the time difference graph.": "Mostra o nascondi il grafico del distacco.",
    "{name} (saved)": "{name} (salvata)",
    "+ Add": "+ Aggiungi",
    "Solo chart": "Solo grafico",
    "Actions": "Azioni",
    "Assign to X": "Assegna a X",
    "Assign to Y": "Assegna a Y",
    "At cursor": "Al cursore",
    "Available ({n})": "Disponibili ({n})",
    "Δ time": "Δ tempo",
    "Δ speed": "Δ velocità",
    "Cursor readings": "Valori al cursore",
    "Group channels with matching units on one axis.": "Raggruppa su un asse i canali con la stessa unità di misura.",
    (
        "Move over a graph or use map playback. Each column shows the nearest sample at this "
        "distance or time. L1 is the reference. Choose a lap to compare without changing the "
        "curves. Values keep their units even on a 0–1 plot. A dash means there is no sample."
    ): (
        "Sposta il puntatore su un grafico o avvia la riproduzione sulla mappa. Ogni colonna "
        "mostra il campione più vicino alla distanza o all’istante indicato. L1 è il riferimento. "
        "Scegli un giro da confrontare senza modificare le curve. I valori conservano le proprie "
        "unità anche su un grafico da 0 a 1. Un trattino indica un campione assente."
    ),
    "Name, ID or unit…": "Nome, ID o unità…",
    "No matching channels": "Nessun canale corrispondente",
    "Selected": "Selezionati",
    "Show or hide the time difference against L1.": "Mostra o nascondi il distacco da L1.",
    "Unavailable in these laps": "Non disponibile in questi giri",
    "Use the last cursor sample instead of the lap mean.": "Usa l’ultimo campione al cursore al posto della media sul giro.",
    (
        "The difference from the reference is in percentage points. For example, 62% against 64% "
        "gives −2 pp."
    ): (
        "La differenza rispetto al riferimento è in punti percentuali. Ad esempio, il 62 % contro "
        "il 64 % dà −2 pp."
    ),
    "The signed difference is the selected lap minus the reference.": (
        "La differenza con segno si ottiene sottraendo il riferimento dal valore del giro "
        "selezionato."
    ),
    "Recorded lap": "Giro registrato",
    "Theoretical line": "Traiettoria teorica",
    "Theoretical line unavailable for {track}.": "Traiettoria teorica non disponibile per {track}.",
    "Draw a geometric estimate of the line through the circuit. It does not account for the car or the driver. Zoom the map to see where it runs on the road.": "Disegna una stima geometrica della traiettoria sul circuito. Non tiene conto dell’auto né del pilota. Ingrandisci la mappa per vedere dove passa sulla pista.",
    "Fit": "Adatta",
    "Show the entire track": "Mostra tutto il circuito",
    (
        "Solid lines are the selected laps. In lap colours, the highlighted lap sits on top. "
        "The white dashed line is a geometric estimate for the circuit. It does not account "
        "for the car or the driver. Time colours show the local change per 100 m. Zoom with "
        "the wheel or the + and − buttons. Drag to pan. Double-click to fit the track."
    ): (
        "Le linee continue rappresentano i giri selezionati. Con i colori dei giri, quello "
        "evidenziato appare in primo piano. La linea bianca tratteggiata è una stima "
        "geometrica della traiettoria che non tiene conto di auto o pilota. I colori del "
        "tempo indicano il guadagno o la perdita locale per 100 m. Usa la rotellina o i "
        "pulsanti + e − per lo zoom. Trascina la mappa per spostarla. Fai doppio clic per "
        "vedere tutto il circuito."
    ),
    "Select {n} visible": "Seleziona {n} visibili",
    "Clear selection": "Deseleziona tutto",
    "{n} selected": "{n} selezionate",
    "Click a row to select one capture. Use the boxes or Space to add or remove captures.": (
        "Fai clic su una riga per selezionare una registrazione. Usa le caselle o la barra "
        "spaziatrice per aggiungere o togliere registrazioni."
    ),
    "Select 1 visible": "Seleziona 1 visibile",
    "1 selected": "1 selezionata",
    "best sum − theoretical": "somma migliore − teorico",
    (
        "The difference between your best sector sum on one lap and the combination of the "
        "fastest sectors across laps. Zero means no time separates them at this precision."
    ): (
        "Differenza tra la migliore somma dei settori di un unico giro e la combinazione dei "
        "settori più veloci di tutti i giri. Zero indica che non c’è scarto con questa precisione."
    ),
    "pp": "pp",
    "Yes": "Sì",
    "No": "No",
    "Go to chart": "Vai al grafico",
    "Best sector sum": "Migliore somma dei settori",
    "Sector sum": "Somma dei settori",
    "equal distances": "distanze uguali",
    "Sector times": "Tempi di settore",
    (
        "The smallest sum of sectors from a single flying lap. Sector times use interpolated "
        "crossings, so the sum can differ from the recorded lap time."
    ): (
        "Somma minima dei tempi di settore di uno stesso giro lanciato. I tempi di passaggio sono "
        "interpolati, quindi la somma può differire dal tempo sul giro registrato."
    ),
    (
        "Each difference is in seconds against the best in its column. Select a heading to sort. "
        "The last column adds the sectors of that lap, while the last row combines the fastest "
        "sectors across laps."
    ): (
        "Ogni distacco è in secondi rispetto al miglior tempo della colonna. Seleziona "
        "un’intestazione per ordinare. L’ultima colonna somma i settori di quel giro e l’ultima "
        "riga combina i settori più veloci di tutti i giri."
    ),
    "Gap by sectors {gap} s": "Distacco sui settori {gap} s",
    "Change per lap": "Variazione per giro",
    "Read lap": "Esamina giro",
    "All laps": "Tutti i giri",
    (
        "Choose a lap to see its values beside each chart title. The vertical line marks the same "
        "lap on all charts."
    ): (
        "Scegli un giro per leggerne i valori accanto al titolo di ogni grafico. La linea "
        "verticale indica lo stesso giro su tutti i grafici."
    ),
    (
        "The dashed line is the best recorded lap. Hollow points are excluded from the average. "
        "Sector totals use interpolated crossing times and may differ slightly."
    ): (
        "La linea tratteggiata indica il miglior giro registrato. I punti vuoti sono esclusi "
        "dalla media. Le somme dei settori usano tempi di passaggio interpolati e possono variare "
        "leggermente."
    ),
    "Front left": "Anteriore sinistra",
    "Front right": "Anteriore destra",
    "Rear left": "Posteriore sinistra",
    "Rear right": "Posteriore destra",
    "Bars": "Barre",
    "Outline": "Contorno",
    "Showing the first two selected laps": "Primi due giri selezionati",
    "High speed": "Alta velocità",
    "Low speed": "Bassa velocità",
    "Excluded at 0 mm/s": "Esclusi a 0 mm/s",
    (
        "Bars compare corners and straights on the same scale. Left means time gained, right "
        "means time lost."
    ): (
        "Le barre confrontano curve e rettilinei sulla stessa scala. A sinistra il tempo "
        "guadagnato, a destra quello perso."
    ),
    "Captures": "Registrazioni",
    "Channels": "Canali",
    "Track map": "Mappa del circuito",
    "Elevation": "Altimetria",
    "Workspace: {path}": "Area di lavoro: {path}",
    "&File": "&File",
    "Open Workspace…": "Apri area di lavoro…",
    "Open folder…": "Apri cartella…",
    "Lap folder": "Cartella dei giri",
    "Lap folders": "Cartelle dei giri",
    "Lap folders…": "Cartelle dei giri…",
    "See the folders laps are saved in, create others and move laps between them.": (
        "Mostra le cartelle in cui vengono salvati i giri. Puoi crearne altre e spostare i giri dall’una all’altra."
    ),
    "Laps are saved here, in folders by circuit, car and stint. Click to see the folders, move laps or choose another place.": (
        "I giri vengono salvati qui, in cartelle per circuito, auto e stint. Fai clic per vedere le cartelle, spostare i giri o scegliere un’altra posizione."
    ),
    "Each lap is saved here as soon as it ends, in the folder of its circuit, its car and the start of its stint, for example:": (
        "Ogni giro viene salvato qui appena finisce, nella cartella del suo circuito, della sua auto e dell’inizio del suo stint. Per esempio:"
    ),
    "Change…": "Cambia…",
    "Folder": "Cartella",
    "New folder": "Nuova cartella",
    "New folder…": "Nuova cartella…",
    "Rename folder": "Rinomina cartella",
    "Rename…": "Rinomina…",
    "Name of the folder:": "Nome della cartella:",
    "A folder cannot have that name. These are not allowed:": (
        "Una cartella non può chiamarsi così. Caratteri non ammessi:"
    ),
    "That name is already taken there.": "Questo nome è già in uso lì.",
    "Show its laps": "Mostra i suoi giri",
    "Open in Explorer": "Apri in Esplora file",
    "Move to folder…": "Sposta in una cartella…",
    "Show only its folder": "Mostra solo la sua cartella",
    "Open its folder": "Apri la sua cartella",
    "Move the selected lap here": "Sposta qui il giro selezionato",
    "Move the selected laps here": "Sposta qui i giri selezionati",
    "Move the {n} selected laps here": "Sposta qui i {n} giri selezionati",
    "Select laps in the lap list first.": "Seleziona prima i giri nell’elenco.",
    "Files moved: {n}.": "File spostati: {n}.",
    "Files not moved: {n}. {why}": "File non spostati: {n}. {why}",
    "Organise captures": "Organizza registrazioni",
    "Organise captures…": "Organizza registrazioni…",
    "Organise": "Organizza",
    "Captures outside the folder of their circuit and car: {n}.": (
        "Registrazioni fuori dalla cartella del loro circuito e della loro auto: {n}."
    ),
    "Folders without laps left by earlier versions: {n}.": (
        "Cartelle senza giri lasciate da versioni precedenti: {n}."
    ),
    "They will be removed.": "Verranno eliminate.",
    "Folder now": "Cartella attuale",
    "Goes to": "Destinazione",
    "The marked captures go to the folder of their circuit, their car and the start of their stint. Files keep their names and none is replaced. Folders with a name of your own start unmarked.": (
        "Le registrazioni selezionate vanno nella cartella del loro circuito, della loro auto e dell’inizio del loro stint. I file mantengono il nome e nessuno viene sostituito. Le cartelle a cui hai dato tu il nome non sono selezionate all’inizio."
    ),
    "Captures that do not say their car or circuit, and stay: {n}.": (
        "Registrazioni che non indicano auto o circuito e restano dove sono: {n}."
    ),
    "Find lap CSVs in this folder and its subfolders. New captures go here too.": (
        "Cerca i file CSV dei giri in questa cartella e nelle sottocartelle. Qui vengono salvate "
        "anche le nuove registrazioni."
    ),
    "No laps match the filter.": "Nessun giro corrisponde al filtro.",
    "No laps found. Open a folder with lap CSVs or start a capture.": "Nessun giro trovato. Apri una cartella con i CSV dei giri o avvia una registrazione.",
    "Clear Lap Cache": "Svuota cache dei giri",
    "Import RAF…": "Importa RAF…",
    (
        "Convert an LFS RAF (Replay Analyser File) into per-lap CSVs inside the current "
        "workspace, ready for comparison."
    ): (
        "Converti un RAF di LFS (Replay Analyser File) in file CSV per giro nell’area di lavoro "
        "corrente, pronti per il confronto."
    ),
    "&Quit": "&Esci",
    "&View": "&Visualizza",
    "Reset Layout": "Ripristina disposizione",
    "&Language": "&Lingua",
    "{author} (wuu in LFS, naiqun in CESAV) created LFS Race Engineer, inspired by his experience as a member of the CESAV community and the BRM team.": "{author} (wuu su LFS, naiqun su CESAV) ha creato LFS Race Engineer ispirandosi alla sua esperienza come membro della comunità CESAV e del team BRM.",
    "LFS Race Engineer is free. If you want to support its development, you can send a donation to one of these addresses.": "LFS Race Engineer è gratuito. Se vuoi sostenerne lo sviluppo, puoi inviare una donazione a uno di questi indirizzi.",
    "JaumeAC (BRM) · Test driver and software tester": "JaumeAC (BRM) · Pilota collaudatore e tester dell’applicazione",
    # Studio appearance
    "&Personalization": "&Personalizzazione",
    "Skin": "Tema",
    "Aurora": "Aurora",
    "90s": "Anni 90",
    "Single-seater": "Monoposto",
    "Rally": "Rally",
    "Emerald": "Smeraldo",
    "Neon": "Neon",
    "Graphite": "Grafite",
    "Carbon": "Carbonio",
    "Blueprint": "Disegno tecnico",
    "Voltage": "Alta tensione",
    "Dark mode": "Scuro",
    "Light mode": "Chiaro",
    "Startup sound": "Suono di avvio",
    "Custom image": "Immagine personalizzata",
    "No image": "Nessuna immagine",
    "Choose image…": "Scegli immagine…",
    "Custom skin": "Tema personalizzato",
    "Edit custom skin…": "Modifica tema personalizzato…",
    "Based on": "Basato su",
    "Colours": "Colori",
    "Typefaces": "Caratteri",
    "Background": "Sfondo",
    "Panels": "Pannelli",
    "Menu bar": "Barra dei menu",
    "Accent": "Accento",
    "Text": "Testo",
    "Secondary text": "Testo secondario",
    "Menu text": "Testo del menu",
    "Titles": "Titoli",
    "Figures": "Cifre",
    "Start again from this design": "Ricomincia da questo tema",
    "Open skin file…": "Apri file del tema…",
    "Save skin file…": "Salva file del tema…",
    "LFS Race Engineer skin (*.lfsre-skin)": "Tema di LFS Race Engineer (*.lfsre-skin)",
    "This file is not a skin of LFS Race Engineer.": "Questo file non è un tema di LFS Race Engineer.",
    "The skin could not be saved. Check your storage space and permissions.": "Impossibile salvare il tema. Controlla lo spazio disponibile e i permessi.",
    "Low contrast: {first} on {second} ({ratio}:1)": "Contrasto basso: {first} su {second} ({ratio}:1)",
    "Colours with a meaning, such as faster and slower times or warnings, keep their hue. Studio only adjusts how light they are so that they stay readable. The map is never recoloured.": "I colori con un significato, come quelli dei tempi più veloci o più lenti e degli avvisi, mantengono la tonalità. Studio ne regola solo la luminosità perché restino leggibili. La mappa non viene mai ricolorata.",
    "Images (*.png *.jpg *.jpeg *.webp)": "Immagini (*.png *.jpg *.jpeg *.webp)",
    "Choose a PNG, JPG or WebP image up to 8 MB and 25 megapixels.": "Scegli un’immagine PNG, JPG o WebP di massimo 8 MB e 25 megapixel.",
    "The image could not be saved. Check your storage space and permissions.": "Impossibile salvare l’immagine. Controlla lo spazio disponibile e i permessi di scrittura.",
    "Configure LFS…": "Configura LFS…",
    "Set up OutSim, OutGauge and InSim automatically or follow the manual steps.": (
        "Configura automaticamente OutSim, OutGauge e InSim o segui la procedura manuale."
    ),
    "&Help": "&Aiuto",
    "Channel guide…": "Guida ai canali…",
    (
        "Open the telemetry guide: what each channel measures and how to read it, in plain "
        "language."
    ): (
        "Apri la guida alla telemetria, con una spiegazione semplice di cosa misura ogni canale e "
        "come leggerlo."
    ),
    "User manual…": "Manuale utente…",
    "About": "Informazioni",
    "Choose workspace folder": "Scegli la cartella dell’area di lavoro",
    "Capture folder unavailable": "Cartella delle registrazioni non disponibile",
    (
        "Could not open the capture folder.\n{path}\n{error}\n\nChoose another folder to continue "
        "or cancel to close LFS Race Engineer."
    ): (
        "Impossibile aprire la cartella delle registrazioni.\n{path}\n{error}\n\nScegli un’altra "
        "cartella per continuare o annulla per chiudere LFS Race Engineer."
    ),
    "Lap cache cleared: {n} files, {mb:.0f} MB freed.": "Cache dei giri svuotata: {n} file, {mb:.0f} MB liberati.",
    "Import RAF replay-analyser file": "Importa file RAF per l’analisi dei replay",
    "LFS RAF files (*.raf);;All files (*)": "File RAF di LFS (*.raf);;Tutti i file (*)",
    (
        "LFS Race Engineer {version}\nNative dockable analyser built on PySide6 + pyqtgraph."
        "\n\nOn Windows, open Configure LFS… to review and apply the changes to cfg.txt with "
        "LFS closed. Manual steps are also available.\nWhen starting LFS manually, type "
        "/insim {port} in the chat."
    ): (
        "LFS Race Engineer {version}\nAnalizzatore nativo con pannelli agganciabili, "
        "realizzato con PySide6 e pyqtgraph.\n\nSu Windows, con LFS chiuso, apri «Configura "
        "LFS…» per verificare e applicare le modifiche a cfg.txt. È disponibile anche la "
        "procedura manuale.\nSe avvii LFS manualmente, digita /insim {port} nella chat."
    ),
    "Language": "Lingua",
    (
        "Language: {language}. The change takes effect the next time the application starts; "
        "until then the interface stays as it is.\n\nRestart now?"
    ): (
        "Lingua: {language}. La modifica avrà effetto al prossimo avvio dell’applicazione. Fino "
        "ad allora l’interfaccia resterà invariata.\n\nRiavviare ora?"
    ),
    "Unexpected error": "Errore imprevisto",
    (
        "Something went wrong: {error}\n\nThe application will keep running. Details were written "
        "to:\n{path}"
    ): (
        "Si è verificato un errore: {error}\n\nL’applicazione rimarrà aperta. I dettagli sono "
        "stati salvati in:\n{path}"
    ),
    "Filter (file, car, track)…": "Filtra per file, auto o circuito…",
    "Refresh Captures": "Aggiorna registrazioni",
    "Refresh": "Aggiorna",
    "0 captures": "0 registrazioni",
    "{n} captures": "{n} registrazioni",
    "reading {n}…": "lettura di {n}…",
    "File": "File",
    "Type": "Tipo",
    "Car": "Auto",
    "Track": "Circuito",
    "Samples": "Campioni",
    "Lap (s)": "Giro (s)",
    "Dist (m)": "Dist. (m)",
    "Size (KB)": "Dim. (KB)",
    "Session": "Sessione",
    "Import": "Giro importato",
    "Lap": "Giro",
    "{lap} (partial)": "{lap} (parziale)",
    "{lap} (start)": "{lap} (partenza)",
    "Reading this capture…": "Lettura della registrazione…",
    "Session file: everything recorded in one run, not a lap.": "File di sessione con tutti i dati registrati in un’unica uscita, non un singolo giro.",
    "Not a whole lap: left out of averages and trends.": "Giro incompleto, escluso dalle medie e dalle tendenze.",
    "Lap time reported by LFS.": "Tempo sul giro fornito da LFS.",
    "Lap time measured in the file (LFS reported none).": "Tempo sul giro calcolato dal file in assenza del crono di LFS.",
    "The file has no telemetry samples.": "Il file non contiene campioni di telemetria.",
    "Clear all": "Deseleziona tutti",
    "Defaults": "Predefiniti",
    "Friction circle": "Cerchio di aderenza",
    (
        "Show the channels needed to read a friction-circle / g-g diagram: long+lat acceleration "
        "and per-wheel μ-use."
    ): (
        "Mostra i canali per leggere il cerchio di aderenza o diagramma G-G, con accelerazioni "
        "longitudinale e laterale e utilizzo di μ per ruota."
    ),
    "Load transfer": "Trasferimento di carico",
    "Show vertical-load per wheel plus longitudinal / lateral transfer.": "Mostra il carico verticale per ruota e i trasferimenti longitudinali e laterali.",
    "Expand": "Espandi",
    "Collapse": "Comprimi",
    "Saved channel selections. Pick one to apply it.": "Selezioni di canali salvate. Scegline una per applicarla.",
    "Save…": "Salva…",
    "Save the current channel selection as a named preset.": "Salva la selezione di canali corrente come preimpostazione con un nome.",
    "Delete": "Elimina",
    "Delete the selected preset.": "Elimina la preimpostazione selezionata.",
    "Preset:": "Preimpostazione:",
    "Maximum {n} channels at once — untick one before adding another.": "Massimo {n} canali alla volta. Deselezionane uno prima di aggiungerne un altro.",
    "{n} / {max} channels selected ({hidden} not in this list).": "{n} / {max} canali selezionati ({hidden} non in elenco).",
    "{n} / {max} channels selected.": "{n} / {max} canali selezionati.",
    "(no preset)": "(nessuna)",
    "Save preset": "Salva preimpostazione",
    "Tick at least one channel before saving a preset.": "Seleziona almeno un canale prima di salvare una preimpostazione.",
    "Save channel preset": "Salva preimpostazione dei canali",
    "Preset name (e.g. Qualifying, Race start, Brake balance):": "Nome della preimpostazione (es. Qualifiche, Partenza, Ripartizione frenata):",
    "Overwrite preset?": "Sovrascrivere la preimpostazione?",
    "A preset named ‘{name}’ already exists. Overwrite it?": "Esiste già una preimpostazione chiamata «{name}». Sovrascriverla?",
    "Delete preset?": "Eliminare la preimpostazione?",
    "Delete preset ‘{name}’?": "Eliminare la preimpostazione «{name}»?",
    "Channel": "Canale",
    "Units": "Unità",
    "Edit chart": "Modifica grafico",
    "Remove chart": "Rimuovi grafico",
    "Move chart up": "Sposta il grafico in alto",
    "Move chart down": "Sposta il grafico in basso",
    "Edit chart…": "Modifica grafico…",
    "Use “+ Add” to place a chart on this tab.": "Usa «+ Aggiungi» per inserire un grafico in questa scheda.",
    "View": "Vista",
    "Save all tabs and charts in this view. The lap files stay separate.": "Salva tutte le schede e i grafici di questa vista. I file dei giri restano separati.",
    "Save this view under another name.": "Salva questa vista con un altro nome.",
    "Delete this saved view. Built-in views cannot be deleted.": "Elimina questa vista salvata. Le viste integrate non si possono eliminare.",
    "Enlarge the active chart. Press again to restore the tab.": "Ingrandisci il grafico attivo. Premi di nuovo per ripristinare la scheda.",
    "Zoom and pan all graphs on this tab together.": "Sposta e ingrandisci insieme tutti i grafici della scheda.",
    "Show the whole lap on all graphs in this tab. Double-click a graph to reset its zoom.": (
        "Mostra il giro completo su tutti i grafici della scheda. Fai doppio clic su un grafico "
        "per ripristinarne lo zoom."
    ),
    "Save an image of the active chart with the car, track, laps and lap times.": "Salva un’immagine del grafico attivo con auto, circuito, giri e relativi tempi.",
    "Active chart…": "Grafico attivo…",
    "Whole tab…": "Intera scheda…",
    (
        "Save the active chart as a table with lap names, units and column details. Line graphs "
        "include each visible sample."
    ): (
        "Salva il grafico attivo come tabella con nomi dei giri, unità e dettagli delle colonne. "
        "I grafici a linee includono ogni campione visibile."
    ),
    "Active chart · all visible samples…": "Grafico attivo · tutti i campioni visibili…",
    "Double-click a tab to rename it. Drag to reorder.": "Fai doppio clic su una scheda per rinominarla. Trascinala per cambiare l’ordine.",
    "Unsaved view": "Vista non salvata",
    "Delete view": "Elimina vista",
    "Export chart as PNG": "Esporta grafico in PNG",
    "Export tab as PNG": "Esporta scheda in PNG",
    "Export chart data as CSV": "Esporta dati del grafico in CSV",
    "New tab": "Nuova scheda",
    "Tab name": "Nome della scheda",
    "Rename tab": "Rinomina scheda",
    "Rename tab…": "Rinomina scheda…",
    "Close tab": "Chiudi scheda",
    (
        "Start with the six tabs or choose Blank view. Select a chart and edit it in the Channels "
        "panel. The blue outline marks the active chart for export. Use + Add for another chart "
        "or tab. Save keeps all tabs and charts together so you can reuse them with other laps."
    ): (
        "Parti dalle sei schede o scegli Vista vuota. Seleziona un grafico e modificalo nel "
        "pannello Canali. Il bordo blu indica il grafico attivo per l’esportazione. Usa + "
        "Aggiungi per un altro grafico o una scheda. Salva mantiene insieme tutte le schede e i "
        "grafici per riutilizzarli con altri giri."
    ),
    "Save view": "Salva vista",
    "View name": "Nome della vista",
    "Select a chart to export first.": "Prima seleziona un grafico da esportare.",
    "This tab has nothing to export yet.": "In questa scheda non c’è ancora nulla da esportare.",
    "Load a lap and select channels before exporting.": "Carica un giro e seleziona i canali prima di esportare.",
    "Tab": "Scheda",
    "A view needs at least one tab.": "Una vista deve contenere almeno una scheda.",
    "This version cannot display charts of type ‘{kind}’.": "Questa versione non supporta i grafici di tipo «{kind}».",
    "Active chart · one row every {step} m…": "Grafico attivo · una riga ogni {step} m…",
    "Whole tab · one row every {step} m…": "Intera scheda · una riga ogni {step} m…",
    "Save changes to ‘{n}’ before switching views?": "Salvare le modifiche a «{n}» prima di cambiare vista?",
    "Saved view ‘{n}’.": "Vista «{n}» salvata.",
    "Delete the saved view ‘{n}’? This cannot be undone.": "Eliminare la vista salvata «{n}»? L’operazione è irreversibile.",
    "Deleted view ‘{n}’.": "Vista «{n}» eliminata.",
    "Save changes to ‘{n}’ before closing?": "Salvare le modifiche a «{n}» prima di chiudere?",
    "Remove the tab ‘{n}’ from this view?": "Rimuovere la scheda «{n}» da questa vista?",
    "Could not update this chart ({error}).": "Impossibile aggiornare il grafico ({error}).",
    "Could not open ‘{file}’ ({err}). The file is unchanged. Showing the standard view.": (
        "Impossibile aprire «{file}» ({err}). Il file è invariato. Viene mostrata la vista "
        "standard."
    ),
    "Tab {n}": "Scheda {n}",
    "Choose up to {n} channels per chart.": "Scegli fino a {n} canali per grafico.",
    "‘{n}’ is reserved for a built-in view. Choose another name.": "«{n}» è riservato a una vista integrata. Scegli un altro nome.",
    "A view named ‘{n}’ already exists. Replace it?": "Esiste già una vista chiamata «{n}». Sostituirla?",
    "Could not delete the view ({err}).": "Impossibile eliminare la vista ({err}).",
    "Tab 1": "Scheda 1",
    "Could not open the view ({err}).": "Impossibile aprire la vista ({err}).",
    "Could not update chart ‘{title}’ ({error}).": "Impossibile aggiornare il grafico «{title}» ({error}).",
    "Standard view": "Vista standard",
    "Blank view": "Vista vuota",
    "My charts": "I miei grafici",
    "Graph 1": "Grafico 1",
    "Pedals": "Pedali",
    "Pedal rates": "Velocità di azionamento dei pedali",
    "Overlap and coasting": "Freno e gas simultanei, rilascio",
    "Braking with steering input": "Frenata con sterzo",
    "Contact": "Contatto",
    "Longitudinal slip": "Slittamento longitudinale",
    "Slip angles": "Angoli di deriva",
    "Tyre power loss": "Potenza dissipata dagli pneumatici",
    "Tyre air temperature": "Temperatura dell’aria negli pneumatici",
    "Loads": "Carichi",
    "Load distribution": "Distribuzione del carico",
    "Axle compression": "Compressione per asse",
    "Compression difference": "Differenza di compressione",
    "Front wheel angles": "Angoli delle ruote anteriori",
    "Steering torque": "Coppia allo sterzo",
    "Steering rate": "Velocità di sterzata",
    "Steering reversals": "Inversioni dello sterzo",
    "Forces": "Forze",
    "Longitudinal forces": "Forze longitudinali",
    "Lateral forces": "Forze laterali",
    "Drivetrain": "Trasmissione",
    "Wheel rotation": "Rotazione delle ruote",
    "Indicated and ground speed": "Velocità indicata e al suolo",
    "Select X first, then Y in Channels.": "In Canali seleziona prima X, poi Y.",
    "Tick channels in the side panel or use the pencil to choose them.": "Spunta i canali nel pannello laterale o usa la matita per sceglierli.",
    "Title": "Titolo",
    "Graph": "Grafico",
    "Bar": "Barre",
    "XY scatter": "Dispersione XY",
    "Overlay traces": "Sovrapponi tracce",
    "Normalize traces (0–1)": "Normalizza tracce (0–1)",
    "X channel": "Canale X",
    "Y channel": "Canale Y",
    "{n} / {max} selected — over the limit.": "{n} / {max} selezionati — limite superato.",
    "{n} / {max} selected.": "{n} / {max} selezionati.",
    "An XY scatter needs one channel for each axis.": "Un grafico a dispersione XY richiede un canale per asse.",
    "Too many channels": "Troppi canali",
    "lap mean": "media sul giro",
    "value at {where}": "valore a {where}",
    "The bars follow the cursor of the graphs: move it over a graph.": "Le barre seguono il cursore dei grafici. Spostalo su un grafico.",
    "Overlaid": "Sovrapposte",
    "Norm.": "Norm.",
    "(no channels)": "(nessun canale)",
    "{first} (+{rest} more)": "{first} (+{rest} altri)",
    "Save": "Salva",
    "Save as…": "Salva con nome…",
    "X-axis: ": "Asse X: ",
    "Distance": "Distanza",
    "Time": "Tempo",
    "No laps selected": "Nessun giro selezionato",
    "Link X": "Collega X",
    "Zoom in": "Ingrandisci",
    "Zoom out": "Riduci",
    "Reset zoom": "Reimposta zoom",
    "Export PNG…": "Esporta PNG…",
    "Export graph as PNG": "Esporta grafico in PNG",
    "Export graph data as CSV": "Esporta dati del grafico in CSV",
    "No data to export in this view.": "Questa vista non contiene dati da esportare.",
    "Export CSV…": "Esporta CSV…",
    "Export a table by distance as CSV": "Esporta tabella per distanza in CSV",
    "A table by distance needs the x-axis set to Distance.": "Per una tabella per distanza, imposta l’asse X su Distanza.",
    "Reference: {lap}": "Riferimento: {lap}",
    (
        "The lap the others are compared with. To fix one for this car and track, right-click a "
        "lap in the Captures panel."
    ): (
        "Il giro con cui vengono confrontati gli altri. Per fissare il riferimento per questa "
        "auto e questo circuito, fai clic destro su un giro nel pannello Registrazioni."
    ),
    "Summary": "Riepilogo",
    "Analysis": "Analisi",
    "Included in averages": "Incluso nelle medie",
    "Counts for the best sectors": "Valido per i migliori settori",
    "Corner by corner": "Curva per curva",
    "Distances are measured from the apex. Brackets compare with the reference lap.": (
        "Le distanze si misurano dal punto di corda. Tra parentesi trovi il confronto con il giro "
        "di riferimento."
    ),
    (
        "The numbered bands match the corners on the map. Compare entry speed, the lowest speed "
        "and how much speed each lap carries out onto the straight."
    ): (
        "Le fasce numerate corrispondono alle curve sulla mappa. Confronta la velocità in "
        "ingresso, la minima e quella che riesci a portare sul rettilineo in ogni giro."
    ),
    "Throttle and brake": "Acceleratore e freno",
    (
        "Read the two pedals together. The space between releasing the brake and picking up the "
        "throttle shows where the car rolls freely. Compare that stretch with the reference."
    ): (
        "Osserva le tracce dei due pedali. Tra il rilascio del freno e la riapertura del gas "
        "l’auto procede per inerzia. Confronta questo tratto con il riferimento."
    ),
    (
        "The trace shows the angle of the steered wheels. Changes of direction within the same "
        "corner can reveal corrections. Compare them with speed and pedal use."
    ): (
        "La traccia mostra l’angolo delle ruote sterzanti. I cambi di direzione nella stessa "
        "curva possono indicare delle correzioni. Confrontali con la velocità e l’uso dei pedali."
    ),
    "Corner": "Curva",
    "In [km/h]": "Ingr. [km/h]",
    "Lowest [km/h]": "Min. [km/h]",
    "Out [km/h]": "Usc. [km/h]",
    "Brakes [m before]": "Freno [m prima]",
    "Slows [m before]": "Rallenta [m prima]",
    "Of another car only its positions are known: no pedals, steering or gear.": (
        "Di un’altra auto si conoscono solo le posizioni: niente pedali, sterzo né marcia."
    ),
    "Full throttle [m after]": "Pieno gas [m dopo]",
    "same metre": "stesso punto",
    "{n} m earlier": "{n} m prima",
    "{n} m later": "{n} m dopo",
    "About {title}": "Informazioni su {title}",
    "Corner {n} · Brakes {brake} · Full throttle {throttle}": "Curva {n} · Freno {brake} · Pieno gas {throttle}",
    "The apex is where the bend is tightest. Both laps use the same point.": (
        "Qui il punto di corda corrisponde al punto in cui la curva è più stretta. È lo stesso "
        "per entrambi i giri."
    ),
    "Brakes measures metres before the apex at the first brake input above 2 %.": (
        "Freno indica quanti metri prima del punto di corda premi per la prima volta il pedale "
        "del freno oltre il 2 %."
    ),
    (
        "Full throttle measures metres after the apex when the throttle reaches 98 % from minimum "
        "speed onwards. A negative value means before the apex."
    ): (
        "Pieno gas indica quanti metri dopo il punto di corda raggiungi il 98 % di acceleratore, "
        "a partire dalla velocità minima. Un valore negativo indica un punto prima della corda."
    ),
    (
        "Earlier or later in brackets compares your pedal position on the track with the "
        "reference lap. A dash means no point was detected. Speeds show the difference in km/h."
    ): (
        "«Prima» o «dopo» tra parentesi confronta il punto della pista in cui azioni il pedale "
        "con quello del giro di riferimento. Un trattino indica che non è stato rilevato alcun "
        "punto. Per le velocità lo scarto è in km/h."
    ),
    (
        "Past the limit lists seconds of locking, wheelspin and sliding by axle. The two axles "
        "can slide together. Reaching the grip limit alone does not count."
    ): (
        "Oltre il limite indica i secondi di bloccaggio, pattinamento e scivolamento per asse. "
        "Entrambi gli assi possono scivolare insieme. Il solo raggiungimento del limite di "
        "aderenza non conta."
    ),
    (
        "Time is the duration of this section. Δ shows time lost (+) or gained (−) against the "
        "reference."
    ): (
        "Tempo indica la durata del tratto. Δ indica il tempo perso (+) o guadagnato (−) rispetto "
        "al riferimento."
    ),
    (
        "At this distance, a positive value means time lost to the reference lap. A negative "
        "value means time gained."
    ): (
        "A questa distanza un valore positivo indica un ritardo sul giro di riferimento, uno "
        "negativo un vantaggio."
    ),
    "Past the limit [s]": "Oltre il limite [s]",
    "Δ ref [s]": "Δ rif. [s]",
    "Straights": "Rettilinei",
    "lock {seconds}": "bloccaggio {seconds}",
    "spin {seconds}": "pattinamento {seconds}",
    "front slide {seconds}": "scivolamento ant. {seconds}",
    "rear slide {seconds}": "scivolamento post. {seconds}",
    "Click a corner or select it and press Enter or Space to see it on the graphs and map.": (
        "Fai clic su una curva oppure selezionala e premi Invio o Spazio per vederla sui grafici "
        "e sulla mappa."
    ),
    "Observer": "Osservatore",
    "Live timing, driver tracking and map in your browser. Read-only by default.": (
        "Cronometraggio in diretta, monitoraggio dei piloti e mappa nel browser. Accesso in sola "
        "lettura per impostazione predefinita."
    ),
    "Browser access": "Accesso dal browser",
    "The observed driver's position and the number of cars in the standings.": "Posizione del pilota osservato e numero di auto in classifica.",
    "The lap of the observed driver. The leader may be on a different lap.": "Giro del pilota osservato. Il leader potrebbe essere su un giro diverso.",
    "Last lap and gap to this driver's best lap in this session.": "Ultimo giro e distacco dal miglior giro del pilota in questa sessione.",
    "Personal best and gap to the fastest lap of the session.": "Miglior tempo personale e distacco dal giro più veloce della sessione.",
    "Personal best": "Miglior tempo personale",
    "{gap} s to PB": "{gap} s dal personale",
    "{gap} s to fastest": "{gap} s dal più veloce",
    "Enable observer page": "Attiva pagina Osservatore",
    "Spectator": "Spettatore",
    "Director": "Regia",
    "LFS panel": "Pannello LFS",
    "Tyres (F9)": "Gomme (F9)",
    "Damage (F10)": "Danni (F10)",
    "Cycle": "Alterna",
    "Off": "Disattivato",
    "Choose the driver and view shown in LFS and the shared video.": "Scegli il pilota e la visuale da mostrare in LFS e nel video condiviso.",
    "Auto": "Auto",
    "Chase": "Inseguimento",
    "Cockpit": "Abitacolo",
    "Camera control unavailable": "Comandi telecamera non disponibili",
    "Watch": "Guarda",
    "TV": "TV",
    "Shots": "Riprese",
    "Front": "Frontale",
    "Side": "Laterale",
    "Low": "Radente",
    "Choose captions": "Scegli le grafiche",
    "Battle": "Lotta",
    "Captions": "Grafiche",
    "Show the standings, the driver on camera and its battle over the picture": "Mostra sull’immagine la classifica, il pilota in onda e la sua lotta",
    "Trackside": "Bordo pista",
    "Skip this camera": "Escludi questa telecamera",
    "For a camera with something in front of it: it is not used again on this track": "Per una telecamera con qualcosa davanti: non viene più usata su questo circuito",
    "Use all again": "Ripristina tutte",
    "Use again the cameras skipped on this track": "Usa di nuovo le telecamere escluse su questo circuito",
    "Aerial": "Aerea",
    "Choose a driver": "Scegli un pilota",
    "Driver ahead": "Pilota davanti",
    "Driver behind": "Pilota dietro",
    "On camera": "Inquadrato",
    "Waiting for LFS": "In attesa di LFS",
    "Click {button} within five minutes and the video connects by itself. In a page that is already open, enter the code in the {view} panel on Session.": (
        "Fai clic su {button} entro cinque minuti e il video si collega da solo. Se la pagina è già aperta, inserisci il codice nel pannello {view} della vista Sessione."
    ),
    "Hide floating controls": "Nascondi comandi mobili",
    "Share over the Internet": "Condividi via Internet",
    (
        "Share the link privately. You can authorize two browsers, one at a time. Each has its "
        "own code and a 10-minute window to join."
    ): (
        "Invia il link in privato. Puoi autorizzare due browser, uno alla volta. Ognuno ha il "
        "proprio codice e 10 minuti per collegarsi."
    ),
    "Add device": "Aggiungi dispositivo",
    "Device 1": "Dispositivo 1",
    "Device 2": "Dispositivo 2",
    "Two devices authorized": "Due dispositivi autorizzati",
    "Waiting for browser": "In attesa del browser",
    "Open the same link on the other device and request a new code.": "Apri lo stesso link sull’altro dispositivo e richiedi un nuovo codice.",
    "Guest code": "Codice dell’ospite",
    "Authorize": "Autorizza",
    (
        "Your guest clicks Request access and reads you the code. Enter it here and press "
        "Authorize within two minutes."
    ): (
        "L’ospite fa clic su Richiedi accesso e ti comunica il codice. Inseriscilo qui e premi "
        "Autorizza entro due minuti."
    ),
    "Private link for your guest": "Link privato per l’ospite",
    "1  ·  Creating your link…": "1  ·  Creazione del link…",
    "2  ·  Link ready to share": "2  ·  Link pronto da condividere",
    "3  ·  Enter the guest’s six digits here": "3  ·  Inserisci qui le sei cifre dell’ospite",
    "3  ·  Access requested. Enter the code here": "3  ·  Accesso richiesto. Inserisci qui il codice",
    "Private connection": "Connessione privata",
    "Let my guest choose the LFS driver and camera": "Consenti all’ospite di scegliere pilota e telecamera di LFS",
    (
        "A guest controls the shared camera. Clear the camera permission on their device to "
        "take back control."
    ): (
        "Un ospite controlla la telecamera condivisa. Per riprendere il controllo, revoca "
        "il permesso per la telecamera sul suo dispositivo."
    ),
    "Everyone sees the same view. Only one guest can control the camera at a time.": (
        "Tutti vedono la stessa inquadratura. Solo un ospite alla volta può controllare la "
        "telecamera."
    ),
    "Available when LFS allows spectator cameras and capture is off.": (
        "Disponibile quando LFS consente le telecamere da spettatore e la registrazione è "
        "disattivata."
    ),
    "Waiting for Cloudflare to publish the address. This can take several minutes.": "In attesa che Cloudflare pubblichi l’indirizzo. Potrebbero servire alcuni minuti.",
    "Connecting to Cloudflare…": "Connessione a Cloudflare…",
    "Waiting for your approval": "In attesa della tua autorizzazione",
    "The address is still unavailable. Try Create private link again.": "Indirizzo ancora non disponibile. Riprova con Crea link privato.",
    "Invalid or expired code. Check with your guest.": "Codice non valido o scaduto. Verificalo con l’ospite.",
    "Include live game video": "Includi il video del gioco in diretta",
    "Up to 1080p at 30 fps, depending on the game window and the connection.": "Fino a 1080p a 30 fps, in base alla finestra del gioco e alla connessione.",
    "Video requires the Windows video components.": "Il video richiede i componenti video di Windows.",
    "Create private link": "Crea link privato",
    "Copy private link": "Copia link privato",
    "Choose cloudflared.exe": "Scegli cloudflared.exe",
    "Cloudflare connector (cloudflared.exe cloudflared-windows-amd64.exe)": "Connettore Cloudflare (cloudflared.exe cloudflared-windows-amd64.exe)",
    "Get cloudflared": "Scarica cloudflared",
    "Share timing, the map and driver tracking.": "Condividi tempi, mappa e schede dei piloti.",
    "Only you direct the camera until you allow it.": (
        "Solo tu controlli la telecamera finché non dai il permesso."
    ),
    "The first device you authorize gets this permission as soon as LFS allows it. You can revoke it at any time.": (
        "Il primo dispositivo che autorizzi riceve questo permesso appena LFS lo consente. Puoi revocarlo in qualsiasi momento."
    ),
    "Invite my engineer before driving": "Invita il mio ingegnere prima di partire",
    (
        "Your engineer sees fuel, tyres and driver inputs while you drive. Restarting a race "
        "keeps the link active. Closing Studio ends it."
    ): (
        "L’ingegnere vede carburante, gomme e comandi mentre guidi. Il link rimane attivo se "
        "riavvii la gara e scade quando chiudi Studio."
    ),
    "The guest disconnected. Create a new link to share again.": "L’ospite si è disconnesso. Crea un nuovo link per riprendere la condivisione.",
    "Disconnect": "Disconnetti",
    "Disconnect from Observer? You’ll need the host’s approval to join again.": (
        "Disconnettersi dall’Osservatore? Per rientrare servirà l’autorizzazione di chi ti ha "
        "invitato."
    ),
    "Waiting for the driver": "In attesa del pilota",
    "Connection lost. Retrying…": "Connessione persa. Nuovo tentativo…",
    "Could not disconnect. Try again.": "Impossibile disconnettersi. Riprova.",
    "You’ve disconnected from Observer.": "Ti sei disconnesso dall’Osservatore.",
    (
        "Cloudflare carries the Observer page and data. Direct video shares both public IP "
        "addresses and may be blocked by some networks."
    ): (
        "La pagina e i dati dell’Osservatore passano da Cloudflare. Il video diretto espone gli "
        "indirizzi IP pubblici di entrambe le parti e alcune reti possono bloccarlo."
    ),
    "Disable local network access before inviting a remote guest.": "Disattiva l’accesso dalla rete locale prima di invitare un ospite via Internet.",
    "Stop local video sharing first.": "Prima interrompi la condivisione video locale.",
    "Choose the latest official cloudflared executable.": "Scegli l’ultima versione ufficiale dell’eseguibile cloudflared.",
    "Creating a temporary link…": "Creazione di un link temporaneo…",
    "Send the link privately via Discord or Telegram": "Invia il link in privato via Discord o Telegram",
    "This invitation expired. Create a new link.": "Invito scaduto. Crea un nuovo link.",
    "Waiting for the authorized browser…": "In attesa del browser autorizzato…",
    "Video with audio": "Video con audio",
    "Video without audio": "Video senza audio",
    "Guest connected": "Ospite connesso",
    "Link closed. Create a new invitation to share again.": "Link chiuso. Crea un nuovo invito per riprendere la condivisione.",
    "Could not create a protected link. Check cloudflared and the connection.": "Impossibile creare un link protetto. Controlla cloudflared e la connessione.",
    "Sharing stopped. The session, mode or connection changed.": "Condivisione interrotta per un cambio di sessione, modalità o connessione.",
    "Waiting for verified driver telemetry.": "In attesa della telemetria verificata del pilota.",
    "Select cloudflared on the game PC. Your guest only needs a browser.": "Seleziona cloudflared sul PC del gioco. All’ospite basta un browser.",
    "The guest can see the game window, including LFS menus and chat.": "L’ospite vede la finestra del gioco, inclusi i menu e la chat di LFS.",
    (
        "Watch Live for Speed live. Connecting video shares your public IP address with the host. "
        "Timing works without video."
    ): (
        "Guarda Live for Speed in diretta. La connessione video comunica il tuo indirizzo IP "
        "pubblico a chi ti ha invitato. I tempi funzionano anche senza video."
    ),
    "Watch live": "Guarda in diretta",
    (
        "Could not connect directly to the host. Check both networks or try again. Timing "
        "continues."
    ): (
        "Connessione diretta al PC di gioco non riuscita. Controlla entrambe le reti o riprova. "
        "Il cronometraggio continua."
    ),
    "This device is disconnected. Ask the host to invite you again.": "Dispositivo disconnesso. Chiedi un nuovo invito a chi ti ha inviato il link.",
    "Video requires a browser with WebRTC. Timing continues.": "Il video richiede un browser con WebRTC. Il cronometraggio continua.",
    "The host could not check a public IPv4 address for this browser. Turn off any VPN, proxy or WebRTC blocking, or try another browser or network. Timing continues.": "Il PC di gioco non ha potuto verificare un indirizzo IPv4 pubblico di questo browser. Disattiva VPN, proxy o blocco di WebRTC, oppure prova con un altro browser o un’altra rete. Il cronometraggio continua.",
    "The host's PC found no public address for the video. The host should check for a VPN or a firewall that blocks UDP. Timing continues.": "Il PC di gioco non ha trovato un indirizzo pubblico per il video. Chi ti ha invitato deve controllare che una VPN o un firewall non blocchi UDP. Il cronometraggio continua.",
    "The host's PC could not capture the Live for Speed window. It must be open and not minimized. Timing continues.": "Il PC di gioco non è riuscito a catturare la finestra di Live for Speed. Deve essere aperta e non ridotta a icona. Il cronometraggio continua.",
    "Video did not connect: the host's network uses a different public port for each destination, which direct video rarely gets through. Timing continues.": "Il video non si è connesso: la rete del PC di gioco usa una porta pubblica diversa per ogni destinazione, e il video diretto raramente la attraversa. Il cronometraggio continua.",
    "The video connection was lost. Try again. Timing continues.": "La connessione video si è interrotta. Riprova. Il cronometraggio continua.",
    "The host is not sharing audio.": "Chi ti ha invitato non sta condividendo l’audio.",
    "Follow on map": "Segui sulla mappa",
    "Launch LFS for spectating": "Avvia LFS come spettatore",
    "Choose LFS.exe": "Scegli LFS.exe",
    "Live sessions and replays. Starts LFS with Studio’s InSim port.": "Sessioni in diretta e replay. Avvia LFS con la porta InSim di Studio.",
    "Show pedals in LFS": "Mostra pedali in LFS",
    "Hide chase mirror": "Nascondi specchio in inseguimento",
    (
        "Studio applies only the selected options available in cfg.txt and restores them when LFS "
        "closes."
    ): (
        "Studio applica solo le opzioni selezionate presenti in cfg.txt e ne ripristina i valori "
        "originali alla chiusura di LFS."
    ),
    "Cockpit and Chase show the pedals. TV and Aerial hide them.": "I pedali sono visibili nelle viste Abitacolo e Inseguimento. TV e Aerea li nascondono.",
    "Cockpit mirrors stay unchanged.": "Gli specchietti nell’abitacolo restano invariati.",
    "Restore the pending setting before choosing another LFS installation.": "Ripristina l’impostazione in sospeso prima di scegliere un’altra installazione di LFS.",
    "Set the InSim host to this PC first.": "Prima imposta questo PC come host InSim.",
    "Choose the local LFS.exe file.": "Scegli il file LFS.exe locale.",
    "Studio could not save the LFS path.": "Studio non ha potuto salvare il percorso di LFS.",
    "Stop capture before launching LFS.": "Ferma la registrazione prima di avviare LFS.",
    "Studio could not start the LFS helper.": "Studio non ha potuto avviare il programma ausiliario per LFS.",
    "Checking for a pending LFS setting restore…": "Verifica delle impostazioni di LFS da ripristinare…",
    "Select a live session or a replay in LFS.": "Seleziona in LFS una sessione in diretta o un replay.",
    "The original LFS setting has been restored.": "Impostazione originale di LFS ripristinata.",
    "Another Studio helper is already watching LFS.": "Un altro programma ausiliario di Studio sta già monitorando LFS.",
    "LFS is already open. Close it before using this button.": "LFS è già aperto. Chiudilo prima di usare questo pulsante.",
    "Studio could not verify that LFS is closed.": "Studio non ha potuto verificare che LFS sia chiuso.",
    "Check the selected LFS.exe and the InSim port.": "Controlla il file LFS.exe selezionato e la porta InSim.",
    "LFS could not start. Check the selected LFS.exe.": "Impossibile avviare LFS. Controlla il file LFS.exe selezionato.",
    "OutGauge was changed separately. Studio kept the new value.": "OutGauge è stato modificato separatamente. Studio ha mantenuto il nuovo valore.",
    "Could not restore the LFS setting. Check cfg.txt with LFS closed and retry.": (
        "Impossibile ripristinare l’impostazione di LFS. Controlla cfg.txt con LFS chiuso e "
        "riprova."
    ),
    "Check the pending setting in cfg.txt before restarting LFS.": "Verifica l’impostazione in sospeso in cfg.txt prima di riavviare LFS.",
    "Driver inputs": "Comandi del pilota",
    (
        "Spectator timing only needs InSim. On Windows, Observer → Launch LFS for spectating "
        "enables it automatically."
    ): (
        "Per i tempi da spettatore basta InSim. Su Windows, Osservatore → Avvia LFS come "
        "spettatore lo attiva automaticamente."
    ),
    "Fastest lap": "Giro più veloce",
    "Pole": "Pole",
    "Ahead of personal best at the last split": "In vantaggio sul personale all’ultimo intertempo",
    "Behind personal best at the last split": "In ritardo sul personale all’ultimo intertempo",
    "Brake": "Freno",
    "Angle of the front wheels in degrees, with an arrow to the side they turn to. The drawing turns four times as far, so that you see small corrections.": "Angolo delle ruote anteriori in gradi, con una freccia verso il lato in cui girano. Il disegno gira quattro volte tanto, così vedi le piccole correzioni.",
    "Monitor": "Monitor",
    "Driver view": "Visuale del pilota",
    (
        "Select cockpit view in LFS and choose the game window. Watch live at up to 1080p and 30 "
        "fps. Stop video at any time without interrupting telemetry."
    ): (
        "Scegli la vista Abitacolo in LFS e seleziona la finestra del gioco. Guarda la diretta "
        "fino a 1080p e 30 fps. Puoi fermare il video in qualsiasi momento senza interrompere la "
        "telemetria."
    ),
    (
        "For local video, click Studio → Observer → Share LFS video on the PC running LFS. Enter "
        "the six-digit code shown in Studio here."
    ): (
        "Per il video locale, fai clic su Studio → Osservatore → Condividi video di LFS sul PC di "
        "gioco. Inserisci qui il codice di sei cifre mostrato da Studio."
    ),
    "Video help": "Guida al video",
    "Video code": "Codice video",
    "One device per code. You have five minutes to connect.": "Un dispositivo per codice. Hai cinque minuti per collegarti.",
    "Check the code in Studio. If it has expired, share again for a new one.": "Controlla il codice in Studio. Se è scaduto, condividi di nuovo per ottenerne un altro.",
    "Already paired. Stop video in Studio and share again to switch devices.": (
        "Dispositivo già associato. Per cambiarlo, ferma il video in Studio e condividilo di nuovo."
    ),
    "Too many attempts. Wait 30 seconds and check the code in Studio.": "Troppi tentativi. Attendi 30 secondi e controlla il codice in Studio.",
    "Ask your engineer": "Chiedi al tuo ingegnere",
    "Ask your engineer…": "Chiedi al tuo ingegnere…",
    "Connect your own assistant and ask it about your laps and your races.": "Connetti il tuo assistente e chiedigli dei tuoi giri e delle tue gare.",
    "Engineer's button": "Pulsante dell’ingegnere",
    "Close (Esc)": "Chiudi (Esc)",
    "{name} is asking to read your laps.": "{name} chiede di leggere i tuoi giri.",
    "Allow": "Consenti",
    "Not now": "Non ora",
    "Or install the plugin": "Oppure installa il plugin",
    "Looking for the assistants on this PC…": "Ricerca degli assistenti su questo PC…",
    "Your own assistant answers, with your laps in front of it. Which one do you use?": "Risponde il tuo assistente, con i tuoi giri davanti. Quale usi?",
    "Your own assistant answers, with your laps in front of it. None of these is on this PC yet: {names}. The web page of an assistant cannot read your laps.": "Risponde il tuo assistente, con i tuoi giri davanti. Su questo PC non c’è ancora nessuno di questi: {names}. La pagina web di un assistente non può leggere i tuoi giri.",
    "Its app for Windows, or Codex": "La sua app per Windows, o Codex",
    "Its app for Windows": "La sua app per Windows",
    "In VS Code or in a terminal": "In VS Code o in un terminale",
    "Google's, with Gemini": "Quello di Google, con Gemini",
    "In VS Code, its app or a terminal": "In VS Code, nella sua app o in un terminale",
    "Cursor, with its new name": "Cursor, con il suo nuovo nome",
    "With models that run on this PC": "Con modelli che girano su questo PC",
    "Another assistant": "Un altro assistente",
    "See how": "Come si fa",
    "In use": "In uso",
    "It will be able to read your laps and the live session and to open them in Studio, never to change them. What it reads goes to its provider, like what you write to it.": "Potrà leggere i tuoi giri e la sessione in diretta e aprirli in Studio, mai modificarli. Quello che legge va al suo fornitore, come quello che gli scrivi.",
    "The settings of {name} are not as expected. Nothing was changed in them.": "Le impostazioni di {name} non sono come previsto. Non è stato cambiato nulla.",
    "The settings of {name} could not be saved.": "Impossibile salvare le impostazioni di {name}.",
    "{name} could not do it: {detail}": "{name} non ci è riuscito: {detail}",
    "If your assistant takes MCP servers, add this one in its settings. Then close it and open it again.": "Se il tuo assistente accetta server MCP, aggiungi questo nelle sue impostazioni. Poi chiudilo e riaprilo.",
    "Settings for your assistant": "Impostazioni per il tuo assistente",
    "Copy": "Copia",
    "Done": "Fatto",
    "One step left: quit {name} completely, also with a right click on its icon next to the clock if it has one, and open it again.": "Manca un passaggio: chiudi del tutto {name}, anche con un clic destro sulla sua icona accanto all’orologio se c’è, e riaprilo.",
    "One step left: open a chat in {name}, press the hammer and switch on {entry}.": "Manca un passaggio: apri una chat in {name}, premi il martello e attiva {entry}.",
    "One step left: close your assistant and open it again.": "Manca un passaggio: chiudi il tuo assistente e riaprilo.",
    "{name} no longer has the connection in its settings.": "{name} non ha più la connessione nelle sue impostazioni.",
    "Connect again": "Riconnetti",
    "It can read all you have recorded, open or not.": "Può leggere tutto quello che hai registrato, aperto o no.",
    "It can read this session as it goes, and all you have recorded.": "Può leggere questa sessione in diretta e tutto quello che hai registrato.",
    "On screen: {lap}": "Sullo schermo: {lap}",
    "Lap {n}": "Giro {n}",
    "Write your question…": "Scrivi la tua domanda…",
    "Your question": "La tua domanda",
    "Ask": "Chiedi",
    "{name} opens with the question typed, and you send it.": "{name} si apre con la domanda già scritta, e sei tu a inviarla.",
    "The question is copied for you to paste it in {name}.": "La domanda viene copiata perché tu la incolli in {name}.",
    "The question is copied for you to paste it in your assistant.": "La domanda viene copiata perché tu la incolli nel tuo assistente.",
    "{name} is opening with your question. Send it there.": "{name} si sta aprendo con la tua domanda. Inviala lì.",
    "Your question is copied. Paste it in {name}.": "La tua domanda è copiata. Incollala in {name}.",
    "Your question is copied. Paste it in your assistant.": "La tua domanda è copiata. Incollala nel tuo assistente.",
    "Last question: {time}.": "Ultima domanda: {time}.",
    "Change assistant": "Cambia assistente",
    "Where do I lose time?": "Dove perdo tempo?",
    "I have a lap open in LFS Race Engineer. Where do I lose time in it, and what should I do differently?": "Ho un giro aperto in LFS Race Engineer. Dove perdo tempo, e che cosa dovrei fare diversamente?",
    "Compare it with my best": "Confrontalo con il mio migliore",
    "Compare the lap I have open in LFS Race Engineer with my best one with the same car and track. What changes between them?": "Confronta il giro che ho aperto in LFS Race Engineer con il mio migliore con la stessa auto sullo stesso circuito. Che cosa cambia fra i due?",
    "How is the stint going?": "Come va lo stint?",
    "Look in LFS Race Engineer at the stint of the lap I have open. How do the pace, the tyres and the fuel hold up?": "Guarda in LFS Race Engineer lo stint del giro che ho aperto. Come tengono il passo, le gomme e il carburante?",
    "Where can I improve most?": "Dove posso migliorare di più?",
    "Go over everything I have recorded in LFS Race Engineer. Where can I improve most as a driver?": "Passa in rassegna tutto quello che ho registrato in LFS Race Engineer. Dove posso migliorare di più come pilota?",
    "Which corners cost me time?": "Quali curve mi costano tempo?",
    "Look in LFS Race Engineer at the laps of my last stint. In which corners do I keep losing time, and why?": "Guarda in LFS Race Engineer i giri del mio ultimo stint. In quali curve continuo a perdere tempo, e perché?",
    "What should I practise?": "Su che cosa dovrei allenarmi?",
    "From what I have recorded in LFS Race Engineer, what should I practise today?": "In base a quello che ho registrato in LFS Race Engineer, su che cosa dovrei allenarmi oggi?",
    "How am I doing?": "Come sto andando?",
    "Look in LFS Race Engineer at the session I am driving. How am I doing, and what are the drivers around me doing?": "Guarda in LFS Race Engineer la sessione che sto correndo. Come sto andando, e che cosa fanno i piloti intorno a me?",
    "When should I stop?": "Quando mi fermo?",
    "With the live data of LFS Race Engineer, when should I make my pit stop, and what should I change in it?": "Con i dati in diretta di LFS Race Engineer, quando mi conviene fare la sosta ai box, e che cosa dovrei cambiare?",
    "How fast are the others?": "Che passo hanno gli altri?",
    "Look in LFS Race Engineer at the pace of the cars ahead of me and behind me in this session. How does it compare with mine?": "Guarda in LFS Race Engineer il passo delle auto davanti e dietro di me in questa sessione. Com’è rispetto al mio?",
    "Connect": "Connetti",
    "Connected": "Connesso",
    "Connecting…": "Connessione…",
    "Share video": "Condividi video",
    "Share video and audio": "Condividi video e audio",
    "Stop sharing": "Interrompi condivisione",
    "Enter this code on one trusted device to watch live with any audio you included.": (
        "Inserisci il codice su un dispositivo fidato per guardare la diretta con l’eventuale "
        "audio incluso."
    ),
    "Video link unavailable. Check the local network and use a new code.": "Link video non disponibile. Controlla la rete locale e usa un nuovo codice.",
    (
        "Choose the Live for Speed window. Video stays on this PC until you share it. Live "
        "sessions keep up to three minutes in memory."
    ): (
        "Scegli la finestra di Live for Speed. Il video resta su questo PC finché non lo "
        "condividi. In diretta si conservano fino a tre minuti in memoria."
    ),
    "Show LFS window": "Mostra finestra di LFS",
    "Stop video": "Ferma video",
    "Share LFS video": "Condividi video di LFS",
    "Stop sharing in the browser before starting another video.": "Interrompi la condivisione nel browser prima di avviare un altro video.",
    "Video code  {code}": "Codice video  {code}",
    (
        "Open the address above on one device. In the {view} panel on Session, enter the code "
        "and press Connect within five minutes."
    ): (
        "Apri l’indirizzo qui sopra su un dispositivo. Nel pannello {view} della vista Sessione, "
        "inserisci il codice e premi Connetti entro cinque minuti."
    ),
    "One device paired. To switch devices, stop video and share again.": "Un dispositivo associato. Per cambiarlo, ferma il video e condividilo di nuovo.",
    "If switching windows silences the game, enable “Sound when window is inactive” in the LFS sound options.": "Se il gioco diventa muto quando cambi finestra, attiva «Sound when window is inactive» nelle opzioni audio di LFS.",
    (
        "Choose whether to include audio, then share LFS video to get a one-use code. Timing "
        "works without a code."
    ): (
        "Scegli se includere l’audio, poi condividi il video di LFS per ottenere un codice "
        "monouso. Per i tempi non serve un codice."
    ),
    "Back 10 seconds": "Indietro di 10 secondi",
    "Forward 10 seconds": "Avanti di 10 secondi",
    "Resume playback": "Riprendi riproduzione",
    "Pause playback": "Metti in pausa",
    "Slow motion": "Rallentatore",
    "Playback position": "Posizione di riproduzione",
    "Delayed": "In differita",
    "Playing earlier footage. Return to live to control the LFS camera.": (
        "Stai guardando immagini precedenti. Torna in diretta per controllare la telecamera di LFS."
    ),
    "Live": "In diretta",
    "Return to live": "Torna in diretta",
    "Replay the lead-up to this event for {driver}": "Rivedi cosa è successo a {driver} prima di questo evento",
    "Focus in LFS": "Inquadra in LFS",
    "Permission needed": "Autorizzazione richiesta",
    "To direct from this PC, choose Spectator in Studio with capture stopped and click {button}.": (
        "Per curare la regia da questo PC, ferma la registrazione, scegli Spettatore in Studio e fai clic su {button}."
    ),
    "To direct from this device, tick {permission} in Studio, click {copy} and open that link here.": (
        "Per curare la regia da questo dispositivo, seleziona {permission} in Studio, fai clic su {copy} e apri qui il link."
    ),
    "The host can let this device choose the driver and the camera from Studio.": (
        "Chi ti ha inviato il link può consentire da Studio a questo dispositivo di scegliere il pilota e la telecamera."
    ),
    "Window sharing is unavailable. Try Chrome or Edge on the PC running LFS.": "Condivisione della finestra non disponibile. Prova Chrome o Edge sul PC di gioco.",
    "No window was shared.": "Nessuna finestra condivisa.",
    "Choose the LFS window instead of a screen or browser tab.": "Scegli la finestra di LFS anziché uno schermo o una scheda del browser.",
    "Video unavailable. Keep LFS open in windowed mode and try again.": "Video non disponibile. Tieni LFS aperto in modalità finestra e riprova.",
    "Window sharing ended.": "Condivisione della finestra terminata.",
    "Live video only. This browser could not buffer the last three minutes.": "Solo diretta. Il browser non ha potuto memorizzare gli ultimi tre minuti.",
    "That moment has left the buffer. Back to live.": "Quel momento non è più in memoria. Ritorno in diretta.",
    "LFS did not confirm the change": "LFS non ha confermato la modifica",
    "No active alerts": "Nessun avviso attivo",
    "Close camera panel": "Chiudi pannello telecamera",
    "First timed lap": "Primo giro cronometrato",
    "Covering the field": "Giro del gruppo",
    "Battle for P{pos}": "Lotta per la P{pos}",
    "Pit lane": "Corsia box",
    "Allow camera control": "Consenti controllo telecamera",
    "Allow next pit stop instructions (F12)": "Consenti istruzioni per la prossima sosta (F12)",
    "Let this engineer manage my pit stops (F12)": "Consenti a questo ingegnere di gestire le soste (F12)",
    "In a relay race, permission pauses in pit lane and during other drivers' turns.": (
        "Nelle gare a staffetta l’autorizzazione è sospesa in corsia box e durante i turni degli "
        "altri piloti."
    ),
    "Driver swap. Your engineer sees public timing only until you return.": "Cambio pilota. Fino al tuo ritorno l’ingegnere vedrà solo i tempi pubblici.",
    "Driver change": "Cambio pilota",
    "Driver swap · Public timing": "Cambio pilota · Tempi pubblici",
    "Tick this before you open the page to manage your next stop on this PC. Share the link only with your engineer. Anyone with the link can send instructions to LFS for your next stop.": (
        "Seleziona la casella prima di aprire la pagina per gestire la prossima sosta su questo PC. Condividi il link solo con il tuo ingegnere. Chiunque abbia il link può inviare a LFS istruzioni per la tua prossima sosta."
    ),
    "One device at a time. Changes go directly to LFS.": "Un dispositivo alla volta. Le modifiche vengono inviate direttamente a LFS.",
    "Copy pit control link": "Copia link comandi box",
    "Check the full tank capacity before converting percentages to litres.": "Verifica la capacità del serbatoio prima di convertire le percentuali in litri.",
    "Full tank for {car}: {litres} L": "Serbatoio pieno per {car}: {litres} L",
    "Copy control link": "Copia link di controllo",
    "Ticked when you open the page on this PC. To direct from another device, share the control link only with someone you trust. Untick to revoke both.": (
        "Si attiva quando apri la pagina su questo PC. Per curare la regia da un altro dispositivo, condividi il link di controllo solo con una persona di fiducia. Deseleziona la casella per revocare entrambi gli accessi."
    ),
    "To control the camera, enable the Observer page with capture stopped.": (
        "Per controllare la telecamera, ferma la registrazione e attiva la pagina Osservatore."
    ),
    "Ticked when you open the page on this PC. Guests need separate permission.": (
        "Si attiva quando apri la pagina su questo PC. Gli ospiti richiedono un’autorizzazione distinta."
    ),
    "Cars": "Auto",
    "Object": "Oggetto",
    "Yellow flag": "Bandiera gialla",
    "Blue flag": "Bandiera blu",
    "Spectate in LFS with InSim enabled and capture stopped.": "Entra in LFS come spettatore con InSim attivo e registrazione ferma.",
    (
        "Open the interactive camera panel over LFS. Join as a spectator with InSim enabled. No "
        "capture or browser is needed."
    ): (
        "Apri il pannello interattivo della telecamera sopra LFS. Entra come spettatore con "
        "InSim attivo e la registrazione ferma. Non serve aprire il browser."
    ),
    "Viewing mode": "Modalità di osservazione",
    "LFS launch options": "Opzioni di avvio di LFS",
    "Video and audio": "Video e audio",
    "Local permissions": "Permessi locali",
    (
        "Enable the Observer page to open it on this PC, share it on your network or "
        "create a private Internet link."
    ): (
        "Attiva la pagina dell’Osservatore per aprirla su questo PC, condividerla "
        "sulla tua rete o creare un link privato su Internet."
    ),
    "Available when Studio detects you driving in LFS.": (
        "Disponibile quando Studio rileva che stai guidando in LFS."
    ),
    "Start capture to enable Race engineer.": (
        "Avvia la registrazione per attivare la modalità Ingegnere di pista."
    ),
    "Race engineer": "Ingegnere di pista",
    (
        "Public timing and tracking for up to four drivers. Works while driving or spectating in "
        "LFS, without starting a capture."
    ): (
        "Tempi pubblici e monitoraggio di un massimo di quattro piloti. Funziona in LFS sia alla "
        "guida sia da spettatore, senza avviare la registrazione."
    ),
    (
        "Share your telemetry and optional cockpit video. You can invite your engineer "
        "before you drive."
    ): (
        "Condividi la telemetria e, se vuoi, il video dall’abitacolo. Puoi invitare il tuo "
        "ingegnere prima di scendere in pista."
    ),
    "Join a session in LFS and enable InSim. No capture is required.": "Entra in una sessione di LFS e attiva InSim. Non serve registrare.",
    "InSim connected": "InSim connesso",
    "Waiting for drivers on track.": "In attesa di piloti in pista.",
    "Allow access from my local network": "Consenti accesso dalla rete locale",
    (
        "If enabled, anyone on your network can view the page without a password. Windows may ask "
        "for permission."
    ): (
        "Se attivi questa opzione, chiunque sia sulla tua rete potrà vedere la pagina senza "
        "password. Windows potrebbe chiedere l’autorizzazione."
    ),
    "Open in browser": "Apri nel browser",
    "Page address": "Indirizzo della pagina",
    "Local network": "Rete locale",
    "Copied": "Copiato",
    "Copy address": "Copia indirizzo",
    "Copy addresses": "Copia indirizzi",
    "No local network address found. The address above works on this computer.": "Nessun indirizzo di rete locale trovato. L’indirizzo sopra funziona su questo computer.",
    "Inactive": "Inattivo",
    "Enable the page to follow the session in a browser.": "Attiva la pagina per seguire la sessione nel browser.",
    "Enable InSim in LFS for public timing. To share your telemetry, also start capture. Overlay-only mode works too.": (
        "Attiva InSim in LFS per vedere i tempi pubblici. Per condividere la telemetria, avvia anche l’acquisizione. Va bene anche la modalità solo overlay."
    ),
    "Data paused": "Dati in pausa",
    "The browser is showing the last update. Waiting for fresh data.": "Il browser mostra l’ultimo aggiornamento in attesa di nuovi dati.",
    "Available": "Disponibile",
    "Not served": "Pagina inattiva",
    "Not available: {error}": "Non disponibile: {error}",
    "It opens on this computer only.": "Si apre solo su questo computer.",
    "On this computer, use {local}": "Su questo computer usa {local}",
    "Live timing · LFS Race Engineer": "Tempi in diretta · LFS Race Engineer",
    "Classification": "Classifica",
    "Click to locate · Right-click to mark": (
        "Clic per localizzare · Clic destro per contrassegnare"
    ),
    "Tap to locate · Hold to mark": "Tocca per localizzare · Tieni premuto per contrassegnare",
    "Mark as {side}": "Contrassegna come {side}",
    "Clear {side}": "Libera {side}",
    "Improving laps": "Giri in miglioramento",
    "Cumulative time at the latest split compared with the same point on the reference lap.": "Tempo cumulato all’ultimo intertempo rispetto allo stesso punto del giro di riferimento.",
    "vs pole": "vs pole",
    "vs PB": "vs personale",
    "Highlights only": "Solo eventi principali",
    "No highlights in recent events": "Nessun evento di rilievo tra quelli recenti",
    "No events recorded yet": "Nessun evento registrato",
    "Actions unavailable": "Azioni non disponibili",
    "sets the fastest race lap in {time}": "segna il giro più veloce in gara in {time}",
    "takes provisional pole with {time}": "conquista la pole provvisoria con {time}",
    "sets the fastest practice time with {time}": "segna il miglior tempo nelle prove con {time}",
    "improves their personal best to {time}": "migliora il personale con {time}",
    "completes a lap in {time}": "completa un giro in {time}",
    "completes S{sector} in {time} s": "completa S{sector} in {time} s",
    "takes the race lead": "passa in testa alla gara",
    "enters the pit lane": "entra in corsia box",
    "leaves the pit lane": "esce dalla corsia box",
    "records pit stop {number}": "effettua la sosta numero {number}",
    "receives a penalty ({penalty})": "riceve una penalità ({penalty})",
    "no longer has a listed penalty ({penalty})": "non ha più una penalità in elenco ({penalty})",
    "makes contact with another car": "entra in contatto con un’altra auto",
    "hits an object": "urta un oggetto",
    "makes contact with the wall": "tocca il muro",
    "relative speed {speed} km/h": "velocità relativa {speed} km/h",
    "starts repairs in the pits": "inizia le riparazioni ai box",
    "finishes a pit stop with repairs": "completa una sosta con riparazioni",
    "retires from the session": "si ritira dalla sessione",
    "goes off course": "esce di pista",
    "receives a blue flag": "riceve bandiera blu",
    "is no longer shown a blue flag": "non riceve più bandiera blu",
    "is marked by a yellow flag": "è segnalato con bandiera gialla",
    "is no longer marked by a yellow flag": "non è più segnalato con bandiera gialla",
    "takes the chequered flag": "prende la bandiera a scacchi",
    "takes the chequered flag in P{pos}": "prende la bandiera a scacchi in P{pos}",
    "Grid P{pos}": "Griglia P{pos}",
    "Driver tracking": "Piloti seguiti",
    "Mark drivers on the map or in {view} to follow them here.": (
        "Contrassegna i piloti sulla mappa o in {view} per seguirli qui."
    ),
    "Map": "Mappa",
    "Drive-through penalty": "Penalità di drive-through",
    "Stop-go penalty": "Penalità di stop-and-go",
    "Time penalty {time}": "Penalità di tempo {time}",
    "Followed on map": "Seguito sulla mappa",
    "Car contact": "Contatto tra auto",
    "Object hit": "Urto contro un oggetto",
    "Wall contact": "Contatto con il muro",
    "Light": "Lieve",
    "Moderate": "Moderato",
    "Strong": "Forte",
    "Closing speed {speed} km/h": "Velocità di avvicinamento {speed} km/h",
    "Off course": "Fuori pista",
    "Retired": "Ritirato",
    "front": "anteriore",
    "rear": "posteriore",
    "front left": "anteriore sinistra",
    "front right": "anteriore destra",
    "rear left": "posteriore sinistra",
    "rear right": "posteriore destra",
    "minor bodywork": "carrozzeria, danni lievi",
    "major bodywork": "carrozzeria, danni gravi",
    "Engine damage": "Danni al motore",
    "Severe engine damage": "Gravi danni al motore",
    "Oil pressure warning": "Spia pressione olio",
    "Battery warning": "Spia batteria",
    "Low fuel": "Carburante in riserva",
    "Full map": "Mappa completa",
    "Observed driver": "Pilota osservato",
    "Gap": "Distacco",
    "Interval": "Intervallo",
    "Diff.": "Diff.",
    "Pits": "Box",
    "laps": "giri",
    "Qualifying": "Qualifiche",
    "Practice": "Prove",
    "Lap {lap} of {total}": "Giro {lap} di {total}",
    "Fastest lap {time} · {who}": "Giro più veloce {time} · {who}",
    "Pole {time} · {who}": "Pole {time} · {who}",
    "Session best {time} · {who}": "Miglior tempo {time} · {who}",
    "live": "in diretta",
    "Replay": "Replay",
    "Paused": "In pausa",
    "Waiting for the session…": "In attesa della sessione…",
    "Waiting for track or car positions…": "In attesa del circuito o delle posizioni delle auto…",
    "No signal from the application": "Nessun segnale dall’applicazione",
    "TRACK CLEAR": "PISTA LIBERA",
    "YELLOW FLAG": "BANDIERA GIALLA",
    "CHEQUERED FLAG": "BANDIERA A SCACCHI",
    "Ahead": "Davanti",
    "Behind": "Dietro",
    "Leader": "Leader",
    "To leader {gap}": "Dal leader {gap}",
    "Session best": "Miglior tempo di sessione",
    "To session best {gap}": "Dal migliore {gap}",
    "Finish ≈ {margin} laps": "Arrivo (giri) ≈ {margin}",
    "Performance": "Prestazioni",
    "3-lap avg.": "Med. 3 g.",
    "Front {change}": "Davanti {change}",
    "Rear {change}": "Dietro {change}",
    "Left {change}": "Sinistra {change}",
    "Right {change}": "Destra {change}",
    "Strategy": "Strategia",
    "Avg. / lap": "Media / giro",
    "Range": "Autonomia",
    "Against the driver's best lap, at this point of the track": "Rispetto al miglior giro del pilota in questo punto della pista",
    "{change}/lap": "{change}/g",
    "Previous best": "Personale precedente",
    "Sectors (s)": "Settori (s)",
    "S{n}": "S{n}",
    "Current lap in bright text, previous lap dimmed": "In evidenza il giro attuale, attenuato quello precedente",
    "This lap": "Questo giro",
    "against the best": "rispetto al migliore",
    "IN THE PITS": "AI BOX",
    "FINISHED": "GARA FINITA",
    "First place": "Primo posto",
    "Second place": "Secondo posto",
    "Third place": "Terzo posto",
    "Other cars": "Altre auto",
    "Lapped by leader": "Doppiato dal leader",
    "Use as the reference lap": "Usa come giro di riferimento",
    "Stop using it as the reference lap": "Rimuovi come giro di riferimento",
    "Only a whole lap of a known car and track can be one.": "Serve un giro completo con auto e circuito noti.",
    "Reference lap for this car and track.": "Giro di riferimento per questa auto e questo circuito.",
    "Lap:": "Giro:",
    "The lap the figures describe.": "Il giro a cui si riferiscono i valori.",
    "Select a lap in the Captures panel.": "Seleziona un giro nel pannello Registrazioni.",
    "ref {value}": "rif. {value}",
    "neutral": "neutro",
    "understeer": "sottosterzo",
    "oversteer": "sovrasterzo",
    "Handling balance": "Bilanciamento",
    "At the limit": "Al limite",
    (
        "Studio uses the LFS lap time when valid. Otherwise it measures the lap from the recording."
    ): (
        "Studio usa il tempo sul giro di LFS se valido. Altrimenti lo calcola dalla registrazione."
    ),
    (
        "Highest speed over the ground during the lap. Studio uses the speedometer if ground "
        "speed is unavailable."
    ): (
        "Massima velocità al suolo nel giro. Se non è disponibile, Studio usa quella del "
        "tachimetro."
    ),
    "Percentage of lap time with the throttle at 98 % or more.": "Percentuale del tempo sul giro con l’acceleratore al 98 % o più.",
    "Percentage of lap time with the brake pedal pressed beyond 2 %.": "Percentuale del tempo sul giro con il pedale del freno premuto oltre il 2 %.",
    (
        "Percentage of lap time when at least 95 % of the contact patch of any tyre is sliding (SlipFraction ≥ 0.95). Lock-up, wheelspin and lateral slide alerts require additional conditions."
    ): (
        "Percentuale del tempo sul giro in cui scivola almeno il 95 % dell’impronta a terra di uno pneumatico (SlipFraction ≥ 0,95). Gli avvisi di bloccaggio, pattinamento e scivolamento laterale richiedono altre condizioni."
    ),
    (
        "Estimated front slip angle minus rear slip angle, using the median from 0.5 g of lateral acceleration in either direction. Studio labels +0.5° and above as understeer, −0.5° and below as oversteer, and the range between them as neutral."
    ): (
        "Mediana della differenza stimata tra gli angoli di deriva (anteriore meno posteriore) da 0,5 g di accelerazione laterale in entrambe le direzioni. Studio indica sottosterzo da +0,5° in su, sovrasterzo da −0,5° in giù e comportamento neutro tra i due valori."
    ),
    (
        "Seconds with at least one wheel turning too slowly for the car’s speed, from 25 km/h. "
        "Even a partial lock-up counts."
    ): (
        "Secondi con almeno una ruota che gira troppo lentamente rispetto alla velocità "
        "dell’auto, a partire da 25 km/h. Contano anche i bloccaggi parziali."
    ),
    (
        "Seconds with at least one wheel spinning too fast for the car’s speed. If several wheels "
        "spin together, the time counts once."
    ): (
        "Secondi con almeno una ruota che gira troppo velocemente rispetto alla velocità "
        "dell’auto. I pattinamenti simultanei si contano una volta sola."
    ),
    (
        "Seconds with at least one tyre sliding sideways past its grip limit while the car is "
        "travelling at 10.8 km/h or more."
    ): (
        "Secondi con almeno uno pneumatico che scivola lateralmente oltre il limite di aderenza a "
        "una velocità di almeno 10,8 km/h."
    ),
    (
        "The air temperature inside each tyre is averaged over the last two seconds of the lap. "
        "This shows the hottest tyre and its average."
    ): (
        "Per ogni pneumatico si calcola la temperatura media dell’aria al suo interno negli "
        "ultimi due secondi del giro. Qui compaiono lo pneumatico più caldo e la sua media."
    ),
    (
        "Seconds with at least one front tyre sliding sideways past its grip limit. If both slide "
        "together, the time counts once."
    ): (
        "Secondi con almeno uno pneumatico anteriore che scivola lateralmente oltre il limite di "
        "aderenza. Se scivolano entrambi, il tempo si conta una volta sola."
    ),
    (
        "Seconds with at least one rear tyre sliding sideways past its grip limit. If both slide "
        "together, the time counts once."
    ): (
        "Secondi con almeno uno pneumatico posteriore che scivola lateralmente oltre il limite di "
        "aderenza. Se scivolano entrambi, il tempo si conta una volta sola."
    ),
    (
        "Lateral acceleration in either direction, in g. The 99th percentile reduces the effect "
        "of isolated spikes."
    ): (
        "Accelerazione laterale in entrambe le direzioni, in g. Il 99º percentile riduce "
        "l’effetto dei picchi isolati."
    ),
    "Percentage of lap time with at least 0.5 g of lateral acceleration in either direction.": (
        "Percentuale del tempo sul giro con almeno 0,5 g di accelerazione laterale in una delle "
        "due direzioni."
    ),
    (
        "Longitudinal deceleration in g. The 99th percentile reduces the effect of isolated spikes."
    ): "Decelerazione longitudinale in g. Il 99º percentile riduce l’effetto dei picchi isolati.",
    (
        "Each time the brake pedal goes above 2 %. Braking already in progress at the start of "
        "the lap counts once."
    ): (
        "Ogni volta che il pedale del freno supera il 2 %. Una frenata già in corso a inizio giro "
        "conta una volta."
    ),
    (
        "Seconds with at least one front wheel locking up at 25 km/h or more. If both lock "
        "together, the time counts once."
    ): (
        "Secondi con almeno una ruota anteriore bloccata a 25 km/h o più. Se si bloccano "
        "entrambe, il tempo si conta una volta sola."
    ),
    (
        "Seconds with at least one rear wheel locking up at 25 km/h or more. If both lock "
        "together, the time counts once."
    ): (
        "Secondi con almeno una ruota posteriore bloccata a 25 km/h o più. Se si bloccano "
        "entrambe, il tempo si conta una volta sola."
    ),
    (
        "Median percentage of the total braking force delivered by the front tyres when the brake "
        "pedal is pressed beyond 30 %."
    ): (
        "Percentuale mediana della forza frenante totale sviluppata dagli pneumatici anteriori "
        "quando il pedale del freno supera il 30 %."
    ),
    (
        "Suspension travel in mm at the front wheel that moved the most. The lowest and highest "
        "0.5 % of readings are excluded."
    ): (
        "Escursione della sospensione in mm sulla ruota anteriore che si è mossa di più. Si "
        "esclude lo 0,5 % dei valori più alti e lo 0,5 % di quelli più bassi."
    ),
    (
        "Suspension travel in mm at the rear wheel that moved the most. The lowest and highest "
        "0.5 % of readings are excluded."
    ): (
        "Escursione della sospensione in mm sulla ruota posteriore che si è mossa di più. Si "
        "esclude lo 0,5 % dei valori più alti e lo 0,5 % di quelli più bassi."
    ),
    (
        "Degrees of body roll per g of lateral acceleration. The median uses corners in both "
        "directions from 0.5 g."
    ): (
        "Gradi di rollio della scocca per g di accelerazione laterale. La mediana considera le "
        "curve in entrambe le direzioni da 0,5 g in su."
    ),
    "Highest engine speed recorded during the lap, in revolutions per minute.": "Massimo regime del motore registrato nel giro, in giri al minuto.",
    "Share of lap time with both throttle and brake at 2 % or less, at any speed. The coasting channel requires both pedals below 5 % and a speed above 3 m/s.": "Percentuale del tempo sul giro con acceleratore e freno al 2 % o meno, a qualsiasi velocità. Il canale di marcia per inerzia richiede entrambi i pedali sotto il 5 % e una velocità superiore a 3 m/s.",
    (
        "Number of changes from one engaged gear to another. Passing through neutral adds no "
        "extra change."
    ): (
        "Numero di passaggi da una marcia inserita a un’altra. Il passaggio per la folle non "
        "aggiunge una cambiata."
    ),
    (
        "Fuel level at the start of the lap minus the level at the end, as a percentage of the "
        "full tank."
    ): (
        "Livello del carburante a inizio giro meno quello a fine giro, in percentuale della "
        "capacità del serbatoio."
    ),
    "Locked": "Bloccaggio",
    "Wheelspin": "Pattinamento",
    "Sliding": "Scivolamento",
    "Hottest tyre": "Gomma più calda",
    "Tyre contact patch slip": "Slittamento dell’impronta a terra",
    (
        "LFS reports the share of the tyre contact patch that is sliding. A reading of 95% or "
        "more counts towards time at the grip limit. Check the three event charts to see whether "
        "a wheel also locked, spun or slid sideways."
    ): (
        "LFS indica quale parte dell’impronta dello pneumatico scivola. Dal 95 % in su si conta "
        "il tempo al limite di aderenza. Controlla i tre grafici degli eventi per verificare se "
        "una ruota si è anche bloccata, ha pattinato o è scivolata lateralmente."
    ),
    "Locked under braking": "Bloccaggio in frenata",
    (
        "Each filled lane marks a wheel braking hard enough to turn too slowly for the car’s "
        "speed. Compare the first affected wheel with the brake pedal trace. Simultaneous events "
        "count once in the lap total."
    ): (
        "Ogni fascia colorata segnala una ruota che in frenata gira troppo lentamente rispetto "
        "alla velocità dell’auto. Confronta la prima ruota interessata con la traccia del freno. "
        "Nel totale sul giro i bloccaggi simultanei si contano una volta sola."
    ),
    (
        "A filled lane marks a wheel spinning too fast for the car’s speed. Check when it starts "
        "relative to throttle application and how long it lasts on corner exit."
    ): (
        "Una fascia colorata indica che la ruota gira troppo in fretta rispetto alla velocità "
        "dell’auto. Controlla quando inizia il pattinamento rispetto all’apertura del gas e "
        "quanto dura in uscita di curva."
    ),
    "Sliding sideways": "Scivolamento laterale",
    (
        "A filled lane marks excessive sideways slip. Compare the front and rear lanes at the "
        "same distance to see which axle starts sliding first."
    ): (
        "Una fascia colorata indica uno scivolamento laterale eccessivo. Confronta le fasce "
        "anteriori e posteriori alla stessa distanza per vedere quale asse inizia a scivolare per "
        "primo."
    ),
    "Tyre temperature": "Temperatura gomme",
    (
        "Air temperature inside the four tyres changes gradually. Compare the left and right "
        "tyres of each axle at the same point. The hottest tyre figure above averages the last "
        "two seconds."
    ): (
        "La temperatura dell’aria nei quattro pneumatici varia gradualmente. Confronta destra e "
        "sinistra di ogni asse nello stesso punto della pista. L’indicatore della gomma più calda "
        "usa la media degli ultimi due secondi."
    ),
    "Load on each tyre": "Carico su ogni pneumatico",
    (
        "The four plots share a scale. Watch where load moves from the rear wheels to the front "
        "under braking, or between sides in a corner. Read it alongside the grip and slip traces."
    ): (
        "I quattro grafici hanno la stessa scala. Osserva dove il carico passa dalle ruote "
        "posteriori alle anteriori in frenata o da un lato all’altro in curva. Confrontalo con le "
        "tracce di aderenza e slittamento."
    ),
    "Balance in corners": "Bilanciamento in curva",
    "Front sliding": "Scivolamento anteriore",
    "Rear sliding": "Scivolamento posteriore",
    "Peak lateral": "Picco laterale",
    "In corners": "In curva",
    "Slip angle balance": "Bilanciamento degli angoli di deriva",
    (
        "Estimated front slip angle minus rear slip angle. Positive values mean more slip at the "
        "front. The lap summary uses the median where lateral acceleration reaches at least 0.5 g "
        "in either direction."
    ): (
        "Per ogni asse si calcola la media di |tan(α)| delle due ruote. Per piccoli angoli, la "
        "media anteriore meno quella posteriore stima la differenza di deriva. Il riepilogo del "
        "giro usa la mediana dei campioni con almeno 0,5 g di accelerazione laterale in una "
        "delle due direzioni."
    ),
    "Measured and theoretical rotation": "Rotazione misurata e teorica",
    (
        "Compare the measured and theoretical rates of rotation in the same turn. When both have "
        "the same sign, the line farther from zero represents faster rotation. The theoretical "
        "trace is an estimate based on steering and speed."
    ): (
        "Confronta la velocità di imbardata misurata e quella teorica nella stessa curva. A "
        "parità di segno, la linea più lontana da zero indica la rotazione più rapida. La traccia "
        "teorica è stimata in base a sterzo e velocità."
    ),
    (
        "Compare wheel angle and rotation at the same speed. More steering with little extra "
        "rotation can indicate understeer. Confirm it against front and rear slip."
    ): (
        "Confronta l’angolo delle ruote e la rotazione a parità di velocità. Se aumentando lo "
        "sterzo la rotazione aumenta di poco, può esserci sottosterzo. Verificalo con la deriva "
        "anteriore e posteriore."
    ),
    "Sideslip of the car": "Angolo di assetto",
    (
        "This angle measures how far the direction of travel differs from the direction the car "
        "points. Compare its peaks with steering corrections and rear slip."
    ): (
        "Questo angolo misura lo scarto fra la direzione di marcia e quella verso cui punta "
        "l’auto. Confronta i picchi con le correzioni dello sterzo e la deriva posteriore."
    ),
    (
        "Each dot is one sample. Horizontal distance from the centre shows cornering. Vertical "
        "distance shows acceleration or braking. The outline shows the combinations reached on "
        "these laps."
    ): (
        "Ogni punto è un campione. La distanza orizzontale dal centro indica l’accelerazione in "
        "curva, quella verticale l’accelerazione o la frenata. Il contorno mostra le combinazioni "
        "raggiunte in questi giri."
    ),
    "Peak braking": "Picco di frenata",
    "On the brakes": "In frenata",
    "Brake applications": "Frenate",
    "Front locked": "Bloccaggio anteriore",
    "Rear locked": "Bloccaggio posteriore",
    "Front share of braking": "Quota di frenata anteriore",
    (
        "Compare the speed before braking and the minimum in the corner. Use the pedal trace to "
        "separate lifting off the throttle from applying the brakes."
    ): (
        "Confronta la velocità prima della frenata con la minima in curva. Usa la traccia dei "
        "pedali per distinguere il rilascio del gas dalla frenata."
    ),
    (
        "Follow the first rise, peak and release. Compare the release with turn-in and check "
        "whether any wheel locks during the same interval."
    ): (
        "Segui la salita iniziale, il picco e il rilascio. Confronta il rilascio con "
        "l’inserimento in curva e verifica se qualche ruota si blocca nello stesso intervallo."
    ),
    "Longitudinal acceleration": "Accelerazione longitudinale",
    (
        "Negative values mean slowing down and positive values mean speeding up. The peak braking "
        "tile shows the magnitude as a positive number. Compare the trace with the pedal to "
        "distinguish braking from lifting off."
    ): (
        "I valori negativi indicano decelerazione, quelli positivi accelerazione. Il picco di "
        "frenata è espresso in valore assoluto. Confronta la traccia con quella del pedale per "
        "distinguere una frenata dal rilascio del gas."
    ),
    "Front share of the braking force": "Quota anteriore della forza frenante",
    (
        "The measured front braking force is shown as a share of the total. Compare the straight "
        "part of braking with turn-in. The summary uses samples above 30% brake input."
    ): (
        "La forza frenante anteriore misurata è espressa come quota del totale. Confronta la fase "
        "di frenata in rettilineo con l’inserimento. Il riepilogo usa campioni con il pedale del "
        "freno oltre il 30 %."
    ),
    "Brake power": "Potenza frenante",
    (
        "Estimated braking power in kW, based on tyre force and speed when the brake pedal "
        "exceeds 5%. Compare peak power and duration at similar entry speeds. This does not "
        "measure brake temperature."
    ): (
        "Con il pedale del freno oltre il 5 %, Studio moltiplica la forza longitudinale netta "
        "degli pneumatici che si oppone al moto per la velocità dell’auto. Confronta il picco "
        "di potenza in kW e la durata della frenata a velocità d’ingresso simili. Non misura la "
        "temperatura dei freni."
    ),
    "Front travel used": "Escursione anteriore usata",
    "Rear travel used": "Escursione posteriore usata",
    "Roll per g": "Rollio per g",
    "Suspension travel": "Escursione sospensioni",
    (
        "Compare each wheel’s compression through the same corner. Repeated flat peaks can "
        "indicate restricted travel. Check damper speed and tyre load before drawing conclusions."
    ): (
        "Confronta la compressione a ogni ruota nella stessa curva. Picchi ripetuti con sommità "
        "piatta possono indicare un’escursione limitata. Prima di trarre conclusioni, verifica la "
        "velocità dell’ammortizzatore e il carico sullo pneumatico."
    ),
    "Damper speed": "Velocità ammortizzatore",
    (
        "Positive values indicate compression and negative values rebound. A short spike at one "
        "wheel may coincide with a kerb. Compare with the travel trace at that distance."
    ): (
        "Valori positivi indicano compressione, negativi estensione. Un picco breve su una ruota "
        "può coincidere con un cordolo. Confrontalo con la traccia dell’escursione alla stessa "
        "distanza."
    ),
    "Roll and pitch of the body": "Rollio e beccheggio della scocca",
    (
        "Roll describes side-to-side lean and pitch describes front-to-rear tilt. Compare roll "
        "with changes of direction and pitch with braking and acceleration."
    ): (
        "Il rollio è l’inclinazione laterale della scocca, il beccheggio quella longitudinale. "
        "Confronta il rollio con i cambi di direzione e il beccheggio con frenate e accelerazioni."
    ),
    "Camber to the road": "Campanatura rispetto alla pista",
    (
        "This is the angle of each wheel relative to the road as the car moves. Compare the "
        "outside wheels under similar load in left and right turns."
    ): (
        "Angolo di ogni ruota rispetto alla pista mentre l’auto è in movimento. Confronta le "
        "ruote esterne con carichi simili nelle curve a destra e a sinistra."
    ),
    "Highest revs": "Regime massimo",
    "At full throttle": "A pieno gas",
    "On neither pedal": "Pedali rilasciati",
    "Gear changes": "Cambiate",
    "Fuel used": "Carburante consumato",
    (
        "Read speed from the exit of a corner to the next braking point. Compare with throttle, "
        "revs and gear to see where the speed difference starts."
    ): (
        "Segui la velocità dall’uscita di curva alla frenata successiva. Confrontala con "
        "acceleratore, regime e marcia per individuare dove inizia la differenza di velocità."
    ),
    "Revs": "Regime",
    (
        "Compare the revs before and after each shift. Check the gear trace to distinguish a "
        "shift from a lift or a change in wheelspin."
    ): (
        "Confronta il regime prima e dopo ogni cambiata. Verifica la traccia della marcia per "
        "distinguere una cambiata da un rilascio o da una variazione del pattinamento."
    ),
    (
        "Each step is a gear change. Zero is neutral and −1 is reverse. Compare the shift "
        "positions with speed and revs on both laps."
    ): (
        "Ogni salto fra due livelli indica una cambiata. Zero corrisponde alla folle e −1 alla "
        "retromarcia. Confronta i punti di cambiata, la velocità e il regime nei due giri."
    ),
    (
        "Compare the first application and the point where you reach full throttle. Check "
        "wheelspin alongside the throttle trace on corner exit."
    ): (
        "Confronta il primo tocco sull’acceleratore e il punto in cui raggiungi il pieno gas. In "
        "uscita di curva verifica il pattinamento insieme alla traccia dell’acceleratore."
    ),
    "telemetry export": "esportazione della telemetria",
    "Title: {title}": "Titolo: {title}",
    "Content: {content}": "Contenuto: {content}",
    "Car: {car}": "Auto: {car}",
    "Track: {track}": "Circuito: {track}",
    "Laps:": "Giri:",
    "Columns:": "Colonne:",
    "Notes:": "Note:",
    "lap": "giro",
    "name of the lap, as listed above": "nome del giro come nell’elenco sopra",
    "reference lap": "giro di riferimento",
    "lap time {time}": "tempo sul giro {time}",
    "starts from the grid": "partenza dalla griglia",
    "not a complete lap": "giro incompleto",
    "whole lap": "giro completo",
    "from {lo} to {hi} {unit}": "da {lo} a {hi} {unit}",
    "X axis: distance on the lap in metres, 0 at the finish line": "Asse X: distanza sul giro in metri, 0 sul traguardo",
    "X axis: time in seconds from the first sample of the file": "Asse X: tempo in secondi dal primo campione del file",
    "position on the lap, metres from the finish line": "posizione sul giro in metri dal traguardo",
    "seconds from the first sample of the file": "secondi dal primo campione del file",
    "where the step of {step} m starts on the lap, metres from the finish line": "inizio del tratto di {step} m sul giro, in metri dal traguardo",
    "Lap clock [s]": "Cronometro giro [s]",
    "seconds since the finish line when the car enters the step": "secondi dal passaggio sul traguardo all’ingresso nel tratto",
    (
        "time lost (+) or gained (-) to the reference lap up to this position; where it rises the "
        "lap is losing time, where it falls it is gaining"
    ): (
        "tempo perso (+) o guadagnato (-) rispetto al riferimento fino a questo punto. Dove la "
        "curva sale si perde tempo, dove scende se ne guadagna"
    ),
    "1 = yes, 0 = no": "1 = sì, 0 = no",
    "(capture column: {column})": "(colonna della registrazione: {column})",
    "(capture column: {column}, stored in {unit})": "(colonna della registrazione: {column}, salvata in {unit})",
    "every sample of the stretch in view, one row per sample and lap": "ogni campione del tratto visibile, una riga per campione e per giro",
    "every sample of the laps as a point, one row per sample and lap": "ogni campione dei giri come punto, una riga per campione e per giro",
    "the mean of each channel over the lap, one row per lap": "media di ciascun canale sul giro, una riga per giro",
    "the value of each channel at {where}, one row per lap": "valore di ciascun canale a {where}, una riga per giro",
    (
        "one row for every {step} m of each lap: the mean of each channel over the step, the lap "
        "clock and the time lost or gained to the reference lap"
    ): (
        "una riga ogni {step} m per ciascun giro con media dei canali sul tratto, cronometro del "
        "giro e tempo perso o guadagnato rispetto al riferimento"
    ),
    (
        "A yes/no column is 1 when it was on at any moment of the step; a gear is the one engaged "
        "at the end of the step."
    ): (
        "Una colonna sì/no vale 1 se il segnale è stato attivo in un punto qualsiasi del tratto. "
        "La marcia è quella inserita alla fine del tratto."
    ),
    (
        "Values are in the units shown, not in those of the capture file; the capture column of "
        "each is named above."
    ): (
        "I valori usano le unità indicate, non quelle del file di registrazione. Le colonne "
        "corrispondenti del file sono elencate sopra."
    ),
    "FL, FR, RL, RR: front left, front right, rear left and rear right wheel.": (
        "FL, FR, RL e RR indicano rispettivamente le ruote anteriore sinistra, anteriore destra, "
        "posteriore sinistra e posteriore destra."
    ),
    "An empty cell is a sample without that value.": "Una cella vuota indica un campione privo di quel valore.",
    "The reference lap is the first lap of the selection; deltas are measured against it.": "Il primo giro selezionato è il riferimento per il calcolo dei delta.",
    (
        "A graph of one channel draws each lap in its colour; a graph shared by several channels "
        "gives each channel a colour and each lap a line style."
    ): (
        "Nei grafici a un solo canale ogni giro ha il proprio colore. Nei grafici con più canali "
        "il colore identifica il canale e lo stile della linea identifica il giro."
    ),
    "Dotted vertical lines: the splits of LFS.": "Linee verticali punteggiate: intertempi di LFS.",
    "Strips: one lane per lap, in the colour of the lap, filled where it is on.": "Fasce: una riga per giro, colorata con il colore del giro dove il segnale è attivo.",
    "above zero the lap is behind the reference lap, below zero ahead": "sopra lo zero il giro è in ritardo rispetto al riferimento, sotto è in vantaggio",
    "{n} (copy)": "{n} (copia)",
    "Failed to save: {err}": "Salvataggio non riuscito: {err}",
    "Telemetry channels": "Canali di telemetria",
    "Export": "Esporta",
    "PNG image (*.png)": "Immagine PNG (*.png)",
    "Exported ‘{title}’ to {path}.": "«{title}» esportato in {path}.",
    "Could not write {path}.": "Impossibile scrivere in {path}.",
    "CSV file (*.csv)": "File CSV (*.csv)",
    "New graph": "Nuovo grafico",
    "New bars": "Nuove barre",
    "Loading {n} of {total} lap(s)…": "Caricamento giri: {n} di {total}…",
    "Failed to load {name}: {error}": "Impossibile caricare {name}: {error}",
    "{n} lap(s)": "Giri: {n}",
    "{n} of {total} lap(s) loaded": "Giri caricati: {n} di {total}",
    "Throttle + Brake": "Acceleratore + freno",
    "Steering": "Sterzo",
    "Speed": "Velocità",
    "Clutch": "Frizione",
    "Tyres": "Gomme",
    "Suspension": "Sospensioni",
    "Damper velocity (4 wheels)": "Velocità ammortizzatori (4 ruote)",
    "Brakes": "Freni",
    "Brake pedal": "Pedale del freno",
    "G-G diagram": "Diagramma G-G",
    "Engine": "Motore",
    "RPM": "RPM",
    "Gear": "Marcia",
    "Throttle": "Acceleratore",
    "normalized 0–1": "normalizzato 0–1",
    "(mixed)": "(misto)",
    "Δt vs ref [s]": "Δt vs rif. [s]",
    "theoretical best (best sectors)": "miglior tempo teorico (migliori settori)",
    "Distance [m]": "Distanza [m]",
    "Time [s]": "Tempo [s]",
    (
        "Lap colours apply to lanes with a single channel. Lanes shared by several channels use "
        "one colour per channel and the line style shown here for each lap."
    ): (
        "Nelle tracce a un solo canale ogni giro ha il suo colore. Con più canali, il colore "
        "identifica il canale e lo stile di linea qui mostrato identifica il giro."
    ),
    " (ref)": " (rif.)",
    "<i>no data</i>": "<i>nessun dato</i>",
    "Rebound": "Estensione",
    "Bump": "Compressione",
    "Mean ({unit})": "Media ({unit})",
    "% of samples": "% dei campioni",
    "damper speed ({unit})": "velocità ammortizzatore ({unit})",
    "high rebound": "estensione veloce",
    "low": "bassa",
    "high bump": "compressione veloce",
    "Low-speed boundary: ": "Soglia di bassa velocità: ",
    "No lap loaded.": "Nessun giro caricato.",
    "Loading {name}…": "Caricamento di {name}…",
    "{name} — missing damper data for: {wheels}": "{name} — dati ammortizzatori mancanti per: {wheels}",
    "B could not be loaded: {name} ({error})": "Impossibile caricare B: {name} ({error})",
    "InSim splits": "Intertempi InSim",
    "{secs} sectors ({src})": "{secs} settori ({src})",
    "Not counted for the best sectors (not flying laps): {laps}": "Esclusi dai migliori settori (giri non lanciati): {laps}",
    "Not shown (no complete set of sector times): {laps}": "Non visualizzati (tempi di settore incompleti): {laps}",
    "Select two or more laps to see where each one loses time.": "Seleziona almeno due giri per vedere dove ciascuno perde tempo.",
    "No laps selected.": "Nessun giro selezionato.",
    "Sectors unavailable (no usable distance/time data).": "Settori non disponibili (mancano dati di distanza o tempo utilizzabili).",
    "sum of the best sectors": "somma dei migliori settori",
    "Time to find": "Tempo recuperabile",
    "Best S{n}": "Miglior S{n}",
    "Lap time": "Tempo sul giro",
    "{name}: not a flying lap, its sectors do not count for the best": "{name}: giro non lanciato, escluso dal calcolo dei migliori settori",
    "Time lost to the best of each sector ({unit})": "Tempo perso rispetto al migliore di ciascun settore ({unit})",
    "outline: a lap that does not count for the best": "contorno: giro escluso dal calcolo del migliore",
    "best": "migliore",
    "… and {n} more lap(s) that could not be loaded.": "… altri giri non caricati: {n}.",
    "Loading {n} lap(s)…": "Caricamento giri: {n}…",
    "Laps": "Giri",
    "Mean lap": "Tempo medio",
    "over {n} lap(s)": "su {n} giri",
    "Theoretical best": "Miglior tempo teorico",
    "Counts all loaded laps, including those left out of the averages.": "Conta tutti i giri caricati, compresi quelli esclusi dalle medie.",
    "Your fastest valid lap. The number after L identifies the lap.": "Il tuo giro valido più veloce. Il numero dopo L identifica il giro.",
    (
        "Average time of your valid flying laps. It excludes standing starts, incomplete laps and "
        "laps into and out of the pits."
    ): (
        "Tempo medio dei giri lanciati validi. Sono esclusi partenze da fermo, giri incompleti e "
        "giri di ingresso e uscita dai box."
    ),
    (
        "The standard deviation measures how much your lap times vary around the average. A "
        "smaller value means a steadier pace."
    ): (
        "La deviazione standard misura quanto i tempi sul giro si discostano dalla media. Più il "
        "valore è basso, più il passo è costante."
    ),
    "Adds up your fastest valid sectors, even if you set them on different laps.": "Somma i migliori settori validi, anche se ottenuti in giri diversi.",
    (
        "Estimates how your lap time changes each lap. Positive values mean you are getting "
        "slower and negative values mean you are getting faster."
    ): (
        "Stima come cambia il tempo da un giro al successivo. Valori positivi indicano giri più "
        "lenti, valori negativi giri più veloci."
    ),
    (
        "Average percentage of a full tank used per valid lap. Laps with a refuelling stop are "
        "excluded."
    ): (
        "Percentuale media del serbatoio consumata per giro valido. I giri con rifornimento sono "
        "esclusi."
    ),
    (
        "Estimates how many more laps you could drive at your average consumption, using the last "
        "fuel reading from a valid lap."
    ): (
        "Stima quanti giri puoi ancora percorrere al consumo medio, usando l’ultimo dato sul "
        "carburante di un giro valido."
    ),
    "Highest speed recorded across all displayed laps. The number after L identifies the lap.": "Velocità più alta registrata nei giri visualizzati. Il numero dopo L identifica il giro.",
    "Acceleration or braking, whichever is stronger, in g. The 99th percentile reduces the effect of isolated spikes.": "Accelerazione o frenata in g, la più intensa delle due. Il 99º percentile riduce l’effetto dei picchi isolati.",
    "Fastest valid time in sector {n}. The number after L identifies the lap.": "Miglior tempo valido nel settore {n}. Il numero dopo L identifica il giro.",
    "Each point shows the percentage of fuel left in the tank at the end of that lap.": (
        "Ogni punto indica la percentuale di carburante rimasta nel serbatoio alla fine di quel "
        "giro."
    ),
    (
        "Each bar shows the percentage of a full tank used on that lap. Laps with a refuelling "
        "stop have no bar."
    ): (
        "Ogni barra mostra il consumo del giro in percentuale del pieno. I giri con rifornimento "
        "non hanno una barra."
    ),
    "Each line shows the last recorded air temperature inside one tyre on each lap.": (
        "Ogni linea mostra l’ultima temperatura dell’aria registrata in uno pneumatico per ogni "
        "giro."
    ),
    (
        "Highest vertical force on each wheel per lap. A peak can coincide with a bump or a kerb "
        "strike."
    ): (
        "Massima forza verticale su ogni ruota per giro. Un picco può coincidere con una "
        "sconnessione o un passaggio sul cordolo."
    ),
    (
        "About 5% of each wheel’s readings exceed this level of grip use on a lap. The line at "
        "1.0 marks the estimated limit."
    ): (
        "Circa il 5 % dei campioni di ogni ruota in un giro supera questo livello di utilizzo "
        "dell’aderenza. La linea a 1,0 indica il limite stimato."
    ),
    "The grip each tyre kept in hand on average over the lap: the share of its contact patch that did not slide, as LFS reports it. A tyre that was worked harder reads lower.": "L’aderenza rimasta a ogni gomma in media nel giro: la parte della sua impronta a terra che non slittava, come la riporta LFS. Una gomma più sollecitata segna un valore più basso.",
    (
        "Shows how fast each damper moves during a lap. The root mean square (RMS) gives more "
        "weight to fast movements."
    ): (
        "Mostra la velocità di ogni ammortizzatore durante il giro. La media quadratica (RMS) dà "
        "più peso ai movimenti rapidi."
    ),
    (
        "Each bar compares a sector time with the fastest valid time for that sector. Outlines "
        "mark laps that cannot set a best time."
    ): (
        "Ogni barra confronta un tempo di settore con il migliore valido per quel settore. I "
        "contorni indicano i giri esclusi dal calcolo del migliore."
    ),
    (
        "Bars show the share of moving samples in rebound (left) and compression (right) at each "
        "damper speed. Low speeds fall between the dashed lines and high speeds outside them."
    ): (
        "Le barre indicano la quota di campioni in movimento in estensione (sinistra) e "
        "compressione (destra) per ogni velocità dell’ammortizzatore. Le basse velocità sono tra "
        "le linee tratteggiate, le alte all’esterno."
    ),
    "Consistency": "Costanza",
    "standard deviation": "deviazione standard",
    "Pace trend": "Andamento del passo",
    "Fuel per lap": "Consumo per giro",
    "{total:.2f} % used in all": "{total:.2f} % consumato in totale",
    "Fuel left": "Carburante residuo",
    "{laps:.1f} laps": "{laps:.1f} giri",
    "{pct:.1f} % in the tank": "{pct:.1f} % nel serbatoio",
    "Top speed": "Velocità massima",
    "Peak lateral g": "Picco laterale (g)",
    "Peak longitudinal g": "Picco longitudinale (g)",
    "Not in the averages (standing start): {laps}": "Esclusi dalle medie (partenza da fermo): {laps}",
    "Not in the averages (standing start, pit stop or incomplete lap): {laps}": "Esclusi dalle medie (partenza da fermo, sosta o giro incompleto): {laps}",
    "Pit stop in: {laps}": "Sosta ai box nei giri: {laps}",
    "Wheels:": "Ruote:",
    "Lap times": "Tempi sul giro",
    "Fuel left at the end of the lap": "Carburante residuo a fine giro",
    "Fuel used per lap": "Carburante consumato per giro",
    "Tyre temp end-of-lap": "Temperatura gomme a fine giro",
    "Peak vertical load (suspension)": "Picco di carico verticale (sospensioni)",
    "Friction use p95 (circle saturation)": "Uso dell’attrito p95 (saturazione del cerchio)",
    "Grip index (per wheel)": "Indice di aderenza (per ruota)",
    "Damper work — RMS shaft speed": "Attività ammortizzatori — velocità RMS dello stelo",
    "Stint build failed: {error}": "Errore nella creazione dello stint: {error}",
    "PIT": "BOX",
    "remaining @ end": "residuo a fine giro",
    "● CAPTURE": "● REGISTRA",
    "■ STOP": "■ FERMA",
    "Start a capture with the stored settings. While one runs, the same button stops it.": "Avvia una registrazione con le impostazioni salvate. Premi di nuovo per fermarla.",
    (
        "Link to LFS. Grey: LFS is not running. Amber: something is missing, and the text says "
        "what. Green: connected. Red: a capture is recording."
    ): (
        "Collegamento a LFS. Grigio: LFS non è in esecuzione. Arancione: il testo indica cosa "
        "manca. Verde: connessione stabilita. Rosso: registrazione in corso."
    ),
    "Settings…": "Impostazioni…",
    "Capture settings…": "Impostazioni di registrazione…",
    "Capture settings": "Impostazioni di registrazione",
    "Capture log": "Registro di acquisizione",
    "Share with other programs": "Condividi con altri programmi",
    (
        "LFS sends its telemetry to one port only. To use another program at the same time, the "
        "capture passes on what it receives while it runs: LFS must send to the two ports above, "
        "not to the other program's."
    ): (
        "LFS invia ogni flusso di telemetria a una sola porta. Per usare contemporaneamente un "
        "altro programma, Studio inoltra i dati durante la registrazione. Configura LFS con le "
        "due porte sopra, non con quelle dell’altro programma."
    ),
    "Crew Chief": "Crew Chief",
    "SimHub": "SimHub",
    "When a capture starts, open Crew Chief with LFS chosen and send it a copy of OutSim. If it is already open, it is left alone. While LFS runs on this PC, no port or cfg.txt change is needed.": "All’avvio di una registrazione apre Crew Chief con LFS selezionato e gli invia una copia di OutSim. Se è già aperto, resta com’è. Con LFS su questo PC non serve cambiare porte né cfg.txt.",
    "Studio will open Crew Chief with LFS chosen when you start a capture. Save these settings and the Crew Chief tab appears: there you choose what it tells you and whether it starts talking by itself.": "Studio aprirà Crew Chief con LFS selezionato quando avvii una registrazione. Salva queste impostazioni e comparirà la scheda Crew Chief: lì scegli che cosa ti dice e se inizia a parlare da solo.",
    "Start talking at once": "Inizia subito a parlare",
    "Open minimized": "Apri ridotto a icona",
    "Cars alongside (spotter)": "Auto al tuo fianco (spotter)",
    "Gaps to other cars": "Distacchi dalle altre auto",
    "Yellow flags": "Bandiere gialle",
    "Blue flags": "Bandiere blu",
    "Tyre temperatures": "Temperature delle gomme",
    "Metric units": "Unità metriche",
    "Temperatures in Fahrenheit": "Temperature in Fahrenheit",
    "Messages with swear words": "Messaggi con parolacce",
    "Gap to the car ahead": "Distacco dall’auto davanti",
    "Gap to the car behind": "Distacco dall’auto dietro",
    "Lap times in the race": "Tempi sul giro in gara",
    "Lap times in practice and qualifying": "Tempi sul giro in prove e qualifiche",
    "Sector times in the race": "Tempi di settore in gara",
    "When you overtake": "Quando superi",
    "When you are overtaken": "Quando ti superano",
    "Encouragement": "Incoraggiamento",
    "The settings most used with LFS. Volume, voices, buttons and speech recognition are in the window of Crew Chief.": "Le impostazioni più usate con LFS. Volume, voci, pulsanti e riconoscimento vocale sono nella finestra di Crew Chief.",
    "Open Crew Chief": "Apri Crew Chief",
    "Otherwise it waits until you press the start button in its window.": "Altrimenti aspetta che tu prema il pulsante di avvio nella sua finestra.",
    "When it opens": "All’apertura",
    "What it tells you": "Che cosa ti dice",
    "Units and language": "Unità e linguaggio",
    "Discard changes": "Annulla le modifiche",
    "How often it talks": "Quanto spesso parla",
    "0 is never and 10 is as often as possible.": "0 significa mai e 10 il più spesso possibile.",
    "Saving…": "Salvataggio…",
    "Crew Chief is in the notification area, next to the Windows clock.": "Crew Chief è nell’area di notifica, accanto all’orologio di Windows.",
    "Opening Crew Chief…": "Apertura di Crew Chief…",
    "Saved. Crew Chief is opening again.": "Impostazioni salvate. Crew Chief si sta riaprendo.",
    "Saved. Crew Chief will use the new settings when it opens.": "Impostazioni salvate. Crew Chief le userà alla prossima apertura.",
    "The settings were not saved. Close Crew Chief and try again.": "Le impostazioni non sono state salvate. Chiudi Crew Chief e riprova.",
    "Crew Chief could not be opened.": "Impossibile aprire Crew Chief.",
    "Open Crew Chief once. It creates its settings the first time, and then they appear here.": "Apri Crew Chief una volta. Al primo avvio crea le sue impostazioni, che poi compaiono qui.",
    "The settings of Crew Chief cannot be read.": "Impossibile leggere le impostazioni di Crew Chief.",
    "Crew Chief is closed. It opens when you start a capture.": "Crew Chief è chiuso. Si apre quando avvii una registrazione.",
    "Crew Chief is open. The capture sends it a copy of OutSim.": "Crew Chief è aperto. La registrazione gli invia una copia di OutSim.",
    "Crew Chief is open. It gets a copy of OutSim while a capture runs.": "Crew Chief è aperto. Riceve una copia di OutSim durante le registrazioni.",
    "Show its window": "Mostra la sua finestra",
    "Save and restart Crew Chief": "Salva e riavvia Crew Chief",
    "If it restarts in mid-race, Crew Chief loses count of the laps. You can leave it for after the race.": "Se si riavvia a gara in corso, Crew Chief perde il conto dei giri. Puoi aspettare la fine della gara.",
    "Get Crew Chief": "Scarica Crew Chief",
    "Choose CrewChiefV4.exe": "Scegli CrewChiefV4.exe",
    "Studio does not find Crew Chief on this PC. Download it or, if you already have it, choose its CrewChiefV4.exe.": "Studio non trova Crew Chief su questo PC. Scaricalo o, se ce l’hai già, scegli il suo CrewChiefV4.exe.",
    "Choose the local CrewChiefV4.exe file.": "Scegli il file CrewChiefV4.exe locale.",
    (
        "Send a copy of OutSim to port {outsim} and of OutGauge to port {outgauge}, where SimHub "
        "listens. Do not let SimHub configure LFS: it would make LFS send to SimHub alone."
    ): (
        "Invia una copia di OutSim alla porta {outsim} e di OutGauge alla porta {outgauge}, su "
        "cui è in ascolto SimHub. Non lasciare che SimHub configuri LFS, altrimenti i dati "
        "arriveranno solo a SimHub."
    ),
    "e.g. 4445, 192.168.1.20:30000": "es. 4445, 192.168.1.20:30000",
    "e.g. 4444": "es. 4444",
    "Also send OutSim to:": "Invia OutSim anche a:",
    "Also send OutGauge to:": "Invia OutGauge anche a:",
    (
        "The capture now listens on OutSim port {outsim} and OutGauge port {outgauge}. Save "
        "these settings, then update cfg.txt in Configure LFS… automatically on Windows or "
        "manually."
    ): (
        "La registrazione ora usa la porta {outsim} per OutSim e {outgauge} per OutGauge. "
        "Salva le impostazioni e apri «Configura LFS…» per aggiornare cfg.txt in automatico "
        "su Windows o manualmente."
    ),
    (
        '"{text}" is not an address: write a port (30000) or a host and a port '
        "(192.168.1.20:30000), separated by commas."
    ): (
        "«{text}» non è un indirizzo. Indica una porta (30000) oppure un host e una porta "
        "(192.168.1.20:30000). Separa le voci con virgole."
    ),
    "Choose different UDP ports for OutSim and OutGauge.": "Scegli porte UDP diverse per OutSim e OutGauge.",
    (
        "{target} is a port of this capture: another program cannot listen on it too. Give the "
        "capture another port."
    ): (
        "La porta {target} è già usata per la registrazione. Un altro programma non può usarla in "
        "contemporanea. Cambia la porta della registrazione."
    ),
    "File name, InSim address and the OutSim and OutGauge ports of the capture.": "Nome del file, indirizzo InSim e porte OutSim e OutGauge per la registrazione.",
    "inside view": "vista interna",
    "outside view · switch to cockpit for OutSim (press V in LFS)": "vista esterna · passa all’abitacolo per OutSim (premi V in LFS)",
    "LFS is not running": "LFS non è in esecuzione",
    "LFS is running, but InSim is closed: type /insim {port} in LFS": "LFS è in esecuzione ma InSim non è attivo. Digita /insim {port} in LFS",
    "Cannot reach LFS InSim on {host}:{port}: type /insim {port} in LFS": "Impossibile raggiungere InSim di LFS su {host}:{port}. Digita /insim {port} in LFS",
    "{host}:{port} takes the connection but does not answer as LFS InSim": "{host}:{port} accetta la connessione ma non risponde come InSim di LFS",
    "LFS {version} speaks InSim {insim}; this program needs InSim {needed}": "LFS {version} usa InSim {insim}. Questo programma richiede InSim {needed}",
    "Looking for LFS…": "Ricerca di LFS…",
    "{n} samples": "{n} campioni",
    "These settings apply to the next capture. You can start capture before leaving the pits. Recording begins above 3 m/s (10.8 km/h). Studio saves each lap in its own file, including partial laps at the start and end, in the folder of its circuit, its car and its stint. Overlay-only mode saves no CSV files.": (
        "Queste impostazioni si applicano alla prossima registrazione. Puoi attivarla prima di lasciare i box. I dati si registrano oltre i 3 m/s (10,8 km/h). Studio salva ogni giro in un file a sé, inclusi i giri parziali iniziale e finale, nella cartella del suo circuito, della sua auto e del suo stint. La modalità Solo overlay non salva CSV."
    ),
    (
        "TCP port for InSim. Save your changes, then open Configure LFS… to start LFS with "
        "InSim on Windows or copy the /insim command."
    ): (
        "Porta TCP di InSim. Salva le modifiche e apri «Configura LFS…» per avviare LFS con "
        "InSim su Windows o copiare il comando /insim."
    ),
    "Filename stem:": "Nome base del file:",
    "InSim host:": "Host InSim:",
    "InSim port:": "Porta InSim:",
    "OutSim port:": "Porta OutSim:",
    "OutGauge port:": "Porta OutGauge:",
    "Overlay only (no CSV recording)": "Solo overlay (senza registrare CSV)",
    (
        "When enabled, the connection to LFS still drives the Overlay tab in real time, but no "
        "telemetry is buffered in memory and no per-lap or aggregate CSV is written to the "
        "workspace. Uncheck to record stints as usual."
    ): (
        "La scheda Overlay continua a ricevere i dati da LFS in tempo reale, senza conservare la "
        "telemetria in memoria né scrivere CSV per giro o per sessione nell’area di lavoro. Togli "
        "la spunta per tornare a registrare gli stint."
    ),
    "Capture": "Registrazione",
    "LFS InSim status: idle": "Stato InSim di LFS: inattivo",
    "Idle.": "Inattivo.",
    "Start failed: {error}": "Avvio non riuscito: {error}",
    "LFS InSim status: connected": "Stato InSim di LFS: connesso",
    "LFS InSim status: connection lost, reconnecting": "Stato InSim di LFS: connessione persa, riconnessione in corso",
    "LFS InSim status: waiting for connection": "Stato InSim di LFS: in attesa di connessione",
    " (+ out-lap)": " (+ giro di uscita)",
    "Laps recorded: {n}{out_tag}": "Giri registrati: {n}{out_tag}",
    "Stopping…": "Arresto in corso…",
    " — connection to LFS lost, reconnecting": " — connessione a LFS persa, riconnessione in corso",
    " — waiting for LFS InSim": " — in attesa di InSim di LFS",
    " — waiting for car to move": " — in attesa che l’auto si muova",
    "● Overlay only, nothing is recorded{state}": "● Solo overlay, nessun dato registrato{state}",
    "● Recording → {file}{state}": "● Registrazione → {file}{state}",
    "✖ Capture error: {error}": "✖ Errore di registrazione: {error}",
    "✖ Capture failed (code={code}): {error}": "✖ Registrazione non riuscita (codice={code}): {error}",
    "✖ Capture failed (code={code}). See View → Capture log.": (
        "✖ Registrazione non riuscita (codice={code}). Vedi Visualizza → Registro di acquisizione."
    ),
    "■ Overlay stopped.": "■ Overlay fermato.",
    "■ Finished (code={code}) → {file}": "■ Completata (codice={code}) → {file}",
    "Dampers": "Ammortizzatori",
    "Sectors": "Settori",
    "Stint": "Stint",
    "Overlay": "Overlay",
    "Choose a name to preview and adjust a layer. Tick its box to show it over the game.": (
        "Scegli un nome per vedere l’anteprima e regolare un livello. Spunta la casella per "
        "mostrarlo sopra il gioco."
    ),
    "Show {layer}": "Mostra {layer}",
    "Preview with sample data": "Anteprima con dati di esempio",
    "Background opacity": "Opacità dello sfondo",
    "Circuit image unavailable. Click to retry.": "Immagine del circuito non disponibile. Fai clic per riprovare.",
    "Original size": "Dimensioni originali",
    "Display and VR": "Schermo e VR",
    "Lock-up": "Bloccaggio",
    "Lateral slide": "Scivolamento laterale",
    "Green": "Verde",
    "Yellow": "Giallo",
    "Orange": "Arancione",
    "Red": "Rosso",
    "Unloaded tyre or no reading": "Ruota senza carico o dato assente",
    (
        "Drag a layer to move it. Drag its lower right corner to resize it. Changes are saved "
        "automatically."
    ): (
        "Trascina un livello per spostarlo. Trascina l’angolo in basso a destra per "
        "ridimensionarlo. Le modifiche vengono salvate automaticamente."
    ),
    "Race": "Gara",
    "Radar": "Radar",
    "Track traffic": "Traffico in pista",
    "Race circle": "Cerchio di gara",
    "Grip trend": "Andamento dell’aderenza",
    "Air by sector °C": "Aria per settore °C",
    "The grip each tyre kept in hand over your last ten whole laps: the higher, the more. The thick line is the mean of the four tyres and the thin ones are each tyre in its colour. The trend is how much grip you gain or lose with each lap.": "L’aderenza rimasta a ogni gomma nei tuoi ultimi dieci giri interi: più è in alto, più ne restava. La linea spessa è la media delle quattro gomme e quelle sottili sono le singole gomme, ognuna nel suo colore. L’andamento è quanta aderenza guadagni o perdi a ogni giro.",
    "The lap as a circle, with every car where it is on the track, in the colours they have on the map. The finish line is at the top and the cars go round clockwise. A car in the pit lane is inside the circle. Use it to judge where you would rejoin after a pit stop.": "Il giro come un cerchio, con ogni auto dove si trova in pista e negli stessi colori della mappa. Il traguardo è in alto e le auto girano in senso orario. Un’auto in corsia box è all’interno del cerchio. Serve a stimare dove rientreresti in pista dopo una sosta ai box.",
    "Change the map zoom": "Modifica lo zoom della mappa",
    (
        "Arrows point where each car is facing. A P marks cars in the pit lane. "
        "To zoom, click the magnifier on the layer over the game. "
        "The closer map follows your car."
    ): (
        "Le frecce indicano l’orientamento di ogni auto. Una P identifica le auto in corsia box."
        " Per ingrandire, fai clic sulla lente del livello sopra il gioco. La mappa ravvicinata segue la tua auto."
    ),
    "The road turns under your car, with the theoretical line on it. When the line is not under the car, a lamp lights up on the side where it is. The figures are the share of this lap and of the last one that you drove on it. To zoom, click the magnifier on the layer over the game.": "La pista gira sotto la tua auto, con la traiettoria teorica disegnata. Quando la traiettoria non passa sotto l’auto, si accende una spia dal lato in cui si trova. Le cifre sono la parte di questo giro e del precedente che hai percorso su di essa. Per ingrandire, fai clic sulla lente del livello sopra il gioco.",
    "Your car": "La tua auto",
    "Has lapped you": "Ti ha doppiato",
    "You have lapped": "L’hai doppiata",
    "Up to three cars ahead and three behind, on a strip of road and in the colors they have on the map. The closest are next to yours. Distances follow the track, including lapped cars.": "Fino a tre auto davanti e tre dietro, su un tratto di pista e negli stessi colori della mappa. Le più vicine sono accanto alla tua. Le distanze seguono il tracciato e includono le auto doppiate.",
    "Waiting for InSim": "In attesa di InSim",
    "Track reference unavailable": "Riferimento del circuito non disponibile",
    "Track position unavailable": "Posizione in pista non disponibile",
    "Partial data": "Dati parziali",
    "No other cars on track": "Nessun’altra auto in pista",
    "Speed delta lights": "Luci delta velocità",
    "Speed delta dial": "Quadrante delta velocità",
    "Shift lights": "Luci di cambiata",
    "Rev counter": "Contagiri",
    "Speedometer": "Tachimetro",
    "Fuel %": "Carburante %",
    "Laps of fuel": "Autonomia in giri",
    "Grip": "Aderenza",
    "Flags": "Bandiere",
    "Time gained or lost against your best lap, at this point of the track. From the middle, green lamps light up to the left as you gain and red ones to the right as you lose.": "Tempo guadagnato o perso rispetto al tuo miglior giro in questo punto della pista. Dal centro si accendono luci verdi verso sinistra se guadagni e rosse verso destra se perdi.",
    "Time gained or lost against your best lap, at this point of the track. The needle is upright while you are level.": "Tempo guadagnato o perso rispetto al tuo miglior giro in questo punto della pista. La lancetta è verticale quando non c’è differenza.",
    "Your speed now against your best lap at this point. From the middle, green lamps light up to the right if you are faster and red ones to the left if you are slower.": "Velocità attuale rispetto al tuo miglior giro nello stesso punto. Dal centro si accendono luci verdi verso destra se vai più veloce e rosse verso sinistra se vai più piano.",
    "Your speed now against your best lap at this point. The needle is upright while you are level.": "Velocità attuale rispetto al tuo miglior giro nello stesso punto. La lancetta è verticale quando non c’è differenza.",
    "Position, lap, lap times, gaps and the standings": "Posizione, giro, tempi, distacchi e classifica",
    "Seconds and metres to the car ahead of you in the standings": "Secondi e metri dall’auto che ti precede in classifica",
    "Seconds and metres to the car behind you in the standings": "Secondi e metri dall’auto che ti segue in classifica",
    "Your last ten whole laps as a line: the higher, the faster. In a race it also shows the car ahead of you in the standings and the one behind. The trend is how much slower or faster you get with each lap.": "I tuoi ultimi dieci giri interi su una linea: più è alta, più il giro è veloce. In gara mostra anche l’auto davanti a te in classifica e quella dietro. L’andamento è quanto perdi o guadagni a ogni giro.",
    "The gear, as one big digit": "Marcia inserita, in grande",
    "Lamps light up one by one as the revs rise, as on the wheel of a single-seater. The two orange ones at the end flash close to your rev limit: time to change up.": "Le luci si accendono una dopo l’altra quando i giri salgono, come sul volante di una monoposto. Le due arancioni alla fine lampeggiano vicino al limite di giri: è il momento di salire di marcia.",
    "Engine speed on a round dial with a needle, as in the car, and as a figure. Red starts where the orange shift lights begin to flash.": "Regime motore su un quadrante con lancetta, come nell’auto, e in cifre. Il rosso inizia dove le luci di cambiata arancioni cominciano a lampeggiare.",
    "Pedals and steering": "Pedali e sterzo",
    "Clutch, brake and throttle fill up as you press them. The steering wheel shows the angle of the front wheels, and its drawing turns four times as far so that you see small corrections.": "Frizione, freno e acceleratore si riempiono man mano che li premi. Il volante mostra l’angolo delle ruote anteriori e il suo disegno gira quattro volte tanto, così vedi le piccole correzioni.",
    "Speed in km/h": "Velocità in km/h",
    "Speed in km/h on a round dial with a needle, as in the car, and as a figure": "Velocità in km/h su un quadrante con lancetta, come nell’auto, e in cifre",
    "Fuel left in the tank": "Carburante rimasto nel serbatoio",
    "Beside the pump, the laps the fuel lasts. In a race, beside the chequered flag, the laps of fuel left over at the finish.": "Accanto alla pompa, i giri di autonomia. In gara, accanto alla bandiera a scacchi, i giri di carburante che avanzano al traguardo.",
    "Each tyre empties as it loses grip. It lights up with a sign when it locks, spins or slides.": "Ogni gomma si svuota man mano che perde aderenza. Si accende con un simbolo quando si blocca, pattina o scivola.",
    "Braking, acceleration and cornering, as a dot on a dial": "Frenata, accelerazione e percorrenza di curva rappresentate da un punto sul quadrante",
    "Two lamps, blue on the left and yellow on the right. Each one lights up while its flag is out.": "Due spie, blu a sinistra e gialla a destra. Ciascuna resta accesa finché la sua bandiera è attiva.",
    "An orange lamp is lit while the limiter is on, and flashes while you are too fast. The pit speed limit is always shown. In the pit lane or with the limiter on, so are your speed and the difference.": "Una spia arancione è accesa quando il limitatore è attivo e lampeggia se vai troppo forte. Mostra sempre il limite di velocità della corsia box. In corsia box o con il limitatore attivo mostra anche la tua velocità e la differenza.",
    "360° view, with the cars in the colors they have on the map. When one enters the red ring, the lamp on its side lights up.": "Vista a 360° con le auto negli stessi colori della mappa. Quando una entra nell’anello rosso, si accende la spia dal suo lato.",
    "Select all": "Seleziona tutto",
    "Restore selection": "Ripristina selezione",
    "Restore the layers you had selected before selecting or deselecting all.": "Ripristina i livelli selezionati prima di selezionare o deselezionare tutto.",
    "Deselect all": "Deseleziona tutto",
    "Hide every overlay module.": "Nascondi tutti i livelli dell’overlay.",
    (
        "How solid the background of this module is. Its numbers stay solid. Remembered between "
        "sessions."
    ): (
        "Opacità dello sfondo del livello. Le cifre restano opache. Il valore viene conservato "
        "tra le sessioni."
    ),
    "Give this module its original size back.": "Ripristina le dimensioni originali di questo livello.",
    "Scale:": "Scala:",
    "Red:": "Rosso:",
    "Yellow:": "Giallo:",
    "White:": "Bianco:",
    "Full scale (±):": "Fondo scala (±):",
    "Delta lights": "Luci delta",
    "Delta dial": "Quadrante delta",
    "Delta": "Delta",
    "Lower the rev limit in Studio": "Abbassa il limite di giri in Studio",
    "Rev limit:": "Limite di giri:",
    "Full scale:": "Fondo scala:",
    "G-meter": "Misuratore G",
    (
        "Pit-lane speed limit used by the pit-limiter overlay to compute the speed vs limit "
        "delta. LFS default: 80 km/h."
    ): (
        "Limite di velocità in corsia box usato dall’overlay del limitatore per calcolare la "
        "differenza di velocità rispetto al limite. Valore predefinito di LFS: 80 km/h."
    ),
    "Speed limit:": "Limite di velocità:",
    "Pit limiter": "Limitatore box",
    "Compact layout": "Vista compatta",
    (
        "Leave the standings out of the session window. A double click on the window changes the "
        "layout too."
    ): (
        "Nasconde la classifica nella finestra della sessione. Puoi cambiare vista anche facendo "
        "doppio clic sulla finestra."
    ),
    "Session info": "Info sessione",
    "Borderless window mode": "Finestra senza bordi",
    (
        "Use regular top-most windows for overlay modules. Helps visibility when LFS runs in "
        "windowed or borderless (Full screen window) mode.\n\nNOTE: Windows cannot draw any "
        "overlay over a true DirectX exclusive-fullscreen game. If overlays are invisible in LFS "
        "fullscreen, set 'Full screen window 1' in LFS\\cfg.txt or use windowed mode."
    ): (
        "Mostra i livelli dell’overlay in finestre sempre in primo piano. Migliora la visibilità "
        "con LFS in modalità finestra o senza bordi (Full screen window).\n\nNOTA: la modalità a "
        "schermo intero esclusivo di DirectX impedisce a Windows di mostrare gli overlay. Se "
        "l’overlay non compare, usa la modalità finestra o chiudi LFS e imposta «Full screen "
        "window 1» in LFS\\cfg.txt."
    ),
    "Lock overlays (clicks go through to the game)": "Blocca overlay (i clic passano al gioco)",
    (
        "Locked, the overlay modules ignore the mouse: a click or a drag over a module reaches "
        "the game underneath, and nothing can be moved or resized by accident. Untick to arrange "
        "the modules."
    ): (
        "I livelli bloccati lasciano passare clic e trascinamenti al gioco. Così eviti di "
        "spostarli o ridimensionarli per errore. Togli la spunta per sistemarli."
    ),
    (
        "Tip: for overlays over LFS fullscreen, set 'Full screen window 1' in LFS\\cfg.txt "
        "(exclusive fullscreen blocks all overlays system-wide)."
    ): (
        "Suggerimento: per vedere gli overlay a schermo intero, chiudi LFS e imposta «Full screen "
        "window 1» in LFS\\cfg.txt. Lo schermo intero esclusivo blocca tutti gli overlay."
    ),
    "Display compatibility": "Compatibilità dello schermo",
    "Mirror in SteamVR": "Duplica in SteamVR",
    (
        "Mirror visible layers in SteamVR. Position and size are saved separately for VR. Desktop "
        "opacity does not affect the headset."
    ): (
        "Duplica i livelli visibili in SteamVR. Posizione e dimensioni vengono salvate "
        "separatamente per la VR. L’opacità sul desktop non influisce sul visore."
    ),
    "VR": "VR",
    "VR layer": "Livello VR",
    "Position in VR…": "Posiziona in VR…",
    "Reset layer": "Ripristina livello",
    "Horizontal": "Orizzontale",
    "Vertical": "Verticale",
    "Width": "Larghezza",
    (
        "Drag the marker to position the layer. Distance runs from the eyes to the panel centre. "
        "Only visible layers appear in the headset."
    ): (
        "Trascina l’indicatore per posizionare il livello. La distanza si misura dagli occhi al "
        "centro del pannello. Nel visore compaiono solo i livelli visibili."
    ),
    "Anchor here (3 s)": "Ancora qui (3 s)",
    "Cancel · {n} s": "Annulla · {n} s",
    "Enable mirroring to set the seat position.": "Attiva la duplicazione per impostare la posizione di guida.",
    "Look straight ahead to fix all layers to your driving position.": "Guarda dritto davanti a te per ancorare tutti i livelli alla posizione di guida.",
    "Sit in your driving position and look straight ahead.": "Siediti in posizione di guida e guarda dritto davanti a te.",
    "Seat fixed until mirroring is turned off.": "Posizione fissata fino alla disattivazione della duplicazione.",
    "Headset tracking unavailable. Previous position kept.": "Tracciamento del visore non disponibile. Posizione precedente mantenuta.",
    "unavailable": "non disponibile",
    "VR mirror unavailable: ": "Duplicazione VR non disponibile: ",
    ("SteamVR closed: the VR mirror was turned off. Tick the box again when SteamVR is running."): (
        "SteamVR chiuso. Duplicazione VR disattivata. Spunta di nuovo la casella quando SteamVR è "
        "in esecuzione."
    ),
    "VR mirroring stopped after repeated errors. {error}": "Duplicazione VR interrotta dopo ripetuti errori. {error}",
    "Retrying VR mirroring. {error}": "Nuovo tentativo di duplicazione VR. {error}",
    "Cannot place layer {layer}.": "Impossibile posizionare il livello {layer}.",
    "Cannot draw layer {layer}. {error}": "Impossibile disegnare il livello {layer}. {error}",
    "Cannot send layer {layer} to SteamVR.": "Impossibile inviare il livello {layer} a SteamVR.",
    "VR mirror active (SteamVR overlay).": "Duplicazione VR attiva (overlay SteamVR).",
    "HMD: ": "HMD: ",
    "HMD connected.": "Visore connesso.",
    "HMD not connected.": "Visore non connesso.",
    "LFS scene detected — overlays will composite over your VR view.": "Scena di LFS rilevata — gli overlay appariranno sopra la vista VR.",
    "Scene app: ": "App della scena: ",
    "No VR scene focused — start LFS in VR mode to see overlays in your headset.": "Nessuna scena VR attiva. Avvia LFS in modalità VR per vedere gli overlay nel visore.",
    "Capture running: the layers show live data.": (
        "Registrazione in corso: i livelli mostrano i dati in tempo reale."
    ),
    "Capture stopped: the layers show NO DATA until the next capture.": "Registrazione ferma: i livelli mostrano NESSUN DATO fino alla prossima registrazione.",
    "Set up layers at any time. Press Capture above for live data.": "Configura i livelli in qualsiasi momento. Premi Registra in alto per i dati in diretta.",
    "NO DATA": "NESSUN DATO",
    "SPEED": "VELOCITÀ",
    "AHEAD": "DAVANTI",
    "BEHIND": "DIETRO",
    "PIT LIMITER": "LIMITATORE BOX",
    "PIT LIMITER OFF": "LIMITATORE OFF",
    "LIMIT {speed}": "LIMITE {speed}",
    "RACE": "GARA",
    "QUALIFYING": "QUALIFICHE",
    "PRACTICE": "PROVE",
    "DELTA": "DELTA",
    "LAP": "GIRO",
    "CUR": "ATT",
    "LAST": "ULT",
    "BEST": "MIGL",
    "LEADER": "LEADER",
    "DRIVER": "PILOTA",
    "GAP": "DIST",
    "INT": "INT",
    "-- no classification yet --": "-- classifica non disponibile --",
    "GRIP": "ADERENZA",
    "no wheel telemetry": "nessun dato ruote",
    "Colour by": "Colora per",
    (
        "What the line of the map is painted by. One lap is painted; the other selected laps are "
        "the thin lines under it."
    ): (
        "Dato che determina il colore della traiettoria sulla mappa. Un solo giro è colorato. Gli "
        "altri giri selezionati appaiono come linee sottili sullo sfondo."
    ),
    "The lap that is painted. The other selected laps are the thin lines under it.": "Giro da colorare. Gli altri giri selezionati appaiono come linee sottili sullo sfondo.",
    "Time gained / lost": "Tempo guadagnato / perso",
    "Throttle / brake": "Acceleratore / freno",
    "Tyre state": "Stato gomme",
    "select two laps": "seleziona due giri",
    (
        "Select two laps: the first is the reference, and the map shows where the other gains or "
        "loses time against it."
    ): (
        "Seleziona due giri. Il primo è il riferimento e la mappa mostra dove l’altro guadagna o "
        "perde tempo rispetto al primo."
    ),
    "no lap position": "posizione sul giro assente",
    "One of the two laps has no lap position: they cannot be compared along the track.": (
        "Per uno dei due giri manca la posizione sul circuito. Non è possibile confrontarli lungo "
        "la pista."
    ),
    "not in this capture": "assente in questa registrazione",
    "This capture does not hold that data.": "La registrazione non contiene questo dato.",
    "The reference lap: the others are compared with it.": "Giro di riferimento per confrontare gli altri giri.",
    "{lap} (reference)": "{lap} (riferimento)",
    "Time gained (−) / lost (+)": "Tempo guadagnato (−) / perso (+)",
    "Brake (−) / throttle (+)": "Freno (−) / acceleratore (+)",
    "Tyres: the worst wheel": "Gomme: ruota in condizioni peggiori",
    "grip in hand": "margine di aderenza",
    "near the limit": "vicino al limite",
    "past the limit": "oltre il limite",
    "far past the limit": "molto oltre il limite",
    "Layers": "Livelli",
    "Enlarge": "Ingrandisci",
    "Back": "Indietro",
    "Full screen": "Schermo intero",
    "Exit full screen": "Esci da schermo intero",
    "Full screen for the entire Observer": "Mostra l’Osservatore a schermo intero",
    "Show all timing columns": "Mostra tutte le colonne dei tempi",
    "Fit timing columns to the panel": "Adatta le colonne dei tempi al pannello",
    "The browser could not switch full screen mode.": "Il browser non ha potuto cambiare la modalità a schermo intero.",
    "LFS audio": "Audio di LFS",
    "No audio": "Senza audio",
    "Audio interrupted": "Audio interrotto",
    "Waiting for audio to resume. Your mute setting will be kept.": "In attesa che l’audio riprenda. La tua preferenza per l’audio resterà invariata.",
    (
        "No audio track. On the LFS PC, restart sharing with LFS audio enabled. If you use the browser’s window picker, also allow the window’s audio."
    ): (
        "Il video non ha una traccia audio. Sul PC del gioco riavvia la condivisione con l’audio di LFS attivo. Se scegli la finestra nel browser, consenti anche la condivisione del suo audio."
    ),
    "Video sharing ended. Use a new code to reconnect.": "Condivisione video terminata. Usa un nuovo codice per riconnetterti.",
    "Unmute": "Attiva audio",
    "Mute": "Disattiva audio",
    (
        "Share only application audio. If you hear an echo, mute the video. The driver will still "
        "hear LFS."
    ): (
        "Condividi solo l’audio dell’applicazione. Se senti un’eco, disattiva l’audio del video. "
        "Il pilota continuerà a sentire LFS."
    ),
    "No application audio available. The video will play without sound.": "Audio dell’applicazione non disponibile. Il video verrà riprodotto senza audio.",
    "Mute video": "Disattiva audio del video",
    "Unmute video": "Attiva audio del video",
    "What is drawn on the map besides the laps.": "Elementi da mostrare sulla mappa oltre ai giri.",
    "Aerial picture": "Immagine aerea",
    "Track edges": "Bordi della pista",
    "Corner numbers": "Numeri delle curve",
    "Finish line and sectors": "Traguardo e settori",
    "Opacity of the aerial picture": "Opacità dell’immagine aerea",
    "Finish": "Traguardo",
    "The capture does not say which track it is.": "Il circuito non è indicato nella registrazione.",
    "Cannot draw track edges with an invalid track code.": "Codice circuito non valido. Impossibile disegnare i bordi della pista.",
    "Track edges not drawn: there is no {file} in {folder}.": "Bordi della pista non tracciati: manca {file} in {folder}.",
    "Track edges not drawn: {error}": "Bordi della pista non tracciati: {error}",
    "Corner numbers not drawn: {reason}.": "Numeri delle curve non visualizzati: {reason}.",
    "no corner was found on this track": "nessuna curva individuata su questo circuito",
    "Finish line and sectors not drawn: {reason}.": "Traguardo e settori non tracciati: {reason}.",
    "the laps do not reach the finish line": "i giri non raggiungono il traguardo",
    "this lap has no lap position to place them with": "manca la posizione sul giro per collocarli",
    "Opacity": "Opacità",
    "Calibrate map…": "Calibra mappa…",
    (
        "Nudge / scale the track image so it lines up with the racing line. Saved per environment "
        "under your user profile."
    ): (
        "Sposta o ridimensiona l’immagine del circuito per allinearla alla traiettoria. La "
        "calibrazione viene salvata per ambiente nel profilo utente."
    ),
    "Back to start (keep paused)": "Torna all’inizio e resta in pausa",
    "Slow motion (decrease playback speed)": "Rallenta la riproduzione",
    "Play / Pause animation along the lap": "Riproduci o metti in pausa l’animazione del giro",
    "Stop and hide cursor": "Ferma e nascondi il cursore",
    "Speed up playback": "Accelera la riproduzione",
    "Jump to end of lap": "Vai a fine giro",
    "Loop": "Ripeti",
    "Restart from t=0 when the end of the lap is reached.": "Riparti da t=0 alla fine del giro.",
    "Scrub through the lap. Drag to seek; the cursor and chart crosshairs follow.": (
        "Trascina per spostarti lungo il giro. Il cursore e i mirini dei grafici seguiranno lo "
        "spostamento."
    ),
    "Pause animation": "Metti in pausa l’animazione",
    "Play animation along the lap": "Riproduci l’animazione del giro",
    "Track picture not shown: {file} could not be read.": "Immagine del circuito non visualizzata: impossibile leggere {file}.",
    "Calibrate map": "Calibra mappa",
    (
        "Load a lap first so the map dock knows which environment (BL, AS, KY, …) you want to "
        "calibrate."
    ): (
        "Prima carica un giro per indicare alla mappa quale ambiente vuoi calibrare (BL, AS, KY, "
        "…)."
    ),
    "No track image is bundled for environment '{env}'.": "Nessuna immagine del circuito inclusa per l’ambiente «{env}».",
    "Calibrate map · {env}": "Calibra mappa · {env}",
    "Flip image vertically": "Capovolgi immagine in verticale",
    "dx (m, +east)": "dx (m, +est)",
    "dy (m, +north)": "dy (m, +nord)",
    "scale ×": "scala ×",
    (
        "Track images are auto-aligned at 1 m/px centred on the world origin. These spinners "
        "apply optional residual nudges if a particular environment looks off. Save writes them "
        "to your user profile."
    ): (
        "Le immagini dei circuiti sono allineate automaticamente a 1 m/px e centrate sull’origine "
        "delle coordinate globali. Se un ambiente appare disallineato, usa questi controlli per "
        "correggerlo. Premi Salva per registrare i valori nel profilo utente."
    ),
    "Could not save calibration: {error}": "Impossibile salvare la calibrazione: {error}",
    "Saved calibration for {env} to:\n{path}": "Calibrazione per {env} salvata in:\n{path}",
    "lap position [m]": "posizione sul giro [m]",
    "banking [deg]": "inclinazione trasversale [deg]",
    "{name} cannot be drawn: {error}": "Impossibile tracciare {name}: {error}",
    "{name} has no lap position, so it has no place on this axis.": "{name} non contiene la posizione sul giro e non può essere collocato su questo asse.",
    "{name} has no height data.": "{name} non contiene dati di quota.",
    "Reading the terrain of {name}…": "Lettura del terreno di {name}…",
    "Terrain, surface and banking from {file}.": "Terreno, superficie e inclinazione trasversale da {file}.",
    "Terrain off: {file} could not be read ({error}).": "Terreno disattivato: impossibile leggere {file} ({error}).",
    "Terrain off: {file} has nothing along {track}.": "Terreno disattivato: {file} non contiene dati lungo {track}.",
    (
        "Terrain off: no SMX mesh of {name} in {folder} (a separate download from lfs.net, see "
        "the manual)."
    ): (
        "Terreno disattivato: nessun modello SMX di {name} in {folder} (scaricabile separatamente "
        "da lfs.net, vedi manuale)."
    ),
    "blind crest (less than {metres} m of road in sight)": "dosso cieco (meno di {metres} m di pista visibili)",
    "ground within 25 m of the track": "terreno entro 25 m dalla pista",
    "asphalt": "asfalto",
    "kerb": "cordolo",
    "run-off": "via di fuga",
    "grass": "erba",
    "banking (right-hand axis)": "inclinazione trasversale (asse destro)",
    "Fuel": "Carburante",
    "No live data. Waiting for the capture…": "Nessun dato in diretta. In attesa della registrazione…",
    "race": "gara",
    "qualifying": "qualifiche",
    "Position": "Posizione",
    "Current lap": "Giro attuale",
    "Last lap": "Ultimo giro",
    "Best lap": "Miglior giro",
    "Predicted": "Previsto",
    "Δ vs best": "Δ vs migliore",
    "SPB": "SPB",
    "Avg (stint)": "Media (stint)",
    "stint": "stint",
    "clean": "puliti",
    "total": "totale",
    "Gap ahead": "Distacco davanti",
    "Gap behind": "Distacco dietro",
    "Pace": "Passo",
    "Trend": "Andamento",
    "No whole laps yet": "Ancora nessun giro intero",
    "Each lap appears here as it ends.": "Ogni giro compare qui appena termina.",
    "{laps} left": "restano {laps}",
    "Stint {n}": "Stint {n}",
    "Start": "Partenza",
    "Follow the newest lap": "Segui l’ultimo giro",
    "Reference lap": "Giro di riferimento",
    "Lap to compare": "Giro da confrontare",
    "Another whole lap is needed to compare two.": (
        "Serve un altro giro intero per confrontarne due."
    ),
    "Let this engineer see my laps": "Consenti a questo ingegnere di vedere i miei giri",
    "The laps of this session as you drive them, to compare two of them. The page cannot save them.": (
        "I giri di questa sessione man mano che vengono completati, per confrontarne due. La pagina non può salvarli."
    ),
    "Fuel laps left": "Giri di autonomia",
    "Timing": "Tempi",
    "Gaps to rivals": "Distacchi dai rivali",
    "Fuel / Drive": "Carburante / Guida",
    "Race classification": "Classifica di gara",
    "Avg ({mode})": "Media ({mode})",
    "No classification data yet.": "Classifica non ancora disponibile.",
    "Qualifying leaderboard": "Classifica qualifiche",
    "Session leaderboard": "Classifica sessione",
    "Pos": "Pos",
    "Driver": "Pilota",
    "Last": "Ultimo",
    "Best": "Migliore",
    "practice": "prove",
    "weather {value}": "meteo {value}",
    "capture {state} · {n} samples": "registrazione {state} · {n} campioni",
    "ARMED": "PRONTA",
    "off": "disattivata",
    "Choose LFS folder…": "Scegli cartella di LFS…",
    "Choose the folder containing LFS.exe and cfg.txt.": (
        "Scegli la cartella che contiene LFS.exe e cfg.txt."
    ),
    "Automatic": "Automatico",
    "Manual": "Manuale",
    (
        "Close LFS and choose its folder to check cfg.txt. Studio only changes OutSim and "
        "OutGauge after you confirm."
    ): (
        "Chiudi LFS e seleziona la cartella del gioco per controllare cfg.txt. Dopo la tua "
        "conferma, Studio modificherà solo OutSim e OutGauge."
    ),
    "Checking cfg.txt…": "Controllo di cfg.txt…",
    "Apply changes": "Applica modifiche",
    "Undo": "Annulla modifiche",
    "Changes to review: {keys}": "Modifiche da verificare: {keys}",
    (
        "Apply these settings to cfg.txt? Studio will back up the affected entries outside "
        "the game folder."
    ): (
        "Applicare queste impostazioni a cfg.txt? Studio salverà una copia delle voci "
        "interessate fuori dalla cartella del gioco."
    ),
    "Undo the last change to OutSim and OutGauge for this installation?": (
        "Annullare l’ultima modifica a OutSim e OutGauge per questa installazione?"
    ),
    "Saving settings…": "Salvataggio delle impostazioni…",
    "Settings saved. You can undo this change with LFS closed.": (
        "Impostazioni salvate. Puoi annullare la modifica con LFS chiuso."
    ),
    "Settings restored.": "Impostazioni ripristinate.",
    "OutSim and OutGauge already match Studio.": (
        "OutSim e OutGauge corrispondono già alle impostazioni di Studio."
    ),
    "Check the selected installation. Open LFS once, then close it to create cfg.txt.": (
        "Verifica l’installazione selezionata. Avvia LFS una volta e chiudilo per creare cfg.txt."
    ),
    "The settings changed or contain conflicting entries. Check cfg.txt and try again.": (
        "Le impostazioni sono cambiate o contengono voci in conflitto. Controlla cfg.txt e riprova."
    ),
    ("Studio could not access the configuration safely. Close LFS and check file permissions."): (
        "Studio non ha potuto accedere alla configurazione in modo sicuro. Chiudi LFS e "
        "controlla i permessi del file."
    ),
    "Display mode": "Modalità schermo",
    "LFS default": "Come in LFS",
    "Windowed": "In finestra",
    "Keep the screen mode saved in LFS.": "Usa la modalità schermo salvata in LFS.",
    "Keep Studio and other windows accessible while driving.": (
        "Mantieni accessibili Studio e le altre finestre mentre guidi."
    ),
    "Use the whole screen. Desktop overlays may be hidden in exclusive full screen.": (
        "Usa tutto lo schermo. La "
        "modalità a schermo intero "
        "esclusivo può nascondere gli"
        " overlay del desktop."
    ),
    "InSim starts automatically. This button does not start capture or sharing.": (
        "InSim si attiva "
        "automaticamente. Questo "
        "pulsante non avvia la "
        "registrazione né la "
        "condivisione."
    ),
    "Start LFS with InSim": "Avvia LFS con InSim",
    "Driver / Engineer": "Pilota / Ingegnere",
    "Once per installation": "Una volta per installazione",
    (
        "Close LFS and back up <code>cfg.txt</code> in its folder. Replace only the "
        "<b>OutSim</b> and <b>OutGauge</b> lines with this block, without duplicates. Save "
        "the file."
    ): (
        "Chiudi LFS e crea una copia di sicurezza di <code>cfg.txt</code> nella cartella del"
        " gioco. Sostituisci solo le righe di <b>OutSim</b> e <b>OutGauge</b> con questo "
        "blocco, senza duplicarle. Salva il file."
    ),
    "Copy cfg.txt lines": "Copia righe per cfg.txt",
    "Check copied lines": "Verifica righe copiate",
    (
        "Copy only the OutSim and OutGauge lines from your file, then click here to compare "
        "them with Studio."
    ): (
        "Copia solo le righe OutSim e OutGauge del tuo file, poi fai clic qui per "
        "confrontarle con le impostazioni di Studio."
    ),
    "The copied lines match Studio.": "Le righe copiate corrispondono alle impostazioni di Studio.",
    "Check these settings for missing, repeated or different values: {keys}": (
        "Alcuni valori mancano, sono duplicati o diversi. Controlla queste impostazioni: {keys}"
    ),
    "No OutSim or OutGauge lines found. Copy those lines from your file first.": (
        "Nessuna riga OutSim o OutGauge trovata. Copia prima queste righe dal tuo file."
    ),
    "Each manual start": "A ogni avvio manuale",
    "In LFS, press T, enter this command in the chat and press Enter.": (
        "In LFS premi T, inserisci questo comando nella chat e premi Invio."
    ),
    "Copy InSim command": "Copia comando InSim",
    "Check the connection": "Verifica la connessione",
    (
        "With capture running, drive in cockpit view. Check wheel data (OutSim), gear and "
        "fuel (OutGauge)."
    ): (
        "Con la registrazione attiva, guida con la visuale dall’abitacolo. Controlla i dati "
        "delle ruote (OutSim), la marcia e il carburante (OutGauge)."
    ),
    "For spectator timing, open Observer and select Spectator. No capture is needed.": (
        "Per seguire i tempi, apri "
        "Osservatore e seleziona "
        "Spettatore. Non serve "
        "avviare una registrazione."
    ),
    ("If LFS runs on another PC, replace both IP addresses with this PC’s network address."): (
        "Se LFS è in esecuzione su un altro PC, sostituisci entrambi gli indirizzi IP con "
        "l’indirizzo di rete di questo PC."
    ),
    "These ports apply to the next capture.": (
        "Queste porte saranno usate per la prossima registrazione."
    ),
    "Close": "Chiudi",
    "Copied to clipboard.": "Copiato negli appunti.",
    "Clipboard unavailable. Select and copy the text manually.": "Appunti non disponibili. Seleziona e copia il testo manualmente.",
    "Importing {0}…": "Importazione di {0}…",
    "Cancel": "Annulla",
    "Import RAF": "Importa RAF",
    "Reading {0}…": "Lettura di {0}…",
    "Converting {0}…": "Conversione di {0}…",
    "Writing the lap of {0}…": "Scrittura del giro di {0}…",
    "No full lap recovered from this RAF.": "Nessun giro completo recuperato da questo RAF.",
    "Imported {0} lap(s) into {1}.": "Giri importati: {0} in {1}.",
    "Failed to read RAF: {0}": "Lettura del RAF non riuscita: {0}",
    "Unit": "Unità",
    "What it is &amp; how to read it": "Che cos’è &amp; come leggerlo",
    "Channel &amp; telemetry guide": "Guida ai canali &amp; alla telemetria",
    (
        "This panel explains, in plain language, how to read every plot and what each channel "
        "measures. No telemetry background required."
    ): (
        "Questo pannello spiega in modo semplice come leggere i grafici e cosa misura ogni "
        "canale. Non servono conoscenze di telemetria."
    ),
    "Key channels and how to read them": "Canali principali e come leggerli",
    "Channels by group": "Canali per gruppo",
    "Channel & telemetry guide": "Guida ai canali & alla telemetria",
    "User manual": "Manuale utente",
    "Could not open user manual: {err}": "Impossibile aprire il manuale utente: {err}",
    "User manual file not found: reinstalling the application should bring it back.": "File del manuale utente mancante. Reinstalla l’applicazione per ripristinarlo.",
    "Driver focus": "Per il pilota",
    "Engineer focus": "Per l’ingegnere",
    "How to read it": "Come leggerlo",
    "Skins…": "Livree…",
    "Request skins": "Richiedi livree",
    "Pause the replay in LFS first to avoid a jump in playback.": "Prima metti in pausa il replay in LFS per evitare salti nella riproduzione.",
    (
        "LFS will reload the replay at this pause point to request missing skins. Timing and "
        "selections may reset. High-resolution skins may cost LFS credits."
    ): (
        "LFS ricaricherà il replay dal punto di pausa per richiedere le livree mancanti. Tempi e "
        "selezioni potrebbero azzerarsi. Le livree ad alta risoluzione possono costare crediti "
        "LFS."
    ),
    "Skin request sent to LFS.": "Richiesta di livree inviata a LFS.",
    "LFS accepted the skin request.": "LFS ha accettato la richiesta delle livree.",
    "Skin request failed.": "Richiesta di livree non riuscita.",
    "The camera or alert has changed. Choose again.": "La telecamera o l’avviso sono cambiati. Scegli di nuovo.",
    "These controls change the view in LFS. The map and tracked drivers stay independent.": (
        "Questi comandi cambiano la vista in LFS. La mappa e i piloti seguiti restano indipendenti."
    ),
}
