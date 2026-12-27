#!/usr/bin/env python3
"""Kerbin as the user looks at it: from a plane a few hundred metres up, a picture every 10 km west of the space center. One save load, then the probe is teleported (KerbinProbe.cs).
  kerbinWest.py build                         compile KerbinProbe into the instance (stopped)
  kerbinWest.py OUT [KM..]                    default 10 20 .. 180; HEIGHT (250), VIEWS = tag:pitch:distance:heading,.. (down:50:60:270)
INSTANCE, PORT, RADIUS (m; 600000 for stock0). Prints the terrain mesh's median colour at each stop. Needs python with kRPC: ~/krpcLab/.venv/bin/python"""
import math, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); INST = os.environ.get("INSTANCE", "kscale1")
if __name__ == "__main__" and sys.argv[1] == "build":
    M, P = os.path.expanduser("~/kspfarm/stockref/KSP_x64_Data/Managed"), os.path.expanduser("~/KSP-Retooled/GameData/ParallaxContinued/Plugins/ParallaxContinued.dll"); D = os.path.expanduser(f"~/kspfarm/minisystem/{INST}/GameData/FarmAgent/Plugins")
    sys.exit(subprocess.run(["csc", "-nologo", "-target:library", "-optimize+", "-unsafe", "-langversion:8", "-nowarn:1701,1702", f"-out:{D}/KerbinProbe.dll", *[f"-r:{M}/{x}.dll" for x in ("Assembly-CSharp", "UnityEngine", "UnityEngine.CoreModule", "UnityEngine.AssetBundleModule")], f"-r:{P}", f"-r:{HERE}/../../GameData/MiniSystem/Plugins/MiniSystemKerbinGround.dll", f"{HERE}/KerbinProbe.cs"]).returncode)
import munTour as mt
R = float(os.environ.get("RADIUS", 1.5e6)); HOME = (-.0972, -74.5577); HEIGHT = float(os.environ.get("HEIGHT", 250)); SHOTS = [(t, *map(float, r)) for t, *r in (s.split(":") for s in os.environ.get("VIEWS", "down:50:60:270").split(","))]


def start(el=35.):
    """The probe on the ground west of the space center, the Sun `el` degrees up in the morning."""
    import re, kerbinTour as kt, stockTour as st
    lo = HOME[1] - 4; text = lambda ut: re.sub(r"(\n\t\t\talt = )[^\n]*", r"\g<1>3000", kt.landed(HOME[0], lo, 3000, ut), count=1)
    c, sc = mt.load("k_west", text(st.UT)); k = sc.bodies["Kerbin"]; day = k.rotational_period; day = 32324. if day > 25000 else 21600.; away = 90 - el; ut = sc.ut + (((kt.sun(sc) - lo - away) % 360) / 360) * day; c.close()
    c, sc = mt.load("k_west", text(ut)); return c, sc


def hop(km, speed=0, height=None, north=0): return mt.do("call", "KerbinProbe.hop", f"lat={HOME[0] + math.degrees(north * 1e3 / R):.5f}", f"lon={HOME[1] - math.degrees(km * 1e3 / R):.5f}", f"height={height or HEIGHT}", f"speed={speed}", "heading=270")


if __name__ == "__main__":
    out = sys.argv[1]; os.makedirs(out, exist_ok=True); c, sc = start(); sc.ui_visible = False
    for km in map(float, sys.argv[2:] or range(10, 181, 10)):
        t = time.time(); hop(km); time.sleep(6)
        for i, (tag, p, d, h) in enumerate(SHOTS): mt.cam(sc, h, p, d); time.sleep(2 if i else 1); mt.do("screenshot", os.path.abspath(f"{out}/w{km:03.0f}_{tag}.png"))
        print(f"{km:.0f} km:", mt.do("call", "KerbinProbe.colour", "radius=800").replace("\n", " "), f"{time.time() - t:.0f} s", flush=True)
    c.close()
