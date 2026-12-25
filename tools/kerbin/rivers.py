#!/usr/bin/env python3
"""One river network for the whole of Kerbin. Rain (climate.py) runs off, rivers wear their valleys into rising land until a natural branching network stands; stock's own rivers stay where they are. The large ones are
traced as smooth curves that wind and, on flat ground, meander. Coast rules (sand, deltas) and the ground (region.py) use these same curves.

  .venv/bin/python tools/kerbin/rivers.py          -> logs/procKerbin/rivers.npz and rivers.png (after climate.py, before planet.py)
  .venv/bin/python tools/kerbin/rivers.py earth    the sediment formula against 18 real rivers
rivers.npz: height (OUR land: planet.ours()), up, hard, water, basin, mud on the 2048 x 1024 grid; points: lat, lon, water (km3 a year x 1000), basin km2, bed height m (0 = holds water at sea level), half width km, stock (1) or ours; first: where each reach starts;
into: the reach it joins, -1 for the sea. Points run downstream."""
import os
import subprocess
import sys

import cupy as cp
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import planet as P
import region as K
from air import warmth

W, H, R = P.W, P.H, P.R
LEAST = 4e3                              # km2 x m a year (4 km3): the smallest river traced here; lesser ones form in region.py
SINK, HOLDS = 34., (8e3, 22e3)           # great rivers are cut down to the sea as far up as they would run lower than SINK m; smaller ones less, under the first of HOLDS (water) not at all
SHRINK = .33                             # stock's heights down to those of our mountains


def mud(water, basin, relief, warm):
    """Sediment a river carries to the sea, million tons a year (Syvitski and Milliman's BQART, without the terms for rock, ice and dams). water km3 a year, basin km2, relief km, warm C."""
    return .0006 * np.maximum(water, 0) ** .31 * np.sqrt(basin) * relief * np.maximum(warm, 2)


# water km3 a year, basin 1000 km2, highest ground km, mean C, sediment Mt a year before dams: from memory of the usual tables, rounded
REAL = """Amazon 6300 6100 5.5 25 1200;Congo 1300 3700 3.5 24 43;Orinoco 1100 1000 4.5 25 150;Ganges 490 980 7.0 21 520;Brahmaputra 510 610 7.0 14 540;Yangtze 900 1800 6.0 14 470;Yellow 49 750 5.0 9 1100;Mississippi 490 3300 3.7 12 400
Nile 83 2900 4.0 25 120;Niger 190 2200 1.5 28 40;Indus 240 970 7.0 17 250;Mekong 470 800 5.0 21 150;Danube 210 820 3.5 10 67;Rhine 74 220 3.5 9 3.4;Po 46 74 4.5 11 13;Magdalena 230 240 5.0 24 220;Colorado 20 640 3.7 12 120;Eel 7.4 8 2.0 12 14"""


def stock_rivers():
    """Long narrow water of stock's map, at sea level, as a mask on our grid; with its strength of claim: only what is longer than 100 km."""
    b = np.load(f"{K.ROOT}/logs/stockMaps/Kerbin/biomes.npz")
    h = K.turned(np.load(f"{K.ROOT}/logs/stockMaps/Kerbin/map.npz")["height"]).reshape(2048, 2, 4096, 2).mean((1, 3))
    wet = cp.asarray((h <= 0) | (b["index"] == [str(s) for s in b["names"]].index("Water")))
    px, la = np.pi * R / 2048, np.radians(90 - (np.arange(2048) + .5) / 2048 * 180)
    thin = wet & ~(K.distance_transform_edt(~(K.distance_transform_edt(wet) * px > 10)) * px < 13)
    thin[cp.abs(cp.asarray(np.degrees(la))) > 65] = False
    k = cp.asnumpy(K.label(thin, cp.ones((3, 3)))[0])
    area = np.bincount(k.ravel(), np.broadcast_to(np.cos(la)[:, None] * px * px, k.shape).ravel())
    out = np.zeros(k.shape, bool)
    for i in np.nonzero(area > 250)[0][1:]:
        y, x = np.nonzero(k == i)
        L = np.hypot(np.ptp(y) * px, np.ptp(x) * px * np.cos(la[y].mean()))
        if L > 100 and area[i] / L < 14:
            out |= k == i
    return cp.asarray(out.reshape(H, 2, W, 2).any((1, 3))), out


def carve(h, up, run, hard, sea):
    exe = f"{P.OUT}/rivers"
    if not os.path.exists(exe) or os.path.getmtime(exe) < os.path.getmtime(f"{P.HERE}/rivers.cpp"):
        subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "-std=c++17", "-o", exe, f"{P.HERE}/rivers.cpp"], check=True)
    d = f"{P.OUT}/tmp/rivers"; os.makedirs(d, exist_ok=True)
    for k, steps in ((2, 260), (1, 70)):
        n, m = H // k, W // k
        mean = lambda a: cp.asarray(a, cp.float32).reshape(n, k, m, k).mean((1, 3))
        z = mean(h) if k == 2 else K.zoom(low, 2, order=1, mode="nearest", grid_mode=True)
        for name, a in dict(h=z, up=mean(up), run=mean(run), hard=mean(hard), sea=mean(sea)).items():
            cp.asnumpy(a).astype("<f4").tofile(f"{d}/{name}.f32")
        subprocess.run([exe, str(m), str(n), str(R * 1e3), str(steps), d], check=True)
        low = cp.asarray(np.fromfile(f"{d}/h.f32", "<f4").reshape(n, m))
    f = lambda k, t="<f4": np.fromfile(f"{d}/{k}", t).reshape(H, W)
    return cp.asnumpy(low), f("water.f32"), f("basin.f32"), f("top.f32"), f("to.i32", "<i4"), f("eff.f32")


def noise3(p, km, seed):
    """The same kind of field at points p (unit vectors), three independent values each: sums of random waves, exact at any scale."""
    g = np.random.default_rng(seed)
    d = g.normal(size=(3, 28, 3)); d /= np.linalg.norm(d, axis=-1, keepdims=True)
    k = 2 * np.pi * R / km * g.uniform(.6, 1.5, (3, 28, 1))
    ph = g.uniform(0, 2 * np.pi, (3, 28))
    return np.stack([np.sin(p @ (d[i] * k[i]).T + ph[i]).sum(1) for i in range(3)], 1) * (2 / 28) ** .5


def trace(z, water, basin, to, sea, claim):
    """Reaches of all rivers over LEAST as lists of cells, each from its head or a junction down to the next junction or the sea."""
    big = ((water >= LEAST) | claim & (basin > 60)) & ~sea
    for c in np.nonzero((big & claim).ravel())[0]:                       # and all the way down from stock's
        while c >= 0 and not sea.ravel()[c]:
            big.ravel()[c] = True; c = to.ravel()[c]
    down = to.ravel()
    for again in range(8):
        ids = np.nonzero(big.ravel())[0]
        feeders = np.bincount(down[ids][down[ids] >= 0], minlength=W * H)
        start = [c for c in ids if feeders[c] != 1]                      # heads and junctions
        index, reaches, spikes = {}, [], []
        for c in start:
            path = [c]
            while True:
                d = down[path[-1]]
                if d < 0:
                    break
                path.append(d)
                if sea.ravel()[d] or feeders[d] != 1:
                    break
            index[c] = len(reaches); reaches.append(path)
            if feeders[c] == 0 and len(path) < 9 and water.ravel()[path[-2]] < LEAST and not sea.ravel()[path[-1]]:
                spikes.append(path)                                      # side twigs of stock's wide channel, not rivers
        best = {}                                                        # but the main branch into every junction stays
        for p in reaches:
            if basin.ravel()[p[-2]] > best.get(p[-1], (0, 0))[0]:
                best[p[-1]] = (basin.ravel()[p[-2]], p[0])
        spikes = [p for p in spikes if best[p[-1]][1] != p[0]]
        if not spikes:
            break
        big.ravel()[[c for p in spikes for c in p[:-1]]] = False
    into = [index.get(p[-1], -1) for p in reaches]
    return reaches, into


def curve(p, stock, flat, lead, tail, seed):
    """A reach as a natural line. p: unit vectors of its cells; stock, flat: 0..1 per point. lead, tail: whether its ends must stay put (junctions). Returns points every 0.4 km and where each lies along p."""
    def resample(q, step):
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(q[:, :3], axis=0), axis=1) * R)])
        n = max(int(s[-1] / step) + 1, 3)
        t = np.linspace(0, s[-1], n)
        q = np.stack([np.interp(t, s, q[:, i]) for i in range(q.shape[1])], 1)
        q[:, :3] /= np.linalg.norm(q[:, :3], axis=1, keepdims=True)
        return q
    q = np.concatenate([p, np.arange(len(p))[:, None].astype(float), stock[:, None], flat[:, None]], 1)
    q = resample(q, 1.5)
    for _ in range(26):                                                  # away with the grid's corners
        q[1:-1, :3] = .25 * q[:-2, :3] + .5 * q[1:-1, :3] + .25 * q[2:, :3]
    return resample(q, .4)


def bend(q, seed):
    """Winding: every point moves with fields that depend on its place only, so junctions stay joined; then meanders where the ground is flat."""
    x, own = q[:, :3], 1 - .55 * q[:, 4:5]
    move = sum(a * noise3(x, km, s) for km, a, s in ((95, 5.5, 1), (42, 2.6, 2), (19, 1.0, 3), (8, .3, 4))) * own
    y = x + (move - (move * x).sum(1, keepdims=True) * x) / R
    return y / np.linalg.norm(y, axis=1, keepdims=True)


def meander(y, wide, flat, seed):
    """Loops as real rivers make them: about 11 river widths long, up to a third as deep, leaning downstream; none at the ends."""
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(y, axis=0), axis=1) * R)])
    if s[-1] < 6:
        return y
    g = np.random.default_rng(seed)
    lam = np.clip(11 * 2 * wide, 7, 19)
    slow = np.interp(s, np.arange(0, s[-1] + 30, 15), g.normal(size=len(np.arange(0, s[-1] + 30, 15))))
    ph = np.cumsum(np.gradient(s) * 2 * np.pi / lam * (1 + .22 * slow)) + g.uniform(0, 6.28)
    amp = lam * .25 * flat * np.clip(.65 + .45 * np.interp(s, np.arange(0, s[-1] + 50, 25), g.normal(size=len(np.arange(0, s[-1] + 50, 25)))), .08, 1.15)
    amp *= np.clip(np.minimum(s, s[-1] - s) / 7, 0, 1) ** 1.5
    t = np.gradient(y, axis=0); k = 9                                    # direction of the smooth line
    t = np.stack([np.convolve(np.pad(t[:, i], k, mode="edge"), np.ones(2 * k + 1) / (2 * k + 1), "valid") for i in range(3)], 1)
    t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-12)
    n = np.cross(y, t)
    out = y + ((amp * np.sin(ph))[:, None] * n - (.42 * amp * np.sin(2 * ph))[:, None] * t) / R
    return out / np.linalg.norm(out, axis=1, keepdims=True)


def unring(y, wide):
    """Cut every loop whose neck is narrower than about two river widths: real rivers break through there. Returns the indices that stay."""
    keep, i, n = [0], 0, len(y)
    while i < n - 1:
        far = np.nonzero(np.linalg.norm(y[i + 12:] - y[i], axis=1) * R < 2.6 * wide[i] + .35)[0] if i + 12 < n else []
        i = i + 12 + far[-1] if len(far) else i + 1
        keep.append(i)
    return np.array(keep)


def untangle(out, into):
    """Where a reach runs into the river it joins before its own end, it ends there; returns how many did."""
    n = 0
    v = lambda o: np.column_stack([np.cos(np.radians(o[:, 0])) * np.cos(np.radians(o[:, 1])), np.cos(np.radians(o[:, 0])) * np.sin(np.radians(o[:, 1])), np.sin(np.radians(o[:, 0]))])
    for i, j in enumerate(into):
        others = [j] + [k for k in np.nonzero(into == j)[0] if k != i and len(out[k]) > len(out[i])] if j >= 0 else []
        for k in others:                                                 # the river below, and a longer one that joins at the same place
            a, b = v(out[i]), v(out[k])
            lim = (2.0 * out[i][:, 5] + .3) / R
            d = np.concatenate([np.linalg.norm(b[None] - a[s:s + 300, None], axis=2).min(1) for s in range(0, len(a), 300)])
            hit = np.nonzero((d < lim) & (np.arange(len(a)) < len(a) - 8))[0]
            if len(hit) and hit[0] > 3:
                h = hit[0]; q = np.linalg.norm(b - a[h], axis=1).argmin()
                end = out[i][h:h + 1].copy(); end[0, :2] = out[k][q, :2]
                out[i] = np.concatenate([out[i][:h + 1], end]); n += 1
    return n


def main():
    P.R = R
    high, part = P.load()
    h = high.reshape(H, 4, W, 4).mean((1, 3))
    land = part["Water"] < .5
    small, _ = P.bodies(land); land &= small > 300
    small, _ = P.bodies(~land); land |= small < 300
    claim, thin = stock_rivers(); land |= claim                         # stock's rivers are rivers, not arms of the sea
    sea = ~land
    c = np.load(f"{P.OUT}/climate.npz")
    rain = cp.asarray(np.repeat(np.repeat(c["rain"], 2, 0), 2, 1))
    z0 = cp.maximum(h, 0) * SHRINK                                       # stock's land only as the starting point, so that its great divides stay where they are
    need = 58.93 * cp.asarray(np.clip(warmth(P.lat[:, None], cp.asnumpy(P.ours())), 1, 30), cp.float32)
    ice = sum(part[k] for k in ("Ice Caps", "Northern Ice Shelf", "Southern Ice Shelf")) > .4
    solid, sea = sea, sea | ice                                          # rivers end at the ice
    run = rain * cp.exp(-need / cp.maximum(rain, 1)) / 1000 * ~ice                                  # m a year left after evaporation (Budyko)
    CUT = dict(Grasslands=.125, Highlands=.185, Mountains=.60, Deserts=.07, Badlands=.16, Tundra=.05, Shores=.10)
    up = P.blur(sum(part[k] * v for k, v in CUT.items()), 7) * cp.clip(1 + .5 * P.field(60, 5, 2), .35, 2)
    hard = cp.exp(.55 * P.field(70, 6, 3))
    start = P.blur(z0 * land, 10) + 90 * P.field(150, 7, 5) + 160
    la, lo = np.meshgrid(P.lat, P.lon, indexing="ij")                    # no river through the space center: a low swell of hard rock turns them aside
    home = cp.asarray(np.arccos(np.clip(np.sin(np.radians(la)) * np.sin(np.radians(K.LAT)) + np.cos(np.radians(la)) * np.cos(np.radians(K.LAT)) * np.cos(np.radians(lo - K.LON)), -1, 1)) * R, cp.float32)
    hill = cp.exp(-(home / 15) ** 2)
    hard = hard * (1 - .9 * hill); up = up + .30 * hill * land; start = start + 200 * hill
    up, hard, start = cp.where(claim, 0, up), cp.where(claim, 30, hard), cp.where(claim, 1, start)    # stock's rivers: already down at the sea, so the water finds them
    z, water, basin, top, to, eff = carve(cp.where(sea, 0, cp.maximum(start, 2)), up * ~sea, run * ~sea, hard, sea)
    f = z * P.GAIN                                                         # real mountains: what the wide ranges pile up above 2.4 km counts less and less, 6 to 7 km at most. Water still runs the same way
    z = np.where(f > 2400, 2400 + (f - 2400) / (1 + np.maximum(f - 2400, 0) / 5200), f) / P.GAIN
    calm = np.exp(-(cp.asnumpy(home) / 21) ** 2); z = np.where(z > 0, z * (1 - calm) + 64 / P.GAIN * calm, z)      # the swell was only there to turn the rivers
    sea_, claim_ = cp.asnumpy(sea), cp.asnumpy(claim)
    warm = np.maximum(warmth(P.lat[:, None], .35 * top), 2)
    load = np.where(water > 0, mud(water / 1e3, basin, top / 1e3, warm), 0) * cp.asnumpy(solid)
    reaches, into = trace(z, water, basin, to, sea_, claim_)
    # curves: smooth, bend with the place, then meander where flat
    unit = cp.asnumpy(P.vec(cp.asarray(la, cp.float32), cp.asarray(lo, cp.float32))).reshape(-1, 3).astype(float)
    cut = cp.asnumpy(P.blur(up, 6)); ends, out, first = {}, [None] * len(reaches), [0]
    order, level = [], {i: None for i in range(len(reaches))}

    def depth(i):
        while level[i] is None:
            level[i] = 0 if into[i] < 0 else 1 + depth(into[i])
        return level[i]
    sys.setrecursionlimit(10000)
    for i in sorted(range(len(reaches)), key=depth):                     # from the sea upwards, so that a river's bed starts where the one below it stands
        c = np.array(reaches[i]); q = curve(unit[c], claim_.ravel()[c].astype(float), np.zeros(len(c)), True, True, i)
        at = lambda a: np.interp(q[:, 3], np.arange(len(c)), a)
        k = c.copy()
        if sea_.ravel()[c[-1]] or len(c) > 1:
            k[-1] = c[-2] if len(c) > 1 else c[-1]                       # at a junction the other river's water is already in: take this one's own
        Q, A, E_, own = at(water.ravel()[k]), at(basin.ravel()[k]), at(eff.ravel()[k]), at(claim_.ravel()[k].astype(float))
        ds = np.linalg.norm(np.diff(q[:, :3], axis=0), axis=1) * R * 1e3 * 1.35                      # bends make it longer
        slope = at(np.clip(cut.ravel()[k], .02, .5)) / np.maximum(E_, 1) ** .58 * (own < .5)
        base = ends.get(into[i], (0., 0))[0] if into[i] >= 0 else 0.
        bed = base + np.concatenate([np.cumsum((slope[:-1] * ds)[::-1])[::-1], [0]])
        ends[i] = (bed[0], 0)
        wide = np.clip(.42 + .55 * np.sqrt(Q / 2.5e5), .42, 1.1)         # half width, km: a little over real, or the map's pixels lose it
        y = bend(q, i)
        flat = np.clip((.0022 - slope) / .0014, 0, 1) * (1 - .1 * own)
        y = meander(y, wide, flat, i)
        level_ = np.maximum(bed - np.maximum(SINK * np.clip((Q - HOLDS[0]) / (HOLDS[1] - HOLDS[0]), 0, 1), .01), 0) * (1 - (own > .5))
        run_ = np.concatenate([[0], np.cumsum(ds)]) / 1e3; dry = np.nonzero(level_ > 0)[0]
        head = run_[dry[-1]] if len(dry) else (0. if not np.any(np.array(into) == i) else -99.)
        wide = wide * np.clip(.45 + .55 * (run_ - head) / 16, .45, 1)    # where its water begins a river is narrow
        out[i] = np.column_stack([np.degrees(np.arcsin(np.clip(y[:, 2], -1, 1))), np.degrees(np.arctan2(y[:, 1], y[:, 0])), Q, A, level_, wide, own])
        o = out[i]; x = np.column_stack([np.cos(np.radians(o[:, 0])) * np.cos(np.radians(o[:, 1])), np.cos(np.radians(o[:, 0])) * np.sin(np.radians(o[:, 1])), np.sin(np.radians(o[:, 0]))])
        out[i] = o[unring(x, o[:, 5])]
    print("reaches that ran into their river early:", untangle(out, np.array(into)), "then", untangle(out, np.array(into)))
    first = np.concatenate([[0], np.cumsum([len(o) for o in out])])
    pts = np.concatenate(out).astype(np.float32)
    np.savez_compressed(f"{P.OUT}/rivers.npz", water=water, basin=basin, mud=load.astype(np.float32), height=z, up=cp.asnumpy(up), hard=cp.asnumpy(cp.where(claim, 1, hard)), sea=sea_, thin=np.packbits(thin), points=pts, first=first, into=np.array(into))
    report(pts, first, np.array(into), claim_)
    draw(pts, first, solid, cp.asarray(z))


def report(pts, first, into, claim):
    v = P.vec(cp.asarray(pts[:, 0]), cp.asarray(pts[:, 1]))
    d = cp.asnumpy(cp.linalg.norm(cp.diff(v, axis=0), axis=1)) * R; d[first[1:-1] - 1] = 0
    wet = (pts[1:, 4] <= 0)
    mouths = [i for i in range(len(into)) if into[i] < 0]
    Q = np.array([pts[first[i + 1] - 1, 2] for i in mouths])
    print(f"rivers over 4 km3 a year: {len(mouths)} reach the sea, {(Q > 15e3).sum()} of them over 15; {len(into)} reaches, {d.sum():.0f} km in all, {d[wet].sum():.0f} km hold water ({d[wet & (pts[1:, 6] > .5)].sum():.0f} km of it stock's)")
    print("greatest:", ", ".join(f"{q / 1e3:.0f} km3 at {pts[first[i + 1] - 1, 0]:.0f} {pts[first[i + 1] - 1, 1]:.0f}" for q, i in sorted(zip(Q, mouths), reverse=True)[:6]))
    # does it look like the grid? directions, and how winding
    la = np.radians(pts[:, 0]); e, n = np.diff(np.unwrap(np.radians(pts[:, 1]))) * np.cos(la[1:]), np.diff(la)
    a = np.degrees(np.arctan2(n, e)) % 45; ok = d > .05
    print(f"directions within 3 deg of the grid's eight: {(d * ((a < 3) | (a > 42)))[ok].sum() / d[ok].sum():.0%} of the length (chance: 13 %)")
    sin, w = [], []
    for i in range(len(into)):
        p = cp.asnumpy(v[first[i]:first[i + 1]]); L = d[first[i]:first[i + 1] - 1].sum()
        if L > 60:
            k = int(50 / .4); m = range(0, len(p) - k, k); sin += [d[first[i] + j:first[i] + j + k].sum() / max(np.linalg.norm(p[j + k] - p[j]) * R, 5) for j in m]; w += [pts[first[i] + j, 4] <= 0 for j in m]
    sin, w = np.array(sin), np.array(w); print(f"winding (length against the straight line, 50 km pieces): with water {np.median(sin[w]):.2f}, above {np.median(sin[~w]):.2f}; Earth's rivers mostly 1.1 to 2")
    here = P.vec(cp.asarray([K.LAT], cp.float32), cp.asarray([K.LON], cp.float32))[0]
    print(f"nearest river to the space center: {float(cp.arccos(cp.clip(v @ here, -1, 1)).min()) * R:.0f} km")
    # rings: points of one reach that come back to themselves
    ring = 0
    for i in range(len(into)):
        q = cp.asnumpy(v[first[i]:first[i + 1]]); k = len(q)
        ring += sum((np.linalg.norm(q[a + 12:] - q[a], axis=1) * R < pts[first[i] + a, 5] * 1.6).any() for a in range(0, k - 12, 2))
    print(f"places where a river touches itself: {ring}")
    y, x = np.nonzero(claim); near = P.vec(cp.asarray(P.lat[y], cp.float32), cp.asarray(P.lon[x], cp.float32))
    c = cp.concatenate([(near[i:i + 500] @ v.T).max(1) for i in range(0, len(near), 500)]); print(f"stock's long rivers: {float((cp.arccos(cp.clip(c, -1, 1)) * R < 9).mean()):.0%} of their length has one of ours within 9 km")


def draw(pts, first, sea, z, big=2):
    base = cp.asnumpy(P.ground(z * 3, sea).transpose(1, 2, 0)); base = np.repeat(np.repeat(base, big, 0), big, 1)
    im = Image.fromarray((base.clip(0, 1) * 255).astype(np.uint8)); from PIL import ImageDraw
    g = ImageDraw.Draw(im); X, Y = (pts[:, 1] + 180) / 360 * W * big, (90 - pts[:, 0]) / 180 * H * big
    for i in range(len(first) - 1):
        a, b = first[i], first[i + 1]
        for j in range(a, b - 1, 4):
            k = min(j + 4, b - 1)
            if abs(X[k] - X[j]) < 100:
                q = pts[j]; col = (215, 110, 20) if q[6] > .5 else (20, 70, 200) if q[4] <= 0 else (90, 135, 205)
                g.line((X[j], Y[j], X[k], Y[k]), fill=col, width=4 if q[4] <= 0 else 2 if q[2] > 15e3 else 1)
    X0, Y0 = (K.LON + 180) / 360 * W * big, (90 - K.LAT) / 180 * H * big; g.ellipse((X0 - 9, Y0 - 9, X0 + 9, Y0 + 9), outline=(230, 30, 30), width=4)
    im.save(f"{P.OUT}/rivers.png")


if __name__ == "__main__":
    if sys.argv[1:] == ["earth"]:
        n, a, b = [], [], []
        for s in REAL.replace("\n", ";").split(";"):
            f = s.split(); q, k, r, t, m = map(float, f[1:]); n.append(f[0]); a.append(mud(q, k * 1e3, r, t)); b.append(m)
        l = np.log10(np.array(a) / b)
        print("  ".join(f"{i} {u:.0f} ({v:g})" for i, u, v in zip(n, a, b))); print(f"typical error a factor {10 ** np.sqrt((l ** 2).mean()):.1f}, rank agreement {np.corrcoef(np.argsort(np.argsort(a)), np.argsort(np.argsort(b)))[0, 1]:.2f}; water alone as a stand-in {np.corrcoef(np.argsort(np.argsort([float(s.split()[1]) for s in REAL.replace(chr(10), ';').split(';')])), np.argsort(np.argsort(b)))[0, 1]:.2f}")
    else:
        main()
