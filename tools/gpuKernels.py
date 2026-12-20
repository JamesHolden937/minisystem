"""CUDA kernels (CuPy RawModule) for the procedural cloud maps: sphere value noise, flow back-tracing with optional
Lagrangian diffusion, the tracer initial field, wrapped bilinear resize and the BC4 block encoder."""
import numpy as np
import cupy as cp

SRC = r'''
typedef unsigned int u32;
#define PI 3.14159265358979323846

__device__ __forceinline__ u32 hsh(int ix, int iy, int iz, u32 sm) {
    u32 h = ((u32)ix * 73856093u) ^ ((u32)iy * 19349663u) ^ ((u32)iz * 83492791u) ^ sm;
    h ^= h >> 16; h *= 0x7feb352du; h ^= h >> 15; h *= 0x846ca68bu; h ^= h >> 16;
    return h;
}
__device__ __forceinline__ float hv(int ix, int iy, int iz, u32 sm) {
    return (float)hsh(ix, iy, iz, sm) * (2.0f / 4294967295.0f) - 1.0f;
}
__device__ __forceinline__ u32 smix(int seed) { return (u32)(((unsigned long long)(unsigned)seed * 2654435761ull) & 0xffffffffull); }

__device__ float vn(double x, double y, double z, u32 sm) {
    double fx = floor(x), fy = floor(y), fz = floor(z);
    int ix = (int)fx, iy = (int)fy, iz = (int)fz;
    float tx = (float)(x - fx), ty = (float)(y - fy), tz = (float)(z - fz);
    float sx = tx*tx*tx*(tx*(tx*6.f-15.f)+10.f), sy = ty*ty*ty*(ty*(ty*6.f-15.f)+10.f), sz = tz*tz*tz*(tz*(tz*6.f-15.f)+10.f);
    float o = 0.f;
    for (int dx = 0; dx < 2; dx++) { float wx = dx ? sx : 1.f - sx;
      for (int dy = 0; dy < 2; dy++) { float wy = dy ? sy : 1.f - sy;
        for (int dz = 0; dz < 2; dz++) { float wz = dz ? sz : 1.f - sz;
            o += hv(ix+dx, iy+dy, iz+dz, sm) * (wx*wy*wz); } } }
    return o;
}

// cellular "bubble" noise: max over nearby cells of random-height cones; centred to about zero mean
__device__ float wl(double x, double y, double z, u32 sm) {
    double fx = floor(x), fy = floor(y), fz = floor(z);
    int ix = (int)fx, iy = (int)fy, iz = (int)fz;
    float tx = (float)(x - fx), ty = (float)(y - fy), tz = (float)(z - fz);
    float best = 0.f;
    for (int dx = -1; dx <= 1; dx++) for (int dy = -1; dy <= 1; dy++) for (int dz = -1; dz <= 1; dz++) {
        int cx = ix + dx, cy = iy + dy, cz = iz + dz;
        float jx = 0.5f * (hv(cx, cy, cz, sm ^ 0x9e3779b9u) + 1.f), jy = 0.5f * (hv(cx, cy, cz, sm ^ 0x7f4a7c15u) + 1.f), jz = 0.5f * (hv(cx, cy, cz, sm ^ 0x1b873593u) + 1.f);
        float hh = 0.35f + 0.65f * 0.5f * (hv(cx, cy, cz, sm ^ 0x85ebca6bu) + 1.f);
        float ddx = dx + jx - tx, ddy = dy + jy - ty, ddz = dz + jz - tz;
        float d = sqrtf(ddx*ddx + ddy*ddy + ddz*ddz);
        float v = hh * fmaxf(0.f, 1.f - d * 1.25f);
        best = fmaxf(best, v);
    }
    return (best - 0.22f) * 3.0f;
}

// sum of octaves with explicit amplitudes, texel grid
extern "C" __global__ void fbm_tex(float* out, int w, int h, int r0, int nr, const float* amps, int nb, double cells, int seed, int mode) {
    long idx = blockIdx.x * (long)blockDim.x + threadIdx.x;
    if (idx >= (long)nr * w) return;
    int r = (int)(idx / w), c = (int)(idx % w), row = r0 + r;
    double lat = (0.5 - (row + 0.5) / h) * PI, lon = (c + 0.5) / w * 2.0 * PI;
    double cl = cos(lat), px = cl * cos(lon), py = sin(lat), pz = cl * sin(lon);
    float s = 0.f;
    for (int k = 0; k < nb; k++) {
        float a = amps[k];
        if (a == 0.f) continue;
        double sc = cells * exp2((double)k), off = 17.3 * k;
        s += a * (mode ? wl(px*sc + off, py*sc + off, pz*sc + off, smix(seed + k)) : vn(px*sc + off, py*sc + off, pz*sc + off, smix(seed + k)));
    }
    out[idx] = s;
}

__device__ float fb(double x, double y, double z, double f0, int oct, float gain, int seed) {
    float o = 0.f, a = 1.f, tot = 0.f;
    for (int k = 0; k < oct; k++) {
        double sc = f0 * exp2((double)k), off = 31.7 * k;
        o += a * vn(x*sc + off, y*sc + off, z*sc + off, smix(seed + k)); tot += a; a *= gain;
    }
    return o / tot;
}

__device__ void interpV(const float* V, int wg, int hg, float x, float y, float z, float* o) {
    float lam = atan2f(z, x); if (lam < 0.f) lam += 2.f * (float)PI;
    float lat = asinf(fminf(fmaxf(y, -1.f), 1.f));
    float fx = lam / (2.f * (float)PI) * wg - 0.5f, fy = (0.5f - lat / (float)PI) * hg - 0.5f;
    int x0 = (int)floorf(fx), y0 = (int)floorf(fy); float ax = fx - x0, ay = fy - y0;
    int xa = ((x0 % wg) + wg) % wg, xb = (xa + 1) % wg;
    int ya = min(max(y0, 0), hg - 1), yb = min(max(y0 + 1, 0), hg - 1);
    long pl = (long)wg * hg;
    for (int c = 0; c < 3; c++) {
        const float* P = V + c * pl;
        o[c] = P[(long)ya*wg+xa]*(1-ax)*(1-ay) + P[(long)ya*wg+xb]*ax*(1-ay) + P[(long)yb*wg+xa]*(1-ax)*ay + P[(long)yb*wg+xb]*ax*ay;
    }
}

// departure points on a w x h texel grid; kappa > 0 adds isotropic Brownian steps (Lagrangian diffusion)
extern "C" __global__ void trace(float* q, const float* V, int wg, int hg, int w, int h, float T, int steps, float kappa, int rs) {
    long N = (long)w * h, idx = blockIdx.x * (long)blockDim.x + threadIdx.x;
    if (idx >= N) return;
    int r = (int)(idx / w), c = (int)(idx % w);
    double lat = (0.5 - (r + 0.5) / h) * PI, lon = (c + 0.5) / w * 2.0 * PI, cl = cos(lat);
    float x = (float)(cl * cos(lon)), y = (float)sin(lat), z = (float)(cl * sin(lon));
    float dt = -T / steps;
    float k1[3], k2[3];
    for (int s = 0; s < steps; s++) {
        interpV(V, wg, hg, x, y, z, k1);
        float mx = x + 0.5f*dt*k1[0], my = y + 0.5f*dt*k1[1], mz = z + 0.5f*dt*k1[2];
        float n = rsqrtf(mx*mx + my*my + mz*mz); mx *= n; my *= n; mz *= n;
        interpV(V, wg, hg, mx, my, mz, k2);
        x += dt*k2[0]; y += dt*k2[1]; z += dt*k2[2];
        if (kappa > 0.f) {
            float u1 = fminf(fmaxf(0.5f * (hv((int)idx, s, 0, (u32)rs) + 1.f), 1e-7f), 1.f);
            float u2 = 0.5f * (hv((int)idx, s, 1, (u32)rs) + 1.f);
            float rr = sqrtf(-2.f * logf(u1)), g1 = rr * cosf(2.f*(float)PI*u2), g2 = rr * sinf(2.f*(float)PI*u2);
            float e1x = -z, e1y = 0.f, e1z = x;                        // p x (0,1,0)
            float en = sqrtf(e1x*e1x + e1z*e1z);
            if (en < 1e-4f) { e1x = 1.f; e1y = 0.f; e1z = 0.f; } else { e1x /= en; e1z /= en; }
            float e2x = y*e1z - z*e1y, e2y = z*e1x - x*e1z, e2z = x*e1y - y*e1x;
            float amp = sqrtf(2.f * kappa * fabsf(dt));
            x += amp * (g1*e1x + g2*e2x); y += amp * (g1*e1y + g2*e2y); z += amp * (g1*e1z + g2*e2z);
        }
        float n2 = rsqrtf(x*x + y*y + z*z); x *= n2; y *= n2; z *= n2;
    }
    q[idx] = x; q[N + idx] = y; q[2*N + idx] = z;
}

// initial tracer fields at departure points q (3, N)
extern "C" __global__ void tracer(const float* q, long N, const float* zlut, int nz, double S, int seed, float hf, float* o0, float* o1) {
    long idx = blockIdx.x * (long)blockDim.x + threadIdx.x;
    if (idx >= N) return;
    double x = q[idx], y = q[N + idx], z = q[2*N + idx];
    float lq = asinf(fminf(fmaxf((float)y, -1.f), 1.f));
    float pos = (0.5f - lq / (float)PI) * nz - 0.5f;
    int i0 = (int)floorf(pos); float f = pos - i0;
    int ia = min(max(i0, 0), nz - 1), ib = min(max(i0 + 1, 0), nz - 1);
    float zq = zlut[ia] * (1.f - f) + zlut[ib] * f;
    o0[idx] = zq + 0.45f * fb(x, y, z, 1.6 * S, 3, 0.55f, seed + 5) + 0.3f * fb(x, y, z, 0.7 * S, 2, 0.5f, seed + 9)
              + hf * 0.35f * fb(x, y, z, 9.0 * S, 4, 0.6f, seed + 13);
    o1[idx] = 0.5f * zq + 0.6f * fb(x, y, z, 2.2 * S, 4, 0.55f, seed + 21) + hf * 0.3f * fb(x, y, z, 8.0 * S, 3, 0.6f, seed + 25);
}

// bilinear resize, periodic in x, clamped in y
extern "C" __global__ void resize_wrap(const float* src, int sw, int sh, float* dst, int w, int h) {
    long idx = blockIdx.x * (long)blockDim.x + threadIdx.x;
    if (idx >= (long)w * h) return;
    int r = (int)(idx / w), c = (int)(idx % w);
    float fx = (c + 0.5f) * sw / w - 0.5f, fy = (r + 0.5f) * sh / h - 0.5f;
    int x0 = (int)floorf(fx), y0 = (int)floorf(fy); float ax = fx - x0, ay = fy - y0;
    int xa = ((x0 % sw) + sw) % sw, xb = (xa + 1) % sw;
    int ya = min(max(y0, 0), sh - 1), yb = min(max(y0 + 1, 0), sh - 1);
    dst[idx] = src[(long)ya*sw+xa]*(1-ax)*(1-ay) + src[(long)ya*sw+xb]*ax*(1-ay) + src[(long)yb*sw+xa]*(1-ax)*ay + src[(long)yb*sw+xb]*ax*ay;
}

extern "C" __global__ void bc4(const unsigned char* img, int w, int h, unsigned char* out) {
    int bx = blockIdx.x * blockDim.x + threadIdx.x, by = blockIdx.y * blockDim.y + threadIdx.y;
    int nbx = w / 4, nby = h / 4;
    if (bx >= nbx || by >= nby) return;
    int v[16], mx = 0, mn = 255;
    for (int j = 0; j < 16; j++) {
        v[j] = img[(long)(by*4 + j/4) * w + bx*4 + j%4];
        mx = max(mx, v[j]); mn = min(mn, v[j]);
    }
    float pal[8]; pal[0] = (float)mx; pal[1] = (float)mn;
    for (int i = 1; i < 7; i++) pal[1+i] = ((7-i)*mx + i*mn) / 7.0f;
    unsigned long long bits = 0;
    for (int j = 0; j < 16; j++) {
        int best = 0; float bd = fabsf(v[j] - pal[0]);
        for (int i = 1; i < 8; i++) { float d = fabsf(v[j] - pal[i]); if (d < bd) { bd = d; best = i; } }
        bits |= (unsigned long long)best << (3*j);
    }
    unsigned char* o = out + ((long)by * nbx + bx) * 8;
    o[0] = (unsigned char)mx; o[1] = (unsigned char)mn;
    for (int j = 0; j < 6; j++) o[2+j] = (unsigned char)((bits >> (8*j)) & 255ull);
}
'''

_mod = cp.RawModule(code=SRC)
_fbm_tex, _trace, _tracer = (_mod.get_function(n) for n in ('fbm_tex', 'trace', 'tracer'))
_resize, _bc4 = _mod.get_function('resize_wrap'), _mod.get_function('bc4')
TB = 256


def _grid(n):
    return ((n + TB - 1) // TB,), (TB,)


def fbm_tex(w, h, amps, cells, seed, rows=None, mode=0):
    """Octave sum at the texels of rows[0]..rows[-1] of a w x h equirectangular map: float32 (nr, w)."""
    r0, nr = (0, h) if rows is None else (int(rows[0]), int(len(rows)))
    out = cp.empty((nr, w), cp.float32)
    a = cp.asarray(np.asarray(amps, np.float32))
    g, b = _grid(nr * w)
    _fbm_tex(g, b, (out, np.int32(w), np.int32(h), np.int32(r0), np.int32(nr), a, np.int32(len(a)), np.float64(cells), np.int32(seed), np.int32(mode)))
    return out


def trace(V, w, h, T, steps, kappa=0.0, seed=0):
    N = w * h
    q = cp.empty((3, N), cp.float32)
    hg, wg = V.shape[1:]
    g, b = _grid(N)
    _trace(g, b, (q, V, np.int32(wg), np.int32(hg), np.int32(w), np.int32(h), np.float32(T), np.int32(steps), np.float32(kappa), np.int32(seed)))
    return q


def tracer(q, zlut, S, seed, hf):
    N = q.shape[1]
    o0 = cp.empty(N, cp.float32); o1 = cp.empty(N, cp.float32)
    z = cp.asarray(np.asarray(zlut, np.float32))
    g, b = _grid(N)
    _tracer(g, b, (q, np.int64(N), z, np.int32(len(z)), np.float64(S), np.int32(seed), np.float32(hf), o0, o1))
    return o0, o1


def resize_wrap(src, w, h):
    src = cp.ascontiguousarray(src, dtype=cp.float32)
    out = cp.empty((h, w), cp.float32)
    g, b = _grid(w * h)
    _resize(g, b, (src, np.int32(src.shape[1]), np.int32(src.shape[0]), out, np.int32(w), np.int32(h)))
    return out


def bc4(img):
    """img: cupy uint8 (h, w) -> BC4 blocks as bytes."""
    h, w = img.shape
    out = cp.empty((h // 4) * (w // 4) * 8, cp.uint8)
    _bc4(((w // 4 + 15) // 16, (h // 4 + 15) // 16), (16, 16), (img, np.int32(w), np.int32(h), out))
    return out.get().tobytes()
