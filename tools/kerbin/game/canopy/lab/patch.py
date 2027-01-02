#!/usr/bin/env python3
"""A piece of our Kerbin for Lab.cs: patch.py NAME LAT LON -> logs/kerbinGame/trees/NAME.patch: int n, float spacing, then n x n x (height with the planet's curve, rgba, 12 plant values), rows from south"""
import os, struct, subprocess, sys
import numpy as np
ROOT = os.path.realpath(f"{os.path.dirname(os.path.abspath(__file__))}/../../../../.."); T = f"{ROOT}/logs/kerbinGame"; R, N = 1.5e6, 14 * 32 + 1; STEP = 2 * np.pi * R / 4 / 2 ** 12 / 14
name, la, lo = sys.argv[1], *(np.radians(float(v)) for v in sys.argv[2:4]); up = np.array([np.cos(la) * np.cos(lo), np.sin(la), np.cos(la) * np.sin(lo)]); east = np.array([-np.sin(lo), 0, np.cos(lo)]); north = np.array([-np.sin(la) * np.cos(lo), np.cos(la), -np.sin(la) * np.sin(lo)])
s = (np.arange(N) - N // 2) * STEP; X, Y = np.meshgrid(s, s); d = up * R + X[..., None] * east + Y[..., None] * north; d /= np.linalg.norm(d, axis=-1, keepdims=True); d.reshape(-1, 3).tofile(f"{T}/trees/p.in")
subprocess.run([f"{T}/kerbinTool", f"{ROOT}/GameData/MiniSystem/PluginData/Kerbin/ground.bin", "points", f"{T}/trees/p.in", f"{T}/trees/p.out"], check=True); n = N * N; b = np.fromfile(f"{T}/trees/p.out", "u1")
h = np.maximum(np.frombuffer(b[:8 * n], "f8"), 0) - (X ** 2 + Y ** 2).ravel() / 2 / R; v = np.concatenate([h[:, None].astype("f4"), np.frombuffer(b[8 * n:24 * n], "f4").reshape(n, 4), np.frombuffer(b[24 * n:], "f4").reshape(n, -1)[:, :12]], 1)
open(f"{T}/trees/{name}.patch", "wb").write(struct.pack("<if", N, STEP) + v.tobytes()); os.remove(f"{T}/trees/p.in"); os.remove(f"{T}/trees/p.out"); m = v[:, 5:]; print(name, "oak", (m[:, 0] > .5).mean().round(2), "pine", (m[:, 1] > .5).mean().round(2), "wood colour on the map", v[m[:, 10] > .3][:, 11:14].mean(0).round(3))
