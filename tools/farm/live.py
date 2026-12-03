#!/usr/bin/env python3
"""Drive live0 over kRPC (port 50200): launch a craft, find when Mun's shadow crosses the pad, warp there, take screenshots.
  live.py launch [craft]              launch from VAB/launchpad (from the space centre)
  live.py eclipse [t0 t1]             list Mun-shadow passes over the active vessel's longitude (UT, miss distance km)
  live.py warp UT                     on-rails warp to UT
  live.py shot NAME [head pitch dist] screenshot into logs/shots/NAME.png (camera relative to default; free camera)
  live.py state                       UT, vessel, sun/Mun separation seen from the vessel
"""
import os, sys, time
from math import *
import krpc
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
conn = krpc.connect(name='live', port=50200); sc = conn.space_center

def wine(p): return 'X:\\' + os.path.relpath(os.path.abspath(p), os.path.dirname(ROOT)).replace('/', '\\')
def sep_deg():
    v = sc.active_vessel; rf = v.surface_reference_frame
    sun = sc.bodies['Sun'].position(rf); mun = sc.bodies['Mun'].position(rf)
    dot = sum(a*b for a, b in zip(sun, mun)); n = sqrt(sum(a*a for a in sun)) * sqrt(sum(a*a for a in mun))
    return degrees(acos(max(-1, min(1, dot/n))))
def eclipse(t0, t1):
    K = sc.bodies['Kerbin']; S = sc.bodies['Sun']; M = sc.bodies['Mun']
    v = sc.active_vessel; lon = radians(v.flight(K.reference_frame).longitude); lat = radians(v.flight(K.reference_frame).latitude)
    now = sc.ut; th0 = K.rotation_angle; w = K.rotational_speed
    nrf = K.non_rotating_reference_frame; srf = S.non_rotating_reference_frame
    out = []; t = t0
    while t < t1:
        mun = M.orbit.position_at(t, nrf); ksun = K.orbit.position_at(t, srf)       # Mun from Kerbin; Kerbin from Sun
        sunc = tuple(-c for c in ksun)                                             # Sun from Kerbin
        # shadow axis: from Sun through Mun; where it meets Kerbin's sphere (closest point to Mun on that line)
        d = [m - s for m, s in zip(mun, sunc)]; dn = sqrt(sum(c*c for c in d)); d = [c/dn for c in d]
        # point on the axis nearest Kerbin's centre, miss distance
        s_ = -sum(a*b for a, b in zip(sunc, d)); p = [a + s_*b for a, b in zip(sunc, d)]; miss = sqrt(sum(c*c for c in p))
        if miss < K.equatorial_radius:
            h = sqrt(K.equatorial_radius**2 - miss**2); q = [a - h*b for a, b in zip(p, d)]   # sunward intersection
            # pad position in the non-rotating frame at t
            ang = th0 + w*(t - now) + lon
            # kRPC frames are left-handed with y up (north): x,z in the equatorial plane
            padv = (K.equatorial_radius*cos(lat)*cos(ang), K.equatorial_radius*sin(lat), K.equatorial_radius*cos(lat)*sin(ang))
            dist = sqrt(sum((a-b)**2 for a, b in zip(q, padv)))
            out.append((t, dist/1000))
        t += 60
    return out
def sunaz():
    v = sc.active_vessel; p = sc.bodies['Sun'].position(v.surface_reference_frame); n = sqrt(sum(c*c for c in p))
    return degrees(atan2(p[2], p[1])) % 360, degrees(asin(p[0]/n))    # azimuth from north, elevation
cmd = sys.argv[1] if len(sys.argv) > 1 else 'state'
if cmd == 'launch':
    name = sys.argv[2] if len(sys.argv) > 2 else 'Auto-Saved Ship'
    sc.launch_vessel('VAB', name, 'LaunchPad', []); time.sleep(5); print(sc.active_vessel.name, sc.ut)
elif cmd == 'state':
    v = sc.active_vessel; f = v.flight(v.orbit.body.reference_frame)
    print('UT', sc.ut, v.name, v.situation, 'lat', f.latitude, 'lon', f.longitude, 'alt', f.mean_altitude, 'sun-Mun sep %.2f deg' % sep_deg())
elif cmd == 'eclipse':
    t0 = float(sys.argv[2]) if len(sys.argv) > 2 else sc.ut; t1 = float(sys.argv[3]) if len(sys.argv) > 3 else t0 + 200000
    res = eclipse(t0, t1); best = {}
    for t, dkm in res: best.setdefault(int(t//55000), []).append((dkm, t))
    for k, l in best.items(): d, t = min(l); print('cycle', k, 'closest shadow-centre to pad %.0f km at UT %.0f' % (d, t), ' (on surface for', len(l), 'min)')
elif cmd == 'sun':
    print('sun azimuth %.1f elevation %.1f' % sunaz())
elif cmd == 'warp':
    sc.warp_to(float(sys.argv[2])); print('UT', sc.ut)
elif cmd == 'shot':
    name = sys.argv[2]; cam = sc.camera
    if len(sys.argv) > 3:
        cam.mode = type(cam.mode).free
        cam.heading = float(sys.argv[3]); cam.pitch = float(sys.argv[4]); cam.distance = float(sys.argv[5]); time.sleep(2)
    os.makedirs(os.path.join(ROOT, 'logs/shots'), exist_ok=True)
    sc.screenshot(wine(os.path.join(ROOT, 'logs/shots', name + '.png')), 1); time.sleep(1); print('shot', name, 'UT', sc.ut)
