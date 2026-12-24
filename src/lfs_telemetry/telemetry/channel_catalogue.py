"""Locale-independent rules for channel names and help text."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Generic, TypeVar

_T = TypeVar("_T")


@dataclass(frozen=True, slots=True)
class ChannelHelp(Generic[_T]):
    """Resolve the same channel families in every language, most specific first."""

    columns: dict[str, _T]
    suffixes: tuple[tuple[str, _T], ...]
    prefixes: tuple[tuple[str, _T], ...]
    groups: dict[str, _T]
    default: _T

    def lookup(self, column: str, group: str) -> _T:
        if column in self.columns:
            return self.columns[column]
        for suffix, value in self.suffixes:
            if column.endswith(suffix):
                return value
        for prefix, value in self.prefixes:
            if column.startswith(prefix):
                return value
        return self.groups.get(group, self.default)


@dataclass(frozen=True, slots=True)
class ChannelCatalogue:
    """Translated presentation metadata. The column codes and units stay in the registry."""

    groups: dict[str, str]
    labels: dict[str, str]
    descriptions: dict[str, str]
    headings: dict[str, str]
    explanations: ChannelHelp[str]
    focus: ChannelHelp[tuple[str, str]]
