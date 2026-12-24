"""Test of the squashed Tylo on oblate0 (kRPC 50240):  oblateTest.py saves | land | orbit
land: a probe on the ground at each latitude: altitude, felt gravity, lean, drift over 60 s, landed time warp, drift after it.
orbit: a probe 15 km above the equator ground: orbit, warp limits, still there after one lap."""
import math, os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.dirname(HERE)]
import stockTour as st, oblateTylo as ob
OUT = f"{st.ROOT}/logs/oblate"; LATS = [0, 20, 40, 60, 85]; TYLO = 12
def saves():
    os.makedirs(OUT, exist_ok=True)
    for la in LATS:
        b = st.orbit(st.probe(), ob.RP, 0, TYLO)
        for k, v in (("lat", la), ("lon", 30), ("alt", float(ob.radius(math.radians(la)) - ob.RP) + 1)): b = st.re.sub(rf"\n(\t\t\t){k} = [^\n]*", rf"\n\g<1>{k} = {v}", b, count=1)
        open(f"{OUT}/ob_{la}.sfs", "w").write(st.HEAD + b + st.TAIL)
    b = st.probe().replace("sit = LANDED", "sit = ORBITING").replace("landed = True", "landed = False")
    open(f"{OUT}/ob_orb.sfs", "w").write(st.HEAD + st.orbit(b, ob.RE + 15e3, 0, TYLO) + st.TAIL)
def do(*a): return subprocess.run(["kspfarm", "do", "oblate0", *a], check=True, capture_output=True, text=True, timeout=120).stdout
def conn():
    import krpc
    return krpc.connect(name="ob", address="127.0.0.1", port=50240)
def where(v): f = v.flight(v.orbit.body.reference_frame); return f.latitude, f.longitude, f.mean_altitude, f.surface_altitude
def moved(a, b, r): return r * math.hypot(math.radians(b[0] - a[0]), math.radians(b[1] - a[1]) * math.cos(math.radians(a[0])))
def land():
    for la in LATS:
        do("load", f"default/ob_{la}", "scene=flight"); c = conn(); sc = c.space_center; v = sc.active_vessel; b = v.orbit.body
        if la == LATS[0]: print("body", b.name, "R", b.equatorial_radius, "GM %.5e" % b.gravitational_parameter, "day", b.rotational_period, "SOI %.4e" % b.sphere_of_influence, "g", b.surface_gravity, flush=True)
        time.sleep(8); p0 = where(v); r = b.equatorial_radius + p0[2]; g = []
        t0 = sc.ut
        while sc.ut < t0 + 60: g.append(v.flight().g_force); time.sleep(.5)
        p1 = where(v); sit = v.situation.name; d = 0.05; h = lambda x: b.surface_height(x, p0[1])
        n = sc.ut; mx = sc.maximum_rails_warp_factor; sc.rails_warp_factor = 4; time.sleep(8); got = sc.rails_warp_factor; sc.rails_warp_factor = 0; time.sleep(4); p2 = where(v)
        want = float(ob.radius(math.radians(p0[0])) - ob.RP)
        print(f"lat {la}: {sit}, alt {p1[2]:.0f} (design ground {want:.0f}), above ground {p1[3]:.1f}, felt {sorted(g)[len(g)//2]:.3f} g (design {ob.feltG(math.radians(la)):.3f}), "
              f"lean {ob.lean(ob.M, math.radians(la)):.1f}, moved {moved(p0, p1, r):.1f} m in 60 s, warp max {mx} used {got} for {sc.ut - n:.0f} s, moved {moved(p1, p2, r):.1f} m, now {v.situation.name}", flush=True); c.close()
def orbit():
    do("load", "default/ob_orb", "scene=flight"); c = conn(); sc = c.space_center; v = sc.active_vessel; o = v.orbit; time.sleep(5)
    print("orbit Pe/Ap alt", round(o.periapsis_altitude), round(o.apoapsis_altitude), "period", round(o.period), "above ground", round(where(v)[3]), "speed over ground", round(v.flight(o.body.reference_frame).speed), v.situation.name, "warp max", sc.maximum_rails_warp_factor, flush=True)
    t = sc.ut; pe = o.periapsis_altitude; sc.rails_warp_factor = 4; lo = 1e9
    while sc.ut < t + o.period and sc.rails_warp_factor > 0: lo = min(lo, where(v)[3]); time.sleep(.3)
    got = sc.rails_warp_factor; sc.rails_warp_factor = 0; time.sleep(4)
    print(f"warped {sc.ut - t:.0f} s at factor {got}, lowest above ground {lo:.0f}, Pe change {o.periapsis_altitude - pe:.1f} m, {v.situation.name}"); c.close()
if __name__ == "__main__": dict(saves=saves, land=land, orbit=orbit)[sys.argv[1]]()
