#!/usr/bin/env python3
"""Our own Mun in the game (kscale1, or another instance: INSTANCE=name PORT=n): pictures, and heights against the offline ground.
  munTour.py heights               2000 points asked over kRPC against the viewer's own numbers (needs a loaded flight at the Mun)
  munTour.py globe OUT [LON..]     from 1.4 radii up over these longitudes, Sun 35 deg behind the camera
  munTour.py ground OUT NAME LAT LON HEADING [SUN [HOUR]]   landed there: views from 9 km, 2.5 km, 300 m and 25 m away. SUN = its height above the horizon, deg; HOUR am or pm
  munTour.py low LABEL [KM]        60 s of flight KM (23) above the sphere, north to south over highland and sea; prints the frame times FrameLog.cs wrote
  munTour.py night OUT LABEL [KM..]     flicker: from these heights over the night side, 15 and 60 deg past its edge, 8 pictures each;
                                   says how many pixels change from picture to picture and saves the largest change per pixel. Also the GPU memory in use at each step.
Pictures go to OUT/. The time in the save is moved so that the Sun stands as asked."""
import math, os, re, subprocess, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); sys.path.insert(0, HERE)
import stockTour as st
INST = os.environ.get("INSTANCE", "kscale1"); PORT = int(os.environ.get("PORT", 50220)); R = 500e3; SAVES = f"{ROOT}/logs/munTour"; os.makedirs(SAVES, exist_ok=True)


def do(*a):
    r = subprocess.run(["kspfarm", "do", INST, *a], capture_output=True, text=True)
    if r.returncode: sys.exit(f"kspfarm do {a}: {r.stdout}{r.stderr}")
    return r.stdout


def connect():
    import krpc
    c = krpc.connect(name="munTour", address="127.0.0.1", port=PORT); return c, c.space_center


def load(name, text):
    open(f"{SAVES}/{name}.sfs", "w").write(text); subprocess.run(["kspfarm", "save", "push", SAVES, INST], check=True, capture_output=True); do("load", f"default/{name}", "scene=flight"); return connect()


def at_time(text, ut): return re.sub(r"(\n\t\tUT = )[\d.]+", rf"\g<1>{ut}", text, count=1)


def orbit(mna, ut):
    old = st.UT; st.UT = ut
    try: return at_time(st.HEAD + st.orbit(st.probe().replace("sit = LANDED", "sit = ORBITING").replace("landed = True", "landed = False"), 2.4 * R, mna, 2) + st.TAIL, ut)
    finally: st.UT = old


def landed(lat, lon, alt, ut):
    b = st.orbit(st.probe(), R, 0, 2)
    for k, v in (("lat", lat), ("lon", lon), ("alt", alt)): b = re.sub(rf"\n(\t\t\t){k} = [^\n]*", rf"\n\g<1>{k} = {v}", b, count=1)
    return at_time(st.HEAD + b + st.TAIL, ut)


def latlon(p): r = math.sqrt(sum(x * x for x in p)); return math.degrees(math.asin(p[1] / r)), math.degrees(math.atan2(p[2], p[0]))
def sun(sc): m = sc.bodies["Mun"]; return latlon(sc.bodies["Sun"].position(m.reference_frame))


def snap(sc, path, wait):
    time.sleep(wait); sc.ui_visible = False; time.sleep(0.5); do("screenshot", os.path.abspath(path))


def cam(sc, h, p, d): m = sc.camera; m.mode = type(m.mode).free; m.heading, m.pitch, m.distance = h, p, d


def clock():
    """Sun's latitude and longitude at the save's time and degrees of longitude per second, from a probe in orbit; remembered."""
    f = f"{SAVES}/sun.txt"
    if os.path.exists(f): return [float(x) for x in open(f).read().split()]
    out = []
    for ut in (st.UT, st.UT + 10000):
        c, sc = load("m_orbit", orbit(0, ut)); out.append((sc.ut, *sun(sc))); c.close()
    (a, la, lo), (b, _, l2) = out; rate = ((l2 - lo + 180) % 360 - 180) / (b - a); open(f, "w").write(f"{a} {la} {lo} {rate}"); return [a, la, lo, rate]


def height(sc, la, lo): return sc.bodies["Mun"].surface_height(la, (lo + 180) % 360 - 180)


def offline(la, lo):
    la, lo = np.radians(la), np.radians(lo); d = np.stack([np.cos(la) * np.cos(lo), np.sin(la), np.cos(la) * np.sin(lo)], -1); d.tofile(f"{SAVES}/p.bin")
    subprocess.run([f"{ROOT}/logs/munpqs/demo", f"{ROOT}/logs/munpqs/ground.bin", "points", f"{SAVES}/p.bin", f"{SAVES}/q.bin"], check=True); return np.fromfile(f"{SAVES}/q.bin", np.float64, len(d))


if __name__ == "__main__":
    cmd, *a = sys.argv[1:]
    if cmd == "heights":
        c, sc = connect(); rng = np.random.default_rng(3); n = 2000; la = np.degrees(np.arcsin(rng.uniform(-1, 1, n))); lo = rng.uniform(-180, 180, n); la[:3] = 90, -90, 0; lo[:3] = 0, 0, 180
        v = sc.active_vessel; assert v.orbit.body.name == "Mun"; t = time.time(); game = np.array([height(sc, x, y) for x, y in zip(la, lo)]); t = time.time() - t; d = game - offline(la, lo)
        print(f"{n} points in {t:.0f} s: game {game.min():.0f}..{game.max():.0f} m; game - offline: mean {d.mean():.3f}, largest {np.abs(d).max():.3f} m at {la[np.abs(d).argmax()]:.2f}, {lo[np.abs(d).argmax()]:.2f}")
    elif cmd == "globe":
        out = a[0]; os.makedirs(out, exist_ok=True); ut, sla, slo, rate = clock()
        for lon in map(float, a[1:] or ("-40", "80", "160")):
            t = ut + ((lon + 35 - slo) / rate) % (360 / abs(rate)); c, sc = load("m_orbit", orbit(0, t)); have = latlon(sc.active_vessel.position(sc.bodies["Mun"].reference_frame))[1]; c.close()
            for sign in (1, -1):         # which way the mean anomaly runs against longitude is found by trying
                c, sc = load("m_orbit", orbit(math.radians(sign * (lon - have)) % (2 * math.pi), t)); now = latlon(sc.active_vessel.position(sc.bodies["Mun"].reference_frame))[1]
                if abs((now - lon + 180) % 360 - 180) < 3: break
                c.close()
            cam(sc, 0, 90, 60); snap(sc, f"{out}/globe_{lon:.0f}.png", 8); print(f"globe over longitude {now:.1f}, Sun at {sun(sc)[1]:.1f}", flush=True); c.close()
    elif cmd == "night":
        from subprocess import check_output
        out, label = a[:2]; os.makedirs(out, exist_ok=True); near = {}
        def vram(): return sum(int(l.split()[3]) for l in check_output(["nvidia-smi", "pmon", "-c", "1", "-s", "m"], text=True).splitlines() if "KSP" in l)
        for km in map(float, a[2:] or ("700", "150", "60", "25")):
            def put(mna): return re.sub(r"SMA = [\d.]+", f"SMA = {R + km * 1e3}", orbit(mna, st.UT), count=1)
            c, sc = load("m_night", put(0)); ang = lambda: (latlon(sc.active_vessel.position(sc.bodies["Mun"].reference_frame))[1] - sun(sc)[1] + 180) % 360 - 180
            have = ang(); c.close()
            for away in (105, 150):
                c, sc = load("m_night", put(math.radians(away - have) % (2 * math.pi)))
                cam(sc, 90, 90 if km > 400 else 25, 60); time.sleep(6); print(f"{label} {km:.0f} km: Sun {ang():.0f} deg away, GPU memory {vram()} MB", flush=True)
                for i in range(8): sc.ui_visible = False; time.sleep(0.15); do("screenshot", os.path.abspath(f"{out}/{label}_{km:.0f}_{away}_{i}.png"))
                c.close()
    elif cmd == "low":
        km = float(a[1]) if len(a) > 1 else 23; ut, sla, slo, rate = clock(); text = orbit(0, ut); text = re.sub(r"SMA = [\d.]+", f"SMA = {R + km * 1e3}", text); text = re.sub(r"INC = 0\n", "INC = 90\n", text)
        c, sc = load("m_low", text); v = sc.active_vessel; cam(sc, 180, 10, 40); time.sleep(8); log = os.path.expanduser(f"~/kspfarm/minisystem/{INST}/KSP.log"); start = os.path.getsize(log); t0 = sc.ut; time.sleep(60)
        with open(log, errors="replace") as f: f.seek(start); lines = [l.split("[FrameLog] ")[1].strip() for l in f if "[FrameLog]" in l]
        n, mean, p99, worst = np.array([[float(x) for x in l.split()] for l in lines]).T; f = v.flight(v.orbit.body.reference_frame)
        print(f"{a[0]}: {n.sum():.0f} frames, mean {(n * mean).sum() / n.sum():.1f} ms, 99 % under {np.median(p99):.0f} ms (median of 5 s spans; worst span {p99.max():.0f}), worst frame {worst.max():.0f} ms; game time {sc.ut - t0:.0f} s, speed {f.speed:.0f} m/s, {f.surface_altitude / 1e3:.1f} km above ground"); c.close()
    elif cmd == "ground":
        out, name = a[:2]; la, lo, head = map(float, a[2:5]); el = float(a[5]) if len(a) > 5 else 25; pm = len(a) > 6 and a[6] == "pm"; os.makedirs(out, exist_ok=True); ut, sla, slo, rate = clock()
        x = (math.sin(math.radians(el)) - math.sin(math.radians(la)) * math.sin(math.radians(sla))) / (math.cos(math.radians(la)) * math.cos(math.radians(sla))); away = math.degrees(math.acos(max(-1, min(1, x))))
        t = ut + ((lo + (-away if pm else away) - slo) / rate) % (360 / abs(rate)); h = float(offline(np.array([la]), np.array([lo]))[0])
        c, sc = load("m_ground", landed(la, lo, h + 1, t)); v = sc.active_vessel; f = v.flight(v.orbit.body.reference_frame)
        for tag, p, d, w in (("high", 35, 9000, 10), ("air", 14, 2500, 5), ("low", 8, 300, 4), ("ground", 5, 25, 4)):
            back = np.linspace(0.1, 1.1, 24) * d; dn, de = -math.cos(math.radians(head)), -math.sin(math.radians(head)); g = offline(la + np.degrees(back * dn / R), lo + np.degrees(back * de / R / math.cos(math.radians(la))))
            p = max(p, float(np.degrees(np.arctan2(g - h + back * 0.05 + 1.5, back)).max()))        # the camera does not mind standing inside a hill
            cam(sc, head, p, d); snap(sc, f"{out}/{name}_{tag}.png", w)
        print(f"{name}: {v.situation}, ground {height(sc, la, lo):.1f} m in game, {h:.1f} offline; probe {f.surface_altitude:.1f} m above it, {f.speed:.2f} m/s", flush=True); c.close()
