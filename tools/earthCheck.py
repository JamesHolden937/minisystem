#!/usr/bin/env python3
"""Is Kerbin's land as rough as the real Earth's? Relief by feature width in km, over land only (sea floor counts as sea level).

  .venv/bin/python tools/earthCheck.py ref               real Earth (Real Solar System's map in the farm, read only), stock x2.5, the live game
  .venv/bin/python tools/earthCheck.py shore             how winding the coasts are, same three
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


def patches(H, R, step=STEP, N=N):
    """Square pieces of a globe's map, undistorted, at random places, for ever."""
    H = cp.asarray(H, cp.float32)
    h, w = H.shape
    rng = np.random.default_rng(5)
    s = (cp.arange(N) - N / 2 + .5) * step
    x, y = cp.meshgrid(s, -s)
    c = cp.hypot(x, y) / R
    k, a = cp.where(c > 0, cp.sin(c) / cp.maximum(c, 1e-9), 1) / R, cp.cos(c)
    while True:
        la, lo = np.arcsin(rng.uniform(-.9, .9)), rng.uniform(-np.pi, np.pi)
        X = a * np.cos(la) * np.cos(lo) - x * k * np.sin(lo) - y * k * np.sin(la) * np.cos(lo)
        Y = a * np.cos(la) * np.sin(lo) + x * k * np.cos(lo) - y * k * np.sin(la) * np.sin(lo)
        Z = a * np.sin(la) + y * k * np.cos(la)
        at = cp.stack([(.5 - cp.arcsin(cp.clip(Z, -1, 1)) / np.pi) * h - .5, ((cp.arctan2(Y, X) / (2 * np.pi) + .5) * w - .5) % w])
        yield map_coordinates(H, at, order=1, mode="nearest")


def relief(name, H, R, n=400):
    I, rows, rough = slice(EDGE, -EDGE), [], []
    for z in patches(H, R):
        if len(rows) == n:
            break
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


def length(land, step, km):
    """Length of the shore in km after smoothing away what is narrower than about 4 x km."""
    m = land.astype(cp.float32)
    m = (gaussian_filter(m, km * 1e3 / step) > .5).astype(cp.float32) if km else m
    k = int(100e3 / step)                                             # away from the edge
    gy, gx = cp.gradient(gaussian_filter(m, 1.2))
    return float(cp.hypot(gx, gy)[k:-k, k:-k].sum()) * step / 1e3


def winding(land, step):
    """How much longer the shore gets with bays and capes of about 10, 20, 40 and 80 km than with only wider ones; None without a real shore."""
    L = [length(land, step, e) for e in (2.5, 5, 10, 20, 40)]
    return [L[i] / L[4] for i in range(4)] if L[4] > 300 else None


def shore(name, H, R, n=300):
    rows = []
    for z in patches(H, R, 2400., 334):                               # 800 km wide, the middle 600 count
        if len(rows) == n:
            break
        if .25 < float((z > 0).mean()) < .75 and (w := winding(z > 0, 2400.)):
            rows.append(w)
    q = np.percentile(np.array(rows), (25, 50, 75, 90), axis=0)
    print(f"{name:11} shore length against its 160 km outline, with bays down to 10 / 20 / 40 / 80 km: " + " | ".join(f"{t} " + " ".join(f"{v:.2f}" for v in r) for t, r in zip(("quarter", "median", "three quarters", "most winding tenth"), q)), flush=True)


def live():
    cfg = open(f"{ROOT}/GameData/MiniSystem/MiniSystemParallax.cfg").read().split("@Body[Kerbin]")[1]
    lo, hi = (float(re.search(rf"{k}TerrainAltitude = (\S+)", cfg)[1]) for k in ("min", "max"))
    z = np.fromfile(f"{ROOT}/GameData/MiniSystem/PluginData/Parallax/Kerbin_Height.dds", "<u2", count=2048 * 4096, offset=128)
    return lo + z.reshape(2048, 4096)[::-1].astype(np.float32) / 65535 * (hi - lo)


if __name__ == "__main__":
    if not sys.argv[1:]:
        sys.exit(__doc__)
    for f in sys.argv[1:]:
        if f in ("ref", "shore"):
            does = relief if f == "ref" else shore
            does("real Earth", np.fromfile(EARTH, "<u2", offset=128, count=8192 * 16384).reshape(8192, 16384)[::-1].astype(np.float32) / 65535 * 19519.46 - 10919, 6371e3)
            does("stock x2.5", np.load(f"{ROOT}/logs/stockMaps/Kerbin/map.npz")["height"], 1500e3)
            does("live game", live(), 1500e3)
        else:
            relief(os.path.basename(f)[:-4], np.load(f)["height"], 1500e3)
