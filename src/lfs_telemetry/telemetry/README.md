# `lfs_telemetry.telemetry`: reading LFS and analysing laps

This package receives what Live for Speed sends, writes it to capture
files and turns a capture into laps you can analyse. It depends on numpy
and pandas only (scipy is loaded when a lap is placed on a known track):
no Qt, no window. Studio, the command line, the scripts and your own
notebook all use it the same way.

Every example on this page runs from the root of the repository, on the
two sample laps in `assets/`, and is run by the tests
(`tests/test_docs.py`). The one that needs a running LFS is marked.

## 1. Conventions

They are the ones of LFS, kept as received. Getting them wrong is the
usual source of plausible but wrong numbers.

- **World axes.** `pos_*`, `vel_*`, `accel_*` and `ang_vel_*` are in the
  axes of the map: X east, Y north, Z up. `accel_x` does not follow the
  car.
- **Heading** is anticlockwise seen from above and zero when the car
  points along +Y.
- **Car axes** are computed: `accel_long_mps2` and `vel_long_mps` are
  positive forwards, `accel_lat_mps2` and `vel_lat_mps` positive to the
  car's right. `frames.world_to_car` is the one place that rotates.
- **Wheels** come in the order RL, RR, FL, FR. The wheel forces LFS
  sends (`wheel_*_x_force_n`, `wheel_*_y_force_n`) are in car axes; the
  derived `wheel_*_tyre_long_force_n` and `wheel_*_tyre_lat_force_n` are
  along and across each tyre.
- **Speed.** `speed_ms` is the speedometer (from wheel rotation);
  `ground_speed_ms` is the true speed.
- **Position on the lap** is `indexed_distance_m`, the track's own ruler
  measured from the finish line. `current_lap_dist_m` is the distance
  driven, which LFS leaves at 0 during the first lap of a race.
- **Lateral offsets** on the track are positive to the right.

```python
import math

from lfs_telemetry.telemetry.frames import world_to_car

# A car pointing along +X (heading -90 degrees) that accelerates along +X
# is accelerating forwards.
longitudinal, lateral = world_to_car(5.0, 0.0, -math.pi / 2)
print(round(float(longitudinal), 3), round(float(lateral), 3))  # 5.0 0.0
```

## 2. Modules

| Module | What it holds |
| --- | --- |
| `live` | `LiveTelemetry`: the UDP listeners and the InSim client joined into one stream of `TelemetrySample` |
| `protocol/` | the packets of OutSim, OutGauge and InSim (`packets`, `packets_outsim`) and the InSim client with the race state (`insim`: `InSimClient`, `RaceContext`); the shots of the director that hold the free view of LFS (`follow_shot`, `track_shot`) |
| `replay` | the CSV format: `write_csv_replay`, `read_csv_replay`, `read_csv_dataframe`, `SCHEMA_VERSION`, `SCHEMA_COLUMNS` |
| `csv_meta` | the two comment lines on top of a capture: schema and `# meta` |
| `lap_slicer`, `lap_files` | where a lap begins and ends (`LapTracker`), cutting a session into lap files (`reslice_csv`) |
| `lap_position` | the lap axis: where each sample is on the track ruler, and the finish crossings |
| `lap` | `LapTelemetry`: one capture file as a lap |
| `derived` | `enrich_dataframe`: the derived channels |
| `frames` | the rotations between world, car and tyre axes |
| `stint` | `StintTelemetry`: several laps as a run |
| `comparison` | `LapComparison`: two laps aligned on the track |
| `sectors` | sector times and the theoretical best |
| `lap_averages` | which laps count for a mean |
| `session_laps` | `SessionLaps`, `digest_lap`: the laps of the session under way, each reduced once to what the engineer's page of Observer lists and compares (a few channels every two metres, the figures of each corner, the stint figures); `rival_document`: the best lap of another car as a document of the same kind |
| `car_laps` | `CarLaps`: the best lap of every car of the session, as the places the live snapshot gives of it ten times a second; whole laps that LFS timed, put on the even beat LFS sends the places at |
| `damper_histogram` | the damper-speed histogram |
| `track_map` | `TrackMap`, `LapTrace`: the path of a lap, for maps and cursors; `line_paint`, `LinePaint`: a lap as a line painted by a datum (time gained, speed, pedals, tyres), and `paint_colours`: the colours of each of those scales; `TrackAxis`: the middle of the road, to place marks beside it (`outside`: where the number of a bend goes) |
| `corners` | `corners_of`, `track_corners`, `corner_at`: the corners of a track, numbered from the finish line (one list for the maps, the charts and the tables) |
| `channels`, `channel_interpretations`, `channel_catalogue` | channel registry, units, English labels and help, and rules for looking up translations |
| `i18n_es`, `i18n_fr`, `i18n_de`, `i18n_it`, `i18n_pt`, `i18n_ru`, `i18n_zh`, `i18n_tr` | channel catalogues for Spanish, French, German, Italian, Portuguese, Russian, Simplified Chinese and Turkish |
| `catalog` | listing the captures of a folder without reading them |
| `lap_folders` | the folders laps are kept in (circuit, car and stint), moving captures to them |
| `lap_cache` | the size-limited cache of enriched laps on disk |
| `observables`, `car_calibration`, `car_info_bin`, `calibrate` | car data from the built-in table, local copies of `CAR_info.bin`, the user's `cars.json` and calibration |
| `raf` | importing a lap from an LFS Replay Analyser File |
| `lap_summary`, `predict`, `fuel_tracker`, `node_delta`, `traffic`, `live_gaps`, `live_publisher` | what the live overlay is computed from: lap records, predicted lap, fuel range, delta to the best lap, the neighbours, the gaps in seconds, the JSON snapshot |
| `map_markers` | the colour of each car's arrow, shared by the maps and by every instrument of the overlay and Observer with cars on it |
| `map_pits` | independent open pit paths matched to the active layout and its finish node |
| `map_style` | road, timing and label colours, the colour scales, steps and widths of a lap painted by a datum, plus the default aerial picture opacity: shared by Analysis and Observer |
| `radar` | the cars around the observed one, the zoom and the lamp of each side, shared by the overlay and the engineer's view |
| `track_traffic` | the nearest cars along the track on each side of the observed driver, shared by the overlay and the engineer's view |
| `race_circle` | every car at its share of the lap, for a circle with the finish line at the top and the ends of the sectors marked, shared by the overlay and the engineer's view. It works out nothing about a stop |
| `line_share` | where the observed car is from the theoretical line and how much of this lap and of the last one it drove on it, shared by the overlay and the engineer's view |
| `lap_pace` | the last whole laps of the observed car and of the two it races, with their trend, as a picture in a box of 1 by 1 for the overlay and the engineer's view |
| `tyre_laps` | `TyreLaps`: what the capture keeps of the tyres of the observed car over each of its last whole laps, the grip each kept in hand and the air inside it in each sector |
| `tyre_trend` | those laps as two pictures in the format of the pace: the grip in hand of each tyre with the mean of the four and its trend, for the overlay and the engineer's view, and the air of each tyre sector by sector, for the engineer's view |
| `car_now` | the observed car right now, a hundred times a second, in a few bytes of memory that the capture and Studio share |
| `clocks` | when something happened on our clock, worked out from the even clock of LFS |
| `car_alerts` | validates public driver events and decodes the observed car's dashboard lamps: the warnings for Observer, the pit limiter for Observer and the overlay |
| `observer_feed` | builds the Observer page data from live snapshots, including standings, position changes, gap trends, sector references, tyre events and fuel estimates. Also supplies the circuit outline for both maps |
| `observer_battles` | ranks sustained battles for the spectator camera and tracks each chasing driver's gap at shared timing points |
| `observer_events` | records confirmed public changes in the [Observer session log](#observer-session-log) |
| `observer_stop` | checks the local driver's completed stop and saves available estimates of range at pit exit and finish margin |
| `observer_timing` | steadies the live race gaps of Observer and the observed driver's time against the best lap to a tenth of a second, smooths the speed difference and keeps the official time difference of the last timing point. Holds trends and fuel strategy between timing points. Whether a gap grows or shrinks comes from the timing points that both drivers have crossed, and so does the gap when there is no live one |
| `timing_marks` | identifies the session record or pole and compares the last lap and current splits with each driver's best complete lap for Observer and the session overlay |
| `tyre_state` | what each tyre is doing (gripping, locked, spinning, sliding sideways) and the grip it has in hand: one definition for the overlay's grip panel, the engineer's view and the channels of Studio |
| `display` | how each channel is shown: the unit a driver reads (km/h, degrees, %, kN) and the rule of its axis (fixed range, centred on zero, from zero, one scale for the four wheels) |
| `export_table` | numbers for a table somebody else reads: a channel in the unit shown with the digits it deserves, a lap as one row every few metres (mean of a line, any of a flag, last of a gear) and the delta to the reference lap at each position |
| `lap_kpis` | a lap in a dozen numbers, in the units shown: top speed, shares of the lap at full throttle and on the brakes, peak g, seconds with a wheel locked, spinning or sliding (by axle), balance in the corners, suspension travel used, fuel burnt |
| `corner_report` | what a lap did in each corner (speed in, lowest and out, where the brake went on and the throttle was floored, seconds locked, spinning or sliding, balance, time through it) and the lap cut into zones, corners and the stretches between them, whose times add up to the lap: where the time went |
| `track/` | LFS track files and the track tables (see [section 11](#11-tracks)) |
| `plot_axes` | which channel goes on which axis in the viewer scripts |
| `dsp`, `heading`, `constants`, `session_naming`, `file_identity`, `finite` | small helpers |

`lfs_telemetry.telemetry` re-exports the names most code needs
(`LapTelemetry`, `StintTelemetry`, `LapComparison`, `read_csv_dataframe`
and so on; see its `__all__`). Everything else is imported from its
module.

## 3. A lap

`LapTelemetry.from_csv` reads a capture file. The derived channels are
computed the first time `enriched` is read.

```python
from lfs_telemetry.telemetry import LapTelemetry

lap = LapTelemetry.from_csv("assets/synthetic_BL1_FBM_lap01.csv")

raw = lap.raw  # the columns of the file, as LFS sent them
table = lap.enriched  # the same rows plus the derived channels
print(
    len(raw), "samples,", len(raw.columns), "columns,", len(table.columns), "with the derived ones"
)

facts = lap.facts  # what kind of file this is
print(facts.kind, facts.lap_index, facts.complete, facts.lap_time_s, facts.car, facts.track)

summary = lap.summary  # the facts plus fuel, top speed and peak g
print(round(summary["top_speed_kmh"], 1), "km/h,", round(summary["peak_lat_g"], 2), "g")

print(lap.car.mass_kg)  # the car data used for the derived channels
```

Position and time along the lap:

```python
from lfs_telemetry.telemetry import LapTelemetry

lap = LapTelemetry.from_csv("assets/synthetic_BL1_FBM_lap01.csv")

axis = lap.axis  # where each sample is on the track ruler
print(axis.available, round(float(axis.position_m[0]), 1), lap.track_length_m)

print(lap.time_s[:3])  # the lap clock: 0 at the finish line
print(lap.elapsed_s[:3])  # seconds since the first sample of the file

# A channel at given places of the track, and the time the car got there.
print(lap.resample("ground_speed_ms", [500.0, 1500.0, 2500.0]))
print(lap.progress.time_at([500.0, 1500.0, 2500.0]))
```

- `lap.axis.position_m` is negative before the first finish crossing of
  the file (the run from the grid) and above the track length after the
  next one.
- `lap.is_flying`, `lap.is_race_start` and `lap.facts.is_session` say
  whether a file should enter averages.
- `lap.is_basic_outsim` is true for a capture made with LFS's basic
  OutSim packet: it has no wheel channels and no position on the lap, so
  `lap.axis.available` is false and it can only be drawn by time.
- A column without a single value is not in `raw` or `enriched`: test
  `column in table.columns` before using one.

## 4. A stint

```python
from lfs_telemetry.telemetry import StintTelemetry

stint = StintTelemetry.from_csvs(
    ["assets/synthetic_BL1_FBM_lap01.csv", "assets/synthetic_BL1_FBM_lap02.csv"]
)

per_lap = stint.per_lap  # one row per lap, in the order they were driven
print(per_lap[["lap_index", "lap_time_s", "fuel_pct_used", "top_speed_kmh"]])

trends = stint.trends  # a dict of means and slopes over the stint
print(round(trends["lap_time_best_s"], 3), round(trends["pace_dropoff_s_per_lap"], 3))

print(stint.lap_indices, stint.clean_lap_indices)
print(stint.average_lap_time("stint"))  # also "clean", "total", "rolling"

best = stint.theoretical_best()  # the best of each sector, added up
print(round(best.theoretical_best_s, 3), best.n_sectors)
```

`StintTelemetry.from_dir(folder)` loads every `*lap*.csv` of a folder and
`StintTelemetry.from_laps(laps)` takes laps already loaded. `per_lap` and
`trends` are properties, not methods. `mark_lap_invalid(lap_index)` takes
a lap out of the averages.

## 5. Comparing two laps

```python
from lfs_telemetry.telemetry import LapComparison, LapTelemetry

reference = LapTelemetry.from_csv("assets/synthetic_BL1_FBM_lap01.csv")
other = LapTelemetry.from_csv("assets/synthetic_BL1_FBM_lap02.csv")

comparison = LapComparison.from_laps(reference, other, n_points=500)

position = comparison.distance_grid_m  # places on the track, in metres
delta = comparison.delta_time_s  # other minus reference at each place
print(len(position), round(comparison.total_delta_s, 3))

speeds = comparison.channel("speed_ms")  # columns "reference" and "candidate"
print(speeds.tail(3))
```

A positive delta means the second lap got to that place later. Both laps
are placed on the track ruler, so two files of the same lap cut at
different places compare to zero.

## 6. Sectors

```python
from lfs_telemetry.telemetry import (
    LapTelemetry,
    insim_split_distances_m,
    lap_sectors,
    sector_times_s,
)

lap = LapTelemetry.from_csv("assets/synthetic_BL1_FBM_lap01.csv")

splits = insim_split_distances_m(lap)  # where LFS took the splits; [] without InSim
sectors = lap_sectors(lap, boundaries_m=splits or None, n_equal=3)
for sector in sectors:
    print(sector.index, round(sector.start_d_m), round(sector.end_d_m), round(sector.time_s, 3))

print([round(t, 3) for t in sector_times_s(lap, n_equal=3)])
```

Without boundaries the lap is cut into `n_equal` parts of equal length.
`sectors.theoretical_best(laps)` builds the table of several laps and the
sum of the best sectors; `sectors.shared_split_distances_m(laps)` gives
the boundaries a set of laps agrees on.

## 7. The path of a lap

```python
from lfs_telemetry.telemetry import LapTelemetry, TrackMap

laps = [
    LapTelemetry.from_csv("assets/synthetic_BL1_FBM_lap01.csv"),
    LapTelemetry.from_csv("assets/synthetic_BL1_FBM_lap02.csv"),
]
track = TrackMap.from_laps(laps, n_points=500)  # the mean path of the laps
print(round(track.length_m), track.bounds())
print(track.xy_at_distance(750.0))  # where the car is 750 m into the lap
```

## 8. Capture files

A capture is a CSV file with a schema line, an optional `# meta` line
and one row per sample (see the docstrings of `replay` and `csv_meta`
for the columns and the keys). `replay.SCHEMA_COLUMNS` are the columns,
in order, and `replay.SCHEMA_HEADER` is the first line of the file.

```python
from pathlib import Path

from lfs_telemetry.telemetry import (
    SCHEMA_VERSION,
    detect_schema_version,
    read_csv_dataframe,
    read_csv_replay,
    reslice_csv,
    write_csv_replay,
)
from lfs_telemetry.telemetry.csv_meta import read_preamble

source = "assets/synthetic_BL1_FBM_lap01.csv"
print(detect_schema_version(source) == SCHEMA_VERSION)
print(read_preamble(source).meta["kind"])  # only the first lines are read

table = read_csv_dataframe(source)  # the file as a table, nothing derived
print(table.shape)

# The same file as samples, and two laps joined into a session file.
samples = list(read_csv_replay(source))
samples += list(read_csv_replay("assets/synthetic_BL1_FBM_lap02.csv"))
first = samples[0]
print(first.time_ms, first.outgauge.car, first.outsim2.wheels[0].vertical_load_n)

Path("out").mkdir(exist_ok=True)
rows = write_csv_replay(
    "out/session.csv", samples, meta={"kind": "session", "car": "FBM", "track": "BL1"}
)
print(rows, "rows written")

# Cut the session into lap files again, as the capture does.
for path, lap, rows in reslice_csv(Path("out/session.csv"), out_dir=Path("out/laps")):
    print(path.name, lap.lap_index, lap.complete, rows)
```

`write_csv_replay(path, samples, meta=...)` takes the path first. A file
written and read back gives the values LFS sent, at the precision it
sent them. `reslice_csv` writes complete laps only unless
`include_out_lap=True`.

Listing a folder without opening the files:

```python
from lfs_telemetry.telemetry import captures_to_dataframe, discover_captures

captures = discover_captures("assets")
for capture in captures:
    print(
        capture.path.name,
        capture.kind,
        capture.lap_index,
        capture.car,
        capture.track,
        capture.lap_time_s,
    )

print(captures_to_dataframe(captures)[["car", "track", "samples", "lap_time_s"]])
```

## 9. Channels

Every capture column and derived channel has an identifier and a unit
that stay the same across languages. The registry supplies localized
labels, groups, descriptions, interpretations and notes for drivers and
engineers. Studio uses them in its channel list, F1 guide and tooltips.

```python
from lfs_telemetry.telemetry import CHANNELS, channel_info, channels_by_group

info = channel_info("accel_lat_mps2")
print(info.label, "|", info.units, "|", info.group)
print(info.description)
print(info.localized(language="pt").description)

groups = channels_by_group()
print(sorted(groups))
print(len(CHANNELS), "channels;", len(groups["Tyre"]), "about the tyres")
```

When you add a column to the capture or to `derived.enrich_dataframe`,
register it in `channels.py` and check the English interpretation and
driver and engineer notes in `channel_interpretations.py`. Update
`i18n_es.py`, `i18n_fr.py`, `i18n_de.py`, `i18n_it.py`, `i18n_pt.py`,
`i18n_ru.py`, `i18n_zh.py` and `i18n_tr.py` in this package. The
[localization guide](../../../LOCALIZATION.md) lists the checks for all
nine languages.

## 10. Car data

The derived channels that need the car (load transfer, friction use)
read a `CarSpec`. The sources, applied one field at a time, are the
built-in table, a copy of `CAR_info.bin` in the user's `car_info`
folder, `cars.json` and the calibration stored in it. The main README
explains the precedence of these sources.

```python
from lfs_telemetry.telemetry import car_spec_for
from lfs_telemetry.telemetry.observables import resolve_car_spec

spec = car_spec_for("XFG")
print(spec.mass_kg, spec.driven, spec.weight_dist_front)

resolved = resolve_car_spec("XFG")  # the same values, with where each comes from
print(resolved.known, resolved.sources["mass_kg"])

print(resolve_car_spec("A1B2C3").known)  # a car nothing knows: generic values
```

`LapTelemetry.from_csv(path, car=...)` takes a `CarSpec` or a car code
when the one recorded in the file is not the one to use.

The estimators of `calibrate` work on the table `observe_window` makes
from samples:

```python
from lfs_telemetry.telemetry import (
    car_spec_for,
    estimate_mu_lat,
    estimate_mu_long,
    observe_window,
    read_csv_replay,
)

samples = list(read_csv_replay("assets/synthetic_BL1_FBM_lap01.csv"))
window = observe_window(samples, car_spec_for("FBM"))
print(round(estimate_mu_lat(window), 2), round(estimate_mu_long(window), 2))
```

`car_calibration.RestCalibrator` is what `lfs-telemetry calibrate` uses:
it is fed samples and returns a `CarCalibration` once the car has stood
still long enough; `car_calibration.CarSpecStore` reads and writes
`cars.json`.

## 11. Tracks

`track/` provides parsers for local copies of LFS track files and
the tables made from them.

| Module | What it does |
| --- | --- |
| `track.pth` | `.pth` path files: nodes, limits, the finish line (`parse_pth`, `compute_profile`) |
| `track.knw` | `.knw` files: the line the LFS AI drives with one car |
| `track.smx`, `track.geom3d` | `.smx` meshes: terrain, surface and banking along a path |
| `track.pin` | `.pin` files: the extent of an environment |
| `track.segments` | straights and bends (`segment_track`) |
| `track.racing_line` | track edges, the reference line and the target speed |
| `track.smooth_line` | the theoretical line of the maps: the smoothest one that keeps a whole car on the road (`smoothest_line`) |
| `track.projection` | projecting a position onto a path |
| `track.proximity` | locating cars from InSim nodes and world coordinates, then measuring signed distances along the path across the finish line |
| `track.loader` | the track tables `<TRACK>_racing.csv`: `load_track_geometry`, `cached_track_geometry`, `build_racing_table` |
| `track.table_cache` | what is worked out from a table and drawn many times a second, kept while the table is the same (`per_table`) |
| `track.overlay` | where the picture of an environment lies on the map |

The tables are package data (`lfs_telemetry/data/racing_lines`), so the
track channels of a lap need no LFS install:

```python
from lfs_telemetry.telemetry.track.loader import cached_track_geometry

blackwood = cached_track_geometry("BL1")
print(blackwood.num_nodes, round(blackwood.lap_length_m, 1))

# Where a position is on the track: distance from the line, offset (+ right), radius...
found = blackwood.lookup([blackwood.xy[10, 0]], [blackwood.xy[10, 1]])
print(
    round(float(found["track_s_m"][0]), 1),
    float(found["track_offset_m"][0]),
    found["segment_kind"][0],
)
```

A table in `racing_lines` in the user data folder takes precedence over
the bundled one of the same name. Developers can generate tables from
copies of track files with `scripts/racing_line_view.py`. The adjacent
`_manifest.json` records the parameters used, and `_racing_summary.csv`
has one row per variant: it is for whoever generates the tables, the
application does not read it. Pass `--lfs-version 0.8D`
to record the source version if known. Otherwise the version stays
unknown. The target speed is an upper bound based on tyre grip alone.

For 95 bundled layouts, `track.loader.TrackGeometry.drive_edges()`
projects both signed drive limits along the local normal at each node. The reference
path can be off centre, so a single width split into equal halves
would shift the road. Analysis and Observer use the two edges to draw
the surface. The limits describe the driving corridor. They do not
give exact kerb positions or collision boundaries.

The overlay and Observer use `map_markers.map_splits` to match InSim
`split_nodes` to the full table's `pth_node` column in lap order,
including on reversed layouts. Missing or incompatible nodes leave
the intermediate gates blank. The finish is separate. Observer sends
the split positions and normals with the session so a change of timing
points on the same layout needs no new outline. When edges are present,
each gate spans the road at that node.

Studio looks for optional layers under `user_dirs.data_dir()`. In
Analysis a matching `<TRACK>.pth` in `smx` takes priority over the
table's road edges. Environmental meshes in the same folder add
terrain. The map projects recorded laps. Its theoretical line, also on
the overlay and in Observer, comes from the two edges of the road
(`track.loader.TrackGeometry.theoretical_line()`). It ignores
car-specific lines in track tables and files in the legacy `knw`
directory. The track tools can still parse these files independently.
Studio reads no data from the game installation.

## 12. Live capture

`LiveTelemetry` binds the two UDP ports, connects InSim when a host is
given and yields a `TelemetrySample` for each matched pair. The partner
for an OutSim packet is the latest OutGauge packet at or before its
game timestamp, less than one OutGauge period old. Each OutGauge packet
is used once. Offsets between the two streams are therefore valid.
OutGauge alone cannot produce a complete sample.

This example needs LFS running
and set up as the main README describes, so the tests only check that it
compiles and that the names it uses exist.

<!-- needs-lfs -->
```python
import asyncio

from lfs_telemetry.telemetry import LiveTelemetry, write_csv_replay


async def record(seconds: float) -> None:
    samples = []
    async with LiveTelemetry(insim_host="127.0.0.1") as live:
        async for sample in live.samples():
            samples.append(sample)
            if (sample.time_ms - samples[0].time_ms) / 1000.0 >= seconds:
                break
    rows = write_csv_replay("ten_seconds.csv", samples)
    print(rows, "rows written")


asyncio.run(record(10.0))
```

- `sample.outsim2` is the extended OutSim packet (wheels, inputs, lap
  distance), `sample.outgauge` the dashboard and `sample.outsim` the
  basic packet. `sample.context` is the race state at that sample;
  `sample.race_context` is the live InSim state, which keeps changing.
- The listeners bind to `127.0.0.1` unless `bind_host` says otherwise or
  `insim_host` names another machine.
- `outsim_opts` must be the `OutSim Opts` of LFS's `cfg.txt` (`0x1FF` by
  default); packets of another size are counted and reported.
- InSim reconnects by itself when LFS is restarted. An LFS that speaks
  another InSim version than 10 is refused.

For anything longer than an experiment use the capture itself
(`lfs_telemetry.capture.CaptureSession`, or the `lfs-telemetry capture`
command): it writes to disk as the samples arrive, cuts the laps and
publishes the live snapshot.

The helpers the capture builds its live data with are plain objects you
can feed by hand:

```python
from lfs_telemetry.telemetry.fuel_tracker import FuelTracker
from lfs_telemetry.telemetry.predict import SplitPredictor

fuel = FuelTracker()
for fuel_pct_at_the_line in (50.0, 48.8, 47.5):
    fuel.observe_lap(fuel_pct_at_the_line)
print(fuel.avg_burn_pct_per_lap, fuel.laps_remaining(47.5))

predictor = SplitPredictor(n_splits=2)
predictor.observe_split(1, 30_000)
predictor.observe_split(2, 65_000)
predictor.observe_lap(90_000)
predictor.reset_lap()
predictor.observe_split(1, 29_500)
print(predictor.spb_ms(), predictor.predicted_lap_ms(elapsed_ms=40_000))
```

### Live snapshot fields

`lfs_telemetry.capture.live_feed.LiveFeed` tracks samples and lap crossings.
`live_publisher.build_snapshot` combines those values with InSim data in
`live.json`. These fields leave the lap CSV schema unchanged. Readers
accept older snapshots that omit them.

Observer publishes driver inputs only in *Race engineer* for the verified
local driver. In *Spectator*, `observer_state(..., public_only=True)`
omits private telemetry. Studio can identify the confirmed camera car
in `session["on_air"]` for the video caption. Any pedal display in that
picture comes from LFS.

| Field | Meaning |
| --- | --- |
| `session_generation` | InSim session counter. A reconnect or race restart breaks comparisons with earlier readings. Observer exposes this as `session["epoch"]`. |
| `view_local_driver` | True when InSim confirms the viewed car belongs to the local human driver and has a fresh position in the session. A camera target alone cannot enable Observer's engineer mode. After a driver swap, a new player report must confirm ownership. Missing or false means unverified. |
| `view_last_stop` | Verified local driver's most recent completed stop or null. `IS_PSF` supplies `plid` and `stop_time_ms`. A matching `IS_PIT` adds `laps_done`, `num_stops`, `work`, `tyres` and `fuel_add`. Missing work details stay unknown. |
| `view_car_id` | The verified local driver's car from the `CName` field of `IS_NPL`, either a stock code (e.g. `XFG`) or a six-digit hexadecimal mod ID (e.g. `012abc`). Null when the car or its owner is unknown. Studio matches a profile export by exact ID. For mods the filename must include the complete ID, e.g. `012ABC_CAR_info.bin`. The user must confirm the exported litres as tank capacity before Observer uses them. |
| `view_throttle`, `view_brake`, `view_clutch` | OutGauge pedal fractions from 0 (released) to 1 (fully pressed). Race engineer shows percentages for the verified local driver. A missing, stale or mismatched reading is null. |
| `view_pose` | Where the observed car is and how it moves according to OutSim: place, heading, speed along each axis and turn. Null unless all of it is known. |
| `cars_age_s` | How old the places of the cars were when the snapshot was made, in seconds of the race. InSim gives them on a clock of its own. |
| `game_pace` | How fast the race goes: 1 like the clock, 0 in a pause and the speed of a replay. |
| `view_steer_deg` | Extended OutSim `input_steer` converted to degrees at the road wheels, positive left and negative right. The angle of the physical steering wheel is unknown. Basic OutSim leaves this null while the pedals remain available. |
| `standings[].grid_pos` | Starting position in a race. LFS numbers the cars about a second after placing them on the grid, so it is read once the whole field has a place and before any car moves off. Joining a race in progress leaves this unknown. |
| `standings[].entry_id` | Positive integer identifying a car entry for this session. It survives a driver handover and changes on PLID reuse. Observer keeps the selected card (A–D), map tracking and the halo with this entry. |
| `standings[].handover.count` | Present after a confirmed `IS_TOC`. Counts handovers observed for this entry. The latest one supplies the outgoing name in `previous`, optional colours in `previous_runs` and `lap` when known. |
| `standings[].checkpoint` | Latest valid race crossing as `[lap, split, elapsed_ms]`. Split zero means the finish of the numbered lap. Elapsed time is measured from the race start. |
| `standings[].heading_rad` | Absolute nose direction in radians anticlockwise from north. The radar uses relative degrees in `cars[].h`. |
| `standings[].x`, `standings[].y` | World coordinates in metres. A lagging or stale car keeps its classification row but loses its live coordinates. Race gaps and intervals need valid track positions for both cars. |
| `standings[].vx`, `standings[].vy`, `standings[].w` | How the car moves, in metres per second along each axis of the world, and how fast it turns, in radians per second anticlockwise. A view carries the car on with them between two snapshots. `cars[]` has them too, relative to the observed car and with the turn in degrees. |
| `standings[].speed_kmh` | Each car's InSim speed in km/h, rounded to one decimal. Fresh off-path reports still carry speed, including in the pits. Stale or lagged updates have no speed. Independent of `view_speed_kmh` from local telemetry. |
| `standings[].pace_3_ms` | Optional InSim mean in milliseconds for the driver's last three consecutive complete timed laps. The first `IS_LAP` after connecting or an interruption establishes the starting point. Pit visits, driver changes and gaps in timing break the sequence. |
| `standings[].recent_laps` | The last whole laps as `[number, ms]`, without those that went through the pits. For **Pace**. |
| `standings[].is_ai` | Whether the driver is an AI player. Unknown until the car has a player record. |
| `standings[].penalty` | Current InSim penalty code. A cleared penalty is zero. |
| `standings[].events` | Optional InSim notices. The highest closing speed in the last five seconds takes priority. `incident` identifies car contact, an object or a wall. Only `IS_CON` and `IS_OBH` supply `closing_kmh`. `repair` and `zones` reflect work in a stop. A matching `IS_PSF` keeps the completed stop visible for six seconds. |
| `standings[].off_path`, `standings[].retired` | Current InSim position flags. Neither is a track limits penalty count. |
| `view_show_lights` | OutGauge ShowLights mask for the observed car. Zero means no lights, null means no usable sample. Missing in older captures. |
| `standings[].laps_vs_view` | Signed whole laps relative to the viewed car. Positive means ahead. Divide the difference in race distance by track length and truncate towards zero after correcting for the finish line. |
| `view_previous_best_sectors_ms` | Sectors from the viewed driver's best lap before the last completed one in practice or qualifying. |
| `qualifying_ref_sectors_ms` | Sectors from the quickest qualifying lap set by another driver. |
| `pace_3_ms` | Observed driver's mean of three consecutive complete timed laps in milliseconds. It waits for the official lap time. In Race engineer the driver's own panel and any matching driver card use this value. |
| `tyre_laps` | How warm the tyres ran over the last whole laps: `laps` counts them, up to three, and `mean_c` is the mean air temperature of each wheel over them. An unfinished lap, a pit visit or a lap without wheel data starts again. The current reading, lock-ups, wheelspin and slides come from `tyres`. |
| `tyre_trend` | The tyres of the observed car over its last whole laps, up to ten. `laps` has one entry for each: its number (`lap`, the one LFS gives it), the mean grip each tyre kept in hand in per cent of its contact patch (`grip_pct`, by wheel) and the mean air temperature inside each tyre in each sector (`sectors_c`, one entry per sector, by wheel). A lap counts with readings of the four tyres in every sector. A pit visit, a stop or a gap in the samples leaves that lap out. Another car, driver or session starts again. For **Grip trend** and the engineer's view. |
| `fuel_burn_pct_per_lap` | Average consumption in percentage points of tank capacity per lap. |

Observer exposes the verified local driver's stop in `me["last_stop"]`
independently of F12 control. A completed stop without matching work
has only `time_ms`. With matching work, an unchanged tyre is null and
an unknown tyre is absent. `observer_stop.StopReadings` saves available
range and finish estimates only after observing the pit exit. Refuelling
can delay the margin until the next crossing. A handover clears the
private stop report.

`protocol.insim.RaceContext` distinguishes a pit lane visit from a jump
to the garage. A jump clears the pit lane state and removes the car
from traffic. Delayed position packets cannot bring it back. The
abandoned lap's pending splits are discarded. A new player listing
in response to a query also leaves the car in the garage. Use
`protocol.insim.RaceContext.has_finished` for the current occupant of a player ID.
The finish records can still include someone who has left the session.

`live_publisher.SectorBook` keeps the best whole laps separately from
each car's best individual sectors. A missing split on a reference lap
leaves its comparison unavailable. Race rows withhold `sectors_ms` and
`sector_marks` while the position and lap packets disagree at the line.
The marks are 2 for a session best, 1 for a personal best and 0 otherwise.

`live_gaps.PassageBook` keeps when each car reached every path node over
its last two laps. The live gaps in seconds (`gap_to_leader_s` and
`interval_s` in a race, `ahead_gap_s` and `behind_gap_s` in `traffic`) are
the time since the car in front was at the same place, a mean over three
nodes. A car that has stopped or lost speed is nearer than that says. The
gap is then no longer than the car behind took over that stretch a lap
earlier, at its present pace and with a margin. The gap is null until the
car behind gets to where the book first saw the one in front: after a
standing start, on connecting and after a jump in a replay. From the second
lap of the race on, the gaps in between add up to `gap_to_leader_s` until
that one is known. Only a track without a path is left with the distance
over a speed. The clock of the book stops with a paused game and follows
the speed of a replay. Pass the same book to every `build_snapshot` of a
connection, as with `SectorBook`.

Capture preserves brief tyre events between snapshots. In Observer,
`TyreWatch` keeps each wheel's lock-up, wheelspin and lateral slide
lamps active for one second after the last detection. Missing wheel
data clears that wheel's alerts. Pit visits and driver changes reset
the alerts. The comparison at the line uses air temperatures only.

### Observer session log

`observer_events.EventWatch` compares successive public Observer states.
It keeps up to 40 entries in memory, newest first, shared by all viewers.
Only changes that reach Observer can appear. A brief transition between
updates can be missed. The first state after connecting or losing data
establishes a baseline.

Each entry has a `kind`, player ID (`plid`), `name` and nullable `lap`.
The optional fields below belong to the log served as `events.json`.
They do not change the live snapshot or lap CSV format.

| Kind | Meaning and optional fields |
| --- | --- |
| `fastest` | `value` in ms. Render as race fastest lap, practice best or provisional pole according to the session. |
| `best`, `lap` | `value` in ms. Personal best or a regular timed lap in any session. |
| `split` | `sector` is the one-based intermediate split number. `value` is the individual sector time in ms. |
| `leader`, `retired`, `finish` | Lead change, retirement or finish. A finish includes provisional position in `value` only when unambiguous. |
| `handover` | An increase in `standings[].handover.count` on the same entry. `name` identifies the incoming driver. `previous` and optional `previous_runs` identify the outgoing driver when known. Only the latest confirmed change between snapshots is logged. |
| `pit`, `pit_exit`, `stop` | Pit lane entry, exit or a recorded stop. For a stop, `value` is the recorded stop number. |
| `repairing`, `repaired` | Work in progress or completed repair stop. `zones` lists affected areas when available. |
| `penalty`, `penalty_clear` | `value` is the penalty text, or the previous text when the penalty is no longer listed. |
| `blue`, `blue_clear`, `yellow`, `yellow_clear` | Start or end of the corresponding flag warning. |
| `contact`, `object` | Car contact or object impact. When available, `impact` is `light`, `medium` or `strong` and `closing_kmh` is relative closing speed in km/h. |
| `wall`, `off_path` | Wall contact or a car outside the track path. A wall notice alone carries no closing speed. |

A `*_clear` entry marks the end of a notice. A penalty disappearing
does not identify the reason. Impact intensity does not measure damage.

## 13. Rules of the package

- Keep this package independent of Qt.
- Per-user files and settings go through `lfs_telemetry.user_dirs`; the
  package's own data through `lfs_telemetry.app_paths`.
- Protocol and file formats follow the LFS documentation (`InSim.txt`
  and `OutSimPack.txt` in the `docs` folder of LFS), and every packet is
  pinned by a test built from those structs.
- Readers cope with a capture that lacks the newer columns, so a column
  added at the end keeps `SCHEMA_VERSION`; a change an older reader
  cannot cope with changes it. A new key of the `# meta` line is added
  to the table in `csv_meta`.
- Diagnostics go to `logging`, never to `print`.
