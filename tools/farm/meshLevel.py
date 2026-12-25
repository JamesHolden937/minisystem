#!/usr/bin/env python3
"""Does a finer terrain mesh cost frame time on the Mun? Drives MeshLevel.cs on a running farm instance (kscale1).
  meshLevel.py build                          compile MeshLevel.dll into the instance (stopped)
  meshLevel.py land NAME LAT LON HEADING [LEVELS [ROCKS [SHOTDIR]]]    landed there, paused; every level there and back again (9,10,..,10,9)
  meshLevel.py fly NAME LAT LON HEADING HEIGHT SPEED [LEVELS [ROCKS]]  flying over the ground from there, not paused
LEVELS like 9,10,11,12,13; ROCKS same (as many per km2 as the installed config gives) or scaled (Parallax's fixed number per quad: 4x per level).
Resolution: the instance's own (`kspfarm set NAME --res 3840x2160`, restart); Results are printed and added to logs/meshLevel/results.jsonl."""
import json, math, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); OUT = f"{ROOT}/logs/meshLevel"; os.makedirs(OUT, exist_ok=True)
cmd, *a = sys.argv[1:]
if cmd == "build":
    M = os.path.expanduser("~/kspfarm/stockref/KSP_x64_Data/Managed"); P = os.path.expanduser("~/KSP-Retooled/GameData/ParallaxContinued/Plugins/ParallaxContinued.dll")
    dll = os.path.expanduser(f"~/kspfarm/minisystem/{os.environ.get('INSTANCE', 'kscale1')}/GameData/FarmAgent/Plugins/MeshLevel.dll")
    sys.exit(subprocess.run(["csc", "-nologo", "-target:library", "-optimize+", "-langversion:8", "-nowarn:1701,1702", f"-out:{dll}", *[f"-r:{M}/{x}.dll" for x in ("Assembly-CSharp", "UnityEngine", "UnityEngine.CoreModule")], f"-r:{P}", f"{HERE}/MeshLevel.cs"]).returncode)
sys.path.insert(0, HERE)
import munTour as mt
name = a[0]; la, lo, head = map(float, a[1:4]); rest = a[4:]; fly = cmd == "fly"; hold = [float(rest.pop(0)) for _ in range(2)] if fly else None
levels = [int(x) for x in (rest[0] if rest else "9,10,11,12,13").split(",")]; rocks = rest[1] if len(rest) > 1 else "same"; shots = rest[2] if len(rest) > 2 else None
call = lambda what, **k: dict(l.split("=", 1) for l in mt.do("call", f"MeshLevel.{what}", *[f"{x}={y}" for x, y in k.items()]).split() if "=" in l)
ut, sla, slo, rate = mt.clock(); x = (math.sin(math.radians(20)) - math.sin(math.radians(la)) * math.sin(math.radians(sla))) / (math.cos(math.radians(la)) * math.cos(math.radians(sla)))
t = ut + ((lo + math.degrees(math.acos(max(-1, min(1, x)))) - slo) / rate) % (360 / abs(rate)); h = float(mt.offline(mt.np.array([la]), mt.np.array([lo]))[0])
c, sc = mt.load("m_mesh", mt.landed(la, lo, h + 1, t)); time.sleep(4); np = mt.np
back = np.linspace(0.1, 1.1, 24) * 40; dn, de = -math.cos(math.radians(head)), -math.sin(math.radians(head)); g = mt.offline(la + np.degrees(back * dn / mt.R), lo + np.degrees(back * de / mt.R / math.cos(math.radians(la))))
mt.cam(sc, head, max(16, float(np.degrees(np.arctan2(g - h + 6, back)).max())) if not fly else 12, 40)        # the camera does not mind standing inside a hill
if fly: call("fly", height=hold[0], speed=hold[1], heading=head); time.sleep(3)
else: c.krpc.paused = True
sc.ui_visible = False        # the UI costs 1 ms a frame, and a screenshot would hide it half way through
for i, n in enumerate(levels + levels[::-1]):
    r = call("run", level=n, rocks=rocks, settle=4 if not fly else 5, secs=4); r.update(place=name, mode=cmd, level=n, rocks=rocks, go=i)
    open(f"{OUT}/results.jsonl", "a").write(json.dumps(r) + "\n")
    print(f"{name} {cmd} L{n} rocks {rocks}: median {r['median']} mean {r['mean']} p99 {r['p99']} worst {r['worst']} ms, cpu {r['cpu']} gpu {r['gpu']}, >16.7: {r['over16']}/{r['frames']}; quads {r['quads']} ({r['visible']} seen), points {r['spacing']} m apart; {r['screen']} h {r['height']} v {r['speed']}", flush=True)
    if shots and i < len(levels): os.makedirs(shots, exist_ok=True); mt.snap(sc, f"{shots}/{name}_L{n}_{rocks}.png", 0.5)
if fly: call("fly", height=0)
else: c.krpc.paused = False
c.close()
