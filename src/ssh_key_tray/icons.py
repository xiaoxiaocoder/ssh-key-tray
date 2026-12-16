"""Tray icon rendering.

The icon is generated in memory with Pillow, so the distributed binary has
no external image asset to ship or lose.
"""

from __future__ import annotations

from PIL import Image, ImageDraw

_BLUE = (52, 152, 219, 255)
_DARK_BLUE = (20, 80, 140, 255)
_WHITE = (255, 255, 255, 255)


def make_icon_image(size: int = 64) -> Image.Image:
    """Return a key-shaped RGBA icon at *size* x *size* pixels."""
    if size <= 0:
        raise ValueError("size must be a positive integer")

    scale = size / 64.0
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)

    def box(coords):
        return [int(value * scale) for value in coords]

    width = max(1, int(round(2 * scale)))
    # Key head (ring) and hole.
    draw.ellipse(box([6, 24, 30, 48]), fill=_BLUE, outline=_DARK_BLUE, width=width)
    draw.ellipse(box([13, 30, 23, 42]), fill=_WHITE)
    # Shaft and teeth.
    draw.rectangle(box([30, 33, 58, 39]), fill=_BLUE, outline=_DARK_BLUE)
    draw.rectangle(box([48, 39, 52, 46]), fill=_BLUE)
    draw.rectangle(box([54, 39, 58, 45]), fill=_BLUE)
    return image
