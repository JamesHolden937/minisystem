#!/usr/bin/env python3
"""Squares of Kerbin. For whole.py: the shapes of the shores in a square (inputs()), from planet.py's rules, shores.py's kinds and rivers.py's rivers. For view.py and check.py: squares cut out of the finished planet.

  .venv/bin/python tools/kerbin/region.py            the space center region, 922 km wide -> logs/procKerbin/region.npz and a quick map, region.png
  .venv/bin/python tools/kerbin/region.py fjords ..  the place where that kind of coast stands purest, or a river of shores.py, 460 km wide -> logs/procKerbin/sites/<name>/region.npz
x = km east, y = km north of the middle; row 0 = south. Rules and reasons: notes/kerbin.md."""
import os
import sys

import cupy as cp
import numpy as np
import chance
import shores
from cupyx.scipy.ndimage import distance_transform_edt, gaussian_filter, label, map_coordinates, zoom
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
BASE = OUT = f"{ROOT}/logs/procKerbin"
SITE = "ksc"
HILL, MOUTHS, SHELF = None, [], None               # what shores.py needs to know about the place: see rules()
N, DX = 1600, 576.                       # pixels, m
CX, CY = -130., 10.                      # middle of the square, km from the space center
GAIN = 1.7                               # see ours() in planet.py
LAT, LON, KM = -.0972, -74.5577, 1500 * np.pi / 180      # the space center; km per degree
HOME = LAT, LON
G, H, M, D, B, T, C, S = range(8)        # Grasslands, Highlands, Mountains, Deserts, Badlands, Tundra, ice, Shores
BIOME = {"Grasslands": G, "Highlands": H, "Mountains": M, "Deserts": D, "Badlands": B, "Tundra": T, "Ice Caps": C, "Northern Ice Shelf": C, "Southern Ice Shelf": C, "Shores": S}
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


_seen = {}


def spots(n=None):
    """Unit vectors of the pixels of this square, and their latitude and longitude."""
    n = n or N; key = (n, N, DX, CX, CY, LAT, LON)
    if key not in _seen:
        x, y = axes(n); c = cp.hypot(x, y) / (KM * 180 / np.pi); k = cp.where(c > 0, cp.sin(c) / cp.maximum(c, 1e-9), 1) / (KM * 180 / np.pi); p = np.radians(LAT)
        la = cp.arcsin(cp.clip(cp.cos(c) * np.sin(p) + y * k * np.cos(p), -1, 1)); lo = np.radians(LON) + cp.arctan2(x * k, cp.cos(c) * np.cos(p) - y * k * np.sin(p))
        while len(_seen) > 3:
            _seen.pop(next(iter(_seen)))
        _seen[key] = tuple(v.astype(cp.float32) for v in (cp.cos(la) * cp.cos(lo), cp.cos(la) * cp.sin(lo), cp.sin(la), la, lo))
    return _seen[key]


def noise(L, seed, n=None, octaves=1, gain=.5):
    """Smooth random field, features about L km wide, roughly -1.5..1.5. It belongs to the planet: neighbouring squares get the same (chance.py)."""
    return chance.noise(spots(n)[:3], L, seed, octaves, gain)


def from_home():
    """km east and north of the space center for every pixel."""
    la, lo = spots()[3:]; p, b = np.radians(HOME[0]), lo - np.radians(HOME[1])
    c = cp.arccos(cp.clip(np.sin(p) * cp.sin(la) + np.cos(p) * cp.cos(la) * cp.cos(b), -1, 1)); k = cp.where(c > 1e-6, c / cp.maximum(cp.sin(c), 1e-6), 1) * KM * 180 / np.pi
    return k * cp.cos(la) * cp.sin(b), k * (np.cos(p) * cp.sin(la) - np.sin(p) * cp.cos(la) * cp.cos(b))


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
    global HILL, MOUTHS, SHELF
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
    SHELF = up(cp.asarray(z["shelf"][j, i], cp.float32)[who])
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
    """Where the rivers of the land behind a shore run: drained area (m2) and height at 1152 m a pixel, from the planet's first erosion (whole.py pre)."""
    x, y = axes(N // 2)
    area, h = (np.memmap(f"{BASE}/whole/pre_{k}.f32", "<f4", "r").reshape(4096, 8192) for k in ("area", "h"))
    big = 0
    for a in (-.38, 0, .38):                                            # rivers are one pixel wide lines there: the largest within this pixel, or the lines come out broken
        for b in (-.38, 0, .38):
            big = cp.maximum(big, stock(area, x + a, y + b, 0))
    return big * 1e6, stock(h, x, y), DX * 2


def inputs():
    """The shores of this square: distance to the water's edge in km (land positive), and what they are like. whole.py lays all squares together on the globe."""
    x, y = axes()
    # coast: stock's, without its pixel fringe; then coves and headlands of real size on rugged stretches, long smooth beaches on the others
    land = soft((stock(turned(np.load(f"{ROOT}/logs/stockMaps/Kerbin/map.npz")["height"]), x, y) > 0).astype(cp.float32), 3.0e3 / DX) > .5
    thin = np.unpackbits(np.load(f"{BASE}/rivers.npz")["thin"])[:2048 * 4096].reshape(2048, 4096)
    land |= stock(thin.astype(np.float32), x, y) > .15                  # stock's rivers, 8 km wide at this size, are filled and drawn again at a river's width
    home, (hx, hy) = SITE == "ksc", from_home()
    if True:                                                            # two small islands of stock's that the smoothing would swallow; one carries the old airfield
        land |= cp.hypot((hx - ISLAND[0]) / 1.4, hy - ISLAND[1] - .3 * (hx - ISLAND[0])) < ISLAND[2]
        land |= cp.hypot(hx - ISLET[0], hy - ISLET[1]) < ISLET[2]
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
    base, plain = cp.hypot(hx, hy), d
    note = f"{BASE}/whole/move.txt"                                     # worked out in the space center's own square, used in all that see it
    move, spot = 0. if home or not os.path.exists(note) else float(open(note).read()), (int(N / 2 - CY / px), int(N / 2 - CX / px))
    for again in range(9):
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
        here = float(distance_transform_edt(new > 0)[spot]) * px            # to the nearest water in any direction
        print(f"  space center: shore moved by {move:.1f} km, now {here:.1f} km away")
        if 4.8 < here < 8:
            break
        move += max(float(np.clip(here, 5.4, 7.4)) - here, 1.) if here < 5 else float(np.clip(here, 5.4, 7.4)) - here
    if home:
        open(note, "w").write(str(move))
    own = soft((distance_transform_edt(small) - distance_transform_edt(~small)).astype(cp.float32) * px, .9 / px) + .5 * noise(9, 95) + .3 * noise(4, 96) if bool(small.any()) else -99.
    d = cp.maximum(cp.where(cp.abs(new) > 25, d, new), own)
    chalk = sum(weights.get(n, 0) for n in ("cliffs", "ice")) / total * step(1., .92, HILL)      # white cliffs, grey rock where mountains stand behind
    rugged = cp.broadcast_to(cp.asarray(1 - more.pop("low"), cp.float32), d.shape) * (.75 + .25 * step(-.25, .45, noise(75, 1) + .35 * noise(30, 2)))
    k, _n = label(d <= 0)                                               # bays that the blending cut off are land, before any river ends in one
    size, salt = cp.bincount(k.ravel()), cp.bincount(k.ravel(), weights=(~was).astype(cp.float32).ravel())
    d = cp.where((d <= 0) & ((size < 3000) & (salt < .3 * size))[k], .6, d)
    flow, sea_d = streams(x, y, d), d
    if flow and "drowned" in weights:                                   # where the sea drowned the valleys, the great rivers' are the widest
        flow["wide"] = flow["wide"] + 2.2 * weights["drowned"] / total * step(34, 0, sea_d) * step(4e3, 3e4, flow["water"])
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
    more = {k: cp.broadcast_to(cp.asarray(v, cp.float32), f.shape) for k, v in {**more, "chalk": chalk}.items()}
    more["flow"], more["sea"], more["shelf"] = flow, sea_d, SHELF
    return x, y, f, rugged, more


def spread(w, coast, km):
    w = cp.stack([soft(k, km * 1e3 / DX) for k in w])
    w[S] *= 1 - step(6, 22, coast)                                      # stock's shore strip becomes up to 45 km wide at x2.5
    w[G] += cp.maximum(1 - w.sum(0), 0)
    return w / w.sum(0)


def dryness(h, area, raw):
    """How dry each place is, 0 green .. 1 bare sand: a desert fades over a wide belt of steppe, reaches out over low dry ground and stops at rivers. The final biome map itself is never changed."""
    hill = soft(cp.maximum(h, 0), 1.5e3 / DX)
    wet = soft(cp.clip(cp.log10(area + .3) / 2.6, 0, 1), 2.0)
    inland = 1 - raw[S] + 1e-3                                          # the shore strip is as dry as the land behind it
    dry = sum(a * soft(raw[D] + raw[B], s * 1e3 / DX) / soft(inland, s * 1e3 / DX) for a, s in ((.4, 7.), (.6, 20.)))
    dry = 1.12 * dry - .06
    return cp.clip(dry + (.20 * noise(16, 210, octaves=3) - .50 * (wet - .4) - .10 * step(300, 900, hill)) * step(0, .2, dry) * (1 - step(.75, 1, dry)), 0, 1)


def pickup(name, order=1):
    """This square cut out of one of the planet's 16384 x 8192 maps (whole.py)."""
    p = f"{BASE}/whole/{name}"
    m = np.load(p + ".npy", mmap_mode="r") if os.path.exists(p + ".npy") else np.memmap(p + ".f32", "<f4", "r", shape=(8192, 16384))
    la, lo = spots()[3:]; h, w = m.shape
    y, x = (.5 - la / np.pi) * h - .5, (lo / (2 * np.pi) + .5) % 1 * w - .5
    r0, r1 = max(int(y.min()) - 3, 0), min(int(y.max()) + 4, h)
    q = cp.asarray(np.asarray(m[r0:r1]), cp.float32); q = cp.concatenate([q[:, -3:], q, q[:, :3]], 1)
    return map_coordinates(q, cp.stack([y - r0, x + 3]), order=order, mode="nearest")


def build():
    """The finished ground of this square, out of the planet, with the biomes of the final map and what view.py needs."""
    x, y = axes(); h, coast, area = pickup("height"), pickup("coast"), pickup("area", 0)
    b = np.load(f"{ROOT}/data/kerbin/biomes.npz")
    wx, wy = x + 1.5 * noise(12, 8) + .8 * noise(5, 9), y + 1.5 * noise(12, 10) + .8 * noise(5, 11)      # the map's pixels are 2.3 km: only their steps are blurred away
    raw = cp.zeros((8, N, N), cp.float32)
    for i, name in enumerate(b["names"]):
        if str(name) in BIOME:
            raw[BIOME[str(name)]] += stock((b["index"] == i).astype(np.float32), wx, wy)
    w = spread(raw, coast, 2.5)
    return dict(h=h, coast=coast, area=area * 1e6, w=w, dry=dryness(h, area, raw), rugged=pickup("rugged"), cliff=pickup("wall"), chalk=pickup("chalk"), bank=pickup("bank"), stream=pickup("stream"))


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
    for name in sys.argv[1:] or [None]:
        if name:
            use(name)
        os.makedirs(OUT, exist_ok=True); main()
