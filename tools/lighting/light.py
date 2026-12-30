"""light.py VIEW[:SUN][/PITCH,HEADING,DIST]..: our light plugin from one spot: off, contact shadows, bounce, both, (bounce alone, cover alone); logs/lighting/tour/li_VIEW.jpg, with cost. MODES=.. picks some."""
import os, sys, time, subprocess, lightLab as L, scout as S, tour_views as V
P = "MiniSystem.Lights."; o = L.LAB + "/tour/"; ALL = dict(off=(0, 0, 0), again=(0, 0, 0), contact=(1, 0, 0), bounce=(0, 1, 0), both=(1, 1, 0), light=(0, 1, 1), cover=(0, 1, 2)); M = os.environ.get("MODES", "off contact bounce both light cover").split()
def grey(p): return subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-vf", "scale=480:270,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
def mode(m): c, b, s = ALL[m]; L.put(P + "Contact", str(bool(c))); L.put(P + "Bounce", str(bool(b))); L.put(P + "Show", str(s))
if __name__ == "__main__":
    for a in sys.argv[1:]:
        a, _, c = a.partition("/"); v, _, e = a.partition(":"); (V.go(v) if v in V.LAND or v in V.PAD or v == "orbit" else S.go(v, el=float(e or 35), settle=4)); f = []
        if e: V.sun(float(e)); time.sleep(1)
        if c: V.cam(*map(float, c.split(",")))
        for m in M:
            mode(m); time.sleep(1.5); p = f"{o}li_{v}_{m}.png"; L.shot(p); f.append(p)
            now = grey(p); was = was if f[:-1] else now; print(f"{a} {m}: mean {sum(now) / len(now):.1f}, differs from the first by {sum(abs(x - y) for x, y in zip(now, was)) / len(now):.2f} of 255, a twentieth by more than {sorted(abs(x - y) for x, y in zip(now, was))[len(now) * 19 // 20]}", flush=True)
            if m in ("off", "contact", "bounce", "both"): L.cost(f"li {v} {m}", 2)
        n = len(f); subprocess.run(["ffmpeg", "-y", "-v", "error", *sum((["-i", p] for p in f), []), "-filter_complex", "".join(f"[{i}]scale=1200:-1[a{i}];" for i in range(n)) + "".join(f"[a{i}]" for i in range(n)) + f"xstack=inputs={n}:layout=" + "|".join(f"{1200 * (i % 2)}_{675 * (i // 2)}" for i in range(n)), f"{o}li_{v}.jpg"])
    mode("both")
