#!/usr/bin/env python3
"""Uniformity check of a lon/lat map on the sphere: per latitude band, gradient energy along east (scaled by cos lat) vs north
(should not drift towards the poles), the lon seam, and the pole rows.  Usage: checkSphere.py file.dds|png [stride]"""
import sys, os
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
im = Image.open(sys.argv[1]); im.load()
a = np.array(im.convert('L'), np.float32)
st = int(sys.argv[2]) if len(sys.argv) > 2 else max(1, a.shape[1] // 4096)
a = a[::st, ::st] if st > 1 else a
h, w = a.shape
lat = (0.5 - (np.arange(h - 1) + 1) / h) * np.pi
gx = np.diff(a, axis=1, append=a[:, :1])           # wraps: includes the seam column pair
gy = np.diff(a, axis=0)
print('size', a.shape, ' structure-function ratio east/north at equal physical separation (1 = isotropic) for separations of 4/8/16 texels at the equator')
rows_lat = np.degrees((0.5 - (np.arange(h) + 0.5) / h) * np.pi)
for l0 in range(-75, 90, 15):
    band = np.where(np.abs(rows_lat - l0) < 7.5)[0]
    c = np.cos(np.radians(l0)); out = []
    for sep in (4, 8, 16):
        kx = max(1, int(round(sep / c)))
        ex = np.mean([((a[r, kx:] - a[r, :-kx]) ** 2).mean() for r in band[::3]])
        ey = np.mean([((a[r + sep] - a[r]) ** 2).mean() for r in band[::3] if r + sep < h])
        out.append(ex / ey)
    print('%+4d  east/north  %s   (mean %.0f std %.0f)' % (l0, '  '.join('%.2f' % x for x in out), a[band].mean(), a[band].std()))
seam = np.abs(a[:, 0].astype(np.float32) - a[:, -1]).mean(); inner = np.abs(np.diff(a, axis=1)).mean()
print('seam |col0-colN| %.2f vs typical neighbouring-column %.2f' % (seam, inner))
print('top row std %.2f, row at 10%% std %.2f' % (a[0].std(), a[h // 10].std()))
