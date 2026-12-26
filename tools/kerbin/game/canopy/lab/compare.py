#!/usr/bin/env python3
"""How well do the _canopy pictures match the _trees ones, over the wood beyond the last single trees? compare.py: mean colour of both, and contrast at 2-8 and 8-40 pixels, by row bands"""
import glob, os, sys
import numpy as np
from PIL import Image
D = os.path.realpath(f"{os.path.dirname(os.path.abspath(__file__))}/../../../../../logs/kerbinGame/trees"); load = lambda f: np.asarray(Image.open(f).convert("RGB")).astype(float) / 255
def box(a, r): k = np.cumsum(np.cumsum(np.pad(a, ((r + 1, r), (r + 1, r)), "edge"), 0), 1); return (k[2*r+1:, 2*r+1:] - k[:-2*r-1, 2*r+1:] - k[2*r+1:, :-2*r-1] + k[:-2*r-1, :-2*r-1]) / (2*r+1) ** 2
for f in sys.argv[1:]:
    w = f.replace(":", "_"); t, c = load(f"{D}/{w}_trees.png"), load(f"{D}/{w}_canopy.png"); gt, gc = t.mean(2), c.mean(2); sky = (np.abs(t - np.array([.455, .62, .85])).max(2) < .03); diff = box((np.abs(t - c).max(2) > .004).astype(float), 6) > .5; m = diff & ~sky; print(f"{f}: compared {m.mean():.2f} of the picture")
    ys = np.flatnonzero(m.sum(1) > 200)
    for band in np.array_split(ys, 3):
        q = np.zeros_like(m); q[band] = m[band]; con = lambda g, a, b: (box(g, a) - box(g, b))[q].std(); print(f"  rows {band[0]:3}-{band[-1]:3}: trees {t[q].mean(0).round(3)} canopy {c[q].mean(0).round(3)} | fine contrast {con(gt, 1, 4):.3f} {con(gc, 1, 4):.3f} | coarse {con(gt, 4, 20):.3f} {con(gc, 4, 20):.3f}")
