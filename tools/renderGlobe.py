#!/usr/bin/env python3
"""Orthographic preview of a coverage map PNG as white cloud over blue: renderGlobe.py map.png out.png [lat lon ...]"""
import sys, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
m = np.asarray(Image.open(sys.argv[1]).convert('L'), np.float32) / 255
H, W = m.shape
views = [(float(a), float(b)) for a, b in zip(sys.argv[3::2], sys.argv[4::2])] or [(15.0, 0.0), (15.0, 180.0)]
S = 700
y, x = np.mgrid[-1:1:S * 1j, -1:1:S * 1j]
r2 = x * x + y * y; ok = r2 < 1
z = np.sqrt(np.clip(1 - r2, 0, 1))
tiles = []
for la0, lo0 in views:
    a, b = np.radians(la0), np.radians(lo0)
    Y = -y * np.cos(a) + z * np.sin(a); Z2 = y * np.sin(a) + z * np.cos(a)
    lat = np.arcsin(np.clip(Y, -1, 1)); lon = np.arctan2(x, Z2) + b
    px = ((lon / (2 * np.pi)) % 1) * W; py = (0.5 - lat / np.pi) * H
    v = m[np.clip(py.astype(int), 0, H - 1), np.clip(px.astype(int), 0, W - 1)]
    shade = 0.45 + 0.55 * z
    ocean = np.array([0.08, 0.25, 0.55])[None, None] * shade[..., None]
    img = ocean * (1 - v[..., None]) + np.array([1, 1, 1])[None, None] * v[..., None] * shade[..., None] ** 0.5
    img[~ok] = 0
    tiles.append((np.clip(img, 0, 1) * 255).astype(np.uint8))
Image.fromarray(np.concatenate(tiles, 1)).save(sys.argv[2])
