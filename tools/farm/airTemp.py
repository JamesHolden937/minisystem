#!/usr/bin/env python3
"""Every body's air temperature and pressure curves, read out of the running game (mini0, about a minute).
  python3 tools/farm/airTemp.py          the game's own curves, with our MiniSystemAir.cfg held back -> data/live/airTemp.txt, used by tools/kerbin/air.py
  python3 tools/farm/airTemp.py check    with MiniSystemAir.cfg -> logs/temperature/patched.txt, and compares Kerbin with what air.py wants (exit 0 = same)"""
import os, shutil, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); GAME = os.path.expanduser("~/kspfarm/minisystem/mini0"); M = os.path.expanduser("~/kspfarm/stockref/KSP_x64_Data/Managed")
check = sys.argv[1:] == ["check"]; out = f"{ROOT}/logs/temperature/patched.txt" if check else f"{ROOT}/data/live/airTemp.txt"
dll, patch = f"{GAME}/GameData/FarmAgent/Plugins/AirTemp.dll", f"{ROOT}/GameData/MiniSystem/MiniSystemAir.cfg"
subprocess.run(["csc", "-nologo", "-target:library", "-optimize+", "-langversion:8", "-nowarn:1701,1702", f"-out:{dll}", *[f"-r:{M}/{x}.dll" for x in ("Assembly-CSharp", "UnityEngine", "UnityEngine.CoreModule")], f"{HERE}/AirTemp.cs"], check=True)
aside = not check and os.path.exists(patch)
if aside:
    os.rename(patch, patch + ".off")         # the instance links this repo's folder; .off is not read by the game
try:
    code = subprocess.run(["kspfarm", "run", "mini0", "--until", "[AirTemp] written", "--timeout", "420", "--purpose", "air temperature curves"]).returncode
    if code == 0:
        os.makedirs(os.path.dirname(out), exist_ok=True); shutil.move(f"{GAME}/AirTemp.txt", out)
finally:
    os.remove(dll)
    if aside:
        os.rename(patch + ".off", patch)
if check and code == 0:
    sys.path.insert(0, f"{ROOT}/tools/kerbin")
    import air, numpy as np
    rows = {tuple(l.split(",")[:2]): l.strip().split(",")[2:] for l in open(out)}
    base = {tuple(l.split(",")[:2]): l.strip().split(",")[2:] for l in open(f"{ROOT}/data/live/airTemp.txt")}
    d = np.abs(np.array(rows["Kerbin", "latBias"], float) - air.bias(np.arange(91.)))
    other = [k for k in base if k != ("Kerbin", "latBias") and rows.get(k) != base[k]]
    print(f"Kerbin's latitude curve: at most {d.max():.3f} K off what air.py wants, at {d.argmax()} deg; other curves changed: {other or 'none'}")
    code = int(d.max() > .15 or bool(other))
sys.exit(code)
