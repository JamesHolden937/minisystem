"""python3 tools/scaleTry.py BOOST [F] -> docs/bodies-try.json: the patched system at Kerbol GM = BOOST*F (F default: planet SOIs kept at the current size,
F = F0*(BOOST/BOOST0)^(2/3), since SOI ~ F^0.6 * BOOST^-0.4).  Same recipe as exportSim.py."""
import json, os, sys
from math import pi
sys.path.insert(0, os.path.dirname(__file__))
import config as C
boost = float(sys.argv[1]); F0, B0 = C.F, C.SUN_BOOST
F = float(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2] != '-' else F0 * (boost / B0) ** (2/3)
P = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0   # spread: a -> a_Eeloo*(a/a_Eeloo)^P (Eeloo fixed), SOI and apsides scale with it
C.F, C.SUN_BOOST = F, boost
import layout
ROOT = os.path.join(os.path.dirname(__file__), '..')
B = json.load(open(os.path.join(ROOT, 'data', 'live', 'bodies.json')))
aE = B['Eeloo']['sma']
for n, b in B.items():
    if b['parent'] == 'Sun':
        k = (b['sma'] / aE) ** (P - 1)
        for key in ('sma', 'soi', 'peri', 'apo'): b[key] *= k
PK = layout.PEAKS; G = F * boost
M = layout.moons(B, F, G, C.H)
def low(n): return B[n]['radius'] + (max(B[n]['atmosphere'], PK.get(n, 0)) + 5e3)
out = {'F': F, 'G': G, 'bodies': {}}
out['bodies']['Sun'] = dict(name='Sun', parent=None, GM=B['Sun']['GM'] * G, radius=B['Sun']['radius'] * C.SUN_RADIUS)
for n, b in B.items():
    if b['parent'] != 'Sun': continue
    o = layout.oriented(b, C.EELOO_MA if n == 'Eeloo' else None)
    out['bodies'][n] = dict(name=n, parent='Sun', GM=b['GM'], radius=b['radius'], low=(80e3 + b['radius']) if n == 'Kerbin' else low(n),
        soi=layout.planet_soi(b, F, G), sma=b['sma'] * F, ecc=b['ecc'], inc=o['inc_deg'], lan=o['lan_deg'], argpe=o['argpe_deg'], m0=o['mean_anomaly_epoch'] % (2*pi), retro=n in C.RETRO_PLANETS)
for n, m in M.items():
    b = B[n]
    out['bodies'][n] = dict(name=n, parent=m['parent'], GM=b['GM'], radius=b['radius'], low=low(n), soi=m['soi'], sma=m['sma'], ecc=m['ecc'], inc=m['inc'],
        lan=m.get('lan', b['lan_deg']), argpe=m.get('argpe', b['argpe_deg']), m0=m.get('ma', b['mean_anomaly_epoch']) % (2*pi), retro=n in C.RETRO_MOONS or (n == 'Mun' and C.MUN_RETROGRADE))
json.dump(out, open(os.path.join(ROOT, 'docs', 'bodies-try.json'), 'w'), indent=1); json.dump(B, open(os.path.join(ROOT, 'data', 'try-bodies.json'), 'w'))
print('F', F, 'boost', boost, 'G', G)
