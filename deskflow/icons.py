"""Deskflow's own icons, drawn as SVG and rendered to QIcon at runtime."""
from __future__ import annotations

import sys

if sys.platform == "win32":
    import winreg

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

TEAL_DARK = "#0F6E56"   # on light backgrounds
TEAL_LIGHT = "#5DCAA5"  # on dark backgrounds

_SIT = (
    '<rect x="2.5" y="11.5" width="19" height="3" rx="1.5" fill="{c}"/>'
    '<rect x="10.6" y="14.5" width="2.8" height="5" fill="{c}"/>'
    '<rect x="6" y="19.5" width="12" height="2.2" rx="1.1" fill="{c}"/>'
)
_STAND = (
    '<rect x="2.5" y="3.5" width="19" height="3" rx="1.5" fill="{c}"/>'
    '<rect x="10.6" y="6.5" width="2.8" height="13" fill="{c}"/>'
    '<rect x="6" y="19.5" width="12" height="2.2" rx="1.1" fill="{c}"/>'
    '<path d="M17.5 13.5 L19.5 11 L21.5 13.5" fill="none" stroke="{c}" stroke-width="1.6" '
    'stroke-linecap="round" stroke-linejoin="round"/>'
)
# Badges are drawn in a 24x24 frame, top-right corner.
_BADGE_PAUSE = (
    '<circle cx="18.5" cy="6" r="5" fill="{bg}"/>'
    '<rect x="16.6" y="3.6" width="1.3" height="4.8" rx=".6" fill="{fg}"/>'
    '<rect x="19.1" y="3.6" width="1.3" height="4.8" rx=".6" fill="{fg}"/>'
)
_BADGE_ERROR = (
    '<circle cx="18.5" cy="6" r="5" fill="#E24B4A"/>'
    '<path d="M16.7 4.2 L20.3 7.8 M20.3 4.2 L16.7 7.8" stroke="#fff" stroke-width="1.4" '
    'stroke-linecap="round"/>'
)


# macOS menu bar: monochrome template images, coloured by the system. Badge symbols are holes.
_BADGE_RING = '<circle cx="18.5" cy="6" r="6.2"/>'  # cleared around the badge
_MASK_BADGE_PAUSE = (
    '<path fill="#000" fill-rule="evenodd" d="M13.5 6a5 5 0 1 0 10 0a5 5 0 1 0 -10 0Z'
    'M16.5 3.6h1.4v4.8h-1.4ZM19.1 3.6h1.4v4.8h-1.4Z"/>'
)
_MASK_BADGE_ERROR = (
    '<path fill="#000" fill-rule="evenodd" d="M13.5 6a5 5 0 1 0 10 0a5 5 0 1 0 -10 0Z'
    'M17.7 2.8h1.6v3.8h-1.6ZM17.7 7.5h1.6v1.6h-1.6Z"/>'
)


def _svg(body: str) -> bytes:
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">{body}</svg>'.encode()


def _icon_from_svg(svg: bytes, sizes=(16, 20, 24, 32, 48, 64, 256)) -> QIcon:
    renderer = QSvgRenderer(QByteArray(svg))
    icon = QIcon()
    for size in sizes:
        pm = QPixmap(size, size)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        renderer.render(p, QRectF(0, 0, size, size))
        p.end()
        icon.addPixmap(pm)
    return icon


def taskbar_is_light() -> bool:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize") as k:
            return bool(winreg.QueryValueEx(k, "SystemUsesLightTheme")[0])
    except OSError:
        return False


def tray_icon(state: str, badge: str | None = None) -> QIcon:
    """state: 'sit' | 'stand'; badge: None | 'paused' | 'error'."""
    base = _STAND if state == "stand" else _SIT
    if sys.platform == "darwin":
        return _menu_bar_icon(base, badge)
    light = taskbar_is_light()
    if badge == "paused":
        color = "#888780" if light else "#B4B2A9"
        extra = _BADGE_PAUSE.format(bg="#BA7517" if light else "#EF9F27", fg="#fff" if light else "#412402")
    elif badge == "away":  # desk not nearby: a normal state, so just greyed out
        color = "#888780" if light else "#B4B2A9"
        extra = ""
    elif badge == "error":
        color = "#B4B2A9" if light else "#5F5E5A"
        extra = _BADGE_ERROR
    else:
        color = TEAL_DARK if light else TEAL_LIGHT
        extra = ""
    return _icon_from_svg(_svg(base.format(c=color) + extra))


def _menu_bar_icon(base: str, badge: str | None) -> QIcon:
    icon = QIcon()
    badge_svg = {"paused": _MASK_BADGE_PAUSE, "error": _MASK_BADGE_ERROR}.get(badge)
    for size in (18, 22, 36, 44, 66):
        pm = QPixmap(size, size)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = QRectF(0, 0, size, size)
        p.setOpacity(0.45 if badge else 1.0)
        QSvgRenderer(QByteArray(_svg(base.format(c="#000")))).render(p, rect)
        p.setOpacity(1.0)
        if badge_svg:
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationOut)
            QSvgRenderer(QByteArray(_svg(_BADGE_RING))).render(p, rect)
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
            QSvgRenderer(QByteArray(_svg(badge_svg))).render(p, rect)
        p.end()
        icon.addPixmap(pm)
    icon.setIsMask(True)
    return icon


def app_icon() -> QIcon:
    """App/window icon: white standing desk on a teal rounded square."""
    body = '<rect x="0" y="0" width="24" height="24" rx="5.5" fill="#1D9E75"/>' + \
        '<g transform="translate(3 3) scale(0.75)">' + _STAND.format(c="#ffffff") + "</g>"
    return _icon_from_svg(_svg(body))


def status_dot(color: str) -> QPixmap:
    return _icon_from_svg(_svg(f'<circle cx="12" cy="12" r="8" fill="{color}"/>'), sizes=(24,)).pixmap(12, 12)


def glyph(state: str, color: str, size: int) -> QPixmap:
    base = _STAND if state == "stand" else _SIT
    return _icon_from_svg(_svg(base.format(c=color)), sizes=(size,)).pixmap(size, size)
