"""Terrain relief and slope per body over kRPC (analytic surface_height): max/min, p1/p99, and mean |dh|/d at lags 300 m and 3 km, on a lat/lon grid.
Usage: bodyRelief.py PORT [step_deg] [Body ...]"""
import sys, krpc, numpy as np
rp = int(sys.argv[1]); st = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
c = krpc.connect(name='relief', address='127.0.0.1', port=rp); B = c.space_center.bodies
names = sys.argv[3:] or ['Moho', 'Eve', 'Gilly', 'Mun', 'Minmus', 'Duna', 'Ike', 'Dres', 'Laythe', 'Vall', 'Tylo', 'Bop', 'Pol', 'Eeloo']
for n in names:
    b = B[n]; h = b.surface_height; R = b.equatorial_radius
    lats = np.arange(-89, 90, st); lons = np.arange(-180, 180, st); w = np.cos(np.radians(lats))[:, None]
    H = np.array([[h(la, lo) for lo in lons] for la in lats]); rng = np.random.default_rng(3)
    out = []
    for d in (300, 3000):
        s = []
        for _ in range(400):
            la = np.degrees(np.arcsin(rng.uniform(-1, 1))); lo = rng.uniform(-180, 180); a = rng.uniform(0, 6.283)
            s.append(abs(h(la + np.degrees(d*np.cos(a)/R), lo + np.degrees(d*np.sin(a)/R/np.cos(np.radians(la)))) - h(la, lo)) / d)
        out.append(np.mean(s))
    print(f"{n:8s} R {R/1000:7.0f} km  h min {H.min():8.0f} max {H.max():8.0f}  p1 {np.percentile(H,1):8.0f} p99 {np.percentile(H,99):8.0f}  slope300 {out[0]:.3f} slope3k {out[1]:.3f}", flush=True)
