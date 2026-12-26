#!/usr/bin/env python3
"""Do woods vanish as one flies towards them? Flies the probe west over the woods and counts, frame by frame, terrain quads with wood where the canopy has given way but no trees stand (KerbinProbe.cover).
  kerbinHoles.py OUT KM NORTH_KM [SPEED..]      SPEED m/s, default 200 400 480 700; HEIGHT (250), SECS (20), PHOTOS pictures a second apart per speed (4), VIEW = pitch:distance:heading (10:60:270)
Needs the probe: INSTANCE=kscale1 tools/farm/kerbinWest.py build. REGROW=1 also says what the holes hold and whether placing the trees again closes them. KEEP=1 uses the flight that is loaded."""
import os, sys, time
import munTour as mt, kerbinWest as kw
out, km, north = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); os.makedirs(out, exist_ok=True); p, d, h = map(float, os.environ.get("VIEW", "10:60:270").split(":"))
c, sc = mt.connect() if os.environ.get("KEEP") else kw.start()
sc.ui_visible = False
for speed in map(float, sys.argv[4:] or "200 400 480 700".split()):
    kw.hop(km, north=north); mt.cam(sc, h, p, d); time.sleep(6); kw.hop(km, speed, north=north); time.sleep(4)
    print(f"== {speed:.0f} m/s", mt.do("call", "KerbinProbe.cover", f"secs={os.environ.get('SECS', 20)}", f"range={os.environ.get('RANGE', 2200)}").strip().replace("\\n", "\n"), flush=True)
    if os.environ.get("REGROW"): print(mt.do("call", "KerbinProbe.regrow", f"range={os.environ.get('RANGE', 2200)}").strip().replace("\\n", "\n"), flush=True)
    for i in range(int(os.environ.get("PHOTOS", 4))): mt.do("screenshot", os.path.abspath(f"{out}/v{speed:.0f}_{i}.png")); time.sleep(.5)
kw.hop(km, north=north); c.close()
