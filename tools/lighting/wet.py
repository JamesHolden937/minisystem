"""EVE's wet ground at the pad in the storm: how wet over time, then drawn on and off, by day and night: logs/lighting/tour/wet.jpg"""
import sys, time, subprocess, lightLab as L, tour_views as V
o = L.LAB + "/tour/"; f = []; t0 = time.time()
V.go("storm"); V.cam(14, 200, 40); T = time.time()
while time.time() - T < 25: print(f"{time.time() - T:3.0f} s", [x.split(" | ")[-1] for x in L.light("wet").replace(" rain", "\nrain").replace(" wetness", "\nwetness").split("\n")], flush=True); time.sleep(10)
L.light("wet", file=o + "wetmap.png")
for v, c in (("storm", (14, 200, 40)), ("low", (4, 200, 40))):
    V.cam(*c)
    for on in (1, 0): print(v, on, L.light("wet", on=on).split("\n")[0]); time.sleep(3); p = f"{o}wet_{v}{on}.png"; L.shot(p); L.cost(f"wet {v} {on}", 2); f.append(p)
    L.light("wet", on=1)
subprocess.run(["ffmpeg", "-y", "-v", "error", *sum((["-i", p] for p in f), []), "-filter_complex", "".join(f"[{i}]crop=iw:ih*.6:0:ih*.4,scale=1200:-1[a{i}];" for i in range(4)) + "[a0][a1]hstack[x];[a2][a3]hstack[y];[x][y]vstack", o + "wet.jpg"])
