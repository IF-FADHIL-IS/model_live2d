"""Local (no-AI) layer separation for the Ohto Ai reference illustration.

Single flat front illustration -> full-canvas RGBA part layers using:

* colour classification (skin / yellow hoodie / navy hair / blue / white cloth)
* connected components + geometric rules for part boundaries
* nearest-neighbour colour completion for occluded areas

Every output is a full-canvas RGBA PNG named after its canonical rig part id,
plus ``compare.png`` (original | re-composited).
"""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "assets" / "reference" / "ohto-ai-reference.webp"
OUT = Path(__file__).resolve().parent / "layers"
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

# ------------------------------------------------------------------ helpers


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


def disk(r):
    d = np.zeros((2 * r + 1, 2 * r + 1), bool)
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    d[yy * yy + xx * xx <= r * r] = True
    return d


def shift(mask, dy, dx):
    out = np.zeros_like(mask)
    ys0, ys1 = max(0, dy), min(H, H + dy)
    xs0, xs1 = max(0, dx), min(W, W + dx)
    out[ys0:ys1, xs0:xs1] = mask[ys0 - dy:ys1 - dy, xs0 - dx:xs1 - dx]
    return out


def nearest_color(target, source_mask, smooth=1.2):
    """RGB image where `target` is filled from the nearest `source_mask` pixel."""
    idx = ndimage.distance_transform_edt(~source_mask, return_distances=False, return_indices=True)
    out = rgb.copy()
    out[target] = rgb[idx[0], idx[1]][target]
    if smooth:
        blur = ndimage.gaussian_filter(out.astype(np.float32), sigma=(smooth, smooth, 0))
        out[target] = np.clip(blur[target], 0, 255).astype(np.int16)
    return out


def ellipse(cx, cy, rx, ry, angle=0.0):
    ca, sa = np.cos(angle), np.sin(angle)
    dx, dy = X - cx, Y - cy
    u = dx * ca + dy * sa
    v = -dx * sa + dy * ca
    return (u / rx) ** 2 + (v / ry) ** 2 <= 1.0


def save_part(name, mask, color_img=None, feather=0.8):
    mask = np.asarray(mask, bool)
    if not mask.any():
        print(f"SKIP {name}: empty")
        return None
    src = rgb if color_img is None else color_img
    rgba = np.zeros((H, W, 4), np.uint8)
    rgba[..., :3] = np.clip(src, 0, 255).astype(np.uint8)
    a = mask.astype(np.float32)
    if feather:
        a = ndimage.gaussian_filter(a, feather)
        a = np.clip((a - 0.25) / 0.5, 0, 1)
    rgba[..., 3] = (a * 255).astype(np.uint8)
    Image.fromarray(rgba).save(OUT / f"{name}.png")
    ys, xs = np.where(mask)
    print(f"{name:18s} {int(mask.sum()):7d}  bbox=({xs.min()},{ys.min()})-({xs.max()},{ys.max()})")
    return rgba


# ------------------------------------------------------------------ background
whiteish = (mx > 232) & (sat < 16)
lbl, n = ndimage.label(whiteish)
border = np.unique(np.concatenate([lbl[0], lbl[-1], lbl[:, 0], lbl[:, -1]]))
bg = np.isin(lbl, border[border != 0])
pure = mn > 250
plbl, pn = ndimage.label(pure)
for i, s in enumerate(ndimage.sum(pure, plbl, range(1, pn + 1)) if pn else []):
    if s > 800:
        bg |= plbl == i + 1
fg = keep(~bg, 5000)
fg = ndimage.binary_fill_holes(fg)

# ------------------------------------------------------------------ families
skin = (R > 185) & (G > 120) & (G < 240) & (B > 80) & (B < 222) & (R - B > 22) & (R - B < 105) & (G - B > 0) & fg
skin = keep(skin, 200)
yellow = (R > 160) & (G > 130) & (B < 140) & (R - B > 75) & (G - B > 45) & fg
yellow = keep(yellow, 200)
navy = (B > R + 10) & (B > G + 4) & (val < 155) & fg
blue = (B > R + 30) & (B > 85) & fg
dark = (val < 80) & fg
whitecloth = (mx > 185) & (sat < 35) & fg
hairish = navy | dark

# ------------------------------------------------------------------ hair
head_area = (Y < 292) & (X > 308) & (X < 530)
face_box = (Y >= 103) & (Y <= 234) & (X >= 362) & (X <= 464)
face_skin = keep(skin & face_box, 40)
crown = np.zeros_like(fg)
crown[36:104, 320:516] = True
hair_cand = keep(hairish & head_area, 8)
lblh, nh = ndimage.label(hair_cand)
ids = np.unique(lblh[crown & hair_cand])
hair = np.isin(lblh, ids[ids != 0])
# small strands high on the head are hair too
for i in range(1, nh + 1):
    comp = lblh == i
    if (comp & hair).any():
        continue
    ys, xs = np.where(comp)
    if len(xs) and ys.max() < 130 and len(xs) > 20:
        hair |= comp
hair = ndimage.binary_closing(hair, disk(1)) | hair

# ------------------------------------------------------------------ face oval and details
oval = ndimage.binary_closing(face_skin, disk(12))
oval = ndimage.binary_fill_holes(oval)
oval &= ndimage.binary_dilation(face_skin, iterations=16)

inside_face = oval & ~hair
eye_white = inside_face & (mx > 185) & (sat < 48)
iris_amber = inside_face & (R > 110) & (R - B > 55) & (G > 60) & (sat > 55)
iris_blue = inside_face & (B > R + 25) & (B > 85) & (sat > 40)
mouth_zone = (Y >= 186) & (Y <= 202) & (X >= 402) & (X <= 424)
mouth_line = keep(inside_face & mouth_zone & (lum < 205) & ~eye_white, 3)

# eyebrow / lash darks inside the face that are not connected to hair
face_dark = inside_face & (val < 110) & ~mouth_line
face_dark = keep(face_dark, 6)

# ------------------------------------------------------------------ eyes
# character right eye = viewer left (amber), character left = viewer right (blue)
eyeR_box = (X >= 388) & (X <= 424) & (Y >= 128) & (Y <= 168)
eyeL_box = (X >= 430) & (X <= 462) & (Y >= 152) & (Y <= 186)

# iris discs completed from the visible arc
def iris_disc(iris_mask, box):
    m = iris_mask & box
    ys, xs = np.where(m)
    if len(xs) < 4:
        return m, (xs.mean(), ys.mean()) if len(xs) else (0, 0)
    cx, cy = xs.mean(), ys.mean()
    r = 0.5 * max(xs.max() - xs.min() + 1, ys.max() - ys.min() + 1) * 1.02
    r = max(r, 5.0)
    return ellipse(cx, cy, r * 0.95, r, 0.0) & box, (cx, cy)

irisR_full, centerR = iris_disc(iris_amber, eyeR_box)
irisL_full, centerL = iris_disc(iris_blue, eyeL_box)

# sclera almond: fitted ellipse around the visible iris + sclera
def sclera_almond(white_mask, iris_full, box, rx, ry, grow=1.12):
    ys, xs = np.where(iris_full)
    cx, cy = (xs.mean(), ys.mean()) if len(xs) else (0, 0)
    m = ellipse(cx, cy + 1, rx * grow, ry * grow) & box & ~hair
    return m, (cx, cy)

scleraR_full, eyeRCenter = sclera_almond(eye_white, irisR_full, eyeR_box, 15, 12)
scleraL_full, eyeLCenter = sclera_almond(eye_white, irisL_full, eyeL_box, 11, 9)

# ------------------------------------------------------------------ limbs / clothes
skin_hands = skin & ~head_area & (Y < 420)
skin_legs = skin & (Y > 520)
skin_neck = skin & (Y >= 196) & (Y < 290) & (X > 355) & (X < 472)

leg_lbl, ln = ndimage.label(keep(skin_legs, 800))
leg_sizes = ndimage.sum(skin_legs, leg_lbl, range(1, ln + 1))
order = np.argsort(leg_sizes)[::-1]
legA, legB = leg_lbl == order[0] + 1, leg_lbl == order[1] + 1
legR, legL = (legA, legB) if np.where(legA)[1].mean() < np.where(legB)[1].mean() else (legB, legA)

shoe_zone = Y >= 903
sock_zone = (Y > 806) & ~shoe_zone
sock = keep(fg & sock_zone & ~skin, 80)
shoe = keep(fg & shoe_zone, 80)
# split shoes/socks left/right by nearest ankle x
mid = 400
sockR, sockL = sock & (X < mid), sock & (X >= mid)
shoeR, shoeL = shoe & (X < mid), shoe & (X >= mid)

shorts = keep(fg & (Y > 452) & (Y < 548) & ~skin_legs, 80)
shorts &= ~(Y > 533)

hoodie = yellow
sleeveR = hoodie & (X < 318) & (Y < 305)
sleeveL = hoodie & (X > 452) & (Y < 362)
jacket = hoodie & ~sleeveR & ~sleeveL

strap = keep(blue & (Y > 185) & (Y < 505) & (X > 295) & (X < 495), 40)

# enclosed near-white gap between the legs is background, not leg texture
gap = np.zeros_like(fg)
white_zone = (mn > 238) & (Y > 520) & (Y < 958) & (X > 345) & (X < 415)
wlbl, wn = ndimage.label(white_zone)
seeds = [(600, 372), (700, 380), (760, 388), (860, 390), (930, 395)]
ids = set()
for sy, sx in seeds:
    if wlbl[sy, sx]:
        ids.add(int(wlbl[sy, sx]))
for i in ids:
    gap |= wlbl == i
fg &= ~gap
legR &= ~gap
legL &= ~gap
sockR &= ~gap
sockL &= ~gap
shoeR &= ~gap
shoeL &= ~gap
print("between-legs gap", int(gap.sum()))

hand_lbl, hn = ndimage.label(keep(skin_hands, 100))
hand_sizes = ndimage.sum(skin_hands, hand_lbl, range(1, hn + 1))
horder = np.argsort(hand_sizes)[::-1]
hA, hB = hand_lbl == horder[0] + 1, hand_lbl == horder[1] + 1
handR, handL = (hA, hB) if np.where(hA)[1].mean() < np.where(hB)[1].mean() else (hB, hA)

# ------------------------------------------------------------------ priority stacking
# every foreground pixel gets exactly one owner (top-most wins)
priority = [
    ("hair_bangs", hair & (X >= 380) & (X <= 462) | hair & (Y < 130)),
    ("hair_side_R", hair & (X < 380)),
    ("hair_side_L", hair & (X > 462)),
    ("eye_R", (scleraR_full | irisR_full) & ~hair),
    ("eye_L", (scleraL_full | irisL_full) & ~hair),
    ("mouth", mouth_line & ~hair),
    ("face_base", oval & ~hair),
    ("strap", strap),
    ("hand_R", handR),
    ("hand_L", handL),
    ("arm_R", sleeveR),
    ("arm_L", sleeveL),
    ("jacket_torso", jacket),
    ("shorts", shorts),
    ("sock_R", sockR),
    ("sock_L", sockL),
    ("shoe_R", shoeR),
    ("shoe_L", shoeL),
    ("leg_R", legR),
    ("leg_L", legL),
    ("body_inner", skin_neck),
]

owner = np.full((H, W), -1, int)
names = [p[0] for p in priority]
for i, (nm, m) in enumerate(priority):
    owner[(owner < 0) & m & fg] = i

assigned = owner >= 0
leftover = fg & ~assigned
# give leftover pixels (outlines, shading) to the nearest assigned pixel
idx = ndimage.distance_transform_edt(~assigned, return_distances=False, return_indices=True)
owner[leftover] = owner[idx[0], idx[1]][leftover]

def mask_of(name):
    i = names.index(name)
    return owner == i

# completion of occluded regions ------------------------------------------------
complete = {
    # face: rebuild the whole oval with skin under eyes/mouth/lashes
    "face_base": oval | ndimage.binary_closing(oval, disk(2)),
    "eye_R_sclera": scleraR_full,
    "eye_L_sclera": scleraL_full,
    "eye_R_iris": irisR_full,
    "eye_L_iris": irisL_full,
    "mouth_closed": mouth_line,
    "arm_R": ndimage.binary_closing(sleeveR, disk(3)),
    "arm_L": ndimage.binary_closing(sleeveL, disk(3)),
    "jacket_torso": ndimage.binary_closing(jacket, disk(2)),
    "leg_R": ndimage.binary_closing(legR, disk(3)),
    "leg_L": ndimage.binary_closing(legL, disk(3)),
    "shorts": ndimage.binary_closing(shorts, disk(3)),
}

written = {}
for nm in names:
    vis = mask_of(nm)
    if nm == "eye_R":
        for sub, full in (("eye_R_sclera", scleraR_full), ("eye_R_iris", irisR_full)):
            target = full & ~written.get("eye_R_hole", np.zeros_like(full))
            src = vis & full
            if not src.any():
                src = vis
            img = nearest_color(target & ~src, src) if (target & ~src).any() else rgb
            written[sub] = save_part(sub, src | (target & ~src), img)
        written["eye_R_hole"] = scleraR_full | irisR_full
        continue
    if nm == "eye_L":
        for sub, full in (("eye_L_sclera", scleraL_full), ("eye_L_iris", irisL_full)):
            target = full
            src = vis & full
            if not src.any():
                src = vis
            img = nearest_color(target & ~src, src) if (target & ~src).any() else rgb
            written[sub] = save_part(sub, src | (target & ~src), img)
        continue
    if nm == "mouth":
        save_part("mouth_closed", vis)
        continue
    full = complete.get(nm, vis)
    target = full & ~vis
    img = nearest_color(target, vis) if target.any() else rgb
    save_part(nm, vis | target, img)

# ------------------------------------------------------------------ synthesized parts
# back hair: a slightly larger silhouette behind the head, darker
back = ndimage.binary_closing(hair, disk(6))
back = shift(back, 8, 0) | shift(back, 4, -4) | shift(back, 4, 4)
back = ndimage.binary_closing(back, disk(4))
back &= ~oval
back &= (Y < 320) & (X > 300) & (X < 540)
back = keep(back, 200)
hair_dark = rgb[hair & (lum < 110)]
hcolor = np.median(hair_dark, axis=0) if len(hair_dark) else np.array([25, 28, 60])
img = np.tile(hcolor, (H, W, 1))
save_part("back_hair", back, img, feather=2.0)

# body inner: neck + chest under the collar, filled with skin
neck_full = ellipse(414, 232, 34, 40) & (Y > 196) & ~hair
skin_src = skin_neck | (skin & (Y > 214) & (Y < 240))
img = nearest_color(neck_full & ~skin_src, skin_src) if skin_src.any() else rgb
save_part("body_inner", neck_full, img)

# neck shadow: darker skin right under the jaw
jaw = shift(oval, -0, 0) & (Y >= 205) & (Y <= 240)
neck_shadow = ndimage.binary_dilation(oval & (Y > 205) & (Y < 235), disk(2)) & (Y > 208) & (Y < 238) & neck_full
shadow_px = rgb[(Y > 205) & (Y < 245) & (X > 380) & (X < 450) & (lum < 200)]
scol = np.median(shadow_px, axis=0) if len(shadow_px) else np.array([170, 105, 95])
shadow_col = np.tile(scol, (H, W, 1)).astype(np.int16)
save_part("neck_shadow", neck_shadow, shadow_col, feather=2.5)

# closed eyes: skin patch with a lash curve
for side, box, full, ctr in (("R", eyeR_box, scleraR_full, eyeRCenter), ("L", eyeL_box, scleraL_full, eyeLCenter)):
    m = ndimage.binary_dilation(full, disk(1)) & box
    skin_ring = oval & ndimage.binary_dilation(m, disk(5)) & ~m & ~hair
    img = nearest_color(m, skin_ring) if skin_ring.any() else rgb
    # lash: dark arc across the lower third of the closed eye
    lash = np.zeros_like(m)
    ys, xs = np.where(m)
    if len(xs):
        x0, x1 = xs.min(), xs.max()
        ytop, ybot = ys.min(), ys.max()
        base = ytop + 0.58 * (ybot - ytop)
        for x in range(x0, x1 + 1):
            t = (x - x0) / max(1, (x1 - x0))
            yy = int(base + 2.0 * np.sin(np.pi * t) - 1.2 * t)
            lash[max(0, yy - 1):yy + 1, x] = True
    out = img.copy()
    out[lash] = np.median(rgb[face_dark], axis=0) if face_dark.any() else np.array([40, 30, 30])
    rgba = save_part(f"eye_{side}_closed", m, out)
    if rgba is not None:
        rr = rgba.astype(np.float32)
        rr[lash, 3] = 255
        Image.fromarray(rr.astype(np.uint8)).save(OUT / f"eye_{side}_closed.png")

# mouth kit: cavity below the line, lips and tongue
if mouth_line.any():
    ys, xs = np.where(mouth_line)
    mcx, mcy = xs.mean(), ys.mean()
    cav = ellipse(mcx, mcy + 3, max(6, (xs.max() - xs.min()) / 2 + 2), 5) & oval
    save_part("mouth_cavity", cav, np.tile(np.array([90, 30, 35]), (H, W, 1)).astype(np.int16))
    ring = ndimage.binary_dilation(cav, disk(2)) & ~cav & oval
    save_part("mouth_lip_open", ring, np.tile(np.array([205, 120, 110]), (H, W, 1)).astype(np.int16))
    tongue = ellipse(mcx, mcy + 5, 4, 2.5) & cav
    save_part("mouth_tongue", tongue, np.tile(np.array([220, 120, 130]), (H, W, 1)).astype(np.int16))
    teeth = ellipse(mcx, mcy + 1, 5, 1.5) & cav
    save_part("mouth_teeth", teeth, np.tile(np.array([250, 245, 240]), (H, W, 1)).astype(np.int16))

# ------------------------------------------------------------------ compare composite
order = ["back_hair", "body_inner", "neck_shadow", "leg_R", "leg_L", "sock_R", "sock_L", "shoe_R",
         "shoe_L", "shorts", "arm_R", "arm_L", "jacket_torso", "strap", "hand_R", "hand_L",
         "face_base", "eye_R_sclera", "eye_R_iris", "eye_L_sclera", "eye_L_iris",
         "mouth_closed", "hair_side_R", "hair_side_L", "hair_bangs"]
canvas = np.zeros((H, W, 4), np.float32)
for nm in order:
    p = OUT / f"{nm}.png"
    if not p.exists():
        continue
    a = np.asarray(Image.open(p)).astype(np.float32)
    al = a[..., 3:4] / 255
    canvas[..., :3] = a[..., :3] * al + canvas[..., :3] * (1 - al)
    canvas[..., 3:4] = al + canvas[..., 3:4] * (1 - al)
comp = np.clip(canvas[..., :3], 0, 255).astype(np.uint8)
side = np.concatenate([np.clip(rgb, 0, 255).astype(np.uint8), comp], axis=1)
Image.fromarray(side).save(OUT / "compare.png")
print("done", OUT)
