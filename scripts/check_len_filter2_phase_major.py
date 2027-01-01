"""Exact-bit phase-major interpolation diagnostic for the fixed compensated host."""
from hashlib import sha256
import json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_filter2_high_rate_resampler import host_header,taps,wire_harness,BASE,FACTORS
from scripts.check_len_filter2_high_rate_causal import harness,FRESH_COMP_TONES
from scripts.check_len_filter2_high_rate_native import CASES,selected,compile_exact
from scripts.check_len_filter2_high_rate_compensated import compensated_source
from scripts.check_len_filter2_compensated_performance import PRIOR_SHA
from scripts.check_len_filter2_high_rate_causal import WIRE_SHA

def phase_table(factor):
    h=taps(factor);out=np.zeros((factor,65),dtype=np.float64)
    for p in range(factor):out[p,:len(h[p::factor])]=factor*h[p::factor]
    return out

def optimized_header(factor):
    old=host_header(factor);table=phase_table(factor)
    rows=",".join("{"+",".join(format(v,".17g")for v in row)+"}"for row in table)
    old_loop="for(int k=p,q=0;k<H;k+=L,++q)\n    for(int j=0;j<2;j++)in[j]+=L*taps[k]*xhist[j][xi+q];"
    new_loop="for(int q=0;q<64+(p==0);++q)\n    for(int j=0;j<2;j++)in[j]+=interp[p][q]*xhist[j][xi+q];"
    if old.count(old_loop)!=1 or old.count("struct Host{")!=1:raise ValueError("Prior exact host changed")
    return old.replace("struct Host{",f"constexpr double interp[L][65]={{{rows}}};\nstruct Host{{",1).replace(old_loop,new_loop,1)

def optimized(h,factor):
    old=host_header(factor)
    if not h.startswith(old):raise ValueError("Unexpected harness prefix")
    return optimized_header(factor)+h[len(old):]

def measure(receipt_root):
    prior=(receipt_root/"len-filter2-compensated-holdout-436.json").read_bytes()
    wire=(receipt_root/"len-filter2-high-rate-resampler-429.json").read_bytes()
    if sha256(prior).hexdigest()!=PRIOR_SHA or sha256(wire).hexdigest()!=WIRE_SHA:raise ValueError("Prior exact receipt changed")
    expected=json.loads(prior)["result"]["hosts"];wires=json.loads(wire)["rows"]
    fits=selected();rows=[]
    for mode,rate in CASES:
        factor=rate//BASE;src=compensated_source(fits,mode,rate)
        e=next(x for x in expected if x["mode"]==mode);w=next(x for x in wires if x["factor"]==factor)
        # Exact operations: same ordered q and accumulation, only contiguous coefficients.
        h=optimized(harness(factor,FRESH_COMP_TONES),factor)
        wh=optimized(wire_harness(factor),factor)
        with compile_exact(src,h,rate)as(exe,identity):
            raw=subprocess.check_output([str(exe)],timeout=240)
            repeated=subprocess.check_output([str(exe)],timeout=240)
            wr=subprocess.check_output([str(exe),"--wire"],timeout=240)
        with compile_exact(src,wh,rate)as(exe,wire_identity):
            impulse=subprocess.check_output([str(exe)],timeout=90)
        if raw!=repeated or sha256(raw).hexdigest()!=e["observations_sha256"] or sha256(wr).hexdigest()!=e["wire_observations_sha256"] or sha256(impulse).hexdigest()!=w["wire_trace_sha256"]:
            raise ValueError("Exact historical signal/wire replay changed")
        for k in ("source_sha256","generated_cpp_sha256","generated_header_sha256"):
            if identity[k]!=e["identity"][k]:raise ValueError("Compiled filter core changed")
        rows.append({"mode":mode,"factor":factor,"identity":identity,"wire_identity":wire_identity,
                     "phase_table_sha256":sha256(phase_table(factor).astype("<f8").tobytes()).hexdigest(),
                     "observations_sha256":sha256(raw).hexdigest(),"wire_observations_sha256":sha256(wr).hexdigest(),
                     "impulse_sha256":sha256(impulse).hexdigest(),"repeat_exact":True})
    return {"scope":"exact_bit_phase_major_interpolation_of_fixed_compensated_filter2_host",
            "prior_compensated_holdout_sha256":PRIOR_SHA,"prior_wire_receipt_sha256":WIRE_SHA,"rows":rows,
            "core_signal_and_historical_wire_observations_exact":True,"performance_measured":False,
            "real_time_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    import argparse
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--receipt-root",type=Path,default=ROOT/"database/source-revision-audits")
    print(json.dumps(measure(p.parse_args().receipt_root),sort_keys=True,separators=(",",":"),allow_nan=False))
