#!/usr/bin/env python3
"""sheet.py OUT COLUMNS NAME.. : pictures of logs/ground side by side, with their names"""
import os, sys
from PIL import Image, ImageDraw, ImageFont
D = os.path.dirname(os.path.realpath(__file__)) + "/../../logs/ground/"; k, names = int(sys.argv[2]), sys.argv[3:]; w = 1920 // k; h = w * 9 // 16; s = Image.new("RGB", (k * w, -(-len(names) // k) * h)); d = ImageDraw.Draw(s)
for i, n in enumerate(names): n, _, t = n.partition("="); s.paste(Image.open(D + n + ".png").convert("RGB").resize((w - 4, h - 4), Image.LANCZOS), (i % k * w, i // k * h)); d.text((i % k * w + 12, i // k * h + 8), t or n, fill="white", stroke_width=3, stroke_fill="black", font_size=26)
s.save(sys.argv[1], quality=90)
