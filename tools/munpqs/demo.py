#!/usr/bin/env python3
"""Pictures and numbers for the Mun's fine ground (tools/munpqs/craterLayer.h) on the procedural map, without KSP.
  demo.py top LAT LON KM [SUN]              map alone | with the layer, straight down
  demo.py view LAT LON HEADING ALT_M [SUN]  map alone above, with the layer below
  demo.py sheet                             the standard set of places
  demo.py descent LAT LON HEADING           the same spot from 10 km, 2 km, 400 m and 60 m up
  demo.py versus                            the game's own crater mod (stock's settings, the live Mun's) against ours
  demo.py stats [LAYER] | seams | bench             mean and slopes | continuity at cube edges | cost per vertex
Everything lands in logs/munpqs/. MUN=file.npz picks another map."""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = f"{HERE}/../.."; OUT = f"{ROOT}/logs/munpqs"; EXE = f"{OUT}/demo"; RAW = f"{OUT}/ground.bin"
SRC = os.environ.get("MUN", f"{ROOT}/logs/procMun/mun.npz")
os.makedirs(OUT, exist_ok=True)
subprocess.run(["g++", "-O3", "-march=x86-64-v3", "-ffast-math", "-fno-finite-math-only", "-fopenmp", "--param", "max-completely-peeled-insns=4000", "-std=c++17", "-o", EXE, f"{HERE}/demo.cpp"], check=True)
stamp = f"{os.path.abspath(SRC)} {os.path.getmtime(SRC)} ground.bin 1"


def even_poles(a):
    """Near the poles the map's pixels are only metres wide and hold spikes as wide as one pixel: blur each row to about the 767 m the rest of the
    map resolves. Nothing changes below 60 degrees."""
    h, w = a.shape; cl = np.cos((0.5 - (np.arange(h) + 0.5) / h) * np.pi)[:, None]; t = np.clip((0.5 - cl) / 0.35, 0, 1)
    k = np.arange(w // 2 + 1)[None]; f = np.exp(-0.5 * (k * 600 * t / (500e3 * cl)) ** 2)
    return np.where(cl < 0.5, np.fft.irfft(np.fft.rfft(a, axis=1) * f, n=w, axis=1), a)


if not os.path.exists(RAW) or not os.path.exists(RAW + ".src") or open(RAW + ".src").read() != stamp:      # format: munMap.h
    z = np.load(SRC); H = even_poles(z["height"]); lo, hi = float(H.min()), float(H.max())
    byte = lambda a: np.clip(np.rint(even_poles(a.astype(np.float64))), 0, 255).astype(np.uint8)
    with open(RAW, "wb") as f:
        np.array(H.shape[::-1], np.int32).tofile(f); np.array([lo, hi], np.float32).tofile(f); np.rint((H - lo) / (hi - lo) * 65535).astype("<u2").tofile(f)
        np.dstack([byte(z["color"][..., 0]), byte(z["color"][..., 1]), byte(z["color"][..., 2]), byte(z["lava"])]).tofile(f)
    open(RAW + ".src", "w").write(stamp)


def shot(kind, *a, layer=1, sun=None):
    f = f"{OUT}/tmp_{kind}_{'_'.join(map(str, a))}_{layer}.pgm"
    subprocess.run([EXE, RAW, kind, f, *map(str, a), str(layer), *([] if sun is None else [str(sun)])], check=True)
    im = Image.open(f).convert("L"); im.load(); os.remove(f); return im


def tag(im, t):
    d = ImageDraw.Draw(im); d.rectangle((0, 0, 14 + 9 * len(t), 26), fill=0); d.text((8, 4), t, fill=255, font_size=17); return im


def pair(kind, *a, sun=None):
    r = [tag(shot(kind, *a, layer=l, sun=sun), t) for l, t in ((0, "map alone"), (1, "with the fine ground"))]
    w, h = r[0].size; s = Image.new("L", (2 * w, h) if kind == "top" else (w, 2 * h)); s.paste(r[0], (0, 0)); s.paste(r[1], (w, 0) if kind == "top" else (0, h)); return s


PLACES = {"mountains": (25, -20, 240), "land": (12, 100, 60), "coast": (10, 160, 60), "sea": (6, 60, 60)}      # lat, lon, heading of the views
if __name__ == "__main__":
    cmd, a = sys.argv[1], [float(v) for v in sys.argv[2:]]
    if cmd in ("stats", "seams", "bench"): subprocess.run([EXE, RAW, cmd, *sys.argv[2:]], check=True)
    elif cmd == "sheet":
        tops = Image.new("L", (4 * 600, 4 * 600)); views = Image.new("L", (2 * 1000, 4 * 500))
        for i, (name, (la, lo, to)) in enumerate(PLACES.items()):
            for j, km in enumerate((100, 30, 10, 3)): tops.paste(tag(shot("top", la, lo, km).resize((600, 600)), f"{name} {km} km"), (j * 600, i * 600))
            for j, alt in enumerate((3000, 60)): views.paste(tag(shot("view", la, lo, to, alt).resize((1000, 500)), f"{name}, {alt} m up"), (j * 1000, i * 500))
        tops.save(f"{OUT}/tops.png"); views.save(f"{OUT}/views.png"); print(f"{OUT}/tops.png {OUT}/views.png")
    elif cmd == "versus":
        la, lo, to = PLACES["land"]; tops = Image.new("L", (3 * 700, 3 * 700)); views = Image.new("L", (1400, 3 * 700))
        for i, (l, t) in enumerate(((3, "stock"), (2, "live now (TPR)"), (1, "ours"))):
            for j, km in enumerate((60, 15, 4)): tops.paste(tag(shot("top", la, lo, km, layer=l).resize((700, 700)), f"{t}, {km} km"), (j * 700, i * 700))
            views.paste(tag(shot("view", la, lo, to, 3000, layer=l), f"{t}, 3000 m up"), (0, i * 700))
        tops.save(f"{OUT}/versus_tops.png"); views.save(f"{OUT}/versus_views.png"); print(f"{OUT}/versus_tops.png {OUT}/versus_views.png")
    elif cmd == "descent":
        s = Image.new("L", (2 * 1000, 2 * 500))
        for i, alt in enumerate((10000, 2000, 400, 60)): s.paste(tag(shot("view", *a, alt).resize((1000, 500)), f"{alt} m up"), (i % 2 * 1000, i // 2 * 500))
        s.save(f"{OUT}/descent.png"); print(f"{OUT}/descent.png")
    else:
        n = 3 if cmd == "top" else 4; f = f"{OUT}/{cmd}_{'_'.join(f'{v:g}' for v in a)}.png"
        pair(cmd, *a[:n], sun=a[n] if len(a) > n else None).save(f); print(f)
