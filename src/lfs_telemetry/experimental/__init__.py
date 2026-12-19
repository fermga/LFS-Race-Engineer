"""Work that is not wired into the application and is not shipped.

Modules here are kept because they are meant to become features, but no
menu, tab or command reaches them yet:

* ``setup_tab`` / ``setup_editor_tab`` / ``lfs_bin_import`` /
  ``setup_overrides``: a garage/setup view built on ``CAR_info.bin``.
* ``setup_file``: reads the set-up a driver saves from the LFS garage
  (``data/setups/<CAR>_<name>.set``); the first piece of the set-up advice.
* ``setup_advice``: reads the laps of a stint for symptoms (an axle that
  locks first, a front that slides, a wheel that spins alone, an engine on
  its limiter), tells the driver's from the car's, and turns each into one
  change of the set-up in garage units.
* ``suspension``: frequency-domain suspension analysis.
* ``mods``: a footprint database for mod cars.

Rules of the house: nothing under ``lfs_telemetry`` outside this package
may import from it; the Windows installer leaves it out
(``lfs-race-engineer.spec``); its tests still run, so it cannot rot
silently. To ship one of these, move it to its real package, wire it to
an entry point and give it tests.
"""
