"""The documentation says what the program does (CON-02, CON-03, CON-04).

The following documents are checked against the code:

* ``README.md``, ``README.es.md`` and ``CONTRIBUTING.md``;
* the user manual in every supported language (shown by *Help → User manual…*);
* the READMEs of the ``studio`` and ``telemetry`` packages.

What is checked:

* every relative link points at a file that exists, and every link inside
  a document at one of its headings;
* no document names something that no longer exists (:data:`DENY_LIST`);
* the option tables of the README are the ones the parser prints, every
  command line in it is accepted by the parser, and its table of scripts
  lists the files that exist;
* all manuals have the same sections, name every menu entry, tab, panel
  and shortcut of the window (which is built here, off-screen, once in
  each language), and name no key or interface text the window does not
  have;
* every ``python`` example of the two READMEs runs.

The English option tables are generated. After changing an option or
its help, update the Spanish descriptions and regenerate the English
tables with::

    python -m tests.test_docs

Conventions the documents follow, which the checks rely on:

* in the manuals **bold** is only used for text that is on screen, and a
  key is written ``<kbd>Key</kbd>``;
* a ``python`` block that needs a running LFS has the line
  ``<!-- needs-lfs -->`` right before it;
* the generated tables of the README sit between ``<!-- BEGIN name -->``
  and ``<!-- END name -->``.
"""

from __future__ import annotations

import ast
import contextlib
import importlib
import inspect
import json
import re
import runpy
import shutil
import sys
import tomllib
from collections.abc import Iterator
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import pytest

from lfs_telemetry import app_paths, cli, lfs_config, logging_setup, user_dirs
from lfs_telemetry.languages import AVAILABLE_LANGS, LANGUAGE_NAMES

REPO = Path(__file__).resolve().parents[1]
SRC = REPO / "src" / "lfs_telemetry"

README = REPO / "README.md"
README_ES = REPO / "README.es.md"
READMES = (README, README_ES)
CONTRIBUTING = REPO / "CONTRIBUTING.md"
MANUALS = {code: SRC / "data" / "docs" / f"MANUAL.{code}.md" for code in AVAILABLE_LANGS}
MANUAL_EN = MANUALS["en"]
MANUAL_ES = MANUALS["es"]
STUDIO_README = SRC / "studio" / "README.md"
TELEMETRY_README = SRC / "telemetry" / "README.md"

#: Every document checked here.
DOCUMENTS = (*READMES, CONTRIBUTING, *MANUALS.values(), STUDIO_README, TELEMETRY_README)
LINKED_DOCUMENTS = (*DOCUMENTS, REPO / "LOCALIZATION.md", REPO / "CREDITS.md")
#: The ones for people who use the program: they name the same folders and files.
USER_DOCUMENTS = (*READMES, *MANUALS.values())
#: Documents whose ``python`` blocks are run.
EXAMPLE_DOCUMENTS = (README, TELEMETRY_README)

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
    "configuration command": r"python\s+-m\s+lfs_telemetry\.lfs_config\b",
    "parquet": r"parquet",
    "LTTB": r"LTTB",
    "Dash": r"\bDash\b",
}

#: The one place that may name the ``_internal`` folder of the packaged
#: application: where the guide for contributors describes the install folder.
INTERNAL_FOLDER_SECTION = {
    CONTRIBUTING: "Building the Windows installer",
}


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


@pytest.mark.parametrize("path", [REPO / "CREDITS.md", *USER_DOCUMENTS], ids=lambda p: p.name)
def test_author_and_testing_credits(path: Path):
    from lfs_telemetry import __author__

    text = " ".join(_text(path).split())
    for name in (__author__, "wuu", "naiqun"):
        assert name in text
    for link in (
        "[CESAV](https://www.cesav.es/)",
        "[BRM](https://www.cesav.es/index.php?pid=6&team=46)",
        "[JaumeAC](https://www.cesav.es/index.php?pid=37&piloto=2859)",
    ):
        assert link in text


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


@pytest.mark.parametrize("path", LINKED_DOCUMENTS, ids=_doc_id)
def test_relative_links_point_at_files_that_exist(path: Path):
    broken = []
    for target in _links(path):
        if re.match(r"^[a-z][a-z0-9+.-]*:", target) or target.startswith("#"):
            continue  # another site, or a place in this document
        file_part = target.split("#", 1)[0]
        if not (path.parent / file_part).exists():
            broken.append(target)
    assert not broken, f"{_doc_id(path)} links to files that do not exist: {broken}"


@pytest.mark.parametrize("path", LINKED_DOCUMENTS, ids=_doc_id)
def test_links_to_sections_in_other_guides(path: Path):
    """Keep links from quick starts to translated manual sections usable."""
    broken = []
    for target in _links(path):
        file_part, _, fragment = target.partition("#")
        if not fragment or not file_part.endswith(".md") or ":" in file_part:
            continue
        destination = (path.parent / file_part).resolve()
        if destination not in LINKED_DOCUMENTS:
            continue
        if fragment not in {_anchor(title) for _, title in headings(destination)}:
            broken.append(target)
    assert not broken, f"{_doc_id(path)} links to missing sections: {broken}"


@pytest.mark.parametrize("path", LINKED_DOCUMENTS, ids=_doc_id)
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
    for path in DOCUMENTS:
        text = _text(path)
        if path in INTERNAL_FOLDER_SECTION:
            layout = _section(path, INTERNAL_FOLDER_SECTION[path])
            assert "_internal" in layout
            text = text.replace(layout, "")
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


@pytest.mark.parametrize("command", cli.COMMANDS)
def test_spanish_option_tables_match_the_parser(command: str):
    """Keep translated explanations separate from parser-owned syntax and defaults."""

    def signatures(table: str) -> list[tuple[str, str]]:
        rows = []
        for line in table.splitlines()[2:]:
            flag, default, description = line.strip("| ").split(" | ", 2)
            assert description.strip(), flag
            flag = flag.replace("(posicional)", "(positional)")
            rows.append((flag, "off" if default == "desactivado" else default))
        return rows

    spanish = generated_block(README_ES, f"options:{command}")
    assert signatures(spanish) == signatures(cli.option_table(command))


def test_readme_translations_cover_the_same_topics_and_examples():
    assert [level for level, _ in headings(README)] == [level for level, _ in headings(README_ES)]
    assert _command_lines(README) == _command_lines(README_ES)
    examples = [
        [(b.language, b.code) for b in fenced_blocks(path) if b.language in ("python", "json")]
        for path in READMES
    ]
    assert examples[0] == examples[1]
    for path in READMES:
        assert all(_doc_id(manual) in _text(path) for manual in MANUALS.values())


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


def test_the_cfg_entries_of_the_readme_match_the_manual_connection_dialog():
    blocks = [b.code.strip() for b in fenced_blocks(README) if "OutSim Mode" in b.code]
    assert blocks == [lfs_config.manual_instructions()]
    lines = [line for line in blocks[0].splitlines() if line]
    assert lines == [f"{key} {value}" for key, value in lfs_config.required_settings().items()]
    section = _section(README, "Set up LFS")
    assert blocks[0] in section
    outsim, outgauge, _ = _default_ports()
    assert f"OutSim Port {outsim}" in lines
    assert f"OutGauge Port {outgauge}" in lines
    assert not any(line.startswith("InSim ") for line in lines)


@pytest.mark.parametrize("path", USER_DOCUMENTS, ids=_doc_id)
def test_the_connection_guide_separates_cfg_entries_from_the_insim_command(path: Path):
    section = {
        README: "Set up LFS",
        README_ES: "Configurar LFS",
    }.get(path)
    if section is None:
        section = next(
            title for level, title in headings(path) if level == 2 and title.startswith("2.")
        )
    guide = " ".join(_section(path, section).split())
    language = next(
        (lang for lang, manual in MANUALS.items() if manual == path),
        "es" if path == README_ES else "en",
    )
    menu = {
        "en": "Configure LFS…",
        "es": "Configurar LFS…",
        "de": "LFS konfigurieren…",
        "fr": "Configurer LFS…",
        "pt": "Configurar LFS…",
        "it": "Configura LFS…",
        "ru": "Настроить LFS…",
        "zh": "配置 LFS…",
        "tr": "LFS’yi yapılandır…",
    }[language]
    assert menu in guide and f"→ {menu}" not in guide
    assert "`cfg.txt`" in guide
    assert f"OutSim Opts {lfs_config.REQUIRED_SETTINGS['OutSim Opts']}" in guide
    assert f"`/insim {_default_ports()[2]}`" in guide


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
    words = {2: "Two", 8: "eight"}
    assert f"{words[len(builtin_template_names())]} built-in views" in readme
    assert f"up to {words[MAX_CHANNELS_PER_COMPONENT]} channels" in readme
    for port in _default_ports():
        assert str(port) in readme


# ---------------------------------------------------------------------------
# CONTRIBUTING: scripts and tools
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


def test_the_scripts_table_of_the_guide_for_contributors_lists_the_files_that_exist():
    path = CONTRIBUTING
    rows = re.findall(r"^\| `([^`]+)` \|", generated_block(path, "scripts"), flags=re.MULTILINE)
    assert rows == _script_files(), "one row per file of scripts/ and tools/, in order"
    for name in re.findall(r"python ((?:scripts|tools)/[\w/]+\.py)", _text(path)):
        assert (REPO / name).is_file(), f"{path.name} runs {name}, which does not exist"


def test_the_readme_is_short_and_leaves_the_rest_to_the_manual_and_the_guide():
    """It had grown to 1100 lines: half of them said what a chapter of the manual says."""
    for path in READMES:
        lines = _text(path).splitlines()
        assert len(lines) < 720, f"{_doc_id(path)} has {len(lines)} lines"
        titles = [title for _level, title in headings(path)]
        assert len(titles) == len(set(titles))
        assert "CONTRIBUTING.md" in _text(path)
    for title in ("Repository layout", "Scripts and tools", "Building the Windows installer"):
        assert title in [name for _level, name in headings(CONTRIBUTING)]
        assert title not in [name for _level, name in headings(README)]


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
# README and manuals: folders, files and car data
# ---------------------------------------------------------------------------


def test_the_files_of_the_data_folder_have_the_names_the_documents_give():
    from lfs_telemetry import lfs_paths
    from lfs_telemetry.app import assistant_link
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
        "logs\\assistant.log": logging_setup.log_file_path("assistant").relative_to(data),
        "car_info": observables.user_car_info_bin_dir().relative_to(data),
        "knw": lfs_paths.knw_dir().relative_to(data),
        "smx": lfs_paths.smx_dir().relative_to(data),
        "racing_lines": app_paths.candidate_racing_lines_dirs()[0].relative_to(data),
        "tracks": app_paths.candidate_track_image_dirs()[0].relative_to(data),
    }
    for written, real in names.items():
        assert Path(written.replace("\\", "/")) == real
        for path in USER_DOCUMENTS:
            assert written in _text(path), f"{_doc_id(path)} does not name {written}"
    # Also a word of the text, so it only counts written as a name.
    assert assistant_link.folder() == data / "assistant"
    for path in USER_DOCUMENTS:
        assert "| `assistant` |" in _text(path), (
            f"{_doc_id(path)} does not name the folder of the assistant"
        )
    assert observables.car_info_folders() == [data / "car_info"]
    assert "car_info\\" in _text(README)
    for path in USER_DOCUMENTS:
        assert f"%LOCALAPPDATA%\\{user_dirs.APP_NAME}" in _text(path)
    for name in ("LFS_RACE_ENGINEER_HOME", "LFS_RACE_ENGINEER_CACHE_MB"):
        assert name in _text(README)


def test_the_bundled_data_the_readme_names_is_in_the_package():
    assert (app_paths.config_dir() / "cars.example.json").is_file()
    assert "lfs_telemetry/data/config/cars.example.json" in _text(README)
    for language in AVAILABLE_LANGS:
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


# ---------------------------------------------------------------------------
# The manuals: same sections, and nothing the window does not have
# ---------------------------------------------------------------------------

#: Keys a manual may name that are not shortcuts of the window: keys of
#: LFS itself, and the modifiers of a multiple selection.
OTHER_KEYS = {"T", "O", "Esc", "Ctrl", "Shift"}
#: Translate the key names in the manuals to Qt's portable shortcuts.
KEY_NAMES = {
    "Mayús": "Shift",
    "Espacio": "Space",
    "Espaço": "Space",
    "Maiusc": "Shift",
    "Spazio": "Space",
    "Пробел": "Space",
    "空格": "Space",
    "Maj": "Shift",
    "Échap": "Esc",
    "Espace": "Space",
    "Strg": "Ctrl",
    "Umschalt": "Shift",
    "Leertaste": "Space",
    "Boşluk": "Space",
}


@pytest.mark.parametrize("language", [code for code in MANUALS if code != "en"])
def test_translated_manual_has_the_same_sections(language):
    manual = MANUALS[language]
    english, translated = headings(MANUAL_EN), headings(manual)
    assert [level for level, _ in english] == [level for level, _ in translated]

    def numbers(found: list[tuple[int, str]]) -> list[str]:
        return [m.group(0) if (m := re.match(r"[\d.]+", title)) else "" for _level, title in found]

    assert numbers(english) == numbers(translated)

    def destinations(path: Path) -> list[int]:
        # Compare heading indices so the linked text and anchors can be localised.
        index = {"#" + _anchor(title): i for i, (_, title) in enumerate(headings(path))}
        return sorted(index[link] for link in _links(path) if link.startswith("#"))

    assert destinations(MANUAL_EN) == destinations(manual)
    # The same tables and lists too: a section translated without one is not the same section.
    for pattern in (r"^\|", r"^\s*[-*] ", r"^\s*\d+\. "):
        count = [
            len(re.findall(pattern, _text(p), flags=re.MULTILINE)) for p in (MANUAL_EN, manual)
        ]
        assert count[0] == count[1], f"lines matching {pattern!r}: {count}"
    assert len(fenced_blocks(MANUAL_EN)) == len(fenced_blocks(manual))


def _tidy(text: str) -> str:
    """An interface text as a manual writes it: no mnemonic, colon or dots."""
    text = re.sub(r"\(&[A-Za-z]\)", "", text).replace("&", "")
    text = re.sub(r"^(\{[^}]*\}\s*)+", "", text)  # "{lap} (partial)" is written "(partial)"
    if "{" in text:  # "Laps recorded: {n}" is written "Laps recorded"
        text = text.split("{", 1)[0]
    return " ".join(text.split()).strip(" :：….")


def bold_texts(path: Path) -> set[str]:
    """What a manual writes in bold: the texts it says are on screen."""
    found = set()
    for span in re.findall(r"\*\*([^*]+)\*\*", prose(path)):
        for part in span.split("→"):
            found.add(_tidy(part))
    return found - {""}


def keys_named(path: Path) -> set[str]:
    """The keys and key combinations of a document, as ``Ctrl+O``."""
    key = r"<kbd>([^<]+)</kbd>"
    found = set()
    for match in re.finditer(rf"{key}(?:\+{key})*", prose(path)):
        names = re.findall(key, match.group(0))
        found.add("+".join(KEY_NAMES.get(name, name) for name in names))
    return found


@cache
def _interface_literals() -> frozenset[str]:
    """Every text literal of the sources the window is made of."""
    found: set[str] = set()
    sources = [*sorted((SRC / "studio").rglob("*.py")), SRC / "lfs_config.py"]
    for source in sources:
        for node in ast.walk(ast.parse(source.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                found.add(node.value)
    return frozenset(found)


@cache
def _group_names(language: str) -> dict[str, str]:
    """The name of each channel group in ``language``, as the channel registry gives it."""
    from lfs_telemetry.telemetry.channels import channels_by_group

    return {
        group: infos[0].localized(language=language).group
        for group, infos in channels_by_group().items()
    }


def shown(text: str, language: str) -> str:
    """A text of the sources as the interface shows it in ``language``.

    Studio looks up the text in the selected catalogue, then in the
    channel registry for group names. Other literals stay unchanged.
    """
    from lfs_telemetry.studio import i18n

    translations = i18n.catalogue(language)
    if text in translations:
        return translations[text]
    return _group_names(language).get(text, text)


def interface_texts(language: str) -> set[str]:
    """The texts the interface can show in ``language``, as a manual writes them."""
    pytest.importorskip("PySide6")
    from lfs_telemetry.app.observer_pits import pit_strings

    return (
        {_tidy(shown(text, language)) for text in _interface_literals()}
        | {_tidy(text) for text in pit_strings(language).values()}
        # The groups of channels, which the Channels panel and the guide list.
        | {_tidy(name) for name in _group_names(language).values()}
    )


@pytest.fixture
def window_in(tmp_path: Path):
    """Build the main window in a given language; the language is put back."""
    pytest.importorskip("PySide6")
    pytest.importorskip("pyqtgraph")
    from lfs_telemetry.lfs_paths import settings
    from lfs_telemetry.studio import i18n
    from lfs_telemetry.studio.app import create_app
    from lfs_telemetry.studio.main_window import MainWindow

    app = create_app([sys.argv[0]])
    windows = []

    def build(language: str):
        i18n.set_language(language)
        i18n.install_translator(app)
        workspace = tmp_path / language
        workspace.mkdir()
        window = MainWindow(workspace)
        windows.append(window)
        return window

    yield build
    for window in windows:
        window.close()
    settings().remove(i18n._SETTINGS_KEY)
    i18n.install_translator(app)


def _menu_texts(window) -> list[str]:
    """The text of every menu and menu entry of the window."""
    found: list[str] = []

    def walk(menu) -> None:
        for action in menu.actions():
            if action.isSeparator():
                continue
            found.append(action.text())
            if action.menu() is not None:
                walk(action.menu())

    walk(window.menuBar())
    return found


def _shortcuts(window) -> set[str]:
    from PySide6.QtGui import QAction, QKeySequence, QShortcut

    portable = QKeySequence.SequenceFormat.PortableText
    found = {a.shortcut().toString(portable) for a in window.findChildren(QAction)}
    found |= {s.key().toString(portable) for s in window.findChildren(QShortcut)}
    return found - {""}


def _view_names(window) -> list[str]:
    """The two starting views shown in the selector, before any saved views."""
    from lfs_telemetry.studio.workbooks import builtin_template_names, builtin_view_title

    combo = window._charts._wb_combo
    keys = builtin_template_names()
    assert [combo.itemData(i) for i in range(len(keys))] == [f"builtin:{key}" for key in keys]
    names = [combo.itemText(i) for i in range(len(keys))]
    assert names == [builtin_view_title(name) for name in keys]
    return names


def window_texts(window) -> set[str]:
    """Every text the window has on it, as a manual writes them.

    Menus, buttons, check boxes, group titles, labels, lists, tabs, panel
    titles and column titles: what a text of the sources looks like once
    the window has put it on screen, in the language it was built in.
    """
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QAction
    from PySide6.QtWidgets import (
        QAbstractButton,
        QComboBox,
        QDockWidget,
        QGroupBox,
        QHeaderView,
        QLabel,
        QTabBar,
    )

    found = [action.text() for action in window.findChildren(QAction)]
    found += [button.text() for button in window.findChildren(QAbstractButton)]
    found += [box.title() for box in window.findChildren(QGroupBox)]
    found += [label.text() for label in window.findChildren(QLabel)]
    found += [dock.windowTitle() for dock in window.findChildren(QDockWidget)]
    for combo in window.findChildren(QComboBox):
        found += [combo.itemText(i) for i in range(combo.count())]
    for bar in window.findChildren(QTabBar):
        found += [bar.tabText(i) for i in range(bar.count())]
    for header in window.findChildren(QHeaderView):
        model = header.model()
        if model is not None and header.orientation() == Qt.Orientation.Horizontal:
            found += [str(model.headerData(i, header.orientation())) for i in range(header.count())]
    return {_tidy(text) for text in found} - {""}


@pytest.mark.parametrize("language", sorted(MANUALS))
def test_a_manual_names_the_menus_tabs_panels_and_keys_of_the_window(language: str, window_in):
    from PySide6.QtWidgets import QDockWidget

    window = window_in(language)
    manual = MANUALS[language]
    written = bold_texts(manual)

    tabs = window.centralWidget()
    on_screen = _menu_texts(window)
    on_screen += [tabs.tabText(i) for i in range(tabs.count())]
    on_screen += [dock.windowTitle() for dock in window.findChildren(QDockWidget)]
    on_screen += _view_names(window)
    missing = sorted({text for text in on_screen if _tidy(text) not in written})
    assert not missing, f"{_doc_id(manual)} does not name (in bold) {missing}"

    shortcuts = _shortcuts(window)
    keys = keys_named(manual)
    assert shortcuts <= keys, f"{_doc_id(manual)} leaves out {sorted(shortcuts - keys)}"
    unknown = sorted(keys - shortcuts - OTHER_KEYS)
    assert not unknown, f"{_doc_id(manual)} names keys the window does not have: {unknown}"


@pytest.mark.parametrize("language", sorted(MANUALS))
def test_connection_dialog_shows_the_documented_defaults(language: str, window_in):
    """Match both parts of the instructions without touching the clipboard."""
    from PySide6.QtWidgets import QLabel, QPlainTextEdit, QPushButton

    from lfs_telemetry.studio.widgets.lfs_config_dialog import LfsConfigDialog

    window = window_in(language)
    configure = shown("Configure LFS…", language)
    capture = shown("Capture settings…", language)
    (action,) = [a for a in window.menuBar().actions() if a.text() == configure]
    assert action.menu() is None
    manual = " ".join(_text(MANUALS[language]).split())
    assert f"{configure} → {capture}" in manual
    setup = manual.split("### 2.1.", 1)[1].split("### 2.2.", 1)[0]
    assert shown("Choose LFS folder…", language) in setup
    assert shown("Choose LFS.exe", language) not in setup
    dialog = LfsConfigDialog(window)
    block = dialog.findChild(QPlainTextEdit, "cfgSnippet")
    command = dialog.findChild(QLabel, "insimCommand")
    assert block is not None and block.isReadOnly()
    assert block.toPlainText() == lfs_config.manual_instructions()
    assert command is not None and command.text() == f"/insim {_default_ports()[2]}"
    assert f"`{command.text()}`" in _text(MANUALS[language])
    labels = bold_texts(MANUALS[language])
    for name in (
        "driverGuide",
        "spectatorGuide",
        "captureSettings",
        "automaticSetup",
        "manualSetup",
        "chooseLfs",
        "checkLfs",
        "applyConfig",
        "undoConfig",
        "startWithInSim",
        "copyCfg",
        "checkCfg",
        "copyInSim",
    ):
        button = dialog.findChild(QPushButton, name)
        assert button is not None and _tidy(button.text()) in labels
    dialog.close()


@pytest.mark.parametrize("language", sorted(MANUALS))
def test_what_a_manual_writes_in_bold_is_on_screen(language: str, window_in):
    """Every interface text a manual names exists, in the language of the manual.

    It is either on the window as it opens, or a text of the sources as
    the dictionary of that language shows it (what a dialog, a message or
    an overlay module says). A text that was renamed or translated since
    makes this fail and names the text, which is how the manual keeps up
    with the interface.
    """
    manual = MANUALS[language]
    known = window_texts(window_in(language)) | interface_texts(language)
    unknown = sorted(bold_texts(manual) - known)
    assert not unknown, (
        f"{_doc_id(manual)} writes in bold texts the interface does not show in "
        f"{language!r}: {unknown}. Bold is for what is on screen; use the text as "
        "the application shows it."
    )


@pytest.mark.parametrize("language", sorted(MANUALS))
def test_a_manual_is_shown_whole_by_the_application(language: str):
    """Qt's Markdown reader, which the manual window uses, takes the whole file."""
    pytest.importorskip("PySide6")
    from PySide6.QtGui import QTextDocument

    from lfs_telemetry.studio.app import create_app

    create_app([sys.argv[0]])
    document = QTextDocument()
    document.setMarkdown(_text(MANUALS[language]))
    shown = document.toPlainText()
    for leftover in ("**", "<kbd>", "```", "<!--"):
        assert leftover not in shown, f"{leftover!r} is shown as text"
    for _level, title in headings(MANUALS[language]):
        assert title in shown
    assert len(shown) > 0.8 * len(prose(MANUALS[language]))


def test_the_numbers_the_manuals_give_are_the_ones_of_the_program():
    """Counts and defaults written out in the manuals, where they can be checked."""
    pytest.importorskip("PySide6")
    from lfs_telemetry.app import assistant_book
    from lfs_telemetry.studio.workbooks import MAX_CHANNELS_PER_COMPONENT, builtin_template_names
    from lfs_telemetry.telemetry.damper_histogram import DEFAULT_LOW_SPEED_MPS

    words = {
        2: {
            "en": "two",
            "es": "dos",
            "fr": "deux",
            "de": "zwei",
            "pt": "dois",
            "it": "due",
            "ru": "два",
            "zh": "两",
            "tr": "iki",
        },
        8: {
            "en": "eight",
            "es": "ocho",
            "fr": "huit",
            "de": "acht",
            "pt": "oito",
            "it": "otto",
            "ru": "восемь",
            "zh": "八",
            "tr": "sekiz",
        },
        9: {
            "en": "nine",
            "es": "nueve",
            "fr": "neuf",
            "de": "neun",
            "pt": "nove",
            "it": "nove",
            "ru": "девять",
            "zh": "九",
            "tr": "dokuz",
        },
    }
    # The sessions kept for the assistant: the one under way and the ones before it.
    sessions = words[assistant_book._KEPT + 1]
    for path, language in ((README, "en"), (README_ES, "es")):
        row = next(line for line in _text(path).splitlines() if line.startswith("| `assistant` |"))
        assert sessions[language] in row
    for language, manual in MANUALS.items():
        assert sessions[language] in _text(manual).partition("### 20.3")[2]
        text = " ".join(_text(manual).split())
        assert words[len(builtin_template_names())][language] in text
        assert words[MAX_CHANNELS_PER_COMPONENT][language] in text
        assert f"{DEFAULT_LOW_SPEED_MPS * 1000:.0f} mm/s" in text
        for port in _default_ports():
            assert str(port) in text


@pytest.mark.parametrize("path", READMES, ids=_doc_id)
def test_quick_starts_link_each_manual_and_use_the_local_language_for_examples(path: Path):
    targets = set(_links(path))
    for language, manual in MANUALS.items():
        dest = manual.relative_to(REPO).as_posix()
        assert f"[{LANGUAGE_NAMES[language]}]({dest})" in _text(path)
    local = MANUAL_ES if path == README_ES else MANUAL_EN
    links = {target.split("#", 1)[0] for target in targets if "MANUAL." in target and "#" in target}
    assert links == {local.relative_to(REPO).as_posix()}


@pytest.mark.parametrize("language", MANUALS)
def test_manual_distinguishes_pedal_time_from_the_coasting_channel(language):
    from lfs_telemetry.telemetry.lap_kpis import PEDAL_ON

    manual = MANUALS[language]
    title = next(title for _, title in headings(manual) if title.startswith("5.2."))
    section = " ".join(_section(manual, title).split())
    assert "`coasting`" in section

    def percent(figure: str) -> str:
        # Turkish writes the mark first: %2.
        return rf"%{figure}(?!\d)" if language == "tr" else rf"(?<!\d){figure}\s*%"

    assert re.search(percent(f"{PEDAL_ON * 100:g}"), section)
    assert re.search(percent("5"), section)
    assert re.search(r"(?<!\d)3\s*(?:m/s|м/с)", section)


@pytest.mark.parametrize("language", sorted(MANUALS))
def test_the_groups_of_channels_are_in_the_order_of_the_panel(language: str):
    from lfs_telemetry.telemetry.channels import GROUP_ORDER, localized_group

    groups = [localized_group(group, language) for group in GROUP_ORDER]
    rows = re.findall(r"^\| \*\*([^*|]+)\*\* \|", _text(MANUALS[language]), flags=re.MULTILINE)
    assert any(rows[first : first + len(groups)] == groups for first in range(len(rows)))


def test_turkish_headings_keep_clear_of_the_dotted_capital_i():
    """Lower-casing İ gives two characters (i and a combining dot).

    The manual window keeps that dot in the anchor of a heading and these checks drop it, so a
    link to such a heading could not satisfy both.
    """
    assert not [title for _level, title in headings(MANUALS["tr"]) if "İ" in title]


def test_the_manuals_are_the_ones_the_application_opens():
    for language, manual in MANUALS.items():
        opened = app_paths.manual_doc_path(language)
        assert opened is not None and opened.name == manual.name
        assert opened.read_bytes() == manual.read_bytes()


# ---------------------------------------------------------------------------
# Developer READMEs: the names in them exist
# ---------------------------------------------------------------------------

#: Endings that make a dotted word a file name, not a Python name.
_FILE_ENDINGS = {
    "py", "md", "txt", "json", "ini", "csv", "exe", "log", "toml", "yml", "ps1",
    "iss", "spec", "bin", "bak", "raf", "pth", "knw", "smx", "pin", "webp", "png",
}  # fmt: skip

#: Where a dotted name of each document is looked up, most specific first.
_NAME_ROOTS = {
    STUDIO_README: ("lfs_telemetry.studio", "lfs_telemetry", ""),
    TELEMETRY_README: ("lfs_telemetry.telemetry", "lfs_telemetry", ""),
}

#: Names the documents use for an object of a class: ``lap.enriched``.
_OBJECTS = {
    "lap": "lfs_telemetry.telemetry.lap.LapTelemetry",
    "lap.axis": "lfs_telemetry.telemetry.lap_position.LapAxis",
    "lap.facts": "lfs_telemetry.telemetry.lap.LapFacts",
    "sample": "lfs_telemetry.telemetry.live.TelemetrySample",
    "MainWindow": "lfs_telemetry.studio.main_window.MainWindow",
    "SignalBus": "lfs_telemetry.studio.signals.SignalBus",
    "LapLoader": "lfs_telemetry.studio.models.lap_loader.LapLoader",
    "WorkspaceState": "lfs_telemetry.app.state.WorkspaceState",
    "CaptureRunner": "lfs_telemetry.app.capture_runner.CaptureRunner",
    "MultiChannelChart": "lfs_telemetry.studio.charts.MultiChannelChart",
    "LapTelemetry": "lfs_telemetry.telemetry.lap.LapTelemetry",
    "StintTelemetry": "lfs_telemetry.telemetry.stint.StintTelemetry",
}


def _has(owner: object, name: str) -> bool:
    if hasattr(owner, name):
        return True
    return name in getattr(owner, "__dataclass_fields__", {})


_MISSING = object()


def _follow(owner: object, names: list[str]) -> object:
    """``owner.a.b`` for ``names == ["a", "b"]``, or :data:`_MISSING`."""
    for name in names:
        if not _has(owner, name):
            return _MISSING
        # A dataclass field without a default exists but has no class attribute.
        owner = getattr(owner, name, None)
    return owner


def _import_dotted(name: str) -> object:
    """The object a full dotted name stands for, or :data:`_MISSING`."""
    parts = name.split(".")
    for cut in range(len(parts), 0, -1):
        try:
            owner: object = importlib.import_module(".".join(parts[:cut]))
        except ImportError:
            continue
        return _follow(owner, parts[cut:])
    return _MISSING


def _name_exists(name: str, roots: tuple[str, ...]) -> bool:
    parts = name.split(".")
    for cut in range(len(parts) - 1, 0, -1):  # ``lap.axis.position_m``: an object's attribute
        target = _OBJECTS.get(".".join(parts[:cut]))
        if target is not None:
            owner = _import_dotted(target)
            return owner is not _MISSING and _has(owner, parts[cut])
    return any(_import_dotted(f"{root}.{name}" if root else name) is not _MISSING for root in roots)


def _code_words(path: Path) -> list[str]:
    """The words a document writes as code, without call brackets."""
    return [word.split("(", 1)[0] for word in re.findall(r"`([^`\n]+)`", prose(path))]


@pytest.mark.parametrize("path", sorted(_NAME_ROOTS), ids=_doc_id)
def test_python_names_in_a_package_readme_exist(path: Path):
    if path == STUDIO_README:
        pytest.importorskip("PySide6")
        pytest.importorskip("pyqtgraph")
    unknown = []
    for word in _code_words(path):
        if not re.fullmatch(r"[A-Za-z_]\w*(\.[A-Za-z_]\w*)+", word):
            continue
        if word.rsplit(".", 1)[1] in _FILE_ENDINGS:
            continue
        if not _name_exists(word, _NAME_ROOTS[path]):
            unknown.append(word)
    assert not unknown, (
        f"{_doc_id(path)} names things the code does not have: {sorted(set(unknown))}"
    )


@pytest.mark.parametrize("path", sorted(_NAME_ROOTS), ids=_doc_id)
def test_files_named_in_a_package_readme_exist(path: Path):
    package = path.parent
    missing = []
    for word in _code_words(path):
        if " " in word or not re.search(r"(\.py|/)$", word):
            continue
        if "/" in word:  # a path: from this package, from src or from the repository
            places = (package, SRC.parent, REPO)
            if not any((place / word).exists() for place in places):
                missing.append(word)
        elif not (list(package.rglob(word)) or list((REPO / "tests").rglob(word))):
            missing.append(word)  # a bare file name: somewhere in the package or the tests
    assert not missing, f"{_doc_id(path)} names files that do not exist: {sorted(set(missing))}"


def test_the_studio_readme_lists_every_tab_panel_and_signal():
    pytest.importorskip("PySide6")
    pytest.importorskip("pyqtgraph")
    from lfs_telemetry.studio import signals, widgets

    text = _text(STUDIO_README)
    for module in ("captures_dock", "channels_dock", "track_map_dock", "track_elevation_dock",
                   "race_dashboard_dock", "workbook_tab", "dampers_tab", "sectors_tab",
                   "stint_tab", "live_tab", "capture_bar", "capture_settings_dialog"):  # fmt: skip
        assert f"widgets/{module}.py" in text
        assert (SRC / "studio" / "widgets" / f"{module}.py").is_file()
    for name in widgets.__all__:
        if name.endswith("Tab"):
            assert f"`{name}`" in text
    bus = [
        name for name, value in vars(signals.SignalBus).items() if type(value).__name__ == "Signal"
    ]
    undocumented = [name for name in bus if name not in text]
    assert not undocumented, f"the Studio README does not explain the signals {undocumented}"
    modules = sorted(p.name for p in (SRC / "studio" / "widgets" / "live_modules").glob("*.py"))
    for name in modules:
        assert name in text or name == "__init__.py", f"overlay module file {name} is not described"


# ---------------------------------------------------------------------------
# The telemetry README: its tables of modules, and the examples run
# ---------------------------------------------------------------------------


def _first_cells(section: str) -> set[str]:
    """The names written as code in the first column of the tables of a section."""
    named: set[str] = set()
    for cell in re.findall(r"^\| (`[^|]+`) \|", section, flags=re.MULTILINE):
        named |= set(re.findall(r"`([\w./]+)`", cell))
    return named


def test_the_module_tables_of_the_telemetry_readme_cover_the_package():
    package = SRC / "telemetry"
    modules = {p.stem for p in package.glob("*.py")} - {"__init__"}
    modules |= {f"{p.name}/" for p in package.iterdir() if (p / "__init__.py").is_file()}
    assert _first_cells(_section(TELEMETRY_README, "2. Modules")) == modules
    track = {f"track.{p.stem}" for p in (package / "track").glob("*.py")} - {"track.__init__"}
    assert _first_cells(_section(TELEMETRY_README, "11. Tracks")) == track


NEEDS_LFS = "<!-- needs-lfs -->"


def _examples() -> list[tuple[Path, Block]]:
    return [
        (path, block)
        for path in EXAMPLE_DOCUMENTS
        for block in fenced_blocks(path)
        if block.language == "python"
    ]


def _example_id(example: tuple[Path, Block]) -> str:
    path, block = example
    return f"{_doc_id(path)}:{block.line}"


@pytest.fixture
def example_folder(tmp_path: Path, monkeypatch) -> Path:
    """A folder laid out like the root of the repository, as far as the examples go."""
    shutil.copytree(
        REPO / "assets", tmp_path / "assets", ignore=shutil.ignore_patterns("*.ico", "source")
    )
    monkeypatch.chdir(tmp_path)
    return tmp_path


def _run(code: str, name: str) -> None:
    exec(compile(code, name, "exec"), {"__name__": "__main__"})


@pytest.mark.parametrize("example", _examples(), ids=_example_id)
def test_python_examples_run(example: tuple[Path, Block], example_folder: Path, capsys):
    block = example[1]
    name = _example_id(example)
    if block.marker == NEEDS_LFS:
        _check_without_running(block.code, name)
        return
    _run(block.code, name)
    assert capsys.readouterr().out.strip(), f"{name} prints nothing: an example shows its result"


def _check_without_running(code: str, name: str) -> None:
    """An example that needs LFS: it compiles, its imports work, its calls fit."""
    tree = ast.parse(code, name)
    compile(tree, name, "exec")
    imports = [node for node in tree.body if isinstance(node, (ast.Import, ast.ImportFrom))]
    names: dict[str, object] = {}
    exec(compile(ast.Module(imports, []), name, "exec"), names)
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)):
            continue
        target = names.get(node.func.id)
        if target is None or getattr(target, "__module__", "").split(".")[0] != "lfs_telemetry":
            continue
        positional = [None] * len(node.args)
        keywords = {kw.arg: None for kw in node.keywords if kw.arg}
        inspect.signature(target).bind(*positional, **keywords)  # TypeError if they do not fit


def test_the_readmes_have_examples_and_few_need_lfs():
    examples = _examples()
    assert {path for path, _block in examples} == set(EXAMPLE_DOCUMENTS)
    need_lfs = [_example_id(e) for e in examples if e[1].marker == NEEDS_LFS]
    assert len(need_lfs) <= 1, f"keep the examples that need LFS to a minimum: {need_lfs}"
    assert len(examples) - len(need_lfs) >= 10
    # They all work on the sample laps of the repository, which are named as they are.
    named = set()
    for path in EXAMPLE_DOCUMENTS:
        named |= set(re.findall(r"assets/(synthetic_\w+\.csv)", _text(path)))
    assert named == {p.name for p in (REPO / "assets").glob("*.csv")}


def test_the_example_of_the_package_docstring_runs(example_folder: Path, capsys):
    """``lfs_telemetry.telemetry.__doc__`` shows the same API as its README."""
    import lfs_telemetry.telemetry as package

    lines = inspect.cleandoc(package.__doc__ or "").splitlines()
    blocks: list[list[str]] = []
    for number, line in enumerate(lines):
        if not line.rstrip().endswith("::"):
            continue
        block = []
        for text in lines[number + 1 :]:
            if text.strip() and not text.startswith("    "):
                break
            block.append(text[4:])
        blocks.append(block)
    assert blocks, "the package docstring has an example"
    for block in blocks:
        _run("\n".join(block), "lfs_telemetry.telemetry.__doc__")
    assert capsys.readouterr().out.strip()
    assert "README.md" in (package.__doc__ or "")


if __name__ == "__main__":  # python -m tests.test_docs
    with contextlib.suppress(BrokenPipeError):
        changed = regenerate_readme_tables()
        print("README.md: option tables rewritten" if changed else "README.md: nothing to change")
