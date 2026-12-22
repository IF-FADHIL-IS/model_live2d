from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "assets" / "reference" / "ohto-ai-reference.webp"
OUT = Path(__file__).resolve().parent / "regions"
OUT.mkdir(exist_ok=True)

rgb = np.asarray(Image.open(SRC).convert("RGB")).astype(np.int16)
H, W = rgb.shape[:2]
R, G, B = rgb[..., 0], rgb[..., 1], rgb[..., 2]
mx = rgb.max(axis=2)
mn = rgb.min(axis=2)
sat = mx - mn
val = mx
Y, X = np.mgrid[0:H, 0:W]


def comps(mask, min_size=1):
    lbl, n = ndimage.label(mask)
    if n == 0:
        return mask, lbl, n, np.array([])
    sizes = ndimage.sum(mask, lbl, range(1, n + 1))
    keep = np.zeros_like(mask)
    for i, s in enumerate(sizes):
        if s >= min_size:
            keep |= lbl == i + 1
    return keep, lbl, n, sizes


# ---------------- background ----------------
whiteish = (mx > 232) & (sat < 16)
lbl, n = ndimage.label(whiteish)
border = np.unique(np.concatenate([lbl[0], lbl[-1], lbl[:, 0], lbl[:, -1]]))
bg = np.isin(lbl, border[border != 0])
# enclosed pure-white pockets (e.g. gap between the legs)
pure = (mn > 250)
plbl, pn = ndimage.label(pure)
psizes = ndimage.sum(pure, plbl, range(1, pn + 1)) if pn else []
for i, s in enumerate(psizes):
    if s > 800:
        bg |= plbl == i + 1
fg = ~bg
# largest fg component only
fg, *_ = comps(fg, 5000)

# ---------------- colour families ----------------
skin = (R > 190) & (G > 125) & (G < 238) & (B > 85) & (B < 220) & (R - B > 25) & (R - B < 100) & (G - B > 2) & fg
skin, *_ = comps(skin, 250)

yellow = (R > 165) & (G > 135) & (B < 135) & (R - B > 80) & (G - B > 50) & fg
yellow, *_ = comps(yellow, 250)

navy = (B > R + 10) & (B > G + 4) & (val < 150) & fg
navy, *_ = comps(navy, 60)

# hair = navy near the head
head_box = (X > 300) & (X < 520) & (Y < 300)
hair = navy & head_box
hair, *_ = comps(hair, 100)

# blue garment (strap, shorts, sock stripes, shoe accents) = saturated blue outside head
blue = (B > R + 30) & (B > 90) & fg & ~hair
blue, *_ = comps(blue, 30)

dark = (val < 75) & fg

masks = {
    "fg": fg, "skin": skin, "yellow": yellow, "hair": hair, "blue": blue, "dark": dark,
}
colors = {
    "skin": (255, 170, 130), "yellow": (255, 230, 0), "hair": (90, 90, 255),
    "blue": (0, 120, 255), "dark": (30, 30, 30),
}
sheet = np.zeros((H, W, 3), np.uint8)
for k, c in colors.items():
    sheet[masks[k]] = c
Image.fromarray(sheet).save(OUT / "families.png")

for k, m in masks.items():
    rgba = np.zeros((H, W, 4), np.uint8)
    rgba[..., :3] = np.clip(rgb, 0, 255)
    rgba[..., 3] = np.where(m, 255, 0)
    Image.fromarray(rgba).save(OUT / f"{k}.png")

np.savez_compressed(OUT / "families.npz", **{k: v for k, v in masks.items()})
print("size", W, H, "fg", int(fg.sum()))
for k, m in masks.items():
    print(k, int(m.sum()))
