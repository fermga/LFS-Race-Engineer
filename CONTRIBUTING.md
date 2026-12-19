# Contributing

Thanks for helping. This is a small project; these notes cover what a
change needs to be merged.

## Set up

```powershell
git clone https://github.com/fermga/LFS-Race-Engineer.git
cd LFS-Race-Engineer
uv venv
uv pip install -e ".[dev]"
.\.venv\Scripts\pre-commit install
```

Python 3.11 or newer. Windows is the target platform; the test-suite also
runs on Linux (Qt off-screen).

## Before you push

```powershell
.\.venv\Scripts\python -m ruff check .
.\.venv\Scripts\python -m ruff format .
.\.venv\Scripts\python -m mypy src
.\.venv\Scripts\python -m pytest -q
```

CI runs the same four commands, plus a coverage floor
(`[tool.coverage.report] fail_under` in `pyproject.toml`).

- **Tests are hermetic.** They never read or write your registry, your
  lap cache or your settings; the run fails if they do. Do not build a
  `QSettings` yourself: use `lfs_telemetry.lfs_paths.settings()`, and
  `lfs_telemetry.user_dirs` for folders.
- **A fix comes with a test that fails without it.** Tests must not need
  an LFS install or a real capture: build the bytes or the frame in the
  test.
- **The documents are tested too.** `tests/test_docs.py` runs every
  Python example of the READMEs, compares the option tables of the
  README with `--help` (`python -m tests.test_docs` rewrites them) and
  checks that the manuals name only menus, keys and texts the window
  has. When you rename something on screen, change both manuals
  (`src/lfs_telemetry/data/docs/MANUAL.en.md` and `MANUAL.es.md`) in the
  same commit.
- **Protocol and file formats follow the LFS documentation**
  (`docs\InSim.txt` and `docs\OutSimPack.txt` in your LFS folder, and
  <https://en.lfsmanual.net/wiki/File_Formats>), not memory. OutSim
  acceleration and velocity are world-frame; wheel order is RL, RR, FL,
  FR.

## Commits and pull requests

- One logical change per commit, subject `type(scope): summary` in
  English (`fix(capture): ...`, `feat(studio): ...`, `docs: ...`).
- Add a line to the `Unreleased` section of `CHANGELOG.md` when the
  change is visible to users.
- Do not commit generated files (`tracks/`, `src/lfs_telemetry/data/racing_lines/*.png`,
  `reports/`, build output) or files over 2 MB; the pre-commit hook
  rejects them.

## Releases

Maintainers only: bump `version` in `pyproject.toml`, move the
`Unreleased` notes under the new version in `CHANGELOG.md`, and push an
annotated tag `vX.Y.Z`. The `release` workflow builds, self-tests and
publishes the installer.
