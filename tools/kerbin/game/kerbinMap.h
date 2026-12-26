// Kerbin's ground as the game builds it: the 576 m map, the biome recipes of ../../erosion/biomes.h, the colours and the woods, at any point of the sphere. Used by the game's DLL
// and by kerbinTool, so both give the same ground. Heights follow ../ground.cpp, colours and woods ../view.py: change a rule there first, look at it, then bring it here.
// File ground.bin (export.py): Head, then w*h x {uint16 height, int8 coast, uint8 wall}, then lw*lh x 16 bytes (LAYERS). Row 0 = north, column 0 = longitude -180.
#pragma once
#include "../../erosion/biomes.h"
namespace kerbin {
using namespace ero;
static const double RADIUS = 1.5e6, PI = 3.14159265358979323846;
enum { QUAD = 256, PLANTS = 12 };
enum Layer { GRASS, HIGH, MOUNT, DESERT, BAD, TUNDRA, ICE, SHORE, DRY, SNOWLINE, TREELINE, MOIST, CHALK, BANK, WET, WARM, LAYERS };
enum Plant { OAK, PINE, PALM, BAOBAB, GREEN, COVER, LEAFR, LEAFG, LEAFB, CONIFER, DENSE, SPARE1 };      // the first five: a scatter may stand where the value is above 0.5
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
ERO_FN float vn(D3 p, float L, uint32_t s) { return clamp01(.5f + VN * noise(p, L * VL, s).h); }
template<int O> ERO_FN float fbm(D3 p, float L, uint32_t s) { float r = 0, a = .5f, n = 0; ERO_UNROLL for (int k = 0; k < O; k++) { r += a * vn(p, L, s + k); n += a; a *= .5f; L *= .5f; } return r / n; }
ERO_FN V3 rgb(float r, float g, float b) { return {r, g, b}; }
ERO_FN V3 lerp(V3 a, V3 b, float t) { return a + (b - a) * t; }
ERO_FN float tone(float x) { x = clamp01(x); float s = sqrtf(x), q = sqrtf(s); return x < .0031308f ? 12.92f * x : clamp01(.662002687f * s + .684122060f * q - .323583601f * sqrtf(q) - .0225411470f * x); }      // linear -> sRGB, within 0.003

struct Block {                                       // one structure of arrays, so that every step runs over all vertices at once
    D3 p[QUAD]; V3 n[QUAD]; H4 base[QUAD], sum[QUAD]; float coast[QUAD], wall[QUAD], q[QUAD], mask[QUAD], away[QUAD], h[QUAD], slope[QUAD], steep[QUAD], w[LAYERS][QUAD]; };

template<Biome B> static void __attribute__((noinline)) recipe(Block& b, const float* w, int c) {
    ERO_IVDEP
    for (int v = 0; v < c; v++) { H4 r = biome(B, b.p[v], b.n[v], b.base[v]); b.sum[v].h += w[v] * (r.h - b.base[v].h); b.sum[v].g = b.sum[v].g + (r.g - b.base[v].g) * w[v]; }
}

struct Map {
    const Head* head; const Px* P; const uint8_t* L;
    bool open(const void* file, uint64_t size) { head = (const Head*)file; P = (const Px*)(head + 1); L = (const uint8_t*)(P + (size_t)head->w * head->h);
        return size > sizeof(Head) && head->magic[0] == 'K' && head->magic[7] == '1' && head->w > 0 && size == sizeof(Head) + (uint64_t)head->w * head->h * 4 + (uint64_t)head->lw * head->lh * LAYERS; }
    static void weights(float t, float* a, float* d) { float s = 1 - t; a[0] = s * s * s / 6; a[1] = (3 * t * t * t - 6 * t * t + 4) / 6; a[2] = (3 * s * s * s - 6 * s * s + 4) / 6; a[3] = t * t * t / 6;
        d[0] = -s * s / 2; d[1] = (3 * t * t - 4 * t) / 2; d[2] = (-3 * s * s + 4 * s) / 2; d[3] = t * t / 2; }
    static size_t cell(int i, int j, int w, int h) { int turn = 0; if (j < 0) { j = -1 - j; turn = w / 2; } if (j >= h) { j = 2 * h - 1 - j; turn = w / 2; } return (size_t)j * w + ((i + turn) % w + w) % w; }

    void read(const D3* n, Block& b, int c) const {
        const int w = head->w, h = head->h, lw = head->lw, lh = head->lh; double X[QUAD], Y[QUAD];
        ERO_IVDEP
        for (int v = 0; v < c; v++) { double q = sqrt(n[v].x * n[v].x + n[v].z * n[v].z); X[v] = (angle(n[v].z, n[v].x) + 1) * .5; Y[v] = .5 - angle(n[v].y, q); }
        for (int v = 0; v < c; v++) {
            double x = X[v] * w - .5, y = Y[v] * h - .5; int i = (int)floor(x), j = (int)floor(y); float f = (float)(x - i), g = (float)(y - j), ax[4], dx[4], ay[4], dy[4], q = 0, hx = 0, hy = 0; weights(f, ax, dx); weights(g, ay, dy);
            for (int J = 0; J < 4; J++) { float s = 0, d = 0; for (int I = 0; I < 4; I++) { float z = P[cell(i + I - 1, j + J - 1, w, h)].h; s += ax[I] * z; d += dx[I] * z; } q += ay[J] * s; hx += ay[J] * d; hy += dy[J] * s; }
            float co = 0, cl = 0; for (int k = 0; k < 4; k++) { const Px& t = P[cell(i + (k & 1), j + (k >> 1), w, h)]; float a = (k & 1 ? f : 1 - f) * (k >> 1 ? g : 1 - g), s = t.coast * (1.f / 127); co += a * s * fabsf(s) * 2.5f; cl += a * t.wall * 2; }
            float up = std::max(.002f, (float)sqrt(n[v].x * n[v].x + n[v].z * n[v].z)), px = (float)(PI * RADIUS / h); V3 e{(float)-n[v].z / up, 0, (float)n[v].x / up}, u{(float)n[v].x, (float)n[v].y, (float)n[v].z}, N = cross(e, u) * -1.f; if (N.y < 0) N = N * -1.f;
            b.p[v] = {n[v].x * RADIUS, n[v].y * RADIUS, n[v].z * RADIUS}; b.n[v] = u; b.base[v].h = head->low + head->step * q; b.base[v].g = e * (head->step * hx / (px * up)) - N * (head->step * hy / px); b.coast[v] = co; b.wall[v] = cl;
            x = X[v] * lw - .5; y = Y[v] * lh - .5; i = (int)floor(x); j = (int)floor(y); weights((float)(x - i), ax, dx); weights((float)(y - j), ay, dy); float t[LAYERS] = {0};
            for (int J = 0; J < 4; J++) for (int I = 0; I < 4; I++) { const uint8_t* s = L + LAYERS * cell(i + I - 1, j + J - 1, lw, lh); float a = ax[I] * ay[J] * (1.f / 255); for (int k = 0; k < LAYERS; k++) t[k] += a * s[k]; }
            for (int k = 0; k < LAYERS; k++) b.w[k][v] = t[k]; }
        ERO_IVDEP
        for (int v = 0; v < c; v++) { b.w[SNOWLINE][v] *= 4080; b.w[TREELINE][v] *= 4080; b.w[WARM][v] = b.w[WARM][v] * 85 - 45; }
    }

    // the finished height in metres over the sea, and its slope
    void height(const D3* n, Block& b, int c) const {
        read(n, b, c); bool any = false; float most[8] = {0}, *Q = b.q;
        for (int v = 0; v < c; v++) { b.sum[v] = {0, {0, 0, 0}}; Q[v] = 0; b.mask[v] = smooth(.25f, 2.f, b.coast[v]) * smooth(3, 30, b.base[v].h); for (int k = 0; k < 8; k++) { float w = b.w[k][v]; w = w > .02f ? w : 0; Q[v] += w; } }
        for (int k = 0; k < 8; k++) for (int v = 0; v < c; v++) if (b.mask[v] > 0 && b.w[k][v] > most[k]) most[k] = b.w[k][v];
        float t[QUAD];
        for (int k = 0; k < 8; k++) if (most[k] > .02f) {
            for (int v = 0; v < c; v++) t[v] = b.w[k][v] > .02f ? b.w[k][v] * b.mask[v] / Q[v] : 0;
            switch (k) { case 0: recipe<Grasslands>(b, t, c); break; case 1: recipe<Highlands>(b, t, c); break; case 2: recipe<Mountains>(b, t, c); break; case 3: recipe<Deserts>(b, t, c); break;
                case 4: recipe<Badlands>(b, t, c); break; case 5: recipe<Tundra>(b, t, c); break; case 6: recipe<IceCaps>(b, t, c); break; case 7: recipe<Shores>(b, t, c); break; } }
        for (int v = 0; v < c; v++) { t[v] = b.coast[v] <= 0 ? smooth(-300, -1500, b.base[v].h) : 0; any |= t[v] > 0; }
        if (any) recipe<Seabed>(b, t, c);
        any = false; for (int v = 0; v < c; v++) any |= b.wall[v] >= 5;
        float in[QUAD], high[QUAD]; for (int v = 0; v < c; v++) { in[v] = 1e6f; high[v] = 1; }
        if (any) { ERO_IVDEP for (int v = 0; v < c; v++) { D3 p = b.p[v]; in[v] = b.coast[v] * 1000 + 75 * noise(p, 900, 901).h + 30 * noise(p, 240, 902).h + 9 * noise(p, 70, 903).h; high[v] = 1 + .16f * noise(p, 700, 904).h; } }
        ERO_IVDEP
        for (int v = 0; v < c; v++) {
            float h = b.base[v].h, co = b.coast[v], cl = b.wall[v], low = co > 0 ? 2 + 60 * co : 60 * co, foot = h + smooth(5, 40, cl) * (std::min(h, low) - h), s = len(b.base[v].g + b.sum[v].g);
            float land = h + b.sum[v].h, k = smooth(6, 62, in[v]), cliff = std::max(foot + (land - foot) * k, cl * high[v] * k), wall = 4 * k * (1 - k) * (cl - 4) * .025f;
            bool sea = co <= 0, edge = cl >= 5; b.h[v] = sea ? foot + b.sum[v].h : edge ? cliff : land; b.slope[v] = !sea && edge ? std::max(s, wall) : s; }
        const Head s = *head;
        ERO_IVDEP
        for (int v = 0; v < c; v++) { double x = b.p[v].x - s.x, y = b.p[v].y - s.y, z = b.p[v].z - s.z; b.away[v] = (float)sqrt(x * x + y * y + z * z); float k = smooth(s.end, s.flat, b.away[v]); b.h[v] += (s.level - b.h[v]) * k; b.slope[v] *= 1 - k; }
    }

    // slope of the finished ground as the game's finest mesh has it, from three more heights 38 m round each point. b.slope leaves out how weights and masks change from place to place: 13 % too gentle in the middle, far more on steep ground.
    // The same on every mesh level, so that woods do not change as one comes closer
    void steepness(const D3* n, Block& b, int c) const {
        bool any = false; for (int v = 0; v < c; v++) { b.steep[v] = b.slope[v]; any |= b.h[v] > 5 && b.coast[v] > 0 && b.away[v] > 2700; } if (!any) return;
        static const float X[3] = {0, .8660254f, -.8660254f}, Y[3] = {1, -.5f, -.5f}; const double a = 38 / RADIUS; float gx[QUAD] = {0}, gy[QUAD] = {0}; Block s; D3 m[QUAD];
        for (int k = 0; k < 3; k++) {
            for (int v = 0; v < c; v++) { double q = std::max(1e-9, sqrt(n[v].x * n[v].x + n[v].z * n[v].z)), ex = -n[v].z / q, ez = n[v].x / q, x = a * X[k], y = a * Y[k];      // east and north
                D3 t = {n[v].x + ex * x - n[v].y * n[v].x / q * y, n[v].y + q * y, n[v].z + ez * x - n[v].y * n[v].z / q * y}; double l = 1 / sqrt(t.x * t.x + t.y * t.y + t.z * t.z); m[v] = {t.x * l, t.y * l, t.z * l}; }
            height(m, s, c); for (int v = 0; v < c; v++) { gx[v] += X[k] * s.h[v]; gy[v] += Y[k] * s.h[v]; } }
        for (int v = 0; v < c; v++) { float x = gx[v] / (1.5f * 38), y = gy[v] / (1.5f * 38); b.steep[v] = sqrtf(x * x + y * y); }
    }
    // where Parallax paints rock instead of grass (Terrain.cfg: _SteepPower 8, _SteepContrast 4.5, _SteepMidpoint .731): 1 up to 14 degrees, 0 from 21. No woods on it (the viewer: .62 to .85, 32 to 40 degrees)
    static float soil(float slope) { float c = 1 / (1 + slope * slope); c *= c; c *= c; return clamp01((c - .731f) * 4.5f + .731f); }
    // colour of the ground (sRGB 0..1) and what grows there. far = 1: seen from so far that the woods are paint on the ground; 0: trees and canopy stand on it
    void look(Block& b, int c, float far, float* rgba, float* plant) const {
        ERO_IVDEP
        for (int v = 0; v < c; v++) {
            const D3 p = b.p[v]; const float z = b.h[v], slope = b.slope[v], co = b.coast[v]; auto W = [&](int k) { return b.w[k][v]; };
            const float n1 = fbm<3>(p, 1900, 31), n2 = fbm<3>(p, 260, 37), n9 = fbm<3>(p, 900, 47), mo = W(MOIST);
            // how dry, 0 green .. 1 bare sand
            float d = std::max(W(DRY), .15f * (1 - smooth(.02f, .95f, mo + .35f * (fbm<3>(p, 21000, 121) - .5f)))), dr = clamp01(d + 4 * d * (1 - d) * (.55f * (fbm<4>(p, 2600, 101) - .5f) + .30f * (fbm<2>(p, 310, 103) - .5f))); dr = d <= .02f || d >= .98f ? d : dr;
            // height as plants feel it: 1750 where trees end, 2900 where snow stays
            float l = std::max(W(SNOWLINE), 2.f), tl = std::min(std::max(W(TREELINE), 1.f), l - 1), zn = z < tl ? z * 1750 / tl : z < l ? 1750 + (z - tl) * 1150 / (l - tl) : 2900 + z - l;
            // woods
            float wn = .5f + .95f * (.40f * (fbm<2>(p, 15000, 9) - .5f) + .42f * (fbm<3>(p, 4200, 11) - .5f) + GLADE * (fbm<3>(p, 620, 17) - .5f) + .05f * smooth(.12f, .35f, slope));
            float t = .500f * W(GRASS) + .462f * W(HIGH) + .44f * W(MOUNT) + .58f * W(SHORE) + .54f * (W(DESERT) + W(BAD)); t -= .05f * (W(WET) - .5f); t += .45f * smooth(.10f, .50f, dr); t += .16f * (1 - smooth(.05f, .75f, mo)) - .030f * (1 - W(GRASS) - W(SHORE)) * smooth(.75f, 1.f, mo);
            float line = 1750 + 1000 * (fbm<3>(p, 2500, 23) - .5f);
            float room = soil(b.steep[v]) * (1 - smooth(line - 120, line + 80, zn)) * smooth(2700, 4800, b.away[v]) * (z < 5 || W(ICE) > .4f ? 0.f : 1.f);
            float dn = smooth(t + FEWER, t + FEWER + SOFT, wn) * room, savanna = smooth(.08f, .2f, dr) * smooth(.62f, .45f, dr) * room, warm = W(WARM), cv = std::max(dn, .035f * savanna);
            float con = clamp01(.12f * W(GRASS) + .65f * W(HIGH) + .95f * W(MOUNT) + .05f * W(SHORE) + smooth(500, 1300, zn) * .7f + .75f * clamp01((16 - warm) / 8));
            // ground: meadow, moor, alpine turf, desert, badlands, tundra, ice
            // greens lie between stock's grass (red .81 and blue .60 of green in the mesh, measured in game) and the viewer's, which look poisonous under the game's light (.66, .38)
            V3 mead = lerp(rgb(.068f,.125f,.038f), rgb(.146f,.215f,.073f), clamp01(.5f + 2.0f * (n1 - .5f) + 1.1f * (n2 - .5f))); mead = lerp(mead, rgb(.200f, .235f, .085f), .35f * smooth(.55f, .75f, n9)); mead = lerp(mead, rgb(.060f,.130f,.040f), .55f * clamp01(W(WET) - .35f));
            V3 moor = lerp(rgb(.085f,.130f,.046f), rgb(.150f, .175f, .070f), clamp01(.5f + 2 * (n1 - .5f) + n2 - .5f)); moor = lerp(moor, rgb(.40f, .15f, .34f), .07f * smooth(.50f, .75f, fbm<4>(p, 700, 53)));        // heather: a hint, for the same reason
            V3 alp = lerp(rgb(.105f, .175f, .042f), rgb(.215f, .215f, .088f), n2); alp = lerp(alp, rgb(.30f, .27f, .21f), smooth(1900, 2700, zn + 500 * (n2 - .5f)));
            V3 dune = lerp(rgb(.58f, .36f, .155f), rgb(.72f, .48f, .225f), clamp01(.5f + 1.6f * (n1 - .5f) + n2 - .5f)), red = lerp(rgb(.50f, .17f, .07f), rgb(.72f, .36f, .17f), .5f + .5f * wave(z * .09f + n1 * 3));
            float pa = 2.6f * (fbm<4>(p, 1500, 107) - .5f) + 1.6f * (n2 - .5f), qG = (W(GRASS) + W(DESERT)) * ex(-3 * pa + 1.2f * (W(WET) - .4f)), qS = W(SHORE) * ex(-1.5f * pa), qH = W(HIGH) * ex(3 * pa + clamp01(slope * 2) - .3f), qM = W(MOUNT) * ex(clamp01((zn - 900) / 900) * 2 - 1 + 2 * (n2 - .5f)), qT = 1.2f * W(TUNDRA), qC = W(ICE), all = qG + qH + qM + qS + qT + qC + 1e-4f;
            V3 tun = lerp(rgb(.150f, .155f, .050f), rgb(.330f, .150f, .045f), clamp01(.45f + 1.8f * (n1 - .5f) + 1.4f * (n2 - .5f))); tun = lerp(tun, rgb(.36f, .35f, .27f), .55f * smooth(.52f, .68f, fbm<2>(p, 420, 127)));
            V3 k = (mead * (qG + .85f * qS) + moor * qH + alp * qM + rgb(.55f, .50f, .24f) * (.15f * qS) + tun * qT + rgb(.80f, .85f, .92f) * qC) * (1 / all); k = lerp(k, red, clamp01(W(BAD)));
            V3 straw = lerp(rgb(.31f, .33f, .075f), rgb(.56f, .44f, .150f), clamp01(.5f + 1.4f * (n2 - .5f) + 1.2f * (dr - .4f))); k = lerp(k, straw, smooth(.04f, .32f, dr) * (1 - clamp01(W(BAD)))); float bare = smooth(.54f, .76f, dr + .30f * (n2 - .5f)); k = lerp(k, dune, bare * (1 - clamp01(W(BAD))));
// no flowers here: ../view.py breaks its drifts up into specks of a metre, a mesh of 38 m shows them as yellow and grey blots. Parallax's daisies and roses are the flowers
            V3 leaf = lerp(rgb(.053f,.115f,.032f), rgb(.111f,.195f,.053f), fbm<2>(p, 500, 67)), needle = lerp(rgb(.020f, .075f, .026f), rgb(.040f, .110f, .032f), n2), wood = lerp(leaf, needle, con);
            // rock where it is steep, scree below it, sand at the sea, snow on what is high
            V3 rk = lerp(rgb(.21f, .19f, .17f), rgb(.40f, .37f, .33f), clamp01(.5f + 1.1f * (fbm<2>(p, 140, 71) - .5f) + 1.1f * (fbm<4>(p, 900, 73) - .5f) + .10f * wave(z * .035f + 14 * n1 + 5 * n2))); rk = lerp(rk, rgb(.60f, .33f, .16f), clamp01(smooth(.3f, .7f, dr) + W(BAD))); rk = lerp(rk, rgb(.66f, .63f, .55f), z < 260 ? .75f * clamp01(W(SHORE) * 1.5f) : 0.f);
            rk = lerp(rk, rgb(.70f, .67f, .585f), clamp01(W(CHALK)) * smooth(2.45f, 1.4f, co) * smooth(700, 450, z)); float rs = mix(.62f, .50f, clamp01(W(MOUNT))), rock = smooth(rs, rs + .24f, slope + .35f * (n2 - .5f) + .55f * smooth(1900, 3000, zn + 700 * (n2 - .5f) + 500 * (n1 - .5f))); k = lerp(k, rk, rock);
            float sf = (zn + 6 - 2900 - 500 * (n1 - .5f)) / 900 + .55f * (n2 - .5f), snow = smooth(-.10f, .12f, sf) * (1 - smooth(.95f, 1.35f, slope - .25f * clamp01(sf))); snow = std::max(snow, smooth(.35f, .65f, W(ICE) + .3f * (n2 - .5f)) * (1 - smooth(1.6f, 2.4f, slope))); k = lerp(k, rgb(.86f, .89f, .95f), snow);
            float beach = (1 - smooth(3.2f + 3 * (n2 - .5f), 7.5f + 5 * (n2 - .5f), z)) * (1 - smooth(.3f, .5f, slope)) * smooth(2.4f, 1.4f, co) * (1 - clamp01(2 * W(ICE))) * (1 - .93f * clamp01(W(BANK))); V3 sand = lerp(rgb(.80f, .67f, .42f), rgb(.90f, .80f, .57f), n2) * (.62f + .38f * smooth(.1f, 1.0f, z)); sand = sand * .72f; k = lerp(k, sand, beach);
            // Scatterer's water is clear for a hundred metres, so the bed itself has to turn from wet sand to blue-green
            V3 bed = lerp(rgb(.20f, .20f, .145f), rgb(.04f, .13f, .125f), smooth(-.3f, -6, z)); bed = lerp(bed, rgb(.035f, .06f, .035f), .6f * smooth(.5f, .62f, fbm<2>(p, 380, 99)) * smooth(-1, -5, z)); k = z < 0 ? lerp(bed, rgb(.015f, .035f, .05f), smooth(-8, -60, z)) : k;
            k = lerp(k, far > 0 ? wood * .86f : wood * .55f, far > 0 ? cv : .45f * cv);      // near: the floor of the wood, dark under the trees
            rgba[4 * v] = tone(k.x); rgba[4 * v + 1] = tone(k.y); rgba[4 * v + 2] = tone(k.z); rgba[4 * v + 3] = 1;
            if (plant) { float* o = plant + PLANTS * v; auto even = [](float x) { return clamp01(.5f + (x - .5f) * 1.9f); }; float h1 = even(vn(p, 95, 501)), h2 = even(vn(p, 170, 502)), dry = room * (z < 0 ? 0.f : 1.f);
                float stand = dn > 0 ? dn * 1.12f - h1 : -.5f; o[OAK] = .5f + std::min(stand, h2 - con); o[PINE] = .5f + std::min(stand, con - h2);
                o[BAOBAB] = .5f + std::min(savanna - .5f, std::min((warm - 14) * .1f, .55f - h1)); o[PALM] = .5f + std::min(std::min((warm - 19) * .1f, .42f - h1), std::min(std::min(z - 2.2f, 16 - z) * .1f, std::min((1.3f - co) * .5f, dry - .5f)));
                o[GREEN] = .5f + std::min(std::min(.55f - bare, .45f - rock), std::min(.4f - snow, .45f - beach)); o[COVER] = smooth(.12f, .45f, dn); o[LEAFR] = tone(wood.x); o[LEAFG] = tone(wood.y); o[LEAFB] = tone(wood.z); o[CONIFER] = con; o[DENSE] = dn; o[SPARE1] = 0; } }
    }
};
// dir = count unit vectors (3 doubles each, y = north); height += metres over the sea; rgba (4 floats each) and plant (PLANTS floats each) may be null
static void ground(const Map& map, const double* dir, int count, float far, double* height, float* rgba, float* plant) {
    Block b; for (int o = 0; o < count; o += QUAD) { int c = std::min((int)QUAD, count - o); map.height((const D3*)(dir + 3 * (size_t)o), b, c); for (int v = 0; v < c; v++) height[o + v] += b.h[v]; if (rgba) { map.steepness((const D3*)(dir + 3 * (size_t)o), b, c); map.look(b, c, far, rgba + 4 * (size_t)o, plant ? plant + PLANTS * (size_t)o : nullptr); } }
}
}
