"""The race engineer in the corner of Studio: where an assistant is connected and asked.

A round button over the status bar opens a card above it. The first time, the
card offers the assistants that there are on this PC, and one press connects
one. From then on it takes questions. Each is opened, already typed, in the
assistant's own program, where the user sends it and reads the answer. Nothing
is answered here, and nothing is sent by itself.

The card belongs to the window and stays open while the rest is used: a corner
can be picked on the map with a question half written.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import partial

from PySide6.QtCore import (
    QDateTime,
    QEvent,
    QLocale,
    QObject,
    QPointF,
    QRectF,
    QSize,
    Qt,
    QTimer,
    QUrl,
)
from PySide6.QtGui import (
    QAction,
    QColor,
    QDesktopServices,
    QGuiApplication,
    QKeyEvent,
    QPainter,
    QPainterPath,
    QPaintEvent,
    QPen,
    QPixmap,
    QResizeEvent,
)
from PySide6.QtWidgets import (
    QAbstractButton,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...app.assistant_apps import ASSISTANTS, entry_to_copy
from ...app.assistant_link import NAME
from ...appearance import contrast, legible
from ...lfs_paths import settings, settings_bool
from .. import theme
from ..assistant import BY_HAND, AssistantBridge
from ..i18n import tr, tr_noop

_SHOWN = "assistant/bubble"
#: How to install the plugin in each assistant that takes them.
_PLUGIN = "https://github.com/fermga/LFS-Race-Engineer/tree/main/plugin"

#: The button, its distance to the edges of the window, and the card.
_SIDE = 46
_EDGE = 8
_CARD = 392
#: The space around the card, for its shadow and for the tail that points at the button.
_SHADOW = 10
_TAIL = 9
#: How often the card looks at what is open while it is on show (ms).
_LOOK_MS = 500

#: The engineer in a square of 96: cap, headset and microphone. The button cuts the circle.
_ENGINEER = """<svg xmlns="http://www.w3.org/2000/svg" width="{side}" height="{side}" viewBox="0 0 96 96">
<defs><radialGradient id="b" cx=".5" cy=".3" r=".8"><stop offset="0" stop-color="{glow}"/><stop offset="1" stop-color="{back}"/></radialGradient></defs>
<path d="M0 0H96V96H0Z" fill="url(#b)"/>
<path d="M12 100C14 80 32 74 48 74s34 6 36 26Z" fill="{accent}"/><path d="M39 73l9 10 9-10 3 3-12 14-12-14Z" fill="{back}"/>
<path d="M32 46c0 15 7 22 16 22s16-7 16-22Z" fill="{pale}"/>
<path d="M29.500 42C29 25 37.500 18 48 18s19 7 18.500 24c-6-3-12-4-18.500-4s-12.500 1-18.500 4Z" fill="{trim}"/><path d="M27 43c6.500-7 35.500-7 42 0-5 3-12 2-21 2s-16 1-21-2Z" fill="{pale}"/>
<path d="M26 48C24 23 34 12 48 12s24 11 22 36" fill="none" stroke="{pale}" stroke-width="4"/>
<rect x="21" y="42" width="10" height="18" rx="5" fill="{accent}"/><rect x="65" y="42" width="10" height="18" rx="5" fill="{accent}"/>
<path d="M26 60c1 6 6 8 14 7" fill="none" stroke="{accent}" stroke-width="3" stroke-linecap="round"/><circle cx="42" cy="66.500" r="3.200" fill="{trim}"/></svg>"""

#: What tells one assistant from another in the list.
_ABOUT = {
    "chatgpt": tr_noop("Its app for Windows, or Codex"),
    "claude": tr_noop("Its app for Windows"),
    "claude-code": tr_noop("In VS Code or in a terminal"),
    "antigravity": tr_noop("Google's, with Gemini"),
    "copilot": tr_noop("In VS Code, its app or a terminal"),
    "grok-build": tr_noop("Cursor, with its new name"),
    "bionic": tr_noop("With models that run on this PC"),
    "lm-studio": tr_noop("With models that run on this PC"),
}
_TROUBLE = {
    "settings": tr_noop("The settings of {name} are not as expected. Nothing was changed in them."),
    "write": tr_noop("The settings of {name} could not be saved."),
    "command": tr_noop("{name} could not do it: {detail}"),
}
#: Shortcuts for each moment: what the button says, and the question that it types.
_QUESTIONS: dict[str, tuple[tuple[str, str], ...]] = {
    "live": (
        (
            tr_noop("How am I doing?"),
            tr_noop(
                "Look in LFS Race Engineer at the session I am driving. How am I doing, and what "
                "are the drivers around me doing?"
            ),
        ),
        (
            tr_noop("When should I stop?"),
            tr_noop(
                "With the live data of LFS Race Engineer, when should I make my pit stop, and "
                "what should I change in it?"
            ),
        ),
        (
            tr_noop("How fast are the others?"),
            tr_noop(
                "Look in LFS Race Engineer at the pace of the cars ahead of me and behind me in "
                "this session. How does it compare with mine?"
            ),
        ),
    ),
    "laps": (
        (
            tr_noop("Where do I lose time?"),
            tr_noop(
                "I have a lap open in LFS Race Engineer. Where do I lose time in it, and what "
                "should I do differently?"
            ),
        ),
        (
            tr_noop("Compare it with my best"),
            tr_noop(
                "Compare the lap I have open in LFS Race Engineer with my best one with the same "
                "car and track. What changes between them?"
            ),
        ),
        (
            tr_noop("How is the stint going?"),
            tr_noop(
                "Look in LFS Race Engineer at the stint of the lap I have open. How do the pace, "
                "the tyres and the fuel hold up?"
            ),
        ),
    ),
    "all": (
        (
            tr_noop("Where can I improve most?"),
            tr_noop(
                "Go over everything I have recorded in LFS Race Engineer. Where can I improve "
                "most as a driver?"
            ),
        ),
        (
            tr_noop("Which corners cost me time?"),
            tr_noop(
                "Look in LFS Race Engineer at the laps of my last stint. In which corners do I "
                "keep losing time, and why?"
            ),
        ),
        (
            tr_noop("What should I practise?"),
            tr_noop(
                "From what I have recorded in LFS Race Engineer, what should I practise today?"
            ),
        ),
    ),
}


def _step_left(bridge: AssistantBridge) -> str:
    """What the user still has to do in the assistant (:attr:`Assistant.left`), if anything."""
    if not bridge.chosen or bridge.seen:
        return ""
    assistant = ASSISTANTS.get(bridge.chosen)
    return "reopen" if assistant is None else assistant.left


def _mixed(first: str, second: str, share: float) -> str:
    """*first* with a *share* of *second* in it."""
    a, b = QColor(first), QColor(second)
    pairs = ((a.red(), b.red()), (a.green(), b.green()), (a.blue(), b.blue()))
    return QColor(*(round(x + (y - x) * share) for x, y in pairs)).name()


def _colours() -> dict[str, str]:
    """Those of the design in use. The drawing is light on dark, in its light variant too."""
    skin = theme.current_skin()
    dark = theme.SKINS.get((skin.key, False), skin)
    back = dark.menu if contrast(dark.menu, "#ffffff") >= 7 else "#0b1725"
    accent, trim = (legible(colour, (back,), 4.0) for colour in (dark.accent, dark.trim))
    return {
        "back": back,
        "glow": _mixed(back, accent, 0.3),
        "accent": accent,
        "trim": trim,
        "pale": _mixed(accent, "#ffffff", 0.75),
        "good": dark.good,
        "warn": dark.warn,
    }


class _Bubble(QAbstractButton):
    """The engineer. The light says that an assistant is connected, or that something is left."""

    def __init__(self, window: QWidget) -> None:
        super().__init__(window)
        self.setObjectName("engineerBubble")
        self.setFixedSize(_SIDE, _SIDE)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover)
        self._light = ""
        self._drawing = QPixmap()
        self._drawn_for: tuple[int, dict[str, str]] | None = None
        theme.on_skin_change(self._apply_skin)

    def _apply_skin(self) -> None:
        self.update()

    def sizeHint(self) -> QSize:
        return self.size()

    def set_light(self, light: str) -> None:
        """``"good"``, ``"warn"`` or none."""
        if light != self._light:
            self._light = light
            self.update()

    def _portrait(self, colours: dict[str, str]) -> QPixmap:
        side = round(_SIDE * self.devicePixelRatioF())
        if self._drawn_for != (side, colours):
            self._drawn_for = side, colours
            self._drawing = QPixmap()
            self._drawing.loadFromData(_ENGINEER.format(side=side, **colours).encode(), "SVG")
        return self._drawing

    def paintEvent(self, _event: QPaintEvent) -> None:
        colours = _colours()
        whole = QRectF(self.rect()).adjusted(2.0, 2.0, -2.0, -2.0)
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            circle = QPainterPath()
            circle.addEllipse(whole)
            painter.fillPath(circle, QColor(colours["back"]))
            portrait = self._portrait(colours)
            if not portrait.isNull():
                painter.save()
                painter.setClipPath(circle)
                painter.drawPixmap(self.rect(), portrait)
                painter.restore()
            near = self.underMouse() or self.hasFocus()
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor(colours["pale" if near else "trim"]), 2.4 if near else 1.8))
            painter.drawEllipse(whole)
            if self._light:
                painter.setPen(QPen(QColor(colours["back"]), 2.0))
                painter.setBrush(QColor(colours[self._light]))
                painter.drawEllipse(QPointF(_SIDE - 7.0, _SIDE - 7.0), 5.5, 5.5)


def _label(parent: QWidget, style: str) -> QLabel:
    label = QLabel(parent)
    label.setWordWrap(True)
    label.setTextFormat(Qt.TextFormat.PlainText)
    theme.set_style(label, style)
    return label


def _button(parent: QWidget, name: str, text: str, pressed: Callable[[], object]) -> QPushButton:
    button = QPushButton(text, parent)
    button.setObjectName(name)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.clicked.connect(lambda _checked=False: pressed())
    return button


class _Shortcuts(QWidget):
    """Three buttons one after the other, in as many lines as they need."""

    _GAP = 6

    def __init__(self, parent: QWidget, pressed: Callable[[str], object]) -> None:
        super().__init__(parent)
        policy = self.sizePolicy()
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)
        self._questions = [""] * 3
        self._buttons = [
            _button(self, "engineerShortcut", "", partial(self._press, number, pressed))
            for number in range(3)
        ]

    def _press(self, number: int, pressed: Callable[[str], object]) -> None:
        pressed(self._questions[number])

    def offer(self, moment: str) -> None:
        self._questions = [tr(asks) for _says, asks in _QUESTIONS[moment]]
        for button, (says, _asks) in zip(self._buttons, _QUESTIONS[moment], strict=True):
            button.setText(tr(says))
        self._arrange(self.width(), move=True)
        self.updateGeometry()

    def _arrange(self, width: int, *, move: bool) -> int:
        """Their height in this width."""
        x = y = height = 0
        for button in self._buttons:
            size = button.sizeHint()
            wide = min(size.width(), width)
            if x and x + wide > width:
                x, y = 0, y + height + self._GAP
            if move:
                button.setGeometry(x, y, wide, size.height())
            x, height = x + wide + self._GAP, size.height()
        return y + height

    def heightForWidth(self, width: int) -> int:
        return self._arrange(width, move=False)

    def sizeHint(self) -> QSize:
        return QSize(self.width(), self.heightForWidth(self.width()))

    def resizeEvent(self, _event: QResizeEvent) -> None:
        self._arrange(self.width(), move=True)


class _Card(QFrame):
    """What the button opens: who to connect, or what to ask."""

    def __init__(self, window: QMainWindow, bridge: AssistantBridge, moved: Callable[[], None]):
        super().__init__(window)
        self.hide()
        self._bridge = bridge
        # Its height follows what it says, and then it has to be put in place.
        self._moved = moved
        # What the user has gone to by hand: "choose" or "by_hand".
        self._page = ""
        self._connecting = ""
        self._context_said = ("", "", "")
        self._rows: dict[str, tuple[QFrame, QPushButton]] = {}
        self.setObjectName("engineerCard")
        theme.set_style(
            self,
            """
            QPushButton#engineerMain {
                background:@active; color:@hit; border:1px solid @active; font-weight:600;
                padding:6px 14px;
            }
            QPushButton#engineerMain:disabled {background:@strip; color:@soft; border-color:@line;}
            QPushButton#engineerLink {
                background:transparent; color:@accent; border:0; padding:2px 0; text-align:left;
            }
            QPushButton#engineerLink:hover, QPushButton#engineerLink:focus {
                color:@ink; text-decoration:underline;
            }
            QPushButton#engineerShortcut {
                background:@strip; color:@ink; border:1px solid @line; border-radius:15px;
                padding:6px 13px; min-height:18px;
            }
            QPushButton#engineerShortcut:hover, QPushButton#engineerShortcut:focus {
                border-color:@accent;
            }
            QPushButton#engineerClose {
                background:transparent; color:@soft; border:0; padding:0; font-size:15pt;
            }
            QPushButton#engineerClose:hover, QPushButton#engineerClose:focus {color:@ink;}
            QFrame#engineerRow, QFrame#engineerStep {
                background:@strip; border:1px solid @line; border-radius:7px;
            }
            QFrame#engineerStep {border-color:@warn;}
            QLineEdit#engineerText {padding:7px 10px;}
            """,
        )
        whole = QVBoxLayout(self)
        whole.setContentsMargins(_SHADOW + 18, _SHADOW + 13, _SHADOW + 18, _SHADOW + _TAIL + 14)
        whole.setSpacing(9)
        head = QHBoxLayout()
        self._title = _label(
            self, "color:@ink; font-family:'@title'; font-size:12pt; font-weight:600;"
        )
        self._title.setText(tr("Ask your engineer"))
        head.addWidget(self._title, 1)
        close = _button(self, "engineerClose", "\u00d7", self.dismiss)
        close.setFixedSize(24, 24)
        close.setToolTip(tr("Close (Esc)"))
        close.setAccessibleName(close.toolTip())
        head.addWidget(close)
        whole.addLayout(head)
        self._pages = {
            "choose": self._make_choose(),
            "by_hand": self._make_by_hand(),
            "ask": self._make_ask(),
        }
        for page in self._pages.values():
            whole.addWidget(page)
        # What came of the last thing that was pressed.
        self._result = _label(self, "color:@ink; font-weight:600;")
        self._result.hide()
        whole.addWidget(self._result)
        self._clock = QTimer(self)
        self._clock.setInterval(_LOOK_MS)
        self._clock.timeout.connect(self._look)
        bridge.changed.connect(self.refresh)
        bridge.failed.connect(self._show_trouble)
        theme.on_skin_change(self.refresh)

    # ----- Who to connect ----------------------------------------------

    def _make_page(self) -> tuple[QWidget, QVBoxLayout]:
        page = QWidget(self)
        box = QVBoxLayout(page)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(9)
        return page, box

    def _make_step(self, page: QWidget) -> tuple[QFrame, QLabel, QHBoxLayout]:
        """A frame that stands out: what it says, and the line for its buttons."""
        frame = QFrame(page)
        frame.setObjectName("engineerStep")
        box = QVBoxLayout(frame)
        box.setContentsMargins(12, 9, 12, 10)
        text = _label(frame, "color:@ink;")
        box.addWidget(text)
        line = QHBoxLayout()
        line.setSpacing(14)
        box.addLayout(line)
        return frame, text, line

    def _make_choose(self) -> QWidget:
        page, box = self._make_page()
        self._request, self._request_text, line = self._make_step(page)
        bridge = self._bridge
        line.addWidget(_button(self._request, "engineerMain", tr("Allow"), bridge.let_in))
        line.addWidget(_button(self._request, "engineerLink", tr("Not now"), bridge.turn_away))
        line.addStretch(1)
        box.addWidget(self._request)
        self._intro = _label(page, "color:@soft;")
        box.addWidget(self._intro)
        for key, assistant in ASSISTANTS.items():
            box.addWidget(
                self._row(
                    page,
                    key,
                    assistant.name,
                    tr(_ABOUT[key]),
                    partial(self._connect, key),
                )
            )
        box.addWidget(
            self._row(
                page,
                BY_HAND,
                tr("Another assistant"),
                "Devin, Jan, Zed…",
                lambda: self._go("by_hand"),
            )
        )
        notice = _label(page, "color:@soft; font-size:8.5pt;")
        notice.setText(
            tr(
                "It will be able to read your laps and the live session and to open them in "
                "Studio, never to change them. What it reads goes to its provider, like what you "
                "write to it."
            )
        )
        box.addWidget(notice)
        self._back = _button(page, "engineerLink", tr("Back"), lambda: self._go(""))
        box.addWidget(self._back, 0, Qt.AlignmentFlag.AlignLeft)
        return page

    def _row(
        self, page: QWidget, key: str, name: str, about: str, pressed: Callable[[], object]
    ) -> QFrame:
        """One assistant of the list, with its button."""
        row = QFrame(page)
        row.setObjectName("engineerRow")
        line = QHBoxLayout(row)
        line.setContentsMargins(12, 8, 10, 8)
        words = QVBoxLayout()
        words.setSpacing(0)
        title = _label(row, "color:@ink; font-weight:600;")
        title.setText(name)
        note = _label(row, "color:@soft; font-size:8.5pt;")
        note.setText(about)
        words.addWidget(title)
        words.addWidget(note)
        line.addLayout(words, 1)
        # The one that is not connected with one press does not stand out.
        button = _button(row, "" if key == BY_HAND else "engineerMain", "", pressed)
        line.addWidget(button)
        self._rows[key] = row, button
        return row

    def _show_choose(self) -> None:
        bridge = self._bridge
        found = bridge.found
        self._request.setVisible(bool(bridge.asking))
        self._request_text.setText(
            tr("{name} is asking to read your laps.").format(name=bridge.asking)
        )
        for key, (row, button) in self._rows.items():
            in_use = key == bridge.chosen and not bridge.lost
            if key == BY_HAND:
                button.setText(tr("See how"))
            elif key == self._connecting:
                button.setText(tr("Connecting…"))
            else:
                button.setText(tr("In use") if in_use else tr("Connect"))
            button.setEnabled(not bridge.working and not in_use)
            name = ASSISTANTS[key].name if key in ASSISTANTS else tr("Another assistant")
            button.setAccessibleName(f"{name}: {button.text()}")
            row.setVisible(key == BY_HAND or key in (found or {}))
        if found is None:
            self._intro.setText(tr("Looking for the assistants on this PC…"))
        elif found:
            self._intro.setText(
                tr(
                    "Your own assistant answers, with your laps in front of it. Which one do you use?"
                )
            )
        else:
            self._intro.setText(
                tr(
                    "Your own assistant answers, with your laps in front of it. None of these is "
                    "on this PC yet: {names}. The web page of an assistant cannot read your laps."
                ).format(names=", ".join(each.name for each in ASSISTANTS.values()))
            )
        self._back.setVisible(bool(bridge.chosen))

    def _connect(self, key: str) -> None:
        self._connecting = key
        self._say("")
        self._bridge.connect_to(key)

    def _show_trouble(self, key: str, kind: str, detail: str) -> None:
        name = ASSISTANTS[key].name if key in ASSISTANTS else tr("Another assistant")
        first = detail.strip().partition("\n")[0]
        self._say(tr(_TROUBLE[kind]).format(name=name, detail=first[:160]), detail)

    # ----- One that is not in the list ------------------------------------

    def _make_by_hand(self) -> QWidget:
        page, box = self._make_page()
        how = _label(page, "color:@soft;")
        how.setText(
            tr(
                "If your assistant takes MCP servers, add this one in its settings. Then close "
                "it and open it again."
            )
        )
        box.addWidget(how)
        self._entry = QPlainTextEdit(page)
        self._entry.setReadOnly(True)
        self._entry.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self._entry.setAccessibleName(tr("Settings for your assistant"))
        theme.set_style(
            self._entry,
            "QPlainTextEdit {color:@ink; background:@paper; border:1px solid @line;"
            " font-family:Consolas; font-size:9pt;}",
        )
        box.addWidget(self._entry)
        plugin = _button(
            page,
            "engineerLink",
            tr("Or install the plugin"),
            lambda: QDesktopServices.openUrl(QUrl(_PLUGIN)),
        )
        box.addWidget(plugin, 0, Qt.AlignmentFlag.AlignLeft)
        line = QHBoxLayout()
        line.addWidget(_button(page, "engineerLink", tr("Back"), lambda: self._go("choose")))
        line.addStretch(1)
        line.addWidget(_button(page, "", tr("Copy"), self._copy_entry))
        self._ready = _button(page, "engineerMain", tr("Done"), self._connected_by_hand)
        line.addWidget(self._ready)
        box.addLayout(line)
        return page

    def _copy_entry(self) -> None:
        QGuiApplication.clipboard().setText(self._entry.toPlainText())
        self._say(tr("Copied"))

    def _connected_by_hand(self) -> None:
        self._page = ""
        self._say("")
        self._bridge.connected_by_hand()

    # ----- What to ask -----------------------------------------------------

    def _make_ask(self) -> QWidget:
        page, box = self._make_page()
        self._context = _label(page, "color:@soft;")
        self._looking = _label(page, "color:@accent; font-weight:600;")
        sees = QVBoxLayout()
        sees.setSpacing(2)
        sees.addWidget(self._context)
        sees.addWidget(self._looking)
        box.addLayout(sees)
        self._step, self._step_text, again = self._make_step(page)
        self._again = _button(self._step, "engineerMain", tr("Connect again"), self._connect_again)
        again.addWidget(self._again)
        again.addStretch(1)
        box.addWidget(self._step)
        self._shortcuts = _Shortcuts(page, self._open)
        box.addWidget(self._shortcuts)
        line = QHBoxLayout()
        line.setSpacing(6)
        self._text = QLineEdit(page)
        self._text.setObjectName("engineerText")
        self._text.setPlaceholderText(tr("Write your question…"))
        self._text.setAccessibleName(tr("Your question"))
        self._text.returnPressed.connect(self._ask_typed)
        line.addWidget(self._text, 1)
        self._ask = _button(page, "engineerMain", tr("Ask"), self._ask_typed)
        self._ask.setEnabled(False)
        self._text.textChanged.connect(lambda text: self._ask.setEnabled(bool(text.strip())))
        line.addWidget(self._ask)
        box.addLayout(line)
        self._fine = _label(page, "color:@soft; font-size:8.5pt;")
        box.addWidget(self._fine)
        links = QHBoxLayout()
        links.setSpacing(18)
        change = _button(page, "engineerLink", tr("Change assistant"), lambda: self._go("choose"))
        links.addWidget(change)
        links.addWidget(_button(page, "engineerLink", tr("Disconnect"), self._disconnect_assistant))
        links.addStretch(1)
        box.addLayout(links)
        return page

    def _connect_again(self) -> None:
        self._connect(self._bridge.chosen)

    def _disconnect_assistant(self) -> None:
        self._say("")
        self._bridge.disconnect_all()

    def _ask_typed(self) -> None:
        question = self._text.text().strip()
        if question:
            self._open(question)
            self._text.clear()

    def _open(self, question: str) -> None:
        """Open the assistant with the question typed, or leave it copied to be pasted there."""
        assistant = ASSISTANTS.get(self._bridge.chosen)
        address = assistant.address(question) if assistant is not None else None
        if address is not None and QDesktopServices.openUrl(QUrl.fromEncoded(address.encode())):
            said = tr("{name} is opening with your question. Send it there.")
        else:
            QGuiApplication.clipboard().setText(question)
            said = tr("Your question is copied. Paste it in {name}.")
            if assistant is None:
                said = tr("Your question is copied. Paste it in your assistant.")
        self._say(said.format(name=assistant.name if assistant is not None else ""))

    def _look(self) -> None:
        """See what has changed while the card is on show."""
        if self._bridge.chosen:
            self._show_context()
        else:
            self._bridge.look_who_asks()

    def _show_context(self) -> None:
        """What it can read now, and the shortcuts that go with it."""
        lap, corner = self._bridge.on_screen()
        looking = ""
        if lap is not None:
            number = lap.lap_index
            parts = [
                tr("Lap {n}").format(n=number) if number is not None else lap.path.stem,
                lap.car,
                lap.track,
                tr("Corner {n}").format(n=corner) if corner is not None else None,
            ]
            looking = tr("On screen: {lap}").format(lap=" · ".join(filter(None, parts)))
        if self._bridge.recording:
            moment = "live"
            text = tr("It can read this session as it goes, and all you have recorded.")
        else:
            moment = "all" if lap is None else "laps"
            text = tr("It can read all you have recorded, open or not.")
        said = text, looking, moment
        if said != self._context_said:
            self._context_said = said
            self._context.setText(text)
            self._looking.setText(looking)
            self._looking.setVisible(bool(looking))
            self._shortcuts.offer(moment)

    def _show_ask(self) -> None:
        bridge = self._bridge
        assistant = ASSISTANTS.get(bridge.chosen)
        name = assistant.name if assistant is not None else ""
        lost = bridge.lost
        left = "" if lost else _step_left(bridge)
        self._step.setVisible(lost or bool(left))
        self._again.setVisible(lost)
        self._again.setEnabled(not bridge.working)
        if lost:
            self._step_text.setText(
                tr("{name} no longer has the connection in its settings.").format(name=name)
            )
        elif left == "switch":
            self._step_text.setText(
                tr(
                    "One step left: open a chat in {name}, press the hammer and switch on {entry}."
                ).format(name=name, entry=f"mcp/{NAME}")
            )
        elif left and assistant is not None:
            self._step_text.setText(
                tr(
                    "One step left: quit {name} completely, also with a right click on its icon "
                    "next to the clock if it has one, and open it again."
                ).format(name=name)
            )
        elif left:
            self._step_text.setText(tr("One step left: close your assistant and open it again."))
        if assistant is None:
            fine = tr("The question is copied for you to paste it in your assistant.")
        elif assistant.address("?") is None:
            fine = tr("The question is copied for you to paste it in {name}.").format(name=name)
        else:
            fine = tr("{name} opens with the question typed, and you send it.").format(name=name)
        at = bridge.seen.get("at")
        if isinstance(at, (int, float)):
            when = QDateTime.fromSecsSinceEpoch(int(at))
            today = when.date() == QDateTime.currentDateTime().date()
            shown = QLocale().toString(
                when.time() if today else when, QLocale.FormatType.ShortFormat
            )
            fine += " " + tr("Last question: {time}.").format(time=shown)
        self._fine.setText(fine)
        self._show_context()

    # ----- The card itself ---------------------------------------------------

    def _say(self, what: str, more: str = "") -> None:
        self._result.setText(what)
        self._result.setToolTip(more)
        self._result.setVisible(bool(what))

    def _go(self, page: str) -> None:
        self._page = page
        self._say("")
        self.refresh()

    def refresh(self) -> None:
        """Show what there is to do now, if the card is on show."""
        bridge = self._bridge
        if self._connecting and not bridge.working:
            # It worked, or the reason why not is on the card.
            if bridge.chosen == self._connecting:
                self._page = ""
            self._connecting = ""
        if self.isHidden():
            return
        page = self._page or ("ask" if bridge.chosen else "choose")
        if page == "choose":
            self._show_choose()
        elif page == "by_hand":
            self._entry.setPlainText(entry_to_copy())
            lines = self._entry.blockCount() + 2
            self._entry.setFixedHeight(lines * self._entry.fontMetrics().lineSpacing() + 12)
        else:
            self._show_ask()
        for name, widget in self._pages.items():
            widget.setVisible(name == page)
        self._fit()

    def open(self) -> None:
        self._say("")
        self._page = ""
        self.show()
        self._bridge.look_for_assistants()
        self.refresh()
        self._clock.start()
        self.raise_()
        if self._bridge.chosen:
            self._text.setFocus(Qt.FocusReason.PopupFocusReason)
        else:
            self.setFocus(Qt.FocusReason.PopupFocusReason)

    def dismiss(self) -> None:
        self._clock.stop()
        self.hide()
        self._moved()

    def _fit(self) -> None:
        """Be as high as what is on show needs. The width is always the same."""
        layout = self.layout()
        if layout is None or self.isHidden():
            return
        size = QSize(_CARD + 2 * _SHADOW, layout.totalHeightForWidth(_CARD + 2 * _SHADOW))
        if size != self.size():
            self.resize(size)
            self._moved()

    def event(self, event: QEvent) -> bool:
        done = super().event(event)
        # Something in it has changed, and by now every part knows its new size.
        if event.type() == QEvent.Type.LayoutRequest:
            self._fit()
        return done

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.dismiss()
        else:
            super().keyPressEvent(event)

    def paintEvent(self, _event: QPaintEvent) -> None:
        skin = theme.current_skin()
        body = QRectF(self.rect()).adjusted(
            _SHADOW + 0.5, _SHADOW + 0.5, -_SHADOW - 0.5, -_SHADOW - _TAIL - 0.5
        )
        corner = float(max(2, min(skin.radius + 3, 14)))
        shape = QPainterPath()
        shape.addRoundedRect(body, corner, corner)
        # The tail goes to the middle of the button, which is under this end of the card.
        middle = self.width() - _SHADOW - _SIDE / 2
        tail = QPainterPath(QPointF(middle - _TAIL, body.bottom() - 1))
        tail.lineTo(middle, body.bottom() + _TAIL)
        tail.lineTo(middle + _TAIL, body.bottom() - 1)
        tail.closeSubpath()
        shape = shape.united(tail)
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            for step in range(_SHADOW, 0, -2):
                painter.strokePath(shape, QPen(QColor(0, 0, 0, 14), step * 2.0))
            painter.fillPath(shape, QColor(skin.panel))
            painter.strokePath(shape, QPen(QColor(skin.line), 1.2))


class RaceEngineer(QObject):
    """The button and its card in a window, the room they take and the menu entries for them."""

    def __init__(self, window: QMainWindow, bridge: AssistantBridge) -> None:
        super().__init__(window)
        self._main = window
        self._bridge = bridge
        self.bubble = _Bubble(window)
        self.card = _Card(window, bridge, self.place)
        #: Keeps the end of the status bar free for the button.
        self.room = QWidget(window)
        self.room.setFixedWidth(_SIDE + _EDGE)
        self.ask_action = QAction(tr("Ask your engineer…"), window)
        self.ask_action.setStatusTip(
            tr("Connect your own assistant and ask it about your laps and your races.")
        )
        self.ask_action.triggered.connect(self.open)
        self.show_action = QAction(tr("Engineer's button"), window)
        self.show_action.setCheckable(True)
        self.show_action.setChecked(settings_bool(settings().value(_SHOWN), True))
        self.show_action.toggled.connect(self._show_bubble)
        self.bubble.clicked.connect(self._press)
        bridge.changed.connect(self._show_light)
        window.installEventFilter(self)
        self._show_light()
        self._apply(self.show_action.isChecked())

    def open(self) -> None:
        """Open the card, with its button if it was hidden."""
        self.show_action.setChecked(True)
        self.card.open()

    def _press(self) -> None:
        if self.card.isVisible():
            self.card.dismiss()
        else:
            self.open()

    def _show_bubble(self, shown: bool) -> None:
        settings().setValue(_SHOWN, shown)
        self._apply(shown)

    def _apply(self, shown: bool) -> None:
        if not shown:
            self.card.dismiss()
        self.bubble.setVisible(shown)
        self.room.setVisible(shown)
        self.place()

    def _show_light(self) -> None:
        bridge = self._bridge
        light, says = "", tr("Ask your engineer")
        if bridge.chosen:
            light = "warn" if _step_left(bridge) else "good"
        elif bridge.asking:
            light = "warn"
            says = tr("{name} is asking to read your laps.").format(name=bridge.asking)
        self.bubble.set_light(light)
        self.bubble.setToolTip(says)
        self.bubble.setAccessibleName(says)

    def place(self) -> None:
        """Put both in the corner of the window, over everything else that is in it."""
        width, height = self._main.width(), self._main.height()
        self.bubble.move(width - _SIDE - _EDGE, height - _SIDE - 3)
        self.bubble.raise_()
        if not self.card.isHidden():
            top = self.bubble.y() - self.card.height() + _SHADOW - 2
            self.card.move(width - self.card.width() - _EDGE + _SHADOW, max(0, top))
            self.card.raise_()

    def eventFilter(self, _watched: QObject, event: QEvent) -> bool:
        # A panel that is moved or opened goes over its siblings.
        if event.type() in (QEvent.Type.Resize, QEvent.Type.Show, QEvent.Type.LayoutRequest):
            self.place()
        elif event.type() == QEvent.Type.WindowActivate:
            self._bridge.look_who_asks()
        return False


__all__ = ["RaceEngineer"]
