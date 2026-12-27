#!/usr/bin/env python3
"""Mist in the valleys, 576 m a pixel, over one morning.

  mist.py RUN.bin W START_DAY OUT.png [lat lon]      RUN: hourly frames from START_DAY on. Without a place: hills with the thickest mist"""
import sys

import numpy as np
from PIL import Image, ImageDraw

import draw
from closeup_tools import FULL, SIZE, nd, step

run, w, start, out = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
F = draw.frames(run, w); Z = np.memmap(f"{draw.ROOT}/data/kerbin/height16k.r16", "<u2", "r").reshape(8192, FULL); k = FULL // w; DEEP = 260.       # m of mist in a valley at most
hour = lambda n, lon: ((lon + 180) / 360 + (start * 86400 + 900 + n * 3600) / 32324.138) % 1 * 9
zs = Z[::8, ::8].astype(np.float32).reshape(w // 2, 2048 // w, w, 2048 // w).mean((1, 3)) * .17 - 5000
if len(sys.argv) > 6:
    la, lo = float(sys.argv[5]), float(sys.argv[6]); j, i = int((90 - la) / 180 * 8192), int((lo + 180) / 360 * FULL)
else:
    rough = nd.gaussian_filter(np.abs(zs - nd.gaussian_filter(zs, 3)), 4); land = (zs > 30).astype(np.float32); s = nd.gaussian_filter(F[:48, 7].max(0).astype(np.float32) * land, 5) * np.clip(rough / 80, 0, 1) * (nd.gaussian_filter(land, 6) > .9)
    s[:, :20] = s[:, -20:] = 0; s[:w // 12] = s[-w // 12:] = 0; j, i = np.array(np.unravel_index(np.argmax(s), s.shape)) * k; lo = i / FULL * 360 - 180
j0, i0 = int(np.clip(j - SIZE // 2, 0, 8192 - SIZE)), int(np.clip(i - SIZE // 2, 0, FULL - SIZE)); z = np.maximum(Z[j0:j0 + SIZE, i0:i0 + SIZE].astype(np.float32) * .17 - 5000, 0)
yy, xx = np.mgrid[0:SIZE, 0:SIZE]; at = [(yy + j0 + .5) / k - .5, (xx + i0 + .5) / k - .5]
floor = nd.gaussian_filter(nd.minimum_filter(z, 17), 7); above = z - floor                                      # height over the valley's floor: one fixed map
h = np.clip(z / 3500, 0, 1)[..., None]; col = np.array([.2, .33, .13]) * (1 - h) + np.array([.5, .46, .4]) * h; col = np.where((z <= 0)[..., None], np.array([.05, .13, .25]), col); dy, dx = np.gradient(z, 576.)
cell = [float(F[n, 7, max(j // k - 4, 0):j // k + 5, max(i // k - 4, 0):i // k + 5].mean()) for n in range(len(F))]
first = max(range(len(F) - 6), key=lambda n: cell[n + 2] - 1e3 * (abs(hour(n + 2, lo) - 2.6) > .55)); tiles = []      # the mistiest sunrise there
for n in (first, first + 2, first + 3, first + 5):
    m = nd.map_coordinates(F[n, 7].astype(np.float32) / 255, at, order=1, mode="nearest"); t = hour(n, lo); a = (t / 9 - .25) * 2 * np.pi; sun = np.clip(np.sin(a) * 2.2 + .62, .36, 1)
    fog = step(DEEP * np.clip(m * 1.5, 0, 1) - above, -25, 70) * np.clip(m * 4, 0, 1); lit = np.clip(1 + (dx * np.cos(a) * -1 - dy * .3) * -2.6 * (sun > .4), .3, 1.8); g = col * lit[..., None]
    img = (g + (np.array([.93, .94, .96]) - g) * (fog * .92)[..., None]) * sun * (np.array([1., .9, .78]) if 2 < t < 3.6 else np.array([.7, .85, 1.15]) if t < 2 else 1)
    p = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8)); ImageDraw.Draw(p).text((18, 14), ["night", "sunrise", "an hour later", "late morning"][len(tiles)] + f"  ({t:.1f} of 9 h)", fill="white", font=draw.font(30), stroke_width=2, stroke_fill="black"); tiles.append(np.asarray(p)); print(f"hour {t:.1f}: mist over {(fog > .4).mean():.0%}, cells' mean {m.mean():.2f}")
Image.fromarray(np.concatenate([np.concatenate(tiles[:2], 1), np.concatenate(tiles[2:], 1)])).save(out); print(f"lat {90 - (j0 + SIZE / 2) / 8192 * 180:.1f} lon {(i0 + SIZE / 2) / FULL * 360 - 180:.1f}, {z.min():.0f} to {z.max():.0f} m")
