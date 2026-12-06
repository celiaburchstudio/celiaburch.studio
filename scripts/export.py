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

Finished pieces (like the 131 South Dearborn emails) go in source-pdfs/<project>/
and are listed in PIECES, with DETAILS, LEAD_SHOWCASE and PIECE_COVER beside it.

Usage:  python3 scripts/export.py [--only NAME] [--cache DIR]
Needs:  pdftoppm (poppler) and Pillow with WebP support.

Coordinates are in points on the 1920 pt wide board: (left, top, right, bottom).
"""
import numpy as np
import argparse, os, subprocess, sys
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

Image.MAX_IMAGE_PIXELS = None
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "source-pdfs")
OUT = os.path.join(ROOT, "public", "img", "work")
BOARD_WIDTH = 1920  # pt
MAX_EDGE = 2400
# Tall pieces (emails, longer than 2:1) are shown large in a scroll through, so they keep
# enough width for sharp retina display: 3400px long edge, about 1300px wide.
TALL_EDGE = 3400
TALL_MID_WIDTH = 720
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
  "145-south-wells": [(0, 510, 1920, 1300), (646, 1310, 1280, 1700)],  # sign over storefront
}


# Projects supplied as finished pieces rather than XD boards.
# Files live in source-pdfs/<project>/. Boxes here are in pixels of each file.
PIECES = {
  "200-w-adams": {
    "email-1": (("spec-suite-eblasts.pdf", 1), []),
    "email-2": (("spec-suite-eblasts.pdf", 2), []),
    "email-3": (("spec-suite-eblasts.pdf", 3), []),
  },
  "131-south-dearborn": {
    "breaking":     ("breaking.webp",     []),
    "developing":   ("developing.webp",   []),
    "on-the-scene": ("on-the-scene.webp", []),
  },
}
# Cut pieces off at this y (piece pixels): drops the contact footer below the gold rule.
PIECE_TRIM = {"131-south-dearborn": {"breaking": 1785, "developing": 1785, "on-the-scene": 1804}}
# Detail crops from those pieces: key -> (piece, box)
DETAILS = {
  "131-south-dearborn": {
    "masthead":      ("breaking",     (0, 0, 1467, 236)),
    "headline-1":    ("breaking",     (515, 445, 1400, 795)),
    "headline-2":    ("developing",   (75, 435, 905, 865)),
    "headline-3":    ("on-the-scene", (55, 405, 765, 845)),
  },
}
# Wide lead image: the pieces side by side on a colour field.
# style "stage": staggered and tilted pieces bleeding off the bottom (see stage()); default: a flat row.
# 131: the three whole emails fanned out on plum, Stay Classy in front.
STAGE_131 = dict(order=("developing", "breaking", "on-the-scene"), inner="#6e5b67", outer="#2a2027",
                 widths=(680, 780, 680), tops=(230, 110, 230), angles=(5, 0, -5), centers=(0.215, 0.5, 0.785))
LEAD_SHOWCASE = {"200-w-adams": {"style": "stage"},
                 "131-south-dearborn": {"style": "stage", "size": (2400, 1320), **STAGE_131}}
# Wide home page feature (5:3), built the same way
FEATURE = {"131-south-dearborn": {"size": (2400, 1440), **STAGE_131, "tops": (300, 150, 300)}}
PIECE_COVER = {"131-south-dearborn": ("developing", (0, 0, 1467, 1780)),
               "200-w-adams": ("email-2", (0, 0, 1, 1.25))}  # fractions: top of the green email


def shadowed(canvas, im, xy, radius=10):
    x, y = xy
    shadow = Image.new("L", canvas.size, 0)
    ImageDraw.Draw(shadow).rounded_rectangle((x + 6, y + 22, x + im.size[0] - 6, y + im.size[1] + 22), radius, fill=120)
    shadow = shadow.filter(ImageFilter.GaussianBlur(24))
    canvas.paste(Image.new("RGB", canvas.size, (20, 14, 18)), (0, 0), shadow)
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, im.size[0] - 1, im.size[1] - 1), radius, fill=255)
    canvas.paste(im, (x, y), mask)



def stage(pieces, size=(2400, 1260), inner="#5a2a74", outer="#170a20", widths=(600, 700, 600),
          tops=(200, 64, 200), angles=(5, 0, -5), centers=(0.255, 0.5, 0.745), seed=7, fit_height=None):
    """Staggered hero: the middle piece raised and front, side pieces tilted behind it,
    all bleeding off the bottom edge, on a softly lit ground with grain."""
    W, H = size
    # radial light, centered a little above the middle piece
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx - W * .5) / (W * .62)) ** 2 + ((yy - H * .30) / (H * .95)) ** 2)
    t = np.clip(d, 0, 1)[..., None] ** 1.2
    c0 = np.array(Image.new("RGB", (1, 1), inner).getpixel((0, 0)), np.float32)
    c1 = np.array(Image.new("RGB", (1, 1), outer).getpixel((0, 0)), np.float32)
    g = c0 * (1 - t) + c1 * t
    g += np.random.default_rng(seed).normal(0, 3.2, (H, W, 1))  # fine grain, no banding
    canvas = Image.fromarray(np.clip(g, 0, 255).astype(np.uint8))
    order = [0, 2, 1] if len(pieces) == 3 else list(range(len(pieces)))  # sides first, middle on top
    for i in order:
        p = pieces[i]
        if fit_height:
            h = fit_height; w = round(p.size[0] * h / p.size[1])
        else:
            w = widths[i]; h = round(p.size[1] * w / p.size[0])
        im = p.resize((w, h), Image.LANCZOS).convert("RGBA")
        m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), 14, fill=255)
        im.putalpha(m)
        im = im.rotate(angles[i], resample=Image.BICUBIC, expand=True)
        x = round(W * centers[i] - im.size[0] / 2); y = tops[i] - (im.size[1] - h) // 2
        # two layer shadow: soft ambient plus a tighter contact shadow
        a = im.getchannel("A")
        for blur, off, op in ((60, 70, 150), (18, 18, 110)):
            sh = Image.new("L", canvas.size, 0); sh.paste(a.point(lambda v: v * op // 255), (x, y + off))
            sh = sh.filter(ImageFilter.GaussianBlur(blur))
            canvas.paste(Image.new("RGB", canvas.size, (14, 4, 20)), (0, 0), sh)
        canvas.paste(im, (x, y), im)
    return canvas


# Photos inside finished pieces that need a lift: boxes as fractions (x0, y0, x1, y1) of the piece.
# Levels, a third of any color cast removed, midtones lifted (never darkened), a gentle S curve,
# a touch more color and light sharpening. Only the photo is touched, never type or brand color.
PHOTO_FIX = {
    "200-w-adams": {k: [(0, 0.5683, 1, 0.8320)] for k in ("email-1", "email-2", "email-3")},
}

# Black and white broker cutouts on the colored grounds: brighter and crisper, brand colors untouched.
PORTRAIT_FIX = {
    "200-w-adams": {k: [(0, 0.06, 1, 0.5683)] for k in ("email-1", "email-2", "email-3")},
}


def enhance_portrait(im, gamma=0.8, sharpen=(1.4, 80, 2)):
    """Brighten and crisp black and white cutouts sitting on a colored ground.
    Only low saturation pixels change (the portrait); brand colors stay exact."""
    a = np.asarray(im).astype(np.float32) / 255
    chroma = a.max(2) - a.min(2)
    mask = np.clip((0.22 - chroma) / 0.12, 0, 1)                 # grey = 1, saturated color = 0
    mask = np.asarray(Image.fromarray((mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32)[..., None] / 255
    lum = a.mean(2, keepdims=True)
    lo, hi = np.percentile(lum[mask[..., 0] > .9], (1, 99.5))
    b = np.clip((a - lo) / max(hi - lo, 1e-3), 0, 1) ** gamma     # levels, then lift midtones
    b = b * 0.8 + (b * b * (3 - 2 * b)) * 0.2                     # gentle S curve for snap
    sharp = Image.fromarray((b * 255 + .5).astype(np.uint8)).filter(ImageFilter.UnsharpMask(*sharpen))
    b = np.asarray(sharp).astype(np.float32) / 255
    out = a * (1 - mask) + b * mask
    return Image.fromarray((np.clip(out, 0, 1) * 255 + .5).astype(np.uint8))


def enhance_photo(im, target=0.5, sat=1.12):
    a = np.asarray(im).astype(np.float32) / 255
    lum = a @ np.array([.2126, .7152, .0722], np.float32)
    lo, hi = np.percentile(lum, 0.5), np.percentile(lum, 99.6)
    a = np.clip((a - lo) / max(hi - lo, 1e-3), 0, 1)           # levels
    l2 = a @ np.array([.2126, .7152, .0722], np.float32)
    m = (l2 > .25) & (l2 < .85)
    mean = a[m].mean(0); gain = (mean.mean() / mean) ** 0.35   # take a third of any color cast out
    a = np.clip(a * gain, 0, 1)
    med = np.median(a @ np.array([.2126, .7152, .0722], np.float32))
    g = np.clip(np.log(target) / np.log(max(med, 1e-3)), 0.74, 0.85)
    a = a ** g                                                  # lift midtones toward target
    a = a * 0.78 + (a * a * (3 - 2 * a)) * 0.22                    # gentle S curve keeps punch
    out = Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
    out = ImageEnhance.Color(out).enhance(sat)
    out = out.filter(ImageFilter.UnsharpMask(radius=1.6, percent=40, threshold=2))
    return out


def export_pieces(name):
    d = os.path.join(OUT, name)
    os.makedirs(d, exist_ok=True)
    pieces = {}
    for key, (fname, blurs) in PIECES[name].items():
        if isinstance(fname, tuple):  # (pdf, page): vector source, render it sharp at 300 dpi
            pdf, page = fname
            out = os.path.join(SRC, name, f".{os.path.splitext(pdf)[0]}-p{page}")
            if not os.path.exists(out + ".png"):
                subprocess.run(["pdftoppm", "-r", "300", "-png", "-singlefile", "-f", str(page), "-l", str(page),
                                os.path.join(SRC, name, pdf), out], check=True)
            im = Image.open(out + ".png").convert("RGB")
            im = fit(im, TALL_EDGE if im.size[1] > 2 * im.size[0] else MAX_EDGE)
        else:
            im = Image.open(os.path.join(SRC, name, fname)).convert("RGB")
        for fx in PORTRAIT_FIX.get(name, {}).get(key, []):
            w, h = im.size
            box = (round(fx[0] * w), round(fx[1] * h), round(fx[2] * w), round(fx[3] * h))
            im.paste(enhance_portrait(im.crop(box)), box[:2])
        for fx in PHOTO_FIX.get(name, {}).get(key, []):
            w, h = im.size
            box = (round(fx[0] * w), round(fx[1] * h), round(fx[2] * w), round(fx[3] * h))
            im.paste(enhance_photo(im.crop(box)), box[:2])
        if key in PIECE_TRIM.get(name, {}):
            im = im.crop((0, 0, im.size[0], PIECE_TRIM[name][key]))
        for box in blurs:
            im.paste(im.crop(box).filter(ImageFilter.GaussianBlur(16)), box[:2])
        pieces[key] = im
    outputs = dict(pieces)
    for key, (piece, box) in DETAILS.get(name, {}).items():
        outputs[key] = pieces[piece].crop(box)
    if name in LEAD_SHOWCASE:
        cfg = LEAD_SHOWCASE[name]
    if name in LEAD_SHOWCASE and cfg.get("style") == "stage":
        kw = {k: v for k, v in cfg.items() if k not in ("style", "order")}
        order = cfg.get("order") or list(pieces)
        outputs["lead"] = stage([pieces[k] for k in order], **kw)
    elif name in LEAD_SHOWCASE:
        W, H = cfg["size"]
        canvas = Image.new("RGB", (W, H), cfg["ground"])
        h = H - 2 * cfg["pad"]
        row = [p.resize((round(p.size[0] * h / p.size[1]), h), Image.LANCZOS) for p in pieces.values()]
        x = (W - sum(r.size[0] for r in row) - cfg["gap"] * (len(row) - 1)) // 2
        for r in row:
            shadowed(canvas, r, (x, cfg["pad"]))
            x += r.size[0] + cfg["gap"]
        outputs["lead"] = canvas
    for key, im in outputs.items():
        tall = im.size[1] > 2 * im.size[0]
        full = fit(im, TALL_EDGE if tall else MAX_EDGE)
        save(full, os.path.join(d, key + ".webp"))
        if tall:
            mid = im.resize((TALL_MID_WIDTH, round(im.size[1] * TALL_MID_WIDTH / im.size[0])), Image.LANCZOS)
            save(mid, os.path.join(d, key + "-1200.webp"))
        elif max(full.size) > MID_EDGE:
            save(fit(im, MID_EDGE), os.path.join(d, key + "-1200.webp"))
        print(f"  {key}.webp {full.size[0]}x{full.size[1]}")
    if name in FEATURE:
        cfg = FEATURE[name]
        f = stage([pieces[k] for k in cfg["order"]], **{k: v for k, v in cfg.items() if k != "order"})
        save(f, os.path.join(d, "feature.webp"))
        save(fit(f, MID_EDGE), os.path.join(d, "feature-1200.webp"))
        print(f"  feature.webp {f.size[0]}x{f.size[1]}")
    if name in PIECE_COVER:
        piece, box = PIECE_COVER[name]
        src = pieces[piece]
        if all(v <= 1.25 for v in box):  # fractions of the piece width
            w = src.size[0]; box = tuple(round(v * w) for v in box)
        cover = ImageOps.fit(src.crop(box), (1200, 1500), Image.LANCZOS)
        save(cover, os.path.join(d, "cover.webp"))
        save(cover.resize((720, 900), Image.LANCZOS), os.path.join(d, "cover-thumb.webp"))
        print("  cover.webp 1200x1500")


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
    for name in PIECES:
        if not a.only or a.only == name:
            print(name)
            export_pieces(name)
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
