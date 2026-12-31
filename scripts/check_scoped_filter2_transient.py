"""Measure finite translated startup/burst traces; PWL and DSP FIR differ by design."""
import argparse,json,subprocess
from hashlib import sha256
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_scoped_filter2_portability import bank,qualify,BASE,FACTOR,trace
from scripts.check_len_filter2_joint_finite import finite_deck
from scripts.check_len_filter2_switch import measure as switch_review
from scripts.check_len_adder_signal_reference import model_bytes,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.check_len_adder_host import native_render,js_compile
from scripts.check_len_attenuverter_host import js_render
from scripts.check_native_polyphase_host import native_executable
FRAMES=2048
DELAY=64
def stimulus():
    n=np.arange(FRAMES);t=n/BASE
    # Compact raised-cosine envelope; distinct carriers and amplitudes.
    w=np.where((n>=128)&(n<1408),np.sin(np.pi*(n-128)/1280)**2,0.)
    return np.column_stack((.03*w*np.sin(2*np.pi*730*t),.02*w*np.sin(2*np.pi*2110*t)))
def deck_for(model,q,x,rate=BASE):
    s=finite_deck(model,(True,True),0,(("lp",.8,q,.25),("lp",.8,q,.25)),1000,100000,12)
    # Exact source seams; existing worker independently verifies first PWL.
    s=s.replace("external1","in")
    for d,(node,old) in enumerate((("in","Vdrive0 in 0 AC 1"),("external2","Vdrive1 external2 0 AC 0"))):
        if s.count(old)!=1:raise ValueError("Exact drive seam differs.")
        pwl="\n".join([f"Vdrive{d} {node} 0 DC 0 PWL(",*(f"+ {i/rate:.17g} {v:.17g}" for i,v in enumerate(x[:,d])),"+ )"])
        s=s.replace(old,pwl)
    return "Filter2 fixed translated transient\n"+s.split("\n",1)[1].replace(".end\n",".temp 27\n.options tnom=27 reltol=1e-8 abstol=1e-14 vntol=1e-10\n.end\n")
def reference(model,q,x,rate=BASE):
    request={"deck":deck_for(model,q,x,rate),"stimulus":x[:,0].tolist(),"sample_rate":rate,
             "probes":["external2","out1","out2"],"sweep":False}
    r=subprocess.run([sys.executable,"-m","scripts.spice_transient_worker"],input=json.dumps(request),
                     check=True,capture_output=True,text=True,cwd=ROOT,timeout=300)
    values=json.loads(r.stdout)["audio"]
    if not np.allclose(values["external2"],x[:,1],atol=1e-7,rtol=0):raise ValueError("Second PWL does not match.")
    y=np.column_stack((values["out1"],values["out2"]))
    if y.shape!=x.shape or not np.isfinite(y).all():raise ValueError("Incomplete transient.")
    return y
def metrics(candidate,reference):
    # Compare same finite segment, aligned by frozen 64 external samples.
    diff=candidate[DELAY:]-reference[:-DELAY]
    relative=candidate[DELAY:]-(reference[:-DELAY]-reference[0])
    return {"raw_peak_error_v":np.max(abs(diff),axis=0).tolist(),"raw_rms_error_v":np.sqrt(np.mean(diff**2,axis=0)).tolist(),
            "baseline_subtracted_peak_error_v":np.max(abs(relative),axis=0).tolist(),
            "reference_initial_v":reference[0].tolist(),"reference_peak_v":np.max(abs(reference[:-DELAY]),axis=0).tolist()}
def measure(directory,model_path):
    switch_review(directory);model=translate_linear_poly(model_bytes(model_path,TL074_SHA))
    x=stimulus();b=bank();rows=[]
    for p in b["profiles"]:
        q=p["Q_resistance_fraction"];target=reference(model,q,x)
        with native_executable(p["source"],BASE*FACTOR,harness=b["harness"]) as (exe,identity):
            witness=qualify(exe,identity,p);native=native_render(exe,x)
        js=js_render(js_compile(p["source"]),x)
        rows.append({"Q_resistance_fraction":q,"compiler_qualification":witness,"analog_trace_sha256":trace(target),
                     "native_trace_sha256":trace(native),"JS_trace_sha256":trace(js),
                     "native":metrics(native,target),"JS":metrics(js,target)})
    return {"scope":"measured_startup_burst_transient_diagnostic_different_PWL_and_FIR_reconstruction",
            "model_sha256":TL074_SHA,"frames":FRAMES,"sample_rate":BASE,"delay_samples":DELAY,"input_sha256":trace(x),
            "input_carriers_hz":[730,2110],"rows":rows,"transient_qualified":False,
            "whole_circuit_DSP_qualified":False,"short_settle_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--directory",type=Path,required=True);a.add_argument("--tl074",type=Path,required=True);p=a.parse_args()
    print(json.dumps(measure(p.directory,p.tl074),sort_keys=True,separators=(",",":"),allow_nan=False))
