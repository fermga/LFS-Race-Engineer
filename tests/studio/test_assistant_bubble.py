"""The engineer's button, and the card where an assistant is connected and asked."""

from __future__ import annotations

import time
from itertools import pairwise
from pathlib import Path
from types import SimpleNamespace
from urllib.parse import quote, unquote

import pytest

pytest.importorskip("PySide6")

from PySide6.QtCore import (
    QCoreApplication,
    QDateTime,
    QEvent,
    QLocale,
    QObject,
    QPoint,
    Qt,
    QUrl,
    Signal,
)
from PySide6.QtGui import QColor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDockWidget, QLabel, QMainWindow, QPushButton, QWidget

from lfs_telemetry.app.assistant_apps import entry_to_copy
from lfs_telemetry.appearance import contrast
from lfs_telemetry.studio import theme
from lfs_telemetry.studio.assistant import BY_HAND
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.widgets import assistant_bubble
from lfs_telemetry.studio.widgets.assistant_bubble import _QUESTIONS, RaceEngineer
from tests.studio._workbook_fixtures import dispose

SHORT = QLocale.FormatType.ShortFormat
LAP = SimpleNamespace(path=Path("lap.csv"), lap_index=2, car="FBM", track="BL1")


class Bridge(QObject):
    """What the card needs of the real one, which has its tests in ``test_assistant.py``."""

    changed = Signal()
    failed = Signal(str, str, str)

    def __init__(self) -> None:
        super().__init__()
        self.chosen = self.working = ""
        self.found: dict[str, str] | None = None
        self.seen: dict[str, object] = {}
        self.asking = ""
        self.lost = self.recording = False
        self.screen: tuple[object, int | None] = (None, None)
        self.told: list[str] = []
        self.looked_who = 0

    def now(self, **how: object) -> None:
        """Be like this from now on, and say that something has changed."""
        for name, value in how.items():
            setattr(self, name, value)
        self.changed.emit()

    def on_screen(self) -> tuple[object, int | None]:
        return self.screen

    def look_for_assistants(self) -> None:
        self.told.append("look")

    def connect_to(self, key: str) -> None:
        self.told.append(f"connect {key}")
        self.now(working=key)

    def look_who_asks(self) -> None:
        self.looked_who += 1

    def let_in(self) -> None:
        self.told.append("let in")
        self.now(chosen="claude", asking="", seen={"client": "claude-ai"})

    def turn_away(self) -> None:
        self.told.append("turn away")
        self.now(asking="")

    def connected_by_hand(self) -> None:
        self.told.append("by hand")
        self.now(chosen=BY_HAND)

    def disconnect_all(self) -> None:
        self.told.append("disconnect")
        self.now(chosen="", seen={})


class Outside:
    """The clipboard and the links of the PC, which are of whoever runs the tests."""

    def __init__(self) -> None:
        self.copied: list[str] = []
        self.opened: list[str] = []
        self.opens = True

    def setText(self, text: str) -> None:
        self.copied.append(text)

    def openUrl(self, url: QUrl) -> bool:
        self.opened.append(url.toString(QUrl.ComponentFormattingOption.FullyEncoded))
        return self.opens


def _one(name: str, left: str, start: str | None) -> SimpleNamespace:
    """An assistant that opens the addresses that begin with *start*, if there are any."""
    return SimpleNamespace(
        name=name,
        left=left,
        address=lambda question: None if start is None else start + quote(question, safe=""),
    )


@pytest.fixture
def outside(monkeypatch) -> Outside:
    pc = Outside()
    monkeypatch.setattr(assistant_bubble, "QDesktopServices", pc)
    monkeypatch.setattr(assistant_bubble, "QGuiApplication", SimpleNamespace(clipboard=lambda: pc))
    return pc


@pytest.fixture
def engineer(qapp, monkeypatch, outside):
    """The button and its card in a window, with four assistants that could be on the PC."""
    there = {
        "claude": _one("Claude", "reopen", "claude://claude.ai/new?q="),
        "claude-code": _one("Claude Code", "", "claude-cli://open?q="),
        "bionic": _one("LM Studio Bionic", "", None),
        "lm-studio": _one("LM Studio", "switch", None),
    }
    monkeypatch.setattr(assistant_bubble, "ASSISTANTS", there)
    window = QMainWindow()
    window.resize(1100, 850)
    engineer = RaceEngineer(window, Bridge())
    window.statusBar().addPermanentWidget(engineer.room)
    window.show()
    yield engineer
    dispose(window)


def _open(engineer: RaceEngineer, **how: object):
    engineer._bridge.now(**how)
    engineer.open()
    QCoreApplication.processEvents()
    return engineer.card


def _read(card: QWidget) -> str:
    """Everything that can be read on the card."""
    return "\n".join(label.text() for label in card.findChildren(QLabel) if label.isVisible())


def _buttons(card: QWidget) -> dict[str, QPushButton]:
    """Those that can be seen, by what a screen reader says of them."""
    seen = [button for button in card.findChildren(QPushButton) if button.isVisible()]
    return {button.accessibleName() or button.text(): button for button in seen}


def _press(card: QWidget, name: str) -> None:
    _buttons(card)[name].click()
    QCoreApplication.processEvents()


# ----- The button ----------------------------------------------------------


def test_the_button_opens_the_card_and_closes_it(engineer):
    card, bridge = engineer.card, engineer._bridge
    assert engineer.bubble.isVisible() and not card.isVisible() and bridge.told == []
    engineer.bubble.click()
    assert card.isVisible() and card._clock.isActive()
    assert bridge.told == ["look"], "one may have been installed since the last time"
    engineer.bubble.click()
    assert not card.isVisible() and not card._clock.isActive()

    engineer.ask_action.trigger()
    assert card.isVisible() and bridge.told == ["look", "look"]
    _press(card, tr("Close (Esc)"))
    assert not card.isVisible()
    _open(engineer, chosen="claude", found={"claude": "here"})
    assert engineer._main.focusWidget() is card._text
    QTest.keyClick(card._text, Qt.Key.Key_Escape)
    assert not card.isVisible()


def test_the_button_can_be_hidden_until_the_engineer_is_asked_for(engineer):
    card = _open(engineer)
    engineer.show_action.setChecked(False)
    assert not any(part.isVisible() for part in (engineer.bubble, engineer.room, card))

    next_window = QMainWindow()
    again = RaceEngineer(next_window, Bridge())
    next_window.show()
    assert not again.show_action.isChecked() and not again.bubble.isVisible()
    dispose(next_window)

    engineer.ask_action.trigger()
    assert all(part.isVisible() for part in (engineer.bubble, engineer.room, card))
    assert engineer.show_action.isChecked()


def test_they_stay_in_the_corner_and_over_the_rest_of_the_window(engineer):
    window, bubble, card = engineer._main, engineer.bubble, _open(engineer)
    log = QDockWidget(window)
    log.setWidget(QLabel("Log"))
    window.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, log)
    for width, height in ((1100, 850), (1500, 900), (900, 700)):
        window.resize(width, height)
        log.raise_()
        log.setVisible(not log.isVisible())
        QCoreApplication.processEvents()
        assert window.childAt(bubble.geometry().center()) is bubble
        gap = window.rect().bottomRight() - bubble.geometry().bottomRight()
        assert 0 <= gap.x() < 12 and 0 <= gap.y() < 12
        assert card.isAncestorOf(window.childAt(card.geometry().center()))
        shadow = assistant_bubble._SHADOW
        body = card.geometry().adjusted(shadow, shadow, -shadow, -shadow)
        assert window.rect().contains(body)
        # Its tail ends at the button, which it does not cover.
        assert abs(body.bottom() - bubble.y()) < 8
        assert body.left() < bubble.geometry().center().x() < body.right()
        free = engineer.room.mapTo(window, QPoint(0, 0)).x()
        assert free <= bubble.x(), "it covers what the status bar says"


@pytest.mark.parametrize("skin", theme.SKINS.values(), ids=lambda s: f"{s.key}-{int(s.light)}")
def test_the_engineer_can_be_made_out_in_every_design(engineer, monkeypatch, skin):
    monkeypatch.setattr(theme, "_current", skin)
    colours = assistant_bubble._colours()
    for name in ("accent", "trim", "pale", "good", "warn"):
        assert contrast(colours[name], colours["back"]) >= 3.9, name
    engineer.bubble.set_light("good")
    picture = engineer.bubble.grab().toImage()
    seen = {picture.pixelColor(x, y).name() for x in range(46) for y in range(46)}
    # Its headset, the visor of its cap and the light, over the background.
    assert {colours[name] for name in ("accent", "pale", "good")} <= seen
    assert QColor(colours["back"]).name() in seen


# ----- Who to connect ------------------------------------------------------


def test_only_the_assistants_of_this_pc_are_offered(engineer):
    card = _open(engineer)
    by_hand = f"{tr('Another assistant')}: {tr('See how')}"
    assert tr("Looking for the assistants on this PC…") in _read(card)
    assert by_hand in _buttons(card) and "Claude" not in _read(card)

    engineer._bridge.now(found={"claude": "", "bionic": ""})
    names = [name for name in _buttons(card) if ": " in name]
    assert names == [f"{name}: {tr('Connect')}" for name in ("Claude", "LM Studio Bionic")] + [
        by_hand
    ]
    assert tr("With models that run on this PC") in _read(card)

    engineer._bridge.now(found={})
    assert [name for name in _buttons(card) if ": " in name] == [by_hand]
    assert "Claude, Claude Code, LM Studio Bionic, LM Studio" in _read(card)
    assert tr("Back") not in _buttons(card), "there is nowhere to go back to"


def test_one_press_connects_and_then_it_can_be_asked(engineer):
    card, bridge = _open(engineer, found={"claude": "", "bionic": ""}), engineer._bridge
    _press(card, f"Claude: {tr('Connect')}")
    assert bridge.told == ["look", "connect claude"]
    buttons = _buttons(card)
    working = f"Claude: {tr('Connecting…')}", f"LM Studio Bionic: {tr('Connect')}"
    assert not any(buttons[name].isEnabled() for name in working)
    assert engineer.bubble._light == ""
    bridge.now(working="", chosen="claude", found={"claude": "here", "bionic": ""})
    assert card._text.isVisible() and not card._intro.isVisible()


@pytest.mark.parametrize(
    ("kind", "detail", "said"),
    [
        (
            "settings",
            "config.toml: line 3",
            "The settings of {name} are not as expected. Nothing was changed in them.",
        ),
        ("write", "Access denied", "The settings of {name} could not be saved."),
        ("command", "\nnot now\nat line 4", "{name} could not do it: {detail}"),
    ],
)
def test_one_that_cannot_be_connected_says_why(engineer, kind, detail, said):
    card, bridge = _open(engineer, found={"claude": ""}), engineer._bridge
    _press(card, f"Claude: {tr('Connect')}")
    bridge.working = ""
    bridge.failed.emit("claude", kind, detail)
    bridge.changed.emit()
    assert card._result.isVisible()
    assert card._result.text() == tr(said).format(name="Claude", detail="not now")
    assert card._result.toolTip() == detail
    again = _buttons(card)[f"Claude: {tr('Connect')}"]
    assert again.isEnabled()
    again.click()
    assert not card._result.isVisible(), "it is being tried again"


def test_one_that_comes_by_itself_asks_for_leave(engineer):
    bridge, bubble = engineer._bridge, engineer.bubble
    said = tr("{name} is asking to read your laps.").format(name="Claude")
    bridge.now(asking="Claude", found={"claude": ""})
    assert (bubble._light, bubble.toolTip()) == ("warn", said)
    card = _open(engineer)
    assert said in _read(card)
    _press(card, tr("Not now"))
    assert bridge.told[-1] == "turn away" and bubble._light == ""
    assert said not in _read(card) and card._intro.isVisible()
    bridge.now(asking="Claude")
    _press(card, tr("Allow"))
    assert bridge.told[-1] == "let in" and bubble._light == "good"
    assert card._text.isVisible() and not card._step.isVisible()


def test_it_is_looked_who_asks_when_the_window_is_gone_to(engineer):
    bridge, card = engineer._bridge, _open(engineer)
    before = bridge.looked_who
    QCoreApplication.sendEvent(engineer._main, QEvent(QEvent.Type.WindowActivate))
    assert bridge.looked_who == before + 1
    card._clock.timeout.emit()
    assert bridge.looked_who == before + 2, "it can come while the card is open"
    bridge.now(chosen="claude")
    card._clock.timeout.emit()
    assert bridge.looked_who == before + 2


def test_another_assistant_is_connected_by_hand(engineer, outside):
    card, bridge = _open(engineer, found={}), engineer._bridge
    _press(card, f"{tr('Another assistant')}: {tr('See how')}")
    assert card._entry.isVisible() and card._entry.isReadOnly()
    assert card._entry.toPlainText() == entry_to_copy()
    assert card._entry.verticalScrollBar().maximum() == 0, "it can be read whole"
    _press(card, tr("Copy"))
    assert outside.copied == [entry_to_copy()] and card._result.text() == tr("Copied")
    _press(card, tr("Or install the plugin"))
    assert outside.opened == [assistant_bubble._PLUGIN]
    _press(card, tr("Back"))
    assert card._intro.isVisible() and not card._result.isVisible()
    _press(card, f"{tr('Another assistant')}: {tr('See how')}")
    _press(card, tr("Done"))
    assert bridge.told == ["look", "by hand"] and card._text.isVisible()
    assert tr("One step left: close your assistant and open it again.") in _read(card)


def test_the_assistant_can_be_changed_or_taken_away(engineer):
    found = {"claude": "here", "bionic": ""}
    card, bridge = _open(engineer, chosen="claude", found=found), engineer._bridge
    _press(card, tr("Change assistant"))
    assert not _buttons(card)[f"Claude: {tr('In use')}"].isEnabled()
    assert _buttons(card)[f"LM Studio Bionic: {tr('Connect')}"].isEnabled()
    _press(card, tr("Back"))
    assert card._text.isVisible()
    _press(card, tr("Change assistant"))
    _press(card, f"LM Studio Bionic: {tr('Connect')}")
    bridge.now(working="", chosen="bionic", found={"claude": "here", "bionic": "here"})
    assert card._text.isVisible() and "LM Studio Bionic" in card._fine.text()
    _press(card, tr("Disconnect"))
    assert bridge.told[-1] == "disconnect" and card._intro.isVisible()
    assert engineer.bubble._light == ""


# ----- What is left to do --------------------------------------------------


@pytest.mark.parametrize(
    ("key", "step"),
    [
        (
            "claude",
            "One step left: quit {name} completely, also with a right click on its icon next to "
            "the clock if it has one, and open it again.",
        ),
        ("claude-code", ""),
        ("bionic", ""),
        (
            "lm-studio",
            "One step left: open a chat in {name}, press the hammer and switch on {entry}.",
        ),
        (BY_HAND, "One step left: close your assistant and open it again."),
    ],
)
def test_the_step_that_is_left_is_told_until_the_assistant_comes(engineer, key, step):
    card = _open(engineer, chosen=key, found={key: "here"})
    name = {"claude": "Claude", "lm-studio": "LM Studio"}.get(key, "")
    assert card._step.isVisible() == bool(step) and not card._again.isVisible()
    if step:
        told = tr(step).format(name=name, entry="mcp/lfs-race-engineer")
        assert card._step_text.text() == told
    assert engineer.bubble._light == ("warn" if step else "good")
    engineer._bridge.now(seen={"client": "someone", "met": 1.0})
    assert not card._step.isVisible() and engineer.bubble._light == "good"


def test_a_connection_that_is_gone_from_the_settings_can_be_put_back(engineer):
    card, bridge = _open(engineer, chosen="claude", lost=True), engineer._bridge
    told = tr("{name} no longer has the connection in its settings.").format(name="Claude")
    assert card._step.isVisible() and card._step_text.text() == told
    _press(card, tr("Connect again"))
    assert bridge.told == ["look", "connect claude"] and not card._again.isEnabled()
    bridge.now(working="", lost=False)
    assert not card._again.isVisible() and card._text.isVisible()


# ----- What to ask ----------------------------------------------------------


def test_a_question_opens_the_assistant_as_it_was_typed(engineer, outside):
    card = _open(engineer, chosen="claude", found={"claude": "here"})
    question = "¿Dónde pierdo 0,3 s & qué cambio? 50 % + 1 #2 «así» 圈"
    assert not card._ask.isEnabled()
    card._text.setText(f"  {question} ")
    assert card._ask.isEnabled()
    QTest.keyClick(card._text, Qt.Key.Key_Return)
    start, _, asked = outside.opened[0].partition("?q=")
    assert start == "claude://claude.ai/new" and unquote(asked) == question
    assert len(outside.opened) == 1 and outside.copied == []
    said = tr("{name} is opening with your question. Send it there.").format(name="Claude")
    assert card._result.text() == said and card._text.text() == ""


@pytest.mark.parametrize("key", ["claude", "bionic", BY_HAND])
def test_a_question_that_cannot_be_opened_is_copied(engineer, outside, key):
    card = _open(engineer, chosen=key, found={key: "here"})
    outside.opens = False  # nothing on the PC takes that kind of address
    card._text.setText("Where do I lose time?")
    _press(card, tr("Ask"))
    assert outside.copied == ["Where do I lose time?"]
    name = {"claude": "Claude", "bionic": "LM Studio Bionic"}.get(key)
    said = tr("Your question is copied. Paste it in {name}.").format(name=name)
    assert card._result.text() == (
        said if name else tr("Your question is copied. Paste it in your assistant.")
    )


def test_nothing_is_not_a_question(engineer, outside):
    card = _open(engineer, chosen="claude", found={"claude": "here"})
    card._text.setText("   ")
    assert not card._ask.isEnabled()
    QTest.keyClick(card._text, Qt.Key.Key_Return)
    assert outside.opened == outside.copied == []


def test_a_question_half_written_is_still_there_afterwards(engineer):
    card = _open(engineer, chosen="claude", found={"claude": "here"})
    card._text.setText("And in corner")
    engineer._bridge.now(seen={"client": "someone", "tool": "lap_report", "at": time.time()})
    card.dismiss()
    engineer.open()
    assert card._text.text() == "And in corner"


def test_the_shortcuts_are_those_of_the_moment(engineer, outside):
    card, bridge = _open(engineer, chosen="claude", found={"claude": "here"}), engineer._bridge
    lap = (tr("Lap {n}").format(n=2), "FBM", "BL1", tr("Corner {n}").format(n=3))
    on_screen = tr("On screen: {lap}").format(lap=" · ".join(lap))
    for moment, how in (
        ("all", {}),
        ("laps", {"screen": (LAP, 3)}),
        ("live", {"recording": True}),
    ):
        for name, value in how.items():
            setattr(bridge, name, value)
        card._clock.timeout.emit()
        QCoreApplication.processEvents()
        offered = _QUESTIONS[moment]
        assert [b.text() for b in card._shortcuts._buttons] == [tr(says) for says, _ in offered]
        assert card._looking.isVisible() == (moment != "all")
        assert (on_screen in _read(card)) == (moment != "all")
        for button, (_, question) in zip(card._shortcuts._buttons, offered, strict=True):
            button.click()
            assert unquote(outside.opened[-1].partition("?q=")[2]) == tr(question)
        QCoreApplication.processEvents()
        places = [button.geometry() for button in card._shortcuts._buttons]
        assert all(card._shortcuts.rect().contains(place) for place in places)
        assert not any(one.intersects(other) for one, other in pairwise(places))
    assert card._shortcuts.heightForWidth(150) > card._shortcuts.heightForWidth(2000)


def test_it_says_when_the_assistant_looked_for_the_last_time(engineer):
    card, now = _open(engineer, chosen="claude", found={"claude": "here"}), time.time()
    last = tr("Last question: {time}.")
    assert last.partition("{time}")[0] not in card._fine.text()
    engineer._bridge.now(seen={"at": now})
    today = QDateTime.fromSecsSinceEpoch(int(now)).time()
    assert card._fine.text().endswith(last.format(time=QLocale().toString(today, SHORT)))
    engineer._bridge.now(seen={"at": now - 3 * 86400})
    day = QDateTime.fromSecsSinceEpoch(int(now - 3 * 86400)).date()
    assert QLocale().toString(day, SHORT) in card._fine.text()


# ----- The card ---------------------------------------------------------------


def test_the_card_is_as_high_as_what_it_says_and_stays_on_the_button(engineer):
    card = _open(engineer, chosen="claude", found={"claude": "here"})

    def settled() -> int:
        """Where it ends, once nothing in it is cut."""
        for _ in range(3):
            QCoreApplication.processEvents()
        for label in card.findChildren(QLabel):
            if label.isVisible():
                assert label.height() >= label.heightForWidth(label.width()), label.text()
        return card.geometry().bottom()

    end, height = settled(), card.height()
    card._say("This is what went wrong with it. " * 8)
    assert settled() == end and card.height() > height + 40
    card._say("")
    assert settled() == end and card.height() == height
    engineer._bridge.now(seen={"met": 1.0})
    assert settled() == end and card.height() < height
    engineer._bridge.now(chosen="", found=dict.fromkeys(assistant_bubble.ASSISTANTS, ""))
    assert settled() == end
    _press(card, f"{tr('Another assistant')}: {tr('See how')}")
    assert settled() == end
