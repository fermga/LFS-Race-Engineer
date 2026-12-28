"""The GitHub workflows: what they install, and what a release waits for."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
# The parts that exist on Windows only.
OPTIONAL_PARTS = ("video", "vr")


def _workflow(name: str) -> dict[str, Any]:
    text = (ROOT / ".github" / "workflows" / name).read_text(encoding="utf-8")
    workflow = yaml.safe_load(text)
    # YAML 1.1 reads the key "on" as true.
    workflow["on"] = workflow.pop(True)
    return workflow


def _commands(job: dict[str, Any]) -> str:
    return "\n".join(step.get("run", "") for step in job["steps"])


def _extras() -> dict[str, list[str]]:
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    return {"": project["dependencies"], **project["optional-dependencies"]}


def test_a_release_is_published_only_after_the_build_and_every_test():
    release = _workflow("release.yml")
    jobs = release["jobs"]

    assert jobs["tests"] == {"name": "Tests", "uses": "./.github/workflows/test.yml"}
    assert "workflow_call" in _workflow("test.yml")["on"]
    assert set(jobs["publish"]["needs"]) == {"build", "tests"}
    # A condition with always() or failure() in it would not wait for a pass.
    assert "(" not in jobs["publish"]["if"]


def test_the_tests_of_a_release_do_not_wait_for_the_release_itself():
    """A called workflow sees the name of its caller, and two runs of one group exclude each other."""

    def group(workflow: dict[str, Any], caller: str) -> str:
        text = workflow["concurrency"]["group"]
        return text.replace("${{ github.workflow }}", caller).replace("${{ github.ref }}", "main")

    tests, release = _workflow("test.yml"), _workflow("release.yml")
    groups = [group(tests, tests["name"]), group(tests, release["name"]), group(release, "release")]

    assert len(set(groups)) == 3
    assert not any("${{" in name for name in groups)


@pytest.mark.parametrize("job", ["minimum-versions", "test"])
def test_windows_runs_the_tests_of_the_video_and_the_vr_mirror(job):
    settings = _workflow("test.yml")["jobs"][job]
    systems = [settings["runs-on"], *str(settings.get("strategy", "")).split("'")]
    commands = _commands(settings)
    installed = re.search(r'pip install -e "\.\[([\w,]+)\]"', commands)

    assert "windows-latest" in systems
    assert installed is not None
    assert set(OPTIONAL_PARTS) <= set(installed[1].split(","))
    # Without this a part that did not install would only show as skipped tests.
    modules = {"aiortc": "aiortc", "windows-capture": "windows_capture", "openvr": "openvr"}
    for part in OPTIONAL_PARTS:
        for requirement in _extras()[part]:
            name = re.match(r"[\w-]+", requirement)[0]
            assert re.search(rf"python -c \"import .*\b{modules[name]}\b", commands), name


def test_the_minimum_versions_are_those_of_the_project():
    lines = (ROOT / "requirements" / "min-versions.txt").read_text(encoding="utf-8").splitlines()
    pins = dict(
        line.removesuffix(".*").split("==") for line in lines if line and not line.startswith("#")
    )
    promised = {}
    for part in ("", "studio", *OPTIONAL_PARTS):
        for requirement in _extras()[part]:
            name, bound = re.match(r"([\w-]+)>=([\w.]+)", requirement).groups()
            promised[name] = bound

    assert pins == promised
