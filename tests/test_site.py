"""The website in docs/: what it says is true, and what it links to is there."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from tests._shared import REPO, load_script

DOCS = REPO / "docs"
MANUALS = REPO / "src" / "lfs_telemetry" / "data" / "docs"
_WORDS = re.compile(r"\[\[(.+?)\]\]")


@pytest.fixture(scope="module")
def site():
    return load_script("tools/build_site.py")


@pytest.fixture(scope="module")
def texts(site) -> dict[str, dict[str, str]]:
    return {language: site.texts(language) for language in site.LANGUAGES}


class _Page(HTMLParser):
    """The links, pictures, anchors and visible words of a page."""

    def __init__(self, path: Path) -> None:
        super().__init__()
        self.links: list[str] = []
        self.ids: set[str] = set()
        self.pictures: list[dict[str, str | None]] = []
        self.copies: list[str | None] = []
        self.words: list[str] = []
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        given = dict(attrs)
        self.links += [given[name] for name in ("href", "src") if given.get(name)]
        if given.get("id"):
            self.ids.add(given["id"])
        if tag == "img":
            self.pictures.append(given)
        if "data-copy" in given:
            self.copies.append(given["data-copy"])

    def handle_data(self, data):
        self.words.append(data)


@pytest.fixture(scope="module")
def pages(site) -> dict[str, _Page]:
    return {language: _Page(site.target(language)) for language in site.LANGUAGES}


def test_the_pages_are_what_their_sources_give(site, capsys):
    """Whoever changes a text or the template builds the pages: python tools/build_site.py."""
    assert site.main(["--check"]) == 0, capsys.readouterr().err


def test_a_page_that_was_not_built_again_is_noticed(site, tmp_path, monkeypatch, capsys):
    shutil.copytree(DOCS, tmp_path / "docs")
    monkeypatch.setattr(site, "OUT", tmp_path / "docs")
    monkeypatch.setattr(site, "ROOT", tmp_path)
    old = tmp_path / "docs" / "fr" / "index.html"
    old.write_text(old.read_text(encoding="utf-8").replace("GitHub", "Github"), encoding="utf-8")
    assert site.main(["--check"]) == 1
    assert "docs/fr/index.html" in capsys.readouterr().err


def test_there_is_a_page_in_each_language_of_the_application_with_every_text(site, texts):
    pytest.importorskip("PySide6")
    from lfs_telemetry.studio.i18n import AVAILABLE_LANGS

    assert list(site.LANGUAGES) == list(AVAILABLE_LANGS)
    for language, own in texts.items():
        assert list(own) == list(texts["en"]), language
        assert all(text.strip() for text in own.values()), language
        same = [k for k, text in own.items() if language != "en" and text == texts["en"][k]]
        # Names and words that a language shares with English, never a sentence.
        assert all(len(texts["en"][key].split()) < 4 for key in same), (language, same)


def test_the_words_of_the_interface_are_the_ones_the_application_shows(texts):
    pytest.importorskip("PySide6")
    from lfs_telemetry.studio.i18n import tr

    def shown(word: str, language: str) -> str:
        key = "● CAPTURE" if word == "CAPTURE" else word
        return tr(key, language=language).removeprefix("● ")

    named = 0
    for key, english in texts["en"].items():
        words = _WORDS.findall(english)
        named += len(words)
        for language, own in texts.items():
            expected = sorted(shown(word, language) for word in words)
            assert sorted(_WORDS.findall(own[key])) == expected, (language, key)
    assert named > 15


def test_the_figures_on_the_page_are_those_of_the_application(site, texts):
    pytest.importorskip("PySide6")
    pytest.importorskip("pyqtgraph")
    from lfs_telemetry.studio.widgets.live_tab import _MODULES

    for language, own in texts.items():
        for key in ("door_driver_2", "d1_text"):
            assert re.search(rf"(?<!\d){len(_MODULES)}(?!\d)", own[key]), (language, key)
        assert own["hero_fine"].startswith(str(len(site.LANGUAGES))), language


def test_no_line_begins_with_a_sign_in_french(pages):
    """French writes a space before some signs, where a line could end."""
    loose = [text for text in pages["fr"].words if re.search(r"« | [:;?!»]", text)]
    assert loose == []
    assert sum(text.count("\u00a0") for text in pages["fr"].words) > 10


def test_every_link_leads_somewhere(site, pages):
    for language, page in pages.items():
        folder = site.target(language).parent
        for link in page.links:
            parts = urlsplit(link)
            if parts.scheme:
                assert parts.scheme == "https", link
                assert parts.netloc in ("github.com", "fermga.github.io"), link
            elif link.startswith("#"):
                assert link[1:] in page.ids, (language, link)
            else:
                there = (folder / parts.path).resolve()
                assert there.is_relative_to(DOCS), link
                assert (there / "index.html" if there.is_dir() else there).is_file(), link
        manual = f"/blob/main/src/lfs_telemetry/data/docs/MANUAL.{language}.md"
        assert (MANUALS / f"MANUAL.{language}.md").is_file()
        assert any(link.endswith(manual) for link in page.links), language


def test_each_language_shows_its_own_captures_and_describes_them(pages):
    for language, page in pages.items():
        captures = [p for p in page.pictures if str(p["src"]).endswith(".webp")]
        assert len(captures) == 11, language
        for picture in captures:
            assert f"/img/{language}/" in f"/{picture['src']}", (language, picture["src"])
            assert int(picture["width"]) == 1600 and int(picture["height"]) > 700
        # The two of the doors repeat others: they are decoration and say nothing.
        assert sum(not p["alt"] for p in captures) == 2, language


def test_the_addresses_to_support_the_project_are_those_of_about(site, pages):
    pytest.importorskip("PySide6")
    from lfs_telemetry.studio.widgets.about_dialog import DONATIONS

    assert site.donations() == dict(DONATIONS)
    for language, page in pages.items():
        assert page.copies == list(DONATIONS.values()), language
        assert all(address in page.words for address in DONATIONS.values()), language


def test_a_page_counts_visits_only_with_a_tracking_code_and_then_says_so(site, monkeypatch):
    counted, plain = "footer_privacy_counted", "footer_privacy"
    script, ident = "https://umami.example/script.js", "0f0f0f0f-1111-4222-8333-444444444444"
    for has_code, on_page, not_there in ((False, plain, counted), (True, counted, plain)):
        monkeypatch.setattr(site, "COUNTER_SCRIPT", script if has_code else "")
        monkeypatch.setattr(site, "COUNTER_ID", ident if has_code else "")
        for language in site.LANGUAGES:
            page, own = site.page(language), site.texts(language)
            assert site.rich(own[on_page]) in page and site.rich(own[not_there]) not in page
            assert ("Umami" in page) == has_code, language
            tags = re.findall(r"<script [^>]*data-website-id[^>]*>", page)
            assert len(tags) == has_code
            for tag in tags:
                assert f'src="{script}"' in tag and f'data-website-id="{ident}"' in tag
                # Not a preview on this computer, nor whoever asks not to be tracked.
                assert 'data-domains="fermga.github.io"' in tag
                assert 'data-do-not-track="true"' in tag


# ---- The script of the page, in Node.js with the little of a browser that it uses ----

_BROWSER = r"""
const assert = require("node:assert");
const asked = [], clicks = [];
const facts = {textContent: "Última versión · 64 bits", dataset: {version: "Versión {version}"}};
const link = {href: "latest", querySelector: () => facts, addEventListener: (_n, f) => clicks.push(f)};
const checksum = {href: "latest"};
const suggest = {hidden: true, append(a) { this.offer = a; }};
const languages = ["es", "fr"].map((l) => ({href: l + "/", lang: l, hreflang: l, dataset: {suggest: "in " + l}}));
const document = {
  documentElement: {lang: LANG},
  querySelector: (s) => (s === ".suggest" ? suggest : null),
  querySelectorAll: (s) => s.includes("installer") ? [link] : s.includes("checksum") ? [checksum]
    : s.includes("data-suggest") ? languages : [],
  createElement: () => ({}), addEventListener() {},
};
Object.defineProperty(globalThis, "navigator", {value: NAVIGATOR, configurable: true});
Object.assign(globalThis, {document, window: {}});
globalThis.fetch = async (url, how) => { asked.push([String(url), how]); return {ok: RELEASE !== null, json: async () => RELEASE}; };
"""
_FILES = "https://github.com/fermga/LFS-Race-Engineer/releases/download/v1.2.3/"
_RELEASE = {
    "tag_name": "v1.2.3",
    "assets": [
        {
            "name": "lfs-race-engineer-setup-1.2.3.exe",
            "size": 121 * 1024 * 1024,
            "browser_download_url": f"{_FILES}lfs-race-engineer-setup-1.2.3.exe",
        },
        {
            "name": "lfs-race-engineer-setup-1.2.3.exe.sha256",
            "size": 100,
            "browser_download_url": f"{_FILES}lfs-race-engineer-setup-1.2.3.exe.sha256",
        },
    ],
}


def _run(checks: str, *, release=_RELEASE, lang="es", nav=None):
    node = shutil.which("node")
    if not node:
        pytest.skip("Node.js is optional for testing the script of the website")
    given = {
        "LANG": lang,
        "NAVIGATOR": nav or {"languages": ["es-ES", "en"]},
        "RELEASE": release,
    }
    head = "".join(f"const {name} = {json.dumps(value)};\n" for name, value in given.items())
    script = (DOCS / "assets" / "site.js").read_text(encoding="utf-8")
    source = f"{head}{_BROWSER}{script}\nsetTimeout(() => {{ {checks} }}, 20);"
    subprocess.run([node, "-"], input=source.encode(), timeout=30, check=True)


def test_the_button_leads_to_the_installer_and_says_what_it_is():
    _run(
        "assert.strictEqual(link.href, RELEASE.assets[0].browser_download_url);"
        "assert.strictEqual(checksum.href, RELEASE.assets[1].browser_download_url);"
        "assert.strictEqual(facts.textContent, 'Versión 1.2.3 · 121 MB · 64 bits');"
    )


@pytest.mark.parametrize(
    "release",
    [
        None,
        {"tag_name": "v1.2.3", "assets": []},
        {
            "tag_name": "v1.2.3",
            "assets": [
                _RELEASE["assets"][0] | {"browser_download_url": "https://example.com/x.exe"}
            ],
        },
    ],
    ids=["no answer", "no installer yet", "a file from elsewhere"],
)
def test_without_an_installer_the_button_stays_on_the_page_of_the_release(release):
    _run(
        "assert.strictEqual(link.href, 'latest');"
        "assert.strictEqual(facts.textContent, 'Última versión · 64 bits');",
        release=release,
    )


@pytest.mark.parametrize("umami", ["works", "fails", "is not there"])
def test_a_download_is_counted_and_never_waits_for_the_counter(umami):
    _run(
        "const told = [];"
        f"if ({json.dumps(umami)} === 'works') window.umami = {{track: (...what) => told.push(what)}};"
        f"if ({json.dumps(umami)} === 'fails') window.umami = {{track: () => {{ throw Error('down'); }}}};"
        "assert.strictEqual(clicks[0]({preventDefault: () => assert.fail('held back')}), undefined);"
        f"assert.deepStrictEqual(told, {json.dumps([['download', {'language': 'es'}]] if umami == 'works' else [])});"
        "assert.ok(asked.every(([url]) => url.startsWith('https://api.github.com/')));"
    )


@pytest.mark.parametrize(
    ("lang", "wanted", "offer"),
    [
        ("en", ["fr-CA", "en"], "in fr"),
        ("en", ["ja", "es-419"], "in es"),
        ("en", ["en-GB", "es"], ""),
        ("en", ["ja"], ""),
        ("es", ["fr"], ""),
    ],
)
def test_the_english_page_offers_the_language_of_the_browser(lang, wanted, offer):
    _run(
        f"assert.strictEqual(suggest.offer?.textContent ?? '', {json.dumps(offer)});"
        f"assert.strictEqual(suggest.hidden, {json.dumps(not offer)});",
        lang=lang,
        nav={"languages": wanted},
    )


# ---- The figures for whoever maintains it ----


def test_the_downloads_are_added_up_by_version():
    stats = load_script("tools/site_stats.py")
    published = [
        {
            "tag_name": f"v{version}",
            "published_at": f"{day}T10:00:00Z",
            "assets": [
                {"name": f"setup-{version}.exe", "download_count": count},
                {"name": f"setup-{version}.exe.sha256", "download_count": 50},
            ],
        }
        for version, day, count in (("0.7.3", "2026-12-24", 8), ("0.5.0", "2026-10-01", 37))
    ] + [{"tag_name": "v0.4", "published_at": "2026-09-01T10:00:00Z", "assets": []}]
    answers = {
        "views": {"count": 40, "uniques": 19},
        "popular/referrers": [{"referrer": "lfs.net", "count": 12, "uniques": 9}],
    }
    text = stats.report(published, answers.get)
    assert stats.installers(published) == [("0.7.3", "2026-12-24", 8), ("0.5.0", "2026-10-01", 37)]
    assert re.search(r"all\s+45\b", text) and "0.4" not in text
    assert "40 by 19 people" in text and re.search(r"lfs\.net\s+12\s+\(9 people\)", text)
    assert "sign in with gh" in stats.report(published, lambda _what: None)
