"""Check exact Dune numerical stream and indicative host timing (no audio/export route)."""

import argparse
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

from circuit2vult.native_self_sensing_sw_band import probe
from circuit2vult.native_self_sensing_sw_stream import emit_stream_c
from scripts.check_self_sensing_sw_band import DUNE_SHA, RATES

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests"))
from test_native_self_sensing_sw_stream import State, compile_library, run

BENCH = r"""
#define _POSIX_C_SOURCE 200809L
#include <stdio.h>
#include <time.h>
#include "stream.c"

enum { frames=64, warmup=512, iterations=12000 };
static double timings[iterations];

int main(void) {
    c2d_sw_stream_state state;
    volatile double sink = 0.;
    double y[frames];
    c2d_sw_stream_reset(&state);
    for (unsigned i = 0; i < warmup; ++i) c2d_sw_stream_process(&state, y, frames);
    for (unsigned i = 0; i < iterations; ++i) {
        struct timespec a, b;
        if (clock_gettime(CLOCK_MONOTONIC, &a)) return 2;
        c2d_sw_stream_process(&state, y, frames);
        if (clock_gettime(CLOCK_MONOTONIC, &b)) return 2;
        timings[i] = 1e6 * (double)(b.tv_sec - a.tv_sec) + 1e-3 * (double)(b.tv_nsec - a.tv_nsec);
        sink += y[0];
    }
    for (unsigned i = 0; i < iterations; ++i) printf("%.3f\n", timings[i]);
    return !isfinite(sink);
}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dune-literal", required=True, type=Path)
    args = parser.parse_args()
    raw = args.dune_literal.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DUNE_SHA:
        parser.error("Expected the byte-exact pinned Dune literal.")
    reports = []
    with TemporaryDirectory() as directory:
        for rate in RATES:
            root = Path(directory) / str(rate)
            root.mkdir()
            api, _ = compile_library(root, raw, rate)
            state = State()
            api.c2d_sw_stream_reset(state)
            y = run(api, state, (8192,))
            api.c2d_sw_stream_reset(state)
            z = run(api, state, (0, 1, 64, 15, 4096, 4016))
            ref = probe(raw, rate, len(y))
            (root / "stream.c").write_text(emit_stream_c(raw, rate))
            bench = root / "bench.c"
            bench.write_text(BENCH)
            exe = root / "bench"
            subprocess.run(["cc", "-std=c99", "-O2", "-pedantic", "-Wall", "-Wextra", "-Werror",
                            str(bench), "-lm", "-o", str(exe)], check=True)
            times = np.fromstring(subprocess.check_output([str(exe)], text=True), sep="\n")
            if len(times) != 12000 or not np.all(np.isfinite(times)):
                raise ValueError("Timing bench returned an incomplete result.")
            budget = 64 / rate * 1e6
            p50, p95, p99, p999 = (float(t) for t in np.percentile(times, [50, 95, 99, 99.9]))
            reports.append({
                "rate_hz": rate, "block_frames": 64, "blocks": len(times), "warmup_blocks": 512,
                "block_budget_us": budget, "p50_us": p50, "p95_us": p95, "p99_us": p99, "p99_9_us": p999,
                "max_us": float(np.max(times)), "over_budget": int(np.count_nonzero(times > budget)),
                "p99_below_half_budget": p99 <= budget / 2,
                "split_bit_exact": y.tobytes() == z.tobytes(),
                "oracle_max_abs_error_v": float(np.max(np.abs(y - ref))),
                "off_by_one_error_v": float(np.max(np.abs(y[:-1] - ref[1:]))),
                "state_bytes": api.c2d_sw_stream_state_bytes(),
                "algorithmic_delay_output_samples": 32,
                "availability_delay_with_aperture_output_samples": 32 + 1/16,
            })
    proof = all(row["split_bit_exact"] and row["oracle_max_abs_error_v"] <= 2e-8
                and row["off_by_one_error_v"] > .01 for row in reports)
    print(json.dumps({
        "source_sha256": DUNE_SHA,
        "architecture": platform.machine(),
        "compiler": subprocess.check_output(["cc", "--version"], text=True).splitlines()[0],
        "clock": "CLOCK_MONOTONIC, elapsed host time includes timer overhead",
        "numerical_gates_pass": proof, "wall_clock_advisory": True, "rates": reports,
    }, indent=2))
    return not proof


if __name__ == "__main__":
    raise SystemExit(main())
