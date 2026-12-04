"""Compare a dump of the patched game (data/patched/bodies.json) with stock (data/bodies.json) scaled by
tools/config.py.  Usage: verify.py [dump.json].  Exit 1 on any mismatch."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__)); from config import F, G, H, SUN_RADIUS
import config as C, layout
R = os.path.join(os.path.dirname(__file__), '..', 'data')
S = json.load(open(os.environ.get('BASE', os.path.join(R, 'bodies.json')))); P = json.load(open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(R, 'patched', 'bodies.json')))
bad = 0
def chk(n, k, want, tol=1e-6, show=False):
    global bad
    got = P[n][k]; ok = abs(got - want) <= tol * max(abs(want), 1e-9); bad += not ok
    if show or not ok: print(f"{'ok ' if ok else 'BAD'} {n:7} {k:16} {got:.7g} (want {want:.7g})")
chk('Sun', 'GM', S['Sun']['GM'] * G, show=True); chk('Sun', 'radius', S['Sun']['radius'] * SUN_RADIUS, show=True)
M = layout.moons(S, F, G, H); N = layout.near(S, F, G)
for n, b in S.items():
    if not b['parent']: continue
    if n in N:                                                   # near body: orbits the Sun
        m = N[n]
        if P[n]['parent'] != 'Sun': bad += 1; print(f"BAD {n:7} parent {P[n]['parent']} (want Sun)")
        chk(n, 'sma', m['sma'], show=True); chk(n, 'soi', m['soi'], 1e-4, show=True)
        for k, v in (('ecc', m['ecc']), ('inc_deg', m['inc']), ('lan_deg', m['lan']), ('argpe_deg', m['argpe']), ('mean_anomaly_epoch', m['ma'])): chk(n, k, v, 1e-6, show=True)
        for k in ('GM', 'radius', 'atmosphere'): chk(n, k, b[k], 1e-6)
        continue
    pl = b['parent'] == 'Sun'
    sub = not pl and n not in M                                 # moon of a moon: left as it was
    if sub:
        for k in ('sma', 'ecc', 'soi', 'GM', 'radius'): chk(n, k, b[k], 1e-4, show=(k == 'sma'))
        continue
    if pl:
        chk(n, 'sma', b['sma'] * F, show=True); chk(n, 'soi', b['soi'] * F * G**-0.4, 1e-4, show=True)
        o = layout.oriented(b, C.EELOO_MA if n == 'Eeloo' else None)
        want = {k: o[k] for k in ('ecc', 'inc_deg')}
    else:
        m = M[n]
        if P[n]['parent'] != m['parent']: bad += 1; print(f"BAD {n:7} parent {P[n]['parent']} (want {m['parent']})")
        chk(n, 'sma', m['sma'], show=True); chk(n, 'soi', m['soi'], 1e-4, show=True)
        want = {'ecc': m['ecc'], 'inc_deg': m['inc']}
        if n in ('Minmus', 'Gilly'):
            chk(n, 'peri', m['peri'], 1e-4, show=True); chk(n, 'apo', m['apo'], 1e-4, show=True)
    for k, v in want.items(): chk(n, k, v, 1e-6, show=n in ('Minmus', 'Gilly'))
    m = M.get(n, {})
    if pl: m = dict(lan=o['lan_deg'])
    if 'lan' in m: chk(n, 'lan_deg', m['lan'], 1e-6, show=True)
    if pl: chk(n, 'argpe_deg', o['argpe_deg'], 1e-6, show=bool(o.get('retro')))
    if 'argpe' in m: chk(n, 'argpe_deg', m['argpe'], 1e-6, show=True)
    for k in (() if 'lan' in m else ('lan_deg',)) + (() if pl or 'argpe' in m else ('argpe_deg',)) + ('GM', 'radius', 'atmosphere'): chk(n, k, b[k], 1e-6)
    chk(n, 'mean_anomaly_epoch', m['ma'] if 'ma' in m else o['mean_anomaly_epoch'] if pl else b['mean_anomaly_epoch'], 1e-6, show=(n == 'Eeloo'))
    if not pl and abs(b['rotation_period'] - b['period']) < 1: chk(n, 'rotation_period', P[n]['period'] * (-1 if m.get('retro') else 1), 1e-6, show=bool(m.get('retro')))
k = P['Kerbin']; solar = 1 / (1/k['rotation_period'] - 1/k['period'])
k0 = S['Kerbin']; want = 1 / (1/k0['rotation_period'] - 1/k0['period'])
print(f"Kerbin solar day {solar:.3f} s (want {want:.3f}), year {k['period']:.0f} s"); bad += abs(solar - want) > 0.01
print("mismatches:", bad); sys.exit(1 if bad else 0)
