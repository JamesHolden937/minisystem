"""Procedural weather structure on a sphere for the cloud maps (GPU). A flow field (zonal jets, planetary-wave meanders,
Gaussian vortices) advects a moisture tracer: each texel is traced backwards through the flow and the tracer's initial
field is sampled there, averaged over several diffused trajectories so filaments blur instead of staying hair-thin.
Vorticity, tracer-gradient (front) strength and jet shear give the lifting diagnostics the layer recipes use.
All lengths are angular sizes at stock scale divided by SIZE, i.e. fixed in metres.  Own algorithm, no mod content."""
import numpy as np
import cupy as cp
from PIL import Image
from config import SIZE
import gpuKernels as G

CYC_R = 0.24          # vortex radius (rad) at stock scale
CYC_PER_STOCK = 6     # vortices on the whole stock planet
JET = 0.45            # zonal jet strength (relative flow units)
TRACE_T = 1.2         # integration time
TRACE_STEPS = 64
KAPPA = 1.2e-3       # Lagrangian diffusivity (rad^2 per unit time)
REALISATIONS = 4
HF = 0.4              # weight of the tracer's small-scale seed (the detail pass supplies the finest scales)


def pts(w, h):
    v = (np.arange(h)[:, None] + 0.5) / h; u = (np.arange(w)[None, :] + 0.5) / w
    lat = (0.5 - v) * np.pi; lon = u * 2 * np.pi
    c = np.cos(lat); sh = (h, w)
    return (np.stack([np.broadcast_to(c * np.cos(lon), sh), np.broadcast_to(np.sin(lat), sh), np.broadcast_to(c * np.sin(lon), sh)]),
            np.broadcast_to(lat, sh))


def zonal(stock, h):
    """Latitude profile 0..1 of the stock map (row means, smoothed), resampled to h rows."""
    prof = stock.mean(1)
    k = max(3, len(prof) // 90)
    prof = np.convolve(np.pad(prof, k, mode='edge'), np.ones(2 * k + 1) / (2 * k + 1), 'valid')
    return np.interp((np.arange(h) + 0.5) / h, (np.arange(len(prof)) + 0.5) / len(prof), prof) / 255.0


def flow_grid(wg, hg, seed):
    """Cartesian velocity (3, hg, wg) on the unit sphere."""
    p, lat = pts(wg, hg)
    lam = np.arctan2(p[2], p[0])
    rng = np.random.default_rng(seed)
    ax = np.array([0, 1.0, 0])[:, None, None]
    wz = JET * (np.exp(-((np.abs(lat) - np.radians(48)) / np.radians(16)) ** 2) - 0.37 * np.exp(-((np.abs(lat) - np.radians(15)) / np.radians(14)) ** 2))
    v = np.cross(ax * wz, p, axis=0)
    north = np.stack([-np.sin(lat) * np.cos(lam), np.cos(lat), -np.sin(lat) * np.sin(lam)])
    env = np.exp(-((np.abs(lat) - np.radians(48)) / np.radians(22)) ** 2)
    for m, a in ((4, 0.12), (5, 0.12), (7, 0.12), (9, 0.1), (12, 0.08), (3, 0.1)):
        v += north * (a * np.sin(m * lam + rng.uniform(0, 6.28)) * env)
    for i in range(int(round(CYC_PER_STOCK * SIZE ** 2))):
        la = np.radians(rng.choice([1, -1]) * rng.uniform(15, 75)); lo = rng.uniform(0, 2 * np.pi)
        c = np.array([np.cos(la) * np.cos(lo), np.sin(la), np.cos(la) * np.sin(lo)])
        rho = CYC_R / SIZE * rng.uniform(0.6, 1.4)
        sgn = (1 if la > 0 else -1) * (1 if rng.random() < 0.75 else -1)
        d = np.arccos(np.clip(np.tensordot(c, p, 1), -1, 1)) / rho
        wv = sgn * rng.uniform(1.6, 3.0) * np.exp(-(d / 1.3) ** 2)
        v += np.cross(c[:, None, None] * wv[None], p, axis=0)
    return v.astype(np.float32)


def diagnose(V):
    """Vorticity (cyclonic > 0 in both hemispheres), -divergence and jet shear on the flow grid (numpy, small)."""
    hg, wg = V.shape[1:]
    p, lat = pts(wg, hg)
    lam = np.arctan2(p[2], p[0])
    e = np.stack([-np.sin(lam), np.zeros_like(lam), np.cos(lam)])
    n = np.stack([-np.sin(lat) * np.cos(lam), np.cos(lat), -np.sin(lat) * np.sin(lam)])
    ve = (V * e).sum(0); vn = (V * n).sum(0)
    cl = np.maximum(np.cos(lat), 0.06)
    dl = 2 * np.pi / wg; dp = np.pi / hg
    dlam = lambda f: (np.roll(f, -1, 1) - np.roll(f, 1, 1)) / (2 * dl)
    dphi = lambda f: -np.gradient(f, dp, axis=0)
    zeta = (dlam(vn) - dphi(ve * cl)) / cl * np.sign(np.sin(lat) + 1e-9)
    return zeta, np.abs(dphi(ve)), np.linalg.norm(V, axis=0)


def _blur_wrap(a, k):
    """Box blur of half-width k, periodic in x, clamped in y (cupy)."""
    from cupyx.scipy.ndimage import uniform_filter
    ap = cp.concatenate([a[:, -k:], a, a[:, :k]], 1)
    return uniform_filter(ap, size=2 * k + 1, mode='nearest')[:, k:-k]


def structure2(w, h, stock, seed=5, T=None, steps=None, kappa=None, reals=None, hf=None):
    """dict of float32 cupy (h, w): c, c2 (tracers), speed, vort, conv (front strength), shear."""
    T = TRACE_T if T is None else T; steps = steps or TRACE_STEPS
    kappa = KAPPA if kappa is None else kappa; reals = reals or REALISATIONS; hf = HF if hf is None else hf
    V = flow_grid(1024, 512, seed)
    Vg = cp.asarray(V)
    zlut = zonal(stock, 2048)
    c0 = cp.zeros(w * h, cp.float32); c2 = cp.zeros(w * h, cp.float32)
    for r in range(reals):
        q = G.trace(Vg, w, h, T, steps, kappa if reals > 1 else 0.0, seed * 131 + r)
        a, b = G.tracer(q, zlut, SIZE, seed, hf)
        c0 += a / reals; c2 += b / reals
        del q
    c0 = c0.reshape(h, w); c2 = c2.reshape(h, w)
    zt, sh, sp = (G.resize_wrap(cp.asarray(x.astype(np.float32)), w, h) for x in diagnose(V))
    lat = cp.asarray(((0.5 - (np.arange(h) + 0.5) / h) * np.pi).astype(np.float32))[:, None]
    gy, gx = cp.gradient(_blur_wrap(c0, 5))
    cl = cp.maximum(cp.cos(lat), 0.06)
    cv = cp.hypot(gx / cl, gy)
    return dict(c=c0, c2=c2, speed=sp, vort=zt, conv=cv, shear=sh), Vg
