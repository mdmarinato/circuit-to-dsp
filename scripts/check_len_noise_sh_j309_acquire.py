"""Conditional actual J309 acquisition of original 10 nF hold capacitor."""
import argparse,itertools,json,subprocess,sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from circuit2dsp.spice_runtime import load_spice
from scripts.check_len_noise_sh_intake import pinned,inventory
from scripts.check_len_noise_sh_j309 import audit,source_models,numeric,PDF_SHA
CAP=10e-9
AMPLITUDES=(-.1,.1)
TIMES_US=(.5,1,1.25,1.5,2,2.25,2.5,3,4,5,10,20)
LIMIT=.0005
STEP=20e-9
DURATION=20e-6

def deck(name,params,amplitude,wrong=False):
    model=" ".join(k+"="+v for k,v in params.items()if k!="MFG")
    return "\n".join(["Conditional J309 acquisition source forced; no actual trigger",
        f"Vsource src 0 PWL(0 0 1u 0 2u {amplitude:.17g} 20u {amplitude:.17g})",
        "Vgate gate src 0","Jtest hold gate src "+name,
        f"C15 hold 0 {2*CAP if wrong else CAP:.17g}",f".model {name} njf ({model})",
        ".options gmin=102f reltol=1e-8 abstol=1e-14 vntol=1e-10",".temp 27",".end",""])

def stimulus(t,a):
    return a*min(1.,max(0.,(t-1e-6)/1e-6))

def independent(params,amplitude):
    beta=numeric(params["BETA"]);l=numeric(params["LAMBDA"]);vto=numeric(params["VTO"])
    def rate(t,y):
        src=stimulus(t,amplitude);hold=float(y);d=abs(src-hold);vgs=src-min(src,hold)
        vov=vgs-vto;core=vov*vov if d>=vov else d*(2*vov-d)
        current=(1 if src>=hold else -1)*beta*core*(1+l*d)
        return current/CAP
    current=0.;t=0.;values=[]
    for target in (us*1e-6 for us in TIMES_US):
        count=max(1,int(np.ceil((target-t)/STEP)))
        h=(target-t)/count
        for k in range(count):
            t0=t+k*h
            a=rate(t0,current);b=rate(t0+h/2,current+h*a/2)
            c=rate(t0+h/2,current+h*b/2);d=rate(t0+h,current+h*c)
            current+=h*(a+2*b+2*c+d)/6
        t=target;values.append(current)
    if not np.isfinite(values).all():raise ValueError("Independent acquisition integration refused")
    return np.asarray(values)

def worker(data):
    lib=load_spice();lib.ngSpice_Init(*([None]*7))
    def cmd(x):
        if lib.ngSpice_Command(x.encode()):raise RuntimeError("Native acquisition command failed")
    with TemporaryDirectory() as tmp:
        p=Path(tmp);(p/"in.cir").write_text(data);out=p/"out.txt"
        cmd(f"source {p/'in.cir'}");cmd("set numdgt=16");cmd("unset wr_singlescale")
        cmd(f"tran {STEP:.17g} {DURATION:.17g} 0 {STEP:.17g}")
        cmd(f"wrdata {out} v(src) v(gate) v(hold)")
        a=np.loadtxt(out)
    if a.ndim!=2 or a.shape[1]!=6 or not np.isfinite(a).all()or not np.all(np.diff(a[:,0])>0)or a[0,0]>0 or a[-1,0]<DURATION-1e-12:
        raise ValueError("Incomplete actual acquisition trace")
    if not np.array_equal(a[:,0],a[:,2])or not np.array_equal(a[:,0],a[:,4]):raise ValueError("Trace grids differ")
    t=np.asarray(TIMES_US)*1e-6
    return {"actual_samples":[np.interp(t,a[:,0],a[:,i]).tolist()for i in(1,3,5)],
            "trace_sha256":sha256(a.astype("<f8").tobytes()).hexdigest(),"trace_points":len(a)}

def run(data):
    r=subprocess.run([sys.executable,"-m","scripts.check_len_noise_sh_j309_acquire","--worker"],input=json.dumps(data),capture_output=True,text=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(r.stdout)

def measure(directory,pdf):
    audit(directory);parts=inventory(pinned(directory))["rows"]
    if next(x["value"]for x in parts if x["reference"]=="C15")!="10N":raise ValueError("Original hold capacitor differs")
    models=source_models(pdf);rows=[]
    for name,amplitude in itertools.product(models,AMPLITUDES):
        p=models[name];o=run(deck(name,p,amplitude));src,gate,hold=o["actual_samples"];want=independent(p,amplitude)
        if not np.allclose(src,[stimulus(t*1e-6,amplitude)for t in TIMES_US],rtol=0,atol=1e-9)or not np.allclose(src,gate,rtol=0,atol=1e-9):
            raise ValueError("Forced source/gate waveform mismatch")
        for t,v,w in zip(TIMES_US,hold,want):
            e=float(abs(v-w));rows.append({"model":name,"source_step_V":amplitude,"time_us":t,"actual_hold_V":v,"independent_channel_V":float(w),"absolute_error_V":e,"pass":e<=LIMIT,
                            "actual_trace_sha256":o["trace_sha256"],"trace_points":o["trace_points"]})
    p=models["J309-M"];wrong=run(deck("J309-M",p,.1,True))["actual_samples"][2]
    neg=float(max(abs(np.asarray(wrong)-independent(p,.1))))
    if not all(r["pass"]for r in rows)or neg<=LIMIT:raise ValueError("Acquisition comparison or negative control failed")
    return {"scope":"conditional_manufacturer_J309_original_hold_capacitor_acquisition_only","manufacturer_pdf_sha256":PDF_SHA,
            "forced_gate_relative_to_source_V":0,"omitted_original_gate_diode_bias_network":True,
            "hold_C_F":CAP,"limit_V":LIMIT,"rows":rows,"observations":len(rows),"passes":sum(r["pass"]for r in rows),
            "wrong_C15_times_two_max_error_V":neg,"actual_trigger_and_hold_leakage_qualified":False,
            "actual_downstream_TL074_loading_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path);p.add_argument("--pdf",type=Path);p.add_argument("--worker",action="store_true");a=p.parse_args()
    if a.worker:print(json.dumps(worker(json.load(sys.stdin)),allow_nan=False))
    elif a.directory and a.pdf:print(json.dumps(measure(a.directory,a.pdf),sort_keys=True,separators=(",",":"),allow_nan=False))
    else:p.error("Require exact original directory and manufacturer PDF")
