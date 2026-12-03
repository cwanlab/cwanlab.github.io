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

# v2: the dots are cells of a tissue section. They are scattered (blue noise) rather than on a
# grid, vary in size, carry a nucleus, belong to cell types that cluster into neighbourhoods,
# and are joined to their nearest neighbours by a spatial graph.
rng = np.random.default_rng(7)
PITCH = H / 15                # mean spacing between cell centres, source px

def field(x, y, seed):
    """Smooth random field in [0, 1]: cell types cluster into neighbourhoods."""
    r = np.random.default_rng(seed); v = 0
    for _ in range(4):
        kx, ky = r.normal(0, 1, 2) / (PITCH * 3.2); ph = r.uniform(0, 6.3)
        v += np.sin(kx * x + ky * y + ph)
    return (v / 4 + 1) / 2

def cells(mask, seed):
    """Blue-noise cell centres inside the part, sizes, types and neighbour edges."""
    ys, xs = np.nonzero(mask)
    order = rng.permutation(len(xs))
    dmin = PITCH * 0.82
    pts = []
    for i in order[:60000]:
        x, y = xs[i] + rng.uniform(-.5, .5), ys[i] + rng.uniform(-.5, .5)
        if all((x - a) ** 2 + (y - b) ** 2 >= dmin * dmin for a, b in pts[-400:] if abs(x - a) < dmin and abs(y - b) < dmin):
            if all((x - a) ** 2 + (y - b) ** 2 >= dmin * dmin for a, b in pts):
                pts.append((x, y))
    out = []
    vs = [field(x, y, seed) for x, y in pts]
    q1, q2 = np.quantile(vs, [.55, .85])                      # 55% main type, 30% second, 15% third
    for (x, y), v in zip(pts, vs):
        r = PITCH * rng.uniform(.40, .50)
        k = 0 if v < q1 else 1 if v < q2 else 2
        if rng.random() < .07: k = 3                          # scattered rare type
        out.append((x, y, r, k))
    edges = []
    for i, (x, y, *_ ) in enumerate(out):
        near = sorted((np.hypot(x - a, y - b), j) for j, (a, b, *_ ) in enumerate(out) if j != i)
        for d, j in near[:3]:
            if d < PITCH * 1.5: edges.append((min(i, j), max(i, j)))
    return out, sorted(set(edges))

GAP, WIDE = 0.065, 1.012       # word: gap under the mark and width, relative to the mark
inline, flat, count = [], [], 0
for key, i, colour in parts:
    mask = lab == i
    path = outline(mask)
    ds, es = cells(mask, ord(key)); count += len(ds)
    cs = "".join(f'<g class="d k{k}" data-h="{f(x)} {f(y)}" transform="translate({f(x)} {f(y)})">'
                 f'<circle class="cm" r="{r * K:.2f}"/><circle class="cn" r="{r * K * .44:.2f}"/></g>' for x, y, r, k in ds)
    e = ",".join(f"{i} {j}" for i, j in es)
    inline.append(f'<g class="part p-{key}"><path class="solid" fill-rule="evenodd" d="{path}"/>'
                  f'<g class="dots"><path class="edges" data-e="{e}"/>{cs}</g></g>')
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
print("cells:", count, "viewBox:", vb, "full:", vb_full)
