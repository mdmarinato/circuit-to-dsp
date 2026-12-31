// Positive, inactive and control-mode witnesses for the local interposer.
#define _GNU_SOURCE
#include "diagnostic_resource_guard.h"
#include <dlfcn.h>
#include <malloc.h>
#include <stdio.h>
#include <stdlib.h>
#include <xmmintrin.h>

static void need(int condition,const char* reason){
    if(!condition){fprintf(stderr,"%s\n",reason);exit(2);}
}
static void print(const char* label,const struct c2_guard_report* r){
    printf("%s %u %u",label,r->control_before,r->control_after);
    for(unsigned i=0;i<C2_ALLOC_API_COUNT;++i)printf(" %llu",(unsigned long long)r->calls[i]);
    puts("");
}
int main(void){
    uint32_t (*abi)(void)=dlsym(RTLD_DEFAULT,"c2_guard_abi");
    int (*enter)(void)=dlsym(RTLD_DEFAULT,"c2_guard_enter");
    int (*leave)(struct c2_guard_report*)=dlsym(RTLD_DEFAULT,"c2_guard_leave");
    need(abi&&enter&&leave&&abi()==C2_GUARD_MAGIC,"missing resource guard ABI");
    struct c2_guard_report row;
    void* p=malloc(13);need(p!=NULL,"inactive malloc");free(p);
    need(enter()&&leave(&row),"inactive guard");print("inactive",&row);
    for(unsigned i=0;i<C2_ALLOC_API_COUNT;++i)need(row.calls[i]==0,"inactive count leaked");
    need(row.control_before==row.control_after,"inactive control changed");
    need(enter(),"positive enter");
    p=malloc(13);need(p!=NULL,"malloc");p=realloc(p,23);need(p!=NULL,"realloc");
    p=reallocarray(p,2,17);need(p!=NULL,"reallocarray");free(p);
    p=calloc(2,21);need(p!=NULL,"calloc");free(p);
    p=aligned_alloc(64,64);need(p!=NULL,"aligned");free(p);
    p=NULL;need(posix_memalign(&p,64,128)==0&&p!=NULL,"posix");free(p);
    p=memalign(64,64);need(p!=NULL,"memalign");free(p);
    p=valloc(32);need(p!=NULL,"valloc");free(p);
    p=pvalloc(32);need(p!=NULL,"pvalloc");free(p);
    need(leave(&row),"positive leave");print("positive",&row);
    // reallocarray may invoke the public realloc entry as well. The
    // detector counts exported entries, including nested calls.
    for(unsigned i=0;i<C2_ALLOC_API_COUNT;++i)
        need(row.calls[i]>=(i==C2_FREE?7u:1u),"positive API not observed");
    need(row.control_before==row.control_after,"positive control changed");
    const unsigned initial=_mm_getcsr();
    need(enter(),"mode enter");_mm_setcsr(initial^0x2000u);
    need(leave(&row),"mode leave");_mm_setcsr(initial);
    print("mode",&row);need(row.control_before!=row.control_after,"mode change not detected");
    for(unsigned i=0;i<C2_ALLOC_API_COUNT;++i)need(row.calls[i]==0,"mode allocation unexpected");
    return 0;
}
