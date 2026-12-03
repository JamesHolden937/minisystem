"""Write docs/bodies-stock.json: the unpatched TPR system (data/live/bodies.json) in the same format as docs/bodies.json."""
import json, os, sys
from math import pi
sys.path.insert(0, os.path.dirname(__file__))
import layout
ROOT = os.path.join(os.path.dirname(__file__), '..')
B = json.load(open(os.path.join(ROOT, 'data', 'live', 'bodies.json')))
PK = layout.PEAKS
def low(n): return B[n]['radius'] + (max(B[n]['atmosphere'], PK.get(n, 0)) + 5e3)
out = {'F': 1, 'G': 1, 'bodies': {}}
for n, b in B.items():
    if n == 'TheMagicBoulder': continue
    d = dict(name=n, parent=b['parent'], GM=b['GM'], radius=b['radius'])
    if b['parent']:
        d.update(low=(80e3 + b['radius']) if n == 'Kerbin' else low(n), soi=b['soi'], sma=b['sma'], ecc=b['ecc'], inc=b['inc_deg'], lan=b['lan_deg'],
                 argpe=b['argpe_deg'], m0=b['mean_anomaly_epoch'] % (2*pi), retro=False)
    out['bodies'][n] = d
json.dump(out, open(os.path.join(ROOT, 'docs', 'bodies-stock.json'), 'w'), indent=1)
print(len(out['bodies']), 'bodies')
