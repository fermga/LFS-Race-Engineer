# LFS Race Engineer: user manual

This manual explains how to use LFS Race Engineer from the installed
application. You do not need Python or a terminal: everything described
here is done in the window. Names in bold are what you see on screen.

## 1. Installation

1. Download `lfs-race-engineer-setup-x.y.z.exe` from the project's
   releases page:
   <https://github.com/fermga/LFS-Race-Engineer/releases>.
2. Run it and follow the steps. You can install for your user only (it
   asks for no administrator rights) or for everybody on the computer.
3. Start *LFS Race Engineer* from the Start menu.

The installer is not digitally signed, so the first time Windows may
show the notice "Windows protected your PC". Choose "More info" and then
"Run anyway". To check that the file is the published one, there is a
`.sha256` next to it with its fingerprint; compare it with what
`Get-FileHash` gives in PowerShell.

The application needs Windows 10 (version 1809) or newer and nothing
else: it brings what it uses. It works with LFS 0.8B or newer.

To update, run the new installer over the old version. If the
application is open, the installer asks you to close it first. Your
captures and your settings are not touched. When you uninstall, you are
asked whether to delete your settings too; the default answer keeps them.

## 2. First start: set up LFS

Studio receives telemetry over the network. It does not read or write
files in the game folder. You set the two telemetry streams once and
enable InSim each time you start LFS.

### 2.1. OutSim and OutGauge

1. Close LFS. It rewrites `cfg.txt` when it exits. Make a backup of
   that file before editing it. If you have never run LFS, start it
   once and close it to create the file.
2. In Studio, open **Tools → Configure LFS…** and select **Copy cfg.txt
   lines**. The lines use the ports in **Tools → Capture settings…**.
3. Open the original `cfg.txt` in the LFS folder with a text editor.
   Replace the OutSim and OutGauge entries with the lines you copied.
   Keep one line per setting and leave the other entries alone.
4. Save the file. The line `OutSim Opts 1ff` enables the wheel channels,
   driver inputs and lap distance.

### 2.2. InSim, inside LFS

Each time you start LFS, go to **Tools → Configure LFS…** and select
**Copy InSim command**. In LFS press <kbd>T</kbd>, paste the command
(`/insim 29999` by default) and press Enter. The light on the capture bar
turns green when Studio connects. Keep the command out of `cfg.txt`.

To check the overlay, select **Overlay only (no CSV recording)** in
**Capture settings…**, press **● CAPTURE** and drive from the driver's
view. Turn on the gear and speed displays in **Overlay**.

### 2.3. Ports

| Service | Port | What it carries |
| --- | --- | --- |
| OutSim | 30000 (UDP) | the car: position, speed, acceleration and, wheel by wheel, load, slip, suspension and temperature |
| OutGauge | 30001 (UDP) | the dashboard: revs, gear, fuel, lights |
| InSim | 29999 (TCP) | the race: laps, splits, positions, flags, pit stops, the other cars |

By default LFS sends to `127.0.0.1` on this computer. If you change a
port in **Tools → Capture settings…**, reopen **Configure LFS…**. For an
OutSim or OutGauge change, repeat section 2.1 with the new lines. For
an InSim change, use the new command in section 2.2.

If LFS runs on another computer, set **InSim host** in **Capture settings…**
to the address of the computer running LFS. In its `cfg.txt`, set
`OutSim IP` and `OutGauge IP` to the address of the computer running Studio.

## 3. The window

```text
┌──────────────────────────────────────────────────────────────────┐
│ File   View   Tools   Help                                       │
├──────────────────────────────────────────────────────────────────┤
│ Laps ▾    ● CAPTURE    Analysis    Overlay    Observer   …       │
├───────────────────────────────────────────────────┬──────────────┤
│ Summary · Sectors · Stint · Brakes · Engine · …   │ Track map    │
│                                                   │ Elevation    │
├───────────────────────────────────────────────────┴──────────────┤
│ status bar                                    cursor position    │
└──────────────────────────────────────────────────────────────────┘
```

- The capture bar, under the menus, is always on show: the button that
  starts and stops a capture, and a light that tells whether LFS is
  running and connected (section 9).
- **Analysis** groups timing (**Summary**, **Sectors** and **Stint**),
  driving (**Brakes**, **Engine** and **Handling balance**) and chassis
  behaviour (**Tyres**, **Suspension** and **Dampers**). Returning to
  **Analysis** brings back your last topic.
- Use **Overlay** and **Observer** to follow a live session.
  At the end of the bar, **Telemetry channels** lets you select
  the data to display and arrange your own charts.
- The panels around them can be dragged to another side, floated as
  separate windows or closed. **Track map** and **Elevation** share one
  place: click the name at the bottom of the panel to change between
  them. **Channels** is the list of the **Telemetry channels** tab: it is on
  screen while that tab is, and leaves its room to the others. The
  **View** menu shows or hides each panel, and **View → Reset Layout**
  puts them back where they were. One more panel, **Capture log**,
  stays hidden until you ask for it in that menu.
- The status bar shows the workspace folder, short messages and, on the
  right, where the cursor of the charts is (in metres or in seconds).

### What the application remembers

The size of the window and the place of the panels, the workspace
folder, the laps you had selected, the view and tab you were
on, the settings of the capture, the overlay modules you had ticked with
their place and settings, and the language. All of it comes back the
next time you start.

### Language

**View → Language** offers **English** and **Spanish**. When you choose
one, the application saves it and offers to restart to apply it. If you
say no, the change takes effect the next time you start it; until then
the whole interface stays in the previous language, never a mix of both.

### Keys

| Key | What it does |
| --- | --- |
| <kbd>Ctrl</kbd>+<kbd>O</kbd> | **File → Open Workspace…** |
| <kbd>F5</kbd> | **File → Refresh Captures** |
| <kbd>Ctrl</kbd>+<kbd>Q</kbd> | **File → Quit** |
| <kbd>F1</kbd> | **Help → Channel guide…** |
| <kbd>Shift</kbd>+<kbd>F1</kbd> | **Help → User manual…** (this manual) |

## 4. Your captures: the Captures panel

Click **Choose laps** at the top left. With a selection, **Laps**
shows how many are selected. Press
<kbd>Ctrl</kbd>+<kbd>L</kbd> to focus the filter. The map stays on the
right. Click a row to load one lap or tick several to compare them.

Move away, press <kbd>Esc</kbd> or click outside to dismiss the list.
**Pin** keeps it open on the left. Close the dock with × to restore the
flyout. The app remembers your choice.

Click **Open folder…** in **Captures** and choose the folder with your
laps. **File → Open Workspace…** and <kbd>Ctrl</kbd>+<kbd>O</kbd> open the
same chooser. The path appears beside the button. Switching folders
clears the previous filter. Studio remembers your choice.

This folder is your workspace. New captures go here too, so you need
write access to record. The initial folder is `Documents\LFS Race Engineer`.

The **Captures** panel lists every capture file of the workspace and of
its subfolders.

| Column | What it says |
| --- | --- |
| **File** | the name of the file |
| **Type** | **Session** for the file of a whole run; **Lap** and its number for one lap; **Import** for a lap imported from LFS. **(partial)** marks a lap that is not complete and **(start)** one that began on the grid |
| **Car**, **Track** | the codes LFS uses, such as `XFG` and `BL1` |
| **Samples** | how many samples the file has |
| **Lap (s)** | the lap time LFS reported or, without it, the time measured in the file. Empty for a session |
| **Dist (m)** | the length covered |
| **Size (KB)** | the size of the file |

- Click a column title to sort by it.
- Type in the box at the top to filter by file, car or track.
- Click a row to load just that lap. Click the box beside a lap to add
  or remove it from the comparison. <kbd>Space</kbd> toggles the current row.
- Filter by car or track before selecting all visible files. The button
  gives the number of files it will select. **Clear selection** clears
  the list of selected laps. Ctrl and Shift still work.
- **Refresh** (<kbd>F5</kbd>) reads the folder again. During a capture
  the laps appear by themselves as they are written.

The reference lap is the one the others are compared with: the delta,
the figures in small print under each number and the map by time gained
or lost are all measured against it. The legend of the laps marks it
**(ref)**.

- Unless you say otherwise, it is the first lap of the selection.
- To fix one, right-click a lap and choose **Use as the reference lap**.
  From then on that lap goes in front of whatever you select of the same
  car and track, selected or not: click any lap and it is compared with
  your reference. A star (★) marks it in the list and in the header of
  the analysis pages. There is one reference per car and track, and it
  is remembered. Any whole lap will do: your best, a team mate's, the
  AI's, an imported one.
- **Stop using it as the reference lap**, in the same menu, goes back to
  the first lap of the selection.

The **Sectors**, **Stint** and **Dampers** tabs look at the laps you
select as they are: a reference lap you did not select is not added to
them.

A session file can be opened like a lap and shows the whole run, but it
is left out of averages, trends and the theoretical best. So are partial
laps and laps started on the grid.

## 5. Analysis pages and the Telemetry channels tab

Select the laps in **Captures**. The six analysis pages share that selection.

| Page | What it shows |
|---|---|
| **Summary** | Time gained or lost against the reference lap in each corner, then speed, throttle, brake and steering |
| **Tyres** | How much grip each tyre uses, where a wheel locked, spun or slid, temperatures and loads |
| **Handling balance** | Understeer and oversteer through front and rear slip, steering response, sideslip and the G-G diagram |
| **Brakes** | Speed, pedal, deceleration, locked wheels, the front share of braking and brake power |
| **Suspension** | Travel and damper speed at each wheel, roll and pitch, camber relative to the road |
| **Engine** | Speed, revs, gear, throttle and wheelspin |

**Go to chart** takes you straight to a section. Choose the lap to read
in the header. The six topics keep that choice as you switch between
them. The first compared lap is the default.

On **Tyres**, **Handling balance**, **Brakes**, **Suspension** and
**Engine**, select a group to put related charts together. **All charts**
restores the full list. **Δ time** toggles the cumulative time difference.

With distance on the horizontal axis, select a corner from the list or
the **Summary** table. The five topics keep that corner and compare
figures against the same stretch of the reference lap. For example,
check how much earlier or later you braked in **Brakes**, then switch to
**Engine** to compare full throttle and exit speed. Corner time covers
only the numbered band. The G-G diagram always covers the entire lap.
**Whole lap** restores the lap figures and the full map.

- The small number beside a reference value is the selected lap minus
  the reference. For percentages, pp means percentage points. For
  instance, going from 64% to 62% gives −2 pp. Only lap time differences
  use green for time gained and red for time lost.
- Move the cursor to read the nearest recorded values beside each graph.
  Each channel shows the reference, including individual wheels. A
  single continuous channel also shows the signed difference when
  the displayed values differ. The horizontal axis
  uses metres or seconds. With two or more laps in distance mode the
  delta graph shows cumulative time gained (−) or lost (+) in seconds.
- Click the information symbol next to a graph or figure for details. The
  four wheels of a quantity are four small graphs placed like the
  wheels of the car seen from above: front left and front right on top,
  rear left and rear right below, all four on one scale. A yes/no
  channel (a wheel locked) is a strip with a lane per lap.

All the graphs of a page zoom and move together, and the crosshair is
the one of the track map and of the other tabs. What section 5.4 says
of units, scales and colours holds for these pages too. The shaded bands
on the graphs are the corners of the track, with the numbers they have
on the map.

Click ⓘ beside a figure or graph to read its explanation. Press Esc
or click outside the box to close it.

In **Summary**, each **Corner by corner** row shows entry, minimum and
exit speeds. The apex is the tightest point of the bend. Both laps use
the same apex.

- **Brakes** gives the distance before the apex where you began braking.
  With `146 (16 m earlier)`, you braked at 146 m and the reference at 130 m.
- *Full throttle* gives the distance after the apex where you reached
  98 % throttle from minimum speed onwards. Negative means before the
  apex. With `89 (19 m later)`, the reference was at full throttle 70 m
  after the apex.
- Brackets compare against the reference when both values are available.
  The last column gives seconds lost (+) or gained (−). **Straights** and
  **Lap** complete the table. Click a corner to move the cursor to its apex
  on the graphs and map.

**At the limit** gives the percentage of lap time with at least one tyre
at or above 0.95 on `SlipFraction`. This can happen without sliding.
*Past the limit* shows seconds of locking, wheelspin or sliding for
each corner. These events can overlap.

Use **Telemetry channels** to inspect individual signals such as damper
speed at each wheel through a corner. Select a chart, search **Channels**
for the parameter and tick the wheels you want to compare. Only the chart
outlined in blue changes.

### 5.1. Choosing and saving a view

A view groups all the tabs in **Telemetry channels** and their charts.
You can reuse it with any set of laps. The laps come from **Captures**
and are stored separately.

The selector at the top lists two built-in views followed by your own.
Choose **Blank view** to start with one empty chart, then tick the
signals you want to compare in **Channels**.

**Standard view** organises the charts into six tabs.

| Tab | What you can compare |
| --- | --- |
| Pedals | Throttle and brake position, how quickly each pedal moves, pedal overlap, coasting and braking while steering. |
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

### 5.2. Organising tabs and charts

- Choose **Tab** under **+ Add** to create a tab. Double-click its name
  to rename it or drag the tab to move it. Right-click for **Rename tab…**
  and **Close tab**.
- To add a chart to the current tab, open **+ Add** and choose **Graph**,
  **Bar** or **XY scatter**.
- Click a chart or its title to make it active. Its channels appear on
  the right. **Solo chart** enlarges the active chart. Press again to
  restore the other charts without losing the zoom.
- The arrows on the title bar move a chart up or down and the cross
  removes it. Drag the line between two charts to adjust their height.
  The pencil opens **Edit chart** to change the title, type and channels.

Each chart type offers a different way to compare signals.

- A **Graph** holds up to eight channels. **Overlaid** groups compatible
  channels by scale and unit. Untick it to see each in its own row.
  **Norm.** scales each trace from 0 to 1.
- **Bar** groups bars by channel, one bar per lap. **At cursor** switches
  between the lap mean and the last sample under the cursor. The bars
  show lap means until the first cursor position arrives.
- **XY scatter** plots one channel against another. Tick X first, then
  Y. You can also search the editor and use **Assign to X** or
  **Assign to Y**. The G-G diagram on the Forces tab plots lateral
  against longitudinal acceleration.

### 5.3. Choosing channels in the side panel

**Channels** groups signals by subject. Tick a channel to add it to the
active chart and untick it to remove it. If you close the panel, reopen
it from **View** while in **Telemetry channels**.

| Group | What is in it |
| --- | --- |
| **Driver** | what the driver does: throttle, brake, clutch, handbrake, steering, steering torque |
| **Vehicle** | the speed on the speedometer and the true speed over the ground |
| **Engine** | revs, gear, fuel, turbo |
| **Chassis** | acceleration, velocity, rotation and attitude of the car |
| **Suspension** | per wheel: travel, load, damper speed, steering angle |
| **Tyre** | per wheel: slip, forces, temperature, contact with the ground |
| **Derived** | what the application computes: understeer, load transfer, friction use and more |
| **Track** | the track where the car is: curvature, slope, width, distance to the reference line |
| **Aids** | dashboard lights: traction control, ABS, pit limiter, indicators |
| **Lap** | time and position on the lap |
| **Context** | the session: car, track, weather, lap and split times |

Search by name, group, CSV identifier or unit. Search accepts several
words and ignores accents. *Available* shows numeric channels in the
reference lap. **Selected** shows the active chart's channels. You can
combine both filters. Searching preserves the selection and channel order.

A preset saves the channels of a single chart. Choose **Defaults**,
**Friction circle**, **Load transfer** or a saved preset to replace the
active chart's channels. In **Actions**, use **Save…** and **Delete** to
manage presets, **Clear all** to untick every channel, or **Expand** and
**Collapse** to show or hide groups.

**Help → Channel guide…** (<kbd>F1</kbd>) explains every channel: what
it measures, its unit and how to read it.

### 5.4. Reading the charts

- Use **Distance** to compare positions in metres from the finish line
  or **Time** to compare seconds from the start of each file. The track
  map and elevation follow this choice. Distance is negative from the
  starting grid to the first crossing of the finish line.
- Move over a graph or play back the lap on the map. At the bottom of
  **Channels**, the active chart's readings show the nearest recorded
  sample. L1 is the reference. With three or more laps, pick which
  one to read beside it without changing the curves. The last point
  stays visible after you leave the graph. A dash means no sample is
  available. Readings keep their units on normalized charts.
- The mouse wheel zooms in and out along the lap and dragging moves the
  view. A double click on a graph shows the whole lap again, and
  **Reset zoom** does it for every graph on the tab. With **Link X**
  ticked, all the graphs on the tab zoom and move together.
- The strip under the buttons identifies laps as L1, L2 and so on. In a row with one
  channel each lap has its own colour. In a row shared by several
  channels each channel has a colour, named in the line above the plot,
  and the laps differ by the style of the line (solid, dashed, dotted),
  as the strip shows. The four wheels always have the same colours and
  are named FL, FR, RL, RR (front left, front right, rear left, rear
  right).
- Every channel is drawn in the unit a driver reads (km/h, degrees,
  per cent, g, kN, mm, °C), whatever unit the file stores, and its axis
  follows a rule of its own: a pedal runs from 0 to 100 %, an
  acceleration is centred on zero, a speed starts at zero. The range
  comes from the bulk of the lap, so a single spike (a wheel spinning
  for an instant) runs off the plot and does not flatten the rest. The
  four wheels of one quantity share one scale in every graph, so a
  front and a rear wheel can be compared at a glance. The axis does not
  change when you zoom along the lap.
- A yes/no channel (a wheel locked, a light on) is a thin strip, filled
  where it is on, with one lane per lap.
- With two or more laps by distance, **Δ time** toggles the time gap to
  L1 in seconds. Above zero you are behind and below zero you are ahead.
  This strip follows the cursor and zoom. When the laps have
  the splits of LFS, a dashed yellow line in it shows the theoretical
  best (the best sector of all the laps, sector by sector) and dotted
  lines mark the splits.
- In a diagram of two accelerations (the G-G diagram) the circles mark
  0.5 g, 1 g, 1.5 g of total acceleration.

A capture made without the full OutSim packet has no position on the
track: it can be drawn by time only. The channels a lap does not have
are greyed out in the **Channels** panel.

### 5.5. Exporting

In **Analysis**, click **PNG** beside a graph to save its image or
**CSV** to save the data. Distance and time charts export the visible
stretch. Wheel graphs include all four wheels. The G-G plot includes
both coordinates of the points. The delta strip has its own buttons by
the lap legend.

In **Telemetry channels**, select a chart. In tight spaces the buttons
shorten to **PNG** and **CSV** and keep their menus.

**Export PNG…** saves an image. Under the arrow, choose **Active chart…**
for just the selected chart or **Whole tab…** to include all charts on
that tab, even in **Solo chart** mode. The heading identifies the car,
track, x-axis and visible stretch. The legend gives each lap's time,
colour and line style. The file description also includes the heading.

**Export CSV…** saves the active chart's data. For a line graph this
includes every sample in the visible stretch for each lap. Columns use
the units shown on screen (km/h, %, degrees, g, kN). Lines beginning
with `#` identify the car, track, laps and their times, reference lap,
x-axis and stretch. They also explain each column's meaning, sign and
source.

With **Distance** on the x-axis, the menu also offers a table with one
row every 5 m for the active graph or all line graphs on the tab. Each
row includes position, lap clock, time gained or lost to the reference
and each channel's mean over those 5 m. A yes/no channel is 1 if it
was on at any point in that interval. A lap of Blackwood takes about
660 rows instead of 11 000.

Open these files in a spreadsheet or read them in Python with
`pandas.read_csv(path, comment="#")`.

## 6. The Dampers tab

The header highlights the largest change in high-speed sample share
between A and B. It identifies the wheel, compression or rebound and the
difference in percentage points (B − A) at the chosen threshold.

One histogram of damper speed per wheel for the first lap of the
selection, laid out like the car: front wheels on top, rear wheels
below. Rebound (the suspension extending) is on the left and bump
(compressing) on the right; the height of each bar is the share of the
lap spent at that speed. The four histograms have the same scale, so the
height of the bars can be compared from one wheel to another.

The two dashed lines separate low speed (the body rolling and pitching)
from high speed (bumps and kerbs), and each region is named above the
plot. **Low-speed boundary** sets where: 25 mm/s unless you change it.

The hatched bar at each end, apart from the others, is the share of the
lap spent beyond the range of the histogram (faster than 200 mm/s), with
its figure. It does not count for the scale.

Under each histogram a table gives, for rebound and for bump, the mean
speed and the share of the lap at low and at high speed. The time the
car stands still is left out and stated apart.

With two laps selected, the second is drawn as an outline over the first
and the table shows both, A and B, and the difference between them. The
line at the top says which lap is A and which is B.

Use it to see whether the left and right sides work alike, whether too
much time is spent at high speed, and how a change of dampers moved the
split between bump and rebound.

## 7. The Sectors tab

Select a lap in the table to see its largest loss against the best
eligible time for each sector. The percentage is that sector's share
of the sum of all sector losses on this lap.

Each sector uses the interpolated time at its boundaries. Their sum
can differ slightly from the recorded lap time in Summary and Stint.

- The tiles at the top give the **Best sector sum**, the **Theoretical best**
  (the sum of the best time in each sector), the **Time to find** (the
  difference between the two) and the best time of each sector with the
  lap that set it.
- The line under them says how many sectors there are and where they
  come from (**InSim splits** when LFS reported them, three equal parts
  of the lap otherwise), and which laps do not count for the best
  sectors.
- The table has one row per lap, one column per sector and one for the
  **Sector sum**. Each cell shows the time and, beside it, the difference
  to the best of its column. The best of each column is in green and the
  worst is lightly marked; the last row is the theoretical best. Click a
  column title to sort by it.
- The chart shows the time each lap lost to the best of each sector, in
  seconds: one group of bars per lap and one colour per sector, all on
  one scale.

Only complete flying laps compete for the best sectors. A lap started on
the grid is shown dimmed, its bars as outlines, and named as not counted;
a partial lap is not shown.

## 8. The Stint tab

Use **Read lap** to compare the time with the fastest eligible lap.
The gap to the previous lap appears only for consecutive laps in the
same session. Two timed laps give a single change of pace.

Select the laps of a run. Use **Read lap** to inspect one lap in all the
graphs at once. The vertical line and values beside each title follow
that lap. Choose **All laps** to return to the overview.

The tiles at the top give the number of laps with the car and the track,
the best and the mean lap, how regular the laps were (the standard
deviation of the laps averaged), the theoretical best and its gap, how
much slower or quicker each lap is than the one before, the fuel used
per lap and the laps the tank still holds (in amber under two laps, in
red under one), the top speed and the peak accelerations. Under them, a
line names the laps that are not part of the averages and the laps with
a pit stop.

Eight charts follow, one point per lap, with the lap number along the
bottom:

1. **Lap times**: points joined by a line on an axis fitted to the
   times, with the best lap as a dashed line. A lap that is not in the
   averages is hollow; if it is off the axis, it is an arrow at its edge
   with its time.
2. **Fuel left at the end of the lap**: per cent of the tank.
3. **Fuel used per lap**: per cent of the tank, on a scale of its own.
4. **Tyre temp end-of-lap**: one line per wheel.
5. **Peak vertical load (suspension)**: the highest load on each wheel.
6. **Friction use p95 (circle saturation)**: how close each tyre came to
   its limit; the dashed line is the limit.
7. **Grip index (per wheel)**.
8. **Damper work — RMS shaft speed**.

The colours of the four wheels are in the line above the charts
(**Wheels**), which stays in place while the charts scroll. A chart the
laps have no data for is not shown.

Laps are shown in the order they were driven. Session files, partial
laps and laps started on the grid are not part of the averages.

## 9. The capture bar

The strip under the menus records what LFS sends into the workspace and
tells you how the link to LFS is. It is on show whatever tab is open.

### 9.1. Capturing

1. Press **● CAPTURE**. You can do it in the LFS menus, in the garage
   or on the track.
2. The capture waits for LFS and then for the car to move. From then on
   it records, and the button reads **■ STOP**.
3. Press **■ STOP** when you finish. The files are closed and the
   capture ends.

The button is greyed for a moment after each press, while the capture
starts or stops. The line under the light says what the capture is
doing, and an error stays there until you press the button again. Once
a capture has started, **Laps recorded** counts the laps written, and
the number after it the samples taken.

LFS sends the telemetry of the car only while you see it from the
driver's view or from a custom view. From an outside view (press V in
LFS to change it) the capture stays waiting and nothing is recorded.

### 9.2. The light

A light and a line of text, next to the button, tell how the link to LFS
is. They work without a capture too: the application looks for LFS by
itself every two seconds.

| Light | What it means |
| --- | --- |
| grey | LFS is not running |
| amber | LFS is running and InSim is closed: the text says what to type in LFS (`/insim 29999`, with the port of the capture settings). Also while a capture waits for LFS, or has lost it and is connecting again |
| green | connected: the text names the version of LFS, the track, the car on screen and the view. From an outside view it warns that LFS sends no telemetry from there |
| red | a capture is recording |

A capture started with **Overlay only (no CSV recording)** leaves the
light green: nothing is being recorded.

To look, the application keeps a connection of its own to LFS, apart
from the one of the capture, under the name `RaceEngineer UI`. It only
listens and asks LFS for its state; it never sends it a command. If LFS
runs on another computer the application cannot tell whether it is
running: the light is amber and the text says that InSim cannot be
reached.

### 9.3. Capture settings

**Settings…**, on the bar, opens the options of the capture; so does
**Tools → Capture settings…**. They are remembered, and what you change
is used by the next capture.

| Field | What to put |
| --- | --- |
| **Filename stem** | the beginning of the names of the files (`stint` unless you change it) |
| **InSim host** | `127.0.0.1` when LFS runs on this computer |
| **InSim port** | 29999 unless you used another number in `/insim` |
| **OutSim port**, **OutGauge port** | 30000 and 30001 unless you changed them in LFS |
| **Overlay only (no CSV recording)** | tick it to feed the overlay without recording anything |

**Share with other programs.** LFS sends its telemetry to one port, and
only one program can listen on it. To use another program at the same
time, the capture passes on what it receives while it runs:

| Field | What it does |
| --- | --- |
| **Crew Chief** | sends a copy of OutSim to port 30000, where Crew Chief listens |
| **SimHub** | sends a copy of OutSim to port 63393 and of OutGauge to port 63392, where SimHub listens |
| **Also send OutSim to:**, **Also send OutGauge to:** | other programs: a port (`4445`), or a host and a port for another computer (`192.168.1.20:30000`), separated by commas |

Crew Chief uses the default OutSim port. When you select it, the capture
switches to port 30002. Close LFS, open **Tools → Configure LFS…** and
copy the updated lines into `cfg.txt` as in section 2.1. Check that the
file now contains `OutSim Port 30002`.

Keep SimHub's automatic configuration of LFS off. Otherwise LFS will
send to SimHub alone. The other programs receive telemetry while a
capture runs. **Overlay only (no CSV recording)** is enough.

### 9.4. The capture log

**View → Capture log** opens a panel with the messages of the capture.
It is hidden until you ask for it, and it is where to look when a
capture fails without saying why.

### 9.5. The files of a capture

Each capture gets a folder of its own in the workspace, named with the
filename stem, the date and the time. It holds:

- the file of the whole session;
- one file per lap, named with the car, the track and the lap number.
  The file numbered 00 is the run from where you started to the first
  time you cross the finish line: the lap out of the pits, or the first
  lap of a race from the grid. A lap cut short by **■ STOP** is kept
  too. The **Captures** panel marks them **(partial)** or **(start)**.

Files are written while you drive, so a capture that ends badly keeps
what it had recorded. Laps are cut at the finish line, and each lap
carries the time LFS gave it.

If LFS is closed or restarted during a capture, the capture connects
again by itself.

## 10. The Overlay tab

Open **Overlay** to prepare the windows you want to see over the game.
You can preview them before starting a capture. To receive live data,
press **● CAPTURE** on the top bar. To drive without saving laps, first
tick **Overlay only (no CSV recording)** in **Capture settings…**.

The overlay uses Oxanium for large readouts and Segoe UI for labels,
units, lap times and standings. Oxanium comes with the application.
The same fonts appear in VR. If Oxanium cannot load, the large
readouts also use Segoe UI.

### 10.1. Modules

Under **Layers** on the left, the modules are grouped into **Timing**,
**Car** and **Race**. The counter shows how many layers are ticked out
of the total available.

- Select a layer by name to see its description, **Preview with sample
  data** and settings on the right. You can try the settings without
  opening the window over the game.
- Tick the box next to the name to show the layer and untick it to
  hide it. **Deselect all** hides every layer and keeps its settings.
- Studio saves changes automatically. When you reopen the application,
  the layers you left ticked return with their position, size and
  opacity.

**Timing**

| Module | What it shows |
| --- | --- |
| **Delta bar** | the time you are gaining or losing against your best lap of this capture, at this point of the track: the number in seconds (`−0.4`, `+1.2`) over a bar that grows from its centre mark, to the left in green while you gain and to the right in red while you lose. The ends of the bar are its full scale; an arrowhead at an end means the difference is larger than that |
| **Speed delta** | the same bar for speed: how many km/h faster (green, to the right) or slower (red, to the left) you are now than on your best lap at this point |
| **Session info** | the kind of session, your position and lap, the current, last and best lap, the delta, the gaps ahead and behind, and the standings: a row per car with its lap, its last lap (its best lap outside a race), the gap to the leader, the interval to the car ahead and its pit stops. In a fixed-lap race, the header shows the current lap and total, for example 9/20. A light blue marker highlights your row. Position, lap and delta keep their places in the compact layout. |
| **Gap ahead**, **Gap behind** | the seconds to the car ahead of you and to the car behind you in the standings, with its position and the distance in metres |

**Car**

| Module | What it shows |
| --- | --- |
| **Gear** | Forward gears appear in white, neutral (N) in light blue and reverse (R) in yellow. |
| **RPM bar** | Shows the revs as a number and on a bar marked every 1000 rpm. At 84 % of the configured redline, the shift light shows one upward chevron on a yellow background. At 95 % and above, it shows two chevrons on a red background. |
| **Speed** | the speed in km/h |
| **Fuel %** | Fuel percentage and a bar with quarter-tank marks. Yellow means fuel is low, red means the tank is nearly empty. |
| **Laps of fuel** | Range shows how many laps the fuel will last at the current consumption rate. In a fixed-lap race, “At finish” shows the estimated surplus (`+0.9`) or shortfall (`−0.4`) in laps. When available, this margin carries the warning colour. |
| **Grip** | Each percentage shows how much grip that tyre has left. The number changes from green to yellow near the limit, orange past it and red far past it. The top lamp shows a fuchsia padlock for a lock-up, the middle lamp a white circular arrow for wheelspin and the bottom lamp a turquoise double arrow for lateral slip. Several can light up at once. |
| **G-meter** | a dot that moves with braking, acceleration and cornering on a dial with a ring every half g: green under half a g, yellow from there and orange from 1 g. The number is the total, in g |

**Race**

| Module | What it shows |
| --- | --- |
| **Flags** | Only active flags appear, blue on the left and yellow on the right. Both can appear together. The layer hides when the last flag clears or the signal is lost, including in VR. |
| **Track traffic** | Your light blue row stays in the middle. The two nearest cars ahead appear above you and the two nearest behind appear below. The closest cars sit next to your row. The left column shows estimated metres along the track, even across the finish line. The right column shows race position. Lapped cars count and cars in the pits are excluded. This layer needs a recognised track and a capture with InSim track positions. |
| **Pit limiter** | When enabled, this layer appears only while InSim places the observed car in the pit lane. It shows speed, limit and difference even with the limiter off. The side lamps flash when the limiter is on. The gap is green at least 1 km/h below the limit, red more than 1 km/h above it and yellow in between. The layer disappears on exit or signal loss, including in VR. |
| **Radar** | You see cars in every direction within the current range. Your light blue car points up in the centre. The nose and windows show which way each rival faces. The rings mark the distances at which cars change colour. A split yellow lamp indicates a nearby car on that side. A solid red bar means the other car now overlaps yours. |

The height of the side lamp shows how far ahead or behind the other
car is. A white outline marks the cars immediately ahead and behind in
the standings. For cars outside the radar, the upper right arrow shows
the distance ahead and the lower right arrow shows the distance behind.
The lower left corner gives the current range.
As a car draws near, the radar reduces the range to half and then a
third to show more detail.

On the timing and grip displays, green means you are gaining time or
have grip in hand. Yellow warns that you are near the limit and orange
means you have passed it. Red can indicate lost time, excessive slip
or a nearly empty tank. Blue is reserved for the blue flag.

### 10.2. Placing the windows

- When you first enable a layer, timing modules appear on the left,
  car modules along the bottom and race modules on the right.
- Drag the window over the game to move it. Drag its bottom right
  corner to resize it. The contents scale to fit.
- **Lock overlays (clicks go through to the game)** stays at the bottom
  of **Overlay**. Tick it when you have placed the windows so that
  clicks reach LFS. Untick it to move or resize them. The windows
  leave keyboard control with LFS.

If data stop arriving for about a second and a half, the windows dim
and show **NO DATA**. A stationary car that is still sending data
shows a speed of `0` km/h.

### 10.3. Settings

Select the layer by name. Under **Background opacity**, move the
slider or enter a percentage from 20 % to 100 %. The numbers stay
opaque and gain a dark outline on a faint background for readability.
**Original size** restores the initial window size even if the layer
is hidden.

Some layers also have their own settings.

- In **Radar**, **Scale** sets the range in metres. **Red**, **Yellow**
  and **White** set the ring distances and the colours of the cars.
  The side lamps depend on the positions of the cars and operate
  independently of the rings.
- In **Delta bar**, **Full scale (±)** sets the gap that fills the bar.
  The default is 2000 ms.
- In **RPM bar**, **Redline** sets the end of the bar and the reference
  for shift warnings. The default is 8000 rpm.
- In **G-meter**, **Full scale** sets the acceleration at the edge of
  the dial. The default is 2 g.
- In **Pit limiter**, **Speed limit** tells the overlay which limit
  to compare your speed against. The default is 80 km/h.
- In **Session info**, **Compact layout** hides the standings. You can
  also double-click the unlocked session window to switch layouts.

### 10.4. LFS in full screen

Select **Display and VR** below the list of layers. Under **Display
compatibility**, **Borderless window mode** helps keep the windows
visible over LFS. It is enabled by default.

In exclusive full screen, Windows prevents the layers from appearing
over the game. Run LFS in a window or, with LFS closed, set
`Full screen window 1` in its `cfg.txt`. This desktop limitation does
not affect the VR headset.

## 11. VR mirror

Connect your headset and start SteamVR. In **Overlay**, select
**Display and VR** and tick **Mirror in SteamVR**. The layers you have
ticked also appear in your headset. Unticking a layer hides it in
both places.

- Each panel shows the same data as on the desktop. It stays in a
  fixed position about 1.5 m in front of the seat when you turn your
  head. Desktop size, position and opacity apply only to the monitor.
- To centre the panels, look straight ahead from the cockpit and
  recentre the view in SteamVR or LFS.
- The text below the checkbox shows the connection status, which
  headset is connected and whether SteamVR is showing LFS.
- If SteamVR is unavailable, the box unticks itself and a message
  explains why. If you close SteamVR, tick the box again after
  restarting it.

If the headset shows **NO DATA**, check that a capture is running and
receiving data from LFS.

## 12. The Observer tab

The tab shows browser access and session status separately.
Use it during a race, qualifying or practice.

1. Tick **Enable observer page**. When the page is **Available**, click
   **Open in browser** to see it on this computer.
2. To view it on a phone, tablet or another computer, tick
   **Allow access from my local network**. Any device on that network
   can then open the page. Windows may ask for permission.
3. Click **Copy address** and open the link on the other device. If
   there are several addresses, **Copy addresses** copies one per line.
   Choose the one on the network the two devices share.
4. Start a capture for live timing. Overlay-only mode works too. The
   tab shows the observed driver's lap alongside the leader's lap. The
   last lap shows the gap to the driver's personal best. The personal
   best shows the gap to the fastest lap of the session.

If the telemetry stops, **Data paused** indicates that the browser
keeps the most recent update. The page is read-only and sends no
commands to LFS. Both choices are saved between sessions. The light
blue highlight marks the observed driver on the board and map.

| Part of the page | What it shows |
| --- | --- |
| The top line | The track, the kind of session, the lap of the race with a bar of how much of it is done, the fastest lap and who holds it, and the flag of the track: clear, yellow (with the name of the car that is slow or stopped where it is a danger) or chequered once the race is won. |
| Positions | The classification. In a race, by position, with the gap to the leader and to the car in front, the last and the best lap and the pit stops; in practice and qualifying, by best lap. For a few seconds a green arrow marks a car that has gained a place and a red one a car that has lost it. A last lap in green was that car's best; in purple, the best of the session. On a wide screen each car also has, after its last lap, the time of each sector of that lap (S1, S2, S3…), with the same colours: green for that car's best time in the sector, purple for the best anybody has done in it. A small flag after a name is the flag that car is being shown, or the chequered one if it has finished. |
| Observed driver | Position, the driver's lap and the gap to the leader in a race or the fastest time in qualifying and practice. You also see gear, speed, revs, pedals, fuel, lap times and the last lap's sectors. A negative change per lap in the gap to the car ahead or behind means the two cars are getting closer. |
| Track | The track with every car on it, numbered by position. Yours is light blue, a car in the pits is grey, and the holder of the fastest lap has a purple ring. A car that is shown the blue flag turns blue and carries a small blue flag; a car a yellow flag is out for has a yellow ring round it and a yellow flag. |

Fuel is shown as a percentage and an estimated number of laps.
In a fixed-lap race, a driver on the lead lap can also see the
estimated margin at the finish. For example, “Finish ≈ +1.2 laps”
means there should be fuel for about 1.2 extra laps. A negative number
indicates the shortfall at the current consumption rate. The estimate
disappears if the signal drops or the driver has finished.

Good to know:

- The page has no password: whoever is on your network and has the
  address can see it. It shows the session and nothing else of your
  computer. On a network you do not trust, leave the second box
  unticked.
- It cannot be opened from outside your network.
- The port is 8765. If another program has it, the application takes a
  free one and shows it in the address.
- When the capture stops, the page keeps the last picture and says it
  is waiting; when Studio is closed, it says there is no signal.
- The sectors are the ones LFS times: a track with two split lines has
  three. A lap for which LFS did not give every split shows none, and a
  track without split lines has no sector columns. On a phone, and on a
  window too narrow for them, the table leaves them out: yours are
  always in your panel.
- What a gap changed over a lap is read each time you cross the line,
  so it needs two laps of the race against the same car before it
  shows, and it starts again when that car is another one.

## 13. The other panels

### 13.1. Track map

The circuit seen from above, fitted to the track, with a dot where the
cursor of the charts is. A bar in a corner gives the scale. The mouse
wheel zooms, dragging moves the map and a double click fits the track
again.

Three laps drawn on a circuit in three colours are one line: at that
size they differ by a pixel. So the map paints one lap with one piece of
data, as a wide line, and draws the other selected laps as thin grey
lines under it. **Colour by** chooses the data:

- **Lap**: every lap in its own colour, the one it has on the charts.
  This is what you see with a single lap.
- **Time gained / lost**: where the painted lap gains time (green) or
  loses it (red) against the reference lap, which is the first one you
  selected; grey where the two are level. It needs two laps, and it is
  what the map shows as soon as you select two. The numbers are seconds
  per 100 m: 0.3 means three tenths lost in a corner 100 m long.
- **Speed**: darker where the car is slow, lighter where it is fast.
- **Throttle / brake**: green on the throttle, red on the brake, grey
  while coasting; the stronger the colour, the more pedal.
- **Tyre state**: the wheel that is worst off at each point, in the four
  colours of **Grip** in the overlay (section 10.1): grip in
  hand, near the limit, past it, far past it.

The colour scale stays below the map. Solid lines show your selected
recordings. Use **Recorded lap** to highlight a lap when comparing
several. Selecting a corner in Summary with the distance axis active
zooms the map to that corner. Double-click or press **Fit** to see
the full circuit again.

**Layers** switches what is drawn besides the laps, and the map
remembers it:

- **Aerial picture**: the picture of the track, under everything else.
  **Opacity** sets how strong it is and **Calibrate map…** moves or
  scales it if it does not line up with the laps.
- **Track edges** draws both sides of the road from a local path file.
  For example, copy `BL1.pth` into `smx` in your data folder (section 16).
- **Corner numbers**: the corners, counted from the finish line, each
  number beside the track on the outside of the bend. A bend that
  hardly turns the car is not counted. The same numbers run along the
  top of the **Elevation** panel.
- **Finish line and sectors**: a short bar across the track at the
  finish line and at each sector line (S1, S2).
- **Theoretical line** draws a white dashed guide calculated from the
  track geometry. It is independent of the recorded reference lap.
  It does not predict the fastest line for a particular car.

The app looks for optional map files only in your data folder. Unavailable
layers are greyed out. The theoretical line uses the included track tables.

The bar under the map replays the first lap of the selection: play and
pause, stop, slower, faster, jump to the start or to the end, and a
slider to go to any moment. The cursor of every chart follows, and the
other selected laps run alongside as dots. **Loop** starts again at the
end.

### 13.2. Elevation

The height of the track along the lap, in metres, as one profile with a
dot at the cursor. It is the profile of the track itself: the selected
laps are not drawn one by one, because every lap climbs the same hills
and their lines lie on top of each other to the centimetre.

- The numbers along the top edge are the corners, the same ones as on
  the track map. The dashed lines are the finish line and the dotted
  ones the sector lines.
- Orange triangles mark blind crests, where less than 60 m of road is in
  sight. The line above the plot says so while there are any.
- The mouse wheel zooms and dragging moves the view; a double click
  shows the whole profile again.

For terrain, place a copy of the environment's `.smx` mesh in the
`smx` folder of your data folder (section 16). The panel adds a grey
band for nearby ground heights, a strip coloured by road surface and a
separate axis for banking. The height profile works without the mesh.

## 14. The menus

### 14.1. File

- **Open Workspace…** (<kbd>Ctrl</kbd>+<kbd>O</kbd>): choose the folder
  of your captures.
- **Refresh Captures** (<kbd>F5</kbd>): read the folder again.
- **Clear Lap Cache**: delete the lap cache and say how much room that
  freed. The cache keeps the computed channels of each lap so that
  opening it again is fast; deleting it loses nothing, and the next
  opening of each lap takes a little longer.
- **Import RAF…**: import a lap from an LFS replay (see below).
- **Quit** (<kbd>Ctrl</kbd>+<kbd>Q</kbd>).

To analyse a lap from a replay, yours or another driver's: watch the
replay in LFS and, during the lap before the one you want, press
<kbd>Esc</kbd> and choose "Output lap data". LFS writes the next lap,
from finish line to finish line, to `data\raf` in its folder. Copy the
RAF to a folder outside LFS and select that copy in **Import RAF…**.
Studio creates a lap in a new folder of the workspace. It appears in
**Captures** as **Import**. The progress window has a **Cancel** button.
A RAF lap has no fuel, temperatures, dashboard lights, steering torque
or tyre slip. Those channels stay empty.

### 14.2. View

One entry per panel, to show or hide it; **Reset Layout**; and
**Language**.

### 14.3. Tools

- **Capture settings…**: the options of the capture (section 9.3).
- **Configure LFS…** shows the lines for `cfg.txt` and the InSim
  command to copy (section 2).

### 14.4. Help

- **Channel guide…** (<kbd>F1</kbd>): what each channel measures and how
  to read it.
- **User manual…** (<kbd>Shift</kbd>+<kbd>F1</kbd>): this manual.
- **About**: the version you are running.

## 15. Car data

Some channels (load transfer, friction use, balance) need a few numbers
about the car: its mass with the driver, wheelbase, track widths, height
of the centre of gravity, weight distribution, driven wheels and the
grip of the tyres. The charts of what LFS sends, lap comparison and
sectors do not depend on them.

The numbers come from four places, in this order. Each one replaces only
the values it has; the rest keeps coming from the one before.

1. The table inside the application, with the 20 cars of LFS. The mass
   is the one published on lfs.net plus a 70 kg driver; the geometry and
   the grip are estimates.
2. A copy of `CAR_info.bin`. Press <kbd>O</kbd> in the LFS garage to
   export the car data. Copy the file from the game's `data` folder to
   `%LOCALAPPDATA%\LFS Race Engineer\car_info`. Create the destination
   folder if needed and keep the original file name.
3. Your own file, `cars.json` in the data folder (section 16), where you
   write the values you want to impose for a car.
4. A calibration, which measures the mass and the weight distribution
   with the car standing still on the track. It is run from the command
   line (`lfs-telemetry calibrate`) and is described in the README of
   the project.

A car none of them knows, a mod for example, gets the values of a
generic single-seater until you add it to `cars.json`, copy its export
into `car_info` or calibrate it.

## 16. Where your data is

Your captures are in the workspace: `Documents\LFS Race Engineer`
unless you chose another folder.

Everything else the application keeps for you is in one folder,
`%LOCALAPPDATA%\LFS Race Engineer` (paste that into the address bar of
the file explorer):

| What | Where in that folder |
| --- | --- |
| window, language, capture and overlay settings | `settings.ini` |
| the telemetry views you saved | `workbooks` |
| your car data and calibrations | `cars.json` |
| copies of car data exported by LFS | `car_info` |
| optional path files and terrain meshes | `smx` |
| legacy data folder, unused by the map | `knw` |
| the place you gave a track picture | `track_overlays.json` |
| the lap cache (safe to delete) | `cache` |
| the log | `logs\studio.log` |

You can also create a `tracks` folder for your own pictures (for
example `BL.png`) and a `racing_lines` folder for track tables. Updates
leave your data folder untouched.

If something unexpected goes wrong, a message names the log file. Attach
it when you report a problem.

## 17. A way of working

1. Set the telemetry streams once, then enable InSim each time you
   start LFS (section 2).
2. Choose a workspace folder for the car or the season
   (<kbd>Ctrl</kbd>+<kbd>O</kbd>).
3. Press **● CAPTURE**, drive your laps and press **■ STOP**.
4. In **Captures**, click your best lap first, then tick the boxes
   beside the other laps you want to compare.
5. Go through **Tyres**, **Handling balance**, **Brakes**,
   **Suspension** and **Engine** to compare laps. To inspect another
   signal, choose **Blank view** in **Telemetry channels**, tick the
   channels you need and save your view.
6. Look at **Sectors** to see where the time is, and at **Stint** to see
   how the run evolved.
7. For a race without recording, tick **Overlay only (no CSV
   recording)** in **Capture settings…** before you press
   **● CAPTURE**, and choose your modules in **Overlay**.

## 18. When something does not work

| What you see | Why | What to do |
| --- | --- | --- |
| The light stays amber | InSim is not on in LFS, or the port is another one | In LFS press <kbd>T</kbd> and type what the text next to the light says (`/insim 29999`). Check **InSim port** in **Capture settings…**. |
| The light stays grey with LFS open | Studio has not detected LFS | In LFS press <kbd>T</kbd> and enter the command shown in **Tools → Configure LFS…**. |
| The light is red but nothing is recorded | The car has not moved yet, you see it from an outside view, or LFS is not sending OutSim and OutGauge | Drive off from the driver's view. If it still records nothing, read the **Capture log** and check the entries in `cfg.txt` with LFS closed (section 2.1). |
| The capture ends at once with an error about a port | Another capture, or another program, is using the port | Close the other program, or change the port in **Capture settings…** and in LFS. |
| A lap has no wheel channels and cannot be drawn by distance | LFS is sending its basic OutSim packet | Close LFS, check that `cfg.txt` contains `OutSim Opts 1ff` and record a new lap. |
| Changes to `cfg.txt` disappeared | LFS rewrote the file on exit | Close LFS before editing, then repeat section 2.1. |
| You want the previous `cfg.txt` back | You need the original settings | Close LFS and restore the backup you made in section 2.1. |
| **● CAPTURE** fails at once | The workspace is a folder you cannot write to | Choose another one with **File → Open Workspace…**. |
| The overlay windows are not visible over LFS | LFS runs in exclusive full screen | See section 10.4. |
| The overlay shows **NO DATA** | No capture is running | Press **● CAPTURE** on the capture bar. |
| The track map has no picture or no theoretical line | The track is not one the application brings | The laps are still drawn. You can add your own picture (section 16). |
| The elevation says the terrain is off | The mesh is missing or unreadable | Check the `.smx` file in your data folder (section 13.2). The height profile still works. |
| Load transfer or friction use look wrong for a mod | The application does not know the car | See section 15. |

## 19. Limits you should know

- The connection to LFS and the VR mirror are tested with stand-ins for
  LFS and for SteamVR, not with every version of the game or every
  headset. If something does not match what you see in LFS, report it
  with the log.
- Reading the car data file exported by LFS has not been checked against
  a file made by a real LFS.
- The theoretical line estimates a path from the width and curvature
  of the road. It cannot account for tyres, car characteristics or traffic.
- The track pictures come from LFS's own map and are included pending
  the permission of its developers.
