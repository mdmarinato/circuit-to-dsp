// Linux glibc x86-64 only: count exported allocator entry points on the
// guarded calling thread. This is not a general allocation/lock detector.
#define _GNU_SOURCE
#include "diagnostic_resource_guard.h"
#include <dlfcn.h>
#include <stddef.h>
#include <stdlib.h>
#include <malloc.h>
#include <string.h>
#include <xmmintrin.h>

// glibc malloc-family public entries delegate to these implementation symbols.
// Using them avoids recursion through dlsym while resolving other entries.
extern void* __libc_malloc(size_t);
extern void* __libc_calloc(size_t,size_t);
extern void* __libc_realloc(void*,size_t);
extern void __libc_free(void*);

static _Thread_local __attribute__((tls_model("initial-exec"))) int active;
static _Thread_local __attribute__((tls_model("initial-exec"))) struct c2_guard_report state;
static void count(unsigned index) {
    if(active)++state.calls[index];
}
static uint32_t control(void) {
    // Bits 6..15: DAZ, exception masks, rounding mode, FTZ. Sticky
    // floating-point exception status flags 0..5 do not form this gate.
    return _mm_getcsr() & 0xffc0u;
}
uint32_t c2_guard_abi(void){return C2_GUARD_MAGIC;}
int c2_guard_enter(void){
    if(active)return 0;
    memset(&state,0,sizeof(state));state.control_before=control();
    active=1;return 1;
}
int c2_guard_leave(struct c2_guard_report* report){
    if(!active||!report)return 0;
    state.control_after=control();active=0;*report=state;return 1;
}
void* malloc(size_t n){count(C2_MALLOC);return __libc_malloc(n);}
void* calloc(size_t a,size_t b){count(C2_CALLOC);return __libc_calloc(a,b);}
void* realloc(void* p,size_t n){count(C2_REALLOC);return __libc_realloc(p,n);}
void free(void* p){count(C2_FREE);__libc_free(p);}

// Resolve the other exact glibc implementations before the guarded callback.
// Lazy fallback is for loader calls before this constructor, not the probe.
static void* (*real_reallocarray)(void*,size_t,size_t);
static void* (*real_aligned_alloc)(size_t,size_t);
static int (*real_posix_memalign)(void**,size_t,size_t);
static void* (*real_memalign)(size_t,size_t);
static void* (*real_valloc)(size_t);
static void* (*real_pvalloc)(size_t);
#define RESOLVE(name) do {if(!real_##name){*(void**)(&real_##name)=dlsym(RTLD_NEXT,#name);if(!real_##name)_Exit(97);}} while(0)
__attribute__((constructor)) static void resolve(void){
    RESOLVE(reallocarray);RESOLVE(aligned_alloc);RESOLVE(posix_memalign);
    RESOLVE(memalign);RESOLVE(valloc);RESOLVE(pvalloc);
}
void* reallocarray(void* p,size_t a,size_t b){count(C2_REALLOCARRAY);RESOLVE(reallocarray);return real_reallocarray(p,a,b);}
void* aligned_alloc(size_t a,size_t n){count(C2_ALIGNED_ALLOC);RESOLVE(aligned_alloc);return real_aligned_alloc(a,n);}
int posix_memalign(void** p,size_t a,size_t n){count(C2_POSIX_MEMALIGN);RESOLVE(posix_memalign);return real_posix_memalign(p,a,n);}
void* memalign(size_t a,size_t n){count(C2_MEMALIGN);RESOLVE(memalign);return real_memalign(a,n);}
void* valloc(size_t n){count(C2_VALLOC);RESOLVE(valloc);return real_valloc(n);}
void* pvalloc(size_t n){count(C2_PVALLOC);RESOLVE(pvalloc);return real_pvalloc(n);}
