#!/usr/bin/env python3
"""Can Parallax draw dense forests? Drives ForestTest.cs on a running farm instance (kscale1, started --exclusive).
  forestTest.py build                                  compile ForestTest.dll (with MeshLevel) into the instance (stopped)
  forestTest.py land LAT LON HEADING [VARIANTS]        landed there at mid-morning, paused; every variant there and back again, a picture of each
  forestTest.py fly LAT LON HEADING HEIGHT SPEED [VARIANTS]
VARIANTS: comma list of POP:COVER:RANGEKM:FLAT:NEAR (metres; later ones may be left out; see ForestTest.cs; 0 = stock's settings, -1 = no trees). Results: logs/forestTest/."""
import json, math, os, re, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); OUT = f"{ROOT}/logs/forestTest"; os.makedirs(OUT, exist_ok=True)
NAME = os.environ.get("INSTANCE", "kscale1"); PORT = int(os.environ.get("PORT", 50220))
cmd, *a = sys.argv[1:]
if cmd == "build":
    M = os.path.expanduser("~/kspfarm/stockref/KSP_x64_Data/Managed"); P = os.path.expanduser("~/KSP-Retooled/GameData/ParallaxContinued/Plugins/ParallaxContinued.dll")
    dll = os.path.expanduser(f"~/kspfarm/minisystem/{NAME}/GameData/FarmAgent/Plugins/ForestTest.dll")
    sys.exit(subprocess.run(["csc", "-nologo", "-target:library", "-optimize+", "-langversion:8", "-nowarn:1701,1702", f"-out:{dll}", *[f"-r:{M}/{x}.dll" for x in ("Assembly-CSharp", "UnityEngine", "UnityEngine.CoreModule")], f"-r:{P}", f"{HERE}/ForestTest.cs", f"{HERE}/MeshLevel.cs"]).returncode)
sys.path.insert(0, HERE)
import krpc
import stockTour as st


def do(*x):
    r = subprocess.run(["kspfarm", "do", NAME, *x], capture_output=True, text=True)
    if r.returncode: sys.exit(f"kspfarm do {x}: {r.stdout}{r.stderr}")
    return r.stdout


def load(la, lo, alt, ut):
    s = st.HEAD + st.orbit(st.probe(), 1500e3, 0, 1) + st.TAIL
    for k, v in (("lat", la), ("lon", lo), ("alt", alt)): s, n = re.subn(rf"\n(\t\t\t){k} = [^\n]*", rf"\n\g<1>{k} = {v}", s, count=1); assert n
    if ut: s = re.sub(r"(\n\t\tUT = )[\d.]+", rf"\g<1>{ut}", s, count=1)
    open(f"{OUT}/f_test.sfs", "w").write(s); subprocess.run(["kspfarm", "save", "push", OUT, NAME], check=True, capture_output=True); do("load", "default/f_test", "scene=flight")
    c = krpc.connect(name="forestTest", address="127.0.0.1", port=PORT); return c, c.space_center


def sunlon(sc): p = sc.bodies["Sun"].position(sc.bodies["Kerbin"].reference_frame); return math.degrees(math.atan2(p[2], p[0]))


la, lo, head = map(float, a[:3]); rest = a[3:]; hold = [float(rest.pop(0)) for _ in range(2)] if cmd == "fly" else None
todo = [tuple(float(x) for x in v.split(":")) for v in (rest[0] if rest else "0,-1,10:1:10.5,40:1:10.5").split(",")]
c, sc = load(la, lo, 3000, None); k = sc.bodies["Kerbin"]; h = k.surface_height(la, lo); t0, s0 = sc.ut, sunlon(sc)
want = lo + 40; day = 32324.0; ut = t0 + ((s0 - want) % 360) / 360 * day        # Sun 40 deg east of the place: mid-morning
c.close(); c, sc = load(la, lo, h + 1, ut); k = sc.bodies["Kerbin"]; time.sleep(5)
v = sc.active_vessel; print(f"ground {h:.0f} m, biome {v.biome}, {v.situation}, Sun {(sunlon(sc) - lo + 180) % 360 - 180:.0f} deg east", flush=True)
m = sc.camera; m.mode = type(m.mode).free; m.heading, m.pitch, m.distance = head, 14, 600
if cmd == "fly": do("call", "MeshLevel.fly", f"height={hold[0]}", f"speed={hold[1]}", f"heading={head}"); time.sleep(3); m.distance = 40; m.pitch = 12
else: c.krpc.paused = True
sc.ui_visible = False
for i, t in enumerate(todo + todo[::-1]):
    pop, cover, rng, flat, near = t + (0, 1, 10.5, 0, 0)[len(t):]
    r = dict(l.split("=", 1) for l in do("call", "ForestTest.run", f"pop={pop:.0f}", f"cover={cover:.0f}", f"range={rng * 1e3}", f"flat={flat}", f"near={near}", "cap=250000", "settle=6", "secs=3").split() if "=" in l); r.update(mode=cmd, pop=pop, cover=cover, rng=rng, flat=flat, near=near, go=i, lat=la, lon=lo)
    if cmd == "fly": r.update(height=v.flight(k.reference_frame).surface_altitude, speed=v.flight(k.reference_frame).speed); assert r["speed"] > 100, "the craft does not fly"
    open(f"{OUT}/results.jsonl", "a").write(json.dumps(r) + "\n")
    print(f"pop {pop:.0f} cover {cover:.0f} range {rng} km flat {flat:.0f} near {near:.0f}: median {r['median']} p99 {r['p99']} worst {r['worst']} cpu {r['cpu']} gpu {r['gpu']} ms; " + "; ".join(f"{q[7:]} {re.sub('of[0-9]+', '', r[q])}" for q in sorted(r) if "Tree" in q), flush=True)
    if i < len(todo): do("screenshot", f"{OUT}/{cmd}_{pop:.0f}_{cover:.0f}_{rng:.0f}_{flat:.0f}.png")
if cmd == "fly": do("call", "MeshLevel.fly", "height=0")
else: c.krpc.paused = False
c.close()
