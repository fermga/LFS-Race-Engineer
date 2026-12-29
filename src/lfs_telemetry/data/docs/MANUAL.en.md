# LFS Race Engineer · User manual

Use Studio to review recorded laps, capture a session or follow a driver
live. You can keep this manual open beside the main window. Press
<kbd>Shift</kbd>+<kbd>F1</kbd> to open it and <kbd>F1</kbd> for the
channel guide. Names in bold match the controls in the app.

F. Martinez Gamo (wuu in LFS, naiqun in CESAV) created LFS Race Engineer, inspired by his experience as a member of the [CESAV](https://www.cesav.es/) community and the [BRM](https://www.cesav.es/index.php?pid=6&team=46) team.

[JaumeAC](https://www.cesav.es/index.php?pid=37&piloto=2859) (BRM) · Test driver and software tester

## Contents

| Task | Sections |
| --- | --- |
| Start | [1. Install](#1-installation-and-updates) · [2. Connect LFS](#2-connecting-to-lfs) · [3. Window and keys](#3-finding-your-way-around-studio) · [4. Select laps](#4-choosing-laps-and-setting-a-reference) |
| Compare | [5. Analysis and channels](#5-analysis-and-telemetry-channels) · [6. Dampers](#6-dampers) · [7. Sectors](#7-sectors) · [8. Stint](#8-stint) |
| Live | [9. Capture](#9-recording-a-session) · [10. Overlay](#10-the-overlay-tab) · [11. VR](#11-vr-mirror) · [12. Observer](#12-the-observer-tab) |
| On track | [Traffic and radar](#107-distinguishing-rivals-from-traffic) · [Live map and colours](#108-live-map-and-colours) · [Driver panel](#123-observed-driver-panel) · [Compare sectors](#124-comparing-sectors-live) · [Laps of the session](#126-laps-of-the-session) |
| Reference | [13. Map and elevation](#13-track-map-and-elevation) · [14. Menus and RAF](#14-menus-and-replay-import) · [15. Car data](#15-car-data) · [16. Files and backups](#16-files-and-backups) |
| Sharing | [Sharing the page](#sharing-the-page) · [Sharing live video](#sharing-live-video) · [Sharing over the Internet](#sharing-over-the-internet) · [Sharing camera control](#sharing-camera-control) · [Next stop (F12)](#next-stop-f12) · [Monitor, Director and captions](#1210-monitor-director-and-captions) · [Director](#109-director) |
| Assistant | [20. Your own assistant](#20-your-own-assistant) |
| Help | [17. Examples](#17-three-practical-workflows) · [18. Troubleshooting](#18-troubleshooting) · [19. Limits](#19-interpreting-the-results) |

## 1. Installation and updates

The installer includes the application and its dependencies. It requires
64-bit Windows 10 version 1809 or later. You can analyse saved laps with
LFS closed. For live telemetry, use LFS 0.8B or later.

1. Download the latest version with the button of the
   [website](https://fermga.github.io/LFS-Race-Engineer/). You can also get
   `lfs-race-engineer-setup-x.y.z.exe` and its `.sha256` file from the
   [project releases](https://github.com/fermga/LFS-Race-Engineer/releases),
   where the earlier versions are. A local build may include a short commit
   ID in its name. Check **Help → About** when comparing two builds with the
   same version.
2. The installer is unsigned. Check its source before opening it. In
   PowerShell, run `Get-FileHash .\file.exe -Algorithm SHA256` using the
   actual file name. Compare the result with the checksum supplied for
   that build. If the values differ, stop and obtain a fresh copy.
3. Run the installer for your account or for all users. The second option
   requires administrator rights. If you install for your account alone,
   choose the folder for your laps too. The installer shows how they are
   arranged in it. You can add a desktop shortcut and offer Studio as an
   application for opening CSV files. Opening a lap file from Explorer then
   starts Studio with that lap selected; the workspace changes only when the
   file is outside the one in use.
4. Open *LFS Race Engineer* from Start or the desktop shortcut. To look
   at existing laps, go straight to [Choosing laps](#4-choosing-laps-and-setting-a-reference). To record
   or use live data, follow [Connecting to LFS](#2-connecting-to-lfs).

Before updating, stop recording and close Studio. Run the newer installer in
the same location. When upgrading from the old stacked panels, the map and
elevation open on the right. The main window keeps its size and position,
and the capture log keeps its visibility. The installer's page for the
folder of your laps offers the one already in use.

If the installer reports other files in the folder, choose an empty
folder or the previous LFS Race Engineer installation. Uninstalling
preserves your recordings, profile, saved views and car calibrations.
See [Files and backups](#16-files-and-backups).

[Back to contents](#contents)

## 2. Connecting to LFS

For driving or race engineering, set up OutSim and OutGauge once. InSim
also needs to be active each time you start LFS. For spectator timing
alone, go directly to [InSim](#22-insim-inside-lfs). On Windows you can
also [launch LFS for spectating](#spectator-launch-on-windows).

### 2.1. OutSim and OutGauge

Stop capture and close LFS. If needed, run LFS once and close it to create
`cfg.txt`. On Studio’s menu bar, open **Configure LFS… → Driver / Engineer**.
Use different UDP ports for OutSim and OutGauge in **Capture settings…**.

On Windows with LFS on this PC, **Automatic** is selected by default.

1. Click **Choose LFS folder…** and select the folder containing `LFS.exe`
   and `cfg.txt`. Studio checks the file on request. It does not search for
   installations at startup.
2. Review the highlighted differences. Click **Apply changes** and confirm.
   Only OutSim and OutGauge settings change. Studio uses the current ports
   and blocks the write if it detects a conflict.
3. Once the settings match, click **Start LFS with InSim**. This skips
   the spectator display options and the chat command.

Before launching, use **Display mode** to keep **LFS default** or choose
**Windowed** or **Full screen**. Launching the game starts neither capture
nor sharing.

Studio remembers the checked folder in your local profile. With the same
ports you can use the start button again without rereading `cfg.txt`.
Use **Refresh** with LFS closed to check again or before undoing a change.

The changes persist. Studio keeps only the affected settings in your
local profile for one undo per installation. To revert, close LFS, select
the same folder, click **Undo** and confirm.

To edit the file yourself, select **Manual**. The manual steps appear
directly for a remote InSim host or outside Windows. Back up
`cfg.txt`, then click **Copy cfg.txt lines**. In a text editor, replace only
the OutSim and OutGauge entries, keep one line per setting and save. For
two PCs, adjust both IP addresses as described in section 2.3.
`OutSim Opts 1ff` enables wheel channels, driver inputs and lap distance.

Optional check on this PC. Copy only the OutSim and OutGauge lines
from your saved `cfg.txt` and select **Check copied lines**. Studio
compares them with the current settings for `127.0.0.1` and flags missing
or duplicate entries and different values. It does not store the text.

### 2.2. InSim, inside LFS

If you used **Start LFS with InSim** or the
[spectator launch](#spectator-launch-on-windows), InSim is already enabled.
Each time you start LFS manually, open **Configure LFS…** and select
**Copy InSim command**. In LFS press <kbd>T</kbd>, paste the command
(`/insim 29999` by default) and press Enter. The light on the capture bar
turns green when Studio connects. Keep the command out of `cfg.txt`.

To check the overlay, select **Overlay only (no CSV recording)** in
**Capture settings…**, press **● CAPTURE** and drive from the driver's
view. Turn on the gear and speed displays in **Overlay**.

### 2.3. Ports

| Service | Port | What it carries |
| --- | --- | --- |
| OutSim | 30000 (UDP) | Position, speed, acceleration and, wheel by wheel, load, slip, suspension and tyre air temperature |
| OutGauge | 30001 (UDP) | Revs, gear, fuel, lights and pedal positions |
| InSim | 29999 (TCP) | Laps, splits, positions, flags, pit stops, the other cars |

By default LFS sends to `127.0.0.1` on this computer. Saving changes
in **Capture settings…** updates the ports shown in **Configure LFS…**.
If you changed OutSim or OutGauge, repeat section 2.1 with the new lines.
For InSim, use the new command in section 2.2.

If LFS runs on another computer, set **InSim host** in **Capture settings…**
to the address of the computer running LFS. In its `cfg.txt`, set
`OutSim IP` and `OutGauge IP` to the address of the computer running Studio.

### 2.4. Verify the connection

Check InSim first, then drive a few metres with capture running. If the
gear changes but the wheel graphs stay empty, check OutSim. If motion
is present but fuel and gear are missing, check OutGauge. Stop the test
and clear **Overlay only (no CSV recording)** before recording laps.
The [capture light and counters](#9-recording-a-session) distinguish connection from recording.

[Back to contents](#contents)

## 3. Finding your way around Studio

The top bar stays visible across the application. Click **Choose laps**
on the left to open the lap list. The centre of the window changes with
the workspace you select on the bar.

| Area | What to use it for |
| --- | --- |
| **Analysis** | Review lap times in **Summary**, **Sectors** and **Stint**. Check grip in **Tyres** and driver inputs in **Brakes** and **Engine**. Study the car’s response in **Suspension**, **Dampers** and **Handling balance**. Returning here brings back your last topic. |
| **Overlay** | Choose the indicators you want over the game and adjust each layer. |
| **Observer** | Follow a driver and share the live session in a browser. |
| **Crew Chief** | Choose what Crew Chief tells you and how often. It appears when you [share captures with it](#93-capture-settings). |
| **Telemetry channels** | Select individual signals and arrange custom charts. The **Channels** panel on the left applies to the active chart. |

**Track map** and **Elevation** share the right panel. Switch between
them at its bottom edge. Drag a panel by its title to dock it elsewhere
or float it. Use **View** to show closed panels, including **Capture log**.
**View → Reset Layout** returns the panels to their default positions.

The round button with the engineer, at the bottom right, is the way in to
[your own assistant](#20-your-own-assistant), which can go over your laps
with you.

The status bar shows loading progress, the cursor position in metres or
seconds and, on the right, your workspace. Click it to see
[its folders](#44-arranging-laps-in-folders). Click the information icon
beside a metric to see how to read it. For channel definitions use
**Help → Channel guide…**.

### What the application remembers

Studio remembers the workspace, selected files still in that folder,
fixed references by car and track, custom views, capture settings and
overlay positions. The window layout is saved when you close Studio
normally. A layout update can move panels back to their default side.

### Language

Open **View → Language** and choose **English**, **Español**, **Français**,
**Deutsch**, **Italiano**, **Português**, **Русский**, **简体中文** or **Türkçe**. On first launch Studio uses the system language if supported,
otherwise English. Your choice takes effect when Studio next starts. You can
restart now or later.

Studio, the overlay, the Observer dashboard and both help windows use that
language. Guests can choose a language on the Internet access page. Once
connected, they see the dashboard in the host’s language.

### Keyboard shortcuts

| Key | Action |
| --- | --- |
| <kbd>Ctrl</kbd>+<kbd>O</kbd> | **File → Open Workspace…** |
| <kbd>Ctrl</kbd>+<kbd>L</kbd> | Open the lap list and focus the search field |
| <kbd>Space</kbd> | Toggle the current lap when the list has focus |
| <kbd>Esc</kbd> | Close the floating list |
| <kbd>F11</kbd> | **View → Full screen** · Switch between full screen and the previous window state. <kbd>Esc</kbd> also exits full screen if no menu, panel or dialog uses it. |
| <kbd>F5</kbd> | **File → Refresh Captures** |
| <kbd>Ctrl</kbd>+<kbd>Q</kbd> | **File → Quit** |
| <kbd>F1</kbd> | **Help → Channel guide…** |
| <kbd>Shift</kbd>+<kbd>F1</kbd> | **Help → User manual…** |

[Back to contents](#contents)

## 4. Choosing laps and setting a reference

### 4.1. Open a folder

Click **Choose laps** at the top left. Once you have selected files, the
button reads **Laps** and shows the count. Moving the pointer over the
button leaves the list closed. Press <kbd>Ctrl</kbd>+<kbd>L</kbd> to
start typing a filter. The map stays visible on the right.

Choose **Open folder…** in **Captures** or press
<kbd>Ctrl</kbd>+<kbd>O</kbd>. Pick the folder containing the capture
CSVs. Studio also searches its subfolders. Check the path beside the
button. Changing folders clears the filter and the previous selection.

New recordings go to this same folder, called the workspace. Studio
[arranges the laps in folders](#44-arranging-laps-in-folders) inside it. The
default is `Documents\LFS Race Engineer`. Choose a writable location outside
the game folder. You can leave the list open with **Pin**. Close the pinned
panel with × to restore the floating list. The floating list closes on a
second click, a click outside it or <kbd>Esc</kbd>. It also closes when you
move away unless you are still searching.

### 4.2. Select one lap or a stint

| Column | What it says |
| --- | --- |
| **File** | File name |
| **Lap (s)** | the lap time LFS reported or, without it, the time measured in the file. Empty for a session |
| **Type** | **Session** for the file of a whole run. **Lap** and its number for one lap. **Import** for a lap imported from LFS. **(partial)** marks a lap that is not complete and **(start)** one that began on the grid |
| **Car**, **Track** | Codes LFS uses, such as `XFG` and `BL1` |
| **Samples** | how many samples the file has |
| **Dist (m)** | Distance travelled |
| **Size (KB)** | the size of the file |
| **Folder** | Folder inside the workspace. Empty if the file is directly in it |

1. Filter by file name, car, track or folder. Use the column headings to
   sort. The first lap you pick stays first when you sort the list.
2. Click a row to analyse just that file. Tick the squares beside other
   laps to add them one at a time. Untick to remove a lap. Ctrl and
   Shift are optional.
3. For a full run, filter the list and use the button showing how many
   visible files it will select. Check for sessions, partial laps and
   standing starts. **Clear selection** clears the checks.
4. **Refresh** (<kbd>F5</kbd>) scans the folder again. Studio reloads
   selected files when their size or modification time changes. During
   a capture, newly written laps appear automatically. Older CSVs may
   take a moment to appear while Studio identifies them.

The comparison counts a separate fixed reference towards its file total.
With up to three files, results appear as they load. With four or more,
watch the status bar. The comparison charts update together once every
file has loaded or reported an error. The map may show lines earlier.
Changing the selection during loading replaces the previous request.
Check which laps are shown before exporting.

### 4.3. Compare against the same lap

The first lap you pick is the default reference **(ref)**. For example,
click lap 3, then tick lap 5. The comparison shows how lap 5 differs
from lap 3. Sorting by time keeps lap 3 as the reference.

- To keep comparing against lap 3, right-click it and choose **Use as
  the reference lap**. Choose a complete lap with a known car and
  track. A star (★) marks the fixed reference.
- Studio remembers one fixed reference per car and track. The first
  selected file determines which one applies. If the file still exists,
  Studio includes it in comparisons even when its box is clear.
- Select **Stop using it as the reference lap** from the same menu to
  go back to the first selected lap.

**Sectors** and **Stint** use the files you explicitly select.
**Dampers** compares the first two you select. Tick the reference too
if you want it included in those pages. A session file lets you inspect
the whole run. Use individual complete flying laps for the averages,
trends and theoretical best. Session files, partial laps and standing
starts do not contribute to those figures.

### 4.4. Arranging laps in folders

Studio saves each lap as soon as it ends, in the folder of its circuit, its
car and the start of its stint. For example, the laps of a stint with the
XFG at Blackwood GP go to `BL1\XFG\2026-12-26 10-15-30`. A stint begins with
the recording, and again if the session restarts or the car or the circuit
changes.

Click the workspace in the status bar, the folder icon beside the path in
**Captures** or **File → Lap folders…** to see the folders and how many
captures each one holds. Choose one and use the buttons on the right.

- **New folder…** and **Rename…** let you add folders of your own, for
  example one for a league.
- **Move the selected laps here** takes the laps ticked in the list to that
  folder. **Undo** takes them back. You can also right-click a lap and
  choose **Move to folder…**. The same menu has **Show only its folder** and
  **Open its folder**.
- **Show its laps** leaves only the laps of that folder in the list. Clear
  the filter to see them all again.
- **Open in Explorer** opens the folder in Windows to copy or delete files.
- **Change…** chooses another workspace. The laps you already have stay
  where they are.
- **Organise captures…** puts recordings from earlier versions in the folder
  of their circuit and car. It first shows what goes where, and nothing
  moves until you accept. Folders with a name of your own start unmarked. It
  also removes the folders without laps that earlier versions left, and
  leaves where they are the captures that do not say their car or circuit.

Studio never replaces a file when it moves laps. The selection and the fixed
reference follow the laps you move here. If you move them in Explorer,
select them again.

[Back to contents](#contents)

## 5. Analysis and Telemetry channels

Tick laps of the same car and track in **Captures**. Pick one of the
nine **Analysis** tabs to suit the comparison.

| Tab | What you can compare |
| --- | --- |
| **Summary** | Time gained or lost per corner, speed, pedals and steering. |
| **Sectors** | Split times across the ticked laps and their best possible combination. |
| **Stint** | Pace, consistency, fuel and changes at each wheel over a run. |
| **Tyres** | Slip, temperature and load at each wheel. |
| **Brakes** | Braking point, pedal, deceleration, lock-ups and braking force by axle. |
| **Engine** | Gears, revs, throttle, wheelspin and exit speed. |
| **Suspension** | Travel, damper speed, roll, pitch and camber. |
| **Dampers** | Distribution of shaft speeds on the first two ticked laps. |
| **Handling balance** | Slip at each axle, steering response and combined acceleration. |

In **Summary**, **Tyres**, **Brakes**, **Engine**, **Suspension** and
**Handling balance**, the first lap in the comparison (L1) is the reference.
This can be the lap you pinned with the star. With two or more laps, the
header initially shows figures for L2. Use **Lap** to pick another. All six
tabs share that choice and keep the traces of all laps. Select L1 to see its
figures without differences.

**Sectors**, **Stint** and **Dampers** use only the ticked laps. To
include a pinned reference in these three tabs, tick its box too.
Sections 6 to 8 explain how they work.

**Go to chart** takes you straight to a section. In the five technical
tabs, choose a group to put related charts together. **All charts**
restores the full list. Click ⓘ beside a figure or chart for its
explanation. Press <kbd>Esc</kbd> or click outside the box to close it.

### 5.1. Comparing a corner with the reference

In **Summary**, **Lap time** uses the valid LFS time or the time
measured from the recording if the official time is unavailable.
**Top speed** uses ground speed when available, falling back to the
speedometer. **At full throttle** and **On the brakes** are percentages
of time.

Select **Distance** and click a row in **Corner by corner**.
The numbered bands mark the corners on the map. The cursor moves to
the apex, the tightest point of the bend. Both laps use the same apex,
even if the drivers reach minimum speed at different points. Where track
geometry is unavailable, the application tries to detect the corners from
the recorded path. In that case the numbering may vary between laps.

| Column | How to read it |
| --- | --- |
| **In [km/h]**, **Lowest [km/h]**, **Out [km/h]** | Speed at each edge of the band and the lowest speed within it. Brackets give the difference to the reference in km/h. |
| **Brakes [m before]** | First brake input above 2% up to the point of minimum speed. `146 (16 m earlier)` means you braked 146 m before the apex and the reference braked 130 m before it. |
| **Full throttle [m after]** | First point at or above 98% throttle from minimum speed onwards. With `89 (19 m later)`, the reference was at full throttle 70 m after the apex. A negative value means before the apex. |
| **Past the limit [s]** | Seconds of locking, wheelspin and front or rear sliding within the band. Durations of 0.05 s or more appear here. They can overlap. |
| **Time [s]** and **Δ ref [s]** | Time through this stretch and seconds gained (−) or lost (+) to the reference. Bars to the left show gains and bars to the right show losses. |

The search for braking starts up to 250 m before the band, bounded
by the end of the previous corner. The full throttle search extends up
to 250 m beyond the band. A dash in a pedal column means no point was
detected. A comparison needs a point on both laps. **Straights** groups
the stretches between corners and **Lap** gives the total.

Switch to **Brakes** or **Engine** to inspect the same corner. Use
the arrows beside the selector to step through the corners. The charts
include up to 100 m on either side to show the approach and exit.
**Corner time** covers only the band itself. **Δ time** toggles the
cumulative gap from the start line. If you enter at +0.30 s and leave
at +0.10 s, you gained 0.20 s in the corner and are still 0.10 s behind.

**Whole lap** restores the overall figures and the full map. After a
manual zoom the figures describe the whole lap again. Numeric differences
are the selected value minus the reference. A change from 64% to 62%
is −2 percentage points (pp).

### 5.2. Braking and corner exit

In **Brakes**, start with **Pedal response**. Compare speed, brake
input and longitudinal acceleration. Negative acceleration means slowing
down. **Peak braking** gives its magnitude in g and uses the 99th
percentile to reduce the effect of spikes. **Brake applications** counts
each crossing above 2% pedal input, including braking already in progress
at the start line.

In **Bias and lockup**, find the first wheel to lock and check pedal
input at that point. **Front share of braking** gives the fraction
of braking force delivered by the front tyres. It uses the median
of samples above 30% brake input.

**Brake power** estimates the rate of energy loss at the tyres in kW.
Above 5% brake input, Studio multiplies the net longitudinal tyre force
opposing motion by the car's speed. Otherwise the chart shows zero.
Compare braking zones at similar entry speeds. This estimate cannot tell
you the temperature of the brakes.

In **Engine**, open **Gear shifts** to follow speed, revs and gear.
The cursor shows N for neutral (0) and R for reverse (−1). Passing through
neutral between gears counts as one change. **Fuel used** measures the
drop in fuel level over the lap as a percentage of the tank. A lap with a
refuel shows a dash.

**On neither pedal** measures the share of time with both throttle and
brake at 2% or less, at any speed. The `coasting` channel uses a different
rule. Both pedals must be below 5% and speed must exceed 3 m/s (10.8 km/h).
For example, at a standstill with both pedals released, only the Engine
indicator counts that time.

In **Corner exit**, compare when you first apply the throttle, when
you reach full throttle and whether a wheel spins. If you get on the
power earlier but exit more slowly, check wheelspin and minimum speed
before attributing the difference to gear choice.

### 5.3. Balance and grip at each wheel

In **Handling balance**, **Turn-in** brings steering, rotation and slip
together. Compare the measured rotation rate with the estimate from
speed and steering. When both have the same sign, the line farther
from zero shows faster rotation. Check whether adding steering produces
more rotation at a similar speed.

**Balance in corners** estimates which axle slips more. At each sample,
Studio averages the magnitude of the slip-angle tangent across the two
wheels of each axle, then subtracts the rear average from the front. This
approximates the angle difference for small slip angles. The lap value is
the median while lateral acceleration is at least 0.5 g in either direction.
Studio labels +0.5° and above as understeer, −0.5° and below as oversteer,
and the range in between as neutral. When you select a corner,
**Slip balance** uses the samples within the band. Compare that value with
the time each axle spent sliding. A median near zero can hide a change in
balance between entry and exit. **Slip angles** puts **Slip angle balance**
beside **Sideslip of the car**.

In **G-G · full lap**, each dot combines lateral acceleration on the
horizontal axis and longitudinal acceleration on the vertical axis. A circle
marks every 0.5 g, out to the largest value plotted. The diagram shows the
combinations reached over the whole lap, even with a corner selected.

In **Tyres**, two readings describe different aspects of grip.

- **At the limit** gives the percentage of time that at least 95% of
  the contact patch of any tyre is sliding (`SlipFraction` ≥ 0.95).
  This can happen without triggering a lock-up, wheelspin or slide.
- **Slip events** locates those three events at each wheel. Lock-up
  includes wheels rotating too slowly at 25 km/h or more. Wheelspin
  marks excessive rotation. Sideways sliding counts from 10.8 km/h.
  Several wheels experiencing the same event at once count once in
  that total. A wheel can spin and slide at the same time.

Compare **Grip and load** with **Heat and load** at the same point.
Temperature is the air temperature inside the tyre. **Hottest tyre**
compares the averages over the final two seconds for each wheel.
**Stint** uses the last reading for each.

### 5.4. Suspension movement

In **Suspension**, use **Travel and damping** to find sharp changes in
damper shaft speed. Positive values mean compression and negative values
mean rebound. For an isolated spike, check the travel and load on that
wheel at the same place on the map.

Each axle's travel figure comes from the wheel that moved the most.
The calculation discards the outer 0.5% at each end of the range to
reduce the effect of isolated readings. It measures suspension movement.
On its own it cannot tell you the ground clearance or confirm that
the car bottomed out.

In **Attitude and camber**, follow body roll through direction changes,
pitch under braking or acceleration and each wheel's camber relative
to the road. **Roll per g** summarises body roll per g from 0.5 g of
lateral acceleration. Selecting a corner gives the largest absolute roll
and pitch angles within it.

### 5.5. Telemetry channels and saved views

Choose **Telemetry channels** on the top bar to investigate a specific
signal. For example, to study a corner exit, compare wheel rotation with
indicated speed and ground speed on the Drivetrain tab.

A view groups tabs, charts and signals. You can reuse it with other
laps. The files you choose in **Captures** are stored separately.

The selector at the top lists two built-in views followed by your own.
Choose **Blank view** to start with one empty chart, then tick the
signals you want to compare in **Channels**.

**Standard view** organises the charts into six tabs.

| Tab | What you can compare |
| --- | --- |
| Pedals | Throttle and brake position, how quickly you move each pedal, overlap (both above 5%), coasting (both below 5% at speeds above 3 m/s) and braking while steering. **On neither pedal** in **Engine** uses a different threshold (section 5.2). |
| Contact | Longitudinal slip, slip angle and power loss at each tyre, with tyre air temperatures shown as bars. |
| Loads | Longitudinal and lateral load transfer, load distribution and front and rear suspension compression. |
| Steering | Steering angles of both front wheels, steering torque, movement and corrections. |
| Forces | Longitudinal and lateral tyre forces and the car's accelerations on the G-G diagram. |
| Drivetrain | Engine RPM, wheel rotation, indicated speed, speed over the ground and clutch use. |

**Save** stores every tab in the view, its charts and the channels on
each chart. When you start from a built-in view, choose a name for your
copy. It will appear in the same selector. A dot on the button marks
unsaved changes.

The arrow beside **Save** opens **Save as…** to make a copy under a new
name and **Delete** to remove the open view you saved. Both built-in
views remain available. If you change views or close the application
with unsaved changes, you can save them before leaving.

### 5.6. Organising tabs and charts

- Choose **Tab** under **+ Add** to create a tab. Double-click its name
  to rename it or drag the tab to move it. Right-click for **Rename tab…**
  and **Close tab**. Each view retains at least one tab.
- To add a chart to the current tab, open **+ Add** and choose **Graph**,
  **Bar** or **XY scatter**.
- Click a chart or its title. The blue outline marks the chart you
  will edit or export. Its signals appear in the **Channels** side
  panel. **Solo chart** enlarges the active chart. Press it again to
  restore the other charts without losing the zoom.
- The arrows on the title bar move a chart up or down and the cross
  removes it. Drag the line between two charts to adjust their height.
  The pencil opens **Edit chart** to change the title, type and channels.

Each chart type offers a different way to compare signals.

- A **Graph** holds up to eight channels. **Overlaid** groups compatible
  channels by scale and unit. Untick it to see each in its own row.
  **Norm.** scales each trace from 0 to 1 to compare the shapes of
  signals with different units.
- **Bar** groups bars by channel, one bar per lap. **At cursor** switches
  between the lap mean and the last sample under the cursor. The bars
  show lap means until the first cursor position arrives.
- **XY scatter** plots one channel against another. Tick X first, then
  Y. You can also search the editor and use **Assign to X** or
  **Assign to Y**. The G-G diagram on the Forces tab plots lateral
  against longitudinal acceleration.

### 5.7. Choosing channels in the side panel

Tick a box to add a signal to the active chart and untick it to remove
it. If you close the panel, reopen it with **View → Channels** while in
**Telemetry channels**.

| Group | What is in it |
| --- | --- |
| **Driver** | throttle, brake, clutch, handbrake, steering, steering torque |
| **Vehicle** | the speed on the speedometer and the true speed over the ground |
| **Engine** | revs, gear, fuel, turbo |
| **Chassis** | acceleration, velocity, rotation and attitude of the car |
| **Suspension** | travel, load, damper speed, steering angle |
| **Tyre** | slip, forces, temperature, contact with the ground |
| **Derived** | understeer, load transfer, friction use and more |
| **Track** | curvature, slope, width, distance to the reference line |
| **Aids** | dashboard lights for traction control, ABS, pit limiter, indicators |
| **Lap** | time and position on the lap |
| **Context** | car, track, weather, lap and split times |

Search by name, group, CSV identifier or unit. Search accepts several
words and ignores accents. English names work in all nine languages.
For example, `wheel_FL` finds the front left wheel signals. *Available*
shows numeric channels in the reference lap. **Selected** shows the
active chart's channels. You can combine both filters without changing
the selection or its order. Missing channels appear dimmed. Loading a
different lap keeps your chart configuration.

A preset saves the channels of a single chart. Choose **Defaults**,
**Friction circle**, **Load transfer** or a saved preset to replace the
active chart's channels. In **Actions**, use **Save…** and **Delete** to
manage presets, **Clear all** to untick every channel, or **Expand** and
**Collapse** to show or hide groups.

**Help → Channel guide…** (<kbd>F1</kbd>) explains what each channel
measures, its unit and how to read it.

### 5.8. Reading charts and synchronising the cursor

**Distance** compares the same position in metres from the finish line.
Distances from the grid to the first crossing of the line are negative.
**Time** compares seconds since the first sample in each file. Use it
to inspect a stop or a recording without track position. The map and
elevation follow the chosen axis.

- Move the cursor over a graph or play back the lap on the map. On the
  analysis pages, the nearest readings and those of the reference lap
  appear beside the chart title. For a single continuous signal you also
  see the difference when the displayed values differ.
- In **Telemetry channels**, look at the bottom of **Channels**.
  The table keeps the last position after you leave the chart. With
  three or more laps, pick which one to read beside L1 without changing
  the traces. A dash means no reading is available.
- The mouse wheel zooms along the lap. Drag to pan and double-click to
  fit the whole lap. **Reset zoom** does this for all graphs on the tab.
  In **Analysis**, the charts on a page that share the lap axis move
  together. In **Telemetry channels**, tick **Link X** to synchronise them.

The legend identifies the laps. When a row shows one signal, each lap
has its own colour. When several signals share a row, colour identifies
the signal and line style identifies the lap. Yes/no strips such as
lock-up have one lane per lap, filled where the signal is active.

The four graphs of the same quantity share a scale. In the four-wheel
view the fronts are at the top and the rears below. FL and FR stand
for front left and front right. RL and RR stand for rear left and rear
right. A pedal runs from 0 to 100%, acceleration is centred on zero
and speed starts at zero. Some axes leave isolated spikes outside the
plot to keep the rest of the lap legible. The vertical scale stays fixed
when you zoom along the lap.

With at least two comparable laps by distance, the **Δ time** strip
shows the gap to L1 in seconds. Above zero you are behind and below
zero you are ahead. When the reference has InSim splits, dotted lines
mark them. Where available, the dashed yellow line shows the cumulative
gap for the combination of the best sectors. It updates at each sector
end. The theoretical line on the map is a separate geometric estimate.

### 5.9. Exporting images and data

Wait for the laps to load and check the legend. To export the entire
lap from a zoomed graph, click **Reset zoom** before saving.

In **Analysis**, click **PNG** beside a chart to save its image or
**CSV** to save its data. Distance and time graphs export the visible
stretch. The four wheel graphs are saved together. The G-G plot includes
both coordinates of every point. The delta strip has its own buttons by
the lap legend.

In **Telemetry channels**, click the chart to export. When space is
tight, the buttons shorten to **PNG** and **CSV** and keep their menus.

- **Export PNG…** saves the active chart image. The arrow offers
  **Active chart…** and **Whole tab…**. The latter includes all charts
  on the tab, even in **Solo chart** mode, plus the delta if visible.
  The heading and legend identify the car, track, laps, times and colours.
  Distance and time charts also show the axis and range.
- **Export CSV…** saves the active chart. A line graph gives one row
  per visible sample per lap. Bars give a row per lap with the mean or
  cursor reading. An XY scatter plot saves each pair of values. Units
  are preserved even when you normalise the traces on screen.
- With **Distance**, the arrow beside **Export CSV…** lets you group
  one line graph or every line graph on a tab into 5 m intervals.
  Each row includes position, lap clock, gap to the reference and the
  mean of each channel. An event is 1 if it occurred anywhere in the
  interval. Gear is the last available reading in the interval. A blank
  cell means the samples lacked a reading for that channel. If an entire
  interval has no samples, continuous values are interpolated where
  possible, the previous gear is carried forward and events are set to 0.
  If the axes are unlinked, a whole-tab export uses the first line
  graph's range.

Lines beginning with `#` describe the contents of the CSV. Open it in
a spreadsheet or read it in Python with
`pandas.read_csv(path, comment="#")`.

Chart CSVs use display units and rounded readings. For precise analysis
or to open the lap in Studio again, keep the original [capture file](#9-recording-a-session).

[Back to contents](#contents)

## 6. Dampers

Tick one or two laps in **Captures**. The first is A, shown as filled
bars. The second is B, drawn as an outline over A. If you tick more
laps, only the first two are compared. Check their names in the legend.

Each histogram shows how often the damper shaft at that wheel moved at
different speeds. Rebound is on the left and compression, which the tab
calls **Bump**, on the right. Each bar shows the percentage of moving
samples in that speed range. Samples with no shaft movement (0 mm/s) are
excluded even when the car is moving. If they account for at least 0.05% of
either lap, their share is shown separately for that wheel. All four wheels
and both laps share a scale.

**Low-speed boundary** sets the two dashed lines. It starts at 25 mm/s
and accepts values from 5 to 100 mm/s. The middle region often reflects
body roll and pitch. Fast movements outside the lines can coincide with
bumps or kerbs. Hatched end bars show samples beyond the plotted range,
by default above 200 mm/s in either direction. They are drawn separately
to preserve the scale of the other bars.

With one lap the table gives mean speed in each direction and the shares
at low and high speed. With two laps it compares the means and high-speed
shares. The header highlights the largest high-speed change (B − A) with
the wheel, direction and difference in percentage points. Keep the same
boundary when comparing runs. To locate a fast movement on the lap,
refer to the damper speed chart in **Suspension**.

**PNG** saves the four histograms. **CSV** includes speed, boundary
and percentage of samples by wheel and lap.

[Back to contents](#contents)

## 7. Sectors

Use this tab to locate the stretch with the most time to recover.
When more than half of the ticked laps have the same number of InSim
splits, the median position of each split sets the boundary. The header
shows **InSim splits**. Otherwise the application divides the distance
into three equal parts.

- **Best sector sum** is the smallest total for a single eligible flying
  lap. Crossing times at sector boundaries are interpolated between
  samples. The sum can differ by milliseconds from the lap time shown
  in **Summary** and **Stint**.
- **Theoretical best** adds the best sectors, even from different laps.
  Each sector identifies the lap that set it.
- **Time to find** subtracts the theoretical best from the best sector
  sum. For example, 90.40 s minus 90.10 s leaves a gap of 0.30 s.

Click a column heading to sort the table. Each cell compares its time
with the best in the column, highlighted in green. The last column
shows the **Sector sum** and the last row shows the theoretical best.
Select a flying lap to see its largest loss and that sector's share
of the total time lost on that lap. If you lose 0.20 s in one sector
and 0.50 s overall, that sector accounts for 40%.

Bars group the differences in seconds by lap, with a colour per sector.
A standing start appears dimmed with outlined bars. Only complete
flying laps can set best sectors. A recording that does not cover every
sector is omitted from the table. Check the exclusion notes before
interpreting the result.

**PNG** saves the chart. **CSV** lists each lap, whether it can set best
sectors and the gap to the best time for each sector.

[Back to contents](#contents)

## 8. Stint

Tick individual lap files from one session. The application puts them
in driving order. The count includes all loaded laps. Averages and
trends exclude session files, partial laps, standing starts and laps
into and out of the pits. Notes below the figures identify excluded
laps and pit stops.

Use **Read lap** to mark a lap with a vertical line on every chart and
see its values beside each title. With at least two eligible laps of
the same car and track, you can read the gap to the best. A gap to
the previous lap requires consecutive laps in the same session.
**All laps** restores the overview.

### 8.1. Pace and fuel range

- **Mean lap** shows how many laps contributed to the average.
  **Consistency** gives their standard deviation in seconds. Smaller
  values mean steadier times. **Theoretical best** and its gap are
  calculated by sector.
- **Pace trend** estimates the change in seconds per lap by fitting
  a straight line to the times. Positive means slowing down and
  negative means getting quicker. Two laps give only one interval.
  Inspect individual laps before attributing a trend to tyre wear.
- **Fuel per lap** gives average use as a percentage of the tank.
  Refuelling laps contribute no consumption figure. **Fuel left**
  divides the last available end-of-lap fuel level from an eligible
  lap by average consumption. It turns amber below two laps and red
  below one.

Top speed and peak accelerations identify the lap that set each peak. The
longitudinal peak includes acceleration and braking in absolute terms. As in
the analysis of a lap, the two peaks use the 99th percentile to reduce the
effect of spikes.

### 8.2. Lap-by-lap charts

1. **Lap times** marks the best lap with a dashed line. Hollow points
   are excluded from the average. An arrow on the edge marks a time
   outside the scale.
2. **Fuel left at the end of the lap** gives the percentage of the
   tank remaining.
3. **Fuel used per lap** has its own scale. A refuelling lap has
   no bar.
4. **Tyre temp end-of-lap** uses the last recorded air temperature
   inside each tyre.
5. **Peak vertical load (suspension)** shows the peak for each wheel.
   A spike can coincide with a kerb strike.
6. **Friction use p95 (circle saturation)** shows the level exceeded
   by about 5% of each wheel's readings. The line at 1.0 marks the
   estimated limit.
7. **Grip index (per wheel)** is the grip each tyre kept in hand on average
   over the lap, from 0 to 100. LFS reports the share of the contact patch
   that slides, and the rest is the grip in hand, the percentage the overlay
   shows live. A tyre that works harder, or nearer its limit for longer,
   reads lower.
8. **Damper work — RMS shaft speed** shows the root mean square of
   shaft speed. Fast movements carry more weight.

The **Wheels** legend stays in view as you scroll. Charts with no data
are hidden. Use **PNG** or **CSV** on the chart you want to save. To
compare rising tyre temperature with falling pace, for example, check
fuel and slip events on those same laps.

[Back to contents](#contents)

## 9. Recording a session

The capture bar stays available while you analyse laps or follow a
driver. It reports the InSim connection separately from the sample count.

### 9.1. Start and stop

1. Check the workspace and the capture settings before leaving the
   garage. Clear **Overlay only (no CSV recording)** to keep the files.
2. Press **● CAPTURE**. You can start in a menu, in the garage or on
   track. The button briefly becomes unavailable while the recorder
   starts. The text below the light shows what it is waiting for.
3. Drive in cockpit or custom view. Use V in LFS to change camera if
   necessary. Check that the sample count increases. **Laps recorded**
   counts the complete laps written as you cross the line. The run to the
   first crossing, and a lap that **■ STOP** cuts short, are not laps: the
   counter adds “(+ out-lap)” for them.
4. Press **■ STOP** and let Studio finish writing. Check the new files
   in **Captures**. If an error appears, read it before starting again.

The button changes to **■ STOP** as soon as the process starts. Recording
samples begins when you exceed 3 m/s (10.8 km/h). An outside camera may
interrupt OutSim even if OutGauge is still active. Studio needs both to form
complete samples. Overlay-only mode hides the recording counters and saves
nothing in the workspace.

### 9.2. Connection light

Studio checks for LFS every two seconds, even with recording stopped.
It uses a separate InSim connection called `RaceEngineer UI` to request
status. The recorder establishes its own connection when you start it.

| Light | How to read it |
| --- | --- |
| Grey | Still looking for LFS or no local game detected. |
| Amber | Waiting, retrying or unable to use InSim. Check the text next to the light and the port. On another computer, Studio cannot tell whether the game is open. |
| Green | InSim is connected. The text can show the LFS version, circuit, car and camera. With **Overlay only (no CSV recording)** the light stays green during capture. |
| Red | The recorder is connected in CSV mode. Check for increasing samples to confirm that the car is sending data. |

A green light alone verifies the InSim connection. Wheel data and
dashboard values arrive separately through OutSim and OutGauge. Follow
[Connecting to LFS](#2-connecting-to-lfs) if either group is missing.

### 9.3. Capture settings

Open **Settings…** on the bar or **Configure LFS… → Capture settings…**.
Studio remembers the values for the next capture.

| Field | What to put |
| --- | --- |
| **Filename stem** | the beginning of the names of the files (`stint` unless you change it) |
| **InSim host** | `127.0.0.1` when LFS runs on this computer |
| **InSim port** | 29999 unless you used another number in `/insim` |
| **OutSim port**, **OutGauge port** | 30000 and 30001 unless you changed them in LFS |
| **Overlay only (no CSV recording)** | tick it to use the overlay without recording CSVs |

**Share with other programs** forwards incoming packets while capture
is running. Use a separate input port for each stream and send copies to
the other applications. Overlay-only mode also supports forwarding.

| Field | What it does |
| --- | --- |
| **Crew Chief** | opens Crew Chief with LFS chosen when a capture starts, and sends it a copy of OutSim |
| **SimHub** | sends a copy of OutSim to port 63393 and of OutGauge to port 63392, where SimHub listens |
| **Also send OutSim to:**, **Also send OutGauge to:** | A port (`4445`), or a host and a port for another computer (`192.168.1.20:30000`), separated by commas |

Crew Chief is a separate program with its own installer. Tick its box and start
a capture: Studio opens it with LFS chosen. If Studio does not find it on this
PC, **Get Crew Chief** downloads the installer from
[thecrewchief.org](https://thecrewchief.org/) and **Choose CrewChiefV4.exe**
lets you point to a copy you already have. While LFS runs on this PC there is
nothing to change in `cfg.txt`: the capture and Crew Chief share port 30000. An
open Crew Chief is left as it is.

If another program needs a port of the capture, or LFS runs on another PC,
Studio proposes a free port, starting at 30002 for OutSim or 30003 for
OutGauge. Save the settings. With LFS closed, repeat section 2.1 using the new
values. For example, the new line may read `OutSim Port 30002`.

Keep SimHub’s automatic LFS configuration off when using this arrangement.
Check the destinations before driving. A forwarded stream includes your
live telemetry.

#### Choosing what Crew Chief tells you

With its box ticked and the program installed, **Crew Chief** appears next to
**Observer**. There you choose whether it starts talking at once, what it tells
you, how often and in which units. Volume, voices, buttons and speech
recognition are in its own window: **Open Crew Chief** starts the program and
**Show its window** brings it to the front.

Crew Chief reads its settings when it opens. If it is closed, **Save** leaves
them ready for the next time. If it is open, the button reads **Save and restart
Crew Chief**, because Studio has to close it and open it again. Avoid it in the
middle of a race: if it restarts there, Crew Chief loses count of the laps.
While a capture runs, the tab reminds you of it above the button.

Studio changes only what you choose, in the profile Crew Chief is using. There
is one exception. Crew Chief keeps a list of the games it offers and a new
installation leaves LFS out of it, so Studio adds LFS before opening the
program.

### 9.4. Capture log

**View → Capture log** opens the messages from the capture process.
If the sample count stays at zero, check the most recent messages for
a port conflict, an unreachable address or a write error. The application
also writes [diagnostic logs](#16-files-and-backups).

### 9.5. Files and recovery

Studio saves one CSV per lap in the workspace, in the
[folder of its circuit, car and stint](#44-arranging-laps-in-folders). The
file appears when the lap ends. If recording is cut short, the lap in
progress is kept as a partial lap. If Studio closed as well, that lap
appears the next time you record. Recordings made with earlier versions also
contain a session file with the whole run.

- Individual files have the car, track and lap number in their names. Lap 00
  runs from the start of recording to the first finish-line crossing. This
  may be an out-lap or a standing start. The lap in progress when you press
  **■ STOP** is also kept. **Captures** marks these cases **(partial)** or
  **(start)** where appropriate. A name reads
  `stint_20260705-105953_XFG_BL1_lap01.csv`: when the stint began, the car,
  the track and the lap.

Studio writes as you drive and uses the lap time from LFS when available.
If the capture bar reports a write error, stop the capture, check free
space and folder permissions, then start a new recording. A `.csv.part`
file may contain only part of a lap. Leave it out of comparisons.
After an interruption, check the last lap before comparing it. If LFS
restarts during capture, Studio retries the connection. Re-enable InSim
in LFS and check that the sample count resumes.

[Back to contents](#contents)

## 10. The Overlay tab

Open **Overlay** to choose which windows appear over LFS. You can try
the controls before you go out on track.

If you are spectating, tick **Director** to
[control the LFS camera](#109-director). This separate desktop panel works
without a capture. The steps below cover the 26 driving layers.

1. Under **Layers**, select a name to read the description and try
   settings in the **Preview with sample data**. Selecting a name
   leaves the live window as it is.
2. Tick the box to show a layer. **Select all** enables the 26 driving
   layers. **Deselect all** hides the windows and unticks **Director**. Use
   **Restore selection** to recover your previous choice, even after
   restarting Studio.
3. Press **● CAPTURE** on the top bar to receive live data. To drive
   without saving laps, first tick **Overlay only (no CSV recording)**
   in **Capture settings…**.

For a simple practice layout, try **Delta lights** and **Grip**. In a race
you can add **Radar**, **Flags** and **Laps of fuel**. Studio remembers
the ticked layers, their position, size and opacity.

### 10.1. The 26 layers

**Timing**

| Layer | Reading |
| --- | --- |
| **Delta lights** | Compares your time at this point on the track with your best lap of the capture. From the middle, green lamps light up to the left while you are ahead (`−0.024 s`, 24 milliseconds) and red ones to the right while you are behind (`+0.054 s`, 54 milliseconds). |
| **Delta dial** | The same reading on a half dial with a needle. The needle is upright while you are level. It leans left, into the green, as you gain and right, into the red, as you lose. |
| **Speed delta lights** | Compares your speed at the same point. Here a gain means a higher speed, in green to the right. At a lower speed, red lamps light up to the left. The scale is ±20 km/h. |
| **Speed delta dial** | The same speed comparison on a half dial with a needle. |
| **Session info** | Session type, position, driver's lap, current, last and best lap times, delta, gaps and standings. In a fixed-lap race, `9/20` means the driver is on lap nine of twenty. The only alert in compact view is your [active penalty](#122-following-the-session), in orange between the two gaps. The expanded standings show each driver's active penalty and mark retirements with a grey cross. |
| **Gap ahead**, **Gap behind** | Rival's position, distance and gap in seconds. These favour the order in the standings. If a neighbour is missing, they can fall back to physical proximity. |
| **Pace** | Your last ten whole laps as a line. A lap is higher the faster it was, and a white dot marks the best one. In a race, the car one place ahead and the car one place behind have lines of their own, in the colours of the map. **Trend** is how much your time changes with each lap: green and negative while you get faster. |

The four delta layers need a complete lap between two finish line
crossings in the capture. A standing start does not count towards this
reference. A dash means there is no comparison yet. `+0.000` means a tie
to the millisecond. The lap you pin for file analysis is a separate
choice. Beyond the scale, all the lamps of that side are lit, the needle
waits at the end and the figure goes on. You can be faster at a corner
exit and still be behind on the lap if you lost more time under braking.

**Pace** draws whole laps only. A **P** at its foot marks a visit to the
pits, after which another line begins. The trend uses the last five laps
since your last stop, without those over 3% slower than the best of them,
and needs at least four. In practice and qualifying the layer shows just
your own laps.

Find your light blue row in the standings. In a race, compare the lap
in progress, last lap time, gap to the leader, interval to the car in
front and pit stops. Practice and qualifying compare best laps. The
[position and lap colours](#122-following-the-session) match Observer.
The seconds in the gap layers and in the race standings tell how long
ago the car in front passed the place where the one behind is now. A
steady gap therefore reads the same on a straight and in a slow corner.
If the car in front stops, the seconds fall as the other one gets near.
After a standing start, on connecting and after a jump in a replay, they
appear once the car behind reaches the place where the one in front was
at that moment. Until then, the gap layers show just the distance.

**Car**

| Layer | Reading |
| --- | --- |
| **Gear** | Forward gears in white, neutral (`N`) in light blue and reverse (`R`) in yellow. |
| **Shift lights** | Fifteen lamps in a row, as on the wheel of a single-seater, and the figure below. They light up one by one from 60 % of the configured rev limit: five green, five red and five blue, the blue ones from 84 %. At 95 %, two orange lamps at the end start to flash: change up. At the limit the fifteen turn blue. LFS does not tell the rev limit of a car, but it does light the car's own shift lamp. If it lights that lamp while not one lamp of the row is lit, the limit is too high for that car, and the row shows **Lower the rev limit in Studio** until you change it. |
| **Rev counter** | Round dial with a needle, numbered in thousands of rpm, and the exact figure below it. Yellow and red start at 84 % and 95 % of the configured rev limit, where the blue and the orange **Shift lights** come on. |
| **Speed** | Speed in km/h. A stationary car can give a valid reading of `0`. |
| **Speedometer** | Round dial with a needle, in km/h, and the exact figure below it. Past the end of the scale the needle waits there and the figure keeps rising. |
| **Pedals and steering** | The clutch, the brake and the throttle, in the order they have in the car, fill up as you press them. The steering wheel turns four times as far as the front wheels, so that you see small corrections. The figure is their real angle, with an arrow to the side they turn to. Steering needs extended OutSim (`OutSim Opts 1ff`). Without it, a dash appears and the wheel fades. |
| **Fuel %** | Fuel level beside a fuel pump, over a strip with quarter-tank marks. Yellow below 15 % and red below 5 %. |
| **Laps of fuel** | Beside the pump, your range at your recent rate of consumption. When a finish estimate is available, the margin at the flag appears below it, beside a chequered flag, and its colour is the warning. The margin disappears in the pit lane. |
| **Grip** | Four tyres seen from above, each in its place around the car. A tyre empties as it loses grip, and all of it lights up with a sign when it locks, spins or slides. Section 10.5 explains the colours and signs. |
| **Grip trend** | How that grip goes from lap to lap, as lines. Each of your last ten whole laps has the mean level of each tyre over it: a lap is higher the more grip the tyres kept in hand. The thick yellow line, with a dot at each lap, is the mean of the four tyres. The thin lines are the tyres, each in the colour its wheel has in **Analysis**, and beside the picture is the last figure of each, in per cent. **Trend** is how much the mean changes with each lap: red and negative while less grip is left. |
| **G-meter** | The dot goes the way the tyres push the car: up as you speed up, down under braking and to the side you turn to. The rings are half a g apart, or a whole one on a scale beyond 3 g. The dot is green below 0.5 g, yellow from 0.5 g and orange from 1 g. If it reaches the rim, the number still shows the total. |

**Race**

| Layer | Reading |
| --- | --- |
| **Flags** | Two pilot lamps that stay in place while the box is ticked. The blue one on the left lights up for the observed driver's blue flag. The yellow one on the right lights up when LFS flags a slow or stopped car. Both can be lit together. |
| **Pit limiter** | Stays visible while its box is ticked. An orange pilot lamp is lit while the limiter is on, and flashes until you are down to the limit. On track with the limiter off, it shows only **PIT LIMITER OFF** and the configured pit speed limit. In the pit lane or with the limiter on it also shows your speed, the difference from the limit and a warning if you are too fast. |
| **Radar** | A 360° view of the nearby cars on a round instrument. Your green arrow stays in the middle and points up. The other cars are arrows in the colours of the [map](#108-live-map-and-colours), turned the way each one faces. The lamp on a side lights up when a car enters the red ring there. |
| **Track traffic** | Your green arrow stays in the middle of a strip of road. Up to three cars ahead appear above you and up to three behind appear below, in the colours of the map. The closest sit next to you. The left column shows metres along the track. In a race, the right column shows position. |
| **Race circle** | The whole lap as a circle on a round instrument, with the finish line at the top. Every car is an arrow in the colours of the map, at the share of the lap it has covered, and they all go round clockwise. Your arrow is the largest. A car in the pit lane is smaller and inside the road. The marks across the road are the ends of the sectors, and those round the edge split the lap in twelve. |
| **Track map** | Follow the whole field on a recognised circuit using InSim positions. Each arrow points where the car faces. A marker without a direction means the heading is missing. |
| **Theoretical line** | The road turns under your car with the theoretical line on it. When the line is not under the car, a lamp lights up on the side where it is. The figures are the share of this lap and of the last one that you drove on it. See [the line under your car](#the-line-under-your-car). |

**Grip trend** draws the same whole laps as **Pace**, and a **P** at its
foot marks a visit to the pits, after which another line begins. The level
falls as the tyres give less for the same driving, and it also falls when
you ask more of them, so read it beside **Pace**. Slower laps with less
grip left point to the tyres. Faster laps with less grip left mean you are
pushing harder. The trend uses the last five laps since your last stop and
needs at least four.

When the difference is shown, it is green at least 1 km/h below the
limit, red more than 1 km/h above it and yellow in between. Respect
the actual limit even if the figure is still yellow. When the signal
is lost, the **Flags** lamps go out and every panel dims, including in VR.

### 10.2. Placing the windows

- Standings, gaps, pace and the grip trend appear on the left, the
  instruments of the car along the bottom, with the race circle above them
  in the middle, and alerts, traffic and radar on the right. The map
  opens on the right on wide screens and on the left on narrower ones.
  When first enabled, it tries the opposite side if another layer occupies
  its space. Studio keeps the positions and sizes you have already saved.
- Drag a window to move it. Drag its bottom right corner to resize it.
  The contents scale to fit.
- You can place any layer before starting a capture, **Flags** included.
  Unlock the overlay and drag the window. Until data arrive, it is dimmed
  and shows **NO DATA**.
- At the bottom of **Overlay**, tick **Lock overlays (clicks go through
  to the game)** so that clicks reach LFS. Untick it to move or resize
  the windows. LFS retains keyboard control.

If data stop arriving for about 1.5 s, the windows dim and show
**NO DATA**. Check that the capture is running and LFS is sending
telemetry.

The windows use letters drawn for this application in the style of those
LFS shows while you drive. Your three lap times in **Session info**, the
seconds in the gap layers, the laps of fuel and the figures of the
speedometer and the rev counter use the digits of a stopwatch. Characters
missing from these typefaces, such as Chinese ones, use a system font.

### 10.3. Adjusting a layer

Select the layer by name. Under **Background opacity**, move the
slider or enter a value from 0 % to 100 %. Numbers stay opaque and
gain a dark outline on a faint background. **Original size** restores
the initial size even while the layer is hidden.

| Layer | Setting | Default and adjustment range |
| --- | --- | --- |
| **Delta lights**, **Delta dial** | **Full scale (±)** | 2000 ms on each side. Adjustable from 200 to 10 000 ms. Shared by the two layers. |
| **Shift lights**, **Rev counter** | **Rev limit** | 8000 rpm. Adjustable from 2000 to 20 000 rpm. Shared by the two layers. Sets where the lamps come on and flash, where the scale of the dial ends and where its yellow and red start. |
| **Speedometer** | **Full scale** | 300 km/h. Adjustable from 100 to 500 km/h. The last value on the dial. |
| **G-meter** | **Full scale** | 2 g at the rim. Adjustable from 0.5 to 4 g. |
| **Pit limiter** | **Speed limit** | 80 km/h. Adjustable from 20 to 200 km/h. Match it to the session limit. This setting only changes the display. |
| **Radar** | **Scale** | 30 m. Adjustable from 5 to 200 m. |
| **Radar** | **Red**, **Yellow**, **White** | Rings at 2, 5 and 12 m. Their ranges are 0.5 to 50 m, 1 to 80 m and 2 to 200 m respectively. Keep the distances in increasing order. |
| **Session info** | **Compact layout** | Hides the standings and keeps the driver's data and the leader's name. You can also double-click the unlocked window to switch layouts. |
| **Track map** | **Theoretical line** | Off. Tick it to draw the theoretical line of the circuit on the map. |

The dials, the radar and the limiter lamp in the **Driver** view of
Observer follow these same settings.

### 10.4. LFS in full screen

Select **Display and VR** below the list of layers. Under **Display
compatibility**, **Borderless window mode** keeps the overlay above
other windows. It is enabled by default.

In exclusive full screen, Windows prevents these windows from appearing over
the game. Run LFS in a window or, with LFS closed, set
`Full screen window 1` in its `cfg.txt`. This desktop limitation does not
affect the VR headset. **Configure LFS…** does it for you with
**Display mode** set to **Windowed**.

### 10.5. Reading grip at each wheel

The four tyres are seen from above, each in its place around the car. The
top pair is the front (`FL` and `FR`) and the bottom pair the rear (`RL`
and `RR`). Left and right match the sides of the car. A tyre is as full as
the share of its contact patch that still grips the road, based on the
fraction LFS reports as sliding. The level is smoothed for readability. An
empty tyre can still produce considerable force.

The colour follows the level. It is green at 31–100%, yellow at 16–30%,
orange at 1–15% and red at 0%. A grey, empty tyre is unloaded or has no
reading. When a tyre locks, spins or slides, all of it lights up in the
colour of its sign.

| Sign and colour | Meaning |
| --- | --- |
| Padlock on dark red | Lock-up. The wheel is turning too slowly for the car's speed. |
| Circular arrow on white | Wheelspin. The wheel is turning too fast. |
| Two-way arrow on light blue | Lateral slip. The wheel is moving sideways relative to its heading. |

If a tyre does several things at once, its signs share it. They stay lit
for at least half a second to make short events easier to see, and the
outline keeps the colour of the level. Yellow alone can be normal in a
well-driven corner. If you see **no wheel telemetry**, check the OutSim
settings in section 2.

### 10.6. Estimating fuel at the finish

Range divides the fuel on board by the average consumption over up to
three recent complete laps. It takes at least one full lap between two
finish crossings with valid readings. Laps with refuelling, sudden level
changes or missing readings are excluded. When only range is shown,
yellow warns below two laps and red below one.

In a fixed-lap race, the figure beside the chequered flag estimates the
surplus or shortfall at that rate of consumption. It uses the fuel at
the last finish crossing, so the margin can hold steady as the range
falls. A margin of `+0.9` means nearly a lap to spare. Zero to less than
half a lap appears in yellow and a shortfall such as `−0.4` in red. The
margin disappears once you are a lap down, have finished or lack
reliable data.

### 10.7. Distinguishing rivals from traffic

Use **Radar** to check the space beside you. The instrument has a red lamp
on each side. It lights up when a car on that side enters the red ring,
which is measured to its bodywork. With a car inside the ring straight
ahead or behind, both light up. The yellow and white rings are just a
guide to distances.

The figure on the glass is the distance to the edge. As another car draws
near, the radar zooms in twice. With the default settings the range goes
from 30 to 15 and then 10 m. When a rival tracked by the gap layers is
beyond the edge, a small arrow above or below the glass shows how far
ahead or behind it is.

Use **Track traffic** to look for a clear stretch of road. It orders cars
by distance along the circuit, even across the finish line. The strip of
road is not to scale: the next car is always one row away. Lapped cars
count and cars in the pits are excluded. For example, a lapped car can be
12 m away while your rival for position is several seconds away. Both
readings can be correct. This layer needs a recognised track and InSim
position data. **Partial data** warns of missing or approximate positions.
When you enter the pit lane, **IN THE PITS** replaces the list.

Use **Race circle** to judge a pit stop. It shows the whole lap at a
glance: the finish line is at the top and the cars go round clockwise, so
the car ahead of you on the road is the next arrow clockwise. The layer
works nothing out. If a stop costs you a quarter of a lap, look a quarter
of the circle behind your arrow: the cars there are the ones you would
rejoin among. A car in the pit lane is drawn inside the road, level with
the place where it is. The circle shows distance along the lap, not time,
so the cars bunch up in the slow parts. This layer needs a recognised
track that closes on itself and InSim position data. Without them the
glass says what is missing.

### 10.8. Live map and colours

In **Overlay**, find **Race** and select **Track map** to see the key
and try the layer with sample data. Tick its box to show it over LFS.
It is off by default. It works in practice, qualifying and races,
independently of the Observer page. To see the lines from recorded
laps, open the [analysis map](#131-track-map).

LFS sends these positions about ten times per second. The overlay carries
each arrow on from its latest position, at the speed of the car and in its
turn, so that it moves smoothly. Observer moves the arrows between the
positions it has received.

The layer shows the whole circuit until you bring it closer:

1. Click the magnifier in the lower left corner of the layer over LFS.
2. Turn the mouse wheel or use − and +. The closer map follows the observed
   car and stays north up, and its caption shows how many metres it spans.
3. The frame button or a double click brings the whole circuit back.
4. Click the magnifier again when you finish. Until then the buttons stay in
   view; after that, the wheel and stray clicks change nothing.

Studio remembers the zoom. While the overlays are locked, the layer ignores
the mouse.

To see the theoretical line on the road, select **Track map** in the list
of layers and tick **Theoretical line**. It is the same line as on the
Analysis map: the smoothest way round that keeps the whole car on the
road. It does not account for your car or the driver. A closer map shows
where it runs inside the road.

All maps use short lines across the road without text beside them.
The finish is white, with a white arrow beside it showing the direction
of travel. All splits are light grey. On the two live maps, split marks require
standard timing and valid nodes that match the bundled circuit layout.
The marker sits on the track node, which can be a few metres from the
exact timing line. Sector times come directly from LFS.

On the overlay, the circuit stays fixed as each arrow turns. A square
means the heading is missing. Every car is the same arrow in all the
layers and in Observer, and only its colour changes. The observed car is
always bright green. A **P** marks cars in the pit lane. Setting a faster
time leaves the map colours unchanged. Enable the separate **Flags** layer
for blue and yellow flag alerts.

For the other cars in a race, ahead and behind refer to places in
the standings. All drivers use the same colours, including AI drivers.
Changing your in-game colours leaves this palette unchanged.

| Other car | Ahead of you | Behind you |
| --- | --- | --- |
| Less than one lap apart | Dark green | Red |
| One full lap or more apart | Pale yellow | Pink |

The gap in laps is measured along the track, not read from the lap counters.
Two cars crossing the line a second apart on the same lap remain less than a
lap apart even while their lap counters differ. In practice and qualifying,
or if the race order is unknown, other cars use a neutral colour.

Strong colours are direct rivals and pale colours are a full lap away.
The colours also differ in lightness, which keeps them apart for
drivers who confuse red and green.

In a race, the first three places are gold, silver and bronze instead,
whatever the gap in laps. Your own car is the exception: it stays green
on the podium.

The overlay keeps a plain background even when you enable the aerial
picture in Analysis or Observer. The layer needs a recognised circuit
and InSim positions. If the track
outline is missing, [Observer](#122-following-the-session) can still
show the relative positions of cars on a blank background.

#### The line under your car

With **Theoretical line** you can follow the line without looking for
yourself on the map. Your car stays still while the road comes towards it
and turns, with the line of the Analysis map on it. The layer needs a
recognised circuit and InSim positions.

- When the line is not under your car, a lamp lights up on the side where
  it is. Move towards the lamp to get back to it.
- The large figure is the share of this lap that you drove on the line.
  The smaller one below is that of the last lap. LFS does not say how wide
  each car is, so the count takes 1.8 m for all of them.
- The chequered band is the finish. The light grey lines mark the end of
  each sector, as on the maps.
- The pit lane appears beside the road, in a darker grey, on the 83
  layouts with a known pit route. While you are in it, the lamp stays off
  and the distance does not count.
- Click the magnifier to see more or less of the road ahead. The mouse
  wheel and the − and + buttons then work as on the map, and Studio
  remembers the distance.

### 10.9. Director

On the same PC as Studio, join a live LFS session as a spectator or open a
multiplayer replay (`.mpr`) in LFS.
[Enable local InSim](#22-insim-inside-lfs) (`127.0.0.1`), stop any capture
and tick **Director** in **Overlay**. Studio connects directly to LFS
without reading game files or opening a browser. Drag the panel by its
heading. It remains clickable when driving layers are locked.

If camera controls are unavailable, check that you are spectating or
playing a multiplayer replay. Exit free view (Shift+U), close in-game
dialogs, resume the session and wait for InSim to confirm the drivers.

On the [Observer page](#121-opening-the-page), the driver cards and
**Follow on map** work independently of **Director**. Choose the same driver
or different drivers. To share control of the LFS camera, use the
[LAN operator link](#sharing-camera-control) or grant
[guest camera permission](#sharing-over-the-internet) in Studio.

#### Views and shots

- The floating panel starts in **TV** by default. Switch between
  **TV**, **Cockpit**, **Chase** and **Aerial** without changing drivers.
  Studio keeps your chosen view when you switch drivers.
- Under the views of LFS, **Shots** has three of Studio's own that travel
  with the car. **Front** looks back at it from ahead, with whoever follows
  in the picture. **Side** rides beside it. **Low** follows it close to the
  ground. They use the free view of LFS, which Studio places again with
  every position of the car, ten times a second: nothing is drawn over the
  picture. A view of LFS ends the shot. ESC inside the game does not: LFS
  ignores that key while its camera is being moved. **Auto** keeps the shot
  when it moves to another driver. LFS keeps the field of view of the last
  shot for its own free view (SHIFT+U).
- The fourth of the row, **Trackside**, does not travel: it is a set of
  cameras that stand beside the road, some six metres up. Each turns with
  the car and closes its lens as the car goes away, and the next one takes
  over along the lap. Studio works their places out from the road of the
  circuit, about one every 275 m and on the outside of the bends, so there
  are none on an open configuration. It cannot know what stands beside the
  road: now and then a fence, a wall or a tree is in front of a camera.
  While one of them is on air, **Skip this camera** does without it on that
  circuit from then on, and its neighbours cover its stretch; **Use all
  again** brings back those you skipped. Studio remembers them for each
  circuit.

#### LFS panel

- **LFS panel** changes the picture for everyone. **Tyres** holds F9
  and **Damage** holds F10. **Cycle** shows tyres for 12 seconds and
  damage for 6 seconds. **Off** closes these panels. Changing panels
  keeps **Auto** and the current driver. The pedal display is a
  separate setting you choose before starting LFS.

#### Choosing the driver

- Choose a driver or click **Leader**. Use ↑ **Driver ahead** or
  ↓ **Driver behind** to move one available place in the standings
  while keeping the view. These buttons follow the running order,
  even when a different car is physically closer on track.
- **On camera** marks the driver confirmed by LFS. **Waiting for LFS**
  means a manual change is pending. If LFS does not confirm it, the
  panel tells you.

#### Alerts

- The panel lists every active alert in driver position order.
  Scroll for more alerts if needed. Click **Watch** to switch to
  the driver involved. Light blue marks a battle and takes you to the
  chasing driver. Coral alerts identify contact with a car, wall or
  object and show impact intensity when LFS reports closing speed.
  Orange marks pit visits and yellow marks track alerts. Pit alerts
  last up to six seconds, light contacts up to three and other
  incidents and track alerts up to five. They clear earlier if the
  situation ends.
- In practice and qualifying, an alert shows when a driver is beating
  their personal best at the latest split. Qualifying also compares
  that split with provisional pole pace.

#### Auto

- **Auto** starts when you open this panel or share spectator video from
  Studio. Opening timing alone leaves the camera unchanged. Auto keeps your
  chosen view and adapts each shot to the action. It favours the start, the
  finish, close groups and drivers closing a gap. It can hold the shot
  briefly after a pass. In practice it follows drivers on course for a
  personal best. In qualifying it favours potential pole laps, especially in
  the final sector. Strong impacts take priority. For light contacts, click
  **Watch**. In quieter spells Auto may switch between drivers on track.
  Changing the driver or view manually turns off **Auto**. A race that is
  started again leaves **Auto** on.
- Auto says under the alerts why it shows the car on air: a battle, a lap
  that improves, a contact, the leader. While a battle goes on, Auto shows
  it in turns of six seconds from the view you chose and from another one:
  first the **Low** shot of the car behind, with its rival ahead in the
  picture, then its cockpit. The start of a race is seen with the **Front**
  shot of the leader, with the field behind it. When the battle or the start
  is over, Auto returns to your view. If the view you chose is one of the
  shots, Auto keeps it.

#### Replays and skins

In a multiplayer replay, Observer shows *Replay* or *Paused*.
Pausing keeps car positions on the map and stops **Auto**. Rewinding
clears timing references and selections. Select drivers again as
Studio rebuilds timing from that point.

To request missing skins, pause the replay in LFS and click **Skins…**
on the desktop panel. On confirmation, LFS returns to the entry screen
and reloads the same replay at the pause point. Timing and selections
may reset. Check your LFS settings before confirming.
High-resolution skins may cost LFS credits. LFS can acknowledge the
request even if the skins are unavailable.

[Back to contents](#contents)

## 11. VR mirror

On Windows, connect your headset, start SteamVR and tick
**Overlay → Display and VR → Mirror in SteamVR**. The Windows installer
includes OpenVR. If you run Studio from source, install the `vr` extra.
Visible panels appear in the headset. Unticking a layer hides it in
both places.

### 11.1. Aligning the panels with your seat

Studio starts from the seated origin in SteamVR. To adjust all panels
together while mirroring, click **Anchor here (3 s)**. You have three
seconds to settle into your driving position and look straight ahead
with your head level. Click again during the countdown to cancel.

When the countdown ends, Studio reads your headset's position and
horizontal heading once in SteamVR's standing space. This reference
stays fixed until you turn mirroring off or set a new anchor. The panels
stay in place as you turn your head. They have no link to the virtual
dashboard in LFS. Repeat the alignment after recentring your view or
changing cockpits.

### 11.2. Positioning a layer

Select a layer from the list in **Display and VR** or use
**Position in VR…** on the layer itself. Drag the marker in the diagram
or use the controls for precise adjustments.

- **Distance** sets the straight-line distance from your eyes at the
  reference position to the panel centre, from 40 to 400 cm. Leaning
  forward or back changes your actual distance to the panel.
- **Horizontal** ranges from −75° to +75°. Positive values move the
  panel right.
- **Vertical** ranges from −60° to +60°. Positive values move it up.
- **Width** sets the panel width from 5 to 120 cm.

Studio saves each layer automatically, even with SteamVR closed.
**Reset layer** restores only that layer's VR position and width.
The desktop layout stays separate. VR backgrounds use 90 % opacity
regardless of your monitor setting.

### 11.3. Checking the connection

- The text below the checkbox shows the connection status, which
  headset is connected and whether SteamVR is showing LFS.
- If headset tracking fails during alignment, Studio keeps the previous
  reference. Try again once tracking resumes.
- If SteamVR is unavailable, the box unticks itself and a message
  explains why. If you close SteamVR, tick the box again after
  restarting it.

If the headset shows **NO DATA**, check that a capture is running and
receiving data from LFS.

[Back to contents](#contents)

## 12. The Observer tab

Use **Observer** to follow practice, qualifying or a race from a browser.
Each browser has its own driver cards and map. Everyone watching the
stream sees the same LFS camera.

| Task | Where to start | What you need |
| --- | --- | --- |
| Follow a live session or multiplayer replay | [Spectator](#spectator) | InSim. No capture, video or code is required for public timing on this PC. |
| See the local driver’s telemetry | [Race engineer](#race-engineer) | Start capture on the driver’s PC. The driver must be at the wheel in a live session. Overlay-only mode works. |
| Watch from a phone on the same network | [Sharing the page](#sharing-the-page) · [Sharing live video](#sharing-live-video) | Open the LAN address on the phone. For video, enter the code shown in Studio in the phone’s player. It lasts five minutes. |
| Invite a guest outside your network | [Sharing over the Internet](#sharing-over-the-internet) | The guest requests access in their browser. The host enters the guest’s code in Studio within two minutes. Authorize each browser separately. |
| Choose the shot everyone sees | [Sharing camera control](#sharing-camera-control) | This PC has permission when you click **Open in browser** in **Spectator**. Other devices need yours. Choosing a driver on the map only changes your map. |
| Prepare a stop | [Next stop (F12)](#next-stop-f12) | The driver grants permission separately. Review the order before sending it. The driver decides when to pit. |
| Broadcast a race with its graphics | [Monitor, Director and captions](#1210-monitor-director-and-captions) | **Spectator** mode and the video of the game. |
| Go through the laps of your driver | [Laps of the session](#126-laps-of-the-session) | **Race engineer** mode. Over the Internet, the driver's permission. |

The normal LAN link is read-only. Internet guests start with read-only
access. Video is optional in either mode.

### 12.1. Opening the page

In Studio, **Viewing mode** shows what you need to enable **Race engineer**.
Under **Browser access**, use **Local permissions** for camera control in
**Spectator** or pit instructions in **Race engineer**. For Internet guests,
grant permissions separately for each device. You can tick the first guest's
permission before you create the link. Studio remembers
**Enable observer page** after a restart.

#### Spectator launch on Windows

1. Stop capture and close LFS. In **Configure LFS… → Capture settings…**, set
   **InSim host** to this PC (`127.0.0.1`).
2. On the game PC, select **Observer** → **Spectator** in Studio. At the bottom
   of the tab, review both **LFS launch options** and click
   **Launch LFS for spectating**. Select the local `LFS.exe` the first time.
   Studio remembers the path. To change it later, click **Choose LFS.exe**. The
   browser has no launch control.
3. Studio starts LFS with the InSim port from **Capture settings…**
   (for example `/insim=29999`). You can skip the chat command. In LFS,
   join a session as a spectator or open a multiplayer replay. You
   choose the session. Capture and video remain separate controls.

Timing needs only InSim. You can spectate without configuring OutSim
or OutGauge.

Both boxes start checked. Studio remembers each choice.

- **Show pedals in LFS** enables the native indicators in `Screen Flags`.
  In a multiplayer replay, they appear in Cockpit and Chase views.
  TV and Aerial views hide them.
- **Hide chase mirror** hides only the virtual mirror in Chase
  (`Mirror Follow`). Cockpit mirrors stay unchanged.

Untick both to launch without reading or writing `cfg.txt`. The launcher
applies a selected option only when a single valid entry needs changing.
It never creates a missing file. When LFS closes, the launcher restores
only the settings it changed, even if you exit Studio first. Your other
changes are kept.

If restoration is interrupted, close LFS and reopen Studio. Recovery can
also complete a pending `OutGauge Mode` restore from an earlier version
only if the value is still 2. Recovery never starts LFS. Once it
finishes, click the launch button again.

#### Spectator

1. Use the [spectator launch](#spectator-launch-on-windows) or open
   LFS yourself and [enable InSim](#22-insim-inside-lfs). Join a
   session or open a multiplayer replay on this computer.
2. In Studio's **Observer** tab, tick **Enable observer page** or click
   **Spectator**. The page starts with public data only, even if you
   are driving. A spectator invitation only shares public timing data.
3. When the page is **Available**, click **Open in browser**. You can follow
   the standings, map, splits and **Actions**. With capture stopped, the
   page opens with **Director** ready, so you can also choose the camera.
   Right-click a driver to [follow them on a card](#125-driver-tracking).

Studio uses the public data from a live InSim capture when available.
Otherwise it connects directly through InSim without recording CSVs.
The car under the LFS camera appears as a regular car.
Changing cameras leaves the cards and the map target unchanged.
If you join mid-race the grid may be unknown. Pace and history build as
Studio receives laps and events.

#### Race engineer

1. To share your telemetry, [configure OutSim and OutGauge](#21-outsim-and-outgauge).
   Drive in a live session on this PC and press **● CAPTURE**.
   **Overlay only (no CSV recording)** works too.
2. In **Observer**, select **Race engineer** once Studio verifies the
   capture is receiving data from the local human driver. This option
   is unavailable for spectators, AI cars, replays or when the LFS
   camera follows a remote driver.
3. Open **Driver** in the browser to see the driver's telemetry
   alongside the [optional video](#broadcast-on-the-lfs-pc). The video
   starts off. You can [share it with one other device](#sharing-live-video).

Select **Spectator** to stop sharing your telemetry without stopping
the capture. Without an Internet invitation, Studio returns to
**Spectator** if it loses verified data, the driver or session changes,
you disable the page or you restart Studio. Select **Race engineer**
again to resume sharing. To keep your engineer connected between races,
use [Sharing over the Internet](#sharing-over-the-internet).

### 12.2. Following the session

**Available** means the page can open. In spectator mode, **Waiting for
InSim** means Studio is trying to connect. **InSim connected** means
Studio is waiting for drivers on track. With a capture, **Waiting for
the session…** means the session data have yet to arrive.
If the signal is lost, **Data paused** indicates that the browser keeps
the latest standings visible and hides live alerts until updates resume.
Loss of driver verification clears private readings for a remote
engineer. During a handover public timing remains available.

Those words are in the tab of Studio. The page has its own, in the header:
**live**, **Replay**, **Paused**, **Delayed** while you look back in the
video of **Monitor**, **Driver swap · Public timing** during a handover and
**Waiting for the session…** until the first data arrive. After four seconds
without an answer from Studio it says **No signal from the application**.

The browser checks for updates every 100 ms (10 Hz). Race order, position
changes, race gaps (to a tenth of a second), speed, gear, driver inputs,
the comparison with the best lap, lap clock, tyre temperatures, flags and
alerts stay live. The maps and the instruments of **Driver** move
smoothly between updates, usually at 60 pictures a second, even when those
arrive unevenly. What you see is a fraction of a second old. This adds no
requests to Studio.

Trends, fuel and the difference in **Performance** appear when first
available. They then hold until the next split or finish line for that
car. On tracks without splits they update once a lap. A rival or status
change, a pit visit or refuelling refreshes the affected readings
immediately.

In the tab, **Position** shows the observed driver's place in the field
and, in a race, the gap to the leader. **Lap** distinguishes the
driver's lap from the leader's and shows if the driver is in the pits
or has finished. **Last lap** compares with the driver's personal best.
**Best lap** compares with the fastest lap of the session.

**Session** is the same page for everybody. **Race engineer** adds two
views, **Driver** and **Laps**. Changing views keeps your selection and the
car you follow on the map.

| View | What you can do |
| --- | --- |
| **Session** | Follow the standings, the drivers you mark, the video, the map and **Actions** on a single page. It is the same in both modes. |
| **Driver** | Only in **Race engineer**. Follow [your telemetry](#123-observed-driver-panel) in detail, with the cars around you and the drivers you track. On desktop the map and **Actions** are alongside. |
| **Laps** | Only in **Race engineer**. Go over [the laps of the session](#126-laps-of-the-session) as each one ends and compare two of them on the map, on the charts and corner by corner. |
| **Map** | Only on phones and other narrow screens, which show one thing at a time. It holds the circuit and the [Actions](#reading-actions) panel. |

The four-corner button in the header puts the entire Observer in full
screen. Press again to exit. This button appears when the browser
supports full screen for a page. The player's button expands just the video.

In **Session**, the [cards](#125-driver-tracking) of the drivers you mark
appear below the standings. On desktop, **Enlarge** in the map header gives
the circuit most of the page and **Back** restores the previous view. When
**Classification** is narrow, use the columns button to reveal all timing
columns. Scroll sideways with the names in place and press the button again
for the compact view.

On a phone, focus on one task per view. Open **Map** for the circuit
and **Actions**, then return to **Session** for the standings.

| In the browser | What it shows |
| --- | --- |
| Header | Track, session type, leader's lap and progress when the total is known, fastest lap and driver. The yellow pilot lamp lights up when LFS flags a slow or stopped car, with the names of the drivers involved beside it. The chequered flag appears once the race is won. It also carries the image of Studio's menu bar ([Personalization](#143-personalization)). |
| **Classification** | In a race, cars are listed by position with the gap to the leader, interval to the car in front, lap times and pit stops. Practice and qualifying list cars by best lap. |
| **Observed driver** | Position, lap, gaps and the [instruments](#123-observed-driver-panel) of the car. The two half dials compare the driver with their best lap of the capture at the same point. |
| **Track** | Unnumbered arrows show each car's heading. A **P** marks cars in the pit lane. A key beside the map names each colour in use. |

#### Reading the map

- In both modes, a selected driver's arrow matches the card colour.
  A is electric blue, B fuchsia, C cyan and D lilac. In **Race engineer**
  a card never colours your own car. Clear a card to restore the
  driver's usual colour. Assignments leave the overlay map unchanged.
- For the remaining drivers, the first three places of a race are gold,
  silver and bronze in both modes. In **Race engineer** your own car stays
  green on the podium. **Spectator** paints the rest white. In practice and
  qualifying it ranks the top three among drivers with a timed lap.
  **Race engineer** uses the [overlay's colours](#108-live-map-and-colours)
  for the rest.
- In races, both Observer modes use the same gap as the standings.
  A car at least one full lap behind the leader has a hollow arrow,
  or a hollow square if its heading is missing. The marker keeps its
  colour, pit lane **P** and any white halo.
- A grey guide shows the pit route on 83 layouts, including 16 with
  two separate paths. Its endpoints do not mark the speed limit zone.
  **P** appears beside the car from pit entry to exit,
  including a drive-through. A jump to the garage removes the car until it
  returns. A small square means heading is unavailable.

#### Reading the standings

- A purple position marks the fastest race lap, pole or the best practice
  lap, even when the best time is hidden. In a qualifying tie, only the
  first driver in the standings takes pole. The last lap is purple for the
  session record, green for a personal best and red for a slower lap. The
  standings, driver cards and the **Session info** desktop overlay share
  these colours.
- A thin line beside the position compares elapsed time up to the latest
  split with the same point on the driver's best completed lap. Green
  means ahead and red means behind. Without a comparable split or when
  the times match, there is no line.
- In Observer's race standings, the colour of a gap to the leader or
  interval to the car ahead compares the last two official timing lines.
  Green means it has shrunk and red that it has grown. This requires the
  same opponent at both lines.
- In the standings, a green arrow shows a gain in position and a red
  one a loss. They remain visible for about 12 s. In a race, a signed
  number beside the position shows the net change since the start.
  For instance, P5 with `+3` means the driver started eighth. This needs
  a complete starting grid captured before the cars moved.
- **Classification**, the A–D cards and the **Driver** header show the
  same alerts. You will only see active penalties and a grey cross for
  retirement. In the standings, the A–D labels and map tracking indicator
  identify the cars you picked. **Pits** shows the number of stops.
- `DT` means a drive-through, `SG` a stop-go, and `+30 s` or `+45 s`
  a time penalty. The label disappears when LFS clears the penalty.
  Studio keeps the order reported by LFS without applying the penalty itself.
- See [Actions](#reading-actions) for flags, pit entries and exits, repairs,
  incidents and handovers. The car diagram in **Driver** shows your
  [dashboard lights](#123-observed-driver-panel).
- The [sector times](#124-comparing-sectors-live) update at each InSim split
  and at the finish line. Purple marks the session's best sector. Green
  means a personal best or a faster sector than on the driver's best lap.
  Red means a slower sector than on that lap. Colours are provisional until
  the lap ends. Previous sectors stay dim until replaced. Two split lines
  give three sectors. Without split lines the table omits those columns, as
  it does on narrow screens. Mark a driver to see their sectors on a card.

#### Finding action in the field

- In races, look for small gaps in **Classification**. The colour of
  **Interval** shows whether the chasing driver is gaining or losing time.
  In **Spectator** mode, the [Director panel](#109-director) also lists the
  battles. Two drivers in consecutive places count as a battle once they
  stay within a second of each other for at least two seconds.
- In practice and qualifying, **Improving laps** compares elapsed time
  through the latest split with the same point on the driver's best
  completed lap. Qualifying gives priority to drivers ahead of the
  provisional pole lap at that split. The strip above the standings
  shows up to three drivers. Click the heading to collapse the strip.

#### Reading actions

Scroll through **Actions** below the map or the video in
[Monitor](#monitor). Each line shows one confirmed public event received by
Observer. The newest appears at the top. Studio keeps up to 40 entries in
memory. The browser fetches changes when the map is visible or the broadcast
needs the event log. Enable **Highlights only** to hide splits and ordinary
lap times while keeping personal bests, session records and alerts visible.

Observer and the session, traffic and camera overlays show the name
colours and symbols supplied by LFS. Each action keeps the name used
at the time, even if the driver later changes it or disconnects.
Name colours have no effect on map markers.

- Look for personal bests, the fastest race or practice lap and
  provisional pole in qualifying. All three session types show splits
  and timed laps. Races also show changes of leader, retirements
  and finishes. A finishing position is provisional and appears only
  when the order is clear.
- Follow pit entry and exit, stop number and repairs in progress or
  completed. Repair entries list affected areas when known.
- A confirmed handover shows the outgoing and incoming drivers and
  the lap when known. A name change alone never counts as a handover.
- Incidents include cars off course, wall contacts, car contacts
  and object hits. For car and object impacts, the log can show intensity
  and closing speed in km/h. Impacts are light below 5 km/h, moderate
  from 5 to under 20 km/h and strong from 20 km/h. Closing speed does
  not measure damage. An off-course report alone does not confirm a shortcut.
- Blue and yellow flags have separate entries for the start and end
  of the warning. Penalties appear when reported. If a penalty later
  disappears, the log identifies it without inferring why it ended.

#### Following a car on the map

To locate a driver, click or tap their row in the standings, their arrow on
the map, their card or their name in **Improving laps**. The row is
highlighted and a white halo surrounds the arrow. If you have zoomed in and
the car is out of the picture, a mark at the edge of the map shows which way
it is. Click the same driver again or press <kbd>Esc</kbd> to clear the
highlight. The cards, map tracking and the LFS camera stay as they were.

Right-click a row in the standings, a map arrow or a card to open the
driver's menu. On a touchscreen, hold your finger on it.

- Choose **Mark as** and a letter from A to D to assign a
  [card](#125-driver-tracking). If the driver is already assigned,
  the menu offers **Clear** for that card and disables the other letters.
- **Follow on map**, marked with a crosshair, centres the map on that
  car. If you already follow it, the menu offers **Full map**.
- **Focus in LFS** puts that driver on camera and keeps the view. It appears
  only in a browser [with permission to direct](#sharing-camera-control).

The map opens on the full circuit. Under it, at 35% opacity, lies the
calibrated aerial picture that Studio includes of every LFS environment.
Following a car raises it to 68% so you can see nearby pavement at
junctions. Observer serves only the picture included with Studio for the
current environment. Your own circuit pictures stay on your PC.

An open configuration, such as BL1X, has no road of its own. The map
then opens on the roads of its environment and shows the aerial picture
under the cars at 68% opacity, without track edges, sector lines or corner
numbers. A car that leaves those roads stays on the map. Layout Square
(LA) has no roads: there the map opens on the cars and on where they have
driven. The map of **Laps** shows the same picture under the laps.

On a track without a road of its own, the map learns where the cars
drive. A light band appears where they have been and fills in over the
first laps, so the course of an open configuration or of a layout of
cones shows without a track map. It goes with the **Track edges** layer.
The page keeps it for the session on screen and nowhere else: a page
opened later starts from nothing, and a new session starts again.

Use **Layers** in the map header to choose what the map draws of the
circuit. They are the
[layers of the Analysis map](#1312-layers-and-calibration):
**Aerial picture**, **Track edges**, **Corner numbers**,
**Finish line and sectors** and **Theoretical line**. All but the last
start ticked, and a layer that the circuit lacks is greyed out. The browser
remembers your choice, which every map of the page shares. If the picture
fails to load, untick **Aerial picture** and tick it again to retry.

In the map header, use **Follow on map** to choose any driver by position
and name. The map centres that car with north up. Split marks stay visible.
The same crosshair appears beside the driver's name in the standings. This
selection leaves the LFS camera unchanged.

**Theoretical line** is offered only in **Race engineer**. It draws the
line of the Analysis map in white dashes.

Use + and − or the mouse wheel to zoom. Drag to pan, or use two fingers to
zoom and move the map on a touch screen. **Reset zoom** or a double-click away
from the arrows restores the starting view and keeps following the same
driver.

Choose **Full map** in the list or use the **Full map** button to
return in one click. Losing the car's position also restores the full
circuit. Changing or removing any driver card leaves the map target
unchanged. Each browser controls its own map independently of telemetry
and the overlay.

### 12.3. Observed driver panel

In **Race engineer**, open **Driver** for the observed driver's telemetry,
dashboard lights and **Last stop**. Once the driver allows pit instructions
in Studio, **Next stop** appears beside the title of the panel so that you
can [plan the stop](#next-stop-f12).

The **Observed driver** panel keeps its readings and automatic sector
references when you mark other drivers. A dash means a reading is missing. A
driver change starts a new pace and tyre history, even when two drivers
share a car.

The panel is the dashboard of the observed car. Its dials, lamps and
screens are those of the [overlay](#101-the-26-layers), with the scales
and limits the driver has set there. Every car is the arrow it has on the
map, in the same colour. Without a signal the instruments stay in place,
empty.

In a race, the top of the panel also has the gap in seconds to the cars in
front and behind, and how much each one changed over the last lap. Green
is good news for the observed driver: the car in front comes closer or the
one behind falls back. Beside them, three pilot lamps of the overlay are
always on screen. The blue one lights up for the observed driver's blue
flag. The yellow one lights up when LFS flags a slow or stopped car. The
orange one is lit while the pit limiter is on, and flashes while the car
is over the limit.

- **Δ time** and **Δ speed** are the delta dials of the overlay. The
  needle is upright while the driver is level with their best lap of the
  capture at the same point of the track. Green is a gain and red a loss.
  The time is live and has a single decimal, so that you can read it at a
  glance.
- **Performance** shows the running lap clock. The personal delta
  compares elapsed time through the latest split with the same point
  on the best lap. At the finish it compares the completed lap with
  the previous best. **3-lap avg.** needs three consecutive
  complete timed laps without a pit visit. The
  [live sector times](#124-comparing-sectors-live) appear below.
- **Driver inputs** has the speedometer and the rev counter, whose yellow
  and red follow the limit the driver has set. Between them are the gear,
  the steering wheel and the pedals of the **Pedals and steering** layer.
  Each pedal fills up with the live percentage from OutGauge, written
  above it. The wheel turns four times as far as the front wheels, so that
  you see small corrections. The figure is their real angle in degrees,
  with an arrow to the side they turn to, and requires extended OutSim
  (`OutSim Opts 1ff`). The steering wheel in the driver's hands can turn
  through a different angle. These readings use only the local driver's
  telemetry and work with video off. A dash (—) means no reading. A pedal
  at 0% is fully released.
- **Grip** shows the four tyres from above. The front ones (FL, FR) sit
  above the rear ones (RL, RR), left and right as seen by the driver. They
  are those of the overlay's **Grip** layer. Each one empties as it loses
  grip, and all of it lights up when it locks, spins or slides, with the
  [same colours and signs](#105-reading-grip-at-each-wheel). On this page
  a sign stays lit for about a second after the last detection.

  Beside the tyres, a screen shows how their grip goes from lap to lap,
  like the [overlay layer](#101-the-26-layers) **Grip trend**. The thick
  yellow line is the mean of the four tyres over each of the last ten
  whole laps and the thin ones are the tyres. The figures beside them are
  those of the last lap, and **Trend** is how much the mean changes with
  each lap. The number of laps is beside the title. The level falls as
  the tyres give less, and also when the driver asks more of them: read
  it beside **Pace**.

  Warning lights between the tyres mirror OutGauge `ShowLights` for the
  observed car, even in the pits. An amber engine means damage and a red
  engine with `!` means severe damage. Oil pressure and battery lights are
  red. Low fuel is amber. Several lights can appear together. Hover over
  any symbol to see its name. Screen readers can read the labels too.

  LFS controls when the lights go out. They disappear if data is missing.
  A pit stop, a stopped engine or a lost signal never confirms a
  repair. Observer does not infer damage to other cars.
- **Strategy** has the two fuel screens of the overlay. The upper one
  shows the fuel left in the tank. The lower one shows the range, with the
  [average consumption](#106-estimating-fuel-at-the-finish) beside it. In
  a fixed-lap race, drivers on the lead lap also get a finish estimate
  beside the chequered flag, in laps and as a share of the tank. For
  example, at 2% of a tank per lap, `−0.5` laps means a shortfall of 1% of
  the tank. The finish estimate disappears in the pits, after finishing or
  when the signal is lost, and **Δ speed** shows a dash.
- **Track traffic** lists the cars around you on the road, like the
  [overlay layer](#107-distinguishing-rivals-from-traffic) of the same
  name. Your row stays in the middle, with up to three cars ahead above it
  and up to three behind below it, each with its distance in metres.
  Lapped cars count and cars in the pits are excluded.
- **Race circle** shows every car round the lap, like the
  [overlay layer](#107-distinguishing-rivals-from-traffic) of the same
  name. The finish line is at the top and the cars go round clockwise,
  each the arrow it is on the map. A car in the pit lane is smaller and
  inside the road. Use it to judge among which cars a pit stop would put
  the driver back. The page works nothing out.
- **Radar** shows 360° around the observed driver, with the nose pointing
  up. It shares the range, the rings, the automatic zoom and the lamps of
  the overlay: the red one on a side lights up when a car enters the red
  ring there. The range is beside the title. Radar works with video and
  the overlay off. Changing cards or the map target leaves it centred on
  the observed car. It is empty when that car loses its position.
- **Theoretical line** shows the road and
  [the line under the car](#the-line-under-your-car), with the finish, the
  end of each sector and the pit lane. The figures are the share of this
  lap and of the last one that the driver spent on it.
- **Pace** draws the last ten whole laps of the observed driver and, in a
  race, those of the cars ahead and behind in the standings, like the
  [overlay layer](#101-the-26-layers) of the same name. The number of laps
  is beside the title.
- **Tyres** draws the air temperature inside each tyre, sector by sector,
  over the last ten whole laps. The heading says **Air by sector °C**.
  Each tyre has the colour its wheel has in **Analysis**, and beside its
  line is the reading of now. Below the picture you can see which end and
  which side of the car run warmer, and by how much. A `Ø` before them
  means they compare the means of the last whole laps, up to three.
  Until the first whole lap, and after a pit visit, they compare the
  readings of now.

  The air temperature varies by a few degrees along a lap, which is why
  every sector has a point of its own. LFS only sends the air temperature,
  so Observer does not judge whether a tyre is in its best range.
  Temperatures appear only in the driver panel, never on the track map.
- **Driver tracking** shows the same [cards](#125-driver-tracking) as
  **Session** for the drivers you marked as A, B, C or D. To mark a driver
  without leaving **Driver**, right-click their arrow on the map.

### 12.4. Comparing sectors live

Under **Performance**, **Sectors (s)** shows the time spent in each sector.
The standings, driver cards and observed driver panel update at each split.
On a three-sector circuit, the first split updates S1 while S2 and S3 still
show the previous lap's times in dim text. A dash (—) means no time is
available. Crossing the finish line confirms and briefly highlights the
final sector as the others dim.

In **Race engineer**, each difference appears as soon as both times
are comparable. The panel subtracts the automatic reference from your
sector time. A green negative value means you gained time and a red
positive value means you lost time.

| Session | Automatic reference | When the comparison is available |
| --- | --- | --- |
| Practice | **Previous best** | Each lap uses the driver's best lap on record at its start. Dimmed times retain the previous lap's reference. |
| Qualifying | **Previous best** and P1's best lap, or P2's if the observed driver leads | The same rule applies to the personal best. Each reference needs a recorded time for that sector. |
| Race | **Ahead** and **Behind** in the standings | Both cars must have completed the same sector on the same numbered lap. Each side updates independently. |

Suppose P5 and P6 have both completed the lap. For P5, the row
`Behind · P6` shows `−0.292` in S1, `+0.230` in S2 and `−0.174` in
S3. The chasing driver gained 0.230 s in S2, but the observed driver
was 0.236 s faster over the whole lap.
A useful radio call would be “They're gaining two tenths in sector two.
You're quicker in the other two.”

To check whether the lead is growing, look at **Interval** in the
standings of **Session**. On your row, green means that you are closing
on the car ahead and red that it is getting away. On the row below, green
means that the chasing driver is closing on you.

### 12.5. Driver tracking

Mark up to four drivers to keep an eye on their performance: open the
[menu](#following-a-car-on-the-map) of a driver and choose **Mark as** with
a letter from A to D. Each driver can hold only one letter. To release it,
choose **Clear** in that menu.

The cards are the same in both modes. They appear below the standings in
**Session**, below the picture in **Monitor** and in **Driver**. Click a
card to locate its driver in the standings and on the map.

Each card shows the driver's position, name and speed, their lap, the gap to
the leader, the interval to the car ahead, the last lap, the three-lap
average, the best lap and every sector. Times and colours match the
standings. The only alerts are active penalties and a grey cross for
retirement.

In practice and qualifying, the gap is the difference to the best lap of the
session. In place of the interval, `Δ S1`, `Δ S2` or `Δ S3` compares the lap
in progress with the driver's own best lap up to that split, if the splits
of that lap are available.

Speed is in km/h, including in the pits when LFS reports it. A stationary
car shows `0`. A dash means no recent InSim reading is available.

The cards, white halo and map tracking stay with the car during
a handover. The name and its colours update for the new driver.
See [Actions](#reading-actions) for the outgoing and incoming drivers
and the lap when known.
A replacement car cannot inherit the selection.

**3-lap avg.** includes laps recorded before you opened the page.
For the observed driver it matches the [driver panel](#123-observed-driver-panel).
For other drivers, the first finish line crossing after InSim connects
or after a break in the sequence sets the starting point. The same
driver must then complete three consecutive timed laps without a pit
visit. A dash (—) appears until the average is reliable.

In **Race engineer**, a green dot marks the observed driver in the
standings. To compare them with the cars ahead and behind, use the
[automatic references](#124-comparing-sectors-live).

### 12.6. Laps of the session

In **Race engineer**, open **Laps** to go over the laps of the session as
the driver completes them and to compare two of them. The view lists the
whole, timed laps that the capture records, so
**Overlay only (no CSV recording)** leaves it empty. Another car, another
track or another driver starts the list again.

The page only shows the laps. It has no way to save them and keeps nothing
on the engineer's device, so closing the page forgets them. The files stay
on the driver's PC.

On this PC and on your local network, **Laps** appears whenever the page
shows the driver's telemetry. An Internet guest gets it only while you tick
[**Let this engineer see my laps**](#sharing-over-the-internet) for that
device.

The first block is about the stint under way.

- Four tiles show **Best lap**, **Mean lap** with the number of laps it
  takes, **Theoretical best**, which adds up the best sectors, and
  **Fuel per lap** with the laps that the fuel left would last. The mean
  leaves out a launch from the grid and the laps into and out of the pits.
- The list has the newest lap first, with its time, its sectors and the
  fuel it used as a share of the tank. Green marks the best lap and the
  best sector of each kind. **Start** and **Pits** mark a launch from the
  grid and a lap with a stop in the pits. Each stint has a heading of its
  own once there are two.
- **Pace** draws the lap times of the stint, with a green dot on the best
  one and grey dots on the laps that do not count. Beside the title are
  the trend in seconds a lap and **Consistency**, the spread of the times.
- **Top speed** draws the highest speed of each lap of the stint, with a
  green dot on the laps that reached the best figure, which is beside the
  title. A tow, the wind or a damaged car show in it.

The second block compares two laps. The lap you look at, marked `L`, is
the newest one while **Follow the newest lap** is ticked. Click a lap in
the list, or choose it in the first box, to look at another. The
reference, marked `R`, is the best of the other laps unless you choose
one in the second box. The large figure beside them is the difference
between the two lap times. A single lap is shown by itself.

The map is that of the other views, with the same **Layers**, zoom and
gestures. It draws both laps, and a car marks the place you look at on
the charts. The list beside **Layers** chooses what paints the lap, as
[on the Analysis map](#1311-colouring-the-laps): **Lap**,
**Time gained / lost**, **Speed**, **Throttle / brake** or
**Tyre state**. Until you choose, two laps are painted by the time gained
or lost and a single lap keeps its own colour. A choice that the capture
has no data for is greyed out. The scale is below the map, and the browser
remembers your choice.

**Corner by corner** is the [table in
Studio](#51-comparing-a-corner-with-the-reference), with its columns. The
figure in brackets is the change from the reference, and for the pedals how
many metres earlier or later on the track. **Straights** and **Lap**
complete the sum, so the rows add up to the difference between the two laps.
Click a corner and the map zooms in on it, the charts show it with 100 m on
either side and the car goes to its apex. Click **Lap** to see the whole lap
again.

In **Past the limit [s]**, each thing the tyres did has a small sign in
the colour of its lamp on the tyres, with its seconds: red for locked
wheels, white for wheelspin and blue for sliding. A slide names the axle
that slid, **Front** or **Rear**, or both on two lines. Each kind keeps
its own place across the rows, and pointing at a sign says what it is.

The charts draw **Δ time**, **Speed**, **Throttle and brake**,
**Steering** and **Gear** along the lap, with the reference as a dashed
line. The numbered bands behind them are the corners. Move the pointer
over the charts, or tap them, to read both laps at that place and to see
the car there on the map. The place stays marked when the pointer leaves.
Zoom with the mouse wheel, with two fingers or with + and −. Once zoomed
in, drag with the mouse to move along the lap. **Reset zoom** or a
double-click shows the whole lap again.

The second box also offers **Other cars**: the best lap of each of the
other cars of the session under way, the quickest first, with who drove
it. Choose one to set your driver's lap beside it. LFS tells where every
car is ten times a second, and nothing of its pedals. So that lap has the
time along the lap, the speed and the line on the map, and
**Throttle and brake**, **Steering** and **Gear** show your driver alone.
In **Corner by corner**, **Slows [m before]** takes the place of
**Brakes [m before]**: where each of the two began to lose speed before
the apex, which is where a driver lifts when he lifts before he brakes.
The lap times are those of LFS, and the time through each corner is given
to the hundredth of a second.

The lap of another car counts once LFS has timed it, and only when the
car drove it from the line to the line without a visit to the pits, a
reset or a gap in its positions. The laps are those of this session: a
restart forgets them. They are offered on the circuits the application
has a table of, once your driver has a lap to compare them with. Online,
the place of a car that lags is less exact, and so is its lap.

### 12.7. Pit stops

With the driver's permission, the race engineer prepares the next pit stop
from the page and reads what the last one did.

#### Next stop (F12)

The driver can let a trusted engineer prepare the next stop. The driver
chooses when to enter the pits. Use a live capture with InSim on the
same PC as Studio and LFS. Video is optional.

1. In **Observer → Race engineer**, wait for the local driver to be
   identified on track. The ordinary timing link stays read-only. On this
   PC, tick **Allow next pit stop instructions (F12)** and then click
   **Open in browser**. For another device on a trusted LAN, use
   **Copy pit control link**. Keep this link private. Anyone holding it can
   change instructions for that stop. Each stop needs a new tick and a new
   link.
2. Over the Internet, tick **Let this engineer manage my pit stops (F12)**
   in the connected device's row. Choosing another device transfers control.
   In a race, pit entry or a driver handover pauses this permission. It
   resumes without a new code when you drive the same car back on track in
   the same race, provided that device is still authorised. Untick to revoke
   permission even while paused. Outside a race, grant access again for each
   stop. You can also tick it
   [before you create the link](#sharing-over-the-internet).
3. Open **Driver** in the browser and select **Next stop** beside
   **Observed driver**. This shortcut appears when you have permission
   and the car can accept instructions. Opening the panel sends no
   orders. In **Target range (laps)**,
   enter the total range you want on leaving the pits if you stop now.
   Use up to one decimal place. If you have 3 laps left in the tank and
   enter `8.5`, you need fuel for another 5.5 laps. Leave the field blank
   to keep the current F12 fuel instruction. Enter `0` to skip refuelling.
   If you already have enough, the preview shows **No refuelling** and
   confirming sends zero.
4. A positive target requires measured fuel use. Observer converts the
   target to a fuel level, capped at 100% of the tank. It subtracts the
   current level and rounds the amount to add up to the next whole
   percentage point. For example, 5.5 extra laps at 3% per lap require
   16.5% of a tank, so the order is 17%. Check the estimated range before
   confirming. Rounding can give you slightly more than requested, but
   the forecast only counts the fuel that fits in the tank.
   In a fixed-lap race, the finish margin compares that range with the
   distance to the flag, including the rest of the current lap. Both
   figures are in laps. Red means a shortfall, yellow means less than
   half a lap in reserve and green means at least half a lap in reserve.
   The margin stays hidden without a valid reference or when a lap down.
5. To see the fuel to add in litres alongside the lap estimate, the driver
   can confirm the tank capacity from a matching `CAR_info.bin` in the
   Studio profile. Confirm only if the figure is correct for a full tank on
   this car. For a mod, name the export with its six-digit ID, e.g.
   `012abc_CAR_info.bin`. The box is under **Local permissions** in Studio
   and reads “Full tank for”, the car and the litres.
6. Choose whether to repair damage. Under **When to change tyres**,
   select **Always**, **Never** or **By wear** with a percentage threshold.
   **Front compound** and **Rear compound** set the tyre type for each
   axle. Pressure in bar and camber in degrees are always visible,
   initially **By wheel**. Choose **By axle** to
   adjust both sides together. This can copy left settings to the right.
   Leaving the selector and these fields untouched preserves F12 symmetry.
   Wing angles require an adjustable wing.
7. **Review changes** opens the summary. Use **Back** to edit it.
   Only **Confirm and send** sends the order to LFS. Do this before pit entry.
   If a new fuel reading changes the order, review the revised estimate.
   Once sent, the fuel order stays fixed as you burn fuel. LFS applies
   the car's limits and can substitute another value. Pressure replies
   use bar, just like the form.
   A missing reply leaves that setting unconfirmed. Check F12 before
   trying again. A reply confirms the setting LFS accepted. Check
   **Last stop** for work performed. Review and confirm each new order.
   Reconnecting never resends an old order.

**Clear draft** discards unsent edits in this browser. To withdraw
pending setup changes in LFS, choose **Cancel setup changes** and
then **Confirm cancellation**. This also cancels changes made by the
driver. It resets
symmetry and leaves the fuel and tyre wear instructions in place.
Check the repair choice in F12. Removing access leaves previously
sent instructions in the game.

**Last stop** is available in **Driver** without F12 control. Once
LFS reports a completed stop, it shows time stationary. With service
details it also shows the stop number, laps completed, tyres fitted
or kept at each wheel, refuelling, repairs and setup changes. A dash
means the tyre is unknown. If Observer sees the pit exit, it can
save the estimated range at exit and the projected finish margin.
After refuelling the margin may need another finish line crossing.

### 12.8. Sharing with other devices

The page opens on this PC. Other devices open it over your local network or,
with a private link, over the Internet.

#### Sharing the page

Access from other devices starts off. For a guest outside your network,
use [Sharing over the Internet](#sharing-over-the-internet). For another
device on your local network, follow the steps below. Studio remembers
the local network setting after a restart.

1. Connect the devices to the same trusted network and tick **Allow
   access from my local network**. Windows may ask for permission.
2. Click **Copy address** and open the link on the other device. If
   there are several addresses, **Copy addresses** copies one per line.
   Choose the one on the network both devices share. The address
   `127.0.0.1` only works on the computer serving the page.

The local page uses HTTP and requires no password. With LAN access on,
any device that can reach the address and port can view the session,
including the driver's telemetry and laps in **Race engineer**. The video
code only protects access to the stream.
Studio tries port 8765 first. If it is busy, Studio chooses a free
port and includes it in the address. Copy the link again if it changes.

To keep the page on this PC only, untick local network access and end
any Internet invitation. To stop serving the page to everyone, untick
**Enable observer page**.

#### Sharing over the Internet

Use one private link on up to two browsers at the same time in **Spectator**
or **Race engineer**. Each browser needs the host's approval and starts
read-only. Each viewer can mark up to four drivers and follow a car on the
map independently of the LFS camera.

1. On the Windows game PC, open **Observer** and tick **Enable observer
   page**. Leave **Allow access from my local network** off. If you are
   already sharing local video, click **Stop video** first.
2. Choose **Spectator** for public timing. A spectator link never
   gains access to private telemetry, even if you start driving.
   To include fuel, tyres and driving inputs, start capture and choose
   [**Race engineer**](#race-engineer) once Studio verifies the local
   driver. If you have not gone out on track yet, use the option in step 4.
3. Open **Share over the Internet**. On the game PC, use the latest
   stable official Windows build of `cloudflared`. If Studio cannot
   find it, **Get cloudflared** opens the download page. Save the file
   on a local drive. Click **Choose cloudflared.exe** and select
   `cloudflared.exe` or `cloudflared-windows-amd64.exe`.
4. To pair before leaving the garage, tick
   **Invite my engineer before driving**. This option appears when capture
   is running and InSim is connected but LFS has yet to identify you as the
   local driver. Your engineer can wait even if other cars are already on
   track. For optional video, tick **Include live game video**. Tick
   **LFS audio** to include the game's sound. The guest sees everything in
   the game window, including menus and chat. To decide now what your guest
   may do, tick **Let my guest choose the LFS driver and camera** or, for an
   engineer, **Let this engineer manage my pit stops (F12)**. The first
   device you authorise gets that permission as soon as LFS allows it.
5. Click **Create private link**. *Step 1* shows the elapsed time.
   Studio waits up to two minutes to connect and up to fifteen minutes
   for Cloudflare to publish the address in DNS. You can cancel the wait.
   *Step 2* shows the address when it is ready.
   Click **Copy private link** and send the link in a
   private message, for example on Discord or Telegram. An unpaired
   link expires after 10 minutes.
6. Your guest opens the link and clicks *Request access*. Their browser
   displays a six-digit code. Ask them to keep the page open and read the
   digits to you on a call or send them in a trusted chat.
7. On the game PC, enter the six digits in the box in *step 3*
   and click **Authorize** before the countdown ends. The code lasts
   two minutes or until the link expires, whichever comes first.
   While the link is active, your guest can click *Request a new code*.
   If you approved access just before a connection drop, the browser
   first checks whether it already has permission.
   Approve only the code you received from the intended guest.
   Studio's local video code is separate.
8. To add a second browser, for example on a phone alongside a PC,
   wait for the first browser to connect. Click **Add device** in Studio.
   The same private link now accepts a second browser for 10 minutes.
   Refresh the page if you opened it early. Repeat steps 6 and 7 with
   the second browser's own code, even when both share an IP address.
   Studio lists **Device 1** and **Device 2** in approval order.
9. If you included video, each viewer can press **Watch live** in
   **Session**. Studio starts capturing the game window when the first
   viewer connects. The player starts muted. Click **Unmute** if game audio
   is available. Remote video is live only, without pause or rewind.

Both Internet modes target up to 1920 × 1080 at 30 fps. Studio keeps
the window's aspect ratio and does not enlarge smaller windows.
You can [check the received picture in the player](#using-the-player).

Each browser stores its own session cookie. No account is needed.
Closing or reloading a tab keeps its permission. Reopen the link in
the same browser while it still has the cookie. If you quickly reload
the same tab while watching live video, Observer tries to reconnect
with sound muted if the browser is still authorised. If necessary,
press **Watch live** again.

*Let an engineer see your laps.* In **Race engineer**, tick
**Let this engineer see my laps** in the authorised device's row to give
that browser the [Laps](#126-laps-of-the-session) view. Each device has
its own box. Untick it to take the laps away.

*Between races.* Your engineer stays paired through pit visits, race
restarts and session changes. If capture cannot verify the local
driver, **Waiting for the driver** replaces private readings. Fresh
data returns automatically once LFS verifies you again.

*Driver handovers.* While another driver has your car, the remote
engineer sees only public timing. Controls are disabled and video
pauses. If you were streaming, the browser tries to resume video
when you return. [Pit control](#next-stop-f12) has its own permission.

*Ending access.* Click **Disconnect** in a device's row in Studio to
remove that browser. A guest can also click **Disconnect** in their
browser and confirm. The other browser stays connected. Sharing ends
when the last device disconnects. **Stop sharing** in Studio ends
access for everyone. Manually changing mode or network access, disabling
the Observer page, quitting Studio or losing the tunnel also ends
sharing. Create a new link to change video permissions.

Cloudflare handles the page, its header image, the circuit picture, session
data, shared driver telemetry and laps, permitted camera choices and the
connection details exchanged to start video.
The temporary Quick Tunnel service is intended for testing and has no
availability guarantee. Only share data you are willing to send through
this service.

Two viewers share a single Windows capture. The game PC encodes and sends a
separate WebRTC stream to each connected viewer, so allow upload capacity
for both. Video and optional audio go directly to each viewer. They bypass
the tunnel. Cloudflare's STUN server helps each device discover its public
address. The host and each viewer can see each other's public IP. There is
no media relay. Each viewer's public IPv4 address must match the one used to
open the page. IPv6, a VPN, restrictive NAT or blocked UDP may prevent
video. If only video fails, timing, the map, the driver cards and shared
telemetry continue.

When video fails, the page says where: the viewer's browser gave no public
IPv4 address that the host can check; the host's PC found no public address
or could not capture the LFS window; the host's network uses a different
public port for each destination; there was no direct route between the two
networks; or the connection was lost after it started. Studio writes the
same cause in its log, without addresses.

### 12.9. Video

The page can show the picture of the game. Studio captures the LFS window,
or the browser of the LFS PC shares it.

#### Broadcast on the LFS PC

For a live view on Windows, use **Share LFS video** in Studio. The
Windows installer includes the video components. When running from
source on Windows, add them with `pip install -e ".[studio,video]"`.
For local playback of recent action in a live session, use the
[browser window picker](#choosing-the-window-in-the-browser).

Keep one LFS window open, unminimised and rendering. For full screen,
use borderless mode. Exclusive full screen may give a blank picture.
Choose the cockpit in LFS when driving. Sharing spectator video from
Studio starts **Auto**. **Race engineer** keeps the driver's own view.

#### Sharing live video

These steps use the local video code. For a private Internet invitation,
follow [Sharing over the Internet](#sharing-over-the-internet).

1. Enable the Observer page. If you want to watch on a phone, tablet
   or second PC, [enable local network access](#sharing-the-page) on
   a trusted network first. The page and connection requests use
   unencrypted HTTP. For viewing on the LFS PC, leave network access off.
2. On the LFS PC, open **Observer** → **Video and audio** in Studio. Video and
   sound start off. Tick **LFS audio** if wanted, then click
   **Share LFS video**. Only someone at this PC can start sharing. Studio
   displays a single-use six-digit code.
3. Choose one browser with WebRTC support. On this PC, click
   **Open in browser** to use the `127.0.0.1` address. With local network
   access off, the video connects by itself. On another device, open the
   regular network address shown by Studio.
4. Find the player in **Session**. If it is not connected yet, enter the
   code and tap **Connect**. You have five minutes to connect. This limit
   only applies to joining. The player starts muted. Tap **Unmute** if you
   want to hear the game.

If the same viewer tab reloads within 15 seconds, Observer tries to
reconnect to Studio. Expect a brief pause. The player starts muted again.
This only works for a previously connected viewer. The code remains
single-use. **Stop video** and mode changes cancel recovery.

If timing stops but video still arrives, playback continues. If the browser
briefly loses contact with Studio, leave the tab open while it tries to
reconnect.

Timing works without a code. You need a new code to watch in another tab or
on another device, or if the code expires or reconnection fails. In Studio,
click **Stop video** if sharing is still active, then **Share LFS video**.
After five wrong codes the player asks you to wait 30 seconds.

Studio starts Windows Graphics Capture only when the viewer connects.
It captures the game window belonging to `LFS.exe`. The desktop, other
windows, microphone and webcam stay private. The receiving browser
needs no screen-sharing permission. The code grants no camera control.
For this local connection, WebRTC carries the live picture directly
to one viewer. Both modes target up to 1920 × 1080 at 30 fps. Studio
preserves the window's aspect ratio without enlarging smaller windows.
If the PC repeatedly takes too long to encode frames, Studio can drop to
720p and try the original resolution again when capacity returns.
There is no replay buffer, even on the LFS PC.

**LFS audio** captures the game's own sound on Windows build 20348 or
later. If the track is unavailable, the player shows **No audio** and
video continues silently. To add sound after starting, stop the video,
tick **LFS audio** in Studio and issue a new code. If you see **Audio
interrupted**, keep the video running. The player resumes the track
as soon as it recovers and remembers your mute setting. **Mute** and
**Unmute** affect only the player. The driver still hears LFS. If
switching windows silences the game, enable *Sound when window is
inactive* in the LFS sound options. Observer leaves the Windows mixer
alone and saves no video or audio to disk.

If performance drops, click **Stop video** in Studio. This cancels a
pending code or ends the active stream and releases the game window.
Timing and telemetry continue. Changing between **Race engineer** and
**Spectator** also ends the video. If timing works but video cannot
connect, check WebRTC support and whether the network allows devices
to communicate, then try a new code.

#### Choosing the window in the browser

1. Leave Studio's video off. For another device, enable LAN access
   before opening the browser. On the LFS PC, open the
   `http://127.0.0.1` address and port shown by Studio in Chrome or Edge.
2. In the [player](#using-the-player), optionally tick **LFS audio**,
   then click **Show LFS window**. Choose the game window each time,
   including after reloading the host page.
   The player rejects screens and browser tabs. Allow only application
   audio if offered. If you see **No audio**, select the window again
   and check whether your browser offers its audio. Observer discards
   system audio and unidentified tracks.
3. Check that the preview shows the correct window. To send the live
   picture to one other device, click **Share video** or **Share video
   and audio**. Open the regular network address on the other device,
   enter the new code on the same tab and tap **Connect**. It starts
   muted and follows the live window even during local delayed playback.
4. Click **Stop sharing** to end the remote stream and keep the preview.
   Click **Stop video** in the host browser to end both.

The browser's window picker requests up to 1920 × 1080 at 30 fps in
both modes. **Race engineer** stays live with no replay buffer or
camera controls. The local player starts muted even if you include
audio for a teammate. In **Monitor**, audio follows delayed
playback. If you hear an echo, click **Mute** in the browser on the
LFS PC. Each player controls its own sound.

#### Using the player

If the host shares video over the Internet, press **Watch live**.
Switching views within Observer keeps the same connection and stream.
On touchscreens, supported browsers block accidental pull-to-refresh
across the page. You can still reload from the browser menu.

To check video quality on the receiving device over your local network
or the Internet, click **Enlarge** in **Spectator** or open **Driver**
in **Race engineer**. The player shows the resolution you receive.
Where supported, the approximate frame rate appears after a few seconds.
The source window, computer, browser, encoder and network can limit
the stream. A lower resolution or frame rate is possible even with
a full HD game window.

In **Race engineer**, the player is available in **Session** and **Driver**;
**Laps** leaves it out. Open **Driver** for a large live picture alongside
the [driver panel](#123-observed-driver-panel). You see the driver's LFS
window, without camera controls. Choosing a driver for a card or the map
leaves the picture unchanged. You can enter **Full screen** directly from
either. Its panel is headed **Driver view** there, and **Monitor** for a
spectator.

Click **Full screen** in the player or double-click the picture. If the
browser cannot use native full screen, the player fills the browser window.
Tap the picture or move the pointer to reveal the controls. Choose
**Exit full screen** or press Esc to return. Camera tools are available only
in a browser with camera permission.

Observer crops the window frame when it recognises the game area.
The driver's Race Engineer overlay uses separate windows and stays
private. Anything LFS draws inside its window, such as the F9 panel,
remains visible.

### 12.10. Monitor, Director and captions

In spectator mode the picture is the monitor of a broadcast. **Director**
chooses the car and the view that LFS shows to everyone, and **Captions**
puts the graphics over the picture.

#### Monitor

In **Spectator**, start and watch the video in **Session**. Click
**Enlarge** in the compact player to open **Monitor** with the playback
controls available to you. The drivers you marked stay below the picture.
Click **Back** to return to your previous view on the same stream. The
expanded player uses the same camera and replay permissions.

In **Monitor**, the [standings](#122-following-the-session) appear
beside or below the video. If the camera controls are open, select
**Classification** to return to the table.

The picture sits in a flat monitor, which disappears in full screen. Its
frame preserves the game's aspect ratio.

#### Captions

Observer draws nothing over the LFS picture unless you press **Captions** in
**Monitor**: they are those of a sports broadcast. The button beside it,
**Choose captions**, has a box for each of the three, and a caption you
untick stays out until you tick it again:

- **Classification**: the standings, top left, with the gap to the leader in
  a race and the best lap in practice and qualifying. They have ten lines,
  and a car on camera further back is shown between its two neighbours.
- **On camera**: the driver on camera, bottom left, with its position and
  best lap and, when it is within a second of another car, the battle and
  the gap.
- **Battle**: the battle and the gap again, bottom right, with both names.

The captions belong to your browser, which remembers the choice; they follow
the timing of the picture, also when it is delayed, and they are not drawn
on a picture too small to read them or on the engineer's video.

#### Director

**Director** has the four views of LFS and, under them, the row **Shots**:
**Front**, **Side**, **Low** and **Trackside**. **Auto** chooses the car and
the view by itself and says why. [Director](#109-director) describes each
control.

*Choose the shot from Studio.* In **Observer → Spectator**, enable the page
and stop capture. When InSim confirms you are spectating or watching a
multiplayer replay, use **Director** in Studio to choose a driver and
**TV**, **Cockpit**, **Chase** or **Aerial**, or one of the **Shots**.
Opening Observer leaves the current view unchanged. You can use this
selector without opening the floating overlay or giving either browser
camera control, including while sharing over the Internet. The game and both
video streams show the same view. The cards and **Follow on map** remain
independent. Camera control is unavailable in **Race engineer**.

The **Director** button is at the top of the page. It opens the controls as
a panel over the page in use, below the picture so you can see each cut.
Drag the panel by its title and it returns where you left it. When Studio
opens the page, the panel is already open, unless you left it closed. On a
phone it opens along the lower edge. **Monitor** docks the same panel with
its own button. A padlock on the button means this browser has no
permission. Click it to see how to get it.

When Studio confirms that someone is receiving native **Spectator**
video, it starts cycling F9 and F10 in LFS. You must be spectating in
the game or playing a multiplayer replay. An unused pairing code, a
window picked manually in the browser and **Race engineer** mode leave the
panels alone. LFS keeps its own names, times and positions.

Use **LFS panel** in [Director](#109-director), in Studio or in the browser
with local or LAN camera permission. Internet guests see the result.
Changing panels in the game takes over from Studio. Choose a button to
resume. When streaming ends, Studio tries to restore the previous panel if
LFS confirms the change in the same session. If the original panel was
unknown, it closes the one it opened.

#### Sharing camera control

These steps apply to an operator on this PC or your local network.
For an Internet guest, use the [separate permission in Studio](#sharing-over-the-internet).

1. Stop capture and enable the page in **Spectator** mode. The floating
   [Director panel](#109-director) is optional. For another device, enable
   local network access first.
2. On this PC, click **Open in browser**. The page opens with the controls
   ready and Studio ticks **Allow camera control**. For a camera operator on
   your LAN, tick that box yourself, use **Copy control link** and keep the
   link private.

Anyone with the control link can open **Director** in the browser and use
[its controls](#109-director), including the views and the **Shots**, ↑ and
↓ in the standings, **Watch**, **Auto** and **LFS panel**. In an MPR this
also lets the operator pause or move the replay in LFS. To cut straight to a
driver, open their [menu](#following-a-car-on-the-map) and choose
**Focus in LFS**. Skin requests stay on the desktop panel. The page uses
unencrypted HTTP. Use a trusted network and keep the link private. Untick
**Allow camera control**, disable the page, close the floating panel if open
or quit Studio to revoke the link. Previous links also expire when you start
capture or start or stop Internet sharing. While sharing, click
**Open in browser** to direct from this PC once LFS allows camera changes.
Giving control to an Internet guest revokes that browser link. To take
control back, revoke the guest's permission and click **Open in browser**
again.

If you also opened the floating camera panel, you can tick
**Hide floating controls** in Studio after granting control. Revoking
access restores the previous panel visibility.

*Let a guest choose the shot.* This optional permission applies only
to the current **Spectator** invitation.

1. Once InSim allows camera changes, tick
   **Let my guest choose the LFS driver and camera** in the authorised
   device's row in Studio. If you ticked it before creating the link, the
   first device already has it. No separate control link is needed.
2. The padlock on the guest's **Director** button disappears. The guest
   opens the panel and selects a driver and view. Everyone watching the
   shared video sees the change.
3. Only one guest can control the camera at a time. Ticking the other
   device's box transfers control. Unticking the box or losing InSim
   permission immediately removes the controls. Both browsers can
   keep watching the page and any connected video.

An Internet guest cannot use **Auto**, pause, rewind or advance an LFS
replay, or request skin downloads. That guest has the views and the four
**Shots**, and not **LFS panel**, **Skip this camera** or **Use all again**.

#### Replaying the action

*Live session in Spectator.* With the browser window picker and a supported
browser on the LFS PC, you can review up to three minutes of video held in
memory. Quality depends on the captured picture and the browser's recording
capabilities. Pause, resume, jump −10 or +10 seconds or drag the timeline.
**Slow motion**, beside those buttons, goes from 1× to ½×, ¼× and back.
Pressed while live, it starts from the newest moment and falls behind. It
plays without sound until it is back at 1×. The map, standings and
**Actions** follow your local video. LFS and other viewers stay live. Press
**Live** or **Back** to return to live timing and regain camera control. If
the paused moment expires, the browser returns to live automatically. A new
session starts a fresh buffer. Without buffering support you can still watch
live.

*Multiplayer replay (MPR).* The normal link lets you watch without changing
LFS. With [local operator access](#sharing-camera-control), the timeline,
the pause button and **Slow motion** control the replay running in LFS. This
also applies to the LAN operator's **Director** panel. Everyone watching
sees that speed, and the button shows the one LFS reports. If you revoke
that access or close Studio, the replay goes back to normal speed. There is
no separate three-minute buffer for replays.

In **Monitor**, click an event’s timestamp (↶) in **Actions** to watch
from about five seconds before the event or the earliest available point.
In an MPR, LFS jumps to that point and switches the camera to the driver
involved if it can identify them on track. The map target and your A–D
selections stay unchanged. Rewinding a live broadcast shows only the
camera view recorded at the time.

[Back to contents](#contents)

## 13. Track map and elevation

### 13.1. Track map

On the **Track map**, solid lines show the paths the cars actually took
on the recorded laps. Enable **Theoretical line** to see a white dashed
guide derived from the track geometry. The legend and colour scale sit
below the map. A scale bar inside the map indicates distance.

The reference lap is a recording. If you have pinned one for that car
and track, it comes first in the comparison even if its box is unticked.
Otherwise the first lap you select is the reference. The labels `L1`,
`L2` and so on indicate comparison order. With several laps, choose a
**Recorded lap** to highlight it without changing the reference. The
map also follows the lap you choose in Analysis.

Use + and − or the mouse wheel to zoom. Drag to pan. A dot follows the chart
cursor. Select a corner in **Summary** with the distance axis active to zoom
the map to that section. Double-click or press **Fit** to see the full circuit
again.

#### 13.1.1. Colouring the laps

Choose a value under **Colour by**. Until you make a choice, the map
shows a single lap in its own colour. With two laps that have track
position data, it highlights where you gain or lose time. The map
remembers your choice and falls back to **Lap** if the files lack
the necessary data.

| Mode | Interpretation |
| --- | --- |
| **Lap** | Each line has its chart colour. Zoom in on a corner to distinguish overlapping paths. |
| **Time gained / lost** | Green indicates a local gain, red a loss and grey similar pace. Choose another lap to compare with the reference. Both need track position data. |
| **Speed** | Dark blue means lower speed and lighter tones higher speed. Read the scale in km/h. |
| **Throttle / brake** | Green on the throttle, red on the brake and grey when coasting. Intensity shows how much pedal you use. When both are pressed, the stronger input is shown for that stretch. |
| **Tyre state** | Each stretch takes the worst tyre state across the four wheels. Green means grip in reserve, yellow near the limit, orange beyond it and red well beyond it. The [live grip display](#105-reading-grip-at-each-wheel) takes its colour from the level of each tyre, so the same stretch can look different. |

In data modes, the highlighted lap is in colour with the others in thin
grey lines. The change in time gap is smoothed over about 40 m and shown
in seconds per 100 m. If it holds at `+0.30 s/100 m` for 50 m, you lose
about 0.15 s on that stretch. You can see green while you are still
behind on the cumulative delta.

#### 13.1.2. Layers and calibration

**Layers** remembers which items you want to add. Unavailable options
are greyed out. Studio looks for optional files in the application's
data folder (section 16).

- **Aerial picture** shows the calibrated image under your laps by
  default at 35% opacity. Studio includes one of every LFS environment.
  Adjust the strength with **Opacity**. If the picture is out of alignment,
  open **Calibrate map…**. You can move the picture in metres, change the
  scale and tick **Flip image vertically**. The preview updates as
  you edit. Saving applies the calibration to that environment. The
  recorded lap coordinates stay intact.
- **Track edges** shows both sides of the road and any pit paths.
  Analysis, Observer and the overlay share road geometry for 95 layouts.
  The width can vary along the lap. The reference path can be closer
  to one edge than the other. Treat these boundaries as a guide. They
  do not identify exact kerbs or collision limits.
  In Analysis, a matching local path takes
  priority over the bundled edges. For example, put a copy of `BL1.pth`
  in the `smx` subfolder of your data folder for Blackwood GP.
- **Corner numbers** counts turns from the finish line. Numbers appear
  outside the bends and in **Elevation**. Slight changes of direction
  may be left unnumbered.
- **Finish line and sectors** shows the finish and direction of travel
  in white and all available split lines in light grey.
  If a recording lacks splits, the map can use the checkpoints of a
  matching layout without altering lap times. Live maps use the session's
  checkpoints reported by InSim.
- **Theoretical line** starts off. It uses the tables bundled for that
  layout. It offers guidance and cannot predict the fastest lap for
  your car. Enabling it leaves the timing comparison between recorded
  laps unchanged.

#### 13.1.3. Replaying a comparison

The bar below the map replays the reference lap. Dots on the other
laps follow the timing of each recording. If all laps share a common
track position, they are synchronised at the first one they share.
Otherwise each starts at the beginning of its file.

- Play, pause or drag the slider to study a point. The chart cursor
  follows the reference according to the active axis.
- The speed controls take you from 0.25× to 8×. Tick **Loop** to
  restart at the end of the lap.
- Jumping to the beginning or end pauses playback. Stopping hides
  the cursor. Changing the selection resets the replay.

### 13.2. Elevation

**Elevation** plots height in metres against lap position. It draws
a single profile of the track. If track geometry is missing, it uses
a lap with height and position data when available. A dot shows
the chart cursor position.

- The numbers at the top identify the corners on the map. Dashed
  lines mark the finish and dotted lines the splits.
- Orange triangles mark blind crests where the profile indicates
  that less than 60 m of road is in sight. This is an estimate based
  on the track geometry.
- Zoom with the mouse wheel and drag to pan. Double-click to restore
  the full profile.

To add terrain, put the environment's `.smx` mesh in the `smx`
subfolder of your data folder (section 16). With matching geometry
and mesh, a grey band shows ground heights within 25 m of the track.
The coloured strip distinguishes asphalt, kerb, run-off and grass.
The right axis shows banking in degrees. You can use the height
profile without the mesh.

[Back to contents](#contents)

## 14. Menus and replay import

### 14.1. File

- **Open Workspace…** (<kbd>Ctrl</kbd>+<kbd>O</kbd>) changes the folder
  for reading and recording laps.
- **Lap folders…** shows the
  [folders laps are saved in](#44-arranging-laps-in-folders).
- **Refresh Captures** (<kbd>F5</kbd>) scans for files again.
- **Clear Lap Cache** removes cached calculations and reports the space
  freed. The original CSVs remain intact. Each lap may take longer to
  open the first time while Studio recalculates the channels.
- **Import RAF…** converts one lap from a replay.
- **Quit** (<kbd>Ctrl</kbd>+<kbd>Q</kbd>) closes Studio.

To import a lap from an LFS replay, follow these steps.

1. Play the replay. During the lap before the one you want, press
   <kbd>Esc</kbd> in LFS and choose “Output lap data”. Let the next
   lap run from finish line to finish line.
2. Copy the RAF file from `data\raf` to a folder outside LFS.
   Keep the original file.
3. In **File → Import RAF…**, select your copy. You can stop the conversion
   with **Cancel**. Studio saves the lap in the folder of its circuit and
   car and marks it as **Import**.

RAF laps lack signals such as fuel, temperatures, dashboard lights,
steering torque and tyre slip. If a chart depends on these, treat a
missing reading as a limitation of the file. A gap does not mean zero.

### 14.2. View

**Full screen** (<kbd>F11</kbd>) fills the screen with Studio, and the same
key brings the window back. **Choose laps** opens the list of laps, as the
button of the top bar does. Use the panel entries to show or hide individual
panels. **Reset Layout** restores the original arrangement. **Language**
changes the language on restart. **Engineer's button** shows or hides the way
in to [your own assistant](#20-your-own-assistant).

### 14.3. Personalization

Choose from thirteen designs in **Personalization → Skin**. Studio starts
with **LFS Race Engineer**. You can also choose **Aurora**, **90s**,
**Single-seater**, **Rally**, **Emerald**, **Neon**, **Graphite**,
**Carbon**, **Blueprint**, **Voltage**, **CESAV** or **LFS**, which has the
black, blue and gold of the game's logo and the letters of the overlay.
Each skin supports **Dark mode** and **Light mode**. Studio applies changes
immediately and remembers your choices.

The Observer page follows Studio’s skin and light or dark mode without
a refresh, and shows the image of the menu bar in its header. Maps and
video stay unfiltered.

With **Custom skin** you choose your own colours and typefaces. In
**Personalization → Skin**, select **Edit custom skin…**, pick the design to
start from under **Based on**, then set the background, panels, menu bar,
accent and the three text colours, and the typefaces for titles, text and
figures. Studio shows each change at once and warns you when a text colour
has little contrast. Colours with a meaning, such as faster and slower times
or warnings, keep their hue and only adjust how light they are.
**Start again from this design** restores the colours and typefaces of the
chosen design. Use **Save skin file…** and **Open skin file…** to share a
skin. The file holds only colours and typeface names. The thirteen built-in
skins stay available. Choosing one, or **Dark mode** or **Light mode**,
leaves your custom skin saved for later. The Observer page follows your
custom skin too.

Under **Custom image**, select **Choose image…** to put your own image
on the menu bar. Use a PNG, JPG or WebP up to 8 MB and 25 megapixels.
Studio stores a small copy in your local profile. Changing the skin
keeps the image. Select **No image** to hide it or **Live for Speed**
to restore the default logo. The header of the Observer page shows the
same image. Anyone who can open the page sees it, Internet guests included.

On Windows, Studio plays a short sound at startup. To turn it off,
clear **Personalization → Startup sound**.

### 14.4. Configure LFS…

Select **Configure LFS…** next to **Personalization** to check the InSim
connection and copy the chat command. Choose **Driver / Engineer** for the
`cfg.txt` settings or **Spectator** for timing alone.
See [Connecting to LFS](#2-connecting-to-lfs).

**Capture settings…** opens the [recording and forwarding options](#9-recording-a-session).

### 14.5. Help

- **Channel guide…** (<kbd>F1</kbd>) describes the signals, their
  units and how to interpret them.
- **User manual…** (<kbd>Shift</kbd>+<kbd>F1</kbd>) opens this manual.
- **Ask your engineer…** opens the card of [your own
  assistant](#20-your-own-assistant).
- **About** shows the version and available build details, and the Bitcoin
  and Ethereum addresses for supporting the project.

[Back to contents](#contents)

## 15. Car data

Some channels (load transfer, friction use, balance) need a few numbers
about the car, including its mass with the driver, wheelbase, track widths, height
of the centre of gravity, weight distribution, driven wheels and the
grip of the tyres. The charts of what LFS sends, lap comparison and
sectors do not depend on them.

The numbers come from four places, in this order. Each one replaces only
the fields it supplies. All other fields keep their earlier values.

1. The table inside the application, with the 20 cars of LFS. The mass
   is the one published on lfs.net plus a 70 kg driver. The geometry and
   the grip are estimates.
2. A copy of `CAR_info.bin`. Press <kbd>O</kbd> in the LFS garage to
   export the car data. Copy the file from the game's `data` folder to
   `%LOCALAPPDATA%\LFS Race Engineer\car_info`. Create the destination
   folder if needed and keep the original file name.
3. Your own file, `cars.json` in the data folder (section 16), where you
   write the values you want to impose for a car.
4. A calibration, which measures the mass and the weight distribution with
   the car standing still on the track. It is run from the command line
   (`lfs-telemetry calibrate`) and is described in the README of the
   project. That command comes with the installation from source, not with
   the Windows installer.

A car none of them knows, a mod for example, gets the values of a
generic single-seater until you add it to `cars.json`, copy its export
into `car_info` or calibrate it.

When comparing an unfamiliar car, check measured channels such as
speed and brake input first. Treat load transfer and friction use as
estimates until you have checked the vehicle data.

[Back to contents](#contents)

## 16. Files and backups

Recordings go to the workspace, in
[folders by circuit, car and stint](#44-arranging-laps-in-folders). The
default workspace is `Documents\LFS Race Engineer`. Chart PNGs and CSVs go
to the location you choose when exporting. Keep the capture CSVs to
reanalyse or share a complete lap.

In Windows, paste `%LOCALAPPDATA%\LFS Race Engineer` into the File
Explorer address bar to find your settings.

| What | Where in that folder |
| --- | --- |
| window, language, appearance, capture and overlay settings | `settings.ini` |
| thumbnail of your custom menu bar image, if selected | `studio-header.png` |
| last OutSim and OutGauge change per installation, for undo | `telemetry-*.json` |
| the last five versions of each Crew Chief profile changed by Studio | `crew-chief` |
| the telemetry views you saved | `workbooks` |
| your car data and calibrations | `cars.json` |
| copies of car data exported by LFS | `car_info` |
| optional path files and terrain meshes | `smx` |
| legacy data folder, unused by the map | `knw` |
| the place you gave a track picture | `track_overlays.json` |
| the lap cache (safe to delete) | `cache` |
| what Studio shares with [your assistant](#203-what-to-keep-in-mind), the last sessions included | `assistant` |
| the log | `logs\studio.log` |
| diagnostics for unexpected exits, when available | `logs\studio-crash.log` |
| the log of your assistant's connection | `logs\assistant.log` |
| optional custom track images and racing line tables | `tracks` and `racing_lines` |

To move your work, stop recording, close Studio and copy both the
workspace and the data folder. Include any exports you saved elsewhere.
If you change the path to your recordings, open the new folder and
choose the references that pointed to the old path again.

When reporting a problem, include the version from **About**, the
approximate time and the steps that led to it. Share just the relevant
part of the log. Check it first for names, personal paths and network
addresses.

[Back to contents](#contents)

## 17. Three practical workflows

### 17.1. Compare two laps through a corner

1. Filter **Captures** by car and circuit. Click a clean flying lap,
   then tick the lap to compare. Check which lap carries **(ref)**.
2. Open **Summary**. Pick a corner where the gap changes, and use
   [the map](#13-track-map-and-elevation) to place it on the circuit. Compare the braking
   point, speed near the apex and return to full throttle.
3. Read the change in the gap across the corner. If you enter 0.30 s
   behind and exit 0.10 s behind, you gained 0.20 s through that section.
   Check the following straight for the effect of your exit speed.
4. Open **Brakes**, **Engine** or **Handling balance** for the selected
   corner. Compare another clean lap to see whether the pattern repeats.
   Export a PNG to illustrate it or a CSV for the displayed values.

### 17.2. Review a long run

1. Select the individual lap files from one run. Exclude the session
   file and identify the laps affected by stops, traffic or interruptions.
2. Use **Stint** to follow lap times alongside fuel and tyre trends.
   Compare laps at similar fuel levels when possible. Turn to **Sectors**
   to see where consistency changed.
3. Check **Tyres**, **Suspension** and **Dampers** for differences
   between wheels. To compare two particular laps in **Dampers**,
   select those two first.
4. For a signal missing from the analysis pages, open **Telemetry
   channels**, choose **Blank view**, select the chart and tick the
   channels you need. Save the view to use it with the next run.

### 17.3. Drive with live displays

1. In **Overlay**, preview a layer, tick it, then place and lock it.
   Enable **Observer** sharing only if you intend to use its page.
2. For live data without recording CSVs, select **Overlay only (no CSV
   recording)** before pressing **● CAPTURE**. Drive and check that
   speed and gear respond. For a recorded session, clear this option.
3. After driving, press **■ STOP**. If you shared the observer page,
   stop sharing in **Observer**. Check your recording mode before the
   next run.

[Back to contents](#contents)

## 18. Troubleshooting

| What you see | Why | What to do |
| --- | --- | --- |
| The light stays amber | Studio is waiting for InSim or reconnecting | Read the message beside the light. Check **InSim port** in **Capture settings…**. If InSim is off, press <kbd>T</kbd> in LFS and enter the command shown in Studio (`/insim 29999` by default). |
| The light stays grey with LFS open | Studio has not detected LFS | In LFS press <kbd>T</kbd> and enter the command shown in **Configure LFS…**. |
| The light is red but nothing is recorded | The car has not moved yet, you see it from an outside view, or LFS is not sending OutSim and OutGauge | Drive off from the driver's view. If it still records nothing, read the **Capture log** and check the entries in `cfg.txt` with LFS closed (section 2.1). |
| The capture ends at once with an error about a port | Another capture, or another program, is using the port | Close the other program, or change the port in **Capture settings…** and in LFS. |
| A lap has no wheel channels and cannot be drawn by distance | LFS is sending its basic OutSim packet | Close LFS, check that `cfg.txt` contains `OutSim Opts 1ff` and record a new lap. |
| Changes to `cfg.txt` disappeared | LFS rewrote the file on exit | Close LFS before editing, then repeat section 2.1. |
| Restore the previous OutSim and OutGauge settings | A configuration change needs reversing | Close LFS. For automatic setup, select the same folder and confirm **Undo**. For manual edits, restore your backup. |
| **● CAPTURE** fails at once | The workspace is a folder you cannot write to | Choose another one with **File → Open Workspace…**. |
| The overlay windows are not visible over LFS | LFS runs in exclusive full screen | See [section 10.4](#104-lfs-in-full-screen). |
| The overlay shows **NO DATA** | Capture has stopped or samples have stopped arriving | Check the [connection light](#92-connection-light) and the log. If capture is stopped, press **● CAPTURE**. |
| The map or traffic layer shows **Track reference unavailable** | Studio does not recognise this circuit configuration | Check the circuit code. The [live map](#108-live-map-and-colours) and traffic layer both need a reference for that layout. |
| **Track position unavailable** appears | The track is known but valid positions are missing | Check InSim and make sure the driver is on track. **Partial data** in traffic means some positions are missing or approximate. |
| The analysis map has no picture or no theoretical line | The layer is off, or the circuit lacks the data: an open configuration, such as BL1X, has no theoretical line | Open **Layers** and tick it. The laps are drawn all the same. |
| The elevation says the terrain is off | The mesh is missing or unreadable | Check the `.smx` file in your data folder (section 13.2). The height profile still works. |
| Load transfer or friction use look wrong for a mod | The application does not know the car | See section 15. |
| Studio closes at startup after an update | The saved panel layout may be incompatible | Check the version and [logs](#16-files-and-backups). Keep `settings.ini` and your recordings. |
| Windows prompts for network access at startup | Observer may be resuming a page you left shared | Check [Observer](#12-the-observer-tab) mode. You can turn sharing off when reviewing saved laps. |
| The folder looks empty | A filter hides files, scanning is still in progress or the wrong folder is open | Clear the filter, check the path in **Captures** and press <kbd>F5</kbd>. Choose a folder with recording files, not a chart export. |
| The comparison uses a different lap | A reference is fixed for this car and track | Look for the star in the list and check the [reference](#4-choosing-laps-and-setting-a-reference). |
| The lap count differs across pages | A reference can be outside the selection and some laps cannot set best times | Check the boxes, file types and loading progress. |
| Live data appears but no CSVs are saved | Overlay-only mode was enabled | Stop, clear **Overlay only (no CSV recording)** and start again. Earlier laps were not recorded. |
| The **Flags** lamps stay dark | No flag is out or the InSim connection has dropped | Select the layer to see both lamps lit in the preview, then check the [connection light](#92-connection-light). |
| Observer opens but the data stops updating | The page is available but has no fresh timing data | Check the InSim connection. If a capture is running, check incoming samples too. On another screen, check the displayed address and port as well. |
| Sector differences are missing | One sector time is missing or the laps do not match | Check the [session reference](#124-comparing-sectors-live). In a race, wait for both cars to pass the same split on the same lap. |
| The pace average and the trend of the grip disappeared | A pit visit, driver change or data gap interrupted the sequence | Check the [driver panel](#123-observed-driver-panel). The average needs three consecutive timed laps, and the trend four whole laps in a row. After a driver change the lines of the tyres start again. |
| Timing works but there is no video | Video has its own connection | On the LAN, enter Studio’s [video code](#sharing-live-video) in the player. For an [Internet invitation](#sharing-over-the-internet) with video, select **Watch live**. Keep the LFS window open and visible. |
| The code is rejected | The code expired or belongs to the other connection method | A local video code goes in the player. For Internet access the host enters the guest’s code in Studio. Request a new code if the countdown has ended. |
| The map follows a different car from the video | The map target and LFS camera are independent | Use **Follow on map** for your own map. Choosing another driver in **Director** affects everyone watching the stream. |
| **Next stop** is missing | Pit control is unavailable or has not been granted | Check the [driver and pit permissions](#next-stop-f12) in Studio. During a handover, wait for the local driver to return to the same car on track. |
| **Trackside** shows a wall, a fence or a tree | Studio places those cameras from the road of the circuit and cannot know what stands beside it | While that camera is on air, press **Skip this camera**. Its neighbours cover its stretch, and **Use all again** brings it back. |
| **Trackside** is greyed | The circuit has no road table: an open configuration or a very short lap | Use **Front**, **Side** or **Low**, which need no road. |
| There is no **Captions** button in **Monitor** | Captions go over the video, and the engineer's page has none | Start the video in spectator mode; the button appears with the picture. |
| Your assistant does not see your laps | It has not read its settings again, or it has no permission | Quit it completely, open it again and start a new conversation. The [engineer's card](#201-connecting-it) says what is missing. |

[Back to contents](#contents)

## 19. Interpreting the results

- A delta measures time gained or lost relative to a specific lap. Tyre
  condition, fuel, traffic and driving line can all change the result.
  Check more than one clean lap before drawing a conclusion.
- The theoretical best lap adds the fastest eligible sectors. Those
  sectors can come from different laps, so use the total to locate
  potential gains. Check whether you can link the exits and entries.
- Automated connection and VR tests simulate LFS and SteamVR. Results
  on your computer also depend on the headset, driver and display mode.
  See [VR mirror](#11-vr-mirror).
- The car data reader has yet to be verified with a file exported directly
  from LFS.
- The dashed theoretical line takes the gentlest curves that fit on the
  road with the whole car inside. Compare it with the solid recorded
  lines. The best line for a given car also depends on tyres, traffic and
  the next corner.
- The track pictures are the ones the developers of LFS publish on its
  forum. They belong to them and are outside the licence of this
  application.

[Back to contents](#contents)

## 20. Your own assistant

If you use an assistant such as ChatGPT or Claude on this PC, it can read
your laps and your races and go over them with you as a track engineer would.
You ask in its own window, typing or by voice, and it answers there with your
figures. It reads only when you ask it something.

### 20.1. Connecting it

1. Press the round button with the engineer, at the bottom right of the
   window, or choose **Help → Ask your engineer…**.
2. The card lists the assistants of this PC. Press **Connect** beside yours.
   Studio adds itself to the settings of that assistant, leaves a copy of the
   previous ones beside them and changes nothing else.
3. Do the step that the card still asks for. Most assistants read their
   settings only when they open: quit yours completely, also with a right
   click on its icon next to the clock, and open it again.

Studio connects ChatGPT, Claude, Claude Code, Antigravity, GitHub Copilot,
Grok Build, LM Studio Bionic and LM Studio. The last two answer with models
that run on your PC.

For any other that can use local MCP servers, press **See how** beside
**Another assistant** and copy the settings from there. Some also take the
[plugin](https://github.com/fermga/LFS-Race-Engineer/tree/main/plugin), which
does the same. An assistant that comes in either of these two ways has to ask
you first. The button lights up in amber and the card says who is asking:
press **Allow** or **Not now**.

An assistant that you open in a web browser cannot read what is on your PC.
Neither can the Windows apps that take no local servers, such as those of
Gemini and Microsoft Copilot.

### 20.2. Asking it

The card says what the assistant can read at that moment: the lap and the
corner on screen, the session under way or everything you have recorded. It
offers three common questions for that moment, and you can write your own and
press **Ask**. The assistant opens with the question typed, and you send it.
If it cannot be opened that way, the question is copied for you to paste it.

The card is only a shortcut. You can go to the assistant and ask it directly,
also with Studio closed. While you drive, use the voice of its app if it has
one.

| Ask it about | What it reads |
| --- | --- |
| A lap | Where it wins and loses time against another, every corner, the tyres, the brakes, the dampers, the balance and any channel |
| A stint | The pace and how steady it is, the fuel, the tyres and the corners where you keep losing time |
| All your driving | Everything in the folder of your laps, open or not: tracks, cars, best laps and your progress |
| The session under way | Standings, gaps, fuel, tyres, stops and what has happened to each driver, with Studio open and connected to LFS |
| Earlier sessions | The standings of the last ones, their laps and what happened in them |
| Studio | How something is done, from this manual. Ask it to show you a lap or a corner and it opens it in Studio |

The first times it reads something, the assistant may ask you for permission.
If you are going to talk to it while you drive, choose there not to be asked
again.

### 20.3. What to keep in mind

- It reads, and the only thing it can change is what Studio has on screen. It
  cannot touch a setup, a lap or a setting, order a stop or drive.
- What it reads goes to the company of that assistant, like the rest of your
  conversation with it. In a session with more drivers that includes their
  names. With a model that runs on your PC it stays there.
- While an assistant is connected, Studio keeps on this PC what happens in
  the sessions you capture, with the names of their drivers, so that you can
  ask about them later. It holds the last nine, and **Disconnect** deletes
  them.
- It can be wrong. Ask it for the figures behind an answer and check them in
  the charts before you change your driving or your setup.
- **Disconnect** takes its permission away at once and removes Studio from
  its settings. **Change assistant** moves to another one.
- When you update LFS Race Engineer, the installer ends the connection to
  replace the files. Open the assistant again afterwards.
- If you do not want the button on screen, clear **View → Engineer's
  button**. **Help → Ask your engineer…** still opens the card.

[Back to contents](#contents)
