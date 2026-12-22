"""Build and measure the exact optional WDF header before publishing a bundle."""

from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from circuit2dsp.wdf import (LATENCY, OVERSAMPLE, NeedsMatrix, Unsupported, reduce_graph,
                             rigid_source, wdf_namespace, wdf_source)
from scripts.report_rc_fidelity import (FS, IMPLEMENTATION_LIMITS, SAMPLES,
                                        digest, errors, impulse, within_implementation_limits)
from scripts.spice_decks import ac_responses

HEADER_SHA256 = "f4ed8c854314cc6943cc9c92295ab8f5117e6c7e94b3e250f3d2cf3d3967d4e6"
PEAK_LIMIT = 1e-9
FACTORS = (1, 2, 4, OVERSAMPLE)


def chow_source(tree):
    """Generate a local comparison only. These ports retain references to their children."""
    classes = {"r": "ResistorT", "l": "InductorT", "c": "CapacitorT"}
    ports = []
    for i, (kind, value) in enumerate(tree.ports):
        rate = "" if kind == "r" else ", SampleRate"
        ports.append(f"{classes[kind]}<double> p{i}{{{value!r}{rate}}};")
    for k, (kind, i, j) in enumerate(tree.joins, start=len(tree.ports)):
        args = f"double, decltype(p{i}), decltype(p{j})"
        if kind == "series":
            ports.append(f"WDFSeriesT<{args}> s{k}{{p{i}, p{j}}};")
            ports.append(f"PolarityInverterT<double, decltype(s{k})> p{k}{{s{k}}};")
        else:
            ports.append(f"WDFParallelT<{args}> p{k}{{p{i}, p{j}}};")
    setup = "\n    ".join(ports)
    reset = " ".join(f"p{i}.reset();" for i, (kind, _) in enumerate(tree.ports) if kind != "r")
    root = f"p{tree.root}"
    return f"""#include <cmath>
#include "chowdsp_wdf.h"
namespace reference {{
using namespace chowdsp::wdft;
template <int SampleRate>
struct Circuit {{
    {setup}
    IdealVoltageSourceT<double, decltype({root})> source{{{root}}};
    void reset() {{ {reset} }}
    double processSample(double x) {{
        source.setVoltage(x);
        source.incident({root}.reflected());
        {root}.incident(source.reflected());
        return voltage<double>(p{tree.probe});
    }}
}};
}}
"""


def render(folder, source, namespace, *, host=False):
    (folder / "CircuitWdf.h").write_text(source)
    runs = "\n    ".join(f"run<{namespace}::Circuit<{FS * k}>>({SAMPLES * k});"
                        for k in FACTORS)
    if host:
        runs += f"\n    run<{namespace}::Oversampled48>({SAMPLES + LATENCY});"
    harness = f"""#include <cstdio>
#include <cstdlib>
#include "CircuitWdf.h"
template <typename Filter>
void run(int count) {{
    Filter left, right;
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
    try:
        subprocess.run(["c++", "-std=c++17", "-O2", "probe.cpp", "-o", "probe"],
                       cwd=folder, check=True, timeout=60)
    except FileNotFoundError as exc:
        raise ValueError("WDF verification requires a C++17 compiler named c++ on PATH. "
                         "Install one and retry, or rerun without WDF for Vult only.") from exc
    data = subprocess.check_output(["./probe"], cwd=folder, timeout=10)
    samples = np.asarray(data.splitlines(), dtype=float)
    lengths = [SAMPLES * k for k in FACTORS]
    if host:
        lengths.append(SAMPLES + LATENCY)
    if samples.size != sum(lengths) or not np.isfinite(samples).all():
        raise ValueError("Invalid WDF response.")
    indices = np.cumsum(lengths)[:-1]
    return np.split(samples, indices)


def spectrum(samples, hz, rate, delay=0):
    # One frequency at a time bounds memory for the long 384 kHz impulse.
    time = (np.arange(len(samples)) - delay) / rate
    return np.array([np.sum(samples * np.exp(-2j * np.pi * f * time)) for f in hz])


def compare(traces, vult, deck, host=None):
    hz = np.geomspace(20, 20000, 64)
    rates = [FS * k for k in FACTORS]
    mapped = [rate / np.pi * np.tan(np.pi * hz / rate) for rate in rates]
    refs = ac_responses({"probe": deck}, np.concatenate([hz, *mapped]))["probe"]
    nominal, *targets = np.split(np.asarray(refs), 1 + len(rates))
    peak = float(np.max(np.abs(traces[0] - vult)))
    passed = peak <= PEAK_LIMIT
    measurements = {}
    for samples, rate, target in zip(traces, rates, targets, strict=True):
        response = spectrum(samples, hz, rate)
        for trace in (response, target, nominal):
            if not np.isfinite(trace).all() or min(np.abs(trace)) < 1e-12:
                raise ValueError("No reliable response at one or more frequencies.")
        if rate == FS:
            native = response
        measured = errors(response, target)
        passed = passed and within_implementation_limits(measured)
        measurements[rate] = {
            "samples": len(samples), "vs_mapped_spice": measured,
            "vs_nominal_spice": errors(response, nominal),
            "max_abs_nominal_difference": float(max(np.abs(response - nominal))),
        }
    result = {"peak_vs_vult_48k": peak, "wdf_by_rate_hz": measurements}
    if host is not None:
        response = spectrum(host, hz, FS, LATENCY)
        if not np.isfinite(response).all() or min(np.abs(response)) < 1e-12:
            raise ValueError("Invalid oversampled WDF response.")
        measured = errors(response, targets[-1])
        passed = passed and within_implementation_limits(measured)
        # Preserve the measured OUT responses for offline inspection. Keep phase
        # errors wrapped relative to ngspice, including near the ±180° boundary.
        result["sweep"] = {
            "hz": hz.tolist(),
            "ngspice_db": (20 * np.log10(np.abs(nominal))).tolist(),
            "native_db": (20 * np.log10(np.abs(native))).tolist(),
            "oversampled_db": (20 * np.log10(np.abs(response))).tolist(),
            "native_phase_error": np.angle(native / nominal, deg=True).tolist(),
            "oversampled_phase_error": np.angle(response / nominal, deg=True).tolist(),
        }
        result["oversampled_48k"] = {
            "factor": OVERSAMPLE, "latency_frames": LATENCY, "samples": len(host),
            "vs_mapped_spice": measured, "vs_nominal_spice": errors(response, nominal),
            "max_abs_nominal_difference": float(max(np.abs(response - nominal))),
        }
    result["status"] = "passed" if passed else "failed"
    return result


def verify_wdf(graph, deck, vult_source, header):
    if header is not None and digest(header) != HEADER_SHA256:
        raise ValueError("Use the pinned chowdsp_wdf single header from the engine study.")
    namespace = wdf_namespace(graph)
    try:
        tree = reduce_graph(graph)
    except NeedsMatrix:
        if header is not None:
            return None, {"status": "unsupported", "reason": "The chowdsp_wdf check requires a tree."}
        tree = None
    except Unsupported as exc:
        return None, {"status": "unsupported", "reason": str(exc)}

    if tree is not None:
        source = wdf_source(tree, namespace)
    else:
        try:
            source = rigid_source(graph, namespace, [FS * k for k in FACTORS])
        except (Unsupported, np.linalg.LinAlgError) as exc:
            return None, {"status": "unsupported", "reason": str(exc)}
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        try:
            *traces, host = render(folder, source, namespace, host=True)
            if header is not None:
                (folder / "chowdsp_wdf.h").write_bytes(header)
                reference = render(folder, chow_source(tree), "reference")
        except subprocess.SubprocessError as exc:
            raise ValueError(f"Could not run the WDF comparison. {exc}") from exc
    vult, _ = impulse(vult_source)
    result = compare(traces, vult, deck, host)
    result["oversampled_48k"]["processor"] = f"{namespace}::Oversampled48"
    if header is not None:
        peak = max(float(np.max(np.abs(a - b))) for a, b in zip(traces, reference, strict=True))
        result["chowdsp_wdf"] = {"header_sha256": HEADER_SHA256, "peak_difference": peak}
        if peak > PEAK_LIMIT:
            result["status"] = "failed"
    result.update(topology="series_parallel" if tree else "linear_multiport",
                  source_sha256=digest(source.encode()),
                  processor=f"{namespace}::Circuit", mapped_limits=IMPLEMENTATION_LIMITS,
                  peak_limit=PEAK_LIMIT, vult_rate_hz=FS)
    return source, result
