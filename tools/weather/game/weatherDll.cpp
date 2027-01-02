// The simulation as a Windows DLL (the game runs under Proton) without a C runtime. One Weather only; every call comes from the plugin's own thread (Weather.cs). Built by build.sh.
#include "../weather.h"
#define API extern "C" __declspec(dllexport)
static wx::Weather W;
API long long wxNeed(const void* in) { return wx::Weather::need(in); }                          // bytes of memory it wants, 64-aligned and zeroed
// The first line sets the knobs: without a C runtime nothing runs a static object's start-up code, and clang leaves such code as soon as a knob is an array: all knobs were 0 and the weather not a number
API int wxOpen(const void* in, long long length, void* memory) { W = wx::Weather(); return W.open(in, length, memory, 3); }
API void wxReset(unsigned seed, double time) { W.reset(seed); W.time = time; }
static void quick() { unsigned m; __asm__ volatile("stmxcsr %0" : "=m"(m)); m |= 0x8040; __asm__ volatile("ldmxcsr %0" : : "m"(m)); }        // numbers next to zero count as zero, as in the offline build
API int wxStep(float dt) { quick(); W.step(dt); return W.calmed; }
API double wxTime() { return W.time; }
API void wxPace(float pace) { W.K.pace = pace; }
API void wxClock(double time) { W.time = time; }
API long long wxPacked() { return W.packed(); }
API void wxPack(void* to) { W.pack(to); }
API int wxUnpack(const void* from, long long length) { return W.unpack(from, length); }
static inline unsigned short half(float f) {                // no NaN here; tiny numbers become 0
    const int i = wxInt(f), s = (i >> 16) & 0x8000; int e = ((i >> 23) & 255) - 112; const int m = (i >> 13) & 0x3ff; return e <= 0 ? s : e >= 31 ? s | 0x7bff : s | (e << 10) | m; }
// two pictures of 4 half floats: low cloud (rank: 0 clearest, 1 cloudiest), towers, rain (mm/h; below 0 it is snow), mist | wind to the east, to the north (m/s), humidity (exaggerated against its surroundings: less than none in the dry slots of storms), high cloud. Row 0 is the north, column 0 longitude -180
API void wxOut(unsigned short* a, unsigned short* b) {
    for (int j = 0; j < W.H; j++) for (int i = 0; i < W.W; i++) { const size_t c = (size_t)j * W.W + i;
        a[4 * c] = half(W.tone[c]); a[4 * c + 1] = half(W.tall[c]); a[4 * c + 2] = half(W.warmth[j] - W.near[c] * .0081f + W.skin[c] < .5f ? -W.rain[c] : W.rain[c]); a[4 * c + 3] = half(W.fog[c]);
        b[4 * c] = half(W.lu[c]); b[4 * c + 1] = half(W.lv[c]); b[4 * c + 2] = half(W.w[c] / W.full[c] + 1.2f * (W.w[c] / W.full[c] - W.around[c])); b[4 * c + 3] = half(W.cirrus[c]); } }
// height above the sea, m: base of the low clouds; how high a storm rises, from the warmth of the air: 11.5 km in the tropics, 9 at 15 C, 7 at 0 C, 5 in the coldest. Worked out for the game's own air, which stops cooling at 9 km everywhere (Earth's: 8 to 17); notes/weather.md, "Heights"
API void wxHeights(float* base, float* top) {
    for (int j = 0; j < W.H; j++) for (int i = 0; i < W.W; i++) { const size_t c = (size_t)j * W.W + i; base[c] = W.base[c]; top[c] = wx::clamp(6800 + 147 * (W.warmth[j] + W.warm[c]), 5000, 11500); }
    // a deck of cloud does not climb every hill: mean over some 60 km, as running sums, twice each way
    float *t = W.t1; for (float* p : {base, top}) for (int turn = 0; turn < 2; turn++) {
        for (int j = 0; j < W.H; j++) { const int r = std::min((int)(30e3f / (2 * wx::PI / W.W * (float)wx::RADIUS * W.cosl[j]) + .5f), W.W / 8); const float *a = p + (size_t)j * W.W; float *b = t + (size_t)j * W.W; for (int i = 0; i < W.W; i++) { float s = 0; if (r < 9 || i == 0) { for (int k = -r; k <= r; k++) s += a[(i + k + W.W) % W.W]; } else s = b[i - 1] * (2 * r + 1) + a[(i + r) % W.W] - a[(i - r - 1 + W.W) % W.W]; b[i] = s / (2 * r + 1); } }
        for (int j = 0; j < W.H; j++) for (int i = 0; i < W.W; i++) { float s = 0; for (int k = -2; k <= 2; k++) s += t[(size_t)std::min(std::max(j + k, 0), W.H - 1) * W.W + i]; p[(size_t)j * W.W + i] = s / 5; } } }
extern "C" { int _fltused = 0;
__attribute__((no_builtin)) void* memset(void* d, int c, size_t n) { void* r = d; __asm__ volatile("rep stosb" : "+D"(d), "+c"(n) : "a"(c) : "memory"); return r; }
__attribute__((no_builtin)) void* memcpy(void* d, const void* s, size_t n) { void* r = d; __asm__ volatile("rep movsb" : "+D"(d), "+S"(s), "+c"(n) : : "memory"); return r; }
int _DllMainCRTStartup(void*, unsigned, void*) { return 1; } }
__asm__(".globl __chkstk\n__chkstk:\n push %rcx\n push %rax\n lea 24(%rsp), %rcx\n1: cmp $0x1000, %rax\n jb 2f\n sub $0x1000, %rcx\n orq $0, (%rcx)\n sub $0x1000, %rax\n jmp 1b\n2: sub %rax, %rcx\n orq $0, (%rcx)\n pop %rax\n pop %rcx\n ret\n");
