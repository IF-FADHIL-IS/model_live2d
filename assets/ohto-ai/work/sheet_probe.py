from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "assets" / "reference" / "ohto-ai-character-design.png"
OUT = Path(__file__).resolve().parent / "sheet"
OUT.mkdir(exist_ok=True)

rgb = np.asarray(Image.open(SRC).convert("RGB"))
H, W = rgb.shape[:2]
print("size", W, H)
# background: white-ish / very light lavender panels
mx = rgb.max(axis=2).astype(int)
mn = rgb.min(axis=2).astype(int)
sat = mx - mn
white = (mx > 228) & (sat < 22)
print("white frac", white.mean())
lbl, n = __import__("scipy.ndimage", fromlist=["label"]).label(white)
sizes = __import__("scipy.ndimage", fromlist=["sum"]).sum(white, lbl, range(1, n + 1))
order = np.argsort(sizes)[::-1]
for i in order[:6]:
    ys, xs = np.where(lbl == i + 1)
    print("bg comp", int(sizes[i]), (xs.min(), ys.min()), (xs.max(), ys.max()))

crop = rgb[40:1270, 20:450]
Image.fromarray(crop).save(OUT / "fullbody_crop.png")
print("crop", crop.shape)
