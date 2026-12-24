#!/usr/bin/env python3
"""Is a procedural Mun's relief the size of the real Moon's? Relief by feature width in km, slopes over 700 m, and straight steps (a feature cut off at the edge of its patch).

  .venv/bin/python tools/reliefCheck.py FILE.npz ..      (height, row 0 = north, 500 km radius)
  .venv/bin/python tools/reliefCheck.py ref              the real Moon (Real Solar System's map in the farm, read only), stock x2.5, TPR

160 random patches 420 km wide between 53 deg south and north, the same places for every map."""
import os
import sys

import cupy as cp
import numpy as np
from cupyx.scipy.ndimage import gaussian_filter, map_coordinates

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LUNA = os.path.expanduser("~/kspfarm/rssro/game/GameData/Sol-Textures/PluginData/03_Earth-System/03-01_Luna/Kopernicus/Luna_VertexHeight.dds")
BLUR = [.75, 1.5, 3, 6, 12, 24]      # km; what lies between two blurs is up to about four times as wide
STEP, N, EDGE = 700., 600, 80        # m between points, points across, points left out at the border


def relief(name, H, R, n=160):
    H = cp.asarray(np.asarray(H, np.float32))
    h, w = H.shape
    rng = np.random.default_rng(5)
    s = (cp.arange(N) - N / 2 + .5) * STEP
    x, y = cp.meshgrid(s, -s)
    c = cp.hypot(x, y) / R
    k = cp.where(c > 0, cp.sin(c) / cp.maximum(c, 1e-9), 1) / R
    inner, band, slopes = slice(EDGE, -EDGE), np.zeros((n, len(BLUR))), []
    for i in range(n):
        la, lo = np.arcsin(rng.uniform(-.8, .8)), rng.uniform(-np.pi, np.pi)
        a = cp.cos(c)
        X = a * np.cos(la) * np.cos(lo) - x * k * np.sin(lo) - y * k * np.sin(la) * np.cos(lo)
        Y = a * np.cos(la) * np.sin(lo) + x * k * np.cos(lo) - y * k * np.sin(la) * np.sin(lo)
        Z = a * np.sin(la) + y * k * np.cos(la)
        at = cp.stack([(.5 - cp.arcsin(cp.clip(Z, -1, 1)) / np.pi) * h - .5, ((cp.arctan2(Y, X) / (2 * np.pi) + .5) * w - .5) % w])
        z = map_coordinates(H, at, order=1, mode="nearest")
        B = [z] + [gaussian_filter(z, e * 1e3 / STEP) for e in BLUR]
        band[i] = [float(cp.sqrt(((u - v)[inner, inner] ** 2).mean())) for u, v in zip(B, B[1:])]
        gy, gx = cp.gradient(z, STEP)
        slopes.append(cp.asnumpy(cp.degrees(cp.arctan(cp.hypot(gx, gy)))[inner, inner][::4, ::4]).ravel())
    s = np.concatenate(slopes)
    print(f"{name:11} rms m by width: " + "  ".join(f"<{e * 4:g} km {v:.0f}" for e, v in zip(BLUR, np.sqrt((band ** 2).mean(0))))
          + f" | slope: median {np.median(s):.1f} deg, over 15 {100 * (s > 15).mean():.0f} %, over 30 {100 * (s > 30).mean():.1f} %", flush=True)


def steps(H, k=60):
    """Longest run, out of k neighbours, of a jump far above its surroundings along one row or column."""
    H = np.asarray(H, float)
    h, w = H.shape
    out = []
    for axis in (1, 0):
        d = np.abs(np.diff(H, axis=axis))
        side = np.maximum(np.roll(d, 2, axis), np.roll(d, -2, axis))
        odd = ((d > 25) & (d > 3 * side)).astype(np.int32)
        c = np.cumsum(odd, 1 - axis)
        run = c[k:] - c[:-k] if axis == 1 else c[:, k:] - c[:, :-k]
        cut = h // 12 if axis == 1 else h // 6          # further from the equator 60 columns are so short that any crater rim fills them
        out.append(int(run[cut:-cut].max()))
    print(f"            straight steps: {out[0]} of {k} along a meridian, {out[1]} of {k} along a parallel (17-27 is chance)", flush=True)


if __name__ == "__main__":
    for f in sys.argv[1:]:
        if f == "ref":
            sys.path.insert(0, f"{ROOT}/tools")
            import renderBody
            relief("real Moon", np.memmap(LUNA, "<u2", mode="r", offset=128, shape=(8192, 16384)).astype(np.float32) * (19905.8 / 65535), 1737.4e3)
            relief("stock x2.5", np.load(f"{ROOT}/logs/stockMaps/Mun/map.npz")["height"], 500e3)
            relief("TPR", renderBody.current("Mun")[0], 500e3)
        else:
            H = np.load(f)["height"]
            relief(os.path.basename(f)[:-4], H, 500e3)
            steps(H)
