"""The spectator's overlay can request a cut without owning the camera."""

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QPalette
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QLabel, QPushButton

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.i18n import tr
from lfs_telemetry.studio.widgets._driver_name import name_runs
from lfs_telemetry.studio.widgets.camera_panel import CameraPanel, StudioCamera


@pytest.fixture
def panel():
    app = create_app([])
    widget = CameraPanel()
    widget.show()
    app.processEvents()
    yield widget
    widget.close()
    widget.deleteLater()
    app.processEvents()


@pytest.fixture
def frame():
    return {
        "live": True,
        "rows": [
            {"plid": 4, "name": "Front", "pos": 1, "x": 4, "y": 2, "speed_kmh": 144.3},
            {"plid": 2, "name": "Rear", "pos": 2, "x": 1, "y": 2, "speed_kmh": 152.9},
            {"plid": 5, "name": "Delayed", "pos": 3, "x": None, "y": 2},
            {"plid": 3, "name": "Retired", "pos": 4, "x": 4, "y": 2, "events": {"retired": True}},
        ],
        "director": {
            "token": 123,
            "allowed": True,
            "target": 2,
            "view": 2,
            "auto": False,
            "leader": 4,
            "pending": None,
            "suggestions": [{"id": 16, "plid": 2, "label": "Battle for P1", "name": "Rear"}],
        },
    }


def test_camera_panel_only_sends_explicit_commands(panel, frame):
    requests = []
    panel.command.connect(requests.append)
    assert panel.windowFlags() & Qt.WindowType.WindowStaysOnTopHint
    assert not panel.windowFlags() & Qt.WindowType.WindowTransparentForInput
    for _ in range(3):
        panel.update_state(frame)
    assert not requests
    assert panel._driver.count() == 2 and panel._driver.currentText().endswith("Rear")
    assert panel._speed.text() == "153 km/h"
    panel._driver.activated.emit(0)
    panel._leader.click()
    panel._alerts[0].watch.click()
    panel._views[3].click()
    panel._auto.click()
    assert requests == [
        {"token": 123, "plid": 4, "view": 255},
        {"token": 123, "plid": 4, "view": 255},
        {"token": 123, "plid": 2, "view": 255, "suggestion": 16},
        {"token": 123, "plid": 2, "view": 3},
        {"token": 123, "auto": True},
    ]
    assert panel._views[2].isChecked() and not panel._auto.isChecked()
    frame["director"].update(target=4, view=3, auto=True, pending=2)
    panel.update_state(frame)
    assert panel._speed.text() == "…"
    assert panel._views[3].isChecked() and panel._auto.isChecked()
    panel._auto.click()
    assert requests[5:] == [{"token": 123, "auto": False}]


@pytest.mark.parametrize(
    "runs",
    [
        None,
        [],
        "Team",
        [[1]],
        [[True, "Team"]],
        [[9, "Team"]],
        [[0, 3]],
        [[1, "Other"]],
        [[8, "Team"]],
    ],
)
def test_invalid_or_default_colours_use_the_existing_plain_name(runs):
    assert not name_runs({"name": "Team", "name_runs": runs})


def test_driver_colours_change_without_changing_the_name_selection_or_alert(panel, frame):
    requests = []
    panel.command.connect(requests.append)
    driver = frame["rows"][1]
    alert = frame["director"]["suggestions"][0]
    selector = panel._driver
    runs = [[0, "<b>"], [4, "Blue"], [8, " · "], [1, "Rojo"], [2, "</b>"]]
    driver["name"] = alert["name"] = "".join(text for _, text in runs)
    panel.update_state(frame)
    label = panel._alerts[0].name

    def paint():
        panel.update_state(frame)
        QApplication.processEvents()
        current = selector.grab().toImage()
        name = label.grab().toImage()
        selector.showPopup()
        QApplication.processEvents()
        menu = selector.view().grab().toImage()
        selector.hidePopup()
        return current, name, menu

    plain = paint()
    before = panel.size()
    driver["name_runs"] = alert["name_runs"] = runs
    colour = paint()
    assert panel.size() == before and not requests
    assert label.textFormat() == Qt.TextFormat.PlainText
    assert label.text() == driver["name"] and selector.currentText() == "P2  " + label.text()
    for original, painted in zip(plain, colour, strict=True):
        assert original.size() == painted.size() and original != painted
        pixels = {
            painted.pixelColor(x, y).name()
            for x in range(painted.width())
            for y in range(painted.height())
        }
        assert {"#ff666e", "#5793ff"} <= pixels
    # A stale span must never replace a new name, even on a colour-only update.
    runs[1][1] = "stale"
    assert paint() == plain
    selector.activated.emit(1)
    assert requests == [{"token": 123, "plid": 2, "view": 255}]


def test_jump_buttons_keep_the_view_and_never_wrap_or_follow_a_stale_target(panel, frame):
    requests = []
    panel.command.connect(requests.append)
    # P3 and P4 cannot be selected. P5 is the next driver available.
    frame["rows"].append({"plid": 8, "pos": 5, "name": "<b>Ana</b>", "x": 2, "y": 2})
    director = frame["director"]
    director.update(ahead=4, behind=8)
    panel.update_state(frame)
    assert panel._ahead.text() == "↑ P1" and panel._behind.text() == "↓ P5"
    assert "P1 · Front" in panel._ahead.toolTip()
    assert "P5 · <b>Ana</b>" in panel._behind.accessibleName()
    assert "&lt;b&gt;" in panel._behind.toolTip()
    panel._ahead.click()
    panel._behind.click()
    assert requests == [
        {"token": 123, "plid": 4, "view": 255},
        {"token": 123, "plid": 8, "view": 255},
    ]
    QTest.mousePress(panel._behind, Qt.MouseButton.LeftButton)
    frame["rows"][-1]["pos"] = 6
    panel.update_state(frame)
    QTest.mouseRelease(panel._behind, Qt.MouseButton.LeftButton)
    assert len(requests) == 2 and panel._behind.text() == "↓ P6"
    director.update(pending=4)
    panel.update_state(frame)
    assert not panel._ahead.isEnabled() and not panel._behind.isEnabled()
    director.update(target=4, ahead=8, behind=2, pending=None)
    panel.update_state(frame)
    assert not panel._ahead.isEnabled() and panel._behind.isEnabled()
    director.update(target=8, ahead=2, behind=None)
    panel.update_state(frame)
    assert panel._ahead.isEnabled() and not panel._behind.isEnabled()
    director.update(allowed=False)
    panel.update_state(frame)
    assert not panel._ahead.isEnabled() and not panel._behind.isEnabled()
    assert not panel._leader.isEnabled()


def test_the_views_of_lfs_and_the_shots_are_offered_and_only_confirmation_selects_one(panel, frame):
    requests = []
    panel.command.connect(requests.append)
    panel.update_state(frame)
    views = panel._views
    assert [(key, button.text()) for key, button in views.items()] == [
        (2, tr("TV")),
        (3, tr("Cockpit")),
        (0, tr("Chase")),
        (1, tr("Aerial")),
        (16, tr("Front")),
        (17, tr("Side")),
        (18, tr("Low")),
        (19, tr("Trackside")),
    ]
    assert [key for key, button in views.items() if button.isChecked()] == [2]
    # The shots that follow the car sit in a row of their own, under the views of LFS.
    assert [panel._shot_row.isAncestorOf(views[key]) for key in (1, 16, 17, 18, 19)] == [
        False,
        True,
        True,
        True,
        True,
    ]
    for key in (0, 1, 3, 16, 18, 17, 2):
        previous = frame["director"]["view"]
        views[key].click()
        assert requests.pop() == {"token": 123, "plid": 2, "view": key}
        assert views[previous].isChecked() and not views[key].isChecked()
        frame["director"]["view"] = key
        panel.update_state(frame)
        assert [i for i, button in views.items() if button.isChecked()] == [key]
    frame["director"]["view"] = None
    panel.update_state(frame)
    assert not any(button.isChecked() for button in views.values())
    assert not requests


@pytest.mark.parametrize("host", [False, True], ids=["floating", "studio"])
def test_hud_controls_follow_the_director_independently_of_the_driver(panel, frame, host):
    controls = StudioCamera() if host else panel
    requests = []
    controls.command.connect(requests.append)
    director = frame["director"]
    director.update(target=None, hud="tyres")
    try:
        controls.update_state(frame)
        QApplication.processEvents()
        assert controls._hud_row.isVisible()
        assert list(controls._hud) == ["tyres", "damage", "cycle", "off"]
        # A driver can return to the garage while others remain selectable.
        # The feed cannot show a native panel until a new car is on camera.
        assert controls._driver.isEnabled() and controls._driver.count() == 2
        for button in controls._hud.values():
            assert button.isVisible() and not button.isChecked() and not button.isEnabled()
            button.click()
        assert not requests
        director.update(target=4, hud="")
        controls.update_state(frame)
        assert not any(b.isChecked() for b in controls._hud.values())
        for mode, button in controls._hud.items():
            assert button.isVisible() and button.isEnabled()
            assert button.text() in button.accessibleName()
            assert button.fontMetrics().horizontalAdvance(button.text()) <= button.width() - 6
            button.click()
            assert requests.pop() == {"token": 123, "hud": mode}
            assert not button.isChecked()
            director["hud"] = mode
            controls.update_state(frame)
            assert [k for k, b in controls._hud.items() if b.isChecked()] == [mode]
        button = controls._hud["tyres"]
        QTest.mousePress(button, Qt.MouseButton.LeftButton)
        director.update(target=None)
        controls.update_state(frame)
        director.update(target=2)
        controls.update_state(frame)
        QTest.mouseRelease(button, Qt.MouseButton.LeftButton)
        assert not requests
        QTest.mousePress(button, Qt.MouseButton.LeftButton)
        director.update(token=124, hud="")
        controls.update_state(frame)
        QTest.mouseRelease(button, Qt.MouseButton.LeftButton)
        assert not requests
        director.update(allowed=False, hud="damage")
        controls.update_state(frame)
        assert controls._hud_row.isHidden()
        for button in controls._hud.values():
            assert not button.isChecked() and not button.isEnabled()
            button.click()
        assert not requests
    finally:
        if host:
            controls.close()
            controls.deleteLater()


def test_auto_only_changes_the_switch_and_manual_status_clears_below_alerts(panel, frame):
    director = frame["director"]
    frame["session"] = {"replay": True}
    director.update(auto=True, ahead=4)
    director["suggestions"].append({"id": 17, "plid": 4, "label": "Pit lane", "name": "Front"})

    def refresh():
        panel.update_state(frame)
        QApplication.processEvents()
        QApplication.processEvents()

    refresh()
    current, other = panel._alerts
    assert current.watch.isChecked() and current.watch.text() == tr("On camera")
    assert not other.watch.isChecked() and other.watch.text() == tr("Watch")
    assert current.watch.toolTip() == f"{tr('On camera')} · Rear"
    assert other.watch.toolTip() == f"{tr('Watch')} · Front"
    assert panel._auto.isChecked() and panel._idle.isHidden()
    heading = panel.findChild(QLabel, "heading")
    assert heading.geometry().right() < panel._speed.x()
    assert panel._speed.geometry().right() < panel._skins.x()
    assert panel._skins.geometry().right() < panel._auto.x()
    assert panel._driver.geometry().right() < panel._leader.x()
    assert panel._leader.geometry().right() < panel._ahead.x()
    assert panel._ahead.geometry().right() < panel._behind.x()
    origin = current.watch.mapTo(panel, QPoint())
    height = panel.height()
    alerts = panel._scroll.grab().toImage()
    director.update(auto=False)
    refresh()
    assert not panel._auto.isChecked() and panel._idle.isHidden()
    assert panel.height() == height and panel._scroll.grab().toImage() == alerts
    for text in ("Waiting for LFS · P1", "<b>Error</b>", "A" * 100):
        director.update(feedback=text)
        refresh()
        assert panel._idle.isVisible() and panel._idle.textFormat() == Qt.TextFormat.PlainText
        assert panel._idle.accessibleDescription() == text
        assert panel.height() > height and current.watch.mapTo(panel, QPoint()) == origin
    director.update(feedback="")
    refresh()
    assert panel.height() == height and panel._idle.isHidden() and not panel._idle.text()
    director.update(suggestions=[], feedback="Waiting for LFS")
    refresh()
    assert panel._idle.isVisible() and panel._idle.text() == "Waiting for LFS"
    frame["session"]["paused"] = True
    director.update(allowed=False)
    refresh()
    assert panel._idle.text() == tr("Paused")


def test_driver_popup_keeps_the_identity_through_overtakes_and_cancels_on_disconnect(panel, frame):
    requests = []
    panel.command.connect(requests.append)
    panel.update_state(frame)
    panel._driver.showPopup()
    frame["rows"].reverse()
    panel.update_state(frame)
    panel._driver.activated.emit(0)
    assert requests == [{"token": 123, "plid": 4, "view": 255}]
    frame["rows"][-1]["name"] = "Replacement"
    panel.update_state(frame)
    panel._driver.activated.emit(0)
    assert len(requests) == 1
    frame["director"]["allowed"] = False
    panel.update_state(frame)
    assert not panel._driver.view().isVisible()
    assert not panel._driver.isEnabled() and not panel._driver.count()
    assert panel._alerts[0].isHidden()
    assert not panel._auto.isEnabled() and not panel._leader.isEnabled()
    panel._views[0].click()
    panel._driver.activated.emit(0)
    panel.update_state({})
    assert len(requests) == 1


def test_switch_or_expiring_alert_between_press_and_release_cancels_the_click(panel, frame):
    requests = []
    panel.command.connect(requests.append)
    panel.update_state(frame)
    director = frame["director"]
    alert = panel._alerts[0]
    for button, change in (
        (panel._leader, {"leader": 2}),
        (panel._views[3], {"target": 4}),
        (panel._auto, {"token": 456}),
        (alert.watch, {"suggestions": [dict(director["suggestions"][0], id=17)]}),
        (alert.watch, {"suggestions": []}),
    ):
        QTest.mousePress(button, Qt.MouseButton.LeftButton)
        director.update(change)
        panel.update_state(frame)
        QTest.mouseRelease(button, Qt.MouseButton.LeftButton)
        assert not requests
    assert alert.isHidden() and not panel._idle.isHidden()


def test_dragging_back_onto_a_reassigned_alert_never_rearms_it(panel, frame):
    requests = []
    panel.command.connect(requests.append)
    panel.update_state(frame)
    QApplication.processEvents()
    button = panel._alerts[0].watch
    QTest.mousePress(button, Qt.MouseButton.LeftButton)
    QTest.mouseMove(button, QPoint(-12, 10))
    frame["director"]["suggestions"][0].update(id=88, plid=4, name="Front")
    panel.update_state(frame)
    QTest.mouseMove(button, QPoint(15, 9))
    QTest.mouseRelease(button, Qt.MouseButton.LeftButton)
    assert not requests
    QTest.mouseClick(button, Qt.MouseButton.LeftButton)
    assert requests == [{"token": 123, "plid": 4, "view": 255, "suggestion": 88}]


def test_unchanged_target_can_be_clicked_across_snapshots(panel, frame):
    requests = []
    panel.command.connect(requests.append)
    panel.update_state(frame)
    button = panel._alerts[0].watch
    QTest.mousePress(button, Qt.MouseButton.LeftButton)
    frame["director"]["suggestions"][0]["label"] = "Battle for P1 · 0.3 s"
    panel.update_state(frame)
    QTest.mouseRelease(button, Qt.MouseButton.LeftButton)
    assert requests == [{"token": 123, "plid": 2, "view": 255, "suggestion": 16}]


def test_skins_need_an_explicit_confirmation_for_the_current_paused_replay(panel, frame):
    requests, cuts = [], []
    panel.skins_requested.connect(requests.append)
    panel.command.connect(cuts.append)
    frame.update(session={"replay": False, "paused": True}, skin_token=41)
    panel.update_state(frame)
    assert panel._skins.isHidden()
    frame["session"].update(replay=True, paused=False)
    panel.update_state(frame)
    panel._skins.click()
    assert panel._skin_note.isVisible() and panel._skin_actions.isHidden()
    assert panel._skin_timer.isActive()
    panel._skin_confirm.click()
    assert not requests

    frame["session"]["paused"] = True
    frame["director"]["allowed"] = False
    for bad_token in (None, True, 0, -1, "41", 1.5):
        frame["skin_token"] = bad_token
        panel.update_state(frame)
        assert not panel._skins.isEnabled()
    frame["skin_token"] = 41
    panel.update_state(frame)
    panel._skins.click()
    assert panel._skin_actions.isVisible() and not panel._skin_timer.isActive()
    assert panel._skin_cancel.isDefault() and not panel._skin_confirm.isDefault()
    assert "LFS" in panel._skin_note.text()
    panel._skin_cancel.click()
    assert not requests and panel._skin_note.isHidden()
    panel._skins.click()
    frame["skin_token"] = 42
    panel.update_state(frame)
    assert panel._skin_actions.isHidden()
    panel._skin_confirm.click()
    assert not requests
    panel._skins.click()
    frame["session"]["paused"] = False
    panel.update_state(frame)
    panel._skin_confirm.click()
    assert not requests
    frame["session"]["paused"] = True
    panel.update_state(frame)
    panel._skins.click()
    panel.update_state(frame)
    panel._skin_confirm.click()
    panel._skin_confirm.click()
    assert requests == [42] and not cuts
    assert not panel._skins.isEnabled() and panel._skin_actions.isHidden()


def test_skin_status_is_temporary_and_never_promises_a_download(panel, frame):
    frame.update(session={"replay": True, "paused": True}, skin_token=2)
    for status, text in (
        ("sent", tr("Skin request sent to LFS.")),
        ("accepted", tr("LFS accepted the skin request.")),
        ("failed", tr("Skin request failed.")),
    ):
        frame["skin_status"] = status
        panel.update_state(frame)
        assert panel._skins.isEnabled() == (status == "failed")
        assert panel._skin_timer.isActive() and panel._skin_note.text() == text
        panel._skin_timer.timeout.emit()
        panel.update_state(frame)
        assert panel._skin_note.isHidden()
    panel._skins.click()
    panel.update_state({})
    assert panel._skin_actions.isHidden() and panel._skins.isHidden()


@pytest.mark.parametrize("label", ["Coches · Moderado · P12", "Object · Moderate · P12"])
def test_impact_detail_is_available_until_the_alert_changes(panel, frame, label):
    notice = frame["director"]["suggestions"][0]
    detail = "Moderate impact · 12 km/h"
    notice.update(label=label, kind="incident", detail=detail, name="W" * 24)
    panel.update_state(frame)
    alert = panel._alerts[0]
    assert alert.label.text() == label
    assert alert.label.toolTip() == alert.label.accessibleDescription() == detail
    del notice["detail"]
    panel.update_state(frame)
    assert not alert.label.toolTip() and not alert.label.accessibleDescription()


def test_five_colour_coded_alerts_fit_then_shrink_back_to_the_chosen_corner(panel, frame):
    requests = []
    panel.command.connect(requests.append)
    suggestions = frame["director"]["suggestions"]
    suggestions.clear()

    def refresh():
        panel.update_state(frame)
        QApplication.processEvents()
        QApplication.processEvents()

    refresh()
    area = panel.screen().availableGeometry()
    start = QPoint(area.left(), area.bottom() + 1 - panel.height())
    panel.move(start)
    idle_height = panel.height()
    kinds = ["battle", "pit", "incident", "track", "battle"]
    labels = ["Lucha por P31 · 0.87 s", "Boxes · P9", "Incidente · P4", "Aviso en pista", "Duel"]
    for i, (kind, label) in enumerate(zip(kinds, labels, strict=True)):
        suggestions.append({"id": i, "plid": 2, "kind": kind, "label": label, "name": "W" * 24})
    refresh()
    assert len(panel._alerts) == 5 and not panel._idle.isVisible()
    assert panel.height() > idle_height and area.contains(panel.geometry())
    colors = []
    bottom = -1
    for alert in panel._alerts:
        assert alert.isVisible() and alert.y() > bottom
        bottom = alert.geometry().bottom()
        assert panel.rect().contains(alert.mapTo(panel, alert.rect().bottomRight()))
        assert alert.label.geometry().right() < alert.name.x()
        assert alert.name.geometry().right() < alert.watch.x()
        assert alert.rect().contains(alert.watch.geometry())
        assert alert.name.text().endswith("…")
        colors.append(alert.label.palette().color(QPalette.ColorRole.WindowText).name())
    assert len(set(colors)) == 4 and colors[0] == colors[-1]
    panel._alerts[-1].watch.click()
    assert requests == [{"token": 123, "plid": 2, "view": 255, "suggestion": 4}]
    tall = panel.height()
    suggestions[:] = suggestions[1:2]
    refresh()
    assert idle_height < panel.height() < tall
    assert panel._alerts[0].label.palette().color(QPalette.ColorRole.WindowText).name() == colors[1]
    assert all(row.isHidden() for row in panel._alerts[1:])
    suggestions.clear()
    refresh()
    assert panel._idle.isVisible() and all(row.isHidden() for row in panel._alerts)
    assert panel.height() == idle_height and panel.pos() == start


def test_all_alerts_are_reachable_in_server_order_with_controls_always_visible(panel, frame):
    requests = []
    panel.command.connect(requests.append)
    area = panel.screen().availableGeometry()
    notices = frame["director"]["suggestions"]
    base = notices[0]
    notices[:] = [
        dict(base, id=i, label=f"Incident · P{i}", name="W" * 24)
        for i in range(1, area.height() // 15 + 10)
    ]

    def refresh():
        panel.update_state(frame)
        QApplication.processEvents()
        QApplication.processEvents()
        assert area.contains(panel.geometry())

    refresh()
    assert [row.label.text() for row in panel._alerts] == [n["label"] for n in notices]
    scroll = panel._scroll
    bar = scroll.verticalScrollBar()
    assert bar.isVisible() and bar.maximum() > 0
    assert scroll.horizontalScrollBar().maximum() == 0
    first = panel._alerts[0].watch
    # Even two different alerts for the same car must cancel the old click.
    QTest.mousePress(first, Qt.MouseButton.LeftButton)
    notices[0], notices[1] = notices[1], notices[0]
    refresh()
    QTest.mouseRelease(first, Qt.MouseButton.LeftButton)
    assert not requests

    top = panel._driver.mapTo(panel, QPoint())
    bar.setValue(bar.maximum())
    refresh()
    last = panel._alerts[-1].watch
    for corner in (last.rect().topLeft(), last.rect().bottomRight()):
        assert scroll.viewport().rect().contains(last.mapTo(scroll.viewport(), corner))
    assert panel._driver.mapTo(panel, QPoint()) == top and panel._auto.isVisible()
    QTest.mouseClick(last, Qt.MouseButton.LeftButton)
    assert requests == [{"token": 123, "plid": 2, "suggestion": notices[-1]["id"], "view": 255}]
    tall = panel.height()
    frame.update(session={"replay": True, "paused": True}, skin_token=15)
    refresh()
    panel._skins.click()
    refresh()
    assert panel._skin_confirm.isVisible()
    assert panel.rect().contains(
        panel._skin_confirm.mapTo(panel, panel._skin_confirm.rect().bottomRight())
    )
    panel._skin_cancel.click()

    notices[:] = notices[:6]
    refresh()
    assert panel.height() < tall and not bar.isVisible() and bar.value() == 0
    assert panel._alerts[5].isVisible() and panel._alerts[6].isHidden()
    notices.clear()
    refresh()
    assert scroll.isHidden() and panel._idle.isVisible()


def test_panel_closes_independently_and_remembers_being_moved(panel):
    closed = []
    panel.closed.connect(lambda: closed.append(True))
    panel.move(10, 10)
    QTest.mousePress(panel, Qt.MouseButton.LeftButton, pos=QPoint(15, 15))
    QTest.mouseMove(panel, QPoint(45, 50))
    QTest.mouseRelease(panel, Qt.MouseButton.LeftButton, pos=QPoint(15, 15))
    assert panel.pos() == QPoint(40, 45)
    panel.findChild(QPushButton, "close").click()
    assert closed == [True] and not panel.isVisible()
    reopened = CameraPanel()
    assert reopened.pos() == panel.pos()
    reopened.deleteLater()


@pytest.mark.parametrize("host", [False, True])
def test_the_trackside_view_needs_cameras_and_offers_to_do_without_the_one_on_air(
    panel, frame, host
):
    controls = StudioCamera() if host else panel
    controls.show()
    requests = []
    controls.command.connect(requests.append)
    controls.update_state(frame)
    track, row = controls._views[19], controls._beside_row
    skip, back = controls._beside_off, controls._beside_all
    assert controls._shot_row.isAncestorOf(track) and controls.isAncestorOf(row)
    assert not track.isEnabled() and not row.isVisible(), "a track without a road has no cameras"
    frame["director"]["track_cameras"] = [12, 0]
    controls.update_state(frame)
    assert track.isEnabled() and not row.isVisible(), "only while one of them is on air"
    track.click()
    assert requests.pop() == {"token": 123, "plid": 2, "view": 19}
    frame["director"]["view"] = 19
    controls.update_state(frame)
    assert row.isVisible() and skip.isEnabled() and not back.isEnabled()
    assert skip.text() == tr("Skip this camera")
    assert skip.toolTip() == tr(
        "For a camera with something in front of it: it is not used again on this track"
    )
    assert back.toolTip() == tr("Use again the cameras skipped on this track")
    skip.click()
    assert requests.pop() == {"token": 123, "track_cameras": "off"}
    frame["director"]["track_cameras"] = [11, 1]
    controls.update_state(frame)
    assert skip.isEnabled() and back.isEnabled()
    assert back.text() == tr("Use all again") + " (1)"
    back.click()
    assert requests.pop() == {"token": 123, "track_cameras": "all"}
    frame["director"]["track_cameras"] = [1, 11]
    controls.update_state(frame)
    assert not skip.isEnabled() and back.isEnabled(), "the last one stays"
    assert back.text() == tr("Use all again") + " (11)"
    frame["director"]["view"] = 16
    controls.update_state(frame)
    assert not row.isVisible() and not skip.isEnabled() and not back.isEnabled()
    frame["director"].update(view=19, allowed=False)
    controls.update_state(frame)
    assert not row.isVisible() and requests == []
    if host:
        controls.close()
        controls.deleteLater()
