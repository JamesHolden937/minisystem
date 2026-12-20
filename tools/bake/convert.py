#!/usr/bin/env python3
"""Raw MiniBake output (PluginData/MiniBake/<Body>.{h32,rgba,json}) -> Parallax scaled-space DDS maps + MiniSystemParallax.cfg.

Formats mirror TPR's maps: Color DXT1 (DXT5 when the body has an ocean), Height L8 (L16 for Kerbin/Laythe),
Bump DXT5 (R=255, G=slopeY, B=z, A=slopeX; Kittopia's BumpToNormalMap, strength 1). Row 0 of the raw data is the south pole
(Kittopia order), DDS stores the north first, so everything is flipped. Height v = (alt - min)/(max - min), min/max written to the cfg.

  .venv/bin/python tools/bake/convert.py RAWDIR [Body ...]      -> GameData/MiniSystem/PluginData/Parallax/ + MiniSystemParallax.cfg
"""
import json
import os
import struct
import sys

import etcpak
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "GameData", "MiniSystem", "PluginData", "Parallax")
CFG = os.path.join(ROOT, "GameData", "MiniSystem", "MiniSystemParallax.cfg")
HEIGHT16 = {"Kerbin", "Laythe"}
BODIES = ["Moho", "Eve", "Gilly", "Kerbin", "Mun", "Minmus", "Duna", "Ike", "Dres", "Laythe", "Vall", "Tylo", "Bop", "Pol", "Eeloo"]
HAS_BUMP = {b for b in BODIES if b not in ("Moho", "Tylo")}  # TPR ships no bump for these; keep it that way
FOURCC = {"DXT1": 827611204, "DXT5": 894720068}


def header(w, h, mips, kind):
    base = struct.pack("<4sI", b"DDS ", 124)
    if kind in ("DXT1", "DXT5", "BUMP"):
        blocks = ((w + 3) // 4) * ((h + 3) // 4)
        size = blocks * (8 if kind == "DXT1" else 16)
        pf = struct.pack("<8I", 32, 0x80000004 if kind == "BUMP" else 4, FOURCC["DXT1" if kind == "DXT1" else "DXT5"], 0, 0, 0, 0, 0)
        flags = 659463
    else:
        bits = 8 if kind == "L8" else 16
        size = w * bits // 8
        pf = struct.pack("<8I", 32, 131072, 0, bits, (1 << bits) - 1, 0, 0, 0)
        flags = 135183
    return (base + struct.pack("<6I", flags, h, w, size, 0, mips) + b"\0" * 44 + pf
            + struct.pack("<5I", 4198408, 0, 0, 0, 0))


def mip_chain(a):
    """a: float32 (h, w, c). Full chain down to 1x1, 2x2 box filter."""
    chain = [a]
    while a.shape[0] > 1 or a.shape[1] > 1:
        h, w = a.shape[:2]
        if h > 1:
            a = (a[0:h - h % 2:2] + a[1:h - h % 2 + 1:2]) / 2 if h % 2 == 0 else a[: h // 2 * 2].reshape(h // 2, 2, w, -1).mean(1)
        if w > 1:
            ww = a.shape[1]
            a = a[:, : ww // 2 * 2].reshape(a.shape[0], ww // 2, 2, -1).mean(2)
        chain.append(a)
    return chain


def to_rgba8(a):
    return np.ascontiguousarray(np.clip(a + 0.5, 0, 255).astype(np.uint8))


def compress(a8, kind):
    h, w = a8.shape[:2]
    if h % 4 or w % 4:  # tail mips: pad by edge replication to whole blocks
        a8 = np.pad(a8, ((0, -h % 4), (0, -w % 4), (0, 0)), mode="edge")
        h, w = a8.shape[:2]
    data = a8.tobytes()
    return etcpak.compress_bc1(data, w, h) if kind == "DXT1" else etcpak.compress_bc3(data, w, h)


def write_dds(path, a, kind):
    """a: float (h, w, 4) in 0..255 (colour kinds) or (h, w, 1) in 0..255*257 (L16 uses 0..65535)."""
    chain = mip_chain(a.astype(np.float32))
    h, w = a.shape[:2]
    with open(path, "wb") as f:
        f.write(header(w, h, len(chain), kind))
        for m in chain:
            if kind in ("DXT1", "DXT5", "BUMP"):
                f.write(compress(to_rgba8(m), "DXT1" if kind == "DXT1" else "DXT5"))
            elif kind == "L8":
                f.write(to_rgba8(m[..., 0]).tobytes() if False else np.clip(m[..., 0] + 0.5, 0, 255).astype(np.uint8).tobytes())
            else:
                f.write(np.clip(m[..., 0] + 0.5, 0, 65535).astype("<u2").tobytes())


TPR_MAPS = os.path.expanduser("~/KSP-Retooled/GameData/TPR/Configs/NewParallaxConfigs/Plugindata")


def tpr_slope_rms(body):
    """RMS slope (G and A, 0..1 of full tilt) of TPR's own bump map, or None. TPR's strength differs per body (0.27-0.63 of
    Kittopia's default), so each new map is scaled to the same RMS slope as the TPR map it replaces."""
    f = f"{TPR_MAPS}/{body}_Bump.dds"
    if not os.path.exists(f):
        return None
    from PIL import Image
    a = np.asarray(Image.open(f)).astype(np.float32)
    return float(np.sqrt((((a[..., 1] - 127.5) / 127.5) ** 2 + ((a[..., 3] - 127.5) / 127.5) ** 2).mean() / 2))


def normals(hm, radius, ocean_h, has_ocean, target=None):
    """Kittopia's BumpToNormalMap with heights in metres (hm: (h, w) float32). Returns (h, w, 4) 0..255 as R,G,B,A."""
    h, w = hm.shape
    dS = radius * 2 * np.pi / w
    dX = np.roll(hm, 1, axis=1) - np.roll(hm, -1, axis=1)
    dY = np.zeros_like(hm)
    dY[1:-1] = hm[:-2] - hm[2:]
    sx = dX / np.sqrt(dX * dX + dS * dS)
    sy = dY / np.sqrt(dY * dY + dS * dS)
    flat = np.zeros_like(hm, dtype=bool)
    flat[0] = flat[-1] = True
    flat |= hm <= (ocean_h if has_ocean else -1e30)
    sx[flat] = 0
    sy[flat] = 0
    if target:
        k = target / float(np.sqrt((sx * sx + sy * sy).mean() / 2))
        sx = np.clip(sx * k, -1, 1)
        sy = np.clip(sy * k, -1, 1)
        print("   normal strength x%.3f vs Kittopia default" % k)
    nz = np.sqrt(np.clip(1 - sx * sx - sy * sy, 0, 1))
    out = np.empty((h, w, 4), np.float32)
    out[..., 0] = 255
    out[..., 1] = (1 + sy) / 2 * 255
    out[..., 2] = nz * 255
    out[..., 3] = (1 + sx) / 2 * 255
    return out


def downsample_h(hm, w):
    while hm.shape[1] > w:
        hm = (hm[:, 0::2] + hm[:, 1::2]) / 2
        hm = (hm[0::2] + hm[1::2]) / 2
    return hm


def convert(raw, body):
    meta = json.load(open(f"{raw}/{body}.json"))
    w, h = meta["w"], meta["h"]
    hm = np.fromfile(f"{raw}/{body}.h32", np.float32).reshape(h, w)
    col = np.fromfile(f"{raw}/{body}.rgba", np.uint8).reshape(h, w, 4).astype(np.float32)
    ocean = bool(meta["mapOcean"])
    oh = meta["oceanHeight"]
    # Kittopia colour rule (transparentMaps): land alpha 0, ocean = ocean colour, alpha 1; no ocean -> alpha 1
    if ocean:
        sea = hm <= oh
        col[..., 3] = np.where(sea, 255, 0)
        col[sea, :3] = np.array(meta["oceanColor"]) * 255
    else:
        col[..., 3] = 255
    lo, hi = float(hm.min()), float(hm.max())
    os.makedirs(OUT, exist_ok=True)
    # height map at 4096 wide whatever the bake resolution
    hs = downsample_h(hm, 4096)
    v = (hs - lo) / (hi - lo)
    flip = lambda a: a  # TPR's DDS rows are in raw (Kittopia) order, checked by correlation
    if body in HEIGHT16:
        write_dds(f"{OUT}/{body}_Height.dds", flip(v)[..., None] * 65535, "L16")
    else:
        write_dds(f"{OUT}/{body}_Height.dds", flip(v)[..., None] * 255, "L8")
    write_dds(f"{OUT}/{body}_Color.dds", flip(col), "DXT5" if ocean else "DXT1")
    if body in HAS_BUMP:
        write_dds(f"{OUT}/{body}_Bump.dds", flip(normals(hs, meta["radius"], oh, ocean, tpr_slope_rms(body))), "BUMP")
    return lo, hi, ocean


def write_cfg(info):
    lines = ["// generated by tools/bake/convert.py: Parallax scaled-space maps baked from the current PQS (MiniBake)",
             "@ParallaxTerrain:LAST[MiniSystem]:NEEDS[ParallaxStock]", "{"]
    for body, (lo, hi, ocean) in info.items():
        p = f"MiniSystem/PluginData/Parallax/{body}"
        lines += [f"    @Body[{body}]", "    {", "        @ParallaxScaledProperties", "        {",
                  f"            %minTerrainAltitude = {lo:.3f}", f"            %maxTerrainAltitude = {hi:.3f}",
                  "            @Material", "            {",
                  f"                %_ColorMap = {p}_Color.dds",
                  f"                %_HeightMap = {p}_Height.dds"]
        if body in HAS_BUMP:
            lines.append(f"                %_BumpMap = {p}_Bump.dds")
        lines += ["            }", "        }", "    }"]
    lines.append("}")
    open(CFG, "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    raw = sys.argv[1]
    only = sys.argv[2:] or [b for b in BODIES if os.path.exists(f"{raw}/{b}.json")]
    info = {}
    for b in only:
        info[b] = convert(raw, b)
        print(b, "min %.1f max %.1f ocean %s" % info[b], flush=True)
    write_cfg(info)
