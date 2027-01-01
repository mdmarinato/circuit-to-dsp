"""Bounded one-segment envelope charging/decay; no diode transition extrapolation."""
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.check_bmc101_envelope_diode import deck as dc_deck,A,GRAPH
from scripts.spice_decks import diode_probes
FRAMES=512
VLIMIT=2e-5
ILIMIT=1e-8
PROBES=("held","buffer","out","anode","mid")
PRIOR=ROOT/"database/source-revision-audits/bmc101-envelope-diode-905.json"
PRIOR_SHA="c18a3e83b522cfc0601b0ba06bdb54cef30ef8d40f5f1c299aaec4030c52c2eb"

def measure():
    raw=PRIOR.read_bytes()
    if sha256(raw).hexdigest()!=PRIOR_SHA:raise ValueError("Prior DC receipt differs")
    prior=json.loads(raw)
    raw_graph=(ROOT/"database/source-revision-audits/len-mixer2-detector-evidence-261.json").read_bytes()
    if sha256(raw_graph).hexdigest()!=GRAPH:raise ValueError("Graph receipt differs")
    graph=json.loads(raw_graph)["diode_family_typical_low_current_graph"]
    rows=[]
    for r,direction in itertools.product([r for r in prior["rows"]if r.get("numeric_pass") is True],("charge","decay")):
        v,frac,rs=r["forced_audio_buffer_v"],r["release_electrical_fraction"],r["imposed_source_resistance_ohm"]
        seg=r["segment"];lo,hi=(g["current_a"]for g in graph[seg:seg+2])
        slope,offset=r["slope_ohm"],r["offset_v"]
        held_final,_,_,current_final=r["expected"];rseries=rs+slope;release=1000+frac*1e6
        i0=(current_final+(hi if direction=="charge" else lo))/2
        initial=v-offset-rseries*i0
        row={"forced_audio_v":v,"release_fraction":frac,"source_ohm":rs,"segment":seg,"direction":direction,
             "initial_held_v":initial,"initial_current_a":i0,"equilibrium_current_a":current_final}
        if initial<0:
            row["status"]="refused_negative_initial_held";rows.append(row);continue
        tau=(rseries*release/(rseries+release))*4.7e-6
        rate=128/tau;t=np.arange(FRAMES)/rate
        held=held_final+(initial-held_final)*np.exp(-t/tau);buf=held*A/(A+1);curr=(v-offset-held)/rseries
        want=np.column_stack([held,buf,buf*10000/11000,curr])
        lines=dc_deck(v,frac,rs,r)
        net="\n".join([".netlist",*lines[1:-2],f".ic V(held)={initial:.17g}",".end",""])
        _,_,a=diode_probes(net,np.zeros(FRAMES),rate,PROBES,sweep=False)
        got=np.column_stack([a["held"],a["buffer"],a["out"],(a["anode"]-a["mid"])/slope])
        ve=float(np.max(abs(got[:,:3]-want[:,:3])));ie=float(np.max(abs(got[:,3]-want[:,3])))
        inside=bool(np.min(got[:,3])>=lo-ILIMIT and np.max(got[:,3])<=hi+ILIMIT)
        row.update(status="conditional_bounded_segment",tau_s=tau,diagnostic_sample_rate_hz=rate,
                   min_current_a=float(np.min(got[:,3])),max_current_a=float(np.max(got[:,3])),
                   trace_sha256=sha256(got.astype("<f8").tobytes()).hexdigest(),max_voltage_error_v=ve,max_current_error_a=ie,
                   within_graph_segment=inside,pass_all=ve<=VLIMIT and ie<=ILIMIT and inside)
        rows.append(row)
    tested=[r for r in rows if "pass_all"in r]
    return {"scope":"BMC101_bounded_single_typical_forward_graph_segment_envelope_transient",
            "prior_DC_receipt_sha256":PRIOR_SHA,"graph_receipt_sha256":GRAPH,"rows":rows,
            "tested":len(tested),"passes":sum(q["pass_all"]for q in tested),"initial_domain_refusals":len(rows)-len(tested),
            "original_DC_domain_refusals_retained":prior["no_unique_graph_segment_refusals"],
            "frames_per_case":FRAMES,"voltage_limit_v":VLIMIT,"current_limit_a":ILIMIT,
            "actual_diode_transition_capacitance_and_leakage_qualified":False,"whole_circuit_DSP_qualified":False}
if __name__=="__main__":
    print(json.dumps(measure(),sort_keys=True,separators=(",",":"),allow_nan=False))
