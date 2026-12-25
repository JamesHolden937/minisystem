#!/usr/bin/env python3
"""A piece of Kerbin, offline: stock's coast and biomes in, eroded height map at 576 m a pixel out (what a 16k planet map holds).

  .venv/bin/python tools/kerbin/region.py            the space center region -> logs/procKerbin/region.npz and a quick map, region.png
  .venv/bin/python tools/kerbin/region.py fjords ..  the place where that kind of coast stands purest, 460 km wide -> logs/procKerbin/sites/<name>/region.npz
The kinds of coast come from logs/procKerbin/planet.npz (climate.py, waves.py, planet.py), their shapes from shores.py.
x = km east, y = km north of the space center; row 0 = south. The simulated square is 922 km wide, pictures use the middle 600 km.
Needs logs/stockMaps/Kerbin/{map,biomes}.npz (tools/stockMaps.py Kerbin, tools/stockBiomes.py kerbin). Rules and reasons: notes/kerbin.md."""
import os
import subprocess
import sys

import cupy as cp
import numpy as np
import shores
from cupyx.scipy.ndimage import distance_transform_edt, gaussian_filter, label, map_coordinates, zoom
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BASE = OUT = f"{ROOT}/logs/procKerbin"
SITE = "ksc"
HILL, MOUTHS = None, []                  # what shores.py needs to know about the place: see rules()
N, DX = 1600, 576.                       # pixels, m
CX, CY = -130., 10.                      # middle of the square, km from the space center
LAT, LON, KM = -.0972, -74.5577, 1500 * np.pi / 180      # the space center; km per degree
G, H, M, D, B, T, C, S = range(8)        # Grasslands, Highlands, Mountains, Deserts, Badlands, Tundra, ice, Shores
BIOME = {"Grasslands": G, "Highlands": H, "Mountains": M, "Deserts": D, "Badlands": B, "Tundra": T, "Ice Caps": C, "Northern Ice Shelf": C, "Southern Ice Shelf": C, "Shores": S}
#            G     H     M     D     B    T    C    S
CUT = (    .125, .185, .60,  .070, .16, .05, .05, .09)      # slope of a stream that drains 1 km2: sets how rugged a biome is
CAP = (    .42,  .55,  .80,  .30,  .70, .30, .30, .40)      # steepest ground between two pixels
CREEP = (  .045, .030, .008, .05,  .01, .08, .08, .06)      # rounding of the hilltops
ISLAND = (69., -37., 5.5)                # the old airfield's island: km east, km north, radius km
ISLET = (56., -100., 2.6)                # stock's small one south of it
soft = gaussian_filter


def use(name):
    """Work on another place from now on: where planet.py found the kind `name` purest."""
    global N, CX, CY, LAT, LON, SITE, OUT
    z = np.load(f"{BASE}/planet.npz")
    LAT, LON = shores.RIVERS[name][0] if name in shores.RIVERS else map(float, z["samples"][[str(k) for k in z["kinds"]].index(name)])
    N, CX, CY, SITE, OUT = 800, 0., 0., name, f"{BASE}/sites/{name}"
    os.makedirs(f"{OUT}/tmp", exist_ok=True)


def step(a, b, x):
    t = cp.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def axes(n=None):
    n = n or N
    d = DX * N / n / 1e3
    s = (cp.arange(n) + .5) * d - N * DX / 2e3
    return cp.meshgrid(s + CX, s + CY)


def noise(L, seed, n=None, octaves=1, gain=.5):
    """Smooth random field, features about L km wide, roughly -1..1. The same field at every n, another one at every site."""
    n = n or N
    seed += 1000 * (1 + [*shores.SITES, *shores.RIVERS].index(SITE)) if SITE != "ksc" else 0
    out, a, norm = 0, 1., 0.
    for o in range(octaves):
        w = N * DX / 1e3 / L
        g = cp.asarray(np.random.default_rng(seed * 101 + o).normal(size=(int(w) + 6,) * 2), cp.float32)
        at = (cp.arange(n) + .5) / n * w + 2
        out = out + a * map_coordinates(g, cp.stack(cp.meshgrid(at, at, indexing="ij")), order=3).astype(cp.float32)
        norm += a * a; a *= gain; L /= 2
    return out / norm ** .5 * .75


def stock(a, x, y, order=1):
    """A stock map (row 0 = north, columns from longitude 90 westward if mirrored) at x, y km from the space center."""
    h, w = a.shape
    c = cp.hypot(x, y) / (KM * 180 / np.pi)                             # distance and direction from the middle are true
    k, p = cp.where(c > 0, cp.sin(c) / cp.maximum(c, 1e-9), 1) / (KM * 180 / np.pi), np.radians(LAT)
    lat = cp.degrees(cp.arcsin(cp.clip(cp.cos(c) * np.sin(p) + y * k * np.cos(p), -1, 1)))
    lon = LON + cp.degrees(cp.arctan2(x * k, cp.cos(c) * np.cos(p) - y * k * np.sin(p)))
    return map_coordinates(cp.asarray(a, cp.float32), cp.stack([(.5 - lat / 180) * h - .5, ((lon + 180) / 360) % 1 * w - .5]), order=order, mode="nearest")


def turned(a):
    w = a.shape[1]
    return a[:, (w * 3 // 4 - 1 - np.arange(w)) % w]


def clean(land, least, ponds):
    """Without specks of land of fewer pixels than `least` and ponds of fewer than `ponds` (50 = 17 km2)."""
    for least in (least, ponds):
        k, _n = label(land)
        land = ~(land & (cp.bincount(k.ravel()) >= least)[k])              # twice inverted: land specks go first, then ponds
    return land


def flat(la, lo):
    """Latitude and longitude to km east and north of the place."""
    a, b, p = np.radians(la), np.radians(np.asarray(lo) - LON), np.radians(LAT)
    c = np.arccos(np.clip(np.sin(p) * np.sin(a) + np.cos(p) * np.cos(a) * np.cos(b), -1, 1))
    k = np.where(c > 1e-9, c / np.maximum(np.sin(c), 1e-9), 1) * KM * 180 / np.pi
    return k * np.cos(a) * np.sin(b), k * (np.cos(p) * np.sin(a) - np.sin(p) * np.cos(a) * np.cos(b))


def rules(blend=11.):
    """What planet.py decided for the shores here: a weight for every kind of coast at every pixel (that of the nearest shore, neighbours blended over `blend` km); sets HILL and MOUTHS."""
    global HILL, MOUTHS
    z = np.load(f"{BASE}/planet.npz")
    kinds, c = [str(k) for k in z["kinds"]], z["coast"]
    j, i = np.nonzero(c >= 0)
    px, py = flat(90 - (j + .5) / c.shape[0] * 180, (i + .5) / c.shape[1] * 360 - 180)
    half = N * DX / 2e3
    far = np.maximum(np.abs(px - CX), np.abs(py - CY))
    near = far < max(half + 150, float(np.min(far)) + 30)               # deep inland: whatever shore is nearest
    j, i, px, py = j[near], i[near], cp.asarray(px[near], cp.float32), cp.asarray(py[near], cp.float32)
    k = N // 100
    x, y = axes(N // k)
    who = cp.stack([((x[r][:, None] - px[None]) ** 2 + (y[r][:, None] - py[None]) ** 2).argmin(1) for r in range(N // k)])
    up = lambda a: zoom(soft(a.astype(cp.float32), blend * 1e3 / (DX * k)), k, order=1, grid_mode=True, mode="nearest")
    kind = cp.asarray(c[j, i].astype(np.int32))[who]
    HILL = up(cp.asarray(z["hill"][j, i], cp.float32)[who])
    MOUTHS = []
    for (la, lo, size), way in zip(z["mouths"], z["paths"]):
        way = way[np.isfinite(way[:, 0])]
        a, b = flat(way[:, 0], way[:, 1])
        if abs(a[0] - CX) < half + 60 and abs(b[0] - CY) < half + 60 and np.hypot(a[0], b[0]) < 4000:
            MOUTHS.append((float(size), a.astype(float), b.astype(float)))
    return {n: up(kind == q) for q, n in enumerate(kinds) if bool((kind == q).any())}


def streams(x, y, d=None):
    """The planet's rivers (rivers.py) in this square: for every pixel the distance in km to the nearest one's middle, and there its bed (m, 0 = holds water at sea level), water, basin, half width.
    The curves are exact, the pixels only look up which piece is nearest. d: km from the shore; with it a river whose end is still on our land winds on to our sea."""
    z = np.load(f"{BASE}/rivers.npz")
    p, first, into = z["points"], z["first"], z["into"]
    a, b = flat(p[:, 0], p[:, 1])
    half, px = N * DX / 2e3, DX / 1e3
    X, Y, V, last = [], [], [], []
    if d is not None:
        D = cp.asnumpy(d); GY, GX = (cp.asnumpy(g) for g in cp.gradient(soft(d, 4e3 / DX)))
    for i in range(len(into)):
        s = slice(first[i], first[i + 1])
        if (np.hypot(a[s] - CX, b[s] - CY) > 1.5 * half + 60).all():
            continue
        u, v, q = a[s].astype(float), b[s].astype(float), p[s, 2:6].astype(float)
        if into[i] < 0 and d is not None:                               # our shore may lie further out than stock's: wind on down to it, and stop there
            at = lambda f, e, n: f[int(np.clip((n - CY + half) / px, 0, N - 1)), int(np.clip((e - CX + half) / px, 0, N - 1))]
            e, n = u[-1], v[-1]; k = min(12, len(u) - 1); a_ = np.arctan2(e - u[-1 - k], n - v[-1 - k]); more, wet = [], 0
            for t in range(90):
                if abs(e - CX) > half or abs(n - CY) > half or wet > 3:
                    break
                wet = wet + 1 if at(D, e, n) < -.3 else 0
                turn = np.arctan2(-at(GX, e, n), -at(GY, e, n)) - a_
                a_ += .16 * np.arctan2(np.sin(turn), np.cos(turn))
                b_ = a_ + (0 if wet else 1.0 * np.sin(2 * np.pi * t * .4 / 9.5 + i) * min(t / 8, 1))
                e, n = e + .4 * np.sin(b_), n + .4 * np.cos(b_); more.append((e, n))
            if more:
                more = np.array(more); u, v, q = np.append(u, more[:, 0]), np.append(v, more[:, 1]), np.concatenate([q, np.repeat(q[-1:], len(more), 0)])
        X.append(u); Y.append(v); V.append(q); last.append(np.arange(len(u)) == len(u) - 1)
    if not X:
        return None
    X, Y, V, last = (cp.asarray(np.concatenate(c), cp.float32) for c in (X, Y, V, last))
    i, j = ((X - CX + half) / px).astype(cp.int32), ((Y - CY + half) / px).astype(cp.int32)
    ok = (i >= 0) & (j >= 0) & (i < N) & (j < N)
    if not bool(ok.any()):
        return None
    who = cp.full((N, N), -1, cp.int32); who[j[ok], i[ok]] = cp.nonzero(ok)[0].astype(cp.int32)
    near = distance_transform_edt(who < 0, return_indices=True)[1]
    k = who[near[0], near[1]]
    off, best = cp.full((N, N), 1e9, cp.float32), k
    for e in range(-3, 3):                                              # exact distance to the pieces around
        g = cp.clip(k + e, 0, len(X) - 2)
        dx, dy = X[g + 1] - X[g], Y[g + 1] - Y[g]
        t = cp.clip(((x - X[g]) * dx + (y - Y[g]) * dy) / cp.maximum(dx * dx + dy * dy, 1e-9), 0, 1)
        q = cp.where(last[g] > .5, 1e9, cp.hypot(x - X[g] - t * dx, y - Y[g] - t * dy))
        best = cp.where(q < off, g, best); off = cp.minimum(off, q)
    return dict(off=off, bed=V[best, 0 + 2], water=V[best, 0], basin=V[best, 1], wide=V[best, 3])


def rivers(d, cut, cap):
    """Quick erosion of the land behind a shore, to see where its rivers run: drained area and height at 1152 m a pixel."""
    s, low = (d <= 0).astype(cp.float32), None
    for k, steps in ((8, 140), (4, 110), (2, 70)):
        n, q = N // k, (mean(s, k) > .5).astype(cp.float32)
        z = mean(cp.maximum(d, 0) * 4 + 20 * noise(40, 61, octaves=3) + 60, k) if low is None else zoom(low, 2, order=1, mode="nearest", grid_mode=True)
        flat = cp.ones((n, n), cp.float32)
        low, area = erode(cp.where(q > .5, 0, cp.maximum(z, .5)), flat * cut * 100 * cp.clip(1 + .5 * noise(38, 20, n), .4, 2), flat * cap, flat * .02, cp.exp(-.45 * noise(22, 30, n, octaves=3)), q, steps, DX * k)
    return area, low, DX * 2


def inputs():
    x, y = axes()
    # coast: stock's, without its pixel fringe; then coves and headlands of real size on rugged stretches, long smooth beaches on the others
    land = soft((stock(turned(np.load(f"{ROOT}/logs/stockMaps/Kerbin/map.npz")["height"]), x, y) > 0).astype(cp.float32), 3.0e3 / DX) > .5
    thin = np.unpackbits(np.load(f"{BASE}/rivers.npz")["thin"])[:2048 * 4096].reshape(2048, 4096)
    land |= stock(thin.astype(np.float32), x, y) > .15                  # stock's rivers, 8 km wide at this size, are filled and drawn again at a river's width
    home = SITE == "ksc"
    if home:                                                            # two small islands of stock's that the smoothing would swallow; one carries the old airfield
        land |= cp.hypot((x - ISLAND[0]) / 1.4, y - ISLAND[1] - .3 * (x - ISLAND[0])) < ISLAND[2]
        land |= cp.hypot(x - ISLET[0], y - ISLET[1]) < ISLET[2]
    was, px = land, DX / 1e3
    k, _n = label(land)                                                 # small islands keep their own shape: the kinds would swallow them or lay their own bars round them
    small = land & (cp.bincount(k.ravel()) < 1500e6 / DX ** 2)[k]
    edge = cp.zeros((N, N), bool); edge[[0, -1]] = True; edge[:, [0, -1]] = True
    rim = cp.unique(k[edge]); small &= ~cp.isin(k, rim)                 # what the square's border cuts may be large
    land = land & ~small
    d = soft((distance_transform_edt(land) - distance_transform_edt(~land)).astype(cp.float32) * px, 1.5 / px) if not bool(land.all()) else cp.full((N, N), 60, cp.float32)
    # every kind of coast that the rules put here, each worked out for the whole square, then blended
    weights, me = rules(), sys.modules[__name__]
    total = sum(weights.values())
    print("  coast by rule: " + ", ".join(f"{n} {float((w / total)[cp.abs(d) < 1].mean()):.0%}" for n, w in weights.items()))
    base, plain = cp.hypot(x, y) + 1e6 * (not home), d
    move, spot = 0., (int(N / 2 - CY / px), int(N / 2 - CX / px))
    for again in range(5):
        # the only wish at the space center: the sea in reach, but not in it. Stock's shore there is moved over before the coast is built, so that whatever the rules want forms in front of it
        d = plain + move * cp.exp(-(base / 24) ** 2)
        more, new = dict(low=0, shoal=0, cliff=0, deep=0, high=0), 0
        for n, w in weights.items():
            w = w / total
            if float(w.max()) < .02:
                continue
            r = shores.KINDS[n](me, d, x, y)
            new = new + w * cp.clip(r.pop("d"), -40, 40)
            for k, v in r.items():
                more[k] = more[k] + w * v
        if not home:
            break
        here = float(new[spot])
        print(f"  space center: shore moved by {move:.1f} km, now {here:.1f} km away")
        if 3.8 < here < 6.7:
            break
        move += float(np.clip(here, 4.2, 6.2)) - here
    own = soft((distance_transform_edt(small) - distance_transform_edt(~small)).astype(cp.float32) * px, .9 / px) + .5 * noise(9, 95) + .3 * noise(4, 96) if bool(small.any()) else -99.
    d = cp.maximum(cp.where(cp.abs(new) > 25, d, new), own)
    chalk = sum(weights.get(n, 0) for n in ("cliffs", "ice")) / total * step(1., .92, HILL)      # white cliffs, grey rock where mountains stand behind
    rugged = cp.broadcast_to(cp.asarray(1 - more.pop("low"), cp.float32), d.shape) * (.75 + .25 * step(-.25, .45, noise(75, 1) + .35 * noise(30, 2)))
    flow, sea_d = streams(x, y, d), d
    if flow:                                                            # rivers that hold water are arms of the sea, a kilometre or two wide
        flow["holds"] = (flow["bed"] <= 0).astype(cp.float32)
        d = cp.where(flow["holds"] > .5, cp.minimum(d, flow["off"] - flow["wide"]), d)
    line = (flow["holds"] > .5) & (flow["off"] < cp.maximum(flow["wide"], .42)) if flow else cp.zeros((N, N), bool)      # unbroken from pixel to pixel, however narrow
    land = clean(d > 0, 4, 14) & ~line                                         # then measure the distance again
    k, _n = label(~land)                                                # valleys that the blending cut off from the sea are land again
    size, salt = cp.bincount(k.ravel()), cp.bincount(k.ravel(), weights=(~was).astype(cp.float32).ravel())
    cut_off = (~land) & ((size < 3000) & (salt < .3 * size))[k]
    land |= cut_off & ~((flow["off"] < 1.5) & (flow["holds"] > .5)) if flow else cut_off
    f = soft((distance_transform_edt(land) - distance_transform_edt(~land)).astype(cp.float32) * px, .6)
    land = clean(f > 0, 3, 14) & ~line                                                 # smoothing can pinch off new specks
    gy, gx = cp.gradient(d, px)                                         # and inside the pixels at the water's edge, or a straight shore comes out in steps
    fine = cp.clip(d / cp.maximum(cp.hypot(gx, gy), .3), f - .5, f + .5)
    f = cp.where(land == (d > 0), f + (fine - f) * step(2.4, .9, cp.abs(f)), f)
    f = cp.where(land, cp.maximum(f, .05), cp.minimum(f, -.05))
    # biomes: stock's layout, borders wandering by a few km
    b = np.load(f"{ROOT}/logs/stockMaps/Kerbin/biomes.npz")
    wx, wy = x + 5 * noise(26, 8) + 2 * noise(9, 9), y + 5 * noise(26, 10) + 2 * noise(9, 11)
    w = cp.zeros((8, N, N), cp.float32)
    for i, name in enumerate(b["names"]):
        if str(name) in BIOME:
            w[BIOME[str(name)]] += stock((b["index"] == i).astype(np.float32), wx, wy)
    more = {k: cp.broadcast_to(cp.asarray(v, cp.float32), f.shape) for k, v in {**more, "chalk": chalk}.items()}
    more["flow"], more["sea"] = flow, sea_d
    return x, y, f, rugged, spread(w, f, 4.5), w, more


def spread(w, coast, km):
    w = cp.stack([soft(k, km * 1e3 / DX) for k in w])
    w[S] *= 1 - step(6, 22, coast)                                      # stock's shore strip becomes up to 45 km wide at x2.5
    w[G] += cp.maximum(1 - w.sum(0), 0)
    return w / w.sum(0)


def settle(h, area, coast, raw):
    """Biome borders that follow the finished ground, within about 15 km of stock's: heights go to the mountains and highlands, low wet valleys stay grassland, a desert reaches
    into its neighbour over dry ground and stops at rivers. Also how dry each place is, 0 green .. 1 bare sand, which fades over a wide belt of steppe."""
    z = cp.maximum(h, 0)
    hill = soft(z, 1.5e3 / DX)
    wet = soft(cp.clip(cp.log10(area / 1e6 + .3) / 2.6, 0, 1), 2.0)
    b = spread(raw, coast, 7.5)
    b[M] += .30 * step(2100, 2800, hill)                                # a high peak is a mountain wherever it stands
    b[H] += .15 * step(1300, 1900, hill)
    b = cp.log(b + 1e-4)
    b[M] += cp.clip((hill - 1050) / 500, -1.3, 3)
    b[H] += cp.clip((hill - 800) / 400, -1.2, .9)
    b[G] += 1.2 * (wet - .4)
    b[D] += 1.2 * cp.clip((350 - hill) / 250, -1.5, .8) - 2.0 * (wet - .4)
    for i in range(7):
        b[i] += .7 * noise(12, 200 + i, octaves=3)
    b = cp.exp(1.5 * (b - b.max(0)))
    b[S] *= 1 - step(6, 22, coast)
    b = cp.stack([soft(k, .8) for k in b / b.sum(0)])
    inland = 1 - raw[S] + 1e-3                                          # the shore strip is as dry as the land behind it
    dry = sum(a * soft(raw[D] + raw[B], s * 1e3 / DX) / soft(inland, s * 1e3 / DX) for a, s in ((.4, 7.), (.6, 20.)))
    dry = 1.12 * dry - .06
    dry = cp.clip(dry + (.20 * noise(16, 210, octaves=3) - .50 * (wet - .4) - .10 * step(300, 900, hill)) * step(0, .2, dry) * (1 - step(.75, 1, dry)), 0, 1)
    return b / b.sum(0), dry


def erode(h, up, cap, creep, hard, sea, steps, dx):
    for k, a in dict(h=h, up=up, cap=cap, creep=creep, soft=hard, sea=sea).items():
        cp.asnumpy(a).astype("<f4").tofile(f"{OUT}/tmp/{k}.f32")
    n = h.shape[0]
    subprocess.run([f"{BASE}/erode", str(n), str(dx), str(steps), f"{OUT}/tmp"], check=True)
    return [cp.asarray(np.fromfile(f"{OUT}/tmp/{k}.f32", "<f4").reshape(n, n)) for k in ("h", "area")]


def mean(a, k):
    n = a.shape[0] // k
    return a.reshape(n, k, n, k).mean((1, 3))


def build():
    x, y, coast, rugged, w, raw, more = inputs()
    none, home = cp.zeros((N, N), cp.float32), SITE == "ksc"
    high, deep_, shoal, wall = (more.get(k, none) for k in ("high", "deep", "shoal", "cliff"))
    flow, sea_d = more.pop("flow"), more.pop("sea")
    off = flow["off"] if flow else cp.full((N, N), 1e6, cp.float32)
    if flow:
        wall = wall * cp.where(flow["holds"] > .5, step(1.5, 5, off), 1)   # no cliffs along a river
    wall = wall * step(7, .8, coast)                                    # a cliff is an edge: the land behind it keeps its own height
    if home:
        wall = cp.minimum(wall, 52 + 400 * step(5, 24, cp.hypot(x, y)))  # and the space center looks out over the sea, not at a rim
    mix = lambda v: (w * cp.asarray(v, cp.float32)[:, None, None]).sum(0)
    # uplift: the biome's ruggedness, uneven so that ranges have main crests and passes, and hill country has gaps between hills
    cut = mix(CUT) * cp.clip(1 + .55 * noise(38, 20) + .35 * noise(15, 21), .3, 2.0)
    cut *= .30 + .70 * step(0, 9, coast + 5 * rugged)                   # lower towards the sea, less so where the coast is rugged
    # single hills and little ranges standing over the green country, something to head for from anywhere
    rng = np.random.default_rng(77)
    tors = cp.zeros((N, N), cp.float32)
    for _ in range(420):
        a, b, r, t = rng.uniform(CX - 450, CX + 450), rng.uniform(CY - 450, CY + 450), rng.uniform(1.8, 5.0), rng.uniform(0, np.pi)
        if home and np.hypot(a, b) < 8:
            continue
        u, v = (x - a) * np.cos(t) + (y - b) * np.sin(t), (y - b) * np.cos(t) - (x - a) * np.sin(t)
        tors = cp.maximum(tors, cp.exp(-(u / (r * rng.uniform(1, 2.6))) ** 2 - (v / r) ** 2) * rng.uniform(.5, 1.0))
    cut += tors * .30 * (w[G] + .5 * w[H] + .35 * w[D] + .3 * w[S]) * step(1, 6, coast)
    cut = cp.maximum(cut, high * .62 * cp.clip(1 + .5 * noise(38, 20), .5, 1.6) * step(-1, 4, coast))
    base = cp.hypot(x, y) + 1e6 * (not home)
    cut *= 1 - .8 * (1 - step(3, 9, base))                              # level ground for the space center
    hard = cp.exp(-.45 * noise(22, 30, octaves=3))                      # hard and soft rock
    cap, creep, sea = cp.maximum(mix(CAP), 1.1 * high), mix(CREEP), (coast <= 0).astype(cp.float32)
    h = cp.maximum(coast, 0) * 3 + 60 * noise(60, 31, octaves=4) + 90
    # above their water the great rivers keep the bed that rivers.py gave them, and the land around drains into them
    line = (off < .45) & (sea < .5) & (flow["bed"] > 0) if flow else cp.zeros((N, N), bool)
    bed = cp.where(line, flow["bed"], 0) if flow else none
    for k, steps in ((8, 220), (4, 160), (2, 110), (1, 70)):
        dx, n = DX * k, N // k
        s = (mean(sea, k) > .5).astype(cp.float32)
        z = mean(h, k) if k == 8 else zoom(low, 2, order=1, mode="nearest", grid_mode=True)
        z = cp.where(s > .5, 0, cp.maximum(z, .5)) + (1 - s) * k * 4 * noise(dx * 3e-3, 40 + k, n)
        there = mean(line.astype(cp.float32), k)
        z = cp.where((there > 0) & (s < .5), mean(bed, k) / cp.maximum(there, 1e-6), z)
        s = cp.maximum(s, (there > 0).astype(cp.float32))
        u = mean(cut, k) * 100
        low, area = erode(z, u, mean(cap, k), mean(creep, k) * min(1, 1.5 / k), mean(hard, k), s, steps, dx)
        print(f"  {dx:.0f} m: highest {float(low.max()):.0f} m, largest river drains {float(area.max()) / 1e6:.0f} km2", flush=True)
    h = low
    # valley floors: the wider the more a river drains; narrow in hard high country
    if flow:
        area = cp.where((off < .6) & (coast > 0), cp.maximum(area, flow["water"] * 2e6), area)      # what they bring from outside the square, as if it rained half a metre a year
    big = cp.maximum(area / 1e6 - 12, 0)
    fw = cp.minimum(230 * big ** .30, 3200) * (1 - .55 * w[M]) * (1 - .3 * w[H]) * (sea < .5)
    cp.asnumpy(h).astype("<f4").tofile(f"{OUT}/tmp/h.f32"); cp.asnumpy(area).astype("<f4").tofile(f"{OUT}/tmp/area.f32"); cp.asnumpy(fw).astype("<f4").tofile(f"{OUT}/tmp/floorw.f32")
    subprocess.run([f"{BASE}/erode", str(N), str(DX), "floors", f"{OUT}/tmp"], check=True)
    h = soft(cp.asarray(np.fromfile(f"{OUT}/tmp/h.f32", "<f4").reshape(N, N)), .6)
    # the sea's edge: beaches rise gently from the water, rugged stretches stand as cliffs; outside a shelf of shallows, then the deep
    m = coast * 1e3
    beach = 1 - .92 * rugged
    rise = .016 * m + 2.2e-5 * cp.maximum(m - 250, 0) ** 1.75
    cliff = cp.maximum(h, 0) * step(-100, 700, m) + .03 * cp.clip(m, 0, 800)
    dry = cp.where(m > 0, beach * cp.minimum(h + .004 * m, rise) + (1 - beach) * cliff, 0)
    out = cp.maximum(-m, 0)
    out = out + (soft(out, 9) - out) * step(2500, 9000, out)            # distances meet in creases between two shores
    dry = cp.where((m > 0) & (wall > 1), cp.maximum(dry, wall * step(-300, 500, m)), dry)
    if bool((deep_ * high > .5).any()):                                 # fjords: ice cut walls, except on the outer coast, at the heads and where rivers come in
        inner = step(.80, .55, soft((m < 0).astype(cp.float32), 7e3 / DX)) * step(500, 2000, distance_transform_edt(~((area > 40e6) & (sea < .5))).astype(cp.float32) * DX)
        dry = cp.where(m > 0, cp.maximum(dry, deep_ * high * inner * (780 + 420 * noise(13, 55, octaves=2)) * step(-150, 1500, m)), dry)
    wide = 1e3 * cp.clip((16 + 9 * noise(60, 50)) * (1 - .55 * rugged), 8, 40)          # shelf width
    shelf = -(.010 * cp.minimum(out, 1500) + .0032 * cp.maximum(out - 1500, 0) * (1 + .3 * noise(14, 51)))
    deep = -(2300 + 700 * noise(90, 52) + 160 * noise(24, 53, octaves=3)) * step(0, 26e3, out - wide)
    shelf = shelf * (1 + 28 * deep_ * step(0, 700, out)).clip(None, 30)
    shelf = cp.where(deep_ > .9, cp.maximum(shelf, -480 + .5 * shelf / 30), shelf)
    low = cp.minimum(shelf, shelf * .4 + deep).clip(-4200, 0)
    low = low * (1 - shoal) + shoal * -cp.minimum(-shelf / (1 + 28 * deep_), 3.5 + 2.5 * noise(6, 54))      # lagoons and reefs
    h = cp.where(m > 0, dry, cp.minimum(low, -.3))
    k = 1 - step(2.4, 6.5, base)                                        # the space center's ground at 64 m; the shore is left as it is
    h = cp.where(m > 0, h * (1 - k) + k * 64 * step(0, 1500, m), h)
    k, _n = label(h <= 0)                                               # river beds chopped into ponds: dry them up
    sizes, salt = cp.bincount(k.ravel()), cp.bincount(k.ravel(), weights=(coast <= 0).astype(cp.float32).ravel())
    tiny = ((sizes < 800) & (salt == 0))[k] & (k > 0) & (coast > 0)
    if bool(tiny.any()):
        h = cp.where((distance_transform_edt(~tiny) < 4) & (coast > 0), cp.maximum(h, 9), h)
    h = cp.where((coast > .6) & (h > 0), cp.maximum(h, 2.5), h)         # valley floors at sea level would flicker between land and water
    bank = step(3.5, 1.5, off) * flow["holds"] * step(1., 4., sea_d) if flow else none        # river banks are green, not beach
    w, dry = settle(h, area, coast, raw)
    return dict(bank=bank, stream=cp.minimum(off, 99), h=h, coast=coast, area=area, w=w, dry=dry, rugged=rugged, cliff=wall, chalk=more["chalk"])


def rough(h, dx, name):
    """Relief by width over land, as tools/earthCheck.py measures it."""
    z, land = cp.maximum(h, 0), h > 0
    I = slice(170, -170) if N > 1000 else slice(90, -90)
    b = [z] + [soft(z, e * 1e3 / dx) for e in (3, 6, 12, 24)]
    print(f"{name:10}" + "  ".join(f"<{e * 4} km {float(cp.sqrt((((u - v) ** 2)[I, I][land[I, I]]).mean())):.0f}" for e, u, v in zip((3, 6, 12, 24), b, b[1:])))


def picture(r):
    h = r["h"]; x, y = axes()
    gy, gx = cp.gradient(cp.maximum(h, 0), DX)
    light = cp.clip((.55 + (gx * .707 - gy * .707) * 1.6) / cp.sqrt(1 + gx ** 2 + gy ** 2), .12, 1.25)
    col = cp.asarray([[.36, .56, .19], [.27, .45, .16], [.55, .53, .50], [.86, .70, .42], [.7, .4, .25], [.6, .6, .4], [.95, .95, .95], [.62, .66, .34]], cp.float32)
    c = (r["w"][:, None] * col[:, :, None, None]).sum(0)
    c = c + (cp.asarray([.96, .97, 1.])[:, None, None] - c) * step(2300, 3000, h)
    c = c + (cp.asarray([.95, .88, .66])[:, None, None] - c) * (1 - step(4, 9, h)) * (r["coast"] < 1.8)
    c = c * light
    deep = cp.exp(cp.minimum(h, 0) / 45)
    sea = cp.asarray([.05, .15, .33])[:, None, None] * (1 - deep) + cp.asarray([.30, .68, .70])[:, None, None] * deep
    c = cp.where(h > 0, c, sea)
    k = cp.hypot(x, y) + 1e6 * (SITE != "ksc"); c = cp.where((k > 5) & (k < 6.5), cp.asarray([1., .1, .1])[:, None, None], c)
    im = (cp.clip(c, 0, 1) * 255).astype(cp.uint8).transpose(1, 2, 0)[::-1]
    Image.fromarray(cp.asnumpy(im)).save(f"{OUT}/region.png")


def main():
    r = build()
    rough(r["h"], DX, SITE if SITE != "ksc" else "region")
    for i, n in enumerate("Grasslands Highlands Mountains Deserts".split()):
        z = cp.maximum(r["h"], 0); k = (r["w"][i] > .6) & (r["h"] > 0)
        if SITE != "ksc" or not bool(k.any()):
            continue
        v = cp.sqrt(sum((q[k] ** 2).mean() for q in cp.gradient(z, DX)))
        print(f"  {n:11} mean height {float(z[k].mean()):5.0f} m, highest {float(z[k].max()):5.0f}, rms slope {float(v):.3f}, relief <12 km {float(cp.sqrt(((z - soft(z, 3e3 / DX))[k] ** 2).mean())):.0f}, <48 {float(cp.sqrt(((soft(z, 6e3 / DX) - soft(z, 12e3 / DX))[k] ** 2).mean())):.0f}")
    picture(r)
    np.savez(f"{OUT}/region.npz", at=np.array([LAT, LON, CX, CY]), **{k: cp.asnumpy(v).astype(np.float32) for k, v in r.items()})


if __name__ == "__main__":
    os.makedirs(f"{BASE}/tmp", exist_ok=True)
    if not os.path.exists(f"{BASE}/erode") or os.path.getmtime(f"{BASE}/erode") < os.path.getmtime(f"{HERE}/erode.cpp"):
        subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "-o", f"{BASE}/erode", f"{HERE}/erode.cpp"], check=True)
    for name in sys.argv[1:] or [None]:
        if name:
            use(name)
        main()
