// Ground pictures made by our own sums, no photographs: make rock|meadow|cliff|turf N OUT -> N x N x 5 floats (r, g, b, height in m, what), a tile that repeats without a seam. pack.py makes the shader's pictures of it.
// rock: 4 m wide. Broken faces at four sizes, beds, a few long cracks; grain, stains, lichen.
// meadow: 2 m wide. What lies under grass: soil crumbs, pebbles, a mat of dead stems, a few low shoots, each piece laid down on what is there already.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <random>
#include <thread>
#include <vector>
using std::vector; typedef float F;
struct C { F r, g, b; }; static C mix(C a, C b, F t) { return {a.r + (b.r - a.r) * t, a.g + (b.g - a.g) * t, a.b + (b.b - a.b) * t}; } static C mul(C a, F k) { return {a.r * k, a.g * k, a.b * k}; }
static F cl(F x) { return x < 0 ? 0 : x > 1 ? 1 : x; } static F ss(F a, F b, F x) { x = cl((x - a) / (b - a)); return x * x * (3 - 2 * x); } static F lerp(F a, F b, F t) { return a + (b - a) * t; }
static uint32_t H(uint32_t x, uint32_t y, uint32_t s) { uint32_t h = x * 1597334673u ^ y * 3812015801u ^ s * 2798796415u; h ^= h >> 15; h *= 2246822519u; h ^= h >> 13; h *= 3266489917u; return h ^ h >> 16; }
static F R(uint32_t x, uint32_t y, uint32_t s) { return H(x, y, s) * 2.3283064e-10f; }
static int wrap(int a, int n) { a %= n; return a < 0 ? a + n : a; }
// gradient noise that repeats after n x m cells, about -1..1
static F noise(F x, F y, int n, int m, uint32_t s)
{
    int i = (int)floorf(x), j = (int)floorf(y); F u = x - i, v = y - j, a = u * u * u * (u * (u * 6 - 15) + 10), b = v * v * v * (v * (v * 6 - 15) + 10);
    auto g = [&](int p, int q) { F t = R(wrap(i + p, n), wrap(j + q, m), s) * 6.2831853f; return cosf(t) * (u - p) + sinf(t) * (v - q); }; return 1.5f * lerp(lerp(g(0, 0), g(1, 0), a), lerp(g(0, 1), g(1, 1), a), b);
}
static F fbm(F x, F y, int n, int oct, uint32_t s, F gain = .5f) { F h = 0, a = 1; for (int o = 0; o < oct; o++, n *= 2, a *= gain) h += a * noise(x * n, y * n, n, n, s + o); return h; }
struct Cell { int id, jd; F dx, dy, edge; };           // nearest cell, way to its middle, distance to the border
static Cell cell(F x, F y, int n, int m, uint32_t s)
{
    int i = (int)floorf(x), j = (int)floorf(y); Cell c = {0, 0, 0, 0, 9}; F best = 99; auto at = [&](int p, int q, F &X, F &Y) { int a = wrap(i + p, n), b = wrap(j + q, m); X = i + p + .1f + .8f * R(a, b, s) - x; Y = j + q + .1f + .8f * R(a, b, s + 77) - y; };
    for (int q = -1; q < 2; q++) for (int p = -1; p < 2; p++) { F X, Y; at(p, q, X, Y); F d = X * X + Y * Y; if (d < best) best = d, c.id = i + p, c.jd = j + q, c.dx = -X, c.dy = -Y; }
    for (int q = -2; q < 3; q++) for (int p = -2; p < 3; p++) { int a = c.id - i + p, b = c.jd - j + q; if (!p && !q) continue; F X, Y; at(a, b, X, Y); F ex = X + c.dx, ey = Y + c.dy, l = sqrtf(ex * ex + ey * ey); c.edge = std::min(c.edge, (.5f * (X - c.dx) * ex + .5f * (Y - c.dy) * ey) / l); }
    c.id = wrap(c.id, n); c.jd = wrap(c.jd, m); return c;
}
static int N; static vector<F> px; static F *P(int x, int y) { return &px[5 * ((size_t)wrap(y, N) * N + wrap(x, N))]; }
template <class T> static void rows(T f) { int k = std::max(1u, std::thread::hardware_concurrency()); vector<std::thread> t; for (int i = 0; i < k; i++) t.emplace_back([=] { for (int y = i; y < N; y += k) f(y); }); for (auto &a : t) a.join(); }

// broken faces: the highest of many tilted, slightly domed planes, so faces meet in sharp ridges and notches without steps. x, y in cells of the size sx, sy m; tilt = slope of the faces; id = which face
static F faces(F x, F y, int n, int m, F sx, F sy, F tilt, uint32_t s, uint32_t &id, F dome = .75f)
{
    int i = (int)floorf(x), j = (int)floorf(y); F best = -99; for (int q = -2; q < 3; q++) for (int p = -2; p < 3; p++)
    { int a = wrap(i + p, n), b = wrap(j + q, m); F dx = (x - i - p - R(a, b, s)) * sx, dy = (y - j - q - R(a, b, s + 1)) * sy, gx = (R(a, b, s + 2) - .5f) * 2 * tilt, gy = (R(a, b, s + 3) - .62f) * 2 * tilt, h = (R(a, b, s + 4) - .5f) * .5f * tilt * sy + gx * dx + gy * dy - dome * tilt * (dx * dx / sx + dy * dy / sy);
      if (h > best) best = h, id = H(a, b, s + 5); }
    return best;
}
static void rock()
{
    const F W = 4; static const int n[] = {2, 5, 14, 58}, m[] = {4, 11, 37, 120}; static const F tilt[] = {.55f, .50f, .40f, .26f};           // cells across and up: lying slabs, as bedded stone breaks
    rows([&](int y) { for (int x = 0; x < N; x++)
    {
        F u = (x + .5f) / N, v = (y + .5f) / N, wu = u + .034f * fbm(u, v, 4, 7, 11, .55f), wv = v + .022f * fbm(u, v, 4, 7, 23, .55f), h = 0, tone = 0, worn = ss(-.45f, .25f, fbm(u, v, 3, 4, 31));
        for (int k = 0; k < 4; k++) { uint32_t id; F a = k < 1 ? 1 : k == 1 ? lerp(1, .6f, worn) : lerp(1, .10f, worn); h += a * faces(wu * n[k], wv * m[k], n[k], m[k], W / n[k], W / m[k], tilt[k], 100 + 10 * k, id); tone += ((id >> 8 & 255) / 255.f - .5f) * (k < 2 ? .10f : .06f); }
        // beds: steps along lines that run nearly level, here and there
        F bed = (v + .05f * fbm(u, v, 2, 4, 71)) * 9, t = bed - floorf(bed), on = ss(-.1f, .5f, noise(u * 3, floorf(bed) * .37f, 3, 999, 72)); h += .05f * on * (ss(0, .06f, t) - t);
        // a few long cracks
        Cell c0 = cell(wu * 2, wv * 3, 2, 3, 500); F e = c0.edge * W / 3, open = ss(-.05f, .45f, noise(u * 5, v * 5, 5, 5, 61)), cw = .0035f + .007f * ss(-.4f, .6f, noise(u * 23, v * 23, 23, 23, 62)), crack = open * (1 - ss(0, cw, e + .004f * noise(u * 90, v * 90, 90, 90, 63))); h -= .04f * crack + .012f * open * (1 - ss(0, .06f, e));
        h += .016f * fbm(u, v * 1.0f, 6, 6, 205, .55f); F grain = fbm(u, v, 48, 5, 200, .62f); h += .0034f * grain * lerp(1, .7f, worn); F pit = ss(.35f, .75f, fbm(u, v, 90, 2, 210)); h -= .002f * pit;
        C c = mix({.44f, .42f, .385f}, {.365f, .36f, .355f}, ss(-.4f, .4f, fbm(u, v, 2, 4, 220))); c = mix(c, {.45f, .365f, .285f}, .5f * ss(.05f, .8f, fbm(u, v, 3, 6, 230)));      // grey, blue-grey, rust
        c = mul(c, 1 + tone + .14f * grain - .13f * pit + .10f * fbm(u, v, 9, 4, 240)); c = mul(c, 1 - .5f * crack);
        F *p = P(x, y); p[0] = c.r; p[1] = c.g; p[2] = c.b; p[3] = h; p[4] = 0;
    } });
    // lichen: round patches with frayed edges, more on faces than in cracks
    std::mt19937 q(5); std::uniform_real_distribution<F> r(0, 1); struct L { F x, y, a; int k; }; vector<L> ls; for (int i = 0; i < 420; i++) { F t = r(q); ls.push_back({r(q), r(q), .012f + .075f * t * t * t, (int)(r(q) * 24)}); }
    rows([&](int y) { for (int x = 0; x < N; x++) { F u = (x + .5f) / N, v = (y + .5f) / N, f = fbm(u, v, 60, 4, 300, .6f), *p = P(x, y); for (auto &l : ls) { F dx = u - l.x, dy = v - l.y; dx -= roundf(dx); dy -= roundf(dy); F d = sqrtf(dx * dx + dy * dy) * W / l.a; if (d > 1.6f) continue;
        F in = ss(1.05f, .85f, d + .38f * f); if (in <= 0) continue; C k = l.k < 15 ? C{.60f, .62f, .55f} : l.k < 23 ? C{.42f, .44f, .34f} : C{.56f, .43f, .22f}; k = mul(k, .85f + .25f * f + .12f * sinf(d * 9)); C a = mix({p[0], p[1], p[2]}, k, .5f * in); p[0] = a.r; p[1] = a.g; p[2] = a.b; p[3] += .0012f * in * (1 + f); p[4] = std::max(p[4], in); } } });
}

static void meadow()
{
    const F W = 2, M = N / W; rows([&](int y) { for (int x = 0; x < N; x++) { F u = (x + .5f) / N, v = (y + .5f) / N, f = fbm(u, v, 5, 8, 1, .55f), *p = P(x, y); C c = mix({.17f, .125f, .085f}, {.25f, .19f, .13f}, cl(.5f + .6f * f)); p[0] = c.r; p[1] = c.g; p[2] = c.b; p[3] = .014f * f; p[4] = 0; } });
    std::mt19937 q(9); std::uniform_real_distribution<F> r(0, 1); auto put = [&](int x, int y, F z, C c, F what) { F *p = P(x, y); if (z > p[3]) { p[0] = c.r; p[1] = c.g; p[2] = c.b; p[3] = z; p[4] = what; } };
    // crumbs of soil, then pebbles: lumpy balls half sunk in
    auto ball = [&](F x, F y, F a, F sink, C c, F what, F rough) { F z0 = P((int)(x * M), (int)(y * M))[3] - a * sink, e = .7f + .3f * r(q), t = r(q) * 3.14f, cs = cosf(t), sn = sinf(t); int k = (int)(a * M * 1.4f) + 1, X = (int)(x * M), Y = (int)(y * M); uint32_t s = q();
        for (int j = -k; j <= k; j++) for (int i = -k; i <= k; i++) { F dx = i / M, dy = j / M, p = (dx * cs + dy * sn) / a, w = (dy * cs - dx * sn) / a / e, n = noise(p * 1.7f + 50, w * 1.7f + 50, 999, 999, s), d = p * p + w * w + rough * n; if (d >= 1) continue; F z = z0 + a * .8f * sqrtf(1 - d); put(X + i, Y + j, z, mul(c, .8f + .35f * sqrtf(1 - d) + .15f * n), what); } };
    for (int i = 0; i < 52000; i++) { F t = r(q), a = .0012f + .009f * t * t * t * t * t; ball(r(q) * W, r(q) * W, a, .35f, mul(mix({.16f, .115f, .075f}, {.30f, .23f, .16f}, r(q)), .8f + .4f * r(q)), 0, .5f); }
    for (int i = 0; i < 130; i++) { F t = r(q); ball(r(q) * W, r(q) * W, .004f + .017f * t * t * t, .5f, mix({.42f, .40f, .37f}, {.36f, .29f, .23f}, r(q)), .3f, .25f); }
    // a stem: a bent ribbon that lies on whatever is below its two ends and its middle
    auto stem = [&](F x, F y, F t, F len, F w, F bend, F lift, C a, C b, F what) { int n = (int)(len * M * 1.3f) + 2; F X = x, Y = y, dt = bend / n, st = len / n, z0 = P((int)(X * M), (int)(Y * M))[3], z1 = P((int)((X + cosf(t + bend / 2) * len) * M), (int)((Y + sinf(t + bend / 2) * len) * M))[3], ph = r(q) * 6;
        for (int i = 0; i < n; i++, t += dt) { F s = (F)i / n, half = .5f * w * (what > .8f ? (1 - s * .9f) : ss(0, .04f, s) * ss(1, .8f, s) * .7f + .3f), z = lerp(z0, z1, s) + .0015f + lift * 4 * s * (1 - s) + (what > .8f ? lift * 2 * s : 0); X += cosf(t) * st; Y += sinf(t) * st; int k = (int)(half * M) + 1; C c = mul(mix(a, b, s), .92f + .08f * sinf(ph + s * 9));
            for (int j = -k; j <= k; j++) for (int l = -1; l <= 1; l++) { F o = j / M / half; if (fabsf(o) > 1) continue; put((int)((X - sinf(t) * j / M) * M + l * .4f * cosf(t)), (int)((Y + cosf(t) * j / M) * M + l * .4f * sinf(t)), z + .35f * w * (1 - o * o), mul(c, 1 - .22f * (1 - fabsf(o)) * (fabsf(o) < .25f) - .12f * fabsf(o)), what); } } };
    auto way = [&](F x, F y) { return 2.2f * fbm(x / W, y / W, 3, 3, 40) * 3 + (r(q) - .5f) * 2.6f; };          // stems lie roughly along their neighbours
    for (int i = 0; i < 15000; i++) { F x = r(q) * W, y = r(q) * W, k = r(q), old = r(q); if (fbm(x / W, y / W, 4, 3, 41) < -.45f + .5f * r(q)) continue; C a = mix({.52f, .43f, .27f}, {.31f, .25f, .17f}, old), b = mul(mix(a, {.40f, .34f, .24f}, .5f), .8f + .3f * r(q)); stem(x, y, way(x, y), .03f + .13f * k * k, .0014f + .0026f * r(q), (r(q) - .5f) * 1.6f, .003f + .008f * r(q) * r(q), a, b, .5f); }
    for (int i = 0; i < 260; i++) { F x = r(q) * W, y = r(q) * W; int n = 4 + (int)(r(q) * 9); C g = mix({.20f, .27f, .09f}, {.33f, .37f, .15f}, r(q)); for (int j = 0; j < n; j++) stem(x + (r(q) - .5f) * .02f, y + (r(q) - .5f) * .02f, r(q) * 6.28f, .02f + .06f * r(q), .002f + .0022f * r(q), (r(q) - .5f), .006f + .012f * r(q), mul(g, .7f), mul(g, 1.05f), 1); }
}
// cliff: 64 m wide, 3 cm a point, up is up. Buttresses with chimneys between them, beds 2 to 8 m thick that step in and out, upright joints that split them into blocks, slabs broken off at three sizes, rubble on the ledges and in the hollows, stains below them.
static vector<F> soft(vector<F> a, int r)          // blurred, without a seam: three box passes each way
{
    for (int k = 0; k < 3; k++) for (int d = 0; d < 2; d++) { vector<F> b(a.size()); rows([&](int j) { auto at = [&](int i) -> size_t { i = wrap(i, N); return d ? (size_t)i * N + j : (size_t)j * N + i; }; double s = 0; for (int i = -r; i <= r; i++) s += a[at(i)]; for (int i = 0; i < N; i++) { b[at(i)] = s / (2 * r + 1); s += a[at(i + r + 1)] - a[at(i - r)]; } }); a.swap(b); }
    return a;
}
static void cliff()
{
    const F W = 64; std::mt19937 q(21); std::uniform_real_distribution<F> r(0, 1); struct J { F x, out, gx, gy, tone, lean; }; struct B { F y, out, tone; vector<J> j; }; vector<B> beds;
    for (F y = 0; y < W - 2.5f;) { B b = {y, (r(q) - .5f) * 2.0f, r(q) - .5f, {}}; F t = r(q); y += 2.0f + 6.5f * t * t; F x = r(q) * 5; while (x < W - 2.5f) { b.j.push_back({x, (r(q) - .5f) * 1.7f - (r(q) < .2f ? 1.3f : 0), (r(q) - .5f) * .7f, .08f - .42f * r(q), r(q) - .5f, (r(q) - .5f) * .7f}); F s = r(q); x += 2.5f + 11 * s * s; } beds.push_back(b); }
    int nb = beds.size(); vector<F> h((size_t)N * N), dirt((size_t)N * N);
    rows([&](int y) { for (int x = 0; x < N; x++)
    {
        F u = (x + .5f) / N, v = 1 - (y + .5f) / N, X = u * W, Y = v * W, wx = 1.5f * fbm(u, v, 5, 7, 11, .55f), wy = 1.3f * fbm(u, v, 3, 7, 23, .5f), fault = 1.7f * tanhf(9 * noise(u * 3 + v * 1, v * 2, 3, 2, 52)), Yw = fmodf(Y + wy + fault + W, W), cx = X + wx;
        int b = nb - 1; for (int i = 0; i < nb; i++) if (beds[i].y <= Yw) b = i; const B &bd = beds[b]; F lo = Yw - bd.y; if (lo < 0) lo += W; F top = (b + 1 < nb ? beds[b + 1].y : beds[0].y + W), thick = top - bd.y; F up = thick - lo;          // lo: above the bed's foot, up: below its top
        F Xw = fmodf(cx + 2 * W, W); int k = bd.j.size() - 1; for (int i = 0; i < (int)bd.j.size(); i++) if (bd.j[i].x + bd.j[i].lean * lo <= Xw) k = i; const J &j = bd.j[k], &jn = bd.j[(k + 1) % bd.j.size()]; F x0 = j.x + j.lean * lo, x1 = jn.x + jn.lean * lo; F d0 = Xw - x0, d1 = x1 - Xw; if (d0 < 0) d0 += W; if (d1 < 0) d1 += W; F wide = d0 + d1, e = std::min(d0, d1);
        F butt = 1.3f * noise(u * 4 + .4f * fbm(u, v, 2, 3, 41), v * 1, 4, 1, 42), chim = fabsf(noise(u * 5 + .25f * fbm(u, v, 4, 4, 43), v * 2, 5, 2, 44)); F g = 1.5f * butt - 2.3f * (1 - ss(0, .20f, chim)) * ss(-.5f, .3f, noise(u * 3, v * 2, 3, 2, 45));
        F hard = ss(-.05f, .55f, fbm(u, v, 3, 5, 46));          // where the beds show; elsewhere broken rock without order
        F blk = bd.out + .8f * j.out + j.gx * (d0 - wide * .5f) + j.gy * (lo - thick * .5f); F open = ss(-.1f, .5f, noise(u * 11, v * 11, 11, 11, 53)); blk -= .55f * (1 - ss(0, .7f, up)) + open * (.40f * expf(-e * e / .02f) + .30f * expf(-lo * lo / .02f));          // rounded top, open joints, a gap under the foot
        uint32_t i0, i1, i2, i3; F ux = cx / W, uy = (Y + wy) / W;          // slabs in three leaning sets
        F fa = faces(ux * 5 + uy * 2, uy * 6, 5, 6, W / 5, W / 6, .75f, 140, i3, .30f), f0 = faces(ux * 11 - uy * 4, uy * 10, 11, 10, W / 11, W / 10, .75f, 100, i0, .30f), f1 = faces(ux * 27 + uy * 11, uy * 25, 27, 25, W / 27, W / 25, .70f, 110, i1, .30f), f2 = faces(ux * 83 - uy * 20, uy * 79, 83, 79, W / 83, W / 79, .6f, 120, i2, .35f); uint32_t i4; F f3 = faces(ux * 230 + uy * 40, uy * 250, 230, 250, W / 230, W / 250, .5f, 130, i4, .4f), worn = ss(-.3f, .5f, fbm(u, v, 6, 4, 47));
        F z = g + lerp(.10f, .85f, hard) * blk + .55f * fa + lerp(.75f, .30f, hard) * f0 + lerp(.8f, .5f, hard) * f1 + lerp(.9f, .35f, worn) * f2 + lerp(.8f, .15f, worn) * f3 + .05f * fbm(u, v, 40, 5, 48, .6f);
        h[(size_t)y * N + x] = z; F *p = P(x, y); auto R1 = [](uint32_t i) { return (i >> 8 & 255) / 255.f - .5f; };
        p[0] = bd.tone * .20f * lerp(.4f, 1, hard) + j.tone * .13f * hard + R1(i0) * .12f * (1 - hard) + R1(i1) * .09f + R1(i2) * .06f + .09f * fbm(u, v, 60, 5, 49, .6f); p[1] = fbm(u, v, 2, 5, 50); p[2] = fbm(u, v, 4, 5, 51);
    } });
    const F M = N / W; { auto w4 = soft(h, (int)(2.6f * M)); rows([&](int y) { for (int x = 0; x < N; x++) { size_t i = (size_t)y * N + x; F d = w4[i] - h[i]; if (d > .9f) h[i] = w4[i] - .9f - 1.1f * tanhf((d - .9f) / 2.2f); } }); }          // chimneys at most 2 m deep: deeper ones were black holes
    auto wide = soft(h, (int)(1.1f * M)), near = soft(h, (int)(.35f * M));
    rows([&](int y) { for (int x = 0; x < N; x++) { size_t i = (size_t)y * N + x; F u = (x + .5f) / N, v = 1 - (y + .5f) / N, below = near[(size_t)wrap(y + (int)(.5f * M), N) * N + x] - near[(size_t)wrap(y - (int)(.5f * M), N) * N + x];          // > 0: a ledge, the rock steps back going up
        F m = ss(.18f, .75f, wide[i] - h[i] + .35f * cl(below) + .12f * fbm(u, v, 30, 4, 60)); uint32_t a, b; F s = .30f * faces(u * 150, v * 150, 150, 150, W / 150, W / 150, 1.0f, 61, a, .5f) + .4f * faces(u * 390, v * 390, 390, 390, W / 390, W / 390, 1.0f, 71, b, .5f); h[i] = lerp(h[i], wide[i] - .42f + s, m * .8f); dirt[i] = m; P(x, y)[3] = ((a >> 8 & 255) / 255.f - .5f) * .3f + ((b >> 8 & 255) / 255.f - .5f) * .3f; } });
    vector<F> run((size_t)N * N); rows([&](int x) { F s = 0; for (int k = 0; k < 2 * N; k++) { int y = k % N; F wet = ss(.05f, .45f, noise((x + .5f) / N * 150, 0, 150, 9, 80)) * .5f + .5f * ss(-.1f, .6f, noise((x + .5f) / N * 47, 0, 47, 9, 81)); s = std::max(s * (1 - 1 / (7.f * M)), dirt[(size_t)y * N + x] * wet); run[(size_t)y * N + x] = s; } });          // stains run down from ledges, 7 m long
    rows([&](int y) { for (int x = 0; x < N; x++) { size_t i = (size_t)y * N + x; F *p = P(x, y), m = dirt[i], st = run[i] * (1 - m), u = (x + .5f) / N, v = 1 - (y + .5f) / N; C c = mix({.43f, .415f, .385f}, {.36f, .36f, .36f}, ss(-.4f, .4f, p[1])); c = mix(c, {.44f, .37f, .30f}, .45f * ss(.05f, .7f, p[2])); c = mul(c, 1 + p[0] * 1.2f); c = mul(c, 1 - .30f * st * (.75f + .5f * fbm(u, v, 80, 3, 82)));
        C d = mul(mix({.41f, .385f, .345f}, {.33f, .30f, .26f}, ss(-.4f, .4f, p[2])), 1 + p[3]); c = mix(c, d, m * .85f); p[0] = c.r; p[1] = c.g; p[2] = c.b; p[3] = h[i]; p[4] = m; } });
}
// turf: 32 m wide, grassland from some way off, where no blades are drawn: tussocks, hollows between them, dry and lush patches, a few bare spots
static void turf()
{
    const F W = 32; rows([&](int y) { for (int x = 0; x < N; x++)
    {
        F u = (x + .5f) / N, v = (y + .5f) / N, wu = u + .012f * fbm(u, v, 8, 5, 11, .55f), wv = v + .012f * fbm(u, v, 8, 5, 23, .55f), lush = fbm(u, v, 3, 6, 31, .55f), rough = ss(-.35f, .35f, fbm(u, v, 5, 4, 41)); uint32_t i0, i1, i2;
        F a = faces(wu * 17, wv * 17, 17, 17, W / 17, W / 17, .16f, 100, i0, 1.6f), b = faces(wu * 52, wv * 52, 52, 52, W / 52, W / 52, .34f, 110, i1, 1.8f), c = faces(wu * 150, wv * 150, 150, 150, W / 150, W / 150, .5f, 120, i2, 1.8f), g = fbm(u, v, 300, 3, 200, .7f);
        F h = .22f * fbm(u, v, 4, 4, 51) + a * .8f + b * lerp(.35f, 1, rough) + c * .8f + .018f * g; auto R1 = [](uint32_t i) { return (i >> 8 & 255) / 255.f - .5f; };
        C k = mix({.30f, .36f, .19f}, {.43f, .42f, .22f}, ss(-.5f, .5f, -lush + .5f * R1(i1))); k = mix(k, {.50f, .45f, .28f}, .55f * ss(.2f, .8f, fbm(u, v, 11, 5, 61)) ); k = mul(k, 1 + .22f * R1(i0) + .30f * R1(i1) + .22f * R1(i2) + .20f * g + 1.1f * (b + .03f)); F bare = ss(.62f, .85f, fbm(u, v, 13, 5, 71, .6f)); k = mix(k, {.30f, .24f, .17f}, bare * .8f); h -= .05f * bare;
        F *p = P(x, y); p[0] = k.r; p[1] = k.g; p[2] = k.b; p[3] = h; p[4] = bare;
    } });
}
int main(int c, char **v) { N = atoi(v[2]); px.assign((size_t)N * N * 5, 0); !strcmp(v[1], "rock") ? rock() : !strcmp(v[1], "cliff") ? cliff() : !strcmp(v[1], "turf") ? turf() : meadow(); FILE *f = fopen(v[3], "wb"); fwrite(px.data(), 4, px.size(), f); fclose(f); }
