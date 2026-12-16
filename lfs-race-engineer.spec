# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller spec for **LFS Race Engineer** (PySide6 Studio).

Produces a one-folder distributable at ``dist/lfs-race-engineer/``::

    dist/lfs-race-engineer/
        lfs-race-engineer.exe
        build_info.json, THIRD_PARTY_NOTICES.txt
        config/cars.json
        racing_lines/*.csv
        assets/tracks/*          (track map images)
        docs/MANUAL.*.md
        ...                      (Python runtime, PySide6, numpy, scipy...)

Build it with ``scripts\\build.ps1`` (see its header) from a clean
environment made from ``requirements/build-win.txt``: the script writes
the version resource, the build record and the licence notices that this
spec picks up from ``build/``, runs PyInstaller, and self-tests the
result.

What goes in is what the application imports. Nothing is collected "just
in case": the self-test (``lfs-race-engineer.exe --self-test``) builds the
main window, draws a chart and runs a track-geometry query, so a missing
module fails the build instead of a user's session.
"""
from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules, copy_metadata

ROOT = Path(SPECPATH).resolve()  # noqa: F821 - SPECPATH provided by PyInstaller


# --- Hidden imports & data ----------------------------------------------------

hiddenimports: list[str] = []
datas: list[tuple[str, str]] = []
binaries: list[tuple[str, str]] = []

# ``lfs_telemetry.experimental`` holds work that no menu, tab or command
# reaches yet (see its docstring). It is not shipped.
_NOT_SHIPPED = "lfs_telemetry.experimental"

# Every shipped submodule of our own package: some are only imported
# lazily (dialogs, the CLI re-entry of the launcher). They are listed from
# the source tree, not from whatever copy is installed in the build
# environment, so a stale install cannot add or hide modules.
def _own_modules() -> list[str]:
    src = ROOT / "src"
    names: list[str] = []
    for py in sorted((src / "lfs_telemetry").rglob("*.py")):
        parts = list(py.relative_to(src).with_suffix("").parts)
        if parts[-1] == "__init__":
            parts.pop()
        name = ".".join(parts)
        if name == _NOT_SHIPPED or name.startswith(_NOT_SHIPPED + "."):
            continue
        names.append(name)
    return names


hiddenimports += _own_modules()

# scipy and pandas: nothing is forced. PyInstaller follows the imports the
# code makes (only scipy.spatial.cKDTree since OPT-05) and its own hooks add
# the binary pieces those need. Forcing every scipy submodule used to pull
# in 980 modules, 381 of them scipy's own tests.
#
# pyqtgraph loads UI templates by name at runtime, so its submodules are
# collected by ``scripts/pyi_hooks/hook-pyqtgraph.py`` (minus its examples
# and the optional OpenGL and Jupyter backends).

# Our own distribution metadata: ``lfs_telemetry.__version__`` reads it
# through importlib.metadata. Without it the packaged app reported
# "0.0.0+local".
datas += copy_metadata("lfs-race-engineer")

# Written by scripts/build.ps1 before PyInstaller runs.
_BUILD_INFO = ROOT / "build" / "build_info.json"  # version, git commit, date
if _BUILD_INFO.exists():
    datas.append((str(_BUILD_INFO), "."))
_NOTICES = ROOT / "build" / "THIRD_PARTY_NOTICES.txt"  # licence texts
if _NOTICES.exists():
    datas.append((str(_NOTICES), "."))
_VERSION_FILE = ROOT / "build" / "version_info.txt"  # Windows version resource

# Optional VR mirror (SteamVR / OpenVR). ``openvr`` is imported lazily and
# loads its native library with ctypes from its own folder, so neither is
# visible to the import analysis. Only the 64-bit Windows library is
# shipped; the package also carries Linux, macOS and 32-bit builds.
try:
    import openvr

    hiddenimports += collect_submodules("openvr")
    _openvr_dll = Path(openvr.__file__).resolve().parent / "libopenvr_api_64.dll"
    if _openvr_dll.exists():
        binaries.append((str(_openvr_dll), "openvr"))
except Exception:
    pass


# Static data folders, next to the .exe.
def _bundle_dir(folder: str, pattern: str = "*") -> list[tuple[str, str]]:
    src = ROOT / folder
    if not src.exists():
        return []
    return [(str(p), folder) for p in src.glob(pattern) if p.is_file()]


datas += _bundle_dir("config", "*.json")
datas += _bundle_dir("racing_lines", "*.csv")
# User manual (English + Spanish), shown by Help > User manual.
datas += _bundle_dir("docs", "MANUAL.*.md")
# Per-environment top-down track images for the track-map dock.
for _pattern in ("*.webp", "*.jpg", "*.png"):
    datas += _bundle_dir("assets/tracks", _pattern)


# --- Analysis -----------------------------------------------------------------

a = Analysis(
    [str(ROOT / "src" / "lfs_telemetry" / "studio" / "__main__.py")],
    pathex=[
        str(ROOT / "src"),
    ],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[str(ROOT / "scripts" / "pyi_hooks")],
    hooksconfig={},
    runtime_hooks=[str(ROOT / "scripts" / "pyi_runtime_chdir.py")],
    # The build environment is clean (requirements/build-win.txt), so this
    # list only names what is installed there but must not be shipped.
    excludes=[
        _NOT_SHIPPED,
        # Build tooling present in the environment, never used at runtime.
        "setuptools",
        "pkg_resources",
        "distutils",
        # (numpy.f2py must stay: scipy's array-API layer enumerates the
        # numpy namespace, which imports numpy.f2py and numpy.testing.)
        # Optional pyqtgraph parts and their dependencies.
        "pyqtgraph.examples",
        "pyqtgraph.opengl",
        "pyqtgraph.jupyter",
        "OpenGL",
        # Standard-library GUI toolkit. (unittest must stay: numpy.testing,
        # reached through the same namespace enumeration, imports it.)
        "tkinter",
        # SciPy: the app uses scipy.spatial.cKDTree and nothing else
        # (OPT-05). pandas names the subpackages below as optional back
        # ends (interpolate(method=...), rolling(win_type=...), rank
        # correlations, sparse matrices on disk), which is enough for
        # PyInstaller to bundle them with everything they import; the app
        # calls none of those. scipy.spatial itself needs linalg, sparse
        # and special, which stay. The packaged self-test builds a KD-tree
        # and enriches a lap, so a missing piece fails the build.
        "scipy.cluster",
        "scipy.datasets",
        "scipy.differentiate",
        "scipy.fft",
        "scipy.fftpack",
        "scipy.integrate",
        "scipy.interpolate",
        "scipy.io",
        "scipy.misc",
        "scipy.ndimage",
        "scipy.odr",
        "scipy.optimize",
        "scipy.signal",
        "scipy.stats",
    ],
    noarchive=False,
)


def _norm(dest: str) -> str:
    return dest.replace("\\", "/").lower()


# Qt pieces that the hooks collect by default but a QtWidgets + pyqtgraph
# application does not use. Checked by the packaged self-test.
_QT_DROP_EXACT = {
    "pyside6/opengl32sw.dll",  # 20 MB software OpenGL fallback (Qt Quick / QOpenGLWidget)
    "pyside6/qt6network.dll",
    "pyside6/qtnetwork.pyd",
    "pyside6/qt6pdf.dll",
    "pyside6/qt6virtualkeyboard.dll",
}
_QT_DROP_PREFIXES = (
    "pyside6/plugins/tls/",
    "pyside6/plugins/networkinformation/",
    "pyside6/plugins/generic/",  # touch-screen (TUIO) input
    "pyside6/qt6quick",
    "pyside6/qt6qml",
    "pyside6/qml/",
)
# Qt's own translations: only the languages the application offers.
_QT_TRANSLATIONS_KEPT = ("qtbase_es.qm", "qtbase_en.qm", "qt_es.qm", "qt_en.qm")


def _shipped(entry) -> bool:
    dest = _norm(entry[0])
    if dest in _QT_DROP_EXACT or dest.startswith(_QT_DROP_PREFIXES):
        return False
    if dest.startswith("pyside6/translations/"):
        return dest.rsplit("/", 1)[-1] in _QT_TRANSLATIONS_KEPT
    return True


a.binaries = [e for e in a.binaries if _shipped(e)]
a.datas = [e for e in a.datas if _shipped(e)]

pyz = PYZ(a.pure, a.zipped_data)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="lfs-race-engineer",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,  # windowed app: no terminal flashes up
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(ROOT / "assets" / "icon.ico") if (ROOT / "assets" / "icon.ico").exists() else None,
    version=str(_VERSION_FILE) if _VERSION_FILE.exists() else None,
    # PyInstaller >=6 nests every collected file under ``_internal/`` by
    # default; the runtime still looks for ``config/`` and
    # ``racing_lines/`` next to the .exe, and the Inno Setup script copies
    # this folder as it is. ``contents_directory='.'`` keeps the flat
    # layout until the data moves into the package (MEJ-09).
    contents_directory=".",
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="lfs-race-engineer",
)
