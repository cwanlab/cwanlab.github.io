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
Needs: numpy, Pillow, opencv-python, fonttools, and potrace (brew install potrace).
"""
import os, re, subprocess, tempfile
import numpy as np, cv2
from PIL import Image
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen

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

UP = 8                        # trace the mark at 8x, from its soft (anti-aliased) edge

def trace(alpha):
    """Smooth outline of one part: potrace on the upsampled soft alpha. Returns (transform, d)."""
    soft = cv2.GaussianBlur(alpha.astype(np.float32), (0, 0), .8)     # irons out pixel steps
    big = cv2.resize(soft, None, fx=UP, fy=UP, interpolation=cv2.INTER_CUBIC) > .5
    with tempfile.TemporaryDirectory() as tmp:
        pbm = os.path.join(tmp, "part.pbm")
        Image.fromarray(np.where(big, 0, 255).astype(np.uint8)).convert("1").save(pbm)
        svg = subprocess.run(["potrace", "-b", "svg", "-r", "72", "-u", "10", "--flat", "-a", "1", "-O", "1",
                              "-o", "-", pbm], capture_output=True, text=True, check=True).stdout
    g = re.search(r'<g transform="([^"]+)"', svg).group(1)
    d = " ".join(re.search(r'<path d="([^"]+)"', svg, re.S).group(1).split())
    return f"scale({K / UP:g}) {g}", d

def word(width, top):
    """ "CWan Lab" from the Arial Bold glyph outlines, as wide as the mark. Returns (d, height)."""
    font = TTFont("/System/Library/Fonts/Supplemental/Arial Bold.ttf")
    gs, cmap, hmtx = font.getGlyphSet(), font.getBestCmap(), font["hmtx"]
    kern = font["kern"].kernTables[0].kernTable if "kern" in font else {}
    names = [cmap[ord(ch)] for ch in "CWan Lab"]
    placed, x = [], 0
    for i, n in enumerate(names):
        placed.append((n, x)); x += hmtx[n][0]
        if i + 1 < len(names): x += kern.get((n, names[i + 1]), 0)
    bp = BoundsPen(gs)
    for n, x0 in placed: gs[n].draw(TransformPen(bp, (1, 0, 0, 1, x0, 0)))
    x0b, y0b, x1b, y1b = bp.bounds
    s = width * K / (x1b - x0b)                               # viewBox units per font unit
    pen = SVGPathPen(gs, ntos=lambda v: f"{v:.2f}".rstrip("0").rstrip("."))
    for n, x0 in placed:
        gs[n].draw(TransformPen(pen, (s, 0, 0, -s, (x0 - x0b) * s, y1b * s + top * K)))
    return pen.getCommands(), (y1b - y0b) * s / K

# v2: the dots are cells of a tissue section. They are scattered (blue noise) rather than on a
# grid, vary in size, carry a nucleus, come in three shades of their part's colour (cell
# types) that cluster into neighbourhoods,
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
    near = cv2.dilate(mask.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
    tf, path = trace(np.where(near, im[..., 3] / 255, 0))
    ds, es = cells(mask, ord(key)); count += len(ds)
    cs = "".join(f'<g class="d k{k}" data-h="{f(x)} {f(y)}" transform="translate({f(x)} {f(y)})">'
                 f'<circle class="cm" r="{r * K:.2f}"/><circle class="cn" r="{r * K * .44:.2f}"/></g>' for x, y, r, k in ds)
    e = ",".join(f"{i} {j}" for i, j in es)
    inline.append(f'<g class="part p-{key}"><path class="solid" transform="{tf}" d="{path}"/>'
                  f'<g class="dots"><path class="edges" data-e="{e}"/>{cs}</g></g>')
    flat.append(f'<path fill="{colour}" transform="{tf}" d="{path}"/>')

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
    f'<path class="word" transform="translate({f(ox)} 0)" d="{wpath}"/></svg>\n')
open(os.path.join(root, "images", "logo-cw.svg"), "w").write(
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" role="img" aria-label="CWan Lab">' + "".join(flat) + "</svg>\n")
print("cells:", count, "viewBox:", vb, "full:", vb_full)
