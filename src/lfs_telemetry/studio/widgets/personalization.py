"""Studio's skin, appearance and independent menu-bar image."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import (
    QBuffer,
    QByteArray,
    QEvent,
    QFile,
    QIODevice,
    QObject,
    QSaveFile,
    QSize,
    QStandardPaths,
    Qt,
    Signal,
)
from PySide6.QtGui import (
    QAction,
    QActionGroup,
    QColor,
    QIcon,
    QImage,
    QImageReader,
    QImageWriter,
    QPainter,
    QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMenu,
    QMenuBar,
    QMessageBox,
    QWidget,
)

from ... import app_paths, user_dirs
from ...appearance import CUSTOM_SKIN, DEFAULT_SKIN, SKINS, custom_skin, custom_values
from ...lfs_paths import settings
from ...lfs_program import LFS_WINDOW_TITLE
from .. import startup_sound, theme
from ..i18n import tr
from .custom_skin_dialog import CustomSkinDialog

_IMAGE_KEY = "studio/header_image"
_HEADER_SIZE = QSize(136, 32)
_PIXEL_RATIO = 4
_MAX_BYTES = 8_000_000
_MAX_PIXELS = 25_000_000


class _Shared(QObject):
    """The image of the menu bar, for whoever shows it elsewhere: the pages of Observer."""

    changed = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.png: bytes | None = None


_shared: _Shared | None = None


def _sharing() -> _Shared:
    global _shared
    if _shared is None:
        _shared = _Shared()
    return _shared


def header_image_png() -> bytes | None:
    """The image shown in the menu bar, as a PNG; ``None`` while there is none.

    The pixels alone and no larger than the header shows them: what
    :func:`_read_image` keeps of a file, with none of its metadata.
    """
    return _sharing().png


def on_header_image_change(slot: Callable[[], None]) -> None:
    """Connect a QObject's bound method. Qt disconnects it when destroyed."""
    _sharing().changed.connect(slot)


def _share_image(image: QImage | None) -> None:
    png: bytes | None = None
    if image is not None:
        data = QByteArray()
        buffer = QBuffer(data)
        if buffer.open(QIODevice.OpenModeFlag.WriteOnly) and QImageWriter(buffer, b"png").write(
            image
        ):
            png = bytes(data.data())
    shared = _sharing()
    if png != shared.png:
        shared.png = png
        shared.changed.emit()


def _read_image(path: Path) -> QImage:
    """Verify the actual format and limit the decode before allocating pixel data."""
    file = QFile(str(path))
    if not file.open(QIODevice.OpenModeFlag.ReadOnly) or not 0 < file.size() <= _MAX_BYTES:
        raise ValueError
    reader = QImageReader(file)
    reader.setDecideFormatFromContent(True)
    if reader.format().data() not in (b"png", b"jpeg", b"webp"):
        raise ValueError
    size = reader.size()
    if size.isEmpty() or size.width() * size.height() > _MAX_PIXELS:
        raise ValueError
    reader.setAutoTransform(True)
    # Leave room for an EXIF rotation. JPEG readers can downsample in the decoder.
    edge = _PIXEL_RATIO * _HEADER_SIZE.width()
    if max(size.width(), size.height()) > edge:
        reader.setScaledSize(size.scaled(edge, edge, Qt.AspectRatioMode.KeepAspectRatio))
    image = reader.read()
    if image.isNull():
        raise ValueError

    # Keep only pixels for a high-DPI header. Do not copy metadata such as
    # the camera location or the name of the user's original file.
    target = image.size().scaled(_HEADER_SIZE * _PIXEL_RATIO, Qt.AspectRatioMode.KeepAspectRatio)
    result = QImage(target.expandedTo(QSize(1, 1)), QImage.Format.Format_ARGB32_Premultiplied)
    result.fill(Qt.GlobalColor.transparent)
    with QPainter(result) as painter:
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.drawImage(result.rect(), image)
    return result


def _save_image(image: QImage, source: Path) -> None:
    """Atomically replace the single small profile image, never the source."""
    target = user_dirs.data_dir() / "studio-header.png"
    if target.is_symlink():
        raise OSError
    if target.exists() and target.samefile(source):
        return
    output = QSaveFile(str(target))
    if (
        not output.open(QIODevice.OpenModeFlag.WriteOnly)
        or not QImageWriter(output, b"png").write(image)
        or not output.commit()
    ):
        raise OSError


def _swatch(key: str, light: bool) -> QIcon:
    """Two stripes plus a contrasting tick when this skin is selected."""
    if key == CUSTOM_SKIN:
        saved = theme.saved_custom_skin()
        own = custom_skin(*saved) if saved else theme.current_skin()
        first, second = own.trim, own.accent
    else:
        first, second = theme.skin_colors(key, light)
    pixmap = QPixmap(48, 48)
    pixmap.fill(Qt.GlobalColor.transparent)
    with QPainter(pixmap) as painter:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.translate(11, 6)
        painter.shear(-0.25, 0)
        for offset, colour in ((0, first), (20, second)):
            painter.setBrush(QColor(colour))
            painter.drawRoundedRect(offset, 0, 17, 36, 3, 3)
    icon = QIcon(pixmap)
    with QPainter(pixmap) as painter:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        for stroke, width in ((Qt.GlobalColor.black, 10), (Qt.GlobalColor.white, 5)):
            painter.setPen(QPen(stroke, width))
            painter.drawLine(13, 24, 21, 32)
            painter.drawLine(21, 32, 36, 15)
    icon.addPixmap(pixmap, QIcon.Mode.Normal, QIcon.State.On)
    return icon


class _Header(QWidget):
    """Keep the track badge visible even when the image is hidden."""

    def __init__(self, bar: QMenuBar, badge: QWidget | None) -> None:
        super().__init__(bar)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 2, 10, 2)
        layout.setSpacing(12)
        layout.addStrut(_HEADER_SIZE.height())
        self.image = QLabel(self)
        self.image.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.image.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.image)
        if badge is not None:
            layout.addWidget(badge)
        bar.setCornerWidget(self, Qt.Corner.TopRightCorner)

    def event(self, event: QEvent) -> bool:
        result = super().event(event)
        if event.type() == QEvent.Type.LayoutRequest and self.size() != self.sizeHint():
            # A menu bar caches corner geometry when a label changes its
            # text or pixmap. Refresh it without waiting for a window resize.
            bar = self.parentWidget()
            if isinstance(bar, QMenuBar):
                bar.setCornerWidget(self, Qt.Corner.TopRightCorner)
        return result


class PersonalizationMenu(QMenu):
    """Apply changes as they are chosen without rebuilding the workspace."""

    def __init__(self, bar: QMenuBar, badge: QWidget | None = None) -> None:
        super().__init__(tr("&Personalization"), bar)
        self._skins = QActionGroup(self)
        skins = self.addMenu(tr("Skin"))
        for key, name in theme.SKIN_NAMES.items():
            own = name in {user_dirs.APP_NAME, "CESAV", "LFS"}
            action = skins.addAction(name if own else tr(name))
            action.setData(key)
            action.setCheckable(True)
            self._skins.addAction(action)
        skins.addSeparator()
        custom = skins.addAction(tr("Custom skin"))
        custom.setData(CUSTOM_SKIN)
        custom.setCheckable(True)
        self._skins.addAction(custom)
        skins.addAction(tr("Edit custom skin…")).triggered.connect(self._edit_custom)
        self._skins.triggered.connect(self._select_skin)
        self.addSeparator()
        self._modes = QActionGroup(self)
        for light, label in ((False, tr("Dark mode")), (True, tr("Light mode"))):
            action = self.addAction(label)
            action.setData(light)
            action.setCheckable(True)
            self._modes.addAction(action)
        self._modes.triggered.connect(self._select_mode)
        self._swatch_mode: bool | None = None
        self._sync_skin()
        theme.on_skin_change(self._sync_skin)

        self.addSeparator()
        self._images = QActionGroup(self)
        images = self.addMenu(tr("Custom image"))
        for mode, label in (
            ("lfs", LFS_WINDOW_TITLE),
            ("none", tr("No image")),
            ("custom", tr("Choose image…")),
        ):
            action = images.addAction(label)
            action.setCheckable(True)
            action.setData(mode)
            self._images.addAction(action)
        self._images.triggered.connect(self._select_image)

        if startup_sound.winsound is not None:
            self.addSeparator()
            sound = self.addAction(tr("Startup sound"))
            sound.setCheckable(True)
            sound.setChecked(startup_sound.enabled())
            sound.toggled.connect(startup_sound.set_enabled)

        self._header = _Header(bar, badge).image
        self._show_image(str(settings().value(_IMAGE_KEY, "lfs")))

    def _select_skin(self, action: QAction) -> None:
        if action.data() != CUSTOM_SKIN:
            theme.set_skin(action.data(), theme.current_skin().light)
            return
        saved = theme.saved_custom_skin()
        if saved:
            theme.set_custom_skin(*saved)
        else:
            self._edit_custom()

    def _select_mode(self, action: QAction) -> None:
        # Choosing a mode leaves a custom skin for the design it started from.
        theme.set_skin(self._design(), action.data())

    def _design(self) -> str:
        """The built-in design in use, or the one the custom skin started from."""
        key = theme.current_skin().key
        if (key, False) in SKINS:
            return key
        saved = theme.saved_custom_skin()
        return saved[0] if saved else DEFAULT_SKIN

    def _edit_custom(self) -> None:
        saved = theme.saved_custom_skin()
        if saved is None:
            colours, fonts = custom_values(theme.current_skin())
            saved = self._design(), colours, fonts
        CustomSkinDialog(*saved, self.parentWidget()).exec()
        # Cancel restores the previous skin, and the mark must return with it.
        self._sync_skin()

    def _sync_skin(self) -> None:
        current = theme.current_skin()
        for action in self._skins.actions():
            key = action.data()
            action.setChecked(key == current.key)
            if key == CUSTOM_SKIN or self._swatch_mode != current.light:
                action.setIcon(_swatch(key, current.light))
        self._swatch_mode = current.light
        for action in self._modes.actions():
            action.setChecked(action.data() == current.light)

    def _check_image(self) -> None:
        for action in self._images.actions():
            action.setChecked(action.data() == self._image_mode)

    def _select_image(self, action: QAction) -> None:
        mode = action.data()
        if mode == "custom":
            # Opening the chooser is not a change. Cancel and unreadable
            # files must keep both the previous picture and the radio mark.
            self._check_image()
            path, _ = QFileDialog.getOpenFileName(
                self.parentWidget(),
                tr("Choose image…"),
                QStandardPaths.writableLocation(QStandardPaths.StandardLocation.PicturesLocation),
                tr("Images (*.png *.jpg *.jpeg *.webp)"),
            )
            if not path:
                return
            try:
                source = Path(path)
                image = _read_image(source)
                _save_image(image, source)
            except (ValueError, OSError) as exc:
                QMessageBox.warning(
                    self.parentWidget(),
                    tr("Custom image"),
                    tr("Choose a PNG, JPG or WebP image up to 8 MB and 25 megapixels.")
                    if isinstance(exc, ValueError)
                    else tr(
                        "The image could not be saved. Check your storage space and permissions."
                    ),
                )
                return
            self._show_image(mode, image)
        else:
            self._show_image(mode)
        settings().setValue(_IMAGE_KEY, self._image_mode)

    def _show_image(self, mode: str, image: QImage | None = None) -> None:
        if image is None and mode == "custom":
            try:
                image = _read_image(user_dirs.data_dir() / "studio-header.png")
            except ValueError:
                mode = "lfs"
        if image is None and mode != "none":
            mode = "lfs"
            try:
                image = _read_image(app_paths.data_dir() / "branding" / "LFS_logo_plain.png")
            except ValueError:
                mode = "none"
        self._image_mode = mode
        self._check_image()
        _share_image(image)
        if image is None:
            self._header.clear()
            self._header.hide()
            return
        pixmap = QPixmap.fromImage(image)
        pixmap.setDevicePixelRatio(_PIXEL_RATIO)
        self._header.setAccessibleName(LFS_WINDOW_TITLE if mode == "lfs" else tr("Custom image"))
        self._header.setPixmap(pixmap)
        self._header.show()
