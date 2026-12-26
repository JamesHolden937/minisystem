#!/usr/bin/env python3
"""Do single trees and canopy show the same woods? Puts the probe over places of our Kerbin and compares them triangle by triangle (KerbinProbe.differ), with pictures.
  kerbinDiffer.py OUT LAT,LON[,HEADING]..      HEIGHT (250) m, SUN (35) degrees up, VIEWS = tag:pitch:distance,.. (air:12:60), RANGE (3000), KEEP=1 uses the flight that is loaded, QUIET=1 pictures only
Needs the probe: INSTANCE=kscale1 tools/farm/kerbinWest.py build. Python with kRPC: ~/krpcLab/.venv/bin/python"""
import os, sys, time
import munTour as mt, kerbinTour as kt
out = sys.argv[1]; os.makedirs(out, exist_ok=True); H, SUN = float(os.environ.get("HEIGHT", 250)), float(os.environ.get("SUN", 35)); c = None
for a in sys.argv[2:]:
    la, lo, *h = map(float, a.split(",")); h = h[0] if h else 270
    if not os.environ.get("KEEP"):
        if c: c.close()
        c, sc, _ = kt.go(la, lo, SUN); time.sleep(4)
    elif c is None: c, sc = mt.connect()
    sc.ui_visible = False; mt.do("call", "KerbinProbe.hop", f"lat={la:.5f}", f"lon={lo:.5f}", f"height={H}", "speed=0", "heading=270"); time.sleep(10)
    for tag, p, d in (s.split(":") for s in os.environ.get("VIEWS", "air:12:60").split(",")): mt.cam(sc, h, float(p), float(d)); time.sleep(4); mt.do("screenshot", os.path.abspath(f"{out}/{la:.2f}_{lo:.2f}_{tag}.png"))
    if not os.environ.get("QUIET"): print(f"== {la:.3f}, {lo:.3f}", mt.do("call", "KerbinProbe.differ", f"range={os.environ.get('RANGE', 3000)}").strip().replace("\\n", "\n"), flush=True)
if c: c.close()
