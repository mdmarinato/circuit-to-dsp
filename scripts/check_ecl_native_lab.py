"""Verify the standalone C99 ECL fixture without exporting or playing media."""

import argparse
import ctypes as c
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic_ns, thread_time_ns

import numpy as np

from scripts.check_circuitjs_ecl_tank import SOURCE, SOURCE_SHA256
from scripts.check_circuitjs_relaxation_engine import exact_checkout
from scripts.check_ecl_fixed_step import RATES, compare, resample
from scripts.check_ecl_ngspice_reference import END, reference_trace, summarize

SOURCE_C = Path(__file__).resolve().parents[1] / "fixtures/solver/ecl_lab.c"
FLAGS = ("-std=c99", "-O2", "-Wall", "-Wextra", "-Werror", "-pedantic", "-fno-fast-math",
         "-ffp-contract=off", "-shared", "-fPIC")
BLOCK = 64
BLOCKS = 4096
PASSES = 3


class State(c.Structure):
    _fields_ = [("tank", c.c_double), ("current", c.c_double), ("rate", c.c_uint)]


def compile_lab(folder, compiler="cc"):
    target = folder / "ecl.so"
    subprocess.run([compiler, *FLAGS, str(SOURCE_C), "-o", str(target), "-lm"], check=True, timeout=30)
    library = c.CDLL(str(target))
    library.ecl_reset.argtypes = [c.POINTER(State), c.c_uint, c.c_int]
    library.ecl_process.argtypes = [c.POINTER(State), c.POINTER(c.c_double), c.c_size_t]
    for function in (library.ecl_reset, library.ecl_process):
        function.restype = c.c_int
    return library


def pointer(buffer):
    return buffer.ctypes.data_as(c.POINTER(c.c_double))


def verify_stream(library, rate, stored):
    count = round(rate * END)
    single = np.empty((count, 3))
    split = np.empty_like(single)
    state = State()
    if not library.ecl_reset(c.byref(state), rate, stored):
        raise ValueError("Native reset refused valid input.")
    if not library.ecl_process(c.byref(state), pointer(single), count):
        raise ValueError("Native reference block failed.")
    final = state.tank, state.current
    if not library.ecl_reset(c.byref(state), rate, stored):
        raise ValueError("Native restart failed.")
    cursor = 0
    for index in range(count):
        n = min((1, 37, 509, 64, 8, 211)[index % 6], count - cursor)
        if not library.ecl_process(c.byref(state), pointer(split[cursor:]), n):
            raise ValueError("Native split block failed.")
        cursor += n
        if cursor == count:
            break
    if split.tobytes() != single.tobytes() or final != (state.tank, state.current):
        raise ValueError("Split/reset changed observable output or final state.")
    return single


def clock_summary(values, deadline):
    return {"p999_us": float(np.quantile(values, .999) / 1000),
            "max_us": max(values) / 1000, "misses": sum(value > deadline for value in values)}


def timed_rate(library, rate):
    buffer = np.empty((BLOCK, 3))
    state = State()
    out, state_ref = pointer(buffer), c.byref(state)
    wall, cpu = [0] * BLOCKS, [0] * BLOCKS
    rows = []
    deadline = BLOCK / rate * 1e9
    call = library.ecl_process
    for _ in range(PASSES):
        if not library.ecl_reset(state_ref, rate, 1):
            raise ValueError("Timed reset failed.")
        for _ in range(128):
            if not call(state_ref, out, BLOCK):
                raise ValueError("Timed warm-up failed.")
        for i in range(BLOCKS):
            t_wall, t_cpu = monotonic_ns(), thread_time_ns()
            status = call(state_ref, out, BLOCK)
            used_cpu, used_wall = thread_time_ns() - t_cpu, monotonic_ns() - t_wall
            if not status:
                raise ValueError("Timed block failed.")
            wall[i], cpu[i] = used_wall, used_cpu
        rows.append({"wall": clock_summary(wall, deadline), "thread_cpu": clock_summary(cpu, deadline)})
    passed = all(not stats["misses"] and stats["p999_us"] < deadline / 2000
                 for row in rows for stats in row.values())
    return {"deadline_us": deadline / 1000, "runs": rows, "passed": passed}


def run(root, drawing, *, timing=False):
    exact_checkout(root, {"PATH": os.environ.get("PATH", os.defpath)})
    raw = drawing.read_bytes()
    if sha256(raw).hexdigest() != SOURCE_SHA256 or (root / SOURCE).read_bytes() != raw:
        raise ValueError("Use the exact original ECL drawing.")
    cases = {}
    with TemporaryDirectory(prefix="native-ecl-lab-") as tmp:
        library = compile_lab(Path(tmp))
        for stored in (True, False):
            reference, deck = reference_trace(4474, 3.125e-6, stored=stored)
            reference_hash = summarize(reference, 3.125e-6, stored)["trace_sha256"]
            for rate in RATES:
                numeric = verify_stream(library, rate, stored)
                t = np.arange(1, len(numeric) + 1) / rate
                key = f"{'saved' if stored else 'zero_storage'}_{rate}"
                cases[key] = {"split_and_reset_exact": True, "deck_sha256": deck,
                              "reference_trace_sha256": reference_hash,
                              "candidate_sha256": sha256(numeric.astype("<f8").tobytes()).hexdigest(),
                              **compare(t, numeric, resample(reference, t), rate)}
        clocks = {str(rate): timed_rate(library, rate) for rate in RATES} if timing else {}
    return {"scope": "standalone C99 numerical lab, not Studio or host qualification",
            "source_sha256": SOURCE_SHA256, "c_sha256": sha256(SOURCE_C.read_bytes()).hexdigest(),
            "compiler": subprocess.check_output(["cc", "--version"], text=True).splitlines()[0],
            "flags": FLAGS, "platform": platform.platform(), "cases": cases,
            "numerical_passed": all(case["passed"] for case in cases.values()),
            "timing": {"frames": BLOCK, "blocks_per_pass": BLOCKS, "rates": clocks} if timing else None,
            "timing_passed": all(clock["passed"] for clock in clocks.values()) if timing else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("circuitjs_root", type=lambda value: Path(value).resolve())
    parser.add_argument("original", type=lambda value: Path(value).resolve())
    parser.add_argument("--timing", action="store_true")
    args = parser.parse_args()
    result = run(args.circuitjs_root, args.original, timing=args.timing)
    print(json.dumps(result, indent=2, allow_nan=False))
    raise SystemExit(not result["numerical_passed"] or result["timing_passed"] is False)


if __name__ == "__main__":
    main()
