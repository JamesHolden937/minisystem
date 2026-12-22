#!/usr/bin/env python3
"""Tall clouds of Kerbin's cumulonimbus (Top) and low-cloud (Base) layers, generated vs stock, at the same km grid (35 S - 35 N).

Thickness = height range x the share of the cfg's coverageCurve where coverage x curve exceeds a threshold (the noise eats the rest;
0.25 and 0.4 bracket it). Rows: area share, towers per million km2, median width, and how many are narrower than 3 km (stock: none).
Curves and heights are the TPR cfg's cloudTypes, in order. ~15 s.   checkTowers.py [folder with other maps]"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, cupy as cp
from cupyx.scipy.ndimage import label
from PIL import Image
import procClouds as P
from cloudMaps import MAPS
KM, LAT = 0.6, 35
S = [.01728953, -.004032524, 1.633945, 1.633945]; E = [.9732781, -.006797761, -.8304251, -.5550035]; T = [.8104363, -.01274869, -.8304251, -.5550035]
CU = [S, [.08695792, .976166, .06669102, .04846065], [.9732781, -.006797761, -.7966601, -.5550035]]
CG = [S, [.09431168, .9640306, .06669102, -.8954304], [.2904161, .8003764, .2357683, .2357683], [.734686, .7428927, -3.4198, -1.176937], E]
# (thickness km, coverageCurve keys) per cloud type
LAYERS = dict(
    Top=[(9.7, [[.01728953, -.004032524, 1.633945, -.2416199], [.4307672, -.2456568, .2357683, .2357683], [.6933722, .9572497, .3691055, .3691055], T]),
         (9.7, [[.01353587, -.004032524, 1.633945, -.2865693], [.3094293, -.2708033, .2357683, .2357683], [.7246581, .9967468, .3691055, .3691055], T]),
         (9.7, [S, [.09431168, .9640306, .06669102, -.8954304], [.3024791, .8456836, .2357683, .2357683], [.7944202, 1.060928, -1.668839, -1.668839], E])],
    Base=[(1.7, [S, [.1140957, .8506892, .06669102, .261398], [.3686106, .9575245, 0, 0], [.9732781, -.006797761, -.369256, -.5550035]]),
          (2.7, CU), (3.7, CU),
          (4.7, [S, CU[1], [.4343985, .6765829, -1.224023, -1.224023], [.8816288, .3897246, -1.164106, -1.164106], CU[2]]),
          (5.7, CG[:3] + [[.59456, .7429472, -.001872113, -.001872113]] + CG[3:]), (5.7, CG)])


def curve(k, x):
    y = np.zeros_like(x)
    for a, b in zip(k[:-1], k[1:]):
        m = (x >= a[0]) & (x <= b[0]); d = b[0] - a[0]; t = (x[m] - a[0]) / d
        y[m] = (2*t**3 - 3*t**2 + 1) * a[1] + (t**3 - 2*t**2 + t) * d * a[3] + (3*t**2 - 2*t**3) * b[1] + (t**3 - t**2) * d * b[2]
    return np.clip(y, 0, None)


def lut(types, thr, n=128):
    C = np.array([curve(k, np.linspace(0, 1, 400)) for _, k in types]); H = [h for h, _ in types]; L = np.zeros((n, n), np.float32)
    for i in range(n):
        p = i / (n - 1) * (len(types) - 1); a = min(int(p), len(types) - 2); f = p - a; c = C[a] * (1 - f) + C[a + 1] * f
        L[i] = [(c * j / (n - 1) > thr).mean() * (H[a] * (1 - f) + H[a + 1] * f) for j in range(n)]
    return L


def strip(path, R):
    im = Image.open(path); im.load(); a = np.asarray(im.convert('L'), np.float32) / 255
    w = int(2 * np.pi * R / KM); a = np.asarray(Image.fromarray(a).resize((w, w // 2), Image.BOX if a.shape[1] > w else Image.BILINEAR)); h = w // 2
    return a[int(h * (.5 - LAT / 180)):int(h * (.5 + LAT / 180))]


DIR = sys.argv[1] if len(sys.argv) > 1 else P.DIR
for layer, heights in (('Top', (3, 5)), ('Base', (2, 3))):
    maps = dict(stock=[strip(os.path.join(P.GAME, MAPS['Kerbin' + layer + s]['src']), 600) for s in ('Coverage', 'Type')],
                ours=[strip(os.path.join(DIR, 'Kerbin%s%s.dds' % (layer, s)), 600 * P.SIZE) for s in ('Coverage', 'Type')])
    for thr in (.25, .4):
        L = lut(LAYERS[layer], thr)
        for hh in heights:
            for tag, (c, t) in maps.items():
                b = L[np.rint(t * 127).astype(int), np.rint(c * 127).astype(int)] > hh
                lab, n = label(cp.asarray(b)); w = 2 * np.sqrt(cp.asnumpy(cp.bincount(lab.ravel()))[1:] * KM**2 / np.pi); A = b.size * KM**2 / 1e6
                print('%-4s thr %.2f  > %d km thick  %-5s  area %.4f  %4.0f per 1e6 km2  median width %4.1f km  narrower than 3 km %3.0f'
                      % (layer, thr, hh, tag, b.mean(), n / A, np.median(w), (w < 3).sum() / A))
