#!/usr/bin/env python3
"""Procedural Mun: height (m) and colour maps from stacked craters and lava-flooded basins. munpqs/export.py puts it in the game.

  .venv/bin/python tools/procMun.py [--w 4096] [--seed 1] [--battered 2] [--out F]   -> logs/procMun/mun.npz (height, color, lava; row 0 = north, lon -180 left)

Philosophy (user): keep the Mun's vibe, make it believable. From the Mun: pure grey, craters everywhere, a few great round craters with
dark flat floors, canyons leading out of them, a pair of craters in one dark smudge, low = dark and high = pale, meeting in shores so crooked that they blend from afar.
From the real Moon: how each of those comes about.
Coherence comes from features reading each other (see build()), not from a fixed layout. Order, oldest first: broad swells; basins, worn craters and old
craters interleaved until no level ground is left between them; valleys down to the basins; lava seas that drown them; one ringed basin; great craters that fill with lava and drain through canyons to lower ground; ridges,
graben, rilles, domes; a little dust mixing; young craters and rays; rockfall on whatever stands too steep.
--seed moves and reshapes everything.
Crater shapes follow lunar measurements (Pike 1977); Mun's surface gravity equals the Moon's, so the simple/complex transition is kept.
"""
import argparse
import os
import time

import cupy as cp
import numpy as np
from cupyx import scatter_add
from cupyx.scipy.ndimage import gaussian_filter1d, maximum_filter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = 500e3                 # Mun radius at x2.5, m
DENSITY = 0.07            # craters wider than D km, per km2: DENSITY * D^-2 (lunar highlands are about 0.05)
D_MIN, D_MAX = 2.5, 150.  # km; wider ones are the hand-counted basins below
BIG = 40                   # extra craters 25-130 km: a pure power law leaves too few landmarks
H_LO, H_MID, H_HI = 400., 7000., 16500.   # limits and median, m above the radius; the fine ground digs up to 200 m below the lowest
DEEPEN = 1.05              # crater depth and rim over the lunar values. Small craters are many, so even at true depth narrow relief is 1.6 x the real Moon's
RELIEF = 1.3               # the same again for wide features: basins, mountain rings, great craters' rims (deeper floors made a canyon 7.5 km deep), craters over 30 km, fading out down to 10 km
FILL = 91                  # percentile of the sagged basin floor the lava rises to
CREEP = 300.               # m; how far dust creep blurs the ground between one basin and the next
BASIN = 0.67               # basins, seas and their shores over the first design's: large features shrink with the planet
# how battered (--battered 1..3): worn craters under the seas' age, 3.5-25 km, on top of DENSITY | later ones 2.5-18 km on land | the same on lava | hits on each great crater. Same law, D^-2
BATTERED = {1: (0.17, 0.02, 0.02, 3), 2: (0.32, 0.045, 0.035, 6), 3: (0.55, 0.09, 0.06, 10)}
SPECKLE = -70.             # brightness of the darkest small crater floors against the ground: stock's Mun is spotted even from afar
OLD = 0.85                # share of craters formed before the maria
HUE = 0.17                # strength of the brown/blue tint: stock's Mun is 1.6 % saturated, the live one 5 %
TONE = 0.93                # overall brightness: stock's median is 110, the live Mun's 128
REPOSE = 34.              # degrees; loose rock slides off anything steeper
SMALL = 9.                # km; craters below this are stamped in bulk on the GPU
# great dark craters: stock's, read by eye from its map (lat, lon, D km). Only a starting point: each moves to the nearest pale, open ground.
GREAT = [(4, -33, 185), (6, 60, 165), (-10, -169, 200), (-20, 135, 150), (14, -111, 140), (-40, -95, 130), (64, -57, 120)]
TWINS = (19, 140, 62)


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
    xp = cp.get_array_module(x)
    t = xp.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def hash01(i, j, k, seed):
    """Integer lattice -> 0..1 (int32 wrap is wanted)."""
    n = i * 374761393 + j * 668265263 + k * 1440662683 + ((seed * 1274126177 + 2**31) % 2**32 - 2**31)
    n = (n ^ (n >> 13)) * 1103515245
    return ((n ^ (n >> 16)) & 0xffff).astype(cp.float32) / 65535


def deepen(D):
    return DEEPEN * (1 + (RELIEF - 1) * smooth(10, 30, D))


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
        self.pelt = np.random.default_rng(seed + 8000)         # the battering draws from its own, so that its strength moves nothing else
        self.extra = np.random.default_rng(seed + 7000)        # draws added later, so that they move nothing older
        self.g = g = Grid(w)
        self.seed = seed * 1000
        f = self.noise
        self.rough = f(60, 5, 50, 0.65) * 1.8
        self.fine = f(250, 3, 70, 0.7)
        self.warp = f(5, 6, 60, 0.6) * 1.6
        self.warp2 = f(18, 5, 65, 0.6) * 1.6
        H = 5500 * f(1.3, 4, 10, 0.5) + 2200 * RELIEF * f(5, 7, 20)
        self.base = H.astype(np.float32)        # the ground without its small relief; basins deepen it
        ridge = 1 - 2 * np.abs(f(20, 5, 80, 0.6))
        # no small relief here: ridged noise looked like noise, not like highlands (the user saw it). Craters on craters, ejecta and mountain blocks make it
        self.H = H.astype(np.float32)
        self.A = (150 + 13 * f(2.5, 7, 30, 0.65) + 7 * f(30, 5, 40, 0.7) + 3 * ridge).astype(np.float32)
        self.T = np.clip(f(2.0, 6, 45, 0.65) * 0.9, -0.6, 0.6)      # hue: -1 bluish .. 1 rusty brown
        self.mare, self.rock = np.zeros_like(self.H), np.zeros_like(self.H)      # lava cover; mountain rock
        self.patchy = f(4, 5, 95, 0.6)
        self.glow = np.zeros_like(self.H)                           # fresh rock thrown out by the youngest craters
        self.block = f(26, 4, 110, 0.5) * 1.7      # blocks about 20 km across
        self.w, self.h, self.px = w, w // 2, np.pi * R / (w // 2)
        self.cl = cp.maximum(cp.asarray(g.clat), 1e-3)[:, None]
        self.X, self.Y = cp.asarray(g.clat)[:, None] * cp.asarray(g.clon), cp.asarray(g.clat)[:, None] * cp.asarray(g.slon)
        self.Z = cp.broadcast_to(cp.asarray(g.slat)[:, None], self.X.shape)
        self.count = 0

    def noise(self, freq, octaves, seed, gain=0.55):
        return self.g.fbm(freq, octaves, self.seed + seed, gain)

    # ---- whole-map tools (cupy arrays in, cupy arrays out) ----
    def next_seed(self):
        self.count += 1
        return self.seed + 500 + 17 * self.count

    def gauss(self, a, sigma):
        """Gaussian blur, sigma in metres on the ground: this is also dust creep, which is diffusion."""
        k = cp.arange(self.w // 2 + 1, dtype=cp.float32)
        f = cp.exp(-0.5 * (k * (sigma / R) / self.cl) ** 2)
        a = cp.fft.irfft(cp.fft.rfft(a, axis=1) * f, n=self.w, axis=1).astype(cp.float32)
        s = sigma / self.px
        pad = min(int(4 * s) + 2, self.h - 1)
        top, bottom = cp.roll(a[:pad][::-1], self.w // 2, 1), cp.roll(a[-pad:][::-1], self.w // 2, 1)
        return gaussian_filter1d(cp.concatenate([top, a, bottom]), s, axis=0)[pad:-pad].astype(cp.float32)

    def slope(self, H):
        """Ground slope towards east and north (m per m)."""
        se = (cp.roll(H, -1, 1) - cp.roll(H, 1, 1)) / (2 * self.px * cp.maximum(self.cl, 0.02))
        up, down = cp.concatenate([cp.roll(H[:1], self.w // 2, 1), H[:-1]]), cp.concatenate([H[1:], cp.roll(H[-1:], self.w // 2, 1)])
        return se, (up - down) / (2 * self.px)

    def stripes(self, H, wave, blur):
        """Waves (-1..1) whose crests run straight down the slope of the ground as seen blurred; and that slope's steepness."""
        slat, clon, slon = (cp.asarray(a) for a in (self.g.slat, self.g.clon, self.g.slon))
        s = self.next_seed()
        se, sn = self.slope(self.gauss(H, blur))
        steep = cp.sqrt(se * se + sn * sn)
        e, n = -sn / (steep + 1e-6), se / (steep + 1e-6)                      # along the contour
        sl, cl = slat[:, None], self.cl
        v = (-e * slon - n * sl * clon, e * clon - n * sl * slon, n * cl)
        f = R / wave
        P = (self.X * f, self.Y * f, self.Z * f)
        C = [cp.floor(p).astype(cp.int32) for p in P]
        acc, tot = 0, 1e-6
        for i in range(-1, 2):
            for j in range(-1, 2):
                for k in range(-1, 2):
                    c = (C[0] + i, C[1] + j, C[2] + k)
                    d = [P[a] - c[a] - hash01(c[0], c[1], c[2] + 977 * a, s) for a in range(3)]
                    wgt = cp.exp(-3.0 * (d[0] ** 2 + d[1] ** 2 + d[2] ** 2))
                    acc += wgt * cp.cos(2 * np.pi * (d[0] * v[0] + d[1] * v[1] + d[2] * v[2]))
                    tot += wgt
        return acc / tot, steep

    def spurs(self, H, amount, longest=15e3, octaves=3, mountains=None):
        """Rockfall gullies and spurs, deeper where it is steeper. Those wider than 7 km only in the mountains: a crater wall is too short
        for them (it looked like a bottle cap)."""
        uneven = cp.asarray(np.clip(0.9 + 1.1 * self.warp2 + 0.4 * self.rough, 0.15, 1.8))
        wave = longest
        for _ in range(octaves):
            stripe, steep = self.stripes(H, wave, max(wave * 0.3, 2000))
            gain = amount * wave * 0.16 * smooth(0.18, 0.5, steep) * uneven
            if mountains is not None:
                gain *= mountains if wave > 7e3 else 0.25 + 0.75 * mountains
            H = H + (gain * (stripe - 0.15)).astype(cp.float32)
            wave *= 0.5
        return H

    def valleys(self, H, mask):
        """Steep-sided valleys running down to a basin, each size feeding the next larger: furrows ploughed by the basin's own ejecta,
        widened by slides. Lava later drowns their lower ends, as the sea drowned the fjords.
        None on level ground: they would meet there in stars."""
        way = cp.asarray(self.base)                # they follow the great basins, not each crater on the way: those are cut through
        # hills first, for bays, headlands and islands of every size; then valleys, crowded on one stretch and missing on the next: evenly
        # spaced inlets made a round sea look like a gear wheel
        cut = 1000 * mask * cp.asarray(self.noise(10, 5, 120, 0.6))
        for k, (wave, depth) in enumerate(((42e3, 1150), (21e3, 800), (10e3, 430), (5e3, 110))):
            uneven = cp.asarray(np.clip(0.7 + 2.6 * self.noise(5 + 3 * k, 3, 130 + k), 0, 2.0))
            stripe, steep = self.stripes(way + cut, wave, wave * 0.45)
            cut = cut + (depth * uneven * mask * smooth(0.02, 0.06, steep) * (smooth(0.0, 0.5, cp.abs(stripe)) - 0.65)).astype(cp.float32)
        return H + cut

    def rockfall(self, H, rounds=40, repose=REPOSE):
        """Loose rock slides until nothing stands steeper than the angle of repose: turns spikes into scree."""
        t = np.tan(np.radians(repose))
        for _ in range(rounds):
            se, sn = self.slope(H)
            loose = 0.24 * cp.clip(1.15 - t / (cp.hypot(se, sn) + 1e-6), 0, 1)       # share that moves: none on gentle ground
            over = (cp.roll(H, -1, 1) - H) * 0.5 * (loose + cp.roll(loose, -1, 1))
            H = H + over - cp.roll(over, 1, 1)
            over = (H[1:] - H[:-1]) * 0.5 * (loose[1:] + loose[:-1])
            H[:-1] += over
            H[1:] -= over
        return H

    def garden(self, a):
        """Impacts throw dust across every border, but not far: mixing reaches a few kilometres, so a shore stays a line."""
        return 0.72 * a + 0.2 * self.gauss(a, 2000) + 0.08 * self.gauss(a, 7000)

    def route(self, H, start, goal, low, stiff=900):
        """Cheapest way over the ground from one pool to another: height above the level it started from costs dearly."""
        k = self.w // 512
        cl = cp.maximum(self.cl[k // 2::k], 0.05)
        H = self.gauss(H, 3500)[k // 2::k, k // 2::k]
        a, b = start[k // 2::k, k // 2::k], goal[k // 2::k, k // 2::k]
        cost = 1 + (cp.maximum(H - low, 0) / stiff) ** 1.6
        step = np.pi / H.shape[0]
        D = cp.where(a, 0, cp.inf).astype(cp.float32)
        moves = [(i, j) for i in range(-2, 3) for j in range(-2, 3) if (i, j) != (0, 0) and np.gcd(i, j) == 1]

        def shifted(M, i, j):
            M = cp.roll(M, j, 1)
            if i > 0:
                M = cp.concatenate([cp.full((i, M.shape[1]), cp.inf, M.dtype), M[:-i]])
            elif i < 0:
                M = cp.concatenate([M[-i:], cp.full((-i, M.shape[1]), cp.inf, M.dtype)])
            return M
        for it in range(900):
            old = D
            for i, j in moves:
                D = cp.minimum(D, shifted(D, i, j) + step * cp.sqrt(i * i + (j * cl) ** 2) * cost)
            if it % 25 == 24 and bool(cp.array_equal(old, D)):
                break
        D, cost, cl = cp.asnumpy(D), cp.asnumpy(cost), cp.asnumpy(cl)[:, 0]
        b = cp.asnumpy(b)
        r, c = np.unravel_index(np.where(b, D, np.inf).argmin(), D.shape)
        price = float(D[r, c])
        path = [(r, c)]
        while D[r, c] > 0 and len(path) < 3000:
            best = min(((D[r - i, (c - j) % D.shape[1]] + step * np.sqrt(i * i + (j * cl[r]) ** 2) * cost[r, c], r - i, (c - j) % D.shape[1])
                        for i, j in moves if 0 <= r - i < D.shape[0]))
            r, c = best[1], best[2]
            path.append((r, c))
        path = np.array(path[::-1], float)
        la, lo = np.pi / 2 - (path[:, 0] + 0.5) * step, (path[:, 1] + 0.5) * step - np.pi
        v = np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], 1)
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(v, axis=0), axis=1))])
        n = max(int(s[-1] * R / 700), 8)                 # a point every 700 m, corners rounded over about 5 km
        v = np.stack([np.interp(np.linspace(0, s[-1], n), s, v[:, i]) for i in range(3)], 1)
        ker = np.exp(-0.5 * (np.arange(-24, 25) / 8.0) ** 2)
        pad = np.concatenate([np.repeat(v[:1], 24, 0), v, np.repeat(v[-1:], 24, 0)])
        v = np.stack([np.convolve(pad[:, i], ker / ker.sum(), "valid") for i in range(3)], 1)
        return v / np.linalg.norm(v, axis=1, keepdims=True), price

    def canyon(self, start, goal, level, width, end_width, tone):
        """Lava spills over the lowest way out of a lake and cuts a bed that only ever falls: a gorge where the ground is high, a mere flow
        where it is low. Wide at the lake, narrow at the end, as lunar lava channels are. Leaves H, A, T, mare as numpy."""
        H = cp.asarray(self.H)
        v, price = self.route(H, start, goal, level, stiff=1500)
        n = len(v)
        la, lo = np.arcsin(v[:, 2]), np.arctan2(v[:, 1], v[:, 0])
        rr = np.clip(((np.pi / 2 - la) / np.pi * self.h).astype(int), 0, self.h - 1)
        cc = ((lo + np.pi) / (2 * np.pi) * self.w).astype(int) % self.w
        ground = cp.asnumpy(self.gauss(H, 2500))[rr, cc]
        bed = np.minimum.accumulate(np.minimum(ground, level - np.linspace(0, 250, n)))
        bed = np.convolve(np.pad(bed, 12, mode="edge"), np.ones(25) / 25, "valid")
        best, along = cp.full(H.shape, -2, cp.float32), cp.zeros(H.shape, cp.float32)
        for i in range(0, n, 2):
            d = self.X * float(v[i, 0]) + self.Y * float(v[i, 1]) + self.Z * float(v[i, 2])
            near = d > best
            best, along = cp.where(near, d, best), cp.where(near, i / (n - 1), along)
        dist = cp.arccos(cp.clip(best, -1, 1)) * R
        rough, warp2 = cp.asarray(self.rough), cp.asarray(self.warp2)
        half = 500 * (end_width + (width - end_width) * (1 - along) ** 1.6) * cp.clip(1 + 0.35 * warp2, 0.5, 1.6)
        floor = cp.interp(along.ravel(), cp.linspace(0, 1, n), cp.asarray(bed)).reshape(H.shape).astype(cp.float32)
        rise = cp.maximum(dist * (1 + 0.10 * rough) - half, 0) * 0.45
        ledge = 0.3 * 900 / (2 * np.pi) * cp.sin(rise * 2 * np.pi / 900)
        new = cp.minimum(H, floor + (rise + ledge) + 25 * rough)
        wet = smooth(half * 1.05, half * 0.8, dist) * smooth(-40, 60, H - floor + 60)
        for name, val, f in (("A", tone, 0.9), ("T", 0.1, 0.8), ("mare", 1.0, 1.0)):
            a = cp.asarray(getattr(self, name))
            setattr(self, name, cp.asnumpy(a + f * wet * (val - a)).astype(np.float32))
        ash = 0.5 * smooth(1.2, 0.2, (dist - half) / (half + 9e3) + 0.8 * cp.asarray(self.patchy) + 0.4 * warp2)
        self.A += cp.asnumpy(ash * (1 - wet)) * (90 - self.A)
        self.H = cp.asnumpy(new).astype(np.float32)
        return n * 0.7, float((ground - bed).max()), (float(np.degrees(la[-1])), float(np.degrees(lo[-1])))

    # ---- craters ----
    def crater(self, lat, lon, D, fresh, ell=1.0, axis=0.0, flooded=False, fractured=False, dark_halo=False, tone=0.0):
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
        depth *= deepen(D) * (0.25 + 0.75 * fresh) * rng.uniform(0.75, 1.2)
        rim *= deepen(D) * (0.3 + 0.7 * fresh)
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
            inner += (0.25 * depth - 350 * np.exp(-(crack / 0.12) ** 2)) * smooth(0.8, 0.5, r)
        outer = rim * np.maximum(r, 1) ** -3.0 * (1 - smooth(1.8, reach, r)) * (1 + 0.5 * n)
        if D > 8:
            outer += np.minimum(0.12 * rim, 90) * self.fine[idx] * np.exp(-((r - 1.35) / 0.45) ** 2)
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
            A[idx] += lava * (rng.uniform(78, 100) - A[idx])
            self.mare[idx] = np.maximum(self.mare[idx], lava)
        else:                              # fresh impact wipes the lava it hits and brings up brighter rock
            self.mare[idx] *= 1 - inside * 0.8 * (D > 8)
            A[idx] += inside * fresh * 0.6 * (A[idx] < 110) * (125 - A[idx])
        H[idx] = new
        if tone:
            A[idx] += tone * (1 - smooth(0.7, 1.05, r)) * np.clip(1 + 0.5 * n, 0.4, 1.4) * (1 - self.mare[idx])
        if D > 18:
            A[idx] += rng.normal(0, 9) * np.exp(-(r / 1.4) ** 4) * np.clip(1 + n, 0.2, 1.8) * (1 - self.mare[idx])
        bright = max(fresh - 0.8, 0) / 0.2
        if dark_halo:
            A[idx] -= 38 * np.exp(-((r - 1.2) / 0.9) ** 2)
        elif bright:
            self.T[idx] -= 0.7 * bright * np.exp(-(np.maximum(r - 0.8, 0) / 0.8) ** 2)
            A[idx] += 22 * bright * np.exp(-(np.maximum(r - 0.8, 0) / 0.9) ** 2) * np.clip(1 + 1.2 * n + self.fine[idx], 0.2, 2)

    def small_craters(self, lat, lon, D, fresh, tone=None):
        """Many bowl craters under 14 km at once (GPU). Away from the poles only; overlapping ones mostly fall in different batches."""
        rng = self.rng
        H_, A_, M_ = (cp.asarray(getattr(self, k)) for k in ("H", "A", "mare"))
        batches = max(12, len(D) // 2500)
        batch = rng.integers(0, batches, len(D))
        for b in range(batches):
            for lo, hi in ((0, 40), (40, 60), (60, 72)):
                for d0, d1 in ((0, 2.5), (2.5, 4), (4, 6), (6, 9), (9, 14)):
                    a = np.degrees(np.abs(lat))
                    pick = np.flatnonzero((batch == b) & (a >= lo) & (a < hi) & (D >= d0) & (D < d1))
                    if not len(pick):
                        continue
                    reach = 2.6 * d1 * 500 / self.px
                    nr, nc = int(reach) + 2, int(reach / np.cos(np.radians(hi))) + 2
                    y, x = (np.pi / 2 - lat[pick]) / np.pi * self.h - 0.5, (lon[pick] + np.pi) / (2 * np.pi) * self.w - 0.5
                    rows = np.round(y).astype(int)[:, None] + np.arange(-nr, nr + 1)
                    cols = np.round(x).astype(int)[:, None] + np.arange(-nc, nc + 1)
                    dy = (y[:, None] - rows) * self.px
                    dx = (cols - x[:, None]) * self.px
                    rows, cols = cp.asarray(rows)[:, :, None], cp.asarray(cols % self.w)[:, None, :]
                    dy, dx = cp.asarray(dy, cp.float32)[:, :, None], cp.asarray(dx, cp.float32)[:, None, :] * self.cl[rows[:, :, 0], 0][:, :, None]

                    def one(v):
                        return cp.asarray(v, cp.float32)[:, None, None]
                    d, f = one(D[pick]), one(fresh[pick])
                    az = cp.arctan2(dy, dx)
                    r = cp.hypot(dx, dy) / (d * 500) * (1 + one(rng.normal(0, 0.035, len(pick))) * cp.cos(2 * az + one(rng.uniform(0, 6.3, len(pick))))
                                                        + one(rng.normal(0, 0.025, len(pick))) * cp.cos(3 * az + one(rng.uniform(0, 6.3, len(pick)))))
                    depth, rim = DEEPEN * 196 * d * (0.25 + 0.75 * f) * one(rng.uniform(0.75, 1.2, len(pick))), DEEPEN * 36 * d * (0.3 + 0.7 * f)
                    H = H_[rows, cols]
                    near = (r < 1.3).astype(cp.float32)
                    ground = (H * near).sum((1, 2), keepdims=True) / cp.maximum(near.sum((1, 2), keepdims=True), 1)
                    prof = cp.where(r < 1, rim - depth + depth * cp.minimum(r, 1) ** one(rng.uniform(1.7, 2.8, len(pick))), rim * cp.maximum(r, 1) ** -3 * (1 - smooth(1.8, 2.6, r)))
                    cover = (1 - smooth(0.92, 1.35, r)) * (0.2 + 0.65 * f)
                    rr, cc = cp.broadcast_arrays(rows, cols)
                    scatter_add(H_, (rr, cc), (cover * (ground - H) + prof).astype(cp.float32))
                    if d1 > 6:                           # deep enough to dig through thin lava
                        dig = cover * cp.clip((d - 5) / 14, 0, 1) * M_[rows, cols]
                        scatter_add(A_, (rr, cc), (dig * (128 - A_[rows, cols])).astype(cp.float32))
                        scatter_add(M_, (rr, cc), -dig.astype(cp.float32))
                    if tone is not None:
                        dark = 1 - M_[rows, cols]
                        scatter_add(A_, (rr, cc), ((one(tone[pick]) * dark + 16 * f * (1 - dark)) * (1 - smooth(0.7, 1.05, r)) + 12 * f * cp.exp(-((r - 1.05) / 0.22) ** 2)).astype(cp.float32))
                    scatter_add(A_, (rr, cc), (26 * cp.clip(f * 4 - 3, 0, 1) * cp.exp(-(cp.maximum(r - 0.75, 0) / 0.7) ** 2)).astype(cp.float32))
        self.H, self.A, self.mare = cp.asnumpy(H_), cp.asnumpy(A_), np.clip(cp.asnumpy(M_), 0, 1)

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
            length = 2 + (reach - 2) * rng.random() ** 1.4              # most are short, a few cross the globe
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
        v *= np.clip(0.85 + 0.5 * self.fine[idx] + 0.35 * self.rough[idx], 0.2, 1.5) * smooth(-0.75, 0.25, self.warp2[idx] + 0.3 * self.rough[idx])
        halo = np.exp(-(np.maximum(q - 1, 0) / 1.1) ** 2) * np.clip(0.9 + 0.3 * self.rough[idx], 0.5, 1.3)
        self.glow[idx] = np.maximum(self.glow[idx], ((105 * v + 75 * halo) * strength).astype(np.float32))      # added after the ground's own tones are levelled off
        self.T[idx] -= (0.35 * np.clip(v + halo, 0, 1) * strength).astype(np.float32)
        return lines

    def secondaries(self, lat, lon, D, lines):
        """Short chains of small, stretched craters thrown out along the strongest rays: the only relief rays have."""
        rng = self.rng
        rad = D * 500 / R
        for a, length, _ in sorted(lines, key=lambda l: -l[1] * l[2])[:14]:
            for _ in range(rng.integers(1, 3)):
                q = rng.uniform(1.7, max(2.0, min(length, 9)))
                size = float(max(2.5, D * rng.uniform(0.025, 0.055) * (1.2 - q / 14)))
                for j in range(rng.integers(2, 5)):
                    la, lo = offset(lat, lon, a + rng.normal(0, 0.03), rad * q + j * size * rng.uniform(900, 2200) / R)
                    self.crater(la, lo, size * rng.uniform(0.7, 1.2), 0.6, ell=rng.uniform(1.2, 2), axis=a)

    # ---- basins and seas ----
    def basin(self, lat, lon, D, age, rings=(1.0,), sculpt=True):
        """A giant impact: deep floor, one or more broken mountain rings, radial furrows (the grooves round Imbrium)."""
        rng, H = self.rng, self.H
        rad = D * 500 / R
        idx, dist, az = self.g.patch(lat, lon, min(rad * 2.8, np.pi))
        r = dist / rad * (1 + 0.16 * self.warp[idx] + 0.05 * self.warp2[idx])
        end = smooth(2.75, 2.1, dist / rad)                         # everything is over before the patch ends: its edge was a cliff along two meridians
        depth = 4600 * RELIEF * (D / 300) ** 0.35 * age
        prof = -depth * (1 - smooth(0.35, 1.05, r))
        side = rng.uniform(0, 6.3)                                  # oblique impact: one side stands much higher
        lean = 1 + 0.35 * np.cos(az - side)
        hills = []
        for ring in rings:
            height = 4000 * RELIEF * age * (D / 400) ** 0.3 * (1.0 if ring == 1.0 else 0.6 * rng.uniform(0.7, 1.3))
            wander, arcs = ring_noise(rng, 11, 1), ring_noise(rng, 17, 1)
            at_ring = ring * (1 + 0.3 * (wander(az) - 0.5) + 0.07 * self.warp2[idx])
            arc = smooth(0.12, 0.45, arcs(az + 0.2 * self.warp[idx]) + 0.25 * self.warp2[idx])
            range_, wall = 0, 0
            for tall, shift in self.blocks(D * ring):               # two rows of mountain blocks, overlapping end to end
                x = r - at_ring - shift(az + 0.03 * self.warp2[idx]) - 0.035 * self.warp2[idx] - 0.012 * self.rough[idx]        # landslides bite into the edge
                w = np.where(x < 0, np.exp(-(x / 0.035) ** 2), np.exp(-np.abs(x) / (0.13 if ring >= 1 else 0.07)))     # a cliff towards the basin, a long back slope
                range_, wall = np.maximum(range_, w * tall(az + 0.03 * self.warp2[idx])), np.maximum(wall, w)
            prof += 1.05 * height * range_ * np.clip(1 + 0.5 * self.warp2[idx], 0.5, 1.4) * arc * lean
            self.rock[idx] = np.maximum(self.rock[idx], (wall * arc).astype(np.float32))
            hills.append((ring, height, at_ring, arc))
            self.A[idx] += (16 * age * range_ * arc).astype(np.float32)
        if sculpt:
            furrow = ring_noise(rng, 200, 1)
            f = furrow(az + 0.09 * self.warp2[idx]) - 0.5
            prof += 2800 * RELIEF * age * f * smooth(0.95, 1.2, r) * (1 - smooth(1.4, 2.6, r)) * end * np.clip(0.6 + self.warp[idx], 0, 1.3)
        lobes = ring_noise(rng, 23, 1)(az + 0.15 * self.warp[idx])
        blanket = smooth(0.95, 1.1, r) * (1 - smooth(1.5, 2.5, r / (0.6 + 0.8 * lobes))) * end
        # the ejecta is rock from its own depth: each great impact leaves a province of its own tone and hue
        province = smooth(0.8, 1.1, r) * (1 - smooth(1.3, 2.6, r / (0.5 + lobes) * (1 + 0.2 * self.warp2[idx])))
        province *= np.clip(0.8 + 1.4 * self.patchy[idx] + 0.5 * self.warp2[idx], 0, 1.3) * (1 - self.mare[idx]) * min(age, 1) * end
        tone = rng.choice((-1, 1)) * rng.uniform(14, 30)
        self.A[idx] += (tone * province).astype(np.float32)
        self.T[idx] += (rng.choice((-1, 1)) * rng.uniform(0.3, 0.7) * province).astype(np.float32)
        # the ejecta came in along the radius: long low swells pointing at the basin, breaking up outwards
        swell = ring_noise(self.extra, 420, 2)(az + 0.05 * self.warp2[idx]) - 0.5
        prof += blanket * age * RELIEF * (500 * (D / 400) ** 0.3 + 420 * swell * np.clip(1 + 1.2 * self.warp2[idx], 0, 2))
        erase = 0.85 * min(age, 1) * (1 - smooth(1.0, 2.0, r))
        H[idx] += (erase * (self.base[idx] - H[idx]) + prof).astype(np.float32)
        self.base[idx] += (-depth * (1 - smooth(0.35, 1.05, r))).astype(np.float32)
        for ring, height, _, _ in hills:
            self.hills(lat, lon, rad * ring, 0.4 * height)
        self.T[idx] += (0.8 * erase * (-0.35 - self.T[idx] + 0.5 * self.warp2[idx])).astype(np.float32)
        cover = erase * self.mare[idx]
        self.A[idx] += (cover * (146 - self.A[idx])).astype(np.float32)
        self.mare[idx] *= 1 - erase
        spokes = ring_noise(rng, 140, 1)(az + 0.12 * self.warp[idx] + 0.05 * self.warp2[idx])
        apron = smooth(0.95, 1.15, r) * (1 - smooth(1.3, 2.7, r)) * end
        self.A[idx] += (26 * min(age, 1) ** 2 * apron * (spokes - 0.35) * np.clip(1 + self.warp2[idx], 0, 2) * (1 - self.mare[idx])).astype(np.float32)

    def blocks(self, D):
        """Mountain blocks along a ring of diameter D (km), as two rows: (height 0..1.3, offset from the ring) by azimuth. A range on the Moon is a chain of separate massifs
        25-70 km long with saddles between them, not a noisy ridge."""
        e, rows, a = self.extra, [], np.linspace(0, 2 * np.pi, 4096, endpoint=False)
        for row in range(2):
            n = max(5, int(np.pi * D / e.uniform(55, 80)))
            at = (np.arange(n) + e.uniform(-0.3, 0.3, n) + 0.5 * row) * 2 * np.pi / n
            half, tall, shift = e.uniform(0.5, 0.95, n) * 2 * np.pi / n, e.uniform(0.45, 1.25, n) * (e.random(n) < 0.9) * (0.7 if row else 1), e.uniform(-0.03, 0.03, n) + (0.09 if row else 0)
            high, off = np.zeros(4096), np.zeros(4096)
            for c, l, t, o in zip(at, half, tall, shift):
                x = np.abs((a - c + np.pi) % (2 * np.pi) - np.pi) / l
                bump = t * (1 - smooth(0.45, 1.0, x))
                off = np.where(bump > high, o, off)
                high = np.maximum(high, bump)
            k = np.exp(-0.5 * (np.minimum(np.arange(4096), 4096 - np.arange(4096)) / (4096 / n * 0.12)) ** 2)
            off = np.fft.irfft(np.fft.rfft(off) * np.fft.rfft(k / k.sum()), 4096)

            def by(v):
                v = np.append(v, v[0])

                def f(az):
                    q = (az % (2 * np.pi)) / (2 * np.pi) * 4096
                    i = np.minimum(q.astype(np.int32), 4095)
                    return v[i] + (v[i + 1] - v[i]) * (q - i)
                return f
            rows.append((by(high), by(off)))
        return rows

    def hills(self, lat, lon, ring, height):
        """Single hills scattered along a ring: what stuck out of the ejecta. Many small, few large, most of them drawn out along the ring."""
        e = self.extra
        for _ in range(int(ring * R / 1000 * 0.35)):
            a = e.uniform(0, 6.3)
            p = offset(lat, lon, a, ring * (1 + e.normal(0.06, 0.16)))
            size = min(3.5 * e.random() ** -0.6, 16) * 1000 / R                   # radius
            idx, dist, az = self.g.patch(p[0], p[1], size * 3)
            stretch, turn = e.uniform(1.0, 2.2), a + np.pi / 2 + e.normal(0, 0.5)
            r = dist / size * np.sqrt((np.cos(az - turn) / stretch) ** 2 + (np.sin(az - turn) * stretch ** 0.5) ** 2)
            tall = min(height, 0.30 * size * R) * e.uniform(0.35, 1.0)
            self.H[idx] += (tall * (1 - smooth(0.0, 1.35, r))).astype(np.float32)

    def great(self, lat, lon, D):
        """A great old crater: low scalloped rim, slumped walls, and a wide flat floor of dark lava whose ash dusts the land outside in
        blotches. Returns the lava level."""
        rng, H = self.rng, self.H
        rad = D * 500 / R
        idx, dist, az = self.g.patch(lat, lon, min(rad * 3, np.pi))
        n, b = self.rough[idx], self.block[idx]
        wob = sum(rng.normal(0, 0.035 / k ** 0.6) * np.cos(k * az + rng.uniform(0, 6.3)) for k in range(2, 9))
        r = dist / rad * (1 + wob + 0.035 * self.warp2[idx] + 0.02 * n)
        ground = float(np.median(H[idx][(r > 1.0) & (r < 1.5)]))
        depth, rim = 2600 * (D / 150) ** 0.4, 1500 * RELIEF * (D / 150) ** 0.4
        wall = np.clip((r - 0.8) / 0.2, 0, 1)
        steps = wall * 3 + 0.7 * self.warp2[idx] + 0.3 * b                                   # the wall slumped inwards in three broken terraces
        terrace = np.clip((np.floor(steps) + smooth(0.3, 1.0, steps - np.floor(steps))) / 3, 0, 1)
        lip = rim * (0.75 + 0.5 * ring_noise(rng, 14, 1)(az)) * (1 + 0.25 * b)
        inner = -depth + (depth + lip) * (0.55 * wall + 0.45 * terrace * smooth(0, 0.15, wall))
        outer = lip * np.maximum(r, 1) ** -4.0 * (1 - smooth(2.0, 2.9, r))
        spokes = ring_noise(rng, 170, 1)(az + 0.12 * self.warp2[idx]) - 0.5
        outer += (0.5 * rim * spokes + 0.35 * rim * b) * smooth(1.0, 1.1, r) * np.exp(-((r - 1.15) / 0.5) ** 2)
        cover = 1 - smooth(1.0, 1.7, r)
        new = H[idx] + cover * (0.85 + 0.15 * smooth(1.0, 0.85, r)) * (ground - H[idx]) + np.where(r < 1, inner, outer)
        level = ground - depth + 330
        surf = level + 40 * self.warp2[idx] - 160 * smooth(0.75, 0.2, r)        # it sagged a little in the middle as it cooled
        lava = smooth(120, -40, new - surf) * (r < 1)
        H[idx] = (new + lava * (surf + 14 * n - new)).astype(np.float32)
        self.base[idx] += (0.8 * (1 - smooth(0.7, 1.0, r)) * (level - self.base[idx])).astype(np.float32)
        self.mare[idx] = np.maximum(self.mare[idx] * (1 - 0.8 * cover), lava)
        self.rock[idx] = np.maximum(self.rock[idx], 0.5 * np.exp(-((r - 0.97) / 0.12) ** 2)).astype(np.float32)
        self.A[idx] += (0.7 * cover * (146 - self.A[idx])).astype(np.float32)
        ash = smooth(1.75, 0.85, r + 0.42 * self.patchy[idx] + 0.16 * self.warp2[idx] + 0.05 * n)
        self.A[idx] += (np.maximum(lava, 0.62 * ash) * (76 + 7 * self.warp2[idx] + 6 * self.patchy[idx] - self.A[idx])).astype(np.float32)
        self.T[idx] *= 1 - 0.8 * np.maximum(lava, ash)
        return level

    def flood(self, q, level, tone, hue):
        """Lava erupts inside the basins (q < 0.7; q = distance / basin radius) and runs wherever the ground lets it: it covers what is
        below its surface AND connected to a vent, so it follows gaps and stops against mountains. The surface drops away outside the
        basin. Then separate flows are laid over it."""
        H, rng = self.H, self.rng
        surf = level - 1400 * smooth(0.9, 2.5, q)
        depth = surf - H + 20 * self.fine
        wet = connected((depth > 0) & (q < 2.8), q < 0.7)
        depth = np.where(wet, depth, -1000).astype(np.float32)
        lava = smooth(0, 40, depth)                                     # lava hides what it covers: the shore is a line, however crooked
        old = self.mare.copy()                  # a neighbour's lava lapping onto an older sea at the same level leaves no lace of thin edges
        lava *= 1 - old * (1 - smooth(100, 900, depth))
        fill = smooth(0, 90, depth)
        H += (fill * (surf + 0.1 * (H - surf) + 45 * self.warp + 12 * self.rough - H)).astype(np.float32)       # buried rims ghost through
        self.mare[:] = np.maximum(self.mare, smooth(0, 150, depth))
        thin = (1 - smooth(300, 2000, depth)) * (1 - old)
        self.A += (lava * (tone + 9 * thin + 4 * self.warp2 + 3 * self.rough - self.A)).astype(np.float32)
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
            idx, dist, az = self.g.patch(float(lat), float(lon), min(np.pi, length * ell * 2.5))     # all it can reach: a smaller patch cuts it off along a meridian
            r = dist / length * np.sqrt((np.cos(az - axis) / ell) ** 2 + (np.sin(az - axis) * ell ** 0.4) ** 2)
            finger = ring_noise(rng, 90, 1)
            r *= 1 + 0.9 * (finger(az + 0.3 * self.warp[idx]) - 0.5) + 0.4 * self.warp2[idx] + 0.13 * self.rough[idx]
            # the vent end is faint and the front distinct: a flow reads as having run outwards
            cover = smooth(1.12, 0.9, r) * (0.3 + 0.7 * smooth(0.1, 0.95, r)) * lava[idx]
            self.A[idx] += (cover * (tone + ((7, -6, 8)[n] if big else rng.uniform(-8, 8)) - self.A[idx])).astype(np.float32)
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
        self.A[rr, cc] += 4 * v * np.sign(depth)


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
    sizes_km = [BASIN * v for v in [rng.uniform(560, 660)] + list(rng.uniform(420, 540, 4)) + list(rng.uniform(180, 330, 9))]
    out = []
    for i, D in enumerate(sizes_km):
        rad = D * 500 / R
        for _ in range(50):
            if 0 < i < 5 and rng.random() < 0.15:
                la0, lo0, D0 = out[int(rng.integers(len(out)))]
                p = offset(la0, lo0, rng.uniform(0, 6.3), (rad + D0 * 500 / R) * rng.uniform(0.65, 1.0))
            else:
                p = tuple(float(a[0]) for a in places(rng, 1))
            if all(angle(p, (a, b)) > (1.05 if i < 5 else 0.7) * (rad + d * 500 / R) for a, b, d in out):       # the great ones keep apart: separate round seas, not one ocean
                break
        out.append((p[0], p[1], float(D)))
    return out


def build(w=4096, seed=1, battered=2):
    """One history, each step reading what the earlier ones left: impacts erase what was near them, lava comes up where the crust ended
    lowest (so it gathers where basins overlap), and ridges, rilles, graben and fractured craters follow the lava's basins and shores."""
    from cupyx.scipy.ndimage import gaussian_filter
    t0 = time.time()
    m = Mun(w, seed)
    rng, g = m.rng, m.g
    U = rng.uniform
    deg = np.radians

    def jitter():
        return U(0.92, 1.08)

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

    def stamp_all(which, f):
        """Small round craters in bulk, the rest one by one."""
        which = np.asarray(which)
        bulk = (D[which] < SMALL) & (np.abs(lat[which]) < np.radians(71))
        m.small_craters(lat[which][bulk], lon[which][bulk], D[which][bulk], f[which][bulk])
        for i in which[~bulk]:
            stamp(i, f[i])

    def rock_work(amount=0.6, rounds=60):
        """Mountains weather into spurs and gullies, and loose rock slides off whatever is too steep."""
        m.H = cp.asnumpy(m.rockfall(m.spurs(m.rockfall(cp.asarray(m.H), rounds), amount, longest=20e3, octaves=4, mountains=cp.asarray(smooth(0.15, 0.5, m.rock))), 6))

    def stamp(i, f):
        d = float(D[i])
        k = rng.random()
        ell = U(1.25, 1.8) if k < 0.03 else 1.0
        m.crater(float(lat[i]), float(lon[i]), d, float(f), ell=ell, axis=U(0, 6.3))
        if 12 < d and 0.90 < k < 0.92:                     # doublet
            la, lo = offset(float(lat[i]), float(lon[i]), U(0, 6.3), d * 420 / R)
            m.crater(la, lo, d * U(0.7, 1), float(f))

    worn, land, sea, hits = BATTERED[battered]

    def pelt(d, la, lo, f):
        """Stamp these, drawing from the battering's own numbers: large first, small ones in bulk."""
        m.rng = m.pelt
        bulk = (d < SMALL) & (np.abs(la) < np.radians(71))
        t = SPECKLE * m.pelt.random(len(d)) ** 2.2 * np.clip(1 + 1.5 * looked(m.warp, la, lo), 0.2, 1.6) * (1 - looked(m.mare, la, lo))        # floors from the ground's own grey to dark: most hardly differ, a few stand out
        for i in np.flatnonzero(~bulk)[np.argsort(-d[~bulk])]:
            m.crater(float(la[i]), float(lo[i]), float(d[i]), float(f[i]), tone=float(t[i]))
        m.small_craters(la[bulk], lo[bulk], d[bulk], f[bulk], t[bulk])
        m.rng = rng

    def crowd(stages):
        """One stage's share of the worn craters: the highlands are craters on craters, crowded here, open there."""
        e = m.pelt
        k = int(worn * area * (3.5 ** -2 - 25. ** -2) / stages)
        d, (la, lo), f = sizes(e, k, 3.5, 25.), places(e, k), 0.12 + 0.6 * e.random(k) ** 2
        keep = e.random(k) < np.clip(0.7 + 1.8 * looked(m.patchy, la, lo), 0.12, 1)
        pelt(d[keep], la[keep], lo[keep], f[keep])

    def later():
        """What has fallen since the seas, in every state from sharp to almost gone; and the great craters' own share, on rim and floor."""
        e = m.pelt
        top = max(land, sea)
        k = int(top * area * (2.5 ** -2 - 18. ** -2))
        d, (la, lo), f = sizes(e, k, 2.5, 18.), places(e, k), 0.15 + 0.8 * e.random(k) ** 1.6
        wet = looked(m.mare, la, lo)
        keep = e.random(k) < (land + (sea - land) * wet) / top * np.clip(0.75 + 1.5 * looked(m.patchy, la, lo), 0.1, 1)
        d, la, lo, f = d[keep], la[keep], lo[keep], f[keep]
        for c, size, _ in greats:
            for _ in range(hits):
                p = offset(*c, e.uniform(0, 6.3), size * 500 / R * e.uniform(0.45, 1.15))
                d, la, lo, f = np.append(d, sizes(e, 1, 6., 32.)), np.append(la, p[0]), np.append(lo, p[1]), np.append(f, e.uniform(0.35, 0.8))
        pelt(d, la, lo, f)

    def looked(a, la, lo):
        return a[np.clip(((np.pi / 2 - la) / np.pi * g.h).astype(int), 0, g.h - 1), ((lo + np.pi) / (2 * np.pi) * g.w).astype(int) % g.w]

    # old craters and basins interleaved: each basin wipes the craters round it, later craters collect on top
    cuts = np.linspace(0, nold, len(order) + 2).astype(int)
    for k, i in enumerate([None] + order):
        if i is not None:
            la, lo, d = plan[i]
            m.basin(la, lo, d, U(0.6, 0.85), sculpt=d > 400 * BASIN)
        m.H = cp.asnumpy(m.gauss(cp.asarray(m.H), CREEP))          # dust creep between one basin and the next: the oldest craters end up softest
        crowd(len(order) + 1)
        stamp_all(np.arange(cuts[k], cuts[k + 1]), np.minimum(fresh, 0.6))
    rock_work(0.35)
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
        if covered > 0.12:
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
        coast = smooth(0.45, 0.75, q) * smooth(1.6, 1.1, q) * np.clip(0.95 + 0.9 * m.warp, 0.25, 1.4)
        m.H = cp.asnumpy(m.valleys(cp.asarray(m.H), cp.asarray(coast, cp.float32)))
        level = np.percentile(m.H[q < 0.9][::7], FILL)
        warm = rng.random() < 0.5
        m.flood(q, level, 82, U(0.25, 0.6) if warm else -U(0.25, 0.6))
    m.basin(*bull, 1.1, rings=(0.45, 0.72, 1.0, 1.4))      # strikes after the seas: its ejecta buries them
    rad = bull[2] * 500 / R                        # and a little lava wells up at its centre
    idx, dist, _ = g.patch(bull[0], bull[1], rad * 1.4)
    r = dist / rad * (1 + 0.16 * m.warp[idx] + 0.05 * m.warp2[idx])
    qb = np.full(m.H.shape, 9, np.float32)
    qb[idx] = r / 0.34
    m.flood(qb, np.percentile(m.H[qb < 0.9], 70), 82, -0.4)

    # great craters. Each looks for pale open ground near its place on stock's Mun; lava welled up in them
    m.rng = rng = np.random.default_rng(seed + 9500)            # the same draws however battered the ground is
    U = rng.uniform
    greats = []
    for la, lo, d in [*GREAT, TWINS]:
        home = (deg(la), deg(lo))
        best = None
        for _ in range(500):
            c = offset(*home, U(0, 6.3), 0.7 * rng.random() ** 0.7)
            idx, dist, _ = g.patch(c[0], c[1], d * 800 / R)
            taken = m.mare[idx][::9, ::9].mean() + 0.6 * m.rock[idx][::9, ::9].mean()
            crowd = sum(max(0, 1.25 - angle(c, o[0]) / ((d + o[1]) * 500 / R)) for o in greats) + max(0, 1 - angle(c, bull[:2]) / ((d + bull[2]) * 500 / R))
            cost = round(3 * taken + 4 * crowd + 0.6 * angle(c, home), 1)             # rounded: the battering's strength must not move them
            if best is None or cost < best[0]:
                best = (cost, c)
        c = best[1]
        if (la, lo, d) == TWINS:                 # a double asteroid: two craters side by side in one dark smudge
            a = U(0, 6.3)
            idx, dist, _ = g.patch(c[0], c[1], d * 1700 / R)
            m.great(*c, d)
            m.great(*offset(*c, a, d * 1020 / R), d * 0.86)
            greats.append((c, d * 1.7, None))
        else:
            greats.append((c, d * jitter(), None))
            greats[-1] = (c, greats[-1][1], m.great(*c, greats[-1][1]))
    # the ones with lower ground within reach spill over and cut a canyon down to it
    smoothed = cp.asnumpy(m.gauss(cp.asarray(m.H), 6000))
    options = []
    for c, d, level in greats[:-1]:
        idx, dist, _ = g.patch(c[0], c[1], min(d * 4500 / R, 1.3))
        lower = np.zeros(m.H.shape, bool)
        q = dist / (d * 500 / R)
        lower[idx] = (smoothed[idx] < level - 300) & (q > 2.4) & (q < 9)
        if lower.any():
            options.append((float(np.where(lower[idx], q, 9).min()), c, d, level, lower))
    for q, c, d, level, lower in sorted(options, key=lambda o: o[0])[:4]:
        lake = np.zeros(m.H.shape, bool)
        idx, dist, _ = g.patch(c[0], c[1], d * 500 / R)
        lake[idx] = dist < d * 350 / R
        length, deepest, end = m.canyon(cp.asarray(lake), cp.asarray(lower), level, d * U(0.13, 0.17), U(6, 9), 74)
        print(f"  canyon from great crater {np.degrees(c[0]):.0f}, {np.degrees(c[1]):.0f} to {end[0]:.0f}, {end[1]:.0f}: {length:.0f} km, cut {deepest:.0f} m deep")
    print("  great craters (lat, lon, km):", "; ".join(f"{np.degrees(c[0]):.0f}, {np.degrees(c[1]):.0f}, {d:.0f}" for c, d, _ in greats))

    # smaller craters that lava reached from below, in loose groups: stock's dark spots. Not all of them, or it is a pickleball
    m.rng, e = m.extra, m.extra
    spots = 0
    while spots < 85:
        p = tuple(float(a[0]) for a in places(e, 1))
        d = float(sizes(e, 1, 9., 42.)[0])
        if at(g, m.mare, p) > 0.1 or e.random() > np.clip(0.35 + 2.2 * at(g, m.warp, p), 0.04, 1) or any(angle(p, c) < (d + 1.25 * gd) * 500 / R for c, gd, _ in greats):
            continue
        m.crater(*p, d, float(e.uniform(0.45, 0.75)), flooded=True)
        spots += 1
    m.rng = rng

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
        if 0.35 < at(g, soft, p) < 0.75 and all(angle(p, c) > 0.8 * d * 1000 / R for c, d, _ in greats):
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

    # billions of years of small impacts mix the dust: old borders soften a little
    rock_work(0.25)
    m.A, m.T = (cp.asnumpy(m.garden(cp.asarray(a, cp.float32))) for a in (m.A, m.T))

    later()
    young = [i for i in range(nold, n) if D[i] < 26 or all(angle((lat[i], lon[i]), c) > (0.9 * d + D[i]) * 500 / R for c, d, _ in greats)]
    stamp_all(young, fresh)

    # secondary chains point back at the great basins that threw them
    for la, lo, d in (bull, plan[0], plan[1], plan[2]):
        for _ in range(2 if (la, lo, d) != bull else 6):
            a, q, size = U(0, 6.3), U(1.6, 2.4) * d * 500 / R, U(6, 11)
            for j in range(rng.integers(6, 13)):
                p = offset(la, lo, a, q + (j + U(-0.3, 0.3)) * size * 850 / R)
                if rng.random() < 0.85:
                    m.crater(*p, size * U(0.5, 1.2), U(0.4, 0.7), ell=U(1.1, 1.6), axis=a)

    # the youngest: one ray crater on the lava that faces Kerbin, three lesser ones, a scatter of small bright ones. Real sizes (Tycho is about 85 km, Kepler 30), short rays: Tycho's would
    # wrap round a world this small
    m.rng = rng = np.random.default_rng(seed + 9000)            # the same places however battered the rest is
    U, rayed = rng.uniform, []
    for d, strength, reach, dark in ((U(40, 50), 1.0, 12, True), (U(24, 32), 0.85, 10, True), (U(22, 30), 0.8, 10, False), (U(16, 22), 0.8, 10, False)):
        best = None
        for _ in range(3000):
            p = tuple(float(a[0]) for a in places(rng, 1))
            near = min([9.] + [angle(p, o) for o in rayed]) < 1.0 or any(angle(p, c) < (gd + d) * 500 / R for c, gd, _ in greats)
            cost = 9 * near + 3 * dark * (at(g, m.mare, p) < 0.5) + (0 if rayed else 2 * max(0, abs(p[1]) - 0.7) + 2 * max(0, abs(p[0]) - 0.6))
            if best is None or cost < best[0]:
                best = (cost, p)
        p = best[1]
        rayed.append(p)
        m.crater(p[0], p[1], d, 1.0)
        m.secondaries(p[0], p[1], d, m.rays(p[0], p[1], d, strength, reach=reach))
        print(f"  ray crater {np.degrees(p[0]):.0f}, {np.degrees(p[1]):.0f}, {d:.0f} km")
    for _ in range(45):
        p = tuple(float(a[0]) for a in places(rng, 1))
        d = float(sizes(rng, 1, 3.5, 14.)[0])
        m.crater(p[0], p[1], d, 1.0)
        m.rays(p[0], p[1], d, U(0.45, 0.95), reach=U(4, 9))
    m.H = cp.asnumpy(m.rockfall(m.spurs(m.rockfall(cp.asarray(m.H), 25), 0.12, longest=6e3, octaves=2), 4))
    H, A = m.H, m.A
    # highlands: high ground is paler, and here and there old lava buried under ejecta shows as dim patches
    high = 1 - m.mare
    A += 15 * np.clip((H - np.median(H)) / 4500, -1, 1) * high
    buried = smooth(0.02, 0.3, m.noise(3.5, 6, 97, 0.65) + 0.05 * m.rough)
    A -= 34 * buried * high
    m.T += 0.3 * buried * high
    se, sn = m.slope(cp.asarray(H))
    steep = cp.asnumpy(cp.degrees(cp.arctan(cp.hypot(se, sn))))
    A += (24 * smooth(14, 32, steep) - 4) * (1 - 0.3 * m.mare)                      # dust slides off steep slopes and bares fresh pale rock
    A += (5 * m.fine + 4 * m.rough) * (1 - 0.3 * m.mare)
    H += (14 * m.fine + 10 * m.rough) * (1 - 0.85 * m.mare) * np.clip(0.55 + 1.3 * m.patchy + 0.6 * m.warp2, 0.08, 1.3)
    d = H - np.median(H)

    def limit(d, share, top=H_HI - H_MID, low=H_MID - H_LO):
        """Bend heights beyond share of the limits so that they stay inside them."""
        for side, lim in ((d > 0, top), (d < 0, low)):
            knee = share * lim
            over = np.maximum(np.abs(d[side]) - knee, 0)
            d[side] = np.sign(d[side]) * (np.minimum(np.abs(d[side]), knee) + (lim - knee) * np.tanh(over / (lim - knee)))
        return d
    broad = cp.asnumpy(m.gauss(cp.asarray(d, cp.float32), 22e3))
    detail = d - broad
    broad = limit(broad, 0.3, 0.62 * (H_HI - H_MID), 0.75 * (H_MID - H_LO))         # sink whole highlands, not their summits
    span = int(45e3 / m.px)                                                         # and shrink a range as a whole if it is still too tall
    tallest = cp.asnumpy(m.gauss(maximum_filter(cp.asarray(detail, cp.float32), span, mode="wrap"), 15e3))
    detail *= np.where(detail > 0, np.clip((0.93 * (H_HI - H_MID) - broad) / np.maximum(tallest, 1), 0.2, 1), 1)
    d = limit(broad + detail, 0.93)
    H = H_MID + d
    cl = m.g.clat[:, None]
    print(f"seed {seed}: {n} craters in {time.time() - t0:.0f} s; lava {float((m.mare * cl).sum() / (cl.sum() * m.g.w)):.0%}; height {H.min():.0f} .. {H.max():.0f}")
    A = np.where(A > 140, 140 + 44 * np.tanh((A - 140) / 60), A)      # the palest dust levels off, about where stock's does
    A = np.where((A < 90) & (m.mare < 0.5), 90 - 28 * np.tanh((90 - A) / 28), A)                # nor does overlap make a spot black
    A += m.glow * np.clip(1 - A / 235, 0, 1)
    T = HUE * np.clip(m.T, -1, 1)[..., None]      # brown <-> slate blue
    tint = np.array([1.0, 0.992, 0.98], np.float32) + T * np.array([0.085, 0.004, -0.10], np.float32)
    color = np.clip(np.clip(A * TONE, 28, 250)[..., None] * tint, 0, 255).astype(np.uint8)
    return H.astype(np.float32), color, np.uint8(255 * np.clip(m.mare, 0, 1))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--w", type=int, default=4096)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--battered", type=int, default=2, choices=(1, 2, 3))
    ap.add_argument("--out", default=f"{ROOT}/logs/procMun/mun.npz")
    a = ap.parse_args()
    H, color, lava = build(a.w, a.seed, a.battered)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    np.savez(a.out, height=H, color=color, lava=lava)
