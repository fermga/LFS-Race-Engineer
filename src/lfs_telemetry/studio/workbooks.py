"""Workbook / Worksheet / Component data model for the Telemetry tab.

MoTeC i2-inspired: a *Workbook* groups several *Worksheets* (tabs), and
each Worksheet hosts an ordered list of *Components*. A Component is a
self-contained visual (line graph, bar column, histogram, XY scatter,
gauge, track map, report) with its own list of channels and rendering
options. The Studio's Telemetry tab loads one Workbook at a time and
lets the user edit/save it.

This module is intentionally **pure data + I/O**: no Qt widgets, no
pyqtgraph. The studio widgets layer consumes the model and renders it.
That keeps the schema testable without booting the GUI.

Persistence
-----------
Workbooks live as JSON files under the user's writable config dir,
typically::

    %LOCALAPPDATA%/LFS Race Engineer/workbooks/*.json

Path is resolved via :func:`user_workbooks_dir`, which uses
``QStandardPaths.AppConfigLocation`` so it matches every other Studio
setting. A handful of read-only **built-in templates** ship inside the
package (see :func:`builtin_templates`); the user can clone any of them
into the writable dir to start tweaking.

A saved workbook is identified by its **file**, not by the ``name``
written inside it: the display name is the file stem. Names that are not
valid file names are adjusted when saving (:func:`workbook_filename`),
and the names of the built-in templates are reserved
(:func:`is_builtin_template_name`), so the list never shows two entries
that look the same.

Loading validates the shape of the file. Anything that is not a workbook
raises :class:`WorkbookError` with a message for the user; a component
of a type this version does not know is skipped so the rest still opens.
"""

from __future__ import annotations

import json
import logging
import re
import unicodedata
import uuid
from collections.abc import Iterable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from ..telemetry.constants import WHEEL_ORDER_CANON as _WHEELS

logger = logging.getLogger(__name__)

# Bump when an incompatible schema change is shipped. ``from_dict`` will
# reject anything newer than ``SCHEMA_VERSION``; older files are accepted
# (and silently up-converted in memory) so users don't lose their work.
SCHEMA_VERSION = 1

# Closed set of component types the renderer knows about. Files
# referencing an unknown type are loaded with the component dropped so
# the rest of the workbook still opens.
COMPONENT_TYPES: tuple[str, ...] = (
    "graph",  # line plot vs distance/time (overlay/normalize aware)
    "bar",  # per-wheel/per-channel column snapshot at cursor
    "gauge",  # single numeric/arc readout
    "histogram",  # 1-D distribution of a channel
    "xy",  # scatter of two channels (e.g. G-G)
    "trackmap",  # mini track map colour-coded by a channel
    "report",  # tabular summary (min/max/avg per sector)
)

# Hard cap on channels per component: above this the chart stack
# degrades. The channels dock and the component editor both enforce it.
MAX_CHANNELS_PER_COMPONENT = 8


class WorkbookError(ValueError):
    """A workbook file that cannot be used: unreadable, not JSON, wrong shape.

    The message is written for the user and names what is wrong.
    """


# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------


def _new_id() -> str:
    """Short, URL-safe component id (12 hex chars from uuid4)."""
    return uuid.uuid4().hex[:12]


@dataclass
class Component:
    """One visual on a worksheet."""

    type: str
    title: str
    channels: list[str] = field(default_factory=list)
    options: dict[str, Any] = field(default_factory=dict)
    id: str = field(default_factory=_new_id)

    def __post_init__(self) -> None:
        if self.type not in COMPONENT_TYPES:
            raise ValueError(
                f"unknown component type {self.type!r}; expected one of {COMPONENT_TYPES}"
            )
        if not isinstance(self.channels, list):
            raise TypeError("Component.channels must be a list[str]")
        if not all(isinstance(c, str) for c in self.channels):
            raise TypeError("Component.channels must contain only str")
        if not isinstance(self.options, dict):
            raise TypeError("Component.options must be a dict")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, raw: dict[str, Any], *, where: str = "component") -> Component:
        """Build a component from parsed JSON, checking every field's type.

        ``where`` locates the component in error messages. Raises
        :class:`WorkbookError` for a malformed entry and ``ValueError``
        for a well-formed one of an unknown ``type``.
        """
        if not isinstance(raw, dict):
            raise WorkbookError(f"{where} must be an object, not {_kind(raw)}")
        ctype = raw.get("type")
        if not isinstance(ctype, str):
            raise WorkbookError(f"{where}: 'type' must be text, not {_kind(ctype)}")
        title = raw.get("title")
        if title is None:
            title = ""
        if not isinstance(title, str):
            raise WorkbookError(f"{where}: 'title' must be text, not {_kind(title)}")
        channels = raw.get("channels")
        if channels is None:
            channels = []
        # A string is iterable: without this check "abc" loads as the
        # three channels 'a', 'b' and 'c'.
        if not isinstance(channels, list) or not all(isinstance(c, str) for c in channels):
            raise WorkbookError(f"{where}: 'channels' must be a list of channel names")
        options = raw.get("options")
        if options is None:
            options = {}
        if not isinstance(options, dict):
            raise WorkbookError(f"{where}: 'options' must be an object, not {_kind(options)}")
        ident = raw.get("id")
        if ident is not None and not isinstance(ident, str):
            raise WorkbookError(f"{where}: 'id' must be text, not {_kind(ident)}")
        return cls(
            type=ctype,
            title=title,
            channels=list(channels),
            options=dict(options),
            id=ident or _new_id(),
        )


@dataclass
class Worksheet:
    """A tab inside the workbook, holding an ordered list of components."""

    title: str
    components: list[Component] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "components": [c.to_dict() for c in self.components],
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any], *, where: str = "worksheet") -> Worksheet:
        """Build a worksheet from parsed JSON.

        A malformed entry raises :class:`WorkbookError`. A component of a
        type this version does not know is skipped with a warning, so a
        workbook saved by a newer version still opens.
        """
        if not isinstance(raw, dict):
            raise WorkbookError(f"{where} must be an object, not {_kind(raw)}")
        title = raw.get("title")
        if title is None:
            title = ""
        if not isinstance(title, str):
            raise WorkbookError(f"{where}: 'title' must be text, not {_kind(title)}")
        entries = raw.get("components")
        if entries is None:
            entries = []
        if not isinstance(entries, list):
            raise WorkbookError(f"{where}: 'components' must be a list, not {_kind(entries)}")
        comps: list[Component] = []
        for number, entry in enumerate(entries, start=1):
            spot = f"{where} {title!r}, component {number}"
            ctype = entry.get("type") if isinstance(entry, dict) else None
            if isinstance(ctype, str) and ctype not in COMPONENT_TYPES:
                logger.warning("Skipping %s: unknown component type %r", spot, ctype)
                continue
            comps.append(Component.from_dict(entry, where=spot))
        return cls(title=title, components=comps)


@dataclass
class Workbook:
    """Top-level container persisted to a single JSON file."""

    name: str
    worksheets: list[Worksheet] = field(default_factory=list)
    schema_version: int = SCHEMA_VERSION

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": int(self.schema_version),
            "name": self.name,
            "worksheets": [w.to_dict() for w in self.worksheets],
        }

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> Workbook:
        """Build a workbook from parsed JSON, or raise :class:`WorkbookError`.

        The result always carries the current ``SCHEMA_VERSION``: an
        older file is converted in memory and written back as current.
        """
        if not isinstance(raw, dict):
            raise WorkbookError(f"a workbook must be an object, not {_kind(raw)}")
        version = raw.get("schema_version", 1)
        # bool is an int in Python; "true" is not a version number.
        if isinstance(version, bool) or not isinstance(version, int) or version < 1:
            raise WorkbookError(f"'schema_version' must be a whole number from 1, not {version!r}")
        if version > SCHEMA_VERSION:
            raise WorkbookError(
                f"workbook schema_version {version} is newer than "
                f"supported {SCHEMA_VERSION}; please upgrade the app"
            )
        name = raw.get("name")
        if name is None:
            name = ""
        if not isinstance(name, str):
            raise WorkbookError(f"'name' must be text, not {_kind(name)}")
        sheets = raw.get("worksheets")
        if sheets is None:
            sheets = []
        if not isinstance(sheets, list):
            raise WorkbookError(f"'worksheets' must be a list, not {_kind(sheets)}")
        worksheets = [
            Worksheet.from_dict(entry, where=f"worksheet {number}")
            for number, entry in enumerate(sheets, start=1)
        ]
        # Ids identify a component; a copy-pasted block must not share one.
        seen: set[str] = set()
        for sheet in worksheets:
            for comp in sheet.components:
                while comp.id in seen:
                    comp.id = _new_id()
                seen.add(comp.id)
        return cls(name=name, worksheets=worksheets, schema_version=SCHEMA_VERSION)


def _kind(value: object) -> str:
    """Plain-language JSON type of ``value`` for error messages."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "true/false"
    if isinstance(value, (int, float)):
        return "a number"
    if isinstance(value, str):
        return "text"
    if isinstance(value, list):
        return "a list"
    if isinstance(value, dict):
        return "an object"
    return type(value).__name__


# ---------------------------------------------------------------------------
# JSON I/O
# ---------------------------------------------------------------------------

# Characters no Windows file name may contain, plus control characters.
# Letters of any alphabet are kept: "Suspensión" stays "Suspensión".
_UNSAFE_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]+')
# Device names Windows reserves, with or without an extension.
_RESERVED_STEMS = frozenset(
    {"CON", "PRN", "AUX", "NUL"}
    | {f"COM{i}" for i in range(1, 10)}
    | {f"LPT{i}" for i in range(1, 10)}
)
_MAX_STEM_LENGTH = 120


def workbook_filename(name: str) -> str:
    """File name (``<stem>.json``) under which a workbook called ``name`` is saved.

    The stem is ``name`` with the characters a file name cannot hold
    replaced by ``_``; it is also the display name of the saved workbook.
    """
    stem = unicodedata.normalize("NFC", name)
    stem = _UNSAFE_FILENAME_CHARS.sub("_", stem).strip(" .")[:_MAX_STEM_LENGTH].strip(" .")
    if not stem:
        stem = "workbook"
    if stem.split(".")[0].upper() in _RESERVED_STEMS:
        stem = f"_{stem}"
    return stem + ".json"


def load_workbook(path: Path) -> Workbook:
    """Parse a workbook JSON file into a :class:`Workbook` instance.

    Raises :class:`WorkbookError` when the file cannot be read, is not
    JSON or does not have the shape of a workbook.
    """
    path = Path(path)
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise WorkbookError(f"{path.name} cannot be read: {exc}") from exc
    try:
        raw = json.loads(text)
    except json.JSONDecodeError as exc:
        raise WorkbookError(f"{path.name} is not valid JSON: {exc}") from exc
    try:
        return Workbook.from_dict(raw)
    except WorkbookError as exc:
        raise WorkbookError(f"{path.name} is not a workbook: {exc}") from exc


def save_workbook(workbook: Workbook, path: Path) -> None:
    """Serialize *workbook* to *path* (parent dir is created on demand)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(workbook.to_dict(), indent=2, ensure_ascii=False)
    # Atomic-ish write: stage to .tmp then replace, so a crash mid-save
    # never leaves a half-written workbook on disk.
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(payload, encoding="utf-8")
    tmp.replace(path)


def user_workbooks_dir() -> Path:
    """Writable folder where user-saved workbooks live."""
    from .. import user_dirs

    return user_dirs.workbooks_dir()


def list_user_workbooks() -> list[Path]:
    """Return every ``*.json`` workbook found under the user dir, sorted."""
    folder = user_workbooks_dir()
    if not folder.exists():
        return []
    return sorted(p for p in folder.glob("*.json") if p.is_file())


def user_workbook_path(name: str) -> Path:
    """Where a user workbook called ``name`` is (or would be) stored."""
    return user_workbooks_dir() / workbook_filename(name)


def save_user_workbook(workbook: Workbook, path: Path | None = None) -> Path:
    """Save *workbook* under the user dir and return the file written.

    ``path`` is the file the workbook was loaded from; pass it to save
    back to that same file whatever ``workbook.name`` says. Without it
    the file is derived from the name (:func:`user_workbook_path`).
    """
    target = Path(path) if path is not None else user_workbook_path(workbook.name)
    save_workbook(workbook, target)
    return target


def delete_user_workbook(path: Path) -> None:
    """Delete a saved workbook. Only files of the user dir can be deleted."""
    path = Path(path)
    if path.resolve().parent != user_workbooks_dir().resolve():
        raise WorkbookError(f"{path.name} is not in the workbooks folder")
    path.unlink()


# ---------------------------------------------------------------------------
# Built-in templates
# ---------------------------------------------------------------------------


def tr(text: str) -> str:
    """A template's name or title in the language of the interface.

    The templates are built when they are asked for, so their titles can
    be in the user's language from the start (a workbook saved from one
    keeps them as its own). Imported here, and optional, because this
    module is also used without Qt: the text then stays in English.
    """
    try:
        from .i18n import tr as translate
    except ImportError:  # no PySide6: data model only
        return text
    return translate(text)


def _graph(
    title: str,
    channels: Iterable[str],
    *,
    overlay: bool = True,
    normalize: bool = False,
) -> Component:
    return Component(
        type="graph",
        title=title,
        channels=list(channels),
        options={"overlay": overlay, "normalize": normalize},
    )


def _bar(title: str, channels: Iterable[str], units: str = "") -> Component:
    return Component(
        type="bar",
        title=title,
        channels=list(channels),
        options={"units": units, "at_cursor": True},
    )


def _xy(title: str, x: str, y: str, *, color_by: str = "lap") -> Component:
    return Component(
        type="xy",
        title=title,
        channels=[x, y],
        options={"x": x, "y": y, "color_by": color_by},
    )


def _wheel_channels(pattern: str) -> list[str]:
    return [pattern.replace("*", wheel) for wheel in _WHEELS]


def _specialist_tabs() -> list[Worksheet]:
    """Group signals for joint inspection. Routine comparisons live in Analysis."""
    return [
        Worksheet(
            title=tr("Pedals"),
            components=[
                _graph(tr("Throttle + Brake"), ["throttle", "brake"]),
                _graph(tr("Pedal rates"), ["throttle_rate_per_s", "brake_rate_per_s"]),
                _graph(tr("Overlap and coasting"), ["overlap_brake_throttle", "coasting"]),
                _graph(tr("Braking with steering input"), ["trail_brake_intensity"]),
            ],
        ),
        Worksheet(
            title=tr("Contact"),
            components=[
                _graph(tr("Longitudinal slip"), _wheel_channels("wheel_*_slip_ratio")),
                _graph(tr("Slip angles"), _wheel_channels("wheel_*_tan_slip_angle")),
                _graph(tr("Tyre power loss"), _wheel_channels("tyre_work_w_*")),
                _bar(tr("Tyre air temperature"), _wheel_channels("wheel_*_air_temp_c"), units="°C"),
            ],
        ),
        Worksheet(
            title=tr("Loads"),
            components=[
                _graph(tr("Load transfer"), ["transfer_long_n_real", "transfer_lat_n_real"]),
                _graph(
                    tr("Load distribution"),
                    ["load_front_frac", "load_left_frac", "load_diag_fl_rr_frac"],
                ),
                _graph(
                    tr("Axle compression"),
                    ["susp_compression_front_avg_m", "susp_compression_rear_avg_m"],
                ),
                _graph(tr("Compression difference"), ["rake_compression_m"]),
            ],
        ),
        Worksheet(
            title=tr("Steering"),
            components=[
                _graph(tr("Front wheel angles"), ["wheel_FL_steer_rad", "wheel_FR_steer_rad"]),
                _graph(tr("Steering torque"), ["steer_torque_nm"]),
                _graph(tr("Steering rate"), ["steer_rate_rads"]),
                _graph(tr("Steering reversals"), ["steer_reversal_rate_hz"]),
            ],
        ),
        Worksheet(
            title=tr("Forces"),
            components=[
                _graph(tr("Longitudinal forces"), _wheel_channels("wheel_*_tyre_long_force_n")),
                _graph(tr("Lateral forces"), _wheel_channels("wheel_*_tyre_lat_force_n")),
                _xy(tr("G-G diagram"), x="accel_lat_mps2", y="accel_long_mps2"),
            ],
        ),
        Worksheet(
            title=tr("Drivetrain"),
            components=[
                _graph(tr("RPM"), ["rpm"], overlay=False),
                _graph(tr("Wheel rotation"), _wheel_channels("wheel_*_ang_vel_rads")),
                _graph(tr("Indicated and ground speed"), ["speed_ms", "ground_speed_ms"]),
                _graph(tr("Clutch"), ["clutch"], overlay=False),
            ],
        ),
    ]


def _builtin_titles() -> dict[str, str]:
    return {"Default": tr("Standard view"), "Blank": tr("Blank view")}


def builtin_template_names() -> list[str]:
    """Stable identifiers, independent of the language in which a view is shown."""
    return list(_builtin_titles())


def builtin_view_title(name: str) -> str:
    """Visible name of a built-in view."""
    return _builtin_titles()[name]


def is_builtin_template_name(name: str) -> bool:
    """Protect the built-in IDs and their visible names after filename cleanup."""
    wanted = workbook_filename(name.strip()).casefold()
    names = builtin_template_names()
    return any(
        wanted == workbook_filename(label).casefold()
        for key in names
        for label in (key, builtin_view_title(key))
    )


def builtin_template(name: str) -> Workbook:
    """Build fresh, editable copies. Only user views are saved to disk."""
    title = builtin_view_title(name)
    if name == "Blank":
        empty = Worksheet(title=tr("My charts"), components=[_graph(tr("Graph 1"), [])])
        return Workbook(name=title, worksheets=[empty])
    return Workbook(name=title, worksheets=_specialist_tabs())


def default_workbook() -> Workbook:
    """The workbook shown the first time the Telemetry tab opens."""
    return builtin_template("Default")


__all__ = [
    "COMPONENT_TYPES",
    "MAX_CHANNELS_PER_COMPONENT",
    "SCHEMA_VERSION",
    "Component",
    "Workbook",
    "WorkbookError",
    "Worksheet",
    "builtin_template",
    "builtin_template_names",
    "builtin_view_title",
    "default_workbook",
    "delete_user_workbook",
    "is_builtin_template_name",
    "list_user_workbooks",
    "load_workbook",
    "save_user_workbook",
    "save_workbook",
    "user_workbook_path",
    "user_workbooks_dir",
    "workbook_filename",
]
