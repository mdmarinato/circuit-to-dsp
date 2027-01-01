"""Joined forced-break transient, including source capacitors and output law."""
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc114_ladder_transient import RATE,FRAMES,stimulus,wanted,NODES
from scripts.check_bmc114_joined_dc import deck
from scripts.check_bmc114_mixer_finite import finite
from scripts.check_bmc114_zener_feedback import ref as final_ref
LIMIT=1e-3
PROBES=(*NODES,"mixminus","mixplus","mixout","minus","amp","out")
CONTROLS=((.5,)*5,(0.,.25,.5,.75,1.))
def ref(br,x,f,load):
    ladder=wanted(br,x,.2,20.)
    rows=[]
    for row in ladder:
        m=finite(f,row[4:])
        o=final_ref(m[2],.6,40.,load)
        rows.append([*row,*m[:3],*o])
    return np.array(rows)
def actual(br,x,f,load):
    raw=deck(br,0.,f,load)
    lines=[raw[0],"Vin in 0 PWL("]
    lines += [f"+ {i/RATE:.16g} {v:.16g}"for i,v in enumerate(x)]
    lines += ["+ )"]
    for line in raw[1:-2]:
        if line.startswith("Vinput "):continue
        lines.append(" ".join("in" if t=="input"else t for t in line.split()))
    lines += [f"C{i} {n} 0 100n"for i,n in enumerate(NODES[:4])]
    lines += [".options reltol=1e-8 abstol=1e-14 vntol=1e-10",".end",""]
    request={"deck":"\n".join(lines),"stimulus":x.tolist(),"sample_rate":RATE,"probes":list(PROBES),"sweep":False}
    p=subprocess.run([sys.executable,"-m","scripts.spice_transient_worker"],input=json.dumps(request),
                     text=True,capture_output=True,check=True,cwd=ROOT,timeout=180)
    r=json.loads(p.stdout)["audio"];a=np.column_stack([r[n]for n in PROBES])
    if a.shape!=(len(x),len(PROBES)) or not np.isfinite(a).all():raise ValueError("Incomplete joined transient")
    return a
def measure():
    rows=[]
    for br,amp,f in itertools.product((1.,3.),(1.,6.),CONTROLS):
        x=stimulus(amp);w=ref(br,x,f,100000.);a=actual(br,x,f,100000.)
        err=float(np.max(abs(a-w)))
        t=a[:,:4];ordered=(br>=t[:,0])&(t[:,0]>=t[:,1])&(t[:,1]>=0)&(0>=t[:,2])&(t[:,2]>=t[:,3])&(t[:,3]>=-br)
        rows.append({"forced_break_v":br,"imposed_input_amplitude_v":amp,"electrical_fractions_from_pin1":f,"imposed_load_ohm":100000.,
            "max_error_v":err,"numeric_pass":err<=LIMIT,"output_max_error_v":float(np.max(abs(a[:,-1]-w[:,-1]))),
            "unordered_samples":int(np.count_nonzero(~ordered)),"mixer_rail_refusal_samples":int(np.count_nonzero(abs(a[:,11])>=12)),
            "output_boundary_refusal_samples":int(np.count_nonzero(abs(a[:,-1])>5.1)),
            "trace_sha256":sha256(a.astype("<f8").tobytes()).hexdigest()})
    return {"scope":"BMC114_joined_four_state_generic_diode_transient_conditional_ideal_buffers",
        "rows":rows,"passes":sum(q["numeric_pass"]for q in rows),"rate_hz":RATE,"frames_per_case":FRAMES,"limit_v":LIMIT,
        "actual_break_drive_and_physical_diodes_opamps_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
