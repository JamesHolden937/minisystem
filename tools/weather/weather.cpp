// weather bench IN                     ms a step on one thread, every level
// weather rain IN LEVEL [DAYS] [knob=value ..]  rain at the space center and by latitude
// weather run IN LEVEL DAYS STEP EVERY OUT [SKIP] [knob=value ..]   days of 86400 s; writes a picture (15 x uint8 planes, see put()) every EVERY s after SKIP days, means to OUT.mean
#include "weather.h"
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <vector>
#include <string>
using namespace wx;
static double now() { return std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now().time_since_epoch()).count(); }
static bool load(Weather& w, const char* file, int level) {    // file and memory stay until the end
    FILE* f = fopen(file, "rb"); if (!f) return false; fseek(f, 0, SEEK_END); const size_t n = ftell(f); rewind(f); char* in = new char[n]; if (fread(in, 1, n, f) != n) return false; fclose(f); const size_t m = Weather::need(in); void* p = aligned_alloc(64, m); memset(p, 0, m); return w.open(in, n, p, level); }
static bool knob(Knobs& K, const char* a) { char k[32]; float v; if (sscanf(a, "%31[^=]=%f", k, &v) != 2) return false; std::string s = k;
    if (s == "ld") K.ld = v; else if (s == "warm") K.warm = v; else if (s == "drag") K.drag = v; else if (s == "high") K.high = v; else if (s == "hill") K.hill = v; else if (s == "latent") K.latent = v; else if (s == "pour") K.pour = v; else if (s == "rate") K.rate = v; else if (s == "wet") K.wet = v; else if (s == "clear") K.clear = v; else if (s == "deep") K.deep = v; else if (s == "lift") K.lift = v; else if (s == "lcl") K.lcl = v; else if (s == "misty") K.misty = v; else if (s == "burst") K.burst = v; else if (s == "gather") K.gather = v; else if (s == "line") K.line = v; else if (s == "arms") K.arms = v; else if (s == "cyclone") K.cyclone = v; else if (s == "crisp") K.crisp = v; else if (s == "even") K.even = v; else if (s == "swirl") K.swirl = v; else if (s.size() == 5 && s.compare(0, 4, "want") == 0 && s[4] >= '0' && s[4] < '6') K.want[s[4] - '0'] = v; else if (s == "broadly") K.broadly = v; else return false; return true; }
int main(int n, char** a) {
    if (n < 3) return 2; std::string m = a[1];
    if (m == "bench") for (int lev = 1; lev <= 3; lev++) {
        Weather w; if (!load(w, a[2], lev)) return 1; for (int i = 0; i < 100; i++) w.step(900); std::vector<double> t; for (int i = 0; i < 200; i++) { double s = now(); w.step(900); t.push_back(now() - s); } std::sort(t.begin(), t.end());
        printf("%4d x %3d  level %d  median %6.2f ms  worst %6.2f ms  memory %.0f MB\n", w.W, w.H, lev, t[100], t[199], w.bytes / 1e6); }
    if (m == "check") {                                      // the same twice; the same after a save and a load; how fast a small difference grows
        Weather a1, b1; if (!load(a1, a[2], 3) || !load(b1, a[2], 3)) return 1; auto same = [&] { return !memcmp(a1.q1, b1.q1, a1.N * 4) && !memcmp(a1.w, b1.w, a1.N * 4) && !memcmp(a1.rain, b1.rain, a1.N * 4); };
        for (int i = 0; i < 960; i++) a1.step(900), b1.step(900); printf("two runs, 10 days: %s\n", same() ? "identical" : "DIFFERENT");
        std::vector<char> save; a1.state([&](float* p, size_t n) { save.insert(save.end(), (char*)p, (char*)p + n); }); for (int i = 0; i < 480; i++) a1.step(900);
        for (int i = 0; i < 300; i++) b1.step(900); size_t at = 0; b1.state([&](float* p, size_t n) { memcpy(p, &save[at], n); at += n; }); for (int i = 0; i < 480; i++) b1.step(900); printf("saved, loaded over other weather, 5 days on: %s (%.1f MB raw)\n", same() ? "identical" : "DIFFERENT", save.size() / 1e6);
        Weather c1; if (!load(c1, a[2], 3)) return 1; c1.time = a1.time - 20 * DAY; auto gap = [&](const float* x, const float* y) { double s = 0, t = 0, u = 0, v = 0, w = 0, g = 0; for (int j = 0; j < a1.H; j++) for (int i = 0; i < a1.W; i++) { size_t c = (size_t)j * a1.W + i; double k = a1.cosl[j]; g += k; s += k * x[c]; t += k * y[c]; u += k * x[c] * x[c]; v += k * y[c] * y[c]; w += k * x[c] * y[c]; } s /= g; t /= g; return (w / g - s * t) / sqrt((u / g - s * s) * (v / g - t * t)); };
        double s0 = now(); int d = 0; for (; d < 20; d++) { for (int i = 0; i < 96; i++) c1.step(900); if (d == 1 || d == 4 || d == 9 || d == 19) { double r = 0, h = 0, g = 0; for (int j = 0; j < c1.H; j++) for (int i = 0; i < c1.W; i++) { size_t c = (size_t)j * c1.W + i; g += c1.cosl[j]; r += c1.cosl[j] * c1.rain[c]; h += c1.cosl[j] * c1.w[c] / c1.full[c]; } printf("  started from nothing, after %2d days (%.1f s of work): rain %.0f mm/yr, humidity %.2f\n", d + 1, (now() - s0) / 1e3, r / g * 8760, h / g); } }
        printf("  water's pattern then against a run of 15 days: %.2f (1 = the same)\n", gap(c1.w, a1.w));
    }
    if (m == "pack") {                                      // the game's save: how far the weather drifts from the unsaved one
        Weather x, y; if (!load(x, a[2], 3) || !load(y, a[2], 3)) return 1; for (int i = 0; i < 960; i++) x.step(900); std::vector<char> b(x.packed()); x.pack(b.data()); if (!y.unpack(b.data(), b.size())) return 1;
        for (int h = 1; h <= 192; h++) { x.step(900); y.step(900); if (h == 1 || h == 8 || h == 96 || h == 192) { double d = 0, s = 0; for (size_t i = 0; i < x.N; i++) d += fabsf(x.low[i] - y.low[i]), s += x.low[i]; printf("%5.1f h after loading: low cloud differs by %.4f of %.3f\n", h / 4., d / x.N, s / x.N); } } printf("%.1f MB\n", b.size() / 1e6); }
    if (m == "mist") {                                      // weather mist IN LEVEL [DAYS]: how much mist by the hour, after 10 days
        Weather w; if (!load(w, a[2], atoi(a[3]))) return 1; const int days = n > 4 ? atoi(a[4]) : 40; const char* name[] = {"land", "damp land", "desert", "shore", "sea", "cold sea", "space center", "tropical sea"}; double s[8][9] = {}, g[8][9] = {}, thick[8][9] = {}, br[9] = {}, bg = 0, du = 0, sn = 0, fl = 0, ga = 0; const int kj = (90.1 / 180) * w.H, ki = (180 - 74.56) / 360 * w.W;
        for (int k = 0; k < days * 96; k++) { w.step(900); if (k < 960 || k % 2) continue; const double t = w.time / SOLAR;
            for (int j = 0; j < w.H; j++) for (int i = 0; i < w.W; i++) { size_t c = (size_t)j * w.W + i; const double q = w.cosl[j]; if (fabs(w.lat[j]) > 1.22) continue; double h = (i + .5) / w.W + t; h -= floor(h); const int b = (int)(h * 9); const bool sea = w.sea[c] > .5; const float f = w.fog[c];     // the sun stands over longitude 0 at time 0: h = 0 is midnight
                auto add = [&](int z) { s[z][b] += q * f; thick[z][b] += q * (f > .4f); g[z][b] += q; }; if (!sea) { add(0); if (w.damp[c] > .55f) add(1); if (w.sand[c] > .5f) add(2); } else { add(4); if (fabs(w.lat[j]) < .35) add(7); if (w.sst[c] < -2) add(5); } if (w.bx[c] * w.bx[c] + w.by[c] * w.by[c] > .4f && !sea) add(3); if (abs(j - kj) <= 1 && abs(i - ki) <= 1 && !sea) add(6);
                ga += q; du += q * (w.dust[c] > .3f) * (w.sand[c] > .3f); bg += q * (w.sand[c] > .3f); sn += q * (w.snow[c] > 5) * !sea; fl += q * w.bolts[c]; if (!sea) br[b] += q * w.base[c]; } }
        printf("mist by local hour, share of the area with thick mist, %%  (day of 9 hours: 0 = midnight, 2.25 = sunrise, 4.5 = noon, 6.75 = sunset)\n%14s", ""); for (int b = 0; b < 9; b++) printf("%4d-%d", b, b + 1); printf("\n"); for (int z = 0; z < 8; z++) { printf("%14s", name[z]); for (int b = 0; b < 9; b++) printf("%6.1f", 100 * thick[z][b] / std::max(g[z][b], 1e-9)); printf("\n"); }
        printf("%14s", "cloud base, m"); for (int b = 0; b < 9; b++) printf("%6.0f", br[b] / g[0][b]); printf("\ndust in %.1f %% of the deserts, snow lies on %.1f %% of the globe within 70 deg, %.2f flashes per 1000 km2 and hour\n", 100 * du / bg, 100 * sn / ga, fl / ga); }
    if (m == "rain") {                                      // weather rain IN LEVEL [DAYS] [knob=value ..]: how often and how much it rains at the space center and elsewhere, after 10 days
        Weather w; const int days = n > 4 ? atoi(a[4]) : 130; for (int i = 5; i < n; i++) if (!knob(w.K, a[i])) return 3; if (!load(w, a[2], atoi(a[3]))) return 1;
        const int kj = (90.1 / 180) * w.H, ki = (180 - 74.56) / 360 * w.W; const float at[] = {.04f, .1f, .2f, .5f, 1};
        const char* name[] = {"space center", "land 0-5", "sea 0-5", "land 5-15", "land 15-30", "land 30-60", "sea 30-60"};
        double s[7][5] = {}, mm[7] = {}, g[7] = {}, wide[7] = {}, tone[7] = {}, tall[7] = {}, hr[9] = {}, hg[9] = {}, rh[7] = {}, up[7] = {}, dv[7] = {};
        for (int k = 0; k < days * 96; k++) { w.step(900); if (k < 960) continue; const double t = w.time / SOLAR;
            for (int j = 0; j < w.H; j++) { const double la = fabs(w.lat[j]) * 180 / PI; if (la > 60) continue; for (int i = 0; i < w.W; i++) { size_t c = (size_t)j * w.W + i; const bool sea = w.sea[c] > .5; const double q = w.cosl[j]; const float r = w.rain[c];
                const float wd = ramp(r, .2f, 1.4f) * ramp(w.tone[c], .3f, .7f) * .75f;
                auto add = [&](int z) { g[z] += q; mm[z] += q * r; for (int h = 0; h < 5; h++) s[z][h] += q * (r > at[h]); wide[z] += q * (wd > .05f); tone[z] += q * w.tone[c]; tall[z] += q * w.tall[c]; rh[z] += q * w.w[c] / w.full[c]; up[z] += q * w.up[c]; dv[z] += q * w.div[c]; };
                if (abs(j - kj) <= 1 && abs(i - ki) <= 1 && !sea) { add(0); double h = (i + .5) / w.W + t; h -= floor(h); hr[(int)(h * 9)] += r > .1f; hg[(int)(h * 9)]++; }
                if (la < 5) add(sea ? 2 : 1); else if (la < 15) { if (!sea) add(3); } else if (la < 30) { if (!sea) add(4); } else add(sea ? 6 : 5); } } }
        printf("%14s%8s  share of time, %%, with rain over  %4s %5s %5s %5s %5s%8s%7s%7s%7s%9s%9s\n", "", "mm/yr", ".04", ".1", ".2", ".5", "1 mm/h", "wide", "rank", "towers", "humid", "up mm/s", "div e-6");
        for (int z = 0; z < 7; z++) { printf("%14s%8.0f%36s", name[z], mm[z] / g[z] * 8760, ""); for (int h = 0; h < 5; h++) printf("%6.1f", 100 * s[z][h] / g[z]); printf("%8.1f%7.2f%7.2f%7.2f%9.2f%9.2f\n", 100 * wide[z] / g[z], tone[z] / g[z], tall[z] / g[z], rh[z] / g[z], 1000 * up[z] / g[z], 1e6 * dv[z] / g[z]); }
        printf("space center by local hour, rain over .1 mm/h, %% (0 = midnight, 4.5 = noon of 9):"); for (int b = 0; b < 9; b++) printf("%6.1f", 100 * hr[b] / hg[b]); printf("\n"); }
    if (m == "run" && n >= 8) {
        Weather w; int skip = n > 8 ? atoi(a[8]) : 0;
        for (int i = 9; i < n; i++) if (!knob(w.K, a[i])) return 3;
        if (!load(w, a[2], atoi(a[3]))) return 1; double days = atof(a[4]); float dt = atof(a[5]), every = atof(a[6]); FILE* o = fopen(a[7], "wb"); long steps = (long)(days * DAY / dt), k = std::max(1L, (long)(every / dt)); std::vector<uint8_t> b(w.N); std::vector<double> mr(w.N), ml(w.N), mk(w.N), mu(w.N); long cnt = 0, resets = 0;
        for (long i = 0; i < steps; i++) {
            w.step(dt); if (w.calmed) resets++;
            if (i % (long)(DAY / dt * std::max(1., days / 12)) == 0) { double r = 0, lo = 0, ar = 0, ke = 0, rh = 0; float top = 0, bot = 0, ps = 0; for (int j = 0; j < w.H; j++) for (int x = 0; x < w.W; x++) { size_t c = (size_t)j * w.W + x; double g = w.cosl[j]; ar += g; r += g * w.rain[c]; lo += g * w.low[c]; rh += g * w.w[c] / w.full[c]; float s = hypotf(w.lu[c], w.lv[c]); ke += g * s; top = std::max(top, hypotf(w.u1[c], w.v1[c])); bot = std::max(bot, s); ps = std::max(ps, fabsf(w.up[c])); }
                printf("day %6.1f  rain %5.0f mm/yr  low cloud %.2f  humidity %.2f  low wind mean %4.1f max %5.1f  high wind max %5.1f  rising max %.3f\n", w.time / DAY, r / ar * 24 * 365, lo / ar, rh / ar, ke / ar, bot, top, ps); fflush(stdout); if (!(r == r)) return 4; }
            if (w.time < skip * DAY) continue; cnt++; for (size_t c = 0; c < w.N; c++) mr[c] += w.rain[c], ml[c] += w.low[c], mk[c] += w.u1[c], mu[c] += w.lu[c];
            if (every > 0 && i % k == 0) { auto put = [&](const float* f, float lo, float hi) { for (size_t c = 0; c < w.N; c++) b[c] = (uint8_t)(clamp((f[c] - lo) / (hi - lo), 0, 1) * 255 + .5f); fwrite(b.data(), 1, w.N, o); };
                put(w.low, 0, 1); put(w.tall, 0, 1); put(w.cirrus, 0, 1); put(w.rain, 0, 5); put(w.warm, -12, 12); put(w.lu, -40, 40); put(w.lv, -40, 40); put(w.fog, 0, 1); put(w.dust, 0, 1); put(w.bolts, 0, 12); put(w.snow, 0, 50); { static std::vector<float> h; h.resize(w.N); for (size_t c = 0; c < w.N; c++) h[c] = w.w[c] / w.full[c]; put(h.data(), 0, 1); } put(w.mild, -30, 35); put(w.front, 0, 1); put(w.tone, 0, 1); }
        }
        if (resets) printf("winds broke and were started anew: %ld times\n", resets);
        fclose(o); std::vector<float> f(w.N); FILE* q = fopen((std::string(a[7]) + ".mean").c_str(), "wb"); for (auto* v : {&mr, &ml, &mk, &mu}) { for (size_t c = 0; c < w.N; c++) f[c] = (*v)[c] / cnt; fwrite(f.data(), 4, w.N, q); } fclose(q);
    }
}
