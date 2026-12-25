// Rivers of a whole planet carve their own network: stream power erosion on a longitude-latitude grid (row 0 = north, columns wrap), water from simulated rain.
//   rivers W H R STEPS DIR   R planet radius, m. Reads DIR/{h,up,run,hard,sea}.f32: height m; slope a stream draining 1 km2 keeps (uplift); runoff m a year; how easily rock wears; sea > .5
//   writes DIR/{h,water,basin,top}.f32 (water km2 x m a year = million m3, basin km2, highest point of the basin m; eff: basin as the erosion counts it) and to.i32 (the cell each cell drains to, -1 sea). Sea cells hold what reaches them.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <queue>
#include <string>
#include <vector>
typedef std::vector<float> G;
static const float CONC = .58f, WET = .30f;      // slope falls with drained area to CONC. Rain counts little (WET): plants hold wet ground, on Earth rainy land is as hilly as dry land
static inline float wander(unsigned c, unsigned k) { unsigned h = c * 2654435761u ^ (k + 1) * 40503u * 2246822519u; h ^= h >> 15; h *= 0x7feb352du; h ^= h >> 14; return .45f + 1.1f * (h >> 8) * (1.f / 16777216); }
int main(int, char** v) {
    int W = atoi(v[1]), H = atoi(v[2]), S = atoi(v[4]); double R = atof(v[3]); std::string D = v[5]; size_t M = (size_t)W * H;
    auto io = [&](const char* k, void* p, const char* m) { FILE* f = fopen((D + "/" + k).c_str(), m); size_t n = !f ? 0 : *m == 'r' ? fread(p, 4, M, f) : fwrite(p, 4, M, f); if (n != M) { fprintf(stderr, "rivers: %s failed\n", k); exit(1); } fclose(f); };
    G h(M), up(M), run(M), hard(M), sea(M), f(M), A(M), Q(M), E(M), top(M); std::vector<int> to(M), order; order.reserve(M); std::vector<char> seen(M);
    io("h.f32", h.data(), "rb"); io("up.f32", up.data(), "rb"); io("run.f32", run.data(), "rb"); io("hard.f32", hard.data(), "rb"); io("sea.f32", sea.data(), "rb");
    float dy = M_PI * R / H; G dx(H), cell(H); for (int y = 0; y < H; y++) { float c = std::max(.03, cos((.5 - (y + .5) / H) * M_PI)); dx[y] = dy * c; cell[y] = dx[y] * dy * 1e-6f; }
    typedef std::pair<float, int> P;
    for (int s = 0; s <= S; s++) {
        std::fill(seen.begin(), seen.end(), 0); std::fill(to.begin(), to.end(), -1); order.clear(); std::priority_queue<P, std::vector<P>, std::greater<P>> q;
        for (size_t c = 0; c < M; c++) if (sea[c] > .5f) { seen[c] = 1; f[c] = h[c] = 0; }
        auto each = [&](int c, auto fn) { int x = c % W, y = c / W; for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { int Y = y + j; if ((!i && !j) || Y < 0 || Y >= H) continue; int X = x + i; X = X < 0 ? X + W : X >= W ? X - W : X; fn(Y * W + X, hypotf(i * dx[y], j * dy), (j + 1) * 3 + i + 1); } };
        for (size_t c = 0; c < M; c++) if (seen[c]) { bool edge = false; each(c, [&](int d, float, int) { edge |= !seen[d]; }); if (edge) q.push({0.f, (int)c}); }
        while (!q.empty()) { int c = q.top().second; q.pop(); if (sea[c] <= .5f) order.push_back(c);
            each(c, [&](int d, float, int k) { if (seen[d]) return; seen[d] = 1; to[d] = c; f[d] = std::max(h[d], f[c] + .02f * wander(d, k)); q.push({f[d], d}); }); }
        #pragma omp parallel for schedule(static)
        for (int c = 0; c < (int)M; c++) { if (to[c] < 0) continue; float best = 0; each(c, [&](int d, float L, int k) { float g = (f[c] - f[d]) / L * wander(c, k); if (g > best) { best = g; to[c] = d; } }); }
        for (size_t c = 0; c < M; c++) { bool l = sea[c] <= .5f; A[c] = l ? cell[c / W] : 0; Q[c] = l ? cell[c / W] * run[c] : 0; E[c] = l ? cell[c / W] * powf(2 * run[c] + .04f, WET) : 0; top[c] = l ? h[c] : 0; }
        for (size_t i = order.size(); i--;) { int c = order[i], d = to[c]; if (d < 0) continue; A[d] += A[c]; Q[d] += Q[c]; E[d] += E[c]; top[d] = std::max(top[d], top[c]); }
        if (s == S) break;
        for (int c : order) { int d = to[c]; if (d < 0) continue; int y = c / W, ex = abs(c % W - d % W); ex = std::min(ex, 1); float L = hypotf(ex * dx[y], (d / W != y) * dy), k = 100 * hard[c] * powf(E[c], CONC) / L, z = h[c] + up[c] * 100; h[c] = z > h[d] ? (z + k * h[d]) / (1 + k) : z; }
    }
    io("h.f32", h.data(), "wb"); io("water.f32", Q.data(), "wb"); io("basin.f32", A.data(), "wb"); io("top.f32", top.data(), "wb"); io("eff.f32", E.data(), "wb"); io("to.i32", to.data(), "wb");
}
