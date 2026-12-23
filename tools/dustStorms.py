#!/usr/bin/env python3
"""Duna's scattered-dust coverage map, painted like Mars instead of stock's evenly sprinkled spots: a handful of local
storms with a sharp arc-shaped front, a lumpy body and a trailing plume, along the polar cap edges and two storm tracks,
and clear sky elsewhere. Sizes are in km on the x2.5 planet. Writes PluginData/Clouds/DunaDustScattered{,SDF}.
env: SEED, PREVIEW=dir (a png of the map)"""
import os
import sys
import numpy as np
import cupy as cp
from PIL import Image

R_KM = 800.0
SIZE_F = 0.85     # storm size; area covered about that of stock's spots

# (kind, count, lat range deg (negative = south), lon spread around a track or None, track lon, half width km, heading deg
# (of motion, 0 = east, 90 = north), length / half width)
GROUPS = [
    # the two storm tracks leaving the north cap edge southwards
    ('front', 3, (22, 56), 14, 70, (110, 190), -68, 1.5),
    ('front', 2, (26, 52), 12, 250, (80, 150), -75, 1.6),
    # cap edges: storms run along them, eastward, bending towards the equator
    ('front', 3, (52, 64), None, 0, (60, 130), -20, 1.9),
    ('front', 3, (-62, -48), None, 0, (70, 160), 25, 1.9),
    # southern mid latitudes and the equator: a few irregular patches without a front
    ('patch', 3, (-40, -15), None, 0, (50, 110), 10, 1.4),
    ('patch', 2, (-10, 15), None, 0, (30, 70), 180, 1.6),
]


def _hash(ix, iy, iz, seed):
    h = (ix * 374761393 + iy * 668265263 + iz * 1442695041 + seed * 1274126177) & 0xffffffff
    h = ((h ^ (h >> 13)) * 1103515245) & 0xffffffff
    return ((h ^ (h >> 16)) & 0xffffff).astype(cp.float32) / 16777215.0


def noise(x, y, z, seed):
    """Value noise in [0, 1] at unit lattice spacing."""
    fx, fy, fz = cp.floor(x), cp.floor(y), cp.floor(z)
    ix, iy, iz = fx.astype(cp.int64), fy.astype(cp.int64), fz.astype(cp.int64)
    tx, ty, tz = x - fx, y - fy, z - fz
    tx, ty, tz = (t * t * (3 - 2 * t) for t in (tx, ty, tz))
    out = 0
    for dz in (0, 1):
        for dy in (0, 1):
            for dx in (0, 1):
                w = (tx if dx else 1 - tx) * (ty if dy else 1 - ty) * (tz if dz else 1 - tz)
                out = out + w * _hash(ix + dx, iy + dy, iz + dz, seed)
    return out


def fbm(x, y, z, seed, octaves=4, gain=0.55):
    out, a, tot = 0, 1.0, 0.0
    for o in range(octaves):
        f = 2.0 ** o
        out = out + a * noise(x * f, y * f, z * f, seed + 17 * o)
        tot += a; a *= gain
    return out / tot


def smooth(a, b, x):
    t = cp.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def storms(seed):
    rng = np.random.default_rng(seed)
    out = []
    for kind, n, (la0, la1), spread, track, (w0, w1), head, aspect in GROUPS:
        for i in range(n):
            # spread along the latitude range (track) or round the globe (no track), so storms do not pile up
            lat = la0 + (la1 - la0) * (i + rng.uniform(0.15, 0.85)) / n
            lon = (track + rng.uniform(-spread, spread)) if spread else (i + rng.uniform(0.1, 0.9)) * 360.0 / n + rng.uniform(0, 40)
            out.append(dict(kind=kind, lat=lat, lon=lon % 360, W=rng.uniform(w0, w1), head=head + rng.uniform(-18, 18),
                            aspect=aspect * rng.uniform(0.8, 1.25), bend=rng.uniform(0.45, 0.8), amp=rng.uniform(0.85, 1.0),
                            seed=int(rng.integers(1, 100000))))
    return out


def paint(img, s):
    """Max-blend one storm into img (cupy (h, w), 0..1)."""
    h, w = img.shape
    W = s['W'] * SIZE_F; L = W * s['aspect']
    reach = (L * 2.2 + W) / R_KM                                   # angular radius that holds the storm and its plume
    la0, lo0 = np.radians(s['lat']), np.radians(s['lon'])
    r0 = max(0, int((0.5 - (la0 + reach) / np.pi) * h)); r1 = min(h, int((0.5 - (la0 - reach) / np.pi) * h) + 2)
    half = np.pi if abs(la0) + reach >= 1.5 else min(np.pi, reach / np.cos(abs(la0) + reach))
    cols = cp.arange(int((lo0 - half) / (2 * np.pi) * w), int((lo0 + half) / (2 * np.pi) * w) + 1)[:w] % w
    step = 512
    for a in range(r0, r1, step):
        rows = cp.arange(a, min(r1, a + step))
        la = ((0.5 - (rows + 0.5) / h) * np.pi).astype(cp.float32)[:, None]
        lo = ((cols + 0.5) / w * 2 * np.pi).astype(cp.float32)[None, :]
        px, py, pz = cp.cos(la) * cp.cos(lo), cp.cos(la) * cp.sin(lo), cp.sin(la) * cp.ones_like(lo)
        # local east / north (km) by azimuthal equidistant projection about the centre
        e = px * -np.sin(lo0) + py * np.cos(lo0)
        n = px * -np.sin(la0) * np.cos(lo0) + py * -np.sin(la0) * np.sin(lo0) + pz * np.cos(la0)
        c = px * np.cos(la0) * np.cos(lo0) + py * np.cos(la0) * np.sin(lo0) + pz * np.sin(la0)
        k = cp.arccos(cp.clip(c, -1, 1)) * R_KM / cp.maximum(cp.sqrt(e * e + n * n), 1e-6)
        e, n = e * k, n * k
        hd = np.radians(s['head'])
        x = e * np.cos(hd) + n * np.sin(hd)                        # forward
        y = -e * np.sin(hd) + n * np.cos(hd)
        sd = s['seed']
        X, Y, Z = px * R_KM, py * R_KM, pz * R_KM                  # seamless 3D noise coordinates, km
        # ragged outline: warp both axes at two scales
        x = x + W * 0.55 * (fbm(X / (W * 0.8), Y / (W * 0.8), Z / (W * 0.8), sd) - 0.5) + 22 * (fbm(X / 30, Y / 30, Z / 30, sd + 1) - 0.5)
        y = y + W * 0.55 * (fbm(X / (W * 0.8), Y / (W * 0.8), Z / (W * 0.8), sd + 2) - 0.5) + 22 * (fbm(X / 30, Y / 30, Z / 30, sd + 3) - 0.5)
        # puffy convective cells, 10-40 km
        puff = 1 - cp.abs(2 * fbm(X / 34, Y / 34, Z / 34, sd + 4) - 1)
        puff = smooth(0.35, 0.95, puff)
        yn = y / W
        if s['kind'] == 'front':
            front = L * 0.45 - L * s['bend'] * yn * yn             # convex arc in the direction of motion
            back = front - x                                       # km behind the front
            side = 1 - smooth(0.6, 1.05, cp.abs(yn))
            wall = smooth(-3, 9, back) * (1 - smooth(0.12 * L, 0.55 * L, back))
            body = smooth(-3, 9, back) * (1 - smooth(0.35 * L, 1.25 * L, back))
            lumps = body * (0.35 + 0.65 * puff)
            v = cp.maximum(wall * (0.78 + 0.22 * puff), lumps * 0.85) * side
            # plume: streaks drawn out along the motion, fading far behind
            streak = fbm(x / (W * 1.1), y / (W * 0.13), Z / (W * 4), sd + 5)
            tail = smooth(0.25 * L, 0.8 * L, back) * (1 - smooth(0.9 * L, 2.0 * L, back))
            tail = tail * (1 - smooth(0.35, 1.0, cp.abs(yn + 0.25 * back / L))) * smooth(0.36, 0.72, streak)
            v = cp.maximum(v, 0.8 * tail)
            v = v ** 0.6              # the raymarcher shows nothing below about 0.45: lift the thin tail over it
        else:
            rr = cp.sqrt((x / L) ** 2 + yn * yn)
            v = (1 - smooth(0.3, 1.0, rr)) * (0.35 + 0.65 * puff) * 0.85
            v = cp.where(v < 0.08, 0, v)
        sel = (rows[:, None], cols[None, :])
        img[sel] = cp.maximum(img[sel], (s['amp'] * v).astype(cp.float32))


def run(w, h, seed=None):
    seed = int(os.environ.get('SEED', 7)) if seed is None else seed
    img = cp.zeros((h, w), cp.float32)
    for s in storms(seed):
        paint(img, s)
    return cp.clip(img[:, ::-1] * 255, 0, 255)    # EVE's maps run westward: mirror, so storms head the right way in game


if __name__ == '__main__':
    import procClouds as P
    name = 'DunaDustScattered'
    from cloudMaps import MAPS
    img = run(*MAPS[name]['size'])
    P.write_dds(os.path.join(P.DIR, name + '.dds'), img)
    P.write_sdf_for(name, img)
    a = cp.asnumpy(img)
    weight = np.cos((0.5 - (np.arange(a.shape[0]) + 0.5) / a.shape[0]) * np.pi)
    print('area covered > 64/255: %.2f %%' % (100 * np.average((a > 64).mean(1), weights=weight)))
    if os.environ.get('PREVIEW'):
        Image.fromarray(a.astype(np.uint8)).resize((2048, 1024), Image.BOX).save(os.path.join(os.environ['PREVIEW'], name + '.png'))
