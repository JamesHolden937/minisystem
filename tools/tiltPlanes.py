"""Choose planet inclinations and LANs (<= IMAX deg each, Kerbin fixed at 0) so within-group transfers cost more plane change.
Groups: prograde (Moho Kerbin Dres), retrograde (Eve Duna Jool Eeloo).  Cost of a pair ~ relative inclination x transfer apoapsis speed
(best case, at the nodes; tools/README in HANDOFF).  Prints the best arrangement and the pair table."""
import json, itertools, sys
import numpy as np
IMAX = float(sys.argv[1]) if len(sys.argv) > 1 and '=' not in sys.argv[1] else 10.0
CAP = {kv.split('=')[0]: float(kv.split('=')[1]) for kv in sys.argv[1:] if '=' in kv}   # per-planet caps, e.g. Moho=30 Eeloo=45
B = json.load(open('data/live/bodies.json'))
G_SUN = 1.0  # speeds only matter as ratios
groups = [['Moho', 'Kerbin', 'Dres'], ['Eve', 'Duna', 'Jool', 'Eeloo']]
sma = {n: B[n]['sma'] for n in sum(groups, [])}
def vapo(a, b):  # Hohmann apoapsis speed (relative units, circular speed = 1/sqrt(a))
    r1, r2 = sorted((sma[a], sma[b])); at = (r1 + r2) / 2
    return (2/r2 - 1/at) ** 0.5
def normal(i, O):
    i, O = np.radians(i), np.radians(O); return np.array([np.sin(i)*np.sin(O), -np.sin(i)*np.cos(O), np.cos(i)])
def rel(p, q): return np.degrees(np.arccos(np.clip(normal(*p) @ normal(*q), -1, 1)))
pairs = [(a, b) for g in groups for a, b in itertools.combinations(g, 2)]
W = {p: vapo(*p) for p in pairs}; Wn = {p: W[p] / np.mean(list(W.values())) for p in pairs}
def score(S):
    r = {p: rel(S[p[0]], S[p[1]]) for p in pairs}
    return np.mean([r[p] * Wn[p] for p in pairs]) + 0.5 * min(r.values()), r
cur = {n: (B[n]['inc_deg'], B[n]['lan_deg']) for n in sma}
free = [n for n in sma if n != 'Kerbin']
rng = np.random.default_rng(1); best = None
for _ in range(60):
    S = dict(cur); S['Kerbin'] = (0, 0)
    for n in free: S[n] = (rng.uniform(0, CAP.get(n, IMAX)), rng.uniform(0, 360))
    sc = score(S)[0]; step = 5.0
    for it in range(3000):
        T = dict(S); n = free[rng.integers(len(free))]
        T[n] = (float(np.clip(S[n][0] + rng.normal(0, step), 0, CAP.get(n, IMAX))), (S[n][1] + rng.normal(0, step*4)) % 360)
        s2 = score(T)[0]
        if s2 > sc: S, sc = T, s2
        if it % 500 == 499: step *= 0.6
    if best is None or sc > best[0]: best = (sc, S)
sc, S = best
print('current  mean rel %.2f deg, min %.2f' % (np.mean(list(score(dict(cur))[1].values())), min(score(dict(cur))[1].values())))
r = score(S)[1]; print('proposed mean rel %.2f deg, min %.2f' % (np.mean(list(r.values())), min(r.values())))
for n in sma: print(f"{n:7s} inc {S[n][0]:5.2f} (stock {cur[n][0]:5.2f})  LAN {S[n][1]:6.1f} (stock {cur[n][1]:6.1f})")
for p in pairs: print(f"{p[0]}-{p[1]}: {score(dict(cur))[1][p]:5.2f} -> {r[p]:5.2f} deg, plane-change dv ~ {np.radians(r[p])*vapo(*p)*0+0:.0f}", end='')  if False else print(f"{p[0]}-{p[1]}: {score(dict(cur))[1][p]:5.2f} -> {r[p]:5.2f} deg")
json.dump({n: dict(inc=round(S[n][0], 2), lan=round(S[n][1], 1)) for n in sma}, open('data/tilt.json', 'w'), indent=1)
