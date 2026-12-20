"""Writes test/saves/k_<name>.sfs: krpcLab's qs_cold with one landed one-part vessel at each test location (lat, lon, alt ASL guess).
Usage: mkTerrainSaves.py   (then kspfarm start kscale0 --saves test/saves --load default/k_<name>)"""
import re, os, sys
SRC = os.path.expanduser('~/krpcLab/saves/qs_cold.sfs'); OUT = os.path.join(os.path.dirname(__file__), '..', 'test', 'saves')
LOC = dict(steep=(37.38, 77.59, 3300), peaks=(52.19, 85.28, 3900), flank=(34.52, -24.15, 2100), plateau=(-18.96, 179.8, 900),
           lowland=(-30.0, -150.0, 80), hills=(76.88, -157.74, 200), ksc=(-0.0972, -74.5, 70))
t = open(SRC).read()
vs = list(re.finditer(r'\n\t\tVESSEL\n\t\t\{.*?\n\t\t\}(?=\n)', t, re.S))
deb = next(v for v in vs if 'sit = LANDED' in v.group(0))
head = t[:vs[0].start()]; tail = t[vs[-1].end():]
head = re.sub(r'activeVessel = \d+', 'activeVessel = 0', head)
for name, (lat, lon, alt) in LOC.items():
    b = deb.group(0)
    for k, v in (('lat', lat), ('lon', lon), ('alt', alt)): b = re.sub(rf'\n(\t\t\t){k} = [^\n]*', rf'\n\1{k} = {v}', b, count=1)
    b = re.sub(r'\n\t\t\t(landedAt|displaylandedAt) = [^\n]*', '', b)
    b = b.replace('type = Debris', 'type = Probe').replace('ctrl = False', 'ctrl = True')
    open(os.path.join(OUT, f'k_{name}.sfs'), 'w').write(head + b + tail)
    print(name, lat, lon, alt)
