#!/usr/bin/env python3
"""The real stock look of a body, offline: its colour and height maps out of Parallax's stock planet bundle (read only).

  .venv/bin/python tools/stockMaps.py Body [Body ..]   -> logs/stockMaps/<Body>/map.npz (height, color; row 0 = north)
Then e.g. `.venv/bin/python tools/renderBody.py Mun logs/stockMaps/Mun/map.npz sides`. Heights are times 2.5, as this system's bodies are, so
slopes stay stock. The bundle is UnityFS with LZ4 blocks; the pictures sit uncompressed inside their Texture2D objects.
"""
import ctypes
import io
import lzma
import os
import re
import struct
import sys

import numpy as np
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HOME = os.path.expanduser("~/KSP-Retooled/GameData/Parallax_StockPlanetTextures")
P = f"{HOME}/parallax-stock-planet-textures.unity3d"
SIZE = 2.5
want = sys.argv[1:]
if not want:
    sys.exit(__doc__)
found = {}
L = ctypes.CDLL("liblz4.so.1")
def lz4(b, n):
    o = ctypes.create_string_buffer(n); r = L.LZ4_decompress_safe(b, o, len(b), n)
    assert r == n, r
    return o.raw
def un(b, n, k):
    if k == 0: return b
    if k == 1:
        p = b[0]; f = [{"id": lzma.FILTER_LZMA1, "dict_size": struct.unpack("<I", b[1:5])[0], "lc": p % 9, "lp": p // 9 % 5, "pb": p // 45}]
        return lzma.LZMADecompressor(lzma.FORMAT_RAW, filters=f).decompress(b[5:], n)
    return lz4(b, n)
f = open(P, "rb")
def cstr():
    s = b""
    while (c := f.read(1)) != b"\0": s += c
    return s.decode()
sig = cstr(); ver, = struct.unpack(">I", f.read(4)); a, b = cstr(), cstr()
size, ci, ui, fl = struct.unpack(">QIII", f.read(20))
if ver >= 7: f.seek((f.tell() + 15) & ~15)
if fl & 0x80:
    here = f.tell(); f.seek(-ci, 2); info = f.read(ci); f.seek(here)
else: info = f.read(ci)
info = un(info, ui, fl & 63)
if fl & 0x200: f.seek((f.tell() + 15) & ~15)
p = 16; n, = struct.unpack_from(">I", info, p); p += 4
blocks = []; u = 0; c = f.tell()
for _ in range(n):
    us, cs, bf = struct.unpack_from(">IIH", info, p); p += 10
    blocks.append((u, us, c, cs, bf & 63)); u += us; c += cs
n, = struct.unpack_from(">I", info, p); p += 4; nodes = {}
for _ in range(n):
    o, s, nf = struct.unpack_from(">QQI", info, p); p += 20; e = info.index(b"\0", p); nodes[info[p:e].decode()] = (o, s); p = e + 1
def get(o, s):
    out = []
    for uo, us, co, cs, k in blocks:
        if uo + us <= o or uo >= o + s: continue
        f.seek(co); d = un(f.read(cs), us, k); out.append(d[max(0, o - uo):o + s - uo])
    return b"".join(out)
main = next(k for k in nodes if not k.endswith((".resS", ".resource")))
D = get(*nodes[main])
v = struct.unpack_from(">I", D, 8)[0]
if v >= 22: ms, fs, do = struct.unpack_from(">IQQ", D, 20); p = 48
else: ms, fs, v2, do = struct.unpack_from(">IIII", D, 0); p = 20
big = D[16]; E = ">" if big else "<"
e = D.index(b"\0", p); p = e + 1
plat, tree, nt = struct.unpack_from(E + "iBi", D, p); p += 9; types = []
for _ in range(nt):
    cid, st, si = struct.unpack_from(E + "iBh", D, p); p += 7
    if cid == 114: p += 16
    p += 16
    if tree:
        nn, sl = struct.unpack_from(E + "ii", D, p); p += 8 + nn * (32 if v >= 19 else 24) + sl
        if v >= 21: k, = struct.unpack_from(E + "i", D, p); p += 4 + 4 * k
    types.append(cid)
no, = struct.unpack_from(E + "i", D, p); p += 4
for _ in range(no):
    p = (p + 3) & ~3
    pid, = struct.unpack_from(E + "q", D, p); p += 8
    if v >= 22: st, = struct.unpack_from(E + "q", D, p); p += 8
    else: st, = struct.unpack_from(E + "I", D, p); p += 4
    sz, ti = struct.unpack_from(E + "Ii", D, p); p += 8
    if types[ti] != 28: continue
    o = D[do + st:do + st + sz]; ln, = struct.unpack_from(E + "I", o, 0); name = o[4:4 + ln].decode()
    q = (4 + ln + 3) & ~3
    m = re.fullmatch(r"(\w+?)_PluginData_\1_(Color|Height)\.dds", name)
    if m and m[1] in want:
        found[m.groups()] = o, *struct.unpack_from(E + "12i", o, q)[2:6]


def picture(o, w, h, size, kind):
    a = len(o) - 12 - ((size + 3) & ~3)          # the data, then an empty stream reference of 12 bytes
    assert struct.unpack_from("<I", o, a - 4)[0] == size
    if kind in (10, 12):
        code, n = (b"DXT1", w * h // 2) if kind == 10 else (b"DXT5", w * h)
        dds = struct.pack("<4s7I44x", b"DDS ", 124, 0x1007, h, w, n, 0, 1) + struct.pack("<2I4s5I", 32, 4, code, 0, 0, 0, 0, 0) + struct.pack("<5I", 0x1000, 0, 0, 0, 0)
        return np.asarray(Image.open(io.BytesIO(dds + o[a:a + n])).convert("RGB"))[::-1]
    t = {63: np.uint8, 9: np.uint16}[kind]
    return np.frombuffer(o, t, w * h, a).reshape(h, w)[::-1].astype(np.float32) / np.iinfo(t).max


cfg = open(f"{HOME}/_Configs/ParallaxScaled.cfg").read()
for b in want:
    if (b, "Color") not in found or (b, "Height") not in found:
        print(b, "is not in the bundle")
        continue
    block = cfg.split(f"@Body[{b}]")[1]
    lo, hi = (float(re.search(rf"{k}TerrainAltitude = (\S+)", block)[1]) for k in ("min", "max"))
    c, z = picture(*found[b, "Color"]), picture(*found[b, "Height"])
    os.makedirs(f"{ROOT}/logs/stockMaps/{b}", exist_ok=True)
    np.savez(f"{ROOT}/logs/stockMaps/{b}/map.npz", height=(lo + z * (hi - lo)) * SIZE, color=c)
    f = c.reshape(-1, 3).astype(np.float32)
    print(f"{b}: {c.shape[1]}x{c.shape[0]}, stock heights {lo:.0f} .. {hi:.0f} m, mean colour {f.mean(0).round()}, saturation {((f.max(1) - f.min(1)) / f.max(1).clip(1)).mean():.1%}")
