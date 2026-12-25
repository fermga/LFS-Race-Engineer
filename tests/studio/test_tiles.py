"""KPI tiles: a caption, a large value, a note; side by side and wrapping.

The Sectors and Stint tabs opened with a paragraph of numbers in mixed
fonts. The numbers that answer "how did it go" are tiles now, and the
same widget serves any tab that has such numbers.
"""

from __future__ import annotations

import sys

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication

from lfs_telemetry.studio.app import create_app
from lfs_telemetry.studio.theme import current_skin
from lfs_telemetry.studio.widgets._format import EMDASH
from lfs_telemetry.studio.widgets._tiles import KpiTile, TileRow
from tests.studio._workbook_fixtures import dispose


@pytest.fixture(scope="module")
def qapp():
    return create_app([sys.argv[0]])


@pytest.fixture
def row(qapp):
    """A row of eleven tiles, on screen so that it is laid out."""
    widget = TileRow()
    for index in range(11):
        widget.add_tile(f"k{index}", f"Tile {index}")
    widget.show()
    yield widget
    dispose(widget)


def _resize(widget: TileRow, width: int) -> None:
    widget.resize(width, widget.height())
    QApplication.processEvents()


def _lines(widget: TileRow) -> list[list[KpiTile]]:
    """The tiles shown, line by line, left to right."""
    by_y: dict[int, list[KpiTile]] = {}
    for index in range(11):
        tile = widget.tile(f"k{index}")
        if not tile.isHidden():
            by_y.setdefault(tile.y(), []).append(tile)
    return [sorted(tiles, key=lambda t: t.x()) for _y, tiles in sorted(by_y.items())]


# ---------------------------------------------------------------------------
# One tile
# ---------------------------------------------------------------------------


def test_a_tile_with_nothing_to_show_reads_a_dash(qapp):
    tile = KpiTile("Best lap")
    try:
        assert tile.value_text() == EMDASH and tile.note_text() == ""

        tile.set_value("1:48.756", "L1")
        assert (tile.value_text(), tile.note_text()) == ("1:48.756", "L1")

        tile.set_value("")
        assert tile.value_text() == EMDASH, "never an empty box"
        assert tile.note_text() == "", "the note of the previous value is gone"
    finally:
        dispose(tile)


def test_the_level_colours_the_value_and_nothing_else(qapp):
    tile = KpiTile("Fuel left")
    try:
        assert current_skin().ink in tile._value.styleSheet()
        for level in ("good", "warn", "bad"):
            tile.set_value("1.4 laps", level=level)
            assert getattr(current_skin(), level) in tile._value.styleSheet()
            assert getattr(current_skin(), level) not in tile._title.styleSheet()
        tile.set_value("12.0 laps")
        assert current_skin().ink in tile._value.styleSheet(), "back to neutral without a level"
        # A level nobody defined is neutral, not an error on screen.
        tile.set_value("x", level="purple")
        assert current_skin().ink in tile._value.styleSheet()
    finally:
        dispose(tile)


def test_a_narrow_tile_preserves_text_without_a_hover_popup(qapp):
    tile = KpiTile("Pace trend")
    try:
        tile.set_value("+0.800 s/lap", "slower each lap")
        assert tile.toolTip() == ""
        assert tile.accessibleName() == "Pace trend: +0.800 s/lap  ·  slower each lap"
        tile.set_value("")
        assert tile.accessibleName() == f"Pace trend: {EMDASH}"
    finally:
        dispose(tile)


# ---------------------------------------------------------------------------
# A row of tiles
# ---------------------------------------------------------------------------


def test_tiles_are_found_by_their_key(row):
    assert row.tile("k3") is row.tile("k3")
    with pytest.raises(KeyError):
        row.tile("nope")
    with pytest.raises(ValueError, match="k3"):
        row.add_tile("k3", "Again")


def test_clear_values_leaves_a_dash_in_every_tile(row):
    for index in range(11):
        row.tile(f"k{index}").set_value(str(index), "note", level="warn")

    row.clear_values()

    for index in range(11):
        tile = row.tile(f"k{index}")
        assert (tile.value_text(), tile.note_text()) == (EMDASH, "")
        assert current_skin().ink in tile._value.styleSheet()


def test_the_tiles_wrap_when_the_window_is_narrow(row):
    _resize(row, 1030)
    wide = _lines(row)
    assert [len(line) for line in wide] == [6, 5]
    assert row.columns() == 6

    _resize(row, 650)
    narrow = _lines(row)
    assert [len(line) for line in narrow] == [4, 4, 3]
    assert row.columns() == 4

    # Whatever the width, they keep their order and no tile is outside the row.
    for lines in (wide, narrow):
        in_order = [tile for line in lines for tile in line]
        assert in_order == [row.tile(f"k{i}") for i in range(11)]
    assert all(tile.geometry().right() <= row.width() for line in narrow for tile in line)

    _resize(row, 1030)
    assert [len(line) for line in _lines(row)] == [6, 5], "and unwrap when it is wide again"


def test_six_figures_wrap_into_two_balanced_lines(row):
    for index in range(6, 11):
        row.tile(f"k{index}").hide()
    _resize(row, 825)
    assert [len(line) for line in _lines(row)] == [3, 3]
    _resize(row, 900)
    assert [len(line) for line in _lines(row)] == [6]


@pytest.mark.parametrize("height", [None, 300, 301])
def test_all_the_tiles_have_one_size(row, height):
    row.tile("k0").set_value("1:48.756", "L1")
    row.tile("k1").set_value("3")  # no note
    row.tile("k2").set_value("+0.800 s/lap", "a much longer note than the others have")
    # An odd pixel of vertical slack cannot be split evenly across two lines.
    row.resize(900, row.height() if height is None else height)
    QApplication.processEvents()

    sizes = {(tile.width(), tile.height()) for line in _lines(row) for tile in line}

    assert len(sizes) == 1, sizes


def test_a_row_can_always_be_made_narrower(row):
    _resize(row, 1200)
    # The seven tiles of one line do not become the least width of the tab.
    assert row.minimumSizeHint().width() < 200
    _resize(row, 170)
    assert [len(line) for line in _lines(row)] == [1] * 11


def test_a_hidden_tile_leaves_no_gap(row):
    _resize(row, 1030)

    row.tile("k4").setVisible(False)
    QApplication.processEvents()

    lines = _lines(row)
    assert [len(line) for line in lines] == [6, 4]
    assert lines[0][4] is row.tile("k5"), "the next tile took its place"

    row.tile("k4").setVisible(True)
    QApplication.processEvents()
    assert _lines(row)[0][4] is row.tile("k4")


def test_long_captions_and_updated_notes_fit_without_a_window_resize(qapp):
    tiles = TileRow()
    try:
        long = tiles.add_tile("best", "Meilleure somme des secteurs", "Help")
        short = tiles.add_tile("sector", "S1")
        tiles.resize(300, 160)
        tiles.show()
        QApplication.processEvents()
        long.set_value("1:18.095", "somme des meilleurs secteurs")
        QApplication.processEvents()
        QApplication.processEvents()

        assert tiles.columns() == 2
        assert long.height() == short.height()
        for label in (long._title, long._note):
            height = label.heightForWidth(label.width())
            assert height > label.fontMetrics().height()
            assert label.height() >= height
        assert long.heightForWidth(long.width()) <= tiles.sizeHint().height()
    finally:
        dispose(tiles)
