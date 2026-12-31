"""Exact scalar trace spectral attribution, not alternative qualification."""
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
from scripts import check_native_host_precision_attribution as attribution
from scripts import check_native_physical_state_precision as physical


PRIOR_SHA="ec001453aa2b66f26ebc80944db7bc9151a880486fef6f78cbd2eb2b51fb2025"
SPOTS=(("higher_q_rlc","L",96000,"prewarp"),
       ("higher_q_rlc","L",192000,"prewarp"),
       ("higher_q_rlc","R",192000,"ordinary"),
       ("rc","R",96000,"ordinary"))
LABELS=("J","Q","R","P","A")


def prior_map(path):
    raw=Path(path).read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:
        raise ValueError("Expected exact checkpoint 110 physical-state report.")
    report=json.loads(raw)
    rows={(r["family"],r["output"],r["rate"],r["mode"]):r for r in report["cases"]}
    if report["status"]!="measured" or len(rows)!=15 or set(rows)!=set(native.SPOTS):
        raise ValueError("Incomplete prior physical-state population.")
    return rows


def nearest(values):
    return np.asarray(values,dtype=np.float32).astype(float)


def complex_pair(v):
    return [float(v.real),float(v.imag)]


def extended_dft(trace, frequency):
    """Independently summed long-double trigonometric DFT at one point."""
    if np.finfo(np.longdouble).eps >= np.finfo(float).eps:
        return None
    dtype=np.longdouble
    pi=np.arccos(dtype(-1))
    angle=-2*pi*dtype(frequency)*np.arange(len(trace),dtype=dtype)/dtype(direct.BASE_RATE)
    x=np.asarray(trace,dtype=dtype)
    re=np.sum(x*np.cos(angle),dtype=dtype)
    im=np.sum(x*np.sin(angle),dtype=dtype)
    return complex(float(re),float(im))


def metrics_with_frequencies(response, theory, f):
    errors=rates.errors(response,theory)
    ratio=response/theory
    gain=20*np.log10(abs(ratio))
    phase=np.angle(ratio,deg=True)
    if not all(np.isfinite(v) for v in errors.values()):
        raise ValueError("Nonfinite spectral comparison.")
    gi=int(np.argmax(abs(gain)));pi=int(np.argmax(abs(phase)))
    return {**errors,"gain_worst_hz":float(f[gi]),"phase_worst_hz":float(f[pi]),
            "frequency_gate":rates.within_implementation_limits(errors)}, gi, pi


def layer_report(traces, theory, f):
    spectra={k:direct.dtft(traces[k],f,direct.BASE_RATE) for k in LABELS}
    metrics={k:metrics_with_frequencies(v,theory,f)[0] for k,v in spectra.items()}
    _,gidx,pidx=metrics_with_frequencies(spectra["A"],theory,f)
    residuals={"J_minus_T":spectra["J"]-theory}
    for left,right in zip(LABELS[1:],LABELS[:-1],strict=True):
        residuals[f"{left}_minus_{right}"]=direct.dtft(traces[left]-traces[right],f,direct.BASE_RATE)
    total=spectra["A"]-theory
    reconstructed=sum(residuals.values())
    closure=float(np.max(abs(total-reconstructed)/(1e-12+1e-8*abs(total))))
    worst=[]
    for metric,index in (("gain",gidx),("phase",pidx)):
        extended={}
        for name in ("A","Q"):
            value=extended_dft(traces[name],f[index])
            extended[name]={"available":value is not None,
                            "difference":None if value is None else float(abs(value-spectra[name][index]))}
        worst.append({"metric":metric,"frequency_hz":float(f[index]),
                      "expected":complex_pair(theory[index]),
                      "responses":{name:complex_pair(value[index]) for name,value in spectra.items()},
                      "residual_contributions":{name:complex_pair(value[index]) for name,value in residuals.items()},
                      "total":complex_pair(total[index]),"extended_dft":extended})
    return {"layer_metrics":metrics,"worst_actual_points":worst,
            "closure_ratio":closure,"closure_passed":closure<=1.}


def evaluate(case,output,rate,mode,form,previous):
    factor=rate//direct.BASE_RATE
    source=physical.candidate_source(case,output,rate,mode,form)
    stimulus=np.zeros(direct.IMPULSE_SAMPLES)
    stimulus[0]=1.
    high=poly.interpolate(stimulus,factor)
    rounded=nearest(high)
    js,js_identity=rates.render_filter(source,high)
    js_rounded,js_rounded_identity=rates.render_filter(source,rounded)
    with attribution.factory(physical.HOST)(source,rate) as (exe,identity):
        actual=native.native_render(exe,stimulus)
        native_high=native.native_render(exe,rounded,kernel_only=True)
    traces={"J":poly.decimate(js,factor),"R":nearest(poly.decimate(js_rounded,factor)),
            "P":nearest(poly.decimate(native_high,factor)),"A":actual}
    traces["Q"]=nearest(traces["J"])
    matches=(identity==previous["identity"] and js_identity==js_rounded_identity==previous["js_compiler_sha256"]
             and direct.trace_hash(traces["J"])==previous["impulse"]["js_sha256"]
             and direct.trace_hash(actual)==previous["impulse"]["native_sha256"])
    frequencies,reference,ratios=direct.nominal_reference(case)
    if ratios[output]>1.:
        raise ValueError("Incomplete nominal analog reference.")
    theory=direct.multirate_theory(case,output,frequencies,factor,mode)
    result=layer_report(traces,theory,frequencies)
    qualified=bool(matches and result["closure_passed"])
    differences={f"{left}_minus_{right}":poly.peak(traces[left],traces[right])
                 for left,right in zip(LABELS[1:],LABELS[:-1],strict=True)}
    counts={f"{left}_minus_{right}":int(np.count_nonzero(abs(traces[left]-traces[right])>native.NATIVE_WAVEFORM_V))
            for left,right in zip(LABELS[1:],LABELS[:-1],strict=True)}
    return {"status":"measured" if qualified else "incomplete","prior_identity_matches":matches,
            "prior_qualification":previous["qualification"],"identity":identity,
            "stimulus_sha256":direct.trace_hash(stimulus),"js_compiler_sha256":js_identity,
            "layer_sha256":{k:direct.trace_hash(v) for k,v in traces.items()},
            "interpolated_sha256":direct.trace_hash(high),"rounded_input_sha256":direct.trace_hash(rounded),
            "high_js_sha256":direct.trace_hash(js),"high_js_same_input_sha256":direct.trace_hash(js_rounded),
            "high_native_sha256":direct.trace_hash(native_high),
            "P_A_identical":bool(np.array_equal(traces["P"],traces["A"])),
            "waveform_peak_differences":differences,"waveform_counts_above_limit":counts,
            **result}


def run(prior):
    cases={c.family:c for c in rates.population() if c.draw==0}
    rows=[]
    for name,output,rate,mode in SPOTS:
        for form in physical.FORMS:
            row={"family":name,"output":output,"rate":rate,"mode":mode,"form":form}
            try:row.update(evaluate(cases[name],output,rate,mode,form,prior[name,output,rate,mode][form]))
            except (ValueError,RuntimeError,OSError,subprocess.SubprocessError,np.linalg.LinAlgError) as exc:
                row.update(status="blocked",reason=str(exc))
            rows.append(row)
    return {"scope":"native inductor spectral layer attribution; no alternate qualification",
            "status":"measured" if all(r["status"]=="measured" for r in rows) else "incomplete",
            "population":len(rows),"prior_report_sha256":PRIOR_SHA,"cases":rows}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--prior",required=True)
    report=run(prior_map(p.parse_args().prior))
    print(json.dumps(report,indent=2,allow_nan=False))
    raise SystemExit(0 if report["status"]=="measured" else 1)


if __name__=="__main__":
    main()
