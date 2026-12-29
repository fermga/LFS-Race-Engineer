"""Build the website of the project: one page per language of the application, in docs/.

    python tools/build_site.py            write the pages
    python tools/build_site.py --check    exit 1 if the pages in docs/ are not what the sources give

GitHub Pages serves docs/. The page is tools/site/template.html, and tools/site/texts/<language>.json has
its words in each language (the keys of en.json are the list). The style sheet, the script, the typeface and
the pictures are in docs/assets and are not made here; a picture is docs/assets/img/<language>/<name>.webp.

In a text, [[words]] are words of the interface, written as the application shows them in that language,
and {em}words{/em} are emphasis. Everything else is plain text.

Only the standard library is used: the addresses to support the project are read from the source of the
About dialog, which is the one place where they are written.
"""

from __future__ import annotations

import ast
import html
import json
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCES = ROOT / "tools" / "site"
OUT = ROOT / "docs"
SITE_URL = "https://fermga.github.io/LFS-Race-Engineer/"
REPO_URL = "https://github.com/fermga/LFS-Race-Engineer"
ABOUT = ROOT / "src" / "lfs_telemetry" / "studio" / "widgets" / "about_dialog.py"

#: The languages of the application, in its order: code, tag for HTML and its own name.
LANGUAGES: dict[str, tuple[str, str]] = {
    "en": ("en", "English"),
    "es": ("es", "Español"),
    "fr": ("fr", "Français"),
    "de": ("de", "Deutsch"),
    "it": ("it", "Italiano"),
    "pt": ("pt", "Português"),
    "ru": ("ru", "Русский"),
    "zh": ("zh-Hans", "简体中文"),
    "tr": ("tr", "Türkçe"),
}
DEFAULT = "en"
#: The name of the site in GoatCounter, which counts its visits: NAME in https://NAME.goatcounter.com. It is
#: public. Empty, nothing is counted and the pages do not mention it.
COUNTER = "lfs-race-engineer"
#: The script of GoatCounter, in a version that never changes, and the signature that the browser demands of
#: it: the page offers a program and addresses to send money to, and no script from elsewhere may alter them.
#: Both are in https://www.goatcounter.com/help/countjs-versions.
COUNTER_SCRIPT = "https://gc.zgo.at/count.v5.js"
COUNTER_HASH = "sha384-atnOLvQb9t+jTSipvd75X2yginT4PjVbqDdlJAmxMm+wYElFmeR6EmLP5bYeoRVQ"
_UI = re.compile(r"\[\[(.+?)\]\]")
#: The space that French writes between these signs and their words.
_JOINT = re.compile(r"(?<=«) | (?=[:;?!»])")
_FIELD = re.compile(r"\{\{([a-z_]+)(?::([^}]*))?\}\}")


def donations() -> dict[str, str]:
    """The addresses that the About dialog shows, read from its source."""
    for node in ast.parse(ABOUT.read_text(encoding="utf-8")).body:
        targets = node.targets if isinstance(node, ast.Assign) else [getattr(node, "target", None)]
        if any(isinstance(target, ast.Name) and target.id == "DONATIONS" for target in targets):
            value = ast.literal_eval(node.value)  # type: ignore[attr-defined]
            return {str(name): str(address) for name, address in value.items()}
    raise LookupError("DONATIONS is not in about_dialog.py")


def texts(language: str) -> dict[str, str]:
    return json.loads((SOURCES / "texts" / f"{language}.json").read_text(encoding="utf-8"))


def plain(text: str) -> str:
    """A text for an attribute: without the marks, escaped."""
    text = _UI.sub(r"\1", text).replace("{em}", "").replace("{/em}", "")
    return html.escape(text, quote=True)


def rich(text: str) -> str:
    """A text for the page: escaped, with its marks as HTML."""
    text = html.escape(text, quote=False)
    text = _UI.sub(r'<b class="ui">\1</b>', text)
    text = text.replace("{em}", "<em>").replace("{/em}", "</em>")
    return _JOINT.sub("&nbsp;", text)


def webp_size(path: Path) -> tuple[int, int]:
    """Width and height of a WebP picture, from its header."""
    head = path.read_bytes()[:40]
    if head[:4] != b"RIFF" or head[8:12] != b"WEBP":
        raise ValueError(f"{path.name} is not a WebP picture")
    kind = head[12:16]
    if kind == b"VP8X":
        width = int.from_bytes(head[24:27], "little") + 1
        height = int.from_bytes(head[27:30], "little") + 1
    elif kind == b"VP8 ":
        width, height = (n & 0x3FFF for n in struct.unpack_from("<HH", head, 26))
    elif kind == b"VP8L":
        bits = int.from_bytes(head[21:25], "little")
        width, height = (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    else:
        raise ValueError(f"{path.name}: unknown WebP kind {kind!r}")
    return width, height


def picture(language: str, root: str, words: dict[str, str], spec: str) -> str:
    """``name|key of its description|eager or lazy|zoom`` as an <img>, of the language or, failing that, the default.

    With ``zoom`` it is a link to the picture itself: on a phone the captures are read by enlarging them.
    """
    name, alt_key, loading, zoom = [*spec.split("|"), ""][:4]
    folder = language if (OUT / "assets" / "img" / language / f"{name}.webp").is_file() else DEFAULT
    width, height = webp_size(OUT / "assets" / "img" / folder / f"{name}.webp")
    alt = plain(words[alt_key]) if alt_key else ""
    where = f"{root}assets/img/{folder}/{name}.webp"
    made = (
        f'<img src="{where}" alt="{alt}" width="{width}" height="{height}" '
        f'loading="{loading}" decoding="async">'
    )
    return f'<a href="{where}">{made}</a>' if zoom else made


def address(language: str, root: str = "") -> str:
    """Where the page of *language* is, from the root of the site."""
    return root + ("" if language == DEFAULT else f"{language}/")


def suggestion(language: str) -> str:
    """What the page in English says, in *language*, to whoever has a browser in it."""
    return f' data-suggest="{plain(texts(language)["suggest"])}"'


def counter() -> str:
    """The script that counts a visit. It goes after site.js, which says what it counts and when."""
    if not COUNTER:
        return ""
    return (
        f'\n<script src="{COUNTER_SCRIPT}" data-goatcounter="https://{COUNTER}.goatcounter.com/count" '
        f'integrity="{COUNTER_HASH}" crossorigin="anonymous" defer></script>'
    )


def page(language: str) -> str:
    words = texts(language)
    tag, name = LANGUAGES[language]
    root = "" if language == DEFAULT else "../"
    menu = "\n".join(
        f'        <li><a href="{address(code, root) or "./"}" lang="{other_tag}" hreflang="{other_tag}"'
        + (' aria-current="page"' if code == language else "")
        + (suggestion(code) if language == DEFAULT != code else "")
        + f">{other_name}</a></li>"
        for code, (other_tag, other_name) in LANGUAGES.items()
    )
    alternates = "\n".join(
        f'<link rel="alternate" hreflang="{other_tag}" href="{address(code, SITE_URL)}">'
        for code, (other_tag, _name) in LANGUAGES.items()
    )
    alternates += f'\n<link rel="alternate" hreflang="x-default" href="{SITE_URL}">'
    coins = "\n".join(
        f'      <div class="coin"><dt>{html.escape(coin)}</dt><dd><span>{html.escape(where)}</span>'
        f'<button type="button" data-copy="{html.escape(where, quote=True)}" '
        f'data-done="{plain(words["copied"])}">{rich(words["copy"])}</button></dd></div>'
        for coin, where in donations().items()
    )
    values = {
        "lang_tag": tag,
        "lang_name": name,
        "root": root,
        "home": root or "./",
        "site": SITE_URL,
        "url": address(language, SITE_URL),
        "repo": REPO_URL,
        "manual": f"{REPO_URL}/blob/main/src/lfs_telemetry/data/docs/MANUAL.{language}.md",
        "languages": menu,
        "alternates": alternates,
        "coins": coins,
        "counter": counter(),
        "privacy": rich(words["footer_privacy_counted" if COUNTER else "footer_privacy"]),
    }
    attribute = re.compile(r'="[^"<>]*$')

    def fill(match: re.Match[str]) -> str:
        kind, argument = match.group(1), match.group(2)
        if kind == "t":
            # Inside the quotes of an attribute the text goes plain.
            before = template[: match.start()]
            inside = bool(attribute.search(before[before.rfind("<") :]))
            return plain(words[argument]) if inside else rich(words[argument])
        if kind == "img":
            return picture(language, root, words, argument)
        return values[kind]

    template = (SOURCES / "template.html").read_text(encoding="utf-8")
    return _FIELD.sub(fill, template)


def target(language: str) -> Path:
    return OUT / address(language) / "index.html"


def main(argv: list[str]) -> int:
    check = "--check" in argv
    stale = []
    for language in LANGUAGES:
        made, where = page(language), target(language)
        if check:
            if not where.is_file() or where.read_text(encoding="utf-8") != made:
                stale.append(where.relative_to(ROOT).as_posix())
            continue
        where.parent.mkdir(parents=True, exist_ok=True)
        where.write_text(made, encoding="utf-8", newline="\n")
    if stale:
        print("not up to date, run tools/build_site.py:", ", ".join(stale), file=sys.stderr)
        return 1
    print(f"{len(LANGUAGES)} pages {'are up to date' if check else 'written'} in docs/")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
