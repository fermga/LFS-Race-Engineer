# LFS Race Engineer

[Leer en español](README.es.md)

**User manuals** · [English](src/lfs_telemetry/data/docs/MANUAL.en.md) · [Español](src/lfs_telemetry/data/docs/MANUAL.es.md) · [Français](src/lfs_telemetry/data/docs/MANUAL.fr.md) · [Deutsch](src/lfs_telemetry/data/docs/MANUAL.de.md) · [Italiano](src/lfs_telemetry/data/docs/MANUAL.it.md) · [Português](src/lfs_telemetry/data/docs/MANUAL.pt.md) · [Русский](src/lfs_telemetry/data/docs/MANUAL.ru.md) · [简体中文](src/lfs_telemetry/data/docs/MANUAL.zh.md) · [Türkçe](src/lfs_telemetry/data/docs/MANUAL.tr.md)

Record telemetry from [Live for Speed](https://www.lfs.net/), compare laps
corner by corner and follow a session from the cockpit or a second screen.
Join a race as a spectator in LFS and use [Observer](#observer) for live
standings, a track map and driver comparisons without driving or recording.
**Studio** is the desktop application. You can also record, convert and
analyse files from the command line or Python.

[Download for 64-bit Windows](https://github.com/fermga/LFS-Race-Engineer/releases/latest) · [Installation and updates](#the-windows-installer)

| Start here | Next step |
| --- | --- |
| Review laps without starting LFS | [Try the two sample laps](#compare-two-laps) or [import a replay lap](#importing-a-lap-from-an-lfs-replay-raf). |
| Record a session | [Install Studio](#install-and-run), [connect LFS](#set-up-lfs) and press **CAPTURE**. |
| Drive with live data | [Choose overlay layers](#overlay), then start capture. Overlay-only mode skips CSV recording. |
| Locate cars on track | Enable [the map and traffic layers](#track-map-and-traffic) to see the whole field and the closest cars. |
| Follow a live session or multiplayer replay | Open [Observer](#observer) in *Spectator* mode for public timing, the track map and [sector comparisons](src/lfs_telemetry/data/docs/MANUAL.en.md#124-comparing-sectors-live). |
| Share your telemetry with an engineer | Start capture and choose [Race engineer](src/lfs_telemetry/data/docs/MANUAL.en.md#race-engineer). Share on your local network or [invite a guest over the Internet](src/lfs_telemetry/data/docs/MANUAL.en.md#sharing-over-the-internet). |

Check *Help → About* for your build and [CHANGELOG.md](CHANGELOG.md)
for changes in each release.

Studio and the Windows installer support English, Spanish, French, German, Italian,
Portuguese, Russian, Simplified Chinese and Turkish. Choose *View → Language*
and restart to switch. **Shift+F1** opens the user manual in the active
language. **F1** opens the channel guide with units and reading tips.

Open [Personalization](src/lfs_telemetry/data/docs/MANUAL.en.md#143-personalization)
to choose one of thirteen Studio skins or make your own, switch between light and dark modes
or replace the Live for Speed logo on the menu bar with your own image.
Observer picks up skin and mode changes without a refresh, and shows the
image of the menu bar in its header to anyone who opens the page.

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
- [Importing a lap from an LFS replay (RAF)](#importing-a-lap-from-an-lfs-replay-raf)
- [Using the package from Python](#using-the-package-from-python)
- [Repository layout](#repository-layout)
- [Scripts and tools](#scripts-and-tools)
- [Development](#development)
- [Building the Windows installer](#building-the-windows-installer)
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

### Five panels

| Panel | Controls |
| --- | --- |
| Captures | Click the lap selector at the upper left or press **Ctrl+L**. Click one row, tick several or filter and select the visible files. Use *Pin* to keep the list on the left. |
| Channels | In *Telemetry channels*, search by name, group, CSV identifier or unit. Filter by availability or selection and compare readings at the cursor. |
| Track map | Solid lines show recordings. *Layers → Theoretical line* adds a dashed white path, the smoothest one that keeps the whole car on the road. Replay the laps together. The colour scale stays below the map. |
| Elevation | Follow height along the lap, corner numbers, sector lines and blind crests. An optional local mesh adds terrain, surface and banking. |
| Capture log | Open *View → Capture log* for connection messages, completed laps and warnings. |

Use *View → Reset Layout* to restore the default panel arrangement.

Analysis, Observer and the overlay use the same road geometry for 95
layouts. A grey guide shows the pit route on 83 layouts, including
16 with two separate paths. The width of the track can change and the
two sides can sit at different distances from the reference path. Use
the edges as a visual guide. Exact kerbs and collision boundaries
are outside the scope of the map.

Where available, the calibrated aerial picture starts at 35% opacity.
Observer raises it to 68% while following a car to show nearby pavement.
Use *Layers → Aerial picture* in Analysis or on any Observer map to hide
or restore it. LA has no picture, and KY8 and
KY8R have partial coverage. The map still works if the picture fails to load.
Observer shares only the bundled picture. Your own circuit pictures stay
on your PC.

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

Close Studio before an update. Run the installer for the current user or
for everyone. The desktop shortcut and CSV file association are optional.
Start **LFS Race Engineer** from the Start menu. The shortcuts in the
same group open the English and Spanish README files. For the manual in
your selected language, press **Shift+F1** in Studio.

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

## Set up LFS

Open *Configure LFS…* next to *Personalization* on Studio’s menu bar.
Use *Capture settings…* in that window if you need different ports.

**Driving or engineering on one Windows PC**

1. Stop capture and close LFS. Open *Driver / Engineer → Automatic*
   (the default) and click *Choose LFS folder…*. Select the folder
   containing `LFS.exe` and `cfg.txt`. Studio checks the file on request
   and does not search for games at startup.
2. Review the highlighted settings. If changes are needed, click
   *Apply changes* and confirm. Only OutSim and OutGauge are updated.
   Studio uses your current ports and blocks conflicting changes.
3. When the settings match, click *Start LFS with InSim*. This enables
   InSim without the spectator display options. With the same UDP ports
   you can use this button again. Studio remembers the checked folder in
   your profile and launches the game without rereading `cfg.txt`.

Before launching, use *Display mode* to keep *LFS default* or choose
*Windowed* or *Full screen*. Launching the game starts neither capture
nor sharing.

Changes persist. To check again, close LFS and click *Refresh*. To
revert the last change for that installation, confirm *Undo*. Studio
keeps only the affected settings for this in your local profile.

**Spectating.** Timing only needs InSim. The [Windows spectator launch](#observer)
enables it for you. If you start LFS yourself, use the chat command below.

**Manual setup.** Select *Manual* to edit the file yourself. These steps
appear directly for a remote InSim host or outside Windows. Close LFS
and back up `cfg.txt`. Select *Copy cfg.txt lines*, replace only the
OutSim and OutGauge entries in a text editor and save. Keep one entry
per setting. For two computers, change the IP addresses as described
under [Other connections](#other-connections). The following values are for one PC.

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

On one PC, copy only the saved OutSim and OutGauge lines
from your file and click *Check copied lines* under *Driver / Engineer*.
Studio flags missing, duplicate or mismatched entries against the
single-PC configuration without saving the copied text.

**Starting LFS manually.** Choose *Copy InSim command*.
In LFS press **T**, paste `/insim 29999` (or the command for your chosen
port) and press **Enter**. InSim uses the chat command. Keep it out of
`cfg.txt`.

**Verify both the connection and the recording.** Green on the capture
bar confirms the InSim connection. Click **CAPTURE**, use the driver's
view or a custom view and drive. Press **V** in LFS to change views.
Check that the sample count increases. Cross the line twice to record a
complete flying lap, then click **STOP**. If you only need live data,
choose *Overlay only (no CSV recording)* in *Capture settings…* before
starting.

### Other connections

- **Changed ports.** For a UDP change, close LFS and repeat the setup
  with the new ports. For an InSim change, use the new chat command
  or start LFS with InSim from Studio.
- **Other programs.** *Capture settings… → Share with other programs*
  passes the telemetry on to Crew Chief, SimHub or other destinations.
  Studio also opens Crew Chief with LFS chosen when a capture starts,
  and the *Crew Chief* tab sets what it tells you. With LFS on the same
  PC, that needs no other ports. For a program that wants the capture's
  own port, give the capture another one. For instance, if LFS sends
  OutSim to port 30002, the capture can pass a copy to port 30000 using
  `--outsim-port 30002 --forward-outsim 30000`. Repeat the forwarding
  option for multiple destinations. `--forward-outgauge` works the same
  way. Forwarding runs only while capture is active.
- **Two computers.** The defaults use `127.0.0.1`. In `cfg.txt` on the LFS
  computer, set `OutSim IP` and `OutGauge IP` to the capture computer's
  address. Set *InSim host* in Studio to the LFS computer's address. The
  capture then listens on all interfaces. On the command line use
  `--bind-host` to choose a local address.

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

To keep the same reference for this car and track, right-click a complete
lap and choose *Use as the reference lap*. A star marks it. Use *Stop
using it as the reference lap* to return to selection order. A fixed
reference joins the comparison even if unchecked. *Stint* and *Sectors*
work only with the laps you selected.

When a comparison needs four or more files, including its reference,
Studio shows loading progress. The map can start drawing while charts
and exports wait for the full selection. You can change the selection
during loading. Files that failed to load are left out.

## Live driving and observation

Start a capture for driving layers and race engineering, even in
overlay-only mode. Spectator timing also works directly through InSim.

### Overlay

To direct the view, spectate a live session or open a multiplayer
replay (`.mpr`) in LFS on this PC. Enable local InSim, stop any capture
and tick [Director](src/lfs_telemetry/data/docs/MANUAL.en.md#109-director)
in *Overlay*. This desktop panel works without a browser and starts
in *TV* by default. Switch between *TV*, *Cockpit*,
*Chase* and *Aerial* at any time. Studio keeps the view you choose
when switching drivers. Under them, *Shots* has four of Studio's own:
*Front*, *Side* and *Low* travel with the car, and *Trackside* shows it
from cameras beside the road.

Choose a driver, click *Leader* or use *Watch* beside an alert. Alerts follow
the standings. *On camera* marks the driver confirmed by LFS. The ↑
and ↓ buttons move up or down the standings while keeping your view.
*Auto* starts when you open this panel or share spectator video from
Studio. In races it favours incidents and close battles, and it says
under the alerts why it shows a car.
Picking a driver or view manually or pausing switches it off. Click
*Auto* to resume. Opening timing alone leaves the camera untouched.

Use *LFS panel* to show *Tyres (F9)* or *Damage (F10)*, *Cycle* between
them or switch both *Off*. The optional LAN operator link offers the same
controls. These panels appear in LFS and in the video for every viewer.
In a paused replay, the desktop panel also offers *Skins…* to reload
at the same position and ask LFS for missing skins. High-resolution
skins may cost LFS credits.

Choose a module in *Overlay* to see a preview and its settings. Turn on
the modules you need, position and resize the windows, then lock the
layout. Use windowed or borderless LFS. A full-screen exclusive game can
hide the windows.

Use *Select all* or *Deselect all*, then *Restore selection* to return to
your previous layers, even after restarting Studio. Set *Background opacity*
to 0% to see the figures and symbols without the panel background.

You can place any window before starting a capture. Until data arrive, it
is dimmed and shows *NO DATA*. The windows use letters drawn for this
application in the style of those LFS shows while you drive.

| Group | Driver's guide |
| --- | --- |
| Timing | *Delta lights* and *Speed delta lights* compare your time and your speed at this point of the track with your best lap in the live session. *Delta dial* and *Speed delta dial* show the same with a needle. *Pace* draws your last ten whole laps and, in a race, those of the cars one place ahead and behind. *Session info* switches between a compact view and standings. *Gap ahead* and *Gap behind* refer to the cars next to you in the standings. |
| Car | Read gear, RPM, speed, fuel percentage, estimated laps of fuel, grip and acceleration. *Shift lights* are a row of lamps that light up with the revs, and the two at the end flash when it is time to change up. Show RPM and speed as figures, on the round dials *Rev counter* and *Speedometer*, or both. *Grip* shows the four tyres from above. Each one empties as less of its contact patch grips, and all of it lights up with a sign when it locks, spins or slides. *Grip trend* draws how much grip each tyre kept in hand over your last ten whole laps, with the mean of the four. *Pedals and steering* shows the three pedals and the steering wheel, and *G-meter* a dot that goes the way the tyres push the car. |
| Race | *Radar* covers 360° around the car and lights up a lamp on the side where another one gets close. *Track traffic* and *Track map* help you find clear track. *Race circle* puts every car round the lap on a circle, to judge among which cars a pit stop would put you back. *Theoretical line* turns the road under your car, with the line on it. *Flags* has two pilot lamps that light up during blue and yellow flags. *Pit limiter* stays visible while ticked. Its orange lamp is lit while the limiter is on. On track with the limiter off, it shows only *PIT LIMITER OFF* and the pit speed limit. In the pit lane or with the limiter on it adds your speed, the difference and a warning if you are too fast. |

### Track map and traffic

Under *Overlay → Race*, select a layer by name to try it with sample
data, then tick its box to show it over LFS. These layers need InSim
positions and a recognised circuit.

- *Track map* is off by default. Move or resize it to suit your view.
  The overlay uses a plain background. Your arrow stays green.
  See the [map key](src/lfs_telemetry/data/docs/MANUAL.en.md#108-live-map-and-colours).
- *Track traffic* keeps your arrow in the centre of a strip of road with
  up to three cars ahead and three behind, ordered by distance in metres
  along the circuit. It includes lapped cars and skips cars in the pits.
  A car 12 m away can be a lap behind in the standings.
- *Theoretical line* lights up a lamp on the side where the line is when
  it does not pass under your car, and tells the share of each lap that
  you drive on it. The finish, the end of each sector and the pit lane
  are marked. See
  [the line under your car](src/lfs_telemetry/data/docs/MANUAL.en.md#the-line-under-your-car).

### SteamVR

On Windows, connect your headset, start SteamVR and tick
*Overlay → Display and VR → Mirror in SteamVR*. The panels stay in
place as you turn your head. To align them with your driving position,
click *Anchor here (3 s)* and look straight ahead with your head level.
Click again during the countdown to cancel.

Choose *Position in VR…* on a layer to move it in the diagram or set
its distance, angles and width. Studio saves these settings even with
SteamVR closed. Your desktop layout stays separate. See the
[VR guide](src/lfs_telemetry/data/docs/MANUAL.en.md#11-vr-mirror).

### Observer

Open *Observer* in Studio, enable the page and click *Open in browser*.
If you started LFS yourself, [enable InSim](#set-up-lfs) in chat. With LFS closed
on Windows, you can instead
[launch LFS for spectating](src/lfs_telemetry/data/docs/MANUAL.en.md#spectator-launch-on-windows) from Studio.
This starts InSim for you. The optional pedal display and chase mirror
settings are temporary. Clear both boxes before launching to leave
`cfg.txt` untouched.

| Mode | When to use it | What you need |
| --- | --- | --- |
| [Spectator](src/lfs_telemetry/data/docs/MANUAL.en.md#spectator) | Public timing, standings and map for live sessions and multiplayer replays. You can also use this mode while driving. | InSim only. Leave capture off to use the spectator camera controls. |
| [Race engineer](src/lfs_telemetry/data/docs/MANUAL.en.md#race-engineer) | Your own live telemetry on a dashboard with the instruments of the overlay: dials, pedals, grip and its trend, tyre temperatures by sector, fuel, track traffic, race circle, radar, theoretical line and pace. It adds the gaps in a race and the drivers you track. A second view, *Laps*, lists [the laps of the session](src/lfs_telemetry/data/docs/MANUAL.en.md#126-laps-of-the-session) and compares two of them, or one with the best lap of another car, on the map, on the charts and corner by corner. The page only shows them: it has no way to save a lap. | Start capture on the driver's PC. Overlay-only mode works. Select this mode once Studio identifies the local human driver on track. |

#### Choose what to follow

- **Locate a car.** Click a row or arrow to highlight the driver in the
  standings and on the map. Click again or press Esc to clear the highlight.
- **Track up to four drivers.** Right-click a driver, or hold a finger on a
  touchscreen, and choose a letter from A to D. A
  [card](src/lfs_telemetry/data/docs/MANUAL.en.md#125-driver-tracking) under the standings shows
  their gap, interval, laps and sectors. Dimmed times belong
  to the previous lap. See [sector references](src/lfs_telemetry/data/docs/MANUAL.en.md#124-comparing-sectors-live).
  In *Race engineer* the same cards also appear beside the telemetry.
- **Follow a car on the map.** Choose *Follow on map* for a close view
  or *Full map* for the circuit. Zoom with + and −, the wheel or a
  two-finger pinch. Resetting the zoom keeps the same driver in view.
  Each browser has its own cards and
  [map target](src/lfs_telemetry/data/docs/MANUAL.en.md#following-a-car-on-the-map). [Actions](src/lfs_telemetry/data/docs/MANUAL.en.md#reading-actions)
  lists recent incidents, stops, driver changes and other updates.
- **Change the shared picture.** In *Spectator*, stop capture. While
  spectating in LFS or watching a multiplayer replay, use *Director*
  in Studio or in the page on this PC to choose a driver and view.
  Everyone sees the same shot. Changing the camera leaves the map and
  cards alone. An engineer sees the driver's LFS window and cannot move
  the camera.

#### Connect a viewer

On the game PC, use *Open in browser*. With LAN access off, shared video
connects by itself there. For another device, choose one of the following.
**The code goes in a different place for each connection.**

| Connection | Where the code appears | Who enters it |
| --- | --- | --- |
| [Local network](src/lfs_telemetry/data/docs/MANUAL.en.md#sharing-the-page) | No code for timing. For [local video](src/lfs_telemetry/data/docs/MANUAL.en.md#sharing-live-video), click *Share LFS video* in Studio to display six digits. | The viewer enters the code under *Session → Connect* in their browser within five minutes. It works once for one viewer. |
| [Internet invitation](src/lfs_telemetry/data/docs/MANUAL.en.md#sharing-over-the-internet) | The guest opens your private link and clicks *Request access*. Their browser displays six digits. | The guest tells you the code. You enter it in Studio and click *Authorize* within two minutes, before the link expires. |

**On a trusted local network**, tick *Allow access from my local network*
and open the network address shown by Studio on the other device.
`127.0.0.1` works only on the host. Anyone who can reach the local page
can read the data you share, including engineer telemetry and laps. The
page uses
unencrypted HTTP. Turn off LAN access when finished. Studio remembers it.

**Over the Internet on Windows**, stop local video and disable LAN access. Open *Share
over the Internet*, select the official `cloudflared` executable and
choose whether to include live video and game audio. You can invite
an engineer from the garage while capture and InSim are active. An
engineer sees your laps only while you tick
*Let this engineer see my laps* for that device.

1. Click *Create private link*. Wait for the address in step 2. Send it
   privately to the guest. The link expires after ten minutes without
   a connection. Confirm the guest's code as shown above.
2. For a second browser, click *Add device* once the first connects.
   Use the same link and authorise the second browser's own code.
3. *Disconnect* removes one device. *Stop sharing* ends all access.
   Closing a browser tab keeps its authorisation for the session.

Cloudflare handles the page, shared data and connection setup. The temporary
tunnel has no uptime guarantee. Video and audio travel directly to each
viewer over WebRTC. The host and each viewer can see each other's public
IP address. Allow upload capacity for each stream. If the network blocks
video, timing and telemetry can still work.

#### Grant control separately

The ordinary link starts read-only. Only grant control to someone you trust.

- **[Director](src/lfs_telemetry/data/docs/MANUAL.en.md#sharing-camera-control).** On the game PC, *Open in browser*
  brings the page with these controls ready. An operator on your network
  needs *Copy control link*. One Internet guest can also choose the driver
  and camera, and you can tick that permission before you create the link.
  It excludes *Auto*, replay controls, LFS panels and skin downloads.
- **[Next stop](src/lfs_telemetry/data/docs/MANUAL.en.md#next-stop-f12).** The driver can authorise an engineer
  to set fuel, tyres, repairs and other available F12 options. Review and
  confirm each order. The driver decides when to pit. A local control
  link covers one stop. In a race, an authorised Internet device can
  manage successive stops. Control pauses in the pits or at a handover
  and resumes for the same driver, car and race. Revoking permission
  leaves orders already sent in LFS.

#### Watch or review video

Video is optional. On Windows, keep LFS visible in a window or borderless
full screen. Choose the cockpit when driving. A guest sees everything
inside the game window, including menus and chat. The driver's separate
overlay stays private. In *Spectator*, Studio starts *Auto* when sharing
video. Observer draws nothing over the picture unless a viewer switches on
the *Captions* of the Monitor in their own browser.

- The [player](src/lfs_telemetry/data/docs/MANUAL.en.md#using-the-player) starts muted. Click *Unmute* to hear
  game audio if shared. This leaves the driver's audio alone. Check the
  incoming resolution under *Enlarge* in *Spectator* or *Driver* in
  *Race engineer*. The target is up to 1080p at 30 fps. Studio can reduce
  quality under load. *Stop video* keeps timing and telemetry running.
- To review up to three minutes of a **live session** on the LFS PC,
  use the [browser's window picker](src/lfs_telemetry/data/docs/MANUAL.en.md#choosing-the-window-in-the-browser)
  in *Spectator* where supported. Only your local picture and timing
  rewind. Other viewers continue to see the live picture.
- In a **multiplayer replay**, an authorised local operator's pause or
  seek command moves playback in LFS for everyone watching the stream.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Red light but no samples | Red means the recorder is connected through InSim. Check the camera view, the two UDP ports and `OutSim Opts 1ff`, then drive above 3 m/s. Close any other program using the same port or set up forwarding. |
| No wheel data or distance comparison | Check `OutSim Opts 1ff` in LFS and the packet layout expected by the capture. The basic 64-byte packet lacks wheel data, driver inputs, steering torque and lap distance. Use time for files without distance. |
| Missing laps | Check the workspace path and the search filter. Refresh with **F5**. Check that overlay-only mode was off while recording. A graph export is a report, separate from a capture. |
| Empty live view | Start capture, ensure the car is moving and check the capture log. Try the overlay with *Gear* and *Speed*. The *Flags* lamps only light up when LFS raises a blue or yellow flag. |
| Missing times or gaps in Observer | Check the [reference for this session](src/lfs_telemetry/data/docs/MANUAL.en.md#124-comparing-sectors-live). After a driver change or pit visit, allow three consecutive timed laps for the pace average. |
| Window layout changes after an update | On the first start with the previous split map layout, Studio keeps the window geometry and capture log visibility and opens the map on the right. Use *View → Reset Layout* to restore the current defaults. |
| Studio exits unexpectedly | Check *Help → About* if the window opens. See `logs\studio.log` and, for native crashes, `logs\studio-crash.log` in the [data folder](#where-things-are-stored). Note the build and last action. Remove private details before sharing an excerpt. |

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
a lap CSV. See [Importing a lap](#importing-a-lap-from-an-lfs-replay-raf).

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
  logs\studio.log
  logs\studio-crash.log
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
| `logs` | Studio messages, error reports and crash diagnostics. |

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

## Importing a lap from an LFS replay (RAF)

Watch the replay in LFS and select the driver. During the lap before the
one you want, press **Esc** and choose *Output lap data*. LFS writes the
next lap from one finish crossing to the next in `data\raf\<name>.raf`.
Copy that file outside the game folder before importing it.

Choose the copy in *File → Import RAF…*. Studio converts it to a lap CSV
in `<workspace>\<TRACK>\<CAR>\<name>\` and shows a progress window with a
Cancel button. `lfs-telemetry raf-import` writes beside the copy unless
you specify `--out-dir`. Both default to 100 samples per second.

A RAF lacks fuel, temperatures, dashboard lights, steering torque, slip
ratio, slip angle and wheel contact flags. Those fields remain empty.
The speed is ground speed.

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
installer/
requirements/
```

| Path | Role |
| --- | --- |
| `cli`, `capture` | Commands, lap tracking, CSV writing and live snapshots. |
| `telemetry` | Packet formats and InSim client in `protocol`, track geometry in `track`, lap and stint analysis, comparison, sectors and channels. |
| `studio` | PySide6 interface. Widgets include analysis pages, dialogs and overlay modules. Charts use pyqtgraph. Models handle indexing, selection and loading. The VR mirror uses SteamVR. |
| `app` | Shared capture runner, loaded laps and observer server and web page. |
| `data` | Bundled track tables and manifest, pictures, configuration examples, user manuals in all nine languages and the typefaces. |
| `lfs_config.py`, `lfs_paths.py` | Manual connection instructions and application settings. |
| `user_dirs.py`, `app_paths.py` | User profile and package resources respectively. |
| `signs.py` | Outlines of the signs, the arrow of a car, the tyres, the pedals and the steering wheel that the overlay and Observer both draw, with the lamp steps, the measures of the dials and the scales they share. |
| `tests`, `assets` | Automated tests, two synthetic laps and the icon. |
| `scripts`, `tools` | Build and diagnostics, reporting and sample generation. |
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
  copies of track files. `convert_track_images.py` creates WebP images.
- For colours that share a map or a chart, `colour_palette.py` measures
  how alike they look and tunes them apart.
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
| `tools/colour_palette.py` | a palette file of `tools/palettes`, such as `map_arrows.json`, `grip_layer.json` or `lamps.json` | the pairs of colours that look most alike, also to colour-blind readers, and with `--tune` the tones that keep them furthest apart |
| `tools/full_lap_plots.py` | one lap CSV | nine PNG plots in the folder given |
| `tools/full_lap_report.py` | one lap CSV | a Markdown report and a JSON file with the range of every channel |
| `tools/race_fonts.py` | nothing: the letters are drawn in the script, which needs fonttools and skia-pathops | the two typefaces of the overlay and the LFS skin, in the folder given |
| `tools/synth_stint_v2.py` | a track table and a car code | synthetic laps as capture files (the two in `assets/` were made with it) |
| `tools/vulture_allowlist.py` | nothing: vulture reads it next to the sources | the names vulture would report as unused although something it cannot see uses them, each with its reason |
<!-- END scripts -->

## Development

```powershell
pip install -e ".[dev,scripts]"
python -m pytest -q --cov --cov-report=term
python -m ruff check .
python -m ruff format --check .
python -m mypy src
python -m vulture src/lfs_telemetry tools/vulture_allowlist.py --min-confidence 60
```

The default tests use Qt's off-screen platform, isolated profiles and a
stand-in for LFS. Install Node.js to run the Observer browser tests.
Continuous integration covers Python 3.11, 3.12 and
3.13 on Linux, 3.13 on Windows and a separate run with minimum dependency
versions. See [CONTRIBUTING.md](CONTRIBUTING.md) for change guidelines
and [CHANGELOG.md](CHANGELOG.md) for version history.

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
languages. It asks you to close Studio before replacing files. Choose
an empty folder for a new installation or the existing installation for
an update. Uninstalling preserves your recordings, profile, saved views
and calibrations.

### Releases

A pushed `vX.Y.Z` tag triggers `.github/workflows/release.yml`. The
version must match `pyproject.toml` and have a section in `CHANGELOG.md`.
The workflow builds on Windows, checks the package and exercises
installation, an update from the latest published Windows installer and removal.
A successful tag run publishes the installer, its SHA-256
and the matching release notes. Manual *Run workflow* builds and uploads
a workflow artifact only. Running the local build script keeps the
output on your computer.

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
- Default protocol tests check packet layouts against documented
  conventions and simulated traffic. For a live check, use the
  [opt-in integration tests](#development).

## Licence and credits

F. Martinez Gamo (wuu in LFS, naiqun in CESAV) created LFS Race Engineer, inspired by his experience as a member of the [CESAV](https://www.cesav.es/) community and the [BRM](https://www.cesav.es/index.php?pid=6&team=46) team.

[JaumeAC](https://www.cesav.es/index.php?pid=37&piloto=2859) (BRM) · Test driver and software tester

The code is licensed under [MIT](LICENSE) © 2025 F. Martinez Gamo.
The circuit images belong to the Live for Speed developers and are
outside that licence. [CREDITS.md](CREDITS.md) records third-party
material, bundled libraries and project inspirations.
