"""The generator ``scripts/racing_line_view.py`` on a synthetic LFS data folder.

The tables, the summary and the manifest need no matplotlib (only the
renders do), so these tests run on CI with files built in memory.
"""

from __future__ import annotations

import importlib.util
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from lfs_telemetry.telemetry.track.loader import (
    RACING_TABLE_COLUMNS,
    load_node_distances,
    load_track_geometry,
)
from tests.track_builders import build_knw, build_pin, build_pth, circle_xyz, straight_xyz

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "racing_line_view.py"


@pytest.fixture(scope="module")
def script():
    spec = importlib.util.spec_from_file_location("racing_line_view_under_test", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def lfs_data(tmp_path: Path) -> dict[str, Path]:
    """A tiny "install": two circuits, an empty layout, an open path, one .knw."""
    smx = tmp_path / "smx"
    knw = tmp_path / "knw"
    out = tmp_path / "racing_lines"
    smx.mkdir()
    knw.mkdir()
    ring = circle_xyz(100.0, 100)
    (smx / "XX1.pth").write_bytes(build_pth(ring, finish_node=40, split_nodes=(65, 20)))
    (smx / "XX2.pth").write_bytes(
        build_pth(circle_xyz(60.0, 80), finish_node=7, drive_left=-2.0, drive_right=9.0)
    )
    (smx / "XX3.pth").write_bytes(build_pth(np.zeros((0, 3)), loop=False))
    pit = straight_xyz((0.0, 10.0, 0.0), (0.0, 60.0, 0.0), 6)
    (smx / "XX4.pth").write_bytes(
        build_pth(straight_xyz((0.0, 0.0, 0.0), (490.0, 0.0, 0.0), 50), pit0_xyz=pit, loop=False)
    )
    (smx / "XX.pin").write_bytes(build_pin(4, -200.0, 600.0, -200.0, 200.0))
    segments = [(0, 80, 20, 0.0, 1.5), (0, 20, 50, 0.0, -1.0), (0, 50, 80, 0.0, 0.5)]
    (knw / "XX1_FBM.knw").write_bytes(build_knw(pth_nodes=100, segments=segments))
    return {"smx": smx, "knw": knw, "out": out}


def _run(script, data: dict[str, Path], *args: str) -> int:
    return script.main(
        [
            *args,
            "--smx-dir",
            str(data["smx"]),
            "--knw-dir",
            str(data["knw"]),
            "--out",
            str(data["out"]),
        ]
    )


def test_all_writes_tables_summary_and_manifest_without_matplotlib(script, lfs_data):
    assert _run(script, lfs_data, "--all", "--no-png") == 0
    out = lfs_data["out"]
    assert sorted(p.name for p in out.iterdir()) == [
        "XX1_racing.csv",
        "XX2_racing.csv",
        "XX4_racing.csv",
        "_manifest.json",
        "_pit_paths.json",
        "_racing_summary.csv",
    ]
    pits = json.loads((out / "_pit_paths.json").read_text(encoding="utf-8"))
    assert set(pits) == {"XX4"}
    assert pits["XX4"]["n_nodes"] == 50
    assert pits["XX4"]["paths"] == [[[0, y] for y in range(10, 61, 10)]]

    summary = pd.read_csv(out / "_racing_summary.csv")
    assert tuple(summary.columns) == script.SUMMARY_COLUMNS
    assert summary["variant"].tolist() == ["XX1", "XX2", "XX3", "XX4"]
    assert summary["status"].tolist() == ["ok", "ok", "empty", "ok"]
    # The empty layout used to turn every count into a float (294.0).
    for col in script.SUMMARY_INT_COLUMNS:
        assert summary[col].dtype == np.int64, col
    assert summary["n_nodes"].tolist() == [100, 80, 0, 50]
    assert summary["n_pit_nodes"].tolist() == [0, 0, 0, 6]
    assert summary["finish_node"].tolist() == [40, 7, -1, -1]
    assert summary["env_layout_count"].tolist() == [4, 4, 4, 4]
    assert summary["closed"].tolist() == [True, True, False, False]
    by_variant = summary.set_index("variant")
    assert by_variant.loc["XX1", "line_source"] == "knw:FBM"
    assert by_variant.loc["XX2", "line_source"] == "heuristic"
    assert by_variant.loc["XX4", "length_m"] == pytest.approx(490.0)
    assert by_variant.loc["XX1", "length_m"] == pytest.approx(2 * np.pi * 100.0, rel=1e-3)
    assert pd.isna(by_variant.loc["XX3", "length_m"])

    # Every table has the documented columns and as many rows as the summary says.
    for variant in ("XX1", "XX2", "XX4"):
        table = pd.read_csv(out / f"{variant}_racing.csv")
        assert tuple(table.columns) == RACING_TABLE_COLUMNS
        assert len(table) == by_variant.loc[variant, "n_nodes"]
        assert load_track_geometry(variant, path=out / f"{variant}_racing.csv") is not None
        assert load_node_distances(variant, path=out / f"{variant}_racing.csv") is not None
    xx1 = pd.read_csv(out / "XX1_racing.csv")
    assert xx1["pth_node"].iloc[0] == 40
    # LF line endings on every platform (the files are committed).
    for name in ("XX1_racing.csv", "_racing_summary.csv", "_manifest.json"):
        assert b"\r" not in (out / name).read_bytes(), name
    # The .knw targets are applied on their raw nodes: +1.5 m at node 20.
    assert xx1.set_index("pth_node").loc[20, "offset_m"] == pytest.approx(1.5, abs=0.1)


def test_tables_are_written_with_nine_significant_digits(script, lfs_data):
    """Stable text: the last bits of a float must not reach the committed files."""
    assert _run(script, lfs_data, "--all", "--no-png") == 0
    out = lfs_data["out"]
    number = re.compile(r"^-?(\d+)(?:\.(\d+))?(?:e[-+]\d+)?$")
    checked = 0
    for name in ("XX1_racing.csv", "XX2_racing.csv", "_racing_summary.csv"):
        for line in (out / name).read_text(encoding="utf-8").splitlines()[1:]:
            for field in line.split(","):
                match = number.match(field)
                if not match or match.group(2) is None:
                    continue
                digits = (match.group(1) + match.group(2)).lstrip("0")
                assert len(digits) <= 9, (name, field)
                checked += 1
    assert checked > 1000
    # Nothing the loader needs is lost: a path node stored by LFS as a 32-bit
    # float comes back exactly.
    table = pd.read_csv(out / "XX1_racing.csv")
    ring = circle_xyz(100.0, 100).astype(np.float32)
    row_of_node_0 = table.set_index("pth_node").loc[0]
    assert np.float32(row_of_node_0["x_center_m"]) == ring[0, 0]
    assert np.float32(row_of_node_0["y_center_m"]) == ring[0, 1]


def test_manifest_records_where_the_tables_came_from(script, lfs_data):
    assert _run(script, lfs_data, "--all", "--no-png", "--mu-lat", "1.3") == 0
    manifest = json.loads((lfs_data["out"] / "_manifest.json").read_text(encoding="utf-8"))
    assert manifest["format"] == 1
    assert manifest["generator"]["script"] == "scripts/racing_line_view.py"
    assert isinstance(manifest["generator"]["commit"], str) and manifest["generator"]["commit"]
    assert "dirty" in manifest["generator"]
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", manifest["generated_utc"])
    assert manifest["source"] == {
        "lfs_version": None,  # no source version supplied
        "pth_files": 4,
        "pth_version_revision_minirev": [[0, 252, 9]],
        "knw_car": "FBM",
        "knw_lines": 1,
        "knw_file_versions": {"0x0700": 1},
        "heuristic_lines": 2,
    }
    params = manifest["parameters"]
    assert params["mu_lat"] == 1.3
    assert params["mu_long"] == 1.2
    assert params["knw_car"] == "FBM"
    assert params["line_source"] == "auto"
    assert list(manifest["tracks"]) == ["XX1", "XX2", "XX3", "XX4"]
    assert manifest["tracks"]["XX1"] == {
        "status": "ok",
        "line_source": "knw:FBM",
        "closed": True,
        "n_nodes": 100,
        "finish_node": 40,
        "split_nodes": [65, 20],
        "pth_version": 0,
        "pth_revision": 252,
        "pth_mini_rev": 9,
        "knw_version": "0x0700",
    }
    assert manifest["tracks"]["XX3"]["status"] == "empty"
    assert "knw_version" not in manifest["tracks"]["XX2"]


@pytest.mark.parametrize("version", [None, "0.8D"])
def test_manifest_uses_only_the_supplied_version(script, tmp_path: Path, monkeypatch, version):
    """Copied track files can sit under an unrelated README."""
    lfs = tmp_path / "LFS"
    smx = lfs / "data" / "smx"
    smx.mkdir(parents=True)
    (lfs / "README.txt").write_text(
        "Live for Speed 0.8C\n===================\n", encoding="latin-1"
    )
    (smx / "XX1.pth").write_bytes(build_pth(circle_xyz(100.0, 100), finish_node=40))
    original_open = Path.open

    def checked_open(path, *args, **kwargs):
        assert path != lfs / "README.txt"
        return original_open(path, *args, **kwargs)

    monkeypatch.setattr(Path, "open", checked_open)
    out = tmp_path / "out"
    args = ["--all", "--no-png", "--smx-dir", str(smx), "--knw-dir", str(lfs / "data" / "knw")]
    if version is not None:
        args.extend(["--lfs-version", version])
    assert script.main([*args, "--out", str(out)]) == 0
    manifest = json.loads((out / "_manifest.json").read_text(encoding="utf-8"))
    assert manifest["source"]["lfs_version"] == version
    assert manifest["source"]["knw_file_versions"] == {}


def test_single_variant_run_updates_its_row_and_keeps_the_rest(script, lfs_data):
    """A one-track run used to leave the summary describing the old file."""
    assert _run(script, lfs_data, "--all", "--no-png") == 0
    out = lfs_data["out"]
    before = pd.read_csv(out / "_racing_summary.csv").set_index("variant")
    assert _run(script, lfs_data, "XX2", "--no-png", "--mu-lat", "0.7") == 0
    after = pd.read_csv(out / "_racing_summary.csv")
    assert after["variant"].tolist() == ["XX1", "XX2", "XX3", "XX4"]
    for col in script.SUMMARY_INT_COLUMNS:
        assert after[col].dtype == np.int64, col
    after = after.set_index("variant")
    assert after.loc["XX2", "v_min_kmh"] < before.loc["XX2", "v_min_kmh"]  # less grip
    assert after.loc["XX1", "v_min_kmh"] == before.loc["XX1", "v_min_kmh"]
    assert after.loc["XX1", "line_source"] == "knw:FBM"
    manifest = json.loads((out / "_manifest.json").read_text(encoding="utf-8"))
    assert manifest["parameters"]["mu_lat"] == 1.4  # the full run
    assert manifest["tracks"]["XX2"]["regenerated"]["parameters"]["mu_lat"] == 0.7
    assert "regenerated" not in manifest["tracks"]["XX1"]


def test_knw_made_for_another_path_falls_back_to_the_heuristic_line(script, lfs_data, capsys):
    (lfs_data["knw"] / "XX2_FBM.knw").write_bytes(build_knw(pth_nodes=100))  # XX2 has 80 nodes
    assert _run(script, lfs_data, "XX2", "--no-png") == 0
    summary = pd.read_csv(lfs_data["out"] / "_racing_summary.csv").set_index("variant")
    assert summary.loc["XX2", "line_source"] == "heuristic"
    assert "do not belong together" in capsys.readouterr().err
    # Asking for the .knw line explicitly reports the mismatch instead.
    assert _run(script, lfs_data, "XX2", "--no-png", "--line-source", "knw") == 0
    summary = pd.read_csv(lfs_data["out"] / "_racing_summary.csv").set_index("variant")
    assert summary.loc["XX2", "status"] == "knw-mismatch-FBM"


def test_knw_lines_are_not_called_heuristic(script):
    assert script.line_label("knw:FBM") == "AI line of FBM (.knw)"
    assert "heuristic" not in script.line_label("knw:XFG")
    assert script.line_label("heuristic") == "heuristic line"


def test_render_titles_name_the_line_source(script, lfs_data, monkeypatch):
    pytest.importorskip("matplotlib")
    from matplotlib.figure import Figure

    titles: list[str] = []
    original = Figure.savefig

    def recording_savefig(self, *args, **kwargs):
        titles.append(self.axes[0].get_title())
        titles.append(self.get_suptitle())
        return original(self, *args, **kwargs)

    monkeypatch.setattr(Figure, "savefig", recording_savefig)
    assert _run(script, lfs_data, "--all") == 0
    out = lfs_data["out"]
    for variant in ("XX1", "XX2", "XX4"):
        assert (out / f"{variant}_racing.png").stat().st_size > 5000
    xx1_title, xx1_sup, xx2_title = titles[0], titles[1], titles[2]
    assert "AI line of FBM (.knw)" in xx1_title
    assert "heuristic" not in xx1_title and "heuristic" not in xx1_sup
    assert "upper bound" in xx1_sup
    assert "heuristic line" in xx2_title
