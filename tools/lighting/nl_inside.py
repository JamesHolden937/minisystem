"""Natural Light off/on in the cockpit by day, at the space center by night and in the VAB: nl_inside.jpg"""
import time, subprocess, lightLab as L, tour_views as V, nl
o = L.LAB + "/tour/"; f = []
def pair(n):
    for m in ("off", "on"): nl.mode(m); time.sleep(4); p = f"{o}nl_{n}_{m}.png"; L.shot(p); L.cost(f"nl {n} {m}", 2); f.append(p)
V.sun(40); print(L.light("iva")); time.sleep(3); pair("iva"); L.light("iva", on=0); V.sun(-25, 0); L.do("scene", name="SPACECENTER"); time.sleep(8); pair("ksc")
L.do("editor", craft="Heavy Shuttle", facility="VAB"); time.sleep(6); pair("vab"); n = len(f)
subprocess.run(["ffmpeg", "-y", "-v", "error", *sum((["-i", p] for p in f), []), "-filter_complex", "".join(f"[{i}]scale=1000:-1[a{i}];" for i in range(n)) + "".join(f"[a{i}]" for i in range(n)) + f"xstack=inputs={n}:layout=" + "|".join(f"{1000 * (i % 2)}_{562 * (i // 2)}" for i in range(n)), o + "nl_inside.jpg"])
