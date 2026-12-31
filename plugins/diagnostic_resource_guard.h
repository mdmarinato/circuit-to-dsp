// Process-local Linux diagnostic guard ABI. No allocation or locks in this interface.
#pragma once
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

enum {
    C2_GUARD_MAGIC = 0x43324731u
};
enum {
    C2_MALLOC=0, C2_CALLOC, C2_REALLOC, C2_REALLOCARRAY, C2_FREE,
    C2_ALIGNED_ALLOC, C2_POSIX_MEMALIGN, C2_MEMALIGN, C2_VALLOC, C2_PVALLOC,
    C2_ALLOC_API_COUNT
};
struct c2_guard_report {
    uint64_t calls[C2_ALLOC_API_COUNT];
    uint32_t control_before, control_after;
};
uint32_t c2_guard_abi(void);
int c2_guard_enter(void);
int c2_guard_leave(struct c2_guard_report* report);

#ifdef __cplusplus
}
#endif
