from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "assets" / "reference" / "ohto-ai-reference.webp"
a = np.asarray(Image.open(SRC).convert("RGB"))
for y, x in [(800, 390), (850, 395), (900, 400), (750, 385), (550, 395), (500, 400), (620, 400), (700, 400)]:
    print(y, x, a[y, x])
