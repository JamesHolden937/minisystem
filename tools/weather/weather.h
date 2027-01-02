// Weather for a whole planet on one thread; the game uses level 3. No allocation after open(), plain float arrays: so that the same code runs in the game (game/weatherDll.cpp).
//   level 1  rules only: clouds from the mean climate, the hour, the terrain. No memory.
//   level 2  + live moisture: water evaporates, drifts, rains out; winds are the climate's means plus lows that travel on set paths
//   level 3  + live winds: two layers of air (quasi-geostrophic, about 750 and 250 hPa); lows and fronts grow out of the fall of temperature towards the poles, terrain bends them
// Numbers and limits: notes/weather.md
#pragma once
#include <cmath>
#include <cstdint>
#include <cstring>
#include <algorithm>

namespace wx {
constexpr float PI = 3.14159265f;
constexpr double RADIUS = 1500e3, SIDEREAL = 28820.208941, SOLAR = 32324.138, DAY = 86400;
constexpr int G = 3;                                        // ghost rows and columns round a field that is read between its points

struct Knobs {
    float ld = 200e3f;                                      // m, size of storms (deformation radius) at 45 degrees
    float warm = 6 * 86400.f, drag = 100000, high = 40 * 86400.f;     // s: sun restores the temperature fall; ground slows the lower air; and the upper
    float pace = 1;                                          // the weather's clock runs this many times the game's: the sun and what follows it (mist, ground, snow, dust) keep the game's
    float misty = 4;                                        // K, how early mist begins to form: more is more
    float gather = .72f;                                    // share of the trade winds' meeting that gathers water
    float deep = 4000;                                      // m, depth of the damp air
    float hill = 6000;                                      // m, depth of the lower layer: how strongly mountains bend the wind
    float latent = .35f;                                    // share of rain's heat that feeds the storms
    float wet = .036f, back = .81f, sink = .5f, lift = 1.6f;                // climate.py's
    float clear = .16f;                                     // humidity under which the sky is clear
    float line = 3e-5f;                                     // 1/s, how fast the low air runs together along a front
    float arms = 1.3f, cyclone = 1.7f, swirl = 100e3f;                       // tropical swirls: how much their rising air is gathered in spiral arms; how much stronger the strongest are; their mean size (m, centre to strongest wind). Sizes follow the land's rule: heaps and cells real, whole storms as on Earth / 4.25 (the planets' radii)
    float crisp = .9f, broadly = .36f, even = .6f;                      // cloud: how much more by contrast with the air some 200 km round it; width of the ramp from clear to overcast; how much of the difference between latitudes the rank leaves out
    float want[6] = {-.5f, -.4f, -.04f, .28f, .47f, .27f};                      // cloudier (+) or clearer at latitude 7.5, 22.5 .. 82.5 than the simulation has it, in the units of its cloudiness; fitted (fitLat.py) so that latitudes come near the painted maps
    float pour = .9f, rate = 3.2f;                         // rain of air that rises or is nearly full: how fast, how suddenly
    float lcl = .65f;                                        // humidity under which wind climbing a slope brings no rain
    float burst = .6f;                                       // trade winds' meeting: how strongly they run together in a spell (between spells not at all). Steady, it rained at the space center 95 % of the time
};

static inline float clamp(float x, float a, float b) { return x < a ? a : x > b ? b : x; }
static inline float ramp(float x, float a, float b) { x = clamp((x - a) / (b - a), 0, 1); return x * x * (3 - 2 * x); }

struct Weather {
    int W = 0, H = 0, level = 3; size_t N = 0; double time = 0; Knobs K; size_t bytes = 0;
    float *lat, *cosl, *sinl, *f, *kd2, *shear, *tropic, *mean, *tauEq, *warmth, *swing;           // per row
    float *sea, *broad, *near, *full, *damp, *belt[3][4];                                  // fixed fields
    float *gx, *gy, *topo, *sst, *bx, *by, *bdiv, *sand, *sx, *sy;                          // slopes; sea warmer than its latitude (K), and its slopes; sea breeze and how it spreads; deserts
    float *q1, *q2, *tau, *psi, *w, *ice, *fell, *spent, *skin, *fog, *dust, *snow, *mild;                                           // state: potential vorticity (upper, lower), thermal and mean stream function, water, high cloud, recent rain, air that has just rained and rests; ground warmer than its daily mean (K), mist 0..1, dust 0..1, lying snow (mm of water); warmth the low air carries with it (C)
    float *u1, *v1, *u2, *v2, *ou1, *ov1, *ou2, *ov2, *div, *warm, *up;                      // winds now and a step ago, spreading of the low air, warmer than usual (K), rising air (m/s)
    float *low, *tall, *cirrus, *rain, *base, *bolts;                                              // result: low cloud 0..1, towers 0..1, high cloud 0..1, mm an hour, height of the clouds' base above the sea, m; flashes per 1000 km2 and hour
    float *tone;                                                                               // how cloudy, as a rank: 0 the clearest place of the planet, 1 the cloudiest
    float *front, *around;                                                                     // 0..1; humidity some 200 km round
    float *lu, *lv, *freely, *before;                                                          // low wind with the trade winds, how freely air rises, warmth as wind and sun alone would have it
    float *pad, *pad2, *dx, *dy, *t1, *t2, *t3, *zr, *zi, *work, *inv, *al, *ah, *tw; bool fresh = true, calmed = false;

    char* arena = nullptr;                                  // the caller's memory, zeroed, 64-aligned; without it the size is only counted (need())
    float* take(size_t n) { n = (n * 4 + 63) / 64 * 64; char* p = arena ? arena + bytes : nullptr; bytes += n; return (float*)p; }
    void layout() {
        bytes = 0;
        for (float** p : {&lat, &cosl, &sinl, &f, &kd2, &shear, &tropic, &mean, &tauEq, &warmth, &swing}) *p = take(H);
        for (float** p : {&sea, &broad, &near, &full, &damp, &gx, &gy, &topo, &q1, &q2, &tau, &psi, &w, &ice, &fell, &spent, &u1, &v1, &u2, &v2, &ou1, &ov1, &ou2, &ov2, &div, &warm, &up, &low, &tall, &cirrus, &rain, &base, &dx, &dy, &t1, &t2, &t3, &lu, &lv, &freely, &before, &sst, &bx, &by, &bdiv, &sand, &sx, &sy, &skin, &fog, &dust, &snow, &bolts, &mild, &front, &around, &tone}) *p = take(N);
        for (auto& b : belt) for (float*& p : b) p = take(N);
        pad = take((size_t)(W + 2 * G) * (H + 2 * G)); pad2 = take((size_t)(W + 2 * G) * (H + 2 * G)); zr = take(N); zi = take(N); work = take(32 * W); inv = take(2 * (size_t)H * (W / 2 + 1)); al = take(H); ah = take(H); tw = take(2 * W);
    }
    static size_t need(const void* in) { Weather w; w.size(in); w.layout(); return w.bytes; }
    void size(const void* in) { int d[2]; memcpy(d, in, 8); W = d[0]; H = d[1]; N = (size_t)W * H; }

    bool open(const void* in, size_t length, void* memory, int lev) {      // in: prep.py's file
        size(in); if (length != 8 + 12 * (size_t)H + 22 * 4 * N || W < 64 || W > 4096 || H * 2 != W) return false;
        arena = (char*)memory; level = lev; layout(); const char* from = (const char*)in + 8; auto get = [&](float* p, size_t n) { memcpy(p, from, n * 4); from += n * 4; };
        get(shear, H); get(warmth, H); get(swing, H); for (float* p : {sea, broad, near, full}) get(p, N); for (auto& b : belt) for (float* p : b) get(p, N); for (float* p : {damp, sst, bx, by, bdiv, sand}) get(p, N);
        const double om = 2 * M_PI / SIDEREAL, f45 = 2 * om * sin(M_PI / 4);
        for (int j = 0; j < H; j++) {
            double a = M_PI / 2 - (j + .5) / H * M_PI; lat[j] = a; cosl[j] = cos(a); sinl[j] = sin(a); f[j] = 2 * om * sin(a); kd2[j] = (f[j] / f45 / K.ld) * (f[j] / f45 / K.ld);
            tropic[j] = 1 - ramp(fabs(a) * 180 / M_PI, 30, 44);
            al[j] = cos(M_PI / 2 - (double)j / H * M_PI) / cos(a); ah[j] = cos(M_PI / 2 - (j + 1.) / H * M_PI) / cos(a);   // weights of the rows north and south
        }
        double dphi = M_PI / H, t = 0, area = 0, m = 0; for (int j = 0; j < H; j++) { t += (j ? (shear[j] + shear[j - 1]) / 4 : 0) * RADIUS * dphi; tauEq[j] = t; area += cosl[j]; m += t * cosl[j]; }
        for (int j = 0; j < H; j++) tauEq[j] -= m / area;                                          // u = -dpsi/dy, y to the north
        for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) {
            size_t c = (size_t)j * W + i; float mx = 1 / (2 * (float)(RADIUS * dphi) * std::max(cosl[j], .05f)), my = 1 / (2 * (float)(RADIUS * dphi));
            gx[c] = (near[(size_t)j * W + (i + 1) % W] - near[(size_t)j * W + (i + W - 1) % W]) * mx; gy[c] = (near[(size_t)std::max(j - 1, 0) * W + i] - near[(size_t)std::min(j + 1, H - 1) * W + i]) * my;
            sx[c] = (sst[(size_t)j * W + (i + 1) % W] - sst[(size_t)j * W + (i + W - 1) % W]) * mx; sy[c] = (sst[(size_t)std::max(j - 1, 0) * W + i] - sst[(size_t)std::min(j + 1, H - 1) * W + i]) * my;
            topo[c] = f[j] * std::min(broad[c], 2500.f) / K.hill;
        }
        for (int i = 0; i < W; i++) { tw[2 * i] = cos(2 * M_PI * i / W); tw[2 * i + 1] = -sin(2 * M_PI * i / W); }
        // factors of both solves, for every wave number: mean flow (nearly plain Laplace) and thermal flow (Laplace - kd2)
        double s = 1 / (dphi * dphi);
        for (int part = 0; part < 2; part++) for (int k = 0; k <= W / 2; k++) { double last = 0; for (int j = 0; j < H; j++) {
            double e = part ? kd2[j] * RADIUS * RADIUS + .01 : 1e-3, b = -(al[j] + ah[j]) * s - (double)k * k / (cosl[j] * (double)cosl[j]) - e; if (j) b -= al[j] * s * last;
            double q = 1 / b; inv[((size_t)j * 2 + part) * (W / 2 + 1) + k] = q; last = ah[j] * s * q; } }
        reset(1); return true;
    }

    // everything a save must hold; the rest follows from it
    template <class F> void state(F each) { for (float* p : {q1, q2, tau, w, ice, fell, spent, skin, fog, dust, snow, mild, low, u1, v1, u2, v2, ou1, ov1, ou2, ov2, rain, up, warm}) each(p, N * 4); each((float*)&time, 8); each((float*)&fresh, sizeof fresh); }

    // the same in 16 bits a number, for the game's saves: winds are worked out anew. Not bit-identical, but the same weather
    size_t packed() const { return 16 + 12 * (8 + 2 * N); }
    void pack(void* to) { char* o = (char*)to; const int head[2] = {W, H}; memcpy(o, head, 8); memcpy(o + 8, &time, 8); o += 16; for (float* p : {q1, q2, tau, w, ice, fell, spent, skin, fog, dust, snow, mild}) {
        float a = p[0], b = p[0]; for (size_t c = 0; c < N; c++) a = std::min(a, p[c]), b = std::max(b, p[c]); const float g = b > a ? 65535 / (b - a) : 0; const float ab[2] = {a, b}; memcpy(o, ab, 8); uint16_t* q = (uint16_t*)(o + 8); for (size_t c = 0; c < N; c++) q[c] = (uint16_t)(int)((p[c] - a) * g + .5f); o += 8 + 2 * N; } }
    bool unpack(const void* in, size_t length) { const char* o = (const char*)in; int head[2]; if (length != packed()) return false; memcpy(head, o, 8); if (head[0] != W || head[1] != H) return false; reset(1); memcpy(&time, o + 8, 8); o += 16;
        for (float* p : {q1, q2, tau, w, ice, fell, spent, skin, fog, dust, snow, mild}) { float ab[2]; memcpy(ab, o, 8); const uint16_t* q = (const uint16_t*)(o + 8); const float g = (ab[1] - ab[0]) / 65535; for (size_t c = 0; c < N; c++) p[c] = ab[0] + q[c] * g; o += 8 + 2 * N; }
        if (level == 3) invert(); fresh = true; return true; }

    void reset(uint32_t seed) {
        fresh = true; time = 0; for (float* p : {ice, skin, fog, dust, snow, low, rain, tall, cirrus, div, front, around, tone, before, u1, v1, u2, v2, ou1, ov1, ou2, ov2, lu, lv, dx, dy, t1, t2, t3, base, bolts}) memset(p, 0, N * 4);        // everything: what is not a number would live on in any field left out
        memset(spent, 0, N * 4); memset(psi, 0, N * 4); memset(up, 0, N * 4); memset(warm, 0, N * 4);
        for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) {
            size_t c = (size_t)j * W + i; w[c] = .6f * full[c]; fell[c] = 2; mild[c] = warmth[j]; tau[c] = tauEq[j] * .6f;
            float n = 0; for (int k = 3; k < 9; k++) n += sinf(k * 2 * PI * i / W + (k * 7919u * seed % 628) * .01f + lat[j] * 5);
            q1[c] = f[j] - kd2[j] * tau[c] + n * 4e-6f * cosl[j]; q2[c] = f[j] + kd2[j] * tau[c] + topo[c] + n * 3e-6f * cosl[j];
        }
        if (level == 3) invert();
    }

    // ---- Fourier transform along eight rows at once (Stockham, radix 4) ---------------------------------------------------------------------------------------------------
    void fft(float*& xr, float*& xi, float*& yr, float*& yi) {
        int n = W, s = 1;
        while (n > 1) {
            if (n >= 4) { int m = n / 4; for (int p = 0; p < m; p++) {
                const float w1r = tw[2 * p * s], w1i = tw[2 * p * s + 1], w2r = tw[4 * p * s], w2i = tw[4 * p * s + 1], w3r = tw[6 * p * s], w3i = tw[6 * p * s + 1];
                const float *ar = xr + 8 * s * p, *ai = xi + 8 * s * p; float *br = yr + 32 * s * p, *bi = yi + 32 * s * p; const int o = 8 * s * m, z = 8 * s;
#pragma clang loop vectorize(assume_safety)
                for (int q = 0; q < z; q++) {
                    float a = ar[q], A = ai[q], b = ar[q + o], B = ai[q + o], c = ar[q + 2 * o], C = ai[q + 2 * o], d = ar[q + 3 * o], D = ai[q + 3 * o];
                    float pr = a + c, pi = A + C, mr = a - c, mi = A - C, sr = b + d, si = B + D, jr = -(B - D), ji = b - d, x, y;
                    br[q] = pr + sr; bi[q] = pi + si;
                    x = mr - jr; y = mi - ji; br[q + z] = x * w1r - y * w1i; bi[q + z] = x * w1i + y * w1r;
                    x = pr - sr; y = pi - si; br[q + 2 * z] = x * w2r - y * w2i; bi[q + 2 * z] = x * w2i + y * w2r;
                    x = mr + jr; y = mi + ji; br[q + 3 * z] = x * w3r - y * w3i; bi[q + 3 * z] = x * w3i + y * w3r;
                } } n = m; s *= 4;
            } else { const int z = 8 * s;
#pragma clang loop vectorize(assume_safety)
                for (int q = 0; q < z; q++) { float a = xr[q], A = xi[q], b = xr[q + z], B = xi[q + z]; yr[q] = a + b; yi[q] = A + B; yr[q + z] = a - b; yi[q + z] = A - B; }
                n = 1; s *= 2; }
            std::swap(xr, yr); std::swap(xi, yi);
        }
    }
    void rows(float* re, float* im, bool back) {             // all rows, in place; forward leaves waves in natural order
        for (int j = 0; j < H; j += 8) {
            float *a = work, *b = work + 8 * W, *c = work + 16 * W, *d = work + 24 * W;
            for (int k = 0; k < 8; k++) { const float *r = re + (size_t)(j + k) * W, *m = im + (size_t)(j + k) * W; for (int i = 0; i < W; i++) a[8 * i + k] = r[i], b[8 * i + k] = m[i]; }
            if (back) fft(b, a, d, c); else fft(a, b, c, d);
            const float g = back ? 1.f / W : 1.f;
            for (int k = 0; k < 8; k++) { float *r = re + (size_t)(j + k) * W, *m = im + (size_t)(j + k) * W; for (int i = 0; i < W; i++) r[i] = a[8 * i + k] * g, m[i] = b[8 * i + k] * g; }
        }
    }

    // stream functions from potential vorticity: two real fields ride in one complex transform
    void invert() {
        double m = 0, a = 0; for (int j = 0; j < H; j++) { double r = 0; const size_t o = (size_t)j * W; for (int i = 0; i < W; i++) { zr[o + i] = .5f * (q1[o + i] + q2[o + i] - topo[o + i]) - f[j]; zi[o + i] = .5f * (q1[o + i] - q2[o + i] + topo[o + i]); r += zr[o + i]; } m += r * cosl[j]; a += (double)W * cosl[j]; }
        const float mm = m / a; for (size_t c = 0; c < N; c++) zr[c] = (zr[c] - mm) * (float)(RADIUS * RADIUS), zi[c] *= (float)(RADIUS * RADIUS);
        rows(zr, zi, false);
        const int M = W / 2 + 1; const float s = (float)(H / M_PI * H / M_PI);
        for (int j = 0; j < H; j++) {                         // take the two fields apart: waves 0..W/2 of the first in the left half, of the second in the right (work holds the row)
            float *r = zr + (size_t)j * W, *i = zi + (size_t)j * W, *R = t1 + (size_t)j * W, *I = t2 + (size_t)j * W; R[0] = r[0]; I[0] = 0; R[W / 2] = i[0]; I[W / 2] = 0;     // the shortest wave is dropped
            for (int k = 1; k < W / 2; k++) { float x = r[k], y = i[k], X = r[W - k], Y = i[W - k]; R[k] = .5f * (x + X); I[k] = .5f * (y - Y); R[W / 2 + k] = .5f * (y + Y); I[W / 2 + k] = .5f * (X - x); }
        }
        for (int j = 0; j < H; j++) for (int part = 0; part < 2; part++) {
            const float *q = inv + ((size_t)j * 2 + part) * M; float *R = t1 + (size_t)j * W + part * W / 2, *I = t2 + (size_t)j * W + part * W / 2; const float l = al[j] * s;
            if (j) { const float *P = R - W, *Q = I - W;
#pragma clang loop vectorize(assume_safety)
                for (int k = 0; k < W / 2; k++) R[k] = (R[k] - l * P[k]) * q[k], I[k] = (I[k] - l * Q[k]) * q[k]; }
            else for (int k = 0; k < W / 2; k++) R[k] *= q[k], I[k] *= q[k];
        }
        for (int j = H - 2; j >= 0; j--) for (int part = 0; part < 2; part++) {
            const float *q = inv + ((size_t)j * 2 + part) * M; float *R = t1 + (size_t)j * W + part * W / 2, *I = t2 + (size_t)j * W + part * W / 2; const float u = ah[j] * s; const float *P = R + W, *Q = I + W;
#pragma clang loop vectorize(assume_safety)
            for (int k = 0; k < W / 2; k++) R[k] -= u * q[k] * P[k], I[k] -= u * q[k] * Q[k];
        }
        for (int j = 0; j < H; j++) {
            float *r = zr + (size_t)j * W, *i = zi + (size_t)j * W, *R = t1 + (size_t)j * W, *I = t2 + (size_t)j * W; r[0] = R[0]; i[0] = R[W / 2]; r[W / 2] = i[W / 2] = 0;
            for (int k = 1; k < W / 2; k++) { float a = R[k], A = I[k], b = R[W / 2 + k], B = I[W / 2 + k]; r[k] = a - B; i[k] = A + b; r[W - k] = a + B; i[W - k] = b - A; }
        }
        rows(zr, zi, true); memcpy(psi, zr, N * 4); memcpy(tau, zi, N * 4);
        winds();
    }

    void winds() {                                           // from the stream functions, plus the trade winds below
        std::swap(u1, ou1); std::swap(v1, ov1); std::swap(u2, ou2); std::swap(v2, ov2);
        const float my = (float)(H / M_PI / RADIUS / 2);
        for (int j = 0; j < H; j++) {
            const float mx = my / cosl[j]; const size_t o = (size_t)j * W; const bool n = j == 0, s = j == H - 1; const float *pn = psi + (n ? o : o - W), *ps = psi + (s ? o : o + W), *tn = tau + (n ? o : o - W), *ts = tau + (s ? o : o + W), *p = psi + o, *t = tau + o;
            auto one = [&](int i, int a, int b) { int x = n ? (i + W / 2) % W : i, y = s ? (i + W / 2) % W : i; float U = -(pn[x] - ps[y]) * my, T = -(tn[x] - ts[y]) * my, V = (p[b] - p[a]) * mx, S = (t[b] - t[a]) * mx; u1[o + i] = U + T; v1[o + i] = V + S; u2[o + i] = U - T; v2[o + i] = V - S; };
            one(0, W - 1, 1); one(W - 1, W - 2, 0);
            if (n || s) for (int i = 1; i < W - 1; i++) one(i, i - 1, i + 1);
            else for (int i = 1; i < W - 1; i++) { float U = -(pn[i] - ps[i]) * my, T = -(tn[i] - ts[i]) * my, V = (p[i + 1] - p[i - 1]) * mx, S = (t[i + 1] - t[i - 1]) * mx; u1[o + i] = U + T; v1[o + i] = V + S; u2[o + i] = U - T; v2[o + i] = V - S; }
        }
    }

    // ---- reading fields where the air came from ----------------------------------------------------------------------------------------------------------------------------
    void ghosts(const float* a, float* p, float sign = 1) {   // sign -1 for winds: beyond a pole east is west
        const int S = W + 2 * G;
        for (int j = -G; j < H + G; j++) {
            int y = j, h = 0; if (j < 0) y = -1 - j, h = W / 2; if (j >= H) y = 2 * H - 1 - j, h = W / 2; const float* r = a + (size_t)y * W; float* d = p + (size_t)(j + G) * S + G;
            if (!h) memcpy(d, r, W * 4); else { for (int i = 0; i < W / 2; i++) d[i] = sign * r[i + h], d[i + W / 2] = sign * r[i]; }
            for (int i = 0; i < G; i++) d[-1 - i] = d[W - 1 - i], d[W + i] = d[i];
        }
    }
    static inline int hold(int i, int b) { return i < 1 ? 1 : i > b ? b : i; }          // whole numbers, so that even a broken wind (NaN) never reads outside: in the game that would crash everything
    inline float linear(const float* p, int S, float x, float y) const { const int i = hold((int)x, S - 3), j = hold((int)y, H + 2 * G - 3); float a = x - i, b = y - j; const float* q = p + (size_t)j * S + i; return (q[0] + (q[1] - q[0]) * a) * (1 - b) + (q[S] + (q[S + 1] - q[S]) * a) * b; }

    // Where the air at each point was dt ago, in columns and rows of the padded field: half way back with the wind here, all the way with the wind found there. Away from the poles along latitude and
    // longitude (a great circle would bring air in from 0.4 km nearer the equator every step, enough for a false east wind of 10 m/s); near them on the sphere, with that error taken out.
    void trace(const float* u, const float* v, const float* ou, const float* ov, float dt) {
        const int S = W + 2 * G; const float cx = W / (2 * PI), cy = H / PI, k = dt / (float)RADIUS; const float e = fresh ? 0 : .5f; float* m = pad2;
        for (size_t c = 0; c < N; c++) t1[c] = u[c] + e * (u[c] - ou[c]), t2[c] = v[c] + e * (v[c] - ov[c]);
        ghosts(t1, pad, -1); ghosts(t2, m, -1);
        for (int j = 0; j < H; j++) {
            const float sl = sinl[j], cl = cosl[j], y0 = (float)j + G, tn = sl / cl; const size_t o = (size_t)j * W;
            if (cl > .2f) {
                const float ax = -k * .5f * cx / cl, ay = k * .5f * cy, half = .5f * k, bx = -k * cx / cl;
#pragma clang loop vectorize(assume_safety)
                for (int i = 0; i < W; i++) {
                    float x = i + G + t1[o + i] * ax, y = y0 + t2[o + i] * ay; x = x < 0 ? x + W : x; x = x >= W + G ? x - W : x;
                    const float U = linear(pad, S, x, y), V = linear(m, S, x, y), d = -V * half * tn;            // 1 / cos(lat + d') to second order
                    x = i + U * bx * (1 + d * (1 + d)); x = x < 0 ? x + W : x; x = x >= W ? x - W : x; dx[o + i] = x + G; dy[o + i] = clamp(y0 + V * k * cy, G - .5f, H + G - .5f);
                }
            } else {
                const float t = clamp(tn, -20, 20) * .5f;
#pragma clang loop vectorize(assume_safety)
                for (int i = 0; i < W; i++) {
                    const float a = -t1[o + i] * k, b = -t2[o + i] * k + a * a * t, d2 = a * a + b * b, sn = 1 - d2 * (1.f / 6) * (1 - d2 * .05f), cs = 1 - d2 * .5f * (1 - d2 * (1.f / 12));     // sin(d)/d, cos(d)
                    const float z = sl * cs + cl * b * sn, X = cl * cs - sl * b * sn, Y = a * sn, r = sqrtf(X * X + Y * Y); float x = atan2f(Y, X) * cx + i; x = x < 0 ? x + W : x; x = x >= W ? x - W : x;
                    dx[o + i] = x + G; dy[o + i] = clamp((PI / 2 - atan2f(z, r)) * cy - .5f + G, G - .5f, H + G - .5f);
                }
            }
        }
    }
    template <bool HOLD> void pull(const float* a, float* out) {   // cubic; HOLD: never beyond the four nearest values
        ghosts(a, pad); const int S = W + 2 * G; const float* p = pad;
#pragma clang loop vectorize(assume_safety)
        for (size_t c = 0; c < N; c++) {
            const float x = dx[c], y = dy[c]; const int i = hold((int)x, S - 3), j = hold((int)y, H + 2 * G - 3); const float s = x - i, t = y - j;
            const float a0 = -s * (s - 1) * (s - 2) * (1.f / 6), a1 = (s + 1) * (s - 1) * (s - 2) * .5f, a2 = -(s + 1) * s * (s - 2) * .5f, a3 = (s + 1) * s * (s - 1) * (1.f / 6);
            const float b0 = -t * (t - 1) * (t - 2) * (1.f / 6), b1 = (t + 1) * (t - 1) * (t - 2) * .5f, b2 = -(t + 1) * t * (t - 2) * .5f, b3 = (t + 1) * t * (t - 1) * (1.f / 6);
            const float *q = p + ((size_t)j * S + i), *n = q - S, *r = q + S, *e = q + 2 * S;
            float v = b0 * (a0 * n[-1] + a1 * n[0] + a2 * n[1] + a3 * n[2]) + b1 * (a0 * q[-1] + a1 * q[0] + a2 * q[1] + a3 * q[2]) + b2 * (a0 * r[-1] + a1 * r[0] + a2 * r[1] + a3 * r[2]) + b3 * (a0 * e[-1] + a1 * e[0] + a2 * e[1] + a3 * e[2]);
            if (HOLD) { float lo = std::min(std::min(q[0], q[1]), std::min(r[0], r[1])), hi = std::max(std::max(q[0], q[1]), std::max(r[0], r[1])); v = v < lo ? lo : v > hi ? hi : v; }
            out[c] = v;
        }
    }

    // ---- winds of levels 1 and 2 and the trade winds ------------------------------------------------------------------------------------------------------------------------
    float where(int i) const {                               // latitude the trade winds meet at, by longitude: long waves that travel west
        float l = 2 * PI * i / W, t = (float)(time / DAY); return 7.5f * (.45f * sinf(l + .11f * t + 1) + .35f * sinf(3 * l + .5f * t + 2.2f) + .3f * sinf(5 * l + 1.1f * t + .4f) + .2f * sinf(8 * l + 1.9f * t + 4.f));
    }
    void trades(bool all) {                                  // into t1, t2 (winds), div; t3: how freely air rises there. all: at every latitude (levels 1, 2)
        for (int i = 0; i < W; i++) work[i] = where(i) / 9;
        for (int j = 0; j < H; j++) { const size_t o = (size_t)j * W; const float g = all ? 1 : tropic[j]; if (g == 0) { for (int i = 0; i < W; i++) t1[o + i] = t2[o + i] = div[o + i] = 0, t3[o + i] = 1; continue; }
            const float days = (float)(time / DAY), tilt = 9 * (.5f - (j + .5f) / H) * PI; float* pulse = work + W;        // the meeting comes in spells: waves that travel west
            for (int i = 0; i < W; i++) { const float l = 2 * PI * i / W; pulse[i] = K.burst * ramp(sinf(11 * l + 2.6f * days + tilt) + .8f * sinf(19 * l + 4.3f * days - 1.7f * tilt + 2), .4f, 1.6f); }
#pragma clang loop vectorize(assume_safety)
            for (int i = 0; i < W; i++) { const size_t c = o + i; float b = work[i], s = std::max(-b, 0.f), n = std::max(b, 0.f), m = 1 - s - n;
                t1[c] = g * (s * belt[0][0][c] + m * belt[1][0][c] + n * belt[2][0][c]); t2[c] = g * (s * belt[0][1][c] + m * belt[1][1][c] + n * belt[2][1][c]); div[c] = g * (s * belt[0][2][c] + m * belt[1][2][c] + n * belt[2][2][c]); div[c] *= div[c] < 0 ? pulse[i] : 1;
                t3[c] = 1 + g * (s * belt[0][3][c] + m * belt[1][3][c] + n * belt[2][3][c] - 1); } }
    }
    static float dice(uint32_t a) { a ^= a >> 15; a *= 0x2c1b3c6du; a ^= a >> 12; a *= 0x297a2d39u; a ^= a >> 15; return (a & 0xffffff) / 16777216.f; }
    void waves() {                                           // damp swirls that drift west with the trade winds (levels 2 and 3): the two layers of level 3 cannot make them so near the equator
        for (int n = 0; n < 40; n++) {
            const double life = 4 * DAY, a = time / life + n / 40. + 90; const int turn = (int)a; const float age = (float)(a - turn); const uint32_t id = turn * 64 + n + 7000; const float side = n & 1 ? -1 : 1;
            const float la0 = side * (2 + 13 * dice(id * 3 + 1) + 5 * age) * PI / 180, lo0 = 2 * PI * (n / 40.f + .3f * dice(id * 3 + 2)) - age * (float)(life * 5 / RADIUS), size = K.swirl * (.7f + .6f * dice(id * 3 + 3)) / (float)RADIUS, power = sinf(PI * age), big = 1 + (K.cyclone - 1) * ramp(dice(id * 3 + 4), .4f, .9f), spin = side * 7 * power * big, turned = 2 * PI * dice(id * 3 + 5) + side * (float)(time / (.8 * DAY) - (double)(long long)(time / (.8 * DAY))) * 2 * PI;
            // two arms that wind inwards the way the air turns, and turn slowly with it
            stamp(lo0, la0, size, [&](size_t c, float x, float y, float e) { const float r2 = x * x + y * y, r = sqrtf(r2), arm = cosf(2 * atan2f(y, x) - 2 * turned + side * 4.2f * logf(r + .15f)), in = ramp(r, .25f, .7f);
                t1[c] -= spin * y * e; t2[c] += spin * x * e; div[c] -= power * big * 1.1e-5f * e * (1 - .5f * r2 + K.arms * in * arm * (1 + .4f * r2)); }); }
    }
    template <class F> void stamp(float lo0, float la0, float size, F put) {
        const int j0 = std::max(0, (int)((PI / 2 - la0 - 3 * size) / PI * H)), j1 = std::min(H, (int)((PI / 2 - la0 + 3 * size) / PI * H));
        for (int j = j0; j < j1; j++) { const float y = (lat[j] - la0) / size, ey = expf(.5f - .5f * y * y), px = 2 * PI / W * cosl[j] / size; const int h = std::min(W / 2, (int)(3 / px)), m = (int)floorf(lo0 / (2 * PI) * W);
            for (int i = m - h; i < m + h; i++) { const float x = (2 * PI * (i + .5f) / W - lo0) * cosl[j] / size; put((size_t)j * W + ((i % W) + W) % W, x, y, ey * expf(-.5f * x * x)); } }
    }
    void paths() {                                           // level 2: 14 lows that are born, travel east, fade and are born elsewhere
        for (int j = 0; j < H; j++) { const float g = 6 * expf(-powf((fabsf(lat[j]) * 180 / PI - 50) / 11, 2)); for (int i = 0; i < W; i++) t1[(size_t)j * W + i] += g; }
        for (int n = 0; n < 14; n++) {
            const double life = 5.5 * DAY, a = time / life + n / 14. + 50; const int turn = (int)a; const float age = (float)(a - turn); const uint32_t id = turn * 64 + n; const float side = n & 1 ? -1 : 1;
            const float la0 = side * (43 + 9 * dice(id * 3 + 1) + 9 * age) * PI / 180, lo0 = 2 * PI * (n / 14.f + .3f * dice(id * 3 + 2)) + age * (float)(life * 9 / RADIUS) / cosf(la0), size = (300e3f + 120e3f * dice(id * 3 + 3)) / (float)RADIUS, power = sinf(PI * age); const float wind = 17 * power;
            stamp(lo0, la0, size, [&](size_t c, float x, float y, float e) {                                       // comma of rising air: a front that trails towards the equator
                const float q = x - .5f + .45f * side * y, z = std::max(side * y - .3f, 0.f), front = expf(-7 * q * q - 4 * z * z);
                t1[c] -= side * wind * y * e; t2[c] += side * wind * x * e; div[c] -= power * (1.5e-5f * front * e + .3e-5f * e - .9e-5f * std::max(-x, 0.f) * e); }); }
    }

    // sea breeze: by day towards the land, by night, weaker, away from it. Sum of the sine and cosine of the longitude, so that no point needs its own
    void breeze() {
        const double t = -time / K.pace / SOLAR; const float n = 2 * PI * (float)(t - (long long)t) + 1.05f; for (int i = 0; i < W; i++) { const float h = cosf(2 * PI * ((i + .5f) / W - .5f) - n); work[i] = 5 * (h > 0 ? h : .4f * h); }
        for (int j = 0; j < H; j++) { const size_t o = (size_t)j * W; const float g = clamp(warmth[j] / 12, 0, 1); for (int i = 0; i < W; i++) { const size_t c = o + i; const float k = g * work[i]; t1[c] += k * bx[c]; t2[c] += k * by[c]; div[c] += .5f * k * bdiv[c]; } }
    }

    // Fronts. The low air carries its warmth along; winds that run together sharpen the edge between warm and cold air to a line some cells wide, as they do on Earth. The two layers' own warmth is too smooth for that.
    // Along such a line the low air gathers and rises: a band of cloud and rain that trails from its low; in frigid air a weak one, or the poles drown
    void fronts(float dt) {
        const float my = (float)(H / M_PI / RADIUS / 2), back1 = dt / (2.5f * 86400);
        for (int j = 0; j < H; j++) {
            const size_t o = (size_t)j * W, n = j ? o - W : o, s = j < H - 1 ? o + W : o; const float mx = my / std::max(cosl[j], .1f), g = 1 - tropic[j];
            auto one = [&](int i, int a, int b) { const size_t c = o + i; const float x = (mild[o + b] - mild[o + a]) * mx, y = (mild[n + i] - mild[s + i]) * my, ux = (lu[o + b] - lu[o + a]) * mx, uy = (lu[n + i] - lu[s + i]) * my, vx = (lv[o + b] - lv[o + a]) * mx, vy = (lv[n + i] - lv[s + i]) * my;
                const float k = sqrtf(x * x + y * y) + 1e-9f, grow = -(x * x * ux + x * y * (vx + uy) + y * y * vy) / k;                    // K/m; how fast it sharpens, K/m/s
                front[c] = g * ramp(k, 3.5e-5f, 1.1e-4f) * (.35f + .65f * ramp(grow, 0, 8e-10f)); };
            one(0, W - 1, 1); one(W - 1, W - 2, 0);
#pragma clang loop vectorize(assume_safety)
            for (int i = 1; i < W - 1; i++) one(i, i - 1, i + 1);
        }
        for (int j = 0; j < H; j++) { const size_t o = (size_t)j * W; for (int i = 0; i < W; i++) { const size_t c = o + i; div[c] -= K.line * front[c] * (.15f + .85f * ramp(mild[c], -8, 8)); mild[c] += (warmth[j] + .7f * sst[c] - mild[c]) * back1; } }
    }
    // humidity's mean over some 200 km: running sums, three times each way would be a bell; twice is enough for the eye
    void surround() {
        for (size_t c = 0; c < N; c++) t1[c] = w[c] / full[c];
        for (int turn = 0; turn < 2; turn++) {
            for (int j = 0; j < H; j++) { const int r = std::min((int)(110e3f / (2 * PI / W * (float)RADIUS * cosl[j]) + .5f), W / 8); const float *a = t1 + (size_t)j * W; float *b = t2 + (size_t)j * W, s = 0; for (int i = -r; i <= r; i++) s += a[(i + W) % W];
                const float q = 1.f / (2 * r + 1); for (int i = 0; i < W; i++) { b[i] = s * q; int x = i + r + 1, y = i - r; x -= x >= W ? W : 0; y += y < 0 ? W : 0; s += a[x] - a[y]; } }
            const int r = (int)(110e3f / (PI / H * (float)RADIUS) + .5f); const float q = 1.f / (2 * r + 1); memset(work, 0, W * 4); for (int k = -r; k <= r; k++) { const float* a = t2 + (size_t)std::max(k, 0) * W; for (int i = 0; i < W; i++) work[i] += a[i]; }
            for (int j = 0; j < H; j++) { float* b = t1 + (size_t)j * W; const float *x = t2 + (size_t)std::min(j + r + 1, H - 1) * W, *y = t2 + (size_t)std::max(j - r, 0) * W; for (int i = 0; i < W; i++) b[i] = work[i] * q, work[i] += x[i] - y[i]; }
        }
        memcpy(around, t1, N * 4);
    }

    // ---- the ground and the air on it: warmth of the hour, mist, dust, snow, lightning -----------------------------------------------------------------------------------------
    void ground(const float* u, const float* v, float dt) {
        const double t = -time / K.pace / SOLAR; const float n = 2 * PI * (float)(t - (long long)t), hr = dt / K.pace / 3600; for (int i = 0; i < W; i++) work[i] = cosf(2 * PI * ((i + .5f) / W - .5f) - n);      // 1 at noon, -1 at midnight
        for (int j = 0; j < H; j++) { const size_t o = (size_t)j * W; const float amp = swing[j], mean0 = warmth[j];
#pragma clang loop vectorize(assume_safety)
            for (int i = 0; i < W; i++) { const size_t c = o + i; const float land = 1 - sea[c], sun = work[i], rh = w[c] / full[c], wind = .55f * sqrtf(u[c] * u[c] + v[c] * v[c]);          // of 10 m height
                skin[c] += (land * 2 * amp * (1 - .7f * low[c]) * sun - skin[c]) * std::min(dt / K.pace / 9000, 1.f);                                                     // lags the sun by a sixth of a day
                const float soil = ramp(fell[c], .5f, 5), damp1 = clamp(.44f + .55f * rh + land * .1f * soil + .1f * sea[c], .1f, 1), dry = 20 * (1 - damp1);      // K the air must cool by before mist forms
                // land: the clear, calm night cools damp air. sea: mild damp air drifts over colder water; without that chill no mist, however damp
                const float cooled = -skin[c] * (1 - .4f * ramp(wind, 1.5f, 7)), chilled = clamp(-(u[c] * sx[c] + v[c] * sy[c]) * 30000, 0, 6) - .45f * sst[c];
                const float over = land * cooled + sea[c] * chilled - dry, calm = 1 - ramp(wind, land * 4 + sea[c] * 9, land * 9 + sea[c] * 15), want = ramp(over, sea[c] > .5f ? -.5f : -K.misty, sea[c] > .5f ? 3.f : 2.5f) * calm * (1 - .7f * ramp(rain[c], .2f, 1.5f));
                const float up1 = std::min(hr / 1.2f, 1.f), down = std::min(hr / (land * std::max(sun, 0.f) > .1f ? .7f : 2.f), 1.f), d = want - fog[c]; fog[c] = clamp(fog[c] + d * (d > 0 ? up1 : down), 0, 1);
                // dust: strong wind over dry sand by day, carried off by the wind, washed out by rain
                const float raise = sand[c] * ramp(wind + 2.5f * std::max(sun, 0.f), 6, 12) * (1 - soil); dust[c] = clamp(dust[c] * (1 - hr / 9 - std::min(rain[c], 2.f) * hr * .4f) + raise * hr * .35f, 0, 1);
                const float air = mean0 - near[c] * .0081f + skin[c], cold = 1 - ramp(air, -1, 2); snow[c] = std::max(snow[c] + rain[c] * hr * cold - std::max(air, 0.f) * hr * (4 / 24.f), 0.f); snow[c] = std::min(snow[c], 500.f);
                bolts[c] = tall[c] * tall[c] * ramp(rain[c], .3f, 2) * (.25f + 1.75f * land) * 6;
                base[c] = near[c] + 250 + clamp(125 * std::max(dry + .6f * skin[c], 0.f), 150, 3500);                                                                 // 125 m for every K the air has to cool, as for real clouds, and a little more, for air mixes on its way up: 600 to 700 m over warm seas
            } }
    }

    // ---- water: evaporates, rises, rains ------------------------------------------------------------------------------------------------------------------------------------
    void water(const float* u, const float* v, const float* freely, float dt) {
        const double noon = -time / K.pace / SOLAR; const uint32_t turn = (uint32_t)(time / dt) * 2654435761u; const float day = 1 / (float)DAY, eg = level == 3 ? 1 : 0;
        for (int j = 0; j < H; j++) { const size_t o = (size_t)j * W; const float sun0 = 5.5f * powf(cosl[j], 1.3f), ice0 = 1 - ramp(-warmth[j], 1, 6);
#pragma clang loop vectorize(assume_safety)
            for (int i = 0; i < W; i++) { const size_t c = o + i;
                const float hour = cosf(2 * PI * ((i + .5f) / W - .5f) - 2 * PI * (float)(noon - (long long)noon) - .6f), noonish = std::max(hour, 0.f);          // warmest 2 hours of 24 after noon
                const float F = full[c] * (1 + .06f * clamp(warm[c], -8, 8) * eg), U = u[c], V = v[c], sp = sqrtf(U * U + V * V) + 2, land = 1 - sea[c];
                const float give = sea[c] * K.wet * sp * std::max(F - w[c], 0.f) * (.1f + .9f * ice0) + land * std::min(K.back * fell[c], sun0) * noonish * PI;
                const float rise = std::max(U * gx[c] + V * gy[c], 0.f), spread = clamp((div[c] + spent[c] * 9e-6f) * dt * (1 + (K.sink - 1) * (1 - eg)), -.35f, .35f);
                uint32_t z = ((uint32_t)c + turn) * 0x2c1b3c6du; z ^= z >> 15; z *= 0x297a2d39u; z ^= z >> 13; const float luck = (int)(z & 0xffff) * (1.f / 65536) - .5f;
                float W1 = w[c] * (1 - spread + .05f * luck) + give * dt * day; const float rh = W1 / F, rising = clamp(up[c] * 40 - div[c] * 3e4f, 0, 1.5f), heat = land * noonish * ramp(rh, .45f, .8f);
                const float wetness = ramp(rh, .62f - .12f * rising - .1f * heat, 1.02f);
                float fall = std::max(W1 - .97f * F, 0.f) * 3 * day + W1 * day * (K.pour * wetness * (.12f + rising + 1.3f * heat) * K.rate * std::max(1 - 1.15f * spent[c], .02f) * std::min(freely[c], 1.3f) + K.lift * rise * 34.56f * ramp(rh, K.lcl, 1) * std::max(1 - spent[c], .1f) * std::min(freely[c], 1.f));
                fall = std::min(fall * dt, .7f * W1); w[c] = W1 - fall; rain[c] = fall * 3600 / dt; spent[c] = clamp(spent[c] * (1 - dt / (7 * 3600.f)) + ramp(rain[c], .1f, 1.5f) * dt / (2.5f * 3600), 0, 1); fell[c] += (fall / dt * (float)DAY - fell[c]) * std::min(dt * day * .4f, 1.f);
            } }
    }
    void clouds(const float* u, const float* v, float dt) {   // what the eye sees, from the state of the air
        const double noon = -time / K.pace / SOLAR;
        for (int j = 0; j < H; j++) { const size_t o = (size_t)j * W;
#pragma clang loop vectorize(assume_safety)
            for (int i = 0; i < W; i++) { const size_t c = o + i; const float rh = level == 1 ? damp[c] * 1.15f : w[c] / full[c], land = 1 - sea[c];
                const float hour = cosf(2 * PI * ((i + .5f) / W - .5f) - 2 * PI * (float)(noon - (long long)noon) - .6f), noonish = std::max(hour, 0.f), slope = (u[c] * gx[c] + v[c] * gy[c]) * 12;      // up +, down -
                const float rising = clamp(up[c] * 40 - div[c] * 3e4f, -1, 1.5f), heat = land * noonish;
                low[c] = clamp(ramp(rh + (level > 1 ? K.crisp * (rh - around[c]) : 0) + .14f * rising + .1f * heat + .12f * front[c] + .3f * clamp(slope, -1, 1), K.clear, K.clear + K.broadly * 2) * (1 - .25f * land * std::max(-hour, 0.f)), 0, 1);
                tone[c] = rh + (level > 1 ? K.crisp * (rh - around[c]) : 0) + .14f * rising + .1f * heat + .2f * front[c] + .25f * clamp(slope, -1, 1) + .2f * ramp(rain[c], .1f, 1.5f);
                tall[c] = clamp(ramp(rain[c], .15f, 1.4f) * (.35f + .65f * ramp(warmth[j] - near[c] * .0081f, 2, 18)) + .6f * heat * ramp(rh, .62f, .95f) * ramp(warmth[j], 8, 22) + .85f * ramp(front[c], .3f, .8f) * ramp(rh, .3f, .55f) * ramp(mild[c], -4, 8), 0, 1);      // rain, the afternoon over damp land, and lines of storms along fronts
                const float src = std::max(ramp(rain[c], .1f, 1.2f), .8f * ramp(rising, .35f, 1.2f) * ramp(rh, .4f, .8f));
                ice[c] = level == 1 ? .3f * ramp(rh, .6f, 1) : std::max(ice[c] * (1 - dt / (9 * 3600.f)), src); cirrus[c] = ice[c];
            } }
    }

    // Cloudiness as a rank, so that what is drawn always has the tones of a painted map: much clear sky, much thin cloud, little that is dense, and that in the middle of storms and fronts. A plain ramp made half the planet one even grey
    void rank() {
        double m = 0, a = 0, v = 0; for (int j = 0; j < H; j++) { double s = 0, q = 0; const float* r = tone + (size_t)j * W; for (int i = 0; i < W; i++) s += r[i], q += r[i] * r[i]; s /= W; work[j] = (float)s; m += s * cosl[j]; v += (q / W - s * s) * cosl[j]; a += cosl[j]; } m /= a; v /= a;
        if (!(m > -1e6 && m < 1e6)) { memset(tone, 0, N * 4); return; }        // not a number somewhere: it would be a place in memory below. step() starts the winds anew
        const float each = 1 / sqrtf((float)v + 1e-6f); const int B = 1024; float* h = work + H; memset(h, 0, (B + 1) * 4);
        for (int j = 0; j < H; j++) { float s = 0; int n = 0; for (int k = std::max(j - 8, 0); k <= std::min(j + 8, H - 1); k++) s += work[k], n++; const float at = clamp(fabsf(lat[j]) * (float)(12 / PI) - .5f, 0, 4.999f); const int b = (int)at; const float off = K.even * (s / n - (float)m), want = K.want[b] + (K.want[b + 1] - K.want[b]) * (at - b), usual = s / n; float* r = tone + (size_t)j * W;
            // clearer: only what lies round the storms, or they fall apart into specks; cloudier: not the clear gaps, or it is one sheet
            const float lo = want < 0 ? .2f : -1.6f, hi = want < 0 ? 1.2f : -.4f;
            for (int i = 0; i < W; i++) { const float part = ramp((r[i] - usual) * each, lo, hi); r[i] = clamp((r[i] - off + want * (want < 0 ? 1 - part : part) + 1) * (B / 4.f), 0, B - 1.001f); h[(int)r[i] + 1] += cosl[j]; } }
        for (int k = 0; k < B; k++) h[k + 1] += h[k]; const float g = 1 / h[B]; for (size_t c = 0; c < N; c++) { const int k = (int)tone[c]; tone[c] = (h[k] + (h[k + 1] - h[k]) * (tone[c] - k)) * g; }
    }

    // ---- one step ------------------------------------------------------------------------------------------------------------------------------------------------------------
    void ride(float*& a, bool hold) { if (hold) pull<true>(a, t3); else pull<false>(a, t3); std::swap(a, t3); }
    void step(float dt) {
        trades(level < 3); if (level > 1) waves(), breeze(); if (level == 2) paths();
        memcpy(freely, t3, N * 4);
        if (level == 3) for (size_t c = 0; c < N; c++) lu[c] = t1[c] + u2[c], lv[c] = t2[c] + v2[c]; else memcpy(lu, t1, N * 4), memcpy(lv, t2, N * 4);
        if (level == 1) { clouds(lu, lv, dt); time += dt; return; }
        if (level == 2) {
            fresh = true; trace(lu, lv, lu, lv, dt); ride(w, true); ride(spent, true); ride(fog, true); ride(dust, true); shadow(); water(lu, lv, freely, dt); surround();
            for (size_t c = 0; c < N; c++) u1[c] = lu[c] * 1.8f; trace(u1, lv, u1, lv, dt); ride(ice, true); clouds(lu, lv, dt); ground(lu, lv, dt); time += dt; return;
        }
        for (size_t c = 0; c < N; c++) div[c] *= K.gather;
        // upper layer: its potential vorticity and the high clouds ride on it
        trace(u1, v1, ou1, ov1, dt); ride(q1, false); ride(ice, true);
        // lower layer, with the trade winds: vorticity, water, warmth
        for (size_t c = 0; c < N; c++) ou2[c] += lu[c] - u2[c], ov2[c] += lv[c] - v2[c];
        trace(lu, lv, ou2, ov2, dt); ride(q2, false); ride(w, true); ride(spent, true); ride(fog, true); ride(dust, true); ride(mild, true); shadow(); pull<false>(tau, before);
        // sun, ground drag, heat of the rain that fell in the last step. beta: the trade winds are given with the planet's turning already in them; carrying f along with them would count it twice.
        // (Do not take the change of kd2 with latitude out of q the same way: it feeds the storms without end.)
        const float a = dt / K.warm, h = dt / K.high;
        for (int j = 0; j < H; j++) { const size_t o = (size_t)j * W; const float k = kd2[j], te = tauEq[j], fj = f[j], beta = 2 * 2 * PI / (float)SIDEREAL * cosl[j] / (float)RADIUS * dt, calm = tropic[j] * dt / (1.2f * 86400), h1 = h + calm, hot = fabsf(fj) > 1e-4f ? 315 / (2 * fj) * K.latent * 2.5e6f / (1004 * 7000.f) / 3600 * dt * (1 - tropic[j]) : 0;
#pragma clang loop vectorize(assume_safety)
            for (int i = 0; i < W; i++) { const size_t c = o + i; const float t = before[c], d = (te - t) * a + hot * std::min(rain[c], 3.f), z2 = q2[c] - fj - k * t - topo[c], z1 = q1[c] - fj + k * t;
                q1[c] += -k * d - z1 * h1; q2[c] += beta * (lv[c] - v2[c]) + k * d - z2 * (dt / K.drag * (1 + 1.2f * (1 - sea[c])) + calm); before[c] = t + d; } }
        invert(); calmed = false;
        // rising air: where the warmth changed otherwise than wind and sun explain; it gathers or spreads the low water
        for (int j = 0; j < H; j++) { const size_t o = (size_t)j * W; const float g = -f[j] * 2 / (1.21e-4f * 8000) / dt * (1 - tropic[j]), T = f[j] * 2 / 315; float m = 0; for (int i = 0; i < W; i++) m += tau[o + i]; m /= W;
#pragma clang loop vectorize(assume_safety)
            for (int i = 0; i < W; i++) { const size_t c = o + i; const float r = clamp((tau[c] - before[c]) * g, -.12f, .12f); up[c] += (r - up[c]) * .5f; div[c] -= up[c] / K.deep; warm[c] = (tau[c] - m) * T; } }
        fronts(dt); water(lu, lv, freely, dt); surround(); clouds(lu, lv, dt); rank(); ground(lu, lv, dt); fresh = false; time += dt;
        // broken? start the winds anew, keep the hour. Written so that NaN counts as broken in spite of -ffast-math
        uint32_t bad = 0; for (size_t c = 0; c < N; c += 7) { uint32_t b; float s = u1[c] * u1[c] + v1[c] * v1[c]; memcpy(&b, &s, 4); bad |= (b & 0x7fffffff) > 0x47c35000u; }      // over 316 m/s
        if (bad) { double t = time; reset(1); time = t; calmed = true; }
    }
    void shadow() {                                          // rain shadow: damp low air that has to climb is partly held back
        ghosts(broad, pad); const int S = W + 2 * G; for (size_t c = 0; c < N; c++) { float r = broad[c] - linear(pad, S, dx[c], dy[c]); if (r > 0) w[c] *= expf(-r / 2500); }
    }
};
}
