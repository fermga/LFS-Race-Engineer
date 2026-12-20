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
| `protocol/` | the packets of OutSim, OutGauge and InSim (`packets`, `packets_outsim`) and the InSim client with the race state (`insim`: `InSimClient`, `RaceContext`) |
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
| `damper_histogram` | the damper-speed histogram |
| `track_map` | `TrackMap`, `LapTrace`: the path of a lap, for maps and cursors; `line_paint`, `LinePaint`: a lap as a line painted by a datum (time gained, speed, pedals, tyres); `TrackAxis`: the middle of the road, to place marks beside it |
| `corners` | `corners_of`, `corner_at`: the corners of a track, numbered from the finish line (one list for the map, the charts and the tables) |
| `channels`, `channel_interpretations`, `i18n_es` | the channel registry: label, unit, group and help of every column, in English and Spanish |
| `catalog` | listing the captures of a folder without reading them |
| `lap_cache` | the size-limited cache of enriched laps on disk |
| `observables`, `car_calibration`, `car_info_bin`, `calibrate` | car data: the built-in table, LFS's `CAR_info.bin`, the user's `cars.json`, calibration |
| `raf` | importing a lap from an LFS Replay Analyser File |
| `lap_summary`, `predict`, `fuel_tracker`, `node_delta`, `traffic`, `live_publisher` | what the live overlay is computed from: lap records, predicted lap, fuel range, delta to the best lap, gaps, the JSON snapshot |
| `setup_file` | the set-up LFS saves from the garage (`data/setups/<CAR>_<name>.set`): read in physical units, and written as a new file with the values asked for changed (brakes, steering lock, wings, gears and what the garage sets on each axle) and every other byte as it was; the layout is the community's, the developers publish none |
| `braking` | the braking of a car, wheel by wheel, from the laps themselves: the braking curve of the tyres of each axle (force over load by slip ratio, with its peak and what a locked wheel gives, as LFS reports them), the phases of the braking (hard in a straight line, into the corner), where each axle works on its curve in each phase (under the peak, at it, past it, locked), what a braking tyre still gives sideways, and how the brakes are sized against those tyres (`size_brakes`: the load that moves forward with the deceleration, the force each brake makes for the pedal, the deceleration with the pedal at its end and the brake strength that puts both axles at their peak), and the split of the braking force that leaves both axles as near their limit in the hard braking in a straight line (`balance_brakes`, with the grip of the tyres read by the load on each wheel: `grip_by_load`) |
| `cornering` | how the tyres stand on the road in the corners: the lean of the loaded tyre of each axle in the hard cornering of a lap (top outwards positive), from the lean of every wheel that LFS reports |
| `gearing` | how well the gears use the engine, from the laps themselves: the power curve (LFS sends the most torque the engine can give at its revs with every sample), the overall ratio of each gear (engine revs per speed), the share of the peak power the gears keep on tap at full throttle, the power on tap in top gear at the top speed of the lap, and the gears, moved one by one, that would do better at both; and whether laps were driven with the gears of a set-up (`same_gearbox`: the spacing of the gears, which neither the final drive nor the wheel changes) |
| `setup_advice` | what to change in the set-up, from the laps: each lap is read for symptoms (an axle that locks first, front tyres steered past their grip, a wheel that spins alone, an engine on its limiter) as shares of the part of the lap they belong to, the driver's are told from the car's, and a rule turns each into one change in garage units (the brake balance by `braking.balance_brakes`: the split that leaves both axles as near their limit in the hard braking in a straight line; the brake strength by `braking.size_brakes`: the one that puts each axle at the peak of the curve of its tyres with the pedal at its end; the camber of an axle by what its loaded tyre leans outwards in the corners). All of them together are one set-up for the whole lap, what unsettles the car most first: there is no aim to choose. The work is done in three calibrations (`calibrate`), each read from a stint driven with the set-up of the one before: the base (brakes, steering lock, gearbox), the balance (anti-roll bars) and the final trim (differential, and everything again); what belongs to a later one is seen and left for it |
| `observer_feed` | the session for somebody who watches, as plain data for the observer page: the classification with each car's place on the track, the flag it is shown and the sectors of its last lap, who has just gained or lost a place, the flag of the track, the observed driver (how it is being driven, the lap in progress, the cars next to it and whether they come closer, lap after lap), and the outline of the track |
| `tyre_state` | what each tyre is doing (gripping, locked, spinning, sliding sideways): one definition for the overlay's grip panel and for the channels of Studio |
| `display` | how each channel is shown: the unit a driver reads (km/h, degrees, %, kN) and the rule of its axis (fixed range, centred on zero, from zero, one scale for the four wheels) |
| `export_table` | numbers for a table somebody else reads: a channel in the unit shown with the digits it deserves, a lap as one row every few metres (mean of a line, any of a flag, last of a gear) and the delta to the reference lap at each position |
| `lap_kpis` | a lap in a dozen numbers, in the units shown: top speed, shares of the lap at full throttle and on the brakes, peak g, seconds with a wheel locked, spinning or sliding (by axle), balance in the corners, suspension travel used, fuel burnt |
| `corner_report` | what a lap did in each corner (speed in, lowest and out, where the brake went on and the throttle was floored, seconds locked, spinning or sliding, balance, time through it) and the lap cut into zones, corners and the stretches between them, whose times add up to the lap: where the time went |
| `track/` | LFS track files and the track tables (see [section 11](#11-tracks)) |
| `plot_axes` | which channel goes on which axis in the viewer scripts |
| `dsp`, `heading`, `constants`, `session_naming` | small helpers |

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

Every column of a capture and every derived channel is registered with a
label, a unit, a group and a help text in English and Spanish. Studio's
channel list, its help and the tooltips come from here.

```python
from lfs_telemetry.telemetry import CHANNELS, channel_info, channels_by_group

info = channel_info("accel_lat_mps2")
print(info.label, "|", info.units, "|", info.group)
print(info.description)

groups = channels_by_group()
print(sorted(groups))
print(len(CHANNELS), "channels;", len(groups["Tyre"]), "about the tyres")
```

When you add a column to the capture or to `derived.enrich_dataframe`,
register it in `channels.py` with its Spanish texts in `i18n_es.py`; a
test fails otherwise.

## 10. Car data

The derived channels that need the car (load transfer, friction use)
read a `CarSpec`. It is put together value by value from the built-in
table, a `CAR_info.bin` exported by LFS, the user's `cars.json` and the
calibration stored in it; the main README explains the chain for users.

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

`track/` reads LFS's own track files and the tables made from them:

| Module | What it does |
| --- | --- |
| `track.pth` | `.pth` path files: nodes, limits, the finish line (`parse_pth`, `compute_profile`) |
| `track.knw` | `.knw` files: the line the LFS AI drives with one car |
| `track.smx`, `track.geom3d` | `.smx` meshes: terrain, surface and banking along a path |
| `track.pin` | `.pin` files: the extent of an environment |
| `track.segments` | straights and bends (`segment_track`) |
| `track.racing_line` | track edges, the reference line and the target speed |
| `track.projection` | projecting a position onto a path |
| `track.loader` | the track tables `<TRACK>_racing.csv`: `load_track_geometry`, `cached_track_geometry`, `build_racing_table` |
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

A user's own table in `racing_lines` inside the data folder wins over
the bundled one of the same name. The tables are generated from an LFS
install by `scripts/racing_line_view.py`; `_manifest.json` next to them
records the LFS version and the parameters used. The target speed is an
upper bound from tyre grip alone, not a simulated lap.

## 12. Live capture

`LiveTelemetry` binds the two UDP ports, connects InSim when a host is
given and yields one `TelemetrySample` per OutSim packet, joined with
the OutGauge packet of the same LFS time. This example needs LFS running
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

## 13. Rules of the package

- Nothing here imports Qt, and nothing shipped imports
  `lfs_telemetry.experimental`.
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
