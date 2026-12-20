"""Scale-nested cloud texture (GPU): every finer level is generated *from* the coarser one, so the fine texture is organised by
the larger structure instead of being independent speckle.

  synoptic   `up` (flow-advected moisture tracer, procWeather) -> coarse density D0
  regimes    smooth latents (cellular convection / sheet / scattered cumulus) from D0 and low-frequency noise
  cells      Voronoi cells (open: cloud on the walls, closed: cloud in the centres), cell size varies slowly with the regime,
             coordinates are the back-traced positions along the synoptic flow (short time), so cells shear into spiral arms
  puffs      bubble noise riding on the cell walls / centres (amplitude follows the cell field), flow-warped for a still shorter time
  fray       finest value noise at the cloud edges
Each level k perturbs the density of the level above with a threshold-style remap whose strength peaks at partial coverage:
dense cores stay filled, clear air stays clear, ragged edges and broken fields get the texture.  Lengths are given in stock
radians and divided by SIZE (same size in metres on the x SIZE planet).  Own algorithm, no mod content."""
import numpy as np
import cupy as cp
from config import SIZE
import gpuKernels as G

SRC = G.SRC.split('// departure points')[0] + r'''
__device__ void jit(int cx, int cy, int cz, u32 sm, float* o) {
    o[0] = 0.5f * (hv(cx, cy, cz, sm ^ 0x9e3779b9u) + 1.f); o[1] = 0.5f * (hv(cx, cy, cz, sm ^ 0x7f4a7c15u) + 1.f); o[2] = 0.5f * (hv(cx, cy, cz, sm ^ 0x1b873593u) + 1.f);
}
// F1, F2 distances (in cell units) of jittered 3D Voronoi, plus a random 0..1 id of the nearest cell
__device__ void vor(double x, double y, double z, u32 sm, float* f1, float* f2, float* id) {
    double fx = floor(x), fy = floor(y), fz = floor(z);
    int ix = (int)fx, iy = (int)fy, iz = (int)fz;
    float tx = (float)(x - fx), ty = (float)(y - fy), tz = (float)(z - fz);
    float a = 9.f, b = 9.f; int bi[3] = {0, 0, 0};
    for (int dx = -1; dx <= 1; dx++) for (int dy = -1; dy <= 1; dy++) for (int dz = -1; dz <= 1; dz++) {
        float j[3]; jit(ix + dx, iy + dy, iz + dz, sm, j);
        float ex = dx + j[0] - tx, ey = dy + j[1] - ty, ez = dz + j[2] - tz;
        float d = sqrtf(ex*ex + ey*ey + ez*ez);
        if (d < a) { b = a; a = d; bi[0] = dx; bi[1] = dy; bi[2] = dz; } else if (d < b) b = d;
    }
    *f1 = a; *f2 = b; *id = 0.5f * (hv(ix + bi[0], iy + bi[1], iz + bi[2], sm ^ 0x2545f491u) + 1.f);
}
__device__ float fbm(double x, double y, double z, double sc, int oct, float gain, int seed) {
    float o = 0.f, a = 1.f, tot = 0.f;
    for (int k = 0; k < oct; k++) { double s = sc * exp2((double)k), off = 11.3 * k + seed; o += a * vn(x*s + off, y*s + off, z*s + off, smix(seed + k)); tot += a; a *= gain; }
    return o / tot;
}
__device__ float sstep(float a, float b, float x) { float t = fminf(fmaxf((x - a) / (b - a), 0.f), 1.f); return t * t * (3.f - 2.f * t); }
__device__ float clamp01(float x) { return fminf(fmaxf(x, 0.f), 1.f); }

// warped coordinates: vector field Q (3, hq, wq) holds back-traced unit positions; returns them at p, renormalised
__device__ void warp(const float* Q, int wq, int hq, float x, float y, float z, float* o) {
    interpV(Q, wq, hq, x, y, z, o);
    float n = rsqrtf(o[0]*o[0] + o[1]*o[1] + o[2]*o[2]); o[0] *= n; o[1] *= n; o[2] *= n;
}

// one Voronoi cell layer: value 0..1, open (cloud on the walls) vs closed (cloud in the centres) by wopen; irregular via a noise warp
__device__ float cells(const float* p, double sc, float wopen, int seed, float* idout) {
    double x = p[0]*sc, y = p[1]*sc, z = p[2]*sc;
    float wx = vn(x*0.31 + 3.1, y*0.31, z*0.31, smix(seed + 91)), wy = vn(x*0.31, y*0.31 + 7.7, z*0.31, smix(seed + 92)), wz = vn(x*0.31, y*0.31, z*0.31 + 5.3, smix(seed + 93));
    float f1, f2, id;
    vor(x + 0.45f * wx, y + 0.45f * wy, z + 0.45f * wz, smix(seed), &f1, &f2, &id);
    float closed = (1.f - sstep(0.10f, 0.60f, f1)) * (0.35f + 0.65f * id);
    float open = (1.f - sstep(0.03f, 0.30f, f2 - f1)) * (0.45f + 0.55f * id);
    *idout = id;
    return closed * (1.f - wopen) + open * wopen;
}

extern "C" __global__ void cascade(float* out, const float* up, int w, int h, const float* Q1, const float* Q2, const float* Q3, int wq, int hq,
                                   const float* P, int seed) {
    long idx = blockIdx.x * (long)blockDim.x + threadIdx.x;
    if (idx >= (long)w * h) return;
    int r = (int)(idx / w), c = (int)(idx % w);
    double lat = (0.5 - (r + 0.5) / h) * PI, lon = (c + 0.5) / w * 2.0 * PI, cl = cos(lat);
    float px = (float)(cl * cos(lon)), py = (float)sin(lat), pz = (float)(cl * sin(lon));
    float p1[3], p2[3], p3[3];
    warp(Q1, wq, hq, px, py, pz, p1); warp(Q2, wq, hq, px, py, pz, p2); warp(Q3, wq, hq, px, py, pz, p3);
    // level 0->1: the synoptic latent plus mesoscale structure that follows the flow
    float M = up[idx] + P[0] * fbm(p1[0], p1[1], p1[2], P[1], 3, 0.5f, seed + 4);
    float D0 = clamp01(0.5f + P[2] * M);
    float part = 4.f * D0 * (1.f - D0);                                            // 1 at half coverage
    // regimes (smooth): cellular convection, scattered cumulus, cell size, open/closed
    float reg = fbm(p1[0], p1[1], p1[2], P[3], 3, 0.5f, seed + 1);
    float rsz = fbm(p1[0], p1[1], p1[2], P[4], 2, 0.5f, seed + 2);
    float rop = fbm(p1[0], p1[1], p1[2], P[5], 2, 0.5f, seed + 3);
    float rcu = fbm(p1[0], p1[1], p1[2], P[6], 3, 0.5f, seed + 5);
    float Wc = sstep(P[7], P[8], reg + P[9] * (part - 0.5f) + P[10] * M);
    float Wk = sstep(P[11], P[12], rcu + 0.5f * (part - 0.5f)) * (1.f - 0.6f * Wc);
    // cells: three sizes cross-faded by rsz
    float wopen = sstep(-0.2f, 0.2f, rop);
    float w0 = sstep(0.05f, 0.45f, rsz), w2 = sstep(-0.05f, -0.45f, rsz), w1 = 1.f - w0 - w2 < 0.f ? 0.f : 1.f - w0 - w2;
    float id0, id1, id2;
    float cellv = w1 * cells(p2, P[14], wopen, seed + 10, &id1);
    if (w0 > 0.01f) cellv += w0 * cells(p2, P[13], wopen, seed + 11, &id0);
    if (w2 > 0.01f) cellv += w2 * cells(p2, P[15], wopen, seed + 12, &id2);
    // puffs: bubbles in clumps, riding the cell field
    float clump = sstep(0.0f, 0.3f, fbm(p3[0], p3[1], p3[2], P[16], 2, 0.5f, seed + 6));
    float pf = 0.5f + 0.4f * wl(p3[0]*P[17] + 5.0, p3[1]*P[17] + 5.0, p3[2]*P[17] + 5.0, smix(seed + 20))
             + 0.25f * (wl(p3[0]*P[18], p3[1]*P[18], p3[2]*P[18], smix(seed + 21)));
    float fr = fbm(p3[0], p3[1], p3[2], P[19], 2, 0.5f, seed + 30);
    float D = D0;
    D = clamp01(D + P[20] * Wc * (cellv - 0.5f) * (0.2f + 1.6f * part));
    float part1 = 4.f * D * (1.f - D);
    float Wp = fmaxf(Wk, 0.5f * Wc) * clump;
    D = clamp01(D + P[21] * Wp * (pf - 0.5f) * (0.35f + 0.65f * cellv * Wc + 0.65f * (1.f - Wc)) * (0.1f + part1));
    float part2 = 4.f * D * (1.f - D);
    D = clamp01(D + P[22] * fr * (0.05f + part2));
    out[idx] = D;
    out[(long)w * h + idx] = Wc;
    out[2 * (long)w * h + idx] = Wp;
    out[3 * (long)w * h + idx] = sstep(P[23], P[24], D0);
}
'''

_mod = cp.RawModule(code=SRC)
_casc = _mod.get_function('cascade')

# lengths in stock radians -> lattice scale (cells per unit radius) on the x SIZE planet
sc = lambda d: SIZE / d


def params(**kw):
    p = dict(meso_a=0.45, meso_scale=sc(0.10), slope=0.30,
             reg_scale=sc(0.22), size_scale=sc(0.35), open_scale=sc(0.4), cu_scale=sc(0.18),
             wc0=-0.05, wc1=0.30, wc_part=0.35, wc_M=0.15, wk0=0.0, wk1=0.35,
             cell_a=sc(0.017), cell_b=sc(0.0098), cell_c=sc(0.0056),
             clump_scale=sc(0.035), puff_a=sc(0.0075), puff_b=sc(0.0035), fray=sc(0.009),
             a_cell=1.6, a_puff=1.3, a_fray=0.3, ws0=0.62, ws1=0.86)
    p.update(kw)
    order = ['meso_a', 'meso_scale', 'slope', 'reg_scale', 'size_scale', 'open_scale', 'cu_scale', 'wc0', 'wc1', 'wc_part', 'wc_M', 'wk0', 'wk1',
             'cell_a', 'cell_b', 'cell_c', 'clump_scale', 'puff_a', 'puff_b', 'fray', 'a_cell', 'a_puff', 'a_fray', 'ws0', 'ws1']
    return np.array([p[k] for k in order], np.float32)


def run(up, Q1, Q2, Q3, seed, **kw):
    """up: cupy (h, w) latent (zero-mean unit-variance-ish); Qk: cupy (3, hq, wq) back-traced positions. -> (4, h, w) D, Wc, puffs, Ws"""
    h, w = up.shape
    hq, wq = Q1.shape[1:]
    out = cp.empty((4, h, w), cp.float32)
    P = cp.asarray(params(**kw))
    g, b = G._grid(h * w)
    _casc(g, b, (out, up, np.int32(w), np.int32(h), Q1, Q2, Q3, np.int32(wq), np.int32(hq), P, np.int32(seed)))
    return out
