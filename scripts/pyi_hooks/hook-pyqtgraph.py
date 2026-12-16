# PyInstaller override hook for ``pyqtgraph``.
#
# pyqtgraph imports several of its modules by name at runtime (the Qt UI
# templates of its dialogs, for instance), so the import analysis cannot
# see them and its submodules have to be collected explicitly. The hook
# bundled with PyInstaller does that without a filter, which also brings:
#
#   * ``pyqtgraph.examples``: 125 modules and their data, never used;
#   * ``pyqtgraph.opengl``:   needs PyOpenGL (we only draw 2D plots);
#   * ``pyqtgraph.jupyter``:  needs jupyter_rfb (this is a desktop app).
#
# This override collects everything else.
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

_SKIP_PREFIXES = ("pyqtgraph.examples", "pyqtgraph.opengl", "pyqtgraph.jupyter")

# ``on_error="ignore"``: the walker imports each subpackage to list its
# children and would log a traceback for the optional ones.
hiddenimports = collect_submodules(
    "pyqtgraph",
    filter=lambda name: not name.startswith(_SKIP_PREFIXES),
    on_error="ignore",
)
datas = collect_data_files("pyqtgraph", excludes=["examples", "examples/**", "**/examples/**"])
