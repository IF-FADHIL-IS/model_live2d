"""Local (no-AI) layer separation for the Ohto Ai reference illustration.

Produces full-canvas RGBA part layers from a single flat front illustration
using colour classification, connected components and nearest-neighbour
completion of occluded areas.
"""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "assets" / "reference" / "ohto-ai-reference.webp"
OUT = Path(__file__).resolve().parent / "parts"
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


def keep(mask, min_size=1):
    lbl, n = ndimage.label(mask)
    if n == 0:
        return mask
    sizes = ndimage.sum(mask, lbl, range(1, n + 1))
    out = np.zeros_like(mask, bool)
    for i, s in enumerate(sizes):
        if s >= min_size:
            out |= lbl == i + 1
    return out


def largest(mask):
    lbl, n = ndimage.label(mask)
    if n == 0:
        return mask
    sizes = ndimage.sum(mask, lbl, range(1, n + 1))
    return lbl == (np.argmax(sizes) + 1)


def fill_holes(mask):
    return ndimage.binary_fill_holes(mask)


def nearest_fill(target, source_mask, rgbimg, smooth=1.0):
    """Fill target pixels with the colour of the nearest source pixel."""
    idx = ndimage.distance_transform_edt(~source_mask, return_distances=False, return_indices=True)
    filled = rgbimg[idx[0], idx[1]].copy()
    out = rgbimg.copy()
    out[target] = filled[target]
    if smooth:
        blur = ndimage.gaussian_filter(out.astype(np.float32), sigma=(smooth, smooth, 0))
        out[target] = blur[target].astype(np.uint8)
    return out


# ---------------------------------------------------------------- background
whiteish = (mx > 232) & (sat < 16)
lbl, n = ndimage.label(whiteish)
border = np.unique(np.concatenate([lbl[0], lbl[-1], lbl[:, 0], lbl[:, -1]]))
bg = np.isin(lbl, border[border != 0])
pure = (mn > 250)
plbl, pn = ndimage.label(pure)
psizes = ndimage.sum(pure, plbl, range(1, pn + 1)) if pn else []
for i, s in enumerate(psizes):
    if s > 800:
        bg |= plbl == i + 1
fg = keep(~bg, 5000)
fg = fill_holes(fg)

# ---------------------------------------------------------------- colour families
skin = (R > 185) & (G > 120) & (G < 240) & (B > 80) & (B < 222) & (R - B > 22) & (R - B < 105) & (G - B > 0) & fg
skin = keep(skin, 200)
yellow = (R > 160) & (G > 130) & (B < 140) & (R - B > 75) & (G - B > 45) & fg
yellow = keep(yellow, 200)
navy = (B > R + 10) & (B > G + 4) & (val < 155) & fg
blue = (B > R + 30) & (B > 85) & fg
dark = (val < 80) & fg
whitecloth = (mx > 190) & (sat < 30) & fg
hairish = (navy | dark) & fg

head_area = (Y < 285) & (X > 315) & (X < 525)
face_box = (Y > 100) & (Y < 235) & (X > 360) & (X < 465)

# face skin = skin comps touching the face box
face_skin = skin & face_box
face_skin = keep(face_skin, 60)
face_hull = fill_holes(ndimage.binary_closing(face_skin, np.ones((9, 9))))

# hair in the head area: dark/navy that is NOT face skin
hair_cand = hairish & head_area & ~skin
hair_cand = keep(hair_cand, 40)
# split: components connected to the crown are hair; small enclosed ones are face details
crown = np.zeros_like(fg)
crown[0:105, 330:510] = True
lblh, nh = ndimage.label(hair_cand)
hsizes = ndimage.sum(hair_cand, lblh, range(1, nh + 1))
hair_ids = []
for i in range(1, nh + 1):
    comp = lblh == i
    if (comp & crown).any() or hsizes[i - 1] > 260:
        hair_ids.append(i)
hair = np.isin(lblh, hair_ids)
face_detail_dark = hair_cand & ~hair & face_hull

# ---------------------------------------------------------------- sclera / iris / mouth inside face
eye_area = face_hull & ~hair
sclera = (mx > 195) & (sat < 40) & eye_area
iris_amber = (R > 120) & (G > 70) & (B < 110) & (R - B > 60) & eye_area
iris_blue = (B > R + 25) & (B > 90) & eye_area
iris = iris_amber | iris_blue
pupil = (val < 85) & eye_area & ~sclera
mouth_dark = (val < 110) & eye_area & (Y > 185) & (Y < 215)

# ---------------------------------------------------------------- body parts
skin_hands = skin & ~head_area & (Y < 540) & ~(Y > 520)
skin_legs = skin & (Y > 520)
skin_neck = skin & (Y >= 200) & (Y < 285) & (X > 360) & (X < 470)

# legs: two components
leg_lbl, ln = ndimage.label(keep(skin_legs, 800))
leg_sizes = ndimage.sum(skin_legs, leg_lbl, range(1, ln + 1))
leg_order = np.argsort(leg_sizes)[::-1]
legA = leg_lbl == leg_order[0] + 1
legB = leg_lbl == leg_order[1] + 1
legA_x = np.where(legA)[1].mean()
legB_x = np.where(legB)[1].mean()
leg_R, leg_L = (legA, legB) if legA_x < legB_x else (legB, legA)

# socks: white/blue/striped between legs and shoes
sock_zone = (Y > 815) & (Y < 925)
shoe_zone = (Y >= 895)
sock = fg & sock_zone & ~skin
shoe = fg & shoe_zone
sock &= ~shoe
sock = keep(sock, 100)
shoe = keep(shoe, 100)

# shorts: region between hoodie bottom and legs
shorts_zone = (Y > 455) & (Y < 545)
shorts = fg & shorts_zone & ~skin_legs
shorts = keep(shorts, 100)
# remove legs from shorts
shorts &= ~(skin & (Y > 480))

# yellow garment
hoodie = yellow & (Y > 180)
# sleeves = yellow outside torso x-range at their heights
arm_R_cut = (X < 320) & (Y < 300)          # image-left sleeve
arm_L_cut = (X > 450) & (Y < 360)          # image-right sleeve
sleeve_R = hoodie & arm_R_cut
sleeve_L = hoodie & arm_L_cut
torso_hoodie = hoodie & ~sleeve_R & ~sleeve_L

# strap: blue diagonal over torso
strap = blue & (Y > 180) & (Y < 500) & (X > 300) & (X < 500)
strap = keep(strap, 50)

# hands
hand_lbl, hn = ndimage.label(keep(skin_hands, 100))
hand_sizes = ndimage.sum(skin_hands, hand_lbl, range(1, hn + 1))
hand_order = np.argsort(hand_sizes)[::-1]
handA = hand_lbl == hand_order[0] + 1
handB = hand_lbl == hand_order[1] + 1
handA_x = np.where(handA)[1].mean()
handB_x = np.where(handB)[1].mean()
hand_R, hand_L = (handA, handB) if handA_x < handB_x else (handB, handA)

parts = {
    "hair": hair,
    "face_skin": face_skin,
    "face_hull": face_hull,
    "sclera": sclera,
    "iris": iris,
    "pupil": pupil,
    "mouth_dark": mouth_dark,
    "face_detail_dark": face_detail_dark,
    "leg_R": leg_R,
    "leg_L": leg_L,
    "sock": sock,
    "shoe": shoe,
    "shorts": shorts,
    "sleeve_R": sleeve_R,
    "sleeve_L": sleeve_L,
    "torso_hoodie": torso_hoodie,
    "strap": strap,
    "hand_R": hand_R,
    "hand_L": hand_L,
    "skin_neck": skin_neck,
    "fg": fg,
}

palette = {
    "hair": (90, 90, 255), "face_skin": (255, 170, 130), "face_hull": (120, 60, 40),
    "sclera": (255, 255, 255), "iris": (255, 160, 0), "pupil": (0, 0, 0),
    "mouth_dark": (120, 0, 0), "face_detail_dark": (255, 0, 255),
    "leg_R": (255, 180, 150), "leg_L": (255, 200, 160), "sock": (220, 220, 220),
    "shoe": (140, 140, 160), "shorts": (0, 90, 200),
    "sleeve_R": (255, 230, 0), "sleeve_L": (230, 200, 0), "torso_hoodie": (255, 200, 0),
    "strap": (0, 160, 255), "hand_R": (255, 120, 90), "hand_L": (255, 140, 110),
    "skin_neck": (255, 100, 60),
}

sheet = np.zeros((H, W, 3), np.uint8)
for name, m in parts.items():
    if name in palette:
        sheet[m] = palette[name]
Image.fromarray(sheet).save(OUT / "parts_preview.png")

for name, m in parts.items():
    if name in ("fg", "face_hull"):
        continue
    rgba = np.zeros((H, W, 4), np.uint8)
    rgba[..., :3] = np.clip(rgb, 0, 255)
    rgba[..., 3] = np.where(m, 255, 0)
    Image.fromarray(rgba).save(OUT / f"mask_{name}.png")

np.savez_compressed(OUT / "parts.npz", **{k: v for k, v in parts.items()})
for name, m in parts.items():
    ys, xs = np.where(m)
    if len(xs):
        print(f"{name:16s} {int(m.sum()):7d} bbox=({xs.min()},{ys.min()})-({xs.max()},{ys.max()})")
    else:
        print(f"{name:16s} empty")
