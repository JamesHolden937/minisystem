#!/usr/bin/env python3
"""Procedural Mun: height (m) and colour maps built as one history. Offline prototype, nothing in game reads it.

  .venv/bin/python tools/procMun.py [--w 4096] [--seed 1]   -> logs/procMun/mun.npz (height, color, lava; row 0 = north, lon -180 left)

The history (build()); every landmark has a cause, and noise only roughens edges:
  1. Crust and ancient basins, whose rims stay as uplands. Many craters. The first lava spreads over the broad lowlands and pales.
     Between epochs dust creeps downhill (diffusion), so age shows as softness and crowding, youth as sharp edges.
  2. Two middle-aged basins. The western one stays low; the northern one fills with dust and becomes a pale plain.
  3. The great impact in the east. It came in from the east, so the rim it pushed up in the west is the one high mountain range. Its ejecta
     buries the craters around it; opposite to it the crust shatters. Three later craters on its low eastern rim become bays.
  4. A comet torn apart by Kerbin's tides hits the side facing Kerbin as a string of basins. The last one breaks through the range.
  5. Lava fills the string and the great basin, drowning some low ground around them. Pools overflow into a lower neighbour along the
     cheapest route, so shallow channels link them. The westernmost pool drains west over high, shattered ground: there the same channel
     had to cut kilometres deep, which is the canyon.
  6. A pair of craters in the south (a double asteroid), then the giant young crater on the far side, then small fresh ones.
Lon 0 is taken as the side facing Kerbin: not checked in game. Roll the maps if it is not.
"""
import argparse
import os
import time

import cupy as cp
import numpy as np
from cupyx import scatter_add
from cupyx.scipy.ndimage import gaussian_filter1d, label

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = 500e3                 # Mun radius at x2.5, m
H_LO, H_MID, H_HI = 4030., 11000., 20630.   # limits and median, m above the radius: about the current Mun's (x2.5)
DENSITY = 0.055           # craters wider than D km, per km2: DENSITY * D^-2 (lunar highlands are about 0.05)
D_MIN = 1.8
DEEPEN = 1.75             # crater depth and rim over the lunar values, so they read in game


# ---- small helpers -------------------------------------------------------------------------------------------------------------------
def smooth(a, b, x):
    xp = cp.get_array_module(x)
    t = xp.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def hash01(i, j, k, seed):
    """Integer lattice -> 0..1 (int32 wrap is wanted)."""
    n = i * 374761393 + j * 668265263 + k * 1440662683 + ((seed * 1274126177 + 2**31) % 2**32 - 2**31)
    n = (n ^ (n >> 13)) * 1103515245
    return ((n ^ (n >> 16)) & 0xffff).astype(cp.float32) / 65535


def noise3(x, y, z, seed):
    """Value noise on 3D points, -1..1: no seam or pole pinching on the sphere."""
    xi, yi, zi = cp.floor(x), cp.floor(y), cp.floor(z)
    fx, fy, fz = x - xi, y - yi, z - zi
    fx, fy, fz = (f * f * (3 - 2 * f) for f in (fx, fy, fz))
    xi, yi, zi = (a.astype(cp.int32) for a in (xi, yi, zi))

    def lerp(a, b, t):
        return a + (b - a) * t

    def h(i, j, k):
        return hash01(xi + i, yi + j, zi + k, seed)
    return 2 * lerp(lerp(lerp(h(0, 0, 0), h(1, 0, 0), fx), lerp(h(0, 1, 0), h(1, 1, 0), fx), fy),
                    lerp(lerp(h(0, 0, 1), h(1, 0, 1), fx), lerp(h(0, 1, 1), h(1, 1, 1), fx), fy), fz) - 1


def polar_noise(az, v, na, seed):
    """Value noise over azimuth (na cells round the circle) and v, 0..1."""
    u = (az + np.pi) / (2 * np.pi) * na
    iu, iv = cp.floor(u), cp.floor(v)
    fu, fv = u - iu, v - iv
    fu, fv = fu * fu * (3 - 2 * fu), fv * fv * (3 - 2 * fv)
    iu, iv = iu.astype(cp.int32), iv.astype(cp.int32)

    def h(i, j):
        return hash01((iu + i) % na, iv + j, iv * 0 + 7, seed)
    a = h(0, 0) + (h(1, 0) - h(0, 0)) * fu
    b = h(0, 1) + (h(1, 1) - h(0, 1)) * fu
    return a + (b - a) * fv


def ring_noise(rng, n, smoothing=2):
    """A random periodic function of azimuth, 0..1 (numpy)."""
    v = rng.random(n)
    for _ in range(smoothing):
        v = (v + np.roll(v, 1) + np.roll(v, -1)) / 3
    v = (v - v.min()) / (v.max() - v.min())
    xp = np.linspace(-np.pi, np.pi, n, endpoint=False)
    return lambda az: np.interp(az, xp, v, period=2 * np.pi).astype(np.float32)


def offset(p, bearing, ang):
    """The point ang radians from p = (lat, lon) towards bearing (anticlockwise from east)."""
    lat, lon = p
    north, east = np.sin(bearing), np.cos(bearing)
    la = np.arcsin(np.clip(np.sin(lat) * np.cos(ang) + np.cos(lat) * np.sin(ang) * north, -1, 1))
    lo = lon + np.arctan2(east * np.sin(ang) * np.cos(lat), np.cos(ang) - np.sin(lat) * np.sin(la))
    return float(la), float((lo + np.pi) % (2 * np.pi) - np.pi)


def bearing_to(p, o):
    dlon = o[1] - p[1]
    return float(np.arctan2(np.cos(p[0]) * np.sin(o[0]) - np.sin(p[0]) * np.cos(o[0]) * np.cos(dlon), np.sin(dlon) * np.cos(o[0])))


def angle(a, b):
    return float(np.arccos(np.clip(np.sin(a[0]) * np.sin(b[0]) + np.cos(a[0]) * np.cos(b[0]) * np.cos(a[1] - b[1]), -1, 1)))


def antipode(p):
    return -p[0], float((p[1] + 2 * np.pi) % (2 * np.pi) - np.pi)


def vec(p):
    return np.array([np.cos(p[0]) * np.cos(p[1]), np.cos(p[0]) * np.sin(p[1]), np.sin(p[0])])


def deg(lat, lon):
    return float(np.radians(lat)), float(np.radians(lon))


def km(d):
    """Kilometres on the ground -> radians."""
    return d * 1000 / R


# ---- the body ------------------------------------------------------------------------------------------------------------------------
class Mun:
    """Maps live on the GPU; crater() works on numpy copies between cpu() and gpu()."""

    def __init__(self, w, seed):
        self.w, self.h = w, w // 2
        self.rng = np.random.default_rng(seed)
        self.seed = seed * 1000
        lat = np.pi / 2 - (np.arange(self.h) + 0.5) * np.pi / self.h
        lon = (np.arange(w) + 0.5) * 2 * np.pi / w - np.pi
        self.clat, self.slat = np.cos(lat).astype(np.float32), np.sin(lat).astype(np.float32)
        self.clon, self.slon = np.cos(lon).astype(np.float32), np.sin(lon).astype(np.float32)
        cl = cp.asarray(self.clat)[:, None]
        self.X, self.Y = cl * cp.asarray(self.clon), cl * cp.asarray(self.slon)
        self.Z = cp.broadcast_to(cp.asarray(self.slat)[:, None], self.X.shape)
        self.cl = cl
        self.px = np.pi * R / self.h                     # metres per pixel
        self.H = cp.zeros((self.h, w), cp.float32)
        self.A = cp.full((self.h, w), 160, cp.float32)   # albedo, 0..255
        self.T = cp.full((self.h, w), 0.15, cp.float32)  # hue: -1 cool grey .. 1 tan
        self.mare = cp.zeros((self.h, w), cp.float32)    # lava cover
        self.rock = cp.zeros((self.h, w), cp.float32)    # mountain walls, where rockfall carves spurs

    def next_seed(self):
        self.seed += 11
        return self.seed

    def fbm(self, freq, octaves, gain=0.5):
        s, acc, amp, tot = self.next_seed(), 0, 1.0, 0
        for o in range(octaves):
            acc = acc + amp * noise3(self.X * freq + 17.1 * o, self.Y * freq + 5.3 * o, self.Z * freq + 29.7 * o, s + o)
            tot, amp, freq = tot + amp, amp * gain, freq * 2.03
        return (acc / tot).astype(cp.float32)

    def field(self, sigma):
        """Smooth random hills of one size (metres), about -2..2: blurred white noise, so no grid shows through."""
        a = self.gauss(cp.random.default_rng(self.next_seed()).standard_normal(self.H.shape, dtype=cp.float32), sigma)
        return a / self.gauss(a * a, max(sigma * 6, 60e3)) ** 0.5

    def polar(self, p):
        """Angular distance and azimuth of every pixel seen from p."""
        up = self.X * vec(p)[0] + self.Y * vec(p)[1] + self.Z * vec(p)[2]
        east = -self.X * np.sin(p[1]) + self.Y * np.cos(p[1])
        n = vec((p[0] + np.pi / 2, p[1]))
        north = self.X * n[0] + self.Y * n[1] + self.Z * n[2]
        return cp.arctan2(cp.hypot(east, north), up).astype(cp.float32), cp.arctan2(north, east).astype(cp.float32)

    def gauss(self, a, sigma):
        """Gaussian blur, sigma in metres on the ground: this is also dust creep, which is diffusion."""
        k = cp.arange(self.w // 2 + 1, dtype=cp.float32)
        f = cp.exp(-0.5 * (k * (sigma / R) / self.cl) ** 2)
        a = cp.fft.irfft(cp.fft.rfft(a, axis=1) * f, n=self.w, axis=1).astype(cp.float32)
        s = sigma / self.px
        pad = min(int(4 * s) + 2, self.h - 1)
        top, bottom = cp.roll(a[:pad][::-1], self.w // 2, 1), cp.roll(a[-pad:][::-1], self.w // 2, 1)
        return gaussian_filter1d(cp.concatenate([top, a, bottom]), s, axis=0)[pad:-pad].astype(cp.float32)

    def creep(self, sigma):
        """Ages the ground: dust creeps downhill, and stirred dust blurs the borders between colours."""
        self.H, self.A, self.T = self.gauss(self.H, sigma), self.gauss(self.A, sigma), self.gauss(self.T, sigma)

    def slope(self, H=None):
        """Ground slope towards east and north (m per m)."""
        H = self.H if H is None else H
        se = (cp.roll(H, -1, 1) - cp.roll(H, 1, 1)) / (2 * self.px * cp.maximum(self.cl, 0.02))
        up, down = cp.concatenate([cp.roll(H[:1], self.w // 2, 1), H[:-1]]), cp.concatenate([H[1:], cp.roll(H[-1:], self.w // 2, 1)])
        return se, (up - down) / (2 * self.px)

    def spurs(self, amount, longest=15e3, octaves=3, mask=1.0):
        """Rockfall gullies and spurs: stripes that run down the slope the ground already has, deeper where it is steeper."""
        lon_e = (-cp.asarray(self.slon)[None, :], cp.asarray(self.clon)[None, :])
        wave = longest
        for o in range(octaves):
            s = self.next_seed()
            se, sn = self.slope(self.gauss(self.H, max(wave * 0.3, 2800)))
            steep = cp.sqrt(se * se + sn * sn)
            e, n = -sn / (steep + 1e-6), se / (steep + 1e-6)                  # along the contour
            sl, cl = cp.asarray(self.slat)[:, None], self.cl
            v = (e * lon_e[0] - n * sl * cp.asarray(self.clon), e * lon_e[1] - n * sl * cp.asarray(self.slon), n * cl)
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
            gain = amount * wave * 0.16 * smooth(0.10, 0.45, steep) * mask
            self.H += (gain * (acc / tot - 0.15)).astype(cp.float32)
            wave *= 0.5

    def cells(self, freq):
        """Blocks of broken crust: one random number per 3D Voronoi cell, 0..1."""
        s = self.next_seed()
        P = [a * freq + 0.22 * self.field(0.45 * R / freq) + 0.10 * self.field(0.18 * R / freq) for a in (self.X, self.Y, self.Z)]
        C = [cp.floor(p).astype(cp.int32) for p in P]
        best, val = cp.full(self.H.shape, 9, cp.float32), cp.zeros(self.H.shape, cp.float32)
        for i in range(-1, 2):
            for j in range(-1, 2):
                for k in range(-1, 2):
                    c = (C[0] + i, C[1] + j, C[2] + k)
                    d = sum((P[a] - c[a] - hash01(c[0], c[1], c[2] + 977 * a, s)) ** 2 for a in range(3))
                    near = d < best
                    best = cp.where(near, d, best)
                    val = cp.where(near, hash01(c[0], c[1], c[2] + 5003, s), val)
        return val

    # ---- craters ----
    def cpu(self):
        for k in "HAT":
            setattr(self, k, cp.asnumpy(getattr(self, k)))
        if not hasattr(self, "grain"):
            self.grain = cp.asnumpy(self.field(1900))
        self.mare = cp.asnumpy(self.mare)

    def gpu(self):
        for k in ("H", "A", "T", "mare"):
            setattr(self, k, cp.asarray(getattr(self, k), cp.float32))

    def patch(self, p, ang):
        """Pixels within angle ang of p: index, angular distance and azimuth (numpy). Exact on the sphere."""
        lat, lon = p
        r0 = max(0, int((np.pi / 2 - lat - ang) / np.pi * self.h))
        r1 = min(self.h, int((np.pi / 2 - lat + ang) / np.pi * self.h) + 2)
        if abs(lat) + ang >= np.pi / 2:
            cols = np.arange(self.w)
        else:
            n = np.arcsin(np.sin(ang) / np.cos(lat)) / (2 * np.pi) * self.w + 2
            c = (lon + np.pi) / (2 * np.pi) * self.w
            cols = np.arange(int(c - n), int(c + n) + 1) % self.w
        cl, sl = self.clat[r0:r1, None], self.slat[r0:r1, None]
        cdl = self.clon[cols] * np.float32(np.cos(lon)) + self.slon[cols] * np.float32(np.sin(lon))
        sdl = self.slon[cols] * np.float32(np.cos(lon)) - self.clon[cols] * np.float32(np.sin(lon))
        sc, cc = np.float32(np.sin(lat)), np.float32(np.cos(lat))
        east, north, up = cl * sdl, sl * cc - cl * sc * cdl, sl * sc + cl * cc * cdl
        return np.ix_(np.arange(r0, r1), cols), np.arctan2(np.hypot(east, north), up), np.arctan2(north, east)

    def crater(self, p, D, fresh=0.0, ell=1.0, axis=0.0, peak=True):
        """One crater of rim diameter D (km), as it looked when new; creep() ages it later. fresh > 0 adds bright ejecta."""
        rng = self.rng
        rad = km(D) / 2
        idx, dist, az = self.patch(p, min(rad * 2.7 * ell, np.pi))
        r = dist / rad
        if ell != 1:
            r = r * np.sqrt((np.cos(az - axis) / ell) ** 2 + (np.sin(az - axis) * ell ** 0.4) ** 2)
        simple = D < 14
        depth = DEEPEN * 1000 * (0.196 * D if simple else 1.044 * D ** 0.301 * 0.98) * rng.uniform(0.85, 1.1)
        rim = DEEPEN * 1000 * (0.036 * D if simple else 0.236 * D ** 0.399)
        r = r * (1 + sum(rng.normal(0, 0.028 / k ** 0.5) * np.cos(k * az + rng.uniform(0, 6.3)) for k in (2, 3, 5)))
        if simple:
            inner = rim - depth + depth * np.minimum(r, 1) ** 2.2
        else:
            r = r * (1 + (0.06 if D < 60 else 0.09) * (ring_noise(rng, int(rng.integers(12, 24)), 1)(az) - 0.5))   # slumped in scallops
            flat = np.clip(0.42 + 0.0015 * D, 0.45, 0.58)
            t = np.clip((r - flat) / (1 - flat), 0, 1)
            wall = 0.62 * t ** 1.3 + 0.38 * smooth(0.82, 1.0, t)                       # terraced slope under a steep upper scarp
            grain = self.grain[idx]
            if D > 25:                                   # slices of wall that slid down: each bench wanders and dies out along the rim
                for k in range(2 if D < 60 else 4):
                    edge = rng.uniform(0.2, 0.85) + 0.50 * (ring_noise(rng, int(rng.integers(7, 14)), 1)(az) - 0.5)
                    x = (t - edge) / 0.10
                    wall = wall - 0.20 * np.clip(ring_noise(rng, int(rng.integers(6, 12)), 1)(az) * 2.2 - 1.0, 0, 1) * x * np.exp(-x * x)
                wall = np.where(t > 0.97, np.minimum(wall, 1), np.clip(wall, 0, 1)) * (t > 0)
            rough_half = ring_noise(rng, 5, 1)(az)              # melt lies smooth on one side of the floor, rubble on the other
            hummocks = 0.03 * min(D / 50, 1) * grain * (0.3 + 1.1 * rough_half)
            inner = rim - depth + depth * (wall + hummocks * (0.35 + 1.5 * t * (1 - t)))
            if peak and D > 20:
                n = 1 if D < 45 else int(rng.integers(5, 8))
                x, y = r * np.cos(az), r * np.sin(az)
                ridge = rng.uniform(0, 6.3)              # the peaks stand in a bent line, highest in the middle
                for k in range(n):
                    q = 0 if n == 1 else (k / (n - 1) - 0.5) * 0.34
                    side = 0 if n == 1 else rng.normal(0, 0.035) + 0.9 * q * q
                    dx = x - q * np.cos(ridge) + side * np.sin(ridge)
                    dy = y - q * np.sin(ridge) - side * np.cos(ridge)
                    size = rng.uniform(0.10, 0.16)
                    cone = 1 - np.hypot(dx, dy) / size / (0.7 + 0.6 * ring_noise(rng, 9, 1)(np.arctan2(dy, dx)))
                    inner = np.maximum(inner, rim - depth + depth * rng.uniform(0.35, 0.6) * (1 - 2.2 * abs(q)) * np.clip(cone, -0.05, None) * (1 + 0.12 * grain))
        out = np.maximum(r, 1)
        outer = rim * out ** -3.0 * (1 - smooth(1.8, 2.7, r))
        if D > 18:                                       # ejecta thrown out in rays: grooves and ridges that point at the crater
            streak = ring_noise(rng, 110, 1)(az)
            outer = outer * (1 + 1.1 * (streak - 0.5) * smooth(1.05, 1.4, r) + 0.22 * self.grain[idx] * min(D / 50, 1) * smooth(1.02, 1.25, r))
        # the ground it hit, as a plane, so craters on slopes stay on the slope
        H = self.H[idx]
        if D > 6:
            x, y = dist * np.cos(az), dist * np.sin(az)
            near = (r > 0.9) & (r < 1.4)
            M = np.stack([np.ones(near.sum()), x[near], y[near]], 1)
            c = np.linalg.lstsq(M.T @ M + 1e-9 * np.eye(3), M.T @ H[near], rcond=None)[0]
            ground = c[0] + c[1] * x + c[2] * y
        else:
            ground = H[r < 1.3].mean() if (r < 1.3).any() else H.mean()
        cover = 1 - smooth(0.92, 1.35, r)
        self.H[idx] = (H + cover * (ground - H) + np.where(r < 1, inner, outer)).astype(np.float32)
        if D > 8:                                        # it digs through thin lava
            dig = cover * min(1, (D - 8) / 14) * self.mare[idx]
            self.A[idx] += (dig * (128 - self.A[idx])).astype(np.float32)
            self.mare[idx] -= dig.astype(np.float32)
        if D > 45:                                       # its ejecta is rock from its own depth, with its own tone
            q = np.maximum(r - 0.6, 0) + 0.25 * self.grain[idx] * 0.3
            deep = np.exp(-(q / 0.8) ** 2) * (1 - self.mare[idx])
            self.A[idx] += (rng.uniform(-20, 14) * deep).astype(np.float32)
            self.T[idx] += (rng.uniform(-0.25, 0.3) * deep).astype(np.float32)
        if fresh > 0:
            q = np.maximum(r - 0.75, 0)
            self.A[idx] += (30 * fresh * np.exp(-(q / 0.7) ** 2)).astype(np.float32)

    def small_craters(self, lat, lon, D, fresh):
        """Many bowl craters under 14 km at once (GPU). Away from the poles only; overlapping ones mostly fall in different batches."""
        rng = self.rng
        batch = rng.integers(0, 12, len(D))
        for b in range(12):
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
                    depth, rim = DEEPEN * 196 * d * one(rng.uniform(0.85, 1.1, len(pick))), DEEPEN * 36 * d
                    H = self.H[rows, cols]
                    near = (r < 1.3).astype(cp.float32)
                    ground = (H * near).sum((1, 2), keepdims=True) / cp.maximum(near.sum((1, 2), keepdims=True), 1)
                    prof = cp.where(r < 1, rim - depth + depth * cp.minimum(r, 1) ** 2.2, rim * cp.maximum(r, 1) ** -3 * (1 - smooth(1.8, 2.6, r)))
                    cover = 1 - smooth(0.92, 1.35, r)
                    rr, cc = cp.broadcast_arrays(rows, cols)
                    scatter_add(self.H, (rr, cc), (cover * (ground - H) + prof).astype(cp.float32))
                    if d1 > 9:                           # deep enough to dig through thin lava
                        dig = cover * cp.clip((d - 8) / 14, 0, 1) * self.mare[rows, cols]
                        scatter_add(self.A, (rr, cc), (dig * (128 - self.A[rows, cols])).astype(cp.float32))
                        scatter_add(self.mare, (rr, cc), -dig.astype(cp.float32))
                    scatter_add(self.A, (rr, cc), (30 * f * cp.exp(-(cp.maximum(r - 0.75, 0) / 0.7) ** 2)).astype(cp.float32))

    def splash(self, p, D, strength, uprange, reach=5.0):
        """Bright ejecta of a young crater that came in at a slant from bearing uprange: petals to the sides and ahead, none behind."""
        rng = self.rng
        rad = km(D) / 2
        idx, dist, az = self.patch(p, min(rad * (reach + 1), np.pi))
        q = dist / rad
        ahead = np.cos(az - uprange)                     # 1 = back towards where it came from
        length = 1.3 + (reach - 1.3) * (0.25 + 0.75 * ring_noise(rng, 34, 1)(az) ** 1.6) * (1 - smooth(0.45, 0.95, ahead) * 0.95)
        fine = ring_noise(rng, 170, 1)(az)
        v = np.clip(1 - (q - 0.9) / (length - 0.9), 0, 1) ** 0.8 * smooth(0.6, 1.0, q)
        v *= 1 - smooth(1.2, 3.0, q) * 0.75 * (1 - fine)
        self.A[idx] += (strength * v).astype(np.float32)
        self.T[idx] += (0.35 * v * min(1, strength / 50) * (0.25 - self.T[idx])).astype(np.float32)

    def rain(self, share, smallest=D_MIN, largest=45.0, fresh=False):
        """Craters that fell during one epoch: a power law, so few large ones and many small ones."""
        rng = self.rng
        area = 4 * np.pi * (R / 1000) ** 2
        n = int(share * DENSITY * area * (smallest ** -2 - largest ** -2))
        D = (smallest ** -2 - rng.random(n) * (smallest ** -2 - largest ** -2)) ** -0.5
        D = D[(D < 16) | (rng.random(n) < 0.55)]         # thin out the middle sizes: equal holes everywhere is what reads as a pickleball
        lat, lon = np.arcsin(rng.uniform(-1, 1, len(D))), rng.uniform(-np.pi, np.pi, len(D))
        f = rng.random(len(D)) ** 3 * fresh
        small = (D < 14) & (np.abs(lat) < np.radians(71))
        self.small_craters(lat[small], lon[small], D[small], f[small])
        self.cpu()
        for i in np.flatnonzero(~small | ((f > 0.55) & (D > 4))):
            p = (float(lat[i]), float(lon[i]))
            if not small[i]:
                self.crater(p, float(D[i]), f[i], rng.uniform(1.2, 1.7) if rng.random() < 0.05 else 1.0, rng.uniform(0, 6.3))
            if f[i] > 0.55 and D[i] > 4:
                self.splash(p, float(D[i]), 45 * f[i], rng.uniform(-np.pi, np.pi), reach=4)
        self.gpu()
        self.mare = cp.clip(self.mare, 0, 1)
        return len(D)

    # ---- basins ----
    def basin(self, p, D, depth, rim, came_from=None, lean=0.0, inner=0.0, furrows=0.0, tone=0.0, hue=0.0, bury=0.0, ragged=1.0):
        """A giant impact. The rim is a chain of fault blocks split by radial cracks; it stands higher on the side away from came_from.
        Outside, ejecta buries what was there and cuts furrows that point at the centre."""
        dist, az = self.polar(p)
        rad = km(D) / 2
        s = self.next_seed()
        r = dist / rad * (1 + ragged * (0.20 * (polar_noise(az, az * 0, 6, s) - 0.5) + 0.03 * self.field(D * 90)) + 0.09 * (polar_noise(az, az * 0, 19, s + 1) - 0.5) + 0.012 * self.field(9e3))
        lr = cp.log(cp.maximum(r, 0.05))
        far = 1.0 if came_from is None else cp.clip(1 - lean * cp.cos(az - came_from), 0.12, None)
        self.H += (1 - smooth(0.9, 1.5, r)) * (self.gauss(self.H, D * 130) - self.H)
        if bury:
            old = 1 - smooth(1.5, 2.6, r + 0.5 * polar_noise(az, az * 0, 22, s + 2))
            self.H += bury * old * (self.gauss(self.H, 4500) - self.H)
        # mountains: broad swells and passes along the rim, single massifs on them; spurs() carves the massifs later
        massif = cp.clip(0.5 + 0.28 * self.field(min(D * 24, 15e3)), 0, 1.2)
        swell = polar_noise(az, az * 0, 13, s + 4)
        block = (0.25 + 0.80 * massif ** 1.3) * (0.45 + 0.75 * swell)
        wall = cp.where(r < 1, smooth(0.86, 0.99, r), cp.exp(-(cp.maximum(r, 1) - 1) / 0.24)) * (1 - smooth(1.5, 2.2, r))
        floor = 1 - smooth(0.74, 0.98, r)
        self.H += -depth * floor * (0.9 + 0.1 * smooth(0.7, 0.0, r)) + rim * far * wall * block
        self.H += 0.10 * depth * floor * self.soft
        self.rock = cp.maximum(self.rock * (1 - floor), smooth(0.05, 0.5, wall * far) * min(rim / 2500, 1))
        if inner:                                        # a second ring inside, only its tallest blocks survive
            at = 0.56 + 0.06 * (polar_noise(az, az * 0, 9, s + 8) - 0.5)
            stands = smooth(0.25, 0.75, polar_noise(az, lr / 0.09, 34, s + 9)) * smooth(0.45, 0.65, polar_noise(az, az * 0, 7, s + 10))
            stands = stands * smooth(-0.9, 0.7, self.field(11e3))
            self.H += inner * cp.exp(-((r - at) / 0.075) ** 2) * stands
            self.rock = cp.maximum(self.rock, cp.exp(-((r - at) / 0.07) ** 2) * stands)
        spokes = polar_noise(az + 0.03 * polar_noise(az, lr * 5, 30, s + 5), lr * 2.2, 90, s + 6)
        out = smooth(1.08, 1.3, r) * (1 - smooth(1.5, 2.5, r))
        self.H += furrows * (spokes - 0.55) * out * far
        self.H += 0.12 * rim * smooth(0.95, 1.1, r) * (1 - smooth(1.2, 2.3, r))
        self.H += 0.055 * depth * self.field(5e3) * smooth(0.8, 1.0, r) * (1 - smooth(1.2, 1.8, r))      # hummocks
        thin = polar_noise(az, lr * 6, 150, s + 7)
        apron = smooth(0.8, 1.05, r) * (1 - smooth(1.2, 2.3, r + 0.5 * (thin - 0.5) + 0.4 * self.soft))
        self.A += tone * apron * (0.75 + 0.5 * thin)
        self.T += hue * apron
        return r, az

    def string(self, pearls, rim):
        """Several basins made on the same day: one outline, with a low wall where two neighbours met."""
        first = cp.full(self.H.shape, 99, cp.float32)
        second, depth = first.copy(), cp.zeros(self.H.shape, cp.float32)
        rs, azs = [], cp.zeros(self.H.shape, cp.float32)
        total, weight = 0, 1e-9
        for p, D, dep in pearls:
            dist, az = self.polar(p)
            s = self.next_seed()
            r = dist / (km(D) / 2) * (1 + 0.30 * (polar_noise(az, az * 0, 5, s) - 0.5) + 0.12 * (polar_noise(az, az * 0, 17, s + 1) - 0.5) + 0.05 * self.soft)
            rs.append(r)
            near = r < first
            second = cp.where(near, first, cp.minimum(second, r))
            azs = cp.where(near, az, azs)
            first = cp.where(near, r, first)
            w = cp.exp(-4 * r)
            total, weight = total + w * dep, weight + w
        depth = total / weight
        self.H += (1 - smooth(0.6, 1.15, first)) * (self.gauss(self.H, 24e3) - self.H)
        old = 1 - smooth(1.2, 1.9, first)
        self.H += 0.5 * old * (self.gauss(self.H, 2500) - self.H)
        s = self.next_seed()
        block = (0.35 + 0.65 * polar_noise(azs, cp.log(cp.maximum(first, 0.05)) / 0.16, 30, s)) * (0.15 + 1.2 * polar_noise(azs, azs * 0, 9, s + 5))
        wall = cp.where(first < 1, smooth(0.80, 0.98, first), cp.exp(-(cp.maximum(first, 1) - 1) / 0.17)) * (1 - smooth(1.4, 1.9, first))
        floor = 1 - smooth(0.55, 1.02, first)
        self.H += -depth * floor * (0.9 + 0.1 * smooth(0.7, 0, first)) + rim * wall * block + 0.14 * depth * floor * self.soft
        self.rock = cp.maximum(self.rock * (1 - floor), smooth(0.05, 0.5, wall * block) * 0.7)
        self.H += 0.06 * depth * self.field(5e3) * smooth(0.6, 0.9, first) * (1 - smooth(1.2, 1.7, first))
        meet = cp.exp(-((second - first) / 0.08) ** 2) * (second < 1.0)
        self.H += 0.55 * depth * meet * cp.clip(0.35 + 0.55 * self.field(9e3), 0, 1.3)
        apron = smooth(0.85, 1.05, first) * (1 - smooth(1.2, 1.9, first + 0.4 * polar_noise(azs, azs * 0, 30, s + 1)))
        self.A += 9 * apron
        return rs

    # ---- lava ----
    def joined(self, wet, seeds):
        """The parts of wet joined to a seed pixel (longitude wraps)."""
        lab, n = label(wet)
        root = list(range(int(n) + 1))

        def find(a):
            while root[a] != a:
                root[a] = root[root[a]]
                a = root[a]
            return a
        for a, b in set(zip(cp.asnumpy(lab[:, 0]).tolist(), cp.asnumpy(lab[:, -1]).tolist())):
            if a and b:
                root[find(a)] = find(b)
        root = cp.asarray(np.array([find(a) for a in range(len(root))]))
        ids = root[lab]
        keep = cp.zeros(len(root), bool)
        keep[ids[seeds & wet]] = True
        keep[0] = False
        return keep[ids]

    def level_below_spill(self, r, top, inside=0.6, limit=1.1, leak=0.22, around=None):
        """The highest lava level, from top downwards, that drowns some low ground round a basin (r = distance over its radius) but does not
        run away over the plains."""
        home = float((self.cl * (r < 1)).sum())
        while True:
            wet = self.joined(self.H < top, r < inside)
            if float((self.cl * (wet & ((r if around is None else around) > limit))).sum()) < leak * home:
                return top, wet
            top -= 120

    def fill(self, wet, level, tone, hue):
        """Lava up to level. Thin lava at the edge is paler and lets the old ground show; the middle is deepest and darkest."""
        depth = cp.where(wet, level - self.H, 0)
        cover = smooth(0, 60, depth)
        swell = 22 * self.soft
        self.H = cp.where(wet, level + swell - 0.05 * cp.minimum(depth, 2500), self.H).astype(cp.float32)
        dark = tone + 26 * (1 - smooth(60, 700, depth)) - 9 * smooth(900, 2600, depth) + 5 * self.soft
        self.A += cover * (dark - self.A)
        self.T += cover * (hue - self.T)
        self.mare = cp.maximum(self.mare, cover)

    def old_lava(self, share):
        """The first lava, long before the seas: it spread over the broad lowlands. Dust has paled it and craters have stirred its borders
        since, so only a dimmer, smoother country is left of it."""
        broad = self.gauss(self.H, 11e3)
        low = broad - self.gauss(self.H, 120e3)
        some, weight = low[::4, ::4].ravel(), cp.broadcast_to(self.cl, low.shape)[::4, ::4].ravel()
        order = cp.argsort(some)
        level = float(some[order][cp.searchsorted(cp.cumsum(weight[order]) / weight.sum(), cp.array([share]))[0]])
        cover = smooth(-500, 900, level - low + 420 * self.soft + 130 * self.field(12e3))
        self.H += cover * 0.85 * (self.gauss(self.H, 5500) - self.H)
        cover = self.gauss(cover, 7000)
        self.A += cover * (122 + 6 * self.field(9e3) - self.A)
        self.T += cover * (0.0 - self.T)

    def flows(self, r, az, wet, tone, hue, n, rad):
        """Later eruptions: each starts at a vent on the edge of the sea and spreads over the older lava in lobes, thickest at its front."""
        rng = self.rng
        lobes = 0.8 * self.field(38e3) + 0.45 * self.field(15e3) + 0.2 * self.field(6e3)
        rim = wet & (r > 0.7) & (r < 0.95)
        rows, cols = (cp.asnumpy(v) for v in cp.nonzero(rim))
        if not len(rows):
            return
        for i in range(n):
            k = int(rng.integers(len(rows)))
            vent = (np.pi / 2 - (rows[k] + 0.5) * np.pi / self.h, (cols[k] + 0.5) * 2 * np.pi / self.w - np.pi)
            d, _ = self.polar(vent)
            d = d / (rad * rng.uniform(0.6, 1.3)) * + 0.24 * lobes
            on = smooth(1.0, 0.93, d) * self.mare * smooth(1.3, 1.1, r)
            self.A += on * (tone + rng.uniform(-13, 19) + 5 * self.soft + 5 * d - self.A) * 0.85
            self.T += on * (max(hue + rng.uniform(-0.25, 0.25), -0.1) - self.T) * 0.85
            self.H += 35 * on * smooth(0.3, 0.9, d)

    def route(self, start, goal, low, stiff=900):
        """Cheapest way over the ground from one pool to another: height above the level it started from costs dearly."""
        k = self.w // 512
        cl = cp.maximum(self.cl[k // 2::k], 0.05)
        H = self.gauss(self.H, 3500)[k // 2::k, k // 2::k]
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

    def channel(self, v, high, low, width, tone, hue, steep=0.42):
        """Cut a bed that falls evenly from one pool's level to the next one's, with walls that rest at a fixed slope: the higher the ground
        in the way, the deeper and wider the cut. Returns the bed mask and how deep the cut is."""
        n = len(v)
        best = cp.full(self.H.shape, -2, cp.float32)
        along = cp.zeros(self.H.shape, cp.float32)
        for i in range(n):
            d = self.X * float(v[i, 0]) + self.Y * float(v[i, 1]) + self.Z * float(v[i, 2])
            near = d > best
            best = cp.where(near, d, best)
            along = cp.where(near, i / (n - 1), along)
        dist = cp.arccos(cp.clip(best, -1, 1)) * R       # metres from the channel's middle
        s = self.next_seed()
        bite = noise3(self.X * 45, self.Y * 45, self.Z * 45, s)       # landslides bite scallops out of the walls
        half = width * 500 * (0.85 + 0.3 * along) * cp.clip(1 + 0.25 * self.field(11e3), 0.5, 1.8)
        bed = high + (low - high) * smooth(0, 1, along)
        rise = cp.maximum(dist - half, 0) * steep
        bench = rise + 0.35 * 900 / (2 * np.pi) * cp.sin(rise * 2 * np.pi / 900)       # ledges where hard beds crop out
        cut = bed + bench * (1 + 0.25 * bite)
        before = self.H
        self.H = cp.minimum(self.H, cut).astype(cp.float32)
        dug = before - self.H
        floor = (dist < half) & (before > bed - 60)
        pond = self.joined((self.H < bed - 60) & (dist < 45e3), (dist < half) & (before <= bed - 60))      # hollows on the way fill up
        self.H = cp.where(floor | pond, bed + 10 * self.soft, self.H).astype(cp.float32)
        cover = cp.maximum(smooth(half, half * 0.8, dist) * (before > bed - 60), pond * smooth(0, 60, bed - before))
        self.A += cover * (tone + 5 * self.soft - self.A)
        self.T += cover * (hue - self.T)
        self.mare = cp.maximum(self.mare, cover)
        return dug

    def wrinkles(self, r, az, rings, height=170.0):
        """Low ridges where lava sagged over a buried ring."""
        for ring in rings:
            s = self.next_seed()
            at = ring + 0.09 * (polar_noise(az, az * 0, 9, s) - 0.5) + 0.02 * (polar_noise(az, az * 0, 40, s + 1) - 0.5)
            arc = smooth(0.42, 0.62, polar_noise(az, az * 0, 12, s + 2))
            x = (r - at) / 0.014
            self.H += height * arc * self.mare * cp.where(x < 0, cp.exp(-x * x), cp.exp(-(x / 2.2) ** 2))

    def cracks(self, r, az, n, rad, depth=420.0):
        """Short overlapping trenches round a sea, where the ground bent under the lava's weight."""
        rng = self.rng
        for _ in range(n):
            mid, half, ring = rng.uniform(-np.pi, np.pi), rng.uniform(0.07, 0.2), rng.uniform(1.0, 1.13)
            along = (az - mid + np.pi) % (2 * np.pi) - np.pi
            x = cp.abs(r - ring - rng.uniform(-0.12, 0.12) * along) * rad * R
            self.H -= depth * (1 - smooth(half * 0.6, half, cp.abs(along))) * (1 - self.mare) * (1 - smooth(500, 1700, x))


# ---- the story -----------------------------------------------------------------------------------------------------------------------
def build(w=4096, seed=1):
    t0 = time.time()
    m = Mun(w, seed)
    rng = m.rng
    U = rng.uniform
    m.soft = m.fbm(9, 5, 0.55) * 1.5
    clock = []

    def lap(what):
        cp.cuda.Stream.null.synchronize()
        clock.append((what, time.time()))
    count = 0

    def jit(lat, lon, by=5):
        return deg(lat + U(-by, by), lon + U(-by, by))

    great = (jit(6, 100, 3), U(660, 700))
    west = (jit(20, -122), U(360, 400))
    plain = (jit(62, -25), U(250, 290))
    giant = (jit(-20, 172), U(130, 145))
    pair = jit(-58, 15)

    # the string: from the west to the range, along one great circle
    a, b = jit(-26, -50, 3), offset(great[0], np.radians(158 + U(-6, 6)), km(great[1]) / 2 * 0.98)
    course, length = bearing_to(a, b), angle(a, b)
    sizes = np.array([135, 120, 235, 345, 290, 215]) * rng.uniform(0.93, 1.07, 6)
    gap = np.cumsum(np.concatenate([[0], (sizes[:-1] + sizes[1:]) / 2]))
    pearls = []
    for D, g in zip(sizes, gap / gap[-1]):
        c = offset(a, course, length * g)
        c = offset(c, course + np.pi / 2, km(rng.normal(0, 0.07) * D))
        pearls.append((c, float(D), float(2900 * (D / 200) ** 0.35)))

    # 1. crust: thinner on the side the great impact later hit, then ancient basins and craters
    facing = m.X * vec(great[0])[0] + m.Y * vec(great[0])[1] + m.Z * vec(great[0])[2]
    m.H += -1100 * facing + 700 * m.fbm(1.6, 3)
    for _ in range(11):
        p = (float(np.arcsin(U(-1, 1))), float(U(-np.pi, np.pi)))
        m.basin(p, U(190, 460), U(1900, 3200), U(1800, 3600), bury=0.5, tone=U(-10, 6), ragged=2.2)
    m.spurs(1.0, 24e3, 3, mask=m.rock)
    m.creep(2200)
    big = []
    for _ in range(18):                                  # the few giants among the old craters, kept apart
        for _ in range(60):
            p, D = (float(np.arcsin(U(-1, 1))), float(U(-np.pi, np.pi))), U(55, 125)
            if all(angle(p, q) > 0.8 * km(D + e) for q, e in big):
                break
        big.append((p, D))
    count += m.rain(1.0)
    m.creep(900)
    m.cpu()
    for p, D in big[:11]:
        m.crater(p, D)
    m.gpu()
    count += m.rain(0.75)
    m.creep(600)
    m.old_lava(0.24)

    lap("crust")
    # 2. two middle-aged basins
    m.rock *= 0
    m.basin(*west, 4300, 1900, inner=1300, furrows=500, tone=-12, hue=0.25, bury=0.9)
    r_plain, _ = m.basin(*plain, 2600, 1300, furrows=300, bury=0.8)
    m.cpu()
    for p, D in big[11:]:
        m.crater(p, D)
    m.gpu()
    count += m.rain(0.25)
    m.creep(450)

    lap("basins")
    # 3. the great impact, and the shattered ground opposite to it
    r_great, az_great = m.basin(*great, 5200, 8200, came_from=0.35, lean=0.85, inner=6800, furrows=1500, tone=-20, hue=0.4, bury=1.0)
    dist, az = m.polar(antipode(great[0]))
    s = m.next_seed()
    broken = 1 - smooth(0.16, 0.45, dist + 0.10 * m.soft)
    shards = m.gauss(m.cells(R / 19e3), 1300) - 0.5
    m.H += broken * 1700 * shards
    m.rock = cp.maximum(m.rock, 0.5 * broken)
    count += m.rain(0.13)
    m.creep(450)

    lap("great")
    m.cpu()                                              # later hits on its low eastern rim: lava will make bays of them
    for k in range(3):
        m.crater(offset(great[0], [-0.75, 0.15, 0.95][k] + U(-0.2, 0.2), km(great[1]) / 2 * U(0.95, 1.05)), U(60, 115))
    m.gpu()
    # 4. the torn comet
    rs = m.string(pearls, 1300)
    m.spurs(1.0, 20e3, 4, mask=m.rock)
    m.cpu()
    for _ in range(26):
        m.crater((float(np.arcsin(U(-1, 1))), float(U(-np.pi, np.pi))), 16 * U(0.06, 1) ** -0.5)
    m.gpu()
    count += m.rain(0.09)
    m.creep(500)

    lap("string")
    # 5. dust fills the northern basin; lava fills the string, the great basin and the canyon's end
    level, wet = m.level_below_spill(r_plain, float(cp.percentile(m.H[r_plain < 0.8], 62)))
    m.fill(wet, level, 170, 0.05)
    m.mare *= 0
    m.A = m.gauss(m.A, 4000)
    seas = []
    floor = float(cp.percentile(m.H[r_great < 0.4], 50))
    l_great, wet_great = m.level_below_spill(r_great, floor + 4300, inside=0.6, around=cp.minimum(r_great, rs[5]))
    groups = [[0], [1], [2, 3, 4]]                       # the three largest overlap into one sea; the last is a bay of the great sea
    pools = []
    for G in groups:
        r = rs[G[0]]
        for i in G[1:]:
            r = cp.minimum(r, rs[i])
        level, wet = m.level_below_spill(r, float(cp.percentile(m.H[r < 0.5], 60)) + 3000)
        pools.append([level, wet, r])
    # no pool may lie lower than all its neighbours, or it could not drain
    def raise_to(pool, least):
        if pool[0] < least:
            pool[0] = least
            pool[1] = m.joined(m.H < pool[0], pool[2] < 0.6) & (pool[2] < 1.4)
    raise_to(pools[2], l_great + 150)
    raise_to(pools[1], min(pools[0][0], pools[2][0]) + 150)
    r_west, az_west = m.polar(west[0])
    r_west = r_west / (km(west[1]) / 2)
    l_west = float(cp.percentile(m.H[r_west < 0.5], 45)) + 900
    l_west, wet_west = m.level_below_spill(r_west, l_west)
    print("lava levels, west basin | string | great sea:", round(l_west), [round(p[0]) for p in pools], round(l_great))

    lap("levels")
    m.fill(wet_great, l_great, 82, 0.35)
    m.flows(r_great, az_great, wet_great, 82, 0.3, 6, km(great[1]) / 2)
    for k, ((level, wet, r), hue) in enumerate(zip(pools, (0.05, 0.2, -0.05))):
        tone = (90, 84, 80)[k]
        m.fill(wet, level, tone, hue)
        m.flows(r, None, wet, tone, hue, 7 if k == 2 else 2, km(sizes[groups[k][-1]]) / 2)
    m.fill(wet_west, l_west, 72, 0.05)
    m.flows(r_west, None, wet_west, 72, 0.05, 2, km(west[1]) / 2)
    # the second pool overflows into whichever lower neighbour is easier to reach
    ways = [(m.route(pools[1][1], p[1], pools[1][0])[1], i) for i, p in ((0, pools[0]), (2, pools[2])) if p[0] < pools[1][0]]
    links = [(pools[1], pools[min(ways)[1]]), (pools[2], [l_great, wet_great]), (pools[0], [l_west, wet_west])]
    for k, (up, down) in enumerate(links):
        canyon = k == 2
        v, _ = m.route(up[1], down[1], up[0], 2600 if canyon else 900)
        dug = m.channel(v, up[0] - 40, down[0] + 15, 9 if canyon else 11, 84, 0.05 if canyon else 0.1)
        print(f"  link {k}: {len(v) * 0.7:.0f} km long, cut up to {float(dug.max()):.0f} m deep")
        if canyon:
            m.spurs(0.8, 9e3, 2, mask=smooth(300, 1200, dug))
            m.canyon = v[int(len(v) * 0.6)]
    lap("links")
    m.wrinkles(r_great, az_great, (0.36, 0.56, 0.74))
    m.cracks(r_great, az_great, 16, km(great[1]) / 2)
    for i in (2, 3, 4):
        d, az = m.polar(pearls[i][0])
        m.wrinkles(rs[i], az, (0.5, 0.72), 140)

    lap("ridges")
    # 6. young craters
    m.cpu()
    lat, lon = pair
    m.crater(pair, 105)
    m.crater(offset(pair, U(-0.4, 0.4), km(98)), 88)
    m.gpu()
    m.creep(450)
    count += m.rain(0.05)
    m.cpu()
    slant = U(-np.pi, np.pi)
    m.crater(*giant, fresh=0.6)
    m.splash(*giant, 62, slant, reach=5.0)
    for p, D in ((offset(great[0], U(-1.2, 0.2), km(great[1]) * U(0.15, 0.3)), U(26, 36)), (offset(pearls[3][0], U(-np.pi, np.pi), km(U(40, 90))), U(20, 28))):
        m.crater(p, D, fresh=1.0)                        # the largest young hits on the dark seas: pale rock from below on dark lava
        m.splash(p, D, 70, U(-np.pi, np.pi), reach=5.5)
    for _ in range(34):                                  # rocks thrown out by the giant crater: ragged clusters strung out away from it
        a, q = U(-np.pi, np.pi), U(1.8, 3.4)
        if np.cos(a - slant) > 0.6:
            continue
        for j in range(int(rng.integers(3, 9))):
            along = giant[1] / 2 * q + rng.exponential(9)
            m.crater(offset(giant[0], a + rng.normal(0, 1.6) / along, km(along)), 1.8 * U(0.12, 1) ** -0.6, ell=U(1.05, 1.5), axis=a)
    m.gpu()
    count += m.rain(0.035, fresh=True)

    lap("young")
    # colour from the finished ground: dust slides off steep slopes and shows paler rock; it gathers in hollows
    se, sn = m.slope()
    steep = cp.sqrt(se * se + sn * sn)
    land = 1 - m.mare
    m.A += 20 * m.mare * m.gauss(land, 7000) + 8 * m.mare * m.gauss(land, 35e3)      # dust drifts from the pale land over the shores
    m.A += land * (34 * smooth(0.2, 0.55, steep) + 18 * cp.clip((m.gauss(m.H, 6000) - cp.median(m.H)) / 4500, -1, 1))
    m.A -= land * 14 * smooth(50, 500, m.gauss(m.H, 5000) - m.H)
    m.A += 5 * m.soft * land

    H = m.H
    d = H - cp.median(H)
    for side, limit in ((1, H_HI - H_MID), (-1, H_MID - H_LO)):
        x = cp.maximum(d * side, 0)
        knee = 0.7 * limit
        over = cp.maximum(x - knee, 0)
        x = cp.minimum(x, knee) + (limit - knee) * cp.tanh(over / (limit - knee))
        d = cp.where(d * side > 0, x * side, d)
    H = H_MID + d
    T = cp.clip(m.T, -1, 1)[..., None]
    tint = cp.array([1.01, 0.995, 0.96], cp.float32) + T * cp.array([0.07, 0.0, -0.10], cp.float32)
    color = cp.clip(cp.clip(m.A, 30, 250)[..., None] * tint, 0, 255).astype(cp.uint8)
    lap("colour")
    print("  seconds:", ", ".join(f"{a[0]} {a[1] - b:.1f}" for a, b in zip(clock, [t0] + [c[1] for c in clock])))
    print(f"seed {seed}: {count} craters in {time.time() - t0:.0f} s; lava {float((m.mare * m.cl).sum() / (m.cl.sum() * m.w)):.0%}; "
          f"raw height {float(m.H.min()):.0f} .. {float(m.H.max()):.0f}, final {float(H.min()):.0f} .. {float(H.max()):.0f}")
    # easiest first landing: open lava for about 15 km around, flat, Kerbin 17-23 degrees up, and as near to the mountains as that allows
    up = 90 - cp.degrees(cp.arccos(cp.clip(m.X, -1, 1)))
    steep = cp.sqrt(sum(v * v for v in m.slope(H)))
    good = (m.gauss(m.mare, 10e3) > 0.985) & (m.gauss(steep, 6e3) < 0.03) & (up > 17) & (up < 23) & (r_great < 1)
    near = cp.where(good, m.gauss(m.rock, 35e3), -1)
    row, col = np.unravel_index(int(near.argmax()), near.shape)
    landing = (np.pi / 2 - (row + 0.5) * np.pi / m.h, (col + 0.5) * 2 * np.pi / m.w - np.pi)
    spots = {"easy landing (Kerbin %.0f deg up)" % (90 - np.degrees(angle(landing, (0, 0)))): landing, "great sea": great[0], "western basin": west[0],
             "northern plain": plain[0], "giant crater": giant[0], "twin craters": pair, "largest near sea": pearls[3][0],
             "canyon": (float(np.arcsin(m.canyon[2])), float(np.arctan2(m.canyon[1], m.canyon[0])))}
    print("  places (lat, lon):", "; ".join(f"{k} {np.degrees(p[0]):.0f}, {np.degrees(p[1]):.0f}" for k, p in spots.items()))
    return cp.asnumpy(H).astype(np.float32), cp.asnumpy(color), cp.asnumpy(m.mare * 255).astype(np.uint8)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--w", type=int, default=4096)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", default=f"{ROOT}/logs/procMun/mun.npz")
    a = ap.parse_args()
    H, color, lava = build(a.w, a.seed)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    np.savez(a.out, height=H, color=color, lava=lava)
