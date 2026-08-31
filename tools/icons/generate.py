#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.14"
# dependencies = ["pillow>=11"]
# ///
"""Derive the web client's icons from the glyph and the palette.

    uv run tools/icons/generate.py

Two sources, both in `assets/`: `app-icon-glyph.png`, the mark on transparency,
and `palette.json`. Everything the browser and the home screen need is composed
from them, so the set cannot drift from the design and a new design is one
command rather than an afternoon in an online converter.

**Every icon is a full square with no transparency.** That is what a `maskable`
icon has to be — a launcher applies its own mask, and transparency around a
pre-rounded shape shows as wedges — and it is what iOS wants, since it renders
transparency black rather than masking it. The rounding is the platform's to
apply, not ours to bake in.
"""

import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "assets"
PUBLIC = ROOT / "apps" / "web" / "public"

# The mark's longest side, as a fraction of the icon. The design as delivered
# used 60%, which is comfortably inside the circle of 80% diameter a maskable
# icon has to survive, and inside the 66% square an Android adaptive icon does.
GLYPH_FRACTION = 0.60

# An exported PNG carries dust: pixels at alpha 1 to 7, invisible, spread to the
# edges of the canvas. Pillow's getbbox() counts them, so trimming by it puts
# the mark in the wrong place — it reported a bounding box touching two edges
# for a mark that is plainly centred.
DUST = 8

FAVICON_SIZES = [16, 32, 48]
MANIFEST_SIZES = [192, 512]
APPLE_TOUCH_SIZE = 180


def trimmed(glyph: Image.Image) -> Image.Image:
    """The mark with its transparent surround removed, dust and all."""
    solid = glyph.getchannel("A").point(lambda value: 255 if value > DUST else 0)
    box = solid.getbbox()
    if box is None:
        raise SystemExit("The glyph is entirely transparent.")
    return glyph.crop(box)


def composed(glyph: Image.Image, background: str, size: int) -> Image.Image:
    """The mark centred on a square of the background colour."""
    canvas = Image.new("RGB", (size, size), background)

    target = round(size * GLYPH_FRACTION)
    width, height = glyph.size
    scale = target / max(width, height)
    mark = glyph.resize(
        (max(1, round(width * scale)), max(1, round(height * scale))),
        Image.Resampling.LANCZOS,
    )

    canvas.paste(
        mark,
        ((size - mark.width) // 2, (size - mark.height) // 2),
        mask=mark.getchannel("A"),
    )
    return canvas


def main() -> None:
    palette = json.loads((ASSETS / "palette.json").read_text())
    background = palette["background"]
    glyph = trimmed(Image.open(ASSETS / "app-icon-glyph.png").convert("RGBA"))
    print(f"glyph {glyph.width}x{glyph.height} on {background}")

    for size in MANIFEST_SIZES:
        # One file per size serving both purposes: the mark sits well inside the
        # safe circle and the square is filled, which is what makes it honest to
        # declare the same file as `maskable`.
        name = f"icon-{size}.png"
        composed(glyph, background, size).save(PUBLIC / name, optimize=True)
        print(f"  {name:24} {size}x{size}")

    # iOS does not mask a transparent icon, it renders the transparency black.
    composed(glyph, background, APPLE_TOUCH_SIZE).save(
        PUBLIC / "apple-touch-icon.png", optimize=True
    )
    print(f"  {'apple-touch-icon.png':24} {APPLE_TOUCH_SIZE}x{APPLE_TOUCH_SIZE}")

    largest = max(FAVICON_SIZES)
    composed(glyph, background, largest).save(
        PUBLIC / "favicon.ico", sizes=[(s, s) for s in FAVICON_SIZES]
    )
    print(f"  {'favicon.ico':24} {', '.join(f'{s}x{s}' for s in FAVICON_SIZES)}")


if __name__ == "__main__":
    main()
