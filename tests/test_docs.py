"""The README says what the program does (CON-02).

``README.md`` and ``CONTRIBUTING.md`` are read here and checked against
the code:

* every relative link points at a file that exists, and every link inside
  a document at one of its headings;
* no document names something that no longer exists (:data:`DENY_LIST`);
* the option tables of the README are the ones the parser prints, every
  command line in it is accepted by the parser, and its table of scripts
  lists the files that exist;
* the folders, files, exit codes, ``cfg.txt`` entries and car data the
  README gives are the ones of the program.

The option tables are generated. After changing an option or its help,
rewrite them with::

    python -m tests.test_docs

The generated tables of the README sit between ``<!-- BEGIN name -->``
and ``<!-- END name -->``.
"""

from __future__ import annotations

import contextlib
import json
import re
import runpy
import sys
import tomllib
from collections.abc import Iterator
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import pytest

from lfs_telemetry import app_paths, cli, lfs_config, logging_setup, user_dirs

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "src" / "lfs_telemetry"

README = REPO / "README.md"
CONTRIBUTING = REPO / "CONTRIBUTING.md"

#: Every document checked here.
DOCUMENTS = (README, CONTRIBUTING)
#: The ones for people who use the program: they name the same folders and files.
USER_DOCUMENTS = (README,)

#: Names of things that existed once and that a document must not bring
#: back: the old chart dock, removed functions and options, folders and
#: files of earlier versions, and techniques the code no longer uses.
DENY_LIST: dict[str, str] = {
    "ChartsDock": r"ChartsDock",
    "charts_dock": r"charts_dock",
    "find_line_crossings": r"find_line_crossings",
    "--min-drop-m": r"--min-drop-m",
    "--car": r"--car(?![\w-])",
    "studio.json": r"studio\.json",
    "~/.lfs-telemetry": r"~/\.lfs-telemetry",
    "lfs-telemetry-viewer": r"lfs-telemetry-viewer",
    "config/cars.json": r"config[/\\]cars\.json",
    "mod_sizes.json": r"mod_sizes\.json",
    "parquet": r"parquet",
    "LTTB": r"LTTB",
    "Dash": r"\bDash\b",
}

#: The one place that may name the ``_internal`` folder of the packaged
#: application: where the README describes the install folder.
INTERNAL_FOLDER_SECTION = (README, "Building the Windows installer")


def _doc_id(path: Path) -> str:
    return path.relative_to(REPO).as_posix()


# ---------------------------------------------------------------------------
# Reading Markdown
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Block:
    """One fenced block of a document."""

    language: str
    code: str
    line: int  # 1-based line of the opening fence
    marker: str  # the comment line right before the fence, if any


@cache
def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _fence(line: str) -> str | None:
    stripped = line.lstrip()
    return stripped[3:].strip() if stripped.startswith("```") else None


def fenced_blocks(path: Path) -> list[Block]:
    """The fenced blocks of a document, in order."""
    blocks: list[Block] = []
    lines = _text(path).splitlines()
    start: int | None = None
    language = ""
    for number, line in enumerate(lines):
        info = _fence(line)
        if info is None:
            continue
        if start is None:
            start, language = number, info
            continue
        before = next((lines[i].strip() for i in range(start - 1, -1, -1) if lines[i].strip()), "")
        marker = before if before.startswith("<!--") else ""
        indent = len(lines[start]) - len(lines[start].lstrip())
        code = "\n".join(text[indent:] for text in lines[start + 1 : number])
        blocks.append(Block(language, code, start + 1, marker))
        start = None
    assert start is None, f"{_doc_id(path)}: a code fence is never closed"
    return blocks


def prose(path: Path) -> str:
    """The document without its fenced blocks (line numbers are kept)."""
    out: list[str] = []
    inside = False
    for line in _text(path).splitlines():
        if _fence(line) is not None:
            inside = not inside
            out.append("")
        else:
            out.append("" if inside else line)
    return "\n".join(out)


def headings(path: Path) -> list[tuple[int, str]]:
    """``(level, title)`` of every heading of a document."""
    found = []
    for line in prose(path).splitlines():
        match = re.match(r"^(#{1,6})\s+(.*\S)\s*$", line)
        if match:
            found.append((len(match.group(1)), match.group(2)))
    return found


def _anchor(title: str) -> str:
    """The anchor GitHub gives a heading."""
    kept = re.sub(r"[^\w\- ]", "", title.replace("`", "").lower())
    return kept.replace(" ", "-")


def _section(path: Path, title: str) -> str:
    """The text under the heading ``title``, up to the next one of its level."""
    lines = _text(path).splitlines()
    out: list[str] = []
    level = 0
    inside_fence = False
    for line in lines:
        if _fence(line) is not None:
            inside_fence = not inside_fence
        match = None if inside_fence else re.match(r"^(#{1,6})\s+(.*\S)\s*$", line)
        if match and level and len(match.group(1)) <= level:
            break
        if level:
            out.append(line)
        elif match and match.group(2) == title:
            level = len(match.group(1))
    assert level, f"{_doc_id(path)} has no section called {title!r}"
    return "\n".join(out)


def generated_block(path: Path, name: str) -> str:
    """What stands between ``<!-- BEGIN name -->`` and ``<!-- END name -->``."""
    match = re.search(
        rf"<!-- BEGIN {re.escape(name)} -->\n(.*?)\n?<!-- END {re.escape(name)} -->",
        _text(path),
        flags=re.DOTALL,
    )
    assert match, f"{_doc_id(path)} has no generated block called {name!r}"
    return match.group(1).strip("\n")


_LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")


def _links(path: Path) -> Iterator[str]:
    for match in _LINK.finditer(prose(path)):
        yield match.group(1)


# ---------------------------------------------------------------------------
# Every document: links and names that must not come back
# ---------------------------------------------------------------------------


@pytest.mark.parametrize("path", DOCUMENTS, ids=_doc_id)
def test_relative_links_point_at_files_that_exist(path: Path):
    broken = []
    for target in _links(path):
        if re.match(r"^[a-z][a-z0-9+.-]*:", target) or target.startswith("#"):
            continue  # another site, or a place in this document
        file_part = target.split("#", 1)[0]
        if not (path.parent / file_part).exists():
            broken.append(target)
    assert not broken, f"{_doc_id(path)} links to files that do not exist: {broken}"


@pytest.mark.parametrize("path", DOCUMENTS, ids=_doc_id)
def test_links_inside_a_document_point_at_one_of_its_headings(path: Path):
    anchors = {_anchor(title) for _level, title in headings(path)}
    broken = [t for t in _links(path) if t.startswith("#") and t[1:] not in anchors]
    assert not broken, f"{_doc_id(path)} links to headings it does not have: {broken}"


@pytest.mark.parametrize("path", DOCUMENTS, ids=_doc_id)
def test_no_document_names_something_that_no_longer_exists(path: Path):
    text = _text(path)
    found = [name for name, pattern in DENY_LIST.items() if re.search(pattern, text)]
    assert not found, f"{_doc_id(path)} mentions {found}, which the program no longer has"


def test_the_internal_folder_is_only_named_with_the_install_layout():
    """``_internal`` is how the packaged program is laid out, nothing a user edits."""
    allowed_path, allowed_title = INTERNAL_FOLDER_SECTION
    assert "_internal" in _section(allowed_path, allowed_title)
    for path in DOCUMENTS:
        text = _text(path)
        if path == allowed_path:
            text = text.replace(_section(allowed_path, allowed_title), "")
        assert "_internal" not in text, (
            f"{_doc_id(path)} names _internal outside the install layout"
        )


_SOURCES = ("src", "tests", "scripts", "tools")


@cache
def _code_text() -> str:
    """Every Python source of the repository, as one text."""
    parts = []
    for folder in _SOURCES:
        for py in sorted((REPO / folder).rglob("*.py")):
            if py != Path(__file__).resolve():
                parts.append(py.read_text(encoding="utf-8", errors="replace"))
    return "\n".join(parts)


@pytest.mark.parametrize("path", DOCUMENTS, ids=_doc_id)
def test_environment_variables_named_are_read_by_the_code(path: Path):
    named = set(re.findall(r"\bLFS_[A-Z][A-Z_]{3,}\b", _text(path)))
    unknown = sorted(name for name in named if name not in _code_text())
    assert not unknown, f"{_doc_id(path)} names environment variables nothing reads: {unknown}"


# ---------------------------------------------------------------------------
# README: the command line
# ---------------------------------------------------------------------------


def regenerate_readme_tables() -> bool:
    """Rewrite the option tables of the README from the parser.

    Returns whether the file changed. Run with ``python -m tests.test_docs``.
    """
    text = README.read_text(encoding="utf-8")
    new = text
    for command in cli.COMMANDS:
        name = f"options:{command}"
        begin, end = f"<!-- BEGIN {name} -->\n", f"<!-- END {name} -->"
        assert new.count(begin) == 1 and new.count(end) == 1, f"README.md: one block for {name}"
        head, rest = new.split(begin)
        _old, tail = rest.split(end)
        new = f"{head}{begin}{cli.option_table(command)}\n{end}{tail}"
    if new == text:
        return False
    README.write_text(new, encoding="utf-8", newline="\n")
    return True


@pytest.mark.parametrize("command", cli.COMMANDS)
def test_option_tables_of_the_readme_are_the_ones_of_the_parser(command: str):
    assert generated_block(README, f"options:{command}") == cli.option_table(command), (
        f"the {command} table of README.md differs from --help: run `python -m tests.test_docs`"
    )


def _command_lines(path: Path) -> list[list[str]]:
    """The command lines of the shell blocks of a document, split into words."""
    lines = []
    for block in fenced_blocks(path):
        if block.language not in ("powershell", "shell", "bash", "console"):
            continue
        for line in block.code.splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                lines.append(line.replace('"', "").split())
    return lines


def _cli_arguments(words: list[str]) -> list[str] | None:
    """The arguments of an ``lfs-telemetry`` command line, else ``None``."""
    if words[0] == "lfs-telemetry":
        return words[1:]
    if words[:3] == ["python", "-m", "lfs_telemetry"]:
        return words[3:]
    return None


def test_every_command_line_of_the_readme_is_accepted_by_the_parser(capsys):
    from lfs_telemetry.cli.capture import check_arguments

    parser = cli.build_parser()
    seen = set()
    for words in _command_lines(README):
        arguments = _cli_arguments(words)
        if arguments is None:
            continue
        line = " ".join(words)
        if "--help" in arguments:
            with pytest.raises(SystemExit) as stopped:
                parser.parse_args(arguments)
            assert stopped.value.code == 0, line
            continue
        try:
            args = parser.parse_args(arguments)
        except SystemExit:
            pytest.fail(f"README.md: the parser refuses `{line}`: {capsys.readouterr().err}")
        if args.cmd == "capture":
            assert check_arguments(args) is None, line
        seen.add(args.cmd)
    assert seen == set(cli.COMMANDS), "the README shows an example of every command"


def test_the_ways_to_start_studio_in_the_readme_exist():
    from lfs_telemetry.studio.__main__ import _parse_args

    project = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    assert "lfs-telemetry" in project["scripts"]
    assert "lfs-race-engineer" in project["gui-scripts"]
    started = 0
    for words in _command_lines(README):
        if words[0] == "lfs-race-engineer":
            arguments = words[1:]
        elif words[:3] == ["python", "-m", "lfs_telemetry.studio"]:
            arguments = words[3:]
        else:
            continue
        _parse_args(arguments)  # exits on an argument it does not take
        started += 1
    assert started >= 2
    assert ["python", "-m", "lfs_telemetry.lfs_config", "C:\\LFS"] in _command_lines(README)
    assert callable(lfs_config.main)


def test_the_extras_named_in_the_readme_exist():
    project = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    extras = set(project["optional-dependencies"])
    for path in (README, CONTRIBUTING):
        for group in re.findall(r"\.\[([\w,]+)\]", _text(path)):
            unknown = set(group.split(",")) - extras
            assert not unknown, f"{_doc_id(path)}: pyproject.toml has no extra {sorted(unknown)}"
    listed = set(re.findall(r"`(\w+)`", _section(README, "From source")))
    assert extras <= listed, f"the README does not explain the extras {sorted(extras - listed)}"


def test_the_exit_codes_of_the_readme_are_the_ones_of_the_program():
    from lfs_telemetry.cli import _common

    table = _section(README, "Exit codes and stopping")
    documented = {int(code) for code in re.findall(r"^\| (\d+) \|", table, flags=re.MULTILINE)}
    assert documented == {
        _common.EXIT_OK,
        _common.EXIT_FAILED,
        _common.EXIT_USAGE,
        _common.EXIT_NO_DATA,
        _common.EXIT_INTERRUPTED,
    }


def test_the_cfg_entries_of_the_readme_are_the_ones_the_application_writes():
    blocks = [b.code.strip() for b in fenced_blocks(README) if "OutSim Mode" in b.code]
    assert blocks == [lfs_config.manual_instructions()]
    for key, value in lfs_config.REQUIRED_SETTINGS.items():
        if key.endswith("Port"):
            assert value in _section(README, "Set up LFS")


def test_the_schema_line_of_the_readme_is_the_current_one():
    from lfs_telemetry.telemetry.csv_meta import parse_preamble
    from lfs_telemetry.telemetry.replay import SCHEMA_HEADER, SCHEMA_VERSION

    sample = next(b.code for b in fenced_blocks(README) if b.code.startswith("# lfs-telemetry"))
    assert sample.splitlines()[0] == SCHEMA_HEADER
    preamble = parse_preamble(sample)
    assert preamble.schema_version == SCHEMA_VERSION
    assert preamble.meta["kind"] == "lap"  # the # meta line is valid JSON with the documented keys


def _default_ports() -> tuple[int, int, int]:
    from lfs_telemetry.telemetry import constants

    return (
        constants.OUTSIM_DEFAULT_PORT,
        constants.OUTGAUGE_DEFAULT_PORT,
        constants.INSIM_DEFAULT_PORT,
    )


def test_the_numbers_the_readme_gives_are_the_ones_of_the_program():
    """Counts and defaults written out in the README, where they can be checked."""
    from lfs_telemetry.studio.workbooks import MAX_CHANNELS_PER_COMPONENT, builtin_template_names

    readme = " ".join(_text(README).split())
    words = {7: "Seven", 8: "eight"}
    assert f"{words[len(builtin_template_names())]} templates" in readme
    assert f"up to {words[MAX_CHANNELS_PER_COMPONENT]} channels" in readme
    for port in _default_ports():
        assert str(port) in readme


# ---------------------------------------------------------------------------
# README: scripts and tools
# ---------------------------------------------------------------------------


def _script_files() -> list[str]:
    found = [p for folder in ("scripts", "tools") for p in (REPO / folder).rglob("*")]
    return sorted(
        p.relative_to(REPO).as_posix()
        for p in found
        if p.suffix in (".py", ".ps1") and "__pycache__" not in p.parts
    )


def _scripts_with_options() -> list[str]:
    return [
        name
        for name in _script_files()
        if name.endswith(".py") and "argparse" in (REPO / name).read_text(encoding="utf-8")
    ]


def test_the_scripts_table_of_the_readme_lists_the_files_that_exist():
    rows = re.findall(r"^\| `([^`]+)` \|", generated_block(README, "scripts"), flags=re.MULTILINE)
    assert rows == _script_files(), "one row per file of scripts/ and tools/, in order"
    for name in re.findall(r"python ((?:scripts|tools)/[\w/]+\.py)", _text(README)):
        assert (REPO / name).is_file(), f"README.md runs {name}, which does not exist"


@pytest.mark.parametrize("name", _scripts_with_options())
def test_a_script_with_options_explains_them(name: str, monkeypatch, capsys):
    """``python <script> --help`` works: the README sends the reader there."""
    monkeypatch.setattr(sys, "argv", [name, "--help"])
    monkeypatch.syspath_prepend(str(REPO / "src"))
    try:
        with pytest.raises(SystemExit) as stopped:
            runpy.run_path(str(REPO / name), run_name="__main__")
    except ModuleNotFoundError as missing:
        if missing.name and missing.name.split(".")[0] == "matplotlib":
            pytest.skip("needs matplotlib (the scripts extra)")
        raise
    assert stopped.value.code == 0
    assert "usage:" in capsys.readouterr().out


# ---------------------------------------------------------------------------
# README: folders, files and car data
# ---------------------------------------------------------------------------


def test_the_files_of_the_data_folder_have_the_names_the_documents_give():
    from lfs_telemetry.telemetry import observables

    data = user_dirs.data_dir()
    log = logging_setup.log_file_path("studio").relative_to(data)
    names = {
        "settings.ini": user_dirs.settings_path().relative_to(data),
        "cache": user_dirs.cache_dir().relative_to(data),
        "workbooks": user_dirs.workbooks_dir().relative_to(data),
        "cars.json": user_dirs.cars_json_path().relative_to(data),
        "track_overlays.json": user_dirs.overlay_config_path().relative_to(data),
        "logs\\studio.log": log,
        "racing_lines": app_paths.candidate_racing_lines_dirs()[0].relative_to(data),
        "tracks": app_paths.candidate_track_image_dirs()[0].relative_to(data),
    }
    for written, real in names.items():
        assert Path(written.replace("\\", "/")) == real
        for path in USER_DOCUMENTS:
            assert written in _text(path), f"{_doc_id(path)} does not name {written}"
    assert observables.user_car_info_bin_dir().relative_to(data) == Path("car_info")
    assert "car_info\\" in _text(README)
    for path in USER_DOCUMENTS:
        assert f"%LOCALAPPDATA%\\{user_dirs.APP_NAME}" in _text(path)
    for name in ("LFS_RACE_ENGINEER_HOME", "LFS_RACE_ENGINEER_CACHE_MB"):
        assert name in _text(README)


def test_the_bundled_data_the_readme_names_is_in_the_package():
    assert (app_paths.config_dir() / "cars.example.json").is_file()
    assert "lfs_telemetry/data/config/cars.example.json" in _text(README)
    for language in ("en", "es"):
        assert (app_paths.docs_dir() / f"MANUAL.{language}.md").is_file()
        assert f"src/lfs_telemetry/data/docs/MANUAL.{language}.md" in _text(README)
    named = set(re.findall(r"assets/(synthetic_\w+\.csv)", _text(README)))
    assert named and all((REPO / "assets" / name).is_file() for name in named)


def test_the_car_data_of_the_readme_is_what_the_program_reads(tmp_path: Path):
    from lfs_telemetry.telemetry import observables
    from lfs_telemetry.telemetry.car_calibration import read_cars_file

    section = _section(README, "Car data")
    # The example is a cars.json the program accepts as it is.
    example = next(b.code for b in fenced_blocks(README) if b.language == "json")
    assert example in section
    target = tmp_path / "cars.json"
    target.write_text(example, encoding="utf-8")
    cars = read_cars_file(target)
    assert cars.error is None and cars.problems == ()
    assert set(cars.user) == {"XFG", "A1B2C3"}
    # The fields of the table are the ones of the example file, all of them real.
    fields = set()
    for cell in re.findall(r"^\| (`[^|]+`) \|", section, flags=re.MULTILINE):
        fields |= set(re.findall(r"`(\w+)`", cell))
    bundled = json.loads((app_paths.config_dir() / "cars.example.json").read_text("utf-8"))
    assert fields == set(bundled["_fields"])
    assert fields <= set(observables.CarSpec.__dataclass_fields__)
    # The sources, in the order the README numbers them.
    for layer in observables.CAR_DATA_LAYERS:
        assert f"`{layer}`" in section
    assert len(re.findall(r"^\d\. \*\*", section, flags=re.MULTILINE)) == len(
        observables.CAR_DATA_LAYERS
    )
    assert f"{len(observables.STOCK_KERB_MASS_KG)} cars" in section
    assert f"{observables.DRIVER_MASS_KG:.0f} kg" in section


if __name__ == "__main__":  # python -m tests.test_docs
    with contextlib.suppress(BrokenPipeError):
        changed = regenerate_readme_tables()
        print("README.md: option tables rewritten" if changed else "README.md: nothing to change")
