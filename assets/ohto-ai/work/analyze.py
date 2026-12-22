from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "assets" / "reference" / "ohto-ai-reference.webp"

im = Image.open(SRC)
print("format", im.format, "mode", im.mode, "size", im.size)
rgba = im.convert("RGBA")
a = np.asarray(rgba).astype(np.int16)
print("alpha min/max", a[..., 3].min(), a[..., 3].max())

rgb = a[..., :3]
# corner samples
for name, (y, x) in {
    "tl": (5, 5), "tr": (5, a.shape[1] - 6), "bl": (a.shape[0] - 6, 5),
    "br": (a.shape[0] - 6, a.shape[1] - 6), "center": (a.shape[0] // 2, a.shape[1] // 2),
}.items():
    print(name, rgb[y, x])

# non-white mask
dist_white = np.abs(rgb - 255).sum(axis=2)
fg = (dist_white > 30) & (a[..., 3] > 8)
print("fg pixels", fg.sum(), "of", fg.size)

lbl, n = ndimage.label(fg)
sizes = ndimage.sum(fg, lbl, range(1, n + 1))
order = np.argsort(sizes)[::-1]
print("components", n)
for i in order[:8]:
    ys, xs = np.where(lbl == i + 1)
    print(f"  comp {i+1}: size={int(sizes[i])} bbox=({xs.min()},{ys.min()})-({xs.max()},{ys.max()})")

# quantized palette of fg pixels
q = (rgb[fg] // 16) * 16
cnt = Counter(map(tuple, q.tolist()))
print("top colors (quantized, count):")
for c, k in cnt.most_common(24):
    print("  ", c, k)
