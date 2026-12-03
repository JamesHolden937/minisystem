"""Mun's face: the body-fixed lat/lon on Mun that Kerbin is over, at the current UT and after warps (needs a loaded save).
Usage: munFace.py [port]"""
import sys, krpc
c = krpc.connect(name='munface', port=int(sys.argv[1]) if len(sys.argv) > 1 else 50200); sc = c.space_center
m, k = sc.bodies['Mun'], sc.bodies['Kerbin']
t0 = sc.ut
for i in range(4):
    if i: sc.warp_to(t0 + i*m.orbit.period*0.27)
    rf = m.reference_frame; p = k.position(rf)
    print(f"UT {sc.ut:9.0f}  sub-Kerbin lat {m.latitude_at_position(p, rf):7.2f} lon {m.longitude_at_position(p, rf):7.2f}  "
          f"rot period {m.rotational_period:.0f}  orbit inc {m.orbit.inclination*57.29578:.1f}", flush=True)
