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
  data from. Those paragraphs live in this module, in English and in
  Spanish; the numbers in them (the damper speed split, the ``cfg.txt``
  entries) are read from the constants the code uses.

Registry text is plain text and is escaped before it goes into the page:
unescaped, Qt's rich-text parser takes "<0.05 ∧ brake<0.05 ∧ ground
speed>" for a tag and silently drops it.
"""

from __future__ import annotations

import html

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from ...lfs_config import manual_instructions
from ...telemetry.channels import ChannelInfo, channel_info, channels_by_group, group_help
from ...telemetry.constants import INSIM_DEFAULT_PORT, WHEEL_ORDER_CANON
from ...telemetry.damper_histogram import DEFAULT_LOW_SPEED_MPS
from ..i18n import LANG_SPANISH, channel_group, current_language, tr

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
  <li><b>Capture</b> starts the live data feed. Overlay-only mode skips
      CSV recording. Use Overlay for driving and Observer to share a
      session page. The live delta uses the best lap from the capture.</li>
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
  <li><b>Capturar</b> inicia la recepción de datos en directo. El modo de
      solo overlay omite la grabación de CSV. Usa Overlay para conducir y
      Observador para compartir la sesión. El delta en directo toma como
      referencia la mejor vuelta de la captura.</li>
</ul>
<p>Usa PNG para una imagen y el CSV de la gráfica para lecturas redondeadas
en las unidades de pantalla. Conserva el CSV original de la vuelta para
volver a abrirla. El manual (Mayús+F1) detalla cada página y sus opciones
de exportación.</p>
"""

_DATA_SOURCES = """
<h2>Where the data comes from</h2>
<p>LFS sends three streams that the capture listens to:</p>
<ul>
  <li><b>OutSim</b> — the motion of the car at high rate: position,
      velocity, acceleration and angular velocity as vectors in world
      axes (X east, Y north, Z up), heading, pitch and roll, the
      driver's inputs (throttle, brake, clutch, handbrake, steering)
      and the steering torque; and for each wheel suspension travel,
      load, forces, slip, steer angle and tyre air temperature.</li>
  <li><b>OutGauge</b> — the dashboard: speedometer, RPM, gear, pedal
      positions, fuel, turbo and the dashboard lights.</li>
  <li><b>InSim</b> — session events (lap and split times, pit stops,
      race control).</li>
</ul>
<p>Open Tools → Configure LFS… to copy the settings for your current ports.
With LFS closed, back up <code>cfg.txt</code> and replace the OutSim and
OutGauge lines. The example below uses the default ports.</p>
<pre>{cfg_snippet}</pre>
<p>Spectator timing only needs InSim. On Windows, Observer → Launch LFS for
spectating uses Studio’s InSim port for live sessions and replays.
<b>Show pedals in LFS</b> and <b>Hide chase mirror</b> start checked.
Studio applies the selected options available in <code>cfg.txt</code>
and restores them when LFS closes. Untick both to launch without reading
or writing <code>cfg.txt</code>.</p>
<p>When starting LFS manually, press T and enter <code>/insim {insim_port}</code>
in the chat. If you changed the InSim port in Tools → Capture settings…,
copy the updated command from Tools → Configure LFS…</p>
"""

_DATA_SOURCES_ES = """
<h2>De dónde vienen los datos</h2>
<p>LFS envía tres flujos que la captura escucha:</p>
<ul>
  <li><b>OutSim</b> — el movimiento del coche a alta frecuencia:
      posición, velocidad, aceleración y velocidad angular como vectores
      en ejes del mundo (X este, Y norte, Z arriba), rumbo, cabeceo y
      balanceo, los mandos del piloto (acelerador, freno, embrague,
      freno de mano, dirección) y el par de dirección; y por cada rueda
      recorrido de suspensión, carga, fuerzas, deslizamiento, ángulo de
      dirección y temperatura del aire del neumático.</li>
  <li><b>OutGauge</b> — el salpicadero: velocímetro, RPM, marcha,
      posición de los pedales, combustible, turbo y los testigos.</li>
  <li><b>InSim</b> — eventos de sesión (tiempos de vuelta y parciales,
      paradas en boxes, dirección de carrera).</li>
</ul>
<p>En Herramientas → Configurar LFS… puedes copiar los ajustes de los puertos
que usas. Con LFS cerrado, haz una copia de <code>cfg.txt</code> y sustituye
las líneas de OutSim y OutGauge. Este ejemplo usa los puertos predeterminados.</p>
<pre>{cfg_snippet}</pre>
<p>Para seguir el cronometraje como espectador basta con InSim. En Windows,
Observador → Iniciar LFS como espectador usa el puerto de InSim de Studio
en directo y en repeticiones. <b>Mostrar pedales en LFS</b> y <b>Ocultar
retrovisor de persecución</b> vienen marcadas. Studio aplica las opciones
marcadas disponibles en <code>cfg.txt</code> y las restaura al cerrar LFS.
Desmarca ambas para iniciar el juego sin leer
ni escribir <code>cfg.txt</code>.</p>
<p>Si abres LFS manualmente, pulsa T y escribe <code>/insim {insim_port}</code>
en el chat. Si has cambiado el puerto de InSim en Herramientas → Ajustes de
captura…, copia el nuevo comando de Herramientas → Configurar LFS…</p>
"""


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
        text = info.localized(translate=tr, language=language)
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
    text = info.localized(translate=tr, language=language)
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
    title = (
        infos[0].localized(translate=tr, language=language).group if infos else channel_group(group)
    )
    parts = [f"<h3>{_esc(title)}</h3>"]
    intro = group_help(group, language)
    if intro:
        parts.append(f"<p>{_esc(intro)}</p>")
    parts.append(
        "<table width='100%'>"
        "<tr><th width='22%'>{ch}</th>"
        "<th width='10%'>{un}</th>"
        "<th>{hw}</th></tr>".format(
            ch=tr("Channel"),
            un=tr("Unit"),
            hw=tr("What it is &amp; how to read it"),
        )
    )
    parts.extend(_channel_row_html(info, language) for info in infos)
    parts.append("</table>")
    return "\n".join(parts)


def build_help_html(language: str | None = None) -> str:
    """The whole guide as an HTML page, in ``language`` (default: the UI's)."""
    lang = (language or current_language()).lower()
    is_es = lang == LANG_SPANISH
    # The low/high damper speed split is the one the Dampers tab and the
    # histogram use: the text takes it from the same constant.
    low_speed = f"{DEFAULT_LOW_SPEED_MPS * 1000.0:g}"
    groups = channels_by_group()
    ordered = [g for g in _GROUP_ORDER if g in groups] + [
        g for g in sorted(groups) if g not in _GROUP_ORDER
    ]
    parts: list[str] = [
        "<h1>{title}</h1>".format(title=tr("Channel &amp; telemetry guide")),
        "<p>{p}</p>".format(
            p=tr(
                "This panel explains, in plain language, how to "
                "read every plot and what each channel measures. "
                "No telemetry background required.",
            ),
        ),
        (_APP_GUIDE_ES if is_es else _APP_GUIDE).format(low_speed=low_speed),
        "<h2>{h}</h2>".format(h=tr("Key channels and how to read them")),
        _key_channels_html(lang),
        (_DATA_SOURCES_ES if is_es else _DATA_SOURCES).format(
            cfg_snippet=_esc(manual_instructions()), insim_port=INSIM_DEFAULT_PORT
        ),
        "<h2>{h}</h2>".format(h=tr("Channels by group")),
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
        browser.document().setDefaultStyleSheet(_DOCUMENT_CSS)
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
