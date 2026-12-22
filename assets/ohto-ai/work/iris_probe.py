from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

WORK = Path(__file__).resolve().parent
rgb = np.asarray(Image.open(WORK / "master" / "master.png").convert("RGB")).astype(np.int16)
H, W = rgb.shape[:2]
R, G, B = rgb[..., 0], rgb[..., 1], rgb[..., 2]
mx = rgb.max(axis=2)
sat = mx - rgb.min(axis=2)
Y, X = np.mgrid[0:H, 0:W]
face_skin = (R > 185) & (G > 120) & (G < 240) & (B > 80) & (B < 225) & (R - B > 22) & (R - B < 108) & (G - B > 0)
face_oval = ((X - 215) / 52) ** 2 + ((Y - 110) / 52) ** 2 <= 1
inside = face_oval
amber = inside & (R - B > 110) & (G - B > 50) & (R > 150)
blue = inside & (B > R + 10) & (B > 90)
white = inside & (mx > 185) & (sat < 48)
for name, m in (("amber", amber), ("blue", blue), ("white", white)):
    ys, xs = np.where(m)
    print(name, len(xs), "bbox", (xs.min(), ys.min(), xs.max(), ys.max()) if len(xs) else None)
print("skin in eye box", int((face_skin & (Y > 86) & (Y < 124) & (X > 174) & (X < 212)).sum()))
