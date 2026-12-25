"""Vector icons painted at runtime, in place of colour-emoji glyphs.

Qt renders a colour emoji by asking the platform for the glyph. On macOS that
routes through CoreText's colour-emoji path, which decodes an embedded PNG
inside ImageIO -- and on Apple Silicon that decoder can hit a memory alignment
fault and take the whole process down with SIGBUS.

Issue #22 reported exactly that: a crescent-moon emoji on a QPushButton, built
during main-window construction, crashed the app before it drew a single frame,
reproducibly, on PySide6 6.8.3 and 6.11.1 alike. The bug is in the platform,
not in Qt or in this app, so the fix is to stop asking for colour emoji at all.

Painting the shapes ourselves keeps the emoji font out of the process
entirely, and lets each icon take its theme's foreground colour instead of
whatever the system emoji font decided it should be.

``tests/gui/test_icons.py`` enforces that no colour-emoji codepoint comes
back into the GUI package.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path
from typing import Optional

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap

try:
    from PySide6.QtSvg import QSvgRenderer
except ImportError:
    QSvgRenderer = None


from m4bmaker.gui.styles import DARK_TOKENS, LIGHT_TOKENS

# Painted at this many device pixels per logical pixel so the icon stays crisp
# on Retina displays and when Qt scales it up into a larger button.
_SUPERSAMPLE = 4

# Mirrored from the active theme tokens in styles.py.
_FG_LIGHT = LIGHT_TOKENS["ink_secondary"]
_FG_DARK = DARK_TOKENS["ink_secondary"]


def _canvas(size: int) -> QPixmap:
    """A transparent pixmap of ``size`` logical px, backed by 4x device px.

    Note that QPainter draws into this in *logical* coordinates -- the extra
    device pixels are supersampling, not a bigger canvas.
    """
    pixmap = QPixmap(size * _SUPERSAMPLE, size * _SUPERSAMPLE)
    pixmap.fill(Qt.GlobalColor.transparent)
    pixmap.setDevicePixelRatio(float(_SUPERSAMPLE))
    return pixmap


def moon_icon(color: str, size: int = 16) -> QIcon:
    """A crescent moon: one disc with a second, offset disc subtracted."""
    pixmap = _canvas(size)
    extent = float(size)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(color))

    disc = QPainterPath()
    disc.addEllipse(QRectF(extent * 0.14, extent * 0.14, extent * 0.72, extent * 0.72))
    bite = QPainterPath()
    bite.addEllipse(QRectF(extent * 0.36, extent * 0.02, extent * 0.72, extent * 0.72))
    painter.drawPath(disc.subtracted(bite))
    painter.end()

    return QIcon(pixmap)


def sun_icon(color: str, size: int = 16) -> QIcon:
    """A filled disc with eight radiating rays."""
    pixmap = _canvas(size)
    extent = float(size)
    centre = QPointF(extent / 2, extent / 2)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(color))
    painter.drawEllipse(centre, extent * 0.22, extent * 0.22)

    pen = QPen(QColor(color))
    pen.setWidthF(extent * 0.075)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    painter.setPen(pen)
    for step in range(8):
        angle = math.pi * step / 4
        unit_x, unit_y = math.cos(angle), math.sin(angle)
        painter.drawLine(
            QPointF(
                centre.x() + unit_x * extent * 0.32,
                centre.y() + unit_y * extent * 0.32,
            ),
            QPointF(
                centre.x() + unit_x * extent * 0.44,
                centre.y() + unit_y * extent * 0.44,
            ),
        )
    painter.end()

    return QIcon(pixmap)


def split_icon(color: str, size: int = 16) -> QIcon:
    """Crisp vector chapter-split glyph (two segments divided by a vertical cut)."""
    pixmap = _canvas(size)
    extent = float(size)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    pen = QPen(QColor(color))
    pen.setWidthF(max(1.3, extent * 0.1))
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    painter.setPen(pen)

    # Vertical cut line
    mid = extent * 0.5
    painter.drawLine(QPointF(mid, extent * 0.18), QPointF(mid, extent * 0.82))
    # Left & right chapter bar halves
    painter.drawLine(QPointF(extent * 0.16, extent * 0.36), QPointF(extent * 0.37, extent * 0.36))
    painter.drawLine(QPointF(extent * 0.16, extent * 0.64), QPointF(extent * 0.37, extent * 0.64))
    painter.drawLine(QPointF(extent * 0.63, extent * 0.36), QPointF(extent * 0.84, extent * 0.36))
    painter.drawLine(QPointF(extent * 0.63, extent * 0.64), QPointF(extent * 0.84, extent * 0.64))
    painter.end()
    return QIcon(pixmap)


def queue_icon(color: str, size: int = 16) -> QIcon:
    """Crisp vector stacked-list queue glyph."""
    pixmap = _canvas(size)
    extent = float(size)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    pen = QPen(QColor(color))
    pen.setWidthF(max(1.3, extent * 0.1))
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    painter.setPen(pen)

    for y_frac in (0.28, 0.50, 0.72):
        y = extent * y_frac
        painter.drawLine(QPointF(extent * 0.2, y), QPointF(extent * 0.8, y))
    painter.end()
    return QIcon(pixmap)


def settings_icon(color: str, size: int = 16) -> QIcon:
    """Crisp vector sliders glyph for settings buttons."""
    pixmap = _canvas(size)
    extent = float(size)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)

    pen = QPen(QColor(color))
    pen.setWidthF(max(1.2, extent * 0.09))
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    painter.setPen(pen)
    painter.setBrush(QColor(color))

    for y_frac, knob_x in ((0.30, 0.36), (0.52, 0.68), (0.74, 0.44)):
        y = extent * y_frac
        painter.drawLine(QPointF(extent * 0.18, y), QPointF(extent * 0.82, y))
        painter.drawEllipse(QPointF(extent * knob_x, y), extent * 0.08, extent * 0.08)
    painter.end()
    return QIcon(pixmap)


def dark_mode_icon(dark_mode: bool, size: int = 16) -> QIcon:
    """Icon for the dark-mode toggle: a sun while dark, a moon while light.

    The button offers the mode you would switch *to*, which is why the sun
    appears when dark mode is already on.
    """
    return sun_icon(_FG_DARK, size) if dark_mode else moon_icon(_FG_LIGHT, size)

import re
def load_svg_icon(svg_text: str, color: str, size: int = 128, offset_x: float = 0.0, offset_y: float = 0.0) -> QIcon:
    import re
    from PySide6.QtGui import QIcon, QPixmap, QPainter
    from PySide6.QtSvg import QSvgRenderer
    from PySide6.QtCore import Qt, QByteArray, QRectF
    
    svg_text = re.sub(r'\b(?:width|height)="[^"]*"', "", svg_text)
    svg_text = re.sub(r'\bfill="[^"]*"', "", svg_text)
    svg_text = svg_text.replace("<svg ", f'<svg fill="{color}" ')
    svg_text = svg_text.replace("<path ", f'<path fill="{color}" ')
    
    renderer = QSvgRenderer(QByteArray(svg_text.encode("utf-8")))
    
    s = float(size)
    dx = float(offset_x)
    dy = float(offset_y)
    
    # EXACT 1:1 pixel rendering for flawless Windows QIcon matching
    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.GlobalColor.transparent)
    
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    
    renderer.render(painter, QRectF(dx, dy, s, s))
    painter.end()
    
    return QIcon(pixmap)


def app_icon_path() -> Optional[Path]:
    """Return the path to the bundled ``m4bmaker.ico`` app icon, if present."""
    candidates: list[Path] = []
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        candidates.append(
            Path(meipass) / "m4bmaker" / "gui" / "resources" / "m4bmaker.ico"
        )
    candidates.append(Path(__file__).resolve().parent / "resources" / "m4bmaker.ico")
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def app_icon() -> QIcon:
    """Load the m4Bookmaker application icon for titlebar and taskbar use."""
    path = app_icon_path()
    return QIcon(str(path)) if path is not None else QIcon()
