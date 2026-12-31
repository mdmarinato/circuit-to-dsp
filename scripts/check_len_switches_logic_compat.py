"""Exact original TI logic PSpice compatibility diagnostic; no model edits."""
import argparse,ctypes,json,re,subprocess,sys
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_len_switches_logic_model import model_bytes,ZIP_SHA,MODEL_SHA
from circuit2dsp.spice_runtime import load_spice
MODES=("default_inline","ps_include","psa_inline")
def attempt(archive,mode):
    model=model_bytes(archive);s=load_spice();messages=[]
    Callback=ctypes.CFUNCTYPE(ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_void_p)
    @Callback
    def callback(raw,ident,user):
        messages.append(raw.decode(errors="replace"));return 0
    s.ngSpice_Init(callback,None,None,None,None,None,None)
    if mode not in MODES:raise ValueError("Unknown explicit compatibility mode.")
    if mode!="default_inline":s.ngSpice_Command(("set ngbehavior="+mode.split("_")[0]).encode())
    n=np.arange(64);x=np.where(((n//8)%2)==1,5.,0.);rate=1e6
    with TemporaryDirectory() as tmp:
        p=Path(tmp);path=p/"model.cir";inc=p/"vendor.cir"
        if mode=="ps_include":inc.write_text(model);body=f".include {inc}"
        else:body=model.strip()
        rows=["Exact original TI behavioral model attempt","VCC supply 0 5","VCLR clear 0 5",
              "VPRE preset 0 PWL(0 0 2u 0 3u 5 63u 5)","VIN in 0 DC 0 PWL("]
        rows += [f"+ {i/rate:.17g} {v:.17g}" for i,v in enumerate(x)]
        rows+=["+ )","XLOGIC qn in clear preset q qn supply 0 SN74HCS74",body,".end"]
        path.write_text("\n".join(rows)+"\n")
        out=p/"trace.txt"
        s.ngSpice_Command(("source "+str(path)).encode())
        s.ngSpice_Command(b"set numdgt=16")
        s.ngSpice_Command(b"tran 1u 63u 0 31.25n")
        s.ngSpice_Command(("wrdata "+str(out)+" v(in) v(q) v(qn)").encode())
        has_trace=out.is_file()
        text="\n".join(messages)
        classes={"model_type_mismatch":text.count("model type mismatch"),"missing_code_model_definition":text.count("MIF-ERROR - unable to find definition of model"),
            "circuit_not_parsed":text.count("circuit not parsed"),"missing_output_vector":text.count("no such vector"),
            "timestep_too_small":text.lower().count("timestep too small")}
        if has_trace:
            data=np.loadtxt(out)
            if data.ndim!=2 or data.shape[1]!=6 or not np.isfinite(data).all():raise ValueError("Malformed observed trace.")
            t=data[:,0]
            if t[-1]<63e-6-1e-12 or not np.all(np.diff(t)>0) or not np.allclose(np.interp(n/rate,t,data[:,1]),x,atol=1e-7,rtol=0):
                raise ValueError("Incomplete observed trace.")
            trace=np.column_stack([np.interp(n/rate,t,data[:,j]) for j in (3,5)]).tolist()
        else:trace=None
        version=re.search(r"ngspice-([0-9.]+) shared library",text)
        return {"mode":mode,"ngspice_version":version.group(1) if version else None,
                "diagnostic_classes":classes,"complete_trace":has_trace,"observed_trace":trace,
                "model_bytes_changed":False,"timing_qualified":False}
def measure(archive):
    results=[]
    for mode in MODES:
        try:
            p=subprocess.run([sys.executable,str(Path(__file__).resolve()),"--archive",str(archive),"--mode",mode],
                             capture_output=True,text=True,check=True,timeout=90)
            results.append(json.loads(p.stdout))
        except subprocess.TimeoutExpired:results.append({"mode":mode,"status":"timeout","complete_trace":False,"timing_qualified":False})
    return {"scope":"actual_original_model_PSpice_compatibility_comparison_only","archive_sha256":ZIP_SHA,"model_sha256":MODEL_SHA,
            "results":results,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--archive",type=Path,required=True);p.add_argument("--mode",choices=MODES);a=p.parse_args()
    print(json.dumps(attempt(a.archive,a.mode) if a.mode else measure(a.archive),indent=2,allow_nan=False))
