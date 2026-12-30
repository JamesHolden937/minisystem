"""The look as installed, exposure adapting by itself (nothing set by hand), with the eye plugin's own report: logs/lighting/tour/live_VIEW.png and live.jpg"""
import time, subprocess, lightLab as L, tour_views as V, scout as S, eye
o = L.LAB + "/tour/"; f = []
def shot(n): time.sleep(7); p = f"{o}live_{n}.png"; L.shot(p); f.append(p); print(f"{n:7s}", L.call("GpuProbe.get", path="MiniSystem.Eye.Now"), "|", eye.numbers(p), flush=True)
V.go("storm"); shot("storm"); V.go("close"); shot("close"); V.sun(6); shot("dusk"); V.go("night"); shot("night"); V.go("side"); shot("side"); V.go("orbit"); shot("orbit"); V.cam(-60, 60, 40); shot("space"); L.cost("eye live space", 2)
n = len(f); subprocess.run(["ffmpeg", "-y", "-v", "error", *sum((["-i", p] for p in f), []), "-filter_complex", "".join(f"[{i}]scale=900:-1[a{i}];" for i in range(n)) + "".join(f"[a{i}]" for i in range(n)) + f"xstack=inputs={n}:fill=black:layout=" + "|".join(f"{900 * (i % 2)}_{506 * (i // 2)}" for i in range(n)), o + "live.jpg"])
