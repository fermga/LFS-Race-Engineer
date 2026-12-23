"""The Observer tab: a page for somebody who watches, and where to find it.

During a session somebody beside the driver wants to follow what is
going on: who is where, the laps, the fastest lap, the flags, how the
driver is doing. The application serves that as a web page
(:mod:`lfs_telemetry.app.observer_server`) that a phone, a tablet or
another computer opens. This tab shows access, the address and a concise summary of fresh data.

Nothing is served until the user asks for it, and to this computer alone
unless the second box is ticked. Both choices are remembered. While the
page is served the tab feeds it from the live snapshot of the capture
(:func:`.live_data_source.shared_live_source`), whatever tab is on
screen.
"""

from __future__ import annotations

import logging
from html import escape
from typing import Any

from PySide6.QtCore import Qt, QTimer, QUrl
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ...app.observer_server import DEFAULT_PORT, ObserverServer, lan_addresses
from ...lfs_paths import settings as app_settings
from ...lfs_paths import settings_bool
from ...telemetry.observer_feed import GapWatch, PlaceWatch, observer_state, track_outline
from ..i18n import current_language, tr
from ..signals import SignalBus
from ..theme import (
    GRID_COLOR,
    LED_IDLE_COLOR,
    LED_OK_COLOR,
    LED_WAITING_COLOR,
    PANEL_COLOR,
    STATUS_ERROR_COLOR,
)
from ._format import format_clock_ms, format_lap_number, format_position, format_signed_delta_s
from ._tiles import TileRow
from .live_data_source import shared_live_source

LOG = logging.getLogger(__name__)

KEY_SERVE = "observer/serve"
KEY_LAN = "observer/lan"


def page_strings() -> dict[str, str]:
    """The texts of the page, in the language of the application."""
    return {
        "lang": current_language(),
        "title": tr("Live timing · LFS Race Engineer"),
        "h_board": tr("Classification"),
        "h_map": tr("Track"),
        "h_me": tr("Observed driver"),
        "h_pos": tr("Pos"),
        "h_driver": tr("Driver"),
        "h_lap": tr("Lap"),
        "h_gap": tr("Gap"),
        "h_int": tr("Interval"),
        "h_diff": tr("Diff."),
        "h_last": tr("Last"),
        "h_best": tr("Best"),
        "h_sector": tr("S{n}"),
        "h_pit": tr("Pits"),
        "in_pit": tr("in the pits"),
        "lap_down": tr("lap"),
        "laps_down": tr("laps"),
        "mode_race": tr("Race"),
        "mode_qualifying": tr("Qualifying"),
        "mode_practice": tr("Practice"),
        "lap_of": tr("Lap {lap} of {total}"),
        "fastest": tr("Fastest lap {time} · {who}"),
        "flag_green": tr("TRACK CLEAR"),
        "flag_yellow": tr("YELLOW FLAG"),
        "flag_finish": tr("CHEQUERED FLAG"),
        "live": tr("live"),
        "waiting": tr("Waiting for the session…"),
        "map_pending": tr("Waiting for track or car positions…"),
        "no_signal": tr("No signal from the application"),
        "me_ahead": tr("Ahead"),
        "me_behind": tr("Behind"),
        "me_leader": tr("Leader"),
        "me_gap_leader": tr("To leader {gap}"),
        "me_session_best": tr("Session best"),
        "me_gap_best": tr("To session best {gap}"),
        "me_fuel_margin": tr("Finish ≈ {margin} laps"),
        "me_trend": tr("Δ s / lap"),
        "me_gear": tr("Gear"),
        "me_speed": tr("Speed"),
        "me_speed_delta": tr("{change} vs ref."),
        "me_previous_best": tr("Previous best"),
        "me_best_laps": tr("Best laps"),
        "me_lap_gap": tr("Gap to own best (s)"),
        "me_last_sectors": tr("Last lap (s)"),
        "me_performance": tr("Performance"),
        "me_pace": tr("3-lap avg."),
        "me_tyres": tr("Tyres"),
        "me_air": tr("Air now °C"),
        "me_heat": tr("Δ at line °C"),
        "me_events": tr("Last lap"),
        "me_lock": tr("Lock-ups"),
        "me_spin": tr("Wheelspin"),
        "me_slide": tr("Lateral slide"),
        "me_rivals": tr("Rivals"),
        "me_strategy": tr("Strategy"),
        "me_burn": tr("Avg. / lap"),
        "me_range": tr("Range"),
        "me_delta": tr("This lap"),
        "me_delta_sub": tr("against the best"),
        "me_sectors": tr("Sectors of the last lap"),
        "me_fuel": tr("Fuel"),
        "me_pit": tr("IN THE PITS"),
        "me_blue": tr("BLUE FLAG"),
        "me_yellow": tr("STOPPED OR SLOW"),
        "me_finished": tr("FINISHED"),
        "lg_other": tr("Other cars"),
        "lg_ai_ahead": tr("AI ahead"),
        "lg_ai_behind": tr("AI behind"),
        "lg_lap_ahead": tr("Has lapped you"),
        "lg_lap_behind": tr("You have lapped"),
    }


def _race_gap(row: dict[str, Any]) -> str:
    """Keep lap deficits distinct from differences measured in seconds."""
    if row["pos"] == 1:
        return tr("Leader")
    down = row["laps_down"]
    if down > 0:
        unit = tr("lap") if down == 1 else tr("laps")
        gap = f"+{down} {unit}"
    elif row["gap_s"] is not None:
        gap = f"{row['gap_s']:+.1f} s"
    elif row["gap_ms"] is not None:
        gap = f"{format_signed_delta_s(row['gap_ms'] / 1000)} s"
    else:
        return ""
    return tr("To leader {gap}").format(gap=gap)


def _time_note(lap: int | None, reference: int | None, *, personal: bool) -> str:
    if not lap or not reference or lap < reference or reference <= 0:
        return ""
    if lap == reference:
        return tr("Personal best") if personal else tr("Session best")
    text = tr("{gap} s to PB") if personal else tr("{gap} s to fastest")
    return text.format(gap=format_signed_delta_s((lap - reference) / 1000))


class ObserverTab(QWidget):
    """Whether the page for whoever watches is served, and its address."""

    def __init__(self, runner: Any, signals: SignalBus, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._signals = signals
        self._source = shared_live_source(runner)
        self._server = ObserverServer()
        self._reset_watches()
        self._track: str | None = None
        self._last_state: dict[str, Any] | None = None

        self._shown_addresses: list[str] = []
        self._shown_summary: tuple[object, ...] | None = None

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        outer.addWidget(scroll)
        panel = QWidget()
        scroll.setWidget(panel)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        def card() -> QVBoxLayout:
            section = QFrame()
            section.setObjectName("observerCard")
            section.setStyleSheet(
                f"QFrame#observerCard {{background: {PANEL_COLOR}; border: 1px solid {GRID_COLOR}; border-radius: 6px;}}"
            )
            layout.addWidget(section)
            stack = QVBoxLayout(section)
            stack.setContentsMargins(16, 12, 16, 14)
            stack.setSpacing(10)
            return stack

        def heading(stack: QVBoxLayout, title: str) -> QLabel:
            line = QHBoxLayout()
            label = QLabel(title)
            label.setStyleSheet("font-weight: 600; font-size: 15px; color: #e5eff9;")
            line.addWidget(label)
            line.addStretch()
            indicator = QLabel()
            indicator.setWordWrap(True)
            indicator.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            line.addWidget(indicator)
            stack.addLayout(line)
            return indicator

        def caption(text: str) -> QLabel:
            label = QLabel(text)
            label.setWordWrap(True)
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setStyleSheet("color: #acbbcc;")
            return label

        title = QLabel(tr("Observer"))
        title.setStyleSheet("font-size: 20px; font-weight: 600; color: #eff5fb;")
        layout.addWidget(title)
        layout.addWidget(
            caption(
                tr(
                    "Follow the standings, map, flags and lap times in a browser. This page only displays data and sends nothing to LFS."
                )
            )
        )
        options = card()
        self._status = heading(options, tr("Browser access"))
        self._status.setTextFormat(Qt.TextFormat.RichText)
        self._serve = QCheckBox(tr("Enable observer page"))
        self._serve.setChecked(settings_bool(app_settings().value(KEY_SERVE, False), False))
        options.addWidget(self._serve)
        self._lan = QCheckBox(tr("Allow access from my local network"))
        self._lan.setChecked(settings_bool(app_settings().value(KEY_LAN, False), False))
        options.addWidget(self._lan)
        options.addWidget(
            caption(
                tr(
                    "Local network access lets any device on the same network open the page. Windows may ask for permission."
                )
            )
        )
        self._address = QLabel()
        self._address.setTextFormat(Qt.TextFormat.RichText)
        self._address.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        self._address.setOpenExternalLinks(True)
        self._address.setStyleSheet("font-size: 15px; font-weight: 600;")
        options.addWidget(self._address)
        self._note = caption("")
        options.addWidget(self._note)
        actions = QHBoxLayout()
        self._open = QPushButton(tr("Open in browser"))
        self._open.setStyleSheet("""
            QPushButton:enabled { color: #e5f4ff; background: #193956; border: 1px solid #58baff; }
            QPushButton:hover { background: #234f72; }
            QPushButton:disabled {color: #929eaa;}
        """)
        self._open.clicked.connect(self._open_page)
        actions.addWidget(self._open)
        self._copy = QPushButton(tr("Copy address"))
        self._copy.setStyleSheet("QPushButton:disabled {color: #929eaa;}")
        self._copy.clicked.connect(self._copy_address)
        actions.addWidget(self._copy)
        self._copied = caption(tr("Copied to clipboard."))
        self._copied.hide()
        actions.addWidget(self._copied)
        self._copy_timer = QTimer(self)
        self._copy_timer.setSingleShot(True)
        self._copy_timer.timeout.connect(self._copied.hide)
        actions.addStretch()
        options.addLayout(actions)

        preview = card()
        self._signal = heading(preview, tr("Session"))
        self._message = caption("")
        preview.addWidget(self._message)
        self._summary = TileRow()
        self._position = self._summary.add_tile(
            "position",
            tr("Position"),
            tr("The observed driver's position and the number of cars in the standings."),
        )
        self._lap = self._summary.add_tile(
            "lap",
            tr("Lap"),
            tr("The lap of the observed driver. The leader may be on a different lap."),
        )
        self._last = self._summary.add_tile(
            "last",
            tr("Last lap"),
            tr("Last lap and gap to this driver's best lap in this session."),
        )
        self._best = self._summary.add_tile(
            "best", tr("Best lap"), tr("Personal best and gap to the fastest lap of the session.")
        )
        preview.addWidget(self._summary)
        layout.addStretch(1)

        self._serve.toggled.connect(self._on_choice)
        self._lan.toggled.connect(self._on_choice)
        self._source.snapshot_changed.connect(self._on_snapshot)
        self._source.stale_changed.connect(self._on_stale)
        self._apply()

    # ------------------------------------------------------------------
    # What the tab says (read by the tests)
    # ------------------------------------------------------------------

    def is_serving(self) -> bool:
        return self._server.is_running()

    def addresses(self) -> list[str]:
        """Where the page is, this computer first; empty while it is not served."""
        port = self._server.port()
        if port is None:
            return []
        found = [f"http://127.0.0.1:{port}/"]
        if self._server.on_lan():
            found += [f"http://{address}:{port}/" for address in lan_addresses()]
        return found

    def status_text(self) -> str:
        return self._status.text()

    # ------------------------------------------------------------------

    def _on_choice(self, *_args) -> None:
        app_settings().setValue(KEY_SERVE, self._serve.isChecked())
        app_settings().setValue(KEY_LAN, self._lan.isChecked())
        self._apply()

    def _reset_watches(self) -> None:
        """Only compare positions and gaps within a continuous timing feed."""
        self._places = PlaceWatch()
        self._gaps = GapWatch()

    def _apply(self) -> None:
        """Start or stop serving as the two boxes say, and say what came of it."""
        problem = ""
        if self._serve.isChecked():
            try:
                self._server.start(DEFAULT_PORT, lan=self._lan.isChecked())
            except OSError as exc:
                LOG.warning("the observer page cannot be served on port %d: %s", DEFAULT_PORT, exc)
                try:
                    self._server.start(0, lan=self._lan.isChecked())  # any free port
                except OSError as again:
                    problem = str(again)
            if self._server.is_running():
                self._server.set_strings(page_strings())
                self._source.add_viewer(self)  # keep the live file read while we serve
                if self._source.snapshot:
                    self._on_snapshot(self._source.snapshot)
                elif self._last_state:
                    self._on_stale(True)
            else:
                self._source.remove_viewer(self)
        else:
            self._server.stop()
            self._reset_watches()
            self._source.remove_viewer(self)
            self._last_state = None
            self._track = None
            self._server.set_track(None)
            self._server.set_state(observer_state({}))
        self._lan.setEnabled(self._serve.isChecked())
        self._show_status(problem)
        self._show_session()

    def _show_status(self, problem: str = "") -> None:
        addresses = self.addresses()
        self._open.setEnabled(bool(addresses))
        if problem:
            colour, text = STATUS_ERROR_COLOR, tr("Not available: {error}").format(error=problem)
        elif addresses:
            colour, text = LED_OK_COLOR, tr("Available")
        else:
            colour, text = LED_IDLE_COLOR, tr("Not served")
        self._status.setText(f'<span style="color: {colour};">●</span>&nbsp;{escape(text)}')
        # The address somebody else types is the one of the network, when there is one.
        shown = addresses[1:] or addresses
        self._shown_addresses = shown
        self._address.setText(
            "<br>".join(f'<a style="color: #82ceff;" href="{url}">{url}</a>' for url in shown)
        )
        self._address.setVisible(bool(shown))
        self._copy.setEnabled(bool(shown))
        self._copy.setText(tr("Copy addresses") if len(shown) > 1 else tr("Copy address"))
        self._copied.hide()
        self._note.setVisible(bool(shown))
        if not addresses:
            self._note.setText("")
        elif self._server.on_lan() and len(addresses) == 1:
            self._note.setText(
                tr("No local network address found. The address above works on this computer.")
            )
        elif self._server.on_lan():
            self._note.setText(
                tr(
                    "Open that address on a device connected to the same network. On this "
                    "computer, {local} works too."
                ).format(local=addresses[0])
            )
        else:
            self._note.setText(tr("It opens on this computer only."))

    def _copy_address(self) -> None:
        if self._shown_addresses:
            QGuiApplication.clipboard().setText("\n".join(self._shown_addresses))
            self._copied.show()
            self._copy_timer.start(1800)

    def _show_session(self) -> None:
        """Distinguish a reachable page from fresh telemetry on that page."""
        if not self.isVisible():
            return
        state = self._last_state
        row: dict[str, Any] = {}
        session = state["session"] if state else {}
        fastest = state.get("fastest") if state else None
        if not self.is_serving():
            colour, status = LED_IDLE_COLOR, tr("Inactive")
            message = tr("Enable the page to follow the session in a browser.")
        elif not state or not state["rows"]:
            colour, status = LED_WAITING_COLOR, tr("Waiting for the session…")
            message = tr("Start a capture to see live timing. You can use overlay-only mode.")
        elif not state["live"]:
            colour, status = LED_WAITING_COLOR, tr("Data paused")
            message = tr("The browser is showing the last update. Waiting for fresh data.")
        else:
            colour, status = LED_OK_COLOR, tr("live")
            me = state.get("me")
            if me:
                row = state["rows"][me["row"]]
            mode = {"race": tr("Race"), "qualifying": tr("Qualifying"), "practice": tr("Practice")}
            record = (
                tr("Fastest lap {time} · {who}").format(
                    time=format_clock_ms(fastest["ms"]), who=fastest["name"]
                )
                if fastest
                else ""
            )
            message = "   ·   ".join(
                str(part)
                for part in (
                    session.get("track"),
                    mode.get(session["mode"]),
                    row.get("name"),
                    record,
                )
                if part
            )
        signature = (
            status,
            message,
            row.get("pos"),
            row.get("lap"),
            row.get("last_ms"),
            row.get("best_ms"),
            row.get("gap_s"),
            row.get("gap_ms"),
            row.get("laps_down"),
            row.get("pit"),
            row.get("finished"),
            session.get("cars"),
            session.get("leader_lap"),
            session.get("laps_total"),
        )
        if signature == self._shown_summary:
            return
        self._shown_summary = signature
        self._signal.setText(f'<span style="color: {colour};">●</span>&nbsp;{status}')
        self._message.setText(message)
        self._summary.setVisible(bool(row))
        if row and state:
            race = session["mode"] == "race"
            self._position.set_value(
                format_position(row["pos"], session["cars"]), _race_gap(row) if race else ""
            )
            note = ""
            if row["finished"]:
                note = tr("FINISHED")
            elif row["pit"]:
                note = tr("IN THE PITS")
            elif race and session["leader_lap"]:
                total = session["laps_total"]
                distance = f"/{total}" if total and total > 0 else ""
                note = f"{tr('Leader')} · {session['leader_lap']}{distance}"
            self._lap.set_value(format_lap_number(row["lap"]), note)
            self._last.set_value(
                format_clock_ms(row["last_ms"]),
                _time_note(row["last_ms"], row["best_ms"], personal=True),
            )
            self._best.set_value(
                format_clock_ms(row["best_ms"]),
                _time_note(row["best_ms"], fastest["ms"] if fastest else None, personal=False),
            )
        else:
            self._summary.clear_values()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._show_session()

    def _open_page(self) -> None:
        addresses = self.addresses()
        if addresses:
            QDesktopServices.openUrl(QUrl(addresses[0]))

    def _on_snapshot(self, snap: object) -> None:
        # An empty snapshot is the reader saying the data stopped: the page
        # keeps the last picture (see ``_on_stale``), it is not wiped.
        if not self._server.is_running() or not isinstance(snap, dict) or not snap:
            return
        try:
            state = observer_state(snap, self._places.update(snap), self._gaps.update(snap))
            track = snap.get("track")
            if track != self._track:
                self._track = str(track) if track else None
                self._server.set_track(track_outline(self._track))
        except Exception:
            LOG.exception("the observer page could not be brought up to date")
            return
        self._last_state = state
        self._server.set_state(state)
        self._show_session()

    def _on_stale(self, stale: bool) -> None:
        """The data stopped: the page keeps the last picture and says it is not live."""
        if stale and self._last_state is not None and self._server.is_running():
            self._reset_watches()
            rows = [{**row, "move": 0} for row in self._last_state["rows"]]
            self._last_state = {**self._last_state, "live": False, "rows": rows}
            if me := self._last_state.get("me"):
                paused = {**me, "fuel_margin_laps": None, "speed_delta_kmh": None}
                for side in GapWatch.SIDES:
                    if me[side]:
                        paused[side] = {**me[side], "trend_s": None}
                self._last_state["me"] = paused
            self._server.set_state(self._last_state)
            self._show_session()

    def shutdown(self) -> None:
        """Stop the server and its thread (the window is closing)."""
        self._server.stop()
        self._source.remove_viewer(self)


__all__ = ["KEY_LAN", "KEY_SERVE", "ObserverTab", "page_strings"]
