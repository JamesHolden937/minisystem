#!/usr/bin/env python3
"""Every body's air temperature curves, read out of the running game (mini0, about a minute) -> data/live/airTemp.txt. Used by tools/kerbin/air.py.  python3 tools/farm/airTemp.py"""
import os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); GAME = os.path.expanduser("~/kspfarm/minisystem/mini0"); M = os.path.expanduser("~/kspfarm/stockref/KSP_x64_Data/Managed")
dll = f"{GAME}/GameData/FarmAgent/Plugins/AirTemp.dll"
subprocess.run(["csc", "-nologo", "-target:library", "-optimize+", "-langversion:8", "-nowarn:1701,1702", f"-out:{dll}", *[f"-r:{M}/{x}.dll" for x in ("Assembly-CSharp", "UnityEngine", "UnityEngine.CoreModule")], f"{HERE}/AirTemp.cs"], check=True)
try:
    code = subprocess.run(["kspfarm", "run", "mini0", "--until", "[AirTemp] written", "--timeout", "420", "--purpose", "air temperature curves"]).returncode
    if code == 0:
        shutil.move(f"{GAME}/AirTemp.txt", f"{HERE}/../../data/live/airTemp.txt")
finally:
    os.remove(dll)
sys.exit(code)
