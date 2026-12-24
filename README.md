# LFS Race Engineer

[Español](README.es.md) · [User manual](src/lfs_telemetry/data/docs/MANUAL.en.md) · [Manual de usuario](src/lfs_telemetry/data/docs/MANUAL.es.md)

Record telemetry from [Live for Speed](https://www.lfs.net/), compare laps
corner by corner and follow a session from the cockpit or a second screen.
Join a race as a spectator in LFS and use [Observer](#observer) for live
standings, a track map and driver comparisons without driving or recording.
**Studio** is the desktop application. You can also record, convert and
analyse files from the command line or Python.

| Start here | Next step |
| --- | --- |
| Review laps without starting LFS | [Try the two sample laps](#compare-two-laps) or [import a replay lap](#importing-a-lap-from-an-lfs-replay-raf). |
| Record a session | [Install Studio](#install-and-run), [connect LFS](#set-up-lfs) and press **CAPTURE**. |
| Drive with live data | [Choose overlay layers](#overlay), then start capture. Overlay-only mode skips CSV recording. |
| Locate cars on track | Enable [the map and traffic layers](#track-map-and-traffic) to see the whole field and the closest cars. |
| Follow a driver from another screen | Enable the [Observer page](#observer), open the address Studio shows and [compare sectors](src/lfs_telemetry/data/docs/MANUAL.en.md#124-comparing-sectors-live). |

This guide describes the code in this branch. A published installer may
contain an earlier interface. Check *Help → About* for your build and
[CHANGELOG.md](CHANGELOG.md) for changes since the last release.

Studio has an English and a Spanish interface. Choose *View → Language*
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
mode it writes a session CSV and a separate CSV for each lap, using the
finish crossing and the lap times LFS reports. If recording is interrupted,
the samples already written remain on disk. Live views read a separate
snapshot updated ten times a second.

### Four work areas

| Area | How to use it |
| --- | --- |
| **Analysis** | Open any of the nine topics below. Returning from another area brings back the last topic. |
| **Overlay** | Choose from 17 independent windows for timing, car data and race information. Preview a module, place it over LFS or mirror it in SteamVR. |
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
| Brakes | Brake application, release, deceleration and individual wheel lock-ups. |
| Engine | Exit speed, throttle, gear changes and RPM on the way to the next braking point. |
| Handling balance | Steering, rotation and slip angles at the same place on track. |
| Tyres | Grip, slip events, load and air temperature for each wheel. |
| Suspension | Compression, damper speed, roll, pitch and wheel angles as the car moves. |
| Dampers | Compression and rebound histograms by wheel for the first two comparison laps. High speed here refers to damper movement. |

### Five panels

| Panel | Controls |
| --- | --- |
| Captures | Click the lap selector at the upper left or press **Ctrl+L**. Click one row, tick several or filter and select the visible files. Use *Pin* to keep the list on the left. |
| Channels | In *Telemetry channels*, search by name, group, CSV identifier or unit. Filter by availability or selection and compare readings at the cursor. |
| Track map | Solid lines show recordings. *Layers → Theoretical line* adds a dashed white path calculated from the circuit geometry. Replay the laps together. The colour scale stays below the map. |
| Elevation | Follow height along the lap, corner numbers, sector lines and blind crests. An optional local mesh adds terrain, surface and banking. |
| Capture log | Open *View → Capture log* for connection messages, completed laps and warnings. |

Use *View → Reset Layout* to restore the default panel arrangement.

Analysis, Observer and the overlay use the same road geometry for 95
layouts. A blue-grey guide shows the pit route on 83 layouts, including
16 with two separate paths. The width of the track can change and the
two sides can sit at different distances from the reference path. Use
the edges as a visual guide. Exact kerbs and collision boundaries
are outside the scope of the map.

Where available, the calibrated aerial picture starts at 35% opacity.
Observer raises it to 68% while following a car to show nearby pavement.
Use *Layers → Aerial picture* in Analysis or the picture button under
*Map* in Observer to hide or restore it. LA has no picture, and KY8 and
KY8R have partial coverage. The map still works if the picture fails to load.
Observer shares only the bundled picture. Private images stay on your PC.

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
same group open the English and Spanish guides.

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
`Documents\LFS Race Engineer`.

## Set up LFS

Studio receives telemetry over the network. For manual setup, open
*Tools → Configure LFS…*. The dialog uses the ports from *Tools →
Capture settings…*. You edit the file yourself.

Spectator timing only needs InSim. The [Windows spectator launch](#observer)
enables it for you. If you start LFS yourself, use step 2.

**1. Set up OutSim and OutGauge once.** Close LFS before editing `cfg.txt`
because the game rewrites it on exit. Back up the file. In Studio choose
*Copy cfg.txt lines*, replace the existing OutSim and OutGauge entries
in your text editor and save. Keep one entry per setting. The defaults
for a single computer are shown below.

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

**2. Enable InSim when starting LFS manually.** Choose *Copy InSim command*.
In LFS press **T**, paste `/insim 29999` (or the command for your chosen
port) and press **Enter**. InSim uses the chat command. Keep it out of
`cfg.txt`.

**3. Verify both the connection and the recording.** Green on the capture
bar confirms the InSim connection. Click **CAPTURE**, use the driver's
view or a custom view and drive. Press **V** in LFS to change views.
Check that the sample count increases. Cross the line twice to record a
complete flying lap, then click **STOP**. If you only need live data,
choose *Overlay only (no CSV recording)* in *Capture settings…* before
starting.

### Other connections

- **Changed ports.** Reopen *Configure LFS…*. For a UDP change, close
  LFS and update `cfg.txt`. For an InSim change, send the new command
  inside LFS.
- **Other programs.** Give the capture its own UDP ports. Use *Capture
  settings… → Share with other programs* for Crew Chief, SimHub or other
  destinations. For instance, if LFS sends OutSim to port 30002, the
  capture can pass a copy to port 30000 using `--outsim-port 30002
  --forward-outsim 30000`. Repeat the forwarding option for multiple
  destinations. `--forward-outgauge` works the same way. Forwarding runs
  only while capture is active.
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
and tick [Spectator camera](src/lfs_telemetry/data/docs/MANUAL.en.md#109-spectator-camera)
in *Overlay*. This desktop panel works without a browser and starts
in *TV* by default. Switch between *TV*, *Cockpit*,
*Chase* and *Aerial* at any time. Studio keeps the view you choose
when switching drivers.

Choose a driver, click *Leader* or use *Watch* beside an alert. Alerts follow
the standings. *On camera* marks the driver confirmed by LFS. The ↑
and ↓ buttons move up or down the standings while keeping your view.
*Auto* starts when you open the spectator camera panel or share spectator
video from Studio. In races it favours incidents and close battles.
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

To arrange *Flags* or *Pit limiter* before an alert, unlock the overlay,
select the layer and choose *Position on screen*. Drag the sample, then
choose *Finish positioning*. Tick the layer to receive live alerts.

| Group | Driver's guide |
| --- | --- |
| Timing | *Delta bar* and *Speed delta* compare your current position with your best lap in the live session. *Session info* switches between a compact view and standings. *Gap ahead* and *Gap behind* refer to the cars next to you in the standings. |
| Car | Read gear, RPM, speed, fuel percentage, estimated laps of fuel, grip and acceleration. *Grip* shows how much of each tyre's contact patch still grips. Separate lamps signal lock-up, wheelspin and sideways sliding. Several can light together. |
| Race | *Radar* covers 360° around the car. *Track traffic* and *Track map* help you find clear track. *Flags* appears during blue or yellow flags. *Pit limiter* appears in the pit lane even with the limiter off. Check the configured speed limit. |

### Track map and traffic

Under *Overlay → Race*, select a layer by name to try it with sample
data, then tick its box to show it over LFS. Both layers need InSim
positions and a recognised circuit.

- *Track map* is off by default. Move or resize it to suit your view.
  The overlay uses a plain background. Your arrow stays green.
  See the [map key](src/lfs_telemetry/data/docs/MANUAL.en.md#108-live-map-and-colours).
- *Track traffic* keeps your row in the centre with up to three cars
  ahead and three behind, ordered by distance in metres along the
  circuit. It includes lapped cars and skips cars in the pits.
  A car 12 m away can be a lap behind in the standings.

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

On Windows, stop capture and close LFS. In Studio on the game PC,
choose *Observer → Spectator → Launch LFS for spectating*. Select
`LFS.exe` the first time. Studio remembers the path. Click *…* to
change it. Studio starts LFS with the configured InSim port. Choose a
live session or multiplayer replay in LFS. Video and capture stay off.

Two options start checked. *Show pedals in LFS* uses the game's own
indicators in Cockpit and Chase. TV and Aerial hide them. *Hide chase
mirror* hides only the virtual mirror in Chase. Cockpit mirrors stay
unchanged. Studio remembers both choices. It applies the selected
options available in `cfg.txt` and restores them on exit. Untick both
to launch without reading or writing `cfg.txt`. The launcher leaves
OutGauge unchanged.
If a restore is pending, close LFS and
reopen Studio to finish it, including OutGauge restores from older builds.

You can still start LFS yourself and enable InSim in chat (`/insim 29999`
by default). With either method, enable the page in *Observer* and
click *Open in browser*. The local page offers two modes.

- **Spectator** is the default, even when you drive. It shows public
  timing. Without a live InSim capture, Studio reads InSim directly
  without recording CSVs.
- **Race engineer** adds your telemetry. Start *Capture* (overlay-only
  also works). Select *Race engineer* once Studio verifies live data
  from the human driver on this PC. This is unavailable when spectating,
  watching another driver's car, using AI or playing a replay.
  You can separately [authorise an engineer to prepare your next pit stop](src/lfs_telemetry/data/docs/MANUAL.en.md#next-stop-f12).
  They can review fuel, tyre, repair and setup instructions and send them
  to your local LFS. This permission starts off. *Last stop* shows time
  stationary, reported work and available fuel estimates even without
  permission to change F12.

Without an Internet invitation, the page returns to *Spectator* if
verification fails, the driver or session changes, you disable the page
or Studio restarts.

Access from other devices starts off. To invite someone outside your
network, use [Internet sharing](src/lfs_telemetry/data/docs/MANUAL.en.md#sharing-over-the-internet)
on the Windows game PC.

1. Enable the *Observer* page, leave *Allow access from my local network*
   off and stop any local video stream. Choose *Spectator* or, for
   verified local driver telemetry, *Race engineer*.
2. Open *Share over the Internet*. If needed, use *Get cloudflared*
   and *Choose cloudflared.exe* to select the latest stable official
   Windows build. Studio also accepts `cloudflared-windows-amd64.exe`.
3. If capture is running and InSim is connected but LFS has yet to
   identify you, tick *Invite my engineer before driving*. This also
   works when other cars are on track. A *Spectator* invitation
   never gains access to private driver telemetry.
4. Optionally tick *Include live game video* and *LFS audio*. Click
   *Create private link*. Step 1 shows elapsed time while Cloudflare
   publishes the address. DNS can take several minutes. Step 2 shows
   the private address once it is ready. Click
   *Copy private link* and send it in a private message on Discord or
   Telegram. An unpaired link expires in 10 minutes.
5. **Your guest** opens the link, clicks *Request access* and keeps the
   page open. Ask them to give you the six digits over a call or trusted chat.
6. **As host**, enter the digits in step 3 in Studio and click *Authorize*
   before the countdown ends (up to two minutes). A session cookie
   remembers that browser. No account is needed.
7. **To use a PC and phone together**, wait for the first browser to
   connect, then click *Add device* in Studio. The same link accepts a
   second browser for 10 minutes. Refresh the page if it was already
   open. Repeat steps 5 and 6 with the second browser's own code, even
   on the same IP address.
   Both modes allow two browsers, listed in approval order as *Device 1*
   and *Device 2*.

**Choose the view in Studio.** In *Observer → Spectator*, enable the page
and stop capture. When InSim confirms you are spectating or watching a
multiplayer replay, use *LFS camera* to choose a driver and *TV*, *Cockpit*,
*Chase* or *Aerial*. Opening Observer leaves the current view unchanged.
You can direct the shared video with the floating overlay closed and
both browsers read-only. Everyone sees the same LFS view. Each browser
can choose its own driver cards and *Follow on map* target.

**Guest camera control** starts off. In *Spectator*, tick *Let my guest
choose the LFS driver and camera* in the device's row in Studio. Only one
guest can control *LFS camera* at a time. Ticking the other row transfers
control. Unticking the box or losing permission hides the controls
immediately while timing and video continue. Internet guests cannot
use *Auto*, change *LFS panel*, control replays or download skins.
*Race engineer* has no camera controls.

**Between races**, your engineer stays paired through restarts and pit
visits. Private readings require a verified local driver. During a
handover only public timing remains. Controls are disabled and video
pauses. The player tries to resume an active stream when you return.

**Remote pit control** pauses on pit entry or handover in a race.
It resumes without a new code for the same authorised device when you
return to the track in the same car and race. You can revoke it while
paused. Each order needs review and confirmation. A LAN control link
covers one stop.

**To end access on one device**, click *Disconnect* in its Studio row.
The guest can also click *Disconnect* in that browser and confirm.
The last disconnection ends sharing. *Stop sharing* in Studio ends
access for everyone. Closing or reloading a tab keeps its permission.
If the same tab reloads promptly during live video, Observer tries
to reconnect with sound muted while the browser is still authorised.
Manually changing mode or network access, disabling the page in Studio,
quitting Studio or losing the tunnel ends sharing.

Cloudflare handles the page, circuit picture, timing, shared telemetry,
permitted camera choices and video negotiation. Its temporary Quick
Tunnel is for testing and has no availability guarantee.

In *Spectator* and *Race engineer*, *Watch live* targets up to
1920 × 1080 at 30 fps. Studio keeps the window's aspect ratio and
never upscales a smaller game window.
Two viewers share one Windows capture. The game PC encodes and sends
a separate direct WebRTC stream to each viewer, with optional LFS
audio. Allow upload capacity for both streams. WebRTC uses STUN to
find public addresses. The host and each viewer can see each other's public IP.
NAT restrictions or an IPv6 connection may prevent video. Timing,
the map, driver tracking and shared telemetry still work.

To use a phone **on your own network**, enable *Allow access from my
local network* and open the network address.
Studio normally uses port 8765 and can choose another free port. It
remembers the network setting. Turn sharing off when finished.

The normal link is read-only. To change drivers and views on the LFS PC,
stop capture, enable *Observer → Spectator*, tick *Allow camera control*
and click *Open local controls*. The floating overlay is optional.
Starting or stopping Internet sharing revokes existing control links.
You can reopen local controls while sharing once LFS allows camera
changes. Giving a guest the camera revokes the
local browser's control. For a trusted LAN operator, enable LAN access
and use *Copy control link*. Keep it private. Untick the permission to revoke it.
Driver cards and *Follow on map* work independently of *LFS camera*.

**[Optional local video](src/lfs_telemetry/data/docs/MANUAL.en.md#broadcast-on-the-lfs-pc)**
starts off. For a live view on Windows, leave LFS running in a window
or borderless full screen. Choose the cockpit in LFS when driving.
Sharing spectator video from Studio starts *Auto*. An engineer always
sees the driver's own LFS window and cannot redirect the game camera.

1. Enable the page in Studio's *Observer* tab. To
   [watch on a phone](src/lfs_telemetry/data/docs/MANUAL.en.md#sharing-live-video),
   enable local network access too.
2. Tick *LFS audio* if wanted. Click *Share LFS video* below the address.
   Click *Open in browser* on this PC or open the regular network address
   on the phone.
3. In a browser with WebRTC, find the player in *Overview* or use the
   monitor button in the header if you hid the spectator video.
   Enter the six-digit code from Studio
   and tap *Connect*. You have five minutes to connect one device.
   Timing works without a code. To switch devices, click *Stop video*
   in Studio and share again.

The local video code works once. If the same viewer tab reloads
within 15 seconds, Observer tries to reconnect after a brief pause,
with sound muted. A new tab needs a fresh code. Stopping video or
switching modes ends the stream and cancels recovery.

Studio starts capturing the LFS window when the viewer joins. Both
modes target up to 1920 × 1080 at 30 fps, with the same scaling as
Internet video.
If performance drops, click *Stop video* in Studio. Timing and
telemetry continue. The player starts muted. Studio captures game audio
on Windows build 20348 or later. If unavailable, video continues silently.

**Check video quality** on the receiving device, over the local network
or the Internet. In *Spectator*, click *Enlarge*. In *Race engineer*,
open *Engineer*. The player shows the received resolution and, where
supported, the approximate frame rate after a few seconds.
The source window, computer, browser, encoder and network can limit
the resolution or frame rate. The stream can fall back to lower values.

If you hear an echo, click *Mute*. The driver will still hear LFS.
Click *Unmute* to restore player audio. If LFS falls silent when
you switch windows, enable background sound in the game's sound options.

Observer crops the window frame when it recognises the game area.
The driver's Race Engineer overlay stays private. With a viewer connected
to Studio's spectator video, *LFS panel* defaults to 12 seconds of tyres
and six of damage. A manual change in LFS takes precedence. Selecting
a window in the browser alone does not start this cycle.

In *Race engineer*, the optional video is available in *Overview*,
*Driver tracking*, *Map* and *Engineer*. Open *Engineer* for a larger picture
alongside the driver's telemetry. Use *Full screen* directly from the
player in any of these views. Switching tabs keeps the same stream.
Choosing drivers for the cards or map leaves the picture unchanged.
The video stays live without added layers, filters or LFS camera controls.

In *Spectator*, start video from any timing view. *Video on other
tabs* is on by default. Click *Enlarge* in the compact player to open
*Broadcast* with its full controls. *Back* returns to the previous view
on the same stream. If you turn off *Video on other tabs*, use the
monitor button in the page header to open the expanded player.

In *Spectator*, *On camera* starts on. A strip above the game picture
shows the driver's name in their LFS colours once LFS confirms the car
in view. It works in full screen, on the LAN and over the Internet
without camera permission, and follows delayed playback. To hide it,
untick *On camera* in *Broadcast → Layers*.

The standings appear beside or below the video. If the camera controls
are open, choose *Classification* to return to the table.
Temporary alerts start off.

In *When it happens*, enable alerts separately for a new session best,
on-track battles, pit visits or key incidents. An alert can refer to
another car. These settings affect only your player. *Auto* chooses
which car to show independently. The *Actions* log stays outside the video.

In full screen, *Broadcast* keeps your active layers visible. Only an
authorised camera operator sees the camera controls.

For **local replay in a live session**, use the browser's window picker
on the LFS PC. Leave Studio's video off. In Chrome or Edge, open
`127.0.0.1` using the port shown by Studio. Optionally tick *LFS audio*,
click *Show LFS window* and select the game window. If you reload this
page, select the window again. The browser requests up to 1920 × 1080
at 30 fps in both modes. With LAN access on,
*Share video* or *Share video and audio* gives one more device a code
for the live picture. *Stop sharing* keeps the local preview. *Broadcast* offers
these spectator controls.

- **Live session.** Where supported, pause or review up to three
  minutes in memory. Jump ±10 seconds or drag the timeline. Click ↶
  beside an action to see the preceding five seconds. Only your local
  broadcast, map and standings rewind. *Live* or *Back*
  returns to live timing.
- **Multiplayer replay (MPR).** Keep the normal link to watch only.
  With *Allow camera control*, use *Open local controls* or the local
  network control link. Playback controls move the replay **in LFS**,
  including from the operator's *LFS camera* tab.

Start in *Overview* for the standings, four driver selectors and a
short summary of each selected driver. On a desktop you also see the
map and *Actions* panel. Open *Map* to enlarge them or *Driver tracking*
for full cards. Both views keep compact standings on desktop.

In *Race engineer*, *Overview* adds your summary and *Engineer* shows
your full telemetry beside the map and *Actions*. This panel shows
only your own throttle, brake, clutch and steering, even with video off.
On a phone, use one view at a time and open *Map* for *Actions*.
Switching views keeps your cards and the car you follow.
On touchscreens, supported browsers block accidental pull-to-refresh
across the Observer page.

The browser checks for updates every 100 ms (10 Hz). Positions, speed,
gear, lap clock, tyres and alerts stay live. The map reuses the fixed
background and smooths uneven position updates at up to 30 frames
per second without extra requests.

Gaps, trends, fuel strategy and the observed driver's time and speed
differences from their best lap update at splits and the finish line.
Without splits they update once a lap. Pit visits, refuelling and rival
changes update the affected readings immediately.

Observer, the *Session* video panel and the *Session info* overlay use
a purple position for the fastest race lap, pole or the best practice
lap. A thin line beside each position shows whether the driver is ahead
(green) or behind (red) their best lap at the same split. The map keeps
its own colours. See the [timing guide](src/lfs_telemetry/data/docs/MANUAL.en.md#122-following-the-session).

In races, a green interval means the gap has narrowed since the
previous timing point. A red interval means it has grown. If the capture
includes the grid, you can also see places gained or lost since the start.
In practice and qualifying, *Improving laps* shows
who is ahead of their best lap at the latest split. Qualifying also
highlights gains on provisional pole.

Scroll through [*Actions*](src/lfs_telemetry/data/docs/MANUAL.en.md#reading-actions)
below the map or video. It keeps the latest 40 public updates received by
Observer, newest first. Follow lap times, lead changes, flags, pit
stops, driver handovers, repairs, penalties, incidents, retirements
and finishes.

Open [*Driver tracking*](src/lfs_telemetry/data/docs/MANUAL.en.md#125-driver-tracking).
Choose one name for a single card or up to four different drivers in
the lists from *Driver A* to *Driver D*. Choose the empty entry to
clear a card. See speed, lap times, three-lap pace, sectors, stops
and the race gap to the car ahead. At a handover the cards, map halo
and tracking stay with the car. The name and colours update.

- Each card compares its driver with all the others selected. On A,
  `Δ B` means `A − B`, `Δ C` means `A − C` and `Δ D` means `A − D`.
- In *Race engineer*, if your car is outside the selection, turn on
  `Δ Obs` on any card to compare its driver with you. It starts off.

The standings and cards update one sector at a time.
Each pair keeps its latest comparable sector until both drivers have
updated it. Older times are dimmed. A dash means no reading is available.
Crossing the finish line briefly highlights the final sector.

To locate a driver, click or tap a standings row, map arrow, name in
*Improving laps* or the letter beside an assigned driver.
The row lights up and a white halo marks the car on the map. This
leaves the cards, map tracking and the LFS camera unchanged. Press
Esc to clear only the highlight.

Right-click a map arrow or standings row to assign a letter from
A to D or choose *Follow on map*. If the driver already has a card,
the menu offers *Clear* for that letter and disables the others.
For the car you follow it offers *Full map*. On a touchscreen use
the driver lists and *Follow on map*.

Use *Follow on map* to select a driver by position and name. The map
centres the car at a fixed zoom with north up. The crosshair in the
menu also marks the car you follow in the standings. A green dot marks
the observed driver. Choose *Full map* to return to the whole circuit.

Observer driver cards and the standings in Observer and the
*Session info* overlay show only active penalties and retirements
as alerts. The compact personal view shows only your driver's penalties.
See *Actions* for other events. In *Driver tracking*, press a letter
to jump to a card or turn on *Compact view*
to see lap and sector times for up to four drivers together.

In *Race engineer*, the *Observed driver* panel keeps showing your
telemetry independently of the cards. Gear and speed update live. The
speed difference compares the latest timing point with the same point
on your best lap.

- **Performance** shows lap times and the average of three consecutive
  timed laps without pit visits. Sector references depend on the session.
  Practice and qualifying use the driver's best lap at the start of
  each lap. Qualifying also uses P1's best lap, or P2's when leading.
  Races compare the drivers one place ahead and behind as soon as both
  cars complete the same sector on the same numbered lap.
  If `Behind · P6` shows `+0.230` in S2, the chasing driver gained
  0.230 s in that sector.
- **Car** shows the car from above with the live air temperature
  inside each tyre. A small arrow appears beside the reading for two
  seconds, orange ↑ for a rise or blue ↓ for a fall. Each wheel also
  shows the temperature change between finish line crossings. Symbols
  light up for lock-ups, wheelspin and lateral slides as they happen.
  The chassis shows the observed car's engine damage, oil pressure,
  battery and low fuel warnings when LFS reports them through OutGauge,
  including in the pits.
- In races, **Rivals** tracks the gaps to the drivers immediately ahead
  and behind in the standings and how those gaps change each lap. In
  practice and qualifying, **Best laps** compares their best times with
  the observed driver's best.
- **Strategy** shows fuel, average consumption and range. In fixed-lap
  races, drivers on the lead lap can see their estimated surplus or
  shortfall at the finish in laps and as a percentage of the tank.

Both maps use equal-sized arrows without numbers. Both Observer modes
show **A in electric blue**, **B in fuchsia**, **C in cyan** and
**D in lilac**. In *Race engineer* your car stays green even
when assigned to a card. Clicking a driver adds a
white halo without changing the arrow colour.

For the remaining drivers, *Spectator* uses gold for P1, blue-tinted
silver for P2, bronze for P3 and white for the rest. In practice and
qualifying only timed laps count towards the top three. *Race engineer*
uses relative positions and full laps of separation in races. The
overlay keeps your car green and its relative colours regardless of
the comparison cards.

In races, both Observer modes use a hollow arrow for a car at least
one full lap behind the leader, or a hollow square if its heading is
unknown. Its colour, pit marker and highlight stay the same.
A **P** marks cars in the pit lane. For flag alerts, enable the **Flags**
overlay or check the Observer header and *Actions*.

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Green light but no samples | Green confirms InSim. Check the camera view, the two UDP ports and `OutSim Opts 1ff`, then drive above 3 m/s. Close any other program using the same port or set up forwarding. |
| No wheel data or distance comparison | Check `OutSim Opts 1ff` in LFS and the packet layout expected by the capture. The basic 64-byte packet lacks wheel data, driver inputs, steering torque and lap distance. Use time for files without distance. |
| Missing laps | Check the workspace path and the search filter. Refresh with **F5**. Check that overlay-only mode was off while recording. A graph export is a report, separate from a capture. |
| Empty live view | Start capture, ensure the car is moving and check the capture log. Try the overlay with *Gear* and *Speed*. Flags and pit information depend on events in LFS. |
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
| Match Studio's lap files | Use `--per-lap --include-out-lap` to keep both partial laps, including the drive to the first finish crossing. This also waits for the car to move. Add `--no-aggregate` only if you want to omit the session file. |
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
| `--per-lap` | off | also write one CSV per lap next to the session CSV. Files are tagged with capture timestamp + car + track to avoid overwriting earlier sessions, e.g. stint_20260514-153012_FBM_BL1_lap01.csv. Laps are cut where the car crosses the finish line (the track ruler of OutSim); with --insim-host each lap also carries the time LFS gave it. |
| `--no-aggregate` | off | with --per-lap, do not write the session CSV. |
| `--include-out-lap` | off | with --per-lap, also write the pieces that are not complete laps: the run from the start of the capture to the first finish crossing (_lap00.csv) and the lap cut short when the capture stops. Implies --wait-on-track; cannot be combined with --warmup-laps or --trim-out-lap. |
| `--wait-on-track` | off | keep retrying the InSim TCP connection until LFS is up, and discard incoming samples until the car actually starts moving (>3 m/s) so the recording is aligned with race start / pit exit. Implied by --include-out-lap. |
| `--debug-insim` | off | log every InSim packet (state, lap, npl, mci...) to stderr and emit a heartbeat with current RaceContext every 5 s. |
| `--stop-file PATH` | — | path to a sentinel file, watched from the start of the command; when it appears, capture stops cleanly (used by the capture bar of Studio to stop the child process when the parent has no console). |
| `--status-events` | off | write one line of JSON per status event (connected, armed, lap written, stopped...) to standard output, for a program that supervises the capture (the capture bar of Studio). The text on standard error stays as it is. |
| `--live-file PATH` | — | path of a JSON snapshot rewritten ten times a second, from the start of the command to its end, with the race state (position, lap times, delta to the best lap, fuel, traffic, radar). Read by the Overlay and Observer tabs in Studio. |
| `--no-csv` | off | overlay-only mode: keep the live snapshot updated (requires --live-file) and write no CSV at all. Cannot be combined with the options about files (--per-lap, --no-aggregate, --include-out-lap, --trim-out-lap, --warmup-laps). |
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
Each recorded session gets its own `<stem>_<date>-<time>` subfolder
with the session file, lap files and `live.json`. If that name is taken,
Studio adds `_2`, `_3` and so on to the folder and file stem. Overlay-only mode
reuses `_overlay\live.json` without writing CSV files.

**Settings and local data.** Enter `%LOCALAPPDATA%\LFS Race Engineer`
in Windows Explorer to find your profile. Some folders appear only after
first use or when you add files.

```text
%LOCALAPPDATA%\LFS Race Engineer\
  settings.ini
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
  logs\studio.log
  logs\studio-crash.log
```

| File or directory | Purpose |
| --- | --- |
| `settings.ini` | Language, window layout, workspace, capture ports, reference laps and live preferences. |
| `cache` | Index of the captures list and computed lap data. *File → Clear Lap Cache* clears cached lap calculations. The original CSVs remain in your workspace. |
| `workbooks` | Saved views for Telemetry channels. |
| `cars.json`, `car_info` | User car data, calibration and optional copies of car exports. See [Car data](#car-data). |
| `track_overlays.json` | Image placement saved by map calibration. |
| `racing_lines`, `tracks` | Optional track tables and pictures. A local file takes precedence over the bundled one. Pictures can be PNG, JPEG, TIFF or WebP. |
| `smx`, `knw` | In Analysis a matching local path in `smx`, such as `BL1.pth` for Blackwood GP, takes priority over the bundled track edges. A local `.smx` mesh can add terrain. The theoretical line uses circuit geometry. Legacy `knw` files are optional and unused by the map. |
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
`_lap00` covers the drive to the first finish crossing. That file and
the partial lap at the end require `--include-out-lap` on the command
line. Studio requests them when recording. Choose complete flying laps
for like-for-like pace comparisons.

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
in `<workspace>\<name>_raf_laps\` and shows a progress window with a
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
| `data` | Bundled track tables and manifest, pictures, configuration examples, both user manuals and the Oxanium font. |
| `lfs_config.py`, `lfs_paths.py` | Manual connection instructions and application settings. |
| `user_dirs.py`, `app_paths.py` | User profile and package resources respectively. |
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
| `tools/full_lap_plots.py` | one lap CSV | nine PNG plots in the folder given |
| `tools/full_lap_report.py` | one lap CSV | a Markdown report and a JSON file with the range of every channel |
| `tools/synth_stint_v2.py` | a track table and a car code | synthetic laps as capture files (the two in `assets/` were made with it) |
| `tools/vulture_allowlist.py` | nothing: vulture reads it next to the sources | the names vulture would report as unused although something it cannot see uses them, each with its reason |
<!-- END scripts -->

## Development

```powershell
pip install -e ".[dev]"
python -m pytest -q --cov --cov-report=term
python -m ruff check .
python -m ruff format --check .
python -m mypy src
python -m vulture src/lfs_telemetry tools/vulture_allowlist.py --min-confidence 60
```

The default tests use Qt's off-screen platform, isolated profiles and a
stand-in for LFS. Continuous integration covers Python 3.11, 3.12 and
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

The installer script `installer/lfs-race-engineer.iss` supports English
and Spanish. It asks you to close Studio before replacing files. Choose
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

The code is licensed under [MIT](LICENSE) © 2025 F. Martinez Gamo.
The circuit images belong to the Live for Speed developers and are
outside that licence. [CREDITS.md](CREDITS.md) records third-party
material, bundled libraries and project inspirations.
