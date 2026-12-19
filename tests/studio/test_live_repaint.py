"""Repaint, and upload to VR, only what changed (OPT-14).

Every overlay window used to repaint with every snapshot (its ``ts``
always changes), and the VR mirror rendered and uploaded every visible
module 30 times a second although the data change 10 times at most. The
VR status parsed LFS's ``cfg.txt`` every second and a half.

The acceptance of the task is counted here: with static data, zero
repaints and zero VR uploads.
"""

from __future__ import annotations

import os
import sys

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from lfs_telemetry.app.capture_runner import CaptureRunner
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.signals import SignalBus
from lfs_telemetry.studio.vr import vr_mirror as vm
from lfs_telemetry.studio.vr.lfs_vr_mode import LfsVrModeReader
from lfs_telemetry.studio.widgets import live_modules as lm
from lfs_telemetry.studio.widgets.live_data_source import POLL_INTERVAL_MS, LiveDataSource
from lfs_telemetry.studio.widgets.live_tab import _MODULES, LiveTab
from lfs_telemetry.studio.widgets.race_dashboard_dock import RaceDashboardDock
from tests.studio import _fake_openvr
from tests.studio._live_fixtures import ManualClock, dispose, real_snapshot, show


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture()
def overlay(qapp):
    """Every module of the Live tab on screen, showing the real snapshot."""
    source = LiveDataSource()
    windows = {mid: show(factory(source, 0.85)) for mid, _label, factory in _MODULES}
    source.feed(real_snapshot())
    qapp.processEvents()
    try:
        yield source, windows
    finally:
        dispose(*windows.values())


def _counts(windows) -> dict[str, tuple[int, int]]:
    return {mid: (w.paint_count, w.content_revision) for mid, w in windows.items()}


def _repainted(before, after) -> set[str]:
    return {mid for mid in before if after[mid][0] != before[mid][0]}


def _feed_static(qapp, source, seconds: float = 3.0) -> None:
    """A capture whose car stands still: ten snapshots a second, only ``ts`` moves."""
    for n in range(int(seconds * 10)):
        source.feed(real_snapshot(ts=430_000.0 + n / 10))
        qapp.processEvents()


# ---------------------------------------------------------------------------
# Repaints
# ---------------------------------------------------------------------------


def test_static_data_repaints_nothing(qapp, overlay):
    source, windows = overlay
    before = _counts(windows)
    assert all(paints >= 1 for paints, _revision in before.values())

    _feed_static(qapp, source)

    assert _counts(windows) == before, "30 snapshots with the same content: 0 repaints"


def test_only_the_modules_that_show_a_change_repaint(qapp, overlay):
    source, windows = overlay

    before = _counts(windows)
    source.feed(real_snapshot(view_gear=3))
    qapp.processEvents()
    assert _repainted(before, _counts(windows)) == {"gear"}

    before = _counts(windows)
    changed = real_snapshot(view_gear=3)
    changed["traffic"]["blue_flag"] = True
    source.feed(changed)
    qapp.processEvents()
    assert _repainted(before, _counts(windows)) == {"flags"}

    # 47.29 % and 47.31 % are both shown as "47".
    before = _counts(windows)
    source.feed(dict(changed, view_fuel_pct=47.31))
    qapp.processEvents()
    assert _repainted(before, _counts(windows)) == set()

    # Out on the track with the limiter off, the pit limiter window shows the
    # limit and nothing of the speed: only the speed window follows it.
    before = _counts(windows)
    source.feed(dict(changed, view_fuel_pct=47.31, view_speed_kmh=31.0))
    qapp.processEvents()
    assert _repainted(before, _counts(windows)) == {"speed"}

    # In the pit lane it shows the speed against the limit, limiter or not.
    in_pits = real_snapshot(view_gear=3, view_fuel_pct=47.31, view_speed_kmh=31.0)
    in_pits["traffic"]["blue_flag"] = True
    next(row for row in in_pits["standings"] if row["view"])["in_pit"] = True
    source.feed(in_pits)
    qapp.processEvents()
    before = _counts(windows)
    source.feed(dict(in_pits, view_speed_kmh=36.0))
    qapp.processEvents()
    assert _repainted(before, _counts(windows)) == {"speed", "pit_limiter"}


def test_a_setting_or_a_resize_changes_the_picture(qapp, overlay):
    _source, windows = overlay
    rpm = windows["rpm"]
    before = (rpm.paint_count, rpm.content_revision)
    rpm.set_rpm_redline(9000)
    qapp.processEvents()
    assert rpm.paint_count == before[0] + 1
    assert rpm.content_revision > before[1]
    assert rpm._build_view() == ("4100", 4129 / 9000, "9000")

    revision = rpm.content_revision
    rpm.resize(rpm.width() + 40, rpm.height())
    qapp.processEvents()
    assert rpm.content_revision > revision


def test_pit_limiter_flashes_on_its_own_clock(qapp, overlay):
    source, windows = overlay
    win = windows["pit_limiter"]
    clock = ManualClock(now=100.0)
    win._clock = clock
    source.feed(real_snapshot(view_pit_limiter=True))
    qapp.processEvents()

    paints = win.paint_count
    for n in range(5):  # half a second of snapshots within one phase...
        source.feed(real_snapshot(view_pit_limiter=True, ts=1.0 + n))
        qapp.processEvents()
    assert win.paint_count == paints

    clock.now += 0.4  # ...and the next phase
    source.feed(real_snapshot(view_pit_limiter=True, ts=9.0))
    qapp.processEvents()
    assert win.paint_count == paints + 1


def test_session_window_chooses_its_type_without_measuring_the_texts(qapp):
    """It searched for the largest font in which its longest line fitted: three
    searches on every repaint, later remembered in a cache. A long name made
    everything else smaller, and one row alone was drawn larger than the header.

    The scale now goes by the size of the window and the number of rows, and
    by nothing that is written in them: a name that does not fit is cut.
    """
    source = LiveDataSource()
    win = show(lm.SessionInfoWindow(source))
    try:
        source.feed(real_snapshot())
        size = (win.width(), win.height())
        assert win._unit() == 1.0, "at the size the window gives itself, the size of the design"

        long_names = real_snapshot()
        long_names["standings"][0]["name"] = "A driver with a very long name indeed " * 3
        long_names["standings"][1]["name"] = "\u9234\u6728 \u4e00\u90ce"  # not in the font
        source.feed(long_names)
        assert (win.width(), win.height()) == size
        assert win._unit() == 1.0
        assert not win.render_to_image().isNull()
        assert not hasattr(lm.SessionInfoWindow, "_fit_font_pt"), "no font search is left"
    finally:
        dispose(win)


def test_session_window_shrinks_as_a_whole_when_the_user_makes_it_smaller(qapp):
    source = LiveDataSource()
    win = show(lm.SessionInfoWindow(source))
    try:
        source.feed(real_snapshot())
        width, height = win.width(), win.height()
        win.resize(width, height // 2)
        assert win._unit() == pytest.approx(0.5, abs=0.01), "half the height: half the scale"
        win.resize(width * 2, height * 2)
        assert win._unit() == pytest.approx(2.0, abs=0.01), (
            "twice the size: the same picture, twice"
        )
        # One row alone is drawn at the size of the rows of a full grid.
        source.feed(real_snapshot(standings=real_snapshot()["standings"][:1]))
        win.reset_size()
        assert win._unit() == 1.0
    finally:
        dispose(win)


# ---------------------------------------------------------------------------
# VR uploads
# ---------------------------------------------------------------------------


@pytest.fixture()
def mirrored(qapp, overlay, monkeypatch):
    """The whole overlay mirrored to a fake SteamVR, first frames uploaded."""
    source, windows = overlay
    openvr = _fake_openvr.install(monkeypatch)
    mirror = vm.VrMirror(provider=lambda: dict(windows))
    assert mirror.enable()
    mirror._tick()
    try:
        yield source, windows, mirror, openvr
    finally:
        mirror.shutdown()


def test_static_data_uploads_nothing_to_vr(qapp, mirrored):
    source, windows, mirror, openvr = mirrored
    assert len(openvr.overlay.uploads) == len(windows), "one first frame per module"
    paints = {mid: w.paint_count for mid, w in windows.items()}

    for n in range(30):  # three seconds: 10 snapshots and 30 mirror ticks a second
        source.feed(real_snapshot(ts=430_000.0 + n / 10))
        qapp.processEvents()
        for _ in range(3):
            mirror._tick()

    assert len(openvr.overlay.uploads) == len(windows), "0 uploads with static data"
    assert {mid: w.paint_count for mid, w in windows.items()} == paints, "and 0 renders"
    assert mirror.state == vm.STATE_ACTIVE


def test_only_the_changed_module_is_uploaded(qapp, mirrored):
    source, _windows, mirror, openvr = mirrored
    handle_of = {key.rsplit(".", 1)[-1]: handle for handle, key in openvr.overlay.created.items()}
    sent = len(openvr.overlay.uploads)

    source.feed(real_snapshot(view_gear=5))
    for _ in range(3):
        mirror._tick()

    new = openvr.overlay.uploads[sent:]
    assert [handle for handle, _w, _h in new] == [handle_of["gear"]]


def test_vr_follows_settings_resizes_and_visibility(qapp, mirrored):
    _source, windows, mirror, openvr = mirrored
    handle_of = {key.rsplit(".", 1)[-1]: handle for handle, key in openvr.overlay.created.items()}

    def new_uploads(action) -> list[int]:
        sent = len(openvr.overlay.uploads)
        action()
        qapp.processEvents()
        mirror._tick()
        mirror._tick()
        return [handle for handle, _w, _h in openvr.overlay.uploads[sent:]]

    assert new_uploads(lambda: windows["rpm"].set_rpm_redline(9000)) == [handle_of["rpm"]]
    assert new_uploads(lambda: windows["radar"].resize(260, 260)) == [handle_of["radar"]]

    # A module the user unticks is hidden in the headset too...
    assert new_uploads(windows["flags"].hide) == []
    assert openvr.overlay.hidden == [handle_of["flags"]]
    # ...and comes back, with a frame, when it is ticked again.
    shown_before = len(openvr.overlay.shown)
    assert new_uploads(windows["flags"].show) == [handle_of["flags"]]
    assert openvr.overlay.shown[shown_before:] == [handle_of["flags"]]


# ---------------------------------------------------------------------------
# cfg.txt
# ---------------------------------------------------------------------------


def _write_cfg(lfs_dir, body: str, *, age_s: float) -> None:
    cfg = lfs_dir / "cfg.txt"
    cfg.write_text(body, encoding="latin-1")
    stamp = cfg.stat().st_mtime - age_s
    os.utime(cfg, (stamp, stamp))


def test_cfg_txt_is_parsed_only_when_it_changes(tmp_path):
    lfs_dir = tmp_path / "LFS"
    lfs_dir.mkdir()
    _write_cfg(lfs_dir, "G3D_OPTIONS 0 0 0 0 2 1 1\n", age_s=60)
    reader = LfsVrModeReader(locate=lambda: lfs_dir)

    for _ in range(20):  # half a minute of status refreshes
        assert reader.read() == (True, ("OpenVR", 1))
    assert (reader.locates, reader.parses) == (1, 1)

    # LFS exits and rewrites the file: the headset is no longer selected.
    _write_cfg(lfs_dir, "G3D_OPTIONS 0 0 0 0 0 1 1\n", age_s=0)
    assert reader.read() == (True, None)
    assert reader.read() == (True, None)
    assert (reader.locates, reader.parses) == (1, 2)

    (lfs_dir / "cfg.txt").unlink()
    assert reader.read() == (False, None)
    _write_cfg(lfs_dir, "G3D_OPTIONS 0 0 0 0 2 0 1\n", age_s=0)
    assert reader.read() == (True, ("Oculus", 0))
    assert reader.locates == 2, "the folder is looked for again once cfg.txt went missing"


def test_reader_without_an_lfs_folder(tmp_path):
    reader = LfsVrModeReader(locate=lambda: None)
    assert reader.read() == (False, None)
    assert reader.read() == (False, None)
    assert reader.locates == 1
    reader.forget()
    reader.read()
    assert reader.locates == 2


def test_vr_status_refresh_does_not_parse_cfg_again(qapp, tmp_path, monkeypatch):
    lfs_dir = tmp_path / "LFS"
    lfs_dir.mkdir()
    _write_cfg(lfs_dir, "G3D_OPTIONS 0 0 0 0 2 1 1\n", age_s=60)
    _fake_openvr.install(monkeypatch)
    tab = LiveTab(CaptureRunner(), SignalBus())
    reader = tab._vr_mode_reader = LfsVrModeReader(locate=lambda: lfs_dir)
    try:
        tab._vr_enable.setChecked(True)
        for _ in range(10):
            tab._refresh_vr_status()
        assert "OpenVR" in tab._vr_status.text()
        assert (reader.locates, reader.parses) == (1, 1)
    finally:
        tab.shutdown()
        dispose(tab)


# ---------------------------------------------------------------------------
# Reader and dashboard
# ---------------------------------------------------------------------------


def test_file_is_polled_faster_than_it_is_written(qapp):
    assert 33 <= POLL_INTERVAL_MS <= 50
    assert LiveDataSource()._timer.interval() == POLL_INTERVAL_MS


def test_dashboard_restyles_a_tile_only_when_its_colour_changes(qapp):
    source = LiveDataSource()
    dock = show(RaceDashboardDock(CaptureRunner(), SignalBus(), source=source))
    try:
        source.feed(real_snapshot())
        tile = dock._w_fuel_pct
        assert f"font-size:{tile._size_pt}pt" in tile._value.styleSheet()

        calls: list[str] = []
        real = tile._value.setStyleSheet
        tile._value.setStyleSheet = lambda sheet: (calls.append(sheet), real(sheet))[1]
        for n in range(20):
            source.feed(real_snapshot(ts=float(n)))
        assert calls == []

        source.feed(real_snapshot(view_fuel_pct=3.0))  # critical: the colour changes
        assert len(calls) == 1
        assert f"font-size:{tile._size_pt}pt" in calls[0]
    finally:
        dock.shutdown()
        dispose(dock)


def test_small_moves_repaint_when_the_window_is_large_enough_to_show_them(qapp, overlay):
    """The dots are rounded to half a pixel of the window, whatever its size."""
    source, windows = overlay
    radar = windows["radar"]
    radar.set_radar_scale(5.0)

    def dot_x(x_m: float) -> float:
        snap = real_snapshot()
        snap["cars"][0].update(x=x_m, y=1.0, d=(x_m**2 + 1.0) ** 0.5)
        source.feed(snap)
        return radar._build_view()[0][0][0]

    radar.resize(220, 220)  # 5 m over 110 px: a pixel is 0.045 m
    assert dot_x(2.00) != dot_x(2.05)
    assert dot_x(2.000) == dot_x(2.004)

    radar.resize(600, 600)  # a pixel is 0.017 m
    assert dot_x(2.000) != dot_x(2.012)


def test_snapshot_a_module_cannot_read_is_shown_as_no_data(qapp, overlay, caplog):
    """It raised in the slot and the window kept its last picture, as if live."""
    source, windows = overlay
    gaps, radar, session = windows["gap_ahead"], windows["radar"], windows["session_info"]
    assert not gaps.is_stale and gaps._build_view()[3]

    broken = real_snapshot(traffic=["not", "a", "dict"])
    broken["cars"][0]["d"] = None
    broken["standings"][0]["laps_down"] = "two"
    with caplog.at_level("ERROR"):
        source.feed(broken)
        qapp.processEvents()
        source.feed(dict(broken, ts=1.0))
    for win in (gaps, radar, session):
        assert win.is_stale and win._snap == {}
        assert not win.render_to_image().isNull()
    assert not windows["gear"].is_stale, "the modules that can read it carry on"
    # Logged once per module, not once per snapshot.
    unreadable = sorted(mid for mid, win in windows.items() if win.is_stale)
    logged = sorted(r.args[0] for r in caplog.records if "cannot read" in r.getMessage())
    assert logged == unreadable
    assert {"gap_ahead", "radar", "session_info"} <= set(unreadable)

    source.feed(real_snapshot())
    assert not gaps.is_stale and gaps._build_view()[3]
