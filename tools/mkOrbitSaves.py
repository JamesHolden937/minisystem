"""Writes test/saves/k_orb_<body>.sfs: krpcLab's qs_cold with one probe in a circular orbit round each test body (for cloud / orbit-view screenshots).
Body radii are the TPR Quarter ones (data/live/bodies_quarter.json).  Usage: mkOrbitSaves.py [alt_m]"""
import re, os, sys, json
SRC = os.path.expanduser('~/krpcLab/saves/qs_cold.sfs'); OUT = os.path.join(os.path.dirname(__file__), '..', 'test', 'saves')
B = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'data', 'live', 'bodies_quarter.json')))
IDX = dict(Kerbin=1, Mun=2, Minmus=3, Moho=4, Eve=5, Duna=6, Ike=7, Jool=8, Laythe=9, Vall=10, Bop=11, Tylo=12, Gilly=13, Pol=14, Dres=15, Eeloo=16)        # flightGlobalsIndex (stock order); checked in game by tools/farm/kq.py
alt = float(sys.argv[1]) if len(sys.argv) > 1 else 150000.0
t = open(SRC).read()
vs = list(re.finditer(r'\n\t\tVESSEL\n\t\t\{.*?\n\t\t\}(?=\n)', t, re.S))
deb = next(v for v in vs if 'sit = LANDED' in v.group(0)); head = re.sub(r'activeVessel = \d+', 'activeVessel = 0', t[:vs[0].start()]); tail = t[vs[-1].end():]
for body, ix in IDX.items():
    b = deb.group(0).replace('type = Debris', 'type = Probe').replace('ctrl = False', 'ctrl = True').replace('sit = LANDED', 'sit = ORBITING').replace('landed = True', 'landed = False')
    sma = B[body]['radius'] + min(alt, B[body]['radius'])
    orb = f"\n\t\t\tORBIT\n\t\t\t{{\n\t\t\t\tSMA = {sma}\n\t\t\t\tECC = 0.0001\n\t\t\t\tINC = 0\n\t\t\t\tLPE = 0\n\t\t\t\tLAN = 0\n\t\t\t\tMNA = 0\n\t\t\t\tEPH = 16683.5\n\t\t\t\tREF = {ix}\n\t\t\t\tIDENT = {'Squad/' + body}\n\t\t\t}}"
    b = re.sub(r'\n\t\t\tORBIT\n\t\t\t\{.*?\n\t\t\t\}', orb, b, count=1, flags=re.S)
    open(os.path.join(OUT, f'k_orb_{body}.sfs'), 'w').write(head + b + tail); print(body, sma)
