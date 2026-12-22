"""Local (no-AI) layer separation v3 - built from the character design sheet.

Master: assets/reference/ohto-ai-character-design.png ("Full Body" panel, front view).

Same technique as v2 (colour classification, connected components, geometric
rules, nearest-neighbour completion, white-unmixing edge matte, overlap skirts)
but on a front-facing symmetric A-pose master with both eyes visible.
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / "assets" / "reference" / "ohto-ai-character-design.png"
OUT = Path(__file__).resolve().parent / "layers3"
OUT.mkdir(exist_ok=True)
DEBUG = Path(__file__).resolve().parent / "debug3"
DEBUG.mkdir(exist_ok=True)

# ---------------------------------------------------------------- master crop
sheet = np.asarray(Image.open(SRC).convert("RGB")).astype(np.float32)
SH, SW = sheet.shape[:2]
smx = sheet.max(axis=2)
smn = sheet.min(axis=2)
ssat = smx - smn
win = np.zeros((SH, SW), bool)
win[45:1150, 20:415] = True
shadow = (ssat < 20) & (smx > 150) & (smx < 238)
shadow &= np.mgrid[0:SH, 0:SW][0] > 1060
notwhite = ~((smx > 226) & (ssat < 24))
mfg = win & notwhite & ~shadow
mfg = ndimage.binary_opening(mfg, np.ones((2, 2)))
lbl, n = ndimage.label(mfg)
sizes = ndimage.sum(mfg, lbl, range(1, n + 1))
main = np.zeros_like(mfg)
for i, s in enumerate(sizes):
    if s > 200:
        main |= lbl == i + 1
main = ndimage.binary_fill_holes(ndimage.binary_closing(main, np.ones((5, 5))))
ys, xs = np.where(main)
X0, X1 = max(0, xs.min() - 4), min(SW, xs.max() + 5)
Y0, Y1 = max(0, ys.min() - 4), min(SH, ys.max() + 5)

rgb = sheet[Y0:Y1, X0:X1].copy()
H, W = rgb.shape[:2]
PAD_BOTTOM = 70
# the "Full Body" label pill sits at the top-left corner - clear it
rgb[0:14, 0:70] = 255
R, G, B = rgb[..., 0], rgb[..., 1], rgb[..., 2]
mx = rgb.max(axis=2)
mn = rgb.min(axis=2)
sat = mx - mn
val = mx
Y, X = np.mgrid[0:H, 0:W]
lum = 0.299 * R + 0.587 * G + 0.114 * B

# ---------------------------------------------------------------- helpers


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


def ellipse(cx, cy, rx, ry):
    return ((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2 <= 1.0


def nearest_color(target, source_mask, smooth=0.0, img=None):
    src = rgb if img is None else img.astype(np.float32)
    idx = ndimage.distance_transform_edt(~source_mask, return_distances=False, return_indices=True)
    out = src.copy()
    out[target] = src[idx[0], idx[1]][target]
    if smooth:
        # blur only among filled/source pixels so neighbours never bleed in
        region = source_mask | target
        soft = ndimage.gaussian_filter(out * region[..., None], sigma=(smooth, smooth, 0))
        wgt = ndimage.gaussian_filter(region.astype(np.float32), sigma=smooth)
        blended = soft / np.maximum(wgt, 1e-6)[..., None]
        out[target] = blended[target]
    return out


def _unmix(px, core):
    denom = np.maximum(255.0 - core, 1.0)
    valid = (255.0 - core) > 25
    ratio = np.where(valid, (255.0 - px) / denom, 0.0)
    cnt = np.maximum(valid.sum(axis=2), 1)
    return np.clip((ratio * valid).sum(axis=2) / cnt, 0.0, 1.0)


def matte(mask, band=2, src=None):
    src = rgb.copy() if src is None else src.copy()
    alpha = mask.astype(np.float32)
    if band <= 0:
        return alpha, src
    ring = ndimage.binary_dilation(mask, disk(band)) & ~mask
    if ring.any():
        core = nearest_color(ring, mask)
        est = _unmix(src, core)
        alpha[ring] = np.maximum(alpha[ring], est[ring])
        fix = ring & (est > 0.08)
        src[fix] = core[fix]
    core_mask = ndimage.binary_erosion(mask, disk(2))
    inner = mask & ~core_mask
    if inner.any() and core_mask.any():
        core = nearest_color(inner, core_mask)
        est = _unmix(src, core)
        alpha[inner] = np.minimum(alpha[inner], np.maximum(est[inner], 0.3))
        fix = inner & (est < 0.95)
        src[fix] = core[fix]
    return alpha, src


def save_part(name, mask, color_img=None, band=2, min_alpha=0.03, alpha_img=None):
    mask = np.asarray(mask, bool)
    if not mask.any():
        print(f"SKIP {name}: empty")
        return None
    src = rgb if color_img is None else color_img.astype(np.float32)
    # trim white-blend fringe pixels only where the part meets the background
    ring0 = ndimage.binary_dilation(mask, disk(1)) & ~mask
    if (ring0 & bg).any():
        boundary = mask & ~ndimage.binary_erosion(mask, disk(2))
        near_white = (mn > 196) & (sat < 36)
        mask = mask & ~(boundary & near_white)
        if not mask.any():
            print(f"SKIP {name}: trimmed to nothing")
            return None
    lbl2, n2 = ndimage.label(mask)
    if n2 > 1:
        sizes2 = ndimage.sum(mask, lbl2, range(1, n2 + 1))
        good = [i + 1 for i, sz in enumerate(sizes2) if sz >= max(6, 0.01 * sizes2.max())]
        mask = np.isin(lbl2, good)
    alpha, src = matte(mask, band, src)
    if alpha_img is not None:
        alpha = alpha * alpha_img
    alpha[alpha < min_alpha] = 0
    rgba = np.zeros((H + PAD_BOTTOM, W, 4), np.uint8)
    rgba[:H, :, :3] = np.clip(src, 0, 255).astype(np.uint8)
    rgba[:H, :, 3] = np.clip(alpha * 255, 0, 255).astype(np.uint8)
    Image.fromarray(rgba).save(OUT / f"{name}.png")
    ys, xs = np.where(mask)
    print(f"{name:18s} {int(mask.sum()):7d}  bbox=({xs.min()},{ys.min()})-({xs.max()},{ys.max()})")
    return rgba


# ---------------------------------------------------------------- background
whiteish = (mx > 226) & (sat < 24)
lbl, n = ndimage.label(whiteish)
border = np.unique(np.concatenate([lbl[0], lbl[-1], lbl[:, 0], lbl[:, -1]]))
bg = np.isin(lbl, border[border != 0])
pure = mn > 250
plbl, pn = ndimage.label(pure)
for i, s in enumerate(ndimage.sum(pure, plbl, range(1, pn + 1)) if pn else []):
    if s > 500:
        bg |= plbl == i + 1
fg = ndimage.binary_fill_holes(keep(~bg, 5000))
fg_soft = ~bg

# ---------------------------------------------------------------- colour families
skin = (R > 185) & (G > 120) & (G < 240) & (B > 80) & (B < 225) & (R - B > 22) & (R - B < 108) & (G - B > 0) & fg
skin = keep(skin, 150)
yellow = (R > 160) & (G > 130) & (B < 145) & (R - B > 75) & (G - B > 45) & fg
yellow = keep(yellow, 150)
navy = (B > R + 10) & (B > G + 4) & (val < 160) & fg
blue = (B > R + 28) & (B > 85) & fg
dark = (val < 85) & fg
hairish = navy | dark

# ---------------------------------------------------------------- head / hair / face
head_area = (Y < 205) & (X > 95) & (X < 310)
face_skin = keep(skin & (Y >= 55) & (Y <= 165) & (X >= 165) & (X <= 265), 30)

crown = np.zeros_like(fg)
crown[0:55, 110:300] = True
hair_seed = keep(hairish & head_area, 6)
lblh, nh = ndimage.label(hair_seed)
ids = np.unique(lblh[crown & hair_seed])
hair_core = np.isin(lblh, ids[ids != 0])
for i in range(1, nh + 1):
    comp = lblh == i
    if (comp & hair_core).any():
        continue
    ys, xs = np.where(comp)
    if len(xs) and ys.max() < 90 and len(xs) > 15:
        hair_core |= comp

head_blob = ndimage.binary_closing(hair_core | face_skin, disk(6))
head_blob = ndimage.binary_fill_holes(head_blob)
head_blob &= (Y < 210) & (X > 100) & (X < 315)

hair = ndimage.binary_closing(hair_core, disk(2)) & head_blob
hair = ndimage.binary_closing(hair, disk(2)) & head_blob
hair &= ~((mx > 230) & (sat < 36))
hair &= (val < 135) | (B > R + 4)
hair = keep(hair, 12)
hair = keep(hair, 25)

ys, xs = np.where(face_skin)
fcx, fcy = xs.mean(), ys.mean()
frx = (xs.max() - xs.min()) / 2 * 0.78 + 1
chin_y = min(ys.max() + 3, 163)
fry = max(10.0, chin_y - (fcy - 3))
face_oval = ellipse(fcx, fcy - 3, frx, fry)
face_region = head_blob & face_oval & (Y <= chin_y) & (Y >= 45)
inside_face = face_region

eye_white = inside_face & (mx > 185) & (sat < 48)
iris_amber = inside_face & (R > 110) & (R - B > 55) & (G > 60) & (sat > 55)
iris_blue = inside_face & (B > R + 25) & (B > 85) & (sat > 40)
mouth_zone = (Y >= 139) & (Y <= 150) & (X >= 206) & (X <= 228)
mouth_line = keep(inside_face & mouth_zone & (lum < 216) & ~eye_white, 2)

# ---------------------------------------------------------------- eyes
eyeR_box = (X >= 174) & (X <= 212) & (Y >= 86) & (Y <= 124)
eyeL_box = (X >= 226) & (X <= 264) & (Y >= 82) & (Y <= 120)


def fit_eye(iris_mask, white_mask, box, rx, ry, up=1.5):
    ys, xs = np.where(iris_mask & box)
    if len(xs) == 0:
        ys, xs = np.where((iris_mask | white_mask) & box)
    cx, cy = xs.mean(), ys.mean()
    return ellipse(cx, cy - up, rx, ry) & box, (cx, cy)


almondR, centerR = fit_eye(iris_amber, eye_white, eyeR_box, 13.0, 11.5)
almondL, centerL = fit_eye(iris_blue, eye_white, eyeL_box, 13.0, 11.5)


def iris_disc(iris_mask, almond, box):
    ys, xs = np.where(iris_mask & box)
    if not len(xs):
        return almond & False, (0, 0)
    rx = max(5.0, (xs.max() - xs.min() + 1) / 2 + 0.5)
    ry = max(5.0, (ys.max() - ys.min() + 1) / 2 + 0.5)
    return ellipse(xs.mean(), ys.mean(), rx * 0.86, ry * 0.86) & almond, (xs.mean(), ys.mean())


irisR_disc, irisR_center = iris_disc(iris_amber, almondR, eyeR_box)
irisL_disc, irisL_center = iris_disc(iris_blue, almondL, eyeL_box)

# ---------------------------------------------------------------- body
skin_hands = skin & ((X < 95) | (X > 320)) & (Y < 600)
skin_legs = skin & (Y > 530)
skin_neck = skin & (Y >= 135) & (Y < 185) & (X > 185) & (X < 245)

leg_lbl, ln = ndimage.label(keep(skin_legs, 500))
leg_sizes = ndimage.sum(skin_legs, leg_lbl, range(1, ln + 1))
order = np.argsort(leg_sizes)[::-1]
legA, legB = leg_lbl == order[0] + 1, leg_lbl == order[1] + 1
legR, legL = (legA, legB) if np.where(legA)[1].mean() < np.where(legB)[1].mean() else (legB, legA)

shoe_zone = Y >= 955
sock_zone = (Y > 855) & ~shoe_zone
sock = keep(fg & sock_zone & ~skin, 60)
shoe = keep(fg & shoe_zone, 60)
sockR, sockL = sock & (X < 210), sock & (X >= 210)
shoeR, shoeL = shoe & (X < 210), shoe & (X >= 210)

shorts = keep(fg & (Y > 478) & (Y < 560) & ~skin_legs & (X > 105) & (X < 305), 60)
shorts &= ~(Y > 548)

hoodie = yellow & (Y < 560)
# shoulder seam: sleeve outside a diagonal line from armpit to shoulder top
seamR = X < (150 - (Y - 200) * 0.18)
seamL = X > (258 + (Y - 200) * 0.18)
sleeveR = hoodie & seamR & (Y > 170)
sleeveL = hoodie & seamL & (Y > 170)
jacket = ndimage.binary_fill_holes(ndimage.binary_closing(hoodie, disk(2)))
jacket &= ~sleeveR & ~sleeveL
jacket &= ~ellipse(215, 172, 21, 34)
strap = keep(blue & (Y > 150) & (Y < 500) & (X > 120) & (X < 320), 40)

hand_lbl, hn = ndimage.label(keep(skin_hands, 80))
hand_sizes = ndimage.sum(skin_hands, hand_lbl, range(1, hn + 1))
horder = np.argsort(hand_sizes)[::-1]
hA, hB = hand_lbl == horder[0] + 1, hand_lbl == horder[1] + 1
handR, handL = (hA, hB) if np.where(hA)[1].mean() < np.where(hB)[1].mean() else (hB, hA)


def polygon_mask(pts):
    im = Image.new("L", (W, H), 0)
    ImageDraw.Draw(im).polygon([(float(x), float(y)) for x, y in pts], fill=255)
    return np.asarray(im) > 127


# ---------------------------------------------------------------- base body (plain undersuit)
torso_sil = fg & (Y >= 180) & (Y <= 565) & (X >= 118) & (X <= 312)
torso_sil = ndimage.binary_fill_holes(ndimage.binary_closing(torso_sil, disk(5)))
body_torso = ndimage.binary_erosion(torso_sil, disk(8)) & (Y >= 182)
body_torso &= ~skin_neck
body_torso &= ~ndimage.binary_dilation(sleeveR | sleeveL, disk(2))
arm_base_R = ndimage.binary_erosion(ndimage.binary_closing(sleeveR, disk(3)), disk(4))
arm_base_L = ndimage.binary_erosion(ndimage.binary_closing(sleeveL, disk(3)), disk(4))

# ---------------------------------------------------------------- hoodie splits
hood = yellow & (Y < 232) & (X > 132) & (X < 300) & ~sleeveR & ~sleeveL
hood = ndimage.binary_fill_holes(ndimage.binary_closing(hood, disk(2)))
pocket_poly = polygon_mask([(152, 412), (277, 412), (269, 473), (162, 473)])
pocket = pocket_poly
hood_strings = keep((val < 100) & (Y > 188) & (Y < 252) & (X > 196) & (X < 238), 4)
jacket &= ~hood
jacket &= ~pocket

# ---------------------------------------------------------------- bag end of the sash
bag = strap & (X > 290) & (Y > 378)
strap &= ~bag

# enclosed white gaps between legs / arms
gap = np.zeros_like(fg)
white_zone = (mn > 238) & (Y > 460) & (Y < 960) & (X > 100) & (X < 320)
wlbl, wn = ndimage.label(white_zone)
ids = set()
for sy, sx in [(600, 190), (700, 200), (800, 200), (900, 200), (520, 60), (520, 340)]:
    if wlbl[sy, sx]:
        ids.add(int(wlbl[sy, sx]))
for i in ids:
    gap |= wlbl == i
fg &= ~gap
fg_soft &= ~gap
for m in (legR, legL, sockR, sockL, shoeR, shoeL, shorts):
    m &= ~gap

# ---------------------------------------------------------------- z-order
priority = [
    ("hair_bangs", hair & ((X >= 185) & (X <= 250) | (Y < 45))),
    ("hair_side_R", hair & (X < 185)),
    ("hair_side_L", hair & (X > 250)),
    ("eye_R", (almondR | irisR_disc) & ~hair),
    ("eye_L", (almondL | irisL_disc) & ~hair),
    ("mouth", mouth_line & ~hair),
    ("face_base", face_region),
    ("hood_strings", hood_strings),
    ("hood", hood),
    ("pocket", pocket),
    ("strap", strap),
    ("bag", bag),
    ("hand_R", handR),
    ("hand_L", handL),
    ("arm_R", sleeveR),
    ("arm_L", sleeveL),
    ("jacket_torso", jacket & ~hood & ~pocket),
    ("shorts", shorts),
    ("sock_R", sockR),
    ("sock_L", sockL),
    ("shoe_R", shoeR),
    ("shoe_L", shoeL),
    ("leg_R", legR),
    ("leg_L", legL),
    ("body_inner", skin_neck),
    ("body_torso", body_torso),
    ("arm_base_R", arm_base_R),
    ("arm_base_L", arm_base_L),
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
    me = nidx[name]
    if r <= 0:
        return mask
    return mask | (ndimage.binary_dilation(mask, disk(r)) & (rank > me))


# ---------------------------------------------------------------- face
face_vis = vis_of("face_base")
face_full = ellipse(215, 82, 54, 81) & (Y <= chin_y)
face_full = ndimage.binary_closing(face_full, disk(1))
# clean skin gradient: median colour per horizontal band of visible skin
holes = ndimage.binary_dilation(almondR | almondL | mouth_line | (inside_face & (lum < 170)), disk(3))
bands = []
for yb in range(55, chin_y + 1, 6):
    m = face_full & skin & (Y >= yb) & (Y < yb + 6) & ~holes
    if m.sum() > 25:
        bands.append((yb + 2.5, np.median(rgb[m], axis=0)))
face_img = np.zeros_like(rgb)
if bands:
    bys = np.array([b[0] for b in bands])
    bcs = np.stack([b[1] for b in bands])
    for yy in range(H):
        if yy <= bys[0]:
            face_img[yy] = bcs[0]
        elif yy >= bys[-1]:
            face_img[yy] = bcs[-1]
        else:
            j = np.searchsorted(bys, yy)
            t = (yy - bys[j - 1]) / max(1e-6, (bys[j] - bys[j - 1]))
            face_img[yy] = bcs[j - 1] * (1 - t) + bcs[j] * t
else:
    face_img[:] = np.median(rgb[face_full], axis=0)
nose_zone = (X >= 214) & (X <= 222) & (Y >= 120) & (Y <= 131) & (lum < 222)
face_img[nose_zone] = rgb[nose_zone]
save_part("face_base", face_full, face_img, band=0)

# ---------------------------------------------------------------- eyes
def build_eye(side, almond, iris_disc, iris_col_mask):
    src = vis_of(f"eye_{side}")
    white_pts = src & (mx > 190) & (sat < 50)
    wcol = np.median(rgb[white_pts], axis=0) if white_pts.any() else np.array([250, 246, 244])
    eye_img = np.tile(wcol, (H, W, 1))
    # soft shadow under the upper lid
    top = almond & (Y < np.where(almond)[0].mean() - 2)
    shade_px = src & top
    if shade_px.any():
        scol = np.median(rgb[shade_px], axis=0)
        shade = np.clip((Y - (np.where(almond)[0].mean() - 5)) / 9.0, 0, 1)[..., None]
        eye_img = eye_img * shade + scol * (1 - shade)
    save_part(f"eye_{side}_sclera", almond, eye_img, band=1)

    gsrc = src & iris_disc & iris_col_mask
    if not gsrc.any():
        gsrc = src & iris_disc
    if not gsrc.any():
        gsrc = iris_col_mask & iris_disc
    iris_img = nearest_color(iris_disc & ~gsrc, gsrc, smooth=0.6) if gsrc.any() else rgb
    save_part(f"eye_{side}_iris", iris_disc, iris_img, band=1)

    lid = almond
    ring = ndimage.binary_dilation(lid, disk(4)) & ~lid & face_full
    lid_img = nearest_color(lid, ring & skin, smooth=1.0) if (ring & skin).any() else face_img
    ys, xs = np.where(lid)
    out = lid_img.copy()
    if len(xs):
        x0, x1 = xs.min(), xs.max()
        ytop, ybot = ys.min(), ys.max()
        base = ytop + 0.52 * (ybot - ytop)
        lash_px = src & (val < 90)
        lash_col = np.median(rgb[lash_px], axis=0) if lash_px.any() else np.array([40, 30, 34])
        lash = np.zeros_like(lid)
        for x in range(x0, x1 + 1):
            t = (x - x0) / max(1, (x1 - x0))
            yy = int(base + 2.4 * np.sin(np.pi * t) - 1.6 * t)
            lash[max(0, yy - 1):yy + 1, x] = True
        lash &= ndimage.binary_dilation(lid, disk(1))
        out[lash] = lash_col
    save_part(f"eye_{side}_closed", lid, out, band=1)


build_eye("R", almondR, irisR_disc, iris_amber)
build_eye("L", almondL, irisL_disc, iris_blue)

# ---------------------------------------------------------------- mouth
mv = vis_of("mouth")
save_part("mouth_closed", mv, band=1)
if mv.any():
    ys, xs = np.where(mv)
    mcx = (xs.min() + xs.max()) / 2
    mcy = (ys.min() + ys.max()) / 2
    rx = max(4.0, (xs.max() - xs.min()) / 2 + 0.8)
    cav = ellipse(mcx, mcy + 1.2, rx, 2.8) & face_full
    save_part("mouth_cavity", cav, np.tile(np.array([70, 22, 26]), (H, W, 1)), band=1)
    ring = ndimage.binary_dilation(cav, disk(1)) & ~cav & face_full
    save_part("mouth_lip_open", ring, np.tile(np.array([198, 116, 106]), (H, W, 1)), band=1)
    tongue = ellipse(mcx, mcy + 2.8, rx * 0.55, 1.6) & cav
    save_part("mouth_tongue", tongue, np.tile(np.array([214, 120, 130]), (H, W, 1)), band=1)
    teeth = ellipse(mcx, mcy + 0.4, rx * 0.7, 1.0) & cav
    save_part("mouth_teeth", teeth, np.tile(np.array([248, 244, 238]), (H, W, 1)), band=1)

# ---------------------------------------------------------------- other parts
complete = {
    "arm_R": ndimage.binary_closing(sleeveR, disk(3)),
    "arm_L": ndimage.binary_closing(sleeveL, disk(3)),
    "jacket_torso": ndimage.binary_closing(jacket, disk(2)) | (ndimage.binary_dilation(strap | bag | hood_strings, disk(4)) & fg),
    "leg_R": ndimage.binary_closing(legR, disk(3)) | (ndimage.binary_erosion(sockR | shoeR, disk(2)) & (Y < 1112)),
    "leg_L": ndimage.binary_closing(legL, disk(3)) | (ndimage.binary_erosion(sockL | shoeL, disk(2)) & (Y < 1112)),
    "shorts": ndimage.binary_closing(shorts, disk(3)),
}
skirt_r = {"hair_bangs": 0, "hair_side_R": 0, "hair_side_L": 0, "strap": 2,
           "hand_R": 2, "hand_L": 2, "arm_R": 0, "arm_L": 0, "jacket_torso": 0, "shorts": 0,
           "sock_R": 2, "sock_L": 2, "shoe_R": 2, "shoe_L": 2, "leg_R": 2, "leg_L": 2}
uc = np.array([226, 222, 230], np.float32)
shade = np.clip((Y - 180) / 320.0, 0, 1)[..., None]
undersuit_img = uc * (1 - 0.18 * shade)
bbands = []
for yb in range(60, H, 8):
    m = skin & (Y >= yb) & (Y < yb + 8)
    if m.sum() > 40:
        bbands.append((yb + 4, np.median(rgb[m], axis=0)))
skin_img = np.zeros_like(rgb)
if bbands:
    bys_b = np.array([b[0] for b in bbands])
    bcs_b = np.stack([b[1] for b in bbands])
    for yy in range(H):
        if yy <= bys_b[0]:
            skin_img[yy] = bcs_b[0]
        elif yy >= bys_b[-1]:
            skin_img[yy] = bcs_b[-1]
        else:
            j = np.searchsorted(bys_b, yy)
            t = (yy - bys_b[j - 1]) / max(1e-6, (bys_b[j] - bys_b[j - 1]))
            skin_img[yy] = bcs_b[j - 1] * (1 - t) + bcs_b[j] * t
BASE_FULL = {"body_torso": (body_torso, undersuit_img), "arm_base_R": (arm_base_R, skin_img), "arm_base_L": (arm_base_L, skin_img)}
for nm in names:
    if nm in ("eye_R", "eye_L", "mouth", "face_base"):
        continue
    if nm in BASE_FULL:
        bm, bi = BASE_FULL[nm]
        save_part(nm, bm, bi, band=2)
        continue
    vis = vis_of(nm)
    if not vis.any():
        continue
    full = complete.get(nm, vis)
    full = with_skirt(full, skirt_r.get(nm, 2), nm)
    target = full & ~vis
    img = nearest_color(target, vis, smooth=1.6 if nm == 'jacket_torso' else 0.8) if target.any() else rgb
    save_part(nm, vis | target, img, band=2)

# ---------------------------------------------------------------- back hair
sil = ndimage.binary_closing(head_blob, disk(2))
back = (np.roll(sil, 8, axis=0) | np.roll(sil, 4, axis=1) | np.roll(sil, -4, axis=1)) & ~face_full & ~hair
back = ndimage.binary_closing(back, disk(2))
back &= (Y < 215) & (X > 105) & (X < 310)
back = keep(back, 80)
hair_shadow = rgb[hair & (lum < 100)]
hcolor = np.median(hair_shadow, axis=0) if len(hair_shadow) else np.array([22, 25, 55])
save_part("back_hair", back, np.tile(hcolor, (H, W, 1)), band=3)

# ---------------------------------------------------------------- neck
neck_full = ellipse(215, 178, 17, 32) & (Y > 140) & ~hair
skin_src = skin_neck | (skin & (Y > 145) & (Y < 180))
img = nearest_color(neck_full & ~skin_src, skin_src, smooth=1.0) if skin_src.any() else rgb
save_part("body_inner", neck_full, img, band=1)

jaw_shadow = neck_full & (Y < chin_y + 14) & (Y > chin_y - 4)
shadow_px = rgb[(Y > chin_y - 6) & (Y < chin_y + 20) & (X > 195) & (X < 240) & (lum < 210)]
scol = np.median(shadow_px, axis=0) if len(shadow_px) else np.array([196, 140, 128])
shadow_alpha = np.clip(1.0 - (Y - chin_y + 4) / 16.0, 0.0, 1.0) * 0.85
save_part("neck_shadow", jaw_shadow, np.tile(scol, (H, W, 1)), band=1, alpha_img=shadow_alpha)

# ---------------------------------------------------------------- composite
order = ["back_hair", "body_torso", "body_inner", "neck_shadow", "arm_base_R", "arm_base_L", "leg_R", "leg_L", "sock_R", "sock_L", "shoe_R",
         "shoe_L", "shorts", "arm_R", "arm_L", "jacket_torso", "pocket", "hood", "hood_strings", "strap", "bag", "hand_R", "hand_L",
         "face_base", "eye_R_sclera", "eye_R_iris", "eye_L_sclera", "eye_L_iris",
         "mouth_closed", "hair_side_R", "hair_side_L", "hair_bangs"]
canvas = np.zeros((H + PAD_BOTTOM, W, 4), np.float32)
for nm in order:
    p = OUT / f"{nm}.png"
    if not p.exists():
        continue
    a = np.asarray(Image.open(p)).astype(np.float32)
    al = a[..., 3:4] / 255
    canvas[..., :3] = a[..., :3] * al + canvas[..., :3] * (1 - al)
    canvas[..., 3:4] = al + canvas[..., 3:4] * (1 - al)
BG = np.array([235, 235, 240], np.float32)
al = canvas[:H, ..., 3:4]
comp = np.clip(canvas[:H, ..., :3] * al + BG * (1 - al), 0, 255).astype(np.uint8)
side = np.concatenate([np.clip(rgb, 0, 255).astype(np.uint8), comp], axis=1)
Image.fromarray(side).save(OUT / "compare.png")
print("master size", W, H)
print("done", OUT)
