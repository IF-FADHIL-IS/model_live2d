from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "assets" / "reference" / "ohto-ai-reference.webp"
OUT = Path(__file__).resolve().parent / "masks"

rgb = np.asarray(Image.open(SRC).convert("RGB"))
print("sample gap", rgb[700, 395], rgb[650, 390], rgb[600, 400])
print("sample sock", rgb[900, 330], rgb[950, 360])
print("sample shorts white", rgb[510, 300])

crop = rgb[80:250, 340:520]
Image.fromarray(crop).resize((crop.shape[1] * 4, crop.shape[0] * 4), Image.LANCZOS).save(OUT / "face_4x.png")
crop2 = rgb[430:540, 230:500]
Image.fromarray(crop2).resize((crop2.shape[1] * 2, crop2.shape[0] * 2), Image.LANCZOS).save(OUT / "waist_2x.png")
