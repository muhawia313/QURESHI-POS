import os
from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor, QFont
from PySide6.QtCore import QSize, Qt, QByteArray
from PySide6.QtSvg import QSvgRenderer
from io import BytesIO

_icon_cache = {}
_BASE = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'Assist', 'icon')
_FALLBACK = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'assets', 'icons')

# Inline SVG data for icons that may not exist as files
_INLINE_SVGS = {
    'language': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="%23{COLOR}"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-1 17.93c-3.95-.49-7-3.85-7-7.93 0-.62.08-1.21.21-1.79L9 15v1c0 1.1.9 2 2 2v1.93zm6.9-2.54c-.26-.81-1-1.39-1.9-1.39h-1v-3c0-.55-.45-1-1-1H8v-2h2c.55 0 1-.45 1-1V7h2c1.1 0 2-.9 2-2v-.41c2.93 1.19 5 4.06 5 7.41 0 2.08-.8 3.97-2.1 5.39z"/></svg>',
    'transfer': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="%23{COLOR}"><path d="M16 3l-4 4h3v10h-3l4 4 4-4h-3V7h3L16 3zM8 3L4 7h3v10H4l4 4 4-4H9V7h3L8 3z"/></svg>',
    'history': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="%23{COLOR}"><path d="M13 3a9 9 0 0 0-9 9H1l3.89 3.89.07.14L9 12H6c0-3.87 3.13-7 7-7s7 3.13 7 7-3.13 7-7 7c-1.93 0-3.68-.79-4.94-2.06l-1.42 1.42A8.954 8.954 0 0 0 13 21a9 9 0 0 0 0-18zm-1 5v5l4.28 2.54.72-1.21-3.5-2.08V8H12z"/></svg>',
    'select-all': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="%23{COLOR}"><path d="M3 5h2V3c-1.1 0-2 .9-2 2zm0 4h2V7H3v2zm4 12h2v-2H7v2zm-4-8h2v-2H3v2zm0 8h2v-2H3v2zm8-16h2V3h-2v2zm8 0v2h2c0-1.1-.9-2-2-2zm-8 16h2v-2h-2v2zm8-12h-2v2h2V7zm0 8h2v-2h-2v2zm-4-4h-2v2h2v-2zm4 0h-2v2h2v-2zm-8 4h-2v2h2v-2z"/></svg>',
    'select-none': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="%23{COLOR}"><path d="M3 13h2v-2H3v2zm0 4h2v-2H3v2zm2 4v-2H3c0 1.1.9 2 2 2zM3 9h2V7H3v2zm12 12h2v-2h-2v2zm4-18H9c-1.11 0-2 .9-2 2v10c0 1.1.89 2 2 2h10c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2zm0 12H9V5h10v10zm-8 6h2v-2h-2v2zm-4 0h2v-2H7v2z"/></svg>',
    'card': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="%23{COLOR}"><path d="M20 4H4c-1.11 0-1.99.89-1.99 2L2 18c0 1.11.89 2 2 2h16c1.11 0 2-.89 2-2V6c0-1.11-.89-2-2-2zm0 14H4v-6h16v6zm0-10H4V6h16v2z"/></svg>',
    'split': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="%23{COLOR}"><path d="M3 17h2v2H3v-2zm0-4h2v2H3v-2zm0-4h2v2H3V9zm0-4h2v2H3V5zm4 0h2v2H7V5zm0 16h2v-2H7v2zm4-16h2v2h-2V5zm0 16h2v-2h-2v2zm4-16h2v2h-2V5zm0 16h2v-2h-2v2zm4-12h2v2h-2V9zm0 4h2v2h-2v-2zm0-8h2v2h-2V5zm0 12h2v2h-2v-2z"/></svg>',
    'hold': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="%23{COLOR}"><path d="M6 19h4V5H6v14zm8-14v14h4V5h-4z"/></svg>',
    'discount': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="%23{COLOR}"><path d="M12 2L1 21h22L12 2zm0 4l7.53 13H4.47L12 6zm-1 7h2v2h-2zm0-4h2v4h-2z"/></svg>',
    'easypaisa': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="%23{COLOR}"><path d="M21 16v-2l-8-5V3.5c0-.83-.67-1.5-1.5-1.5S10 2.67 10 3.5V9l-8 5v2h2l1.19-1.19L8 17.5V21h2v-4l-2.2-2.2L10 13.5V12l2 1.25 2-1.25v1.5l2.2 2.2L14 17v4h2v-3.5l2.81-3.69L20 16h1z"/></svg>',
    'jazzcash': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="%23{COLOR}"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm0 18c-4.41 0-8-3.59-8-8s3.59-8 8-8 8 3.59 8 8-3.59 8-8 8zm-1-13h2v6h-2zm0 8h2v2h-2z"/></svg>',
    'arrow-up': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="%23{COLOR}"><path d="M7.41 15.41L12 10.83l4.59 4.58L18 14l-6-6-6 6z"/></svg>',
    'arrow-down': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="%23{COLOR}"><path d="M7.41 8.59L12 13.17l4.59-4.58L18 10l-6 6-6-6z"/></svg>',
    'undo': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="%23{COLOR}"><path d="M12.5 8c-2.65 0-5.05.99-6.9 2.6L2 7v9h9l-3.62-3.62c1.39-1.16 3.16-1.88 5.12-1.88 3.54 0 6.55 2.31 7.6 5.5l2.37-.78C21.08 11.03 17.15 8 12.5 8z"/></svg>',
    'redo': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="%23{COLOR}"><path d="M18.4 10.6C16.55 8.99 14.15 8 11.5 8c-4.65 0-8.58 3.03-9.96 7.22L3.9 16c1.05-3.19 4.06-5.5 7.6-5.5 1.96 0 3.73.72 5.12 1.88L13 16h9V7l-3.6 3.6z"/></svg>',
    'about': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="%23{COLOR}"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 15h-2v-6h2v6zm0-8h-2V7h2v2z"/></svg>',
    'product': '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="%23{COLOR}"><path d="M20 2H4c-1.1 0-2 .9-2 2v16c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2zm-1 9h-7V4h7v7zm-9-7v7H4V4h6zm-6 9h6v7H4v-7zm9 7v-7h7v7h-7z"/></svg>',
}

def _get_svg_path(name):
    """Check Assist/icon first, then assets/icons."""
    for base in (_BASE, _FALLBACK):
        for ext in ('.svg',):
            path = os.path.join(base, name + ext)
            if os.path.isfile(path):
                return path
    return None

def _render_inline_svg(name, color='#FFFFFF'):
    """Generate inline SVG for known icons."""
    svg_content = _INLINE_SVGS.get(name)
    if not svg_content:
        # Generate a simple fallback
        return _generate_fallback_svg(name[:2].upper(), color)
    svg_content = svg_content.replace('{COLOR}', color.lstrip('#'))
    return svg_content

def _generate_fallback_svg(text, color='#FFFFFF'):
    """Create a simple SVG with text for unknown icons."""
    c = color.lstrip('#')
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><rect width="24" height="24" rx="4" fill="%23{c}" opacity="0.2"/><text x="12" y="16" text-anchor="middle" font-size="10" fill="%23{c}" font-family="sans-serif">{text}</text></svg>'

import re
_re_fill = re.compile(r'fill="#([0-9a-fA-F]{3,6})"')
_re_fill_url = re.compile(r'fill="%23([0-9a-fA-F]{3,6})"')
_re_stroke = re.compile(r'stroke="#([0-9a-fA-F]{6})"')
_re_stroke_url = re.compile(r'stroke="%23([0-9a-fA-F]{6})"')
_re_fill_style = re.compile(r'fill:#[0-9a-fA-F]{6}')
_re_css_fill = re.compile(r'(\.\w+\s*\{[^}]*?)fill:#[0-9a-fA-F]{6}')

def _recolor_svg(content, color):
    """Replace all fill/stroke colors in SVG content with the given color."""
    c = color.lstrip('#')
    content = _re_fill.sub(r'fill="%23' + c + '"', content)
    content = _re_fill_url.sub(r'fill="%23' + c + '"', content)
    content = _re_stroke.sub(r'stroke="%23' + c + '"', content)
    content = _re_stroke_url.sub(r'stroke="%23' + c + '"', content)
    content = _re_css_fill.sub(r'\1fill:%23' + c, content)
    content = _re_fill_style.sub(r'fill:%23' + c, content)
    return content

def _render_svg(svg_str):
    """Render an SVG string to a QIcon."""
    renderer = QSvgRenderer(QByteArray(svg_str.encode('utf-8')))
    pix = QPixmap(24, 24)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    renderer.render(painter)
    painter.end()
    return QIcon(pix)

def get_icon(name, color='#FFFFFF'):
    """Load icon from file or generate inline SVG. Cached."""
    cache_key = f'{name}_{color}'
    if cache_key in _icon_cache:
        return _icon_cache[cache_key]
    svg_str = None
    path = _get_svg_path(name)
    if path:
        with open(path, 'r', encoding='utf-8') as f:
            svg_str = f.read()
        svg_str = _recolor_svg(svg_str, color)
    else:
        svg_str = _render_inline_svg(name, color)
    icon = _render_svg(svg_str)
    _icon_cache[cache_key] = icon
    return icon

def set_icon(button, name, color='#FFFFFF'):
    """Convenience: set icon on a QPushButton/QToolButton."""
    icon = get_icon(name, color)
    button.setIcon(icon)
    button.setIconSize(QSize(18, 18))

def set_icon_by_path(button, path, size=18):
    """Set icon from an explicit file path."""
    if os.path.isfile(path):
        icon = QIcon(path)
        button.setIcon(icon)
        button.setIconSize(QSize(size, size))
