#!/usr/bin/env python3
"""Does the space center region keep what it must keep? Run after region.py.  .venv/bin/python tools/kerbin/check.py
Space center on dry, level ground by the sea; stock's coast and biomes kept; relief by width against the live game over the same land and the real Earth (tools/earthCheck.py ref)."""
import os
import sys

import cupy as cp
import numpy as np
from cupyx.scipy.ndimage import distance_transform_edt, gaussian_filter, label

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import earthCheck
import region as K

r = {k: cp.asarray(v) for k, v in np.load(f"{K.OUT}/region.npz").items()}
x, y = K.axes()
h, base = r["h"], cp.hypot(x, y)
fails = []


def row(what, ok, text):
    print(f"{'ok  ' if ok else 'FAIL'} {what}: {text}")
    if not ok:
        fails.append(what)


pad = h[base < 5]
row("space center", float(pad.min()) > 0 or float((pad > 0).mean()) > .9, f"ground at the middle {float(h[base < .6].mean()):.0f} m, within 3 km {float(h[base < 3].min()):.0f} to {float(h[base < 3].max()):.0f} m")
east = h[int(cp.argmin(cp.abs(y[:, 0]))), :]
sea = float(x[0][(east <= 0) & (x[0] > 0)].min())
row("sea to the east", 2.5 < sea < 8, f"{sea:.1f} km away")
I = slice(140, -140)
land = K.stock(K.turned(np.load(f"{K.ROOT}/logs/stockMaps/Kerbin/map.npz")["height"]), x, y) > 0
both = float(((land == (h > 0))[I, I]).mean())
edge = distance_transform_edt(~land) + distance_transform_edt(land)
off = edge[(cp.abs(r["coast"]) < .6) & (base > 25) & (r["bank"] < .05) & (r["stream"] > 4)] * K.DX / 1e3     # the sea's shore, not river banks
row("stock's coast", both > .96, f"{both:.1%} of the map agrees on land or sea; new shore on average {float(off.mean()):.1f} km from stock's, 95 % within {float(cp.percentile(off, 95)):.1f} km")
b = np.load(f"{K.ROOT}/data/kerbin/biomes.npz")
mine, s = cp.argmax(r["w"], 0), cp.full(h.shape, -1)
for i, n in enumerate(b["names"]):
    if str(n) in K.BIOME:
        s = cp.where(K.stock((b["index"] == i).astype(np.float32), x, y) > .5, K.BIOME[str(n)], s)
k = (h > 0) & (s >= 0) & (s != K.S)
same = float((mine == s)[I, I][k[I, I]].mean())
row("stock's biomes", same > .85, f"{same:.1%} of the land outside stock's shore strip keeps its biome")
high = h > 2500
mount = float((mine == K.M)[high].mean())
row("high ground is mountain biome", mount > .8, f"{mount:.0%} of the land above 2.5 km")
def specks(m, n):
    k = label(m)[0]; size = cp.bincount(k.ravel()); rim = cp.unique(cp.concatenate([k[:4].ravel(), k[-4:].ravel(), k[:, :4].ravel(), k[:, -4:].ravel()]))      # what the square's border cuts is no speck
    size[rim] = 1 << 30; size[0] = 1 << 30
    return int((size < n).sum())


small = [specks(m, n) for m, n in ((r["coast"] <= 0, 10), (r["coast"] > 0, 2))]
print("     specks in this cut-out:", f"{small[0]} ponds under 3 km2, {small[1]} islets under 0.7 km2", "(cutting chops narrow inlets; the planet itself: checkWhole.py)")
import view
fine = view.World().patch(-3000, -3000, 600, 20., "check").get()         # the finished ground, 12 km square from 3 km west and south
xx, yy = np.meshgrid((np.arange(600) + .5) * .02 - 3, (np.arange(600) + .5) * .02 - 3)
pad, out = fine[np.hypot(xx, yy) < 2.2], fine[(abs(yy) < 1) & (xx > 0)]
row("space center in the finished ground", 50 < pad.min() and pad.max() < 80 and out.max() < 80, f"{pad.min():.0f} to {pad.max():.0f} m within 2.2 km; highest between it and the sea to the east {out.max():.0f} m")
mid = (r["bank"] > .9) & (r["stream"] < .25)
row("rivers unbroken", float((h[mid] < 0).mean()) > .98, f"{float((h[mid] < 0).mean()):.1%} of their middle line is water")
flat = int(((h == 0) & (r["coast"] > 0)).sum())
row("no ground at exactly sea level", flat == 0, f"{flat} pixels")
live = K.stock(K.turned(earthCheck.live()), x, y)
print("\nrelief rms m over land in this region, by width:")
for name, z in (("live game", live), ("new", h)):
    K.rough(z, K.DX, name)
gy, gx = cp.gradient(cp.maximum(h, 0), K.DX)
sl = cp.degrees(cp.arctan(cp.hypot(gx, gy)))
for i, n in ((K.G, "Grasslands"), (K.H, "Highlands"), (K.M, "Mountains"), (K.D, "Deserts")):
    k = (r["w"][i] > .6) & (h > 0)
    z = cp.maximum(h, 0)
    print(f"{n:11} slope over 1.2 km: median {float(cp.median(sl[k])):.1f} deg, under 5 deg {float((sl[k] < 5).mean()):.0%}, highest {float(z[k].max()):.0f} m, relief <12 km {float(cp.sqrt(((z - gaussian_filter(z, 3e3 / K.DX))[k] ** 2).mean())):.0f} m")
z = np.load(f"{K.BASE}/planet.npz")                                       # is the coast in the ground the coast of the rules? Count where each kind leaves its mark
at = cp.abs(r["coast"]) < .5
w = K.rules()
tot = sum(w.values())
for name, mark, what in (("cliffs", r["cliff"] > 25, "a wall at the water"), ("coves", r["cliff"] > 25, "a wall on headlands"), ("drowned", r["cliff"] > 25, "a wall (should be rare)")):
    if name in w:
        here = at & (w[name] / tot > .9)
        print(f"{name:8} {float((mark & here).sum() / cp.maximum(here.sum(), 1)):.0%} of its shore has {what}")
sys.exit(bool(fails))
