"""Studio's texts in Spanish, and the language the interface runs in.

The code is written in English; every text a user can read goes through
:func:`tr`, which looks it up in the table at the end of this module
when the interface runs in Spanish::

    from .i18n import tr
    self._save = QPushButton(tr("Save"))
    self._status.setText(tr("{n} laps loaded").format(n=count))

A text that exists before the application does (a class attribute, a
module-level table) cannot be translated where it is written: mark it
with :func:`tr_noop` and translate it where it is shown::

    LABEL = tr_noop("AHEAD")
    ...
    painter.drawText(rect, flags, tr(self.LABEL))

Channel names, units and explanations have their own Spanish tables in
:mod:`lfs_telemetry.telemetry.i18n_es`, next to the channel registry;
:func:`channel_label` and :func:`channel_text` give them in the language
of the interface.

``tests/studio/test_i18n_complete.py`` reads the source and fails when a
text passed to ``tr()`` has no Spanish entry, when a text reaches a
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
stint                      stint (masculine, not translated)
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
reference line / AI line   línea de referencia / línea de la IA
track environment          entorno
kerb                       piano
blind crest                cambio de rasante
banking / slope            peralte / pendiente
capture                    captura
workspace                  espacio de trabajo
channel                    canal
workbook                   libro de trabajo
worksheet                  hoja
component (card)           componente
template                   plantilla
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
to patch (cfg.txt)         parchear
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
spring / anti-roll bar     muelle / barra estabilizadora
camber / toe               caída / convergencia
ride height / rake         altura libre / rake
setup                      reglajes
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
LANG_ENGLISH: Final[str] = "en"
LANG_SPANISH: Final[str] = "es"
AVAILABLE_LANGS: Final[tuple[str, ...]] = (LANG_ENGLISH, LANG_SPANISH)

# The translator installed by :func:`install_translator`, kept alive by
# reference so Qt does not drop it.
_translator: DictTranslator | None = None
# The language the interface was built in; ``None`` until the first
# :func:`install_translator`.
_active_language: str | None = None


def tr(text: str, *, context: str = _CONTEXT) -> str:
    """Translate ``text`` via the global translator.

    Safe to call before a :class:`QCoreApplication` exists: it then
    returns ``text`` unchanged.
    """
    app = QCoreApplication.instance()
    if app is None:
        return text
    return QCoreApplication.translate(context, text)


def tr_noop(text: str) -> str:
    """Mark ``text`` as interface text and return it unchanged.

    For texts written where nothing can be translated yet (class
    attributes, module tables): whoever shows them calls ``tr()`` on the
    value. The completeness test requires a Spanish entry for them.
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
    return LANG_SPANISH if sys_lang == "es" else LANG_ENGLISH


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
    _translator = DictTranslator(_DICTS.get(lang, {}), qt_catalogue=_load_qt_translator(lang))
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
    if current_language() == LANG_SPANISH:
        from ..telemetry.i18n_es import _GROUP_ES_FALLBACK

        return _GROUP_ES_FALLBACK.get(group, group)
    return group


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
    # --- Main window and menus ---------------------------------------------
    "Captures": "Capturas",
    "Channels": "Canales",
    "Track map": "Mapa del circuito",
    "Elevation": "Altimetría",
    "Workspace: {path}": "Espacio de trabajo: {path}",
    "&File": "&Archivo",
    "Open Workspace…": "Abrir espacio de trabajo…",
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
    "English": "English",
    "Spanish": "Castellano",
    "&Tools": "&Herramientas",
    "Configure LFS…": "Configurar LFS…",
    (
        "Write the OutSim and OutGauge settings the capture needs into LFS cfg.txt. InSim "
        "is switched on inside LFS with /insim."
    ): (
        "Escribe en cfg.txt de LFS los ajustes de OutSim y OutGauge que necesita la "
        "captura. InSim se activa dentro de LFS con /insim."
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
    "Lap cache cleared: {n} files, {mb:.0f} MB freed.": "Caché de vueltas vaciada: {n} archivos, {mb:.0f} MB liberados.",
    "Import RAF replay-analyser file": "Importar un archivo RAF del analizador de repeticiones",
    "LFS RAF files (*.raf);;All files (*)": "Archivos RAF de LFS (*.raf);;Todos los archivos (*)",
    (
        "LFS Race Engineer {version}\n"
        "Native dockable analyser built on PySide6 + pyqtgraph.\n"
        "\n"
        "To stream telemetry, LFS needs OutSim and OutGauge entries in cfg.txt: use “Tools "
        "→ Configure LFS…” to write them, or copy the snippet by hand.\n"
        "InSim has no cfg.txt entry: type /insim {port} in LFS."
    ): (
        "LFS Race Engineer {version}\n"
        "Analizador nativo de paneles acoplables, hecho con PySide6 y pyqtgraph.\n"
        "\n"
        "Para enviar telemetría, LFS necesita entradas de OutSim y OutGauge en cfg.txt: "
        "usa “Herramientas → Configurar LFS…” para escribirlas, o copia el fragmento a "
        "mano.\n"
        "InSim no tiene entrada en cfg.txt: escribe /insim {port} en LFS."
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
    # --- Telemetry tab: workbooks, worksheets and components ---------------
    "Edit component": "Editar componente",
    "Title": "Título",
    "Graph": "Gráfica",
    "Bar": "Barras",
    "XY scatter": "Dispersión XY",
    "Overlay traces": "Superponer trazas",
    "Normalize traces (0–1)": "Normalizar trazas (0–1)",
    "X channel": "Canal X",
    "Y channel": "Canal Y",
    "Channels (max {n}):": "Canales (máx. {n}):",
    "{n} / {max} selected — over the limit.": "{n} / {max} seleccionados — por encima del límite.",
    "{n} / {max} selected.": "{n} / {max} seleccionados.",
    "An XY scatter needs one channel for each axis.": "Una dispersión XY necesita un canal para cada eje.",
    "Too many channels": "Demasiados canales",
    "Pick at most {n} channels per component.": "Elige como máximo {n} canales por componente.",
    "lap mean": "media de la vuelta",
    "value at {where}": "valor en {where}",
    "The bars follow the cursor of the graphs: move it over a graph.": "Las barras siguen al cursor de las gráficas: muévelo sobre una gráfica.",
    "Overlaid": "Superpuestas",
    "Norm.": "Norm.",
    "Remove component": "Quitar componente",
    "Move component up": "Subir componente",
    "Move component down": "Bajar componente",
    "Edit component…": "Editar componente…",
    "‘{kind}’ components cannot be shown by this version.": "Esta versión no puede mostrar componentes de tipo ‘{kind}’.",
    "This component could not be updated: {error}": "No se pudo actualizar este componente: {error}",
    "(no channels)": "(sin canales)",
    "{first} (+{rest} more)": "{first} (+{rest} más)",
    "This worksheet is empty. Add a component with “+ Graph”.": "Esta hoja está vacía. Añade un componente con «+ Gráfica».",
    "Workbook:": "Libro de trabajo:",
    "Templates": "Plantillas",
    "Save": "Guardar",
    "Save the workbook to its file. A template is saved as a new workbook.": "Guarda el libro de trabajo en su archivo. Una plantilla se guarda como un libro nuevo.",
    "Save as…": "Guardar como…",
    "Save a copy of the workbook under another name.": "Guarda una copia del libro de trabajo con otro nombre.",
    "Delete this saved workbook. Templates cannot be deleted.": "Elimina este libro de trabajo guardado. Las plantillas no se pueden eliminar.",
    "X-axis: ": "Eje X: ",
    "Distance": "Distancia",
    "Time": "Tiempo",
    "+ Worksheet": "+ Hoja",
    "+ Graph": "+ Gráfica",
    "+ Bar": "+ Barras",
    "No laps selected": "Ninguna vuelta seleccionada",
    "Link X": "Enlazar X",
    "Zoom and pan every graph of the worksheet together.": "Aplica el zoom y el desplazamiento a todas las gráficas de la hoja a la vez.",
    "Reset zoom": "Restablecer zoom",
    (
        "Show the whole lap again on every graph of this worksheet. Double-clicking a "
        "graph does it for that graph."
    ): (
        "Vuelve a mostrar la vuelta completa en todas las gráficas de esta hoja. Un doble "
        "clic en una gráfica lo hace para esa gráfica."
    ),
    "Export PNG…": "Exportar PNG…",
    (
        "Save a picture of the active component, with a heading that says what it shows: "
        "car, track, laps and their times."
    ): (
        "Guarda una imagen del componente activo, con un encabezado que dice qué muestra: "
        "coche, circuito, vueltas y sus tiempos."
    ),
    "Active component…": "Componente activo…",
    "Whole worksheet…": "Hoja completa…",
    "Export CSV…": "Exportar CSV…",
    (
        "Save the data the active component shows as a table that describes itself: laps, "
        "units and the meaning of every column. For a graph, every sample of the visible range."
    ): (
        "Guarda los datos que muestra el componente activo en una tabla que se explica sola: "
        "vueltas, unidades y significado de cada columna. En una gráfica, todas las muestras "
        "del tramo visible."
    ),
    "Active component: every sample in view…": "Componente activo: todas las muestras a la vista…",
    "Active component: one row every {step} m…": "Componente activo: una fila cada {step} m…",
    "Whole worksheet: one row every {step} m…": "Hoja completa: una fila cada {step} m…",
    "Export worksheet as PNG": "Exportar la hoja como PNG",
    "Export a table by distance as CSV": "Exportar una tabla por distancia como CSV",
    "This worksheet has nothing to export yet.": "Esta hoja todavía no tiene nada que exportar.",
    "A table by distance needs the x-axis set to Distance.": (
        "Una tabla por distancia necesita el eje X en Distancia."
    ),
    # --- the question pages (widgets/question_page.py, question_pages.py) ---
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
    "Where do I gain and lose time, and why?": "¿Dónde gano y pierdo tiempo, y por qué?",
    "Corner by corner": "Curva a curva",
    (
        "In brackets, the difference to the reference lap. The last column is the time "
        "each corner cost (+) or gave (−): start with the largest."
    ): (
        "Entre paréntesis, la diferencia con la vuelta de referencia. La última columna es "
        "el tiempo que costó (+) o dio (−) cada curva: empieza por la mayor."
    ),
    (
        "The shaded bands are the corners, numbered as on the map: compare how each lap "
        "arrives, how low it goes and how it leaves."
    ): (
        "Las bandas sombreadas son las curvas, numeradas como en el mapa: compara cómo "
        "llega cada vuelta, hasta dónde baja y cómo sale."
    ),
    "Throttle and brake": "Acelerador y freno",
    "Where each pedal goes on and comes off around every corner.": (
        "Dónde se pisa y se suelta cada pedal alrededor de cada curva."
    ),
    "How much lock each corner takes, and whether it is corrected on the way.": (
        "Cuánto volante pide cada curva y si se corrige por el camino."
    ),
    "Corner": "Curva",
    "In [km/h]": "Entrada [km/h]",
    "Lowest [km/h]": "Mínima [km/h]",
    "Out [km/h]": "Salida [km/h]",
    "Brakes [m before]": "Frena [m antes]",
    "Full throttle [m after]": "A fondo [m después]",
    "Where the brake pedal first went on for the corner: metres before its apex.": (
        "Dónde se pisó por primera vez el freno para la curva: metros antes de su vértice."
    ),
    "Where the throttle was floored again: metres after the apex (negative: before it).": (
        "Dónde se volvió a pisar a fondo: metros después del vértice (negativo: antes)."
    ),
    "Seconds in the corner with a wheel locked, spinning or sliding sideways.": (
        "Segundos en la curva con una rueda bloqueada, patinando o deslizando de lado."
    ),
    "Time the corner cost (+) or gave (−) against the reference lap.": (
        "Tiempo que costó (+) o dio (−) la curva respecto a la vuelta de referencia."
    ),
    "Past the limit [s]": "Pasado el límite [s]",
    "Δ ref [s]": "Δ ref. [s]",
    "Straights": "Rectas",
    "lock {seconds}": "bloq. {seconds}",
    "spin {seconds}": "pat. {seconds}",
    "slide {seconds}": "desl. {seconds}",
    "Click a corner to see it on the graphs and on the map.": (
        "Haz clic en una curva para verla en las gráficas y en el mapa."
    ),
    # --- the Set-up tab (widgets/setup_page.py) ----------------------------
    "Set-up": "Reglajes",
    (
        "The engine works nearer its peak out of every corner and down every straight, and is "
        "at its power at the end of the longest one: the most top speed it can give there."
    ): (
        "El motor trabaja más cerca de su máximo a la salida de cada curva y en cada recta, y "
        "está en su potencia al final de la más larga: la mayor punta que puede dar ahí."
    ),
    (
        "They are gears for this track: on another one the slowest corner and the longest "
        "straight are others."
    ): (
        "Son marchas para este circuito: en otro, la curva más lenta y la recta más larga son "
        "otras."
    ),
    (
        "This comes from the inputs more than from the car: a gamepad or a keyboard is all or "
        "nothing. The change makes the car forgive them."
    ): (
        "Esto viene de los mandos más que del coche: un mando o un teclado son todo o nada. El "
        "cambio hace que el coche los perdone."
    ),
    "First": "Primera",
    "Second": "Segunda",
    "Third": "Tercera",
    "Fourth": "Cuarta",
    "Fifth": "Quinta",
    "Sixth": "Sexta",
    "Seventh": "Séptima",
    (
        "The brake pedal goes from nothing to everything at once, and the front wheels are "
        "locked {front_lock_pct:.0f} % of the time on the brakes ({front_lock_s:.1f} s a lap; "
        "the rear ones {rear_lock_s:.1f} s). A locked wheel counts by the load it carries."
    ): (
        "El pedal de freno pasa de nada a todo de golpe, y las ruedas delanteras van "
        "bloqueadas el {front_lock_pct:.0f} % del tiempo de frenada ({front_lock_s:.1f} s por "
        "vuelta; las traseras {rear_lock_s:.1f} s). Una rueda bloqueada cuenta por la carga "
        "que lleva."
    ),
    (
        "The front wheels lock first: locked {front_lock_pct:.0f} % of the time on the brakes "
        "({front_lock_s:.1f} s a lap), against {rear_lock_s:.1f} s of the rear ones. A locked "
        "wheel counts by the load it carries."
    ): (
        "Las ruedas delanteras bloquean antes: bloqueadas el {front_lock_pct:.0f} % del tiempo "
        "de frenada ({front_lock_s:.1f} s por vuelta), frente a {rear_lock_s:.1f} s de las "
        "traseras. Una rueda bloqueada cuenta por la carga que lleva."
    ),
    (
        "The rear wheels lock first: locked {rear_lock_pct:.0f} % of the time on the brakes "
        "({rear_lock_s:.1f} s a lap), against {front_lock_s:.1f} s of the front ones. A locked "
        "wheel counts by the load it carries."
    ): (
        "Las ruedas traseras bloquean antes: bloqueadas el {rear_lock_pct:.0f} % del tiempo de "
        "frenada ({rear_lock_s:.1f} s por vuelta), frente a {front_lock_s:.1f} s de las "
        "delanteras. Una rueda bloqueada cuenta por la carga que lleva."
    ),
    (
        "In the hard braking in a straight line ({balance_s:.1f} s a lap) the front tyres make "
        "{front_now_pct:.0f} % of the braking force. With the load each wheel carries there, "
        "both axles would be as near their limit with {even_front_pct:.0f} %."
    ): (
        "En la frenada fuerte en recta ({balance_s:.1f} s por vuelta) los neumáticos "
        "delanteros hacen el {front_now_pct:.0f} % de la fuerza de frenado. Con la carga que "
        "lleva ahí cada rueda, los dos ejes quedarían igual de cerca de su límite con el "
        "{even_front_pct:.0f} %."
    ),
    (
        "With the pedal at its end the car slows at {full_pedal_g:.2f} g. Its tyres showed a "
        "grip of {front_peak:.2f} in front and {rear_peak:.2f} behind in these laps: with both "
        "axles at it the car would slow at {best_g:.2f} g, {gain_pct:.0f} % more. The brakes "
        "run out before the tyres do."
    ): (
        "Con el pedal a fondo el coche frena a {full_pedal_g:.2f} g. Sus neumáticos mostraron "
        "un agarre de {front_peak:.2f} delante y {rear_peak:.2f} detrás en estas vueltas: con "
        "los dos ejes en él el coche frenaría a {best_g:.2f} g, un {gain_pct:.0f} % más. Los "
        "frenos se acaban antes que los neumáticos."
    ),
    (
        "The pedal at its end asks the tyres for more than they hold: they showed a grip of "
        "{front_peak:.2f} in front and {rear_peak:.2f} behind in these laps, and the wheels "
        "lock before the pedal gets there."
    ): (
        "El pedal a fondo pide a los neumáticos más de lo que aguantan: mostraron un agarre de "
        "{front_peak:.2f} delante y {rear_peak:.2f} detrás en estas vueltas, y las ruedas "
        "bloquean antes de que el pedal llegue al final."
    ),
    (
        "The steering is at its end ({lock_deg:.0f}°) {at_lock_pct:.0f} % of the time in the "
        "corners, and the front tyres slide {front_slide_pct:.0f} % of it ({front_slide_s:.1f} "
        "s a lap): they are turned further than they can grip."
    ): (
        "La dirección va a tope ({lock_deg:.0f}°) el {at_lock_pct:.0f} % del tiempo en curva, "
        "y los neumáticos delanteros deslizan el {front_slide_pct:.0f} % de ese tiempo "
        "({front_slide_s:.1f} s por vuelta): van más girados de lo que pueden agarrar."
    ),
    (
        "In the corners the front tyres work at {balance_deg:.1f}° more slip than the rear "
        "ones and slide {front_slide_pct:.0f} % of the time ({front_slide_s:.1f} s a lap): the "
        "car understeers."
    ): (
        "En las curvas los neumáticos delanteros trabajan con {balance_deg:.1f}° más de deriva "
        "que los traseros y deslizan el {front_slide_pct:.0f} % del tiempo "
        "({front_slide_s:.1f} s por vuelta): el coche subvira."
    ),
    (
        "In the corners the rear tyres slide {rear_slide_pct:.0f} % of the time "
        "({rear_slide_s:.1f} s a lap; the front ones {front_slide_s:.1f} s): the car "
        "oversteers."
    ): (
        "En las curvas los neumáticos traseros deslizan el {rear_slide_pct:.0f} % del tiempo "
        "({rear_slide_s:.1f} s por vuelta; los delanteros {front_slide_s:.1f} s): el coche "
        "sobrevira."
    ),
    (
        "One driven wheel spins alone out of the corners, {spin_pct:.0f} % of the time on the "
        "throttle: {spin_left_s:.1f} s a lap the left one, {spin_right_s:.1f} s the right one."
    ): (
        "Una rueda motriz patina sola a la salida de las curvas, el {spin_pct:.0f} % del "
        "tiempo acelerando: {spin_left_s:.1f} s por vuelta la izquierda, {spin_right_s:.1f} s "
        "la derecha."
    ),
    (
        "The throttle goes from nothing to everything at once, and a driven wheel spins "
        "{spin_pct:.0f} % of the time on it ({spin_left_s:.1f} s a lap the left one, "
        "{spin_right_s:.1f} s the right one)."
    ): (
        "El acelerador pasa de nada a todo de golpe, y una rueda motriz patina el "
        "{spin_pct:.0f} % del tiempo acelerando ({spin_left_s:.1f} s por vuelta la izquierda, "
        "{spin_right_s:.1f} s la derecha)."
    ),
    (
        "In the corners the front tyre that carries the load leans {lean_deg:.1f}° outwards on "
        "the road: it works on its outer edge."
    ): (
        "En las curvas el neumático delantero que lleva la carga se inclina {lean_deg:.1f}° "
        "hacia fuera sobre el asfalto: trabaja sobre su borde exterior."
    ),
    (
        "In the corners the rear tyre that carries the load leans {lean_deg:.1f}° outwards on "
        "the road: it works on its outer edge."
    ): (
        "En las curvas el neumático trasero que lleva la carga se inclina {lean_deg:.1f}° "
        "hacia fuera sobre el asfalto: trabaja sobre su borde exterior."
    ),
    (
        "At full throttle the gears keep {power_pct:.1f} % of the engine's peak power on tap; "
        "these would keep {power_best_pct:.1f} %. At the top speed of the lap ({top_kmh:.0f} "
        "km/h) top gear turns {top_gear_rpm:.0f} rpm, with the power peaking at "
        "{peak_power_rpm:.0f}: the engine has {top_power_pct:.0f} % of it there, and would "
        "have {top_power_best_pct:.0f} % at {top_gear_best_rpm:.0f} rpm."
    ): (
        "A fondo, las marchas dejan disponible el {power_pct:.1f} % de la potencia máxima del "
        "motor; estas dejarían el {power_best_pct:.1f} %. A la velocidad punta de la vuelta "
        "({top_kmh:.0f} km/h) la marcha más larga gira a {top_gear_rpm:.0f} rpm, con la "
        "potencia máxima a {peak_power_rpm:.0f}: el motor tiene ahí el {top_power_pct:.0f} % "
        "de ella, y tendría el {top_power_best_pct:.0f} % a {top_gear_best_rpm:.0f} rpm."
    ),
    (
        "In the hard braking in a straight line ({balance_s:.1f} s a lap) the rear tyres are "
        "past their grip {rear_past_pct:.0f} % of the time and the front ones "
        "{front_past_pct:.0f} %. A tyre past its grip gives what it holds, whatever its brake "
        "asks, so what the brakes ask is taken from the set-up: {front_now_pct:.0f} % to the "
        "front. With the load each wheel carries there, both axles would be as near their "
        "limit with {even_front_pct:.0f} %."
    ): (
        "En la frenada fuerte en recta ({balance_s:.1f} s por vuelta) los neumáticos traseros "
        "van pasados de su agarre el {rear_past_pct:.0f} % del tiempo y los delanteros el "
        "{front_past_pct:.0f} %. Un neumático pasado de su agarre da lo que aguanta, pida lo "
        "que pida su freno, así que lo que piden los frenos se toma de los reglajes: "
        "{front_now_pct:.0f} % delante. Con la carga que lleva ahí cada rueda, los dos ejes "
        "quedarían igual de cerca de su límite con el {even_front_pct:.0f} %."
    ),
    (
        "With the pedal at full the wheels stay at the edge of locking instead of past it."
    ): "Con el pedal a fondo las ruedas se quedan al borde del bloqueo en vez de pasarlo.",
    (
        "The rear tyres do their share of the braking: the car slows harder before the front "
        "ones reach their limit."
    ): (
        "Los neumáticos traseros hacen su parte de la frenada: el coche frena más antes de que "
        "los delanteros lleguen a su límite."
    ),
    ("At full steering the front tyres are turned to about where they grip most, not past it."): (
        "Con la dirección a tope los neumáticos delanteros quedan girados más o menos donde "
        "más agarran, no más allá."
    ),
    (
        "More grip at the front in the middle of the corner: less understeer."
    ): "Más agarre delante en mitad de la curva: menos subviraje.",
    "More grip at the rear in the corner: less oversteer.": (
        "Más agarre detrás en la curva: menos sobreviraje."
    ),
    (
        "Both driven wheels pull out of the corner: the inside one stops spinning alone."
    ): "Las dos ruedas motrices tiran a la salida: la interior deja de patinar sola.",
    (
        "The loaded tyre stands nearer upright on the road in the corners: more of its tread "
        "works, more grip at the axle that works harder there. Measured in LFS: about a tenth "
        "of a second a lap for each degree."
    ): (
        "El neumático cargado queda más vertical sobre el asfalto en las curvas: trabaja más "
        "banda de rodadura, más agarre en el eje que más trabaja ahí. Medido en LFS: en torno "
        "a una décima por vuelta por cada grado."
    ),
    (
        "Once you press the pedal part of the way, you will want the strength back."
    ): "Cuando pises el pedal solo en parte, querrás recuperar la fuerza.",
    (
        "Too far back and the rear locks first: the car turns round under braking."
    ): "Demasiado hacia atrás y bloquean antes las traseras: el coche se cruza al frenar.",
    (
        "The tightest corner and catching a slide need lock: do not go under what they ask for."
    ): "La curva más cerrada y corregir un derrape necesitan giro: no bajes de lo que piden.",
    "More roll, and a car slower to change direction.": (
        "Más balanceo, y un coche más lento en los cambios de dirección."
    ),
    "Go too far and the car understeers.": "Si te pasas, el coche subvira.",
    (
        "The braking did not change when it was measured. Do not go past upright: a tyre that "
        "leans inwards under load loses much more than one that leans outwards."
    ): (
        "La frenada no cambió cuando se midió. No pases de la vertical: un neumático que se "
        "inclina hacia dentro con carga pierde mucho más que uno que se inclina hacia fuera."
    ),
    (
        "More understeer on the power with front-wheel drive; a sharper slide with rear-wheel "
        "drive."
    ): (
        "Más subviraje al acelerar con tracción delantera; un derrape más brusco con tracción "
        "trasera."
    ),
    (
        "Nothing in the garage presses the throttle more gently. A less sensitive trigger (the "
        "dead zone and the curve of the controller, in the options of LFS) or pressing it part "
        "of the way out of slow corners is what takes the wheelspin away."
    ): (
        "Nada del garaje pisa el acelerador con más suavidad. Un gatillo menos sensible (la "
        "zona muerta y la curva del mando, en las opciones de LFS) o pisarlo solo en parte a "
        "la salida de las curvas lentas es lo que quita el patinaje."
    ),
    (
        "Give the set-up file of these laps: the change is made on a copy of it."
    ): "Da el archivo de reglajes de estas vueltas: el cambio se hace sobre una copia suya.",
    "This set-up has no such setting to move.": "Estos reglajes no tienen ese ajuste.",
    "Base": "Base",
    "Final trim": "Afinado",
    (
        "the brakes, the steering and the gearbox, which every other reading depends on"
    ): "los frenos, la dirección y el cambio, de los que depende todo lo que se lee después",
    "the grip of each axle in the corners": "el agarre de cada eje en las curvas",
    (
        "the way out of the corners, and everything again with all the changes in"
    ): "la salida de las curvas, y todo otra vez con todos los cambios puestos",
    "Calibration {step} of {count} · {name}": "Calibración {step} de {count} · {name}",
    (
        "These laps average {now}; the stint this set-up was read from, {before}: {gap} s a "
        "lap slower."
    ): (
        "Estas vueltas dan de media {now}; el stint del que se leyeron estos reglajes, "
        "{before}: {gap} s por vuelta más lento."
    ),
    "Max per wheel": "Máxima fuerza por rueda",
    "Brake balance (front)": "Reparto de frenos (delante)",
    "Maximum lock": "Ángulo de giro máximo",
    "Anti roll (front)": "Barra estabilizadora (delante)",
    "Anti roll (rear)": "Barra estabilizadora (detrás)",
    "Locking (power)": "Bloqueo (acel)",
    "Camber adjust (front)": "Ajuste de caída (delante)",
    "Camber adjust (rear)": "Ajuste de caída (detrás)",
    "Suspension, front": "Suspensión, delante",
    "Suspension, rear": "Suspensión, detrás",
    "Final drive, differential": "Marchas, diferencial",
    "Tyres, front": "Neumáticos, delante",
    "Tyres, rear": "Neumáticos, detrás",
    "{gear} {pct} % longer": "{gear} un {pct} % más larga",
    "about {pct} % less": "un {pct} % menos",
    (
        "With the pedal at its end the tyres work at the edge of their grip: the car stops in "
        "less road."
    ): (
        "Con el pedal a fondo los neumáticos trabajan al borde de su agarre: el coche se "
        "detiene en menos pista."
    ),
    (
        "The rear tyres stop reaching their limit before the front ones: the car stays "
        "straight under braking."
    ): (
        "Los neumáticos traseros dejan de llegar a su límite antes que los delanteros: el "
        "coche se mantiene recto al frenar."
    ),
    ("A pedal pressed to its end can now lock a wheel where the road grips less: ease it there."): (
        "Un pedal a fondo ya puede bloquear una rueda donde la pista agarra menos: levanta ahí "
        "un poco."
    ),
    "Too far forward and the front locks early: longer stops.": (
        "Demasiado hacia delante y las delanteras bloquean pronto: frenadas más largas."
    ),
    "More understeer on the power: the front pulls straight on.": (
        "Más subviraje al acelerar: el tren delantero tira recto."
    ),
    "A sharper slide when the rear lets go on the power.": (
        "Un derrape más brusco cuando la trasera se va al acelerar."
    ),
    "In the pedal, not in the set-up": "Está en el pedal, no en los reglajes",
    "What should I change in the set-up?": "¿Qué cambio en los reglajes?",
    "Choose the set-up file…": "Elegir el archivo de reglajes…",
    (
        "LFS does not say which set-up a lap was driven with: give its file (you can also drop "
        "it on this page). LFS keeps them in data\\setups of its folder, as CAR_name.set; the "
        "set-ups that come with LFS have no file until you save them under a name in the "
        "garage. The application only reads the file you give it."
    ): (
        "LFS no dice con qué reglajes se dio una vuelta: da su archivo (también puedes "
        "soltarlo sobre esta página). LFS los guarda en data\\setups de su carpeta, como "
        "COCHE_nombre.set; los reglajes que trae LFS no tienen archivo hasta que los guardas "
        "con un nombre en el garaje. La aplicación solo lee el archivo que le das."
    ),
    "Remove": "Quitar",
    "Save the proposed set-up…": "Guardar los reglajes propuestos…",
    "Set-up file of these laps": "Archivo de reglajes de estas vueltas",
    "LFS set-ups (*.set)": "Reglajes de LFS (*.set)",
    "WHAT THE LAPS SHOW, WHAT UNSETTLES THE CAR MOST FIRST": (
        "LO QUE MUESTRAN LAS VUELTAS, PRIMERO LO QUE MÁS DESCOLOCA AL COCHE"
    ),
    ("Give the set-up file of these laps and you get back a file with the set-up proposed."): (
        "Da el archivo de reglajes de estas vueltas y recibirás un archivo con los reglajes "
        "propuestos."
    ),
    "Save the proposed set-up": "Guardar los reglajes propuestos",
    (
        "These laps average {now}; the stint this set-up was read from, {before}: the same, to "
        "within what laps vary."
    ): (
        "Estas vueltas dan de media {now}; el stint del que se leyeron estos reglajes, "
        "{before}: lo mismo, dentro de lo que varían las vueltas."
    ),
    (
        "These laps average {now}; the stint this set-up was read from, {before}: {gap} s a "
        "lap faster."
    ): (
        "Estas vueltas dan de media {now}; el stint del que se leyeron estos reglajes, "
        "{before}: {gap} s por vuelta más rápido."
    ),
    "{gear} {now} → {then}": "{gear} {now} → {then}",
    "{gear} {pct} % shorter": "{gear} un {pct} % más corta",
    "{now} → {then}": "{now} → {then}",
    "{degrees}° more negative": "{degrees}° más negativa",
    "{points} points towards the rear": "{points} puntos hacia atrás",
    "{points} points less": "{points} puntos menos",
    "about {pct} % more": "un {pct} % más",
    (
        "As they are, the rear tyres reach their limit first: a car whose rear wheels lock "
        "first turns round."
    ): (
        "Tal como están, los neumáticos traseros llegan antes a su límite: un coche al que se "
        "le bloquean antes las ruedas traseras se cruza."
    ),
    (
        "As they are, the front tyres reach their limit first and the rear ones are left with "
        "grip to spare."
    ): (
        "Tal como están, los neumáticos delanteros llegan antes a su límite y a los traseros "
        "les sobra agarre."
    ),
    "in the only lap": "en la única vuelta",
    "What the laps show": "Lo que muestran las vueltas",
    "Put this change in the proposed set-up": "Incluir este cambio en los reglajes propuestos",
    "Set-up of these laps:": "Reglajes de estas vueltas:",
    "none given": "sin indicar",
    (
        "Drive {laps} flying laps with your set-up, select them in the Captures panel and give "
        "its file."
    ): (
        "Da {laps} vueltas lanzadas con tus reglajes, selecciónalas en el panel Capturas y da "
        "su archivo."
    ),
    (
        "Drive {laps} flying laps with {name} and select them in the Captures panel."
    ): "Da {laps} vueltas lanzadas con {name} y selecciónalas en el panel Capturas.",
    (
        "Select the laps of a stint in the Captures panel: three or more of the same car and track."
    ): (
        "Selecciona las vueltas de un stint en el panel Capturas: tres o más del mismo coche y "
        "circuito."
    ),
    (
        "These laps say nothing of the tyres (they were recorded without the wheel data of "
        "OutSim): only the gearing can be read from them."
    ): (
        "Estas vueltas no dicen nada de los neumáticos (se grabaron sin los datos de ruedas de "
        "OutSim): de ellas solo se puede leer el desarrollo."
    ),
    (
        "The gears of these laps are not spaced like the ones in this file: they look driven "
        "with another set-up. Give the file they were driven with."
    ): (
        "Las marchas de estas vueltas no están escalonadas como las de este archivo: parecen "
        "dadas con otros reglajes. Da el archivo con el que se dieron."
    ),
    (
        "The three calibrations ask for nothing more on these laps: this set-up is your base. "
        "From here it is taken further to your own driving."
    ): (
        "Las tres calibraciones no piden nada más con estas vueltas: estos reglajes son tu "
        "base. A partir de aquí se llevan más allá según tu pilotaje."
    ),
    (
        "The laps show nothing to put right: as far as these rules can read, the set-up is a "
        "sound base for the way these laps were driven."
    ): (
        "Las vueltas no muestran nada que corregir: hasta donde leen estas reglas, los "
        "reglajes son una buena base para como se dieron estas vueltas."
    ),
    "ALSO IN THESE LAPS, LEFT FOR A LATER CALIBRATION": (
        "TAMBIÉN EN ESTAS VUELTAS, PARA UNA CALIBRACIÓN POSTERIOR"
    ),
    (
        "Nothing is proposed until the stint driven with this set-up is here."
    ): "No se propone nada hasta que esté aquí el stint dado con estos reglajes.",
    "{points} points towards the front": "{points} puntos hacia delante",
    "{points} points more": "{points} puntos más",
    (
        "In the hard braking in a straight line both axles would be as near their limit with "
        "the front one making {even_front_pct:.0f} % of the braking force; the brakes give it "
        "{front_now_pct:.0f} %."
    ): (
        "En la frenada fuerte en recta los dos ejes quedarían igual de cerca de su límite con "
        "el delantero haciendo el {even_front_pct:.0f} % de la fuerza de frenado; los frenos "
        "le dan el {front_now_pct:.0f} %."
    ),
    (
        "You hold the pedal at its end, so the brakes are sized for what the tyres still give "
        "once past their peak ({front_aim:.2f} in front, {rear_aim:.2f} behind): a wheel that "
        "slips then comes back instead of locking."
    ): (
        "Mantienes el pedal a fondo, así que los frenos se dimensionan para lo que los "
        "neumáticos siguen dando una vez pasado su máximo ({front_aim:.2f} delante, "
        "{rear_aim:.2f} detrás): una rueda que desliza vuelve sola en lugar de bloquear."
    ),
    "DRIVING": "PILOTAJE",
    "What it should give": "Lo que debería dar",
    "What it costs": "Lo que cuesta",
    "In the garage of LFS": "En el garaje de LFS",
    (
        "The set-up is worked out in three calibrations, each read from a stint of {laps} "
        "flying laps driven with the set-up of the one before. At each one, give the set-up "
        "file of the selected laps: it tells what most of them show, over the whole lap, and "
        "gives you back the set-up for the next stint. What comes out is meant as a stable "
        "base, to take further from there to your own driving. It reads nothing from the game "
        "and writes nothing to it."
    ): (
        "Los reglajes se trabajan en tres calibraciones, cada una leída de un stint de {laps} "
        "vueltas lanzadas dadas con los reglajes de la anterior. En cada una, da el archivo de "
        "reglajes de las vueltas seleccionadas: te dice lo que muestran la mayoría de ellas, "
        "en la vuelta entera, y te devuelve los reglajes para el stint siguiente. Lo que sale "
        "está pensado como una base estable, para ir más allá desde ahí según tu pilotaje. No "
        "lee nada del juego ni escribe nada en él."
    ),
    "1 lap · {car} at {track}": "1 vuelta · {car} en {track}",
    "{count} laps · {car} at {track}": "{count} vueltas · {car} en {track}",
    (
        "Gearbox: at full throttle the gears keep {pct:.1f} % of the engine's peak power on "
        "tap, and at the top speed of the lap ({kmh:.0f} km/h) the engine has {top:.0f} % of "
        "it in top gear."
    ): (
        "Caja de cambios: a fondo, las marchas dejan disponible el {pct:.1f} % de la potencia "
        "máxima del motor, y a la velocidad punta de la vuelta ({kmh:.0f} km/h) el motor tiene "
        "el {top:.0f} % de ella en la marcha más larga."
    ),
    (
        "Left for calibration {step} ({name}): it is read again from the laps driven with the "
        "set-up of this one, which may change it."
    ): (
        "Queda para la calibración {step} ({name}): se vuelve a leer en las vueltas dadas con "
        "los reglajes de esta, que pueden cambiarlo."
    ),
    (
        "Nothing to change: the set-up proposed is the one you gave."
    ): "Nada que cambiar: los reglajes propuestos son los que diste.",
    (
        "Saved: {path}. Copy it to data\\setups of your LFS folder, choose it in the garage "
        "and drive {laps} flying laps with it: they are read with this file, which is now the "
        "one given."
    ): (
        "Guardado: {path}. Cópialo a data\\setups de tu carpeta de LFS, elígelo en el garaje y "
        "da {laps} vueltas lanzadas con él: se leen con este archivo, que es ahora el que está "
        "dado."
    ),
    "in {laps} of {of} laps": "en {laps} de {of} vueltas",
    "That set-up file cannot be read: {error}": (
        "Ese archivo de reglajes no se puede leer: {error}"
    ),
    "({count} left out: not whole flying laps)": (
        "({count} sin contar: no son vueltas lanzadas completas)"
    ),
    ("With fewer than {count} laps one odd lap decides: take this as a first look."): (
        "Con menos de {count} vueltas decide una sola vuelta rara: tómalo como una primera "
        "impresión."
    ),
    (
        "That set-up file is named for the {other} and the laps are of the {car}: check that "
        "it is the right one."
    ): (
        "Ese archivo de reglajes lleva el nombre del {other} y las vueltas son del {car}: "
        "comprueba que es el correcto."
    ),
    (
        "{name} was saved after these laps were recorded: they were not driven with it. Put it "
        "in LFS (copy it to data\\setups of your LFS folder and choose it in the garage), "
        "drive {laps} flying laps with it and select them here."
    ): (
        "{name} se guardó después de grabarse estas vueltas: no se dieron con él. Ponlo en LFS "
        "(cópialo a data\\setups de tu carpeta de LFS y elígelo en el garaje), da {laps} "
        "vueltas lanzadas con él y selecciónalas aquí."
    ),
    "Nothing to change on these laps in: {names}.": (
        "Nada que cambiar con estas vueltas en: {names}."
    ),
    "Give the set-up file these laps were driven with.": (
        "Da el archivo de reglajes con el que se dieron estas vueltas."
    ),
    "Nothing is ticked to go into the proposed set-up.": (
        "No hay nada marcado para entrar en los reglajes propuestos."
    ),
    ("The most other gears would keep is {best:.1f} %: too little to show in the lap time."): (
        "Lo más que dejarían otras marchas es el {best:.1f} %: demasiado poco para notarse en "
        "el tiempo por vuelta."
    ),
    (
        "It is waiting for its stint: {laps} flying laps driven with {name}."
    ): "Espera su stint: {laps} vueltas lanzadas dadas con {name}.",
    (
        "Save the proposed set-up and drive it: bring another stint whenever you want it read "
        "again."
    ): (
        "Guarda los reglajes propuestos y rueda con ellos: trae otro stint cuando quieras que "
        "se vuelvan a leer."
    ),
    (
        "There is a file called {name} there already: give this one another name."
    ): "Ya hay ahí un archivo llamado {name}: ponle otro nombre a este.",
    "It could not be saved: {error}": "No se pudo guardar: {error}",
    "The proposed set-up: yours with {changes}.": (
        "Los reglajes propuestos: los tuyos con {changes}."
    ),
    (
        "Save the proposed set-up, drive {laps} flying laps with it and select them here: the "
        "next calibration is read from them."
    ): (
        "Guarda los reglajes propuestos, da {laps} vueltas lanzadas con ellos y selecciónalas "
        "aquí: la calibración siguiente se lee de ellas."
    ),
    "Peak {grip:.2f} at {pct:.1f} % of slip.": (
        "Máximo de {grip:.2f} con un {pct:.1f} % de deslizamiento."
    ),
    ("Not taken to its peak: the most it showed is {grip:.2f} at {pct:.1f} % of slip."): (
        "No llegó a su máximo: lo más que mostró es {grip:.2f} con un {pct:.1f} % de deslizamiento."
    ),
    (
        "A rear tyre that is braking gives {braked:.2f} of its load sideways, against "
        "{free:.2f} when it is not."
    ): (
        "Un neumático trasero que frena da {braked:.2f} de su carga de lado, frente a "
        "{free:.2f} cuando no frena."
    ),
    (
        "A front tyre that is braking gives {braked:.2f} of its load sideways, against "
        "{free:.2f} when it is not."
    ): (
        "Un neumático delantero que frena da {braked:.2f} de su carga de lado, frente a "
        "{free:.2f} cuando no frena."
    ),
    (
        "You hold the pedal at its end: the brakes are sized for what the tyres give past "
        "their peak, so that a wheel that slips comes back instead of locking."
    ): (
        "Mantienes el pedal a fondo: los frenos se dimensionan para lo que los neumáticos dan "
        "pasado su máximo, para que una rueda que desliza vuelva en lugar de bloquear."
    ),
    "How the car brakes on the tyres of LFS": "Cómo frena el coche sobre los neumáticos de LFS",
    "Front tyres: grip by slip": "Neumáticos delanteros: agarre según deslizamiento",
    "Rear tyres: grip by slip": "Neumáticos traseros: agarre según deslizamiento",
    (
        "Pedal at its end: {now:.2f} g. With the brakes sized for these tyres: {best:.2f} g "
        "({gain:+.0f} %)."
    ): (
        "Pedal a fondo: {now:.2f} g. Con los frenos dimensionados para estos neumáticos: "
        "{best:.2f} g ({gain:+.0f} %)."
    ),
    (
        "Brake balance: in the hard braking in a straight line the front tyres make {now:.0f} "
        "% of the force. With the load each wheel carries there, both axles are as near their "
        "limit with {even:.0f} %."
    ): (
        "Reparto de frenada: en la frenada fuerte en recta los neumáticos delanteros hacen el "
        "{now:.0f} % de la fuerza. Con la carga que lleva ahí cada rueda, los dos ejes quedan "
        "igual de cerca de su límite con el {even:.0f} %."
    ),
    (
        "That even balance is the one for a race and for a base: neither axle gives up first. "
        "For one qualifying lap it can go a few points further to the rear. Measured with the "
        "LFS AI in three cars: 3 to 4 points further back gained it up to a tenth of a second "
        "a lap, with its rear tyres past their grip for half of the hard braking. In these "
        "laps the rear tyres are past it {rear:.0f} % of that braking and the front ones "
        "{front:.0f} %."
    ): (
        "Ese reparto equilibrado es el de carrera y el de una base: ningún eje cede antes. "
        "Para una vuelta de clasificación puede ir unos puntos más hacia atrás. Medido con la "
        "IA de LFS en tres coches: de 3 a 4 puntos más atrás le dieron hasta una décima de "
        "segundo por vuelta, con los neumáticos traseros pasados de su agarre la mitad de la "
        "frenada fuerte. En estas vueltas los traseros van pasados de él el {rear:.0f} % de "
        "esa frenada y los delanteros el {front:.0f} %."
    ),
    (
        "Weight on the front axle: {static:.0f} % at rest, {transfer:.0f} points more for each "
        "g. The air and the slope add {other:.2f} g."
    ): (
        "Peso sobre el eje delantero: {static:.0f} % en parado, {transfer:.0f} puntos más por "
        "cada g. El aire y la pendiente añaden {other:.2f} g."
    ),
    (
        "Hard braking in a straight line: {seconds:.1f} s a lap at {decel:.2f} g (the hardest, "
        "{peak:.2f} g). The front axle carries {load:.0f} % of the weight there and makes "
        "{force:.0f} % of the force."
    ): (
        "Frenada fuerte en recta: {seconds:.1f} s por vuelta a {decel:.2f} g (la más fuerte, "
        "{peak:.2f} g). El eje delantero lleva ahí el {load:.0f} % del peso y hace el "
        "{force:.0f} % de la fuerza."
    ),
    (
        "Into the corners: {seconds:.1f} s a lap braking and turning, the rear axle locked "
        "{locked:.1f} s of them."
    ): (
        "Entrando en las curvas: {seconds:.1f} s por vuelta frenando y girando, el eje trasero "
        "bloqueado {locked:.1f} s de ellos."
    ),
    (
        "Dashed: where the tyre peaks. <span style='color:{now}'>Red</span>: what the pedal at "
        "its end asks of it now. <span style='color:{sized}'>Green</span>: what it would ask "
        "with the brakes sized. Bar: <span style='color:{under}'>under the peak</span>, <span "
        "style='color:{at}'>at it</span>, <span style='color:{past}'>past it</span>, <span "
        "style='color:{locked}'>locked</span>."
    ): (
        "Discontinua: dónde está el máximo del neumático. <span "
        "style='color:{now}'>Rojo</span>: lo que le pide ahora el pedal a fondo. <span "
        "style='color:{sized}'>Verde</span>: lo que le pediría con los frenos dimensionados. "
        "Barra: <span style='color:{under}'>por debajo del máximo</span>, <span "
        "style='color:{at}'>en él</span>, <span style='color:{past}'>pasado</span>, <span "
        "style='color:{locked}'>bloqueado</span>."
    ),
    "Locked: {grip:.2f}.": "Bloqueada: {grip:.2f}.",
    (
        "Braking hard: {under:.0f} % under the peak, {at:.0f} % at it, {past:.0f} % past it, "
        "{locked:.0f} % locked; {used:.2f} of the load in use."
    ): (
        "Frenando fuerte: {under:.0f} % por debajo del máximo, {at:.0f} % en él, {past:.0f} % "
        "pasado, {locked:.0f} % bloqueado; usa {used:.2f} de la carga."
    ),
    # --- the Observer tab and the page it serves (widgets/observer_tab.py) ---
    "Observer": "Observador",
    (
        "A page for somebody who follows the session beside you: the classification, the "
        "cars on the track, the flags, the fastest lap and how you are doing. It opens in "
        "the browser of a phone, a tablet or another computer, and only shows: it sends "
        "nothing to LFS."
    ): (
        "Una página para quien sigue la sesión a tu lado: las posiciones, los coches en la "
        "pista, las banderas, la vuelta rápida y cómo vas tú. Se abre en el navegador de un "
        "móvil, una tableta u otro ordenador, y solo muestra: no envía nada a LFS."
    ),
    "Serve the observer page": "Servir la página del observador",
    "Let other devices on my network open it": "Permitir que la abran otros dispositivos de mi red",
    (
        "Without this the page opens on this computer only. With it, any device connected "
        "to the same network can open it; Windows may ask once for permission."
    ): (
        "Sin esto la página solo se abre en este ordenador. Con ello puede abrirla cualquier "
        "dispositivo conectado a la misma red; Windows puede pedir permiso una vez."
    ),
    "Open it in the browser": "Abrirla en el navegador",
    "Available": "Disponible",
    "Not served": "Sin servir",
    "Not available: {error}": "No disponible: {error}",
    "It opens on this computer only.": "Solo se abre en este ordenador.",
    (
        "Open that address on a device connected to the same network. On this computer, "
        "{local} works too."
    ): (
        "Abre esa dirección en un dispositivo conectado a la misma red. En este ordenador "
        "también vale {local}."
    ),
    "Live timing · LFS Race Engineer": "Tiempos en directo · LFS Race Engineer",
    "Classification": "Posiciones",
    "Observed driver": "Piloto observado",
    "Gap": "Dif.",
    "Interval": "Intervalo",
    "Diff.": "Dif.",
    "Pits": "Boxes",
    "in the pits": "en boxes",
    "laps": "vueltas",
    "Qualifying": "Clasificación",
    "Practice": "Práctica",
    "Lap {lap} of {total}": "Vuelta {lap} de {total}",
    "Fastest lap {time} · {who}": "Vuelta rápida {time} · {who}",
    "live": "en directo",
    "Waiting for the session…": "Esperando a la sesión…",
    "No signal from the application": "Sin señal de la aplicación",
    "TRACK CLEAR": "PISTA LIBRE",
    "YELLOW FLAG": "BANDERA AMARILLA",
    "CHEQUERED FLAG": "BANDERA A CUADROS",
    "Ahead": "Delante",
    "Behind": "Detrás",
    "{change} s a lap": "{change} s por vuelta",
    "Brake": "Freno",
    "S{n}": "S{n}",
    "Sectors of the last lap": "Sectores de la última vuelta",
    "This lap": "Esta vuelta",
    "against the best": "frente a la mejor",
    "IN THE PITS": "EN BOXES",
    "BLUE FLAG": "BANDERA AZUL",
    "STOPPED OR SLOW": "PARADO O LENTO",
    "FINISHED": "HA TERMINADO",
    "observed driver": "piloto observado",
    "blue flag: a car that laps it is behind": "bandera azul: lo va a doblar otro coche",
    "yellow flag: slow or stopped car": "bandera amarilla: coche lento o parado",
    "fastest lap": "vuelta rápida",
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
    "Are the tyres working inside their grip?": "¿Trabajan los neumáticos dentro de su agarre?",
    "Does the car understeer or oversteer, and where?": "¿El coche subvira o sobrevira, y dónde?",
    "Do I brake late, hard and without locking?": "¿Freno tarde, fuerte y sin bloquear?",
    "Does the suspension work inside its travel?": (
        "¿Trabaja la suspensión dentro de su recorrido?"
    ),
    "Do I use the engine and the gearbox well?": "¿Aprovecho bien el motor y el cambio?",
    "At the limit": "En el límite",
    "Locked": "Bloqueo",
    "Wheelspin": "Patinaje",
    "Sliding": "Deslizamiento",
    "Hottest tyre": "Neumático más caliente",
    "Grip used by each tyre": "Agarre que usa cada neumático",
    "100 % is all the tyre has. Flat at 100 % it is past its limit: look below for how.": (
        "El 100 % es todo lo que da el neumático. Si se queda plano en el 100 %, ha pasado su "
        "límite: debajo se ve de qué manera."
    ),
    "Locked under braking": "Bloqueo en frenada",
    "Filled where the wheel turns slower than the road.": (
        "Relleno donde la rueda gira más despacio que el asfalto."
    ),
    "Filled where a driven wheel turns faster than the road.": (
        "Relleno donde una rueda motriz gira más deprisa que el asfalto."
    ),
    "Sliding sideways": "Deslizamiento lateral",
    "Filled where the tyre is past its limit in a corner.": (
        "Relleno donde el neumático ha pasado su límite en curva."
    ),
    "Tyre temperature": "Temperatura de los neumáticos",
    "The air inside each tyre: it follows the work the tyre does, slowly.": (
        "El aire del interior de cada neumático: sigue, con retraso, el trabajo que hace."
    ),
    "Load on each tyre": "Carga sobre cada neumático",
    "What presses each tyre on the road: more load, more grip, up to a point.": (
        "Lo que aprieta cada neumático contra el asfalto: a más carga, más agarre, hasta "
        "cierto punto."
    ),
    "Balance in corners": "Balance en curva",
    "Front sliding": "Desliza delante",
    "Rear sliding": "Desliza detrás",
    "Peak lateral": "Lateral máxima",
    "In corners": "En curva",
    "Front against rear slip": "Deslizamiento delantero frente al trasero",
    (
        "Above zero the front tyres slip more than the rear ones (understeer); below, the "
        "rear ones (oversteer)."
    ): (
        "Por encima de cero deslizan más los neumáticos delanteros que los traseros "
        "(subviraje); por debajo, los traseros (sobreviraje)."
    ),
    "Rotation: what the car does against what the steering asks": (
        "Giro: lo que hace el coche frente a lo que pide la dirección"
    ),
    (
        "Where the measured yaw rate falls short of the neutral one the car understeers; "
        "where it exceeds it, it oversteers."
    ): (
        "Donde la guiñada medida se queda por debajo de la neutra, el coche subvira; donde "
        "la supera, sobrevira."
    ),
    "The angle of the front wheels: more lock with no more rotation is understeer.": (
        "El ángulo de las ruedas delanteras: más volante sin más giro del coche es subviraje."
    ),
    "Sideslip of the car": "Deriva del coche",
    "The angle between where the car points and where it goes.": (
        "El ángulo entre hacia dónde apunta el coche y hacia dónde va."
    ),
    (
        "Each point is an instant: sideways, the cornering; up and down, traction and "
        "braking. The edge of the cloud is the grip that was used."
    ): (
        "Cada punto es un instante: hacia los lados, el paso por curva; hacia arriba y hacia "
        "abajo, la tracción y la frenada. El borde de la nube es el agarre que se ha usado."
    ),
    "Peak braking": "Frenada máxima",
    "On the brakes": "Frenando",
    "Brake applications": "Frenadas",
    "Front locked": "Bloqueo delante",
    "Rear locked": "Bloqueo detrás",
    "Front share of braking": "Frenada al tren delantero",
    "Where each lap starts to slow down, and how low it goes.": (
        "Dónde empieza a frenar cada vuelta y hasta qué velocidad baja."
    ),
    "A quick rise to the peak and a smooth release into the corner.": (
        "Una subida rápida hasta el máximo y una suelta progresiva al entrar en la curva."
    ),
    "Deceleration": "Deceleración",
    "Below zero the car brakes: how hard, in g.": (
        "Por debajo de cero el coche frena: con cuánta fuerza, en g."
    ),
    "Front share of the braking force": "Parte de la frenada que hace el tren delantero",
    "What the front axle does of the braking, while braking.": (
        "Lo que aporta el eje delantero a la frenada, mientras se frena."
    ),
    "Brake power": "Potencia de frenada",
    "The energy the brakes take out of the car each second.": (
        "La energía que los frenos le quitan al coche cada segundo."
    ),
    "Front travel used": "Recorrido usado delante",
    "Rear travel used": "Recorrido usado detrás",
    "Roll per g": "Balanceo por g",
    "Suspension travel": "Recorrido de la suspensión",
    "How far each spring is compressed. A flat top is the bump stop.": (
        "Cuánto se comprime cada muelle. Una cima plana es el tope."
    ),
    "Damper speed": "Velocidad del amortiguador",
    "Above zero the suspension compresses, below it extends.": (
        "Por encima de cero la suspensión se comprime; por debajo, se extiende."
    ),
    "Roll and pitch of the body": "Balanceo y cabeceo de la carrocería",
    "How much the body leans in the corners and dives under braking.": (
        "Cuánto se inclina la carrocería en las curvas y cuánto se hunde al frenar."
    ),
    "Camber to the road": "Caída respecto al asfalto",
    (
        "The lean of each wheel against the tarmac. Look at it in the corners: a loaded "
        "tyre works best nearly upright."
    ): (
        "La inclinación de cada rueda respecto al asfalto. Mírala en las curvas: un "
        "neumático cargado trabaja mejor casi vertical."
    ),
    "Highest revs": "Régimen máximo",
    "At full throttle": "A fondo",
    "On neither pedal": "Sin pisar ningún pedal",
    "Gear changes": "Cambios de marcha",
    "Fuel used": "Combustible gastado",
    "The result of everything below.": "El resultado de todo lo de abajo.",
    "Revs": "Régimen",
    "Where the engine is held, and how far it drops at each change.": (
        "En qué régimen se mantiene el motor y cuánto cae en cada cambio."
    ),
    "Which gear in each corner and on each straight.": "Qué marcha en cada curva y en cada recta.",
    "How early it opens out of the corner and how long it stays floored.": (
        "Con qué antelación se abre gas a la salida de la curva y cuánto tiempo se va a fondo."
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
    "Double-click a tab to rename the worksheet; drag it to reorder.": "Haz doble clic en una pestaña para renombrar la hoja; arrástrala para reordenarla.",
    (
        "The workbook ‘{file}’ could not be opened and was left untouched ({err}). The "
        "Default template is shown instead."
    ): (
        "No se pudo abrir el libro de trabajo ‘{file}’ y se ha dejado intacto ({err}). En "
        "su lugar se muestra la plantilla predeterminada."
    ),
    "Unsaved workbook": "Libro de trabajo sin guardar",
    "Workbook ‘{n}’ has unsaved changes. Save before switching?": (
        "El libro de trabajo ‘{n}’ tiene cambios sin guardar. ¿Guardarlos antes de cambiar "
        "de libro?"
    ),
    "{n} (copy)": "{n} (copia)",
    "Save workbook": "Guardar libro de trabajo",
    "Workbook name:": "Nombre del libro de trabajo:",
    "‘{n}’ is the name of a built-in template. Choose another name.": "‘{n}’ es el nombre de una plantilla integrada. Elige otro nombre.",
    "A workbook named ‘{n}’ already exists. Replace it?": "Ya existe un libro de trabajo llamado ‘{n}’. ¿Reemplazarlo?",
    "Failed to save: {err}": "No se pudo guardar: {err}",
    "Saved workbook ‘{n}’.": "Libro de trabajo ‘{n}’ guardado.",
    "Delete workbook": "Eliminar libro de trabajo",
    "Delete the saved workbook ‘{n}’? This cannot be undone.": "¿Eliminar el libro de trabajo guardado ‘{n}’? Esta acción no se puede deshacer.",
    "Could not delete the workbook: {err}": "No se pudo eliminar el libro de trabajo: {err}",
    "Deleted workbook ‘{n}’.": "Libro de trabajo ‘{n}’ eliminado.",
    "Workbook ‘{n}’ has unsaved changes. Save before exiting?": "El libro de trabajo ‘{n}’ tiene cambios sin guardar. ¿Guardarlos antes de salir?",
    "Sheet 1": "Hoja 1",
    "Component ‘{title}’ could not be updated: {error}": "No se pudo actualizar el componente ‘{title}’: {error}",
    "[Template] {n}": "[Plantilla] {n}",
    "Workbook": "Libro de trabajo",
    "Failed to load workbook: {err}": "No se pudo cargar el libro de trabajo: {err}",
    "Export": "Exportar",
    "Select a component to export first.": "Selecciona primero el componente que quieres exportar.",
    "Export component as PNG": "Exportar componente como PNG",
    "PNG image (*.png)": "Imagen PNG (*.png)",
    "Exported ‘{title}’ to {path}.": "‘{title}’ exportado a {path}.",
    "Could not write {path}.": "No se pudo escribir {path}.",
    "Nothing to export: load a lap and give the component channels first.": "Nada que exportar: carga antes una vuelta y asigna canales al componente.",
    "Export component data as CSV": "Exportar datos del componente como CSV",
    "CSV file (*.csv)": "Archivo CSV (*.csv)",
    "New worksheet": "Nueva hoja",
    "Worksheet name:": "Nombre de la hoja:",
    "Sheet {n}": "Hoja {n}",
    "Rename worksheet": "Renombrar hoja",
    "Rename worksheet…": "Renombrar hoja…",
    "Close worksheet": "Cerrar hoja",
    "Worksheet": "Hoja",
    "A workbook needs at least one worksheet.": "Un libro de trabajo necesita al menos una hoja.",
    "Remove worksheet ‘{n}’ from this workbook?": "¿Quitar la hoja ‘{n}’ de este libro de trabajo?",
    "New {k}": "Nuevo componente ({k})",
    "New graph": "Nueva gráfica",
    "New bars": "Nuevas barras",
    "Loading {n} of {total} lap(s)…": "Cargando {n} de {total} vuelta(s)…",
    "Failed to load {name}: {error}": "No se pudo cargar {name}: {error}",
    "{n} lap(s)": "{n} vuelta(s)",
    "{n} of {total} lap(s) loaded": "{n} de {total} vuelta(s) cargadas",
    "Driver Inputs": "Mandos del piloto",
    "Throttle + Brake": "Acelerador + freno",
    "Steering": "Dirección",
    "Speed": "Velocidad",
    "Clutch": "Embrague",
    "Tyres": "Neumáticos",
    "Slip ratio (4 wheels)": "Deslizamiento longitudinal (4 ruedas)",
    "Vertical load (4 wheels)": "Carga vertical (4 ruedas)",
    "Tyre temperature (4 wheels)": "Temperatura de neumáticos (4 ruedas)",
    "Tyre temp snapshot": "Temperatura de neumáticos (instantánea)",
    "Suspension": "Suspensión",
    "Suspension travel (4 wheels)": "Recorrido de suspensión (4 ruedas)",
    "Damper velocity (4 wheels)": "Velocidad de amortiguador (4 ruedas)",
    "Camber to the road (4 wheels)": "Caída respecto al asfalto (4 ruedas)",
    "Brakes": "Frenos",
    "Brake pedal": "Pedal de freno",
    "Brake bias (real) + Pedal": "Reparto de frenada (real) + pedal",
    "Wheel lock indicator (4 wheels)": "Indicador de bloqueo (4 ruedas)",
    "Chassis / Aero": "Chasis / Aero",
    "Long. + Lat. acceleration": "Aceleración long. + lat.",
    "Yaw rate vs Steer": "Velocidad de guiñada frente a dirección",
    "G-G diagram": "Diagrama g-g",
    "Engine": "Motor",
    "RPM": "RPM",
    "Gear": "Marcha",
    "Throttle": "Acelerador",
    "Default": "Predeterminada",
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
    "Low speed (%)": "Baja vel. (%)",
    "High speed (%)": "Alta vel. (%)",
    "Standing still: {pct:.1f} % of the samples (not in the histogram)": "Parado: {pct:.1f} % de las muestras (fuera del histograma)",
    "Damper velocity {corner}": "Velocidad del amortiguador {corner}",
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
    "uniform ×{n}": "uniforme ×{n}",
    "{secs} sectors ({src})": "{secs} sectores ({src})",
    "Not counted for the best sectors (not flying laps): {laps}": "No cuentan para los mejores sectores (no son vueltas lanzadas): {laps}",
    "Not shown (no complete set of sector times): {laps}": "No se muestran (sin todos los tiempos de sector): {laps}",
    "Select two or more laps to see where each one loses time.": "Selecciona dos o más vueltas para ver dónde pierde tiempo cada una.",
    "No laps selected.": "Ninguna vuelta seleccionada.",
    "Sectors unavailable (no usable distance/time data).": "Sectores no disponibles (sin datos utilizables de distancia/tiempo).",
    "sum of the best sectors": "suma de mejores sectores",
    "Time to find": "Tiempo por ganar",
    "best lap − theoretical": "mejor vuelta − teórica",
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
    "Consistency": "Regularidad",
    "standard deviation": "desviación típica",
    "gap {gap}": "diferencia {gap}",
    "Pace trend": "Tendencia de ritmo",
    "{slope} s/lap": "{slope} s/vuelta",
    "slower each lap": "más lento cada vuelta",
    "quicker each lap": "más rápido cada vuelta",
    "steady pace": "ritmo estable",
    "Fuel per lap": "Combustible por vuelta",
    "{total:.2f} % used in all": "{total:.2f} % gastado en total",
    "Fuel left": "Combustible restante",
    "{laps:.1f} laps": "{laps:.1f} vueltas",
    "{pct:.1f} % in the tank": "{pct:.1f} % en el depósito",
    "Top speed": "Velocidad punta",
    "Peak lateral g": "Pico de g lateral",
    "Peak longitudinal g": "Pico de g longitudinal",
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
    "Stint build failed: {error}": "No se pudo calcular el stint: {error}",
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
    "Send a copy of OutSim to port {port}, where Crew Chief listens.": (
        "Envía una copia de OutSim al puerto {port}, donde escucha Crew Chief."
    ),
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
        "The capture now listens on OutSim port {outsim} and OutGauge port {outgauge}. "
        "Close LFS and run Tools → Configure LFS… so that LFS sends to them."
    ): (
        "La captura escucha ahora en el puerto {outsim} de OutSim y en el {outgauge} de "
        "OutGauge. Cierra LFS y ejecuta Herramientas → Configurar LFS… para que LFS "
        "envíe a ellos."
    ),
    (
        '"{text}" is not an address: write a port (30000) or a host and a port '
        "(192.168.1.20:30000), separated by commas."
    ): (
        "«{text}» no es una dirección: escribe un puerto (30000) o un host y un puerto "
        "(192.168.1.20:30000), separados por comas."
    ),
    (
        "{target} is a port of this capture: another program cannot listen on it too. "
        "Give the capture another port."
    ): (
        "{target} es un puerto de esta captura: otro programa no puede escuchar también "
        "en él. Da otro puerto a la captura."
    ),
    "File name, InSim address and the OutSim and OutGauge ports of the capture.": "Nombre de archivo, dirección de InSim y puertos de OutSim y OutGauge de la captura.",
    "inside view": "vista interior",
    "outside view: LFS sends no telemetry from there (press V in LFS)": "vista exterior: LFS no envía telemetría desde ahí (pulsa V en LFS)",
    "LFS is not running": "LFS no está abierto",
    "LFS is running, but InSim is closed: type /insim {port} in LFS": "LFS está abierto, pero InSim está cerrado: escribe /insim {port} en LFS",
    "Cannot reach LFS InSim on {host}:{port}: type /insim {port} in LFS": "No se puede conectar con InSim de LFS en {host}:{port}: escribe /insim {port} en LFS",
    "{host}:{port} takes the connection but does not answer as LFS InSim": "{host}:{port} acepta la conexión, pero no responde como InSim de LFS",
    "LFS {version} speaks InSim {insim}; this program needs InSim {needed}": "LFS {version} habla InSim {insim}; este programa necesita InSim {needed}",
    "Looking for LFS…": "Buscando LFS…",
    "{n} samples": "{n} muestras",
    (
        "A capture records the telemetry LFS sends. You can press Capture at any time "
        "(menu, pre-race countdown, pit, or already on track): the capture waits for LFS "
        "InSim to come up and only begins recording when the car actually starts moving. "
        "Every lap is saved as soon as you complete it; the out-lap and the lap you stop "
        "in are saved too. What you change here is used by the next capture."
    ): (
        "Una captura graba la telemetría que envía LFS. Se puede pulsar Capturar en "
        "cualquier momento (menú, cuenta atrás de la carrera, boxes o ya en pista): la "
        "captura espera a que InSim esté disponible en LFS y solo empieza a grabar cuando "
        "el coche se mueve. Cada vuelta se guarda en cuanto la completas; también se "
        "guardan la vuelta de salida y la vuelta en la que detienes la captura. Lo que "
        "cambies aquí se usa en la siguiente captura."
    ),
    (
        "TCP port LFS uses for InSim. Enable it inside LFS at runtime with  /insim 29999  "
        "in the console (or launch LFS.exe with /insim=29999). InSim has no cfg.txt entry."
    ): (
        "Puerto TCP que LFS usa para InSim. Se activa dentro de LFS escribiendo  /insim "
        "29999  en el chat (o iniciando LFS.exe con /insim=29999). InSim no tiene entrada "
        "en cfg.txt."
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
    "✖ Capture failed (code={code}): {error}": "✖ La captura ha fallado (código={code}): {error}",
    "✖ Capture failed (code={code}). See View → Capture log.": "✖ La captura ha fallado (código={code}). Consulta Ver → Registro de captura.",
    "■ Overlay stopped.": "■ Overlay detenido.",
    "■ Finished (code={code}) → {file}": "■ Finalizado (código={code}) → {file}",
    "Dampers": "Amortiguadores",
    "Sectors": "Sectores",
    "Stint": "Stint",
    "Overlay": "Overlay",
    # --- Overlay tab -------------------------------------------------------
    (
        "Tick a module to show it over the game. Drag a module to move it and drag its "
        "bottom-right corner to resize it. What is ticked and each module's place, size "
        "and opacity are remembered."
    ): (
        "Marca un módulo para verlo sobre el juego. Arrastra un módulo para moverlo y su "
        "esquina inferior derecha para cambiar su tamaño. Se recuerda qué módulos están "
        "marcados y la posición, el tamaño y la opacidad de cada uno."
    ),
    # Headings of the list of modules, names of the modules and what each shows.
    "Race": "Carrera",
    "Radar": "Radar",
    "Speed delta": "Delta de velocidad",
    "RPM bar": "Barra de RPM",
    "Fuel %": "Combustible %",
    "Laps of fuel": "Vueltas de combustible",
    "Grip": "Agarre",
    "Flags": "Banderas",
    "Time gained or lost against your best lap, at this point of the track": "Tiempo ganado o perdido frente a tu mejor vuelta, en este punto del circuito",
    "Your speed now against your best lap at this point": "Tu velocidad ahora frente a la de tu mejor vuelta en este punto",
    "Position, lap, lap times, gaps and the standings": "Posición, vuelta, tiempos de vuelta, diferencias y la clasificación",
    "Seconds and metres to the car ahead of you in the standings": "Segundos y metros hasta el coche que va delante de ti en la clasificación",
    "Seconds and metres to the car behind you in the standings": "Segundos y metros hasta el coche que va detrás de ti en la clasificación",
    "The gear, as one big digit": "La marcha, en un dígito grande",
    "The revs, on a bar that ends at the red line set below": "Las revoluciones, en una barra que termina en la línea roja fijada abajo",
    "Speed in km/h": "Velocidad en km/h",
    "Fuel left in the tank": "Combustible que queda en el depósito",
    "Laps the fuel lasts and, in a race, the margin at the flag": "Vueltas para las que alcanza el combustible y, en carrera, el margen en meta",
    "Grip each tyre has in hand, and how it went past its limit": "Agarre que le queda a cada neumático, y cómo ha pasado su límite",
    "Braking, acceleration and cornering, as a dot on a dial": "Frenada, aceleración y paso por curva, como un punto en una esfera",
    "Blue flag and yellow flag": "Bandera azul y bandera amarilla",
    "Limiter on or off, and your speed against the pit lane limit": "Limitador encendido o apagado, y tu velocidad frente al límite de la calle de boxes",
    "The cars around yours seen from above, and a warning of a car alongside": "Los coches que rodean al tuyo vistos desde arriba, y un aviso si hay uno en paralelo",
    "Deselect all": "Desmarcar todos",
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
    "Delta bar": "Barra de delta",
    "Redline:": "Línea roja:",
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
    "Borderless / windowed-fullscreen compat": "Compatibilidad con ventana sin bordes o a pantalla completa",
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
    "Mirror overlays to VR (SteamVR / OpenVR)": "Duplicar el overlay en VR (SteamVR / OpenVR)",
    (
        "Show the same overlay modules inside your VR headset via SteamVR. Requires "
        "SteamVR running and the optional 'openvr' Python package. Each module shows the "
        "same content as on the desktop, at a fixed place in front of the seat: the "
        "position, size and opacity chosen on the desktop do not apply in VR."
    ): (
        "Muestra los mismos módulos del overlay dentro del visor de VR mediante SteamVR. "
        "Requiere SteamVR en marcha y el paquete opcional de Python 'openvr'. Cada módulo "
        "muestra el mismo contenido que en el escritorio, en un lugar fijo delante del "
        "asiento: la posición, el tamaño y la opacidad elegidos en el escritorio no se "
        "aplican en VR."
    ),
    "VR": "VR",
    "unavailable": "no disponible",
    "VR mirror unavailable: ": "Espejo de VR no disponible: ",
    ("SteamVR closed: the VR mirror was turned off. Tick the box again when SteamVR is running."): (
        "SteamVR se ha cerrado: el espejo de VR se ha desactivado. Vuelve a marcar la "
        "casilla cuando SteamVR esté en marcha."
    ),
    "VR mirror stopped, SteamVR keeps refusing the overlays: ": "Espejo de VR detenido, SteamVR sigue rechazando los overlays: ",
    "VR mirror: SteamVR is refusing the overlays, retrying: ": "Espejo de VR: SteamVR rechaza los overlays, reintentando: ",
    "VR mirror active (SteamVR overlay).": "Espejo de VR activo (overlay de SteamVR).",
    "HMD: ": "Visor: ",
    "HMD connected.": "Visor conectado.",
    "HMD not connected.": "Visor no conectado.",
    "LFS scene detected — overlays will composite over your VR view.": "Escena de LFS detectada — el overlay se compondrá sobre la vista de VR.",
    "Scene app: ": "Aplicación de la escena: ",
    "No VR scene focused — start LFS in VR mode to see overlays in your headset.": (
        "No hay ninguna escena de VR en primer plano — inicia LFS en modo VR para ver el "
        "overlay en el visor."
    ),
    "LFS display device: VR headset (": "Dispositivo de pantalla de LFS: visor de VR (",
    (
        "LFS is not set to a VR headset (Options → Display → 3D/VR). It renders to the "
        "flat monitor, so SteamVR shows the desktop, not your overlays."
    ): (
        "LFS no está configurado para un visor de VR (Options → Display → 3D/VR). Dibuja "
        "en el monitor, así que SteamVR muestra el escritorio y no el overlay."
    ),
    "Capture running. Reading: {path}": "Captura en marcha. Leyendo: {path}",
    "Capture stopped. Last file: {path}": "Captura detenida. Último archivo: {path}",
    "Press Capture in the bar above, then enable the modules you want.": "Pulsa Capturar en la barra de arriba y activa después los módulos que quieras.",
    # --- Overlay modules (short texts: they are drawn in small windows) ----
    "NO DATA": "SIN DATOS",
    "FUEL": "COMBUSTIBLE",
    "LAPS LEFT": "VUELTAS RESTANTES",
    "SPEED": "VELOCIDAD",
    "SPEED DELTA": "DELTA DE VELOCIDAD",
    "AHEAD": "DELANTE",
    "BEHIND": "DETRÁS",
    "BLUE": "AZUL",
    "YELLOW": "AMARILLA",
    "PIT LIMITER": "LIMITADOR DE BOXES",
    "PIT LIMITER OFF": "LIMITADOR APAGADO",
    "LIMIT {speed}": "LÍMITE {speed}",
    "RACE": "CARRERA",
    "QUALIFYING": "CLASIFICACIÓN",
    "PRACTICE": "PRÁCTICA",
    "PIT{n}": "BOX{n}",
    # Session window: captions of its values and headings of its columns.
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
    "LOCK": "BLOQUEA",
    "SPIN": "PATINA",
    "SLIDE": "DESLIZA",
    "no wheel telemetry": "sin telemetría de ruedas",
    "low: {corner}": "menor: {corner}",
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
    "What is drawn on the map besides the laps.": (
        "Lo que se dibuja en el mapa además de las vueltas."
    ),
    "Aerial picture": "Imagen aérea",
    "Track edges": "Bordes de la pista",
    "Corner numbers": "Números de las curvas",
    "Finish line and sectors": "Meta y sectores",
    "Reference line": "Línea de referencia",
    "AI line": "Línea de la IA",
    "Opacity of the aerial picture": "Opacidad de la imagen aérea",
    "Finish": "Meta",
    "The capture does not say which track it is.": "La captura no indica el circuito.",
    "Track edges not drawn: no LFS folder is set (Tools → Configure LFS…).": (
        "Bordes de la pista no dibujados: no hay carpeta de LFS configurada (Herramientas → "
        "Configurar LFS…)."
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
    "Reference line not drawn: the application has no table for {track}.": (
        "Línea de referencia no dibujada: la aplicación no tiene tabla del circuito {track}."
    ),
    "AI line not drawn: the capture does not say which car it is.": (
        "Línea de la IA no dibujada: la captura no indica el coche."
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
    "AI line not drawn: no LFS folder is set (Tools → Configure LFS…).": (
        "Línea de la IA no dibujada: no hay carpeta de LFS configurada (Herramientas → "
        "Configurar LFS…)."
    ),
    "AI line not drawn: there is no {file} in {folder}.": "Línea de la IA no dibujada: no existe {file} en {folder}.",
    "AI line not drawn: {error}": "Línea de la IA no dibujada: {error}",
    "the files hold no path": "los archivos no contienen ningún trazado",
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
        "Terrain off: no LFS folder is set (Tools → Configure LFS…), so the SMX mesh of "
        "{name} cannot be looked for."
    ): (
        "Terreno desactivado: no hay carpeta de LFS configurada (Herramientas → Configurar "
        "LFS…), así que no se puede buscar la malla SMX de {name}."
    ),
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
    "Avg (stint)": "Media (stint)",
    "stint": "stint",
    "clean": "limpia",
    "total": "total",
    "Gap ahead": "Diferencia delante",
    "Gap behind": "Diferencia detrás",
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
    "Patched {path}": "Se ha modificado {path}",
    "Backup: {path}": "Copia de seguridad: {path}",
    "updated": "actualizado",
    "added": "añadido",
    "already set": "ya estaba",
    "Configure LFS for telemetry": "Configurar LFS para telemetría",
    (
        "The capture needs a few <b>OutSim</b> and <b>OutGauge</b> entries in your LFS "
        "<code>cfg.txt</code>. Point the app at your LFS install folder and click <i>Patch "
        "cfg.txt automatically</i>, or copy the block below into the file by "
        "hand.<br><br><b>LFS must be closed</b> while the file is patched, otherwise it "
        "will overwrite your changes on exit.<br><br><b>InSim</b> has no entry in cfg.txt: "
        "switch it on inside LFS by typing <code>/insim {port}</code> each time you start "
        "it (or start LFS with <code>/insim={port}</code>)."
    ): (
        "La captura necesita unas pocas entradas de <b>OutSim</b> y <b>OutGauge</b> en el "
        "<code>cfg.txt</code> de LFS. Indica la carpeta de instalación de LFS y pulsa "
        "<i>Parchear cfg.txt automáticamente</i>, o copia a mano en el archivo el bloque "
        "de abajo.<br><br><b>LFS debe estar cerrado</b> mientras se modifica el archivo; "
        "si no, lo sobrescribirá al salir y se perderán los cambios.<br><br><b>InSim</b> "
        "no tiene entrada en cfg.txt: se activa dentro de LFS escribiendo <code>/insim "
        "{port}</code> cada vez que se inicia (o iniciando LFS con "
        "<code>/insim={port}</code>)."
    ),
    "LFS folder:": "Carpeta de LFS:",
    "e.g. C:\\LFS": "p. ej. C:\\LFS",
    "Browse…": "Examinar…",
    "Patch cfg.txt automatically": "Parchear cfg.txt automáticamente",
    "Copy snippet": "Copiar fragmento",
    "Manual snippet (paste at the end of cfg.txt):": "Fragmento manual (pégalo al final de cfg.txt):",
    "Select LFS install folder": "Seleccionar la carpeta de instalación de LFS",
    "Snippet copied to clipboard. Paste it at the end of cfg.txt.": "Fragmento copiado al portapapeles. Pégalo al final de cfg.txt.",
    "Configure LFS": "Configurar LFS",
    "Please choose your LFS install folder first.": "Selecciona primero la carpeta de instalación de LFS.",
    "{path}\n\nDoes not look like an LFS install folder (no LFS.exe or cfg.txt found).": (
        "{path}\n\nNo parece una carpeta de instalación de LFS (no se encontró LFS.exe ni cfg.txt)."
    ),
    (
        "LFS is running. It rewrites cfg.txt when it exits, which would undo the changes.\n"
        "\n"
        "Close LFS and press the button again."
    ): (
        "LFS está abierto. Al salir reescribe cfg.txt y desharía los cambios.\n"
        "\n"
        "Cierra LFS y vuelve a pulsar el botón."
    ),
    (
        "Could not write cfg.txt:\n"
        "\n"
        "{error}\n"
        "\n"
        "Make sure LFS is closed and that the file is not read-only."
    ): (
        "No se pudo escribir cfg.txt:\n"
        "\n"
        "{error}\n"
        "\n"
        "Comprueba que LFS está cerrado y que el archivo no es de solo lectura."
    ),
    (
        "\n"
        "\n"
        "Done. Launch LFS, type /insim {port} in the chat (or start LFS with "
        "/insim={port}) and enter a session."
    ): (
        "\n"
        "\n"
        "Hecho. Abre LFS, escribe /insim {port} en el chat (o inicia LFS con "
        "/insim={port}) y entra en una sesión."
    ),
    "<i>No folder selected.</i>": "<i>Sin carpeta seleccionada.</i>",
    "Folder does not look like an LFS install: {path}": "La carpeta no parece una instalación de LFS: {path}",
    ("{cfg} does not exist yet — launch LFS once to generate cfg.txt, then quit and try again."): (
        "{cfg} todavía no existe — inicia LFS una vez para generar cfg.txt, luego ciérralo "
        "y vuelve a intentarlo."
    ),
    "Ready: {cfg}": "Listo: {cfg}",
    "Open InSim every time LFS starts": "Abrir InSim cada vez que se inicie LFS",
    (
        "Adds the line /insim {port} to LFS's start-up script "
        "(data\\script\\autoexec.lfs), so that you do not have to type it in every session. "
        "The script is copied to autoexec.lfs.bak first. LFS can be open: it takes effect "
        "the next time it starts."
    ): (
        "Añade la línea /insim {port} al guion de arranque de LFS "
        "(data\\script\\autoexec.lfs), para no tener que escribirla en cada sesión. Antes "
        "se copia el guion a autoexec.lfs.bak. LFS puede estar abierto: surte efecto la "
        "próxima vez que se inicie."
    ),
    "Could not write LFS's start-up script:\n\n{error}": (
        "No se pudo escribir el guion de arranque de LFS:\n\n{error}"
    ),
    "LFS will open InSim on port {port} the next time it starts.": (
        "LFS abrirá InSim en el puerto {port} la próxima vez que se inicie."
    ),
    "LFS will no longer open InSim by itself.": "LFS ya no abrirá InSim por sí solo.",
    "\n\nDone. Launch LFS and enter a session: it opens InSim on port {port} by itself.": (
        "\n\nHecho. Abre LFS y entra en una sesión: abre InSim en el puerto {port} por sí solo."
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
    # --- Setup editor (lfs_telemetry.experimental, not shipped yet) --------
    (
        "<b>{key}</b> — loaded from <code>{key}_CAR_info.bin</code>. Edit any field and "
        "press <b>Apply overrides</b> to publish it as the active setup."
    ): (
        "<b>{key}</b> — cargado desde <code>{key}_CAR_info.bin</code>. Edita cualquier "
        "campo y pulsa <b>Aplicar cambios</b> para publicarlo como reglaje activo."
    ),
    "Anti-roll bar": "Barra estabilizadora",
    "Apply overrides": "Aplicar cambios",
    "Balance": "Reparto",
    "Brakes & steering": "Frenos y dirección",
    (
        "Broadcast the current values as the active setup override. Other tabs that "
        "consume CAR_info will see these numbers instead of the raw on-disk export."
    ): (
        "Publica los valores actuales como reglajes activos. Las demás pestañas que usan "
        "CAR_info verán estos números en lugar de los del archivo exportado."
    ),
    "Camber": "Caída",
    "Chassis & fuel": "Chasis y combustible",
    "Damper bump": "Amortiguador en compresión",
    "Damper rebound": "Amortiguador en extensión",
    "Drivetrain": "Transmisión",
    "Drivetrain efficiency": "Eficiencia de la transmisión",
    "Final drive": "Grupo final",
    "Front": "Delantero",
    "Fuel tank capacity": "Capacidad del depósito",
    "Gear ratios": "Relaciones de marchas",
    "Gear {n}": "Marcha {n}",
    "Invalid setup: {error}": "Reglajes no válidos: {error}",
    "Lap has no car id in its summary — cannot load garage.": "La vuelta no tiene id de coche en su resumen — no se puede cargar el garaje.",
    "Loading garage for {name}…": "Cargando garaje de {name}…",
    "Max force": "Fuerza máxima",
    (
        "No <code>{key}_CAR_info.bin</code> found on the search path. Use <b>Import from "
        "LFS folder…</b> on the Baseline tab first."
    ): (
        "No se encontró <code>{key}_CAR_info.bin</code> en la ruta de búsqueda. Usa "
        "primero <b>Importar desde carpeta de LFS…</b> en la pestaña Baseline."
    ),
    "Overrides applied — other tabs will use the new values.": "Cambios aplicados — las demás pestañas usarán los nuevos valores.",
    "Parallel steer": "Dirección paralela",
    "Passengers / ballast": "Pasajeros / lastre",
    "Pressure": "Presión",
    "Re-read the values from the on-disk CAR_info.bin export and discard local edits.": "Vuelve a leer los valores del archivo CAR_info.bin y descarta las ediciones locales.",
    "Rear": "Trasero",
    "Reset to imported": "Restablecer a lo importado",
    "Reset to imported CAR_info.bin values.": "Restablecido a los valores importados de CAR_info.bin.",
    "Select a lap on the left to load the car's garage.": "Selecciona una vuelta a la izquierda para cargar el garaje del coche.",
    "Spring rate": "Constante del muelle",
    "Suspension (per axle)": "Suspensión (por eje)",
    "Toe-in": "Convergencia",
    "Torque split (AWD)": "Reparto de par (AWD)",
    "Tyres (per axle)": "Neumáticos (por eje)",
    "Weight distribution": "Distribución de peso",
}


_DICTS: dict[str, dict[str, str]] = {LANG_SPANISH: _ES}


__all__ = [
    "AVAILABLE_LANGS",
    "LANG_ENGLISH",
    "LANG_SPANISH",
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
]
