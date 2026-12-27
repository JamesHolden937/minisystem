#!/usr/bin/env python3
"""Our own Kerbin for the game: GameData/MiniSystem/PluginData/Kerbin/ and MiniSystemKerbin.cfg. Run build.sh too (the DLLs) and canopy/build.sh (the woods' shader).
  .venv/bin/python tools/kerbin/game/export.py [map] [biomes] [orbit] [cfg] [site]      any of them alone; the first four by default
  map      ground.bin: height, coast, cliffs (16384 x 8192) and biome weights, dryness, climate (4096 x 2048), as kerbinMap.h reads them
  site     only the space center's place (KSC in config.py) into ground.bin; run cfg too
  biomes   Biomes.png: the final biome map with Water and Shores fitted to our coast
  orbit    Color, Height, Bump .dds: the same ground from orbit, fine relief included, averaged over 2 x 2 points a pixel
Deleting MiniSystemKerbin.cfg from the game gives TPR's Kerbin back whole."""
import json, math, os, re, shutil, subprocess, sys, tempfile
import cupy as cp
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.realpath(f"{HERE}/../../.."); sys.path[:0] = [f"{ROOT}/tools/bake", f"{ROOT}/tools/kerbin"]
import air, chance, convert, region as K, seaIce, whole as G
OUT = f"{ROOT}/GameData/MiniSystem/PluginData/Kerbin"; REL = "MiniSystem/PluginData/Kerbin"; TMP = f"{ROOT}/logs/kerbinGame"; EXE = f"{TMP}/kerbinTool"; RAW = f"{OUT}/ground.bin"
os.makedirs(OUT, exist_ok=True); os.makedirs(TMP, exist_ok=True)
LW, LH = 4096, 2048
from config import KSC          # middle of the space center's buildings (they reach 2125 m); LEVEL: the height they are built for: tools/farm/cities.py. The level ground ends well before the beach, or it lifts the sea floor and paints it as sand
LEVEL, FLAT, END = 64.78, 2350., 3200.


def tool():
    src = [f"{HERE}/kerbinTool.cpp", f"{HERE}/kerbinMap.h", f"{ROOT}/tools/erosion/biomes.h", f"{ROOT}/tools/erosion/erosionNoise.h"]
    if not os.path.exists(EXE) or os.path.getmtime(EXE) < max(map(os.path.getmtime, src)):
        subprocess.run(["g++", "-O3", "-march=x86-64-v3", "-ffast-math", "-fno-finite-math-only", "-fopenmp", "--param", "max-completely-peeled-insns=4000", "-std=c++17", "-o", EXE, src[0]], check=True)


def vec(la, lo): la, lo = np.radians(la), np.radians(lo); return np.stack([np.cos(la) * np.cos(lo), np.sin(la), np.cos(la) * np.sin(lo)], -1)


def blur(a, km):
    """Gaussian of `km` on the ground, on a map of any size, right up to the poles."""
    a = cp.asarray(a, cp.float32); h, w = a.shape; px = np.pi * 1500 / h; c = cp.asarray(np.cos(np.radians(90 - (np.arange(h) + .5) / h * 180)), cp.float32)[:, None]
    k = cp.fft.rfftfreq(w)[None] * 2 * np.pi; a = cp.fft.irfft(cp.fft.rfft(a, axis=1) * cp.exp(-.5 * (k * cp.minimum(km / (px * cp.maximum(c, .02)), w / 4)) ** 2), w, axis=1)
    f = cp.concatenate([a, cp.roll(a[::-1], w // 2, 1)]); k = cp.fft.rfftfreq(2 * h)[:, None] * 2 * np.pi                    # down one side and up the other: a closed ring
    return cp.fft.irfft(cp.fft.rfft(f, axis=0) * cp.exp(-.5 * (k * km / px) ** 2), 2 * h, axis=0)[:h].astype(cp.float32)


def small(a, how="mean"):
    """A 16384 x 8192 map at a quarter of the size."""
    o = np.empty((LH, LW), np.float32)
    for r in range(0, LH, 256): q = np.asarray(a[4 * r:4 * r + 1024], np.float32).reshape(256, 4, LW, 4); o[r:r + 256] = getattr(q, how)((1, 3))
    return o


def header():
    head = np.zeros(1, np.dtype([("magic", "S8"), ("size", "<i4", 4), ("scale", "<f4", 2), ("at", "<f8", 3), ("level", "<f4", 4)]))
    head["magic"], head["size"], head["scale"], head["at"], head["level"] = b"KERBIN_1", (G.GW, G.GH, LW, LH), (-G.DEEP, G.SCALE), tuple(vec(*KSC) * 1.5e6), (LEVEL, FLAT, END, 0); return head


def site():
    """Another place for the space center: only the first bytes of ground.bin say where its level ground is. In a copy: an instance may have the old one mapped."""
    subprocess.run(["cp", "--reflink=auto", RAW, RAW + ".new"], check=True)
    with open(RAW + ".new", "r+b") as f: f.write(header().tobytes())
    os.replace(RAW + ".new", RAW); print("space center at", *KSC)


def write_map():
    W = f"{G.OUT}"; coast, wall = np.load(f"{W}/coast.npy", mmap_mode="r"), np.load(f"{W}/wall.npy", mmap_mode="r"); area = np.memmap(f"{W}/area.f32", "<f4", "r", shape=(G.GH, G.GW)); h16 = np.memmap(f"{ROOT}/data/kerbin/height16k.r16", "<u2", "r", shape=(G.GH, G.GW))
    b = np.load(f"{ROOT}/data/kerbin/biomes.npz"); raw = cp.zeros((8, LH, LW), cp.float32); step = K.step
    for i, n in enumerate(b["names"]):
        if str(n) in K.BIOME: raw[K.BIOME[str(n)]] += cp.asarray(b["index"] == i)
    # region.py's spread() and dryness(), for the whole globe at once
    co, A = cp.asarray(small(coast)), cp.asarray(small(area)); w = cp.stack([blur(k, 2.5) for k in raw]).clip(0, 1); w[K.S] *= 1 - step(6, 22, co); w[K.G] += cp.maximum(1 - w.sum(0), 0); w /= w.sum(0)
    p = G.globe(LW, LH)[:3]; hill = blur(cp.maximum(cp.asarray(small(h16)) * G.SCALE - G.DEEP, 0), 1.5); water = cp.asarray(small(area, "max")); wet = blur(cp.clip(cp.log10(water + .3) / 2.6, 0, 1), 1.2); inland = 1 - raw[K.S] + 1e-3
    dry = 1.12 * sum(a * blur(raw[K.D] + raw[K.B], s) / blur(inland, s) for a, s in ((.4, 7.), (.6, 20.))) - .06
    dry = cp.clip(dry + (.20 * chance.noise(p, 16, 210, 3) - .50 * (wet - .4) - .10 * step(300, 900, hill)) * step(0, .2, dry) * (1 - step(.75, 1, dry)), 0, 1)
    c = np.load(f"{K.BASE}/climate.npz"); lay = lambda n: G.lay(c[n].astype(np.float32), LW, LH); lat = 90 - (np.arange(LH) + .5) / LH * 180; warm = cp.asarray(air.warmth(lat), cp.float32)[:, None] * cp.ones(LW, cp.float32)
    warm += seaIce.current(cp.asnumpy(co <= 0), warm, blur)            # over cold seas: what the currents add
    layers = [*w, dry, lay("line") / 4080, lay("trees") / 4080, lay("moist"), cp.asarray(small(np.load(f"{W}/chalk.npy", mmap_mode="r"))), cp.asarray(small(np.load(f"{W}/bank.npy", mmap_mode="r"), "max")), cp.clip(1.7 * wet, 0, 1), (warm + 45) / 85]
    L = np.stack([cp.asnumpy(cp.rint(cp.clip(q, 0, 1) * 255).astype(cp.uint8)) for q in layers], -1)
    head = header()
    with open(RAW + ".new", "wb") as f:                       # a new file: an instance may have the old one mapped
        head.tofile(f); px = np.dtype([("h", "<u2"), ("coast", "i1"), ("wall", "u1")])
        for a in range(0, G.GH, 512):
            s = slice(a, a + 512); o = np.empty((512, G.GW), px); q = np.clip(coast[s] / 2.5, -1, 1); o["h"] = h16[s]; o["coast"] = np.rint(np.sign(q) * np.sqrt(np.abs(q)) * 127); o["wall"] = np.clip(np.rint(wall[s] / 2), 0, 255); o.tofile(f)
        L.tofile(f)
    os.replace(RAW + ".new", RAW); print(f"ground.bin {os.path.getsize(RAW) / 1e6:.0f} MB")


def biomes():
    """TPR's names and colours. A pixel is Water where our sea is, except the shallows that stock counts to its Shores; TPR's cold sea and shore, where the icebergs drift, begin at the latitude where TPR has them."""
    b = np.load(f"{ROOT}/data/kerbin/biomes.npz"); idx, names = b["index"].copy(), [str(n) for n in b["names"]]; at = {n: i for i, n in enumerate(names)}; co = small(np.load(f"{G.OUT}/coast.npy", mmap_mode="r")); sea = co <= 0
    shelf = np.isin(idx, [at["Northern Ice Shelf"], at["Southern Ice Shelf"]]); idx[sea & ~shelf & ((co < -5) | (idx != at["Shores"]))] = at["Water"]; idx[sea & (co > -2.5) & ~shelf] = at["Shores"]; idx[~sea & (idx == at["Water"])] = at["Shores"]
    p = G.globe(LW, LH); lat = cp.asnumpy(cp.degrees(p[3])); edge = 60 + 2.5 * cp.asnumpy(chance.noise(p[:3], 700, 230, 3)); cold = np.abs(lat) > edge
    colors = [tuple(int(v) for v in c) for c in b["colors"]] + [(0x25, 0x4C, 0x4F), (0x33, 0x20, 0x4C)]; names += ["The Cold Ocean", "Cold Shores"]; idx[cold & (idx == at["Water"])] = len(names) - 2; idx[cold & (idx == at["Shores"])] = len(names) - 1
    text = open(os.path.expanduser("~/KSP-Retooled/GameData/TPR/KopernicusFiles/03_Kerbin.cfg")).read(); a = np.cos(np.radians(lat)); a /= a.sum()
    for i, n in enumerate(names):
        c = re.search(rf"name = {re.escape(n)}\b.*?color = (\S+)", text, re.S)[1]; colors[i] = tuple(int(c[k:k + 2], 16) for k in (1, 3, 5)) if c[0] == "#" else tuple(round(float(v) * 255) for v in c.split(",")[:3]); print(f"  {n:20} {100 * a[idx == i].sum():5.2f} %  {colors[i]}")
    x = (np.arange(LW) + .5) / LW; img = np.array(colors, np.uint8)[idx][:, np.floor((((90 - 360 * x) + 180) % 360) / 360 * LW).astype(int)]        # the game's maps run from longitude 90 westward
    Image.fromarray(img).save(f"{OUT}/Biomes.png", optimize=True)


def orbit():
    tool(); t = tempfile.mkdtemp(dir=TMP); subprocess.run([EXE, RAW, "orbit", f"{t}/Kerbin", "8192", "2"], check=True)
    json.dump(dict(w=8192, h=4096, radius=1500000, mapOcean=1, oceanHeight=0, oceanColor=[.02, .13, .27], iceColor=[.59, .62, .66]), open(f"{t}/Kerbin.json", "w"))        # ice as in canopy/Ice.shader
    convert.OUT = t; lo, hi, _ = convert.convert(t, "Kerbin")
    for k in ("Color", "Height", "Bump"): shutil.move(f"{t}/Kerbin_{k}.dds", f"{OUT}/{k}.dds")
    shutil.rmtree(t); json.dump([lo, hi], open(f"{TMP}/range.json", "w")); print(f"orbit heights {lo:.0f} .. {hi:.0f} m")


if __name__ == "__main__":
    want = sys.argv[1:] or ["map", "biomes", "orbit", "cfg"]
    if "map" in want: write_map()
    if "site" in want: site()
    if "biomes" in want: biomes()
    if "orbit" in want: orbit()
    if "cfg" in want: Image.new("RGB", (64, 32), (5, 33, 69)).save(f"{OUT}/Sea.png"); import config; config.write(OUT, REL, *json.load(open(f"{TMP}/range.json")))
