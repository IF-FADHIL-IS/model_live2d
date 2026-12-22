from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "assets" / "reference" / "ohto-ai-reference.webp"
OUT = Path(__file__).resolve().parent / "masks"
OUT.mkdir(exist_ok=True)

rgb = np.asarray(Image.open(SRC).convert("RGB")).astype(np.int16)
H, W = rgb.shape[:2]
R, G, B = rgb[..., 0], rgb[..., 1], rgb[..., 2]
mx = rgb.max(axis=2)
mn = rgb.min(axis=2)
sat = mx - mn
val = mx


def keep_big(mask, min_size=200):
    lbl, n = ndimage.label(mask)
    if n == 0:
        return mask
    sizes = ndimage.sum(mask, lbl, range(1, n + 1))
    out = np.zeros_like(mask)
    for i, s in enumerate(sizes):
        if s >= min_size:
            out |= lbl == i + 1
    return out


bg = (mx > 235) & (sat < 14)
# white background connected to the border
lbl, n = ndimage.label(bg)
border = np.unique(np.concatenate([lbl[0], lbl[-1], lbl[:, 0], lbl[:, -1]]))
bgc = np.isin(lbl, border[border != 0])
fg = ~bgc

skin = (R > 190) & (G > 130) & (G < 235) & (B > 90) & (B < 215) & (R - B > 30) & (R - B < 95) & (G - B > 5)
skin &= fg
hair = (B > R + 8) & (val < 110) & fg
yellow = (R > 170) & (G > 140) & (B < 130) & (R - B > 90) & (G - B > 60) & fg
blue = (B > 90) & (B > R + 40) & (G < B + 10) & fg & ~hair
whiteish = (mx > 200) & (sat < 22) & fg
dark = (val < 70) & fg & ~hair

skin = keep_big(skin, 300)
hair = keep_big(hair, 300)
yellow = keep_big(yellow, 300)
blue = keep_big(blue, 150)
whiteish = keep_big(whiteish, 60)
dark = keep_big(dark, 10)

classes = {"skin": skin, "hair": hair, "yellow": yellow, "blue": blue, "white": whiteish, "dark": dark}
colors = {"skin": (255, 160, 120), "hair": (80, 80, 255), "yellow": (255, 255, 0),
          "blue": (0, 128, 255), "white": (200, 200, 200), "dark": (40, 40, 40)}

for name, m in classes.items():
    lbl, n = ndimage.label(m)
    sizes = ndimage.sum(m, lbl, range(1, n + 1)) if n else []
    idx = np.argsort(sizes)[::-1] if n else []
    print(f"{name}: {m.sum()} px, {n} comps")
    for i in idx[:6]:
        ys, xs = np.where(lbl == i + 1)
        print(f"   size={int(sizes[i])} bbox=({xs.min()},{ys.min()})-({xs.max()},{ys.max()})")

sheet = np.zeros((H, W, 3), np.uint8)
for name, m in classes.items():
    sheet[m] = colors[name]
Image.fromarray(sheet).save(OUT / "classes.png")

for name, m in classes.items():
    rgba = np.zeros((H, W, 4), np.uint8)
    rgba[..., :3] = rgb
    rgba[..., 3] = np.where(m, 255, 0)
    Image.fromarray(rgba).save(OUT / f"{name}.png")

alpha = np.zeros((H, W, 4), np.uint8)
alpha[..., :3] = rgb
alpha[..., 3] = np.where(fg, 255, 0)
Image.fromarray(alpha).save(OUT / "fg.png")
print("written", OUT)
