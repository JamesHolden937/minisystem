// The Mun's ground as a Windows DLL (the game runs under Proton): base map plus fine layer, up to any number of vertices per call. No C runtime. Built by build.sh,
// called by MunGround.cs once per terrain quad, from several threads at once: nothing here is written after munOpen.
#include "../munMap.h"
using namespace mun;
#define API extern "C" __declspec(dllexport)
static Base BASE;
// file = ground.bin in memory; it must stay there. Returns 1 when it looks right
API int munOpen(const void* file, unsigned long long size) { return BASE.open(file) && size == 16 + (unsigned long long)BASE.w * BASE.h * 6; }
API void munGround(const double* dir, int count, double* height, float* rgba) { ground(BASE, dir, count, height, rgba); }
// what the compiler expects from a C runtime
extern "C" { int _fltused = 0;
__attribute__((no_builtin)) void* memset(void* d, int c, size_t n) { volatile char* p = (volatile char*)d; while (n--) *p++ = (char)c; return d; }
__attribute__((no_builtin)) void* memcpy(void* d, const void* s, size_t n) { volatile char* p = (volatile char*)d; const char* q = (const char*)s; while (n--) *p++ = *q++; return d; }
int _DllMainCRTStartup(void*, unsigned, void*) { return 1; } }
// Windows grows a stack one page at a time, so a large frame has to touch each page in order (size in rax, all registers kept)
__asm__(".globl __chkstk\n__chkstk:\n push %rcx\n push %rax\n lea 24(%rsp), %rcx\n1: cmp $0x1000, %rax\n jb 2f\n sub $0x1000, %rcx\n orq $0, (%rcx)\n sub $0x1000, %rax\n jmp 1b\n2: sub %rax, %rcx\n orq $0, (%rcx)\n pop %rax\n pop %rcx\n ret\n");
