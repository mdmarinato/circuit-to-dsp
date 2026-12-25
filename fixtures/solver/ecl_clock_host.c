/* POSIX clock experiment for the ECL lab; reports statistics inputs, not circuit samples. */
#define _POSIX_C_SOURCE 200809L
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

struct ecl_state { double tank, current; unsigned rate; };
int ecl_reset(struct ecl_state *, unsigned, int);
int ecl_process(struct ecl_state *, double *, size_t);

enum { frames = 64, blocks = 4096, passes = 3, warmup = 128 };

#ifdef COUNT_MATH
static unsigned exponentials, small_exponentials;
double __real_exp(double);
double __real_expm1(double);
double __wrap_exp(double value) { ++exponentials; return __real_exp(value); }
double __wrap_expm1(double value) { ++small_exponentials; return __real_expm1(value); }
#endif

#ifndef COUNT_MATH
static uint64_t ticks(clockid_t kind)
{
    struct timespec t;
    if (clock_gettime(kind, &t) != 0) exit(2);
    return UINT64_C(1000000000) * (uint64_t)t.tv_sec + (uint64_t)t.tv_nsec;
}

#endif
static uint64_t bind_probe(uint64_t hash, const double *out)
{
    /* Only the final three observations per block, outside the timed region.
       Full numerical equivalence is covered by the separate native lab. */
    const unsigned char *bytes = (const unsigned char *)(out + (frames - 1) * 3);
    for (size_t i = 0; i < 3 * sizeof(double); ++i)
        hash = (hash ^ bytes[i]) * UINT64_C(1099511628211);
    return hash;
}

int main(int argc, char **argv)
{
    if (argc != 3) return 2;
    const unsigned rate = (unsigned)strtoul(argv[1], NULL, 10);
    const int empty = strcmp(argv[2], "empty") == 0;
    if (!empty && strcmp(argv[2], "kernel") != 0) return 2;
    struct ecl_state state;
    double out[frames * 3] = {0};
    static uint64_t wall[blocks], cpu[blocks], probe[blocks];
    static unsigned exp_count[blocks], expm1_count[blocks];
    for (unsigned pass = 0; pass < passes; ++pass) {
        if (!ecl_reset(&state, rate, 1)) return 2;
        uint64_t hash = UINT64_C(14695981039346656037);
        for (unsigned b = 0; !empty && b < warmup; ++b)
            if (!ecl_process(&state, out, frames)) return 2;
        for (unsigned b = 0; b < blocks; ++b) {
#ifdef COUNT_MATH
            exponentials = small_exponentials = 0;
            if (!empty && !ecl_process(&state, out, frames)) return 2;
            exp_count[b] = exponentials;
            expm1_count[b] = small_exponentials;
#else
            const uint64_t w = ticks(CLOCK_MONOTONIC), q = ticks(CLOCK_THREAD_CPUTIME_ID);
            if (!empty && !ecl_process(&state, out, frames)) return 2;
            cpu[b] = ticks(CLOCK_THREAD_CPUTIME_ID) - q;
            wall[b] = ticks(CLOCK_MONOTONIC) - w;
#endif
            hash = bind_probe(hash, out);
            probe[b] = hash;
        }
        for (unsigned b = 0; b < blocks; ++b)
            printf("%u %u %" PRIu64 " %" PRIu64 " %u %u %016" PRIx64 "\n",
                   pass, b, wall[b], cpu[b], exp_count[b], expm1_count[b], probe[b]);
    }
    return 0;
}
