#!/usr/bin/env python3
"""Lighting tests in the LIVE game (4K does not fit the farm). Only with the user's OK; everything it puts in comes out again with `off`.
With LIGHTLAB_KSP=DIR it works on that copy of the game instead (started by kspCopy.sh; LIGHTLAB_API=d3d11|d3d12).
  lightLab.py on | off            test plugins and the throwaway save LightLab into the live game, or out again (off also stops the game and compares GameData with backups/before-lighting)
  lightLab.py boot | stop         start the game as the job `lightlab` (killed after 4 h at the latest), wait for the main menu
  lightLab.py do VERB k=v ..      a FarmAgent command: do call name=LightProbe.state
  lightLab.py shot OUT.png        4K picture, without the interface
  lightLab.py cost LABEL          fps, GPU ms a frame, graphics memory over 4 s; appended to logs/lighting/cost.txt"""
import os, re, shutil, signal, subprocess, sys, time
H = os.path.expanduser("~"); K, LAB = os.environ.get("LIGHTLAB_KSP", H + "/KSP-Retooled"), H + "/minisystem/logs/lighting"; COPY = "LIGHTLAB_KSP" in os.environ; F = K + "/FarmAgent"; GD = K + "/GameData"; SAVE = K + "/saves/LightLab"; n = 0


def do(verb, to=150, **a):
    global n
    n += 1; c = "%013d-%d-%d" % (time.time() * 1000, os.getpid(), n); os.makedirs(F + "/cmd", exist_ok=True); p = f"{F}/cmd/{c}"
    open(p + ".tmp", "w").write(verb + "\n" + "".join(f"{k}={v}\n" for k, v in dict(a, timeout=to).items())); os.replace(p + ".tmp", p + ".cmd"); r = f"{F}/res/{c}.res"; end = time.time() + to
    while time.time() < end:
        if os.path.exists(r):
            t = open(r, encoding="utf-8-sig").read()
            if t: os.remove(r)
            if t.startswith("error"): raise SystemExit(f"{verb} {a}: {t}")
            if t: return t.strip().replace("ok\n", "", 1).replace("result=", "", 1)
        time.sleep(.1)
    raise SystemExit("no answer to " + verb)


call = lambda name, **a: do("call", name=name, **a)
light = lambda name, **a: call("LightProbe." + name, **a)
put = lambda path, value: call("GpuProbe.set", path=path, value=value)
def procs(): return subprocess.run(["pgrepf", os.path.basename(K) + ".KSP_x64"], capture_output=True, text=True).stdout.split()
def status(): return open(F + "/status").read() if os.path.exists(F + "/status") else ""


def on():
    if procs(): raise SystemExit("the game is running")
    P = GD + "/FarmAgent/Plugins"; os.makedirs(P, exist_ok=True); shutil.copy(H + "/kspfarm/.kspfarm/agent/FarmAgent.dll", P); shutil.copy(LAB + "/bin/LightProbe.dll", P); shutil.copytree(H + "/kspfarm/gpuopt/tools/GpuProbe", GD + "/GpuProbe", dirs_exist_ok=True)
    shutil.rmtree(SAVE, ignore_errors=True); shutil.copytree(K + "/saves/default", SAVE, ignore=shutil.ignore_patterns("Backup")); os.makedirs(SAVE + "/Ships/VAB", exist_ok=True); shutil.copytree(H + "/kspfarm/koe/tools/craft", SAVE + "/Ships/VAB", dirs_exist_ok=True)


def stop():
    for p in procs(): os.kill(int(p), signal.SIGKILL)
    subprocess.run(["systemctl", "--user", "stop", "detachjob-lightlab.service"], capture_output=True); time.sleep(3); print("still running:", procs() or "nothing")


def off():
    stop()
    for d in (GD + "/FarmAgent", GD + "/GpuProbe", F, SAVE): shutil.rmtree(d, ignore_errors=True)
    if not COPY: print(subprocess.run(["md5sum", "-c", "--quiet", H + "/minisystem/backups/before-lighting/gamedata.md5"], cwd=K, capture_output=True, text=True).stdout or "GameData as before")


def boot():
    if procs(): raise SystemExit("the game is running")
    shutil.rmtree(F, ignore_errors=True); os.makedirs(F); t = time.time()
    print(subprocess.run(["detachjob", "start", "lightlab", "--", "env", "KSP_NO_UPDATE=1", "timeout", "4h", (H + "/minisystem/tools/lighting/kspCopy.sh") if COPY else H + "/.local/bin/ksp"], capture_output=True, text=True, cwd=K).stdout.splitlines()[:1])
    while "scene=MAINMENU" not in status():
        if time.time() - t > 300: stop(); raise SystemExit("no main menu after 300 s")
        time.sleep(.5)
    print(f"main menu after {time.time() - t:.0f} s")


def shot(out):
    if os.environ.get("LIGHTLAB_API") == "d3d12": light("grab", file=os.path.abspath(out)); return
    f = os.path.basename(out); do("screenshot", name=f); os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True); shutil.move(f"{F}/shots/{f}", out)


def cost(label, secs=4):
    p = subprocess.Popen(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,clocks.gr", "--format=csv,noheader,nounits", "-lms", "250"], stdout=subprocess.PIPE, text=True); time.sleep(secs); p.kill()
    v = [[float(x) for x in l.split(",")] for l in p.stdout.read().splitlines() if l.count(",") == 2]; m = [sum(c) / len(v) for c in zip(*v)]; said = call("GpuProbe.frames", seconds=secs); fps = float(re.search(r"fps=([\d.]+)", said).group(1))
    s = f"{label:34s} fps {fps:6.1f} gpu_ms {m[0] * 10 / fps:5.2f} util {m[0]:5.1f} vram {max(x[1] for x in v):.0f} clk {m[2]:.0f}"; print(s, flush=True); open(LAB + "/cost.txt", "a").write(s + "\n"); return m[0] * 10 / fps


if __name__ == "__main__":
    c, a = sys.argv[1], sys.argv[2:]
    if c == "do": print(do(a[0], **dict(x.split("=", 1) for x in a[1:])))
    elif c == "shot": shot(a[0])
    elif c == "cost": cost(a[0])
    else: {"on": on, "off": off, "boot": boot, "stop": stop}[c]()
