#!/usr/bin/env python3
"""Where Kerbin's sea freezes. Kerbin has no seasons, so one map holds all year. export.py calls current() and stores its result in the WARM layer over the sea; kerbinMap.h (seaIce) turns that into ice.
  .venv/bin/python tools/kerbin/seaIce.py     # logs/kerbinGame/ice/map.png: both poles; share of the sea by latitude
Rules, as on Earth: poleward of some 45 degrees the western side of an ocean has a cold current from the pole (Labrador, East Greenland, Oyashio: ice to 48 N), the eastern side a warm one (Norway: open water at 70 N);
a sea closed in by land gets no heat from the ocean and freezes sooner (Hudson Bay, Okhotsk)."""
import os, sys
import cupy as cp
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.realpath(f"{HERE}/../.."); sys.path[:0] = [HERE, f"{HERE}/game"]
COLD, WARM, CLOSED = 8., 5., 4.             # K at most: cold current, warm current, closed-in sea
REACH = 350.                                # km: width of a current along its coast


def current(sea, warm, blur):
    """K to add to the air's yearly mean over the sea. sea: bool, row 0 north, column 0 longitude -180; warm: C, same shape; blur(a, km)."""
    h, w = sea.shape; s = cp.asarray(sea); lat = 90 - (np.arange(h) + .5) / h * 180; px = cp.asarray(np.pi * 2 * 1500 * np.maximum(np.cos(np.radians(lat)), .02) / w, cp.float32)[:, None]
    def to_land(step):                       # km to the nearest land westward (-1) or eastward (1), along the parallel
        i = cp.arange(2 * w, dtype=cp.int32)[None]; t = cp.concatenate([s, s], 1); t = t if step < 0 else t[:, ::-1]
        last = cp.where(~t, i, -10 ** 7); last = cp.asarray(np.maximum.accumulate(cp.asnumpy(last), 1)); d = (i - last)[:, w:]; return cp.minimum((d if step < 0 else d[:, ::-1]) * px, 1e5)
    west, east = to_land(-1), to_land(1); land = blur((~s).astype(cp.float32), 170.)
    d = -COLD * cp.exp(-west / REACH) * (1 - cp.exp(-east / 250.)) + WARM * cp.exp(-east / REACH) * (1 - cp.exp(-west / 250.)); d -= CLOSED * cp.clip((land - .35) / .35, 0, 1); d = cp.where(s, d, 0)
    d = blur(d, 45.) / cp.maximum(blur(s.astype(cp.float32), 45.), .05)
    t = cp.asarray(warm); return d * cp.clip((8.5 - t) / 3, 0, 1)                # nothing where it is warm: trees and palms read the same layer, but only above 8 C


if __name__ == "__main__":
    import air, export as E, whole as G
    from PIL import Image
    O = f"{ROOT}/logs/kerbinGame/ice"; os.makedirs(O, exist_ok=True); co = E.small(np.load(f"{G.OUT}/coast.npy", mmap_mode="r")); sea = co <= 0; lat = 90 - (np.arange(E.LH) + .5) / E.LH * 180
    warm = np.repeat(air.warmth(lat).astype(np.float32)[:, None], E.LW, 1); t = warm + cp.asnumpy(current(sea, warm, E.blur)); b = np.load(f"{ROOT}/data/kerbin/biomes.npz"); shelf = np.isin(b["index"], [9, 10, 8])
    ice = np.clip((1. - t) / 7, 0, 1); ice = ice * ice * (3 - 2 * ice)
    for a in range(55, 90, 5):
        for n, m in (("N", lat >= a), ("S", lat <= -a)): q = m & (np.abs(lat) < a + 5); s = sea[q]; print(f"{a}-{a + 5} {n}: sea {s.mean():.2f} of it ice {ice[q][s].mean() if s.any() else 0:.2f}, ice shelf {shelf[q].mean():.2f}", end=" | ")
        print()
    out = []
    for sign in (1, -1):
        y, x = np.mgrid[-1:1:900j, -1:1:900j]; r = np.hypot(x, y) * 40; la = sign * (90 - r); lo = np.degrees(np.arctan2(x, -y * sign)); j = np.clip(((90 - la) / 180 * E.LH).astype(int), 0, E.LH - 1); i = (((lo + 180) / 360 * E.LW).astype(int)) % E.LW
        c = np.where(sea[j, i][..., None], np.array([20, 50, 95.]) + ice[j, i][..., None] * np.array([215, 195, 155.]), np.where(shelf[j, i][..., None], np.array([200, 215, 235.]), np.array([95, 125, 70.])))
        for k in (60, 70, 80): c[np.abs(r - (90 - k)) < .06] = (255, 60, 60)
        c[r > 40] = 0; out.append(c)
    Image.fromarray(np.concatenate(out, 1).clip(0, 255).astype(np.uint8)).save(f"{O}/map.png")
