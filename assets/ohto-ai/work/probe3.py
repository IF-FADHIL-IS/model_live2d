from pathlib import Path

import numpy as np
from PIL import Image

WORK = Path(__file__).resolve().parent
LAY = WORK / "layers"

pts = {"eyeR_center": (152, 404), "eyeR_white": (157, 414), "eyeL_center": (171, 443),
       "mouth": (192, 412), "forehead": (128, 410), "cheek": (190, 395)}
for name, (y, x) in pts.items():
    row = [f"{name:12s}"]
    for layer in ["hair_bangs", "hair_side_R", "hair_side_L", "face_base", "eye_R_sclera",
                  "eye_R_iris", "eye_L_sclera", "eye_L_iris", "mouth_closed"]:
        p = LAY / f"{layer}.png"
        if not p.exists():
            continue
        a = np.asarray(Image.open(p))[y, x, 3]
        row.append(f"{layer}={a}")
    print(" ".join(row))
