"""Causal base-rate interpolation/decimation and actual Vult diagnostic."""
from hashlib import sha256
import json
import math
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np

from scripts import check_nominal_rate_fidelity as rate_study
from scripts.check_mna_native_render import series_nonimpulse_stimulus
from scripts.report_rc_fidelity import (
    IMPLEMENTATION_LIMITS, errors, render_filter, within_implementation_limits,
)
from scripts.spice_decks import ac_responses


BASE_RATE = 48000
FACTORS = (1, 2, 4, 8)
IMPULSE_SAMPLES = 8192
DELAY = 64
TAIL_LIMIT = 1e-12
BETA = 8.6
STOP_DB = 80.
IMAGE_DB = -70.
WIRE_GAIN_DB = .02
WIRE_PHASE_DEG = .1
TONE_SAMPLES = 4800
SETTLE_SAMPLES = 128
BLOCKS = (1, 7, 31, 128, 257)
STATE_SPOTS = (("rc", "C", 4, "ordinary"),
               ("moderate_rlc", "C", 8, "ordinary"),
               ("higher_q_rlc", "R", 4, "prewarp"))
ROOT = Path(__file__).resolve().parents[1]


def trace_hash(values):
    return sha256(np.asarray(values, dtype="<f8").tobytes()).hexdigest()


def taps(factor):
    if factor not in FACTORS:
        raise ValueError("Unknown preregistered factor.")
    if factor == 1:
        return np.array([1.])
    n = np.arange(-32 * factor, 32 * factor + 1)
    window = np.kaiser(len(n), BETA)
    h = np.sinc(n / factor) * window / factor
    return h / np.sum(h)


def partition(length):
    if length < 1:
        raise ValueError("Positive block population required.")
    result = []
    while length:
        n = min(BLOCKS[len(result) % len(BLOCKS)], length)
        result.append(n)
        length -= n
    return result


def checked_blocks(length, blocks):
    sizes = [length] if blocks is None else list(blocks)
    if not sizes or any(type(n) is not int or n <= 0 for n in sizes) or sum(sizes) != length:
        raise ValueError("Blocks must cover the exact positive input.")
    return sizes


def fir_chunk(values, kernel, history):
    values = np.asarray(values, dtype=float)
    if values.ndim != 1 or not len(values) or not np.isfinite(values).all():
        raise ValueError("Finite nonempty FIR input required.")
    if not np.isfinite(kernel).all() or len(history) != len(kernel) - 1:
        raise ValueError("Invalid FIR state.")
    joined = np.r_[history, values]
    out = np.convolve(joined, kernel, mode="valid")
    state = joined[-(len(kernel) - 1):] if len(kernel) > 1 else np.empty(0)
    return out, state


def interpolate(values, factor, blocks=None):
    values = np.asarray(values, dtype=float)
    kernel = taps(factor) * factor
    history = np.zeros(len(kernel) - 1)
    sizes = checked_blocks(len(values), blocks)
    rows = []
    offset = 0
    for n in sizes:
        zeroed = np.zeros(n * factor)
        zeroed[::factor] = values[offset:offset + n]
        part, history = fir_chunk(zeroed, kernel, history)
        rows.append(part)
        offset += n
    return np.concatenate(rows)


def decimate(values, factor, blocks=None):
    values = np.asarray(values, dtype=float)
    kernel = taps(factor)
    if len(values) % factor:
        raise ValueError("High stream must contain complete base-rate blocks.")
    sizes = checked_blocks(len(values) // factor, blocks)
    history = np.zeros(len(kernel) - 1)
    offset = 0
    rows = []
    for n in sizes:
        high_size = n * factor
        part, history = fir_chunk(values[offset:offset + high_size], kernel, history)
        rows.append(part[::factor])
        offset += high_size
    return np.concatenate(rows)


def dtft(values, frequencies, rate):
    frequencies = np.asarray(frequencies, dtype=float)
    basis = np.exp(-2j * np.pi * frequencies[:, None] * np.arange(len(values)) / rate)
    return basis @ values


def alignment(frequencies, factor):
    return np.exp(2j * np.pi * np.asarray(frequencies) * (DELAY if factor > 1 else 0) / BASE_RATE)


def band_amplitude(values, frequency, rate):
    n = np.arange(len(values))
    return float(abs(2. / len(values) * (values @ np.exp(-2j * np.pi * frequency * n / rate))))


def db(value):
    return float(20. * math.log10(max(float(value), np.finfo(float).tiny)))


def tone_image_rows(factor, *, interpolator=interpolate):
    rate = BASE_RATE * factor
    n = np.arange(TONE_SAMPLES + SETTLE_SAMPLES)
    rows = []
    for f in (1000, 10000, 20000):
        data = np.cos(2 * np.pi * f * n / BASE_RATE)
        high = interpolator(data, factor)[-TONE_SAMPLES * factor:]
        fundamental = band_amplitude(high, f, rate)
        for k in range(1, factor + 1):
            for image in (k * BASE_RATE - f, k * BASE_RATE + f):
                if 28000 <= image < rate / 2:
                    attenuation = db(band_amplitude(high, image, rate) / fundamental)
                    rows.append({"input_hz": f, "image_hz": image, "relative_db": attenuation,
                                 "passed": attenuation <= IMAGE_DB})
    return rows


def tone_alias_rows(factor, *, decimator=decimate):
    rate = BASE_RATE * factor
    n = np.arange((TONE_SAMPLES + SETTLE_SAMPLES) * factor)
    rows = []
    for frequency in (28000, 35000, 47000, 76000, 95000):
        if frequency >= rate / 2:
            continue
        high = np.cos(2 * np.pi * frequency * n / rate)
        base = decimator(high, factor)[-TONE_SAMPLES:]
        alias = abs((frequency + BASE_RATE / 2) % BASE_RATE - BASE_RATE / 2)
        attenuation = db(band_amplitude(base, alias, BASE_RATE))
        rows.append({"internal_hz": frequency, "folded_hz": alias,
                     "relative_db": attenuation, "passed": attenuation <= IMAGE_DB})
    return rows


def resampler_witness(factor, *, interpolator=interpolate, decimator=decimate):
    kernel = taps(factor)
    rate = BASE_RATE * factor
    impulse = np.zeros(IMPULSE_SAMPLES)
    impulse[0] = 1.
    wire = decimator(interpolator(impulse, factor), factor)
    band = np.linspace(20., 20000., 1025)
    aligned = dtft(wire, band, BASE_RATE) * alignment(band, factor)
    wire_error = errors(aligned, np.ones(len(band), dtype=complex))
    stop = np.linspace(28000., rate / 2., 1025)
    stop_rejection = -db(np.max(abs(dtft(kernel, stop, rate))))
    images = tone_image_rows(factor, interpolator=interpolator)
    aliases = tone_alias_rows(factor, decimator=decimator)
    peak_index = int(np.argmax(abs(wire)))
    symmetric = np.array_equal(kernel, kernel[::-1])
    dc = float(kernel.sum())
    good = (symmetric and np.isfinite(kernel).all() and abs(dc - 1.) <= 1e-14
            and peak_index == DELAY and wire_error["max_gain_db"] <= WIRE_GAIN_DB
            and wire_error["max_phase_deg"] <= WIRE_PHASE_DEG and stop_rejection >= STOP_DB
            and all(row["passed"] for row in (*images, *aliases)))
    return {"factor": factor, "status": "measured" if good else "incomplete",
            "tap_count": len(kernel), "taps_sha256": trace_hash(kernel), "dc": dc,
            "symmetric": bool(symmetric), "wire_peak_index": peak_index,
            "wire_trace_sha256": trace_hash(wire), "wire_error": wire_error,
            "one_filter_stop_rejection_db": stop_rejection, "images": images, "aliases": aliases,
            "direct_fir_multiplies_per_base_sample_upper": int(2 * len(kernel) * factor)}


def multirate_theory(case, output, frequencies, factor, mode):
    """Independent image sum for the complete linear multirate transfer."""
    rate = BASE_RATE * factor
    kernel = taps(factor)
    response = np.zeros(len(frequencies), dtype=complex)
    for k in range(factor):
        image = frequencies + k * BASE_RATE
        fir_response = dtft(kernel, image, rate)
        h = rate_study.discrete(case, output, image, rate, mode)
        response += fir_response ** 2 * h
    return response


def nominal_reference(case):
    frequencies = rate_study.frequency_grid(case)
    probes = ("in", "out") if case.inductance is None else ("in", "a", "out")
    raw = ac_responses({case.name: rate_study.deck(case)}, frequencies, probes=probes)[case.name]
    nominal = rate_study.drop_probes(case, raw)
    analytic = rate_study.analog(case, frequencies)
    ratios = {name: rate_study.comparison_ratio(nominal[name], analytic[name])
              for name in case.outputs}
    return frequencies, nominal, ratios


def compiled_attempt(case, output, factor, mode, frequencies, reference, ratio):
    if ratio > 1.:
        raise ValueError("Incomplete nominal reference.")
    source = rate_study.diagnostic_source(case, output, BASE_RATE * factor, mode)
    impulse = np.zeros(IMPULSE_SAMPLES)
    impulse[0] = 1.
    high_in = interpolate(impulse, factor)
    high_out, compiler_hash = render_filter(source, high_in)
    trace = decimate(high_out, factor)
    measured = dtft(trace, frequencies, BASE_RATE)
    theory = multirate_theory(case, output, frequencies, factor, mode)
    implementation = errors(measured, theory)
    aligned = measured * alignment(frequencies, factor)
    raw_metrics = rate_study.nominal_metrics(frequencies, measured, reference)
    metrics = rate_study.nominal_metrics(frequencies, aligned, reference)
    tail = float(np.max(abs(trace[-256:])))
    good = tail <= TAIL_LIMIT and within_implementation_limits(implementation)
    meets = (good and metrics["max_gain_db"] <= rate_study.BAND_LIMIT[0]
             and metrics["max_phase_deg"] <= rate_study.BAND_LIMIT[1])
    return {"status": "measured" if good else "incomplete",
            "source_sha256": sha256(source.encode()).hexdigest(), "compiler_sha256": compiler_hash,
            "base_input_sha256": trace_hash(impulse), "internal_input_sha256": trace_hash(high_in),
            "internal_output_sha256": trace_hash(high_out), "raw_output_sha256": trace_hash(trace),
            "taps_sha256": trace_hash(taps(factor)), "extra_delay_samples": DELAY if factor > 1 else 0,
            "nominal_reference_ratio": ratio, "tail_peak": tail,
            "implementation_errors": implementation, "raw_nominal_metrics": raw_metrics,
            "aligned_nominal_metrics": metrics, "meets_diagnostic_target": bool(meets)}


BLOCK_HARNESS = r"""
const {code, wholeInput, blockedInput, sizes} = JSON.parse(require('node:fs').readFileSync(0,'utf8'));
function create(){
  const engine={abs:Math.abs,exp:Math.exp};
  new Function(code).call(engine);
  if(typeof engine.Circuit_filter_sample_init!=='function')throw Error('Missing explicit state initializer');
  const state=engine.Circuit_filter_sample_init();
  return x=>engine.Circuit_filter_sample(state,x,1);
}
function run(input,parts,resetEach=false){
  let filter=create(),offset=0;const output=[];
  for(const n of parts){
    if(resetEach)filter=create();
    for(let i=0;i<n;i++)output.push(filter(input[offset+i]));
    offset+=n;
  }
  if(offset!==input.length||!output.every(Number.isFinite))throw Error('Invalid kernel trace');
  return output;
}
const whole=run(wholeInput,[wholeInput.length]);
const same=run(wholeInput,sizes);
const blocked=run(blockedInput,sizes);
const reset=run(wholeInput,[wholeInput.length]);
const negative=run(wholeInput,sizes,true);
console.log(JSON.stringify({whole,blocked,negative,
  same:whole.every((v,i)=>v===same[i]),reset:whole.every((v,i)=>v===reset[i])}));
"""


def compiled_blocks(source, whole_input, blocked_input, sizes):
    compiler = ROOT / "node_modules/.bin/vultc"
    if not compiler.is_file():
        raise ValueError("Pinned compiler unavailable.")
    checked_blocks(len(whole_input), sizes)
    with TemporaryDirectory(prefix="c2d-rate-blocks-") as tmp:
        path = Path(tmp) / "Circuit.vult"
        path.write_text(source)
        code = subprocess.check_output([compiler, "-jscode", path], timeout=30).decode()
    request = {"code": code, "wholeInput": whole_input.tolist(),
               "blockedInput": blocked_input.tolist(), "sizes": sizes}
    raw = json.loads(subprocess.check_output(["node", "-e", BLOCK_HARNESS],
                                              input=json.dumps(request).encode(), timeout=30))
    for name in ("whole", "blocked", "negative"):
        raw[name] = np.asarray(raw[name], dtype=float)
        if raw[name].shape != whole_input.shape or not np.isfinite(raw[name]).all():
            raise ValueError("Invalid compiled block trace.")
    raw["compiler_sha256"] = sha256(code.encode()).hexdigest()
    return raw


def state_witness(case, output, factor, mode):
    stimulus = series_nonimpulse_stimulus()
    blocks = partition(len(stimulus))
    whole_in = interpolate(stimulus, factor)
    blocked_in = interpolate(stimulus, factor, blocks)
    source = rate_study.diagnostic_source(case, output, BASE_RATE * factor, mode)
    traces = compiled_blocks(source, whole_in, blocked_in, [n * factor for n in blocks])
    whole = decimate(traces["whole"], factor)
    blocked = decimate(traces["blocked"], factor, blocks)
    negative = decimate(traces["negative"], factor, blocks)
    same_decimator = decimate(traces["whole"], factor, blocks)
    peak = lambda a, b: float(np.max(abs(a - b)))
    up_error = peak(whole_in, blocked_in)
    down_error = peak(whole, same_decimator)
    host_error = peak(whole, blocked)
    negative_error = peak(whole, negative)
    negative_internal = peak(traces["whole"], traces["negative"])
    good = (max(up_error, down_error, host_error) <= 1e-12 and traces["same"]
            and traces["reset"] and negative_internal > 1e-6 and negative_error > 1e-6)
    return {"status": "measured" if good else "incomplete", "block_count": len(blocks),
            "source_sha256": sha256(source.encode()).hexdigest(),
            "compiler_sha256": traces["compiler_sha256"], "stimulus_sha256": trace_hash(stimulus),
            "whole_trace_sha256": trace_hash(whole), "blocked_trace_sha256": trace_hash(blocked),
            "interpolator_peak_difference": up_error, "decimator_peak_difference": down_error,
            "host_peak_difference": host_error, "kernel_same_partition": traces["same"],
            "kernel_reset_deterministic": traces["reset"], "negative_kernel_difference": negative_internal,
            "negative_host_difference": negative_error}


def run():
    nominal = {case.family: case for case in rate_study.population() if case.draw == 0}
    resampler = []
    for factor in FACTORS[1:]:
        try:
            resampler.append(resampler_witness(factor))
        except (ValueError, FloatingPointError) as exc:
            resampler.append({"factor": factor, "status": "blocked", "reason": str(exc)})
    rows = []
    for case in nominal.values():
        try:
            frequencies, references, ratios = nominal_reference(case)
        except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
            frequencies = references = ratios = None
            blocked_reason = str(exc)
        for output in case.outputs:
            for factor in FACTORS:
                for mode in rate_study.MODES:
                    row = {"family": case.family, "output": output, "factor": factor, "mode": mode}
                    if references is None:
                        row.update(status="blocked", reason=blocked_reason)
                    else:
                        try:
                            row.update(compiled_attempt(case, output, factor, mode, frequencies,
                                                        references[output], ratios[output]))
                        except (ValueError, OSError, RuntimeError, subprocess.SubprocessError,
                                FloatingPointError) as exc:
                            row.update(status="blocked", reason=str(exc))
                    rows.append(row)
    state = []
    for name, output, factor, mode in STATE_SPOTS:
        row = {"family": name, "output": output, "factor": factor, "mode": mode}
        try:
            row.update(state_witness(nominal[name], output, factor, mode))
        except (ValueError, OSError, RuntimeError, subprocess.SubprocessError) as exc:
            row.update(status="blocked", reason=str(exc))
        state.append(row)
    complete = all(row["status"] == "measured" for row in (*rows, *resampler, *state))
    return {"scope": "offline causal base-rate FIR and compiled JS host diagnostic; no product change",
            "status": "measured" if complete else "incomplete", "base_rate": BASE_RATE,
            "population": len(rows), "impulse_samples": IMPULSE_SAMPLES, "tail_limit": TAIL_LIMIT,
            "extra_delay_base_samples": DELAY, "factors": list(FACTORS),
            "kernel_limits": IMPLEMENTATION_LIMITS, "wire_limits": {"gain_db": WIRE_GAIN_DB,
                                                                   "phase_deg": WIRE_PHASE_DEG},
            "stop_target_db": STOP_DB, "image_alias_target_db": IMAGE_DB,
            "resamplers": resampler, "cases": rows, "state_witnesses": state}


def main():
    result = run()
    print(json.dumps(result, indent=2, allow_nan=False))
    raise SystemExit(0 if result["status"] == "measured" else 1)


if __name__ == "__main__":
    main()
