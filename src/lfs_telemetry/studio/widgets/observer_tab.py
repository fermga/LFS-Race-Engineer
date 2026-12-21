"""The Observer tab: a page for somebody who watches, and where to find it.

During a session somebody beside the driver wants to follow what is
going on: who is where, the laps, the fastest lap, the flags, how the
driver is doing. The application serves that as a web page
(:mod:`lfs_telemetry.app.observer_server`) that a phone, a tablet or
another computer opens. This tab is only the switch and the address: it
says whether the page is being served and where to go.

Nothing is served until the user asks for it, and to this computer alone
unless the second box is ticked. Both choices are remembered. While the
page is served the tab feeds it from the live snapshot of the capture
(:func:`.live_data_source.shared_live_source`), whatever tab is on
screen.
"""

from __future__ import annotations

import logging
from typing import Any

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QCheckBox, QLabel, QPushButton, QVBoxLayout, QWidget

from ...app.observer_server import DEFAULT_PORT, ObserverServer, lan_addresses
from ...lfs_paths import settings as app_settings
from ...lfs_paths import settings_bool
from ...telemetry.observer_feed import GapWatch, PlaceWatch, observer_state, track_outline
from ..i18n import current_language, tr
from ..signals import SignalBus
from ..theme import LED_IDLE_COLOR, LED_OK_COLOR, SECONDARY_TEXT_COLOR, STATUS_ERROR_COLOR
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
        "no_signal": tr("No signal from the application"),
        "me_ahead": tr("Ahead"),
        "me_behind": tr("Behind"),
        "me_trend": tr("{change} s a lap"),
        "me_gear": tr("Gear"),
        "me_speed": tr("Speed"),
        "me_revs": tr("Revs"),
        "me_throttle": tr("Throttle"),
        "me_brake": tr("Brake"),
        "me_delta": tr("This lap"),
        "me_delta_sub": tr("against the best"),
        "me_sectors": tr("Sectors of the last lap"),
        "me_fuel": tr("Fuel"),
        "me_pit": tr("IN THE PITS"),
        "me_blue": tr("BLUE FLAG"),
        "me_yellow": tr("STOPPED OR SLOW"),
        "me_finished": tr("FINISHED"),
        "lg_me": tr("observed driver"),
        "lg_blue": tr("blue flag: a car that laps it is behind"),
        "lg_yellow": tr("yellow flag: slow or stopped car"),
        "lg_fastest": tr("fastest lap"),
    }


class ObserverTab(QWidget):
    """Whether the page for whoever watches is served, and its address."""

    def __init__(self, runner: Any, signals: SignalBus, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._signals = signals
        self._source = shared_live_source(runner)
        self._server = ObserverServer()
        self._places = PlaceWatch()
        self._gaps = GapWatch()
        self._track: str | None = None
        self._last_state: dict[str, Any] | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(10)

        intro = QLabel(
            tr(
                "A page for somebody who follows the session beside you: the "
                "classification, the cars on the track, the flags, the fastest lap and "
                "how you are doing. It opens in the browser of a phone, a tablet or "
                "another computer, and only shows: it sends nothing to LFS."
            ),
            self,
        )
        intro.setWordWrap(True)
        layout.addWidget(intro)

        self._serve = QCheckBox(tr("Serve the observer page"), self)
        self._serve.setChecked(settings_bool(app_settings().value(KEY_SERVE, False), False))
        layout.addWidget(self._serve)
        self._lan = QCheckBox(tr("Let other devices on my network open it"), self)
        self._lan.setToolTip(
            tr(
                "Without this the page opens on this computer only. With it, any device "
                "connected to the same network can open it; Windows may ask once for "
                "permission."
            )
        )
        self._lan.setChecked(settings_bool(app_settings().value(KEY_LAN, False), False))
        layout.addWidget(self._lan)

        self._status = QLabel("", self)
        self._status.setTextFormat(Qt.TextFormat.RichText)
        layout.addWidget(self._status)
        self._address = QLabel("", self)
        self._address.setTextFormat(Qt.TextFormat.RichText)
        self._address.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
        self._address.setOpenExternalLinks(True)
        self._address.setStyleSheet("font-size: 14pt;")
        layout.addWidget(self._address)
        self._open = QPushButton(tr("Open it in the browser"), self)
        self._open.clicked.connect(self._open_page)
        layout.addWidget(self._open, 0, Qt.AlignmentFlag.AlignLeft)
        self._note = QLabel("", self)
        self._note.setWordWrap(True)
        self._note.setStyleSheet(f"color: {SECONDARY_TEXT_COLOR};")
        layout.addWidget(self._note)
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
                self._on_snapshot(self._source.snapshot)
        else:
            self._server.stop()
            self._source.remove_viewer(self)
        self._lan.setEnabled(self._serve.isChecked())
        self._show_status(problem)

    def _show_status(self, problem: str = "") -> None:
        addresses = self.addresses()
        self._open.setEnabled(bool(addresses))
        if problem:
            colour, text = STATUS_ERROR_COLOR, tr("Not available: {error}").format(error=problem)
        elif addresses:
            colour, text = LED_OK_COLOR, tr("Available")
        else:
            colour, text = LED_IDLE_COLOR, tr("Not served")
        self._status.setText(f'<span style="color: {colour};">●</span>&nbsp;{text}')
        # The address somebody else types is the one of the network, when there is one.
        shown = addresses[1:] or addresses
        self._address.setText("<br>".join(f'<a href="{url}">{url}</a>' for url in shown))
        if not addresses:
            self._note.setText("")
        elif self._server.on_lan():
            self._note.setText(
                tr(
                    "Open that address on a device connected to the same network. On this "
                    "computer, {local} works too."
                ).format(local=addresses[0])
            )
        else:
            self._note.setText(tr("It opens on this computer only."))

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

    def _on_stale(self, stale: bool) -> None:
        """The data stopped: the page keeps the last picture and says it is not live."""
        if stale and self._last_state is not None and self._server.is_running():
            self._server.set_state({**self._last_state, "live": False})

    def shutdown(self) -> None:
        """Stop the server and its thread (the window is closing)."""
        self._server.stop()
        self._source.remove_viewer(self)


__all__ = ["KEY_LAN", "KEY_SERVE", "ObserverTab", "page_strings"]
