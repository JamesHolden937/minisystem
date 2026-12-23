#!/usr/bin/env python3
"""Procedural Mun: height (m) and colour maps from stacked craters and lava-flooded basins. Offline prototype, nothing in game reads it.

  .venv/bin/python tools/procMun.py [--w 4096] [--seed 1]   -> logs/procMun/mun.npz (height, color; row 0 = north, lon -180 left)

Order, oldest first: rolling highlands, giant basins, old craters, maria (lava fills the low ground of some basins), young craters, rays.
Crater shapes follow lunar measurements (Pike 1977); Mun's surface gravity equals the Moon's, so the simple/complex transition is kept.
"""
import argparse
import os
import time

import cupy as cp
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = 500e3                 # Mun radius at x2.5, m
DENSITY = 0.07            # craters wider than D km, per km2: DENSITY * D^-2 (lunar highlands are about 0.05)
D_MIN, D_MAX = 2.5, 150.  # km; wider ones are the hand-counted basins below
BASINS = 14
BIG = 170                  # extra craters 25-130 km: a pure power law leaves too few landmarks
H_LO, H_HI = 4030., 20630.   # lowest and highest point, m above the radius: the current Mun's (x2.5)
DEEPEN = 1.7               # crater depth and rim over the lunar values, so they read in game
OLD = 0.65                # share of craters formed before the maria


def noise3(x, y, z, seed):
    """Value noise on 3D points (cupy), -1..1: no seam or pole pinching on the sphere."""
    xi, yi, zi = cp.floor(x), cp.floor(y), cp.floor(z)
    fx, fy, fz = x - xi, y - yi, z - zi
    fx, fy, fz = (f * f * (3 - 2 * f) for f in (fx, fy, fz))
    xi, yi, zi = (a.astype(cp.int32) for a in (xi, yi, zi))

    def h(i, j, k):
        n = (xi + i) * 374761393 + (yi + j) * 668265263 + (zi + k) * 1440662683 + ((seed * 1274126177 + 2**31) % 2**32 - 2**31)     # int32 wrap
        n =(n ^ (n >> 13)) * 1103515245
        return ((n ^ (n >> 16)) & 0xffff).astype(cp.float32) / 32767.5 - 1

    def lerp(a, b, t):
        return a + (b - a) * t
    return lerp(lerp(lerp(h(0, 0, 0), h(1, 0, 0), fx), lerp(h(0, 1, 0), h(1, 1, 0), fx), fy),
                lerp(lerp(h(0, 0, 1), h(1, 0, 1), fx), lerp(h(0, 1, 1), h(1, 1, 1), fx), fy), fz)


class Grid:
    def __init__(self, w):
        self.w, self.h = w, w // 2
        lat = np.pi / 2 - (np.arange(self.h) + 0.5) * np.pi / self.h
        lon = (np.arange(w) + 0.5) * 2 * np.pi / w - np.pi
        self.clat, self.slat = np.cos(lat).astype(np.float32), np.sin(lat).astype(np.float32)
        self.clon, self.slon = np.cos(lon).astype(np.float32), np.sin(lon).astype(np.float32)

    def fbm(self, freq, octaves, seed, gain=0.55):
        """fBm over the whole map; freq = features per radius. Returns numpy, roughly -1..1."""
        out = np.empty((self.h, self.w), np.float32)
        clon, slon = cp.asarray(self.clon), cp.asarray(self.slon)
        for r0 in range(0, self.h, 256):
            cl = cp.asarray(self.clat[r0:r0 + 256])[:, None]
            x, y = cl * clon, cl * slon
            z = cp.broadcast_to(cp.asarray(self.slat[r0:r0 + 256])[:, None], x.shape)
            acc, amp, tot, f = 0, 1.0, 0, freq
            for o in range(octaves):
                acc = acc + amp * noise3(x * f + 17.1 * o, y * f + 5.3 * o, z * f + 29.7 * o, seed + o)
                tot += amp
                amp *= gain
                f *= 2.03
            out[r0:r0 + 256] = cp.asnumpy(acc / tot)
        return out

    def patch(self, lat, lon, ang):
        """Pixels within angle ang of (lat, lon): index, angular distance and azimuth. Exact on the sphere."""
        r0 = max(0, int((np.pi / 2 - lat - ang) / np.pi * self.h))
        r1 = min(self.h, int((np.pi / 2 - lat + ang) / np.pi * self.h) + 2)
        if abs(lat) + ang >= np.pi / 2:
            cols = np.arange(self.w)
        else:
            d = np.arcsin(np.sin(ang) / np.cos(lat))
            c = (lon + np.pi) / (2 * np.pi) * self.w
            n = d / (2 * np.pi) * self.w + 2
            cols = np.arange(int(c - n), int(c + n) + 1) % self.w
        cl, sl = self.clat[r0:r1, None], self.slat[r0:r1, None]
        cdl = self.clon[cols] * np.float32(np.cos(lon)) + self.slon[cols] * np.float32(np.sin(lon))
        sdl = self.slon[cols] * np.float32(np.cos(lon)) - self.clon[cols] * np.float32(np.sin(lon))
        sc, cc = np.float32(np.sin(lat)), np.float32(np.cos(lat))
        east = cl * sdl
        north = sl * cc - cl * sc * cdl
        up = sl * sc + cl * cc * cdl
        dist = np.arctan2(np.hypot(east, north), up)
        return np.ix_(np.arange(r0, r1), cols), dist, np.arctan2(north, east)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def crater(g, H, A, rough, fine, rng, lat, lon, D, fresh, rays=False):
    """Stamp one crater of rim diameter D (km). fresh: 1 = just formed, 0.25 = nearly erased."""
    rad = D * 500 / R
    reach = 2.6
    idx, dist, az = g.patch(lat, lon, min(rad * reach * 1.15, np.pi))
    # irregular outline: low harmonics round the rim, plus noise
    wob = sum(rng.normal(0, 0.05 / k ** 0.7) * np.cos(k * az + rng.uniform(0, 6.3)) for k in range(2, 7))
    n = rough[idx]
    r = dist / rad * (1 + wob + 0.07 * n)
    simple = D < 15
    depth = (0.196 * D ** 1.01 if simple else 1.044 * D ** 0.301) * 1000
    rim = (0.036 * D ** 1.014 if simple else 0.236 * D ** 0.399) * 1000
    if D > 150:                       # basins relax: shallow and broad
        depth, rim = 4200 * (D / 300) ** 0.2, 900
    depth *= DEEPEN * (0.35 + 0.65 * fresh)
    rim *= DEEPEN * (0.4 + 0.6 * fresh)
    floor = rim - depth               # relative to the surrounding ground
    if simple:
        inner = floor + (rim - floor) * np.minimum(r, 1) ** 2
    else:
        fr = 0.45 if D < 80 else 0.6  # flat floor radius
        t = np.clip((r - fr) / (1 - fr), 0, 1)
        steps = t * 3 + 0.5 * n
        terr = (np.floor(steps) + smooth(0.55, 1.0, steps - np.floor(steps))) / 3
        t = np.clip(t + 0.7 * fresh * (terr - t), 0, 1)
        inner = floor + (rim - floor) * t ** 2.0 + 0.04 * depth * n * (t < 0.05)
        if 20 < D <= 150:             # central peak
            inner += 0.22 * depth * fresh * np.exp(-(r / 0.13) ** 2) * (1 + 0.8 * n)
        if D > 150:                   # inner peak ring
            inner += 0.25 * depth * np.exp(-((r - 0.45) / 0.07) ** 2) * np.clip(0.6 + 1.5 * n, 0, 1.5)
    if not simple:                    # a sharp crest reads better than the measured profile alone
        inner += 0.5 * rim * np.exp(-((r - 1) / 0.09) ** 2)
        rim *= 1.5
    outer = rim * np.maximum(r, 1) ** -3.0 * (1 - smooth(1.8, reach, r)) * (1 + 0.5 * n)
    if D > 8:                         # hummocky ejecta and secondaries
        outer += np.minimum(0.3 * rim, 220) * fine[idx] * np.exp(-((r - 1.35) / 0.45) ** 2)
    prof = np.where(r < 1, inner, outer).astype(np.float32)
    # a young crater erases what was there: pull the ground towards its local mean inside the rim
    erase = (1 - smooth(0.9, 1.5, r)) * (0.25 + 0.6 * fresh)
    core = dist < rad * 1.2
    base = H[idx][core].mean() if core.any() else H[idx].mean()
    H[idx] = H[idx] + erase * (base - H[idx]) + prof
    bright = max(fresh - 0.7, 0) / 0.3
    if bright:
        A[idx] += 45 * bright * np.exp(-((r - 1) / 0.6) ** 2)
    if rays:
        ridx, d2, az2 = g.patch(lat, lon, min(rad * 14, np.pi))
        q = d2 / rad
        streak = sum(np.cos(k * az2 + rng.uniform(0, 6.3)) * rng.uniform(0.3, 1) for k in (5, 9, 14, 23, 37)) / 2.2
        v = np.clip(streak - 0.1, 0, 1) * np.clip(1 - q / 14, 0, 1) ** 1.3 * smooth(0.9, 1.6, q)
        A[ridx] += 105 * v * np.clip(0.8 + rough[ridx], 0, 2) + 30 * np.exp(-((q - 1.2) / 0.9) ** 2)


def sizes(rng, n, dmin, dmax):
    """Diameters from N(>D) ~ D^-2, truncated."""
    return (dmin ** -2 - rng.random(n) * (dmin ** -2 - dmax ** -2)) ** -0.5


def places(rng, n):
    return np.arcsin(rng.uniform(-1, 1, n)), rng.uniform(-np.pi, np.pi, n)


def build(w=4096, seed=1):
    rng = np.random.default_rng(seed)
    g = Grid(w)
    t0 = time.time()
    H = 9000 * g.fbm(1.3, 4, seed + 10, gain=0.5) + 2600 * g.fbm(5, 7, seed + 20, gain=0.6)
    ridge = 1 - 2 * np.abs(g.fbm(22, 5, seed + 80, gain=0.6))      # massifs and troughs ~20 km apart
    hill = g.fbm(2.5, 4, seed + 90)                                 # where the ground is rugged
    H += 1100 * (ridge - ridge.mean()) * np.clip(0.55 + 2 * hill, 0.1, 1.4)
    A = 138 + 38 * g.fbm(3, 7, seed + 30, gain=0.65) + 16 * g.fbm(30, 5, seed + 40, gain=0.7) + 10 * ridge
    rough = g.fbm(60, 5, seed + 50, gain=0.65) * 1.8
    warp = g.fbm(5, 6, seed + 60)
    fine = g.fbm(250, 3, seed + 70, gain=0.7)

    # giant basins, more of them filled on one side (lon 0)
    basins = []
    for i in range(BASINS):
        lat, lon = places(rng, 1)
        D = float(sizes(rng, 1, 130, 520)[0]) if i > 1 else (560, 420)[i]
        if i < 4:   # the big filled ones, placed on the near side
            lat, lon = rng.uniform(-0.6, 0.8, 1), rng.uniform(-1.1, 1.1, 1)
        basins.append((float(lat[0]), float(lon[0]), D))
    for b in basins:
        crater(g, H, A, rough, fine, rng, b[0], b[1], b[2], rng.uniform(0.5, 0.75))

    area = 4 * np.pi * (R / 1000) ** 2
    n = int(DENSITY * area * (D_MIN ** -2 - D_MAX ** -2))
    D = sizes(rng, n, D_MIN, D_MAX)
    lat, lon = places(rng, n)
    fresh = 0.2 + 0.8 * rng.random(n) ** 2.5
    nold = int(n * OLD)
    # the big ones, spread through both ages
    blat2, blon2 = places(rng, BIG)
    for i, d in enumerate(sizes(rng, BIG, 25, 130)):
        at = int(rng.integers(0, n + 1))
        D, lat, lon = np.insert(D, at, d), np.insert(lat, at, blat2[i]), np.insert(lon, at, blon2[i])
        fresh = np.insert(fresh, at, rng.uniform(0.45, 1))
        nold += at <= nold
    n += BIG
    for i in range(nold):
        crater(g, H, A, rough, fine, rng, lat[i], lon[i], D[i], min(fresh[i], 0.6))

    # maria: lava rises to one level inside a basin, with a ragged shore
    mare = np.zeros_like(H)
    for k, (blat, blon, bD) in enumerate(basins):
        near = abs(blon) < 1.7
        if not (k < 4 or (near and rng.random() < 0.6) or rng.random() < 0.1):
            continue
        idx, dist, _ = g.patch(blat, blon, min(bD * 500 / R * 1.7, np.pi))
        q = dist / (bD * 500 / R) * (1 + 0.55 * warp[idx])
        inside = dist < bD * 500 / R * 0.8
        level = np.percentile(H[idx][inside], 72)
        lava = smooth(120, -120, H[idx] - level) * (1 - smooth(1.0, 1.25, q))
        H[idx] = H[idx] + lava * (level + 90 * warp[idx] + 12 * rough[idx] - H[idx])
        mare[idx] = np.maximum(mare[idx], lava)
    A += mare * (80 + 45 * warp + 14 * rough - A)

    for i in range(nold, n):
        crater(g, H, A, rough, fine, rng, lat[i], lon[i], D[i], fresh[i])
    # a few very young craters with rays
    for _ in range(16):
        la, lo = places(rng, 1)
        crater(g, H, A, rough, fine, rng, float(la[0]), float(lo[0]), float(rng.uniform(10, 55)), 1.0, rays=True)

    H += (130 * fine + 70 * rough) * (1 - 0.85 * mare)
    k = (H_HI - H_LO) / (H.max() - H.min())
    print(f"height scaled x{k:.2f} to the current range")
    H = H_LO + (H - H.min()) * k
    print(f"{n} craters + {BASINS} basins in {time.time() - t0:.0f} s; height {H.min():.0f} .. {H.max():.0f} m")
    tint = np.array([1.0, 0.985, 0.955], np.float32)
    color = np.clip(A[..., None] * tint, 0, 255).astype(np.uint8)
    return H.astype(np.float32), color


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--w", type=int, default=4096)
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    H, color = build(a.w, a.seed)
    os.makedirs(f"{ROOT}/logs/procMun", exist_ok=True)
    np.savez(f"{ROOT}/logs/procMun/mun.npz", height=H, color=color)
