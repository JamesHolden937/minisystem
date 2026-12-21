#!/usr/bin/env python3
"""Exemplar patchwork ("texture bombing") of a stock cloud map onto the x SIZE planet at the stock map's own km scale.

The new sphere is covered by overlapping patches (jittered 3D lattice, ~`spacing_km` apart). Each patch shows the stock map
around a random point of about the same latitude, north kept up (zonal streaks stay zonal), with distances in km preserved
(local exponential map, new radius -> stock radius). Patches are blended with sharp weights so seams are narrow. Used for
layers that have no painter tiles (SPVE's Laythe rain overcast / rain type / fog). Same seed + spacing = same patches,
so a coverage map and its type map line up."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np, cupy as cp
import gpuKernels as G
import cloudCascade as CC

SRC = CC.SRC.split('extern "C" __global__ void cascade')[0] + r'''
__device__ void frame(const float* c, float* e, float* n) {        // east, north at unit vector c (y = polar axis)
    float ex = -c[2], ez = c[0], l = sqrtf(ex * ex + ez * ez) + 1e-7f;
    e[0] = ex / l; e[1] = 0.f; e[2] = ez / l;
    n[0] = c[1] * e[2] - c[2] * e[1]; n[1] = c[2] * e[0] - c[0] * e[2]; n[2] = c[0] * e[1] - c[1] * e[0];
}
__device__ float sampleE(const float* E, int we, int he, const float* q) {
    float lat = asinf(fmaxf(-1.f, fminf(1.f, q[1]))), lon = atan2f(q[2], q[0]);
    float x = (lon / (2.f * (float)PI)) * we - 0.5f, y = (0.5f - lat / (float)PI) * he - 0.5f;
    x = x - floorf(x / we) * we; y = fminf(fmaxf(y, 0.f), he - 1.001f);
    int x0 = (int)floorf(x), y0 = (int)floorf(y); float fx = x - x0, fy = y - y0;
    int x1 = (x0 + 1) % we; x0 %= we;
    const float* r0 = E + (long)y0 * we; const float* r1 = r0 + we;
    return (r0[x0] * (1.f - fx) + r0[x1] * fx) * (1.f - fy) + (r1[x0] * (1.f - fx) + r1[x1] * fx) * fy;
}
__device__ float sampleLL(const float* A, int wa, int ha, float lat, float lon) {   // lat-lon grid, bilinear
    float x = (lon / (2.f * (float)PI)) * wa - 0.5f, y = (0.5f - lat / (float)PI) * ha - 0.5f;
    x = x - floorf(x / wa) * wa; y = fminf(fmaxf(y, 0.f), ha - 1.001f);
    int x0 = (int)floorf(x), y0 = (int)floorf(y); float fx = x - x0, fy = y - y0;
    int x1 = (x0 + 1) % wa; x0 %= wa;
    const float* r0 = A + (long)y0 * wa; const float* r1 = r0 + wa;
    return (r0[x0] * (1.f - fx) + r0[x1] * fx) * (1.f - fy) + (r1[x0] * (1.f - fx) + r1[x1] * fx) * fy;
}
extern "C" __global__ void bomb(float* out, const float* E, int we, int he, int w, int h, float Rn, float Rs, float cell,
                                int seed, float rotj, float latj, float sharp,
                                const float* L, const float* T, int wl, int hl, int K, float warpA, int vp) {
    long idx = blockIdx.x * (long)blockDim.x + threadIdx.x;
    if (idx >= (long)w * h) return;
    int r = (int)(idx / w), cc = (int)(idx % w);
    double lat = (0.5 - (r + 0.5) / h) * PI, lon = (cc + 0.5) / w * 2.0 * PI, cl = cos(lat);
    float p[3] = {(float)(cl * cos(lon)), (float)sin(lat), (float)(cl * sin(lon))};
    // wavy seams: patch weights use a noise-displaced point
    float pw[3];
    for (int k = 0; k < 3; k++) pw[k] = p[k] + warpA * cell * fbm(p[0], p[1], p[2], 1.5 / cell, 3, 0.5f, seed + 31 + 7 * k);
    double X = pw[0] / cell, Y = pw[1] / cell, Z = pw[2] / cell;
    int ix = (int)floor(X), iy = (int)floor(Y), iz = (int)floor(Z);
    u32 sm = smix(seed);
    float s = 0.f, W = 0.f, W2 = 0.f, best = 1e9f, sbest = 0.f;
    for (int dx = -1; dx <= 1; dx++) for (int dy = -1; dy <= 1; dy++) for (int dz = -1; dz <= 1; dz++) {
        int ax = ix + dx, ay = iy + dy, az = iz + dz;
        float j[3]; jit(ax, ay, az, sm, j);
        float c[3] = {(ax + j[0]) * cell, (ay + j[1]) * cell, (az + j[2]) * cell};
        float cn = sqrtf(c[0] * c[0] + c[1] * c[1] + c[2] * c[2]);
        if (cn < 1e-6f) continue;
        c[0] /= cn; c[1] /= cn; c[2] /= cn;
        float d0 = p[0] - c[0], d1 = p[1] - c[1], d2 = p[2] - c[2];
        float w0 = pw[0] - c[0], w1 = pw[1] - c[1], w2 = pw[2] - c[2];
        float dd = (w0 * w0 + w1 * w1 + w2 * w2) / (cell * cell);
        if (dd > 4.f) continue;
        float e[3], n[3]; frame(c, e, n);
        float u = Rn * (d0 * e[0] + d1 * e[1] + d2 * e[2]), v = Rn * (d0 * n[0] + d1 * n[1] + d2 * n[2]);
        float a = rotj * hv(ax, ay, az, sm ^ 0x68e31da4u);
        float ca = cosf(a), sa = sinf(a), uu = ca * u - sa * v, vv = sa * u + ca * v;
        float latc = asinf(fmaxf(-1.f, fminf(1.f, c[1])));
        // exemplar centre: of K random points near this latitude, the one whose stock large-scale value best matches the target here
        float tgt = sampleLL(T, wl, hl, latc, atan2f(c[2], c[0]));
        float latd = latc, lond = 0.f, bd = 1e30f;
        for (int k = 0; k < K; k++) {
            u32 sk = sm ^ (0x1b873593u * (u32)(k + 1));
            float la = fmaxf(-1.5f, fminf(1.5f, latc + latj * hv(ax, ay, az, sk)));
            float lo = (float)PI * (1.f + hv(ax, ay, az, sk ^ 0xcc9e2d51u));
            float dv = fabsf(sampleLL(L, wl, hl, la, lo) - tgt);
            if (dv < bd) { bd = dv; latd = la; lond = lo; }
        }
        float dv[3] = {cosf(latd) * cosf(lond), sinf(latd), cosf(latd) * sinf(lond)};
        float ed[3], nd[3]; frame(dv, ed, nd);
        float rho = sqrtf(uu * uu + vv * vv) / Rs, q[3];
        if (rho < 1e-7f) { q[0] = dv[0]; q[1] = dv[1]; q[2] = dv[2]; }
        else {
            float sr = sinf(rho) / (rho * Rs), cr = cosf(rho);
            for (int k = 0; k < 3; k++) q[k] = dv[k] * cr + (uu * ed[k] + vv * nd[k]) * sr;
        }
        float val = sampleE(E, we, he, q);
        if (dd < best) { best = dd; sbest = val; }
        float wt = __expf(-sharp * dd);          // soft nearest-patch: never a gap, seams ~cell/sharp wide
        s += wt * val; W += wt; W2 += wt * wt;
    }
    out[idx] = W > 1e-12f ? (vp ? s / sqrtf(W2) : s / W) : sbest;   // vp: variance-preserving (zero-mean detail)
}
'''
_bomb = cp.RawModule(code=SRC).get_function('bomb')


def blur(E, R_stock, km):
    """Stock map blurred at ~km (gaussian sigma on the stock sphere; x sigma in km at every latitude), full size."""
    from cupyx.scipy.ndimage import gaussian_filter1d
    E = cp.asarray(E, cp.float32); he, we = E.shape
    s = km * 1000.0 / (2 * np.pi * R_stock / we)
    out = gaussian_filter1d(E, s, axis=0, mode='reflect')
    lat = (0.5 - (np.arange(he) + 0.5) / he) * np.pi
    for k in np.unique(np.minimum(np.round(np.log2(1 / np.maximum(np.cos(lat), 1e-3)) * 4), 40)):
        rows = np.nonzero(np.minimum(np.round(np.log2(1 / np.maximum(np.cos(lat), 1e-3)) * 4), 40) == k)[0]
        out[rows] = gaussian_filter1d(out[rows], min(s * 2 ** (k / 4), we / 4), axis=1, mode='wrap')
    return out


def lowpass(E, R_stock, km, wl=1024):
    """Stock map blurred at ~km (gaussian sigma in texels of the equator), as a wl x wl/2 lat-lon grid (steering only)."""
    from cupyx.scipy.ndimage import gaussian_filter1d
    E = cp.asarray(E, cp.float32); he, we = E.shape
    s = km * 1000.0 / (2 * np.pi * R_stock / we)
    L = gaussian_filter1d(gaussian_filter1d(E, s, axis=1, mode='wrap'), s, axis=0, mode='reflect')
    return G.resize_wrap(L, wl, wl // 2)


def target(latent, L):
    """latent (any lat-lon size) -> L's grid, quantile-mapped row by row onto L's values (same latitude, same distribution)."""
    hl, wl = L.shape
    t = G.resize_wrap(cp.asarray(latent, cp.float32), wl, hl)
    rank = cp.argsort(cp.argsort(t, axis=1), axis=1)
    return cp.take_along_axis(cp.sort(L, axis=1), rank, axis=1)


def run(E, w, h, R_new, R_stock, spacing_km, seed, latent=None, L=None, lp_km=None, K=24, rot_deg=12.0, lat_jitter_deg=6.0,
        sharp=10.0, warp=0.35, vp=False):
    """E: stock map (h_e, w_e). latent: large-scale field on the new sphere (lat-lon), steers which stock piece goes where.
    -> (h, w) cupy float32 patchwork at the stock km scale."""
    E = cp.ascontiguousarray(cp.asarray(E, cp.float32))
    he, we = E.shape
    if L is None:                       # steering map: the map's own large scale (pass a shared one to line maps up)
        L = lowpass(E, R_stock, lp_km or 0.5 * spacing_km)
    T = target(latent, L) if latent is not None else L.copy()
    if latent is None:
        K = 1
    out = cp.empty((h, w), cp.float32)
    g, b = G._grid(h * w)
    _bomb(g, b, (out, E, np.int32(we), np.int32(he), np.int32(w), np.int32(h), np.float32(R_new), np.float32(R_stock),
                 np.float32(spacing_km * 1000.0 / R_new), np.int32(seed), np.float32(np.radians(rot_deg)),
                 np.float32(np.radians(lat_jitter_deg)), np.float32(sharp),
                 cp.ascontiguousarray(L), cp.ascontiguousarray(T), np.int32(L.shape[1]), np.int32(L.shape[0]), np.int32(K), np.float32(warp), np.int32(vp)))
    return out


_JFA = cp.RawKernel(r'''
extern "C" __global__ void jfa(const int* src, int* dst, int w, int h, int k) {
    int i = blockIdx.x * blockDim.x + threadIdx.x;
    if (i >= w * h) return;
    int r = i / w, c = i % w;
    const double PI = 3.141592653589793;
    double la = (0.5 - (r + 0.5) / h) * PI, lo = (c + 0.5) / w * 2.0 * PI;
    double p0 = cos(la) * cos(lo), p1 = cos(la) * sin(lo), p2 = sin(la);
    int best = src[i]; double bd = -2.0;
    if (best >= 0) { int sr = best / w, sc = best % w; double a = (0.5 - (sr + 0.5) / h) * PI, b = (sc + 0.5) / w * 2.0 * PI;
                     bd = p0 * cos(a) * cos(b) + p1 * cos(a) * sin(b) + p2 * sin(a); }
    for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++) {
        int rr = r + dy * k; if (rr < 0 || rr >= h) continue;
        int cc = ((c + dx * k) % w + w) % w;
        int s = src[rr * w + cc]; if (s < 0) continue;
        int sr = s / w, sc = s % w; double a = (0.5 - (sr + 0.5) / h) * PI, b = (sc + 0.5) / w * 2.0 * PI;
        double d = p0 * cos(a) * cos(b) + p1 * cos(a) * sin(b) + p2 * sin(a);     // cosine of the angle: larger = nearer
        if (d > bd) { bd = d; best = s; }
    }
    dst[i] = best;
}''', 'jfa')

SDF_K = 83300.0      # stock .sdf value per radian of great-circle distance to the nearest cloud (fit: Laythe pyro r 0.999,
                     # Duna maps the same constant, so the game multiplies by the body's radius)


def sdf(cov, w=2048, h=1024, thr=0.5, safety=0.9, margin=300.0):
    """Signed-distance file body for a coverage map (cupy (H, W), 0..255): uint16 (h, w), angular distance to the nearest
    covered texel (coverage > thr after max-pooling, so it never overstates), x SDF_K, shrunk by `safety` and `margin`."""
    from cupyx.scipy import ndimage as cnd
    H, W = cov.shape
    fy, fx = H // h, W // w
    c = cp.asarray(cov, cp.float32)[:h * fy, :w * fx].reshape(h, fy, w, fx).max((1, 3))
    c = cnd.maximum_filter(c, size=3, mode=('nearest', 'wrap'))        # one texel of slack against bilinear filtering
    seed = cp.where(c > thr, cp.arange(w * h, dtype=cp.int32).reshape(h, w), -1).astype(cp.int32).ravel()
    a, b = seed.copy(), cp.empty_like(seed)
    k = max(w, h) // 2
    steps = []
    while k >= 1:
        steps.append(k); k //= 2
    steps += [2, 1]                                                   # JFA+2: removes most of the flood's misses
    blk = 256; grd = (w * h + blk - 1) // blk
    for k in steps:
        _JFA((grd,), (blk,), (a, b, np.int32(w), np.int32(h), np.int32(k))); a, b = b, a
    idx = a.reshape(h, w)
    r = cp.arange(h)[:, None]; cc = cp.arange(w)[None, :]
    la = (0.5 - (r + 0.5) / h) * np.pi; lo = (cc + 0.5) / w * 2 * np.pi
    sr, sc = idx // w, idx % w
    a2 = (0.5 - (sr + 0.5) / h) * np.pi; b2 = (sc + 0.5) / w * 2 * np.pi
    cosd = cp.cos(la) * cp.cos(a2) * cp.cos(lo - b2) + cp.sin(la) * cp.sin(a2)
    ang = cp.arccos(cp.clip(cosd, -1, 1))
    ang = cp.where(idx < 0, np.pi, ang)
    return cp.clip(safety * SDF_K * ang - margin, 0, 65535).astype(cp.uint16)


def write_sdf(path, s):
    h, w = s.shape
    hdr = np.zeros(10, np.int32); hdr[:2] = (w, h); hdr[4] = 9; hdr[5] = 1     # same header as the stock .sdf (R16, 1 mip)
    with open(path, 'wb') as fh:
        fh.write(hdr.tobytes()); fh.write(cp.asnumpy(s).tobytes())
