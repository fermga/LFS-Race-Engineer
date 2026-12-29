# Contributing

The [localization guide](LOCALIZATION.md) lists the nine supported
languages, their catalogues and the checks for each translation.

Use these steps to reproduce the checks that run on a pull request.

## Set up

```powershell
git clone https://github.com/fermga/LFS-Race-Engineer.git
cd LFS-Race-Engineer
uv venv
uv pip install -e ".[dev,scripts,video,vr]"
.\.venv\Scripts\pre-commit install
```

Use Python 3.11 or newer. The test suite runs on Windows and Linux with Qt
in offscreen mode. Install Node.js to run the browser tests for Observer.
The `scripts` extra includes the plotting tools used by the documentation tests.
`video` and `vr` install the video of LFS and the SteamVR mirror on Windows and
nothing on Linux. Without them the tests of those parts are skipped.

## Before you push

```powershell
.\.venv\Scripts\python -m ruff check .
.\.venv\Scripts\python -m ruff format --check .
.\.venv\Scripts\python -m mypy src
.\.venv\Scripts\python -m vulture src/lfs_telemetry tools/vulture_allowlist.py --min-confidence 60
.\.venv\Scripts\python -m pytest -q --cov --cov-report=term
```

These checks match the lint and test jobs in CI. The coverage floor
is set in `[tool.coverage.report]` in `pyproject.toml`.
Continuous integration covers Python 3.11, 3.12 and 3.13 on Linux, 3.13 on
Windows and a separate run on Windows with Python 3.11 and the minimum
dependency versions of `requirements/min-versions.txt`. When you raise a
lower bound in `pyproject.toml`, change it in that file too.

- **Tests use isolated profiles.** A guard compares the application's
  Windows registry keys and user folders before and after the suite
  and fails the run if they change. Use `lfs_telemetry.lfs_paths.settings()`
  for settings and `lfs_telemetry.user_dirs` for folders.
- **Keep the game folder separate.** Telemetry comes over the network.
  Import copies from outside the game folder. Manual setup only checks
  the clipboard at the user's request. Never log or store the copied text.
- **Limit automatic setup to the selected local Windows installation.**
  With LFS closed, inspect `cfg.txt` only on request. Require a preview
  and confirmation before applying or undoing persistent OutSim and
  OutGauge changes. Keep one undo per installation in the local profile,
  limited to affected settings. Reject conflicts and unsafe file access.
  Starting LFS separately passes the InSim port and optional display mode.
  Never start capture, sharing or spectator options with that action.
- **Keep spectator launch separate.** On Windows, *Launch LFS for
  spectating* passes only the configured
  InSim port to the selected `LFS.exe`. Two independent launch options
  allow temporary changes to `cfg.txt`. **Show pedals in LFS** may set
  bit `0x80` of `Screen Flags`. **Hide chase mirror** may change
  `Mirror Follow 1` to `0`. Require a unique valid entry for each.
  Never touch `Mirror Internal` or copy other settings into the recovery
  record. Restore only the changed values on exit. With both boxes
  unchecked, skip all access to `cfg.txt` on launch.
  Only a separate recovery for an earlier build may restore
  `OutGauge Mode` with LFS closed, and only if the mode is still 2.
  Test launch and recovery with temporary files outside the game folder.
- **Keep Observer inputs separate.** Never include a driver's private
  inputs in public timing. *Race engineer* shows inputs only for the
  verified local driver. The spectator video caption uses the confirmed
  camera car in the same timing frame. LFS draws its own pedal display.
- **Start every Internet invitation read-only.** Only local Studio may
  approve a guest. Only in *Spectator*, with capture stopped and InSim
  camera permission, may the host grant that guest manual LFS driver
  and view selection for the current invitation. Transferring control
  revokes the previous operator's grant and pending commands. Keep cards
  and map tracking independent. *Race engineer* has no camera controls.
  Keep the LAN listener, local video sharing, *Auto*, LFS
  panel choices, replay commands and skin requests out of the tunnel.
  F12 requires separate approval. Local control links cover one stop.
  In a race, suspend the remote device grant on pit entry or handover.
  Allow revocation while paused and resume only for the same authorised
  device, local driver, car and race. Recheck the driver over loopback
  before sending each reviewed and confirmed order. Never relay arbitrary
  commands or replay old orders. During a handover share only public timing
  with the remote engineer. Pause video and disable controls.
  Track the car by `entry_id` for cards and the map. Include `handover.count`
  in driver identity checks, even when both drivers use the same name.
  Test the dedicated loopback listener with a fake connector, including
  wrong origins, expiry, mode changes and immediate rejection of pending
  commands on revocation without ending timing or video. Keep invitation
  URLs, guest codes, cookies and WebRTC descriptions out of logs.
- **The laps of the session are private telemetry.** Serve the list and
  each lap only in *Race engineer*, for the verified local driver, and
  forget them when the driver, the car, the track or the mode changes.
  An Internet guest reads them only while the host ticks that device's
  own box, which is a permission to read and nothing else. The page shows
  the laps and keeps them in memory: never add a way to save one or to
  store it in the browser.
- **The header image goes to everyone who opens the page.** Serve only the
  small copy that the menu bar shows, as a PNG with none of the metadata of
  the file the user chose, and say in the manuals that guests see it.
- **An assistant reads, and only what the user asks it.** The server of
  `app/assistant_server.py` answers once the user has given leave in
  Studio, which counts at once when it is taken away. Its tools read, and
  the only one that changes something opens a lap, a page or a corner in
  the window. Never add one that writes a setup, a lap, a setting or an
  order to LFS, nor send the assistant a question of the application: it
  hears the user alone. In the settings of another program touch our entry
  and nothing else, and stop when they are not written as expected. The
  tests use a folder that stands for the user's, never the real programs.
- **A fix comes with a test that fails without it.** Build the bytes or
  frame in the test so it runs without LFS or a real capture.
- **Real files are optional and stay out of the repository.** A few tests
  also read a real capture, a RAF lap, the SMX meshes or the track files
  of LFS, and are skipped without them. `tests/real_files.py` names the
  environment variable of each and the folder under `assets` that git
  ignores. Never commit those files, and never write a path of your own
  machine in a test.
- **The documents are tested too.** `tests/test_docs.py` runs the
  self-contained Python examples and checks the CLI options and defaults
  in the English and Spanish READMEs against the parser. Run
  `python -m tests.test_docs` to regenerate the English tables. Edit the
  descriptions in [README.es.md](README.es.md) by hand.
- **Keep the manuals and interface in sync.** Tests compare the manuals
  with the running UI. When you rename a control, update the catalogues
  and every affected reference in `src/lfs_telemetry/data/docs/` in the
  same commit. Check all nine manuals (English, Spanish, French, German,
  Italian, Portuguese, Russian, Simplified Chinese and Turkish).
- **Check protocol and file formats against the LFS documentation.**
  See `InSim.txt`, `OutSimPack.txt` and
  <https://en.lfsmanual.net/wiki/File_Formats>. OutSim acceleration and
  velocity use world axes. The wheel order is RL, RR, FL, FR.

## Commits and pull requests

- One logical change per commit, subject `type(scope): summary` in
  English (`fix(capture): ...`, `feat(studio): ...`, `docs: ...`).
- Add a line to the `Unreleased` section of `CHANGELOG.md` when the
  change is visible to users.
- Keep generated files (`tracks/`, `src/lfs_telemetry/data/racing_lines/*.png`,
  `reports/`, build output) out of commits. The pre-commit hook rejects
  files over 2 MB.

## Repository layout

```text
src/lfs_telemetry/
  cli/
  capture/
  telemetry/
    protocol/
    track/
  studio/
    widgets/
    charts/
    models/
    vr/
  app/
  data/
    racing_lines/
    tracks/
    config/
    docs/
    fonts/
  lfs_config.py
  lfs_paths.py
  user_dirs.py
  app_paths.py
  signs.py
tests/
scripts/
tools/
assets/
docs/
plugin/
installer/
requirements/
```

| Path | Role |
| --- | --- |
| `cli`, `capture` | Commands, lap tracking, CSV writing and live snapshots. |
| `telemetry` | Packet formats and InSim client in `protocol`, track geometry in `track`, lap and stint analysis, comparison, sectors and channels. |
| `studio` | PySide6 interface. Widgets include analysis pages, dialogs and overlay modules. Charts use pyqtgraph. Models handle indexing, selection and loading. The VR mirror uses SteamVR. |
| `app` | Shared capture runner, loaded laps, observer server and web page, and the server that the user's assistant reads from. |
| `data` | Bundled track tables and manifest, pictures, configuration examples, user manuals in all nine languages and the typefaces. |
| `lfs_config.py`, `lfs_paths.py` | Manual connection instructions and application settings. |
| `user_dirs.py`, `app_paths.py` | User profile and package resources respectively. |
| `signs.py` | Outlines of the signs, the arrow of a car, the tyres, the pedals and the steering wheel that the overlay and Observer both draw, with the lamp steps, the measures of the dials and the scales they share. |
| `tests`, `assets` | Automated tests, two synthetic laps and the icon. |
| `scripts`, `tools` | Build and diagnostics, reporting and sample generation. |
| `docs` | The website, as GitHub Pages serves it. `tools/build_site.py` writes its pages. |
| `plugin`, `.claude-plugin` | [The plugin](plugin/README.md) for assistants, and the list from which they install it. |
| `installer`, `requirements` | Inno Setup script, locked build dependencies and minimum supported versions. |

## Scripts and tools

These utilities run from the source checkout. For scripts that plot data,
install matplotlib with `pip install -e ".[scripts]"`. Try
`python scripts/motec_view.py assets/synthetic_BL1_FBM_lap01.csv` at the
repository root.

- For a connection check, stop capture before running `sniff_udp.py`
  for packet counts or `live_inspect.py` for decoded values.
- For a lap review, `motec_view.py` and `wheel_view.py` draw charts.
  `full_lap_plots.py` saves images and `full_lap_report.py` writes
  channel statistics. `synth_stint_v2.py` creates synthetic laps.
- For circuit data, `track_view.py` and `racing_line_view.py` work on
  copies of track files. `convert_track_images.py` turns the aerial pictures
  that LFS publishes into the WebP ones of the maps.
- For colours that share a map or a chart, `colour_palette.py` measures
  how alike they look and tunes them apart.
- For [the website](#the-website), `build_site.py` writes the pages and
  `site_stats.py` says how many downloads each version has.
- Use `build.ps1` to package the app. Run `test_installer.ps1` only on
  a disposable Windows machine because it installs and removes real
  applications.

<!-- BEGIN scripts -->
| File | Reads | Writes or shows |
| --- | --- | --- |
| `scripts/build.ps1` | the project and a build environment | the packaged application in `dist\`, self-tested, and with `-Installer` the installer in `installer\Output\` |
| `scripts/convert_track_images.py` | pictures Qt can read (TIFF, PNG, JPEG) | the same pictures as WebP, by default into the package's `data/tracks` |
| `scripts/live_inspect.py` | OutSim and OutGauge from a running LFS, InSim with `--insim` | a text screen of what arrives, four times a second |
| `scripts/motec_view.py` | one lap CSV | three figures (traces, G-G diagram, map) in windows, or as PNG with `--output` |
| `scripts/pyi_hooks/hook-pyqtgraph.py` | nothing: PyInstaller loads it during the build | the list of pyqtgraph modules to package |
| `scripts/racing_line_view.py` | copies of `.pth` and `.knw` track files | the track tables `<TRACK>_racing.csv`, their summary and manifest, and a PNG per track unless `--no-png` |
| `scripts/sniff_udp.py` | the two UDP ports, with nothing from the package | a count of the datagrams received and their sizes, once a second |
| `scripts/test_installer.ps1` | a setup program, and optionally the one of the previous release | nothing: it installs, runs the installed program, updates and uninstalls on a throw-away machine, and fails if any step does |
| `scripts/third_party_notices.py` | the licences of the libraries in the build environment | `THIRD_PARTY_NOTICES.txt`, at the path given |
| `scripts/track_view.py` | copies of `.pth` track files | per track, an overview PNG and a per-node CSV in `tracks/` |
| `scripts/wheel_view.py` | one lap CSV | three per-wheel figures (tyres, friction use, balance) in windows, or as PNG with `--output` |
| `tools/build_site.py` | the template and the texts of `tools/site`, and the captures of `docs/assets/img` | the pages of the website in `docs/`, one per language, or with `--check` whether they are up to date |
| `tools/colour_palette.py` | a palette file of `tools/palettes`, such as `map_arrows.json`, `grip_layer.json` or `lamps.json` | the pairs of colours that look most alike, also to colour-blind readers, and with `--tune` the tones that keep them furthest apart |
| `tools/full_lap_plots.py` | one lap CSV | nine PNG plots in the folder given |
| `tools/full_lap_report.py` | one lap CSV | a Markdown report and a JSON file with the range of every channel |
| `tools/race_fonts.py` | nothing: the letters are drawn in the script, which needs fonttools and skia-pathops | the two typefaces of the overlay and the LFS skin, in the folder given |
| `tools/site_stats.py` | the releases on GitHub and, with `gh` signed in, the visits to the repository | the downloads of the installer by version, and who visits |
| `tools/synth_stint_v2.py` | a track table and a car code | synthetic laps as capture files (the two in `assets/` were made with it) |
| `tools/vulture_allowlist.py` | nothing: vulture reads it next to the sources | the names vulture would report as unused although something it cannot see uses them, each with its reason |
<!-- END scripts -->

## The website

<https://fermga.github.io/LFS-Race-Engineer/> has one page in each language of
the application. GitHub Pages serves the `docs` folder of `main` as it is.

- The words are in `tools/site/texts`, one file per language with the same
  keys. Write the words of the interface as `[[Observer]]`, with the name the
  application shows in that language. The page itself is
  `tools/site/template.html`.
- After a change run `python tools/build_site.py`. A test fails while the
  pages in `docs` are not the ones the sources give.
- The captures are WebP pictures 1600 pixels wide, in
  `docs/assets/img/<language>`. They show AI drivers, never the names of real
  ones.
- The download buttons ask GitHub for the latest release, so a new version
  needs no change here.
- `COUNTER` in `tools/build_site.py` is the name of the site in
  [GoatCounter](https://www.goatcounter.com/), which counts visits and clicks
  on a download without cookies. It counts only on the published site, and
  not for browsers that ask not to be tracked. Whoever has the account sees
  the figures at <https://lfs-race-engineer.goatcounter.com>. With an empty
  name nothing is counted. To leave your own visits out, open the site once
  with `#toggle-goatcounter` at the end of its address. Downloads are counted
  by GitHub: `python tools/site_stats.py` lists them.

## The plugin for assistants

Assistants install [the plugin](plugin/README.md) from `main`, so a merge
publishes it. It has a version of its own, the same in `plugin/plugin.json`
and in `plugin/.claude-plugin/plugin.json`: raise it whenever anything in the
folder changes, or the assistants that have it keep the copy they made.

It brings no program. `start.cmd` starts the installed one, which Setup
leaves written under *App Paths* in the registry. `scripts/test_installer.ps1`
tries it with the real thing.

## Tests that need LFS

The following opt-in tests require a running LFS.

```powershell
$env:LFS_TELEMETRY_LIVE_TEST = "1"
python -m pytest tests/test_live_lfs_integration.py -v
```

Their connection and timeout settings come from `LFS_TELEMETRY_HOST`,
`LFS_TELEMETRY_INSIM_PORT`, `LFS_TELEMETRY_OUTSIM_PORT`,
`LFS_TELEMETRY_OUTGAUGE_PORT`, `LFS_TELEMETRY_ADMIN` and
`LFS_TELEMETRY_TIMEOUT`.

## Building the Windows installer

Use a clean Python 3.13 environment and the locked dependencies from
`requirements/build-win.txt`. This keeps unrelated libraries out of the
bundle. To update the lock file after changing dependencies, use the
command in its header.

`scripts/build.ps1` runs in Windows PowerShell 5.1 and PowerShell 7.
It reads the version from `pyproject.toml`, records the Git commit,
packages the application with PyInstaller and runs the self-test. Use
step 2 below for the application alone or step 3 to include the installer.
Step 3 needs Inno Setup 6.3 or newer.

```powershell
# 1. A clean build environment with exactly the locked dependencies.
uv venv .venv-build --python 3.13
uv pip install --python .venv-build\Scripts\python.exe --require-hashes -r requirements\build-win.txt
uv pip install --python .venv-build\Scripts\python.exe --no-deps .

# 2. The application: dist\lfs-race-engineer\lfs-race-engineer.exe
.\scripts\build.ps1

# 3. The application and the installer: installer\Output\lfs-race-engineer-setup-<version>.exe (+ .sha256)
.\scripts\build.ps1 -Installer
```

The packaged self-test (`lfs-race-engineer.exe --self-test report.json`)
uses a temporary profile. It builds the main window, checks the manual
connection dialog, reads a track table and picture, processes a sample
lap and draws a chart. The script checks the reported version and commit.
For upgrade testing, also start Studio normally with a copy of an earlier
profile and verify that it closes and reopens with the same selection.

The installer puts the guides and licence files beside the executable.
The `_internal` folder contains the build record, bundled resources and
libraries.

```text
lfs-race-engineer.exe
README.txt
README.es.txt
LICENSE.txt
CREDITS.txt
THIRD_PARTY_NOTICES.txt
_internal\
  build_info.json
  lfs_telemetry\data\
  ...
```

The installer script `installer/lfs-race-engineer.iss` supports all nine Studio
languages. It asks you to close Studio before replacing files. A copy of
the program that an assistant has started has no window to close, so Setup
ends it. Choose an empty folder for a new installation or the existing
installation for an update. Uninstalling preserves your recordings, profile,
saved views and calibrations.

## Releases

For a release, a maintainer updates `version` in `pyproject.toml`, moves the
`Unreleased` notes under the new version in `CHANGELOG.md` and pushes an
annotated tag `vX.Y.Z`.

A pushed `vX.Y.Z` tag triggers `.github/workflows/release.yml`. The
version must match `pyproject.toml` and have a section in `CHANGELOG.md`.
The workflow builds on Windows, checks the package and exercises
installation, an update from the latest published Windows installer and removal.
At the same time it runs every job of `test.yml` on the tagged commit.
When the build and all those jobs pass, it publishes the installer, its
SHA-256 and the matching release notes. If one fails, nothing is published.
Fix it and run the failed jobs again, or tag a new version.
Manual *Run workflow* does the same without publishing and uploads the
installer as a workflow artifact. Running the local build script keeps the
output on your computer.
