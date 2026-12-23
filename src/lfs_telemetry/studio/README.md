# `lfs_telemetry.studio`: the desktop application

Studio is the PySide6 and pyqtgraph window of LFS Race Engineer. This
page is for someone about to change it: what the pieces are, how data
moves between them, and the rules the code follows. What the user sees
is described in the [English](../data/docs/MANUAL.en.md) and
[Spanish](../data/docs/MANUAL.es.md) user manuals.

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
the capture bar under it, a status bar, five dock widgets and a central
tab widget.

The capture bar is `widgets/capture_bar.py` (`CaptureBar`) inside a
`QToolBar` that cannot be moved, floated or hidden: the button that
starts and stops a capture, the light of the link to LFS and the button
of the capture settings, on show whatever tab is open (see
[Capture and live data](#5-capture-and-live-data)).

| Dock (object name) | Widget | Side |
| --- | --- | --- |
| `CapturesDock` | `widgets/captures_dock.py`, `widgets/lap_drawer.py` | left flyout or pinned dock, one shared selector and indexer |
| `TrackMapDock` | `widgets/track_map_dock.py` | right |
| `TrackElevationDock` | `widgets/track_elevation_dock.py` | right, tabbed with the map |
| `ChannelsDock` | `widgets/channels_dock.py` | left, on screen only while the Telemetry channels tab is (`MainWindow._sync_channels_dock`) |
| `CaptureLogDock` | `widgets/capture_bar.py` (`CaptureLogPanel`) | bottom, hidden until asked for in the View menu |

`widgets/race_dashboard_dock.py` (`RaceDashboardDock`) groups live
overlay data in one panel. It is tested separately and is not part
of the main window.

The centre is `widgets.center_tabs.CenterTabs`. A single `QTabWidget`
keeps all pages alive in the order below. Only its first nine tabs appear
under Analysis. The capture bar shows Analysis, Overlay, Observer and
Telemetry channels in that order. The internal indices stay unchanged.
Returning to Analysis restores the last topic. Captures and File share a
single folder chooser and Ctrl+O action.

The lap list opens on click or Ctrl+L. A hover never opens it. The
current layout stores its dock positions on close. When upgrading from
layout 6, Studio restores window geometry and reads the capture log
visibility on a separate, hidden window. Applying the old vertical split
and re-tabbing its map on the live window can crash Qt.

Analysis graphs use `widgets/_chart_export.py` and the chart export
helpers in `export.py`. Images and tables use the displayed selection
when the button is pressed. The display face in `widgets/_type.py`
is shared by the headline figures and the overlay.

| Tab | Widget |
| --- | --- |
| Summary, Brakes, Engine, Handling balance, Tyres, Suspension | `widgets/question_page.py` (`QuestionPage`), one per `PageSpec` of `widgets/question_pages.py` |
| Dampers | `widgets/dampers_tab.py` (`DampersTab`) |
| Sectors | `widgets/sectors_tab.py` (`SectorsTab`) |
| Stint | `widgets/stint_tab.py` (`StintTab`) |
| Telemetry channels | `widgets/workbook_tab.py` (`WorkbookTab`) |
| Overlay | `widgets/live_tab.py` (`LiveTab`) |
| Observer | `widgets/observer_tab.py` (`ObserverTab`) |

The analysis bar groups timing, driving and chassis topics. `CenterTabs`
synchronizes lap and corner choices across the six `QuestionPage` instances.
The five detail pages use `widgets/_corner_metrics.py` for the selected
corner, sharing geometry and braking windows with `telemetry.corner_report`.
Each chart group indexes the page's existing sections. Filtering keeps
the plot objects, zoom and export handlers alive.

Each of these pages starts with the reference lap and the lap, axis
and zoom controls. Below them are a row of figures (`widgets/_tiles.py`,
computed by `telemetry.lap_kpis`), the delta to the reference lap and
graphs with a line on how to read each. A `PageSpec` defines the tab
title, tiles and sections. The pages share a single `LapSet`
(`models/lap_set.py`). The four wheels
of a quantity are a `charts/wheel_grid.py` (`WheelGridChart`). The
corners of the track (`telemetry.corners`) are shaded on every graph of
a page, and the Summary page lists them in `widgets/corner_table.py`
(`CornerTable`, on `telemetry.corner_report`).

*Tools → Configure LFS…* opens `widgets/lfs_config_dialog.py`.
`LfsConfigDialog` uses the ports in `CaptureSettings` and the defaults
in `lfs_config.REQUIRED_SETTINGS` to show the OutSim and OutGauge lines
for `cfg.txt` and the `/insim` command. Both copy actions write only to
the clipboard. The user edits the file with LFS closed.

Other dialogs include `widgets/capture_settings_dialog.py` (*Capture
settings…*), `widgets/help_dialog.py` (*Channel guide…*, built from
the channel registry), `widgets/manual_dialog.py` (*User manual…*, the
Markdown files in `lfs_telemetry/data/docs`) and
`widgets/raf_import_dialog.py` (importing a copy of a replay lap on a
worker thread behind a progress dialog).

`MainWindow.closeEvent` is the one place that shuts things down, in
order: ask about unsaved view changes, save the layout, stop a
running capture and the link to LFS, then `shutdown()` on the captures
dock, the lap loader, the two track docks, the Overlay tab and the
observer, and close every overlay window. A widget that starts a timer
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
| `channels_requested(list)` | Telemetry channels | show these channels in the channels dock (a chart became active) |
| `channels_changed(list)` | channels dock | the user changed the channel selection |
| `available_columns_changed(list)` | Telemetry channels | the numeric columns of the first loaded lap |
| `x_axis_changed(str)` | whoever calls `SignalBus.set_x_axis_kind` | the x-axis is now `"distance"` or `"time"` |
| `cursor_moved(float)`, `cursor_left()` | charts, track map replay | where the cursor is, in metres or seconds |
| `status_message(str, int)` | anyone | text for the status bar |

Two rules keep this sane:

- **The bus owns the x-axis kind.** A cursor value is metres of lap
  position or seconds since the start of the file depending on it. A
  widget asks `SignalBus.x_axis_kind()` when it needs it instead of
  keeping a copy.
- **Showing is not changing.** On `channels_requested`, the channels
  dock mirrors the active chart without emitting a signal. A user edit
  emits `channels_changed`. Loading a lap never edits a chart.

### From a click to a chart

```text
captures dock: selection settles (100 ms)
  └─ laps_selected(paths)
       ├─ the bus: laps_compared(the reference lap, then the selection)
       ├─ LapSet for Telemetry channels and analysis pages (laps_compared)
       ├─ LapSet for Sectors and Stint (laps_selected)
       ├─ Dampers requests A and B. The map and elevation follow arrivals.
       └─ LapLoader, on a worker thread:
            WorkspaceState.load_lap → LapTelemetry.from_csv, the derived
            channels, the lap cache on disk
              └─ lap_loaded(path, lap) / lap_failed(path, message),
                 on the GUI thread, once per file; then batch_loaded
```

A lap that arrives is complete: nothing a slot reads from it (the
enriched table, `lap.axis`, `lap.facts`) computes on the GUI thread.
Every widget that waits for laps must also listen to `lap_failed`.

The two sets request missing files from the same loader. The reference
belongs to comparisons and stays out of stint totals unless checked.
Selections of up to three files can preview each arrival (A, B and a
reference). For longer selections, `LapSet` reports progress per file and
publishes one ordered result when all selected paths have succeeded or
failed. This can happen before the global `batch_loaded` signal if an
earlier selection is still loading. Changing the selection clears stale
exports immediately and reuses matching results received so far.

The crosshair and map markers share the view transform with the data.
`charts/_cursor.py` caches the plot behind a moving marker only while
visible and within its pixel budget. At high zoom it uses direct painting.
Inactive analysis pages release obsolete data when laps leave the selection.

## 4. The Telemetry channels tab

`workbooks.py` keeps the existing JSON format and class names. A view
maps to a `Workbook`, a tab to a `Worksheet` and a chart to a `Component`
with a type, title, channels and options. Each saved view has one JSON
file in `user_dirs.workbooks_dir()`. The loader validates it and reports
problems through `workbooks.WorkbookError`. Laps are stored separately.

The selector in `widgets/workbook_tab.py` offers Standard view (Pedals,
Contact, Loads, Steering, Forces and Drivetrain), Blank view (one empty
graph), then saved views. The built-in keys `Default` and `Blank` stay
independent of the translated labels. Save writes every tab and chart.
Channel presets in the dock store a selection for a single chart.

A `graph` uses `charts.MultiChannelChart`, a `bar` groups bars by channel
and `xy` uses `charts.XYScatterPanel`. Types with no renderer yet
(`histogram`, `gauge`, `trackmap`, `report`) keep their type when edited
and display a placeholder. `WorkbookTab` also owns the lap legend
(`charts.LapLegend`), linked zoom, and PNG and CSV export.

`widgets/channels_dock.py` filters the picker without rebuilding the
selection. The `attach_channels` method binds it to the active chart
and adds `widgets/_channel_readout.py` to the dock. The readout uses
the same nearest-sample lookup and display units as Analysis. Selecting
a comparison column never changes the reference or loaded laps. Solo
mode is temporary. Exporting the whole tab restores the other charts
for rendering and keeps the same chart instances.

Chart tables use display units and rounded readings through
`export.shown_table`. The original recording remains the source for
full-precision telemetry and for loading a lap into another workspace.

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
modules and the Observer tab. It polls while there is a registered
viewer (`add_viewer` / `remove_viewer`). A file that stops changing for
a second and a half is dropped: the views get an empty snapshot.

The overlay modules are in `widgets/live_modules/`: `_base.py` (the
frameless, always-on-top, click-through-when-locked window every module
derives from, with the one card, type scale and "no data" state they
all share), `_layout.py` (where a module appears the first time it is
shown), `radar.py`, `track_traffic.py`, `track_map.py`,
`diagnostics.py` (flags, pit limiter, G-meter),
`delta_bar.py`, `session.py`, `tyre_risk.py`, `gaps.py`, `inputs.py`
(gear, revs) and `simple.py` (speed, fuel). A module is written in two
halves: one turns the snapshot into the values it shows, the other
paints them, so what a module shows is tested as data. A module is
designed at its default size and painted at one scale, with the fonts
and helpers of the base window and the `OVERLAY_*` colours of
`theme.py`, each of which has one meaning in every module.
`widgets/live_tab.py` lists them (`_MODULES`), and keeps what is ticked
and every setting in the application settings under `overlay/…`.
The layer picker separates visibility from selection. Selecting a name
renders an isolated frame from `widgets/live_modules/_example.py` with the same
painters as the desktop. `widgets/_overlay_preview.py` displays the result
and the grip or map legend. The example never joins the shared reader or the VR
mirror. For flags and the pit limiter, a floating example can also be
dragged and resized. It copies its geometry to the hidden live window
before the alert appears. This placement mode is never restored on
startup. Only the visibility checkbox enables a live layer. The pit limiter
and flags share one subscription while either layer is enabled. The pit
window appears when InSim places the observed car in the pit lane. The
limiter switch controls the lamps independently. The flags window shows
only active flags and disappears when both clear. Lost or stale data
hide both windows on the desktop and in the VR mirror.

Track traffic uses `standings[].node` and world coordinates to estimate
distances along the bundled track path. A lagging car or one outside
the path has a null node. Older snapshots omit the field. Missing
reference data produces an unavailable or partial data message.
The highlighted driver row stays in the centre. Up to three cars ahead
and three behind appear in order of distance, with the nearest cars
next to the driver's row. Lap count and race position never determine
the row order. Cars in the pit lane are excluded. When the observed
driver enters the pit lane the list gives way to a pit message.

Track map is an optional Race layer, off by default. It requires a
known circuit outline and car positions from InSim. The overlay skips
cars with a null node except for pit lane cars with a valid heading.
Arrows follow each car's heading. A square indicates missing heading data.
Both maps use `telemetry.map_markers.map_arrow` to select a colour from
`telemetry.map_markers.MAP_ARROW_HEX`. The overlay converts these values
to `QColor` in `theme.py` and the Observer embeds them in the page.
The palette follows the screenshot in the LFS interface manual and
is independent of the player's in-game preferences. The observed car
stays green. All cars share one marker size. For other cars in races,
full-lap differences take priority over human and AI colours. A **P**
marks pit lane traffic. The standard position, size and background
opacity controls apply. On first activation the map tries the opposite
side if a restored layer occupies its default slot. Existing positions
and sizes are preserved.

The keys of the snapshot are a contract between the capture
(`lfs_telemetry.telemetry.live_publisher.build_snapshot`) and these
views; `tests/studio/test_live_snapshot_contract.py` fails when a view
reads a key the capture does not publish.

`vr/vr_mirror.py` (`VrMirror`) uploads the picture of each visible
module to SteamVR through `vr/openvr_overlay.py` (`OpenVROverlaySink`),
only when the picture changed. `openvr` is optional (the `vr` extra) and
imported lazily; without it, or without SteamVR, the mirror reports why
and Studio works as before.

### The Observer page

The Observer tab connects three components that run without Qt.

- `lfs_telemetry.telemetry.observer_feed` builds `observer_state` from the
  snapshot, recent changes of position (`PlaceWatch`) and race gap
  trends (`GapWatch`). The page receives this reduced state as JSON.
- `lfs_telemetry.app.observer_server` (`ObserverServer`) is a
  standard-library HTTP server in a thread of its own. It serves the page,
  the bundled Oxanium font and three JSON documents (`set_state`,
  `set_track`, `set_strings`). It accepts only `GET` and `HEAD` on fixed
  paths. The default binding is 127.0.0.1. LAN access requires opting in.
- `lfs_telemetry.app.observer_page` is a self-contained HTML page. It
  requests `strings.json` on startup, `track.json` on a track change
  and `state.json` four times a second. It escapes driver names before
  displaying them in HTML.

`widgets/observer_tab.py` owns the server and subscribes to the shared
live reader while serving, even when another tab is open. It supplies
translated labels through `page_strings`. The tab distinguishes page
availability from fresh timing data. Its tiles compare the last lap
with the driver's best and that time with the fastest lap. A stale
reader preserves the last picture but clears gap trends, speed delta
and the finish fuel estimate.

The browser draws car positions even without a circuit outline. With
an outline it extends the bounds to include pit lane coordinates.
Pit badges stay upright as the arrows turn. Both maps leave position
numbers in the standings. The dedicated Flags layer and the Observer
header, standings and driver panel handle flag alerts.

The observed driver's panel shows gear, speed and the speed difference
from the best lap at the same point. Four sections use the fields described
in the [live snapshot reference](../telemetry/README.md#live-snapshot-fields).

- **Performance** shows lap times and sector differences in seconds,
  calculated as observed time minus reference. Race comparisons use
  the adjacent positions independently and require the same completed
  lap. Practice and qualifying use the driver's previous best.
  Qualifying also uses P1's best lap, or P2's when the driver leads.
- **Tyres** joins live temperatures and last-lap data by wheel corner.
  Missing counts display as dashes. Zero means no detected events.
- **Rivals** compares gaps at consecutive crossings against the same
  cars in the race standings. A negative change means the gap narrowed.
  A pit visit or invalid interval breaks the affected comparison.
  In timed sessions **Best laps** compares personal bests instead.
- **Strategy** converts `fuel_margin_laps` to a percentage of the tank
  using `fuel_burn_pct_per_lap`. A finish estimate requires live data
  and a driver on track, still racing on the lead lap of a fixed-lap race.

Each snapshot field consumed by `observer_state` or the two watches
belongs in the contract test's `READERS` table under `observer`.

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
  workspace, the selected laps, the active view and tab, the x-axis,
  linked zoom, chart heights, channel presets, the language,
  the capture settings (`capture/…`), and the overlay modules with their
  place, size, opacity and settings.
- Optional map layers come from copies in the profile returned by
  `user_dirs.data_dir()`. Put `<TRACK>.pth` and terrain meshes in `smx`.
  The map draws selected recordings and an optional geometric estimate
  from `widgets/racing_line_loader.py`. This path ignores
  stored driving lines and uses only the road geometry in the track table.
  The colour legend sits outside the view box. Studio never searches
  the game installation for files.
- The data folder holds saved views in `workbooks` and track-picture
  calibration in `track_overlays.json`.

## 8. Texts and languages

The F1 channel guide combines the bilingual introduction in
`widgets/help_dialog.py` with the channel registry. Shift+F1 opens
the bundled Markdown manual. Qt does not create heading targets while
reading Markdown, so `widgets/manual_dialog.py` attaches the anchors
used by the contents and cross-references. Keep the two manuals in sync
and run `python -m pytest tests/test_docs.py tests/studio/test_help_menu.py`
after editing their headings.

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

- **A tab** is a `QWidget` in `widgets/center_tabs.py`. Use the shared
  `models.lap_set.LapSet.changed` signal for ordered selections.
  Listen to the loader directly if the tab needs individual file results.
- **An analysis page** uses a `PageSpec` in `widgets/question_pages.py`.
  Add it to `PAGES` and use functions from `telemetry.lap_kpis` for its figures.
- **An overlay module**: a subclass of the base window in
  `widgets/live_modules/`, exported from its `__init__.py` and listed in
  `_MODULES` of `widgets/live_tab.py`; if it reads a new snapshot key,
  the capture has to publish it.
- **A chart type in Telemetry channels** needs an entry in
  `workbooks.COMPONENT_TYPES`, a renderer in `widgets/workbook_tab.py`
  and a choice in the editor.
- **A channel**: register it in `lfs_telemetry.telemetry.channels` with
  its English and Spanish texts. The channels dock, the help and the
  charts pick it up from there.
