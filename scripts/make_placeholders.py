#!/usr/bin/env python3
"""Generate simple geometric placeholder images (no photographs of people).

Writes:
  layout/img-template/*.png  — plain gray holes for the layout template
  examples/img-raw/*.png     — labeled example art for the sample edition
"""
import math
import os
from PIL import Image, ImageDraw, ImageFont

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Matches render.py HOLES output sizes (and template CSS).
TEMPLATE = {
    "a1-lead.png": (1146, 484),
    "a1-weather.png": (541, 233),
    "a2-fable.png": (1146, 385),
    "a2-hf.png": (1146, 341),
    "a3-lead.png": (1146, 319),
    "a3-cindy.png": (541, 174),
    "comic-1.png": (563, 563),
    "comic-2.png": (563, 563),
    "comic-3.png": (563, 563),
}

# Raw inputs are larger than the output so cropping/resize has something to work with.
RAW = {
    "a1-lead": (1600, 700, "photo", "EXAMPLE PHOTO", "lab demo"),
    "a1-weather": (800, 360, "photo", "EXAMPLE PHOTO", "clear skies"),
    "a2-feature": (1600, 600, "photo", "EXAMPLE PHOTO", "workshop"),
    "a2-hf": (1600, 560, "photo", "EXAMPLE PHOTO", "models"),
    "a3-lead": (1600, 480, "photo", "EXAMPLE PHOTO", "library talk"),
    "a3-town": (800, 280, "photo", "EXAMPLE PHOTO", "market"),
    "comic-1": (800, 800, "comic", "", "setup"),
    "comic-2": (800, 800, "comic", "", "middle"),
    "comic-3": (800, 800, "comic", "", "turn"),
}


def font(size):
    for path in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        os.path.join(REPO, "fonts", "LibreFranklin-Bold.ttf"),
    ):
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def gray_template(size):
    im = Image.new("L", size, 210)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, size[0] - 1, size[1] - 1], outline=160)
    return im


def hatch_photo(w, h, label, caption):
    im = Image.new("RGB", (w, h), (214, 214, 210))
    d = ImageDraw.Draw(im)
    # Soft geometric landscape: sky band, ground, a few blocks and a circle.
    d.rectangle([0, 0, w, int(h * 0.58)], fill=(196, 200, 206))
    d.rectangle([0, int(h * 0.58), w, h], fill=(176, 176, 170))
    d.polygon(
        [(0, int(h * 0.58)), (int(w * 0.35), int(h * 0.32)), (int(w * 0.70), int(h * 0.58))],
        fill=(168, 172, 176),
    )
    # Building blocks
    bx, by, bw, bh = int(w * 0.62), int(h * 0.30), int(w * 0.22), int(h * 0.40)
    d.rectangle([bx, by, bx + bw, by + bh], fill=(120, 120, 118), outline=(60, 60, 60), width=3)
    d.rectangle([bx + bw // 3, by + bh // 3, bx + 2 * bw // 3, by + bh], fill=(90, 90, 88))
    # Sun / moon
    r = max(18, h // 10)
    cx, cy = int(w * 0.16), int(h * 0.22)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(230, 230, 226), outline=(80, 80, 80), width=3)
    # Foreground rule
    d.rectangle([0, h - 8, w, h], fill=(90, 90, 88))
    f = font(max(22, h // 8))
    # Centered EXAMPLE PHOTO label
    bbox = d.textbbox((0, 0), label, font=f)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text(((w - tw) / 2, (h - th) / 2 - 8), label, fill=(40, 40, 40), font=f)
    f2 = font(max(16, h // 14))
    bbox = d.textbbox((0, 0), caption, font=f2)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    d.text(((w - tw) / 2, (h - th) / 2 + h // 8), caption, fill=(50, 50, 50), font=f2)
    return im


def comic_panel(w, h, kind):
    """High-contrast line art of a generic geometric robot — not a likeness."""
    im = Image.new("RGB", (w, h), (255, 255, 255))
    d = ImageDraw.Draw(im)
    # Border flush with edges (newspaper comic style)
    m = 8
    d.rectangle([0, 0, w - 1, h - 1], outline=(0, 0, 0), width=6)

    # A simple robot: circle head, rectangle body, stick arms/legs
    cx, cy = w // 2, int(h * 0.34)
    head_r = int(w * 0.13)
    d.ellipse([cx - head_r, cy - head_r, cx + head_r, cy + head_r], outline=(0, 0, 0), width=6)
    # Dot eyes
    er = 7
    d.ellipse([cx - 22 - er, cy - 8 - er, cx - 22 + er, cy - 8 + er], fill=(0, 0, 0))
    d.ellipse([cx + 22 - er, cy - 8 - er, cx + 22 + er, cy - 8 + er], fill=(0, 0, 0))
    # Body
    bx0, by0 = cx - int(w * 0.14), cy + head_r + 8
    bx1, by1 = cx + int(w * 0.14), int(h * 0.70)
    d.rectangle([bx0, by0, bx1, by1], outline=(0, 0, 0), width=6)
    # Antenna
    d.line([cx, cy - head_r, cx, cy - head_r - 28], fill=(0, 0, 0), width=6)
    d.ellipse([cx - 7, cy - head_r - 42, cx + 7, cy - head_r - 28], outline=(0, 0, 0), width=5)

    if kind == "setup":
        # Holding a blank rectangle (a "page")
        px0, py0 = bx1 + 10, by0 + 10
        d.rectangle([px0, py0, px0 + 90, py0 + 110], outline=(0, 0, 0), width=5)
        d.line([bx1, by0 + 40, px0, py0 + 40], fill=(0, 0, 0), width=6)
        d.line([bx0, by0 + 40, bx0 - 50, by0 + 90], fill=(0, 0, 0), width=6)
    elif kind == "middle":
        # Coffee cup spilling: oval + drops
        cup_x, cup_y = bx1 + 40, by0 + 50
        d.ellipse([cup_x, cup_y, cup_x + 70, cup_y + 40], outline=(0, 0, 0), width=5)
        d.arc([cup_x + 10, cup_y - 8, cup_x + 40, cup_y + 22], 200, 20, fill=(0, 0, 0), width=5)
        for i, dx in enumerate((8, 24, 40)):
            d.ellipse([cup_x + dx, cup_y + 48 + i * 8, cup_x + dx + 10, cup_y + 62 + i * 8], outline=(0, 0, 0), width=3)
        d.line([bx1, by0 + 40, cup_x, cup_y + 16], fill=(0, 0, 0), width=6)
        d.line([bx0, by0 + 40, bx0 - 40, by1 - 10], fill=(0, 0, 0), width=6)
    else:
        # Reading the finished page, one arm raised
        px0, py0 = bx0 - 110, by0 + 8
        d.rectangle([px0, py0, px0 + 90, py0 + 110], outline=(0, 0, 0), width=5)
        d.line([px0 + 16, py0 + 24, px0 + 74, py0 + 24], fill=(0, 0, 0), width=3)
        d.line([px0 + 16, py0 + 40, px0 + 74, py0 + 40], fill=(0, 0, 0), width=3)
        d.line([px0 + 16, py0 + 56, px0 + 60, py0 + 56], fill=(0, 0, 0), width=3)
        d.line([bx0, by0 + 36, px0 + 90, py0 + 50], fill=(0, 0, 0), width=6)
        d.line([bx1, by0 + 20, bx1 + 50, by0 - 30], fill=(0, 0, 0), width=6)

    # Legs
    foot = int(h * 0.86)
    d.line([cx - 30, by1, cx - 30, foot], fill=(0, 0, 0), width=6)
    d.line([cx + 30, by1, cx + 30, foot], fill=(0, 0, 0), width=6)
    d.line([cx - 50, foot, cx - 10, foot], fill=(0, 0, 0), width=6)
    d.line([cx + 10, foot, cx + 50, foot], fill=(0, 0, 0), width=6)
    return im


def main():
    tpl_dir = os.path.join(REPO, "layout", "img-template")
    raw_dir = os.path.join(REPO, "examples", "img-raw")
    os.makedirs(tpl_dir, exist_ok=True)
    os.makedirs(raw_dir, exist_ok=True)

    for name, size in TEMPLATE.items():
        gray_template(size).save(os.path.join(tpl_dir, name))
        print("template", name, size)

    for name, (w, h, kind, label, caption) in RAW.items():
        if kind == "comic":
            im = comic_panel(w, h, caption)
        else:
            im = hatch_photo(w, h, label, caption)
        path = os.path.join(raw_dir, f"{name}.png")
        im.save(path)
        print("raw", name, im.size)

    print("done")


if __name__ == "__main__":
    main()
