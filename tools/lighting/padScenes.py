"""The pad: storm by day, after sunset, cost of two looks, launch; the shuttle must stand on the pad (start.py). Writes the pictures report.py wants."""
import time, math, ab, lightLab as L, subprocess
N=["vision","natural","filmic","cinematic"]; o=L.LAB+"/ab"
def four(tag, pause=True):
    fs=[]
    if pause: ab.frame(1)
    try:
        for n in N: ab.apply(n); time.sleep(1.2); f=f"{o}/{tag}_{n}.png"; L.shot(f); fs.append(f)
    finally:
        if pause: ab.frame(0)
    ab.sheet(fs,f"{o}/{tag}.jpg"); ab.numbers(fs)
def cam(p,h,d): L.call("GpuProbe.cam",pitch=math.radians(p),hdg=math.radians(h),dist=d); time.sleep(3)
cam(6,200,110); four("storm")
for i in range(2): L.light("sun",elevation=-12,morning=0); time.sleep(2)
cam(8,140,110); print(L.light("state")[:90]); four("nightpad")
for i in range(2): L.light("sun",elevation=25,morning=1); time.sleep(2)
time.sleep(3); cam(6,200,110)
for k in range(3):
    for n in ("vision","natural"): ab.apply(n); time.sleep(1); L.cost(f"pad {n} {k}",3)
L.call("GpuProbe.go"); time.sleep(5); four("launch")
