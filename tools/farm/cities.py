#!/usr/bin/env python3
"""What stands on Kerbin's surface in the running game, and how high the ground lies round the space center (mini0, about a minute) -> logs/cities/<label>.{txt,f32}.   cities.py LABEL
The f32 is 400 x 400, a point every 50 m, row 0 = south, the space center in the middle."""
import os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); GAME = os.path.expanduser("~/kspfarm/minisystem/mini0"); M = os.path.expanduser("~/kspfarm/stockref/KSP_x64_Data/Managed")
dll, out = f"{GAME}/GameData/FarmAgent/Plugins/Cities.dll", f"{ROOT}/logs/cities"; os.makedirs(out, exist_ok=True)
subprocess.run(["csc", "-nologo", "-target:library", "-optimize+", "-langversion:8", "-nowarn:1701,1702", f"-out:{dll}", *[f"-r:{M}/{x}.dll" for x in ("Assembly-CSharp", "UnityEngine", "UnityEngine.CoreModule")], f"{HERE}/Cities.cs"], check=True)
try:
    code = subprocess.run(["kspfarm", "run", "mini0", "--until", "[Cities] written", "--timeout", "420", "--purpose", "what stands on Kerbin"]).returncode
    if code == 0:
        for a, b in (("Cities.txt", "txt"), ("CitiesGround.f32", "f32")): shutil.move(f"{GAME}/{a}", f"{out}/{sys.argv[1]}.{b}")
finally: os.remove(dll)
sys.exit(code)
