"""Visual audit sheet: each layer over a checkerboard, face region at 5x."""
from pathlib import Path

import numpy as np
from PIL import Image

import sys

WORK = Path(__file__).resolve().parent
LAY = WORK / (sys.argv[1] if len(sys.argv) > 1 else "layers")
OUT = WORK / "audit"
OUT.mkdir(exist_ok=True)

x0, y0, x1, y1 = (int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])) if len(sys.argv) > 5 else (355, 100, 480, 240)
scale = 5

names = [
    "face_base", "eye_R_sclera", "eye_R_iris", "eye_L_sclera", "eye_L_iris",
    "eye_R_closed", "eye_L_closed", "mouth_cavity", "mouth_lip_open", "mouth_tongue",
    "mouth_teeth", "mouth_closed", "hair_side_R", "hair_side_L", "hair_bangs", "back_hair",
]

cw, ch = (x1 - x0) * scale, (y1 - y0) * scale
check = np.zeros((ch, cw, 3), np.uint8)
sq = 8 * scale
yy, xx = np.mgrid[0:ch, 0:cw]
check[((yy // sq) + (xx // sq)) % 2 == 0] = (70, 70, 70)
check[((yy // sq) + (xx // sq)) % 2 == 1] = (110, 110, 110)

tiles = []
for name in names:
    p = LAY / f"{name}.png"
    if not p.exists():
        continue
    a = np.asarray(Image.open(p).crop((x0, y0, x1, y1)).resize((cw, ch), Image.LANCZOS)).astype(np.float32)
    al = a[..., 3:4] / 255
    comp = (a[..., :3] * al + check * (1 - al)).astype(np.uint8)
    tiles.append(comp)

cols = 4
rows = (len(tiles) + cols - 1) // cols
sheet = np.zeros((rows * ch, cols * cw, 3), np.uint8)
for i, t in enumerate(tiles):
    r, c = divmod(i, cols)
    sheet[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw] = t
Image.fromarray(sheet).save(OUT / "face_layers.png")
print("order:", names)
print("saved", OUT / "face_layers.png", sheet.shape)
