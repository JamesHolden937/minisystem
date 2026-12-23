#!/usr/bin/env python3
"""Procedural Mun: height (m) and colour maps from stacked craters and lava-flooded basins. Offline prototype, nothing in game reads it.

  .venv/bin/python tools/procMun.py [--w 4096] [--seed 1]   -> logs/procMun/mun.npz (height, color; row 0 = north, lon -180 left)

Coherence comes from features reading each other (see build()), not from a fixed layout. Order, oldest first: highlands; basins and old
craters interleaved; one ringed basin; lava; ridges, graben, rilles, domes; young craters; basin crater chains and antipode; rays.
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
FILL = 91                  # percentile of the sagged basin floor the lava rises to
OLD = 0.85                # share of craters formed before the maria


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


def connected(wet, seeds):
    """The parts of wet joined to a seed pixel (longitude wraps)."""
    from cupyx.scipy.ndimage import label
    lab, n = label(cp.asarray(wet))
    lab = cp.asnumpy(lab)
    root = list(range(int(n) + 1))

    def find(a):
        while root[a] != a:
            root[a] = root[root[a]]
            a = root[a]
        return a
    for a, b in set(zip(lab[:, 0].tolist(), lab[:, -1].tolist())):
        if a and b:
            root[find(a)] = find(b)
    root = np.array([find(a) for a in range(len(root))])
    ids = root[lab]
    keep = np.zeros(len(root), bool)
    keep[ids[seeds & wet]] = True
    keep[0] = False
    return keep[ids]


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
        H = 5500 * f(1.3, 4, 10, 0.5) + 2200 * f(5, 7, 20)
        self.base = H.astype(np.float32)        # the ground without its small relief; basins deepen it
        ridge = 1 - 2 * np.abs(f(20, 5, 80, 0.6))
        rugged = np.clip(0.45 + 2.8 * f(2.6, 5, 90), 0, 1.5)
        H += 600 * (ridge - ridge.mean()) * rugged
        self.H = H.astype(np.float32)
        self.smoothing = np.clip(1 - rugged, 0, 1)
        self.A = (150 + 13 * f(2.5, 7, 30, 0.65) + 7 * f(30, 5, 40, 0.7) + 3 * ridge).astype(np.float32)
        self.T = np.clip(f(2.0, 6, 45, 0.65) * 0.9, -0.6, 0.6)      # hue: -1 bluish .. 1 rusty brown
        self.mare = np.zeros_like(self.H)
        self.patchy = f(4, 5, 95, 0.6)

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
        if D > 18:
            A[idx] += rng.normal(0, 9) * np.exp(-(r / 1.4) ** 4) * np.clip(1 + n, 0.2, 1.8) * (1 - self.mare[idx])
        bright = max(fresh - 0.8, 0) / 0.2
        if dark_halo:
            A[idx] -= 38 * np.exp(-((r - 1.2) / 0.9) ** 2)
        elif bright:
            self.T[idx] -= 0.7 * bright * np.exp(-(np.maximum(r - 0.8, 0) / 0.8) ** 2)
            A[idx] += 22 * bright * np.exp(-(np.maximum(r - 0.8, 0) / 0.9) ** 2) * np.clip(1 + 1.2 * n + self.fine[idx], 0.2, 2)

    def rays(self, lat, lon, D, strength=1.0, reach=14):
        """Bright ray system: many thin straight streaks of uneven length, broken up. Returns them as (azimuth, length in crater radii,
        weight), for secondaries(). Albedo only: the ejecta powder has no relief worth a height map."""
        rng = self.rng
        rad = D * 500 / R
        idx, dist, az = self.g.patch(lat, lon, min(rad * reach, np.pi))
        q = dist / rad
        na, nq = 2880, 240
        qs = np.linspace(0, reach, nq, dtype=np.float32)
        azs = np.linspace(-np.pi, np.pi, na, endpoint=False, dtype=np.float32)
        table = np.zeros((nq, na), np.float32)
        px = np.pi / self.g.h
        lines = []
        for _ in range(int(rng.integers(55, 85))):
            a = rng.uniform(-np.pi, np.pi)
            length = 2 + (reach - 2) * rng.random() ** 2.5              # most are short, a few cross the globe
            weight = rng.uniform(0.25, 1.0) * (0.5 + 0.5 * length / reach)
            width = rad * rng.uniform(0.04, 0.16) * (0.6 + 0.05 * qs)    # radians on the ground, widening slowly
            sigma = np.maximum(width, 1.1 * px) / np.maximum(np.sin(np.minimum(qs * rad, 3.0)), 1e-3)
            along = weight * np.clip(1 - qs / length, 0, 1) ** 0.7 * smooth(0.9, 2.0, qs)
            diff = (azs - a + np.pi) % (2 * np.pi) - np.pi
            table += along[:, None] * np.exp(-(diff[None, :] / sigma[:, None]) ** 2)
            lines.append((a, length, weight))
        x = ((az + np.pi) / (2 * np.pi) * na).astype(int) % na
        y = np.minimum((q / reach * (nq - 1)).astype(int), nq - 1)
        v = np.minimum(table[y, x], 1.0) * (q < reach)
        v *= np.clip(0.75 + 0.9 * self.fine[idx] + 0.5 * self.rough[idx], 0.1, 1.7)
        halo = np.exp(-(np.maximum(q - 1, 0) / 1.3) ** 2) * np.clip(0.8 + 0.7 * self.rough[idx], 0.3, 1.4)
        self.A[idx] += ((100 * v + 32 * halo) * strength).astype(np.float32)
        self.T[idx] -= (0.35 * np.clip(v + halo, 0, 1) * strength).astype(np.float32)
        return lines

    def secondaries(self, lat, lon, D, lines):
        """Short chains of small, stretched craters thrown out along the strongest rays: the only relief rays have."""
        rng = self.rng
        rad = D * 500 / R
        for a, length, _ in sorted(lines, key=lambda l: -l[1] * l[2])[:22]:
            for _ in range(rng.integers(1, 4)):
                q = rng.uniform(1.7, max(2.0, min(length, 9)))
                size = float(max(2.5, D * rng.uniform(0.025, 0.055) * (1.2 - q / 14)))
                for j in range(rng.integers(2, 7)):
                    la, lo = offset(lat, lon, a + rng.normal(0, 0.012), rad * q + j * size * 800 / R)
                    self.crater(la, lo, size * rng.uniform(0.7, 1.2), 0.6, ell=rng.uniform(1.2, 2), axis=a)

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
        side = rng.uniform(0, 6.3)                                  # oblique impact: one side stands much higher
        lean = 1 + 0.55 * np.cos(az - side)
        for ring in rings:
            height = 6000 * age * (D / 400) ** 0.3 * (1.0 if ring == 1.0 else 0.6 * rng.uniform(0.7, 1.3))
            wander, arcs = ring_noise(rng, 11, 1), ring_noise(rng, 17, 1)
            at_ring = ring * (1 + 0.3 * (wander(az) - 0.5) + 0.07 * self.warp2[idx])
            arc = smooth(0.22, 0.6, arcs(az + 0.2 * self.warp[idx]) + 0.25 * self.warp2[idx])
            x = r - at_ring
            wall = np.exp(-(x / np.where(x < 0, 0.045, 0.16 if ring >= 1 else 0.1)) ** 2)
            prof += height * wall * arc * lean * massif * (0.5 + peaks ** 3)
            # loose blocks and short ridges between and beyond the arcs
            prof += 0.45 * height * np.exp(-(x / 0.2) ** 2) * smooth(0.05, 0.45, self.patchy[idx] + 0.6 * self.warp2[idx]) * peaks ** 2
            self.A[idx] += (16 * age * wall * arc * massif).astype(np.float32)
        if sculpt:
            furrow = ring_noise(rng, 200, 1)
            f = furrow(az + 0.09 * self.warp2[idx]) - 0.5
            prof += 4200 * age * f * smooth(0.95, 1.2, r) * (1 - smooth(1.4, 2.6, r)) * np.clip(0.6 + self.warp[idx], 0, 1.3)
        lobes = ring_noise(rng, 23, 1)(az + 0.15 * self.warp[idx])
        blanket = smooth(0.95, 1.1, r) * (1 - smooth(1.5, 2.5, r / (0.6 + 0.8 * lobes)))
        # the ejecta is rock from its own depth: each great impact leaves a province of its own tone and hue
        province = smooth(0.8, 1.1, r) * (1 - smooth(1.3, 2.6, r / (0.5 + lobes) * (1 + 0.2 * self.warp2[idx])))
        province *= np.clip(0.8 + 1.4 * self.patchy[idx] + 0.5 * self.warp2[idx], 0, 1.3) * (1 - self.mare[idx]) * min(age, 1)
        tone = rng.choice((-1, 1)) * rng.uniform(14, 30)
        self.A[idx] += (tone * province).astype(np.float32)
        self.T[idx] += (rng.choice((-1, 1)) * rng.uniform(0.3, 0.7) * province).astype(np.float32)
        prof += blanket * (500 * age * (D / 400) ** 0.3 + 380 * self.rough[idx] * age)
        erase = 0.85 * min(age, 1) * (1 - smooth(1.0, 2.0, r))
        H[idx] += (erase * (self.base[idx] - H[idx]) + prof).astype(np.float32)
        self.base[idx] += (-depth * (1 - smooth(0.35, 1.05, r))).astype(np.float32)
        self.T[idx] += (0.8 * erase * (-0.35 - self.T[idx] + 0.5 * self.warp2[idx])).astype(np.float32)
        cover = erase * self.mare[idx]
        self.A[idx] += (cover * (146 - self.A[idx])).astype(np.float32)
        self.mare[idx] *= 1 - erase
        spokes = ring_noise(rng, 140, 1)(az + 0.12 * self.warp[idx] + 0.05 * self.warp2[idx])
        apron = smooth(0.95, 1.15, r) * (1 - smooth(1.3, 2.7, r))
        self.A[idx] += (26 * min(age, 1) ** 2 * apron * (spokes - 0.35) * np.clip(1 + self.warp2[idx], 0, 2) * (1 - self.mare[idx])).astype(np.float32)

    def flood(self, q, level, tone, hue):
        """Lava erupts inside the basins (q < 0.7; q = distance / basin radius) and runs wherever the ground lets it: it covers what is
        below its surface AND connected to a vent, so it follows gaps and stops against mountains. The surface drops away outside the
        basin. Thin lava lets the old ground's colour and shape through; then separate flows are laid over it."""
        H, rng = self.H, self.rng
        surf = level - 1400 * smooth(0.9, 2.5, q)
        ragged = smooth(-0.05, 0.3, self.patchy)                        # some shores crisp, others frayed or faded out
        depth = surf - H + (12 + 230 * ragged) * self.rough
        wet = connected((depth > 0) & (q < 2.8), q < 0.7)
        depth = np.where(wet, depth, -1000).astype(np.float32)
        lava = 0.3 * smooth(0, 60, depth) + 0.7 * smooth(0, 700 + 1400 * ragged, depth)      # shallow lava is see-through
        fill = smooth(0, 90, depth)
        H += (fill * (surf + 0.1 * (H - surf) + 45 * self.warp + 12 * self.rough - H)).astype(np.float32)       # buried rims ghost through
        self.mare[:] = np.maximum(self.mare, smooth(0, 150, depth))
        thin = 1 - smooth(300, 2000, depth)
        self.A += (lava * (tone + 24 * thin + 4 * self.warp2 + 3 * self.rough - self.A)).astype(np.float32)
        self.T += (lava * (hue + 0.15 * self.warp2 - self.T)).astype(np.float32)
        # flows: tongues with fingered fronts, each from its own vent, younger over older
        rows, cols = np.nonzero((lava > 0.9) & (q < 1.0))
        if not len(rows):
            return
        weight = self.g.clat[rows] / self.g.clat[rows].sum()
        for n in range(int(5 + (self.g.clat[rows].sum() * (np.pi / self.g.h) ** 2) * 60)):
            k = rng.choice(len(rows), p=weight)
            lat, lon = np.pi / 2 - (rows[k] + 0.5) * np.pi / self.g.h, (cols[k] + 0.5) * 2 * np.pi / self.g.w - np.pi
            big = n < 3                                                  # a few great sheets first, tongues over them
            length = (rng.uniform(200e3, 330e3) if big else rng.uniform(50e3, 190e3)) / R
            ell, axis = rng.uniform(1.2, 2.6), rng.uniform(0, 6.3)
            idx, dist, az = self.g.patch(float(lat), float(lon), length * 2)
            r = dist / length * np.sqrt((np.cos(az - axis) / ell) ** 2 + (np.sin(az - axis) * ell ** 0.4) ** 2)
            finger = ring_noise(rng, 90, 1)
            r *= 1 + 0.9 * (finger(az + 0.3 * self.warp[idx]) - 0.5) + 0.4 * self.warp2[idx] + 0.13 * self.rough[idx]
            # the vent end is faint and the front distinct: a flow reads as having run outwards
            cover = smooth(1.05, 0.95, r) * (0.3 + 0.7 * smooth(0.1, 0.95, r)) * lava[idx]
            self.A[idx] += (cover * (tone + ((26, -14, 40)[n] if big else rng.uniform(-24, 30)) - self.A[idx])).astype(np.float32)
            self.T[idx] += (cover * ((-hue if n == 0 else hue + rng.uniform(-0.8, 0.8)) - self.T[idx])).astype(np.float32)

    # ---- lines and small volcanics ----
    def line(self, lat, lon, bearing, length, width, depth, wander, mare_only=False, curve=0.0):
        """Groove (depth > 0) or ridge along a walk on the sphere; length and width in km. wander = turn per step, radians."""
        rng = self.rng
        step = max(width * 0.2, 0.5) * 1000 / R
        n = int(length * 1000 / R / step) + 1
        out = {}
        turn = 0.0
        for i in range(n):
            turn = 0.94 * turn + rng.normal(0, wander * 0.25)
            bearing += turn + curve * 0.4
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


def bearing_to(p, o):
    """Bearing (anticlockwise from east, like patch()) from point p towards o."""
    dlon = o[1] - p[1]
    return float(np.arctan2(np.cos(p[0]) * np.sin(o[0]) - np.sin(p[0]) * np.cos(o[0]) * np.cos(dlon), np.sin(dlon) * np.cos(o[0])))


def sizes(rng, n, dmin, dmax):
    """Diameters from N(>D) ~ D^-2, truncated."""
    return (dmin ** -2 - rng.random(n) * (dmin ** -2 - dmax ** -2)) ** -0.5


def places(rng, n):
    return np.arcsin(rng.uniform(-1, 1, n)), rng.uniform(-np.pi, np.pi, n)


def angle(a, b):
    """Angle between two (lat, lon) points."""
    return float(np.arccos(np.clip(np.sin(a[0]) * np.sin(b[0]) + np.cos(a[0]) * np.cos(b[0]) * np.cos(a[1] - b[1]), -1, 1)))


def at(g, a, p):
    return a[min(int((np.pi / 2 - p[0]) / np.pi * g.h), g.h - 1), int((p[1] + np.pi) / (2 * np.pi) * g.w) % g.w]


def basin_plan(rng):
    """Giant impacts, oldest (largest) first: (lat, lon, D km). The big ones often land beside an earlier one, wherever that is."""
    sizes_km = [rng.uniform(750, 900)] + list(rng.uniform(420, 580, 4)) + list(rng.uniform(180, 330, 9))
    out = []
    for i, D in enumerate(sizes_km):
        rad = D * 500 / R
        for _ in range(50):
            if 0 < i < 5 and rng.random() < 0.65:
                la0, lo0, D0 = out[int(rng.integers(len(out)))]
                p = offset(la0, lo0, rng.uniform(0, 6.3), (rad + D0 * 500 / R) * rng.uniform(0.65, 1.0))
            else:
                p = tuple(float(a[0]) for a in places(rng, 1))
            if all(angle(p, (a, b)) > 0.65 * (rad + d * 500 / R) for a, b, d in out):
                break
        out.append((p[0], p[1], float(D)))
    return out


def build(w=4096, seed=1):
    """One history, each step reading what the earlier ones left: impacts erase what was near them, lava comes up where the crust ended
    lowest (so it gathers where basins overlap), and ridges, rilles, graben and fractured craters follow the lava's basins and shores."""
    import cupy as cp
    from cupyx.scipy.ndimage import gaussian_filter
    t0 = time.time()
    m = Mun(w, seed)
    rng, g = m.rng, m.g
    U = rng.uniform
    deg = np.radians

    plan = basin_plan(rng)
    showcase = int(rng.integers(1, 5))          # one of the large basins comes last: sharp rings, never drowned
    order = [i for i in range(len(plan)) if i != showcase]

    area = 4 * np.pi * (R / 1000) ** 2
    n = int(DENSITY * area * (D_MIN ** -2 - D_MAX ** -2))
    D = sizes(rng, n, D_MIN, D_MAX)
    D[:BIG] = sizes(rng, BIG, 25, 130)
    rng.shuffle(D)
    lat, lon = places(rng, n)
    big = []                                    # keep the large craters from piling on one another
    for i in np.flatnonzero(D > 28):
        rad = D[i] * 500 / R
        for _ in range(12):
            if all(angle((lat[i], lon[i]), (a, b)) > 0.8 * (rad + r) for a, b, r in big):
                break
            la, lo = places(rng, 1)
            lat[i], lon[i] = la[0], lo[0]
        big.append((lat[i], lon[i], rad))
    fresh = 0.15 + 0.85 * rng.random(n) ** 2.5
    fresh = np.where((D > 25) & (fresh < 0.9), U(0.2, 1, n), fresh)
    nold = int(n * OLD)

    def stamp(i, f):
        d = float(D[i])
        k = rng.random()
        ell = U(1.25, 1.8) if k < 0.03 else 1.0
        m.crater(float(lat[i]), float(lon[i]), d, float(f), ell=ell, axis=U(0, 6.3))
        if 12 < d and 0.90 < k < 0.92:                     # doublet
            la, lo = offset(float(lat[i]), float(lon[i]), U(0, 6.3), d * 420 / R)
            m.crater(la, lo, d * U(0.7, 1), float(f))

    # old craters and basins interleaved: each basin wipes the craters round it, later craters collect on top
    cuts = np.linspace(0, nold, len(order) + 2).astype(int)
    for k, i in enumerate([None] + order):
        if i is not None:
            la, lo, d = plan[i]
            m.basin(la, lo, d, U(0.6, 0.85), sculpt=d > 400)
        for j in range(cuts[k], cuts[k + 1]):
            stamp(j, min(fresh[j], 0.6))
    bull = plan[showcase]

    # lava: the basins whose floors ended lowest, until the seas cover about a fifth
    floors = []
    for i in order:
        la, lo, d = plan[i]
        idx, dist, _ = g.patch(la, lo, d * 300 / R)
        floors.append((float(np.percentile(m.H[idx][dist < d * 300 / R], 35)), i))
    flooded, covered = [], 0.0
    for _, i in sorted(floors):
        flooded.append(i)
        covered += (1 - np.cos(plan[i][2] * 420 / R)) / 2
        if covered > 0.2:
            break
    groups = []                                  # overlapping flooded basins share one lava level
    for i in flooded:
        a = plan[i]
        near = [G for G in groups if any(angle(a[:2], plan[j][:2]) < (a[2] + plan[j][2]) * 450 / R for j in G)]
        groups = [G for G in groups if G not in near] + [sum(near, [i])]
    for G in groups:
        q = np.full(m.H.shape, 9, np.float32)
        for i in G:
            la, lo, d = plan[i]
            idx, dist, _ = g.patch(la, lo, d * 1300 / R)
            q[idx] = np.minimum(q[idx], dist / (d * 430 / R))
        q *= 1 + 0.2 * m.warp + 0.07 * m.warp2
        level = np.percentile(m.H[q < 0.9][::7], 30)
        m.H -= (smooth(1.3, 0.2, q) * (0.4 * (m.H - level) + 500)).astype(np.float32)        # sag under the lava's weight
        level = np.percentile(m.H[q < 0.9][::7], FILL)
        warm = rng.random() < 0.5
        m.flood(q, level, 80, U(0.25, 0.6) if warm else -U(0.25, 0.6))
    m.basin(*bull, 1.1, rings=(0.45, 0.72, 1.0, 1.4))      # strikes after the seas: its ejecta buries them
    rad = bull[2] * 500 / R                        # and a little lava wells up at its centre
    idx, dist, _ = g.patch(bull[0], bull[1], rad * 1.4)
    r = dist / rad * (1 + 0.16 * m.warp[idx] + 0.05 * m.warp2[idx])
    qb = np.full(m.H.shape, 9, np.float32)
    qb[idx] = r / 0.34
    m.flood(qb, np.percentile(m.H[qb < 0.9], 70), 80, -0.4)

    # ridges ring the middle of a sea, graben crack its margin
    for i in flooded:
        la, lo, d = plan[i]
        rad = d * 430 / R
        for _ in range(int(d / 22)):
            a, q = U(0, 6.3), U(0.3, 0.75)
            width = U(6, 11)
            m.line(*offset(la, lo, a, rad * q), a + np.pi / 2, U(40, 150), width, -U(250, 500), 0.05,
                   mare_only=True, curve=max(width * 0.5, 1) * 1000 / R / (rad * q))
        for _ in range(int(d / 140)):
            a, q = U(0, 6.3), U(1.0, 1.25)
            width = U(4, 6)
            m.line(*offset(la, lo, a, rad * q), a + np.pi / 2, U(100, 300), width, U(400, 700), 0.003,
                   curve=max(width * 0.5, 1) * 1000 / R / (rad * q))

    # the shore: rilles run from it towards the middle, domes and uplifted (fractured) craters sit along it
    soft = cp.asnumpy(gaussian_filter(cp.asarray(m.mare), w / 140, mode=("nearest", "wrap")))
    shore = []
    for _ in range(20000):
        p = tuple(float(a[0]) for a in places(rng, 1))
        if 0.35 < at(g, soft, p) < 0.75:
            shore.append(p)
        if len(shore) == 40:
            break
    for k, p in enumerate(shore):
        i = min(flooded, key=lambda i: angle(p, plan[i][:2]) / plan[i][2])
        inward = bearing_to(p, plan[i][:2])
        if k < 9:
            m.line(p[0], p[1], inward, U(80, 220), U(3.5, 5), U(500, 900), 0.18)
        elif k < 13:
            for _ in range(rng.integers(3, 8)):
                a, b = offset(p[0], p[1], U(0, 6.3), U(0, 45e3) / R)
                d = U(6, 14)
                idx, dist, _ = g.patch(a, b, d * 1000 / R)
                m.H[idx] += (U(200, 500) * np.exp(-(dist / (d * 500 / R)) ** 4)).astype(np.float32)
        elif k < 25:
            m.crater(p[0], p[1], U(30, 75), 0.6, fractured=True)

    for p in shore[25:34]:       # dark reddish ash from fire fountains, round a vent
        rad = U(15e3, 45e3) / R
        idx, dist, _ = g.patch(p[0], p[1], rad * 2.5)
        fade = smooth(1.6, 0.4, dist / rad * (1 + 0.45 * m.warp2[idx] + 0.2 * m.rough[idx]))
        m.A[idx] += (fade * (62 - m.A[idx]) * 0.8).astype(np.float32)
        m.T[idx] += (fade * (1.0 - m.T[idx])).astype(np.float32)

    for i in range(nold, n):
        stamp(i, fresh[i])

    # secondary chains point back at the great basins that threw them
    for la, lo, d in (bull, plan[0], plan[1], plan[2]):
        for _ in range(2 if (la, lo, d) != bull else 6):
            a, q, size = U(0, 6.3), U(1.6, 2.4) * d * 500 / R, U(6, 11)
            for j in range(rng.integers(6, 13)):
                p = offset(la, lo, a, q + (j + U(-0.3, 0.3)) * size * 850 / R)
                if rng.random() < 0.85:
                    m.crater(*p, size * U(0.5, 1.2), U(0.4, 0.7), ell=U(1.1, 1.6), axis=a)

    # opposite the last great impact its shock waves meet: jumbled ground and pale wisps
    anti = (-bull[0], float((bull[1] + 2 * np.pi) % (2 * np.pi) - np.pi))
    idx, dist, az = g.patch(anti[0], anti[1], 0.75)
    fade = np.exp(-(dist / 0.3 * (1 + 0.3 * m.warp[idx])) ** 2)
    m.H[idx] += (fade * 900 * (0.5 - np.abs(m.warp2[idx] + 0.4 * m.rough[idx]))).astype(np.float32)
    bands = np.sin(9 * m.warp[idx] + 5 * m.warp2[idx])
    m.A[idx] += (40 * smooth(0.3, 1.0, bands) * fade).astype(np.float32)

    # landmarks: one great ray crater and two lesser ones, well apart, plus a scatter of small faint ones
    rayed = []
    for d, strength, reach in ((U(85, 105), 1.0, 20), (U(55, 70), 0.8, 11), (U(40, 60), 0.7, 10)):
        for _ in range(40):
            p = tuple(float(a[0]) for a in places(rng, 1))
            if all(angle(p, o) > 1.3 for o in rayed):
                break
        rayed.append(p)
        m.crater(p[0], p[1], d, 1.0)
        m.secondaries(p[0], p[1], d, m.rays(p[0], p[1], d, strength, reach=reach))
    for _ in range(18):
        p = tuple(float(a[0]) for a in places(rng, 1))
        d = U(5, 18)
        m.crater(p[0], p[1], d, 1.0)
        m.rays(p[0], p[1], d, U(0.2, 0.5), reach=U(4, 8))
    H, A = m.H, m.A
    # highlands: high ground is paler, and here and there old lava buried under ejecta shows as dim patches
    high = 1 - m.mare
    A += 15 * np.clip((H - np.median(H)) / 4500, -1, 1) * high
    buried = smooth(0.1, 0.3, m.noise(3.5, 6, 97, 0.65) + 0.05 * m.rough)
    A -= 24 * buried * high
    m.T += 0.3 * buried * high
    H += (80 * m.fine + 40 * m.rough) * (1 - 0.85 * m.mare) * (1 - 0.6 * m.smoothing)
    d = H - np.median(H)
    for side, limit in ((d > 0, H_HI - H_MID), (d < 0, H_MID - H_LO)):
        knee = 0.55 * limit
        over = np.maximum(np.abs(d[side]) - knee, 0)
        d[side] = np.sign(d[side]) * (np.minimum(np.abs(d[side]), knee) + (limit - knee) * np.tanh(over / (limit - knee)))
    H = H_MID + d
    cl = m.g.clat[:, None]
    print(f"seed {seed}: {n} craters in {time.time() - t0:.0f} s; lava {float((m.mare * cl).sum() / (cl.sum() * m.g.w)):.0%}; height {H.min():.0f} .. {H.max():.0f}")
    T = np.clip(m.T, -1, 1)[..., None]      # brown <-> slate blue
    tint = np.array([1.0, 0.985, 0.955], np.float32) + T * np.array([0.085, 0.004, -0.10], np.float32)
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
