"""Studio's interface language and translation catalogues.

The code is written in English; every text a user can read goes through
:func:`tr`, which looks it up in the selected catalogue::

    from .i18n import tr
    self._save = QPushButton(tr("Save"))
    self._status.setText(tr("{n} laps loaded").format(n=count))

A text that exists before the application does (a class attribute, a
module-level table) cannot be translated where it is written: mark it
with :func:`tr_noop` and translate it where it is shown::

    LABEL = tr_noop("AHEAD")
    ...
    painter.drawText(rect, flags, tr(self.LABEL))

Channel names and explanations have their own tables next to the registry.
:func:`channel_label` and :func:`channel_text` give them in the language
of the interface.

``tests/studio/test_i18n_complete.py`` reads the source and fails when a
text passed to ``tr()`` lacks a translation, when a text reaches a
widget without ``tr()``, or when an entry is no longer used.

The language is chosen once, when the application starts
(:func:`install_translator`). Changing it in the menu saves the choice
and offers to restart: nothing on screen changes language half-way.

Glossary
--------
One Spanish word per thing, in this table and in the channel tables.
Texts address the reader with the plain imperative ("Selecciona",
"Arrastra") or impersonally ("Se guarda"), never with "usted".

=========================  ===========================================
English                    Spanish
=========================  ===========================================
lap                        vuelta
out-lap / flying lap       vuelta de salida / vuelta lanzada
standing start             salida parada
stint                      tanda (keep the default capture filename unchanged)
sector / split             sector / parcial
session                    sesión
practice / qualifying      práctica / clasificación (as in LFS)
race                       carrera
standings (race)           posiciones
leaderboard (other modes)  tiempos de clasificación / de la sesión
gap (to another car)       diferencia
delta (to a reference)     delta
personal best (PB)         mejor vuelta personal
pit, pits / pit lane       boxes / calle de boxes
pit stop / pit limiter     parada en boxes / limitador de boxes
track (the venue)          circuito
track (the road)           pista
track line / racing line   línea de pista / trazada
theoretical line           trazada teórica
track environment          entorno
kerb                       piano
blind crest                cambio de rasante
banking / slope            peralte / pendiente
capture                    captura
workspace                  espacio de trabajo
channel                    canal
workbook                   vista
worksheet                  pestaña
component (card)           gráfica
template                   vista incluida
graph, chart               gráfica
bar chart / XY scatter     barras / dispersión XY
trace / lane               traza / carril
overlay (the HUD)          overlay (masculine, not translated)
overlay module             módulo del overlay
to overlay (traces)        superponer
G-meter                    medidor de g
full scale                 fondo de escala
VR mirror                  espejo de VR
preset                     preajuste
layout                     disposición
snippet (of cfg.txt)       fragmento
refresh                    actualizar
expand / collapse          expandir / contraer
tick / untick              marcar / desmarcar
driver                     piloto
car                        coche
throttle / brake / clutch  acelerador / freno / embrague
steering                   dirección
gear                       marcha
tyre                       neumático
grip                       agarre
friction circle            círculo de fricción
sideslip (β), slip angle   deriva, ángulo de deriva
slip ratio                 deslizamiento longitudinal
understeer / oversteer     subviraje / sobreviraje
lock-up / wheelspin        bloqueo / patinaje
yaw / roll / pitch         guiñada / balanceo / cabeceo
yaw rate                   velocidad de guiñada
heading / course           rumbo / rumbo de marcha
load transfer              transferencia de carga
damper                     amortiguador
bump / rebound             compresión / extensión
camber                     caída
brake bias                 reparto de frenada
fuel                       combustible
dash light                 testigo
headset (VR)               visor de VR
weather / wind             clima / viento
=========================  ===========================================

The explanations of the channels also use the everyday words of the
paddock, "goma" (neumático) and "gas" (acelerador); labels, buttons and
messages keep to the table.

Not translated: LFS, InSim, OutSim, OutGauge, SteamVR, cfg.txt, file
names and extensions, channel codes (``accel_long_mps2``), wheel codes
(FL, FR, RL, RR), units, FFB, ABS, TC, RPM, trail-braking, and the
window titles of the overlay modules ("LFS Live - gear": other programs
find the windows by them).
"""

from __future__ import annotations

import logging
import re
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any, Final

from PySide6.QtCore import (
    QCoreApplication,
    QLibraryInfo,
    QLocale,
    QProcess,
    QTranslator,
)

from ..languages import (
    AVAILABLE_LANGS,
    LANG_CHINESE,
    LANG_ENGLISH,
    LANG_FRENCH,
    LANG_GERMAN,
    LANG_ITALIAN,
    LANG_PORTUGUESE,
    LANG_RUSSIAN,
    LANG_SPANISH,
    LANG_TURKISH,
    LANGUAGE_NAMES,
    QT_TRANSLATIONS,
)
from ..lfs_paths import settings as app_settings

if TYPE_CHECKING:
    from ..telemetry.channels import ChannelText

_log = logging.getLogger(__name__)

# ---------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------

_SETTINGS_KEY: Final[str] = "ui/language"
# Translation context of Studio's own texts.
_CONTEXT: Final[str] = "app"

# The translator installed by :func:`install_translator`, kept alive by
# reference so Qt does not drop it.
_translator: DictTranslator | None = None
# The language the interface was built in; ``None`` until the first
# :func:`install_translator`.
_active_language: str | None = None


def tr(text: str, *, context: str = _CONTEXT, language: str | None = None) -> str:
    """Translate ``text`` via the global translator.

    Explicit language requests (such as a guide preview) are independent
    of the current Qt language. Otherwise, without Qt, return the source.
    """
    if language is not None:
        return catalogue(language).get(text, text)
    app = QCoreApplication.instance()
    if app is None:
        return text
    return QCoreApplication.translate(context, text)


def upper(text: str) -> str:
    """``text`` in capitals, as the language on screen writes them.

    Turkish has two letters i. The dotted one keeps its dot in capitals
    (i, İ) and the dotless one never has it (ı, I), so ``str.upper`` alone
    would turn "pist" into "PIST".
    """
    if current_language() == LANG_TURKISH:
        text = text.replace("i", "İ")
    return text.upper()


def tr_noop(text: str) -> str:
    """Mark ``text`` as interface text and return it unchanged.

    For texts written where nothing can be translated yet (class
    attributes, module tables): whoever shows them calls ``tr()`` on the
    value. The completeness test checks every supported language.
    """
    return text


def preferred_language() -> str:
    """The language the user chose, else the one of the system.

    It is the language of the *next* start: see :func:`current_language`.
    """
    s = app_settings()
    raw = s.value(_SETTINGS_KEY, "")
    lang = str(raw or "").lower()
    if lang in AVAILABLE_LANGS:
        return lang
    # Auto-detect from system locale.
    sys_lang = QLocale.system().name().split("_")[0].lower()
    return sys_lang if sys_lang in AVAILABLE_LANGS else LANG_ENGLISH


def current_language() -> str:
    """The language the interface is showing.

    Fixed by :func:`install_translator`: a choice saved afterwards with
    :func:`set_language` does not change it, so the texts built with
    ``tr()`` and those picked by language (help, channel texts) never
    disagree. Before any translator is installed it is the preferred one.
    """
    return _active_language or preferred_language()


def set_language(lang: str) -> None:
    """Persist the user's language choice. Takes effect on restart."""
    if lang not in AVAILABLE_LANGS:
        lang = LANG_ENGLISH
    s = app_settings()
    s.setValue(_SETTINGS_KEY, lang)
    s.sync()  # a restarted application must read it


def install_translator(app: QCoreApplication) -> None:
    """Put ``app`` in the preferred language: Studio's texts and Qt's own.

    Qt's catalogue translates what Qt itself writes: the buttons of the
    standard dialogs (Yes, No, Save, Cancel), the context menu of a text
    field, the names of the keys in a shortcut.

    Idempotent: does nothing when the preferred language is the one
    already installed, and otherwise removes the previous translator
    first.
    """
    global _translator, _active_language
    lang = preferred_language()
    if lang == _active_language:
        # Already in place. Swapping translators makes every widget that
        # exists retranslate, so it is not done for nothing (a test run
        # calls ``create_app`` once per module).
        return
    if _translator is not None:
        app.removeTranslator(_translator)
        _translator = None
    _active_language = lang
    if lang == LANG_ENGLISH:
        # No translator needed; fall through to the source strings.
        return
    _translator = DictTranslator(catalogue(lang), qt_catalogue=_load_qt_translator(lang))
    app.installTranslator(_translator)


def _load_qt_translator(lang: str) -> QTranslator | None:
    """Qt's own ``qtbase_<lang>`` catalogue, or ``None`` if it is not installed.

    Looked for where Qt says its translations are and, in case a
    packaged application reports another prefix, next to PySide6 itself
    (``translations`` on Windows, ``Qt/translations`` elsewhere).
    """
    import PySide6

    package = Path(PySide6.__file__).resolve().parent
    folders = [
        Path(QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)),
        package / "translations",
        package / "Qt" / "translations",
    ]
    translator = QTranslator()
    lang = QT_TRANSLATIONS.get(lang, lang)
    for folder in folders:
        if translator.load(f"qtbase_{lang}", str(folder)):
            return translator
    _log.warning(
        "no Qt translation qtbase_%s in %s: Qt's own buttons stay in English",
        lang,
        ", ".join(str(folder) for folder in folders),
    )
    return None


def channel_text(column: str) -> ChannelText:
    """Label, units, group and explanations of a channel, in the interface language."""
    from ..telemetry.channels import channel_info

    return channel_info(column).localized(translate=tr, language=current_language())


def channel_label(column: str) -> str:
    """Short name of a channel in the interface language (the column name if it has none)."""
    return channel_text(column).label or column


def channel_group(group: str) -> str:
    """Name of a channel group ("Driver", "Tyre"...) in the interface language."""
    from ..telemetry.channels import localized_group

    return localized_group(group, current_language())


def restart_command() -> list[str]:
    """Program and arguments that start this application again."""
    if getattr(sys, "frozen", False):
        return [sys.executable, *sys.argv[1:]]
    return [sys.executable, "-m", "lfs_telemetry.studio", *sys.argv[1:]]


def restart_application() -> bool:
    """Start a second copy of the application; the caller closes this one.

    Returns whether the new process could be started.
    """
    program, *arguments = restart_command()
    result = QProcess.startDetached(program, arguments)
    started = bool(result[0] if isinstance(result, tuple) else result)
    if not started:
        _log.warning("could not restart the application: %s", program)
    return started


# ---------------------------------------------------------------------
# QTranslator backed by a Python dict
# ---------------------------------------------------------------------

# Contexts of Qt's own classes ("QPlatformTheme", "QShortcut"...).
_QT_CONTEXT = re.compile(r"^Q[A-Z]")


def _as_bytes(text: bytes | str | None) -> bytes | None:
    return text.encode("utf-8") if isinstance(text, str) else text


def _as_str(text: bytes | str | None) -> str | None:
    return text.decode("utf-8", "replace") if isinstance(text, bytes) else text


class DictTranslator(QTranslator):
    """Studio's texts from ``mapping``; Qt's own texts from Qt's catalogue.

    Qt asks the installed translators for every text, its own included
    ("Cancel" in context ``QPlatformTheme``, "Close Tab" in
    ``CloseButton``, the key name "Delete" in ``QShortcut``). Outside
    Studio's own context those are answered by ``qt_catalogue`` first,
    and a text of a Qt class the catalogue does not have is left alone:
    "Delete" is a key there, not our button.

    One translator answers for both because a Python translator cannot
    say "not mine" portably: only a null string makes Qt go on to the
    next translator, and an empty Python string is not one (it shows as
    an empty text). So a miss returns the source text, as Qt itself
    would in the end.
    """

    def __init__(self, mapping: dict[str, str], qt_catalogue: QTranslator | None = None) -> None:
        super().__init__()
        self._map = mapping
        self._qt = qt_catalogue

    def translate(
        self,
        context: bytes | str,
        sourceText: bytes | str,
        _disambiguation: bytes | str | None = None,
        n: int = -1,
    ) -> str:
        key = sourceText.decode("utf-8", "replace") if isinstance(sourceText, bytes) else sourceText
        where = context.decode("utf-8", "replace") if isinstance(context, bytes) else context
        if where != _CONTEXT:
            # The table ignores Qt's disambiguation comment; Qt's own
            # catalogue needs it.
            found = self._from_qt(context, sourceText, _disambiguation, n)
            if found:
                return found
            if _QT_CONTEXT.match(where or ""):
                return key
        # If a key is missing, keep the source text visible.
        return self._map.get(key, key)

    def _from_qt(
        self,
        context: bytes | str,
        source: bytes | str,
        disambiguation: bytes | str | None,
        n: int,
    ) -> str:
        """What Qt's catalogue says, or ``""`` when it has nothing.

        PySide6 has declared these arguments as ``bytes`` in some
        versions and as ``str`` in others, and refuses the other form:
        they go as they came, and in the other forms if that is refused.
        """
        if self._qt is None:
            return ""
        ask: Any = self._qt.translate  # typed for one PySide6 version only
        attempts = (
            (context, source, disambiguation),
            (_as_str(context), _as_str(source), _as_str(disambiguation)),
            (_as_bytes(context), _as_bytes(source), _as_bytes(disambiguation)),
        )
        for arguments in attempts:
            try:
                return str(ask(*arguments, n) or "")
            except TypeError:
                continue
        return ""


# ---------------------------------------------------------------------
# Spanish dictionary
# ---------------------------------------------------------------------
#
# Every key is the *exact* English source string as it appears in the
# code (case + punctuation matter). The blocks follow the interface;
# within a block the order is that of the code.

_ES: dict[str, str] = {
    "Choose laps": "Elegir vueltas",
    "Close the lap list (Esc)": "Cerrar la lista de vueltas (Esc)",
    "Pin": "Fijar",
    "Keep the list on the left": "Mantener la lista a la izquierda",
    "Find a lap (Ctrl+L)": "Buscar una vuelta (Ctrl+L)",
    "Click to choose laps (Ctrl+L)": "Haz clic para elegir vueltas (Ctrl+L)",
    "vs L{n} (previous and best)": "vs L{n} (anterior y mejor)",
    "Corner time": "Tiempo en curva",
    "Time between the two edges of the numbered band. The time difference graph above the plots accumulates from the start of the lap.": "Tiempo entre el inicio y el final de la franja numerada. La gráfica de diferencia de tiempo acumula desde el inicio de la vuelta.",
    "Minimum speed": "Velocidad mínima",
    "Lowest recorded speed inside this corner.": "Velocidad más baja registrada dentro de esta curva.",
    "Full throttle after apex": "A fondo tras vértice",
    "Time with at least one wheel spinning inside this corner.": "Tiempo con al menos una rueda patinando dentro de esta curva.",
    "Exit speed": "Velocidad de salida",
    "Speed at the end of the numbered band, at the same distance on both laps.": "Velocidad al final de la franja numerada, a la misma distancia en ambas vueltas.",
    "Braking before apex": "Freno antes del vértice",
    "Entry speed": "Velocidad de entrada",
    "Speed at the start of the numbered band, at the same distance on both laps.": "Velocidad al inicio de la franja numerada, a la misma distancia en ambas vueltas.",
    "Time with at least one wheel locked inside this corner.": "Tiempo con al menos una rueda bloqueada dentro de esta curva.",
    "Largest suspension travel of either wheel on this axle in the corner, from the 0.5th to the 99.5th percentile. This does not measure ground clearance.": "Mayor recorrido de las dos ruedas del eje en la curva, entre los percentiles 0,5 y 99,5. Este dato no mide la altura libre del coche.",
    "Largest absolute body angle inside the corner, regardless of direction.": "Máxima inclinación de la carrocería dentro de la curva, sin distinguir el sentido.",
    "Peak roll": "Balanceo máximo",
    "Peak pitch": "Cabeceo máximo",
    "Slip balance": "Balance de deriva",
    "Median front minus rear slip angle within this band. Positive means more front slip, negative means more rear slip.": "Mediana de la diferencia entre la deriva delantera y la trasera en esta franja. Un valor positivo indica más deriva delante y uno negativo, detrás.",
    "Largest absolute lateral acceleration recorded in the corner.": "Máxima aceleración lateral registrada dentro de la curva, sin distinguir el sentido.",
    "Time with either wheel of this axle sliding sideways in this corner. Overlap counts once.": "Tiempo con al menos una rueda de este eje deslizando lateralmente en la curva. Si las dos deslizan a la vez, se cuenta una sola vez.",
    "Largest sector loss": "Mayor pérdida por sector",
    "{share} % of the total time lost on this lap": "{share} % del tiempo total perdido en esta vuelta",
    "Matches the best in every sector.": "Iguala el mejor tiempo de cada sector.",
    "Two flying laps are needed for comparison.": "Se necesitan dos vueltas lanzadas para comparar.",
    "Not a flying lap. Excluded from the comparison.": "Vuelta no lanzada. Se excluye de la comparación.",
    "Select a lap in the table.": "Selecciona una vuelta en la tabla.",
    " (baseline)": " (base)",
    " (compared)": " (comparada)",
    "Largest high-speed share difference": "Mayor diferencia en alta velocidad",
    "No difference at this precision": "Sin diferencias a esta precisión",
    "No wheel has data in both laps": "Ninguna rueda tiene datos en ambas vueltas",
    "vs best L{n}": "vs mejor L{n}",
    "vs previous L{n}": "vs anterior L{n}",
    "2 laps · one interval": "2 vueltas · un intervalo",
    "Choose a lap to compare its time with the fastest eligible lap. The previous lap is shown only when both laps are consecutive in the same session. A negative gap means faster.": "Elige una vuelta para comparar su tiempo con la mejor vuelta válida. La anterior solo se muestra si ambas son consecutivas en la misma sesión. Una diferencia negativa indica que has ido más rápido.",
    "Grip and load": "Agarre y carga",
    "Slip events": "Deslizamientos",
    "Heat and load": "Temperatura y carga",
    "Turn-in": "Entrada en curva",
    "G-G · full lap": "G-G · vuelta completa",
    "Pedal response": "Respuesta al pedal",
    "Bias and lockup": "Reparto y bloqueos",
    "Travel and damping": "Recorrido y amortiguación",
    "Attitude and camber": "Inclinación y caída",
    "Gear shifts": "Cambios de marcha",
    "Corner exit": "Tracción en salida",
    "All charts": "Todas",
    "Whole lap": "Vuelta completa",
    "Corner {n}": "Curva {n}",
    "Previous corner": "Curva anterior",
    "Next corner": "Curva siguiente",
    "Manual zoom": "Zoom manual",
    "Show or hide the time difference graph.": "Muestra u oculta la gráfica de diferencia de tiempo.",
    "{name} (saved)": "{name} (guardada)",
    "+ Add": "+ Añadir",
    "Solo chart": "Solo gráfica",
    "Actions": "Acciones",
    "Assign to X": "Asignar a X",
    "Assign to Y": "Asignar a Y",
    "At cursor": "En el cursor",
    "Available ({n})": "Disponibles ({n})",
    "Δ time": "Δ tiempo",
    "Δ speed": "Δ velocidad",
    "Cursor readings": "Lectura en el cursor",
    "Group channels with matching units on one axis.": "Agrupa los canales con la misma unidad en un solo eje.",
    "Move over a graph or use map playback. Each column shows the nearest sample at this distance or time. L1 is the reference. Choose a lap to compare without changing the curves. Values keep their units even on a 0–1 plot. A dash means there is no sample.": "Mueve el cursor sobre una gráfica o usa la reproducción del mapa. Cada columna indica el valor registrado en la muestra más cercana a esa distancia o tiempo. L1 es la referencia. Elige otra vuelta para compararla sin cambiar las curvas. Los valores conservan sus unidades incluso con la escala 0–1. Un guion indica que falta el dato.",
    "Name, ID or unit…": "Nombre, ID o unidad…",
    "No matching channels": "Sin coincidencias",
    "Selected": "Marcados",
    "Show or hide the time difference against L1.": "Muestra u oculta la diferencia de tiempo respecto a L1.",
    "Unavailable in these laps": "No disponible en estas vueltas",
    "Use the last cursor sample instead of the lap mean.": "Usa la última posición del cursor en lugar de la media de la vuelta.",
    "The difference from the reference is in percentage points. For example, 62% against 64% gives −2 pp.": "La diferencia con la referencia se expresa en puntos porcentuales. Por ejemplo, un 62 % frente al 64 % supone −2 pp.",
    "The signed difference is the selected lap minus the reference.": "La diferencia con signo se obtiene al restar a la vuelta elegida el valor de la referencia.",
    "Recorded lap": "Vuelta grabada",
    "Theoretical line": "Trazada teórica",
    "Theoretical line unavailable for {track}.": "Trazada teórica no disponible para {track}.",
    "Draw a geometric estimate of the line through the circuit. It does not account for the car or the driver. Zoom the map to see where it runs on the road.": "Dibuja una estimación geométrica de la trazada del circuito. No tiene en cuenta el coche ni al piloto. Acerca el mapa para ver por dónde pasa dentro de la pista.",
    "Fit": "Ajustar",
    "Show the entire track": "Ver el circuito completo",
    "Solid lines are the selected laps. In lap colours, the highlighted lap sits on top. The white dashed line is a geometric estimate for the circuit. It does not account for the car or the driver. Time colours show the local change per 100 m. Zoom with the wheel or the + and − buttons. Drag to pan. Double-click to fit the track.": "Las líneas continuas muestran las vueltas seleccionadas. Al usar los colores de vuelta, la vuelta elegida queda encima. La línea blanca discontinua es una estimación geométrica del circuito, independiente del coche y del piloto. Los colores de tiempo indican la variación local por cada 100 m. Usa la rueda o los botones + y − para ajustar el zoom. Arrastra el mapa para desplazarte y haz doble clic para ver todo el circuito.",
    "Select {n} visible": "Marcar {n} visibles",
    "Clear selection": "Desmarcar",
    "{n} selected": "{n} marcadas",
    "Click a row to select one capture. Use the boxes or Space to add or remove captures.": "Pulsa una fila para elegir una captura. Usa las casillas o la barra espaciadora para añadir o quitar capturas.",
    "Select 1 visible": "Marcar 1 visible",
    "1 selected": "1 marcada",
    "best sum − theoretical": "mejor suma − teórica",
    "The difference between your best sector sum on one lap and the combination of the fastest sectors across laps. Zero means no time separates them at this precision.": "Diferencia entre la mejor suma de sectores de una vuelta y la combinación de los mejores parciales de todas las vueltas. Cero indica que no hay diferencia a esta precisión.",
    "pp": "pp",
    "Yes": "Sí",
    "No": "No",
    "Go to chart": "Ir a gráfica",
    "Best sector sum": "Mejor suma",
    "Sector sum": "Suma de sectores",
    "equal distances": "tramos iguales",
    "Sector times": "Tiempos por sector",
    "The smallest sum of sectors from a single flying lap. Sector times use interpolated crossings, so the sum can differ from the recorded lap time.": "La menor suma de sectores de una misma vuelta lanzada. Los tiempos se interpolan en los límites de cada sector y su suma puede diferir del tiempo registrado de la vuelta.",
    "Each difference is in seconds against the best in its column. Select a heading to sort. The last column adds the sectors of that lap, while the last row combines the fastest sectors across laps.": "Cada diferencia se expresa en segundos respecto al mejor tiempo de su columna. Pulsa una cabecera para ordenar. La última columna suma los sectores de cada vuelta y la última fila combina los mejores sectores de todas las vueltas.",
    "Gap by sectors {gap} s": "Por sectores {gap} s",
    "Change per lap": "Cambio por vuelta",
    "Read lap": "Leer vuelta",
    "All laps": "Todas las vueltas",
    "Choose a lap to see its values beside each chart title. The vertical line marks the same lap on all charts.": "Elige una vuelta para ver sus valores junto al título de cada gráfica. La línea vertical señala la misma vuelta en todas las gráficas.",
    "The dashed line is the best recorded lap. Hollow points are excluded from the average. Sector totals use interpolated crossing times and may differ slightly.": "La línea discontinua marca la mejor vuelta registrada. Los puntos sin relleno se excluyen de la media. La suma de los sectores usa tiempos de paso interpolados y puede diferir ligeramente.",
    "Front left": "Delantera izquierda",
    "Front right": "Delantera derecha",
    "Rear left": "Trasera izquierda",
    "Rear right": "Trasera derecha",
    "Bars": "Barras",
    "Outline": "Contorno",
    "Showing the first two selected laps": "Se muestran las dos primeras vueltas seleccionadas",
    "High speed": "Alta velocidad",
    "Low speed": "Baja velocidad",
    "Excluded at 0 mm/s": "Excluido a 0 mm/s",
    "Bars compare corners and straights on the same scale. Left means time gained, right means time lost.": "Las barras comparan curvas y rectas a la misma escala. A la izquierda se gana tiempo y a la derecha se pierde.",
    # --- Main window and menus ---------------------------------------------
    "Captures": "Capturas",
    "Channels": "Canales",
    "Track map": "Mapa del circuito",
    "Elevation": "Altimetría",
    "Workspace: {path}": "Espacio de trabajo: {path}",
    "&File": "&Archivo",
    "Open Workspace…": "Abrir espacio de trabajo…",
    "Open folder…": "Abrir carpeta…",
    "Lap folder": "Carpeta de vueltas",
    "Lap folders": "Carpetas de vueltas",
    "Lap folders…": "Carpetas de vueltas…",
    "See the folders laps are saved in, create others and move laps between them.": (
        "Muestra las carpetas donde se guardan las vueltas. Puedes crear otras y mover vueltas entre ellas."
    ),
    "Laps are saved here, in folders by circuit, car and stint. Click to see the folders, move laps or choose another place.": (
        "Las vueltas se guardan aquí, en carpetas por circuito, coche y tanda. Haz clic para ver las carpetas, mover vueltas o elegir otro sitio."
    ),
    "Each lap is saved here as soon as it ends, in the folder of its circuit, its car and the start of its stint, for example:": (
        "Cada vuelta se guarda aquí en cuanto termina, en la carpeta de su circuito, su coche y el inicio de su tanda. Por ejemplo:"
    ),
    "Change…": "Cambiar…",
    "Folder": "Carpeta",
    "New folder": "Nueva carpeta",
    "New folder…": "Nueva carpeta…",
    "Rename folder": "Renombrar carpeta",
    "Rename…": "Renombrar…",
    "Name of the folder:": "Nombre de la carpeta:",
    "A folder cannot have that name. These are not allowed:": (
        "Una carpeta no puede llamarse así. No se admiten:"
    ),
    "That name is already taken there.": "Ese nombre ya está en uso ahí.",
    "Show its laps": "Ver sus vueltas",
    "Open in Explorer": "Abrir en el Explorador",
    "Move to folder…": "Mover a una carpeta…",
    "Show only its folder": "Mostrar solo su carpeta",
    "Open its folder": "Abrir su carpeta",
    "Move the selected lap here": "Mover aquí la vuelta seleccionada",
    "Move the selected laps here": "Mover aquí las vueltas seleccionadas",
    "Move the {n} selected laps here": "Mover aquí las {n} vueltas seleccionadas",
    "Select laps in the lap list first.": "Selecciona antes las vueltas en la lista.",
    "Files moved: {n}.": "Archivos movidos: {n}.",
    "Files not moved: {n}. {why}": "Archivos sin mover: {n}. {why}",
    "Organise captures": "Organizar capturas",
    "Organise captures…": "Organizar capturas…",
    "Organise": "Organizar",
    "Captures outside the folder of their circuit and car: {n}.": (
        "Capturas fuera de la carpeta de su circuito y su coche: {n}."
    ),
    "Folders without laps left by earlier versions: {n}.": (
        "Carpetas sin vueltas que dejaron versiones anteriores: {n}."
    ),
    "They will be removed.": "Se eliminarán.",
    "Folder now": "Carpeta actual",
    "Goes to": "Irá a",
    "The marked captures go to the folder of their circuit, their car and the start of their stint. Files keep their names and none is replaced. Folders with a name of your own start unmarked.": (
        "Las capturas marcadas van a la carpeta de su circuito, su coche y el inicio de su tanda. Los archivos conservan su nombre y no se sustituye ninguno. Las carpetas con un nombre puesto por ti empiezan sin marcar."
    ),
    "Captures that do not say their car or circuit, and stay: {n}.": (
        "Capturas que no indican su coche o su circuito y se quedan donde están: {n}."
    ),
    "Find lap CSVs in this folder and its subfolders. New captures go here too.": (
        "Busca vueltas CSV en esta carpeta y sus subcarpetas. Aquí se guardarán las nuevas capturas."
    ),
    "No laps match the filter.": "Ninguna vuelta coincide con el filtro.",
    "No laps found. Open a folder with lap CSVs or start a capture.": (
        "No se han encontrado vueltas. Abre una carpeta con archivos CSV de vueltas o inicia una captura."
    ),
    "Clear Lap Cache": "Vaciar caché de vueltas",
    "Import RAF…": "Importar RAF…",
    (
        "Convert an LFS RAF (Replay Analyser File) into per-lap CSVs inside the current "
        "workspace, ready for comparison."
    ): (
        "Convierte un archivo RAF de LFS (Replay Analyser File) en un CSV por vuelta "
        "dentro del espacio de trabajo actual, listos para comparar."
    ),
    "&Quit": "&Salir",
    "&View": "&Ver",
    "Reset Layout": "Restablecer disposición",
    "&Language": "&Idioma",
    "{author} (wuu in LFS, naiqun in CESAV) created LFS Race Engineer, inspired by his experience as a member of the CESAV community and the BRM team.": "{author} (wuu en LFS, naiqun en CESAV) creó LFS Race Engineer inspirado por su experiencia como miembro de la comunidad CESAV y del equipo BRM.",
    "LFS Race Engineer is free. If you want to support its development, you can send a donation to one of these addresses.": "LFS Race Engineer es gratuito. Si quieres apoyar su desarrollo, puedes enviar un donativo a una de estas direcciones.",
    "JaumeAC (BRM) · Test driver and software tester": "JaumeAC (BRM) · Piloto de pruebas y tester de la aplicación",
    # Studio appearance
    "&Personalization": "&Personalización",
    "Skin": "Skin",
    "Aurora": "Aurora",
    "90s": "Años 90",
    "Single-seater": "Monoplaza",
    "Rally": "Rally",
    "Emerald": "Esmeralda",
    "Neon": "Neón",
    "Graphite": "Grafito",
    "Carbon": "Carbono",
    "Blueprint": "Plano técnico",
    "Voltage": "Voltaje",
    "Dark mode": "Oscuro",
    "Light mode": "Claro",
    "Startup sound": "Sonido de inicio",
    "Custom image": "Imagen personalizada",
    "No image": "Sin imagen",
    "Choose image…": "Elegir imagen…",
    "Custom skin": "Skin a medida",
    "Edit custom skin…": "Editar skin a medida…",
    "Based on": "Basada en",
    "Colours": "Colores",
    "Typefaces": "Tipografías",
    "Background": "Fondo",
    "Panels": "Paneles",
    "Menu bar": "Barra de menús",
    "Accent": "Acento",
    "Text": "Texto",
    "Secondary text": "Texto secundario",
    "Menu text": "Texto del menú",
    "Titles": "Títulos",
    "Figures": "Cifras",
    "Start again from this design": "Empezar de nuevo desde este diseño",
    "Open skin file…": "Abrir archivo de skin…",
    "Save skin file…": "Guardar archivo de skin…",
    "LFS Race Engineer skin (*.lfsre-skin)": "Skin de LFS Race Engineer (*.lfsre-skin)",
    "This file is not a skin of LFS Race Engineer.": "Este archivo no es una skin de LFS Race Engineer.",
    "The skin could not be saved. Check your storage space and permissions.": "No se pudo guardar la skin. Comprueba el espacio disponible y los permisos.",
    "Low contrast: {first} on {second} ({ratio}:1)": "Poco contraste: {first} sobre {second} ({ratio}:1)",
    "Colours with a meaning, such as faster and slower times or warnings, keep their hue. Studio only adjusts how light they are so that they stay readable. The map is never recoloured.": "Los colores con significado, como los de tiempos más rápidos o más lentos y los avisos, conservan su tono. Studio solo ajusta su claridad para que sigan leyéndose. El mapa nunca cambia de color.",
    "Images (*.png *.jpg *.jpeg *.webp)": "Imágenes (*.png *.jpg *.jpeg *.webp)",
    "Choose a PNG, JPG or WebP image up to 8 MB and 25 megapixels.": "Elige una imagen PNG, JPG o WebP de hasta 8 MB y 25 megapíxeles.",
    "The image could not be saved. Check your storage space and permissions.": "No se ha podido guardar la imagen. Comprueba el espacio disponible y los permisos de escritura.",
    "Configure LFS…": "Configurar LFS…",
    "Set up OutSim, OutGauge and InSim automatically or follow the manual steps.": (
        "Configura OutSim, OutGauge e InSim automáticamente o sigue los pasos manuales."
    ),
    "&Help": "Ay&uda",
    "Channel guide…": "Guía de canales…",
    (
        "Open the telemetry guide: what each channel measures and how to read it, in plain "
        "language."
    ): ("Abre la guía de telemetría: qué mide cada canal y cómo interpretarlo, en lenguaje claro."),
    "User manual…": "Manual de usuario…",
    "About": "Acerca de",
    "Choose workspace folder": "Elegir la carpeta del espacio de trabajo",
    "Capture folder unavailable": "Carpeta de capturas no disponible",
    (
        "Could not open the capture folder.\n{path}\n{error}\n\n"
        "Choose another folder to continue or cancel to close LFS Race Engineer."
    ): (
        "No se pudo abrir la carpeta de capturas.\n{path}\n{error}\n\n"
        "Elige otra carpeta para continuar o cancela para cerrar LFS Race Engineer."
    ),
    "Lap cache cleared: {n} files, {mb:.0f} MB freed.": "Caché de vueltas vaciada: {n} archivos, {mb:.0f} MB liberados.",
    "Import RAF replay-analyser file": "Importar un archivo RAF del analizador de repeticiones",
    "LFS RAF files (*.raf);;All files (*)": "Archivos RAF de LFS (*.raf);;Todos los archivos (*)",
    (
        "LFS Race Engineer {version}\nNative dockable analyser built on PySide6 + pyqtgraph."
        "\n\nOn Windows, open Configure LFS… to review and apply the changes to cfg.txt with "
        "LFS closed. Manual steps are also available.\nWhen starting LFS manually, type "
        "/insim {port} in the chat."
    ): (
        "LFS Race Engineer {version}\nAnalizador nativo de paneles acoplables, hecho con "
        "PySide6 y pyqtgraph.\n\nEn Windows, con LFS cerrado, abre «Configurar LFS…» para "
        "revisar y aplicar los cambios en cfg.txt. También puedes seguir los pasos manuales."
        "\nSi abres LFS manualmente, escribe /insim {port} en el chat."
    ),
    "Language": "Idioma",
    (
        "Language: {language}. The change takes effect the next time the application "
        "starts; until then the interface stays as it is.\n"
        "\n"
        "Restart now?"
    ): (
        "Idioma: {language}. El cambio se aplica la próxima vez que se inicie la "
        "aplicación; hasta entonces la interfaz sigue como está.\n"
        "\n"
        "¿Reiniciar ahora?"
    ),
    "Unexpected error": "Error inesperado",
    (
        "Something went wrong: {error}\n"
        "\n"
        "The application will keep running. Details were written to:\n"
        "{path}"
    ): ("Algo ha fallado: {error}\n\nLa aplicación sigue abierta. Los detalles están en:\n{path}"),
    # --- Captures panel ----------------------------------------------------
    "Filter (file, car, track)…": "Filtrar (archivo, coche, circuito)…",
    "Refresh Captures": "Actualizar capturas",
    "Refresh": "Actualizar",
    "0 captures": "0 capturas",
    "{n} captures": "{n} capturas",
    "reading {n}…": "leyendo {n}…",
    "File": "Archivo",
    "Type": "Tipo",
    "Car": "Coche",
    "Track": "Circuito",
    "Samples": "Muestras",
    "Lap (s)": "Vuelta (s)",
    "Dist (m)": "Dist. (m)",
    "Size (KB)": "Tamaño (KB)",
    "Session": "Sesión",
    "Import": "Importada",
    "Lap": "Vuelta",
    "{lap} (partial)": "{lap} (parcial)",
    "{lap} (start)": "{lap} (salida)",
    "Reading this capture…": "Leyendo esta captura…",
    "Session file: everything recorded in one run, not a lap.": "Archivo de sesión: todo lo grabado de una vez, no una vuelta.",
    "Not a whole lap: left out of averages and trends.": "No es una vuelta completa: queda fuera de medias y tendencias.",
    "Lap time reported by LFS.": "Tiempo de vuelta comunicado por LFS.",
    "Lap time measured in the file (LFS reported none).": "Tiempo de vuelta medido en el archivo (LFS no comunicó ninguno).",
    "The file has no telemetry samples.": "El archivo no tiene muestras de telemetría.",
    # --- Channels panel ----------------------------------------------------
    "Clear all": "Desmarcar todo",
    "Defaults": "Predeterminados",
    "Friction circle": "Círculo de fricción",
    (
        "Show the channels needed to read a friction-circle / g-g diagram: long+lat "
        "acceleration and per-wheel μ-use."
    ): (
        "Muestra los canales para leer un diagrama de círculo de fricción / g-g: "
        "aceleración longitudinal y lateral, y uso de μ por rueda."
    ),
    "Load transfer": "Transferencia de carga",
    "Show vertical-load per wheel plus longitudinal / lateral transfer.": "Muestra la carga vertical por rueda y la transferencia longitudinal / lateral.",
    "Expand": "Expandir",
    "Collapse": "Contraer",
    "Saved channel selections. Pick one to apply it.": "Selecciones de canales guardadas. Elige una para aplicarla.",
    "Save…": "Guardar…",
    "Save the current channel selection as a named preset.": "Guarda la selección actual de canales como un preajuste con nombre.",
    "Delete": "Eliminar",
    "Delete the selected preset.": "Elimina el preajuste seleccionado.",
    "Preset:": "Preajuste:",
    "Maximum {n} channels at once — untick one before adding another.": "Máximo {n} canales a la vez — desmarca uno antes de añadir otro.",
    "{n} / {max} channels selected ({hidden} not in this list).": "{n} / {max} canales seleccionados ({hidden} fuera de esta lista).",
    "{n} / {max} channels selected.": "{n} / {max} canales seleccionados.",
    "(no preset)": "(sin preajuste)",
    "Save preset": "Guardar preajuste",
    "Tick at least one channel before saving a preset.": "Marca al menos un canal antes de guardar un preajuste.",
    "Save channel preset": "Guardar preajuste de canales",
    "Preset name (e.g. Qualifying, Race start, Brake balance):": "Nombre del preajuste (p. ej. Clasificación, Salida de carrera, Reparto de frenada):",
    "Overwrite preset?": "¿Sobrescribir preajuste?",
    "A preset named ‘{name}’ already exists. Overwrite it?": "Ya existe un preajuste llamado ‘{name}’. ¿Sobrescribirlo?",
    "Delete preset?": "¿Eliminar preajuste?",
    "Delete preset ‘{name}’?": "¿Eliminar el preajuste ‘{name}’?",
    "Channel": "Canal",
    "Units": "Unidades",
    "Edit chart": "Editar gráfica",
    "Remove chart": "Quitar gráfica",
    "Move chart up": "Subir gráfica",
    "Move chart down": "Bajar gráfica",
    "Edit chart…": "Editar gráfica…",
    "Use “+ Add” to place a chart on this tab.": "Usa «+ Añadir» para colocar una gráfica en esta pestaña.",
    "View": "Vista",
    "Save all tabs and charts in this view. The lap files stay separate.": "Guarda todas las pestañas y gráficas de esta vista. Las vueltas se guardan por separado.",
    "Save this view under another name.": "Guarda esta vista con otro nombre.",
    "Delete this saved view. Built-in views cannot be deleted.": "Elimina esta vista guardada. Las vistas de la aplicación están protegidas.",
    "Enlarge the active chart. Press again to restore the tab.": "Amplía la gráfica activa. Vuelve a pulsar para recuperar la pestaña completa.",
    "Zoom and pan all graphs on this tab together.": "Aplica el zoom y el desplazamiento a todas las gráficas de esta pestaña.",
    "Show the whole lap on all graphs in this tab. Double-click a graph to reset its zoom.": "Vuelve a mostrar la vuelta entera en todas las gráficas de esta pestaña. Haz doble clic en una gráfica para restablecer su zoom.",
    "Save an image of the active chart with the car, track, laps and lap times.": "Guarda una imagen de la gráfica activa con el coche, el circuito, las vueltas y sus tiempos.",
    "Active chart…": "Gráfica activa…",
    "Whole tab…": "Pestaña completa…",
    "Save the active chart as a table with lap names, units and column details. Line graphs include each visible sample.": "Guarda la gráfica activa como tabla con vueltas, unidades y detalles de cada columna. Las gráficas de líneas incluyen cada muestra visible.",
    "Active chart · all visible samples…": "Gráfica activa · muestras visibles…",
    "Double-click a tab to rename it. Drag to reorder.": "Haz doble clic en una pestaña para cambiarle el nombre. Arrástrala para reordenarla.",
    "Unsaved view": "Vista sin guardar",
    "Delete view": "Eliminar vista",
    "Export chart as PNG": "Exportar gráfica como PNG",
    "Export tab as PNG": "Exportar pestaña como PNG",
    "Export chart data as CSV": "Exportar datos de la gráfica como CSV",
    "New tab": "Nueva pestaña",
    "Tab name": "Nombre de la pestaña",
    "Rename tab": "Renombrar pestaña",
    "Rename tab…": "Renombrar pestaña…",
    "Close tab": "Cerrar pestaña",
    "Start with the six tabs or choose Blank view. Select a chart and edit it in the Channels panel. The blue outline marks the active chart for export. Use + Add for another chart or tab. Save keeps all tabs and charts together so you can reuse them with other laps.": "Empieza con las seis pestañas o elige Vista en blanco. Selecciona una gráfica y edítala en el panel Canales. El borde azul indica qué gráfica exportarás. Usa + Añadir para crear gráficas o pestañas. Guardar conserva toda la vista para reutilizarla con otras vueltas.",
    "Save view": "Guardar vista",
    "View name": "Nombre de la vista",
    "Select a chart to export first.": "Selecciona primero la gráfica que quieres exportar.",
    "This tab has nothing to export yet.": "Esta pestaña aún no contiene datos para exportar.",
    "Load a lap and select channels before exporting.": "Carga una vuelta y selecciona canales antes de exportar.",
    "Tab": "Pestaña",
    "A view needs at least one tab.": "Una vista necesita al menos una pestaña.",
    "This version cannot display charts of type ‘{kind}’.": "Esta versión no admite gráficas del tipo «{kind}».",
    "Active chart · one row every {step} m…": "Gráfica activa · una fila cada {step} m…",
    "Whole tab · one row every {step} m…": "Pestaña completa · una fila cada {step} m…",
    "Save changes to ‘{n}’ before switching views?": "¿Guardar los cambios de «{n}» antes de cambiar de vista?",
    "Saved view ‘{n}’.": "Vista «{n}» guardada.",
    "Delete the saved view ‘{n}’? This cannot be undone.": "¿Eliminar la vista guardada «{n}»? Esta acción no se puede deshacer.",
    "Deleted view ‘{n}’.": "Vista «{n}» eliminada.",
    "Save changes to ‘{n}’ before closing?": "¿Guardar los cambios de «{n}» antes de salir?",
    "Remove the tab ‘{n}’ from this view?": "¿Quitar la pestaña «{n}» de esta vista?",
    "Could not update this chart ({error}).": "No se pudo actualizar la gráfica ({error}).",
    "Could not open ‘{file}’ ({err}). The file is unchanged. Showing the standard view.": "No se pudo abrir «{file}» ({err}). El archivo sigue intacto. Se muestra la vista inicial.",
    "Tab {n}": "Pestaña {n}",
    "Choose up to {n} channels per chart.": "Elige hasta {n} canales por gráfica.",
    "‘{n}’ is reserved for a built-in view. Choose another name.": "«{n}» es un nombre reservado. Elige otro nombre para la vista.",
    "A view named ‘{n}’ already exists. Replace it?": "Ya existe una vista llamada «{n}». ¿Reemplazarla?",
    "Could not delete the view ({err}).": "No se pudo eliminar la vista ({err}).",
    "Tab 1": "Pestaña 1",
    "Could not open the view ({err}).": "No se pudo abrir la vista ({err}).",
    "Could not update chart ‘{title}’ ({error}).": "No se pudo actualizar la gráfica «{title}» ({error}).",
    "Standard view": "Vista inicial",
    "Blank view": "Vista en blanco",
    "My charts": "Mis gráficas",
    "Graph 1": "Gráfica 1",
    "Pedals": "Pedales",
    "Pedal rates": "Velocidad de los pedales",
    "Overlap and coasting": "Solape y marcha por inercia",
    "Braking with steering input": "Frenada con giro",
    "Contact": "Contacto",
    "Longitudinal slip": "Deslizamiento longitudinal",
    "Slip angles": "Ángulos de deriva",
    "Tyre power loss": "Potencia disipada por neumático",
    "Tyre air temperature": "Temperatura del aire del neumático",
    "Loads": "Cargas",
    "Load distribution": "Reparto de carga",
    "Axle compression": "Compresión por eje",
    "Compression difference": "Compresión delantera − trasera",
    "Front wheel angles": "Giro de las ruedas delanteras",
    "Steering torque": "Par de dirección",
    "Steering rate": "Velocidad de dirección",
    "Steering reversals": "Correcciones de dirección",
    "Forces": "Fuerzas",
    "Longitudinal forces": "Fuerzas longitudinales",
    "Lateral forces": "Fuerzas laterales",
    "Drivetrain": "Transmisión",
    "Wheel rotation": "Giro de las ruedas",
    "Indicated and ground speed": "Velocímetro y velocidad sobre el suelo",
    "Select X first, then Y in Channels.": "En Canales, marca primero el eje X y después el Y.",
    "Tick channels in the side panel or use the pencil to choose them.": "Marca canales en el panel lateral o usa el lápiz para elegirlos.",
    # --- Telemetry tab: workbooks, worksheets and components ---------------
    "Title": "Título",
    "Graph": "Gráfica",
    "Bar": "Barras",
    "XY scatter": "Dispersión XY",
    "Overlay traces": "Superponer trazas",
    "Normalize traces (0–1)": "Normalizar trazas (0–1)",
    "X channel": "Canal X",
    "Y channel": "Canal Y",
    "{n} / {max} selected — over the limit.": "{n} / {max} seleccionados — por encima del límite.",
    "{n} / {max} selected.": "{n} / {max} seleccionados.",
    "An XY scatter needs one channel for each axis.": "Una dispersión XY necesita un canal para cada eje.",
    "Too many channels": "Demasiados canales",
    "lap mean": "media de la vuelta",
    "value at {where}": "valor en {where}",
    "The bars follow the cursor of the graphs: move it over a graph.": "Las barras siguen al cursor de las gráficas: muévelo sobre una gráfica.",
    "Overlaid": "Superpuestas",
    "Norm.": "Norm.",
    "(no channels)": "(sin canales)",
    "{first} (+{rest} more)": "{first} (+{rest} más)",
    "Save": "Guardar",
    "Save as…": "Guardar como…",
    "X-axis: ": "Eje X: ",
    "Distance": "Distancia",
    "Time": "Tiempo",
    "No laps selected": "Ninguna vuelta seleccionada",
    "Link X": "Enlazar X",
    "Zoom in": "Acercar",
    "Zoom out": "Alejar",
    "Reset zoom": "Restablecer zoom",
    "Export PNG…": "Exportar PNG…",
    "Export graph as PNG": "Exportar gráfica como PNG",
    "Export graph data as CSV": "Exportar datos de la gráfica como CSV",
    "No data to export in this view.": "No hay datos que exportar en esta vista.",
    "Export CSV…": "Exportar CSV…",
    "Export a table by distance as CSV": "Exportar una tabla por distancia como CSV",
    "A table by distance needs the x-axis set to Distance.": (
        "Una tabla por distancia necesita el eje X en Distancia."
    ),
    # --- the analysis pages (widgets/question_page.py, question_pages.py) ---
    "Reference: {lap}": "Referencia: {lap}",
    (
        "The lap the others are compared with. To fix one for this car and track, "
        "right-click a lap in the Captures panel."
    ): (
        "La vuelta con la que se comparan las demás. Para fijar una para este coche y "
        "circuito, haz clic derecho sobre una vuelta en el panel Capturas."
    ),
    # --- the summary page and its table of corners (widgets/corner_table.py) ---
    "Summary": "Resumen",
    "Analysis": "Análisis",
    "Included in averages": "Cuenta para las medias",
    "Counts for the best sectors": "Cuenta para los mejores sectores",
    "Corner by corner": "Curva a curva",
    "Distances are measured from the apex. Brackets compare with the reference lap.": (
        "Distancias respecto al vértice. Entre paréntesis, la diferencia con la referencia."
    ),
    "The numbered bands match the corners on the map. Compare entry speed, the lowest speed and how much speed each lap carries out onto the straight.": (
        "Las bandas numeradas coinciden con las curvas del mapa. Compara la velocidad de "
        "entrada, la mínima y la que se mantiene al salir a la recta."
    ),
    "Throttle and brake": "Acelerador y freno",
    "Read the two pedals together. The space between releasing the brake and picking up the throttle shows where the car rolls freely. Compare that stretch with the reference.": (
        "Lee los dos pedales juntos. El tramo entre soltar el freno y volver a acelerar "
        "muestra dónde el coche avanza por inercia. Compara su duración con la referencia."
    ),
    "The trace shows the angle of the steered wheels. Changes of direction within the same corner can reveal corrections. Compare them with speed and pedal use.": (
        "La línea indica el ángulo de las ruedas directrices. Los cambios de sentido dentro "
        "de una misma curva pueden señalar correcciones. Contrástalos con la velocidad y "
        "los pedales."
    ),
    "Corner": "Curva",
    "In [km/h]": "Entrada [km/h]",
    "Lowest [km/h]": "Mínima [km/h]",
    "Out [km/h]": "Salida [km/h]",
    "Brakes [m before]": "Frena [m antes]",
    "Slows [m before]": "Decelera [m antes]",
    "Of another car only its positions are known: no pedals, steering or gear.": (
        "De otro coche solo se conocen sus posiciones: sin pedales, volante ni marcha."
    ),
    "Full throttle [m after]": "A fondo [m después]",
    "same metre": "igual",
    "{n} m earlier": "{n} m antes",
    "{n} m later": "{n} m después",
    "About {title}": "Ayuda sobre {title}",
    "Corner {n} · Brakes {brake} · Full throttle {throttle}": (
        "Curva {n} · Frena {brake} · A fondo {throttle}"
    ),
    "The apex is where the bend is tightest. Both laps use the same point.": (
        "El vértice es el punto donde más se cierra la curva. Es el mismo para las dos vueltas."
    ),
    "Brakes measures metres before the apex at the first brake input above 2 %.": (
        "Frena indica cuántos metros antes del vértice empezaste a frenar. Se cuenta desde que pisas el freno más del 2 %."
    ),
    "Full throttle measures metres after the apex when the throttle reaches 98 % from minimum speed onwards. A negative value means before the apex.": (
        "A fondo indica cuántos metros después del vértice alcanzaste el 98 % de acelerador, "
        "contando desde la velocidad mínima. Un valor negativo significa que lo hiciste antes del vértice."
    ),
    "Earlier or later in brackets compares your pedal position on the track with the reference lap. A dash means no point was detected. Speeds show the difference in km/h.": (
        "«Antes» o «después» entre paréntesis compara el punto de la pista donde pisaste el pedal "
        "con el de la vuelta de referencia. Un guion indica que no se detectó. En las velocidades se compara en km/h."
    ),
    "Past the limit lists seconds of locking, wheelspin and sliding by axle. The two axles can slide together. Reaching the grip limit alone does not count.": (
        "Pasado el límite muestra los segundos de bloqueo, de patinaje y de deslizamiento lateral por eje. "
        "Los dos ejes pueden deslizar a la vez. Llegar al límite de agarre por sí solo no cuenta."
    ),
    "Time is the duration of this section. Δ shows time lost (+) or gained (−) against the reference.": (
        "Tiempo indica lo que tardaste en ese tramo. Δ muestra los segundos que perdiste (+) o ganaste (−) frente a la referencia."
    ),
    "At this distance, a positive value means time lost to the reference lap. A negative value means time gained.": (
        "Tiempo acumulado hasta este punto frente a la referencia. Un valor positivo indica tiempo perdido y uno negativo, tiempo ganado."
    ),
    "Past the limit [s]": "Pasado el límite [s]",
    "Δ ref [s]": "Δ ref. [s]",
    "Straights": "Rectas",
    "lock {seconds}": "bloq. {seconds}",
    "spin {seconds}": "pat. {seconds}",
    "front slide {seconds}": "desl. del. {seconds}",
    "rear slide {seconds}": "desl. tras. {seconds}",
    "Click a corner or select it and press Enter or Space to see it on the graphs and map.": (
        "Para ver una curva en las gráficas y en el mapa, haz clic en ella o selecciónala y pulsa Intro o la barra espaciadora."
    ),
    # --- the Observer tab and the page it serves (widgets/observer_tab.py) ---
    "Observer": "Observador",
    "Live timing, driver tracking and map in your browser. Read-only by default.": (
        "Tiempos, seguimiento de pilotos y mapa en directo. Solo lectura por defecto."
    ),
    "Browser access": "Acceso desde el navegador",
    "The observed driver's position and the number of cars in the standings.": (
        "Puesto del piloto observado y número de coches en la clasificación."
    ),
    "The lap of the observed driver. The leader may be on a different lap.": (
        "Vuelta del piloto observado. El líder puede ir en otra vuelta."
    ),
    "Last lap and gap to this driver's best lap in this session.": (
        "Última vuelta del piloto y diferencia con su mejor vuelta de esta sesión."
    ),
    "Personal best and gap to the fastest lap of the session.": (
        "Mejor vuelta del piloto y diferencia con la vuelta rápida de la sesión."
    ),
    "Personal best": "Mejor personal",
    "{gap} s to PB": "{gap} s a su mejor",
    "{gap} s to fastest": "{gap} s a la rápida",
    "Enable observer page": "Activar página del observador",
    "Spectator": "Espectador",
    "Director": "Realización",
    "LFS panel": "Panel LFS",
    "Tyres (F9)": "Gomas (F9)",
    "Damage (F10)": "Averías (F10)",
    "Cycle": "Alternar",
    "Off": "Apagar",
    "Choose the driver and view shown in LFS and the shared video.": "Elige el piloto y la vista que se verán en LFS y en el vídeo compartido.",
    "Auto": "Auto",
    "Chase": "Persecución",
    "Cockpit": "Cabina",
    "Camera control unavailable": "Control de cámara no disponible",
    "Watch": "Ver",
    "TV": "TV",
    "Shots": "Planos",
    "Front": "Frontal",
    "Side": "Lateral",
    "Low": "Rasante",
    "Choose captions": "Elegir rótulos",
    "Battle": "Lucha",
    "Captions": "Rótulos",
    "Show the standings, the driver on camera and its battle over the picture": "Muestra sobre la imagen la clasificación, el piloto en cámara y su lucha",
    "Trackside": "Pista",
    "Skip this camera": "Quitar esta cámara",
    "For a camera with something in front of it: it is not used again on this track": "Para una cámara con algo delante: no se vuelve a usar en este circuito",
    "Use all again": "Recuperar todas",
    "Use again the cameras skipped on this track": "Vuelve a usar las cámaras quitadas en este circuito",
    "Aerial": "Aérea",
    "Choose a driver": "Elegir piloto",
    "Driver ahead": "Piloto de delante",
    "Driver behind": "Piloto de detrás",
    "On camera": "En cámara",
    "Waiting for LFS": "Esperando a LFS",
    "Click {button} within five minutes and the video connects by itself. In a page that is already open, enter the code in the {view} panel on Session.": (
        "Pulsa «{button}» antes de cinco minutos y el vídeo se conecta solo. Si la página ya está abierta, introduce el código en el panel «{view}» de Sesión."
    ),
    "Hide floating controls": "Ocultar controles flotantes",
    "Share over the Internet": "Compartir por Internet",
    "Share the link privately. You can authorize two browsers, one at a time. Each has its own code and a 10-minute window to join.": "Envía el enlace en privado. Puedes autorizar dos navegadores, uno a uno. Cada uno tiene su propio código y 10 minutos para conectarse.",
    "Add device": "Añadir dispositivo",
    "Device 1": "Dispositivo 1",
    "Device 2": "Dispositivo 2",
    "Two devices authorized": "Dos dispositivos autorizados",
    "Waiting for browser": "Esperando al navegador",
    "Open the same link on the other device and request a new code.": "Abre el mismo enlace en el otro dispositivo y solicita un código nuevo.",
    "Guest code": "Código del invitado",
    "Authorize": "Autorizar",
    "Your guest clicks Request access and reads you the code. Enter it here and press Authorize within two minutes.": "Tu invitado pulsa «Solicitar acceso» y te dice el código. Escríbelo aquí y pulsa «Autorizar» en dos minutos.",
    "Private link for your guest": "Enlace privado para tu invitado",
    "1  ·  Creating your link…": "1  ·  Creando el enlace…",
    "2  ·  Link ready to share": "2  ·  Enlace listo para compartir",
    "3  ·  Enter the guest’s six digits here": "3  ·  Escribe aquí las seis cifras del invitado",
    "3  ·  Access requested. Enter the code here": "3  ·  Acceso solicitado. Introduce el código aquí",
    "Private connection": "Conexión privada",
    "Let my guest choose the LFS driver and camera": "Permitir que mi invitado elija el piloto y la cámara de LFS",
    (
        "A guest controls the shared camera. Clear the camera permission on their device to "
        "take back control."
    ): (
        "Un invitado controla la cámara. Para recuperarla, desmarca el permiso de cámara de "
        "su dispositivo."
    ),
    "Everyone sees the same view. Only one guest can control the camera at a time.": "Todos ven la misma imagen. Solo un invitado puede controlar la cámara a la vez.",
    "Available when LFS allows spectator cameras and capture is off.": "Disponible cuando LFS permita usar las cámaras de espectador y la captura esté detenida.",
    "Waiting for Cloudflare to publish the address. This can take several minutes.": "Esperando a que Cloudflare publique la dirección. Puede tardar varios minutos.",
    "Connecting to Cloudflare…": "Conectando con Cloudflare…",
    "Waiting for your approval": "Pendiente de tu autorización",
    "The address is still unavailable. Try Create private link again.": "La dirección sigue sin estar disponible. Vuelve a pulsar «Crear enlace privado».",
    "Invalid or expired code. Check with your guest.": "Código incorrecto o caducado. Compruébalo con el invitado.",
    "Include live game video": "Incluir vídeo del juego",
    "Up to 1080p at 30 fps, depending on the game window and the connection.": "Hasta 1080p a 30 FPS, según la ventana de juego y la conexión.",
    "Video requires the Windows video components.": "El vídeo requiere los componentes de vídeo para Windows.",
    "Create private link": "Crear enlace privado",
    "Copy private link": "Copiar enlace privado",
    "Choose cloudflared.exe": "Elegir cloudflared.exe",
    "Cloudflare connector (cloudflared.exe cloudflared-windows-amd64.exe)": "Conector de Cloudflare (cloudflared.exe cloudflared-windows-amd64.exe)",
    "Get cloudflared": "Descargar cloudflared",
    "Share timing, the map and driver tracking.": "Comparte tiempos, mapa y seguimiento.",
    "Only you direct the camera until you allow it.": (
        "Solo tú diriges la cámara hasta que des permiso."
    ),
    "The first device you authorize gets this permission as soon as LFS allows it. You can revoke it at any time.": (
        "El primer dispositivo que autorices recibe este permiso en cuanto LFS lo permita. Puedes retirarlo cuando quieras."
    ),
    "Invite my engineer before driving": "Invitar a mi ingeniero antes de salir a pista",
    "Your engineer sees fuel, tyres and driver inputs while you drive. Restarting a race keeps the link active. Closing Studio ends it.": "Tu ingeniero ve el combustible, los neumáticos y los mandos mientras conduces. El enlace se mantiene al reiniciar la carrera y se cierra al salir de Studio.",
    "The guest disconnected. Create a new link to share again.": "El invitado se ha desconectado. Crea otro enlace para volver a compartir.",
    "Disconnect": "Desconectar",
    "Disconnect from Observer? You’ll need the host’s approval to join again.": "¿Desconectarte del Observador? Necesitarás la aprobación del anfitrión para volver a entrar.",
    "Waiting for the driver": "Esperando al piloto",
    "Connection lost. Retrying…": "Conexión perdida. Reintentando…",
    "Could not disconnect. Try again.": "No se ha podido desconectar. Vuelve a intentarlo.",
    "You’ve disconnected from Observer.": "Te has desconectado del Observador.",
    "Cloudflare carries the Observer page and data. Direct video shares both public IP addresses and may be blocked by some networks.": "La página y los datos del Observador pasan por Cloudflare. El vídeo directo comparte las IP públicas de ambos y algunas redes lo bloquean.",
    "Disable local network access before inviting a remote guest.": "Desactiva el acceso desde la red local antes de invitar a alguien por Internet.",
    "Stop local video sharing first.": "Detén primero el vídeo compartido en local.",
    "Choose the latest official cloudflared executable.": "Elige la última versión oficial de cloudflared.",
    "Creating a temporary link…": "Creando un enlace temporal…",
    "Send the link privately via Discord or Telegram": "Envía el enlace en privado por Discord o Telegram",
    "This invitation expired. Create a new link.": "La invitación ha caducado. Crea un enlace nuevo.",
    "Waiting for the authorized browser…": "Esperando al navegador autorizado…",
    "Video with audio": "Vídeo con sonido",
    "Video without audio": "Vídeo sin sonido",
    "Guest connected": "Invitado conectado",
    "Link closed. Create a new invitation to share again.": "Enlace cerrado. Crea una invitación nueva para volver a compartir.",
    "Could not create a protected link. Check cloudflared and the connection.": "No se ha podido crear un enlace protegido. Comprueba cloudflared y la conexión.",
    "Sharing stopped. The session, mode or connection changed.": "Se ha dejado de compartir por un cambio de sesión, modo o conexión.",
    "Waiting for verified driver telemetry.": "Esperando la telemetría verificada del piloto.",
    "Select cloudflared on the game PC. Your guest only needs a browser.": "Selecciona cloudflared en el PC del juego. El invitado solo necesita un navegador.",
    "The guest can see the game window, including LFS menus and chat.": "El invitado podrá ver la ventana del juego, incluidos los menús y el chat de LFS.",
    "Watch Live for Speed live. Connecting video shares your public IP address with the host. Timing works without video.": "Sigue la carrera en directo. Al conectar el vídeo compartes tu dirección IP pública con el anfitrión. Puedes consultar los tiempos sin vídeo.",
    "Watch live": "Ver en directo",
    "Could not connect directly to the host. Check both networks or try again. Timing continues.": "No se ha podido conectar directamente con el anfitrión. Revisa ambas redes o vuelve a intentarlo. El cronometraje sigue activo.",
    "This device is disconnected. Ask the host to invite you again.": "Este dispositivo se ha desconectado. Pide al anfitrión que te invite de nuevo.",
    "Video requires a browser with WebRTC. Timing continues.": "El vídeo requiere un navegador compatible con WebRTC. El cronometraje sigue activo.",
    "The host could not check a public IPv4 address for this browser. Turn off any VPN, proxy or WebRTC blocking, or try another browser or network. Timing continues.": "El anfitrión no ha podido comprobar una dirección IPv4 pública de este navegador. Desactiva la VPN, el proxy o el bloqueo de WebRTC, o prueba con otro navegador u otra red. El cronometraje sigue activo.",
    "The host's PC found no public address for the video. The host should check for a VPN or a firewall that blocks UDP. Timing continues.": "El PC del anfitrión no ha encontrado una dirección pública para el vídeo. El anfitrión debe revisar si una VPN o un cortafuegos bloquea UDP. El cronometraje sigue activo.",
    "The host's PC could not capture the Live for Speed window. It must be open and not minimized. Timing continues.": "El PC del anfitrión no ha podido capturar la ventana de Live for Speed. Debe estar abierta y sin minimizar. El cronometraje sigue activo.",
    "Video did not connect: the host's network uses a different public port for each destination, which direct video rarely gets through. Timing continues.": "El vídeo no ha conectado: la red del anfitrión usa un puerto público distinto para cada destino, y el vídeo directo rara vez lo atraviesa. El cronometraje sigue activo.",
    "The video connection was lost. Try again. Timing continues.": "Se ha perdido la conexión del vídeo. Vuelve a intentarlo. El cronometraje sigue activo.",
    "The host is not sharing audio.": "El anfitrión no comparte audio.",
    "Follow on map": "Seguir en el mapa",
    "Launch LFS for spectating": "Iniciar LFS como espectador",
    "Choose LFS.exe": "Elegir LFS.exe",
    "Live sessions and replays. Starts LFS with Studio’s InSim port.": "Directo y repeticiones. Abre LFS con el puerto de InSim de Studio.",
    "Show pedals in LFS": "Mostrar pedales en LFS",
    "Hide chase mirror": "Ocultar retrovisor de persecución",
    "Studio applies only the selected options available in cfg.txt and restores them when LFS closes.": "Studio aplica solo las opciones marcadas que existan en cfg.txt y las restaura al cerrar LFS.",
    "Cockpit and Chase show the pedals. TV and Aerial hide them.": "Cabina y Persecución muestran los pedales. TV y Aérea los ocultan.",
    "Cockpit mirrors stay unchanged.": "Los retrovisores de cabina se mantienen intactos.",
    "Restore the pending setting before choosing another LFS installation.": "Restaura el ajuste pendiente antes de elegir otra instalación de LFS.",
    "Set the InSim host to this PC first.": "Configura este equipo como servidor de InSim.",
    "Choose the local LFS.exe file.": "Elige el archivo LFS.exe de este equipo.",
    "Studio could not save the LFS path.": "Studio no ha podido guardar la ruta de LFS.",
    "Stop capture before launching LFS.": "Detén la captura antes de iniciar LFS.",
    "Studio could not start the LFS helper.": "Studio no ha podido iniciar el asistente de LFS.",
    "Checking for a pending LFS setting restore…": "Comprobando si queda algún ajuste de LFS por restaurar…",
    "Select a live session or a replay in LFS.": "Elige una sesión en directo o una repetición en LFS.",
    "The original LFS setting has been restored.": "Se ha restaurado el ajuste original de LFS.",
    "Another Studio helper is already watching LFS.": "Otra instancia de Studio ya supervisa el cierre de LFS.",
    "LFS is already open. Close it before using this button.": "LFS ya está abierto. Ciérralo antes de usar este botón.",
    "Studio could not verify that LFS is closed.": "Studio no ha podido comprobar si LFS está cerrado.",
    "Check the selected LFS.exe and the InSim port.": "Comprueba el archivo LFS.exe seleccionado y el puerto de InSim.",
    "LFS could not start. Check the selected LFS.exe.": "No se ha podido iniciar LFS. Comprueba el LFS.exe seleccionado.",
    "OutGauge was changed separately. Studio kept the new value.": "Se ha modificado OutGauge por otra vía. Studio ha respetado el nuevo valor.",
    "Could not restore the LFS setting. Check cfg.txt with LFS closed and retry.": "No se ha podido restaurar el ajuste de LFS. Con LFS cerrado, revisa cfg.txt y vuelve a intentarlo.",
    "Check the pending setting in cfg.txt before restarting LFS.": "Comprueba el ajuste pendiente en cfg.txt antes de volver a iniciar LFS.",
    "Driver inputs": "Mandos",
    "Spectator timing only needs InSim. On Windows, Observer → Launch LFS for spectating enables it automatically.": "Para seguir el cronometraje como espectador basta con InSim. En Windows, Observador → Iniciar LFS como espectador lo activa automáticamente.",
    "Fastest lap": "Vuelta rápida",
    "Pole": "Pole",
    "Ahead of personal best at the last split": "Mejora su mejor vuelta en el último parcial",
    "Behind personal best at the last split": "Pierde frente a su mejor vuelta en el último parcial",
    "Brake": "Freno",
    "Angle of the front wheels in degrees, with an arrow to the side they turn to. The drawing turns four times as far, so that you see small corrections.": "Ángulo de las ruedas delanteras en grados, con una flecha hacia el lado al que giran. El dibujo gira el cuádruple para que veas las correcciones pequeñas.",
    "Monitor": "Monitor",
    "Driver view": "Vista del piloto",
    "Select cockpit view in LFS and choose the game window. Watch live at up to 1080p and 30 fps. Stop video at any time without interrupting telemetry.": "Selecciona la vista de cabina en LFS y elige la ventana del juego. Verás el directo hasta 1080p y 30 FPS. Puedes detener el vídeo sin interrumpir la telemetría.",
    "For local video, click Studio → Observer → Share LFS video on the PC running LFS. Enter the six-digit code shown in Studio here.": "Para ver el vídeo en la red local, pulsa Studio → Observador → Compartir vídeo de LFS en el PC del juego. Escribe aquí las seis cifras que muestra Studio.",
    "Video help": "Ayuda de vídeo",
    "Video code": "Código de vídeo",
    "One device per code. You have five minutes to connect.": "Un dispositivo por código. Tienes cinco minutos para conectarte.",
    "Check the code in Studio. If it has expired, share again for a new one.": "Comprueba el código en Studio. Si ha caducado, vuelve a compartir para obtener otro.",
    "Already paired. Stop video in Studio and share again to switch devices.": "Ya hay un dispositivo conectado. Para cambiarlo, detén el vídeo en Studio y vuelve a compartir.",
    "Too many attempts. Wait 30 seconds and check the code in Studio.": "Demasiados intentos. Espera 30 segundos y comprueba el código en Studio.",
    "Ask your engineer": "Pregunta a tu ingeniero",
    "Ask your engineer…": "Preguntar a tu ingeniero…",
    "Connect your own assistant and ask it about your laps and your races.": "Conecta tu propio asistente y pregúntale por tus vueltas y tus carreras.",
    "Engineer's button": "Botón del ingeniero",
    "Close (Esc)": "Cerrar (Esc)",
    "{name} is asking to read your laps.": "{name} pide permiso para leer tus vueltas.",
    "Allow": "Permitir",
    "Not now": "Ahora no",
    "Or install the plugin": "O instala el complemento",
    "Looking for the assistants on this PC…": "Buscando los asistentes de este PC…",
    "Your own assistant answers, with your laps in front of it. Which one do you use?": "Contesta tu propio asistente, con tus vueltas delante. ¿Cuál usas?",
    "Your own assistant answers, with your laps in front of it. None of these is on this PC yet: {names}. The web page of an assistant cannot read your laps.": "Contesta tu propio asistente, con tus vueltas delante. En este PC no está todavía ninguno de estos: {names}. La página web de un asistente no puede leer tus vueltas.",
    "Its app for Windows, or Codex": "Su aplicación para Windows, o Codex",
    "Its app for Windows": "Su aplicación para Windows",
    "In VS Code or in a terminal": "En VS Code o en un terminal",
    "Google's, with Gemini": "El de Google, con Gemini",
    "In VS Code, its app or a terminal": "En VS Code, en su aplicación o en un terminal",
    "Cursor, with its new name": "Cursor, con su nuevo nombre",
    "With models that run on this PC": "Con modelos que funcionan en este PC",
    "Another assistant": "Otro asistente",
    "See how": "Ver cómo",
    "In use": "En uso",
    "It will be able to read your laps and the live session and to open them in Studio, never to change them. What it reads goes to its provider, like what you write to it.": "Podrá leer tus vueltas y la sesión en directo y abrirlas en Studio, nunca cambiarlas. Lo que lea se envía a su proveedor, como lo que le escribes.",
    "The settings of {name} are not as expected. Nothing was changed in them.": "Los ajustes de {name} no son como se esperaba. No se ha cambiado nada en ellos.",
    "The settings of {name} could not be saved.": "No se han podido guardar los ajustes de {name}.",
    "{name} could not do it: {detail}": "{name} no ha podido hacerlo: {detail}",
    "If your assistant takes MCP servers, add this one in its settings. Then close it and open it again.": "Si tu asistente admite servidores MCP, añade este en sus ajustes. Después ciérralo y ábrelo otra vez.",
    "Settings for your assistant": "Ajustes para tu asistente",
    "Copy": "Copiar",
    "Done": "Hecho",
    "One step left: quit {name} completely, also with a right click on its icon next to the clock if it has one, and open it again.": "Falta un paso: cierra {name} del todo, también con clic derecho en su icono junto al reloj si lo tiene, y ábrelo otra vez.",
    "One step left: open a chat in {name}, press the hammer and switch on {entry}.": "Falta un paso: abre un chat en {name}, pulsa el martillo y enciende {entry}.",
    "One step left: close your assistant and open it again.": "Falta un paso: cierra tu asistente y ábrelo otra vez.",
    "{name} no longer has the connection in its settings.": "{name} ya no tiene la conexión en sus ajustes.",
    "Connect again": "Volver a conectar",
    "It can read all you have recorded, open or not.": "Puede leer todo lo que has grabado, esté abierto o no.",
    "It can read this session as it goes, and all you have recorded.": "Puede leer esta sesión en directo y todo lo que has grabado.",
    "On screen: {lap}": "En pantalla: {lap}",
    "Lap {n}": "Vuelta {n}",
    "Write your question…": "Escribe tu pregunta…",
    "Your question": "Tu pregunta",
    "Ask": "Preguntar",
    "{name} opens with the question typed, and you send it.": "Se abre {name} con la pregunta escrita y la envías tú.",
    "The question is copied for you to paste it in {name}.": "La pregunta se copia para que la pegues en {name}.",
    "The question is copied for you to paste it in your assistant.": "La pregunta se copia para que la pegues en tu asistente.",
    "{name} is opening with your question. Send it there.": "Se está abriendo {name} con tu pregunta. Envíala allí.",
    "Your question is copied. Paste it in {name}.": "Tu pregunta está copiada. Pégala en {name}.",
    "Your question is copied. Paste it in your assistant.": "Tu pregunta está copiada. Pégala en tu asistente.",
    "Last question: {time}.": "Última pregunta: {time}.",
    "Change assistant": "Cambiar de asistente",
    "Where do I lose time?": "¿Dónde pierdo tiempo?",
    "I have a lap open in LFS Race Engineer. Where do I lose time in it, and what should I do differently?": "Tengo una vuelta abierta en LFS Race Engineer. ¿Dónde pierdo tiempo en ella y qué debería hacer de otra manera?",
    "Compare it with my best": "Compárala con mi mejor",
    "Compare the lap I have open in LFS Race Engineer with my best one with the same car and track. What changes between them?": "Compara la vuelta que tengo abierta en LFS Race Engineer con mi mejor vuelta con el mismo coche y en el mismo circuito. ¿Qué cambia entre las dos?",
    "How is the stint going?": "¿Cómo va la tanda?",
    "Look in LFS Race Engineer at the stint of the lap I have open. How do the pace, the tyres and the fuel hold up?": "Mira en LFS Race Engineer la tanda de la vuelta que tengo abierta. ¿Cómo aguantan el ritmo, los neumáticos y el combustible?",
    "Where can I improve most?": "¿En qué puedo mejorar más?",
    "Go over everything I have recorded in LFS Race Engineer. Where can I improve most as a driver?": "Repasa todo lo que tengo grabado en LFS Race Engineer. ¿En qué puedo mejorar más como piloto?",
    "Which corners cost me time?": "¿Qué curvas me cuestan tiempo?",
    "Look in LFS Race Engineer at the laps of my last stint. In which corners do I keep losing time, and why?": "Mira en LFS Race Engineer las vueltas de mi última tanda. ¿En qué curvas pierdo tiempo una y otra vez, y por qué?",
    "What should I practise?": "¿Qué debería practicar?",
    "From what I have recorded in LFS Race Engineer, what should I practise today?": "Según lo que tengo grabado en LFS Race Engineer, ¿qué debería practicar hoy?",
    "How am I doing?": "¿Cómo voy?",
    "Look in LFS Race Engineer at the session I am driving. How am I doing, and what are the drivers around me doing?": "Mira en LFS Race Engineer la sesión que estoy corriendo. ¿Cómo voy y qué hacen los pilotos que tengo cerca?",
    "When should I stop?": "¿Cuándo paro?",
    "With the live data of LFS Race Engineer, when should I make my pit stop, and what should I change in it?": "Con los datos en directo de LFS Race Engineer, ¿cuándo me conviene parar en boxes y qué debería cambiar en la parada?",
    "How fast are the others?": "¿Qué ritmo llevan los demás?",
    "Look in LFS Race Engineer at the pace of the cars ahead of me and behind me in this session. How does it compare with mine?": "Mira en LFS Race Engineer el ritmo de los coches que llevo delante y detrás en esta sesión. ¿Cómo es comparado con el mío?",
    "Connect": "Conectar",
    "Connected": "Conectado",
    "Connecting…": "Conectando…",
    "Share video": "Compartir vídeo",
    "Share video and audio": "Compartir vídeo y audio",
    "Stop sharing": "Dejar de compartir",
    "Enter this code on one trusted device to watch live with any audio you included.": "Introduce este código en un dispositivo de confianza para ver el directo con el audio que hayas incluido.",
    "Video link unavailable. Check the local network and use a new code.": "Enlace de vídeo no disponible. Comprueba la red local y usa un código nuevo.",
    "Choose the Live for Speed window. Video stays on this PC until you share it. Live sessions keep up to three minutes in memory.": "Elige la ventana de Live for Speed. El vídeo se queda en este equipo hasta que lo compartas. En directo se conservan hasta tres minutos en memoria.",
    "Show LFS window": "Ver ventana de LFS",
    "Stop video": "Detener vídeo",
    "Share LFS video": "Compartir vídeo de LFS",
    "Stop sharing in the browser before starting another video.": "Deja de compartir desde el navegador antes de iniciar otro vídeo.",
    "Video code  {code}": "Código de vídeo  {code}",
    "Open the address above on one device. In the {view} panel on Session, enter the code and press Connect within five minutes.": "Abre la dirección de arriba en un dispositivo. En Sesión, introduce el código en el panel «{view}» y pulsa «Conectar» antes de cinco minutos.",
    "One device paired. To switch devices, stop video and share again.": "Un dispositivo vinculado. Para cambiarlo, detén el vídeo y vuelve a compartir.",
    "If switching windows silences the game, enable “Sound when window is inactive” in the LFS sound options.": "Si el juego deja de sonar al cambiar de ventana, activa el sonido en segundo plano en las opciones de sonido de LFS («Sound when window is inactive»).",
    "Choose whether to include audio, then share LFS video to get a one-use code. Timing works without a code.": "Elige si quieres audio y pulsa «Compartir vídeo de LFS» para obtener un código de un solo uso. Para ver los tiempos no hace falta código.",
    "Back 10 seconds": "Retroceder 10 segundos",
    "Forward 10 seconds": "Avanzar 10 segundos",
    "Resume playback": "Reanudar reproducción",
    "Pause playback": "Pausar reproducción",
    "Slow motion": "Cámara lenta",
    "Playback position": "Posición de reproducción",
    "Delayed": "En diferido",
    "Playing earlier footage. Return to live to control the LFS camera.": "Viendo imágenes anteriores. Vuelve al directo para controlar la cámara de LFS.",
    "Live": "Directo",
    "Return to live": "Volver al directo",
    "Replay the lead-up to this event for {driver}": "Ver los instantes previos a esta acción de {driver}",
    "Focus in LFS": "Enfocar en LFS",
    "Permission needed": "Falta permiso",
    "To direct from this PC, choose Spectator in Studio with capture stopped and click {button}.": (
        "Para dirigir desde este PC, elige «Espectador» en Studio con la captura detenida y pulsa «{button}»."
    ),
    "To direct from this device, tick {permission} in Studio, click {copy} and open that link here.": (
        "Para dirigir desde este dispositivo, marca «{permission}» en Studio, pulsa «{copy}» y abre aquí ese enlace."
    ),
    "The host can let this device choose the driver and the camera from Studio.": (
        "El anfitrión puede permitir desde Studio que este dispositivo elija el piloto y la cámara."
    ),
    "Window sharing is unavailable. Try Chrome or Edge on the PC running LFS.": "No se puede compartir una ventana. Prueba Chrome o Edge en el PC donde se ejecuta LFS.",
    "No window was shared.": "No se ha compartido ninguna ventana.",
    "Choose the LFS window instead of a screen or browser tab.": "Selecciona la ventana de LFS. Las pantallas y las pestañas no se admiten.",
    "Video unavailable. Keep LFS open in windowed mode and try again.": "Vídeo no disponible. Mantén LFS abierto en modo ventana y vuelve a intentarlo.",
    "Window sharing ended.": "Se ha dejado de compartir la ventana.",
    "Live video only. This browser could not buffer the last three minutes.": "Solo vídeo en directo. El navegador no ha podido conservar los últimos tres minutos.",
    "That moment has left the buffer. Back to live.": "Ese momento ya no está disponible. Se ha vuelto al directo.",
    "LFS did not confirm the change": "LFS no confirmó el cambio",
    "No active alerts": "Sin avisos activos",
    "Close camera panel": "Cerrar el panel de cámara",
    "First timed lap": "Primera vuelta cronometrada",
    "Covering the field": "Repaso de la parrilla",
    "Battle for P{pos}": "Lucha por P{pos}",
    "Pit lane": "Boxes",
    "Allow camera control": "Permitir control de cámara",
    "Allow next pit stop instructions (F12)": "Permitir instrucciones para la próxima parada (F12)",
    "Let this engineer manage my pit stops (F12)": "Permitir que este ingeniero configure mis paradas (F12)",
    "In a relay race, permission pauses in pit lane and during other drivers' turns.": "En una carrera de relevos, el permiso se pausa en el carril de boxes y mientras conduce otro piloto.",
    "Driver swap. Your engineer sees public timing only until you return.": "Relevo. Tu ingeniero solo ve los tiempos públicos hasta que vuelvas al volante.",
    "Driver change": "Cambio de piloto",
    "Driver swap · Public timing": "Relevo · Tiempos públicos",
    "Tick this before you open the page to manage your next stop on this PC. Share the link only with your engineer. Anyone with the link can send instructions to LFS for your next stop.": (
        "Marca la casilla antes de abrir la página para gestionar tu próxima parada en este PC. Envía el enlace solo a tu ingeniero. Quien lo tenga puede enviar instrucciones a LFS para tu próxima parada."
    ),
    "One device at a time. Changes go directly to LFS.": "Un dispositivo a la vez. Los cambios se envían directamente a LFS.",
    "Copy pit control link": "Copiar enlace de control de boxes",
    "Check the full tank capacity before converting percentages to litres.": "Confirma la capacidad del depósito lleno antes de convertir porcentajes a litros.",
    "Full tank for {car}: {litres} L": "Depósito lleno del {car}: {litres} L",
    "Copy control link": "Copiar enlace de control",
    "Ticked when you open the page on this PC. To direct from another device, share the control link only with someone you trust. Untick to revoke both.": (
        "Se marca al abrir la página en este PC. Para dirigir desde otro dispositivo, comparte el enlace de control solo con alguien de confianza. Desmarca la casilla para revocar ambos accesos."
    ),
    "To control the camera, enable the Observer page with capture stopped.": (
        "Para controlar la cámara, activa la página del Observador con la captura detenida."
    ),
    "Ticked when you open the page on this PC. Guests need separate permission.": (
        "Se marca al abrir la página en este PC. Los invitados necesitan permiso aparte."
    ),
    "Cars": "Coches",
    "Object": "Objeto",
    "Yellow flag": "Bandera amarilla",
    "Blue flag": "Bandera azul",
    "Spectate in LFS with InSim enabled and capture stopped.": "Entra como espectador en LFS con InSim activo y la captura detenida.",
    "Open the interactive camera panel over LFS. Join as a spectator with InSim enabled. No capture or browser is needed.": "Abre el panel interactivo sobre LFS. Entra como espectador y activa InSim. Funciona sin captura ni navegador.",
    "Viewing mode": "Modo de observación",
    "LFS launch options": "Opciones de inicio de LFS",
    "Video and audio": "Vídeo y audio",
    "Local permissions": "Permisos locales",
    (
        "Enable the Observer page to open it on this PC, share it on your network or "
        "create a private Internet link."
    ): (
        "Activa la página para abrirla en este PC, compartirla en tu red o crear un "
        "enlace privado por Internet."
    ),
    "Available when Studio detects you driving in LFS.": (
        "Disponible cuando Studio detecte que pilotas en LFS."
    ),
    "Start capture to enable Race engineer.": (
        "Inicia la captura para habilitar Ingeniero de carrera."
    ),
    "Race engineer": "Ingeniero de carrera",
    "Public timing and tracking for up to four drivers. Works while driving or spectating in LFS, without starting a capture.": "Tiempos públicos y seguimiento de hasta cuatro pilotos. Puedes usarlo tanto si pilotas como si eres espectador en LFS. No hace falta iniciar una captura.",
    (
        "Share your telemetry and optional cockpit video. You can invite your engineer "
        "before you drive."
    ): (
        "Comparte tu telemetría y, si quieres, el vídeo de cabina. Puedes invitar a tu "
        "ingeniero antes de salir a pista."
    ),
    "Join a session in LFS and enable InSim. No capture is required.": "Entra en una sesión de LFS y activa InSim. No hace falta iniciar una captura.",
    "InSim connected": "InSim conectado",
    "Waiting for drivers on track.": "Esperando a que salgan pilotos a pista.",
    "Allow access from my local network": "Permitir el acceso desde mi red local",
    "If enabled, anyone on your network can view the page without a password. Windows may ask for permission.": (
        "Si lo permites, cualquier persona de tu red podrá ver la página sin contraseña. Windows puede pedir permiso."
    ),
    "Open in browser": "Abrir en el navegador",
    "Page address": "Dirección de la página",
    "Local network": "Red local",
    "Copied": "Copiado",
    "Copy address": "Copiar dirección",
    "Copy addresses": "Copiar direcciones",
    "No local network address found. The address above works on this computer.": (
        "No se encontró una dirección de red local. La dirección que aparece arriba funciona en este equipo."
    ),
    "Inactive": "Inactiva",
    "Enable the page to follow the session in a browser.": "Activa la página para seguir la sesión desde un navegador.",
    "Enable InSim in LFS for public timing. To share your telemetry, also start capture. Overlay-only mode works too.": (
        "Activa InSim en LFS para ver los tiempos públicos. Para compartir tu telemetría, inicia también la captura. Sirve el modo de solo overlay."
    ),
    "Data paused": "Datos en pausa",
    "The browser is showing the last update. Waiting for fresh data.": (
        "El navegador muestra la última actualización mientras se esperan datos nuevos."
    ),
    "Available": "Disponible",
    "Not served": "Desactivado",
    "Not available: {error}": "No disponible: {error}",
    "It opens on this computer only.": "Solo se abre en este ordenador.",
    "On this computer, use {local}": "En este ordenador, usa {local}",
    "Live timing · LFS Race Engineer": "Tiempos en directo · LFS Race Engineer",
    "Classification": "Posiciones",
    "Click to locate · Right-click to mark": "Clic para localizar · Clic derecho para marcar",
    "Tap to locate · Hold to mark": "Toca para localizar · Mantén pulsado para marcar",
    "Mark as {side}": "Marcar como {side}",
    "Clear {side}": "Quitar de {side}",
    "Improving laps": "Vueltas en mejora",
    "Cumulative time at the latest split compared with the same point on the reference lap.": "Tiempo acumulado en el último parcial frente al mismo punto de la vuelta de referencia.",
    "vs pole": "con la pole",
    "vs PB": "con su mejor",
    "Highlights only": "Solo destacados",
    "No highlights in recent events": "Sin destacados entre los últimos sucesos",
    "No events recorded yet": "Todavía no hay sucesos",
    "Actions unavailable": "Acciones no disponibles",
    "sets the fastest race lap in {time}": "marca la vuelta rápida de carrera en {time}",
    "takes provisional pole with {time}": "marca la pole provisional en {time}",
    "sets the fastest practice time with {time}": "marca el mejor tiempo de la práctica en {time}",
    "improves their personal best to {time}": "mejora su tiempo personal a {time}",
    "completes a lap in {time}": "completa una vuelta en {time}",
    "completes S{sector} in {time} s": "completa el S{sector} en {time} s",
    "takes the race lead": "se pone en cabeza de la carrera",
    "enters the pit lane": "entra en boxes",
    "leaves the pit lane": "sale de boxes",
    "records pit stop {number}": "registra su parada número {number}",
    "receives a penalty ({penalty})": "recibe una sanción ({penalty})",
    "no longer has a listed penalty ({penalty})": "ya no figura con la sanción ({penalty})",
    "makes contact with another car": "tiene un contacto con otro coche",
    "hits an object": "golpea un objeto",
    "makes contact with the wall": "toca el muro",
    "relative speed {speed} km/h": "velocidad relativa de {speed} km/h",
    "starts repairs in the pits": "inicia reparaciones en boxes",
    "finishes a pit stop with repairs": "termina una parada con reparaciones",
    "retires from the session": "abandona la sesión",
    "goes off course": "se sale del trazado",
    "receives a blue flag": "recibe bandera azul",
    "is no longer shown a blue flag": "deja de recibir bandera azul",
    "is marked by a yellow flag": "aparece señalado con bandera amarilla",
    "is no longer marked by a yellow flag": "deja de estar señalado con bandera amarilla",
    "takes the chequered flag": "recibe la bandera a cuadros",
    "takes the chequered flag in P{pos}": "recibe la bandera a cuadros en P{pos}",
    "Grid P{pos}": "Salida P{pos}",
    "Driver tracking": "Seguimiento",
    "Mark drivers on the map or in {view} to follow them here.": (
        "Marca pilotos en el mapa o en {view} para seguirlos aquí."
    ),
    "Map": "Mapa",
    "Drive-through penalty": "Sanción de paso por boxes",
    "Stop-go penalty": "Sanción de parada y salida en boxes",
    "Time penalty {time}": "Sanción de tiempo {time}",
    "Followed on map": "En seguimiento en el mapa",
    "Car contact": "Contacto entre coches",
    "Object hit": "Impacto con un objeto",
    "Wall contact": "Contacto con el muro",
    "Light": "Leve",
    "Moderate": "Moderado",
    "Strong": "Fuerte",
    "Closing speed {speed} km/h": "Acercamiento {speed} km/h",
    "Off course": "Fuera del trazado",
    "Retired": "Abandono",
    "front": "frontal",
    "rear": "trasera",
    "front left": "delantera izquierda",
    "front right": "delantera derecha",
    "rear left": "trasera izquierda",
    "rear right": "trasera derecha",
    "minor bodywork": "reparación menor de carrocería",
    "major bodywork": "reparación mayor de carrocería",
    "Engine damage": "Daños en el motor",
    "Severe engine damage": "Daños graves en el motor",
    "Oil pressure warning": "Aviso de presión de aceite",
    "Battery warning": "Aviso de batería",
    "Low fuel": "Reserva de combustible",
    "Full map": "Mapa global",
    "Observed driver": "Piloto observado",
    "Gap": "Dif.",
    "Interval": "Intervalo",
    "Diff.": "Dif.",
    "Pits": "Boxes",
    "laps": "vueltas",
    "Qualifying": "Clasificación",
    "Practice": "Práctica",
    "Lap {lap} of {total}": "Vuelta {lap} de {total}",
    "Fastest lap {time} · {who}": "Vuelta rápida {time} · {who}",
    "Pole {time} · {who}": "Pole {time} · {who}",
    "Session best {time} · {who}": "Mejor tiempo {time} · {who}",
    "live": "en directo",
    "Replay": "Repetición",
    "Paused": "En pausa",
    "Waiting for the session…": "Esperando a la sesión…",
    "Waiting for track or car positions…": "Esperando el trazado o la posición de los coches…",
    "No signal from the application": "Sin señal de la aplicación",
    "TRACK CLEAR": "PISTA LIBRE",
    "YELLOW FLAG": "BANDERA AMARILLA",
    "CHEQUERED FLAG": "BANDERA A CUADROS",
    "Ahead": "Delante",
    "Behind": "Detrás",
    "Leader": "Líder",
    "To leader {gap}": "Al líder {gap}",
    "Session best": "Mejor de la sesión",
    "To session best {gap}": "A la mejor {gap}",
    "Finish ≈ {margin} laps": "Meta ≈ {margin} v",
    "Performance": "Rendimiento",
    "3-lap avg.": "Media 3 v",
    "Front {change}": "Delante {change}",
    "Rear {change}": "Detrás {change}",
    "Left {change}": "Izquierda {change}",
    "Right {change}": "Derecha {change}",
    "Strategy": "Estrategia",
    "Avg. / lap": "Media / vuelta",
    "Range": "Autonomía",
    "{change}/lap": "{change}/v",
    "Against the driver's best lap, at this point of the track": "Frente a la mejor vuelta del piloto, en este punto del circuito",
    "Previous best": "Mejor previa",
    "Sectors (s)": "Sectores (s)",
    "S{n}": "S{n}",
    "Current lap in bright text, previous lap dimmed": "Vuelta actual en claro, vuelta anterior atenuada",
    "This lap": "Esta vuelta",
    "against the best": "frente a la mejor",
    "IN THE PITS": "EN BOXES",
    "FINISHED": "HA TERMINADO",
    "First place": "Primer puesto",
    "Second place": "Segundo puesto",
    "Third place": "Tercer puesto",
    "Other cars": "Otros coches",
    "Lapped by leader": "Doblado por el líder",
    # --- the lap fixed as reference (widgets/captures_dock.py) ---
    "Use as the reference lap": "Usar como vuelta de referencia",
    "Stop using it as the reference lap": "Dejar de usarla como vuelta de referencia",
    "Only a whole lap of a known car and track can be one.": (
        "Solo puede serlo una vuelta completa de un coche y un circuito conocidos."
    ),
    "Reference lap for this car and track.": ("Vuelta de referencia de este coche y circuito."),
    "Lap:": "Vuelta:",
    "The lap the figures describe.": "La vuelta que describen las cifras.",
    "Select a lap in the Captures panel.": "Selecciona una vuelta en el panel Capturas.",
    "ref {value}": "ref. {value}",
    "neutral": "neutro",
    "understeer": "subviraje",
    "oversteer": "sobreviraje",
    "Handling balance": "Balance",
    "At the limit": "Al límite de agarre",
    "Studio uses the LFS lap time when valid. Otherwise it measures the lap from the recording.": (
        "Studio usa el tiempo de vuelta de LFS si es válido. Si falta o no es válido, lo "
        "calcula a partir de la captura."
    ),
    "Highest speed over the ground during the lap. Studio uses the speedometer if ground speed is unavailable.": (
        "Velocidad máxima respecto al suelo durante la vuelta. Si falta ese dato, Studio usa "
        "el velocímetro."
    ),
    "Percentage of lap time with the throttle at 98 % or more.": (
        "Porcentaje del tiempo de vuelta con el acelerador al 98 % o más."
    ),
    "Percentage of lap time with the brake pedal pressed beyond 2 %.": (
        "Porcentaje del tiempo de vuelta con el pedal de freno pisado más del 2 %."
    ),
    "Percentage of lap time when at least 95 % of the contact patch of any tyre is sliding (SlipFraction ≥ 0.95). Lock-up, wheelspin and lateral slide alerts require additional conditions.": (
        "Porcentaje del tiempo de vuelta en que se desliza al menos el 95 % de la superficie de contacto de algún neumático (SlipFraction ≥ 0,95). Los avisos de bloqueo, patinaje y deslizamiento lateral exigen otras condiciones."
    ),
    "Estimated front slip angle minus rear slip angle, using the median from 0.5 g of lateral acceleration in either direction. Studio labels +0.5° and above as understeer, −0.5° and below as oversteer, and the range between them as neutral.": (
        "Mediana de la diferencia de deriva estimada entre ejes (delante menos detrás) a partir de 0,5 g laterales en cualquier sentido. Studio indica subviraje desde +0,5°, sobreviraje desde −0,5° hacia abajo y neutro entre ambos valores."
    ),
    "Seconds with at least one wheel turning too slowly for the car’s speed, from 25 km/h. Even a partial lock-up counts.": (
        "Segundos en que alguna rueda gira demasiado despacio para la velocidad del coche, a "
        "partir de 25 km/h. También cuenta el bloqueo parcial."
    ),
    "Seconds with at least one wheel spinning too fast for the car’s speed. If several wheels spin together, the time counts once.": (
        "Segundos en que alguna rueda patina por girar demasiado rápido para la velocidad del "
        "coche. Si patinan varias a la vez, el tiempo se cuenta una sola vez."
    ),
    "Seconds with at least one tyre sliding sideways past its grip limit while the car is travelling at 10.8 km/h or more.": (
        "Segundos en que algún neumático supera su límite de agarre lateral y desliza con el "
        "coche a 10,8 km/h o más."
    ),
    "The air temperature inside each tyre is averaged over the last two seconds of the lap. This shows the hottest tyre and its average.": (
        "Se calcula la temperatura media del aire de cada neumático en los dos últimos "
        "segundos de la vuelta. Se muestra el neumático con la media más alta y su "
        "temperatura."
    ),
    "Seconds with at least one front tyre sliding sideways past its grip limit. If both slide together, the time counts once.": (
        "Segundos con pérdida de agarre lateral en alguna rueda delantera. Si deslizan las dos "
        "a la vez, el tiempo se cuenta una sola vez."
    ),
    "Seconds with at least one rear tyre sliding sideways past its grip limit. If both slide together, the time counts once.": (
        "Segundos con pérdida de agarre lateral en alguna rueda trasera. Si deslizan las dos a "
        "la vez, el tiempo se cuenta una sola vez."
    ),
    "Lateral acceleration in either direction, in g. The 99th percentile reduces the effect of isolated spikes.": (
        "Aceleración lateral en g hacia cualquiera de los dos lados. Se usa el percentil 99 "
        "para reducir el efecto de los picos aislados."
    ),
    "Percentage of lap time with at least 0.5 g of lateral acceleration in either direction.": (
        "Porcentaje del tiempo de vuelta con una aceleración lateral de al menos 0,5 g hacia "
        "cualquiera de los dos lados."
    ),
    "Longitudinal deceleration in g. The 99th percentile reduces the effect of isolated spikes.": (
        "Deceleración longitudinal en g. Se usa el percentil 99 para reducir el efecto de los "
        "picos aislados."
    ),
    "Each time the brake pedal goes above 2 %. Braking already in progress at the start of the lap counts once.": (
        "Cada vez que el pedal de freno supera el 2 %. Si ya estás frenando al iniciar la "
        "vuelta, esa frenada también cuenta."
    ),
    "Seconds with at least one front wheel locking up at 25 km/h or more. If both lock together, the time counts once.": (
        "Segundos con bloqueo de alguna rueda delantera a partir de 25 km/h. Si se bloquean "
        "las dos a la vez, el tiempo se cuenta una sola vez."
    ),
    "Seconds with at least one rear wheel locking up at 25 km/h or more. If both lock together, the time counts once.": (
        "Segundos con bloqueo de alguna rueda trasera a partir de 25 km/h. Si se bloquean las "
        "dos a la vez, el tiempo se cuenta una sola vez."
    ),
    "Median percentage of the total braking force delivered by the front tyres when the brake pedal is pressed beyond 30 %.": (
        "Porcentaje de la fuerza total de frenada que aportan los neumáticos delanteros. Se "
        "toma la mediana cuando el pedal supera el 30 %."
    ),
    "Suspension travel in mm at the front wheel that moved the most. The lowest and highest 0.5 % of readings are excluded.": (
        "Recorrido de suspensión en mm de la rueda delantera que más se ha movido. Se descarta "
        "el 0,5 % de las lecturas de cada extremo."
    ),
    "Suspension travel in mm at the rear wheel that moved the most. The lowest and highest 0.5 % of readings are excluded.": (
        "Recorrido de suspensión en mm de la rueda trasera que más se ha movido. Se descarta "
        "el 0,5 % de las lecturas de cada extremo."
    ),
    "Degrees of body roll per g of lateral acceleration. The median uses corners in both directions from 0.5 g.": (
        "Grados de balanceo de la carrocería por cada g de aceleración lateral. Se toma la "
        "mediana en curvas de ambos sentidos a partir de 0,5 g."
    ),
    "Highest engine speed recorded during the lap, in revolutions per minute.": (
        "Régimen máximo del motor durante la vuelta, en revoluciones por minuto."
    ),
    "Share of lap time with both throttle and brake at 2 % or less, at any speed. The coasting channel requires both pedals below 5 % and a speed above 3 m/s.": (
        "Porcentaje del tiempo de vuelta con acelerador y freno al 2 % o menos, a cualquier velocidad. El canal de marcha por inercia exige ambos pedales por debajo del 5 % y más de 3 m/s."
    ),
    "Number of changes from one engaged gear to another. Passing through neutral adds no extra change.": (
        "Número de cambios de una marcha a otra. Pasar por punto muerto entre ambas no añade "
        "otro cambio."
    ),
    "Fuel level at the start of the lap minus the level at the end, as a percentage of the full tank.": (
        "Nivel de combustible al inicio de la vuelta menos el del final, expresado como "
        "porcentaje de la capacidad del depósito."
    ),
    "Locked": "Bloqueo",
    "Wheelspin": "Patinaje",
    "Sliding": "Deslizamiento",
    "Hottest tyre": "Neumático más caliente",
    "Tyre contact patch slip": "Zona de contacto en deslizamiento",
    "LFS reports the share of the tyre contact patch that is sliding. A reading of 95% or more counts towards time at the grip limit. Check the three event charts to see whether a wheel also locked, spun or slid sideways.": (
        "LFS indica qué porcentaje de la superficie de contacto del neumático desliza. A "
        "partir del 95 % se suma tiempo al límite de agarre. Las tres gráficas siguientes "
        "distinguen bloqueo, patinaje y deslizamiento lateral."
    ),
    "Locked under braking": "Bloqueo en frenada",
    "Each filled lane marks a wheel braking hard enough to turn too slowly for the car’s speed. Compare the first affected wheel with the brake pedal trace. Simultaneous events count once in the lap total.": (
        "Cada franja rellena marca una rueda que gira demasiado despacio al frenar. Compara "
        "la primera rueda afectada con la gráfica del freno. Cuando varias se bloquean a la "
        "vez, ese tiempo se cuenta una sola vez."
    ),
    "A filled lane marks a wheel spinning too fast for the car’s speed. Check when it starts relative to throttle application and how long it lasts on corner exit.": (
        "Una franja rellena indica que la rueda gira demasiado deprisa para la velocidad "
        "del coche. Comprueba cuándo empieza respecto al acelerador y cuánto dura al salir "
        "de la curva."
    ),
    "Sliding sideways": "Deslizamiento lateral",
    "A filled lane marks excessive sideways slip. Compare the front and rear lanes at the same distance to see which axle starts sliding first.": (
        "Una franja rellena indica deslizamiento lateral excesivo. Compara las franjas "
        "delanteras y traseras a la misma distancia para localizar el eje que empieza a "
        "deslizar primero."
    ),
    "Tyre temperature": "Temperatura de los neumáticos",
    "Air temperature inside the four tyres changes gradually. Compare the left and right tyres of each axle at the same point. The hottest tyre figure above averages the last two seconds.": (
        "La temperatura del aire dentro de cada neumático cambia poco a poco. Compara ambos "
        "lados de cada eje en el mismo punto. La cifra del neumático más caliente usa la "
        "media de los dos últimos segundos."
    ),
    "Load on each tyre": "Carga sobre cada neumático",
    "The four plots share a scale. Watch where load moves from the rear wheels to the front under braking, or between sides in a corner. Read it alongside the grip and slip traces.": (
        "Las cuatro gráficas comparten escala. Observa cómo cambia la carga entre ejes al "
        "frenar y entre lados al girar. Compárala con el uso del agarre y el deslizamiento."
    ),
    "Balance in corners": "Balance en curva",
    "Front sliding": "Desliza delante",
    "Rear sliding": "Desliza detrás",
    "Peak lateral": "Lateral máxima",
    "In corners": "En curva",
    "Slip angle balance": "Deriva delantera − trasera",
    "Estimated front slip angle minus rear slip angle. Positive values mean more slip at the front. The lap summary uses the median where lateral acceleration reaches at least 0.5 g in either direction.": (
        "Deriva estimada del eje delantero menos la del trasero. Un valor positivo indica más "
        "deriva delante. El resumen de vuelta usa la mediana de las muestras con al menos 0,5 g "
        "de aceleración lateral en cualquier sentido."
    ),
    "Measured and theoretical rotation": "Giro medido y teórico",
    "Compare the measured and theoretical rates of rotation in the same turn. When both have the same sign, the line farther from zero represents faster rotation. The theoretical trace is an estimate based on steering and speed.": (
        "Compara el giro medido y el teórico dentro de la misma curva. Si ambos tienen el "
        "mismo signo, la línea más alejada de cero indica un giro más rápido. El giro "
        "teórico se estima a partir de la dirección y la velocidad."
    ),
    "Compare wheel angle and rotation at the same speed. More steering with little extra rotation can indicate understeer. Confirm it against front and rear slip.": (
        "Compara el ángulo de las ruedas y el giro a igual velocidad. Más dirección con "
        "poco aumento de giro puede indicar subviraje. Compruébalo con la deriva de ambos "
        "ejes."
    ),
    "Sideslip of the car": "Deriva del coche",
    "This angle measures how far the direction of travel differs from the direction the car points. Compare its peaks with steering corrections and rear slip.": (
        "Este ángulo mide la diferencia entre la orientación del coche y su dirección de "
        "avance. Compara sus máximos con las correcciones de dirección y la deriva trasera."
    ),
    "Each dot is one sample. Horizontal distance from the centre shows cornering. Vertical distance shows acceleration or braking. The outline shows the combinations reached on these laps.": (
        "Cada punto es una muestra. La distancia horizontal al centro indica aceleración "
        "lateral y la vertical, aceleración o frenada. El contorno muestra las "
        "combinaciones alcanzadas en estas vueltas."
    ),
    "Peak braking": "Frenada máxima",
    "On the brakes": "Frenando",
    "Brake applications": "Frenadas",
    "Front locked": "Bloqueo delante",
    "Rear locked": "Bloqueo detrás",
    "Front share of braking": "Frenada delantera",
    "Compare the speed before braking and the minimum in the corner. Use the pedal trace to separate lifting off the throttle from applying the brakes.": (
        "Compara la velocidad previa a la frenada y la mínima de la curva. La gráfica del "
        "pedal ayuda a distinguir cuándo se levanta el acelerador y cuándo se pisa el "
        "freno."
    ),
    "Follow the first rise, peak and release. Compare the release with turn-in and check whether any wheel locks during the same interval.": (
        "Localiza el inicio, el máximo y la liberación del pedal. Compara cuándo se suelta "
        "con el inicio del giro y comprueba si alguna rueda se bloquea en ese tramo."
    ),
    "Longitudinal acceleration": "Aceleración longitudinal",
    "Negative values mean slowing down and positive values mean speeding up. The peak braking tile shows the magnitude as a positive number. Compare the trace with the pedal to distinguish braking from lifting off.": (
        "Los valores negativos indican que el coche pierde velocidad y los positivos que "
        "la gana. El indicador de frenada máxima muestra la magnitud en positivo. Compara "
        "la gráfica con el pedal para distinguir una frenada de una simple suelta de gas."
    ),
    "Front share of the braking force": "Fuerza de frenada delantera (%)",
    "The measured front braking force is shown as a share of the total. Compare the straight part of braking with turn-in. The summary uses samples above 30% brake input.": (
        "Porcentaje de la fuerza de frenada medida que corresponde al eje delantero. "
        "Compara la fase en recta con el inicio del giro. El indicador superior usa "
        "muestras con más del 30 % de pedal."
    ),
    "Brake power": "Potencia de frenada",
    "Estimated braking power in kW, based on tyre force and speed when the brake pedal exceeds 5%. Compare peak power and duration at similar entry speeds. This does not measure brake temperature.": (
        "Potencia de frenada estimada en kW a partir de la fuerza de los neumáticos y la "
        "velocidad cuando el freno supera el 5 %. Compara la intensidad y duración de los picos "
        "a velocidades de entrada similares. Este cálculo no mide la temperatura de los frenos."
    ),
    "Front travel used": "Recorrido usado delante",
    "Rear travel used": "Recorrido usado detrás",
    "Roll per g": "Balanceo por g",
    "Suspension travel": "Recorrido de la suspensión",
    "Compare each wheel’s compression through the same corner. Repeated flat peaks can indicate restricted travel. Check damper speed and tyre load before drawing conclusions.": (
        "Compara la compresión de las cuatro ruedas al pasar por la misma curva. Los "
        "máximos planos repetidos pueden indicar recorrido limitado. Contrástalos con la "
        "velocidad del amortiguador y la carga del neumático."
    ),
    "Damper speed": "Velocidad del amortiguador",
    "Positive values indicate compression and negative values rebound. A short spike at one wheel may coincide with a kerb. Compare with the travel trace at that distance.": (
        "Los valores positivos indican compresión y los negativos, extensión. Un pico breve "
        "en una rueda puede coincidir con un piano. Comprueba el recorrido en ese punto."
    ),
    "Roll and pitch of the body": "Balanceo y cabeceo de la carrocería",
    "Roll describes side-to-side lean and pitch describes front-to-rear tilt. Compare roll with changes of direction and pitch with braking and acceleration.": (
        "El balanceo describe la inclinación lateral y el cabeceo, la longitudinal. Compara "
        "el balanceo con los cambios de dirección y el cabeceo con las frenadas y "
        "aceleraciones."
    ),
    "Camber to the road": "Caída respecto al asfalto",
    "This is the angle of each wheel relative to the road as the car moves. Compare the outside wheels under similar load in left and right turns.": (
        "Ángulo de cada rueda respecto a la pista con el coche en movimiento. Compara las "
        "ruedas exteriores en curvas de ambos sentidos con una carga parecida."
    ),
    "Highest revs": "Régimen máximo",
    "At full throttle": "A fondo",
    "On neither pedal": "Sin usar pedales",
    "Gear changes": "Cambios de marcha",
    "Fuel used": "Combustible gastado",
    "Read speed from the exit of a corner to the next braking point. Compare with throttle, revs and gear to see where the speed difference starts.": (
        "Sigue la velocidad desde la salida de una curva hasta la siguiente frenada. "
        "Compárala con el acelerador, las revoluciones y la marcha para localizar dónde "
        "empieza la diferencia."
    ),
    "Revs": "Régimen",
    "Compare the revs before and after each shift. Check the gear trace to distinguish a shift from a lift or a change in wheelspin.": (
        "Compara las revoluciones antes y después de cada cambio. La gráfica de marchas "
        "ayuda a distinguir un cambio de una reducción de gas o una variación del patinaje."
    ),
    "Each step is a gear change. Zero is neutral and −1 is reverse. Compare the shift positions with speed and revs on both laps.": (
        "Cada escalón es un cambio de marcha. El cero es punto muerto y −1 es marcha atrás. "
        "Compara los cambios con la velocidad y las revoluciones en ambas vueltas."
    ),
    "Compare the first application and the point where you reach full throttle. Check wheelspin alongside the throttle trace on corner exit.": (
        "Compara cuándo empiezas a acelerar y en qué punto llegas a fondo. Comprueba si hay "
        "patinaje al abrir gas a la salida de la curva."
    ),
    # --- what an export says of itself (studio/export.py) ---
    "telemetry export": "exportación de telemetría",
    "Title: {title}": "Título: {title}",
    "Content: {content}": "Contenido: {content}",
    "Car: {car}": "Coche: {car}",
    "Track: {track}": "Circuito: {track}",
    "Laps:": "Vueltas:",
    "Columns:": "Columnas:",
    "Notes:": "Notas:",
    "lap": "vuelta",
    "name of the lap, as listed above": "nombre de la vuelta, como figura arriba",
    "reference lap": "vuelta de referencia",
    "lap time {time}": "tiempo de vuelta {time}",
    "starts from the grid": "sale desde la parrilla",
    "not a complete lap": "no es una vuelta completa",
    "whole lap": "vuelta entera",
    "from {lo} to {hi} {unit}": "de {lo} a {hi} {unit}",
    "X axis: distance on the lap in metres, 0 at the finish line": (
        "Eje X: distancia en la vuelta en metros, 0 en la línea de meta"
    ),
    "X axis: time in seconds from the first sample of the file": (
        "Eje X: tiempo en segundos desde la primera muestra del archivo"
    ),
    "position on the lap, metres from the finish line": (
        "posición en la vuelta, metros desde la línea de meta"
    ),
    "seconds from the first sample of the file": "segundos desde la primera muestra del archivo",
    "where the step of {step} m starts on the lap, metres from the finish line": (
        "dónde empieza el tramo de {step} m en la vuelta, metros desde la línea de meta"
    ),
    "Lap clock [s]": "Reloj de vuelta [s]",
    "seconds since the finish line when the car enters the step": (
        "segundos desde la línea de meta cuando el coche entra en el tramo"
    ),
    (
        "time lost (+) or gained (-) to the reference lap up to this position; where it rises "
        "the lap is losing time, where it falls it is gaining"
    ): (
        "tiempo perdido (+) o ganado (-) respecto a la vuelta de referencia hasta esta "
        "posición; donde sube, la vuelta pierde tiempo; donde baja, lo gana"
    ),
    "1 = yes, 0 = no": "1 = sí, 0 = no",
    "(capture column: {column})": "(columna de la captura: {column})",
    "(capture column: {column}, stored in {unit})": (
        "(columna de la captura: {column}, guardada en {unit})"
    ),
    "every sample of the stretch in view, one row per sample and lap": (
        "todas las muestras del tramo a la vista, una fila por muestra y vuelta"
    ),
    "every sample of the laps as a point, one row per sample and lap": (
        "todas las muestras de las vueltas como puntos, una fila por muestra y vuelta"
    ),
    "the mean of each channel over the lap, one row per lap": (
        "la media de cada canal en la vuelta, una fila por vuelta"
    ),
    "the value of each channel at {where}, one row per lap": (
        "el valor de cada canal en {where}, una fila por vuelta"
    ),
    (
        "one row for every {step} m of each lap: the mean of each channel over the step, the "
        "lap clock and the time lost or gained to the reference lap"
    ): (
        "una fila por cada {step} m de cada vuelta: la media de cada canal en el tramo, el "
        "reloj de vuelta y el tiempo perdido o ganado respecto a la vuelta de referencia"
    ),
    (
        "A yes/no column is 1 when it was on at any moment of the step; a gear is the one "
        "engaged at the end of the step."
    ): (
        "Una columna de sí o no vale 1 si estuvo activa en algún momento del tramo; la marcha "
        "es la engranada al final del tramo."
    ),
    (
        "Values are in the units shown, not in those of the capture file; the capture column "
        "of each is named above."
    ): (
        "Los valores están en las unidades que se muestran, no en las del archivo de captura; "
        "arriba figura la columna de la captura de cada uno."
    ),
    "FL, FR, RL, RR: front left, front right, rear left and rear right wheel.": (
        "FL, FR, RL, RR: rueda delantera izquierda, delantera derecha, trasera izquierda y "
        "trasera derecha."
    ),
    "An empty cell is a sample without that value.": (
        "Una celda vacía es una muestra sin ese valor."
    ),
    "The reference lap is the first lap of the selection; deltas are measured against it.": (
        "La vuelta de referencia es la primera de la selección; las diferencias se miden "
        "respecto a ella."
    ),
    (
        "A graph of one channel draws each lap in its colour; a graph shared by several "
        "channels gives each channel a colour and each lap a line style."
    ): (
        "Una gráfica de un solo canal dibuja cada vuelta en su color; una gráfica que "
        "comparten varios canales da un color a cada canal y un tipo de línea a cada vuelta."
    ),
    "Dotted vertical lines: the splits of LFS.": (
        "Líneas verticales de puntos: los parciales de LFS."
    ),
    "Strips: one lane per lap, in the colour of the lap, filled where it is on.": (
        "Franjas: un carril por vuelta, del color de la vuelta, relleno donde está activo."
    ),
    "above zero the lap is behind the reference lap, below zero ahead": (
        "por encima de cero la vuelta va por detrás de la de referencia; por debajo, por delante"
    ),
    "{n} (copy)": "{n} (copia)",
    "Failed to save: {err}": "No se pudo guardar: {err}",
    "Telemetry channels": "Canales de telemetría",
    "Export": "Exportar",
    "PNG image (*.png)": "Imagen PNG (*.png)",
    "Exported ‘{title}’ to {path}.": "‘{title}’ exportado a {path}.",
    "Could not write {path}.": "No se pudo escribir {path}.",
    "CSV file (*.csv)": "Archivo CSV (*.csv)",
    "New graph": "Nueva gráfica",
    "New bars": "Nuevas barras",
    "Loading {n} of {total} lap(s)…": "Cargando {n} de {total} vuelta(s)…",
    "Failed to load {name}: {error}": "No se pudo cargar {name}: {error}",
    "{n} lap(s)": "{n} vuelta(s)",
    "{n} of {total} lap(s) loaded": "{n} de {total} vuelta(s) cargadas",
    "Throttle + Brake": "Acelerador + freno",
    "Steering": "Dirección",
    "Speed": "Velocidad",
    "Clutch": "Embrague",
    "Tyres": "Neumáticos",
    "Suspension": "Suspensión",
    "Damper velocity (4 wheels)": "Velocidad de amortiguador (4 ruedas)",
    "Brakes": "Frenos",
    "Brake pedal": "Pedal de freno",
    "G-G diagram": "Diagrama g-g",
    "Engine": "Motor",
    "RPM": "RPM",
    "Gear": "Marcha",
    "Throttle": "Acelerador",
    "normalized 0–1": "normalizado 0–1",
    "(mixed)": "(varias unidades)",
    "Δt vs ref [s]": "Δt frente a ref. [s]",
    "theoretical best (best sectors)": "mejor vuelta teórica (mejores sectores)",
    "Distance [m]": "Distancia [m]",
    "Time [s]": "Tiempo [s]",
    (
        "Lap colours apply to lanes with a single channel. Lanes shared by several "
        "channels use one colour per channel and the line style shown here for each lap."
    ): (
        "Los colores de vuelta se aplican a los carriles con un solo canal. Los carriles "
        "que comparten varios canales usan un color por canal y, para cada vuelta, el "
        "estilo de línea que se muestra aquí."
    ),
    " (ref)": " (ref)",
    # --- Dampers tab -------------------------------------------------------
    "<i>no data</i>": "<i>sin datos</i>",
    "Rebound": "Extensión",
    "Bump": "Compresión",
    "Mean ({unit})": "Media ({unit})",
    "% of samples": "% de las muestras",
    "damper speed ({unit})": "velocidad del amortiguador ({unit})",
    "high rebound": "extensión alta",
    "low": "baja",
    "high bump": "compresión alta",
    "Low-speed boundary: ": "Umbral de baja velocidad: ",
    "No lap loaded.": "Ninguna vuelta cargada.",
    "Loading {name}…": "Cargando {name}…",
    "{name} — missing damper data for: {wheels}": "{name} — faltan datos de amortiguador en: {wheels}",
    "B could not be loaded: {name} ({error})": "No se pudo cargar B: {name} ({error})",
    # --- Sectors tab -------------------------------------------------------
    "InSim splits": "Parciales de InSim",
    "{secs} sectors ({src})": "{secs} sectores ({src})",
    "Not counted for the best sectors (not flying laps): {laps}": "No cuentan para los mejores sectores (no son vueltas lanzadas): {laps}",
    "Not shown (no complete set of sector times): {laps}": "No se muestran (sin todos los tiempos de sector): {laps}",
    "Select two or more laps to see where each one loses time.": "Selecciona dos o más vueltas para ver dónde pierde tiempo cada una.",
    "No laps selected.": "Ninguna vuelta seleccionada.",
    "Sectors unavailable (no usable distance/time data).": "Sectores no disponibles (sin datos utilizables de distancia/tiempo).",
    "sum of the best sectors": "suma de mejores sectores",
    "Time to find": "Tiempo por ganar",
    "Best S{n}": "Mejor S{n}",
    "Lap time": "Tiempo de vuelta",
    "{name}: not a flying lap, its sectors do not count for the best": "{name}: no es una vuelta lanzada, sus sectores no cuentan para los mejores",
    "Time lost to the best of each sector ({unit})": "Tiempo perdido frente al mejor de cada sector ({unit})",
    "outline: a lap that does not count for the best": "contorno: vuelta que no cuenta para los mejores",
    "best": "mejor",
    # --- Stint tab ---------------------------------------------------------
    "… and {n} more lap(s) that could not be loaded.": "… y {n} vuelta(s) más que no se pudieron cargar.",
    "Loading {n} lap(s)…": "Cargando {n} vuelta(s)…",
    "Laps": "Vueltas",
    "Mean lap": "Vuelta media",
    "over {n} lap(s)": "de {n} vuelta(s)",
    "Theoretical best": "Mejor teórica",
    # On-demand help for session figures and plots.
    "Counts all loaded laps, including those left out of the averages.": "Cuenta todas las vueltas cargadas, incluidas las que quedan fuera de las medias.",
    "Your fastest valid lap. The number after L identifies the lap.": "Es tu vuelta válida más rápida. El número que sigue a la L identifica esa vuelta.",
    "Average time of your valid flying laps. It excludes standing starts, incomplete laps and laps into and out of the pits.": "Tiempo medio de tus vueltas lanzadas válidas. Excluye la salida desde parado, las vueltas incompletas y las de entrada y salida de boxes.",
    "The standard deviation measures how much your lap times vary around the average. A smaller value means a steadier pace.": "La desviación típica mide cuánto varían tus tiempos respecto a la media. Cuanto menor es el valor, más regular es tu ritmo.",
    "Adds up your fastest valid sectors, even if you set them on different laps.": "Suma los mejores tiempos válidos de cada sector, aunque los hayas marcado en vueltas distintas.",
    "Estimates how your lap time changes each lap. Positive values mean you are getting slower and negative values mean you are getting faster.": "Estima cómo cambia tu tiempo por vuelta. Un valor positivo indica que vas perdiendo tiempo y uno negativo, que lo ganas.",
    "Average percentage of a full tank used per valid lap. Laps with a refuelling stop are excluded.": "Es el porcentaje medio del depósito que gastas por vuelta válida. Las vueltas con repostaje quedan fuera de la media.",
    "Estimates how many more laps you could drive at your average consumption, using the last fuel reading from a valid lap.": "Estima cuántas vueltas más puedes dar al consumo medio de la tanda. Parte de la última lectura de combustible de las vueltas válidas.",
    "Highest speed recorded across all displayed laps. The number after L identifies the lap.": "Es la velocidad máxima de todas las vueltas mostradas. La L indica en qué vuelta la alcanzaste.",
    "Acceleration or braking, whichever is stronger, in g. The 99th percentile reduces the effect of isolated spikes.": "Aceleración o frenada en g, la que sea mayor. Se usa el percentil 99 para reducir el efecto de los picos aislados.",
    "Fastest valid time in sector {n}. The number after L identifies the lap.": "Es el mejor tiempo válido del sector {n}. La L indica en qué vuelta lo marcaste.",
    "Each point shows the percentage of fuel left in the tank at the end of that lap.": "Cada punto muestra qué porcentaje del depósito quedaba al terminar esa vuelta.",
    "Each bar shows the percentage of a full tank used on that lap. Laps with a refuelling stop have no bar.": "Cada barra indica qué porcentaje del depósito gastaste en esa vuelta. Si repostaste, la barra queda en blanco.",
    "Each line shows the last recorded air temperature inside one tyre on each lap.": "Cada línea muestra la temperatura del aire dentro de un neumático según la última lectura de cada vuelta.",
    "Highest vertical force on each wheel per lap. A peak can coincide with a bump or a kerb strike.": "Muestra la carga vertical máxima que soportó cada rueda en cada vuelta. Un pico puede coincidir con un bache o un paso por un piano.",
    "About 5% of each wheel’s readings exceed this level of grip use on a lap. The line at 1.0 marks the estimated limit.": "En cada vuelta, alrededor del 5 % de las muestras de cada rueda supera este nivel de uso del agarre. La línea en 1,0 marca el límite estimado.",
    "The grip each tyre kept in hand on average over the lap: the share of its contact patch that did not slide, as LFS reports it. A tyre that was worked harder reads lower.": "El agarre que le quedó a cada neumático de media durante la vuelta: la parte de su zona de contacto que no deslizaba, según la da LFS. Un neumático más exigido marca menos.",
    "Shows how fast each damper moves during a lap. The root mean square (RMS) gives more weight to fast movements.": "Resume la velocidad de cada amortiguador durante la vuelta. La media cuadrática (RMS) da más peso a los movimientos rápidos.",
    "Each bar compares a sector time with the fastest valid time for that sector. Outlines mark laps that cannot set a best time.": "Cada barra compara un parcial con el mejor tiempo válido de ese sector. El contorno marca las vueltas que no cuentan para los mejores tiempos.",
    "Bars show the share of moving samples in rebound (left) and compression (right) at each damper speed. Low speeds fall between the dashed lines and high speeds outside them.": "Cada barra indica con qué frecuencia se mueve el amortiguador a esa velocidad en extensión (izquierda) o compresión (derecha). Las velocidades bajas quedan entre las líneas discontinuas y las altas, fuera.",
    "Consistency": "Regularidad",
    "standard deviation": "desviación típica",
    "Pace trend": "Tendencia de ritmo",
    "Fuel per lap": "Consumo por vuelta",
    "{total:.2f} % used in all": "{total:.2f} % gastado en total",
    "Fuel left": "Autonomía",
    "{laps:.1f} laps": "{laps:.1f} vueltas",
    "{pct:.1f} % in the tank": "{pct:.1f} % en el depósito",
    "Top speed": "Velocidad punta",
    "Peak lateral g": "Pico de g lateral",
    "Peak longitudinal g": "Pico g longitudinal",
    "Not in the averages (standing start): {laps}": "Fuera de las medias (salida parada): {laps}",
    "Not in the averages (standing start, pit stop or incomplete lap): {laps}": "Fuera de las medias (salida parada, parada en boxes o vuelta incompleta): {laps}",
    "Pit stop in: {laps}": "Parada en boxes en: {laps}",
    "Wheels:": "Ruedas:",
    "Lap times": "Tiempos por vuelta",
    "Fuel left at the end of the lap": "Combustible restante al final de la vuelta",
    "Fuel used per lap": "Combustible gastado por vuelta",
    "Tyre temp end-of-lap": "Temperatura de neumáticos al final de la vuelta",
    "Peak vertical load (suspension)": "Carga vertical máxima (suspensión)",
    "Friction use p95 (circle saturation)": "Uso de fricción p95 (saturación del círculo)",
    "Grip index (per wheel)": "Índice de agarre (por rueda)",
    "Damper work — RMS shaft speed": "Trabajo de amortiguadores — velocidad RMS del vástago",
    "Stint build failed: {error}": "No se pudo calcular la tanda: {error}",
    "PIT": "BOXES",
    "remaining @ end": "restante al final",
    # --- Capture bar, capture settings and capture log ---------------------
    "● CAPTURE": "● CAPTURAR",
    "■ STOP": "■ DETENER",
    "Start a capture with the stored settings. While one runs, the same button stops it.": "Inicia una captura con los ajustes guardados. Mientras hay una en marcha, el mismo botón la detiene.",
    (
        "Link to LFS. Grey: LFS is not running. Amber: something is missing, and the text "
        "says what. Green: connected. Red: a capture is recording."
    ): (
        "Enlace con LFS. Gris: LFS no está abierto. Ámbar: falta algo, y el texto dice "
        "qué. Verde: conectado. Rojo: hay una captura grabando."
    ),
    "Settings…": "Ajustes…",
    "Capture settings…": "Ajustes de captura…",
    "Capture settings": "Ajustes de captura",
    "Capture log": "Registro de captura",
    # Sharing the telemetry with other programs (capture settings).
    "Share with other programs": "Compartir con otros programas",
    (
        "LFS sends its telemetry to one port only. To use another program at the same "
        "time, the capture passes on what it receives while it runs: LFS must send to "
        "the two ports above, not to the other program's."
    ): (
        "LFS envía su telemetría a un solo puerto. Para usar otro programa a la vez, la "
        "captura reenvía lo que recibe mientras está en marcha: LFS debe enviar a los "
        "dos puertos de arriba, no a los del otro programa."
    ),
    "Crew Chief": "Crew Chief",
    "SimHub": "SimHub",
    "When a capture starts, open Crew Chief with LFS chosen and send it a copy of OutSim. If it is already open, it is left alone. While LFS runs on this PC, no port or cfg.txt change is needed.": "Al empezar una captura, abre Crew Chief con LFS elegido y le envía una copia de OutSim. Si ya está abierto, no lo toca. Con LFS en este PC no hay que cambiar puertos ni cfg.txt.",
    "Studio will open Crew Chief with LFS chosen when you start a capture. Save these settings and the Crew Chief tab appears: there you choose what it tells you and whether it starts talking by itself.": "Studio abrirá Crew Chief con LFS elegido cuando empieces una captura. Guarda estos ajustes y aparecerá la pestaña Crew Chief: ahí eliges qué te dice y si empieza a hablar solo.",
    "Start talking at once": "Empezar a hablar enseguida",
    "Open minimized": "Abrirse minimizado",
    "Cars alongside (spotter)": "Coches a tu lado (spotter)",
    "Gaps to other cars": "Diferencias con otros coches",
    "Yellow flags": "Banderas amarillas",
    "Blue flags": "Banderas azules",
    "Tyre temperatures": "Temperaturas de los neumáticos",
    "Metric units": "Unidades métricas",
    "Temperatures in Fahrenheit": "Temperaturas en Fahrenheit",
    "Messages with swear words": "Mensajes con palabrotas",
    "Gap to the car ahead": "Diferencia con el coche de delante",
    "Gap to the car behind": "Diferencia con el coche de detrás",
    "Lap times in the race": "Tiempos de vuelta en carrera",
    "Lap times in practice and qualifying": "Tiempos de vuelta en práctica y clasificación",
    "Sector times in the race": "Tiempos de sector en carrera",
    "When you overtake": "Cuando adelantas",
    "When you are overtaken": "Cuando te adelantan",
    "Encouragement": "Palabras de ánimo",
    "The settings most used with LFS. Volume, voices, buttons and speech recognition are in the window of Crew Chief.": "Los ajustes más usados con LFS. El volumen, las voces, los botones y el reconocimiento de voz están en la ventana de Crew Chief.",
    "Open Crew Chief": "Abrir Crew Chief",
    "Otherwise it waits until you press the start button in its window.": "Si no, espera a que pulses el botón de inicio en su ventana.",
    "When it opens": "Al abrirse",
    "What it tells you": "Qué te dice",
    "Units and language": "Unidades y lenguaje",
    "Discard changes": "Descartar cambios",
    "How often it talks": "Con qué frecuencia habla",
    "0 is never and 10 is as often as possible.": "0 es nunca y 10, lo más a menudo posible.",
    "Saving…": "Guardando…",
    "Crew Chief is in the notification area, next to the Windows clock.": "Crew Chief está en el área de notificación, junto al reloj de Windows.",
    "Opening Crew Chief…": "Abriendo Crew Chief…",
    "Saved. Crew Chief is opening again.": "Guardado. Crew Chief se está abriendo de nuevo.",
    "Saved. Crew Chief will use the new settings when it opens.": "Guardado. Crew Chief usará los ajustes nuevos cuando se abra.",
    "The settings were not saved. Close Crew Chief and try again.": "Los ajustes no se han guardado. Cierra Crew Chief e inténtalo de nuevo.",
    "Crew Chief could not be opened.": "No se ha podido abrir Crew Chief.",
    "Open Crew Chief once. It creates its settings the first time, and then they appear here.": "Abre Crew Chief una vez. La primera vez crea sus ajustes, y entonces aparecen aquí.",
    "The settings of Crew Chief cannot be read.": "No se pueden leer los ajustes de Crew Chief.",
    "Crew Chief is closed. It opens when you start a capture.": "Crew Chief está cerrado. Se abre cuando empiezas una captura.",
    "Crew Chief is open. The capture sends it a copy of OutSim.": "Crew Chief está abierto. La captura le envía una copia de OutSim.",
    "Crew Chief is open. It gets a copy of OutSim while a capture runs.": "Crew Chief está abierto. Recibe una copia de OutSim mientras hay una captura en marcha.",
    "Show its window": "Mostrar su ventana",
    "Save and restart Crew Chief": "Guardar y reiniciar Crew Chief",
    "If it restarts in mid-race, Crew Chief loses count of the laps. You can leave it for after the race.": "Si se reinicia en plena carrera, Crew Chief pierde la cuenta de las vueltas. Puedes dejarlo para después de la carrera.",
    "Get Crew Chief": "Descargar Crew Chief",
    "Choose CrewChiefV4.exe": "Elegir CrewChiefV4.exe",
    "Studio does not find Crew Chief on this PC. Download it or, if you already have it, choose its CrewChiefV4.exe.": "Studio no encuentra Crew Chief en este PC. Descárgalo o, si ya lo tienes, elige su CrewChiefV4.exe.",
    "Choose the local CrewChiefV4.exe file.": "Elige el archivo CrewChiefV4.exe de este equipo.",
    (
        "Send a copy of OutSim to port {outsim} and of OutGauge to port {outgauge}, where "
        "SimHub listens. Do not let SimHub configure LFS: it would make LFS send to "
        "SimHub alone."
    ): (
        "Envía una copia de OutSim al puerto {outsim} y de OutGauge al puerto {outgauge}, "
        "donde escucha SimHub. No dejes que SimHub configure LFS: haría que LFS enviara "
        "solo a SimHub."
    ),
    "e.g. 4445, 192.168.1.20:30000": "p. ej. 4445, 192.168.1.20:30000",
    "e.g. 4444": "p. ej. 4444",
    "Also send OutSim to:": "Enviar OutSim también a:",
    "Also send OutGauge to:": "Enviar OutGauge también a:",
    (
        "The capture now listens on OutSim port {outsim} and OutGauge port {outgauge}. Save "
        "these settings, then update cfg.txt in Configure LFS… automatically on Windows or "
        "manually."
    ): (
        "La captura ahora escucha en el puerto {outsim} de OutSim y en el {outgauge} de "
        "OutGauge. Guarda estos ajustes y abre «Configurar LFS…» para actualizar cfg.txt de "
        "forma automática en Windows o a mano."
    ),
    (
        '"{text}" is not an address: write a port (30000) or a host and a port '
        "(192.168.1.20:30000), separated by commas."
    ): (
        "«{text}» no es una dirección: escribe un puerto (30000) o un host y un puerto "
        "(192.168.1.20:30000), separados por comas."
    ),
    "Choose different UDP ports for OutSim and OutGauge.": "Elige puertos UDP distintos para OutSim y OutGauge.",
    (
        "{target} is a port of this capture: another program cannot listen on it too. "
        "Give the capture another port."
    ): (
        "{target} es un puerto de esta captura: otro programa no puede escuchar también "
        "en él. Da otro puerto a la captura."
    ),
    "File name, InSim address and the OutSim and OutGauge ports of the capture.": "Nombre de archivo, dirección de InSim y puertos de OutSim y OutGauge de la captura.",
    "inside view": "vista interior",
    "outside view · switch to cockpit for OutSim (press V in LFS)": "vista exterior · pasa a la vista del piloto para recibir OutSim (pulsa V en LFS)",
    "LFS is not running": "LFS no está abierto",
    "LFS is running, but InSim is closed: type /insim {port} in LFS": "LFS está abierto, pero InSim está cerrado: escribe /insim {port} en LFS",
    "Cannot reach LFS InSim on {host}:{port}: type /insim {port} in LFS": "No se puede conectar con InSim de LFS en {host}:{port}: escribe /insim {port} en LFS",
    "{host}:{port} takes the connection but does not answer as LFS InSim": "{host}:{port} acepta la conexión, pero no responde como InSim de LFS",
    "LFS {version} speaks InSim {insim}; this program needs InSim {needed}": "LFS {version} habla InSim {insim}; este programa necesita InSim {needed}",
    "Looking for LFS…": "Buscando LFS…",
    "{n} samples": "{n} muestras",
    "These settings apply to the next capture. You can start capture before leaving the pits. Recording begins above 3 m/s (10.8 km/h). Studio saves each lap in its own file, including partial laps at the start and end, in the folder of its circuit, its car and its stint. Overlay-only mode saves no CSV files.": (
        "Estos ajustes se aplican a la próxima captura. Puedes iniciarla antes de salir de boxes. La grabación empieza al superar los 3 m/s (10,8 km/h). Studio guarda cada vuelta en su propio archivo, incluidas las vueltas incompletas del inicio y del final, en la carpeta de su circuito, su coche y su tanda. El modo de solo overlay no guarda archivos CSV."
    ),
    (
        "TCP port for InSim. Save your changes, then open Configure LFS… to start LFS with "
        "InSim on Windows or copy the /insim command."
    ): (
        "Puerto TCP de InSim. Guarda los cambios y abre «Configurar LFS…» para iniciar LFS "
        "con InSim en Windows o copiar el comando /insim."
    ),
    "Filename stem:": "Nombre base del archivo:",
    "InSim host:": "Host de InSim:",
    "InSim port:": "Puerto de InSim:",
    "OutSim port:": "Puerto de OutSim:",
    "OutGauge port:": "Puerto de OutGauge:",
    "Overlay only (no CSV recording)": "Solo overlay (sin grabar CSV)",
    (
        "When enabled, the connection to LFS still drives the Overlay tab in real time, "
        "but no telemetry is buffered in memory and no per-lap or aggregate CSV is written "
        "to the workspace. Uncheck to record stints as usual."
    ): (
        "Con esta opción, la conexión con LFS sigue alimentando el overlay en tiempo real, "
        "pero no se guarda telemetría en memoria ni se escribe ningún CSV, ni por vuelta "
        "ni de sesión, en el espacio de trabajo. Desmárcala para grabar los stints como "
        "siempre."
    ),
    "Capture": "Captura",
    "LFS InSim status: idle": "Estado de InSim en LFS: inactivo",
    "Idle.": "Inactivo.",
    "Start failed: {error}": "No se pudo iniciar: {error}",
    "LFS InSim status: connected": "Estado de InSim en LFS: conectado",
    "LFS InSim status: connection lost, reconnecting": "Estado de InSim en LFS: conexión perdida, reconectando",
    "LFS InSim status: waiting for connection": "Estado de InSim en LFS: esperando conexión",
    " (+ out-lap)": " (+ vuelta de salida)",
    "Laps recorded: {n}{out_tag}": "Vueltas grabadas: {n}{out_tag}",
    "Stopping…": "Deteniendo…",
    " — connection to LFS lost, reconnecting": " — conexión con LFS perdida, reconectando",
    " — waiting for LFS InSim": " — esperando a InSim de LFS",
    " — waiting for car to move": " — esperando a que el coche se mueva",
    "● Overlay only, nothing is recorded{state}": "● Solo overlay, no se graba nada{state}",
    "● Recording → {file}{state}": "● Grabando → {file}{state}",
    "✖ Capture error: {error}": "✖ Error de captura: {error}",
    "✖ Capture failed (code={code}): {error}": "✖ La captura ha fallado (código={code}): {error}",
    "✖ Capture failed (code={code}). See View → Capture log.": "✖ La captura ha fallado (código={code}). Consulta Ver → Registro de captura.",
    "■ Overlay stopped.": "■ Overlay detenido.",
    "■ Finished (code={code}) → {file}": "■ Finalizado (código={code}) → {file}",
    "Dampers": "Amortiguadores",
    "Sectors": "Sectores",
    "Stint": "Tanda",
    "Overlay": "Overlay",
    # --- Overlay tab -------------------------------------------------------
    "Choose a name to preview and adjust a layer. Tick its box to show it over the game.": (
        "Pulsa el nombre para ver y ajustar una capa. Marca su casilla para mostrarla en el juego."
    ),
    "Show {layer}": "Mostrar {layer}",
    "Preview with sample data": "Vista previa con datos de ejemplo",
    "Background opacity": "Opacidad del fondo",
    "Circuit image unavailable. Click to retry.": "Imagen del circuito no disponible. Pulsa para reintentar.",
    "Original size": "Tamaño original",
    "Display and VR": "Pantalla y RV",
    "Lock-up": "Bloqueo",
    "Lateral slide": "Deslizamiento",
    "Green": "Verde",
    "Yellow": "Amarillo",
    "Orange": "Naranja",
    "Red": "Rojo",
    "Unloaded tyre or no reading": "Rueda sin carga o sin lectura",
    "Drag a layer to move it. Drag its lower right corner to resize it. Changes are saved automatically.": (
        "Arrastra una capa para moverla o tira de su esquina inferior derecha para cambiar el tamaño. Los cambios se guardan automáticamente."
    ),
    # Headings of the list of modules, names of the modules and what each shows.
    "Race": "Carrera",
    "Radar": "Radar",
    "Track traffic": "Tráfico en pista",
    "Race circle": "Círculo de carrera",
    "Grip trend": "Tendencia de agarre",
    "Air by sector °C": "Aire por sector °C",
    "The grip each tyre kept in hand over your last ten whole laps: the higher, the more. The thick line is the mean of the four tyres and the thin ones are each tyre in its colour. The trend is how much grip you gain or lose with each lap.": "El agarre que le quedó a cada neumático en tus diez últimas vueltas enteras: cuanto más arriba, más. La línea gruesa es la media de los cuatro y las finas son cada neumático en su color. La tendencia es cuánto agarre ganas o pierdes con cada vuelta.",
    "The lap as a circle, with every car where it is on the track, in the colours they have on the map. The finish line is at the top and the cars go round clockwise. A car in the pit lane is inside the circle. Use it to judge where you would rejoin after a pit stop.": "La vuelta como un círculo, con cada coche donde está en la pista y en el color que tiene en el mapa. La meta está arriba y los coches giran en el sentido de las agujas del reloj. Un coche en boxes va por dentro del círculo. Sirve para calcular dónde saldrías después de una parada.",
    "Change the map zoom": "Cambiar el zoom del mapa",
    (
        "Arrows point where each car is facing. A P marks cars in the pit lane. "
        "To zoom, click the magnifier on the layer over the game. "
        "The closer map follows your car."
    ): (
        "Las flechas indican hacia dónde apunta cada coche. La P señala a los que están en boxes."
        " Para acercar el mapa, haz clic en la lupa de la capa sobre el juego. El mapa acercado sigue a tu coche."
    ),
    "The road turns under your car, with the theoretical line on it. When the line is not under the car, a lamp lights up on the side where it is. The figures are the share of this lap and of the last one that you drove on it. To zoom, click the magnifier on the layer over the game.": "La pista gira bajo tu coche, con la trazada teórica dibujada. Cuando la trazada no pasa por debajo del coche, se enciende una luz en el lado donde está. Las cifras son la parte de esta vuelta y de la anterior que has ido sobre ella. Para acercar la vista, haz clic en la lupa de la capa sobre el juego.",
    "Your car": "Tu coche",
    "Has lapped you": "Te ha doblado",
    "You have lapped": "Lo has doblado",
    "Up to three cars ahead and three behind, on a strip of road and in the colors they have on the map. The closest are next to yours. Distances follow the track, including lapped cars.": "Hasta tres coches delante y tres detrás, sobre un tramo de pista y del mismo color que en el mapa. Los más cercanos quedan junto al tuyo. Las distancias siguen el trazado e incluyen a los doblados.",
    "Waiting for InSim": "Esperando a InSim",
    "Track reference unavailable": "Sin referencia del trazado",
    "Track position unavailable": "Sin posición en pista",
    "Partial data": "Datos parciales",
    "No other cars on track": "Sin otros coches en pista",
    "Speed delta lights": "Luces de delta de velocidad",
    "Speed delta dial": "Aguja de delta de velocidad",
    "Shift lights": "Luces de cambio",
    "Rev counter": "Cuentarrevoluciones",
    "Speedometer": "Velocímetro",
    "Fuel %": "Combustible %",
    "Laps of fuel": "Vueltas de combustible",
    "Grip": "Agarre",
    "Flags": "Banderas",
    "Time gained or lost against your best lap, at this point of the track. From the middle, green lamps light up to the left as you gain and red ones to the right as you lose.": "Tiempo ganado o perdido frente a tu mejor vuelta, en este punto del circuito. Desde el centro se encienden luces verdes hacia la izquierda si ganas y rojas hacia la derecha si pierdes.",
    "Time gained or lost against your best lap, at this point of the track. The needle is upright while you are level.": "Tiempo ganado o perdido frente a tu mejor vuelta, en este punto del circuito. La aguja está vertical cuando no hay diferencia.",
    "Your speed now against your best lap at this point. From the middle, green lamps light up to the right if you are faster and red ones to the left if you are slower.": "Tu velocidad ahora frente a la de tu mejor vuelta en este punto. Desde el centro se encienden luces verdes hacia la derecha si vas más rápido y rojas hacia la izquierda si vas más lento.",
    "Your speed now against your best lap at this point. The needle is upright while you are level.": "Tu velocidad ahora frente a la de tu mejor vuelta en este punto. La aguja está vertical cuando no hay diferencia.",
    "Position, lap, lap times, gaps and the standings": "Posición, vuelta, tiempos de vuelta, diferencias y la clasificación",
    "Seconds and metres to the car ahead of you in the standings": "Segundos y metros hasta el coche que va delante de ti en la clasificación",
    "Seconds and metres to the car behind you in the standings": "Segundos y metros hasta el coche que va detrás de ti en la clasificación",
    "Your last ten whole laps as a line: the higher, the faster. In a race it also shows the car ahead of you in the standings and the one behind. The trend is how much slower or faster you get with each lap.": "Tus diez últimas vueltas enteras en una línea: cuanto más alta, más rápida. En carrera muestra también el coche que va delante de ti en la clasificación y el que va detrás. La tendencia es lo que pierdes o ganas en cada vuelta.",
    "The gear, as one big digit": "La marcha, en un dígito grande",
    "Lamps light up one by one as the revs rise, as on the wheel of a single-seater. The two orange ones at the end flash close to your rev limit: time to change up.": "Las luces se encienden una a una según suben las revoluciones, como en el volante de un monoplaza. Las dos naranjas del final parpadean cerca del límite de RPM: es el momento de subir de marcha.",
    "Engine speed on a round dial with a needle, as in the car, and as a figure. Red starts where the orange shift lights begin to flash.": "Revoluciones en una esfera con aguja, como la del coche, y también en cifras. El rojo empieza donde empiezan a parpadear las luces de cambio naranjas.",
    "Pedals and steering": "Pedales y dirección",
    "Clutch, brake and throttle fill up as you press them. The steering wheel shows the angle of the front wheels, and its drawing turns four times as far so that you see small corrections.": "Embrague, freno y acelerador se llenan a medida que los pisas. El volante muestra el ángulo de las ruedas delanteras y su dibujo gira el cuádruple para que veas las correcciones pequeñas.",
    "Speed in km/h": "Velocidad en km/h",
    "Speed in km/h on a round dial with a needle, as in the car, and as a figure": "Velocidad en km/h en una esfera con aguja, como la del coche, y también en cifras",
    "Fuel left in the tank": "Combustible que queda en el depósito",
    "Beside the pump, the laps the fuel lasts. In a race, beside the chequered flag, the laps of fuel left over at the finish.": "Junto al surtidor, las vueltas que dura el combustible. En carrera, junto a la bandera a cuadros, las vueltas de combustible que sobran en meta.",
    "Each tyre empties as it loses grip. It lights up with a sign when it locks, spins or slides.": "Cada neumático se vacía según pierde agarre. Se enciende con una señal cuando se bloquea, patina o desliza.",
    "Braking, acceleration and cornering, as a dot on a dial": "Frenada, aceleración y paso por curva, como un punto en una esfera",
    "Two lamps, blue on the left and yellow on the right. Each one lights up while its flag is out.": "Dos luces piloto, azul a la izquierda y amarilla a la derecha. Cada una se enciende mientras dura su bandera.",
    "An orange lamp is lit while the limiter is on, and flashes while you are too fast. The pit speed limit is always shown. In the pit lane or with the limiter on, so are your speed and the difference.": "Un piloto naranja está encendido mientras el limitador está activo y parpadea si vas demasiado rápido. Siempre muestra el límite de velocidad de boxes. En la calle de boxes o con el limitador activo, también tu velocidad y la diferencia.",
    "360° view, with the cars in the colors they have on the map. When one enters the red ring, the lamp on its side lights up.": "Vista de 360° con los coches del mismo color que en el mapa. Cuando uno entra en el anillo rojo, se enciende la luz de su lado.",
    "Select all": "Marcar todas",
    "Restore selection": "Recuperar selección",
    "Restore the layers you had selected before selecting or deselecting all.": "Recupera las capas que tenías marcadas antes de marcarlas o desmarcarlas todas.",
    "Deselect all": "Desmarcar todas",
    "Hide every overlay module.": "Oculta todos los módulos del overlay.",
    (
        "How solid the background of this module is. Its numbers stay solid. Remembered "
        "between sessions."
    ): ("Opacidad del fondo de este módulo. Sus números no se aclaran. Se guarda entre sesiones."),
    "Give this module its original size back.": "Devuelve a este módulo su tamaño original.",
    "Scale:": "Escala:",
    "Red:": "Rojo:",
    "Yellow:": "Amarillo:",
    "White:": "Blanco:",
    "Full scale (±):": "Fondo de escala (±):",
    "Delta lights": "Luces de delta",
    "Delta dial": "Aguja de delta",
    "Delta": "Delta",
    "Lower the rev limit in Studio": "Baja el límite de RPM en Studio",
    "Rev limit:": "Límite de RPM:",
    "Full scale:": "Fondo de escala:",
    "G-meter": "Medidor de g",
    (
        "Pit-lane speed limit used by the pit-limiter overlay to compute the speed vs "
        "limit delta. LFS default: 80 km/h."
    ): (
        "Límite de velocidad de la calle de boxes con el que el módulo del limitador "
        "calcula la diferencia entre la velocidad y el límite. Valor por defecto de LFS: "
        "80 km/h."
    ),
    "Speed limit:": "Límite de velocidad:",
    "Pit limiter": "Limitador de boxes",
    "Compact layout": "Disposición compacta",
    (
        "Leave the standings out of the session window. A double click on the window "
        "changes the layout too."
    ): (
        "Deja la clasificación fuera de la ventana de sesión. Un doble clic sobre la "
        "ventana también cambia la disposición."
    ),
    "Session info": "Información de sesión",
    "Borderless window mode": "Modo de ventana sin bordes",
    (
        "Use regular top-most windows for overlay modules. Helps visibility when LFS runs "
        "in windowed or borderless (Full screen window) mode.\n"
        "\n"
        "NOTE: Windows cannot draw any overlay over a true DirectX exclusive-fullscreen "
        "game. If overlays are invisible in LFS fullscreen, set 'Full screen window 1' in "
        "LFS\\cfg.txt or use windowed mode."
    ): (
        "Usa ventanas normales, siempre visibles, para los módulos del overlay. Mejora la "
        "visibilidad cuando LFS se ejecuta en ventana o en ventana sin bordes (Full screen "
        "window).\n"
        "\n"
        "NOTA: Windows no puede dibujar ningún overlay sobre un juego en pantalla completa "
        "exclusiva de DirectX. Si los módulos no se ven con LFS a pantalla completa, pon "
        "'Full screen window 1' en LFS\\cfg.txt o usa el modo ventana."
    ),
    "Lock overlays (clicks go through to the game)": "Bloquear el overlay (los clics pasan al juego)",
    (
        "Locked, the overlay modules ignore the mouse: a click or a drag over a module "
        "reaches the game underneath, and nothing can be moved or resized by accident. "
        "Untick to arrange the modules."
    ): (
        "Con el overlay bloqueado, los módulos ignoran el ratón: un clic o un arrastre "
        "sobre un módulo llega al juego que hay debajo y nada se mueve ni cambia de tamaño "
        "por accidente. Desmárcalo para colocar los módulos."
    ),
    (
        "Tip: for overlays over LFS fullscreen, set 'Full screen window 1' in LFS\\cfg.txt "
        "(exclusive fullscreen blocks all overlays system-wide)."
    ): (
        "Consejo: para ver el overlay con LFS a pantalla completa, pon 'Full screen window "
        "1' en LFS\\cfg.txt (la pantalla completa exclusiva bloquea todos los overlays del "
        "sistema)."
    ),
    "Display compatibility": "Compatibilidad de pantalla",
    "Mirror in SteamVR": "Duplicar en SteamVR",
    (
        "Mirror visible layers in SteamVR. Position and size are saved "
        "separately for VR. Desktop opacity does not affect the headset."
    ): (
        "Duplica las capas visibles en SteamVR. La posición y el tamaño se guardan "
        "por separado para RV. La opacidad del escritorio no afecta al visor."
    ),
    "VR": "RV",
    "VR layer": "Capa de RV",
    "Position in VR…": "Colocar en RV…",
    "Reset layer": "Restablecer capa",
    "Horizontal": "Horizontal",
    "Vertical": "Vertical",
    "Width": "Anchura",
    (
        "Drag the marker to position the layer. Distance runs from the eyes to the panel centre. "
        "Only visible layers appear in the headset."
    ): (
        "Arrastra el marcador para colocar la capa. La distancia se mide desde los ojos hasta el centro del panel. "
        "El visor solo muestra las capas visibles."
    ),
    "Anchor here (3 s)": "Fijar aquí (3 s)",
    "Cancel · {n} s": "Cancelar · {n} s",
    "Enable mirroring to set the seat position.": "Activa la duplicación para fijar la posición del asiento.",
    "Look straight ahead to fix all layers to your driving position.": (
        "Mira al frente para fijar todas las capas a tu posición de conducción."
    ),
    "Sit in your driving position and look straight ahead.": (
        "Siéntate en posición de conducción y mira al frente."
    ),
    "Seat fixed until mirroring is turned off.": "Asiento fijado hasta que desactives la duplicación.",
    "Headset tracking unavailable. Previous position kept.": (
        "Sin seguimiento del visor. Se mantiene la posición anterior."
    ),
    "unavailable": "no disponible",
    "VR mirror unavailable: ": "Duplicación en RV no disponible: ",
    ("SteamVR closed: the VR mirror was turned off. Tick the box again when SteamVR is running."): (
        "SteamVR se ha cerrado y la duplicación en RV se ha desactivado. Vuelve a marcar la "
        "casilla cuando SteamVR esté en marcha."
    ),
    "VR mirroring stopped after repeated errors. {error}": (
        "Se ha detenido la duplicación en RV tras varios errores. {error}"
    ),
    "Retrying VR mirroring. {error}": "Reintentando la duplicación en RV. {error}",
    "Cannot place layer {layer}.": "No se puede colocar la capa {layer}.",
    "Cannot draw layer {layer}. {error}": "No se puede dibujar la capa {layer}. {error}",
    "Cannot send layer {layer} to SteamVR.": "No se puede enviar la capa {layer} a SteamVR.",
    "VR mirror active (SteamVR overlay).": "Duplicación en SteamVR activa.",
    "HMD: ": "Visor: ",
    "HMD connected.": "Visor conectado.",
    "HMD not connected.": "Visor no conectado.",
    "LFS scene detected — overlays will composite over your VR view.": "LFS detectado. Las capas aparecerán en el visor.",
    "Scene app: ": "Aplicación de la escena: ",
    "No VR scene focused — start LFS in VR mode to see overlays in your headset.": (
        "No hay ninguna escena de RV en primer plano. Inicia LFS en modo RV para ver las capas en el visor."
    ),
    "Capture running: the layers show live data.": (
        "Captura en marcha: las capas muestran los datos en directo."
    ),
    "Capture stopped: the layers show NO DATA until the next capture.": "Captura detenida: las capas muestran SIN DATOS hasta la próxima captura.",
    "Set up layers at any time. Press Capture above for live data.": "Configura las capas cuando quieras. Pulsa Capturar para ver datos en directo.",
    # --- Overlay modules (short texts: they are drawn in small windows) ----
    "NO DATA": "SIN DATOS",
    "SPEED": "VELOCIDAD",
    "AHEAD": "DELANTE",
    "BEHIND": "DETRÁS",
    "PIT LIMITER": "LIMITADOR DE BOXES",
    "PIT LIMITER OFF": "LIMITADOR APAGADO",
    "LIMIT {speed}": "LÍMITE {speed}",
    "RACE": "CARRERA",
    "QUALIFYING": "CLASIFICACIÓN",
    "PRACTICE": "PRÁCTICA",
    # Session window: captions of its values and headings of its columns.
    "DELTA": "DELTA",
    "LAP": "VUELTA",
    "CUR": "ACT",
    "LAST": "ÚLT",
    "BEST": "MEJ",
    "LEADER": "LÍDER",
    "DRIVER": "PILOTO",
    "GAP": "DIF.",
    "INT": "INT.",
    "-- no classification yet --": "-- aún sin posiciones --",
    "GRIP": "AGARRE",
    # Lights of the grip panel: locked, wheelspin, sliding.
    "no wheel telemetry": "sin telemetría de ruedas",
    # --- Track map panel ---------------------------------------------------
    "Colour by": "Color según",
    (
        "What the line of the map is painted by. One lap is painted; the other selected "
        "laps are the thin lines under it."
    ): (
        "Dato con el que se pinta la línea del mapa. Se pinta una vuelta; las demás "
        "vueltas seleccionadas son las líneas finas que quedan debajo."
    ),
    "The lap that is painted. The other selected laps are the thin lines under it.": (
        "La vuelta que se pinta. Las demás vueltas seleccionadas son las líneas finas que "
        "quedan debajo."
    ),
    "Time gained / lost": "Tiempo ganado / perdido",
    "Throttle / brake": "Acelerador / freno",
    "Tyre state": "Estado de los neumáticos",
    "select two laps": "selecciona dos vueltas",
    (
        "Select two laps: the first is the reference, and the map shows where the other "
        "gains or loses time against it."
    ): (
        "Selecciona dos vueltas: la primera es la referencia y el mapa muestra dónde gana "
        "o pierde tiempo la otra respecto a ella."
    ),
    "no lap position": "sin posición en la vuelta",
    "One of the two laps has no lap position: they cannot be compared along the track.": (
        "Una de las dos vueltas no tiene posición en la vuelta: no se pueden comparar a lo "
        "largo de la pista."
    ),
    "not in this capture": "no está en esta captura",
    "This capture does not hold that data.": "Esta captura no contiene ese dato.",
    "The reference lap: the others are compared with it.": (
        "La vuelta de referencia: las demás se comparan con ella."
    ),
    "{lap} (reference)": "{lap} (referencia)",
    "Time gained (−) / lost (+)": "Tiempo ganado (−) / perdido (+)",
    "Brake (−) / throttle (+)": "Freno (−) / acelerador (+)",
    "Tyres: the worst wheel": "Neumáticos: la rueda que peor va",
    "grip in hand": "con agarre de sobra",
    "near the limit": "cerca del límite",
    "past the limit": "pasado el límite",
    "far past the limit": "muy pasado el límite",
    "Layers": "Capas",
    "Enlarge": "Ampliar",
    "Back": "Volver",
    "Full screen": "Pantalla completa",
    "Exit full screen": "Salir de pantalla completa",
    "Full screen for the entire Observer": "Pantalla completa del Observador",
    "Show all timing columns": "Mostrar todas las columnas de tiempos",
    "Fit timing columns to the panel": "Ajustar las columnas de tiempos al panel",
    "The browser could not switch full screen mode.": "El navegador no ha podido cambiar el modo de pantalla completa.",
    "LFS audio": "Audio de LFS",
    "No audio": "Sin audio",
    "Audio interrupted": "Audio interrumpido",
    "Waiting for audio to resume. Your mute setting will be kept.": (
        "Esperando a que vuelva el audio. Se mantendrá tu elección de sonido."
    ),
    "No audio track. On the LFS PC, restart sharing with LFS audio enabled. If you use the browser’s window picker, also allow the window’s audio.": "Vídeo sin audio. En el PC del juego, vuelve a compartir con «Audio de LFS» activado. Si eliges la ventana en el navegador, permite también compartir su sonido.",
    "Video sharing ended. Use a new code to reconnect.": "Se ha dejado de compartir el vídeo. Usa un código nuevo para volver a conectar.",
    "Unmute": "Activar sonido",
    "Mute": "Silenciar",
    "Share only application audio. If you hear an echo, mute the video. The driver will still hear LFS.": (
        "Comparte solo el audio de la aplicación. Si oyes eco, silencia el vídeo. El piloto seguirá oyendo LFS."
    ),
    "No application audio available. The video will play without sound.": (
        "El audio de la aplicación no está disponible. El vídeo se reproducirá sin sonido."
    ),
    "Mute video": "Silenciar vídeo",
    "Unmute video": "Activar sonido del vídeo",
    "What is drawn on the map besides the laps.": (
        "Lo que se dibuja en el mapa además de las vueltas."
    ),
    "Aerial picture": "Imagen aérea",
    "Track edges": "Bordes de la pista",
    "Corner numbers": "Números de las curvas",
    "Finish line and sectors": "Meta y sectores",
    "Opacity of the aerial picture": "Opacidad de la imagen aérea",
    "Finish": "Meta",
    "The capture does not say which track it is.": "La captura no indica el circuito.",
    ("Cannot draw track edges with an invalid track code."): (
        "No se pueden dibujar los bordes de la pista con un código de circuito no válido."
    ),
    "Track edges not drawn: there is no {file} in {folder}.": (
        "Bordes de la pista no dibujados: no existe {file} en {folder}."
    ),
    "Track edges not drawn: {error}": "Bordes de la pista no dibujados: {error}",
    "Corner numbers not drawn: {reason}.": "Números de las curvas no dibujados: {reason}.",
    "no corner was found on this track": "no se ha encontrado ninguna curva en este circuito",
    "Finish line and sectors not drawn: {reason}.": "Meta y sectores no dibujados: {reason}.",
    "the laps do not reach the finish line": "las vueltas no llegan a la línea de meta",
    "this lap has no lap position to place them with": (
        "esta vuelta no tiene posición en la vuelta con la que situarlos"
    ),
    "Opacity": "Opacidad",
    "Calibrate map…": "Calibrar mapa…",
    (
        "Nudge / scale the track image so it lines up with the racing line. Saved per "
        "environment under your user profile."
    ): (
        "Desplaza o escala la imagen del circuito hasta que coincida con la trazada. Se "
        "guarda por entorno en el perfil de usuario."
    ),
    "Back to start (keep paused)": "Volver al inicio (en pausa)",
    "Slow motion (decrease playback speed)": "Cámara lenta (reduce la velocidad de reproducción)",
    "Play / Pause animation along the lap": "Reproducir o pausar la animación a lo largo de la vuelta",
    "Stop and hide cursor": "Detener y ocultar el cursor",
    "Speed up playback": "Acelerar la reproducción",
    "Jump to end of lap": "Saltar al final de la vuelta",
    "Loop": "Bucle",
    "Restart from t=0 when the end of the lap is reached.": "Vuelve a empezar desde t=0 al llegar al final de la vuelta.",
    "Scrub through the lap. Drag to seek; the cursor and chart crosshairs follow.": (
        "Recorre la vuelta. Arrastra para situarte; el cursor del mapa y el de las "
        "gráficas se mueven a la vez."
    ),
    "Pause animation": "Pausar la animación",
    "Play animation along the lap": "Reproducir la animación a lo largo de la vuelta",
    "Track picture not shown: {file} could not be read.": "Imagen del circuito no mostrada: no se pudo leer {file}.",
    "Calibrate map": "Calibrar mapa",
    (
        "Load a lap first so the map dock knows which environment (BL, AS, KY, …) you want "
        "to calibrate."
    ): (
        "Carga antes una vuelta para que el mapa sepa qué entorno (BL, AS, KY, …) se va a calibrar."
    ),
    "No track image is bundled for environment '{env}'.": "No se incluye ninguna imagen del circuito para el entorno '{env}'.",
    "Calibrate map · {env}": "Calibrar mapa · {env}",
    "Flip image vertically": "Voltear la imagen verticalmente",
    "dx (m, +east)": "dx (m, +este)",
    "dy (m, +north)": "dy (m, +norte)",
    "scale ×": "escala ×",
    (
        "Track images are auto-aligned at 1 m/px centred on the world origin. These "
        "spinners apply optional residual nudges if a particular environment looks off. "
        "Save writes them to your user profile."
    ): (
        "Las imágenes de los circuitos se alinean solas a 1 m/px, centradas en el origen "
        "del mundo. Estos campos aplican pequeños ajustes opcionales por si algún entorno "
        "no encaja del todo. Guardar los escribe en el perfil de usuario."
    ),
    "Could not save calibration: {error}": "No se pudo guardar la calibración: {error}",
    "Saved calibration for {env} to:\n{path}": "Calibración de {env} guardada en:\n{path}",
    # --- Elevation panel ---------------------------------------------------
    "lap position [m]": "posición en la vuelta [m]",
    "banking [deg]": "peralte [°]",
    "{name} cannot be drawn: {error}": "{name} no se puede dibujar: {error}",
    "{name} has no lap position, so it has no place on this axis.": "{name} no tiene posición en la vuelta, así que no se puede situar en este eje.",
    "{name} has no height data.": "{name} no tiene datos de altura.",
    "Reading the terrain of {name}…": "Leyendo el terreno de {name}…",
    "Terrain, surface and banking from {file}.": "Terreno, superficie y peralte tomados de {file}.",
    "Terrain off: {file} could not be read ({error}).": "Terreno desactivado: no se pudo leer {file} ({error}).",
    "Terrain off: {file} has nothing along {track}.": "Terreno desactivado: {file} no contiene nada a lo largo de {track}.",
    (
        "Terrain off: no SMX mesh of {name} in {folder} (a separate download from lfs.net, "
        "see the manual)."
    ): (
        "Terreno desactivado: no hay malla SMX de {name} en {folder} (es una descarga aparte "
        "de lfs.net; el manual lo explica)."
    ),
    "blind crest (less than {metres} m of road in sight)": (
        "cambio de rasante (menos de {metres} m de pista a la vista)"
    ),
    "ground within 25 m of the track": "terreno a menos de 25 m de la pista",
    "asphalt": "asfalto",
    "kerb": "piano",
    "run-off": "escapatoria",
    "grass": "hierba",
    "banking (right-hand axis)": "peralte (eje de la derecha)",
    # --- Race dashboard panel ----------------------------------------------
    "Fuel": "Combustible",
    "No live data. Waiting for the capture…": "Sin datos en directo. Esperando a la captura…",
    "race": "carrera",
    "qualifying": "clasificación",
    "Position": "Posición",
    "Current lap": "Vuelta actual",
    "Last lap": "Última vuelta",
    "Best lap": "Mejor vuelta",
    "Predicted": "Estimada",
    "Δ vs best": "Δ con la mejor",
    "SPB": "SPB",
    "Avg (stint)": "Media (tanda)",
    "stint": "tanda",
    "clean": "limpia",
    "total": "total",
    "Gap ahead": "Diferencia delante",
    "Gap behind": "Diferencia detrás",
    "Pace": "Ritmo",
    "Trend": "Tendencia",
    "No whole laps yet": "Aún no hay vueltas enteras",
    "Each lap appears here as it ends.": "Cada vuelta aparece aquí al terminar.",
    "{laps} left": "quedan {laps}",
    "Stint {n}": "Tanda {n}",
    "Start": "Salida",
    "Follow the newest lap": "Seguir la última vuelta",
    "Reference lap": "Vuelta de referencia",
    "Lap to compare": "Vuelta que se compara",
    "Another whole lap is needed to compare two.": (
        "Hace falta otra vuelta entera para comparar dos."
    ),
    "Let this engineer see my laps": "Permitir que este ingeniero vea mis vueltas",
    "The laps of this session as you drive them, to compare two of them. The page cannot save them.": (
        "Las vueltas de esta sesión según las vas dando, para comparar dos. La página no puede guardarlas."
    ),
    "Fuel laps left": "Vueltas de combustible restantes",
    "Timing": "Tiempos",
    "Gaps to rivals": "Diferencias con los rivales",
    "Fuel / Drive": "Combustible / Conducción",
    "Race classification": "Posiciones de carrera",
    "Avg ({mode})": "Media ({mode})",
    "No classification data yet.": "Aún no hay datos de posiciones.",
    "Qualifying leaderboard": "Tiempos de clasificación",
    "Session leaderboard": "Tiempos de la sesión",
    "Pos": "Pos",
    "Driver": "Piloto",
    "Last": "Última",
    "Best": "Mejor",
    "practice": "práctica",
    "weather {value}": "clima {value}",
    "capture {state} · {n} samples": "captura {state} · {n} muestras",
    "ARMED": "ARMADA",
    "off": "apagada",
    # --- Configure LFS dialog ----------------------------------------------
    "Choose LFS folder…": "Elegir carpeta de LFS…",
    "Choose the folder containing LFS.exe and cfg.txt.": (
        "Elige la carpeta que contiene LFS.exe y cfg.txt."
    ),
    "Automatic": "Automático",
    "Manual": "Manual",
    (
        "Close LFS and choose its folder to check cfg.txt. Studio only changes OutSim and "
        "OutGauge after you confirm."
    ): (
        "Cierra LFS y elige su carpeta para comprobar cfg.txt. Studio solo cambiará OutSim y"
        " OutGauge cuando lo confirmes."
    ),
    "Checking cfg.txt…": "Comprobando cfg.txt…",
    "Apply changes": "Aplicar cambios",
    "Undo": "Deshacer",
    "Changes to review: {keys}": "Cambios por revisar: {keys}",
    (
        "Apply these settings to cfg.txt? Studio will back up the affected entries outside "
        "the game folder."
    ): (
        "¿Aplicar estos ajustes a cfg.txt? Studio guardará una copia de las entradas "
        "afectadas fuera de la carpeta del juego."
    ),
    "Undo the last change to OutSim and OutGauge for this installation?": (
        "¿Deshacer el último cambio de OutSim y OutGauge en esta instalación?"
    ),
    "Saving settings…": "Guardando ajustes…",
    "Settings saved. You can undo this change with LFS closed.": (
        "Ajustes guardados. Puedes deshacer el cambio con LFS cerrado."
    ),
    "Settings restored.": "Ajustes restaurados.",
    "OutSim and OutGauge already match Studio.": (
        "OutSim y OutGauge ya coinciden con los ajustes de Studio."
    ),
    "Check the selected installation. Open LFS once, then close it to create cfg.txt.": (
        "Comprueba la instalación elegida. Abre LFS una vez y ciérralo para crear cfg.txt."
    ),
    "The settings changed or contain conflicting entries. Check cfg.txt and try again.": (
        "Los ajustes han cambiado o "
        "hay entradas incompatibles. "
        "Revisa cfg.txt y vuelve a "
        "intentarlo."
    ),
    ("Studio could not access the configuration safely. Close LFS and check file permissions."): (
        "Studio no pudo acceder a la configuración de forma segura. Cierra LFS y comprueba "
        "los permisos del archivo."
    ),
    "Display mode": "Modo de pantalla",
    "LFS default": "Según LFS",
    "Windowed": "En ventana",
    "Keep the screen mode saved in LFS.": "Usa el modo de pantalla guardado en LFS.",
    "Keep Studio and other windows accessible while driving.": (
        "Mantén Studio y otras ventanas a mano mientras conduces."
    ),
    "Use the whole screen. Desktop overlays may be hidden in exclusive full screen.": (
        "Usa toda la pantalla. En "
        "pantalla completa exclusiva "
        "pueden ocultarse los "
        "overlays de escritorio."
    ),
    "InSim starts automatically. This button does not start capture or sharing.": (
        "InSim se activa automáticamente. Este botón no inicia la captura ni comparte la sesión."
    ),
    "Start LFS with InSim": "Iniciar LFS con InSim",
    "Driver / Engineer": "Piloto / Ingeniero",
    "Once per installation": "Una vez por instalación",
    (
        "Close LFS and back up <code>cfg.txt</code> in its folder. Replace only the "
        "<b>OutSim</b> and <b>OutGauge</b> lines with this block, without duplicates. Save "
        "the file."
    ): (
        "Cierra LFS y haz una copia de seguridad de <code>cfg.txt</code> en la carpeta del "
        "juego. Sustituye solo las líneas de <b>OutSim</b> y <b>OutGauge</b> por este "
        "bloque, sin duplicarlas. Guarda el archivo."
    ),
    "Copy cfg.txt lines": "Copiar líneas para cfg.txt",
    "Check copied lines": "Comprobar líneas copiadas",
    (
        "Copy only the OutSim and OutGauge lines from your file, then click here to compare "
        "them with Studio."
    ): (
        "Copia solo las líneas de OutSim y OutGauge de tu archivo y pulsa aquí para "
        "compararlas con los ajustes de Studio."
    ),
    "The copied lines match Studio.": "Las líneas copiadas coinciden con los ajustes de Studio.",
    "Check these settings for missing, repeated or different values: {keys}": (
        "Faltan valores, están repetidos o son distintos. Revisa estos ajustes: {keys}"
    ),
    "No OutSim or OutGauge lines found. Copy those lines from your file first.": (
        "No se encontraron líneas de OutSim ni de OutGauge. Cópialas primero de tu archivo."
    ),
    "Each manual start": "En cada inicio manual",
    "In LFS, press T, enter this command in the chat and press Enter.": (
        "En LFS, pulsa T, escribe este comando en el chat y pulsa Intro."
    ),
    "Copy InSim command": "Copiar comando de InSim",
    "Check the connection": "Comprobar la conexión",
    (
        "With capture running, drive in cockpit view. Check wheel data (OutSim), gear and "
        "fuel (OutGauge)."
    ): (
        "Con la captura activa, conduce desde la cabina. Comprueba los datos de las ruedas "
        "(OutSim), la marcha y el combustible (OutGauge)."
    ),
    "For spectator timing, open Observer and select Spectator. No capture is needed.": (
        "Para ver los tiempos, abre "
        "Observador y elige "
        "Espectador. No hace falta "
        "iniciar una captura."
    ),
    ("If LFS runs on another PC, replace both IP addresses with this PC’s network address."): (
        "Si LFS se ejecuta en otro PC, sustituye las dos direcciones IP por la dirección de "
        "este PC en la red."
    ),
    "These ports apply to the next capture.": "Estos puertos se usarán en la próxima captura.",
    "Close": "Cerrar",
    "Copied to clipboard.": "Copiado al portapapeles.",
    ("Clipboard unavailable. Select and copy the text manually."): (
        "El portapapeles no está disponible. Selecciona y copia el texto a mano."
    ),
    # --- RAF import --------------------------------------------------------
    "Importing {0}…": "Importando {0}…",
    "Cancel": "Cancelar",
    "Import RAF": "Importar RAF",
    "Reading {0}…": "Leyendo {0}…",
    "Converting {0}…": "Convirtiendo {0}…",
    "Writing the lap of {0}…": "Escribiendo la vuelta de {0}…",
    "No full lap recovered from this RAF.": "No se ha recuperado ninguna vuelta completa de este RAF.",
    "Imported {0} lap(s) into {1}.": "Se han importado {0} vuelta(s) en {1}.",
    "Failed to read RAF: {0}": "No se pudo leer el RAF: {0}",
    # --- Channel guide and user manual -------------------------------------
    "Unit": "Unidad",
    "What it is &amp; how to read it": "Qué es y cómo leerlo",
    "Channel &amp; telemetry guide": "Guía de canales y telemetría",
    (
        "This panel explains, in plain language, how to read every plot and what each "
        "channel measures. No telemetry background required."
    ): (
        "Este panel explica, en lenguaje claro, cómo leer cada gráfica y qué mide cada "
        "canal. No hace falta saber de telemetría."
    ),
    "Key channels and how to read them": "Canales clave y cómo leerlos",
    "Channels by group": "Canales por grupo",
    "Channel & telemetry guide": "Guía de canales y telemetría",
    "User manual": "Manual de usuario",
    "Could not open user manual: {err}": "No se pudo abrir el manual de usuario: {err}",
    "User manual file not found: reinstalling the application should bring it back.": (
        "No se encontró el archivo del manual: reinstalar la aplicación debería recuperarlo."
    ),
    "Driver focus": "Enfoque de piloto",
    "Engineer focus": "Enfoque de ingeniero",
    "How to read it": "Cómo leerlo",
    "Skins…": "Skins…",
    "Request skins": "Solicitar skins",
    "Pause the replay in LFS first to avoid a jump in playback.": (
        "Pausa la repetición en LFS para evitar un salto en la reproducción."
    ),
    (
        "LFS will reload the replay at this pause point to request missing skins. Timing and selections may reset. "
        "High-resolution skins may cost LFS credits."
    ): (
        "LFS volverá a cargar la repetición en este punto para pedir las skins que faltan. Los tiempos y selecciones pueden reiniciarse. "
        "Las de alta resolución pueden consumir créditos de LFS."
    ),
    "Skin request sent to LFS.": "Solicitud de skins enviada a LFS.",
    "LFS accepted the skin request.": "LFS ha aceptado la solicitud de skins.",
    "Skin request failed.": "Ha fallado la solicitud de skins.",
    "The camera or alert has changed. Choose again.": (
        "La cámara o el aviso han cambiado. Vuelve a elegir."
    ),
    "These controls change the view in LFS. The map and tracked drivers stay independent.": (
        "Estos controles cambian la vista de LFS. El mapa y los pilotos de Seguimiento son independientes."
    ),
}


def catalogue(language: str) -> dict[str, str]:
    """Load only the extra catalogue the user needs. Imports are cached by Python."""
    if language == LANG_SPANISH:
        return _ES
    if language == LANG_FRENCH:
        from .i18n_fr import FR

        return FR
    if language == LANG_GERMAN:
        from .i18n_de import DE

        return DE
    if language == LANG_ITALIAN:
        from .i18n_it import IT

        return IT
    if language == LANG_PORTUGUESE:
        from .i18n_pt import PT

        return PT
    if language == LANG_RUSSIAN:
        from .i18n_ru import RU

        return RU
    if language == LANG_CHINESE:
        from .i18n_zh import ZH

        return ZH
    if language == LANG_TURKISH:
        from .i18n_tr import TR

        return TR
    return {}


__all__ = [
    "AVAILABLE_LANGS",
    "LANGUAGE_NAMES",
    "LANG_CHINESE",
    "LANG_ENGLISH",
    "LANG_FRENCH",
    "LANG_GERMAN",
    "LANG_ITALIAN",
    "LANG_PORTUGUESE",
    "LANG_RUSSIAN",
    "LANG_SPANISH",
    "LANG_TURKISH",
    "catalogue",
    "channel_group",
    "channel_label",
    "channel_text",
    "current_language",
    "install_translator",
    "preferred_language",
    "restart_application",
    "restart_command",
    "set_language",
    "tr",
    "tr_noop",
    "upper",
]
