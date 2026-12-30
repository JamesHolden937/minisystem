"""The eye's limits against black space, planet out of view, and at a night launch: logs/lighting/tour/eye_space.jpg (columns: Sun on the craft from the side, low over the dark side, night launch; rows: installed, new)"""
import sys, os, time, math, subprocess, lightLab as L, tour_views as V
os.environ.setdefault("EYE", ".3x3.2 .6x6"); import eye; o = eye.o; f = []
def two(n):
    for q in eye.KEYS: L.light("profile", file=eye.profile(q), fixed=1); time.sleep(1.2); p = f"{o}eyes_{n}_{len(f)}.png"; L.shot(p); f.append(p); print(n, q, eye.numbers(p), flush=True)
if "launch" in sys.argv: V.sun(-25, 0); V.cam(4, 140, 90); L.call("GpuProbe.go"); time.sleep(4); two("launch")
V.go("orbit"); V.cam(-60, 60, 40); two("space"); V.cam(-60, 240, 25); two("space2")
n = len(f); r = len(eye.KEYS)
subprocess.run(["ffmpeg", "-y", "-v", "error", *sum((["-i", p] for p in f), []), "-filter_complex", "".join(f"[{i}]scale=800:-1[a{i}];" for i in range(n)) + "".join(f"[a{i}]" for i in range(n)) + f"xstack=inputs={n}:layout=" + "|".join(f"{800 * (i // r)}_{450 * (i % r)}" for i in range(n)), o + "eye_space.jpg"])
