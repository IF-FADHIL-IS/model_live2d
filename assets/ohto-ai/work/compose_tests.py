from pathlib import Path

import numpy as np
from PIL import Image

W, H = 403, 1183
OUT = Path("assets/ohto-ai/work/layers3")
DST = Path("assets/ohto-ai/work/final_review/clothing")
DST.mkdir(parents=True, exist_ok=True)
BG = np.array([235, 235, 240], np.float32)

order = ["back_hair", "body_torso", "body_inner", "neck_shadow", "arm_base_R", "arm_base_L",
         "leg_R", "leg_L", "sock_R", "sock_L", "shoe_R", "shoe_L", "shorts", "arm_R", "arm_L",
         "jacket_torso", "pocket", "hood", "hood_strings", "strap", "bag", "hand_R", "hand_L",
         "face_base", "eye_R_sclera", "eye_R_iris", "eye_L_sclera", "eye_L_iris",
         "mouth_closed", "hair_side_R", "hair_side_L", "hair_bangs"]

HOODIE = ["jacket_torso", "arm_R", "arm_L", "hood", "hood_strings", "pocket"]
SHORTS = ["shorts"]
BAG = ["strap", "bag"]
LEGS = ["sock_R", "sock_L", "shoe_R", "shoe_L"]


def compose(hide, path):
    canvas = np.zeros((H, W, 4), np.float32)
    for nm in order:
        if nm in hide:
            continue
        p = OUT / f"{nm}.png"
        if not p.exists():
            continue
        a = np.asarray(Image.open(p)).astype(np.float32)
        al = a[..., 3:4] / 255.0
        canvas[..., :3] = a[..., :3] * al + canvas[..., :3] * (1 - al)
        canvas[..., 3:4] = al + canvas[..., 3:4] * (1 - al)
    al = canvas[..., 3:4]
    comp = canvas[..., :3] * al + BG * (1 - al)
    Image.fromarray(comp.clip(0, 255).astype(np.uint8)).save(DST / path)


compose([], "00_full.png")
compose(["hair_bangs"], "01_no_front_hair.png")
compose(["hair_bangs", "hair_side_R", "hair_side_L", "back_hair"], "02_no_hair.png")
compose(HOODIE, "03_no_hoodie.png")
compose(SHORTS, "04_no_shorts.png")
compose(BAG, "05_no_bag.png")
compose(HOODIE + SHORTS + BAG + LEGS, "06_base_body_only.png")
print("done")
