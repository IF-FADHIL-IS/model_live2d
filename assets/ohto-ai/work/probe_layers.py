import numpy as np
from PIL import Image

a = np.asarray(Image.open("assets/ohto-ai/work/final_review/clothing/01_no_front_hair.png"))
bg = np.abs(a.astype(int) - np.array([235, 235, 240])).sum(axis=2) < 12
region = bg[0:163, 120:310]
lab_ys, lab_xs = np.where(region)
print("bg pixels in face box:", len(lab_ys))
if len(lab_ys):
    print("y", lab_ys.min(), lab_ys.max(), "x", lab_xs.min() + 120, lab_xs.max() + 120)
    for yy in range(20, 120, 20):
        row = np.where(region[yy])[0]
        print(yy, (row + 120)[:12], "..." if len(row) > 12 else "")
