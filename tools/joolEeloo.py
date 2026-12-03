"""Jool-Eeloo closest approach in time (on-rails Kepler from the game's elements in data/bodies.json).
With f = g every period scales by the same factor, so the timing geometry is stock; distances scale by f
and SOIs by f*g^-0.4.  Usage: python3 tools/joolEeloo.py [f g]"""
import json, os, sys
import numpy as np
B = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'data', 'bodies.json')))
J, E = B['Jool'], B['Eeloo']
f, g = (float(sys.argv[1]), float(sys.argv[2])) if len(sys.argv) > 2 else (0.5, 0.5)
mu = B['Sun']['GM']
def xyz(b, t):
    n = np.sqrt(mu / b['sma']**3); M = b['mean_anomaly_epoch'] + n * (t - b['epoch']); e = b['ecc']
    Ea = M.copy()
    for _ in range(30): Ea = Ea - (Ea - e*np.sin(Ea) - M) / (1 - e*np.cos(Ea))
    x, y = b['sma']*(np.cos(Ea) - e), b['sma']*np.sqrt(1 - e*e)*np.sin(Ea)
    w, O, i = (np.radians(b[k]) for k in ('argpe_deg', 'lan_deg', 'inc_deg'))
    cw, sw, cO, sO, ci, si = np.cos(w), np.sin(w), np.cos(O), np.sin(O), np.cos(i), np.sin(i)
    return np.array([(cO*cw - sO*sw*ci)*x + (-cO*sw - sO*cw*ci)*y,
                     (sO*cw + cO*sw*ci)*x + (-sO*sw + cO*cw*ci)*y, sw*si*x + cw*si*y])
PJ, PE = 2*np.pi*np.sqrt(J['sma']**3/mu), 2*np.pi*np.sqrt(E['sma']**3/mu)
print(f"stock periods: Jool {PJ:.0f} s, Eeloo {PE:.0f} s, ratio {PE/PJ:.5f} (3:2 = 1.5)")
years = PE / (2*np.pi*np.sqrt(B['Kerbin']['sma']**3/mu))
step, horizon = 2e4, 1000*PE
best = (np.inf, 0); dmin_by_orbit = []
for t0 in np.arange(0, horizon, 50*PE):
    t = np.arange(t0, t0 + 50*PE, step)
    d = np.linalg.norm(xyz(J, t) - xyz(E, t), axis=0); k = d.argmin()
    dmin_by_orbit.append((t0/PE, d[k]))
    if d[k] < best[0]: best = (d[k], t[k])
soi = (J['soi'] + E['soi']) * f * g**-0.4
print(f"closest stock approach in {horizon/PE:.0f} Eeloo orbits ({horizon/PE*years:.0f} stock Kerbin years): "
      f"{best[0]/1e9:.2f} Gm at t={best[1]/PE:.0f} Eeloo orbits")
print("per 50-orbit block, min distance (Gm):", ' '.join(f"{d/1e9:.1f}" for _, d in dmin_by_orbit))
print(f"f={f} g={g}: closest {best[0]*f/1e6:.0f} Mm vs SOI sum {soi/1e6:.0f} Mm -> "
      f"{'OVERLAP' if best[0]*f < soi else 'clear'} (ratio {best[0]*f/soi:.2f})")
