"""The map derives its theoretical line from the corridor, never from a saved lap."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.studio.widgets import racing_line_loader as loader
from lfs_telemetry.telemetry.track.racing_line import compute_geometric_line
from lfs_telemetry.telemetry.track.segments import segment_track
from tests.track_scenes import make_track

_CATALOGUE = Path(__file__).resolve().parents[2] / "src/lfs_telemetry/data/racing_lines"


def test_closed_line_uses_only_geometry_and_closes_at_the_finish(tmp_path, monkeypatch):
    track = make_track(tmp_path, height=lambda angle: 12 * np.sin(angle))
    expected = compute_geometric_line(track.profile, segment_track(track.profile)).line_xy
    table = pd.read_csv(track.table_path)
    # A perfectly readable but unrelated stored line must make no difference.
    ignored = {"x_line_m", "y_line_m", "offset_m", "v_target_ms", "v_target_kmh"}
    for column in ignored:
        table[column] = 12345.0
    table.to_csv(track.table_path, index=False)
    read = loader.read_racing_table

    def geometry_only(path, *, columns=None):
        assert columns is not None and ignored.isdisjoint(columns)
        return read(path, columns=columns)

    monkeypatch.setattr(loader, "read_racing_table", geometry_only)
    line = loader.load_theoretical_line(track.table_path)
    assert line.values == []
    assert line.points[-1] == line.points[0]
    np.testing.assert_allclose(line.points[:-1], expected, atol=1e-8)
    assert not np.allclose(expected, track.profile.pos[:, :2])
    table.drop(columns=list(ignored)).to_csv(track.table_path, index=False)
    assert loader.load_theoretical_line(str(track.table_path)) == line


def test_open_straight_centres_on_an_asymmetric_corridor_without_joining_ends(tmp_path):
    path = tmp_path / "open.csv"
    x = np.arange(0.0, 100.0, 10.0)
    table = pd.DataFrame(
        {
            "s_m": x,
            "lap_length_m": x[-1],
            "x_center_m": x,
            "y_center_m": 4.0,
            "z_center_m": 0.0,
            "heading_rad": 0.0,
            "curvature_1_per_m": 0.0,
            "radius_m": 1e6,
            "slope_pct": 0.0,
            "drive_left_m": -2.0,
            "drive_right_m": 10.0,
            "limit_left_m": -3.0,
            "limit_right_m": 11.0,
        }
    )
    table.to_csv(path, index=False)
    line = loader.load_theoretical_line(path)
    # Facing east, the middle is four metres to the right (south).
    np.testing.assert_allclose(line.points, np.column_stack((x, np.zeros_like(x))), atol=1e-8)


def test_no_fallback_to_a_stored_line_or_an_incomplete_corridor(tmp_path):
    path = tmp_path / "missing.csv"
    assert loader.load_theoretical_line(path).is_empty
    path.write_text("x_line_m,y_line_m\n1,2\n3,4\n", encoding="utf-8")
    assert loader.load_theoretical_line(path).is_empty
    track = make_track(tmp_path)
    data = pd.read_csv(track.table_path)
    for field, value in (
        ("s_m", 0.0),
        ("lap_length_m", -1.0),
        ("drive_right_m", -50.0),
        ("heading_rad", np.inf),
    ):
        broken = data.copy()
        broken.loc[3, field] = value
        broken.to_csv(path, index=False)
        assert loader.load_theoretical_line(path).is_empty, field


@pytest.mark.skipif(not _CATALOGUE.is_dir(), reason="track catalogue not installed")
def test_theoretical_line_follows_every_bundled_corridor():
    summary = pd.read_csv(_CATALOGUE / "_racing_summary.csv")
    for track in summary.itertuples(index=False):
        path = _CATALOGUE / f"{track.variant}_racing.csv"
        line = loader.load_theoretical_line(path)
        if track.status != "ok":
            assert line.is_empty, track.variant
            continue
        assert len(line.points) == track.n_nodes + int(track.closed), track.variant
        if track.closed:
            assert line.points[-1] == line.points[0], track.variant
        frame = pd.read_csv(
            path,
            usecols=["heading_rad", "x_center_m", "y_center_m", "drive_left_m", "drive_right_m"],
        )
        xy = np.asarray(line.points[: track.n_nodes])
        delta = xy - frame[["x_center_m", "y_center_m"]].to_numpy()
        right = np.column_stack((np.sin(frame.heading_rad), -np.cos(frame.heading_rad)))
        offset = (delta * right).sum(axis=1)
        np.testing.assert_allclose(delta, offset[:, None] * right, atol=1e-8)
        assert (offset >= frame.drive_left_m - 1e-6).all(), track.variant
        assert (offset <= frame.drive_right_m + 1e-6).all(), track.variant
