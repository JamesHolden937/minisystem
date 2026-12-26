#!/usr/bin/env python3
"""The canopy's pictures from the photographs of Parallax's trees (lab/lab.sh bake): crowns.py [OUT]. 512 m a side, seamless.
broad.png, needle.png = colour, height in alpha (1 = CanopyMesh.OakTop / PineTop); broadN.png, needleN.png = slope in rg, light that gets down there in b, and in alpha noise as even as the one that places the trees"""
import os, sys
import numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
ROOT = os.path.realpath(f"{os.path.dirname(os.path.abspath(__file__))}/../../../.."); OUT = sys.argv[1] if len(sys.argv) > 1 else f"{ROOT}/GameData/MiniSystem/PluginData/Kerbin"; SIZE, W = 512., 2048
f = np.hypot(np.fft.fftfreq(W, SIZE / W)[:, None], np.fft.rfftfreq(W, SIZE / W)[None])
blur = lambda a, m: np.fft.irfft2(np.fft.rfft2(a) * np.exp(-2 * (np.pi * f * m) ** 2), a.shape)
def noise(seed, cells=5):               # as kerbinMap.h's vn at 95 m: smooth between random corners, then spread evenly
    q = np.random.default_rng(seed).random((cells, cells)); t = np.arange(W) / W * cells; i = t.astype(int); u = t - i; u = u * u * (3 - 2 * u); r = lambda a, b: q[np.ix_((i + a) % cells, (i + b) % cells)]
    v = (r(0, 0) * (1 - u) + r(0, 1) * u) * (1 - u[:, None]) + (r(1, 0) * (1 - u) + r(1, 1) * u) * u[:, None]; k = np.empty(W * W); k[v.ravel().argsort()] = np.arange(W * W) / W / W; return k.reshape(W, W)


for name, top, seed in (("broad", 44, 3), ("needle", 72, 4)):
    a = np.asarray(Image.open(f"{ROOT}/logs/kerbinGame/trees/{name}.raw.png").convert("RGBA")).astype(np.float32)[::-1] / 255; a = a.reshape(W, 2, W, 2, 4); there = a[..., 3] > .01; n = there.sum((1, 3)); c = (a[..., :3] * there[..., None]).sum((1, 3)) / np.maximum(n, 1)[..., None]; h = a[..., 3].max((1, 3))
    mean = c[n > 0].mean(0); c = np.where((n > 0)[..., None], c, mean * .9); hs = blur(h, .5) * top; g = SIZE / W; sx, sy = -(np.roll(hs, -1, 1) - np.roll(hs, 1, 1)) / (2 * g), -(np.roll(hs, -1, 0) - np.roll(hs, 1, 0)) / (2 * g); q = np.hypot(sx, sy); s = np.minimum(1, 1.6 / np.maximum(q, 1e-6)); sx, sy = sx * s, sy * s; k = 1 / np.sqrt(1 + sx ** 2 + sy ** 2)
    light = np.clip(.62 + (hs - blur(hs, 7)) / 26, 0, 1); save = lambda im, out: Image.fromarray(np.rint(np.clip(im, 0, 1) * 255).astype(np.uint8)[::-1]).save(f"{OUT}/{out}.png", compress_level=3)
    save(np.concatenate([c, h[..., None]], -1), name); save(np.stack([.5 + .5 * sx * k, .5 + .5 * sy * k, light, noise(seed)], -1), name + "N")
    print(f"{name:6} covered {(n > 0).mean():.2f}, mean height {h.mean() * top:.0f} m, highest {h.max() * top:.0f}, colour {mean.round(3)}, light {light.mean():.2f}")
