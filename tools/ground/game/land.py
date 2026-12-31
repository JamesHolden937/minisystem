"""land.py LAT LON NAME: the shuttle set down there; pictures of its feet with today's ground and with ours (flat under it), and what the game says of its height"""
import sys, time; a = sys.argv[1:]; sys.argv = sys.argv[:1]; import importlib; T = importlib.import_module("try"); L = T.L
la, lo, name = float(a[0]), float(a[1]), a[2]
L.call("Ground.cam", on=0); L.light("hold", lat=la, lon=lo, height=30); time.sleep(5); L.light("sun", elevation=38, morning=1); time.sleep(1)
r = 99
for k in range(58, 0, -1):          # down slowly until the wheels touch
    L.light("hold", lat=la, lon=lo, height=k / 2); time.sleep(.15); s = L.call("GpuProbe.state")
    if "LANDED" in s.upper(): break
L.light("hold", height=0); time.sleep(5); print("let go at", k / 2, "|", L.light("state"), "|", L.call("GpuProbe.state")[:300])
for tag, d, p in (("near", 14, 6), ("far", 45, 10)):
    L.light("cam", pitch=p, heading=60, distance=d); time.sleep(2)
    for o in ("now", "ours"): T.option(o); time.sleep(1.5); L.shot(f"{T.O}/{name}_{tag}_{o}.png")
print(L.call("Ground.state"))
