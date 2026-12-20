# LFS Race Engineer

Telemetry capture and analysis for [Live for Speed](https://www.lfs.net/)
(LFS). It records what LFS sends while you drive, cuts the recording into
laps, and shows them in **Studio**, a desktop application with charts,
lap comparison, sectors, stint trends, damper histograms, a track map and
a live overlay you can lay over the game (and mirror into a VR headset).

- Windows 10 (1809) or newer for the installed application. The source
  also runs on Linux, where the tests run too; the VR mirror is for
  Windows only.
- LFS 0.8B or newer (InSim version 10). An older LFS is refused at the
  start of a capture with a message that says so.
- Python 3.11 or newer if you run it from source. The installer needs no
  Python.
- The interface is in English and Spanish.

The user manual explains every screen:
[English](src/lfs_telemetry/data/docs/MANUAL.en.md),
[Español](src/lfs_telemetry/data/docs/MANUAL.es.md). Inside the
application it is under *Help → User manual…* (Shift+F1).

```text
        Live for Speed
   OutSim     OutGauge     InSim
  UDP 30000   UDP 30001   TCP 29999
      └──────────┼───────────┘
                 ▼
     capture (lfs-telemetry capture, or the capture bar)
        │                         │
        ▼                         ▼
  session CSV + one CSV      live.json, ten times a second
  per lap, written as            │
  the samples arrive             ▼
        │                 overlay modules, race dashboard,
        ▼                 VR mirror
  Studio: Telemetry, Dampers, Sectors, Stint,
  track map, elevation
```

## Contents

- [What it does](#what-it-does)
- [Install and run](#install-and-run)
- [Set up LFS](#set-up-lfs)
- [Command line](#command-line)
- [Where things are stored](#where-things-are-stored)
- [Capture files](#capture-files)
- [Car data](#car-data)
- [Importing a lap from an LFS replay (RAF)](#importing-a-lap-from-an-lfs-replay-raf)
- [Using the package from Python](#using-the-package-from-python)
- [Repository layout](#repository-layout)
- [Scripts and tools](#scripts-and-tools)
- [Development](#development)
- [Building the Windows installer](#building-the-windows-installer)
- [Known limits](#known-limits)
- [Licence and credits](#licence-and-credits)

## What it does

**Capture.** The capture bar of Studio (or `lfs-telemetry capture`) listens to
OutSim and OutGauge over UDP and to InSim over TCP, joins them sample by
sample and writes them to disk as they arrive: one file for the whole
session and one per lap, cut at the finish line and timed with the lap
time LFS reports. A capture that is killed keeps what it had written.

**Studio.** Under the menus a bar starts and stops a capture with one
button and shows, with a light, whether LFS is running, whether InSim is
open and what LFS is doing (version, track, car and view). Below it the
window has five tabs in the centre and six panels around them, which you
can move, float or hide.

| Tab | What it shows |
| --- | --- |
| Telemetry | Workbooks: pages of charts you arrange yourself. A workbook has worksheets, a worksheet a column of cards, and a card is a graph of up to eight channels, a bar chart or an XY scatter (the G-G diagram, for example). Seven templates are built in; your own workbooks are saved as files. With two or more laps a row shows the time gained or lost against the reference lap. |
| Set-up | Give it the set-up file your laps were driven with and it gives you back one set-up, a stable base to work from: yours with what the laps show going wrong put right (an axle that locks first, front tyres steered past their grip, a wheel that spins alone, an engine on its limiter). Every change comes with the figures it was read from, what it should give and what it costs, and what comes from the inputs is told from what comes from the car. It reads nothing from the game and writes nothing to it. |
| Dampers | A histogram of damper speed per wheel, with the share of time in low- and high-speed bump and rebound. A second lap is drawn over the first. |
| Sectors | Sector times of the selected laps and the theoretical best (the sum of the best sectors). Sectors are the splits LFS reported, or three equal parts without them. |
| Stint | Lap by lap: lap time, fuel, tyre temperature, peak wheel load, friction use, grip index and damper work, with a summary of the stint. |
| Overlay | Fifteen small windows that stay on top of the game: radar, G-meter, delta to your best lap, speed delta, session info with standings, grip per wheel, gaps, gear, revs, speed, fuel, flags, pit limiter. The same windows can be mirrored into a VR headset through SteamVR. |
| Observer | A web page for somebody who follows the session beside you, on a phone or another computer of your network: the classification with places gained and lost and the sectors of each car's last lap, every car on the map of the track, the flags, the fastest lap and how you are doing: gear, speed, revs and pedals as you drive, whether the cars next to you are coming closer, your laps and your fuel. It only shows; nothing is served until you ask for it. |

| Panel | What it shows |
| --- | --- |
| Captures | The capture files of the workspace folder and its subfolders: session or lap, car, track, samples, lap time, length and size. Select one or several to load them. |
| Channels | The channels of the active card of the Workbook tab, by group, with presets you can save. On screen while that tab is. |
| Track map | The selected laps over a picture of the track, the reference line, the line the LFS AI drives with that car, and a replay of the lap that moves the cursor of every chart. |
| Elevation | Height along the lap and, with the SMX meshes of LFS, terrain, surface and banking. |
| Capture log | What the capture says while it runs: connection, laps written, warnings. Hidden until you ask for it in the *View* menu. |

Channels are documented in the application: *Help → Channel guide…* (F1)
lists every channel with its unit and how to read it.

## Install and run

### The Windows installer

Download `lfs-race-engineer-setup-<version>.exe` from the
[releases page](https://github.com/fermga/LFS-Race-Engineer/releases)
and run it. It installs for the current user or for everybody, offers a
desktop icon and, optionally, opens `.csv` captures with the
application. Start **LFS Race Engineer** from the Start menu.

It needs Windows 10 (version 1809) or newer and nothing else. The
installer is not digitally signed, so Windows may show the notice
"Windows protected your PC" the first time: choose "More info" and then
"Run anyway". A `.sha256` file next to the installer on the releases
page holds its fingerprint (`Get-FileHash` in PowerShell computes it).
Every published installer was installed, run, updated over the previous
release and uninstalled by the release workflow before it was published.

### From source

```powershell
git clone https://github.com/fermga/LFS-Race-Engineer
cd LFS-Race-Engineer
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[studio]"
```

The extras are `studio` (PySide6 and pyqtgraph, for the application),
`vr` (OpenVR, for the VR mirror on Windows), `scripts` (matplotlib, for
the viewers under `scripts/` and `tools/`), `dev` (tests and linters; it
includes what `studio` installs) and `build` (PyInstaller). Without any
extra you get the capture and analysis code and the command line.

```powershell
# Studio
lfs-race-engineer
lfs-race-engineer D:\laps\blackwood
python -m lfs_telemetry.studio

# The command line
lfs-telemetry capture --help
python -m lfs_telemetry capture --help
```

`lfs-race-engineer` takes one optional argument: a folder to use as the
workspace, or one capture file to open. Without it Studio opens the
folder you used last time, or `Documents\LFS Race Engineer` the first
time.

## Set up LFS

LFS sends no telemetry until it is told to. Three things are needed.

**1. OutSim and OutGauge in `cfg.txt`.** In Studio, *Tools → Configure
LFS…* finds your LFS folder and writes the entries for you (button
*Patch cfg.txt automatically*). LFS must be closed: it rewrites `cfg.txt`
when it exits, so the dialog refuses to patch while LFS runs. The file as
it was is kept as `cfg.txt.bak`. From a terminal the same is done by

```powershell
python -m lfs_telemetry.lfs_config "C:\LFS"
```

These are the entries, if you prefer to type them:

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

`OutSim Mode 2` sends while driving and in replays, `OutSim Opts 1ff`
asks for the full packet (wheels, driver inputs, lap distance) and
`Delay 1` means one packet every hundredth of a second.

LFS sends OutSim only while you see the car from the driver's view or
from a custom view. From an outside view (press V in LFS to change it)
nothing is recorded.

**2. InSim, inside LFS.** InSim has no entry in `cfg.txt` (LFS shows a
warning if you write one). Tick *Open InSim every time LFS starts* in the
same dialog (or run `python -m lfs_telemetry.lfs_config
--insim-autostart "C:\LFS"`): it adds `/insim 29999` to LFS's start-up
script, `data\script\autoexec.lfs`. Or type `/insim 29999` in the LFS
chat (press T) each session, or start LFS with `LFS.exe /insim=29999`.

**3. The same ports on both sides.** The defaults are OutSim 30000,
OutGauge 30001 and InSim 29999. If you change them in *Capture settings…*,
*Configure LFS…* writes the ones you chose.

Three things to know:

- **LFS sends each stream to one port, and one program can listen on
  it.** To use another program that wants OutSim or OutGauge at the same
  time (Crew Chief asks for OutSim on port 30000 with `OutSim Opts 1ff`,
  like this capture), let the capture pass the packets on: give LFS and
  the capture a port of their own and forward to the port the other
  program listens on. For example, with `OutSim Port 30002` in `cfg.txt`:
  `lfs-telemetry capture --outsim-port 30002 --forward-outsim 30000 ...`.
  The option can be repeated, and `--forward-outgauge` does the same for
  OutGauge. The copies go out while the capture runs. In Studio it is a
  box to tick: *Capture settings… → Share with other programs*, with
  Crew Chief and SimHub by name.
- **The capture listens on this computer only.** It receives on
  `127.0.0.1`, which is where the entries above send. If LFS runs on
  another machine, give its address as the InSim host and the capture
  listens on every interface; on the command line `--bind-host` chooses
  the address.
- **Without `OutSim Opts 1ff`** LFS sends its basic 64-byte packet:
  position, velocity, acceleration and attitude only. A capture made
  that way has no per-wheel channels, no driver inputs from OutSim, no
  steering torque and no lap distance. Nothing is invented in their
  place: the lap can be drawn by time but not by distance, and it cannot
  be compared or cut into sectors.

## Command line

`lfs-telemetry` has four commands. `python -m lfs_telemetry` is the same
program.

```powershell
# Record until Ctrl+C: a session file and one file per lap
lfs-telemetry capture captures\stint.csv --insim-host 127.0.0.1 --per-lap

# Record five complete laps and stop
lfs-telemetry capture captures\stint.csv --insim-host 127.0.0.1 --per-lap --laps 5

# Cut a session file into lap files again
lfs-telemetry reslice captures\stint.csv --out-dir captures\laps

# Measure the mass and weight distribution of the car you are sitting in
lfs-telemetry calibrate

# Convert a lap exported by LFS (a RAF file) into a capture
lfs-telemetry raf-import C:\LFS\data\raf\mylap.raf --out-dir captures\raf
```

The tables below are written from the program's own `--help`
(`python -m tests.test_docs` rewrites them and a test compares them), so
they say what the program accepts.

### `capture`

Records to a session CSV and, with `--per-lap`, to one CSV per lap. It
runs until Ctrl+C, `--seconds`, `--laps` or the stop file. InSim is
optional: without `--insim-host` laps are cut on the lap distance of
OutSim and carry no official lap time.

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
| `--per-lap` | off | also write one CSV per lap next to the session CSV. Files are tagged with capture timestamp + car + track to avoid overwriting earlier sessions, e.g. stint_20260514-153012_FBM_BL1_lap01.csv. Laps are cut where the car crosses the finish line (the track ruler of OutSim); with --insim-host each lap also carries the time LFS gave it. |
| `--no-aggregate` | off | with --per-lap, do not write the session CSV. |
| `--include-out-lap` | off | with --per-lap, also write the pieces that are not complete laps: the run from the start of the capture to the first finish crossing (_lap00.csv) and the lap cut short when the capture stops. Implies --wait-on-track; cannot be combined with --warmup-laps or --trim-out-lap. |
| `--wait-on-track` | off | keep retrying the InSim TCP connection until LFS is up, and discard incoming samples until the car actually starts moving (>3 m/s) so the recording is aligned with race start / pit exit. Implied by --include-out-lap. |
| `--debug-insim` | off | log every InSim packet (state, lap, npl, mci...) to stderr and emit a heartbeat with current RaceContext every 5 s. |
| `--stop-file PATH` | — | path to a sentinel file, watched from the start of the command; when it appears, capture stops cleanly (used by the capture bar of Studio to stop the child process when the parent has no console). |
| `--status-events` | off | write one line of JSON per status event (connected, armed, lap written, stopped...) to standard output, for a program that supervises the capture (the capture bar of Studio). The text on standard error stays as it is. |
| `--live-file PATH` | — | path of a JSON snapshot rewritten ten times a second, from the start of the command to its end, with the race state (position, lap times, delta to the best lap, fuel, traffic, radar). Read by the Studio Live tab and race dashboard. |
| `--no-csv` | off | overlay-only mode: keep the live snapshot updated (requires --live-file) and write no CSV at all. Cannot be combined with the options about files (--per-lap, --no-aggregate, --include-out-lap, --trim-out-lap, --warmup-laps). |
<!-- END options:capture -->

Options that contradict each other are refused before anything starts,
with the reason.

### `calibrate`

Measures the mass and the front/rear weight distribution of the car from
about a second of telemetry with the car standing still on the track,
and saves them in your `cars.json` (see [Car data](#car-data)).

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

Cuts a session CSV into lap files with the rule and the lap numbers of a
live capture.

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

Converts an LFS Replay Analyser File (`.raf`, version 2), which holds
one lap, into one lap CSV (see
[Importing a lap](#importing-a-lap-from-an-lfs-replay-raf)).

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
| 0 | Done. For `capture` this includes a stop by Ctrl+C or by the stop file. |
| 1 | It ended on an error (a UDP port that is taken, InSim refusing the connection). What was captured is still written. |
| 2 | The options cannot be used, or cannot be used together. |
| 3 | `capture` only: the time limit of `--seconds` passed and not a sample was recorded. |
| 130 | `calibrate`, `reslice` or `raf-import` interrupted with Ctrl+C. |

Ctrl+C, Ctrl+Break and a termination request stop a capture cleanly: it
closes its files and exits with 0. So does the file named with
`--stop-file` when it appears, which is how Studio stops the capture it
started. `--status-events` prints one line of JSON per event on standard
output for a program that supervises the capture; the text for people
stays on standard error.

## Where things are stored

**Your captures** go to the workspace folder: `Documents\LFS Race
Engineer` until you choose another one with *File → Open Workspace…*.
Each capture started from Studio gets a folder of its own,
`<stem>_<date>-<time>`, with the session file, the lap files and the
live data of the overlay.

**The set-ups the Set-up tab proposes** are offered in `Documents\LFS
Race Engineer\setups`, unless you save them somewhere else. The
application never looks for set-ups in the folder of LFS nor writes
there: you give it the file, and you put the proposed one in the game.

**Everything the application remembers about you** is in one folder,
`%LOCALAPPDATA%\LFS Race Engineer`:

```text
settings.ini          window layout, LFS folder, language, overlay options, last workspace
cache\                lap cache and the index of the captures list (safe to delete)
workbooks\            the workbooks you saved (*.json)
cars.json             your car data and calibrations
car_info\             optional: CAR_info.bin files exported by LFS on another computer
track_overlays.json   where you placed a track picture (Calibrate map…)
racing_lines\         optional: your own <TRACK>_racing.csv
tracks\               optional: your own track picture, <ENV>.png, .jpg, .tif or .webp
logs\studio.log       what happened, and the traceback of any unexpected error
```

On Linux the folder is `~/.local/share/lfs-race-engineer` and on macOS
`~/Library/Application Support/LFS Race Engineer`. Two environment
variables change the defaults:

- `LFS_RACE_ENGINEER_HOME`: use this folder instead (captures then
  default to its `captures` subfolder). It works as a portable mode and
  is what the tests use.
- `LFS_RACE_ENGINEER_CACHE_MB`: size limit of the lap cache in megabytes
  (512 by default). The cache keeps the computed channels of each lap so
  that opening it again is fast; when it is full the laps you have not
  opened for longest are dropped. *File → Clear Lap Cache* empties it.

The first start of this version moves settings, workbooks and car
calibrations there from where older versions kept them.

**The program's own data** (track tables, track pictures, the manual) is
inside the Python package, under `lfs_telemetry/data`, and is found
wherever the program is started from. Nothing in the install folder is
meant to be edited; an update replaces it.

## Capture files

A capture is a plain CSV file with two comment lines on top:

```text
# lfs-telemetry telemetry schema=1.1
# meta {"car":"XFG","complete":true,"created_utc":"2026-07-05T11:01:40Z","duration_s":106.36,"kind":"lap","lap_index":1,"lap_time_ms":106580,"samples":10637,"track":"BL1"}
time_ms,ang_vel_x,ang_vel_y,ang_vel_z,heading,pitch,roll,accel_x,...
```

- The first line names the column layout. The `# meta` line says what
  the file is (a lap, a whole session or an import), so the captures
  list does not have to read the file.
- One row per sample, a hundred per second with `OutSim Delay 1`.
- The columns are what LFS sends, unchanged: `accel_x/y/z` and
  `vel_x/y/z` are in the axes of the map, and the wheel columns are
  named `wheel_RL_…`, `wheel_RR_…`, `wheel_FL_…`, `wheel_FR_…`. The
  `ctx_*` columns hold the race state at each sample.
- Lap files are named
  `<stem>_<date>-<time>_<CAR>_<TRACK>_lapNN.csv`. `_lap00` is the run
  from the start of the capture to the first finish crossing; it and a
  lap cut short by the end of the capture are written only with
  `--include-out-lap` (Studio always asks for them).

When a lap is opened the analysis adds the derived channels: the
acceleration and velocity in the car's own axes, true ground speed,
sideslip, load transfers, friction use, tyre forces along and across each
tyre, damper speeds, the track geometry at the car's position and more.
They are computed, not stored in the file.

## Car data

To compute load transfer, tyre use and balance the analysis needs a few
numbers about the car: its mass with the driver, wheelbase, track widths,
height of the centre of gravity, static weight distribution, which wheels
are driven and the tyres' peak grip. They are put together from four
sources, in this order. Each source only replaces the values it actually
has; everything else keeps coming from the one before it.

1. **Built-in table**: the 20 cars of LFS. The mass is the "Total Mass"
   published on lfs.net/cars plus the 70 kg driver (no fuel) and the
   driven wheels are the published ones; geometry, weight distribution
   and grip are estimates.
2. **`CAR_info.bin` exported by LFS**: in the LFS garage press **O** and
   LFS writes the real data of the car as it is set up. The application
   reads it from the `data` folder of your LFS install (the one set in
   *Tools → Configure LFS…* or, failing that, the one it finds on the
   machine); you can also put exports in `car_info\` inside the data
   folder. It replaces mass, wheelbase, track widths, centre-of-gravity
   height, weight distribution and driven wheels.
3. **Your `cars.json`**: the one file you edit, in the data folder
   (`%LOCALAPPDATA%\LFS Race Engineer\cars.json`). Write only the values
   you want to impose, per car. The package carries a commented example
   to copy, `lfs_telemetry/data/config/cars.example.json`; the
   application never reads that copy, and an update never touches your
   file.
4. **Calibration**: `lfs-telemetry calibrate` measures mass and
   front/rear weight distribution with the car standing still on the
   track and stores them in the same `cars.json`, in the `calibration`
   block of that car. What was measured wins over the three sources
   above; delete the block to drop it.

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
| `mass_kg` | mass of the car with its driver, kg |
| `wheelbase_m` | distance between the axles, m |
| `track_front_m`, `track_rear_m` | track widths, m |
| `cg_height_m` | height of the centre of gravity above the ground, m |
| `weight_dist_front` | share of the weight on the front axle, 0 to 1 |
| `driven` | `RWD`, `FWD` or `AWD` |
| `mu_lat`, `mu_long` | peak lateral and longitudinal tyre grip |
| `mu_lat_aero_k` | lateral grip gained per (m/s)² through downforce |
| `steer_torque_ref_nm` | steering torque that counts as full force feedback, Nm |

Cars are matched by their exact id as LFS reports it (`XFG`, or the six
characters of a mod; upper or lower case does not matter). A car no
source knows gets the values of a generic single-seater until you add it
to `cars.json`, export its `CAR_info.bin` or calibrate it. Capture, charts
and lap comparison do not depend on these numbers; only the channels
computed from them do.

`lfs-telemetry calibrate --show` lists every car of your `cars.json` with
each value in use and where it comes from (`stock`, `car_info`, `user`,
`calibration`).

A value that makes no sense (a mass of 1.04, a text where a number goes)
is ignored on its own and named in the log. If `cars.json` cannot be read
at all (a stray comma, another encoding) the application says so, carries
on with the other sources and never overwrites the file; `calibrate`
refuses to save until it is repaired. Laps opened after a change use the
new values.

## Importing a lap from an LFS replay (RAF)

LFS can write one lap of a replay, yours or another driver's, to a Replay
Analyser File. Watch the replay in LFS and, during the lap before the one
you want, press Esc and choose "Output lap data": LFS writes the next
lap, finish line to finish line, to `data\raf\<name>.raf`.

*File → Import RAF…* in Studio, or `lfs-telemetry raf-import`, turns it
into one lap CSV, at 100 samples per second and with the conventions of a
captured lap, so both can be compared channel by channel. Studio writes
it to `<workspace>\<name>_raf_laps\` and shows a progress window with a
Cancel button; the command line writes next to the `.raf` unless
`--out-dir` says otherwise.

A RAF has no fuel, temperatures, dashboard lights, steering torque, slip
ratio or slip angle: those channels stay empty, and its speed is the
speed over the ground.

## Using the package from Python

The capture and analysis code in `lfs_telemetry.telemetry` does not
depend on Studio or on Qt. These examples run from the root of the
repository, on the two sample laps it carries:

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

[src/lfs_telemetry/telemetry/README.md](src/lfs_telemetry/telemetry/README.md)
is the guide to that package; every example in it is run by the tests.
[src/lfs_telemetry/studio/README.md](src/lfs_telemetry/studio/README.md)
describes how Studio is put together.

## Repository layout

```text
src/lfs_telemetry/
  cli/            the lfs-telemetry command: capture, calibrate, reslice, raf-import
  capture/        one capture: lap tracking, the files on disk, the live data for the overlay
  telemetry/      reading LFS, the CSV format, laps, stints, comparison, sectors, channels
    protocol/     OutSim, OutGauge and InSim packets and the InSim client
    track/        LFS track files (.pth, .knw, .smx, .pin), track tables, reference line
  studio/         the desktop application (PySide6 and pyqtgraph)
    widgets/      tabs, panels, dialogs and the overlay modules
    charts/       the charts of the question pages and of the Workbook tab
    models/       the captures table, the channel tree, the lap loader
    vr/           the SteamVR mirror of the overlay
  app/            what Studio and the capture share: the capture process, the loaded laps,
                  the server and the page of the observer
  data/           what the program needs at run time (installed with the package)
    racing_lines/ one table per track configuration, and the manifest of how they were made
    tracks/       one picture per LFS environment
    config/       where the pictures lie on the map, and an example cars.json
    docs/         the user manual in English and Spanish
  experimental/   work that no menu or command reaches yet; not installed
  lfs_config.py   writes the OutSim and OutGauge entries of LFS's cfg.txt
  lfs_paths.py    finds the LFS folder; the application's settings
  user_dirs.py    the per-user folders
  app_paths.py    the program's own data
tests/            the test-suite (runs without a display and without LFS)
scripts/          the build script and helpers (see below)
tools/            report and sample-lap generators (see below)
assets/           two synthetic sample laps, the icon
installer/        the Inno Setup script
requirements/     locked build dependencies, and the oldest versions supported
```

## Scripts and tools

They are for developers and are not part of the installed application.
Those that draw need matplotlib (`pip install -e ".[scripts]"`). Run them
from the root of the repository, for example
`python scripts/motec_view.py assets/synthetic_BL1_FBM_lap01.csv`.

<!-- BEGIN scripts -->
| File | Reads | Writes or shows |
| --- | --- | --- |
| `scripts/build.ps1` | the project and a build environment | the packaged application in `dist\`, self-tested, and with `-Installer` the installer in `installer\Output\` |
| `scripts/convert_track_images.py` | pictures Qt can read (TIFF, PNG, JPEG) | the same pictures as WebP, by default into the package's `data/tracks` |
| `scripts/live_inspect.py` | OutSim and OutGauge from a running LFS, InSim with `--insim` | a text screen of what arrives, four times a second |
| `scripts/motec_view.py` | one lap CSV | three figures (traces, G-G diagram, map) in windows, or as PNG with `--output` |
| `scripts/patch_lfs_cfg.py` | `cfg.txt` of the LFS folder given, or of the one it finds | the OutSim and OutGauge entries in that `cfg.txt`, keeping a `.bak` |
| `scripts/pyi_hooks/hook-pyqtgraph.py` | nothing: PyInstaller loads it during the build | the list of pyqtgraph modules to package |
| `scripts/racing_line_view.py` | the `.pth` and `.knw` files of an LFS install | the track tables `<TRACK>_racing.csv`, their summary and manifest, and a PNG per track unless `--no-png` |
| `scripts/sniff_udp.py` | the two UDP ports, with nothing from the package | a count of the datagrams received and their sizes, once a second |
| `scripts/test_installer.ps1` | a setup program, and optionally the one of the previous release | nothing: it installs, runs the installed program, updates and uninstalls on a throw-away machine, and fails if any step does |
| `scripts/third_party_notices.py` | the licences of the libraries in the build environment | `THIRD_PARTY_NOTICES.txt`, at the path given |
| `scripts/track_view.py` | the `.pth` files of an LFS install | per track, an overview PNG and a per-node CSV in `tracks/` |
| `scripts/wheel_view.py` | one lap CSV | three per-wheel figures (tyres, friction use, balance) in windows, or as PNG with `--output` |
| `tools/full_lap_plots.py` | one lap CSV | nine PNG plots in the folder given |
| `tools/full_lap_report.py` | one lap CSV | a Markdown report and a JSON file with the range of every channel |
| `tools/synth_stint_v2.py` | a track table and a car code | synthetic laps as capture files (the two in `assets/` were made with it) |
| `tools/test_bench.py` | an LFS install whose owner has agreed to it, a car, a track and a set-up file | the lap times of the LFS AI with that set-up and with each variant of it (`sweep`), or with the set-up of each calibration the application takes it through (`develop`), against control runs and always without wind: `results.json` and `results.md` in the folder given |
| `tools/vulture_allowlist.py` | nothing: vulture reads it next to the sources | the names vulture would report as unused although something it cannot see uses them, each with its reason |
<!-- END scripts -->

## Development

```powershell
pip install -e ".[dev]"
python -m pytest -q
python -m ruff check .
python -m ruff format .
python -m mypy src
```

The tests run without a display (Qt's off-screen platform), without LFS
and without touching your settings: each test gets an empty profile, and
the run fails if the real one changes. Continuous integration runs the
same commands on Linux with Python 3.11, 3.12 and 3.13, on Windows with
3.13, and once with the oldest library versions the project supports.
[CONTRIBUTING.md](CONTRIBUTING.md) has the rules for a change;
[CHANGELOG.md](CHANGELOG.md) what changed in each version.

A few tests talk to a real LFS and are skipped unless asked for:

```powershell
$env:LFS_TELEMETRY_LIVE_TEST = "1"
python -m pytest tests/test_live_lfs_integration.py -v
```

They read `LFS_TELEMETRY_HOST`, `LFS_TELEMETRY_INSIM_PORT`,
`LFS_TELEMETRY_OUTSIM_PORT`, `LFS_TELEMETRY_OUTGAUGE_PORT`,
`LFS_TELEMETRY_ADMIN` and `LFS_TELEMETRY_TIMEOUT` when the defaults do
not fit.

## Building the Windows installer

One script builds everything: `scripts/build.ps1`. It reads the version
from `pyproject.toml` (the only place it is written), records the git
commit inside the build, runs PyInstaller, self-tests the packaged
application and, with `-Installer`, compiles the Inno Setup installer. It
runs in Windows PowerShell 5.1 and in PowerShell 7.

```powershell
# 1. A clean build environment with exactly the locked dependencies.
uv venv .venv-build
uv pip install --python .venv-build\Scripts\python.exe --require-hashes -r requirements\build-win.txt
uv pip install --python .venv-build\Scripts\python.exe --no-deps .

# 2. The application: dist\lfs-race-engineer\lfs-race-engineer.exe
.\scripts\build.ps1

# 3. The application and the installer: installer\Output\lfs-race-engineer-setup-<version>.exe (+ .sha256)
.\scripts\build.ps1 -Installer
```

Build in a clean environment: PyInstaller packages what it finds, so
libraries that happen to be installed next to the project would end up
inside the application. `requirements/build-win.txt` is generated with
the command in its header; regenerate it when a dependency changes.

The self-test starts the packaged application off-screen
(`lfs-race-engineer.exe --self-test report.json`), builds the main
window, draws a chart, looks up a point on a bundled track, opens a
bundled track picture and compares the version and commit the binary
reports with the ones being built. The build fails if any of that is
wrong.

The install folder has the program at the top and everything else under
`_internal\`:

```text
lfs-race-engineer.exe
README.txt, LICENSE.txt, CREDITS.txt, THIRD_PARTY_NOTICES.txt
_internal\
  build_info.json                  version, git commit, build date
  lfs_telemetry\data\              track tables, pictures, bundled settings, the manual
  ...                              Python, Qt, numpy, pandas, scipy, pyqtgraph, OpenVR
```

The installer (`installer/lfs-race-engineer.iss`, Inno Setup, in English
and Spanish) asks you to close the application before it replaces files,
removes what versions up to 0.5 left next to the program, and never
touches your captures. The uninstaller offers to delete the settings
folder; the default answer is to keep it.

### Releases

Pushing an annotated tag `vX.Y.Z` runs `.github/workflows/release.yml`,
which does the same build on a clean Windows runner and publishes a
GitHub release with the installer, its SHA-256 and the matching section
of `CHANGELOG.md` as notes. The tag must match the version in
`pyproject.toml`. *Run workflow* on that workflow is a dry run that only
uploads the installer as an artifact.

## Known limits

- The InSim, OutSim and OutGauge code is tested byte by byte against the
  packet layouts of the LFS documentation and against a scripted
  stand-in for LFS. The automated tests never talk to the game.
- The VR mirror is tested against a stand-in for SteamVR, not against a
  headset. The panels sit at fixed places in front of the seat; they
  cannot be moved or resized inside the headset.
- The `CAR_info.bin` reader follows the published format but has not
  been checked against a file exported by a real LFS.
- The reference line and the target speed of the track tables are a
  guide, not a lap simulation: the line is the one the LFS AI drives
  with one car, and the speed is an upper bound from tyre grip alone.
- The track pictures are taken from LFS's own map view and are included
  pending the permission of its developers (see
  [CREDITS.md](CREDITS.md)).
- Overlay windows cannot be drawn over a game in exclusive full screen:
  run LFS in a window or borderless (`Full screen window 1`), or use the
  VR mirror.

## Licence and credits

[MIT](LICENSE) © 2025 F. Martinez Gamo. The track pictures are not
covered by that licence. Third-party material, the libraries the
installer carries and the projects that inspired this one are credited in
[CREDITS.md](CREDITS.md).
