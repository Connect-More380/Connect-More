"""QR "join with your phone" panel, drawn on top of existing kiosk screens.

The kiosk screens keep their own layout; this just adds a small corner box.
One shared URL for everyone (see net_server.py), so the code never changes
while the app runs and each screen can draw the same cached Surface.
"""

import pygame

from game.qr import make_qr_surface
from game.states import load_font, WHITE, GRAY, YELLOW

GREEN = (60, 220, 120)
PANEL = (20, 24, 40, 235)

_qr_cache = {}
_font_cache = {}


def _font(size):
    if size not in _font_cache:
        _font_cache[size] = load_font(size)
    return _font_cache[size]


def _qr(url, size):
    key = (url, size)
    if key not in _qr_cache:
        _qr_cache[key] = make_qr_surface(url, size)
    return _qr_cache[key]


def draw_join_panel(screen, net, caption, corner="bottomright", size=None, margin=20):
    """Draw a QR code with a caption in a screen corner.

    Returns the panel rect (or None if phone play is unavailable).
    """
    if net is None:
        return None

    w, h = screen.get_size()
    size = size or int(h * 0.24)
    qr = _qr(net.url, size)

    caption_font = _font(max(14, int(h * 0.024)))
    url_font = _font(max(12, int(h * 0.02)))
    lines = caption.split("\n")
    caption_images = [caption_font.render(line, True, WHITE) for line in lines]
    url_image = url_font.render(net.url.replace("http://", "").rstrip("/"), True, GRAY)

    pad = 10
    inner_w = max(qr.get_width(), url_image.get_width(), *(i.get_width() for i in caption_images))
    text_h = sum(i.get_height() for i in caption_images) + url_image.get_height() + 6
    rect = pygame.Rect(0, 0, inner_w + 2 * pad, text_h + qr.get_height() + 3 * pad)

    if "right" in corner:
        rect.right = w - margin
    else:
        rect.left = margin
    if "bottom" in corner:
        rect.bottom = h - margin
    else:
        rect.top = margin

    panel = pygame.Surface(rect.size, pygame.SRCALPHA)
    panel.fill(PANEL)
    screen.blit(panel, rect)
    pygame.draw.rect(screen, YELLOW, rect, 3, border_radius=8)

    y = rect.top + pad
    for image in caption_images:
        screen.blit(image, image.get_rect(midtop=(rect.centerx, y)))
        y += image.get_height()
    y += pad // 2
    screen.blit(qr, qr.get_rect(midtop=(rect.centerx, y)))
    y += qr.get_height() + 2
    screen.blit(url_image, url_image.get_rect(midtop=(rect.centerx, y)))
    return rect


def draw_connected_badge(screen, text="PHONE CONNECTED", corner="bottomright", margin=20):
    """Small green badge shown instead of the QR once a phone is paired."""
    w, h = screen.get_size()
    image = _font(max(14, int(h * 0.03))).render(text, True, GREEN)
    rect = image.get_rect()
    rect.inflate_ip(24, 14)
    rect.right = w - margin if "right" in corner else rect.right
    if "left" in corner:
        rect.left = margin
    rect.bottom = h - margin if "bottom" in corner else rect.bottom
    if "top" in corner:
        rect.top = margin
    panel = pygame.Surface(rect.size, pygame.SRCALPHA)
    panel.fill(PANEL)
    screen.blit(panel, rect)
    pygame.draw.rect(screen, GREEN, rect, 2, border_radius=8)
    screen.blit(image, image.get_rect(center=rect.center))
    return rect