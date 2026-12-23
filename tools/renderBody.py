#!/usr/bin/env python3
"""Lit preview of a generated body beside the game's current one, at the same scale and lighting.

  .venv/bin/python tools/renderBody.py Mun logs/procMun/mun.npz   -> logs/procMun/{globes,close}.png
Top row (globes) / left (close): current game (the baked Parallax maps). Bottom / right: generated.
"""
import json
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw

Image.MAX_IMAGE_PIXELS = None
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def current(body):
    cfg = open(f"{ROOT}/GameData/MiniSystem/MiniSystemParallax.cfg").read()
    block = cfg.split(f"@Body[{body}]")[1]
    lo = float(re.search(r"minTerrainAltitude = (\S+)", block)[1])
    hi = float(re.search(r"maxTerrainAltitude = (\S+)", block)[1])
    d = f"{ROOT}/GameData/MiniSystem/PluginData/Parallax/{body}"
    h = np.asarray(Image.open(f"{d}_Height.dds"), np.float32)     # DDS rows are south first
    h = lo + h[::-1] / np.iinfo(np.asarray(Image.open(f"{d}_Height.dds")).dtype).max * (hi - lo)
    c = np.asarray(Image.open(f"{d}_Color.dds").convert("RGB"))[::-1]
    return h, c


def lit(h, c, lat, lon, radius, sun):
    """Colour x Lambert light at points (lat, lon in radians); sun = (east, north, up) unit vector field or constant."""
    H, W = h.shape
    x = ((lon / (2 * np.pi) + 0.5) % 1) * W - 0.5
    y = np.clip((0.5 - lat / np.pi) * H - 0.5, 0, H - 1.001)

    def at(a, x, y):
        x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
        fx, fy = x - x0, y - y0
        if a.ndim == 3:
            fx, fy = fx[..., None], fy[..., None]
        x0, x1 = x0 % W, (x0 + 1) % W
        y1 = np.minimum(y0 + 1, H - 1)
        return (a[y0, x0] * (1 - fx) + a[y0, x1] * fx) * (1 - fy) + (a[y1, x0] * (1 - fx) + a[y1, x1] * fx) * fy
    ds = radius * np.pi / H
    cl = np.maximum(np.cos(lat), 0.05)
    se = (at(h, x + 1, y) - at(h, x - 1, y)) / (2 * ds * cl)
    sn = (at(h, x, np.maximum(y - 1, 0)) - at(h, x, np.minimum(y + 1, H - 1.001))) / (2 * ds)
    diff = (-se * sun[0] - sn * sun[1] + sun[2]) / np.sqrt(1 + se * se + sn * sn)
    return at(c.astype(np.float32), x, y) * np.clip(diff, 0, None)[..., None]


def globe(h, c, radius, lat0, lon0, S=900):
    y, x = np.mgrid[1:-1:S * 1j, -1:1:S * 1j]
    ok = x * x + y * y < 1
    z = np.sqrt(np.clip(1 - x * x - y * y, 0, 1))
    ca, sa = np.cos(np.radians(lat0)), np.sin(np.radians(lat0))
    Y = y * ca + z * sa
    Zf = -y * sa + z * ca
    lat = np.arcsin(np.clip(Y, -1, 1))
    dl = np.arctan2(x, Zf)
    lon = dl + np.radians(lon0)
    L = np.array([-0.62, 0.38, 0.69])
    L /= np.linalg.norm(L)          # camera frame: right, up, towards viewer
    Lw = np.array([L[0], L[1] * ca + L[2] * sa, -L[1] * sa + L[2] * ca])   # x, y (north), z (front meridian)
    e = Lw[0] * np.cos(dl) - Lw[2] * np.sin(dl)
    fwd = Lw[0] * np.sin(dl) + Lw[2] * np.cos(dl)
    sun = (e, Lw[1] * np.cos(lat) - fwd * np.sin(lat), Lw[1] * np.sin(lat) + fwd * np.cos(lat))
    img = lit(h, c, lat, lon, radius, sun) * 1.15
    img[~ok] = 0
    return np.clip(img, 0, 255).astype(np.uint8)


def closeup(h, c, radius, lat0, lon0, km=300, S=900, elev=25):
    """Square patch km wide (nadir view), low Sun from the west."""
    half = km * 500 / radius
    x, y = np.meshgrid(np.linspace(-half, half, S), np.linspace(half, -half, S))     # tangent plane, true at any latitude
    la0, lo0 = np.radians(lat0), np.radians(lon0)
    up = np.cos(la0) - y * np.sin(la0)
    la = np.arctan2(np.sin(la0) + y * np.cos(la0), np.hypot(up, x))
    lo = lo0 + np.arctan2(x, up)
    e = np.radians(elev)
    img = lit(h, c, la, lo, radius, (-np.cos(e), 0.0, np.sin(e))) * 1.5
    return np.clip(img, 0, 255).astype(np.uint8)


def label(a, text):
    im = Image.fromarray(a)
    ImageDraw.Draw(im).text((10, 10), text, fill=(255, 220, 80), font_size=22)
    return np.asarray(im)


if __name__ == "__main__":
    body, path = sys.argv[1], sys.argv[2]
    radius = json.load(open(f"{ROOT}/data/live/bodies_quarter.json"))[body]["radius"]
    old = current(body)
    z = np.load(path)
    new = (z["height"], z["color"])
    out = os.path.dirname(os.path.abspath(path))
    views = [(10, 0), (10, 120), (10, -120)]
    rows = [np.concatenate([label(globe(*m, radius, *v), f"{n}  lon {v[1]}") for v in views], 1)
            for n, m in (("current", old), ("new", new))]
    Image.fromarray(np.concatenate(rows, 0)).save(f"{out}/globes.png")
    spots = [(5, 10), (-35, 140)]
    rows = [np.concatenate([label(closeup(*m, radius, *s), f"{n}  300 km  {s}") for n, m in (("current", old), ("new", new))], 1)
            for s in spots]
    Image.fromarray(np.concatenate(rows, 0)).save(f"{out}/close.png")
    for n, m in (("current", old), ("new", new)):
        print(f"{n}: height {m[0].min():.0f} .. {m[0].max():.0f} m")
