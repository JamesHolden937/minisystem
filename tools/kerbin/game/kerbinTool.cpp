// Kerbin's ground without the game, from the same code (kerbinMap.h). Built by export.py.
//   kerbinTool MAP points IN OUT [FAR]     IN: unit vectors, 3 doubles each -> OUT: n heights (f64), n x rgba (f32), n x PLANTS (f32)
//   kerbinTool MAP orbit OUT W S           averaged over S x S points a pixel -> OUT.h32, OUT.rgba in MiniBake's layout
//   kerbinTool MAP ice IN OUT              n x {share of the sea under ice, size of floes, fast to the coast} (f32)
//   kerbinTool MAP noise                   spread of the noise, to match the viewer's
//   kerbinTool MAP woods                   the masks of coarser quads against the finest quads' own vertices
//   kerbinTool MAP bench                   cost per vertex
#include "kerbinMap.h"
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <random>
#include <string>
#include <vector>
#include <fcntl.h>
#include <sys/mman.h>
#include <sys/stat.h>
using namespace kerbin;
int main(int argc, char** v) {
    int fd = open(v[1], O_RDONLY); struct stat st; fstat(fd, &st); void* m = mmap(0, st.st_size, PROT_READ, MAP_SHARED, fd, 0); Map map; if (m == MAP_FAILED || !map.open(m, st.st_size)) { fprintf(stderr, "bad map\n"); return 1; }
    std::string cmd = v[2];
    if (cmd == "points") {
        FILE* f = fopen(v[3], "rb"); fseek(f, 0, SEEK_END); size_t n = ftell(f) / 24; rewind(f); std::vector<double> d(3 * n), h(n); std::vector<float> c(4 * n), p(PLANTS * n); if (fread(d.data(), 24, n, f) != n) return 1; fclose(f); float far = argc > 5 ? atof(v[5]) : 0;
        #pragma omp parallel for schedule(dynamic, 16)
        for (size_t i = 0; i < n; i += QUAD) { size_t m = std::min((size_t)QUAD, n - i); double wide = 0; for (size_t k = i; k < i + m; k++) for (int e = 0; e < 3; e++) wide = std::max(wide, fabs(d[3 * k + e] - d[3 * i + e]));
            size_t s = wide > .6 ? 1 : m; for (size_t k = i; k < i + m; k += s) ground(map, &d[3 * k], (int)s, far, &h[k], &c[4 * k], &p[PLANTS * k]); }       // points strewn over the globe one by one: places are floats from the middle of a block
        f = fopen(v[4], "wb"); fwrite(h.data(), 8, n, f); fwrite(c.data(), 16, n, f); fwrite(p.data(), 4 * PLANTS, n, f); fclose(f);
    } else if (cmd == "orbit") {       // pixel (x, y): longitude 90 - 360 x / W, latitude 180 y / H - 90 (south first), as Kittopia and MiniBake have it
        int W = atoi(v[4]), H = W / 2, s = atoi(v[5]), per = QUAD / (s * s); std::vector<float> h((size_t)W * H); std::vector<uint8_t> c((size_t)W * H * 4);
        #pragma omp parallel for schedule(dynamic, 4)
        for (int y = 0; y < H; y++) for (int x = 0; x < W; x += per) { int n = std::min(per, W - x) * s * s; double d[3 * QUAD], z[QUAD] = {}; float q[4 * QUAD];
            for (int i = 0; i < n; i++) { int k = i % (s * s); double lon = (90 - 360. / W * (x + i / (s * s) + (k % s + .5) / s - .5)) * PI / 180, lat = std::max(-90., std::min(90., 180. / H * (y + (k / s + .5) / s - .5) - 90)) * PI / 180; d[3 * i] = cos(lat) * cos(lon); d[3 * i + 1] = sin(lat); d[3 * i + 2] = cos(lat) * sin(lon); }
            ground(map, d, n, 2, z, q, nullptr); float ic[3 * QUAD]; seaIce(map, d, n, ic);
            for (int i = 0; i < n / (s * s); i++) { double a = 0, b[3] = {0, 0, 0}; for (int k = i * s * s; k < (i + 1) * s * s; k++) { a += z[k]; for (int e = 0; e < 3; e++) b[e] += q[4 * k + e]; } size_t at = (size_t)y * W + x + i; h[at] = a / (s * s); for (int e = 0; e < 3; e++) c[4 * at + e] = (uint8_t)(255 * .67 * b[e] / (s * s) + .5);      // .67: the orbit map's shader shows a colour that much paler than the terrain's
                 { double f = 0; int wet = 0; for (int k = i * s * s; k < (i + 1) * s * s; k++) if (z[k] <= 0) { f += ic[3 * k]; wet++; } c[4 * at + 3] = wet ? (uint8_t)(255 * f / wet + .5) : 0; } } }
        std::string o = v[3]; FILE* f = fopen((o + ".h32").c_str(), "wb"); fwrite(h.data(), 4, h.size(), f); fclose(f); f = fopen((o + ".rgba").c_str(), "wb"); fwrite(c.data(), 1, c.size(), f); fclose(f);
    } else if (cmd == "ice") {
        FILE* f = fopen(v[3], "rb"); fseek(f, 0, SEEK_END); size_t n = ftell(f) / 24; rewind(f); std::vector<double> d(3 * n); std::vector<float> o(3 * n); if (fread(d.data(), 24, n, f) != n) return 1; fclose(f);
        #pragma omp parallel for
        for (size_t i = 0; i < n; i++) seaIce(map, &d[3 * i], 1, &o[3 * i]);
        f = fopen(v[4], "wb"); fwrite(o.data(), 12, n, f); fclose(f);
    } else if (cmd == "noise") {
        std::mt19937 r(1); std::normal_distribution<double> G; double a = 0, b = 0, g = 0; int n = 2000000; for (int i = 0; i < n; i++) { double x = G(r), y = G(r), z = G(r), k = RADIUS / sqrt(x * x + y * y + z * z); H4 q = noise(D3{x * k, y * k, z * k}, 1000, 7); a += q.h; b += q.h * q.h; g += dot(q.g, q.g); }
        printf("mean %.4f, spread %.4f, slope spread x L %.3f\n", a / n, sqrt(b / n), sqrt(g / n) * 1000);
    } else if (cmd == "woods") {
        std::mt19937 r(4); std::uniform_real_distribution<double> U(-.95, .95); long n = 0, bad = 0, wood = 0; double ns = 0; int quads = 0;
        for (int step = 2; step <= 4; step += 2) for (int t = 0; t < 6000; t++) {        // a quad on a face of the cube, as the game makes them
            int level = step == 2 ? 11 : 10, face = t % 6, side = 14 * step + 1; double s = 2. / (1 << level), u = floor(U(r) / s) * s, w = floor(U(r) / s) * s;
            auto dir = [&](double a, double b, double* o) { double p[3]; p[face / 2] = face & 1 ? 1 : -1; p[face / 2 == 0 ? 1 : 0] = u + a * s; p[face / 2 == 2 ? 1 : 2] = w + b * s; double l = 1 / sqrt(p[0] * p[0] + p[1] * p[1] + p[2] * p[2]); for (int e = 0; e < 3; e++) o[e] = p[e] * l; };
            double d[675], h[225] = {}; float c[900], p[225 * PLANTS]; for (int i = 0; i < 225; i++) dir(i % 15 / 14., i / 15 / 14., d + 3 * i); ground(map, d, 225, 0, h, c, p); bool any = false; for (int i = 0; i < 225; i++) any |= p[i * PLANTS + DENSE] > 0; if (!any) continue; quads++;
            static float f[57 * 57 * 2]; auto a = std::chrono::steady_clock::now(); woods(map, d, step, f); ns += std::chrono::duration<double>(std::chrono::steady_clock::now() - a).count() * 1e9 / (side * side);
            for (int k = 0; k < 40; k++) { int x = r() % side, y = r() % side; double q[3], z = 0; float C[4], P[PLANTS]; dir((double)x / (side - 1), (double)y / (side - 1), q); ground(map, q, 1, 0, &z, C, P); bool o = P[OAK] > .5f, e = P[PINE] > .5f; n++; wood += o || e; bad += o != (f[2 * (y * side + x)] > 0) || e != (f[2 * (y * side + x) + 1] > 0); } }
        printf("%d quads with wood, %ld points, %ld wooded, %ld differ; %.0f ns a point\n", quads, n, wood, bad, ns / quads);
    } else if (cmd == "bench") {
        std::mt19937 r(3); std::normal_distribution<double> G; int n = 2000; std::vector<double> d(3 * 256 * n), h(256 * n); std::vector<float> c(4 * 256 * n), p(PLANTS * 256 * n);
        for (int i = 0; i < n; i++) { double x = G(r), y = G(r), z = G(r), k = 1 / sqrt(x * x + y * y + z * z); x *= k; y *= k; z *= k; for (int j = 0; j < 256; j++) { double X = x + (j % 16) * 2.5e-5, Y = y + (j / 16) * 2.5e-5, q = 1 / sqrt(X * X + Y * Y + z * z); double* o = &d[3 * (256 * i + j)]; o[0] = X * q; o[1] = Y * q; o[2] = z * q; } }
        auto T = [&](const char* name, bool col) { double best = 1e9; for (int k = 0; k < 3; k++) { auto t = std::chrono::steady_clock::now(); for (int i = 0; i < n; i++) ground(map, &d[768 * i], 256, 0, &h[256 * i], col ? &c[1024 * i] : nullptr, col ? &p[PLANTS * 256 * i] : nullptr); best = std::min(best, std::chrono::duration<double>(std::chrono::steady_clock::now() - t).count()); } printf("%-22s %.0f ns/vertex, one core\n", name, best / (256. * n) * 1e9); };
        T("height", false); T("height, colour, woods", true);
    }
}
