#!/usr/bin/env python3
"""Kerbin's space center region, offline: stock's coast and biomes in, eroded height map at 576 m a pixel out (what a 16k planet map holds).

  .venv/bin/python tools/kerbin/region.py            -> logs/procKerbin/region.npz and a quick map, region.png
x = km east, y = km north of the space center; row 0 = south. The simulated square is 922 km wide, pictures use the middle 600 km.
Needs logs/stockMaps/Kerbin/{map,biomes}.npz (tools/stockMaps.py Kerbin, tools/stockBiomes.py kerbin). Rules and reasons: notes/kerbin.md."""
import os
import subprocess
import sys

import cupy as cp
import numpy as np
from cupyx.scipy.ndimage import distance_transform_edt, gaussian_filter, label, map_coordinates, zoom
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = f"{ROOT}/logs/procKerbin"
N, DX = 1600, 576.                       # pixels, m
CX, CY = -130., 10.                      # middle of the square, km from the space center
LAT, LON, KM = -.0972, -74.5577, 1500 * np.pi / 180      # the space center; km per degree
G, H, M, D, B, T, C, S = range(8)        # Grasslands, Highlands, Mountains, Deserts, Badlands, Tundra, ice, Shores
BIOME = {"Grasslands": G, "Highlands": H, "Mountains": M, "Deserts": D, "Badlands": B, "Tundra": T, "Ice Caps": C, "Shores": S}
#            G     H     M     D     B    T    C    S
CUT = (    .125, .185, .60,  .070, .16, .05, .05, .09)      # slope of a stream that drains 1 km2: sets how rugged a biome is
CAP = (    .42,  .55,  .80,  .30,  .70, .30, .30, .40)      # steepest ground between two pixels
CREEP = (  .045, .030, .008, .05,  .01, .08, .08, .06)      # rounding of the hilltops
HILL = (13.5, 5.5, 1.7, 400.)             # the lone green hill in sight of the space center: km west, km north, radius km, height m
ISLAND = (69., -37., 5.5)                # the old airfield's island: km east, km north, radius km
soft = gaussian_filter
VARIED = os.environ.get("COAST") != "plain"


def step(a, b, x):
    t = cp.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def axes(n=N):
    d = DX * N / n / 1e3
    s = (cp.arange(n) + .5) * d - N * DX / 2e3
    return cp.meshgrid(s + CX, s + CY)


def noise(L, seed, n=N, octaves=1, gain=.5):
    """Smooth random field, features about L km wide, roughly -1..1. The same field at every n."""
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
    lon, lat = LON + x / KM, LAT + y / KM
    return map_coordinates(cp.asarray(a, cp.float32), cp.stack([(.5 - lat / 180) * h - .5, ((lon + 180) / 360) % 1 * w - .5]), order=order, mode="nearest")


def turned(a):
    w = a.shape[1]
    return a[:, (w * 3 // 4 - 1 - np.arange(w)) % w]


def clean(land):
    """Without specks of land and ponds under 26 km2."""
    for _ in range(2):
        k, _n = label(land)
        land = ~(land & (cp.bincount(k.ravel()) >= 80)[k])              # twice inverted: land specks go first, then ponds
    return land


def vary(d, rugged, base):
    """Shores that change character every 60 to 100 km: d = km inland from stock's outline, moved by at most about 15 km. Not within 25 km of the space center, little within 60."""
    far = step(25, 60, base)
    kind = noise(80, 90)
    d = d + far * (.35 + .65 * step(-.5, .3, kind)) * (5.5 * noise(42, 91) + 3.0 * noise(18, 92))   # broad bays between capes, shallow ones on the calm stretches
    fjord = step(-.05, .30, kind) * far                                                             # drowned valleys: narrow inlets that branch, along the zero lines of a noise
    a = cp.abs(noise(24, 93, octaves=2)) / (.085 + .05 * noise(20, 94))
    d = d - fjord * (1 - step(6, 17, d)) * (cp.maximum(d, 0) + 1.5) * 1.25 * cp.exp(-a * a) * step(-4, 0, d)
    isles = step(.0, .45, noise(75, 95)) * far * step(-1.5, -4, d) * step(-19, -11, d) * step(45, 70, cp.hypot(*(p - q for p, q in zip(axes(), ISLAND))))
    d = cp.maximum(d, cp.where(isles > 0, 7 * (noise(8, 96, octaves=3) - .62 - .8 * (1 - isles)), d))        # a few islands, off some stretches only
    bar = step(-.35, -.6, kind) * step(.5, .2, rugged) * far                                        # calm low shores: a thin sand bar with gaps, a lagoon behind it
    return cp.maximum(d, cp.where((bar > .5) & (noise(13, 97) > -.45), .8 - cp.abs(-d - 3.4), d))


def inputs():
    x, y = axes()
    # coast: stock's, without its pixel fringe; then coves and headlands of real size on rugged stretches, long smooth beaches on the others
    land = soft((stock(turned(np.load(f"{ROOT}/logs/stockMaps/Kerbin/map.npz")["height"]), x, y) > 0).astype(cp.float32), 3.0e3 / DX) > .5
    land |= cp.hypot((x - ISLAND[0]) / 1.4, y - ISLAND[1] - .3 * (x - ISLAND[0])) < ISLAND[2]
    px = DX / 1e3
    d = soft((distance_transform_edt(land) - distance_transform_edt(~land)).astype(cp.float32) * px, 1.5 / px)
    rugged = step(-.25, .45, noise(75, 1) + .35 * noise(30, 2))
    base = cp.hypot(x, y)
    rugged *= step(16, 45, base)
    d = d + (.25 + rugged) * (2.6 * noise(17, 3) + 1.5 * noise(8, 4)) + rugged * (1.0 * noise(4, 5) + .5 * noise(2, 6))
    d = d + (1 - rugged) * .5 * noise(9, 7) * step(8, 25, base)
    if VARIED:
        d = vary(d, rugged, base)
    near = 1 - step(7, 20, base)                                        # the space center: a plain coast 5 km to the east, running a little east of north
    d = d * (1 - near) + near * (5.0 - x + .22 * y - .006 * y * y)
    land = clean(d > 0)                                                 # then measure the distance again
    f = soft((distance_transform_edt(land) - distance_transform_edt(~land)).astype(cp.float32) * px, .8)
    land = clean(f > 0)                                                 # smoothing can pinch off new specks
    f = cp.where(land, cp.maximum(f, .05), cp.minimum(f, -.05))
    # biomes: stock's layout, borders wandering by a few km
    b = np.load(f"{ROOT}/logs/stockMaps/Kerbin/biomes.npz")
    wx, wy = x + 5 * noise(26, 8) + 2 * noise(9, 9), y + 5 * noise(26, 10) + 2 * noise(9, 11)
    w = cp.zeros((8, N, N), cp.float32)
    for i, name in enumerate(b["names"]):
        if str(name) in BIOME:
            w[BIOME[str(name)]] += stock((b["index"] == i).astype(np.float32), wx, wy)
    return x, y, f, rugged, spread(w, f, 4.5), w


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
    subprocess.run([f"{OUT}/erode", str(n), str(dx), str(steps), f"{OUT}/tmp"], check=True)
    return [cp.asarray(np.fromfile(f"{OUT}/tmp/{k}.f32", "<f4").reshape(n, n)) for k in ("h", "area")]


def mean(a, k):
    n = a.shape[0] // k
    return a.reshape(n, k, n, k).mean((1, 3))


def build():
    x, y, coast, rugged, w, raw = inputs()
    mix = lambda v: (w * cp.asarray(v, cp.float32)[:, None, None]).sum(0)
    # uplift: the biome's ruggedness, uneven so that ranges have main crests and passes, and hill country has gaps between hills
    cut = mix(CUT) * cp.clip(1 + .55 * noise(38, 20) + .35 * noise(15, 21), .3, 2.0)
    cut *= .30 + .70 * step(0, 9, coast + 5 * rugged)                   # lower towards the sea, less so where the coast is rugged
    # single hills and little ranges standing over the green country, something to head for from anywhere
    rng = np.random.default_rng(77)
    tors = cp.zeros((N, N), cp.float32)
    for _ in range(420):
        a, b, r, t = rng.uniform(CX - 450, CX + 450), rng.uniform(CY - 450, CY + 450), rng.uniform(1.8, 5.0), rng.uniform(0, np.pi)
        if np.hypot(a, b) < 26:
            continue
        u, v = (x - a) * np.cos(t) + (y - b) * np.sin(t), (y - b) * np.cos(t) - (x - a) * np.sin(t)
        tors = cp.maximum(tors, cp.exp(-(u / (r * rng.uniform(1, 2.6))) ** 2 - (v / r) ** 2) * rng.uniform(.5, 1.0))
    cut += tors * .30 * (w[G] + .5 * w[H] + .35 * w[D] + .3 * w[S]) * step(1, 6, coast)
    base = cp.hypot(x, y)
    calm = 1 - step(7, 15, base)
    cut *= 1 - .85 * calm
    hard = cp.exp(-.45 * noise(22, 30, octaves=3))                      # hard and soft rock
    cap, creep, sea = mix(CAP), mix(CREEP), (coast <= 0).astype(cp.float32)
    h = cp.maximum(coast, 0) * 3 + 60 * noise(60, 31, octaves=4) + 90
    for k, steps in ((8, 220), (4, 160), (2, 110), (1, 70)):
        dx, n = DX * k, N // k
        s = (mean(sea, k) > .5).astype(cp.float32)
        z = mean(h, k) if k == 8 else zoom(low, 2, order=1, mode="nearest", grid_mode=True)
        z = cp.where(s > .5, 0, cp.maximum(z, .5)) + (1 - s) * k * 4 * noise(dx * 3e-3, 40 + k, n)
        u = mean(cut, k) * 100
        low, area = erode(z, u, mean(cap, k), mean(creep, k) * min(1, 1.5 / k), mean(hard, k), s, steps, dx)
        print(f"  {dx:.0f} m: highest {float(low.max()):.0f} m, largest river drains {float(area.max()) / 1e6:.0f} km2", flush=True)
    h = low
    # valley floors: the wider the more a river drains; narrow in hard high country
    big = cp.maximum(area / 1e6 - 12, 0)
    fw = cp.minimum(230 * big ** .30, 3200) * (1 - .55 * w[M]) * (1 - .3 * w[H]) * (sea < .5)
    cp.asnumpy(h).astype("<f4").tofile(f"{OUT}/tmp/h.f32"); cp.asnumpy(area).astype("<f4").tofile(f"{OUT}/tmp/area.f32"); cp.asnumpy(fw).astype("<f4").tofile(f"{OUT}/tmp/floorw.f32")
    subprocess.run([f"{OUT}/erode", str(N), str(DX), "floors", f"{OUT}/tmp"], check=True)
    h = soft(cp.asarray(np.fromfile(f"{OUT}/tmp/h.f32", "<f4").reshape(N, N)), .6)
    # the few largest rivers hold real water: their beds lie below sea level as far up as the valley floor is lower than 28 m
    river = (area > 2.2e9) & (h < 28) & (sea < .5)
    wet = distance_transform_edt(~(river | (sea > .5))).astype(cp.float32) * DX if bool(river.any()) else cp.full((N, N), 1e9)
    away = distance_transform_edt(~river).astype(cp.float32) * DX       # with bends: flow over a flat floor is straight
    i = cp.arange(N, dtype=cp.float32)
    a, b = cp.meshgrid(i, i, indexing="ij")
    away = map_coordinates(away, cp.stack([a + 2.6 * noise(9, 70), b + 2.6 * noise(9, 71)]), order=1, mode="nearest")
    bed = soft(cp.where(away < 900, -9., cp.where(away < 3500, (away - 900) * .010, 1e4)).clip(-9, 400), .8)
    h = cp.where(away < 3500, cp.minimum(h, bed), h)
    # the sea's edge: beaches rise gently from the water, rugged stretches stand as cliffs; outside a shelf of shallows, then the deep
    m = coast * 1e3
    beach = 1 - .92 * rugged
    rise = .016 * m + 2.2e-5 * cp.maximum(m - 250, 0) ** 1.75
    cliff = cp.maximum(h, 0) * step(-100, 700, m) + .03 * cp.clip(m, 0, 800)
    dry = cp.where(m > 0, beach * cp.minimum(h + .004 * m, rise) + (1 - beach) * cliff, 0)
    dry = cp.where(away < 3500, cp.minimum(dry, cp.maximum(bed, -9)), dry)
    out = cp.maximum(-m, 0)
    out = out + (soft(out, 9) - out) * step(2500, 9000, out)            # distances meet in creases between two shores
    wide = 1e3 * cp.clip((16 + 9 * noise(60, 50)) * (1 - .55 * rugged), 8, 40)          # shelf width
    shelf = -(.010 * cp.minimum(out, 1500) + .0032 * cp.maximum(out - 1500, 0) * (1 + .3 * noise(14, 51)))
    deep = -(2300 + 700 * noise(90, 52) + 160 * noise(24, 53, octaves=3)) * step(0, 26e3, out - wide)
    h = cp.where(m > 0, dry, cp.minimum(shelf, shelf * .4 + deep).clip(-4200, 0))
    # the space center's plain at 64 m, its slope to the sea, and the lone hill
    plain = 64 * step(0, 2600, m)
    k = 1 - step(5.5, 10.5, base)
    h = cp.where(m > -400, h * (1 - k) + k * cp.where(m > 0, plain, h), h)
    r2 = ((x + HILL[0]) / 1.35) ** 2 + (y - HILL[1]) ** 2
    h = h + cp.where(m > 0, HILL[3] * cp.exp(-r2 / HILL[2] ** 2) * (1 + .18 * noise(1.6, 60)) + .30 * HILL[3] * cp.exp(-(((x + HILL[0] + 3.4) / 1.9) ** 2 + ((y - HILL[1] - 1.8) / 1.5) ** 2)), 0)
    w, dry = settle(h, area, coast, raw)
    return dict(h=h, coast=coast, area=area, w=w, dry=dry, rugged=rugged)


def rough(h, dx, name):
    """Relief by width over land, as tools/earthCheck.py measures it."""
    z, land = cp.maximum(h, 0), h > 0
    I = slice(170, -170)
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
    k = cp.hypot(x, y); c = cp.where((k > 5) & (k < 6.5), cp.asarray([1., .1, .1])[:, None, None], c)
    im = (cp.clip(c, 0, 1) * 255).astype(cp.uint8).transpose(1, 2, 0)[::-1]
    Image.fromarray(cp.asnumpy(im)).save(f"{OUT}/region.png")


if __name__ == "__main__":
    os.makedirs(f"{OUT}/tmp", exist_ok=True)
    subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "-o", f"{OUT}/erode", f"{HERE}/erode.cpp"], check=True)
    r = build()
    rough(r["h"], DX, "region")
    for i, n in enumerate("Grasslands Highlands Mountains Deserts".split()):
        z = cp.maximum(r["h"], 0); k = (r["w"][i] > .6) & (r["h"] > 0)
        v = cp.sqrt(sum((q[k] ** 2).mean() for q in cp.gradient(z, DX)))
        print(f"  {n:11} mean height {float(z[k].mean()):5.0f} m, highest {float(z[k].max()):5.0f}, rms slope {float(v):.3f}, relief <12 km {float(cp.sqrt(((z - soft(z, 3e3 / DX))[k] ** 2).mean())):.0f}, <48 {float(cp.sqrt(((soft(z, 6e3 / DX) - soft(z, 12e3 / DX))[k] ** 2).mean())):.0f}")
    picture(r)
    np.savez(f"{OUT}/region.npz", **{k: cp.asnumpy(v).astype(np.float32) for k, v in r.items()})
