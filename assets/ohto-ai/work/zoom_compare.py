import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
WORK = Path(__file__).resolve().parent
LAY = WORK / "layers"
src = np.asarray(Image.open(ROOT / "assets" / "reference" / "ohto-ai-reference.webp").convert("RGB"))

x0, y0, x1, y1, scale = 355, 95, 475, 240, 6
if len(sys.argv) > 1:
    x0, y0, x1, y1 = map(int, sys.argv[1:5])
    scale = int(sys.argv[5]) if len(sys.argv) > 5 else 6

order = ["back_hair", "body_inner", "neck_shadow", "leg_R", "leg_L", "sock_R", "sock_L", "shoe_R",
         "shoe_L", "shorts", "arm_R", "arm_L", "jacket_torso", "strap", "hand_R", "hand_L",
         "face_base", "eye_R_sclera", "eye_R_iris", "eye_L_sclera", "eye_L_iris",
         "mouth_closed", "hair_side_R", "hair_side_L", "hair_bangs"]
H, W = src.shape[:2]
canvas = np.zeros((H, W, 4), np.float32)
for nm in order:
    p = LAY / f"{nm}.png"
    if not p.exists():
        continue
    a = np.asarray(Image.open(p)).astype(np.float32)
    al = a[..., 3:4] / 255
    canvas[..., :3] = a[..., :3] * al + canvas[..., :3] * (1 - al)
    canvas[..., 3:4] = al + canvas[..., 3:4] * (1 - al)
comp = np.clip(canvas[..., :3], 0, 255).astype(np.uint8)

# composite over magenta so transparency is visible
bgm = np.zeros((H, W, 3), np.uint8)
bgm[:] = (255, 0, 255)
al = canvas[..., 3:4]
over = (canvas[..., :3] * al + bgm * (1 - al)).astype(np.uint8)

a = src[y0:y1, x0:x1]
b = comp[y0:y1, x0:x1]
c = over[y0:y1, x0:x1]
gap = np.full((y1 - y0, 6, 3), 255, np.uint8)
side = np.concatenate([a, gap, b, gap, c], axis=1)
Image.fromarray(side).resize((side.shape[1] * scale, side.shape[0] * scale), Image.NEAREST).save(WORK / "zoom.png")
print("saved zoom.png")
