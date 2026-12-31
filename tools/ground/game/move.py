"""move.py VIEW M_PER_S [UP]: pictures while the camera flies along, today's ground and ours: does DLSS smear or flicker"""
import sys, time; a = sys.argv[1:]; sys.argv = sys.argv[:1]; import importlib; T = importlib.import_module("try"); L = T.L
v, go = a[0], float(a[1]); T.go(v, 38, 5); la, lo, up, hd, pi, fov = T.VIEWS[v]; up = float(a[2]) if len(a) > 2 else up
for o in ("now", "ours"):
    T.option(o); time.sleep(3)
    for tag, g in (("still", 0), ("move", go)): L.call("Ground.cam", lat=la, lon=lo, up=up, heading=hd, pitch=pi, fov=fov, go=g); time.sleep(2.5); L.shot(f"{T.O}/{v}_{tag}_{o}.png")
