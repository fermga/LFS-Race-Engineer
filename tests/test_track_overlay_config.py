"""Reading and saving the user's track-image calibration (ERR-55).

``track_overlays.json`` is a file people open in a text editor. Whatever
they do to it, reading must not raise and saving must not destroy it.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

import pytest

from lfs_telemetry.telemetry.track import overlay
from lfs_telemetry.telemetry.track.overlay import (
    DEFAULT_CALIBRATION,
    OverlayCalibration,
    OverlayConfigError,
    load_overlay_calibrations,
    save_user_overlay_calibration,
    user_overlay_config_path,
)

USER_ENTRY = {"BL": {"scale": 1.25, "dx_m": 12.5, "dy_m": -3.0, "flip_y": False}}


@pytest.fixture
def no_bundled_config(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    """Only the user file counts: no bundled ``config/track_overlays.json``."""
    monkeypatch.setattr(overlay, "candidate_overlay_config_dirs", lambda: [tmp_path / "nowhere"])


def _write_user(data: bytes) -> Path:
    path = user_overlay_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


@pytest.mark.parametrize(
    "encoding",
    ["utf-8", "utf-8-sig", "utf-16", "utf-16-le", "utf-16-be", "utf-32"],
)
def test_user_file_is_read_in_every_encoding_json_allows(no_bundled_config, encoding):
    """Notepad's "Unicode" is UTF-16 with a byte-order mark."""
    _write_user(json.dumps(USER_ENTRY, indent=2).encode(encoding))
    cal = load_overlay_calibrations()["BL"]
    assert (cal.scale, cal.dx_m, cal.dy_m, cal.flip_y) == (1.25, 12.5, -3.0, False)


@pytest.mark.parametrize(
    "content",
    [
        b"",
        b"\xff\xfe\x00\xd8",  # a byte-order mark followed by half a character
        '{"BL": {"scale": 1.1}, "nota": "calibraci\xf3n"}'.encode("cp1252"),  # not UTF-8
        b'{"BL": {"scale": 1.1}',  # cut short
        b"[1, 2, 3]",
        b'"just a string"',
        b"null",
        b"\x00\x01\x02\x03 not text at all \xfe\xff",
        b"[" * 100_000,  # nesting deeper than the parser's recursion limit
    ],
    ids=[
        "empty",
        "broken-utf16",
        "cp1252",
        "truncated",
        "list",
        "string",
        "null",
        "binary",
        "too-deep",
    ],
)
def test_unreadable_user_file_is_ignored_logged_and_left_alone(no_bundled_config, caplog, content):
    path = _write_user(content)
    with caplog.at_level(logging.WARNING, logger=overlay.__name__):
        assert load_overlay_calibrations() == {}
    assert path.read_bytes() == content, "reading must never rewrite the user's file"
    assert any(str(path) in record.getMessage() for record in caplog.records)


def test_bundled_defaults_survive_an_unreadable_user_file(monkeypatch, tmp_path, caplog):
    bundled = tmp_path / "config"
    bundled.mkdir()
    (bundled / overlay.OVERLAY_CONFIG_FILENAME).write_text(
        json.dumps({"KY": {"dx_m": 7.0}}), encoding="utf-8"
    )
    monkeypatch.setattr(overlay, "candidate_overlay_config_dirs", lambda: [bundled])
    _write_user(b"\xff\xfe\x00\xd8")
    with caplog.at_level(logging.WARNING, logger=overlay.__name__):
        merged = load_overlay_calibrations()
    assert merged["KY"].dx_m == 7.0


@pytest.mark.parametrize(
    "field, value",
    [
        ("scale", None),
        ("scale", "1.2"),
        ("scale", 0),
        ("scale", -2.0),
        ("scale", True),
        ("scale", [1.0]),
        ("scale", float("nan")),
        ("scale", float("inf")),
        ("dx_m", "left a bit"),
        ("dy_m", {"m": 3}),
        ("dx_m", float("-inf")),
        ("flip_y", "yes"),
        ("flip_y", 1),
        ("flip_y", None),
    ],
)
def test_a_bad_field_falls_back_to_its_default_and_keeps_the_rest(
    no_bundled_config, caplog, field, value
):
    """``"scale": null`` used to raise ``TypeError`` while drawing the map."""
    entry = {"scale": 1.25, "dx_m": 12.5, "dy_m": -3.0, "flip_y": False}
    entry[field] = value
    _write_user(json.dumps({"BL": entry}).encode("utf-8"))  # NaN / Infinity: as Python writes them
    with caplog.at_level(logging.WARNING, logger=overlay.__name__):
        cal = load_overlay_calibrations()["BL"]
    expected = {"scale": 1.25, "dx_m": 12.5, "dy_m": -3.0, "flip_y": False}
    expected[field] = getattr(DEFAULT_CALIBRATION, field)
    assert {name: getattr(cal, name) for name in expected} == expected
    assert any(f"BL.{field}" in record.getMessage() for record in caplog.records)
    # Whatever was read can be turned into an extent without raising.
    extent = overlay.compute_overlay_extent_for_image((2560, 2560), cal)
    assert extent.width_m > 0 and extent.height_m > 0


def test_entries_that_are_not_objects_are_skipped(no_bundled_config, caplog):
    _write_user(json.dumps({"BL": 3, "as": {"dx_m": 4.0}, "KY": None, "note": "mine"}).encode())
    with caplog.at_level(logging.WARNING, logger=overlay.__name__):
        merged = load_overlay_calibrations()
    assert set(merged) == {"AS"}
    assert merged["AS"].dx_m == 4.0


# ---------------------------------------------------------------------------
# Saving
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "content",
    [
        b"\xff\xfe\x00\xd8",
        b'{"BL": {"scale": 1.1}',
        b"[1, 2, 3]",
        '{"nota": "calibraci\xf3n"}'.encode("cp1252"),
    ],
    ids=["broken-utf16", "truncated", "list", "cp1252"],
)
def test_saving_refuses_to_replace_a_file_it_could_not_read(content):
    path = _write_user(content)
    with pytest.raises(OverlayConfigError) as excinfo:
        save_user_overlay_calibration("BL", OverlayCalibration(dx_m=5.0))
    assert isinstance(excinfo.value, OSError)  # what the map dock reports to the user
    assert str(path) in str(excinfo.value)
    assert path.read_bytes() == content
    assert not path.with_suffix(path.suffix + ".tmp").exists()


def test_saving_keeps_everything_else_in_the_file():
    """Other environments, unknown fields and unrelated keys are written back."""
    original = {
        "as": {"dx_m": 4.0, "my_note": "measured on the long straight"},
        "bl": {"scale": 0.9, "my_note": "old"},
        "comment": "do not delete",
    }
    path = _write_user(json.dumps(original).encode("utf-16"))  # as Notepad would save it
    written = save_user_overlay_calibration("BL", OverlayCalibration(scale=1.5, dx_m=2.0))
    assert written == path
    stored = json.loads(path.read_bytes())
    assert stored["as"] == original["as"]
    assert stored["comment"] == "do not delete"
    assert "bl" not in stored, "one entry per environment, whatever its capitalisation was"
    assert stored["BL"]["scale"] == 1.5
    assert stored["BL"]["dx_m"] == 2.0
    assert stored["BL"]["my_note"] == "old"
    # ... and what was saved is what is loaded back.
    assert load_overlay_calibrations()["BL"].scale == 1.5


def test_saving_creates_the_file_when_there_is_none():
    path = user_overlay_config_path()
    assert not path.exists()
    save_user_overlay_calibration("ky", OverlayCalibration(dy_m=-1.5, flip_y=False))
    assert json.loads(path.read_text(encoding="utf-8"))["KY"]["dy_m"] == -1.5
    cal = load_overlay_calibrations()["KY"]
    assert (cal.dy_m, cal.flip_y) == (-1.5, False)
