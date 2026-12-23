"""Reference pictures of every stock body on stock0 (tools/farm/stock0.toml).
  stockTour.py saves OUT               one save per body: a probe 1.4 radii up, the Sun 35 deg behind the camera
  stockTour.py shoot SAVES OUT [Body..]  per body: globe, then a landed probe near high ground: air view, ground view"""
import json, math, os, re, subprocess, sys, time
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
B = json.load(open(f"{ROOT}/data/bodies.json"))
IDX = dict(Kerbin=1, Mun=2, Minmus=3, Moho=4, Eve=5, Duna=6, Ike=7, Jool=8, Laythe=9, Vall=10, Bop=11, Tylo=12, Gilly=13, Pol=14, Dres=15, Eeloo=16)
T = open(os.path.expanduser("~/krpcLab/saves/qs_cold.sfs")).read()
UT = float(re.search(r"UT = ([\d.]+)", T)[1])
VS = list(re.finditer(r"\n\t\tVESSEL\n\t\t\{.*?\n\t\t\}(?=\n)", T, re.S))
DEB = next(v for v in VS if "sit = LANDED" in v.group(0)).group(0)
HEAD = re.sub(r"activeVessel = \d+", "activeVessel = 0", T[:VS[0].start()]); TAIL = T[VS[-1].end():]
def probe():
    b = DEB.replace("type = Debris", "type = Probe").replace("ctrl = False", "ctrl = True").replace("name = launchClamp1", "name = probeCoreOcto.v2")
    b = re.sub(r"\n\t\t\t\t(MODULE|RESOURCE)\n\t\t\t\t\{.*?\n\t\t\t\t\}(?=\n)", "", b, flags=re.S)
    return re.sub(r"\n\t\t\t(landedAt|displaylandedAt) = [^\n]*", "", b)
def orbit(b, sma, mna, ref):
    o = f"\n\t\t\tORBIT\n\t\t\t{{\n\t\t\t\tSMA = {sma}\n\t\t\t\tECC = 0\n\t\t\t\tINC = 0\n\t\t\t\tLPE = 0\n\t\t\t\tLAN = 0\n\t\t\t\tMNA = {mna}\n\t\t\t\tEPH = {UT}\n\t\t\t\tREF = {ref}\n\t\t\t}}"
    return re.sub(r"\n\t\t\tORBIT\n\t\t\t\{.*?\n\t\t\t\}", o, b, count=1, flags=re.S)
def sunward(name):          # direction of the Sun from the body, radians in the orbital reference plane
    b = B[name]
    if b["parent"] != "Sun": return sunward(b["parent"])
    e = b["ecc"]; M = b["mean_anomaly_epoch"] + 2 * math.pi * (UT - b["epoch"]) / b["period"]; E = M
    for _ in range(50): E = M + e * math.sin(E)
    nu = 2 * math.atan2(math.sqrt(1 + e) * math.sin(E / 2), math.sqrt(1 - e) * math.cos(E / 2))
    return math.radians(b["lan_deg"] + b["argpe_deg"]) + nu + math.pi
def saves(out):
    os.makedirs(out, exist_ok=True)
    for n, i in IDX.items():
        b = probe().replace("sit = LANDED", "sit = ORBITING").replace("landed = True", "landed = False")
        open(f"{out}/t_orb_{n}.sfs", "w").write(HEAD + orbit(b, 2.4 * B[n]["radius"], (sunward(n) + math.radians(35)) % (2 * math.pi), i) + TAIL)
def landed(out, n, lat, lon, alt):
    b = orbit(probe(), B[n]["radius"], 0, IDX[n])
    for k, v in (("lat", lat), ("lon", lon), ("alt", alt)): b = re.sub(rf"\n(\t\t\t){k} = [^\n]*", rf"\n\g<1>{k} = {v}", b, count=1)
    open(f"{out}/t_gnd_{n}.sfs", "w").write(HEAD + b + TAIL)
def do(*a): return subprocess.run(["kspfarm", "do", "stock0", *a], check=True, capture_output=True, text=True).stdout
def shoot(sv, out, names):
    import krpc
    os.makedirs(out, exist_ok=True)
    for n in names:
        t0 = time.time(); do("load", f"default/t_orb_{n}", "scene=flight")
        c = krpc.connect(name="tour", address="127.0.0.1", port=50230); sc = c.space_center; v = sc.active_vessel; body = v.orbit.body
        assert body.name == n, (body.name, n)
        def cam(h, p, d):
            m = sc.camera; m.mode = type(m.mode).free; m.heading, m.pitch, m.distance = h, p, d
        def snap(tag, wait=6):
            time.sleep(wait); sc.ui_visible = False; time.sleep(.5); do("screenshot", os.path.abspath(f"{out}/{n}_{tag}.png"))
        cam(0, 90, 60); snap("globe", 8)
        if n == "Jool": print(n, "ok", round(time.time() - t0)); c.close(); continue
        s = sc.bodies["Sun"].position(body.reference_frame); r = math.sqrt(sum(x * x for x in s))
        slat, slon = math.degrees(math.asin(s[1] / r)), math.degrees(math.atan2(s[2], s[0]))
        best = None         # landing site: Sun 25-50 deg up, dry, fairly level, much higher ground a few km away
        R = B[n]["radius"]; step = lambda km: math.degrees(km * 1000 / R); far = min(8, R / 1e4)
        H = lambda la, lo: body.surface_height(la, (lo + 180) % 360 - 180)
        for la in range(-50, 51, 10):
            for dl in (-60, -54, -48, -42, 42, 48, 54, 60):
                lo = slon + dl
                el = 90 - math.degrees(math.acos(max(-1, min(1, math.sin(math.radians(la)) * math.sin(math.radians(slat)) + math.cos(math.radians(la)) * math.cos(math.radians(slat)) * math.cos(math.radians(dl))))))
                if not 22 < el < 50: continue
                h = H(la, lo)
                if h < 15: continue
                k = 1 / math.cos(math.radians(la)); a = step(far); q = step(0.1)
                ring = [H(la + a * math.cos(x), lo + a * k * math.sin(x)) for x in (i * math.pi / 4 for i in range(8))]
                near = max(abs(H(la + q * math.cos(x), lo + q * k * math.sin(x)) - h) for x in (i * math.pi / 2 for i in range(4)))
                score = max(ring) - h - 25 * max(0, near - 8)
                if best is None or score > best[0]: i = ring.index(max(ring)); best = (score, la, (lo + 180) % 360 - 180, h, i * 45, el)
        sc_, la, lo, h, az, el = best; c.close()
        landed(sv, n, la, lo, h + 1); subprocess.run(["kspfarm", "save", "push", sv, "stock0"], check=True, capture_output=True)
        do("load", f"default/t_gnd_{n}", "scene=flight")
        c = krpc.connect(name="tour", address="127.0.0.1", port=50230); sc = c.space_center; v = sc.active_vessel
        cam(az, 14, min(2500, R / 60)); snap("air", 10); cam(az, 7, 30); snap("ground", 8)
        print(n, f"site {la},{lo:.1f} h {h:.0f} m, high ground {sc_:.0f} m up towards {az}, Sun {el:.0f} deg, {time.time() - t0:.0f} s", flush=True); c.close()
if __name__ == "__main__":
    if sys.argv[1] == "saves": saves(sys.argv[2])
    else: shoot(sys.argv[2], sys.argv[3], sys.argv[4:] or list(IDX))
