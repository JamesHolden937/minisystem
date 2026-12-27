"""Colours of the same places in two pictures looking straight down from two heights (kerbinDiffer.py, VIEWS=x:85:60): is the map from orbit the colour of the terrain below the switch?
  sameSpot.py LOW.png KM HIGH.png KM name=x,y ..     x, y in LOW's pixels. The brighter half of each spot, so that cloud shadows count little. Python: .venv/bin/python"""
import sys, numpy as np
from PIL import Image
a, b = (np.asarray(Image.open(sys.argv[i]).convert("RGB")).astype(float) for i in (1, 3)); f = float(sys.argv[2]) / float(sys.argv[4]); cy, cx = a.shape[0] / 2, a.shape[1] / 2
def mean(im, x, y, r): p = im[int(y - r):int(y + r), int(x - r):int(x + r)].reshape(-1, 3); l = p.sum(1); return p[(l >= np.percentile(l, 50)) & (l <= np.percentile(l, 92))].mean(0).round()
for s in sys.argv[5:]: n, p = s.split("="); x, y = map(float, p.split(",")); print(f"{n:8}", mean(a, x, y, 32), mean(b, cx + (x - cx) * f, cy + (y - cy) * f, 29))
