#!/usr/bin/env python3
"""The procedural Mun for the game: GameData/MiniSystem/PluginData/Mun/ and MiniSystemMun.cfg. Run plugin/build.sh too (the DLLs).
  ground.bin        height, colour, lava: what the ground is made from (the viewer's file, see munMap.h)
  Color, Height, Bump .dds   the view from orbit: the same ground, fine layer included, averaged over 5 x 5 points per pixel
  Biomes.png        TPR's biome names on our own seas, craters and heights
Deleting MiniSystemMun.cfg from the game gives TPR's Mun back whole."""
import json, os, re, shutil, subprocess, sys, tempfile
import cupy as cp
import numpy as np
from cupyx.scipy import ndimage as nd
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.realpath(f"{HERE}/../.."); sys.path.insert(0, f"{ROOT}/tools/bake"); sys.path.insert(0, HERE)
import convert
import demo                                        # builds the viewer and logs/munpqs/ground.bin
OUT = f"{ROOT}/GameData/MiniSystem/PluginData/Mun"; REL = "MiniSystem/PluginData/Mun"; os.makedirs(OUT, exist_ok=True)
BIOMES = dict(Lowlands=(64, 64, 64), Midlands=(128, 128, 128), Highlands=(192, 192, 192), Slopes=(255, 255, 255), Rilles=(182, 255, 0), EjectaRays=(255, 147, 194), PolarLowlands=(143, 183, 163),
              PolarHighlands=(196, 247, 222), Maria=(0, 0, 0), WesternOcean=(0, 74, 127), NorthernSea=(127, 146, 255), SouthernSea=(129, 0, 2), CircleSea=(224, 54, 20), GreatCentralOcean=(0, 112, 112),
              SeaOfDreams=(246, 212, 42), ObscuredSea=(0, 166, 132), RingedSea=(235, 133, 31), LittleFarsideSea=(250, 233, 148), CrescentSea=(127, 89, 63), CloverCrater=(0, 127, 70), TechoCrater=(178, 0, 255))
# lat, lon -> the sea or crater whose lava lies there (seed 1). The first four share one ocean, split between them by distance
OCEAN = dict(GreatCentralOcean=(-5, 5), WesternOcean=(0, -65), NorthernSea=(50, -40), SouthernSea=(-45, -30))
SEAS = dict(SeaOfDreams=(12, 139), ObscuredSea=(-30, 160), CircleSea=(5, 58), RingedSea=(28, -2), LittleFarsideSea=(-1, -139), CrescentSea=(-20, 131), CloverCrater=(38, 137), TechoCrater=(31, 138))


def vec(la, lo): la, lo = np.radians(la), np.radians(lo); return np.stack([np.cos(la) * np.cos(lo), np.sin(la), np.cos(la) * np.sin(lo)], -1)


def biomes():
    z = np.load(demo.SRC); H = demo.even_poles(z["height"])[::2, ::2]; lava = z["lava"][::2, ::2] > 127; tone = z["color"].mean(-1)[::2, ::2]; h, w = H.shape
    lat = 90 - (np.arange(h) + 0.5) / h * 180; lon = (np.arange(w) + 0.5) / w * 360 - 180; La, Lo = np.meshgrid(lat, lon, indexing="ij"); P = vec(La, Lo); cl = np.cos(np.radians(lat))[:, None]
    soft = lambda a, km: cp.asnumpy(nd.gaussian_filter(cp.asarray(a.astype(np.float32)), km / (np.pi * 500 / h), mode=("nearest", "wrap")))
    lab, n = nd.label(cp.asarray(np.pad(lava, ((0, 0), (0, 40)), mode="wrap")), cp.ones((3, 3))); lab = cp.asnumpy(lab); up = np.arange(n + 1)     # joined across longitude 180
    for a, b in {(int(a), int(b)) for a, b in zip(lab[:, :40].ravel(), lab[:, w:].ravel()) if a != b}: up[up == up[b]] = up[a]
    lab = up[lab[:, :w]]; size = np.bincount(lab.ravel(), (cl * np.ones(w)).ravel(), n + 1); size[0] = 0; m = np.full((h, w), "Midlands", "U20")
    land = soft(H, 4); cut = np.quantile(land[~lava], [0.27, 0.67], weights=(cl * np.ones(w))[~lava], method="inverted_cdf"); m[land < cut[0]] = "Lowlands"; m[land > cut[1]] = "Highlands"
    polar = np.abs(La) > 62; m[polar] = np.where(land[polar] < cut[0], "PolarLowlands", "PolarHighlands")
    step = np.pi * 500e3 / h; g = soft(H, 1.2); slope = np.hypot(np.gradient(g, axis=0) / step, (np.roll(g, -1, 1) - np.roll(g, 1, 1)) / (2 * step * np.maximum(cl, 0.05)))
    m[(soft(tone, 3) > np.quantile(tone[~lava], 0.93)) & ~polar] = "EjectaRays"; m[slope > np.tan(np.radians(25))] = "Slopes"; m[lava] = "Maria"
    big = lab == size.argmax(); names = list(OCEAN); near = np.argmax(P[big] @ vec(*np.array(list(OCEAN.values()), float).T).T + 0.05 * soft(np.random.default_rng(1).normal(size=(h, w)), 12)[big][:, None] * np.arange(4), -1); m[big] = np.array(names)[near]
    used = {int(size.argmax())}
    for name, (la, lo) in SEAS.items():              # the largest unused lava within 9 degrees
        at = np.unique(lab[(P @ vec(la, lo) > np.cos(np.radians(9))) & lava]); at = [i for i in at if i not in used]; i = max(at, key=lambda i: size[i]); used.add(i); m[lab == i] = name
    deep = soft(H, 14) - soft(H, 1); m[lava & (deep > 1100) & np.isin(m, ["Maria", *OCEAN])] = "Rilles"      # canyons: narrow and far below what is beside them
    for k in BIOMES: print(f"  {k:18} {100 * float(((m == k) * cl).sum() / (cl.sum() * w)):.2f} %")
    img = np.zeros((h, w, 3), np.uint8); [img.__setitem__(m == k, c) for k, c in BIOMES.items()]
    x = (np.arange(w) + 0.5) / w; img = img[:, np.floor((((90 - 360 * x) + 180) % 360) / 360 * w).astype(int)]          # the game's maps run from longitude 90 westward
    Image.fromarray(img).save(f"{OUT}/Biomes.png", optimize=True)


def orbit():
    t = tempfile.mkdtemp(); subprocess.run([demo.EXE, demo.RAW, "orbit", f"{t}/Mun", "4096", "5"], check=True)
    json.dump(dict(w=4096, h=2048, radius=500000, mapOcean=0, oceanHeight=0, oceanColor=[0, 0, 0]), open(f"{t}/Mun.json", "w"))
    convert.OUT = t; lo, hi, _ = convert.convert(t, "Mun")
    for k in ("Color", "Height", "Bump"): shutil.move(f"{t}/Mun_{k}.dds", f"{OUT}/{k}.dds")
    shutil.rmtree(t); return lo, hi


CFG = """// generated by tools/munpqs/export.py: our own Mun instead of TPR's (tools/procMun.py for the map, tools/munpqs/ for the ground). Delete this file to get TPR's back.
@Kopernicus:FINAL:NEEDS[TPR,BurstPQS]
{{
    @Body[Mun]
    {{
        %cacheFile = TPR/Cache/Mun_sphere.bin
        @Template
        {{
            @removePQSMods = #$removePQSMods$,VertexHeightNoiseVertHeight        // stock's own noise, up to 400 m, which TPR leaves in
        }}
        @Properties
        {{
            %biomeMap = {rel}/Biomes.png
            %initialRotation = 277.4        // was 230, which put longitude 47 under Kerbin; our map has its seas round longitude 0
        }}
        @ScaledVersion
        {{
            %sphericalModel = True        // Parallax adds the heights to this mesh along its normals: a mesh with its own relief shows every height twice and cracks at longitude 90
            @Material
            {{
                %texture = {rel}/Color.dds
                %normals = {rel}/Bump.dds
            }}
        }}
        @PQS
        {{
            @Mods
            {{
                !VertexHeightNoise,* {{}}
                !VertexHeightNoiseVertHeightCurve2,* {{}}
                !VertexColorMap,* {{}}
                !VertexMitchellNetravaliHeightMap,* {{}}
                !VertexHeightOffset,* {{}}
                !FlattenOcean,* {{}}
                !VoronoiCratersRegional,* {{}}
                MunGround
                {{
                    folder = {rel}
                    order = 10
                    enabled = True
                }}
            }}
        }}
    }}
}}
@ParallaxTerrain:FINAL:NEEDS[ParallaxStock,TPR,BurstPQS]
{{
    @Body[Mun]
    {{
        @ParallaxScaledProperties
        {{
            %minTerrainAltitude = {lo:.3f}
            %maxTerrainAltitude = {hi:.3f}
            @Material
            {{
                %_ColorMap = {rel}/Color.dds
                %_HeightMap = {rel}/Height.dds
                %_BumpMap = {rel}/Bump.dds
            }}
        }}
    }}
}}
"""
if __name__ == "__main__":
    if '--cfg' in sys.argv:           # only the config, with the heights it already has
        lo, hi = (float(re.search(k + r' = ([\d.]+)', open(f'{ROOT}/GameData/MiniSystem/MiniSystemMun.cfg').read())[1]) for k in ('minTerrainAltitude', 'maxTerrainAltitude'))
    else: biomes(); lo, hi = orbit(); shutil.copy(demo.RAW, f"{OUT}/ground.bin")
    open(f"{ROOT}/GameData/MiniSystem/MiniSystemMun.cfg", "w").write(CFG.format(rel=REL, lo=lo, hi=hi)); print(f"orbit heights {lo:.0f} .. {hi:.0f} m; written to {OUT}")
