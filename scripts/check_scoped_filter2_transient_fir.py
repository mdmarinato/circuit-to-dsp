"""Compare matched FIR sample boundary with actual high-rate translated transient."""
import argparse,json
from hashlib import sha256
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_scoped_filter2_transient import stimulus,reference,BASE,FACTOR,bank,qualify,trace
from scripts.check_len_filter2_switch import measure as switch_review
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.check_len_adder_host import native_render,js_compile
from scripts.check_len_attenuverter_host import js_render
from scripts.check_native_polyphase_host import native_executable
from scripts import check_polyphase_host_fidelity as poly
PRIOR_SHA="7f81ff1d8a80be1d43cee61844a7457f0b36a846c80dd685db3f8a4ef8cd1dd8"
def peak(x):return np.max(abs(x),axis=0).tolist()
def rms(x):return np.sqrt(np.mean(x*x,axis=0)).tolist()
def measure(directory,model_path):
    raw=(ROOT/"database/source-revision-audits/len-filter2-transient-371.json").read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:raise ValueError("Original transient differs.")
    prior=json.loads(raw);switch_review(directory)
    model=translate_linear_poly(model_bytes(model_path,TL074_SHA));b=bank();x=stimulus()
    if trace(x)!=prior["input_sha256"]:raise ValueError("Original exact stimulus differs.")
    hi=np.column_stack([poly.interpolate(x[:,j],FACTOR) for j in (0,1)])
    rows=[]
    for p in b["profiles"]:
        q=p["Q_resistance_fraction"];analog=reference(model,q,hi,BASE*FACTOR)
        # The translated device begins at DC operating point. Preserve constant
        # prehistory explicitly; only the AC perturbation enters a zero-state FIR.
        baseline=analog[0];ac=analog-baseline
        fir_ac=np.column_stack([poly.decimate(ac[:,j],FACTOR) for j in (0,1)])
        target=fir_ac+baseline
        with native_executable(p["source"],BASE*FACTOR,harness=b["harness"]) as (exe,identity):
            witness=qualify(exe,identity,p);native=native_render(exe,x)
        js=js_render(js_compile(p["source"]),x)
        rows.append({"Q_resistance_fraction":q,"compiler_qualification":witness,"analog_high_sha256":trace(analog),
                     "analog_decimated_raw_sha256":trace(target),"reference_initial_v":baseline.tolist(),
                     "reference_peak_v":peak(target),"native_trace_sha256":trace(native),"JS_trace_sha256":trace(js),
                     **{name:{"raw_peak_error_v":peak(y-target),"raw_rms_error_v":rms(y-target),
                              "baseline_subtracted_peak_error_v":peak(y-fir_ac),"baseline_subtracted_rms_error_v":rms(y-fir_ac)}
                          for name,y in (("native",native),("JS",js))}})
    return {"scope":"actual_high_rate_PWL_at_exact_FIR_interpolation_knots_then_same_causal_decimator",
            "prior_transient_sha256":PRIOR_SHA,"input_sha256":trace(x),"high_input_sha256":trace(hi),
            "base_rate":BASE,"high_rate":BASE*FACTOR,"frames":len(x),"high_frames":len(hi),"rows":rows,
            "same_FIR_boundary_not_identical_continuous_reconstruction":True,"transient_qualified":False,
            "whole_circuit_DSP_qualified":False,"short_settle_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--directory",type=Path,required=True);a.add_argument("--tl074",type=Path,required=True);p=a.parse_args()
    print(json.dumps(measure(p.directory,p.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
