# Localization guide for LFS Race Engineer

The Windows installer, Studio, the overlay, Observer, the F1 channel
guide, the Shift+F1 manual and [the website](CONTRIBUTING.md#the-website)
support nine languages: the eight of 0.7.3 and Turkish, added in 0.8.0.
The two root READMEs cover English and Spanish and link to all nine
manuals.

## Languages and catalogues

Use the native names and two-letter codes from
[languages.py](src/lfs_telemetry/languages.py). The table gives file names
relative to the [Studio](src/lfs_telemetry/studio/),
[telemetry](src/lfs_telemetry/telemetry/) and
[manual](src/lfs_telemetry/data/docs/) directories.

| Menu label | Code | Studio | Channel text | Manual |
| --- | --- | --- | --- | --- |
| English | `en` | English source strings | `channels.py` and `channel_interpretations.py` | `MANUAL.en.md` |
| Español | `es` | `_ES` in `i18n.py` | `i18n_es.py` | `MANUAL.es.md` |
| Français | `fr` | `i18n_fr.py` | `i18n_fr.py` | `MANUAL.fr.md` |
| Deutsch | `de` | `i18n_de.py` | `i18n_de.py` | `MANUAL.de.md` |
| Italiano | `it` | `i18n_it.py` | `i18n_it.py` | `MANUAL.it.md` |
| Português | `pt` | `i18n_pt.py` | `i18n_pt.py` | `MANUAL.pt.md` |
| Русский | `ru` | `i18n_ru.py` | `i18n_ru.py` | `MANUAL.ru.md` |
| 简体中文 | `zh` | `i18n_zh.py` | `i18n_zh.py` | `MANUAL.zh.md` |
| Türkçe | `tr` | `i18n_tr.py` | `i18n_tr.py` | `MANUAL.tr.md` |

Studio uses the saved language, then the system language and finally
English. Restart Studio to apply a new choice. The Observer invitation
page starts with the first supported browser language and lets a guest
choose another. The main Observer page follows Studio.

Regional settings such as `en-US` resolve to the base language (`en`).
Chinese uses Simplified Chinese. Portuguese has one menu entry. For Qt's
own dialogs, `QT_TRANSLATIONS` maps `pt` to `qtbase_pt_BR.qm` and `zh` to
`qtbase_zh_CN.qm`. Keep the two-letter codes in application settings,
catalogues and manual names.

Turkish has two letters i: the dotted one keeps its dot in capitals
(i, İ) and the dotless one never has it (ı, I). Use `i18n.upper` for a
title shown in capitals. Keep the capital İ out of the headings of the
Turkish manual: its lower case is two characters (i and a combining
dot), and the manual window and the tests do not build the same anchor
from them, so a link to such a heading would break. Turkish also writes
the percent mark before the figure (%95), in the catalogues and in
Observer.

## Background on language selection

At the time of the survey, the
[official translation list](https://www.lfs.net/lfs_translate/public_translation_viewer.php?sort=edit)
had 38 entries including regional variants. We found no public aggregate
of the language selected in the game. The [registration form](https://www.lfs.net/register)
asks for country, which is an imperfect signal for language.

At 22:44:48 UTC on 21 December 2026 we counted 199 connections in
[LFS World, Online racers](https://www.lfsworld.net/?win=hosts&whichTab=online_racers).
For this estimate we used the following country groups. No player names,
IDs or raw rows are retained. The counts measure simultaneous connections
and cannot establish how many distinct people use a language.

| Potential language | Country groups in the sample | Count |
| --- | --- | ---: |
| Portuguese | Brazil 50, Portugal 9 | 59 |
| Turkish | Türkiye | 40 |
| Spanish | Argentina 6, Chile 6, Colombia 2, Spain 2, Uruguay 2, Mexico 1, Peru 1, Puerto Rico 1, Venezuela 1 | 22 |
| English | UK 7, Australia 6, US 5, Ireland 1, Trinidad and Tobago 1 | 20 |
| Lithuanian | Lithuania | 11 |
| French | France | 5 |
| German | Germany | 3 |
| Italian | Italy | 0 |
| Other or unassigned | Remaining country labels | 39 |

Cross-checking the server names in memory against [LFS online activity](https://www.lfs.net/online/activity)
at the same instant gave 163 connections on servers marked C (cruise), 29
on servers without C and 7 unmatched. Two servers accounted for 97 of 199.
Of those 29 outside marked cruise, Brazil had 7, Türkiye 5, Finland 4,
Germany 3 and Lithuania 1. This subset can also include drifting and
other activities. A second reading two minutes later still put Lithuania
at 11 connections overall. The two readings overlap and must never be added.

[Semrush's November 2026 estimates](https://es.semrush.com/website/lfs.net/overview/)
put Brazil at 22.71% and Türkiye at 12.88% of visits to lfs.net. Website
visits provide a separate signal with different biases. They cannot
identify the language used by drivers.

## How to read the sample

Turkish was added after this survey, where it was the second group.
Lithuanian appears only in the survey. The sample is too
small and too concentrated in cruise servers to rank racing communities.
Future comparisons should cover several time zones and championship
events. Store only aggregates. Do not infer a player's language from
their country or add usage reporting to the application.

## Implementation and acceptance

1. Register any new language in `src/lfs_telemetry/languages.py` and
   update the catalogue loaders in `studio/i18n.py` and
   `telemetry/channel_interpretations.py`. Keep English source keys stable.
2. Keep the Studio and telemetry catalogues, F1 help, Shift+F1 manual,
   Observer pairing and pit controls, installer messages and Qt catalogue
   allowlist in sync. Maintain consistent terms for slip, grip, braking,
   gaps, sectors and flags. Add the language to the three tables of
   `tests/test_docs.py` that have a row for each one (the name of the
   **Configure LFS…** entry, the names of the keys and the numbers written
   out in words): they fail for a language they do not list. The website
   needs its row in `LANGUAGES` of `tools/build_site.py`, its words in
   `tools/site/texts` and its captures in `docs/assets/img`.
3. Check missing and unused entries, formatting placeholders, accelerators
   and line wrapping. Check font coverage for accented Latin characters,
   the Turkish letters, Cyrillic and Simplified Chinese. Include Russian
   lap counts such as 1, 2, 5, 11 and 21 in plural tests, and Turkish
   capitals and percentages. Keep channel IDs, units, saved
   preferences, telemetry formats and CSV headers stable.
4. Review the same synthetic laps on desktop at 1280 × 720 and 1500 × 900,
   the overlay at minimum, normal and double size, and Observer on mobile
   and desktop. Confirm the bundled installer contains the catalogues and
   manuals. Ask a fluent sim racer to review the terminology before release.

Run the checks below from the repository root in the [development
environment](CONTRIBUTING.md#set-up). Install Node.js to exercise the
Observer scripts. Without Node.js, pytest skips those browser checks.

```powershell
python -m pytest tests/studio/test_i18n_complete.py tests/telemetry/test_channel_locales.py
python -m pytest tests/studio/test_help_menu.py tests/studio/test_help_dialog.py tests/test_docs.py
python -m pytest tests/test_observer_pairing.py tests/test_observer_pits.py
python -m pytest tests/test_site.py
```
