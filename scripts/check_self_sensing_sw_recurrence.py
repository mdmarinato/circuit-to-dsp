"""One paired numerical comparison of exact versus interior-recurrence streaming."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from circuit2vult.native_self_sensing_sw_stream import emit_stream_c, emit_stream_recurrence_c
from scripts.check_self_sensing_sw_band import DUNE_SHA, RATES
from scripts.check_self_sensing_sw_stream import clock_identity, summarize_pair

RENAMES = (
    "C2D_TAPS C2D_HALF c2d_sw_stream_state coefficients duration baseline equilibrium tau aperture "
    "c2d_sw_stream_state_bytes c2d_sw_stream_reset c2d_sw_stream_process segment_area aperture_integral push"
).split()
BENCH = r"""
#include <time.h>
#include <stdio.h>

enum { frames=64, group=16, groups=750, warmup=512 };
static double results[groups][4];

static double us(struct timespec a, struct timespec b) {
    return 1e6*(double)(b.tv_sec-a.tv_sec) + 1e-3*(double)(b.tv_nsec-a.tv_nsec);
}

static int clocks(struct timespec *wall, struct timespec *cpu, int end) {
    return end ? (clock_gettime(CLOCK_THREAD_CPUTIME_ID, cpu) || clock_gettime(CLOCK_MONOTONIC, wall))
               : (clock_gettime(CLOCK_MONOTONIC, wall) || clock_gettime(CLOCK_THREAD_CPUTIME_ID, cpu));
}

#define ARM(STATE, OUT, FN, COL) { \
    struct timespec wa,wb,ca,cb; \
    if (clocks(&wa,&ca,0)) return 2; \
    for (unsigned f=0;f<group;++f) FN(&(STATE), (OUT)[f], frames); \
    if (clocks(&wb,&cb,1)) return 2; \
    results[i][COL]=us(wa,wb); results[i][COL+1]=us(ca,cb); \
}

int main(void) {
    c2d_sw_stream_state a;
    recur_c2d_sw_stream_state b;
    double y[group][frames], z[group][frames], max_delta=0.0;
    c2d_sw_stream_reset(&a);
    recur_c2d_sw_stream_reset(&b);
    for (unsigned i=0;i<warmup;++i) {
        c2d_sw_stream_process(&a,y[0],frames);
        recur_c2d_sw_stream_process(&b,z[0],frames);
        for (unsigned j=0;j<frames;++j) {
            if (!isfinite(y[0][j]) || !isfinite(z[0][j])) return 3;
            const double delta=fabs(y[0][j]-z[0][j]);
            if (delta>max_delta) max_delta=delta;
        }
    }
    for (unsigned i=0;i<groups;++i) {
        if (i & 1) ARM(a,y,c2d_sw_stream_process,0)
        ARM(b,z,recur_c2d_sw_stream_process,2)
        if (!(i & 1)) ARM(a,y,c2d_sw_stream_process,0)
        if (a.elapsed!=b.elapsed || a.correction!=b.correction || a.head!=b.head || a.phase!=b.phase || a.started!=b.started) return 4;
        if (b.interiors>256) return 5;
        for (unsigned f=0;f<group;++f)
            for (unsigned j=0;j<frames;++j) {
                if (!isfinite(y[f][j]) || !isfinite(z[f][j])) return 3;
                const double delta=fabs(y[f][j]-z[f][j]);
                if (delta>max_delta) max_delta=delta;
            }
    }
    printf("%zu %zu %.17g\n", sizeof(a), sizeof(b), max_delta);
    for (unsigned i=0;i<groups;++i)
        printf("%.3f %.3f %.3f %.3f\n",results[i][0],results[i][1],results[i][2],results[i][3]);
    return 0;
}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dune-literal", required=True, type=Path)
    args = parser.parse_args()
    raw = args.dune_literal.read_bytes()
    if sha256(raw).hexdigest() != DUNE_SHA:
        parser.error("Expected the byte-exact pinned Dune literal.")
    measurements = []
    for rate in RATES:
        with TemporaryDirectory() as d:
            directory = Path(d)
            exact = emit_stream_c(raw, rate)
            variant = emit_stream_recurrence_c(raw, rate)
            source = directory / "compare.c"
            rename = "".join(f"#define {name} recur_{name}\n" for name in RENAMES)
            unrename = "".join(f"#undef {name}\n" for name in RENAMES)
            source.write_text("#define _POSIX_C_SOURCE 200809L\n" + exact + rename + variant + unrename + BENCH)
            binary = directory / "compare"
            subprocess.run(["cc", "-std=c99", "-O2", "-pedantic", "-Wall", "-Wextra", "-Werror",
                            str(source), "-lm", "-o", str(binary)], check=True)
            line, tail = subprocess.check_output([str(binary)], text=True).split("\n", 1)
            exact_size, variant_size, error = line.split()
            values = np.fromstring(tail, sep=" ").reshape(750, 4)
            budget = 16 * 64 / rate * 1e6
            a, b = summarize_pair(values[:, :2], budget), summarize_pair(values[:, 2:], budget)
            a_cpu, b_cpu = a["thread_cpu"]["p50_us"], b["thread_cpu"]["p50_us"]
            measurements.append({
                "rate_hz": rate, "block_frames": 64, "group_calls": 16, "groups": len(values),
                "warmup_blocks": 512, "group_budget_us": budget,
                "exact": a, "variant": b,
                "median_thread_cpu_gain_fraction": (a_cpu - b_cpu) / a_cpu,
                "variant_max_abs_delta_v": float(error),
                "exact_state_bytes": int(exact_size), "variant_state_bytes": int(variant_size),
                "original_emitted_c_sha256": sha256(exact.encode()).hexdigest(),
                "phase_head_elapsed_equal_every_group": True,
            })
    gates = all(q["variant_max_abs_delta_v"] <= 2e-9
                and q["median_thread_cpu_gain_fraction"] >= .10 for q in measurements)
    print(json.dumps({
        "historical_source_sha256": DUNE_SHA,
        "host": clock_identity(), "compiler": subprocess.check_output(["cc", "--version"], text=True).splitlines()[0],
        "comparison": "same -O2 translation unit; alternate order; CPU and monotonic paired by group",
        "local_comparison_gates_pass": gates, "product_release_held": True, "rates": measurements,
    }, indent=2))
    return not gates


if __name__ == "__main__":
    raise SystemExit(main())
