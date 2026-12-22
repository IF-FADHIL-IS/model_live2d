from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "assets" / "reference" / "ohto-ai-reference.webp"
OUT = Path(__file__).resolve().parent / "face"
OUT.mkdir(exist_ok=True)

rgb = np.asarray(Image.open(SRC).convert("RGB")).astype(np.int16)
H, W = rgb.shape[:2]
R, G, B = rgb[..., 0], rgb[..., 1], rgb[..., 2]
mx = rgb.max(axis=2)
mn = rgb.min(axis=2)
sat = mx - mn
val = mx
Y, X = np.mgrid[0:H, 0:W]
lum = 0.299 * R + 0.587 * G + 0.114 * B

skin = (R > 185) & (G > 120) & (G < 240) & (B > 80) & (B < 222) & (R - B > 22) & (R - B < 105) & (G - B > 0)
face_box = (Y >= 105) & (Y <= 232) & (X >= 365) & (X <= 462)
face_skin = skin & face_box

# oval of the face: close the eye/mouth gaps
oval = ndimage.binary_closing(face_skin, ndimage.generate_binary_structure(2, 2), iterations=14)
oval = ndimage.binary_fill_holes(oval)
oval &= face_box | ndimage.binary_dilation(face_skin, iterations=14)
oval &= ndimage.binary_dilation(face_skin, iterations=16)

navy = (B > R + 10) & (B > G + 4) & (val < 155)
dark = val < 85
hairish = navy | dark

# hair components connected to the crown
crown = np.zeros_like(face_skin)
crown[38:105, 320:515] = True
hair_cand = hairish & (Y < 290) & (X > 300) & (X < 530)
lbl, n = ndimage.label(hair_cand)
ids = np.unique(lbl[crown & hair_cand])
hair = np.isin(lbl, ids[ids != 0])
lbl2, n2 = ndimage.label(hair_cand & ~hair)
# small or high components are also hair strands
for i in range(1, n2 + 1):
    comp = lbl2 == i
    ys, xs = np.where(comp)
    if len(xs) == 0:
        continue
    if ys.max() < 128 and len(xs) > 25:
        hair |= comp

inside_face = oval & ~hair
# eye/mouth details
white = inside_face & (mx > 190) & (sat < 45)
irisish = inside_face & (sat > 45) & ~skin
darkish = inside_face & (val < 150)
mouth_zone = (Y >= 186) & (Y <= 210) & (X >= 398) & (X <= 432)
mouth = inside_face & mouth_zone & (lum < 190) & ~white

print("face_skin", int(face_skin.sum()), "oval", int(oval.sum()), "hair", int(hair.sum()))
print("inside", int(inside_face.sum()), "white", int(white.sum()), "iris", int(irisish.sum()),
      "dark", int(darkish.sum()), "mouth", int(mouth.sum()))

# preview
preview = np.zeros((H, W, 3), np.uint8)
preview[oval] = (60, 40, 40)
preview[hair] = (60, 60, 160)
preview[face_skin] = (255, 180, 140)
preview[white] = (255, 255, 255)
preview[irisish] = (255, 140, 0)
preview[darkish] = (30, 30, 30)
preview[mouth] = (200, 0, 0)
crop = preview[95:235, 355:475]
Image.fromarray(crop).resize((crop.shape[1] * 6, crop.shape[0] * 6), Image.NEAREST).save(OUT / "face_preview_6x.png")

orig = np.clip(rgb, 0, 255).astype(np.uint8)
crop = orig[95:235, 355:475]
Image.fromarray(crop).resize((crop.shape[1] * 6, crop.shape[0] * 6), Image.LANCZOS).save(OUT / "face_orig_6x.png")
