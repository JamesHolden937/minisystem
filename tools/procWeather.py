"""Procedural *weather* structure on a sphere for the cloud maps: zonal climatology (taken from the stock map's latitude
profile) + warped synoptic patches + spiral cyclones + ridged frontal filaments. All sizes are in metres, so at x SIZE
there are SIZE^2 times as many systems of the same size as stock.  Own algorithm, nothing copied from the mods."""
import numpy as np
from procClouds import vnoise, SIZE

# stock-scale (SIZE = 1) physical lengths, as a fraction of the planet radius (the stock Kerbin hurricanes span ~0.2 R)
CYC_R = 0.24          # cyclone radius (angular, rad) at stock scale
CYC_PER_STOCK = 6     # cyclones on the whole stock planet


def unit(v):
    return v / np.linalg.norm(v, axis=0, keepdims=True)


def pts(w, h):
    v = (np.arange(h)[:, None] + 0.5) / h; u = (np.arange(w)[None, :] + 0.5) / w
    lat = (0.5 - v) * np.pi; lon = u * 2 * np.pi
    c = np.cos(lat); sh = (h, w)
    return (np.stack([np.broadcast_to(c * np.cos(lon), sh), np.broadcast_to(np.sin(lat), sh), np.broadcast_to(c * np.sin(lon), sh)]),
            np.broadcast_to(lat, sh))


def fbm(p, f0, octaves, seed, gain=0.55):
    out = 0; a = 1.0; tot = 0
    for k in range(octaves):
        out = out + a * vnoise(p * f0 * 2 ** k + 31.7 * k, seed + k); tot += a; a *= gain
    return out / tot


def warp(p, f, amp, seed):
    d = np.stack([fbm(p, f, 3, seed + 10 * i) for i in range(3)])
    return p + amp * d


def cyclones(p, lat, seed, rng_scale=1.0, n=None, arms=True):
    """Sum of spiral systems. Returns (coverage 0..1, core 0..1)."""
    rng = np.random.default_rng(seed)
    n = n or int(round(CYC_PER_STOCK * SIZE ** 2))
    cov = np.zeros(lat.shape, np.float32); core = np.zeros(lat.shape, np.float32)
    north = np.array([0, 1.0, 0])
    for i in range(n):
        # mid latitudes mostly (storm tracks), some tropical
        la = np.radians(rng.choice([1, -1]) * rng.uniform(18, 72))
        lo = rng.uniform(0, 2 * np.pi)
        c = np.array([np.cos(la) * np.cos(lo), np.sin(la), np.cos(la) * np.sin(lo)])
        rho = CYC_R / SIZE * rng.uniform(0.6, 1.5) * rng_scale
        hem = 1.0 if la > 0 else -1.0
        e = unit(np.cross(north, c)[:, None])[:, 0]; nn = np.cross(c, e)
        d = np.tensordot(c, p, 1)
        dlt = np.arccos(np.clip(d, -1, 1))
        m = dlt < 3.2 * rho
        if not m.any():
            continue
        t = p[:, m] - c[:, None] * d[m]
        beta = np.arctan2(np.tensordot(nn, t, 1), np.tensordot(e, t, 1))
        x = dlt[m] / rho
        phase = 2 * hem * beta - 4.5 * np.log(x + 0.12) + rng.uniform(0, 6.28)
        arm = 0.5 + 0.5 * np.cos(phase)
        body = np.exp(-(x / 1.5) ** 2)
        eye = np.clip((x - 0.1) / 0.25, 0, 1)
        val = body * eye * ((0.45 + 0.55 * arm) if arms else 1.0) * rng.uniform(0.7, 1.0)
        cov[m] = np.maximum(cov[m], val.astype(np.float32))
        core[m] = np.maximum(core[m], (np.exp(-(x / 0.7) ** 2) * eye).astype(np.float32))
    return cov, core


def fronts(p, lat, seed, f=1.6):
    """Thin warped sheets: ridged noise, strongest in the mid latitudes."""
    q = warp(p, f * 0.5 * SIZE, 0.35, seed)
    r = 1 - np.abs(fbm(q, f * SIZE, 2, seed + 99, 0.4))
    r = np.clip(r, 0, 1) ** 3
    mid = np.exp(-((np.abs(lat) - np.radians(48)) / np.radians(28)) ** 2)
    return (r * (0.35 + 0.65 * mid)).astype(np.float32)


def zonal(stock, h):
    """Latitude profile 0..1 of the stock map (row means, smoothed), resampled to h rows."""
    prof = stock.mean(1)
    k = max(3, len(prof) // 90)
    prof = np.convolve(np.pad(prof, k, mode='edge'), np.ones(2 * k + 1) / (2 * k + 1), 'valid')
    return np.interp((np.arange(h) + 0.5) / h, (np.arange(len(prof)) + 0.5) / len(prof), prof)[:, None] / 255.0


def structure(w, h, stock, seed=5):
    p, lat = pts(w, h)
    z = zonal(stock, h) * np.ones((1, w), np.float32)
    n1 = fbm(warp(p, 0.9 * SIZE, 0.35, seed), 1.4 * SIZE, 3, seed + 3, 0.5)      # synoptic patches, ~stock-size features
    cyc, core = cyclones(p, lat, seed + 7)
    fr = fronts(p, lat, seed + 11)
    return dict(z=z.astype(np.float32), n1=n1.astype(np.float32), cyc=cyc, core=core, fr=fr)


def mix_coverage(s, k=(1.0, 0.9, 1.1, 0.7)):
    return k[0] * s['z'] + k[1] * s['n1'] * 0.5 + k[2] * s['cyc'] * 0.8 + k[3] * s['fr'] * 0.5


def mix_type(s):
    return 0.9 * s['core'] + 0.5 * s['cyc'] + 0.3 * s['fr'] + 0.25 * s['n1'] + 0.2 * s['z']


# ---- v2: structure from a flow field ---------------------------------------------------------------------------------
def flow_grid(wg, hg, seed, jets=True):
    """Cartesian velocity (3, hg, wg) on the unit sphere: dp/dt = Omega(p) x p with Omega a sum of rotations about vortex
    axes + a latitude-dependent zonal rotation + a planetary wave meander."""
    p, lat = pts(wg, hg)
    lam = np.arctan2(p[2], p[0])
    rng = np.random.default_rng(seed)
    Om = np.zeros_like(p)
    ax = np.array([0, 1.0, 0])[:, None, None]
    # zonal jets: westerlies in mid latitudes, easterlies in the tropics, calm poles
    wz = (0.6 * np.exp(-((np.abs(lat) - np.radians(48)) / np.radians(16)) ** 2)
          - 0.22 * np.exp(-((np.abs(lat) - np.radians(15)) / np.radians(14)) ** 2))
    Om += ax * wz
    # planetary waves: the jet meanders (wavenumber 4..6), as a north/south velocity
    north = np.stack([-np.sin(lat) * np.cos(lam), np.cos(lat), -np.sin(lat) * np.sin(lam)])
    for m, a, ph in ((4, 0.12, rng.uniform(0, 6.28)), (5, 0.12, rng.uniform(0, 6.28)), (7, 0.12, rng.uniform(0, 6.28)), (9, 0.1, rng.uniform(0, 6.28)), (12, 0.08, rng.uniform(0, 6.28)), (3, 0.1, rng.uniform(0, 6.28))):
        env = np.exp(-((np.abs(lat) - np.radians(48)) / np.radians(22)) ** 2)
        Om += 0  # (velocity added below as direct v)
    v = np.cross(Om, p, axis=0)
    for m, a, ph in ((4, 0.12, rng.uniform(0, 6.28)), (5, 0.12, rng.uniform(0, 6.28)), (7, 0.12, rng.uniform(0, 6.28)), (9, 0.1, rng.uniform(0, 6.28)), (12, 0.08, rng.uniform(0, 6.28)), (3, 0.1, rng.uniform(0, 6.28))):
        env = np.exp(-((np.abs(lat) - np.radians(48)) / np.radians(22)) ** 2)
        v += north * (a * np.sin(m * lam + ph) * env)
    # vortices: rotation about their own axis, sign by hemisphere (cyclones) with some opposite-signed ones
    n = int(round(CYC_PER_STOCK * SIZE ** 2))
    for i in range(n):
        la = np.radians(rng.choice([1, -1]) * rng.uniform(15, 75)); lo = rng.uniform(0, 2 * np.pi)
        c = np.array([np.cos(la) * np.cos(lo), np.sin(la), np.cos(la) * np.sin(lo)])
        rho = CYC_R / SIZE * rng.uniform(0.6, 1.4)
        sgn = (1 if la > 0 else -1) * (1 if rng.random() < 0.75 else -1)
        d = np.arccos(np.clip(np.tensordot(c, p, 1), -1, 1)) / rho
        w = sgn * rng.uniform(1.6, 3.0) * np.exp(-(d / 1.3) ** 2)
        v += np.cross(c[:, None, None] * w[None], p, axis=0)
    return v.astype(np.float32)


def diagnose(V, w, h):
    """Vorticity (signed so cyclonic > 0 in both hemispheres), convergence and jet shear from the flow grid, resampled to w x h."""
    from PIL import Image
    hg, wg = V.shape[1:]
    p, lat = pts(wg, hg)
    lam = np.arctan2(p[2], p[0])
    e = np.stack([-np.sin(lam), np.zeros_like(lam), np.cos(lam)])
    n = np.stack([-np.sin(lat) * np.cos(lam), np.cos(lat), -np.sin(lat) * np.sin(lam)])
    ve = (V * e).sum(0); vn = (V * n).sum(0)
    cl = np.maximum(np.cos(lat), 0.06)
    dl = 2 * np.pi / wg; dp = np.pi / hg
    dlam = lambda f: (np.roll(f, -1, 1) - np.roll(f, 1, 1)) / (2 * dl)
    dphi = lambda f: -np.gradient(f, dp, axis=0)          # rows run north -> south
    zeta = (dlam(vn) - dphi(ve * cl)) / cl
    div = (dlam(ve) + dphi(vn * cl)) / cl
    zeta = zeta * np.sign(np.sin(lat) + 1e-9)             # cyclonic positive in both hemispheres
    shear = np.abs(dphi(ve))
    up = lambda f: np.array(Image.fromarray(f.astype(np.float32), 'F').resize((w, h), Image.BICUBIC))
    return up(zeta), up(-div), up(shear)


def _interp(V, p):
    hg, wg = V.shape[1:]
    lam = np.arctan2(p[2], p[0]) % (2 * np.pi); lat = np.arcsin(np.clip(p[1], -1, 1))
    x = lam / (2 * np.pi) * wg - 0.5; y = (0.5 - lat / np.pi) * hg - 0.5
    x0 = np.floor(x).astype(np.int64); y0 = np.floor(y).astype(np.int64); fx = (x - x0).astype(np.float32); fy = (y - y0).astype(np.float32)
    xa = x0 % wg; xb = (x0 + 1) % wg; ya = np.clip(y0, 0, hg - 1); yb = np.clip(y0 + 1, 0, hg - 1)
    return (V[:, ya, xa] * ((1 - fx) * (1 - fy)) + V[:, ya, xb] * (fx * (1 - fy)) + V[:, yb, xa] * ((1 - fx) * fy) + V[:, yb, xb] * (fx * fy))


def trace_back(V, p, T=3.0, steps=90):
    """Departure points: integrate the flow backwards for time T (RK2), renormalising onto the sphere."""
    dt = -T / steps
    q = p.astype(np.float32).copy()
    for _ in range(steps):
        k1 = _interp(V, q)
        qm = q + 0.5 * dt * k1; qm /= np.linalg.norm(qm, axis=0, keepdims=True)
        q = q + dt * _interp(V, qm); q /= np.linalg.norm(q, axis=0, keepdims=True)
    return q


def structure2(w, h, stock, seed=5, T=3.0, steps=90):
    V = flow_grid(1024, 512, seed)
    p, lat = pts(w, h)
    q = trace_back(V, p.reshape(3, -1), T, steps).reshape(3, h, w)
    z = zonal(stock, h)
    # initial tracer: climatology + synoptic-scale patches + a few broad moist/dry regions
    lq = np.arcsin(np.clip(q[1], -1, 1))
    zq = np.interp((0.5 - lq / np.pi), (np.arange(len(z)) + 0.5) / len(z), z[:, 0])
    c0 = zq + 0.45 * fbm(q, 1.6 * SIZE, 3, seed + 5, 0.55) + 0.3 * fbm(q, 0.7 * SIZE, 2, seed + 9, 0.5) + 0.35 * fbm(q, 9 * SIZE, 4, seed + 13, 0.6)
    c2 = 0.5 * zq + 0.6 * fbm(q, 2.2 * SIZE, 4, seed + 21, 0.55) + 0.3 * fbm(q, 8 * SIZE, 3, seed + 25, 0.6)
    sp = np.linalg.norm(_interp(V, p.reshape(3, -1)), axis=0).reshape(h, w)
    zt, cv, sh = diagnose(V, w, h)
    # fronts: strength of the tracer gradient (physical, per metre), the proxy for lifting along frontal zones
    k = 5
    box = lambda a, ax: np.apply_along_axis(lambda r: np.convolve(np.pad(r, k, mode='wrap' if ax else 'edge'), np.ones(2 * k + 1) / (2 * k + 1), 'valid'), ax, a)
    cs = box(box(c0, 1), 0)                                     # blur over ~10 working texels so only real fronts count
    gy_, gx_ = np.gradient(cs)
    cl = np.maximum(np.cos(lat), 0.06)
    cv = np.hypot(gx_ / cl, gy_)
    return dict(c=c0.astype(np.float32), c2=c2.astype(np.float32), speed=sp.astype(np.float32), vort=zt.astype(np.float32), conv=cv.astype(np.float32), shear=sh.astype(np.float32))
