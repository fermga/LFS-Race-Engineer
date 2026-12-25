"""The startup animation never controls the lifetime of the main window."""

import wave
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("pyqtgraph")

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QWidget

from lfs_telemetry.studio import startup_sound
from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.startup_splash import StartupSplash


@pytest.fixture
def sound(monkeypatch):
    backend = SimpleNamespace(
        SND_FILENAME=1, SND_ASYNC=2, SND_NODEFAULT=4, SND_NOSTOP=8, PlaySound=Mock()
    )
    monkeypatch.setattr(startup_sound, "winsound", backend)
    return backend.PlaySound


@pytest.fixture
def windows(sound):
    app = create_app([])
    window = QWidget()
    splash = StartupSplash()
    splash.show()
    app.processEvents()
    window.show()
    try:
        yield splash, window
    finally:
        splash.close()
        window.close()
        app.processEvents()


def test_splash_animates_the_mark_then_closes(windows, sound):
    splash, window = windows
    assert not splash.testAttribute(Qt.WidgetAttribute.WA_QuitOnClose)
    # The main window activates after the splash is shown and would cover it.
    assert splash.windowFlags() & Qt.WindowType.WindowStaysOnTopHint
    assert splash.windowFlags() & Qt.WindowType.WindowDoesNotAcceptFocus
    sound.assert_not_called()
    splash.reveal(window)
    motion = splash._animation
    assert 0 < motion.duration() <= 2000
    sound.assert_called_once()
    path, flags = sound.call_args.args
    assert flags == 15
    assert Path(path).name == "startup.wav"
    with wave.open(path) as clip:
        assert clip.getsampwidth() == 2
        duration_ms = 1000 * clip.getnframes() / clip.getframerate()
        assert motion.duration() - 50 <= duration_ms <= motion.duration()
        assert any(clip.readframes(clip.getnframes()))
        clip.setpos(clip.getnframes() - clip.getframerate() // 4)
        assert not any(clip.readframes(clip.getnframes()))
    frames = []
    for phase in (0, 0.15, 0.28, 0.41):
        motion.setCurrentTime(round(phase * motion.duration()))
        frames.append(splash.grab().toImage())
    assert all(frame != previous for i, frame in enumerate(frames) for previous in frames[:i])
    motion.setCurrentTime(motion.duration())
    assert not splash.isVisible()
    assert window.isVisible()


@pytest.mark.parametrize("early", [True, False])
def test_click_skips_the_splash_and_does_not_close_studio(windows, early, sound):
    splash, window = windows
    if not early:
        splash.reveal(window)
    QTest.mouseClick(splash, Qt.MouseButton.LeftButton)
    if early:
        splash.reveal(window)
        sound.assert_not_called()
    else:
        sound.assert_called_with(None, 0)
    assert not splash.isVisible()
    assert splash._animation.state() == splash._animation.State.Stopped
    assert window.isVisible()


@pytest.mark.parametrize("reason", ["disabled", "unsupported", "device error"])
def test_silent_launch_still_works(windows, sound, reason, monkeypatch):
    if reason == "disabled":
        startup_sound.set_enabled(False)
    elif reason == "unsupported":
        monkeypatch.setattr(startup_sound, "winsound", None)
    else:
        sound.side_effect = RuntimeError("no audio device")
    splash, window = windows
    splash.reveal(window)
    assert splash.isVisible()
    QTest.mouseClick(splash, Qt.MouseButton.LeftButton)
    assert sound.call_count == int(reason == "device error")
    assert window.isVisible()
