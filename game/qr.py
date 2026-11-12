"""Render a QR code as a pygame Surface.

Uses `segno` (pure Python, BSD-3, bundled in ./vendor) to compute the module
matrix, then paints it with plain pygame rectangles, so Pillow and PNG
files are not needed on the Batocera box.
"""

import os
import sys

import pygame

_VENDOR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "vendor")
if os.path.isdir(_VENDOR) and _VENDOR not in sys.path:
    sys.path.insert(0, _VENDOR)

import segno  # noqa: E402  (import after sys.path tweak on purpose)

QUIET_ZONE = 4  # modules of white border; scanners need this
DARK = (0, 0, 0)
LIGHT = (255, 255, 255)


def make_qr_surface(text, target_size, exact=False):
    """Return a square Surface at most `target_size` px wide.

    Always dark-on-light with a quiet zone, because phone scanners are much
    less reliable with inverted or low-contrast codes. Error correction "M"
    survives a smudged or scratched touchscreen.

    By default the modules are drawn at a whole number of pixels (crisp, but
    the size jumps in steps). With exact=True the code is drawn crisp one
    step larger and smooth-scaled to exactly target_size, so the size can be
    tuned freely at the cost of slightly soft edges.
    """
    code = segno.make(text, error="m", boost_error=False)
    matrix = code.matrix
    modules = len(matrix) + 2 * QUIET_ZONE

    if exact:
        scale = max(1, -(-target_size // modules))  # round up
    else:
        scale = max(1, target_size // modules)
    size = modules * scale

    surface = pygame.Surface((size, size), 0, 32)
    surface.fill(LIGHT)
    for y, row in enumerate(matrix):
        for x, bit in enumerate(row):
            if bit:
                surface.fill(
                    DARK,
                    ((x + QUIET_ZONE) * scale, (y + QUIET_ZONE) * scale, scale, scale),
                )

    if exact and size != target_size:
        surface = pygame.transform.smoothscale(surface, (target_size, target_size))
    return surface