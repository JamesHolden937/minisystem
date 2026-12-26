#!/usr/bin/env python3
"""The game's ground (kerbinMap.h) beside the offline viewer's (../view.py), straight down, same light: heights must agree, colours and woods must look alike. Region round the space center; region.py must have run.
  .venv/bin/python tools/kerbin/game/compare.py [name=x,y,half_km ..]   -> logs/kerbinGame/compare.png and numbers"""
import os, subprocess, sys
import cupy as cp, numpy as np
from PIL import Image
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import export, region, view
export.tool(); W = view.World(); LAT, LON = np.radians(W.at[3]), np.radians(W.at[4]); N = 1000
PLACES = [a.split("=")[1] for a in sys.argv[1:]] or ["-130,10,290", "0,0,15", "-118,-20,20", "-95,-95,20"]; PLACES = [tuple(map(float, p.split(","))) for p in PLACES]


def ours(cx, cy, half, far):
    s = (np.arange(N) + .5) / N * 2 - 1; x, y = np.meshgrid((cx + s * half) * 1e3, (cy + s * half) * 1e3); q = np.hypot(x, y) / 1.5e6; k = np.where(q > 1e-9, np.sin(q) / np.maximum(q, 1e-12), 1) / 1.5e6
    la = np.arcsin(np.cos(q) * np.sin(LAT) + y * k * np.cos(LAT)); lo = LON + np.arctan2(x * k, np.cos(q) * np.cos(LAT) - y * k * np.sin(LAT)); t = f"{export.TMP}/pts{os.getpid()}"
    np.stack([np.cos(la) * np.cos(lo), np.sin(la), np.cos(la) * np.sin(lo)], -1).tofile(t); subprocess.run([export.EXE, export.RAW, "points", t, t + "o", str(far)], check=True)
    a = np.fromfile(t + "o", np.uint8); os.remove(t); os.remove(t + "o"); n = N * N; return a[:8 * n].view("f8").reshape(N, N), a[8 * n:24 * n].view("f4").reshape(N, N, 4), a[24 * n:].view("f4").reshape(N, N, -1)


if __name__ == "__main__":
    sheet = Image.new("RGB", (len(PLACES) * 800, 1600))
    for i, (cx, cy, half) in enumerate(PLACES):
        h, c, p = ours(cx, cy, half, 1); dx = 2e3 * half / N; ref = cp.asnumpy(W.patch((cx - half) * 1e3, (cy - half) * 1e3, N, dx, "cmp")); d = h - ref; land = (h > 0) & (ref > 0)
        print(f"{cx:g},{cy:g} +-{half:g} km: height differs by {np.sqrt((d[land] ** 2).mean()):.1f} m rms, {np.abs(d[land]).max():.0f} m at most (relief {h[land].std():.0f} m); sea {np.mean(h <= 0):.3f} / {np.mean(ref <= 0):.3f}; closed wood {np.mean(p[..., 5][land] > .5):.3f} of the land")
        lin = np.where(c < .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)[..., :3]; gy, gx = np.gradient(np.maximum(h, 0), dx); ex = 2.2; n = np.stack([-gx * ex, -gy * ex, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True); s = view.bearing(315, 42)
        x = lin * (np.array([1.95, 1.78, 1.48]) * np.maximum(n @ s, 0)[..., None] + np.array([.32, .42, .51])) * .74; x[h <= 0] = np.array([.01, .10, .14]); x = np.clip(x * (2.51 * x + .03) / (x * (2.43 * x + .59) + .14), 0, 1) ** (1 / 2.2)
        sheet.paste(Image.fromarray(W.top(cx, cy, half, 800)), (800 * i, 0)); sheet.paste(Image.fromarray((x[::-1] * 255).astype(np.uint8)).resize((800, 800)), (800 * i, 800))
    sheet.save(f"{export.TMP}/compare.png")
