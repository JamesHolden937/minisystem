#!/usr/bin/env python3
"""Meshes of Parallax's trees as plain binary for Unity (Lab.cs): mu.py -> logs/kerbinGame/trees/NAME.mesh (int vertices, int indices, then per vertex position, normal, uv, tangent; then the indices)"""
import os, struct
import numpy as np
SRC = os.path.expanduser("~/KSP-Retooled/GameData/Parallax_StockScatterTextures/Models/Kerbin"); OUT = os.path.realpath(f"{os.path.dirname(os.path.abspath(__file__))}/../../../../../logs/kerbinGame/trees")
NAMES = "oakTrunkLOD0 oakTrunkLOD1 oakTrunkLOD2 oakLeavesLOD1 oakLeavesLOD2 pinetrunk0 pinetrunk1 pine2 pine2Top pineleaves1".split()


class Mu:
    def __init__(self, b): self.b, self.i, self.out = b, 0, []
    def get(self, f): v = struct.unpack_from("<" + f, self.b, self.i); self.i += struct.calcsize("<" + f); return v if len(v) > 1 else v[0]
    def text(self):
        n = s = 0
        while True:
            c = self.get("B"); n |= (c & 127) << s; s += 7
            if c < 128: break
        self.i += n; return self.b[self.i - n:self.i].decode()
    def arr(self, n, k, t="<f4"): a = np.frombuffer(self.b, t, n * k, self.i).reshape(n, k); self.i += n * k * 4; return a
    def mesh(self):
        assert self.get("i") == 13; n, sub = self.get("ii"); m = {}
        while (e := self.get("i")) != 22:
            if e == 14: m["p"] = self.arr(n, 3)
            elif e == 15: m["t"] = self.arr(n, 2)
            elif e == 16: self.arr(n, 2)
            elif e == 17: m["n"] = self.arr(n, 3)
            elif e == 18: m["g"] = self.arr(n, 4)
            elif e == 19: m.setdefault("i", []).append(self.arr(self.get("i"), 1, "<i4").ravel())
            elif e == 30: self.i += 4 * n
            else: raise ValueError(f"mesh block {e}")
        return m
    def obj(self):
        name = self.text(); pos, rot, scale = self.get("3f"), self.get("4f"), self.get("3f")
        while self.i < len(self.b):
            e = self.get("i")
            if e == 0: self.obj()
            elif e == 1: return
            elif e == 7: self.out.append((name, pos, rot, scale, self.mesh()))
            elif e == 8: self.i += 2; self.i += 4 * self.get("i")
            elif e == 24: self.text(); self.get("i")
            else: return                      # materials: the rest is not needed


for n in NAMES:
    mu = Mu(open(f"{SRC}/{n}.mu", "rb").read()); magic, version = mu.get("ii"); assert magic == 76543; mu.text(); mu.obj(); name, pos, rot, scale, m = mu.out[0]; idx = np.concatenate(m["i"])
    if "g" in m: m["g"] = m["g"].copy(); z = np.abs(m["g"][:, :3]).max(1) < 1e-6; m["g"][z, :3] = m["g"][~z, :3].mean(0) if z.any() else 0        # a corner of pine2 has none: harmless in the game, which normalizes per pixel
    with open(f"{OUT}/{n}.mesh", "wb") as f: f.write(struct.pack("<ii", len(m["p"]), len(idx))); f.write(np.concatenate([m["p"], m["n"], m["t"], m.get("g", np.tile([1, 0, 0, 1], (len(m["p"]), 1)))], 1).astype("<f4").tobytes()); f.write(idx.astype("<i4").tobytes())
    print(f"{n:14} {len(mu.out)} mesh, {len(m['p']):5} vertices {len(idx) // 3:5} triangles, box {m['p'].min(0).round(2)} .. {m['p'].max(0).round(2)}, node scale {np.round(scale, 2)} rotation {np.round(rot, 2)}, tangents {"w " + str(np.unique(m["g"][:, 3])) if "g" in m else "none"}")
