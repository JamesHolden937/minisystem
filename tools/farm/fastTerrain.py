#!/usr/bin/env python3
"""What does terrain at full detail cost at speed? Flies the probe west over the woods with BurstPQS's speed limit lifted or not, and gives frame times and wooded quads without trees.
  fastTerrain.py build                  FastTerrain.dll and KerbinProbe.dll into the instance (stopped)
  fastTerrain.py [BUDGET:SPEED:KM ..]    BUDGET ms a frame for the terrain (KerbinSpeed.cs: 5); 0 = BurstPQS's own rule; HEIGHT (600), SECS (12). One save load each, so that no quad is left over from the run before"""
import os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); os.environ.setdefault("HEIGHT", "600"); SECS = float(os.environ.get("SECS", 12)); INST = os.environ.get("INSTANCE", "kscale1")
if sys.argv[1:] == ["build"]:
    M, G, D = os.path.expanduser("~/kspfarm/stockref/KSP_x64_Data/Managed"), os.path.expanduser("~/KSP-Retooled/GameData"), os.path.expanduser(f"~/kspfarm/minisystem/{INST}/GameData/FarmAgent/Plugins")
    subprocess.run(["csc", "-nologo", "-target:library", "-optimize+", "-langversion:8", "-nowarn:1701,1702", f"-out:{D}/FastTerrain.dll", *[f"-r:{M}/{x}.dll" for x in ("Assembly-CSharp", "UnityEngine", "UnityEngine.CoreModule")], f"-r:{G}/000_Harmony/0Harmony.dll", f"-r:{HERE}/../../GameData/MiniSystem/Plugins/MiniSystemKerbinGround.dll", f"-r:{HERE}/../../GameData/MiniSystem/Plugins/MiniSystemKerbinTrees.dll", f"-r:{G}/Kopernicus/Plugins/Kopernicus.dll", f"-r:{G}/Kopernicus/Plugins/Kopernicus.Parser.dll", "-r:/usr/lib/mono/4.8-api/Facades/netstandard.dll", f"{HERE}/FastTerrain.cs"], check=True)
    sys.exit(subprocess.run([sys.executable, f"{HERE}/kerbinWest.py", "build"]).returncode)
import munTour as mt, kerbinWest as kw
for run in sys.argv[1:]:
    t0 = time.time(); step = lambda s: print(f"   {time.time() - t0:.0f} s {s}", file=sys.stderr, flush=True); budget, speed, km = map(float, run.split(":")); c, sc = kw.start(); step("loaded"); sc.ui_visible = False
    said = mt.do("call", "FastTerrain.limit", f"budget={budget}").strip(); kw.hop(km, north=38.6); mt.cam(sc, 270, 10, 60); time.sleep(5); step("there"); kw.hop(km, speed, north=38.6); time.sleep(float(os.environ.get("WAIT", 8))); step(f"flying {sc.active_vessel.flight(sc.active_vessel.orbit.body.reference_frame).speed:.0f} m/s, {sc.active_vessel.flight().surface_altitude:.0f} m up")
    print(f"== {run} {said}\n  ", mt.do("call", "FastTerrain.time", f"secs={SECS:.0f}").strip(), "\n  ", mt.do("call", "KerbinProbe.cover", "secs=4", "range=2200").strip().replace("\\n", " | ")[:260], flush=True); c.close()
