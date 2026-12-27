#!/usr/bin/env python3
"""Files the weather plugin reads -> GameData/MiniSystem/PluginData/Weather/ (or $OUT). Run ../prep.py first.
  tiles.bin   StockVolumetricClouds' cloud photographs (read from the game, so never in the repo), 1024 x 1024 x 9: value by rank as a normal distribution (-3..3 -> 0..255), height
  ground.bin  4096 x 2048 half floats: terrain's height (m), floor of the valley (lowest ground within some 10 km, smoothed)
  sim.bin     the simulation's input, 512 x 256"""
import os
import shutil
import sys

import cupy as cp
import cupyx.scipy.ndimage as nd
import numpy as np
from PIL import Image

ROOT = os.path.realpath(os.path.dirname(os.path.abspath(__file__)) + "/../../.."); GAME = os.environ.get("GAME", os.path.expanduser("~/KSP-Retooled/GameData")); OUT = os.environ.get("OUT", f"{ROOT}/GameData/MiniSystem/PluginData/Weather")
Image.MAX_IMAGE_PIXELS = None; N = 1024
P = f"{GAME}/StockVolumetricClouds/Clouds/Textures/PluginData/Kerbin/PainterTiles/"
# coverage, height (None: from the coverage), heights the tile spans. The first four are decks, the rest heaps. Sizes in metres: Weather.shader, SIZE
TILES = [("stratocumulusCoverage", "stratocumulusType", 0, .25), ("stratocumulus2Coverage", "stratocumulus2Type", 0, .25), ("stratocumulus3Coverage", "stratocumulus3Type", 0, .25), ("stratocumulusCells3Coverage", "stratocumulusCells3Type", 0, .25),
         ("cumulusField", None, .15, .35), ("cumulusLines", None, .15, .25), ("openCells", None, .2, .25), ("stratocumulusCellsCoverage", "stratocumulusCellsType", .1, .3), ("stratocumulusCells2Coverage", "stratocumulusCells2Type", .1, .3)]


def normal(rank):                                         # inverse of the normal distribution, good to .0005
    q = np.minimum(rank, 1 - rank).clip(1e-6); t = np.sqrt(-2 * np.log(q)); return np.sign(rank - .5) * (t - (2.515517 + .802853 * t + .010328 * t * t) / (1 + 1.432788 * t + .189269 * t * t + .001308 * t ** 3))


os.makedirs(OUT, exist_ok=True); out = np.empty((len(TILES), N, N, 2), np.uint8); rng = np.random.default_rng(1)
for n, (c, h, lo, hi) in enumerate(TILES):
    im = Image.open(P + c + ".png").convert("L"); a = np.asarray(im.resize((N, N), Image.BOX), np.float32) / 255; y = np.asarray(Image.open(P + h + ".png").convert("L").resize((N, N), Image.BOX), np.float32) / 255 if h else a
    order = np.argsort((a + rng.random(a.shape) * 1e-3).ravel()); rank = np.empty(N * N, np.float32); rank[order] = (np.arange(N * N) + .5) / (N * N)
    out[n, ..., 0] = np.round((normal(rank).reshape(N, N) / 6 + .5).clip(0, 1) * 255); out[n, ..., 1] = np.round((lo + (hi - lo) * y).clip(0, 1) * 255); print(c, a.mean().round(2))
out.tofile(f"{OUT}/tiles.bin")
z = np.memmap(f"{ROOT}/data/kerbin/height16k.r16", "<u2", "r").reshape(8192, 16384); g = cp.asarray(z[::1, ::1].reshape(2048, 4, 4096, 4).astype(np.float32).mean((1, 3)) * .17 - 5000); g = cp.maximum(g, 0)
low = nd.gaussian_filter(nd.minimum_filter(g, (9, 9), mode=("nearest", "wrap")), 3, mode=("nearest", "wrap")); print("ground", float(g.max()), "floor", float(low.max()))
np.stack([cp.asnumpy(g), cp.asnumpy(low)], -1).astype(np.float16).tofile(f"{OUT}/ground.bin"); shutil.copyfile(f"{ROOT}/logs/weather/in_512.bin", f"{OUT}/sim.bin")
