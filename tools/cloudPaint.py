"""Painted cloud coverage (GPU): the stock base map was hand-painted from SVC's painter tiles (real cloud textures with a size
in metres, TPR/Configs/VolumetricClouds.cfg painterTiles).  This paints the x SIZE planet the same way, procedurally:

  synoptic   `up` (flow-advected moisture tracer) + mesoscale fbm -> coarse density D0 (fronts, swirls, clear subtropics)
  regimes    from D0 and slow noise: stratiform deck (high D0), closed / open cells, cumulus fields and streets
  texture    each regime's painter tiles at their size in metres, triplanar on the flow-back-traced position (textures shear
             with the flow), two offset/rotated copies cross-faded by slow noise so the tile repeat doesn't show
  output     ordering field  V + beta * (D0 - 0.5)  (ZonalRef later maps it to the stock zonal distribution) and a type field

The tiles are read from the game install at generation time; nothing of them is stored in the repo."""
import os
import numpy as np
import cupy as cp
from PIL import Image
from config import SIZE
import gpuKernels as G
import cloudCascade as CC

Image.MAX_IMAGE_PIXELS = None
GAME = os.environ.get('GAME', os.path.expanduser('~/KSP-Retooled/GameData'))
PT = 'StockVolumetricClouds/Clouds/Textures/PluginData/Kerbin/PainterTiles/'
R_M = 600000.0 * SIZE          # Kerbin radius, m
TEX_M = 400.0                  # tile texel size after downsampling, m (the 16384 map has 575 m texels)
# name, coverage file, type file (None: type from the remap of coverage), size m, remapCoverage, remapType  (cfg; sizes for
# CumulusField / OpenCells are not in the cfg: matched to the stock map at equal km)
TILES = [
    ('lines', 'cumulusLines', None, 120000, (0, 1), (0.15, 0.25)),
    ('field', 'cumulusField', None, 120000, (0, 1), (0.15, 0.35)),
    ('open', 'openCells', None, 150000, (0, 1), (0.25, 0.25)),
    ('sc1', 'stratocumulusCoverage', 'stratocumulusType', 85000, (0, 1), (0, 0.25)),
    ('sc2', 'stratocumulus2Coverage', 'stratocumulus2Type', 85000, (0, 1), (0, 0.25)),
    ('sc3', 'stratocumulus3Coverage', 'stratocumulus3Type', 600000, (0, 1), (0, 0.25)),
    ('cells1', 'stratocumulusCellsCoverage', 'stratocumulusCellsType', 400000, (0, 1), (0, 0.25)),
    ('cells2', 'stratocumulusCells2Coverage', 'stratocumulusCells2Type', 37500, (0, 1), (0, 0.25)),
    ('cells3', 'stratocumulusCells3Coverage', 'stratocumulusCells3Type', 25000, (0, 1), (0, 0.25)),
]
NT = len(TILES)

SRC = CC.SRC.split('extern "C" __global__ void cascade')[0] + r'''
// sum of round blobs of random strength at jittered lattice points (continuous, unlike a Voronoi id)
__device__ float blobs(double x, double y, double z, u32 sm, float rad) {
    double fx = floor(x), fy = floor(y), fz = floor(z);
    int ix = (int)fx, iy = (int)fy, iz = (int)fz;
    float tx = (float)(x - fx), ty = (float)(y - fy), tz = (float)(z - fz), s = 0.f;
    for (int dx = -1; dx <= 1; dx++) for (int dy = -1; dy <= 1; dy++) for (int dz = -1; dz <= 1; dz++) {
        float j[3]; jit(ix + dx, iy + dy, iz + dz, sm, j);
        float ex = dx + j[0] - tx, ey = dy + j[1] - ty, ez = dz + j[2] - tz;
        float q = 1.f - (ex*ex + ey*ey + ez*ez) / (rad * rad);
        if (q > 0.f) { float id = 0.5f * (hv(ix + dx, iy + dy, iz + dz, sm ^ 0x2545f491u) + 1.f); s = fmaxf(s, id * id * q * q); }
    }
    return s;
}
// bilinear, wrapping, from the packed tile array
__device__ float tex(const float* T, long off, int n, float u, float v) {
    u = u - floorf(u); v = v - floorf(v);
    float x = u * n - 0.5f, y = v * n - 0.5f;
    int x0 = (int)floorf(x), y0 = (int)floorf(y); float fx = x - x0, fy = y - y0;
    int x1 = x0 + 1, y1 = y0 + 1;
    x0 = (x0 % n + n) % n; x1 = (x1 % n + n) % n; y0 = (y0 % n + n) % n; y1 = (y1 % n + n) % n;
    const float* t = T + off;
    return (t[y0 * n + x0] * (1.f - fx) + t[y0 * n + x1] * fx) * (1.f - fy) + (t[y1 * n + x0] * (1.f - fx) + t[y1 * n + x1] * fx) * fy;
}
// triplanar sample of tile k at metres X (unit-sphere q times R) with a rotation / offset variant; n: |q| weights
__device__ float tri(const float* T, long off, int n, float size, const float* q, float R, float ang, float ox, float oy, const float* wt) {
    float ca = cosf(ang), sa = sinf(ang), s = 0.f;
    for (int a = 0; a < 3; a++) {
        if (wt[a] < 1e-3f) continue;
        float A = q[(a + 1) % 3] * R / size, B = q[(a + 2) % 3] * R / size;
        s += wt[a] * tex(T, off, n, ca * A - sa * B + ox, sa * A + ca * B + oy);
    }
    return s;
}

extern "C" __global__ void paint(float* out, const float* up, int w, int h, const float* Q1, const float* Q2, int wq, int hq,
                                 const float* T, const long* toff, const int* tn, const float* tsz, const long* yoff, const float* trm,
                                 const float* P, int seed) {
    long idx = blockIdx.x * (long)blockDim.x + threadIdx.x;
    if (idx >= (long)w * h) return;
    int r = (int)(idx / w), c = (int)(idx % w);
    double lat = (0.5 - (r + 0.5) / h) * PI, lon = (c + 0.5) / w * 2.0 * PI, cl = cos(lat);
    float px = (float)(cl * cos(lon)), py = (float)sin(lat), pz = (float)(cl * sin(lon));
    float p1[3], p2[3];
    warp(Q1, wq, hq, px, py, pz, p1); warp(Q2, wq, hq, px, py, pz, p2);
    float M = up[idx] + P[0] * fbm(p1[0], p1[1], p1[2], P[1], 2, 0.5f, seed + 4);
    float D0 = clamp01(0.5f + P[2] * M);
    // regimes
    float deck = sstep(P[3], P[4], D0 + P[5] * fbm(p1[0], p1[1], p1[2], P[6], 4, 0.6f, seed + 1));
    float cel = sstep(-P[7], P[7], fbm(p1[0], p1[1], p1[2], P[8], 2, 0.5f, seed + 2) + P[9] * (D0 - 0.5f));     // cellular vs cumulus
    float clo = sstep(P[10], P[11], D0 + 0.3f * fbm(p1[0], p1[1], p1[2], P[8], 1, 0.5f, seed + 7));            // closed vs open cells
    float lin = sstep(0.30f, 0.42f, fbm(p1[0], p1[1], p1[2], P[12], 2, 0.5f, seed + 3));                      // streets vs field
    float v1 = fbm(p1[0], p1[1], p1[2], P[13], 2, 0.5f, seed + 5), v2 = fbm(p1[0], p1[1], p1[2], P[13], 2, 0.5f, seed + 6);
    float wk[9];
    float rest = 1.f - deck;
    float cu = rest * (1.f - cel), cc = rest * cel;
    wk[0] = cu * lin; wk[1] = cu * (1.f - lin);
    wk[2] = cc * (1.f - clo);
    float s3 = sstep(-0.15f, 0.15f, v1), s12 = sstep(-0.15f, 0.15f, v2);
    wk[5] = deck * s3; wk[3] = deck * (1.f - s3) * s12; wk[4] = deck * (1.f - s3) * (1.f - s12);
    float c1 = sstep(-0.15f, 0.15f, v2), c23 = sstep(-0.15f, 0.15f, v1);
    wk[6] = cc * clo * c1; wk[7] = cc * clo * (1.f - c1) * c23; wk[8] = cc * clo * (1.f - c1) * (1.f - c23);
    // triplanar weights on the warped point
    float wt[3] = {powf(fabsf(p2[0]), 8.f), powf(fabsf(p2[1]), 8.f), powf(fabsf(p2[2]), 8.f)};
    float ws = wt[0] + wt[1] + wt[2]; wt[0] /= ws; wt[1] /= ws; wt[2] /= ws;
    float mixv = sstep(-0.12f, 0.12f, fbm(p2[0], p2[1], p2[2], P[14], 2, 0.5f, seed + 8));                   // variant cross-fade
    float V = 0.f, Ty = 0.f, W = 0.f;
    for (int k = 0; k < 9; k++) {
        if (wk[k] < 0.005f) continue;
        float a0 = 0.7f + 1.3f * k, a1 = 2.1f + 0.9f * k;
        float tA = 0.f, tB = 0.f, yA = 0.f, yB = 0.f;
        if (mixv < 0.995f) { tA = tri(T, toff[k], tn[k], tsz[k], p2, P[15], a0, 0.37f * k, 0.61f * k, wt);
                             if (yoff[k] >= 0) yA = tri(T, yoff[k], tn[k], tsz[k], p2, P[15], a0, 0.37f * k, 0.61f * k, wt); }
        if (mixv > 0.005f) { tB = tri(T, toff[k], tn[k], tsz[k], p2, P[15], a1, 0.13f + 0.29f * k, 0.71f + 0.43f * k, wt);
                             if (yoff[k] >= 0) yB = tri(T, yoff[k], tn[k], tsz[k], p2, P[15], a1, 0.13f + 0.29f * k, 0.71f + 0.43f * k, wt); }
        float t = tA * (1.f - mixv) + tB * mixv;
        float y = yoff[k] >= 0 ? yA * (1.f - mixv) + yB * mixv : t;
        V += wk[k] * (trm[4 * k] + (trm[4 * k + 1] - trm[4 * k]) * t);
        Ty += wk[k] * (trm[4 * k + 2] + (trm[4 * k + 3] - trm[4 * k + 2]) * y);
        W += wk[k];
    }
    V /= fmaxf(W, 1e-6f); Ty /= fmaxf(W, 1e-6f);
    long n = (long)w * h;
    out[idx] = V + P[16] * (D0 - 0.5f);
    out[n + idx] = Ty;
    out[2 * n + idx] = D0;
    // cumulonimbus tops: compact storm complexes, multi-octave so their size varies, inside the moist synoptic air
    float top = 0.6f * D0 + P[17] * fbm(p2[0], p2[1], p2[2], P[18], 4, 0.55f, seed + 9) + P[19] * (V - 0.5f);
    out[3 * n + idx] = top;
    // isolated storm cells (weather layers): compact blobs, more of them where the tops are
    for (int L = 0; L < 2; L++) {         // isolated storm cells (two weather layers): round blobs of random strength, ragged edges
        double cs = P[21];
        float wx = fbm(p2[0], p2[1], p2[2], P[21] * 0.7, 2, 0.5f, seed + 12 + L), wy = fbm(p2[0], p2[1], p2[2], P[21] * 0.7, 2, 0.5f, seed + 16 + L);
        float bl = blobs(p2[0] * cs + 0.6f * wx, p2[1] * cs + 0.6f * wy, p2[2] * cs, smix(seed + 10 + L), 0.75f);
        out[(4 + L) * n + idx] = P[20] * top + bl + 0.12f * fbm(p2[0], p2[1], p2[2], P[21] * 3.0, 2, 0.5f, seed + 14 + L);
    }
}
'''
_mod = cp.RawModule(code=SRC)
_paint = _mod.get_function('paint')
sc = CC.sc

_TEX = None
def tiles():
    """Packed tile texels (cupy) and per-tile offset / size tables, downsampled to TEX_M metres per texel."""
    global _TEX
    if _TEX is None:
        bufs, toff, tn, yoff, o = [], [], [], [], 0
        def load(f, n):
            im = Image.open(os.path.join(GAME, PT + f + '.png')).convert('L')
            return np.asarray(im.resize((n, n), Image.BOX), np.float32).ravel() / 255.0
        for name, cf, tf, size, rc, rt in TILES:
            src = Image.open(os.path.join(GAME, PT + cf + '.png')).size[0]
            n = int(min(src, max(32, round(size / TEX_M))))
            a = load(cf, n); bufs.append(a); toff.append(o); tn.append(n); o += a.size
            if tf:
                b = load(tf, n); bufs.append(b); yoff.append(o); o += b.size
            else:
                yoff.append(-1)
        _TEX = (cp.asarray(np.concatenate(bufs)), cp.asarray(np.array(toff, np.int64)), cp.asarray(np.array(tn, np.int32)),
                cp.asarray(np.array([t[3] for t in TILES], np.float32)), cp.asarray(np.array(yoff, np.int64)),
                cp.asarray(np.array([[*t[4], *t[5]] for t in TILES], np.float32).ravel()))
    return _TEX


SCALE_KEYS = ('meso_scale', 'deck_scale', 'cel_scale', 'lin_scale', 'var_scale', 'mix_scale', 'top_scale', 'cell_scale')


def body_kw(radius_m):
    """Overrides for a body of stock radius radius_m: tiles at their metres (R) and every noise at the same km as on Kerbin."""
    p = dict(zip(ORDER, params())); k = radius_m / 600000.0
    return dict({key: p[key] * k for key in SCALE_KEYS}, R=radius_m * SIZE)


def params(**kw):
    p = dict(meso_a=0.3, meso_scale=sc(0.10), slope=0.09,
             deck0=0.6, deck1=0.7, deck_n=0.45, deck_scale=sc(0.25),
             cel_w=0.25, cel_scale=sc(0.12), cel_D=0.6, clo0=0.35, clo1=0.55, lin_scale=sc(0.10), var_scale=sc(0.12),
             mix_scale=sc(0.05), R=R_M, beta=0.0, top_n=0.8, top_scale=sc(0.18), top_v=0.12, cell_top=0.35, cell_scale=sc(0.08))
    p.update(kw)
    return np.array([p[k] for k in ORDER], np.float32)


ORDER = ['meso_a', 'meso_scale', 'slope', 'deck0', 'deck1', 'deck_n', 'deck_scale', 'cel_w', 'cel_scale', 'cel_D', 'clo0', 'clo1',
         'lin_scale', 'var_scale', 'mix_scale', 'R', 'beta', 'top_n', 'top_scale', 'top_v', 'cell_top', 'cell_scale']


def run(up, Q1, Q2, seed, **kw):
    """-> (6, h, w): base ordering field, type field, D0, cumulonimbus-top ordering field, storm-cell ordering fields (2 layers)."""
    h, w = up.shape
    hq, wq = Q1.shape[1:]
    out = cp.empty((6, h, w), cp.float32)
    T, toff, tn, tsz, yoff, trm = tiles()
    g, b = G._grid(h * w)
    _paint(g, b, (out, up, np.int32(w), np.int32(h), Q1, Q2, np.int32(wq), np.int32(hq), T, toff, tn, tsz, yoff, trm,
                  cp.asarray(params(**kw)), np.int32(seed)))
    return out
