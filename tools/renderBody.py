#!/usr/bin/env python3
"""Lit previews of a generated body (cupy). Parallax's light formula and cast shadows; no ground textures.

  .venv/bin/python tools/renderBody.py Mun logs/procMun/mun.npz [what ...]     -> logs/procMun/<what>.png
what:
  sides      six globes: four longitudes and both poles (default)
  compare    current game (the baked Parallax maps) above, generated below
  shine      three sides with Parallax's own gloss for the Mun above, with matt dust below
  thumbs     each side shrunk to 48 px and enlarged again: does it still read as a place?
  slopes                                   print how steep the ground is at 1.5 km scale, current and generated (no picture)
  close LAT LON [KM]                       straight down, low Sun from the west
  ground LAT LON HEADING [ALT_KM] [FOV] [SUN_FROM] [SUN_HEIGHT]    from a spot, heading in degrees clockwise from north; Kerbin drawn over lon 0 at its size in the sky
"""
import json
import os
import re
import sys

import cupy as cp
import numpy as np
from cupyx.scipy.ndimage import map_coordinates
from PIL import Image, ImageDraw

Image.MAX_IMAGE_PIXELS = None
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# How Parallax lights the ground from orbit without the Deferred mod: colour x lambert^HAPKE + GLOSS x highlight^POWER (its shader source,
# CalculateLighting). The live game has Deferred, which ignores HAPKE: notes/visuals.md, "Gloss".
GAME = dict(hapke=0.88, gloss=0.3, power=15)      # Parallax's own values for the Mun: rather glossy
DUST = dict(hapke=0.6, gloss=0.02, power=15)      # moon dust: matt, hardly darkens towards the edge
KERBIN = 5.98            # half the angle Kerbin fills in the Mun's sky, degrees (1500 km at 14.4 Mm)


def current(body):
    cfg = open(f"{ROOT}/GameData/MiniSystem/MiniSystemParallax.cfg").read()
    block = cfg.split(f"@Body[{body}]")[1]
    lo = float(re.search(r"minTerrainAltitude = (\S+)", block)[1])
    hi = float(re.search(r"maxTerrainAltitude = (\S+)", block)[1])
    d = f"{ROOT}/GameData/MiniSystem/PluginData/Parallax/{body}"
    h = np.asarray(Image.open(f"{d}_Height.dds"), np.float32)     # DDS rows are south first
    h = lo + h[::-1] / np.iinfo(np.asarray(Image.open(f"{d}_Height.dds")).dtype).max * (hi - lo)
    c = np.asarray(Image.open(f"{d}_Color.dds").convert("RGB"))[::-1]
    return h, c


class Scene:
    """Height and colour maps of one body on the GPU, with a wrapped column on each side."""

    def __init__(self, h, c, radius):
        self.R, (self.h, self.w) = radius, h.shape
        self.H = cp.pad(cp.asarray(h, cp.float32), ((0, 0), (2, 2)), mode="wrap")
        c = cp.asarray(c, cp.float32)
        self.C = [cp.pad(c[..., i], ((0, 0), (2, 2)), mode="wrap") for i in range(3)]
        self.top = float(self.H.max())

    def at(self, a, lat, lon):
        x = ((lon / (2 * np.pi) + 0.5) % 1) * self.w - 0.5 + 2
        y = cp.clip((0.5 - lat / np.pi) * self.h - 0.5, 0, self.h - 1)
        return map_coordinates(a, cp.stack([y.ravel(), x.ravel()]), order=1, mode="nearest").reshape(lat.shape)

    def height(self, P):
        """Ground height under points P (3 x ...), and the points' own height."""
        n = cp.sqrt((P * P).sum(0))
        return self.at(self.H, cp.arcsin(cp.clip(P[2] / n, -1, 1)), cp.arctan2(P[1], P[0])), n - self.R

    def light(self, lat, lon, sun, shadow=True, reach=120e3, view=None, look=DUST):
        """Lit colour with cast shadows; sun and view (towards the viewer; the highlight needs it) = unit vectors in body axes."""
        d = np.pi / self.h
        cl = cp.maximum(cp.cos(lat), 0.03)
        se = (self.at(self.H, lat, lon + d / cl) - self.at(self.H, lat, lon - d / cl)) / (2 * d * self.R)
        sn = (self.at(self.H, lat + d, lon) - self.at(self.H, lat - d, lon)) / (2 * d * self.R)
        up = cp.stack([cp.cos(lat) * cp.cos(lon), cp.cos(lat) * cp.sin(lon), cp.sin(lat)])
        east = cp.stack([-cp.sin(lon), cp.cos(lon), 0 * lon])
        north = cp.stack([-cp.sin(lat) * cp.cos(lon), -cp.sin(lat) * cp.sin(lon), cp.cos(lat)])
        n = up - se * east - sn * north
        n /= cp.sqrt((n * n).sum(0))
        lit = cp.clip(sum(n[i] * float(sun[i]) for i in range(3)), 0, None)
        if shadow:
            S = cp.asarray(sun, cp.float32).reshape(3, *[1] * lat.ndim)
            P = up * (self.R + self.at(self.H, lat, lon) + 40)
            clear = cp.ones(lat.shape, cp.float32)
            t = 700.0
            while t < reach:
                g, z = self.height(P + S * t)
                clear = cp.minimum(clear, cp.clip((z - g) / (0.01 * t) + 1, 0, 1))
                t *= 1.12
            lit = lit * clear
        out = cp.stack([self.at(c, lat, lon) for c in self.C], -1) * (lit ** look["hapke"])[..., None]
        if view is not None:
            half = np.asarray(sun) + np.asarray(view)
            half /= np.linalg.norm(half)
            out += (255 * look["gloss"] * cp.clip(sum(n[i] * float(half[i]) for i in range(3)), 0, 1) ** look["power"] * (lit > 0))[..., None]
        return out

    def globe(self, lat0, lon0, S=800, sun=(-0.62, 0.38, 0.69), gain=1.2, look=DUST):
        y, x = cp.meshgrid(cp.linspace(1.01, -1.01, S), cp.linspace(-1.01, 1.01, S), indexing="ij")
        ok = x * x + y * y < 1
        z = cp.sqrt(cp.clip(1 - x * x - y * y, 0, 1))
        la, lo = np.radians(lat0), np.radians(lon0)
        right = np.array([-np.sin(lo), np.cos(lo), 0])
        up = np.array([-np.sin(la) * np.cos(lo), -np.sin(la) * np.sin(lo), np.cos(la)])
        front = np.array([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)])
        P = [x * right[i] + y * up[i] + z * front[i] for i in range(3)]
        L = sun[0] * right + sun[1] * up + sun[2] * front
        img = self.light(cp.arcsin(cp.clip(P[2], -1, 1)), cp.arctan2(P[1], P[0]), L / np.linalg.norm(L), view=front, look=look) * gain
        img[~ok] = 0
        return cp.asnumpy(cp.clip(img, 0, 255)).astype(np.uint8)

    def close(self, lat0, lon0, km=300, S=900, elev=22):
        half = km * 500 / self.R
        x, y = cp.meshgrid(cp.linspace(-half, half, S), cp.linspace(half, -half, S))
        la0, lo0 = np.radians(lat0), np.radians(lon0)
        up = np.cos(la0) - y * np.sin(la0)
        la = cp.arctan2(np.sin(la0) + y * np.cos(la0), cp.hypot(up, x))
        lo = lo0 + cp.arctan2(x, up)
        e = np.radians(elev)
        sun = self.sun(la0, lo0, 270, elev)
        return cp.asnumpy(cp.clip(self.light(la, lo, sun) * 0.75 / np.sin(e) * 0.8, 0, 255)).astype(np.uint8)

    @staticmethod
    def frame(la, lo):
        return (np.array([-np.sin(lo), np.cos(lo), 0]), np.array([-np.sin(la) * np.cos(lo), -np.sin(la) * np.sin(lo), np.cos(la)]),
                np.array([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)]))

    def sun(self, la, lo, azimuth, elev):
        e, n, u = self.frame(la, lo)
        a, h = np.radians(azimuth), np.radians(elev)
        return np.cos(h) * (np.sin(a) * e + np.cos(a) * n) + np.sin(h) * u

    def ground(self, lat0, lon0, heading, alt=3.0, fov=70, sun_from=None, elev=25, pitch=None, W=1400, Hh=700):
        """What a pilot sees alt km above the ground."""
        la, lo = np.radians(lat0), np.radians(lon0)
        e, n, u = self.frame(la, lo)
        g = float(self.at(self.H, cp.array([la]), cp.array([lo]))[0])
        eye = u * (self.R + g + alt * 1000)
        dip = np.degrees(np.arccos(self.R / (self.R + max(alt * 1000, 1))))
        pitch = np.radians(4 - dip if pitch is None else pitch)
        a = np.radians(heading)
        flat = np.sin(a) * e + np.cos(a) * n
        fwd, right = np.cos(pitch) * flat + np.sin(pitch) * u, np.cos(a) * e - np.sin(a) * n
        up = np.cross(right, fwd)
        f = np.tan(np.radians(fov) / 2)
        x, y = cp.meshgrid(cp.linspace(-f, f, W), cp.linspace(f * Hh / W, -f * Hh / W, Hh))
        D = cp.stack([fwd[i] + x * right[i] + y * up[i] for i in range(3)])
        D /= cp.sqrt((D * D).sum(0))
        E = cp.asarray(eye).reshape(3, 1, 1)
        t = cp.full(x.shape, 30.0)
        hit, last = cp.zeros(x.shape, bool), t.copy()
        for _ in range(700):
            gnd, z = self.height(E + D * t)
            under = z < gnd
            hit |= under
            step = cp.maximum(cp.maximum((z - gnd) * 0.35, t * 0.004), 25)
            last = cp.where(hit, last, t)
            t = cp.where(hit, t, t + step)
        lo_t, hi_t = last, t
        for _ in range(12):
            mid = (lo_t + hi_t) / 2
            gnd, z = self.height(E + D * mid)
            lo_t, hi_t = cp.where(z < gnd, lo_t, mid), cp.where(z < gnd, mid, hi_t)
        hit &= hi_t < 1.2e6
        P = E + D * hi_t
        nrm = cp.sqrt((P * P).sum(0))
        S = self.sun(la, lo, (heading + 105) % 360 if sun_from is None else sun_from, elev)
        img = self.light(cp.arcsin(cp.clip(P[2] / nrm, -1, 1)), cp.arctan2(P[1], P[0]), S) * 1.5
        img[~hit] = 0
        # Kerbin: over lat 0, lon 0
        c = np.cos(np.radians(KERBIN))
        disc = (D[0] > c) & ~hit
        img[disc] = cp.array([70, 105, 160], img.dtype)
        return cp.asnumpy(cp.clip(img, 0, 255)).astype(np.uint8)


def label_on(a, text):
    im = Image.fromarray(a)
    ImageDraw.Draw(im).text((10, 8), text, fill=(255, 220, 80), font_size=20)
    return np.asarray(im)


def slopes(name, h, lava=None):
    """Share of gentle and steep ground between 65 N and 65 S, on a 2048-wide grid."""
    k = h.shape[1] // 2048
    small = [a.reshape(1024, k, 2048, k).mean((1, 3)) for a in (h.astype(np.float32), *([] if lava is None else [lava / 255.0]))]
    lat = (0.5 - (np.arange(1024) + 0.5) / 1024) * np.pi
    cl, d = np.cos(lat)[:, None], np.pi * 500e3 / 1024
    s = np.degrees(np.arctan(np.hypot((np.roll(small[0], -1, 1) - np.roll(small[0], 1, 1)) / (2 * d * cl), np.gradient(small[0], axis=0) / d)))
    w = np.broadcast_to(cl * (np.abs(lat) < np.radians(65))[:, None], s.shape)
    for part, m in [("all", w > 0)] + ([] if lava is None else [("lava", small[1] > 0.95), ("land", small[1] < 0.05)]):
        print(f"{name:8} {part:5} {(w * m).sum() / w.sum():4.0%} of it; under 5 deg {(w * m * (s < 5)).sum() / (w * m).sum():.0%}, over 15 deg {(w * m * (s > 15)).sum() / (w * m).sum():.0%}")


SIDES = [(5, 0), (5, 90), (5, 180), (5, -90), (78, 0), (-78, 0)]


if __name__ == "__main__":
    body, path, *what = sys.argv[1:]
    radius = json.load(open(f"{ROOT}/data/live/bodies_quarter.json"))[body]["radius"]
    z = np.load(path)
    new = Scene(z["height"], z["color"], radius)
    out = os.path.dirname(os.path.abspath(path))
    kind, args = (what[0] if what else "sides"), [float(v) for v in what[1:]]
    if kind == "slopes":                 # radius fixed to the Mun's
        slopes("current", current(body)[0])
        slopes("new", z["height"], z["lava"] if "lava" in z else None)
        sys.exit()
    if kind == "sides":
        im = [label_on(new.globe(*v), f"lat {v[0]} lon {v[1]}") for v in SIDES]
        im = np.concatenate([np.concatenate(im[:3], 1), np.concatenate(im[3:], 1)])
    elif kind == "compare":
        old = Scene(*current(body), radius)
        im = np.concatenate([np.concatenate([label_on(s.globe(*v), f"{n} lon {v[1]}") for v in SIDES[:4]], 1) for n, s in (("current", old), ("new", new))])
    elif kind == "shine":
        im = np.concatenate([np.concatenate([label_on(new.globe(*v, look=k), f"{n} lon {v[1]}") for v in SIDES[:3]], 1) for n, k in (("Parallax default", GAME), ("dust", DUST))])
    elif kind == "thumbs":
        rows = []
        for s in (Scene(*current(body), radius), new):
            t = [Image.fromarray(s.globe(*v, S=768)).resize((48, 48), Image.BOX).resize((288, 288), Image.BICUBIC) for v in SIDES]
            rows.append(np.concatenate([np.asarray(i) for i in t], 1))
        im = np.concatenate(rows)
    elif kind == "close":
        im = new.close(*args)
    elif kind == "ground":
        im = new.ground(*args)
    name = kind + ("_" + "_".join(f"{v:g}" for v in args) if args else "")
    Image.fromarray(im).save(f"{out}/{name}.png")
    print(f"{out}/{name}.png")
