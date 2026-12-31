"""kerbal.py [pod] [m | r]: a kerbal (or the craft) set down on the meadow and on rock; close pictures of its boots with today's ground, ours, and ours without bumps. kerbal.py start: puts the small craft (saves/LightLab/Ships/VAB/Hopper.craft) on the pad first"""
import sys, time; new = 'start' in sys.argv; pod = 'pod' in sys.argv; where = next((x for x in sys.argv[1:] if x in 'mr'), ''); sys.argv = sys.argv[:1]; import importlib; T = importlib.import_module("try"); L = T.L
L.call("Ground.cam", on=0)
if new: L.light("hold", height=0); L.do("load", file="persistent", save="LightLab"); time.sleep(4); L.do("editor", craft="Hopper", facility="VAB"); L.call("GpuProbe.launch"); time.sleep(9); L.call("GpuProbe.ui", on=0); print(L.light("state").split("|")[0]); L.light("cam", pitch=10, heading=60, distance=7); time.sleep(1.5); L.shot(T.O + "/rover_pad.png"); sys.exit()
for name, la, lo in (("m", 2.67109, -78.38641), ("r", 28.09871, -49.39410)):
    if where not in ("", name): continue
    L.light("hold", lat=la, lon=lo, height=30); time.sleep(4); L.light("sun", elevation=40, morning=1); time.sleep(4)
    for h in (20, 12, 8, 5, 4, 3.4, 3, 2.7): L.light("hold", lat=la, lon=lo, height=h); time.sleep(.5)
    L.light("hold", height=0); time.sleep(5); print(name, L.call("GpuProbe.state")[:120], L.light("state").split("|")[0]); K = "p"
    if not pod: print(L.call("Ground.eva")); time.sleep(3); print(L.call("Ground.drop")); time.sleep(4); K = "k"; print(L.call("GpuProbe.state")[:120])
    L.light("cam", pitch=8, heading=60, distance=6 if pod else 3.2); time.sleep(2)
    for o in ("now", "ours"): T.option(o); time.sleep(1.5); L.shot(f"{T.O}/{K}{name}_{o}.png")
    print(L.call("Ground.state"))
