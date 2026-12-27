#!/usr/bin/env python3
"""Does the game's weather.dll make the same weather as the offline build, and how fast? Runs it under Wine (a prefix of its own) for 200 steps from a fresh start. After build.sh and ../build.sh. MEM=1: memory as the game gives it (HeapAlloc)."""
import os, subprocess, sys, tempfile
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.realpath(f"{HERE}/../../.."); T = tempfile.mkdtemp(); D = os.environ.get("DIR", f"{ROOT}/GameData/MiniSystem/PluginData/Weather")
C = r'''
typedef unsigned long long U; typedef void* P; P __stdcall LoadLibraryA(const char*); P __stdcall GetProcAddress(P, const char*); P __stdcall CreateFileA(const char*, unsigned, unsigned, P, unsigned, unsigned, P); P __stdcall GetProcessHeap(void); P __stdcall HeapAlloc(P, unsigned, U);
int __stdcall ReadFile(P, P, unsigned, unsigned*, P); int __stdcall WriteFile(P, const void*, unsigned, unsigned*, P); unsigned __stdcall GetFileSize(P, P); P __stdcall VirtualAlloc(P, U, unsigned, unsigned); void __stdcall ExitProcess(unsigned);
int __stdcall QueryPerformanceCounter(U*); int __stdcall QueryPerformanceFrequency(U*); int __stdcall CloseHandle(P);
static P load(const char* f, unsigned* n) { P h = CreateFileA(f, 0x80000000u, 1, 0, 3, 0, 0); if (h == (P)-1) ExitProcess(2); *n = GetFileSize(h, 0); P m = VirtualAlloc(0, *n, 0x3000, 4); unsigned r; ReadFile(h, m, *n, &r, 0); CloseHandle(h); return m; }
void start(void) { P l = LoadLibraryA("weather.dll"); if (!l) ExitProcess(3); unsigned n; P in = load("sim.bin", &n); U need = ((U (*)(P))GetProcAddress(l, "wxNeed"))(in); char* m = MEM ? (char*)HeapAlloc(GetProcessHeap(), 8, need + 64) : (char*)VirtualAlloc(0, need + 64, 0x3000, 4); m += (64 - (U)m % 64) % 64;
    if (((int (*)(P, U, P))GetProcAddress(l, "wxOpen"))(in, n, m) != 1) ExitProcess(4); ((void (*)(unsigned, double))GetProcAddress(l, "wxReset"))(1, 0); int (*step)(float) = (int (*)(float))GetProcAddress(l, "wxStep"); U a, b, f; QueryPerformanceFrequency(&f); double ms[200];
    for (int i = 0; i < 200; i++) { QueryPerformanceCounter(&a); step(i % 2 ? 1800 : 900); QueryPerformanceCounter(&b); ms[i] = (double)(b - a) / f * 1e3; }
    static unsigned short x[512 * 256 * 4], y[512 * 256 * 4]; ((void (*)(P, P))GetProcAddress(l, "wxOut"))(x, y); unsigned w; P o = CreateFileA("out.bin", 0x40000000u, 0, 0, 2, 0, 0); WriteFile(o, x, sizeof x, &w, 0); WriteFile(o, y, sizeof y, &w, 0); WriteFile(o, ms, sizeof ms, &w, 0); CloseHandle(o); ExitProcess(0); }
int _fltused = 0;
'''.replace("MEM", os.environ.get("MEM", "0"))
open(f"{T}/t.c", "w").write(C); subprocess.run(["clang", "--target=x86_64-pc-windows-msvc", "-O2", "-ffreestanding", "-w", "-c", "-o", f"{T}/t.obj", f"{T}/t.c"], check=True)
subprocess.run(["lld-link", "/nodefaultlib", "/entry:start", "/subsystem:console", f"/out:{T}/t.exe", f"{T}/t.obj", "/usr/lib/wine/x86_64-windows/libkernel32.a"], check=True)
for f in ("weather.dll", "sim.bin"): os.symlink(f"{D}/{f}", f"{T}/{f}")
env = {**os.environ, "WINEPREFIX": f"{T}/prefix", "WINEDEBUG": "-all", "WINEDLLOVERRIDES": "winemenubuilder.exe,mscoree,mshtml=", "DISPLAY": "", "WAYLAND_DISPLAY": ""}; r = subprocess.run(["wine", "t.exe"], cwd=T, env=env, timeout=100, stderr=subprocess.DEVNULL); assert r.returncode == 0, r.returncode
raw = np.fromfile(f"{T}/out.bin", np.uint8); k = 256 * 512 * 8; a = np.concatenate([raw[:k].view("f2").reshape(256, 512, 4), raw[k:2 * k].view("f2").reshape(256, 512, 4)], -1).astype(float); ms = raw[2 * k:].view("f8"); print(f"step: median {np.median(ms):.1f} ms, first {ms[0]:.1f}, slowest {ms.max():.1f}")
for n, x in zip(("low cloud", "towers", "rain", "mist", "wind east", "wind north", "humidity", "high cloud"), np.moveaxis(a, -1, 0)): print(f"  {n:10} mean {x.mean():8.3f}  min {x.min():8.2f}  max {x.max():8.2f}")
subprocess.run(["wineserver", "-k"], env=env); subprocess.run(["rm", "-rf", T]); sys.exit(not (np.isfinite(a).all() and .35 < a[..., 0].mean() < .7 and np.abs(a[..., 4]).max() < 90))
