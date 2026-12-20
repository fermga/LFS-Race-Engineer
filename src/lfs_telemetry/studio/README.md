# `lfs_telemetry.studio`: the desktop application

Studio is the PySide6 and pyqtgraph window of LFS Race Engineer. This
page is for someone about to change it: what the pieces are, how data
moves between them, and the rules the code follows. What the user sees
is described in the [user manual](../data/docs/MANUAL.en.md).

Studio only shows and arranges. Reading LFS, the file format, laps,
comparison and every derived channel live in
[`lfs_telemetry.telemetry`](../telemetry/README.md), which does not
import Qt; the capture itself runs in another process.

- Entry points: the `lfs-race-engineer` script and
  `python -m lfs_telemetry.studio`, both `__main__.main`.
- Dependencies: `PySide6-Essentials` and `pyqtgraph` (the `studio`
  extra). Only QtCore, QtGui and QtWidgets are used.
- File paths below are relative to this folder; dotted names are
  relative to `lfs_telemetry.studio` unless they start with another
  package of `lfs_telemetry`.

## 1. Start-up

`__main__.main` does, in this order:

1. `--cli ...` as first argument: run the command line instead
   (`lfs_telemetry.cli.main`). The packaged executable has no
   `python -m`, so this is how Studio starts its own capture process.
   `--self-test [report.json]` builds the window off-screen, checks the
   bundled data and writes a report; the build script uses it.
2. `logging_setup.configure_logging`: a rotating log file in the user
   data folder and a dialog for unexpected errors.
3. `user_dirs.migrate_legacy_files` and
   `lfs_paths.migrate_legacy_settings`: move what versions up to 0.5
   kept in the registry and in other folders.
4. `__main__.resolve_workspace`: the folder to open (the argument, the
   last one used, or the default captures folder) and, when the argument
   was a file, the capture to select.
5. `app.create_app`: the `QApplication`, the dark theme
   (`theme.apply_dark_palette`, `theme.configure_pyqtgraph`), the
   translator (`i18n.install_translator`) and the
   `app.GuiThreadCollector` (see [Threads](#6-threads)). Calling it
   again returns the same application (the tests do it all the time);
   the theme is applied once per application.
6. `main_window.MainWindow(workspace)`, shown; then
   `MainWindow.start_lfs_link` (only here does the window start looking
   for LFS: one built by a test or by `--self-test` opens no connection)
   and `MainWindow.open_capture` if a file was given.

## 2. The main window

`main_window.MainWindow` is an ordinary `QMainWindow` with a menu bar,
the capture bar under it, a status bar, six dock widgets and a central
tab widget.

The capture bar is `widgets/capture_bar.py` (`CaptureBar`) inside a
`QToolBar` that cannot be moved, floated or hidden: the button that
starts and stops a capture, the light of the link to LFS and the button
of the capture settings, on show whatever tab is open (see
[Capture and live data](#5-capture-and-live-data)).

| Dock (object name) | Widget | Side |
| --- | --- | --- |
| `CapturesDock` | `widgets/captures_dock.py` | left |
| `TrackMapDock` | `widgets/track_map_dock.py` | left, under the captures |
| `TrackElevationDock` | `widgets/track_elevation_dock.py` | left, tabbed with the map |
| `ChannelsDock` | `widgets/channels_dock.py` | right, on screen only while the Workbook tab is (`MainWindow._sync_channels_dock`) |
| `CaptureLogDock` | `widgets/capture_bar.py` (`CaptureLogPanel`) | bottom, hidden until asked for in the View menu |

`widgets/race_dashboard_dock.py` (`RaceDashboardDock`, the live data of
the overlay in one panel) is not in the window for now: the owner does
not use it, and the Observer tab took its place. The widget and its
tests are kept.

The centre is `widgets.center_tabs.CenterTabs`, a `QTabWidget` with, in
order:

| Tab | Widget |
| --- | --- |
| Summary, Tyres, Handling balance, Brakes, Suspension, Engine | `widgets/question_page.py` (`QuestionPage`), one per `PageSpec` of `widgets/question_pages.py` |
| Set-up | `widgets/setup_page.py` (`SetupPage`) |
| Dampers | `widgets/dampers_tab.py` (`DampersTab`) |
| Sectors | `widgets/sectors_tab.py` (`SectorsTab`) |
| Stint | `widgets/stint_tab.py` (`StintTab`) |
| Workbook | `widgets/workbook_tab.py` (`WorkbookTab`) |
| Overlay | `widgets/live_tab.py` (`LiveTab`) |
| Observer | `widgets/observer_tab.py` (`ObserverTab`) |

A question page answers one question about the laps: a row of figures
(`widgets/_tiles.py`, worked out by `telemetry.lap_kpis`), the delta to
the reference lap once, and graphs with a line on how to read each. What
a page shows is data (`PageSpec`: tiles and sections); the laps of all
the pages are kept by one `models/lap_set.py` (`LapSet`). The four wheels
of a quantity are a `charts/wheel_grid.py` (`WheelGridChart`). The
corners of the track (`telemetry.corners`) are shaded on every graph of
a page, and the Summary page lists them in `widgets/corner_table.py`
(`CornerTable`, on `telemetry.corner_report`).

Dialogs: `widgets/capture_settings_dialog.py` (*Capture settings…*: the
options of the capture, kept in the settings as `CaptureSettings`),
`widgets/lfs_config_dialog.py` (*Configure LFS…*),
`widgets/help_dialog.py` (*Channel guide…*, written from the channel
registry), `widgets/manual_dialog.py` (*User manual…*, the Markdown files
of `lfs_telemetry/data/docs`) and `widgets/raf_import_dialog.py` (the
RAF import, on a worker thread behind a progress dialog).

`MainWindow.closeEvent` is the one place that shuts things down, in
order: ask about unsaved workbook changes, save the layout, stop a
running capture and the link to LFS, then `shutdown()` on the captures
dock, the lap loader, the two track docks, the live tab and the
dashboard, and close every overlay window. A widget that starts a timer
or a thread needs a `shutdown()` called from there: widgets inside the
window get no close event of their own.

## 3. How the pieces talk

The panels do not know each other. They share three objects, made by
`MainWindow` and handed to each widget:

- `signals.SignalBus`: the Qt signals everything goes through.
- `workspace_state.WorkspaceState` (defined in `lfs_telemetry.app.state`):
  the captures of the workspace folder and the laps loaded in memory, at
  most twelve.
- `models.lap_loader.LapLoader`: loads laps on worker threads.

| Signal of `SignalBus` | Sent by | Means |
| --- | --- | --- |
| `workspace_changed(Path)` | the window | another workspace folder was opened |
| `captures_refreshed()` | captures dock | the list was read again |
| `capture_lap_streamed()` | capture bar | a running capture wrote a lap file |
| `laps_selected(list)` | captures dock | the paths of the selected laps |
| `laps_compared(list)` | the bus itself, after every `laps_selected` and when the fixed reference changes | the laps to draw against each other: the selection with the reference lap first, selected or not |
| `reference_lap_changed(object)` | captures dock, through `SignalBus.set_reference_lap` | the lap the user fixed as reference for the car and track of the selection (`None`: none) |
| `channels_requested(list)` | workbook tab | show these channels in the channels dock (a card became active) |
| `channels_changed(list)` | channels dock | the user changed the channel selection |
| `available_columns_changed(list)` | workbook tab | the columns of the first loaded lap |
| `x_axis_changed(str)` | whoever calls `SignalBus.set_x_axis_kind` | the x-axis is now `"distance"` or `"time"` |
| `cursor_moved(float)`, `cursor_left()` | charts, track map replay | where the cursor is, in metres or seconds |
| `status_message(str, int)` | anyone | text for the status bar |

Two rules keep this sane:

- **The bus owns the x-axis kind.** A cursor value is metres of lap
  position or seconds since the start of the file depending on it. A
  widget asks `SignalBus.x_axis_kind()` when it needs it instead of
  keeping a copy.
- **Showing is not changing.** `channels_requested` makes the channels
  dock mirror a card and emit nothing; only a tick by the user comes
  back as `channels_changed`. Loading a lap never edits a card.

### From a click to a chart

```text
captures dock: selection settles (100 ms)
  └─ laps_selected(paths)
       ├─ the bus: laps_compared(the reference lap, then the selection)
       ├─ workbook tab, question pages, map (laps_compared);
       │  dampers, sectors, stint, elevation (laps_selected):
       │    LapLoader.request(path) for each lap they do not have
       └─ LapLoader, on a worker thread:
            WorkspaceState.load_lap → LapTelemetry.from_csv, the derived
            channels, the lap cache on disk
              └─ lap_loaded(path, lap) / lap_failed(path, message),
                 on the GUI thread, once per file; then batch_loaded
```

A lap that arrives is complete: nothing a slot reads from it (the
enriched table, `lap.axis`, `lap.facts`) computes on the GUI thread.
Every widget that waits for laps must also listen to `lap_failed`.

## 4. The Workbook tab

`workbooks.py` is the data model, with no Qt in it: a `Workbook` has
`Worksheet`s, a worksheet has `Component`s (type, title, channels,
options). It also holds the built-in templates
(`workbooks.builtin_template_names`) and the file format: one JSON file
per saved workbook in `user_dirs.workbooks_dir()`, validated on load
(`workbooks.WorkbookError` carries a message for the user).

`widgets/workbook_tab.py` draws a workbook: one page per worksheet, one
card per component. A card of type `graph` is a
`charts.MultiChannelChart`, `bar` a group of bars per channel and `xy` a
`charts.XYScatterPanel`. Types the model knows but nothing draws yet
(`histogram`, `gauge`, `trackmap`, `report`) show a placeholder and keep
their type when edited. The tab also owns the lap legend
(`charts.LapLegend`), the zoom link between the graphs of a page and the
PNG and CSV export of the active card.

`charts/multi_chart.py`:

- gives every trace the lap at full resolution and lets pyqtgraph thin
  what it paints (peak downsampling, clipped to the view), so zooming in
  always ends at the real samples;
- updates rows and traces in place; a channel toggle does not rebuild
  the other rows;
- leaves the x-range alone once the user zoomed, until
  `MultiChannelChart.reset_zoom`;
- draws the delta row with `LapComparison` and the theoretical-best line
  from the sector times.

`charts/lap_arrays.py` (`lap_x_array`, `lap_y_array`, `LapArrayCache`)
is the only place that turns a lap into arrays for drawing. The distance
axis is `lap.axis.position_m` and the time axis `lap.elapsed_s`; the
docks read a cursor value the same way through
`lfs_telemetry.telemetry.track_map.LapTrace`.

## 5. Capture and live data

Studio does not capture. `lfs_telemetry.app.capture_runner.CaptureRunner`
starts `lfs-telemetry capture` as a child process and follows it:

```text
capture bar ── CaptureRunner.start() ──► child process: lfs-telemetry capture
                                           --per-lap --include-out-lap
                                           --stop-file … --live-file … --status-events
   stdout: one JSON event per line ──► CaptureProgress (InSim state, armed,
                                       lap files written, errors)
   stderr: text for people         ──► the capture log panel
   live.json, ten times a second   ──► widgets/live_data_source.py
```

- The bar polls `CaptureRunner.status()` twice a second and shows what
  the events said; nothing is parsed out of the log text. The event
  names are `lfs_telemetry.capture.status.EVENTS`.
- `CaptureRunner.stop()` writes the stop file, and terminates the
  process if it has not ended after a grace period.
- Each lap file written emits `capture_lap_streamed`, which refreshes
  the captures dock.

The light of the bar also works with no capture running. `lfs_link.py`
(`LfsLink`) keeps an InSim connection of Studio's own open, apart from
the capture's (LFS accepts eight), and reports a `lfs_link.LinkState`:
LFS not running, InSim closed, connected (LFS version, track, car on
screen, inside or outside camera). It only reads: IS_ISI, one request
for the state and one for the players, and the answer to the keep-alive.
A refused connection is told apart by looking for the LFS window
(`lfs_link.lfs_window_present`, Windows only) and tried again every two
seconds. While a capture runs, its own InSim state decides the colour
and the link adds the text. The link follows the InSim host and port of
the capture settings.

`widgets.live_data_source.LiveDataSource` reads `live.json` and
broadcasts each snapshot. There is one per runner
(`widgets.live_data_source.shared_live_source`), shared by the overlay
modules and the race dashboard, and it only polls while a view is on
screen (`add_viewer` / `remove_viewer`). A file that stops changing for
a second and a half is dropped: the views get an empty snapshot.

The overlay modules are in `widgets/live_modules/`: `_base.py` (the
frameless, always-on-top, click-through-when-locked window every module
derives from, with the one card, type scale and "no data" state they
all share), `_layout.py` (where a module appears the first time it is
shown), `radar.py`, `diagnostics.py` (flags, pit limiter, G-meter),
`delta_bar.py`, `session.py`, `tyre_risk.py`, `gaps.py`, `inputs.py`
(gear, revs) and `simple.py` (speed, fuel). A module is written in two
halves: one turns the snapshot into the values it shows, the other
paints them, so what a module shows is tested as data. A module is
designed at its default size and painted at one scale, with the fonts
and helpers of the base window and the `OVERLAY_*` colours of
`theme.py`, each of which has one meaning in every module.
`widgets/live_tab.py` lists them (`_MODULES`), and keeps what is ticked
and every setting in the application settings under `overlay/…`.

The keys of the snapshot are a contract between the capture
(`lfs_telemetry.telemetry.live_publisher.build_snapshot`) and these
views; `tests/studio/test_live_snapshot_contract.py` fails when a view
reads a key the capture does not publish.

`vr/vr_mirror.py` (`VrMirror`) uploads the picture of each visible
module to SteamVR through `vr/openvr_overlay.py` (`OpenVROverlaySink`),
only when the picture changed. `openvr` is optional (the `vr` extra) and
imported lazily; without it, or without SteamVR, the mirror reports why
and Studio works as before.

The Set-up tab (`widgets/setup_page.py`) shares the `LapSet` of the question
pages. The driver gives it the set-up file of the laps (a dialog or a drop on
the page; remembered per car). It reads the selected laps with
`telemetry.setup_advice` (the fixed reference lap and, when there are flying
laps, the ones that are not, left out) and shows what they ask of the set-up
at the calibration its file has reached (`telemetry.setup_advice.calibrate`),
what unsettles the car most first; what belongs to a later calibration is listed
without a box to tick. The changes that are ticked are the set-up proposed,
saved as a new file with `telemetry.setup_file.write_setup` and named for the
calibration it came out of (`_RE1`, `_RE2`, `_RE3`). The page remembers the
set-ups it saved under the setting `setup/development`, by a digest of their
content: the calibration, when it was saved and the mean lap of the stint it
was read from. With that it knows which calibration a file given comes to,
tells laps recorded before the file was saved from the stint driven with it,
and compares the two stints. Under the entries, `widgets/braking_panel.py`
(`BrakingPanel`) draws how the car brakes on its tyres, from
`telemetry.braking`: the curve of the tyres of each axle with what the pedal at
its end asks of them, now and with the brakes sized. The page knows nothing of the folder of the
game: it reads the file it is given and offers to save in
`user_dirs.setups_dir()`. The sentences are in the module, one function per
kind of text; the rules and their thresholds are not.

### The observer page

The Observer tab serves the session as a web page to somebody who
watches. Three pieces, none of which knows Qt but the tab:

- `lfs_telemetry.telemetry.observer_feed` makes the picture from a snapshot
  (`observer_state`) and remembers what one snapshot cannot say: who has
  just gained or lost a place (`PlaceWatch`), and what the gap to the car
  in front of the observed one and to the car behind changed over its
  last lap (`GapWatch`, read each time it crosses the line);
- `lfs_telemetry.app.observer_server` (`ObserverServer`) is a
  standard-library HTTP server in a thread of its own. It gives out the page and three JSON
  documents it is handed (`set_state`, `set_track`, `set_strings`),
  answers `GET` and `HEAD` only, reads nothing of a request but its
  path and serves no file. It listens on 127.0.0.1, and on the local
  network only when asked to;
- `lfs_telemetry.app.observer_page` is the page, one HTML string with
  no outside resource. It asks for `state.json` four times a second and draws it; every
  name of a driver is escaped before it becomes HTML.

`widgets/observer_tab.py` owns the server: it starts and stops it as its
two boxes say, feeds it from the shared live reader (of which it is a
viewer while it serves, whatever tab is on screen) and shows the
address. The texts of the page are `tr()` texts of the tab
(`page_strings`), so the page speaks the language of the application. A
key the page reads from the snapshot has a line in `READERS` of the
contract test, under `observer`.

The sectors of each car's last lap are worked out where the laps are,
in the capture: `telemetry.live_publisher.SectorBook` reads every lap
once, keeps the best time of each sector for each car and marks the
sectors of the last lap in the standings (`sectors_ms`, `sector_marks`:
2 the best of the session, 1 the best of that car, 0 neither).

## 6. Threads

Everything that touches a widget runs on the GUI thread. The observer
page is served from a thread that never touches one: the tab hands it
finished JSON. Four things work elsewhere and deliver their result with
a queued signal:

- `LapLoader` (laps),
- the captures dock (reading old captures that have no `# meta` line),
- `widgets._background.BackgroundJobs` (track pictures, SMX meshes),
- `lfs_link.LfsLink` (the connection to LFS of the capture bar's light:
  one thread with an asyncio loop, for as long as the window is open).

Worker threads run Python, and Python's garbage collector starts in
whichever thread trips its threshold. A collection on a worker destroys
Qt objects there and can deadlock with the GUI thread. So
`app.GuiThreadCollector` switches the automatic collector off for the
life of the application and collects from a timer on the GUI thread, and
`worker_gc.GcPause` guards the two owners of worker threads when they
are used without the application object. A new owner of worker threads
must not allocate Qt objects on them.

## 7. Settings and files

- One settings object: `lfs_paths.settings()` (an INI file in the user
  data folder). Never construct a `QSettings`.
- Folders come from `lfs_telemetry.user_dirs`; the program's own data
  (track tables, pictures, the manual) from `lfs_telemetry.app_paths`.
- What is remembered: window geometry and dock layout
  (`main_window._LAYOUT_VERSION` invalidates an old layout), the last
  workspace, the selected laps, the workbook, worksheet, x-axis and zoom
  link of the Workbook tab, card heights, channel presets, the LFS
  folder, the language, the capture settings (`capture/…`), and the
  overlay modules with their place, size, opacity and settings.
- Saved workbooks are files; the track-picture calibration is
  `track_overlays.json` in the data folder.

## 8. Texts and languages

Every text the user sees goes through `i18n.tr`. The source text is
English and `i18n.py` holds the Spanish dictionary; a text without an
entry is shown in English. The language is read once at start-up
(`i18n.current_language`), so changing it takes effect at the next
start. Channel names, units and help texts are not in that dictionary:
they come from the channel registry
(`lfs_telemetry.telemetry.channels`), which has its own Spanish tables.

Numbers shown to the user are formatted by `widgets/_format.py` (lap
times, gaps, deltas, fuel, gear). Use it instead of formatting by hand,
so that a missing value looks the same everywhere.

Colours are constants of `theme.py` (`theme.trace_color` gives the
colour of a lap by its place in the selection).

## 9. Tests

Studio tests are in `tests/studio/` and run without a display
(`QT_QPA_PLATFORM=offscreen`), in the language of the system: compare a
text on screen with `i18n.tr(...)`, never with a literal.

- `tests/studio/_workbook_fixtures.py`, `_tab_fixtures.py`,
  `_dock_fixtures.py` and `_live_fixtures.py` build laps, loaders and
  snapshots without files. The first one also has a guard that makes an
  unanswered modal dialog fail the test instead of hanging it.
- Each test gets an empty user profile; a test that writes to the real
  one fails the run.
- `tests/test_docs.py` builds the main window and checks that every
  menu entry, shortcut and interface text the manuals name exists.

## 10. Adding things

- **A tab**: a `QWidget` that takes the loader and the bus, connects to
  `laps_selected` (or to `laps_compared` if it compares laps with the
  reference one), `lap_loaded` and `lap_failed`, and is added in
  `widgets/center_tabs.py`.
- **A question page**: a `PageSpec` in `widgets/question_pages.py`,
  added to `PAGES`; its figures are functions of `telemetry.lap_kpis`.
- **An overlay module**: a subclass of the base window in
  `widgets/live_modules/`, exported from its `__init__.py` and listed in
  `_MODULES` of `widgets/live_tab.py`; if it reads a new snapshot key,
  the capture has to publish it.
- **A workbook card type**: the type name is already in
  `workbooks.COMPONENT_TYPES`; draw it in `widgets/workbook_tab.py` and
  add it to the editor's list.
- **A channel**: register it in `lfs_telemetry.telemetry.channels` with
  its English and Spanish texts. The channels dock, the help and the
  charts pick it up from there.
