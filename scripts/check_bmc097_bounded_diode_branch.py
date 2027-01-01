"""Self-consistent active/bypass load-line interpolation with explicit graph-domain refusals."""
import argparse
import bisect
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_len_mixer2_detector_evidence import diode_graph
from scripts.check_super_vcas_slider_cv import segment
from scripts import check_len_lfo_analog_threshold as worker

PRIOR="a15241b00abd692311fbf3a900cc2525a737b32d3dd14e0f29f611255bd91641"
GRAPH="addd05f9e1d5b9eaaf718f719a6a691ab4ec45350ff6e92ec6617f8948b32887"
INPUTS=(-5.,-1.,-.5,-.1,-.05,-.01,0.,.01,.05,.1,.5,1.,5.)
SOURCE_R=(0.,1000.)
LOADS=(10000.,100000.)
PROBES=("minus","raw","rect","out","i(vgraph)")
A=1e9
V_LIMIT=1e-7
I_LIMIT=1e-11


def oracle(sign,v,rs,load,graph):
    if v==0:return {"status":"refused_zero_branch"}
    active=sign*v<0
    rect=-v*100000/(100000+rs)if active else 0.
    current=abs(rect)*(1/100000+1/(1000+load))if active else abs(v)/(100000+rs)
    grid=[g["current_a"]for g in graph]
    if current<grid[0]:return {"status":"refused_below_graph","required_current_a":current}
    if current>grid[-1]:return {"status":"refused_above_graph","required_current_a":current}
    index=min(bisect.bisect_right(grid,current)-1,len(grid)-2)
    lo,hi=graph[index:index+2]
    f=(current-lo["current_a"])/(hi["current_a"]-lo["current_a"])
    vf=lo["typical_forward_v"]+f*(hi["typical_forward_v"]-lo["typical_forward_v"])
    raw=rect+sign*vf if active else -sign*vf
    return {"status":"active"if active else "bypass","required_current_a":current,
            "segment":index,"interpolated_forward_v":vf,
            "expected":[0.,raw,rect,rect*load/(1000+load),current]}


def deck(sign,v,rs,load,graph,answer,*,mutant=False):
    active=answer["status"]=="active"
    lo,hi=graph[answer["segment"]:answer["segment"]+2]
    r=(hi["typical_forward_v"]-lo["typical_forward_v"])/(hi["current_a"]-lo["current_a"])
    offset=lo["typical_forward_v"]-r*lo["current_a"]
    if active:
        anode,cathode=("raw","rect")if sign>0 else ("rect","raw")
    else:
        anode,cathode=("minus","raw")if sign>0 else ("raw","minus")
    return ["Conditional self-consistent graph segment precision rectifier",
            f"Vstim stim 0 {v:.17g}",segment("source","stim","input",rs),
            "Rin input minus 100k",f"Eamp raw 0 0 minus {A:.17g}",
            "Rfb "+("raw"if mutant else"rect")+" minus 100k",
            "Rseries rect out 1k",f"Rload out 0 {load:.17g}",
            f"Rgraph {anode} dnode {r:.17g}",f"Vgraph dnode {cathode} {offset:.17g}",
            ".op",".end"]


def run(lines):
    p=subprocess.run([sys.executable,"-m","scripts.check_bmc097_bounded_diode_branch","--worker"],
                     input=json.dumps(lines),text=True,capture_output=True,cwd=ROOT,check=True,timeout=30)
    return json.loads(p.stdout)["values"]


def measure(diode):
    for name,digest in(("bmc097-forced-rectifier-725.json",PRIOR),("len-mixer2-detector-evidence-261.json",GRAPH)):
        if sha256((ROOT/"database/source-revision-audits"/name).read_bytes()).hexdigest()!=digest:
            raise ValueError("Prior receipt differs")
    graph=diode_graph(diode)
    prior=json.loads((ROOT/"database/source-revision-audits/len-mixer2-detector-evidence-261.json").read_bytes())
    if graph!=prior["diode_family_typical_low_current_graph"]:raise ValueError("Exact graph differs")
    rows=[]
    for sign,v,rs,load in itertools.product((-1,1),INPUTS,SOURCE_R,LOADS):
        a=oracle(sign,v,rs,load,graph)
        row={"desired_sign":sign,"input_v":v,"source_resistance_ohm":rs,"load_ohm":load,**a}
        if a["status"]in("active","bypass"):
            actual=run(deck(sign,v,rs,load,graph,a));want=a["expected"]
            lo,hi=graph[a["segment"]:a["segment"]+2]
            inside=lo["current_a"]-I_LIMIT<=actual[-1]<=hi["current_a"]+I_LIMIT
            ve=max(abs(x-y)for x,y in zip(actual[:-1],want[:-1]));ie=abs(actual[-1]-want[-1])
            row.update(actual=actual,max_error_v=ve,current_error_a=ie,within_segment=inside,
                       numeric_pass=inside and ve<=V_LIMIT and ie<=I_LIMIT)
        rows.append(row)
    mutants={}
    for sign in(-1,1):
        v=-sign;a=oracle(sign,v,1000.,100000.,graph)
        actual=run(deck(sign,v,1000.,100000.,graph,a,mutant=True))
        error=abs(actual[3]-a["expected"][3])
        if error<=V_LIMIT:raise ValueError("Pre-diode feedback mutant escaped")
        mutants[str(sign)]=error
    active=[r for r in rows if "numeric_pass"in r]
    return {"scope":"BMC097_bounded_family_typical_self_consistent_rectifier_branch",
            "prior_receipt_sha256":PRIOR,"graph_receipt_sha256":GRAPH,
            "temperature_c":25,"opposite_diode_forced_inactive":True,"hypothetical_amplifier_gain":A,
            "voltage_limit_v":V_LIMIT,"current_limit_a":I_LIMIT,"rows":rows,
            "interpolated":len(active),"passes":sum(r["numeric_pass"]for r in active),
            "below_domain_refused":sum(r["status"]=="refused_below_graph"for r in rows),
            "above_domain_refused":sum(r["status"]=="refused_above_graph"for r in rows),
            "zero_refused":sum(r["status"]=="refused_zero_branch"for r in rows),
            "pre_diode_feedback_mutants_v":mutants,
            "actual_reverse_leakage_and_zero_crossing_qualified":False,
            "actual_fitted_diode_and_opamp_qualified":False,"whole_circuit_DSP_qualified":False,
            "physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--worker",action="store_true");p.add_argument("--diode",type=Path)
    a=p.parse_args()
    if a.worker:
        worker.PROBES=PROBES;print(json.dumps(worker.worker(json.load(sys.stdin)),allow_nan=False))
    else:
        if a.diode is None:p.error("--diode required")
        print(json.dumps(measure(a.diode),sort_keys=True,separators=(",",":"),allow_nan=False))
