# Credits

## Author and contributors

**F. Martinez Gamo** (**wuu** in LFS, **naiqun** in CESAV) created LFS Race
Engineer. His experience as a member of the [CESAV](https://www.cesav.es/)
community and the [BRM](https://www.cesav.es/index.php?pid=6&team=46) team
inspired the project.

[JaumeAC](https://www.cesav.es/index.php?pid=37&piloto=2859) (BRM) contributed as a
**test driver and software tester**. He helped test remote Observer sessions,
including live timing, video and audio.

LFS Race Engineer is an independent project. The [MIT licence](LICENSE)
covers the project’s own code. The assets and libraries below retain
their respective licences.

## Design and engineering references

- [LFSTelemetry](https://github.com/CyrilBissey/LFSTelemetry) by
  Cyril Bissey (MIT, © 2024) helped inform our understanding of
  OutSim and OutGauge packet formats and capture patterns.
- [helicorsa](https://github.com/jenslohmann/helicorsa) by Jens Lohmann
  (MIT) inspired the proximity radar and its directional alerts.
- *Detect&Monitor* by KingOfIce, also known as Gum Garage Tool, inspired
  our InSim proximity warnings and configurable overlay distances.
  See the [Live for Speed forum](https://www.lfs.net/forum) under
  “Detect&Monitor”. Copyright KingOfIce. No proprietary code or binaries
  from that tool ship with this project.
- [MoTeC i2 Pro](https://www.motec.com.au/i2/) by Motec Pty Ltd inspired
  the synchronised charts, shared cursor and channel browser in Studio.
  MoTeC retains its rights to its software. This project includes no
  MoTeC code, binaries, assets or workbook files.
- [LFS Interface System](https://github.com/iznoguuud/lfs) by iznoguuud
  (MIT) prompted three things that Observer does from nothing but the
  positions that InSim reports of every car: the comparison of the driver
  with another car, corner by corner, with the best lap of each other car
  in the **Laps** view; the road that the map learns from where the cars
  drive on a track that LFS gives no road of; and the shots of **Director**
  that follow a car and its cameras beside the track, which place the free
  view of LFS with camera packets as that project does for its broadcasts.
  All were written anew in Python
  from those ideas and the InSim documentation. Its LfsUI Studio (GPL-3.0),
  which gives an AI agent the studio itself to work with, also gave the idea
  of letting the user's own assistant read the laps and the races of this
  application. That connection was written from the public specification of
  the [Model Context Protocol](https://modelcontextprotocol.io/). No code
  from that project ships with this one.
- [Automobilista-2-Auto-Director](https://github.com/RangeyRover/Automobilista-2-Auto-Director)
  by RangeyRover (CC0) and
  [iRacingReplayDirector](https://github.com/vipoo/iRacingReplayOverlay.net)
  by vipoo (GPL-3.0) were references for the shape of **Auto**, the
  automatic camera of **Director**: a rule for each reason to show a car, a
  few named terms for the worth of a battle, and a battle seen in turns from
  two views. No code from either project ships with this one.
- The [LiveKit client](https://github.com/livekit/client-sdk-js) and
  [aiortc](https://github.com/aiortc/aiortc) were references when
  reviewing Observer reconnections and video delivery. The Windows
  build uses aiortc for WebRTC.

## Material included in the distribution

### Startup sound

The car that passes when Studio opens is a Minardi at Suzuka in 2003, from
[JosVtpMin.aif](https://freesound.org/people/Heigh-hoo/sounds/14828/) by
Heigh-hoo. The recording is available under
[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). The excerpt
was trimmed, faded and level-adjusted.

### Race Engineer Display and Race Engineer Clock

The overlay and the LFS skin use two typefaces drawn for this project in the
style of the letters and the stopwatch that Live for Speed shows on track.
[`tools/race_fonts.py`](tools/race_fonts.py) draws every character from
scratch and takes nothing from the files of the game. The project’s MIT
licence covers both typefaces.

### Oxanium font

Copyright 2019 [The Oxanium Project Authors](https://github.com/sevmeyer/oxanium).

Studio and Observer use the Oxanium variable font from
[Google Fonts](https://github.com/google/fonts/tree/main/ofl/oxanium).
The original `Oxanium[wght].ttf` is bundled as `Oxanium.ttf` with its
[copyright notice and SIL Open Font License 1.1](src/lfs_telemetry/data/fonts/OFL.txt).
The Windows installer also includes the full text in `THIRD_PARTY_NOTICES.txt`.

### Live for Speed logo, track data and map images

* Source: **Live for Speed** by Scawen Roberts, Eric Bailey and
  Victor van Vlaardingen. Upstream: <https://www.lfs.net/>. Live for
  Speed is proprietary software. This project is not affiliated with
  or endorsed by its developers.
* The About dialog identifies the simulator with the original
  [Live for Speed logo](src/lfs_telemetry/data/branding/LFS_logo_plain.png)
  from the [official logo pack](https://www.lfs.net/downloads). The same
  logo is the image of the menu bar of Studio and of the header of the
  Observer page until the user chooses another.
  The logo remains © the Live for Speed developers and is excluded
  from the MIT licence for this project.
* `src/lfs_telemetry/data/racing_lines/*.csv` are **derived data**: per-node geometry,
  track and pit lane boundaries and a reference line computed from the `.pth` and
  `.knw` files of an LFS installation, in the formats documented at
  <https://en.lfsmanual.net/wiki/File_Formats>. The original LFS files
  are not redistributed. The accompanying `_manifest.json` records how
  each table was generated. Studio reads the tables without opening
  files in the game installation.
* `src/lfs_telemetry/data/tracks/*` are top-down images of the nine LFS
  environments, one pixel per metre. Scawen Roberts, one of the developers
  of LFS, published them on 16 December 2026 in
  [this post on the LFS forum](https://www.lfs.net/forum/post/2186720).
  Here they are converted to WebP.
  They are **© the Live for Speed developers**, are included only as a
  background for the track map, and are **not covered by this project's
  MIT licence**. They will be removed at the developers' request.

### Windows runtime and libraries

The Windows distribution includes Python, Qt through PySide6, NumPy,
pandas, SciPy, pyqtgraph, OpenVR, windows-capture, aiortc and PyAV.
The build collects dependency notices in `THIRD_PARTY_NOTICES.txt`
using [the notices script](scripts/third_party_notices.py).
The installer also includes this file as `CREDITS.txt`.

## The website

The pages in `docs` are part of this project. Their captures show Live for
Speed and the circuit images described above, which belong to its
developers. [GoatCounter](https://www.goatcounter.com/) counts the visits.
Its script (ISC licence) is loaded from its own server and is not part of
this repository.

## Notes on history

Earlier revisions of this repository included copies of LFSTelemetry
and helicorsa under `assets/` while the codebase was being prototyped,
and a sample lap recorded by another driver. They were removed from
`HEAD` and, in December 2026, purged from the git history together with
old installer binaries. Up to version 0.5.3, the repository included
`assets/source/mods/mod_sizes.json`, a table based on Detect&Monitor’s
`mod_sizes.car`. The application never used that table. It was removed
in the following version and may still appear in older commits.

For corrections to an attribution or questions about material in an
older release, [open an issue](https://github.com/fermga/LFS-Race-Engineer/issues)
with the relevant file, tag or version.
