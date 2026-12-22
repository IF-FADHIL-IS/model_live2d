from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "assets" / "reference" / "ohto-ai-reference.webp"
a = np.asarray(Image.open(SRC).convert("RGB")).astype(int)


def stats(name, x0, y0, x1, y1):
    c = a[y0:y1, x0:x1]
    mn = c.min(axis=2)
    print(name, "min", mn.min(), "p50", int(np.median(mn)), "frac>250", round(float((mn > 250).mean()), 3),
          "frac>240", round(float((mn > 240).mean()), 3))


stats("gap", 380, 560, 410, 940)
stats("sockR", 310, 830, 360, 900)
stats("sockL", 420, 830, 465, 900)
stats("shoeR", 330, 930, 400, 1000)
stats("shoeL", 410, 920, 480, 990)
stats("shortsTrim", 250, 480, 350, 520)
