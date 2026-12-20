"""The designed orbit of every moon (and the planet SOIs) for the factors in config.py, from a bodies dump.
Used by genPatch.py, check.py and verify.py so all three agree."""
import json, os
from math import pi
import config as C
PEAKS = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'data', 'live', 'peaks.json')))   # TPR terrain
SIZED = {'Moho', 'Mun', 'Minmus', 'Ike', 'Dres', 'Vall', 'Tylo', 'Eeloo', 'Gilly', 'Bop', 'Pol'}   # terrain heights x SIZE (TPR does Gilly/Bop/Pol; tools/terrainScale.py the rest); atmosphere bodies keep stock peaks
for _n in PEAKS:
    if _n in SIZED: PEAKS[_n] *= C.SIZE

def soi_floor(b): return (2*b['radius'] + PEAKS[b['name']]) * C.FLOOR_RELAX.get(b['name'], 1.0)

def oriented(b, ma=None):
    """A planet as the game will hold it: a retrograde planet keeps its ellipse and its epoch position but flies it backwards
    (i -> 180-i, LAN + 180, argpe -> 180-argpe, M -> -M).  ma overrides the prograde-frame mean anomaly at epoch."""
    ma = b['mean_anomaly_epoch'] if ma is None else ma
    if b['name'] in C.PLANET_TILT:     # tilted plane, same apse direction (LAN + argpe kept)
        inc, lan = C.PLANET_TILT[b['name']]
        b = dict(b, inc_deg=inc, argpe_deg=(b['argpe_deg'] + b['lan_deg'] - lan) % 360, lan_deg=lan)
    if b['name'] not in C.RETRO_PLANETS: return dict(b, mean_anomaly_epoch=ma)
    return dict(b, inc_deg=180 - b['inc_deg'], lan_deg=(b['lan_deg'] + 180) % 360, argpe_deg=(180 - b['argpe_deg']) % 360,
                mean_anomaly_epoch=(-ma) % (2*pi), retro=True)

def planet_soi(p, F, G): return p['soi'] * F * G**-0.4

def moons(B, F, G, H):
    """{name: dict(parent, sma, ecc, inc, peri, apo, soi)} for every moon of a planet (moons of moons are left alone).
    Minmus is moved to orbit Mun (eccentric), Gilly gets a circular inclined orbit; the others scale by H."""
    out = {}
    for b in B.values():
        par = b['parent']
        if par in (None, 'Sun') or B[par]['parent'] != 'Sun': continue
        h = C.H_PARENT.get(par, H)          # a planet's own moon scale, else the default H
        out[b['name']] = dict(parent=par, sma=b['sma']*h, ecc=b['ecc'], inc=b['inc_deg'], h=h,
                              peri=b['peri']*h, apo=b['apo']*h, soi=b['soi']*h)
    out['Mun']['inc'] = C.MUN_INC
    if C.MUN_RETROGRADE:      # reverse the orbit: i -> 180-i, LAN + 180, M -> 180 deg - M.  Same plane and same position at
        b = B['Mun']          # epoch, so the stock initialRotation keeps the same face towards Kerbin.
        assert b['ecc'] == 0 and b['argpe_deg'] == 0
        out['Mun'].update(inc=180 - C.MUN_INC, lan=(b['lan_deg'] + 180) % 360, ma=(pi - b['mean_anomaly_epoch']) % (2*pi), retro=True)
    for n, (i, l) in C.MOON_TILT.items(): out[n].update(inc=i, lan=l)     # prograde-frame tilt; a retrograde moon is flipped below
    for n in C.RETRO_MOONS:          # same ellipse and epoch position, flown backwards (as oriented() does for planets)
        b = B[n]
        out[n].update(inc=180 - out[n]['inc'], lan=(out[n].get('lan', b['lan_deg']) + 180) % 360, argpe=(180 - b['argpe_deg']) % 360,
                      ma=(-b['mean_anomaly_epoch']) % (2*pi), retro=True)
    out['Ike']['inc'] = C.IKE_INC
    mun = out['Mun']; mun_soi = mun['soi']
    def sized(name, parent):       # (sma, soi) that put the moon's SOI at the floor
        b = B[name]; soi = soi_floor(b) * C.SOI_HEADROOM
        return soi / (b['GM'] / B[parent]['GM'])**0.4, soi
    if 'Minmus' not in C.NEAR:
        a, soi = sized('Minmus', C.MINMUS_PARENT); q = C.MINMUS_PERI; Q = 2*a - q
        out['Minmus'] = dict(parent=C.MINMUS_PARENT, sma=a, ecc=(Q - q)/(Q + q), inc=C.MINMUS_INC, peri=q, apo=Q, soi=soi)
    if 'Gilly' not in C.NEAR:
        a, soi = sized('Gilly', 'Eve')
        out['Gilly'] = dict(parent='Eve', sma=a, ecc=0.0, inc=C.GILLY_INC, peri=a, apo=a, soi=soi)
    for n in C.NEAR: out.pop(n, None)       # near bodies are not moons: see near()
    return out

def near(B, F, G):
    """{name: dict(parent='Sun', home, sma, ecc, inc, lan, argpe, ma, soi, peri, apo, near=True)}: bodies that orbit the Sun with their home planet's SMA, a little
    eccentric and tilted so they loop around it.  Elements are the home planet's as written in the game (retro / tilt applied) plus the offsets in config.NEAR."""
    out = {}
    mu = B['Sun']['GM'] * G
    for n, s in C.NEAR.items():
        o = oriented(B[s['home']]); a = B[s['home']]['sma'] * F * s.get('ratio', 1.0)
        out[n] = dict(parent='Sun', home=s['home'], sma=a, ecc=s['ecc'], inc=o['inc_deg'] + s['di'], lan=(o['lan_deg'] + s['dl']) % 360,
                      argpe=(o['argpe_deg'] + s['dw']) % 360, ma=(o['mean_anomaly_epoch'] + s['dM']) % (2*pi), soi=a * (B[n]['GM'] / mu)**0.4,
                      peri=a*(1 - s['ecc']), apo=a*(1 + s['ecc']), near=True)
    return out
