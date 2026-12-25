"""Diagnose native ECL deadlines without Python in the timed block path."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from scripts.check_ecl_fixed_step import RATES
from scripts.check_ecl_native_lab import FLAGS, SOURCE_C, BLOCK, BLOCKS, PASSES, clock_summary

HOST = SOURCE_C.with_name("ecl_clock_host.c")
NATIVE_FLAGS = tuple(flag for flag in FLAGS if flag != "-shared")
BASELINE_REV = "786db7935e8eba15ea1b7cb8571373a5089dfc06"
BASELINE_HASH = "63723120fe30e794e76a231357c17faa1afdd6f1e2e17b1cbf482c492fc61935"


def parse(raw):
    rows = []
    for index, line in enumerate(raw.splitlines()):
        parts = line.split()
        if len(parts) != 7:
            raise ValueError("Malformed native timing record.")
        pass_id, block, wall, cpu, exp, expm1 = map(int, parts[:6])
        if (pass_id, block) != divmod(index, BLOCKS) or min(wall, cpu, exp, expm1) < 0:
            raise ValueError("Native timing records are missing, out of order or invalid.")
        if len(parts[6]) != 16:
            raise ValueError("Malformed native probe digest.")
        rows.append((wall, cpu, exp, expm1, int(parts[6], 16)))
    if len(rows) != PASSES * BLOCKS:
        raise ValueError("Incomplete native clock capture.")
    return rows


def report(timed, counter, empty, rate):
    deadline = BLOCK / rate * 1e9
    repeats = []
    for run in range(PASSES):
        begin, end = run * BLOCKS, (run + 1) * BLOCKS
        real, counts, overhead = timed[begin:end], counter[begin:end], empty[begin:end]
        if any((w <= 0 or c <= 0 or e or m) for w, c, e, m, _ in real + overhead):
            raise ValueError("Timing rows must not come from the math-counter build.")
        if any((w or c or not e or not m) for w, c, e, m, _ in counts):
            raise ValueError("Expected untimed math counts from the instrumented build.")
        if [row[-1] for row in real] != [row[-1] for row in counts]:
            raise ValueError("Instrumented and timed runs did not follow the same state path.")
        total = [row[2] + row[3] for row in counts]
        slow = max(range(BLOCKS), key=lambda i: real[i][1])
        wall, cpu = (clock_summary([row[j] for row in real], deadline) for j in (0, 1))
        for stats, index in ((wall, 0), (cpu, 1)):
            stats["p50_us"] = float(np.median([row[index] for row in real]) / 1000)
        repeats.append({
            "wall": wall, "thread_cpu": cpu,
            "empty_wall": clock_summary([row[0] for row in overhead], deadline),
            "empty_cpu": clock_summary([row[1] for row in overhead], deadline),
            "math_calls_per_block": {"min": min(total), "median": float(np.median(total)), "max": max(total),
                                     "at_slowest_cpu_block": total[slow]},
            "elapsed_miss_blocks": [i for i, row in enumerate(real) if row[0] > deadline],
            "cpu_miss_blocks": [i for i, row in enumerate(real) if row[1] > deadline],
            "cpu_miss_math_calls": [total[i] for i, row in enumerate(real) if row[1] > deadline],
        })
    return {"deadline_us": deadline / 1000, "runs": repeats,
            "passed": all(not stats["misses"] and stats["p999_us"] < deadline / 2000
                          for row in repeats for stats in (row["wall"], row["thread_cpu"]))}


def build(folder, name, code):
    plain, instrumented = (folder / f"{name}-{mode}" for mode in ("plain", "count"))
    for program, extra in ((plain, ()), (instrumented, ("-DCOUNT_MATH", "-Wl,--wrap=exp,--wrap=expm1"))):
        subprocess.run(["cc", *NATIVE_FLAGS, *extra, str(HOST), str(code), "-o", str(program), "-lm"],
                       check=True, timeout=30)
    return plain, instrumented


def pinned_baseline(folder):
    root = SOURCE_C.parents[2]
    path = SOURCE_C.relative_to(root).as_posix()
    raw = subprocess.check_output(["git", "-C", str(root), "show", f"{BASELINE_REV}:{path}"], timeout=15)
    if sha256(raw).hexdigest() != BASELINE_HASH:
        raise ValueError("The pinned ECL baseline does not match.")
    target = folder / "baseline.c"
    target.write_bytes(raw)
    return target


def run(*, compare_baseline=False):
    rates, old_rates, order = {}, {}, {}
    with TemporaryDirectory(prefix="ecl-clock-") as directory:
        folder = Path(directory)
        candidate = build(folder, "candidate", SOURCE_C)
        baseline = build(folder, "baseline", pinned_baseline(folder)) if compare_baseline else None

        def read(binary, rate, mode):
            return parse(subprocess.check_output([str(binary), str(rate), mode], text=True, timeout=60))

        for index, rate in enumerate(RATES):
            by_candidate = [("candidate", candidate, rates)]
            if baseline:
                by_candidate.insert(index % 2, ("baseline", baseline, old_rates))
            order[str(rate)] = [name for name, _, _ in by_candidate]
            for _, (plain, instrumented), target in by_candidate:
                target[str(rate)] = report(read(plain, rate, "kernel"), read(instrumented, rate, "kernel"),
                                           read(plain, rate, "empty"), rate)
    return {"scope": "standalone clocks without Python call overhead; no general real-time qualification",
            "kernel_sha256": sha256(SOURCE_C.read_bytes()).hexdigest(),
            "host_sha256": sha256(HOST.read_bytes()).hexdigest(),
            "compiler": subprocess.check_output(["cc", "--version"], text=True).splitlines()[0],
            "platform": platform.platform(), "flags": NATIVE_FLAGS, "rates": rates, "order": order,
            "baseline": {"git_revision": BASELINE_REV, "kernel_sha256": BASELINE_HASH, "rates": old_rates}
                        if compare_baseline else None,
            "passed": all(row["passed"] for row in rates.values())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare-baseline", action="store_true")
    args = parser.parse_args()
    evidence = run(compare_baseline=args.compare_baseline)
    print(json.dumps(evidence, indent=2))
    raise SystemExit(not evidence["passed"])


if __name__ == "__main__":
    main()
