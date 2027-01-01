"""Fixed conditional full visible BMC032 signal: actual Vult hosts and SPICE."""
import argparse
import json
import subprocess
import sys
import tempfile
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc032_intake import pinned
from scripts.check_bmc032_core_transient import RATE,FRAMES,stimulus,reference
from scripts.check_bmc032_core_vult import coefficients
from scripts.check_bmc032_complete_signal_ac import deck
from scripts.check_bmc032_blend_dc import reference as blend_reference
from scripts.check_ideal_hp_loop_runtime import JS,CPP,expression
from scripts.spice_decks import diode_probes
CASES=(((.01,.01),.0,False,.25,1000.,10000.,"pulse"),
       ((.01,.01),.5,True,.75,0.,100000.,"multitone"),
       ((.25,.9),.0,True,.5,1000.,10000.,"multitone"),
       ((.25,.9),.5,False,.5,0.,100000.,"pulse"),
       ((.5,.4),1.,True,0.,1000.,10000.,"pulse"),
       ((.5,.4),.0,False,1.,0.,100000.,"multitone"))
LIMIT=2e-5
PROBES=("dry","bp","lp","out")
def source(case):
    pair,res,inv,blend,rs,load,_=case
    m,p,c,alpha,beta=coefficients(pair,res);drygain=-100000/(100000+rs)
    dry_out=blend_reference(inv,blend,1.,0.,load)[3]
    bp_out=blend_reference(inv,blend,0.,1.,load)[3]
    lines=["// Fixed conditional visible BMC032 signal model.","fun route(input:real) {","  mem bp;","  mem lp;","  mem prior;",
           f"  val dry=({drygain:.17e})*input;"]
    for i,n in enumerate(("nb","nl")):lines.append("  val "+n+"="+expression([*m[i],p[i],c[i]],["bp","lp","prior","dry"])+";")
    lines += ["  bp=nb;","  lp=nl;","  prior=dry;",f"  val out=({dry_out:.17e})*dry+({bp_out:.17e})*nb;",
              "  return (dry,nb,nl,out);","}","fun process(x:real):real { val (a,b,c,d)=route(x); return d; }",
              "fun noteOn(note:int,velocity:int,channel:int) {}","fun noteOff(note:int,channel:int) {}","fun controlChange(control:int,value:int,channel:int) {}"]
    return "\n".join(lines)+"\n"
def hosts(case,x):
    compiler=ROOT/"node_modules/.bin/vultc";s=source(case)
    with tempfile.TemporaryDirectory()as td:
        p=Path(td);(p/"Circuit.vult").write_text(s);js=subprocess.check_output([compiler,"-jscode",p/"Circuit.vult"],text=True,timeout=30)
        j=np.asarray(json.loads(subprocess.check_output(["node","-e",JS],input=json.dumps({"js":js,"x":x.tolist()}).encode(),timeout=30)))
        subprocess.run([compiler,"-ccode","-o","circuit","Circuit.vult"],cwd=p,check=True,capture_output=True,timeout=30)
        (p/"host.cpp").write_text(CPP);subprocess.run(["c++","-O2","-std=c++17","-ffp-contract=off","-I",str(ROOT/"plugins"),"circuit.cpp","host.cpp","-o","host"],cwd=p,check=True,capture_output=True,timeout=30)
        payload="".join(f"{v:.17g}\n"for v in x).encode();raw=subprocess.check_output([p/"host"],input=payload,timeout=30)
        if raw!=subprocess.check_output([p/"host"],input=payload,timeout=30):raise ValueError("Native replay differs")
        c=np.asarray([[float(v)for v in line.split()]for line in raw.decode().splitlines()])
    if j.shape!=(FRAMES,4)or c.shape!=j.shape or not np.isfinite(j).all()or not np.isfinite(c).all():raise ValueError("Incomplete host output")
    return s,j,c
def ideal(case,x):
    pair,res,inv,blend,rs,load,_=case;dry=x*(-100000/(100000+rs));core=reference(pair,res,dry);bp=core[:,2];lp=core[:,3]
    out=blend_reference(inv,blend,1.,0.,load)[3]*dry+blend_reference(inv,blend,0.,1.,load)[3]*bp
    return np.column_stack((dry,bp,lp,out))
def spice(case,x):
    pair,res,inv,blend,rs,load,_=case;lines=deck(pair,res,inv,blend,rs,load).splitlines()
    new="\n".join([".netlist","Esource src 0 in 0 1",*[s for s in lines if s and s not in (".netlist",".end")and not s.startswith("Vsource ")],".end",""])
    _,_,a=diode_probes(new,x,RATE,PROBES,sweep=False)
    return np.column_stack([a[p]for p in PROBES])
def measure(directory):
    d=pinned(directory);rows=[]
    for case in CASES:
        x=stimulus(case[-1]);want=ideal(case,x);s,j,c=hosts(case,x);sp=spice(case,x)
        errors=[float(np.max(abs(a-want)))for a in (j,c,sp)];host_sp=[float(np.max(abs(a-sp)))for a in (j,c)]
        rows.append({"case":case,"frames":FRAMES,"source_sha256":sha256(s.encode()).hexdigest(),
                     "js_trace_sha256":sha256(j.astype("<f8").tobytes()).hexdigest(),"native_trace_sha256":sha256(c.astype("<f8").tobytes()).hexdigest(),
                     "spice_trace_sha256":sha256(sp.astype("<f8").tobytes()).hexdigest(),"js_ideal_error_v":errors[0],
                     "native_ideal_error_v":errors[1],"spice_ideal_error_v":errors[2],"js_spice_error_v":host_sp[0],"native_spice_error_v":host_sp[1],
                     "all_pass":max(*errors,*host_sp)<=LIMIT})
    return {"scope":"BMC032_fixed_conditional_visible_signal_path_Vult_JS_native_and_ngspice_transient",
            "original_source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"rows":rows,"rate_hz":RATE,"frames_per_case":FRAMES,
            "limit_v":LIMIT,"passes":sum(q["all_pass"]for q in rows),"actual_native_graph_or_plugin_or_hardware_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True)
    print(json.dumps(measure(p.parse_args().directory),sort_keys=True,separators=(",",":"),allow_nan=False))
