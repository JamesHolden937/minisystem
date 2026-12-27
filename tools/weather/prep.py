#!/usr/bin/env python3
"""Fixed input of the offline weather (weather.h): logs/weather/in_W.bin for each grid width. Land, heights and mean winds are those of tools/kerbin/climate.py, temperature is air.py's.

  .venv/bin/python tools/weather/prep.py [512 1024]"""
import os
import sys

import cupy as cp
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [f"{ROOT}/tools/kerbin", f"{ROOT}/tools"]
import air
import climate as C
import planet as P
import seaIce

OUT = f"{ROOT}/logs/weather"
BELTS = (-9., 0., 9.)                     # latitudes the trade winds may meet at; weather.h blends between them
STEEP = 1.8                               # how much steeper than the mean the sun alone would make the fall of temperature towards the poles: storms live on the difference


def write(w):
    p, part = C.kerbin(w); p.grid(); h = w // 2
    ground = lambda km: cp.asnumpy(P.blur(cp.asarray(p.z), km)).astype(np.float32)
    broad, near = ground(60), ground(25)
    full = 2.1 * 6.112 * np.exp(17.62 * air.warmth(p.lat[:, None], broad) / (243.1 + air.warmth(p.lat[:, None], broad)))
    winds = []
    for b in BELTS:
        u, v, d, free, west = p.winds(b, C.KNOBS); winds += [u, v, d, free]
    # thermal wind between the two layers (750 and 250 hPa) that the sun alone would set up: R ln 3 / f * dT/dy, faded out where f is small, and towards the poles,
    # where the game's temperature falls so steeply that all storms would gather there
    la = p.lat; om = 2 * np.pi / 28820.208941; f = 2 * om * np.sin(np.radians(la)); fine = np.linspace(-90, 90, 1801); t = air.warmth(fine)
    k = np.ones(61) / 61; t = np.convolve(np.pad(t, 30, "edge"), k, "valid"); dt = np.interp(la, fine, np.gradient(t, np.radians(.1) * 1500e3))
    shear = -287 * np.log(3) / np.where(np.abs(f) < 1e-5, 1e-5, f) * dt * STEEP * np.clip((np.abs(la) - 26) / 14, 0, 1) ** 2 * np.clip((76 - np.abs(la)) / 22, 0, 1)
    damp = np.load(f"{P.OUT}/climate.npz")["damp"]; k = damp.shape[1] // w; damp = damp.reshape(h, k, w, k).mean((1, 3))
    # the sea against its latitude's mean, K: seaIce.py's currents poleward of some 40 degrees; nearer the equator the cold one runs along the eastern side of an ocean (California, Namibia)
    sea = np.asarray(p.sea if isinstance(p.sea, np.ndarray) else cp.asnumpy(p.sea), bool); chill = np.full((h, w), -99., np.float32); high = np.clip((np.abs(la) - 34) / 12, 0, 1)[:, None]
    cur = lambda s: cp.asnumpy(seaIce.current(s, chill, P.blur)); sst = high * cur(sea) + (1 - high) * .8 * cur(sea[:, ::-1])[:, ::-1] * np.clip((np.abs(la) - 5) / 12, 0, 1)[:, None]
    sst = cp.asnumpy(P.blur(cp.asarray(sst * sea, cp.float32), 40)) / np.maximum(cp.asnumpy(P.blur(cp.asarray(sea, cp.float32), 40)), .1) * sea
    # breeze from sea to land, 1 = 5 m/s at the warmest hour; and how fast it spreads (1/s)
    shore = cp.asnumpy(P.blur(cp.asarray(~sea, cp.float32), 35)); m = np.pi * 1500e3 / h; c = np.maximum(np.cos(np.radians(la)), .1)[:, None]
    bx, by = (np.roll(shore, -1, 1) - np.roll(shore, 1, 1)) / 2 / m / c, -np.gradient(shore)[0] / m; k = 1 / np.maximum(np.hypot(bx, by), 1 / 110e3); bx, by = bx * k, by * k
    spread = (np.roll(bx, -1, 1) - np.roll(bx, 1, 1)) / 2 / m / c - np.gradient(by)[0] / m
    sand = cp.asnumpy(part["Deserts"] + .7 * part["Badlands"]); swing = air.warmth(la, 0, 1.) / 2 - air.warmth(la, 0, 0.) / 2
    os.makedirs(OUT, exist_ok=True)
    with open(f"{OUT}/in_{w}.bin", "wb") as o:
        np.array([w, h], np.int32).tofile(o); shear.astype(np.float32).tofile(o); air.warmth(la).astype(np.float32).tofile(o); swing.astype(np.float32).tofile(o)
        for a in [p.sea.astype(np.float32) if isinstance(p.sea, np.ndarray) else cp.asnumpy(p.sea).astype(np.float32), broad, near, full, *winds, damp, sst, bx, by, spread, sand]:
            a = cp.asnumpy(a) if isinstance(a, cp.ndarray) else np.asarray(a); np.broadcast_to(a, (h, w)).astype(np.float32).tofile(o)
    print(w, "shear m/s by latitude:", {int(a): round(float(np.interp(a, la[::-1], shear[::-1])), 1) for a in range(-80, 81, 20)}, "ground to", round(float(near.max())), "m; sea", round(float(sst.min()), 1), "to", round(float(sst.max()), 1), "K")


for w in map(int, sys.argv[1:] or (512, 1024)):
    write(w)
