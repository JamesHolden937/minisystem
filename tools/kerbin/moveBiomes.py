#!/usr/bin/env python3
"""Kerbin's final biome map: stock's, with the weather's biomes moved to where the climate wants them. FROZEN 2026-12-25: the user chose it ("I think number 2 is good enough ... save that as the final version").

  .venv/bin/python tools/kerbin/moveBiomes.py freeze    data/kerbin/biomes.npz from the trial map logs/procKerbin/movedBiomes.npz. Refuses if the final map exists: everything downstream is built on it
data/kerbin/biomes.npz: index (4096 x 2048, row 0 = north, column 0 = longitude -180), names, colors: the format of tools/stockBiomes.py. data/kerbin/biomes.png shows it.
What the ground makes stays where stock has it: Water, Shores, Highlands, Mountains, the polar ice. Deserts, Badlands and Tundra went to the driest, the dry rough and the coldest land, each at its stock share of the globe;
Grasslands are the rest. How the trial was made: this file in commit history, 2026-12-25."""
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FINAL = f"{ROOT}/data/kerbin/biomes.npz"
COLORS = dict(Water=(38, 66, 110), Grasslands=(110, 170, 70), Highlands=(62, 112, 58), Mountains=(135, 125, 115), Shores=(196, 200, 140), Deserts=(235, 205, 130), Badlands=(196, 98, 58), Tundra=(150, 140, 175))
MOVED = ("Grasslands", "Deserts", "Badlands", "Tundra")


def freeze():
    if os.path.exists(FINAL):
        sys.exit("the final map exists; delete it by hand if it really must change")
    z = np.load(f"{ROOT}/logs/procKerbin/movedBiomes.npz"); names = [str(n) for n in z["names"]]
    s = np.load(f"{ROOT}/logs/stockMaps/Kerbin/biomes.npz"); own = [str(n) for n in s["names"]]
    trial = np.array([own.index(n) for n in names], np.uint8)[z["climate"]]
    lat = 90 - (np.arange(1024) + .5) / 1024 * 180
    warm = np.abs(lat)[:, None] < 50                                      # a few specks of tundra on the equator came from mountains built far too high
    trial = np.where((trial == own.index("Tundra")) & warm, own.index("Grasslands"), trial)
    big = np.repeat(np.repeat(trial, 2, 0), 2, 1)
    free = np.isin(s["index"], [own.index(n) for n in MOVED])
    pick = np.isin(big, [own.index(n) for n in MOVED])
    out = np.where(free, np.where(pick, big, own.index("Grasslands")), s["index"]).astype(np.uint8)          # stock's own fine borders where nothing moved
    os.makedirs(os.path.dirname(FINAL), exist_ok=True)
    col = np.array([COLORS.get(n, (240, 245, 250)) for n in own], np.uint8)
    np.savez_compressed(FINAL, index=out, names=np.array(own), colors=col.astype(np.int32))
    Image.fromarray(col[out]).save(FINAL.replace(".npz", ".png"), optimize=True)
    w = np.cos(np.radians(90 - (np.arange(2048) + .5) / 2048 * 180))[:, None] * np.ones(4096); w /= w.sum()
    print("share of the globe, final (stock): " + "  ".join(f"{n} {w[out == i].sum():.1%} ({w[s['index'] == i].sum():.1%})" for i, n in enumerate(own)))


if __name__ == "__main__":
    freeze() if sys.argv[1:] == ["freeze"] else print(__doc__)
