# Changelog

Notable changes to LFS Race Engineer. This project follows semantic
versioning; dates are UTC.

## [Unreleased]

### Added

- A log file. Studio writes `logs\studio.log` in its data folder; an
  unexpected error is recorded there with its traceback and reported in
  a dialog that names the file, instead of vanishing silently.
- *Help → User manual…* (Shift+F1) opens the manual inside the app. The
  viewer existed but was not connected to any menu.

### Changed

- **One folder for everything the app stores about you**:
  `%LOCALAPPDATA%\LFS Race Engineer` now holds the settings
  (`settings.ini`), the lap cache, your workbooks, the car calibration
  store, the track-image calibration and the logs. On first start the
  app moves them there from the registry and from the three folders
  older versions used (`lfs-telemetry-viewer`, `LFS-Race-Engineer`,
  `~/.lfs-telemetry`). The old lap cache is deleted rather than moved:
  it is rebuilt on demand.
- **One product name.** The window title, *About* and the command-line
  help say "LFS Race Engineer" (the window used to say "LFS Telemetry
  Studio").
- **Captures default to `Documents\LFS Race Engineer`**, and the app
  reopens the workspace you used last. If an older version left a
  `captures` folder next to the program, it keeps being used until you
  choose another one. The installer no longer creates that folder.
- Opening a capture `.csv` directly (command-line argument or the
  optional file association) opens its folder and selects the file.
- **The lap cache has a size limit** (512 MB; set
  `LFS_RACE_ENGINEER_CACHE_MB` to change it) and drops the laps you have
  not opened for longest. Each entry is about 40 % smaller. *File →
  Clear Lap Cache* now deletes the cache on disk and says how much it
  freed; it used to clear only the laps held in memory.
- Studio keeps at most 12 loaded laps in memory instead of every lap
  opened during the session.
- The installed app is smaller again (about 286 MB on disk, from 334 MB
  in 0.5.3 and 375 MB in 0.5.2): it no longer carries the test-suites of
  SciPy, the examples of pyqtgraph, the software OpenGL renderer, Qt
  Network, unused Qt translations or the OpenVR libraries of other
  platforms.
- The track map images are WebP instead of TIFF: 6 MB instead of 66 MB,
  same size in pixels. You can still drop your own `<ENV>.png`, `.jpg`
  or `.tif` next to them.
- Installer: it asks you to close the app instead of replacing files in
  use, requires Windows 10 1809 or newer, ships the licence texts of
  every bundled library (`THIRD_PARTY_NOTICES.txt`), and the uninstaller
  offers to delete your settings folder (default: keep it).

### Removed

- `assets/source/mods/mod_sizes.json`, a table of mod-car dimensions
  derived from another tool's database. Nothing in the application read
  it. `CREDITS.md` now lists every piece of third-party material that
  is distributed, with its origin and terms.

### Fixed

- Starting a capture failed when the app was installed for all users,
  because the default captures folder was inside the (read-only)
  install directory.
- Derived channels are recomputed after a car calibration, a new
  racing-line file or an app upgrade. The lap cache used to keep
  serving the channels computed before the change.
- *Configure LFS* no longer damages `cfg.txt` lines that contain
  unusual characters (a player name with byte 0x85 was split in two),
  keeps the file's line endings, writes the file atomically and uses
  the ports selected in the Capture tab. It refuses to patch while LFS
  is running, because LFS rewrites `cfg.txt` on exit and the patch was
  silently lost. The confirmation now mentions the `/insim` step.

## [0.5.3] — 2026-12-16

Maintenance release: three bugs that stopped the app or lost work, and
a build pipeline that produces the installer from a tagged commit.

### Added

- `LFS_RACE_ENGINEER_HOME`: when this environment variable is set, the
  settings, lap cache, user workbooks, car calibration and track-overlay
  calibration live under that folder instead of the registry and the
  user profile. Useful as a portable mode.

### Changed

- The installer is built from a clean, hash-locked environment by one
  script (`scripts/build.ps1`), and every build is self-tested before it
  is packaged. The installed app is about 45 MB smaller because it no
  longer carries libraries that only happened to be on the build machine.
- The installer adds `LICENSE.txt` and `CREDITS.txt`, and no longer
  creates an unused `exports` folder or offers a Quick Launch shortcut.
- The Studio extra depends on `PySide6-Essentials` (QtCore, QtGui and
  QtWidgets are all the app uses) instead of the full `PySide6`.

### Fixed

- Running the test-suite no longer writes to the real Windows registry
  or the real lap cache. Every module now gets its settings from one
  provider and each test runs against an empty temporary profile; the
  run fails if the real profile changes.
- `lfs-telemetry raf-import` starts again. It failed with
  `ModuleNotFoundError` before converting anything; importing a RAF from
  the Studio menu was not affected.
- Starting a capture from Studio works when the app runs from source or
  from a pip install: the capture process is launched with
  `python -m lfs_telemetry` (the previous `-m lfs_telemetry.cli` could
  not be executed). The packaged `.exe` was not affected.
- A CSV that is not a capture (another program's export, another text
  encoding) no longer prevents Studio from starting: the workspace scan
  skips it. Captures re-saved with a byte-order mark are listed and load
  normally.
- Closing the window while a workbook has unsaved changes no longer
  loses them when *Save* is chosen and the save does not complete (name
  prompt dismissed, write error): the window stays open. Previously it
  closed anyway and left the capture process running.
- A lap-cache entry written by a different pandas or numpy version is
  discarded and rebuilt instead of making the lap fail to open.
- The packaged app knows its own version. *Help → About* showed
  `0.0.0+local` and the `.exe` had no version resource; both now show the
  real version, and About also names the commit the build came from.

## [0.5.2] — 2026-07-03

### Changed

- **VR overlays stay fixed in the cockpit.** Panels are anchored in
  SteamVR *seated* space (`setOverlayTransformAbsolute` with
  `TrackingUniverseSeated`) rather than tracking the headset, so they
  hold their place when you look around. Recenter the VR view (SteamVR
  or LFS) to set where they sit.
- The VR status label under *Mirror overlays to VR* refreshes live and
  reports the connected HMD, whether LFS currently owns the VR scene
  (`LFS scene detected`), and the display device configured in LFS's
  `cfg.txt`.
- The VR mirror copies each frame once — straight from the `QImage`
  memoryview into the OpenVR pixel buffer — instead of twice per panel
  on every tick.

### Fixed

- LFS VR-headset detection reads the current `G3D_OPTIONS` line in
  `cfg.txt` (display-device and VR-system fields), while still
  recognising the legacy `OpenVR Mode` / `Oculus Mode` lines. Installs
  configured for an OpenVR or Oculus headset are identified correctly
  and shown in the VR status label.
- **VR overlay panels now render their text on high-DPI displays.** The
  off-screen frame is rasterised at the widget's device pixel ratio, so
  on 4K / 150–200 % scaling the numbers appear in the headset instead
  of just the panel background.

## [0.5.1] — 2026-07-02

### Fixed

- **VR mirror now renders inside the headset.** The SteamVR / OpenVR
  overlay path handed plain Python objects (a tuple and `bytes`) to
  pyopenvr calls that marshal through `ctypes.byref`, so every frame
  failed silently — the overlay appeared on the monitor but never in
  VR. The HMD-relative transform (`HmdMatrix34_t`) and the pixel buffer
  are now proper ctypes objects. The bug was runtime-agnostic, so this
  fixes Windows Mixed Reality (e.g. Samsung Odyssey+), Oculus and Valve
  Index alike.
- The capture subprocess is now stopped when the Studio window closes,
  so it no longer keeps the OutSim / OutGauge / InSim ports open or
  writes CSVs after you exit.
- The Live, Race-dashboard and Track-map docks stop their internal
  timers on close, avoiding stray callbacks during shutdown.
- `IS_CON` (car-to-car contact) now uses the correct 16-byte layout.
- `IS_MAL` (allowed-mods) parsing clamps the mod count to the packet
  length, so a truncated/malformed packet can no longer synthesise
  bogus mod IDs.
- RAF import reports a clear error on a malformed/undersized block
  header instead of crashing with a raw `struct` error.
- The Track-map SMX / KNW overlay now honours the configured LFS
  install folder instead of assuming `C:\LFS`.
- The lateral-grip (μ) aero fit no longer drops the fastest sample from
  its last speed bin.

### Changed

- Released builds bundle the VR mirror reliably: `openvr` is now part of
  the `[build]` extra (Windows).
- The Track-map dock reuses the shared racing-line CSV parser
  (`racing_line_loader`) instead of a private copy.
- Documentation reviewed end-to-end to match the current architecture;
  the user manual now lists every live-overlay module (added the
  speed-delta and pit-limiter entries).

### Removed

- Staged live-overlay modules that were never wired into the UI
  (mini-map, gap compass, TC/ABS slip LED).
