"""Run a fixture-only audio-kernel benchmark and independent model comparisons."""
import argparse
import ctypes as c
from hashlib import sha256
import json
import math
import os
from pathlib import Path
import platform
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from check_factory_compressor import Vec, check as check_compressor, native_backend, render
from check_factory_drive import ORACLE, State, alias_ratio, native as drive_backend, reference
from check_schmitt_voice import Note, State as VoiceState, compiled, samples
from circuit2dsp.spice_runtime import load_spice
from circuit2vult.compressor_factory import compile_compressor, emit_compressor_c
from circuit2vult.drive_factory import compile_drive, emit_drive_c
from circuit2vult.synth_upload import synth_artifacts

RATE, FRAMES = 48000, 64
FIXTURES = ROOT / "fixtures/factory"
HOST = Path(__file__).with_name("factory_benchmark_host.c")
# Owned independent circuit; no caller-supplied deck ever reaches ngspice.
SCHMITT_ORACLE = [
    "Finite-switch Schmitt independent transient",
    "Vrail vcc 0 1", "Rpull vcc wave 100", "Rtime wave cap 10000",
    "Ctime cap 0 100n ic=0.4", "Sgate wave 0 cap 0 control OFF",
    ".model control SW(RON=.001 ROFF=1e12 VT=.5 VH=.1)",
    ".tran 0.25u 10m 0 0.25u uic", ".end",
]


def schmitt_reference():
    spice = load_spice()
    spice.ngGet_Vec_Info.argtypes = [c.c_char_p]
    spice.ngGet_Vec_Info.restype = c.POINTER(Vec)
    spice.ngSpice_Circ.argtypes = [c.POINTER(c.c_char_p)]
    assert spice.ngSpice_Init(*([None] * 7)) == 0
    deck = (c.c_char_p * (len(SCHMITT_ORACLE) + 1))(
        *(line.encode("ascii") for line in SCHMITT_ORACLE), None)
    assert spice.ngSpice_Circ(deck) == 0
    assert spice.ngSpice_Command(b"run") == 0

    def vector(name):
        row = spice.ngGet_Vec_Info(name).contents
        return np.ctypeslib.as_array(row.real, shape=(row.length,)).copy()

    t, v = vector(b"time"), vector(b"wave")
    spice.ngSpice_Command(b"destroy all")
    idx = np.flatnonzero((v[:-1] < .5) & (v[1:] >= .5) & (t[:-1] > .002))
    assert len(idx) >= 6
    crossings = t[idx] + (.5-v[idx]) / (v[idx+1]-v[idx]) * (t[idx+1]-t[idx])
    return 1 / np.mean(np.diff(crossings))


def voice_check(artifact, directory):
    reference_hz = schmitt_reference()
    selected = artifact["frequency_hz"]
    assert abs(selected/reference_hz-1) < .001
    state, note = VoiceState(), Note()
    lib = compiled(artifact["voice_c_source"].encode("ascii"), directory)
    assert lib.schmitt_keys_init(c.byref(state), RATE)
    assert lib.schmitt_keys_prepare(c.byref(note), 69, RATE)
    assert lib.schmitt_keys_on(c.byref(state), c.byref(note))
    initial = samples(lib, state, FRAMES, FRAMES)
    first = int(np.flatnonzero(np.abs(initial) > 1e-12)[0])
    assert first <= 2
    samples(lib, state, RATE//100, FRAMES)
    signal = samples(lib, state, RATE, FRAMES)
    peak_bin = int(np.argmax(np.abs(np.fft.rfft(signal))))
    assert peak_bin == 440
    return {
        "original_circuit_generated_hz": selected,
        "original_circuit_ngspice_hz": reference_hz,
        "original_circuit_error_percent": 100 * abs(selected/reference_hz-1),
        "played_a4_fft_peak_hz_1hz_resolution": peak_bin,
        "latency": {"kernel_lookahead_frames": 0, "first_nonzero_threshold": 1e-12,
                    "first_nonzero_ramp_sample": first, "intentional_note_attack_ms": 8},
    }


def drive_check(data, directory):
    lib, _ = drive_backend(directory, data, "drive")
    vin, reference_output = reference(ORACLE)
    maximum = max(abs(lib.drive_transfer(float(x))-oracle)
                  for x, oracle in zip(vin, reference_output))
    assert maximum < 2e-5
    hz = 7313
    x = 1.3*np.sin(2*np.pi*hz*np.arange(RATE+1)/RATE)
    state = State()
    raw = np.array([lib.drive_transfer(v) for v in x[1:]])
    aa = np.array([lib.drive_next(c.byref(state),v) for v in x])[1:]
    reduction = 10*np.log10(alias_ratio(raw,hz,RATE)/alias_ratio(aa,hz,RATE))
    assert reduction > 4
    def captured_harmonic_ratio(values):
        spectrum = abs(np.fft.rfft(values))
        # The 2nd and 3rd are the only above-fundamental harmonics below Nyquist.
        return float(np.linalg.norm(spectrum[[2*hz,3*hz]])/spectrum[hz])
    state = State()
    lib.drive_next(c.byref(state), 0)
    # A small step exercises the midpoint fallback: response now, but averaged
    # across adjacent samples. This is not a measured interface latency.
    response = lib.drive_next(c.byref(state), .0001)
    assert response == lib.drive_transfer(.00005) != 0
    return {
        "ngspice_dc_points": len(vin), "max_static_error_volts": maximum,
        "adaa_nonharmonic_energy_ratio_improvement_db_at_7313hz": reduction,
        "nyquist_limited_harmonic_amplitude_ratio_raw": captured_harmonic_ratio(raw),
        "nyquist_limited_harmonic_amplitude_ratio_adaa": captured_harmonic_ratio(aa),
        "latency": {"kernel_lookahead_frames": 0, "step_response_frame": 0,
                    "local_small_signal_effective_delay_frames": .5,
                    "notes": "The ADAA interval includes the previous sample; not a constant integer transport delay."},
    }


def cpu(source, directory, profile, blocks, compiler):
    (directory/"generated.c").write_text(source, encoding="ascii")
    binary = directory/"benchmark"
    kernel = directory/"kernel.o"
    flags = ["-std=c99", "-O2", "-Wall", "-Wextra", "-Werror", "-fno-lto"]
    subprocess.run([compiler, *flags, "-I", str(directory), f"-DPROFILE={profile}",
                    "-DBENCH_KERNEL", "-c", str(HOST), "-o", str(kernel)], check=True)
    subprocess.run([compiler, *flags, str(HOST), str(kernel), "-lm", "-o", str(binary)], check=True)
    measured, empty = [], []
    for line in subprocess.check_output([binary, str(blocks)]).splitlines():
        kind, wall, thread = line.split()
        {"block": measured, "empty": empty}[kind.decode("ascii")].append((int(wall), int(thread)))
    assert len(measured) == blocks and len(empty) == 1024
    deadline = 1e9*FRAMES/RATE

    def quantiles(values):
        values = sorted(values)
        n = len(values)
        return {"p50_ns": values[math.ceil(.50*n)-1], "p99_ns": values[math.ceil(.99*n)-1],
                "worst_ns": values[-1]}

    def budget(values):
        results = quantiles(values)
        return {**results, "p99_percent_of_period": results["p99_ns"]/deadline*100,
                "blocks_at_or_over_period": sum(x >= deadline for x in values)}

    wall, thread = zip(*measured)
    return {"wall": budget(wall), "thread_cpu": budget(thread),
            "wall_over_period_thread_under": sum(w >= deadline > t for w, t in measured),
            "empty_bracket_ns": {"wall": quantiles([w for w, _ in empty]),
                                 "thread_cpu": quantiles([t for _, t in empty])}}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blocks", type=int, default=24000)
    parser.add_argument("--profile", choices=("all", "synth", "compressor", "drive"), default="all")
    args = parser.parse_args()
    if not 1000 <= args.blocks <= 1000000:
        parser.error("choose 1000–1000000 measured callback-sized blocks")
    compiler = os.environ.get("CC", "cc")
    result = {
        "scope": "mono generated C99 kernels, one local bench; not DAW or hardware",
        "git_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "tracked_tree_dirty": bool(subprocess.check_output(["git", "status", "--porcelain", "-uno"], cwd=ROOT)),
        "platform": platform.platform(), "architecture": platform.machine(),
        "compiler": subprocess.check_output([compiler, "--version"], text=True).splitlines()[0],
        "clock": "CLOCK_MONOTONIC outer wall bracket, CLOCK_THREAD_CPUTIME_ID inner bracket",
        "cpu_affinity": sorted(os.sched_getaffinity(0)) if hasattr(os,"sched_getaffinity") else None,
        "compiler_optimization": "-O2", "sample_rate_hz": RATE, "frames_per_block": FRAMES,
        "block_period_ms": 1000*FRAMES/RATE, "warmup_blocks": 1024, "measured_blocks_each": args.blocks,
        "profiles": {},
    }

    names = ("schmitt-oscillator.cir", "feedforward-compressor.cir", "antiparallel-drive.cir")
    with TemporaryDirectory(prefix="c2d-bench-") as tmp:
        for profile, name in enumerate(names, 1):
            if args.profile not in ("all", ("synth", "compressor", "drive")[profile-1]):
                continue
            directory = Path(tmp)/str(profile)
            directory.mkdir()
            data = (FIXTURES/name).read_bytes()
            if profile == 1:
                artifact = synth_artifacts(data)
                code = artifact["voice_c_source"]
                comparison = voice_check(artifact, directory)
            elif profile == 2:
                code = emit_compressor_c(compile_compressor(data))
                library = native_backend(data, directory, "compressor")
                comparison = check_compressor(RATE, library)
                pulse = np.array([.125, 0.0])
                _, observed = render(library, RATE, pulse, FRAMES)
                assert np.array_equal(pulse, observed)
                comparison["latency"] = {"kernel_lookahead_frames": 0, "impulse_response_frame": 0,
                                         "notes": "Detector gain uses prior envelope; no sample delay line."}
            else:
                code = emit_drive_c(compile_drive(data))
                comparison = drive_check(data, directory)
            result["profiles"][name] = {
                "source_sha256": sha256(data).hexdigest(),
                "timed_c99_sha256": sha256(code.encode("ascii")).hexdigest(),
                "comparison": comparison,
                "cpu": cpu(code, directory, profile, args.blocks, compiler),
            }

    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
