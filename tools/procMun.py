#!/usr/bin/env python3
"""Procedural Mun: height (m) and colour maps from stacked craters and lava-flooded basins. Offline prototype, nothing in game reads it.

  .venv/bin/python tools/procMun.py [--w 4096] [--seed 1]   -> logs/procMun/mun.npz (height, color; row 0 = north, lon -180 left)

Order, oldest first: highlands, one huge far-side basin, the great sea's lowland, multi-ring basins, old craters, lava (seas fill the low
ground, so old rims survive as ghost rings and islands), wrinkle ridges, domes, rilles, young craters and their secondaries, chains, rays.
--seed moves and reshapes everything.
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
BIG = 150                  # extra craters 25-130 km: a pure power law leaves too few landmarks
H_LO, H_MID, H_HI = 4030., 11000., 20630.   # limits and median, m above the radius: about the current Mun's (x2.5)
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


def ring_noise(rng, n=360, smoothing=2):
    """A random periodic function of azimuth, 0..1; returns f(az)."""
    v = rng.random(n)
    for _ in range(smoothing):
        v = (v + np.roll(v, 1) + np.roll(v, -1)) / 3
    v = (v - v.min()) / (v.max() - v.min())
    xp = np.linspace(-np.pi, np.pi, n, endpoint=False)
    return lambda az: np.interp(az, xp, v, period=2 * np.pi).astype(np.float32)


def offset(lat, lon, bearing, ang):
    """The point ang radians from (lat, lon) towards bearing (anticlockwise from east, like patch())."""
    north, east = np.sin(bearing), np.cos(bearing)
    la = np.arcsin(np.clip(np.sin(lat) * np.cos(ang) + np.cos(lat) * np.sin(ang) * north, -1, 1))
    lo = lon + np.arctan2(east * np.sin(ang) * np.cos(lat), np.cos(ang) - np.sin(lat) * np.sin(la))
    return float(la), float((lo + np.pi) % (2 * np.pi) - np.pi)


class Mun:
    def __init__(self, w, seed):
        self.rng = np.random.default_rng(seed)
        self.g = g = Grid(w)
        self.seed = seed * 1000
        f = self.noise
        self.rough = f(60, 5, 50, 0.65) * 1.8
        self.fine = f(250, 3, 70, 0.7)
        self.warp = f(5, 6, 60, 0.6) * 1.6
        self.warp2 = f(18, 5, 65, 0.6) * 1.6
        lon = np.arctan2(g.slon, g.clon)[None, :]
        nearside = (g.clat[:, None] * np.cos(lon)).astype(np.float32)
        # highlands: thicker crust on the far side; terrain provinces from rugged massifs to smooth plains
        H = 6500 * f(1.3, 4, 10, 0.5) + 2200 * f(5, 7, 20) - 1400 * nearside
        ridge = 1 - 2 * np.abs(f(20, 5, 80, 0.6))
        rugged = np.clip(0.45 + 2.8 * f(2.6, 5, 90), 0, 1.5)
        H += 1300 * (ridge - ridge.mean()) * rugged
        ridge2 = 1 - np.abs(f(8, 4, 85, 0.5))
        H += 1800 * (ridge2 ** 3 - (ridge2 ** 3).mean()) * np.clip(3 * f(3, 3, 95), 0, 1)     # mountain chains
        self.H = H.astype(np.float32)
        self.smoothing = np.clip(1 - rugged, 0, 1)
        self.A = (152 + 34 * f(2.5, 7, 30, 0.65) + 16 * f(30, 5, 40, 0.7) + 9 * ridge).astype(np.float32)
        self.T = f(3.5, 5, 45, 0.6) * 0.8      # hue: -1 bluish .. 1 brown
        self.mare = np.zeros_like(self.H)

    def noise(self, freq, octaves, seed, gain=0.55):
        return self.g.fbm(freq, octaves, self.seed + seed, gain)

    # ---- craters ----
    def crater(self, lat, lon, D, fresh, ell=1.0, axis=0.0, flooded=False, fractured=False, dark_halo=False):
        """Stamp one crater of rim diameter D (km). fresh: 1 = just formed, 0.2 = nearly erased. ell > 1 stretches it along axis."""
        g, H, A, rng = self.g, self.H, self.A, self.rng
        rad = D * 500 / R
        reach = 2.6
        idx, dist, az = g.patch(lat, lon, min(rad * reach * 1.2 * ell, np.pi))
        wob = sum(rng.normal(0, 0.055 / k ** 0.7) * np.cos(k * az + rng.uniform(0, 6.3)) for k in range(2, 8))
        n = self.rough[idx]
        r = dist / rad * (1 + wob + 0.045 * n)
        if ell != 1:
            r = r * np.sqrt((np.cos(az - axis) / ell) ** 2 + (np.sin(az - axis) * ell ** 0.4) ** 2)
        simple = D < 15
        depth = (0.196 * D ** 1.01 if simple else 1.044 * D ** 0.301) * 1000
        rim = (0.036 * D ** 1.014 if simple else 0.236 * D ** 0.399) * 1000
        depth *= DEEPEN * (0.25 + 0.75 * fresh) * rng.uniform(0.75, 1.2)
        rim *= DEEPEN * (0.3 + 0.7 * fresh)
        floor = rim - depth
        if simple:
            power = rng.uniform(1.7, 2.8)
            inner = floor + (rim - floor) * np.minimum(r, 1) ** power
        else:
            fr = rng.uniform(0.38, 0.55) if D < 60 else rng.uniform(0.55, 0.72)
            t = np.clip((r - fr) / (1 - fr), 0, 1)
            steps = t * rng.integers(2, 5) + 0.6 * n
            k = steps.max() if steps.max() > 1 else 1
            terr = (np.floor(steps) + smooth(0.55, 1.0, steps - np.floor(steps))) / max(np.floor(k), 1)
            t = np.clip(t + 0.65 * fresh * (np.clip(terr, 0, 1) - t), 0, 1)
            inner = floor + (rim - floor) * t ** 2.0 + 0.06 * depth * n * (t < 0.05)
            if 18 < D:
                style = rng.random()
                if style < 0.55:          # one central peak
                    inner += 0.34 * depth * np.exp(-(r / 0.13) ** 2) * np.clip(1 + 1.2 * n, 0, 2)
                elif style < 0.75:        # a cluster or a short range of peaks
                    a = rng.uniform(0, 6.3)
                    x, y = r * np.cos(az - a), r * np.sin(az - a)
                    inner += 0.22 * depth * np.exp(-(x / 0.28) ** 2 - (y / 0.08) ** 2) * np.clip(0.8 + 1.8 * n, 0, 2)
                elif style < 0.85 and D > 35:    # peak ring
                    inner += 0.2 * depth * np.exp(-((r - 0.42) / 0.07) ** 2) * np.clip(0.7 + 1.5 * n, 0, 1.6)
        if not simple:
            inner += 0.55 * rim * np.exp(-((r - 1) / 0.09) ** 2)
            rim *= 1.55
        if fractured:                      # cracked, uplifted floor
            crack = np.abs(self.warp2[idx] * 2.5 + self.rough[idx] * 0.25)
            inner += np.where(r < 0.75, 0.25 * depth - 500 * np.exp(-(crack / 0.12) ** 2), 0)
        outer = rim * np.maximum(r, 1) ** -3.0 * (1 - smooth(1.8, reach, r)) * (1 + 0.5 * n)
        if D > 8:
            outer += np.minimum(0.3 * rim, 220) * self.fine[idx] * np.exp(-((r - 1.35) / 0.45) ** 2)
        if D > 35 and fresh > 0.4:        # radial ejecta ridges
            streaks = ring_noise(rng, 240, 1)
            outer += 0.35 * rim * fresh * (streaks(az + 0.12 * self.warp2[idx]) - 0.5) * np.exp(-((r - 1.5) / 0.5) ** 2) * (r > 1)
        prof = np.where(r < 1, inner, outer).astype(np.float32)
        erase = (1 - smooth(0.9, 1.5, r)) * (0.2 + 0.65 * fresh)
        core = dist < rad * 1.2
        base = H[idx][core].mean() if core.any() else H[idx].mean()
        new = H[idx] + erase * (base - H[idx]) + prof
        inside = 1 - smooth(0.85, 1.0, r)
        if flooded:                        # lava came up through the floor
            level = base + floor + depth * rng.uniform(0.3, 0.6)
            lava = smooth(60, -60, new - level) * inside
            new = new + lava * (level - new)
            A[idx] += lava * (rng.uniform(88, 122) - A[idx])
            self.mare[idx] = np.maximum(self.mare[idx], lava)
        else:                              # fresh impact wipes the lava it hits and brings up brighter rock
            self.mare[idx] *= 1 - inside * 0.8 * (D > 8)
            A[idx] += inside * fresh * 0.6 * (A[idx] < 110) * (125 - A[idx])
        H[idx] = new
        bright = max(fresh - 0.65, 0) / 0.35
        if dark_halo:
            A[idx] -= 38 * np.exp(-((r - 1.2) / 0.9) ** 2)
        elif bright:
            A[idx] += 34 * bright * np.exp(-(np.maximum(r - 0.8, 0) / 0.9) ** 2) * np.clip(1 + 1.2 * n + self.fine[idx], 0.2, 2)

    def rays(self, lat, lon, D, strength=1.0, reach=14, oblique=None):
        """Bright ray system: uneven in direction and length, broken into blotches; oblique = bearing with no rays (low-angle impact)."""
        rng = self.rng
        rad = D * 500 / R
        idx, dist, az = self.g.patch(lat, lon, min(rad * reach, np.pi))
        q = dist / rad
        wide, thin, long_ = ring_noise(rng, 90, 1), ring_noise(rng, 360, 1), ring_noise(rng, 60, 1)
        a = az + 0.05 * self.warp2[idx]
        streak = np.clip(wide(a) * 1.2 + thin(a) * 1.0 - 1.0, 0, 1)
        length = reach * (0.25 + 0.75 * long_(a) ** 2)
        v = streak * np.clip(1 - q / length, 0, 1) ** 0.9 * smooth(0.9, 1.8, q)
        v *= np.clip(0.75 + 0.8 * self.rough[idx] + 0.8 * self.fine[idx], 0, 1.6)
        halo = 35 * np.exp(-((q - 1.2) / 1.0) ** 2)
        if oblique is not None:
            keep = smooth(0.3, 1.0, np.abs(np.angle(np.exp(1j * (az - oblique)))))
            v, halo = v * keep, halo * (0.4 + 0.6 * keep)
        self.A[idx] += (165 * v + 0.7 * halo) * strength

    def secondaries(self, lat, lon, D):
        """Clumps and radial chains of small craters thrown out by a big impact."""
        rng = self.rng
        rad = D * 500 / R
        for _ in range(rng.integers(10, 18)):
            b, q = rng.uniform(0, 6.3), rng.uniform(1.7, 3.8)
            for j in range(rng.integers(2, 8)):
                la, lo = offset(lat, lon, b + rng.normal(0, 0.03), rad * (q + 0.16 * j))
                self.crater(la, lo, float(max(2.5, D * rng.uniform(0.025, 0.06))), 0.6, ell=rng.uniform(1.2, 2), axis=b)

    # ---- basins and seas ----
    def basin(self, lat, lon, D, age, rings=(1.0,), sculpt=True):
        """A giant impact: deep floor, one or more broken mountain rings, radial furrows (the grooves round Imbrium)."""
        rng, H = self.rng, self.H
        rad = D * 500 / R
        idx, dist, az = self.g.patch(lat, lon, min(rad * 2.8, np.pi))
        r = dist / rad * (1 + 0.16 * self.warp[idx] + 0.05 * self.warp2[idx])
        depth = 5200 * (D / 300) ** 0.35 * age
        prof = -depth * (1 - smooth(0.35, 1.05, r))
        massif = np.clip(0.7 + 1.3 * self.warp2[idx] + 0.6 * self.rough[idx], 0.1, 1.7)
        peaks = 1 - np.abs(self.rough[idx])
        for i, ring in enumerate(rings):
            height = 4600 * age * (D / 400) ** 0.3 * (1.0 if ring == 1.0 else 0.65)
            x = r - ring
            prof += height * np.exp(-(x / np.where(x < 0, 0.04, 0.13 if ring >= 1 else 0.08)) ** 2) * massif * (0.7 + 0.6 * peaks ** 3)
            self.A[idx] += (20 * age * np.exp(-((r - ring) / 0.07) ** 2) * massif).astype(np.float32)
        if sculpt:
            furrow = ring_noise(rng, 200, 1)
            f = furrow(az + 0.09 * self.warp2[idx]) - 0.5
            prof += 3000 * age * f * smooth(0.95, 1.2, r) * (1 - smooth(1.4, 2.6, r)) * np.clip(0.6 + self.warp[idx], 0, 1.3)
        blanket = smooth(0.95, 1.1, r) * (1 - smooth(1.5, 2.5, r))
        prof += blanket * (500 * age * (D / 400) ** 0.3 + 380 * self.rough[idx] * age)
        H[idx] += prof.astype(np.float32)

    def sea(self, blobs, depth, fill, tone, hue):
        """An irregular lowland made of overlapping discs; returns it to be flooded later."""
        H = self.H
        q = np.full(H.shape, 9, np.float32)
        for lat, lon, rad in blobs:
            idx, dist, _ = self.g.patch(lat, lon, min(rad * 2.2, np.pi))
            q[idx] = np.minimum(q[idx], dist / rad)
        q *= 1 + 0.42 * self.warp + 0.22 * self.warp2
        H -= (depth * smooth(1.3, 0.45, q)).astype(np.float32)
        return q, fill, tone, hue

    def flood(self, q, fill, tone, hue):
        """Lava rises to one level over the lowland q < 1.15; higher ground stays as islands, capes and ghost rims."""
        H = self.H
        area = q < 0.95
        level = np.percentile(H[area][::7], fill)
        lava = smooth(70, -70, H - level + 110 * self.rough + 60 * self.fine) * (1 - smooth(1.05, 1.2, q))
        H += (lava * (level + 70 * self.warp + 14 * self.rough - H)).astype(np.float32)
        self.mare[:] = np.maximum(self.mare, lava)
        # successive flows of different tone and colour
        flows = self.noise(7, 6, 300 + int(tone), 0.62)
        shade = tone + 30 * smooth(0.02, 0.10, flows) - 14 * smooth(0.04, 0.12, -flows) + 22 * self.warp2 + 10 * self.rough
        self.A += (lava * (shade - self.A)).astype(np.float32)
        self.T += (lava * (hue + 1.2 * flows - self.T)).astype(np.float32)

    # ---- lines and small volcanics ----
    def line(self, lat, lon, bearing, length, width, depth, wander, mare_only=False):
        """Groove (depth > 0) or ridge along a walk on the sphere; length and width in km. wander = turn per step, radians."""
        rng = self.rng
        step = max(width * 0.5, 1.0) * 1000 / R
        n = int(length * 1000 / R / step) + 1
        out = {}
        turn = 0.0
        for i in range(n):
            turn = 0.85 * turn + rng.normal(0, wander)
            bearing += turn
            lat, lon = offset(lat, lon, bearing, step)
            taper = min(1, 3 * min(i, n - i) / n + 0.15)
            rows, cols = self.g.patch(lat, lon, width * 1000 / R * 1.6)[0]
            _, dist, _ = self.g.patch(lat, lon, width * 1000 / R * 1.6)
            prof = (np.exp(-(dist / (width * 500 / R)) ** 2) * taper).astype(np.float32)
            for a, row in enumerate(rows[:, 0]):
                for b, col in enumerate(cols[0]):
                    if prof[a, b] > out.get((row, col), 0.05):
                        out[(row, col)] = prof[a, b]
        if not out:
            return
        rr, cc = np.array(list(out.keys())).T
        v = np.array(list(out.values()), np.float32)
        if mare_only:
            v = v * self.mare[rr, cc]
        self.H[rr, cc] -= depth * v
        self.A[rr, cc] += 12 * v * np.sign(depth)

    def mare_points(self, count):
        """Random points lying on lava."""
        g, rng = self.g, self.rng
        pts = []
        for _ in range(count * 60):
            la, lo = (float(a[0]) for a in places(rng, 1))
            if self.mare[min(int((np.pi / 2 - la) / np.pi * g.h), g.h - 1), int((lo + np.pi) / (2 * np.pi) * g.w) % g.w] > 0.8:
                pts.append((la, lo))
                if len(pts) == count:
                    break
        return pts

    def swirl(self, lat, lon, D):
        rad = D * 500 / R
        idx, dist, az = self.g.patch(lat, lon, rad * 3)
        r = dist / rad
        a = self.rng.uniform(0, 6.3)
        across = r * np.sin(az - a) * 2.2 + 2.5 * self.warp[idx] + 0.8 * self.warp2[idx]
        bands = np.sin(3 * across)
        self.A[idx] += (48 * smooth(0.2, 1.0, bands) * np.exp(-(r / 1.3) ** 2)).astype(np.float32)


def sizes(rng, n, dmin, dmax):
    """Diameters from N(>D) ~ D^-2, truncated."""
    return (dmin ** -2 - rng.random(n) * (dmin ** -2 - dmax ** -2)) ** -0.5


def places(rng, n):
    return np.arcsin(rng.uniform(-1, 1, n)), rng.uniform(-np.pi, np.pi, n)


def build(w=4096, seed=1):
    t0 = time.time()
    m = Mun(w, seed)
    rng = m.rng
    U = rng.uniform
    deg = np.radians

    # one enormous old basin on the far side
    m.basin(deg(U(-50, -15)), deg(U(120, 200) - 360 * 0), U(850, 1000), 0.8, rings=(1.0,), sculpt=False)
    # the great sea: a chain of discs wandering over the near side
    lat, lon = deg(U(5, 30)), deg(U(-60, -20))
    blobs, bearing = [(lat, lon, U(0.5, 0.62))], U(-2.2, -0.9)
    for _ in range(5):
        bearing += U(-0.9, 0.9)
        lat, lon = offset(lat, lon, bearing, U(0.35, 0.55))
        blobs.append((lat, lon, U(0.22, 0.48)))
    seas = [m.sea(blobs, 4200, 74, 80, 0.15)]
    # smaller seas of their own
    for _ in range(4):
        la, lo = deg(U(-55, 60)), deg(U(-100, 140))
        seas.append(m.sea([(la, lo, U(0.12, 0.27))], 2600, U(55, 75), U(68, 96), U(-0.7, 0.8)))
    # multi-ring basins, the young ones flooded in the middle
    rings = [(deg(U(20, 45)), deg(U(-5, 30)), U(430, 540), 1.0, (0.5, 1.0, 1.38), True),     # the great mare basin
             (deg(U(-35, -5)), deg(U(-150, -95)), U(430, 520), 1.15, (0.45, 0.72, 1.0, 1.4), False),  # bull's eye
             (deg(U(-10, 25)), deg(U(50, 85)), U(240, 300), 0.9, (1.0,), True)]
    for _ in range(9):
        la, lo = places(rng, 1)
        rings.append((float(la[0]), float(lo[0]), float(sizes(rng, 1, 150, 340)[0]), U(0.45, 0.8), (1.0,), False))
    for i, (la, lo, D, age, rr, filled) in enumerate(rings):
        if i > 1:
            m.basin(la, lo, D, age, rings=rr, sculpt=i < 5)
    for i, (la, lo, D, age, rr, filled) in enumerate(rings):
        rad = D * 500 / R
        if i == 1:     # only the centre and one trough of the bull's eye
            idx, dist, _ = m.g.patch(la, lo, rad * 1.4)
            rr_ = dist / rad * (1 + 0.16 * m.warp[idx] + 0.05 * m.warp2[idx])     # the same warp as the rings
            q = np.full(m.H.shape, 9, np.float32)
            q[idx] = np.minimum(rr_ / 0.34, np.abs(rr_ - 0.86) / 0.11) + 0.3 * np.abs(m.warp2[idx])
            for other, *_ in seas:          # no other sea may drown the rings
                other[idx] = np.where(rr_ < 1.3, 9, other[idx])
            seas.append((q, 62, 70, -0.3))
        elif filled or (abs(lo) < 1.8 and rng.random() < 0.45):
            seas.append(m.sea([(la, lo, rad * (0.85 if i == 0 else 0.6))], 700, 82 if filled else 60, U(70, 92), U(-0.6, 0.6)))

    area = 4 * np.pi * (R / 1000) ** 2
    n = int(DENSITY * area * (D_MIN ** -2 - D_MAX ** -2))
    D = sizes(rng, n, D_MIN, D_MAX)
    D[:BIG] = sizes(rng, BIG, 25, 130)
    rng.shuffle(D)
    lat, lon = places(rng, n)
    fresh = 0.15 + 0.85 * rng.random(n) ** 2.5
    fresh = np.where((D > 25) & (fresh < 0.9), U(0.2, 1, n), fresh)
    nold = int(n * OLD)

    def stamp(i, f):
        d = float(D[i])
        k = rng.random()
        ell = U(1.25, 1.8) if k < 0.04 else 1.0
        m.crater(float(lat[i]), float(lon[i]), d, float(f), ell=ell, axis=U(0, 6.3),
                 flooded=14 < d and k > 0.975, fractured=30 < d < 110 and 0.86 < k < 0.89, dark_halo=d < 12 and 0.5 < k < 0.515)
        if 12 < d and 0.90 < k < 0.93:                     # doublet
            la, lo = offset(float(lat[i]), float(lon[i]), U(0, 6.3), d * 420 / R)
            m.crater(la, lo, d * U(0.7, 1), float(f))

    for i in range(nold):
        stamp(i, min(fresh[i], 0.6))
    for la, lo, D0, age, rr, _ in rings[:2]:
        m.basin(la, lo, D0, age, rings=rr)
    for s in seas:
        m.flood(*s)

    # wrinkle ridges, volcanic domes, rilles: features of the seas
    for la, lo in m.mare_points(150):
        m.line(la, lo, U(0, 6.3), U(30, 160), U(6, 11), -U(350, 700), 0.09, mare_only=True)
    for la, lo in m.mare_points(9):
        for _ in range(rng.integers(3, 14)):
            a, b = offset(la, lo, U(0, 6.3), U(0, 60e3) / R)
            d = U(5, 16)
            idx, dist, _ = m.g.patch(a, b, d * 1000 / R)
            r = dist / (d * 500 / R)
            m.H[idx] += (U(200, 600) * np.exp(-r ** 4) - U(100, 300) * np.exp(-(r / 0.25) ** 2) * (d > 9)).astype(np.float32)
    for la, lo in m.mare_points(26):                                  # sinuous rilles
        m.line(la, lo, U(0, 6.3), U(80, 320), U(3.5, 6), U(600, 1100), 0.22)
    for _ in range(22):                                               # straight graben, often in pairs
        la, lo = (float(a[0]) for a in places(rng, 1))
        b, L, wdt = U(0, 6.3), U(100, 420), U(4, 7)
        m.line(la, lo, b, L, wdt, U(500, 900), 0.004)
        if rng.random() < 0.5:
            m.line(*offset(la, lo, b + np.pi / 2, U(12e3, 25e3) / R), b, L * U(0.5, 1), wdt, U(400, 700), 0.004)

    for i in range(nold, n):
        stamp(i, fresh[i])

    # landmarks: great young craters with ejecta, secondaries and rays
    for k in range(5):
        la, lo = deg(U(-55, 55)), deg(U(-180, 180) if k > 1 else U(-70, 70))
        d = U(70, 120) if k < 2 else U(35, 75)
        m.crater(la, lo, d, 1.0)
        m.secondaries(la, lo, d)
        m.rays(la, lo, d, 1.0 if k < 3 else 0.7, reach=U(10, 18), oblique=U(0, 6.3) if k == 2 else None)
    for _ in range(45):     # many faint and small ray craters
        la, lo = (float(a[0]) for a in places(rng, 1))
        d = U(5, 22)
        m.crater(la, lo, d, 1.0)
        m.rays(la, lo, d, U(0.25, 0.7), reach=U(5, 10))
    # crater chains
    for _ in range(9):
        la, lo = (float(a[0]) for a in places(rng, 1))
        b, d = U(0, 6.3), U(5, 11)
        for j in range(rng.integers(7, 20)):
            a, o = offset(la, lo, b + rng.normal(0, 0.02), (j + U(-0.35, 0.35)) * d * 850 / R)
            if rng.random() < 0.85:
                m.crater(a, o, d * U(0.4, 1.3), U(0.4, 0.8), ell=U(1, 1.5), axis=b)
    for _ in range(2):
        la, lo = (float(a[0]) for a in places(rng, 1))
        m.swirl(la, lo, U(25, 45))

    H, A = m.H, m.A
    H += (130 * m.fine + 70 * m.rough) * (1 - 0.85 * m.mare) * (1 - 0.6 * m.smoothing)
    d = H - np.median(H)
    for side, limit in ((d > 0, H_HI - H_MID), (d < 0, H_MID - H_LO)):
        knee = 0.55 * limit
        over = np.maximum(np.abs(d[side]) - knee, 0)
        d[side] = np.sign(d[side]) * (np.minimum(np.abs(d[side]), knee) + (limit - knee) * np.tanh(over / (limit - knee)))
    H = H_MID + d
    cl = m.g.clat[:, None]
    print(f"seed {seed}: {n} craters in {time.time() - t0:.0f} s; lava {float((m.mare * cl).sum() / (cl.sum() * m.g.w)):.0%}; height {H.min():.0f} .. {H.max():.0f}")
    T = np.clip(m.T, -1, 1)[..., None]
    tint = np.array([1.0, 0.985, 0.955], np.float32) + T * np.array([0.05, 0.0, -0.06], np.float32)
    color = np.clip(np.clip(A, 28, 250)[..., None] * tint, 0, 255).astype(np.uint8)
    return H.astype(np.float32), color


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--w", type=int, default=4096)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default=f"{ROOT}/logs/procMun/mun.npz")
    a = ap.parse_args()
    H, color = build(a.w, a.seed)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    np.savez(a.out, height=H, color=color)
