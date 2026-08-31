#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.14"
# dependencies = ["pillow>=11"]
# ///
"""Derive the web client's icons from the one master.

    uv run tools/icons/generate.py

The master is `assets/app-icon.png`, a 1024px square. Everything the browser and
the home screen need is generated from it, so the set cannot drift from the
design and a new design is one command rather than an afternoon in an online
converter.

**The corners of the master are black, not transparent.** Whatever produced it
flattened the rounded artwork onto black, which is invisible in a file browser
and wrong everywhere it matters: a launcher applies its own mask, so a home
screen would show black wedges around a rounded square. Every icon written here
is therefore filled out to a full square in the background colour — which is
also exactly what a `maskable` icon has to be, and what iOS wants, since it
refuses transparency and would render it black as well.
"""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
MASTER = ROOT / "assets" / "app-icon.png"
PUBLIC = ROOT / "apps" / "web" / "public"

# Sampled from the master rather than typed in, so the two cannot disagree.
BACKGROUND_AT = (12, 512)

# How far from the corner's own colour a pixel may be and still count as part of
# the flattened corner. The corner is found by filling inwards from each of the
# four of them, not by looking at how dark a pixel is: the glyph's brown is
# *darker* than the anti-aliased edge, so a brightness threshold erases the
# artwork and leaves the corner. It was tried, and the icon came out blank.
CORNER_TOLERANCE = 60

# The filled region is grown by this much before compositing, to swallow the
# anti-aliased ramp where the rounded edge met the black. It eats a few pixels
# of the artwork's own edge, which is the background colour there anyway.
EDGE_BLEED = 4

FAVICON_SIZES = [16, 32, 48]
MANIFEST_SIZES = [192, 512]
APPLE_TOUCH_SIZE = 180


def squared(master: Image.Image, background: tuple[int, int, int]) -> Image.Image:
    """The artwork on a full square of its own background colour."""
    width, height = master.size
    # Pure green, because nothing in the artwork has a green channel at 255 —
    # the background is 225 and the glyph far below — so the filled region can
    # be recovered from that one channel rather than by walking every pixel.
    marker = (0, 255, 0)

    filled = master.convert("RGB")
    for corner in ((0, 0), (width - 1, 0), (0, height - 1), (width - 1, height - 1)):
        ImageDraw.floodfill(filled, corner, marker, thresh=CORNER_TOLERANCE)

    # Everything the fill reached is outside the artwork.
    outside = filled.getchannel("G").point(lambda value: 255 if value == 255 else 0)

    outside = outside.filter(ImageFilter.MaxFilter(EDGE_BLEED * 2 + 1))
    outside = outside.filter(ImageFilter.GaussianBlur(1))
    keep = Image.eval(outside, lambda value: 255 - value)

    canvas = Image.new("RGB", master.size, background)
    canvas.paste(master.convert("RGB"), mask=keep)
    return canvas


def write(image: Image.Image, name: str, size: int) -> None:
    resized = image.resize((size, size), Image.Resampling.LANCZOS)
    resized.save(PUBLIC / name, optimize=True)
    print(f"  {name:26} {size}x{size}")


def main() -> None:
    master = Image.open(MASTER).convert("RGBA")
    background = master.convert("RGB").getpixel(BACKGROUND_AT)
    assert isinstance(background, tuple)
    print(f"master {master.size[0]}x{master.size[1]}, background #{'%02x%02x%02x' % background}")

    full = squared(master, background)

    for size in MANIFEST_SIZES:
        # One file per size serving both purposes: the artwork already sits well
        # inside the 80% circle a maskable icon has to survive, and filling the
        # square is what makes it safe to declare as one.
        write(full, f"icon-{size}.png", size)

    # iOS does not mask a transparent icon, it renders the transparency black.
    write(full, "apple-touch-icon.png", APPLE_TOUCH_SIZE)

    icon = full.resize((FAVICON_SIZES[-1],) * 2, Image.Resampling.LANCZOS)
    icon.save(PUBLIC / "favicon.ico", sizes=[(s, s) for s in FAVICON_SIZES])
    print(f"  {'favicon.ico':26} {', '.join(f'{s}x{s}' for s in FAVICON_SIZES)}")


if __name__ == "__main__":
    main()
