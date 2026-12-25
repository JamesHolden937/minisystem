#!/usr/bin/env python3
"""Stock biome map of a body, offline, straight out of the game's resources.assets (read only).

  .venv/bin/python tools/stockBiomes.py kerbin   -> logs/stockMaps/Kerbin/biomes.npz: index (row 0 = north, column 0 = longitude -180), names, colors
The game's map files run from longitude 90 westward (longitude = 90 - 360 x), seen from inside the globe: turned round here. Checked against seven launch sites.
The map is a ScriptableObject: name, map name, 3 ints (width, height, bytes a pixel), the pixels, then the biome list (colour, name, display name, value).
Only bodies whose map has 3 bytes a pixel. Only Kerbin has been tried.
"""
import mmap
import os
import struct
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.expanduser("~/KSP-Retooled/KSP_x64_Data/resources.assets")
body = sys.argv[1].lower()
with open(F, "rb") as f:
    m = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
    name, i = f"{body}_biomes".encode(), -1
    while (i := m.find(name, i + 1)) >= 0:               # the name turns up elsewhere too: take the one followed by a map
        q = (i + len(name) + 3) & ~3
        w, h, b, size = struct.unpack_from("<4I", m, q)
        if 0 < w <= 16384 and 0 < h <= 8192 and b == 3 and size == w * h * b:
            break
    else:
        sys.exit("no map with 3 bytes a pixel found")
    q += 12
    rgb = np.frombuffer(m[q + 4:q + 4 + w * h * b], np.uint8).reshape(h, w, b)[::-1, :, :3]
    p = (q + 4 + w * h * b + 3) & ~3
    p += 4                                               # row length
    n, = struct.unpack_from("<I", m, p); p += 4
    names, colors = [], []
    for _ in range(n):
        c = struct.unpack_from("<4f", m, p); p += 16
        s = []
        for _ in range(2):
            ln, = struct.unpack_from("<I", m, p)
            s.append(m[p + 4:p + 4 + ln].decode()); p += 4 + ((ln + 3) & ~3)
        p += 12                                          # science value and two more numbers
        names.append(s[0]); colors.append(np.round(np.array(c[:3]) * 255))
C = np.array(colors, np.int32)
key = (rgb.astype(np.int32) * (65536, 256, 1)).sum(-1)
u, inv = np.unique(key, return_inverse=True)
U = np.stack([u >> 16, u >> 8 & 255, u & 255], -1)
near = ((U[:, None] - C[None]) ** 2).sum(-1).argmin(1).astype(np.uint8)
idx = near[inv].reshape(h, w)[:, (w * 3 // 4 - 1 - np.arange(w)) % w]
os.makedirs(f"{ROOT}/logs/stockMaps/{body.title()}", exist_ok=True)
np.savez_compressed(f"{ROOT}/logs/stockMaps/{body.title()}/biomes.npz", index=idx, names=names, colors=C)
lat = np.pi * (0.5 - (np.arange(h) + 0.5) / h)
W = np.cos(lat)[:, None] * np.ones(w); W /= W.sum()
for k, nm in enumerate(names):
    print(f"{nm:22} {W[idx == k].sum():6.1%}  rgb {C[k]}")
