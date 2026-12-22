"""Natural anime mouth layers for the Ohto Ai pack.

No lipstick: soft desaturated warm tones, a thin seam, no gloss. The renderer
scales / morphs these layers with ParamMouthOpenY / Form / Funnel / Pucker.
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

WORK = Path(__file__).resolve().parent
OUT = WORK / "layers3"
W, H = 403, 1183
MCX, MCY = 216.5, 142.5

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)

LINE = np.array([128, 92, 82], np.float32)
SEAM = np.array([104, 62, 54], np.float32)
CAV_TOP = np.array([54, 26, 30], np.float32)
CAV_MID = np.array([86, 44, 46], np.float32)
CAV_BOT = np.array([124, 68, 68], np.float32)
TONGUE = np.array([186, 118, 120], np.float32)
TEETH = np.array([247, 244, 240], np.float32)


def canvas(color, alpha):
    out = np.zeros((H, W, 4), np.float32)
    out[..., :3] = color
    out[..., 3] = np.clip(alpha, 0, 1)
    return out


def save(name, arr):
    out = arr.copy()
    out[..., 3] = np.clip(out[..., 3], 0, 1) * 255
    out[..., 3][out[..., 3] < 16] = 0
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(OUT / f"{name}.png")
    ys, xs = np.where(arr[..., 3] > 0.03)
    print(f"{name:18s} bbox=({xs.min()},{ys.min()})-({xs.max()},{ys.max()})" if len(xs) else f"{name} empty")


def aa(draw_fn, w=W, h=H, ss=4):
    """Supersample a shape function: fn(draw, s) draws at scale s on an 1-bit image."""
    im = Image.new("L", (w * ss, h * ss), 0)
    d = ImageDraw.Draw(im)
    draw_fn(d, ss)
    return np.asarray(im.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255.0


# ---------------------------------------------------------------- closed line
def closed_shape(d, s):
    pts = []
    for i in range(41):
        t = i / 40
        x = 209.8 + t * (223.2 - 209.8)
        y = 141.9 + 1.8 * np.sin(np.pi * t) ** 1.5
        pts.append((x * s, y * s))
    d.line(pts, fill=255, width=max(1, int(1.2 * s)))


alpha = aa(closed_shape) * 0.82
save("mouth_closed", canvas(LINE, alpha))


# ---------------------------------------------------------------- cavity
def cavity_edge_y(x):
    """Top and bottom edges of the open mouth as a function of x."""
    t = (x - MCX) / 11.0
    t = np.clip(t, -1, 1)
    top = MCY + 1.0 - 1.4 * (1 - t * t)
    bot = MCY + 2.0 + 9.5 * np.sqrt(np.clip(1 - t * t, 0, 1)) ** 0.8
    return top, bot


def cavity_fn(d, s, inset=0.0):
    pts_top, pts_bot = [], []
    for x in np.linspace(MCX - 11 + inset, MCX + 11 - inset, 60):
        top, bot = cavity_edge_y(x)
        pts_top.append((x * s, (top + inset) * s))
        pts_bot.append((x * s, (bot - inset) * s))
    d.polygon(pts_top + pts_bot[::-1], fill=255)


cav = aa(cavity_fn)
g = np.clip((YY - (MCY + 1)) / 10.5, 0, 1)[..., None]
cav_col = np.where(g < 0.5, CAV_TOP + (CAV_MID - CAV_TOP) * (g / 0.5), CAV_MID + (CAV_BOT - CAV_MID) * ((g - 0.5) / 0.5))
cav_img = np.zeros((H, W, 4), np.float32)
cav_img[..., :3] = cav_col
cav_img[..., 3] = cav
save("mouth_cavity", cav_img)

# ---------------------------------------------------------------- lip seam (thin outline only)
seam = aa(lambda d, s: cavity_fn(d, s)) - aa(lambda d, s: cavity_fn(d, s, inset=1.1))
seam = np.clip(seam, 0, 1) * 0.85
save("mouth_lip_open", canvas(SEAM, seam))

# ---------------------------------------------------------------- teeth
def teeth_fn(d, s):
    pts_top, pts_bot = [], []
    for x in np.linspace(MCX - 7.2, MCX + 7.2, 40):
        top, _ = cavity_edge_y(x)
        pts_top.append((x * s, top * s))
        pts_bot.append((x * s, (top + 2.1) * s))
    d.polygon(pts_top + pts_bot[::-1], fill=255)


teeth = aa(teeth_fn) * np.clip((YY - (MCY + 2.6)) / -1.6, 0, 1)
save("mouth_teeth", canvas(TEETH, teeth * cav))

# ---------------------------------------------------------------- tongue
tongue_a = np.clip(1 - (((XX - MCX) / 7.6) ** 2 + ((YY - (MCY + 11.4)) / 4.2) ** 2), 0, 1) ** 0.7
tongue_a = np.clip(tongue_a * 1.6, 0, 1) * cav
save("mouth_tongue", canvas(TONGUE, tongue_a * 0.92))

# ---------------------------------------------------------------- pout (U / O)
pout_w, pout_h = 5.4, 5.0
pout = np.clip(1 - (((XX - MCX) / pout_w) ** 2 + ((YY - (MCY + 2.6)) / pout_h) ** 2), 0, 1) ** 0.5
pout = np.clip(pout * 2.2, 0, 1)
gp = np.clip((YY - (MCY - 2.4)) / 10.0, 0, 1)[..., None]
pout_col = np.where(gp < 0.5, CAV_TOP + (CAV_MID - CAV_TOP) * (gp / 0.5), CAV_MID + (CAV_BOT - CAV_MID) * ((gp - 0.5) / 0.5))
pout_img = np.zeros((H, W, 4), np.float32)
pout_img[..., :3] = pout_col
pout_img[..., 3] = pout
save("mouth_pout", pout_img)

# ---------------------------------------------------------------- debug sheet
dbg = np.zeros((80, 220, 3), np.uint8) + 250
for i, nm in enumerate(["mouth_closed", "mouth_cavity", "mouth_lip_open", "mouth_teeth", "mouth_tongue", "mouth_pout"]):
    a = np.asarray(Image.open(OUT / f"{nm}.png")).astype(np.float32)
    sub = a[130:155, 200:234]
    al = sub[..., 3:4] / 255
    comp = (sub[..., :3] * al + 250 * (1 - al)).astype(np.uint8)
    x0 = 4 + i * 36
    dbg[4:29, x0:x0 + 34] = comp
sheet = Image.fromarray(dbg).resize((220 * 6, 80 * 6), Image.NEAREST)
sheet.save(WORK / "audit" / "mouth_layers.png")
print("done")
