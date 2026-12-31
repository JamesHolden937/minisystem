#!/usr/bin/env python3
"""Where to look at sunlit rock: find.py LAT LON [KM] -> camera places for VIEWS in try.py (lat, lon, height, heading, pitch), for the morning sun in the east. Best walls within KM of the point: a clear view from 60, 300, 1200 and 6000 m off."""
import os, subprocess, sys
import numpy as np
ROOT = os.path.realpath(os.path.dirname(os.path.realpath(__file__)) + "/../../.."); T = ROOT + "/logs/kerbinGame"; R = 1.5e6
def heights(X, Y, la, lo):
    la, lo = np.radians(la), np.radians(lo); up = np.array([np.cos(la) * np.cos(lo), np.sin(la), np.cos(la) * np.sin(lo)]); east = np.array([-np.sin(lo), 0, np.cos(lo)]); north = np.array([-np.sin(la) * np.cos(lo), np.cos(la), -np.sin(la) * np.sin(lo)])
    d = up * R + X[..., None] * east + Y[..., None] * north; d /= np.linalg.norm(d, axis=-1, keepdims=True); f = f"{T}/find{os.getpid()}"; d.reshape(-1, 3).tofile(f + ".in"); n = X.size
    subprocess.run([f"{T}/kerbinTool", f"{ROOT}/GameData/MiniSystem/PluginData/Kerbin/ground.bin", "points", f + ".in", f + ".out"], check=True, stdout=subprocess.DEVNULL); b = np.fromfile(f + ".out", "u1"); os.remove(f + ".in"); os.remove(f + ".out")
    return np.maximum(np.frombuffer(b[:8 * n], "f8"), 0).reshape(X.shape), np.frombuffer(b[8 * n:24 * n], "f4").reshape(X.shape + (4,))
if __name__ == "__main__":
    la, lo, km = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]) if len(sys.argv) > 3 else 20; S = 50.; s = np.arange(-km * 1000, km * 1000 + 1, S); X, Y = np.meshgrid(s, s); H, C = heights(X, Y, la, lo); gy, gx = np.gradient(H, S); slope = np.hypot(gx, gy); n = len(s)
    c = C[..., :3]; grey = (c.max(-1) - c.min(-1)) / np.maximum(c.max(-1), .01) < .3; az = np.arctan2(-gx, -gy); lit = np.cos(az - np.pi / 2)          # which way the wall looks
    print("heights", H.min().round(), H.max().round(), "slope max", slope.max().round(2), "steep and grey", ((slope > .9) & grey).mean().round(4)); geo = lambda x, y: (la + np.degrees(y / R), lo + np.degrees(x / R) / np.cos(np.radians(la)))
    at = lambda x, y: H[np.clip(np.rint((y - s[0]) / S).astype(int), 0, n - 1), np.clip(np.rint((x - s[0]) / S).astype(int), 0, n - 1)]
    def box(a, k, f):          # f over k x k points round each
        for x in 0, 1: a = f(np.lib.stride_tricks.sliding_window_view(np.pad(a, [(k // 2, k // 2) if y == x else (0, 0) for y in (0, 1)], "edge"), k, x), -1)
        return a
    for D, relief in (60, 400), (300, 700), (1200, 1500), (6000, 6000):
        k = int(relief / S) | 1; drop = box(H, k, np.max) - box(H, k, np.min); score = box(((slope > .8) & (lit > .5)).astype("f4"), max(3, k // 2) | 1, np.mean) * drop / relief * (slope > .6) * (lit > .5); score[[0, -1]] = score[:, [0, -1]] = 0; out = 0
        for i in np.argsort(-score, axis=None)[:4000]:
            j, l = divmod(i, n)
            if score[j, l] <= 0: continue
            x, y, h = s[l], s[j], H[j, l]; a = az[j, l] - .5; cx, cy = x + D * np.sin(a), y + D * np.cos(a)
            if max(abs(cx), abs(cy)) > km * 1000 - 100: continue
            ch = at(cx, cy); up = max(1.7, min(.12 * D, 400)); t = np.linspace(.03, .93, 60); ray = ch + up + (h + 5 - ch - up) * t
            if (at(cx + (x - cx) * t, cy + (y - cy) * t) > ray + 2).any(): continue
            p = geo(cx, cy); g = geo(x, y); print(f"{D} m off: ({p[0]:.5f}, {p[1]:.5f}, {up:.0f}, {np.degrees(a + np.pi) % 360:.0f}, {-np.degrees(np.arctan2(h - ch - up, D)):.0f}, 55)  ground {ch:.0f}, wall at {h:.0f} m, slope {np.degrees(np.arctan(slope[j, l])):.0f}, relief {drop[j, l]:.0f}, wall {g[0]:.4f} {g[1]:.4f}"); out += 1
            score[max(0, j - 2 * k):j + 2 * k, max(0, l - 2 * k):l + 2 * k] = 0
            if out == 3: break
