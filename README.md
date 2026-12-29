# LFS Race Engineer

[Website](https://fermga.github.io/LFS-Race-Engineer/) · [Leer en español](README.es.md)

**User manuals** · [English](src/lfs_telemetry/data/docs/MANUAL.en.md) · [Español](src/lfs_telemetry/data/docs/MANUAL.es.md) · [Français](src/lfs_telemetry/data/docs/MANUAL.fr.md) · [Deutsch](src/lfs_telemetry/data/docs/MANUAL.de.md) · [Italiano](src/lfs_telemetry/data/docs/MANUAL.it.md) · [Português](src/lfs_telemetry/data/docs/MANUAL.pt.md) · [Русский](src/lfs_telemetry/data/docs/MANUAL.ru.md) · [简体中文](src/lfs_telemetry/data/docs/MANUAL.zh.md) · [Türkçe](src/lfs_telemetry/data/docs/MANUAL.tr.md)

Record telemetry from [Live for Speed](https://www.lfs.net/), compare laps
corner by corner and follow a session from the cockpit or a second screen.
Join a race as a spectator in LFS and use [Observer](src/lfs_telemetry/data/docs/MANUAL.en.md#12-the-observer-tab) for live
standings, a track map and driver comparisons without driving or recording.
**Studio** is the desktop application. You can also record, convert and
analyse files from the command line or Python.

[Download for 64-bit Windows](https://github.com/fermga/LFS-Race-Engineer/releases/latest) · [Installation and updates](#the-windows-installer)

| Start here | Next step |
| --- | --- |
| Review laps without starting LFS | [Try the two sample laps](#compare-two-laps) or [import a replay lap](src/lfs_telemetry/data/docs/MANUAL.en.md#141-file). |
| Record a session | [Install Studio](#install-and-run), [connect LFS](#set-up-lfs) and press **CAPTURE**. |
| Drive with live data | [Choose overlay layers](src/lfs_telemetry/data/docs/MANUAL.en.md#10-the-overlay-tab), then start capture. Overlay-only mode skips CSV recording. |
| Locate cars on track | Enable [the map and traffic layers](src/lfs_telemetry/data/docs/MANUAL.en.md#108-live-map-and-colours) to see the whole field and the closest cars. |
| Follow a live session or multiplayer replay | Open [Observer](src/lfs_telemetry/data/docs/MANUAL.en.md#12-the-observer-tab) in *Spectator* mode for public timing, the track map and [sector comparisons](src/lfs_telemetry/data/docs/MANUAL.en.md#124-comparing-sectors-live). |
| Share your telemetry with an engineer | Start capture and choose [Race engineer](src/lfs_telemetry/data/docs/MANUAL.en.md#race-engineer). Share on your local network or [invite a guest over the Internet](src/lfs_telemetry/data/docs/MANUAL.en.md#sharing-over-the-internet). |
| Ask your own assistant about your laps | [Connect ChatGPT, Claude, Copilot or another one](src/lfs_telemetry/data/docs/MANUAL.en.md#20-your-own-assistant) with the round button of Studio, or install the [plugin](plugin/README.md). |

Check *Help → About* for your build and [CHANGELOG.md](CHANGELOG.md)
for changes in each release.

Studio and the Windows installer support English, Spanish, French, German, Italian,
Portuguese, Russian, Simplified Chinese and Turkish. Choose *View → Language*
and restart to switch. **Shift+F1** opens the user manual in the active
language. **F1** opens the channel guide with units and reading tips.

## Contents

- [What it does](#what-it-does)
- [Install and run](#install-and-run)
- [Set up LFS](#set-up-lfs)
- [Compare two laps](#compare-two-laps)
- [Live driving and observation](#live-driving-and-observation)
- [Troubleshooting](#troubleshooting)
- [Command line](#command-line)
- [Where things are stored](#where-things-are-stored)
- [Capture files](#capture-files)
- [Car data](#car-data)
- [Using the package from Python](#using-the-package-from-python)
- [Contributing](#contributing)
- [Known limits](#known-limits)
- [Licence and credits](#licence-and-credits)

## What it does

Studio combines OutSim, OutGauge and InSim as you drive. In recording
mode it writes a separate CSV for each lap, using the
finish crossing and the lap times LFS reports. If recording is interrupted,
the samples already written remain on disk, the lap in progress included. Live views read a separate
snapshot updated ten times a second.

### Four work areas

| Area | How to use it |
| --- | --- |
| **Analysis** | Open any of the nine topics below. Returning from another area brings back the last topic. |
| **Overlay** | Choose from 26 independent windows for timing, car data and race information. Preview a module, place it over LFS or mirror it in SteamVR. |
| **Observer** | Follow public timing as a spectator or share your telemetry with a race engineer. Share one private Internet link with up to two browsers or use a trusted local network. Each browser starts read-only. |
| **Telemetry channels** | Inspect specific signals. Two built-in views provide starting points. *Standard view* groups Pedals, Contact, Loads, Steering, Forces and Drivetrain. *Blank view* starts with one empty chart. |

In *Telemetry channels*, add line or bar charts with up to eight channels
each, or pair two signals on an XY plot. *Solo chart* enlarges one plot.
A preset applies to the selected chart. Save the view to reuse all its
tabs and charts with other laps.

**Ask your engineer**, the round button at the bottom right, connects the
assistant you already use, such as ChatGPT or Claude. It reads your laps,
your races and the session under way and goes over them with you in its own
window. See [Your own assistant](src/lfs_telemetry/data/docs/MANUAL.en.md#20-your-own-assistant).

### Nine analysis topics

| Topic | What to look for |
| --- | --- |
| Summary | Time gained or lost through each corner and straight. Select a corner to focus the map and charts. |
| Sectors | Sector times and the largest loss of the selected lap. The theoretical best sums the best sectors, which can come from different laps. When shared splits are unavailable Studio divides the track into thirds. |
| Stint | Pace, fuel, tyre air temperature, peak wheel load, grip and damper work across selected laps. Compare a lap with the fastest eligible lap or its immediate predecessor in the same session. |
| Tyres | Grip, slip events, load and air temperature for each wheel. |
| Brakes | Brake application, release, deceleration and individual wheel lock-ups. |
| Engine | Exit speed, throttle, gear changes and RPM on the way to the next braking point. |
| Suspension | Compression, damper speed, roll, pitch and wheel angles as the car moves. |
| Dampers | Compression and rebound histograms by wheel for the first two comparison laps. High speed here refers to damper movement. |
| Handling balance | Steering, rotation and slip angles at the same place on track. |

The manual describes the side panels (Captures, Channels, Track map,
Elevation and Capture log) in
[Finding your way around Studio](src/lfs_telemetry/data/docs/MANUAL.en.md#3-finding-your-way-around-studio)
and the map in [Track map and elevation](src/lfs_telemetry/data/docs/MANUAL.en.md#13-track-map-and-elevation).

## Install and run

For live telemetry use LFS 0.8B or newer with InSim version 10. You can
open recorded laps without a running simulator.

### The Windows installer

Use 64-bit Windows 10 version 1809 or newer. The installer includes
Python. For a published build, get `lfs-race-engineer-setup-<version>.exe`
and its `.sha256` file from the
[releases page](https://github.com/fermga/LFS-Race-Engineer/releases).
The installer is unsigned and Windows may display a warning. Check the
source and compare the SHA-256 value with the one in the matching file
using `Get-FileHash` in PowerShell.

Close Studio before an update. An assistant connected to it can stay
open. Run the installer for the current user or for everyone. The desktop
shortcut and CSV file association are optional.
Start **LFS Race Engineer** from the Start menu. The shortcuts in the
same group open the English and Spanish README files. For the manual in
your selected language, press **Shift+F1** in Studio.

Uninstalling preserves your recordings, profile, saved views and
calibrations.

### From source

Use Python 3.11 or newer. These examples use PowerShell on Windows.
The source also runs on Linux. On Linux, activate the environment with
`source .venv/bin/activate` instead of the PowerShell activation line.

```powershell
git clone https://github.com/fermga/LFS-Race-Engineer
cd LFS-Race-Engineer
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[studio]"
```

The `studio` extra installs PySide6 and pyqtgraph. Add `vr` for the
Windows SteamVR mirror, `scripts` for the matplotlib tools, `dev` for
tests and linters (includes Studio), or `build` for PyInstaller. A plain
installation provides capture, analysis and the command line.

On Windows, add the `video` extra for **Share LFS video** in Observer
with `pip install -e ".[studio,video]"`. The Windows installer includes
these dependencies.

```powershell
# Studio
lfs-race-engineer
lfs-race-engineer D:\laps\blackwood
python -m lfs_telemetry.studio

# The command line
lfs-telemetry capture --help
python -m lfs_telemetry capture --help
```

`lfs-race-engineer` accepts a workspace folder or a single capture file.
With no argument Studio opens the last workspace. First use defaults to
the folder chosen in the installer, or to `Documents\LFS Race Engineer`.
With `--mcp` it opens no window: that is how
[an assistant](src/lfs_telemetry/data/docs/MANUAL.en.md#20-your-own-assistant)
starts it to read your laps.

## Set up LFS

Open *Configure LFS…* next to *Personalization* on Studio’s menu bar. On
one Windows PC, keep *Automatic* selected and click *Choose LFS folder…*.
Studio shows the OutSim and OutGauge settings of `cfg.txt` that differ.
Click *Apply changes*, then *Start LFS with InSim*.
[Connecting to LFS](src/lfs_telemetry/data/docs/MANUAL.en.md#2-connecting-to-lfs) in the manual has every
step, the display modes, how to undo a change, other ports, other
programs and two computers.

To edit the file yourself, select *Manual*, close LFS and replace only
these entries. The values are for one PC.

```text
OutSim Mode 2
OutSim Opts 1ff
OutSim Delay 1
OutSim IP 127.0.0.1
OutSim Port 30000
OutSim ID 0

OutGauge Mode 1
OutGauge Delay 1
OutGauge IP 127.0.0.1
OutGauge Port 30001
OutGauge ID 0
```

`OutSim Mode 2` sends while driving and in replays. `OutSim Opts 1ff`
requests the full packet, including the wheels, pedals and lap distance.
`Delay 1` requests a packet every hundredth of a second.

InSim uses a chat command and has no entry in `cfg.txt`. If you start
LFS yourself, press **T** in LFS, enter `/insim 29999` (or the command
for your chosen port) and press **Enter**.

Green on the capture bar confirms the InSim connection. Click
**CAPTURE**, use the driver's view or a custom view and drive. The sample
count must increase. Cross the line twice to record a complete flying
lap, then click **STOP**.

## Compare two laps

The repository includes two synthetic FBM laps at Blackwood GP. Use
[lap 1](assets/synthetic_BL1_FBM_lap01.csv) and
[lap 2](assets/synthetic_BL1_FBM_lap02.csv) from `assets`, or save the raw
files in a folder of your choice. These samples let you explore the
workflow offline.

1. Press **Ctrl+O** and choose the folder. Studio searches its subfolders
   and uses this location for future captures. Use **Ctrl+L** to open the
   list and search for `FBM`. **F5** refreshes the list and reloads
   selected captures whose size or modification time has changed.
2. Select lap 1, then tick lap 2. The first selection is the reference
   even after sorting the list. The files report 1:18.096 and 1:18.752,
   so lap 2 is 0.656 s slower on the recorded times.
3. In *Summary*, select a corner. Read the braking and throttle points in
   metres relative to the apex. The values in brackets indicate how much
   earlier or later you reached those points than on the reference.
   A missing point appears as a dash. Use the help icon for details.
4. Switch to *Brakes* or *Engine* and follow the same corner. Check the
   speed at entry, the lowest speed and how much you carry onto the
   straight. On the map, time colours show the **local** change per
   100 m. The time delta on the chart accumulates the change along the
   common stretch. A positive time delta means you lost time, a negative
   one means you gained it. Its final value can differ from the recorded
   gap.
5. Use the graph's **PNG** button for an image or **CSV** for the data.
   On a time or distance chart the visible interval determines which
   samples are exported. Graph CSVs use the displayed units and rounded
   values. Keep the original lap files for further analysis.

## Live driving and observation

Start a capture for driving layers and race engineering, even in
overlay-only mode. Spectator timing also works directly through InSim.
The manual has a chapter for each of these.

| To do this | Read |
| --- | --- |
| Put timing, car data and race information over LFS | [The Overlay tab](src/lfs_telemetry/data/docs/MANUAL.en.md#10-the-overlay-tab): the 26 layers, placing and adjusting them, and LFS in full screen. |
| See the whole field and the cars around you | [Live map and colours](src/lfs_telemetry/data/docs/MANUAL.en.md#108-live-map-and-colours) and [Distinguishing rivals from traffic](src/lfs_telemetry/data/docs/MANUAL.en.md#107-distinguishing-rivals-from-traffic). |
| Choose what LFS shows, by hand or with **Auto** | [Director](src/lfs_telemetry/data/docs/MANUAL.en.md#109-director), in *Overlay* and in the Observer page. |
| Mirror the layers in SteamVR | [VR mirror](src/lfs_telemetry/data/docs/MANUAL.en.md#11-vr-mirror). |
| Follow a session as a spectator, or share your telemetry with an engineer | [The Observer tab](src/lfs_telemetry/data/docs/MANUAL.en.md#12-the-observer-tab): timing, map, sectors, laps, pit stops, video and the Monitor. |
| Read the map and the elevation of a lap | [Track map and elevation](src/lfs_telemetry/data/docs/MANUAL.en.md#13-track-map-and-elevation). |

## Troubleshooting

[Troubleshooting](src/lfs_telemetry/data/docs/MANUAL.en.md#18-troubleshooting), in the manual, lists what
to check for each symptom of the capture, the overlay, the map and
Observer. If Studio exits unexpectedly, see `logs\studio.log` and, for
native crashes, `logs\studio-crash.log` in the
[data folder](#where-things-are-stored). Remove private details before
sharing an excerpt.

## Command line

The `lfs-telemetry` entry point and `python -m lfs_telemetry` run the same
four commands in a Python installation. The examples below assume the
environment from [From source](#from-source). Choose a different session
filename for each recording you want to keep.

```powershell
# Record until Ctrl+C: a session file and one file per lap
lfs-telemetry capture captures\stint.csv --insim-host 127.0.0.1 --per-lap

# Record five complete laps and stop
lfs-telemetry capture captures\stint.csv --insim-host 127.0.0.1 --per-lap --laps 5

# Cut a session file into lap files again
lfs-telemetry reslice captures\stint.csv --out-dir captures\laps

# Measure the mass and weight distribution of the car you are sitting in
lfs-telemetry calibrate

# Convert a RAF file copied from LFS to your exports folder
lfs-telemetry raf-import exports\mylap.raf --out-dir captures\raf
```

The option tables reproduce the command-line help. Run
`python -m tests.test_docs` to regenerate them after a parser change.

### `capture`

Records to a session CSV and, with `--per-lap`, to one CSV per lap.
It runs until Ctrl+C, `--seconds`, `--laps` or the stop file. Without
`--insim-host`, the crossing comes from the OutSim lap distance and the
file lacks the official LFS time.

| Recording goal | Options to combine |
| --- | --- |
| Match Studio's lap files | Use `--per-lap --include-out-lap` to keep both partial laps, including the drive to the first finish crossing. This also waits for the car to move. Studio also passes `--no-aggregate`, so it writes no session file, and `--lap-folders`, so each lap goes to the [folder of its circuit, car and stint](#where-things-are-stored). |
| Start at the line | Use `--trim-out-lap` or skip the first N complete laps as well with `--warmup-laps N`. Either needs `--per-lap` or `--laps` and conflicts with `--include-out-lap`. |
| Wait for the driver | `--wait-on-track` waits for the car to exceed 3 m/s. A `--seconds` limit then starts at that moment. `--laps` counts complete laps between finish crossings. |
| Feed a live display | `--live-file PATH` updates a JSON snapshot. Add `--no-csv` to skip recording and leave out the file options above. The positional output path is still required. |
| Diagnose a connection | Match `--outsim-opts` to the hexadecimal value in LFS. Check the addresses and ports above and use `--debug-insim` for InSim packet details. |

<!-- BEGIN options:capture -->
| Flag | Default | Description |
| --- | --- | --- |
| `output` (positional) | — | path of the session CSV; a name without an extension gets .csv. The lap files of --per-lap go next to it. Nothing is written to it with --no-csv (or with --per-lap --no-aggregate). |
| `--outsim-port PORT` | `30000` | UDP port to receive OutSim on: 'OutSim Port' in LFS's cfg.txt |
| `--outgauge-port PORT` | `30001` | UDP port to receive OutGauge on: 'OutGauge Port' in cfg.txt |
| `--outsim-opts HEX` | `1ff` | 'OutSim Opts' as written in cfg.txt, in hexadecimal (default 1ff, the full extended packet). It must be the value LFS uses: packets of another layout are ignored. |
| `--bind-host ADDRESS` | — | local address to receive OutSim / OutGauge on. Default: 127.0.0.1, or every interface (0.0.0.0) when --insim-host names another machine. Pass 0.0.0.0 to capture from an LFS on another machine without InSim. |
| `--forward-outsim [HOST:]PORT` | — | send a copy of every OutSim datagram to another program: LFS sends OutSim to one port only, and this shares it (with Crew Chief, a dashboard, a motion rig). PORT alone means this machine. Set 'OutSim Port' in cfg.txt and --outsim-port to a port of this capture's own, and forward to the port the other program listens on. Can be given more than once. |
| `--forward-outgauge [HOST:]PORT` | — | the same for OutGauge. |
| `--insim-host HOST` | — | connect to LFS's InSim on this host (e.g. 127.0.0.1) for lap times, the race context and the traffic. Optional: without it only OutSim and OutGauge are used. |
| `--insim-port PORT` | `29999` | TCP port of InSim (in LFS: /insim 29999); only used with --insim-host |
| `--insim-admin PASSWORD` | `""` | LFS admin password (if the host has one); only used with --insim-host |
| `--seconds N` | `0.0` | stop N seconds after the capture starts (with --wait-on-track: after the car moves); 0 = no time limit. The limit holds even when LFS sends nothing. |
| `--laps N` | `0` | stop after N complete laps (0 = no lap limit). A lap runs from one finish crossing to the next: the run to the first crossing does not count. Laps are counted with InSim (--insim-host) or, without it, on the track ruler of OutSim (which needs the distance block, 0x40, in --outsim-opts). |
| `--warmup-laps N` | `0` | do not record the run to the first finish crossing nor the first N laps after it (tyre warm-up): recording starts at the line. Needs --laps or --per-lap. |
| `--trim-out-lap` | off | do not record the run to the first finish crossing: recording starts at the line. Needs --laps or --per-lap. OFF by default: everything is kept, so the user decides later which data to use. |
| `--per-lap` | off | also write one CSV per lap next to the session CSV. Files are tagged with stint timestamp + car + track to avoid overwriting earlier sessions, e.g. stint_20260514-153012_FBM_BL1_lap01.csv. Laps are cut where the car crosses the finish line (the track ruler of OutSim); with --insim-host each lap also carries the time LFS gave it. |
| `--lap-stem NAME` | — | with --per-lap, use this prefix instead of the session filename stem. |
| `--lap-folders` | off | with --per-lap, put each lap file in the folder of its circuit, its car and the start of its stint, such as BL1/XFG/2026-12-26 10-15-30, inside the folder of the session CSV (what Studio does in its workspace). |
| `--no-aggregate` | off | with --per-lap, do not write the session CSV. The lap files are then all there is: unless --include-out-lap keeps every piece, something must tell where a lap ends (InSim with --insim-host, or the distance block, 0x40, in --outsim-opts). |
| `--include-out-lap` | off | with --per-lap, also write the pieces that are not complete laps: the run from the start of the capture to the first finish crossing (_lap00.csv) and the lap cut short when the capture stops. Implies --wait-on-track; cannot be combined with --warmup-laps or --trim-out-lap. |
| `--wait-on-track` | off | keep retrying the InSim TCP connection until LFS is up, and discard incoming samples until the car actually starts moving (>3 m/s) so the recording is aligned with race start / pit exit. Implied by --include-out-lap. |
| `--debug-insim` | off | log every InSim packet (state, lap, npl, mci...) to stderr and emit a heartbeat with current RaceContext every 5 s. |
| `--stop-file PATH` | — | path to a sentinel file, watched from the start of the command; when it appears, capture stops cleanly (used by the capture bar of Studio to stop the child process when the parent has no console). |
| `--status-events` | off | write one line of JSON per status event (connected, armed, lap written, stopped...) to standard output, for a program that supervises the capture (the capture bar of Studio). The text on standard error stays as it is. |
| `--live-file PATH` | — | path of a JSON snapshot rewritten ten times a second, from the start of the command to its end, with the race state (position, lap times, delta to the best lap, fuel, traffic, radar). Read by the Overlay and Observer tabs in Studio. |
| `--no-csv` | off | overlay-only mode: keep the live snapshot updated (requires --live-file) and write no CSV at all. Cannot be combined with the options about files (--per-lap, --lap-folders, --no-aggregate, --include-out-lap, --trim-out-lap, --warmup-laps). |
<!-- END options:capture -->

The command checks incompatible options before starting and explains
any conflict.

### `calibrate`

Measures mass and front/rear weight distribution from about one second
of telemetry with the car stationary on track. The results go into
`cars.json` (see [Car data](#car-data)).

Use `--timeout` to bound the time spent waiting for a measurement,
`--store` to choose another file or `--show` to inspect values offline.

<!-- BEGIN options:calibrate -->
| Flag | Default | Description |
| --- | --- | --- |
| `--outsim-port PORT` | `30000` | UDP port to receive OutSim on: 'OutSim Port' in LFS's cfg.txt |
| `--outgauge-port PORT` | `30001` | UDP port to receive OutGauge on: 'OutGauge Port' in cfg.txt |
| `--outsim-opts HEX` | `1ff` | 'OutSim Opts' as written in cfg.txt, in hexadecimal (default 1ff, the full extended packet). It must be the value LFS uses: packets of another layout are ignored. |
| `--bind-host ADDRESS` | — | local address to receive OutSim / OutGauge on. Default: 127.0.0.1, or every interface (0.0.0.0) when --insim-host names another machine. Pass 0.0.0.0 to capture from an LFS on another machine without InSim. |
| `--forward-outsim [HOST:]PORT` | — | send a copy of every OutSim datagram to another program: LFS sends OutSim to one port only, and this shares it (with Crew Chief, a dashboard, a motion rig). PORT alone means this machine. Set 'OutSim Port' in cfg.txt and --outsim-port to a port of this capture's own, and forward to the port the other program listens on. Can be given more than once. |
| `--forward-outgauge [HOST:]PORT` | — | the same for OutGauge. |
| `--insim-host HOST` | — | connect to LFS's InSim on this host (e.g. 127.0.0.1) for better hints when no telemetry arrives. Optional: without it only OutSim and OutGauge are used. |
| `--insim-port PORT` | `29999` | TCP port of InSim (in LFS: /insim 29999); only used with --insim-host |
| `--insim-admin PASSWORD` | `""` | LFS admin password (if the host has one); only used with --insim-host |
| `--timeout N` | `120.0` | give up after N seconds without a measurement, whether or not telemetry arrives (0 = wait for ever) |
| `--store PATH` | — | another cars.json to read and write (default: cars.json in the user data folder) |
| `--show` | off | print the cars of the store, with every value in use and where it comes from, and exit |
<!-- END options:calibrate -->

### `reslice`

Splits a session CSV into lap files using the same crossing rules and lap
numbers as live capture.

Choose `--out-dir` for the results. `--stem`, `--suffix` and
`--session-tag` control filenames. Add `--include-out-lap` to keep
partial laps.

<!-- BEGIN options:reslice -->
| Flag | Default | Description |
| --- | --- | --- |
| `input` (positional) | — | session CSV produced by `lfs-telemetry capture` |
| `--out-dir DIR` | — | output directory (default: same as input) |
| `--stem NAME` | — | filename stem (default: input filename stem) |
| `--suffix EXT` | `.csv` | output suffix (default: .csv) |
| `--session-tag TAG` | `""` | optional tag inserted between stem and lapNN |
| `--include-out-lap` | off | also write the pieces that are not complete laps: the run to the first finish crossing (_lap00) and the lap cut by the end of the capture, as `capture --include-out-lap` does. |
<!-- END options:reslice -->

### `raf-import`

Converts a version 2 Replay Analyser File (`.raf`) containing one lap into
a lap CSV. [File](src/lfs_telemetry/data/docs/MANUAL.en.md#141-file), in the manual, says how to get
the file out of LFS and what a RAF lap lacks.

Use `--inspect N` to read the header and N blocks without writing CSVs.
`--keep-outlap` accepts a partial lap, `--min-samples` sets the minimum
length in samples and `--full-rate` retains the input sampling rate.

<!-- BEGIN options:raf-import -->
| Flag | Default | Description |
| --- | --- | --- |
| `input` (positional) | — | .raf file produced by LFS |
| `--out-dir DIR` | — | output directory (default: <input>_raf_laps next to the file) |
| `--keep-outlap` | off | also convert a file that stops before the end of the lap |
| `--min-samples N` | `100` | write nothing when the CSV would have fewer samples than this (default 100) |
| `--full-rate` | off | keep every sample of the file (1000 per second with LFS 0.8) instead of 100 per second, the rate of a native capture |
| `--inspect N` | `0` | diagnostic: parse but do NOT write CSVs; dump the header and the first N decoded data blocks to stdout (use 5-10 to debug a RAF that produces wrong telemetry) |
<!-- END options:raf-import -->

### Exit codes and stopping

| Code | Meaning |
| --- | --- |
| 0 | Success. For `capture` this includes stopping with Ctrl+C or a stop file. |
| 1 | An error such as a busy UDP port, a refused InSim connection or a failed CSV write. Check the last file before using it. |
| 2 | Invalid or incompatible options. |
| 3 | `capture` reached the `--seconds` limit without recording a sample. |
| 130 | Ctrl+C interrupted `calibrate`, `reslice` or `raf-import`. |

Ctrl+C, Ctrl+Break and a termination request tell `capture` to close its
files and exit cleanly. The appearance of the file named by `--stop-file`
does the same. Studio uses this to stop its capture. `--status-events`
prints one JSON line per event on standard output and keeps text messages
on standard error.

## Where things are stored

**Captures.** Studio starts in `Documents\LFS Race Engineer`. Choose
*Open folder…* in Captures or *File → Open Workspace…* (**Ctrl+O**) to
change both the folder searched and the destination of new recordings.
Each lap is saved as soon as it ends in the folder of its circuit, its car
and the start of its stint:

```text
Documents\LFS Race Engineer\
  BL1\
    XFG\
      2026-12-26 10-15-30\
        stint_20261226-101530_XFG_BL1_lap00.csv
        stint_20261226-101530_XFG_BL1_lap01.csv
```

*File → Lap folders…*, or a click on the workspace in the status bar,
shows these folders, creates others and moves laps between them. *Organise
captures…* puts there the recordings of earlier versions, which stay where
they are until you ask. Overlay-only mode saves nothing in the workspace.

**Settings and local data.** Enter `%LOCALAPPDATA%\LFS Race Engineer`
in Windows Explorer to find your profile. Some folders appear only after
first use or when you add files.

```text
%LOCALAPPDATA%\LFS Race Engineer\
  settings.ini
  studio-header.png
  telemetry-*.json
  cache\
  workbooks\*.json
  cars.json
  car_info\CAR_info.bin
  track_overlays.json
  racing_lines\<TRACK>_racing.csv
  tracks\<ENV>.webp
  smx\<TRACK>.pth
  smx\*.smx
  knw\
  crew-chief\
  assistant\
  logs\studio.log
  logs\studio-crash.log
  logs\assistant.log
```

| File or directory | Purpose |
| --- | --- |
| `settings.ini` | Language, appearance, window layout, workspace, capture ports, reference laps and live preferences. |
| `studio-header.png` | Small local copy of your custom menu bar image, if selected. |
| `telemetry-*.json` | Last OutSim and OutGauge change per installation, used for Undo. |
| `cache` | Index of the captures list and computed lap data. *File → Clear Lap Cache* clears cached lap calculations. The original CSVs remain in your workspace. |
| `workbooks` | Saved views for Telemetry channels. |
| `cars.json`, `car_info` | User car data, calibration and optional copies of car exports. See [Car data](#car-data). |
| `track_overlays.json` | Image placement saved by map calibration. |
| `racing_lines`, `tracks` | Optional track tables and pictures. A local file takes precedence over the bundled one. Pictures can be PNG, JPEG, TIFF or WebP. |
| `smx`, `knw` | In Analysis a matching local path in `smx`, such as `BL1.pth` for Blackwood GP, takes priority over the bundled track edges. A local `.smx` mesh can add terrain. The theoretical line uses the edges of the bundled tables. Legacy `knw` files are optional and unused by the map. |
| `crew-chief` | The last five versions of each Crew Chief profile that Studio changed. |
| `assistant` | What Studio shares with the assistant you connect, the last nine sessions included. *Disconnect* deletes them. |
| `logs` | Messages of Studio and of the assistant's connection, error reports and crash diagnostics. |

On Linux the usual data folder is `~/.local/share/lfs-race-engineer`.
On macOS it is `~/Library/Application Support/LFS Race Engineer`.

- Set `LFS_RACE_ENGINEER_HOME` to keep a separate profile. The default
  workspace then becomes its `captures` subfolder. Tests also use this
  override.
- `LFS_RACE_ENGINEER_CACHE_MB` limits the lap cache to 512 MB by default.
  The least recently opened entries are discarded first.

Studio migrates settings, saved views and calibrations from older
locations on first use. Updates replace the bundled data under
`lfs_telemetry/data`. Keep local additions and changes in your profile.

## Capture files

A native capture CSV starts with the schema version and a metadata line.
The following example shows the start of the header.

```text
# lfs-telemetry telemetry schema=1.1
# meta {"car":"XFG","complete":true,"created_utc":"2026-07-05T11:01:40Z","duration_s":106.36,"kind":"lap","lap_index":1,"lap_time_ms":106580,"samples":10637,"track":"BL1"}
time_ms,ang_vel_x,ang_vel_y,ang_vel_z,heading,pitch,roll,accel_x,...
```

The `# meta` line identifies the type of recording and lets the captures
list read details without scanning every row. Each row represents one
sample. `OutSim Delay 1` requests 100 samples per second. Acceleration
`accel_x/y/z` and velocity `vel_x/y/z` use the map axes. Wheel columns
carry the prefixes `wheel_RL_`, `wheel_RR_`, `wheel_FL_` and `wheel_FR_`.
Columns starting with `ctx_` give race context.

Lap files follow `<stem>_<date>-<time>_<CAR>_<TRACK>_lapNN.csv`.
Studio uses the start time of the stint and the car and track recorded
in each lap. Changing car or circuit while recording starts another stint,
with its own folder, and continues the lap numbers. `_lap00` covers the
drive to the first finish crossing. That file and the partial lap at the
end require `--include-out-lap` on the command line. Studio requests them
when recording. Choose complete flying laps for like-for-like pace
comparisons.

Opening a lap computes extra channels such as acceleration in the car's
axes, ground speed, sideslip, load transfer, friction use, forces at
each tyre, damper speed and track geometry. The original CSV retains
its recorded columns.

## Car data

Some calculations, including load transfer and tyre utilisation, depend
on the vehicle model. Studio resolves each field independently. A later
source overrides an earlier one only when it supplies that field.

1. **Built-in table** (`stock`). The defaults cover all 20 cars
   supplied with LFS. They use the published total mass plus a 70 kg driver,
   without fuel, and the published driven wheels. Geometry, weight
   distribution and peak grip are estimates.
2. **LFS export** (`car_info`). Press **O** in the LFS garage. Copy the
   exported `CAR_info.bin` from the game's `data` folder to
   `%LOCALAPPDATA%\LFS Race Engineer\car_info`. Create the destination
   if needed and retain the filename. Studio reads the copy for mass,
   wheelbase, track widths, centre-of-gravity height, weight distribution
   and driven wheels.
3. **Your data** (`user`). Add only the fields you want to override per
   car to `%LOCALAPPDATA%\LFS Race Engineer\cars.json`. The example
   `lfs_telemetry/data/config/cars.example.json` documents the fields.
4. **Calibration** (`calibration`). Stop the live capture to free its
   ports. With the car stationary on track, run `lfs-telemetry calibrate`
   to measure mass and front/rear distribution. The result is stored
   under `calibration` for that car in `cars.json`. Back up the file
   before removing a calibration block to revert to earlier sources.

The values below illustrate the file format.

```json
{
  "version": 2,
  "cars": {
    "XFG": { "mu_lat": 1.02 },
    "A1B2C3": { "mass_kg": 720, "wheelbase_m": 2.60, "driven": "RWD" }
  }
}
```

| Field | Meaning |
| --- | --- |
| `mass_kg` | Mass with driver in kg |
| `wheelbase_m` | Distance between axles in m |
| `track_front_m`, `track_rear_m` | Track widths in m |
| `cg_height_m` | Height of the centre of gravity above ground in m |
| `weight_dist_front` | Fraction of the weight on the front axle, from 0 to 1 |
| `driven` | `RWD`, `FWD` or `AWD` |
| `mu_lat`, `mu_long` | Peak lateral and longitudinal grip coefficients |
| `mu_lat_aero_k` | Increase in lateral grip per (m/s)² due to downforce |
| `steer_torque_ref_nm` | Steering torque corresponding to full force feedback in N·m |

Use the identifier reported by LFS, such as `XFG` or a six-character mod
ID. Matching ignores case. An unknown car uses generic single-seater
defaults. You can still capture and compare laps. Treat the calculated
channels that depend on the missing data as estimates.

`lfs-telemetry calibrate --show` lists the values and sources for cars
in your file. Studio logs individual invalid fields and ignores those
fields. If the file itself cannot be read, Studio continues with the other
sources and `calibrate` refuses to overwrite it. Repair the file and
reopen the lap to use the new values.

## Using the package from Python

`lfs_telemetry.telemetry` works independently of Studio and Qt. Run
these examples at the repository root with the included synthetic laps.

```python
from lfs_telemetry.telemetry import LapTelemetry

lap = LapTelemetry.from_csv("assets/synthetic_BL1_FBM_lap01.csv")
print(lap.summary["car"], lap.summary["track"], lap.summary["lap_time_s"])

table = lap.enriched  # the columns of the file plus the derived channels
print(len(lap.raw.columns), "columns in the file,", len(table.columns), "with the derived ones")
print(table[["speed_ms", "ground_speed_ms", "accel_lat_mps2"]].describe())
```

```python
from lfs_telemetry.telemetry import LapComparison, LapTelemetry

reference = LapTelemetry.from_csv("assets/synthetic_BL1_FBM_lap01.csv")
other = LapTelemetry.from_csv("assets/synthetic_BL1_FBM_lap02.csv")

comparison = LapComparison.from_laps(reference, other)
print(f"lost {comparison.total_delta_s:+.3f} s over the lap")
print(comparison.channel("speed_ms").head())  # both laps at the same places of the track
```

The [telemetry guide](src/lfs_telemetry/telemetry/README.md) includes
tested examples. The [Studio guide](src/lfs_telemetry/studio/README.md)
covers the desktop application architecture.

## Contributing

[CONTRIBUTING.md](CONTRIBUTING.md) has the layout of the repository, the
scripts and tools, the checks to run before a change, how the Windows
installer is built and how a version is released.
[CHANGELOG.md](CHANGELOG.md) has the history of each version.

## Known limits

- The dashed line on the map is a geometric guide. It ignores the
  specific car and driver. Gaps in the required track data can make the
  guide unavailable. The speed estimate in track tables uses grip alone.
- Car-dependent estimates are only as accurate as the input data.
  Confirm the units, applied values and vehicle identifier before
  interpreting a derived channel.
- Use a window or borderless mode (`Full screen window 1`) to see the
  desktop overlay. VR panels use SteamVR coordinates and have no link
  to the virtual dashboard in LFS. Automated tests simulate SteamVR.

## Licence and credits

F. Martinez Gamo (wuu in LFS, naiqun in CESAV) created LFS Race Engineer, inspired by his experience as a member of the [CESAV](https://www.cesav.es/) community and the [BRM](https://www.cesav.es/index.php?pid=6&team=46) team.

[JaumeAC](https://www.cesav.es/index.php?pid=37&piloto=2859) (BRM) · Test driver and software tester

The code is licensed under [MIT](LICENSE) © 2025 F. Martinez Gamo.
The circuit images belong to the Live for Speed developers and are
outside that licence. [CREDITS.md](CREDITS.md) records third-party
material, bundled libraries and project inspirations.
