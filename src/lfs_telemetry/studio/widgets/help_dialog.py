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
<h2>How to read Studio</h2>
<ul>
  <li><b>Hover any channel</b> in the Channels panel, or any plot, to
      see a tooltip with what it measures and how to interpret it.</li>
  <li><b>Telemetry tab</b>: a workbook is a set of worksheets (the tabs
      along the top), each one a stack of cards: graphs, bar charts and
      X-Y plots. Click a card to make it the active one; the Channels
      panel then shows its channels, and ticking a channel there adds it
      to that card.</li>
  <li><b>X axis</b>: distance (recommended for comparing laps) or
      time (better for inspecting individual transients).</li>
  <li><b>Δt vs ref</b>: with two or more laps on a distance x-axis,
      the first row of a graph shows the cumulative time delta against
      the reference lap (the first one selected). Rising = losing time;
      falling = gaining.</li>
  <li><b>Friction circle / Load transfer</b> buttons in the Channels
      panel: one-click channel selections for the most common
      diagnostic views.</li>
  <li><b>Sectors tab</b>: splits the lap into sectors, marking the best
      time of each sector and the theoretical best lap.</li>
  <li><b>Dampers tab</b>: histogram of the damper speed of each wheel,
      split into low and high speed at {low_speed} mm/s unless you
      change it. A balanced car has well-filled low-speed lobes and
      brief, capped high-speed tails; if one wheel never fills the
      high-speed bars it is over-damped, if it only fills them it is
      under-damped.</li>
  <li><b>Stint tab</b>: one point per selected lap: lap times, fuel,
      tyre temperatures, loads, friction use, grip and damper work.</li>
  <li><b>Capture bar</b> (under the menus, always on show): its button
      starts and stops the recording (UDP for OutSim/OutGauge, TCP for
      InSim), which writes one CSV per lap into your workspace, and its
      light tells whether LFS is running and connected.</li>
  <li><b>Overlay tab</b>: enables individual overlay windows (delta
      bar, radar, g-meter, gear, RPM, speed, fuel, gaps, flags). Each
      one is a frameless, always-on-top window you can drag and resize
      on top of LFS.</li>
  <li><b>Race dashboard</b> panel: during a capture it shows your
      position, lap times and predicted lap, the gaps to the cars ahead
      and behind, the fuel left and the classification.</li>
</ul>
"""

_APP_GUIDE_ES = """
<h2>Cómo leer Studio</h2>
<ul>
  <li><b>Pasa el ratón por cualquier canal</b> del panel Canales, o por
      cualquier gráfica, para ver una ayuda emergente con lo que mide y
      cómo interpretarlo.</li>
  <li><b>Pestaña Telemetría</b>: un libro de trabajo es un conjunto de
      hojas (las pestañas de arriba), y cada hoja una pila de
      componentes: gráficas, barras y dispersiones XY. Haz clic en un
      componente para activarlo; el panel Canales muestra entonces sus
      canales, y marcar un canal allí lo añade a ese componente.</li>
  <li><b>Eje X</b>: distancia (recomendado para comparar vueltas) o
      tiempo (mejor para inspeccionar transitorios individuales).</li>
  <li><b>Δt frente a ref.</b>: con dos o más vueltas y eje X en
      distancia, la primera fila de una gráfica muestra la diferencia de
      tiempo acumulada con la vuelta de referencia (la primera
      seleccionada). Sube = se pierde tiempo; baja = se gana.</li>
  <li>Botones <b>Círculo de fricción / Transferencia de carga</b> del
      panel Canales: selecciones de canales de un clic para las vistas
      de diagnóstico más habituales.</li>
  <li><b>Pestaña Sectores</b>: divide la vuelta en sectores y marca el
      mejor tiempo de cada sector y la mejor vuelta teórica.</li>
  <li><b>Pestaña Amortiguadores</b>: histograma de la velocidad del
      amortiguador de cada rueda, separado en baja y alta velocidad en
      {low_speed} mm/s salvo que se cambie. Un coche equilibrado tiene
      lóbulos de baja velocidad bien llenos y colas cortas en alta
      velocidad; si una rueda nunca llena las barras de alta velocidad
      está sobreamortiguada, si solo llena esas está infraamortiguada.</li>
  <li><b>Pestaña Stint</b>: un punto por vuelta seleccionada: tiempos,
      combustible, temperaturas de neumáticos, cargas, uso de fricción,
      agarre y trabajo de amortiguadores.</li>
  <li><b>Barra de captura</b> (bajo los menús, siempre visible): su
      botón inicia y detiene la grabación (UDP para OutSim/OutGauge, TCP
      para InSim), que escribe un CSV por vuelta en el espacio de
      trabajo, y su luz indica si LFS está abierto y conectado.</li>
  <li><b>Pestaña Overlay</b>: activa los módulos del overlay uno a uno
      (barra de delta, radar, medidor de g, marcha, RPM, velocidad,
      combustible, diferencias, banderas). Cada uno es una ventana sin
      bordes, siempre visible, que se puede arrastrar y cambiar de
      tamaño sobre LFS.</li>
  <li><b>Panel de carrera</b>: durante una captura muestra la posición,
      los tiempos de vuelta y la vuelta estimada, las diferencias con
      los coches de delante y de detrás, el combustible restante y las
      posiciones.</li>
</ul>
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
      load, forces, slip, steer angle and tyre temperature.</li>
  <li><b>OutGauge</b> — the dashboard: speedometer, RPM, gear, pedal
      positions, fuel, turbo and the dashboard lights.</li>
  <li><b>InSim</b> — session events (lap and split times, pit stops,
      race control).</li>
</ul>
<p>Open Tools → Configure LFS… to copy the settings for your current ports.
With LFS closed, back up <code>cfg.txt</code> and replace the OutSim and
OutGauge lines. The example below uses the default ports.</p>
<pre>{cfg_snippet}</pre>
<p>Each time you start LFS, press T and enter <code>/insim {insim_port}</code>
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
      dirección y temperatura del neumático.</li>
  <li><b>OutGauge</b> — el salpicadero: velocímetro, RPM, marcha,
      posición de los pedales, combustible, turbo y los testigos.</li>
  <li><b>InSim</b> — eventos de sesión (tiempos de vuelta y parciales,
      paradas en boxes, dirección de carrera).</li>
</ul>
<p>En Herramientas → Configurar LFS… puedes copiar los ajustes de los puertos
que usas. Con LFS cerrado, haz una copia de <code>cfg.txt</code> y sustituye
las líneas de OutSim y OutGauge. Este ejemplo usa los puertos predeterminados.</p>
<pre>{cfg_snippet}</pre>
<p>Cada vez que abras LFS, pulsa T y escribe <code>/insim {insim_port}</code>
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
