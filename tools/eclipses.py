"""How often each planet sees a total solar eclipse from its moons, for the designed system (config.py + layout.py).
Kepler orbits from the dump; the shadow axis runs from the Sun's centre through the moon.  A new moon 'counts' when the
umbra (radius = moon radius - distance*(Rsun-Rmoon)/Dsun) reaches the planet's disc; 'any shadow' includes the penumbra.
Usage: eclipses.py [planet ...]   (default Kerbin Duna Eve Jool)    BASE=data/live/bodies.json for the TPR Sun"""
import json, os, sys
from math import *
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import config as C, layout
B = json.load(open(os.environ.get('BASE', os.path.join(os.path.dirname(__file__), '..', 'data', 'live', 'bodies.json'))))
F = C.F; G = C.G
SUN_GM = B['Sun']['GM'] * G; RS = B['Sun']['radius'] * C.SUN_RADIUS
M = layout.moons(B, F, G, C.H)

def kepler(a, e, inc, lan, argpe, ma0, mu, t, epoch=0.0):
    n = np.sqrt(mu / a**3); Mn = ma0 + n*(t - epoch); E = Mn.copy()
    for _ in range(40): E = E - (E - e*np.sin(E) - Mn) / (1 - e*np.cos(E))
    x, y = a*(np.cos(E) - e), a*sqrt(1 - e*e)*np.sin(E)
    w, O, i = radians(argpe), radians(lan), radians(inc)
    cw, sw, cO, sO, ci, si = cos(w), sin(w), cos(O), sin(O), cos(i), sin(i)
    return np.array([(cO*cw - sO*sw*ci)*x + (-cO*sw - sO*cw*ci)*y, (sO*cw + cO*sw*ci)*x + (-sO*sw + cO*cw*ci)*y, sw*si*x + cw*si*y])

def run(planet, years=20):
    p = layout.oriented(B[planet]); a_p = p['sma']*F; per = 2*pi*sqrt(a_p**3/SUN_GM)
    for name, m in M.items():
        if m['parent'] != planet: continue
        b = B[name]; moon_per = 2*pi*sqrt(m['sma']**3/p['GM'])
        step = min(moon_per/200, 600.0); t = np.arange(0, years*per, step)
        sunp = -kepler(a_p, p['ecc'], p['inc_deg'], p['lan_deg'], p['argpe_deg'], p['mean_anomaly_epoch'], SUN_GM, t)   # Sun from planet
        mn = kepler(m['sma'], m['ecc'], m['inc'], m.get('lan', b['lan_deg']), b['argpe_deg'], m.get('ma', b['mean_anomaly_epoch']), p['GM'], t)    # moon from planet
        d = mn - sunp; dn = np.linalg.norm(d, axis=0); d = d/dn
        s = -np.sum(sunp*d, axis=0); closest = sunp + s*d; miss = np.linalg.norm(closest, axis=0)
        r = np.linalg.norm(mn, axis=0); D = np.linalg.norm(sunp, axis=0)
        umb = b['radius'] - r*(RS - b['radius'])/D; pen = b['radius'] + r*(RS + b['radius'])/D
        new = np.sum(mn*sunp, axis=0) > 0
        tot = (miss < p['radius'] + np.maximum(umb, 0)) & new & (umb > 0)
        anyc = (miss < p['radius'] + pen) & new
        cnt = lambda x: int(np.sum(x[1:] & ~x[:-1]))
        syn = 1 / abs(1/moon_per + (1 if bool(m.get('retro')) != bool(p.get('retro')) else -1)/per); n = t[-1]/syn
        print(f"  {name:6} in {planet:6}: moon period {moon_per/21600:6.2f} d, synodic {syn/21600:6.2f} d | umbra at planet {umb.min()/1e3:6.1f}..{umb.max()/1e3:6.1f} km "
              f"| new moons with a total eclipse {cnt(tot)/n:4.0%}, any shadow {cnt(anyc)/n:4.0%}  ({cnt(tot)} in {years} years of {per/21600:.0f} days)")
if __name__ == '__main__':
    for pl in (sys.argv[1:] or ['Kerbin', 'Duna', 'Eve', 'Jool']):
        run(pl)
