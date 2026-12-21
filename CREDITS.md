# Credits & Acknowledgements

LFS Race Engineer would not exist without the prior work of the Live
for Speed community. While the code in this repository is original and
licensed under MIT (see [`LICENSE`](LICENSE)), the project drew
inspiration from the projects listed below. Each is credited to its
author with its upstream URL and licence so that anyone reusing parts
of this codebase can trace the lineage.

If you are an author listed here and would like the wording, link or
attribution adjusted (or removed), please open an issue on
<https://github.com/fermga/LFS-Race-Engineer/issues> and it will be
addressed promptly.

## Inspirations

### LFSTelemetry — Cyril Bissey

OutSim/OutGauge wire-format parsing and telemetry capture patterns
were studied while learning the LFS UDP packet layouts.

* Author: **Cyril Bissey**
* Upstream: <https://github.com/CyrilBissey/LFSTelemetry>
* Licence: **MIT** © 2024 Cyril Bissey

### helicorsa — Jens Lohmann

Proximity / situational-awareness HUD ideas (the "radar" style display
of nearby cars and the per-quadrant alert thresholds) were inspired by
helicorsa, which is an Assetto Corsa app rather than an LFS tool but
solves the same problem space we tackle for LFS.

* Author: **Jens Lohmann (jenslohmann)**
* Upstream: <https://github.com/jenslohmann/helicorsa>
* Licence: **MIT**

### Detect&Monitor — KingOfIce ("Gum Garage Tool")

The "Detect" half of *Detect&Monitor* (rear-view radar / proximity
warnings driven by InSim + OutGauge) and several of its UX choices
(toggle commands like `/o dm_toggle_radar`, configurable alert
distances) influenced the way our own InSim-driven overlays surface
gap and proximity information.

* Author: **KingOfIce**
* Upstream / discussion: Live for Speed forums
  <https://www.lfs.net/forum> (search "Detect&Monitor")
* Licence: proprietary — *Copyright KingOfIce*. **No source code or
  binaries from Detect&Monitor are redistributed in this repository**;
  it is credited here for inspiration only.
* Until version 0.5.3 the repository also carried
  `assets/source/mods/mod_sizes.json`, a table of mod-car dimensions
  seeded from Detect&Monitor's `mod_sizes.car`. The application never
  read it; it was removed in the following version.

### MoTeC i2 Pro — Motec Pty Ltd

The "Studio" workspace inside this application — its workbook /
worksheet / component layout, the per-card splitter-based vertical
stack of synchronised time-series traces, the cursor that pins values
across all charts, and the keyboard-driven channel browser — is
modelled after the look and feel of **MoTeC i2 Pro**, the industry
reference for motorsport data analysis. No code, assets or data files
from MoTeC are used or redistributed; the inspiration is purely a UX
homage so that engineers already familiar with i2 feel at home.

* Author: **Motec Pty Ltd**
* Upstream: <https://www.motec.com.au/i2/>
* Licence: proprietary — *Copyright Motec Pty Ltd*. **No MoTeC source
  code, binaries or workbook files are redistributed in this
  repository**; it is credited here for UX inspiration only.

## Third-party material distributed with this project

### Oxanium overlay font

Copyright 2019 [The Oxanium Project Authors](https://github.com/sevmeyer/oxanium).

The overlay uses the Oxanium variable font from
[Google Fonts](https://github.com/google/fonts/tree/main/ofl/oxanium).
The original `Oxanium[wght].ttf` is bundled as `Oxanium.ttf` with its
[copyright notice and SIL Open Font License 1.1](src/lfs_telemetry/data/fonts/OFL.txt).
The Windows installer also includes the full text in `THIRD_PARTY_NOTICES.txt`.

### Live for Speed track data and map images

* Source: **Live for Speed** by Scawen Roberts, Eric Bailey and
  Victor van Vlaardingen. Upstream: <https://www.lfs.net/>. Live for
  Speed is proprietary software; this project is not affiliated with
  or endorsed by its developers.
* `src/lfs_telemetry/data/racing_lines/*.csv` are **derived data**: per-node geometry,
  corridor limits and a reference line computed from the `.pth` and
  `.knw` files of an LFS installation, in the formats documented at
  <https://en.lfsmanual.net/wiki/File_Formats>. The original LFS files
  are not redistributed. The accompanying `_manifest.json` records how
  each table was generated. Studio reads the tables without opening
  files in the game installation.
* `src/lfs_telemetry/data/tracks/*` are top-down images of the LFS environments taken
  from the game's own map view. They are **© the Live for Speed
  developers**, are included only as a background for the track map,
  and are **not covered by this project's MIT licence**. They will be
  removed at the developers' request.

### Libraries bundled in the Windows installer

The installer contains Python, Qt (through PySide6, under the LGPL),
NumPy, pandas, SciPy, pyqtgraph and OpenVR, each under its own licence.
Their licence texts ship with the application in
`THIRD_PARTY_NOTICES.txt`, generated at build time by
`scripts/third_party_notices.py`.

## Notes on history

Earlier revisions of this repository included copies of LFSTelemetry
and helicorsa under `assets/` while the codebase was being prototyped,
and a sample lap recorded by another driver. They were removed from
`HEAD` and, in December 2026, purged from the git history together with
old installer binaries. The mod-car table mentioned above can still be
seen in commits made before its removal.

If a third-party project you authored still appears in any tag,
release artifact or commit and you would like it removed, please file
an issue and the relevant tag/release will be revised.
