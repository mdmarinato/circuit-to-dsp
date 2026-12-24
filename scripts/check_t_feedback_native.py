"""Measure the pinned T-feedback export as native floats, without a plugin host."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from circuit2dsp.opamp import DominantPole
from circuit2vult.automatic import convert
from scripts.check_t_feedback_holdout import A0, FS, GBW, INPUT_SHA256, agree, oracle
from scripts.report_rc_fidelity import errors

ROOT = Path(__file__).resolve().parents[1]
N = 8192
DRIVER = r"""
#include <cstdio>
#include <cmath>
#include <limits>
#include "circuit.h"
static_assert(std::numeric_limits<float>::is_iec559 &&
              std::numeric_limits<float>::digits == 24);
int main(int argc, char**) {
#ifdef FINITE
    Circuit_process_type state{};
    Circuit_process_init(state);
#else
    (void) argc;
#endif
    for (unsigned i = 0; i < %(samples)d; ++i) {
        const float x = i == 0 ? 1.f : 0.f;
#ifdef FINITE
        if (argc > 1) Circuit_process_init(state);
        const float y = Circuit_process(state, x);
#else
        const float y = Circuit_process(x);
#endif
        if (!std::isfinite(y)) return 2;
        std::printf("%%a\n", static_cast<double>(y));
    }
}
"""


def trace(executable, *args):
    raw = subprocess.check_output([executable, *args], text=True, timeout=15)
    signal = np.asarray([float.fromhex(line) for line in raw.splitlines()])
    if signal.shape != (N,) or not np.all(np.isfinite(signal)) or abs(signal[-1]) > 1e-12:
        raise ValueError("Native trace has the wrong size, nonfinite output, or a residual tail.")
    return signal


def main():
    source = ROOT / "fixtures/owned-opamp/t-feedback/positive.cir"
    if sha256(source.read_bytes()).hexdigest() != INPUT_SHA256:
        raise ValueError("Native comparison requires the frozen authored fixture.")
    compiler = ROOT / "node_modules/vult/vultc.js"
    if json.loads(compiler.with_name("package.json").read_text())["version"] != "0.4.15":
        raise ValueError("Requalify the native comparison when the Vult version changes.")
    frequency, reference, _ = oracle()
    transform = np.exp(-2j * np.pi * frequency[:, None] * np.arange(N) / FS)
    report = {"scope": "pinned_native_numeric_only", "hardware": "not_run", "fs_hz": FS,
              "points": len(frequency), "vult": "0.4.15", "input_sha256": INPUT_SHA256,
              "cxx": subprocess.check_output(["c++", "--version"], text=True).splitlines()[0]}
    with TemporaryDirectory() as directory:
        for mode in ("ideal", "finite"):
            work = Path(directory, mode)
            finite = mode == "finite"
            receipt = convert(source, work, opamp=DominantPole(A0, GBW) if finite else None)
            if receipt.get("status") != "passed" or receipt.get("input_sha256") != INPUT_SHA256:
                raise ValueError(f"No passing export for {mode}.")
            subprocess.run(["node", compiler, "-ccode", "-samplerate", str(FS),
                            "-o", "circuit", "Circuit.vult"], cwd=work, check=True, timeout=30)
            driver = work / "probe.cpp"
            driver.write_text(DRIVER % {"samples": N})
            case = {name + "_sha256": sha256((work / name).read_bytes()).hexdigest()
                    for name in ("Circuit.vult", "circuit.cpp", "circuit.h")}
            traces = []
            for opts in ("-O0", "-O2"):
                executable = work / "probe"
                subprocess.run(["c++", "-std=c++17", opts, "-ffp-contract=off",
                                "-fno-fast-math", "-I", ROOT / "plugins",
                                *(["-DFINITE"] if finite else []),
                                "circuit.cpp", driver, "-o", executable],
                               cwd=work, check=True, timeout=30)
                signal = trace(executable)
                traces.append(signal)
                case[opts] = {"dc": float(np.sum(signal)),
                              "vs_ngspice": agree(transform @ signal, reference[mode])}
                if finite:
                    response = transform @ trace(executable, "--reset-each-frame")
                    try:
                        agree(response, reference[mode])
                    except ValueError:
                        case[opts]["reset_each_frame_vs_ngspice"] = errors(response, reference[mode])
                    else:
                        raise ValueError("Resetting the amplifier state wrongly passed.")
            case["identical_values_across_optimization"] = bool(np.array_equal(*traces))
            report[mode] = case
    print(json.dumps(report, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
