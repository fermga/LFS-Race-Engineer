"""How many times the installer has been downloaded, and who visits the repository.

    python tools/site_stats.py

GitHub counts the downloads of each file of a release, and anybody can read them. It also counts the
visits to the pages of the repository in the last 14 days, for those who can write to it: that part
uses the GitHub command line (gh), if it is installed and signed in, and is left out otherwise.

GitHub does not count the visits to the website. GoatCounter does, when tools/build_site.py has the
name of the site in it: they are in its own panel.
"""

from __future__ import annotations

import json
import subprocess
import sys
import urllib.request
from collections.abc import Callable, Iterable, Mapping
from typing import Any

REPOSITORY = "fermga/LFS-Race-Engineer"
API = f"https://api.github.com/repos/{REPOSITORY}"


def releases() -> list[dict[str, Any]]:
    """Every published release, the newest first."""
    request = urllib.request.Request(
        f"{API}/releases?per_page=100",
        headers={"Accept": "application/vnd.github+json", "User-Agent": "lfs-race-engineer-tools"},
    )
    with urllib.request.urlopen(request, timeout=20) as answer:
        return json.load(answer)


def traffic(what: str) -> Any:
    """``views`` or ``popular/referrers`` of the repository, or None without gh or its permission."""
    try:
        done = subprocess.run(
            ["gh", "api", f"repos/{REPOSITORY}/traffic/{what}"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=30,
        )
        return json.loads(done.stdout) if done.returncode == 0 else None
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def installers(published: Iterable[Mapping[str, Any]]) -> list[tuple[str, str, int]]:
    """Version, day and downloads of the installer of each release that has one."""
    rows = []
    for release in published:
        counts = [a["download_count"] for a in release["assets"] if a["name"].endswith(".exe")]
        if counts:
            version = str(release["tag_name"]).removeprefix("v")
            rows.append((version, str(release["published_at"])[:10], sum(counts)))
    return rows


def report(published: Iterable[Mapping[str, Any]], ask: Callable[[str], Any]) -> str:
    rows = installers(published)
    lines = ["Downloads of the installer"]
    lines += [f"  {version:<10} {day}  {count:>7}" for version, day, count in rows]
    lines.append(f"  {'all':<10} {'':<10}  {sum(count for *_rest, count in rows):>7}")
    views = ask("views")
    if views is None:
        lines += ["", "Visits to the repository: sign in with gh to see them."]
        return "\n".join(lines)
    lines += [
        "",
        f"Visits to the repository, last 14 days: {views['count']} by {views['uniques']} people",
    ]
    lines += [
        f"  {row['referrer']:<24} {row['count']:>5}  ({row['uniques']} people)"
        for row in ask("popular/referrers") or ()
    ]
    return "\n".join(lines)


def main() -> int:
    try:
        published = releases()
    except (OSError, ValueError) as error:
        print(f"error: GitHub did not answer: {error}", file=sys.stderr)
        return 1
    print(report(published, traffic))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
