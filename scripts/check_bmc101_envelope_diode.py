"""BMC101 bounded typical 1N4148 detector DC load-line, no charging dynamics."""
import argparse
import itertools
import json
import subprocess
import sys
from hashlib import sha256
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc101_intake import pinned
from scripts.check_len_mixer2_detector_evidence import diode_graph
from scripts.check_bmc097_bounded_diode_branch import GRAPH
from scripts.check_super_vcas_slider_cv import segment
A=1e6
VLIMIT=1e-8
ILIMIT=1e-12
PROBES=("held","buffer","out","i(vgraph)")
FRACTIONS=(0.,.001,.01,.1,1.)
DRIVES=(.05,.1,.5,1.,2.,5.)
SOURCE=(0.,1000.)
def candidate(v,frac,rs,graph):
    resistance=1000+frac*1000000;answers=[]
    for i,(lo,hi)in enumerate(zip(graph,graph[1:])):
        r=(hi["typical_forward_v"]-lo["typical_forward_v"])/(hi["current_a"]-lo["current_a"])
        offset=lo["typical_forward_v"]-r*lo["current_a"]
        current=(v-offset)/(rs+resistance+r)
        if lo["current_a"]<=current<=hi["current_a"]:
            held=current*resistance;buf=held*A/(A+1)
            answers.append({"status":"bounded_forward","segment":i,"slope_ohm":r,"offset_v":offset,
                            "expected":[held,buf,buf*10000/11000,current]})
    if len(answers)!=1:return {"status":"refused_no_unique_graph_segment","candidate_segments":len(answers)}
    return answers[0]
def deck(v,frac,rs,a):
    return ["BMC101 forced envelope source and typical graph segment",f"Vsource src 0 {v}",segment("source","src","anode",rs),
            f"Rgraph anode mid {a['slope_ohm']}",f"Vgraph mid held {a['offset_v']}",
            f"Rrelease held 0 {1000+frac*1000000}","Cenv held 0 4.7u",
            f"Ebuffer buffer 0 held buffer {A}","Rseries buffer out 1k","Rload out 0 10k",".op",".end"]
def run(lines):
    code="import json,sys;from scripts import check_len_lfo_analog_threshold as w;w.PROBES="+repr(PROBES)+";print(json.dumps(w.worker(json.load(sys.stdin)),allow_nan=False))"
    p=subprocess.run([sys.executable,"-c",code],input=json.dumps(lines),text=True,cwd=ROOT,capture_output=True,check=True,timeout=30)
    return json.loads(p.stdout)["values"]
def measure(directory,diode):
    d=pinned(directory);raw=(ROOT/"database/source-revision-audits/len-mixer2-detector-evidence-261.json").read_bytes()
    if sha256(raw).hexdigest()!=GRAPH:raise ValueError("Prior manufacturer evidence differs")
    prior=json.loads(raw)
    if sha256(Path(diode).read_bytes()).hexdigest()!=prior["diode_sha256"]:raise ValueError("Manufacturer file differs")
    graph=diode_graph(diode)
    if graph!=prior["diode_family_typical_low_current_graph"]:raise ValueError("Typical family graph differs")
    rows=[]
    for frac,v,rs in itertools.product(FRACTIONS,DRIVES,SOURCE):
        ans=candidate(v,frac,rs,graph);row={"release_electrical_fraction":frac,"forced_audio_buffer_v":v,
                                           "imposed_source_resistance_ohm":rs,**ans}
        if ans["status"]=="bounded_forward":
            actual=run(deck(v,frac,rs,ans));want=ans["expected"]
            lo,hi=graph[ans["segment"]:ans["segment"]+2]
            ve=max(abs(a-b)for a,b in zip(actual[:-1],want[:-1]));ie=abs(actual[-1]-want[-1])
            inside=lo["current_a"]-ILIMIT<=actual[-1]<=hi["current_a"]+ILIMIT
            row.update(actual=actual,max_error_v=ve,current_error_a=ie,within_segment=inside,numeric_pass=ve<=VLIMIT and ie<=ILIMIT and inside)
        rows.append(row)
    tested=[r for r in rows if "numeric_pass"in r]
    return {"scope":"BMC101_conditional_envelope_detector_DC_typical_family_diode_bounded_graph",
            "source_sha256":sha256(d["documentation.pdf"]).hexdigest(),"manufacturer_PDF_sha256":prior["diode_sha256"],
            "manufacturer_graph_receipt_sha256":GRAPH,"manufacturer_part_candidate":prior["diode_part"],
            "rows":rows,"tested":len(tested),"passes":sum(q["numeric_pass"]for q in tested),
            "no_unique_graph_segment_refusals":len(rows)-len(tested),"voltage_limit_v":VLIMIT,"current_limit_a":ILIMIT,
            "actual_amp_output_impedance_or_diode_charging_and_leakage_qualified":False,
            "whole_circuit_DSP_qualified":False,"physical_fidelity":"not_run"}
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--diode",type=Path,required=True)
    a=p.parse_args();print(json.dumps(measure(a.directory,a.diode),sort_keys=True,separators=(",",":"),allow_nan=False))
