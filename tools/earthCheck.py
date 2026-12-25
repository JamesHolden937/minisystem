#!/usr/bin/env python3
"""Is Kerbin's land as rough as the real Earth's? Relief by feature width in km, over land only (sea floor counts as sea level).

  .venv/bin/python tools/earthCheck.py ref               real Earth (Real Solar System's map in the farm, read only), stock x2.5, the live game
  .venv/bin/python tools/earthCheck.py FILE.npz ..       (height in m, row 0 = north, 1500 km radius)

400 random patches 600 km wide with at least 70 % land; the last figures are the most mountainous tenth of them (ranked by relief within 60 km).
The Earth map has 2.4 km a pixel, so its narrowest band reads a little low."""
import os
import re
import sys

import cupy as cp
import numpy as np
from cupyx.scipy.ndimage import gaussian_filter, map_coordinates

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EARTH = os.path.expanduser("~/kspfarm/rssro/game/GameData/Sol-Textures/PluginData/03_Earth-System/03_Earth/Kopernicus/Earth_VertexHeight.dds")
BLUR = [3, 6, 12, 24, 48]          # km; what lies between two blurs is up to about four times as wide
STEP, N, EDGE = 1500., 560, 80     # m between points, points across, points left out at the border


def relief(name, H, R, n=400):
    H = cp.asarray(H, cp.float32)
    h, w = H.shape
    rng = np.random.default_rng(5)
    s = (cp.arange(N) - N / 2 + .5) * STEP
    x, y = cp.meshgrid(s, -s)
    c = cp.hypot(x, y) / R
    k, a = cp.where(c > 0, cp.sin(c) / cp.maximum(c, 1e-9), 1) / R, cp.cos(c)
    I, rows, rough = slice(EDGE, -EDGE), [], []
    while len(rows) < n:
        la, lo = np.arcsin(rng.uniform(-.9, .9)), rng.uniform(-np.pi, np.pi)
        X = a * np.cos(la) * np.cos(lo) - x * k * np.sin(lo) - y * k * np.sin(la) * np.cos(lo)
        Y = a * np.cos(la) * np.sin(lo) + x * k * np.cos(lo) - y * k * np.sin(la) * np.sin(lo)
        Z = a * np.sin(la) + y * k * np.cos(la)
        at = cp.stack([(.5 - cp.arcsin(cp.clip(Z, -1, 1)) / np.pi) * h - .5, ((cp.arctan2(Y, X) / (2 * np.pi) + .5) * w - .5) % w])
        z = map_coordinates(H, at, order=1, mode="nearest")
        if float((z[I, I] > 0).mean()) < .7:
            continue
        z = cp.maximum(z, 0)
        B = [z] + [gaussian_filter(z, e * 1e3 / STEP) for e in BLUR]
        rows.append([float(((u - v)[I, I] ** 2).mean()) for u, v in zip(B, B[1:])])
        t = z[I, I].reshape(10, 40, 10, 40)
        rough.append(float((t.max((1, 3)) - t.min((1, 3))).mean()))
    rows, order = np.array(rows), np.argsort(rough)
    show = lambda r: "  ".join(f"<{e * 4:g} km {v:.0f}" for e, v in zip(BLUR, np.sqrt(r.mean(0))))
    print(f"{name:11} rms m, all land: {show(rows)} | most mountainous tenth: {show(rows[order[-n // 10:]])}", flush=True)


def live():
    cfg = open(f"{ROOT}/GameData/MiniSystem/MiniSystemParallax.cfg").read().split("@Body[Kerbin]")[1]
    lo, hi = (float(re.search(rf"{k}TerrainAltitude = (\S+)", cfg)[1]) for k in ("min", "max"))
    z = np.fromfile(f"{ROOT}/GameData/MiniSystem/PluginData/Parallax/Kerbin_Height.dds", "<u2", count=2048 * 4096, offset=128)
    return lo + z.reshape(2048, 4096)[::-1].astype(np.float32) / 65535 * (hi - lo)


if __name__ == "__main__":
    if not sys.argv[1:]:
        sys.exit(__doc__)
    for f in sys.argv[1:]:
        if f == "ref":
            relief("real Earth", np.fromfile(EARTH, "<u2", offset=128, count=8192 * 16384).reshape(8192, 16384)[::-1].astype(np.float32) / 65535 * 19519.46 - 10919, 6371e3)
            relief("stock x2.5", np.load(f"{ROOT}/logs/stockMaps/Kerbin/map.npz")["height"], 1500e3)
            relief("live game", live(), 1500e3)
        else:
            relief(os.path.basename(f)[:-4], np.load(f)["height"], 1500e3)
