"""Four actual source capacitors under conditional generic clip laws."""
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np
from scipy.integrate import solve_ivp
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc114_loaded_ladder import NODES,BANDS,DIODES,RESISTORS,reference as dc_reference
RATE=48000
FRAMES=1536
CAP=100e-9
LIMIT=1e-4
def stimulus(amplitude):
    knots=(0,48,384,432,768,816,1152,FRAMES-1)
    return np.interp(np.arange(FRAMES),knots,(0,amplitude,amplitude,-amplitude,-amplitude,0,0,0))
def band(x,lo,hi,vf,rd):
    for up,dn in ((False,False),(True,False),(False,True),(True,True)):
        b=(x/10000+up*(hi+vf)/rd+dn*(lo-vf)/rd)/(1/10000+(up+dn)/rd)
        if (b-hi-vf>=-1e-12 if up else b-hi-vf<=1e-12) and (lo-b-vf>=-1e-12 if dn else lo-b-vf<=1e-12):return b
    raise ValueError("No consistent band current")
def nodes(br,taps,x,vf,rd):
    d={"pf":br,"nf":-br,"0":0.,"input":x}|dict(zip(NODES[:4],taps))
    for lo,hi,b in BANDS:d[b]=band(x,d[lo],d[hi],vf,rd)
    return d
def derivative(d,vf,rd):
    currents={n:0. for n in NODES[:4]}
    def stamp(n,m,i):
        if n in currents:currents[n]-=i
        if m in currents:currents[m]+=i
    for n,m,r in RESISTORS:stamp(n,m,(d[n]-d[m])/r)
    for n,m in DIODES:stamp(n,m,max(0.,(d[n]-d[m]-vf)/rd))
    return np.array(list(currents.values()))/CAP
def wanted(br,x,vf,rd):
    times=np.arange(len(x))/RATE
    initial,_=dc_reference(br,x[0],vf,rd)
    sol=solve_ivp(lambda t,y:derivative(nodes(br,y,np.interp(t,times,x),vf,rd),vf,rd),
                  (0,times[-1]),initial[:4],t_eval=times,method="DOP853",rtol=2e-10,atol=1e-11,max_step=2/RATE)
    if not sol.success:raise ValueError(sol.message)
    return np.array([[d[n]for n in NODES]for d in (nodes(br,row,v,vf,rd)for row,v in zip(sol.y.T,x))])
def measured(br,x,vf,rd):
    lines=["BMC114 loaded ladder capacitors conditional generic diodes",f"Vpf pf 0 {br}",f"Vnf nf 0 {-br}","Vin in 0 PWL("]
    lines += [f"+ {i/RATE:.16g} {v:.16g}"for i,v in enumerate(x)]
    lines += ["+ )"]
    lines += [f"R{i} {'in' if n=='input' else n} {m} {r}"for i,(n,m,r)in enumerate(RESISTORS)]
    lines += [f"B{i} {n} {m} I=max((v({n},{m})-{vf})/{rd},0)"for i,(n,m)in enumerate(DIODES)]
    lines += [f"C{i} {n} 0 100n"for i,n in enumerate(NODES[:4])]
    lines += [".options reltol=1e-8 abstol=1e-14 vntol=1e-10",".end",""]
    request={"deck":"\n".join(lines),"stimulus":x.tolist(),"sample_rate":RATE,"probes":list(NODES),"sweep":False}
    p=subprocess.run([sys.executable,"-m","scripts.spice_transient_worker"],input=json.dumps(request),
                     text=True,capture_output=True,check=True,cwd=ROOT,timeout=180)
    a=json.loads(p.stdout)["audio"];y=np.column_stack([a[n]for n in NODES])
    if y.shape!=(len(x),len(NODES)) or not np.isfinite(y).all():raise ValueError("Incomplete transient")
    return y
def measure():
    rows=[]
    for br,amp,(vf,rd) in itertools.product((1.,3.),(1.,6.),((.2,20.),(.35,100.))):
        x=stimulus(amp);w=wanted(br,x,vf,rd);a=measured(br,x,vf,rd)
        error=float(np.max(abs(w-a)));t=a[:,:4];ordered=(br>=t[:,0])&(t[:,0]>=t[:,1])&(t[:,1]>=0)&(0>=t[:,2])&(t[:,2]>=t[:,3])&(t[:,3]>=-br)
        rows.append({"forced_break_v":br,"imposed_amplitude_v":amp,"generic_forward_v":vf,"generic_series_ohm":rd,
                     "max_error_v":error,"numeric_pass":error<=LIMIT,"unordered_samples":int(np.count_nonzero(~ordered)),
                     "max_tap_excursion_v":float(np.max(abs(t))),"trace_sha256":sha256(a.astype("<f8").tobytes()).hexdigest()})
    return {"scope":"BMC114_source_ladder_caps_with_forced_break_and_generic_piecewise_linear_clip_laws",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"rate_hz":RATE,"frames_per_case":FRAMES,"limit_v":LIMIT,
        "actual_1N60P_dynamic_junction_and_TL074_output_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
