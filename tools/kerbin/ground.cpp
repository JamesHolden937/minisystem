// The finished ground: the 576 m map plus the biome recipes of ../erosion/biomes.h, blended by biome weight. This is what a terrain plugin would do per vertex.
//   ground DIR OUT X0 Y0 SIZE DX N MX MY LAT LON HOME [NOISE]     NOISE = 0: the map alone, without the recipes. Metres east/north of the space center (lower left corner), pixels a side, metres between pixels. Writes SIZE^2 floats, row 0 = south
// DIR holds h, coast (km from the shore, land positive), cliff (m) and w0..w7 as N x N floats at 576 m (region.py's order of biomes), lower left corner at MX, MY m from LAT, LON; HOME = 1: the space center is there.
#include "../erosion/biomes.h"
#include <cstdio>
#include <cstdlib>
#include <string>
#include <vector>
using namespace ero;
static int N; static const float DXM = 576; static double X0, Y0, LAT, LON; static bool HOME, NOISE = true; static const double R = 1.5e6;
static std::vector<float> load(const std::string& f) { std::vector<float> g(N * N); FILE* i = fopen(f.c_str(), "rb"); if (!i || fread(g.data(), 4, g.size(), i) != g.size()) { fprintf(stderr, "cannot read %s\n", f.c_str()); exit(1); } fclose(i); return g; }
static std::vector<float> H, CO, CL, W[8];
static float lin(const std::vector<float>& g, double u, double v) { int i = (int)u, j = (int)v; float f = u - i, k = v - j; const float* q = &g[j * N + i]; return (q[0] * (1 - f) + q[1] * f) * (1 - k) + (q[N] * (1 - f) + q[N + 1] * f) * k; }
static float height(double x, double y) {
    double u = (x - X0) / DXM - .5, v = (y - Y0) / DXM - .5; u = std::min(std::max(u, 1.), N - 3.); v = std::min(std::max(v, 1.), N - 3.);
    int i = (int)u, j = (int)v; float f = u - i, g = v - j;
    auto w = [](float t, float* a, float* d) { float s = 1 - t; a[0] = s * s * s / 6; a[1] = (3 * t * t * t - 6 * t * t + 4) / 6; a[2] = (3 * s * s * s - 6 * s * s + 4) / 6; a[3] = t * t * t / 6;
        d[0] = -s * s / 2; d[1] = (3 * t * t - 4 * t) / 2; d[2] = (-3 * s * s + 4 * s) / 2; d[3] = t * t / 2; };
    float ax[4], dx[4], ay[4], dy[4], h = 0, hx = 0, hy = 0; w(f, ax, dx); w(g, ay, dy);
    for (int J = 0; J < 4; J++) for (int I = 0; I < 4; I++) { float q = H[(size_t)(j + J - 1) * N + i + I - 1]; h += ax[I] * ay[J] * q; hx += dx[I] * ay[J] * q; hy += ax[I] * dy[J] * q; }
    double q = std::hypot(x, y) / R, k = q > 1e-9 ? sin(q) / q / R : 1 / R, la = asin(cos(q) * sin(LAT) + y * k * cos(LAT)), lo = LON + atan2(x * k, cos(q) * cos(LAT) - y * k * sin(LAT)); V3 n{(float)(cos(la) * cos(lo)), (float)sin(la), (float)(cos(la) * sin(lo))}; D3 p{cos(la) * cos(lo) * R, sin(la) * R, cos(la) * sin(lo) * R};
    V3 e{(float)-sin(lo), 0, (float)cos(lo)}, no{(float)(-sin(la) * cos(lo)), (float)cos(la), (float)(-sin(la) * sin(lo))};
    H4 B{h, (e * hx + no * hy) * (1 / DXM)}; float c = lin(CO, u, v), cl = lin(CL, u, v), foot = h + smooth(5, 40, cl) * (std::min(h, c > 0 ? 2 + 60 * c : 60 * c) - h);      // foot: under a cliff the smooth map would build a ramp into the sea
    if (c <= 0) return !NOISE ? foot : foot + (biome(Seabed, p, n, B).h - h) * smooth(-300, -1500, h);
    static const Biome REC[8] = {Grasslands, Highlands, Mountains, Deserts, Badlands, Tundra, IceCaps, Shores};
    float d = 0, sum = 0; for (int k = 0; k < 8; k++) { float q = lin(W[k], u, v); if (q > .02f) { if (NOISE) d += q * (biome(REC[k], p, n, B).h - h); sum += q; } }
    float away = HOME ? hypotf(x, y) : 1e6f;          // none on beaches, river beds and the space center's plain
    h += d / sum * smooth(.25f, 2.f, c) * smooth(3, 30, h) * smooth(2400, 6000, away);
    if (cl < 5) return h;             // cliffs: a wall some tens of metres from the water, notched
    float lean = std::max(0.f, cl - 160), rough = 1 + lean / 150, in = c * 1000 + 75 * noise(p, 900, 901).h + rough * (30 * noise(p, 240, 902).h + 9 * noise(p, 70, 903).h);      // up to 160 m a wall may be sheer, as Ireland's or Normandy's; higher ones lean back, or no rock would hold
    float t = smooth(6, 62 + lean, in); return std::max(foot + (h - foot) * t, cl * (1 + .16f * noise(p, 700, 904).h) * t);
}
int main(int argc, char** v) {
    N = atoi(v[7]); X0 = atof(v[8]); Y0 = atof(v[9]); LAT = atof(v[10]) * M_PI / 180; LON = atof(v[11]) * M_PI / 180; HOME = atoi(v[12]); if (argc > 13) NOISE = atoi(v[13]); std::string D = std::string(v[1]) + "/"; H = load(D + "h.f32"); CO = load(D + "coast.f32"); CL = load(D + "cliff.f32"); for (int k = 0; k < 8; k++) W[k] = load(D + "w" + std::to_string(k) + ".f32");
    double x0 = atof(v[3]), y0 = atof(v[4]), dx = atof(v[6]); long S = atol(v[5]); std::vector<float> o(S * S);
    #pragma omp parallel for schedule(dynamic, 8)
    for (long j = 0; j < S; j++) for (long i = 0; i < S; i++) o[j * S + i] = height(x0 + (i + .5) * dx, y0 + (j + .5) * dx);
    FILE* f = fopen(v[2], "wb"); fwrite(o.data(), 4, o.size(), f); fclose(f);
}
