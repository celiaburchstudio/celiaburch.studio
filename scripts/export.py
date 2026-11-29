#!/usr/bin/env python3
"""Export portfolio images from the case study boards in source-pdfs/.

Each board is rendered at 2x (144 dpi, so 1 pt = 2 px), then cropped into
panels, contact details are blurred, and every panel is saved as WebP
(max 2400px long edge) plus a 1200px version for phones and a 900px grid thumbnail where requested.

Usage:  python3 scripts/export.py [--cache DIR]
Needs:  pdftoppm (poppler) and Pillow with WebP support.

Coordinates below are in PDF points: (left, top, right, bottom).
"""
import argparse, os, subprocess, sys
from PIL import Image, ImageFilter

Image.MAX_IMAGE_PIXELS = None
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "source-pdfs")
OUT = os.path.join(ROOT, "public", "img", "work")
SCALE = 2          # px per pt at 144 dpi
MAX_EDGE = 2400
THUMB_EDGE = 900
MID_EDGE = 1200
QUALITY = 82

# name: (box, blur_boxes, thumb)
CROPS = {
  "fulton-market-collection": {
    "hero":     ((1112, 0, 1920, 1080), [], True),
    "logo":     ((60, 290, 1060, 770), [], False),
    "concept":  ((110, 1290, 1810, 1580), [], False),
    "marks":    ((110, 1730, 1810, 2090), [], False),
    "buildings":((0, 2220, 1920, 3300), [], True),
    "cards":    ((900, 3300, 1920, 4380), [], False),
    "flyer":    ((140, 4534, 766, 5560), [(360, 5410, 766, 5560)], False),
    "poster-1": ((858, 4534, 1294, 5140), [], False),
    "poster-2": ((1334, 4534, 1768, 5140), [], False),
  },
  "200-w-adams": {
    "hero":     ((962, 0, 1920, 1280), [], True),
    "sends":    ((900, 1980, 1920, 3130), [(960, 2930, 1920, 3110)], True),
    "eblast-1": ((106, 3380, 642, 4794), [(106, 4640, 642, 4738)], False),
    "eblast-2": ((694, 3380, 1230, 4794), [(694, 4640, 1230, 4738)], False),
    "eblast-3": ((1282, 3380, 1818, 4794), [(1282, 4640, 1818, 4738)], False),
    "ad-1":     ((228, 5250, 928, 5684), [], False),
    "ad-2":     ((978, 5250, 1702, 5684), [], False),
    "ad-3":     ((674, 5734, 1249, 6151), [(895, 6075, 1240, 6135)], False),
  },
  "180-north-lasalle": {
    "hero":     ((962, 0, 1920, 1280), [], True),
    "logo":     ((106, 2190, 1820, 2786), [], False),
    "variants": ((106, 2834, 1820, 3124), [], False),
    "system":   ((106, 3854, 1820, 4286), [], False),
    "sends":    ((790, 4500, 1920, 5620), [(905, 5140, 1000, 5182), (1210, 5092, 1500, 5117), (1075, 5318, 1360, 5366), (1500, 5115, 1640, 5150), (1495, 5205, 1600, 5242), (1660, 5245, 1765, 5285)], True),
    "eblast-spec":      ((106, 5884, 642, 6962), [(106, 6800, 642, 6905)], False),
    "eblast-ownership": ((106, 7042, 642, 7982), [(106, 7810, 642, 7905)], False),
    "eblast-transit":   ((694, 5884, 1230, 7302), [(694, 7180, 1230, 7302)], False),
    "eblast-amenities": ((1284, 5884, 1820, 6926), [(1284, 6780, 1820, 6870)], False),
    "eblast-availability": ((1284, 7008, 1820, 8148), [(1284, 7990, 1820, 8055)], False),
  },
  "145-south-wells": {
    "hero":     ((0, 510, 1920, 1300), [], True),
    "photo-1":  ((0, 1310, 636, 1700), [], False),
    "photo-2":  ((646, 1310, 1280, 1700), [], False),
    "photo-3":  ((1292, 1310, 1920, 1700), [], True),
    "bay-1":    ((114, 2186, 1808, 2638), [], False),
    "bay-2":    ((114, 2730, 764, 3002), [], False),
    "bay-3":    ((792, 2730, 1426, 3002), [], False),
    "bay-4":    ((1454, 2730, 1808, 3002), [], False),
  },
}


def render(name, cache):
    png = os.path.join(cache, name + ".png")
    if not os.path.exists(png):
        subprocess.run(["pdftoppm", "-r", str(72 * SCALE), "-png", "-singlefile",
                        os.path.join(SRC, name + ".pdf"), png[:-4]], check=True)
    return Image.open(png).convert("RGB")


def px(box):
    return tuple(int(v * SCALE) for v in box)


def fit(im, edge):
    w, h = im.size
    s = min(1, edge / max(w, h))
    return im.resize((round(w * s), round(h * s)), Image.LANCZOS) if s < 1 else im


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=os.path.join(ROOT, ".render-cache"))
    ap.add_argument("--only")
    a = ap.parse_args()
    os.makedirs(a.cache, exist_ok=True)
    for name, crops in CROPS.items():
        if a.only and a.only != name:
            continue
        board = render(name, a.cache)
        for blur in {b for c in crops.values() for b in c[1]}:
            region = board.crop(px(blur))
            board.paste(region.filter(ImageFilter.GaussianBlur(14 * SCALE)), px(blur)[:2])
        d = os.path.join(OUT, name)
        os.makedirs(d, exist_ok=True)
        for key, (box, _, thumb) in crops.items():
            im = board.crop(px(box))
            full = fit(im, MAX_EDGE)
            full.save(os.path.join(d, key + ".webp"), "WEBP", quality=QUALITY, method=6)
            if max(im.size) > MID_EDGE:
                fit(im, MID_EDGE).save(os.path.join(d, key + "-1200.webp"), "WEBP", quality=QUALITY, method=6)
            if thumb:
                fit(im, THUMB_EDGE).save(os.path.join(d, key + "-thumb.webp"), "WEBP", quality=QUALITY, method=6)
            print(f"{name}/{key}.webp {full.size[0]}x{full.size[1]}")


if __name__ == "__main__":
    sys.exit(main())
