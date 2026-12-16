"""LFS wire protocol (OutSim, OutSimPack2, OutGauge, InSim).

Import what you need from the submodules; the package itself imports none
of them:

* :mod:`.packets` — constants, the InSim packet parsers and builders,
  OutGauge, and LFS text decoding;
* :mod:`.packets_outsim` — OutSim and OutSimPack2 (also re-exported by
  :mod:`.packets`);
* :mod:`.insim` — the asyncio InSim client and its :class:`RaceContext`.
"""
