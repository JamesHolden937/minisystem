"""Optimized dv from 80 km LKO to a low orbit at every planet and moon: unpatched (TPR) system vs the patched design.
Patched conics with finite SOIs, Hohmann between planets, impulsive burns, no aerobraking, no gravity assists, perfect
phasing.  Routes to a moon, cheapest taken: (a) one burn at the moon's orbit; (b) capture at a low periapsis into a high
ellipse, turn / retarget at its apoapsis, meet the moon at its periapsis or apoapsis (plane angle split optimally).
Two cases per moon: aligned (arrive in the moon's plane) and full (the whole inclination must be turned; best case that
the burn can sit on the node).  Planets: low circular orbit, coplanar."""
import json, os, sys
from math import pi
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import config as C, layout
ROOT = os.path.join(os.path.dirname(__file__), '..')
B = json.load(open(os.path.join(ROOT, 'data', 'live', 'bodies.json')))
PEAKS = layout.PEAKS
RL = B['Kerbin']['radius'] + 80e3

def low(n): return B[n]['radius'] + (max(B[n]['atmosphere'], PEAKS.get(n, 0)) + 5e3)
def vell(mu, r, other): return np.sqrt(2*mu*other / (r*(r + other)))        # speed at r on the ellipse r..other
def vhyp(mu, r, vinf, soi): return np.sqrt(vinf**2 + 2*mu*(1/r - 1/soi))
def turn(a, b, deg): return np.sqrt(np.maximum(a*a + b*b - 2*a*b*np.cos(np.radians(deg)), 0))

def system(F=None, over=None):
    """F None: unpatched.  over: {moon: dict of orbit overrides, plus optional gm}"""
    if F is None:
        return dict(sunmu=B['Sun']['GM'], planet={n: dict(sma=b['sma'], soi=b['soi']) for n, b in B.items() if b['parent'] == 'Sun'},
                    moon={n: dict(parent=b['parent'], sma=b['sma'], peri=b['peri'], apo=b['apo'], inc=b['inc_deg'], soi=b['soi'])
                          for n, b in B.items() if b['parent'] not in (None, 'Sun') and n != 'TheMagicBoulder'})
    M = layout.moons(B, F, F*C.SUN_BOOST, C.H); M.update(over or {})
    return dict(sunmu=B['Sun']['GM']*F*C.SUN_BOOST, moon=M,
                planet={n: dict(sma=b['sma']*F, soi=layout.planet_soi(b, F, F*C.SUN_BOOST)) for n, b in B.items() if b['parent'] == 'Sun'})

def helio(S, p):
    mu = S['sunmu']; r1, r2 = S['planet']['Kerbin']['sma'], S['planet'][p]['sma']
    return abs(vell(mu, r1, r2) - np.sqrt(mu/r1)), abs(np.sqrt(mu/r2) - vell(mu, r2, r1))

def eject(S, p):
    k = B['Kerbin']; return vhyp(k['GM'], RL, helio(S, p)[0], S['planet']['Kerbin']['soi']) - np.sqrt(k['GM']/RL)

def planet(S, p):
    b = B[p]; r = low(p)
    return eject(S, p) + vhyp(b['GM'], r, helio(S, p)[1], S['planet'][p]['soi']) - np.sqrt(b['GM']/r)

def moon(S, n, theta, gm=None):
    m = S['moon'][n]; par = m['parent']; mu = B[par]['GM']; gmm = gm or B[n]['GM']; rlow = low(n)
    sma = (m['peri'] + m['apo']) / 2
    def capture(vrel): return vhyp(gmm, rlow, vrel, m['soi']) - np.sqrt(gmm/rlow)
    best = np.inf; alpha = np.linspace(0, theta, 181)
    if par == 'Kerbin':                                   # from LKO
        for rt, ro in ((m['peri'], m['apo']), (m['apo'], m['peri'])):
            vm = np.sqrt(mu*(2/rt - 1/sma))
            for ra in np.unique(np.append(np.geomspace(rt*0.5, 0.95*S['planet'][par]['soi'], 80), rt)):
                dv1 = vell(mu, RL, ra) - np.sqrt(mu/RL)
                if abs(ra - rt) < 1:                      # transfer apoapsis is the meeting point
                    c = dv1 + capture(turn(vell(mu, rt, RL), vm, theta))
                else:
                    c = dv1 + np.min(turn(vell(mu, ra, RL), vell(mu, ra, rt), alpha)
                                     + capture(turn(vell(mu, rt, ra), vm, theta - alpha)))
                best = min(best, c)
        return best
    if S['moon'].get(par):                                # moon of a moon (Minmus round Mun): arrive from LKO
        pm = S['moon'][par]; g = B[pm['parent']]['GM']; r = pm['sma']
        pre = vell(g, RL, r) - np.sqrt(g/RL); vinf = np.sqrt(g/r) - vell(g, r, RL); psoi = pm['soi']
    else:
        pre = eject(S, par); vinf = helio(S, par)[1]; psoi = S['planet'][par]['soi']
    floor = low(par)
    for rt, ro in ((m['peri'], m['apo']), (m['apo'], m['peri'])):
        vm = np.sqrt(mu*(2/rt - 1/sma))
        best = min(best, capture(turn(vhyp(mu, rt, vinf, psoi), vm, theta)))        # (a) one burn
        for rp in np.geomspace(floor, 0.95*m['apo'], 60):
            for ra in np.geomspace(max(rp, floor)*1.01, 0.95*psoi, 80):
                c = (vhyp(mu, rp, vinf, psoi) - vell(mu, rp, ra)) + np.min(
                    turn(vell(mu, ra, rp), vell(mu, ra, rt), alpha) + capture(turn(vell(mu, rt, ra), vm, theta - alpha)))
                best = min(best, c)
    return pre + best

if __name__ == '__main__':
    old, new = system(), system(C.F)
    print(f"{'planet':8}{'unpatched':>10}{'patched':>9}")
    for p in sorted(old['planet'], key=lambda p: old['planet'][p]['sma']):
        if p != 'Kerbin':
            a, b = planet(old, p), planet(new, p); print(f"{p:8}{a:10.0f}{b:9.0f}  {b-a:+5.0f} ({b/a-1:+.0%})")
    print(f"\n{'moon':8}{'inc old>new':>13} | aligned: old  new          | full plane change: old  new")
    for n in new['moon']:
        out = f"{n:8}{old['moon'][n]['inc']:6.1f}>{new['moon'][n]['inc']:5.1f} |"
        for full in (False, True):
            a = moon(old, n, old['moon'][n]['inc'] if full else 0.0); b = moon(new, n, new['moon'][n]['inc'] if full else 0.0)
            out += f" {a:6.0f} {b:6.0f} {b-a:+5.0f} ({b/a-1:+4.0%}) |"
        print(out, flush=True)
