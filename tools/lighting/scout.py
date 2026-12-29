import sys, time, math, lightLab as L, subprocess, os
at = lambda x, y: (-.0972 + math.degrees(y / 1500), -74.5577 + math.degrees(x / 1500))
PL = {"shore": (*at(3.6, -6), 330), "coast": (*at(3.5, -34), 0), "range": (*at(-100, -14), 250), "woods": (*at(-95, -95), 330), "highlands": (*at(-215, 45), 40), "needle": (-1.4914, -79.7716, 60), "broad": (-2.58, -79.1987, 300)}
PL.update(pad=(-.0972,-74.5577,140), bA=(21.138,-86.704,79), bB=(21.138,-89.517,60), bC=(24.917,30.718,300), bD=(-24.39,-26.235,240), bE=(29.839,39.243,119), peak=(28.24,-48.95,45), side=(28.24,-48.95,150), bF=(-33.091,106.919,330))
def go(name, h=60, el=None, morning=1, pitch=6, dist=90, settle=7):
    la, lo, hd = PL[name]; L.light("hold", lat=la, lon=lo, height=h); time.sleep(2)
    if el is not None:
        for i in range(2): L.light("sun", elevation=el, morning=morning); time.sleep(1.5)
    for m in ("CHASE","FREE"): L.call("GpuProbe.cam", mode=m, dist=dist); time.sleep(.7)
    L.put("FlightCamera.fetch.FoRlerp", "1"); time.sleep(.5); L.call("GpuProbe.cam", pitch=math.radians(pitch), hdg=math.radians(hd), dist=dist); time.sleep(settle)
def small(src, dst, w=960): subprocess.run(["ffmpeg","-y","-v","error","-i",src,"-vf",f"scale={w}:-1",dst], check=True)
if __name__ == "__main__":
    o = L.LAB + "/scout"; os.makedirs(o, exist_ok=True); el = float(sys.argv[1])
    for p in sys.argv[2:]:
        go(p, el=el); L.shot(f"{o}/{p}.png"); print(p, L.light("state").split("|")[0], flush=True)
    subprocess.run(["ffmpeg","-y","-v","error",*sum((["-i",f"{o}/{p}.png"] for p in sys.argv[2:]),[]),"-filter_complex","".join(f"[{i}]scale=960:-1[a{i}];" for i in range(len(sys.argv)-2))+"".join(f"[a{i}]" for i in range(len(sys.argv)-2))+f"xstack=inputs={len(sys.argv)-2}:layout="+"|".join(f"{960*(i%2)}_{540*(i//2)}" for i in range(len(sys.argv)-2)),o+"/sheet.jpg"],check=True)
