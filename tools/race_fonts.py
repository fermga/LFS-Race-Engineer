"""Draw the two typefaces of the project: Race Engineer Display and Race Engineer Clock.

Race Engineer Display is the squared, condensed bold of a race display. It
covers the Latin letters of Europe, Turkish and Russian. Race Engineer
Clock has the sloping seven segments of a stopwatch, for lap times.

Every outline is built here from boxes, slants and rounded corners. No
outline is traced, and no font or program file is read. To change a letter,
edit its drawing and build both files again:

    pip install fonttools skia-pathops
    python tools/race_fonts.py src/lfs_telemetry/data/fonts

The same drawings always give the same bytes. The application only needs
the two files, so neither package is a dependency of the project.
"""

from __future__ import annotations

import argparse
import math
import unicodedata
from pathlib import Path

if __name__ == "__main__":
    # Read before the other imports: --help needs neither package.
    options = argparse.ArgumentParser(description="Build the two typefaces of the project.")
    options.add_argument("folder", type=Path, help="where to write the two files")
    FOLDER = options.parse_args().folder

import pathops
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import newTable
from fontTools.ttLib.tables.ttProgram import Program

VERSION = "1.000"
# Fixed dates, in seconds since 1904, keep a rebuilt file identical.
DATE = 3_850_000_000

# All drawings use 1000 units per em. Heights of capitals, ascenders and small
# letters, and depth of descenders.
CAP, ASC, XH, DESC = 700, 722, 516, -156
LINE_TOP, LINE_BOTTOM = 930, -230
# Upright and flat strokes of capitals and digits, then of small letters.
S, T = 146, 124
s, t = 138, 112
# Outer and inner corner radii.
R, r = 104, 28
# Space on each side of a digit or sign, a capital and a small letter.
SIDE, SIDE_CAP, SIDE_SMALL = 35, 38, 42
# Widths of a digit, a capital and a small letter without that space.
W, C, L = 456, 456, 420
M = CAP / 2
# Length of the hook where an open stroke ends, and depth of the notch
# between the bowls of 3, 8 and B.
END, NOTCH = 72, 24
# A full stop.
P = 138


class Shape:
    """A closed path with the few operations a drawn letter needs."""

    def __init__(self, path: pathops.Path | None = None) -> None:
        self.path = pathops.Path() if path is None else path

    def _with(self, other: Shape, how: pathops.PathOp) -> Shape:
        return Shape(pathops.op(self.path, other.path, how))

    def __add__(self, other: Shape) -> Shape:
        return self._with(other, pathops.PathOp.UNION)

    def __sub__(self, other: Shape) -> Shape:
        return self._with(other, pathops.PathOp.DIFFERENCE)

    def __and__(self, other: Shape) -> Shape:
        return self._with(other, pathops.PathOp.INTERSECTION)

    def move(self, *matrix: float) -> Shape:
        out = pathops.Path()
        self.path.draw(TransformPen(out.getPen(), matrix))
        return Shape(out)

    def at(self, x: float, y: float = 0) -> Shape:
        return self.move(1, 0, 0, 1, x, y)

    def mirror(self, width: float) -> Shape:
        return self.move(-1, 0, 0, 1, width, 0)

    def flip(self, height: float) -> Shape:
        return self.move(1, 0, 0, -1, 0, height)

    def turn(self, width: float, height: float) -> Shape:
        return self.move(-1, 0, 0, -1, width, height)

    def scale(self, x: float, y: float) -> Shape:
        return self.move(x, 0, 0, y, 0, 0)

    @property
    def left(self) -> float:
        return self.path.bounds[0]

    @property
    def right(self) -> float:
        return self.path.bounds[2]


def poly(*points: tuple[float, float]) -> Shape:
    path = pathops.Path()
    pen = path.getPen()
    pen.moveTo(points[0])
    for point in points[1:]:
        pen.lineTo(point)
    pen.closePath()
    return Shape(path)


def box(
    x0: float,
    y0: float,
    x1: float,
    y1: float,
    bl: float = 0,
    br: float = 0,
    tr: float = 0,
    tl: float = 0,
) -> Shape:
    """A box. Each corner takes its own radius, drawn with two short curves."""
    path = pathops.Path()
    pen = path.getPen()
    bend = math.tan(math.pi / 8)

    def corner(x: float, y: float, radius: float, start: float) -> None:
        for a in (start, start + math.pi / 4):
            b = a + math.pi / 4
            mid = math.cos(a) - bend * math.sin(a), math.sin(a) + bend * math.cos(a)
            pen.qCurveTo(
                (x + radius * mid[0], y + radius * mid[1]),
                (x + radius * math.cos(b), y + radius * math.sin(b)),
            )

    pen.moveTo((x0 + bl, y0))
    pen.lineTo((x1 - br, y0))
    if br:
        corner(x1 - br, y0 + br, br, -math.pi / 2)
    pen.lineTo((x1, y1 - tr))
    if tr:
        corner(x1 - tr, y1 - tr, tr, 0)
    pen.lineTo((x0 + tl, y1))
    if tl:
        corner(x0 + tl, y1 - tl, tl, math.pi / 2)
    pen.lineTo((x0, y0 + bl))
    if bl:
        corner(x0 + bl, y0 + bl, bl, math.pi)
    pen.closePath()
    return Shape(path)


def pill(x0: float, y0: float, x1: float, y1: float, radius: float = R) -> Shape:
    """A box with four equal corners."""
    return box(x0, y0, x1, y1, radius, radius, radius, radius)


def slant(x0: float, y0: float, x1: float, y1: float, width: float) -> Shape:
    """A sloping stroke cut level at both ends. ``width`` is measured along the cut."""
    return poly((x0, y0), (x0 + width, y0), (x1 + width, y1), (x1, y1))


def ring(
    w: float,
    h: float,
    sw: float = S,
    st: float = T,
    q: tuple[float, ...] = (R, R, R, R),
    y: float = 0,
    inner: tuple[float, ...] = (r, r, r, r),
) -> Shape:
    """A closed stroke, ``sw`` wide at the sides and ``st`` at the top and bottom."""
    return box(0, y, w, y + h, *q) - box(sw, y + st, w - sw, y + h - st, *inner)


def notch(y: float, w: float, *, left: bool = False) -> Shape:
    """The small cut on the right, or on both sides, where two bowls meet."""
    out = poly((w + 1, y - NOTCH), (w + 1, y + NOTCH), (w - NOTCH, y))
    return out + poly((-1, y - NOTCH), (-1, y + NOTCH), (NOTCH, y)) if left else out


# fmt: off
# ---------------------------------------------------------------------------
# Digits, all equally wide
# ---------------------------------------------------------------------------
def digit_2() -> Shape:
    top = ring(W, CAP - M + T / 2, y=M - T / 2, inner=(0, r, r, r)) - box(-1, M - T / 2 - 1, S, CAP - T - END)
    low = box(0, 0, W - R, M + T / 2, tl=R) - box(S, T, W, M - T / 2, bl=r, tl=r)
    return top + low + box(0, 0, W, T)


def digit_4() -> Shape:
    x, bar = W - S - 54, 138
    body = poly((0, bar), (0, bar + T + 14), (x - 34, CAP), (x + S, CAP), (x + S, 0), (x, 0), (x, bar))
    return body - poly((S - 4, bar + T), (x, bar + T), (x, CAP - 176)) + box(x, bar, W, bar + T)


def digit_5() -> Shape:
    """Square on the left, unlike the S."""
    cup = ring(W, M + T / 2, q=(R, R, R, 0), inner=(r, r, r, 0)) - box(-1, T + END, S, M - T / 2)
    return cup + box(0, M - T / 2, S, CAP) + box(0, CAP - T, W, CAP)


def digit_6() -> Shape:
    hook = ring(W, CAP) - box(W - S - 1, -1, W + 1, CAP - T - END)
    return hook + ring(W, M + T / 2 + 14, q=(R, R, R, 0))


DIGITS = {
    "0": ring(W, CAP),
    "1": poly((232, 0), (232 + S, 0), (232 + S, CAP), (248, CAP), (82, 590), (82, 448), (232, 540)),
    "2": digit_2(),
    "3": (ring(W, CAP) - box(-1, T + END, S, CAP - T - END)) + box(120, M - T / 2, W - 40, M + T / 2) - notch(M, W),
    "4": digit_4(),
    "5": digit_5(),
    "6": digit_6(),
    "7": poly((0, CAP), (W, CAP), (W, CAP - T - 6), (246, 0), (246 - S - 14, 0), (W - S - 30, CAP - T), (0, CAP - T)),
    "8": ring(W, CAP) + box(S - 20, M - T / 2, W - S + 20, M + T / 2) - notch(M, W, left=True),
    "9": digit_6().turn(W, CAP),
}


# ---------------------------------------------------------------------------
# Capitals
# ---------------------------------------------------------------------------
def cap_s() -> Shape:
    turn = R + 40
    top = ring(C, M + T / 2, q=(turn, 0, R, turn), y=M - T / 2, inner=(r, 0, r, r))
    top -= box(C - S, M - T / 2 - 1, C + 1, CAP - T - END + 12)
    return top + top.turn(C, CAP)


def cap_p() -> Shape:
    y = 236
    return box(0, y, C, CAP, br=R, tr=R) - pill(S, y + T, C - S, CAP - T, r) + box(0, 0, S, CAP)


def cap_j() -> Shape:
    w = 392
    cup = box(0, 0, w, CAP, R, R) - box(S, T, w - S, CAP + 1, r, r)
    return cup - box(-1, T + END + 20, w - S, CAP + 1)


def vee(w: float, h: float, sw: float) -> Shape:
    return poly((0, h), (sw, h), (w / 2, h * 0.22), (w - sw, h), (w, h), (w / 2 + sw * 0.56, 0), (w / 2 - sw * 0.56, 0))


def double_vee(w: float, h: float, sw: float) -> Shape:
    q = w / 4
    return poly(
        (0, h), (sw, h), (q + 12, h * 0.27), (2 * q - sw * 0.44, h), (2 * q + sw * 0.44, h), (3 * q - 12, h * 0.27),
        (w - sw, h), (w, h), (3 * q + sw * 0.55, 0), (3 * q - sw * 0.5, 0), (2 * q, h * 0.60), (q + sw * 0.5, 0),
        (q - sw * 0.55, 0),
    )


def arms(w: float, h: float, sw: float, low: float, high: float) -> Shape:
    """The two arms of a K beside an upright of width ``sw``."""
    a = sw * 1.2
    up = slant(sw * 0.35, low, w - a, h, a)
    down = slant(w + 8 - a * 1.03, 0, sw * 0.72, high, a * 1.03)
    return (up + down) & box(sw / 2, 0, w + 10, h)


CAPITALS = {
    "A": box(0, 0, C, CAP, tr=R + 34, tl=R + 34) - box(S, -1, C - S, CAP - T, tr=r + 14, tl=r + 14)
    + box(S - 9, 178, C - S + 9, 178 + T - 6),
    "B": box(0, 0, C, CAP, br=R, tr=R) - pill(S, T, C - S, M - T / 2 + 6, r) - pill(S, M + T / 2, C - S, CAP - T, r) - notch(M, C),
    "C": ring(C, CAP) - box(C - S - 1, T + END, C + 1, CAP - T - END),
    "D": box(0, 0, C, CAP, br=R + 26, tr=R + 26) - box(S, T, C - S, CAP - T, r, r + 18, r + 18, r),
    "E": box(0, 0, S, CAP) + box(0, 0, 386, T) + box(0, M - T / 2 + 6, 356, M + T / 2) + box(0, CAP - T, 386, CAP),
    "F": box(0, 0, S, CAP) + box(0, M - T / 2 - 8, 350, M + T / 2 - 14) + box(0, CAP - T, 380, CAP),
    "G": ring(C, CAP) - box(C - S - 1, M, C + 1, CAP - T - END) + box(C * 0.5, M - T / 2 + 10, C, M + T / 2),
    "H": box(0, 0, S, CAP) + box(C - S, 0, C, CAP) + box(0, M - T / 2, C, M + T / 2),
    "I": box(0, 0, S, CAP),
    "J": cap_j(),
    "K": box(0, 0, S, CAP) + arms(452, CAP, S, 232, 452),
    "L": box(0, 0, S, CAP) + box(0, 0, 374, T),
    "M": box(0, 0, S - 6, CAP) + box(606 - S + 6, 0, 606, CAP)
    + poly((0, CAP), (146, CAP), (303, 372), (460, CAP), (606, CAP), (606, CAP - 196), (361, 150), (245, 150), (0, CAP - 196)),
    "N": box(0, 0, S - 6, CAP) + box(466 - S + 6, 0, 466, CAP) + poly((0, CAP), (150, CAP), (466, 0), (316, 0)),
    "O": ring(C, CAP),
    "P": cap_p(),
    "Q": ring(C, CAP) + box(C / 2 - 8, -92, C / 2 - 8 + S * 0.92, T + 66),
    "R": cap_p() + (slant(C + 6 - S * 1.12, 0, 176, 300, S * 1.12) & box(0, 0, C + 10, 300)),
    "S": cap_s(),
    "T": box(0, CAP - T, 424, CAP) + box(212 - S / 2, 0, 212 + S / 2, CAP),
    "U": box(0, 0, C, CAP, R, R) - box(S, T, C - S, CAP + 1, r, r),
    "V": vee(478, CAP, S * 1.12),
    "W": double_vee(694, CAP, S * 1.02),
    "X": slant(0, 0, 468 - S * 1.2, CAP, S * 1.2) + slant(468 - S * 1.2, 0, 0, CAP, S * 1.2),
    "Y": poly((0, CAP), (S * 1.1, CAP), (235, 424), (470 - S * 1.1, CAP), (470, CAP), (308, 262), (308, 0), (162, 0), (162, 262)),
    "Z": box(0, CAP - T, 420, CAP) + box(0, 0, 420, T) + slant(0, T - 1, 420 - S * 1.24, CAP - T + 1, S * 1.24),
}


# ---------------------------------------------------------------------------
# Small letters
# ---------------------------------------------------------------------------
def bowl(q: tuple[float, ...] = (R, R, R, R), w: float = L) -> Shape:
    return ring(w, XH, s, t, q)


def small_s() -> Shape:
    w, m = 386, XH / 2
    top = ring(w, m + t / 2, s, t, y=m - t / 2, inner=(r, 0, r, r)) - box(w - s, m - t / 2 - 1, w + 1, XH - t - 46)
    low = ring(w, m + t / 2, s, t, inner=(r, r, r, 0)) - box(-1, t + 46, s, m + t / 2 + 1)
    return top + low


ARCH = box(0, 0, L, XH, tr=R) - box(s, -1, L - s, XH - t, tr=r, tl=r)
CUP = ARCH.turn(L, XH)
# The end of a g or a y below the line.
TAIL = box(20, DESC, L, XH, bl=22, br=R) - box(19, DESC + t - 4, L - s, XH + 1, br=r)
DOT = box(0, XH + 62, s, XH + 62 + t)
DOTLESS_I = box(0, 0, s, XH)

SMALL = {
    "a": bowl((R, 0, 0, R)),
    "b": bowl((0, R, R, 0)) + box(0, 0, s, ASC),
    "c": bowl(w=394) - box(394 - s - 1, t + 50, 395, XH - t - 50),
    "d": bowl((R, 0, 0, R)) + box(L - s, 0, L, ASC),
    "e": bowl() - box(L - s - 1, t + 40, L + 1, 214) + box(s - 10, 206, L, 206 + t * 0.82) - box(L - s, t + 40, L + 1, 206),
    "f": box(64, 0, 64 + s, ASC, tl=R) + box(64, ASC - t, 296, ASC, tl=R) + box(0, XH - t, 284, XH),
    "g": bowl((R, 0, 0, R)) + TAIL,
    "h": ARCH + box(0, 0, s, ASC),
    "i": DOTLESS_I + DOT,
    # The hook reaches under the letter before it.
    "j": (box(-86, DESC, s, XH, bl=22, br=R) - box(-87, DESC + t - 4, 0, XH + 1, br=r)) + DOT,
    "k": box(0, 0, s, ASC) + arms(414, XH, s, 128, 340),
    "l": box(0, 0, s, ASC, bl=R) + box(0, 0, s + 62, t, bl=R),
    "m": box(0, 0, 628, XH, tr=R) - box(s, -1, 318 - s / 2, XH - t, tr=r, tl=r) - box(310 + s / 2, -1, 628 - s, XH - t, tr=r, tl=r),
    "n": ARCH,
    "o": bowl(),
    "p": bowl((0, R, R, 0)) + box(0, DESC, s, XH),
    "q": bowl((R, 0, 0, R)) + box(L - s, DESC, L, XH),
    "r": box(0, 0, s, XH) + box(0, XH - t, 286, XH, tr=34),
    "s": small_s(),
    "t": box(58, 0, 58 + s, XH + 128, bl=R) + box(58, 0, 292, t, bl=R) + box(0, XH - t, 288, XH),
    "u": CUP,
    "v": vee(424, XH, s * 1.14),
    "w": double_vee(632, XH, s * 1.02),
    "x": slant(0, 0, 420 - s * 1.24, XH, s * 1.24) + slant(420 - s * 1.24, 0, 0, XH, s * 1.24),
    "y": CUP + TAIL,
    "z": box(0, XH - t, 372, XH) + box(0, 0, 372, t) + slant(0, t - 1, 372 - s * 1.26, XH - t + 1, s * 1.26),
}


# ---------------------------------------------------------------------------
# Signs
# ---------------------------------------------------------------------------
STOP = box(0, 0, P, P - 8)
COMMA = poly((0, P - 8), (P, P - 8), (P, 10), (64, -118), (0, -118), (36, 0), (0, 0))
TICK = poly((0, CAP), (112, CAP), (94, 452), (18, 452))
MINUS = box(0, M - T / 2 + 6, 318, M + T / 2 - 6)
PLUS = box(0, M - 53, 366, M + 53) + box(125, M - 183, 241, M + 183)
LESS = poly((0, 306), (0, 400), (342, 560), (342, 438), (142, 353), (342, 268), (342, 146))
WAVE = poly(
    (0, 14), (0, 74), (62, 134), (142, 134), (206, 92), (240, 92), (252, 134), (326, 134),
    (326, 76), (264, 14), (188, 14), (124, 56), (88, 56), (76, 14),
)
OPEN_ROUND = box(0, -96, 232, CAP + 60, 108, 0, 0, 108) - box(124, 10, 260, CAP - 46, 40, 0, 0, 40)
OPEN_SQUARE = box(0, -96, 238, CAP + 60) - box(124, 0, 260, CAP - 36)
OPEN_CURLY = (
    box(84, -96, 270, CAP + 60, 70, 0, 0, 70) - box(200, 0, 271, CAP - 36)
    + poly((0, 332 - 46), (0, 332 + 46), (85, 332 + 92), (85, 332 - 92)) - poly((201, 332 - 50), (201, 332 + 50), (130, 332))
)
CHEVRON = poly((0, 258), (116, 452), (244, 452), (128, 258), (244, 64), (116, 64))
ARROW = box(0, M - 48, 330, M + 48) + poly((276, 130), (276, 570), (560, M))
RISE = box(172, 0, 268, 420) + poly((0, 372), (440, 372), (220, 680))
TINY_RING = ring(236, 306, 84, 74, (62, 62, 62, 62))
QUESTION = (
    ring(420, 414, y=CAP - 414, inner=(0, r, r, r)) - box(-1, 0, S, CAP - T - END) - box(-1, CAP - 415, 138, CAP - 414 + T)
    + box(138, 196, 138 + S, CAP - 414 + T, tl=60) + box(139, 0, 137 + S, P - 8)
)
EXCLAMATION = poly((0, CAP), (S, CAP), (S - 16, 224), (16, 224)) + box(1, 0, S - 1, P - 8)

SIGNS = {
    ".": STOP,
    ",": COMMA,
    ":": STOP.at(0, 54) + STOP.at(0, 372),
    ";": COMMA + STOP.at(0, 372),
    "…": STOP + STOP.at(238) + STOP.at(476),
    "·": box(0, M - 65, P, M + 65),
    "•": pill(0, M - 104, 208, M + 104, 60),
    "●": pill(0, M - 200, 400, M + 200, 200),
    "■": box(0, M - 210, 420, M + 210),
    "▲": poly((0, 110), (480, 110), (240, 570)),
    "▼": poly((0, 570), (480, 570), (240, 110)),
    "/": slant(0, 0, 262, CAP, 132),
    "\\": slant(262, 0, 0, CAP, 132),
    "|": box(0, -120, 104, CAP + 60),
    "-": MINUS,
    "−": MINUS,
    "–": box(0, M - T / 2 + 6, 420, M + T / 2 - 6),
    "—": box(0, M - T / 2 + 6, 640, M + T / 2 - 6),
    "_": box(0, -110, 420, -20),
    "+": PLUS,
    "±": PLUS.at(0, 74) + box(0, 20, 366, 116),
    "×": poly((0, 238), (84, 154), (183, 253), (282, 154), (366, 238), (267, 337), (366, 436), (282, 520), (183, 421), (84, 520), (0, 436), (99, 337)),
    "=": box(0, 414, 360, 510) + box(0, 206, 360, 302),
    "<": LESS,
    ">": LESS.mirror(342),
    "≤": LESS.at(0, 60) + box(0, 60, 342, 156),
    "≥": LESS.mirror(342).at(0, 60) + box(0, 60, 342, 156),
    "~": WAVE.scale(1.15, 1.1).at(0, 276),
    "≈": WAVE.scale(1.15, 1.1).at(0, 190) + WAVE.scale(1.15, 1.1).at(0, 368),
    "^": poly((0, 430), (122, CAP), (254, CAP), (376, 430), (250, 430), (188, 562), (126, 430)),
    "%": TINY_RING.at(0, CAP - 306) + TINY_RING.at(404) + slant(124, 0, 404, CAP, 108),
    "°": ring(232, 232, 72, 66, (62, 62, 62, 62)).at(0, CAP - 232),
    "º": ring(236, 262, 78, 66, (56, 56, 56, 56)).at(0, CAP - 262) + box(0, 350, 236, 404),
    "ª": ring(236, 262, 78, 66, (56, 0, 0, 56)).at(0, CAP - 262) + box(0, 350, 236, 404),
    "²": DIGITS["2"].scale(0.56, 0.56).at(0, CAP * 0.44),
    "³": DIGITS["3"].scale(0.56, 0.56).at(0, CAP * 0.44),
    "!": EXCLAMATION,
    "¡": EXCLAMATION.turn(S, XH),
    "?": QUESTION,
    "¿": QUESTION.turn(420, XH),
    "'": TICK,
    '"': TICK + TICK.at(168),
    "’": COMMA.at(0, CAP - P + 8),
    "‘": COMMA.turn(P, CAP - 118),
    "”": (COMMA + COMMA.at(192)).at(0, CAP - P + 8),
    "“": (COMMA + COMMA.at(192)).turn(P + 192, CAP - 118),
    "‚": COMMA,
    "„": COMMA + COMMA.at(192),
    "‹": CHEVRON,
    "›": CHEVRON.mirror(244),
    "«": CHEVRON + CHEVRON.at(200),
    "»": (CHEVRON + CHEVRON.at(200)).mirror(444),
    "(": OPEN_ROUND,
    ")": OPEN_ROUND.mirror(232),
    "[": OPEN_SQUARE,
    "]": OPEN_SQUARE.mirror(238),
    "{": OPEN_CURLY,
    "}": OPEN_CURLY.mirror(270),
    "→": ARROW,
    "←": ARROW.mirror(560),
    "↑": RISE,
    "↓": RISE.flip(CAP),
    "#": box(0, 424, 486, 520) + box(0, 180, 486, 276) + slant(76, 0, 146, CAP, 108) + slant(280, 0, 350, CAP, 108),
    "*": box(116, 420, 210, CAP) + poly((14, 588), (60, 668), (312, 532), (266, 452)) + poly((312, 588), (266, 668), (14, 532), (60, 452)),
    "&": ring(400, 336, S - 14, T - 12).at(26, CAP - 336) + (ring(456, 420, S - 10, T - 6) - box(300, 214, 457, 421))
    + slant(340, 0, 190, 330, 160),
    "@": ring(640, 800, 92, 84, (130, 130, 130, 130), y=-120, inner=(56, 56, 56, 56)) - box(500, -35, 641, 104)
    + ring(268, 356, 88, 76, (70, 0, 0, 70)).at(180, 104) + box(360, 104, 548, 180),
    "€": (ring(C, CAP) - box(C - S - 1, T + END, C + 1, CAP - T - END)).at(74) + box(0, 386, 300, 460) + box(0, 240, 300, 314),
    "$": cap_s() + box(C / 2 - 54, -88, C / 2 + 54, 40) + box(C / 2 - 54, CAP - 40, C / 2 + 54, CAP + 88),
    "№": CAPITALS["N"] + ring(222, 286, 80, 68, (56, 56, 56, 56)).at(516, CAP - 286) + box(516, 318, 738, 378),
    "Δ": poly((0, 0), (536, 0), (352, CAP), (184, CAP)) - poly((168, T), (368, T), (268, 532)),
    "µ": CUP + box(0, DESC, s, XH),
}
SIGNS["μ"] = SIGNS["µ"]


# ---------------------------------------------------------------------------
# Accents
# ---------------------------------------------------------------------------
ACUTE = poly((0, 0), (72, 146), (212, 146), (108, 0))
MARKS = {
    "acute": ACUTE,
    "grave": ACUTE.mirror(212),
    "circumflex": poly((0, 0), (92, 146), (220, 146), (312, 0), (204, 0), (156, 74), (108, 0)),
    "caron": poly((0, 146), (92, 0), (220, 0), (312, 146), (204, 146), (156, 72), (108, 146)),
    "dieresis": box(0, 8, 112, 124) + box(172, 8, 284, 124),
    "dot": box(0, 8, 126, 126),
    "tilde": WAVE,
    "macron": box(0, 24, 300, 112),
    "ring": ring(206, 178, 62, 52, (58, 58, 58, 58)).at(0, -28),
    "breve": box(0, 0, 280, 146, 84, 84) - box(84, 74, 196, 150, 30, 30),
    "double": ACUTE.scale(0.86, 1) + ACUTE.scale(0.86, 1).at(196),
}
ACCENTED = {
    "acute": "áéíóúýńśźćĺŕÁÉÍÓÚÝŃŚŹĆĹŔ",
    "grave": "àèìòùÀÈÌÒÙ",
    "circumflex": "âêîôûÂÊÎÔÛ",
    "dieresis": "äëïöüÿÄËÏÖÜŸ",
    "tilde": "ãõñÃÕÑ",
    "macron": "āēīōūĀĒĪŌŪ",
    "ring": "åÅůŮ",
    "caron": "čšžěřňČŠŽĚŘŇĎŤ",
    "breve": "ğĞăĂ",
    "double": "őűŐŰ",
    "dot": "İżŻėĖ",
}
CEDILLA = poly(
    (44, 20), (140, 20), (126, -44), (176, -44), (176, -168), (138, -196),
    (0, -196), (0, -122), (84, -122), (84, -104), (22, -104),
)
OGONEK = poly((-96, 10), (0, 10), (-34, -74), (34, -74), (34, -156), (-126, -156), (-126, -84))
COMMA_BELOW = poly((0, -52), (112, -52), (52, -196), (-34, -196))


def marked(letter: Shape, mark: str, height: float) -> Shape:
    """Centre a mark over a letter ``height`` units tall."""
    accent = MARKS[mark]
    centre = (letter.left + letter.right - accent.left - accent.right) / 2
    return letter + accent.at(centre, height + 52)


# ---------------------------------------------------------------------------
# Russian: one set of instructions for the capital and the small letter
# ---------------------------------------------------------------------------
def cyrillic_forms(h: float, w: float, a: float, b: float, foot: float) -> dict[str, Shape]:
    """Letters ``h`` tall and ``w`` wide with strokes ``a`` and ``b``. Spurs reach ``foot``."""
    m, k, top, wide = h / 2, a * 0.72, h * 0.44, w * 1.4
    soft = box(0, 0, w, m + b * 0.62, br=R, tr=R) - pill(a, b, w - a, m - b * 0.38, r) + box(0, 0, a, h)
    side = arms(w * 0.98, h, a, h * 0.33, h * 0.65)
    hooks = ring(w, h, a, b) - box(-1, b + h * 0.1, a, h - b - h * 0.1)
    comb = box(0, 0, wide, h) - box(a, b, wide / 2 - a / 2, h + 1) - box(wide / 2 + a / 2, b, wide - a, h + 1)

    def spur(x: float) -> Shape:
        return box(x - 30, foot, x + k - 30, b)

    return {
        "б": soft + box(0, h - b, w - 34, h),
        "в": box(0, 0, w, h, br=R, tr=R) - pill(a, b, w - a, m - b / 2 + 5, r) - pill(a, m + b / 2 - 5, w - a, h - b, r) - notch(m, w),
        "г": box(0, 0, a, h) + box(0, h - b, w * 0.82, h),
        "д": box(46, 0, w + 6, h, tl=R * 0.8) - box(46 + a, b, w + 6 - a, h - b, tl=r)
        + box(0, 0, w + 52, b) + box(0, foot, k, b) + box(w + 52 - k, foot, w + 52, b),
        "ж": side.at(w * 0.98 - a) + side.mirror(w * 0.98) + box(w * 0.98 - a, 0, w * 0.98, h),
        "з": hooks + box(w * 0.28, m - b / 2, w - 40, m + b / 2) - notch(m, w),
        "и": box(0, 0, a - 6, h) + box(w + 16 - a, 0, w + 10, h) + poly((0, 0), (a + 4, 0), (w + 10, h), (w + 6 - a, h)),
        "к": box(0, 0, a, h) + side,
        "л": box(44, 0, w + 6, h, tl=R * 1.1) - box(44 + a, -1, w + 6 - a, h - b, tl=r) + box(0, 0, 44 + a * 0.6, b * 0.9),
        "м": box(0, 0, a - 6, h) + box(w * 1.33 - a + 6, 0, w * 1.33, h)
        + poly((0, h), (a + 6, h), (w * 0.665, h * 0.53), (w * 1.33 - a - 6, h), (w * 1.33, h), (w * 1.33, h * 0.72),
               (w * 0.665 + 56, h * 0.2), (w * 0.665 - 56, h * 0.2), (0, h * 0.72)),
        "н": box(0, 0, a, h) + box(w - a, 0, w, h) + box(0, m - b / 2, w, m + b / 2),
        "п": box(0, 0, w, h) - box(a, -1, w - a, h - b),
        "т": box(0, h - b, w * 0.94, h) + box(w * 0.47 - a / 2, 0, w * 0.47 + a / 2, h),
        "ц": box(0, 0, w, h) - box(a, b, w - a, h + 1) + spur(w),
        "ч": box(0, top - b * 0.5, w, h, bl=R) - box(a, top + b * 0.5, w - a, h + 1, bl=r) + box(w - a, 0, w, h),
        "ш": comb,
        "щ": comb + spur(wide),
        "ъ": soft.at(a * 0.62) + box(0, h - b, a * 1.4, h),
        "ы": soft.scale(0.94, 1) + box(w * 0.94 + 58, 0, w * 0.94 + 58 + a, h),
        "ь": soft,
        "э": hooks + box(w * 0.3, m - b / 2, w - 40, m + b / 2),
        "ю": box(0, 0, a, h) + box(a - 4, m - b / 2, a + 100, m + b / 2) + ring(w * 0.93, h, a, b).at(a + 82),
    }


def russian(have: dict[str, Shape]) -> dict[str, Shape]:
    out = cyrillic_forms(XH, L, s, t, -118)
    hooked = out["э"]
    out |= {ch.upper(): shape for ch, shape in cyrillic_forms(CAP, C, S, T, -128).items()}
    out |= {ch: have[latin] for ch, latin in zip("асеорхуіјАСЕОРХВКМНТІ", "aceopxyijACEOPXBKMHTI", strict=True)}
    out["У"] = box(0, 262, C, CAP, bl=R) - box(S, 262 + T, C - S, CAP + 1, bl=r) + (
        box(26, 0, C, CAP, br=R, bl=22) - box(25, T, C - S, CAP + 1, br=r)
    )
    out["б"] = have["o"] + box(0, 0, s, ASC - 14, tl=R) + box(0, ASC - 14 - t, L - 40, ASC - 14, tl=R)
    out["ф"] = ring(L * 1.36, XH, s, t) + box(L * 0.68 - s / 2, DESC, L * 0.68 + s / 2, ASC)
    out["Ф"] = ring(C * 1.32, CAP - 180, y=90) + box(C * 0.66 - S / 2, 0, C * 0.66 + S / 2, CAP)
    out["я"] = (
        box(0, XH * 0.36, L, XH, bl=R, tl=R) - pill(s, XH * 0.36 + t * 0.9, L - s, XH - t, r) + box(L - s, 0, L, XH)
        + (slant(-4, 0, L - s - 66, XH * 0.42, s * 1.1) & box(-6, 0, L, XH * 0.42))
    )
    out["Я"] = have["R"].mirror(C)
    out["є"], out["Є"] = hooked.mirror(L), out["Э"].mirror(C)
    for ch, base, mark in (("й", "и", "breve"), ("ё", "е", "dieresis")):
        out[ch] = marked(out[base], mark, XH)
        out[ch.upper()] = marked(out[base.upper()], mark, CAP)
    out["ї"], out["Ї"] = marked(DOTLESS_I, "dieresis", XH), marked(have["I"], "dieresis", CAP)
    return out


def display() -> dict[str, Shape]:
    """Every character of Race Engineer Display."""
    out = {**DIGITS, **CAPITALS, **SMALL, **SIGNS, "ı": DOTLESS_I}
    for mark, characters in ACCENTED.items():
        for ch in characters:
            base = unicodedata.normalize("NFD", ch)[0]
            out[ch] = marked(DOTLESS_I if base == "i" else out[base], mark, CAP if base.isupper() else XH)
    for ch, base in zip("ąęįųĄĘĮŲ", "aeiuAEIU", strict=True):
        out[ch] = out[base] + OGONEK.at(out[base].right)
    for ch, base in zip("çşÇŞ", "csCS", strict=True):
        out[ch] = out[base] + CEDILLA.at(out[base].right / 2 - 92)
    for ch, base in zip("șțȘȚ", "stST", strict=True):
        out[ch] = out[base] + COMMA_BELOW.at(out[base].right / 2 - 50)
    for ch, base in zip("ďťľ", "dtl", strict=True):
        out[ch] = out[base] + poly((0, ASC), (92, ASC), (54, ASC - 176), (0, ASC - 176)).at(out[base].right + 34)
    out["đ"] = out["d"] + box(L - s - 96, 574, L + 60, 652)
    out["Đ"] = out["D"] + box(-70, M - 46, 236, M + 46)
    out["ß"] = (
        box(0, 0, L, ASC, br=R, tr=R, tl=R) - box(s, t, L - s, ASC - t, 0, r, r, r) - box(s, -1, s + 62, t + 1)
        + box(s + 62, 318, L - 40, 418) - notch(368, L)
    )
    out["ø"] = out["o"] + (slant(40, -40, L - 130, XH + 40, 90) & box(0, -40, L, XH + 40))
    out["Ø"] = out["O"] + (slant(30, -40, C - 126, CAP + 40, 96) & box(0, -40, C, CAP + 40))
    storey = ring(L, 318, s, t * 0.94, (R * 0.9, 0, 0, R * 0.9)) + box(34, XH - t, L, XH, tl=40) + box(L - s, 0, L, XH)
    out["æ"], out["œ"] = storey + out["e"].at(L - s), out["o"] + out["e"].at(L - s)
    out["Æ"], out["Œ"] = out["A"] + out["E"].at(C - S), out["O"] + out["E"].at(C - S)
    out["ł"] = out["l"] + poly((-58, 250), (-58, 350), (s + 58, 470), (s + 58, 370))
    out["Ł"] = out["L"] + poly((-58, 250), (-58, 356), (S + 98, 500), (S + 98, 394))
    return out | russian(out)


# ---------------------------------------------------------------------------
# Seven sloping segments
# ---------------------------------------------------------------------------
def clock() -> dict[str, Shape]:
    """Every character of Race Engineer Clock."""
    w, h, k, gap = 472, CAP, 114, 7
    m, lean = h / 2, math.tan(math.radians(10))
    middle = poly(
        (k / 2 + gap, m), (k + gap, m + k / 2), (w - k - gap, m + k / 2),
        (w - k / 2 - gap, m), (w - k - gap, m - k / 2), (k + gap, m - k / 2),
    )
    top = poly((gap + 6, h), (w - gap - 6, h), (w - k - gap, h - k), (k + gap, h - k))
    side = poly((0, m + gap + 2), (0, h - gap - 6), (k, h - k - gap), (k, m + k / 2 + gap), (k / 2, m + gap))
    segment = {
        "a": top, "b": side.mirror(w), "c": side.turn(w, h), "d": top.flip(h),
        "e": side.flip(h), "f": side, "g": middle,
    }
    lit = {
        "0": "abcdef", "1": "bc", "2": "abged", "3": "abgcd", "4": "fgbc", "5": "afgcd",
        "6": "afgedc", "7": "abc", "8": "abcdefg", "9": "abcdfg", "-": "g", "−": "g", "–": "g", "—": "g",
    }
    out = {}
    for ch, names in lit.items():
        out[ch] = Shape()
        for name in names:
            out[ch] += segment[name]
    half = poly((w / 2 - k / 2, m + k / 2 + gap), (w / 2 - k / 2, h - 150), (w / 2, h - 110), (w / 2 + k / 2, h - 150), (w / 2 + k / 2, m + k / 2 + gap))
    out["+"] = middle + half + half.flip(h)
    out[":"] = pill(0, 142, 122, 260, 40) + pill(0, 440, 122, 558, 40)
    out["."] = pill(0, 0, 122, 118, 40)
    return {ch: shape.move(1, 0, lean, 1, 0, 0) for ch, shape in out.items()}
# fmt: on


# Pairs that leave a hole between them, closed by this many units.
KERNING = (
    ("L Ĺ Ł Г", "T Ť Ț V Y Ý Ÿ У Ч Т Ъ", -46),
    ("T Ť Ț Г Т", "a c d e g o q s ą ç ć č ę ś š ş ș а с е о ф э д л . , … -", -54),
    ("T Ť Ț Г Т", "m n p r u v w x y z и к м н п р у ш щ ц ъ ы ь ю я", -34),
    ("V W Y Ý Ÿ У", "a c d e g o q s ą ç ć č ę ś š ş ș а с е о . , …", -30),
    ("A Á À Â Ä Ã Å Ą А", "T Ť Ț V Y Ý Ÿ Т У Ч", -22),
    ("T Ť Ț V Y Ý Ÿ Т У", "A Á À Â Ä Ã Å Ą Æ А Д Л", -30),
    ("P Р F Ф", ". , … A Á À Â Ä Ã Å Ą Æ А Д Л", -40),
    ("r г f т", ". , …", -48),
    ("r г", "a c d e g o q а с е о", -12),
    ("7", ". , … /", -40),
)


def glyph_name(ch: str) -> str:
    return f"uni{ord(ch):04X}"


def kerning(have: set[str]) -> str:
    """The pairs as an OpenType feature."""
    lines = []
    for first, second, value in KERNING:
        left, right = (
            " ".join(glyph_name(ch) for ch in side.split() if ch in have)
            for side in (first, second)
        )
        lines.append(f"  pos [{left}] [{right}] {value};")
    scripts = "".join(f"languagesystem {script} dflt;\n" for script in ("DFLT", "latn", "cyrl"))
    return scripts + "feature kern {\n" + "\n".join(lines) + "\n} kern;\n"


def side_bearing(ch: str) -> float:
    if ch.isalpha():
        return SIDE_CAP if ch.isupper() else SIDE_SMALL
    return SIDE


def build(
    path: Path,
    family: str,
    shapes: dict[str, Shape],
    advances: dict[str, tuple[float, float]],
    space: int,
    features: str = "",
) -> None:
    """Write one font. ``advances`` gives the width and the left space of what is tabular."""
    order, glyphs, metrics = [".notdef", "space"], {}, {"space": (space, 0)}
    cmap = {ord(" "): "space", 0xA0: "space", 0x202F: "space"}
    glyphs["space"] = TTGlyphPen(None).glyph()
    drawn = {".notdef": (ring(360, CAP, 60, 60, (0, 0, 0, 0), inner=(0, 0, 0, 0)), 440.0, 40.0)}
    for ch, shape in shapes.items():
        name = glyph_name(ch)
        if ch in advances:
            width, lead = advances[ch]
        else:
            # The hook of a j hangs outside the space of the letter.
            start = 0 if ch in "jј" else shape.left
            lead = side_bearing(ch) - start
            width = shape.right - start + 2 * side_bearing(ch)
        drawn[name] = shape, width, lead
        order.append(name)
        cmap[ord(ch)] = name
    for name, (shape, width, lead) in drawn.items():
        outline = pathops.simplify(shape.path, fix_winding=True, keep_starting_points=False)
        pen = TTGlyphPen(None)
        outline.draw(TransformPen(pen, (1, 0, 0, 1, lead, 0)))
        glyphs[name] = pen.glyph()
        glyphs[name].recalcBounds(None)
        metrics[name] = round(width), glyphs[name].xMin

    build_font = FontBuilder(1000, isTTF=True)
    build_font.setupGlyphOrder(order)
    build_font.setupCharacterMap(cmap)
    build_font.setupGlyf(glyphs)
    build_font.setupHorizontalMetrics(metrics)
    build_font.setupHorizontalHeader(ascent=LINE_TOP, descent=LINE_BOTTOM)
    build_font.setupNameTable(
        {
            "copyright": "Copyright the LFS Race Engineer project",
            "familyName": family,
            "styleName": "Bold",
            "uniqueFontIdentifier": f"{family} {VERSION}",
            "fullName": f"{family} Bold",
            "version": f"Version {VERSION}",
            "psName": f"{family.replace(' ', '')}-Bold",
            "vendorURL": "https://github.com/fermga/LFS-Race-Engineer",
            "licenseDescription": "MIT License",
            "licenseInfoURL": "https://github.com/fermga/LFS-Race-Engineer/blob/main/LICENSE",
        }
    )
    build_font.setupOS2(
        sTypoAscender=LINE_TOP,
        sTypoDescender=LINE_BOTTOM,
        sTypoLineGap=0,
        usWinAscent=LINE_TOP,
        usWinDescent=-LINE_BOTTOM,
        usWeightClass=700,
        sxHeight=XH,
        sCapHeight=CAP,
        fsType=0,
        fsSelection=0x20,
    )
    build_font.setupPost()
    font = build_font.font
    if features:
        addOpenTypeFeaturesFromString(font, features)
    font["OS/2"].recalcUnicodeRanges(font)
    font["OS/2"].recalcCodePageRanges(font)
    # The outlines carry no hints: ask for smoothing in both directions at every size.
    font["gasp"] = newTable("gasp")
    font["gasp"].gaspRange = {0xFFFF: 0x000F}
    font["prep"] = newTable("prep")
    font["prep"].program = Program()
    font["prep"].program.fromAssembly(
        ["PUSHW[]", "511", "SCANCTRL[]", "PUSHB[]", "4", "SCANTYPE[]"]
    )
    font["head"].macStyle = 1
    font["head"].created = font["head"].modified = DATE
    font.recalcTimestamp = False
    build_font.save(path)
    print(f"{path.name}: {len(order)} glyphs, {path.stat().st_size} bytes")


def main(folder: Path) -> None:
    """Write both files in *folder*."""
    folder.mkdir(parents=True, exist_ok=True)
    letters = display()
    build(
        folder / "RaceEngineerDisplay.ttf",
        "Race Engineer Display",
        letters,
        dict.fromkeys("0123456789", (W + 2 * SIDE, SIDE)),
        space=214,
        features=kerning(set(letters)),
    )
    # A dash is as wide as a digit: a time that is missing keeps the layout.
    times = dict.fromkeys("0123456789+-−–—", (650, 46))
    build(
        folder / "RaceEngineerClock.ttf",
        "Race Engineer Clock",
        clock(),
        times | {":": (310, 72), ".": (240, 66)},
        space=320,
    )


if __name__ == "__main__":
    main(FOLDER)
