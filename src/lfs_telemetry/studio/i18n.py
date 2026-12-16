"""Lightweight in-process i18n for the Studio.

Avoids the round-trip through ``pyside6-lupdate`` / ``.qm`` files by
installing a custom :class:`QTranslator` whose ``translate`` method
looks up source strings in a Python dictionary.

Usage from any widget::

    from .i18n import tr
    self._btn = QPushButton(tr("Save"))

Or, equivalent inside a ``QObject`` subclass::

    self._btn = QPushButton(self.tr("Save"))

Both routes go through :class:`DictTranslator.translate` and therefore
return the localised string when the active language is Spanish, and
the original English string otherwise.
"""

from __future__ import annotations

from typing import Final

from PySide6.QtCore import (
    QCoreApplication,
    QLocale,
    QTranslator,
)

from ..lfs_paths import settings as app_settings

# ---------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------

_SETTINGS_KEY: Final[str] = "ui/language"
LANG_ENGLISH: Final[str] = "en"
LANG_SPANISH: Final[str] = "es"
AVAILABLE_LANGS: Final[tuple[str, ...]] = (LANG_ENGLISH, LANG_SPANISH)

# Module-level translator kept alive by reference so Qt doesn't drop
# it. Installed by :func:`install_translator`.
_translator: DictTranslator | None = None


def tr(text: str, *, context: str = "app") -> str:
    """Translate ``text`` via the global translator.

    Safe to call before a :class:`QCoreApplication` exists: it then
    returns ``text`` unchanged.
    """
    app = QCoreApplication.instance()
    if app is None:
        return text
    return QCoreApplication.translate(context, text)


def current_language() -> str:
    s = app_settings()
    raw = s.value(_SETTINGS_KEY, "")
    lang = str(raw or "").lower()
    if lang in AVAILABLE_LANGS:
        return lang
    # Auto-detect from system locale.
    sys_lang = QLocale.system().name().split("_")[0].lower()
    return LANG_SPANISH if sys_lang == "es" else LANG_ENGLISH


def set_language(lang: str) -> None:
    """Persist the user's language choice. Takes effect on restart."""
    if lang not in AVAILABLE_LANGS:
        lang = LANG_ENGLISH
    app_settings().setValue(_SETTINGS_KEY, lang)


def install_translator(app: QCoreApplication) -> None:
    """Install the dict-backed translator on ``app``.

    Idempotent: removes the previously installed instance first.
    """
    global _translator
    if _translator is not None:
        app.removeTranslator(_translator)
        _translator = None
    lang = current_language()
    if lang == LANG_ENGLISH:
        # No translator needed; fall through to the source strings.
        return
    _translator = DictTranslator(_DICTS.get(lang, {}))
    app.installTranslator(_translator)


# ---------------------------------------------------------------------
# QTranslator backed by a Python dict
# ---------------------------------------------------------------------


class DictTranslator(QTranslator):
    """Trivial translator that returns ``mapping[source]`` if present."""

    def __init__(self, mapping: dict[str, str]) -> None:
        super().__init__()
        self._map = mapping

    def translate(  # type: ignore[override]
        self,
        context: bytes | str,
        sourceText: bytes | str,
        disambiguation: bytes | str | None = None,
        n: int = -1,
    ) -> str:
        key = sourceText.decode("utf-8", "replace") if isinstance(sourceText, bytes) else sourceText
        # If a key is missing, keep the source text visible.
        return self._map.get(key, key)


# ---------------------------------------------------------------------
# Spanish dictionary
# ---------------------------------------------------------------------
#
# Keep entries alphabetised within each block to make merge conflicts
# obvious. Every key is the *exact* English source string as it appears
# in the code (case + punctuation matter).

_ES: dict[str, str] = {
    # --- Window / app -------------------------------------------------
    "About": "Acerca de",
    "Quit": "Salir",
    "&File": "&Archivo",
    "&View": "&Ver",
    "&Tools": "&Herramientas",
    "&Help": "Ay&uda",
    "&Quit": "&Salir",
    "&Language": "&Idioma",
    "English": "English",
    "Spanish": "Castellano",
    "Restart required": "Reinicio necesario",
    "Language will change the next time you start "
    "the application.": "El idioma cambiar\u00e1 la pr\u00f3xima vez que inicies la "
    "aplicaci\u00f3n.",
    # --- File menu ----------------------------------------------------
    "Open Workspace\u2026": "Abrir espacio de trabajo\u2026",
    "Refresh Captures": "Refrescar capturas",
    "Clear Lap Cache": "Vaciar cach\u00e9 de vueltas",
    "Choose workspace folder": "Elige la carpeta del espacio de trabajo",
    "Lap cache cleared: {n} files, {mb:.0f} MB freed.": "Cach\u00e9 de vueltas borrada: {n} archivos, {mb:.0f} MB liberados.",
    # --- View menu ----------------------------------------------------
    "Reset Layout": "Restablecer disposici\u00f3n",
    # --- Tools menu ---------------------------------------------------
    "Configure LFS\u2026": "Configurar LFS\u2026",
    "Write the OutSim and OutGauge settings the capture needs "
    "into LFS cfg.txt. InSim is switched on inside LFS with /insim.": "Escribe en cfg.txt de LFS "
    "los ajustes de OutSim y OutGauge que necesita la captura. InSim se activa dentro de LFS "
    "con /insim.",
    # --- Help menu ----------------------------------------------------
    "User manual\u2026": "Manual de usuario\u2026",
    "Open the LFS Race Engineer user manual: how to "
    "configure LFS and use each tab.": "Abre el manual de usuario de LFS Race Engineer: c\u00f3mo "
    "configurar LFS y usar cada pesta\u00f1a.",
    "User manual": "Manual de usuario",
    "Could not open user manual: {err}": "No se pudo abrir el manual de usuario: {err}",
    "User manual file not found. It should be at "
    "'docs/MANUAL.en.md' or 'docs/MANUAL.es.md' next "
    "to the application.": "No se encontr\u00f3 el archivo del manual. Deber\u00eda estar en "
    "'docs/MANUAL.en.md' o 'docs/MANUAL.es.md' junto a la "
    "aplicaci\u00f3n.",
    "Channel guide\u2026": "Gu\u00eda de canales\u2026",
    "Open the telemetry guide: what each channel measures "
    "and how to read it, in plain language.": "Abre la gu\u00eda de telemetr\u00eda: qu\u00e9 mide cada canal "
    "y c\u00f3mo interpretarlo, en lenguaje claro.",
    # --- Dock titles --------------------------------------------------
    "Captures": "Capturas",
    "Channels": "Canales",
    "Telemetry": "Telemetr\u00eda",
    "Track map": "Mapa del circuito",
    "Elevation": "Altimetr\u00eda",
    "Race dashboard": "Panel de carrera",
    # --- Center tabs --------------------------------------------------
    "Dampers": "Amortiguadores",
    "Sectors": "Sectores",
    "Stint": "Stint",
    "Capture": "Captura",
    "Overlay": "Overlay",
    # --- Configure LFS dialog ----------------------------------------
    "Configure LFS for telemetry": "Configurar LFS para telemetr\u00eda",
    "Configure LFS": "Configurar LFS",
    "The capture needs a few <b>OutSim</b> and <b>OutGauge</b> "
    "entries in your LFS <code>cfg.txt</code>. Point the app at "
    "your LFS install folder and click "
    "<i>Patch cfg.txt automatically</i>, or copy the block below "
    "into the file by hand.<br><br>"
    "<b>LFS must be closed</b> while the file is patched, "
    "otherwise it will overwrite your changes on exit.<br><br>"
    "<b>InSim</b> has no entry in cfg.txt: switch it on inside "
    "LFS by typing <code>/insim {port}</code> each time you start "
    "it (or start LFS with <code>/insim={port}</code>).": "La captura necesita unas pocas "
    "entradas de <b>OutSim</b> y <b>OutGauge</b> en tu <code>cfg.txt</code> de LFS. Indica la "
    "carpeta de instalaci\u00f3n de LFS y pulsa <i>Parchear cfg.txt autom\u00e1ticamente</i>, "
    "o copia el bloque inferior dentro del archivo a mano.<br><br>"
    "<b>LFS debe estar cerrado</b> durante el parcheo, de lo contrario sobrescribir\u00e1 tus "
    "cambios al salir.<br><br>"
    "<b>InSim</b> no tiene entrada en cfg.txt: act\u00edvalo dentro de LFS escribiendo "
    "<code>/insim {port}</code> cada vez que lo inicies (o inicia LFS con "
    "<code>/insim={port}</code>).",
    "LFS folder:": "Carpeta de LFS:",
    "Browse\u2026": "Examinar\u2026",
    "Patch cfg.txt automatically": "Parchear cfg.txt autom\u00e1ticamente",
    "Copy snippet": "Copiar fragmento",
    "Manual snippet (paste at the end of cfg.txt):": "Fragmento manual (p\u00e9galo al final de cfg.txt):",
    "Select LFS install folder": "Selecciona la carpeta de instalaci\u00f3n de LFS",
    "Snippet copied to clipboard. Paste it at the end of cfg.txt.": "Fragmento copiado al portapapeles. P\u00e9galo al final de "
    "cfg.txt.",
    "Please choose your LFS install folder first.": "Selecciona primero la carpeta de instalaci\u00f3n de LFS.",
    "{path}\n\nDoes not look like an LFS install folder "
    "(no LFS.exe or cfg.txt found).": "{path}\n\nNo parece una carpeta de instalaci\u00f3n de LFS "
    "(no se encontr\u00f3 LFS.exe ni cfg.txt).",
    "Could not write cfg.txt:\n\n{error}\n\n"
    "Make sure LFS is closed and that the file is not "
    "read-only.": "No se pudo escribir cfg.txt:\n\n{error}\n\n"
    "Aseg\u00farate de que LFS est\u00e1 cerrado y de que el "
    "archivo no es de s\u00f3lo lectura.",
    "\n\nDone. Launch LFS, type /insim {port} in the chat (or start LFS "
    "with /insim={port}) and enter a session.": "\n\nHecho. Abre LFS, escribe /insim {port} en el chat (o inicia LFS "
    "con /insim={port}) y entra en una sesi\u00f3n.",
    "LFS is running. It rewrites cfg.txt when it exits, which "
    "would undo the changes.\n\nClose LFS and press the button again.": "LFS est\u00e1 abierto. Al salir reescribe cfg.txt "
    "y deshar\u00eda los cambios.\n\nCierra LFS y vuelve a pulsar el bot\u00f3n.",
    "<i>No folder selected.</i>": "<i>Sin carpeta seleccionada.</i>",
    "Folder does not look like an LFS install: {path}": "La carpeta no parece una instalaci\u00f3n de LFS: {path}",
    "{cfg} does not exist yet \u2014 launch LFS once to "
    "generate cfg.txt, then quit and try again.": "{cfg} todav\u00eda no existe \u2014 inicia LFS una vez para "
    "generar cfg.txt, luego ci\u00e9rralo y vuelve a intentarlo.",
    "Ready: {cfg}": "Listo: {cfg}",
    # --- Unexpected errors --------------------------------------------
    "Unexpected error": "Error inesperado",
    "Something went wrong: {error}\n\n"
    "The application will keep running. Details were written to:\n{path}": "Algo ha fallado: {error}\n\n"
    "La aplicaci\u00f3n sigue abierta. Los detalles est\u00e1n en:\n{path}",
    # --- About dialog -------------------------------------------------
    "LFS Race Engineer {version}\n"
    "Native dockable analyser built on PySide6 + pyqtgraph.\n\n"
    "To stream telemetry, LFS needs OutSim and OutGauge entries "
    "in cfg.txt: use \u201cTools \u2192 Configure LFS\u2026\u201d "
    "to write them, or copy the snippet by hand.\n"
    "InSim has no cfg.txt entry: type /insim {port} in LFS.": "LFS Race Engineer {version}\n"
    "Analizador nativo con docks construido sobre PySide6 + pyqtgraph.\n\n"
    "Para enviar telemetr\u00eda, LFS necesita entradas de OutSim y OutGauge en cfg.txt: usa "
    "\u201cHerramientas \u2192 Configurar LFS\u2026\u201d para escribirlas, o copia el "
    "fragmento a mano.\n"
    "InSim no tiene entrada en cfg.txt: escribe /insim {port} en LFS.",
    # --- Dampers tab --------------------------------------------------
    "Damper velocity {corner}": "Velocidad amortiguador {corner}",
    "% of samples": "% de las muestras",
    "← rebound  ·  damper speed [mm/s]  ·  bump →": "← extensión  ·  "
    "velocidad del amortiguador [mm/s]  ·  compresión →",
    "Rebound": "Extensión",
    "Bump": "Compresión",
    "Rebound: avg <b>{avg:.1f}</b> mm/s · low <b>{low:.1f}</b> % "
    "· high <b>{high:.1f}</b> %": "Extensión: media <b>{avg:.1f}</b> mm/s · baja "
    "<b>{low:.1f}</b> % · alta <b>{high:.1f}</b> %",
    "Bump: avg <b>{avg:.1f}</b> mm/s · low <b>{low:.1f}</b> % "
    "· high <b>{high:.1f}</b> %": "Compresión: media <b>{avg:.1f}</b> mm/s · baja "
    "<b>{low:.1f}</b> % · alta <b>{high:.1f}</b> %",
    "{side} — A: avg <b>{a_avg:.1f}</b> mm/s, high <b>{a_high:.1f}</b> % "
    "│ B: avg <b>{b_avg:.1f}</b> mm/s, high <b>{b_high:.1f}</b> % "
    "(<i>Δ {d_avg:+.1f} mm/s, {d_high:+.1f} %</i>)": "{side} — A: media "
    "<b>{a_avg:.1f}</b> mm/s, alta <b>{a_high:.1f}</b> % │ B: media <b>{b_avg:.1f}</b> mm/s, "
    "alta <b>{b_high:.1f}</b> % (<i>Δ {d_avg:+.1f} mm/s, {d_high:+.1f} %</i>)",
    "Standing still: {pct:.1f} % of the samples (not in the histogram)": "Parado: {pct:.1f} % "
    "de las muestras (fuera del histograma)",
    "<i>no data</i>": "<i>sin datos</i>",
    "Low-speed boundary: ": "Umbral de baja velocidad: ",
    "No lap loaded.": "Ninguna vuelta cargada.",
    "Loading {name}\u2026": "Cargando {name}\u2026",
    "Failed to load {name}: {error}": "No se pudo cargar {name}: {error}",
    "\u2026 and {n} more lap(s) that could not be loaded.": "\u2026 y {n} vuelta(s) m\u00e1s que no se "
    "pudieron cargar.",
    "  \u2502  B could not be loaded: {name} ({error})": "  \u2502  no se pudo cargar B: {name} ({error})",
    "{name} \u2014 missing damper data for: {wheels}": "{name} \u2014 faltan datos de amortiguador en: {wheels}",
    "{name} \u2014 low-speed \u00b1{boundary:.0f} mm/s": "{name} \u2014 baja velocidad \u00b1{boundary:.0f} mm/s",
    "  \u2502  compare B: {name}": "  \u2502  comparar B: {name}",
    # --- Sectors tab --------------------------------------------------
    "No laps selected.": "Ninguna vuelta seleccionada.",
    "Sector times": "Tiempos por sector",
    "Lap #": "Vuelta n\u00ba",
    "Loading {n} lap(s)\u2026": "Cargando {n} vuelta(s)\u2026",
    "Sectors unavailable (no usable distance/time data).": "Sectores no disponibles (sin datos utilizables de "
    "distancia/tiempo).",
    "InSim splits": "Parciales InSim",
    "uniform \u00d7{n}": "uniforme \u00d7{n}",
    "<b>{n}</b> lap(s) \u00b7 <b>{secs}</b> sectors ({src}) "
    "\u00b7 theoretical best <b>{best} s</b>": "<b>{n}</b> vuelta(s) \u00b7 <b>{secs}</b> sectores ({src}) "
    "\u00b7 mejor te\u00f3rica <b>{best} s</b>",
    "<b>{n}</b> lap(s) \u00b7 <b>{secs}</b> sectors ({src})": "<b>{n}</b> vuelta(s) \u00b7 "
    "<b>{secs}</b> sectores ({src})",
    "Not counted for the best sectors (not flying laps): {laps}": "No cuentan para los mejores "
    "sectores (no son vueltas lanzadas): {laps}",
    "Not shown (no complete set of sector times): {laps}": "No se muestran (sin todos los "
    "tiempos de sector): {laps}",
    # --- Stint tab ----------------------------------------------------
    "<b>{n}</b> lap(s) \u2014 {car} @ {track}": "<b>{n}</b> vuelta(s) \u2014 {car} en {track}",
    "{n} from a standing start (not in the averages)": "{n} con salida parada (fuera de las medias)",
    "{n} not in the averages (standing start, pit stop or incomplete lap)": "{n} fuera de las "
    "medias (salida parada, parada en boxes o vuelta incompleta)",
    "best <b>{time}</b>": "mejor <b>{time}</b>",
    "mean {time}": "media {time}",
    "theoretical {time}": "te\u00f3rica {time}",
    " (gap {gap})": " (diferencia {gap})",
    "drop-off {slope} s/lap": "ca\u00edda de ritmo {slope} s/vuelta",
    "fuel total <b>{total:.2f}</b> %": "combustible total <b>{total:.2f}</b> %",
    "avg {mean:.2f} %/lap": "media {mean:.2f} %/vuelta",
    "\u2248{laps:.1f} laps left": "quedan \u2248{laps:.1f} vueltas",
    "peak long {g:.2f} g": "pico long. {g:.2f} g",
    "peak lat {g:.2f} g": "pico lat. {g:.2f} g",
    "top {speed:.1f} km/h": "m\u00e1x. {speed:.1f} km/h",
    "\U0001f527 pit \u00d7<b>{n}</b> ({laps})": "\U0001f527 boxes \u00d7<b>{n}</b> ({laps})",
    "PIT": "BOXES",
    "tyres \u0394\u00b0C (last \u2212 first):": "neum\u00e1ticos \u0394\u00b0C (\u00faltima \u2212 primera):",
    "grip avg / trend:": "agarre medio / tendencia:",
    "{slope:+.2f}/lap": "{slope:+.2f}/vuelta",
    "Lap times": "Tiempos por vuelta",
    "Fuel": "Combustible",
    "Tyre temp end-of-lap": "Temperatura de neum\u00e1ticos fin de vuelta",
    "Peak vertical load (suspension)": "Carga vertical m\u00e1xima (suspensi\u00f3n)",
    "Friction use p95 (circle saturation)": "Uso de fricci\u00f3n p95 (saturaci\u00f3n del c\u00edrculo)",
    "Grip index (per wheel)": "\u00cdndice de agarre (por rueda)",
    "Damper work \u2014 RMS shaft speed": "Trabajo de amortiguadores \u2014 velocidad RMS del v\u00e1stago",
    "Stint build failed: {error}": "Fall\u00f3 la construcci\u00f3n del stint: {error}",
    "used / lap": "usado / vuelta",
    "remaining @ end": "restante al final",
    # --- Capture tab --------------------------------------------------
    "TCP port LFS uses for InSim. Enable it inside LFS at "
    "runtime with  /insim 29999  in the console (or launch "
    "LFS.exe with /insim=29999). InSim has no cfg.txt entry.": "Puerto TCP que LFS usa para InSim. Act\u00edvalo en LFS en "
    "tiempo de ejecuci\u00f3n con  /insim 29999  en la consola "
    "(o inicia LFS.exe con /insim=29999). InSim no tiene entrada "
    "en cfg.txt.",
    "Filename stem:": "Ra\u00edz del nombre de archivo:",
    "InSim host:": "Host InSim:",
    "InSim port:": "Puerto InSim:",
    "OutSim port:": "Puerto OutSim:",
    "OutGauge port:": "Puerto OutGauge:",
    "Overlay only (no CSV recording)": "Solo overlay (sin grabar CSV)",
    "When enabled, the connection to LFS still drives the "
    "Overlay tab in real time, but no telemetry is buffered "
    "in memory and no per-lap or aggregate CSV is written "
    "to the workspace. Uncheck to record stints as usual.": "Cuando est\u00e1 activado, la conexi\u00f3n con LFS sigue "
    "alimentando la pesta\u00f1a Overlay en tiempo real, pero "
    "no se almacena telemetr\u00eda en memoria ni se escribe "
    "ning\u00fan CSV por vuelta o agregado en el espacio de "
    "trabajo. Desact\u00edvalo para grabar stints como siempre.",
    "Start": "Iniciar",
    "Stop": "Detener",
    "LFS InSim status: idle": "Estado InSim de LFS: inactivo",
    "LFS InSim status: waiting for connection": "Estado InSim de LFS: esperando conexi\u00f3n",
    "LFS InSim status: connected": "Estado InSim de LFS: conectado",
    "LFS InSim status: connection lost, reconnecting": (
        "Estado InSim de LFS: conexi\u00f3n perdida, reconectando"
    ),
    "Idle.": "Inactivo.",
    "Laps recorded: 0": "Vueltas grabadas: 0",
    "Laps recorded: {n}{out_tag}": "Vueltas grabadas: {n}{out_tag}",
    " (+ out-lap)": " (+ vuelta de salida)",
    "Workspace: {path}": "Espacio de trabajo: {path}",
    "Records LFS UDP telemetry. You can press Start at any "
    "time (menu, pre-race countdown, pit, or already on "
    "track): the capture waits for LFS InSim to come up and "
    "only begins recording when the car actually starts "
    "moving. Every completed lap (out-lap included) is saved "
    "when you press Stop. Enable InSim in LFS first: "
    "<code>/insim 29999</code>.": "Graba la telemetr\u00eda UDP de LFS. Puedes pulsar Iniciar "
    "en cualquier momento (men\u00fa, cuenta atr\u00e1s previa a "
    "la carrera, pit o ya en pista): la captura espera a que "
    "LFS InSim est\u00e9 disponible y s\u00f3lo comienza a "
    "grabar cuando el coche se mueve. Cada vuelta completada "
    "(incluida la de salida) se guarda al pulsar Detener. "
    "Activa antes InSim en LFS: <code>/insim 29999</code>.",
    "Log:": "Registro:",
    "Already running.": "Ya est\u00e1 en ejecuci\u00f3n.",
    "Start failed: {error}": "Fall\u00f3 el inicio: {error}",
    " \u2014 waiting for LFS InSim": " \u2014 esperando a LFS InSim",
    " \u2014 waiting for car to move": " \u2014 esperando a que el coche se mueva",
    " \u2014 connection to LFS lost, reconnecting": (
        " \u2014 conexi\u00f3n con LFS perdida, reconectando"
    ),
    "Stopping\u2026": "Deteniendo\u2026",
    "\u25cf Overlay only, nothing is recorded{state}": (
        "\u25cf Solo overlay, no se graba nada{state}"
    ),
    "\u25a0 Overlay stopped.": "\u25a0 Overlay detenido.",
    "\u2716 Capture failed (code={code}): {error}": (
        "\u2716 La captura fall\u00f3 (c\u00f3digo={code}): {error}"
    ),
    "\u2716 Capture failed (code={code}). See the log below.": (
        "\u2716 La captura fall\u00f3 (c\u00f3digo={code}). Consulta el registro de abajo."
    ),
    "\u25cf Recording \u2192 {file}{state}": "\u25cf Grabando \u2192 {file}{state}",
    "\u25a0 Finished (code={code}) \u2192 {file}": "\u25a0 Finalizado (c\u00f3digo={code}) \u2192 {file}",
    # --- Live tab -----------------------------------------------------
    "Overlay modules \u2014 drag a module to move it, drag its "
    "bottom-right corner to resize it. What is ticked and each "
    "module's place, size and opacity are remembered.": "M\u00f3dulos de overlay \u2014 arrastra "
    "un m\u00f3dulo para moverlo y su esquina inferior derecha para cambiar su tama\u00f1o. "
    "Se recuerda qu\u00e9 m\u00f3dulos est\u00e1n marcados y la posici\u00f3n, el tama\u00f1o "
    "y la opacidad de cada uno.",
    "Give this module its original size back.": "Devolver a este m\u00f3dulo su tama\u00f1o original.",
    "Lock overlays (clicks go through to the game)": "Bloquear el overlay (los clics pasan al juego)",
    "Locked, the overlay modules ignore the mouse: a click or a "
    "drag over a module reaches the game underneath, and nothing "
    "can be moved or resized by accident. Untick to arrange the "
    "modules.": "Con el overlay bloqueado, los m\u00f3dulos ignoran el rat\u00f3n: un clic o un "
    "arrastre sobre un m\u00f3dulo llega al juego que hay debajo y nada se mueve ni cambia de "
    "tama\u00f1o por accidente. Desm\u00e1rcalo para colocar los m\u00f3dulos.",
    "Opacity for this overlay module \u2014 persisted "
    "between sessions.": "Opacidad de este m\u00f3dulo de overlay \u2014 se guarda entre sesiones.",
    "Deselect all": "Deseleccionar todos",
    "Hide every overlay module.": "Ocultar todos los m\u00f3dulos del overlay.",
    "Scale:": "Escala:",
    "Red:": "Rojo:",
    "Yellow:": "Amarillo:",
    "White:": "Blanco:",
    "Radar": "Radar",
    "G-meter (friction circle)": "G-metro (c\u00edrculo de fricci\u00f3n)",
    "Delta bar vs personal best": "Barra de delta vs mejor personal",
    "Session info (dynamic)": "Informaci\u00f3n de sesi\u00f3n (din\u00e1mica)",
    "Grip (per wheel)": "Agarre (por rueda)",
    "Gap to driver ahead": "Diferencia con el coche de delante",
    "Gap to driver behind": "Diferencia con el coche de detr\u00e1s",
    "Gear (big digit)": "Marcha (d\u00edgito grande)",
    "RPM bar": "Barra de RPM",
    "Speed (km/h)": "Velocidad (km/h)",
    "Fuel %": "Combustible %",
    "Fuel laps remaining": "Vueltas de combustible restantes",
    "Flags (BLUE / YELLOW)": "Banderas (AZUL / AMARILLA)",
    "Full scale (\u00b1):": "Escala completa (\u00b1):",
    "Delta bar": "Barra de delta",
    "Redline:": "L\u00ednea roja:",
    "RPM": "RPM",
    "G-meter full scale:": "Escala completa del g-metro:",
    "G-meter": "G-metro",
    "Session overlay compact": "Overlay de sesión compacto",
    "Show condensed session info in the session overlay module.": "Muestra información de sesión condensada en el módulo"
    " de overlay de sesión.",
    "Start a capture, then tick the modules you want. "
    "Each window is frameless, stays on top, and remembers "
    "its last position and opacity.": "Inicia una captura y luego marca los m\u00f3dulos que "
    "quieras. Cada ventana es sin bordes, se mantiene encima y "
    "recuerda su \u00faltima posici\u00f3n y opacidad.",
    "NO DATA": "SIN DATOS",
    "SteamVR closed: the VR mirror was turned off. "
    "Tick the box again when SteamVR is running.": "SteamVR se ha cerrado: el espejo de VR se ha "
    "desactivado. Vuelve a marcar la casilla cuando SteamVR est\u00e9 en marcha.",
    "VR mirror stopped, SteamVR keeps refusing the overlays: ": "Espejo de VR detenido, "
    "SteamVR sigue rechazando los overlays: ",
    "VR mirror: SteamVR is refusing the overlays, retrying: ": "Espejo de VR: SteamVR "
    "rechaza los overlays, reintentando: ",
    "Show the same overlay modules inside your VR headset "
    "via SteamVR. Requires SteamVR running and the optional "
    "'openvr' Python package. Each module shows the same "
    "content as on the desktop, at a fixed place in front of "
    "the seat: the position, size and opacity chosen on the "
    "desktop do not apply in VR.": "Muestra los mismos m\u00f3dulos de overlay dentro de tu visor "
    "de VR mediante SteamVR. Requiere SteamVR en ejecuci\u00f3n y el paquete opcional de Python "
    "'openvr'. Cada m\u00f3dulo muestra el mismo contenido que en el escritorio, en un lugar fijo "
    "delante del asiento: la posici\u00f3n, el tama\u00f1o y la opacidad elegidos en el "
    "escritorio no se aplican en VR.",
    # --- Channels dock ------------------------------------------------
    "Clear all": "Limpiar todo",
    "Defaults": "Por defecto",
    "Friction circle": "C\u00edrculo de fricci\u00f3n",
    "Show the channels needed to read a friction-circle / "
    "g-g diagram: long+lat acceleration and per-wheel "
    "\u03bc-use.": "Muestra los canales para leer un diagrama de c\u00edrculo "
    "de fricci\u00f3n / g-g: aceleraci\u00f3n longitudinal y "
    "lateral, y uso de \u03bc por rueda.",
    "Load transfer": "Transferencia de carga",
    "Show vertical-load per wheel plus longitudinal / "
    "lateral transfer.": "Muestra la carga vertical por rueda y la transferencia "
    "longitudinal / lateral.",
    "Expand": "Expandir",
    "Collapse": "Colapsar",
    "Saved channel selections. Pick one to apply it.": "Selecciones de canales guardadas. Elige una para aplicarla.",
    "Save\u2026": "Guardar\u2026",
    "Save the current channel selection as a named preset.": "Guarda la selecci\u00f3n actual de canales como un "
    "preajuste con nombre.",
    "Delete": "Eliminar",
    "Delete the selected preset.": "Elimina el preajuste seleccionado.",
    "Preset:": "Preajuste:",
    "(no preset)": "(sin preajuste)",
    "Maximum {n} channels at once \u2014 untick one "
    "before adding another.": "M\u00e1ximo {n} canales a la vez \u2014 desmarca uno "
    "antes de a\u00f1adir otro.",
    "{n} / {max} channels selected.": "{n} / {max} canales seleccionados.",
    "{n} / {max} channels selected ({hidden} not in this list).": "{n} / {max} canales "
    "seleccionados ({hidden} fuera de esta lista).",
    "Save preset": "Guardar preajuste",
    "Tick at least one channel before saving a preset.": "Marca al menos un canal antes de guardar un preajuste.",
    "Save channel preset": "Guardar preajuste de canales",
    "Preset name (e.g. Qualifying, Race start, Brake "
    "balance):": "Nombre del preajuste (p. ej. Clasificaci\u00f3n, Salida "
    "de carrera, Reparto de frenada):",
    "Overwrite preset?": "\u00bfSobrescribir preajuste?",
    "A preset named \u2018{name}\u2019 already exists. "
    "Overwrite it?": "Ya existe un preajuste llamado \u2018{name}\u2019. \u00bfSobrescribirlo?",
    "Delete preset?": "\u00bfEliminar preajuste?",
    "Delete preset \u2018{name}\u2019?": "\u00bfEliminar el preajuste \u2018{name}\u2019?",
    # --- Workbook tab (Telemetry) --------------------------------------
    "XY scatter": "Dispersión XY",
    "X channel": "Canal X",
    "Y channel": "Canal Y",
    "An XY scatter needs one channel for each axis.": "Una dispersión XY necesita un canal "
    "para cada eje.",
    "‘{kind}’ components cannot be shown by this version.": "Esta versión no puede "
    "mostrar componentes de tipo ‘{kind}’.",
    "This component could not be updated: {error}": "No se pudo actualizar este componente: {error}",
    "Component ‘{title}’ could not be updated: {error}": "No se pudo actualizar el "
    "componente ‘{title}’: {error}",
    "Save the workbook to its file. A template is saved as a new workbook.": "Guarda el libro de "
    "trabajo en su archivo. Una plantilla se guarda como un libro nuevo.",
    "Save a copy of the workbook under another name.": "Guarda una copia del libro de trabajo "
    "con otro nombre.",
    "The workbook ‘{file}’ could not be opened and was left untouched "
    "({err}). The Default template is shown instead.": "No se pudo abrir el libro de trabajo "
    "‘{file}’ y se ha dejado intacto ({err}). En su lugar se muestra la plantilla "
    "Default.",
    "{n} (copy)": "{n} (copia)",
    "‘{n}’ is the name of a built-in template. Choose another name.": "‘{n}’ es "
    "el nombre de una plantilla integrada. Elige otro nombre.",
    "A workbook named ‘{n}’ already exists. Replace it?": "Ya existe un libro de trabajo "
    "llamado ‘{n}’. ¿Reemplazarlo?",
    "Delete this saved workbook. Templates cannot be deleted.": "Elimina este libro de trabajo "
    "guardado. Las plantillas no se pueden eliminar.",
    "Delete workbook": "Eliminar libro de trabajo",
    "Delete the saved workbook ‘{n}’? This cannot be undone.": "¿Eliminar el libro "
    "de trabajo guardado ‘{n}’? Esta acción no se puede deshacer.",
    "Could not delete the workbook: {err}": "No se pudo eliminar el libro de trabajo: {err}",
    "Deleted workbook ‘{n}’.": "Libro de trabajo ‘{n}’ eliminado.",
    "Rename worksheet": "Renombrar hoja",
    "Rename worksheet…": "Renombrar hoja…",
    "Double-click a tab to rename the worksheet; drag it to reorder.": "Haz doble clic en una "
    "pesta\u00f1a para renombrar la hoja; arr\u00e1strala para reordenarla.",
    "Link X": "Enlazar X",
    "Zoom and pan every graph of the worksheet together.": "Aplica el zoom y el desplazamiento "
    "a todas las gráficas de la hoja a la vez.",
    "Reset zoom": "Restablecer zoom",
    "Show the whole lap again on every graph of this worksheet. "
    "Double-clicking a graph does it for that graph.": "Vuelve a mostrar la vuelta completa en "
    "todas las gráficas de esta hoja. Un doble clic en una gráfica lo hace para esa "
    "gráfica.",
    "Export PNG…": "Exportar PNG…",
    "Export CSV…": "Exportar CSV…",
    "Save an image of the active component.": "Guarda una imagen del componente activo.",
    "Save the data the active component shows as CSV: for a graph, "
    "every sample of the visible range.": "Guarda como CSV los datos que muestra el componente "
    "activo: en una gráfica, todas las muestras del rango visible.",
    "Export": "Exportar",
    "Select a component to export first.": "Selecciona primero el componente que quieres exportar.",
    "Nothing to export: load a lap and give the component channels first.": "Nada que exportar: "
    "carga antes una vuelta y asigna canales al componente.",
    "Export component as PNG": "Exportar componente como PNG",
    "PNG image (*.png)": "Imagen PNG (*.png)",
    "Export component data as CSV": "Exportar datos del componente como CSV",
    "CSV file (*.csv)": "Archivo CSV (*.csv)",
    "Exported ‘{title}’ to {path}.": "‘{title}’ exportado a {path}.",
    "Could not write {path}.": "No se pudo escribir {path}.",
    " (ref)": " (ref)",
    "lap mean": "media de la vuelta",
    "value at {where}": "valor en {where}",
    "The bars follow the cursor of the graphs: move it over a graph.": "Las barras siguen al "
    "cursor de las gr\u00e1ficas: mu\u00e9velo sobre una gr\u00e1fica.",
    "Lap colours apply to lanes with a single channel. Lanes shared by "
    "several channels use one colour per channel and the line style "
    "shown here for each lap.": "Los colores de vuelta se aplican a los carriles con un solo "
    "canal. Los carriles que comparten varios canales usan un color por canal y, para cada "
    "vuelta, el estilo de línea que se muestra aquí.",
    # --- Captures dock ------------------------------------------------
    "Filter (file, car, track)\u2026": "Filtrar (archivo, coche, circuito)\u2026",
    "Refresh": "Refrescar",
    "0 captures": "0 capturas",
    "{n} captures": "{n} capturas",
    "reading {n}\u2026": "leyendo {n}\u2026",
    "The file has no telemetry samples.": "El archivo no tiene muestras de telemetr\u00eda.",
    "File": "Archivo",
    "Type": "Tipo",
    "Car": "Coche",
    "Samples": "Muestras",
    "Lap (s)": "Vuelta (s)",
    "Dist (m)": "Dist. (m)",
    "Size (KB)": "Tama\u00f1o (KB)",
    "Session": "Sesi\u00f3n",
    "Import": "Importada",
    "{lap} (partial)": "{lap} (parcial)",
    "{lap} (start)": "{lap} (salida)",
    "Reading this capture\u2026": "Leyendo esta captura\u2026",
    "Session file: everything recorded in one run, not a lap.": "Archivo de sesi\u00f3n: "
    "todo lo grabado de una vez, no una vuelta.",
    "Not a whole lap: left out of averages and trends.": "No es una vuelta completa: "
    "queda fuera de medias y tendencias.",
    "Lap time reported by LFS.": "Tiempo de vuelta dado por LFS.",
    "Lap time measured in the file (LFS reported none).": "Tiempo de vuelta medido en el "
    "archivo (LFS no dio ninguno).",
    # --- Race dashboard dock ------------------------------------------
    "Position": "Posici\u00f3n",
    "Lap": "Vuelta",
    "Current lap": "Vuelta actual",
    "Last lap": "\u00daltima vuelta",
    "Best lap": "Mejor vuelta",
    "Predicted": "Estimada",
    "\u0394 vs best": "\u0394 vs mejor",
    "SPB": "SPB",
    "Avg (stint)": "Media (stint)",
    "Avg ({mode})": "Media ({mode})",
    "stint": "stint",
    "clean": "limpia",
    "total": "total",
    "Gap ahead": "Hueco delante",
    "Gap behind": "Hueco detr\u00e1s",
    "Fuel laps left": "Vueltas de combustible restantes",
    "Speed": "Velocidad",
    "Gear": "Marcha",
    "Timing": "Cron\u00f3metros",
    "Race classification": "Clasificación de carrera",
    "Qualifying leaderboard": "Tabla de clasificación",
    "Session leaderboard": "Tabla de sesión",
    "No classification data yet.": "Aún no hay datos de clasificación.",
    "Pos": "Pos",
    "Last": "Última",
    "Best": "Mejor",
    "Gaps to rivals": "Huecos a rivales",
    "Fuel / Drive": "Combustible / Conducci\u00f3n",
    "Waiting for capture\u2026": "Esperando captura\u2026",
    "No live data. Waiting for the capture\u2026": "Sin datos en vivo. Esperando a la captura\u2026",
    "weather {value}": "tiempo {value}",
    "practice": "entrenamiento",
    "qualifying": "clasificaci\u00f3n",
    "race": "carrera",
    "idle": "inactivo",
    "ARMED": "ARMADO",
    "off": "apagado",
    "capture {state} \u00b7 {n} samples": "captura {state} \u00b7 {n} muestras",
    # --- Help dialog --------------------------------------------------
    "Channel & telemetry guide": "Gu\u00eda de canales y telemetr\u00eda",
    "Channel &amp; telemetry guide": "Gu\u00eda de canales y telemetr\u00eda",
    "This panel explains, in plain language, how to "
    "read every plot and what each channel measures. "
    "No telemetry background required.": "Este panel explica, en lenguaje claro, c\u00f3mo leer cada "
    "gr\u00e1fico y qu\u00e9 mide cada canal. No hace falta saber "
    "de telemetr\u00eda.",
    "Channels by group": "Canales por grupo",
    "Key channels and how to read them": "Canales clave y c\u00f3mo leerlos",
    "Channel": "Canal",
    "Units": "Unidades",
    "Unit": "Unidad",
    "What it is &amp; how to read it": "Qu\u00e9 es y c\u00f3mo leerlo",
    "How to read it": "C\u00f3mo leerlo",
    "Engineer focus": "Enfoque de ingeniero",
    "Driver focus": "Enfoque de piloto",
    "Lat. accel": "Acel. lat.",
    "+right": "+derecha",
    "Lateral acceleration (m/s\u00b2, +left). Its absolute peak in a "
    "corner equals the lateral grip you actually used. Cross-plot "
    "against accel_x (a \u2018g\u2013g diagram\u2019) to see how well "
    "you fill the friction ellipse \u2014 missing quadrants reveal "
    "areas where you are leaving grip on the table.": "Aceleraci\u00f3n lateral (m/s\u00b2, +izquierda). Su pico "
    "absoluto en curva equivale al agarre lateral que realmente "
    "has usado. Comp\u00e1rala con accel_x "
    "(diagrama \u2018g\u2013g\u2019) "
    "para ver c\u00f3mo rellenas la elipse de fricci\u00f3n: "
    "los cuadrantes vac\u00edos muestran d\u00f3nde est\u00e1s "
    "dejando agarre sobre la mesa.",
    "Driver": "Piloto",
    "Vehicle": "Veh\u00edculo",
    "Engine": "Motor",
    "Chassis": "Chasis",
    "Suspension": "Suspensi\u00f3n",
    "Tyre": "Neum\u00e1ticos",
    "Derived": "Derivados",
    "Track": "Circuito",
    "Aids": "Ayudas",
    "Context": "Contexto",
    # --- Derived (combined channels) ---------------------------------
    "g-force total": "Fuerza g total",
    "Front compression": "Compresi\u00f3n delantera",
    "Rear compression": "Compresi\u00f3n trasera",
    "Rake (\u0394 compression)": "Rake (\u0394 compresi\u00f3n)",
    "Slip balance (F\u2212R)": "Balance de deriva (D\u2212T)",
    "Brake power": "Potencia de frenado",
    "Throttle reversals": "Inversiones de acelerador",
    "Coasting": "Rodando libre",
    "Trail-brake intensity": "Intensidad de trail-brake",
    "Roll compliance": "Flexibilidad al balanceo",
    "Pitch compliance": "Flexibilidad al cabeceo",
    "Lockup": "Bloqueo",
    # --- Track map dock -----------------------------------------------
    "AI line not drawn: no LFS folder is set (Tools → Configure LFS…).": "Línea de la IA "
    "no dibujada: no hay carpeta de LFS configurada (Herramientas → Configurar LFS…).",
    "AI line not drawn: there is no {file} in {folder}.": "Línea de la IA no dibujada: no "
    "existe {file} en {folder}.",
    "AI line not drawn: {error}": "Línea de la IA no dibujada: {error}",
    "AI line of {car}": "línea de la IA del {car}",
    "Legend": "Leyenda",
    "Track picture not shown: {file} could not be read.": "Imagen del circuito no mostrada: no "
    "se pudo leer {file}.",
    "cursor": "cursor",
    "laps in the colours of the selection": "vueltas con los colores de la selección",
    "reference line": "línea de referencia",
    "slowest tenth of the reference line": "décima parte más lenta de la línea de referencia",
    "the files hold no path": "los archivos no contienen ningún trazado",
    # --- Elevation dock -----------------------------------------------
    "No track geometry for {track}: only the laps are drawn.": "No hay geometría del "
    "trazado {track}: solo se dibujan las vueltas.",
    "Orange triangles: blind crests (less than {metres} m of road in sight).": "Triángulos "
    "naranjas: cambios de rasante (menos de {metres} m de pista a la vista).",
    "Reading the terrain of {name}…": "Leyendo el terreno de {name}…",
    "Terrain off: no LFS folder is set (Tools → Configure LFS…), so the "
    "SMX mesh of {name} cannot be looked for.": "Terreno desactivado: no hay carpeta de LFS "
    "configurada (Herramientas → Configurar LFS…), así que no se puede buscar la "
    "malla SMX de {name}.",
    "Terrain off: no SMX mesh of {name} in {folder}. LFS does not install "
    "these files: they are a separate download (lfs.net, Programmer, SMX "
    "meshes) to unpack into that folder.": "Terreno desactivado: no hay malla SMX de {name} en "
    "{folder}. LFS no instala estos archivos: son una descarga aparte (lfs.net, Programmer, "
    "SMX meshes) que se descomprime en esa carpeta.",
    "Terrain off: {file} could not be read ({error}).": "Terreno desactivado: no se pudo leer "
    "{file} ({error}).",
    "Terrain off: {file} has nothing along {track}.": "Terreno desactivado: {file} no contiene "
    "nada a lo largo de {track}.",
    "Terrain, surface and banking from {file}.": "Terreno, superficie y peralte tomados de {file}.",
    "The capture does not say which track it is: only the laps are drawn.": "La captura no "
    "indica el circuito: solo se dibujan las vueltas.",
    "Z [m]": "Z [m]",
    "banking [deg]": "peralte [°]",
    "lap position [m]": "posición en la vuelta [m]",
    "{name} cannot be drawn: {error}": "{name} no se puede dibujar: {error}",
    "{name} has no height data.": "{name} no tiene datos de altura.",
    "{name} has no lap position, so it has no place on this axis.": "{name} no tiene posición "
    "en la vuelta, así que no se puede situar en este eje.",
    # --- Setup editor tab --------------------------------------------
    "Select a lap on the left to load the car's garage.": "Selecciona una vuelta a la izquierda para cargar el garaje "
    "del coche.",
    "Apply overrides": "Aplicar ajustes",
    "Broadcast the current values as the active setup"
    " override. Other tabs that consume CAR_info will see"
    " these numbers instead of the raw on-disk export.": "Publica los valores actuales como ajuste activo. Las dem\u00e1s "
    "pesta\u00f1as que usan CAR_info ver\u00e1n estos n\u00fameros "
    "en lugar del archivo exportado original.",
    "Reset to imported": "Restablecer a importado",
    "Re-read the values from the on-disk CAR_info.bin"
    " export and discard local edits.": "Vuelve a leer los valores del archivo CAR_info.bin y descarta "
    "las ediciones locales.",
    "Brakes & steering": "Frenos y direcci\u00f3n",
    "Max force": "Fuerza m\u00e1xima",
    "Balance": "Balance",
    "Parallel steer": "Direcci\u00f3n paralela",
    "Suspension (per axle)": "Suspensi\u00f3n (por eje)",
    "Front": "Delantero",
    "Rear": "Trasero",
    "Camber": "Ca\u00edda",
    "Toe-in": "Convergencia",
    "Spring rate": "Constante del muelle",
    "Damper bump": "Amortiguador en compresi\u00f3n",
    "Damper rebound": "Amortiguador en extensi\u00f3n",
    "Anti-roll bar": "Barra estabilizadora",
    "Tyres (per axle)": "Neum\u00e1ticos (por eje)",
    "Pressure": "Presi\u00f3n",
    "Drivetrain": "Transmisi\u00f3n",
    "Final drive": "Grupo final",
    "Drivetrain efficiency": "Eficiencia de la transmisi\u00f3n",
    "Torque split (AWD)": "Reparto de par (AWD)",
    "Gear ratios": "Relaciones de marchas",
    "Gear {n}": "Marcha {n}",
    "Chassis & fuel": "Chasis y combustible",
    "Passengers / ballast": "Pasajeros / lastre",
    "Weight distribution": "Distribuci\u00f3n de peso",
    "Fuel tank capacity": "Capacidad del dep\u00f3sito",
    "Loading garage for {name}\u2026": "Cargando garaje de {name}\u2026",
    "Lap has no car id in its summary \u2014 cannot load garage.": "La vuelta no tiene id de coche en su resumen \u2014 no se "
    "puede cargar el garaje.",
    "No <code>{key}_CAR_info.bin</code> found on the"
    " search path. Use <b>Import from LFS folder\u2026</b>"
    " on the Baseline tab first.": "No se encontr\u00f3 <code>{key}_CAR_info.bin</code> en la ruta "
    "de b\u00fasqueda. Usa primero <b>Importar desde carpeta de "
    "LFS\u2026</b> en la pesta\u00f1a Baseline.",
    "<b>{key}</b> \u2014 loaded from"
    " <code>{key}_CAR_info.bin</code>. Edit any field and"
    " press <b>Apply overrides</b> to publish it as the"
    " active setup.": "<b>{key}</b> \u2014 cargado desde "
    "<code>{key}_CAR_info.bin</code>. Edita cualquier campo y pulsa "
    "<b>Aplicar ajustes</b> para publicarlo como ajuste activo.",
    "Invalid setup: {error}": "Ajuste no v\u00e1lido: {error}",
    "Overrides applied \u2014 other tabs will use the new values.": "Ajustes aplicados \u2014 las dem\u00e1s pesta\u00f1as usar\u00e1n "
    "los nuevos valores.",
    "Reset to imported CAR_info.bin values.": "Restablecido a los valores importados de CAR_info.bin.",
}


_DICTS: dict[str, dict[str, str]] = {LANG_SPANISH: _ES}


__all__ = [
    "AVAILABLE_LANGS",
    "LANG_ENGLISH",
    "LANG_SPANISH",
    "current_language",
    "install_translator",
    "set_language",
    "tr",
]
