/* Monotonic wall timing around the generated sample path, not a plugin host. */
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include "generated.c"

enum { frames = 64, stimulus_frames = 48000, warmup_blocks = 1024 };
static double input[stimulus_frames], output[frames];
static volatile double sink;

static uint64_t clock_ns(void) {
    struct timespec time;
    if (clock_gettime(CLOCK_MONOTONIC, &time) != 0) exit(2);
    return (uint64_t)time.tv_sec * 1000000000u + (uint64_t)time.tv_nsec;
}

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    const long blocks = strtol(argv[1], NULL, 10);
    if (blocks < 1000 || blocks > 1000000) return 2;
    uint64_t *times = calloc((size_t)blocks, sizeof(*times));
    if (!times) return 2;
    for (unsigned i=0; i<stimulus_frames; ++i) {
        const double t=i/48000.0;
        /* High-level sinusoid with alternating envelopes, not a silence fast path. */
        input[i]=(i < 24000 ? 1.3 : .55)*sin(6.283185307179586*997*t);
    }
#if PROFILE == 1
    SchmittKeys state;
    SchmittNote a4;
    if (!schmitt_keys_init(&state,48000) || !schmitt_keys_prepare(&a4,69,48000) ||
        !schmitt_keys_on(&state,&a4)) return 2;
#elif PROFILE == 2
    CompressorState state;
    if (!compressor_init(&state,48000)) return 2;
#elif PROFILE == 3
    DriveState state;
    drive_reset(&state);
#else
#error Missing benchmark profile
#endif
    unsigned pos=0;
    for (long n=-warmup_blocks; n<blocks; ++n) {
        const uint64_t start=clock_ns();
        for (unsigned i=0; i<frames; ++i) {
#if PROFILE == 1
            output[i]=schmitt_keys_next(&state);
#elif PROFILE == 2
            output[i]=compressor_next(&state,input[pos+i]);
#else
            output[i]=drive_next(&state,input[pos+i]);
#endif
        }
        const uint64_t elapsed=clock_ns()-start;
        if (n>=0) times[n]=elapsed;
        double sum=0;
        for (unsigned i=0; i<frames; ++i) sum+=fabs(output[i]);
        sink+=sum; /* Consume all outputs outside the timed region. */
        pos+=frames;
        if (pos==stimulus_frames) pos=0;
    }
    if (!isfinite(sink) || sink<=0) return 3;
    for (long i=0; i<blocks; ++i) printf("%llu\n",(unsigned long long)times[i]);
    free(times);
    return 0;
}
