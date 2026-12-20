# Changelog

Notable changes to LFS Race Engineer. This project follows semantic
versioning; dates are UTC.

## [Unreleased]

Found and measured in the first sessions against a running LFS (0.8D).

### Added

- **Pages that answer a question.** The first six tabs of Studio each
  ask what a driver asks of his laps and answer it with them. *Summary*
  (where do I gain and lose time, and why?) lists the lap corner by
  corner against the reference lap: speed in, lowest and out, where the
  brake went on and the throttle was floored again, seconds past the
  limit, and the time each corner cost or gave, in a column that adds up
  to the difference between the two laps; a click on a corner shows it
  on the graphs and on the map. Then *Tyres*
  (are the tyres working inside their grip?), *Handling balance* (does
  the car understeer or oversteer, and where?), *Brakes* (do I brake
  late, hard and without locking?), *Suspension* (does it work inside
  its travel?) and *Engine* (do I use the engine and the gearbox well?).
  A page opens with a row of figures of the lap (top speed, share of the
  lap at full throttle, seconds with a wheel locked, spinning or
  sliding by axle, balance in the corners, travel used…), each with the
  figure of the reference lap under it; then the delta to the reference
  lap, once; then the graphs, each with one line on how to read it. The
  four wheels of a quantity are four graphs placed like the wheels of
  the car, on one scale, and the corners of the track are shaded and
  numbered on every graph. The tab where the charts are arranged by hand
  is still there, after them, as *Workbook* (it was *Telemetry*).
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
  second box lets the network in. The page only shows: it reads no input
  but the address asked for, serves no file and sends nothing to LFS.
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
- **One set-up to work from: the Set-up tab.** After the pages that
  answer a question, one that asks what to change in the set-up. The
  driver gives it the set-up file the laps were driven with (chosen in a
  dialog or dropped on the page) and gets back one set-up as a new file:
  the one given, with what the laps show going wrong put right. It is
  meant as a stable base, one set-up for every corner and straight of
  the lap, to take further from there; there is no aim to choose. The
  laps are read for symptoms (a brake pedal used as a switch, an axle
  that locks before the other, front tyres steered past their grip,
  understeer or oversteer in the corners, a driven wheel that spins
  alone, an engine on its limiter or short of revs in top gear), those
  most of the laps show are kept, and each becomes one change of the LFS
  garage, what unsettles the car most first, with the figures it was
  read from, what it should give, what it costs and where the setting
  is. Symptoms that come from the inputs (a gamepad is all or nothing)
  are marked as such. A change can be unticked to leave it out. The
  application reads nothing from the game and writes nothing to it: the
  proposed set-up is offered in a folder of its own (`setups`, beside
  the captures) and the file given is never written over. The fixed
  reference lap, starts from the grid and out-laps are not counted.
  Nothing is written for one car or one track: a symptom is a share of
  the part of the lap it belongs to (locked wheels against the time on
  the brakes, sliding against the time in the corners, wheelspin against
  the time on the throttle), so a short lap and a long one are read
  alike, and what depends on the car (the steering lock, the
  differential of each axle) comes from the set-up file. The gearbox is
  judged from the physics LFS reports: the power curve of the engine is
  gathered from the laps (the most torque it can give at its revs, sent
  with every sample), the overall ratio of each gear is measured, and
  the page says how much of the engine's peak power the gears keep on
  tap at full throttle and the power the engine has in top gear at the
  top speed of the lap. The gears are moved one by one for the most
  power on tap, with the engine at its power at the end of the longest
  straight (the most top speed it can give) and no more gear changes a
  lap than before. New modules `telemetry.setup_file` (reads and writes
  `.set` files), `telemetry.gearing` and `telemetry.setup_advice`.
- **The set-up is worked out in three calibrations.** A change of the
  set-up moves what the next one is read from, so the Set-up tab no
  longer proposes everything at once. The work is done in the order of
  the set-up guides of the LFS manual and of race engineering practice,
  and the driver takes part in it: each calibration is read from a stint
  of five flying laps driven with the set-up of the one before. First
  the base (brake strength, brake balance, steering lock, gear ratios:
  what every other reading depends on), then the handling balance (the
  anti-roll bars), then the final trim (the differential, and everything
  again with all the changes in). The page marks the calibration it is
  at and says what it is waiting for; what the laps show that belongs to
  a later calibration is listed and left for it; a calibration with
  nothing to change is gone past on the same laps. The set-up of each
  calibration is saved as `_RE1`, `_RE2`, `_RE3` and becomes the file
  given. The application knows the set-ups it saved by their content, so
  it tells the laps recorded before a set-up was saved from the stint
  driven with it, and says how that stint compares with the one the
  set-up was read from. It also points out laps whose gears are not
  spaced like those of the file given: they were driven with another
  set-up. `setup_advice.calibrate` is the reading by calibration, and
  `gearing.same_gearbox` the check of the gears.
- **The brakes are sized against the tyres of LFS.** New module
  `telemetry.braking`. From the braking in a straight line it draws the
  curve of the tyres of each axle as LFS reports it (braking force over
  load by slip ratio): where it peaks, how much it is there, what a
  locked wheel gives; and it says where each axle works on its curve,
  hard in a straight line and on the way into the corner, and what a
  braking tyre still gives sideways. Three things measured in the laps
  turned out to be straight lines in LFS: the load that moves forward
  with the deceleration, the force each brake makes for the pedal, and
  how the two add up to the brake strength and split by the brake
  balance of the set-up. With them and the two peaks, `size_brakes`
  gives the deceleration with the pedal at its end (within 1.5 % of the
  measured one in four runs of an XFG at Blackwood) and the brake balance
  and strength that put each axle at its peak there, the rear one a
  little under so that the front gets there first. The Set-up tab
  proposes them in its first calibration, in place of fixed steps, and
  says the deceleration the car has and the one its tyres would give.
  In that car, four runs with different brakes all pointed to the same
  sizing: about 84 % to the front and 735 Nm, against the 72 % and
  604 Nm of the set-up they started from, for about 30 % more
  deceleration with the pedal at its end. The LFS AI does not show it in
  its lap time: it brakes five metres earlier when the balance moves
  forward and never takes the pedal to its end, so that figure is the
  car's, not a lap time. The sizing follows the pedal of the driver,
  read from the laps: fed in, the brakes are sized for the peak of the
  tyres; held at its end (a gamepad, a keyboard), for what the tyres
  still give once past their peak, so that a wheel that slips comes back
  instead of locking. Measured with a driver on a gamepad, same car, the
  pedal stamped to its end from 180 km/h: brakes sized for the peak
  (85 %, 750 Nm) kept the front tyres at their peak for 0.2 s and then
  locked them, 0.75 to 0.97 g; the brakes of the set-up gave 0.91 g with
  the rear wheels sliding; brakes sized for what is left past the peak
  (83 %, 620 Nm) gave 0.94 to 0.96 g in five stops with no wheel locked.
  Those stops also showed the front tyre past its peak, where the AI
  never takes it: 1.15 to 1.19 of its load at 9 % of slip, about 1.03
  from 25 to 65 %, 0.82 locked. The speed used is the one over the
  ground: the speedometer of a front-wheel-drive car reads nothing when
  its front wheels lock. The Set-up tab draws all of it under its
  entries (`widgets/braking_panel.py`): a chart for each axle with the
  curve of its tyres, where it peaks, what the pedal at its end asks of
  them now and what it would ask with the brakes sized, a bar of where
  the axle spends the hard braking, and the figures of the sizing.
  A locked wheel counts by the share of the load of its axle it carries,
  not by the time alone: the inside wheel of a car that brakes while it
  turns stops at a touch of the pedal and takes nothing from the
  braking. In an XFR at Blackwood the rear wheels were locked 2.9 s a
  lap, all of it turning, with about 7 % of their load at rest on them;
  read as "the rear locks first", it moved the brake balance forward
  three calibrations in a row (82 to 88 %), and the last two, which
  changed nothing else, cost the AI 0.02 s a lap each. Counted by load
  it is 0.15 s of the axle, and the balance stays. An FBM whose inside
  front wheel did the same (0.7 s, 0.2 s by load) no longer gets its
  balance moved against what the sizing says.
- **The brake balance is the split that evens the axles.**
  `telemetry.braking.grip_by_load` reads from the laps how much the tyres
  of an axle hold for the load on each wheel: in LFS a lightly loaded
  tyre holds more for its load (a wheel at a quarter of its load at rest
  gave 10 to 20 % more force over load than a heavily loaded one, in
  four cars). `balance_brakes` works out with it the split of the
  braking force that leaves both axles as near their limit in the hard
  braking in a straight line, each wheel taken with the load it carries
  there. The Set-up tab moves the brake balance to that split in its
  first calibration, in place of the one worked out from the peaks of
  the tyre curves, which needed laps that took the tyres past their peak
  (the LFS AI never does in front). Measured with the LFS AI at
  Blackwood: the split comes out within a point from one run to the next
  and whatever the balance the laps were driven with, and from every
  balance tried the tab proposes the same one in a single step (FBM: 61
  or 62 % from 58, 64 and 70; XFG: 77 or 78 % from 64, 68 and 72; XFR:
  75 or 76 % from 70, 82 and 86), where the tyres of the two axles were
  seen to slip alike. An axle past its grip makes what its tyres give,
  not what its brake asks (an XFG with its rear tyres past their grip
  made the same 75 % of the force in front with a balance of 64 as with
  one of 72): when an axle spends a quarter of the hard braking past its
  grip, the balance of the set-up is taken for what the brakes ask. The
  balance is moved to the rear only when the car is slowed with at least
  half of what its tyres hold: the even split of gentle braking is
  further back than the one of the limit. That even balance is the one
  for a race and for a base. The AI laps a little faster with 3 to 4
  points more to the rear (FBM 0.03 s, XFG 0.09 s, XFR 0.11 s a lap),
  its rear tyres past their grip for up to half of the hard braking: it
  feeds the pedal by the front tyres alone. The braking panel says so as
  what a qualifying lap can take, with how long each axle is past its
  grip in the laps given.
- **The limit of the engine is where it is seen cutting.** The gearbox
  reading took the highest revs of the laps for the limit of the engine
  and counted no power in the last 1.5 % under it. A driver who changes
  up without touching the limiter never shows the limit, and a top gear
  that reaches those revs at the end of the straight looked spent: in an
  FBM at Blackwood the page proposed gears that gained nothing. The
  limit is now taken as such only when, flat out at the top of the revs,
  less of the power of the curve reaches the tyres than just below;
  otherwise the engine is counted on all the way to the highest revs it
  turned, and no room is asked for above the top speed.
- **Camber, from how the tyres stand on the road.** New module
  `telemetry.cornering`: the lean of the loaded tyre of each axle in the
  hard cornering of a lap, from the lean of every wheel that LFS
  reports. A tyre that leans outwards under load works on its outer
  edge; the Set-up tab says by how many degrees and moves the camber of
  that axle as much towards negative, both wheels alike, as far as the
  set-up file goes (`setup_file.with_values` writes it). It is part of
  the first calibration. What it is worth was measured, with the LFS AI
  in an XFG at Blackwood, no wind, the front camber moved alone:

  | Front camber | Loaded tyre leans out | A lap |
  | --- | --- | --- |
  | -4.5 | 1.0 | -0.092 s |
  | -3.8 | 1.7 | -0.039 s |
  | -3.2 (the set-up) | 2.3 | |
  | -2.6 | 2.9 | +0.051 s |
  | -2.0 | 3.5 | +0.161 s |

  The lean follows the camber degree for degree, every degree is a
  tenth of a second and 0.65 % of lateral grip, and the deceleration
  under braking is the same in all five (0.914 to 0.915 g). The two
  control runs of that sweep were equal to the thousandth. A second
  sweep, an FBM on slicks, says where the best is and whose tyres to
  give it to:

  | FBM | Loaded tyre leans out | A lap |
  | --- | --- | --- |
  | front camber +1.0 (the set-up) | 0.9 | |
  | front camber +0.1 | 0.0 | -0.096 s |
  | front camber -0.9 | -1.1 | +0.355 s |
  | front camber -1.9 | -2.3 | +1.247 s |
  | rear camber -0.2 (the set-up) | 1.0 | |
  | rear camber -1.2 | 0.0 | +0.064 s |
  | rear camber -2.2 | -1.0 | +0.162 s |

  Upright under load is the best that was found, and past it is much
  worse than short of it. And grip given to the axle that is not the
  one limiting the car does not make it faster: that car understeers a
  little, and its rear tyres brought upright showed more grip and a
  slower lap. So the camber of an axle is moved only when that axle is
  the one that works harder in the corners, read from the slip angles.
- **A test bench for the set-up work** (`tools/test_bench.py`, a
  developer's tool, not part of the application). The LFS AI, always at
  its highest level, is the test driver: `sweep` measures what one value
  of the set-up is worth, and `develop` takes the AI through the
  calibrations of the application as a real driver would be, a stint
  each. Every run is compared, lap by lap, with two control runs of the
  set-up the work started from; of each run only the lap from the grid
  is left out.
  Every run is driven without wind, and refused if LFS did not take the
  wind off: LFS gives each session a wind of its own, which was measured
  to move the same car with the same set-up by 8 km/h at the end of a
  straight and by two to three tenths of a second a lap.
  A sweep can move any setting of the garage the set-up file holds:
  `telemetry.setup_file.with_values` now also writes the wings and, on
  each axle, the ride height, the spring, the dampers, the toe, the tyre
  type and pressures and the coast locking and preload of the
  differential, next to the settings the Set-up tab proposes. The tab
  itself proposes nothing new with them yet: each one waits for its rule
  to be measured. `--race-laps` tells LFS a race longer than the laps
  captured: the AI takes the fuel of the race it is told (its laps and
  about two more), which is how a car is measured with a full tank.
  The set-ups of a sweep go to LFS under names it takes: LFS has no
  set-up name longer than 15 characters, so a variant whose tag would
  not fit (several values moved together) is named by its number.
  A ride height under zero is written too: LFS saves the one of some
  cars that way (an XFG lowered in the garage, -0.081 m), and
  `with_values` refused it.
- **A reference lap you fix.** Right-click a lap in the Captures panel,
  *Use as the reference lap*: from then on that lap goes in front of
  whatever is selected of the same car and track, selected or not, and
  the delta, the figures of the question pages, the graphs and the map
  are measured against it. One per car and track, remembered, marked
  with a star in the list and in the header of the pages. Until one is
  fixed the reference is, as before, the first lap of the selection.
- **The track map is a line painted by one datum.** *Colour by* paints
  one lap by the time it gains or loses against the reference lap, by
  its speed, by throttle and brake or by the state of the tyres, with a
  legend of the colours; the other selected laps are thin lines under
  it. The corners are numbered from the finish line, the finish and the
  sector lines are marked on the track, and the edges of the road are
  drawn from the track files of your LFS folder. A *Layers* menu
  switches the aerial picture, the edges, the numbers, the marks, the
  reference line and the AI line, and remembers the choice; a layer
  that cannot be drawn says why.
- **The capture bar.** Under the menus, visible from every tab: one
  button starts and stops a capture, and a light tells whether LFS is
  running (grey when it is not), whether InSim is open (amber, with the
  command to type) and, once connected (green), the version, the track,
  the car and whether the view is an outside one, from which LFS sends
  no telemetry. It is red while a capture records, with the laps and the
  samples written.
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
- **InSim at every start.** *Tools → Configure LFS…* has a box, *Open
  InSim every time LFS starts*: it adds `/insim 29999` to
  the script LFS runs when it starts (`data\script\autoexec.lfs`, copied
  first to `autoexec.lfs.bak`), in place of typing it in every session.
  Also `python -m lfs_telemetry.lfs_config --insim-autostart`.
- Two channels per wheel in Studio, next to the lock-up one: **Wheelspin**
  and **Sliding**. A tyre past its limit is told apart by the way it went
  past it: the wheel turns slower than the road (brake), faster (throttle)
  or moves sideways (steering, speed).

### Changed

- **The graphs of the Telemetry tab read like a dashboard, not like a
  file.** Every channel is drawn in the unit a driver reads (km/h,
  degrees, per cent, g, kN, mm, °C) whatever unit the file stores, and
  named by its name, never by its column. Every axis has a rule: a pedal
  runs from 0 to 100 %, an acceleration is centred on zero, a speed
  starts at zero, and the range comes from the bulk of the lap, so one
  instant of wheelspin no longer flattens the slip graph. The four
  wheels of a quantity share one scale in every graph and keep one
  colour each (FL, FR, RL, RR). The legend of a shared row is a line
  above the plot instead of a box on top of the data. A yes/no channel
  is a strip with a lane per lap, filled where it is on. The exports
  keep the stored units.
- **The overlay is one family.** In each of its fifteen windows the
  value is the biggest thing, digits no longer move sideways, and a
  colour means the same everywhere (green good, yellow caution, orange
  past the limit, red bad, blue only the blue flag). Values are written
  as a driver reads them: speed in whole km/h, the delta with one
  decimal and always a sign, gaps with one decimal, fuel without
  decimals above 10 %, revs in hundreds, g with one decimal. Opacity
  fades the background only, so the numbers stay readable over a bright
  sky; "no data" looks the same in every window; a window ticked for the
  first time appears at a place of its own around the edges of the
  screen, and cannot be dragged too small to read.
- **Radar**: every car is drawn at the size of a car and turned the way
  it points; the dial closes in to a half and a third of its range as a
  car comes near; a bar on one side says a car is in that lane, level
  with where it is along yours, yellow when it is about to draw
  alongside and red while it overlaps; the cars just ahead and behind in
  the standings have a white outline and, beyond the edge, an arrow with
  their distance.
- **Grip panel**: the three warnings of each tyre are boxes beside it
  with their word (LOCK, SPIN, SLIDE), as tall as the tyre, instead of
  three small letters in a corner.
- Overlay, also: the delta bars write their scale and mark a value
  beyond it; the RPM bar is coloured by position with a mark every
  1000 rpm (at idle it no longer ends in red); the pit limiter window no
  longer shows the speed over the pit limit in red out on the track; the
  session window has a leaderboard in columns with headings and your row
  in bold; the G-meter names its rings. The Overlay tab lists the modules
  in three groups (Timing, Car, Race) with a line on what each shows.
  The race panel uses the same figures and colours.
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
- The **Channels** panel is on screen only while the Workbook tab is,
  the one tab that uses it: the pages that answer a question, the map
  and the tables get its width. The **Race dashboard** panel is no
  longer in the window: the overlay shows the same data over the game,
  and the Observer tab took its place.
- **Exports that explain themselves.** A CSV exported from the Telemetry
  tab starts with a description (`#` lines): what the table holds, car
  and track, every lap with its time and which is the reference, the
  x-axis and the stretch, and each column with its meaning, its sign and
  the column of the capture it comes from. The table is in the units
  shown, each column named by its name and unit (`Speed [km/h]`), with
  sensible digits. A picture carries a heading with the same facts and
  the laps with their colour, line style and time, also stored in the
  file as its description. New, on the arrow of the buttons: the whole
  worksheet as one picture, and a table with one row every 5 m of the
  lap (position, lap clock, delta to the reference lap, mean of each
  channel) for the active graph or for every graph of the worksheet:
  some 660 rows for a lap of Blackwood instead of 11 000, the table to
  hand to an assistant that helps with the set-up.
- **The delta to the reference lap is shown once**, in a strip above the
  worksheets that follows their zoom and their cursor, instead of taking
  half of every graph.
- The G-G diagram is in g, square, with circles at 0.5 g, 1 g and 1.5 g.
  Bars are in the unit shown and on the scale of their channels. In the
  templates, *Wheel lock indicator* shows the lock-up of each wheel as
  strips (it drew the slip ratio again), *Brake bias + Pedal* is in per
  cent on one axis, and *Camber to the road* replaces *Ride height*,
  which repeated the suspension travel.
- **The Capture tab is gone.** Its fields are in *Tools → Capture
  settings…* (also the *Settings…* button of the bar) and are now
  remembered from one start to the next; its log is the *Capture log*
  panel, hidden until asked for in the *View* menu. The saved window
  layout is reset once.
- **Fuel laps remaining**, in the overlay and in the race dashboard, shows
  in a race over a number of laps how many laps of fuel are left over at
  the flag, or missing, and its colour goes by that. It used to turn
  yellow with two laps of fuel and red with one, also in a race of three
  laps started with the fuel for three.
- The grip panel of the overlay is rebuilt on what LFS says of each tyre:
  the share of its contact patch that slides. Measured on real laps, that
  share reaches 1 exactly where the tyre gives all it has (8 to 10 degrees
  of slip angle, 7 % of slip under braking). The number is the grip in
  hand; green, yellow near the limit, orange past it and red far past it
  (three times the slip of the tyre's best grip); and three lights say
  how: locked, wheelspin, sliding. The colour is of the instant, the
  lights stay on for a moment. Before, the "sliding" light came on at
  5.7 degrees, ordinary cornering: it was lit for 27 % of a lap in which
  no wheel ever slid, and with the front wheels sliding at 31 degrees the
  panel was red less than half of the time.
- The capture reports to the overlay what each tyre did between two
  snapshots. The overlay sees one sample in ten: in a real lap, 24 of 94
  wheelspins and 2 of 17 lock-ups were shorter than that and never shown.
- **Lockup** in Studio is the same event as the lock-up light of the
  overlay. It was `brake > 0.1 and slip ratio < -0.3`; a wheel dragged by
  the engine, or one that slides at 15 % of slip, was not counted.

### Fixed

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
