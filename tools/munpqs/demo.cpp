// Standalone viewer, statistics and cost meter for the Mun's fine ground. Build and run through demo.py.
//   demo MAP top OUT LAT LON KM LAYER [SUN]            straight down, Sun low in the west
//   demo MAP view OUT LAT LON HEADING ALT_M LAYER [SUN] what a pilot sees ALT_M above the ground
//   demo MAP stats [LAYER] | bench | seams
//   demo MAP points IN OUT                             unit vectors (3 doubles each) -> height (double) and colour (4 floats) each, as the game's DLL gives them
//   demo MAP orbit OUT W S                             the whole ground, layer included, averaged over S x S points per pixel -> OUT.h32, OUT.rgba in MiniBake's layout
// LAYER: 0 = the map alone, 1 = with the fine ground; for comparison the game's own crater mod: 2 = as in the live Mun (TPR), 3 = as in stock. SUN = degrees above the horizon.
#include "craterLayer.h"
#include "stockCraters.h"
#include "munMap.h"
#include <vector>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <string>
#include <chrono>
#include <random>
using namespace mun;
static const double PI = 3.14159265358979;
static const float VERTEX = 12.8f;                    // m between PQS vertices at level 12, taking 15 cells per quad side

struct Map : Base { std::vector<char> file;
    bool load(const char* f) { FILE* i = fopen(f, "rb"); if (!i) return false; fseek(i, 0, SEEK_END); file.resize(ftell(i)); rewind(i); bool ok = fread(file.data(), 1, file.size(), i) == file.size(); fclose(i); return ok && open(file.data()) && file.size() == 16 + (size_t)w * h * 6; }
    void at(V3 n, Ground& G, float& tone) const { D3 d{n.x, n.y, n.z}; Look l; Base::at(&d, &G, &l, 1); tone = (l.r + l.g + l.b) / 3; } };
static Map MAP;
struct Patch { V3 n, e, N; };
static Patch patchAt(double lat, double lon) { double a = lat * PI / 180, o = lon * PI / 180;
    return {{(float)(cos(a) * cos(o)), (float)sin(a), (float)(cos(a) * sin(o))}, {(float)-sin(o), 0, (float)cos(o)}, {(float)(-sin(a) * cos(o)), (float)cos(a), (float)(-sin(a) * sin(o))}}; }
static D3 point(const Patch& P, double x, double y) { double r = hypot(x, y) / RADIUS, s = r > 1e-9 ? sin(r) / r : 1, c = cos(r) * RADIUS; x *= s; y *= s;
    double X = P.n.x * c + P.e.x * x + P.N.x * y, Y = P.n.y * c + P.e.y * x + P.N.y * y, Z = P.n.z * c + P.e.z * x + P.N.z * y, k = RADIUS / sqrt(X * X + Y * Y + Z * Z); return {X * k, Y * k, Z * k}; }
static void layerAt(int layer, const D3* p, const V3* n, const Ground* G, Fine* f, int c) { if (layer == 1) fineQuad(p, n, G, f, c); else if (layer) stockQuad(layer - 2, p, G, f, c); }
static V3 upAt(D3 p) { return unit({(float)(p.x / RADIUS), (float)(p.y / RADIUS), (float)(p.z / RADIUS)}); }

// ---- the ground round one spot, as nested grids: 12.8 m vertices near, coarser further out, as the game does it
struct Grid { int N; float dx; std::vector<float> h, t; };
struct Scene {
    std::vector<Grid> g; float top = -1e9;
    Scene(const Patch& P, int layer, float dx, int N, int levels) {
        for (int l = 0; l < levels; l++, dx *= 4) {
            Grid q{N, dx, std::vector<float>((size_t)N * N), std::vector<float>((size_t)N * N)};
            #pragma omp parallel for schedule(dynamic, 8)
            for (int b = 0; b < (N + 15) / 16 * ((N + 15) / 16); b++) {              // in quads of 16 x 16 vertices
                int c = 0, bx = b % ((N + 15) / 16) * 16, by = b / ((N + 15) / 16) * 16; D3 p[QUAD]; V3 n[QUAD]; Ground G[QUAD]; float tone[QUAD]; Fine f[QUAD] = {}; size_t at[QUAD]; double drop[QUAD];
                for (int j = by; j < std::min(N, by + 16); j++) for (int i = bx; i < std::min(N, bx + 16); i++, c++) { double x = (i - N / 2) * (double)dx, y = (j - N / 2) * (double)dx;
                    p[c] = point(P, x, y); n[c] = upAt(p[c]); MAP.at(n[c], G[c], tone[c]); at[c] = (size_t)j * N + i; drop[c] = (x * x + y * y) / (2 * RADIUS); }      // the horizon drops away
                layerAt(layer, p, n, G, f, c);
                for (int v = 0; v < c; v++) { q.h[at[v]] = G[v].h + f[v].h - (float)drop[v]; q.t[at[v]] = tone[v] + f[v].tone; }
            }
            for (float v : q.h) top = std::max(top, v);
            g.push_back(std::move(q));
        }
    }
    const Grid& pick(float x, float y) const { float m = std::max(fabsf(x), fabsf(y)); for (auto& q : g) if (m < (q.N / 2 - 3) * q.dx) return q; return g.back(); }
    static float read(const std::vector<float>& a, const Grid& q, float x, float y) {
        float u = std::min(std::max(x / q.dx + q.N / 2, 0.f), q.N - 1.01f), v = std::min(std::max(y / q.dx + q.N / 2, 0.f), q.N - 1.01f); int i = (int)u, j = (int)v; u -= i; v -= j; const float* c = &a[(size_t)j * q.N + i];
        return (c[0] * (1 - u) + c[1] * u) * (1 - v) + (c[q.N] * (1 - u) + c[q.N + 1] * u) * v; }
    float at(float x, float y) const { const Grid& q = pick(x, y); return read(q.h, q, x, y); }
    float reach() const { return (g.back().N / 2 - 4) * g.back().dx; }
    float shade(float x, float y, V3 sun) const {                 // matt dust: no highlight, black shadows, a trace of light from the ground around
        const Grid& q = pick(x, y); float z = read(q.h, q, x, y), e = q.dx;
        V3 n = unit({read(q.h, q, x - e, y) - read(q.h, q, x + e, y), read(q.h, q, x, y - e) - read(q.h, q, x, y + e), 2 * e}); float lit = std::max(0.f, dot(n, sun)), far = reach();
        if (lit > 0) for (float s = 1.5f * e; s < 60000; s += std::max(e * 0.7f, s * 0.025f)) { float X = x + s * sun.x, Y = y + s * sun.y, Z = z + s * sun.z; if (Z > top || std::max(fabsf(X), fabsf(Y)) > far) break;
            lit = std::min(lit, lit * clamp01(1.2f + (Z - at(X, Y)) / (s * 0.012f + 0.1f * e))); if (lit <= 0) break; }
        return read(q.t, q, x, y) / 255 * (lit * 1.55f + 0.035f);
    }
};
static void save(const std::string& f, const std::vector<float>& im, int w, int h, float gain) {
    FILE* o = fopen(f.c_str(), "wb"); fprintf(o, "P5 %d %d 255\n", w, h); for (float v : im) fputc((int)(255 * powf(clamp01(v * gain), 1 / 1.7f)), o); fclose(o); }
static V3 sunAt(float azimuth, float up) { float a = azimuth * PI / 180, u = up * PI / 180; return {cosf(u) * sinf(a), cosf(u) * cosf(a), sinf(u)}; }

static void top(const char* out, double lat, double lon, float km, int layer, float up) {
    int M = 900; float W = km * 1000, dx = std::max(VERTEX, W / 1800); int N = (int)(W / dx) + 40; Scene S(patchAt(lat, lon), layer, dx, N, 1); V3 sun = sunAt(280, up); std::vector<float> im(M * M);
    #pragma omp parallel for schedule(dynamic, 8)
    for (int j = 0; j < M; j++) for (int i = 0; i < M; i++) im[j * M + i] = S.shade(((i + .5f) / M - .5f) * W, (.5f - (j + .5f) / M) * W, sun);
    save(out, im, M, M, 0.55f / sinf(up * PI / 180 + 0.12f));
}
static void view(const char* out, double lat, double lon, float heading, float alt, int layer, float up) {
    int levels = alt > 3000 ? 4 : 3, w = 1400, h = 700; Scene S(patchAt(lat, lon), layer, VERTEX, 1800, levels);
    float a = heading * PI / 180, dip = sqrtf(2 * alt / RADIUS), pitch = -dip - 0.06f - 0.10f * smooth(50, 3000, alt), foc = w * 0.72f; V3 F{sinf(a) * cosf(pitch), cosf(a) * cosf(pitch), sinf(pitch)}, Rt{cosf(a), -sinf(a), 0}, U = cross(Rt, F);
    V3 sun = sunAt(heading + 100, up); float cz = S.at(0, 0) + alt, far = S.reach(); std::vector<float> im(w * h);
    #pragma omp parallel for schedule(dynamic, 4)
    for (int j = 0; j < h; j++) for (int i = 0; i < w; i++) {
        V3 d = unit(F + Rt * ((i + .5f - w / 2) / foc) + U * ((h / 2 - j - .5f) / foc)); float s = std::min(1.f, alt * 0.3f), last = 0, z; bool hit = false;
        while (true) { float x = d.x * s, y = d.y * s; z = cz + d.z * s; if ((d.z > 0 && z > S.top) || std::max(fabsf(x), fabsf(y)) > far) break; float gap = z - S.at(x, y); if (gap < 0) { hit = true; break; } last = s; s += std::max(std::max(0.3f, s * 0.0015f), gap * 0.35f); }
        if (!hit) { im[j * w + i] = 0; continue; }
        float lo = last, hi = s; for (int q = 0; q < 10; q++) { float m = (lo + hi) / 2; if (cz + d.z * m < S.at(d.x * m, d.y * m)) hi = m; else lo = m; }
        im[j * w + i] = S.shade(d.x * hi, d.y * hi, sun);
    }
    save(out, im, w, h, 0.55f / sinf(up * PI / 180 + 0.12f));
}

int main(int c, char** v) {
    if (c < 3 || !MAP.load(v[1])) { fprintf(stderr, "no map\n"); return 1; }
    std::string cmd = v[2]; auto A = [&](int i, double d) { return c > i ? atof(v[i]) : d; };
    if (cmd == "top") top(v[3], A(4, 0), A(5, 0), A(6, 20), A(7, 1), A(8, 20));
    else if (cmd == "view") view(v[3], A(4, 0), A(5, 0), A(6, 0), A(7, 500), A(8, 1), A(9, 22));
    else if (cmd == "points") {
        FILE* i = fopen(v[3], "rb"); fseek(i, 0, SEEK_END); size_t n = ftell(i) / 24; rewind(i); std::vector<double> d(n * 3), h(n); std::vector<float> c(n * 4); if (fread(d.data(), 24, n, i) != n) return 1; fclose(i);
        for (size_t o = 0; o < n; o += QUAD) ground(MAP, &d[3 * o], (int)std::min<size_t>(QUAD, n - o), &h[o], &c[4 * o]);
        FILE* f = fopen(v[4], "wb"); fwrite(h.data(), 8, n, f); fwrite(c.data(), 16, n, f); fclose(f);
    } else if (cmd == "orbit") {
        // pixel (x, y): longitude 90 - 360 x / W, latitude 180 y / H - 90 (south first), as Kittopia and MiniBake have it; the average is over the pixel round that point
        int W = (int)A(4, 4096), H = W / 2, s = (int)A(5, 4); std::vector<float> h((size_t)W * H); std::vector<uint8_t> c((size_t)W * H * 4);
        #pragma omp parallel for schedule(dynamic, 4)
        for (int y = 0; y < H; y++) for (int x = 0; x < W; x += 256 / (s * s)) { int per = 256 / (s * s), m = std::min(per, W - x) * s * s; double d[768], z[256] = {}; float q[1024];
            for (int i = 0; i < m; i++) { int k = i % (s * s); double lon = (90 - 360. / W * (x + i / (s * s) + (k % s + .5) / s - .5)) * PI / 180, lat = std::max(-90., std::min(90., 180. / H * (y + (k / s + .5) / s - .5) - 90)) * PI / 180; d[3 * i] = cos(lat) * cos(lon); d[3 * i + 1] = sin(lat); d[3 * i + 2] = cos(lat) * sin(lon); }
            ground(MAP, d, m, z, q);
            for (int i = 0; i < m / (s * s); i++) { double a = 0, b[3] = {0, 0, 0}; for (int k = i * s * s; k < (i + 1) * s * s; k++) { a += z[k]; for (int e = 0; e < 3; e++) b[e] += q[4 * k + e]; } size_t at = (size_t)y * W + x + i; h[at] = a / (s * s); for (int e = 0; e < 3; e++) c[4 * at + e] = (uint8_t)(255 * b[e] / (s * s) + .5); c[4 * at + 3] = 255; } }
        std::string o = v[3]; FILE* f = fopen((o + ".h32").c_str(), "wb"); fwrite(h.data(), 4, h.size(), f); fclose(f); f = fopen((o + ".rgba").c_str(), "wb"); fwrite(c.data(), 1, c.size(), f); fclose(f);
    } else if (cmd == "stats") {
        // random patches all over: what the layer adds on average, and how steep the ground is over several distances
        std::mt19937 rng(5); std::uniform_real_distribution<double> U(0, 1); const int NP = 240, N = 220; struct R { double sum = 0, sq = 0, tone = 0, lava = 0; long n = 0; std::vector<float> s[2][6]; }; std::vector<R> all(NP);
        std::vector<Patch> P; for (int i = 0; i < NP; i++) P.push_back(patchAt(asin(2 * U(rng) - 1) * 180 / PI, U(rng) * 360 - 180));
        #pragma omp parallel for schedule(dynamic)
        for (int i = 0; i < NP; i++) { std::vector<float> h[2]; h[0].resize(N * N); h[1].resize(N * N); R& r = all[i];
            for (int y = 0; y < N; y++) for (int x = 0; x < N; x++) { D3 p = point(P[i], (x - N / 2) * 17.0, (y - N / 2) * 17.0); V3 n = upAt(p); Ground G; float t; MAP.at(n, G, t); Fine f = {}; layerAt((int)A(3, 1), &p, &n, &G, &f, 1);
                r.sum += f.h; r.sq += f.h * f.h; r.tone += f.tone; r.lava += G.lava; r.n++; h[0][y * N + x] = G.h; h[1][y * N + x] = G.h + f.h; }
            for (int l = 0; l < 2; l++) for (int k = 0; k < 6; k++) { int b = 1 << k; for (int y = 0; y + b < N; y += 3) for (int x = 0; x + b < N; x += 3) { float a = h[l][y * N + x]; r.s[l][k].push_back(hypotf(h[l][y * N + x + b] - a, h[l][(y + b) * N + x] - a) / (17.f * b)); } } }
        for (int kind = 0; kind < 2; kind++) { double sum = 0, sq = 0, tone = 0; long n = 0; int np = 0; std::vector<float> s[2][6]; std::vector<double> means;
            for (auto& r : all) { double lava = r.lava / r.n; if (kind ? lava < 0.9 : lava > 0.1) continue; np++; sum += r.sum; sq += r.sq; tone += r.tone; n += r.n; means.push_back(r.sum / r.n); for (int l = 0; l < 2; l++) for (int k = 0; k < 6; k++) s[l][k].insert(s[l][k].end(), r.s[l][k].begin(), r.s[l][k].end()); }
            printf("%s: %d patches; layer mean %.1f m, rms %.1f m, brightness %+.2f\n", kind ? "lava" : "land", np, sum / n, sqrt(sq / n), tone / n);
            for (int l = 0; l < 2; l++) { printf("  %-10s slope over", l ? "with layer" : "map alone"); for (int k = 0; k < 6; k++) { auto& q = s[l][k]; auto pc = [&](double f) { auto m = q.begin() + (long)(q.size() * f); std::nth_element(q.begin(), m, q.end()); return atan(*m) * 180 / PI; }; double m = pc(.5), t = pc(.99); printf("  %dm: %.1f (99%%: %.0f)", 17 << k, m, t); } printf("\n"); } }
    } else if (cmd == "seams") {
        // along random great circles, and hugging cube edges and corners: the layer must be as continuous there as anywhere. A true jump stays when the step shrinks; a steep place does not
        std::mt19937 rng(3); std::normal_distribution<double> G; std::uniform_real_distribution<double> U(-1, 1); const char* names[3] = {"anywhere", "cube edges", "cube corners"};
        for (int kind = 0; kind < 3; kind++) { float w = 0, tiny = 0;
            #pragma omp parallel for reduction(max : w, tiny) firstprivate(rng, G, U)
            for (int t = 0; t < 16; t++) { rng.seed(100 * kind + t); G.reset(); for (int i = 0; i < 100000; i++) { double x, y, z; if (kind == 0) { x = G(rng); y = G(rng); z = G(rng); } else { x = 1; y = 1 + U(rng) * 1e-6; z = kind == 1 ? U(rng) : 1 + U(rng) * 2e-3; if (kind == 2) y = 1 + U(rng) * 2e-3; if (i & 1) std::swap(x, z); if (i & 2) x = -x; if (i & 4) y = -y; if (i & 8) std::swap(y, z); }
                double a = G(rng), b = G(rng), e = G(rng); auto at = [&](double s) { double k = RADIUS / sqrt(x * x + y * y + z * z), X = x * k + s * a, Y = y * k + s * b, Z = z * k + s * e, q = RADIUS / sqrt(X * X + Y * Y + Z * Z); D3 p{X * q, Y * q, Z * q}; Ground g{0, {0, 0, 0}, (float)(t & 1)}; return fine(p, upAt(p), g).h; };
                double l = sqrt(a * a + b * b + e * e); float h0 = at(0); w = std::max(w, fabsf(h0 - at(0.5 / l))); tiny = std::max(tiny, fabsf(h0 - at(0.01 / l))); } } printf("%-13s largest height change over 0.5 m: %.2f m, over 1 cm: %.3f m\n", names[kind], w, tiny); }
        // cells must be wide enough that a crater stays within half of one
        double least = 9; for (int i = 0; i < 400; i++) for (int j = 0; j < 400; j++) { int N = CELLS0; double u = i / 200.0 - 1, q = j / 200.0 - 1, e = 1.0 / N; D3 a = pointOn(0, u, q), b = pointOn(0, u + e, q), d = pointOn(0, u, q + e); double p[3] = {b.x - a.x, b.y - a.y, b.z - a.z}, r[3] = {d.x - a.x, d.y - a.y, d.z - a.z};
            double pp = 0, rr = 0, pr = 0; for (int k = 0; k < 3; k++) { pp += p[k] * p[k]; rr += r[k] * r[k]; pr += p[k] * r[k]; } double area = sqrt(pp * rr - pr * pr); least = std::min(least, std::min(area / sqrt(pp), area / sqrt(rr)) * 2 / 2); }
        printf("half a cell is at least %.0f m, a crater reaches at most %.0f m\n", least * RADIUS, REACH * D0);
    } else if (cmd == "bench") {
        int q = 4000; std::mt19937 rng(3); std::uniform_real_distribution<double> U(0, 1); std::vector<D3> p; std::vector<V3> n; std::vector<Ground> g;       // whole quads of 15 x 15 cells, as the game asks for them
        for (int i = 0; i < q / 4; i++) { Patch P = patchAt(asin(2 * U(rng) - 1) * 180 / PI, U(rng) * 360 - 180); for (int y = 0; y < 16; y++) for (int x = 0; x < 16; x++) { D3 r = point(P, x * VERTEX, y * VERTEX); V3 u = upAt(r); Ground G; float t; MAP.at(u, G, t); p.push_back(r); n.push_back(u); g.push_back(G); } }
        auto T = [&](const char* name, auto f) { double best = 1e9; volatile float sink = 0; for (int r = 0; r < 5; r++) { auto t = std::chrono::steady_clock::now(); float s = 0; for (size_t i = 0; i < p.size(); i++) s += f(i); sink = sink + s; best = std::min(best, std::chrono::duration<double>(std::chrono::steady_clock::now() - t).count()); } printf("%-34s %6.0f ns/vertex, one core\n", name, best / p.size() * 1e9); };
        T("one gradient-noise octave", [&](size_t i) { return noise(p[i], 900, 5).h; });
        T("map lookup (cubic, 4 x 4)", [&](size_t i) { Ground G; float t; MAP.at(n[i], G, t); return G.h; });
        T("fine ground, vertex by vertex", [&](size_t i) { return fine(p[i], n[i], g[i]).h; });
        float worst = 0; for (int level = 12; level >= 4; level -= 2) {           // whole quads, small ones and large ones
            float dx = VERTEX * (1 << (12 - level)); std::vector<D3> P; std::vector<V3> Q; std::vector<Ground> W; for (int i = 0; i < q / 4; i++) { Patch A = patchAt(asin(2 * U(rng) - 1) * 180 / PI, U(rng) * 360 - 180);
                for (int y = 0; y < 16; y++) for (int x = 0; x < 16; x++) { D3 r = point(A, x * dx, y * dx); V3 u = upAt(r); Ground G; float t; MAP.at(u, G, t); P.push_back(r); Q.push_back(u); W.push_back(G); } }
            std::vector<Fine> f(P.size()); double best = 1e9; for (int r = 0; r < 5; r++) { auto t = std::chrono::steady_clock::now(); for (size_t i = 0; i < P.size(); i += 256) fineQuad(&P[i], &Q[i], &W[i], &f[i], 256); best = std::min(best, std::chrono::duration<double>(std::chrono::steady_clock::now() - t).count()); }
            for (size_t i = 0; i < P.size(); i += 37) worst = std::max(worst, fabsf(f[i].h - fine(P[i], Q[i], W[i]).h));
            printf("fine ground, quads of level %-2d      %6.0f ns/vertex\n", level, best / P.size() * 1e9); }
        T("game's crater mod, live (3 layers)", [&](size_t i) { return stockAt(0, p[i], 1); });
        T("game's crater mod, stock (2 layers)", [&](size_t i) { return stockAt(1, p[i], 1); });
        printf("largest difference between the two ways: %.5f m\n", worst);
    }
}
