"""Interactive spectator camera panel, independent of the driving overlays."""

from __future__ import annotations

from html import escape
from typing import Any

from PySide6.QtCore import (
    QModelIndex,
    QPersistentModelIndex,
    QPoint,
    QRectF,
    QSignalBlocker,
    Qt,
    QTimer,
    Signal,
)
from PySide6.QtGui import (
    QCloseEvent,
    QGuiApplication,
    QMouseEvent,
    QPainter,
    QPaintEvent,
    QPalette,
    QResizeEvent,
    QWheelEvent,
)
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLayout,
    QPushButton,
    QScrollArea,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionComboBox,
    QStyleOptionViewItem,
    QVBoxLayout,
    QWidget,
)

from ...lfs_paths import settings as app_settings
from ...telemetry.protocol.packets import (
    SHOT_FRONT,
    SHOT_LOW,
    SHOT_SIDE,
    SHOT_TRACK,
    VIEW_CAM,
    VIEW_DRIVER,
    VIEW_FOLLOW,
    VIEW_HELI,
)
from .. import theme
from ..camera_director import visible_driver
from ..i18n import tr, upper
from ._driver_name import NameRuns, draw_name, name_runs
from ._format import format_speed_kmh, with_unit
from ._type import display_family

_POSITION = "overlay/spectator_camera/position"
_RUNS = Qt.ItemDataRole.UserRole + 1
_Action = dict[str, int | bool | str]
_NOTICE_COLORS = {
    "battle": "#82d8ff",
    "incident": "#ff9aaf",
    "track": "#ffdc3c",
    "improving": "#77e6aa",
    "pole": "#d7a3ff",
    "pit": "#ffad66",
}

_STYLE = """
QFrame#card { background: #131a22; border: 1px solid #465767; border-radius: 9px; }
QScrollArea { background: transparent; border: none; }
QScrollBar:vertical { background: #10161e; width: 8px; border-radius: 4px; }
QScrollBar::handle:vertical { background: #63839f; min-height: 24px; margin-left: 2px; border-radius: 3px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QLabel, QPushButton, QComboBox { font: 600 13px "Segoe UI"; color: #e7edf4; }
QLabel#heading { color: #82d8ff; font-size: 12px; letter-spacing: 1px; }
QLabel#hud-title { color: #acb9c9; font-size: 12px; }
QWidget#hud QPushButton { padding-left: 3px; padding-right: 3px; }
QLabel#speed { font: 700 16px "__display__"; }
QLabel#notice { color: #afdfff; }
QLabel#skin-note { color: #f9d79c; font-weight: 400; }
QLabel#idle { color: #acb9c9; font-weight: 400; }
QPushButton, QComboBox { background: #202b39; border: 1px solid #3c4b5c;
    border-radius: 5px; padding: 3px 6px; min-height: 19px; }
QComboBox { background: #10161e; font-size: 14px; }
QComboBox QAbstractItemView { background: #19212c; color: #eff3fb;
    selection-background-color: #235478; selection-color: white; }
QPushButton#close { border: none; background: transparent; font-size: 18px; }
QPushButton#watch, QPushButton#cancel { color: #82d8ff; border-color: #40799a; }
QPushButton#watch:checked { color: #f0f8ff; background: #24587b; border-color: #7bcaff;
    font-size: 11px; padding-left: 1px; padding-right: 1px; }
QPushButton:checked { background: #193b55; border-color: #66c5ff; color: #b6e5ff; }
QPushButton#auto:checked { background: #16352c; border-color: #58c793; color: #89ecb2; }
QPushButton:hover, QPushButton#watch:hover, QPushButton#close:hover { background: #354555; }
QPushButton:disabled, QComboBox:disabled { background: #171e26; color: #8391a1; border-color: #293644; }
"""


def _describe(widget: QWidget, text: str) -> None:
    """Keep driver names literal even when Qt would interpret a tag in a tooltip."""
    if widget.accessibleDescription() != text:
        widget.setAccessibleDescription(text)
        widget.setToolTip(f"<qt>{escape(text)}</qt>" if "<" in text else text)


class _CommandButton(QPushButton):
    """Cancel a click if the control changed purpose while the mouse was down."""

    def __init__(self, text: str, panel: _CameraControls) -> None:
        super().__init__(text)
        self._action: _Action | None = None
        self._pressed: _Action | None = None
        self._identity: object = None
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.pressed.connect(self._remember)
        self.clicked.connect(lambda: self._send(panel))

    def bind(self, action: _Action | None, *, identity: object = None) -> None:
        if action != self._action or identity != self._identity:
            self._pressed = None
        self._identity = identity
        self._action = action
        self.setEnabled(action is not None)

    def nextCheckState(self) -> None:
        # Only the director's confirmed state can change the selected buttons.
        pass

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        # Qt emits pressed again on re-entry while dragging. Never rearm a
        # command cancelled because the car or notice changed during that drag.
        with QSignalBlocker(self):
            super().mouseMoveEvent(event)

    def _remember(self) -> None:
        self._pressed = self._action

    def _send(self, panel: _CameraControls) -> None:
        action, self._pressed = self._pressed, None
        if action is not None and action == self._action:
            panel.command.emit(action)


class _DriverDelegate(QStyledItemDelegate):
    """Keep the native selection background and focus rectangle."""

    def paint(
        self,
        painter: QPainter,
        option: QStyleOptionViewItem,
        index: QModelIndex | QPersistentModelIndex,
    ) -> None:
        runs = index.data(_RUNS)
        if not runs or option.widget is None:
            super().paint(painter, option, index)
            return
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        style = opt.widget.style()
        box = style.subElementRect(QStyle.SubElement.SE_ItemViewItemText, opt, opt.widget)
        margin = style.pixelMetric(QStyle.PixelMetric.PM_FocusFrameHMargin, opt, opt.widget) + 1
        box.adjust(margin, 0, -margin, 0)
        text = opt.fontMetrics.elidedText(opt.text, Qt.TextElideMode.ElideRight, box.width())
        opt.text = ""
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, opt.widget)
        selected = opt.state & QStyle.StateFlag.State_Selected
        role = QPalette.ColorRole.HighlightedText if selected else QPalette.ColorRole.Text
        draw_name(painter, QRectF(box), text, runs, opt.font, opt.palette.color(role))


class _DriverList(QComboBox):
    def paintEvent(self, event: QPaintEvent) -> None:
        runs = self.currentData(_RUNS)
        if not runs:
            super().paintEvent(event)
            return
        opt = QStyleOptionComboBox()
        self.initStyleOption(opt)
        with QPainter(self) as p:
            control = QStyle.ComplexControl.CC_ComboBox
            self.style().drawComplexControl(control, opt, p, self)
            field = QStyle.SubControl.SC_ComboBoxEditField
            box = self.style().subControlRect(control, opt, field, self)
            text = self.fontMetrics().elidedText(
                opt.currentText, Qt.TextElideMode.ElideRight, box.width()
            )
            draw_name(p, QRectF(box), text, runs, self.font(), opt.palette.buttonText().color())

    def wheelEvent(self, event: QWheelEvent) -> None:
        # Scrolling over the overlay must not cut to another car.
        event.ignore()


class _DriverName(QLabel):
    _runs: NameRuns = ()

    def set_driver(self, text: str, runs: NameRuns) -> None:
        self.setText(text)
        if runs != self._runs:
            self._runs = runs
            self.update()

    def paintEvent(self, event: QPaintEvent) -> None:
        if not self._runs:
            super().paintEvent(event)
            return
        with QPainter(self) as p:
            draw_name(
                p,
                QRectF(self.contentsRect()),
                self.text(),
                self._runs,
                self.font(),
                self.palette().windowText().color(),
                right=True,
            )


def _label(key: str) -> QLabel:
    label = QLabel()
    label.setObjectName(key)
    label.setTextFormat(Qt.TextFormat.PlainText)
    return label


class _AlertLine(QWidget):
    def __init__(self, panel: CameraPanel) -> None:
        super().__init__()
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        self.label = _label("notice")
        self._color = ""
        self.name = _DriverName()
        self.name.setObjectName("driver")
        self.name.setTextFormat(Qt.TextFormat.PlainText)
        self.name.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.watch = _CommandButton(tr("Watch"), panel)
        self.watch.setObjectName("watch")
        self.watch.setCheckable(True)
        self.watch.setFixedWidth(62)
        row.addWidget(self.label)
        row.addWidget(self.name, 1)
        row.addWidget(self.watch)

    def refresh(
        self,
        notice: dict[str, Any] | None,
        token: int | None,
        *,
        on_camera: bool = False,
    ) -> None:
        if not notice:
            self.watch.bind(None)
            self.hide()
            return
        text = str(notice["label"])
        name = str(notice["name"])
        detail = str(notice.get("detail") or "")
        _describe(self.label, detail)
        _describe(self.name, name)
        action = tr("On camera") if on_camera else tr("Watch")
        if self.watch.isChecked() != on_camera:
            self.watch.setChecked(on_camera)
            self.watch.setText(action)
        _describe(self.watch, f"{action} · {name}")
        color = _NOTICE_COLORS.get(notice.get("kind", ""), "#afdfff")
        if color != self._color:
            self._color = color
            self.label.setStyleSheet(f"color: {color};")
        elide = Qt.TextElideMode.ElideRight
        self.label.setText(self.label.fontMetrics().elidedText(text, elide, 200))
        width = 282 - self.label.fontMetrics().horizontalAdvance(self.label.text())
        self.name.set_driver(
            self.name.fontMetrics().elidedText(name, elide, width), name_runs(notice)
        )
        self.watch.bind(
            {"token": token, "plid": notice["plid"], "view": 255, "suggestion": notice["id"]}
            if token is not None
            else None,
            identity=(name, notice.get("pos"), on_camera),
        )
        self.show()


class _CameraControls(QWidget):
    """Use the same driver identities and confirmed LFS views in Studio and the overlay."""

    command = Signal(object)

    def __init__(
        self, parent: QWidget | None = None, flags: Qt.WindowType = Qt.WindowType.Widget
    ) -> None:
        super().__init__(parent, flags)
        self._token: int | None = None
        self._cars: dict[int, dict[str, Any]] = {}
        self._options: list[tuple[int, str, NameRuns]] = []

        self._driver = _DriverList()
        self._driver.setItemDelegate(_DriverDelegate(self._driver))
        self._driver.setAccessibleName(tr("Choose a driver"))
        self._driver.setPlaceholderText(tr("Choose a driver"))
        self._driver.setSizeAdjustPolicy(
            QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon
        )
        self._driver.activated.connect(self._choose)
        self._auto = _CommandButton(tr("Auto"), self)
        self._auto.setObjectName("auto")
        self._auto.setCheckable(True)
        self._auto.setFixedWidth(56)
        self._view_row = QHBoxLayout()
        self._view_row.setSpacing(4)
        self._views: dict[int, _CommandButton] = {}
        for view, label in (
            (VIEW_CAM, tr("TV")),
            (VIEW_DRIVER, tr("Cockpit")),
            (VIEW_FOLLOW, tr("Chase")),
            (VIEW_HELI, tr("Aerial")),
        ):
            button = _CommandButton(label, self)
            button.setCheckable(True)
            self._views[view] = button
            self._view_row.addWidget(button)
        # The shots that follow the car are views of ours, chosen like those of LFS.
        self._shot_row = QWidget()
        self._shot_row.setObjectName("hud")
        self._shot_row.setAccessibleName(tr("Shots"))
        row = QHBoxLayout(self._shot_row)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(4)
        title = _label("hud-title")
        title.setText(tr("Shots"))
        row.addWidget(title)
        for view, label in (
            (SHOT_FRONT, tr("Front")),
            (SHOT_SIDE, tr("Side")),
            (SHOT_LOW, tr("Low")),
            (SHOT_TRACK, tr("Trackside")),
        ):
            button = _CommandButton(label, self)
            button.setCheckable(True)
            button.setAccessibleName(f"{title.text()} · {label}")
            self._views[view] = button
            row.addWidget(button, 1)
        # A camera beside the track may have a wall or a tree in front of it: the
        # one on air can be done without on this track, and all of them used again.
        self._beside_row = QWidget()
        self._beside_row.setObjectName("hud")
        row = QHBoxLayout(self._beside_row)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(4)
        self._beside_off = _CommandButton(tr("Skip this camera"), self)
        _describe(
            self._beside_off,
            tr("For a camera with something in front of it: it is not used again on this track"),
        )
        self._beside_all = _CommandButton("", self)
        _describe(self._beside_all, tr("Use again the cameras skipped on this track"))
        row.addWidget(self._beside_off, 1)
        row.addWidget(self._beside_all, 1)
        self._beside_row.hide()

        self._hud_row = QWidget()
        self._hud_row.setObjectName("hud")
        self._hud_row.setAccessibleName(tr("LFS panel"))
        row = QHBoxLayout(self._hud_row)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(4)
        title = self._hud_title = _label("hud-title")
        title.setText(tr("LFS panel"))
        row.addWidget(title)
        self._hud: dict[str, _CommandButton] = {}
        for mode, label in (
            ("tyres", tr("Tyres (F9)")),
            ("damage", tr("Damage (F10)")),
            ("cycle", tr("Cycle")),
            ("off", tr("Off")),
        ):
            button = _CommandButton(label.partition(" (")[0], self)
            button.setCheckable(True)
            button.setAccessibleName(f"{title.text()} · {label}")
            _describe(button, label)
            self._hud[mode] = button
            row.addWidget(button, 1)

    def _choose(self, index: int) -> None:
        key = self._driver.itemData(index)
        if key and self._token is not None:
            token, plid, name = key
            if token == self._token and self._cars.get(plid, {}).get("name") == name:
                self.command.emit({"token": token, "plid": plid, "view": 255})

    def _sync_choices(self, state: dict[str, Any]) -> None:
        director = state.get("director") or {}
        token = director.get("token") if director.get("allowed") else None
        self._cars = {r["plid"]: r for r in state.get("rows", ()) if visible_driver(r)}
        target = director.get("target") or 0
        current = self._cars.get(target)
        allowed = token is not None
        if self._token != token:
            self._driver.hidePopup()
            self._driver.clear()
            self._options.clear()
            self._token = token
        self._driver.setEnabled(allowed)
        # Native popup entries keep their driver identities through overtakes.
        if allowed and not self._driver.view().isVisible():
            options = []
            for i, row in self._cars.items():
                prefix = f"P{row.get('pos') or '—'}  "
                runs = name_runs(row)
                options.append((i, prefix + str(row["name"]), ((8, prefix), *runs) if runs else ()))
            if self._options != options:
                self._options = options
                self._driver.clear()
                for idx, (plid, label, runs) in enumerate(options):
                    self._driver.addItem(label, (token, plid, self._cars[plid]["name"]))
                    if runs:
                        self._driver.setItemData(idx, runs, _RUNS)
            index = next((idx for idx, (i, _, _) in enumerate(options) if i == target), -1)
            self._driver.setCurrentIndex(index)
        auto = bool(director.get("auto"))
        self._auto.setChecked(allowed and auto)
        self._auto.bind({"token": token, "auto": not auto} if token is not None else None)
        self._hud_row.setVisible(allowed)
        # LFS still offers the driver list when the observed car leaves.
        # Native panels need a confirmed car, even before timing rows arrive.
        hud_token = token if type(target) is int and target > 0 else None
        for mode, button in self._hud.items():
            button.setChecked(hud_token is not None and director.get("hud") == mode)
            button.bind({"token": hud_token, "hud": mode} if hud_token is not None else None)
        working, off = director.get("track_cameras") or (0, 0)
        for view, button in self._views.items():
            button.setChecked(allowed and director.get("view") == view)
            button.bind(
                {"token": token, "plid": target, "view": view}
                if token is not None
                and current
                and director.get("pending") in (None, target)
                # Only a circuit that the program has the road of has cameras beside it.
                and (view != SHOT_TRACK or working)
                else None
            )
        beside = token if director.get("view") == SHOT_TRACK else None
        self._beside_row.setVisible(beside is not None)
        self._beside_off.bind(
            {"token": beside, "track_cameras": "off"}
            if beside is not None and working > 1
            else None
        )
        self._beside_all.bind(
            {"token": beside, "track_cameras": "all"} if beside is not None and off else None
        )
        # How many there are to bring back, after the text that the manual names.
        self._beside_all.setText(f"{tr('Use all again')} ({off})")


class StudioCamera(_CameraControls):
    """The host can choose the shared shot without granting any browser control."""

    def __init__(self) -> None:
        super().__init__()
        # LFS name colours need the same dark surface as the floating driver
        # list. The labels and buttons belong to Studio's current skin.
        theme.set_style(
            self,
            """
            QLabel#heading, QLabel#hud-title {color:@ink; font-size:13px; font-weight:600;}
            QLabel#idle {color:@soft;}
            QPushButton, QComboBox {font-weight:600; border-radius:5px; padding:4px;
                min-height:20px; border:1px solid @line; background:@panel; color:@ink;}
            QComboBox {background:#10161e; color:#e7edf4;}
            QComboBox QAbstractItemView {background:#19212c; color:#eff3fb;
                selection-background-color:#235478; selection-color:white;}
            QPushButton:checked {background:@active; color:@hit; border-color:@accent;}
            QPushButton:disabled {background:@strip; color:@soft;}
            QPushButton:hover, QPushButton:focus, QComboBox:focus {border-color:@accent;}
            """
            + theme.dark_list_arrow(),
        )
        body = QVBoxLayout(self)
        body.setContentsMargins(0, 4, 0, 4)
        body.setSpacing(6)
        heading = _label("heading")
        heading.setText(tr("Director"))
        body.addWidget(heading)
        selection = QHBoxLayout()
        selection.addWidget(self._driver, 1)
        selection.addWidget(self._auto)
        body.addLayout(selection)
        body.addLayout(self._view_row)
        body.addWidget(self._shot_row)
        body.addWidget(self._beside_row)
        # Give all four translated panel choices the full column width.
        body.addWidget(self._hud_title)
        body.addWidget(self._hud_row)
        description = _label("idle")
        description.setWordWrap(True)
        description.setText(tr("Choose the driver and view shown in LFS and the shared video."))
        body.addWidget(description)
        self.update_state({})

    def update_state(self, state: dict[str, Any]) -> None:
        self._sync_choices(state)
        self.setVisible(self._token is not None)


class CameraPanel(_CameraControls):
    """A local control surface. Its owner validates and sends the requested cuts."""

    skins_requested = Signal(int)
    closed = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        flags = Qt.WindowType
        super().__init__(
            parent,
            flags.Window
            | flags.FramelessWindowHint
            | flags.WindowStaysOnTopHint
            | flags.WindowDoesNotAcceptFocus,
        )
        self.setWindowTitle("LFS Live - camera")
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setStyleSheet(
            _STYLE.replace("__display__", display_family()) + theme.dark_list_arrow()
        )
        self._drag: QPoint | None = None
        self._anchor: QPoint | None = None
        self._skin_token: int | None = None
        self._skin_question: int | None = None
        self._skin_status: str | None = None
        outer = QVBoxLayout(self)
        outer.setSizeConstraint(QLayout.SizeConstraint.SetFixedSize)
        outer.setContentsMargins(0, 0, 0, 0)
        card = QFrame()
        card.setObjectName("card")
        card.setFixedWidth(390)
        outer.addWidget(card)
        body = self._body = QVBoxLayout(card)
        body.setContentsMargins(12, 8, 12, 10)
        body.setSpacing(7)
        header = QHBoxLayout()
        header.setSpacing(4)
        heading = _label("heading")
        heading.setText(upper(tr("Director")))
        heading.setCursor(Qt.CursorShape.SizeAllCursor)
        self._skins = QPushButton(tr("Skins…"))
        self._skins.setFixedWidth(58)
        self._skins.setCursor(Qt.CursorShape.PointingHandCursor)
        self._skins.clicked.connect(self._open_skins)
        self._speed = _label("speed")
        self._speed.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._speed.setFixedWidth(88)
        close = QPushButton("×")
        close.setObjectName("close")
        close.setAccessibleName(tr("Close camera panel"))
        close.setCursor(Qt.CursorShape.PointingHandCursor)
        close.setFixedSize(26, 26)
        close.clicked.connect(self.close)
        header.addWidget(heading, 1)
        header.addWidget(self._speed)
        header.addWidget(self._skins)
        header.addWidget(self._auto)
        header.addWidget(close)
        body.addLayout(header)

        current = QHBoxLayout()
        current.setSpacing(4)
        self._ahead = _CommandButton("", self)
        self._behind = _CommandButton("", self)
        self._leader = _CommandButton(tr("Leader"), self)
        self._leader.setFixedWidth(62)
        current.addWidget(self._driver, 1)
        current.addWidget(self._leader)
        for neighbour in (self._ahead, self._behind):
            neighbour.setFixedWidth(54)
            current.addWidget(neighbour)
        body.addLayout(current)

        body.addLayout(self._view_row)
        body.addWidget(self._shot_row)
        body.addWidget(self._beside_row)
        body.addWidget(self._hud_row)
        self._alerts: list[_AlertLine] = []
        self._alert_count = 0
        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setFrameShape(QFrame.Shape.NoFrame)
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setFixedHeight(0)
        self._list = QWidget()
        self._alert_layout = QVBoxLayout(self._list)
        self._alert_layout.setContentsMargins(0, 0, 0, 0)
        self._alert_layout.setSpacing(body.spacing())
        self._scroll.setWidget(self._list)
        self._list.setAutoFillBackground(False)
        self._scroll.hide()
        body.addWidget(self._scroll)
        self._idle = _label("idle")
        body.addWidget(self._idle)
        self._skin_note = _label("skin-note")
        self._skin_note.setWordWrap(True)
        self._skin_note.setFixedWidth(360)
        self._skin_note.hide()
        body.addWidget(self._skin_note)
        self._skin_actions = QWidget()
        actions = QHBoxLayout(self._skin_actions)
        actions.setContentsMargins(0, 0, 0, 0)
        self._skin_confirm = QPushButton(tr("Request skins"))
        self._skin_confirm.setAutoDefault(False)
        self._skin_confirm.clicked.connect(self._confirm_skins)
        self._skin_cancel = QPushButton(tr("Cancel"))
        self._skin_cancel.setObjectName("cancel")
        self._skin_cancel.setDefault(True)
        self._skin_cancel.clicked.connect(self._dismiss_skins)
        for action in (self._skin_confirm, self._skin_cancel):
            action.setCursor(Qt.CursorShape.PointingHandCursor)
            actions.addWidget(action)
        self._skin_actions.hide()
        body.addWidget(self._skin_actions)
        self._skin_timer = QTimer(self)
        self._skin_timer.setSingleShot(True)
        self._skin_timer.timeout.connect(self._dismiss_skins)
        self.update_state({})
        position = app_settings().value(_POSITION)
        if isinstance(position, QPoint) and QGuiApplication.screenAt(position):
            self.move(position)
        elif screen := QGuiApplication.primaryScreen():
            corner = screen.availableGeometry().topRight()
            self.move(corner + QPoint(-card.width() - 18, 60))

    def _dismiss_skins(self) -> None:
        self._skin_timer.stop()
        self._skin_question = None
        self._skin_actions.hide()
        self._skin_note.hide()
        self._idle.setVisible(bool(self._idle.text()))
        self._fit_alerts()

    def _show_skin_note(self, text: str, *, confirm: bool = False) -> None:
        self._skin_timer.stop()
        self._skin_question = self._skin_token if confirm else None
        self._idle.hide()
        self._skin_note.setText(text)
        self._skin_note.show()
        self._skin_actions.setVisible(confirm)
        self._fit_alerts()
        if not confirm:
            self._skin_timer.start(5000)

    def _open_skins(self) -> None:
        if self._skin_token is None:
            self._show_skin_note(tr("Pause the replay in LFS first to avoid a jump in playback."))
            return
        self._show_skin_note(
            tr(
                "LFS will reload the replay at this pause point to request missing skins. Timing and selections may reset. "
                "High-resolution skins may cost LFS credits."
            ),
            confirm=True,
        )

    def _confirm_skins(self) -> None:
        token = self._skin_question
        self._dismiss_skins()
        if token is not None and token == self._skin_token and self._skins.isEnabled():
            self._skins.setEnabled(False)
            self.skins_requested.emit(token)

    def _update_skins(self, state: dict[str, Any]) -> None:
        session = state.get("session") or {}
        replay = session.get("replay") is True
        paused = replay and session.get("paused") is True
        token = state.get("skin_token")
        if not paused or type(token) is not int or token <= 0:
            token = None
        if token != self._skin_token or (not replay and not self._skin_note.isHidden()):
            self._dismiss_skins()
        self._skin_token = token
        status = state.get("skin_status") if replay else None
        self._skins.setVisible(replay)
        blocked = status in ("sent", "accepted")
        self._skins.setEnabled(replay and not blocked and (not paused or token is not None))
        if status != self._skin_status:
            self._skin_status = status
            if status == "sent":
                self._show_skin_note(tr("Skin request sent to LFS."))
            elif status == "accepted":
                self._show_skin_note(tr("LFS accepted the skin request."))
            elif status == "failed":
                self._show_skin_note(tr("Skin request failed."))

    def _jump_buttons(self, director: dict[str, Any], target: int) -> None:
        """Use the director's confirmed neighbours, never wrap a missing position."""
        current = self._cars.get(target, {}).get("pos")
        for key, button, arrow, label in (
            ("ahead", self._ahead, "↑", tr("Driver ahead")),
            ("behind", self._behind, "↓", tr("Driver behind")),
            ("leader", self._leader, "", tr("Leader")),
        ):
            plid = director.get(key)
            row = self._cars.get(plid) if type(plid) is int and self._token is not None else None
            pos = row.get("pos") if row else None
            if arrow and (
                director.get("pending")
                or not current
                or not pos
                or (pos >= current if key == "ahead" else pos <= current)
            ):
                row = None
            place = f"P{row['pos']}" if row and row.get("pos") else "—"
            if arrow and button.text() != f"{arrow} {place}":
                button.setText(f"{arrow} {place}")
            hint = f"{label} · {place} · {row['name']}" if row else label
            if hint != button.accessibleName():
                button.setAccessibleName(hint)
                _describe(button, hint)
            button.bind(
                {"token": self._token, "plid": row["plid"], "view": 255}
                if row and self._token is not None
                else None,
                identity=(target, hint),
            )

    def update_state(self, state: dict[str, Any]) -> None:
        """Refresh only from public timing and the local director's confirmed state."""
        self._sync_choices(state)
        director = state.get("director") or {}
        target = director.get("target") or 0
        current = self._cars.get(target)
        allowed = self._token is not None
        speed = with_unit(
            format_speed_kmh(current.get("speed_kmh") if allowed and current else None), "km/h"
        )
        self._speed.setText("…" if allowed and director.get("pending") else speed)
        self._jump_buttons(director, target)
        notices = director.get("suggestions", []) if allowed else []
        # Reuse slots in display order. A slot whose action changes cancels
        # an in-progress click even if the driver stayed in the same position.
        while len(self._alerts) < len(notices):
            alert = _AlertLine(self)
            self._alerts.append(alert)
            self._alert_layout.addWidget(alert)
            alert.ensurePolished()
        for i, notice in enumerate(notices):
            car = self._cars.get(notice["plid"])
            self._alerts[i].refresh(
                notice,
                self._token if car else None,
                on_camera=notice["plid"] == target,
            )
        for alert in self._alerts[len(notices) : self._alert_count]:
            alert.refresh(None, None)
        self._alert_count = len(notices)
        self._scroll.setVisible(bool(notices))
        self._update_skins(state)
        # A manual status belongs below the alerts and takes no space once cleared.
        message = director.get("feedback") or ""
        if (state.get("session") or {}).get("paused"):
            message = tr("Paused")
        elif not message and not notices:
            message = tr("No active alerts") if allowed else tr("Camera control unavailable")
        self._idle.setText(
            self._idle.fontMetrics().elidedText(message, Qt.TextElideMode.ElideRight, 360)
        )
        _describe(self._idle, message)
        self._idle.setVisible(bool(message) and self._skin_note.isHidden())
        self._fit_alerts()

    def _fit_alerts(self) -> None:
        """Scroll only the notices, leaving camera and replay controls in reach."""
        if not self._alert_count:
            self._scroll.verticalScrollBar().setValue(0)
            return
        screen = QGuiApplication.screenAt(self.pos()) or self.screen()
        gap = self._alert_layout.spacing()
        step = self._alerts[0].sizeHint().height() + gap
        height = step * self._alert_count - gap
        # Reserve the actual size of the controls and both one-pixel card edges.
        fixed = self._body.sizeHint().height() - self._scroll.height() + 2
        room = screen.availableGeometry().height() - fixed
        visible = max(1, (room + gap) // step)
        self._list.setFixedHeight(height)
        self._scroll.setFixedHeight(min(height, visible * step - gap))
        self._scroll.verticalScrollBar().setSingleStep(step)

    def _fit_on_screen(self) -> None:
        # Grow upwards near the taskbar, then return to the user's chosen position.
        anchor = self.pos() if self._anchor is None else self._anchor
        screen = QGuiApplication.screenAt(anchor) or self.screen()
        if screen is None:
            return
        area = screen.availableGeometry()
        fitted = QPoint(
            max(area.left(), min(anchor.x(), area.right() + 1 - self.width())),
            max(area.top(), min(anchor.y(), area.bottom() + 1 - self.height())),
        )
        self._anchor = anchor if fitted != anchor else None
        if fitted != self.pos():
            self.move(fitted)

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        if self._drag is None:
            self._fit_on_screen()

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._anchor = None
            self._drag = event.globalPosition().toPoint() - self.pos()

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._drag is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if self._drag is not None and event.button() == Qt.MouseButton.LeftButton:
            self._drag = None
            self._fit_alerts()
            self._fit_on_screen()
            app_settings().setValue(_POSITION, self.pos())

    def closeEvent(self, event: QCloseEvent) -> None:
        self._dismiss_skins()
        self.closed.emit()
        super().closeEvent(event)
