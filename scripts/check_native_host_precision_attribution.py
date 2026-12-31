"""Separate FIR arithmetic from actual native recurrence, with frozen refusals."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess

import numpy as np

from scripts import check_nominal_rate_fidelity as rates
from scripts import check_oversampled_host_fidelity as direct
from scripts import check_polyphase_host_fidelity as poly
from scripts import check_native_polyphase_host as native


PRIOR_SHA = "7fedfc1cc969870b2785e195e091c32036773f441ef25cc4456d78cb9520ddd6"
VARIANTS = ("wide_accum_f32_taps", "wide_accum_f64_taps")


def prior_map(path):
    raw = Path(path).read_bytes()
    if sha256(raw).hexdigest() != PRIOR_SHA:
        raise ValueError("Expected exact checkpoint 106 report.")
    d = json.loads(raw)
    rows = {(r["family"],r["output"],r["rate"],r["mode"]):r for r in d["cases"]}
    if d["status"] != "measured" or len(rows) != 15 or set(rows) != set(native.SPOTS):
        raise ValueError("Incomplete prior native population.")
    return rows


def precision_harness(factor, variant):
    if variant not in VARIANTS:
        raise ValueError("Unknown FIR precision variant.")
    source = native.host_source(factor)
    if variant == "wide_accum_f64_taps":
        # Exact same taps, but retain their binary64 precision.
        start = source.index("constexpr float taps[H] = {")
        end = source.index("};", start) + 2
        literals = ",\n".join(format(float(x), ".16e") for x in direct.taps(factor))
        source = source[:start] + "constexpr double taps[H] = {" + literals + "};" + source[end:]
    source = source.replace("float out=0.f;", "double out=0.;").replace("float interp=0.f;", "double interp=0.;")
    source = source.replace("(taps[k]*static_cast<float>(L))*xhist[j]",
                            "(static_cast<double>(taps[k])*static_cast<double>(L))*static_cast<double>(xhist[j])")
    source = source.replace("float y=wire ? interp : Circuit_filter_sample(ctx,interp,1.f);",
                            "float y=wire ? static_cast<float>(interp) : Circuit_filter_sample(ctx,static_cast<float>(interp),1.f);")
    source = source.replace("out += taps[k]*yhist[v];",
                            "out += static_cast<double>(taps[k])*static_cast<double>(yhist[v]);")
    source = source.replace("return out;", "return static_cast<float>(out);")
    # Explicit kernel-only entry consumes high-rate samples instead of base frames.
    source = source.replace("if(argc>1 && !wire)return 2;",
                            'const bool kernel=argc==2 && std::strcmp(argv[1],"--kernel-only")==0;\n'
                            '  if(argc>1 && !wire && !kernel)return 2;')
    source = source.replace("float y=host.process(x,wire);",
                            "float y=kernel?Circuit_filter_sample(host.ctx,x,1.f):host.process(x,wire);")
    return source


def factory(variant):
    def executable(source, rate):
        return native.native_executable(source, rate, harness=precision_harness(rate // direct.BASE_RATE, variant))
    return executable


def strip_identity(row):
    return {k:v for k,v in row.items() if k not in ("family","output","rate","mode")}


def kernel_projection(case, output, rate, mode, frequencies, reference):
    source = rates.diagnostic_source(case, output, rate, mode)
    factor = rate // direct.BASE_RATE
    impulse = np.zeros(direct.IMPULSE_SAMPLES)
    impulse[0] = 1.
    observations = {}
    with factory(VARIANTS[-1])(source, rate) as (exe, identity):
        for label, values in (("impulse", impulse), ("nonimpulse", direct.series_nonimpulse_stimulus())):
            high = poly.interpolate(values, factor)
            high32 = high.astype(np.float32).astype(float)
            js, h = rates.render_filter(source, high)
            js_rounded, h2 = rates.render_filter(source, high32)
            if h != h2:
                raise ValueError("JS compiler identity mismatch.")
            n = native.native_render(exe, high32, kernel_only=True)
            original = poly.decimate(js, factor)
            projected = poly.decimate(n, factor).astype(np.float32).astype(float)
            input_only = poly.decimate(js_rounded, factor)
            row = {"high_input_rounding_peak": poly.peak(high, high32),
                   "high_js_input_only_peak": poly.peak(js, js_rounded),
                   "high_native_kernel_vs_same_input_js_peak": poly.peak(n, js_rounded),
                   "base_js_input_only_peak": poly.peak(original, input_only),
                   "base_projected_native_vs_js_peak": poly.peak(original, projected),
                   "base_projected_sha256": direct.trace_hash(projected),
                   "high_native_sha256": direct.trace_hash(n),
                   "high_rounded_input_sha256": direct.trace_hash(high32),
                   "high_js_same_input_sha256": direct.trace_hash(js_rounded),
                   "js_compiler_sha256": h}
            if label == "impulse":
                measured = direct.dtft(projected, frequencies, direct.BASE_RATE)
                theory = direct.multirate_theory(case, output, frequencies, factor, mode)
                e = rates.errors(measured, theory)
                row.update(errors=e, tail=float(np.max(abs(projected[-256:]))),
                           nominal_metrics=rates.nominal_metrics(frequencies, measured*direct.alignment(frequencies, factor),reference))
            observations[label] = row
    return {"scope":"kernel-only projection, not a native host qualification",
            "identity":identity, "observations":observations}


def run(prior):
    nominal = {case.family:case for case in rates.population() if case.draw==0}
    refs = {name:direct.nominal_reference(case) for name,case in nominal.items()}
    rows=[]
    for name, output, rate, mode in native.SPOTS:
        row={"family":name,"output":output,"rate":rate,"mode":mode}
        case=nominal[name]
        frequencies,reference,ratios=refs[name]
        try:
            baseline = native.attempt(case,output,rate,mode,frequencies,reference[output],ratios[output])
            matched = baseline == strip_identity(prior[name,output,rate,mode])
            row["baseline"]=baseline
            row["baseline_matches"]=matched
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError) as exc:
            row["baseline"]={"status":"blocked","reason":str(exc)}
            row["baseline_matches"]=False
        for variant in VARIANTS:
            try:
                row[variant]=native.attempt(case,output,rate,mode,frequencies,reference[output],ratios[output],
                                             executable=factory(variant))
            except (ValueError,RuntimeError,OSError,subprocess.SubprocessError) as exc:
                row[variant]={"status":"blocked","reason":str(exc)}
        try:
            row["kernel_projection"]=kernel_projection(case,output,rate,mode,frequencies,reference[output])
            row["kernel_projection"]["status"]="measured"
        except (ValueError,RuntimeError,OSError,subprocess.SubprocessError) as exc:
            row["kernel_projection"]={"status":"blocked","reason":str(exc)}
        row["status"]="measured" if row["baseline_matches"] and all(
            row[k].get("status")=="measured" for k in (*VARIANTS,"kernel_projection")) else "incomplete"
        rows.append(row)
    wire=[];state=[]
    for variant in VARIANTS:
        for factor in poly.FACTORS:
            w={"variant":variant,"factor":factor}
            try:
                w.update(native.wire_witness(nominal["rc"],factor,executable=factory(variant)))
            except (ValueError,RuntimeError,OSError,subprocess.SubprocessError) as exc:
                w.update(status="blocked",reason=str(exc))
            wire.append(w)
        for name,output,factor,mode in direct.STATE_SPOTS:
            r={"variant":variant,"family":name,"output":output,"factor":factor,"mode":mode}
            try:
                r.update(native.state_witness(nominal[name],output,factor,mode,executable=factory(variant)))
            except (ValueError,RuntimeError,OSError,subprocess.SubprocessError) as exc:
                r.update(status="blocked",reason=str(exc))
            state.append(r)
    complete=all(r["status"]=="measured" for r in (*rows,*wire,*state))
    return {"scope":"native FIR precision variants and kernel projection; no production admission",
            "status":"measured" if complete else "incomplete","population":len(rows),
            "prior_report_sha256":PRIOR_SHA,"variants":list(VARIANTS),
            "cases":rows,"wire":wire,"state":state}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--prior",required=True)
    report=run(prior_map(p.parse_args().prior))
    print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="measured" else 1)


if __name__=="__main__":
    main()
