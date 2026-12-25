// River erosion on a flat grid with a sea: implicit stream power (FastScape) on a flooded surface, slope limit and soil creep per cell, then valley floors.
//   erode N DX STEPS DIR     reads DIR/{h,up,cap,creep,soft,sea}.f32 (N x N floats, row 0 = south), writes DIR/{h,area}.f32
// up = m per step; soft = multiplier on erodibility; sea > 0.5 = held at its height, everything drains there (the grid's edges are walls).
// erode N DX floors DIR    reads h, area, floorw (half width of the valley floor, m): planes flat floors along the rivers. Writes h
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <queue>
#include <string>
#include <vector>
typedef std::vector<float> Grid;
static int N; static float DX; static std::string DIR;
static Grid load(const char* k) { Grid g((size_t)N * N); FILE* f = fopen((DIR + "/" + k + ".f32").c_str(), "rb"); if (!f || fread(g.data(), 4, g.size(), f) != g.size()) { fprintf(stderr, "cannot read %s\n", k); exit(1); } fclose(f); return g; }
static void store(const char* k, const Grid& g) { FILE* f = fopen((DIR + "/" + k + ".f32").c_str(), "wb"); fwrite(g.data(), 4, g.size(), f); fclose(f); }
static const float K = 0.1f, CONC = 0.58f;       // slope falls with drained area to this power. Real rivers 0.45-0.5: higher keeps the inland lower while the hills stay lively
// a fixed random factor per cell and direction, 0.5 .. 1.5: without it eight-way flow makes ruler-straight diagonal valleys
static inline float wander(unsigned c, unsigned k) { unsigned h = c * 2654435761u ^ (k + 1) * 40503u * 2246822519u; h ^= h >> 15; h *= 0x7feb352du; h ^= h >> 14; return .5f + (h >> 8) * (1.f / 16777216); }
static const int OX[] = {1, -1, 0, 0, 1, 1, -1, -1}, OY[] = {0, 0, 1, -1, 1, -1, 1, -1};
struct Net { std::vector<int> order, to; std::vector<double> f; };
static void drain(const Grid& h, const Grid& sea, Net& n) {      // priority flood from the sea, then the steepest way down on the filled surface
    typedef std::pair<double, int> Q; std::priority_queue<Q, std::vector<Q>, std::greater<Q>> q; size_t M = h.size();
    n.order.clear(); n.to.assign(M, -1); n.f.assign(h.begin(), h.end()); std::vector<char> seen(M, 0);
    for (size_t c = 0; c < M; c++) if (sea[c] > .5f) seen[c] = 1;
    for (int y = 0; y < N; y++) for (int x = 0; x < N; x++) { int c = y * N + x; if (sea[c] <= .5f) continue;
        for (int k = 0; k < 8; k++) { int X = x + OX[k], Y = y + OY[k]; if (X >= 0 && Y >= 0 && X < N && Y < N && sea[Y * N + X] <= .5f) { q.push({n.f[c], c}); break; } } }
    while (!q.empty()) { int c = q.top().second; q.pop(); if (sea[c] <= .5f) n.order.push_back(c); int x = c % N, y = c / N;
        for (int k = 0; k < 8; k++) { int X = x + OX[k], Y = y + OY[k]; if (X < 0 || Y < 0 || X >= N || Y >= N) continue; int d = Y * N + X; if (seen[d]) continue;
            seen[d] = 1; n.to[d] = c; n.f[d] = std::max((double)h[d], n.f[c] + 1e-3); q.push({n.f[d], d}); } }
    #pragma omp parallel for
    for (int c = 0; c < (int)M; c++) { if (n.to[c] < 0) continue; int x = c % N, y = c / N; double best = 0;
        for (int k = 0; k < 8; k++) { int X = x + OX[k], Y = y + OY[k]; if (X < 0 || Y < 0 || X >= N || Y >= N) continue; int d = Y * N + X; double g = (n.f[c] - n.f[d]) / (k > 3 ? 1.41421 : 1) * wander(c, k); if (g > best) { best = g; n.to[c] = d; } } }
}
static Grid area(const Net& n) { Grid A(n.to.size(), DX * DX); for (size_t i = n.order.size(); i--;) A[n.to[n.order[i]]] += A[n.order[i]]; return A; }
int main(int, char** v) {
    N = atoi(v[1]); DX = atof(v[2]); DIR = v[4]; Grid h = load("h"), sea = load("sea"); Net n;
    if (!strcmp(v[3], "floors")) {
        Grid A = load("area"), W = load("floorw"), o = h;
        for (int y = 0; y < N; y++) for (int x = 0; x < N; x++) { int c = y * N + x; float w = W[c]; if (w < DX * .5f || sea[c] > .5f) continue; int r = (int)(2.2f * w / DX) + 1;
            for (int j = -r; j <= r; j++) for (int i = -r; i <= r; i++) { int X = x + i, Y = y + j; if (X < 0 || Y < 0 || X >= N || Y >= N) continue;
                float d = DX * hypotf(i, j), t = o[c] + .006f * d + .3f * std::max(0.f, d - w); float& q = h[Y * N + X]; if (t < q) q = t; } }
        store("h", h); return 0;
    }
    Grid up = load("up"), cap = load("cap"), creep = load("creep"), soft = load("soft"), A;
    for (int s = 0, S = atoi(v[3]); s < S; s++) {
        drain(h, sea, n); A = area(n);
        for (int c : n.order) { int d = n.to[c]; float D = (abs(c - d) == 1 || abs(c - d) == N) ? DX : DX * 1.41421f, k = K * 1000 * soft[c] * powf(A[c] * 1e-6f, CONC) / D, z = h[c] + up[c];
            h[c] = z > h[d] ? std::min((z + k * h[d]) / (1 + k), h[d] + cap[c] * D) : z; }
        Grid o = h;
        #pragma omp parallel for
        for (int y = 1; y < N - 1; y++) for (int x = 1; x < N - 1; x++) { int c = y * N + x; if (sea[c] <= .5f) h[c] += creep[c] * (o[c - 1] + o[c + 1] + o[c - N] + o[c + N] - 4 * o[c]); }
    }
    drain(h, sea, n); store("h", h); store("area", area(n));
}
