"""Help dialog: general telemetry interpretation guide.

The goal is that someone who knows nothing about telemetry can read each
plot at a glance. The page has two kinds of text:

* What a channel measures and how to read it. This is **never written
  here**: every label, unit, description, sign convention and formula is
  taken from the channel registry (:mod:`lfs_telemetry.telemetry.channels`),
  in the language of the interface, so the help cannot drift from the
  tooltips or from what the code computes. That covers the introduction
  of each group, the table of every channel and the short list of key
  channels at the top.
* How the application is laid out (tabs, panels) and where LFS sends the
  data from. Those paragraphs are localised here. The numbers in them
  (the damper speed split, the ``cfg.txt``
  entries) are read from the constants the code uses.

Registry text is plain text and is escaped before it goes into the page:
unescaped, Qt's rich-text parser takes "<0.05 ∧ brake<0.05 ∧ ground
speed>" for a tag and silently drops it.
"""

from __future__ import annotations

import html
import re
from functools import partial

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from ...lfs_config import manual_instructions
from ...telemetry.channels import (
    ChannelInfo,
    channel_info,
    channels_by_group,
    group_help,
    localized_group,
)
from ...telemetry.constants import INSIM_DEFAULT_PORT, WHEEL_ORDER_CANON
from ...telemetry.damper_histogram import DEFAULT_LOW_SPEED_MPS
from .. import theme
from ..i18n import current_language, tr

_GROUP_ORDER: tuple[str, ...] = (
    "Driver",
    "Vehicle",
    "Engine",
    "Chassis",
    "Suspension",
    "Tyre",
    "Derived",
    "Track",
    "Aids",
    "Lap",
    "Context",
)

# Channels explained at the top of the guide, before the tables: the ones
# a first reading of a lap needs. A per-wheel channel stands for its four
# wheels. The text shown for each is the registry's.
_KEY_CHANNELS: tuple[str, ...] = (
    "throttle",
    "brake",
    "input_steer",
    "accel_long_mps2",
    "accel_lat_mps2",
    "beta_deg",
    "understeer_index",
    "friction_use_FL",
    "wheel_FL_slip_ratio",
    "wheel_FL_tan_slip_angle",
    "transfer_long_n_real",
    "transfer_lat_n_real",
    "ffb_load_ratio",
)

# Applied to the document (a widget style sheet does not reach it).
_DOCUMENT_CSS = (
    "h1 { margin-top: 14px; }"
    "h2 { margin-top: 18px; }"
    "h3 { margin-top: 12px; color: #d8d8d8; }"
    "table { border-collapse: collapse; margin-top: 6px; }"
    "td, th { padding: 4px 8px; border-bottom: 1px solid #333; }"
    "th { text-align: left; }"
    "code, pre { color: #c0c0c0; }"
)
# The colours above, and what a skin has in their place.
_SKIN_COLOURS = {"#d8d8d8": "ink", "#c0c0c0": "accent", "#333": "line"}


def _document_css(skin: theme.Skin) -> str:
    """The style sheet of the guide in the colours of ``skin``.

    All of them go in at once. One replacement after another rewrote a
    colour that had just been written: text of ``#333333`` was then taken
    for the line colour.
    """
    return re.sub(
        "|".join(re.escape(colour) for colour in _SKIN_COLOURS),
        lambda found: getattr(skin, _SKIN_COLOURS[found.group()]),
        _DOCUMENT_CSS,
    )


# ---------------------------------------------------------------------------
# Text about the application (the only prose this module owns).
# ``{low_speed}`` is the damper speed split in mm/s and ``{cfg_snippet}``
# the cfg.txt lines, both filled in from the code's constants.
# ---------------------------------------------------------------------------

_APP_GUIDE = """
<h2>Reading a lap in Studio</h2>
<ul>
  <li><b>Choose laps</b> opens the list with a click. Press Ctrl+L to
      search. Click a row for one lap, then tick boxes to add others.
      The first lap is your reference unless you fixed one for that
      car and track. Look for the star to identify a fixed reference.</li>
  <li><b>Analysis</b> opens the timing, driving and chassis pages. Select
      a corner in Summary and use the information icons to check how
      each figure is calculated. Compare brake and throttle with speed
      at the same place on the map.</li>
  <li><b>Telemetry channels</b> lets you build a view. Click a chart,
      then tick channels in the Channels panel. The blue outline marks
      the active chart. A preset such as Friction circle or Load transfer
      fills one chart. Saving a view keeps all its tabs and charts.</li>
  <li><b>Distance</b> aligns laps by position. <b>Time</b> helps you read
      short events such as a shift. On a distance chart the time delta
      is cumulative. A rise means losing time. A fall from +0.30 to
      +0.10 s means you gained 0.20 s and are still 0.10 s behind.</li>
  <li><b>Sectors</b> combines the best eligible splits into a theoretical
      lap. <b>Stint</b> shows how pace, fuel, tyres and loads change across
      a run. Tick a fixed reference if you want it included here.</li>
  <li><b>Dampers</b> compares the first two selected laps. The threshold
      between low and high damper speeds defaults to {low_speed} mm/s.
      Look at the same wheel on comparable laps. A kerb or a change of
      line can alter a histogram even with the same suspension.</li>
  <li><b>Capture</b> starts the live feed. In overlay-only mode, no CSV
      files are saved. The live delta compares your current lap with the
      best lap in this capture.</li>
  <li><b>Observer</b> opens a session in a browser. Use <b>Spectator</b>
      for public timing in a live session or multiplayer replay. Use
      <b>Race engineer</b> to share your own live telemetry during capture.</li>
</ul>
<p>Use PNG for a picture and chart CSV for rounded readings in display
units. Keep the original lap CSV to reopen the recording. The user manual
(Shift+F1) explains each page and its export controls.</p>
"""

_APP_GUIDE_ES = """
<h2>Leer una vuelta en Studio</h2>
<ul>
  <li><b>Elegir vueltas</b> abre la lista con un clic. Pulsa Ctrl+L para
      buscar. Pulsa una fila para ver una vuelta y marca casillas para
      añadir otras. La primera sirve de referencia salvo que hayas fijado
      una para ese coche y circuito. La estrella señala la referencia fija.</li>
  <li><b>Análisis</b> reúne los tiempos, la conducción y el chasis. Elige
      una curva en Resumen y pulsa los iconos de información para saber
      cómo se calcula cada dato. Compara freno, acelerador y velocidad
      en el mismo punto del mapa.</li>
  <li><b>Canales de telemetría</b> permite crear una vista. Selecciona una
      gráfica y marca las señales en el panel Canales. El borde azul señala
      la gráfica activa. Un preajuste como Círculo de fricción o Transferencia
      de carga rellena una gráfica. Al guardar la vista conservas todas las
      pestañas y gráficas.</li>
  <li><b>Distancia</b> alinea las vueltas por posición. <b>Tiempo</b> ayuda
      a leer sucesos breves, como un cambio de marcha. En una gráfica por
      distancia, la diferencia de tiempo es acumulada. Si sube, pierdes tiempo.
      Si baja de +0,30 a +0,10 s, has ganado 0,20 s y sigues 0,10 s por detrás.</li>
  <li><b>Sectores</b> combina los mejores parciales válidos en una vuelta
      teórica. <b>Tanda</b> muestra la evolución del ritmo, el combustible,
      los neumáticos y las cargas. Marca la referencia fija para incluirla
      en estas dos páginas.</li>
  <li><b>Amortiguadores</b> compara las dos primeras vueltas marcadas. El
      umbral inicial entre velocidad baja y alta del amortiguador es
      {low_speed} mm/s. Contrasta la misma rueda en vueltas comparables.
      Un piano o un cambio de trazada pueden alterar el histograma aunque
      la suspensión sea la misma.</li>
  <li><b>Capturar</b> inicia la recepción de datos en directo. En modo
      de solo overlay no se guardan archivos CSV. El delta en directo
      compara la vuelta actual con la mejor de esta captura.</li>
  <li><b>Observador</b> permite seguir la sesión en un navegador.
      Usa <b>Espectador</b> para ver los tiempos públicos en directo
      o en una repetición multijugador. Elige <b>Ingeniero de carrera</b>
      para compartir tu telemetría en directo durante la captura.</li>
</ul>
<p>Usa PNG para una imagen y el CSV de la gráfica para lecturas redondeadas
en las unidades de pantalla. Conserva el CSV original de la vuelta para
volver a abrirla. El manual (Mayús+F1) detalla cada página y sus opciones
de exportación.</p>
"""

_DATA_SOURCES = """
<h2>Where the data comes from</h2>
<p>For public timing, start with InSim. To record your own driving, set up all three.</p>
<ul>
  <li><b>InSim</b> reports lap and sector times, positions, flags and pit stops.</li>
  <li><b>OutGauge</b> supplies the speedometer reading, RPM, gear, pedal positions,
      fuel, turbo boost and dashboard lights.</li>
  <li><b>OutSim</b> reports position, velocity, acceleration and angular velocity
      in world coordinates (X east, Y north, Z up). It also reports heading, pitch,
      roll, pedal inputs, handbrake, steering and steering torque. Extended OutSim
      adds suspension travel, load, forces, slip, steering angle and the air
      temperature inside each tyre.</li>
</ul>
<p>On Windows, close LFS, open <b>{configure}</b> and select <b>{automatic}</b>. Click
<b>{choose}</b>, review the changes to <code>cfg.txt</code> and confirm with <b>{apply}</b>.
Then use <b>{start}</b> to launch the game.</p>
<p>For manual setup, select <b>{manual}</b>. With LFS closed, back up <code>cfg.txt</code> and
replace the OutSim and OutGauge lines with the ones for your ports. This example uses the
defaults.</p>
<pre>{cfg_snippet}</pre>
<p>On Windows, <b>{launcher}</b> uses Studio’s InSim port for live sessions and replays.
<b>{pedals}</b> and <b>{mirror}</b> start checked.
Studio applies the selected options available in <code>cfg.txt</code>
and restores them when LFS closes. Untick both to launch without reading
or writing <code>cfg.txt</code>.</p>
<p>When starting LFS manually, press T and enter <code>/insim {insim_port}</code>
in the chat. If you changed the InSim port in <b>{capture}</b>,
copy the updated command from <b>{configure}</b>.</p>
"""

_DATA_SOURCES_ES = """
<h2>De dónde vienen los datos</h2>
<p>Para consultar los tiempos públicos basta con InSim. Para grabar tus vueltas,
configura los tres servicios.</p>
<ul>
  <li><b>InSim</b> envía tiempos de vuelta y de sector, posiciones, banderas y paradas en boxes.</li>
  <li><b>OutGauge</b> transmite la lectura del velocímetro, las revoluciones,
      la marcha, la posición de los pedales, el combustible, la presión del
      turbo y los testigos del salpicadero.</li>
  <li><b>OutSim</b> envía posición, velocidad, aceleración y velocidad angular
      en los ejes del circuito (X hacia el este, Y hacia el norte y Z hacia arriba).
      También proporciona rumbo, cabeceo, balanceo, pedales, freno de mano,
      dirección y par en el volante. El modo ampliado añade, por rueda,
      recorrido de suspensión, carga, fuerzas, deslizamiento, ángulo de giro
      y temperatura del aire en el interior del neumático.</li>
</ul>
<p>En Windows, cierra LFS, abre <b>{configure}</b> y selecciona <b>{automatic}</b>. Pulsa
<b>{choose}</b>, revisa los cambios de <code>cfg.txt</code> y confirma con <b>{apply}</b>.
Después pulsa <b>{start}</b> para abrir el juego.</p>
<p>Si eliges <b>{manual}</b>, con LFS cerrado haz una copia de <code>cfg.txt</code> y sustituye
las líneas de OutSim y OutGauge por las de tus puertos. Este ejemplo usa los
predeterminados.</p>
<pre>{cfg_snippet}</pre>
<p>En Windows, <b>{launcher}</b> usa el puerto de InSim de Studio
en directo y en repeticiones. <b>{pedals}</b> y <b>{mirror}</b> vienen marcadas. Studio aplica las opciones
marcadas disponibles en <code>cfg.txt</code> y las restaura al cerrar LFS.
Desmarca ambas para iniciar el juego sin leer
ni escribir <code>cfg.txt</code>.</p>
<p>Si abres LFS manualmente, pulsa T y escribe <code>/insim {insim_port}</code>
en el chat. Si has cambiado el puerto de InSim en <b>{capture}</b>, copia el nuevo comando de <b>{configure}</b>.</p>
"""


_APP_GUIDE_FR = """
<h2>Lire un tour dans Studio</h2>
<ul>
  <li><b>Choisir les tours</b> ouvre la liste. Appuyez sur Ctrl+L pour chercher
      un tour. Cliquez sur une ligne, puis cochez les autres tours à comparer.
      Le premier sert de référence, sauf si vous en avez épinglé un pour cette
      voiture sur ce circuit. Une étoile indique la référence épinglée.</li>
  <li><b>Analyse</b> regroupe les pages de chronométrage, de pilotage et de
      châssis. Dans le résumé, choisissez un virage. Les icônes d’aide expliquent
      le calcul de chaque valeur. Comparez le freinage et l’accélération avec la
      vitesse au même endroit sur la carte.</li>
  <li><b>Canaux de télémétrie</b> permet de créer une vue. Cliquez sur un
      graphique et cochez des canaux dans le panneau des canaux. Le cadre bleu
      indique le graphique actif. Un préréglage comme le cercle d’adhérence ou
      le transfert de charge remplit un graphique. L’enregistrement de la vue
      conserve tous les onglets et graphiques.</li>
  <li><b>Distance</b> aligne les tours selon la position. <b>Temps</b> facilite
      la lecture d’événements brefs comme un changement de rapport. Sur un
      graphique en distance, l’écart de temps est cumulé. Quand il augmente,
      vous perdez du temps. S’il passe de +0,30 à +0,10 s, vous avez repris
      0,20 s et il reste 0,10 s de retard.</li>
  <li><b>Secteurs</b> assemble les meilleurs partiels admissibles en un tour
      théorique. <b>Relais</b> montre l’évolution du rythme, du carburant, des
      pneus et des charges. Cochez la référence épinglée pour l’inclure.</li>
  <li><b>Amortisseurs</b> compare les deux premiers tours sélectionnés. Par
      défaut, le seuil entre basses et hautes vitesses d’amortisseur est de
      {low_speed} mm/s. Étudiez la même roue sur des tours comparables. Un
      vibreur ou un changement de trajectoire peut modifier l’histogramme sans
      toucher à la suspension.</li>
  <li><b>Capture</b> lance la réception des données en direct. Le mode
      overlay seul n’enregistre aucun fichier CSV. Le delta en direct compare
      le tour en cours au meilleur tour de cette capture.</li>
  <li><b>Observateur</b> permet de suivre la session dans un navigateur.
      Utilisez <b>Spectateur</b> pour le chronométrage public en direct ou
      en replay multijoueur. Choisissez <b>Ingénieur de course</b> pour
      partager votre télémétrie en direct pendant la capture.</li>
</ul>
<p>Exportez en PNG pour obtenir une image ou en CSV pour obtenir les valeurs
arrondies dans les unités affichées. Conservez le CSV d’origine pour rouvrir
le tour. Le manuel (Maj+F1) décrit les pages et leurs options d’exportation.</p>
"""

_DATA_SOURCES_FR = """
<h2>Origine des données</h2>
<p>InSim suffit pour consulter les temps publics. Pour enregistrer vos tours,
configurez les trois services.</p>
<ul>
  <li><b>OutSim</b> fournit à haute fréquence les vecteurs de position, vitesse,
      accélération et vitesse angulaire dans le repère du monde (X vers l’est,
      Y vers le nord, Z vers le haut), le cap, le tangage et le roulis, les
      commandes du pilote (accélérateur, frein, embrayage, frein à main et
      direction) et le couple au volant. En mode étendu, il indique pour chaque roue le
      débattement de suspension, la charge, les forces, le glissement, l’angle
      de braquage et la température de l’air dans le pneu.</li>
  <li><b>OutGauge</b> transmet la vitesse au compteur, le régime moteur, le
      rapport, la position des pédales, le carburant, la pression du turbo et les voyants.</li>
  <li><b>InSim</b> signale les événements de la session, les temps au tour,
      les temps intermédiaires, les positions, les drapeaux et les arrêts aux stands.</li>
</ul>
<p>Sous Windows, fermez LFS, ouvrez <b>{configure}</b> et sélectionnez <b>{automatic}</b>.
Cliquez sur <b>{choose}</b>, vérifiez les modifications de <code>cfg.txt</code> et confirmez
avec <b>{apply}</b>. Utilisez ensuite <b>{start}</b> pour lancer le jeu.</p>
<p>En mode <b>{manual}</b>, fermez LFS, sauvegardez <code>cfg.txt</code> et remplacez les lignes
OutSim et OutGauge par celles de vos ports. Cet exemple utilise les ports par défaut.</p>
<pre>{cfg_snippet}</pre>
<p>Sous Windows, <b>{launcher}</b> utilise le port InSim de Studio pour
le direct et les replays. Les options <b>{pedals}</b> et <b>{mirror}</b>
sont cochées par défaut. Studio applique les options cochées
disponibles dans <code>cfg.txt</code> et les rétablit à la fermeture de LFS.
Décochez les deux pour lancer LFS sans lire ni écrire <code>cfg.txt</code>.</p>
<p>Si vous lancez LFS manuellement, appuyez sur T et saisissez
<code>/insim {insim_port}</code> dans le chat. Si vous avez modifié le port
InSim dans <b>{capture}</b>, copiez la nouvelle commande dans
<b>{configure}</b>.</p>
"""

_APP_GUIDE_DE = """
<h2>Eine Runde in Studio auswerten</h2>
<ul>
  <li><b>Runden wählen</b> öffnet die Liste. Mit Strg+L startest du die Suche.
      Klicke auf eine Zeile und wähle weitere Runden über die Kontrollkästchen
      aus. Die erste Runde dient als Referenz, sofern du für dieses Auto auf
      dieser Strecke keine andere festgelegt hast. Ein Stern kennzeichnet die
      feste Referenz.</li>
  <li><b>Analyse</b> öffnet die Seiten für Zeitnahme, Fahrtechnik und Fahrwerk.
      Wähle eine Kurve in der Übersicht aus. Die Infosymbole erklären die
      Berechnung der Werte. Vergleiche Brems- und Gaspedalstellung mit der
      Geschwindigkeit an derselben Stelle auf der Karte.</li>
  <li><b>Telemetriekanäle</b> lässt dich eine Ansicht zusammenstellen. Klicke auf
      ein Diagramm und wähle im Kanalbereich die gewünschten Kanäle aus. Ein
      blauer Rahmen markiert das aktive Diagramm. Eine Vorlage wie der Kammsche
      Kreis oder die Radlastverlagerung belegt ein Diagramm. Die gespeicherte
      Ansicht enthält alle Registerkarten und Diagramme.</li>
  <li><b>Distanz</b> richtet die Runden nach der Position aus. <b>Zeit</b>
      eignet sich für kurze Vorgänge wie einen Gangwechsel. Im Wegdiagramm
      ist die Zeitdifferenz kumuliert. Steigt sie, verlierst du Zeit. Sinkt
      sie von +0,30 auf +0,10 s, hast du 0,20 s aufgeholt und liegst noch
      0,10 s zurück.</li>
  <li><b>Sektoren</b> setzt die besten gültigen Zwischenzeiten zu einer
      theoretischen Runde zusammen. <b>Stint</b> zeigt den Verlauf von Tempo,
      Kraftstoff, Reifen und Lasten. Wähle die feste Referenz mit aus, wenn
      sie einbezogen werden soll.</li>
  <li><b>Dämpfer</b> vergleicht die ersten beiden ausgewählten Runden. Der
      Schwellenwert zwischen niedriger und hoher Dämpfergeschwindigkeit beträgt
      standardmäßig {low_speed} mm/s. Vergleiche dasselbe Rad auf ähnlichen
      Runden. Ein Randstein oder eine andere Linie kann das Histogramm auch
      bei unverändertem Fahrwerk beeinflussen.</li>
  <li><b>Aufnehmen</b> startet den Empfang der Live-Daten. Im reinen
      Overlay-Modus werden keine CSV-Dateien gespeichert. Das Live-Delta
      vergleicht die aktuelle Runde mit der besten Runde dieser Aufnahme.</li>
  <li>Im <b>Beobachter</b> verfolgst du die Sitzung im Browser.
      Als <b>Zuschauer</b> siehst du die öffentliche Zeitnahme live oder
      in einer Mehrspieler-Wiederholung. Mit <b>Renningenieur</b> teilst du
      während der Aufnahme deine eigene Live-Telemetrie.</li>
</ul>
<p>Wähle PNG für ein Bild und Diagramm-CSV für gerundete Werte in den angezeigten
Einheiten. Bewahre die ursprüngliche Runden-CSV zum erneuten Öffnen auf.
Das Handbuch (Umschalt+F1) erläutert alle Seiten und Exportfunktionen.</p>
"""

_DATA_SOURCES_DE = """
<h2>Herkunft der Daten</h2>
<p>Für die öffentliche Zeitnahme genügt InSim. Richte zum Aufzeichnen
deiner eigenen Runden alle drei Dienste ein.</p>
<ul>
  <li><b>OutSim</b> liefert in hoher Frequenz Position, Geschwindigkeit,
      Beschleunigung und Winkelgeschwindigkeit als Vektoren im Weltkoordinatensystem
      (X nach Osten, Y nach Norden, Z nach oben), außerdem Fahrtrichtung, Nick-
      und Wankwinkel, Fahrereingaben (Gas, Bremse, Kupplung, Handbremse,
      Lenkung) und Lenkmoment. Im erweiterten Modus kommen für jedes Rad Federweg, Last, Kräfte,
      Schlupf, Lenkwinkel und Lufttemperatur im Reifen hinzu.</li>
  <li><b>OutGauge</b> überträgt Tachowert, Drehzahl, Gang, Pedalstellungen,
      Kraftstoff, Ladedruck und Kontrollleuchten.</li>
  <li><b>InSim</b> meldet Runden- und Zwischenzeiten, Positionen, Flaggen und Boxenstopps.</li>
</ul>
<p>Schließe unter Windows LFS, öffne <b>{configure}</b> und wähle <b>{automatic}</b>. Klicke auf
<b>{choose}</b>, prüfe die Änderungen an <code>cfg.txt</code> und bestätige mit <b>{apply}</b>.
Öffne das Spiel dann mit <b>{start}</b>.</p>
<p>Bei <b>{manual}</b> schließt du LFS, sicherst <code>cfg.txt</code> und ersetzt die Zeilen für
OutSim und OutGauge durch die für deine Ports. Das Beispiel zeigt die Standardports.</p>
<pre>{cfg_snippet}</pre>
<p>Unter Windows nutzt „<b>{launcher}</b>“ den InSim-Port von Studio für Live-Sitzungen und
Wiederholungen. Die Optionen <b>{pedals}</b> und <b>{mirror}</b>
sind standardmäßig aktiviert. Studio wendet die ausgewählten
Optionen an, soweit sie in <code>cfg.txt</code> vorhanden sind, und stellt sie
beim Schließen von LFS wieder her. Deaktiviere beide Optionen, um LFS ohne
Lese- oder Schreibzugriff auf <code>cfg.txt</code> zu starten.</p>
<p>Beim manuellen Start von LFS drückst du T und gibst
<code>/insim {insim_port}</code> im Chat ein. Wenn du den InSim-Port in
<b>{capture}</b> geändert hast, kopiere den aktualisierten Befehl
unter <b>{configure}</b>.</p>
"""

_APP_GUIDE_IT = """
<h2>Leggere un giro in Studio</h2>
<ul>
  <li>Apri <b>Scegli giri</b> e premi Ctrl+L per cercare. Fai clic su una
      riga e spunta le caselle per aggiungere altri giri. Il primo è il
      riferimento, salvo che tu ne abbia fissato uno per questa auto e pista.
      La stella identifica il riferimento fisso.</li>
  <li>In <b>Analisi</b> scegli una curva nel Riepilogo. Le icone informative
      spiegano i calcoli. Confronta freno, acceleratore e velocità nello
      stesso punto della mappa.</li>
  <li>In <b>Canali di telemetria</b> fai clic su un grafico e spunta le voci
      nel pannello Canali. Il bordo blu indica il grafico attivo. Un modello
      come Cerchio di aderenza o Trasferimento di carico compila un grafico.
      Salvando la vista conservi tutte le schede e i grafici.</li>
  <li><b>Distanza</b> allinea i giri per posizione. <b>Tempo</b> è utile per
      eventi brevi come una cambiata. Il delta sulla distanza è cumulativo.
      Se sale, perdi tempo. Passando da +0,30 a +0,10 s hai recuperato
      0,20 s e hai ancora 0,10 s di ritardo.</li>
  <li><b>Settori</b> combina i migliori parziali validi in un giro teorico.
      <b>Stint</b> mostra l’andamento di passo, carburante, gomme e carichi.
      Spunta anche il riferimento fisso se vuoi includerlo.</li>
  <li><b>Ammortizzatori</b> confronta i primi due giri selezionati.
      La soglia iniziale tra movimenti lenti e veloci è {low_speed} mm/s.
      Confronta la stessa ruota su giri simili. Un cordolo o un cambio di
      traiettoria può modificare l’istogramma a parità di sospensioni.</li>
  <li><b>Registrazione</b> avvia i dati in diretta. In modalità solo overlay
      non vengono salvati CSV. Il delta confronta il giro in corso con il
      migliore della registrazione.</li>
  <li><b>Osservatore</b> apre la sessione nel browser. <b>Spettatore</b>
      mostra i tempi pubblici in diretta e nei replay multigiocatore.
      <b>Ingegnere di pista</b> condivide la tua telemetria durante la registrazione.</li>
</ul>
<p>Usa PNG per un’immagine e CSV per i valori arrotondati nelle unità mostrate.
Per riaprire un giro conserva il CSV originale. Il manuale (Maiusc+F1)
descrive le pagine e i comandi di esportazione.</p>
"""

_DATA_SOURCES_IT = """
<h2>Origine dei dati</h2>
<p>Per i tempi pubblici basta InSim. Per registrare i tuoi giri configura tutti e tre i servizi.</p>
<ul>
  <li><b>InSim</b> fornisce tempi sul giro e parziali, posizioni, bandiere e soste ai box.</li>
  <li><b>OutGauge</b> trasmette tachimetro, regime, marcia, pedali, carburante,
      pressione del turbo e spie del cruscotto.</li>
  <li><b>OutSim</b> trasmette posizione, velocità, accelerazione e velocità angolare
      in coordinate globali (X est, Y nord, Z in alto), orientamento, beccheggio,
      rollio, pedali, freno a mano, sterzo e coppia sterzante. La versione estesa
      aggiunge corsa sospensioni, carichi, forze, slittamento, angolo di sterzata
      e temperatura dell’aria in ogni pneumatico.</li>
</ul>
<p>Su Windows chiudi LFS, apri <b>{configure}</b> e seleziona <b>{automatic}</b>. Fai clic su
<b>{choose}</b>, verifica le modifiche a <code>cfg.txt</code> e conferma con <b>{apply}</b>. Poi
usa <b>{start}</b> per avviare il gioco.</p>
<p>Se scegli <b>{manual}</b>, chiudi LFS, salva una copia di <code>cfg.txt</code> e sostituisci
le righe OutSim e OutGauge con quelle delle tue porte. L’esempio usa le porte predefinite.</p>
<pre>{cfg_snippet}</pre>
<p>In Windows <b>{launcher}</b> usa la porta InSim di Studio per le sessioni
in diretta e i replay. <b>{pedals}</b> e <b>{mirror}</b> sono selezionate
inizialmente. Studio applica solo le opzioni selezionate presenti in
<code>cfg.txt</code> e le ripristina alla chiusura di LFS. Deselezionale
entrambe per avviare il gioco senza leggere né scrivere il file.</p>
<p>Se avvii LFS manualmente, premi T e inserisci <code>/insim {insim_port}</code>
nella chat. Se hai modificato la porta in <b>{capture}</b>, copia il comando
aggiornato da <b>{configure}</b>.</p>
"""

_APP_GUIDE_PT = """
<h2>Interpretar uma volta no Studio</h2>
<ul>
  <li>Abra <b>Escolher voltas</b> e prima Ctrl+L para pesquisar. Clique numa
      linha e marque caixas para adicionar voltas. A primeira é a referência,
      salvo se tiver fixado uma para este carro e circuito. A estrela identifica
      a referência fixa.</li>
  <li>Em <b>Análise</b>, escolha uma curva no Resumo. Os ícones de informação
      explicam os cálculos. Compare o travão, o acelerador e a velocidade
      no mesmo ponto do mapa.</li>
  <li>Em <b>Canais de telemetria</b>, clique num gráfico e marque os canais
      no painel Canais. A moldura azul indica o gráfico ativo. Uma predefinição
      como Círculo de aderência ou Transferência de carga preenche um gráfico.
      Guardar uma vista conserva todos os separadores e gráficos.</li>
  <li><b>Distância</b> alinha as voltas pela posição. <b>Tempo</b> ajuda a
      estudar eventos curtos como uma passagem de caixa. O delta por distância
      é acumulado. Uma subida indica perda de tempo. Ao descer de +0,30 para
      +0,10 s recuperou 0,20 s e continua 0,10 s atrás.</li>
  <li><b>Setores</b> combina os melhores parciais válidos numa volta teórica.
      <b>Série de voltas</b> mostra a evolução do ritmo, combustível, pneus e
      cargas. Para incluir uma referência fixa marque a respetiva caixa.</li>
  <li><b>Amortecedores</b> compara as duas primeiras voltas selecionadas.
      O limiar inicial entre movimentos lentos e rápidos é {low_speed} mm/s.
      Compare a mesma roda em voltas semelhantes. Passar num corretor ou mudar
      a trajetória pode alterar o histograma mesmo com a mesma suspensão.</li>
  <li><b>Captura</b> inicia os dados em direto. No modo só overlay não são
      guardados CSV. O delta compara a volta atual com a melhor da captura.</li>
  <li>O <b>Observador</b> abre a sessão no navegador. <b>Espectador</b> mostra
      tempos públicos em direto ou numa repetição multijogador. <b>Engenheiro de pista</b>
      permite partilhar a sua telemetria em direto durante a captura.</li>
</ul>
<p>Use PNG para uma imagem e CSV para valores arredondados nas unidades
apresentadas. Guarde o CSV original para voltar a abrir a volta. O manual
(Shift+F1) explica cada página e os comandos de exportação.</p>
"""

_DATA_SOURCES_PT = """
<h2>Origem dos dados</h2>
<p>Para ver os tempos públicos basta o InSim. Para gravar voltas configure os três serviços.</p>
<ul>
  <li><b>InSim</b> fornece tempos de volta e setores, posições, bandeiras e paragens nas boxes.</li>
  <li><b>OutGauge</b> fornece velocímetro, regime, mudança, pedais, combustível,
      pressão do turbo e luzes do painel.</li>
  <li><b>OutSim</b> fornece posição, velocidade, aceleração e velocidade angular
      nos eixos globais (X este, Y norte, Z para cima), orientação, cabeceio,
      rolamento, pedais, travão de mão, direção e binário de direção.
      O modo alargado acrescenta curso da suspensão, carga, forças, deslizamento,
      ângulo da roda e temperatura do ar em cada pneu.</li>
</ul>
<p>No Windows, feche o LFS, abra <b>{configure}</b> e selecione <b>{automatic}</b>. Clique em
<b>{choose}</b>, reveja as alterações a <code>cfg.txt</code> e confirme com <b>{apply}</b>.
Depois clique em <b>{start}</b> para abrir o jogo.</p>
<p>Se optar por <b>{manual}</b>, feche o LFS, faça uma cópia de <code>cfg.txt</code> e substitua
as linhas de OutSim e OutGauge pelas das suas portas. O exemplo mostra as portas
predefinidas.</p>
<pre>{cfg_snippet}</pre>
<p>No Windows, <b>{launcher}</b> usa a porta de InSim do Studio em direto e
em repetições. <b>{pedals}</b> e <b>{mirror}</b> vêm marcadas. O Studio aplica
as opções selecionadas presentes em <code>cfg.txt</code> e repõe os valores
originais ao fechar o LFS. Desmarque ambas para iniciar o jogo sem ler nem
escrever o ficheiro.</p>
<p>Se iniciar o LFS manualmente, prima T e escreva <code>/insim {insim_port}</code>
no chat. Se alterou a porta em <b>{capture}</b>, copie o comando atualizado
de <b>{configure}</b>.</p>
"""

_APP_GUIDE_RU = """
<h2>Как разобрать круг в Studio</h2>
<ul>
  <li>Нажмите <b>Выбрать круги</b>. Для поиска нажмите Ctrl+L. Щёлкните строку
      и отметьте другие круги флажками. Первый круг служит эталоном, если вы
      ещё не закрепили эталон для этой машины и трассы. Его обозначает звезда.</li>
  <li>В разделе <b>Анализ</b> выберите поворот на вкладке «Сводка». Значки
      справки поясняют расчёты. Сопоставьте тормоз, газ и скорость в одной
      и той же точке карты.</li>
  <li>В разделе <b>Каналы телеметрии</b> выберите график и отметьте каналы
      на панели «Каналы». Синяя рамка указывает активный график. Набор
      «Круг сцепления» или «Перераспределение нагрузки» заполнит один график.
      Сохранённое представление включает все вкладки и графики.</li>
  <li>Ось <b>Дистанция</b> совмещает круги по положению на трассе. Ось
      <b>Время</b> удобна для коротких событий, например переключений передач.
      На графике по дистанции разница во времени накапливается. Рост означает
      потерю времени. Снижение с +0,30 до +0,10 с означает, что вы отыграли
      0,20 с и всё ещё отстаёте на 0,10 с.</li>
  <li>На вкладке <b>Секторы</b> лучшие зачётные секторы образуют теоретический
      круг. <b>Стинт</b> показывает динамику темпа, топлива, шин и нагрузок.
      Чтобы включить закреплённый эталон, отметьте его флажком.</li>
  <li>На вкладке <b>Амортизаторы</b> сравниваются первые два выбранных круга.
      Порог между медленным и быстрым движением штока по умолчанию равен
      {low_speed} mm/s. Сравнивайте одно колесо на похожих кругах. Поребрик
      или смена траектории могут изменить гистограмму при той же подвеске.</li>
  <li><b>Запись</b> запускает приём данных. В режиме только оверлея файлы CSV
      не сохраняются. Дельта сравнивает текущий круг с лучшим за эту запись.</li>
  <li><b>Наблюдатель</b> открывает сессию в браузере. В режиме <b>Зритель</b>
      доступен общий хронометраж в прямом эфире и в сетевом повторе.
      Режим <b>Гоночный инженер</b> позволяет передавать свою телеметрию во время записи.</li>
</ul>
<p>Выберите PNG для изображения, CSV для округлённых значений в единицах
графика. Чтобы открыть круг снова, сохраните исходный CSV. Все страницы
и параметры экспорта описаны в руководстве (Shift+F1).</p>
"""

_DATA_SOURCES_RU = """
<h2>Источники данных</h2>
<p>Для общего хронометража достаточно InSim. Для записи своих кругов настройте все три службы.</p>
<ul>
  <li><b>InSim</b> передаёт время кругов и секторов, позиции, флаги и пит-стопы.</li>
  <li><b>OutGauge</b> передаёт показания спидометра, обороты, передачу, положение
      педалей, топливо, давление наддува и индикаторы приборной панели.</li>
  <li><b>OutSim</b> передаёт положение, скорость, ускорение и угловую скорость
      в мировых координатах (X на восток, Y на север, Z вверх), ориентацию,
      тангаж, крен, педали, ручной тормоз, угол поворота и момент на руле.
      Расширенный режим добавляет ход подвески, нагрузки, силы, скольжение,
      угол поворота колеса и температуру воздуха в каждой шине.</li>
</ul>
<p>В Windows закройте LFS, откройте <b>{configure}</b> и выберите режим <b>{automatic}</b>.
Нажмите <b>{choose}</b>, проверьте изменения в <code>cfg.txt</code> и нажмите <b>{apply}</b>.
Для запуска игры нажмите <b>{start}</b>.</p>
<p>В режиме <b>{manual}</b> закройте LFS, сделайте резервную копию <code>cfg.txt</code> и
замените строки OutSim и OutGauge строками для ваших портов. В примере указаны порты по
умолчанию.</p>
<pre>{cfg_snippet}</pre>
<p>В Windows команда <b>{launcher}</b> использует порт InSim из Studio для
прямых трансляций и повторов. По умолчанию выбраны <b>{pedals}</b> и
<b>{mirror}</b>. Studio меняет только выбранные параметры, имеющиеся в
<code>cfg.txt</code>, и восстанавливает их после закрытия LFS. Снимите оба
флажка, чтобы запустить игру без чтения и записи файла.</p>
<p>При ручном запуске LFS нажмите T и введите в чате <code>/insim {insim_port}</code>.
Если порт изменён в меню <b>{capture}</b>, скопируйте новую команду
из <b>{configure}</b>.</p>
"""

_APP_GUIDE_ZH = """
<h2>在 Studio 中分析单圈</h2>
<ul>
  <li>点击<b>选择圈次</b>打开列表，按 Ctrl+L 搜索。点击一行选中一圈，勾选复选框可添加其他圈次。
      默认以第一圈为参照。如果已为当前车辆和赛道固定参考圈，则使用带星标的那一圈。</li>
  <li>在<b>分析</b>的“总结”页选择弯道。点击信息图标查看计算方法。
      在地图的同一位置对比刹车、油门和车速。</li>
  <li>在<b>遥测通道</b>中点击图表，再到“通道”面板勾选所需通道。蓝框标出当前图表。
      “摩擦圆”“载荷转移”等预设只填充一张图表。保存视图会保留所有标签页和图表。</li>
  <li>选择<b>距离</b>可按赛道位置对齐各圈。选择<b>时间</b>便于查看换挡等短时动作。
      距离图上的时间差是累计值。曲线上升表示损失时间。
      从 +0.30 秒降到 +0.10 秒表示追回了 0.20 秒，仍落后 0.10 秒。</li>
  <li><b>计时段</b>将各段的最佳有效成绩组合为理论单圈。<b>连续圈</b>显示圈速、燃油、
      轮胎和载荷的变化。要包含固定参考圈，请一并勾选。</li>
  <li><b>减振器</b>比较最先选中的两圈。低速和高速运动的默认分界为 {low_speed} mm/s。
      请在条件相近的圈次中比较同一车轮。即使悬架相同，压路肩或改变线路也可能改变直方图。</li>
  <li>点击<b>采集</b>开始接收实时数据。仅使用叠加层时不会保存 CSV。
      实时时间差将当前圈与本次采集中的最佳圈进行比较。</li>
  <li><b>观察台</b>在浏览器中显示场次信息。使用<b>观众</b>模式查看现场或多人回放的公开计时。
      使用<b>比赛工程师</b>模式可在采集期间分享自己的实时遥测数据。</li>
</ul>
<p>选择 PNG 导出图片，或选择 CSV 导出按图表单位显示的舍入数值。
请保留原始单圈 CSV，以便重新打开记录。用户手册（Shift+F1）介绍各页面和导出功能。</p>
"""

_DATA_SOURCES_ZH = """
<h2>数据来源</h2>
<p>查看公开计时只需 InSim。要记录自己的驾驶数据，请配置以下三项服务。</p>
<ul>
  <li><b>InSim</b>提供圈速、分段用时、排名、旗号和进站信息。</li>
  <li><b>OutGauge</b>提供车速表读数、转速、挡位、踏板位置、燃油、增压压力和仪表指示灯状态。</li>
  <li><b>OutSim</b>提供世界坐标系中的位置、速度、加速度和角速度（X 向东，Y 向北，Z 向上），
      以及朝向、俯仰、侧倾、踏板、手刹、转向和转向力矩。扩展模式还提供悬架行程、
      载荷、作用力、滑移、车轮转角和各轮胎内部空气温度。</li>
</ul>
<p>在 Windows 上，关闭 LFS，打开<b>{configure}</b>并选择<b>{automatic}</b>。单击<b>{choose}</b>，检查对
<code>cfg.txt</code> 的更改并单击<b>{apply}</b>确认。再单击<b>{start}</b>打开游戏。</p>
<p>如果选择<b>{manual}</b>，请关闭 LFS，备份 <code>cfg.txt</code>，然后用与当前端口对应的配置行替换 OutSim 和 OutGauge
配置行。下例使用默认端口。</p>
<pre>{cfg_snippet}</pre>
<p>在 Windows 中，<b>{launcher}</b>会将 Studio 的 InSim 端口用于现场和回放。
<b>{pedals}</b>和<b>{mirror}</b>默认勾选。Studio 仅应用 <code>cfg.txt</code> 中已有且勾选的选项，
并在 LFS 关闭时恢复原值。取消这两项即可在不读写此文件的情况下启动游戏。</p>
<p>手动启动 LFS 时，按 T 在聊天框输入 <code>/insim {insim_port}</code>。
如果在<b>{capture}</b>中更改过端口，请从<b>{configure}</b>复制更新后的命令。</p>
"""

_APP_GUIDE_TR = """
<h2>Studio’da bir turu okuma</h2>
<ul>
  <li><b>Tur seç</b>, listeyi tek tıklamayla açar. Aramak için Ctrl+L tuşlarına basın.
      Tek bir tur için bir satıra tıklayın, ardından başka turlar eklemek için kutuları
      işaretleyin. O araç ve pist için bir referans sabitlemediyseniz ilk tur referansınız
      olur. Sabitlenmiş referansı tanımak için yıldız simgesine bakın.</li>
  <li><b>Analiz</b>; zamanlama, sürüş ve şasi sayfalarını açar. Özet sayfasında
      bir viraj seçin ve her değerin nasıl hesaplandığını görmek için bilgi
      simgelerini kullanın. Freni ve gazı, haritada aynı noktadaki hızla
      karşılaştırın.</li>
  <li><b>Telemetri kanalları</b>, bir görünüm oluşturmanızı sağlar. Bir grafiğe tıklayın,
      ardından Kanallar panelinde kanalları işaretleyin. Mavi çerçeve etkin grafiği
      gösterir. Sürtünme çemberi veya Yük transferi gibi bir ön ayar tek bir grafiği
      doldurur. Görünümü kaydettiğinizde tüm sekmeleri ve grafikleri saklanır.</li>
  <li><b>Mesafe</b>, turları konuma göre hizalar. <b>Zaman</b>, vites değişimi gibi kısa
      olayları okumanıza yardımcı olur. Mesafe grafiğinde zaman deltası kümülatiftir.
      Yükseliş, süre kaybettiğinizi gösterir. +0,30’dan +0,10 s’ye düşüş ise 0,20 s
      kazandığınız ve hâlâ 0,10 s arkada olduğunuz anlamına gelir.</li>
  <li><b>Sektörler</b>, en iyi geçerli ara zamanları teorik bir turda birleştirir. <b>Stint</b>;
      temponun, yakıtın, lastiklerin ve yüklerin bir stint boyunca nasıl değiştiğini gösterir.
      Sabitlenmiş bir referansın buraya dahil edilmesini istiyorsanız onu işaretleyin.</li>
  <li><b>Amortisörler</b>, seçili ilk iki turu karşılaştırır. Düşük ve yüksek amortisör
      hızları arasındaki eşik varsayılan olarak {low_speed} mm/s’dir. Benzer turlarda
      aynı tekerleğe bakın. Süspansiyon aynı olsa bile bir kerb veya yarış çizgisindeki
      bir değişiklik histogramı değiştirebilir.</li>
  <li><b>Kayıt</b>, canlı veri akışını başlatır. Yalnızca overlay modunda CSV
      dosyası kaydedilmez. Canlı delta, mevcut turunuzu bu kayıttaki en iyi
      turla karşılaştırır.</li>
  <li><b>Gözlemci</b>, bir seansı tarayıcıda açar. Canlı bir seansta veya çok oyunculu bir
      tekrarda herkese açık zamanlama için <b>Seyirci</b> modunu kullanın. Kayıt sırasında
      kendi canlı telemetrinizi paylaşmak için <b>Yarış mühendisi</b> modunu kullanın.</li>
</ul>
<p>Görüntü için PNG, ekranda gösterilen birimlerde yuvarlanmış değerler için grafik CSV’si
kullanın. Kaydı yeniden açabilmek için turun özgün CSV dosyasını saklayın. Kullanım kılavuzu
(Shift+F1) her sayfayı ve dışa aktarma kontrollerini açıklar.</p>
"""

_DATA_SOURCES_TR = """
<h2>Verilerin kaynağı</h2>
<p>Herkese açık zamanlama için InSim ile başlayın. Kendi sürüşünüzü kaydetmek için üçünü de ayarlayın.</p>
<ul>
  <li><b>InSim</b>; tur ve sektör zamanlarını, sıralamayı, bayrakları ve pit stopları bildirir.</li>
  <li><b>OutGauge</b>; hız göstergesi değerini, motor devrini, vitesi, pedal konumlarını,
      yakıtı, turbo basıncını ve gösterge paneli ışıklarını sağlar.</li>
  <li><b>OutSim</b>; konumu, hızı, ivmeyi ve açısal hızı dünya koordinatlarında
      (X doğu, Y kuzey, Z yukarı) bildirir. Ayrıca yön açısını, yunuslamayı, yalpayı,
      pedal girdilerini, el frenini, direksiyonu ve direksiyon torkunu da bildirir.
      Genişletilmiş OutSim; süspansiyon hareketini, yükü, kuvvetleri, kaymayı, direksiyon
      açısını ve her lastiğin içindeki hava sıcaklığını ekler.</li>
</ul>
<p>Windows’ta LFS’yi kapatın, <b>{configure}</b> öğesini açın ve <b>{automatic}</b> seçeneğini belirleyin.
<b>{choose}</b> düğmesine tıklayın, <code>cfg.txt</code> dosyasındaki değişiklikleri inceleyin ve
<b>{apply}</b> ile onaylayın. Ardından oyunu başlatmak için <b>{start}</b> düğmesini kullanın.</p>
<p>Manuel yapılandırma için <b>{manual}</b> seçeneğini belirleyin. LFS kapalıyken <code>cfg.txt</code>
dosyasını yedekleyin ve OutSim ile OutGauge satırlarını kendi portlarınıza ait satırlarla değiştirin.
Bu örnek varsayılan değerleri kullanır.</p>
<pre>{cfg_snippet}</pre>
<p>Windows’ta <b>{launcher}</b>, canlı seanslar ve tekrarlar için Studio’nun InSim portunu kullanır.
<b>{pedals}</b> ve <b>{mirror}</b> başlangıçta işaretlidir.
Studio, işaretli seçeneklerden <code>cfg.txt</code> dosyasında bulunanları uygular
ve LFS kapandığında bunları eski haline getirir. <code>cfg.txt</code> dosyasını okumadan
ve dosyaya yazmadan başlatmak için ikisinin de işaretini kaldırın.</p>
<p>LFS’yi elle başlattığınızda T tuşuna basın ve sohbete <code>/insim {insim_port}</code>
yazın. InSim portunu <b>{capture}</b> içinde değiştirdiyseniz
güncellenmiş komutu <b>{configure}</b> öğesinden kopyalayın.</p>
"""

_GUIDES = {
    "en": (_APP_GUIDE, _DATA_SOURCES),
    "es": (_APP_GUIDE_ES, _DATA_SOURCES_ES),
    "fr": (_APP_GUIDE_FR, _DATA_SOURCES_FR),
    "de": (_APP_GUIDE_DE, _DATA_SOURCES_DE),
    "it": (_APP_GUIDE_IT, _DATA_SOURCES_IT),
    "pt": (_APP_GUIDE_PT, _DATA_SOURCES_PT),
    "ru": (_APP_GUIDE_RU, _DATA_SOURCES_RU),
    "zh": (_APP_GUIDE_ZH, _DATA_SOURCES_ZH),
    "tr": (_APP_GUIDE_TR, _DATA_SOURCES_TR),
}


def _esc(text: str) -> str:
    """Registry or user text made safe for the rich-text page."""
    return html.escape(text, quote=False)


def _wheel_family(info: ChannelInfo) -> tuple[str, str] | None:
    """``(wheel code, column pattern)`` of a per-wheel channel.

    ``friction_use_FL`` / "Friction use FL" stand for the four wheels in
    the list of key channels: "Friction use", ``friction_use_<wheel>``.
    """
    for code in WHEEL_ORDER_CANON:
        if info.column.endswith(f"_{code}"):
            return code, f"{info.column[: -len(code)]}<wheel>"
        if f"_{code}_" in info.column:
            return code, info.column.replace(f"_{code}_", "_<wheel>_")
    return None


def _key_channels_html(language: str) -> str:
    """The key channels as a list, each with the registry's explanation."""
    items: list[str] = []
    for column in _KEY_CHANNELS:
        info = channel_info(column)
        text = info.localized(translate=partial(tr, language=language), language=language)
        label, shown_column = text.label, column
        family = _wheel_family(info)
        if family is not None:
            code, shown_column = family
            label = label.removesuffix(f" {code}")
        items.append(
            f"<li><b>{_esc(label)}</b> (<code>{_esc(shown_column)}</code>): "
            f"{_esc(text.interpretation or text.description)}</li>"
        )
    return "<ul>\n" + "\n".join(items) + "\n</ul>"


def _channel_row_html(info: ChannelInfo, language: str) -> str:
    """One table row: label and column, unit, description and how to read it."""
    text = info.localized(translate=partial(tr, language=language), language=language)
    cell: list[str] = []
    if text.description:
        cell.append(_esc(text.description))
    if text.interpretation:
        cell.append(f"<i>{_esc(text.interpretation)}</i>")
    return (
        f"<tr><td><b>{_esc(text.label)}</b><br>"
        f"<code>{_esc(info.column)}</code></td>"
        f"<td>{_esc(text.units)}</td>"
        f"<td>{'<br>'.join(cell) if cell else '&mdash;'}</td></tr>"
    )


def _group_html(group: str, infos: list[ChannelInfo], language: str) -> str:
    """Heading, introduction and channel table of one group."""
    title = localized_group(group, language)
    parts = [f"<h3>{_esc(title)}</h3>"]
    intro = group_help(group, language)
    if intro:
        parts.append(f"<p>{_esc(intro)}</p>")
    parts.append(
        "<table width='100%'>"
        "<tr><th width='22%'>{ch}</th>"
        "<th width='10%'>{un}</th>"
        "<th>{hw}</th></tr>".format(
            ch=tr("Channel", language=language),
            un=tr("Unit", language=language),
            hw=tr("What it is &amp; how to read it", language=language),
        )
    )
    parts.extend(_channel_row_html(info, language) for info in infos)
    parts.append("</table>")
    return "\n".join(parts)


def build_help_html(language: str | None = None) -> str:
    """The whole guide as an HTML page, in ``language`` (default: the UI's)."""
    lang = (language or current_language()).lower()
    guide, sources = _GUIDES.get(lang, _GUIDES["en"])
    # The low/high damper speed split is the one the Dampers tab and the
    # histogram use: the text takes it from the same constant.
    low_speed = f"{DEFAULT_LOW_SPEED_MPS * 1000.0:g}"
    groups = channels_by_group()
    ordered = [g for g in _GROUP_ORDER if g in groups] + [
        g for g in sorted(groups) if g not in _GROUP_ORDER
    ]
    configure = tr("Configure LFS…", language=lang)
    launcher = " → ".join(
        (
            tr("Observer", language=lang),
            tr("Spectator", language=lang),
            tr("Launch LFS for spectating", language=lang),
        )
    )

    parts: list[str] = [
        "<h1>{title}</h1>".format(title=tr("Channel &amp; telemetry guide", language=lang)),
        "<p>{p}</p>".format(
            p=tr(
                "This panel explains, in plain language, how to "
                "read every plot and what each channel measures. "
                "No telemetry background required.",
                language=lang,
            ),
        ),
        guide.format(low_speed=low_speed),
        "<h2>{h}</h2>".format(h=tr("Key channels and how to read them", language=lang)),
        _key_channels_html(lang),
        sources.format(
            cfg_snippet=_esc(manual_instructions()),
            insim_port=INSIM_DEFAULT_PORT,
            configure=_esc(configure),
            automatic=_esc(tr("Automatic", language=lang)),
            manual=_esc(tr("Manual", language=lang)),
            choose=_esc(tr("Choose LFS folder…", language=lang)),
            apply=_esc(tr("Apply changes", language=lang)),
            start=_esc(tr("Start LFS with InSim", language=lang)),
            capture=_esc(configure + " → " + tr("Capture settings…", language=lang)),
            launcher=_esc(launcher),
            pedals=_esc(tr("Show pedals in LFS", language=lang)),
            mirror=_esc(tr("Hide chase mirror", language=lang)),
        ),
        "<h2>{h}</h2>".format(h=tr("Channels by group", language=lang)),
    ]
    parts.extend(_group_html(group, groups[group], lang) for group in ordered)
    return "\n".join(parts)


class HelpDialog(QDialog):
    """Modal dialog with a channel-and-interpretation reference."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(tr("Channel & telemetry guide"))
        self.resize(960, 720)

        self._browser = browser = QTextBrowser(self)
        browser.setOpenExternalLinks(False)
        browser.setStyleSheet("QTextBrowser { font-size: 11pt; }")
        # Before the text: the style sheet of a document applies to what
        # is set after it.
        skin = theme.current_skin()
        browser.document().setDefaultStyleSheet(_document_css(skin))
        browser.setHtml(self._build_html())

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)

        layout = QVBoxLayout(self)
        layout.addWidget(browser, 1)
        layout.addWidget(buttons)

        self.setWindowFlag(Qt.WindowType.WindowContextHelpButtonHint, False)

    def _build_html(self) -> str:
        return build_help_html()


__all__ = ["HelpDialog", "build_help_html"]
