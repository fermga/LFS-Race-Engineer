# LFS Race Engineer · Benutzerhandbuch

Mit Studio kannst du aufgezeichnete Runden analysieren, eine Sitzung aufnehmen
oder einen Fahrer live verfolgen. Öffne mit <kbd>Shift</kbd>+<kbd>F1</kbd> dieses Handbuch
oder mit <kbd>F1</kbd> die Kanalübersicht. Das Handbuch kann neben dem
Hauptfenster geöffnet bleiben. Fett gedruckte Bezeichnungen entsprechen
den Bedienelementen der Anwendung.

F. Martinez Gamo (wuu in LFS, naiqun bei CESAV) entwickelte LFS Race Engineer. Die Idee entstand durch seine Erfahrungen in der [CESAV](https://www.cesav.es/)-Community und im Team [BRM](https://www.cesav.es/index.php?pid=6&team=46).

[JaumeAC](https://www.cesav.es/index.php?pid=37&piloto=2859) (BRM) · Testfahrer und Softwaretester

## Inhalt

| Aufgabe | Abschnitte |
| --- | --- |
| Erste Schritte | [1. Installation](#1-installation-und-updates) · [2. LFS verbinden](#2-lfs-verbinden) · [3. Fenster und Tasten](#3-orientierung-in-studio) · [4. Runden auswählen](#4-runden-auswählen-und-eine-referenz-festlegen) |
| Vergleichen | [5. Analyse und Kanäle](#5-analyse-und-telemetriekanäle) · [6. Dämpfer](#6-dämpfer) · [7. Sektoren](#7-sektoren) · [8. Stint](#8-stint) |
| Live | [9. Aufnahme](#9-eine-sitzung-aufnehmen) · [10. Overlay](#10-der-tab-overlay) · [11. VR](#11-vr-spiegelung) · [12. Beobachter](#12-der-tab-beobachter) |
| Auf der Strecke | [Verkehr und Radar](#107-direkte-gegner-und-verkehr-unterscheiden) · [Live-Karte und Farben](#108-live-karte-und-farben) · [Fahreranzeige](#123-bereich-des-beobachteten-fahrers) · [Sektoren vergleichen](#124-sektoren-live-vergleichen) · [Runden der Sitzung](#126-runden-der-sitzung) |
| Nachschlagen | [13. Karte und Höhenprofil](#13-streckenkarte-und-höhenprofil) · [14. Menüs und RAF](#14-menüs-und-import-aus-wiederholungen) · [15. Fahrzeugdaten](#15-fahrzeugdaten) · [16. Dateien und Sicherungen](#16-dateien-und-sicherungen) |
| Freigabe | [Die Seite teilen](#die-seite-teilen) · [Live-Video teilen](#live-video-teilen) · [Freigabe über das Internet](#freigabe-über-das-internet) · [Kamerasteuerung freigeben](#kamerasteuerung-freigeben) · [Nächster Stopp (F12)](#nächster-stopp-f12) · [Monitor, Regie und Einblendungen](#1210-monitor-regie-und-einblendungen) · [Regie](#109-regie) |
| Assistent | [20. Dein eigener Assistent](#20-dein-eigener-assistent) |
| Hilfe | [17. Beispiele](#17-drei-praxisbeispiele) · [18. Fehlerbehebung](#18-fehlerbehebung) · [19. Grenzen](#19-ergebnisse-einordnen) |

## 1. Installation und Updates

Das Windows-Installationsprogramm enthält die Anwendung und alle benötigten
Komponenten. Du brauchst ein 64-Bit-Windows ab Windows 10, Version 1809,
und für Live-Daten LFS 0.8B oder neuer. Gespeicherte Runden kannst du auch bei geschlossenem
LFS analysieren.

1. Lade die neueste Version über die Schaltfläche der
   [Website](https://fermga.github.io/LFS-Race-Engineer/de/) herunter. Du
   findest `lfs-race-engineer-setup-x.y.z.exe` und die zugehörige Datei
   `.sha256` auch auf der [Downloadseite des Projekts](https://github.com/fermga/LFS-Race-Engineer/releases),
   zusammen mit den früheren Versionen. Bei lokalen Builds kann der Dateiname
   eine kurze Commit-ID enthalten. Unter **Hilfe → Über** kannst du Builds mit
   gleicher Versionsnummer unterscheiden.
2. Das Installationsprogramm ist nicht signiert. Prüfe vor dem Öffnen die Quelle.
   Führe in PowerShell `Get-FileHash .\file.exe -Algorithm SHA256` mit dem
   tatsächlichen Dateinamen aus. Vergleiche das Ergebnis mit der Prüfsumme
   dieses Builds. Stimmen die Werte nicht überein, brich ab und
   lade die Datei erneut herunter.
3. Installiere für dein Benutzerkonto oder für alle Benutzer. Für die zweite
   Option brauchst du Administratorrechte. Installierst du nur für dein
   Konto, wähle auch den Ordner für deine Runden. Das Installationsprogramm
   zeigt, wie sie darin geordnet werden. Du kannst eine Desktopverknüpfung
   anlegen und Studio als Anwendung zum Öffnen von CSV-Dateien anbieten.
   Öffnest du dann eine Rundendatei im Explorer, startet Studio mit dieser
   Runde ausgewählt; der Arbeitsbereich wechselt nur, wenn die Datei
   außerhalb des aktuellen liegt.
4. Öffne *LFS Race Engineer* über das Startmenü oder die Desktopverknüpfung.
   Für bestehende Runden gehe direkt zu [Runden auswählen](#4-runden-auswählen-und-eine-referenz-festlegen).
   Für Aufnahmen und Live-Daten lies [LFS verbinden](#2-lfs-verbinden).

Beende vor einem Update die Aufnahme und schließe Studio. Installiere die
neue Version im bisherigen Ordner. Beim Wechsel von der alten Anordnung mit
gestapelten Fenstern öffnen sich Karte und Höhenprofil rechts. Größe und
Position des Hauptfensters sowie die Sichtbarkeit des Aufnahmeprotokolls
bleiben erhalten. Die Seite des Installationsprogramms für den Rundenordner
schlägt den bereits verwendeten vor.

Meldet das Installationsprogramm fremde Dateien im Ordner, wähle einen leeren
Ordner oder die bisherige Installation von LFS Race Engineer. Bei der
Deinstallation bleiben Aufnahmen, Profil, gespeicherte Ansichten und
Fahrzeugkalibrierungen erhalten. Siehe [Dateien und Sicherungen](#16-dateien-und-sicherungen).

[Zurück zum Inhalt](#inhalt)

## 2. LFS verbinden

Für Fahrer und Renningenieure richtest du OutSim und OutGauge einmal
ein. InSim muss bei jedem Start von LFS aktiv sein. Für die reine
Zeitnahme als Zuschauer genügt [InSim](#22-insim-in-lfs). Unter Windows
kannst du auch [LFS als Zuschauer starten](#lfs-unter-windows-als-zuschauer-starten).

### 2.1. OutSim und OutGauge

Beende die Aufnahme und schließe LFS. Bei der ersten Nutzung öffne und schließe
es einmal, damit es `cfg.txt` anlegt. Öffne in der Menüleiste von Studio
**LFS konfigurieren… → Fahrer / Ingenieur**. Wähle in
**Aufnahmeeinstellungen…** unterschiedliche UDP-Ports für OutSim und OutGauge.

Unter Windows mit LFS auf diesem PC ist **Automatisch** voreingestellt.

1. Klicke auf **LFS-Ordner wählen…** und wähle den Ordner mit `LFS.exe`
   und `cfg.txt`. Studio prüft die Datei nur auf Anforderung. Beim Start
   sucht es nicht nach Installationen.
2. Prüfe die hervorgehobenen Unterschiede. Klicke auf **Änderungen
   übernehmen** und bestätige. Studio ändert nur OutSim und OutGauge,
   verwendet die aktuellen Ports und blockiert das Schreiben bei Konflikten.
3. Stimmen die Einstellungen überein, klicke auf **LFS mit InSim starten**.
   Der Chatbefehl entfällt. Die Anzeigeoptionen für Zuschauer bleiben aus.

Wähle vor dem Start unter **Anzeigemodus** entweder **Wie in LFS**,
**Fenster** oder **Vollbild**. Aufnahme und Freigabe startest du separat.

Studio merkt sich den geprüften Ordner im lokalen Profil. Mit denselben
Ports kannst du LFS später über dieselbe Schaltfläche starten, ohne
`cfg.txt` erneut einzulesen. Klicke bei geschlossenem LFS zur erneuten
Prüfung oder vor dem Rückgängigmachen auf **Aktualisieren**.

Die Änderungen bleiben erhalten. Studio speichert nur die betroffenen
Einstellungen in deinem lokalen Profil. Du kannst die letzte Änderung je
Installation rückgängig machen. Schließe LFS, wähle denselben Ordner,
klicke auf **Rückgängig** und bestätige.

Wenn du die Datei selbst bearbeiten möchtest, wähle **Manuell**. Bei einem
anderen Betriebssystem oder einem entfernten InSim-Host erscheinen diese
Schritte direkt. Sichere
`cfg.txt` und klicke auf **Zeilen für cfg.txt kopieren**. Ersetze in einem
Texteditor nur die Einträge für OutSim und OutGauge, behalte eine Zeile
pro Einstellung und speichere die Datei. Bei zwei PCs passe beide
IP-Adressen nach Abschnitt 2.3 an. `OutSim Opts 1ff` aktiviert Radkanäle,
Fahrereingaben und Rundendistanz.

Optionale Prüfung auf diesem PC. Kopiere aus der gespeicherten `cfg.txt`
nur die Zeilen für OutSim und OutGauge und klicke auf **Kopierte Zeilen
prüfen**. Studio vergleicht sie mit den aktuellen Einstellungen für
`127.0.0.1` und meldet fehlende oder doppelte Einträge sowie abweichende
Werte. Der Text wird nicht gespeichert.

### 2.2. InSim in LFS

Bei **LFS mit InSim starten** und beim
[Start als Zuschauer](#lfs-unter-windows-als-zuschauer-starten) ist InSim
bereits aktiv. Öffne nach jedem manuellen Start von LFS **LFS konfigurieren…**
und wähle **InSim-Befehl kopieren**. Drücke in LFS <kbd>T</kbd>, füge den
Befehl ein (standardmäßig `/insim 29999`) und drücke die Eingabetaste. Sobald
Studio verbunden ist, leuchtet die Anzeige in der Aufnahmeleiste grün.
Der Befehl gehört nicht in `cfg.txt`.

Zum Prüfen des Overlays wähle **Nur Overlay (keine CSV-Aufnahme)** unter
**Aufnahmeeinstellungen…**, drücke **● AUFNEHMEN** und fahre aus der
Cockpitsicht. Aktiviere die Gang- und Geschwindigkeitsanzeige unter **Overlay**.

### 2.3. Ports

| Dienst | Port | Übertragene Daten |
| --- | --- | --- |
| OutSim | 30000 (UDP) | Position, Geschwindigkeit, Beschleunigung sowie pro Rad Last, Schlupf, Federung und Reifenlufttemperatur |
| OutGauge | 30001 (UDP) | Drehzahl, Gang, Kraftstoff, Kontrollleuchten und Pedalstellungen |
| InSim | 29999 (TCP) | Runden, Zwischenzeiten, Positionen, Flaggen, Boxenstopps und andere Fahrzeuge |

Standardmäßig sendet LFS an `127.0.0.1` auf diesem PC. Sobald du Änderungen
in **Aufnahmeeinstellungen…** speicherst, zeigt **LFS konfigurieren…** die
neuen Ports an. Bei OutSim oder OutGauge wiederhole Abschnitt 2.1 mit den
neuen Zeilen. Bei InSim verwende den neuen Befehl in Abschnitt 2.2.

Läuft LFS auf einem anderen PC, trage unter **Aufnahmeeinstellungen…** bei
**InSim-Host** die Adresse des LFS-PCs ein. Setze dort in `cfg.txt` die Werte
`OutSim IP` und `OutGauge IP` auf die Adresse des PCs mit Studio.

### 2.4. Verbindung prüfen

Prüfe zuerst InSim und fahre dann bei laufender Aufnahme ein paar Meter.
Wechselt der Gang, während die Raddiagramme leer bleiben, prüfe OutSim.
Erkennst du Bewegung, aber weder Kraftstoff noch Gang, prüfe OutGauge.
Beende die Testaufnahme und deaktiviere **Nur Overlay (keine CSV-Aufnahme)**,
bevor du Runden aufzeichnest. Die [Aufnahmeleiste](#9-eine-sitzung-aufnehmen)
zeigt die Verbindung und die Zahl der empfangenen Messwerte getrennt an.

[Zurück zum Inhalt](#inhalt)

## 3. Orientierung in Studio

Die obere Leiste bleibt in der ganzen Anwendung sichtbar. Klicke links auf
**Runden wählen**, um die Rundenliste zu öffnen. Die Fenstermitte zeigt
den in der Leiste gewählten Arbeitsbereich.

| Bereich | Zweck |
| --- | --- |
| **Analyse** | Prüfe Rundenzeiten in **Übersicht**, **Sektoren** und **Stint**. Vergleiche den Grip unter **Reifen** und die Fahrereingaben unter **Bremsen** und **Motor**. Untersuche die Reaktion des Fahrzeugs unter **Federung**, **Dämpfer** und **Fahrbalance**. Bei der Rückkehr öffnet sich das zuletzt verwendete Thema. |
| **Overlay** | Wähle die Anzeigen über dem Spiel und passe jede Ebene an. |
| **Beobachter** | Verfolge einen Fahrer und teile die Live-Sitzung im Browser. |
| **Crew Chief** | Wähle, was Crew Chief dir sagt und wie oft. Der Tab erscheint, wenn du [Aufnahmen mit ihm teilst](#93-aufnahmeeinstellungen). |
| **Telemetriekanäle** | Wähle einzelne Signale und erstelle eigene Diagramme. Der linke Bereich **Kanäle** bezieht sich auf das aktive Diagramm. |

**Streckenkarte** und **Höhenprofil** teilen sich den rechten Bereich. Am
unteren Rand wechselst du zwischen beiden. Ziehe ein Fenster am Titel,
um es anderswo anzudocken oder frei zu platzieren. Unter **Ansicht** öffnest
du geschlossene Fenster wie das **Aufnahmeprotokoll** erneut.
**Ansicht → Anordnung zurücksetzen** stellt die Standardpositionen wieder her.

Über die runde Schaltfläche mit dem Ingenieur unten rechts erreichst du
[deinen eigenen Assistenten](#20-dein-eigener-assistent), der deine Runden
mit dir durchgehen kann.

Die Statusleiste zeigt den Ladefortschritt, die Cursorposition in Metern
oder Sekunden und rechts deinen Arbeitsbereich. Klicke darauf, um
[seine Ordner](#44-runden-in-ordnern-ablegen) zu sehen. Das Infosymbol neben
einer Kennzahl erklärt ihre Bedeutung. Die Kanaldefinitionen findest du
unter **Hilfe → Kanalübersicht…**.

### Was die Anwendung speichert

Studio merkt sich den Arbeitsbereich, ausgewählte Dateien, die noch in diesem
Ordner liegen, feste Referenzen je Fahrzeug und Strecke, eigene Ansichten,
Aufnahmeeinstellungen und Overlay-Positionen. Beim normalen Schließen speichert
Studio die Fensteranordnung. Ein Update der Anordnung kann Fenster wieder auf
ihre Standardseite verschieben.

### Sprache

Wähle unter **Ansicht → Sprache** zwischen **English**, **Español**,
**Français**, **Deutsch**, **Italiano**, **Português**, **Русский**,
**简体中文** und **Türkçe**. Beim ersten Start verwendet Studio die Systemsprache, sofern sie
verfügbar ist, sonst Englisch. Eine Änderung wird beim nächsten Start
wirksam. Du kannst Studio sofort oder später neu starten.

Die Sprache gilt für Studio, Overlay, Beobachter, Kanalhilfe und Handbuch.
Bei einer Interneteinladung können Gäste die Sprache der Zugangsseite
wählen. Nach der Freigabe sehen sie den Beobachter in der Sprache des
Gastgebers.

### Tastenkürzel

| Taste | Aktion |
| --- | --- |
| <kbd>Ctrl</kbd>+<kbd>O</kbd> | **Datei → Arbeitsbereich öffnen…** |
| <kbd>Ctrl</kbd>+<kbd>L</kbd> | Rundenliste öffnen und Suchfeld aktivieren |
| <kbd>Space</kbd> | Aktuelle Runde umschalten, wenn die Liste den Fokus hat |
| <kbd>Esc</kbd> | Schwebende Liste schließen |
| <kbd>F11</kbd> | **Ansicht → Vollbild** · Zwischen Vollbild und vorheriger Fensteransicht wechseln. <kbd>Esc</kbd> beendet den Vollbildmodus auch, wenn kein Menü, Panel oder Dialog die Taste verwendet. |
| <kbd>F5</kbd> | **Datei → Aufnahmen aktualisieren** |
| <kbd>Ctrl</kbd>+<kbd>Q</kbd> | **Datei → Beenden** |
| <kbd>F1</kbd> | **Hilfe → Kanalübersicht…** |
| <kbd>Shift</kbd>+<kbd>F1</kbd> | **Hilfe → Benutzerhandbuch…** |

[Zurück zum Inhalt](#inhalt)

## 4. Runden auswählen und eine Referenz festlegen

### 4.1. Einen Ordner öffnen

Klicke oben links auf **Runden wählen**. Nach der Dateiauswahl zeigt die
Schaltfläche **Runden** und die Anzahl an. Wenn du nur mit der Maus über die
Schaltfläche fährst, bleibt die Liste geschlossen. Mit <kbd>Ctrl</kbd>+<kbd>L</kbd>
kannst du direkt einen Filter eingeben. Die Karte bleibt rechts sichtbar.

Wähle unter **Aufnahmen** die Schaltfläche **Ordner öffnen…** oder drücke
<kbd>Ctrl</kbd>+<kbd>O</kbd>. Wähle den Ordner mit den Aufnahme-CSVs. Studio
durchsucht auch die Unterordner. Prüfe den Pfad neben der Schaltfläche.
Beim Ordnerwechsel werden Filter und bisherige Auswahl gelöscht.

Neue Aufnahmen kommen in denselben Ordner, den *Arbeitsbereich*. Studio
[legt die Runden darin in Ordnern ab](#44-runden-in-ordnern-ablegen). Die
Vorgabe ist `Documents\LFS Race Engineer`. Wähle einen beschreibbaren
Speicherort außerhalb des Spielordners. Mit **Anheften** bleibt die Liste
geöffnet. Schließe das angeheftete Fenster mit ×, um wieder die schwebende
Liste zu verwenden. Diese schließt sich mit einem zweiten Klick, einem Klick
außerhalb oder <kbd>Esc</kbd>. Sie schließt sich auch, wenn du den
Mauszeiger wegbewegst, sofern du nicht gerade suchst.

### 4.2. Eine Runde oder einen Stint auswählen

| Spalte | Bedeutung |
| --- | --- |
| **Datei** | Dateiname |
| **Runde (s)** | Von LFS gemeldete Rundenzeit oder ersatzweise die in der Datei gemessene Zeit. Bei Sitzungen leer |
| **Typ** | **Sitzung** steht für eine komplette Ausfahrt, **Runde** und die Nummer für eine einzelne Runde. **Import** bezeichnet eine aus LFS importierte Runde. **(Teilrunde)** kennzeichnet eine unvollständige Runde, **(Start)** eine Runde aus der Startaufstellung. |
| **Fahrzeug**, **Strecke** | LFS-Codes wie `XFG` und `BL1` |
| **Messwerte** | Anzahl der Messwerte in der Datei |
| **Distanz (m)** | Zurückgelegte Strecke |
| **Größe (KB)** | Dateigröße |
| **Ordner** | Ordner im Arbeitsbereich. Leer, wenn die Datei direkt darin liegt |

1. Filtere nach Dateiname, Fahrzeug, Strecke oder Ordner. Klicke zum
   Sortieren auf die Spaltenüberschriften. Die Auswahlreihenfolge bleibt
   dabei erhalten.
2. Klicke auf eine Zeile, um nur diese Datei zu analysieren. Setze Häkchen
   neben weiteren Runden, um sie einzeln hinzuzufügen. Entferne das Häkchen
   zum Abwählen. Strg und Umschalt sind optional.
3. Grenze für einen Stint die Liste mit dem Filter ein. Über die Schaltfläche
   mit der Anzahl der sichtbaren Dateien markierst du alle auf einmal. Prüfe,
   ob Sitzungsdateien, Teilrunden oder stehende Starts darunter sind. **Auswahl aufheben** entfernt die Häkchen.
4. **Aktualisieren** (<kbd>F5</kbd>) durchsucht den Ordner erneut. Ändert sich
   die Größe oder der Änderungszeitpunkt einer gewählten Datei, lädt Studio
   sie neu. Bei laufender Aufnahme erscheinen neu gespeicherte Runden
   automatisch. Die Erkennung älterer CSVs kann einen Moment dauern.

Auch eine zusätzlich angeheftete Referenz zählt beim Laden als Datei.
Bei bis zu drei Dateien erscheinen Ergebnisse bereits während des Ladens.
Bei vier oder mehr Dateien beachte die Statusleiste. Die Vergleichsdiagramme
werden gemeinsam aktualisiert, sobald alle Dateien geladen sind oder einen
Fehler gemeldet haben. Auf der Karte können Linien schon früher erscheinen.
Wenn du die Auswahl während des Ladens änderst, ersetzt die neue Anfrage
die bisherige. Prüfe vor dem Export, welche Runden angezeigt werden.

### 4.3. Immer mit derselben Runde vergleichen

Die zuerst gewählte Runde ist standardmäßig die Referenz **(Ref.)**.
Klicke beispielsweise auf Runde 3 und setze dann das Häkchen bei Runde 5.
Der Vergleich zeigt die Abweichungen von Runde 5 gegenüber Runde 3.
Auch nach dem Sortieren nach Zeit bleibt Runde 3 die Referenz.

- Zum dauerhaften Vergleich mit Runde 3 klicke mit der rechten Maustaste
  darauf und wähle **Als Referenzrunde festlegen**. Wähle eine vollständige
  Runde mit bekanntem Fahrzeug und bekannter Strecke. Ein Stern (★)
  markiert die feste Referenz.
- Studio speichert pro Fahrzeug und Strecke eine feste Referenz. Welche
  davon gilt, bestimmt die erste gewählte Datei. Ist die Referenzdatei noch
  vorhanden, berücksichtigt Studio sie auch ohne gesetztes Häkchen im Vergleich.
- Wähle im selben Menü **Als Referenzrunde entfernen**, um wieder die
  zuerst gewählte Runde als Referenz zu verwenden.

**Sektoren** und **Stint** verwenden die ausdrücklich gewählten Dateien.
**Dämpfer** vergleicht die ersten beiden gewählten Runden. Setze auch bei
der Referenz ein Häkchen, wenn sie auf diesen Seiten erscheinen soll.
Mit einer Sitzungsdatei untersuchst du die ganze Ausfahrt. Verwende für
Mittelwerte, Trends und theoretische Bestzeit einzelne vollständige fliegende
Runden. Sitzungsdateien, Teilrunden und stehende Starts zählen dafür nicht.

### 4.4. Runden in Ordnern ablegen

Studio speichert jede Runde, sobald sie endet, im Ordner ihrer Strecke,
ihres Fahrzeugs und des Stintbeginns. Die Runden eines Stints mit dem XFG
auf Blackwood GP kommen zum Beispiel nach `BL1\XFG\2026-12-26 10-15-30`. Ein
Stint beginnt mit der Aufnahme und erneut, wenn die Sitzung neu startet oder
Fahrzeug oder Strecke wechseln.

Klicke auf den Arbeitsbereich in der Statusleiste, auf das Ordnersymbol
neben dem Pfad in **Aufnahmen** oder auf **Datei → Rundenordner…**, um die
Ordner und die Zahl ihrer Aufnahmen zu sehen. Wähle einen aus und verwende
die Schaltflächen rechts.

- Mit **Neuer Ordner…** und **Umbenennen…** legst du eigene Ordner an, zum
  Beispiel einen für eine Liga.
- **Gewählte Runden hierher verschieben** bringt die in der Liste angehakten
  Runden in diesen Ordner. **Rückgängig** bringt sie zurück. Du kannst auch
  mit der rechten Maustaste auf eine Runde klicken und
  **In einen Ordner verschieben…** wählen. Dasselbe Menü bietet
  **Nur den zugehörigen Ordner anzeigen** und **Zugehörigen Ordner öffnen**.
- **Runden anzeigen** lässt in der Liste nur die Runden dieses Ordners.
  Lösche den Filter, um wieder alle zu sehen.
- **Im Explorer öffnen** öffnet den Ordner in Windows, um Dateien zu
  kopieren oder zu löschen.
- **Ändern…** wählt einen anderen Arbeitsbereich. Vorhandene Runden bleiben,
  wo sie sind.
- **Aufnahmen ordnen…** bringt Aufnahmen früherer Versionen in den Ordner
  ihrer Strecke und ihres Fahrzeugs. Du siehst zuerst, was wohin kommt, und
  vor deiner Bestätigung wird nichts verschoben. Ordner, die du selbst
  benannt hast, sind anfangs nicht markiert. Außerdem entfernt es die Ordner
  ohne Runden, die frühere Versionen hinterlassen haben, und lässt Aufnahmen
  ohne Angabe von Fahrzeug oder Strecke an ihrem Platz.

Beim Verschieben ersetzt Studio nie eine Datei. Auswahl und feste Referenz
folgen den hier verschobenen Runden. Verschiebst du sie im Explorer, wähle
sie neu aus.

[Zurück zum Inhalt](#inhalt)

## 5. Analyse und Telemetriekanäle

Markiere unter **Aufnahmen** Runden mit demselben Fahrzeug und auf derselben
Strecke. Wähle für den Vergleich einen der neun Tabs unter **Analyse**.

| Tab | Vergleichsmöglichkeiten |
| --- | --- |
| **Übersicht** | Zeitgewinn oder -verlust pro Kurve, Geschwindigkeit, Pedale und Lenkung. |
| **Sektoren** | Zwischenzeiten der markierten Runden und ihre bestmögliche Kombination. |
| **Stint** | Tempo, Konstanz, Kraftstoff und Veränderungen an jedem Rad über eine Ausfahrt. |
| **Reifen** | Schlupf, Temperatur und Last an jedem Rad. |
| **Bremsen** | Bremspunkt, Pedal, Verzögerung, Blockieren und Bremskraft je Achse. |
| **Motor** | Gänge, Drehzahl, Gas, Durchdrehen und Ausgangstempo. |
| **Federung** | Federweg, Dämpfergeschwindigkeit, Wanken, Nicken und Sturz. |
| **Dämpfer** | Verteilung der Kolbenstangengeschwindigkeiten in den ersten beiden markierten Runden. |
| **Fahrbalance** | Schlupf je Achse, Lenkreaktion und kombinierte Beschleunigung. |

In **Übersicht**, **Reifen**, **Bremsen**, **Motor**, **Federung** und
**Fahrbalance** ist die erste Runde im Vergleich (L1) die Referenz. Das kann
die mit dem Stern markierte Runde sein. Bei zwei oder mehr Runden zeigt die
Kopfzeile zunächst die Werte für L2. Mit **Runde** wählst du eine andere
aus. Die Auswahl gilt für alle sechs Tabs. Die Messkurven aller Runden
bleiben erhalten. Wähle L1, um die Referenzwerte ohne Differenzen zu sehen.

**Sektoren**, **Stint** und **Dämpfer** verwenden nur die markierten Runden.
Um die feste Referenz dort einzubeziehen, setze auch bei ihr das Häkchen.
Die Abschnitte 6 bis 8 beschreiben diese Tabs.

**Zum Diagramm** springt direkt zu einem Abschnitt. Wähle in den fünf
technischen Tabs eine Gruppe, um verwandte Diagramme zusammen anzuzeigen.
**Alle Diagramme** stellt die vollständige Liste wieder her. Klicke neben
einem Wert oder Diagramm auf ⓘ für eine Erklärung. Schließe sie mit
<kbd>Esc</kbd> oder einem Klick außerhalb des Fensters.

### 5.1. Eine Kurve mit der Referenz vergleichen

In der **Übersicht** zeigt **Rundenzeit** die gültige LFS-Zeit oder die
anhand der Aufnahme gemessene Zeit, falls keine offizielle Zeit vorliegt.
**Höchsttempo** verwendet die Geschwindigkeit über Grund und ersatzweise
den Tachowert. **Vollgas** und **Auf der Bremse** geben Zeitanteile in Prozent an.

Wähle **Distanz** und klicke in **Kurve für Kurve** auf eine Zeile.
Die nummerierten Bereiche markieren die Kurven auf der Karte. Der Cursor
springt zum Scheitelpunkt, der engsten Stelle der Kurve. Beide Runden
verwenden denselben Scheitelpunkt, auch wenn die Fahrer an unterschiedlichen
Stellen am langsamsten sind. Fehlt die Streckengeometrie, versucht
die Anwendung, die Kurven aus der aufgezeichneten Fahrlinie zu erkennen.
Dann kann die Nummerierung zwischen den Runden abweichen.

| Spalte | Bedeutung |
| --- | --- |
| **Ein [km/h]**, **Min. [km/h]**, **Aus [km/h]** | Geschwindigkeit am Anfang und Ende des Bereichs sowie die niedrigste Geschwindigkeit dazwischen. In Klammern steht die Differenz zur Referenz in km/h. |
| **Bremse [m davor]** | Abstand vom Bremspunkt zum Scheitelpunkt. Es zählt die erste Bremsbetätigung über 2 % bis zur langsamsten Stelle. Bei `146 (16 m früher)` hast du 146 m vor dem Scheitelpunkt gebremst, in der Referenzrunde 130 m davor. |
| **Vollgas [m danach]** | Ab der langsamsten Stelle zählt der erste Punkt mit mindestens 98 % Gas. `89 (19 m später)` bedeutet Vollgas 89 m nach dem Scheitelpunkt, in der Referenzrunde 70 m danach. Negative Werte liegen vor dem Scheitelpunkt. |
| **Über dem Limit [s]** | Sekunden mit Blockieren, Durchdrehen oder seitlichem Rutschen vorn bzw. hinten im markierten Bereich. Angezeigt werden Zeitspannen ab 0,05 s. Sie können sich überschneiden. |
| **Zeit [s]** und **Δ Ref. [s]** | Abschnittszeit und Sekunden, die gegenüber der Referenz gewonnen (−) oder verloren (+) wurden. Balken nach links zeigen Gewinne, nach rechts Verluste. |

Die Suche nach dem Bremspunkt beginnt bis zu 250 m vor dem markierten Bereich,
frühestens am Ende der vorigen Kurve. Die Suche nach Vollgas reicht bis zu
250 m über den Bereich hinaus. Ein Strich in einer Pedalspalte bedeutet, dass
kein Punkt erkannt wurde. Ein Vergleich erfordert einen Punkt auf beiden
Runden. **Geraden** fasst die Streckenabschnitte zwischen den Kurven zusammen,
**Runde** zeigt die Summe.

Wechsle zu **Bremsen** oder **Motor**, um dieselbe Kurve zu untersuchen.
Mit den Pfeilen neben der Auswahl wechselst du von Kurve zu Kurve.
Die Diagramme zeigen zusätzlich bis zu 100 m auf jeder Seite, um Anfahrt
und Ausgang einzubeziehen. **Kurvenzeit** gilt nur für den markierten Bereich.
**Δ Zeit** blendet das seit Rundenbeginn aufgelaufene Zeitdelta ein oder aus.
Bei +0,30 s am Eingang und +0,10 s am Ausgang hast du in der Kurve
0,20 s gewonnen und liegst noch 0,10 s zurück.

**Ganze Runde** stellt die Gesamtwerte und die vollständige Karte wieder her.
Auch nach manuellem Zoomen beziehen sich die Werte wieder auf die ganze Runde.
Zahlendifferenzen ergeben sich aus dem ausgewählten Wert minus der Referenz.
Eine Änderung von 64 % auf 62 % entspricht −2 Prozentpunkten (Pp.).

### 5.2. Bremsen und Kurvenausgang

Beginne in **Bremsen** mit **Pedalreaktion**. Vergleiche Geschwindigkeit,
Bremsbetätigung und Längsbeschleunigung. Negative Beschleunigung bedeutet
Verzögerung. **Max. Verzögerung** zeigt den Betrag in g und verwendet
das 99. Perzentil, um den Einfluss von Spitzen zu verringern. **Bremsvorgänge**
zählt jedes Überschreiten von 2 % Bremsbetätigung einschließlich einer
an der Startlinie bereits laufenden Bremsung.

Suche in **Bremsbalance und Blockieren** das zuerst blockierende Rad
und prüfe die Pedalstellung an dieser Stelle. **Bremsanteil vorn** gibt
den Anteil der Vorderreifen an der Bremskraft an. Er entspricht dem Median
der Messwerte bei mehr als 30 % Bremsbetätigung.

Bei mehr als 5 % Bremspedalweg schätzt Studio die **Bremsleistung** in kW.
Dazu multipliziert es die resultierende Bremskraft aller vier Reifen in
Längsrichtung mit der Geschwindigkeit über Grund. Fehlt diese, verwendet
Studio den Tachowert. Die Bremstemperatur lässt sich daraus nicht ablesen.
Vergleiche bei ähnlichem Eingangstempo, wie hoch die Leistungsspitzen sind
und wie lange sie anhalten.

Öffne in **Motor** die Gruppe **Gangwechsel**, um Geschwindigkeit, Drehzahl
und Gang zu verfolgen. Der Cursor kennzeichnet den Leerlauf (0) als N und
den Rückwärtsgang (−1) als R. Beim Schalten über den Leerlauf zählt nur
ein Wechsel. **Verbrauch** misst die Abnahme des Tankfüllstands von
Rundenbeginn bis Rundenende in Prozent des Tankvolumens. Bei einer Runde
mit Nachtanken steht ein Strich.

**Beide Pedale frei** zeigt den Zeitanteil, in dem Gas und Bremse jeweils
höchstens 2 % betragen. Der Telemetriekanal `coasting` verwendet andere
Grenzen. Er erfasst Rollphasen bei weniger als 5 % an beiden Pedalen und
mehr als 3 m/s. Die beiden Auswertungen können daher voneinander abweichen.

Vergleiche unter **Kurvenausgang**, wann du zuerst Gas gibst, wann du
Vollgas erreichst und ob ein Rad durchdreht. Wenn du früher ans Gas gehst
und trotzdem langsamer aus der Kurve kommst, prüfe zunächst die niedrigste
Geschwindigkeit in der Kurve und ob die Antriebsräder durchdrehen. Vergleiche
dann die Gangwahl.

### 5.3. Balance und Grip an jedem Rad

In **Fahrbalance** zeigt **Einlenken** Lenkeinschlag, Gierrate und Schräglauf.
Vergleiche die gemessene Gierrate mit der Schätzung aus Geschwindigkeit
und Lenkwinkel. Bei gleichem Vorzeichen zeigt die weiter von null entfernte
Linie eine schnellere Drehung. Prüfe, ob mehr Lenkeinschlag bei ähnlichem
Tempo zu mehr Drehung führt.

Für die **Kurvenbalance** schätzt Studio den Schräglauf an jeder Achse. Es
mittelt dazu die Beträge von tan(α) beider Räder. Bei kleinen
Schräglaufwinkeln α entspricht das näherungsweise deren mittlerem Betrag im
Bogenmaß. Für jeden Messpunkt zieht Studio den Wert der Hinterachse von dem
der Vorderachse ab. Angezeigt wird der Median dieser Differenzen in Grad ab
0,5 g Querbeschleunigung nach links oder rechts. Ab +0,5° zeigt Studio
Untersteuern an, bei −0,5° oder weniger Übersteuern und dazwischen neutrales
Verhalten. Bei gewählter Kurve verwendet **Schräglaufbalance** die Messwerte
innerhalb der Markierung. Vergleiche den Wert mit der Rutschdauer jeder
Achse. Ein Median nahe null kann einen Balancewechsel zwischen Ein- und
Ausgang verdecken. **Schräglaufwinkel** stellt **Schräglaufwinkelbalance**
neben **Schwimmwinkel des Fahrzeugs**.

In **G-G · ganze Runde** kombiniert jeder Punkt die Querbeschleunigung auf
der horizontalen Achse mit der Längsbeschleunigung auf der vertikalen Achse.
Alle 0,5 g ist ein Kreis eingezeichnet, bis zum größten dargestellten Wert.
Auch bei gewählter Kurve zeigt das Diagramm die auf der ganzen Runde
erreichten Kombinationen.

In **Reifen** beschreiben zwei Anzeigen unterschiedliche Aspekte der Haftung.

- **Am Limit** zeigt, wie viel Prozent der Rundenzeit bei mindestens einem
  Reifen 95 % oder mehr der Aufstandsfläche gleiten (`SlipFraction` ≥ 0,95).
  Dabei muss kein Blockieren, Durchdrehen oder seitliches Rutschen auftreten.
- **Schlupfereignisse** zeigt diese drei Ereignisse pro Rad. Als Blockieren
  zählen auch zu langsam drehende Räder ab 25 km/h. Durchdrehen bezeichnet
  eine zu schnelle Drehung. Seitliches Rutschen zählt ab 10,8 km/h.
  Tritt dasselbe Ereignis an mehreren Rädern gleichzeitig auf, zählt es
  für die Gesamtdauer nur einmal. Ein Rad kann gleichzeitig durchdrehen
  und seitlich rutschen.

Vergleiche **Grip und Radlast** mit **Temperatur und Radlast** am selben
Streckenpunkt. Gemessen wird die Lufttemperatur im Reifen. **Heißester Reifen**
vergleicht die Mittelwerte der letzten beiden Sekunden für jedes Rad.
**Stint** verwendet jeweils den letzten Messwert.

### 5.4. Bewegungen der Federung

Suche in **Federung** unter **Federweg und Dämpfung** nach abrupten
Änderungen der Kolbenstangengeschwindigkeit. Positive Werte bedeuten
Einfedern, negative Ausfedern. Bei einer einzelnen Spitze prüfe Federweg
und Radlast am selben Punkt auf der Karte.

Der Federweg jeder Achse stammt vom Rad mit der größten Bewegung. Die
Berechnung verwirft jeweils die oberen und unteren 0,5 % der Messwerte,
um den Einfluss einzelner Werte zu verringern. Sie misst die Bewegung der
Federung. Allein daraus lassen sich weder die Bodenfreiheit bestimmen
noch ein Aufsetzen des Fahrzeugs bestätigen.

Verfolge in **Fahrzeuglage und Sturz** das Wanken bei Richtungswechseln,
das Nicken beim Bremsen oder Beschleunigen und den Sturz jedes Rads zur
Fahrbahn. **Wankwinkel pro g** zeigt den Median des absoluten Wankwinkels je g
für Kurven ab 0,5 g Querbeschleunigung. Bei gewählter Kurve erscheinen die größten
Beträge von Wank- und Nickwinkel innerhalb der Kurve.

### 5.5. Telemetriekanäle und gespeicherte Ansichten

Wähle oben **Telemetriekanäle**, um ein bestimmtes Signal zu untersuchen.
Für den Kurvenausgang kannst du beispielsweise im Tab Antriebsstrang die
Raddrehzahlen mit der Tachoanzeige und der Geschwindigkeit über Grund vergleichen.

Eine Ansicht fasst Tabs, Diagramme und Signale zusammen. Du kannst sie
für andere Runden wiederverwenden. Die unter **Aufnahmen** gewählten
Dateien werden gesondert gespeichert.

Oben in der Auswahlliste stehen zuerst zwei integrierte Ansichten und
dann deine eigenen. Mit **Leere Ansicht** beginnst du mit einem leeren
Diagramm. Markiere in **Kanäle** die Signale, die du vergleichen möchtest.

Die **Standardansicht** verteilt die Diagramme auf sechs Tabs.

| Tab | Vergleichsmöglichkeiten |
| --- | --- |
| Pedale | Stellung und Betätigungsgeschwindigkeit von Gas und Bremse, gleichzeitige Betätigung (beide über 5 %), Rollenlassen (beide unter 5 % bei mehr als 3 m/s) und Bremsen mit Lenkeinschlag. In Abschnitt 5.2 gilt für das Fahren ohne Pedalbetätigung ein anderer Grenzwert. |
| Kontakt | Längsschlupf, Schräglaufwinkel und Verlustleistung jedes Reifens sowie Reifenlufttemperaturen als Balken. |
| Radlasten | Lastverlagerung in Längs- und Querrichtung, Lastverteilung und Einfederung vorn und hinten. |
| Lenkung | Lenkwinkel der beiden Vorderräder, Lenkmoment, Lenkbewegungen und Korrekturen. |
| Kräfte | Längs- und Seitenkräfte der Reifen und die Beschleunigungen des Fahrzeugs im G-G-Diagramm. |
| Antriebsstrang | Motordrehzahl, Raddrehzahlen, Tachoanzeige, Geschwindigkeit über Grund und Kupplungsbetätigung. |

**Speichern** sichert alle Tabs der Ansicht, ihre Diagramme und die Kanäle
jedes Diagramms. Vergib einen Namen für deine Kopie, wenn du von einer
integrierten Ansicht ausgehst. Sie erscheint in derselben Auswahlliste.
Ein Punkt auf der Schaltfläche kennzeichnet ungespeicherte Änderungen.

Über den Pfeil neben **Speichern** erstellst du mit **Speichern unter…**
eine Kopie unter neuem Namen. Mit **Löschen** entfernst du die geöffnete
eigene Ansicht. Beide integrierten Ansichten bleiben verfügbar. Wenn du
die Ansicht wechselst oder die Anwendung schließt, kannst du ausstehende
Änderungen vorher speichern.

### 5.6. Tabs und Diagramme anordnen

- Wähle **Tab** unter **+ Hinzufügen**, um einen Tab anzulegen. Doppelklicke
  zum Umbenennen auf seinen Namen oder ziehe ihn an eine andere Stelle.
  Ein Rechtsklick bietet **Tab umbenennen…** und **Tab schließen**.
  Jede Ansicht behält mindestens einen Tab.
- Öffne **+ Hinzufügen** und wähle **Liniendiagramm**, **Balken** oder
  **XY-Streudiagramm**, um dem aktuellen Tab ein Diagramm hinzuzufügen.
- Klicke auf ein Diagramm oder seinen Titel. Der blaue Rahmen markiert
  das Diagramm zum Bearbeiten oder Exportieren. Seine Signale erscheinen
  in der Seitenleiste **Kanäle**. **Nur dieses Diagramm** vergrößert das
  aktive Diagramm. Ein erneuter Klick zeigt die übrigen Diagramme wieder
  an und behält den Zoom bei.
- Mit den Pfeilen in der Titelleiste verschiebst du ein Diagramm nach
  oben oder unten, mit dem Kreuz entfernst du es. Ziehe die Trennlinie
  zwischen zwei Diagrammen, um ihre Höhe anzupassen. Der Stift öffnet
  **Diagramm bearbeiten** zum Ändern von Titel, Typ und Kanälen.

Je nach Diagrammtyp kannst du die Signale auf unterschiedliche Weise vergleichen.

- Ein **Liniendiagramm** fasst bis zu acht Kanäle. **Überlagert** gruppiert
  kompatible Kanäle nach Skala und Einheit. Entferne den Haken für eine
  eigene Zeile pro Kanal. **Norm.** skaliert jeden Verlauf auf 0 bis 1.
  So kannst du die Form von Signalen mit verschiedenen Einheiten vergleichen.
- **Balken** gruppiert die Balken nach Kanal, je einen pro Runde. **Am Cursor**
  wechselt zwischen Rundenmittel und dem letzten Messwert unter dem Cursor.
  Bis zur ersten Cursorposition zeigen die Balken Rundenmittelwerte.
- Ein **XY-Streudiagramm** trägt einen Kanal gegen einen anderen auf.
  Markiere zuerst X, dann Y. Alternativ kannst du im Editor suchen und
  **X zuweisen** oder **Y zuweisen** wählen. Das G-G-Diagramm im Tab
  Kräfte zeigt Quer- und Längsbeschleunigung gegeneinander.

### 5.7. Kanäle in der Seitenleiste auswählen

Setze oder entferne das Häkchen, um ein Signal zum aktiven Diagramm
hinzuzufügen oder daraus zu entfernen. Die geschlossene Seitenleiste
öffnest du in **Telemetriekanäle** über **Ansicht → Kanäle** wieder.

| Gruppe | Inhalt |
| --- | --- |
| **Fahrer** | Gas, Bremse, Kupplung, Handbremse, Lenkung, Lenkmoment |
| **Fahrzeug** | Tachoanzeige und tatsächliche Geschwindigkeit über Grund |
| **Motor** | Drehzahl, Gang, Kraftstoff, Turbo |
| **Chassis** | Beschleunigung, Geschwindigkeit, Drehung und Lage des Fahrzeugs |
| **Federung** | Federweg, Last, Dämpfergeschwindigkeit, Lenkwinkel |
| **Reifen** | Schlupf, Kräfte, Temperatur, Bodenkontakt |
| **Berechnete Kanäle** | Untersteuern, Lastverlagerung, Reibwertausnutzung und weitere Größen |
| **Strecke** | Krümmung, Steigung, Breite, Abstand zur Referenzlinie |
| **Fahrhilfen** | Kontrollleuchten für Traktionskontrolle, ABS, Boxenlimiter und Blinker |
| **Runde** | Zeit und Position auf der Runde |
| **Kontext** | Fahrzeug, Strecke, Wetter, Runden- und Zwischenzeiten |

Suche nach Name, Gruppe, CSV-Kennung oder Einheit. Die Suche akzeptiert
mehrere Wörter und ignoriert Akzente. Englische Namen funktionieren in
allen neun Sprachen. So findet `wheel_FL` die Signale des linken Vorderrads.
*Verfügbar* zeigt numerische Kanäle der Referenzrunde, **Ausgewählt** die
Kanäle des aktiven Diagramms. Kombiniere beide Filter, ohne Auswahl oder
Reihenfolge zu ändern. Fehlende Kanäle erscheinen abgeblendet. Wenn du
eine andere Runde lädst, bleibt deine Diagrammkonfiguration erhalten.

Eine Voreinstellung speichert die Kanäle eines einzelnen Diagramms. Wähle
**Standardwerte**, **Reibkreis**, **Lastverlagerung** oder eine gespeicherte
Voreinstellung, um die Kanäle des aktiven Diagramms zu ersetzen. Unter **Aktionen**
verwaltest du Voreinstellungen mit **Speichern…** und **Löschen**. **Alle abwählen**
entfernt alle Häkchen. **Aufklappen** und **Zuklappen** zeigen die Inhalte
der Gruppen an oder blenden sie aus.

**Hilfe → Kanalübersicht…** (<kbd>F1</kbd>) erklärt zu jedem Kanal Messgröße,
Einheit und Auswertung.

### 5.8. Diagramme lesen und Cursor synchronisieren

**Distanz** vergleicht dieselbe Position in Metern ab der Ziellinie.
Die Entfernungen vom Startplatz bis zur ersten Überquerung der Linie
sind negativ. **Zeit** vergleicht die Sekunden seit dem ersten Messwert
jeder Datei. So untersuchst du einen Stopp oder eine Aufnahme ohne
Streckenposition. Karte und Höhenprofil folgen der gewählten Achse.

- Bewege den Cursor über ein Diagramm oder spiele die Runde auf der Karte
  ab. Auf den Analyseseiten erscheinen die nächstgelegenen Messwerte und
  die der Referenzrunde neben dem Diagrammtitel. Bei einem einzelnen
  kontinuierlichen Signal siehst du auch die Differenz, wenn sich die
  angezeigten Werte unterscheiden.
- In **Telemetriekanäle** findest du die Werte unten in **Kanäle**.
  Beim Verlassen des Diagramms behält die Tabelle die letzte Position bei.
  Bei drei oder mehr Runden wählst du die neben L1 angezeigte Runde, ohne
  die Verläufe zu ändern. Ein Strich bedeutet, dass ein Messwert fehlt.
- Das Mausrad zoomt entlang der Runde. Ziehe zum Verschieben oder
  doppelklicke für die gesamte Runde. **Zoom zurücksetzen** macht dies
  für alle Diagramme des Tabs. In **Analyse** bewegen sich die Diagramme
  einer Seite mit gemeinsamer Rundenachse zusammen. In **Telemetriekanäle**
  synchronisiert sie **X koppeln**.

Die Legende kennzeichnet die Runden. Zeigt eine Zeile ein Signal, hat
jede Runde eine eigene Farbe. Bei mehreren Signalen in einer Zeile steht
die Farbe für das Signal, der Linienstil für die Runde. Ja/Nein-Anzeigen
wie das Blockieren haben eine Spur pro Runde. Sie ist ausgefüllt, wo das
Signal aktiv ist.

Die vier Diagramme derselben Messgröße verwenden eine gemeinsame Skala. In der
Vierradansicht stehen die Vorderräder oben und die Hinterräder unten.
FL und FR bedeuten vorn links und vorn rechts, RL und RR hinten links
und hinten rechts. Pedale reichen von 0 bis 100 %, die Beschleunigung
hat ihren Nullpunkt in der Mitte, die Geschwindigkeit beginnt bei null.
Einzelne Spitzen können außerhalb der sichtbaren Skala liegen, damit
der Rest der Runde lesbar bleibt. Die vertikale Skala bleibt beim
Zoomen entlang der Runde unverändert.

Bei mindestens zwei über die Distanz vergleichbaren Runden zeigt der
Streifen **Δ Zeit** den Abstand zu L1 in Sekunden. Oberhalb von null
liegst du zurück, unterhalb führst du. Gepunktete Linien markieren die
InSim-Zwischenzeiten der Referenz, sofern vorhanden. Die gestrichelte
gelbe Linie zeigt, soweit möglich, den kumulierten Abstand für die
Kombination der besten Sektoren. Sie wird an jedem Sektorende aktualisiert.
Die theoretische Linie auf der Karte ist eine eigene geometrische Schätzung.

### 5.9. Bilder und Daten exportieren

Warte, bis die Runden geladen sind, und prüfe die Legende. Um die ganze
Runde aus einem vergrößerten Diagramm zu exportieren, klicke vor dem
Speichern auf **Zoom zurücksetzen**.

In **Analyse** speichert **PNG** neben einem Diagramm dessen Bild und
**CSV** dessen Daten. Distanz- und Zeitdiagramme exportieren den sichtbaren
Abschnitt. Die vier Raddiagramme werden zusammen gespeichert. Das
G-G-Diagramm enthält beide Koordinaten jedes Punkts. Der Delta-Streifen
hat eigene Schaltflächen bei der Rundenlegende.

Klicke in **Telemetriekanäle** auf das zu exportierende Diagramm. Bei
wenig Platz verkürzen sich die Beschriftungen auf **PNG** und **CSV**.
Die Menüs bleiben erhalten.

- **PNG exportieren…** speichert das aktive Diagramm als Bild. Der Pfeil
  bietet **Aktives Diagramm…** und **Ganzer Tab…**. Letzteres enthält auch
  bei **Nur dieses Diagramm** alle Diagramme des Tabs und das Delta, falls
  sichtbar. Überschrift und Legende nennen Fahrzeug, Strecke, Runden,
  Zeiten und Farben. Distanz- und Zeitdiagramme zeigen auch Achse und Bereich.
- **CSV exportieren…** speichert das aktive Diagramm. Ein Liniendiagramm
  ergibt je Runde eine Zeile pro sichtbarem Messpunkt. Balken liefern eine
  Zeile pro Runde mit Mittelwert oder Cursorwert. Ein XY-Streudiagramm
  speichert jedes Wertepaar. Die Einheiten bleiben auch bei normierter
  Darstellung auf dem Bildschirm erhalten.
- Bei **Distanz** kannst du mit dem Pfeil neben **CSV exportieren…** ein
  Liniendiagramm oder alle Liniendiagramme eines Tabs in 5-m-Intervalle
  gruppieren. Jede Zeile enthält Position, Rundenzeit, Abstand zur
  Referenz und Mittelwert jedes Kanals. Ein Ereignis erhält den Wert 1,
  wenn es irgendwo im Intervall eintrat. Für den Gang gilt der letzte
  verfügbare Wert im Intervall. Eine leere Zelle bedeutet, dass dieser
  Kanal an den Messpunkten keinen Wert hatte. Fehlen in einem ganzen
  Intervall Messpunkte, werden kontinuierliche Werte möglichst interpoliert,
  der vorherige Gang übernommen und Ereignisse auf 0 gesetzt. Bei
  getrennten Achsen gilt für den Export des ganzen Tabs der Bereich
  des ersten Liniendiagramms.

Zeilen, die mit `#` beginnen, beschreiben den CSV-Inhalt. Öffne die Datei
in einer Tabellenkalkulation oder lies sie in Python mit
`pandas.read_csv(path, comment="#")` ein.

Diagramm-CSVs verwenden Anzeigeeinheiten und gerundete Werte. Bewahre
die ursprüngliche [Aufnahmedatei](#9-eine-sitzung-aufnehmen) für genaue
Analysen oder das erneute Öffnen der Runde in Studio auf.

[Zurück zum Inhalt](#inhalt)

## 6. Dämpfer

Markiere eine oder zwei Runden in **Aufnahmen**. Die erste ist A mit
gefüllten Balken. Die zweite ist B mit Umrissen über A. Wenn du weitere
Runden markierst, werden nur die ersten beiden verglichen. Prüfe ihre
Namen in der Legende.

Jedes Histogramm zeigt, wie häufig sich die Kolbenstange des Dämpfers am
jeweiligen Rad mit welcher Geschwindigkeit bewegt hat. Links ist die
Zugstufe, rechts die Druckstufe. Jeder Balken zeigt den prozentualen Anteil
der Messpunkte in Bewegung im jeweiligen Geschwindigkeitsbereich. Messwerte
mit stillstehender Kolbenstange (0 mm/s) zählen auch dann nicht mit, wenn
das Auto fährt. Machen sie in einer der Runden mindestens 0,05 % der
Messwerte aus, wird ihr Anteil für das Rad separat angezeigt. Alle vier
Räder und beide Runden teilen sich eine Skala.

**Grenze für langsame Bewegung** legt die beiden gestrichelten Linien fest. Die
Vorgabe beträgt 25 mm/s. Du kannst 5 bis 100 mm/s einstellen. Zwischen den
Linien erkennst du oft das Wanken und Nicken der Karosserie. Schnelle
Bewegungen außerhalb dieses Bereichs können durch Bodenwellen oder Kerbs
entstehen. Schraffierte
Randbalken zeigen Messwerte außerhalb des Diagrammbereichs, standardmäßig
über 200 mm/s in beiden Richtungen. Sie sind separat dargestellt, damit
die Skala der übrigen Balken erhalten bleibt.

Bei einer Runde zeigt die Tabelle für Zug- und Druckstufe jeweils die mittlere
Kolbenstangengeschwindigkeit und den Anteil langsamer und schneller Bewegungen. Bei zwei
Runden vergleicht sie die Mittelwerte und die Anteile schneller Bewegungen.
Die Kopfzeile hebt die größte Änderung im schnellen Bereich (B − A) mit
Rad, Richtung und Differenz in Prozentpunkten hervor. Verwende beim
Vergleich von Fahrten dieselbe Grenze. Eine schnelle Bewegung auf der
Runde findest du im Diagramm der Dämpfergeschwindigkeit unter **Federung**.

**PNG** speichert die vier Histogramme. **CSV** enthält Geschwindigkeit,
Grenze und prozentualen Anteil der Messwerte nach Rad und Runde.

[Zurück zum Inhalt](#inhalt)

## 7. Sektoren

In diesem Tab findest du den Abschnitt mit dem größten Zeitpotenzial.
Hat mehr als die Hälfte der markierten Runden dieselbe Anzahl an
InSim-Zwischenzeiten, legt der Median der jeweiligen Messpositionen die
Sektorgrenze fest. In der Kopfzeile steht **InSim-Zwischenzeiten**.
Andernfalls teilt die Anwendung die Distanz in drei gleich lange Abschnitte.

- **Beste Sektorsumme** ist die kleinste Summe einer einzelnen gewerteten
  fliegenden Runde. Die Zeiten an den Sektorgrenzen werden zwischen den
  Messpunkten interpoliert. Die Summe kann um Millisekunden von der
  Rundenzeit unter **Übersicht** und **Stint** abweichen.
- **Theor. Bestzeit** addiert die besten Sektorzeiten, auch aus verschiedenen
  Runden. Zu jedem Sektor siehst du die zugehörige Runde.
- **Zeitpotenzial** zieht die theoretische Bestzeit von der besten
  Sektorsumme ab. So bleiben bei 90,40 s minus 90,10 s noch 0,30 s.

Klicke zum Sortieren auf einen Spaltenkopf. Jede Zelle vergleicht ihre
Zeit mit der grün hervorgehobenen Spaltenbestzeit. Die letzte Spalte
zeigt die **Sektorsumme**, die letzte Zeile die theoretische Bestzeit.
Wähle eine fliegende Runde, um den größten Zeitverlust und den Anteil
dieses Sektors am gesamten Zeitverlust der Runde zu sehen. Bei 0,20 s
Verlust in einem Sektor und insgesamt 0,50 s entfallen 40 % auf diesen
Sektor.

Die Balken gruppieren die Differenzen in Sekunden nach Runde mit einer
Farbe pro Sektor. Eine Runde mit stehendem Start erscheint abgeblendet
mit ungefüllten Balken. Nur vollständige fliegende Runden können
Sektorbestzeiten setzen. Aufnahmen ohne vollständige Sektorabdeckung
fehlen in der Tabelle. Lies die Hinweise zu ausgeschlossenen Runden
vor der Auswertung.

**PNG** speichert das Diagramm. **CSV** listet jede Runde auf, ob sie
für Sektorbestzeiten zählt und wie groß der Rückstand auf die Bestzeit
jedes Sektors ist.

[Zurück zum Inhalt](#inhalt)

## 8. Stint

Markiere einzelne Rundendateien aus einer Sitzung. Die Anwendung ordnet
sie in der gefahrenen Reihenfolge an. Die Anzahl umfasst alle geladenen
Runden. Für Mittelwerte und Trends entfallen Sitzungsdateien, Teilrunden,
Runden mit stehendem Start sowie Runden mit Boxenein- oder -ausfahrt. Hinweise
unter den Kennzahlen nennen ausgeschlossene Runden und Boxenstopps.

Mit **Runde ablesen** markierst du eine Runde in jedem Diagramm mit einer
senkrechten Linie und siehst ihre Werte neben dem jeweiligen Titel.
Bei mindestens zwei gewerteten Runden mit demselben Fahrzeug auf
derselben Strecke siehst du den Abstand zur Bestzeit. Der Abstand zur
Vorrunde erfordert aufeinanderfolgende Runden derselben Sitzung.
**Alle Runden** stellt die Übersicht wieder her.

### 8.1. Tempo und Reichweite

- **Ø Runde** gibt an, wie viele Runden in den Mittelwert eingehen.
  **Konstanz** zeigt ihre Standardabweichung in Sekunden. Kleinere
  Werte stehen für gleichmäßigere Zeiten. **Theor. Bestzeit** und
  der Abstand dazu werden sektorweise berechnet.
- **Tempotrend** schätzt die Änderung in Sekunden pro Runde anhand einer
  Ausgleichsgeraden durch die Zeiten. Positive Werte bedeuten, dass
  du langsamer wirst, negative, dass du schneller wirst. Zwei Runden
  ergeben nur ein Intervall. Prüfe einzelne Runden, bevor du einen
  Trend auf Reifenverschleiß zurückführst.
- **Verbrauch pro Runde** zeigt den Durchschnitt in Prozent des Tankinhalts.
  Runden mit Nachtanken liefern keinen Verbrauchswert. **Restkraftstoff**
  teilt den letzten verfügbaren Tankstand am Ende einer gewerteten Runde
  durch den Durchschnittsverbrauch. Unter zwei Runden erscheint der Wert
  gelborange, unter einer rot.

Bei Höchstgeschwindigkeit und maximalen Beschleunigungen wird jeweils die
Runde mit dem Spitzenwert angegeben. In Längsrichtung zählen Beschleunigen
und Bremsen dem Betrag nach. Wie in der Analyse einer Runde verwenden beide
Spitzenwerte das 99. Perzentil, um den Einfluss einzelner Ausreißer zu
verringern.

### 8.2. Diagramme nach Runde

1. **Rundenzeiten** markiert die beste Runde mit einer gestrichelten Linie.
   Hohle Punkte zählen nicht zum Mittelwert. Ein Pfeil am Rand markiert
   Zeiten außerhalb der Skala.
2. **Restkraftstoff am Rundenende** zeigt den verbleibenden Tankinhalt
   in Prozent.
3. **Kraftstoffverbrauch pro Runde** hat eine eigene Skala. Bei einer
   Runde mit Nachtanken fehlt der Balken.
4. **Reifentemperatur am Rundenende** verwendet die zuletzt gemessene
   Lufttemperatur im Inneren jedes Reifens.
5. **Max. Vertikallast (Federung)** zeigt den Spitzenwert jedes Rads.
   Eine Spitze kann beim Überfahren eines Kerbs auftreten.
6. **Reibwertausnutzung P95 (Reibkreis)** zeigt den Wert, den etwa 5 %
   der Messwerte des jeweiligen Rads übersteigen. Die Linie bei 1,0
   markiert die geschätzte Grenze.
7. **Gripindex (pro Rad)** ist der Grip, den jeder Reifen im Mittel der
   Runde übrig hatte, von 0 bis 100. LFS meldet den Anteil der
   Aufstandsfläche, der rutscht; der Rest ist der verbleibende Grip, der
   Prozentwert, den das Overlay live zeigt. Ein stärker beanspruchter
   Reifen, oder einer, der länger nahe am Limit arbeitet, zeigt einen
   niedrigeren Wert.
8. **Dämpfergeschwindigkeit – Effektivwert (RMS)** zeigt das quadratische
   Mittel der Kolbenstangengeschwindigkeit. Schnelle Bewegungen fallen
   stärker ins Gewicht.

Die Legende **Räder** bleibt beim Scrollen sichtbar. Diagramme ohne Daten
werden ausgeblendet. Speichere das gewünschte Diagramm mit **PNG** oder
**CSV**. Vergleichst du beispielsweise steigende Reifentemperaturen mit
sinkendem Tempo, prüfe auch Kraftstoff und Schlupfereignisse derselben Runden.

[Zurück zum Inhalt](#inhalt)

## 9. Eine Sitzung aufnehmen

Die Aufnahmeleiste bleibt beim Analysieren von Runden oder Verfolgen
eines Fahrers verfügbar. Sie zeigt die InSim-Verbindung getrennt von
der Anzahl der Messwerte an.

### 9.1. Starten und stoppen

1. Prüfe vor dem Verlassen der Garage Arbeitsbereich und Aufnahmeeinstellungen.
   Deaktiviere **Nur Overlay (keine CSV-Aufnahme)**, um Dateien zu speichern.
2. Drücke **● AUFNEHMEN**. Du kannst im Menü, in der Garage oder auf der
   Strecke beginnen. Beim Starten der Aufnahme ist die Schaltfläche kurz
   inaktiv. Der Text unter der Leuchte zeigt, worauf Studio wartet.
3. Fahre im Cockpit oder in der benutzerdefinierten Ansicht. Wechsle bei
   Bedarf in LFS mit V die Kamera. Prüfe, ob die Anzahl der Messwerte
   steigt. **Aufgezeichnete Runden** zählt die vollständigen Runden, die
   beim Überqueren der Ziellinie geschrieben werden. Die Strecke bis zur
   ersten Überquerung und die von **■ STOPP** abgebrochene Runde zählen
   nicht als Runden: Der Zähler ergänzt dafür „(+ Ausfahrrunde)“.
4. Drücke **■ STOPP** und warte, bis Studio die Dateien fertig geschrieben
   hat. Prüfe die neuen Dateien unter **Aufnahmen**. Lies eine eventuelle
   Fehlermeldung vor dem nächsten Start.

Die Schaltfläche wechselt zu **■ STOPP**, sobald der Prozess läuft. Die
Aufzeichnung der Messwerte beginnt oberhalb von 3 m/s (10,8 km/h). Eine
Außenkamera kann OutSim unterbrechen, obwohl OutGauge weiterläuft. Für
vollständige Messwerte benötigt Studio beide. Im reinen Overlay-Modus
bleiben die Aufnahmezähler verborgen und im Arbeitsbereich wird nichts
gespeichert.

### 9.2. Verbindungsanzeige

Auch bei gestoppter Aufnahme prüft Studio alle zwei Sekunden, ob LFS
erreichbar ist. Es fragt den Status über eine eigene InSim-Verbindung
namens `RaceEngineer UI` ab. Der Aufnahmeprozess baut beim Start seine
eigene Verbindung auf.

| Leuchte | Bedeutung |
| --- | --- |
| Grau | Studio sucht noch nach LFS oder hat kein lokales Spiel erkannt. |
| Gelborange | Studio wartet, versucht es erneut oder kann InSim nicht verwenden. Prüfe den Text neben der Leuchte und den Port. Bei einem anderen Rechner kann Studio nicht feststellen, ob das Spiel geöffnet ist. |
| Grün | InSim ist verbunden. Der Text kann LFS-Version, Strecke, Fahrzeug und Kamera anzeigen. Bei **Nur Overlay (keine CSV-Aufnahme)** bleibt die Leuchte während der Aufnahme grün. |
| Rot | Der Aufnahmeprozess ist im CSV-Modus verbunden. Prüfe, ob die Anzahl der Messwerte steigt und das Fahrzeug somit Daten sendet. |

Grün bestätigt nur die InSim-Verbindung. Raddaten und Instrumentenwerte
kommen getrennt über OutSim und OutGauge. Fehlt eine dieser beiden
Datengruppen, prüfe die Schritte unter [LFS verbinden](#2-lfs-verbinden).

### 9.3. Aufnahmeeinstellungen

Öffne **Einstellungen…** in der Leiste oder **LFS konfigurieren… →
Aufnahmeeinstellungen…**. Studio merkt sich die Werte für die nächste
Aufnahme.

| Feld | Eingabe |
| --- | --- |
| **Basisdateiname** | Anfang der Dateinamen (Vorgabe `stint`) |
| **InSim-Host** | `127.0.0.1`, wenn LFS auf diesem Rechner läuft |
| **InSim-Port** | 29999, sofern du bei `/insim` keine andere Nummer verwendet hast |
| **OutSim-Port**, **OutGauge-Port** | 30000 und 30001, sofern du sie in LFS nicht geändert hast |
| **Nur Overlay (keine CSV-Aufnahme)** | aktivieren für ein Overlay ohne CSV-Aufzeichnung |

**Mit anderen Programmen teilen** leitet eingehende Pakete während der
Aufnahme weiter. Verwende pro Datenstrom einen eigenen Eingangsport und
sende Kopien an die anderen Anwendungen. Auch der reine Overlay-Modus
unterstützt die Weiterleitung.

| Feld | Funktion |
| --- | --- |
| **Crew Chief** | öffnet beim Start einer Aufnahme Crew Chief mit ausgewähltem LFS und sendet ihm eine Kopie von OutSim |
| **SimHub** | sendet eine Kopie von OutSim an Port 63393 und eine von OutGauge an Port 63392, auf denen SimHub lauscht |
| **OutSim auch senden an:**, **OutGauge auch senden an:** | ein Port (`4445`) oder für einen anderen Rechner ein Host mit Port (`192.168.1.20:30000`), mehrere Ziele durch Kommas getrennt |

Crew Chief ist ein eigenständiges Programm mit eigenem Installationsprogramm.
Aktiviere sein Kästchen und starte eine Aufnahme: Studio öffnet es mit
ausgewähltem LFS. Findet Studio es auf diesem PC nicht, lädt **Crew Chief
herunterladen** das Installationsprogramm von
[thecrewchief.org](https://thecrewchief.org/), und mit **CrewChiefV4.exe
wählen** gibst du eine schon vorhandene Kopie an. Läuft LFS auf diesem PC,
bleibt `cfg.txt` unverändert, denn Aufnahme und Crew Chief teilen sich den
Port 30000. Ein bereits geöffnetes Crew Chief lässt Studio, wie es ist.

Braucht ein anderes Programm einen Port der Aufnahme oder läuft LFS auf einem
anderen PC, schlägt Studio einen freien Port vor, beginnend bei 30002 für
OutSim oder 30003 für OutGauge. Speichere die Einstellungen. Wiederhole bei
geschlossenem LFS Abschnitt 2.1 mit den neuen Werten. Eine neue Zeile könnte
etwa `OutSim Port 30002` lauten.

Lass die automatische LFS-Konfiguration von SimHub bei dieser Einrichtung
ausgeschaltet. Prüfe vor der Fahrt die Ziele. Weitergeleitete Datenströme
enthalten deine Live-Telemetrie.

#### Auswählen, was Crew Chief dir sagt

Ist das Kästchen aktiviert und das Programm installiert, erscheint **Crew
Chief** neben **Beobachter**. Dort wählst du, ob es sofort spricht, was es dir
sagt, wie oft und in welchen Einheiten. Lautstärke, Stimmen, Tasten und
Spracherkennung findest du in seinem eigenen Fenster: **Crew Chief öffnen**
startet das Programm und **Fenster anzeigen** holt es nach vorn.

Crew Chief liest seine Einstellungen beim Öffnen. Ist es geschlossen, legt
**Speichern** sie für das nächste Mal bereit. Ist es geöffnet, heißt die
Schaltfläche **Speichern und Crew Chief neu starten**, denn Studio muss es
schließen und wieder öffnen. Vermeide das mitten im Rennen: Startet Crew Chief
dort neu, verzählt es sich bei den Runden. Während eine Aufnahme läuft, erinnert
dich der Tab über der Schaltfläche daran.

Studio ändert nur, was du auswählst, und zwar in dem Profil, das Crew Chief
verwendet. Eine Ausnahme gibt es: Crew Chief führt eine Liste der angebotenen
Spiele, und bei einer Neuinstallation fehlt LFS darin. Studio trägt es deshalb
ein, bevor es das Programm öffnet.

### 9.4. Aufnahmeprotokoll

**Ansicht → Aufnahmeprotokoll** öffnet die Meldungen des Aufnahmeprozesses.
Bleibt die Zahl der Messwerte bei null, prüfe die neuesten Meldungen auf
Portkonflikte, unerreichbare Adressen oder Schreibfehler. Die Anwendung
schreibt auch [Diagnoseprotokolle](#16-dateien-und-sicherungen).

### 9.5. Dateien und Wiederherstellung

Studio speichert eine CSV-Datei pro Runde im Arbeitsbereich, im
[Ordner ihrer Strecke, ihres Fahrzeugs und ihres Stints](#44-runden-in-ordnern-ablegen).
Die Datei erscheint am Ende der Runde. Bricht die Aufnahme ab, bleibt die
laufende Runde als Teilrunde erhalten. Wurde auch Studio geschlossen,
erscheint diese Runde bei der nächsten Aufnahme. Aufnahmen früherer
Versionen enthalten zusätzlich eine Sitzungsdatei mit der gesamten Fahrt.

- Einzeldateien enthalten Fahrzeug, Strecke und Rundennummer im Namen. Runde
  00 reicht vom Aufnahmestart bis zur ersten Überquerung der Ziellinie. Das
  kann eine Ausfahrt aus der Box oder ein stehender Start sein. Auch die
  beim Drücken von **■ STOPP** laufende Runde bleibt erhalten. **Aufnahmen**
  kennzeichnet solche Fälle gegebenenfalls mit **(Teilrunde)** oder
  **(Start)**. Ein Name sieht so aus:
  `stint_20260705-105953_XFG_BL1_lap01.csv`, also Beginn des Stints,
  Fahrzeug, Strecke und Runde.

Studio schreibt während der Fahrt und verwendet nach Möglichkeit die
LFS-Rundenzeit. Meldet die Aufnahmeleiste einen Schreibfehler, stoppe die
Aufnahme, prüfe freien Speicherplatz und Schreibrechte des Ordners und
starte eine neue Aufnahme. Eine Datei mit der Endung `.csv.part` kann nur
einen Teil der Runde enthalten. Lass sie bei Vergleichen weg. Prüfe nach
einer Unterbrechung die letzte Runde vor dem Vergleich. Wenn LFS während
der Aufnahme neu startet, versucht Studio, die Verbindung wiederherzustellen.
Aktiviere InSim in LFS erneut und prüfe, ob wieder Messwerte hinzukommen.

[Zurück zum Inhalt](#inhalt)

## 10. Der Tab Overlay

Wähle unter **Overlay**, welche Fenster über LFS erscheinen. Du kannst
die Bedienelemente vor der Fahrt ausprobieren.

Als Zuschauer aktivierst du **Regie**, um die
[LFS-Kamera zu steuern](#109-regie). Dieses eigene Desktopfenster funktioniert
ohne Aufnahme. Die folgenden Schritte betreffen die 26 Ebenen für die Fahrt.

1. Wähle unter **Ebenen** einen Namen, um die Beschreibung zu lesen und
   Einstellungen in der **Vorschau mit Beispieldaten** auszuprobieren.
   Die Namensauswahl lässt das Live-Fenster unverändert.
2. Setze das Häkchen, um eine Ebene anzuzeigen. **Alle auswählen** aktiviert
   alle 26 Ebenen für die Fahrt. **Alle abwählen** blendet die Fenster aus
   und entfernt das Häkchen bei **Regie**. Mit **Auswahl wiederherstellen**
   bekommst du deine bisherige Auswahl auch nach einem Neustart von Studio
   zurück.
3. Drücke oben **● AUFNEHMEN** für Live-Daten. Um ohne gespeicherte Runden
   zu fahren, aktiviere zuvor **Nur Overlay (keine CSV-Aufnahme)**
   unter **Aufnahmeeinstellungen…**.

Probiere im Training zunächst **Deltalichter** und **Grip** aus. Im Rennen
kannst du **Radar**, **Flaggen** und **Reichweite in Runden** ergänzen. Studio
merkt sich aktivierte Ebenen, Position, Größe und Deckkraft.

### 10.1. Die 26 Ebenen

**Zeitnahme**

| Ebene | Anzeige |
| --- | --- |
| **Deltalichter** | Vergleicht deine Zeit an dieser Streckenstelle mit deiner besten Runde der Aufnahme. Von der Mitte aus leuchten grüne Lichter nach links, wenn du Vorsprung hast (`−0.024 s`, 24 Millisekunden), und rote nach rechts, wenn du zurückliegst (`+0.054 s`, 54 Millisekunden). |
| **Deltaanzeige** | Derselbe Wert auf einem halben Rundinstrument mit Zeiger. Der Zeiger steht senkrecht, wenn es keinen Unterschied gibt. Bei Zeitgewinn neigt er sich nach links ins Grüne, bei Zeitverlust nach rechts ins Rote. |
| **Tempodelta-Lichter** | Vergleicht deine Geschwindigkeit an derselben Stelle. Hier bedeutet ein Gewinn höheres Tempo, grün nach rechts. Bei niedrigerem Tempo leuchten rote Lichter nach links. Die Skala reicht bis ±20 km/h. |
| **Tempodelta-Anzeige** | Derselbe Tempovergleich auf einem halben Rundinstrument mit Zeiger. |
| **Sitzungsinfo** | Sitzungsart, Position, Runde des Fahrers, aktuelle, letzte und beste Rundenzeit, Delta, Abstände und Klassement. Bei fester Rundenzahl bedeutet `9/20`, dass der Fahrer in der neunten von zwanzig Runden ist. In der Kompaktansicht ist die einzige Warnung deine [aktive Strafe](#122-die-sitzung-verfolgen) in Orange zwischen den beiden Abständen. Das erweiterte Klassement zeigt aktive Strafen jedes Fahrers und markiert Ausfälle mit einem grauen Kreuz. |
| **Abstand nach vorn**, **Abstand nach hinten** | Position des Gegners, Entfernung und Zeitabstand in Sekunden. Maßgeblich ist zunächst das Klassement. Fehlt ein Nachbar darin, kann die räumliche Nähe entscheiden. |
| **Rundentempo** | Deine letzten zehn ganzen Runden als Linie. Eine Runde liegt umso höher, je schneller sie war, und ein weißer Punkt markiert die beste. Im Rennen haben das Fahrzeug einen Platz vor dir und das einen Platz hinter dir eigene Linien in den Farben der Karte. **Trend** zeigt, um wie viel sich deine Zeit mit jeder Runde ändert: grün und negativ, solange du schneller wirst. |

Die vier Delta-Ebenen brauchen eine vollständige Runde zwischen zwei
Zieldurchfahrten in der Aufnahme. Ein stehender Start zählt für diese Referenz
nicht. Ein Strich bedeutet, dass noch kein Vergleich möglich ist. `+0.000`
steht für Gleichstand auf die Millisekunde. Die für die Dateianalyse
angeheftete Runde wählst du unabhängig davon. Außerhalb der Skala leuchten
alle Lichter dieser Seite, der Zeiger bleibt am Ende stehen und die Zahl läuft
weiter. Du kannst am Kurvenausgang schneller sein und auf der Runde noch
zurückliegen, wenn du beim Anbremsen mehr Zeit verloren hast.

**Rundentempo** zeichnet nur ganze Runden. Ein **P** am unteren Rand markiert
einen Boxenbesuch, nach dem eine neue Linie beginnt. Der Trend nutzt die
letzten fünf Runden seit deinem letzten Stopp, ohne jene, die mehr als 3 %
langsamer sind als die beste davon, und braucht mindestens vier. In Training
und Qualifying zeigt die Ebene nur deine eigenen Runden.

Suche deine hellblaue Zeile im Klassement. Im Rennen vergleichst du
laufende Runde, letzte Rundenzeit, Abstand zum Führenden, Abstand zum
Vordermann und Boxenstopps. Im Training und im Qualifying zählen die
Bestzeiten. Die [Farben für Positionen und Runden](#122-die-sitzung-verfolgen)
entsprechen denen im Beobachter. Die Sekunden in den Abstandsebenen und
im Klassement des Rennens geben an, wie lange es her ist, dass das vordere
Auto dort war, wo das hintere jetzt ist. Ein gleichbleibender Abstand
zeigt so auf einer Geraden und in einer langsamen Kurve denselben Wert.
Bleibt das vordere Auto stehen, sinken die Sekunden, je näher das andere
kommt. Nach einem stehenden Start, beim Verbinden und nach einem Sprung
in einer Wiederholung erscheinen sie, sobald das hintere Auto dort ist, wo
das vordere in diesem Moment war. Bis dahin zeigen die Abstandsebenen nur
die Entfernung.

**Fahrzeug**

| Ebene | Anzeige |
| --- | --- |
| **Gang** | Vorwärtsgänge weiß, Leerlauf (`N`) hellblau und Rückwärtsgang (`R`) gelb. |
| **Schaltlichter** | Fünfzehn Lichter in einer Reihe wie am Lenkrad eines Formelwagens, darunter die Drehzahl. Sie gehen ab 60 % der eingestellten Drehzahlgrenze nacheinander an: fünf grüne, fünf rote und fünf blaue, die blauen ab 84 %. Ab 95 % blinken am Ende zwei orangefarbene: Zeit zum Hochschalten. An der Drehzahlgrenze werden alle fünfzehn blau. LFS nennt die Drehzahlgrenze eines Autos nicht, schaltet aber dessen eigene Schaltlampe ein. Leuchtet sie, während in der Reihe kein einziges Licht an ist, ist die Drehzahlgrenze für dieses Auto zu hoch, und die Reihe zeigt **Senke die Drehzahlgrenze in Studio**, bis du sie änderst. |
| **Drehzahlmesser** | Rundinstrument mit Zeiger, beziffert in Tausend U/min, darunter der genaue Wert. Gelb und Rot beginnen bei 84 % und 95 % der eingestellten Drehzahlgrenze, dort, wo die blauen und die orangefarbenen **Schaltlichter** angehen. |
| **Geschwindigkeit** | Geschwindigkeit in km/h. Für ein stehendes Fahrzeug kann `0` ein gültiger Messwert sein. |
| **Tachometer** | Rundinstrument mit Zeiger in km/h, darunter der genaue Wert. Jenseits des Skalenendes bleibt der Zeiger dort stehen und die Zahl steigt weiter. |
| **Pedale und Lenkung** | Kupplung, Bremse und Gas stehen in der Reihenfolge der Pedale und füllen sich, je weiter du sie durchtrittst. Das Lenkrad dreht sich viermal so weit wie die Vorderräder, damit du kleine Korrekturen siehst. Die Zahl ist der tatsächliche Winkel der Räder, mit einem Pfeil zu der Seite, zu der sie einschlagen. Die Lenkung erfordert erweitertes OutSim (`OutSim Opts 1ff`). Ohne es erscheint ein Strich und das Lenkrad verblasst. |
| **Kraftstoff %** | Tankstand neben einer Zapfsäule, darunter ein Streifen mit Viertelmarkierungen. Gelb unter 15 % und rot unter 5 %. |
| **Reichweite in Runden** | Neben der Zapfsäule die Reichweite beim jüngsten Verbrauch. Bei verfügbarer Zielprognose steht darunter neben einer Zielflagge die Reserve im Ziel. Ihre Farbe ist die Warnung. In der Boxengasse verschwindet die Reserve. |
| **Grip** | Die vier Reifen von oben, jeder an seinem Platz am Auto. Ein Reifen leert sich, wenn er Grip verliert, und leuchtet ganz mit einem Symbol auf, wenn er blockiert, durchdreht oder rutscht. Abschnitt 10.5 erklärt Farben und Symbole. |
| **Grip-Trend** | Wie sich dieser Grip von Runde zu Runde entwickelt, als Linien. Jede deiner letzten zehn ganzen Runden trägt das mittlere Niveau jedes Reifens über die Runde: Eine Runde steht umso höher, je mehr Grip die Reifen übrig hatten. Die dicke gelbe Linie mit einem Punkt je Runde ist der Mittelwert der vier Reifen. Die dünnen Linien sind die Reifen, jeder in der Farbe seines Rads in **Analyse**, und neben dem Bild steht der letzte Wert jedes Reifens in Prozent. **Trend** ist das, was sich der Mittelwert mit jeder Runde ändert: rot und negativ, solange weniger Grip übrig bleibt. |
| **G-Messer** | Der Punkt geht dorthin, wohin die Reifen das Fahrzeug drücken: nach oben beim Beschleunigen, nach unten beim Bremsen und zu der Seite, zu der du lenkst. Die Ringe liegen ein halbes g auseinander, bei einer Skala über 3 g ein ganzes. Unter 0,5 g ist der Punkt grün, ab 0,5 g gelb und ab 1 g orange. Am Rand zeigt die Zahl weiterhin den Gesamtwert. |

**Rennen**

| Ebene | Anzeige |
| --- | --- |
| **Flaggen** | Zwei Kontrollleuchten, die an ihrem Platz bleiben, solange das Häkchen gesetzt ist. Links leuchtet Blau bei blauer Flagge für den beobachteten Fahrer. Rechts leuchtet Gelb, wenn LFS ein langsames oder stehendes Fahrzeug meldet. Beide können gleichzeitig leuchten. |
| **Boxenlimiter** | Bleibt sichtbar, solange das Häkchen gesetzt ist. Eine orangefarbene Kontrollleuchte leuchtet bei aktivem Limiter und blinkt, bis du auf das Limit abgebremst hast. Auf der Strecke siehst du bei ausgeschaltetem Limiter nur **BOXENLIMITER AUS** und das eingestellte Tempolimit der Boxengasse. In der Boxengasse oder bei aktivem Limiter zeigt das Fenster auch dein Tempo und die Differenz zum Limit an und warnt bei zu hohem Tempo. |
| **Radar** | 360°-Ansicht naher Fahrzeuge auf einem Rundinstrument. Dein grüner Pfeil bleibt in der Mitte und zeigt nach oben. Die anderen Fahrzeuge sind Pfeile in den Farben der [Karte](#108-live-karte-und-farben), gedreht wie das jeweilige Fahrzeug. Das Licht einer Seite leuchtet, sobald dort ein Fahrzeug in den roten Ring kommt. |
| **Verkehr** | Dein grüner Pfeil bleibt in der Mitte eines Streckenstücks. Darüber erscheinen bis zu drei Fahrzeuge vor dir, darunter bis zu drei hinter dir, in den Farben der Karte. Die nächsten stehen direkt über und unter dir. Links stehen Meter entlang der Strecke, im Rennen rechts die Position. |
| **Rennkreis** | Die ganze Runde als Kreis auf einem runden Instrument, mit der Ziellinie oben. Jedes Fahrzeug ist ein Pfeil in den Farben der Karte, an dem Anteil der Runde, den es zurückgelegt hat, und alle fahren im Uhrzeigersinn. Dein Pfeil ist der größte. Ein Fahrzeug in der Boxengasse ist kleiner und steht innerhalb der Strecke. Die Marken quer über die Strecke sind die Sektorenden, die am Rand teilen die Runde in zwölf Teile. |
| **Streckenkarte** | Verfolge auf einer erkannten Strecke das gesamte Feld anhand der InSim-Positionen. Jeder Pfeil zeigt in die Richtung der Fahrzeugfront. Bei einer richtungslosen Markierung fehlt die Ausrichtung. |
| **Theoretische Linie** | Die Strecke dreht sich unter deinem Fahrzeug, mit der theoretischen Linie darauf. Verläuft die Linie nicht unter dem Fahrzeug, leuchtet ein Licht auf der Seite, auf der sie liegt. Die Zahlen zeigen, welchen Teil dieser und der letzten Runde du auf ihr gefahren bist. Siehe [Die Linie unter deinem Fahrzeug](#die-linie-unter-deinem-fahrzeug). |

**Grip-Trend** zeichnet dieselben ganzen Runden wie **Rundentempo**, und ein
**P** am unteren Rand markiert einen Boxenbesuch, nach dem eine neue Linie
beginnt. Das Niveau sinkt, wenn die Reifen bei gleicher Fahrweise weniger
hergeben, und auch, wenn du ihnen mehr abverlangst: Lies es deshalb neben
**Rundentempo**. Langsamere Runden mit weniger Grip-Reserve deuten auf die
Reifen. Schnellere Runden mit weniger Grip-Reserve bedeuten, dass du härter
fährst. Der Trend nutzt die letzten fünf Runden seit deinem letzten Stopp und
braucht mindestens vier.

Wenn die Differenz angezeigt wird, ist die Zahl bei mindestens
1 km/h unter dem Limit grün und bei mehr als 1 km/h darüber rot.
Dazwischen ist sie gelb. Halte das tatsächliche Limit auch bei gelber
Zahl ein. Bei Signalverlust erlöschen die Leuchten der Ebene **Flaggen**
und alle Fenster werden abgedunkelt, auch in VR.

### 10.2. Fenster platzieren

- Klassement, Abstände, Rundentempo und Grip-Trend erscheinen links, die
  Instrumente des Fahrzeugs unten, mit dem Rennkreis in der Mitte darüber,
  Warnungen, Verkehr und Radar rechts. Die Karte öffnet sich
  auf breiten Bildschirmen rechts, auf schmaleren links. Bei der ersten
  Aktivierung versucht sie die Gegenseite, falls eine andere Ebene ihren Platz
  belegt. Studio behält bereits gespeicherte Positionen und Größen.
- Ziehe ein Fenster zum Verschieben oder seine untere rechte Ecke zum
  Ändern der Größe. Die Inhalte passen sich an.
- Du kannst jede Ebene schon vor der Aufnahme platzieren, auch **Flaggen**.
  Entsperre das Overlay und ziehe das Fenster an seinen Platz. Bis Daten
  eintreffen, ist es abgedunkelt und zeigt **KEINE DATEN**.
- Aktiviere unten in **Overlay** die Option **Overlays sperren (Klicks erreichen das Spiel)**,
  damit Klicks LFS erreichen. Entferne das Häkchen, um die Fenster zu
  verschieben oder ihre Größe zu ändern. Die Tastatur steuert weiter LFS.

Bleiben Daten für etwa 1,5 s aus, dunkeln die Fenster ab und zeigen
**KEINE DATEN**. Prüfe, ob die Aufnahme läuft und LFS Telemetrie sendet.

Die Fenster verwenden Buchstaben, die für diese Anwendung im Stil der
LFS-Anzeigen während der Fahrt gezeichnet wurden. Deine drei Rundenzeiten in
**Sitzungsinfo**, die Sekunden der Abstandsebenen, die Reichweite in Runden
und die Werte von Tachometer und Drehzahlmesser erscheinen in den Ziffern
einer Stoppuhr. Zeichen, die in diesen Schriften fehlen, etwa chinesische,
erscheinen in einer Systemschrift.

### 10.3. Eine Ebene anpassen

Wähle die Ebene über ihren Namen. Unter **Hintergrunddeckkraft** verschiebst
du den Regler oder gibst einen Wert zwischen 0 % und 100 % ein. Ziffern
bleiben deckend und erhalten vor einem schwach sichtbaren Hintergrund
eine dunkle Kontur. **Originalgröße** stellt auch bei ausgeblendeter Ebene
die ursprüngliche Größe wieder her.

| Ebene | Einstellung | Vorgabe und Einstellbereich |
| --- | --- | --- |
| **Deltalichter**, **Deltaanzeige** | **Skalenendwert (±)** | 2000 ms je Seite. Einstellbar von 200 bis 10 000 ms. Gilt für beide Ebenen. |
| **Schaltlichter**, **Drehzahlmesser** | **Drehzahlgrenze** | 8000 U/min. Einstellbar von 2000 bis 20 000 U/min. Gilt für beide Ebenen. Bestimmt, wo die Lichter angehen und blinken, wo die Skala des Rundinstruments endet und wo Gelb und Rot beginnen. |
| **Tachometer** | **Skalenendwert** | 300 km/h. Einstellbar von 100 bis 500 km/h. Der letzte Wert auf dem Rundinstrument. |
| **G-Messer** | **Skalenendwert** | 2 g am Rand. Einstellbar von 0,5 bis 4 g. |
| **Boxenlimiter** | **Tempolimit** | 80 km/h. Einstellbar von 20 bis 200 km/h. Stelle das Limit der Sitzung ein. Die Einstellung ändert nur die Anzeige. |
| **Radar** | **Skalierung** | 30 m. Einstellbar von 5 bis 200 m. |
| **Radar** | **Rot**, **Gelb**, **Weiß** | Ringe bei 2, 5 und 12 m. Einstellbereiche von 0,5 bis 50 m, 1 bis 80 m und 2 bis 200 m. Halte die Abstände aufsteigend. |
| **Sitzungsinfo** | **Kompaktansicht** | Blendet das Klassement aus und behält Fahrerdaten und Namen des Führenden. Ein Doppelklick auf das entsperrte Fenster wechselt ebenfalls das Layout. |
| **Streckenkarte** | **Theoretische Linie** | Aus. Aktiviere sie, um die theoretische Linie der Strecke auf der Karte zu zeichnen. |

Die Rundinstrumente, das Radar und die Leuchte des Boxenlimiters in der
Ansicht **Fahrer** des Beobachters richten sich nach denselben
Einstellungen.

### 10.4. LFS im Vollbild

Wähle unter der Ebenenliste **Anzeige und VR**. Unter **Anzeigekompatibilität**
hält **Randloser Fenstermodus** das Overlay über anderen Fenstern. Die
Option ist standardmäßig aktiv.

Im exklusiven Vollbild verhindert Windows, dass diese Fenster über dem Spiel
erscheinen. Starte LFS im Fenster oder setze bei geschlossenem LFS
`Full screen window 1` in der `cfg.txt`. Diese Einschränkung des Desktops
betrifft das VR-Headset nicht. **LFS konfigurieren…** erledigt das für dich,
wenn **Anzeigemodus** auf **Fenster** steht.

### 10.5. Grip an jedem Rad ablesen

Die vier Reifen sind von oben zu sehen, jeder an seinem Platz am Auto. Oben
stehen die Vorderräder (`FL` und `FR`), unten die Hinterräder (`RL` und
`RR`). Links und rechts entsprechen den Fahrzeugseiten. Ein Reifen ist so
voll wie der Anteil seiner Aufstandsfläche, der noch auf der Straße haftet.
Grundlage ist der von LFS als rutschend gemeldete Anteil. Der Füllstand ist
zur besseren Lesbarkeit geglättet. Auch ein leerer Reifen kann noch
beträchtliche Kraft übertragen.

Die Farbe folgt dem Füllstand. Bei 31–100 % ist sie grün, bei 16–30 % gelb,
bei 1–15 % orange und bei 0 % rot. Ein grauer, leerer Reifen ist entlastet
oder hat keinen Messwert. Wenn ein Reifen blockiert, durchdreht oder
rutscht, leuchtet er ganz in der Farbe seines Symbols.

| Symbol und Farbe | Bedeutung |
| --- | --- |
| Vorhängeschloss auf Dunkelrot | Blockieren. Das Rad dreht sich für die Fahrzeuggeschwindigkeit zu langsam. |
| Kreispfeil auf Weiß | Durchdrehen. Das Rad dreht sich zu schnell. |
| Doppelpfeil auf Hellblau | Seitliches Rutschen. Das Rad bewegt sich quer zu seiner Ausrichtung. |

Treffen mehrere Ereignisse zusammen, teilen sich die Symbole den Reifen. Sie
leuchten mindestens eine halbe Sekunde, damit kurze Ereignisse besser
erkennbar sind, und der Rand behält die Farbe des Füllstands. Gelb allein
kann in einer gut gefahrenen Kurve normal sein. Siehst du den Hinweis
**keine Radtelemetrie**, prüfe die OutSim-Einstellungen in Abschnitt 2.

### 10.6. Kraftstoffreserve im Ziel schätzen

Für die Reichweite teilt Studio den aktuellen Tankinhalt durch den mittleren
Verbrauch der letzten bis zu drei vollständigen Runden. Erforderlich ist
mindestens eine volle Runde zwischen zwei Zieldurchfahrten mit gültigen
Messwerten. Runden mit Nachtanken, sprunghaften Tankstandsänderungen oder
fehlenden Werten entfallen. Bei alleiniger Reichweitenanzeige warnt Gelb
unter zwei Runden, Rot unter einer Runde.

In Rennen mit fester Rundenzahl schätzt die Zahl neben der Zielflagge den
Überschuss oder Fehlbetrag bei diesem Verbrauch. Grundlage ist der
Tankstand bei der letzten Zieldurchfahrt. Die Reserve kann also trotz
sinkender Reichweite gleich bleiben. `+0.9` bedeutet fast eine Runde
Reserve. Null bis knapp eine halbe Runde erscheint gelb, ein Fehlbetrag
wie `−0.4` rot. Die Reserve verschwindet, sobald du eine Runde
zurückliegst, im Ziel bist oder zuverlässige Daten fehlen.

### 10.7. Direkte Gegner und Verkehr unterscheiden

Prüfe mit **Radar** den Platz neben dir. Das Instrument hat auf jeder Seite
ein rotes Licht. Es leuchtet, sobald auf dieser Seite ein Fahrzeug in den
roten Ring kommt, gemessen bis zu seiner Karosserie. Ist ein Fahrzeug im Ring
genau vor oder hinter dir, leuchten beide. Der gelbe und der weiße Ring dienen
nur als Entfernungshilfe.

Die Zahl auf dem Glas ist die Entfernung bis zum Rand. Nähert sich ein anderes
Fahrzeug, zoomt das Radar in zwei Stufen heran. Mit den Standardeinstellungen
sinkt die Reichweite von 30 auf 15 und dann 10 m. Liegt ein Gegner der
Abstandsebenen jenseits des Randes, zeigt ein kleiner Pfeil über oder unter
dem Glas, wie weit er vor oder hinter dir ist.

Suche mit **Verkehr** nach freier Strecke. Die Ebene ordnet Fahrzeuge nach der
Entfernung entlang des Kurses, auch über die Ziellinie hinweg. Das
Streckenstück ist nicht maßstäblich: Das nächste Fahrzeug steht immer eine
Zeile weiter. Überrundete zählen mit, Fahrzeuge in der Boxengasse bleiben
außen vor. Ein Überrundeter kann 12 m entfernt sein und der Gegner um die
Position mehrere Sekunden. Beide Angaben können stimmen. Diese Ebene braucht
eine erkannte Strecke und InSim-Positionsdaten. **Daten unvollständig** warnt
vor fehlenden oder geschätzten Positionen. Bei der Einfahrt in die Boxengasse
ersetzt **AN DER BOX** die Liste.

Nutze **Rennkreis**, um einen Boxenstopp einzuschätzen. Er zeigt die ganze
Runde auf einen Blick: Die Ziellinie ist oben und die Fahrzeuge fahren im
Uhrzeigersinn, das Fahrzeug vor dir auf der Strecke ist also der nächste Pfeil
in dieser Richtung. Die Ebene berechnet nichts. Kostet dich ein Stopp eine
Viertelrunde, dann schau einen Viertelkreis hinter deinen Pfeil: Zwischen den
Fahrzeugen dort kämst du wieder heraus. Ein Fahrzeug in der Boxengasse wird
innerhalb der Strecke gezeichnet, auf Höhe der Stelle, an der es ist. Der
Kreis zeigt die Entfernung entlang der Runde, nicht die Zeit: In langsamen
Abschnitten rücken die Fahrzeuge deshalb zusammen. Diese Ebene braucht eine
erkannte Strecke, die sich schließt, und InSim-Positionsdaten. Fehlt etwas,
steht im Glas, was.

### 10.8. Live-Karte und Farben

Wähle in **Overlay** unter **Rennen** die **Streckenkarte**, um die Legende
zu sehen und die Ebene mit Beispieldaten auszuprobieren. Setze das Häkchen
für die Anzeige über LFS. Standardmäßig ist sie ausgeschaltet. Sie
funktioniert im Training, im Qualifying und im Rennen unabhängig vom Beobachter.
Die Linien aufgezeichneter Runden findest du auf der [Analysekarte](#131-streckenkarte).

LFS sendet diese Positionen etwa zehnmal pro Sekunde. Das Overlay führt jeden
Pfeil von seiner letzten Position aus weiter, mit Tempo und Drehung des
Fahrzeugs, damit er sich flüssig bewegt. Der Beobachter bewegt die Pfeile
zwischen den Positionen, die er schon erhalten hat.

Die Ebene zeigt die ganze Strecke, bis du sie näher holst:

1. Klicke auf die Lupe unten links in der Ebene über LFS.
2. Drehe das Mausrad oder verwende − und +. Die nähere Karte folgt dem
   beobachteten Fahrzeug, Norden bleibt oben, und ihr Titel zeigt, wie viele
   Meter sie umfasst.
3. Die Rahmen-Schaltfläche oder ein Doppelklick zeigt wieder die ganze
   Strecke.
4. Klicke erneut auf die Lupe, wenn du fertig bist. Bis dahin bleiben die
   Schaltflächen sichtbar; danach ändern weder das Mausrad noch ein
   versehentlicher Klick etwas.

Studio merkt sich den Zoom. Solange die Overlays gesperrt sind, reagiert die
Ebene nicht auf die Maus.

Um die theoretische Linie auf der Fahrbahn zu sehen, wähle **Streckenkarte**
in der Liste der Ebenen und aktiviere **Theoretische Linie**. Es ist dieselbe
Linie wie auf der Karte der Analyse: der sanfteste Weg um die Strecke, bei dem
das ganze Auto auf der Fahrbahn bleibt. Sie berücksichtigt weder dein Fahrzeug
noch den Fahrer. Die vergrößerte Karte zeigt, wo sie auf der Fahrbahn
verläuft.

Alle Karten verwenden kurze Querstriche über die Fahrbahn ohne Text
daneben. Die Ziellinie ist weiß. Ein weißer Pfeil daneben zeigt die
Fahrtrichtung. Alle Zwischenzeiten sind hellgrau markiert. Auf den beiden
Live-Karten erfordern die Markierungen die Standardzeitnahme und gültige
Knoten, die zur mitgelieferten Streckenvariante passen. Die Markierung
liegt am Streckenknoten und kann einige Meter von der genauen Messlinie
abweichen. Die Sektorzeiten kommen direkt von LFS.

Im Overlay bleibt die Strecke fest stehen, während sich die Pfeile drehen. Bei
fehlender Ausrichtung erscheint ein Quadrat. Jedes Fahrzeug ist in allen
Ebenen und im Beobachter derselbe Pfeil, nur seine Farbe ändert sich. Das
beobachtete Fahrzeug ist immer leuchtend grün. Ein **P** markiert Fahrzeuge in
der Boxengasse. Eine schnellere Zeit ändert die Kartenfarben nicht. Aktiviere
die separate Ebene **Flaggen** für blaue und gelbe Flaggen.

Bei den übrigen Fahrzeugen im Rennen beziehen sich vorn und hinten auf
die Plätze im Klassement. Für alle Fahrer einschließlich KI-Fahrern gelten
dieselben Farben. Wenn du im Spiel Farben änderst, bleibt diese Palette
unverändert.

| Anderes Fahrzeug | Vor dir | Hinter dir |
| --- | --- | --- |
| Weniger als eine Runde Abstand | Dunkelgrün | Rot |
| Mindestens eine volle Runde Abstand | Hellgelb | Rosa |

Der Rundenabstand wird entlang der Strecke gemessen und nicht an den
Rundenzählern abgelesen. Fahren zwei Fahrzeuge in derselben Runde eine
Sekunde nacheinander über die Linie, beträgt ihr Abstand auch dann weniger
als eine Runde, wenn ihre Rundenzähler kurzzeitig voneinander abweichen. Im
Training und im Qualifying sowie bei unbekannter Rennreihenfolge haben die
übrigen Fahrzeuge eine neutrale Farbe.

Kräftige Farben stehen für direkte Gegner, blasse für Fahrzeuge mit einer
vollen Runde Abstand. Die Farben unterscheiden sich auch in der Helligkeit
und bleiben so bei Rot-Grün-Schwäche unterscheidbar.

Im Rennen sind die ersten drei Plätze stattdessen gold, silber und bronze,
unabhängig vom Rundenabstand. Dein eigenes Auto ist die Ausnahme: Es bleibt
auch auf dem Podium grün.

Der Hintergrund des Overlays bleibt einfarbig, auch wenn du in der Analyse
oder im Beobachter das Luftbild aktivierst. Die Ebene erfordert eine
erkannte Strecke und InSim-Positionen. Fehlt der Streckenumriss, kann der
[Beobachter](#122-die-sitzung-verfolgen) die relativen Fahrzeugpositionen
weiter auf leerem Hintergrund anzeigen.

#### Die Linie unter deinem Fahrzeug

Mit **Theoretische Linie** folgst du der Linie, ohne dich auf der Karte zu
suchen. Dein Fahrzeug steht still, während die Strecke auf es zukommt und sich
dreht, mit der Linie der Analysekarte darauf. Die Ebene braucht eine erkannte
Strecke und InSim-Positionsdaten.

- Verläuft die Linie nicht unter deinem Fahrzeug, leuchtet ein Licht auf der
  Seite, auf der sie liegt. Fahr auf das Licht zu, um zu ihr zurückzukommen.
- Die große Zahl zeigt, welchen Teil dieser Runde du auf der Linie gefahren
  bist. Die kleinere darunter gilt für die letzte Runde. LFS gibt nicht an,
  wie breit ein Fahrzeug ist, deshalb rechnet die Ebene für alle mit 1,8 m.
- Das karierte Band ist die Ziellinie. Die hellgrauen Linien markieren das
  Ende jedes Sektors, wie auf den Karten.
- Die Boxengasse erscheint neben der Strecke in einem dunkleren Grau, auf den
  83 Streckenvarianten mit bekanntem Weg durch die Boxen. Solange du dort
  fährst, bleibt das Licht aus und die Meter zählen nicht mit.
- Klicke auf die Lupe, um mehr oder weniger Strecke vor dir zu sehen. Das
  Mausrad und die Tasten − und + arbeiten dann wie auf der Karte, und Studio
  merkt sich die Entfernung.

### 10.9. Regie

Tritt auf demselben PC wie Studio als Zuschauer einer laufenden LFS-Sitzung
bei oder öffne in LFS eine Mehrspieler-Wiederholung (`.mpr`).
[Aktiviere lokales InSim](#22-insim-in-lfs) (`127.0.0.1`), stoppe eine
laufende Aufnahme und aktiviere unter **Overlay** die Option **Regie**.
Studio verbindet sich direkt mit LFS, ohne Spieldateien zu lesen oder einen
Browser zu öffnen. Ziehe das Fenster an der Überschrift. Es bleibt auch bei
gesperrten Fahrebenen anklickbar.

Fehlt die Kamerasteuerung, prüfe, ob du zuschaust oder eine
Mehrspieler-Wiederholung abspielst. Verlasse die freie Ansicht (Shift+U),
schließe Dialoge im Spiel, setze die Sitzung fort und warte, bis InSim
die Fahrer bestätigt.

Auf der [Beobachterseite](#121-die-seite-öffnen) arbeiten die Fahrerkarten
und **Auf Karte folgen** unabhängig von **Regie**. Wähle denselben oder
verschiedene Fahrer. Um die Steuerung der LFS-Kamera zu teilen, verwende den
[LAN-Steuerlink](#kamerasteuerung-freigeben) oder erteile in Studio
[einem Gast die Kameraberechtigung](#freigabe-über-das-internet).

#### Ansichten und Fahrten

- Die Zuschauerkamera startet standardmäßig mit **TV**. Wechsle zwischen
  **TV**, **Cockpit**, **Verfolger** und **Luftbild**, ohne den Fahrer zu
  wechseln. Beim Fahrerwechsel behält Studio die gewählte Ansicht bei.
- Unter den Ansichten von LFS bietet **Fahrten** drei eigene von Studio, die
  mit dem Auto mitfahren. **Front** blickt von vorn auf das Auto zurück, mit
  den Verfolgern im Bild. **Seite** fährt neben ihm her. **Bodennah** folgt
  ihm dicht über dem Asphalt. Sie nutzen die freie Ansicht von LFS, die
  Studio mit jeder Position des Autos neu setzt, zehnmal pro Sekunde: Über
  das Bild wird nichts gezeichnet. Eine Ansicht von LFS beendet die Fahrt.
  ESC im Spiel nicht: LFS ignoriert die Taste, solange seine Kamera bewegt
  wird. **Auto** behält die Fahrt bei, wenn es zu einem anderen Fahrer
  wechselt. LFS übernimmt das Sichtfeld der letzten Fahrt für seine eigene
  freie Ansicht (SHIFT+U).
- Die vierte der Reihe, **Strecke**, fährt nicht mit: Es sind Kameras, die
  neben der Fahrbahn stehen, etwa sechs Meter hoch. Jede schwenkt mit dem
  Auto und zoomt heran, wenn es sich entfernt, dann übernimmt die nächste
  entlang der Runde. Studio berechnet ihre Standorte aus dem
  Streckenverlauf, etwa eine alle 275 m und an der Außenseite der Kurven;
  auf einer offenen Konfiguration gibt es deshalb keine. Was neben der
  Strecke steht, kann Studio nicht wissen: Hin und wieder steht ein Zaun,
  eine Mauer oder ein Baum vor einer Kamera. Solange eine von ihnen auf
  Sendung ist, verzichtet **Diese Kamera auslassen** von da an auf dieser
  Strecke auf sie, und ihre Nachbarn decken ihren Abschnitt ab; **Alle
  wieder nutzen** holt die ausgelassenen zurück. Studio merkt sich das für
  jede Strecke.

#### LFS-Anzeige

- **LFS-Anzeige** ändert das Bild für alle. **Reifen (F9)** zeigt die
  Reifentafel dauerhaft, **Schäden (F10)** die Schadensanzeige. **Wechsel** zeigt 12 Sekunden lang die Reifen und
  6 Sekunden lang die Schäden. **Aus** schließt diese Anzeigen. Beim
  Wechsel bleiben **Auto** und der aktuelle Fahrer erhalten. Die Pedalanzeige
  wählst du vor dem Start von LFS gesondert aus.

#### Den Fahrer wählen

- Wähle einen Fahrer oder klicke auf **Führender**. Mit ↑ **Vordermann**
  oder ↓ **Hintermann** wechselst du bei gleicher Ansicht zum nächsten
  verfügbaren Platz im Klassement. Die Schaltflächen folgen der Reihenfolge
  im Klassement, auch wenn ein anderes Fahrzeug auf der Strecke näher ist.
- **Im Bild** markiert den von LFS bestätigten Fahrer. **Warte auf LFS**
  bedeutet, dass die Bestätigung eines manuellen Wechsels noch aussteht. Bleibt die Bestätigung
  durch LFS aus, weist dich das Fenster darauf hin.

#### Meldungen

- Das Fenster listet alle aktiven Meldungen nach Fahrerposition auf.
  Scrolle bei Bedarf zu weiteren Meldungen. Klicke auf **Ansehen**, um
  zum beteiligten Fahrer zu wechseln. Hellblau markiert einen Zweikampf
  und führt zum Verfolger. Korallenrot kennzeichnet Kontakt mit einem
  Fahrzeug, einer Mauer oder einem Objekt. Meldet LFS die
  Annäherungsgeschwindigkeit, erscheint auch die Stärke des Aufpralls.
  Orange steht für Boxenbesuche, Gelb für Streckenwarnungen. Boxenmeldungen
  bleiben bis zu sechs Sekunden, leichte Kontakte bis zu drei, andere
  Vorfälle und Streckenwarnungen bis zu fünf Sekunden sichtbar. Endet die
  Situation früher, verschwinden sie entsprechend.
- Im Training und im Qualifying erscheint ein Hinweis, wenn ein Fahrer bei der
  letzten Zwischenzeit unter seiner persönlichen Bestzeit liegt. Im
  Qualifying wird diese Zwischenzeit auch mit dem Tempo der vorläufigen
  Pole-Runde verglichen.

#### Auto

- **Auto** startet beim Öffnen dieses Fensters oder beim Freigeben des
  Zuschauervideos aus Studio. Die Zeitnahme allein ändert die Ansicht nicht.
  Die Automatik behält deine Ansicht bei und passt die Dauer jeder
  Einstellung dem Geschehen an. Sie bevorzugt Start und Zieleinlauf, enge
  Gruppen und Fahrer, die aufholen. Nach einem Überholmanöver kann die
  Kamera noch kurz beim selben Fahrer bleiben. Im Training folgt sie Fahrern
  auf Kurs zur persönlichen Bestzeit. Im Qualifying bevorzugt sie Runden mit
  Aussicht auf die Pole, vor allem im letzten Sektor. Schwere Kollisionen
  haben Vorrang. Klicke bei leichten Kontakten auf **Ansehen**. In ruhigen
  Phasen kann die Kamera zwischen Fahrern auf der Strecke wechseln. Ein
  manueller Wechsel von Fahrer oder Ansicht schaltet **Auto** aus. Wird das
  Rennen neu gestartet, bleibt **Auto** an.
- Auto sagt unter den Hinweisen, warum es das Auto im Bild zeigt: ein
  Zweikampf, eine Runde mit Verbesserung, ein Kontakt, der Führende. Solange
  ein Zweikampf andauert, zeigt Auto ihn abwechselnd je sechs Sekunden aus
  deiner gewählten Ansicht und aus einer anderen: zuerst die Fahrt
  **Bodennah** des hinteren Autos, mit seinem Gegner vorn im Bild, dann sein
  Cockpit. Den Start eines Rennens zeigt Auto mit der Fahrt **Front** des
  Führenden, das Feld hinter ihm. Sind Zweikampf oder Start vorbei, kehrt
  Auto zu deiner Ansicht zurück. Ist deine gewählte Ansicht eine der
  Fahrten, behält Auto sie bei.

#### Wiederholungen und Skins

Bei einer Mehrspieler-Wiederholung zeigt der Beobachter *Wiederholung*
oder *Pausiert*. Beim Pausieren bleiben die Fahrzeuge auf der Karte stehen
und **Auto** stoppt. Zurückspulen löscht Zeitreferenzen und die Auswahl.
Wähle die Fahrer neu aus, während Studio ab dieser Stelle die Zeitnahme
wieder aufbaut.

Pausiere zum Anfordern fehlender Skins die Wiederholung in LFS und klicke
im Desktopfenster auf **Skins…**. Nach der Bestätigung kehrt LFS zum
Einstiegsbildschirm zurück und lädt dieselbe Wiederholung am Pausenpunkt
neu. Zeitnahme und Auswahl können dabei zurückgesetzt werden. Prüfe deine
LFS-Einstellungen vor der Bestätigung. Hochauflösende Skins können
LFS-Guthaben kosten. LFS kann die Anfrage auch dann bestätigen, wenn die
Skins nicht verfügbar sind.

[Zurück zum Inhalt](#inhalt)

## 11. VR-Spiegelung

Schließe unter Windows dein Headset an, starte SteamVR und aktiviere
**Overlay → Anzeige und VR → In SteamVR spiegeln**. Das Windows-Installationsprogramm
enthält OpenVR. Installiere beim Start aus dem Quellcode das Extra `vr`.
Sichtbare Anzeigen erscheinen im Headset. Entfernst du bei einer Ebene das
Häkchen, verschwindet sie an beiden Orten.

### 11.1. Anzeigen am Sitz ausrichten

Studio verwendet zunächst den Ursprung der Sitzposition in SteamVR.
Klicke während der Spiegelung auf **Hier fixieren (3 s)**, um alle
Anzeigen gemeinsam auszurichten. Du hast drei Sekunden, um deine
Fahrposition einzunehmen und geradeaus zu schauen, ohne den Kopf zu neigen.
Ein erneuter Klick während des Countdowns bricht den Vorgang ab.

Nach Ablauf liest Studio einmalig Position und horizontale Blickrichtung
des Headsets im Koordinatensystem für stehende Nutzung von SteamVR aus.
Diese Referenz bleibt fest, bis du die Spiegelung ausschaltest oder einen
neuen Anker setzt. Beim Drehen des Kopfs bleiben die Anzeigen am Platz.
Sie sind unabhängig vom virtuellen Armaturenbrett in LFS. Wiederhole die
Ausrichtung nach dem Zentrieren der Ansicht oder einem Cockpitwechsel.

### 11.2. Eine Ebene platzieren

Wähle in **Anzeige und VR** eine Ebene aus der Liste oder nutze
**In VR platzieren…** direkt an der Ebene. Ziehe die Markierung im
Diagramm oder nutze die Bedienelemente zur Feineinstellung.

- **Distanz** legt die direkte Entfernung von deinen Augen an der
  Referenzposition zur Mitte der Anzeige fest, von 40 bis 400 cm.
  Wenn du dich vor- oder zurücklehnst, ändert sich der tatsächliche Abstand.
- **Horizontal** reicht von −75° bis +75°. Positive Werte verschieben
  die Anzeige nach rechts.
- **Vertikal** reicht von −60° bis +60°. Positive Werte verschieben sie nach oben.
- **Breite** legt die Anzeigenbreite von 5 bis 120 cm fest.

Studio speichert jede Ebene automatisch, auch bei geschlossenem SteamVR.
**Ebene zurücksetzen** stellt nur VR-Position und Breite dieser Ebene
wieder her. Die Desktopanordnung bleibt getrennt. VR-Hintergründe haben
unabhängig von der Monitoreinstellung 90 % Deckkraft.

### 11.3. Verbindung prüfen

- Der Text unter dem Kontrollkästchen zeigt den Verbindungsstatus, das
  verbundene Headset und ob SteamVR gerade LFS anzeigt.
- Fällt die Headset-Ortung beim Ausrichten aus, behält Studio die vorherige
  Referenz. Versuche es erneut, sobald die Ortung wieder funktioniert.
- Ist SteamVR nicht verfügbar, verschwindet das Häkchen und eine Meldung
  erklärt den Grund. Wenn du SteamVR schließt, setze das Häkchen nach dem
  Neustart erneut.

Zeigt das Headset **KEINE DATEN**, prüfe, ob eine Aufnahme läuft und Daten
von LFS empfängt.

[Zurück zum Inhalt](#inhalt)

## 12. Der Tab „Beobachter“

Im **Beobachter** verfolgst du Training, Qualifying oder Rennen im Browser.
Jeder Browser hat eigene Fahrerkarten und eine eigene Streckenkarte.
Alle Zuschauer des Videos sehen dieselbe LFS-Kamera.

| Ziel | Einstieg | Voraussetzungen |
| --- | --- | --- |
| Live-Sitzung oder Mehrspieler-Wiederholung verfolgen | [Zuschauer](#zuschauer) | InSim genügt. Die öffentliche Zeitnahme auf diesem PC funktioniert ohne Aufnahme, Video oder Code. |
| Telemetrie des lokalen Fahrers sehen | [Renningenieur](#renningenieur) | Starte die Aufnahme auf dem PC des Fahrers. Er muss in einer Live-Sitzung selbst fahren. Der reine Overlay-Modus genügt. |
| Sitzung auf dem Handy im selben Netz verfolgen | [Die Seite teilen](#die-seite-teilen) · [Live-Video teilen](#live-video-teilen) | Öffne die lokale Netzwerkadresse auf dem Handy. Gib für das Video den in Studio angezeigten Code im Player auf dem Handy ein. Er gilt fünf Minuten. |
| Einen Gast aus einem anderen Netz einladen | [Freigabe über das Internet](#freigabe-über-das-internet) | Der Gast fordert im Browser Zugriff an. Der Gastgeber hat zwei Minuten Zeit, den Code des Gastes in Studio einzugeben. Jeder Browser braucht eine eigene Freigabe. |
| Das Bild für alle Zuschauer wählen | [Kamerasteuerung freigeben](#kamerasteuerung-freigeben) | Dieser PC ist berechtigt, wenn du im Modus **Zuschauer** auf **Im Browser öffnen** klickst. Andere Geräte brauchen deine Freigabe. Die Wahl des Fahrzeugs auf der Karte ändert nur deine Karte. |
| Einen Stopp vorbereiten | [Nächster Stopp (F12)](#nächster-stopp-f12) | Der Fahrer erteilt dafür eine eigene Freigabe. Prüfe den Auftrag vor dem Senden. Der Fahrer entscheidet, wann er an die Box kommt. |
| Ein Rennen mit Einblendungen übertragen | [Monitor, Regie und Einblendungen](#1210-monitor-regie-und-einblendungen) | Den Modus **Zuschauer** und das Video des Spiels. |
| Die Runden deines Fahrers durchgehen | [Runden der Sitzung](#126-runden-der-sitzung) | Den Modus **Renningenieur**. Über das Internet die Erlaubnis des Fahrers. |

Der normale LAN-Link bietet nur Lesezugriff. Auch Internetgäste erhalten
zunächst nur Lesezugriff. Video ist in beiden Modi optional.

### 12.1. Die Seite öffnen

In Studio siehst du unter **Beobachtungsmodus**, was zum Aktivieren des
Modus **Renningenieur** fehlt. Unter **Browserzugriff** →
**Lokale Berechtigungen** kannst du im Modus **Zuschauer** die
Kamerasteuerung und im Modus **Renningenieur** die Boxenanweisungen
freigeben. Für Gäste über das Internet vergibst du die Berechtigungen für
jedes Gerät einzeln. Die Berechtigung für den ersten Gast kannst du schon
vor dem Erstellen des Links festlegen. Studio merkt sich
**Beobachterseite aktivieren** über einen Neustart hinweg.

#### LFS unter Windows als Zuschauer starten

1. Beende die Aufnahme und schließe LFS. Wähle unter **LFS konfigurieren… →
   Aufnahmeeinstellungen…** als InSim-Host diesen PC (`127.0.0.1`).
2. Wähle am Spiel-PC in Studio **Beobachter** → **Zuschauer**. Prüfe unten im
   Tab unter **LFS-Startoptionen** beide Einstellungen und klicke auf
   **LFS als Zuschauer starten**. Wähle beim ersten Mal die lokale `LFS.exe`
   aus. Studio merkt sich den Pfad. Über **LFS.exe wählen** kannst du ihn
   später ändern. Im Browser lässt sich LFS nicht starten.
3. Studio startet LFS mit dem InSim-Port aus **Aufnahmeeinstellungen…**
   (z. B. `/insim=29999`). Der Chatbefehl entfällt. Tritt in LFS einer
   Sitzung als Zuschauer bei oder öffne eine Mehrspieler-Wiederholung.
   Du wählst die Sitzung selbst. Aufnahme und Video steuerst du getrennt.

Für die Zeitnahme genügt InSim. Du kannst auch ohne Einrichtung von
OutSim oder OutGauge zuschauen.

Anfangs sind beide Optionen aktiviert. Studio merkt sich die Auswahl einzeln.

- **Pedale in LFS anzeigen** aktiviert die spielinternen Anzeigen über
  `Screen Flags`. In Mehrspieler-Wiederholungen siehst du sie im Cockpit
  und in der Verfolgeransicht. TV und Luftbild blenden sie aus.
- **Spiegel in Verfolgeransicht ausblenden** verbirgt nur den virtuellen
  Spiegel dieser Ansicht (`Mirror Follow`). Die Cockpitspiegel bleiben unverändert.

Deaktiviere beide Optionen, damit der Start ohne Lese- oder Schreibzugriff auf
`cfg.txt` erfolgt. Für eine gewählte Option ändert das Startprogramm nur
einen eindeutig vorhandenen, gültigen Eintrag, wenn es nötig ist. Fehlende
Dateien legt es nie an. Beim Beenden von LFS stellt es nur die von ihm
geänderten Einstellungen wieder her, auch wenn du Studio zuerst schließt.
Deine übrigen Änderungen bleiben erhalten.

Wurde die Wiederherstellung unterbrochen, schließe LFS und öffne Studio
erneut. Steht noch eine Wiederherstellung aus einer älteren Version aus,
setzt Studio `OutGauge Mode` nur dann zurück, wenn der Wert weiterhin 2 ist.
Studio startet LFS dabei nicht. Klicke anschließend erneut auf die
Startschaltfläche.

#### Zuschauer

1. Nutze den [Start als Zuschauer](#lfs-unter-windows-als-zuschauer-starten) oder öffne
   LFS selbst und [aktiviere InSim](#22-insim-in-lfs). Tritt auf diesem
   Rechner einer Sitzung bei oder öffne eine Mehrspieler-Wiederholung.
2. Aktiviere in Studio im Tab **Beobachter** die Option **Beobachterseite
   aktivieren** oder klicke auf **Zuschauer**. Die Seite startet auch dann
   nur mit öffentlichen Daten, wenn du selbst fährst. Eine Zuschauereinladung
   teilt nur die öffentlichen Zeitnahmedaten.
3. Sobald **Verfügbar** erscheint, klicke auf **Im Browser öffnen**. Dort
   siehst du Klassement, Karte, Zwischenzeiten und **Aktionen**. Bei
   gestoppter Aufnahme steht dir auf der Seite sofort die **Regie** bereit,
   sodass du auch die Kamera wählen kannst. Mit einem Rechtsklick auf einen
   Fahrer kannst du
   [ihn auf einer Fahrerkarte verfolgen](#125-fahrerverfolgung).

Wenn eine laufende InSim-Aufnahme öffentliche Daten liefert, nutzt Studio
sie. Andernfalls verbindet es sich direkt über InSim, ohne CSV-Dateien
aufzuzeichnen. Das Fahrzeug im Bild der LFS-Kamera wird wie jedes andere
behandelt. Ein Kamerawechsel lässt die Fahrerkarten und das Kartenziel
unverändert. Beim Einstieg während des Rennens fehlt eventuell die
Startaufstellung. Pace und Verlauf ergänzen sich mit jeder empfangenen
Runde und jedem Ereignis.

#### Renningenieur

1. Richte zum Teilen deiner Telemetrie [OutSim und OutGauge](#21-outsim-und-outgauge)
   ein. Fahre auf diesem PC in einer laufenden Sitzung und drücke
   **● AUFNEHMEN**. Auch **Nur Overlay (keine CSV-Aufnahme)** funktioniert.
2. Wähle unter **Beobachter** die Option **Renningenieur**, sobald Studio
   bestätigt, dass die Aufnahme Daten vom menschlichen Fahrer an diesem PC
   empfängt. Die Option ist für Zuschauer, KI-Fahrzeuge und Wiederholungen
   sowie bei einer auf einen anderen Teilnehmer gerichteten LFS-Kamera gesperrt.
3. Öffne im Browser **Fahrer**, um neben der Fahrertelemetrie das
   [optionale Video](#übertragung-auf-dem-lfs-pc) zu sehen. Es ist anfangs
   ausgeschaltet. Du kannst es [mit einem weiteren Gerät teilen](#live-video-teilen).

Wähle **Zuschauer**, um die Telemetriefreigabe bei laufender Aufnahme
zu beenden. Ohne Interneteinladung wechselt Studio bei Verlust der
bestätigten Daten, Fahrer- oder Sitzungswechsel, Deaktivierung der Seite
oder Neustart zurück zu **Zuschauer**. Wähle erneut **Renningenieur**,
um die Freigabe fortzusetzen. Soll die Verbindung zwischen Rennen
bestehen bleiben, nutze die [Freigabe über das Internet](#freigabe-über-das-internet).

### 12.2. Die Sitzung verfolgen

**Verfügbar** bedeutet, dass sich die Seite öffnen lässt. **Warte auf InSim**
zeigt als Zuschauer den Verbindungsversuch von Studio an. Bei **InSim
verbunden** wartet Studio auf Fahrer auf der Strecke. Während einer Aufnahme
bedeutet **Warte auf die Sitzung…**, dass die Sitzungsdaten noch fehlen.
Bei Signalverlust meldet der Browser **Daten pausiert**. Er zeigt das letzte
Klassement und blendet Live-Hinweise bis zum nächsten Update aus. Verliert
Studio die Fahrerbestätigung, verschwinden für den entfernten Ingenieur die
privaten Werte. Beim Fahrerwechsel bleibt die öffentliche Zeitnahme verfügbar.

Diese Wörter stehen im Tab von Studio. Die Seite hat ihre eigenen, in der
Kopfzeile: **live**, **Wiederholung**, **Pausiert**, **Zeitversetzt**,
solange du im Video von **Monitor** zurückschaust,
**Fahrerwechsel · Öffentliche Zeiten** während eines Fahrerwechsels und
**Warte auf die Sitzung…**, bis die ersten Daten eintreffen. Nach vier
Sekunden ohne Antwort von Studio meldet sie
**Kein Signal von der Anwendung**.

Der Browser fragt alle 100 ms (10 Hz) nach Aktualisierungen. Reihenfolge,
Positionswechsel, Rennabstände (auf die Zehntelsekunde), Geschwindigkeit,
Gang, Fahrereingaben, der Vergleich mit der besten Runde, Rundenzeit,
Reifentemperaturen, Flaggen und Hinweise bleiben live. Die Karten und die
Instrumente der Ansicht **Fahrer** bewegen sich zwischen den
Aktualisierungen flüssig, meist mit 60 Bildern pro Sekunde, auch wenn diese
unregelmäßig eintreffen. Was du siehst, ist um einen Sekundenbruchteil
verzögert. Dafür entstehen keine zusätzlichen Anfragen an Studio.

Trends, Kraftstoff und die Differenz unter **Leistung** erscheinen, sobald sie
vorliegen. Danach bleiben sie bis zur nächsten Zwischenzeit oder
Zieldurchfahrt des Autos stehen. Ohne Zwischenzeiten aktualisieren sie sich
einmal pro Runde. Gegner- oder Statuswechsel, Boxenbesuch und Nachtanken
aktualisieren betroffene Werte sofort.

Im Tab zeigt **Position** den Platz des beobachteten Fahrers und im
Rennen den Rückstand zur Spitze. **Runde** unterscheidet seine Runde
von der des Führenden und zeigt Boxenaufenthalt oder Zielankunft.
**Letzte Runde** vergleicht mit der persönlichen Bestzeit, **Beste Runde**
mit der schnellsten Runde der Sitzung.

Die **Sitzung** ist für alle dieselbe Seite. **Renningenieur** ergänzt
zwei Ansichten, **Fahrer** und **Runden**. Beim Wechsel bleiben deine
Auswahl und das auf der Karte verfolgte Auto erhalten.

| Ansicht | Funktionen |
| --- | --- |
| **Sitzung** | Verfolge auf einer einzigen Seite das Klassement, die markierten Fahrer, das Video, die Karte und **Aktionen**. Sie ist in beiden Modi gleich. |
| **Fahrer** | Nur im Modus **Renningenieur**. Verfolge [deine Telemetrie](#123-bereich-des-beobachteten-fahrers) im Detail, dazu die Autos um dich herum und die verfolgten Fahrer. Am Desktop stehen daneben Karte und **Aktionen**. |
| **Runden** | Nur im Modus **Renningenieur**. Sieh dir [die Runden der Sitzung](#126-runden-der-sitzung) an, sobald jede endet, und vergleiche zwei davon auf der Karte, in den Diagrammen und Kurve für Kurve. |
| **Karte** | Nur auf dem Handy und auf anderen schmalen Bildschirmen, die immer nur eines zeigen. Sie enthält die Strecke und [Aktionen](#aktionen-lesen). |

Das Symbol mit den vier Ecken in der Kopfzeile schaltet den ganzen
Beobachter ins Vollbild und zurück. Es erscheint bei Browsern mit
Vollbildunterstützung für die Seite. Die Taste im Player vergrößert
nur das Video.

In der **Sitzung** stehen die [Fahrerkarten](#125-fahrerverfolgung) der
markierten Fahrer unter dem Klassement. Am Desktop gibt **Vergrößern** in
der Kopfzeile der Karte der Strecke den größten Teil der Seite. **Zurück**
stellt die vorherige Ansicht wieder her. Ist das **Klassement** schmal,
blende über die Spaltentaste alle Zeiten ein. Beim seitlichen Scrollen
bleiben die Namen stehen. Erneutes Drücken öffnet die Kompaktansicht.

Auf dem Handy ist jede Ansicht auf eine Aufgabe ausgelegt. Öffne **Karte**
für Strecke und **Aktionen** und kehre für das Klassement zur **Sitzung** zurück.

| Im Browser | Anzeige |
| --- | --- |
| Kopfzeile | Strecke, Sitzungsart, Runde des Führenden, Fortschritt bei bekanntem Gesamtumfang, schnellste Runde und Fahrer. Die gelbe Kontrollleuchte leuchtet, wenn LFS ein langsames oder stehendes Fahrzeug meldet. Daneben stehen die Namen der beteiligten Fahrer. Nach dem Sieg erscheint die Zielflagge. Sie trägt auch das Bild der Menüleiste von Studio ([Personalisierung](#143-personalisierung)). |
| **Klassement** | Im Rennen stehen die Autos nach Position mit Rückstand zur Spitze, Abstand zum Vordermann, Rundenzeiten und Boxenstopps. In Training und Qualifying zählt die Bestzeit. |
| **Beobachteter Fahrer** | Position, Runde, Abstände und die [Instrumente](#123-bereich-des-beobachteten-fahrers) des Autos. Die beiden halben Rundinstrumente vergleichen den Fahrer an derselben Stelle mit seiner besten Runde dieser Aufnahme. |
| **Strecke** | Pfeile ohne Zahlen zeigen die Ausrichtung der Autos. Ein **P** kennzeichnet Fahrzeuge in der Boxengasse. Eine Legende neben der Karte benennt jede verwendete Farbe. |

#### Die Karte lesen

- In beiden Modi entspricht der Pfeil eines ausgewählten Fahrers seiner
  Kartenfarbe. A ist leuchtend blau, B fuchsia, C cyan und D fliederfarben.
  Als **Renningenieur** färbt eine Karte dein eigenes Auto nie um.
  Entfernst du eine Zuordnung, erhält das Auto seine normale Farbe zurück.
  Die Overlay-Karte bleibt von den Zuordnungen unberührt.
- Für die übrigen Fahrzeuge sind die ersten drei Plätze eines Rennens in
  beiden Modi gold, silber und bronze. Im Modus **Renningenieur** bleibt dein
  eigenes Auto auch auf dem Podium grün.
  Der Modus **Zuschauer** zeigt den Rest in Weiß. In Training und Qualifying
  zählen für die ersten drei Plätze nur Fahrer mit gezeiteter Runde. Im Modus
  **Renningenieur** gelten für die übrigen Fahrer die
  [Farben des Overlays](#108-live-karte-und-farben).
- Im Rennen nutzen beide Modi denselben Rückstand wie das Klassement.
  Ab einer vollen Runde Rückstand auf die Spitze erscheint ein hohler
  Pfeil, bei fehlender Ausrichtung ein hohles Quadrat. Farbe, Boxen-**P**
  und ein etwaiger weißer Ring bleiben erhalten.
- Eine graue Linie zeigt auf 83 Streckenvarianten die Boxengasse,
  bei 16 davon zwei getrennte Wege. Ihre Endpunkte kennzeichnen keine
  Geschwindigkeitsbegrenzung. Von der Ein- bis zur Ausfahrt steht ein
  **P** neben dem Auto, auch bei einer Durchfahrtsstrafe. Beim Sprung
  in die Garage verschwindet es bis zur Rückkehr. Ein kleines Quadrat
  steht für fehlende Richtungsdaten.

#### Das Klassement lesen

- Eine violette Position kennzeichnet die schnellste Rennrunde, die Pole
  oder die Trainingsbestzeit, auch bei ausgeblendeter Bestzeit. Bei
  Zeitgleichheit im Qualifying hat nur der Erste im Klassement die Pole. Die
  letzte Runde ist bei Sitzungsrekord violett, bei persönlicher Bestzeit
  grün und bei langsamerer Runde rot. Klassement, Fahrerkarten und
  Desktop-Overlay **Sitzungsinfo** verwenden dieselben Farben.
- Ein dünner Strich neben der Position vergleicht die Zeit bis zur letzten
  Zwischenzeit mit der besten abgeschlossenen Runde desselben Fahrers.
  Grün bedeutet Vorsprung und Rot Rückstand. Bei Gleichstand oder fehlendem
  Vergleich entfällt der Strich.
- Im Rennklassement des Beobachters vergleicht die Farbe des Rückstands zur
  Spitze oder des Abstands zum Vordermann die letzten beiden offiziellen
  Messpunkte. Grün heißt, dass er geschrumpft ist, und Rot, dass er
  gewachsen ist. Voraussetzung ist derselbe Gegner an beiden Messpunkten.
- Im Klassement zeigt ein grüner Pfeil einen Positionsgewinn und ein roter
  einen Verlust für rund 12 s. Im Rennen zeigt eine Zahl mit Vorzeichen
  neben der Position die Nettoänderung seit dem Start. P5 mit `+3` bedeutet
  zum Beispiel, dass der Fahrer auf Platz acht gestartet ist. Dazu muss
  die Startaufstellung vor dem Losfahren vollständig erfasst worden sein.
- **Klassement**, die Fahrerkarten A–D und die Kopfzeile unter **Fahrer**
  zeigen dieselben Hinweise. Sichtbar sind nur aktive Strafen und ein graues
  Kreuz bei Ausfall. Im Klassement kennzeichnen A–D und die Kartenverfolgung
  deine Auswahl. **Box** zeigt die Anzahl der Stopps.
- `DT` steht für eine Durchfahrt, `SG` für Stop-and-Go, `+30 s` oder `+45 s`
  für eine Zeitstrafe. Die Markierung verschwindet, sobald LFS die Strafe
  aufhebt. Studio übernimmt die Reihenfolge von LFS ohne eigene Verrechnung.
- [Aktionen](#aktionen-lesen) enthält Flaggen, Boxeneinfahrten und
  -ausfahrten, Reparaturen, Zwischenfälle und Fahrerwechsel. Das Fahrzeugbild
  unter **Fahrer** zeigt deine [Kontrollleuchten](#123-bereich-des-beobachteten-fahrers).
- Die [Sektorzeiten](#124-sektoren-live-vergleichen) aktualisieren sich bei
  jeder InSim-Zwischenzeit und an der Ziellinie. Violett kennzeichnet den
  besten Sektor der Sitzung. Grün bedeutet persönliche Bestzeit oder einen
  schnelleren Sektor als auf der besten Runde des Fahrers. Rot steht für
  einen langsameren Sektor. Die Farben gelten bis Rundenende vorläufig.
  Vorige Sektoren bleiben bis zur Aktualisierung abgedunkelt. Zwei
  Zwischenzeitlinien ergeben drei Sektoren. Ohne Zwischenzeiten und auf
  schmalen Bildschirmen entfallen die Spalten. Markiere einen Fahrer, um
  seine Sektoren auf einer Fahrerkarte zu sehen.

#### Spannende Szenen im Feld finden

- Achte im Rennen im **Klassement** auf kleine Abstände. Die Farbe unter
  **Intervall** zeigt, ob der Verfolger aufholt oder Zeit verliert. Im Modus
  **Zuschauer** führt auch das [Regiefenster](#109-regie) die Duelle auf.
  Als Duell zählt, wenn zwei direkt aufeinanderfolgende Fahrer mindestens
  zwei Sekunden lang höchstens eine Sekunde auseinanderliegen.
- Im Training und Qualifying vergleicht **Auf Bestzeitkurs** die Zeit bis
  zur letzten Zwischenzeit mit der besten abgeschlossenen Runde desselben
  Fahrers. Im Qualifying haben Fahrer Vorrang, die an diesem Messpunkt
  vor der vorläufigen Polezeit liegen. Der Streifen über dem Klassement
  zeigt bis zu drei Fahrer. Klicke auf die Überschrift zum Einklappen.

#### Aktionen lesen

Blättere durch die **Aktionen** unter der Karte oder dem Video im Tab
[Monitor](#monitor). Jede Zeile enthält ein bestätigtes öffentliches
Ereignis, das der Beobachter empfangen hat. Der neueste Eintrag steht oben.
Studio hält bis zu 40 Einträge im Arbeitsspeicher. Der Browser lädt
Änderungen am Protokoll, wenn die Karte sichtbar ist oder die
Videoübertragung die Ereignisse benötigt. Mit **Nur Höhepunkte** blendest du
Zwischenzeiten und normale Rundenzeiten aus. Persönliche Bestzeiten,
Sitzungsrekorde und Hinweise bleiben sichtbar.

Der Beobachter und die Overlays für Sitzung, Verkehr und Kamera zeigen
die von LFS übermittelten Namensfarben und Symbole. Jede Aktion behält
den damaligen Namen, selbst wenn der Fahrer ihn ändert oder die Verbindung
trennt. Namensfarben beeinflussen die Kartenmarkierungen nicht.

- Achte auf persönliche Bestzeiten, die schnellste Renn- oder Trainingsrunde
  und die vorläufige Pole im Qualifying. Alle drei Sitzungsarten zeigen
  Zwischenzeiten und gezeitete Runden. Im Rennen erscheinen auch
  Führungswechsel, Ausfälle und Zielankünfte. Die vorläufige Zielposition
  erscheint nur bei eindeutiger Reihenfolge.
- Verfolge Boxenein- und -ausfahrten, Stoppnummer und laufende oder
  abgeschlossene Reparaturen. Bekannte betroffene Bereiche stehen im Eintrag.
- Bei einem bestätigten Fahrerwechsel siehst du beide Fahrer und, falls
  bekannt, die Runde. Eine reine Namensänderung zählt nie als Fahrerwechsel.
- Zu den Zwischenfällen zählen das Verlassen der Strecke, Mauerkontakte
  und Kollisionen mit anderen Fahrzeugen oder Objekten. Bei Kollisionen
  kann das Protokoll die Stärke des Aufpralls und die Annäherungsgeschwindigkeit
  in km/h anzeigen. Unter 5 km/h gilt ein Aufprall als leicht, von 5 bis
  unter 20 km/h als mittel und ab 20 km/h als stark. Aus dieser Einstufung
  lässt sich kein Schaden ableiten. Wer die Strecke verlässt, hat damit
  nicht zwangsläufig abgekürzt.
- Beginn und Ende blauer und gelber Flaggen erscheinen getrennt. Strafen
  erscheinen bei Meldung. Verschwindet eine Strafe, nennt das Protokoll
  die betroffene Strafe, ohne einen Grund anzunehmen.

#### Einem Auto auf der Karte folgen

Klicke oder tippe zum Lokalisieren eines Fahrers auf seine Zeile im
Klassement, seinen Kartenpfeil, seine Fahrerkarte oder seinen Namen unter
**Auf Bestzeitkurs**. Die Zeile wird hervorgehoben und der Pfeil weiß
umrandet. Hast du die Karte vergrößert und liegt das Auto außerhalb des
Ausschnitts, zeigt eine Markierung am Kartenrand die Richtung. Klicke erneut
auf denselben Fahrer oder drücke <kbd>Esc</kbd>, um die Hervorhebung zu
entfernen. Fahrerkarten, Kartenverfolgung und LFS-Kamera bleiben
unverändert.

Ein Rechtsklick auf eine Zeile im Klassement, einen Kartenpfeil oder eine
Fahrerkarte öffnet das Fahrermenü. Auf einem Touchscreen halte den Finger
darauf gedrückt.

- Wähle *Als A markieren* oder den entsprechenden Eintrag für B, C oder D,
  um eine [Fahrerkarte](#125-fahrerverfolgung) zuzuweisen. Bei bestehender
  Zuordnung kannst du etwa *A entfernen* wählen. Die übrigen Buchstaben
  sind dann gesperrt.
- **Auf Karte folgen** mit Fadenkreuz zentriert die Karte auf dieses Auto.
  Folgst du ihm bereits, bietet das Menü **Gesamte Karte** an.
- **In LFS zeigen** bringt diesen Fahrer ins Bild und behält die Ansicht
  bei. Der Eintrag erscheint nur in einem Browser
  [mit Regieberechtigung](#kamerasteuerung-freigeben).

Die Karte zeigt anfangs den gesamten Kurs. Darunter liegt mit 35 %
Deckkraft das kalibrierte Luftbild, das Studio für jede LFS-Umgebung
mitbringt. Beim Verfolgen eines Fahrzeugs steigt die Deckkraft auf 68 %,
damit du an Abzweigen den umliegenden Asphalt erkennst. Der Beobachter
liefert nur das mit Studio gelieferte Bild der aktuellen Umgebung. Eigene
Streckenbilder bleiben auf deinem PC.

Eine offene Konfiguration wie BL1X hat keinen eigenen Streckenverlauf. Die
Karte zeigt dann die Straßen ihrer Umgebung und das Luftbild unter den
Fahrzeugen mit 68 % Deckkraft, ohne Streckenränder, Sektoren oder
Kurvennummern. Ein Fahrzeug, das diese Straßen verlässt, bleibt auf der
Karte. Layout Square (LA) hat keine Straßen: Dort zeigt die Karte anfangs
die Fahrzeuge und die Stellen, an denen sie gefahren sind. Die Karte von
**Runden** zeigt dasselbe Bild unter den Runden.

Auf einer Strecke ohne eigenen Streckenverlauf lernt die Karte, wo die
Fahrzeuge fahren. Wo sie gefahren sind, erscheint ein helles Band, das
sich in den ersten Runden schließt. So ist der Kurs einer offenen
Konfiguration oder eines Hütchenkurses auch ohne Streckenkarte zu sehen.
Es gehört zur Ebene **Streckenränder**. Die Seite behält es für die
angezeigte Sitzung und sonst nirgends: Eine später geöffnete Seite beginnt
bei null, und eine neue Sitzung beginnt von vorn.

Mit **Ebenen** in der Kopfzeile der Karte wählst du, was die Karte von der
Strecke zeichnet. Es sind die
[Ebenen der Analysekarte](#1312-ebenen-und-kalibrierung): **Luftbild**,
**Streckenränder**, **Kurvennummern**, **Ziellinie und Sektoren** und
**Theoretische Linie**. Alle außer der letzten sind anfangs aktiviert. Eine
Ebene, die der Strecke fehlt, erscheint grau. Der Browser merkt sich deine
Auswahl, die für alle Karten der Seite gilt. Wird das Bild nicht geladen,
deaktiviere **Luftbild** und aktiviere es erneut, um es noch einmal zu
versuchen.

Wähle im Kartenkopf unter **Auf Karte folgen** einen Fahrer nach Position
und Namen. Die Karte zentriert das Auto mit Norden oben. Zwischenzeitmarken
bleiben sichtbar. Das Fadenkreuz steht auch neben dem Fahrernamen im
Klassement. Diese Auswahl lässt die LFS-Kamera unverändert.

**Theoretische Linie** gibt es nur im Modus **Renningenieur**. Die Ebene
zeichnet die Linie der Analysekarte weiß gestrichelt.

Zoome mit + und − oder dem Mausrad. Ziehe die Karte zum Verschieben. Auf dem
Touchscreen kannst du mit zwei Fingern zoomen und die Karte verschieben. Mit
**Zoom zurücksetzen** oder einem Doppelklick neben den Pfeilen kehrst du zum
ursprünglichen Ausschnitt zurück. Die Karte folgt weiterhin demselben Fahrer.

Über **Gesamte Karte** in der Liste oder die gleichnamige Taste kehrst du
mit einem Klick zurück. Bei fehlender Fahrzeugposition erscheint ebenfalls
wieder der vollständige Kurs. Das Ändern oder Entfernen einer Fahrerkarte
lässt das Kartenziel unverändert. Jeder Browser steuert seine eigene Karte
unabhängig von Telemetrie und Overlay.

### 12.3. Bereich des beobachteten Fahrers

Öffne im Modus **Renningenieur** die Ansicht **Fahrer** für die
Telemetrie des beobachteten Fahrers, die Kontrollleuchten und
**Letzter Stopp**. Sobald der Fahrer in Studio Boxenanweisungen erlaubt,
erscheint neben dem Titel des Bereichs **Nächster Stopp**. Damit kannst du
[den Stopp planen](#nächster-stopp-f12).

Der Bereich **Beobachteter Fahrer** behält seine Messwerte und automatischen
Sektorreferenzen, wenn du andere Fahrer markierst. Ein Strich steht für
einen fehlenden Messwert. Bei einem Fahrerwechsel beginnt ein neuer Verlauf
für Pace und Reifen, auch wenn sich zwei Fahrer ein Auto teilen.

Der Bereich ist das Armaturenbrett des beobachteten Autos. Rundinstrumente,
Leuchten und Anzeigen sind die des [Overlays](#101-die-26-ebenen), mit den
Skalen und Grenzwerten, die der Fahrer dort eingestellt hat. Jedes Auto ist
der Pfeil, den es auf der Karte hat, in derselben Farbe. Ohne Signal bleiben
die Instrumente leer an ihrem Platz.

Im Rennen steht oben im Bereich auch der Abstand in Sekunden zum Vordermann
und zum Hintermann und um wie viel sich jeder in der letzten Runde geändert
hat. Grün ist eine gute Nachricht für den beobachteten Fahrer: Er holt nach
vorn auf oder setzt sich nach hinten ab. Daneben sind drei Kontrollleuchten
des Overlays immer sichtbar. Blau leuchtet bei blauer Flagge für den
beobachteten Fahrer. Gelb leuchtet, wenn LFS ein langsames oder stehendes
Fahrzeug meldet. Orange leuchtet, solange der Boxenlimiter eingeschaltet ist,
und blinkt, wenn das Auto das Tempolimit überschreitet.

- **Δ Zeit** und **Δ Tempo** sind die Deltaanzeigen des Overlays. Der Zeiger
  steht senkrecht, wenn der Fahrer an derselben Stelle der Strecke gleichauf
  mit seiner besten Runde dieser Aufnahme liegt. Grün bedeutet Gewinn, Rot
  Verlust. Die Zeit läuft live mit nur einer Nachkommastelle, damit du sie auf
  einen Blick erfasst.
- **Leistung** zeigt die laufende Rundenzeit. Das persönliche Delta vergleicht
  die bis zur letzten Zwischenzeit verstrichene Zeit mit derselben Stelle
  der besten Runde. Am Ziel vergleicht es die gerade abgeschlossene Runde
  mit der bisherigen Bestzeit. **Ø 3 Rd.** benötigt drei aufeinanderfolgende
  vollständige gezeitete Runden ohne Boxenbesuch. Darunter stehen die
  [Live-Sektorzeiten](#124-sektoren-live-vergleichen).
- **Fahrereingaben** zeigt den Tachometer und den Drehzahlmesser, dessen Gelb
  und Rot sich nach der Grenze richten, die der Fahrer eingestellt hat.
  Dazwischen stehen der Gang, das Lenkrad und die Pedale der Ebene
  **Pedale und Lenkung**. Jedes Pedal füllt sich live nach der Pedalstellung
  in Prozent aus OutGauge, die darüber steht. Das Lenkrad dreht sich viermal
  so weit wie die Vorderräder, damit du kleine Korrekturen siehst. Die Zahl
  ist der tatsächliche Winkel der Räder in Grad, mit einem Pfeil zu der Seite,
  zu der sie einschlagen, und erfordert erweitertes OutSim
  (`OutSim Opts 1ff`). Das Lenkrad in den Händen des Fahrers kann einen
  anderen Winkel haben. Die Werte stammen nur aus der Telemetrie des lokalen
  Fahrers und sind ohne Video verfügbar. Ein Strich (—) steht für einen
  fehlenden Messwert. Bei 0 % ist ein Pedal vollständig losgelassen.
- **Grip** zeigt die vier Reifen von oben. Die vorderen (FL, FR) stehen
  über den hinteren (RL, RR), links und rechts aus Fahrersicht. Es sind die
  der Overlay-Ebene **Grip**. Jeder leert sich, wenn er Grip verliert, und
  leuchtet ganz auf, wenn er blockiert, durchdreht oder rutscht.
  [Farben und Symbole](#105-grip-an-jedem-rad-ablesen) sind dieselben. Auf
  dieser Seite bleibt ein Symbol nach dem letzten Erkennen noch etwa eine
  Sekunde sichtbar.

  Neben den Reifen zeigt eine Anzeige, wie sich ihr Grip von Runde zu Runde
  entwickelt, wie die [Ebene des Overlays](#101-die-26-ebenen)
  **Grip-Trend**. Die dicke gelbe Linie ist der Mittelwert der vier Reifen
  über jede der letzten zehn ganzen Runden, die dünnen sind die Reifen. Die
  Zahlen daneben sind die der letzten Runde, und **Trend** ist das, was sich
  der Mittelwert mit jeder Runde ändert. Die Zahl der Runden steht neben dem
  Titel. Das Niveau sinkt, wenn die Reifen weniger hergeben, und auch, wenn
  der Fahrer ihnen mehr abverlangt: Lies es neben **Rundentempo**.

  Die Kontrollleuchten zwischen den Reifen entsprechen OutGauge `ShowLights`
  für das beobachtete Auto, auch in der Box. Ein gelboranges Motorsymbol
  meldet einen Schaden, ein rotes mit `!` einen schweren Schaden. Öldruck und
  Batterie leuchten rot, niedriger Kraftstoffstand gelborange. Mehrere
  Leuchten können gleichzeitig erscheinen. Halte den Mauszeiger über ein
  Symbol, um seinen Namen zu lesen. Auch Screenreader lesen die Beschriftung.

  LFS bestimmt, wann die Leuchten erlöschen. Bei fehlenden Daten verschwinden
  sie. Weder Boxenstopp noch Motorstillstand oder Signalverlust bestätigen
  eine Reparatur. Der Beobachter leitet keine Schäden anderer Autos ab.
- **Strategie** zeigt die beiden Kraftstoffanzeigen des Overlays. In der
  oberen steht der Restkraftstoff im Tank. In der unteren steht die Reichweite
  mit dem [Durchschnittsverbrauch](#106-kraftstoffreserve-im-ziel-schätzen)
  daneben. Bei fester Rundenzahl sehen Fahrer in der Führungsrunde neben der
  Zielflagge auch eine Zielprognose, in Runden und als Anteil des Tanks. Bei 2
  % Tankinhalt pro Runde bedeuten `−0.5` Runden beispielsweise ein Defizit von
  1 % des Tanks. In der Box, nach dem Zieleinlauf und bei Signalverlust
  verschwindet die Zielprognose und **Δ Tempo** zeigt einen Strich.
- **Verkehr** zeigt die Fahrzeuge um dich herum auf der Strecke, wie die
  gleichnamige
  [Ebene des Overlays](#107-direkte-gegner-und-verkehr-unterscheiden). Deine
  Zeile bleibt in der Mitte. Darüber stehen bis zu drei Fahrzeuge vor dir,
  darunter bis zu drei hinter dir, jeweils mit der Entfernung in Metern.
  Überrundete zählen mit, Fahrzeuge in der Boxengasse bleiben außen vor.
- **Rennkreis** zeigt alle Fahrzeuge rund um die Runde, wie die gleichnamige
  [Ebene des Overlays](#107-direkte-gegner-und-verkehr-unterscheiden). Die
  Ziellinie ist oben und die Fahrzeuge fahren im Uhrzeigersinn, jedes als der
  Pfeil, der es auf der Karte ist. Ein Fahrzeug in der Boxengasse ist kleiner
  und steht innerhalb der Strecke. Damit schätzt du ab, zwischen welchen
  Fahrzeugen der Fahrer nach einem Boxenstopp wieder herauskäme. Die Seite
  berechnet nichts.
- **Radar** zeigt 360° um den beobachteten Fahrer, Fahrzeugfront nach oben.
  Reichweite, Ringe, automatischer Zoom und Lichter entsprechen dem Overlay:
  Das rote Licht einer Seite leuchtet, sobald dort ein Fahrzeug in den roten
  Ring kommt. Die Reichweite steht neben dem Titel. Das Radar funktioniert bei
  ausgeschaltetem Video und Overlay. Auch bei Wechsel der Fahrerkarten oder
  des Kartenziels bleibt es auf das beobachtete Fahrzeug zentriert. Fehlt
  dessen Position, bleibt es leer.
- **Theoretische Linie** zeigt die Strecke und
  [die Linie unter dem Auto](#die-linie-unter-deinem-fahrzeug), mit der
  Ziellinie, dem Ende jedes Sektors und der Boxengasse. Die Zahlen zeigen,
  welchen Teil dieser und der letzten Runde der Fahrer auf ihr gefahren ist.
- **Rundentempo** zeichnet die letzten zehn ganzen Runden des beobachteten
  Fahrers und im Rennen die der Autos vor und hinter ihm im Klassement, wie
  die gleichnamige [Ebene des Overlays](#101-die-26-ebenen). Die Zahl der
  Runden steht neben dem Titel.
- **Reifen** zeichnet die Lufttemperatur in jedem Reifen, Sektor für Sektor,
  über die letzten zehn ganzen Runden. In der Überschrift steht
  **Luft je Sektor °C**. Jeder Reifen hat die Farbe seines Rads in
  **Analyse**, und neben seiner Linie steht der aktuelle Wert. Unter dem Bild
  siehst du, welche Achse und welche Seite des Fahrzeugs wärmer läuft und um
  wie viel. Ein `Ø` davor bedeutet, dass die Mittelwerte der letzten
  vollständigen Runden verglichen werden, höchstens drei. Bis zur ersten
  vollständigen Runde und nach einem Boxenbesuch werden die aktuellen Werte
  verglichen.

  Im Lauf einer Runde schwankt die Lufttemperatur um einige Grad, deshalb
  hat jeder Sektor seinen eigenen Punkt. LFS sendet nur die Lufttemperatur.
  Der Beobachter beurteilt daher nicht, ob ein Reifen in seinem besten
  Bereich liegt. Temperaturen erscheinen nur im Fahrerbereich und nie auf der
  Streckenkarte.
- **Fahrerverfolgung** zeigt für die Fahrer, die du als A, B, C oder D
  markiert hast, dieselben [Fahrerkarten](#125-fahrerverfolgung) wie die
  **Sitzung**. Um einen Fahrer zu markieren, ohne **Fahrer** zu
  verlassen, klicke mit der rechten Maustaste auf seinen Pfeil auf der
  Streckenkarte.

### 12.4. Sektoren live vergleichen

Unter **Leistung** zeigt **Sektoren (s)** die Zeit je Sektor. Klassement,
Fahrerkarten und der Bereich des beobachteten Fahrers werden an jeder
Zwischenzeit aktualisiert. Bei drei Sektoren erneuert die erste Zwischenzeit
S1. S2 und S3 zeigen noch abgedunkelt die Vorrunde. Ein Strich (—) steht für
fehlende Zeiten. Die Zieldurchfahrt bestätigt den letzten Sektor und hebt
ihn kurz hervor, während die übrigen abgedunkelt werden.

Im Modus **Renningenieur** erscheint jede Differenz, sobald die Zeiten
vergleichbar sind. Von deiner Sektorzeit wird die automatische Referenz
abgezogen. Ein grüner negativer Wert bedeutet Zeitgewinn, ein roter
positiver Wert Zeitverlust.

| Sitzung | Automatische Referenz | Wann ein Vergleich möglich ist |
| --- | --- | --- |
| Training | **Bisherige Bestzeit** | Jede Runde verwendet die zu ihrem Beginn erfasste beste Runde des Fahrers. Abgedunkelte Zeiten behalten die Referenz der Vorrunde. |
| Qualifying | **Bisherige Bestzeit** und beste Runde von P1, bei eigener Führung von P2 | Für die persönliche Bestzeit gilt dieselbe Regel. Jede Referenz erfordert eine erfasste Zeit für diesen Sektor. |
| Rennen | **Davor** und **Dahinter** im Klassement | Beide Autos müssen denselben Sektor derselben Rundennummer abgeschlossen haben. Jede Seite aktualisiert sich unabhängig. |

Angenommen, P5 und P6 haben die Runde beendet. Für P5 zeigt die Zeile
`Dahinter · P6` in S1 `−0.292`, in S2 `+0.230` und in S3 `−0.174`.
Der Verfolger holte in S2 0,230 s auf, über die ganze Runde war der
beobachtete Fahrer 0,236 s schneller. Ein sinnvoller Funkspruch wäre
„Er holt im zweiten Sektor zwei Zehntel auf. In den beiden anderen bist
du schneller.“

Ob der Vorsprung wächst, siehst du im Klassement der **Sitzung** unter
**Intervall**. Grün in deiner Zeile bedeutet, dass du auf das Auto vor dir
aufholst, Rot, dass es sich absetzt. Grün in der Zeile darunter bedeutet,
dass der Verfolger auf dich aufholt.

### 12.5. Fahrerverfolgung

Markiere bis zu vier Fahrer, um ihre Leistung im Blick zu behalten: Öffne
das [Menü](#einem-auto-auf-der-karte-folgen) eines Fahrers und wähle *Als A
markieren* oder den entsprechenden Eintrag für B, C oder D. Jeder Fahrer
kann nur einen Buchstaben haben. Um ihn freizugeben, wähle im selben Menü
etwa *A entfernen*.

Die Fahrerkarten sind in beiden Modi gleich. Sie stehen in der **Sitzung**
unter dem Klassement, in **Monitor** unter dem Bild und außerdem unter
**Fahrer**. Ein Klick auf eine Fahrerkarte zeigt dir den Fahrer im
Klassement und auf der Streckenkarte.

Jede Fahrerkarte zeigt Position, Name und Geschwindigkeit des Fahrers, seine
Runde, den Abstand zum Führenden, das Intervall zum Vordermann, die letzte
Runde, das Drei-Runden-Mittel, die beste Runde und alle Sektoren. Zeiten und
Farben entsprechen dem Klassement. Als Hinweise erscheinen nur aktive
Strafen und ein graues Kreuz bei Ausfall.

In Training und Qualifying ist der Abstand die Differenz zur besten Runde
der Sitzung. Anstelle des Intervalls vergleicht `Δ S1`, `Δ S2` oder `Δ S3`
die laufende Runde bis zu dieser Zwischenzeit mit der besten Runde des
Fahrers, sofern deren Zwischenzeiten vorliegen.

Die Geschwindigkeit steht in km/h, bei entsprechender LFS-Meldung auch in
der Box. Ein stehendes Auto zeigt `0`. Ein Strich steht für einen fehlenden
aktuellen InSim-Wert.

Beim Fahrerwechsel bleiben Fahrerkarten, weißer Ring und Kartenverfolgung
am Auto. Name und Farben wechseln zum neuen Fahrer. [Aktionen](#aktionen-lesen)
zeigt beide Fahrer und, falls bekannt, die Runde. Ein Ersatzfahrzeug kann
die Auswahl nicht übernehmen.

**Ø 3 Rd.** umfasst auch Runden vor Öffnen der Seite. Für den beobachteten
Fahrer stimmt der Wert mit dem [Fahrerbereich](#123-bereich-des-beobachteten-fahrers)
überein. Für andere Fahrer beginnt die Messung mit der ersten Zieldurchfahrt
nach dem Verbinden von InSim oder nach einer Unterbrechung der Folge.
Derselbe Fahrer muss dann drei aufeinanderfolgende gezeitete Runden ohne
Boxenbesuch abschließen. Bis zu einem verlässlichen Mittelwert erscheint
ein Strich (—).

Im Modus **Renningenieur** markiert ein grüner Punkt den beobachteten Fahrer
im Klassement. Um ihn mit den Autos davor und dahinter zu vergleichen, nutze
die [automatischen Referenzen](#124-sektoren-live-vergleichen).

### 12.6. Runden der Sitzung

Öffne im Modus **Renningenieur** die Ansicht **Runden**, um die Runden der
Sitzung durchzugehen, sobald der Fahrer sie beendet, und zwei davon zu
vergleichen. Die Ansicht listet die vollständigen, gezeiteten Runden, die
die Aufnahme speichert. Mit **Nur Overlay (keine CSV-Aufnahme)** bleibt sie
deshalb leer. Ein anderes Auto, eine andere Strecke oder ein anderer Fahrer
beginnen die Liste neu.

Die Seite zeigt die Runden nur an. Sie kann sie nicht speichern und legt
nichts auf dem Gerät des Ingenieurs ab: Beim Schließen der Seite sind sie
vergessen. Die Dateien bleiben auf dem PC des Fahrers.

Auf diesem PC und in deinem lokalen Netz erscheint **Runden**, sobald die
Seite die Telemetrie des Fahrers zeigt. Ein Internetgast erhält die Ansicht
nur, solange du für dieses Gerät
[**Dieser Ingenieur darf meine Runden sehen**](#freigabe-über-das-internet)
aktiviert hast.

Der erste Block gilt dem laufenden Stint.

- Vier Kennzahlen fassen ihn zusammen: **Beste Runde**, **Ø Runde** mit der
  Zahl der gewerteten Runden, **Theor. Bestzeit** als Summe der besten
  Sektoren und **Verbrauch pro Runde** mit den Runden, für die der
  restliche Kraftstoff reicht. Der Mittelwert lässt einen Start aus der
  Startaufstellung sowie die Runden in die Box und aus der Box aus.
- Die Liste zeigt die neueste Runde zuerst, mit Zeit, Sektoren und dem
  verbrauchten Kraftstoff als Anteil des Tanks. Grün markiert die beste
  Runde und den besten Sektor jeder Art. **Start** und **Box** kennzeichnen
  einen Start aus der Startaufstellung und eine Runde mit Boxenstopp. Ab
  zwei Stints hat jeder seine eigene Überschrift.
- **Rundentempo** zeichnet die Rundenzeiten des Stints, mit einem grünen
  Punkt auf der besten Runde und grauen Punkten auf den nicht gewerteten.
  Neben dem Titel stehen der Trend in Sekunden pro Runde und **Konstanz**,
  die Streuung der Zeiten.
- **Höchsttempo** zeichnet die höchste Geschwindigkeit jeder Runde des
  Stints, mit einem grünen Punkt auf den Runden, die den besten Wert erreicht
  haben. Er steht neben dem Titel. Windschatten, Wind oder ein beschädigtes
  Fahrzeug zeigen sich darin.

Der zweite Block vergleicht zwei Runden. Die betrachtete Runde, mit `L`
markiert, ist die neueste, solange **Der neuesten Runde folgen** aktiviert
ist. Klicke auf eine Runde der Liste oder wähle sie in der ersten
Auswahlliste, um eine andere zu betrachten. Die Referenz, mit `R` markiert,
ist die beste der übrigen Runden, sofern du in der zweiten Auswahlliste
keine andere wählst. Die große Zahl daneben ist die Differenz der beiden
Rundenzeiten. Eine einzelne Runde wird allein gezeigt.

Die Karte ist die der anderen Ansichten, mit denselben **Ebenen**, demselben
Zoom und denselben Gesten. Sie zeichnet beide Runden, und ein Auto markiert
die Stelle, die du in den Diagrammen betrachtest. Die Liste neben **Ebenen**
legt fest, wonach die Runde eingefärbt wird, wie
[auf der Analysekarte](#1311-runden-einfärben): **Runde**,
**Zeitgewinn / -verlust**, **Geschwindigkeit**, **Gas / Bremse** oder
**Reifenzustand**. Solange du nichts wählst, werden zwei Runden nach
Zeitgewinn und -verlust eingefärbt, und eine einzelne Runde behält ihre
Farbe. Eine Auswahl, für die der Aufnahme die Daten fehlen, erscheint grau.
Die Skala steht unter der Karte, und der Browser merkt sich deine Auswahl.

**Kurve für Kurve** ist die [Tabelle in
Studio](#51-eine-kurve-mit-der-referenz-vergleichen), mit denselben Spalten.
Die Zahl in Klammern gibt die Änderung gegenüber der Referenz an, bei den
Pedalen, wie viele Meter früher oder später auf der Strecke. **Geraden** und
**Runde** vervollständigen die Summe: Die Zeilen ergeben zusammen die
Differenz der beiden Runden. Klicke auf eine Kurve, und die Karte zoomt auf
sie, die Diagramme zeigen sie mit 100 m auf jeder Seite und das Auto steht
an ihrem Scheitelpunkt. Klicke auf **Runde**, um wieder die ganze Runde zu
sehen.

In **Über dem Limit [s]** hat alles, was die Reifen getan haben, ein
kleines Zeichen in der Farbe seiner Lampe an den Reifen, mit seinen
Sekunden: Rot für Blockieren, Weiß für Durchdrehen und Blau für Rutschen.
Beim Rutschen steht dabei, welche Achse gerutscht ist, **Vorn** oder
**Hinten**, oder beide in zwei Zeilen. Jede Art behält in allen Zeilen
ihren Platz, und wenn du auf ein Zeichen zeigst, steht dort, was es ist.

Die Diagramme zeichnen **Δ Zeit**, **Geschwindigkeit**, **Gas und Bremse**,
**Lenkung** und **Gang** entlang der Runde, die Referenz gestrichelt. Die
nummerierten Bänder im Hintergrund sind die Kurven. Bewege den Zeiger über
die Diagramme oder tippe sie an, um beide Runden an dieser Stelle abzulesen
und das Auto dort auf der Karte zu sehen. Die Stelle bleibt markiert, wenn
der Zeiger die Diagramme verlässt. Zoome mit dem Mausrad, mit zwei Fingern
oder mit + und −. Im Zoom ziehst du mit der Maus, um dich entlang der Runde
zu bewegen. **Zoom zurücksetzen** oder ein Doppelklick zeigen wieder die
ganze Runde.

Die zweite Auswahlliste bietet außerdem **Weitere Fahrzeuge** an: die
beste Runde jedes anderen Fahrzeugs der laufenden Sitzung, die schnellste
zuerst, mit dem Namen dessen, der sie gefahren ist. Wähle eine, um die
Runde deines Fahrers daneben zu stellen. LFS meldet zehnmal pro Sekunde,
wo jedes Fahrzeug ist, und nichts von seinen Pedalen. Diese Runde hat
deshalb die Zeit entlang der Runde, die Geschwindigkeit und die Linie auf
der Karte, und **Gas und Bremse**, **Lenkung** und **Gang** zeigen nur
deinen Fahrer. In **Kurve für Kurve** steht **Verzögert [m davor]**
anstelle von **Bremse [m davor]**: wo jeder der beiden vor dem
Scheitelpunkt begann, Geschwindigkeit zu verlieren, also dort, wo ein
Fahrer vom Gas geht, wenn er das vor dem Bremsen tut. Die Rundenzeiten
sind die von LFS, und die Zeit jeder Kurve wird auf die Hundertstelsekunde
angegeben.

Die Runde eines anderen Fahrzeugs zählt, sobald LFS sie gestoppt hat, und
nur, wenn das Fahrzeug sie von der Linie bis zur Linie gefahren ist, ohne
Boxenbesuch, ohne Zurücksetzen und ohne Lücke in seinen Positionen. Die
Runden sind die dieser Sitzung: Ein Neustart vergisst sie. Sie werden auf
den Strecken angeboten, für die die Anwendung eine Tabelle hat, sobald
dein Fahrer eine Runde zum Vergleichen hat. Online ist die Position eines
Fahrzeugs mit Verzögerung weniger genau, und seine Runde ebenso.

### 12.7. Boxenstopps

Mit Erlaubnis des Fahrers bereitet der Renningenieur den nächsten Boxenstopp
auf der Seite vor und liest ab, was beim letzten gemacht wurde.

#### Nächster Stopp (F12)

Als Fahrer kannst du in Studio die Boxensteuerung für einen Ingenieur deines
Vertrauens freigeben. Der Ingenieur bereitet den Stopp im Browser vor. Wann
du an die Box kommst, entscheidest du selbst. Für die Boxensteuerung müssen
die Live-Aufnahme, InSim, Studio und LFS auf demselben PC laufen. Das Video
ist optional.

1. Warte unter **Beobachter → Renningenieur**, bis Studio den lokalen Fahrer
   auf der Strecke erkannt hat. Der normale Zeitnahmelink bleibt
   schreibgeschützt. Aktiviere auf diesem PC
   **Anweisungen für den nächsten Boxenstopp erlauben (F12)** und klicke
   dann auf **Im Browser öffnen**. Für ein anderes Gerät in einem
   vertrauenswürdigen LAN wähle **Link zur Boxensteuerung kopieren**.
   Behandle den Link vertraulich. Wer ihn hat, kann die Anweisungen für
   diesen Stopp ändern. Setze für jeden Stopp das Häkchen erneut und
   verwende einen neuen Link.
2. Aktiviere bei Internetzugriff in der Zeile des verbundenen Geräts
   **Dieser Ingenieur darf meine Boxenstopps planen (F12)**. Wählst du ein
   anderes Gerät, geht die Steuerung darauf über. Im Rennen ruht die
   Berechtigung bei der Boxeneinfahrt oder einem Fahrerwechsel. Sie gilt
   ohne neuen Code wieder, wenn du im selben Rennen dasselbe Auto wieder auf
   der Strecke fährst und das Gerät weiterhin zugelassen ist. Entferne das
   Häkchen, um die Berechtigung auch während der Pause zu entziehen.
   Außerhalb eines Rennens ist jeder Stopp einzeln freizugeben. Das Häkchen
   kannst du auch [vor dem Erstellen des Links](#freigabe-über-das-internet)
   setzen.
3. Öffne im Browser den Tab **Fahrer** und wähle neben **Beobachteter Fahrer**
   die Option **Nächster Stopp**. Sie erscheint bei vorhandener Berechtigung,
   sobald das Auto Anweisungen empfangen kann. Das Öffnen sendet noch keinen
   Auftrag. Gib unter **Zielreichweite (Runden)** mit höchstens einer
   Nachkommastelle an, für wie viele Runden der Tankinhalt
   nach einem sofortigen Stopp reichen soll. Reicht er noch für 3 Runden
   und du gibst `8,5` ein, brauchst du Kraftstoff für weitere 5,5 Runden.
   Lass das Feld leer, um die Tankanweisung in F12 beizubehalten. Mit `0`
   entfällt das Nachtanken. Reicht der Vorrat aus, zeigt die Vorschau
   **Nicht nachtanken** und die Bestätigung sendet den Wert null.
4. Eine positive Zielreichweite setzt einen gemessenen Verbrauch voraus.
   Der Beobachter berechnet aus dem zuletzt gemessenen Verbrauch den
   benötigten Tankfüllstand, höchstens 100 %. Davon zieht er den aktuellen
   Füllstand ab. Die nachzutankende Menge rundet er für LFS auf ganze
   Prozentpunkte auf. Für 5,5 zusätzliche Runden bei 3 % pro Runde brauchst
   du 16,5 % des Tankvolumens. Ist genug Platz im Tank, lautet die Anweisung
   an LFS daher 17 %. Prüfe die geschätzte Reichweite im Entwurf und in der
   Übersicht. Sie berücksichtigt den freien Platz im Tank und kann durch
   die Rundung etwas größer ausfallen als gewünscht. Unter Umständen reicht
   auch ein voller Tank nicht aus.
   Bei fester Rundenzahl ist die Zielreserve die geschätzte Reichweite
   nach dem Stopp abzüglich der verbleibenden Renndistanz. Beide Angaben
   sind in Runden. Der Rest der laufenden Runde zählt mit.
   Rot bedeutet zu wenig Kraftstoff, Gelb weniger als eine
   halbe Runde Reserve und Grün mindestens eine halbe Runde. Ohne gültigen
   Bezugswert oder bei Rundenrückstand bleibt die Reserve verborgen.
5. Für die zusätzliche Angabe der Tankmenge in Litern kann der Fahrer die
   Tankgröße aus einer passenden `CAR_info.bin` im Studio-Profil bestätigen.
   Bestätige nur, wenn der Wert dem vollen Tank dieses Fahrzeugs entspricht.
   Benenne bei einem Mod den Export mit der sechsstelligen ID, z. B.
   `012abc_CAR_info.bin`. Das Kästchen steht in Studio unter
   **Lokale Berechtigungen** und nennt „Tankvolumen für“, das Fahrzeug und
   die Liter.
6. Wähle, ob Schäden repariert werden sollen. Unter **Reifenwechsel**
   gibt es **Immer**, **Nie** und **Nach Verschleiß** mit einem prozentualen
   Grenzwert. **Reifenmischung vorn** und **Reifenmischung hinten** legen
   den Reifentyp je Achse fest. Druck in bar und Sturz in Grad sind immer
   sichtbar, anfangs **Pro Rad**. Mit **Pro Achse** änderst du beide Seiten
   gemeinsam. Dabei können die linken Werte nach rechts übernommen werden.
   Lässt du Auswahl und Felder unverändert, bleibt die F12-Symmetrie erhalten.
   Flügelwinkel lassen sich nur bei verstellbaren Flügeln ändern.
7. **Änderungen prüfen** öffnet die Zusammenfassung. Mit **Zurück** kannst
   du sie bearbeiten. Erst **Bestätigen und senden** übermittelt den
   Auftrag an LFS. Sende ihn vor der Boxeneinfahrt. Ändert eine neue
   Kraftstoffmessung den Auftrag, prüfe die aktualisierte Schätzung.
   Nach dem Senden bleibt die Tankmenge trotz weiteren Verbrauchs fest.
   LFS kann gemäß den Fahrzeuggrenzen andere Werte übernehmen. Der Druck
   wird wie im Formular in bar zurückgemeldet. Ohne Antwort bleibt die
   jeweilige Einstellung unbestätigt. Prüfe vor einem erneuten Versuch F12.
   Die Rückmeldung bestätigt den von LFS angenommenen Wert. Welche Arbeiten
   ausgeführt wurden, siehst du unter **Letzter Stopp**. Prüfe und bestätige
   jeden neuen Auftrag. Beim Wiederverbinden wird kein alter Auftrag erneut gesendet.

**Entwurf löschen** wirkt nur in diesem Browser. Wählst du **Setupänderungen
zurücknehmen** und dann **Rücknahme bestätigen**, werden auch ausstehende
Setupänderungen des Fahrers verworfen. Die Symmetrie wird
zurückgesetzt, die Tank- und Verschleißvorgaben bleiben bestehen. Prüfe die
Reparaturauswahl in F12. Bereits übermittelte Anweisungen bleiben nach
Entzug des Zugriffs im Spiel erhalten.

**Letzter Stopp** ist unter **Fahrer** auch ohne F12-Steuerung verfügbar.
Sobald LFS den Abschluss meldet, siehst du die Standzeit. Mit Servicedaten
erscheinen außerdem Stoppnummer, absolvierte Runden, gewechselte oder
beibehaltene Reifen pro Rad, Tankvorgang, Reparaturen und Setupänderungen.
Ein Strich bedeutet, dass der Reifentyp unbekannt ist. Erfasst der
Beobachter die Boxenausfahrt, kann er die dann geschätzte Reichweite
und die Zielreserve speichern. Nach dem Tanken ist für die Reserve
eventuell eine weitere Zieldurchfahrt nötig.

### 12.8. Mit anderen Geräten teilen

Die Seite öffnet sich auf diesem PC. Andere Geräte öffnen sie über dein
lokales Netzwerk oder, mit einem privaten Link, über das Internet.

#### Die Seite teilen

Der Zugriff von anderen Geräten ist anfangs ausgeschaltet. Für Gäste
außerhalb deines Netzes nutze die [Freigabe über das Internet](#freigabe-über-das-internet).
Für ein weiteres Gerät im lokalen Netz gehe wie unten beschrieben vor.
Studio behält die Netzwerkeinstellung nach einem Neustart bei.

1. Verbinde die Geräte mit demselben vertrauenswürdigen Netz und aktiviere
   **Zugriff aus meinem lokalen Netzwerk erlauben**. Windows fragt eventuell
   nach einer Berechtigung.
2. Klicke auf **Adresse kopieren** und öffne den Link auf dem anderen Gerät.
   Bei mehreren Adressen kopiert **Adressen kopieren** eine pro Zeile.
   Wähle die für das gemeinsame Netz. Die Adresse `127.0.0.1` funktioniert
   nur auf dem Rechner, der die Seite bereitstellt.

Die lokale Seite verwendet HTTP ohne Passwort. Bei aktiviertem LAN-Zugriff
kann jedes Gerät, das Adresse und Port erreicht, die Sitzung sehen, im Modus
**Renningenieur** auch die Telemetrie und die Runden des Fahrers. Der
Videocode schützt nur den Stream. Studio versucht zuerst Port 8765. Ist er
belegt, wählt
Studio einen freien Port und fügt ihn der Adresse hinzu. Kopiere den Link
bei Änderungen erneut.

Für die alleinige Nutzung auf diesem PC deaktiviere den lokalen Netzwerkzugriff
und beende alle Interneteinladungen. Um die Seite für alle zu schließen,
deaktiviere **Beobachterseite aktivieren**.

#### Freigabe über das Internet

Im Modus **Zuschauer** oder **Renningenieur** kannst du denselben privaten
Link in bis zu zwei Browsern gleichzeitig verwenden. Jeder Browser braucht
die Zustimmung des Gastgebers und erhält zunächst nur Lesezugriff. Jeder
Gast kann bis zu vier Fahrer markieren und unabhängig von der LFS-Kamera
einem Fahrzeug auf der Karte folgen.

1. Öffne auf dem Windows-Spiel-PC **Beobachter** und wähle
   **Beobachterseite aktivieren**. Lass **Zugriff aus meinem lokalen Netzwerk
   erlauben** ausgeschaltet. Falls du schon ein lokales Video teilst, klicke
   zuerst auf **Video beenden**.
2. Wähle **Zuschauer** für die öffentliche Zeitnahme. Ein Zuschauerlink
   erhält auch dann keinen Zugriff auf private Telemetrie, wenn du selbst
   losfährst. Für Kraftstoff, Reifen und Fahrereingaben starte die Aufnahme
   und wähle [**Renningenieur**](#renningenieur), sobald Studio den lokalen
   Fahrer bestätigt. Bist du noch in der Garage, nutze die Option in Schritt 4.
3. Öffne **Über das Internet teilen**. Verwende auf dem Spiel-PC die neueste
   stabile offizielle Windows-Version von `cloudflared`. Findet Studio sie
   nicht, öffnet **cloudflared herunterladen** die Downloadseite. Speichere
   die Datei auf einem lokalen Laufwerk. Klicke auf **cloudflared.exe wählen**
   und wähle `cloudflared.exe` oder `cloudflared-windows-amd64.exe`.
4. Zum Koppeln vor dem Verlassen der Garage aktiviere
   **Ingenieur vor Fahrtbeginn einladen**. Die Option erscheint bei
   laufender Aufnahme und InSim-Verbindung, solange LFS dich noch nicht als
   lokalen Fahrer erkannt hat. Dein Ingenieur kann warten, auch wenn bereits
   andere Fahrzeuge auf der Strecke sind. Aktiviere bei Bedarf
   **Live-Video aus dem Spiel teilen** und für den Spielton zusätzlich
   **LFS-Ton**. Der Gast sieht das ganze Spielfenster einschließlich Menüs
   und Chat. Um schon jetzt festzulegen, was dein Gast darf, aktiviere
   **Gast darf Fahrer und Kamera in LFS wählen** oder für einen Ingenieur
   **Dieser Ingenieur darf meine Boxenstopps planen (F12)**. Das erste
   Gerät, das du zulässt, erhält diese Berechtigung, sobald LFS es erlaubt.
5. Klicke auf **Privaten Link erstellen**. *Schritt 1* zeigt die verstrichene
   Zeit. Studio wartet bis zu zwei Minuten auf die Verbindung und bis zu
   fünfzehn Minuten auf die Veröffentlichung der Adresse im DNS durch
   Cloudflare. Du kannst abbrechen. *Schritt 2* zeigt die fertige Adresse.
   Wähle **Privaten Link kopieren** und sende den Link per privater
   Nachricht, etwa über Discord oder Telegram. Ohne Kopplung läuft der
   Link nach 10 Minuten ab.
6. Dein Gast öffnet den Link und klickt auf *Zugriff anfordern*. Der Browser
   zeigt einen sechsstelligen Code. Bitte den Gast, die Seite offen zu
   lassen und dir die Ziffern am Telefon vorzulesen oder in einem
   vertrauenswürdigen Chat zu schicken.
7. Gib am Spiel-PC die sechs Ziffern in das Feld von *Schritt 3* ein und
   klicke vor Ablauf des Countdowns auf **Freigeben**. Der Code gilt zwei
   Minuten, längstens bis zum Ablauf des Links. Bei aktivem Link kann dein
   Gast *Neuen Code anfordern* wählen. Hast du den Zugriff kurz vor einem
   Verbindungsabbruch freigegeben, prüft der Browser zuerst, ob er bereits
   berechtigt ist. Bestätige nur den direkt vom vorgesehenen Gast erhaltenen
   Code. Der lokale Videocode von Studio ist davon unabhängig.
8. Warte vor dem Hinzufügen eines zweiten Browsers, etwa auf einem Handy
   neben dem PC, bis der erste verbunden ist. Klicke in Studio auf **Gerät
   hinzufügen**. Derselbe private Link nimmt jetzt 10 Minuten lang einen
   zweiten Browser an. Lade eine zu früh geöffnete Seite erneut. Wiederhole
   Schritt 6 und 7 mit dem eigenen Code des zweiten Browsers, auch bei
   gleicher IP-Adresse. Studio zeigt **Gerät 1** und **Gerät 2** in der
   Reihenfolge der Freigabe an.
9. Bei Videofreigabe kann jeder Gast unter **Sitzung** auf
   **Live ansehen** drücken. Studio beginnt mit der Erfassung des
   Spielfensters, sobald sich der erste Zuschauer verbindet. Der Player
   startet stumm. Wähle bei verfügbarem Spielton **Ton ein**. Das
   Internetvideo läuft ausschließlich live, ohne Pause oder Zurückspulen.

Beide Internetmodi streben bis zu 1920 × 1080 bei 30 Bildern/s an.
Studio bewahrt das Seitenverhältnis und vergrößert kleinere Fenster nicht.
Du kannst das [empfangene Bild im Player prüfen](#den-player-bedienen).

Jeder Browser speichert ein eigenes Sitzungscookie. Ein Konto ist nicht
erforderlich. Die Berechtigung bleibt beim Schließen oder Neuladen eines
Tabs erhalten. Öffne den Link im selben Browser erneut, solange das Cookie
vorhanden ist. Beim schnellen Neuladen desselben Tabs während der
Live-Wiedergabe versucht der Beobachter bei gültiger Berechtigung,
die Verbindung stummgeschaltet wiederherzustellen. Drücke bei Bedarf
erneut **Live ansehen**.

*Einem Ingenieur deine Runden zeigen.* Aktiviere im Modus **Renningenieur**
in der Zeile des autorisierten Geräts
**Dieser Ingenieur darf meine Runden sehen**. Dieser Browser erhält dann
die Ansicht [Runden](#126-runden-der-sitzung). Jedes Gerät hat sein eigenes
Kästchen. Deaktiviere es, um die Runden wieder zu entziehen.

*Zwischen Rennen.* Dein Ingenieur bleibt bei Boxenstopps, Rennneustarts
und Sitzungswechseln gekoppelt. Kann die Aufnahme den lokalen Fahrer nicht
bestätigen, erscheint anstelle der privaten Werte **Warte auf Fahrer**.
Sobald LFS dich wieder erkennt, erscheinen automatisch aktuelle Daten.

*Fahrerwechsel.* Solange ein anderer Fahrer dein Auto übernimmt, sieht
der entfernte Ingenieur nur öffentliche Zeiten. Die Steuerung ist gesperrt
und das Video pausiert. Bei laufender Übertragung versucht der Browser,
das Video nach deiner Rückkehr fortzusetzen. Die [Boxensteuerung](#nächster-stopp-f12)
hat eine eigene Berechtigung.

*Zugriff beenden.* Klicke in Studio in der Gerätezeile auf **Trennen**,
um diesen Browser zu entfernen. Auch ein Gast kann im Browser **Trennen**
wählen und bestätigen. Der andere Browser bleibt verbunden. Mit dem letzten
Gerät endet die Freigabe. **Freigabe beenden** in Studio beendet den Zugriff
für alle. Die Freigabe endet auch bei manuellem Wechsel des Modus oder
Netzwerkzugriffs, Abschalten der Beobachterseite, Beenden von Studio oder
Verlust des Tunnels. Erstelle zum Ändern der Videorechte einen neuen Link.

Cloudflare verarbeitet Seite, Bild der Kopfzeile, Streckenbild,
Sitzungsdaten, freigegebene Fahrertelemetrie und Runden, zulässige
Kamerawahl und die beim Videostart ausgetauschten Verbindungsangaben. Der
temporäre Dienst Quick Tunnel ist für Tests gedacht und hat keine
Verfügbarkeitsgarantie. Teile nur Daten, die du über diesen Dienst
übertragen möchtest.

Zwei Zuschauer nutzen dieselbe Windows-Bilderfassung. Der Spiel-PC kodiert
und sendet an jeden verbundenen Zuschauer einen eigenen WebRTC-Stream. Plane
genug Upload-Bandbreite für beide ein. Bild und optionaler Ton gehen am
Tunnel vorbei direkt an den jeweiligen Zuschauer. Der STUN-Server von
Cloudflare hilft jedem Gerät, seine öffentliche Adresse zu ermitteln.
Gastgeber und jeweiliger Zuschauer können die öffentliche IP des anderen
sehen. Es gibt keinen Medien-Relayserver. Die öffentliche IPv4-Adresse jedes
Zuschauers muss der beim Seitenaufruf verwendeten entsprechen. IPv6, VPN,
restriktives NAT oder gesperrtes UDP können die Videoverbindung verhindern.
Fällt nur das Video aus, bleiben Zeitnahme, Streckenkarte, Fahrerkarten und
geteilte Telemetrie verfügbar.

Wenn das Video scheitert, sagt die Seite, wo: Der Browser des Gastes hat
keine öffentliche IPv4-Adresse geliefert, die der Gastgeber prüfen kann; der
PC des Gastgebers hat keine öffentliche Adresse gefunden oder konnte das
LFS-Fenster nicht aufnehmen; das Netzwerk des Gastgebers nutzt für jedes
Ziel einen anderen öffentlichen Port; es gab keinen direkten Weg zwischen
den beiden Netzwerken; oder die Verbindung ist nach dem Start abgebrochen.
Studio schreibt dieselbe Ursache ohne Adressen in sein Protokoll.

### 12.9. Video

Die Seite kann das Bild des Spiels zeigen. Studio nimmt das LFS-Fenster auf,
oder der Browser des LFS-PCs teilt es.

#### Übertragung auf dem LFS-PC

Für Live-Video unter Windows nutze **LFS-Video teilen** in Studio.
Das Windows-Installationsprogramm enthält die Videokomponenten. Bei
Ausführung aus dem Quellcode unter Windows installierst du sie mit
`pip install -e ".[studio,video]"`. Zur lokalen Wiedergabe kürzlich
erfolgter Szenen in einer Live-Sitzung nutze die
[Fensterauswahl im Browser](#fensterauswahl-im-browser).

Halte ein einzelnes LFS-Fenster geöffnet, das laufend ein Bild rendert,
und minimiere es nicht. Nutze für Vollbild den randlosen Modus.
Exklusives Vollbild kann zu einem schwarzen Bild führen. Wähle beim Fahren
in LFS das Cockpit. Die Videofreigabe in Studio startet als Zuschauer
**Auto**. **Renningenieur** behält die Ansicht des Fahrers bei.

#### Live-Video teilen

Diese Schritte verwenden den lokalen Videocode. Für eine private
Interneteinladung siehe [Freigabe über das Internet](#freigabe-über-das-internet).

1. Aktiviere die Beobachterseite. Für Handy, Tablet oder Zweitrechner
   [erlaube zuerst den lokalen Zugriff](#die-seite-teilen) in einem
   vertrauenswürdigen Netz. Seite und Verbindungsanfragen nutzen
   unverschlüsseltes HTTP. Für die Anzeige am LFS-PC lass den Netzwerkzugriff aus.
2. Öffne am LFS-PC in Studio **Beobachter** → **Video und Audio**. Bild und Ton
   sind anfangs ausgeschaltet. Aktiviere bei Bedarf **LFS-Ton** und klicke auf
   **LFS-Video teilen**. Nur an diesem PC lässt sich die Freigabe starten.
   Studio zeigt einen sechsstelligen Einmalcode.
3. Wähle einen Browser mit WebRTC-Unterstützung. Am selben PC nutzt
   **Im Browser öffnen** die Adresse `127.0.0.1`. Ist der lokale
   Netzwerkzugriff ausgeschaltet, verbindet sich das Video von selbst. Öffne
   auf einem anderen Gerät die in Studio angezeigte normale Netzwerkadresse.
4. Unter **Sitzung** findest du den Player. Ist er noch nicht verbunden,
   gib den Code ein und tippe auf **Verbinden**. Die Frist von fünf Minuten
   gilt nur für den Verbindungsaufbau. Der Player startet stumm. Tippe auf
   **Ton ein**, um das Spiel zu hören.

Wird derselbe Zuschauertab innerhalb von 15 Sekunden neu geladen, versucht der
Beobachter nach einer kurzen Pause, die Verbindung zu Studio wiederherzustellen.
Der Player startet wieder stumm. Das funktioniert nur bei einem zuvor
verbundenen Zuschauer. Der Code bleibt einmalig verwendbar. **Video beenden**
und Moduswechsel brechen die Wiederherstellung ab.

Bleibt die Zeitnahme aus und das Video kommt weiter an, läuft die Wiedergabe
weiter. Verliert der Browser kurz den Kontakt zu Studio, lass den Tab beim
Wiederverbinden offen.

Die Zeitnahme funktioniert ohne Code. Für einen anderen Tab, ein anderes
Gerät, nach Ablauf des Codes oder nach gescheiterter Wiederverbindung
brauchst du einen neuen Code. Klicke in Studio bei laufender Freigabe auf
**Video beenden** und anschließend auf **LFS-Video teilen**. Nach fünf
falschen Codes bittet der Player, 30 Sekunden zu warten.

Studio startet Windows Graphics Capture erst beim Verbinden des Zuschauers.
Erfasst wird das Spielfenster von `LFS.exe`. Desktop, andere Fenster,
Mikrofon und Webcam bleiben privat. Der empfangende Browser braucht keine
Bildschirmfreigabe. Der Code gewährt keine Kamerasteuerung. Bei dieser
lokalen Verbindung überträgt WebRTC das Livebild direkt an einen Zuschauer.
Beide Modi streben bis zu 1920 × 1080 bei 30 Bildern/s an. Studio behält
das Seitenverhältnis bei, ohne kleine Fenster zu vergrößern. Dauert die
Kodierung wiederholt zu lange, kann Studio auf 720p wechseln und bei
ausreichender Leistung die ursprüngliche Auflösung erneut versuchen.
Auch auf dem LFS-PC gibt es hier keinen Wiedergabepuffer.

**LFS-Ton** erfasst den Spielton ab Windows-Build 20348. Fehlt die Tonspur,
meldet der Player **Kein Ton** und das Video läuft stumm weiter. Um Ton
nachträglich hinzuzufügen, beende das Video, aktiviere **LFS-Ton** in Studio
und erzeuge einen neuen Code. Lass bei **Ton unterbrochen** das Video laufen.
Der Player setzt die Tonspur bei Rückkehr fort und merkt sich die
Stummschaltung. **Stumm** und **Ton ein** gelten nur für den Player. Der
Fahrer hört LFS weiterhin. Verstummt das Spiel beim Fensterwechsel,
aktiviere in den LFS-Tonoptionen *Sound when window is inactive*. Der
Beobachter lässt den Windows-Mixer unverändert und speichert weder Bild
noch Ton auf der Festplatte.

Sinkt die Leistung, klicke in Studio auf **Video beenden**. Damit verfällt
ein offener Code oder der laufende Stream endet und das Spielfenster wird
freigegeben. Zeitnahme und Telemetrie laufen weiter. Auch ein Wechsel zwischen
**Renningenieur** und **Zuschauer** beendet das Video. Funktioniert die
Zeitnahme, aber die Videoverbindung scheitert, prüfe die WebRTC-Unterstützung
und die Kommunikation zwischen Geräten im Netz. Probiere dann einen neuen Code.

#### Fensterauswahl im Browser

1. Lass das Studio-Video ausgeschaltet. Für ein anderes Gerät aktiviere
   vor dem Browserstart den LAN-Zugriff. Öffne am LFS-PC in Chrome oder
   Edge die von Studio angezeigte Adresse `http://127.0.0.1` mit Port.
2. Aktiviere im [Player](#den-player-bedienen) bei Bedarf **LFS-Ton** und
   klicke auf **LFS-Fenster anzeigen**. Wähle jedes Mal das Spielfenster,
   auch nach einem Neuladen der Gastgeberseite. Der Player akzeptiert
   weder ganze Bildschirme noch Browsertabs. Erlaube, falls angeboten,
   nur den Anwendungston. Wähle bei **Kein Ton** das Fenster erneut und
   prüfe, ob der Browser seinen Ton anbietet. Der Beobachter verwirft
   Systemton und nicht identifizierte Tonspuren.
3. Prüfe, ob die Vorschau das richtige Fenster zeigt. Für die Live-Übertragung
   an ein weiteres Gerät wähle **Video teilen** oder **Video und Ton teilen**.
   Öffne dort die normale Netzwerkadresse, gib im selben Tab den neuen
   Code ein und tippe auf **Verbinden**. Die Wiedergabe startet stumm
   und bleibt auch bei lokal zeitversetztem Abspielen live.
4. **Freigabe beenden** stoppt die Übertragung und lässt die Vorschau
   laufen. **Video beenden** im Browser des Gastgebers beendet beides.

Die Fensterauswahl des Browsers fordert in beiden Modi bis zu 1920 × 1080
bei 30 Bildern/s an. **Renningenieur** bleibt live, ohne Wiedergabepuffer
und Kamerasteuerung. Der lokale Player startet selbst dann stumm, wenn
du einem Teamkollegen Ton überträgst. Unter **Monitor** folgt der Ton
der zeitversetzten Wiedergabe. Bei Echo klicke im Browser des LFS-PCs auf
**Stumm**. Jeder Player regelt seinen Ton unabhängig.

#### Den Player bedienen

Teilt der Gastgeber das Video über das Internet, drücke **Live ansehen**.
Beim Wechsel der Ansichten im Beobachter bleiben Verbindung und Stream
erhalten. Unterstützte Browser unterbinden auf Touchscreens das versehentliche
Neuladen durch Herunterziehen auf der gesamten Seite. Über das Browsermenü
kannst du sie weiterhin neu laden.

Zur Qualitätskontrolle am Empfangsgerät im LAN oder Internet wähle unter
**Zuschauer** die Option **Vergrößern** oder öffne im Modus **Renningenieur**
den Tab **Fahrer**. Der Player zeigt die empfangene Auflösung an.
Wenn unterstützt, erscheint nach einigen Sekunden die ungefähre Bildrate.
Quellfenster, Rechner, Browser, Encoder und Netz können die Übertragung
begrenzen. Selbst bei einem Full-HD-Spielfenster sind niedrigere
Auflösungen und Bildraten möglich.

Im Modus **Renningenieur** findest du den Player in **Sitzung** und
**Fahrer**; **Runden** zeigt ihn nicht. Öffne **Fahrer** für ein großes
Livebild neben dem [Fahrerbereich](#123-bereich-des-beobachteten-fahrers).
Du siehst das LFS-Fenster des Fahrers ohne Kamerasteuerung. Die
Fahrerauswahl für eine Karteikarte oder die Streckenkarte lässt das Bild
unverändert. **Vollbild** ist in beiden direkt verfügbar. Sein Bereich heißt
dort **Fahrersicht**, für Zuschauer **Monitor**.

Klicke im Player auf **Vollbild** oder doppelt auf das Bild. Unterstützt der
Browser kein natives Vollbild, füllt der Player das Browserfenster. Tippe
auf das Bild oder bewege den Mauszeiger, um die Steuerung einzublenden. Mit
**Vollbild beenden** oder Esc kehrst du zurück. Nur Browser mit
Kameraberechtigung sehen die Kamerawerkzeuge.

Erkennt der Beobachter den Spielbereich, schneidet er den Fensterrahmen
ab. Das Race-Engineer-Overlay des Fahrers bleibt in eigenen Fenstern privat.
Alles, was LFS im Spielfenster zeichnet, etwa die F9-Anzeige, bleibt sichtbar.

### 12.10. Monitor, Regie und Einblendungen

Im Zuschauermodus ist das Bild der Monitor einer Übertragung. **Regie**
wählt das Auto und die Ansicht, die LFS allen zeigt, und **Einblendungen**
legt die Grafiken über das Bild.

#### Monitor

Als **Zuschauer** startest und verfolgst du das Video in der **Sitzung**.
**Vergrößern** im kompakten Player öffnet **Monitor** mit den für dich
verfügbaren Wiedergabefunktionen. Die markierten Fahrer bleiben unter dem
Bild sichtbar. **Zurück** führt mit demselben Stream zur vorherigen Ansicht.
Im großen Player gelten dieselben Kamera- und Wiedergaberechte.

Unter **Monitor** steht das [Klassement](#122-die-sitzung-verfolgen)
neben oder unter dem Video. Wähle bei geöffneter Kamerasteuerung
**Klassement**, um zur Tabelle zurückzukehren.

Das Bild erscheint in einem flachen Monitor, der im Vollbild verschwindet.
Der Rahmen bewahrt das Seitenverhältnis des Spiels.

#### Einblendungen

Der Beobachter zeichnet nichts über das Bild von LFS, außer du drückst
**Einblendungen** im **Monitor**: Es sind die einer Sportübertragung. Die
Schaltfläche daneben, **Einblendungen wählen**, hat für jede der drei ein
Kästchen, und was du abwählst, bleibt ausgeblendet, bis du es wieder
anhakst:

- **Klassement**: die Rangliste, oben links, im Rennen mit dem Abstand zum
  Führenden, im Training und Qualifying mit der besten Runde. Sie hat zehn
  Zeilen, und ein weiter hinten fahrendes Auto im Bild wird zwischen seinen
  beiden Nachbarn gezeigt.
- **Im Bild**: der Fahrer im Bild, unten links, mit Position und bester
  Runde und, wenn er weniger als eine Sekunde von einem anderen Auto
  entfernt ist, mit Zweikampf und Abstand.
- **Zweikampf**: Zweikampf und Abstand noch einmal, unten rechts, mit beiden
  Namen.

Die Einblendungen gehören zu deinem Browser, der die Wahl behält; sie folgen
den Zeiten des Bildes, auch zeitversetzt, und werden weder auf einem Bild
gezeichnet, das zum Lesen zu klein ist, noch auf dem Video des Ingenieurs.

#### Regie

**Regie** hat die vier Ansichten von LFS und darunter die Reihe **Fahrten**:
**Front**, **Seite**, **Bodennah** und **Strecke**. **Auto** wählt Auto und
Ansicht selbst und sagt, warum. [Regie](#109-regie) beschreibt jedes
Bedienelement.

*Bildausschnitt in Studio wählen.* Aktiviere unter
**Beobachter → Zuschauer** die Seite und beende die Aufnahme. Sobald InSim
bestätigt, dass du zuschaust oder eine Mehrspieler-Wiederholung ansiehst,
wähle in Studio unter **Regie** einen Fahrer und **TV**, **Cockpit**,
**Verfolger** oder **Luftbild** oder eine der **Fahrten**. Beim Öffnen des
Beobachters bleibt die aktuelle Ansicht erhalten. Diese Auswahl funktioniert
auch bei Internetfreigabe ohne schwebendes Overlay und ohne
Kameraberechtigung für die Browser. Das Spiel und beide Videostreams zeigen
dasselbe Bild. Die Fahrerkarten und **Auf Karte folgen** bleiben unabhängig.
Im Modus **Renningenieur** ist die Kamerasteuerung gesperrt.

Die Schaltfläche **Regie** befindet sich oben auf der Seite. Sie öffnet die
Bedienelemente als Feld über der aktuellen Seite, unterhalb des Bildes,
damit du jeden Schnitt siehst. Ziehe das Feld an seinem Titel. Es öffnet
sich später wieder an derselben Stelle. Öffnet Studio die Seite, ist das
Feld bereits offen, außer du hast es zuletzt geschlossen. Auf dem Smartphone
erscheint es am unteren Rand. **Monitor** dockt dasselbe Feld mit seiner
eigenen Schaltfläche an. Ein Schloss auf der Schaltfläche bedeutet, dass
diesem Browser die Berechtigung fehlt. Klicke darauf, um zu erfahren, wie du
sie erhältst.

Sobald Studio einen Empfänger für das native Video im Modus **Zuschauer**
bestätigt, wechselt es in LFS zwischen F9 und F10. Dazu musst du im Spiel
zuschauen oder eine Mehrspieler-Wiederholung abspielen. Ein ungenutzter
Kopplungscode, ein manuell im Browser gewähltes Fenster und der Modus
**Renningenieur** lassen die Anzeigen unverändert. LFS zeigt seine eigenen
Namen, Zeiten und Positionen.

Nutze **LFS-Anzeige** in der [Regie](#109-regie), in Studio oder im Browser
mit lokaler oder LAN-Kameraberechtigung. Internetgäste sehen das Ergebnis.
Wenn du die Anzeige im Spiel selbst umschaltest, überlässt dir Studio die
Steuerung. Klicke unter **LFS-Anzeige** auf eine Schaltfläche, damit Studio
sie wieder übernimmt. Am Ende des Streams versucht Studio, die vorherige
Anzeige wiederherzustellen, wenn LFS den Wechsel in derselben Sitzung
bestätigt. War die ursprüngliche Anzeige unbekannt, schließt Studio die von
ihm geöffnete.

#### Kamerasteuerung freigeben

Diese Schritte gelten für die Bedienung auf diesem PC oder im lokalen
Netz. Für einen Internetgast nutze die [eigene Berechtigung in Studio](#freigabe-über-das-internet).

1. Beende die Aufnahme und aktiviere die Seite im Modus **Zuschauer**. Das
   schwebende [Regiefenster](#109-regie) ist optional. Aktiviere für andere
   Geräte zuerst den lokalen Netzwerkzugriff.
2. Klicke auf diesem PC auf **Im Browser öffnen**. Die Seite öffnet sich mit
   einsatzbereiter Steuerung und Studio aktiviert
   **Kamerasteuerung erlauben**. Für eine Bedienung im LAN aktiviere diese
   Option selbst, wähle **Steuerungslink kopieren** und behandle den Link
   vertraulich.

Wer den Link hat, kann im Browser **Regie** öffnen und die
[zugehörige Steuerung](#109-regie) nutzen, einschließlich der Ansichten und
der **Fahrten**, ↑ und ↓ im Klassement, **Ansehen**, **Auto** und
**LFS-Anzeige**. Bei einer MPR lässt sich die Wiedergabe in LFS auch
anhalten oder spulen. Um direkt auf einen Fahrer zu schneiden, öffne das
[Menü](#einem-auto-auf-der-karte-folgen) dieses Fahrers und wähle
**In LFS zeigen**. Skins können nur am Desktop angefordert werden. Die Seite
verwendet unverschlüsseltes HTTP. Nutze ein vertrauenswürdiges Netz und
halte den Link geheim. Um ihn zu widerrufen, deaktiviere
**Kamerasteuerung erlauben** oder die Seite, schließe das schwebende
Fenster, falls geöffnet, oder beende Studio. Frühere Links verfallen auch
beim Start einer Aufnahme sowie beim Start oder Ende der Internetfreigabe.
Klicke während der Freigabe auf **Im Browser öffnen**, um auf diesem PC
Regie zu führen, sobald LFS Kamerawechsel erlaubt. Erhält ein Internetgast
die Steuerung, verfällt der Browserlink. Um die Steuerung selbst zu
übernehmen, entziehe dem Gast die Berechtigung und klicke erneut auf
**Im Browser öffnen**.

Hast du das schwebende Kamerafenster geöffnet, kannst du nach der
Steuerungsfreigabe in Studio **Schwebende Steuerung ausblenden** aktivieren.
Ein Widerruf stellt die vorherige Sichtbarkeit wieder her.

*Einen Gast die Ansicht wählen lassen.* Diese freiwillige Berechtigung gilt
nur für die aktuelle Einladung im Modus **Zuschauer**.

1. Sobald InSim Kamerawechsel erlaubt, aktiviere in Studio in der Zeile des
   zugelassenen Geräts **Gast darf Fahrer und Kamera in LFS wählen**. Hast
   du das schon vor dem Erstellen des Links getan, besitzt das erste Gerät
   die Berechtigung bereits. Ein eigener Steuerungslink erübrigt sich.
2. Auf der Seite des Gastes verschwindet das Schloss von der Schaltfläche
   **Regie**. Der Gast öffnet das Feld und wählt Fahrer und Ansicht. Die
   Änderung sehen alle, die das geteilte Video verfolgen.
3. Nur ein Gast gleichzeitig darf die Kamera steuern. Das Häkchen beim
   anderen Gerät überträgt die Steuerung. Entfernst du das Häkchen oder
   entfällt die InSim-Berechtigung, verschwinden die Bedienelemente sofort.
   Beide Browser können die Seite und das verbundene Video weiter ansehen.

Internetgäste haben keinen Zugriff auf **Auto**, die Wiedergabesteuerung von
LFS (Pause, Zurück- oder Vorspulen) oder das Abrufen von Skins. Dieser Gast
hat die Ansichten und die vier **Fahrten**, aber weder **LFS-Anzeige** noch
**Diese Kamera auslassen** oder **Alle wieder nutzen**.

#### Die Aktion wiederholen

*Live-Sitzung als Zuschauer.* Mit der Fensterauswahl eines unterstützten
Browsers am LFS-PC kannst du bis zu drei Minuten Video im Arbeitsspeicher
erneut ansehen. Die Qualität hängt vom erfassten Bild und den
Aufnahmemöglichkeiten des Browsers ab. Pausiere, setze die Wiedergabe fort,
springe −10 oder +10 Sekunden oder ziehe an der Zeitleiste. **Zeitlupe**
neben diesen Tasten wechselt von 1× zu ½×, ¼× und zurück. Live beginnt sie
beim neuesten Moment und fällt dann zurück. Bis zur Rückkehr zu 1× bleibt
der Ton aus. Karte, Klassement und **Aktionen** folgen dem lokalen Video.
LFS und andere Zuschauer bleiben live. Mit **Live** oder **Zurück** kehrst
du zur Live-Zeitnahme zurück und erhältst wieder Kamerazugriff. Fällt die
angehaltene Szene aus dem Puffer, wechselt der Browser automatisch zu Live.
Eine neue Sitzung beginnt mit einem leeren Puffer. Ohne Pufferunterstützung
kannst du weiterhin live zuschauen.

*Mehrspieler-Wiederholung (MPR).* Über den normalen Link schaust du zu, ohne
LFS zu beeinflussen. Mit
[lokaler Steuerungsberechtigung](#kamerasteuerung-freigeben) steuern
Zeitleiste, Pausentaste und **Zeitlupe** die in LFS laufende Wiederholung.
Das gilt auch für das Feld **Regie** bei Bedienung im LAN. Alle Zuschauer
sehen diese Geschwindigkeit und die Taste zeigt die von LFS gemeldete.
Entziehst du diese Berechtigung oder schließt du Studio, läuft die
Wiederholung wieder normal. Für Wiederholungen gibt es keinen getrennten
Drei-Minuten-Puffer.

Klicke im Tab **Monitor** unter **Aktionen** auf die Zeitangabe (↶).
Die Wiedergabe beginnt etwa fünf Sekunden vor dem Ereignis oder am
frühestmöglichen Zeitpunkt. Bei einer MPR springt LFS an diese Stelle und
richtet die Kamera auf den beteiligten Fahrer, sofern LFS ihn auf der
Strecke identifizieren kann. Die Kartenverfolgung und die Fahrerauswahl A–D
bleiben unverändert. Beim Zurückspulen einer Liveübertragung siehst du nur
die zu diesem Zeitpunkt aufgezeichnete Kameraperspektive.

[Zurück zum Inhalt](#inhalt)

## 13. Streckenkarte und Höhenprofil

### 13.1. Streckenkarte

Auf der **Streckenkarte** zeigen durchgezogene Linien die tatsächlich
gefahrenen Wege der aufgezeichneten Runden. Aktiviere **Theoretische Linie**
für eine weiß gestrichelte Orientierungslinie aus der Streckengeometrie.
Legende und Farbskala stehen unter der Karte. Ein Maßstabsbalken in der
Karte zeigt die Distanz an.

Die Referenzrunde ist eine Aufnahme. Hast du für Fahrzeug und Strecke
eine Runde angeheftet, steht sie auch ohne Häkchen an erster Stelle im
Vergleich. Sonst dient die zuerst ausgewählte Runde als Referenz. Die
Kürzel `L1`, `L2` usw. geben die Reihenfolge im Vergleich an. Wähle bei
mehreren Runden unter **Aufgezeichnete Runde** eine zum Hervorheben,
ohne die Referenz zu ändern. Die Karte folgt auch der in der Analyse
gewählten Runde.

Zoome mit + und − oder dem Mausrad und ziehe die Karte zum Verschieben. Ein
Punkt folgt dem Diagrammcursor. Wähle bei aktiver Distanzachse in
**Übersicht** eine Kurve, um den Kartenabschnitt zu vergrößern. Doppelklicke
oder drücke **Einpassen** für die gesamte Strecke.

#### 13.1.1. Runden einfärben

Wähle einen Wert unter **Färben nach**. Bis zur ersten Auswahl zeigt
die Karte eine einzelne Runde in ihrer eigenen Farbe. Bei zwei Runden
mit Streckenpositionen hebt sie hervor, wo du Zeit gewinnst oder verlierst.
Die Karte merkt sich deine Auswahl und greift auf **Runde** zurück, falls
den Dateien die benötigten Daten fehlen.

| Modus | Bedeutung |
| --- | --- |
| **Runde** | Jede Linie hat ihre Diagrammfarbe. Zoome in eine Kurve, um überlappende Linien zu unterscheiden. |
| **Zeitgewinn / -verlust** | Grün zeigt einen lokalen Gewinn, Rot einen Verlust und Grau ähnliches Tempo. Wähle eine andere Runde zum Vergleich mit der Referenz. Beide brauchen Streckenpositionen. |
| **Geschwindigkeit** | Dunkelblau bedeutet geringeres Tempo, hellere Töne höheres Tempo. Die Skala gilt in km/h. |
| **Gas / Bremse** | Grün beim Gasgeben, Rot beim Bremsen und Grau beim Rollenlassen. Die Intensität zeigt den Pedalweg. Bei gleichzeitiger Betätigung erscheint für diesen Abschnitt die stärkere Eingabe. |
| **Reifenzustand** | Für jeden Abschnitt zählt der kritischste Reifen mit Bodenkontakt. Grün bedeutet Gripreserve, Gelb Nähe zur Haftgrenze, Orange eine Überschreitung und Rot eine starke Überschreitung. Die [Live-Anzeige für Grip](#105-grip-an-jedem-rad-ablesen) verwendet für die Farbe den Füllstand jedes Reifens. Daher können sich die Farben unterscheiden. |

In den Datenmodi ist die hervorgehobene Runde farbig, die übrigen
erscheinen als dünne graue Linien. Die Änderung des Zeitabstands wird
über etwa 40 m geglättet und in Sekunden pro 100 m angezeigt. Bleibt
sie 50 m lang bei `+0.30 s/100 m`, verlierst du in diesem Abschnitt
etwa 0,15 s. Du kannst Grün sehen, obwohl du im kumulierten Delta
noch zurückliegst.

#### 13.1.2. Ebenen und Kalibrierung

**Ebenen** merkt sich die gewünschten Ergänzungen. Nicht verfügbare
Optionen erscheinen grau. Studio sucht im Datenordner der Anwendung
nach optionalen Dateien (Abschnitt 16).

- **Luftbild** zeigt das kalibrierte Bild standardmäßig mit 35 %
  Deckkraft unter deinen Runden. Studio bringt für jede LFS-Umgebung eines
  mit. Passe die Stärke mit **Deckkraft** an. Öffne bei fehlerhafter
  Ausrichtung **Karte kalibrieren…**. Du kannst das Bild in Metern
  verschieben, den Maßstab ändern und **Bild vertikal spiegeln** aktivieren.
  Die Vorschau folgt deinen Änderungen. Speichern übernimmt die Kalibrierung
  für diese Umgebung. Die aufgezeichneten Rundenkoordinaten bleiben
  unverändert.
- **Streckenränder** zeigt beide Fahrbahnränder und vorhandene Boxengassen.
  Analyse, Beobachter und Overlay teilen sich die Fahrbahngeometrie für
  95 Streckenvarianten. Die Breite kann sich entlang der Runde ändern.
  Die Referenzlinie kann einem Rand näher sein als dem anderen. Die
  Begrenzungen dienen zur Orientierung. Sie zeigen keine exakten Kerb-
  oder Kollisionsgrenzen. In der Analyse hat eine passende lokale
  Streckendatei Vorrang vor den mitgelieferten Rändern. Lege zum Beispiel
  für Blackwood GP eine Kopie von `BL1.pth` im Unterordner `smx` deines
  Datenordners ab.
- **Kurvennummern** zählt die Kurven ab der Ziellinie. Die Nummern stehen
  außen an den Kurven und im **Höhenprofil**. Kleine Richtungsänderungen
  können ohne Nummer bleiben.
- **Ziellinie und Sektoren** zeigt Ziel und Fahrtrichtung weiß und alle
  verfügbaren Zwischenzeitlinien hellgrau. Fehlen einer Aufnahme
  Zwischenzeiten, kann die Karte die Kontrollpunkte einer passenden
  Streckenvariante verwenden, ohne Rundenzeiten zu ändern. Live-Karten
  verwenden die von InSim gemeldeten Kontrollpunkte der Sitzung.
- **Theoretische Linie** ist anfangs ausgeschaltet. Sie verwendet die
  mitgelieferten Tabellen der Variante. Sie dient zur Orientierung und
  kann die schnellste Runde für dein Fahrzeug nicht vorhersagen. Das
  Einschalten lässt den Zeitvergleich aufgezeichneter Runden unverändert.

#### 13.1.3. Einen Vergleich abspielen

Die Leiste unter der Karte spielt die Referenzrunde ab. Punkte auf den
übrigen Runden folgen dem Zeitverlauf der jeweiligen Aufnahme. Haben
alle Runden eine gemeinsame Streckenposition, werden sie an der ersten
gemeinsamen Position synchronisiert. Sonst beginnt jede am Dateianfang.

- Spiele die Runde ab, pausiere oder ziehe den Schieberegler, um eine
  Stelle zu untersuchen. Der Diagrammcursor folgt der Referenz entsprechend
  der aktiven Achse.
- Die Geschwindigkeit lässt sich von 0,25× bis 8× einstellen. Aktiviere
  **Schleife** für einen Neustart am Rundenende.
- Ein Sprung zum Anfang oder Ende pausiert die Wiedergabe. Stoppen blendet
  den Cursor aus. Eine andere Auswahl setzt die Wiedergabe zurück.

### 13.2. Höhenprofil

**Höhenprofil** trägt die Höhe in Metern über der Rundenposition auf.
Es zeichnet ein einzelnes Streckenprofil. Fehlt die Streckengeometrie,
verwendet es nach Möglichkeit eine Runde mit Höhen- und Positionsdaten.
Ein Punkt zeigt die Position des Diagrammcursors.

- Die Zahlen oben kennzeichnen die Kurven auf der Karte. Gestrichelte
  Linien markieren das Ziel, gepunktete Linien die Zwischenzeiten.
- Orange Dreiecke markieren unübersichtliche Kuppen, an denen laut Profil
  weniger als 60 m Straße einsehbar sind. Diese Schätzung beruht auf der
  Streckengeometrie.
- Zoome mit dem Mausrad und ziehe zum Verschieben. Ein Doppelklick stellt
  das vollständige Profil wieder her.

Lege für die Geländedarstellung das `.smx`-Netz der Umgebung im Unterordner
`smx` deines Datenordners ab (Abschnitt 16). Bei passender Geometrie und
passendem Netz zeigt ein graues Band die Geländehöhen im Umkreis von 25 m
um die Strecke. Der Farbstreifen unterscheidet Asphalt, Kerb, Auslaufzone
und Gras. Die rechte Achse zeigt die Querneigung in Grad. Das Höhenprofil
funktioniert auch ohne Netz.

[Zurück zum Inhalt](#inhalt)

## 14. Menüs und Import aus Wiederholungen

### 14.1. Datei

- **Arbeitsbereich öffnen…** (<kbd>Ctrl</kbd>+<kbd>O</kbd>) wechselt den
  Ordner zum Lesen und Aufnehmen von Runden.
- **Rundenordner…** zeigt die
  [Ordner, in denen Runden gespeichert werden](#44-runden-in-ordnern-ablegen).
- **Aufnahmen aktualisieren** (<kbd>F5</kbd>) sucht erneut nach Dateien.
- **Rundencache leeren** entfernt zwischengespeicherte Berechnungen und
  meldet den freigegebenen Speicherplatz. Die ursprünglichen CSV-Dateien
  bleiben erhalten. Das erste Öffnen jeder Runde kann länger dauern, weil
  Studio die Kanäle neu berechnet.
- **RAF importieren…** konvertiert eine Runde aus einer Wiederholung.
- **Beenden** (<kbd>Ctrl</kbd>+<kbd>Q</kbd>) schließt Studio.

So importierst du eine Runde aus einer LFS-Wiederholung.

1. Spiele die Wiederholung ab. Drücke in der Runde vor der gewünschten
   Runde in LFS <kbd>Esc</kbd> und wähle „Output lap data“. Lass die
   nächste Runde von Ziellinie zu Ziellinie durchlaufen.
2. Kopiere die RAF-Datei aus `data\raf` in einen Ordner außerhalb von LFS.
   Bewahre die Originaldatei auf.
3. Wähle unter **Datei → RAF importieren…** deine Kopie. Mit **Abbrechen**
   stoppst du die Konvertierung. Studio speichert die Runde im Ordner ihrer
   Strecke und ihres Fahrzeugs und kennzeichnet sie als **Import**.

Bei RAF-Runden fehlen unter anderem Angaben zu Kraftstoff, Temperaturen,
Kontrollleuchten, Lenkmoment und Reifenschlupf. Eine Lücke im Diagramm
bedeutet, dass die Datei keinen Messwert liefert. Sie steht nicht für null.

### 14.2. Ansicht

**Vollbild** (<kbd>F11</kbd>) lässt Studio den ganzen Bildschirm füllen,
dieselbe Taste stellt das Fenster wieder her. **Runden wählen** öffnet die
Rundenliste wie die Schaltfläche in der oberen Leiste. Blende einzelne
Fensterbereiche über die entsprechenden Einträge ein oder aus. **Anordnung
zurücksetzen** stellt die ursprüngliche Anordnung wieder her. **Sprache**
wechselt die Sprache beim Neustart. **Ingenieur-Schaltfläche** blendet den
Zugang zu [deinem eigenen Assistenten](#20-dein-eigener-assistent) ein oder
aus.

### 14.3. Personalisierung

Unter **Personalisierung → Design** stehen dreizehn Designs zur Auswahl.
Voreingestellt ist **LFS Race Engineer**. Du kannst auch **Polarlicht**,
**90er-Jahre**, **Formelwagen**, **Rallye**, **Smaragd**, **Neon**,
**Graphit**, **Carbon**, **Blaupause**, **Hochspannung**, **CESAV** oder
**LFS** wählen. **LFS** trägt das Schwarz, Blau und Gold des Spiellogos und
die Buchstaben des Overlays. Bei jedem Design kannst du zwischen **Dunkel**
und **Hell** wechseln. Studio übernimmt deine Auswahl sofort und speichert
sie.

Die Beobachterseite übernimmt das Design und den hellen oder dunklen Modus
von Studio, ohne dass du die Seite neu laden musst, und zeigt in ihrer
Kopfzeile das Bild der Menüleiste. Karten und Video werden ohne Filter
angezeigt.

Mit **Eigenes Design** wählst du deine eigenen Farben und Schriftarten.
Wähle unter **Personalisierung → Design** den Eintrag
**Eigenes Design bearbeiten…**, lege unter **Basiert auf** das
Ausgangsdesign fest und stelle Hintergrund, Paneele, Menüleiste, Akzent und
die drei Textfarben sowie die Schriftarten für Überschriften, Text und
Zahlen ein. Studio zeigt jede Änderung sofort und warnt dich, wenn ein Text
zu wenig Kontrast hat. Farben mit Bedeutung, etwa für schnellere und
langsamere Zeiten oder Warnungen, behalten ihren Farbton und passen nur ihre
Helligkeit an. **Von diesem Design neu beginnen** stellt die Farben und
Schriftarten des gewählten Designs wieder her. Mit
**Design-Datei speichern…** und **Design-Datei öffnen…** kannst du ein
Design weitergeben. Die Datei enthält nur Farben und Schriftnamen. Die dreizehn
mitgelieferten Designs bleiben verfügbar. Wenn du eines davon wählst oder
zwischen **Dunkel** und **Hell** wechselst, bleibt dein eigenes Design für
später gespeichert. Die Beobachterseite übernimmt auch dein eigenes Design.

Klicke unter **Eigenes Bild** auf **Bild auswählen…**, um dein Bild in
der Menüleiste anzuzeigen. Verwende eine PNG-, JPG- oder WebP-Datei mit
höchstens 8 MB und 25 Megapixeln. Studio speichert eine verkleinerte Kopie
in deinem lokalen Profil. Das Bild bleibt beim Wechsel des Designs erhalten.
Mit **Kein Bild** blendest du es aus. Mit **Live for Speed** stellst du
das ursprüngliche Logo wieder her. Die Kopfzeile der Beobachterseite zeigt
dasselbe Bild. Jeder, der die Seite öffnen kann, sieht es, auch
Internetgäste.

Unter Windows spielt Studio beim Start einen kurzen Ton ab.
Du kannst ihn unter **Personalisierung → Startton** ausschalten.

### 14.4. LFS konfigurieren…

Mit **LFS konfigurieren…** neben **Personalisierung** prüfst du die
InSim-Verbindung und kopierst den Chatbefehl. Wähle **Fahrer / Ingenieur**
für die Einstellungen in `cfg.txt` oder **Zuschauer** für die reine Zeitnahme.
Siehe [LFS verbinden](#2-lfs-verbinden).

**Aufnahmeeinstellungen…** öffnet die [Optionen für Aufnahme und Weiterleitung](#9-eine-sitzung-aufnehmen).

### 14.5. Hilfe

- **Kanalübersicht…** (<kbd>F1</kbd>) beschreibt Signale, Einheiten und
  Auswertung.
- **Benutzerhandbuch…** (<kbd>Shift</kbd>+<kbd>F1</kbd>) öffnet dieses Handbuch.
- **Deinen Ingenieur fragen…** öffnet die Sprechblase [deines eigenen
  Assistenten](#20-dein-eigener-assistent).
- **Über** zeigt die Version und verfügbare Build-Details an, außerdem die
  Bitcoin- und Ethereum-Adressen, um das Projekt zu unterstützen.

[Zurück zum Inhalt](#inhalt)

## 15. Fahrzeugdaten

Einige Kanäle wie Lastverlagerung, Reibwertausnutzung und Balance benötigen
Fahrzeugdaten. Dazu gehören die Masse mit Fahrer, Radstand, Spurweiten,
Schwerpunkthöhe, Gewichtsverteilung, angetriebene Räder und Reifengrip.
Diagramme der direkt von LFS gesendeten Werte, Rundenvergleich und
Sektoren sind davon unabhängig.

Studio berücksichtigt diese vier Quellen der Reihe nach. Jede Quelle
ersetzt nur die Werte, die sie selbst liefert.

1. Die integrierte Tabelle mit den 20 LFS-Fahrzeugen. Die Masse entspricht
   der auf lfs.net veröffentlichten Masse zuzüglich 70 kg für den Fahrer.
   Geometrie und Grip sind Schätzungen.
2. Eine Kopie von `CAR_info.bin`. Drücke in der LFS-Garage <kbd>O</kbd>,
   um die Fahrzeugdaten zu exportieren. Kopiere die Datei aus dem
   Spielordner `data` nach `%LOCALAPPDATA%\LFS Race Engineer\car_info`.
   Lege den Zielordner bei Bedarf an und behalte den ursprünglichen
   Dateinamen bei.
3. Deine eigene Datei `cars.json` im Datenordner (Abschnitt 16), in der
   du die gewünschten Werte für ein Fahrzeug vorgibst.
4. Eine Kalibrierung misst die Masse und die Gewichtsverteilung bei
   stehendem Fahrzeug auf der Strecke und speichert das Ergebnis in
   `cars.json`. Du startest sie über die Kommandozeile
   (`lfs-telemetry calibrate`). Die README des Projekts beschreibt den
   Ablauf. Diesen Befehl bringt die Installation aus dem Quellcode mit,
   nicht der Windows-Installer.

Für ein unbekanntes Fahrzeug, etwa einen Mod, verwendet Studio als
Ausgangswerte die Daten eines typischen Einsitzers. Auch nach dem Import
oder der Kalibrierung gelten diese Annahmen weiter für alle Werte, die
keine der anderen Quellen liefert.

Prüfe bei einem unbekannten Fahrzeug zuerst gemessene Kanäle wie
Geschwindigkeit und Bremsbetätigung. Betrachte Lastverlagerung und
Reibwertausnutzung als Schätzungen, bis du die Fahrzeugdaten geprüft hast.

[Zurück zum Inhalt](#inhalt)

## 16. Dateien und Sicherungen

Studio legt die Aufnahmen im Arbeitsbereich ab, in
[Ordnern nach Strecke, Fahrzeug und Stint](#44-runden-in-ordnern-ablegen).
Die Vorgabe ist `Documents\LFS Race Engineer`. Für Diagramme im PNG- oder
CSV-Format wählst du den Speicherort beim Export. Bewahre die ursprünglichen
Aufnahme-CSVs auf, um eine vollständige Runde erneut auszuwerten oder
weiterzugeben.

Füge unter Windows `%LOCALAPPDATA%\LFS Race Engineer` in die Adressleiste
des Datei-Explorers ein, um deine Einstellungen zu finden.

| Inhalt | Speicherort in diesem Ordner |
| --- | --- |
| Einstellungen für Fenster, Sprache, Design, Aufnahme und Overlay | `settings.ini` |
| verkleinerte Kopie des eigenen Bildes für die Menüleiste, falls vorhanden | `studio-header.png` |
| letzte Änderung an OutSim und OutGauge je Installation zum Rückgängigmachen | `telemetry-*.json` |
| Die letzten fünf Fassungen jedes von Studio geänderten Profils von Crew Chief | `crew-chief` |
| Gespeicherte Telemetrieansichten | `workbooks` |
| Eigene Fahrzeugdaten und Kalibrierungen | `cars.json` |
| Kopien der von LFS exportierten Fahrzeugdaten | `car_info` |
| Optionale Streckendateien und Geländenetze | `smx` |
| Alter Datenordner, von der Karte nicht mehr verwendet | `knw` |
| Positionierung eines Streckenbildes | `track_overlays.json` |
| Rundencache (kann gefahrlos gelöscht werden) | `cache` |
| Was Studio mit [deinem Assistenten](#203-gut-zu-wissen) teilt, einschließlich der letzten Sitzungen | `assistant` |
| Protokoll | `logs\studio.log` |
| Diagnose unerwarteter Programmabbrüche, sofern verfügbar | `logs\studio-crash.log` |
| Protokoll der Verbindung deines Assistenten | `logs\assistant.log` |
| Optionale eigene Streckenbilder und Tabellen für Ideallinien | `tracks` und `racing_lines` |

Stoppe vor einem Umzug die Aufnahme, schließe Studio und kopiere den
Arbeitsbereich und den Datenordner. Nimm andernorts gespeicherte Exporte
mit. Wenn sich der Aufnahmepfad ändert, öffne den neuen Ordner und wähle
die Referenzen, die auf den alten Pfad zeigten, erneut aus.

Gib bei einer Fehlermeldung die Version aus **Über**, die ungefähre
Uhrzeit und die Schritte bis zum Problem an. Teile nur den relevanten
Protokollausschnitt. Prüfe ihn vorher auf Namen, persönliche Pfade und
Netzwerkadressen.

[Zurück zum Inhalt](#inhalt)

## 17. Drei Praxisbeispiele

### 17.1. Zwei Runden in einer Kurve vergleichen

1. Filtere **Aufnahmen** nach Fahrzeug und Strecke. Klicke auf eine saubere
   fliegende Runde und markiere dann die Vergleichsrunde. Prüfe, welche
   Runde **(Ref.)** trägt.
2. Öffne **Übersicht**. Wähle eine Kurve mit verändertem Abstand und
   lokalisiere sie auf der [Karte](#13-streckenkarte-und-höhenprofil).
   Vergleiche Bremspunkt, Geschwindigkeit am Scheitelpunkt und den Zeitpunkt,
   zu dem du wieder Vollgas gibst.
3. Lies die Änderung des Abstands über die Kurve ab. Bei 0,30 s Rückstand
   am Eingang und 0,10 s am Ausgang hast du im Abschnitt 0,20 s gewonnen.
   Prüfe auf der folgenden Geraden, wie sich das Ausgangstempo auswirkt.
4. Öffne **Bremsen**, **Motor** oder **Fahrbalance** für die ausgewählte
   Kurve. Vergleiche eine weitere saubere Runde, um zu sehen, ob sich
   das Muster wiederholt. Exportiere eine PNG-Datei zur Veranschaulichung
   oder eine CSV-Datei mit den angezeigten Werten.

### 17.2. Einen langen Stint auswerten

1. Wähle die einzelnen Rundendateien einer Fahrt. Lass die Sitzungsdatei
   weg und ermittle, welche Runden durch Stopps, Verkehr oder Unterbrechungen
   beeinflusst wurden.
2. Verfolge in **Stint** die Rundenzeiten sowie Kraftstoff- und Reifentrends.
   Vergleiche möglichst Runden mit ähnlichem Tankstand. Unter **Sektoren**
   siehst du, wo sich die Konstanz geändert hat.
3. Prüfe **Reifen**, **Federung** und **Dämpfer** auf Unterschiede zwischen
   den Rädern. Für den Vergleich zweier bestimmter Runden in **Dämpfer**
   wähle diese beiden zuerst.
4. Fehlt auf den Analyseseiten ein Signal, öffne **Telemetriekanäle**,
   wähle **Leere Ansicht**, klicke auf das Diagramm und markiere die
   gewünschten Kanäle. Speichere die Ansicht für die nächste Fahrt.

### 17.3. Mit Live-Anzeigen fahren

1. Sieh dir in **Overlay** eine Ebene in der Vorschau an, aktiviere,
   platziere und sperre sie. Aktiviere die Freigabe unter **Beobachter**
   nur, wenn du die Seite verwenden möchtest.
2. Wähle für Live-Daten ohne CSV-Aufzeichnung **Nur Overlay (keine CSV-Aufnahme)**,
   bevor du **● AUFNEHMEN** drückst. Fahre los und prüfe, ob
   Geschwindigkeit und Gang reagieren. Deaktiviere die Option für eine
   Sitzung mit Aufzeichnung.
3. Drücke nach der Fahrt **■ STOPP**. Falls du die Beobachterseite
   freigegeben hast, beende die Freigabe in **Beobachter**. Prüfe vor
   der nächsten Fahrt den Aufnahmemodus.

[Zurück zum Inhalt](#inhalt)

## 18. Fehlerbehebung

| Symptom | Ursache | Abhilfe |
| --- | --- | --- |
| Die Leuchte bleibt gelborange | InSim ist in LFS aus oder der Port stimmt nicht | Drücke in LFS <kbd>T</kbd> und gib den Text neben der Leuchte ein (`/insim 29999`). Prüfe **InSim-Port** in **Aufnahmeeinstellungen…**. |
| Die Leuchte bleibt bei offenem LFS grau | Studio hat LFS nicht erkannt | Drücke in LFS <kbd>T</kbd> und gib den Befehl aus **LFS konfigurieren…** ein. |
| Die Leuchte ist rot, aber die Aufnahme bleibt leer | Das Fahrzeug hat sich noch nicht bewegt, du siehst es von außen oder LFS sendet keine OutSim- und OutGauge-Daten | Fahre in der Fahreransicht los. Bleibt die Aufnahme leer, lies das **Aufnahmeprotokoll** und prüfe bei geschlossenem LFS die Einträge in `cfg.txt` (Abschnitt 2.1). |
| Die Aufnahme endet sofort mit einem Portfehler | Eine andere Aufnahme oder ein anderes Programm belegt den Port | Schließe das andere Programm oder ändere den Port in **Aufnahmeeinstellungen…** und in LFS. |
| Einer Runde fehlen Radkanäle und die Darstellung über Distanz ist unmöglich | LFS sendet das einfache OutSim-Paket | Schließe LFS, prüfe, ob `cfg.txt` den Eintrag `OutSim Opts 1ff` enthält, und nimm eine neue Runde auf. |
| Änderungen an `cfg.txt` sind verschwunden | LFS hat die Datei beim Beenden neu geschrieben | Schließe LFS vor dem Bearbeiten und wiederhole Abschnitt 2.1. |
| Vorherige Einstellungen für OutSim und OutGauge wiederherstellen | Du möchtest eine Änderung rückgängig machen | Schließe LFS. Bei automatischer Einrichtung wähle denselben Ordner und bestätige **Rückgängig**. Bei manueller Bearbeitung stelle deine Sicherung wieder her. |
| **● AUFNEHMEN** scheitert sofort | Im Arbeitsbereich fehlen Schreibrechte | Wähle über **Datei → Arbeitsbereich öffnen…** einen anderen Ordner. |
| Die Overlay-Fenster erscheinen nicht über LFS | LFS läuft im exklusiven Vollbild | Siehe [Abschnitt 10.4](#104-lfs-im-vollbild). |
| Das Overlay zeigt **KEINE DATEN** | Die Aufnahme ist gestoppt oder es kommen keine Messwerte mehr an | Prüfe die [Verbindungsanzeige](#92-verbindungsanzeige) und das Protokoll. Drücke bei gestoppter Aufnahme **● AUFNEHMEN**. |
| Karten- oder Verkehrsebene zeigt **Streckenreferenz nicht verfügbar** | Studio erkennt diese Streckenvariante nicht | Prüfe den Streckencode. [Live-Karte](#108-live-karte-und-farben) und Verkehrsebene brauchen eine Referenz für diese Variante. |
| **Streckenposition nicht verfügbar** erscheint | Die Strecke ist bekannt, aber gültige Positionen fehlen | Prüfe InSim und stelle sicher, dass der Fahrer auf der Strecke ist. **Daten unvollständig** im Verkehr bedeutet, dass Positionen fehlen oder geschätzt sind. |
| Der Analysekarte fehlt das Bild oder die theoretische Linie | Die Ebene ist ausgeschaltet oder der Strecke fehlen die Daten: Eine offene Konfiguration wie BL1X hat keine theoretische Linie | Öffne **Ebenen** und setze das Häkchen. Die gefahrenen Runden werden weiter gezeichnet. |
| Das Höhenprofil meldet ausgeschaltetes Gelände | Das Netz fehlt oder ist unlesbar | Prüfe die `.smx`-Datei im Datenordner (Abschnitt 13.2). Das Höhenprofil funktioniert weiter. |
| Lastverlagerung oder Reibwertausnutzung wirken bei einem Mod falsch | Die Anwendung kennt das Fahrzeug nicht | Siehe Abschnitt 15. |
| Studio schließt sich nach einem Update beim Start | Die gespeicherte Fensteranordnung ist möglicherweise inkompatibel | Prüfe Version und [Protokolle](#16-dateien-und-sicherungen). Behalte `settings.ini` und deine Aufnahmen. |
| Windows fragt beim Start nach Netzwerkzugriff | Der Beobachter setzt möglicherweise eine Freigabe fort | Prüfe den Modus im [Beobachter](#12-der-tab-beobachter). Beim Auswerten gespeicherter Runden kannst du die Freigabe ausschalten. |
| Der Ordner wirkt leer | Ein Filter verbirgt Dateien, die Suche läuft oder der falsche Ordner ist offen | Lösche den Filter, prüfe den Pfad in **Aufnahmen** und drücke <kbd>F5</kbd>. Wähle einen Ordner mit Aufnahmedateien statt eines Diagrammexports. |
| Der Vergleich verwendet eine andere Runde | Für Fahrzeug und Strecke ist eine Referenz festgelegt | Suche nach dem Stern in der Liste und prüfe die [Referenz](#4-runden-auswählen-und-eine-referenz-festlegen). |
| Die Rundenzahl unterscheidet sich je nach Seite | Eine Referenz kann außerhalb der Auswahl liegen und manche Runden zählen nicht für Bestzeiten | Prüfe Häkchen, Dateitypen und Ladefortschritt. |
| Live-Daten erscheinen, aber CSV-Dateien fehlen | Der reine Overlay-Modus war aktiv | Stoppe die Aufnahme, deaktiviere **Nur Overlay (keine CSV-Aufnahme)** und starte neu. Frühere Runden wurden nicht aufgezeichnet. |
| Die Leuchten der Ebene **Flaggen** bleiben dunkel | Es wird keine Flagge gemeldet oder die InSim-Verbindung ist abgebrochen | Wähle die Ebene, um beide Leuchten in der Vorschau eingeschaltet zu sehen, und prüfe die [Verbindungsanzeige](#92-verbindungsanzeige). |
| Der Beobachter öffnet sich, aber die Daten bleiben stehen | Die Seite ist erreichbar, erhält jedoch keine neuen Zeitdaten | Prüfe die InSim-Verbindung. Prüfe bei laufender Aufnahme auch eingehende Messwerte. Kontrolliere auf einem anderen Bildschirm zusätzlich die angezeigte Adresse und den Port. |
| Sektordifferenzen fehlen | Eine Sektorzeit fehlt oder die Runden passen nicht zusammen | Prüfe die [Sitzungsreferenz](#124-sektoren-live-vergleichen). Warte im Rennen, bis beide Fahrzeuge auf derselben Runde dieselbe Zwischenzeit passiert haben. |
| Durchschnittstempo und Grip-Trend sind verschwunden | Boxenbesuch, Fahrerwechsel oder Datenlücke haben die Folge unterbrochen | Prüfe die [Fahreranzeige](#123-bereich-des-beobachteten-fahrers). Der Durchschnitt braucht drei aufeinanderfolgende gezeitete Runden, der Trend vier ganze Runden in Folge. Nach einem Fahrerwechsel beginnen die Linien der Reifen neu. |
| Die Zeitnahme funktioniert, aber das Video fehlt | Das Video hat eine eigene Verbindung | Gib im LAN den [Videocode](#live-video-teilen) von Studio im Player ein. Wähle bei einer [Interneteinladung](#freigabe-über-das-internet) mit Video **Live ansehen**. Halte das LFS-Fenster geöffnet und sichtbar. |
| Der Code wird abgelehnt | Er ist abgelaufen oder gehört zur anderen Verbindungsart | Der lokale Videocode wird im Player eingegeben. Bei Internetzugriff gibt der Gastgeber den Code des Gastes in Studio ein. Fordere nach Ablauf der Frist einen neuen Code an. |
| Die Karte folgt einem anderen Auto als das Video | Karte und LFS-Kamera sind unabhängig | Mit **Auf Karte folgen** änderst du nur deine Karte. Wählst du in **Regie** einen anderen Fahrer, sehen das alle Zuschauer des Videos. |
| **Nächster Stopp** fehlt | Die Freigabe fehlt oder das Auto kann gerade keine Anweisungen annehmen | Prüfe in Studio [Boxenfreigabe und aktiven Fahrer](#nächster-stopp-f12). Warte nach einem Fahrerwechsel, bis der lokale Fahrer mit demselben Auto wieder auf der Strecke ist. |
| **Strecke** zeigt eine Mauer, einen Zaun oder einen Baum | Studio platziert diese Kameras anhand des Streckenverlaufs und kann nicht wissen, was neben der Strecke steht | Drücke **Diese Kamera auslassen**, solange diese Kamera auf Sendung ist. Ihre Nachbarn decken ihren Abschnitt ab, und **Alle wieder nutzen** holt sie zurück. |
| **Strecke** ist ausgegraut | Die Strecke hat keine Streckentabelle: offene Konfiguration oder sehr kurze Runde | Nutze **Front**, **Seite** oder **Bodennah**, die keinen Streckenverlauf brauchen. |
| Im **Monitor** fehlt die Schaltfläche **Einblendungen** | Einblendungen liegen über dem Video, und die Seite des Ingenieurs hat keine | Starte das Video im Zuschauermodus; die Schaltfläche erscheint mit dem Bild. |
| Dein Assistent sieht deine Runden nicht | Er hat seine Einstellungen nicht neu gelesen oder keine Erlaubnis | Beende ihn ganz, öffne ihn wieder und beginne eine neue Unterhaltung. Die [Sprechblase des Ingenieurs](#201-verbinden) sagt, was noch fehlt. |

[Zurück zum Inhalt](#inhalt)

## 19. Ergebnisse einordnen

- Ein Delta misst Zeitgewinn oder -verlust gegenüber einer bestimmten
  Referenzrunde. Reifenzustand, Kraftstoff, Verkehr und gefahrene Linie
  können das Ergebnis verändern. Prüfe vor einem Fazit mehrere saubere Runden.
- Die theoretische Bestzeit ist die Summe der schnellsten gültigen
  Sektorzeiten. Diese können aus verschiedenen Runden stammen. Nutze sie,
  um mögliche Zeitgewinne zu finden. Prüfe, ob der schnelle Ausgang aus
  einem Sektor auch eine gute Einfahrt in den nächsten zulässt.
- Automatisierte Verbindungs- und VR-Tests simulieren LFS und SteamVR.
  Die Ergebnisse auf deinem Rechner hängen auch von Headset, Treiber und
  Anzeigemodus ab. Siehe [VR-Spiegelung](#11-vr-spiegelung).
- Die Tests zum Einlesen der Fahrzeugdaten verwenden nachgebildete Dateien.
  Die Prüfung mit einer direkt aus LFS exportierten `CAR_info.bin` steht noch aus.
- Die gestrichelte theoretische Linie nimmt die sanftesten Kurven, die mit dem
  ganzen Auto auf die Fahrbahn passen. Vergleiche sie mit den durchgezogenen
  Linien deiner Aufnahmen. Die beste Linie für dein Fahrzeug hängt auch von
  den Reifen, dem Verkehr und der nächsten Kurve ab.
- Die Streckenbilder sind die, die die Entwickler von LFS in ihrem Forum
  veröffentlichen. Sie gehören ihnen und fallen nicht unter die Lizenz dieser
  Anwendung.

[Zurück zum Inhalt](#inhalt)

## 20. Dein eigener Assistent

Wenn du auf diesem PC einen Assistenten wie ChatGPT oder Claude benutzt, kann
er deine Runden und Rennen lesen und sie mit dir durchgehen, wie es ein
Renningenieur tun würde. Du fragst ihn in seinem eigenen Fenster, schriftlich
oder per Sprache, und dort antwortet er mit deinen Zahlen. Er liest nur, wenn
du ihn etwas fragst.

### 20.1. Verbinden

1. Klicke unten rechts im Fenster auf die runde Schaltfläche mit dem
   Ingenieur oder wähle **Hilfe → Deinen Ingenieur fragen…**.
2. Die Sprechblase zeigt die Assistenten dieses PCs. Klicke neben deinem auf
   **Verbinden**. Studio trägt sich in die Einstellungen dieses Assistenten
   ein, legt eine Kopie der bisherigen daneben und ändert sonst nichts.
3. Erledige den Schritt, den die Sprechblase noch verlangt. Die meisten
   Assistenten lesen ihre Einstellungen nur beim Öffnen: Beende deinen ganz,
   auch per Rechtsklick auf das Symbol neben der Uhr, und öffne ihn wieder.

Studio verbindet ChatGPT, Claude, Claude Code, Antigravity, GitHub Copilot,
Grok Build, LM Studio Bionic und LM Studio. Die letzten beiden antworten mit
Modellen, die auf deinem PC laufen.

Für jeden anderen, der lokale MCP-Server nutzen kann, klicke neben **Ein
anderer Assistent** auf **So geht es** und kopiere dort die Einstellungen.
Manche nehmen auch das
[Plugin](https://github.com/fermga/LFS-Race-Engineer/tree/main/plugin) an,
das dasselbe tut. Ein Assistent, der auf einem dieser beiden Wege kommt, muss
dich erst um Erlaubnis bitten. Die Schaltfläche leuchtet gelborange und die
Sprechblase sagt, wer fragt: Klicke auf **Erlauben** oder **Nicht jetzt**.

Ein Assistent, den du im Browser öffnest, kann nicht lesen, was auf deinem PC
liegt. Dasselbe gilt für Windows-Apps, die keine lokalen Server annehmen,
etwa die von Gemini und Microsoft Copilot.

### 20.2. Fragen

Die Sprechblase sagt, was der Assistent gerade lesen kann: die Runde und die
Kurve auf dem Bildschirm, die laufende Sitzung oder alles, was du
aufgezeichnet hast. Sie bietet dafür drei häufige Fragen an, und du kannst
auch eine eigene schreiben und auf **Fragen** klicken. Der Assistent öffnet
sich mit der fertigen Frage, und du schickst sie ab. Lässt er sich so nicht
öffnen, wird die Frage zum Einfügen kopiert.

Die Sprechblase ist nur eine Abkürzung. Du kannst auch direkt im Assistenten
fragen, selbst wenn Studio geschlossen ist. Nutze beim Fahren die
Spracheingabe seiner App, wenn sie eine hat.

| Frag ihn nach | Was er liest |
| --- | --- |
| Einer Runde | Wo sie gegenüber einer anderen Zeit gewinnt und verliert, jede Kurve, Reifen, Bremsen, Dämpfer, Balance und jeden Kanal |
| Einem Stint | Tempo und Konstanz, Kraftstoff, Reifen und die Kurven, in denen du immer wieder Zeit verlierst |
| Allem, was du gefahren bist | Alles im Ordner deiner Runden, ob geöffnet oder nicht: Strecken, Autos, beste Runden und deine Fortschritte |
| Der laufenden Sitzung | Wertung, Abstände, Kraftstoff, Reifen, Stopps und was jedem Fahrer passiert ist, wenn Studio geöffnet und mit LFS verbunden ist |
| Früheren Sitzungen | Die Wertung der letzten, ihre Runden und was in ihnen passiert ist |
| Studio | Wie etwas geht, anhand dieses Handbuchs. Bitte ihn, dir eine Runde oder Kurve zu zeigen, und er öffnet sie in Studio |

Die ersten Male, wenn er etwas liest, fragt dich der Assistent vielleicht um
Erlaubnis. Willst du beim Fahren mit ihm sprechen, wähle dort, dass er nicht
mehr nachfragt.

### 20.3. Gut zu wissen

- Er liest, und ändern kann er nur, was Studio gerade anzeigt. Ein Setup,
  eine Runde oder eine Einstellung kann er nicht anfassen, und er kann auch
  keinen Stopp bestellen und nicht fahren.
- Was er liest, geht an den Anbieter dieses Assistenten, wie der Rest deiner
  Unterhaltung mit ihm. In einer Sitzung mit weiteren Fahrern gehören deren
  Namen dazu. Bei einem Modell, das auf deinem PC läuft, bleibt alles dort.
- Solange ein Assistent verbunden ist, hält Studio auf diesem PC fest, was in
  den Sitzungen geschieht, die du aufnimmst, mit den Namen ihrer Fahrer, damit
  du später danach fragen kannst. Es bewahrt die letzten neun auf, und
  **Trennen** löscht sie.
- Er kann sich irren. Lass dir die Zahlen hinter einer Antwort nennen und
  prüfe sie in den Diagrammen, bevor du deine Fahrweise oder dein Setup
  änderst.
- **Trennen** entzieht ihm sofort die Erlaubnis und entfernt Studio aus
  seinen Einstellungen. Mit **Assistent wechseln** gehst du zu einem anderen.
- Beim Aktualisieren von LFS Race Engineer beendet das Installationsprogramm
  die Verbindung, um die Dateien zu ersetzen. Öffne den Assistenten danach
  neu.
- Willst du die Schaltfläche nicht sehen, entferne das Häkchen bei **Ansicht
  → Ingenieur-Schaltfläche**. **Hilfe → Deinen Ingenieur fragen…** öffnet die
  Sprechblase weiterhin.

[Zurück zum Inhalt](#inhalt)
