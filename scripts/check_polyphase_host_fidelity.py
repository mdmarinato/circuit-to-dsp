"""Optimize FIR phases while retaining the measured direct-host oracle."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import statistics
import subprocess
import time

import numpy as np

from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct


FACTORS = (2, 4, 8)
TRACE_LIMIT = 1e-12
PRIOR_SHA = "5f5a4acb2839df8b147efef320fefc3731c581bc473f9614a6bea2a86c79288b"
IDENTITIES = ("source_sha256", "compiler_sha256", "base_input_sha256",
              "internal_input_sha256", "internal_output_sha256", "raw_output_sha256",
              "taps_sha256", "extra_delay_samples", "meets_diagnostic_target", "status")


def finite_vector(values):
    values = np.asarray(values, dtype=float)
    if values.ndim != 1 or not len(values) or not np.isfinite(values).all():
        raise ValueError("Finite nonempty one-dimensional stream required.")
    return values


def phase_taps(factor, *, interpolate):
    if factor not in FACTORS:
        raise ValueError("Unknown preregistered polyphase factor.")
    kernel = direct.taps(factor)
    if interpolate:
        kernel = kernel * factor
    return tuple(kernel[p::factor] for p in range(factor))


def interpolate(values, factor, blocks=None):
    values = finite_vector(values)
    if factor == 1:
        direct.checked_blocks(len(values), blocks)
        return values.copy()
    phases = phase_taps(factor, interpolate=True)
    history = np.zeros(64)
    sizes = direct.checked_blocks(len(values), blocks)
    result = []
    offset = 0
    for count in sizes:
        joined = np.r_[history, values[offset:offset + count]]
        high = np.empty(count * factor)
        for p, phase in enumerate(phases):
            # Only the actual phase products, oldest unnecessary history
            # omitted for the shorter phases.
            high[p::factor] = np.convolve(joined[-(count + len(phase) - 1):],
                                          phase, mode="valid")
        result.append(high)
        history = joined[-64:]
        offset += count
    return np.concatenate(result)


def decimate(values, factor, blocks=None):
    values = finite_vector(values)
    if factor == 1:
        direct.checked_blocks(len(values), blocks)
        return values.copy()
    phases = phase_taps(factor, interpolate=False)
    if len(values) % factor:
        raise ValueError("Incomplete high-rate frames.")
    sizes = direct.checked_blocks(len(values) // factor, blocks)
    history = np.zeros(64 * factor)
    result = []
    offset = 0
    for count in sizes:
        length = count * factor
        joined = np.r_[history, values[offset:offset + length]]
        base = np.zeros(count)
        for r, phase in enumerate(phases):
            # Tap j=qL+r reads input frame m-q (r=0) or phase L-r
            # of frame m-q-1 (r>0). No future input or wasted phase.
            subseq = joined[(factor - r) % factor::factor]
            if r:
                subseq = subseq[:-1]
            base += np.convolve(subseq, phase, mode="valid")
        result.append(base)
        history = joined[-64 * factor:]
        offset += length
    return np.concatenate(result)


def peak(a, b):
    if np.shape(a) != np.shape(b) or not np.isfinite(a).all() or not np.isfinite(b).all():
        raise ValueError("Invalid raw comparison traces.")
    return float(np.max(abs(a - b)))


def prior_map(path):
    if path is None:
        return None
    raw = Path(path).read_bytes()
    if sha256(raw).hexdigest() != PRIOR_SHA:
        raise ValueError("The prior report is not the exact checkpoint 102 evidence.")
    data = json.loads(raw)
    expected = {(family, output, factor, mode)
                for c in rates.population() if c.draw == 0
                for family, output in [(c.family, name) for name in c.outputs]
                for factor in direct.FACTORS for mode in rates.MODES}
    rows = {(r["family"], r["output"], r["factor"], r["mode"]): r for r in data["cases"]}
    if data["status"] != "measured" or len(data["cases"]) != 64 or set(rows) != expected:
        raise ValueError("Incomplete prior host population.")
    return rows


def attempt(case, output, factor, mode, f, reference, ratio, prior):
    if ratio > 1.:
        raise ValueError("Incomplete nominal reference.")
    impulse = np.zeros(direct.IMPULSE_SAMPLES)
    impulse[0] = 1.
    original_in = direct.interpolate(impulse, factor)
    poly_in = interpolate(impulse, factor)
    source = rates.diagnostic_source(case, output, direct.BASE_RATE * factor, mode)
    original_high, original_compiler = rates.render_filter(source, original_in)
    poly_high, poly_compiler = rates.render_filter(source, poly_in)
    original = direct.decimate(original_high, factor)
    poly = decimate(poly_high, factor)
    raw = direct.dtft(original, f, direct.BASE_RATE)
    optimized = direct.dtft(poly, f, direct.BASE_RATE)
    theory = direct.multirate_theory(case, output, f, factor, mode)
    original_errors = direct.errors(raw, theory)
    optimized_errors = direct.errors(optimized, theory)
    same_response = direct.errors(optimized, raw)
    nominal_original = rates.nominal_metrics(f, raw * direct.alignment(f, factor), reference)
    nominal_poly = rates.nominal_metrics(f, optimized * direct.alignment(f, factor), reference)
    tail_original = float(np.max(abs(original[-256:])))
    tail_poly = float(np.max(abs(poly[-256:])))
    def meets(measured, metrics):
        return bool(measured and metrics["max_gain_db"] <= rates.BAND_LIMIT[0]
                    and metrics["max_phase_deg"] <= rates.BAND_LIMIT[1])
    original_ok = (tail_original <= direct.TAIL_LIMIT and
                   rates.within_implementation_limits(original_errors))
    poly_ok = (tail_poly <= direct.TAIL_LIMIT and
               rates.within_implementation_limits(optimized_errors))
    original_meets, poly_meets = meets(original_ok, nominal_original), meets(poly_ok, nominal_poly)
    original_identity = {"source_sha256": sha256(source.encode()).hexdigest(),
                         "compiler_sha256": original_compiler,
                         "base_input_sha256": direct.trace_hash(impulse),
                         "internal_input_sha256": direct.trace_hash(original_in),
                         "internal_output_sha256": direct.trace_hash(original_high),
                         "raw_output_sha256": direct.trace_hash(original),
                         "taps_sha256": direct.trace_hash(direct.taps(factor)),
                         "extra_delay_samples": direct.DELAY,
                         "meets_diagnostic_target": original_meets,
                         "status": "measured" if original_ok else "incomplete"}
    prior_matches = (None if prior is None else all(original_identity[k] == prior[k] for k in IDENTITIES))
    errors_time = {"interpolation_peak": peak(original_in, poly_in),
                   "compiled_peak": peak(original_high, poly_high),
                   "base_output_peak": peak(original, poly)}
    good = (original_ok and poly_ok and original_compiler == poly_compiler
            and original_meets == poly_meets and prior_matches is not False
            and max(errors_time.values()) <= TRACE_LIMIT
            and rates.within_implementation_limits(same_response))
    return {"status": "measured" if good else "incomplete", "prior_matches": prior_matches,
            "original_identity": original_identity,
            "poly_identity": {"source_sha256": original_identity["source_sha256"],
                              "compiler_sha256": poly_compiler,
                              "internal_input_sha256": direct.trace_hash(poly_in),
                              "internal_output_sha256": direct.trace_hash(poly_high),
                              "raw_output_sha256": direct.trace_hash(poly),
                              "meets_diagnostic_target": poly_meets},
            "peak_differences": errors_time, "raw_frequency_difference": same_response,
            "poly_implementation_errors": optimized_errors, "original_implementation_errors": original_errors,
            "poly_nominal_metrics": nominal_poly, "original_nominal_metrics": nominal_original,
            "poly_tail_peak": tail_poly, "original_tail_peak": tail_original}


def state_witness(case, output, factor, mode):
    stimulus = direct.series_nonimpulse_stimulus()
    blocks = direct.partition(len(stimulus))
    original_in = direct.interpolate(stimulus, factor)
    poly_whole = interpolate(stimulus, factor)
    poly_block = interpolate(stimulus, factor, blocks)
    source = rates.diagnostic_source(case, output, direct.BASE_RATE * factor, mode)
    traces = direct.compiled_blocks(source, original_in, poly_block, [n * factor for n in blocks])
    poly_whole_high, identity = rates.render_filter(source, poly_whole)
    original = direct.decimate(traces["whole"], factor)
    whole = decimate(poly_whole_high, factor)
    block = decimate(traces["blocked"], factor, blocks)
    negative = decimate(traces["negative"], factor, blocks)
    metrics = {"interpolator_direct_vs_poly": peak(original_in, poly_whole),
               "interpolator_whole_vs_blocks": peak(poly_whole, poly_block),
               "host_direct_vs_poly": peak(original, whole),
               "host_poly_whole_vs_blocks": peak(whole, block)}
    negative_error = peak(original, negative)
    good = (max(metrics.values()) <= TRACE_LIMIT and traces["same"] and traces["reset"]
            and traces["compiler_sha256"] == identity and negative_error > 1e-6)
    return {"status": "measured" if good else "incomplete", "block_count": len(blocks),
            "source_sha256": sha256(source.encode()).hexdigest(), "compiler_sha256": identity,
            "original_sha256": direct.trace_hash(original), "poly_whole_sha256": direct.trace_hash(whole),
            "poly_blocked_sha256": direct.trace_hash(block), "peak_differences": metrics,
            "kernel_same_partition": traces["same"], "fresh_reset": traces["reset"],
            "negative_reset_difference": negative_error}


def prefix_witness(factor):
    stimulus = direct.series_nonimpulse_stimulus()
    split = 1234
    changed = stimulus.copy()
    changed[split:] = 0. + .5
    prefix_inputs = peak(interpolate(stimulus, factor)[:split * factor],
                         interpolate(changed, factor)[:split * factor])
    a = interpolate(stimulus, factor)
    b = a.copy()
    b[split * factor:] = -.5
    prefix_outputs = peak(decimate(a, factor)[:split], decimate(b, factor)[:split])
    return {"status": "measured" if max(prefix_inputs, prefix_outputs) <= TRACE_LIMIT else "incomplete",
            "factor": factor, "base_prefix": split, "interpolation_peak": prefix_inputs,
            "decimation_peak": prefix_outputs}


def benchmark():
    # Timing is deliberately separate and non-gating.
    base = np.tile(direct.series_nonimpulse_stimulus(), 8)
    rows = []
    for factor in FACTORS:
        high = direct.interpolate(base, factor)
        row = {"factor": factor, "base_samples": len(base)}
        for name, original, optimized, values in (("up", direct.interpolate, interpolate, base),
                                                    ("down", direct.decimate, decimate, high)):
            measurements = {}
            outputs = []
            for label, func in (("direct", original), ("poly", optimized)):
                func(values, factor)  # warm-up
                samples = []
                for _ in range(7):
                    begin = time.perf_counter()
                    output = func(values, factor)
                    samples.append((time.perf_counter() - begin) * 1000.)
                measurements[label + "_median_ms"] = statistics.median(samples)
                outputs.append(output)
            measurements["peak_difference"] = peak(*outputs)
            row[name] = measurements
        rows.append(row)
    return {"scope": "local non-gating wall timing of FIR only, not native DAW CPU", "rows": rows}


def run(prior=None):
    nominal = {case.family: case for case in rates.population() if case.draw == 0}
    rows = []
    for case in nominal.values():
        try:
            frequencies, ref, ratios = direct.nominal_reference(case)
        except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
            ref = None
            blocked_reason = str(exc)
        for output in case.outputs:
            for factor in FACTORS:
                for mode in rates.MODES:
                    row = {"family": case.family, "output": output, "factor": factor, "mode": mode}
                    if ref is None:
                        row.update(status="blocked", reason=blocked_reason)
                    else:
                        try:
                            previous = None if prior is None else prior[case.family, output, factor, mode]
                            row.update(attempt(case, output, factor, mode, frequencies,
                                               ref[output], ratios[output], previous))
                        except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
                            row.update(status="blocked", reason=str(exc))
                    rows.append(row)
    witnesses = []
    for factor in FACTORS:
        try:
            row = direct.resampler_witness(factor, interpolator=interpolate, decimator=decimate)
            row["polyphase_fir_multiplies_per_base_sample_upper"] = 2 * len(direct.taps(factor))
            witnesses.append(row)
        except (ValueError, FloatingPointError) as exc:
            witnesses.append({"factor": factor, "status": "blocked", "reason": str(exc)})
    state = []
    for name, output, factor, mode in direct.STATE_SPOTS:
        row = {"family": name, "output": output, "factor": factor, "mode": mode}
        try:
            row.update(state_witness(nominal[name], output, factor, mode))
        except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
            row.update(status="blocked", reason=str(exc))
        state.append(row)
    prefixes = [prefix_witness(factor) for factor in FACTORS]
    complete = all(row["status"] == "measured" for row in (*rows, *witnesses, *state, *prefixes))
    return {"scope": "offline streaming polyphase FIR vs direct causal host; no product change",
            "status": "measured" if complete else "incomplete", "population": len(rows),
            "prior_report_sha256": PRIOR_SHA if prior is not None else None,
            "trace_peak_limit": TRACE_LIMIT, "cases": rows, "resamplers": witnesses,
            "state_witnesses": state, "prefix_witnesses": prefixes}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prior", help="exact checkpoint 102 raw report")
    parser.add_argument("--benchmark", action="store_true", help="non-gating wall timing only")
    args = parser.parse_args()
    if args.benchmark:
        print(json.dumps(benchmark(), indent=2, allow_nan=False))
        return
    result = run(prior_map(args.prior))
    print(json.dumps(result, indent=2, allow_nan=False))
    raise SystemExit(0 if result["status"] == "measured" else 1)


if __name__ == "__main__":
    main()
