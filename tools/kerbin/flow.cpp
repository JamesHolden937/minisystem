// Where rivers run on a whole planet: priority flood from the sea over a longitude-latitude grid (row 0 = north, columns wrap), then water added up downhill.
//   flow W H DIR   reads DIR/{h,rain}.f32 (h <= 0 = sea; rain = water a cell gives, km2 of wet land), writes DIR/river.f32: water through each land cell, and at the sea cells what reaches them
#include <cstdio>
#include <cstdlib>
#include <queue>
#include <string>
#include <vector>
int main(int, char** v) {
    int W = atoi(v[1]), H = atoi(v[2]); std::string D = v[3]; size_t M = (size_t)W * H; std::vector<float> h(M), a(M), f(M); std::vector<int> to(M, -1), order; std::vector<char> seen(M, 0);
    auto io = [&](const char* k, std::vector<float>& g, const char* m) { FILE* p = fopen((D + "/" + k + ".f32").c_str(), m); size_t n = !p ? 0 : *m == 'r' ? fread(g.data(), 4, M, p) : fwrite(g.data(), 4, M, p); if (n != M) { fprintf(stderr, "flow: %s failed\n", k); exit(1); } fclose(p); };
    io("h", h, "rb"); io("rain", a, "rb");
    typedef std::pair<float, int> Q; std::priority_queue<Q, std::vector<Q>, std::greater<Q>> q;
    for (size_t c = 0; c < M; c++) if (h[c] <= 0) { seen[c] = 1; f[c] = 0; a[c] = 0; q.push({0.f, (int)c}); }
    while (!q.empty()) { int c = q.top().second; q.pop(); if (h[c] > 0) order.push_back(c); int x = c % W, y = c / W;
        for (int j = -1; j <= 1; j++) for (int i = -1; i <= 1; i++) { int Y = y + j; if (Y < 0 || Y >= H) continue; int d = Y * W + (x + i + W) % W; if (seen[d]) continue; seen[d] = 1; to[d] = c; f[d] = std::max(h[d], f[c] + 1e-3f); q.push({f[d], d}); } }
    for (size_t i = order.size(); i--;) if (to[order[i]] >= 0) a[to[order[i]]] += a[order[i]];
    io("river", a, "wb");
}
