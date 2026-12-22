import sys
from pathlib import Path

import numpy as np
from PIL import Image

WORK = Path(__file__).resolve().parent
shots_dir = WORK / (sys.argv[1] if len(sys.argv) > 1 else "shots2")
order = sys.argv[2].split(",") if len(sys.argv) > 2 else [
    "neutral", "yaw_p30", "yaw_m30", "pitch_p30", "pitch_m30", "roll_p12", "roll_m12", "blink",
    "wink_R", "mouth_open", "mouth_O", "arms", "body_yaw", "body_roll", "gaze",
]
cols = int(sys.argv[3]) if len(sys.argv) > 3 else 4
crops = []
for name in order:
    p = shots_dir / f"{name}.png"
    if not p.exists():
        continue
    im = np.asarray(Image.open(p).convert("RGB"))
    # stage region of the studio screenshot
    x0, y0, x1, y1 = 560, 110, 1340, 1100
    c = im[y0:y1, x0:x1]
    c = np.asarray(Image.fromarray(c).resize((c.shape[1] // 2, c.shape[0] // 2), Image.LANCZOS))
    c = np.asarray(Image.fromarray(c).resize((c.shape[1], c.shape[0]), Image.LANCZOS))
    crops.append((name, c))
h = max(c.shape[0] for _, c in crops)
w = max(c.shape[1] for _, c in crops)
rows = (len(crops) + cols - 1) // cols
sheet = np.full((rows * h, cols * w, 3), 30, np.uint8)
for i, (name, c) in enumerate(crops):
    r, q = divmod(i, cols)
    sheet[r * h:r * h + c.shape[0], q * w:q * w + c.shape[1]] = c
Image.fromarray(sheet).save(WORK / "contact.png")
print("order:", [n for n, _ in crops])
print("saved contact.png", sheet.shape)
