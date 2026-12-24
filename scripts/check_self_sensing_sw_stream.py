"""Check exact Dune numerical stream and indicative host timing (no audio/export route)."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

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
static double wall[iterations], cpu[iterations];

static double elapsed_us(struct timespec a, struct timespec b) {
    return 1e6 * (double)(b.tv_sec - a.tv_sec) + 1e-3 * (double)(b.tv_nsec - a.tv_nsec);
}

int main(void) {
    c2d_sw_stream_state state;
    volatile double sink = 0.;
    double y[frames];
    c2d_sw_stream_reset(&state);
    for (unsigned i = 0; i < warmup; ++i) c2d_sw_stream_process(&state, y, frames);
    for (unsigned i = 0; i < iterations; ++i) {
        struct timespec wall_a, wall_b, cpu_a, cpu_b;
        if (clock_gettime(CLOCK_MONOTONIC, &wall_a)) return 2;
        if (clock_gettime(CLOCK_THREAD_CPUTIME_ID, &cpu_a)) return 2;
        c2d_sw_stream_process(&state, y, frames);
        if (clock_gettime(CLOCK_THREAD_CPUTIME_ID, &cpu_b)) return 2;
        if (clock_gettime(CLOCK_MONOTONIC, &wall_b)) return 2;
        wall[i] = elapsed_us(wall_a, wall_b);
        cpu[i] = elapsed_us(cpu_a, cpu_b);
        sink += y[0];
    }
    for (unsigned i = 0; i < iterations; ++i) printf("%.3f %.3f\n", wall[i], cpu[i]);
    return !isfinite(sink);
}
"""


def _read(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return ""


def clock_identity():
    proc = _read("/proc/cpuinfo").splitlines()
    models = sorted({row.partition(":")[2].strip() for row in proc if row.startswith("model name")})
    affinity = sorted(os.sched_getaffinity(0))
    root = Path(f"/sys/devices/system/cpu/cpu{affinity[0]}/cpufreq")
    return {
        "cpu_models": models, "architecture": platform.machine(), "kernel_release": platform.release(),
        "allowed_logical_cpus": len(affinity), "cpu_affinity_pinned_by_harness": False,
        "representative_cpu_frequency_khz": {
            label: value or None
            for label, value in (
                ("base", _read(root / "base_frequency")),
                ("reported_max", _read(root / "cpuinfo_max_freq")),
            )
        },
        "representative_cpu_governor": _read(root / "scaling_governor") or None,
        "monotonic_clock_resolution_s": time.clock_getres(time.CLOCK_MONOTONIC),
        "thread_cpu_clock_resolution_s": time.clock_getres(time.CLOCK_THREAD_CPUTIME_ID),
    }


def distribution(times, budget):
    quantiles = np.percentile(times, [50, 95, 99, 99.9])
    result = dict(zip(("p50_us", "p95_us", "p99_us", "p99_9_us"), map(float, quantiles)))
    result.update(max_us=float(np.max(times)), over_budget=int(np.count_nonzero(times > budget)))
    return result


def summarize_pair(times, budget):
    if (times.ndim != 2 or times.shape[1] != 2 or not len(times)
            or not np.all(np.isfinite(times)) or np.any(times < 0)):
        raise ValueError("Invalid paired timing values.")
    wall, cpu = times.T
    wall_miss, cpu_miss = wall > budget, cpu > budget
    return {
        "wall": distribution(wall, budget), "thread_cpu": distribution(cpu, budget),
        "over_budget_wall_only": int(np.count_nonzero(wall_miss & ~cpu_miss)),
        "over_budget_cpu_only": int(np.count_nonzero(cpu_miss & ~wall_miss)),
        "over_budget_both": int(np.count_nonzero(wall_miss & cpu_miss)),
        "max_wall_minus_thread_cpu_us": float(np.max(wall - cpu)),
        "wall_p99_below_half_budget": bool(np.percentile(wall, 99) <= budget / 2),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dune-literal", required=True, type=Path)
    parser.add_argument("--repeats", type=int, choices=range(2, 7), default=3)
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
            budget = 64 / rate * 1e6
            runs = []
            for _ in range(args.repeats):
                measured = np.fromstring(subprocess.check_output([str(exe)], text=True), sep=" ")
                if len(measured) != 24000:
                    raise ValueError("Timing bench returned an incomplete result.")
                runs.append(measured.reshape(12000, 2))
            reports.append({
                "rate_hz": rate, "block_frames": 64, "blocks_per_repeat": len(runs[0]), "warmup_blocks": 512,
                "block_budget_us": budget,
                "repeat_results": [summarize_pair(times, budget) for times in runs],
                "pooled": summarize_pair(np.concatenate(runs), budget),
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
        "host": clock_identity(),
        "compiler": subprocess.check_output(["cc", "--version"], text=True).splitlines()[0],
        "clock": {
            "wall": "CLOCK_MONOTONIC", "cpu": "CLOCK_THREAD_CPUTIME_ID",
            "order": "wall-start, thread-cpu-start, unchanged process call, thread-cpu-end, wall-end",
            "notes": "Nested intervals include timer overhead; wall-only misses do not identify their cause.",
        },
        "numerical_gates_pass": proof, "wall_clock_advisory": True, "rates": reports,
    }, indent=2))
    return not proof


if __name__ == "__main__":
    raise SystemExit(main())
