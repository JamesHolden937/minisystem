#!/usr/bin/env python3
"""Preview of the painted cloud maps through the production path: paintTest.py [MAP ...] (default KerbinBaseCoverage
KerbinTopCoverage) -> OUT/<MAP>.png, full size, ZonalRef-mapped.  Env PARAMS='k=v,...' overrides cloudPaint.params; OUT dir."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, cupy as cp
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
import procClouds as P
import cloudPaint as CP
from cloudMaps import MAPS
OUT = os.environ.get('OUT', '/tmp/claude-1000/s/294809144217/scratchpad/p'); os.makedirs(OUT, exist_ok=True)
kw = {k: float(v) for k, v in (a.split('=') for a in os.environ.get('PARAMS', '').split(',') if a)}
if kw:
    _p = CP.params; CP.params = lambda **k: _p(**{**kw, **k})
for name in sys.argv[1:] or ['KerbinBaseCoverage', 'KerbinTopCoverage']:
    mp = MAPS[name]; w, h = mp['size'] if mp['kind'] != 'wxpng' else (16384, 8192)
    key = P.load_gray(mp['src'])
    f = P.weather_field(P.body_of(name), mp['kind'], key, w, h, 0, name=name)
    img = cp.asnumpy(cp.clip(P.ZonalRef(key)(f), 0, 255)).astype(np.uint8)
    Image.fromarray(img).save(f'{OUT}/{name}.png')
    print('ok', name, img.mean())
