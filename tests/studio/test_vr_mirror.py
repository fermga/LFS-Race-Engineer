"""VR mirror availability and the lifetime of conditional alerts."""

# ruff: noqa: E402 -- Qt is optional and needs an offscreen platform before import.

from __future__ import annotations

import os
import sys

import pytest

PySide6 = pytest.importorskip("PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.vr import vr_mirror as vm
from lfs_telemetry.studio.widgets.live_data_source import LiveDataSource
from lfs_telemetry.studio.widgets.live_modules import FlagsWindow
from tests.studio import _fake_openvr
from tests.studio._live_fixtures import ManualClock, dispose, real_snapshot, show


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture()
def no_openvr(monkeypatch, qapp):
    """Make ``import openvr`` fail, as on a machine without the package.

    The sink imports ``openvr`` when it is built, not when its module is
    loaded, so nothing needs reloading (reloading left two copies of
    every class in the process).
    """
    monkeypatch.setitem(sys.modules, "openvr", None)
    from lfs_telemetry.studio.vr import vr_mirror

    return vr_mirror


def test_mirror_enable_returns_false_without_openvr(no_openvr):
    mirror = no_openvr.VrMirror(provider=dict)
    try:
        assert mirror.enable() is False
        assert mirror.is_enabled is False
        assert mirror.is_available is False
    finally:
        mirror.shutdown()


def test_mirror_disable_is_safe_when_never_enabled(no_openvr):
    mirror = no_openvr.VrMirror(provider=dict)
    # disable() before enable() must not raise.
    mirror.disable()
    mirror.shutdown()


def test_mirror_provider_called_on_demand(no_openvr):
    """Even without VR, the provider isn't called until enable()."""
    calls = {"n": 0}

    def provider():
        calls["n"] += 1
        return {}

    mirror = no_openvr.VrMirror(provider=provider)
    try:
        assert calls["n"] == 0
        mirror.enable()  # returns False, never starts ticking
        assert calls["n"] == 0
    finally:
        mirror.shutdown()


def _shown_flag(key: str):
    source = LiveDataSource()
    win = show(FlagsWindow(source))
    source.feed(real_snapshot(traffic={key: True}))
    return win


@pytest.fixture()
def flags(qapp, monkeypatch):
    fake = _fake_openvr.install(monkeypatch)
    clock = ManualClock()
    windows = {"flags": _shown_flag("blue_flag")}
    mirror = vm.VrMirror(provider=lambda: windows, clock=clock)
    try:
        assert mirror.enable()
        mirror._tick()
        assert len(fake.overlay.shown) == 1
        yield mirror, windows, fake, clock
    finally:
        mirror.shutdown()
        dispose(*windows.values())


def test_hidden_flag_waits_for_a_successful_upload_before_reappearing(flags):
    mirror, windows, fake, clock = flags
    win, overlay = windows["flags"], fake.overlay
    handle = overlay.shown[0]
    win.hide()
    mirror._tick()
    assert overlay.hidden == [handle]
    win.show()
    win._source.feed(real_snapshot(traffic={"yellow_flag": True}))
    overlay.fail_upload = RuntimeError("frame rejected")
    mirror._tick()
    assert mirror.state == vm.STATE_FAILING
    assert overlay.shown == [handle], "the old blue flag must stay hidden"
    overlay.fail_upload = None
    clock.now += vm.RETRY_FIRST_S
    mirror._tick()
    assert overlay.shown == [handle, handle]
    assert len(overlay.uploads) == 2 and mirror.state == vm.STATE_ACTIVE


def test_replacing_a_window_with_the_same_revision_still_uploads_its_picture(flags):
    mirror, windows, fake, _clock = flags
    original = windows["flags"]
    windows["flags"] = _shown_flag("yellow_flag")
    dispose(original)
    assert windows["flags"].content_revision == original.content_revision
    mirror._tick()
    mirror._tick()
    assert len(fake.overlay.uploads) == 2
    assert len(fake.overlay.created) == 1


def test_failed_hide_retires_the_handle_and_creates_a_fresh_one_on_return(flags):
    mirror, windows, fake, _clock = flags
    overlay = fake.overlay
    handle = overlay.shown[0]
    overlay.fail_hide = RuntimeError("hide rejected")
    windows["flags"].hide()
    mirror._tick()
    assert overlay.destroyed == [handle] and not overlay.created
    assert mirror.state == vm.STATE_ACTIVE
    windows["flags"].show()
    windows["flags"]._source.feed(real_snapshot(traffic={"yellow_flag": True}))
    mirror._tick()
    assert len(overlay.shown) == 2 and overlay.shown[-1] != handle


def test_rejected_hide_and_destruction_close_the_session_instead_of_leaving_a_flag(flags):
    mirror, windows, fake, _clock = flags
    fake.overlay.fail_hide = RuntimeError("hide rejected")
    fake.overlay.fail_destroy = RuntimeError("destroy rejected")
    windows["flags"].hide()
    mirror._tick()
    assert mirror.state == vm.STATE_STOPPED and mirror.stop_reason == vm.REASON_FAILURES
    assert "destroy rejected" in mirror.last_error
    assert not fake.session_open
