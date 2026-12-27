"""Dune-only differentiation: 16 paired per-call timings versus one paired batch."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from circuit2vult.native_self_sensing_sw_stream import emit_stream_c
from scripts.check_self_sensing_sw_band import DUNE_SHA
from scripts.check_self_sensing_sw_stream import clock_identity, summarize_pair

RATE, FRAMES, GROUP, GROUPS, REPEATS = 96000, 64, 16, 750, 6
BENCH = r"""
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include "stream.c"

enum {frames=64, group=16, groups=750, warmup=512};
static double measurements[groups][8];

static double us(struct timespec a, struct timespec b) {
    return 1e6 * (double)(b.tv_sec-a.tv_sec) + 1e-3 * (double)(b.tv_nsec-a.tv_nsec);
}

static void clocks(struct timespec *w, struct timespec *c, int ending) {
    if (ending) {
        if (clock_gettime(CLOCK_THREAD_CPUTIME_ID, c) || clock_gettime(CLOCK_MONOTONIC, w)) exit(2);
    } else {
        if (clock_gettime(CLOCK_MONOTONIC, w) || clock_gettime(CLOCK_THREAD_CPUTIME_ID, c)) exit(2);
    }
}

static void arm(int per_call, c2d_sw_stream_state *p, double out[group][frames], double data[8]) {
    struct timespec a, b, c, d;
    if (per_call) {
        for (unsigned i=0; i<group; ++i) {
            clocks(&a, &c, 0);
            c2d_sw_stream_process(p, out[i], frames);
            clocks(&b, &d, 1);
            const double wall=us(a,b), cpu=us(c,d);
            data[0]+=wall;
            data[1]+=cpu;
            if (wall>data[2]) data[2]=wall;
            if (cpu>data[3]) data[3]=cpu;
            data[4]+=wall>(1e6*frames/96000.0);
            data[5]+=cpu>(1e6*frames/96000.0);
        }
    } else {
        clocks(&a, &c, 0);
        for (unsigned i=0; i<group; ++i) c2d_sw_stream_process(p, out[i], frames);
        clocks(&b, &d, 1);
        data[6]=us(a,b);
        data[7]=us(c,d);
    }
}

int main(int argc, char **argv) {
    const unsigned order = argc > 1 && argv[1][0] == '1';
    c2d_sw_stream_state a, b;
    double out_a[group][frames], out_b[group][frames];
    c2d_sw_stream_reset(&a);
    c2d_sw_stream_reset(&b);
    for (unsigned i=0; i<warmup; ++i) {
        c2d_sw_stream_process(&a, out_a[0], frames);
        c2d_sw_stream_process(&b, out_b[0], frames);
        if (memcmp(out_a[0], out_b[0], sizeof(out_a[0]))) return 3;
    }
    for (unsigned i=0; i<groups; ++i) {
        const int first = (i + order) & 1;
        if (first)
            arm(1, &a, out_a, measurements[i]);
        arm(0, &b, out_b, measurements[i]);
        if (!first)
            arm(1, &a, out_a, measurements[i]);
        if (memcmp(out_a, out_b, sizeof(out_a))) return 4;
    }
    for (unsigned i=0; i<groups; ++i) {
        for (unsigned j=0; j<8; ++j) printf("%.3f ", measurements[i][j]);
        putchar('\n');
    }
    return 0;
}
"""


def summary(data):
    if not len(data) or data.ndim != 2 or data.shape[1] != 8 or not np.all(np.isfinite(data)) or np.any(data < 0):
        raise ValueError("Invalid differentiation experiment data.")
    block_budget = FRAMES / RATE * 1e6
    batch_budget = block_budget * GROUP
    per_call = data[:, :2]
    batch = data[:, 6:]
    return {
        "within_group_per_call_sum": summarize_pair(per_call, batch_budget),
        "once_per_group": summarize_pair(batch, batch_budget),
        "individual_overruns_observed_in_per_call_arm": {
            "wall": int(np.sum(data[:, 4])),
            "thread_cpu": int(np.sum(data[:, 5])),
        },
        "per_call_arm_single_block_max_us": {
            "wall": float(np.max(data[:, 2])),
            "thread_cpu": float(np.max(data[:, 3])),
        },
        "groups_reaching_a_single_block_budget": {
            "per_call_wall": int(np.count_nonzero(per_call[:, 0] >= block_budget)),
            "per_call_thread_cpu": int(np.count_nonzero(per_call[:, 1] >= block_budget)),
            "batch_wall": int(np.count_nonzero(batch[:, 0] >= block_budget)),
            "batch_thread_cpu": int(np.count_nonzero(batch[:, 1] >= block_budget)),
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dune-literal", required=True, type=Path)
    args = parser.parse_args()
    raw = args.dune_literal.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DUNE_SHA:
        parser.error("Expected the byte-exact pinned Dune literal.")
    runs = []
    with TemporaryDirectory() as directory:
        root = Path(directory)
        (root / "stream.c").write_text(emit_stream_c(raw, RATE))
        bench = root / "bench.c"
        bench.write_text(BENCH)
        exe = root / "bench"
        subprocess.run(["cc", "-std=c99", "-O2", "-pedantic", "-Wall", "-Wextra", "-Werror",
                        str(bench), "-lm", "-o", str(exe)], check=True)
        for repeat in range(REPEATS):
            data = np.fromstring(subprocess.check_output([str(exe), str(repeat % 2)], text=True), sep=" ")
            if len(data) != GROUPS * 8:
                raise ValueError("Incomplete paired group results.")
            runs.append(data.reshape(GROUPS, 8))
    print(json.dumps({
        "source_sha256": DUNE_SHA, "host": clock_identity(),
        "compiler": subprocess.check_output(["cc", "--version"], text=True).splitlines()[0],
        "compile_profile": "-O2, same process, same binary, same steady reset/warmup",
        "clocks": ["CLOCK_MONOTONIC", "CLOCK_THREAD_CPUTIME_ID"],
        "rate_hz": RATE, "block_frames": FRAMES, "group_calls": GROUP,
        "repeat_groups": GROUPS, "warmup_blocks": 512,
        "single_block_budget_us": FRAMES / RATE * 1e6,
        "sixteen_block_budget_us": GROUP * FRAMES / RATE * 1e6,
        "bit_exact_output_comparison": "passed every group and warmup block",
        "repeat_results": [summary(run) for run in runs],
        "pooled": summary(np.concatenate(runs)),
        "scope": "clock-density differentiation only; not a deadline qualification",
    }, indent=2))


if __name__ == "__main__":
    main()
