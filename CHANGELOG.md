# Changelog

Notable changes to LFS Race Engineer. This project follows semantic
versioning; dates are UTC.

## [Unreleased]

- The [website](https://fermga.github.io/LFS-Race-Engineer/) tells the four uses
  of the application apart, each with what it takes: driving with the overlay,
  going over your laps, helping a driver as a race engineer, and watching races
  and replays as a spectator, with nothing to capture.

## [0.8.0] — 2026-12-29

**[Download the Windows 64-bit installer](https://github.com/fermga/LFS-Race-Engineer/releases/download/v0.8.0/lfs-race-engineer-setup-0.8.0.exe)**

- **Ask your engineer.** Connect the assistant you already use, such as
  ChatGPT or Claude, with one press. It reads your laps, your races and the
  session under way and goes over them with you in its own window, typing or
  by voice. It cannot change a setup, a lap or a setting.
- **Your laps in order.** Each lap is saved as soon as it ends, in the folder
  of its circuit, its car and its stint, and a recording takes half the disk
  space. **Organise captures…** arranges the ones you already had.
- **Overlay.** New layers show the theoretical line, your pace, the cars round
  the lap and how the grip of each tyre holds up, with dials for revs, speed
  and deltas. Everything moves with every picture of the screen.
- **Observer.** The race engineer has the dashboard of the car and the laps of
  the session, compared corner by corner, also with the best lap of another
  car. Gaps are live, to a tenth of a second.
- **Director.** New cameras travel with the car or stand beside the track. The
  automatic one changes view while a battle goes on and says why it shows each
  car. **Monitor** can add the captions of a sports broadcast.
- **Less to set up.** Studio changes the settings of LFS for you, starts the
  game ready to record and shares the telemetry with Crew Chief once you tick
  a box.
- **A new look.** The pictures of the circuits show LFS as it is now. Choose
  among thirteen skins or compose your own. Turkish is the ninth language.

Close Studio before updating. The unsigned installer includes Python. The
[website](https://fermga.github.io/LFS-Race-Engineer/) shows the application in
pictures, in nine languages.
[SHA-256 checksum](https://github.com/fermga/LFS-Race-Engineer/releases/download/v0.8.0/lfs-race-engineer-setup-0.8.0.exe.sha256)
· [Full changelog](https://github.com/fermga/LFS-Race-Engineer/blob/v0.8.0/CHANGELOG.md)

### Detailed changes

- Live gaps in seconds are now the time since the car in front was at the same
  place, as at a timing line. They used to be a distance over the speed of the
  moment, so a steady gap grew in every slow corner and shrank on the
  straights. This covers **Gap ahead**, **Gap behind** and the race standings
  of **Session info** and Observer. If the car in front stops, the seconds
  fall as you get near. After a standing start, on connecting and after a jump
  in a replay, they appear once the car behind reaches the place where the one
  in front was.
- The race gaps of Observer are live, to a tenth of a second. They used to hold
  until the next split, which left a wild first guess on screen for the whole
  first sector after a standing start.
- Race gaps no longer read 0.0 or a lap down for a couple of seconds as cars
  cross the finish line, nor 0.0 to the leader just after a standing start.
- The standings of Observer show the places gained or lost since the start.
  That number stayed blank, because LFS only numbers the cars a second after
  placing them on the grid.
- Laps now arrange themselves. Studio saves each one as soon as it ends, in the
  folder of its circuit, its car and the start of its stint, such as
  `BL1\XFG\2026-12-26 10-15-30`. Laps imported from a RAF file go by circuit
  and car too. The workspace holds your laps and nothing else.
- The installer asks where to save your laps and shows how they are arranged.
  An update offers the folder you already use.
- The status bar shows the workspace. Click it or choose **File → Lap folders…**
  to see its folders, add or rename them, move the laps ticked in the list and
  open another workspace. The list has a **Folder** column and can show the laps
  of a single folder.
- **Organise captures…**, in the same window, puts the recordings of earlier
  versions in the folder of their circuit and car. They stay where they are
  until you ask. It first shows what goes where, never replaces a file and
  **Undo** takes everything back. Folders you named yourself start unmarked.
- A lap cut short is kept even if Studio closes with the capture. It appears the
  next time you record.
- Opening a lap from Explorer no longer changes the workspace when the file is
  already in it.
- `lfs-telemetry capture` accepts `--lap-folders` to arrange lap files as Studio
  does.
- Empty check boxes stand out in every dark skin, number fields show their two
  arrows in all skins and drop-down lists have a clean one. The title of the
  floating lap list is readable again in dark skins.
- The views of the Observer page have new names. **Overview** is now
  **Session**, for spectators too, and the view of the race engineer that was
  **Engineer** is **Driver**. The mode of Studio is still **Race engineer**.
  The hint under **Share LFS video** says **Session** too: it still sent you
  to Overview.
- **Laps** is a new view for the race engineer. It lists the laps of the
  session as each one ends, with their sectors, and the pace, fuel and top
  speed of the stint. It compares two of them, by default the newest
  with the best of the others: the time gained or lost along the lap, speed,
  pedals, steering and gear, and a table of the corners. Move the pointer over
  the charts to read both laps at that place and to see the car there on the
  map. The wheel zooms the charts about the pointer and dragging moves them.
  Click a corner of the table and the map and every chart show it. The map can
  be painted as the Analysis map of Studio: **Lap**, **Time gained / lost**,
  **Speed**, **Throttle / brake** or **Tyre state**. The page only shows the
  laps: it keeps nothing and has no way to save them. A guest over the
  Internet sees them only while you tick **Let this engineer see my laps**
  for that device.
- In **Laps**, a lap of your driver can be compared with the best lap of
  another car. The second box lists **Other cars**, the quickest first. That
  lap is made of the positions that LFS sends of every car ten times a
  second: it has the time along the lap, the speed and the line on the map,
  and nothing of the pedals, the steering or the gear. **Corner by corner**
  then shows the time through each corner to the hundredth of a second, the
  lowest speed, and **Slows [m before]**, where each of the two began to lose
  speed, in place of **Brakes [m before]**. In a race recorded with LFS 0.8D
  the time through a corner came out within 2 ms of the lap file of the same
  car.
- Every map of Observer has the **Layers** of the Analysis map: **Aerial
  picture**, **Track edges**, **Corner numbers**, **Finish line and sectors**
  and **Theoretical line**. The browser remembers them, and they are the same
  for every map of the page. The menu replaces the two buttons for the picture
  and for the line. The numbers of the corners are new on these maps.
- On an open configuration, such as BL1X, the maps of Observer show the aerial
  picture of its environment under the cars and under the laps. LFS gives those
  configurations no road of their own, so the map showed the cars on a blank
  background. It opens on the roads of the environment.
- On a track without a road of its own, the map of **Session** learns where
  the cars drive: a light band appears where they have been and fills in over
  the first laps. The course of an open configuration or of a layout of cones
  then shows without a track map. The band goes with the **Track edges** layer
  and belongs to the session on screen.
- The image of the menu bar of Studio (**Personalization → Custom image**) is
  shown in the header of the Observer pages as well. Anyone who can open the
  page sees it, guests over the Internet included.
- The **Driver** view of Observer is now the dashboard of the car, with the
  instruments of the overlay. **Driver inputs** has the speedometer, the rev
  counter, the gear and the pedals and steering wheel of the new **Pedals and
  steering** layer. **Grip** has the four tyres that empty as they lose grip and
  light up with the same signs. **Strategy** has the two fuel screens. Three
  lamps show the blue and yellow flags and the pit limiter. Without a signal
  the instruments stay in place, empty.
- **Driver** also has the two delta dials of the overlay, **Δ time** and
  **Δ speed**, against the driver's best lap. The time is live, to a tenth of a
  second, and **Performance** keeps the exact difference at the last timing
  line. In a race, the top of the panel shows the gaps to the cars in front and
  behind and how much each one changed over the last lap.
- The dials, the radar and the limiter lamp of **Driver** follow the scales
  and limits the driver sets for the overlay.
- **Grip trend** is a new layer of the overlay, in the format of **Pace**. It
  draws the grip each tyre kept in hand over your last ten whole laps, the
  tyres as thin lines in the colours their wheels have in Analysis and the mean
  of the four as a thick yellow line, with how much that mean changes with each
  lap. **Driver** has the same picture beside the tyres, in **Grip**.
- **Race circle** is a new layer of the overlay, and an instrument of
  **Driver** beside **Track traffic**. It puts every car round the lap on a
  circle, with the finish line at the top, the cars going clockwise and those
  in the pit lane inside the road. Use it to judge among which cars a pit stop
  would put you back. It works nothing out.
- **Tyres**, in **Driver**, draws the air temperature inside each tyre sector by
  sector over the last ten whole laps, each tyre in the colour its wheel has in
  Analysis and with the reading of now beside it. Under the picture you can see
  which end and side of the car run warmer. It replaces the figures that were
  round the tyres.
- **Driver** also gains **Track traffic**, with the cars around the driver on
  the road, **Theoretical line**, **Pace** and **Driver tracking**, with the
  cards of the drivers you mark as A, B, C or D. They take the place of
  **Rivals**. **Performance** still compares your sectors with those of the cars
  in front and behind.
- The maps and the instruments of Observer move at the rate of the screen,
  usually 60 pictures a second. The map used to stop at 30, and a reading that
  came late made the cars jump. What you see is a fraction of a second behind
  the last reading.
- **Session** is now a single Observer page for everybody, with the standings,
  the drivers you track, the video, the map and **Actions**. **Race engineer**
  only adds **Driver**. The **Driver tracking** tab and the option **Video on
  other tabs** are gone. **Map** stays on phones and other narrow screens. On
  wider ones, **Enlarge** in the map header opens the large circuit.
- Right-click a driver in the standings, on the map or on a card to track them
  as A, B, C or D. On a touchscreen, hold a finger on them. The compact card is
  the only one now. It repeats the readings of the standings and adds the
  three-lap average and every sector. In practice and qualifying it compares
  the lap in progress with the driver's best. The cards stay under the picture
  in **Monitor**. The differences between two cards and the interval graph are
  gone.
- Click a driver to locate them on the map and click again to let go. Letters
  do not change. If a closer map leaves the car out, a mark at its edge points
  to it.
- The Observer header has the yellow pilot lamp of the overlay. It stays in
  place and lights up while LFS reports a slow or stopped car, beside the names
  of the drivers involved.
- **Slow motion** joins the playback buttons of **Monitor**. It goes from 1× to
  ½×, ¼× and back. During a live session it slows down the recorded video in
  your browser alone, and the map, the standings and **Actions** keep its pace.
  In a multiplayer replay it slows LFS down for everybody watching. The replay
  returns to normal speed once you revoke camera control or close Studio.
- Sectors longer than a minute read the same all over the Observer page.
- The new overlay layer **Theoretical line** shows the road under your car, with
  the line of the Analysis map on it. The car stays still and the road comes
  towards it and turns. When the line is not under the car, a lamp lights up on
  the side where it is. The figures are the share of this lap and of the last
  one that you drove on the line. The finish, the end of each sector and the pit
  lane are marked. Its magnifier shows more or less of the road ahead.
- The new overlay layer **Pace** draws your last ten whole laps, with the trend
  of your times. In a race it adds the cars one place ahead and one place
  behind.
- **Delta bar** and **Speed delta** are now **Delta lights** and **Speed delta
  lights**, rows of lamps that light up from the middle. They keep the place and
  size they had. The new **Delta dial** and **Speed delta dial** show the same
  with a needle.
- **Radar** has a red lamp on each side in place of the yellow and red bars. It
  lights up when a car on that side enters the red ring, measured to its
  bodywork. The range is on the glass, and a small arrow above or below it tells
  how far away a rival beyond the edge is. **Radar**, **Theoretical line** and
  **G-meter** share one round instrument.
- **Track traffic** is a strip of road with the cars on it.
- Every car is now the same arrow in all the layers and in Observer, in the
  colour it has on the map.
- What moves on the overlay moves with every picture of the screen, at the speed
  of the car and in its turn. The needles, the maps, the radar and the road used
  to go in steps of a tenth of a second. Drawing all the layers also takes about
  half the time it took.
- Layers you have never moved open in new places, with the standings, gaps and
  pace on the left, the instruments of the car along the bottom and alerts,
  traffic and radar on the right.
- **RPM bar** is now **Shift lights**, a row of lamps as on the wheel of a
  single-seater. Five green, five red and five blue ones light up one by one
  as the revs rise. Two orange ones at the end flash from 95 % of your
  **Rev limit**, where the red of **Rev counter** starts: it is time to change
  up. At the limit the fifteen turn blue. The layer keeps the place and size
  it had.
- **Redline** in the overlay settings is now **Rev limit**, which is what it
  sets: the red starts at 95 % of it. Your saved value stays.
- **Corner by corner**, in the **Laps** view of the engineer, is now the table
  of **Summary** in Studio, with its nine columns: **In [km/h]** and
  **Time [s]** are new. Each figure has its change from the reference in
  brackets, and the pedals say how many metres earlier or later. The time lost
  is to the hundredth, with its bar beside it where there is room.
  **Straights** and **Lap** close the table also for a lap alone.
  **Past the limit [s]** keeps its small signs in colour.
- **Monitor** has **Captions**, those of a sports broadcast over the picture,
  off until you press the button: the standings top left, with the gap to the
  leader in a race and the best lap otherwise; the driver on camera bottom
  left, with its position and best lap; and, when it is within a second of
  another car, the battle and the gap, also bottom right with both names. The
  menu beside the button chooses which of the three are shown. They follow the
  timing of the picture, also when it is delayed, and keep their share of it
  at any size. The picture of LFS stays as it is until you ask.
- **Director** has three shots of its own that travel with the car, in a row
  called **Shots** under the views of LFS: **Front** looks back at the car from
  ahead, with whoever follows in the picture; **Side** rides beside it; **Low**
  follows it close to the ground. They are the free view of LFS, placed again
  with every position of the car, in Studio, in the floating panel and on the
  control page. A view of LFS ends the shot. ESC in the game does not: LFS
  ignores that key while its camera is being moved.
- **Director** has cameras beside the track as well: **Trackside**, the fourth
  of the row of **Shots**. They stand beside the road, some six metres up, turn
  with the car and close their lens as it goes away, and the next one takes
  over along the lap. Studio places them from the road of the circuit, so an
  open configuration has none. A camera with a fence, a wall or a tree in
  front of it can be done without on that circuit: **Skip this camera** while
  it is on air, and **Use all again** to bring them back. Studio remembers it
  for each circuit.
- When the Observer stops, Studio waits a moment before it closes its
  connection as a spectator. LFS ignores what a connection sends in its last
  moment, so what Studio gave back on the way out could be lost: the panels
  of LFS, the speed of a replay and, now, the camera of a shot.
- **Auto** says why it shows the car on air, under the alerts of **Director**:
  a battle, a lap that improves, a contact, the leader. It used to keep its
  choice to itself.
- While a battle goes on, **Auto** shows it in turns of six seconds from the
  view you chose and from another one: first the **Low** shot of the car
  behind, with its rival ahead in the picture, then its cockpit. The start of a
  race is seen with the **Front** shot of the leader, with the field behind it.
  When the battle or the start is over it returns to your view. Every other
  shot keeps your view, as before, and so does a shot that you chose yourself.
- **Shift lights** says when your **Rev limit** is too high for the car. LFS
  does not tell the limit of a car, but it lights the car's own shift lamp. If
  it does while not one lamp of the row is lit, the row shows **Lower the rev
  limit in Studio** until you change the limit.
- **Pit limiter** has a pilot lamp like those of **Flags**, in orange, in place
  of the coloured band. It is lit while the limiter is on and flashes until you
  are down to the limit. The texts and figures beside it are the same.
- **Grip** now shows the four tyres from above in place of four percentages.
  Each one empties as it loses grip, in the green, yellow, orange and red it
  had before. A tyre that locks, spins or slides lights up whole with its
  sign, so you can see it with your eyes on the road. Signs stay for at least
  half a second, because most lock-ups last less than a tenth. A lock-up is
  now a black padlock on dark red instead of fuchsia. A slide is light blue,
  because a whole tyre in turquoise passed for a green one.
- Two new overlay layers show revs and speed on round dials, like the
  instruments of the cars. The needle turns clockwise and the exact figure is
  below it. **Rev counter** follows the same **Rev limit** as **Shift lights**.
  **Speedometer** goes up to 300 km/h and you can choose another
  **Full scale**.
- The new overlay layer **Pedals and steering** has a clutch, a brake and a
  throttle that fill up as you press them, and a steering wheel. The wheel turns
  four times as far as the front wheels, so that you see small corrections, and
  the figure below is their real angle. Steering needs extended OutSim.
- **Fuel %** and **Laps of fuel** no longer carry a caption. A fuel pump says
  what they are and, in a race, a chequered flag marks the laps of fuel left
  over at the finish.
- The overlay has letters of its own, drawn for this application in the style
  of those Live for Speed shows while you drive. Your three lap times in
  **Session info**, the seconds in **Gap ahead** and **Gap behind**, the laps
  of fuel and the figures of the dials use the digits of a stopwatch.
  Characters missing from these typefaces, such as Chinese ones, use a system
  font.
- **Flags** is now two pilot lamps, blue and yellow. They stay on screen while
  the layer is ticked, like every other layer, and light up while their flag
  is out. Drag the window straight into place: the floating sample is gone.
- Choose the new **LFS** skin in **Personalization**. It has the black, blue
  and gold of the game's logo and the letters of the overlay, in light and
  dark modes. The Observer page follows it.
- The overlay **Track map** can draw the theoretical line on the road. Tick
  **Theoretical line** in the settings of the layer. It is the line of the
  Analysis map, in a light blue that no arrow uses, and it shows where it runs
  inside the road once the map is zoomed in. It is off by default.
- The theoretical line now takes the gentlest curves that keep the whole car on
  the road. It used to come within a wheel of the edge, bend sharply between two
  points of the track table and leave a step at the finish line. The three maps
  draw the same line.
- The maps of the race engineer in Observer can draw the theoretical line.
  Tick **Theoretical line** under **Layers**. The browser remembers your
  choice.
- Turkish joins the languages of Studio, the overlay, Observer, the channel
  guide, the user manual and the installer. Choose **Türkçe** under
  **View → Language**. Titles in capitals keep the dot of the Turkish i, and
  Observer writes percentages the Turkish way (%95).
- One box is now enough to drive with Crew Chief. Tick it under **Capture
  settings… → Share with other programs** and Studio opens Crew Chief with
  LFS chosen when a capture starts. With LFS on the same PC, the capture and
  Crew Chief share port 30000 and `cfg.txt` stays as it is. Ports moved for an
  earlier version keep working. Crew Chief is not included. If Studio does
  not find it, **Get Crew Chief** downloads its installer and
  **Choose CrewChiefV4.exe** points to a copy you already have. A capture
  leaves an open Crew Chief as it is.
- A **Crew Chief** tab appears next to **Observer** once that box is ticked and
  Studio finds Crew Chief. Choose there whether it starts talking at once,
  what it tells you, how often and in which units. Volume, voices and buttons
  stay in its own window, which the tab opens. Crew Chief reads its settings
  when it opens, so saving them restarts an open one. During a capture the tab
  first warns you that in mid-race it would lose count of the laps, so you can
  leave it for later. Studio keeps the last five versions of each profile it
  changes.
- Studio records one CSV per lap and no longer writes a session file with
  the same rows, which halves the disk space of a recording. If a capture
  is cut short, the lap in progress is kept as a partial lap. Session
  files of earlier recordings still open. The command line keeps writing
  one unless `--no-aggregate` is given.
- The floating lap list waits longer before it closes and stays open
  while the pointer is near it or its button. It used to close on the
  way from **Choose laps** to the first lap.
- **Director** is the new name of the controls that choose what LFS shows, in
  the overlay, in Studio and in Observer. They were **Spectator camera** in one
  place and **LFS camera** in the others. Their Observer tab is gone. A button
  at the top opens them as a panel over the page in use, below the picture.
  Drag it by its title and it returns where you left it. On a phone it opens
  along the lower edge. **Monitor** still docks the panel with its own button.
- **Open in browser** brings everything this PC may already do. In
  **Spectator** the page opens with **Director** ready to use. With local
  network access off, the video you share connects without typing its code. If
  you allowed instructions for your next stop, they are there too. **Open
  local controls** and **Open pit controls** are gone. In a browser without
  permission the button has a padlock, and clicking it says how to get one.
- Choose **Focus in LFS** in the menu of a driver to put them on camera from
  the standings, the map or a card.
- When the video of an Internet invitation fails, the page says where. It used
  to say that it could not connect to the host, whatever had happened. It now
  tells apart a browser that gave no public IPv4 address the host can check, a
  host PC that found no public address or could not capture the LFS window, a
  host network that uses a different public port for each destination, two
  networks with no direct route between them, and a connection that was lost
  after it started. Studio writes the same cause in its log, without addresses.
- Decide what your guest may do before you create an Internet link. Tick the
  camera, or the pit stops for an engineer, and the first device you authorise
  gets that permission as soon as LFS allows it.
- The Observer **Monitor** now frames its picture as a flat monitor, which
  disappears in full screen. The frame keeps the game's aspect ratio.
- Nothing covers the LFS picture in Observer any more. The **Layers** menu of
  **Monitor** is gone, with the driver's name above the video, the alerts, the
  **Vintage** and **1990s** styles, the video tint and the period monitor. The
  camera panel still marks who is on camera and lists the battles.
- Zoom the overlay **Track map** from the layer itself. Click its magnifier
  over LFS and turn the wheel or use − and +. The closer map follows the
  observed car and Studio remembers the zoom. Until the magnifier is on,
  the wheel and stray clicks change nothing. The whole circuit remains the
  default view.
- Map arrows have new colours that no longer resemble each other. On the
  overlay and in **Race engineer**, a car ahead of you is dark green and a
  car behind is red. A full lap apart they turn pale yellow and pink. In a
  race, the first three places are gold, silver and bronze on every map,
  while your own car stays green. Silver is now a plain grey and bronze a
  brown. Your green and the four card colours are slightly retuned. Drivers
  who confuse red and green can tell every arrow of a map apart.
- Compose your own skin under **Personalization → Skin → Custom skin**. Choose
  seven colours, including the three text colours, and the typefaces for
  titles, text and figures, with a live preview and contrast warnings. Timing
  and warning colours keep their hue and stay readable. The Observer page
  follows your skin, and a skin file shares it with other drivers. The
  built-in skins are unchanged.
- Ticking **LFS audio** in Studio or in the Observer player now says how to keep
  the game audible while another window is in front: enable *Sound when window
  is inactive* in the LFS sound options.
- Spectator Auto stays on when the driver on camera goes to the garage or
  leaves the race, and when another driver joins or returns to the track.
  It moves to another car by itself. Manual changes and pausing still stop it.
- Toggle Studio full screen with **View → Full screen** or F11. Press Esc
  to return to the previous window size or maximized view.
- On Windows, an F1 car passes when Studio opens. Turn the sound off in
  **Personalization → Startup sound**.
- Keep the selected **Pit limiter** panel visible. With the limiter off on
  track, it shows only its status and the configured speed limit. Switching
  it on or entering the pit lane adds speed, delta and overspeed warnings.
  New flag and pit signals can now trigger an immediate update between
  regular snapshots.
- Recognize practice sessions with no scheduled laps. Ignore the one-hour
  placeholder LFS sends for untimed laps and splits in live timing, pace
  and predictions. Keep the crossing, raw telemetry and session clock.
- Spectator Auto adapts camera shots to the action. It follows closing
  groups and overtakes, looks for personal improvements in practice and
  potential pole laps in qualifying, and gives priority to race finishes
  and major incidents. Manual camera changes still take over.
- Open **Configure LFS…** on the menu bar. On Windows, select your LFS folder
  to review and apply OutSim and OutGauge settings or undo the last change.
  Start LFS with InSim in its usual screen mode, in a window or in full screen.
  Manual setup and spectator timing instructions remain available.
- Make Studio and Observer timings easier to compare in every skin.
  Lap traces use different line styles, close sector times get a tighter
  scale, and narrow analysis panels keep all four wheel readings in view.
- Choose from thirteen Studio skins, including **CESAV**, in **Personalization**.
  Switch between light and dark modes, hide the Live for Speed logo on the
  menu bar or replace it with your own image. Studio remembers these choices.
  Open Observer pages follow skin and mode changes automatically. Maps and
  video remain unfiltered.
- Studio's Observer tab groups local access, video and private invitations.
  Spectator mode shows when camera control is available. Each invited
  device has its own camera or pit stop permission.
- In Analysis, Tyres now follows Stint. Suspension, Dampers and Handling
  balance are grouped together at the end of the tab bar.
- Replay an action from the Observer log and switch to the driver involved
  once LFS confirms the jump and identifies the car in the multiplayer replay.
- Select or deselect all driving overlays and restore the previous selection
  across restarts. Background opacity now reaches 0% with readings still visible.
- Draw pit lanes in asphalt grey in Analysis, Observer and the track map overlay.
- Zoom and pan the circuit in Analysis and Observer. Observer also supports
  two-finger gestures and keeps following the chosen driver when zoom resets.
- Name recorded laps with their own car, circuit and stint start time, even
  after switching sessions without stopping capture. Studio adds the time
  only once. The capture CLI accepts `--lap-stem` for a separate lap prefix.
- Detect car and circuit changes even when LFS reuses a driver slot. Reset
  the distance used to recognise complete laps on a shorter circuit, both
  during capture and when reslicing a session.
- Observer answers a refused request even when its body arrives after the
  headers, as can happen over Wi-Fi or an Internet invitation. On Windows
  the connection was reset before the answer was read, and the page could
  take the refusal for a lost connection.
- The third-party notices of the installer include colorama. pyqtgraph
  brings it into the executable, and it was filed as a tool that only builds
  the installer, so its licence was left out.
- **Fuel used**, on the Engine page of Analysis, shows a dash for a lap with a
  refuel, as the Stint tab leaves that lap without a bar. It showed the fuel
  that went in as a negative figure.
- The log of Studio no longer gets a line for every InSim packet while
  Observer follows a session as a spectator. Ten and more a second filled its
  five files within the hour, and the warnings and errors it is kept for were
  gone. `lfs-telemetry capture --debug-insim` still prints that trace.
- Laps you move to another folder stay selected when the list shows only the
  folder they were in. The selection was dropped and the charts emptied; the
  list now shows the folder they went to.
- With the capture stopped, the line under the layers of **Overlay** says that
  they show **NO DATA** until the next capture. It said that they kept the
  last data.
- The circuit beside the menus stays when you tick other laps from Stint,
  Sectors or any tab other than Summary. It went away until Summary was
  opened again. Crew Chief does not show it.
- A lap time, a mean or a sum of sectors a hair under a whole minute is
  written `2:00.000`. It could read `1:60.000`.
- **Allow next pit stop instructions (F12)** is offered when the InSim host is
  written `Localhost` or `::1` too, as the launcher and the connection light
  already took them for this PC.
- **Auto** stays on when the race is started again. It switched itself off
  with every restart, so the start that followed went without its shot.
- `lfs-telemetry calibrate` and `lfs-telemetry reslice` say what went wrong
  where they ended in a traceback: InSim refusing the connection or a copy of
  the telemetry sent to one of its own ports for `calibrate`, a file that is
  not a capture or lap files that cannot be written for `reslice`. OutSim
  flags `calibrate` cannot measure with are refused before it asks you to
  park.
- `lfs-telemetry capture --per-lap --no-aggregate` is refused when nothing can
  tell where a lap ends: no InSim, no distance block in `--outsim-opts` and no
  `--include-out-lap`. It recorded the whole drive, wrote nothing and exited
  with 0.
- `LFS_RACE_ENGINEER_CACHE_MB` set to `inf`, `nan` or another value that is
  no size is taken as the default of 512 MB. Opening a lap failed with it.
- The Observer page and its timing are given on this PC only to a browser
  that asked for `127.0.0.1` or `localhost`. A page of another site could
  point its own name at this PC and read them through your browser, even with
  the local network off. Devices of the local network are answered as before.
- The delta caption of **Session info** follows the language of Studio. It
  read `DELTA` in all of them. In the channel guide (**F1**), a custom skin
  whose text colour begins with `#333` keeps that colour.
- The laps of a pit stop are left out of the averages whichever side of the
  finish line your box is on. The **Stint** tab and the laps of Observer took
  every stop for the end of a lap, and the stint average of the live data for
  the start of one. Each was right on one side of the line and, on the other,
  threw a good lap out and kept the lap into or out of the pits.
- The live stint average also leaves out the laps of a drive-through, and
  finds the laps of a stop when Studio joined a race that was under way.
- With laps ticked that do not follow on, such as 3, 7 and 8, a stop in lap 3
  no longer takes lap 7 out of the **Stint** tab as the lap out of the pits.
- **Grip index (per wheel)**, in the **Stint** tab, is the grip each tyre
  kept in hand on average over the lap, by what LFS reports: the figure the
  overlay shows live. It was built from 95th percentiles, two of them past
  the end of their scale on any lap driven at pace, so it told one lap from
  another by almost nothing: the front tyres of an XFG read 34 lap after
  lap. Its guide line at 70, which had no measurement behind it, is gone.
- The README, in English and in Spanish, is little more than half as long.
  What a chapter of the manual already explains is now a link to it, and the
  layout of the repository, the scripts, the tests that need LFS and the
  build of the installer are in `CONTRIBUTING.md`.
- A custom skin that starts from light **Emerald** or light **Neon** has their
  dark menu bar. It started with white text on a white one.
- A racing table that you add or replace while Studio is open is used at once,
  by the laps you open, the maps, the gaps and the timing lines. A lap opened
  after the change took its track channels from the old table and kept them,
  also after a restart, until **Clear Lap Cache**.
- An error in one of the threads of Studio, such as the ones that listen to
  LFS or load laps, can no longer hang or close it: the notice is always
  given by the window. An error that repeats is told once and counted in the
  log. Its notice came back as soon as you closed it, or opened on top of the
  one before many times a second, and the log was filled with it.
- The first lap after a race is started again counts as a standing start, so
  it stays out of the averages, the trend and the theoretical best of
  **Stint**, **Sectors** and Observer. Only the first race since LFS was
  opened was told apart. In a real stint of an XFG, the mean read 103.3 s
  with laps of 101.
- The list of captures says **(start)** beside the first lap of a race again.
  It never did for the laps recorded by the latest versions.
- Going to the garage past half a lap is no longer taken for crossing the
  finish line. From a box just after the line, the way out of the pits could
  be saved as a complete lap, count in the averages and become the reference
  of the live delta.
- With basic OutSim (`OutSim Opts 0`), the live delta compares with whole laps
  only and counts from the finish line. A capture started in the middle of a
  lap, or on the grid, could make it tens of seconds wrong for the laps after
  it, and it jumped by a whole lap for a moment at each crossing.
- A driver who lags for a moment no longer upsets the camera of a spectator.
  The battle they are in stays on the list and **Auto** keeps their shot, its
  view and its age. Each late position started all of it again, and a car that
  lagged often was never left. After two seconds without it, **Auto** moves on.
- From source, the `video` extra now asks for aiortc 1.17.1 and `vr` for
  openvr 2.12. With the older versions they allowed, the picture of
  **Share LFS video** never arrived and the SteamVR mirror could not start in a
  new environment. The Windows installer already had newer ones.
- A version is now published only when every test passes on the same commit.
  GitHub also runs the tests of the LFS video and of the SteamVR mirror, which
  used to be skipped there.
- **Stint** gives a lap the same peak g and top speed as its analysis. It took
  the largest single reading of the file, so a kerb, a contact or the run to
  the line could set them. Both now use the lap itself and, for the g, the
  99th percentile: expect slightly lower figures in **Stint**.
- **Fuel left** in **Stint** shows the tank level that its laps are worked out
  from. With a pit stop at the end, the laps were of one lap and the percentage
  beside them of another.
- The question after you choose another language names it as the menu does,
  such as **Español**, whatever the language on screen.
- A lap file renamed by hand, such as `stint_lap5.csv` or `stint_LAP117.CSV`,
  counts as a lap everywhere. The list of captures took it as one, and the lap
  folders and Observer did not.
- The **Channels** panel lists its groups in the order of the channel guide
  (**F1**): **Vehicle** before **Engine**, and **Track**, **Lap** and **Context**
  in their places, where they came last. Each of the two had an order of its own.
- Every difference in Studio is written alike, with a real minus sign and never
  as −0.0. **Sectors**, **Stint**, the table of **Dampers**, the reading under
  the cursor and the suggestions of **Director** used a hyphen, narrower than
  the plus.
- **Help → About** has a Bitcoin and an Ethereum address, each with a button to
  copy it, for whoever wants to support the project.
- The project has a [website](https://fermga.github.io/LFS-Race-Engineer/) in the
  nine languages. It shows what the application does for drivers and for race
  engineers, and its button always leads to the latest version.
- **Ask your engineer** is new: a round button at the bottom right of Studio,
  and in **Help**, that connects the assistant you already use. ChatGPT, Claude,
  Claude Code, Antigravity, GitHub Copilot, Grok Build, LM Studio Bionic and
  LM Studio take one press, and any other that uses local MCP servers can be
  added by hand. You ask in its own window, typing or by voice, and it reads your
  laps, your stints, all you have recorded and the session under way with every
  driver in it, to go over them with you as a track engineer would. The button
  offers three questions for what is on screen and opens the assistant with
  yours typed. It cannot change a setup, a lap or a setting, it can open a lap
  or a corner in Studio when you ask to see it, and **Disconnect** takes its
  permission away at once. Until you connect one, nothing is read or written.
- The project has a [plugin](plugin/README.md) for the assistants that take
  them, which starts the installed application. One that comes that way reads
  nothing until you press **Allow** in Studio.
- You can update or uninstall with an assistant open. Setup ends its connection
  to replace the files, and it comes back when you open the assistant again.
- The aerial pictures of the maps are new and show LFS as it is now. Kyoto and
  South City are no longer drawn with black gaps round the road, all of KY8 lies
  on its picture, and Layout Square has one for the first time.
- On a layout in Layout Square, the map of Observer takes in the cars and all of
  the course they have driven, so it keeps still after the first lap. It used to
  go by the cars alone.

## [0.7.3] — 2026-12-24

**[Download the Windows 64-bit installer](https://github.com/fermga/LFS-Race-Engineer/releases/download/v0.7.3/lfs-race-engineer-setup-0.7.3.exe)**

- **Six new languages.** French, German, Italian, Portuguese, Russian
  and Simplified Chinese join English and Spanish across Studio, the
  overlay, Observer and the installer.
- **Help in your language.** Press F1 for the telemetry channel guide
  or Shift+F1 for the full manual. The updated guides explain grip,
  braking, Observer access codes and pit stop planning.

Choose **View → Language** and restart Studio to switch languages.
Close Studio before updating. The unsigned installer includes Python.
[SHA-256 checksum](https://github.com/fermga/LFS-Race-Engineer/releases/download/v0.7.3/lfs-race-engineer-setup-0.7.3.exe.sha256)
· [Full changelog](https://github.com/fermga/LFS-Race-Engineer/blob/v0.7.3/CHANGELOG.md)

### Detailed changes

- Include all eight offline manuals and the channel guide for 209 telemetry
  channels. Preserve saved views, channel identifiers and CSV units.
- Use the selected language for Observer pit controls. Guests can choose
  the language of the Internet invitation in their browser.
- Clarify local video and Internet invitations, fuel targets and pit stop
  confirmations in all eight languages. Align channel help and manuals with
  the calculations for grip, braking power and slip angles. Distinguish the
  pedal thresholds in Engine from the coasting channel. Shorten both Observer
  quick starts and explain who enters each connection code.
- Update the author credits in About, the manuals and the project documentation
  to acknowledge the CESAV community, the BRM team and JaumeAC’s work as a
  test driver and software tester.

## [0.7.2] — 2026-12-24

**[Download the Windows 64-bit installer](https://github.com/fermga/LFS-Race-Engineer/releases/download/v0.7.2/lfs-race-engineer-setup-0.7.2.exe)**

- **Spectator.** Watch a live race or multiplayer replay. Track up to
  four drivers, follow another on the map and let the automatic camera
  pick out close battles and incidents.
- **Race engineer.** Monitor live inputs, tyres, fuel and a 360° radar.
  With the driver's permission, review and send instructions for the
  next pit stop.
- **Share the race.** Invite up to two browsers over the Internet with
  separate approval for each. Optional video supports up to 1080p at
  30 fps with game audio. Internet sharing requires `cloudflared`.
- **Maps and overlays.** See road edges on 95 layouts and pit lanes on
  83. Preview the flags and pit limiter before driving.

Close Studio before updating. The unsigned installer includes Python
and both manuals. A [SHA-256 checksum](https://github.com/fermga/LFS-Race-Engineer/releases/download/v0.7.2/lfs-race-engineer-setup-0.7.2.exe.sha256)
is available alongside the installer.

[Full changelog](https://github.com/fermga/LFS-Race-Engineer/blob/v0.7.2/CHANGELOG.md)

### Detailed changes

- **Standings.** Driver cards, the Engineer header and the standings
  in Observer and the expanded Session info overlay
  show only applied penalties and retirements beside names.
  The compact personal view shows penalties only. Pit stops retain
  their own count. The action log avoids repeated retirements and splits
  after missing positions.
- **Observer workspace.** The header keeps navigation separate from
  session timing. Expand the entire Observer or just its video. On a
  narrow timing board, reveal all columns and scroll with names in view.
  Overview groups each driver's speed and last lap under their selector.
  The replay clock and camera controls fit narrow screens. On landscape
  phones, expanded video keeps its controls alongside the picture.
  A gap in recorded timing no longer clears A–D selections. The video
  buffer skips each car's interval graph to reduce memory use.
  Studio groups sharing options and permissions by device.
- **Circuit maps.** AI drivers now use the same position colours as
  other drivers. A white arrow beside the finish points in the direction
  of travel. Light grey split lines stay visible at small scales.
  Analysis can recover the layout's marks for recordings without splits.
  AU3 and AU4 use their actual finish on the open path.
  Analysis and Observer now keep the road visible at bridges and
  underpasses, matching the live overlay. All three show pit paths
  on 83 layouts, including 16 with two routes.
- **Observer → Driver tracking.** Open one driver card without a
  comparison or choose up to four different drivers in A, B, C and D.
  Each card compares its driver with all the others selected. In
  *Race engineer*, turn on `Δ Obs` per card to include your own car
  if it is outside the selection. This option starts off.
  Use *Compact view* for live readings without the comparison rows.
  Selecting a driver or pressing their letter brings the card into view.
- **Observer → Engineer → Next stop.** A verified local driver can
  grant a trusted engineer permission to prepare F12 instructions.
  The engineer can jump to the stop from the driver heading. Validation
  points to the affected controls and returning from review preserves
  the draft at the first changed group.
  Set the total range after refuelling in laps to one decimal place.
  Leave it blank to keep F12 or enter zero to skip refuelling. With
  measured fuel use, Observer rounds up to LFS's whole units, caps the
  addition at a full tank and shows projected range and finish margin
  in laps. Confirmed tank capacity also enables litres to add. If the
  order changes during review, review it again. Sent orders stay fixed.
  Pressure and camber are visible by wheel from the start, with an
  option to adjust by axle. Untouched controls preserve F12 symmetry.
  Tyre wear stays in percent. Repairs, compounds and wings are optional.
  Studio rechecks the car model before sending a plan when the model
  is known. A renewed grant invalidates any order still under review.
  Pressure replies use the same bar scale as the form. Interrupted
  replies leave orders and cancellations unconfirmed.
  The ordinary timing link stays read-only. Local control links cover
  one stop. A separately authorised Internet engineer can manage stops
  throughout a race. Pit entry or a handover pauses control. It resumes
  without a new code for the same driver, car, race and authorised
  device. The host can revoke it while paused. Each new order requires
  review and confirmation. Old orders are never sent again automatically.
- **Observer → Engineer → Last stop.** Read the time stationary without
  F12 access. Matching service data shows the stop number, completed
  laps, tyres fitted or kept by wheel, refuelling, repairs and setup
  changes. Range at pit exit and finish margin appear when available.
- **Observer driver handovers.** Cards, map tracking and the halo stay
  with the car. The Actions log identifies the previous driver and
  lap when known. A replacement car cannot inherit the selection.
  Duplicate car IDs or conflicting driver data now hide private readings
  and revoke pit access. During a handover remote engineers see only
  public timing. Controls turn off and video pauses. The player
  tries to resume an active stream when the driver returns.
- **Observer → Engineer → Radar.** The 360° dial uses the same range,
  automatic zoom, colours and side warnings as the overlay. It works
  with the overlay closed and video off. Map and card choices never
  change which car sits at the centre.
- **Observer timing.** Rewinding within a lap clears later actions,
  battles and position changes. Driver changes and pit stops reset
  affected trends. A retirement can appear in Actions after a car leaves
  the map. Missing or duplicate positions no longer create false gaps.
- **Observer controls.** Changing modes invalidates old camera and
  replay commands. Switching InSim hosts clears the old session.
  Studio, the floating panel and the browser disable tyre and damage
  controls without a camera target. A failed start releases the sharing
  port so Studio can retry.
- **Spectator → On camera.** A strip above the game picture shows the
  confirmed driver's name in LFS colours without covering the game.
  It starts on and follows playback, including in full screen, on the
  LAN and over the Internet. No camera permission is needed. Untick
  *On camera* in *Layers* to hide it. *Race engineer* stays free of layers.
- **Native spectator panels.** When a viewer receives Studio's game
  video, LFS alternates tyres and damage. Use the floating camera,
  Studio or an authorised local or LAN browser to hold either panel,
  cycle them or switch them off without changing camera direction.
  The selected mode resumes when a pause or seek clears the panel.
  Engineer video follows the driver's own display choices.
- **Observer connection recovery.** An interruption in timing hides
  stale video graphics while a healthy stream keeps playing. A connected
  viewer can retry two missed video checks within the original timeout.
  The browser checks for a missed approval before requesting a new
  code. A slow video handshake cannot extend the reconnection window.
  Stopping the stream or revoking a device still ends its access.
  Closing a shared window exits full screen even if timing has stopped.
  Playback errors release the affected video connection. Opening a
  multiplayer replay clears the live buffer before the grid appears.
- **Observer performance.** Browsers can reuse connections for timing
  updates and receive compressed JSON. Windows capture handles uneven
  frame delivery more smoothly. VP8 waits for a sustained improvement
  before raising its bitrate. One slow frame no longer forces a lasting
  drop to 720p. After sustained overload, the encoder can retry full
  resolution once when capacity returns. Audio skips missed blocks after
  a stall. The player distinguishes an interrupted audio track from
  missing audio and keeps the viewer's mute setting when sound returns.
- **Observer corrections.** Card positions show the session record and
  split trend. Battle intervals retain their timing colour. Engineer
  sector comparisons skip retired rivals. Rewinding before the first
  recorded timing sample hides future positions and alerts. Delayed video
  keeps the recorded sector colours, finish flag and driver details
  instead of mixing in live timing after a connection error. Spectator
  video no longer opens an OutGauge listener for the removed pedal layer.
- **Timing colours.** Observer standings, driver cards and the
  *Session info* overlay use purple positions for the fastest race lap,
  pole or best practice lap. Tied pole goes to the first driver listed.
  Last laps show session records in purple, personal bests in green
  and slower laps in red. A thin green or red line shows time gained
  or lost at the latest comparable split against the driver's best lap.
  Car arrows keep their map colours.
- **Observer on touchscreens.** The whole page guards against accidental
  pull-to-refresh in supported browsers. Reloading the same viewer tab
  within 15 seconds lets Observer try to reconnect video shared from
  Studio. Expect a brief pause and muted playback. A new LAN tab needs
  a fresh single-use code. An authorised Internet browser can reconnect
  a stream it was already watching. Stopping video or switching modes
  ends recovery. A browser-picked window must be selected again.
- **Observer → Spectator → Open local controls.** Choose the driver and
  camera in the browser on the LFS PC without opening the floating
  overlay. Enable camera control in Studio first. Sharing online resets
  old control links. Granting control to an Internet guest revokes the
  local browser link. Starting capture cancels pending camera changes.
- **Track maps.** Analysis, Observer and the overlay draw both road edges
  from the same geometry for 95 layouts, including varying widths and
  asymmetric sections. The edges are visual guides. A matching local
  `.pth` file takes priority in Analysis. The overlay keeps a plain
  background.
- **Aerial picture.** Analysis and Observer show the calibrated
  picture at 35% opacity by default when available. Observer raises this
  to 68% when following a car. LA has no picture
  and coverage is partial on KY8 and KY8R. Toggle or retry the picture in Observer's
  *Map* header. If it fails to load, the map remains usable. Observer
  shares only bundled pictures. Private images stay on the host PC.
- **Observer layout.** The browser skips redundant updates to hidden
  panels. On small landscape screens, the
  map and action list sit side by side. Restarting a race clears old
  tyre temperature arrows.
- **Invitations.** Revoke a pending second device without disconnecting
  the first. Camera permission becomes available after pairing completes.
  Studio clears expired codes and resets the video and audio choices
  when you cancel an invitation.
  Studio searches the standard installation folders again if the saved
  connector was removed.
- **Observer → Share over the Internet.** On Windows, use the same
  private link in up to two browsers in *Spectator* or *Race engineer*.
  With LAN access off, use the latest stable official `cloudflared`.
  Unpaired links expire in 10 minutes. Each guest clicks *Request access*
  and tells the host the six digits shown in their browser. Only the
  host can enter the code in Studio and click *Authorize* within two
  minutes. A session cookie remembers that browser without an account.
  Cloudflare's temporary Quick Tunnel carries the page, timing, shared
  telemetry, the circuit picture, permitted camera choices and video negotiation.
- **Add device.** Once the first browser connects, click *Add device*
  in Studio to open the same link for another 10 minutes. Refresh
  the second browser if it opened the link early. Each browser needs
  separate approval even on the same IP address. Studio lists *Device 1*
  and *Device 2* in approval order. *Disconnect* removes one browser.
  Sharing ends when the last device disconnects or the host clicks
  *Stop sharing*. Reloading or closing a tab keeps the permission.
  Changing mode or network access manually, disabling the page, quitting
  Studio or losing the tunnel ends sharing.
- **Observer → Spectator → LFS camera.** With the page enabled and
  capture stopped, choose a driver and *TV*, *Cockpit*, *Chase* or
  *Aerial* once InSim confirms spectator or replay access. Opening
  Observer leaves the current view unchanged. The host can direct the
  shared video from Studio with the floating overlay closed and both
  browsers read-only. Everyone sees the same LFS view.
- **Let my guest choose the LFS driver and camera.** In *Spectator*,
  both browsers start read-only. The host can grant manual camera
  control to one guest for this invitation. Ticking the other device's
  box transfers control. No LAN operator link is required. Cards and map
  tracking stay independent. Unticking the box or losing permission
  immediately removes the controls while timing and video continue.
  Internet guests cannot use *Auto*, control replay playback or request
  skins. *Race engineer* never grants camera access.
- **Invite my engineer before driving.** With capture running and InSim
  connected, pair before leaving the garage, even if other drivers are
  already on track. Browser pairing survives
  pit visits, race restarts and session changes. When the local driver
  cannot be verified, private readings disappear.
  Fresh telemetry resumes automatically once the capture verifies the
  local driver again. A spectator link never gains private telemetry.
- **Video quality.** Local and Internet sharing now target up to
  1920 × 1080 at 30 fps in both *Spectator* and *Race engineer*. Studio
  preserves the aspect ratio without enlarging smaller windows. The
  stream can fall back to a lower resolution or frame rate depending
  on the source, computer, browser, encoder and network.
  Click *Enlarge* in *Spectator* or open *Engineer* to see the received
  dimensions and, where supported, the approximate frame rate.
- **Watch live.** Two Internet viewers share one Windows capture with separate
  permissions. Studio encodes and sends each viewer a separate direct
  WebRTC stream with optional LFS audio.
  The host and each viewer see each other's public IP
  addresses. Visible menus and chat are part of the picture.
  Driver handovers pause the engineer's video. Video and audio never
  cross the tunnel.
  If NAT, IPv6 or blocked UDP prevents video, timing, driver cards,
  the map and shared telemetry remain available.
- **Observer → Spectator → Launch LFS for spectating.** On Windows,
  select `LFS.exe` once to launch with InSim on the configured port.
  Choose a live session or replay in LFS. Capture and video stay off.
  **Show pedals in LFS** and **Hide chase mirror** start checked. The
  native pedals appear in Cockpit and Chase. Only Chase loses its
  virtual mirror. Studio restores the available settings it changed on
  exit. Untick both to skip access to `cfg.txt` on launch. Studio
  remembers both choices and can still complete
  pending OutGauge restores from earlier builds.
- **Observer → Share LFS video.** On Windows, send the game window
  directly from Studio to one WebRTC viewer on this PC or the local
  network. Enter the single-use six-digit code within five minutes.
  Timing needs no code. Stop video and share again for a new code.
  Capture starts when the viewer joins.
  Both modes stay live. Optional *LFS audio* uses the game's own sound
  on Windows build 20348 or later. If unavailable, video continues
  silently. The Windows installer includes the video components.
- **Observer → Race engineer.** The optional live video is now part
  of *Overview*, *Driver tracking*, *Map* and *Engineer*. Open *Engineer* to
  see a larger picture beside the driver's telemetry. The same stream
  continues across tabs. Enter full screen directly from any view.
  The picture has no added layers or filters. Sound and permissions
  are unchanged.
  The driver's Race Engineer overlay stays private. In-game panels such
  as F9 remain visible. Video starts off and uses no replay buffer or
  camera controls.
  *Stop video* on the LFS PC releases the window while timing and
  telemetry continue.
- **Browser window sharing.** The local browser picker requests up to
  1920 × 1080 at 30 fps in both modes. With local network access enabled, use
  *Share video* or *Share video and audio* in the local browser to
  send the window to one other device using a single-use code.
  The receiving player starts muted and grants no camera control.
  *Stop sharing* ends the LAN stream and keeps the local preview.
- **Spectator → Broadcast → Layers.** The standings stay outside the
  picture. Temporary alerts start off. Under *When it happens*, independently
  enable alerts for session records, battles, pit activity and key
  incidents. *Actions* stays outside the video. Graphics follow playback
  in each viewer's browser. Choose *Modern* (default), *Vintage* or
  *1990s* under *Style*.
  Toggle video tint and period monitor effects independently.
  Studio can hide floating controls while the operator link is active.
  The local browser crops the window frame when it recognises the game area.
- **Full-screen video.** *Broadcast* keeps active spectator layers
  visible and offers camera tools only to an authorised operator.
- **Spectator → Compact video.** Start video in any timing view.
  Neither Observer mode needs a separate video tab. *Enlarge* opens
  the full *Broadcast* controls with the same camera and playback
  permissions. *Back* returns to the previous view on the same stream.
  *Video on other tabs* starts on. When it is off, use the monitor
  button in the header to open the expanded player.
  Click *Stop video* to end window sharing.

- **Watch a race as a spectator in LFS.** Join the session, enable InSim
  and open *Observer → Spectator* in Studio. Follow the live standings,
  map and battles, compare up to four drivers and check *Actions* below the map
  without driving or starting a capture. You can watch one car in LFS,
  follow another on the map and check other drivers' cards at the same time.
  *Spectator* is the default even when driving. If no capture is receiving
  InSim data, Studio connects directly to InSim for public timing without
  recording CSVs.
- **Overlay → Spectator camera.** Spectate live or open a multiplayer
  replay in LFS. Choose a driver and view or click *Watch* beside any
  active alert, sorted by driver position. These include battles,
  incidents, pit visits, track alerts and improving laps in practice
  or qualifying. Camera control starts in *TV*. Choose *TV*, *Cockpit*,
  *Chase* or *Aerial* and use ↑ and ↓ to step through the standings
  without changing your view. *On camera* marks the confirmed driver.
  The panel reports pending and unconfirmed manual changes.
- **Automatic camera.** Opening the spectator camera panel or sharing
  spectator video from Studio starts *Auto* with a nine-second opening
  shot. Timing alone leaves the camera untouched. In races *Auto* favours incidents and close
  battles. Strong impacts outrank moderate ones. Light contacts are
  manual only. Manual selection or pausing stops *Auto*.
- **Multiplayer replays.** Pausing keeps cars on the map. Rewinding
  clears timing references and selections. In a paused replay, use
  *Skins…* on the desktop panel to reload at the same position and
  ask LFS for missing skins. Availability
  varies and high-resolution skins may cost LFS credits.
- **Multiplayer names.** Observer and the camera, session and traffic
  overlays preserve each driver's LFS colours and symbols. *Actions*
  keeps the name used at the time of each event, including after a
  driver leaves. Timing and comparisons still use plain text.
- **Observer → Allow camera control.** With the spectator panel open,
  optionally give a trusted LAN operator a separate link to control the LFS
  camera with the same driver, view and *Auto* controls as the desktop
  panel. Untick the permission to revoke the link.
  The normal link stays read-only. Cards and *Follow on map* remain
  independent of the LFS view.
- **Spectator replay.** For local replay, use *Show LFS window*
  in Chrome or Edge on the LFS PC. Video is silent by default.
  Enable *LFS audio* to hear the game when the browser offers a separate
  application track. Audio follows delayed playback. *Mute* leaves
  the driver's sound unchanged. Sharing video requires a separate opt-in.
  In a live session, supported browsers keep up to three minutes in
  memory. Pause, skip ten seconds, scrub or click ↶ to review the five
  seconds before an action. *Live* returns to the race. In a multiplayer
  replay, *Open local controls* or the LAN operator link lets you
  pause and seek **in LFS**, including from the operator's *LFS camera* tab.
- **Observer → Race engineer.** Share your telemetry once a capture
  verifies a local human driver in a live session. Overlay-only capture
  works too. The *Engineer* panel shows only your own inputs. OutGauge
  supplies throttle, brake and clutch percentages. A steering wheel icon
  and degree readout show the requested road-wheel angle from extended
  OutSim, even with video off.
  Without an Internet invitation, Studio returns to *Spectator* if
  verified data is lost, the driver or session changes, the page is
  disabled or Studio restarts.
  Neither mode enables LAN access automatically.
- **Overlay.** Position and resize *Flags* and *Pit limiter* using a
  temporary desktop sample. The next live alert uses the saved layout.
  Samples stay out of VR and disappear when you return to the game.
- **Capture.** Studio reports CSV errors while recording. The command
  returns an error if writing fails, and a disk failure can no longer
  turn a truncated lap into a completed one. Starting twice in the
  same second in Studio keeps both sessions in separate folders.
- **Analysis.** Corner selection and the map now agree on the apex
  even without a bundled track layout. Cursor readings follow lap
  changes across tabs and skip hidden tyre charts. Replacing a CSV
  during analysis no longer caches old results under the new file.
- **Map timing lines.** Analysis, Observer and the overlay mark the
  finish in white and the splits in light grey. The lines have no
  adjacent text. Live splits require
  standard timing and valid LFS nodes matching the bundled layout.
- **Observer map.** The selector and driver menu now use *Follow on map*
  in every browser. A crosshair marks the menu option and the driver
  in the standings. The map centres the car with north up at a fixed
  zoom independently of the driver cards and *LFS camera*. Choose *Full map*
  in the list or click the *Full map* button
  to return to the whole circuit.
  The map caches the fixed background and smooths uneven position
  updates at up to 30 FPS without increasing the 10 Hz polling rate.
  Switching circuits or reconnecting cancels outstanding map requests.
- **Map colours.** Both Observer modes show A in electric blue, B in fuchsia,
  C in cyan and D in lilac. In *Race engineer* your car stays
  green even on a card, and remaining cars keep their relative colours.
  In *Spectator* the other arrows
  follow the standings. P1 is gold, P2 blue-tinted silver, P3 bronze
  and the rest white. In practice and qualifying only drivers with a
  timed lap count. Comparison cards leave the overlay map unchanged.
- **Lapped cars.** In races, both Observer modes draw a hollow arrow
  for cars at least one full lap behind the leader, or a hollow square
  if heading is unavailable. Colours, pit badges and halos stay intact.
  The overlay is unchanged.
- **Observer.** Timing stays live while the track map loads. Failed
  requests retry and late responses from another circuit are ignored.
  The page retries missing translations on startup and clears live
  alerts if the connection drops.
  Reconnecting no longer turns grid changes into apparent overtakes.
  Stale positions drop off the map and radar. Race intervals require
  reliable positions for both cars. Returning to the garage discards
  unfinished splits, and a new driver taking a vacated slot no longer
  inherits the previous driver's finish flag.
- **Penalties.** Observer shows drive-through (`DT`), stop-go (`SG`) and
  time penalties (`+30 s` or `+45 s`) in the standings and both driver
  panels. The Session info overlay shows the observed driver's penalty
  between the gaps in both layouts and each driver's penalty beside
  their name in the expanded standings. Labels clear when LFS lifts
  the penalty and the standings keep the order reported by LFS.
- **Observer highlights.** *Improving laps* compares cumulative splits with
  personal bests in practice and qualifying and with provisional pole
  in qualifying.
- **Session log.** Scroll below the map for the latest 40 confirmed
  public events received by Observer, one per line, newest first.
  Follow splits, lap times, personal bests, provisional pole, lead changes, flags,
  penalties, pit stops, repairs, incidents, retirements and finishes.
  Enable *Highlights only* to hide ordinary laps and splits.
  Contact reports can include relative closing speed. The browser
  requests updates only when the map is visible and the log has changed.
- **Observer standings.** See places gained or lost since the start
  when the capture includes the grid. Driver details chart the gap
  to the car ahead at up to eight shared timing points.
- **Observer sectors.** The standings and driver cards show each
  sector as the car crosses the corresponding InSim split. Purple
  marks the session best. Green marks personal bests or gains and red
  marks losses against that sector on the driver's best lap. Previous
  times stay dim until replaced. The finish line confirms and briefly
  highlights the final sector. Comparisons update one sector at a time
  and require matching lap numbers in races.
  Driver details compare the elapsed time at each split with the same
  point on the driver's best lap.
- **Observer timing.** Gaps in the standings, trends, fuel
  strategy and differences from the observed driver's best lap now hold
  between splits and finish crossings. Race gaps use matching race
  clocks when available, otherwise a sampled estimate. In the race
  standings, gaps and intervals turn green if shrinking or red if growing
  against the same opponent at two consecutive official timing lines. Pit visits,
  refuelling and rival changes refresh the affected readings immediately.
  Race order, battle detection, speed, gear, lap clock, tyres, flags
  and alerts stay live.
- **Observer layout.** *Overview* brings together the standings, driver
  selectors and driver summaries. On desktop it also shows the map
  and log. *Map* enlarges both and *Driver tracking* opens full cards.
  Both keep compact standings on desktop. *Race engineer*
  adds your summary to *Overview* and a dedicated *Engineer* view with
  your telemetry beside the map and log. Phones show one task at a
  time. Switching views preserves the cards and the car you follow.
- **Driver cards.** Right-click a standings row or map arrow to assign
  or clear a card from A to D, or choose *Follow on map*. For the car
  you follow the menu offers *Full map*. On touchscreens use the lists.
  A regular click or tap highlights the row and places a white halo
  around the car's arrow. Cards, map tracking and the LFS camera
  stay unchanged. Esc clears only the highlight.
- **Observer comparisons.** See speed, lap times, three-lap pace,
  sectors, stops and intervals. On card A, `Δ B` means `A − B`.
  Each pair keeps its latest comparable sector
  dimmed until both cars cross again.
- **Observer car panel.** *Car* replaces *Tyres* in the observed driver
  panel. The chassis shows active OutGauge warnings for engine damage,
  oil pressure, battery and low fuel, including in the pits. Severe
  engine damage appears in red with `!`. Missing data hides the lights.
  A top-down car diagram shows each tyre's air
  temperature. A small orange ↑ or blue ↓ appears beside the reading
  for two seconds when it changes. Each wheel retains its temperature
  change at the line. Live indicators replace the lap counts for
  lock-ups, wheelspin and lateral slides. They match the overlay symbols
  and have accessible labels and tooltips, with no permanent legend.
- **Overlay and VR.** The standings panel fits the available screen
  height until resized manually. VR keeps the default panels apart
  and waits for a fresh frame before showing an alert again. If a
  replacement frame fails to render or upload, SteamVR hides the
  outdated image while Studio retries.
- **SteamVR.** Align all panels with your driving position using
  *Anchor here (3 s)*. Set each layer's distance, angles and width
  independently of the desktop. Studio saves the layout even with
  SteamVR closed. The seat anchor lasts until you stop mirroring.
- **Captures.** Studio restores older CSVs after indexing and remembers
  the last selection even when closed immediately after a click. F5
  reloads changed files and keeps the selected laps in order. A late
  load can no longer displace a newer version of the same lap. Studio
  rechecks a pinned reference when its file is replaced.
- **Exports.** Chart CSVs preserve lap names containing #, fractional
  zoom limits and missing readings in 5 m groups. PNGs use the full
  chart area on scaled displays. Failed exports preserve the previous
  file.
- **Race information.** The same opponent can no longer fill both
  gap indicators. A delayed rival keeps their place in the standings
  without borrowing another car's gap. Untimed laps cannot set a best
  time or take pole. Three-lap pace recovers after a pit exit even if
  the stop duration never arrives. The overlay, dashboard and Observer
  hide the fuel margin while the observed car is in the pit lane.

## [0.7.1] — 2026-12-22

On **64-bit Windows**, close Studio before running
`lfs-race-engineer-setup-0.7.1.exe` from Assets. The installer is
unsigned and includes Python. Use the accompanying `.sha256` file to
verify the download.

- **Overlay.** Enable *Race → Track map* for a resizable circuit map.
  On first use it tries to avoid saved panels. *Track traffic* now shows
  up to three cars ahead and three behind, ordered by distance along the
  circuit.
- **Both maps** use equal-sized arrows without position numbers. The
  observed car stays green. Other race colours reflect position and
  full laps of separation. A **P** marks cars in the pit lane. Flag
  alerts have moved off the map and remain available in the *Flags*
  layer and Observer's header, standings and driver panel. Delayed
  updates no longer return a car to the map after a garage jump.
- **Observer timing.** Compare sectors with the drivers one place ahead
  and behind in a race, or with the driver's previous best in practice
  and qualifying. Qualifying adds P1's best lap, or P2's when leading.
  Race gap trends reset after pit visits, a change of rival or lost timing.
- **Driver panel.** Follow speed and gear alongside the speed difference
  from the best lap, three-lap pace, tyre temperatures and slip counts
  per wheel. Average fuel use and the projected finish margin help plan
  the rest of the race. This view replaces the RPM and pedal bars.

## [0.7.0] — 2026-12-22

Select laps with checkboxes, compare braking and throttle at each
corner, and export the charts or their data. On track, the overlay
shows millisecond deltas, per-wheel grip and nearby traffic. Observer
lets a teammate follow the session in a browser.

On 64-bit Windows, close Studio before running
`lfs-race-engineer-setup-0.7.0.exe`. The installer includes Python
and both the English and Spanish guides. It is unsigned. Check the
download against the accompanying `.sha256` file.

### Performance

- Studio now updates long selections as a group. A progress indicator
  tracks the selected files, including a pinned reference. Charts and
  exports share the same ordered results, even if a file fails to load.
- Moving the cursor reuses the visible traces and map. Hidden analysis
  pages release plots for deselected laps. Corner markings use lighter
  graphics items and the plotted samples retain their original resolution.
- The compact session overlay skips hidden standings rows and uses the
  latest standings when expanded.

### Added

- **English and Spanish documentation.** Both user manuals have a linked
  contents page and workflows for recording, comparing laps and sharing
  a session. The channel guide follows the current controls. The Windows
  installer includes both editions of the README.

- **Lap selection.** Click the upper-left lap selector or
  press Ctrl+L to search. The list opens over the workspace and leaves
  the track map on the right. Pin the list for repeated comparisons.
  Select one recording by clicking its row. Use the
  checkboxes to build a stint, or filter and select the visible
  files. Sorting keeps the first choice as the reference.
- **Analysis.** Choose a chart directly, keep the same lap across topics
  and read values at the cursor. The figures include signed changes
  from the reference. Corner bars compare gains and losses. Selecting
  a corner focuses the traces and track map together.
  The nine tabs are grouped by timing, driving and chassis. The Spanish
  interface calls the Stint tab Tanda.
- **Corner comparisons.** Follow a corner from braking to exit across
  five topics. Read pedal timing, wheel events, slip, suspension travel
  and exit speed against the same reference. Chart filters keep related
  traces together. The G-G view covers the whole lap.
- **Session comparisons.** Highlight the largest change in high-speed
  damper motion, the biggest sector loss of a selected lap and the gap
  to the fastest eligible lap of a stint.
- **Stint, sectors and dampers.** Read a single lap across all stint
  charts. Sector sums are distinguished from recorded lap times.
  Damper panels identify each wheel and display the change from A to B.

- **Observer.** Copy browser addresses and check page availability
  separately from live timing. The driver summary, flags and standings
  share the overlay palette. The page loads Oxanium from the app.
  The tab compares the driver's last lap with their personal best and
  their personal best with the session record. The browser shows the
  driver's own lap and gap to the leader or the fastest qualifying or
  practice lap. In a fixed-lap race, drivers on the lead lap can see
  the estimated fuel surplus or shortfall at the finish. The estimate
  disappears when timing stops.

- **Telemetry channels.** Standard view groups the existing channels
  into six tabs for pedals, tyre contact, loads, steering, forces and
  drivetrain. Blank view starts with one empty graph. Save all tabs and
  charts as a named view and reuse it with other laps. Previously saved
  views still open. Channel presets apply to one chart at a time.
  Search by name, CSV identifier, group or unit, filter by availability
  and selection, and compare cursor readings with the reference lap.
  Isolate one chart without changing the saved layout. Add graphs, bars
  and XY plots from one menu. Bars can show lap means or cursor values.
- **Workspace navigation.** Analysis, Overlay and Observer come first.
  A quieter **Telemetry channels** button sits at the end of the row.
  Analysis returns to the last topic.
  Headline figures use the bundled Oxanium font. Tables keep the interface
  font with aligned digits.
- **Lap folder.** Open a folder from Captures and see its current path
  next to the button. Changing folders clears the old search filter.
- **Graph exports.** Save PNG images and CSV data from analysis graphs,
  including the comparison strip, damper histograms, sectors and stint
  charts. The Telemetry channels export buttons stay visible in tight spaces.
- **On-demand help.** Click an information button beside a figure or
  graph. Corner by corner compares both braking and full throttle points
  with the reference lap in metres earlier or later along the track.
- **Lap analysis.** Summary compares each corner with the reference lap.
  It shows entry, minimum and exit speed, braking and full throttle points,
  time past the limit and the time gained or lost. Click a corner to see
  it on the graphs and the map. Further pages cover Tyres, Handling
  balance, Brakes, Suspension and Engine.
  A page opens with a row of figures of the lap (top speed, share of the
  lap at full throttle, seconds with a wheel locked, spinning or
  sliding by axle, balance in the corners, travel used…), each with the
  figure of the reference lap under it. The delta and graphs follow. The
  four wheels of a quantity are four graphs placed like the wheels of
  the car, on one scale, and the corners of the track are shaded and
  numbered on every graph. Arrange custom charts in *Telemetry channels*.
- **A page for whoever watches: the Observer tab.** Studio can serve
  the session as a web page for somebody who follows it beside the
  driver, on a phone, a tablet or another computer of the same network.
  It works in a race, in qualifying and in practice and shows the
  classification (by position in a race, by best lap otherwise) with an
  arrow on the cars that have just gained or lost a place, the map of
  the track with every car on it, the flag of the track (clear, yellow
  with the car it is out for, chequered), the fastest lap, how much of
  the race is done, and the observed driver: place, the cars in front
  and behind with the gap to each, the lap in progress against the
  best, last and best lap and fuel left. A car that is shown the blue
  flag is blue on the map and carries a flag, and so does a car a
  yellow flag is out for. The tab is a switch and an address: nothing is
  served until it is asked for, and to this computer alone unless a
  second box lets the network in. The server exposes fixed routes for
  the page, its font and session data. It sends nothing to LFS.
  The live snapshot gains, for each car of the standings, its place on
  the track, the flags it is shown and whether it has finished, and the
  laps of the race (`race_laps_total`). Cars that run together are
  pushed apart on the map so that every number can be read.
- **The observer page: sectors, and how the driver is driving.** The
  classification has the time of each sector of every car's last lap
  (S1, S2, S3…) after the last lap, in a race, in qualifying and in
  practice: green for that car's best time in the sector, purple for
  the best anybody has done in it. The panel of the observed driver now
  shows the gear, the speed, the revs and the throttle and the brake as
  two bars, as the car is driven; the time of the lap in progress next
  to how it compares with the best; the sectors of the last lap; and,
  in a race, under the gap to the car in front and to the car behind,
  what that gap changed over the driver's last lap ("−0.4 s a lap":
  the two are closer), green when it is good news for the driver and
  red when it is not. The page asks for the picture four times a second
  instead of two, one question at a time, and gives up on an answer
  that does not come. On a phone, and on a window too narrow for them,
  the sector columns are left out of the table; the driver's own are
  always in the panel. The sectors are those LFS times (a lap that
  lacks a split shows none; a track without split lines has no sector
  columns), and two cars with the same time in a sector both hold it.
  The live snapshot gains the pedals of the viewed car (`view_throttle`,
  `view_brake`, from 0 to 1), the sectors a lap has (`num_sectors`) and,
  for each car of the standings, the sectors of its last lap and what
  each is (`sectors_ms`, `sector_marks`).
- **A reference lap you fix.** Right-click a lap in the Captures panel,
  *Use as the reference lap*: from then on that lap goes in front of
  whatever is selected of the same car and track, selected or not, and
  the delta, the figures on the analysis pages, the graphs and the map
  are measured against it. One per car and track, remembered, marked
  with a star in the list and in the header of the pages. Until one is
  fixed the reference is, as before, the first lap of the selection.
- **The track map is a line painted by one datum.** *Colour by* paints
  one lap by the time it gains or loses against the reference lap, by
  its speed, by throttle and brake or by the state of the tyres, with a
  legend of the colours; the other selected laps are thin lines under
  it. Corner numbers start at the finish line. Short bars mark the
  finish and the sectors. The *Layers* menu remembers which marks,
  numbers, track picture and theoretical line to show. Solid traces
  show the selected recordings. A dashed white line shows a path
  calculated from road geometry. The colour scale sits below the map.
- **The capture bar.** Under the menus, visible from every tab: one
  button starts and stops a capture, and a light tells whether LFS is
  running (grey when it is not), whether InSim is open (amber, with the
  command to type) and, once connected (green), the version, the track,
  the car and the camera. An outside view can interrupt OutSim even
  while OutGauge continues. Red indicates a connected CSV capture.
  The sample counter confirms that telemetry is arriving.
- **Sharing OutSim and OutGauge with other programs.** LFS sends each
  stream to one port and one program can listen on it, so the capture
  could not run next to Crew Chief (which asks for the same OutSim port
  and options), a dashboard or a motion rig. `--forward-outsim
  [HOST:]PORT` and `--forward-outgauge [HOST:]PORT` make the capture send
  a copy of every packet it receives, byte for byte, to another program;
  they can be given more than once. In Studio: *Capture settings… →
  Share with other programs*, with a box for Crew Chief and one for
  SimHub, and fields for other addresses. Checked with Crew Chief
  4.19 and SimHub 9 running next to a capture on LFS 0.8D: the three
  received the telemetry at once.
- Two channels per wheel in Studio, next to the lock-up one: **Wheelspin**
  and **Sliding**. A tyre past its limit is told apart by the way it went
  past it: the wheel turns slower than the road (brake), faster (throttle)
  or moves sideways (steering, speed).

### Changed

- The overlay uses bundled Oxanium for large readouts on the desktop
  and in VR. Labels, units, lap times and standings retain Segoe UI.
  Module sizes and saved positions stay the same.

- The track table generator accepts an optional `--lfs-version` for
  the manifest. It no longer looks for a README above the input folder.

- **Manual connection to LFS.** *Tools → Configure LFS…* shows the
  OutSim and OutGauge lines to copy into `cfg.txt` and the `/insim`
  command to enter each time you start LFS. Both use the ports in
  *Capture settings…*. Studio leaves the game folder untouched.
- **Track and car data.** Studio uses the supplied track tables and
  pictures, plus any you add to your profile. The optional road edges
  and terrain use local copies in the profile's `smx` folder.
  Copy `CAR_info.bin` to `car_info` for car data. Import replay
  laps from a copy of the RAF outside LFS.
- **Telemetry channels** labels each graph with the channel name and
  display unit (km/h, degrees, per cent, g, kN, mm or °C). A pedal
  runs from 0 to 100 %, an acceleration is centred on zero, a speed
  starts at zero, and the range comes from the bulk of the lap, so one
  instant of wheelspin no longer flattens the slip graph. The four
  wheels of a quantity share one scale in every graph and keep one
  colour each (FL, FR, RL, RR). The legend of a shared row is a line
  above the plot instead of a box on top of the data. A yes/no channel
  is a strip with a lane per lap, filled where it is on. Chart CSVs use
  display units and rounded values. Capture files keep their original units.
- **Overlay typography and contrast.** The sixteen layers use
  aligned digits and stable colours. Background opacity leaves the
  numbers legible. Time gaps use tenths below 9.95 s and whole
  seconds for longer gaps. New layers open around the screen edges.
- **Overlay layers.** Select a name under Timing, Car or Race to
  preview the layer with sample data and edit its settings, even
  before starting a capture. Tick its box to show it over the game.
  The editor includes a background opacity slider and an Original size
  button. The overlay lock stays in view, and Display and VR groups
  the settings for borderless windows and SteamVR.
- **Radar.** The 360° view marks the observed car in light blue. Each
  rival has a tapered nose and windows that turn with its heading.
  Side warnings sit outside the dial, clear of cars at the edge.
  The radar zooms to half and then a third of its range as a car draws
  near. A split yellow lamp marks a nearby car in the next lane. A
  solid red bar marks overlap. The cars immediately ahead and behind
  in the standings have white outlines or, beyond the edge, arrows
  showing their distance.
- **Grip panel.** Each wheel shows the remaining grip and three fixed
  indicators. A fuchsia padlock signals a lock-up, a white circular arrow
  signals wheelspin, and a turquoise double arrow signals lateral slip.
  Several can light up together. Temperatures remain in the analysis views.
- **Track traffic.** Your row stays in the middle, highlighted in light
  blue. Up to two cars ahead and two behind appear in track order,
  with the closest next to you. Distances in metres follow the track
  across the finish line and include lapped cars. Race position stays
  on the right. Live snapshots now include each car's InSim path node
  when its position is reliable.
- **Shift lights and race warnings.** The RPM bar shows one upward
  chevron on yellow from 84 % of the configured redline and two on
  red from 95 %. It keeps its colour scale and marks every 1000 rpm.
  The flag layer shows only active flags, each with a matching illuminated
  border. It hides when the last flag clears or the signal is lost,
  including in VR. Only the side lamps flash when the
  pit limiter is on, keeping the status text steady. The enabled layer
  appears only while InSim reports the observed car in the pit lane,
  even when the limiter is off. This also applies in VR.
- **Fuel and drivetrain.** Range and projected margin at the finish
  have separate labels. Small deficits keep their minus sign. A gauge
  marks quarters of the tank. The speed readout is larger and neutral
  and reverse have distinct colours.
- **Gaps and deltas.** Direction markers and separate columns identify
  each rival, time gap and distance. Both delta bars have intermediate
  ticks and arrows for values outside the displayed scale. The G-meter
  shows the direction of acceleration and separates fractional ring labels.
- **Session info.** Both session
  layouts keep position, lap and delta in fixed locations and include
  the lap total when the race has a set distance. A light blue
  marker identifies the observed driver's row in the standings.
  The G-meter labels its rings. The race panel uses the same figures
  and colours.
- **Stint tab**: the figures of the stint are tiles (laps, best and mean
  lap, consistency, theoretical best, pace trend, fuel per lap, laps of
  fuel left, top speed, peak g) instead of a paragraph; lap times are
  points on an axis fitted to the times, with the best lap dashed, and a
  lap far off the others (a standing start, a pit stop) no longer
  flattens the chart; fuel left and fuel used per lap have a chart each;
  one legend for the four wheels stays in place while the charts scroll.
- **Sectors tab**: a table of sector and lap times with the gap to the
  best of each column (best and worst marked, the theoretical best in
  the last row), sortable; tiles for the best lap, the theoretical best
  and the time to find; and one chart, of the time lost per sector.
- **Dampers tab**: the four histograms share one scale; the samples
  beyond ±200 mm/s have a hatched bar of their own with their share
  instead of piling up in the last bins; a table under each histogram
  replaces the sentences, and a legend says which lap is filled and
  which is the outline.
- **Elevation**: one profile of the track, with a fill, replaces one line
  per lap; the corner numbers run along the top and the finish and
  sector lines are marked. The banking axis is there only when there is
  banking data.
- The **Channels** panel appears in Telemetry channels, leaving more
  room for the map and tables in Analysis. The overlay displays the
  race dashboard data over the game. Observer takes the dashboard's
  place in the main window.
- **Chart exports.** CSV files from Telemetry channels identify the car,
  track, laps, reference, x-axis and visible stretch. Lines beginning
  with `#` describe each column, its sign and its source. Column headings
  include the displayed units, such as `Speed [km/h]`. PNG files carry
  the same context in the heading and description, plus each lap's
  colour, line style and time. Export a whole tab as a single image or
  save a CSV row every 5 m for one graph or all line graphs on that tab.
  Each row includes position, lap clock, time gap and channel means.
- The **time gap to the reference lap** follows the cursor and zoom
  in a single strip above the tabs.
- The G-G diagram uses a square plot with circles at 0.5 g, 1 g and 1.5 g.
  Bars follow the units and scales of their channels.
- **The Capture tab is gone.** Its fields are in *Tools → Capture
  settings…* (also the *Settings…* button of the bar) and are now
  remembered from one start to the next; its log is the *Capture log*
  panel, hidden until asked for in the *View* menu. The saved window
  layout is reset once.
- **Laps of fuel** shows estimated range. When a finish
  estimate is available for a race with a lap target, the warning
  colour reflects the projected fuel margin at the flag.
- **Grip** estimates the remaining margin at each wheel from the
  fraction of the contact patch sliding in LFS. The percentage is
  smoothed for readability. Separate indicators for lock-up, wheelspin
  and sliding stay lit for three updates. Peak tyre force cannot be
  inferred from the percentage alone.
- The capture reports to the overlay what each tyre did between two
  snapshots. The overlay sees one sample in ten: in a real lap, 24 of 94
  wheelspins and 2 of 17 lock-ups were shorter than that and never shown.
- **Lockup** in Studio is the same event as the lock-up light of the
  overlay. It was `brake > 0.1 and slip ratio < -0.3`; a wheel dragged by
  the engine, or one that slides at 15 % of slip, was not counted.

### Fixed

- The live time delta shows milliseconds in the overlay, session panel
  and Observer. The bar follows the sign immediately and stays visible
  for small gains and losses.
- Each grip percentage keeps the same colour across wheel events. The
  scale is green at 31–100%, yellow at 16–30%, orange at 1–15% and red
  at 0%. Each wheel restarts its average after losing contact.
- Capture retries up to twice if local LFS disconnects before its first
  InSim reply during startup, with retries enabled and no password set.
- The export dialog keeps the selected laps and chart while you choose
  the file name. Overwrite checks use the final file extension.
  A saved reference is restored when indexing finishes.
- Overlay and Observer discard readings from the previous driver and
  session. The fuel margin uses race progress when joining mid-race.
  Capture settings reject conflicting UDP ports before recording starts.
- Profile migration checks that the new settings were saved before
  clearing the old ones. An inaccessible workspace now has a visible
  recovery path at startup.
- Setup checks its destination before removing old runtime files.
  Uninstalling after an upgrade from 0.5.x preserves the user's edited
  `config\cars.json` as well as recordings and exports. The Windows build
  checks the installed manuals, fonts and OpenVR library.
- Fixed a startup crash when upgrading from a layout with the map
  below the lap list. Studio keeps the window geometry and capture
  log visibility and opens the map and elevation on the right.

- Running the release workflow manually on a tag now stays a dry run.
  Only pushing a version tag can publish a release.

- The opening lap of a race is recognised when the timing line comes
  a few metres before the track distance wraps. A short tail of readings
  from the next lap no longer turns a grid start into a flying lap.
- A windowed Windows build now supplies missing output streams for
  graphics diagnostics. Opening and closing the connection dialog twice
  and copying both fields are part of the packaged application check.
- A capture recorded nothing, and the overlay stayed empty, when LFS sent
  OutSim and OutGauge a few milliseconds apart. Each stream has a timer
  of its own: in a session that began in an outside view, LFS 0.8D sent
  OutGauge at ...920, ...930 and OutSim at ...913, ...923, and only
  packets with the very same time stamp were joined. Each OutSim packet
  is now joined with the OutGauge packet just before it. The fault was
  also in 0.5.x.
- When OutGauge arrives and OutSim does not, the capture now says the
  usual reason: LFS sends OutSim only from the driver's view or a custom
  view. It used to point at `cfg.txt` alone. The README and the manual
  say it too.

## [0.6.0] — 2026-12-19

The result of a full review of the project. In short:

- **The numbers are right.** Longitudinal and lateral acceleration,
  sideslip, load transfers, friction use and the track geometry were
  computed from data read in the wrong axes or at the wrong place. They
  are corrected and checked against real laps.
- **Captures are safe.** They are written to disk as they arrive, cut
  into laps the same way while capturing, at stop and afterwards, and
  the files are a third smaller. InSim reconnects by itself.
- **Studio does not block or freeze**, loads laps in the background,
  keeps your workbooks as you left them and reopens your last session.
- **The interface is complete in Spanish**, and the manual is inside the
  program (*Help → User manual…*).
- **The download is smaller**: about 192 MB installed instead of 375 MB.

**Installing.** Run `lfs-race-engineer-setup-0.6.0.exe`. It installs for
your user without administrator rights and can be run over 0.5.x: your
captures and your settings are kept. The installer is not digitally
signed, so Windows may show "Windows protected your PC": choose "More
info" and then "Run anyway". It needs Windows 10 (version 1809) or newer
and LFS 0.8B or newer.

**If you come from 0.5.x.** Settings, workbooks and the car file move by
themselves to `%LOCALAPPDATA%\LFS Race Engineer`; laps are analysed
again the first time you open them, because the old cache held wrong
values. On the command line, `--car` is gone, `--outsim-opts` is read as
hexadecimal and a failed capture exits with a non-zero code. The capture
listens on this computer only unless you say otherwise (`--bind-host`).

**Known limits.** The capture and the LFS protocol code were rewritten
and are tested against recorded captures and a simulated LFS; the VR
mirror is tested against a stand-in for SteamVR; the reader of
`CAR_info.bin` has not been checked against a real export. If something
misbehaves, the log is `%LOCALAPPDATA%\LFS Race Engineer\logs\studio.log`.

### Added

- A log file. Studio writes `logs\studio.log` in its data folder; an
  unexpected error is recorded there with its traceback and reported in
  a dialog that names the file, instead of vanishing silently.
- *Help → User manual…* (Shift+F1) opens the manual inside the app. The
  viewer existed but was not connected to any menu.
- Telemetry tab: *Export PNG* and *Export CSV* for the active card, a
  lap legend that marks the reference lap, *Reset zoom* (also by double
  click), *Link X* to zoom all the graphs of a worksheet together,
  renaming a worksheet from its tab and deleting a saved workbook.
- The G-G card of the default workbook is drawn (it was a placeholder).
- Overlay: a *Lock overlays* option makes the modules click-through,
  and each module has a button to reset its size. The ticked modules and
  every overlay setting come back when Studio starts.

### Changed

- **One folder for everything the app stores about you**:
  `%LOCALAPPDATA%\LFS Race Engineer` now holds the settings
  (`settings.ini`), the lap cache, your workbooks, the car calibration
  store, the track-image calibration and the logs. On first start the
  app moves them there from the registry and from the three folders
  older versions used (`lfs-telemetry-viewer`, `LFS-Race-Engineer`,
  `~/.lfs-telemetry`). The old lap cache is deleted rather than moved:
  it is rebuilt on demand.
- **One product name.** The window title, *About* and the command-line
  help say "LFS Race Engineer" (the window used to say "LFS Telemetry
  Studio").
- **Captures default to `Documents\LFS Race Engineer`**, and the app
  reopens the workspace you used last. If an older version left a
  `captures` folder next to the program, it keeps being used until you
  choose another one. The installer no longer creates that folder.
- Opening a capture `.csv` directly (command-line argument or the
  optional file association) opens its folder and selects the file.
- **The lap cache has a size limit** (512 MB; set
  `LFS_RACE_ENGINEER_CACHE_MB` to change it) and drops the laps you have
  not opened for longest. Each entry is about 40 % smaller. *File →
  Clear Lap Cache* now deletes the cache on disk and says how much it
  freed; it used to clear only the laps held in memory.
- Studio keeps at most 12 loaded laps in memory instead of every lap
  opened during the session.
- The installed app is smaller again (about 192 MB on disk, from 334 MB
  in 0.5.3 and 375 MB in 0.5.2): it no longer carries the test-suites of
  SciPy and the SciPy subpackages the app never loads, the examples of
  pyqtgraph, the software OpenGL renderer, Qt Network, unused Qt
  translations or the OpenVR libraries of other platforms.
- The track map images are WebP instead of TIFF: 6 MB instead of 66 MB,
  same size in pixels. Your own `<ENV>.png`, `.jpg` or `.tif` is still
  accepted (see where below).
- Track files load about ten times faster and are cached; banking and
  height maps are about twenty times faster; blind-crest markers no
  longer flag the end of every lap.
- `racing_lines/` is regenerated from LFS 0.8C with the corrected code
  and has a manifest (`_manifest.json`) that records the LFS version,
  the parameters and the generator commit. The tables gain the columns
  `pth_node` and `lap_length_m`, and `offset_m` is now positive to the
  right. Numbers are written with nine significant digits, which makes
  the folder 10 MB instead of 17 MB and the files reproducible.
- Studio starts faster: SciPy (178 modules, about a third of a second)
  is loaded when the first lap on a known track is opened, not at
  start-up.
- SciPy is used only for its spatial index. The Gaussian smoothing of
  the reference line is done with numpy (same numbers), so the app no
  longer loads `scipy.ndimage` and what it drags in.
- **Telemetry charts draw every sample.** Zooming in shows the real
  data (a 3 s braking zone used to show about 37 of its 300 samples),
  the zoom survives ticking a channel or the arrival of a new lap, and
  editing one card no longer rebuilds the whole workbook. Opening the
  tab takes about 0.15 s instead of 1.3 s.
- The G-G diagram and the "Long. + Lat. acceleration" card of the
  default workbook, and the *Friction circle* preset, plot the
  acceleration in the car's axes.
- **Capture listens on this computer only by default.** The OutSim and
  OutGauge listeners bind to 127.0.0.1, to every interface when
  `--insim-host` names another machine, and to the address given with
  the new `--bind-host` option. If LFS runs on this computer but its
  `cfg.txt` sends to the LAN address, use `--bind-host 0.0.0.0` (or set
  the addresses to 127.0.0.1, as *Configure LFS* does).
- LFS 0.8B or newer is required (InSim version 10). An older LFS is
  refused at start with a message that says so, instead of being read
  with the wrong packet layouts.
- **Car data comes from one chain, value by value**: the built-in
  table, the `CAR_info.bin` that LFS exports (press O in the garage),
  your `cars.json` in the data folder, and calibration. A partial entry
  in `cars.json` no longer turns the car into a generic single-seater,
  and `lfs-telemetry calibrate --show` lists every value in use and
  where it comes from. `config/cars.json` in the install folder is now
  `config/cars.example.json`, an example to copy: nothing in the install
  folder is read as car data. The environment variables
  `LFS_TELEMETRY_CARS_JSON`, `LFS_TELEMETRY_CAR_STORE` and
  `LFS_TELEMETRY_CAR_INFO_DIR` are gone.
- Stock car masses are the official ones from lfs.net plus the 70 kg
  driver (XFG 1012 kg instead of 975, XRG 1220 instead of 1100, RB4 1280
  instead of 1180).
- **RAF import writes 100 samples per second** (LFS 0.8 stores 1000): a
  Blackwood lap goes from 73 MB and 4.7 s to 5.5 MB and 0.6 s.
  `lfs-telemetry raf-import --full-rate` keeps every sample. In Studio
  the import runs in the background with a progress window and a Cancel
  button.
- Track map and Elevation: selecting laps no longer redraws everything
  or resets the zoom; the track picture and the mesh work no longer
  block the window (a second lap on the Elevation dock blocked it for
  0.6 s; now 7 ms); picture memory is limited to two environments.
- Elevation: banking is read from the road surface under the path (the
  old estimate took walls for asphalt and gave up to 85 degrees), the
  blind-crest markers no longer need a mesh, and the "narrow wall"
  markers, which marked nearly the whole lap, are removed. A status line
  says which SMX mesh is in use, or that there is none and where the
  download goes.
- Overlay windows repaint, and the VR mirror uploads, only when what
  they show changes (the mirror re-drew and uploaded every module 30
  times a second for data that change 10 times). The Live tab and the
  race dashboard share one reader of the live data, which runs only
  while an overlay module or the dashboard is visible.
- Overlay modules never take the keyboard focus from LFS, a right click
  no longer resets a module's size, and the session window keeps the
  size you give it.
- **Capture files are about 35 % smaller and load about twice as
  fast**, with the same values at the precision LFS sends them. Every
  file starts with a `# meta` line that says what it is (a lap or a
  whole session, samples, car, track, lap number, official lap time,
  whether the lap is complete). Older versions of the app still read
  the new files.
- `--per-lap` works without InSim (laps are cut on the track ruler;
  there are no official lap times then). `reslice` gains
  `--include-out-lap` and loses `--min-drop-m`. New column
  `ctx_session_generation`, which changes when a new session starts.
- Studio reopens the laps and the workbook of the last session, the
  *View* menu lists the Race dashboard, and the close and float buttons
  of the docks are visible on the dark theme. The channels dock is
  called "Channels" (it shared the name "Telemetry" with the tab).
- Dampers tab: the histograms show the share of samples per 5 mm/s
  bar, so two laps of different length can be compared; the low/high
  speed limit is 25 mm/s everywhere (the help said 50).
- Workbook cards: normalised channels share one row whatever their
  units; the bar card shows the value at the cursor or the lap mean, as
  its option says.
- **The captures list no longer reads the captures.** New files say
  what they are in their first lines; older ones are read once in the
  background and remembered. The list tells session files from laps,
  shows the lap time LFS reported and the length of the lap, marks
  partial laps and race starts, sorts numbers as numbers and keeps the
  selection when it refreshes.
- Opening laps no longer blocks the window: the derived channels are
  computed in the loading thread, each file is loaded once however many
  panels ask for it, and a selection is announced once.
- **Command line.** A failed capture exits with a non-zero code (1 on
  an error, 3 when the time limit passes without a sample; 0 for a
  normal end or a stop). Options that contradict each other are refused
  with the reason instead of being ignored. `--laps` works without
  InSim, a session file given without an extension gets `.csv`, and
  every option is documented in `--help`. `--car` is removed (it never
  had an effect). `--outsim-opts` is always read as hexadecimal, as in
  `cfg.txt` (`511` used to be taken as decimal). `--seconds` and
  `calibrate --timeout` hold when LFS sends nothing, and Ctrl+C
  interrupts `calibrate`, `reslice` and `raf-import`.
- Lap files beyond lap 99 are named `_lap100`, `_lap101`…, and
  unfinished lap files left by a killed capture are removed at the next
  start. The live snapshot carries only what the overlay and the race
  dashboard read (about a third smaller).
- **The program's own data is inside the package.** Track tables,
  track pictures, bundled settings and the manual are found wherever the
  program is started from: a `pip install` of the project now has maps
  and reference lines, and the packaged app no longer changes the
  current directory at start, so a relative path on the command line
  means what you typed. The install folder has the program at the top
  and everything else under `_internal\`; updating over an older
  version removes what that version left next to the program (never
  your captures). To use your own track picture or the table of a track
  that is not shipped, put it in `tracks\` or `racing_lines\` inside
  the data folder (`%LOCALAPPDATA%\LFS Race Engineer`), where updates
  do not touch it.
- **The Spanish interface is complete.** Every menu, tab, dialog,
  overlay module, chart axis and built-in workbook template is
  translated, the channel list shows Spanish channel names, and the
  standard buttons (Yes, No, Save, Cancel) follow the language too. 89
  texts had no translation and 97 never went through the translator.
  Spanish channel names and explanations use one vocabulary.
- Changing the language under *View → Language* offers to restart the
  application. Until then the interface stays entirely in the previous
  language instead of mixing both.
- **The documentation describes this version.** The README, the user
  manual (*Help → User manual…*, in English and Spanish) and the two
  developer guides are rewritten against the code: every menu, key and
  file they name exists, the command-line tables are written from
  `--help`, and every example runs. Tests keep them that way.
- **Channel list.** Every column of a capture has a name, unit, group
  and help text in English and Spanish (200 channels, 139 before). New
  channels: `accel_long_mps2`, `accel_lat_mps2`, `vel_long_mps` and
  `vel_lat_mps` (in the car's own axes), `ground_speed_ms` (true speed),
  `roll_rate_rads`, `pitch_rate_rads`, and the force along and across
  each tyre (`wheel_*_tyre_long_force_n`, `wheel_*_tyre_lat_force_n`).
  `accel_x/y` and `vel_x/y` are labelled as what they are: components
  in the axes of the map. `ffb_load_pct` is replaced by
  `ffb_load_ratio`; a workbook card that used the old name has to be
  pointed at the new one.
- Installer: it asks you to close the app instead of replacing files in
  use, requires Windows 10 1809 or newer, ships the licence texts of
  every bundled library (`THIRD_PARTY_NOTICES.txt`), and the uninstaller
  offers to delete your settings folder (default: keep it).

### Removed

- Four overlay windows that the Live tab never offered (position and
  the three pedal bars), with the two values only they read in the live
  snapshot (`view_throttle`, `view_clutch`), and a number of functions
  nothing called.
- `telemetry.track.enrich`: the track segmentation it contained is now
  `telemetry.track.segments`; its second, unused way of adding track
  columns to a table (straight from the `.pth` files of an LFS install)
  is no longer part of the application.
- `assets/source/mods/mod_sizes.json`, a table of mod-car dimensions
  derived from another tool's database. Nothing in the application read
  it. `CREDITS.md` now lists every piece of third-party material that
  is distributed, with its origin and terms.

### Fixed

- **Longitudinal and lateral acceleration were read in the wrong
  axes.** OutSim sends acceleration and velocity in the axes of the
  map, not of the car, and the app treated them as the car's. Lateral
  g, load transfers, the slope-corrected acceleration and the peak g of
  a lap or a stint therefore changed with the direction the car was
  facing. They are now rotated into the car's frame first. On a real
  lap the lateral acceleration now matches the tyre forces (correlation
  0.997; it was -0.15).
- The sideslip angle is the real body slip angle (median 1 degree on a
  clean lap; it used to read about 80), positive when the car moves
  towards its right and blank below 2 m/s.
- Yaw-rate, tyre-work, brake-power and coasting channels use the true
  speed instead of the speedometer, which drops when the wheels lock
  and overshoots with wheelspin.
- Dash-light channels show the lamps that are lit, not the lamps the
  dashboard has (handbrake, oil, battery, full beam and indicators used
  to read "on" for the whole lap).
- FFB load no longer sits pegged at its limit: it is the steering
  torque relative to a per-car reference, or to the lap's own 99.5th
  percentile.
- Friction use is computed with the tyre's friction coefficient and the
  measured wheel load (downforce was counted twice) and is blank while
  a wheel is in the air.
- Brake bias, brake power, friction use and tyre work use the forces
  along and across each tyre. The wheel forces LFS sends are in car
  axes and were used as if the front wheels were never steered.
- The understeer index reads the same in left and right corners; real
  and theoretical load transfers share sign and definition; steering
  and throttle reversal rates count real reversals; roll and pitch
  gradients come from the suspension and ignore banking and gradient.
- Damper histogram: percentages add up to 100, samples at rest are left
  out, and the low/high-speed limit always falls on a bar edge.
- **Track geometry.** Pit-lane nodes no longer leak into six reversed
  layouts (BL3R, FE2R, FE3R, FE5R, FE6R, WE2R); every circuit starts at
  its finish line and reports its real lap length.
- The AI reference line read from the LFS `.knw` files is placed on the
  right corners and on the right side of the track. It was shifted along
  the lap (about 330 m on Blackwood) and mirrored, and the per-car AI
  line of the Track map, which never appeared, is now drawn.
- Track edges are drawn on their own side and the reference line stays
  inside the drivable corridor (it left it at 5.7 % of the nodes).
- Target speed is continuous across the start/finish line (15 circuits
  had a jump of more than 20 km/h there). It is documented as what it
  is: an upper bound from tyre friction alone.
- Corners and straights are split consistently and the start/finish
  straight is one segment instead of two.
- Track channels are continuous along the lap instead of jumping from
  node to node (steps of up to 11 m): the car is projected onto the
  track line. `track_offset_m` is the signed lateral distance to that
  line (+ right). A lap with an unusable position row still loads.
- Live gaps and "laps down" are right around the start/finish line (a
  gap published as 360 m was 527 m).
- SMX track meshes: colours are read in the right byte order and
  surfaces are told apart on their real colours.
- **Selecting a card no longer rewrites its channels.** A card keeps
  its channels, their order and their colours with or without a lap
  loaded, the first lap no longer replaces a card with the default
  channels, and the app stops asking to save a workbook you did not
  change.
- Workbooks: dragging worksheet tabs is safe (closing or adding a graph
  used to hit another worksheet afterwards); a saved workbook reopens
  with its file, so *Save* does not ask for a name; names with accents
  or symbols are saved and restored; *Save as…* asks before replacing a
  file and does not take the name of a template; the Overlay and Norm.
  options are saved; editing the G-G card keeps it a G-G card; a broken
  workbook file is reported instead of being replaced by Default; one
  faulty card no longer blanks the others.
- **Collision and incident data from InSim were decoded with the
  layout of an older InSim version.** Contacts between cars, object
  hits and hot-lap-validity events had wrong time stamps and speeds (the
  `ctx_view_last_hlv_speed_ms` column held a byte of the time stamp).
  Pit-work and host-rule flags now decode to the right names.
- The InSim connection is checked when a capture starts: the LFS
  version is recorded (`ctx_lfs_version` is no longer empty), and a
  wrong port or admin password is reported at once. The race rules and
  the number of splits are known as soon as the capture connects.
  Drivers who leave no longer stay in the standings.
- Player names in Cyrillic, Greek, Central European, Turkish, Baltic,
  Japanese, Chinese and Korean are shown correctly.
- On a host, chat messages starting with "!" are no longer hidden.
- **When LFS is closed or restarted during a capture, InSim reconnects
  by itself** and the race state starts afresh. The capture used to go
  on with frozen cars and no lap times.
- A second capture on the same UDP ports fails with a clear message
  instead of recording nothing. A missing OutGauge stream or a wrong
  `OutSim Opts` no longer gives an empty capture without explanation,
  and no longer makes memory grow.
- The stand-alone viewers (`scripts/motec_view.py`,
  `scripts/wheel_view.py`, `tools/full_lap_plots.py`,
  `tools/full_lap_report.py`) work again on current captures and plot
  the acceleration in the car's axes and the forces along each tyre;
  `scripts/live_inspect.py` shows the real number of players. They take
  `--output` to write the figure without opening a window.
- The two synthetic sample laps in `assets/` follow the LFS conventions
  (motion in map axes, LFS heading, wheel order, track ruler), so tests
  on them can catch a frame mix-up; they shrink from 15 MB to 2 MB.
- **Laps imported from LFS Replay Analyser Files were wrong**: wheels
  under the wrong names, the lateral force in place of the vertical
  load, a lap ten times too long with LFS 0.8 files and the last metres
  cut off. Wheels, forces, time, roll, acceleration, velocity and yaw
  rate now follow the conventions of a captured lap, so both can be
  compared channel by channel.
- `lfs-telemetry calibrate` has an effect: the analysis reads what it
  measured (it wrote a file nothing read). `CAR_info.bin` gives the real
  height of the centre of gravity instead of the height of the place
  where the car stood.
- Car ids are always text (a mod called `012345` or `12e345` is not a
  number), and a `cars.json` that cannot be read is never overwritten:
  `calibrate` refuses to save and says why.
- **Track map and Elevation place laps on the track ruler**, so the
  first lap of a race and laps started on the grid are drawn (they were
  missing from the map).
- The distance/time choice of the x axis is shared by charts, map,
  elevation and status bar from start-up (with "time" restored from the
  last session the map put its cursor at 45 m when the chart said
  45 s). The lap replay runs in real time on the current axis without
  switching it.
- Track map: the AI line uses the configured LFS folder and the legend
  says why it is missing; the legend shows the real colours. Elevation:
  SMX meshes are looked for in the configured LFS folder, the surface
  strip runs along the lap, and blind-crest markers no longer appear at
  the end of every lap.
- Closing Studio stops the map replay timer and the docks' background
  work.
- A `track_overlays.json` saved as UTF-16, or otherwise unreadable, no
  longer prevents Studio from starting and is never overwritten.
- **The overlay and the race dashboard show the same values.** The
  dashboard shows the real gear (it showed N in reverse and one gear too
  many elsewhere), the lap is the lap in progress in both, an unknown
  position is "--" instead of "P0", and the race/qualifying indicator
  works. The tyre panel turns red for a locked or sliding wheel; the
  radar's side warning no longer depends on the colour thresholds; the
  G-meter dot stays inside its dial.
- **Live data that stop arriving are no longer left on screen.** 1.5 s
  after the last update every overlay module dims and shows dashes and
  the dashboard empties. The last frame of a previous session is not
  shown.
- Closing Studio really stops the overlay and dashboard timers and
  releases the SteamVR session (the fix announced in 0.5.1 never ran).
  The VR mirror shows upload failures in its status, retries with a
  delay instead of 30 times a second, and switches itself off when
  SteamVR closes.
- **Laps are cut the same way while capturing, at stop and by
  `reslice`**: at the finish line on the track ruler, timed by LFS's
  own lap time. The last lap is no longer duplicated after a standing
  start, the first lap of a race is found, and the capture follows the
  car LFS reports as viewed instead of guessing from lap counts.
- **A capture is written to disk as it arrives.** Memory no longer
  grows with the length of the session, a killed capture keeps its
  session file up to about a second before the kill and every finished
  lap, and closing a lap no longer stalls reception.
- The `ctx_*` columns hold the race state of each sample. They used to
  hold the state at the moment the file was written, so the first row
  of a lap already contained that lap's time. Object-hit and pit-stop
  counts are those of the viewed car.
- `reslice` keeps every column (it lost 30) and reproduces the lap
  files and lap numbers of the capture.
- Mod car ids stay text when a capture is read, and a `#` inside a
  text cell no longer truncates the row.
- **Studio could freeze for good while laps were loading.** Python's
  garbage collector could start in a loading thread and deadlock with
  the interface; it now runs on the interface thread only.
- Stint and Sectors tabs: fuel use per lap was multiplied by 100 twice
  (2.5 % was shown as 250 %), every lap was labelled "L0", the
  damper-work chart was always empty and the theoretical-best line was
  never drawn. Both tabs now give the same theoretical best, and a lap
  from a standing start no longer sets a best sector.
- Dampers, Sectors and Stint no longer stay on "Loading…" when a lap
  cannot be loaded: they say which lap failed and why.
- Texts that did not match what the app does: *Configure LFS*, *About*
  and the status bar no longer say that `cfg.txt` needs InSim entries
  and state the `/insim` step; the help takes its formulas from the
  channel list and no longer loses fragments such as "<0.05"; the VR
  help says what the mirror really does; Ctrl+Q quits on Windows.
- **Charts by distance, lap comparison and sectors place every sample
  on the track ruler, measured from the finish line.** They used the
  distance travelled, which LFS leaves at 0 for the whole first lap of
  a race and which depends on the line driven. The first lap of a race
  is now drawn by distance like any other, with its run from the grid
  before 0, and two laps line up at the same point of the track
  wherever each file was cut.
- Session files, partial laps and launches from the grid no longer
  enter averages, trends or the theoretical best, and laps are ordered
  by when they were driven, not by the order of selection. The lap time
  is the one LFS reported.
- Stint: the grip index takes the tyre temperature into account, laps
  keep their own number, and a lap with a refuel no longer counts as a
  lap that used no fuel. Top speed is the speed over the ground.
- A capture with a damaged row, an empty or header-only file, or a
  damaged track table no longer stops a lap from loading.
- Captures made with the basic 64-byte OutSim packet are drawn by time,
  and the channels they do not have are no longer shown as zeros.
- F5 refreshes the captures again (it was bound to two actions), and
  the charts are cleared when another workspace is opened.
- The overlay's G-meter shows longitudinal and lateral acceleration in
  the car's own axes; it used to turn with the compass.
- Predicted lap and sum of best sectors work on tracks with any number
  of splits (with two splits there was never a value), and the
  prediction no longer climbs with the clock between two splits.
- The live delta to the best lap is measured on the track ruler, sample
  by sample: no more sawtooth, no positive bias in slow corners.
- Fuel range: the stretch before the first finish crossing no longer
  counts as a lap (the range came out up to 3.3 times too long), a lap
  with a pit stop is left out, and the estimate starts again with each
  session.
- The overlay is fed from the moment the capture starts (waiting for
  LFS, on the grid, in the garage, on pause) and goes blank at once
  when the capture ends. A car crossing the finish line is no longer
  shown one lap down for a moment.
- **Stop works while the capture is still waiting for LFS.** A capture
  that does not obey is terminated, so Start is never blocked by a
  leftover process holding the ports.
- Capture tab: the LFS light is grey, amber (waiting for LFS or
  reconnecting) or green; the lap count and the captures list keep up
  however long the session (the count stalled around the eighth lap);
  an error stays on screen until the next action.
- A SteamVR session that ends while an overlay is being updated is no
  longer recorded as a failed overlay call.
- Starting a capture failed when the app was installed for all users,
  because the default captures folder was inside the (read-only)
  install directory.
- Derived channels are recomputed after a car calibration, a new
  racing-line file or an app upgrade. The lap cache used to keep
  serving the channels computed before the change.
- *Configure LFS* no longer damages `cfg.txt` lines that contain
  unusual characters (a player name with byte 0x85 was split in two),
  keeps the file's line endings, writes the file atomically and uses
  the ports selected in the Capture tab. It refuses to patch while LFS
  is running, because LFS rewrites `cfg.txt` on exit and the patch was
  silently lost. The confirmation now mentions the `/insim` step.

## [0.5.3] — 2026-12-16

Maintenance release: three bugs that stopped the app or lost work, and
a build pipeline that produces the installer from a tagged commit.

### Added

- `LFS_RACE_ENGINEER_HOME`: when this environment variable is set, the
  settings, lap cache, user workbooks, car calibration and track-overlay
  calibration live under that folder instead of the registry and the
  user profile. Useful as a portable mode.

### Changed

- The installer is built from a clean, hash-locked environment by one
  script (`scripts/build.ps1`), and every build is self-tested before it
  is packaged. The installed app is about 45 MB smaller because it no
  longer carries libraries that only happened to be on the build machine.
- The installer adds `LICENSE.txt` and `CREDITS.txt`, and no longer
  creates an unused `exports` folder or offers a Quick Launch shortcut.
- The Studio extra depends on `PySide6-Essentials` (QtCore, QtGui and
  QtWidgets are all the app uses) instead of the full `PySide6`.

### Fixed

- Running the test-suite no longer writes to the real Windows registry
  or the real lap cache. Every module now gets its settings from one
  provider and each test runs against an empty temporary profile; the
  run fails if the real profile changes.
- `lfs-telemetry raf-import` starts again. It failed with
  `ModuleNotFoundError` before converting anything; importing a RAF from
  the Studio menu was not affected.
- Starting a capture from Studio works when the app runs from source or
  from a pip install: the capture process is launched with
  `python -m lfs_telemetry` (the previous `-m lfs_telemetry.cli` could
  not be executed). The packaged `.exe` was not affected.
- A CSV that is not a capture (another program's export, another text
  encoding) no longer prevents Studio from starting: the workspace scan
  skips it. Captures re-saved with a byte-order mark are listed and load
  normally.
- Closing the window while a workbook has unsaved changes no longer
  loses them when *Save* is chosen and the save does not complete (name
  prompt dismissed, write error): the window stays open. Previously it
  closed anyway and left the capture process running.
- A lap-cache entry written by a different pandas or numpy version is
  discarded and rebuilt instead of making the lap fail to open.
- The packaged app knows its own version. *Help → About* showed
  `0.0.0+local` and the `.exe` had no version resource; both now show the
  real version, and About also names the commit the build came from.

## [0.5.2] — 2026-07-03

### Changed

- **VR overlays stay fixed in the cockpit.** Panels are anchored in
  SteamVR *seated* space (`setOverlayTransformAbsolute` with
  `TrackingUniverseSeated`) rather than tracking the headset, so they
  hold their place when you look around. Recenter the VR view (SteamVR
  or LFS) to set where they sit.
- The VR status label under *Mirror overlays to VR* refreshes live and
  reports the connected HMD, whether LFS currently owns the VR scene
  (`LFS scene detected`), and the display device configured in LFS's
  `cfg.txt`.
- The VR mirror copies each frame once — straight from the `QImage`
  memoryview into the OpenVR pixel buffer — instead of twice per panel
  on every tick.

### Fixed

- LFS VR-headset detection reads the current `G3D_OPTIONS` line in
  `cfg.txt` (display-device and VR-system fields), while still
  recognising the legacy `OpenVR Mode` / `Oculus Mode` lines. Installs
  configured for an OpenVR or Oculus headset are identified correctly
  and shown in the VR status label.
- **VR overlay panels now render their text on high-DPI displays.** The
  off-screen frame is rasterised at the widget's device pixel ratio, so
  on 4K / 150–200 % scaling the numbers appear in the headset instead
  of just the panel background.

## [0.5.1] — 2026-07-02

### Fixed

- **VR mirror now renders inside the headset.** The SteamVR / OpenVR
  overlay path handed plain Python objects (a tuple and `bytes`) to
  pyopenvr calls that marshal through `ctypes.byref`, so every frame
  failed silently — the overlay appeared on the monitor but never in
  VR. The HMD-relative transform (`HmdMatrix34_t`) and the pixel buffer
  are now proper ctypes objects. The bug was runtime-agnostic, so this
  fixes Windows Mixed Reality (e.g. Samsung Odyssey+), Oculus and Valve
  Index alike.
- The capture subprocess is now stopped when the Studio window closes,
  so it no longer keeps the OutSim / OutGauge / InSim ports open or
  writes CSVs after you exit.
- The Live, Race-dashboard and Track-map docks stop their internal
  timers on close, avoiding stray callbacks during shutdown.
- `IS_CON` (car-to-car contact) now uses the correct 16-byte layout.
- `IS_MAL` (allowed-mods) parsing clamps the mod count to the packet
  length, so a truncated/malformed packet can no longer synthesise
  bogus mod IDs.
- RAF import reports a clear error on a malformed/undersized block
  header instead of crashing with a raw `struct` error.
- The Track-map SMX / KNW overlay now honours the configured LFS
  install folder instead of assuming `C:\LFS`.
- The lateral-grip (μ) aero fit no longer drops the fastest sample from
  its last speed bin.

### Changed

- Released builds bundle the VR mirror reliably: `openvr` is now part of
  the `[build]` extra (Windows).
- The Track-map dock reuses the shared racing-line CSV parser
  (`racing_line_loader`) instead of a private copy.
- Documentation reviewed end-to-end to match the current architecture;
  the user manual now lists every live-overlay module (added the
  speed-delta and pit-limiter entries).

### Removed

- Staged live-overlay modules that were never wired into the UI
  (mini-map, gap compass, TC/ABS slip LED).
