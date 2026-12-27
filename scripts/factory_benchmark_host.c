/* Paired wall/thread CPU timing; not a plugin host. */
#define _POSIX_C_SOURCE 200809L
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

enum { frames = 64, stimulus_frames = 48000, warmup_blocks = 1024 };

#ifdef BENCH_KERNEL
#include "generated.c"
#if PROFILE == 1
static SchmittKeys state;
static SchmittNote a4;
#elif PROFILE == 2
static CompressorState state;
#elif PROFILE == 3
static DriveState state;
#else
#error Missing benchmark profile
#endif

int bench_init(void) {
#if PROFILE == 1
    return schmitt_keys_init(&state,48000) && schmitt_keys_prepare(&a4,69,48000) &&
           schmitt_keys_on(&state,&a4);
#elif PROFILE == 2
    return compressor_init(&state,48000);
#else
    drive_reset(&state);
    return 1;
#endif
}

void bench_block(const double *input, double *output) {
#if PROFILE == 1
    (void)input;
#endif
    for (unsigned i=0; i<frames; ++i) {
#if PROFILE == 1
        output[i]=schmitt_keys_next(&state);
#elif PROFILE == 2
        output[i]=compressor_next(&state,input[i]);
#else
        output[i]=drive_next(&state,input[i]);
#endif
    }
}

#else
/* Separate translation units, no LTO: optimizer cannot see through this call.
 * Its input varies and the caller consumes every output after the clock reads. */
extern int bench_init(void);
extern void bench_block(const double *input, double *output);

static double input[stimulus_frames], output[frames];
static volatile double sink;
typedef struct { uint64_t wall, thread; } Times;

static uint64_t clock_ns(clockid_t id) {
    struct timespec time;
    if (clock_gettime(id, &time) != 0) exit(2);
    return (uint64_t)time.tv_sec * 1000000000u + (uint64_t)time.tv_nsec;
}

static Times bracket(const double *in) {
    const uint64_t wall0=clock_ns(CLOCK_MONOTONIC);
    const uint64_t thread0=clock_ns(CLOCK_THREAD_CPUTIME_ID);
    if (in) bench_block(in,output);
    const uint64_t thread=clock_ns(CLOCK_THREAD_CPUTIME_ID)-thread0;
    const uint64_t wall=clock_ns(CLOCK_MONOTONIC)-wall0;
    return (Times){wall,thread};
}

int main(int argc, char **argv) {
    if (argc != 2) return 2;
    const long blocks = strtol(argv[1], NULL, 10);
    if (blocks < 1000 || blocks > 1000000) return 2;
    Times *times = calloc((size_t)blocks, sizeof(*times));
    if (!times) return 2;
    for (unsigned i=0; i<stimulus_frames; ++i) {
        const double t=i/48000.0;
        input[i]=(i < 24000 ? 1.3 : .55)*sin(6.283185307179586*997*t);
    }
    if (!bench_init()) return 2;
    for (unsigned n=0; n<warmup_blocks; ++n) {
        const Times empty=bracket(NULL);
        printf("empty %llu %llu\n",(unsigned long long)empty.wall,(unsigned long long)empty.thread);
    }
    unsigned pos=0;
    for (long n=-warmup_blocks; n<blocks; ++n) {
        const Times elapsed=bracket(input+pos);
        if (n>=0) times[n]=elapsed;
        double sum=0;
        for (unsigned i=0; i<frames; ++i) sum+=fabs(output[i]);
        sink+=sum;
        pos+=frames;
        if (pos==stimulus_frames) pos=0;
    }
    if (!isfinite(sink) || sink<=0) return 3;
    for (long i=0; i<blocks; ++i)
        printf("block %llu %llu\n",(unsigned long long)times[i].wall,(unsigned long long)times[i].thread);
    free(times);
    return 0;
}
#endif
