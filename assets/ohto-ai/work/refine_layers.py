"""Refine the Ohto Ai layer set in place (assets/ohto-ai/work/layers3).

Targets concrete defects found by compositing the shipped pack:
- strap/bag colour + shadow baked into the hoodie, sleeve and undersuit
- transparent hole left in the hoodie behind the pocket
- ragged leg silhouette with sock stripes baked below the sock
- sock/shoe narrower than the leg (skin peeking around them)
- yellow cuff fringe left on the skin arms and hands
- white unmix fringe and floating specks on the hair

Every step is deterministic and only touches the layers named below.
"""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

WORK = Path(__file__).resolve().parent
LAY = WORK / "layers3"
W, H = 403, 1183
YY, XX = np.mgrid[0:H, 0:W]


def load(name):
    return np.asarray(Image.open(LAY / f"{name}.png").convert("RGBA")).astype(np.float32)


def save(name, arr):
    a = np.clip(arr, 0, 255).astype(np.uint8)
    a[..., 3][a[..., 3] < 3] = 0
    Image.fromarray(a, "RGBA").save(LAY / f"{name}.png")
    ys, xs = np.where(a[..., 3] > 0)
    print(f"{name:18s} bbox=({xs.min()},{ys.min()})-({xs.max()},{ys.max()}) px={len(xs)}")


def disk(r):
    d = np.zeros((2 * r + 1, 2 * r + 1), bool)
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    d[yy * yy + xx * xx <= r * r] = True
    return d


def largest(mask):
    lbl, n = ndimage.label(mask)
    if n == 0:
        return mask
    sizes = ndimage.sum(mask, lbl, range(1, n + 1))
    return lbl == (np.argmax(sizes) + 1)


def clean_specks(arr, min_size=8, keep_main=False):
    al = arr[..., 3] > 10
    lbl, n = ndimage.label(al)
    if n == 0:
        return arr
    sizes = ndimage.sum(al, lbl, range(1, n + 1))
    main = int(np.argmax(sizes)) + 1
    for i, s in enumerate(sizes):
        if (keep_main and i + 1 != main) or (not keep_main and s < min_size):
            arr[lbl == i + 1, 3] = 0
    return arr


def inpaint(arr, region, dilate=0, smooth=0.0, fill_alpha=True, restrict=True):
    """Replace RGB (and optionally alpha) inside `region` from the nearest valid pixel."""
    a = arr.copy()
    reg = region.copy()
    if dilate:
        reg = ndimage.binary_dilation(reg, disk(dilate))
    if restrict:
        reg &= a[..., 3] > 0
    src = (a[..., 3] > 0) & ~reg
    if not reg.any() or not src.any():
        return a
    idx = ndimage.distance_transform_edt(~src, return_distances=False, return_indices=True)
    near = a[idx[0], idx[1]]
    a[reg, :3] = near[reg, :3]
    if fill_alpha:
        a[reg, 3] = near[reg, 3]
    if smooth:
        region_any = src | reg
        soft = ndimage.gaussian_filter(a[..., :3] * region_any[..., None], sigma=(smooth, smooth, 0))
        wgt = ndimage.gaussian_filter(region_any.astype(np.float32), sigma=smooth)
        blend = soft / np.maximum(wgt, 1e-6)[..., None]
        a[reg, :3] = blend[reg, :3]
    return a


# ------------------------------------------------------------------ strap / bag
strap = load("strap")
bag = load("bag")
pocket = load("pocket")
S = (strap[..., 3] > 8) | (bag[..., 3] > 8)

for name in ["jacket_torso", "arm_L", "arm_R", "body_torso", "hood"]:
    a = load(name)
    reg = ndimage.binary_dilation(S, disk(6)) & (a[..., 3] > 0)
    if name == "jacket_torso":
        # the strap crosses the sunflower: mirror the intact side across the
        # flower axis first so the petals are not replaced by plain hoodie
        dark = (a[..., 0] > 80) & (a[..., 0] < 175) & (a[..., 1] < 110) & (a[..., 2] < 80) & (a[..., 3] > 0)
        dark &= (YY > 260) & (YY < 380) & (XX > 180) & (XX < 260)
        if dark.any():
            cx = int(round(np.median(np.where(dark)[1])))
            srcx = np.clip(2 * cx - XX, 0, W - 1)
            src = a[YY, srcx]
            src_reg = ndimage.binary_dilation(S, disk(6))[YY, srcx]
            zone = (YY > 255) & (YY < 385) & (XX > cx - 45) & (XX < cx + 45)
            ok = reg & zone & ~src_reg & (src[..., 3] > 0)
            a[ok] = src[ok]
            reg &= ~zone
    a = inpaint(a, reg, dilate=0, smooth=1.2)
    save(name, a)

# transparent hole in the hoodie behind the pocket -> continuous fabric
a = load("jacket_torso")
hole = (pocket[..., 3] > 8) & (a[..., 3] < 8)
a = inpaint(a, hole | (pocket[..., 3] > 8), dilate=2, smooth=0.8, restrict=False)
save("jacket_torso", a)


# ------------------------------------------------------------------ skin fringe
def strip_colour(arr, pred, dilate=1):
    m = pred(arr) & (arr[..., 3] > 0)
    m = ndimage.binary_dilation(m, iterations=dilate) & (arr[..., 3] > 0)
    return inpaint(arr, m, dilate=0, smooth=0.8)


def yellowish(a):
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    return (R > 165) & (G > 130) & (B < 145) & (R - B > 70) & (G - B > 45)


for name in ["arm_base_R", "arm_base_L"]:
    a = load(name)
    a = strip_colour(a, yellowish, dilate=1)
    a = clean_specks(a, min_size=6)
    save(name, a)

# hands: re-tint the washed-out white matte with the face skin tone, keeping shading
SKIN = np.array([250.0, 221.0, 203.0], np.float32)
for name in ["hand_R", "hand_L"]:
    a = load(name)
    a = strip_colour(a, yellowish, dilate=1)
    al = a[..., 3] / 255.0
    m = al > 0.05
    lum = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
    med = np.median(lum[m]) if m.any() else 200.0
    f = np.clip(lum / max(1.0, med), 0.45, 1.08)
    a[m, :3] = SKIN * f[m][..., None]
    a = clean_specks(a, min_size=6)
    save(name, a)

# yellow hoodie residue along the undersuit silhouette
a = load("body_torso")
a = strip_colour(a, yellowish, dilate=1)
blueish = lambda q: (q[..., 2] > q[..., 0] + 25) & (q[..., 2] > q[..., 1] + 10) & (q[..., 2] > 80)
a = strip_colour(a, blueish, dilate=1)
save("body_torso", a)

# strap segment baked into the drawstrings and the left sleeve
strings = load("hood_strings")
blue_str = blueish(strings) & (strings[..., 3] > 0)
strings = inpaint(strings, blue_str, dilate=2, smooth=0.6)
save("hood_strings", strings)
arml = load("arm_L")
blue_arm = blueish(arml) & (arml[..., 3] > 0)
arml = inpaint(arml, blue_arm, dilate=2, smooth=0.8)
save("arm_L", arml)

# hoodie hem baked into the shorts (shows as an olive band when the hoodie is off)
a = load("shorts")
hem = lambda q: (q[..., 2] < 150) & (q[..., 0] > 50) & (q[..., 1] > 40) & (q[..., 0] - q[..., 2] > 30) & (q[..., 1] - q[..., 2] > 20)
a = strip_colour(a, hem, dilate=1)
save("shorts", a)


# ------------------------------------------------------------------ legs / socks / shoes
def smooth_alpha(mask, sigma=1.0, lo=0.35, hi=0.65):
    g = ndimage.gaussian_filter(mask.astype(np.float32), sigma)
    return np.clip((g - lo) / max(1e-6, hi - lo), 0, 1) * 255


for side in ["R", "L"]:
    leg = load(f"leg_{side}")
    sock = load(f"sock_{side}")
    shoe = load(f"shoe_{side}")
    la = leg[..., 3] > 20

    m = ndimage.binary_closing(la, disk(3))
    m = ndimage.binary_fill_holes(m)
    m = largest(m)
    leg[..., 3] = smooth_alpha(m, sigma=1.1, lo=0.30, hi=0.62)

    ys, xs = np.where(sock[..., 3] > 20)
    top = ys.min() if len(ys) else 10_000
    # the sock's real top is its first blue stripe; anything above is leg skin
    sr, sg, sb = sock[..., 0], sock[..., 1], sock[..., 2]
    stripe_blue = (sb > sr + 20) & (sb > 90) & (sock[..., 3] > 100)
    if stripe_blue.any():
        top = int(np.where(stripe_blue)[0].min())
    sock[YY < top, 3] = 0
    ys2, xs2 = np.where(shoe[..., 3] > 20)
    shoe_top = ys2.min() if len(ys2) else 10_000

    # recolour everything below the sock top with clean skin from above it
    R, G, B = leg[..., 0], leg[..., 1], leg[..., 2]
    warm = (R > 170) & (R - B > 18) & (G > 100)
    skin_src = (leg[..., 3] > 40) & (YY <= top) & warm
    below = (leg[..., 3] > 0) & (YY > top)
    if skin_src.any():
        idx = ndimage.distance_transform_edt(~skin_src, return_distances=False, return_indices=True)
        near = leg[idx[0], idx[1]]
        t = np.clip((YY[below] - top) / 8.0, 0, 1)[..., None]
        leg[below, :3] = leg[below, :3] * (1 - t) + near[below, :3] * t
        shade = np.clip((YY[below] - top) / 320.0, 0, 1)[..., None]
        leg[below, :3] *= 1.0 - 0.05 * shade
    # remove the horizontal colour banding of the extracted skin
    warm2 = warm & (leg[..., 3] > 200)
    for y in range(0, min(top, H)):
        rowm = warm2[y]
        if rowm.sum() > 15:
            med = np.median(leg[y, rowm][:, :3], axis=0)
            leg[y, rowm, :3] = leg[y, rowm, :3] * 0.25 + med * 0.75
    # blue shorts/shadow residue on the upper thigh
    bl = (leg[..., 2] > leg[..., 0] + 25) & (leg[..., 2] > leg[..., 1] + 10) & (leg[..., 2] > 80)
    leg = inpaint(leg, bl & (YY < 620), dilate=1, smooth=0.6)
    save(f"leg_{side}", leg)

    # the sock must wrap the whole leg width, the shoe the whole sock/ankle
    sock_mask = sock[..., 3] > 25
    leg_mask = leg[..., 3] > 25
    zone = (YY >= top) & (YY <= shoe_top + 12)
    add = leg_mask & zone & ~sock_mask
    if add.any():
        src = sock_mask
        idx = ndimage.distance_transform_edt(~src, return_distances=False, return_indices=True)
        near = sock[idx[0], idx[1]]
        sock[add, :3] = near[add, :3]
        sock[add, 3] = 255
    sock[..., 3] = smooth_alpha(sock[..., 3] > 20, sigma=0.8, lo=0.35, hi=0.6)
    sock = clean_specks(sock, min_size=20, keep_main=True)
    save(f"sock_{side}", sock)

    shoe_mask = shoe[..., 3] > 25
    ankle = (sock[..., 3] > 25) | leg_mask
    zone2 = YY >= shoe_top
    add2 = ankle & zone2 & ~shoe_mask
    if add2.any():
        idx = ndimage.distance_transform_edt(~shoe_mask, return_distances=False, return_indices=True)
        near = shoe[idx[0], idx[1]]
        shoe[add2, :3] = near[add2, :3]
        shoe[add2, 3] = 255
    shoe[..., 3] = smooth_alpha(shoe[..., 3] > 20, sigma=0.8, lo=0.35, hi=0.6)
    shoe = clean_specks(shoe, min_size=30, keep_main=True)
    save(f"shoe_{side}", shoe)


# ------------------------------------------------------------------ hair fringe / specks
for name in ["hair_bangs", "hair_side_R", "hair_side_L", "back_hair"]:
    a = load(name)
    al = a[..., 3]
    rgb = a[..., :3]
    mn, mx = rgb.min(axis=2), rgb.max(axis=2)
    white_edge = (al < 238) & (mn > 150) & (mx - mn < 55)
    a[white_edge, 3] = 0
    a = clean_specks(a, min_size=10)
    save(name, a)

# ------------------------------------------------------------------ neck backing
# Extend the neck up behind the jaw and a little sideways so a head turn can
# never open a background gap between the chin and the collar.
neck = load("body_inner")
nm = neck[..., 3] > 10
nm2 = ndimage.binary_dilation(nm, disk(6)) & (YY < 228) & (XX > 178) & (XX < 252)
if nm.any():
    idx = ndimage.distance_transform_edt(~nm, return_distances=False, return_indices=True)
    near = neck[idx[0], idx[1]]
    neck[nm2] = near[nm2]
save("body_inner", neck)

# ------------------------------------------------------------------ back hair
# The extracted back hair was a ring of detached fragments, which fly away
# from the head on a turn. Rebuild it as one solid mass behind the head from
# the existing face + front-hair silhouette (identity-preserving).
face = load("face_base")[..., 3] > 10
front = (
    (load("hair_bangs")[..., 3] > 10)
    | (load("hair_side_L")[..., 3] > 10)
    | (load("hair_side_R")[..., 3] > 10)
)
head = ndimage.binary_fill_holes(ndimage.binary_closing(face | front, disk(6)))
head &= YY < 235
nape = (((XX - 215) / 34.0) ** 2 + ((YY - 182) / 30.0) ** 2 <= 1) & (YY > 150)
mass = ndimage.binary_fill_holes(ndimage.binary_closing(head | nape, disk(2)))
mass &= (XX > 95) & (XX < 320) & (YY < 240)
bangs = load("hair_bangs")
bm = (bangs[..., 3] > 200) & (bangs[..., :3].mean(axis=2) < 120)
col = np.median(bangs[bm][:, :3], axis=0) if bm.any() else np.array([26, 32, 78])
rgb_back = np.tile(col, (H, W, 1))
shade = np.clip((YY - 80) / 160.0, 0, 1)[..., None]
rgb_back = rgb_back * (1 - 0.22 * shade)
out = np.zeros((H, W, 4), np.float32)
out[..., :3] = rgb_back
out[..., 3] = smooth_alpha(mass, sigma=1.2, lo=0.30, hi=0.60)
save("back_hair", out)

print("done")
