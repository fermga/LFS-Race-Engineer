"""An F1 car passes when Studio opens on Windows, and nothing waits for it."""

from __future__ import annotations

import wave
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

pytest.importorskip("PySide6")

from lfs_telemetry.studio import startup_sound


@pytest.fixture
def speaker(monkeypatch):
    """Replaces the sound functions of Windows: no test may be heard."""
    backend = SimpleNamespace(
        SND_FILENAME=1, SND_ASYNC=2, SND_NODEFAULT=4, SND_NOSTOP=8, PlaySound=Mock()
    )
    monkeypatch.setattr(startup_sound, "winsound", backend)
    return backend.PlaySound


def test_the_car_passes_in_the_background_and_fades_away(speaker):
    startup_sound.play()
    speaker.assert_called_once()
    path, flags = speaker.call_args.args
    assert Path(path).name == "startup.wav"
    # Asynchronous, with no Windows alert in its place and never over another sound.
    assert flags == 15
    with wave.open(path) as clip:
        assert clip.getsampwidth() == 2
        assert 1.5 < clip.getnframes() / clip.getframerate() <= 2
        assert any(clip.readframes(clip.getnframes()))
        clip.setpos(clip.getnframes() - clip.getframerate() // 4)
        assert not any(clip.readframes(clip.getnframes()))


def test_the_sound_stays_off_until_it_is_turned_on_again(speaker):
    startup_sound.set_enabled(False)
    startup_sound.play()
    speaker.assert_not_called()
    startup_sound.set_enabled(True)
    startup_sound.play()
    speaker.assert_called_once()


@pytest.mark.parametrize("failure", [OSError, RuntimeError, None])
def test_studio_opens_even_if_the_sound_cannot_play(speaker, failure, monkeypatch):
    if failure is None:  # not on Windows
        monkeypatch.setattr(startup_sound, "winsound", None)
    else:
        speaker.side_effect = failure("no audio device")
    startup_sound.play()
    assert speaker.call_count == int(failure is not None)
