"""eye.py VIEW[:SUN]..: the look Natural with other limits for its eye (EYE="KEYxMOST[xLOWxHIGH] ..": LOW, HIGH = percent of the picture it looks at; KEY = linear brightness below which it opens, MOST = how far), from one spot: logs/lighting/tour/eye_VIEW.jpg, top to bottom EYE; prints median, darkest tenth, white share"""
import sys, re, time, math, subprocess, lightLab as L, tour_views as V
import os; KEYS = [tuple(map(float, x.split("x"))) for x in os.environ.get("EYE", ".3x3.2 .6x3.2 .3x6 .6x6").split()]; src = open(L.H + "/minisystem/GameData/MiniSystem/MiniSystem-Natural.cfg").read(); o = L.LAB + "/tour/"
def profile(q):
    k, most, *lo = q
    p = f"{o}eye_{k}_{most}_{lo}.cfg"; s = re.sub(r"Filtering = \S+", f"Filtering = {lo[0]:.0f},{lo[1]:.0f}", src) if lo else src
    for n, x in (("MinLuminance", math.log2(k / most)), ("MaxLuminance", math.log2(k)), ("KeyValue", k)): s = re.sub(rf"{n} = \S+", f"{n} = {x:.3f}", s)
    open(p, "w").write(s); return p
def numbers(p):
    b = sorted(subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-vf", "scale=320:180,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout); n = len(b); return f"median {b[n // 2]:3d}  dark tenth {b[n // 10]:3d}  95% {b[n * 95 // 100]:3d}  white {100 * sum(x > 250 for x in b) / n:.1f} %"
for a in sys.argv[1:]:
    v, _, e = a.partition(":"); V.go(v); f = []
    if e: V.sun(float(e)); time.sleep(2)
    for q in KEYS: L.light("profile", file=profile(q), fixed=1); time.sleep(1.5); p = f"{o}eye_{v}{e}_{"_".join(map(str, q))}.png"; L.shot(p); f.append(p); print(f"{a:10s} key {q[0]:.2f} most {q[1]:.1f} {q[2:]}  {numbers(p)}", flush=True)
    n = len(f); subprocess.run(["ffmpeg", "-y", "-v", "error", *sum((["-i", p] for p in f), []), "-filter_complex", "".join(f"[{i}]scale=640:-1[a{i}];" for i in range(n)) + "".join(f"[a{i}]" for i in range(n)) + f"vstack={n}", f"{o}eye_{v}{e}.jpg"])
