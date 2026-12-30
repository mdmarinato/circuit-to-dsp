"""External reconstruction of two native observation words; no scalar gate change."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from circuit2vult.vultgen.linear_kernel import reduce_independent_storage
from circuit2vult.vultgen.linear_two_word import two_word_source
from scripts import check_mna_active_conservation as active
from scripts import check_mna_active_nonimpulse as nonimpulse
from scripts import check_mna_reduction as audit
from scripts.check_mna_native_render import series_nonimpulse_stimulus
from scripts.mna_waveform_receipt import peak_witness, waveform_sha

# Frozen prior scalar waveform/tail outcomes for impulse and nonimpulse.
TARGETS = (
    ("finite_follower", "raw", "node", False, False),
    ("finite_inverting", "raw", "node", False, False),
    ("finite_inverting", "Eraw", "voltage_branch", False, True),
    ("finite_inverting_holdout", "raw", "node", False, False),
    ("finite_inverting_holdout", "Eraw", "voltage_branch", False, True),
    ("finite_follower_holdout", "raw", "node", True, True),
    ("finite_follower_holdout", "Eraw", "voltage_branch", True, True),
)
RETURN = "  return a5_r_s + a5_r_e;\n"
HEADER = "// Experimental ordered two-word MNA state and observation, scalar output, 48000 Hz."
TRACE_WORDS=("js","scalar","high","low","reference")
TRACE_FORMAT="target order, impulse then nonimpulse, js/scalar/high/low/reference, float64 little-endian, 8192/4096 samples"


def inputs():
    impulse = np.zeros(audit.SAMPLES)
    impulse[0] = 1.
    nonimpulse_input=series_nonimpulse_stimulus()
    if len(impulse)!=8192 or len(nonimpulse_input)!=4096:
        raise ValueError("Original split observation stimulus length changed.")
    return {"impulse": impulse, "nonimpulse": nonimpulse_input}


def observation_sources(kernel):
    """The two instruments differ from the original only in the final return."""
    scalar = two_word_source(kernel, ordered=True)
    if not scalar.startswith(HEADER) or scalar.count(RETURN) != 1:
        raise ValueError("Ordered scalar observation source shape changed.")
    return {"scalar": scalar,
            "high": scalar.replace(RETURN, "  return a5_r_s;\n", 1),
            "low": scalar.replace(RETURN, "  return a5_r_e;\n", 1)}


def native_trace(source, u):
    values, identity = audit.render_native(source, u)
    return values.astype(np.float32).astype(float), identity


def metrics(js, scalar, high, low, reference, *, current):
    """Measure an external pair sum, then check its original scalar projection."""
    unit = "A/V" if current else "V/V"
    limit = audit.NATIVE_WAVEFORM_A if current else audit.NATIVE_WAVEFORM_V
    atol = audit.CURRENT_ATOL if current else audit.ATOL
    reconstruction = high + low
    rounded = reconstruction.astype(np.float32).astype(float)
    nearest = js.astype(np.float32).astype(float)
    scalar_witness = peak_witness(js, scalar, unit=unit)
    pair_witness = peak_witness(js, reconstruction, unit=unit)
    reference_ratio = nonimpulse.ratio_witness(reconstruction, reference, unit=unit, atol=atol, rtol=audit.RTOL)
    js_ratio = nonimpulse.ratio_witness(js, reference, unit=unit, atol=atol, rtol=audit.RTOL)
    roundtrip = peak_witness(scalar, rounded, unit=unit)
    scalar_ok = scalar_witness["peak_abs"] <= limit and abs(scalar[-1]) <= 1e-8
    pair_ok = (pair_witness["peak_abs"] <= limit and reference_ratio["peak_ratio"] <= 1.
               and abs(reconstruction[-1]) <= 1e-8)
    wrong_low = peak_witness(js, high-low, unit=unit)
    pair_reference = peak_witness(reconstruction, reference, unit=unit)
    scalar_js_reference = peak_witness(js, reference, unit=unit)
    floor = peak_witness(js, nearest, unit=unit)
    indices = sorted({witness["index"] for witness in (
        scalar_witness, pair_witness, reference_ratio, js_ratio, roundtrip,
        wrong_low, pair_reference, scalar_js_reference, floor
    )} | {len(js)-1})
    samples = [{"index": i, **{name: float(values[i]) for name, values in (
        ("high", high), ("low", low), ("scalar", scalar), ("js", js), ("reference", reference)
    )}} for i in indices]
    return {
        "unit": unit, "native_limit": limit, "scalar_waveform": scalar_witness,
        "float32_floor": floor,
        "scalar_passed": bool(scalar_ok), "scalar_terminal": float(scalar[-1]),
        "scalar_js_reference_ratio": js_ratio, "scalar_js_reference": scalar_js_reference,
        "pair_waveform": pair_witness, "pair_reference": pair_reference,
        "pair_reference_ratio": reference_ratio, "pair_terminal": float(reconstruction[-1]),
        "pair_passed": bool(pair_ok), "scalar_roundtrip": roundtrip,
        "roundtrip_exact": roundtrip["left_sha256"] == roundtrip["right_sha256"],
        "numeric_roundtrip_equal": bool(np.array_equal(scalar, rounded)),
        "low_sign_control": wrong_low, "low_sign_detected": bool(wrong_low["peak_abs"] > limit),
        "sample_witness": samples,
        "trace_hashes": {name: waveform_sha(values) for name, values in (
            ("high", high), ("low", low), ("pair", reconstruction), ("reference", reference))},
    }


def evaluate(case, name, kind, expected, signal_name, u, *, full=None, retain=None):
    model = active.build(case)
    if full is None:
        full = nonimpulse.full_reference(model, u)
    trace, diagnostics = full
    if kind == "node":
        reference = trace[:, model.node_map[name]-1]
    else:
        branch, = (branch for branch in model.voltage_branches if branch.name == name)
        reference = trace[:, branch.row]
    kernel = reduce_independent_storage(model, name, probe=kind, equilibrate=True)
    sources = observation_sources(kernel)
    js, js_hash = audit.render_filter(sources["scalar"], u)
    native = {word: native_trace(source, u) for word, source in sources.items()}
    result = metrics(js, native["scalar"][0], native["high"][0], native["low"][0], reference,
                     current=kind == "voltage_branch")
    if retain is not None:
        retain.append((case.name,kind+":"+name,signal_name,{"js":js,"scalar":native["scalar"][0],
                       "high":native["high"][0],"low":native["low"][0],"reference":reference}))
    matches = result["scalar_passed"] is expected
    status = "measured" if matches and result["roundtrip_exact"] else "failed"
    return {"case":case.name, "probe":kind+":"+name, "signal":signal_name, "status":status,
            "samples":len(u), "input_sha256":waveform_sha(u),
            "netlist_sha256":sha256(active.reference_deck(case).encode()).hexdigest(),
            "source_sha256":{word:sha256(source.encode()).hexdigest() for word,source in sources.items()},
            "scalar_js_sha256":js_hash, "native_identity":{word:row[1] for word,row in native.items()},
            "reference_diagnostics":diagnostics, "expected_scalar_pass":expected,
            "scalar_classification_matched":matches, **result}


def run(*,retain=None):
    cases = {case.name:case for case in active.POPULATION}
    signals = inputs()
    rows,cache = [],{}
    for case_name,name,kind,impulse_ok,nonimpulse_ok in TARGETS:
        for signal_name,expected in (("impulse",impulse_ok),("nonimpulse",nonimpulse_ok)):
            u=signals[signal_name]
            case=cases[case_name]
            try:
                key=(case_name,signal_name)
                if key not in cache:
                    cache[key]=nonimpulse.full_reference(active.build(case),u)
                rows.append(evaluate(case,name,kind,expected,signal_name,u,full=cache[key],retain=retain))
            except (ValueError,OSError,RuntimeError,KeyError,TypeError,
                    subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
                rows.append({"case":case_name,"probe":kind+":"+name,"signal":signal_name,
                             "status":"blocked","reason":str(exc)})
    return {"witness_schema":"split-observation-v2",
            "scope":"external pair observation diagnostic; unchanged native scalar waveform gate and product",
            "population":len(rows),
            "status":"measured" if len(rows)==14 and all(row["status"]=="measured" for row in rows) else "incomplete",
            "cases":rows}


def trace_payload(retained):
    """Encode the fixed attempts and five traces; reject partial or re-ordered data."""
    expected=[(case,kind+":"+name,signal) for case,name,kind,*_ in TARGETS
              for signal in ("impulse","nonimpulse")]
    if len(retained)!=len(expected):
        raise ValueError("Cannot emit a partial split observation trace file.")
    lengths={name:len(u) for name,u in inputs().items()}
    chunks=[]
    for identity,row in zip(expected,retained,strict=True):
        case,probe,signal,traces=row
        if (case,probe,signal)!=identity or set(traces)!=set(TRACE_WORDS):
            raise ValueError("Split trace attempt or channel identity differs.")
        for word in TRACE_WORDS:
            values=np.asarray(traces[word],dtype="<f8")
            if values.shape!=(lengths[signal],) or not np.isfinite(values).all():
                raise ValueError("Invalid split observation trace shape or value.")
            chunks.append(values.tobytes())
    return b"".join(chunks)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace-file",type=Path,help="Optional new complete split trace file")
    args=parser.parse_args()
    retained=[] if args.trace_file else None
    report=run(retain=retained)
    if retained is not None:
        payload=trace_payload(retained)
        with args.trace_file.open("xb") as stream:
            stream.write(payload)
        report.update(trace_format=TRACE_FORMAT,trace_payload_bytes=len(payload),
                      trace_payload_sha256=sha256(payload).hexdigest())
    print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="measured" else 1)


if __name__=="__main__":
    main()
