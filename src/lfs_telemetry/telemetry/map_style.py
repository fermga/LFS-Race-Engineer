"""Circuit map colours shared by Studio, Observer and the live overlay."""

# Keep alpha in bytes for Qt and derive the equivalent CSS for the web canvas.
MAP_RGBA: dict[str, tuple[int, int, int, int]] = {
    "edge": (205, 212, 220, 120),
    "tarmac": (255, 255, 255, 26),
    "labelBackground": (12, 15, 19, 225),
    "labelBorder": (120, 128, 138, 200),
}

MAP_STYLE: dict[str, str | float] = {
    "background": "#101418",
    "finish": "#ffffff",
    "sector": "#ffd166",
    "sector2": "#55d9ff",
    "sector3": "#ff82c8",
    "pictureOpacity": 0.35,
    "labelText": "#d8dde3",
    **{key: f"rgba({r},{g},{b},{alpha / 255:.3f})" for key, (r, g, b, alpha) in MAP_RGBA.items()},
}

MAP_SECTOR_COLORS = tuple(str(MAP_STYLE[key]) for key in ("sector", "sector2", "sector3"))
