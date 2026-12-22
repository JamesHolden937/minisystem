"""Check every constraint for the factors in tools/config.py against the bodies dump in $BASE (use BASE=data/live/bodies_quarter.json; default: stock data/bodies.json).
Exit 1 if any fails.  run(F, ...) is also used by sweepF.py.
Each row has a `slack`: margin / limit, >= 1 passes; the smaller, the tighter."""
import json, os, sys, itertools
from math import sqrt, pi
sys.path.insert(0, os.path.dirname(__file__))
import config as C
import layout
import numpy as np
B0 = json.load(open(os.environ.get('BASE', os.path.join(os.path.dirname(__file__), '..', 'data', 'bodies.json'))))
SCI = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'data', 'live', 'science.json')))  # thresholds from mini0 (kRPC)

def xyz(b, t, a_scale, mu, ma=None):
    n = np.sqrt(mu / (b['sma']*a_scale)**3); M = (b['mean_anomaly_epoch'] if ma is None else ma) + n * (t - b['epoch']); e = b['ecc']
    E = M.copy()
    for _ in range(30): E = E - (E - e*np.sin(E) - M) / (1 - e*np.cos(E))
    a = b['sma']*a_scale; x, y = a*(np.cos(E) - e), a*np.sqrt(1 - e*e)*np.sin(E)
    w, O, i = (np.radians(b[k]) for k in ('argpe_deg', 'lan_deg', 'inc_deg'))
    cw, sw, cO, sO, ci, si = np.cos(w), np.sin(w), np.cos(O), np.sin(O), np.cos(i), np.sin(i)
    return np.array([(cO*cw - sO*sw*ci)*x + (-cO*sw - sO*cw*ci)*y,
                     (sO*cw + cO*sw*ci)*x + (-sO*sw + cO*cw*ci)*y, sw*si*x + cw*si*y])

def shape(b, E, s):   # position on the orbit at eccentric anomaly E (geometry only)
    M = E - b['ecc']*np.sin(E); n = 1.0
    return xyz(dict(b, mean_anomaly_epoch=0.0, epoch=0.0), M / np.sqrt(B0['Sun']['GM']/(b['sma']*s)**3), s, B0['Sun']['GM'])

def moid(p, q, s1, s2, n=2000):
    E = np.linspace(0, 2*pi, n, endpoint=False)
    A, Bq = shape(p, E, s1), shape(q, E, s2)
    return np.min(np.linalg.norm(A[:, :, None] - Bq[:, None, :], axis=0))

def closest_in_time(p, q, mu, s, orbits=200, step_frac=2e-4, ma=None):
    """p, q: planets.  ma: override of q's mean anomaly at epoch."""
    P = 2*pi*np.sqrt((max(p['sma'], q['sma'])*s)**3 / mu); t = np.arange(0, orbits*P, step_frac*P)
    return np.min(np.linalg.norm(xyz(p, t, s, mu) - xyz(q, t, s, mu, ma), axis=0))

def run(F, G=None, H=None, eeloo_ma='cfg', B=None, quiet=False, deep=True):
    """Return [(group, label, value, limit, slack)].  deep: also the 200-orbit Jool-Eeloo time check."""
    G = F * C.SUN_BOOST if G is None else G; H = C.H if H is None else H; B = B or B0
    eeloo_ma = C.EELOO_MA if eeloo_ma == 'cfg' else eeloo_ma
    SUN = B['Sun']['GM']
    planets = sorted((layout.oriented(b, eeloo_ma if b['name'] == 'Eeloo' else None) for b in B.values() if b['parent'] == 'Sun'), key=lambda b: b['sma'])
    M = layout.moons(B, F, G, H)
    soi = {p['name']: layout.planet_soi(p, F, G) for p in planets}
    soi.update({n: m['soi'] for n, m in M.items()})
    N = layout.near(B, F, G); soi.update({n: m['soi'] for n, m in N.items()})
    rows = []
    def add(group, label, value, limit, upper):   # upper: value must stay <= limit, else >= limit
        slack = limit / value if upper else value / limit
        rows.append((group, label, value, limit, slack))
    for n, m in M.items():
        add('moon reach (apoapsis + moon SOI) / parent SOI', f"{n} in {m['parent']}",
            (m['apo'] + m['soi']) / soi[m['parent']], C.MOON_MARGIN, True)
    for n, m in M.items():
        p = B[m['parent']]; top = p['radius'] + p['atmosphere']; inner = m['peri'] - m['soi']
        add('moon SOI inner edge vs parent surface/atmosphere (needs 1.5x)', f"{n} at {m['parent']}", inner, 1.5*top, False)
    for n, s in soi.items():
        if n in layout.PEAKS:       # Jool has no surface
            add('SOI reaches a body radius above the highest terrain (SOI / (2R + peak), x FLOOR_RELAX)', n, s / layout.soi_floor(B[n]), 1.0, False)
    for p, q in itertools.combinations(planets, 2):
        r = moid(p, q, F, F) / (soi[p['name']] + soi[q['name']])     # orbit-to-orbit distance in SOI sums
        if 2 <= r < 10:
            add('planet orbits apart (MOID in SOI sums; needs 2, else checked in time)', f"{p['name']}-{q['name']}", r, 2.0, False)
        if r < 2 and deep:
            dt = closest_in_time(p, q, SUN*G, F)
            add('planet SOIs in time (resonant orbits cross; needs 1.5)', f"{p['name']}-{q['name']}",
                dt / (soi[p['name']] + soi[q['name']]), 1.5, False)
    for n, s in soi.items():     # science: low space is below the threshold, high space between it and the SOI edge
        add('high space exists: SOI altitude / science threshold', n, (s - B[n]['radius']) / SCI[n]['high'], 1.0, False)
        add('low space exists: science threshold / atmosphere top', n, SCI[n]['high'] / B[n]['atmosphere'], 1.0, False) if B[n]['atmosphere'] else None
    names = list(M)
    for x, y in itertools.combinations(names, 2):
        if M[x]['parent'] != M[y]['parent']: continue
        p, q = B[x], B[y]
        # same-parent moons: unchanged shapes, scaled by H; compare radial gap
        h = M[x]['h']
        gap = max(q['peri'] - p['apo'], p['peri'] - q['apo']) * h
        if gap > 0: add('moon SOI gap, same parent (needs 1.5)', f"{x}-{y}", gap / (soi[x] + soi[y]), 1.5, False)
        else:
            # orbits cross radially (Tylo-Vall resonance): measure in time
            mu = B[M[x]['parent']]['GM']; dt = closest_in_time(p, q, mu, h, orbits=200)
            add('moon SOIs in time (resonant orbits cross)', f"{x}-{y}", dt / (soi[x] + soi[y]), 1.5, False)
    for n, m in N.items():       # near bodies (heliocentric, beside their home planet): clear of every planet's SOI, all year
        nb = dict(name=n, sma=m['sma'] / F, ecc=m['ecc'], argpe_deg=m['argpe'], lan_deg=m['lan'], inc_deg=m['inc'], mean_anomaly_epoch=m['ma'], epoch=0.0)
        home = next(p for p in planets if p['name'] == m['home'])
        t = np.linspace(0, 2*pi*sqrt((home['sma']*F)**3 / (SUN*G)), 4000)
        d = np.linalg.norm(xyz(nb, t, F, SUN*G) - xyz(home, t, F, SUN*G), axis=0)
        add('near body vs its home planet over a year (SOI sums, needs 1.5)', f"{n} - {m['home']}", d.min() / (soi[n] + soi[m['home']]), 1.5, False)
        for q in planets:
            if q['name'] != m['home']:
                add('near body orbit vs other planets (MOID in SOI sums, needs 2)', f"{n} - {q['name']}", moid(nb, q, F, F) / (soi[n] + soi[q['name']]), 2.0, False)
    nbs = {n: dict(name=n, sma=m['sma'] / F, ecc=m['ecc'], argpe_deg=m['argpe'], lan_deg=m['lan'], inc_deg=m['inc'], mean_anomaly_epoch=m['ma'], epoch=0.0) for n, m in N.items()}
    for x, y in itertools.combinations(nbs, 2):
        r = moid(nbs[x], nbs[y], F, F) / (soi[x] + soi[y])
        add('near bodies vs each other (MOID in SOI sums, needs 2)', f"{x} - {y}", r, 2.0, False)
    rs = B['Sun']['radius'] * F * C.SUN_FACTOR      # Kerbol radius (F x SUN_FACTOR)
    add('Moho periapsis in Sun radii (needs 8)', 'Moho', B['Moho']['peri']*F/rs, 8.0, False)
    return rows

if __name__ == '__main__':
    rows = run(C.F)
    print(f"F={C.F} G={C.G} H={C.H} sunRadius x{C.SUN_RADIUS}")
    grp = None; ok = True
    for g, label, v, lim, s in sorted(rows, key=lambda r: (r[0], r[4])):
        if g != grp: print(g + ':'); grp = g
        good = s >= 1; ok &= good
        print(f"  {'ok  ' if good else 'FAIL'} {label:16} {v:10.4g} (limit {lim:.4g}, slack x{s:.2f})")
    print("ALL OK" if ok else "SOME CHECKS FAILED"); sys.exit(0 if ok else 1)
