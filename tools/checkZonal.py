#!/usr/bin/env python3
"""Zonal means (12 latitude bands, north to south) and coverage/type correlation: generated vs stock. checkZonal.py Body"""
import sys, os, struct
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
from PIL import Image
import procClouds as P
from cloudMaps import MAPS


def dds(path):
    d = open(path, 'rb').read()
    h, w = struct.unpack('<2I', d[12:20]); b = np.frombuffer(d[128:], np.uint8).reshape(h // 4, w // 4, 8)
    a0 = b[..., 0].astype(np.float32); a1 = b[..., 1].astype(np.float32)
    bits = np.zeros(b.shape[:2], np.uint64)
    for j in range(6): bits |= b[..., 2 + j].astype(np.uint64) << np.uint64(8 * j)
    pal = np.stack([a0, a1] + [((7 - i) * a0 + i * a1) / 7 for i in range(1, 7)], -1)
    tot = np.zeros_like(a0)
    for j in range(16): tot += np.take_along_axis(pal, ((bits >> np.uint64(3 * j)) & np.uint64(7)).astype(np.int64)[..., None], -1)[..., 0]
    return tot / 16        # block means: enough for zonal statistics


zon = lambda a, n=12: np.round([a[i * (a.shape[0] // n):(i + 1) * (a.shape[0] // n)].mean() for i in range(n)]).astype(int)
small = lambda a: np.asarray(Image.fromarray(a.astype(np.float32)).resize((1024, 512), Image.BOX)).ravel()
body = sys.argv[1]
for layer in ('Base', 'Top'):
    try:
        sc = P.load_gray(MAPS[body + layer + 'Coverage']['src']); st = P.load_gray(MAPS[body + layer + 'Type']['src'])
        gc = dds(os.path.join(P.DIR, body + layer + 'Coverage.dds')); gt = dds(os.path.join(P.DIR, body + layer + 'Type.dds'))
    except KeyError:
        continue
    print(layer, 'coverage stock', zon(sc), '\n     generated', zon(gc), '\n   type stock', zon(st), '\n   generated  ', zon(gt))
    print('   corr(cov,type) stock %.2f generated %.2f' % (np.corrcoef(small(sc), small(st))[0, 1], np.corrcoef(small(gc), small(gt))[0, 1]))
