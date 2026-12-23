"""contactSheet.py DIR OUT.jpg [Body..]: globe | air | ground, one row per body."""
import os, sys
from PIL import Image, ImageDraw
d, out, names = sys.argv[1], sys.argv[2], sys.argv[3:]
W, H = 800, 450
s = Image.new("RGB", (3 * W, len(names) * H)); D = ImageDraw.Draw(s)
for i, n in enumerate(names):
    for j, k in enumerate(("globe", "air", "ground")):
        f = f"{d}/{n}_{k}.png"
        if os.path.exists(f): s.paste(Image.open(f).convert("RGB").resize((W, H)), (j * W, i * H))
    D.text((12, i * H + 8), n, fill=(255, 220, 80), font_size=32)
s.save(out, quality=90)
