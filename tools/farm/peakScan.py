"""Highest point on Kerbin: coarse lat/lon grid of surface_height over kRPC, then local refinement around the best candidates.  Usage: peakScan.py [port] [coarse_deg]"""
import sys, krpc, numpy as np, time
rp = int(sys.argv[1]) if len(sys.argv) > 1 else 50210; st = float(sys.argv[2]) if len(sys.argv) > 2 else 1.0
b = krpc.connect(name='peak', address='127.0.0.1', port=rp).space_center.bodies['Kerbin']; h = b.surface_height
lats = np.arange(-89.5, 90, st); lons = np.arange(-180, 180, st); t = time.time()
H = np.array([[h(la, lo) for lo in lons] for la in lats]); print('coarse', H.size, 'samples', round(time.time() - t), 's; max', H.max(), 'land', (H > 0).mean())
flat = np.argsort(H, axis=None)[::-1]; seen = []; best = []
for k in flat[:400]:
    i, j = np.unravel_index(k, H.shape)
    if any(abs(lats[i] - a) < 3 and abs(((lons[j] - c) + 180) % 360 - 180) < 3 for a, c in seen): continue
    seen.append((lats[i], lons[j]))
    la0, lo0 = lats[i], lons[j]; step = st / 2; bh, bla, blo = H[i, j], la0, lo0
    for _ in range(7):     # zoom in on the local max
        g = [(bla + dy * step, blo + dx * step) for dy in range(-4, 5) for dx in range(-4, 5)]
        v = [h(a, c) for a, c in g]; m = int(np.argmax(v))
        if v[m] > bh: bh, bla, blo = v[m], *g[m]
        step /= 2.5
    best.append((bh, bla, blo))
    if len(seen) >= 8: break
for bh, la, lo in sorted(best, reverse=True): print(f"{bh:8.0f} m  lat {la:8.4f}  lon {lo:9.4f}")
