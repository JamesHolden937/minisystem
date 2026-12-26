#!/usr/bin/env python3
"""Our own Kerbin in the game (kscale1): pictures of a place, from a probe landed there.
  kerbinTour.py OUT PLACE..            PLACE = a name below, or name=LAT,LON,HEADING
  kerbinTour.py globe OUT LON..        from orbit, KM above the ground (1500), the Sun 35 degrees to the side
  kerbinTour.py time LABEL PLACE..     frame times (needs FrameLog, see FrameLog.cs) and GPU memory: standing there, then falling over it at 1000 m/s from 6 km
  kerbinTour.py heights                2000 points asked over kRPC against kerbinTool
SUN = its height in degrees (35), SHOTS = tag:pitch:distance,.. The time in the save is moved so that the Sun stands as asked, in the morning."""
import math, os, re, subprocess, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, HERE)
import munTour as mt, stockTour as st
R, HOME, DAY = 1.5e6, (-.0972, -74.5577), 32324.; TMP = f"{ROOT}/logs/kerbinGame"; EXE, RAW = f"{TMP}/kerbinTool", f"{ROOT}/GameData/MiniSystem/PluginData/Kerbin/ground.bin"
at = lambda x, y: (HOME[0] + math.degrees(y / 1500), HOME[1] + math.degrees(x / 1500 / math.cos(math.radians(HOME[0]))))       # km east and north of the space center
PLACES = {"center": (*at(-1.1, -3.6), 0), "shore": (*at(3.6, -6), 330), "meadows": (*at(-52.8, 23.5), 262), "woods": (*at(-95, -95), 330), "range": (*at(-100, -14), 250), "coast": (*at(3.5, -34), 0), "highlands": (*at(-215, 45), 40), "broad": (-2.58, -79.1987, 300), "needle": (-1.4914, -79.7716, 60)}
SHOTS = [(t, float(p), float(d)) for t, p, d in (s.split(":") for s in os.environ.get("SHOTS", "high:28:9000,air:10:2500,low:7:300,ground:4:40").split(","))]


def offline(la, lo):
    la, lo = np.radians(la), np.radians(lo); f = f"{TMP}/tour{os.getpid()}"; np.stack([np.cos(la) * np.cos(lo), np.sin(la), np.cos(la) * np.sin(lo)], -1).tofile(f)
    subprocess.run([EXE, RAW, "points", f, f + "o"], check=True); h = np.fromfile(f + "o", np.float64, len(la)); os.remove(f); os.remove(f + "o"); return h


def landed(lat, lon, alt, ut):
    b = st.orbit(st.probe(), R, 0, 1)
    for k, v in (("lat", lat), ("lon", lon), ("alt", alt)): b = re.sub(rf"\n(\t\t\t){k} = [^\n]*", rf"\n\g<1>{k} = {v}", b, count=1)
    return mt.at_time(st.HEAD + b + st.TAIL, ut)


def sun(sc): return mt.latlon(sc.bodies["Sun"].position(sc.bodies["Kerbin"].reference_frame))[1]


def clock():
    f = f"{TMP}/sun.txt"
    if not os.path.exists(f): c, sc = mt.load("k_clock", landed(*HOME, 66, st.UT)); open(f, "w").write(f"{sc.ut} {sun(sc)}"); c.close()
    return [float(x) for x in open(f).read().split()]


def go(la, lo, el=35.):
    """Lands the probe there with the Sun `el` degrees up in the morning."""
    ut, slo = clock(); away = math.degrees(math.acos(min(1, math.sin(math.radians(el)) / math.cos(math.radians(la))))); t = ut + (((slo - lo - away) % 360) / 360) * DAY; h = float(offline(np.array([la]), np.array([lo]))[0])
    c, sc = mt.load("k_ground", landed(la, lo, max(h, 0) + 1, t)); return c, sc, h


if __name__ == "__main__":
    if sys.argv[1] == "heights":
        c, sc = mt.connect(); b = sc.bodies["Kerbin"]; rng = np.random.default_rng(3); n = 2000; la = np.degrees(np.arcsin(rng.uniform(-1, 1, n))); lo = rng.uniform(-180, 180, n); h = offline(la, lo); g = np.array([b.bedrock_height(x, y) for x, y in zip(la, lo)]); d = np.abs(g - h); print(f"{n} points: median difference {np.median(d):.3f} m, 99 % under {np.quantile(d, .99):.2f}, largest {d.max():.1f}"); sys.exit()
    if sys.argv[1] == "globe":
        out = sys.argv[2]; os.makedirs(out, exist_ok=True); ut, slo = clock(); km = float(os.environ.get("KM", 1500)); b = st.probe().replace("sit = LANDED", "sit = ORBITING").replace("landed = True", "landed = False")
        for lon in map(float, sys.argv[3:]):
            t = ut + (((slo - lon - 35) % 360) / 360) * DAY; m = 0.
            for go_on in (1, 0):
                c, sc = mt.load("k_orbit", mt.at_time(st.HEAD + st.orbit(b, R + km * 1e3, m, 1) + st.TAIL, t)); have = mt.latlon(sc.active_vessel.position(sc.bodies["Kerbin"].reference_frame))[1]
                if go_on: m = math.radians(lon - have) % (2 * math.pi); c.close()
            mt.cam(sc, 0, 90, 60); mt.snap(sc, f"{out}/globe_{lon:.0f}.png", 10); print(f"globe over {have:.0f}", flush=True); c.close()
        sys.exit()
    if sys.argv[1] == "time":
        import time; log = os.path.expanduser(f"~/kspfarm/minisystem/{mt.INST}/KSP.log"); spans = []
        def measure(tag, sec):              # the game holds its log back until it has more to say: the lines are read at the end, by their clock times
            t0 = time.strftime("%H:%M:%S"); load = []
            for _ in range(sec): time.sleep(1); load.append([float(x) for x in subprocess.check_output(["nvidia-smi", "--query-gpu=utilization.gpu,clocks.sm", "--format=csv,noheader,nounits"], text=True).split(",")])
            gpu = sum(int(l.split()[3]) for l in subprocess.check_output(["nvidia-smi", "pmon", "-c", "1", "-s", "m"], text=True).splitlines() if "KSP" in l); spans.append((tag, t0, time.strftime("%H:%M:%S"), np.mean(load, 0), gpu))
        def report():
            go(*PLACES["center"][:2])[0].close(); lines = [l for l in open(log, "rb").read().decode(errors="replace").splitlines() if "[FrameLog] " in l]
            for tag, a, b, (use, clock_), gpu in spans:
                v = [[float(x) for x in l.split("[FrameLog] ")[1].split()] for l in lines if a <= l.split()[1][:8] <= b]
                if not v: print(tag, "no frame lines between", a, b); continue
                n, mean, p99, worst = np.array(v).T; print(f"{sys.argv[2]:8} {tag:18} mean {(n * mean).sum() / n.sum():5.1f} ms, 99 % under {np.median(p99):5.0f}, worst {worst.max():5.0f}; GPU {use:.0f} % at {clock_:.0f} MHz, {gpu} MB", flush=True)
        for name in sys.argv[3:]:
            la, lo, head = PLACES[name]; c, sc, h = go(la, lo); mt.cam(sc, head, 7, 60); time.sleep(14); measure(name, 16); t = sc.ut; c.close()
            r, v = R + max(h, 0) + 6000, 1000.; a = 1 / (2 / r - v * v / 2.2073e13); b = st.orbit(st.probe().replace("sit = LANDED", "sit = FLYING").replace("landed = True", "landed = False"), a, math.pi, 1)
            b = re.sub(r"ECC = 0", f"ECC = {r / a - 1}", b, count=1); b = re.sub(r"EPH = [\d.]+", f"EPH = {t}", b, count=1); c, sc = mt.load("k_fly", mt.at_time(st.HEAD + b + st.TAIL, t)); x = mt.latlon(sc.active_vessel.position(sc.bodies["Kerbin"].reference_frame))[1]; c.close()
            b = re.sub(r"LAN = 0", f"LAN = {(lo - 1.2 - x) % 360}", b, count=1); b = re.sub(r"INC = 0", "INC = 0.1", b, count=1)
            c, sc = mt.load("k_fly", mt.at_time(st.HEAD + b + st.TAIL, t)); v = sc.active_vessel; mt.cam(sc, 90, 8, 60); f = v.flight(v.orbit.body.reference_frame); print(f"    flying: lat {f.latitude:.2f} lon {f.longitude:.2f}, {f.surface_altitude:.0f} m, {f.speed:.0f} m/s"); measure(name + " flying", 22); print(f"    end: {f.surface_altitude:.0f} m, {f.speed:.0f} m/s", flush=True); c.close()
        report(); sys.exit()
    out = sys.argv[1]; os.makedirs(out, exist_ok=True)
    for a in sys.argv[2:]:
        name, _, p = a.partition("="); la, lo, head = map(float, p.split(",")) if p else PLACES[name]; c, sc, h = go(la, lo, float(os.environ.get("SUN", 35))); v = sc.active_vessel
        for i, (tag, p, d) in enumerate(SHOTS):
            back = np.linspace(.05, 1.1, 24) * d; g = offline(la + np.degrees(-math.cos(math.radians(head)) * back / R), lo + np.degrees(-math.sin(math.radians(head)) * back / R / math.cos(math.radians(la)))); p = max(p, float(np.degrees(np.arctan2(g - h + 2 + back * .03, back)).max()))
            mt.cam(sc, head, p, d); mt.snap(sc, f"{out}/{name}_{tag}.png", 10 if i == 0 else 5)
        print(f"{name}: {v.situation}, {v.biome}, ground {sc.bodies['Kerbin'].surface_height(la, lo):.1f} m in game, {h:.1f} offline; Sun {(lo - sun(sc) + 180) % 360 - 180:.0f} deg away", flush=True); c.close()
