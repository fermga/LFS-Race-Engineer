# Contributing

The [localization guide](LOCALIZATION.md) lists the nine supported
languages, their catalogues and the checks for each translation.

Use these steps to reproduce the checks that run on a pull request.

## Set up

```powershell
git clone https://github.com/fermga/LFS-Race-Engineer.git
cd LFS-Race-Engineer
uv venv
uv pip install -e ".[dev,scripts]"
.\.venv\Scripts\pre-commit install
```

Use Python 3.11 or newer. The test suite runs on Windows and Linux with Qt
in offscreen mode. Install Node.js to run the browser tests for Observer.
The `scripts` extra includes the plotting tools used by the documentation tests.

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

## Releases

For a release, a maintainer updates `version` in `pyproject.toml`, moves the
`Unreleased` notes under the new version in `CHANGELOG.md` and pushes an
annotated tag `vX.Y.Z`. The `release` workflow builds, self-tests and
publishes the installer.
