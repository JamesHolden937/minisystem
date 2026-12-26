#!/usr/bin/env python3
"""Are Kerbin's distant woods sharp under DLSS? Holds the probe over a wood, standing still and flying, and takes the same view with several anti-aliasing modes and motion-vector settings (KerbinProbe.cs, built by kerbinWest.py build).
  kerbinDlss.py OUT KM NORTH_KM [CASE..]      CASE = name:mode:scale:our planet motion:speed, e.g. dlss_fly:10:50:1:120 (planet motion 0, 1, or debug = paint what it covers)
VIEW = pitch:distance:heading (10:60:270), HEIGHT."""
import os, sys, time
import munTour as mt, kerbinWest as kw
out, km, north = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); os.makedirs(out, exist_ok=True); p, d, h = map(float, os.environ.get("VIEW", "10:60:270").split(":"))
cases = [c.split(":") for c in sys.argv[4:] or ["still:10:50:1:0", "off:10:50:0:120", "on:10:50:1:120", "smaa:2:100:1:120"]]
if os.environ.get("KEEP"): c, sc = mt.connect()
else: c, sc = kw.start()
sc.ui_visible = False; last = None
for name, mode, scale, motion, speed in cases:
    kw.hop(km, float(speed), north=north); print(mt.do("call", "KerbinProbe.aa", f"mode={mode}", f"scale={scale}").replace("\n", " "), end=" "); mt.do("call", "KerbinProbe.planet", f"on={0 if motion == '0' else 1}", f"debug={int(motion == 'debug')}")
    time.sleep(1); mt.cam(sc, h, p, d); time.sleep(8 if last is None else 6); last = name; mt.do("screenshot", os.path.abspath(f"{out}/{name}.png")); f = sc.active_vessel.flight(sc.bodies["Kerbin"].reference_frame); print(f"{name}: {f.surface_altitude:.0f} m, {f.speed:.0f} m/s", flush=True)
c.close()
