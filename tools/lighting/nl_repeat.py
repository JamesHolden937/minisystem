"""Natural Light alternating on/off: cockpit brightness (mean of the upper half) and cost over the mountains"""
import time, subprocess, lightLab as L, tour_views as V, nl
def mean(p): return sum(b := subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-vf", "crop=iw:ih/2:0:0,scale=64:18,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout) / len(b)
V.sun(40); L.light("iva"); time.sleep(6)
for i, m in enumerate(("on", "off", "on", "off")): nl.mode(m); time.sleep(3); p = f"{L.LAB}/tour/nl_rep_{i}{m}.png"; L.shot(p); print("iva", m, round(mean(p), 1), flush=True)
L.light("iva", on=0); V.go("side")
for m in ("off", "on", "off", "on", "off", "on"): nl.mode(m); time.sleep(2); L.cost("side repeat " + m, 4)
