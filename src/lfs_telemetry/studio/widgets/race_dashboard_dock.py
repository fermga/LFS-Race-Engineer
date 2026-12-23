"""Live race dashboard dock — at-a-glance race state inside the Studio.

Mirrors the most important fields published to ``live.json`` by the
capture CLI (see :mod:`lfs_telemetry.telemetry.live_publisher`) but
keeps everything inside a single non-floating dock so the user does
not have to enable individual floating overlay windows just to see
position / gaps / fuel / predicted lap.

The dock reads the same :class:`LiveDataSource` as the overlay modules
of :class:`LiveTab` (:func:`shared_live_source`: one reader per capture
runner), and only while it can be seen: hidden, or behind another dock
tab, it neither keeps the file being read nor updates its labels, and it
catches up with the current snapshot when it comes back.
"""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import QRectF, Qt, QTimer
from PySide6.QtGui import QFontMetricsF, QPainter, QPaintEvent
from PySide6.QtWidgets import (
    QDockWidget,
    QFrame,
    QGridLayout,
    QGroupBox,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ...app.capture_runner import CaptureRunner
from ..i18n import tr, tr_noop
from ..signals import SignalBus
from ..theme import MUTED_COLOR, OVERLAY_BAD, OVERLAY_CAUTION, OVERLAY_GOOD, TEXT_COLOR
from ._driver_name import NameRuns, draw_name, name_runs
from ._format import (
    LEVEL_CRITICAL,
    LEVEL_LOW,
    NO_VALUE,
    delta_gain,
    format_clock_ms,
    format_delta_ms,
    format_fuel_laps,
    format_fuel_margin,
    format_fuel_pct,
    format_gap_meters,
    format_gap_seconds,
    format_gear,
    format_lap_number,
    format_position,
    format_speed_kmh,
    fuel_laps_level,
    fuel_pct_level,
    with_unit,
)
from .live_data_source import (
    LiveDataSource,
    shared_live_source,
    snapshot_car_count,
    snapshot_fuel_margin,
    snapshot_observed_lap,
)

# The colours of the overlay, which shows the same data: green for good,
# yellow for caution, red for bad, in both.
_GOOD = OVERLAY_GOOD.name()
_WARN = OVERLAY_CAUTION.name()
_BAD = OVERLAY_BAD.name()
_NEUTRAL = TEXT_COLOR
_NAME_WIDTH = 14


class _StandingsLabel(QLabel):
    """Keep the original plain-text table and colour only its driver cells."""

    def __init__(self, parent: QWidget) -> None:
        super().__init__(parent)
        self._names: dict[int, NameRuns] = {}

    def set_table(self, text: str, names: dict[int, NameRuns] | None = None) -> None:
        self.setText(text)
        names = names or {}
        if self._names != names:
            self._names = names
            self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        if not self._names:
            super().paintEvent(event)
            return
        font = self.font()
        metrics = QFontMetricsF(font)
        box = QRectF(self.contentsRect())
        # QLabel's default inset for a framed, top-left aligned label.
        if self.indent() < 0 and self.frameWidth():
            inset = self.fontMetrics().horizontalAdvance("x") // 2
            box.adjust(inset, inset, 0, 0)
        box.setHeight(metrics.height())
        colour = self.palette().windowText().color()
        with QPainter(self) as p:
            p.setPen(colour)
            for index, line in enumerate(self.text().split("\n")):
                if runs := self._names.get(index):
                    # The marker, position and space occupy the first four columns.
                    prefix = line[:4]
                    name = line[4 : 4 + _NAME_WIDTH].rstrip()
                    line = prefix + " " * _NAME_WIDTH + line[4 + _NAME_WIDTH :]
                    cell = box.translated(metrics.horizontalAdvance(prefix), 0)
                    cell.setWidth(metrics.horizontalAdvance(" " * _NAME_WIDTH))
                    draw_name(p, cell, name, runs, font, colour)
                p.drawText(box, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter, line)
                box.translate(0, metrics.lineSpacing())


def _no_data_text() -> str:
    """Context strip while there is no live data (never arrived, or stopped)."""
    return tr("No live data. Waiting for the capture\u2026")


# Colour of the session chip in the context strip, by ``session_mode``.
_SESSION_COLOURS = {tr_noop("race"): _GOOD, tr_noop("qualifying"): _WARN}


def _fmt_lap_ms(ms: int | None) -> str:
    """Lap time as the overlay shows it (``M:SS.mmm``, dashed when missing)."""
    return format_clock_ms(ms if ms else None)


def _fmt_delta_ms(ms: int | None) -> tuple[str, str]:
    """The delta to the best lap as the overlay shows it, and its colour."""
    gain = delta_gain(ms)
    colour = _NEUTRAL if gain is None else (_GOOD if gain else _BAD)
    return format_delta_ms(ms), colour


def _fmt_gap(seconds: object, metres: float | None) -> str:
    """A gap as the overlay shows it: the seconds, and the metres after them."""
    time = with_unit(format_gap_seconds(seconds), "s")
    distance = format_gap_meters(metres)
    if time == NO_VALUE:
        return distance
    return time if distance == NO_VALUE else f"{time} \u00b7 {distance}"


def _level_colour(level: str | None) -> str:
    """Dashboard colour of a ``_format`` fuel level: as in the overlay.

    Yellow when it is low and red when it is critical; a level that is
    fine is not news, and has no colour.
    """
    if level == LEVEL_CRITICAL:
        return _BAD
    if level == LEVEL_LOW:
        return _WARN
    return _NEUTRAL


class _BigValue(QFrame):
    """A title + large-value label pair, styled as a small card."""

    def __init__(
        self,
        title: str,
        parent: QWidget | None = None,
        *,
        size_pt: int = 22,
    ) -> None:
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self.setSizePolicy(
            QSizePolicy.Policy.Expanding,
            QSizePolicy.Policy.Preferred,
        )
        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 4, 6, 4)
        lay.setSpacing(0)
        self._title = QLabel(title, self)
        self._title.setStyleSheet(f"color:{MUTED_COLOR}; font-size: 8pt;")
        self._value = QLabel(NO_VALUE, self)
        self._size_pt = size_pt
        self._colour = TEXT_COLOR
        self._value.setStyleSheet(self._style(TEXT_COLOR))
        self._value.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(self._title)
        lay.addWidget(self._value)

    def _style(self, colour: str) -> str:
        return f"color:{colour}; font-size:{self._size_pt}pt; font-weight:600;"

    def set_value(self, text: str, colour: str | None = None) -> None:
        self._value.setText(text)
        # A style sheet is re-parsed and the label re-polished every time
        # it is set, also when it is the same: only on a real change.
        # (The size comes from the constructor: read back from the label
        # it was the default size until the label had been polished.)
        if colour is not None and colour != self._colour:
            self._colour = colour
            self._value.setStyleSheet(self._style(colour))

    def set_title(self, title: str) -> None:
        self._title.setText(title)


class RaceDashboardDock(QWidget):
    """At-a-glance race dashboard reading live.json."""

    def __init__(
        self,
        runner: CaptureRunner,
        signals: SignalBus,
        parent: QWidget | None = None,
        *,
        source: LiveDataSource | None = None,
    ) -> None:
        super().__init__(parent)
        self._runner = runner
        self._signals = signals

        self._source = source if source is not None else shared_live_source(runner)
        # Seen = shown (between showEvent and hideEvent) and, when inside
        # a dock, not behind another dock tab. Qt does not hide a dock
        # that is tabbed behind another one, it moves it off screen, so
        # the dock's own ``visibilityChanged`` is the only way to know.
        self._shown = False
        self._dock_visible = True
        self._watching = False
        self._watched_dock: QDockWidget | None = None

        # ----- Widgets -------------------------------------------------
        self._w_position = _BigValue(tr("Position"), self, size_pt=28)
        self._w_lap = _BigValue(tr("Lap"), self, size_pt=20)
        self._w_current = _BigValue(tr("Current lap"), self, size_pt=22)
        self._w_last = _BigValue(tr("Last lap"), self, size_pt=20)
        self._w_best = _BigValue(tr("Best lap"), self, size_pt=20)
        self._w_predicted = _BigValue(tr("Predicted"), self, size_pt=20)
        self._w_delta = _BigValue(tr("\u0394 vs best"), self, size_pt=22)
        self._w_spb = _BigValue(tr("SPB"), self, size_pt=18)
        self._w_avg = _BigValue(tr("Avg (stint)"), self, size_pt=18)
        # Rotation mode for the Avg card: cycles stint→clean→total
        # every ~5 s, mirroring D&M's average_auto_interval. The
        # initial mode is the most useful one for race pace.
        self._avg_modes: tuple[str, ...] = (
            tr_noop("stint"),
            tr_noop("clean"),
            tr_noop("total"),
        )
        self._avg_idx: int = 0
        self._avg_timer = QTimer(self)
        self._avg_timer.setInterval(5000)
        self._avg_timer.timeout.connect(self._rotate_avg_mode)
        self._last_avg_snap: dict[str, int | None] = {
            "stint": None,
            "clean": None,
            "total": None,
        }
        self._w_gap_ahead = _BigValue(tr("Gap ahead"), self, size_pt=20)
        self._w_gap_behind = _BigValue(tr("Gap behind"), self, size_pt=20)
        self._w_fuel_pct = _BigValue(tr("Fuel"), self, size_pt=20)
        self._w_fuel_laps = _BigValue(
            tr("Fuel laps left"),
            self,
            size_pt=20,
        )
        self._w_speed = _BigValue(tr("Speed"), self, size_pt=20)
        self._w_gear = _BigValue(tr("Gear"), self, size_pt=28)

        self._standings_table = _StandingsLabel(self)
        self._standings_table.setTextFormat(Qt.TextFormat.PlainText)
        self._standings_table.setWordWrap(False)
        self._standings_table.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self._standings_table.setStyleSheet(
            f"color:{TEXT_COLOR};"
            "font-family: Consolas, 'Courier New', monospace;"
            "font-size: 10pt;"
            "padding: 4px 6px;"
        )

        # Group: timing
        timing = QGroupBox(tr("Timing"), self)
        gt = QGridLayout(timing)
        gt.setSpacing(4)
        gt.addWidget(self._w_position, 0, 0)
        gt.addWidget(self._w_lap, 0, 1)
        gt.addWidget(self._w_delta, 0, 2)
        gt.addWidget(self._w_current, 1, 0)
        gt.addWidget(self._w_last, 1, 1)
        gt.addWidget(self._w_best, 1, 2)
        gt.addWidget(self._w_predicted, 2, 0)
        gt.addWidget(self._w_spb, 2, 1)
        gt.addWidget(self._w_avg, 2, 2)

        # Group: gaps
        gaps = QGroupBox(tr("Gaps to rivals"), self)
        gg = QGridLayout(gaps)
        gg.setSpacing(4)
        gg.addWidget(self._w_gap_ahead, 0, 0)
        gg.addWidget(self._w_gap_behind, 0, 1)

        # Group: fuel + drive
        fuel = QGroupBox(tr("Fuel / Drive"), self)
        gf = QGridLayout(fuel)
        gf.setSpacing(4)
        gf.addWidget(self._w_fuel_pct, 0, 0)
        gf.addWidget(self._w_fuel_laps, 0, 1)
        gf.addWidget(self._w_speed, 1, 0)
        gf.addWidget(self._w_gear, 1, 1)

        standings = QGroupBox(tr("Race classification"), self)
        self._standings_group = standings
        gs = QVBoxLayout(standings)
        gs.setContentsMargins(4, 4, 4, 4)
        gs.addWidget(self._standings_table)

        # Context strip (track, weather, race status, capture state)
        self._context = QLabel(_no_data_text(), self)
        self._context.setWordWrap(True)
        self._context.setStyleSheet(f"color:{MUTED_COLOR}; padding:4px 6px;")
        self._context.setTextFormat(Qt.TextFormat.RichText)

        # ----- Layout --------------------------------------------------
        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(6)
        lay.addWidget(self._context)
        lay.addWidget(timing)
        lay.addWidget(gaps)
        lay.addWidget(fuel)
        lay.addWidget(standings)
        lay.addStretch(1)

        # ----- Wiring --------------------------------------------------
        # The source sends an empty snapshot when its data stop being
        # live (capture stopped or paused, file gone): that is what
        # empties the tiles, not a single failed read of the file.
        self._source.snapshot_changed.connect(self._on_source_snapshot)
        self._watch_dock()

    # ------------------------------------------------------------------
    # Watching the source only while the dashboard can be seen
    # ------------------------------------------------------------------

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._shown = True
        self._watch_dock()
        self._update_watching()

    def hideEvent(self, event) -> None:
        # Also sent when the main window is minimised.
        self._shown = False
        self._update_watching()
        super().hideEvent(event)

    def _watch_dock(self) -> None:
        """Follow the tab state of the dock this widget sits in, if any."""
        dock = self.parentWidget()
        while dock is not None and not isinstance(dock, QDockWidget):
            dock = dock.parentWidget()
        if dock is self._watched_dock:
            return
        if self._watched_dock is not None:
            self._watched_dock.visibilityChanged.disconnect(self._on_dock_visibility)
        self._watched_dock = dock
        self._dock_visible = True
        if dock is not None:
            dock.visibilityChanged.connect(self._on_dock_visibility)

    def _on_dock_visibility(self, visible: bool) -> None:
        self._dock_visible = bool(visible)
        self._update_watching()

    def _update_watching(self) -> None:
        watching = self._shown and self._dock_visible
        if watching == self._watching:
            return
        self._watching = watching
        if watching:
            self._source.add_viewer(self)
            self._avg_timer.start()
            # Catch up: what the source holds now, not what was on the
            # labels when the dashboard was last seen.
            self._on_snapshot(self._source.snapshot)
        else:
            self._avg_timer.stop()
            self._source.remove_viewer(self)

    def _on_source_snapshot(self, snap: dict[str, Any]) -> None:
        if self._watching:
            self._on_snapshot(snap)

    def _rotate_avg_mode(self) -> None:
        self._avg_idx = (self._avg_idx + 1) % len(self._avg_modes)
        self._refresh_avg_card()

    def _refresh_avg_card(self) -> None:
        mode = self._avg_modes[self._avg_idx]
        self._w_avg.set_title(
            tr("Avg ({mode})").format(mode=tr(mode)),
        )
        self._w_avg.set_value(_fmt_lap_ms(self._last_avg_snap.get(mode)))

    def _reset_values(self) -> None:
        """The "no data" state: every tile a dash, nothing left from before."""
        self._context.setText(_no_data_text())
        # The average card rotates on a timer: it must not bring an old
        # average back.
        self._last_avg_snap = {"stint": None, "clean": None, "total": None}
        for w in (
            self._w_position,
            self._w_lap,
            self._w_current,
            self._w_last,
            self._w_best,
            self._w_predicted,
            self._w_delta,
            self._w_spb,
            self._w_avg,
            self._w_gap_ahead,
            self._w_gap_behind,
            self._w_fuel_pct,
            self._w_fuel_laps,
            self._w_speed,
            self._w_gear,
        ):
            w.set_value(NO_VALUE, _NEUTRAL)
        self._standings_table.set_table(tr("No classification data yet."))

    def _set_standings(self, snap: dict[str, Any]) -> None:
        mode = str(snap.get("session_mode") or "practice")
        if mode == "race":
            self._standings_group.setTitle(tr("Race classification"))
        elif mode == "qualifying":
            self._standings_group.setTitle(tr("Qualifying leaderboard"))
        else:
            self._standings_group.setTitle(tr("Session leaderboard"))

        standings = snap.get("standings")
        if not isinstance(standings, list) or not standings:
            self._standings_table.set_table(tr("No classification data yet."))
            return
        head = "{pos:>3} {drv:<14} {lap:>3} {lst:>10} {bst:>10}".format(
            pos=tr("Pos"),
            drv=tr("Driver"),
            lap=tr("Lap"),
            lst=tr("Last"),
            bst=tr("Best"),
        )
        lines: list[str] = [head]
        names: dict[int, NameRuns] = {}
        max_rows = 10
        for row in standings[:max_rows]:
            if not isinstance(row, dict):
                continue
            pos = format_position(row.get("pos"), prefix="")
            name = str(row.get("name") or "?")
            lap = format_lap_number(row.get("lap"))
            last = _fmt_lap_ms(row.get("last_lap_ms"))
            best = _fmt_lap_ms(row.get("best_lap_ms"))
            mark = ">" if bool(row.get("view")) else " "
            if runs := name_runs(row):
                names[len(lines)] = runs
            lines.append(
                f"{mark}{pos:>2} {name[:_NAME_WIDTH]:<{_NAME_WIDTH}} {lap:>3} {last:>10} {best:>10}"
            )
        self._standings_table.set_table("\n".join(lines), names)

    # ------------------------------------------------------------------
    # Snapshot handler
    # ------------------------------------------------------------------

    @staticmethod
    def _gap_to_nearest(
        snap: dict[str, Any],
        *,
        ahead: bool,
    ) -> float | None:
        """Return nearest rival gap in metres from the published
        traffic snapshot.

        ``live_publisher`` already computes robust ahead/behind gaps
        from race-position and spatial fallbacks. Reusing those values
        keeps the dock coherent with the capture-side telemetry logic.
        """
        traffic = snap.get("traffic")
        if isinstance(traffic, dict):
            key = "ahead_gap_m" if ahead else "behind_gap_m"
            raw = traffic.get(key)
            if raw is not None:
                try:
                    value = float(raw)
                except (TypeError, ValueError):
                    value = None
                if value is not None and value >= 0.0:
                    return value
        return None

    def _on_snapshot(self, snap: dict[str, Any]) -> None:
        if not snap:
            self._reset_values()
            return

        # ----- Context strip ------------------------------------------
        track = snap.get("track") or "?"
        weather = snap.get("weather")
        armed = bool(snap.get("armed"))
        samples = int(snap.get("samples") or 0)
        bits: list[str] = [f"<b>{track}</b>"]
        # The kind of session comes from ``session_mode`` (the producer
        # derives it from InSim ``RaceInProg``: 0 none, 1 race, 2
        # qualifying). A race is green, qualifying amber.
        mode = str(snap.get("session_mode") or tr_noop("practice"))
        mode_colour = _SESSION_COLOURS.get(mode)
        if mode_colour is None:
            bits.append(tr(mode))
        else:
            bits.append(f"<span style='color:{mode_colour}'>{tr(mode)}</span>")
        if weather:
            bits.append(tr("weather {value}").format(value=weather))
        bits.append(
            tr("capture {state} \u00b7 {n} samples").format(
                state=tr("ARMED") if armed else tr("off"),
                n=samples,
            )
        )
        self._context.setText(" \u00b7 ".join(bits))

        # ----- Position / lap -----------------------------------------
        pos = snap.get("view_position")
        self._w_position.set_value(
            format_position(pos, snapshot_car_count(snap)),
            _GOOD if pos == 1 else _NEUTRAL,
        )
        # The lap of the observed car's own row: the tile and the
        # classification below always show the same number.
        self._w_lap.set_value(format_lap_number(snapshot_observed_lap(snap)))

        # ----- Timing -------------------------------------------------
        self._w_current.set_value(_fmt_lap_ms(snap.get("current_lap_ms")))
        self._w_last.set_value(_fmt_lap_ms(snap.get("last_lap_ms")))
        self._w_best.set_value(_fmt_lap_ms(snap.get("best_lap_ms")), _GOOD)
        self._w_predicted.set_value(_fmt_lap_ms(snap.get("predicted_lap_ms")))
        self._w_spb.set_value(_fmt_lap_ms(snap.get("spb_ms")))

        averages = snap.get("lap_averages_ms") or {}
        self._last_avg_snap = {
            "stint": averages.get("stint"),
            "clean": averages.get("clean"),
            "total": averages.get("total"),
        }
        self._refresh_avg_card()

        delta_txt, delta_col = _fmt_delta_ms(snap.get("delta_vs_best_ms"))
        self._w_delta.set_value(delta_txt, delta_col)

        # ----- Gaps ---------------------------------------------------
        traffic = snap.get("traffic")
        gaps_s = traffic if isinstance(traffic, dict) else {}
        gap_a = self._gap_to_nearest(snap, ahead=True)
        gap_b = self._gap_to_nearest(snap, ahead=False)
        self._w_gap_ahead.set_value(_fmt_gap(gaps_s.get("ahead_gap_s"), gap_a))
        self._w_gap_behind.set_value(_fmt_gap(gaps_s.get("behind_gap_s"), gap_b))

        # ----- Classification -----------------------------------------
        self._set_standings(snap)

        # ----- Fuel / drive -------------------------------------------
        fpct = snap.get("view_fuel_pct")
        self._w_fuel_pct.set_value(
            with_unit(format_fuel_pct(fpct), "%"), _level_colour(fuel_pct_level(fpct))
        )
        flaps = snap.get("fuel_laps_remaining")
        margin = snapshot_fuel_margin(snap)
        over = format_fuel_margin(margin)
        self._w_fuel_laps.set_value(
            f"{format_fuel_laps(flaps)} ({over})" if over else format_fuel_laps(flaps),
            _level_colour(fuel_laps_level(flaps, margin)),
        )

        self._w_speed.set_value(with_unit(format_speed_kmh(snap.get("view_speed_kmh")), "km/h"))
        self._w_gear.set_value(format_gear(snap.get("view_gear")))

    # ------------------------------------------------------------------
    # Cleanup
    # ------------------------------------------------------------------

    def shutdown(self) -> None:
        """Stop the timer and leave the shared reader of ``live.json``.

        The main window calls this when it closes: the content of a dock
        is a child widget and never receives a close event of its own.
        The reader stops polling when its last viewer has gone. Safe to
        call more than once.
        """
        self._avg_timer.stop()
        self._shown = False
        self._watching = False
        self._source.remove_viewer(self)

    def closeEvent(self, event) -> None:
        self.shutdown()
        super().closeEvent(event)


__all__ = ["RaceDashboardDock"]
