// Erosion-like terrain noise, evaluated point by point: no neighbours, no simulation, no textures, so it can run as a PQS vertex mod (Burst).
// Everything is a function of p = point on the sphere in metres (3D, so no poles or seams). Header only, plain floats, no branches on noise values.
//
// The idea (after Clay John, Fewes's and Rune Skovbo Johansen's gully filters): lay stripes that run DOWN the slope the terrain already has, add them as
// ridges and gullies, then repeat at half the size using the new slope, so small gullies branch off big ones. New here: the stripes are carried by the
// 4 corners of a 3D simplex cell instead of 16 cells of a 2D grid, so it works on a sphere and costs about as much as one gradient-noise octave.
// The same stripe kernel, steered by wind or ice flow instead of the slope, makes dunes, drumlins, sastrugi and crevasses.
#pragma once
#include <cmath>
#include <cstdint>
#include <algorithm>
#define ERO_FN static inline __attribute__((always_inline))   // inlined whole, so the compiler can run 8 vertices per instruction
#ifdef __clang__
#define ERO_UNROLL _Pragma("clang loop unroll(full)")
#define ERO_IVDEP _Pragma("clang loop vectorize(assume_safety) vectorize_width(8)")
#else
#define ERO_UNROLL _Pragma("GCC unroll 8")
#define ERO_IVDEP _Pragma("GCC ivdep")
#endif
namespace ero {
struct V3 { float x, y, z; };
ERO_FN V3 operator+(V3 a, V3 b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
ERO_FN V3 operator-(V3 a, V3 b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
ERO_FN V3 operator*(V3 a, float s) { return {a.x * s, a.y * s, a.z * s}; }
ERO_FN float dot(V3 a, V3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
ERO_FN V3 cross(V3 a, V3 b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
ERO_FN float len(V3 a) { return sqrtf(dot(a, a)); }
ERO_FN V3 unit(V3 a) { return a * (1.f / (len(a) + 1e-12f)); }
ERO_FN float clamp01(float x) { x = x > 0 ? x : 0; return x < 1 ? x : 1; }
ERO_FN float mix(float a, float b, float t) { return a + (b - a) * t; }
ERO_FN float smooth(float a, float b, float x) { float t = clamp01((x - a) / (b - a)); return t * t * (3 - 2 * t); }
struct D3 { double x, y, z; };
struct At { float x, y, z; D3 o; };                // a point as metres from an origin nearby: the same lattice and the same terrain as for D3, in floats alone (8 points an instruction, not 4). Exact to 1e-7 of the distance to o
struct H4 { float h; V3 g; };                       // height (m) and its gradient (m/m), tangent to the sphere

ERO_FN uint32_t hash3(int x, int y, int z, uint32_t seed) {
    uint32_t h = (uint32_t)x * 73856093u ^ (uint32_t)y * 19349663u ^ (uint32_t)z * 83492791u ^ seed * 2654435761u;
    h ^= h >> 15; h *= 0x7feb352du; h ^= h >> 14; h *= 0x846ca68bu; h ^= h >> 16;
    return h;
}
// sin and cos of 2 pi t, error < 1e-3
ERO_FN void sincosTurn(float t, float& s, float& c) {
    auto w = [](float x) { x -= floorf(x + 0.5f); float y = 8 * x - 16 * x * fabsf(x); return y * (0.775f + 0.225f * fabsf(y)); };
    s = w(t); c = w(t + 0.25f);
}
// angle of (c, s) in turns, 0..1, error < 1e-3
ERO_FN float turn(float s, float c) {
    float a = fabsf(c), b = fabsf(s), lo = std::min(a, b), hi = std::max(a, b) + 1e-9f, q = lo / hi, t = q * (0.125f + 0.0435f * (1 - q));
    t = b > a ? 0.25f - t : t; t = c < 0 ? 0.5f - t : t; return s < 0 ? 1 - t : t;
}
// the 4 corners of the simplex cell around q: offsets d[], lattice hashes h[]
struct Cell { V3 d[4]; uint32_t h[4]; };
ERO_FN Cell cell(D3 p, float invL, uint32_t seed) {
    double x = p.x * invL, y = p.y * invL, z = p.z * invL, s = (x + y + z) * (1.0 / 3);
    double fi = std::floor(x + s), fj = std::floor(y + s), fk = std::floor(z + s), t = (fi + fj + fk) * (1.0 / 6);
    int i = (int)fi, j = (int)fj, k = (int)fk;
    float X = (float)(x - fi + t), Y = (float)(y - fj + t), Z = (float)(z - fk + t);
    int xy = X >= Y, yz = Y >= Z, xz = X >= Z;
    int i1 = xy & xz, j1 = (!xy) & yz, k1 = (!xz) & (!yz), i2 = xy | xz, j2 = (!xy) | yz, k2 = !(xz & yz);
    const float G = 1.f / 6;
    Cell c;
    c.d[0] = {X, Y, Z};
    c.d[1] = {X - i1 + G, Y - j1 + G, Z - k1 + G};
    c.d[2] = {X - i2 + 2 * G, Y - j2 + 2 * G, Z - k2 + 2 * G};
    c.d[3] = {X - 0.5f, Y - 0.5f, Z - 0.5f};
    c.h[0] = hash3(i, j, k, seed); c.h[1] = hash3(i + i1, j + j1, k + k1, seed);
    c.h[2] = hash3(i + i2, j + j2, k + k2, seed); c.h[3] = hash3(i + 1, j + 1, k + 1, seed);
    return c;
}
ERO_FN Cell cell(At p, float invL, uint32_t seed) {
    // in the skewed lattice (u = x + sum / 3, back: x = u - sum of u / 6) the origin splits into a whole cell and a rest; both are the same for all points, so a loop works them out once
    double ox = p.o.x * invL, oy = p.o.y * invL, oz = p.o.z * invL, os = (ox + oy + oz) * (1.0 / 3), u = std::floor(ox + os), v = std::floor(oy + os), w = std::floor(oz + os);
    float X = p.x * invL, Y = p.y * invL, Z = p.z * invL, s = (X + Y + Z) * (1.f / 3); X += (float)(ox + os - u) + s; Y += (float)(oy + os - v) + s; Z += (float)(oz + os - w) + s;
    float fi = floorf(X), fj = floorf(Y), fk = floorf(Z); X -= fi; Y -= fj; Z -= fk; float t = (X + Y + Z) * (1.f / 6);
    uint32_t xy = -(uint32_t)(X >= Y), yz = -(uint32_t)(Y >= Z), xz = -(uint32_t)(X >= Z), i1 = xy & xz, j1 = ~xy & yz, k1 = ~xz & ~yz, i2 = xy | xz, j2 = ~xy | yz, k2 = ~(xz & yz);      // all ones or all zeros
    X -= t; Y -= t; Z -= t; const float G = 1.f / 6; Cell c;
    c.d[0] = {X, Y, Z};
    c.d[1] = {X + G + (float)(int)i1, Y + G + (float)(int)j1, Z + G + (float)(int)k1};
    c.d[2] = {X + 2 * G + (float)(int)i2, Y + 2 * G + (float)(int)j2, Z + 2 * G + (float)(int)k2};
    c.d[3] = {X - 0.5f, Y - 0.5f, Z - 0.5f};
    // hash3 of the four corners, with the coordinates multiplied once
    const uint32_t A = 73856093u, B = 19349663u, C = 83492791u; uint32_t S = seed * 2654435761u, a = ((uint32_t)(int)u + (uint32_t)(int)fi) * A, b = ((uint32_t)(int)v + (uint32_t)(int)fj) * B, d = ((uint32_t)(int)w + (uint32_t)(int)fk) * C;
    auto mixed = [](uint32_t h) { h ^= h >> 15; h *= 0x7feb352du; h ^= h >> 14; h *= 0x846ca68bu; h ^= h >> 16; return h; };
    c.h[0] = mixed(a ^ b ^ d ^ S); c.h[1] = mixed((a + (i1 & A)) ^ (b + (j1 & B)) ^ (d + (k1 & C)) ^ S); c.h[2] = mixed((a + (i2 & A)) ^ (b + (j2 & B)) ^ (d + (k2 & C)) ^ S); c.h[3] = mixed((a + A) ^ (b + B) ^ (d + C) ^ S);
    return c;
}
// gradient noise, about -1..1, with its gradient per metre
template<class P = D3> ERO_FN H4 noise(P p, float L, uint32_t seed) {
    Cell c = cell(p, 1 / L, seed);
    float v = 0; V3 g{0, 0, 0};
    ERO_UNROLL for (int n = 0; n < 4; n++) {
        uint32_t h = c.h[n];
        V3 r{(float)(h & 1023) * (2.f / 1023) - 1, (float)(h >> 10 & 1023) * (2.f / 1023) - 1, (float)(h >> 20 & 1023) * (2.f / 1023) - 1};
        float w = std::max(0.f, 0.5f - dot(c.d[n], c.d[n])), w2 = w * w, w4 = w2 * w2, e = dot(r, c.d[n]);
        v += w4 * e;
        g = g + r * w4 - c.d[n] * (8 * w2 * w * e);
    }
    return {v * 95.f, g * (95.f / L)};
}
// Stripes with their wave vector along 'across' (unit): returns cos and sin of the phase. Wavelength = L.
// Each lattice corner carries a plane wave with a random phase; dividing by the length of the sum keeps the stripes at full height where waves cancel,
// which is what makes them fork and join instead of fading.
struct Phase { float c, s, m; };
static const float STRIPES = 1.5f;                  // waves per lattice unit: more = longer, more parallel stripes
template<class P = D3> ERO_FN Phase stripes(P p, float L, V3 across, uint32_t seed) {
    Cell c = cell(p, 1 / (L * STRIPES), seed);
    float C = 0, S = 0, W = 0;
    ERO_UNROLL for (int n = 0; n < 4; n++) {
        float w = std::max(0.f, 0.5f - dot(c.d[n], c.d[n])); w *= w * w;
        float s, k; sincosTurn(dot(c.d[n], across) * STRIPES + (float)(int)(c.h[n] >> 8) * (1.f / 16777216), s, k);
        C += w * k; S += w * s; W += w;
    }
    float q = 1 / sqrtf(C * C + S * S + 0.07f * W * W + 1e-18f);
    return {C * q, S * q, sqrtf(C * C + S * S) * q};
}
struct Gully {
    float L;         // spacing of the largest gullies, m
    int oct;         // each octave halves the spacing
    float depth;     // slope of the gully sides relative to the slope they run down (about 0.3 soil .. 0.8 rock): sets how sharply branches turn off
    float gain;      // steepness of each octave relative to the last (their relief halves too)
    float ridge;     // 0 = sharp V gullies between rounded spurs (soil), 1 = sharp ridges between rounded gullies (rock, ice)
    float round;     // rounding of the sharp side
    float cap;       // slope beyond which gullies grow no deeper
    float mask;      // 0..1: keep small gullies off the crests and floors of larger ones
};
template<class P = D3> ERO_FN H4 gullies(P p, V3 n, H4 H, const Gully& G, uint32_t seed, float amount = 1) {
    float L = G.L, a = G.depth * G.L * 0.32f * amount, m = 1;
    ERO_UNROLL for (int o = 0; o < G.oct; o++) {
        float gm = len(H.g);
        V3 side = cross(n, H.g) * (1 / (gm + 1e-9f));
        Phase f = stripes(p, L, side, seed + o);
        // |sin(phase/2)| and |cos(phase/2)|: a crease at the crest or at the gully floor
        float r = G.round, u = sqrtf(std::max(0.f, 0.5f - 0.5f * f.c) + r * r), v = sqrtf(std::max(0.f, 0.5f + 0.5f * f.c) + r * r);
        float h = mix(2 * v - 1, 1 - 2 * u, G.ridge), dh = 0.5f * mix(1 / v, 1 / u, G.ridge);     // d h / d cos
        float k = a * m * gm / (1 + gm / G.cap);
        H.h += k * h;
        H.g = H.g + side * (-k * dh * f.s * (6.2832f / L));
        m *= mix(1, fabsf(f.s), G.mask);
        L *= 0.5f; a *= 0.5f * G.gain;
    }
    return H;
}
ERO_FN H4 add(H4 a, H4 b, float k) { return {a.h + b.h * k, a.g + b.g * k}; }
ERO_FN H4 flat(H4 a, V3 n) { a.g = a.g - n * dot(a.g, n); return a; }
// asymmetric waves (dunes, sastrugi): 'wind' = unit vector downwind, 'lee' = share of a wave taken by the steep downwind side
template<class P = D3> ERO_FN H4 waves(P p, H4 H, V3 wind, float L, float height, float lee, uint32_t seed) {
    Phase f = stripes(p, L, wind, seed);
    float t = turn(f.s, f.c);
    float up = t / (1 - lee), dn = (1 - t) / lee, x = std::min(up, dn);
    float y = x * x * (1.6f - 0.6f * x);
    float k = height * f.m;
    H.h += k * y;
    H.g = H.g + wind * (k * (3.2f * x - 1.8f * x * x) * (up < dn ? 1 / (1 - lee) : -1 / lee) / L);
    return H;
}
// hard and soft rock beds: cliffs and benches at the same altitude across a region
ERO_FN H4 strata(H4 H, float bed, float shift, float hard) {
    float t = (H.h + shift) / bed, i = floorf(t), f = t - i;
    uint32_t r = hash3((int)i, 7, 3, 99);
    float k = hard * (0.45f + 0.55f / 255 * (float)(int)(r & 255)), c = 0.35f + 0.4f / 255 * (float)(int)(r >> 8 & 255), w = 0.13f;
    float x = clamp01((f - c + w) / (2 * w)), y = x * x * (3 - 2 * x);
    H.h += k * (y - f) * bed;
    H.g = H.g * (1 - k + k * 6 * x * (1 - x) / (2 * w));
    return H;
}
ERO_FN V3 heading(V3 n, float deg) {          // unit tangent, degrees clockwise from north (y axis = pole)
    V3 e = unit(cross({0, 1, 0}, n)), N = cross(n, e); float s, c; sincosTurn(deg / 360, s, c); return N * c + e * s;
}
}
