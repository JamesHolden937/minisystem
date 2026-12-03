"""Dv from 80 km Kerbin orbit to a 10 km-ish low orbit at every moon, with that moon's SMA scaled by h.
Kerbin moons: Hohmann from LKO.  Other moons: Hohmann Kerbin->planet (v_inf is stock under f = g),
arrival hyperbola with periapsis at the moon's orbit radius, prograde, then capture at the moon.
Best case: coplanar, moon in the right place, no gravity assists or aerobraking.  Moon SOI scales with h.
Usage: python3 tools/moonDvAll.py [h ...]"""
import json, os, sys
from math import sqrt
B = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'data', 'bodies.json')))
SUN = B['Sun']['GM']; K = B['Kerbin']; rL = K['radius'] + 80e3
def burn(gm, r, v): return sqrt(v*v + 2*gm/r) - sqrt(gm/r)
def low(m): return m['radius'] + (m['atmosphere'] + 10e3 if m['atmosphere'] else 10e3)
def helio(p):
    r1, r2 = K['sma'], p['sma']; at = (r1 + r2) / 2
    return abs(sqrt(SUN*(2/r1-1/at)) - sqrt(SUN/r1)), abs(sqrt(SUN/r2) - sqrt(SUN*(2/r2-1/at)))
def dv(m, h):
    p = B[m['parent']]; mu = p['GM']; r = m['sma'] * h
    if p is K:
        at = (rL + r) / 2
        ej = sqrt(mu*(2/rL-1/at)) - sqrt(mu/rL); vrel = sqrt(mu/r) - sqrt(mu*(2/r-1/at))
    else:
        v1, v2 = helio(p); ej = burn(K['GM'], rL, v1)
        vrel = sqrt(v2*v2 + 2*mu/r) - sqrt(mu/r)
    return ej + burn(m['GM'], low(m), vrel)
hs = [float(x) for x in sys.argv[1:]] or [0.75, 0.5]
print("moon    stock m/s" + "".join(f"   h={h}" for h in hs))
for m in sorted((b for b in B.values() if b['parent'] not in (None, 'Sun')), key=lambda b: (b['parent'], b['sma'])):
    s = dv(m, 1); print(f"{m['name']:7} {s:6.0f}   " + "".join(f"{dv(m,h)-s:+5.0f} ({dv(m,h)/s-1:+4.0%})" for h in hs))
