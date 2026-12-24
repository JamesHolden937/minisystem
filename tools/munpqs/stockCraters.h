// The game's own crater mod (PQSMod_VoronoiCraters), to compare our crater layer with. Algorithm from BurstPQS's VoronoiCraters.cs and BurstVoronoi.cs; the numbers from
// Kopernicus's dump of stock's Mun (its two layers) and from the live game's ModuleManager.ConfigCache (TPR's three, x2.5 depths). Our own noise jitters the rims.
// Each vertex looks for the nearest of 125 random points in space; the distance to it, through a curve, is the height.
#pragma once
#include "craterLayer.h"
namespace mun {
struct Key { float t, v, in, out; };
static float curve(const Key* k, int n, float t) {      // Unity's AnimationCurve: cubic Hermite between keys
    if (t <= k[0].t) return k[0].v; if (t >= k[n - 1].t) return k[n - 1].v; int i = 1; while (k[i].t < t) i++; const Key &a = k[i - 1], &b = k[i]; float w = b.t - a.t, s = (t - a.t) / w, s2 = s * s, s3 = s2 * s;
    return (2 * s3 - 3 * s2 + 1) * a.v + (s3 - 2 * s2 + s) * a.out * w + (3 * s2 - 2 * s3) * b.v + (s3 - s2) * b.in * w; }
static const Key BOWL1[] = {{-0.9982381f, -0.7411783f, -0.06500059f, -0.06500059f}, {-0.9332262f, -0.7678316f, -0.2176399f, -0.2176399f}, {-0.8990405f, -0.7433339f, -2.560626f, -2.560626f}, {-0.7445966f, -0.8581167f, 0.4436148f, 0.4436148f},
    {-0.4499771f, -0.1392395f, 5.289535f, 5.289535f}, {-0.4015177f, 0.2551735f, 9.069458f, -2.149609f}, {-0.2297457f, 0.002857953f, -0.4453675f, -0.4453675f}, {0.2724952f, 0.00423781f, -0.01884932f, -0.01884932f}, {0.9998434f, -0.004090764f, 0.01397126f, 0.01397126f}};
static const Key BOWL2[] = {{-0.9963056f, -0.7950293f, -0.1902251f, -0.1902251f}, {-0.9520697f, -0.8223228f, -0.6806358f, -0.6806358f}, {-0.7445966f, -0.8581167f, 0.4436148f, 0.4436148f}, {-0.4499771f, -0.1392395f, 5.289535f, 5.289535f},
    {-0.4015177f, 0.2551735f, 9.069458f, -2.149609f}, {-0.2297457f, 0.08363447f, -0.4453675f, -0.4453675f}, {0.2817185f, 0.01192154f, 0.01421198f, 0.01421198f}, {1.000876f, 0.001117015f, 0.01397126f, 0.01397126f}};
static const Key JIT1[] = {{-1.000701f, 0.4278412f, 0.1577609f, 0.1577609f}, {-0.7884969f, 0.09487452f, -0.7739663f, -0.7739663f}, {-0.6091803f, 0.072019f, 0.123537f, 0.123537f}, {-0.3930514f, 0.3903495f, 3.300831f, 3.300831f},
    {-0.3584836f, 0.8643304f, 0.07139917f, 0.07139917f}, {-0.2988068f, 0.002564805f, -0.01814346f, -0.01814346f}, {0.9970253f, 0.003401639f, 0, 0}};
static const Key JIT2[] = {{-1.000701f, 0.4278412f, 0.1577609f, 0.1577609f}, {-0.7884969f, 0.09487452f, -0.7739663f, -0.7739663f}, {-0.6091803f, 0.072019f, 0.123537f, 0.123537f}, {-0.3930514f, 0.3903495f, 3.300831f, 3.300831f},
    {-0.3141366f, 0.9276265f, 0, 0}, {-0.2586833f, 0.002564805f, -0.01814346f, -0.01814346f}, {0.9970253f, 0.003401639f, 0, 0}};
struct Vor { double freq; int seed; float deep, jitter, jitterH; double simplex; const Key *bowl, *jit; int nb, nj; };
static const Vor STOCK[2][3] = {{{100, 824, 625, 0.1f, 3, 120, BOWL1, JIT1, 9, 7}, {445, 462, 62.5f, 0.1f, 2, 300, BOWL2, JIT2, 8, 7}, {300, 462, 250, 0.01f, 2, 300, BOWL2, JIT2, 8, 7}},     // live: TPR's
                                {{22, 824, 1250, 0.1f, 3, 120, BOWL1, JIT1, 9, 7}, {50, 462, 500, 0.1f, 2, 300, BOWL2, JIT2, 8, 7}, {0, 0, 0, 0, 0, 0, nullptr, nullptr, 0, 0}}};               // stock's, x2.5
static double nearest(double x, double y, double z, int seed) {      // distance to the nearest point, in cells
    int X = (int)x - !(x > 0), Y = (int)y - !(y > 0), Z = (int)z - !(z > 0); double d[128];
    #pragma GCC ivdep
    for (int c = 0; c < 125; c++) { int k = X + c % 5 - 2, j = Y + c / 5 % 5 - 2, i = Z + c / 25 - 2; uint32_t base = 1619u * k + 31337u * j + 6971u * i + 1013u * seed;
        auto val = [](uint32_t n) { n &= 0x7FFFFFFF; n = (n >> 13) ^ n; return 1.0 - (int)((n * (n * n * 60493u + 19990303u) + 1376312589u) & 0x7FFFFFFF) / 1073741824.0; };
        double a = k + val(base) - x, b = j + val(base + 1013) - y, e = i + val(base + 2026) - z; d[c] = a * a + b * b + e * e; }
    double m = 1e9; for (int c = 0; c < 125; c++) m = std::min(m, d[c]); return sqrt(m); }
static float stockAt(int set, D3 p, float land) {
    float h = 0; for (const Vor& q : STOCK[set]) { if (!q.freq) continue; double s = q.freq / RADIUS; float r = (float)(nearest(p.x * s, p.y * s, p.z * s, q.seed) * 1.7320508 - 1);
        float n = 0, a = 1, l = (float)(RADIUS / q.simplex); for (int o = 0; o < 3; o++, a *= 0.5f, l *= 0.5f) n += a * noise(p, l, 700 + o).h;
        float j = n / 1.75f * q.jitter * curve(q.jit, q.nj, r), c = curve(q.bowl, q.nb, r + j); h += (c + q.jitterH * j * c) * q.deep; }
    return h * land; }
// the crater mod plus the same rolling ground as in fineQuad, so that a picture compares only the craters
static void stockQuad(int set, const D3* p, const Ground* M, Fine* out, int count, uint32_t seed = 1) {
    for (int v = 0; v < count; v++) { float a = mix(26, 4, M[v].lava) * (0.75f + 0.7f * noise(p[v], 9000, seed + 90).h), keep = mix(0.52f, 0.59f, M[v].lava), l = 1500, h = stockAt(set, p[v], 1 - M[v].lava);
        for (int k = 0; k < OCT; k++, l *= 0.5f, a *= keep) h += a * noise(p[v], l, seed + 100 + k).h; out[v] = {h, 0}; } }
}
