"""Paint texture for the 200 W. Adams carousel, drawn to match the e-blasts:
wide dry brush swooshes, a crayon scribble and graphite specks. Output is a dark,
transparent overlay (WebP with alpha), so one texture works on any ground color.

    python3 scripts/paint_texture.py
"""
import math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

OUT = os.path.join(os.path.dirname(__file__), "..", "public", "img", "work", "200-w-adams")
W, H = 2400, 1500


def bezier(p, n=400):
    (x0, y0), (x1, y1), (x2, y2), (x3, y3) = p
    for i in range(n + 1):
        t = i / n; u = 1 - t
        yield (u**3 * x0 + 3 * u * u * t * x1 + 3 * u * t * t * x2 + t**3 * x3,
               u**3 * y0 + 3 * u * u * t * y1 + 3 * u * t * t * y2 + t**3 * y3)


def smooth_noise(rng, n, k):
    v = rng.random(n + 2 * k)
    return np.convolve(v, np.ones(k) / k, "same")[k:-k]


def stroke(draw, pts, width, alpha, rng, bristles=70, dry=0.55, lw=4):
    """Dry brush: many bristles across the width, each fading in and out along the stroke."""
    pts = list(pts); n = len(pts)
    for b in range(bristles):
        off = (b / (bristles - 1) - 0.5) * width
        a0 = alpha * (0.45 + 0.55 * rng.random())
        keep = smooth_noise(rng, n, 9)
        for i in range(1, n):
            (xa, ya), (xb, yb) = pts[i - 1], pts[i]
            dx, dy = xb - xa, yb - ya; L = math.hypot(dx, dy) or 1
            nx, ny = -dy / L, dx / L
            taper = min(1, i / (n * .12), (n - i) / (n * .18))  # soft start, dragged end
            if keep[i] < dry * (1.15 - taper * .3):
                continue
            a = int(a0 * taper * 255)
            draw.line((xa + nx * off * (0.6 + 0.4 * taper), ya + ny * off * (0.6 + 0.4 * taper),
                       xb + nx * off * (0.6 + 0.4 * taper), yb + ny * off * (0.6 + 0.4 * taper)), fill=a, width=lw)


def scribble(draw, x0, y0, loops, r, step, alpha, rng):
    """Loose crayon loops, each a little bigger or smaller, drifting up as they go."""
    pts = []; rad = smooth_noise(rng, loops * 60 + 1, 40)
    for i in range(loops * 60 + 1):
        t = i / 60 * 2 * math.pi; rr = r * (0.75 + 0.6 * rad[i])
        pts.append((x0 + step * t / (2 * math.pi) + rr * math.cos(t),
                    y0 - 18 * t / (2 * math.pi) + rr * .7 * math.sin(t) + rng.normal(0, 1.5)))
    stroke(draw, pts, 26, alpha, rng, bristles=10, dry=0.4, lw=3)


def specks(draw, cx, cy, spread, count, rng):
    for _ in range(count):
        x = rng.normal(cx, spread); y = rng.normal(cy, spread * .7)
        l = rng.uniform(4, 16); a = rng.uniform(0, math.pi)
        draw.line((x, y, x + l * math.cos(a), y + l * math.sin(a)), fill=int(rng.uniform(.35, .75) * 255), width=int(rng.uniform(2, 5)))


def texture(seed):
    rng = np.random.default_rng(seed); random.seed(seed)
    m = Image.new("L", (W, H), 0); d = ImageDraw.Draw(m)
    sx = lambda v: v * W; sy = lambda v: v * H
    flip = seed % 2
    def P(*xy): return [((1 - x) * W if flip else x * W, y * H) for x, y in xy]
    # wide swooshes, like the big brush loops behind the brokers
    stroke(d, bezier(P((-.05, .30), (.30, .05), (.55, .65), (.95, .35))), 230, .20, rng)
    stroke(d, bezier(P((.15, 1.05), (.35, .55), (.75, 1.0), (1.05, .62))), 200, .16, rng)
    stroke(d, bezier(P((.62, -.05), (.95, .12), (.70, .40), (1.05, .45))), 170, .14, rng)
    # crayon scribble and graphite dust
    scribble(d, (.36 if not flip else .80) * W, .84 * H, 4, 110, 100, .40, rng)
    specks(d, sx(.9 if not flip else .1), sy(.12), 70, 160, rng)
    specks(d, sx(.42), sy(.92), 60, 90, rng)
    m = m.filter(ImageFilter.GaussianBlur(0.9))
    out = Image.new("RGBA", (W, H), (20, 8, 30, 0)); out.putalpha(m)
    return out


if __name__ == "__main__":
    for i in (1, 2, 3):
        t = texture(i)
        t.save(os.path.join(OUT, f"paint-{i}.webp"), "WEBP", quality=80, alpha_quality=70, method=6)
        print(f"paint-{i}.webp", os.path.getsize(os.path.join(OUT, f"paint-{i}.webp")) // 1024, "KB")
