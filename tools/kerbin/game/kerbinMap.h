// Kerbin's ground as the game builds it: the 576 m map, the biome recipes of ../../erosion/biomes.h, the colours and the woods, at any point of the sphere. Used by the game's DLL
// and by kerbinTool, so both give the same ground. Heights follow ../ground.cpp, colours and woods ../view.py: change a rule there first, look at it, then bring it here.
// File ground.bin (export.py): Head, then w*h x {uint16 height, int8 coast, uint8 wall}, then lw*lh x 16 bytes (LAYERS). Row 0 = north, column 0 = longitude -180.
#pragma once
#include "../../erosion/biomes.h"
namespace kerbin {
using namespace ero;
static const double RADIUS = 1.5e6, PI = 3.14159265358979323846;
enum { QUAD = 256, PLANTS = 15 };
enum Layer { GRASS, HIGH, MOUNT, DESERT, BAD, TUNDRA, ICE, SHORE, DRY, SNOWLINE, TREELINE, MOIST, CHALK, BANK, WET, WARM, LAYERS };
inline float TREE_TINT = 1;        // strength of the leaves' land colours on the map's wood colour; KerbinTrees.cs: Retint sets it with CanopyMesh.Strength
enum Plant { OAK, PINE, PALM, BAOBAB, GREEN, COVER, LEAFR, LEAFG, LEAFB, CONIFER, DENSE, BERG, SHADER, SHADEG, SHADEB };      // the first five: a scatter may stand where the value is above 0.5
struct Px { uint16_t h; int8_t coast; uint8_t wall; };
struct Head { char magic[8]; int w, h, lw, lh; float low, step; double x, y, z; float level, flat, end, pad; };        // x, y, z: the space center, in metres; level ground within `flat` m of it, our own again from `end` m

ERO_FN double angle(double y, double x) {            // angle of (x, y) in turns of pi, -1..1, to about 1e-12, without a libm call
    double a = fabs(x), b = fabs(y), lo = a < b ? a : b, hi = (a < b ? b : a) + 1e-300, q = lo / hi;
    const double T = 0.41421356237309503; double big = q > T ? 1 : 0, z = (q - big) / (1 + big * q), s = z * z;
    double r = z * (1 + s * (-1 / 3. + s * (1 / 5. + s * (-1 / 7. + s * (1 / 9. + s * (-1 / 11. + s * (1 / 13. + s * (-1 / 15. + s * (1 / 17. + s * (-1 / 19. + s * (1 / 21. + s * (-1 / 23. + s * (1 / 25. - s * (1 / 27.))))))))))))));
    r = r * 0.31830988618379067 + big * 0.25; r = b > a ? 0.5 - r : r; r = x < 0 ? 1 - r : r; return y < 0 ? -r : r;
}
ERO_FN float ex(float x) { x = x < -20 ? -20 : x > 20 ? 20 : x; float t = 1 + x * (1.f / 1024); t *= t; t *= t; t *= t; t *= t; t *= t; t *= t; t *= t; t *= t; t *= t; return t * t; }      // e^x, a few per cent off at the ends
ERO_FN float wave(float x) { float s, c; sincosTurn(x * 0.159154943f, s, c); return s; }
// woods the user finds light enough (2026-12-25: "do the forests need to be so dense?"): fewer than the climate allows, clearings of some hundred metres, open edges. The viewer has -.012, .042, .30
#ifndef GLADE
#define GLADE .45f
#define FEWER .012f
#define SOFT .10f
#endif
static const float VN = .534f, VL = 1.89f;      // brings this noise to the spread and the width of the viewer's
ERO_FN float vn(At p, float L, uint32_t s) { return clamp01(.5f + VN * noise(p, L * VL, s).h); }
ERO_FN V3 rgb(float r, float g, float b) { return {r, g, b}; }
ERO_FN V3 lerp(V3 a, V3 b, float t) { return a + (b - a) * t; }
ERO_FN float tone(float x) { x = clamp01(x); float s = sqrtf(x), q = sqrtf(s); return x < .0031308f ? 12.92f * x : clamp01(.662002687f * s + .684122060f * q - .323583601f * sqrtf(q) - .0225411470f * x); }      // linear -> sRGB, within 0.003

typedef uint8_t Flag;
struct Block {                                       // one structure of arrays, so that every step runs over all vertices at once
    D3 o; alignas(32) float x[QUAD], y[QUAD], z[QUAD];                    // place: metres from o, which is the middle one of the points
    float nx[QUAD], ny[QUAD], nz[QUAD], bh[QUAD], bx[QUAD], by[QUAD], bz[QUAD], sh[QUAD], sx[QUAD], sy[QUAD], sz[QUAD];        // up; the map's height and slope; what the recipes add
    float coast[QUAD], wall[QUAD], q[QUAD], mask[QUAD], away[QUAD], h[QUAD], slope[QUAD], steep[QUAD], w[LAYERS][QUAD]; };

// Most noises matter at a few vertices only (no heather in a desert). Those that do are packed side by side, filled up to a multiple of 8 so that no point runs alone, worked out, and put back.
struct Pick { int n, m; uint16_t at[QUAD + 8];
    template<class F> Pick(int c, F need) { n = 0; for (int v = 0; v < c; v++) { at[n] = (uint16_t)v; n += need(v) ? 1 : 0; } m = (n + 7) & ~7; for (int i = n; i < m; i++) at[i] = at[n - 1]; } };
static void __attribute__((noinline)) octave(const float* x, const float* y, const float* z, const D3 o, int m, float L, uint32_t s, float a, float* r) {
    const D3 q = o; ERO_IVDEP
    for (int i = 0; i < m; i++) r[i] += a * vn(At{x[i], y[i], z[i], q}, L, s); }
// fbm<O> (O = 0: vn) at the picked points; `other` everywhere else
template<int O> static void __attribute__((noinline)) layer(const Block& b, int c, const Pick& k, float L, uint32_t s, float* out, float other = .5f) {
    alignas(32) float x[QUAD], y[QUAD], z[QUAD], r[QUAD]; for (int v = 0; v < c; v++) out[v] = other; if (!k.n) return;
    for (int i = 0; i < k.m; i++) { int v = k.at[i]; x[i] = b.x[v]; y[i] = b.y[v]; z[i] = b.z[v]; r[i] = 0; }
    float a = O ? .5f : 1, n = 0; for (int j = 0; j < (O ? O : 1); j++) { octave(x, y, z, b.o, k.m, L, s + j, a, r); n += a; a *= .5f; L *= .5f; }
    n = 1 / n; for (int i = 0; i < k.n; i++) out[k.at[i]] = r[i] * n; }

// one biome's recipe where it has weight. SLOPE = false: heights alone
template<Biome B, bool SLOPE> static void __attribute__((noinline)) recipe(Block& b, const float* w, int c) {
    const Pick k(c, [&](int v) { return w[v] != 0; }); if (!k.n) return; const int m = k.m; const D3 o = b.o;
    alignas(32) float x[QUAD], y[QUAD], z[QUAD], nx[QUAD], ny[QUAD], nz[QUAD], h[QUAD], gx[QUAD], gy[QUAD], gz[QUAD];
    for (int i = 0; i < m; i++) { int v = k.at[i]; x[i] = b.x[v]; y[i] = b.y[v]; z[i] = b.z[v]; nx[i] = b.nx[v]; ny[i] = b.ny[v]; nz[i] = b.nz[v]; h[i] = b.bh[v]; gx[i] = b.bx[v]; gy[i] = b.by[v]; gz[i] = b.bz[v]; }
    ERO_IVDEP
    for (int i = 0; i < m; i++) { H4 a{h[i], {gx[i], gy[i], gz[i]}}, r = biome(B, At{x[i], y[i], z[i], o}, V3{nx[i], ny[i], nz[i]}, a); h[i] = r.h - a.h; if (SLOPE) { gx[i] = r.g.x - a.g.x; gy[i] = r.g.y - a.g.y; gz[i] = r.g.z - a.g.z; } }
    for (int i = 0; i < k.n; i++) { int v = k.at[i]; b.sh[v] += w[v] * h[i]; if (SLOPE) { b.sx[v] += w[v] * gx[i]; b.sy[v] += w[v] * gy[i]; b.sz[v] += w[v] * gz[i]; } }
}

struct Map {
    typedef float F16 __attribute__((vector_size(64))); typedef float F8 __attribute__((vector_size(32))); typedef uint8_t U16 __attribute__((vector_size(16))); typedef uint8_t U8 __attribute__((vector_size(8)));       // a point's 16 layers at once; the 8 biomes alone
    const Head* head; const Px* P; const uint8_t* L;
    bool open(const void* file, uint64_t size) { head = (const Head*)file; P = (const Px*)(head + 1); L = (const uint8_t*)(P + (size_t)head->w * head->h);
        return size > sizeof(Head) && head->magic[0] == 'K' && head->magic[7] == '1' && head->w > 0 && size == sizeof(Head) + (uint64_t)head->w * head->h * 4 + (uint64_t)head->lw * head->lh * LAYERS; }
    static void weights(float t, float* a, float* d) { float s = 1 - t; a[0] = s * s * s / 6; a[1] = (3 * t * t * t - 6 * t * t + 4) / 6; a[2] = (3 * s * s * s - 6 * s * s + 4) / 6; a[3] = t * t * t / 6;
        d[0] = -s * s / 2; d[1] = (3 * t * t - 4 * t) / 2; d[2] = (-3 * s * s + 4 * s) / 2; d[3] = t * t / 2; }
    static size_t cell(int i, int j, int w, int h) { int turn = 0; if (j < 0) { j = -1 - j; turn = w / 2; } if (j >= h) { j = 2 * h - 1 - j; turn = w / 2; } return (size_t)j * w + ((i + turn) % w + w) % w; }

    // the 4 x 4 pixels round (i, j), N values each, as four rows; copied together only where they cross the map's edge (cell() divides, and is slow)
    template<int N, class T> static void patch(const T* m, int i, int j, int w, int h, T* edge, const T** row) {
        if (i >= 1 && j >= 1 && i + 2 < w && j + 2 < h) { for (int J = 0; J < 4; J++) row[J] = m + ((size_t)(j + J - 1) * w + i - 1) * N; return; }
        for (int J = 0; J < 4; J++) { row[J] = edge + 4 * N * J; for (int I = 0; I < 4; I++) { size_t at = cell(i + I - 1, j + J - 1, w, h) * N; for (int k = 0; k < N; k++) edge[(4 * J + I) * N + k] = m[at + k]; } } }

    // BIOMES: the 8 biome weights alone, all that a height needs
    template<bool BIOMES = false> void read(const D3* n, Block& b, int c) const {
        b.o = {n[c / 2].x * RADIUS, n[c / 2].y * RADIUS, n[c / 2].z * RADIUS};
        const int w = head->w, h = head->h, lw = head->lw, lh = head->lh; double X[QUAD], Y[QUAD];
        ERO_IVDEP
        for (int v = 0; v < c; v++) { double q = sqrt(n[v].x * n[v].x + n[v].z * n[v].z); X[v] = (angle(n[v].z, n[v].x) + 1) * .5; Y[v] = .5 - angle(n[v].y, q); }
        for (int v = 0; v < c; v++) {
            double x = X[v] * w - .5, y = Y[v] * h - .5; int i = (int)floor(x), j = (int)floor(y); float f = (float)(x - i), g = (float)(y - j), ax[4], dx[4], ay[4], dy[4], q = 0, hx = 0, hy = 0; weights(f, ax, dx); weights(g, ay, dy);
            Px e1[16]; const Px* R[4]; patch<1>(P, i, j, w, h, e1, R);
            for (int J = 0; J < 4; J++) { float s = 0, d = 0; for (int I = 0; I < 4; I++) { float z = R[J][I].h; s += ax[I] * z; d += dx[I] * z; } q += ay[J] * s; hx += ay[J] * d; hy += dy[J] * s; }
            float co = 0, cl = 0; for (int k = 0; k < 4; k++) { const Px& t = R[1 + (k >> 1)][1 + (k & 1)]; float a = (k & 1 ? f : 1 - f) * (k >> 1 ? g : 1 - g), s = t.coast * (1.f / 127); co += a * s * fabsf(s) * 2.5f; cl += a * t.wall * 2; }
            float up = std::max(.002f, (float)sqrt(n[v].x * n[v].x + n[v].z * n[v].z)), px = (float)(PI * RADIUS / h); V3 e{(float)-n[v].z / up, 0, (float)n[v].x / up}, u{(float)n[v].x, (float)n[v].y, (float)n[v].z}, N = cross(e, u) * -1.f; if (N.y < 0) N = N * -1.f;
            b.x[v] = (float)(n[v].x * RADIUS - b.o.x); b.y[v] = (float)(n[v].y * RADIUS - b.o.y); b.z[v] = (float)(n[v].z * RADIUS - b.o.z); b.nx[v] = u.x; b.ny[v] = u.y; b.nz[v] = u.z; b.coast[v] = co; b.wall[v] = cl;
            V3 G = e * (head->step * hx / (px * up)) - N * (head->step * hy / px); b.bh[v] = head->low + head->step * q; b.bx[v] = G.x; b.by[v] = G.y; b.bz[v] = G.z;
            x = X[v] * lw - .5; y = Y[v] * lh - .5; i = (int)floor(x); j = (int)floor(y); weights((float)(x - i), ax, dx); weights((float)(y - j), ay, dy); uint8_t e2[16 * LAYERS]; const uint8_t* Q[4]; patch<LAYERS>(L, i, j, lw, lh, e2, Q);
            if (BIOMES) { F8 t{}; for (int J = 0; J < 4; J++) { F8 r{}; for (int I = 0; I < 4; I++) { U8 s; __builtin_memcpy(&s, Q[J] + LAYERS * I, 8); r += __builtin_convertvector(s, F8) * ax[I]; } t += r * (ay[J] * (1.f / 255)); } for (int k = 0; k < 8; k++) b.w[k][v] = t[k]; }
            else { F16 t{}; for (int J = 0; J < 4; J++) { F16 r{}; for (int I = 0; I < 4; I++) { U16 s; __builtin_memcpy(&s, Q[J] + LAYERS * I, 16); r += __builtin_convertvector(s, F16) * ax[I]; } t += r * (ay[J] * (1.f / 255)); } for (int k = 0; k < LAYERS; k++) b.w[k][v] = t[k]; } }
        if (BIOMES) return;
        ERO_IVDEP
        for (int v = 0; v < c; v++) { b.w[SNOWLINE][v] *= 4080; b.w[TREELINE][v] *= 4080; b.w[WARM][v] = b.w[WARM][v] * 85 - 45; }
    }

    // Sea ice. T: C, the yearly mean over the water with its currents (WARM layer, ../seaIce.py), with eddies: no seasons, so the edge of the ice stands still. share of the sea under ice, 0 at +1 C, whole from -6;
    // size 0..1: broken small at the edge, great plates inside; fast: whole ice grown to the coast
    static float seaTemperature(const Block& b, int v) { At p{b.x[v], b.y[v], b.z[v], b.o}; return b.w[WARM][v] + 5.f * (vn(p, 90000, 801) - .5f) + 4.f * (vn(p, 24000, 802) - .5f) + 2.f * (vn(p, 7000, 803) - .5f); }
    static void ice(const Block& b, int v, float* o) {
        if (b.coast[v] > .3f || b.w[WARM][v] > 7) { o[0] = o[1] = o[2] = 0; return; }
        float t = seaTemperature(b, v), n = vn(At{b.x[v], b.y[v], b.z[v], b.o}, 5000, 804), fast = smooth(-1, -4, t) * smooth(-2.3f, -.9f, b.coast[v] + 2.4f * (n - .5f)); o[0] = std::max(smooth(1, -6, t), fast); o[1] = smooth(0, -9, t); o[2] = fast; }
    // Walls up to 160 m may be sheer, as Ireland's or Normandy's are (56 m from foot to edge). Higher ones lean back: this many metres more, 60 degrees or so at 300 m; or no rock would hold
    static float lean(float wall) { return wall > 160 ? wall - 160 : 0; }
    // Ice (biome 6) breaks off sheer: its front rises within a few metres (ramp from share .1 to .4, the shelves carry under half at the water), rock's within 56 m
    // the finished height in metres over the sea, and its slope
    template<bool SLOPE = true> void height(const D3* n, Block& b, int c) const {
        read<!SLOPE>(n, b, c); bool any = false; float most[8] = {0}, *Q = b.q;
        for (int v = 0; v < c; v++) { b.sh[v] = b.sx[v] = b.sy[v] = b.sz[v] = 0; Q[v] = 0; b.mask[v] = smooth(.25f, 2.f, b.coast[v]) * smooth(3, 30, b.bh[v]); for (int k = 0; k < 8; k++) { float w = b.w[k][v]; w = w > .02f ? w : 0; Q[v] += w; } }
        for (int k = 0; k < 8; k++) for (int v = 0; v < c; v++) if (b.mask[v] > 0 && b.w[k][v] > most[k]) most[k] = b.w[k][v];
        float t[QUAD];
        for (int k = 0; k < 8; k++) if (most[k] > .02f) {
            for (int v = 0; v < c; v++) t[v] = b.w[k][v] > .02f ? b.w[k][v] * b.mask[v] / Q[v] : 0;
            switch (k) { case 0: recipe<Grasslands, SLOPE>(b, t, c); break; case 1: recipe<Highlands, SLOPE>(b, t, c); break; case 2: recipe<Mountains, SLOPE>(b, t, c); break; case 3: recipe<Deserts, SLOPE>(b, t, c); break;
                case 4: recipe<Badlands, SLOPE>(b, t, c); break; case 5: recipe<Tundra, SLOPE>(b, t, c); break; case 6: recipe<IceCaps, SLOPE>(b, t, c); break; case 7: recipe<Shores, SLOPE>(b, t, c); break; } }
        for (int v = 0; v < c; v++) { t[v] = b.coast[v] <= 0 ? smooth(-300, -1500, b.bh[v]) : 0; any |= t[v] > 0; }
        if (any) recipe<Seabed, SLOPE>(b, t, c);
        const Pick cliffs(c, [&](int v) { return b.wall[v] >= 5; }); float in[QUAD], high[QUAD]; for (int v = 0; v < c; v++) { in[v] = 1e6f; high[v] = 1; }
        if (cliffs.n) { alignas(32) float x[QUAD], y[QUAD], z[QUAD], f[QUAD], g[QUAD], r[QUAD]; const D3 o = b.o; for (int i = 0; i < cliffs.m; i++) { int v = cliffs.at[i]; x[i] = b.x[v]; y[i] = b.y[v]; z[i] = b.z[v]; r[i] = 1 + lean(b.wall[v]) / 150; }
            ERO_IVDEP
            for (int i = 0; i < cliffs.m; i++) { At p{x[i], y[i], z[i], o}; f[i] = 75 * noise(p, 900, 901).h + r[i] * (30 * noise(p, 240, 902).h + 9 * noise(p, 70, 903).h); g[i] = 1 + .16f * noise(p, 700, 904).h; }
            for (int i = 0; i < cliffs.n; i++) { int v = cliffs.at[i]; in[v] = b.coast[v] * 1000 + f[i]; high[v] = g[i]; } }
        ERO_IVDEP
        for (int v = 0; v < c; v++) {
            float h = b.bh[v], co = b.coast[v], cl = b.wall[v], low = co > 0 ? 2 + 60 * co : 60 * co, foot = h + smooth(5, 40, cl) * (std::min(h, low) - h), s = len(V3{b.bx[v] + b.sx[v], b.by[v] + b.sy[v], b.bz[v] + b.sz[v]});
            float land = h + b.sh[v], wide = 56 - 48 * smooth(.1f, .4f, b.w[6][v]) + lean(cl), k = smooth(6, 6 + wide, in[v]), cliff = std::max(foot + (land - foot) * k, cl * high[v] * k), wall = 4 * k * (1 - k) * (cl - 4) * 1.4f / wide;
            bool sea = co <= 0, edge = cl >= 5; b.h[v] = sea ? foot + b.sh[v] : edge ? cliff : land; b.slope[v] = !sea && edge ? std::max(s, wall) : s; }
        const Head s = *head; const float X = (float)(b.o.x - s.x), Y = (float)(b.o.y - s.y), Z = (float)(b.o.z - s.z);
        ERO_IVDEP
        for (int v = 0; v < c; v++) { float x = b.x[v] + X, y = b.y[v] + Y, z = b.z[v] + Z; b.away[v] = sqrtf(x * x + y * y + z * z); float k = smooth(s.end, s.flat, b.away[v]); b.h[v] += (s.level - b.h[v]) * k; b.slope[v] *= 1 - k; }
    }

    // Slope of the finished ground as the game's finest mesh has it, from three heights 38 m round each picked point (two and the middle one: 17 % faster, but further from the mesh, .97 against .99). Not b.slope: the recipes' own gradient leaves out how a gully bends (correlation with the true slope .88, half of all
    // points more than .02 off), and the exact one needs second derivatives in every octave: dearer than two more heights. The same on every mesh level, so that woods do not change as one comes closer
    void steepness(const D3* n, Block& b, const Pick& k) const {
        if (!k.n) return; static const float X[3] = {0, .8660254f, -.8660254f}, Y[3] = {1, -.5f, -.5f}; const double a = 38 / RADIUS; float gx[QUAD] = {0}, gy[QUAD] = {0}; Block s; D3 m[QUAD];
        for (int j = 0; j < 3; j++) {
            for (int i = 0; i < k.m; i++) { const D3& p = n[k.at[i]]; double q = std::max(1e-9, sqrt(p.x * p.x + p.z * p.z)), ex = -p.z / q, ez = p.x / q, x = a * X[j], y = a * Y[j];      // east and north
                D3 t = {p.x + ex * x - p.y * p.x / q * y, p.y + q * y, p.z + ez * x - p.y * p.z / q * y}; double l = 1 / sqrt(t.x * t.x + t.y * t.y + t.z * t.z); m[i] = {t.x * l, t.y * l, t.z * l}; }
            height<false>(m, s, k.m); for (int i = 0; i < k.m; i++) { gx[i] += X[j] * s.h[i]; gy[i] += Y[j] * s.h[i]; } }
        for (int i = 0; i < k.n; i++) { float x = gx[i] / (1.5f * 38), y = gy[i] / (1.5f * 38); b.steep[k.at[i]] = sqrtf(x * x + y * y); }
    }
    // where Parallax paints rock instead of grass (Terrain.cfg: _SteepPower 8, _SteepContrast 4.5, _SteepMidpoint .731): 1 up to 14 degrees, 0 from 21. No woods on it (the viewer: .62 to .85, 32 to 40 degrees)
    static float soil(float slope) { float c = 1 / (1 + slope * slope); c *= c; c *= c; return clamp01((c - .731f) * 4.5f + .731f); }
    // colour of the ground (sRGB 0..1) and what grows there. far = 1: seen from so far that the woods are paint on the ground (2: the map from orbit, woods as dark as the canopy looks from the last terrain below it); 0: trees and canopy stand on it
    // Each noise is worked out only where it can change the result: its Pick says where. Below -60 m the sea floor is one colour
    void look(const D3* n, Block& b, int c, float far, float* rgba, float* plant) const {
        typedef float A[QUAD]; const float *H = b.h, *S = b.slope; auto W = [&](int k, int v) { return b.w[k][v]; };
        alignas(32) A n1_, n2_, n9_, dr_, zn_, t_, wn_, room_, dn_, sav_, con_, rock_, a1, a2, a3;
        { const Pick land(c, [&](int v) { return H[v] > -60; }); layer<3>(b, c, land, 1900, 31, n1_); layer<3>(b, c, land, 260, 37, n2_); layer<3>(b, c, Pick(c, [&](int v) { return H[v] >= 0 && W(GRASS, v) + W(DESERT, v) + W(SHORE, v) > 0; }), 900, 47, n9_); }
        // how dry, 0 green .. 1 bare sand
        layer<3>(b, c, Pick(c, [&](int v) { return H[v] > -60 && .15f * (1 - smooth(.02f, .95f, W(MOIST, v) - .175f)) > W(DRY, v); }), 21000, 121, a1);
        ERO_IVDEP
        for (int v = 0; v < c; v++) dr_[v] = std::max(b.w[DRY][v], .15f * (1 - smooth(.02f, .95f, b.w[MOIST][v] + .35f * (a1[v] - .5f))));
        { const Pick k(c, [&](int v) { return H[v] > -60 && dr_[v] > .02f && dr_[v] < .98f; }); layer<4>(b, c, k, 2600, 101, a1); layer<2>(b, c, k, 310, 103, a2); }
        ERO_IVDEP
        for (int v = 0; v < c; v++) { float d = dr_[v], q = clamp01(d + 4 * d * (1 - d) * (.55f * (a1[v] - .5f) + .30f * (a2[v] - .5f))); dr_[v] = d <= .02f || d >= .98f ? d : q;
            // height as plants feel it: 1750 where trees end, 2900 where snow stays
            float z = H[v], l = std::max(b.w[SNOWLINE][v], 2.f), tl = std::min(std::max(b.w[TREELINE][v], 1.f), l - 1); zn_[v] = z < tl ? z * 1750 / tl : z < l ? 1750 + (z - tl) * 1150 / (l - tl) : 2900 + z - l;
            room_[v] = smooth(2700, 4800, b.away[v]) * (z < 5 || b.w[ICE][v] > .4f || zn_[v] > 2330 ? 0.f : 1.f); }
        // woods: first the wide noises, then the rest where they leave room for a tree
        { const Pick k(c, [&](int v) { return room_[v] > 0; }); layer<2>(b, c, k, 15000, 9, a1); layer<3>(b, c, k, 4200, 11, a2); }
        ERO_IVDEP
        for (int v = 0; v < c; v++) { auto W = [&](int k) { return b.w[k][v]; }; const float mo = W(MOIST), dr = dr_[v];
            wn_[v] = .5f + .95f * (.40f * (a1[v] - .5f) + .42f * (a2[v] - .5f) + .05f * smooth(.12f, .35f, S[v]));
            float t = .500f * W(GRASS) + .462f * W(HIGH) + .44f * W(MOUNT) + .58f * W(SHORE) + .54f * (W(DESERT) + W(BAD)); t -= .05f * (W(WET) - .5f); t += .45f * smooth(.10f, .50f, dr); t += .16f * (1 - smooth(.05f, .75f, mo)) - .030f * (1 - W(GRASS) - W(SHORE)) * smooth(.75f, 1.f, mo); t_[v] = t + FEWER; sav_[v] = smooth(.08f, .2f, dr) * smooth(.62f, .45f, dr) * (room_[v] > 0 ? 1.f : 0.f); }
        layer<3>(b, c, Pick(c, [&](int v) { return room_[v] > 0 && wn_[v] + .95f * GLADE * .5f > t_[v]; }), 620, 17, a1);
        ERO_IVDEP
        for (int v = 0; v < c; v++) dn_[v] = room_[v] > 0 ? smooth(t_[v], t_[v] + SOFT, wn_[v] + .95f * GLADE * (a1[v] - .5f)) : 0.f;
        // the slope is dear (steepness): only where something would grow. Palms: warm, near the water
        const Pick grow(c, [&](int v) { return room_[v] > 0 && (dn_[v] > 0 || sav_[v] > 0 || (plant && W(WARM, v) > 14 && H[v] < 30 && b.coast[v] < 2)); });
        layer<3>(b, c, Pick(c, [&](int v) { return room_[v] > 0 && zn_[v] > 1130; }), 2500, 23, a2);
        for (int v = 0; v < c; v++) b.steep[v] = S[v];
        steepness(n, b, grow); bool woods = false, trees = false;
        ERO_IVDEP
        for (int v = 0; v < c; v++) { auto W = [&](int k) { return b.w[k][v]; }; const float warm = W(WARM), zn = zn_[v], n1 = n1_[v], n2 = n2_[v]; float line = 1750 + 1000 * (a2[v] - .5f);
            room_[v] *= soil(b.steep[v]) * (1 - smooth(line - 120, line + 80, zn)); dn_[v] *= room_[v]; sav_[v] *= room_[v];
            con_[v] = clamp01(.12f * W(GRASS) + .65f * W(HIGH) + .95f * W(MOUNT) + .05f * W(SHORE) + smooth(500, 1300, zn) * .7f + .75f * clamp01((16 - warm) / 8));
            float rs = mix(.62f, .50f, clamp01(W(MOUNT))); rock_[v] = H[v] < -60 ? 0.f : smooth(rs, rs + .24f, S[v] + .35f * (n2 - .5f) + .55f * smooth(1900, 3000, zn + 700 * (n2 - .5f) + 500 * (n1 - .5f))); }
        for (int v = 0; v < c; v++) { trees |= dn_[v] > 0; woods |= dn_[v] > 0 || sav_[v] > 0; }
        alignas(32) A heath, patch, moss, green, stone, crag, weed, h1_, h2_, LR, LG, LB, bare_, snow_, beach_, TR, TG, TB;
        layer<4>(b, c, Pick(c, [&](int v) { return H[v] >= 0 && W(HIGH, v) > 0; }), 700, 53, heath); layer<2>(b, c, Pick(c, [&](int v) { return H[v] >= 0 && W(TUNDRA, v) > 0; }), 420, 127, moss);
        layer<4>(b, c, Pick(c, [&](int v) { return H[v] >= 0 && (W(GRASS, v) + W(DESERT, v) > 0) + (W(SHORE, v) > 0) + (W(HIGH, v) > 0) + (W(MOUNT, v) > 0) + (W(TUNDRA, v) > 0) + (W(ICE, v) > 0) > 1; }), 1500, 107, patch);
        layer<2>(b, c, Pick(c, [&](int) { return woods; }), 500, 67, green);
        { const Pick k(c, [&](int v) { return H[v] >= 0 && rock_[v] > 0; }); layer<2>(b, c, k, 140, 71, stone); layer<4>(b, c, k, 900, 73, crag); } layer<2>(b, c, Pick(c, [&](int v) { return H[v] < -1 && H[v] > -60; }), 380, 99, weed);
        if (plant) { layer<0>(b, c, Pick(c, [&](int v) { return room_[v] > 0 && (dn_[v] > 0 || sav_[v] > 0 || (W(WARM, v) > 14 && H[v] < 30 && b.coast[v] < 2)); }), 95, 501, h1_); layer<0>(b, c, Pick(c, [&](int) { return trees; }), 170, 502, h2_); }
        ERO_IVDEP
        for (int v = 0; v < c; v++) { auto W = [&](int k) { return b.w[k][v]; }; const float z = H[v], slope = S[v], co = b.coast[v], n1 = n1_[v], n2 = n2_[v], n9 = n9_[v], dr = dr_[v], zn = zn_[v], con = con_[v], rock = rock_[v], dn = dn_[v], cv = std::max(dn, .035f * sav_[v]);
            // ground: meadow, moor, alpine turf, desert, badlands, tundra, ice
            // greens lie between stock's grass (red .81 and blue .60 of green in the mesh, measured in game) and the viewer's, which look poisonous under the game's light (.66, .38)
            V3 mead = lerp(rgb(.068f,.125f,.038f), rgb(.146f,.215f,.073f), clamp01(.5f + 2.0f * (n1 - .5f) + 1.1f * (n2 - .5f))); mead = lerp(mead, rgb(.200f, .235f, .085f), .35f * smooth(.55f, .75f, n9)); mead = lerp(mead, rgb(.060f,.130f,.040f), .55f * clamp01(W(WET) - .35f));
            V3 moor = lerp(rgb(.085f,.130f,.046f), rgb(.150f, .175f, .070f), clamp01(.5f + 2 * (n1 - .5f) + n2 - .5f)); moor = lerp(moor, rgb(.40f, .15f, .34f), .07f * smooth(.50f, .75f, heath[v]));        // heather: a hint, for the same reason
            V3 alp = lerp(rgb(.105f, .175f, .042f), rgb(.215f, .215f, .088f), n2); alp = lerp(alp, rgb(.30f, .27f, .21f), smooth(1900, 2700, zn + 500 * (n2 - .5f)));
            V3 dune = lerp(rgb(.58f, .36f, .155f), rgb(.72f, .48f, .225f), clamp01(.5f + 1.6f * (n1 - .5f) + n2 - .5f)), red = lerp(rgb(.50f, .17f, .07f), rgb(.72f, .36f, .17f), .5f + .5f * wave(z * .09f + n1 * 3));
            float pa = 2.6f * (patch[v] - .5f) + 1.6f * (n2 - .5f), qG = (W(GRASS) + W(DESERT)) * ex(-3 * pa + 1.2f * (W(WET) - .4f)), qS = W(SHORE) * ex(-1.5f * pa), qH = W(HIGH) * ex(3 * pa + clamp01(slope * 2) - .3f), qM = W(MOUNT) * ex(clamp01((zn - 900) / 900) * 2 - 1 + 2 * (n2 - .5f)), qT = 1.2f * W(TUNDRA), qC = W(ICE), all = qG + qH + qM + qS + qT + qC + 1e-4f;
            V3 tun = lerp(rgb(.150f, .155f, .050f), rgb(.330f, .150f, .045f), clamp01(.45f + 1.8f * (n1 - .5f) + 1.4f * (n2 - .5f))); tun = lerp(tun, rgb(.36f, .35f, .27f), .55f * smooth(.52f, .68f, moss[v]));
            V3 k = (mead * (qG + .85f * qS) + moor * qH + alp * qM + rgb(.55f, .50f, .24f) * (.15f * qS) + tun * qT + rgb(.80f, .85f, .92f) * qC) * (1 / all); k = lerp(k, red, clamp01(W(BAD)));
            V3 straw = lerp(rgb(.31f, .33f, .075f), rgb(.56f, .44f, .150f), clamp01(.5f + 1.4f * (n2 - .5f) + 1.2f * (dr - .4f))); k = lerp(k, straw, smooth(.04f, .32f, dr) * (1 - clamp01(W(BAD)))); float bare = smooth(.54f, .76f, dr + .30f * (n2 - .5f)); k = lerp(k, dune, bare * (1 - clamp01(W(BAD))));
// no flowers here: ../view.py breaks its drifts up into specks of a metre, a mesh of 38 m shows them as yellow and grey blots. Parallax's daisies and roses are the flowers
            V3 leaf = lerp(rgb(.053f,.115f,.032f), rgb(.111f,.195f,.053f), green[v]), needle = lerp(rgb(.020f, .075f, .026f), rgb(.040f, .110f, .032f), n2), wood = lerp(leaf, needle, con);
            // what this wood's leaves are times their kind's colour (config.py: LEAF): dull olive, and other in every land and a little in every grove. Near trees (KerbinTrees.cs), canopy and this paint all take it, at TREE_TINT of its strength
            const float land = W(GRASS) + W(HIGH) + W(MOUNT) + W(SHORE) + W(DESERT) + W(BAD) + W(TUNDRA) + W(ICE) + 1e-4f;
            V3 t = (V3{1, 1, 1} * (W(GRASS) + W(ICE)) + V3{1.10f, .91f, .93f} * W(HIGH) + V3{.84f, .87f, 1.03f} * W(MOUNT) + V3{1.14f, 1.08f, .92f} * W(SHORE) + V3{1.20f, 1.02f, .95f} * (W(DESERT) + W(BAD)) + V3{1.06f, .90f, 1.00f} * W(TUNDRA)) * (1 / land);
            t = lerp(t, V3{1.32f, 1.10f, .88f}, smooth(.04f, .32f, dr));                                       // dry: towards straw olive
            t = lerp(t, V3{.84f, .87f, 1.10f}, smooth(13.f, 4.f, W(WARM)));                                    // cold: dark and blue-grey
            t = lerp(t, V3{.80f, .96f, .92f}, smooth(17.f, 25.f, W(WARM)) * smooth(.5f, .85f, W(MOIST)));       // hot and wet: deep green
            t = lerp(t, V3{.98f, .90f, 1.08f}, smooth(1000, 1700, zn));                                        // towards the tree line: greyer
            const float grove = std::max(-1.f, std::min(1.f, 3 * (green[v] - .5f))), hue = std::max(-1.f, std::min(1.f, 3 * (n2 - .5f)));
            t = V3{t.x * (1 + .16f * hue), t.y, t.z * (1 - .06f * hue)} * (1 + .17f * grove);
            t = V3{t.x * .84f, t.y * .74f, t.z * .86f}; TR[v] = t.x; TG[v] = t.y; TB[v] = t.z;                    // the whole: duller and darker
            wood = V3{wood.x * mix(1, t.x, TREE_TINT), wood.y * mix(1, t.y, TREE_TINT), wood.z * mix(1, t.z, TREE_TINT)};
            // rock where it is steep, scree below it, sand at the sea, snow on what is high
            V3 rk = lerp(rgb(.21f, .19f, .17f), rgb(.40f, .37f, .33f), clamp01(.5f + 1.1f * (stone[v] - .5f) + 1.1f * (crag[v] - .5f) + .10f * wave(z * .035f + 14 * n1 + 5 * n2))); rk = lerp(rk, rgb(.60f, .33f, .16f), clamp01(smooth(.3f, .7f, dr) + W(BAD))); rk = lerp(rk, rgb(.66f, .63f, .55f), z < 260 ? .75f * clamp01(W(SHORE) * 1.5f) : 0.f);
            rk = lerp(rk, rgb(.70f, .67f, .585f), clamp01(W(CHALK)) * smooth(2.45f, 1.4f, co) * smooth(700, 450, z)); k = lerp(k, rk, rock);
            float sf = (zn + 6 - 2900 - 500 * (n1 - .5f)) / 900 + .55f * (n2 - .5f), snow = smooth(-.10f, .12f, sf) * (1 - smooth(.95f, 1.35f, slope - .25f * clamp01(sf))); snow = std::max(snow, smooth(.35f, .65f, W(ICE) + .3f * (n2 - .5f)) * (1 - smooth(1.6f, 2.4f, slope))); k = lerp(k, rgb(.86f, .89f, .95f), snow);
            float beach = (1 - smooth(3.2f + 3 * (n2 - .5f), 7.5f + 5 * (n2 - .5f), z)) * (1 - smooth(.3f, .5f, slope)) * smooth(2.4f, 1.4f, co) * (1 - clamp01(2 * W(ICE))) * (1 - .93f * clamp01(W(BANK))); V3 sand = lerp(rgb(.80f, .67f, .42f), rgb(.90f, .80f, .57f), n2) * (.62f + .38f * smooth(.1f, 1.0f, z)); sand = sand * .72f; k = lerp(k, sand, beach);
            // Scatterer's water is clear for a hundred metres, so the bed itself has to turn from wet sand to blue-green
            V3 bed = lerp(rgb(.20f, .20f, .145f), rgb(.04f, .13f, .125f), smooth(-.3f, -6, z)); bed = lerp(bed, rgb(.035f, .06f, .035f), .6f * smooth(.5f, .62f, weed[v]) * smooth(-1, -5, z)); k = z < 0 ? lerp(bed, rgb(.015f, .035f, .05f), smooth(-8, -60, z)) : k;
            k = lerp(k, far > 1 ? wood * .40f : far > 0 ? wood * .86f : wood * .55f, far > 0 ? cv : .45f * cv);      // near: the floor of the wood, dark under the trees
            rgba[4 * v] = tone(k.x); rgba[4 * v + 1] = tone(k.y); rgba[4 * v + 2] = tone(k.z); rgba[4 * v + 3] = 1; LR[v] = wood.x; LG[v] = wood.y; LB[v] = wood.z; bare_[v] = bare; snow_[v] = snow; beach_[v] = beach; }
        if (plant) ERO_IVDEP for (int v = 0; v < c; v++) { const float z = H[v], co = b.coast[v], warm = b.w[WARM][v], dn = dn_[v], con = con_[v], savanna = sav_[v], room = room_[v], bare = bare_[v], rock = rock_[v], snow = snow_[v], beach = beach_[v]; const V3 wood{LR[v], LG[v], LB[v]}; float* o = plant + PLANTS * v; auto even = [](float x) { return clamp01(.5f + (x - .5f) * 1.9f); }; float h1 = even(h1_[v]), h2 = even(h2_[v]), dry = room * (z < 0 ? 0.f : 1.f);
                float stand = dn > 0 ? dn * 1.12f - h1 : -.5f; o[OAK] = .5f + std::min(stand, h2 - con); o[PINE] = .5f + std::min(stand, con - h2);
                o[BAOBAB] = .5f + std::min(savanna - .5f, std::min((warm - 14) * .1f, .55f - h1)); o[PALM] = .5f + std::min(std::min((warm - 19) * .1f, .42f - h1), std::min(std::min(z - 2.2f, 16 - z) * .1f, std::min((1.3f - co) * .5f, dry - .5f)));
                o[GREEN] = .5f + std::min(std::min(.55f - bare, .45f - rock), std::min(.4f - snow, .45f - beach)); o[COVER] = smooth(.12f, .45f, dn); o[LEAFR] = tone(wood.x); o[LEAFG] = tone(wood.y); o[LEAFB] = tone(wood.z); o[CONIFER] = con; o[DENSE] = dn; o[SHADER] = TR[v]; o[SHADEG] = TG[v]; o[SHADEB] = TB[v]; }
        // icebergs drift with the cold currents, far beyond the sea ice, in swarms; not where they would run aground
        if (plant) for (int v = 0; v < c; v++) { float g = 0; if (H[v] < -120 && b.w[WARM][v] < 8) g = .5f + std::min((5 - seaTemperature(b, v)) * .2f, 1.6f * (vn(At{b.x[v], b.y[v], b.z[v], b.o}, 30000, 805) - .55f)); plant[PLANTS * v + BERG] = g; }
    }
};
// Which trees stand between the points of a coarser quad: dir = its 15 x 15 directions; woods = side x side x {oak, pine} less .5 (over 0: they stand), side = 14 * step + 1, at the very points where the finest quads have theirs.
// So a distant canopy shows the same woods as the trees near by. share: density and share of needle trees instead, for quads whose points lie further apart than that mask's patches
static void woods(const Map& map, const double* dir, int step, float* woods, bool share = false) {
    const D3* d = (const D3*)dir; const int side = 14 * step + 1; Block b; D3 n[QUAD]; float rgba[4 * QUAD], plant[PLANTS * QUAD]; int at[QUAD], c = 0;
    auto run = [&] { if (!c) return; map.height(n, b, c); map.look(n, b, c, 0, rgba, plant); for (int i = 0; i < c; i++) { woods[2 * at[i]] = share ? plant[PLANTS * i + DENSE] * 1.12f : plant[PLANTS * i + OAK] - .5f; woods[2 * at[i] + 1] = share ? plant[PLANTS * i + CONIFER] : plant[PLANTS * i + PINE] - .5f; } c = 0; };
    for (int J = 0; J < side; J += 16) for (int I = 0; I < side; I += 16) { for (int y = J; y < std::min(J + 16, side); y++) for (int x = I; x < std::min(I + 16, side); x++) {
        int i = std::min(x / step, 13), j = std::min(y / step, 13); double f = (double)(x - i * step) / step, g = (double)(y - j * step) / step, a[4] = {(1 - f) * (1 - g), f * (1 - g), (1 - f) * g, f * g}; const D3 *q = d + 15 * j + i, *p[4] = {q, q + 1, q + 15, q + 16}; D3 s = {0, 0, 0};
        for (int k = 0; k < 4; k++) { s.x += a[k] * p[k]->x; s.y += a[k] * p[k]->y; s.z += a[k] * p[k]->z; } double l = 1 / sqrt(s.x * s.x + s.y * s.y + s.z * s.z); n[c] = {s.x * l, s.y * l, s.z * l}; at[c++] = y * side + x; } run(); }
}
// share, size, fast (Map::ice) at each point; false: no ice at all
static bool seaIce(const Map& map, const double* dir, int count, float* out) {
    bool any = false; Block b; for (int o = 0; o < count; o += QUAD) { int c = std::min((int)QUAD, count - o); map.read((const D3*)(dir + 3 * (size_t)o), b, c); for (int v = 0; v < c; v++) { map.ice(b, v, out + 3 * (size_t)(o + v)); any |= out[3 * (size_t)(o + v)] > 0; } } return any; }
// dir = count unit vectors (3 doubles each, y = north); height += metres over the sea; rgba (4 floats each) and plant (PLANTS floats each) may be null
static void ground(const Map& map, const double* dir, int count, float far, double* height, float* rgba, float* plant) {
    Block b; for (int o = 0; o < count; o += QUAD) { int c = std::min((int)QUAD, count - o); map.height((const D3*)(dir + 3 * (size_t)o), b, c); for (int v = 0; v < c; v++) height[o + v] += b.h[v]; if (rgba) map.look((const D3*)(dir + 3 * (size_t)o), b, c, far, rgba + 4 * (size_t)o, plant ? plant + PLANTS * (size_t)o : nullptr); }
}
}
