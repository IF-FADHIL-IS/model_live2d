"""Local (no-AI) layer separation v2 for the Ohto Ai reference illustration.

Fixes over v1:
* edge matting from white-background un-mixing (natural anti-aliased borders)
* every part carries a 1-3 px skirt under the parts above it (no hairline seams)
* face_base is a complete face region (forehead included, no neck-shadow bleed)
* eyes are built from a fitted almond: white sclera + completed iris disc
* back hair is a restrained continuation of the real silhouette
"""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "assets" / "reference" / "ohto-ai-reference.webp"
OUT = Path(__file__).resolve().parent / "layers2"
OUT.mkdir(exist_ok=True)

rgb = np.asarray(Image.open(SRC).convert("RGB")).astype(np.float32)
H, W = rgb.shape[:2]
R, G, B = rgb[..., 0], rgb[..., 1], rgb[..., 2]
mx = rgb.max(axis=2)
mn = rgb.min(axis=2)
sat = mx - mn
val = mx
Y, X = np.mgrid[0:H, 0:W]
lum = 0.299 * R + 0.587 * G + 0.114 * B
rgb8 = np.clip(rgb, 0, 255).astype(np.uint8)

# ------------------------------------------------------------------ helpers


def disk(r):
    d = np.zeros((2 * r + 1, 2 * r + 1), bool)
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    d[yy * yy + xx * xx <= r * r] = True
    return d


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


def shift(mask, dy, dx):
    out = np.zeros_like(mask)
    ys0, ys1 = max(0, dy), min(H, H + dy)
    xs0, xs1 = max(0, dx), min(W, W + dx)
    out[ys0:ys1, xs0:xs1] = mask[ys0 - dy:ys1 - dy, xs0 - dx:xs1 - dx]
    return out


def ellipse(cx, cy, rx, ry, angle=0.0):
    ca, sa = np.cos(angle), np.sin(angle)
    dx, dy = X - cx, Y - cy
    u = dx * ca + dy * sa
    v = -dx * sa + dy * ca
    return (u / rx) ** 2 + (v / ry) ** 2 <= 1.0


def nearest_color(target, source_mask, smooth=0.0, img=None):
    src = rgb if img is None else img.astype(np.float32)
    idx = ndimage.distance_transform_edt(~source_mask, return_distances=False, return_indices=True)
    out = src.copy()
    out[target] = src[idx[0], idx[1]][target]
    if smooth:
        blur = ndimage.gaussian_filter(out, sigma=(smooth, smooth, 0))
        out[target] = blur[target]
    return out


def matte(mask, band=2, fg_band=None):
    """Soft alpha: 1 inside the mask, white-unmixed alpha in a band outside it."""
    alpha = mask.astype(np.float32)
    if band <= 0:
        return alpha
    ring = ndimage.binary_dilation(mask, disk(band)) & ~mask
    if fg_band is not None:
        ring &= fg_band
    if not ring.any():
        return alpha
    core_color = nearest_color(ring, mask)
    p = rgb
    c = core_color
    denom = np.maximum(255.0 - c, 1.0)
    valid = (255.0 - c) > 25
    num = 255.0 - p
    ratio = np.where(valid, num / denom, 0.0)
    cnt = np.maximum(valid.sum(axis=2), 1)
    est = np.clip((ratio * valid).sum(axis=2) / cnt, 0.0, 1.0)
    alpha[ring] = np.maximum(alpha[ring], est[ring])
    return alpha


def save_part(name, mask, color_img=None, band=2, min_alpha=0.02):
    mask = np.asarray(mask, bool)
    if not mask.any():
        print(f"SKIP {name}: empty")
        return None
    src = rgb if color_img is None else color_img.astype(np.float32)
    alpha = matte(mask, band)
    alpha[alpha < min_alpha] = 0
    rgba = np.zeros((H, W, 4), np.uint8)
    rgba[..., :3] = np.clip(src, 0, 255).astype(np.uint8)
    rgba[..., 3] = np.clip(alpha * 255, 0, 255).astype(np.uint8)
    Image.fromarray(rgba).save(OUT / f"{name}.png")
    ys, xs = np.where(mask)
    print(f"{name:18s} {int(mask.sum()):7d}  bbox=({xs.min()},{ys.min()})-({xs.max()},{ys.max()})")
    return rgba


# ------------------------------------------------------------------ background
whiteish = (mx > 232) & (sat < 16)
lbl, n = ndimage.label(whiteish)
border = np.unique(np.concatenate([lbl[0], lbl[-1], lbl[:, 0], lbl[:, -1]]))
bg = np.isin(lbl, border[border != 0])
fg_soft = ~bg
fg = keep(fg_soft, 5000)
fg = ndimage.binary_fill_holes(fg)

# ------------------------------------------------------------------ families
skin = (R > 185) & (G > 120) & (G < 240) & (B > 80) & (B < 222) & (R - B > 22) & (R - B < 105) & (G - B > 0) & fg
skin = keep(skin, 200)
yellow = (R > 160) & (G > 130) & (B < 140) & (R - B > 75) & (G - B > 45) & fg
yellow = keep(yellow, 200)
navy = (B > R + 10) & (B > G + 4) & (val < 155) & fg
blue = (B > R + 30) & (B > 85) & fg
dark = (val < 80) & fg
hairish = navy | dark

# ------------------------------------------------------------------ head, hair, face
head_area = (Y < 300) & (X > 305) & (X < 532)
face_skin = keep(skin & (Y >= 100) & (Y <= 236) & (X >= 358) & (X <= 468), 40)

crown = np.zeros_like(fg)
crown[34:106, 318:518] = True
hair_seed = keep(hairish & head_area, 8)
lblh, nh = ndimage.label(hair_seed)
ids = np.unique(lblh[crown & hair_seed])
hair_core = np.isin(lblh, ids[ids != 0])
for i in range(1, nh + 1):
    comp = lblh == i
    if (comp & hair_core).any():
        continue
    ys, xs = np.where(comp)
    if len(xs) and ys.max() < 132 and len(xs) > 18:
        hair_core |= comp

# head blob = everything enclosed by the head silhouette
head_blob = ndimage.binary_closing(hair_core | face_skin, disk(9))
head_blob = ndimage.binary_fill_holes(head_blob)
head_blob &= (Y < 268) & (X > 315) & (X < 525)

hair = ndimage.binary_closing(hair_core, disk(2)) & head_blob
hair = ndimage.binary_closing(hair, disk(2)) & head_blob
hair = keep(hair, 100)

# face region: ellipse fitted to the visible skin, clipped to the head blob
chin_y = 220
ys, xs = np.where(face_skin)
fcx, fcy = xs.mean(), ys.mean()
frx = (xs.max() - xs.min()) / 2 + 4
fry = (ys.max() - ys.min()) / 2 + 12
face_oval = ellipse(fcx, fcy - 4, frx, fry)
face_region = head_blob & face_oval & (Y <= chin_y) & (Y >= 104)

inside_face = face_region
eye_white = inside_face & (mx > 185) & (sat < 48)
iris_amber = inside_face & (R > 110) & (R - B > 55) & (G > 60) & (sat > 55)
iris_blue = inside_face & (B > R + 25) & (B > 85) & (sat > 40)
mouth_zone = (Y >= 186) & (Y <= 203) & (X >= 401) & (X <= 426)
mouth_line = keep(inside_face & mouth_zone & (lum < 205) & ~eye_white, 3)

# ------------------------------------------------------------------ eyes
eyeR_box = (X >= 386) & (X <= 426) & (Y >= 128) & (Y <= 170)
eyeL_box = (X >= 428) & (X <= 464) & (Y >= 150) & (Y <= 188)


def fit_eye(iris_mask, white_mask, box, rx, ry, up=2.0):
    ys, xs = np.where(iris_mask & box)
    if len(xs) == 0:
        ys, xs = np.where((iris_mask | white_mask) & box)
    cx, cy = xs.mean(), ys.mean()
    return ellipse(cx, cy - up, rx, ry) & box, (cx, cy)


almondR, centerR = fit_eye(iris_amber, eye_white, eyeR_box, 14.0, 12.0)
almondL, centerL = fit_eye(iris_blue, eye_white, eyeL_box, 12.0, 10.5)

irs, ix = np.where(iris_amber & eyeR_box)
irx = max(6.0, (ix.max() - ix.min() + 1) / 2 + 0.5) if len(ix) else 8.0
iry = max(6.0, (irs.max() - irs.min() + 1) / 2 + 0.5) if len(irs) else 8.0
ircx, ircy = (ix.mean(), irs.mean()) if len(ix) else centerR
irisR_disc = ellipse(ircx, ircy, irx, iry) & almondR

ils, ilx = np.where((iris_blue | eye_white) & eyeL_box & ~skin)
if len(ilx):
    lrx = max(5.0, (ilx.max() - ilx.min() + 1) / 2)
    lry = max(5.0, (ils.max() - ils.min() + 1) / 2)
    lcx, lcy = ilx.mean(), ils.mean()
else:
    lrx, lry, lcx, lcy = 7.0, 7.0, centerL[0], centerL[1]
irisL_disc = ellipse(lcx, lcy, lrx, lry) & almondL

# ------------------------------------------------------------------ body parts
skin_hands = skin & ~head_area & (Y < 420)
skin_legs = skin & (Y > 520)
skin_neck = skin & (Y >= 200) & (Y < 290) & (X > 355) & (X < 472)

leg_lbl, ln = ndimage.label(keep(skin_legs, 800))
leg_sizes = ndimage.sum(skin_legs, leg_lbl, range(1, ln + 1))
order = np.argsort(leg_sizes)[::-1]
legA, legB = leg_lbl == order[0] + 1, leg_lbl == order[1] + 1
legR, legL = (legA, legB) if np.where(legA)[1].mean() < np.where(legB)[1].mean() else (legB, legA)

shoe_zone = Y >= 903
sock_zone = (Y > 806) & ~shoe_zone
sock = keep(fg & sock_zone & ~skin, 80)
shoe = keep(fg & shoe_zone, 80)
sockR, sockL = sock & (X < 400), sock & (X >= 400)
shoeR, shoeL = shoe & (X < 400), shoe & (X >= 400)

shorts = keep(fg & (Y > 452) & (Y < 548) & ~skin_legs, 80)
shorts &= ~(Y > 533)

hoodie = yellow
sleeveR = hoodie & (X < 318) & (Y < 305)
sleeveL = hoodie & (X > 452) & (Y < 362)
jacket = hoodie & ~sleeveR & ~sleeveL
strap = keep(blue & (Y > 185) & (Y < 505) & (X > 295) & (X < 495), 40)

hand_lbl, hn = ndimage.label(keep(skin_hands, 100))
hand_sizes = ndimage.sum(skin_hands, hand_lbl, range(1, hn + 1))
horder = np.argsort(hand_sizes)[::-1]
hA, hB = hand_lbl == horder[0] + 1, hand_lbl == horder[1] + 1
handR, handL = (hA, hB) if np.where(hA)[1].mean() < np.where(hB)[1].mean() else (hB, hA)

# enclosed white gap between the legs
gap = np.zeros_like(fg)
white_zone = (mn > 238) & (Y > 520) & (Y < 958) & (X > 345) & (X < 415)
wlbl, wn = ndimage.label(white_zone)
ids = set()
for sy, sx in [(600, 372), (700, 380), (760, 388), (860, 390), (930, 395)]:
    if wlbl[sy, sx]:
        ids.add(int(wlbl[sy, sx]))
for i in ids:
    gap |= wlbl == i
fg &= ~gap
fg_soft &= ~gap
for m in (legR, legL, sockR, sockL, shoeR, shoeL, shorts):
    m &= ~gap

# ------------------------------------------------------------------ z-order
priority = [
    ("hair_bangs", hair & ((X >= 382) & (X <= 460) | (Y < 132))),
    ("hair_side_R", hair & (X < 382)),
    ("hair_side_L", hair & (X > 460)),
    ("eye_R", (almondR | irisR_disc) & ~hair),
    ("eye_L", (almondL | irisL_disc) & ~hair),
    ("mouth", mouth_line & ~hair),
    ("face_base", face_region & ~hair),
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
names = [p[0] for p in priority]
owner = np.full((H, W), -1, int)
for i, (nm, m) in enumerate(priority):
    owner[(owner < 0) & m & fg] = i

assigned = owner >= 0
leftover = fg & ~assigned
idx = ndimage.distance_transform_edt(~assigned, return_distances=False, return_indices=True)
owner[leftover] = owner[idx[0], idx[1]][leftover]

nidx = {nm: i for i, nm in enumerate(names)}
rank = np.full((H, W), 10_000, int)
for nm, i in nidx.items():
    rank[owner == i] = i


def vis_of(name):
    return owner == nidx[name]


def with_skirt(mask, r, name):
    """Extend a part under the parts that are drawn above it (never over them)."""
    me = nidx[name]
    lower = rank > me
    return mask | (ndimage.binary_dilation(mask, disk(r)) & lower)


# ------------------------------------------------------------------ face
face_vis = vis_of("face_base")
face_full = face_region | ndimage.binary_closing(face_region, disk(2))
face_full = ndimage.binary_fill_holes(face_full) & (Y <= chin_y + 2)
face_skin_src = face_vis & skin
if not face_skin_src.any():
    face_skin_src = face_vis
face_img = nearest_color(face_full & ~face_vis, face_skin_src, smooth=1.5)
save_part("face_base", face_full, face_img, band=1)

# ------------------------------------------------------------------ eyes
def build_eye(side, almond, iris_disc, ctr, iris_col_mask):
    src = vis_of(f"eye_{side}")
    # sclera: white inside the almond, shadow sampled near the top
    white_pts = src & (mx > 190) & (sat < 50)
    eye_img = np.full((H, W, 3), 250.0, np.float32)
    if white_pts.any():
        wcol = np.median(rgb[white_pts], axis=0)
        eye_img[:] = wcol
    # soft shadow under the upper lid from the local iris/lash colours
    top = almond & (Y < ctr[1] - 2)
    if (src & top).any():
        scol = np.median(rgb[src & top], axis=0)
        shade = np.clip((Y - (ctr[1] - 6)) / 8.0, 0, 1)[..., None]
        eye_img = eye_img * shade + scol * (1 - shade)
    save_part(f"eye_{side}_sclera", almond, eye_img, band=1)

    # iris: visible iris colours completed into the disc
    gsrc = src & iris_disc & iris_col_mask
    if not gsrc.any():
        gsrc = iris_col_mask & iris_disc
    if not gsrc.any():
        gsrc = src & iris_disc
    iris_img = nearest_color(iris_disc & ~gsrc, gsrc, smooth=0.0) if gsrc.any() else rgb
    save_part(f"eye_{side}_iris", iris_disc, iris_img, band=1)

    # closed lid: skin patch with the lash line where the upper lid rests
    lid = almond
    ring = ndimage.binary_dilation(lid, disk(4)) & ~lid & face_full
    lid_img = nearest_color(lid, ring & skin, smooth=1.2) if (ring & skin).any() else face_img
    ys, xs = np.where(lid)
    out = lid_img.copy()
    if len(xs):
        x0, x1 = xs.min(), xs.max()
        ytop, ybot = ys.min(), ys.max()
        base = ytop + 0.55 * (ybot - ytop)
        lash_col = np.median(rgb[(src & (val < 90))], axis=0) if (src & (val < 90)).any() else np.array([40, 30, 34])
        lash = np.zeros_like(lid)
        for x in range(x0, x1 + 1):
            t = (x - x0) / max(1, (x1 - x0))
            yy = int(base + 2.2 * np.sin(np.pi * t) - 1.4 * t)
            lash[max(0, yy - 1):yy + 1, x] = True
        lash &= ndimage.binary_dilation(lid, disk(1))
        out[lash] = lash_col
    rgba = save_part(f"eye_{side}_closed", lid, out, band=1)
    return rgba


build_eye("R", almondR, irisR_disc, centerR, iris_amber)
build_eye("L", almondL, irisL_disc, centerL, iris_blue)

# ------------------------------------------------------------------ mouth
mv = vis_of("mouth")
save_part("mouth_closed", mv, band=1)
if mv.any():
    ys, xs = np.where(mv)
    mcx = (xs.min() + xs.max()) / 2
    mcy = (ys.min() + ys.max()) / 2
    rx = max(5.0, (xs.max() - xs.min()) / 2 + 1.0)
    cav = ellipse(mcx, mcy + 1.2, rx, 3.0) & face_full
    dark_col = np.tile(np.array([70, 22, 26]), (H, W, 1))
    save_part("mouth_cavity", cav, dark_col, band=1)
    ring = ndimage.binary_dilation(cav, disk(1)) & ~cav & face_full
    lip_col = np.tile(np.array([196, 112, 104]), (H, W, 1))
    save_part("mouth_lip_open", ring, lip_col, band=1)
    tongue = ellipse(mcx, mcy + 4.0, rx * 0.55, 2.0) & cav
    save_part("mouth_tongue", tongue, np.tile(np.array([214, 120, 130]), (H, W, 1)), band=1)
    teeth = ellipse(mcx, mcy + 1.4, rx * 0.7, 1.3) & cav
    save_part("mouth_teeth", teeth, np.tile(np.array([248, 244, 238]), (H, W, 1)), band=1)

# ------------------------------------------------------------------ other parts
complete = {
    "arm_R": ndimage.binary_closing(sleeveR, disk(3)),
    "arm_L": ndimage.binary_closing(sleeveL, disk(3)),
    "jacket_torso": ndimage.binary_closing(jacket, disk(2)),
    "leg_R": ndimage.binary_closing(legR, disk(3)),
    "leg_L": ndimage.binary_closing(legL, disk(3)),
    "shorts": ndimage.binary_closing(shorts, disk(3)),
}
skirt_r = {"hair_bangs": 3, "hair_side_R": 3, "hair_side_L": 3, "face_base": 2, "strap": 2,
           "hand_R": 2, "hand_L": 2, "arm_R": 3, "arm_L": 3, "jacket_torso": 2, "shorts": 3,
           "sock_R": 2, "sock_L": 2, "shoe_R": 2, "shoe_L": 2, "leg_R": 2, "leg_L": 2}
for nm in names:
    if nm in ("eye_R", "eye_L", "mouth", "face_base"):
        continue
    vis = vis_of(nm)
    if not vis.any():
        continue
    full = complete.get(nm, vis)
    full = with_skirt(full, skirt_r.get(nm, 2), nm)
    target = full & ~vis
    img = nearest_color(target, vis) if target.any() else rgb
    save_part(nm, vis | target, img, band=2)

# ------------------------------------------------------------------ back hair
# a restrained silhouette continuation behind the head/nape, so head turns never show a hole
sil = ndimage.binary_closing(head_blob, disk(3))
back = (shift(sil, 10, 0) | shift(sil, 5, -5) | shift(sil, 5, 5)) & ~face_full & ~hair
back = ndimage.binary_closing(back, disk(3))
back &= (Y < 310) & (X > 325) & (X < 518)
back = keep(back, 100)
hair_shadow = rgb[hair & (lum < 100)]
hcolor = np.median(hair_shadow, axis=0) if len(hair_shadow) else np.array([22, 25, 55])
save_part("back_hair", back, np.tile(hcolor, (H, W, 1)), band=3)

# ------------------------------------------------------------------ body inner + neck shadow
neck_full = ellipse(414, 238, 36, 46) & (Y > 196) & ~hair
skin_src = skin_neck | (skin & (Y > 214) & (Y < 246))
img = nearest_color(neck_full & ~skin_src, skin_src, smooth=1.0) if skin_src.any() else rgb
save_part("body_inner", neck_full, img, band=1)

jaw_shadow = ndimage.binary_dilation(face_full & (Y > 204) & (Y < 232), disk(1)) & (Y > 207) & (Y < 236) & neck_full
shadow_px = rgb[(Y > 205) & (Y < 245) & (X > 380) & (X < 450) & (lum < 200)]
scol = np.median(shadow_px, axis=0) if len(shadow_px) else np.array([170, 105, 95])
save_part("neck_shadow", jaw_shadow, np.tile(scol, (H, W, 1)), band=2)

# ------------------------------------------------------------------ composite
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
side = np.concatenate([rgb8, comp], axis=1)
Image.fromarray(side).save(OUT / "compare.png")
print("done", OUT)
