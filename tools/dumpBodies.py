"""Dump every celestial body's orbit/physical data from a running KSP over kRPC to data/bodies.json.
Usage: <krpc python> tools/dumpBodies.py [rpc_port] [out.json]   (krpcLab ksp0 = 50100, mini0 = 50200)"""
import json, sys, os, krpc
port = int(sys.argv[1]) if len(sys.argv) > 1 else 50100
c = krpc.connect(name='minisystem dump', port=port)
out = {}
for name, b in c.space_center.bodies.items():
    d = dict(name=name, GM=b.gravitational_parameter, radius=b.equatorial_radius,
             soi=b.sphere_of_influence, atmosphere=b.atmosphere_depth if b.has_atmosphere else 0.0,
             rotation_period=b.rotational_period, parent=None)
    o = b.orbit
    if o is not None:
        d.update(parent=o.body.name, sma=o.semi_major_axis, ecc=o.eccentricity,
                 apo=o.apoapsis, peri=o.periapsis, inc_deg=o.inclination * 57.29577951308232,
                 lan_deg=o.longitude_of_ascending_node * 57.29577951308232,
                 argpe_deg=o.argument_of_periapsis * 57.29577951308232,
                 mean_anomaly_epoch=o.mean_anomaly_at_epoch, epoch=o.epoch,
                 period=o.period)
    out[name] = d
dest = sys.argv[2] if len(sys.argv) > 2 else 'data/bodies.json'
os.makedirs(os.path.dirname(dest) or '.', exist_ok=True)
json.dump(out, open(dest, 'w'), indent=1, sort_keys=True)
for d in sorted(out.values(), key=lambda d: (d['parent'] or '', d.get('sma', 0))):
    print(d['name'], d['parent'], d.get('sma'), d.get('ecc'), d['GM'], d['soi'], d['radius'], d['atmosphere'])
