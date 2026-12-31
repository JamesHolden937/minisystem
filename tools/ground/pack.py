#!/usr/bin/env python3
"""make.cpp's pictures for the shader: pack.py [N] -> logs/ground/KIND_{a,b}.png. a: colour / its mean / 2, height 0..1; b: slope to the right, upwards (tangent / 4 + .5), smoothness, open sky. meta.txt: KIND width height mean r g b"""
import os, subprocess, sys
import numpy as np
from PIL import Image
H = os.path.dirname(os.path.realpath(__file__)); O = os.path.realpath(H + "/../../logs/ground"); N = int(sys.argv[1]) if len(sys.argv) > 1 else 2048
subprocess.run(["clang++", "-O3", "-march=native", "-ffast-math", "-pthread", "-o", O + "/make", H + "/make.cpp"], check=True)
k = np.fft.fftfreq(N)[:, None] ** 2 + np.fft.rfftfreq(N)[None] ** 2
blur = lambda a, s: np.fft.irfft2(np.fft.rfft2(a) * np.exp(-2 * np.pi ** 2 * s * s * k), (N, N))
img = lambda a, f: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype("u1")).save(f"{O}/{f}.png")
meta = []
for kind, W in ("rock", 4.0), ("meadow", 2.0), ("cliff", 64.0), ("turf", 32.0):
    k2 = 2 if kind == "cliff" else 1; subprocess.run([O + "/make", kind, str(N * k2), O + "/raw"], check=True); d = np.fromfile(O + "/raw", "f4").reshape(N, k2, N, k2, 5).mean((1, 3));          # the cliff at twice the size, averaged: its edges are steps
    c, h, what = d[..., :3], d[..., 3].astype("f8"), d[..., 4]; px = W / N; h -= h.mean()
    if kind == "rock": h = .7 * h + .3 * blur(h, 1.5)
    if kind == "cliff": h = .75 * h + .25 * blur(h, 1.0)
    # open sky: how far the ground stands under its surroundings, at five sizes
    sky = np.ones((N, N))
    for s in ((2, 5, 13, 34, 90) if W < 60 else (2, 5, 13, 34, 90, 200)): sky *= 1 / (1 + np.maximum(blur(h, s) - h, 0) / (s * px) * 1.1)
    gx, gy = (s * (np.roll(h, -1, a) - np.roll(h, 1, a)) / 2 / px for a, s in ((1, 1), (0, -1)));          # y up, as the shader counts: the last row of a picture is v = 0
    lo, hi = np.percentile(h, [.05, 99.95]); mean = c.reshape(-1, 3).mean(0); smooth = {"rock": .22 - .12 * (what > .3), "meadow": .08 + .14 * (what > .8) + .10 * (abs(what - .5) < .1) + .12 * (abs(what - .3) < .1), "cliff": .20 - .10 * what, "turf": .10 - .04 * what}[kind]
    a = np.dstack([c / mean / 2 * (.6 + .4 * sky[..., None]) / (.6 + .4 * sky.mean()), (h - lo) / (hi - lo)]); g = np.sqrt(1 + (gx * gx + gy * gy) / 6); b = np.dstack([gx / g / 4 + .5, gy / g / 4 + .5, np.broadcast_to(smooth, h.shape), sky]); img(a, kind + "_a"); img(b, kind + "_b")
    meta.append(f"{kind} {W} {hi - lo:.4f} " + " ".join(f"{v:.4f}" for v in mean)); print(meta[-1], "sky", sky.mean().round(2), "slope", np.sqrt((gx ** 2 + gy ** 2).mean()).round(2))
    l = np.array([-.5, .55, .67]); n = np.dstack([-gx, -gy, np.ones_like(h)]); n /= np.linalg.norm(n, axis=2, keepdims=True); img((c * (.35 * sky + 1.1 * np.clip((n * l).sum(2), 0, 1))[..., None]) * 1.3, kind + "_look")
open(O + "/meta.txt", "w").write("\n".join(meta) + "\n"); os.remove(O + "/raw")
