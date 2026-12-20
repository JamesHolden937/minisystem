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
                                const float* L, const float* T, int wl, int hl, int K, float warpA) {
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
    float s = 0.f, W = 0.f, best = 1e9f, sbest = 0.f;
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
        s += wt * val; W += wt;
    }
    out[idx] = W > 1e-12f ? s / W : sbest;
}
'''
_bomb = cp.RawModule(code=SRC).get_function('bomb')


def lowpass(E, R_stock, km, wl=1024):
    """Stock map blurred at ~km (gaussian sigma, on the stock sphere), as a wl x wl/2 lat-lon grid."""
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
        sharp=10.0, warp=0.35):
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
                 cp.ascontiguousarray(L), cp.ascontiguousarray(T), np.int32(L.shape[1]), np.int32(L.shape[0]), np.int32(K), np.float32(warp)))
    return out
