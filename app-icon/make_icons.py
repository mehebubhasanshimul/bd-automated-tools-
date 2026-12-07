#!/usr/bin/env python3
"""Generate Android launcher icon PNGs from the user's logo (base64 text in repo).

The user's logo is a detailed raster graphic, so it cannot be a vector drawable
and binary PNGs cannot be pushed to GitHub through the API (content is stored
as literal text). Instead the master JPG is stored as base64 TEXT in
app-icon/icon-master-1024.jpg.b64, and this script regenerates the mipmap PNGs
at build time.

Run before the Gradle build (CI installs Pillow first):
    pip install pillow && python3 app-icon/make_icons.py

It composites the logo centered at 72% size on a solid #0D0E26 background
(the logo's neon border stays inside the adaptive-icon safe zone, unclipped)
and writes, for each density:
    ic_launcher.png            (48/72/96/144/192 px)
    ic_launcher_round.png      (same image with a circular mask)
    ic_launcher_foreground.png (108/162/216/324/432 px, adaptive-icon layer)

Pure stdlib + Pillow. Idempotent — safe to run on every build.
"""
import base64
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
B64_FILE = ROOT / 'app-icon' / 'icon-master-1024.jpg.b64'
RES = ROOT / 'app' / 'src' / 'main' / 'res'
BG = (13, 14, 38)  # #0D0E26 — matches drawable/ic_launcher_background.xml
SCALE = 0.72  # logo size as a fraction of the canvas (adaptive safe zone)

# (density, launcher px, foreground px)
DENSITIES = [
    ('mdpi', 48, 108),
    ('hdpi', 72, 162),
    ('xhdpi', 96, 216),
    ('xxhdpi', 144, 324),
    ('xxxhdpi', 192, 432),
]


def composite(logo, size):
    """Logo centered at SCALE on a solid BG canvas of `size` px."""
    canvas = Image.new('RGB', (size, size), BG)
    art = int(round(size * SCALE))
    small = logo.resize((art, art), Image.LANCZOS)
    canvas.paste(small, ((size - art) // 2, (size - art) // 2))
    return canvas


def main():
    raw = base64.b64decode(''.join(B64_FILE.read_text().split()))
    logo = Image.open(BytesIO(raw)).convert('RGB')
    assert logo.size == (1024, 1024), f'unexpected master size {logo.size}'
    for density, launcher, foreground in DENSITIES:
        d = RES / f'mipmap-{density}'
        d.mkdir(parents=True, exist_ok=True)
        # launcher icon
        img = composite(logo, launcher)
        img.save(d / 'ic_launcher.png')
        # round icon: same image with a circular mask (transparent corners)
        rnd = img.convert('RGBA')
        mask = Image.new('L', (launcher, launcher), 0)
        ImageDraw.Draw(mask).ellipse([0, 0, launcher - 1, launcher - 1], fill=255)
        rnd.putalpha(mask)
        rnd.save(d / 'ic_launcher_round.png')
        # adaptive-icon foreground layer
        fg = composite(logo, foreground)
        fg.save(d / 'ic_launcher_foreground.png')
        print(f'{density}: launcher {launcher}px, foreground {foreground}px')
    print('OK: all mipmap PNGs regenerated from the user logo')


if __name__ == '__main__':
    main()
