// Standalone viewer, cost meter and drainage check for the erosion noise. Build and run through demo.py.
//   demo render OUT ALGO BIOME [km] [spacing] | demo bench | demo stats
#include "biomes.h"
#include <vector>
#include <queue>
#include <cstdio>
#include <cstring>
#include <string>
#include <chrono>
#include <random>
using namespace ero;
static const double R = 1.5e6;
typedef std::vector<float> Grid;

// ---- the map stand-in. 'smooth': plain noise wider than 5 km. 'cut' > 0: that noise becomes uplift and rivers erode it on a 580 m grid (what a
// 16k Kerbin map holds), cut = channel slope where 1 km2 drains. drop = lowered afterwards, m (drowned valleys)
struct Base { float a, L, lift, cut, drop; };
static const Base BASE[] = {{20, 15000, 200, .09f, 0}, {0, 15000, 0, .2f, 0}, {0, 17000, 0, .5f, 0}, {40, 18000, 300, .1f, 0}, {0, 16000, 0, .16f, 0}, {20, 16000, 200, .04f, 0},
                            {330, 24000, 1500, 0, 0}, {6, 20000, 45, 0, 0}, {110, 22000, 25, .05f, 0}, {0, 15000, 0, .27f, 330}, {0, 22000, -2500, .1f, 0}};
static H4 rough(Biome b, D3 p, V3 n, float A) {
    H4 H{0, {0, 0, 0}}; float a = A, L = BASE[b].L;
    for (int o = 0; o < 2; o++, L *= 0.48f, a *= 0.4f) H = add(H, noise(p, L, 1000 + 17 * b + o), a);
    return flat(H, n);
}
static const float MAPDX = 580; static const int MAPN = 156;
static Grid MAP[NBIOME];                             // central 90 km, filled by makeMap
struct Patch { V3 n, e, N; };
static Patch patchAt(float lat, float lon) {
    float a = lat * 0.0174533f, o = lon * 0.0174533f; V3 n{cosf(a) * cosf(o), sinf(a), cosf(a) * sinf(o)}, e = unit(cross({0, 1, 0}, n)); return {n, e, cross(n, e)};
}
static Patch patchOf(Biome b) { return patchAt(b == IceCaps ? 78 : 23, 40 + 9 * b); }
static D3 point(const Patch& P, double x, double y) {
    double X = P.n.x * R + P.e.x * x + P.N.x * y, Y = P.n.y * R + P.e.y * x + P.N.y * y, Z = P.n.z * R + P.e.z * x + P.N.z * y, k = R / sqrt(X * X + Y * Y + Z * Z);
    return {X * k, Y * k, Z * k};
}
static V3 upAt(D3 p) { return unit({(float)(p.x / R), (float)(p.y / R), (float)(p.z / R)}); }
static H4 base(Biome b, const Patch& P, double x, double y, D3 p, V3 n) {
    H4 H = rough(b, p, n, BASE[b].a); H.h += BASE[b].lift - BASE[b].drop;
    if (MAP[b].empty()) return H;
    double u = x / MAPDX + MAPN / 2, v = y / MAPDX + MAPN / 2; int i = (int)u, j = (int)v; float f = u - i, g = v - j;      // cubic B-spline
    auto w = [](float t, float* a, float* d) { float s = 1 - t; a[0] = s * s * s / 6; a[1] = (3 * t * t * t - 6 * t * t + 4) / 6; a[2] = (3 * s * s * s - 6 * s * s + 4) / 6; a[3] = t * t * t / 6;
        d[0] = -s * s / 2; d[1] = (3 * t * t - 4 * t) / 2; d[2] = (-3 * s * s + 4 * s) / 2; d[3] = t * t / 2; };
    float ax[4], dx[4], ay[4], dy[4], h = 0, hx = 0, hy = 0; w(f, ax, dx); w(g, ay, dy);
    for (int J = 0; J < 4; J++) for (int I = 0; I < 4; I++) { float q = MAP[b][(j + J - 1) * MAPN + i + I - 1]; h += ax[I] * ay[J] * q; hx += dx[I] * ay[J] * q; hy += ax[I] * dy[J] * q; }
    H.h += h; H.g = H.g + (P.e * hx + P.N * hy) * (1 / MAPDX);
    return flat(H, n);
}

// ---- comparison algorithms
ERO_FN double lnGrad(int x, int y, int z, uint32_t s, double fx, double fy, double fz) {
    uint32_t h = hash3(x, y, z, s);
    return ((h & 1023) / 511.5 - 1) * fx + ((h >> 10 & 1023) / 511.5 - 1) * fy + ((h >> 20 & 1023) / 511.5 - 1) * fz;
}
ERO_FN double perlin(double x, double y, double z, uint32_t s) {        // libnoise-style: 8 corners, doubles
    double X = floor(x), Y = floor(y), Z = floor(z), fx = x - X, fy = y - Y, fz = z - Z; int i = (int)X, j = (int)Y, k = (int)Z;
    auto q = [](double t) { return t * t * t * (t * (t * 6 - 15) + 10); };
    double u = q(fx), v = q(fy), w = q(fz), c[8];
    for (int a = 0; a < 8; a++) c[a] = lnGrad(i + (a & 1), j + (a >> 1 & 1), k + (a >> 2), s, fx - (a & 1), fy - (a >> 1 & 1), fz - (a >> 2));
    for (int a = 0; a < 4; a++) c[a] = c[2 * a] + (c[2 * a + 1] - c[2 * a]) * u;
    for (int a = 0; a < 2; a++) c[a] = c[2 * a] + (c[2 * a + 1] - c[2 * a]) * v;
    return c[0] + (c[1] - c[0]) * w;
}
ERO_FN double ridgedMF(D3 p, double f, double lac, int oct, uint32_t s) {       // libnoise RidgedMultifractal
    double v = 0, w = 1, fr = f / R;
    for (int o = 0; o < oct; o++, fr *= lac) {
        double e = 1 - fabs(perlin(p.x * fr, p.y * fr, p.z * fr, s + o)); e *= e * w; w = std::min(1.0, std::max(0.0, e * 2));
        v += e * pow(lac, -(double)o);
    }
    return v * 1.25 - 1;
}
ERO_FN double fbm(D3 p, double f, int oct, double pers, uint32_t s) { double v = 0, a = 1; for (int o = 0; o < oct; o++, f *= 2, a *= pers) v += a * noise(p, (float)(R / f), s + o).h; return v; }
// the layer stack Kerbin has now (TPR's three noise mods and _MiniDetail; frequencies x2.5), same octave counts. 'amp' scales it to the biome's relief
ERO_FN float stock(D3 p, float amp) {
    double a = (ridgedMF(p, 120, 4, 6, 1) - ridgedMF(p, 80, 4, 6, 2)) * (0.5 + 0.5 * fbm(p, 80, 4, 0.6, 3));
    double b = ridgedMF(p, 350, 2.5, 3, 4) * (0.5 + 0.5 * fbm(p, 125, 2, 0.1, 5));
    double c = (ridgedMF(p, 125, 5, 4, 6) - ridgedMF(p, 80, 4, 3, 7)) * (0.5 + 0.5 * fbm(p, 12500, 5, 0.8, 8));
    double d = (ridgedMF(p, 250, 2.5, 4, 9) - ridgedMF(p, 175, 2.5, 4, 10)) * (0.5 + 0.5 * fbm(p, 200, 4, 0.6, 11));
    return (float)(amp * (0.5 * a + 0.05 * b + 0.04 * c + 0.25 * d));
}
// slope-damped fbm (Quilez): each octave weaker where the sum so far is steep
ERO_FN H4 damped(D3 p, V3 n, H4 H, float L, int oct, float a, uint32_t s) {
    V3 d{0, 0, 0};
    for (int o = 0; o < oct; o++, L *= 0.5f, a *= 0.5f) {
        H4 q = noise(p, L, s + o); d = d + (q.g - n * dot(q.g, n)) * L * 0.4f;
        H.h += a * q.h / (1 + dot(d, d));
    }
    return H;
}
static const float RELIEF[] = {70, 260, 700, 120, 260, 40, 40, 8, 60, 330, 220};
static float height(const std::string& algo, Biome b, const Patch& P, double x, double y) {
    D3 p = point(P, x, y); V3 n = upAt(p); H4 H = base(b, P, x, y, p, n);
    if (algo == "map") return H.h;
    if (algo == "blend") {       // west to east: Highlands, Badlands, Deserts, Mountains on one map, 3 km wide borders
        const Biome S[] = {Highlands, Badlands, Deserts, Mountains}; float t = (float)(x / 10000) + 2 + 0.35f * noise(p, 6000, 900).h, r = 0, w = 0;
        for (int i = 0; i < 4; i++) { float k = smooth(i ? i - 0.15f : -9, i ? i + 0.15f : -8, t) * (1 - smooth(i < 3 ? i + 0.85f : 98, i < 3 ? i + 1.15f : 99, t)); if (k > 0) { r += k * biome(S[i], p, n, H).h; w += k; } }
        return r / w;
    }
    if (algo == "stock") return H.h + stock(p, RELIEF[b]);
    if (algo == "damped") return damped(p, n, H, 2600, 6, RELIEF[b] * 0.7f, 500).h;
    return biome(b, p, n, H).h;
}
static Grid fill(const std::string& algo, Biome b, int N, float dx) {
    Grid g(N * N); Patch P = patchOf(b);
    #pragma omp parallel for schedule(dynamic, 8)
    for (int j = 0; j < N; j++) for (int i = 0; i < N; i++) g[j * N + i] = height(algo, b, P, (i - N / 2) * dx, (j - N / 2) * dx);
    return g;
}

// ---- drainage: priority flood from the edges; depth of water needed to fill every closed hollow
static Grid flood(const Grid& h, int N, std::vector<int>* order = 0, std::vector<int>* to = 0) {
    Grid f = h; std::vector<char> seen(N * N, 0); typedef std::pair<float, int> Q; std::priority_queue<Q, std::vector<Q>, std::greater<Q>> q;
    if (to) to->assign(N * N, -1);
    for (int i = 0; i < N; i++) for (int c : {i, (N - 1) * N + i, i * N, i * N + N - 1}) if (!seen[c]) { seen[c] = 1; q.push({f[c], c}); }
    while (!q.empty()) {
        int c = q.top().second; q.pop(); if (order) order->push_back(c);
        int x = c % N, y = c / N;
        for (int dy = -1; dy < 2; dy++) for (int dx = -1; dx < 2; dx++) {
            int X = x + dx, Y = y + dy, d = Y * N + X; if (X < 0 || Y < 0 || X >= N || Y >= N || seen[d]) continue;
            seen[d] = 1; if (to) (*to)[d] = c; f[d] = std::max(h[d], f[c] + 1e-4f); q.push({f[d], d});
        }
    }
    return f;
}
// real stream-power erosion (implicit, FastScape style): uplift 'up' m per step, slopes no steeper than 'cap', soil creep. Used for the map and as reference
static const float K = 0.1f;
static Grid simulate(Grid h, const Grid& up, int N, float dx, int steps, float cap, float creep, float jitter) {
    std::mt19937 rng(1); std::uniform_real_distribution<float> U(0, jitter);
    for (auto& v : h) v += U(rng);
    for (int s = 0; s < steps; s++) {
        std::vector<int> ord, to; Grid f = flood(h, N, &ord, &to); std::vector<float> A(N * N, dx * dx);
        for (int c = 0; c < N * N; c++) {     // steepest neighbour on the filled surface
            int x = c % N, y = c / N; if (to[c] < 0) continue; float best = 0;
            for (int j = -1; j < 2; j++) for (int i = -1; i < 2; i++) { int X = x + i, Y = y + j; if ((!i && !j) || X < 0 || Y < 0 || X >= N || Y >= N) continue;
                float g = (f[c] - f[Y * N + X]) / (i && j ? 1.414f : 1.f); if (g > best) { best = g; to[c] = Y * N + X; } }
        }
        std::sort(ord.begin(), ord.end(), [&](int a, int b) { return f[a] < f[b]; });
        for (int i = N * N - 1; i >= 0; i--) if (to[ord[i]] >= 0) A[to[ord[i]]] += A[ord[i]];
        for (int c : ord) { int d = to[c]; if (d < 0) continue; float D = (abs(c - d) == 1 || abs(c - d) == N) ? dx : dx * 1.414f, k = K * sqrtf(A[c]) / D;
            float v = h[c] + up[c]; h[c] = v > h[d] ? std::min((v + k * h[d]) / (1 + k), h[d] + cap * D) : v; }
        Grid o = h;
        for (int y = 1; y < N - 1; y++) for (int x = 1; x < N - 1; x++) { int c = y * N + x; h[c] += creep * (o[c - 1] + o[c + 1] + o[c - N] + o[c + N] - 4 * o[c]); }
    }
    return h;
}

static Grid upliftOf(Biome b, int N, float dx) {
    Grid u(N * N); Patch P = patchOf(b);
    #pragma omp parallel for
    for (int c = 0; c < N * N; c++) { D3 p = point(P, (c % N - N / 2) * dx, (c / N - N / 2) * dx); float q = rough(b, p, upAt(p), 1).h; u[c] = BASE[b].cut * 1000 * K * (b == Shores || b == Seabed ? smooth(-0.1f, 0.3f, q) : 0.25f + 0.9f * smooth(-0.5f, 0.5f, q)); }
    return u;
}
static void makeMap(Biome b) {
    if (BASE[b].cut <= 0 || !MAP[b].empty()) return;
    Grid u = upliftOf(b, MAPN, MAPDX), h(MAPN * MAPN); for (int i = 0; i < MAPN * MAPN; i++) h[i] = u[i] * 6;
    MAP[b] = simulate(h, u, MAPN, MAPDX, 400, 0.9f, 0.01f, BASE[b].cut * 700);
}
// the same uplift and rivers carried on at the fine grid: what the noise should look like
static Grid reference(Biome b, int N, float dx) { return simulate(fill("map", b, N, dx), upliftOf(b, N, dx), N, dx, 40, std::min(0.9f, 0.12f + 1.6f * BASE[b].cut), 0.08f, 1 + 30 * BASE[b].cut); }

// ---- renderer: ray-marched height field, cast shadows, hollow darkening, haze
struct Look { V3 low, high, rock, steep; float s0, s1; bool sea; };
static const Look LOOK[] = {
    {{.27f, .37f, .13f}, {.38f, .44f, .2f}, {.36f, .33f, .22f}, {.36f, .33f, .22f}, .35f, .8f, 0}, {{.24f, .31f, .13f}, {.42f, .39f, .24f}, {.38f, .36f, .31f}, {.38f, .36f, .31f}, .4f, .8f, 0},
    {{.3f, .33f, .22f}, {.9f, .92f, .96f}, {.36f, .34f, .33f}, {.33f, .31f, .3f}, .55f, .95f, 0}, {{.78f, .6f, .37f}, {.74f, .55f, .33f}, {.55f, .37f, .23f}, {.55f, .37f, .23f}, .2f, .5f, 0},
    {{.68f, .47f, .3f}, {.72f, .5f, .32f}, {.6f, .33f, .2f}, {.52f, .27f, .17f}, .2f, .55f, 0}, {{.38f, .36f, .22f}, {.48f, .46f, .33f}, {.42f, .4f, .35f}, {.4f, .38f, .33f}, .25f, .6f, 1},
    {{.86f, .9f, .95f}, {.93f, .95f, .98f}, {.6f, .75f, .87f}, {.5f, .68f, .84f}, .25f, .7f, 0}, {{.88f, .92f, .96f}, {.93f, .95f, .98f}, {.55f, .74f, .87f}, {.42f, .64f, .82f}, .1f, .4f, 0},
    {{.8f, .72f, .5f}, {.32f, .41f, .17f}, {.47f, .42f, .34f}, {.47f, .42f, .34f}, .3f, .6f, 1}, {{.4f, .39f, .3f}, {.62f, .64f, .62f}, {.36f, .35f, .34f}, {.33f, .32f, .32f}, .45f, .8f, 1},
    {{.28f, .34f, .36f}, {.42f, .47f, .46f}, {.25f, .3f, .33f}, {.23f, .27f, .3f}, .3f, .8f, 0}};
struct Scene {
    Grid h, ao; int N; float dx, lo, hi; Look k;
    float at(const Grid& g, float x, float y) const {
        float u = std::min(std::max(x / dx, 0.f), N - 1.01f), v = std::min(std::max(y / dx, 0.f), N - 1.01f); int i = (int)u, j = (int)v; u -= i; v -= j; const float* q = &g[j * N + i];
        return (q[0] * (1 - u) + q[1] * u) * (1 - v) + (q[N] * (1 - u) + q[N + 1] * u) * v;
    }
    V3 shade(float x, float y, V3 sun) const {
        float z = at(h, x, y); bool wet = k.sea && z < 0; float e = dx;
        V3 n = unit({at(h, x - e, y) - at(h, x + e, y), at(h, x, y - e) - at(h, x, y + e), 2 * e}); float slope = sqrtf(1 / (n.z * n.z) - 1);
        float t = k.sea ? smooth(4, std::max(60.f, hi * 0.3f), z) : smooth(mix(lo, hi, .3f), mix(lo, hi, .8f), z);
        V3 c = k.low * (1 - t) + k.high * t; float q = smooth(k.s0, k.s1, slope); c = c * (1 - q) + (k.rock * (1 - q) + k.steep * q) * q;
        if (wet) { float d = expf(z / 14); c = c * (d * .55f) + V3{.03f, .12f, .19f} * (1 - d); n = {0, 0, 1}; z = 0; }
        float sh = 1; for (float s = 2 * dx; s < 14000 && z + s * sun.z < hi; s += std::max(dx, s * 0.03f)) sh = std::min(sh, clamp01(1 + (z + s * sun.z - at(h, x + s * sun.x, y + s * sun.y)) / (s * 0.02f)));
        float occ = wet ? 1 : clamp01(1 + (z - at(ao, x, y)) / (dx * 14)), amb = 0.32f * (0.55f + 0.45f * occ);
        return c * (std::max(0.f, dot(n, sun)) * sh * 1.35f) + V3{c.x * amb * .85f, c.y * amb, c.z * amb * 1.25f};
    }
};
static void save(const std::string& f, const std::vector<V3>& im, int w, int h) {
    FILE* o = fopen(f.c_str(), "wb"); fprintf(o, "P6 %d %d 255\n", w, h);
    for (auto& c : im) for (float v : {c.x, c.y, c.z}) fputc((int)(255 * powf(clamp01(v), 1 / 1.6f)), o);
    fclose(o);
}
static void render(const std::string& out, Grid g, int N, float dx, Biome b) {
    Scene S; S.h = g; S.N = N; S.dx = dx; S.k = LOOK[b]; S.ao = g;
    int r = std::max(2, (int)(300 / dx)); Grid t(N * N);
    for (int pass = 0; pass < 2; pass++) for (int ax = 0; ax < 2; ax++) { int s = ax ? N : 1;
        #pragma omp parallel for
        for (int l = 0; l < N; l++) { double a = 0; auto id = [&](int i) { i = std::min(N - 1, std::max(0, i)); return ax ? i * N + l : l * N + i; };
            for (int i = -r; i <= r; i++) a += S.ao[id(i)]; for (int i = 0; i < N; i++) { t[id(i)] = a / (2 * r + 1); a += S.ao[id(i + r + 1)] - S.ao[id(i - r)]; } }
        S.ao.swap(t); (void)s; }
    S.lo = *std::min_element(g.begin(), g.end()); S.hi = *std::max_element(g.begin(), g.end());
    float rel = S.hi - S.lo, W = N * dx; V3 sun = unit({-0.75f, 0.45f, b == Mountains || b == ColdShores || b == Badlands ? 0.5f : b == Highlands ? 0.4f : 0.27f});
    int M = 900; std::vector<V3> top(M * M);
    #pragma omp parallel for schedule(dynamic, 8)
    for (int j = 0; j < M; j++) for (int i = 0; i < M; i++) top[j * M + i] = S.shade((i + .5f) / M * W, (1 - (j + .5f) / M) * W, sun);
    save(out + "_top.ppm", top, M, M);
    int w = 1280, hh = 640; std::vector<V3> im(w * hh); float cx = W * 0.5f, cy = W * 0.06f, up = 0;
    for (float y = cy - 1500; y < cy + 3500; y += dx) for (float x = cx - 1500; x < cx + 1500; x += dx) up = std::max(up, S.at(S.h, x, y));
    float cz = up + 350 + rel * 0.22f, pitch = -0.17f - 0.00002f * rel; V3 F{0, cosf(pitch), sinf(pitch)}, U{0, -sinf(pitch), cosf(pitch)};
    #pragma omp parallel for schedule(dynamic, 4)
    for (int j = 0; j < hh; j++) for (int i = 0; i < w; i++) {
        V3 d = unit(F + V3{1, 0, 0} * ((i + .5f - w / 2) / (w * 0.95f)) + U * ((hh / 2 - j - .5f) / (w * 0.95f))); float s = 50, z = 0; bool hit = false; float x = 0, y = 0, last = s;
        auto ground = [&](float X, float Y) { float q = S.at(S.h, X, Y); return S.k.sea ? std::max(q, 0.f) : q; };
        while (s < W * 1.2f) { x = cx + d.x * s; y = cy + d.y * s; z = cz + d.z * s; if (x < 0 || x > W || y > W || (d.z > 0 && z > S.hi)) break; float gap = z - ground(x, y); if (gap < 0) { hit = true; break; } last = s; s += std::max(dx * 0.4f, std::max(gap * 0.3f, s * 0.0012f)); }
        V3 sky = V3{.62f, .72f, .84f} * (1 - clamp01(d.z * 3)) + V3{.3f, .47f, .72f} * clamp01(d.z * 3), c = sky;
        if (hit) { float a = last, e = s; for (int q = 0; q < 8; q++) { float m = (a + e) / 2; if (cz + d.z * m < ground(cx + d.x * m, cy + d.y * m)) e = m; else a = m; } s = e; c = S.shade(cx + d.x * s, cy + d.y * s, sun); float f = 1 - expf(-s / 60000); c = c * (1 - f) + sky * f; }
        im[j * w + i] = c;
    }
    save(out + "_view.ppm", im, w, hh);
}

int main(int c, char** v) {
    std::string cmd = v[1];
    if (cmd == "render") {
        std::string algo = v[3]; Biome b = Grasslands; for (int i = 0; i < NBIOME; i++) if (!strcmp(v[4], NAMES[i])) b = (Biome)i;
        float km = c > 5 ? atof(v[5]) : 40, dx = c > 6 ? atof(v[6]) : 20; int N = (int)(km * 1000 / dx);
        makeMap(b); Grid g = algo == "sim" ? reference(b, N, dx) : fill(algo, b, N, dx);
        render(v[2], g, N, dx, b);
    } else if (cmd == "stats") {       // on a 38 m grid = Kerbin's finest PQS vertices
        int N = 1024; float dx = 38;
        printf("%-11s %-7s %9s %12s %10s %10s\n", "biome", "algo", "relief m", "slope mean", "p99", "hollow m");
        #pragma omp parallel for
        for (int b = 0; b < NBIOME; b++) makeMap((Biome)b);
        for (int b = 0; b < NBIOME; b++) for (std::string a : {"map", "stock", "damped", "new", "sim"}) {
            if (a == "sim" && BASE[b].cut <= 0) continue;
            Grid g = a == "sim" ? reference((Biome)b, N, dx) : fill(a, (Biome)b, N, dx), f = flood(g, N); double d = 0, s = 0; std::vector<float> sl;
            for (int y = 1; y < N - 1; y++) for (int x = 1; x < N - 1; x++) { int k = y * N + x; d += f[k] - g[k]; float q = hypotf(g[k + 1] - g[k - 1], g[k + N] - g[k - N]) / (2 * dx); s += q; sl.push_back(q); }
            std::nth_element(sl.begin(), sl.begin() + sl.size() * 99 / 100, sl.end());
            printf("%-11s %-7s %9.0f %12.3f %10.2f %10.2f\n", NAMES[b], a.c_str(), *std::max_element(g.begin(), g.end()) - *std::min_element(g.begin(), g.end()), s / sl.size(), sl[sl.size() * 99 / 100], d / sl.size());
        }
    } else if (cmd == "bench") {       // one core
        int n = 200000; std::vector<D3> p(n); Patch P = patchAt(23, 40); std::mt19937 rng(3); std::uniform_real_distribution<double> U(-3e5, 3e5); for (auto& q : p) q = point(P, U(rng), U(rng));
        auto T = [&](const char* name, auto f) { double best = 1e9; volatile float sink = 0; for (int r = 0; r < 7; r++) { auto t = std::chrono::steady_clock::now(); float s = 0; asm volatile("" : : "r"(p.data()) : "memory"); for (auto& q : p) s += f(q); sink = sink + s; asm volatile("" : : : "memory"); best = std::min(best, std::chrono::duration<double>(std::chrono::steady_clock::now() - t).count()); } printf("%-34s %7.0f ns/vertex\n", name, best / n * 1e9); };
        V3 n0 = P.n;
        T("one gradient-noise octave (simplex)", [&](D3 q) { return noise(q, 900, 5).h; });
        T("one libnoise-style octave", [&](D3 q) { return (float)perlin(q.x / 900, q.y / 900, q.z / 900, 5); });
        T("one stripe octave", [&](D3 q) { return stripes(q, 900, P.e, 5).c; });
        T("current Kerbin stack (45 octaves)", [&](D3 q) { return stock(q, 100); });
        T("damped fbm, 7 octaves", [&](D3 q) { return damped(q, n0, {0, {0, 0, 0}}, 5000, 7, 100, 5).h; });
        std::vector<float> out(n);
        auto B = [&](auto tag) {     // each recipe compiled for itself, so its loop can vectorise; then checked against single calls
            constexpr Biome b = decltype(tag)::value; double best = 1e9; const D3* q = p.data(); float* o = out.data();
            for (int r = 0; r < 7; r++) { auto t = std::chrono::steady_clock::now();
                #pragma GCC ivdep
                for (int i = 0; i < n; i++) o[i] = biome(b, q[i], n0, {100, P.e * 0.08f}).h;
                asm volatile("" : : "r"(o) : "memory"); best = std::min(best, std::chrono::duration<double>(std::chrono::steady_clock::now() - t).count()); }
            float d = 0; for (int i = 0; i < n; i += 97) { volatile double x = q[i].x; d = std::max(d, fabsf(o[i] - biome(b, {x, q[i].y, q[i].z}, n0, {100, P.e * 0.08f}).h)); }
            printf("%-34s %7.0f ns/vertex   (max difference from single calls %.4f m)\n", NAMES[b], best / n * 1e9, d);
        };
#define ONE(X) B(std::integral_constant<Biome, X>())
        ONE(Grasslands); ONE(Highlands); ONE(Mountains); ONE(Deserts); ONE(Badlands); ONE(Tundra); ONE(IceCaps); ONE(IceShelf); ONE(Shores); ONE(ColdShores); ONE(Seabed);
    }
}
