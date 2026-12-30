"""rtset.py VIEW [k=v ..] "LABEL k=v .." ..: Ray tracing mode with other settings, from one spot. First a shot without, then the mod's defaults, then each set. Extra k=v before the sets: pitch, dist, hdg, el."""
import sys, time, math, subprocess, lightLab as L, scout as S, rt, tour_views as V
P = rt.P; DEF = dict(PlanetSurfaces=True, GIReflections=1, GIAmbientReplace=1, GIRangeKm=3, GIStrength=1, GIEnvIntensity=1, GIFireflyMax=4, GIWetSurfaces=True, TracedShadows=True, GIProbes=True, GIBuildBudget=150000)
v = sys.argv[1]; pre = dict(a.split("=") for a in sys.argv[2:] if "=" in a and " " not in a); sets = [a.split() for a in sys.argv[2:] if " " in a]
L.put(P + "CinematicEnabled", "False"); el = float(pre.pop("el", V.LAND.get(v, (30,))[0])); hdg = pre.pop("hdg", None); kw = {k: float(x) for k, x in pre.items()}
S.go(v, el=el, settle=4, **kw)
if hdg: L.call("GpuProbe.cam", pitch=math.radians(kw.get("pitch", 6)), hdg=math.radians(float(hdg)), dist=kw.get("dist", 90)); time.sleep(2)
f = []
def take(n): p = f"{L.LAB}/tour/set_{v}_{n}.png"; time.sleep(3); L.shot(p); L.cost(f"set {v} {n}", 2); f.append(p)
rt.mode("off"); take("off"); rt.mode("ray")
for s in [["default"]] + sets:
    for k, x in {**DEF, **dict(a.split("=") for a in s[1:])}.items(): L.put(P + k, str(x))
    take(s[0])
for k, x in DEF.items(): L.put(P + k, str(x))
n = len(f); subprocess.run(["ffmpeg", "-y", "-v", "error", *sum((["-i", p] for p in f), []), "-filter_complex", "".join(f"[{i}]scale=1000:-1[a{i}];" for i in range(n)) + "".join(f"[a{i}]" for i in range(n)) + f"xstack=inputs={n}:fill=black:layout=" + "|".join(f"{1000 * (i % 2)}_{562 * (i // 2)}" for i in range(n)), f"{L.LAB}/tour/set_{v}.jpg"])
