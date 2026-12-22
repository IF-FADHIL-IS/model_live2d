from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "assets" / "reference" / "ohto-ai-reference.webp"
OUT = Path(__file__).resolve().parent / "masks"

rgb = np.asarray(Image.open(SRC).convert("RGB"))
boxes = {
    "eyeR_8x": (382, 122, 432, 172),
    "eyeL_8x": (428, 148, 478, 198),
    "mouth_8x": (392, 178, 440, 214),
}
for name, (x0, y0, x1, y1) in boxes.items():
    crop = rgb[y0:y1, x0:x1]
    Image.fromarray(crop).resize(((x1 - x0) * 8, (y1 - y0) * 8), Image.NEAREST).save(OUT / f"{name}.png")
