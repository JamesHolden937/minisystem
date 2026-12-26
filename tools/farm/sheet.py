#!/usr/bin/env python3
"""Pictures side by side: sheet.py OUT COLUMNS FILE.. (each 960 wide, named)"""
import os, sys
from PIL import Image, ImageDraw
out, n, files = sys.argv[1], int(sys.argv[2]), sys.argv[3:]; W, H = 960, 540; s = Image.new("RGB", (n * W, -(-len(files) // n) * H))
for i, f in enumerate(files):
    im = Image.open(f).convert("RGB").resize((W, H)); d = ImageDraw.Draw(im); d.text((8, 4), os.path.basename(f)[:-4], fill="white", stroke_width=2, stroke_fill="black", font_size=22); s.paste(im, (i % n * W, i // n * H))
s.save(out)
