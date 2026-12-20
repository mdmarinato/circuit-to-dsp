"""Build and measure the exact optional WDF header before publishing a bundle."""

from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from circuit2dsp.wdf import Unsupported, wdf_namespace, wdf_source
from scripts.report_rc_fidelity import (FS, IMPLEMENTATION_LIMITS, SAMPLES,
                                        digest, errors, impulse, within_implementation_limits)
from scripts.spice_decks import ac_responses

HEADER_SHA256 = "f4ed8c854314cc6943cc9c92295ab8f5117e6c7e94b3e250f3d2cf3d3967d4e6"
PEAK_LIMIT = 1e-9
FACTORS = (1, 2, 4)


def render(folder, source, namespace):
    (folder / "CircuitWdf.h").write_text(source)
    runs = "\n    ".join(f"run<{FS * k}>({SAMPLES * k});" for k in FACTORS)
    harness = f"""#include <cstdio>
#include <cstdlib>
#include "CircuitWdf.h"
template <int Rate>
void run(int count) {{
    {namespace}::Circuit<Rate> left, right;
    left.processSample(-0.5);
    left.reset();
    for (int i = 0; i < count; ++i) {{
        const double y = left.processSample(i == 0 ? 1.0 : 0.0);
        if (right.processSample(0.0) != 0.0) std::abort();
        std::printf("%.17g\\n", y);
    }}
}}
int main() {{
    {runs}
}}
"""
    (folder / "probe.cpp").write_text(harness)
    subprocess.run(["c++", "-std=c++17", "-O2", "probe.cpp", "-o", "probe"],
                   cwd=folder, check=True, timeout=60)
    data = subprocess.check_output(["./probe"], cwd=folder, timeout=10)
    samples = np.asarray(data.splitlines(), dtype=float)
    if samples.size != SAMPLES * sum(FACTORS) or not np.isfinite(samples).all():
        raise ValueError("Invalid WDF response.")
    indices = SAMPLES * np.cumsum(FACTORS)[:-1]
    return np.split(samples, indices)


def compare(traces, vult, deck):
    hz = np.geomspace(20, 20000, 64)
    rates = [FS * k for k in FACTORS]
    mapped = [rate / np.pi * np.tan(np.pi * hz / rate) for rate in rates]
    refs = ac_responses({"probe": deck}, np.concatenate([hz, *mapped]))["probe"]
    nominal, *targets = np.split(np.asarray(refs), 1 + len(rates))
    peak = float(np.max(np.abs(traces[0] - vult)))
    passed = peak <= PEAK_LIMIT
    measurements = {}
    for samples, rate, target in zip(traces, rates, targets, strict=True):
        response = np.exp(-2j * np.pi * hz[:, None] * np.arange(len(samples)) / rate) @ samples
        for trace in (response, target, nominal):
            if not np.isfinite(trace).all() or min(np.abs(trace)) < 1e-12:
                raise ValueError("No reliable response at one or more frequencies.")
        measured = errors(response, target)
        passed = passed and within_implementation_limits(measured)
        measurements[rate] = {
            "samples": len(samples), "vs_mapped_spice": measured,
            "vs_nominal_spice": errors(response, nominal),
            "max_abs_nominal_difference": float(max(np.abs(response - nominal))),
        }
    return {"status": "passed" if passed else "failed", "peak_vs_vult_48k": peak,
            "wdf_by_rate_hz": measurements}


def verify_wdf(graph, deck, vult_source, header):
    if digest(header) != HEADER_SHA256:
        raise ValueError("Use the pinned chowdsp_wdf single header from the engine study.")
    try:
        source = wdf_source(graph)
    except Unsupported as exc:
        return None, {"status": "unsupported", "reason": str(exc)}
    namespace = wdf_namespace(graph)
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "chowdsp_wdf.h").write_bytes(header)
        try:
            traces = render(folder, source, namespace)
        except subprocess.SubprocessError as exc:
            raise ValueError(f"Could not run the WDF comparison. {exc}") from exc
    vult, _ = impulse(vult_source)
    result = compare(traces, vult, deck)
    result.update(header_sha256=HEADER_SHA256, source_sha256=digest(source.encode()),
                  processor=f"{namespace}::Circuit", mapped_limits=IMPLEMENTATION_LIMITS,
                  peak_limit=PEAK_LIMIT, vult_rate_hz=FS)
    return source, result
