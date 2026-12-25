"""Measure how alike the colours of a palette look, and tune them apart.

Marks that share a map or a chart have to be told apart at a glance,
also by readers who confuse red and green. The tool reads a palette from
a JSON file and lists its closest pairs. With ``--tune`` it searches the
ranges the file gives for the tones that keep every pair furthest apart.

Usage:
    python tools/colour_palette.py tools/palettes/map_arrows.json
    python tools/colour_palette.py tools/palettes/map_arrows.json --tune

Keys of the file:

``colours``
    One entry per colour. ``"#rrggbb"`` is a fixed colour. A colour to
    tune gives its ranges in OKLCH, each with a low and a high value:
    ``{"colour": "#rrggbb", "range": [[lightness], [chroma], [hue]]}``.
    The colour is the one in use and may be left out before the first
    tuning. A hue range may pass 360.
``views``
    Named lists of the colours that can appear side by side. Every pair
    inside a list is measured.
``apart``
    Optional pairs that never share a view and still must not be taken
    for each other.
``glance``
    Optional list of the colours read without a label. Its pairs count
    twice for colour-blind readers.
``surface``
    The colour behind the marks, for their contrast.
``contrast``
    Optional lowest contrast of a tuned colour on the surface. Default 3.

Distances are Euclidean in OKLab, times 100. Under 15, two colours are
hard to tell apart for anyone. Protanopia and deuteranopia are simulated
with the matrices of Machado, Oliveira and Fernandes (2009) at full
severity, where 8 is comfortable and 6 the least that works.
"""

from __future__ import annotations

import argparse
import functools
import itertools
import json
import math
import random
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

NORMAL_FLOOR = 15.0
WEAK_TARGET = 8.0
WEAK_FLOOR = 6.0

Box = tuple[tuple[float, float], tuple[float, float], tuple[float, float]]

_HEX = re.compile(r"#[0-9a-f]{6}")
_MACHADO = {
    "protan": (
        (0.152286, 1.052583, -0.204868),
        (0.114503, 0.786281, 0.099216),
        (-0.003882, -0.048116, 1.051998),
    ),
    "deutan": (
        (0.367322, 0.860646, -0.227968),
        (0.280085, 0.672501, 0.047413),
        (-0.011820, 0.042940, 0.968881),
    ),
}


def _linear(colour: str) -> tuple[float, float, float]:
    values = [int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    red, green, blue = (c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in values)
    return red, green, blue


@functools.cache
def seen(colour: str, kind: str | None = None) -> tuple[float, float, float]:
    """OKLab coordinates of a colour, as seen with normal or deficient vision."""
    red, green, blue = _linear(colour)
    if kind:
        red, green, blue = (
            max(0.0, min(1.0, row[0] * red + row[1] * green + row[2] * blue))
            for row in _MACHADO[kind]
        )
    long = (0.4122214708 * red + 0.5363325363 * green + 0.0514459929 * blue) ** (1 / 3)
    medium = (0.2119034982 * red + 0.6806995451 * green + 0.1073969566 * blue) ** (1 / 3)
    short = (0.0883024619 * red + 0.2817188376 * green + 0.6299787005 * blue) ** (1 / 3)
    return (
        0.2104542553 * long + 0.7936177850 * medium - 0.0040720468 * short,
        1.9779984951 * long - 2.4285922050 * medium + 0.4505937099 * short,
        0.0259040371 * long + 0.7827717662 * medium - 0.8086757660 * short,
    )


def distance(one: str, other: str, kind: str | None = None) -> float:
    """How far apart two colours look. 100 separates black from white."""
    return 100 * math.dist(seen(one, kind), seen(other, kind))


def weak(one: str, other: str) -> float:
    """The smaller distance under the two red-green deficiencies."""
    return min(distance(one, other, kind) for kind in _MACHADO)


@functools.cache
def luminance(colour: str) -> float:
    red, green, blue = _linear(colour)
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def contrast(one: str, other: str) -> float:
    """WCAG contrast ratio of two colours."""
    high, low = sorted((luminance(one), luminance(other)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def lch(colour: str) -> tuple[float, float, float]:
    """Lightness, chroma and hue in degrees of a colour, in OKLCH."""
    lightness, a, b = seen(colour)
    return lightness, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360


def from_lch(lightness: float, chroma: float, hue: float) -> str | None:
    """The sRGB colour at an OKLCH point, or None outside what a screen shows."""
    a, b = chroma * math.cos(math.radians(hue)), chroma * math.sin(math.radians(hue))
    long = (lightness + 0.3963377774 * a + 0.2158037573 * b) ** 3
    medium = (lightness - 0.1055613458 * a - 0.0638541728 * b) ** 3
    short = (lightness - 0.0894841775 * a - 1.2914855480 * b) ** 3
    channels = (
        4.0767416621 * long - 3.3077115913 * medium + 0.2309699292 * short,
        -1.2684380046 * long + 2.6097574011 * medium - 0.3413193965 * short,
        -0.0041960863 * long - 0.7034186147 * medium + 1.7076147010 * short,
    )
    if min(channels) < -0.0005 or max(channels) > 1.0005:
        return None
    out = []
    for value in channels:
        value = max(0.0, min(1.0, value))
        value = 12.92 * value if value <= 0.0031308 else 1.055 * value ** (1 / 2.4) - 0.055
        out.append(round(value * 255))
    return "#" + "".join(f"{value:02x}" for value in out)


def inside(colour: str, box: Box, slack: float = 0.004) -> bool:
    """Whether a colour lies in the ranges of a box. Rounding to sRGB needs the slack."""
    lightness, chroma, hue = lch(colour)
    (low_l, high_l), (low_c, high_c), (low_h, high_h) = box
    turn = slack * 360
    in_hue = any(low_h - turn <= hue + shift <= high_h + turn for shift in (-360, 0, 360))
    return (
        low_l - slack <= lightness <= high_l + slack
        and low_c - slack <= chroma <= high_c + slack
        and in_hue
    )


@dataclass(frozen=True)
class Spec:
    """A palette, the views its colours share and what the tuning may change."""

    colours: dict[str, str]
    views: dict[str, tuple[str, ...]]
    ranges: dict[str, Box] = field(default_factory=dict)
    apart: tuple[tuple[str, str], ...] = ()
    glance: tuple[str, ...] = ()
    surface: str = "#000000"
    floor: float = 3.0

    def names(self) -> list[str]:
        return list(dict.fromkeys([*self.colours, *self.ranges]))

    def pairs(self) -> list[tuple[str, str]]:
        """Every pair of colours that can be seen side by side, once."""
        found: dict[tuple[str, str], None] = {}
        for names in self.views.values():
            for pair in itertools.combinations(names, 2):
                found.setdefault(pair if pair[0] <= pair[1] else (pair[1], pair[0]))
        return list(found)


def _colour(value: object, where: str) -> str:
    if not isinstance(value, str) or not _HEX.fullmatch(value):
        raise ValueError(f"{where} must be a colour such as #1a2b3c")
    return value


def _box(value: object, name: str) -> Box:
    try:
        (low_l, high_l), (low_c, high_c), (low_h, high_h) = value  # type: ignore[misc]
        box = (
            (float(low_l), float(high_l)),
            (float(low_c), float(high_c)),
            (float(low_h), float(high_h)),
        )
    except (TypeError, ValueError):
        raise ValueError(f"the range of {name!r} must be three pairs of numbers") from None
    if any(low > high for low, high in box):
        raise ValueError(f"colour {name!r} has a range that starts above its end")
    return box


def parse(data: object) -> Spec:
    """Check a decoded palette file and return its Spec."""
    if not isinstance(data, dict) or not isinstance(data.get("colours"), dict):
        raise ValueError("the file needs a 'colours' table")
    colours: dict[str, str] = {}
    ranges: dict[str, Box] = {}
    for name, value in data["colours"].items():
        if isinstance(value, dict):
            if "range" not in value:
                raise ValueError(f"colour {name!r} needs a 'range'")
            ranges[name] = _box(value["range"], name)
            if "colour" in value:
                colours[name] = _colour(value["colour"], f"colour {name!r}")
        else:
            colours[name] = _colour(value, f"colour {name!r}")
    views = data.get("views")
    if not isinstance(views, dict) or not views:
        raise ValueError("the file needs at least one list under 'views'")
    every = {*colours, *ranges}

    def known(names: object, where: str) -> tuple[str, ...]:
        if not isinstance(names, list) or not all(name in every for name in names):
            raise ValueError(f"{where} must list colours of the file")
        return tuple(names)

    apart = []
    for pair in data.get("apart", []):
        names = known(pair, "every entry of 'apart'")
        if len(names) != 2:
            raise ValueError("every entry of 'apart' must be a pair")
        apart.append((names[0], names[1]))
    return Spec(
        colours=colours,
        views={str(name): known(names, f"view {name!r}") for name, names in views.items()},
        ranges=ranges,
        apart=tuple(apart),
        glance=known(data.get("glance", []), "'glance'"),
        surface=_colour(data.get("surface", "#000000"), "'surface'"),
        floor=float(data.get("contrast", 3.0)),
    )


def score(spec: Spec, palette: dict[str, str]) -> dict[str, float]:
    """The smallest distances of a palette. Higher is better for every key."""
    pairs = spec.pairs()
    glance = list(itertools.combinations(spec.glance, 2))
    far = float("inf")
    return {
        "views": min((distance(palette[a], palette[b]) for a, b in pairs), default=far),
        "apart": min((distance(palette[a], palette[b]) for a, b in spec.apart), default=far),
        "views_weak": min((weak(palette[a], palette[b]) for a, b in pairs), default=far),
        "glance_weak": min((weak(palette[a], palette[b]) for a, b in glance), default=far),
        "contrast": min(contrast(colour, spec.surface) for colour in palette.values()),
    }


def report(spec: Spec, palette: dict[str, str], closest: int = 8) -> str:
    """Describe a palette: its smallest distances and the pairs behind them."""
    totals = score(spec, palette)
    pairs = spec.pairs()

    def listing(candidates: list[tuple[str, str]], measure) -> str:
        ranked = sorted(candidates, key=lambda pair: measure(palette[pair[0]], palette[pair[1]]))
        return ", ".join(
            f"{a}-{b} {measure(palette[a], palette[b]):.1f}" for a, b in ranked[:closest]
        )

    lines = ["Colours:"]
    for name, colour in palette.items():
        lightness, chroma, hue = lch(colour)
        lines.append(
            f"  {name:<12} {colour}  L {lightness:.3f}  C {chroma:.3f}  h {hue:5.1f}"
            f"  contrast {contrast(colour, spec.surface):5.2f}"
        )
    lines += [
        f"Closest pair in a view: {totals['views']:.1f} (aim for {NORMAL_FLOOR:.0f} or more)",
        f"  {listing(pairs, distance)}",
    ]
    if spec.apart:
        lines += [
            f"Closest pair kept apart across views: {totals['apart']:.1f}",
            f"  {listing(list(spec.apart), distance)}",
        ]
    lines += [
        f"Closest pair in a view for colour-blind readers: {totals['views_weak']:.1f}"
        f" (aim for {WEAK_TARGET:.0f}, never under {WEAK_FLOOR:.0f})",
        f"  {listing(pairs, weak)}",
    ]
    if spec.glance:
        lines.append(f"Closest pair read at a glance, colour-blind: {totals['glance_weak']:.1f}")
    lines.append(f"Lowest contrast on {spec.surface}: {totals['contrast']:.2f}")
    return "\n".join(lines)


def _value(totals: dict[str, float]) -> float:
    views = min(totals["views"], 40.0)
    return (
        views
        + min(totals["apart"], views)
        + 0.5 * min(totals["glance_weak"], 25.0)
        + 0.5 * min(totals["views_weak"], 25.0)
    )


def tune(spec: Spec, *, seed: int = 7, rounds: int = 9000, restarts: int = 4) -> dict[str, str]:
    """Search the boxes of a Spec for the palette whose worst pair is furthest apart.

    Each restart begins at random colours and keeps every single-colour
    move that does not lower the result. The same seed gives the same palette.
    """
    rng = random.Random(seed)
    boxes = spec.ranges
    fixed = {name: colour for name, colour in spec.colours.items() if name not in boxes}
    if not boxes:
        return dict(fixed)

    def sample(box: Box, around: tuple[float, ...] | None = None, spread: float = 1.0):
        for _ in range(200):
            if around is None:
                point = tuple(rng.uniform(low, high) for low, high in box)
            else:
                point = tuple(
                    min(high, max(low, centre + rng.gauss(0, (high - low) * spread)))
                    for centre, (low, high) in zip(around, box, strict=True)
                )
            colour = from_lch(*point)
            if colour and contrast(colour, spec.surface) >= spec.floor:
                return point, colour
        return None

    best: dict[str, str] | None = None
    best_value = -math.inf
    for _ in range(restarts):
        points: dict[str, tuple[float, ...]] = {}
        palette = dict(fixed)
        for name, box in boxes.items():
            start = sample(box)
            if start is None:
                raise ValueError(
                    f"no colour of {name!r} reaches contrast {spec.floor} on the surface"
                )
            points[name], palette[name] = start
        current = _value(score(spec, palette))
        names = list(boxes)
        for step in range(rounds):
            name = rng.choice(names)
            move = sample(boxes[name], points[name], 0.25 * (1 - step / rounds) + 0.02)
            if move is None:
                continue
            trial = {**palette, name: move[1]}
            value = _value(score(spec, trial))
            if value >= current:
                current, palette = value, trial
                points[name] = move[0]
        if current > best_value:
            best, best_value = palette, current
    assert best is not None
    return {name: best[name] for name in spec.names()}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("palette", type=Path, help="JSON file with colours, views and ranges")
    ap.add_argument("--tune", action="store_true", help="search the ranges of the file")
    ap.add_argument("--seed", type=int, default=7, help="start of the search (default 7)")
    ap.add_argument("--rounds", type=int, default=9000, help="moves tried per restart")
    args = ap.parse_args(argv)
    try:
        spec = parse(json.loads(args.palette.read_text(encoding="utf-8")))
        if args.tune:
            palette = tune(spec, seed=args.seed, rounds=args.rounds)
        else:
            missing = [name for name in spec.names() if name not in spec.colours]
            if missing:
                raise ValueError(f"pass --tune to choose these colours: {', '.join(missing)}")
            palette = dict(spec.colours)
    except (OSError, ValueError) as exc:
        print(f"error: cannot use {args.palette}: {exc}", file=sys.stderr)
        return 1
    print(report(spec, palette))
    if args.tune:
        print("Tuned colours:")
        print(json.dumps({name: palette[name] for name in spec.ranges}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
