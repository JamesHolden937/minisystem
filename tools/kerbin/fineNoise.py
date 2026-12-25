#!/usr/bin/env python3
"""What the fine recipes (../erosion/biomes.h) add to the finished Kerbin, biome by biome: the map alone, with the recipes at 38 m between vertices (mesh level 12), and at 153 m (level 10, what Kerbin runs today).

  .venv/bin/python tools/kerbin/fineNoise.py [Biome ..]    -> logs/procKerbin/fine{Tops,Views}.png and a table. Needs logs/procKerbin/whole/ (make.sh)
Places are picked by rule: well inside a patch of the biome, the spot whose relief on the map is the median of all such spots."""
import os
import sys

import cupy as cp
import numpy as np
from cupyx.scipy.ndimage import distance_transform_edt, uniform_filter
from PIL import Image

import region
import shores
import view

BIOMES = ["Grasslands", "Highlands", "Mountains", "Deserts", "Badlands", "Tundra", "Ice Caps", "Shores"]
STEPS = (("map alone", 38.35, 0), ("recipes, 38 m mesh (level 12)", 38.35, 1), ("recipes, 153 m mesh (level 10, today)", 153.4, 1))


def place(name):
    """Latitude and longitude of a typical spot of this biome."""
    b = np.load(f"{region.ROOT}/data/kerbin/biomes.npz")
    me = np.pad(b["index"] == [str(k) for k in b["names"]].index(name), ((0, 0), (64, 64)), mode="wrap")
    inside = cp.asnumpy(distance_transform_edt(cp.asarray(me)))[:, 64:-64]
    h = np.load(f"{region.BASE}/whole/height.npy", mmap_mode="r")[::4, ::4]
    z = cp.maximum(cp.asarray(np.asarray(h, np.float32)), 0)
    h = cp.asnumpy(z)
    relief = cp.asnumpy(cp.sqrt(uniform_filter((z - uniform_filter(z, 9)) ** 2, 9)))
    lat = np.abs(90 - (np.arange(2048) + .5) / 2048 * 180)[:, None]
    ok = (h > 5) & (lat < 80) & (inside > 0)
    if name != "Shores":
        ok &= inside >= np.quantile(inside[ok], .9)
    j, i = np.nonzero(ok)
    k = np.argsort(relief[j, i])[len(j) // 2]
    return 90 - (j[k] + .5) / 2048 * 180, (i[k] + .5) / 4096 * 360 - 180


def main():
    names = sys.argv[1:] or BIOMES
    tops, looks = Image.new("RGB", (3 * 710 - 10, 710 * len(names) - 10), (255, 255, 255)), Image.new("RGB", (3 * 970 - 10, 490 * len(names) - 10), (255, 255, 255))
    print(f"{'':12}{'place':>16}  {'added, rms m':>14}{'most':>6}   slope rms: map, 38 m, 153 m   15 deg and steeper, %: map, 38 m, 153 m")
    for row, name in enumerate(names):
        key = "fine" + name.replace(" ", "")
        lat, lon = place(name)
        shores.RIVERS[key] = ((lat, lon), None)
        region.use(key), region.main()
        W = view.World(key)
        found = []
        for col, (title, dx, noise) in enumerate(STEPS):
            n = int(332800 / dx)
            W.grid = (-n * dx / 2, -n * dx / 2, n, dx)
            W.far = W.patch(*W.grid, "far", noise)
            m = int(12000 / dx)
            z = W.far[n // 2 - m:n // 2 + m, n // 2 - m:n // 2 + m]
            found.append((z, cp.hypot(*cp.gradient(z, dx))))
            tops.paste(view.label(W.top(0, 0, 12, 700, plain=1.), f"{name}: {title}" if not col else title), (710 * col, 710 * row))
            if not col:                                                # the same camera for all three, over the highest of the ground
                floor = float(z[m - 40:m + 40, m - 40:m + 40].max())
            f, r = view.bearing(330, -13), view.bearing(60)
            u, s, t = np.cross(r, f), view.bearing(235, 30), np.tan(np.radians(31))
            a = W.shoot(960, 480, 3, cx=0, cy=0, cz=floor + 900, fx=f[0], fy=f[1], fz=f[2], rx=r[0], ry=r[1], rz=r[2], ux=u[0], uy=u[1], uz=u[2], tanx=t, tany=t / 2, sx=s[0], sy=s[1], sz=s[2], shell=1.)
            looks.paste(view.label(a, f"{name}: {title}" if not col else title), (970 * col, 490 * row))
        add = found[1][0] - found[0][0]
        q = lambda v: float(cp.sqrt((v ** 2).mean()))
        print(f"{name:12}{lat:8.1f}{lon:8.1f}  {q(add):14.0f}{float(cp.abs(add).max()):6.0f}   " + "  ".join(f"{q(g):.3f}" for _, g in found) + "   " + "  ".join(f"{float((g > .268).mean()) * 100:.1f}" for _, g in found), flush=True)
    tops.save(f"{view.OUT}/fineTops.png"), looks.save(f"{view.OUT}/fineViews.png")


if __name__ == "__main__":
    main()
