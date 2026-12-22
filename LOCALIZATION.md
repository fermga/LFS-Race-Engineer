# Language rollout for LFS Race Engineer

Product decision, 21 December 2026. The six target languages are Spanish,
English, French, German, Portuguese and Italian. English and Spanish are
available. Four translations are planned. Use the native names below in
the language selector. The implementation order is a proposal. Enable
each language once its translation and checks are complete.

| Priority | Locale | Reason and next action |
| --- | --- | --- |
| Maintain | Español (`es`) | Existing translation and [Spanish racing community](https://www.cesav.es/). Keep terminology consistent across views. |
| Maintain | English (`en`) | Source strings and fallback. Keep a complete manual and run the visual checks. |
| 1 | Français (`fr`) | Start with the terminology used by [LFS France](https://www.lfs.net/leagues/365-LFS-France---French-Leagues). Check accents, spacing around units and short flag labels. |
| 2 | Deutsch (`de`) | Test long compound words in the navigation, narrow overlay controls and mobile standings. |
| 3 | Português (`pt`) | Use one catalogue and one selector entry across regions. Review shared racing vocabulary, accents and abbreviations. |
| 4 | Italiano (`it`) | Check braking, grip and sector terminology in the manual, compact alerts and mobile standings. |

## What we measured

The [official translation list](https://www.lfs.net/lfs_translate/public_translation_viewer.php?sort=edit)
has 38 entries including regional variants. We found no public aggregate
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

The six-language scope follows the product decision above. Turkish and
Lithuanian appear only in the supporting observations. The sample is too
small and too concentrated in cruise servers to rank racing communities.
Future comparisons should cover several time zones and championship
events. Store only aggregates. Do not infer a player's language from
their country or add usage reporting to the application.

## Implementation and acceptance

1. Inventory source strings, channel labels and explanations, help, settings,
   formatting, Qt dialogs, the Observer page and the manual. The initial
   scope is roughly 900 interface strings plus channel dictionaries and a
   10,000-word English manual. Use one locale registry with explicit fallbacks
   and separate translation files. Keep English source keys stable.
2. Validate English and Spanish before adding French, German, Portuguese
   and Italian. Maintain a glossary for slip, grip, brake points, gaps, timing
   sectors and flags. Reuse unchanged translations between builds.
3. Check missing and unused entries, formatting placeholders, accelerators,
   accented text, plural forms and line wrapping. Run the existing
   translation and manual tests for every supported locale. Keep channel
   IDs, units, saved preferences, telemetry formats and CSV headers stable.
4. Review the same synthetic laps on desktop at 1280 × 720 and 1500 × 900,
   the overlay at minimum, normal and double size, and Observer on mobile
   and desktop. Confirm the bundled installer contains the catalogues and
   manuals. Have a fluent sim racer review each locale before enabling it.
