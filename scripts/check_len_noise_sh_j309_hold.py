"""Conditional off-state feedthrough, not physical hold-leakage qualification."""
import argparse,itertools,json,subprocess,sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from circuit2dsp.spice_runtime import load_spice
from scripts.check_len_noise_sh_j309 import audit,source_models,numeric,PDF_SHA
from scripts.check_len_noise_sh_j309_acquire import CAP,AMPLITUDES
TIMES_US=(9.,11.,20.,49.,50.,50.5,51.,55.,60.,80.,100.)
BASE_US=49.
PROBE_US=(50.5,51.,55.,60.,80.,100.)
STEP=50e-9
DURATION=100e-6
LIMIT=2e-6

def deck(name,params,amplitude,wrong=False):
    model=" ".join(k+"="+("0"if wrong and k in ("CGD","CGS")else v)for k,v in params.items()if k!="MFG")
    return "\n".join(["Conditional J309 hold feedthrough original C15",
        f"Vsource src 0 PWL(0 0 50u 0 51u {amplitude:.17g} 100u {amplitude:.17g})",
        "Vgate gate src PWL(0 0 10u 0 11u -5 100u -5)","Jtest hold gate src "+name,
        f"C15 hold 0 {CAP:.17g}",f".model {name} njf ({model})",
        ".options gmin=102f reltol=1e-8 abstol=1e-14 vntol=1e-10",".temp 27",".end",""])

def charge(vdg,p):
    c=numeric(p["CGD"]);pb=numeric(p["PB"])
    if vdg<0:raise ValueError("Only reverse-biased gate junction charge supported")
    return 2*c*pb*(np.sqrt(1+vdg/pb)-1)

def independent(h0,g0,g,p):
    q0=charge(h0-g0,p)
    def balance(h):return CAP*(h-h0)+charge(h-g,p)-q0
    lo,hi=h0-.01,h0+.01
    if not (balance(lo)<0<balance(hi)):raise ValueError("Independent charge root not bracketed")
    for _ in range(48):
        mid=(lo+hi)/2
        if balance(mid)>0:hi=mid
        else:lo=mid
    return (lo+hi)/2

def worker(data):
    lib=load_spice();lib.ngSpice_Init(*([None]*7))
    def cmd(x):
        if lib.ngSpice_Command(x.encode()):raise RuntimeError("Native conditional hold command failed")
    with TemporaryDirectory() as tmp:
        p=Path(tmp);(p/"in.cir").write_text(data);out=p/"out.txt"
        cmd(f"source {p/'in.cir'}");cmd("set numdgt=16");cmd("unset wr_singlescale")
        cmd(f"tran {STEP:.17g} {DURATION:.17g} 0 {STEP:.17g}")
        cmd(f"wrdata {out} v(src) v(gate) v(hold)")
        a=np.loadtxt(out)
    if a.ndim!=2 or a.shape[1]!=6 or not np.isfinite(a).all()or not np.all(np.diff(a[:,0])>0)or a[0,0]>0 or a[-1,0]<DURATION-1e-12:
        raise ValueError("Incomplete actual hold trace")
    if not np.array_equal(a[:,0],a[:,2])or not np.array_equal(a[:,0],a[:,4]):raise ValueError("Trace grids differ")
    t=np.asarray(TIMES_US)*1e-6
    return {"samples":[np.interp(t,a[:,0],a[:,i]).tolist()for i in(1,3,5)],
            "trace_sha256":sha256(a.astype("<f8").tobytes()).hexdigest(),"trace_points":len(a)}

def run(data):
    r=subprocess.run([sys.executable,"-m","scripts.check_len_noise_sh_j309_hold","--worker"],input=json.dumps(data),capture_output=True,text=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(r.stdout)

def measure(directory,pdf):
    audit(directory);models=source_models(pdf);rows=[];release=[]
    for name,amp in itertools.product(models,AMPLITUDES):
        p=models[name];o=run(deck(name,p,amp));src,g,hold=o["samples"];i=TIMES_US.index(BASE_US)
        if any(abs(g[k]-src[k]+5)>1e-9 for k,t in enumerate(TIMES_US)if t>=11.)or any(abs(src[k]-amp*min(1.,max(0.,t-50)))>1e-9 for k,t in enumerate(TIMES_US)):
            raise ValueError("Forced source/gate waveform mismatch")
        h0,g0=hold[i],g[i]
        release.append({"model":name,"source_step_V":amp,"pre_gate_off_V":hold[0],"post_gate_off_V":h0,"observed_release_delta_V":h0-hold[0],"trace_sha256":o["trace_sha256"]})
        for t in PROBE_US:
            k=TIMES_US.index(t);w=independent(h0,g0,g[k],p);e=abs(hold[k]-w)
            rows.append({"model":name,"source_step_V":amp,"time_us":t,"actual_feedthrough_delta_V":hold[k]-h0,
                        "independent_increment_V":w-h0,"absolute_error_V":e,"pass":e<=LIMIT,
                        "actual_trace_sha256":o["trace_sha256"],"trace_points":o["trace_points"]})
    p=models["J309-M"];o=run(deck("J309-M",p,.1,True));h=o["samples"][2];g=o["samples"][1];i=TIMES_US.index(BASE_US);k=TIMES_US.index(55.)
    neg=abs((h[k]-h[i])-(independent(h[i],g[i],g[k],p)-h[i]))
    if neg<=LIMIT or not all(r["pass"]for r in rows):raise ValueError("Off-state feedthrough comparison or negative control failed")
    return {"scope":"conditional_J309_off_state_incremental_gate_capacitance_feedthrough",
            "manufacturer_pdf_sha256":PDF_SHA,"original_hold_C_F":CAP,"forced_off_VGS_V":-5.,
            "independent_baseline_is_observed_after_gate_release":True,"actual_release_observations_not_independently_qualified":release,
            "limit_V":LIMIT,"rows":rows,"observations":len(rows),"passes":sum(r["pass"]for r in rows),
            "zero_gate_capacitance_negative_delta_V":neg,"actual_gate_driver_qualified":False,
            "actual_downstream_loading_and_leakage_qualified":False,"physical_hold_time_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--pdf",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:print(json.dumps(worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.pdf:print(json.dumps(measure(a.directory,a.pdf),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require exact original directory and manufacturer PDF")
