"""Reading Live for Speed and analysing laps, without any user interface.

This package receives what LFS sends (OutSim and OutGauge over UDP, InSim
over TCP), writes it to capture files and turns a capture into laps that
can be analysed. It depends on numpy and pandas only; Studio, the command
line and the scripts are built on it.

The guide to the package is ``README.md`` in this folder; every example
in it is run by the tests. The shortest one, from the root of the
repository, on one of the sample laps it carries::

    from lfs_telemetry.telemetry import LapTelemetry

    lap = LapTelemetry.from_csv("assets/synthetic_BL1_FBM_lap01.csv")
    print(lap.summary["lap_time_s"], lap.summary["top_speed_kmh"])
    table = lap.enriched  # the columns of the file plus the derived channels
    print(table[["ground_speed_ms", "accel_long_mps2", "accel_lat_mps2"]].describe())

The names most code needs are importable from here (see ``__all__``).
What is not re-exported is imported from its module:

* :mod:`.live`: the UDP listeners and the InSim client joined into one
  stream of :class:`TelemetrySample` (:class:`LiveTelemetry`).
* :mod:`.protocol`: the packets of OutSim, OutGauge and InSim, and the
  InSim client with the race state.
* :mod:`.replay`, :mod:`.csv_meta`: the capture file, a CSV with a schema
  line and a ``# meta`` line.
* :mod:`.lap_slicer`, :mod:`.lap_position`: where a lap begins and ends,
  and where each sample is on the track ruler.
* :mod:`.lap`: :class:`LapTelemetry`, one capture file as a lap.
* :mod:`.derived`, :mod:`.frames`: the derived channels, and the
  rotations between the axes of the map, of the car and of each tyre.
* :mod:`.stint`, :mod:`.comparison`, :mod:`.sectors`: several laps as a
  run, two laps aligned on the track, sector times and the theoretical
  best.
* :mod:`.channels`: column identifiers and units, with labels, groups
  and help in English, Spanish, French, German, Italian, Portuguese,
  Russian, Simplified Chinese and Turkish.
* :mod:`.catalog`: listing the captures of a folder without reading them.
* :mod:`.lap_folders`: the folders laps are kept in, by circuit, car and
  stint, and moving captures to them.
* :mod:`.observables`, :mod:`.car_calibration`, :mod:`.car_info_bin`,
  :mod:`.calibrate`: car data (:class:`CarSpec`), from the built-in table,
  LFS's ``CAR_info.bin``, the user's ``cars.json`` and calibration.
* :mod:`.raf`: importing a lap from an LFS Replay Analyser File.
* :mod:`.lap_summary`, :mod:`.predict`, :mod:`.fuel_tracker`,
  :mod:`.node_delta`, :mod:`.traffic`, :mod:`.live_publisher`: what the
  live overlay is computed from.
* :mod:`.track`: LFS track files and the track tables made from them.
"""

from __future__ import annotations

from .. import __version__

# --- Calibration -----------------------------------------------------------
from .calibrate import (
    calibrate_spec,
    calibration_report,
    estimate_mass_kg,
    estimate_mu_lat,
    estimate_mu_lat_curve,
    estimate_mu_long,
)
from .car_calibration import CarCalibration, CarSpecStore, RestCalibrator
from .catalog import CaptureInfo, captures_to_dataframe, discover_captures, inspect_capture

# --- Channel registry & capture catalog (UI plumbing) ----------------------
from .channels import CHANNELS, ChannelInfo, channel_info, channels_by_group
from .comparison import LapComparison

# --- Physics-derived signals -----------------------------------------------
from .derived import enrich_dataframe

# --- High-level lap facade (preferred entry point for analysis apps) -------
from .lap import LapTelemetry
from .lap_slicer import (
    LapSlice,
    reslice_csv,
    slice_into_laps,
    write_per_lap_files,
)

# --- Race-context derivations ----------------------------------------------
from .lap_summary import (
    LapRecord,
    build_lap_records,
    dump_lap_records,
    load_lap_records,
)

# --- Live capture -----------------------------------------------------------
from .live import LiveTelemetry, TelemetrySample

# --- Car spec / observables ------------------------------------------------
from .observables import CarSpec, car_spec_for, observe_sample, observe_window
from .predict import SplitPredictor

# --- Persistence (versioned CSV schema) ------------------------------------
from .replay import (
    SCHEMA_VERSION,
    detect_schema_version,
    read_csv_dataframe,
    read_csv_replay,
    write_csv_replay,
)
from .sectors import Sector, insim_split_distances_m, lap_sectors, sector_times_s
from .stint import StintTelemetry
from .track_map import TrackBounds, TrackMap
from .traffic import TrafficSnapshot, traffic_snapshot

__all__ = [
    # channel registry / catalog
    "CHANNELS",
    # persistence
    "SCHEMA_VERSION",
    "CaptureInfo",
    "CarCalibration",
    # observables
    "CarSpec",
    "CarSpecStore",
    "ChannelInfo",
    "LapComparison",
    # race context
    "LapRecord",
    "LapSlice",
    # facade
    "LapTelemetry",
    # live
    "LiveTelemetry",
    "RestCalibrator",
    "Sector",
    "SplitPredictor",
    "StintTelemetry",
    "TelemetrySample",
    "TrackBounds",
    "TrackMap",
    "TrafficSnapshot",
    "__version__",
    "build_lap_records",
    # calibration
    "calibrate_spec",
    "calibration_report",
    "captures_to_dataframe",
    "car_spec_for",
    "channel_info",
    "channels_by_group",
    "detect_schema_version",
    "discover_captures",
    "dump_lap_records",
    # derived
    "enrich_dataframe",
    "estimate_mass_kg",
    "estimate_mu_lat",
    "estimate_mu_lat_curve",
    "estimate_mu_long",
    "insim_split_distances_m",
    "inspect_capture",
    "lap_sectors",
    "load_lap_records",
    "observe_sample",
    "observe_window",
    "read_csv_dataframe",
    "read_csv_replay",
    "reslice_csv",
    "sector_times_s",
    "slice_into_laps",
    "traffic_snapshot",
    "write_csv_replay",
    "write_per_lap_files",
]
