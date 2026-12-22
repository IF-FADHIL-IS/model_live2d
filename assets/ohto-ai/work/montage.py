"""Grid montage of screenshots. usage: montage.py <dir> <out> <x0> <y0> <x1> <y1> <scale> <names...>"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

d = Path(sys.argv[1])
out = Path(sys.argv[2])
x0, y0, x1, y1 = map(int, sys.argv[3:7])
scale = float(sys.argv[7])
names = sys.argv[8:]

tiles = []
for n in names:
    p = d / f"{n}.png"
    if not p.exists():
        continue
    im = Image.open(p).convert("RGB").crop((x0, y0, x1, y1))
    im = im.resize((int(im.width * scale), int(im.height * scale)), Image.LANCZOS)
    dr = ImageDraw.Draw(im)
    dr.rectangle((0, 0, 110, 18), fill=(0, 0, 0))
    dr.text((4, 3), n, fill=(255, 255, 255))
    tiles.append(im)

if not tiles:
    print("no tiles")
    sys.exit(1)
w, h = tiles[0].size
cols = min(3, len(tiles))
rows = (len(tiles) + cols - 1) // cols
sheet = Image.new("RGB", (cols * (w + 6), rows * (h + 6)), (40, 40, 40))
for i, t in enumerate(tiles):
    sheet.paste(t, ((i % cols) * (w + 6), (i // cols) * (h + 6)))
sheet.save(out)
print(out, sheet.size)
