"""rtlook.py VIEW..: KSP Ray Tracer as its author means it (its own camera look on, ray tracing) beside the game without it: rtlook.jpg"""
import sys, time, subprocess, lightLab as L, tour_views as V, rt
o = L.LAB + "/tour/"; f = []
for v in sys.argv[1:]:
    V.go(v)
    for m, c in (("off", False), ("ray", True)): L.put(rt.P + "CinematicEnabled", str(c)); rt.mode(m); time.sleep(5); p = f"{o}rtlook_{v}_{m}.png"; L.shot(p); L.cost(f"rtlook {v} {m}", 2); f.append(p)
L.put(rt.P + "CinematicEnabled", "False"); n = len(f)
subprocess.run(["ffmpeg", "-y", "-v", "error", *sum((["-i", p] for p in f), []), "-filter_complex", "".join(f"[{i}]scale=1000:-1[a{i}];" for i in range(n)) + "".join(f"[a{i}]" for i in range(n)) + f"xstack=inputs={n}:layout=" + "|".join(f"{1000 * (i % 2)}_{562 * (i // 2)}" for i in range(n)), o + "rtlook.jpg"])
