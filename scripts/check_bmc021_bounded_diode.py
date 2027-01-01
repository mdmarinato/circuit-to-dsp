"""Bounded typical 1N4148 family segment with exact finite-gain load line."""
import argparse
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc021_intake import pinned
from scripts.check_bmc021_finite_rectifier import oracle
from scripts.check_bmc097_bounded_diode_branch import GRAPH
from scripts.check_len_mixer2_detector_evidence import diode_graph
from scripts.check_bmc021_forced_rectifier import A
INPUTS=(-9.,-5.,-2.,-1.,-.5,-.1,-.05,-.01,0.,.01,.05,.1,.5,1.,2.,5.,9.)
PROBES=("rectminus","raw","rect","combminus","combine","i(vgraph)")
VLIMIT=1e-8
ILIMIT=1e-12

def candidate(v,graph):
    if v==0:return {"status":"refused_zero_branch"}
    _,c0=oracle(v,0.);_,c1=oracle(v,1.)
    slope=c1-c0;answers=[]
    for i,(low,high)in enumerate(zip(graph,graph[1:])):
        resistance=(high["typical_forward_v"]-low["typical_forward_v"])/(high["current_a"]-low["current_a"])
        offset=low["typical_forward_v"]-resistance*low["current_a"]
        drop=(offset+resistance*c0)/(1-resistance*slope)
        want,current=oracle(v,drop)
        if low["current_a"]<=current<=high["current_a"]:
            answers.append({"status":"active"if v<0 else"bypass","segment":i,"drop_v":drop,"current_a":current,
                            "resistance_ohm":resistance,"offset_v":offset,"expected":[*want,current]})
    if len(answers)!=1:
        return {"status":"refused_no_unique_graph_segment","zero_drop_current_a":c0,"candidate_segments":len(answers)}
    return answers[0]

def deck(v,a):
    anode,cathode=("raw","rect")if v<0 else ("rectminus","raw")
    return ["BMC021 graph bounded forced branch",
            f"Vinput sum 0 {v}","Rrect sum rectminus 100k","Rrectfb rect rectminus 100k",
            f"Erect raw 0 0 rectminus {A}",f"Rgraph {anode} dnode {a['resistance_ohm']}",
            f"Vgraph dnode {cathode} {a['offset_v']}","Rcombrect rect combminus 100k",
            "Rcombdirect sum combminus 200k","Rcombfb combine combminus 200k",
            f"Ecomb combine 0 0 combminus {A}",".op",".end"]
def run(lines):
    code="import json,sys;from scripts import check_len_lfo_analog_threshold as w;w.PROBES="+repr(PROBES)+";print(json.dumps(w.worker(json.load(sys.stdin)),allow_nan=False))"
    p=subprocess.run([sys.executable,"-c",code],input=json.dumps(lines),text=True,cwd=ROOT,capture_output=True,check=True,timeout=30)
    return json.loads(p.stdout)["values"]

def measure(directory,diode):
    d=pinned(directory)
    raw=(ROOT/"database/source-revision-audits/len-mixer2-detector-evidence-261.json").read_bytes()
    if sha256(raw).hexdigest()!=GRAPH:raise ValueError("Prior manufacturer graph evidence differs")
    prior=json.loads(raw)
    if sha256(Path(diode).read_bytes()).hexdigest()!=prior["diode_sha256"]:raise ValueError("Original manufacturer PDF differs")
    graph=diode_graph(diode)
    if graph!=prior["diode_family_typical_low_current_graph"]:raise ValueError("Typical graph replay differs")
    rows=[]
    for v in INPUTS:
        ans=candidate(v,graph);row={"forced_input_v":v,**ans}
        if ans["status"]in ("active","bypass"):
            actual=run(deck(v,ans));want=ans["expected"];lo,hi=graph[ans["segment"]:ans["segment"]+2]
            ve=max(abs(a-b)for a,b in zip(actual[:-1],want[:-1]));ie=abs(actual[-1]-want[-1])
            inside=lo["current_a"]-ILIMIT<=actual[-1]<=hi["current_a"]+ILIMIT
            row.update(actual=actual,max_error_v=ve,current_error_a=ie,within_graph_segment=inside,numeric_pass=ve<=VLIMIT and ie<=ILIMIT and inside)
        rows.append(row)
    tested=[r for r in rows if "numeric_pass"in r]
    return {"scope":"BMC021_conditional_one_forward_diode_typical_family_graph_segment",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"manufacturer_graph_receipt_sha256":GRAPH,
            "manufacturer_PDF_sha256":prior["diode_sha256"],"manufacturer_part_candidate":prior["diode_part"],
            "rows":rows,"tested":len(tested),"passes":sum(r["numeric_pass"]for r in tested),
            "zero_refusals":sum(r["status"]=="refused_zero_branch"for r in rows),
            "no_unique_segment_refusals":sum(r["status"]=="refused_no_unique_graph_segment"for r in rows),
            "voltage_limit_v":VLIMIT,"current_limit_a":ILIMIT,"opposite_diode_forced_open":True,
            "actual_fitted_manufacturer_or_dynamic_switching_qualified":False,"whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--diode",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.diode),sort_keys=True,separators=(",",":"),allow_nan=False))
