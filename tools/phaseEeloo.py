"""Scan Eeloo's mean anomaly at epoch for the largest Jool-Eeloo closest approach over 200 orbits.  The 3:2 resonance
makes the geometry repeat, so one scan serves every F (the closest approach in SOI sums scales as F^0.4).
Usage: phaseEeloo.py [steps]"""
import sys, os, json
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import check
B = check.B0; J, E = B['Jool'], B['Eeloo']
soi = lambda F: layout_soi(F)
import layout
S = layout.planet_soi(J, 0.2, 0.2) + layout.planet_soi(E, 0.2, 0.2)
n = int(sys.argv[1]) if len(sys.argv) > 1 else 36
res = []
for k in range(n):
    ma = (E['mean_anomaly_epoch'] + 2*np.pi*k/n) % (2*np.pi)
    d = check.closest_in_time(J, E, B['Sun']['GM']*0.2, 0.2, ma=ma)
    res.append((d/S, ma)); print(f"MA {ma:.3f} (stock{'' if k else ' *'}) closest {d/S:.2f} SOI sums at F=0.2", flush=True)
best = max(res); print("best", best)
