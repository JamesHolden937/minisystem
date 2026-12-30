"""rt.py VIEW..: KSP Ray Tracer's modes from the same spot, with cost; logs/lighting/tour/rt_VIEW_MODE.png and a sheet rt_VIEW.jpg (off, ray, path). Its own camera look stays off: Natural does the grading."""
import sys, time, math, subprocess, lightLab as L, scout as S, tour_views as V
P = "KSPRayTracer.Settings."; o = L.LAB + "/tour/"
MODES = dict(off=None, ray=dict(Mode=0, GIBounces=2, GISamples=1, GIShadowSamples=1, GIReflectionSamples=1, GIQuality=1, GITemporalFrames=32, GIProbeBudget=512, GIClouds=False), path=dict(Mode=1, GIBounces=3, GISamples=2, GIShadowSamples=2, GIReflectionSamples=2, GIQuality=2, GITemporalFrames=48, GIProbeBudget=512, GIClouds=False), ultra=dict(Mode=4, GIBounces=4, GISamples=3, GIShadowSamples=2, GIReflectionSamples=3, GIQuality=2, GITemporalFrames=64, GIProbeBudget=1024, GIClouds=True))
def mode(m):
    L.put(P + "Enabled", str(MODES[m] is not None))
    for k, v in (MODES[m] or {}).items(): L.put(P + k, str(v))
if __name__ == "__main__":
    L.put(P + "CinematicEnabled", "False"); ms = ["off", "ray", "path"]
    for v in sys.argv[1:]:
        V.go(v)
        for m in ms: mode(m); time.sleep(3.5); L.shot(f"{o}rt_{v}_{m}.png"); L.cost(f"rt {v} {m}", 2)
        subprocess.run(["ffmpeg", "-y", "-v", "error", *sum((["-i", f"{o}rt_{v}_{m}.png"] for m in ms), []), "-filter_complex", "[0]scale=1280:-1[a];[1]scale=1280:-1[b];[2]scale=1280:-1[c];[a][b][c]vstack=3", f"{o}rt_{v}.jpg"])
