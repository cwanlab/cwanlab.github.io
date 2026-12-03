"""Build the header logo from the lab's own mark (images/cwan-mark.png).

The mark has three separate parts: the "C", the molecule above it, and the "W". Each part
is written twice: once as a solid outline traced from the image (what the page shows at
rest) and once as a hexagonal grid of dots sampled from the same pixels. When the cursor
comes near a part, the page swaps its outline for the dots and pushes them around
(see assets/js/site.js).

Run from the repo root:  python3 scripts/make_art.py
Needs: numpy, Pillow, opencv-python.
"""
import os
import numpy as np, cv2
from PIL import Image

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
ROWS = 22                     # dot rows across the height of the mark
f = lambda v: f"{v * K:.1f}".rstrip("0").rstrip(".")

def outline(mask):
    cs, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    d = []
    for c in cs:
        pts = cv2.approxPolyDP(c, 0.7, True).reshape(-1, 2)
        if len(pts) < 3: continue
        d.append("M" + "L".join(f"{f(x + .5)} {f(y + .5)}" for x, y in pts) + "Z")
    return "".join(d)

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

vb = f"0 0 {f(W)} {f(H)}"
inline, flat, count = [], [], 0
for key, i, colour in parts:
    mask = lab == i
    path = outline(mask)
    ds = dots(mask); count += len(ds)
    circles = "".join(f'<circle class="d" cx="{f(x)}" cy="{f(y)}" r="{r * K:.2f}"/>' for x, y, r in ds)
    inline.append(f'<g class="part p-{key}"><path class="solid" fill-rule="evenodd" d="{path}"/><g class="dots">{circles}</g></g>')
    flat.append(f'<path fill="{colour}" fill-rule="evenodd" d="{path}"/>')

open(os.path.join(root, "_includes", "logo-cw.svg"), "w").write(
    f'<svg class="logo-cw" viewBox="{vb}" overflow="visible" aria-hidden="true">' + "".join(inline) + "</svg>\n")
open(os.path.join(root, "images", "logo-cw.svg"), "w").write(
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" role="img" aria-label="CWan Lab">' + "".join(flat) + "</svg>\n")
print("dots:", count, "viewBox:", vb)
