"""kRPC probe for the terrain test: prints the active vessel's position and body radius.  Usage: kq.py [port]"""
import sys, krpc
rp = int(sys.argv[1]) if len(sys.argv) > 1 else 50210
c = krpc.connect(name="kq", address='127.0.0.1', port=rp)
v = c.space_center.active_vessel; b = v.orbit.body; fl = v.flight(b.reference_frame)
print(v.name, v.situation, 'lat', fl.latitude, 'lon', fl.longitude, 'alt', fl.mean_altitude, 'surf', fl.surface_altitude, 'R', b.equatorial_radius, 'g', b.surface_gravity)
