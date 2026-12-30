"""The look before and after a change of its profile, exposure live: python3 beforeafter.py OLD.cfg NEW.cfg -> logs/lighting/tour/ba.jpg (old left). Craft on the pad: start.py first"""
import os, sys, time, subprocess, lightLab as L, tour_views as V
looks = sys.argv[1:3]; sys.argv[1:] = []; import eye      # eye.py runs its own test if it sees arguments
o = L.LAB + "/tour/"; f = []
for v in os.environ.get("VIEWS", "storm dusk night").split():
    if v == "dusk": V.go("close"); V.sun(6)
    else: V.go(v)
    for n, c in zip(("old", "new"), looks): L.light("profile", file=c); time.sleep(7); p = f"{o}ba_{v}_{n}.png"; L.shot(p); f.append(p); print(v, n, eye.numbers(p), L.call("GpuProbe.get", path="MiniSystem.Eye.Now"), flush=True)
n = len(f); subprocess.run(["ffmpeg", "-y", "-v", "error", *sum((["-i", p] for p in f), []), "-filter_complex", "".join(f"[{i}]scale=1000:-2[a{i}];" for i in range(n)) + "".join(f"[a{i}]" for i in range(n)) + f"xstack=inputs={n}:layout=" + "|".join(f"{1000 * (i % 2)}_{562 * (i // 2)}" for i in range(n)), o + "ba.jpg"])
