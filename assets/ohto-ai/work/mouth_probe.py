from pathlib import Path

import numpy as np
from PIL import Image

WORK = Path(__file__).resolve().parent
rgb = np.asarray(Image.open(WORK / "master" / "master.png").convert("RGB")).astype(int)
lum = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2])
chars = " .:-=+*#%@"
for y in range(118, 152):
    row = ""
    for x in range(200, 236):
        v = int(np.clip(255 - lum[y, x], 0, 255)) // 26
        row += chars[min(v, 9)]
    print(f"{y:4d} {row}")
print()
for y in range(128, 146):
    vals = [(x, tuple(rgb[y, x])) for x in range(205, 230) if lum[y, x] < 210]
    if vals:
        print(y, vals)
