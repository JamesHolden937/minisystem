#!/usr/bin/env python3
"""The game's own ground round the space center (heights over kRPC), 60 km across, a point every 200 m -> logs/kscGround.npy (row 0 = south).  kspfarm run mini0 --load SAVE/FILE -- ~/krpcLab/.venv/bin/python tools/farm/kscGround.py"""
import os, sys, time, krpc, numpy as np
c = krpc.connect(name="ksc", address="127.0.0.1", port=int(os.environ.get("KSPFARM_RPC_PORT") or 50200)); b = c.space_center.bodies["Kerbin"]
N, STEP, K = 300, 200., 180 / np.pi / b.equatorial_radius
s = (np.arange(N) - N / 2 + .5) * STEP; t = time.time()
h = np.array([[b.surface_height(-.0972 + y * K, -74.5577 + x * K) for x in s] for y in s], np.float32); print(f"{h.size} heights in {time.time() - t:.0f} s", flush=True)
os.makedirs("logs", exist_ok=True); np.save("logs/kscGround.npy", h)

gy, gx = np.gradient(np.maximum(h, 0), STEP); flat = np.hypot(gx, gy) < .002; m = N // 2; print("height at the middle", h[m, m], " level ground within 10 km:", f"{(flat & (h > 0))[m - 50:m + 50, m - 50:m + 50].mean():.0%}")
