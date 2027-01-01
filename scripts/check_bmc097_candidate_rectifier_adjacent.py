"""Re-solve adjacent graph segments without extrapolation or looser candidate guards."""
import argparse
import bisect
import json
import sys
from hashlib import sha256
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.check_bmc097_candidate_rectifier_dc import candidate_deck,run,V_LIMIT,I_LIMIT,SEGMENT_LIMIT
from scripts.check_len_adder_signal_reference import model_bytes,TL072_SHA,TL074_SHA
from scripts.check_len_buff_mult_tl074 import translate_linear_poly
from scripts.check_len_mixer2_detector_evidence import diode_graph

PRIOR="07bdbc1322deb66bf58b8e9815761dc3d2e2cef7d464f7f09e46189725255a0a"
IDEAL="76565be94945656c59620b60d12c805513009af8f3c3bacc7d263ba03ee60e55"


def key(r):
    return tuple(r[k]for k in("desired_sign","input_v","source_resistance_ohm","load_ohm"))


def measure(directory,diode):
    records=[]
    for name,digest in(("bmc097-candidate-rectifier-dc-730.json",PRIOR),("bmc097-bounded-diode-729.json",IDEAL)):
        raw=(ROOT/"database/source-revision-audits"/name).read_bytes()
        if sha256(raw).hexdigest()!=digest:raise ValueError("Exact prior receipt differs")
        records.append(json.loads(raw))
    previous,ideal=records
    graph=diode_graph(diode)
    grid=[g["current_a"]for g in graph]
    models={name:translate_linear_poly(model_bytes(directory/f"{name}.301",sha))
            for name,sha in(("TL072",TL072_SHA),("TL074",TL074_SHA))}
    source_rows={key(r):r for r in ideal["rows"]if r.get("numeric_pass")is True}
    rows=[]
    for old in previous["rows"]:
        if old["pass"]:continue
        row={k:old[k]for k in("device","rail_v","desired_sign","input_v","source_resistance_ohm","load_ohm","selected_segment")}
        actual_current=old["actual"][-1];row["prior_candidate_current_a"]=actual_current
        if actual_current<grid[0]or actual_current>grid[-1]:
            row["status"]="refused_outside_full_graph"
        else:
            seg=min(bisect.bisect_right(grid,actual_current)-1,len(grid)-2)
            if abs(seg-old["selected_segment"])!=1:
                row["status"]="refused_not_adjacent"
            else:
                original=source_rows[key(old)]
                new={**original,"segment":seg}
                a=run(candidate_deck(models[row["device"]],row["device"],row["rail_v"],new,graph))
                want=old["expected"];lo,hi=grid[seg:seg+2]
                inside=lo-SEGMENT_LIMIT<=a[-1]<=hi+SEGMENT_LIMIT
                ev=abs(a[3]-want[3]);ei=abs(a[-1]-want[-1])
                passed=inside and ev<=V_LIMIT and ei<=I_LIMIT
                row.update(status="recovered_conditional"if passed else"refused_adjacent_recheck",
                           adjacent_segment=seg,actual=a,expected=want,within_segment=inside,
                           output_error_v=ev,current_error_a=ei)
        rows.append(row)
    return {"scope":"BMC097_translated_candidate_adjacent_graph_segment_recheck",
            "prior_candidate_sha256":PRIOR,"prior_ideal_sha256":IDEAL,
            "voltage_limit_v":V_LIMIT,"current_limit_a":I_LIMIT,"segment_tolerance_a":SEGMENT_LIMIT,
            "rows":rows,"recovered":sum(r["status"]=="recovered_conditional"for r in rows),
            "outside_full_graph_refused":sum(r["status"]=="refused_outside_full_graph"for r in rows),
            "prior_32_single_segment_refusals_retained":len(rows),"prior_44_domain_zero_refusals_retained":44,
            "actual_diode_switching_and_device_qualified":False,"whole_circuit_DSP_qualified":False,
            "physical_fidelity":"not_run"}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--directory",type=Path,required=True);p.add_argument("--diode",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(measure(a.directory,a.diode),sort_keys=True,separators=(",",":"),allow_nan=False))
