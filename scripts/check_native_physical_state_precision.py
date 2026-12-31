"""Physical-state scalar candidates on the frozen native oversampled host."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
import subprocess

import numpy as np

from circuit2dsp.second_order import _target_bounds
from circuit2vult.vultgen.linear_kernel import (
    TwoStateKernel, POLE_MARGIN, _coefficients_ok, _guard_two_state_target, _guard_delta_target,
)
from circuit2vult.vultgen.linear_two_word import (
    _OrderedScaledPairSource, pair_bounds, two_word_source,
)
from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_polyphase_host_fidelity as poly
from scripts import check_native_polyphase_host as native
from scripts import check_native_host_precision_attribution as attribution


PRIOR_SHA = "fdc0225e2d83553ae1fc664fc3fb8424759cfbc879d5a0906ac280fa973cb27d"
FORMS = ("compensated_delta", "ordered_two_word")
JS_REFERENCE_LIMIT = 1e-9
HOST = "wide_accum_f64_taps"


def prior_map(path):
    raw = Path(path).read_bytes()
    if sha256(raw).hexdigest() != PRIOR_SHA:
        raise ValueError("Expected exact checkpoint 108 attribution report.")
    data = json.loads(raw)
    rows = {(r["family"], r["output"], r["rate"], r["mode"]):r for r in data["cases"]}
    if data["status"] != "measured" or len(rows) != 15 or set(rows) != set(native.SPOTS):
        raise ValueError("Incomplete prior native population.")
    if not all(row["baseline_matches"] and row[HOST]["status"] == "measured" for row in rows.values()):
        raise ValueError("Incomplete original widened-FIR gate.")
    return rows


def physical_state(case, output, rate, mode):
    """Analytic balanced state transition from RC/RLC branch equations."""
    k = rates.mapping_k(case, rate, mode)
    if case.inductance is None:
        h = 1. / (k * case.resistance * case.capacitance)
        b = h / (1. + h)
        delta = np.array([[-2. * b]])
        a = np.eye(1) + delta
        observe = {"C": (1.,), "R": (-1.,)}[output]
        return a, delta, np.array([b]), np.array(observe), float(output == "R")
    scale = math.sqrt(case.inductance / case.capacitance)
    h = 1. / (k * math.sqrt(case.inductance * case.capacitance))
    d = case.resistance / scale
    g = np.array([[0., h], [-h, -d*h]])
    m = np.eye(2) - g
    a = np.linalg.solve(m, np.eye(2) + g)
    delta = np.linalg.solve(m, 2.*g)
    b = np.linalg.solve(m, np.array([0., h]))
    observe, feed = {"C": ((1., 0.), 0.), "R": ((0., d), 0.),
                     "L": ((-1., -d), 1.)}[output]
    return a, delta, b, np.array(observe), feed


def state_transfer(a, b, c, d, frequencies, rate):
    z = np.exp(-2j*np.pi*np.asarray(frequencies)/rate)
    matrix = np.eye(len(b))[None, :, :] - z[:, None, None]*a[None, :, :]
    rhs = (b[None, :] * (1.+z[:, None]))[:, :, None]
    return np.linalg.solve(matrix, rhs)[:, :, 0] @ c + d


def guard(a, delta, b, c, d, form):
    if not _coefficients_ok([*a.ravel(), *delta.ravel(), *b, *c, d]):
        raise ValueError("Physical state coefficient outside original bounds.")
    if np.max(abs(np.linalg.eigvals(a))) >= 1. - POLE_MARGIN:
        raise ValueError("Physical state pole exceeds original margin.")
    if len(b) == 2:
        _guard_two_state_target(a)
        if form == "compensated_delta":
            _guard_delta_target(delta)
    else:
        low, high = _target_bounds(float(a[0, 0]))
        if not (-1 < low <= high < 1):
            raise ValueError("One-state target stability not guaranteed.")
        if form == "compensated_delta":
            low, high = _target_bounds(float(delta[0, 0]))
            if not (-1 < 1+low <= 1+high < 1):
                raise ValueError("One-state delta target stability not guaranteed.")
        else:
            low, high = pair_bounds(float(a[0, 0]))
            if not (-1 < low <= high < 1):
                raise ValueError("One-state pair target stability not guaranteed.")


def compensated_source(case, output, rate, mode, delta, b, c, d):
    n = len(b)
    coefficient = lambda x: f"({x:.16e})"
    lines = [f"// Experimental physical-state compensated delta {case.family} {output} {rate} Hz {mode}.",
             "fun filter_sample(x:real, setting:real) : real {"]
    for i in range(n):
        lines.extend([f"  mem state_{i};", f"  mem corr_{i};"])
    lines.extend(["  mem previous_input;", "  val summed_input = x + previous_input;"])
    for i in range(n):
        terms = [f"state_term_{i}_{j}" for j in range(n)]
        for j, term in enumerate(terms):
            lines.append(f"  val {term} = {coefficient(delta[i,j])} * state_{j};")
        lines.append(f"  val drive_{i} = {coefficient(b[i])} * summed_input;")
        if n == 1:
            lines.append(f"  val delta_{i} = {terms[0]} + drive_{i};")
        else:
            lines.extend([f"  val state_sum_{i} = {terms[0]} + {terms[1]};",
                          f"  val delta_{i} = state_sum_{i} + drive_{i};"])
        lines.extend([f"  val adjust_{i} = delta_{i} - corr_{i};",
                      f"  val next_{i} = state_{i} + adjust_{i};",
                      f"  val recovered_{i} = next_{i} - state_{i};",
                      f"  val next_corr_{i} = recovered_{i} - adjust_{i};"])
    for i in range(n):
        lines.append(f"  val obs_{i} = {coefficient(c[i])} * next_{i};")
    lines.append(f"  val direct_term = {coefficient(d)} * x;")
    if n == 2:
        lines.append("  val obs_sum = obs_0 + obs_1;")
        lines.append("  val y = obs_sum + direct_term;")
    else:
        lines.append("  val y = obs_0 + direct_term;")
    for i in range(n):
        lines.extend([f"  state_{i} = next_{i};",f"  corr_{i} = next_corr_{i};"])
    lines.extend(["  previous_input = x;", "  return y;", "}",
                  "fun process(x:real) : real { return filter_sample(x, 1.0); }",
                  "fun noteOn(note:int, velocity:int, channel:int) {}",
                  "fun noteOff(note:int, channel:int) {}",
                  "fun controlChange(control:int, value:int, channel:int) {}"])
    return "\n".join(lines) + "\n"


def ordered_source(case, output, rate, mode, a, b, c, d):
    if len(b) == 2:
        kernel = TwoStateKernel(tuple(tuple(map(float, row)) for row in a),
                                tuple(map(float, b)), tuple(map(float, c)), float(d))
        source = two_word_source(kernel, ordered=True)
    else:
        builder = _OrderedScaledPairSource()
        summed = builder.twosum("input_", "x", "previous_input")
        pole = builder.scaled_product(0, float(a[0, 0]), ("state_h", "state_l"))
        drive = builder.scaled_product(1, float(b[0]), summed)
        state = builder.add(0, pole, drive)
        observed = builder.scaled_product(2, float(c[0]), state)
        feed = builder.scaled_product(3, float(d), ("x", "0.0"))
        out = builder.add(1, observed, feed)
        source = builder.finish(("state_h", "state_l", "previous_input"),
                                [f"  state_h = {state[0]};", f"  state_l = {state[1]};",
                                 "  previous_input = x;"], out, "one-state ordered")
    # Only the experimental comment changes, not the arithmetic.
    return f"// Experimental physical-state ordered pair {case.family} {output} {rate} Hz {mode}.\n" + source.split("\n",1)[1]


def candidate_source(case, output, rate, mode, form):
    if form not in FORMS:
        raise ValueError("Explicit preregistered recurrence form required.")
    a, delta, b, c, d = physical_state(case, output, rate, mode)
    guard(a, delta, b, c, d, form)
    if form == "compensated_delta":
        return compensated_source(case, output, rate, mode, delta, b, c, d)
    return ordered_source(case, output, rate, mode, a, b, c, d)


def source_function(form):
    return lambda case, output, rate, mode: candidate_source(case, output, rate, mode, form)


def compare_candidate(case, output, rate, mode, form, f, ref, ratio, original_js, *, source_override=None, executable_override=None):
    if ratio > 1.:
        raise ValueError("Incomplete nominal analog reference.")
    a, delta, b, c, d = physical_state(case, output, rate, mode)
    transfer = state_transfer(a, b, c, d, f, rate)
    polynomial = rates.discrete(case, output, f, rate, mode)
    theory_ratio = rates.comparison_ratio(transfer, polynomial)
    if theory_ratio > 1.:
        raise ValueError("Physical-state transfer differs from prior polynomial.")
    source = candidate_source(case, output, rate, mode, form)
    if source_override is not None:
        source = source_override
    factor = rate // direct.BASE_RATE
    impulse = np.zeros(direct.IMPULSE_SAMPLES)
    impulse[0] = 1.
    nonimpulse = direct.series_nonimpulse_stimulus()
    js_i, js_hash = native.js_render(source, impulse, factor)
    js_n, js_hash_n = native.js_render(source, nonimpulse, factor)
    if js_hash != js_hash_n:
        raise ValueError("Candidate JS identity differs between stimuli.")
    executable = attribution.factory(HOST) if executable_override is None else executable_override
    with executable(source, rate) as (exe, identity):
        n_i = native.native_render(exe, impulse)
        n_n = native.native_render(exe, nonimpulse)
    prior_i, prior_n, _ = original_js
    i = native.floor_metrics(js_i, n_i)
    ni = native.floor_metrics(js_n, n_n)
    i.update(js_vs_original_peak=poly.peak(js_i,prior_i), native_vs_original_peak=poly.peak(n_i,prior_i),
             original_js_sha256=direct.trace_hash(prior_i),
             stimulus_sha256=direct.trace_hash(impulse))
    ni.update(js_vs_original_peak=poly.peak(js_n,prior_n), native_vs_original_peak=poly.peak(n_n,prior_n),
              original_js_sha256=direct.trace_hash(prior_n),
              stimulus_sha256=direct.trace_hash(nonimpulse))
    expected = direct.multirate_theory(case, output, f, factor, mode)
    js_dft=direct.dtft(js_i, f, direct.BASE_RATE)
    n_dft=direct.dtft(n_i, f, direct.BASE_RATE)
    e_js=rates.errors(js_dft,expected)
    e_n=rates.errors(n_dft,expected)
    if not all(np.isfinite(z) for z in (*e_js.values(),*e_n.values())):
        raise ValueError("Nonfinite frequency metrics.")
    js_tail=float(np.max(abs(js_i[-256:])))
    native_tail=float(np.max(abs(n_i[-256:])))
    js_ok=(max(i["js_vs_original_peak"],ni["js_vs_original_peak"])<=JS_REFERENCE_LIMIT
           and js_tail<=direct.TAIL_LIMIT and rates.within_implementation_limits(e_js))
    n_freq=native_tail<=direct.TAIL_LIMIT and rates.within_implementation_limits(e_n)
    n_wave=max(i["native_vs_js_peak"],ni["native_vs_js_peak"],
               i["native_vs_original_peak"],ni["native_vs_original_peak"])<=native.NATIVE_WAVEFORM_V
    nominal = rates.nominal_metrics(f,n_dft*direct.alignment(f,factor),ref)
    return {"status":"measured","qualification":"qualified" if js_ok and n_freq and n_wave else "refused",
            "js_reference_ok":bool(js_ok),"native_frequency_ok":bool(n_freq),"native_waveform_ok":bool(n_wave),
            "analytic_polynomial_ratio":theory_ratio,"identity":identity,"js_compiler_sha256":js_hash,
            "impulse":i,"nonimpulse":ni,"js_frequency_errors":e_js,"native_frequency_errors":e_n,
            "js_tail":js_tail,"native_tail":native_tail,"nominal_metrics":nominal,
            "meets_nominal_target":nominal["max_gain_db"]<=rates.BAND_LIMIT[0] and nominal["max_phase_deg"]<=rates.BAND_LIMIT[1]}


def run(prior):
    nominal={case.family:case for case in rates.population() if case.draw==0}
    refs={name:direct.nominal_reference(case) for name,case in nominal.items()}
    rows=[]
    for name,output,rate,mode in native.SPOTS:
        case=nominal[name]
        f,ref,ratios=refs[name]
        row={"family":name,"output":output,"rate":rate,"mode":mode}
        try:
            baseline=native.attempt(case,output,rate,mode,f,ref[output],ratios[output],
                                    executable=attribution.factory(HOST))
            row["baseline"]=baseline
            row["baseline_matches"]=baseline==prior[name,output,rate,mode][HOST]
            source=rates.diagnostic_source(case,output,rate,mode)
            impulse=np.zeros(direct.IMPULSE_SAMPLES);impulse[0]=1.
            i,ih=native.js_render(source,impulse,rate//direct.BASE_RATE)
            n,nh=native.js_render(source,direct.series_nonimpulse_stimulus(),rate//direct.BASE_RATE)
            if ih!=nh or direct.trace_hash(i)!=baseline["impulse"]["js_sha256"] or direct.trace_hash(n)!=baseline["nonimpulse"]["js_sha256"]:
                raise ValueError("Original JS control identity changed.")
            original_js=(i,n,ih)
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
            row["baseline"]={"status":"blocked","reason":str(exc)}
            row["baseline_matches"]=False
            for form in FORMS:
                row[form]={"status":"blocked","reason":"Missing baseline control."}
            row["status"]="incomplete"
            rows.append(row)
            continue
        for form in FORMS:
            try:
                row[form]=compare_candidate(case,output,rate,mode,form,f,ref[output],ratios[output],original_js)
            except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
                row[form]={"status":"blocked","reason":str(exc)}
        row["status"]="measured" if row["baseline_matches"] and all(row[form]["status"]=="measured" for form in FORMS) else "incomplete"
        rows.append(row)
    states=[]
    for form in FORMS:
        for name,output,factor,mode in direct.STATE_SPOTS:
            row={"family":name,"output":output,"factor":factor,"mode":mode,"form":form}
            try:
                row.update(native.state_witness(nominal[name],output,factor,mode,executable=attribution.factory(HOST),
                                                source_function=source_function(form)))
            except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
                row.update(status="blocked",reason=str(exc))
            states.append(row)
    measured=all(r["status"]=="measured" for r in (*rows,*states))
    return {"scope":"separate physical-state scalar native candidates; no product admission",
            "status":"measured" if measured else "incomplete","population":len(rows),
            "prior_report_sha256":PRIOR_SHA,"forms":list(FORMS),"js_reference_limit":JS_REFERENCE_LIMIT,
            "native_waveform_limit":native.NATIVE_WAVEFORM_V,"cases":rows,"state":states}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prior",required=True)
    args=parser.parse_args()
    result=run(prior_map(args.prior))
    print(json.dumps(result,indent=2,allow_nan=False))
    raise SystemExit(0 if result["status"]=="measured" else 1)


if __name__=="__main__":
    main()
