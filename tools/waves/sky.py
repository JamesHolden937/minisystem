"""sky.py NAME: Natural Weather (Fair, Storm) against our weather on EVE's clouds: near the ground, above the clouds, orbit; with cost. logs/waves/sky_NAME.jpg"""
import sys, time, os, subprocess, importlib.util as U; s = U.spec_from_file_location("trysea", os.path.dirname(os.path.abspath(__file__)) + "/try.py"); A = U.module_from_spec(s); s.loader.exec_module(A); L, S, O = A.L, A.S, A.O
C = os.environ.get("NWCLASS", "NaturalWeather.Weather.") ; v = sys.argv[1]; V = dict(ground=(20, 2, 60), above=(9000, 12, 60), mid=(3000, 0, 60), orbit=None)[v]
if V: S.go("coast", h=V[0], el=30, pitch=V[1], dist=V[2], settle=2)
else: L.light("hold", height=0); L.call("GpuProbe.orbit", body="Kerbin", alt=150000); time.sleep(5); L.call("GpuProbe.cam", pitch=.9, hdg=1., dist=60)
f = []
for n, on, ch in (("ours", 0, 0), ("fair", 1, 2), ("storm", 1, 6)):
    L.put(C + "On.Value", str(bool(on))); L.put(C + "Chosen.Value", str(ch)); time.sleep(14 if on else 6); p = f"{O}sky_{v}_{n}.png"; L.shot(p); L.cost(f"sky {v} {n}", 2); f.append(p)
subprocess.run(["ffmpeg", "-y", "-v", "error", *sum((["-i", p] for p in f), []), "-filter_complex", "[0]scale=1120:-1[a];[1]scale=1120:-1[b];[2]scale=1120:-1[c];[a][b][c]vstack=3", f"{O}sky_{v}.jpg"], check=True)
