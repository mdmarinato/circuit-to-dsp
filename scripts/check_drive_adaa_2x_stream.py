"""Compile a causal 2x ADAA stream harness; never used by Studio."""
import argparse
import ctypes as c
from hashlib import sha256
import json
from pathlib import Path
import statistics
import subprocess
from tempfile import TemporaryDirectory
from time import perf_counter_ns

import numpy as np

from circuit2vult.drive_factory import compile_drive, emit_drive_c
from scripts.check_drive_adaa_2x import H, TAPS, drive_period, periodic_fir
from scripts.check_drive_nyquist_alias import BINS, FS, N
from scripts.check_factory_drive import FIXTURE

BODY = """
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
typedef struct { double hist[256]; unsigned head; } Stage;
typedef struct { Stage interpolator, decimator; DriveState drive; } Stream;

static double fir(Stage *s, double x) {
    s->head = (s->head + 255u) & 255u;
    s->hist[s->head] = x;
    double y = 0;
    for (unsigned tap = 0; tap < @TAPS@; ++tap)
        y += taps[tap] * s->hist[(s->head+tap)&255u];
    return y;
}
static double high_tick(Stream *s, double x) {
    double up = 2.0 * fir(&s->interpolator, x);
    return fir(&s->decimator, drive_next(&s->drive, up));
}
Stream *stream_create(void) { return calloc(1, sizeof(Stream)); }
void stream_delete(Stream *s) { free(s); }
void stream_reset(Stream *s) { memset(s, 0, sizeof(*s)); }
void stream_run(Stream *s, const double *input, double *output, size_t n) {
    for (size_t i = 0; i < n; ++i) {
        output[i] = high_tick(s, input[i]);
        (void)high_tick(s, 0.0);
    }
}
"""
WARMUP_PERIODS = 3
ERROR_MAX_V = 2e-9
MUTANT_MIN_V = .001
DOUBLE_P = c.POINTER(c.c_double)


def build(root):
    src, module = root / "stream.c", root / "stream.so"
    driver = emit_drive_c(compile_drive(FIXTURE.read_bytes()))
    table = f"\nstatic const double taps[{TAPS}] = {{ " + ", ".join(float(x).hex() for x in H) + " };\n"
    src.write_text(driver + table + BODY.replace("@TAPS@", str(TAPS)), encoding="ascii")
    subprocess.run(("cc", "-std=c99", "-Wall", "-Wextra", "-Werror", "-pedantic", "-O2",
                    "-shared", "-fPIC", str(src), "-lm", "-o", str(module)), check=True, timeout=30)
    lib = c.CDLL(str(module))
    lib.stream_create.argtypes, lib.stream_create.restype = [], c.c_void_p
    lib.stream_delete.argtypes, lib.stream_delete.restype = [c.c_void_p], None
    lib.stream_reset.argtypes, lib.stream_reset.restype = [c.c_void_p], None
    lib.stream_run.argtypes, lib.stream_run.restype = [c.c_void_p, DOUBLE_P, DOUBLE_P, c.c_size_t], None
    # Use the identical linked generated drive for the periodic comparator.
    from scripts.check_factory_drive import State
    lib.drive_next.argtypes, lib.drive_next.restype = [c.POINTER(State), c.c_double], c.c_double
    return lib, sha256(src.read_bytes()).hexdigest()


def render(lib, state, samples, pattern):
    out = np.empty_like(samples)
    start = blocks = 0
    while start < len(samples):
        end = min(start + pattern[blocks % len(pattern)], len(samples))
        lib.stream_run(state, samples[start:end].ctypes.data_as(DOUBLE_P),
                       out[start:end].ctypes.data_as(DOUBLE_P), end-start)
        start, blocks = end, blocks + 1
    return out


def periodic_target(lib, probe):
    up = np.zeros(len(probe) * 2)
    up[::2] = probe
    return periodic_fir(drive_period(lib, 2 * periodic_fir(up)))[::2]


def checked_output(output, shape, label):
    if output.shape != shape or not np.isfinite(output).all():
        raise ValueError(f"{label}: expected finite output with shape {shape}.")
    return output


def analyze(lib):
    results = []
    for centered in BINS:
        probe = 1.3 * np.sin(2 * np.pi * centered * np.arange(N) / N)
        signal = np.tile(probe, WARMUP_PERIODS + 1)
        state = lib.stream_create()
        if not state:
            raise MemoryError("Couldn't allocate laboratory stream.")
        try:
            batches = []
            for partition in ((1,), (64,), (7, 1, 64, 113, 5, 128, 17)):
                lib.stream_reset(state)
                batches.append(checked_output(render(lib, state, signal, partition),
                                              signal.shape, f"Active partition {partition}"))
            bit_exact_fragments = all(y.tobytes() == batches[0].tobytes() for y in batches[1:])
            expected = checked_output(periodic_target(lib, probe), probe.shape, "Periodic target")
            warm_error = float(max(abs(batches[0][-N:] - expected)))
            cold_error = float(max(abs(batches[0][:N] - expected)))
            silence = np.zeros(N)
            dirty = checked_output(render(lib, state, silence, (64,)), silence.shape, "Dirty silence")
            lib.stream_reset(state)
            clean = checked_output(render(lib, state, silence, (64,)), silence.shape, "Reset silence")
            lib.stream_reset(state)
            reset_replay = checked_output(render(lib, state, signal, (64,)),
                                          signal.shape, "Reset signal")
            results.append({"hz": centered * FS / N, "steady_alignment_error_v": warm_error,
                            "without_warmup_error_v": cold_error,
                            "without_reset_silence_contamination_v": float(max(abs(dirty))),
                            "fragmentation_bit_exact": bit_exact_fragments,
                            "reset_signal_bit_exact": reset_replay.tobytes() == batches[0].tobytes(),
                            "reset_silence_exact": bool(np.all(clean == 0))})
        finally:
            lib.stream_delete(state)
    return results


def time_calls(lib):
    """Illustrative local Python-to-C calls; not a real-time benchmark."""
    count = 64
    probe = 1.3 * np.sin(2 * np.pi * BINS[-1] * np.arange(N) / N)
    blocks = [probe[i:i+count].ctypes.data_as(DOUBLE_P) for i in range(0, N, count)]
    output = np.empty(count).ctypes.data_as(DOUBLE_P)
    state = lib.stream_create()
    if not state:
        raise MemoryError("Couldn't allocate timing stream.")
    elapsed = []
    try:
        for i in range(128):
            lib.stream_run(state, blocks[i % len(blocks)], output, count)
        for i in range(512):
            then = perf_counter_ns()
            lib.stream_run(state, blocks[i % len(blocks)], output, count)
            elapsed.append(perf_counter_ns()-then)
    finally:
        lib.stream_delete(state)
    return {"frames_per_call": count, "measured_calls": len(elapsed),
            "local_median_microseconds": statistics.median(elapsed) / 1000,
            "local_max_microseconds": max(elapsed) / 1000,
            "scope": "wall time of Python-to-C laboratory calls; not a real-time guarantee"}


def check(timing=False):
    with TemporaryDirectory(prefix="c2d-causal-adaa-") as d:
        lib, source_sha = build(Path(d))
        runs = analyze(lib)
        measured = time_calls(lib) if timing else None
    passes = {
        "stream_equivalence": all(r["steady_alignment_error_v"] <= ERROR_MAX_V for r in runs),
        "fragmentation_and_reset": all(r["fragmentation_bit_exact"] and r["reset_signal_bit_exact"]
                                       and r["reset_silence_exact"] for r in runs),
        "omit_warmup_detected": any(r["without_warmup_error_v"] > MUTANT_MIN_V for r in runs),
        "omit_reset_detected": any(r["without_reset_silence_contamination_v"] > MUTANT_MIN_V for r in runs),
    }
    return {"scope": "owned_causal_drive_2x_laboratory_only", "status": "matched" if all(passes.values()) else "not_matched",
            "source_sha256": source_sha, "fir_coefficient_sha256": sha256(H.astype(">f8").tobytes()).hexdigest(),
            "warmup_frames": WARMUP_PERIODS*N, "tolerances_v": {"steady_max": ERROR_MAX_V,
                                                               "negative_separation_min": MUTANT_MIN_V},
            "checks": passes, "runs": runs, "timing": measured}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--time-local", action="store_true")
    result = check(parser.parse_args().time_local)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["status"] == "matched" else 1)
