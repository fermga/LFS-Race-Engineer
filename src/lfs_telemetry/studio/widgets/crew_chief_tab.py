"""The Crew Chief tab: whether it is open, and the settings most used with LFS.

The tab is there while captures are shared with a Crew Chief on this PC. It
shows the settings of the profile Crew Chief opens with and saves only what
the user changed (:mod:`lfs_telemetry.app.crew_chief_profile`). Crew Chief
reads them when it opens: saving closes an open one and opens it again, and
the button says so before it is pressed. With a capture running, the line
above the button tells what that costs in a race.

Volume, voices, buttons and speech recognition stay in the window of Crew
Chief, which the button at the top opens or brings to the front.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QHideEvent, QResizeEvent, QShowEvent, QWheelEvent
from PySide6.QtWidgets import (
    QBoxLayout,
    QCheckBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from ...app import crew_chief, crew_chief_profile
from ...app.crew_chief import Result
from ...app.crew_chief_profile import OPTIONS, ProfileError
from .. import theme
from ..i18n import tr, tr_noop
from ..theme import LED_IDLE_COLOR, LED_OK_COLOR, LED_WAITING_COLOR
from ._observer_controls import ObserverCheckBox
from ._type import tabular_font

#: Milliseconds between two looks at Crew Chief while the tab is on show,
#: and while a process that opens it or saves its settings is at work.
_LOOK_MS = 2000
_AT_WORK_MS = 250
#: Below this width the two columns of cards become one.
_TWO_COLUMNS = 700
#: The cards and what is below them grow no wider than this.
_WIDEST = 1084

_START = (
    ("run_immediately", tr_noop("Start talking at once")),
    ("minimize_on_startup", tr_noop("Open minimized")),
)
_TELLS = (
    ("enable_spotter", tr_noop("Cars alongside (spotter)")),
    ("enable_gap_messages", tr_noop("Gaps to other cars")),
    ("enable_fuel_messages", tr_noop("Fuel")),
    ("enable_yellow_flag_messages", tr_noop("Yellow flags")),
    ("enable_blue_flag_messages", tr_noop("Blue flags")),
    ("enable_tyre_temp_warnings", tr_noop("Tyre temperatures")),
)
_UNITS = (
    ("use_metric", tr_noop("Metric units")),
    ("use_fahrenheit", tr_noop("Temperatures in Fahrenheit")),
    ("use_sweary_messages", tr_noop("Messages with swear words")),
)
_OFTEN = (
    ("frequency_of_gap_ahead_reports", tr_noop("Gap to the car ahead")),
    ("frequency_of_gap_behind_reports", tr_noop("Gap to the car behind")),
    ("frequency_of_player_race_lap_time_reports", tr_noop("Lap times in the race")),
    (
        "frequency_of_player_prac_and_qual_lap_time_reports",
        tr_noop("Lap times in practice and qualifying"),
    ),
    ("frequency_of_race_sector_delta_reports", tr_noop("Sector times in the race")),
    ("frequency_of_overtaking_messages", tr_noop("When you overtake")),
    ("frequency_of_being_overtaken_messages", tr_noop("When you are overtaken")),
    ("frequency_of_pearls_of_wisdom", tr_noop("Encouragement")),
)
#: Crew Chief says neither of these while its gap messages are off.
_NEED_GAPS = ("frequency_of_gap_ahead_reports", "frequency_of_gap_behind_reports")


class _Slider(QSlider):
    """A slider the wheel does not move: it scrolls the page it is on."""

    def wheelEvent(self, event: QWheelEvent) -> None:
        event.ignore()


def _caption(text: str = "") -> QLabel:
    label = QLabel(text)
    label.setWordWrap(True)
    label.setTextFormat(Qt.TextFormat.PlainText)
    theme.set_style(label, "color: @soft;")
    return label


def _style_strip(label: QLabel, colour: str) -> None:
    theme.set_style(
        label,
        f"background: @strip; color: @ink; border-left: 3px solid {colour}; padding: 7px 10px;",
    )


def _card(title: str) -> tuple[QFrame, QVBoxLayout]:
    card = QFrame()
    card.setObjectName("crewChiefCard")
    theme.set_style(
        card,
        "QFrame#crewChiefCard {background: @panel; border: 1px solid @line; border-radius: 6px;}",
    )
    stack = QVBoxLayout(card)
    stack.setContentsMargins(14, 10, 14, 12)
    stack.setSpacing(6)
    heading = QLabel(title)
    heading.setWordWrap(True)
    theme.set_style(heading, "font-weight: 600; font-size: 15px; color: @ink;")
    stack.addWidget(heading)
    return card, stack


class CrewChiefTab(QWidget):
    """The state of Crew Chief, its basic settings, and the way to its window."""

    def __init__(self, runner: Any, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._runner = runner
        self._exe = ""
        # The profile on show, as it was when read, and its settings.
        self._path: Path | None = None
        self._stamp: tuple[int, int] | None = None
        self._saved: dict[str, Any] = {}
        self._controls: dict[str, QCheckBox | QSlider] = {}
        self._rows: dict[str, tuple[QWidget, ...]] = {}
        self._filling = False
        # The process that opens Crew Chief or saves its settings, until it ends.
        self._helper: subprocess.Popen[bytes] | None = None
        self._saving = False
        self._open = False
        self._window = 0

        page = QWidget()
        page.setMaximumWidth(_WIDEST)
        body = QVBoxLayout(page)
        body.setSpacing(10)
        header = QHBoxLayout()
        header.setSpacing(10)
        intro = QVBoxLayout()
        intro.setSpacing(4)
        title = QLabel(tr("Crew Chief"))
        title.setStyleSheet("font-size: 20px; font-weight: 600;")
        intro.addWidget(title)
        intro.addWidget(
            _caption(
                tr(
                    "The settings most used with LFS. Volume, voices, buttons and speech "
                    "recognition are in the window of Crew Chief."
                )
            )
        )
        header.addLayout(intro, 1)
        self._show = QPushButton(tr("Open Crew Chief"))
        self._show.setCursor(Qt.CursorShape.PointingHandCursor)
        self._show.setMinimumHeight(36)
        theme.set_style(
            self._show,
            "QPushButton { font-weight: 600; padding: 8px 16px; border-radius: 5px; }"
            "QPushButton:enabled { color: @accent; background: @panel; border: 1px solid @accent; }"
            "QPushButton:enabled:hover, QPushButton:enabled:focus "
            "{ background: @strip; border-color: @ink; }"
            "QPushButton:disabled { background: @base; color: @soft; border: 1px solid @line; }",
        )
        self._show.clicked.connect(self._open_or_show)
        header.addWidget(self._show, 0, Qt.AlignmentFlag.AlignVCenter)
        body.addLayout(header)
        self._state = QLabel()
        self._state.setWordWrap(True)
        self._state.setTextFormat(Qt.TextFormat.PlainText)
        body.addWidget(self._state)

        self._settings = QWidget()
        self._columns = QBoxLayout(QBoxLayout.Direction.LeftToRight, self._settings)
        self._columns.setContentsMargins(0, 0, 0, 0)
        self._columns.setSpacing(10)
        left, right = QVBoxLayout(), QVBoxLayout()
        left.addWidget(self._switches(tr("When it opens"), _START))
        left.addWidget(self._switches(tr("What it tells you"), _TELLS))
        right.addWidget(self._sliders())
        right.addWidget(self._switches(tr("Units and language"), _UNITS))
        for column in (left, right):
            column.setSpacing(10)
            column.addStretch()
            self._columns.addLayout(column, 1)
        body.addWidget(self._settings)
        body.addStretch()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.viewport().setBackgroundRole(page.backgroundRole())
        scroll.setWidget(page)

        # Always in sight: a change far down the page is not saved by itself.
        self._message = _caption()
        self._discard = QPushButton(tr("Discard changes"))
        self._discard.clicked.connect(self._forget_changes)
        self._save = QPushButton()
        theme.set_style(
            self._save,
            "QPushButton:enabled { font-weight: 600; background: @active; color: @hit;"
            " border-color: @accent; }",
        )
        self._save.clicked.connect(self._save_changes)
        for button in (self._discard, self._save):
            button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._warning = QLabel(
            tr(
                "If it restarts in mid-race, Crew Chief loses count of the laps. "
                "You can leave it for after the race."
            )
        )
        self._warning.setWordWrap(True)
        self._warning.setTextFormat(Qt.TextFormat.PlainText)
        _style_strip(self._warning, LED_WAITING_COLOR)
        self._warning.hide()
        footer = self._footer = QWidget()
        footer.setMaximumWidth(_WIDEST)
        rows = QVBoxLayout(footer)
        rows.setContentsMargins(9, 0, 9, 6)
        rows.addWidget(self._warning)
        row = QHBoxLayout()
        row.addWidget(self._message, 1)
        row.addWidget(self._discard)
        row.addWidget(self._save)
        rows.addLayout(row)
        below = QHBoxLayout()
        below.addStretch()
        below.addWidget(footer, 1)
        below.addStretch()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(scroll, 1)
        outer.addLayout(below)

        self._timer = QTimer(self)
        self._timer.setInterval(_LOOK_MS)
        self._timer.timeout.connect(self._look)
        self._refresh()

    # ------------------------------------------------------------------
    # The cards
    # ------------------------------------------------------------------

    def _switches(self, title: str, options: tuple[tuple[str, str], ...]) -> QFrame:
        card, stack = _card(title)
        for key, label in options:
            box = ObserverCheckBox(tr(label))
            box.toggled.connect(self._changed)
            self._controls[key] = box
            self._rows[key] = (box,)
            stack.addWidget(box)
            if key == "run_immediately":
                note = _caption(
                    tr("Otherwise it waits until you press the start button in its window.")
                )
                note.setContentsMargins(2, 0, 0, 4)
                box.setAccessibleDescription(note.text())
                self._rows[key] = (box, note)
                stack.addWidget(note)
        return card

    def _sliders(self) -> QFrame:
        card, stack = _card(tr("How often it talks"))
        stack.addWidget(_caption(tr("0 is never and 10 is as often as possible.")))
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(12)
        grid.setColumnStretch(0, 5)
        grid.setColumnStretch(1, 4)
        for row, (key, text) in enumerate(_OFTEN):
            label = QLabel(tr(text))
            label.setWordWrap(True)
            slider = _Slider(Qt.Orientation.Horizontal)
            low, high = OPTIONS[key].span or (0, 10)
            slider.setRange(low, high)
            slider.setPageStep(1)
            slider.setAccessibleName(label.text())
            number = QLabel(str(slider.value()))
            number.setFont(tabular_font(number.font()))
            number.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            number.setMinimumWidth(number.fontMetrics().horizontalAdvance("10") + 2)
            slider.valueChanged.connect(number.setNum)
            slider.valueChanged.connect(self._changed)
            for column, widget in enumerate((label, slider, number)):
                grid.addWidget(widget, row, column)
            self._controls[key] = slider
            self._rows[key] = (label, slider, number)
        stack.addLayout(grid)
        return card

    # ------------------------------------------------------------------
    # The settings: read, changed, saved
    # ------------------------------------------------------------------

    def _value(self, key: str) -> bool | int:
        control = self._controls[key]
        return control.isChecked() if isinstance(control, QCheckBox) else control.value()

    def changes(self) -> dict[str, bool | int]:
        """What the user has changed and not saved."""
        return {
            key: self._value(key)
            for key in self._controls
            if key in self._saved and self._value(key) != self._saved[key]
        }

    def _read(self) -> None:
        """Follow the profile. What the user has changed here stays changed."""
        path = crew_chief_profile.active()
        try:
            found = path.stat() if path is not None else None
        except OSError:
            path, found = None, None
        stamp = (found.st_mtime_ns, found.st_size) if found is not None else None
        if (path, stamp) == (self._path, self._stamp):
            return
        pending = self.changes() if path == self._path else {}
        try:
            settings = crew_chief_profile.read(path) if path is not None else {}
        except ProfileError:
            settings = {}  # being written, or broken: the state says so
        self._path, self._stamp = path, stamp
        # A value nobody could have chosen here is not put within reach.
        self._saved = {
            key: settings[key]
            for key in self._controls
            if key in settings and OPTIONS[key].accepts(settings[key])
        }
        self._fill(pending)

    def _fill(self, pending: dict[str, bool | int]) -> None:
        self._filling = True
        for key, control in self._controls.items():
            for widget in self._rows[key]:
                widget.setVisible(key in self._saved)
            if key not in self._saved:
                continue
            value = pending.get(key, self._saved[key])
            if isinstance(control, QCheckBox):
                control.setChecked(bool(value))
            else:
                control.setValue(int(value))
        self._filling = False
        self._changed()

    def _changed(self) -> None:
        if self._filling:
            return
        talks = self._value("enable_gap_messages") or "enable_gap_messages" not in self._saved
        for key in _NEED_GAPS:
            for widget in self._rows[key]:
                widget.setEnabled(bool(talks))
        if self.changes():
            self._message.clear()  # what it said was about the ones before
        self._show_actions()

    def _forget_changes(self) -> None:
        self._message.clear()
        self._fill({})

    def _save_changes(self) -> None:
        changes = self.changes()
        if changes and self._run(changes):
            self._message.setText(tr("Saving…"))

    # ------------------------------------------------------------------
    # Crew Chief itself
    # ------------------------------------------------------------------

    def use(self, exe: Path) -> None:
        """The program to open: the installed one or the copy the user chose."""
        self._exe = str(exe)

    def _open_or_show(self) -> None:
        self._open, self._window = crew_chief.look()
        if self._window:
            self._message.clear()
            crew_chief.show(self._window)
        elif self._open:
            self._message.setText(
                tr("Crew Chief is in the notification area, next to the Windows clock.")
            )
        elif self._run(None):
            self._message.setText(tr("Opening Crew Chief…"))
        self._show_actions()

    def _run(self, changes: dict[str, bool | int] | None) -> bool:
        """Have the work done in a process of its own. The buttons wait until it ends."""
        try:
            self._helper = crew_chief.launch(changes, preferred=self._exe)
        except OSError as exc:
            self._message.setText(tr("Start failed: {error}").format(error=exc))
            return False
        self._saving = changes is not None
        self._timer.start(_AT_WORK_MS)
        self._show_actions()
        return True

    def _follow(self) -> None:
        code = self._helper.poll() if self._helper is not None else None
        if code is None:
            return
        self._helper = None
        self._timer.setInterval(_LOOK_MS)
        if code == Result.RESTARTED:
            text = tr("Saved. Crew Chief is opening again.")
        elif code == Result.SAVED:
            text = tr("Saved. Crew Chief will use the new settings when it opens.")
        elif self._saving:
            text = tr("The settings were not saved. Close Crew Chief and try again.")
        elif code in (Result.OPENED, Result.FIRST_TIME, Result.ALREADY_OPEN):
            text = ""
        else:
            text = tr("Crew Chief could not be opened.")
        self._message.setText(text)

    def _look(self) -> None:
        self._follow()
        self._refresh()
        if self._helper is None and not self.isVisible():
            self._timer.stop()

    def _refresh(self) -> None:
        self._open, self._window = crew_chief.look()
        self._read()
        if self._path is None:
            colour = LED_WAITING_COLOR
            text = tr(
                "Open Crew Chief once. It creates its settings the first time, and then they "
                "appear here."
            )
        elif not self._saved:
            colour, text = LED_WAITING_COLOR, tr("The settings of Crew Chief cannot be read.")
        elif not self._open:
            colour = LED_IDLE_COLOR
            text = tr("Crew Chief is closed. It opens when you start a capture.")
        elif self._runner.running:
            colour = LED_OK_COLOR
            text = tr("Crew Chief is open. The capture sends it a copy of OutSim.")
        else:
            colour = LED_OK_COLOR
            text = tr("Crew Chief is open. It gets a copy of OutSim while a capture runs.")
        if self._state.text() != text:
            self._state.setText(text)
            _style_strip(self._state, colour)
        self._settings.setVisible(bool(self._saved))
        self._footer.setVisible(bool(self._saved) or bool(self._message.text()))
        self._show_actions()

    def _show_actions(self) -> None:
        free = self._helper is None
        changed = bool(self.changes())
        self._show.setText(tr("Show its window") if self._open else tr("Open Crew Chief"))
        self._show.setEnabled(free)
        self._save.setText(tr("Save and restart Crew Chief") if self._open else tr("Save"))
        self._save.setEnabled(free and changed)
        self._discard.setEnabled(free and changed)
        warn = free and changed and self._open and self._runner.running
        self._warning.setVisible(warn)
        self._save.setAccessibleDescription(self._warning.text() if warn else "")
        self._settings.setEnabled(free or not self._saving)

    # ------------------------------------------------------------------

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        self._refresh()
        self._timer.start()

    def hideEvent(self, event: QHideEvent) -> None:
        super().hideEvent(event)
        if self._helper is None:
            self._timer.stop()

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        wide = event.size().width() >= _TWO_COLUMNS
        self._columns.setDirection(
            QBoxLayout.Direction.LeftToRight if wide else QBoxLayout.Direction.TopToBottom
        )

    def shutdown(self) -> None:
        """Stop looking. A process at work ends what it was asked to do."""
        self._timer.stop()


__all__ = ["CrewChiefTab"]
