"""The test tour's views: go(NAME). storm, close, day, night: on the pad (start.py first); bE, side, needle: over land; orbit last (reload with start.py after it)."""
import time, math, lightLab as L, scout as S
def sun(e, m=1):
    for i in range(2): L.light("sun", elevation=e, morning=m); time.sleep(1.5)
def cam(p, h, d): L.call("GpuProbe.cam", pitch=math.radians(p), hdg=math.radians(h), dist=d); time.sleep(2)
LAND = dict(bE=(47, dict(pitch=7)), side=(12, dict(h=300, pitch=12)), needle=(45, {}))
PAD = dict(storm=(30, 1, 6, 200, 110), close=(30, 1, 10, 200, 25), night=(-25, 0, 8, 140, 110))
def go(v):
    if v in LAND: S.go(v, el=LAND[v][0], settle=4, **LAND[v][1])
    elif v in PAD: e, m, p, h, d = PAD[v]; sun(e, m); cam(p, h, d)
    else: L.light("hold", height=0); L.call("GpuProbe.orbit", body="Kerbin", alt=150000); time.sleep(6); sun(40); cam(55, 60, 40)
