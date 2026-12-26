#!/usr/bin/env python3
"""Woods dry and soaked (KerbinProbe.wet), the canopy beside Parallax's trees: kerbinWet.py OUT LAT,LON,HEADING. One place, pictures dry, wet, and wet with single trees to 6 km instead of the canopy. HEIGHT (300), PITCH (12), SUN (35).
SET = tag:name=value+name=value,.. : more soaked pictures with these numbers of the effect's shader, with canopy and with trees alone."""
import os, sys, time
import munTour as mt, kerbinTour as kt
out = sys.argv[1]; os.makedirs(out, exist_ok=True); la, lo, h = map(float, sys.argv[2].split(",")); c, sc, _ = kt.go(la, lo, float(os.environ.get("SUN", 35))); sc.ui_visible = False; time.sleep(3)
mt.do("call", "KerbinProbe.hop", f"lat={la}", f"lon={lo}", f"height={os.environ.get('HEIGHT', 300)}", "speed=0"); mt.cam(sc, h, float(os.environ.get("PITCH", 12)), 60); time.sleep(9)
shot = lambda n: mt.do("screenshot", os.path.abspath(f"{out}/{n}.png"))
print(mt.do("call", "KerbinProbe.wet", "level=0").strip()); time.sleep(1); shot("dry"); mt.do("call", "KerbinProbe.wet", "level=1"); time.sleep(1); shot("wet"); mt.do("call", "KerbinProbe.far", "canopy=0", "range=6000"); time.sleep(3); mt.do("call", "KerbinProbe.wet", "level=1"); time.sleep(1); shot("wetTrees"); mt.do("call", "KerbinProbe.far")
for one in filter(None, os.environ.get("SET", "").split(",")):
    tag, sets = one.split(":"); was = []
    for q in sets.split("+"): n, v = q.split("="); r = mt.do("call", "KerbinProbe.wet", f"set={n}", f"value={v}").strip(); print(tag, r); was.append((n, r.split()[-1]))
    mt.do("call", "KerbinProbe.wet", "level=1"); time.sleep(1); shot(tag)
    for n, v in was: mt.do("call", "KerbinProbe.wet", f"set={n}", f"value={v}")
import subprocess
MEASURE = "import sys, numpy as np; from PIL import Image\nfor n in sys.argv[1:]: l = np.asarray(Image.open(n).convert('RGB')).astype(float)[250:].mean(-1); print(n.split('/')[-1], f'{(l > 2.2 * np.median(l) + 12).mean() * 100:.2f} % of the wood far brighter than the rest')"
names = ["wet", "wetTrees"]
if os.environ.get("TILT"): mt.do("call", "KerbinProbe.far", "canopy=0", "range=6000"); time.sleep(2)
for t in filter(None, os.environ.get("TILT", "").split(",")): print(mt.do("call", "KerbinProbe.tilt", f"ny={t}").strip()); mt.do("call", "KerbinProbe.wet", "level=1"); time.sleep(1); shot("tilt" + t); names.append("tilt" + t)
c.close(); subprocess.run([f"{kt.ROOT}/.venv/bin/python", "-c", MEASURE, *(f"{out}/{n}.png" for n in names)])
