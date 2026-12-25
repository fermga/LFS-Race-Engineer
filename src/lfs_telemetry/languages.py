"""Supported interface languages. This module is also available without Qt."""

from typing import Final

LANG_ENGLISH: Final = "en"
LANG_SPANISH: Final = "es"
LANG_FRENCH: Final = "fr"
LANG_GERMAN: Final = "de"
LANG_ITALIAN: Final = "it"
LANG_PORTUGUESE: Final = "pt"
LANG_RUSSIAN: Final = "ru"
LANG_CHINESE: Final = "zh"
LANG_TURKISH: Final = "tr"

# Native names keep the menu usable after an accidental language change.
LANGUAGE_NAMES: Final = {
    LANG_ENGLISH: "English",
    LANG_SPANISH: "Español",
    LANG_FRENCH: "Français",
    LANG_GERMAN: "Deutsch",
    LANG_ITALIAN: "Italiano",
    LANG_PORTUGUESE: "Português",
    LANG_RUSSIAN: "Русский",
    LANG_CHINESE: "简体中文",
    LANG_TURKISH: "Türkçe",
}
AVAILABLE_LANGS: Final = tuple(LANGUAGE_NAMES)

# Qt ships these two UI translations under territory-specific file names.
QT_TRANSLATIONS: Final = {LANG_PORTUGUESE: "pt_BR", LANG_CHINESE: "zh_CN"}
