#!/usr/bin/env python3
"""Is the planet's height map (whole.py) in order? Reads the saved file itself, data/kerbin/height16k.r16.  .venv/bin/python tools/kerbin/checkWhole.py    exit 0 = all kept"""
import os
import sys

import cupy as cp
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import planet as P
import region as K
import whole as W

H, fails = np.memmap(f"{K.ROOT}/data/kerbin/height16k.r16", "<u2", "r", shape=(W.GH, W.GW)), []
z = lambda a, b, s=1: cp.asarray(np.asarray(H[a:b:s, ::s]), cp.float32) * W.SCALE - W.DEEP


def row(what, ok, text):
    print(f"{'ok  ' if ok else 'FAIL'} {what}: {text}")
    if not ok:
        fails.append(what)


# 4096 x 2048 is enough for the wide questions
h = cp.concatenate([cp.asarray(np.asarray(H[a:a + 512]), cp.float32).reshape(128, 4, 4096, 4).mean((1, 3)) for a in range(0, W.GH, 512)]) * W.SCALE - W.DEEP
mid = z(2, W.GH, 4)
area = cp.asarray(np.cos(W.rows(2048)))[:, None] * cp.ones((1, 4096), cp.float32); share = lambda m, of=None: float((area * m).sum() / (area if of is None else area * of).sum())
s = cp.asarray(K.turned(np.load(f"{K.ROOT}/logs/stockMaps/Kerbin/map.npz")["height"])[1::2, 1::2] > 0)
b = np.load(f"{K.ROOT}/data/kerbin/biomes.npz"); idx, names = cp.asarray(b["index"]), [str(n) for n in b["names"]]; is_ = lambda n: idx == names.index(n)
ice = sum(is_(n) for n in names if "Ice" in n) > 0; L = (mid > 0) & ~ice
row("Kerbin's shape", share(((mid > 0) == s) | ice) > .97, f"{share(((mid > 0) == s) | ice):.1%} of the globe agrees with stock on land or sea")
row("whole range used, nothing cut off", int(np.max(H[::7, ::7])) < 65535 and int(np.min(H[::7, ::7])) > 0, f"{float(mid.min()):.0f} to {max(float(z(a, a + 1024).max()) for a in range(0, W.GH, 1024)):.0f} m")
q = {n: [float(v) for v in cp.percentile(h[is_(n) & (h > 0)], cp.asarray([50, 90, 99]))] for n in ("Grasslands", "Highlands", "Mountains", "Deserts", "Badlands", "Tundra")}
row("heights follow the biomes", q["Mountains"][0] > q["Highlands"][0] > q["Grasslands"][0], "median, 90 %, 99 % m: " + "  ".join(f"{n} {a:.0f} {c:.0f} {d:.0f}" for n, (a, c, d) in q.items()))
hi = (h > 3000) & L; row("high ground is mountain biome", share(is_("Mountains") & hi, hi) > .6, f"{share(is_('Mountains') & hi, hi):.0%} of the land above 3 km, {share((is_('Mountains') | is_('Highlands')) & hi, hi):.0%} with highlands")
o = P.ours(); wide = lambda a, m: P.blur(a * m, 14) / P.blur(m, 14).clip(.05); g = h.reshape(1024, 2, 2048, 2).mean((1, 3)); m = ((g > 0) & ~ice[::2, ::2]).astype(cp.float32); k = m > 0
row("the land all rules were made on", float(cp.corrcoef(wide(g, m)[k], wide(o, m)[k])[0, 1]) > .9, f"agreement {float(cp.corrcoef(wide(g, m)[k], wide(o, m)[k])[0, 1]):.2f}, height ratio {float(cp.median(wide(g, m)[k] / wide(o, m)[k].clip(20))):.2f}")
# rivers: every point of a great river's middle that should hold water is under water
r = np.load(f"{K.BASE}/rivers.npz"); p = r["points"]; p = p[(p[:, 4] <= 0) & (np.abs(p[:, 0]) < 72)]; j, i = ((90 - p[:, 0]) / 180 * W.GH).astype(int), ((p[:, 1] + 180) / 360 * W.GW).astype(int) % W.GW
under = np.min([H[np.clip(j + a, 0, W.GH - 1), (i + c) % W.GW] for a in (-1, 0, 1) for c in (-1, 0, 1)], 0) * W.SCALE - W.DEEP < 0; row("rivers hold their water", under.mean() > .97, f"{under.mean():.1%} of their middle line")
# seams: the coast squares were blended between 300 and 440 km from their middles. Is the ground there any different?
rough = cp.abs(mid - K.soft(mid, 2)); T = [np.radians(t) for t in W.places()]; la, lo = cp.meshgrid(cp.asarray(W.rows(2048)), (cp.arange(4096, dtype=cp.float32) + .5) / 4096 * 2 * np.pi - np.pi, indexing="ij"); best = cp.zeros(la.shape, cp.float32) - 1
for a, c in T:
    best = cp.maximum(best, np.sin(a) * cp.sin(la) + np.cos(a) * cp.cos(la) * cp.cos(lo - c))
d = cp.arccos(best.clip(-1, 1)) * 1500; near = K.soft((mid > 0).astype(cp.float32), 6); shore = (near > .2) & (near < .8) & L; A, B = float(cp.median(rough[shore & (d < 220)])), float(cp.median(rough[shore & (d > 300)]))
row("no seams along the coasts", .8 < B / A < 1.25, f"small relief near the shore {A:.0f} m in the squares' middles, {B:.0f} m where they were laid together")
edge = float(cp.abs(mid[:, 0] - mid[:, -1])[300:1750].mean() / cp.abs(cp.diff(mid[:, :200], axis=1))[300:1750].mean()); row("no seam at longitude 180", edge < 1.6, f"step there {edge:.2f} times the usual one between neighbours")
a, c = np.radians(K.HOME); y0, x0 = (.5 - a / np.pi) * W.GH, (c / (2 * np.pi) + .5) * W.GW; e = 14; sq = np.asarray(H[int(y0) - e:int(y0) + e, int(x0) - e:int(x0) + e]) * W.SCALE - W.DEEP; yy, xx = np.mgrid[-e:e, -e:e] * .575; pad = sq[np.hypot(xx, yy) < 2.4]
row("space center", 58 < pad.min() and pad.max() < 68, f"level at {pad.min():.0f} to {pad.max():.0f} m within 2.4 km")
east = np.asarray(H[int(y0), int(x0):int(x0) + 60]) * W.SCALE - W.DEEP; row("sea to its east", (east <= 0).any() and east[:int(np.argmax(east <= 0))].max() < 80, f"{np.argmax(east <= 0) * .575:.1f} km away, nothing over {east[:int(np.argmax(east <= 0))].max():.0f} m before it")
k, _n = K.label(cp.asarray(np.asarray(H) * W.SCALE < W.DEEP)); tiny = cp.bincount(k.ravel())[1:]; few = int((tiny < 10).sum()); del k
row("no puddles", few < 200, f"{few} ponds under 3 km2 on the whole planet")
sys.exit(bool(fails))
