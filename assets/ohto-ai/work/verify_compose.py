"""Compose the shipped ohto-ai pack parts (public/characters/ohto-ai) for visual QA.

Reads rig.json bounds/zIndex so the result matches what the runtime draws, then
writes toggle-state composites and zoomed face crops into final_review/verify2/.
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image

WORK = Path(__file__).resolve().parent
ROOT = WORK.parents[2]
PACK = ROOT / "public" / "characters" / "ohto-ai"
OUT = WORK / "final_review" / "verify2"
OUT.mkdir(parents=True, exist_ok=True)

rig = json.loads((PACK / "rig.json").read_text(encoding="utf-8"))
W, H = rig["canvasWidth"], rig["canvasHeight"]
BG = np.array([235, 235, 240], np.float32)

parts = sorted(rig["parts"], key=lambda p: p["zIndex"])


def load(part):
    img = np.asarray(Image.open((PACK / "parts" / Path(part["src"]).name)).convert("RGBA")).astype(np.float32)
    b = part["bounds"]
    canvas = np.zeros((H, W, 4), np.float32)
    h, w = img.shape[:2]
    canvas[b["y"]:b["y"] + h, b["x"]:b["x"] + w] = img
    return canvas


CACHE = {p["id"]: load(p) for p in parts}


def compose(hide=(), only=None, name="out", bg=True, box=None, scale=1):
    canvas = np.zeros((H, W, 4), np.float32)
    for p in parts:
        pid = p["id"]
        if pid in hide:
            continue
        if only is not None and pid not in only:
            continue
        a = CACHE[pid]
        al = a[..., 3:4] / 255.0
        canvas[..., :3] = a[..., :3] * al + canvas[..., :3] * (1 - al)
        canvas[..., 3:4] = al + canvas[..., 3:4] * (1 - al)
    if box:
        x0, y0, x1, y1 = box
        canvas = canvas[y0:y1, x0:x1]
    if bg:
        al = canvas[..., 3:4]
        canvas = canvas[..., :3] * al + BG * (1 - al)
    else:
        canvas = canvas[..., :3]
    img = Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8))
    if scale != 1:
        img = img.resize((img.width * scale, img.height * scale), Image.LANCZOS)
    img.save(OUT / f"{name}.png")
    return img


HAIR = ["hair_bangs", "hair_side_R", "hair_side_L", "back_hair"]
HOODIE = ["jacket_torso", "arm_R", "arm_L", "hood", "hood_strings", "pocket"]
BAG = ["strap", "bag"]
LEGWEAR = ["sock_R", "sock_L", "shoe_R", "shoe_L"]

compose(name="00_full")
compose(hide=["hair_bangs"], name="01_no_bangs")
compose(hide=HAIR, name="02_no_hair")
compose(hide=HOODIE, name="03_no_hoodie")
compose(hide=["shorts"], name="04_no_shorts")
compose(hide=BAG, name="05_no_bag")
compose(hide=HOODIE + ["shorts"] + BAG + LEGWEAR, name="06_base_body")
compose(hide=["face_base"], name="07_no_face")
compose(hide=["hair_bangs"], name="08_face_no_bangs", box=(140, 30, 290, 180), scale=5)
compose(name="09_face", box=(140, 30, 290, 180), scale=5)
compose(name="10_eyes", box=(160, 80, 275, 130), scale=8)
compose(hide=["eye_R_closed", "eye_L_closed"], name="11_eyes_closed_parts", box=(160, 80, 275, 130), scale=8)
compose(name="12_socks", box=(100, 800, 330, 1130), scale=2)
compose(hide=LEGWEAR, name="13_legs_only", box=(100, 800, 330, 1130), scale=2)
compose(name="14_torso", box=(80, 160, 340, 520), scale=2)
compose(hide=HOODIE, name="15_torso_no_hoodie", box=(80, 160, 340, 520), scale=2)
compose(hide=BAG, name="16_torso_no_bag", box=(80, 160, 340, 520), scale=2)
compose(hide=["jacket_torso"], name="17_torso_no_jacket_only", box=(80, 160, 340, 520), scale=2)
print("wrote", OUT)
