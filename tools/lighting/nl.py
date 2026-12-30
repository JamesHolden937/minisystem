"""nl.py VIEW..: Natural Light off, on (its film look off: our Natural grades), on with its film look, from the same spot, with cost; logs/lighting/tour/nl_VIEW.jpg."""
import sys, time, subprocess, lightLab as L, tour_views as V
P = "NaturalLight.Daylight."; o = L.LAB + "/tour/"; MODES = dict(off=(0, 0), on=(1, 0), film=(1, 1))
def mode(m): a, f = MODES[m]; L.put(P + "on.Value", str(bool(a))); L.put(P + "Filmed.Value", str(bool(f)))
if __name__ == "__main__":
    for v in sys.argv[1:]:
        V.go(v)
        for m in MODES: mode(m); time.sleep(4); L.shot(f"{o}nl_{v}_{m}.png"); L.cost(f"nl {v} {m}", 2)
        subprocess.run(["ffmpeg", "-y", "-v", "error", *sum((["-i", f"{o}nl_{v}_{m}.png"] for m in MODES), []), "-filter_complex", "[0]scale=1000:-1[a];[1]scale=1000:-1[b];[2]scale=1000:-1[c];[a][b][c]vstack=3", f"{o}nl_{v}.jpg"])
    mode("on")
