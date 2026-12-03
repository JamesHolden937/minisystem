"""Constraints and transfer dv for a shrunk Kerbol system, from data/bodies.json (tools/dumpBodies.py).
Usage: python3 tools/minisystem.py [f,g ...]
  f = scale on every planet's semi-major axis; g = scale on Kerbol's GM.  Moons untouched.
Scaling: planet SOI = a*(m/(g*M))^0.4 -> x f*g^-0.4.  Heliocentric speeds -> x sqrt(g/f).
Constraints:
  moons:   every moon's apoapsis + its SOI <= its planet's SOI    ->  f*g^-0.4 >= worst moon ratio
  spacing: adjacent planets' SMA gap >= 10 * mean of their two SOIs -> g^0.4 * stock ratio >= 10
           (independent of f: gap and SOI both scale with f)
Transfers: coplanar circular Hohmann, 80 km LKO -> low orbit (atmosphere top + 10 km, airless 20 km)."""
import json, sys, os
from math import sqrt
B = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'data', 'bodies.json')))
SUN = B['Sun']['GM']; SPACING = 10
planets = sorted((b for b in B.values() if b['parent'] == 'Sun'), key=lambda b: b['sma'])
moons = [b for b in B.values() if b['parent'] not in (None, 'Sun')]

moon = max((m['apo'] + m['soi']) / B[m['parent']]['soi'] for m in moons)
print("stock spacing, SMA gap / mean SOI:")
gaps = []
for p, q in zip(planets, planets[1:]):
    r = (q['sma'] - p['sma']) / ((p['soi'] + q['soi']) / 2); gaps.append(r)
    print(f"  {p['name']:6}-{q['name']:6} {r:7.1f}")
gmin = (SPACING / min(gaps)) ** 2.5
fmin = moon * gmin ** 0.4
print(f"moon limit: f >= {moon:.4f} * g^0.4;  spacing limit: g >= {gmin:.4f}")
print(f"closest system: g = {gmin:.4f}, f = {fmin:.4f}: speeds x{sqrt(gmin/fmin):.3f}, "
      f"year x{fmin**1.5/sqrt(gmin):.3f}, sunlight x{fmin**-2:.2f} (if luminosity is not renormalised)\n")

def low(b): return b['radius'] + (b['atmosphere'] + 10e3 if b['atmosphere'] else 20e3)
def burn(gm, r, vinf): return sqrt(vinf**2 + 2*gm/r) - sqrt(gm/r)
def dv(f, g, t, k=B['Kerbin']):
    mu = SUN * g; r1, r2 = k['sma']*f, t['sma']*f; at = (r1 + r2) / 2
    v1 = abs(sqrt(mu*(2/r1 - 1/at)) - sqrt(mu/r1)); v2 = abs(sqrt(mu/r2) - sqrt(mu*(2/r2 - 1/at)))
    return burn(k['GM'], 680e3, v1) + burn(t['GM'], low(t), v2)
cases = [tuple(map(float, a.split(','))) for a in sys.argv[1:]] or \
        [(moon, 1), (1, 0.5), (1, gmin), (fmin, gmin), (gmin**0 * fmin, fmin)]
for f, g in cases:
    ok = f * g**-0.4 >= moon - 1e-9 and g >= gmin - 1e-9
    print(f"f={f:.3f} g={g:.3f} {'ok ' if ok else 'BAD'}", end='')
    for t in planets:
        if t['name'] != 'Kerbin':
            s = dv(1, 1, t); d = dv(f, g, t); print(f" | {t['name']} {d:4.0f} ({d/s-1:+4.0%})", end='')
    print()

# --- SOI collisions: minimum orbit-orbit distance (MOID) vs sum of SOIs, every planet pair.
# MOID scales with f, SOIs with f*g^-0.4, so SOIs can touch iff MOID0/(SOI1+SOI2)_0 < g^-0.4 (f-free).
from math import cos, sin, radians
import itertools
def pos(b, E):
    a, e = b['sma'], b['ecc']; x, y = a*(cos(E) - e), a*sqrt(1 - e*e)*sin(E)
    w, O, i = radians(b['argpe_deg']), radians(b['lan_deg']), radians(b['inc_deg'])
    cw, sw, cO, sO, ci, si = cos(w), sin(w), cos(O), sin(O), cos(i), sin(i)
    return ((cO*cw - sO*sw*ci)*x + (-cO*sw - sO*cw*ci)*y,
            (sO*cw + cO*sw*ci)*x + (-sO*sw + cO*cw*ci)*y, (sw*si)*x + (cw*si)*y)
def moid(p, q, n=720):
    from math import pi, dist
    best = (float('inf'), 0, 0)
    P = [pos(p, 2*pi*k/n) for k in range(n)]; Q = [pos(q, 2*pi*k/n) for k in range(n)]
    for a, pa in enumerate(P):
        for b, qb in enumerate(Q):
            d = dist(pa, qb)
            if d < best[0]: best = (d, a, b)
    d, a, b = best; Ea, Eb, h = 2*pi*a/n, 2*pi*b/n, 2*pi/n          # local refine
    for _ in range(60):
        for da, db in ((h,0),(-h,0),(0,h),(0,-h)):
            dd = dist(pos(p, Ea+da), pos(q, Eb+db))
            if dd < d: d, Ea, Eb = dd, Ea+da, Eb+db; break
        else: h /= 2
    return d
if os.environ.get('MOID', '1') == '1':
    print("\nSOI collision check, every planet pair (stock): MOID / (SOI1+SOI2); touch when < g^-0.4")
    rows = []
    for p, q in itertools.combinations(planets, 2):
        m = moid(p, q); rows.append((m / (p['soi'] + q['soi']), p['name'], q['name'], m))
    for r, a, b, m in sorted(rows)[:6]:
        print(f"  {a:6}-{b:6} MOID {m/1e9:6.2f} Gm  ratio {r:7.2f}  -> touch below g = {r**-2.5:.2e}")
