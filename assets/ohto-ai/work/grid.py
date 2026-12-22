from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "assets" / "reference" / "ohto-ai-reference.webp"
OUT = Path(__file__).resolve().parent / "regions"

im = Image.open(SRC).convert("RGB")
d = ImageDraw.Draw(im)
W, H = im.size
for x in range(0, W, 50):
    d.line([(x, 0), (x, H)], fill=(0, 255, 255) if x % 100 else (255, 0, 255), width=1)
    d.text((x + 2, 2), str(x), fill=(255, 0, 0))
for y in range(0, H, 50):
    d.line([(0, y), (W, y)], fill=(0, 255, 255) if y % 100 else (255, 0, 255), width=1)
    d.text((2, y + 1), str(y), fill=(255, 0, 0))
im.save(OUT / "grid.png")
