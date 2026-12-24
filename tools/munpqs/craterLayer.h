// The Mun's fine ground: what the 767 m map lacks. Craters 2.4 km down to 38 m, rolling ground between them, wrinkle ridges and flow fronts on lava, grooves,
// chutes on steep slopes. Evaluated point by point (no neighbours, no textures), so it can run as a PQS vertex mod. Averages zero, so the orbit map stays right.
//
// Craters sit on a grid laid over the six faces of a cube, one grid per size class, two per cell at most. A crater never reaches further than half a cell,
// so a vertex asks only the 4 nearest cells, whichever side of a cube edge they are on. Large classes first: young craters bury older small ones.
#pragma once
#include "../erosion/erosionNoise.h"
namespace mun {
using namespace ero;
static const double RADIUS = 500e3;
static const int CLASSES = 6;                       // each half the size of the last
static const float D0 = 1200;                       // m; smallest diameter of the largest class (largest = twice that)
static const int CELLS0 = 128;                      // cells along a cube face in the largest class: half a cell is never less than REACH * D0
static const float REACH = 1.8f;                    // crater radii to the end of its ejecta

struct Ground { float h; V3 g; float lava; };              // the map: height (m), gradient (m/m), lava cover 0..1
struct Fine { float h, tone; };                            // height to add (m), brightness to add (0..255 units)

// cube face <-> sphere. The bend makes cells nearly equal in size.
ERO_FN double bend(double u) { return u * (0.785398 + 0.214602 * u * u); }
ERO_FN double unbend(double x) {
    double u = x * (1.22 - 0.22 * x * x);
    for (int i = 0; i < 2; i++) u -= (bend(u) - x) / (0.785398 + 0.643806 * u * u);
    return u;
}
struct Face { int f; double u, v; };                 // u, v: -1..1
ERO_FN Face faceOf(double x, double y, double z) {
    double a = fabs(x), b = fabs(y), c = fabs(z);
    if (a >= b && a >= c) return {x > 0 ? 0 : 1, unbend(y / a), unbend(z / a)};
    if (b >= c) return {y > 0 ? 2 : 3, unbend(x / b), unbend(z / b)};
    return {z > 0 ? 4 : 5, unbend(x / c), unbend(y / c)};
}
ERO_FN D3 pointOn(int f, double u, double v) {       // on the unit sphere
    double a = bend(u), b = bend(v), k = 1 / sqrt(1 + a * a + b * b), s = f & 1 ? -k : k; a *= k; b *= k;
    return f < 2 ? D3{s, a, b} : f < 4 ? D3{a, s, b} : D3{a, b, s};
}
ERO_FN float smin(float a, float b, float k) { float d = k - fabsf(a - b); d = d > 0 ? d : 0; return (a < b ? a : b) - d * d / (4 * k); }
ERO_FN float bits(uint32_t h, int shift, int n) { return (float)(int)(h >> shift & ((1u << n) - 1)) * (1.f / (float)((1 << n) - 1)); }

// One crater: everything that is the same for all vertices, drawn from random numbers of its cell
struct Crater { D3 at; float rare, crowd, order, ir, deep, rim, soft, floor, shape, oval, fresh, glow; V3 ax; };
// Places in use come in clusters. That is decided at the crater's own centre: decided per vertex, it cut craters in half along straight lines.
// false: this place is not in use, or its crater ends before point p, 'spread' metres wide. share = how much of the usual number this ground carries
ERO_FN bool craterAt(Crater& q, int f, int i, int j, int k, int m, int N, float D, uint32_t seed, float share, D3 p, double spread) {
    uint32_t a = hash3(i * 6 + f, j, k * 2 + m, seed);
    q.rare = bits(a, 0, 10); if (q.rare >= share * 1.8f) return false;
    D3 e = pointOn(f, (i + bits(a, 10, 11)) * 2.0 / N - 1, (j + bits(a, 21, 11)) * 2.0 / N - 1); q.at = {e.x * RADIUS, e.y * RADIUS, e.z * RADIUS};
    double x = q.at.x - p.x, y = q.at.y - p.y, z = q.at.z - p.z, r = D * REACH + spread; if (x * x + y * y + z * z > r * r) return false;
    q.crowd = 0.62f * std::max(0.1f, 1 + 1.7f * noise(q.at, k < 3 ? 9000 : 7.5f * D, seed + 80 + k).h); if (q.rare >= share * q.crowd) return false;
    uint32_t b = hash3(j, i * 6 + f, k * 2 + m, seed + 7), c = hash3(i, j, f * 64 + k * 2 + m, seed + 9);
    float size = D / sqrtf(1 - 0.75f * bits(c, 0, 12)), u = bits(b, 0, 10), sn, cs;               // N(>D) ~ D^-2
    q.fresh = 0.02f + 0.98f * u * u * (0.35f + 0.65f * u);                                        // most are old and soft, few are sharp
    q.order = q.fresh + size * 1e-5f;                                                             // never a tie: the same order whichever cell asks first
    q.shape = bits(b, 18, 7); q.oval = bits(b, 25, 7); q.oval *= 0.7f * q.oval; q.ir = 2 / size;
    sincosTurn(bits(b, 10, 8), sn, cs); q.ax = {cs, sn * 0.8f, 0.6f * sn};
    q.deep = size * mix(0.035f, 0.165f, q.fresh) * (1 + 0.35f * q.shape);           // fresh walls stand at about 34 degrees, the most loose rock can
    q.rim = size * mix(0.004f, 0.038f, q.fresh);
    q.soft = q.deep * mix(0.75f, 0.05f, q.fresh);                                                 // age rounds the rim off and widens the bowl
    q.floor = -q.deep * mix(1.0f, 0.65f, q.shape); q.glow = 26 * smooth(0.7f, 1, q.fresh);         // from round bowls to straight walls round a flat floor of slumped dust; the youngest are pale
    return true;
}
struct Pile { float z, tone, young; };               // what the craters of one class add up to
// lay crater q over the pile; d = vertex minus centre (m), n = noise that makes the rim uneven. Exactly nothing beyond REACH
ERO_FN Pile lay(Pile P, const Crater& q, V3 d, float share, float n) {
    float amount = smooth(0, 0.3f, share * q.crowd - q.rare);                                    // on a shore or a steep wall craters fade out by getting shallower
    float a = dot(d, q.ax) * q.ir, far = dot(d, d) * q.ir * q.ir, r2 = (far + q.oval * (a * a - 0.5f * far)) * (1 + 0.15f * n);
    float inner = q.rim - q.deep + q.deep * mix(r2, sqrtf(r2 > 0 ? r2 : 0), q.shape * 0.6f), e = (REACH * REACH - far) * (1 / (REACH * REACH - 1)); e = e > 0 ? e : 0;
    float z = smin(inner, q.rim * (1 + 0.5f * n) * e * e * e, q.soft); z = -smin(-z, -q.floor, q.deep * 0.25f);
    float in = (1 - smooth(0.8f, 2.4f, far)) * amount, keep = 1 - in * (0.25f + 0.75f * q.fresh), y = in * smooth(0.3f, 0.8f, q.fresh);
    P.z = P.z * keep + z * amount; P.tone = P.tone * keep + q.glow * amount * clamp01(e * 0.75f) * (1 + 0.5f * n) - 5 * q.fresh * in; P.young = P.young > y ? P.young : y;
    return P;
}

// how many craters the ground carries, 1 = the highlands (0.62 of the two places in a cell, on average). Lunar highlands: 0.07 craters wider than D km per km2, times D^-2. The Mun is
// more battered than that, on land and on its seas, as stock's is: the wide classes carry on from the map's craters (BATTERED in procMun.py). Below about 150 m new craters destroy old ones as fast
// as they form, so there both carry the same.
static const float LAND[CLASSES] = {1.5f, 1.4f, 1.25f, 1.1f, 1.f, 1.f}, SEA[CLASSES] = {0.5f, 0.52f, 0.6f, 0.75f, 0.92f, 1.f};
ERO_FN float shareOf(int k, float lava, float steep) { return mix(LAND[k], SEA[k], lava) * (1 - 0.9f * smooth(0.30f, 0.62f, steep)); }
// height a class adds on average per metre of its smallest diameter where the share is 1: taken off again, so the layer averages zero (from demo.py stats)
static const float MEAN = -0.0014f;
static const float RIDGES = 3.2f, GROOVES = 0.2f;       // what the landforms below add on average, m

ERO_FN int cellOf(int& f, int& i, int& j, int N) {   // a cell just past a cube edge -> the same cell on the next face; 0 at a cube corner, where it does not exist
    bool a = i < 0 || i >= N, b = j < 0 || j >= N;
    if (!(a || b)) return 1;
    if (a && b) return 0;
    double u = a ? (i < 0 ? -1 - 0.02 / N : 1 + 0.02 / N) : (2 * i + 1.0) / N - 1, v = b ? (j < 0 ? -1 - 0.02 / N : 1 + 0.02 / N) : (2 * j + 1.0) / N - 1;
    D3 p = pointOn(f, u, v); Face q = faceOf(p.x, p.y, p.z);
    f = q.f; i = std::min(N - 1, std::max(0, (int)((q.u + 1) * 0.5 * N))); j = std::min(N - 1, std::max(0, (int)((q.v + 1) * 0.5 * N)));
    return 1;
}

// Landforms other than craters, each a line or an edge along the zero contour of a smooth noise field. Value / gradient = distance to that line in metres, so widths stay true.
// amount 0..1. All fade to nothing smoothly; steps are centred on zero.
struct Form { float h, tone; };
ERO_FN float lineDist(const H4& n, float shift, float L) { return (n.h + shift) / sqrtf(dot(n.g, n.g) + 0.5f / (L * L)); }     // signed, m; the constant keeps it finite where the field is flat
// wrinkle ridge: cooling lava was squeezed: a low broad swell with a sharp, crooked crest on it, steeper on one side
ERO_FN Form ridge(float d, float amount) {
    float a = clamp01(1 - fabsf(d) * (1.f / 1100)), w = d > 0 ? 1.f / 90 : 1.f / 210, b = 1 / (1 + (d * w) * (d * w)), far = a * a * (3 - 2 * a);
    return {amount * far * (14 * a + 24 * b), amount * far * 5 * b}; }
// edge of a lava flow: a step with lobes, where one flow stopped on top of an older one; e, -0.75..0.75, varies its steepness along the way
ERO_FN Form front(float d, float height, float e) { float w = 1.f / (150 * (1.1f + e)); return {height * (smooth(-1, 1, d * w) - 0.5f), 0}; }
// groove: the ground was pulled apart and a strip sank: flat floor, straight walls
ERO_FN Form groove(float d, float amount) { float in = 1 - smooth(130, 270, fabsf(d)); return {-42 * amount * in, -3 * amount * in}; }

// The layer for up to 256 vertices at once (one PQS quad; they must be on one cube face for the fast way). p = vertices on the sphere (m), n = up there.
// Fast way: list the craters that can touch the quad, then lay each over all vertices. Where a quad spans too many cells, each vertex asks its own 4.
static const int OCT = CLASSES + 2, QUAD = 256, ROW = 16;
struct Ball { D3 at; double r; };                   // round a run of vertices: a crater out of reach of it is skipped
ERO_FN Ball ballOf(const D3* p, int count) {
    D3 c{0, 0, 0}; for (int v = 0; v < count; v++) { c.x += p[v].x; c.y += p[v].y; c.z += p[v].z; } c = {c.x / count, c.y / count, c.z / count};
    double r = 0; for (int v = 0; v < count; v++) { double x = p[v].x - c.x, y = p[v].y - c.y, z = p[v].z - c.z; r = std::max(r, x * x + y * y + z * z); } return {c, sqrt(r)};
}
static void fineQuad(const D3* p, const V3* n, const Ground* M, Fine* out, int count, uint32_t seed = 1) {
    float o[OCT][QUAD], wide[QUAD], share[QUAD], calm[QUAD], h[QUAD], tone[QUAD], z[QUAD], t[QUAD], young[QUAD], steep[QUAD]; double U[QUAD], V[QUAD]; int face[QUAD];
    ERO_IVDEP
    for (int v = 0; v < count; v++) wide[v] = noise(p[v], 9000, seed + 90).h;
    float l = 1500; for (int k = 0; k < OCT; k++, l *= 0.5f) { float* q = o[k];
        ERO_IVDEP
        for (int v = 0; v < count; v++) q[v] = noise(p[v], l, seed + 100 + k).h; }
    bool one = true; double lo[2] = {9, 9}, hi[2] = {-9, -9}; bool anySteep = false, anyLava = false;
    for (int v = 0; v < count; v++) { Face F = faceOf(p[v].x, p[v].y, p[v].z); face[v] = F.f; U[v] = F.u; V[v] = F.v; one &= F.f == face[0]; steep[v] = len(M[v].g); anySteep |= steep[v] > 0.32f; anyLava |= M[v].lava > 0.6f;
        lo[0] = std::min(lo[0], F.u); hi[0] = std::max(hi[0], F.u); lo[1] = std::min(lo[1], F.v); hi[1] = std::max(hi[1], F.v); calm[v] = 1; h[v] = tone[v] = 0; }
    const Ball all = ballOf(p, count); Ball row[QUAD / ROW]; for (int v = 0; v < count; v += ROW) row[v / ROW] = ballOf(p + v, std::min(ROW, count - v));
    float D = D0; int N = CELLS0;
    for (int k = 0; k < CLASSES; k++, D *= 0.5f, N *= 2) {
        const float* rough = o[k + 1]; float most = 0;
        for (int v = 0; v < count; v++) { share[v] = shareOf(k, M[v].lava, steep[v]); most = std::max(most, share[v]); z[v] = t[v] = young[v] = 0; }
        auto cell0 = [&](double u) { return (int)floor((u + 1) * 0.5 * N - 0.5); };
        int i0 = cell0(lo[0]), i1 = cell0(hi[0]) + 1, j0 = cell0(lo[1]), j1 = cell0(hi[1]) + 1; const int MOST = 150; Crater list[2 * MOST]; int c = 0;
        if (one && (i1 - i0 + 1) * (j1 - j0 + 1) <= MOST) {
            for (int j = j0; j <= j1; j++) for (int i = i0; i <= i1; i++) { int f = face[0], a = i, b = j; if (!cellOf(f, a, b, N)) continue;
                for (int m = 0; m < 2; m++) { Crater q; if (!craterAt(q, f, a, b, k, m, N, D, seed, most, all.at, all.r)) continue; int s = c++; for (; s > 0 && list[s - 1].order > q.order; s--) list[s] = list[s - 1]; list[s] = q; } }     // oldest first
            for (int s = 0; s < c; s++) { const Crater q = list[s]; float *Z = z, *T = t, *Y = young; const float *S = share, *G = rough;
              for (int w = 0; w < count; w += ROW) { const Ball& B = row[w / ROW]; double x = q.at.x - B.at.x, y = q.at.y - B.at.y, e = q.at.z - B.at.z, r = 2 / q.ir * (REACH * 0.5) + B.r; if (x * x + y * y + e * e > r * r) continue;
                const int end = std::min(count, w + ROW);
                ERO_IVDEP
                for (int v = w; v < end; v++) { V3 d{(float)(p[v].x - q.at.x), (float)(p[v].y - q.at.y), (float)(p[v].z - q.at.z)}; Pile P = lay({Z[v], T[v], Y[v]}, q, d, S[v], G[v]); Z[v] = P.z; T[v] = P.tone; Y[v] = P.young; } } }
        } else for (int v = 0; v < count; v++) {
            Crater near[8]; int c = 0, x = cell0(U[v]), y = cell0(V[v]);
            for (int b = 0; b < 4; b++) { int f = face[v], i = x + (b & 1), j = y + (b >> 1); if (!cellOf(f, i, j, N)) continue;
                for (int m = 0; m < 2; m++) { Crater q; if (!craterAt(q, f, i, j, k, m, N, D, seed, share[v], p[v], 0)) continue; int s = c++; for (; s > 0 && near[s - 1].order > q.order; s--) near[s] = near[s - 1]; near[s] = q; } }
            Pile P{0, 0, 0}; for (int s = 0; s < c; s++) P = lay(P, near[s], {(float)(p[v].x - near[s].at.x), (float)(p[v].y - near[s].at.y), (float)(p[v].z - near[s].at.z)}, share[v], rough[v]);
            z[v] = P.z; t[v] = P.tone; young[v] = P.young; }
        ERO_IVDEP
        for (int v = 0; v < count; v++) { h[v] += (z[v] - MEAN * D * share[v]) * calm[v]; tone[v] += t[v] * calm[v]; calm[v] *= 1 - 0.8f * young[v]; }      // a young crater buried the smaller ones
    }
    // rolling ground, one octave per crater class and two below: lunar highlands are nearly as rough at every scale, the seas flat (Hurst exponents 0.95 and 0.76)
    ERO_IVDEP
    for (int v = 0; v < count; v++) { float a = mix(26, 4, M[v].lava) * (0.75f + 0.7f * wide[v]), keep = mix(0.52f, 0.59f, M[v].lava), roll = 0;
        ERO_UNROLL for (int k = 0; k < OCT; k++) { roll += a * o[k][v]; a *= keep; } h[v] += roll; }
    // the other landforms: ridges and flow fronts on lava, grooves everywhere but on walls
    if (anyLava) { float where[QUAD]; const float *e0 = o[0], *e1 = o[1], *e2 = o[2]; H4 lobe[QUAD];
        ERO_IVDEP
        for (int v = 0; v < count; v++) { where[v] = noise(p[v], 24000, seed + 123).h; lobe[v] = add(noise(p[v], 5200, seed + 124), noise(p[v], 1700, seed + 127), 0.12f); }
        ERO_IVDEP
        for (int v = 0; v < count; v++) { float sea = smooth(0.6f, 1, M[v].lava); H4 a = noise(p[v], 15000, seed + 120);
            Form r = ridge(lineDist(a, 0.06f * e0[v] + 0.035f * e1[v] + 0.02f * e2[v], 15000), sea * smooth(-0.1f, 0.35f, where[v])); h[v] += r.h - RIDGES * sea; tone[v] += r.tone; }
        ERO_IVDEP
        for (int v = 0; v < count; v++) { float sea = smooth(0.6f, 1, M[v].lava); H4 b = add(noise(p[v], 30000, seed + 121), lobe[v], 0.17f), c = add(noise(p[v], 16000, seed + 122), lobe[v], -0.24f);
            float e = 0.5f * e0[v] + 0.25f * e1[v]; Form f = front(lineDist(b, 0, 30000), 13 * sea * smooth(-0.5f, 0.3f, e0[v] + 0.3f * lobe[v].h), e), g = front(lineDist(c, 0.2f, 16000), 8 * sea * smooth(0.25f, -0.15f, where[v]), -e); h[v] += f.h + g.h; } }
    {   const float *e0 = o[0], *e1 = o[1];
        ERO_IVDEP
        for (int v = 0; v < count; v++) { H4 a = noise(p[v], 45000, seed + 125); float where = noise(p[v], 30000, seed + 126).h;
            Form g = groove(lineDist(a, 0.0035f * e0[v] + 0.0015f * e1[v], 45000), smooth(0.15f, 0.45f, where) * (1 - smooth(0.10f, 0.26f, steep[v]))); h[v] += g.h + GROOVES; tone[v] += g.tone; } }
    // steep walls: dry slides leave long shallow chutes straight down the slope, not branching valleys
    if (anySteep) { const Gully G{520, 3, 0.22f, 0.8f, 0.25f, 0.25f, 0.7f, 0.3f};
        ERO_IVDEP
        for (int v = 0; v < count; v++) { float s = gullies(p[v], n[v], {0, M[v].g}, G, seed + 50, smooth(0.32f, 0.6f, steep[v]) * (0.7f + 0.5f * wide[v])).h; h[v] += s; tone[v] += 0.12f * s; } }
    for (int v = 0; v < count; v++) out[v] = {h[v], tone[v]};
}
static Fine fine(D3 p, V3 n, const Ground& M, uint32_t seed = 1) { Fine f; fineQuad(&p, &n, &M, &f, 1, seed); return f; }
}
