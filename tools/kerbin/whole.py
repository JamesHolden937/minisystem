#!/usr/bin/env python3
"""The whole of Kerbin as one seamless height map, 16384 x 8192 (576 m a pixel at the equator), from the final biome map, the rivers, the climate and the coast rules. About 12 minutes in all.

  .venv/bin/python tools/kerbin/whole.py all          pre, coast, erode, finish, save; or any of them alone
  pre     a first erosion with stock's plain coast (8192 x 4096): tells the coasts where valleys run
  coast   every shore of the planet, in overlapping squares (region.py's inputs()), three at a time, laid together on the globe
  erode   the real erosion with these coasts and the great rivers' beds
  finish  valley floors, beaches, cliffs, sea floor, the space center's level ground
  look    planet.png and globes.png
  save    data/kerbin/height16k.r16 (unsigned 16 bit little endian, row 0 = north, column 0 = longitude -180, metres = value * SCALE - DEEP), height4k.png (the same, 4096 x 2048) and a picture
Before it: climate.py, waves.py, rivers.py (these two in turn twice), planet.py. After it: region.py cuts squares out of it for view.py, check.py tests it."""
import os
import subprocess
import sys
import time

import cupy as cp
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chance
import region as K
import planet as P
from air import warmth

Image.MAX_IMAGE_PIXELS = None
OUT = f"{K.BASE}/whole"
GW, GH = 16384, 8192
SCALE, DEEP = .17, 5000.
FIELDS = ("coast", "rugged", "shoal", "cliff", "deep", "high", "chalk", "bank", "stream", "shelf")
step = K.step


def rows(h, a=0, b=None):
    return (np.pi * (.5 - (np.arange(a, h if b is None else b) + .5) / h)).astype(np.float32)


def globe(w, h, a=0, b=None):
    la, lo = cp.meshgrid(cp.asarray(rows(h, a, b)), cp.asarray((np.arange(w) + .5) / w * 2 * np.pi - np.pi, cp.float32), indexing="ij")
    return cp.cos(la) * cp.cos(lo), cp.cos(la) * cp.sin(lo), cp.sin(la), la, lo


def home(p):
    a, b = np.radians(K.HOME)
    return cp.arccos(cp.clip(p[0] * np.cos(a) * np.cos(b) + p[1] * np.cos(a) * np.sin(b) + p[2] * np.sin(a), -1, 1)) * 1500


def lay(a, w, h, r0=0, r1=None, order=1):
    """A map laid on rows r0..r1 of a w x h grid."""
    r1 = h if r1 is None else r1
    H, W = a.shape
    y0, y1 = max(int(r0 / h * H) - 3, 0), min(int(np.ceil(r1 / h * H)) + 3, H)
    q = cp.asarray(np.asarray(a[y0:y1]), cp.float32); q = cp.concatenate([q[:, -2:], q, q[:, :2]], 1)
    y, x = cp.meshgrid((cp.arange(r0, r1, dtype=cp.float32) + .5) / h * H - .5 - y0, (cp.arange(w, dtype=cp.float32) + .5) / w * W + 1.5, indexing="ij")
    return K.map_coordinates(q, cp.stack([y, x]), order=order, mode="nearest")


def smooth(a, km):
    """Gaussian on the globe; a is brought to 2048 x 1024 first."""
    h, w = a.shape; k = h // 1024
    q = np.concatenate([cp.asnumpy(cp.asarray(np.asarray(a[i:i + 128 * k]), cp.float32).reshape(128, k, 1024 * 2, w // 2048).mean((1, 3))) for i in range(0, h, 128 * k)])
    return cp.asnumpy(P.blur(cp.asarray(q), km))


def beds(w, h):
    """The great rivers on a w x h grid: height of their bed, -1 elsewhere; 0 where they hold water."""
    z = np.load(f"{K.BASE}/rivers.npz"); p = z["points"]; f = z["first"]
    q = np.concatenate([[p[a:b, :2], (p[a:b - 1, :2] + p[a + 1:b, :2]) / 2][k] for a, b in zip(f, f[1:]) for k in (0, 1)]); bed = np.concatenate([[p[a:b, 4], np.maximum(p[a:b - 1, 4], p[a + 1:b, 4])][k] for a, b in zip(f, f[1:]) for k in (0, 1)])
    ok = np.concatenate([[np.ones(b - a, bool), np.abs(np.diff(p[a:b, 1])) < 5][k] for a, b in zip(f, f[1:]) for k in (0, 1)]); q, bed = q[ok], bed[ok]
    o = np.full((h, w), -1, np.float32); s = np.argsort(-bed)             # the lowest bed wins
    o[np.clip(((90 - q[s, 0]) / 180 * h).astype(int), 0, h - 1), ((q[s, 1] + 180) / 360 * w).astype(int) % w] = bed[s]
    return o


def ground(w, h, coast=None, rugged=None, high=None, aim=None, low=None, fix=None):
    """Writes everything whole.cpp needs at w x h."""
    r = np.load(f"{K.BASE}/rivers.npz"); c = np.load(f"{K.BASE}/climate.npz"); up, hard, ours = r["up"], r["hard"], r["height"] * P.GAIN
    need = 58.93 * np.clip(warmth(P.lat[:, None], ours), 1, 30); rain = np.repeat(np.repeat(c["rain"], 2, 0), 2, 1); run = rain * np.exp(-need / np.maximum(rain, 1)) / 1000
    bed = beds(w, h)
    f = {k: np.lib.format.open_memmap(f"{OUT}/tmp_{k}.npy", "w+", np.float32, (h, w)) for k in ("h", "up", "run", "hard", "cap", "hold")}
    for a in range(0, h, 1024):
        b = min(a + 1024, h); p = globe(w, h, a, b); n = lambda L, s, o=1: chance.noise(p[:3], L, s, o)
        L_ = lambda q: lay(q, w, h, a, b)
        co, ru, hi = L_(coast), L_(rugged) if rugged is not None else .6, L_(high) if high is not None else 0
        u = L_(up) * cp.clip(1 + .30 * n(15, 21), .5, 1.7)
        u = u + (.05 + .25 * u) * step(.95, 1.5, n(10, 77)) * step(1, 6, co)                       # single hills over the green country, something to head for from anywhere
        u = u * (.30 + .70 * step(0, 9, co + 5 * ru))                                              # lower towards the sea, less so where the coast is rugged
        u = cp.maximum(u, hi * .62 * cp.clip(1 + .5 * n(38, 20), .5, 1.6) * step(-1, 4, co))
        if fix is not None:
            u = cp.clip(u * L_(fix), .012, 1.1)
        u = u * (1 - .8 * (1 - step(3, 9, home(p))))
        hd = cp.clip(L_(hard), .1, 4) ** .6 * cp.exp(-.25 * n(22, 30, 3))
        z = L_(low) if low is not None else cp.maximum(L_(aim), 5) + 25 * n(12, 31, 3)
        g = cp.asarray(bed[a:b]); hold = cp.where(co <= 0, 0, cp.where(g >= 0, g, -1))
        z = cp.where(hold > -.5, hold, cp.maximum(z, .5) + 2.5 * 5000 / h * 2 * n(6e6 / h / 1e3 * 2, 41))
        for k, v in dict(h=z, up=u, run=L_(run), hard=hd, cap=cp.clip(cp.maximum(.28 + .9 * u, 1.1 * hi), .3, .85), hold=hold).items():
            f[k][a:b] = cp.asnumpy(v)
    for k in f:
        f[k].flush(); d = np.lib.format.open_memmap(f"{OUT}/tmp_{k}.npy", "r"); d.tofile(f"{OUT}/{k}.f32"); del d; os.remove(f"{OUT}/tmp_{k}.npy")


def wear(w, h, rounds, keep):
    exe = f"{K.BASE}/whole"
    exe += ".bin"
    if not os.path.exists(exe) or os.path.getmtime(exe) < os.path.getmtime(f"{K.HERE}/whole.cpp"):
        subprocess.run(["g++", "-O3", "-march=native", "-fopenmp", "-std=c++17", "-o", exe, f"{K.HERE}/whole.cpp"], check=True)
    t = time.time(); subprocess.run([exe, str(w), str(h), "1500000", *map(str, (rounds, keep) if rounds else ("floors",)), OUT], check=True)
    print(f"  {w} x {h}: {time.time() - t:.0f} s", flush=True)


def grow(coast, rugged, high, levels):
    """Erosion from coarse to fine; after every level the ground is compared with the planet-wide land all rules were made on, and rises faster or slower where it differs."""
    ours = np.load(f"{K.BASE}/rivers.npz")["height"] * P.GAIN; low = fix = None
    land = (cp.asnumpy(lay(coast, 2048, 1024)) > 0).astype(np.float32); aim = cp.asnumpy(P.blur(cp.asarray(ours * land), 8) / cp.maximum(P.blur(cp.asarray(land), 8), .05)) + 25
    wide = lambda a: cp.asnumpy(P.blur(cp.asarray(a * land), 12) / cp.maximum(P.blur(cp.asarray(land), 12), .03))
    for w, h, rounds, keep in levels:
        ground(w, h, coast, rugged, high, aim, low, fix); wear(w, h, rounds, keep)
        low = np.fromfile(f"{OUT}/h.f32", "<f4").reshape(h, w)
        now = wide(smooth(low, 1)); np.save(f"{OUT}/match.npy", np.clip(wide(aim) / np.maximum(now, 10), .6, 1.6)); q = np.clip(wide(aim) / np.maximum(now, 10), .5, 2.0); fix = np.clip(q * (fix if fix is not None else 1), .15, 5)
        m = land > 0; print(f"    stands at {np.median(now[m] / wide(aim)[m]):.2f} of the planned height, agreement {np.corrcoef(now[m], wide(aim)[m])[0, 1]:.2f}, highest {low.max():.0f} m", flush=True)


def pre():
    s = K.turned(np.load(f"{K.ROOT}/logs/stockMaps/Kerbin/map.npz")["height"])
    b = np.load(f"{K.ROOT}/data/kerbin/biomes.npz"); names = [str(n) for n in b["names"]]
    ice = np.repeat(np.repeat(np.isin(b["index"], [names.index(n) for n in names if "Ice" in n]), 2, 0), 2, 1)
    thin = np.unpackbits(np.load(f"{K.BASE}/rivers.npz")["thin"])[:2048 * 4096].reshape(2048, 4096); thin = np.repeat(np.repeat(thin, 2, 0), 2, 1) > 0
    land = K.soft(cp.asarray((s > 0) | ice | thin, cp.float32), 1.5) > .5
    d = (K.distance_transform_edt(land) - K.distance_transform_edt(~land)).astype(cp.float32) * 1.15       # km, roughly: exact enough for this
    d = cp.asnumpy(d); np.save(f"{OUT}/plain.npy", d)
    grow(d, None, None, ((4096, 2048, 14, 5), (4096, 2048, 10, 5), (8192, 4096, 5, 5)))
    for k in ("h", "area"):
        os.replace(f"{OUT}/{k}.f32", f"{OUT}/pre_{k}.f32")


def places():
    """Middles of squares that cover the globe, those with a shore in them; the space center's own first."""
    n = 118; i = np.arange(n) + .5; la, lo = np.degrees(np.arcsin(1 - 2 * i / n)), (np.degrees(np.pi * (1 + 5 ** .5) * i) + 180) % 360 - 180
    c = np.load(f"{K.BASE}/planet.npz")["coast"]; y, x = np.nonzero(c >= 0); V = cp.asnumpy(P.vec(cp.asarray(P.lat[y], cp.float32), cp.asarray(P.lon[x], cp.float32)))
    T = cp.asnumpy(P.vec(cp.asarray(la, cp.float32), cp.asarray(lo, cp.float32)))
    return [K.HOME] + [(a, b) for a, b, t in zip(la, lo, T) if (V @ t).max() > np.cos(470 / 1500)]


def tile(k):
    K.LAT, K.LON = places()[k]; K.N, K.CX, K.CY, K.SITE = 1600, 0., 0., "ksc" if k == 0 else f"t{k}"; K._seen.clear()
    x, y, f, rugged, more = K.inputs()
    flow = more["flow"]; off = flow["off"] if flow else cp.full(f.shape, 99, cp.float32)
    bank = step(3.5, 1.5, off) * flow["holds"] * step(1., 4., more["sea"]) if flow else 0 * f
    wall = more["cliff"] * (cp.where(flow["holds"] > .5, step(1.5, 5, off), 1) if flow else 1)     # no cliffs along a river
    got = dict(coast=cp.clip(f, -90, 90), rugged=rugged, cliff=wall, bank=bank, stream=cp.minimum(off, 99), **{n: more[n] for n in ("shoal", "deep", "high", "chalk", "shelf")})
    np.savez(f"{OUT}/tiles/{k}.npz", at=np.array([K.LAT, K.LON]), **{n: cp.asnumpy(v).astype(np.float16) for n, v in got.items()})


def coast():
    os.makedirs(f"{OUT}/tiles", exist_ok=True)
    for f in os.listdir(f"{OUT}/tiles"):
        os.remove(f"{OUT}/tiles/{f}")
    n = len(places()); t = time.time(); print(f"  {n} squares")
    run = lambda ks: subprocess.Popen([sys.executable, __file__, "tile", *map(str, ks)], stdout=open(f"{OUT}/tiles.txt", "a"), stderr=subprocess.STDOUT)
    open(f"{OUT}/tiles.txt", "w").close()
    if run([0]).wait():                                                 # first the space center's: how far its shore moves is used by its neighbours
        sys.exit(f"tile 0 failed: {OUT}/tiles.txt")
    if any([p.wait() for p in [run(range(1 + i, n, 3)) for i in range(3)]]):
        sys.exit(f"tiles failed: {OUT}/tiles.txt")
    print(f"  shapes: {time.time() - t:.0f} s", flush=True)
    # every place takes the square whose middle is nearest, neighbours fade into each other over 40 km only: a wide blend would wash out what differs a little, like a river's last bends
    T = [(np.radians(a), np.radians(b)) for a, b in places()]; best = np.empty((GH // 4, GW // 4), np.float32)
    for a in range(0, GH // 4, 256):
        g = globe(GW // 4, GH // 4, a, min(a + 256, GH // 4)); m = None
        for i, (p, l) in enumerate(T):
            q = cp.arccos(cp.clip(g[0] * np.cos(p) * np.cos(l) + g[1] * np.cos(p) * np.sin(l) + g[2] * np.sin(p), -1, 1)) * 1500 - 150 * (i == 0); m = q if m is None else cp.minimum(m, q)
        best[a:a + 256] = cp.asnumpy(m)
    sums = {k: np.zeros((GH, GW), np.float32) for k in FIELDS}; weight = np.zeros((GH, GW), np.float32)
    for k in range(n):
        z = np.load(f"{OUT}/tiles/{k}.npz"); K.LAT, K.LON = map(float, z["at"]); half = 800 * .576
        r = 460 / 1500; a = max(int((.5 - (np.radians(K.LAT) + r) / np.pi) * GH), 0); b = min(int((.5 - (np.radians(K.LAT) - r) / np.pi) * GH) + 1, GH)
        top = min(abs(np.radians(K.LAT)) + r, np.pi / 2 - 1e-3); wide = np.pi if top > np.pi / 2 - .02 else min(np.arcsin(min(np.sin(r) / np.cos(np.radians(K.LAT)), 1)) + .01, np.pi)
        cols = np.arange(int((np.radians(K.LON) - wide) / (2 * np.pi) * GW) + GW // 2, int((np.radians(K.LON) + wide) / (2 * np.pi) * GW) + GW // 2 + 1)[:GW] % GW
        la, lo = cp.meshgrid(cp.asarray(rows(GH, a, b)), cp.asarray((cols + .5) / GW * 2 * np.pi - np.pi, cp.float32), indexing="ij")
        p, d = np.radians(K.LAT), lo - np.radians(K.LON); c = cp.arccos(cp.clip(np.sin(p) * cp.sin(la) + np.cos(p) * cp.cos(la) * cp.cos(d), -1, 1)); q = cp.where(c > 1e-6, c / cp.maximum(cp.sin(c), 1e-6), 1) * 1500
        x, y = q * cp.cos(la) * cp.sin(d), q * (np.cos(p) * cp.sin(la) - np.sin(p) * cp.cos(la) * cp.cos(d))
        near = K.map_coordinates(cp.asarray(np.concatenate([best[:, -2:], best, best[:, :2]], 1)), cp.stack([(cp.arange(a, b, dtype=cp.float32)[:, None] + .5) / 4 - .5 + 0 * x, (cp.asarray(cols, cp.float32)[None] + .5) / 4 + 1.5 + 0 * x]), order=1, mode="nearest")
        w = step(40, 0, c * 1500 - 150 * (k == 0) - near) * step(458, 440, c * 1500); at = cp.stack([(y + half) / .576 - .5, (x + half) / .576 - .5]); w_ = cp.asnumpy(w)
        ix = np.ix_(np.arange(a, b), cols); weight[ix] += w_
        for f in FIELDS:
            sums[f][ix] += cp.asnumpy(K.map_coordinates(cp.asarray(z[f], cp.float32), at, order=1, mode="nearest") * w)
    plain = np.load(f"{OUT}/plain.npy")
    for f in FIELDS:
        o = sums.pop(f)
        for a in range(0, GH, 1024):
            w = weight[a:a + 1024]; rest = cp.asnumpy(cp.clip(lay(plain, GW, GH, a, a + 1024), -90, 90)) if f == "coast" else dict(stream=99., shelf=16., rugged=.6).get(f, 0.)
            o[a:a + 1024] = np.where(w > 1e-3, o[a:a + 1024] / np.maximum(w, 1e-3), rest)
        if f == "coast":                                                # specks that arise where squares meet: ponds under 5 km2, islets under 1.3
            for wet, least in ((True, 14), (False, 4)):
                k, _n = K.label(cp.asarray(o <= 0 if wet else o > 0)); few = (cp.bincount(k.ravel()) < least)[k]; few &= k > 0; o[cp.asnumpy(few)] = .4 if wet else -.4; print(f"  {'ponds' if wet else 'islets'} removed: {int(few.sum())} pixels"); del k, few
                cp.get_default_memory_pool().free_all_blocks()
        np.save(f"{OUT}/{f}.npy", o); del o
    print(f"  laid together: {time.time() - t:.0f} s", flush=True)


def erode():
    q = {k: np.load(f"{OUT}/{k}.npy", mmap_mode="r") for k in ("coast", "rugged", "high")}
    grow(q["coast"], q["rugged"], q["high"], ((4096, 2048, 14, 5), (4096, 2048, 8, 5), (8192, 4096, 5, 5), (GW, GH, 2, 7)))
    os.replace(f"{OUT}/h.f32", f"{OUT}/worn.f32")


def finish():
    q = {k: np.load(f"{OUT}/{k}.npy", mmap_mode="r") for k in FIELDS}
    area, up = np.memmap(f"{OUT}/area.f32", "<f4", "r", shape=(GH, GW)), np.load(f"{K.BASE}/rivers.npz"); water, up = up["points"], up["up"]
    fw = np.memmap(f"{OUT}/floorw.f32", "<f4", "w+", shape=(GH, GW))
    for a in range(0, GH, 1024):                                        # valley floors: the wider the more a river drains; narrow in hard high country
        s = slice(a, a + 1024); A = cp.asarray(area[s]); fw[s] = cp.asnumpy(cp.minimum(230 * cp.maximum(A - 12, 0) ** .30, 3200) * (1 - .6 * step(.15, .5, lay(up, GW, GH, a, a + 1024))) * (cp.asarray(q["coast"][s]) > 0))
    fw.flush(); subprocess.run(["cp", f"{OUT}/worn.f32", f"{OUT}/h.f32"], check=True); wear(GW, GH, 0, 0)
    h = np.memmap(f"{OUT}/h.f32", "<f4", "r", shape=(GH, GW)); o = np.zeros((GH, GW), np.float32); walls = np.zeros((GH, GW), np.float32)
    match = np.load(f"{OUT}/match.npy")
    land = smooth(np.where(np.load(f"{OUT}/coast.npy", mmap_mode="r") > 0, 1, 0).astype(np.float32), 16)
    b = np.load(f"{K.ROOT}/data/kerbin/biomes.npz"); cold = np.isin(b["index"], [i for i, n in enumerate(b["names"]) if "Ice" in str(n)]).astype(np.float32); frost = np.clip(smooth(cold, 9) * 1.5 - .25, 0, 1)
    dome = smooth(np.asarray(h), 40)
    near = smooth((np.asarray(area) > 40).astype(np.float32), 2)
    for a in range(0, GH, 512):
        s = slice(a, a + 512); b = a + 512; g = {k: cp.asarray(np.asarray(v[s]), cp.float32) for k, v in q.items()}; p = globe(GW, GH, a, b); n = lambda L, k, oc=1: chance.noise(p[:3], L, k, oc)
        z, m, base = cp.asarray(np.asarray(h[s])) * lay(match, GW, GH, a, b), g["coast"] * 1e3, home(p); z = cp.where(z > 3300, 3300 + (z - 3300) / (1 + cp.maximum(z - 3300, 0) / 5200), z)      # peaks of real size: 6 to 7 km at most
        rugged, deep_, high, shoal = g["rugged"], g["deep"], g["high"], g["shoal"]
        wall = cp.minimum(g["cliff"] * step(7, .8, g["coast"]), 52 + 400 * step(5, 24, base)); walls[s] = cp.asnumpy(wall)       # a cliff is an edge: the land behind keeps its height; the space center looks out over the sea
        beach = 1 - .92 * rugged; rise = .016 * m + 2.2e-5 * cp.maximum(m - 250, 0) ** 1.75
        cliff = cp.maximum(z, 0) * step(-100, 700, m) + .03 * cp.clip(m, 0, 800)
        dry = beach * cp.minimum(z + .004 * cp.minimum(m, 5000), rise) + (1 - beach) * cliff
        dry = cp.where(wall > 1, cp.maximum(dry, wall * step(-300, 500, m)), dry)
        fj = deep_ * high                                               # fjords: ice cut walls, not where rivers come in
        dry = cp.maximum(dry, fj * step(.30, .55, lay(land, GW, GH, a, b)) * step(.10, .03, lay(near, GW, GH, a, b)) * (780 + 420 * n(13, 55, 2)) * step(-150, 1500, m)) if bool((fj > .5).any()) else dry
        out = cp.maximum(-m, 0); wide = 1e3 * cp.clip(g["shelf"] * (1 + .22 * n(50, 50)), 4, 40) * (1 - .45 * rugged) * cp.clip(lay(land, GW, GH, a, b) * 6, .12, 1)     # shallows: as wide as planet.py says, small round small islands
        shelf = -(.010 * cp.minimum(out, 1500) + .0032 * cp.maximum(out - 1500, 0) * (1 + .3 * n(14, 51))) * (1 + 2.4 * cp.minimum(out / wide, 3) ** 2)                 # deeper and deeper outwards: no rim where they end
        shelf = shelf * (1 + 28 * deep_ * step(0, 700, out)).clip(None, 30); shelf = cp.where(deep_ > .9, cp.maximum(shelf, -480 + .5 * shelf / 30), shelf)
        far = -(2300 + 700 * n(90, 52) + 160 * n(24, 53, 3)) * step(0, 30e3, out - .8 * wide)
        low = cp.minimum(shelf, cp.maximum(shelf, -900) * .4 + far).clip(-4600, 0); low = low * (1 - shoal) + shoal * -cp.minimum(.010 * out + .3, 3.5 + 2.5 * n(6, 54))
        z = cp.where(m > 0, dry, cp.minimum(low, -.3))
        i = lay(frost, GW, GH, a, b); z = cp.where(m > 0, z * (1 - i) + i * (lay(dome, GW, GH, a, b) + 45 * n(60, 61, 3) + 12 * n(9, 62, 2) + 30).clip(35, None) * step(-150, 900, m), z)      # ice hides the ground: a smooth dome
        k = 1 - step(2.4, 6.5, base); z = cp.where(m > 0, z * (1 - k) + k * 64 * step(0, 1500, m), z)
        z = cp.where((g["coast"] > .6), cp.maximum(z, 2.5), cp.where(m > 0, cp.maximum(z, .3), z))
        o[s] = cp.asnumpy(z)
    np.save(f"{OUT}/height.npy", o); np.save(f"{OUT}/wall.npy", walls)
    print(f"  heights {o.min():.0f} to {o.max():.0f} m, land {np.average((o > 0).mean(1), weights=np.cos(rows(GH))):.1%} of the globe")


def save():
    o = np.load(f"{OUT}/height.npy", mmap_mode="r"); d = f"{K.ROOT}/data/kerbin"
    with open(f"{d}/height16k.r16", "wb") as f:
        for a in range(0, GH, 512):
            np.clip(np.round((o[a:a + 512] + DEEP) / SCALE), 0, 65535).astype("<u2").tofile(f)
    m = np.concatenate([np.asarray(o[a:a + 512]).reshape(128, 4, 4096, 4).mean((1, 3)) for a in range(0, GH, 512)])
    Image.fromarray(np.clip(np.round((m + DEEP) / SCALE), 0, 65535).astype(np.uint16)).save(f"{d}/height4k.png")
    print({f: f"{os.path.getsize(f'{d}/{f}') / 1e6:.0f} MB" for f in os.listdir(d)})


def look():
    """The finished planet, flat (planet.png) and as globes (globes.png): biomes, woods, dry grass and snow by climate, light from the north-west."""
    w, h = 4096, 2048; H = np.memmap(f"{K.ROOT}/data/kerbin/height16k.r16", "<u2", "r", shape=(GH, GW))
    z = cp.concatenate([cp.asarray(np.asarray(H[a:a + 512]), cp.float32).reshape(128, 4, w, 4).mean((1, 3)) for a in range(0, GH, 512)]) * SCALE - DEEP
    b = np.load(f"{K.ROOT}/data/kerbin/biomes.npz"); n = [str(q) for q in b["names"]]; c = np.load(f"{K.BASE}/climate.npz"); up = lambda k: lay(c[k], w, h)
    tint = dict(Grasslands=(96, 152, 58), Highlands=(84, 128, 62), Mountains=(124, 118, 104), Shores=(112, 156, 70), Deserts=(222, 200, 148), Badlands=(188, 112, 72), Tundra=(146, 132, 92), Water=(100, 150, 66))
    i = cp.asarray(b["index"]); col = sum((K.soft((i == n.index(k)).astype(cp.float32), 1.2)[None] * cp.asarray(tint.get(k, (236, 242, 248)), cp.float32)[:, None, None] for k in n)) / 255
    ice = K.soft(sum((i == n.index(k)) for k in n if "Ice" in k).astype(cp.float32), 1.2); green = K.soft(sum((i == n.index(k)) for k in ("Grasslands", "Highlands", "Shores", "Water")).astype(cp.float32), 1.2)
    p = globe(w, h); m = cp.clip(up("moist") + .25 * chance.noise(p[:3], 40, 5, 3), 0, 1)
    mix = lambda a, t, k: a + (cp.asarray(t, cp.float32)[:, None, None] - a) * k
    col = mix(col, (.70, .67, .36), green * (1 - m) * .45); col = mix(col, (.15, .34, .13), green * step(.45, .9, m) * (.45 + .35 * step(-.2, .5, chance.noise(p[:3], 26, 6, 4))) * step(up("trees") + 150, up("trees") - 250, z))
    col = mix(col, (.55, .52, .47), step(up("trees"), up("line"), z) * (1 - ice) * .8); col = mix(col, (.95, .97, 1.), cp.maximum(step(up("line") - 150, up("line") + 250, z), ice))
    gx = (cp.roll(z, -1, 1) - cp.roll(z, 1, 1)) / (2 * 2300 * cp.maximum(cp.cos(p[3]), .1)); gy = -cp.gradient(z)[0] / 2300; land = z > 0
    sun = cp.clip((.60 + (gx * .62 - gy * .62) * 3.4) / cp.sqrt(1 + (gx ** 2 + gy ** 2) * 9), .15, 1.15) / .62
    wet = cp.concatenate([(cp.asarray(np.asarray(H[a:a + 512]), cp.float32) * SCALE - DEEP < 0).astype(cp.float32).reshape(128, 4, w, 4).mean((1, 3)) for a in range(0, GH, 512)]); col = mix(col, (.16, .47, .60), step(0, .35, wet) * land * (1 - ice) * .9)      # rivers are narrower than these pixels
    pale = cp.exp(cp.minimum(z, 0) / 38); sea = cp.asarray([.055, .15, .31])[:, None, None] * (1 - pale) + cp.asarray([.20, .62, .66])[:, None, None] * pale
    col = cp.where(land, col * sun, sea); flat = (cp.clip(col, 0, 1) * 255).astype(cp.uint8); Image.fromarray(cp.asnumpy(flat.transpose(1, 2, 0))).save(f"{K.BASE}/planet.png")
    S = 1100; sheet = Image.new("RGB", (4 * S, S), (0, 0, 0))
    for k, (a0, o0) in enumerate(((8, -75), (10, 15), (5, 105), (15, -165))):
        x, y = cp.meshgrid((cp.arange(S) + .5) / S * 2.06 - 1.03, 1.03 - (cp.arange(S) + .5) / S * 2.06); r = cp.hypot(x, y); q = cp.sqrt(cp.maximum(1 - r * r, 0)); a = np.radians(a0)
        la, lo = cp.arcsin(cp.clip(y * np.cos(a) + q * np.sin(a), -1, 1)), np.radians(o0) + cp.arctan2(x, q * np.cos(a) - y * np.sin(a))
        at = cp.stack([(.5 - la / np.pi) * h - .5, ((lo / (2 * np.pi) + .5) % 1) * w - .5]); im = cp.stack([K.map_coordinates(col[c_].astype(cp.float32), at, order=1, mode="wrap") for c_ in range(3)])
        im = im * (.35 + .75 * cp.clip(-.35 * x + .3 * y + .9 * q, 0, 1)) + cp.asarray([.30, .5, .85])[:, None, None] * (1 - q) ** 3 * .5
        sheet.paste(Image.fromarray(cp.asnumpy((cp.clip(cp.where(r < 1, im, 0), 0, 1) * 255).astype(cp.uint8).transpose(1, 2, 0))), (k * S, 0))
    sheet.save(f"{K.BASE}/globes.png")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    if sys.argv[1:2] == ["tile"]:
        for k in sys.argv[2:]:
            tile(int(k)); print("tile", k, flush=True)
            cp.get_default_memory_pool().free_all_blocks()
        sys.exit()
    for s in ("pre", "coast", "erode", "finish", "save", "look") if sys.argv[1:] in ([], ["all"]) else sys.argv[1:]:
        t = time.time(); print(s, flush=True); globals()[s](); print(f"{s}: {time.time() - t:.0f} s", flush=True)
