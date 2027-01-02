#!/usr/bin/env python3
"""session.py start|stop LOCKDIR OUT : the test copy ~/KSP-RT with our cloud accumulation and its probe in it, loaded into flight; stop puts the copy back and frees the lock."""
import os, sys, shutil, subprocess, time
H = os.path.expanduser("~"); K = H + "/KSP-RT"; R = H + "/minisystem"; os.environ["LIGHTLAB_KSP"] = K; sys.path.insert(0, R + "/tools/lighting"); import lightLab as L
what, lock, out = sys.argv[1], sys.argv[2], os.path.abspath(sys.argv[3]); B = out + "/backup"; G = K + "/GameData/MiniSystem/"
NEW = ["Plugins/MiniSystemCloudAccum.dll", "PluginData/cloudaccum.bundle"]; probe = K + "/GameData/FarmAgent/Plugins/AccumProbe.dll"; KEEP = ["settings.cfg", "saves/LightLab/persistent.sfs"]


def start():
    os.makedirs(B, exist_ok=True); M = K + "/KSP_x64_Data/Managed"; ref = H + "/kspfarm/stockref/KSP_x64_Data/Managed"
    subprocess.run(["csc", "-nologo", "-target:library", "-out:" + out + "/AccumProbe.dll"] + [f"-r:{ref}/{n}.dll" for n in ("Assembly-CSharp", "UnityEngine", "UnityEngine.CoreModule", "UnityEngine.AssetBundleModule")] + [R + "/tools/cloudAccum/AccumProbe.cs"], check=True)
    print("waiting for", lock, flush=True); end = time.time() + 4 * 3600
    while True:
        try: os.mkdir(lock)
        except FileExistsError: pass
        else:
            if not L.procs(): break
            os.rmdir(lock)
        if time.time() > end: raise SystemExit("gave up waiting for the game lock")
        time.sleep(15)
    open(lock + "/owner", "w").write("cloud-accum\n"); print("have the lock", flush=True)
    for f in KEEP: shutil.copy2(f"{K}/{f}", B)
    for f in NEW: shutil.copy2(f"{R}/GameData/MiniSystem/{f}", G + f)
    shutil.copy(out + "/AccumProbe.dll", probe)
    L.boot(); L.light("hold", height=0); L.do("load", file="persistent", save="LightLab", scene="flight"); time.sleep(20)
    print(L.light("sun", elevation=45, morning=1)); L.light("hold", height=0); print("ready")


def stop():
    L.stop()
    for f in NEW:
        if os.path.exists(G + f): os.remove(G + f)
    for f in KEEP: shutil.copy2(B + "/" + os.path.basename(f), f"{K}/{f}")
    if os.path.exists(probe): os.remove(probe)
    if os.path.exists(lock + "/owner") and open(lock + "/owner").read() == "cloud-accum\n": os.remove(lock + "/owner"); os.rmdir(lock); print("lock released")


{"start": start, "stop": stop}[what]()
