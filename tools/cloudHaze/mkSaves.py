#!/usr/bin/env python3
"""Writes test/saves/h_<body>_<alt>.sfs: a probe hanging in the air at that altitude (apoapsis of an orbit as slow as the ground below), for looking at
horizon clouds on any body.  ANGLE = direction from the planet's centre in degrees; abShots.py prints the Sun's elevation there, so correct it once.
Usage: mkSaves.py BODY ANGLE ALT_M [ALT_M..]      (needs ~/krpcLab/saves/qs_cold.sfs)
env: STOCK=1 for a stock-size game (h0_*), UT=seconds for another time, OUT=folder"""
import json, math, os, re, sys
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
OUT = os.environ.get('OUT', os.path.join(R, 'test', 'saves'))
IDX = dict(Kerbin=1, Eve=5, Duna=6, Jool=8, Laythe=9)
body, ang = sys.argv[1], float(sys.argv[2])
b = json.load(open(os.path.join(R, 'data', 'patched', 'mini0.json')))[body]
if os.environ.get('STOCK'): b['radius'] /= 2.5; b['GM'] /= 6.25; b['rotation_period'] = abs(b['rotation_period'])
PRE = 'h0_' if os.environ.get('STOCK') else 'h_'
t = open(os.path.expanduser('~/krpcLab/saves/qs_cold.sfs')).read()
if os.environ.get('UT'): t = re.sub(r'\n\t\tUT = \S+', '\n\t\tUT = ' + os.environ['UT'], t, count=1)
vs = list(re.finditer(r'\n\t\tVESSEL\n\t\t\{.*?\n\t\t\}(?=\n)', t, re.S))
v = next(m for m in vs if 'sit = LANDED' in m.group(0)).group(0)
head, tail = re.sub(r'activeVessel = \d+', 'activeVessel = 0', t[:vs[0].start()]), t[vs[-1].end():]
for a, c in (('type = Debris', 'type = Probe'), ('ctrl = False', 'ctrl = True'), ('sit = LANDED', 'sit = FLYING'), ('landed = True', 'landed = False')): v = v.replace(a, c)
for alt in sys.argv[3:]:
    r = b['radius'] + float(alt); spin = 2 * math.pi * r / b['rotation_period']
    ecc = 1 - max(spin ** 2 * r / b['GM'], 1e-4)
    f = dict(SMA=r / (1 + ecc), ECC=ecc, INC=0 if spin > 0 else 180, LPE=0, LAN=(ang + 180) % 360, MNA=math.pi, EPH=re.search(r'\n\t\tUT = (\S+)', t).group(1), REF=IDX[body], IDENT='Squad/' + body)
    orb = '\n\t\t\tORBIT\n\t\t\t{' + ''.join('\n\t\t\t\t%s = %s' % kv for kv in f.items()) + '\n\t\t\t}'
    s = re.sub(r'\n\t\t\tORBIT\n\t\t\t\{.*?\n\t\t\t\}', lambda m: orb, v, count=1, flags=re.S)
    open(os.path.join(OUT, '%s%s_%s.sfs' % (PRE, body, alt)), 'w').write(head + s + tail)
    print('%s%s_%s' % (PRE, body, alt), 'ecc %.5f' % ecc)
