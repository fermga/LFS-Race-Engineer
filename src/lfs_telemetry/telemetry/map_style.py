"""Circuit map colours shared by Studio, Observer and the live overlay."""

from collections.abc import Sequence

# Both pit paths in the bundled layouts use five metres per side.
MAP_PIT_WIDTH_M = 10.0

# Keep alpha in bytes for Qt and derive the equivalent CSS for the web canvas.
MAP_RGBA: dict[str, tuple[int, int, int, int]] = {
    # Keep the lane close to the asphalt. The thin guide stays visible
    # when the full circuit fits into a small map.
    "pitLane": (151, 154, 158, 52),
    "pitGuide": (145, 149, 154, 218),
    "edge": (205, 212, 220, 120),
    "tarmac": (255, 255, 255, 26),
    "labelBackground": (12, 15, 19, 225),
    "labelBorder": (120, 128, 138, 200),
    # The laps under the one that is painted, and the dark rim of the painted line.
    "neutralLap": (205, 212, 220, 150),
    "casing": (8, 10, 12, 215),
}

MAP_STYLE: dict[str, str | float] = {
    "background": "#101418",
    "finish": "#ffffff",
    "sector": "#b6c4d2",
    "pictureOpacity": 0.35,
    "followPictureOpacity": 0.68,
    "pitWidth": MAP_PIT_WIDTH_M,
    # The theoretical line, in dashes: a colour of its own would be taken for a car.
    "line": "#ffffff",
    "lineWidth": 1.6,
    "labelText": "#d8dde3",
    # Where the cars have driven on a track without a road of its own: the grey of the
    # edges of a road, light enough to leave the picture under it in sight.
    "driven": "rgba(205,212,220,0.300)",
    **{key: f"rgba({r},{g},{b},{alpha / 255:.3f})" for key, (r, g, b, alpha) in MAP_RGBA.items()},
}

MAP_SECTOR_COLORS = (str(MAP_STYLE["sector"]),) * 3

# Colour scales of the line of a lap painted by a datum. Readable without
# telling red from green: the two poles differ in lightness too (checked
# with simulated deuteranopia and protanopia: every pair is more than 14
# apart in OKLab x 100), and the middle is a neutral grey.
MAP_GAIN_COLOR = "#78e6b0"  # gaining time, throttle: light green
MAP_LEVEL_COLOR = "#9aa1ab"  # neither: neutral grey
MAP_LOSS_COLOR = "#d93a45"  # losing time, brake: darker red
# Speed: one hue, darker where slow and lighter where fast.
MAP_SPEED_COLORS: tuple[str, ...] = ("#2370cd", "#519ced", "#9dc8f7", "#f0f7ff")
# The four bands of a tyre, as the grip panel of the overlay paints them
# (``live_modules/tyre_risk.py`` has the same values): grip in hand, near
# the limit, past it, far past it.
MAP_TYRE_BAND_COLORS: tuple[str, ...] = ("#78e68c", "#ffdc3c", "#ff9632", "#ff5050")
#: How many steps a scale of the painted line is cut in. Odd for the two
#: scales with a middle, so that "neither" has a colour of its own.
MAP_SPEED_LEVELS = 24
MAP_DIVERGING_LEVELS = 21
#: Width on screen of the painted line and of the dark rim under it.
MAP_PAINT_WIDTH = 4.0
MAP_CASING_WIDTH = 6.5


def colour_ramp(stops: Sequence[str], count: int) -> list[str]:
    """``count`` colours from the first of ``stops`` to the last, in even steps.

    The colours of a scale that is quantised: the painted line of a map
    is drawn with one path per colour, not one per sample. ``stops`` and
    the result are ``#rrggbb``.
    """
    anchors = [tuple(int(stop[at : at + 2], 16) for at in (1, 3, 5)) for stop in stops]
    if count <= 1 or len(anchors) == 1:
        return [str(stops[0]).lower() for _ in range(max(count, 1))]
    ramp = []
    for index in range(count):
        at = index / (count - 1) * (len(anchors) - 1)
        low = min(int(at), len(anchors) - 2)
        share = at - low
        mixed = (
            round(a + (b - a) * share) for a, b in zip(anchors[low], anchors[low + 1], strict=True)
        )
        ramp.append("#" + "".join(f"{part:02x}" for part in mixed))
    return ramp
