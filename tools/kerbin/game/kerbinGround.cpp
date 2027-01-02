// Kerbin's ground as a Windows DLL (the game runs under Proton), from kerbinMap.h. No C runtime. Built by build.sh, called by KerbinGround.cs once per terrain quad, from several
// threads at once: nothing here is written after kerbinOpen.
#include "kerbinMap.h"
#define API extern "C" __declspec(dllexport)
static kerbin::Map MAP;
API int kerbinOpen(const void* file, unsigned long long size) { return MAP.open(file, size); }       // the file, mapped into memory; it must stay there. 1 = it looks right
API void kerbinGround(const double* dir, int count, float far, double* height, float* rgba, float* plant) { kerbin::ground(MAP, dir, count, far, height, rgba, plant); }
API void kerbinTint(float strength) { kerbin::TREE_TINT = strength; }
API void kerbinWoods(const double* dir, int step, int share, float* woods) { kerbin::woods(MAP, dir, step, woods, share != 0); }
API int kerbinIce(const double* dir, int count, float* out) { return kerbin::seaIce(MAP, dir, count, out); }
extern "C" { int _fltused = 0;                       // what the compiler expects from a C runtime
__attribute__((no_builtin)) void* memset(void* d, int c, size_t n) { volatile char* p = (volatile char*)d; while (n--) *p++ = (char)c; return d; }
__attribute__((no_builtin)) void* memcpy(void* d, const void* s, size_t n) { volatile char* p = (volatile char*)d; const char* q = (const char*)s; while (n--) *p++ = *q++; return d; }
int _DllMainCRTStartup(void*, unsigned, void*) { return 1; } }
// Windows grows a stack one page at a time, so a large frame has to touch each page in order (size in rax, all registers kept)
__asm__(".globl __chkstk\n__chkstk:\n push %rcx\n push %rax\n lea 24(%rsp), %rcx\n1: cmp $0x1000, %rax\n jb 2f\n sub $0x1000, %rcx\n orq $0, (%rcx)\n sub $0x1000, %rax\n jmp 1b\n2: sub %rax, %rcx\n orq $0, (%rcx)\n pop %rax\n pop %rcx\n ret\n");
