#!/usr/bin/env python3
"""Export portfolio images from the case study boards in source-pdfs/.

For each board the script uses the sharpest source it can find:
  1. source-pdfs/<name>.png (or .jpg) if present. Export it from Adobe XD at
     2x or 3x for genuinely sharper images. Any width works; coordinates
     scale automatically.
  2. otherwise source-pdfs/<name>.pdf, rendered at its native resolution.
     XD flattens boards to 1 px per point, so a PDF never holds more detail
     than that, and the script does not upscale it.

Each panel is cropped, private details are blurred, and it is saved as WebP
(max 2400px long edge) plus a 1200px version for phones when it is larger
than that. Grid covers (4:5) are built from COVERS.

Usage:  python3 scripts/export.py [--only NAME] [--cache DIR]
Needs:  pdftoppm (poppler) and Pillow with WebP support.

Coordinates are in points on the 1920 pt wide board: (left, top, right, bottom).
"""
import argparse, os, subprocess, sys
from PIL import Image, ImageFilter, ImageOps

Image.MAX_IMAGE_PIXELS = None
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "source-pdfs")
OUT = os.path.join(ROOT, "public", "img", "work")
BOARD_WIDTH = 1920  # pt
MAX_EDGE = 2400
MID_EDGE = 1200
QUALITY = 90

# name: {key: (box, [blur boxes])}
CROPS = {
  "fulton-market-collection": {
    "lead":     ((0, 0, 1920, 1080), []),
    "concept":  ((110, 1290, 1810, 1580), []),
    "marks":    ((110, 1730, 1810, 2090), []),
    "buildings":((0, 2220, 1920, 3300), []),
    "cards":    ((900, 3300, 1920, 4380), []),
    "flyer":    ((140, 4534, 766, 5560), [(360, 5410, 766, 5560)]),
    "poster-1": ((858, 4534, 1294, 5140), []),
    "poster-2": ((1334, 4534, 1768, 5140), []),
  },
  "200-w-adams": {
    "lead":     ((0, 0, 1920, 1280), []),
    "sends":    ((900, 1980, 1920, 3130), [(960, 2930, 1920, 3110)]),
    "eblast-1": ((106, 3380, 642, 4794), [(106, 4640, 642, 4738)]),
    "eblast-2": ((694, 3380, 1230, 4794), [(694, 4640, 1230, 4738)]),
    "eblast-3": ((1282, 3380, 1818, 4794), [(1282, 4640, 1818, 4738)]),
    "ad-1":     ((228, 5250, 928, 5684), []),
    "ad-2":     ((978, 5250, 1702, 5684), []),
    "ad-3":     ((674, 5734, 1249, 6151), [(895, 6075, 1240, 6135)]),
  },
  "180-north-lasalle": {
    "lead":     ((0, 0, 1920, 1280), []),
    "logo":     ((106, 2190, 1820, 2786), []),
    "variants": ((106, 2834, 1820, 3124), []),
    "system":   ((106, 3854, 1820, 4286), []),
    "sends":    ((790, 4500, 1920, 5620), [(905, 5140, 1000, 5182), (1210, 5092, 1500, 5117), (1075, 5318, 1360, 5366), (1500, 5115, 1640, 5150), (1495, 5205, 1600, 5242), (1660, 5245, 1765, 5285)]),
    "eblast-spec":      ((106, 5884, 642, 6962), [(106, 6800, 642, 6905)]),
    "eblast-ownership": ((106, 7042, 642, 7982), [(106, 7810, 642, 7905)]),
    "eblast-transit":   ((694, 5884, 1230, 7302), [(694, 7180, 1230, 7302)]),
    "eblast-amenities": ((1284, 5884, 1820, 6926), [(1284, 6780, 1820, 6870)]),
    "eblast-availability": ((1284, 7008, 1820, 8148), [(1284, 7990, 1820, 8055)]),
  },
  "145-south-wells": {
    "lead":     ((0, 0, 1920, 1300), []),
    "photo-1":  ((0, 1310, 636, 1700), []),
    "photo-2":  ((646, 1310, 1280, 1700), []),
    "photo-3":  ((1292, 1310, 1920, 1700), []),
    "bay-1":    ((114, 2186, 1808, 2638), []),
    "bay-2":    ((114, 2730, 764, 3002), []),
    "bay-3":    ((792, 2730, 1426, 3002), []),
    "bay-4":    ((1454, 2730, 1808, 3002), []),
  },
}

# Grid covers, 4:5. One box is a straight crop. Several boxes are stacked top to
# bottom with a thin gap; the last one fills whatever height is left.
COVER_MAX_W = 1200
COVER_THUMB_W = 720
COVER_GAP = 12
COVERS = {
  "fulton-market-collection": [(1338, 4594, 1764, 5126)],   # 1035 W Lake poster
  "180-north-lasalle": [(902, 4500, 1798, 5620)],           # five email fan
  "200-w-adams": [(698, 3384, 1226, 4044)],                 # green email
  "145-south-wells": [(0, 510, 1920, 1300), (646, 1310, 1280, 1700)],  # sign over storefront
}


def load_board(name, cache):
    """Return (image, px per pt), preferring a high resolution PNG or JPG."""
    for ext in (".png", ".jpg", ".jpeg"):
        path = os.path.join(SRC, name + ext)
        if os.path.exists(path):
            im = Image.open(path).convert("RGB")
            return im, im.size[0] / BOARD_WIDTH
    png = os.path.join(cache, name + "-native.png")
    if not os.path.exists(png):
        subprocess.run(["pdftoppm", "-r", "72", "-png", "-singlefile",
                        os.path.join(SRC, name + ".pdf"), png[:-4]], check=True)
    im = Image.open(png).convert("RGB")
    return im, im.size[0] / BOARD_WIDTH


def fit(im, edge):
    w, h = im.size
    s = min(1, edge / max(w, h))
    return im.resize((round(w * s), round(h * s)), Image.LANCZOS) if s < 1 else im


def save(im, path):
    im.save(path, "WEBP", quality=QUALITY, method=6)


def make_cover(board, px, boxes):
    first = board.crop(px(boxes[0]))
    w = min(COVER_MAX_W, first.size[0])
    h = round(w * 5 / 4)
    if len(boxes) == 1:
        return ImageOps.fit(first, (w, h), Image.LANCZOS)
    canvas = Image.new("RGB", (w, h), board.getpixel((5, board.size[1] - 5)))
    y = 0
    for i, box in enumerate(boxes):
        im = board.crop(px(box))
        if i < len(boxes) - 1:
            im = im.resize((w, round(im.size[1] * w / im.size[0])), Image.LANCZOS)
        else:
            im = ImageOps.fit(im, (w, h - y), Image.LANCZOS)
        canvas.paste(im, (0, y))
        y += im.size[1] + COVER_GAP
    return canvas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=os.path.join(ROOT, ".render-cache"))
    ap.add_argument("--only")
    a = ap.parse_args()
    os.makedirs(a.cache, exist_ok=True)
    for name, crops in CROPS.items():
        if a.only and a.only != name:
            continue
        board, scale = load_board(name, a.cache)
        px = lambda box: tuple(round(v * scale) for v in box)
        print(f"{name}: {board.size[0]}px wide source ({scale:g} px per pt)")
        for blur in {b for c in crops.values() for b in c[1]}:
            region = board.crop(px(blur))
            board.paste(region.filter(ImageFilter.GaussianBlur(14 * scale)), px(blur)[:2])
        d = os.path.join(OUT, name)
        os.makedirs(d, exist_ok=True)
        for key, (box, _) in crops.items():
            im = board.crop(px(box))
            full = fit(im, MAX_EDGE)
            save(full, os.path.join(d, key + ".webp"))
            mid = os.path.join(d, key + "-1200.webp")
            if max(full.size) > MID_EDGE:
                save(fit(im, MID_EDGE), mid)
            elif os.path.exists(mid):
                os.remove(mid)
            print(f"  {key}.webp {full.size[0]}x{full.size[1]}")
        if name in COVERS:
            cover = make_cover(board, px, COVERS[name])
            save(cover, os.path.join(d, "cover.webp"))
            tw = min(COVER_THUMB_W, cover.size[0])
            save(cover.resize((tw, round(tw * 5 / 4)), Image.LANCZOS), os.path.join(d, "cover-thumb.webp"))
            print(f"  cover.webp {cover.size[0]}x{cover.size[1]}")


if __name__ == "__main__":
    sys.exit(main())
