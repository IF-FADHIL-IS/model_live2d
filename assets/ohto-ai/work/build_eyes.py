"""Eye layers for the Ohto Ai pack, taken from the big face close-up panel.

The close-up gives clean, large eye art; it is downscaled (never upscaled) onto
the full-body eye positions, so iris / pupil / highlight detail survives.
"""
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

WORK = Path(__file__).resolve().parent
SHEET = WORK.parents[1] / "reference" / "ohto-ai-character-design.png"
OUT = WORK / "layers3"
DBG = WORK / "debug3"
DBG.mkdir(exist_ok=True)
CANVAS = (1183, 403)

sheet = np.asarray(Image.open(SHEET).convert("RGB")).astype(np.float32)
close = sheet[20:430, 430:800]
ch, cw = close.shape[:2]
R, G, B = close[..., 0], close[..., 1], close[..., 2]
mx = close.max(axis=2)
sat = mx - close.min(axis=2)
val = mx
Y, X = np.mgrid[0:ch, 0:cw]

skin = (R > 190) & (G > 120) & (G < 245) & (B > 90) & (R - B > 20) & (R - B < 110) & (G - B > 5)
white = (mx > 205) & (sat < 34)
amber = (R - B > 105) & (G - B > 45) & (R > 140)
blue = (B > R + 12) & (B > 95) & (sat > 45)

boxes = {"R": (118, 200, 196, 268), "L": (202, 200, 280, 268)}
full_centers = {"R": (188.5, 103.0), "L": (249.5, 104.0)}
full_sizes = {"R": (26, 23), "L": (26, 23)}


def paste(name, arr, box_slice, scale_box, dst_center):
    (ay0, ay1, ax0, ax1) = box_slice
    fw, fh = scale_box
    sub = arr[ay0:ay1 + 1, ax0:ax1 + 1]
    sh, sw = sub.shape[:2]
    scale = min(fw / sw, fh / sh)
    nw, nh = max(2, int(round(sw * scale))), max(2, int(round(sh * scale)))
    rgba = np.zeros((sh, sw, 4), np.float32)
    rgba[..., :3] = sub[..., :3] * (sub[..., 3:4] / 255)
    rgba[..., 3:4] = sub[..., 3:4]
    im = Image.fromarray(np.clip(rgba, 0, 255).astype(np.uint8), "RGBA").resize((nw, nh), Image.LANCZOS)
    small = np.asarray(im).astype(np.float32)
    a = small[..., 3:4] / 255
    a[a < 0.06] = 0
    col = small[..., :3] / np.maximum(a, 1e-4)
    out = np.zeros((CANVAS[0], CANVAS[1], 4), np.uint8)
    dx0 = int(round(dst_center[0] - nw / 2))
    dy0 = int(round(dst_center[1] - nh / 2))
    ys2 = slice(max(0, dy0), min(CANVAS[0], dy0 + nh))
    xs2 = slice(max(0, dx0), min(CANVAS[1], dx0 + nw))
    sy0, sx0 = ys2.start - dy0, xs2.start - dx0
    hh, ww = ys2.stop - ys2.start, xs2.stop - xs2.start
    out[ys2, xs2, :3] = np.clip(col[sy0:sy0 + hh, sx0:sx0 + ww], 0, 255).astype(np.uint8)
    out[ys2, xs2, 3] = np.clip(a[sy0:sy0 + hh, sx0:sx0 + ww, 0] * 255, 0, 255).astype(np.uint8)
    Image.fromarray(out).save(OUT / f"{name}.png")
    print(f"{name:16s} {nw}x{nh} at {dx0},{dy0}")


for side, (x0, y0, x1, y1) in boxes.items():
    box = (X >= x0) & (X < x1) & (Y >= y0) & (Y < y1)
    icol = (amber if side == "R" else blue) & box
    seed = icol | (white & box)
    ys, xs = np.where(seed)
    ax0, ax1, ay0, ay1 = xs.min(), xs.max(), ys.min(), ys.max()
    acx, acy = (ax0 + ax1) / 2, (ay0 + ay1) / 2
    arx, ary = (ax1 - ax0) / 2 + 2.0, (ay1 - ay0) / 2 + 2.0
    almond = ((X - acx) / arx) ** 2 + ((Y - acy) / ary) ** 2 <= 1
    ay0, ay1, ax0, ax1 = int(acy - ary), int(acy + ary), int(acx - arx), int(acx + arx)

    # pupil -> iris centre
    dk = almond & (val < 120)
    dl, dn = ndimage.label(dk)
    core = ((X - acx) / (0.3 * arx)) ** 2 + ((Y - acy) / (0.3 * ary)) ** 2 <= 1
    best, bsize = None, 0
    for i in range(1, dn + 1):
        comp = dl == i
        sz = comp.sum()
        if sz > bsize and (comp & core).any():
            best, bsize = comp, sz
    if best is not None:
        pys, pxs = np.where(best)
        icx, icy = pxs.mean(), pys.mean()
    else:
        icx, icy = acx, acy
    iris = ((X - icx) / (0.40 * 2 * arx)) ** 2 + ((Y - icy) / (0.36 * 2 * ary)) ** 2 <= 1
    iris &= almond

    # sclera
    sclera = np.zeros((ch, cw, 4), np.float32)
    bright = almond & (Y < icy) & (mx > 175) & (sat < 50)
    scol = np.median(close[bright], axis=0) if bright.any() else np.array([214, 208, 222], np.float32)
    fade = np.clip((Y - (icy - 1)) / 8.0, 0, 1)[..., None]
    sclera[..., :3] = scol * (1 - fade) + np.array([252, 250, 252]) * fade
    sclera[..., 3] = np.where(almond, 255, 0)

    # iris
    ir = np.zeros((ch, cw, 4), np.float32)
    ir[..., :3] = close
    ir[..., 3] = np.where(iris, 255, 0)
    known = iris & (icol | (best if best is not None else np.zeros_like(almond)))
    if known.any():
        idx = ndimage.distance_transform_edt(~known, return_distances=False, return_indices=True)
        fill = close[idx[0], idx[1]]
        ir[..., :3] = np.where((iris & ~known)[..., None], fill, ir[..., :3])

    # closed lid
    closed = np.zeros((ch, cw, 4), np.float32)
    below = skin & (Y > ay1 + 1) & (Y <= ay1 + 9) & (X >= ax0) & (X <= ax1)
    above = skin & (Y >= ay0 - 7) & (Y < ay0) & (X >= ax0) & (X <= ax1)
    c_below = np.median(close[below], axis=0) if below.any() else np.array([250, 228, 214], np.float32)
    c_above = np.median(close[above], axis=0) if above.any() else c_below * 0.93
    g = np.clip((Y - ay0) / max(1.0, ay1 - ay0), 0, 1)[..., None]
    closed[..., :3] = c_above * (1 - g) + c_below * g
    closed[..., 3] = np.where(almond, 255, 0)
    lash_px = almond & (val < 100) & (Y < acy)
    lash_color = np.median(close[lash_px], axis=0) if lash_px.any() else np.array([30, 26, 45])
    lash = np.zeros((ch, cw), bool)
    base = ay0 + 0.62 * (ay1 - ay0)
    for x in range(ax0, ax1 + 1):
        t = (x - ax0) / max(1, (ax1 - ax0))
        yy = int(base + 2.6 * np.sin(np.pi * t) - 2.0 * t)
        lash[max(0, yy - 1):yy + 1, x] = True
    lash &= almond
    closed[lash, :3] = lash_color

    sl = (ay0, ay1, ax0, ax1)
    paste(f"eye_{side}_sclera", sclera, sl, full_sizes[side], full_centers[side])
    paste(f"eye_{side}_iris", ir, sl, full_sizes[side], full_centers[side])
    paste(f"eye_{side}_closed", closed, sl, full_sizes[side], full_centers[side])
    strip = np.concatenate([
        np.clip(close[ay0:ay1 + 1, ax0:ax1 + 1], 0, 255).astype(np.uint8),
        np.clip(sclera[ay0:ay1 + 1, ax0:ax1 + 1, :3], 0, 255).astype(np.uint8),
        np.clip(ir[ay0:ay1 + 1, ax0:ax1 + 1, :3], 0, 255).astype(np.uint8),
        np.clip(closed[ay0:ay1 + 1, ax0:ax1 + 1, :3], 0, 255).astype(np.uint8),
    ], axis=1)
    Image.fromarray(strip).resize((strip.shape[1] * 3, strip.shape[0] * 3), Image.NEAREST).save(DBG / f"eye_{side}_strip.png")
print("done")
