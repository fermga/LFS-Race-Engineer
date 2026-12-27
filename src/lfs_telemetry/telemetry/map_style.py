"""Circuit map colours shared by Studio, Observer and the live overlay."""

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
    **{key: f"rgba({r},{g},{b},{alpha / 255:.3f})" for key, (r, g, b, alpha) in MAP_RGBA.items()},
}

MAP_SECTOR_COLORS = (str(MAP_STYLE["sector"]),) * 3
