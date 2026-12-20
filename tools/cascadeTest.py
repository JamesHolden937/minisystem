#!/usr/bin/env python3
"""Preview of the scale-nested cloud cascade: cascadeTest.py [key=value ...] -> scratch PNGs (flat, globe, crops).
Parameters of cloudCascade.params as key=value; W=8192 map width; OUT dir."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, cupy as cp
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
import procClouds as P
from cloudMaps import MAPS
kw = dict(a.split('=') for a in sys.argv[1:])
W = int(kw.pop('W', 8192)); OUT = kw.pop('OUT', '/tmp/claude-1000/s/632218903823/scratchpad/c'); os.makedirs(OUT, exist_ok=True)
kw = {k: float(v) for k, v in kw.items()}
mp = MAPS['KerbinBaseCoverage']
key = P.load_gray(mp['src']); h = W // 2
out = P.cascade_field('Kerbin', 'wx_cov', key, W, h, 7, **kw)
D = P.ZonalRef(key)(out[0] * 255)
img = cp.asnumpy(cp.clip(D, 0, 255)).astype(np.uint8)
Image.fromarray(img).save(OUT + '/full.png')
Image.fromarray(img[::W // 2048, ::W // 2048] if W >= 2048 else img).save(OUT + '/flat.png')
for n, (x, y) in dict(a=(0.5, 0.35), b=(0.85, 0.2), c=(0.2, 0.7)).items():
    r = 600; cx = int(x * W); cy = int(y * h)
    Image.fromarray(img[cy - r // 2:cy + r // 2, cx - r:cx + r]).save(OUT + f'/crop_{n}.png')
for i, nm in enumerate(('Wc', 'puff', 'Ws')):
    Image.fromarray((cp.asnumpy(cp.clip(out[i + 1], 0, 1)) * 255).astype(np.uint8)[::W // 1024, ::W // 1024]).save(OUT + f'/ch_{nm}.png')
print('ok', float(D.mean()))
