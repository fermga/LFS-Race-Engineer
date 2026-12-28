"""Write THIRD_PARTY_NOTICES.txt for the packaged application.

The installer redistributes Python, Qt (through PySide6) and several
libraries, each under its own licence. This script collects, from the
build environment itself, the name, version, licence and full licence
texts of every distribution listed in ``requirements/build-win.txt``.
It also includes the copyright and licence shipped with the overlay font.

Usage::

    python scripts/third_party_notices.py build/THIRD_PARTY_NOTICES.txt
"""

from __future__ import annotations

import re
import sys
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCK_FILE = ROOT / "requirements" / "build-win.txt"
FONT_LICENCE = ROOT / "src" / "lfs_telemetry" / "data" / "fonts" / "OFL.txt"

# Build-time tools: used to produce the bundle, but only the PyInstaller
# bootloader ends up inside it (covered by PyInstaller's own notice). Only
# what PyInstaller alone requires belongs here: a library that a bundled
# library requires, as pyqtgraph does colorama, goes into the executable.
BUILD_ONLY = {
    "altgraph",
    "packaging",
    "pefile",
    "pyinstaller-hooks-contrib",
    "pywin32-ctypes",
    "setuptools",
}

_LICENSE_FILE = re.compile(r"(^|/)(licen[cs]e|copying|notice|authors)[^/]*$", re.IGNORECASE)

QT_NOTE = """\
Qt is used through PySide6 under the GNU Lesser General Public License
version 3 (LGPL-3.0). The Qt libraries are shipped as separate, unmodified
dynamic libraries in the application folder and can be replaced by the
user. Their source code is available from https://download.qt.io/ and
https://code.qt.io/. The full LGPL-3.0 and GPL-3.0 texts follow in the
PySide6 section.
"""


PYINSTALLER_NOTE = """\
Only PyInstaller's bootloader is part of the application. PyInstaller is
licensed under the GPL version 2 with a special exception that allows the
bootloader to be distributed with programs under any licence; the full
text, including the exception, follows.
"""


def locked_names() -> list[str]:
    names: list[str] = []
    for line in LOCK_FILE.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^([A-Za-z0-9_.-]+)==", line)
        if m:
            names.append(m.group(1))
    return names


def licence_of(dist: metadata.Distribution) -> str:
    meta = dist.metadata
    expr = meta.get("License-Expression")
    if expr:
        return expr
    classifiers = [
        c.split("::")[-1].strip()
        for c in meta.get_all("Classifier") or []
        if c.startswith("License ::")
    ]
    if classifiers:
        return "; ".join(classifiers)
    text = (meta.get("License") or "").strip()
    return text.splitlines()[0][:120] if text else "see the texts below"


def licence_texts(dist: metadata.Distribution) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for file in dist.files or []:
        name = str(file).replace("\\", "/")
        if ".dist-info/" not in name or not _LICENSE_FILE.search(name):
            continue
        try:
            text = file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            try:
                text = file.locate().read_text(encoding="latin-1")
            except OSError:
                continue
        out.append((name.split(".dist-info/", 1)[1], text.strip()))
    return out


def build() -> str:
    python_licence = Path(sys.base_prefix) / "LICENSE.txt"
    parts: list[str] = [
        "THIRD-PARTY NOTICES",
        "",
        "The LFS Race Engineer source code is distributed under the MIT License (see LICENSE.txt).",
        "The Oxanium font and the bundled software are distributed under their own licences.",
        "Credits for ideas and formats are in CREDITS.txt.",
        "",
        "=" * 78,
        "Live for Speed logo (LFS_logo_plain.png)",
        "© The Live for Speed developers. Excluded from the project's MIT licence.",
        "The About dialog uses the original logo from the official LFS_LOGO.zip pack.",
        "https://www.lfs.net/downloads",
        "",
        "=" * 78,
        "Oxanium variable font (Oxanium.ttf)",
        "Licence: SIL Open Font License 1.1",
        "https://github.com/google/fonts/tree/main/ofl/oxanium",
        "",
        "--- OFL.txt ---",
        "",
        FONT_LICENCE.read_text(encoding="utf-8-sig").rstrip(),
        "",
        "=" * 78,
        f"Python {sys.version.split()[0]}",
        "Licence: Python Software Foundation License Version 2",
        "https://docs.python.org/3/license.html",
        "",
        "--- Python LICENSE.txt ---",
        "",
        python_licence.read_text(encoding="utf-8-sig").rstrip(),
        "",
    ]
    missing: list[str] = []
    for name in locked_names():
        if name.lower() in BUILD_ONLY:
            continue
        try:
            dist = metadata.distribution(name)
        except metadata.PackageNotFoundError:
            missing.append(name)
            continue
        meta = dist.metadata
        urls = [u.split(",", 1)[-1].strip() for u in meta.get_all("Project-URL") or []]
        home = meta.get("Home-page") or (urls[0] if urls else "")
        parts += ["=" * 78, f"{meta['Name']} {dist.version}", f"Licence: {licence_of(dist)}"]
        if home:
            parts.append(home)
        parts.append("")
        if name.lower().startswith("pyside6"):
            parts += [QT_NOTE]
        if name.lower() == "pyinstaller":
            parts += [PYINSTALLER_NOTE]
        texts = licence_texts(dist)
        if not any(text for _, text in texts):
            raise SystemExit(f"third_party_notices: no licence text found for {name}")
        for filename, text in texts:
            parts += [f"--- {filename} ---", "", text, ""]
    if missing:
        raise SystemExit(
            "third_party_notices: not installed in this environment: " + ", ".join(missing)
        )
    return "\n".join(parts).rstrip() + "\n"


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(__doc__)
        return 2
    out = Path(argv[1])
    out.parent.mkdir(parents=True, exist_ok=True)
    text = build()
    out.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {out} ({len(text) // 1024} KB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
