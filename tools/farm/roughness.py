"""Kerbin terrain statistics over kRPC (analytic surface_height, no loading): height percentiles and the refined peak, and for random points above
MINH the mean |dh|/d at several lags d (metres) = jaggedness.  Same script on a stock and a patched instance, compare the numbers.
Usage: roughness.py PORT [MINH] [N]"""
import sys, krpc, numpy as np, time
rp = int(sys.argv[1]); MINH = float(sys.argv[2]) if len(sys.argv) > 2 else 1000.0; N = int(sys.argv[3]) if len(sys.argv) > 3 else 1500
b = krpc.connect(name='rough', address='127.0.0.1', port=rp).space_center.bodies['Kerbin']; h = b.surface_height; R = b.equatorial_radius
rng = np.random.default_rng(7); t = time.time()
lats = np.arange(-89.5, 90, 0.5); lons = np.arange(-180, 180, 0.5)
H = np.array([[h(la, lo) for lo in lons] for la in lats]); land = H > 0; w = np.cos(np.radians(lats))[:, None] * np.ones_like(H)
print(f"R {R:.0f}  grid {H.size} in {time.time()-t:.0f}s  land {np.average(land, weights=w):.3f}")
hl = H[land]; wl = w[land]; o = np.argsort(hl); cw = np.cumsum(wl[o]) / wl.sum()
for q in (0.5, 0.9, 0.99, 0.999): print(f"  land height p{q*100:g}: {hl[o][np.searchsorted(cw, q)]:.0f} m")
print(f"  coarse max {H.max():.0f} m; land above 3000 m: {np.average(H > 3000, weights=w)*100:.2f} %, above 5000 m: {np.average(H > 5000, weights=w)*100:.3f} %")
best = []
for k in np.argsort(H, axis=None)[::-1][:300]:
    i, j = np.unravel_index(k, H.shape)
    if any(abs(lats[i]-a) < 3 and abs(((lons[j]-c)+180) % 360-180) < 3 for a, c, _ in best): continue
    bh, bla, blo, st = H[i, j], lats[i], lons[j], 0.25
    for _ in range(8):
        g = [(bla+dy*st, blo+dx*st) for dy in range(-4, 5) for dx in range(-4, 5)]; v = [h(a, c) for a, c in g]; m = int(np.argmax(v))
        if v[m] > bh: bh, (bla, blo) = v[m], g[m]
        st /= 2.5
    best.append((bla, blo, bh))
    if len(best) >= 6: break
print('  peaks:', '; '.join(f"{p:.0f} m ({a:.1f},{c:.1f})" for a, c, p in sorted(best, key=lambda x: -x[2])))
pts = []
while len(pts) < N:
    la = np.degrees(np.arcsin(rng.uniform(-1, 1))); lo = rng.uniform(-180, 180)
    if h(la, lo) > MINH: pts.append((la, lo))
for d in (100, 300, 1000, 3000, 10000):
    s = []; 
    for la, lo in pts:
        a = rng.uniform(0, 2*np.pi); dla = np.degrees(d*np.cos(a)/R); dlo = np.degrees(d*np.sin(a)/R/np.cos(np.radians(la)))
        s.append(abs(h(la+dla, lo+dlo) - h(la, lo)) / d)
    s = np.array(s); print(f"  lag {d:6d} m: mean slope {s.mean():.3f}  p90 {np.percentile(s, 90):.3f}  frac>0.5: {np.mean(s > 0.5):.3f}")
