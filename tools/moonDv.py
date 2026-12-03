"""Dv from 80 km Kerbin orbit to low orbit (10 km) at the Mun / Minmus if their SMA is scaled by h.
Coplanar Hohmann + patched-conic capture; Minmus's 6 deg inclination ignored.  Moon SOI scales with h.
Usage: python3 tools/moonDv.py [h ...]"""
import json, os, sys
from math import sqrt
B = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'data', 'bodies.json')))
K = B['Kerbin']; mu = K['GM']; r1 = K['radius'] + 80e3
def dv(m, h):
    r2 = m['sma'] * h; at = (r1 + r2) / 2
    ej = sqrt(mu*(2/r1 - 1/at)) - sqrt(mu/r1)
    vinf = sqrt(mu/r2) - sqrt(mu*(2/r2 - 1/at)); rl = m['radius'] + 10e3
    cap = sqrt(vinf**2 + 2*m['GM']/rl) - sqrt(m['GM']/rl)
    return ej, cap, sqrt(m['GM']/rl)          # last: low orbit -> surface, roughly, unchanged
hs = [float(x) for x in sys.argv[1:]] or [1, 0.75, 0.5, 0.35]
for n in ('Mun', 'Minmus'):
    m = B[n]; s = sum(dv(m, 1)[:2])
    for h in hs:
        e, c, land = dv(m, h)
        print(f"{n:6} h={h:4.2f} SMA {m['sma']*h/1e6:5.1f} Mm  eject {e:4.0f} + capture {c:4.0f} = {e+c:4.0f} m/s "
              f"({e+c-s:+4.0f}, {(e+c)/s-1:+4.0%})  round trip LKO->surface->LKO ~{2*(e+c+land):4.0f}")
