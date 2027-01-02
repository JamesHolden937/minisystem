#!/usr/bin/env python3
"""sheet.py OUT.png A.png B.png .. : the same three places of each frame, one row a frame"""
import sys
from PIL import Image
w = Image.new('RGB', (1920, 540 * len(sys.argv[2:])))
for j, f in enumerate(sys.argv[2:]):
    for i, box in enumerate([(850, 450, 1490, 990), (2500, 700, 3140, 1240), (2700, 480, 3340, 1020)]): w.paste(Image.open(f).crop(box), (i * 640, j * 540))
w.save(sys.argv[1])
