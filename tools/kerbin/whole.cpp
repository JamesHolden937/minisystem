// Erosion of the whole planet on a longitude-latitude grid (row 0 = north, columns wrap), up to 16384 x 8192.
//   whole W H R ROUNDS KEEP DIR        R planet radius, m. Every round finds the way of all water anew (priority flood from sea and river beds), then wears the land down KEEP times along it.
//   reads DIR/{h,up,run,hard,cap,hold}.f32: height m; slope of a stream draining 1 km2; runoff m a year; how easily rock wears; steepest slope; hold: < -.5 free land, else held at this height (0 = sea or river water)
//   writes DIR/{h,area}.f32 (area: drained km2, wet land counting a little more than dry: as WET in rivers.cpp)
//   whole W H R floors DIR             reads h, area, hold, floorw (half width of the valley floor, m): planes flat floors along the rivers, writes h
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <queue>
#include <string>
#include <vector>
typedef std::vector<float> G;
static const float CONC = .58f;
static inline float wander(unsigned c, unsigned k) { unsigned h = c * 2654435761u ^ (k + 1) * 40503u * 2246822519u; h ^= h >> 15; h *= 0x7feb352du; h ^= h >> 14; return .5f + (h >> 8) * (1.f / 16777216); }
int main(int n, char** v) {
    int W = atoi(v[1]), H = atoi(v[2]); double R = atof(v[3]); bool fl = !strcmp(v[4], "floors"); std::string D = v[n - 1]; size_t M = (size_t)W * H;
    auto load = [&](const char* k) { G g(M); FILE* f = fopen((D + "/" + k + ".f32").c_str(), "rb"); if (!f || fread(g.data(), 4, M, f) != M) { fprintf(stderr, "whole: cannot read %s\n", k); exit(1); } fclose(f); return g; };
    auto store = [&](const char* k, const G& g) { FILE* f = fopen((D + "/" + k + ".f32").c_str(), "wb"); if (!f || fwrite(g.data(), 4, M, f) != M) { fprintf(stderr, "whole: cannot write %s\n", k); exit(1); } fclose(f); };
    float dy = M_PI * R / H; G dx(H); for (int y = 0; y < H; y++) dx[y] = dy * std::max(.03, cos((.5 - (y + .5) / H) * M_PI));
    G h = load("h"), hold = load("hold");
    if (fl) {
        G A = load("area"), w = load("floorw"), o = h;
        #pragma omp parallel for schedule(dynamic, 4)
        for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) { size_t c = (size_t)y * W + x; float q = w[c]; if (q < dy * .5f) continue; int ry = (int)(2.2f * q / dy) + 1, rx = std::min((int)(2.2f * q / dx[y]) + 1, W / 4);
            for (int j = -ry; j <= ry; j++) { int Y = y + j; if (Y < 0 || Y >= H) continue; for (int i = -rx; i <= rx; i++) { int X = (x + i + W) % W; float d = hypotf(i * dx[y], j * dy), t = o[c] + .006f * d + .3f * std::max(0.f, d - q); float& z = h[(size_t)Y * W + X]; if (t < z) z = t; } } }
        store("h", h); return 0;
    }
    int rounds = atoi(v[4]), keep = atoi(v[5]); G up = load("up"), run = load("run"), hard = load("hard"), cap = load("cap"), A(M); std::vector<int> to(M), order; std::vector<unsigned char> seen(M);
    size_t land = 0; for (size_t c = 0; c < M; c++) land += hold[c] < -.5f; order.reserve(land);
    auto side = [&](int c, int k, int& d, float& L) { int x = c % W, y = c / W, i = k % 3 - 1, j = k / 3 - 1, Y = y + j; if (Y < 0 || Y >= H) return false; int X = x + i; X = X < 0 ? X + W : X >= W ? X - W : X; d = Y * W + X; L = i && j ? hypotf(dx[y], dy) : i ? dx[y] : dy; return true; };
    typedef std::pair<float, int> P;
    for (int s = 0; s <= rounds; s++) {
        { G f(M); std::priority_queue<P, std::vector<P>, std::greater<P>> q; std::queue<int> pit; order.clear();
            for (size_t c = 0; c < M; c++) { seen[c] = hold[c] > -.5f; to[c] = -1; if (seen[c]) f[c] = h[c] = hold[c]; }
            int d; float L; for (size_t c = 0; c < M; c++) if (hold[c] > -.5f) for (int k = 0; k < 9; k++) if (k != 4 && side(c, k, d, L) && !seen[d]) { q.push({f[c], (int)c}); break; }
            while (!q.empty() || !pit.empty()) { int c; if (!pit.empty()) { c = pit.front(); pit.pop(); } else { c = q.top().second; q.pop(); } if (hold[c] < -.5f) order.push_back(c);
                for (int k = 0; k < 9; k++) if (k != 4 && side(c, k, d, L) && !seen[d]) { seen[d] = 1; to[d] = c; float low = f[c] + .004f * wander(d, k); if (h[d] <= low) { f[d] = low; seen[d] = 2; pit.push(d); } else { f[d] = h[d]; q.push({f[d], d}); } } }
            #pragma omp parallel for schedule(static)
            for (long c = 0; c < (long)M; c++) { if (to[c] < 0 || seen[c] == 2) continue; float best = 0, L; int d; for (int k = 0; k < 9; k++) if (k != 4 && side(c, k, d, L)) { float g = (f[c] - f[d]) / L * wander(c, k); if (g > best) { best = g; to[c] = d; } } } }
        // the steepest way can lead to a cell that comes later in the flood's order only if it were higher, which it is not: the order stays good
        #pragma omp parallel for schedule(static)
        for (long c = 0; c < (long)M; c++) { float a = dx[c / W] * dy * 1e-6f; A[c] = hold[c] < -.5f ? a * powf(2 * run[c] + .04f, .30f) : 0; }
        for (size_t i = order.size(); i--;) { int d = to[order[i]]; if (d >= 0) A[d] += A[order[i]]; }
        if (s == rounds) break;
        for (int r = 0; r < keep; r++) {
            for (int c : order) { int d = to[c]; if (d < 0) continue; int y = c / W, a = abs(c % W - d % W); float L = a ? (d / W != y ? hypotf(dx[y], dy) : dx[y]) : dy, k = 100 * hard[c] * powf(A[c], CONC) / L, z = h[c] + up[c] * 100; h[c] = z > h[d] ? std::min((z + k * h[d]) / (1 + k), h[d] + cap[c] * L) : z; }
            G o = h; float e = std::min(1.f, 600 / dy);                     // creep: the same on the ground in every direction, or land near the poles, where columns crowd, comes out ribbed
            #pragma omp parallel for schedule(static)
            for (int y = 1; y < H - 1; y++) for (int x = 0; x < W; x++) { size_t c = (size_t)y * W + x; if (hold[c] > -.5f) continue; size_t l = (size_t)y * W + (x + W - 1) % W, q = (size_t)y * W + (x + 1) % W; float p = std::max(.008f, .058f - .085f * std::min(up[c], .6f)) * e, q2 = dy / dx[y]; h[c] += std::min(.24f, p * q2 * q2) * (o[l] + o[q] - 2 * o[c]) + p * (o[c - W] + o[c + W] - 2 * o[c]); }
        }
    }
    store("h", h); store("area", A);
}
