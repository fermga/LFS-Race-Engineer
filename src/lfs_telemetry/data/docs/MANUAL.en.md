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

LFS sends no telemetry until it is told to. This is done once.

### 2.1. OutSim and OutGauge

1. Close LFS. It rewrites its settings file when it exits, so a change
   made while it runs would be lost, and the application refuses to make
   it.
2. Open **Tools → Configure LFS…**
3. **LFS folder** shows the folder the application found (for example
   `C:\LFS`). If it is empty or wrong, press **Browse…** and choose the
   folder that contains `LFS.exe` and `cfg.txt`.
4. Press **Patch cfg.txt automatically**.

The application writes the OutSim and OutGauge entries into `cfg.txt`,
leaves everything else in the file as it was and keeps the previous file
as `cfg.txt.bak`. A message lists what it changed.

If you prefer to do it by hand, **Copy snippet** copies the lines to
paste at the end of `cfg.txt`.

### 2.2. InSim, inside LFS

InSim cannot be switched on from `cfg.txt`. Do one of these:

- In the same dialog, tick **Open InSim every time LFS starts**. The
  application adds the line `/insim 29999` to the script
  LFS runs when it starts (`data\script\autoexec.lfs`, kept before as
  `autoexec.lfs.bak`), and InSim is always on from the next start of LFS.
  Untick it to take the line out again.
- Or each time you start LFS, press <kbd>T</kbd>, type `/insim 29999`
  and press Enter.
- Or start LFS with `/insim=29999` (add it to the shortcut you use).

### 2.3. Ports

| Service | Port | What it carries |
| --- | --- | --- |
| OutSim | 30000 (UDP) | the car: position, speed, acceleration and, wheel by wheel, load, slip, suspension and temperature |
| OutGauge | 30001 (UDP) | the dashboard: revs, gear, fuel, lights |
| InSim | 29999 (TCP) | the race: laps, splits, positions, flags, pit stops, the other cars |

Everything stays on this computer: LFS sends to `127.0.0.1` and the
application listens only there. If you change a port in **Tools →
Capture settings…**, open **Configure LFS…** again and it writes the
ports you chose.

If LFS runs on another computer, type the address of that computer in
**InSim host**, in the same dialog, and set `OutSim IP` and `OutGauge IP`
in its `cfg.txt` to the address of this one.

## 3. The window

```text
┌──────────────────────────────────────────────────────────────────┐
│ File   View   Tools   Help                                       │
├──────────────────────────────────────────────────────────────────┤
│ [● CAPTURE]  ● LFS 0.8D · BL1 · XFG · inside view   [Settings…]  │
├───────────┬───────────────────────────────────────┬──────────────┤
│ Captures  │  Summary · Tyres · … · Workbook ·     │ Channels     │
│           │  Overlay · Observer                   │              │
├───────────┤                                       │              │
│ Track map │                                       │              │
│ Elevation │                                       │              │
├───────────┴───────────────────────────────────────┴──────────────┤
│ status bar                                    cursor position    │
└──────────────────────────────────────────────────────────────────┘
```

- The capture bar, under the menus, is always on show: the button that
  starts and stops a capture, and a light that tells whether LFS is
  running and connected (section 9).
- The tabs in the centre are always there. The first six answer one
  question each about the laps you select: **Summary**, **Tyres**,
  **Handling balance**, **Brakes**, **Suspension** and **Engine**. After
  them come **Set-up**, which tells what to change in the set-up
  (section 5.6),
  **Dampers**, **Sectors**, **Stint**, the **Workbook**, where you
  arrange the charts yourself, **Overlay** and **Observer**, the page
  for somebody who watches the session beside you (section 12).
- The panels around them can be dragged to another side, floated as
  separate windows or closed. **Track map** and **Elevation** share one
  place: click the name at the bottom of the panel to change between
  them. **Channels** is the list of the **Workbook** tab: it is on
  screen while that tab is, and leaves its room to the others. The
  **View** menu shows or hides each panel, and **View → Reset Layout**
  puts them back where they were. One more panel, **Capture log**,
  stays hidden until you ask for it in that menu.
- The status bar shows the workspace folder, short messages and, on the
  right, where the cursor of the charts is (in metres or in seconds).

### What the application remembers

The size of the window and the place of the panels, the workspace
folder, the laps you had selected, the workbook and worksheet you were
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

The workspace is the folder where your captures are. The first time it
is `Documents\LFS Race Engineer`; **File → Open Workspace…** chooses
another one. Choose a folder you can write to: a capture cannot start in
a folder such as `C:\Program Files`.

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
- Click a lap to load it. To load several, hold <kbd>Ctrl</kbd> and
  click each one, or hold <kbd>Shift</kbd> and click the last one of a
  run. Every tab then shows those laps.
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
  the question pages. There is one reference per car and track, and it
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

## 5. The question pages and the Workbook tab

The first six tabs answer one question each, with the laps selected in
the **Captures** panel:

| Tab | The question | What it shows |
|---|---|---|
| **Summary** | Where do I gain and lose time, and why? | The lap corner by corner against the reference lap, then speed, throttle and brake, and steering |
| **Tyres** | Are the tyres working inside their grip? | The grip each tyre uses, where a wheel locked, spun or slid, temperatures and loads |
| **Handling balance** | Does the car understeer or oversteer, and where? | Front against rear slip, what the car rotates against what the steering asks, sideslip and the G-G diagram |
| **Brakes** | Do I brake late, hard and without locking? | Speed, pedal, deceleration, locked wheels, the front share of the braking and brake power |
| **Suspension** | Does the suspension work inside its travel? | Travel and damper speed of each wheel, roll and pitch, camber to the road |
| **Engine** | Do I use the engine and the gearbox well? | Speed, revs, gear, throttle and wheelspin |

A page reads from top to bottom:

- The question. To its right, the lap the figures describe (the first
  lap compared with the reference one, unless you choose another), the
  **X-axis** and **Reset zoom**.
- A row of figures of that lap: top speed, seconds with a wheel locked,
  share of the lap at full throttle and the like. Under each, in small
  print, the same figure of the reference lap.
- The legend of the laps and, with two laps or more and the x-axis by
  distance, the delta to the reference lap, once.
- The graphs, each with its title and one line on how to read it. The
  four wheels of a quantity are four small graphs placed like the
  wheels of the car seen from above: front left and front right on top,
  rear left and rear right below, all four on one scale. A yes/no
  channel (a wheel locked) is a strip with a lane per lap.

All the graphs of a page zoom and move together, and the crosshair is
the one of the track map and of the other tabs. What section 5.4 says
of units, scales and colours holds for these pages too. The shaded bands
on the graphs are the corners of the track, with the numbers they have
on the map.

**Summary** opens with the table **Corner by corner**: one row per
corner with the speed the lap arrived with, the lowest it fell to and
the speed it left with, how many metres before the apex the brake went
on and how many after it the throttle was floored again, the seconds a
wheel was locked, spinning or sliding, and the time through the corner.
With a reference lap every figure carries, in brackets, its difference
to it, and the last column is the time the corner cost (in red) or gave
(in green). The rows **Straights** and **Lap** close the table, so that
the column adds up to the difference between the two laps. Start with
the corner that cost the most: a click on its row shows it on every
graph of the page and takes the cursor, on the map too, to its apex.

The **Workbook** tab is for choosing the channels yourself. It shows
charts you arrange, in three levels:

- A *workbook* is a set of pages. One is open at a time.
- A *worksheet* is one page: a tab inside the Workbook tab.
- A *card* is one chart on the page. A page is a column of cards.

### 5.1. Workbooks and templates

The list next to **Workbook** holds the seven built-in templates
(**Default**, **Driver Inputs**, **Tyres**, **Suspension**, **Brakes**,
**Chassis / Aero** and **Engine**) and the workbooks you saved.
**Templates** opens a template directly.

- **Save** writes the workbook to its file. A dot next to the name of
  the button means there are changes not saved yet. A template cannot be
  changed: saving one asks for a name and makes a workbook of yours.
- **Save as…** saves a copy under another name. It asks before it
  replaces a workbook and does not accept the name of a template.
- **Delete** deletes the saved workbook that is open. Templates cannot
  be deleted.

If you leave a workbook with changes, or close the application, you are
asked whether to save them.

### 5.2. Worksheets and cards

- **+ Worksheet** adds a page. Double-click the tab of a page to rename
  it, drag the tab to move it, and close it with the cross on the tab. A
  right click on the tab offers **Rename worksheet…** and **Close
  worksheet**.
- **+ Graph** adds a card with a graph and **+ Bar** a card with bars.
- Click the title bar of a card to make it the active card. The
  **Channels** panel and the export buttons work on the active card.
- On the title bar of a card: the arrows move it up or down, the pencil
  opens **Edit component** and the cross removes it. Drag the line
  between two cards to change their height.

A card is one of three types, which you choose in **Edit component**:

- **Graph**: lines along the lap, up to eight channels. With **Overlay**
  ticked, the channels that have the same unit share one row; unticked,
  each channel has a row of its own. **Norm.** scales every channel
  between 0 and 1 so that channels of different units can share a row.
- **Bar**: one group of bars per channel and one bar per lap, with the
  mean of the channel over the lap. The **Tyre temp snapshot** card of
  the templates shows the value at the cursor instead.
- **XY scatter**: one channel against another, one cloud of points per
  lap. The **G-G diagram** of the templates is one: lateral against
  longitudinal acceleration.

### 5.3. Choosing channels: the Channels panel

The **Channels** panel lists every channel in groups. Tick a channel to
add it to the active card and untick it to remove it. A card holds up to
eight. The panel is on screen only while the **Workbook** tab is: the
other tabs choose their channels themselves. If you close it there, the
**View** menu brings it back.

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

The buttons above the list tick a ready-made set: **Defaults** (speed,
pedals, steering, revs and gear), **Friction circle** and **Load
transfer**. **Clear all** unticks everything; **Expand** and
**Collapse** open and close the groups.

**Preset** keeps sets of your own: **Save…** stores the channels ticked
now under a name, choosing a name in the list ticks them again, and
**Delete** removes the preset chosen.

**Help → Channel guide…** (<kbd>F1</kbd>) explains every channel: what
it measures, its unit and how to read it.

### 5.4. Reading the charts

- **X-axis** chooses what the charts run along: **Distance** (position
  on the track, in metres from the finish line) or **Time** (seconds
  from the start of the file). The track map, the elevation and the
  status bar follow the choice. By distance, the first lap of a race
  starts before zero: that is its run from the grid to the line.
- Move the mouse over a graph and a vertical line marks the same place
  on every graph, with a dot on the track map and on the elevation.
- The mouse wheel zooms in and out along the lap and dragging moves the
  view. A double click on a graph shows the whole lap again, and
  **Reset zoom** does it for every graph of the page. With **Link X**
  ticked, all the graphs of the page zoom and move together.
- The strip under the buttons names the loaded laps. In a row with one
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
- With two or more laps and the x-axis by distance, a strip above the
  worksheets, `Δt vs ref [s]`, shows the time each lap gains or loses
  against the reference lap along the track: above zero it is behind the
  reference, below zero ahead. It is there once, for every worksheet,
  and follows the zoom and the cursor of the graphs. When the laps have
  the splits of LFS, a dashed yellow line in it shows the theoretical
  best (the best sector of all the laps, sector by sector) and dotted
  lines mark the splits.
- In a diagram of two accelerations (the G-G diagram) the circles mark
  0.5 g, 1 g, 1.5 g of total acceleration.

A capture made without the full OutSim packet has no position on the
track: it can be drawn by time only. The channels a lap does not have
are greyed out in the **Channels** panel.

### 5.5. Exporting

What leaves Studio says what it is, so that whoever opens it later (you
next week, a team mate, an assistant that helps with the set-up) does
not have to guess.

**Export PNG…** saves a picture of the active card under a heading: its
title, the car and the track, what the x-axis is and which stretch is
shown, how to read what is drawn, and every lap with its colour, its
line style and its time. The arrow of the button offers **Whole
worksheet…**: the delta strip and every card of the page in one picture.
The heading is also stored in the file as its description.

**Export CSV…** saves the data of the active card as a table that
describes itself. The file starts with lines that begin with `#`: what
the table holds, the car and the track, the laps (the reference one
marked) with their times, the x-axis and the stretch, and one line per
column with its meaning, its sign where it has one and the column of the
capture it comes from. The table is in the units shown (km/h, %,
degrees, g, kN), each column named by its name and its unit, with the
digits that unit deserves. For a graph it holds every sample of the
stretch in view, for each lap.

The arrow of the button offers two more tables, with one row every 5 m
of the lap instead of one every hundredth of a second, of the active
card or of the whole worksheet (the channels of all its graphs). Each row
has the position, the lap clock, the time lost or gained to the
reference lap and the mean of each channel over those 5 m (a yes/no
channel is 1 if it was on at any moment of them). A lap of Blackwood is
some 660 rows instead of 11 000: the table to hand to an assistant, or
to read by eye. It needs the x-axis by distance.

A spreadsheet opens these files as they are; in Python,
`pandas.read_csv(path, comment="#")`.

### 5.6. The Set-up tab

After the pages that answer a question comes **Set-up**: what should I
change in the set-up? You give it the set-up file your laps were driven
with and it gives you back one set-up: yours, with what the laps show
going wrong put right. It is meant as a stable base: one set-up for
every corner and every straight of the lap, from which you go further to
your own driving. The application reads nothing from the game and writes
nothing to it: the file it reads is the one you give, and the one it
proposes goes where you say.

The set-up is not worked out in one go. A change moves what the next one
is read from, so the work is done in three calibrations, and you take
part in it: each one is read from a stint of five flying laps that you
drive with the set-up of the one before.

| Calibration | What it puts right | Why there |
| --- | --- | --- |
| 1 · Base | brake strength, brake balance, steering lock and gear ratios | every other reading depends on them: wheels that lock on the way in, front tyres turned past their grip or an engine on its limiter falsify what the laps say of the balance |
| 2 · Handling balance | the two anti-roll bars | the grip of each axle in the corners, once the car brakes, steers and pulls as it should |
| 3 · Final trim | the differential, and everything again | the way out of the corners, and one more reading with all the changes in, because each of them moves the others a little |

It is the order of the set-up guides of the LFS manual and of race
engineering practice: first what the rest is measured through, then the
steady balance, then the transitions. The row of the three calibrations
at the top of the page marks the one you are at, and the line under it
says what the page is waiting for.

1. Drive five flying laps with your set-up and select them in the
   Captures panel: whole flying laps of one car and track.
2. Give the set-up file of those laps with **Choose the set-up file…**,
   or drop the file on the page. LFS does not say which set-up a lap was
   driven with. It keeps them in `data\setups` of its folder, as
   `CAR_name.set`; the set-ups that come with LFS have no file until you
   save them under a name in the garage. Without a file the page still
   says what the laps show, with a direction and a size for each change
   ("about 15 % less") in place of a value ("604 → 515 Nm").
3. Read what the laps show at this calibration, what unsettles the car
   most first. Each entry says what to change, the figures it was read
   from, what the change should give, what it costs and where the
   setting is in the garage. An entry marked as driving comes from the
   inputs more than from the car (a gamepad or a keyboard is all or
   nothing): the change makes the car forgive them. One thing, a
   throttle used as a switch, has no change at all: it is in the pedal.
   What the laps also show and belongs to a later calibration is listed
   below, with no box to tick: it is read again from the laps driven
   with the set-up of this calibration, which may change it.
4. **Save the proposed set-up…** writes the set-up you gave with every
   ticked change made, as a new file. The folder offered is the
   application's own (`setups`, beside your captures) and the name is
   that of your file with `_RE1`, `_RE2` or `_RE3` after it, the
   calibration it came out of; the file you gave is never written over.
   Untick a change to leave it out.
5. Copy the file to `data\setups` of your LFS folder, choose it in the
   garage and drive five flying laps with it. Select them: the file
   saved is already the one given, and the page reads them for the next
   calibration. It also says how these laps compare with the stint the
   set-up was read from (the mean lap of each), so that you see what the
   calibration was worth.

A calibration with nothing to change needs no stint of its own: the page
goes past it and reads the same laps for the next one. When no
calibration asks for anything more, the set-up is as sound a base as
these rules can make it; the last calibration can be read again from
another stint whenever you want.

Good to know:

- It asks for five flying laps and wants three or more; with fewer it
  says that what you see is a first look. A lap from the grid and an
  out-lap are left out when there are flying laps, and so is the lap
  fixed as reference.
- It knows the set-ups it saved by their content, whatever they are
  called and wherever you copy them. That is how it knows which
  calibration comes next, and how it tells laps recorded before a set-up
  was saved (it then waits for the stint driven with it) from the stint
  itself. A set-up changed in the garage afterwards is known by its name
  (`_RE2`: two calibrations done); any other file starts at the first.
- It checks the laps against the file where it can: the spacing of the
  gears read from the laps must be that of the file. When it is not, the
  laps were driven with another set-up, and the page says so.
- Nothing in it is written for one car or one track. What it reads are
  shares, not seconds: locked wheels against the time on the brakes,
  sliding against the time in the corners, wheelspin against the time on
  the throttle. A lap of forty seconds and one of three minutes are read
  alike. What depends on the car it takes from the set-up file: the
  steering lock and the differential each axle has.
- It can move nine settings: brake strength, brake balance, maximum
  steering lock, the camber of each axle, the two anti-roll bars, the
  power locking of a clutch-pack differential and the ratio of each
  gear.
- The camber is read from how the tyres stand on the road. LFS reports
  the lean of every wheel; in a corner the body rolls, and the tyre that
  carries the load can end up leaning outwards, on its outer edge. The
  page says how many degrees it does, and moves the camber of that axle
  by as much towards negative, both wheels alike, as far as the garage
  goes. Measured in LFS with the front camber of an XFG moved alone:
  every degree less of lean was worth a tenth of a second a lap, and the
  braking did not change. Only the axle that works harder in the corners
  is moved (the one whose tyres slip more): in an FBM, bringing the front
  tyres upright gained a tenth and doing the same to the rear ones lost
  time. And never past upright: a tyre that leans inwards under load
  lost three times as much as one that leans outwards. It belongs to the
  first calibration: the tyres come before what is read through them.
- The brakes are sized against the tyres of LFS, from your own laps.
  From the braking in a straight line the page draws the curve of the
  tyres of each axle: their grip by how much the wheel slips, as LFS
  reports it. It rises to a peak and falls past it, down to what a
  locked wheel gives. Braking as well as those tyres allow is both axles
  at the peak of their curves at once, the rear one a little under so
  that it is the front that gets there first: a car whose rear wheels
  lock first turns round. The page works out the brake strength that
  puts the pedal at its end there, and says the deceleration you have
  with the pedal at its end and the one the tyres would give.
- The brake balance is the split that leaves both axles as near their
  limit. In the hard braking in a straight line the page reads the share
  of the force the front tyres make, and what each axle could hold with
  the load each wheel carries there. In LFS a lightly loaded tyre holds
  more for its load than a heavily loaded one, and the page measures how
  much from your laps, in the corners, where each wheel is seen from a
  fraction of its load to twice it. The balance at which both axles are
  as near their limit is the one it proposes: with it neither axle gives
  up first. Measured with the LFS AI in three cars, the page proposed
  the same balance, to within a point, from every balance the laps were
  driven with, in a single step.
- That even balance is the one for a race and for a base. For one
  qualifying lap it can go a few points further to the rear: the LFS AI
  lapped up to a tenth of a second faster with 3 to 4 points more to the
  rear, its rear tyres past their grip for up to half of the hard
  braking. That is also what turns a car round, so it is not for a race.
  The figures under the charts say how long each axle is past its grip
  in your laps.
- Two cautions the page takes for you. An axle that spends much of the
  braking past its grip makes what its tyres give, whatever its brake
  asks: the share of the force it makes no longer says what the brakes
  ask, and the balance of your set-up file is taken for it. And the
  balance is moved to the rear only if you brake with at least half of
  what the tyres hold: gentle braking leaves less weight on the front
  axle than braking at the limit will, and a rear axle given too much
  locks first.
- The sizing follows the way you use the pedal, which the page reads
  from the laps. If you feed it in and ease it at the limit, the brakes
  are sized for the peak of the tyres. If you hold it at its end (a
  gamepad, a keyboard), they are sized for what the tyres still give
  once past their peak: a brake that asks a tyre for its peak is steady
  only while nothing disturbs the wheel, and under a pedal held down a
  wheel that goes past the peak slows further and locks. Sized for what
  is left past the peak, a wheel that slips comes back by itself. The
  entry says when it is sized that way.
- Under the entries the page draws it. One chart for each axle: the
  curve of its tyres, a dashed line where it peaks, a red line at what
  the pedal at its end asks of those tyres now and a green one at what
  it would ask with the brakes sized. A red line above the curve is an
  axle that locks; one far under it, brakes that run out before the
  tyres do. The bar under each chart says where the axle spends the hard
  braking: under its peak, at it, past it, locked.
- That needs laps in which the brakes were used hard enough for the
  tyres to show what they hold, and the wheel data of OutSim. From laps
  that do not say, the page moves the balance two points away from the
  axle that locks first and takes strength away from a pedal used as a
  switch.
- A locked wheel counts by the load it carries. The inside wheel of a
  car that brakes while it turns carries little, and stops turning at a
  touch of the pedal without the car losing any braking by it: the two
  wheels of an axle locked are the axle locked, a wheel in the air is
  next to nothing. Measured in LFS: the rear wheels of an XFR on the way
  into the corners of Blackwood were locked 2.9 s a lap with about 7 %
  of their load on them, which counted by load is 0.15 s of the axle,
  and moving the brake balance forward for it only made the car slower.
- The gearbox is judged from the engine itself. LFS says, at every
  moment, the most torque the engine can give at the revs it is turning;
  from that the page works out how much of the engine's peak power the
  gears keep on tap while you are flat out, and the power the engine has
  in top gear at the top speed of the lap, the end of its longest
  straight. It moves the gears one by one for the most power on tap,
  with the engine at its power at that top speed (the most top speed it
  can give) and no more gear changes a lap than before. It says the
  figures whether or not there is anything to change: when other gears
  would add less than a point, that is too little to show in the lap
  time.
- The rules are simple and their thresholds were set on few cars (a
  front-wheel-drive road car and a single-seater): take what it says as
  advice from somebody who has looked at your laps, not as a verdict.
  The values proposed are steps from yours; the page does not know the
  range the garage allows for each car, and it does not look at wings,
  tyres or dampers.
- The developers of LFS do not publish the format of the set-up file.
  The application changes only the values named above and leaves every
  other byte of the file as it was. A set-up written this way was
  checked in LFS 0.8D: the game loaded it and the car braked with the
  strength that had been changed.

## 6. The Dampers tab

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

Where the time is, sector by sector, for the selected laps.

- The tiles at the top give the **Best lap**, the **Theoretical best**
  (the sum of the best time in each sector), the **Time to find** (the
  difference between the two) and the best time of each sector with the
  lap that set it.
- The line under them says how many sectors there are and where they
  come from (**InSim splits** when LFS reported them, three equal parts
  of the lap otherwise), and which laps do not count for the best
  sectors.
- The table has one row per lap, one column per sector and one for the
  **Lap time**. Each cell shows the time and, beside it, the difference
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

How the car and the pace change lap after lap. Select the laps of a run.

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

Crew Chief listens on the port the capture uses by default, and both
cannot have it: when you tick it, the capture moves to port 30002 and the
dialog says so. LFS must then send to that port: close LFS and run
**Configure LFS…** again, which writes the ports of the capture into
`cfg.txt`. Do not let SimHub configure LFS by itself: it would make LFS
send to SimHub alone. The other programs get the telemetry while a
capture runs; **Overlay only (no CSV recording)** is enough for that.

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

Small windows with live data that stay on top of the game. They need a
capture running: press **● CAPTURE** on the capture bar (with **Overlay
only (no CSV recording)** ticked in **Capture settings…** if you do not
want to record), then tick the modules you want.

### 10.1. Modules

The modules are listed in three groups. Each row has the box that shows
the module, a line on what it shows, a percentage and a round arrow.

**Timing**

| Module | What it shows |
| --- | --- |
| **Delta bar** | the time you are gaining or losing against your best lap of this capture, at this point of the track: the number in seconds (`−0.4`, `+1.2`) over a bar that grows from its centre mark, to the left in green while you gain and to the right in red while you lose. The ends of the bar are its full scale; an arrowhead at an end means the difference is larger than that |
| **Speed delta** | the same bar for speed: how many km/h faster (green, to the right) or slower (red, to the left) you are now than on your best lap at this point |
| **Session info** | the kind of session, your position and lap, the current, last and best lap, the delta, the gaps ahead and behind, and the standings: a row per car with its lap, its last lap (its best lap outside a race), the gap to the leader, the interval to the car ahead and its pit stops. Your row is in bold on a lighter band |
| **Gap ahead**, **Gap behind** | the seconds to the car ahead of you and to the car behind you in the standings, with its position and the distance in metres |

**Car**

| Module | What it shows |
| --- | --- |
| **Gear** | the gear, as one big digit |
| **RPM bar** | the revs, as a number and on a bar that ends at the red line: green, yellow near the red line and red at it, with a mark every 1000 rpm |
| **Speed** | the speed in km/h |
| **Fuel %** | fuel left, as a percentage of the tank: yellow when it is low, red when it is nearly gone |
| **Laps of fuel** | laps the fuel lasts at the consumption of the laps driven. In a race over a number of laps, also how many laps of fuel are left over at the flag (`+0.9`) or missing (`−0.4`), and the colour goes by that |
| **Grip** | the grip each tyre has in hand: green, yellow near the limit, orange past it, red far past it (three times the slip of its best grip). Beside each tyre, three boxes say how it went past and fill in orange when it does: **LOCK** (the wheel turns slower than the road), **SPIN** (a driven wheel turns faster) and **SLIDE** (it moves sideways). The arrow beside each number says whether that grip is rising or falling, and the tyre with the least is named at the top |
| **G-meter** | a dot that moves with braking, acceleration and cornering on a dial with a ring every half g: green under half a g, yellow from there and orange from 1 g. The number is the total, in g |

**Race**

| Module | What it shows |
| --- | --- |
| **Flags** | the blue flag on the left and the yellow flag on the right: each lights up in its colour, with its name |
| **Pit limiter** | a band that flashes while the pit limiter is on, and in the pit lane your speed against the limit: green under it, yellow on it, red over it (the band turns red too). Out on the track with the limiter off it only says that it is off |
| **Radar** | the cars around yours, seen from above, each drawn at the size of a car and turned the way it points; yours is the white one in the middle. A car is white, yellow or red according to how close it is, and the three rings are those distances. A bar on one side of the dial is a car in that lane, level with where it is along yours: yellow while it is about to draw alongside, red while it overlaps you. The cars just ahead of you and just behind you in the standings have a white outline; while one of them is beyond the edge, an arrow at the top or the bottom says how far away it is. The distance to the edge is written in the corner: it is the scale of the settings while nobody is near, and the dial closes in to a half and a third of it as a car comes close, so that the cars that matter are drawn large |

A colour means the same in every window: green is good (you are
gaining, there is grip in hand), yellow is caution, orange is past the
limit and red is bad (you are losing, far past the limit, out of fuel).
Blue is only the blue flag. White and grey say nothing by themselves.

The percentage of a row sets how solid the background of its window is.
The numbers stay solid, with a dark edge when the background is faint,
so they can still be read over a bright sky. The round arrow gives the
window its original size back. **Deselect all** hides every module.

### 10.2. Placing the windows

- The first time you tick a module it appears at a place of its own
  around the edges of the screen: timing on the left, the car along the
  bottom, the race on the right. From then on it comes back where you
  left it.
- Drag a window to move it and drag its bottom right corner to resize
  it. Everything in it grows or shrinks with it; it cannot be made so
  small that it cannot be read.
- **Lock overlays (clicks go through to the game)** makes the windows
  ignore the mouse, so a click over one reaches the game and nothing
  moves by accident. Untick it to arrange them.
- The windows never take the keyboard away from LFS.

About a second and a half after the data stop arriving (the capture
was stopped or ended) every window dims what it shows and says **NO
DATA**. A car standing still is not that: `0` km/h is shown as any
other speed.

### 10.3. Settings

- **Radar**: **Scale** is the distance the radar covers. **Red**,
  **Yellow** and **White** are the distances at which a car takes each
  colour.
- **Delta bar**: **Full scale (±)** is the gap that fills the bar,
  2000 ms to begin with.
- **RPM**: **Redline** is where the bar ends, 8000 rpm to begin with.
- **G-meter**: **Full scale** is the acceleration at the edge of the
  circle, 2 g to begin with.
- **Pit limiter**: **Speed limit** is the limit of the pit lane, 80 km/h
  to begin with.
- **Session info**: **Compact layout** leaves out the standings. A
  double click on the session window changes between the two layouts.
- **Display compatibility**: **Borderless / windowed-fullscreen compat**
  helps the windows stay visible over LFS in a window or in borderless
  full screen. It is ticked to begin with.

### 10.4. LFS in full screen

Windows cannot draw anything over a game that runs in exclusive full
screen, and that includes these windows. If you do not see them over
LFS, set `Full screen window 1` in the `cfg.txt` of LFS (with LFS
closed), or run LFS in a window. The VR mirror does not have this limit.

## 11. VR mirror

In the **VR** group of the Overlay tab, **Mirror overlays to VR (SteamVR
/ OpenVR)** shows the modules you have ticked inside the headset, as
panels fixed in front of the seat. They stay in place when you turn your
head.

What you need:

- SteamVR running before you tick the box.
- The headset connected.

How it behaves:

- Each panel shows what its window shows on the desktop. Its place in
  the headset is fixed: about a metre and a half in front of the seat,
  each module in a place of its own. The position, size and opacity you
  chose on the desktop do not apply in VR, and the panels cannot be
  moved inside the headset.
- Look straight ahead in the cockpit and recentre the view in SteamVR or
  in LFS: that sets where the panels are.
- The text under the box says whether the mirror is working, which
  headset is connected and whether LFS is the application SteamVR is
  showing.
- If SteamVR is not running, the box unticks itself and the text says
  why. If SteamVR closes, the mirror turns itself off; tick the box
  again when SteamVR is back.
- A module you untick disappears from the headset too.

If the panels are in the headset but show **NO DATA**, no capture is
feeding them.

## 12. The Observer tab

A page for somebody who follows the session beside you, on a phone, a
tablet or another computer: the application serves it and a browser
opens it. It is a broadcast of the session, not a tool: it only shows,
it sends nothing to LFS and nothing leaves your network. Like the
overlay, it needs a capture running, and it works in a race, in
qualifying and in practice.

The tab is a switch and an address:

- **Serve the observer page** starts it; until you tick it nothing is
  served. The tab then says **Available** and shows the address to
  open. **Open it in the browser** opens it on this computer.
- **Let other devices on my network open it** is what lets a phone or
  another computer in. Without it the page opens on this computer only.
  With it, any device connected to the same network (the same router or
  Wi-Fi) can open the address shown, which looks like
  `http://192.168.1.20:8765/`. The first time, Windows may ask whether
  to let the application through the firewall: allow it for private
  networks.

Both choices are remembered. What the page shows:

| Part of the page | What it shows |
| --- | --- |
| The top line | The track, the kind of session, the lap of the race with a bar of how much of it is done, the fastest lap and who holds it, and the flag of the track: clear, yellow (with the name of the car that is slow or stopped where it is a danger) or chequered once the race is won. |
| Positions | The classification. In a race, by position, with the gap to the leader and to the car in front, the last and the best lap and the pit stops; in practice and qualifying, by best lap. For a few seconds a green arrow marks a car that has gained a place and a red one a car that has lost it. A last lap in green was that car's best; in purple, the best of the session. On a wide screen each car also has, after its last lap, the time of each sector of that lap (S1, S2, S3…), with the same colours: green for that car's best time in the sector, purple for the best anybody has done in it. A small flag after a name is the flag that car is being shown, or the chequered one if it has finished. |
| Observed driver | You: your place and, as you drive, the gear you are in, your speed, the revs of the engine and how far the throttle and the brake are pressed, as two bars. Then the cars in front and behind with the gap to each and, in a race, what that gap changed over your last lap: a negative figure means the two of you are closer, and it is green when that is good news for you and red when it is not. Then the fuel left as a percentage and in laps, the time of the lap in progress and how it compares with your best, your last and best lap, and the sectors of your last lap, coloured as in the table. |
| Track | The track with every car on it, numbered by position. Yours is orange, a car in the pits is grey, and the holder of the fastest lap has a purple ring. A car that is shown the blue flag turns blue and carries a small blue flag; a car a yellow flag is out for has a yellow ring round it and a yellow flag. |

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

A legend in a corner of the map says what the colours mean. With more
than one lap selected, **Lap** chooses the lap that is painted. An entry
that cannot be drawn with the laps you selected is greyed and says why.

**Layers** switches what is drawn besides the laps, and the map
remembers it:

- **Aerial picture**: the picture of the track, under everything else.
  **Opacity** sets how strong it is and **Calibrate map…** moves or
  scales it if it does not line up with the laps.
- **Track edges**: the two edges of the road, read from your LFS folder
  (**Tools → Configure LFS…**).
- **Corner numbers**: the corners, counted from the finish line, each
  number beside the track on the outside of the bend. A bend that
  hardly turns the car is not counted. The same numbers run along the
  top of the **Elevation** panel.
- **Finish line and sectors**: a short bar across the track at the
  finish line and at each sector line (S1, S2).
- **Reference line**: the reference line of the track, dashed.
- **AI line**: the line the LFS AI drives with the car of the lap,
  dotted. It needs the LFS folder.

A layer that cannot be drawn is greyed; leave the pointer on it to read
why.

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

With the SMX mesh of the track, the panel adds a grey band (the lowest
and highest ground near the track), a strip coloured by surface
(asphalt, kerb, run-off, grass) and the banking of the road, on an axis
of its own on the right. LFS does not install these meshes: they are a
separate download from lfs.net (Programmer, SMX meshes), to unpack into
`data\smx` in your LFS folder. While the mesh is missing, the line
under the plot says so and where it looked.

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
from finish line to finish line, to `data\raf` in its folder. **Import
RAF…** turns that file into a lap in a new folder of the workspace, and
it appears in the **Captures** panel as **Import**. A window shows the
progress, with a **Cancel** button. Such a lap has no fuel, temperatures,
dashboard lights, steering torque or tyre slip: those channels stay
empty.

### 14.2. View

One entry per panel, to show or hide it; **Reset Layout**; and
**Language**.

### 14.3. Tools

- **Capture settings…**: the options of the capture (section 9.3).
- **Configure LFS…**: the dialog of section 2.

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
2. The file LFS exports when you press <kbd>O</kbd> in the garage, with
   the real data of the car as it is set up. The application reads it
   from your LFS folder (**Tools → Configure LFS…**).
3. Your own file, `cars.json` in the data folder (section 16), where you
   write the values you want to impose for a car.
4. A calibration, which measures the mass and the weight distribution
   with the car standing still on the track. It is run from the command
   line (`lfs-telemetry calibrate`) and is described in the README of
   the project.

A car none of them knows, a mod for example, gets the values of a
generic single-seater until you add it to `cars.json`, export its data
from LFS or calibrate it.

## 16. Where your data is

Your captures are in the workspace: `Documents\LFS Race Engineer`
unless you chose another folder. The set-ups the Set-up tab proposes are
offered in its `setups` folder, unless you save them somewhere else.

Everything else the application keeps for you is in one folder,
`%LOCALAPPDATA%\LFS Race Engineer` (paste that into the address bar of
the file explorer):

| What | Where in that folder |
| --- | --- |
| settings: window, language, LFS folder, capture, overlay | `settings.ini` |
| the workbooks you saved | `workbooks` |
| your car data and calibrations | `cars.json` |
| the place you gave a track picture | `track_overlays.json` |
| the lap cache (safe to delete) | `cache` |
| the log | `logs\studio.log` |

You can add two folders there yourself: `tracks`, for a picture of your
own of an environment (for example `BL.png`), and `racing_lines`, for the
table of a track the application does not bring. Updates do not touch
that folder.

If something unexpected goes wrong, a message names the log file. Attach
it when you report a problem.

## 17. A way of working

1. Set up LFS once (section 2) and start it with `/insim=29999`.
2. Choose a workspace folder for the car or the season
   (<kbd>Ctrl</kbd>+<kbd>O</kbd>).
3. Press **● CAPTURE**, drive your laps and press **■ STOP**.
4. In **Captures**, click your best lap first and add the ones to
   compare with <kbd>Ctrl</kbd> and a click.
5. Go through **Tyres**, **Handling balance**, **Brakes**,
   **Suspension** and **Engine**: each answers its question with the
   laps you picked. For anything else, in **Workbook**, start from a
   template, tick the channels you care about and save the workbook
   under a name of your own.
6. Look at **Sectors** to see where the time is, and at **Stint** to see
   how the run evolved.
7. For a race without recording, tick **Overlay only (no CSV
   recording)** in **Capture settings…** before you press
   **● CAPTURE**, and choose your modules in **Overlay**.

## 18. When something does not work

| What you see | Why | What to do |
| --- | --- | --- |
| The light stays amber | InSim is not on in LFS, or the port is another one | In LFS press <kbd>T</kbd> and type what the text next to the light says (`/insim 29999`). Check **InSim port** in **Capture settings…**. |
| The light stays grey with LFS open | InSim is not on in LFS, and the application did not recognise the LFS window | In LFS press <kbd>T</kbd> and type `/insim 29999`: the light turns green. |
| The light is red but nothing is recorded | The car has not moved yet, you see it from an outside view, or LFS is not sending OutSim and OutGauge | Drive off, from the driver's view. If it still records nothing, run **Tools → Configure LFS…** again with LFS closed and read the **Capture log**. |
| The capture ends at once with an error about a port | Another capture, or another program, is using the port | Close the other program, or change the port in **Capture settings…** and in LFS. |
| A lap has no wheel channels and cannot be drawn by distance | LFS is sending its basic OutSim packet | Run **Tools → Configure LFS…** again: it sets `OutSim Opts 1ff`. |
| **Configure LFS…** says LFS is running | LFS rewrites `cfg.txt` when it exits | Close LFS and press the button again. |
| The folder is not accepted in **Configure LFS…** | It has no `LFS.exe` or `cfg.txt` | Choose the right folder with **Browse…**. If LFS has never been started, start it once. |
| You want the previous `cfg.txt` back | The dialog kept it as `cfg.txt.bak` | With LFS closed, rename it to `cfg.txt`. |
| **● CAPTURE** fails at once | The workspace is a folder you cannot write to | Choose another one with **File → Open Workspace…**. |
| The overlay windows are not visible over LFS | LFS runs in exclusive full screen | See section 10.4. |
| The overlay shows **NO DATA** | No capture is running | Press **● CAPTURE** on the capture bar. |
| The track map has no picture or no reference line | The track is not one the application brings | The laps are still drawn. You can add your own picture (section 16). |
| The elevation says the terrain is off | The SMX meshes are not in your LFS folder | See section 13.2. |
| Load transfer or friction use look wrong for a mod | The application does not know the car | See section 15. |

## 19. Limits you should know

- The connection to LFS and the VR mirror are tested with stand-ins for
  LFS and for SteamVR, not with every version of the game or every
  headset. If something does not match what you see in LFS, report it
  with the log.
- Reading the car data file exported by LFS has not been checked against
  a file made by a real LFS.
- The reference line and the target speed are a guide: the line is the
  one the LFS AI drives, and the speed is the most the tyres would allow,
  not a lap time simulation.
- The track pictures come from LFS's own map and are included pending
  the permission of its developers.
