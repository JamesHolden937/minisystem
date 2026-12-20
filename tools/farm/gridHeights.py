"""Samples Kerbin's terrain height over a lat/lon grid through kRPC (analytic PQS, no loading) and picks test spots.
Usage: gridHeights.py [port] [step_deg]  -> test/shots/grid.npy and the picks"""
import sys, krpc, numpy as np, time
rp = int(sys.argv[1]) if len(sys.argv) > 1 else 50210; st = float(sys.argv[2]) if len(sys.argv) > 2 else 2.0
c = krpc.connect(name='grid', address='127.0.0.1', port=rp); b = c.space_center.bodies['Kerbin']
lats = np.arange(-88, 88.1, st); lons = np.arange(-180, 180, st); t = time.time()
H = np.array([[b.surface_height(la, lo) for lo in lons] for la in lats]); print('samples', H.size, 'in', round(time.time() - t), 's')
np.save('/home/holden/minisystem/test/shots/grid.npy', H)
R = b.equatorial_radius; dy, dx = np.gradient(H, st * np.pi / 180 * R, st * np.pi / 180 * R)
sl = np.hypot(dy, dx); land = H > 0
print('land frac', land.mean(), 'max', H.max(), 'min', H.min(), 'mean land slope', sl[land].mean())
def at(m, name, n=1):
    ys, xs = np.nonzero(m)
    for j in np.random.default_rng(2).permutation(len(ys))[:n]: print(f"{name}: lat {lats[ys[j]]:.1f} lon {lons[xs[j]]:.1f} h {H[ys[j], xs[j]]:.0f} slope {sl[ys[j], xs[j]]:.3f}")
i = np.unravel_index(np.argmax(H), H.shape); print(f"peak: lat {lats[i[0]]} lon {lons[i[1]]} h {H[i]:.0f}")
i = np.unravel_index(np.argmax(np.where(land, sl, 0)), H.shape); print(f"steepest: lat {lats[i[0]]} lon {lons[i[1]]} h {H[i]:.0f} slope {sl[i]:.3f}")
at(land & (H > 2500), 'high', 2); at(land & (H > 800) & (H < 2500) & (sl > 0.08), 'mountain', 2)
at(land & (H > 300) & (H < 1200) & (sl < 0.01), 'plateau'); at(land & (H > 20) & (H < 200) & (sl < 0.01), 'lowland'); at(land & (H > 100) & (H < 800) & (sl > 0.03) & (sl < 0.08), 'hills', 2)
