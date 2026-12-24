"""Road cross-sections used by the Observer and live overlay, without Qt."""

from __future__ import annotations

import csv
import json
from dataclasses import replace

import numpy as np
import pytest

from lfs_telemetry.app_paths import racing_lines_dir
from lfs_telemetry.telemetry.map_markers import map_finish_index, map_split_indices, map_splits
from lfs_telemetry.telemetry.map_pits import map_pit_paths
from lfs_telemetry.telemetry.observer_feed import OUTLINE_POINTS, track_outline
from lfs_telemetry.telemetry.track import loader


def test_every_bundled_road_keeps_both_edges_at_every_node(monkeypatch):
    folder = racing_lines_dir()
    monkeypatch.setattr(loader, "candidate_racing_lines_dirs", lambda: [folder])
    manifest = json.loads((folder / "_manifest.json").read_text(encoding="utf-8"))
    tracks = {k: v for k, v in manifest["tracks"].items() if v["status"] == "ok"}
    assert len(tracks) >= 95
    assert set(tracks) == {p.name.removesuffix("_racing.csv") for p in folder.glob("*_racing.csv")}

    with (folder / "_racing_summary.csv").open(encoding="utf-8") as file:
        counts = {row["variant"]: int(row["n_pit_nodes"]) for row in csv.DictReader(file)}
    for code, layout in tracks.items():
        geometry = loader.cached_track_geometry(code)
        assert geometry is not None, code
        n = layout["n_nodes"]
        edges = geometry.drive_edges()
        assert edges is not None and edges.shape == (n, 2, 2), code
        assert np.isfinite(edges).all(), code
        width = np.linalg.norm(edges[:, 1] - edges[:, 0], axis=1)
        assert np.all(width > 0), code
        np.testing.assert_allclose(width, geometry.width_m, rtol=0, atol=1e-5, err_msg=code)

        # Check the sides against actual travel between adjacent nodes,
        # independently of the heading calculation. Open roads do not wrap.
        xy = geometry.xy
        travel = np.roll(xy, -1, axis=0) - np.roll(xy, 1, axis=0)
        if not layout["closed"]:
            travel[0], travel[-1] = xy[1] - xy[0], xy[-1] - xy[-2]
        offsets = edges - xy[:, None, :]
        cross = travel[:, 0, None] * offsets[:, :, 1] - travel[:, 1, None] * offsets[:, :, 0]
        # Some path nodes lie exactly on one edge.
        assert np.all(cross[:, 0] >= 0) and np.all(cross[:, 1] <= 0), code
        distance = np.linalg.norm(offsets, axis=2)
        np.testing.assert_allclose(distance, abs(geometry.drive_limits_m), atol=1e-6, err_msg=code)

        outline = track_outline(code)
        assert outline is not None and outline["closed"] is layout["closed"], code
        assert len(outline["xy"]) == len(outline["edges"]) == n, code
        # Web coordinates are rounded to centimetres, including the first
        # and last sections on the widest open layouts.
        for key, expected in (("xy", xy), ("edges", edges.reshape(n, 4))):
            np.testing.assert_allclose(outline[key], expected, rtol=0, atol=0.005001, err_msg=code)
        low, high = np.reshape(outline["bounds"], (2, 2))
        assert np.all(low <= edges) and np.all(edges <= high), code
        lanes = outline.get("pit_paths", [])
        assert len(lanes) <= 2 and sum(map(len, lanes)) == counts[code], code
        for lane in lanes:
            assert len(lane) >= 2 and np.isfinite(lane).all(), code
            assert np.all(low <= lane) and np.all(lane <= high), code
        if not counts[code]:
            assert "pit_paths" not in outline
        finish = map_finish_index(code, geometry)
        if code in ("AU3", "AU4"):
            assert finish == outline["finish_index"] == 79
            assert map_split_indices(code, geometry) == (57,)
        elif not geometry.closed:
            assert finish is None and outline["finish_index"] is None
            assert not map_split_indices(code, geometry)
            assert not map_splits(code, [5])
            continue
        else:
            assert finish == 0
        marks = map_split_indices(code, geometry)
        assert 1 <= len(marks) <= 3, code
        splits = map_splits(code, layout["split_nodes"])
        assert len(splits) == len(marks)
        for gate, index in zip(splits, marks, strict=True):
            assert [round(gate.x, 2), round(gate.y, 2)] == outline["xy"][index], code
        if geometry.closed:
            # Synthetic checkpoint IDs exercise the lookup, including on reversed
            # layouts. Actual timing lines always come from the session.
            rows = [n // 4, n // 2, 3 * n // 4]
            gates = map_splits(code, geometry.pth_node[rows].tolist())
            assert len(gates) == len(rows), code
            for gate, row in zip(gates, rows, strict=True):
                assert [round(gate.x, 2), round(gate.y, 2)] == outline["xy"][row], code


def test_timing_marks_do_not_transfer_to_a_different_or_incomplete_layout():
    geo = loader.cached_track_geometry("AS5")
    assert geo is not None
    assert map_split_indices("AS5", geo) == (177, 392, 725)
    assert not map_split_indices("AS5R", geo)
    assert not map_split_indices("AS5", replace(geo, pth_node=None))
    assert not map_split_indices("AS5", replace(geo, pth_node=np.roll(geo.pth_node, 1)))
    assert map_pit_paths("AS5", geo)
    assert not map_pit_paths("AS5R", geo)
    assert not map_pit_paths("AS5", replace(geo, pth_node=np.roll(geo.pth_node, 1)))
    assert not map_splits("AU3", [79])
    assert not map_splits("AU4", [80])


@pytest.mark.parametrize("finish", [[], [3, 5], 940.0])
def test_bad_optional_finish_metadata_cannot_break_the_map(tmp_path, monkeypatch, finish):
    geo = loader.cached_track_geometry("AS5")
    assert geo is not None
    table = tmp_path / "AS5_racing.csv"
    monkeypatch.setattr(loader, "find_racing_line_csv", lambda code: table)
    entry = {"n_nodes": geo.num_nodes, "finish_node": finish}
    layout = dict(entry, closed=True, status="ok", split_nodes=[93, 308, 641])
    pits = dict(entry, paths=[[[0, 0], [1, 1]]])
    (tmp_path / "_manifest.json").write_text(json.dumps({"tracks": {"AS5": layout}}))
    (tmp_path / "_pit_paths.json").write_text(json.dumps({"AS5": pits}))
    assert not map_pit_paths("AS5", geo)
    assert not map_split_indices("AS5", geo)
    assert map_finish_index("AS5", geo) == 0


@pytest.mark.parametrize("point", ["12", [False, 1], ["1", 1], [1], [1, 2, 3], [1, float("inf")]])
def test_corrupt_pit_point_does_not_draw_a_false_lane(tmp_path, monkeypatch, point):
    geo = loader.cached_track_geometry("AS5")
    assert geo is not None
    monkeypatch.setattr(loader, "find_racing_line_csv", lambda code: tmp_path / "AS5_racing.csv")
    entry = {"n_nodes": geo.num_nodes, "finish_node": 940, "paths": [[point, [1, 1]]]}
    (tmp_path / "_pit_paths.json").write_text(json.dumps({"AS5": entry}))
    assert not map_pit_paths("AS5", geo)


@pytest.mark.parametrize("finish", [-1, 79])
def test_open_pit_path_requires_a_matching_catalogue_and_keeps_its_ends(
    tmp_path, monkeypatch, finish
):
    base = loader.cached_track_geometry("AU3")
    assert base is not None and not base.closed
    geo = replace(base, track="XX4")
    table = tmp_path / "XX4_racing.csv"
    monkeypatch.setattr(loader, "find_racing_line_csv", lambda code: table)
    entry = {"n_nodes": geo.num_nodes, "finish_node": finish}
    path = [[1, 2], [3, 5], [7, 11]]
    pits = dict(entry, paths=[path])
    layout = dict(entry, closed=False, status="ok")
    (tmp_path / "_pit_paths.json").write_text(json.dumps({"XX4": pits}))
    (tmp_path / "_manifest.json").write_text(json.dumps({"tracks": {"XX4": layout}}))
    assert map_pit_paths("XX4", geo) == (((1, 2), (3, 5), (7, 11)),)
    assert not map_pit_paths("XX5", geo)
    assert not map_pit_paths("XX4", replace(geo, closed=True))


@pytest.mark.parametrize("declared", [None, 31])
def test_open_pit_path_does_not_guess_a_missing_or_mismatched_finish(
    tmp_path, monkeypatch, declared
):
    geo = loader.cached_track_geometry("AU3")
    assert geo is not None and not geo.closed
    monkeypatch.setattr(loader, "find_racing_line_csv", lambda code: tmp_path / "AU3_racing.csv")
    pits = {"n_nodes": geo.num_nodes, "finish_node": 79, "paths": [[[1, 2], [3, 5]]]}
    (tmp_path / "_pit_paths.json").write_text(json.dumps({"AU3": pits}))
    if declared is not None:
        entry = {"status": "ok", "closed": False, "finish_node": declared, "n_nodes": geo.num_nodes}
        (tmp_path / "_manifest.json").write_text(json.dumps({"tracks": {"AU3": entry}}))
    assert not map_pit_paths("AU3", geo)


def test_rockingham_finish_is_offset_from_the_reference_path():
    outline = track_outline("RO1")
    assert outline["edges"][0] == pytest.approx([-271.52, -59.45, -288.50, -65.54], abs=0.01)
    left, right = np.reshape(outline["edges"][0], (2, 2))
    origin = outline["xy"][0]
    assert np.linalg.norm(left - origin) == pytest.approx(15.844, abs=0.01)
    assert np.linalg.norm(right - origin) == pytest.approx(2.2, abs=0.01)
    assert np.linalg.norm((left + right) / 2 - origin) == pytest.approx(6.822, abs=0.01)


@pytest.mark.parametrize(
    "damage",
    ["legacy", "missing_right", "nonfinite", "wrong_side", "width", "heading", "truncated"],
)
def test_unusable_sections_leave_a_finite_legacy_outline(monkeypatch, damage):
    path = racing_lines_dir() / "AS5_racing.csv"
    table = loader.read_racing_table(path)
    if damage == "legacy":
        table = table.drop(columns=["drive_left_m", "drive_right_m"])
    elif damage == "missing_right":
        table = table.drop(columns=["drive_right_m"])
    elif damage == "nonfinite":
        table.loc[5, "drive_right_m"] = np.inf
    elif damage == "wrong_side":
        # Keep the width correct while putting both edges to the right.
        table.loc[5, "drive_left_m"] = 1.0
        table.loc[5, "drive_right_m"] = table.loc[5, "width_m"] + 1
    elif damage == "width":
        table.loc[5, "width_m"] += 1
    elif damage == "heading":
        table.loc[5, "heading_rad"] = np.nan
    monkeypatch.setattr(loader, "read_racing_table", lambda path: table)
    geometry = loader.load_track_geometry("AS5", path=path)
    assert geometry is not None
    if damage == "truncated":
        geometry = replace(geometry, drive_limits_m=geometry.drive_limits_m[:-1])
    assert geometry.drive_edges() is None

    monkeypatch.setattr(loader, "cached_track_geometry", lambda code: geometry)
    outline = track_outline("AS5")
    assert outline["closed"] and "edges" not in outline
    step = max(1, geometry.num_nodes // OUTLINE_POINTS)
    np.testing.assert_allclose(outline["xy"], geometry.xy[::step], rtol=0, atol=0.005001)
    assert outline["width"] > 0
    json.dumps(outline, allow_nan=False)
