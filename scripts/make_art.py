"""Build the logo from the lab's own mark (images/cwan-mark.png).

The mark has three separate parts: the "C", the molecule above it, and the "W". Each part
is written twice: once as a solid outline traced from the image (what the page shows at
rest) and once as a hexagonal grid of dots sampled from the same pixels. When the cursor
comes near a part, the page swaps its outline for the dots and pushes them around
(see assets/js/site.js).

Writes _includes/logo-full.svg (mark with "CWan Lab" set in Arial Bold under it, for the
header), _includes/logo-cw.svg (mark only, for the footer) and images/logo-cw.svg (favicon).
The word is not split into dots.

Run from the repo root:  python3 scripts/make_art.py
Needs: numpy, Pillow, opencv-python.
"""
import os
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
im = np.array(Image.open(os.path.join(root, "images", "cwan-mark.png")).convert("RGBA")).astype(int)
ink = (im[..., 3] > 128) & (im[..., :3].min(2) <= 200)
H, W = ink.shape
n, lab, stats, _ = cv2.connectedComponentsWithStats(ink.astype(np.uint8), 8)
big = [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] > 2000]
assert len(big) == 3, "expected three parts: C, molecule, W"
top = min(big, key=lambda i: stats[i, cv2.CC_STAT_TOP])                      # molecule
rest = sorted((i for i in big if i != top), key=lambda i: stats[i, cv2.CC_STAT_LEFT])
parts = [("c", rest[0], "#107687"), ("m", top, "#107687"), ("w", rest[1], "#05395c")]

K = 0.25                      # viewBox units per source pixel
ROWS = 24                     # dot rows across the height of the mark
f = lambda v: f"{v * K:.1f}".rstrip("0").rstrip(".")

def outline(mask, scale=1, dx=0, dy=0):
    cs, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    d = []
    for c in cs:
        pts = cv2.approxPolyDP(c, 0.7 * scale, True).reshape(-1, 2)
        if len(pts) < 3: continue
        d.append("M" + "L".join(f"{f((x + .5) / scale + dx)} {f((y + .5) / scale + dy)}" for x, y in pts) + "Z")
    return "".join(d)

def word(width, top):
    """ "CWan Lab" in Arial Bold, as wide as the mark, drawn 4x larger and traced. """
    font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 800)
    im = Image.new("L", (5200, 1100)); ImageDraw.Draw(im).text((40, 40), "CWan Lab", font=font, fill=255)
    a = np.array(im) > 127
    ys, xs = np.where(a.any(1))[0], np.where(a.any(0))[0]
    a = a[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1]
    s = a.shape[1] / width                                    # source px per mark px
    return outline(np.pad(a, 2), s, -2 / s, top - 2 / s), a.shape[0] / s

def dots(mask):
    p = H / ROWS; out = []; row = 0; y = p / 2
    while y < H:
        x = p / 2 if row % 2 else 0
        while x < W + p / 2:
            x0, x1 = int(max(0, x - p / 2)), int(min(W, x + p / 2))
            y0, y1 = int(max(0, y - p / 2)), int(min(H, y + p / 2))
            cov = mask[y0:y1, x0:x1].sum() / (p * p) if x1 > x0 and y1 > y0 else 0
            if cov > 0.28:
                out.append((x, y, p * 0.5 * min(1, cov / 0.85) ** 0.5))
            x += p
        y += p * 0.866; row += 1
    return out

GAP, WIDE = 0.065, 1.012       # word: gap under the mark and width, relative to the mark
inline, flat, count = [], [], 0
for key, i, colour in parts:
    mask = lab == i
    path = outline(mask)
    ds = dots(mask); count += len(ds)
    circles = "".join(f'<circle class="d" cx="{f(x)}" cy="{f(y)}" r="{r * K:.2f}"/>' for x, y, r in ds)
    inline.append(f'<g class="part p-{key}"><path class="solid" fill-rule="evenodd" d="{path}"/><g class="dots">{circles}</g></g>')
    flat.append(f'<path fill="{colour}" fill-rule="evenodd" d="{path}"/>')

wpath, wh = word(W * WIDE, H * (1 + GAP))
ox = -W * (WIDE - 1) / 2
vb = f"0 0 {f(W)} {f(H)}"
vb_full = f"{f(ox)} 0 {f(W * WIDE)} {f(H * (1 + GAP) + wh)}"
mark = "".join(inline)
inc = os.path.join(root, "_includes")
open(os.path.join(inc, "logo-cw.svg"), "w").write(
    f'<svg class="logo-cw" viewBox="{vb}" overflow="visible" aria-hidden="true">{mark}</svg>\n')
open(os.path.join(inc, "logo-full.svg"), "w").write(
    f'<svg class="logo-cw logo-full" viewBox="{vb_full}" overflow="visible" aria-hidden="true">{mark}'
    f'<path class="word" fill-rule="evenodd" transform="translate({f(ox)} 0)" d="{wpath}"/></svg>\n')
open(os.path.join(root, "images", "logo-cw.svg"), "w").write(
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" role="img" aria-label="CWan Lab">' + "".join(flat) + "</svg>\n")
print("dots:", count, "viewBox:", vb, "full:", vb_full)
