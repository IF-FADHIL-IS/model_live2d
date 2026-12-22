"""Prepare the design-sheet full body as the new master (shadow removed, tight crop)."""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "assets" / "reference" / "ohto-ai-character-design.png"
OUT = Path(__file__).resolve().parent / "master"
OUT.mkdir(exist_ok=True)

rgb = np.asarray(Image.open(SRC).convert("RGB")).astype(np.int16)
mx = rgb.max(axis=2)
mn = rgb.min(axis=2)
sat = mx - mn

# figure window of the "Full Body" panel
win = np.zeros(rgb.shape[:2], bool)
win[45:1150, 20:415] = True

notwhite = ~((mx > 226) & (sat < 24))
# drop the grey floor shadow (only the ellipse under the feet)
shadow = (sat < 20) & (mx > 150) & (mx < 238)
shadow &= (np.mgrid[0:rgb.shape[0], 0:rgb.shape[1]][0] > 1060)
fg = win & notwhite & ~shadow
fg = ndimage.binary_opening(fg, np.ones((2, 2)))
lbl, n = ndimage.label(fg)
sizes = ndimage.sum(fg, lbl, range(1, n + 1))
main = np.zeros_like(fg)
for i, s in enumerate(sizes):
    if s > 200:
        main |= lbl == i + 1
main = ndimage.binary_closing(main, np.ones((5, 5)))
main = ndimage.binary_fill_holes(main)
ys, xs = np.where(main)
print("figure bbox", xs.min(), ys.min(), xs.max(), ys.max(), "area", len(xs))
x0, x1 = max(0, xs.min() - 4), min(rgb.shape[1], xs.max() + 5)
y0, y1 = max(0, ys.min() - 4), min(rgb.shape[0], ys.max() + 5)
crop = rgb[y0:y1, x0:x1]

# clean the shadow colour that survives inside the crop
out = crop.copy()
Image.fromarray(np.clip(crop, 0, 255).astype(np.uint8)).save(OUT / "master.png")
print("master", crop.shape[1], "x", crop.shape[0], "offset", x0, y0)
