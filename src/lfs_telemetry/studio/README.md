# `lfs_telemetry.studio`: the desktop application

Studio is the PySide6 and pyqtgraph window of LFS Race Engineer. This
page is for someone about to change it: what the pieces are, how data
moves between them, and the rules the code follows. What the user sees
is described in the [English](../data/docs/MANUAL.en.md),
[Spanish](../data/docs/MANUAL.es.md), [French](../data/docs/MANUAL.fr.md),
[German](../data/docs/MANUAL.de.md), [Italian](../data/docs/MANUAL.it.md),
[Portuguese](../data/docs/MANUAL.pt.md), [Russian](../data/docs/MANUAL.ru.md),
[Simplified Chinese](../data/docs/MANUAL.zh.md) and
[Turkish](../data/docs/MANUAL.tr.md) user manuals.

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
   `--mcp` is how the user's assistant starts the program: without a
   window, to read from it (see [The user's assistant](#the-users-assistant)).
2. `logging_setup.configure_logging`: a rotating log file in the user
   data folder, which also gets the errors nobody catches.
3. `user_dirs.migrate_legacy_files` and
   `lfs_paths.migrate_legacy_settings`: move what versions up to 0.5
   kept in the registry and in other folders.
4. `__main__.resolve_workspace`: the folder to open (the argument, the
   one just chosen in the installer, the last one used, or the default
   captures folder) and, when the argument was a file, the capture to
   select.
5. `app.create_app` configures the `QApplication`, the initial Qt palette
   and pyqtgraph defaults, the translator (`i18n.install_translator`) and
   the `app.GuiThreadCollector` (see [Threads](#6-threads)). Calling it
   again returns the same application and keeps the selected appearance.
   With an application to show it, `error_report.ErrorReporter` tells the
   user of those errors: from whatever thread they come, each one once and
   in one dialog at a time.
6. `main_window.MainWindow(workspace)`, shown; then
   `MainWindow.start_lfs_link` (only here does the window start looking
   for LFS: one built by a test or by `--self-test` opens no connection)
   and `MainWindow.open_capture` if a file was given.
7. `startup_sound.play`: a short sound, on Windows only and unless
   **Personalization → Startup sound** is off.

## 2. The main window

`main_window.MainWindow` is an ordinary `QMainWindow` with a menu bar,
the capture bar under it, a status bar, five dock widgets and a central
tab widget.

Studio loads the saved appearance with `theme.install_studio_skin`.
The **Personalization** menu in `widgets/personalization.py` lets the user
choose any of the thirteen designs in `skins.py` and independently switch
between light and dark modes. `theme.set_skin` updates the running window.
Open Observer pages follow the selected skin and mode automatically.
The custom menu bar image is also the image of the header of the Observer
page. Maps, video and the in-game overlay keep their original appearance.

`widgets/_type.py` registers the typefaces of `data/fonts` once, when
`app.create_app` prepares the application. Oxanium serves most skins.
`tools/race_fonts.py` draws the other two, which imitate the letters and the
stopwatch LFS shows on track. The overlay always uses them, whatever the
skin, and so does the LFS skin. Characters they lack fall back to Segoe UI.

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
Telemetry channels in that order. Crew Chief joins them after Observer
while captures are shared with it. The internal indices stay unchanged.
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
| Summary | `QuestionPage` |
| Sectors | `widgets/sectors_tab.py` (`SectorsTab`) |
| Stint | `widgets/stint_tab.py` (`StintTab`) |
| Tyres, Brakes, Engine, Suspension | `QuestionPage` |
| Dampers | `widgets/dampers_tab.py` (`DampersTab`) |
| Handling balance | `QuestionPage` |
| Telemetry channels | `widgets/workbook_tab.py` (`WorkbookTab`) |
| Overlay | `widgets/live_tab.py` (`LiveTab`) |
| Observer | `widgets/observer_tab.py` (`ObserverTab`) |
| Crew Chief | `widgets/crew_chief_tab.py` (`CrewChiefTab`) |

The analysis bar groups timing, tyres and controls, then chassis and
balance. Each `PageSpec` in `widgets/question_pages.py` creates one
`QuestionPage` from `widgets/question_page.py`. `CenterTabs` synchronizes
lap and corner choices across these six pages.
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

*Configure LFS…* on the menu bar opens `widgets/lfs_config_dialog.py`.
`LfsConfigDialog` shows InSim status and a copyable `/insim` command.
Saving *Capture settings…* updates the displayed ports. In *Driver /
Engineer*, the OutSim and OutGauge lines come from
`lfs_config.REQUIRED_SETTINGS` and the selected UDP ports.

On the game PC under Windows, *Automatic* opens
`widgets/_automatic_setup.py`. With LFS closed, choosing the folder
containing `LFS.exe` or clicking *Refresh* requests a review of `cfg.txt`.
`app.telemetry_config` applies only confirmed telemetry changes and
checks the reviewed file again before writing. Undo has its own confirmation.
The local profile holds only the affected settings for one undo per
installation in `telemetry-*.json`. A successful match lets the user
start the game with the configured InSim port and optional display mode.
With the same UDP ports Studio can reuse the verified path on request
without reading the file again. Capture and sharing remain separate.

*Manual* works on two computers as well. On a single computer the user
can check copied lines on request without storing clipboard text. The separate
[spectator launcher](#the-observer-page) can temporarily change the
pedal and chase mirror display settings and recover pending changes.

Other dialogs include `widgets/capture_settings_dialog.py` (*Capture
settings…*), `widgets/help_dialog.py` (*Channel guide…*, built from
the channel registry), `widgets/manual_dialog.py` (*User manual…*, the
Markdown files in `lfs_telemetry/data/docs`),
`widgets/raf_import_dialog.py` (importing a copy of a replay lap on a
worker thread behind a progress dialog) and
`widgets/lap_folders_dialog.py` (*Lap folders…*: the folders of the
workspace, moving laps between them, and `TidyDialog`, which shows where
the captures of earlier versions would go before they do). Where a lap
belongs is decided in `lfs_telemetry.telemetry.lap_folders`. After moving
files `widgets.captures_dock.CapturesDock.relocate` keeps the selection and
the fixed references on the same laps, and the index of the catalog follows
them.

With the *Crew Chief* box of *Capture settings…* ticked, each capture
started from the bar runs `app.crew_chief` in a helper process. It uses the
copy chosen in that dialog or finds the installation through the registry,
leaves an open Crew Chief alone and otherwise starts it with `-game LFS`.
The capture log says how it went. Crew Chief is not shipped with Studio:
the dialog opens the address its own updater downloads the installer from.
The copy of OutSim goes to `127.0.0.2:30000`: Crew Chief listens on every
address of that port and the capture on `127.0.0.1` alone, and Windows lets
both have it. With LFS on another PC the capture needs every address, so it
moves to a free port.

The Crew Chief tab shows the settings of the profile Crew Chief opens with.
`app.crew_chief_profile` reads and writes them, and its `OPTIONS` are the
only ones Studio may change. Crew Chief can write its profile while it is
open, so saving runs in the helper process: it asks an open Crew Chief to
close, changes the lines that differ, reads the result back before replacing
the file and opens Crew Chief again. A Crew Chief that starts in mid-race
loses count of the laps, so the tab says so above the button while a capture
runs. The file as it was goes to `crew-chief` in the data folder, five copies
per profile. Starting Crew Chief also adds LFS to its
`limit_available_games`, which leaves LFS out in a new installation. Volume,
voices and buttons are in another file and stay in the window of Crew Chief.

`MainWindow.closeEvent` is the one place that shuts things down, in
order: ask about unsaved view changes, save the layout, stop a
running capture and the link to LFS, then `shutdown()` on the captures
dock, the lap loader, the two track docks and the Overlay, Observer and
Crew Chief tabs, and close every overlay window. A widget that starts a timer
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

On `captures_refreshed`, the selection survives a rescan of the same
folder. Compare each selected CSV's file size and modification time to
the loaded version. A changed file triggers a fresh request, including
for the map, elevation and dampers. Failed loads clear the old data.
Restoring a session waits for older files without a metadata header to
finish indexing. A user selection takes precedence over pending restores.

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
                                           --per-lap --no-aggregate --lap-folders
                                           --include-out-lap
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
- The stop file and `live.json` are in a temporary folder of the runner.
  The workspace holds laps and nothing else.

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
shown), `radar.py`, `track_traffic.py`, `race_circle.py` (every car round
the lap, on the glass of the radar), `track_map.py`,
`theoretical_line.py`, `diagnostics.py` (flags, pit limiter, G-meter),
`deltas.py` (time and speed against the best lap, as lamps and with a
needle), `pace.py`, `grip_trend.py` (the grip of the tyres lap after lap,
in the format of the pace), `session.py`, `tyre_risk.py`, `gaps.py`, `inputs.py`
(gear, shift lights), `dials.py` (rev counter, speedometer), `controls.py`
(pedals and steering wheel) and `simple.py`
(speed, fuel, with the signs of `_symbols.py`). The outlines of the signs,
the arrow of a car, the tyres, the pedals and the wheel are SVG paths in
`lfs_telemetry.signs`, which has no Qt because the Observer page draws them
too. The steps of the lamps, the measures of the dials and the default
scales are there as well. Every pilot lamp, and the
beat of those that flash, is in `_lamp.py`. The round instrument that the
radar, the theoretical line and the G-meter share is in `_round.py`, and the
magnifier that zooms a layer in `_zoom.py`. A module is written in two
halves: one turns the snapshot into the values it shows, the other
paints them, so what a module shows is tested as data. A module is
designed at its default size and painted at one scale, with the fonts
and helpers of the base window and the `OVERLAY_*` colours of
`theme.py`, each of which has one meaning in every module.

What moves on the overlay follows the refreshes of the screen, not the
snapshots. `widgets/_beat.py` has that rhythm, and `set_mover` of
`LiveDataSource` calls a layer for each picture while something in it moves. `_glide.py` takes a needle, a dot or a lamp from one reading to the
next. `_pose.py` carries a car on from its last known place, at its speed and
in its turn. For the observed car that place comes a hundred times a second
from `telemetry.car_now`, and for the others from the snapshot. With so many
pictures, what stays the same is kept: the still parts of a dial as images
until the window changes size or look, and the texts and lamps as the small
pictures of `_stamp.py`.

`widgets/live_tab.py` lists them (`_MODULES`), and keeps what is ticked
and every setting in the application settings under `overlay/…`.
The layer picker separates visibility from selection. Selecting a name
renders an isolated frame from `widgets/live_modules/_example.py` with the same
painters as the desktop. `widgets/_overlay_preview.py` displays the result
and the grip or map legend. The example never joins the shared reader or the VR
mirror. Only the visibility checkbox enables a live layer. Every ticked
window stays on screen and can be placed before a capture starts. The two
lamps of the flags window light up during blue and yellow flags and go out
when the data go stale.

On track with the limiter off the pit limiter shows
only `PIT LIMITER OFF` and the configured pit speed limit. When InSim
places the observed car in the pit lane or OutGauge confirms its
limiter is on, the panel adds the car's speed and the difference
from the limit, and warns of excess speed. Its orange lamp is lit while
the limiter is on and flashes until the car is down to the limit.
On signal loss the panel dims like the other layers on the desktop
and in the VR mirror.

Track traffic uses `standings[].node` and world coordinates to estimate
distances along the bundled track path. `telemetry.track_traffic` chooses the
cars for this layer and for **Driver** in Observer. A lagging car or one outside
the path has a null node. Older snapshots omit the field. Missing
reference data produces an unavailable or partial data message.
The driver's arrow stays in the centre of a strip of road, which is not to
scale. Up to three cars ahead
and three behind appear in order of distance, one per row, with the nearest
cars next to the driver. Lap count and race position never determine
the row order. Cars in the pit lane are excluded. When the observed
driver enters the pit lane the list gives way to a pit message.

Track map is an optional Race layer, off by default. It requires a
known circuit outline and car positions from InSim. Its background
stays plain regardless of the aerial picture settings. The overlay skips
cars with a null node except for pit lane cars with a valid heading.
Arrows follow each car's heading. A square indicates missing heading data.
Every map uses `telemetry.map_markers.map_arrow` for the podium of a race
and, on the overlay and in **Race engineer**, for relative colours. The overlay converts `telemetry.map_markers.MAP_ARROW_HEX`
values to `QColor` in `theme.py` and Observer embeds them in the page.
The palette is independent of the player's in-game preferences. A card
never colours the observed car. Both Observer
modes give other drivers on cards priority over their usual colours.
A is electric blue, B fuchsia, C cyan and D lilac. Clearing a card
restores the current colour.
The overlay ignores card assignments. For unassigned cars in races,
**Race engineer** and the overlay give full-lap differences priority
over relative position. AI drivers use the same colours as everyone else.
In a race, every map uses gold for P1, silver for P2 and bronze for P3,
except on the observed car, which stays green. **Spectator** paints the rest
white. In practice and qualifying it ranks the top three among drivers with
a timed lap.
The white halo from a click is independent of these colours.
All arrows share one size and omit numbers. Any other instrument with cars
on it draws the same arrow, `signs.CAR_ARROW`, in the colour that
`telemetry.map_markers.map_roles` gives the car. A **P**
marks pit lane traffic. The standard position, size and background
opacity controls apply. On first activation the map tries the opposite
side if a restored layer occupies its default slot. Existing positions
and sizes are preserved.

Analysis, Observer and the overlay draw unlabelled timing lines across
the road. A white arrow beside the white finish line points in the
direction of travel. All splits are light grey. Both live maps require standard timing and
valid nodes compatible with the bundled geometry, even when Observer
follows a car. They never infer splits from sector counts or lap distance.
The live snapshot carries `split_nodes` in checkpoint order. Both views
resolve them against the full table's `pth_node` column and span the
local left and right boundaries. The Observer receives the reference
points and normals in `session["split_lines"]`, so a timing change on
the same layout needs no new track request. Lap CSVs are unchanged.

On open layouts the optional `finish_index` in the outline locates the
finish within the path or is null when no finish is defined. Analysis can
also draw default checkpoints from the racing table manifest when recorded
splits are unavailable. These marks have no effect on timing calculations.

The keys of the snapshot are a contract between the capture
(`lfs_telemetry.telemetry.live_publisher.build_snapshot`) and these
views; `tests/studio/test_live_snapshot_contract.py` fails when a view
reads a key the capture does not publish.

`vr/vr_mirror.py` (`VrMirror`) uploads the picture of each visible
module to SteamVR through `vr/openvr_overlay.py` (`OpenVROverlaySink`),
only when the picture changes. The optional `openvr` package (the `vr`
extra) is imported lazily. Placement editing works offline.

`widgets/vr_placement.py` edits a direction, radial distance and width
per layer. `vr/placement.py` stores these values separately from desktop
geometry and restores the original Cartesian pose on reset. Pose changes
apply on the next visible tick even for a static image. The default origin
is SteamVR's seated space. Manual anchoring samples the headset once in
standing space and keeps the translation and yaw until the mirror shuts
down. Never read a fresh head pose each frame or save a room transform
across sessions. LFS camera coordinates are independent of this origin.

### Director panel

**Overlay → Director** opens `widgets/camera_panel.py`, an
interactive desktop window. It works with the browser server off and
stays clickable when driving layers are locked. `widgets/observer_tab.py`
shares one direct `SpectatorFeed` with the public timing page. An active
InSim capture prevents that direct connection.

The panel supports local spectators and multiplayer replays opened in
LFS. InSim supplies replay status and car positions even during a pause.
A rewind invalidates timing references and selections. Studio requests
the current roster again and rebuilds timing from there. No replay file
access is needed. Only the local panel can request missing skins after
confirmation at a paused replay position. The client requests both
`TINY_SST` and `TINY_RIP` before returning to the entry screen
(`ReqI=3`) and again before loading the same MPR at the original
position with `RIPOPT_SKINS` (`ReqI=4`). Each step needs matching
`IS_STA` and `IS_RIP` replies in either order. The entry screen in
LFS 0.8D reports replay error 4. A simple seek in a running replay
can succeed without downloading skins. LFS can acknowledge a request
even when skins are unavailable.

`camera_director.py` validates the current token, visible drivers and
active alert IDs before requesting a cut. The feed checks the local
InSim connection, spectator status, current roster and target before
sending `IS_SCC`. A track change clears stale spectator permissions
and triggers a fresh roster request. Free view disables control.
**Watch** targets the chasing car during a battle. The panel lists all
active alerts in driver position order. The camera ranks sustained
battles internally by smoothed gap and trend between splits,
independently of the short list for broadcast alerts. Practice and
qualifying use cumulative splits from completed personal best laps,
with the provisional pole lap as an additional qualifying reference.

The floating desktop panel, Studio's inline **Director** selector
and the optional browser controls share the same director. The floating
panel starts in **TV** by default. Opening Observer or granting a
remote guest control leaves the current shot unchanged.
Studio respects changes between **TV**, **Cockpit**, **Chase** and
**Aerial**. **Driver ahead** and **Driver behind** use the nearest
available standings position in that direction, preserving the view.
Ambiguous positions disable the corresponding action. **On camera**
tracks the confirmed car. The panel reports pending manual changes
and missing confirmations.

**Auto** starts once when the floating panel opens or Studio
starts sharing spectator video. Timing alone never enables it. The
director keeps the chosen view and adapts shot length to the action.
It favours starts, finishes, groups of battling cars and drivers
closing a gap. It can stay with a driver briefly after a pass.
In practice it follows drivers on course for a personal best. In
qualifying it favours potential pole laps, especially in the final
sector. Strong impacts take priority. Light contacts require manual
selection. In quiet periods the director may rotate among drivers on
track. Pausing, a manual selection, an unexpected camera change in LFS
or lost confirmation cancels automatic switching.

The rules are in `camera_auto.py` (`ShotPlanner`: which car, for how
long and why) and `camera_director.py` applies them, with the view of
each turn of a battle. Besides the four views of LFS the director has
four of its own, which hold the free view of the game with one camera
packet for every report of the car:
`lfs_telemetry/telemetry/protocol/follow_shot.py` places the eye of
**Front**, **Side** and **Low** in the frame of the car, and
`lfs_telemetry/telemetry/protocol/track_shot.py` places the cameras of
**Trackside** beside the road of the circuit and turns each one towards
the car.

With capture stopped and the page running in **Spectator** mode,
**Allow camera control** creates a temporary operator key. The
floating panel is optional. **Open in browser** ticks that box when LFS
allows it and opens the page on loopback with the key. It also hands over
the pit key of a permitted stop and, with LAN access off, the one-use
video code. They travel in the fragment of the address, which browsers
never send, and the page removes them at once. **Copy control link**
lets a trusted operator use the same controls over the LAN when sharing
is enabled. In multiplayer replays the operator can also pause or seek
the actual replay through **Director**. Studio does not save the
permission. Disabling it, closing an open panel, starting capture,
changing mode or stopping the server revokes the key and cancels pending
commands. Starting or stopping Internet sharing also revokes previous
keys. During sharing, **Open in browser** gives the host a new one when
InSim confirms camera access. Giving control to a remote guest revokes it.
The ordinary page remains read-only. Cards and **Follow on map** are
independent of LFS, even in the operator's browser.

On the page, the **Director** button of the header opens the controls as
a panel over the view in use. It starts below the picture and each browser
remembers where it was dragged and whether it was closed. **Monitor** docks
the same panel. A padlock marks a browser without a key, and the panel then
says who can give it one. **Focus in LFS**, in the menu of a driver, sends
the same request as the driver list of the panel.

### The Observer page

**Launch LFS for spectating** in `widgets/replay_launcher.py` is an
explicit Windows action on the game PC. It requires a local InSim host
and capture stopped. No web endpoint can trigger it. Studio remembers
the user-selected `LFS.exe` path and lets the user change it.
With LFS closed, Studio passes just the configured InSim port to LFS
(`/insim=29999` by default).
The user chooses a session or MPR in LFS. Video and capture stay off.
New launches leave OutGauge unchanged. The pedals shown in spectator
video are drawn by LFS itself.

Two display options start checked. Studio saves each choice separately.

- `observer/spectator_show_pedals` passes `--show-pedals` to set bit
  `0x80` of `Screen Flags` if clear. Native pedals appear in Cockpit and
  Chase in MPR.
- `observer/spectator_hide_chase_mirror` passes `--hide-chase-mirror`
  to change only `Mirror Follow 1` to `0`. This hides the virtual mirror
  in Chase and leaves `Mirror Internal` untouched.

When both are unchecked, launch skips all access to `cfg.txt`. Otherwise
the helper checks for one valid entry per selected option. Before writing,
it records the executable path and only the original booleans it needs
to restore in `spectator-pedals.json` in Studio's data directory.
After LFS closes or fails to start, it reads the current values, clears
only the pedal bit it set and restores the chase mirror only if it
still reads `0`. A partial recovery keeps only unresolved options pending.

Studio retries pending restores on startup. The `app.replay_launch`
helper waits for LFS to exit. Only a legacy `spectator-outgauge.json`
from an earlier build can trigger an OutGauge restore. It must match
the selected executable, and `OutGauge Mode` must still be 2 for the
helper to restore the saved 0 or 1. Recovery never starts LFS.

The Observer tab connects the following components that run without Qt.

- `lfs_telemetry.telemetry.observer_feed` builds `observer_state` from the
  snapshot, recent changes of position (`PlaceWatch`), race gap
  trends (`GapWatch`) and short wheel alerts (`TyreWatch`). The starting
  grid, read before it moves off, supplies `grid_pos` for the net place change.
  The latest race `checkpoint` carries the lap, split number (zero for
  the finish) and elapsed time in milliseconds. Both fields are nullable.
- `telemetry.observer_battles.BattleWatch` ranks the sustained battles for
  the camera panel and Auto. It keeps the last two intervals of each pair to
  tell whether the gap is closing. Only matching race clocks at consecutive
  shared timing points count. A change of rival, pit visit or lost timing
  starts again.
- `telemetry.observer_events.EventWatch` keeps the latest 40 confirmed
  public events received by Observer in memory, newest first. The
  [event fields](../telemetry/README.md#observer-session-log) come from
  changes in public state. Each watch runs once per update for all viewers.
- `telemetry.observer_timing.TimingWatch` gives the live race gaps to a
  tenth of a second. A reading moves on to another tenth once the gap is
  0.08 s away from it, so it does not hop between two. The time against
  the observed driver's best lap follows the same rule (`delta_s`), and the
  speed against it is smoothed as on the overlay. `split_delta_ms` keeps the
  official difference at the last timing point. Trends and fuel strategy
  hold: it takes the first valid reading and refreshes at splits and finish
  crossings, or once a lap without splits. A rival or status change, pit
  visit or refuelling updates the affected readings immediately. The raw
  live snapshot and battle detection keep their original cadence.
- `lfs_telemetry.app.observer_server` (`ObserverServer`) is a
  standard-library HTTP server in a thread of its own. It serves the page,
  the bundled typefaces, the current circuit picture when available
  and four JSON documents (`set_state`,
  `set_track`, `set_strings`, `set_events`). Timing uses `GET`
  and `HEAD` on fixed paths. An authorised operator can fetch
  `/camera.json` and submit choices via `POST /camera` for Studio to
  validate. The default binding is 127.0.0.1. LAN access requires a
  separate opt-in. The server uses plain HTTP.
- On a closed circuit `track.json` carries the theoretical line. Only the
  engineer's page draws it: on its maps when its layer is ticked, and in
  the dial of `app.observer_line`. `track.json` also says where the number
  of each corner goes (`corners`), as the map of Analysis places it
  (`telemetry.track_map.TrackAxis.outside`).
- `app.observer_layers` holds the layers of the maps of the page: the
  aerial picture, the track edges, the corner numbers, the finish line
  with the sectors and the theoretical line. They are the layers of the
  map of Analysis. Every map of the page has the same **Layers** menu and
  all of them share one choice, which the browser keeps
  (`observer-map-layers`). The colours, widths and steps of a painted lap
  come from `telemetry.map_style`, where Studio takes them from too.
- The image of the menu bar (`widgets/personalization.py`) is shown in the
  header of the page as well. `ObserverTab` hands the server the pixels as
  a PNG (`set_header_image`): what `_read_image` keeps of a file, reduced
  and without metadata. The appearance carries a mark of the picture and
  the page fetches `/header.png` apart, also through an Internet
  invitation. Anyone who can open the page sees it.
- **Laps**, on the engineer's page alone, lists the laps of the session as
  their files are written and compares two of them: the time lost along
  the lap, speed, pedals, steering and gear, a table of the corners and
  the map, painted by what the map of Analysis paints a lap by.
  `telemetry.session_laps` reduces each lap once to a small document;
  `app.observer_laps_feed.LapsFeed` reads the files on a thread of its
  own, without the lap cache of Studio; the server publishes the list
  (`/laps.json`) and one document for each lap, and forgets them when the
  picture stops being the engineer's. What takes two laps is a subtraction
  that the page does (`app.observer_laps`), with the rules of the Studio
  tabs, and the tests compare the results with theirs. The page only
  shows: it keeps a few laps in memory and has no way to save one. An
  Internet guest reads them only while the driver ticks **Let this
  engineer see my laps** for that device
  (`app.observer_remote.RemoteShare.set_laps`).
- A lap can be compared with the **best lap of another car**. The tab
  hands every live snapshot to the same `LapsFeed`, whose thread keeps the
  best whole lap of each car as the places it was seen at
  (`telemetry.car_laps.CarLaps`). Once the driver has a lap,
  `telemetry.session_laps.rival_document` reduces each to a document read
  at the same places, with the lap clock, the speed and the path and no
  pedals; the list names them as `rivals` and the server keeps them as
  `/laps/r<PLID>.json` for as long as the list does. They come with the
  laps of the driver: the same permission, and forgotten with them. Where
  a car brakes is not known without its pedal, so beside another car the
  table shows where each began to slow down, read off the speed alone
  (`telemetry.corner_report.slowing_points`, `slows_m` in every document).
  Nothing in the snapshot was added for it.
- With track edges and a bundled picture, `track.json` includes the
  environment code and image calibration. The browser requests
  `/circuit.webp` separately and checks `X-LFS-Environment` before
  drawing it. The fixed path follows the same access rules as the
  outline. Only the current environment's bundled image is served.
  The server withholds it while a remote engineer waits for the driver.
- A track without a table of an environment that has some, such as the
  open configuration `BL1X`, gets a `track.json` without a road
  (`telemetry.observer_feed.venue_outline`): `venue`, the bounds of the
  roads of the environment and the same image placement. The page keeps
  it apart from a circuit (`venue`) and draws the picture alone under
  the cars and under the laps. Layout Square has no roads, it is a square
  4 km across: its answer has no bounds, and the map opens on the cars
  and on where they have driven.
- On a track that Studio has no road of (an answer to `track.json`
  without `xy`), the page learns one from where the cars drive
  (`learnRoad`, with every `state.json`): one stretch for each square of
  4 m that a car comes into first, drawn as a band 8 m wide with the
  layer of the edges (`app.observer_page.DRIVEN_ROAD`). It is kept by
  the page alone, for the track and the session on screen, and is never
  sent anywhere.
- `lfs_telemetry.app.observer_page` is a self-contained HTML page. It
  requests `strings.json` on startup, `track.json` on a track change
  and `state.json` every 100 ms (10 Hz). When `event_revision` changes,
  the browser fetches `events.json` if the map, video alerts or local
  replay buffer need it.
  A late response with a different revision is ignored.
  Positions, speed, gear, driver inputs, the running lap clock, tyres
  and alerts update with each response. It escapes driver names before
  displaying them in HTML. Standings rows follow InSim player IDs.
  **Session** is the same page in both modes. It holds the standings, the
  cards of the tracked drivers, the optional picture and, on desktop, the
  map with the scrollable log underneath, one event per line. **Race
  engineer** adds **Driver**, the full telemetry of the observed car with
  the map and log alongside, and **Laps**, the laps of the session with two
  of them compared. `tabOffered` decides which tabs a viewer gets. **Map** is a tab only on screens up to 1000 pixels wide, which show
  one task per view. On wider ones **Enlarge** in the map header gives the
  circuit most of the page and **Back** restores the previous view.
  The private panel shows
  inputs only for the verified local driver. OutGauge supplies throttle,
  brake and clutch percentages. The angle of the front wheels in degrees,
  with an arrow to the side they turn to, needs extended OutSim.
  Missing inputs show a dash. These readings work independently of
  video.
  Switching views preserves the browser's cards and map target.
- `app.observer_motion` is the beat of all that moves on the page. The
  picture stays behind the last reading by the longest wait of late, and each
  refresh of the screen shows what lies between the two readings around that
  moment. It never goes past a reading.
- `app.observer_dial` is the round instrument that the radar and the
  theoretical line share in **Driver**. `app.observer_radar` draws the
  `telemetry.radar` model on it, and the cars that `telemetry.track_traffic`
  finds around the driver on a strip of road. The centre follows the verified
  local driver independently of map tracking.
- `app.observer_circle` draws on the same instrument every car round the
  lap, as `telemetry.race_circle` places them for the overlay too: the
  finish line at the top, the cars clockwise and those in the pit lane
  inside the road. It works out nothing about a stop.
- `app.observer_line` turns the road under the car, with the theoretical line,
  the finish, the ends of the sectors and the way through the pits. They are
  those of the map. `telemetry.line_share` gives the share of each lap driven
  on the line.
- `app.observer_wheels` draws the tyres of **Driver** with the signs and
  pilot lamps of the overlay, and says which end and which side run warmer.
  Both take their outlines and the grip bands from `lfs_telemetry.signs`.
- `app.observer_trends` has the two screens of how the tyres go lap after
  lap, which `telemetry.tyre_trend` works out: the grip in hand, beside the
  tyres and on the overlay as well, and the air inside each tyre sector by
  sector. Both have the format of the pace.
- `app.observer_gauges` has the dials with a needle: the speed, the revs and
  the two differences against the best lap.
- `app.observer_cockpit` has the other instruments of the driver: the gear, the
  pedals and the steering wheel, the limiter lamp and, in a race, the gaps to
  the cars in front and behind. The scales are those of the overlay.
  The `dash_config_changed` signal of `LiveTab` brings them to `ObserverTab`,
  and each state carries them as `dash`.
- `app.observer_screens` has the two fuel screens and the pace, which
  `telemetry.lap_pace` works out for the overlay as well.
- `app.observer_broadcast` supplies the optional player. Video and
  sound start off. In **Race engineer** the player appears in every view.
  **Driver** shows a larger picture alongside the telemetry. A single stream
  continues across tabs. Engineers can go directly to **Full screen**
  from any player. They cannot control the LFS camera.
  Neither mode adds a dedicated video tab.
- Spectators start video in the compact player of **Session**. **Enlarge**
  opens the expanded **Monitor**, with the tracked drivers under the picture.
  **Back** restores the previous
  view on the same connection. The expanded player keeps the user's
  existing camera and replay permissions. A browser that can neither
  receive nor capture video has a button in the page header instead of the
  compact player. **Mute** and **Unmute**
  affect only that player. Changing modes
  ends video. **Stop video** on the host releases the window and ends
  any video stream without interrupting telemetry.
- On Windows, **Share over the Internet** is a separate, temporary
  invitation for up to two browsers. `widgets/remote_invitation.py` starts
  `app.observer_remote` on a fresh loopback port and supervises the local
  `cloudflared` process via `app.observer_tunnel`. Only the connector
  path persists. LAN access, local video sharing and the LAN operator
  link stay off throughout the invitation.
- The remote listener first serves `app.observer_pairing`. Link previews
  cannot reserve a session. Each browser explicitly requests its own
  six-digit code, even when both share an IP address. Only the host
  can approve a code in Studio. A code lasts up to two minutes and an
  unpaired link lasts ten. Approval rotates the secure browser cookie.
  After the first connection, **Add device** opens the same link for a
  second browser for ten minutes. Refresh a page opened too early.
  **Device 1** and **Device 2** follow approval order in both modes.
  **Disconnect** removes only that browser. The last disconnection or
  **Stop sharing** ends the invitation for everyone.
- The host can invite an engineer before joining the grid.
  Losing the verified driver blanks timing and
  telemetry while the engineer waits for a new local driver report.
  Approved browsers and their video streams stay connected across restarts.
  Manual mode changes, losing the tunnel and stopping the server
  revoke the grant. Cards and **Follow on map** stay independent of the
  LFS view.
- With the Observer page enabled in **Spectator**, capture stopped and
  InSim confirming spectator or replay access, `StudioCamera` in
  `widgets/camera_panel.py` provides the host's **Director** selector.
  The host can choose the driver and **TV**, **Cockpit**, **Chase** or
  **Aerial** even during Internet sharing with the floating panel closed
  and neither guest authorised to control the camera. All viewers see
  the same LFS perspective. **Race engineer** has no camera controls.
- Internet invitations start read-only. In **Spectator**, the host may
  tick **Let my guest choose the LFS driver and camera** in one authorised
  device's row. Ticking the other row transfers control. Only one remote
  guest can direct LFS at a time. **Race engineer** never offers this
  permission. The remote listener uses the paired browser's cookie
  and a separate camera grant. It serves a filtered `camera.json` and
  accepts manual driver and view choices via `POST camera`. Studio
  rechecks the grant and the current LFS frame before applying the
  choice. The change affects the game and any shared video, even with
  the overlay panel closed. Guests cannot select **Auto**, change
  **LFS panel**, control replay playback or request skins. Unticking the
  box or losing camera permission invalidates controls and pending commands
  without ending the invitation or video.
- The form of the invitation has the same box, or **Let this engineer manage
  my pit stops (F12)** in **Race engineer**, to tick before the link exists.
  `widgets/remote_invitation.py` keeps that promise for the first authorised
  device alone. It grants the permission once, when that browser is connected
  and LFS allows it. Changing any permission by hand, losing that device or
  ending the invitation cancels it.
- The HTTPS tunnel carries the page, the four timing documents, the
  font, the circuit picture, permitted camera choices and optional video signalling.
  Cloudflare can process those data. `app.observer_remote_video`
  uses direct WebRTC with STUN and no relay. Each viewer needs compatible
  IPv4 and UDP paths and can see the host's public address and vice versa.
  In both modes **Watch live** targets up to 1920 × 1080 at 30 fps.
  Studio preserves the aspect ratio without enlarging smaller windows.
  Both viewers share one Windows capture. Each connection has its own
  encoder and direct media stream with optional LFS audio.
  Failed video connections leave timing available.
- For local viewing on Windows, **Share LFS video** in Studio issues a single-use six-digit
  code. The five-minute limit applies only to connecting. Timing needs
  no code. Stop video and share again to issue another code.
  The Windows installer includes the media
  packages. From source, run `pip install -e ".[studio,video]"`.
  Only the local Studio button can authorise this feed. A browser on
  `127.0.0.1` or, with LAN access enabled, another device enters the
  code and selects **Connect**. In both modes the native sender uses
  the same target as Internet video, up to 1920 × 1080 at 30 fps.
  It preserves the window's aspect ratio without upscaling. Local
  Studio sharing connects one viewer and has no replay buffer.
- For LAN and Internet streams, the expanded spectator player and
  the **Driver** tab display the received video dimensions. Where
  supported, the browser estimates playback fps from the change in
  displayed frame count over about two seconds, excluding dropped frames.
  The source, computer, encoder, browser and network can result in a
  lower resolution or frame rate.
- The browser polls timing independently of video. HTTP/1.1 connections
  can serve successive reads. Each request still checks permissions.
  Larger timing documents use gzip when the browser accepts it. Missing
  timing hides stale graphics without stopping a connected video peer.
  A connected player retries up to two transient signalling failures
  within the existing 12-second timeout. Denied requests end the stream.
- Each VP8 encoder waits for one second of sustained extra bandwidth
  before increasing its target rate. Drops of more than 20% take effect
  immediately. The native H.264 fallback remains limited to 720p. After a
  stall the audio clock skips missed 20 ms blocks to stay aligned with
  the video.
- Only after the viewer submits a valid offer does `app.observer_native`
  start its WebRTC worker. `app.observer_native_window` verifies one
  `LFS.exe` window, captures it with Windows Graphics Capture and
  crops it to the game area. Leave LFS unminimised and rendering,
  preferably windowed or borderless. On Windows build 20348 or later,
  **LFS audio** uses `app.observer_native_audio` to capture process
  audio for the game. If unavailable, video continues silently.
  Neither source uses a microphone or changes the Windows mixer.
- The alternative is **Show LFS window** in Chrome or Edge on
  `127.0.0.1`. Keep Studio's video off. `app.observer_video` checks
  the browser's window selection and accepts only application audio.
  Both modes request up to 1920 × 1080 at 30 fps. **Race engineer**
  starts muted and never starts a recorder or controls the LFS camera.
  With LAN access
  on, **Share video** or **Share video and audio** creates a code for
  one additional device. **Stop sharing** keeps the local preview.
- `app.observer_signal` handles both senders' signalling via `POST /video`.
  `app.observer_peer` connects the receiving browser directly to the
  sender using WebRTC. The code grants no camera or replay control.
  Media bypasses the HTTP server. The receiving player starts muted
  and stays live during local delayed playback. Use a trusted network
  because signalling runs over plain HTTP.
- Reloading the same viewer tab within 15 seconds can resume Studio's
  native stream muted. The LAN handoff is single-use and bound to the
  viewer's route. Internet viewers need their existing authorisation.
  The window picker always requires a fresh selection.
- The browser window picker enables delayed playback during live
  **Spectator** sessions. MediaRecorder targets 6 Mbps VP8 in WebM. MediaSource
  keeps a rolling window of up to 180 seconds in memory, with a small
  keyframe margin. Without codec or buffer support, the preview stays
  live. Pause, ±10 seconds and the timeline move local video and matching
  timing snapshots together. **↶** cues up to five seconds before a
  timestamped action. Leaving **Monitor**, pressing **Live** or reaching
  the retention limit returns the viewer to live timing. A session
  change resets the buffer without another window prompt.
- On loopback, `window.json` returns the LFS window dimensions and insets
  for the browser to match against the video. It omits desktop coordinates.
  The driver's Qt overlays stay outside the game window. LFS panels
  such as F9 remain in the video. Studio can hide the independent Qt camera panel
  for the duration of a control grant.
- **LFS panel** is available in Studio, the floating camera panel and
  authorised local and LAN controls. With a native spectator video
  receiver connected, the direct InSim feed defaults to **Cycle**
  (F9 for 12 seconds, F10 for six). A browser window selection alone
  cannot trigger this. Local changes in LFS take precedence.
- Nothing is drawn over the picture of LFS, in any view, until the viewer
  presses **Captions** in the Monitor: `broadcastCaptions(frame)` then says
  the standings, the driver that `session["on_air"]` confirms and its battle,
  from the timing that goes with the picture, and `chosenCaptions` leaves
  out those that the viewer unticked in the menu beside the button. Both
  choices stay in that browser, and the engineer's video never carries them.
  The standings and
  **Actions** stay around the picture. Full screen shows camera tools only to an
  authorised operator. The speed in the web camera panel belongs to the car
  that `session["on_air"]` confirms, never to one still being requested.
- An MPR uses the replay clock instead of a local buffer. With operator
  access, the same transport appears in **Monitor** and **Director**.
  Playback commands go through `POST /camera` and affect LFS itself, even
  from a LAN operator. Internet guests have no replay controls.
- `app.observer_highlights` supplies inline styles and scripts for the
  log, improving laps, driver cards and views.
  Right-click a row, map arrow or card to assign a letter from A to D or
  **Follow on map**. Holding a finger on it opens the same menu.
  Each driver can occupy only one card.
  For an assigned driver the menu offers **Clear** for that card and
  disables the other letters.
  For the tracked car, the menu shows **Full map** in place of
  **Follow on map**.
  Clicking or tapping a standings row, map arrow, card or name in
  **Improving laps** highlights the row and adds a white halo to the arrow.
  When a close-up leaves the driver out, a mark at the edge of the map
  gives the direction. This leaves cards, map tracking and
  the LFS camera unchanged. A second click or Esc clears only the highlight.
  One set of cards moves between **Session**, **Monitor** and **Driver**.
  They repeat the readings and colours of the standings, whatever columns
  the table has room for, and add the three-lap average. In practice and
  qualifying the split time against the driver's own best lap takes the
  place of the interval. A dash means unavailable.
  A handover keeps the card with the car and refreshes the
  driver's name and colours.

`widgets/observer_tab.py` owns the server and subscribes to the shared
live reader while serving, even when another tab is open. It supplies
translated labels through `page_strings`. The tab distinguishes page
availability from fresh timing data. Its tiles compare the last lap
with the driver's best and that time with the fastest lap.

The mode applies to every browser. LAN access is a separate setting.

- **Spectator** is the default, even when driving. Studio uses public
  timing from an existing live InSim capture if available. Otherwise
  `observer_spectator.py` reads public InSim data in memory without
  starting a CSV recording. Timing alone requires no UDP listener.
- Local **Race engineer** requires explicit selection and a capture supplying
  verified data for a local human driver in the current live session.
  Overlay-only capture qualifies. Spectating, AI, replays and following a
  remote car do not. Losing verified data, switching driver or session,
  disabling the page or restarting Studio resets the mode to **Spectator**.
  An active Internet engineer invitation keeps its permission across
  session changes and waits for verified data as described above.

Observer driver cards, Observer standings and the expanded Session info
overlay limit notices to active penalty codes and
retirements. The compact personal summary shows only the driver's
penalty. The Actions log records flags, pit activity, repairs, handovers,
contact and off-course reports.
Only the observed car has OutGauge dashboard lights. Observer uses
InSim closing speed for the visual intensity of a contact, never to
infer damage.

The map header's **Follow on map** selector lists **Full map** and drivers
by position and name. Choosing a driver centres that car with north
up and marks the standings row with a crosshair. Use + and − or the
wheel to zoom, then drag to pan. On touch screens use two fingers.
**Reset zoom** or a double-click away from the arrows restores the
initial framing while keeping the selected driver in view.
Changing or clearing a card leaves the target unchanged. The selector,
the **Full map** button or loss of the target's position restores the
whole circuit. Map controls and card selections never move the LFS
camera.

Analysis and Observer use the same bundled geometry for 95 layouts.
The road surface follows both edges, including changes in width and
asymmetry about the reference path. The edges are visual guides. Exact
kerbs and collision boundaries are outside the scope of the map.
Both views enable the calibrated aerial picture at 35% opacity by
default. There is one of each of the nine environments of LFS, and every
layout lies inside its own.
The **Layers** menu of the map switches the picture on and off, and its
row retries a failed download. The map stays usable without the picture.

The map and the instruments of **Driver** move on the beat of
`app.observer_motion`, usually at 60 pictures a second and a fraction of a
second behind the last update. The browser draws cars
even without a circuit outline. When an outline is available, the map
extends its bounds to include pit lane coordinates.
Pit badges stay upright as the arrows turn. Both maps leave position
numbers in the standings. In races only, both Observer modes use the
standings' full-lap gap to the leader to draw lapped cars as hollow
arrows or hollow squares for missing headings. Colour, pit badge and
halo are independent of fill. The overlay keeps filled markers.
The dedicated Flags layer and the Observer
header and Actions handle flag alerts. The header has the yellow pilot lamp
of that layer. It stays in place and lights up beside the names of the
drivers involved.

The standings, driver cards and observed driver panel show
individual sector times as InSim reports each split. Pending cells keep
the previous lap's time dimmed or show a dash when unavailable. The
finish line confirms and briefly highlights the final sector while
earlier sectors dim. Purple indicates a session best. Green indicates
a personal best or a gain against the same sector on the driver's best
lap. Red indicates a loss. Colours are provisional during the lap.

In a race, the deltas of **Driver** with the cars ahead and behind use
the latest comparable times for each sector. Race
lap numbers must match. Older results stay dim until both cars cross
again. A dash means that no comparable times are available.
Observer and the Session info overlay compare cumulative splits against
the driver's best completed lap. A thin green or red line marks a gain
or loss independently of the purple position for the session record.
Only the first tied qualifier gets pole. Map markers and lap CSVs are
unchanged.

The observed driver's panel is the dashboard of the car. Two half dials compare
the time and the speed with the best lap at the same point. In the state,
`delta_s` is the live time to a tenth, steady enough to be read, and
`split_delta_ms` the exact difference at the last timing line. In a race, the
cars in front and behind have the live gap (`gap_s`) and its change over the last
lap (`trend_s`). The sections use the fields described in the
[live snapshot reference](../telemetry/README.md#live-snapshot-fields).

- **Performance** shows lap times and sector differences in seconds.
  Sector deltas use observed time minus the automatic reference,
  independently of the cards. Race comparisons use
  the adjacent positions independently. In practice and qualifying,
  each sector uses the driver's best lap at the start of the lap
  it belongs to. Dimmed sectors keep the earlier reference.
  Qualifying also uses P1's best lap, or P2's when the driver leads.
- **Grip** shows each tyre as full as its grip, with live indicators for
  lock-up, wheelspin and lateral sliding. Beside the tyres, the screen of
  `me["grip_trend"]` draws what each kept in hand over the last whole laps
  and the mean of the four, with its trend: the picture of the
  **Grip trend** layer of the overlay.
  The warnings between the tyres mirror the observed car's OutGauge `ShowLights` even
  in the pits. Engine damage is amber, severe damage is red with `!`,
  oil pressure and battery are red, and low fuel is amber. Active
  warnings appear together with tooltips and accessible names. Missing
  data hides them. No pit stop, engine stop or signal loss implies a
  repair. Observer never estimates damage to other cars.
- **Track traffic** lists up to three cars on each side of the driver. The
  feed sends each one as its row in the standings and its distance in metres,
  with a note when there is nothing to list.
- **Race circle** has every car of `me["circle"]` at its share of the lap:
  its row in the standings, the share and whether it is in the pit lane.
  The engineer reads in it where a stop would put the car back. Neither the
  feed nor the page work that out.
- **Theoretical line** takes the road from `track.json` and the ends of the
  sectors from `session["split_lines"]`.
- **Pace** shows whole laps only. Each car of `me["pace"]` is a row of the
  standings with its lines, one for each run between two pit visits.
- **Tyres** draws the air inside each tyre in each sector of those laps
  (`me["air_trend"]`), in the colours the wheels have in Studio, with the
  reading of now beside each line. Under the picture, which end and which
  side of the car run warmer: by the mean of the last whole laps
  (`tyre_laps`, up to three) once there is one, and by the readings of now
  until then.
- **Driver tracking** holds the cards of drivers A to D while this view is open.
- **Strategy** converts `fuel_margin_laps` to a percentage of the tank
  using `fuel_burn_pct_per_lap`. A finish estimate requires live data
  and a driver on track, still racing on the lead lap of a fixed-lap race.

Each snapshot field consumed by `observer_state` or the watches
belongs in the contract test's `READERS` table under `observer`.

### The user's assistant

The user connects the assistant they already have, asks it in its own
window, and it answers with what it reads here. The conversation is theirs:
Studio never starts one and never sees it.

```text
assistant  --starts-->  lfs-race-engineer --mcp  --reads-->  laps, manual
                                 ^    |
                    state, session    who came, what to show
                                 |    v
                                Studio
```

- `../app/assistant_server.py` is a process of its own, one per conversation,
  that speaks the Model Context Protocol over its input and output
  (`../app/assistant_protocol.py`, both generations of it). It says hello before
  loading anything heavy, and it leaves when the assistant does or when
  Setup has to replace its files.
- `../app/assistant_tools.py` lists what can be asked, with the words the
  assistant reads. `../app/assistant_desk.py` answers about laps, stints, cars
  and the manual, and `../app/assistant_race.py` about a session and its drivers.
  They use the same functions as the pages of Studio, so both give one figure.
- Studio and the server share small files in the user's data folder
  (`../app/assistant_link.py` names them), written whole each time. There is no
  port. Everything is read again with each question, which is why leave taken
  away counts at once.
- `assistant.AssistantBridge` is Studio's end: who is connected, what is on
  screen, the session under way (`../app/assistant_book.py`), and what the
  assistant was asked to show. Its files are touched on a thread of its own
  and without an assistant it does nothing.
- The book of the sessions holds the one under way and the eight before it,
  with the names of their drivers. It is written while a capture runs and an
  assistant is let in. **Disconnect** deletes every file they share except the
  one that says that nobody may read.
- `../app/assistant_apps.py` knows where each assistant keeps its settings, how
  to add and remove our entry, and the address that opens it with a question
  typed. To add another one, write its class there and its line in `_ABOUT`.
- `widgets/assistant_bubble.py` is the round button and its card.

One that comes with the [plugin](../../../plugin/README.md), or by settings
that the user copied, has not been let in by Studio. It leaves a note and the
card asks the user.

## 6. Threads

Everything that touches a widget runs on the GUI thread. The observer
page is served from a thread that never touches one: the tab hands it
finished JSON. The spectator reader runs its own asyncio loop on a
worker thread. The UI takes the latest snapshot from a one-item queue.
Four other tasks deliver their result with a queued signal:

- `LapLoader` (laps),
- the captures dock (reading old captures that have no `# meta` line),
- `widgets._background.BackgroundJobs` (track pictures, SMX meshes),
- `lfs_link.LfsLink` (the connection to LFS of the capture bar's light:
  one thread with an asyncio loop, for as long as the window is open).

Worker threads run Python, and Python's garbage collector starts in
whichever thread trips its threshold. A collection on a worker destroys
Qt objects there and can deadlock with the GUI thread. So
`app.GuiThreadCollector` switches the automatic collector off for the
life of the application and collects from a timer on the GUI thread.
`create_app` puts it in place: a script or a test that uses the owners of
worker threads takes its application from there, not from `QApplication`.
A new owner of worker threads must not allocate Qt objects on them.

## 7. Settings and files

- One settings object: `lfs_paths.settings()` (an INI file in the user
  data folder). Never construct a `QSettings`.
- Folders come from `lfs_telemetry.user_dirs`; the program's own data
  (track tables, pictures, the manual) from `lfs_telemetry.app_paths`.
- What is remembered: window geometry and dock layout
  (`main_window._LAYOUT_VERSION` invalidates an old layout), the last
  workspace, the selected laps, the active view and tab, the x-axis,
  linked zoom, chart heights, channel presets, the language, the selected
  skin, light or dark mode and menu bar image choice,
  the capture settings (`capture/…`), Observer page and LAN settings,
  the selected spectator path and checked driver folder with matching UDP ports on Windows,
  the assistant that was let in and whether its button is on show,
  and the overlay modules with their place, size, opacity and settings.
  Engineer access and camera permissions do not persist across Studio restarts.
- If the user chooses a custom image, Studio stores a thumbnail as
  `studio-header.png` next to `settings.ini`. The built-in Live for Speed
  logo comes from the bundled branding assets.
- Analysis can also use local map files from `user_dirs.data_dir()`.
  A matching `<TRACK>.pth` in `smx` takes priority over the bundled
  edges. Terrain meshes go in the same folder. Private images stay local.
  The map draws selected recordings and the optional theoretical line,
  worked out from the road edges in the track table and never taken from
  a stored driving line.
  The colour legend sits outside the view box. The map never searches
  the game installation for files.
- The data folder holds saved views in `workbooks`, track-picture
  calibration in `track_overlays.json` and what Studio shares with the user's
  assistant in `assistant`.

## 8. Texts and languages

The F1 channel guide combines the localized introduction in
`widgets/help_dialog.py` with the channel registry. Shift+F1 opens
the bundled Markdown manual. Qt does not create heading targets while
reading Markdown, so `widgets/manual_dialog.py` attaches the anchors
used by the contents and cross-references. Keep all nine manuals in sync
and run `python -m pytest tests/test_docs.py tests/studio/test_help_menu.py`
after editing their headings.

Use `i18n.tr` for Studio interface text. English is the source and
fallback. `i18n.py` contains the Spanish dictionary and loads one of
`i18n_fr.py`, `i18n_de.py`, `i18n_it.py`, `i18n_pt.py`, `i18n_ru.py`,
`i18n_zh.py` or `i18n_tr.py` on demand. The channel registry in
`lfs_telemetry.telemetry.channels` supplies localized labels and help
from a separate set of catalogues.

`lfs_telemetry.languages` defines the language codes and native menu
labels. Studio reads the saved choice at startup and uses the system
language on first launch. Changing the language takes effect at the
next start. See the [localization guide](../../../LOCALIZATION.md)
for the catalogue files, Qt translations and language checks.

Numbers shown to the user are formatted by `widgets/_format.py` (lap
times, gaps, deltas, fuel, gear). Use it instead of formatting by hand,
so that a missing value looks the same everywhere.

Use `theme.current_skin()` for the active Studio colours and
`theme.trace_color` for a lap's colour by its place in the selection.
Use `theme.set_style` for widget style sheets with skin tokens and
`theme.on_skin_change` to refresh custom drawings.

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
- **A channel** needs an entry in `lfs_telemetry.telemetry.channels` and
  [labels and help in all nine languages](../telemetry/README.md#9-channels).
  The channels dock, the help and the charts pick it up from there.
