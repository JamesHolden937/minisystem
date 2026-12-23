#!/usr/bin/env python3
"""Pictures and numbers for the erosion noise, without KSP.
  demo.py sheet [Biome..]    -> logs/erosion/<Biome>_{view,top}.png and biomes_{view,top}.png
  demo.py compare Biome..    -> map | current stack | damped fbm | new | real simulation, logs/erosion/compare_<Biome>.png
  demo.py bench | stats      -> cost per vertex | relief, slope, undrained hollows"""
import os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = f"{HERE}/../../logs/erosion"; EXE = f"{OUT}/demo"
BIOMES = "Grasslands Highlands Mountains Deserts Badlands Tundra IceCaps IceShelf Shores ColdShores Seabed".split()
os.makedirs(OUT, exist_ok=True)
subprocess.run(["g++", "-O3", "-march=x86-64-v3", "-ffast-math", "-fno-finite-math-only", "-fopenmp", "--param", "max-completely-peeled-insns=4000", "-std=c++17", "-o", EXE, f"{HERE}/demo.cpp"], check=True)
def shot(algo, b, *a):
    f = f"{OUT}/{b}_{algo}"; subprocess.run([EXE, "render", f, algo, b, *map(str, a)], check=True); r = {}
    for k in ("view", "top"):
        r[k] = Image.open(f"{f}_{k}.ppm").convert("RGB"); r[k].load(); os.remove(f"{f}_{k}.ppm"); r[k].save(f"{f}_{k}.png")
    return r
def tag(im, t):
    d = ImageDraw.Draw(im); d.rectangle((0, 0, 14 + 11 * len(t), 30), fill=(0, 0, 0)); d.text((8, 4), t, fill=(255, 255, 255), font_size=20); return im
cmd, args = sys.argv[1], sys.argv[2:]
pool = ThreadPoolExecutor(4)
if cmd == "sheet":
    bs = args or BIOMES
    for k, w, h, cols in (("view", 1280, 640, 2), ("top", 700, 700, 4)):
        sh = Image.new("RGB", (cols * w, (len(bs) + cols - 1) // cols * h))
        if k == "view": shots = list(pool.map(lambda b: shot("new", b), bs))
        for i, b in enumerate(bs): sh.paste(tag(shots[i][k].resize((w, h)), b), (i % cols * w, i // cols * h))
        sh.resize((sh.width * 3 // 4, sh.height * 3 // 4)).save(f"{OUT}/biomes_{k}.png")
elif cmd == "compare":
    al = [("map", "map alone"), ("stock", "current stack"), ("damped", "damped fbm"), ("new", "new"), ("sim", "real simulation")]
    jobs = {(b, a): pool.submit(shot, a, b, 40, 20 if a != "sim" else 40) for b in args for a, _ in al}
    for b in args:
        sh = Image.new("RGB", (len(al) * 600, 900))
        for i, (a, t) in enumerate(al):
            r = jobs[b, a].result(); sh.paste(tag(r["top"].resize((600, 600)), t), (i * 600, 0)); sh.paste(r["view"].resize((600, 300)), (i * 600, 600))
        sh.save(f"{OUT}/compare_{b}.png")
else: subprocess.run([EXE, cmd], check=True)
