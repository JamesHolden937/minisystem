#!/usr/bin/env python3
"""Does the game's kerbinGround.dll give the same ground as kerbinTool? Runs it under Wine (its own prefix) on whole quads of several levels, on cube edges, at the poles and
on single points; also from several threads, and times it. Run after build.sh."""
import os, subprocess, sys, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.realpath(f"{HERE}/../../.."); T = tempfile.mkdtemp(); OUT = f"{ROOT}/logs/kerbinGame"; DATA = f"{ROOT}/GameData/MiniSystem/PluginData/Kerbin"; DLL = os.path.realpath(os.environ.get("DLL", f"{DATA}/kerbinGround.dll"))
C = r'''
typedef unsigned long long U; typedef void* P; P __stdcall LoadLibraryA(const char*); P __stdcall GetProcAddress(P, const char*); P __stdcall CreateFileA(const char*, unsigned, unsigned, P, unsigned, unsigned, P);
int __stdcall ReadFile(P, P, unsigned, unsigned*, P); int __stdcall WriteFile(P, const void*, unsigned, unsigned*, P); unsigned __stdcall GetFileSize(P, P); P __stdcall VirtualAlloc(P, U, unsigned, unsigned); void __stdcall ExitProcess(unsigned);
int __stdcall QueryPerformanceCounter(U*); int __stdcall QueryPerformanceFrequency(U*); P __stdcall CreateThread(P, U, unsigned (__stdcall*)(P), P, unsigned, unsigned*); unsigned __stdcall WaitForSingleObject(P, unsigned); int __stdcall CloseHandle(P);
static P load(const char* f, unsigned* n) { P h = CreateFileA(f, 0x80000000u, 1, 0, 3, 0, 0); if (h == (P)-1) ExitProcess(2); *n = GetFileSize(h, 0); P m = VirtualAlloc(0, *n, 0x3000, 4); unsigned r; ReadFile(h, m, *n, &r, 0); CloseHandle(h); return m; }
typedef void (*G)(const double*, int, float, double*, float*, float*); static G fn; static double* D; static double* H; static float* K; static int N;
static unsigned __stdcall work(P a) { int t = (int)(U)a; for (int i = t * 256; i + 256 <= N; i += 8 * 256) fn(D + 3 * i, 256, 0, H + i, K + 4 * i, 0); return 0; }
void start(void) { P l = LoadLibraryA("kerbinGround.dll"); if (!l) ExitProcess(3); unsigned n, m; P map = load("ground.bin", &m); if (((int (*)(P, U))GetProcAddress(l, "kerbinOpen"))(map, m) != 1) ExitProcess(4);
    fn = (G)GetProcAddress(l, "kerbinGround"); D = load("points.bin", &n); N = n / 24; H = VirtualAlloc(0, (U)N * 8, 0x3000, 4); K = VirtualAlloc(0, (U)N * 16, 0x3000, 4); U a, b, f; QueryPerformanceFrequency(&f); QueryPerformanceCounter(&a);
    P t[8]; for (int i = 0; i < 8; i++) t[i] = CreateThread(0, 1 << 20, work, (P)(U)i, 0, 0); for (int i = 0; i < 8; i++) WaitForSingleObject(t[i], 0xffffffffu); QueryPerformanceCounter(&b);
    for (int i = N / 256 * 256; i < N; i++) fn(D + 3 * i, 1, 0, H + i, K + 4 * i, 0);
    double ns = (double)(b - a) / f * 1e9 * 8 / N; unsigned w; P o = CreateFileA("out.bin", 0x40000000u, 0, 0, 2, 0, 0); WriteFile(o, H, N * 8, &w, 0); WriteFile(o, K, N * 16, &w, 0); WriteFile(o, &ns, 8, &w, 0); CloseHandle(o); ExitProcess(0); }
int _fltused = 0;
'''
rng = np.random.default_rng(1); q = []
def quad(face, u, v, level):                       # as the game makes them: 16 x 16 points of a plane quad on a cube face, made unit length
    s = 2 / 2 ** level; a, b = np.meshgrid(u + np.arange(16) / 15 * s, v + np.arange(16) / 15 * s); c = np.full_like(a, 1 if face & 1 else -1)
    p = np.stack([[c, a, b], [a, c, b], [a, b, c]][face // 2], -1).reshape(-1, 3); return p / np.linalg.norm(p, axis=1, keepdims=True)
for level in (12, 11, 10, 8, 6, 4, 2):
    n = 2 ** level
    for k in range(120):
        i, j = rng.integers(0, n, 2)
        if k % 4 == 0: i = [0, n - 1][k // 4 % 2]   # touching a cube edge
        q.append(quad(int(rng.integers(6)), -1 + 2 * i / n, -1 + 2 * j / n, level))
q.append(np.array([[0, 1, 0], [0, -1, 0]] * 128, float)); Q = np.concatenate(q); again = rng.integers(0, len(Q), 255); D = np.concatenate([Q, Q[again]])      # the last 255 points are asked for one at a time
D.tofile(f"{T}/points.bin"); open(f"{T}/t.c", "w").write(C)
subprocess.run(["clang", "--target=x86_64-pc-windows-msvc", "-O2", "-ffreestanding", "-w", "-c", "-o", f"{T}/t.obj", f"{T}/t.c"], check=True)
subprocess.run(["lld-link", "/nodefaultlib", "/entry:start", "/subsystem:console", f"/out:{T}/t.exe", f"{T}/t.obj", "/usr/lib/wine/x86_64-windows/libkernel32.a"], check=True)
for a, b in ((DLL, "kerbinGround.dll"), (f"{DATA}/ground.bin", "ground.bin")): os.symlink(os.path.realpath(a), f"{T}/{b}")
r = subprocess.run(["wine", "t.exe"], cwd=T, env={**os.environ, "WINEPREFIX": f"{T}/prefix", "WINEDEBUG": "-all", "WINEDLLOVERRIDES": "winemenubuilder.exe,mscoree,mshtml=", "DISPLAY": "", "WAYLAND_DISPLAY": ""}, timeout=100, stderr=subprocess.DEVNULL); assert r.returncode == 0, f"exit {r.returncode}"
subprocess.run([f"{OUT}/kerbinTool", f"{DATA}/ground.bin", "points", f"{T}/points.bin", f"{T}/ref.bin"], check=True)
N = len(D); a = np.fromfile(f"{T}/out.bin", np.uint8); b = np.fromfile(f"{T}/ref.bin", np.uint8); h, g = a[:8 * N].view("f8"), b[:8 * N].view("f8"); c, d = a[8 * N:24 * N].view("f4"), b[8 * N:24 * N].view("f4"); ns = a[24 * N:].view("f8")[0]
print(f"{N} points: heights {h.min():.0f}..{h.max():.0f} m, largest difference {np.abs(h - g).max():.5f} m, colour {np.abs(c - d).max():.6f}; {ns:.0f} ns/vertex a thread, 8 threads, all levels mixed")
subprocess.run(["wineserver", "-k"], env={**os.environ, "WINEPREFIX": f"{T}/prefix"}); subprocess.run(["rm", "-rf", T])
# places are floats from the middle of a quad: 0.5 mm apart at mesh levels 12 to 10, a few cm on the coarsest, whose points lie 50 km apart
alone = np.abs(h[len(Q):] - h[again]).max(); print(f"the same point alone and inside a quad: {alone:.5f} m apart at most")
sys.exit(not (alone < 0.02 and np.abs(h - g).max() < 0.05 and np.abs(c - d).max() < 1e-3 and np.isfinite(h).all()))
