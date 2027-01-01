#!/usr/bin/env python3
"""Our ground in the copy of the game (never the live one): try.py boot | start | stop | reload (a newly built ground.bundle, while the game runs)
  try.py shoot VIEW[:SUN] .. -- OPTIONS..    pictures logs/ground/game/VIEW_OPTIONS.png; options joined by +: now | ours, nograss, green, nobumps
  try.py time VIEW .. -- OPTIONS..           GPU ms a frame, in turns, twice
Views stand on the ground: VIEWS. Build first: OUT=~/KSP-RT/GameData/MiniSystem TUNE=1 ./build.sh"""
import os, sys, time, math
H = os.path.expanduser("~"); os.environ.setdefault("LIGHTLAB_KSP", H + "/KSP-RT"); sys.path.insert(0, H + "/minisystem/tools/lighting"); os.chdir(H + "/minisystem/tools/lighting")
import lightLab as L
assert os.path.realpath(L.K) != os.path.realpath(H + "/KSP-Retooled"); O = H + "/minisystem/logs/ground/game"; os.makedirs(O, exist_ok=True)
# lat, lon, height, heading, pitch, field of view
VIEWS = dict(m2=(2.67109, -78.38641, 1.7, 40, 12, 60), m30=(2.67109, -78.38641, 30, 40, 25, 50), m300=(2.67109, -78.38641, 300, 40, 20, 50), pad=(-.0972, -74.5650, 1.7, 80, 4, 60), pad30=(-.0972, -74.5900, 60, 80, 14, 55), shore=(-.1600, -74.4200, 25, 300, 12, 55), desert=(-24.39, -26.235, 1.7, 240, 6, 60), tundra=(58.0, -76.0, 1.7, 40, 6, 60), mount=(2.67109, -78.38641, 12, 25, -6, 25), lawn=(-.0742, -74.4480, 25, 80, 12, 60), h29=(2.67109, -78.38641, 28500, 40, 45, 50), r2=(28.06422, -49.15309, 1.7, 4, -5, 60), r30=(28.06422, -49.15309, 30, 4, 10, 50), r300=(28.06422, -49.15309, 300, 50, 12, 50),
    # sunlit walls (find.py): from their foot, 60 m, 300 m, 1.2 km, whole mountains
    w2=(27.74880, -48.79860, 1.7, 199, 8, 60), w60=(27.74895, -48.79856, 7, 199, -8, 55), w300=(28.62056, -48.55728, 36, 234, -9, 55), w1200=(28.04892, -49.53171, 144, 260, -22, 60), w6000=(28.66010, -48.46503, 400, 225, -10, 55), v300=(2.30602, -78.06295, 36, 223, -3, 55), v1200=(2.30588, -78.02548, 144, 244, -14, 55), v6000=(2.38199, -77.85084, 400, 245, 6, 55), x6000=(27.63539, -48.52186, 400, 219, -4, 55), x12000=(28.7600, -48.3400, 900, 225, -4, 40),
    # one place of each setting of the ground (params.png)
    straw=(31.0693, -170.9912, 1.7, 40, 14, 60), dunes=(24.5654, -154.9951, 1.7, 40, 14, 60), bad=(34.585, -49.0869, 1.7, 40, 8, 60), cold=(69.7412, -139.0869, 1.7, 40, 14, 60), wet=(52.7783, 144.7998, 1.7, 40, 14, 60),
    # snow line from close by, polar ice
    snow=(27.398, -48.738, 30, 39, 12, 60), snow2=(27.398, -48.738, 1.7, 200, 4, 60), ice=(-80, 20, 30, 40, 8, 60), edge=(28.66010, -48.46503, 60, 225, 6, 60))
def option(o):
    p = o.split("+"); L.call("Ground.set", old=int("old" in p), on=int("now" not in p), grass=int("nograss" not in p), brown=int("green" not in p), bumps=int("nobumps" not in p), shadows=int("noshadows" not in p), parts=next((int(x[1:]) for x in p if x[0] == "p" and x[1:].isdigit()), 7))
def measure(v, opts):          # mean colour of the picture's lower half, against the first option
    import subprocess; subprocess.run([H + '/minisystem/.venv/bin/python', '-c', 'import sys,numpy as np\nfrom PIL import Image\nr=None\nfor f in sys.argv[1:]:\n a=np.asarray(Image.open(f).convert("RGB").resize((960,540)),float)[270:]; m=a.reshape(-1,3).mean(0); r=m if r is None else r; print(f.split("/")[-1][:-4].ljust(24), m.round(1), "ratio", (m/r).round(2))', *[f"{O}/{v}_{o.replace('+', '-')}.png" for o in opts]])
def go(v, el=None, settle=6):
    la, lo, up, hd, pi, fov = VIEWS[v]; b = math.radians(hd + 180); L.light("hold", lat=la + math.degrees(90 * math.cos(b) / 1.5e6), lon=lo + math.degrees(90 * math.sin(b) / 1.5e6) / math.cos(math.radians(la)), height=40); time.sleep(1.5)
    if el is not None:
        for k in 0, 1: L.light("sun", elevation=el, morning=1); time.sleep(1.5)          # twice: the first may still count from where the craft was
    L.call("Ground.cam", lat=la, lon=lo, up=up, heading=hd, pitch=pi, fov=fov); time.sleep(settle)
def pause(on): L.put("UnityEngine.Time.timeScale", "0" if on else "1")
if __name__ == "__main__":
    c, a = sys.argv[1], sys.argv[2:]
    if c in ("boot", "stop"): getattr(L, c)()
    elif c == "start": exec(open("start.py").read())
    elif c == "reload": print(L.call("Ground.reload", file=os.path.realpath(L.K + "/GameData/MiniSystem/PluginData/Ground/ground.bundle")))
    elif c in ("shoot", "time"):
        i = a.index("--"); views, opts = a[:i], a[i + 1:]
        for s in views:
            v, _, el = s.partition(":"); go(v, float(el or 38))
            if c == "shoot":
                pause(1)
                try:
                    for o in opts: option(o); time.sleep(3 if o == 'now' else 1.5); L.shot(f"{O}/{v}_{o.replace('+', '-')}.png"); print(v, o, L.call("Ground.state"), flush=True)
                finally: pause(0)
                measure(v, opts)
            else:
                for k in range(int(os.environ.get('TURNS', 2))):
                    for o in opts: option(o); time.sleep(1); L.cost(f"ground {v} {o}", 2.5)
