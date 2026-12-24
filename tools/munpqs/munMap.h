// The Mun's base map as the game holds it, and its reading: height, slope, colour and lava at a point on the sphere. Used by the viewer and by the game's DLL, so both see
// the same ground. File ground.bin: int w, h; float low, high (m); w*h uint16 heights (low..high); w*h x 4 bytes red, green, blue, lava. Row 0 = north, column 0 = longitude -180.
#pragma once
#include "craterLayer.h"
namespace mun {
struct Look { float r, g, b; };                      // 0..255
// angle of (x, y) in turns of pi, -1..1, to about 1e-12: a libm call would keep the compiler from running several vertices at once
ERO_FN double angle(double y, double x) {
    double a = fabs(x), b = fabs(y), lo = a < b ? a : b, hi = (a < b ? b : a) + 1e-300, q = lo / hi;
    const double T = 0.41421356237309503; double big = q > T ? 1 : 0, z = (q - big) / (1 + big * q), s = z * z;      // |z| < 0.4143
    double r = z * (1 + s * (-1 / 3. + s * (1 / 5. + s * (-1 / 7. + s * (1 / 9. + s * (-1 / 11. + s * (1 / 13. + s * (-1 / 15. + s * (1 / 17. + s * (-1 / 19. + s * (1 / 21. + s * (-1 / 23. + s * (1 / 25. - s * (1 / 27.))))))))))))));
    r = r * 0.31830988618379067 + big * 0.25; r = b > a ? 0.5 - r : r; r = x < 0 ? 1 - r : r; return y < 0 ? -r : r;
}
struct Base {
    int w, h; float low, high; const uint16_t* H; const uint8_t* C;
    bool open(const void* file) { const int* i = (const int*)file; w = i[0]; h = i[1]; low = ((const float*)file)[2]; high = ((const float*)file)[3]; H = (const uint16_t*)(i + 4); C = (const uint8_t*)(H + (size_t)w * h); return w > 0 && h > 0; }
    // cubic B-spline over 4 x 4 pixels: smooth, and it gives the slope for free. n = unit vector
    void at(const D3* n, Ground* G, Look* L, int count) const {
        double X[256], Y[256]; const float scale = (high - low) / 65535;
        ERO_IVDEP
        for (int v = 0; v < count; v++) { double c = sqrt(n[v].x * n[v].x + n[v].z * n[v].z); X[v] = (angle(n[v].z, n[v].x) + 1) * 0.5 * w - 0.5; Y[v] = (0.5 - angle(n[v].y, c)) * h - 0.5; }
        for (int v = 0; v < count; v++) {
            int i = (int)floor(X[v]), j = (int)floor(Y[v]); float f = (float)(X[v] - i), g = (float)(Y[v] - j), ax[4], dx[4], ay[4], dy[4], q = 0, hx = 0, hy = 0, col[4] = {0, 0, 0, 0};
            auto wt = [](float t, float* a, float* d) { float s = 1 - t; a[0] = s * s * s / 6; a[1] = (3 * t * t * t - 6 * t * t + 4) / 6; a[2] = (3 * s * s * s - 6 * s * s + 4) / 6; a[3] = t * t * t / 6;
                d[0] = -s * s / 2; d[1] = (3 * t * t - 4 * t) / 2; d[2] = (-3 * s * s + 4 * s) / 2; d[3] = t * t / 2; };
            wt(f, ax, dx); wt(g, ay, dy);
            for (int J = 0; J < 4; J++) { int r = j + J - 1, turn = 0; if (r < 0) { r = -1 - r; turn = w / 2; } if (r >= h) { r = 2 * h - 1 - r; turn = w / 2; }      // over the pole: the same row on the other side
                float s = 0, d = 0, t[4] = {0, 0, 0, 0}; for (int I = 0; I < 4; I++) { size_t k = (size_t)r * w + ((i + I - 1 + turn) % w + w) % w; float z = H[k]; s += ax[I] * z; d += dx[I] * z; for (int c = 0; c < 4; c++) t[c] += ax[I] * C[4 * k + c]; }
                q += ay[J] * s; hx += ay[J] * d; hy += dy[J] * s; for (int c = 0; c < 4; c++) col[c] += ay[J] * t[c]; }
            float cl = std::max(0.002f, (float)sqrt(n[v].x * n[v].x + n[v].z * n[v].z)), px = (float)(3.14159265358979 * RADIUS / h);
            V3 e{(float)-n[v].z / cl, 0, (float)n[v].x / cl}, up{(float)n[v].x, (float)n[v].y, (float)n[v].z}, N = cross(e, up) * -1.f; if (N.y < 0) N = N * -1.f;
            G[v].h = low + scale * q; G[v].g = e * (scale * hx / (px * cl)) - N * (scale * hy / px); G[v].lava = col[3] / 255; L[v] = {col[0], col[1], col[2]}; }
    }
};
// The whole ground, map plus fine layer. dir = count unit vectors (3 doubles each); height += metres above the sphere; rgba (4 floats each, may be null) = colour 0..1
static void ground(const Base& map, const double* dir, int count, double* height, float* rgba) {
    for (int o = 0; o < count; o += QUAD) { int c = std::min((int)QUAD, count - o); D3 p[QUAD]; V3 n[QUAD]; Ground G[QUAD]; Look L[QUAD]; Fine f[QUAD]; const D3* d = (const D3*)(dir + 3 * o);
        map.at(d, G, L, c);
        for (int v = 0; v < c; v++) { p[v] = {d[v].x * RADIUS, d[v].y * RADIUS, d[v].z * RADIUS}; n[v] = {(float)d[v].x, (float)d[v].y, (float)d[v].z}; }
        fineQuad(p, n, G, f, c);
        for (int v = 0; v < c; v++) height[o + v] += (double)G[v].h + f[v].h;
        if (rgba) for (int v = 0; v < c; v++) { float* q = rgba + 4 * (o + v); q[0] = clamp01((L[v].r + f[v].tone) / 255); q[1] = clamp01((L[v].g + f[v].tone) / 255); q[2] = clamp01((L[v].b + f[v].tone) / 255); q[3] = 1; } }
}
}
